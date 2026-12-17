from datetime import date, datetime, time, timedelta, timezone
import re
from typing import Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
import phonenumbers
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.crypto import cifrar_texto_lgpd, decifrar_texto_lgpd
from app.core.security import (
    gerar_hash_senha,
    gerar_senha_aleatoria_12,
    require_psicologo,
)
from app.db.engine import get_db
from app.models.consulta import Consultas, Status
from app.models.relatorio import RelatorioPaciente
from app.models.solicitacao_horario import SolicitacaoHorarioFixo, StatusSolicitacao
from app.models.user import User, UserType
from app.schemas.domain import (
    ConsultaOut,
    ConsultaReagendarRequest,
    PacienteCreateByPsicologo,
    PacienteCreatedResponse,
    PacienteUpdateByPsicologo,
    RecusarRequest,
    RelatorioCreate,
    RelatorioOut,
    UserOut,
)
from app.services.agendamento import (
    regenerar_consultas_recorrentes,
    resolver_link_meet,
    validar_regras_agendamento,
)
from app.services.insights import calcular_insights_psicologo

router = APIRouter(prefix="/psicologo", tags=["Psicólogo"])


def _validar_telefone_e164(phone: str) -> str:
    try:
        parsed = phonenumbers.parse(phone, None)
        if not phonenumbers.is_valid_number(parsed):
            raise ValueError("Número inválido")
        return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Telefone inválido. Utilize formato internacional E.164 (ex: +5511999998888).",
        )


def _validar_fuso(tz: str) -> str:
    try:
        ZoneInfo(tz)
        return tz
    except ZoneInfoNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Fuso horário IANA inválido: {tz}",
        )


def _gerar_username_unico(db: Session, full_name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", ".", full_name.lower()).strip(".")[:22] or "paciente"
    candidato = base
    sufixo = 1
    while db.query(User).filter(User.username == candidato).first():
        candidato = f"{base[:20]}.{sufixo}"
        sufixo += 1
    return candidato


@router.get("/home")
def psicologo_home(
    week_start: Optional[date] = Query(default=None),
    current_user: User = Depends(require_psicologo),
    db: Session = Depends(get_db),
):
    fuso = ZoneInfo(current_user.time_zone)
    agora_utc = datetime.now(timezone.utc)
    hoje_local = datetime.now(fuso).date()

    if week_start is None:
        inicio_semana_date = hoje_local - timedelta(days=hoje_local.weekday())
    else:
        inicio_semana_date = week_start - timedelta(days=week_start.weekday())

    inicio_semana_utc = datetime.combine(inicio_semana_date, time(0, 0), tzinfo=fuso).astimezone(timezone.utc)
    fim_semana_utc = inicio_semana_utc + timedelta(days=7)

    proxima = (
        db.query(Consultas)
        .filter(
            Consultas.psicologa_id == current_user.id,
            Consultas.status == Status.CONFIRMADA,
            Consultas.data_hora_inicio >= agora_utc,
        )
        .order_by(Consultas.data_hora_inicio.asc())
        .first()
    )

    agenda = (
        db.query(Consultas)
        .filter(
            Consultas.psicologa_id == current_user.id,
            Consultas.data_hora_inicio >= inicio_semana_utc,
            Consultas.data_hora_inicio < fim_semana_utc,
        )
        .order_by(Consultas.data_hora_inicio.asc())
        .all()
    )

    solicitacoes_horario = (
        db.query(SolicitacaoHorarioFixo)
        .filter(
            SolicitacaoHorarioFixo.psicologa_id == current_user.id,
            SolicitacaoHorarioFixo.status == StatusSolicitacao.PENDENTE,
        )
        .all()
    )

    def _serialize_consulta(c: Consultas) -> dict:
        d = ConsultaOut.model_validate(c).model_dump()
        d["paciente_nome"] = c.paciente.full_name if c.paciente else None
        return d

    return {
        "week_start": inicio_semana_date.isoformat(),
        "time_zone": current_user.time_zone,
        "proxima_consulta": _serialize_consulta(proxima) if proxima else None,
        "agenda_semana": [_serialize_consulta(c) for c in agenda],
        "solicitacoes_horario_pendentes": [
            {
                "id": s.id,
                "paciente_id": s.paciente_id,
                "paciente_nome": s.paciente.full_name if s.paciente else None,
                "novo_tipo_recorrencia": s.novo_tipo_recorrencia.value,
                "novo_dia_semana": s.novo_dia_semana,
                "novo_horario": s.novo_horario,
                "justificativa": s.justificativa,
            }
            for s in solicitacoes_horario
        ],
    }


@router.get("/consultas/{consulta_id}")
def detalhe_consulta(
    consulta_id: int,
    current_user: User = Depends(require_psicologo),
    db: Session = Depends(get_db),
):
    c = (
        db.query(Consultas)
        .filter(Consultas.id == consulta_id, Consultas.psicologa_id == current_user.id)
        .first()
    )
    if not c:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Consulta não encontrada.")
    return {
        "consulta": ConsultaOut.model_validate(c).model_dump(),
        "paciente": UserOut.model_validate(c.paciente).model_dump(),
    }


@router.patch("/consultas/{consulta_id}/reagendar", response_model=ConsultaOut)
def reagendar_consulta_psicologo(
    consulta_id: int,
    payload: ConsultaReagendarRequest,
    current_user: User = Depends(require_psicologo),
    db: Session = Depends(get_db),
):
    c = (
        db.query(Consultas)
        .filter(Consultas.id == consulta_id, Consultas.psicologa_id == current_user.id)
        .first()
    )
    if not c:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Consulta não encontrada.")

    fim_utc = validar_regras_agendamento(
        db=db,
        psicologa=current_user,
        data_hora_inicio_solicitada=payload.data_hora_inicio,
        consulta_id_ignorar=c.id,
        exigir_antecedencia=False,
    )
    c.data_hora_inicio = payload.data_hora_inicio.astimezone(timezone.utc)
    c.data_hora_fim = fim_utc
    c.status = Status.CONFIRMADA
    db.commit()
    db.refresh(c)
    return ConsultaOut.model_validate(c)


@router.post("/consultas/{consulta_id}/cancelar", response_model=ConsultaOut)
def cancelar_consulta_psicologo(
    consulta_id: int,
    current_user: User = Depends(require_psicologo),
    db: Session = Depends(get_db),
):
    c = (
        db.query(Consultas)
        .filter(Consultas.id == consulta_id, Consultas.psicologa_id == current_user.id)
        .first()
    )
    if not c:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Consulta não encontrada.")
    c.status = Status.CANCELADA
    db.commit()
    db.refresh(c)
    return ConsultaOut.model_validate(c)


@router.post("/consultas/{consulta_id}/aprovar", response_model=ConsultaOut)
def aprovar_consulta(
    consulta_id: int,
    current_user: User = Depends(require_psicologo),
    db: Session = Depends(get_db),
):
    c = (
        db.query(Consultas)
        .filter(Consultas.id == consulta_id, Consultas.psicologa_id == current_user.id)
        .first()
    )
    if not c:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Consulta não encontrada.")
    c.status = Status.CONFIRMADA
    if c.reagendamento_de_id:
        original = db.query(Consultas).filter(Consultas.id == c.reagendamento_de_id).first()
        if original:
            original.status = Status.CANCELADA
    db.commit()
    db.refresh(c)
    return ConsultaOut.model_validate(c)


@router.post("/consultas/{consulta_id}/recusar", response_model=ConsultaOut)
def recusar_consulta(
    consulta_id: int,
    payload: RecusarRequest,
    current_user: User = Depends(require_psicologo),
    db: Session = Depends(get_db),
):
    c = (
        db.query(Consultas)
        .filter(Consultas.id == consulta_id, Consultas.psicologa_id == current_user.id)
        .first()
    )
    if not c:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Consulta não encontrada.")
    c.status = Status.RECUSADA
    c.justificativa_recusa = payload.justificativa
    db.commit()
    db.refresh(c)
    return ConsultaOut.model_validate(c)


@router.get("/insights")
def obter_insights(
    current_user: User = Depends(require_psicologo),
    db: Session = Depends(get_db),
):
    return calcular_insights_psicologo(db, current_user)


@router.get("/pacientes")
def listar_pacientes(
    q: Optional[str] = Query(default=None),
    ativo: Optional[bool] = Query(default=None),
    current_user: User = Depends(require_psicologo),
    db: Session = Depends(get_db),
):
    query = db.query(User).filter(
        User.tipo == UserType.Paciente,
        User.psicologo_responsavel_id == current_user.id,
    )
    if q:
        termo = f"%{q.strip().lower()}%"
        query = query.filter(User.full_name.ilike(termo) | User.username.ilike(termo))
    if ativo is not None:
        query = query.filter(User.ativo == ativo)

    pacientes = query.order_by(User.full_name.asc()).all()
    agora_utc = datetime.now(timezone.utc)
    resultado = []
    for p in pacientes:
        proxima = (
            db.query(Consultas)
            .filter(
                Consultas.paciente_id == p.id,
                Consultas.status == Status.CONFIRMADA,
                Consultas.data_hora_inicio >= agora_utc,
            )
            .order_by(Consultas.data_hora_inicio.asc())
            .first()
        )
        rel_count = (
            db.query(RelatorioPaciente)
            .filter(RelatorioPaciente.paciente_id == p.id)
            .count()
        )
        item = UserOut.model_validate(p).model_dump()
        item["proxima_consulta"] = ConsultaOut.model_validate(proxima).model_dump() if proxima else None
        item["total_relatorios"] = rel_count
        resultado.append(item)
    return resultado


@router.post("/pacientes", response_model=PacienteCreatedResponse, status_code=status.HTTP_201_CREATED)
def cadastrar_paciente(
    payload: PacienteCreateByPsicologo,
    current_user: User = Depends(require_psicologo),
    db: Session = Depends(get_db),
):
    phone_e164 = _validar_telefone_e164(payload.phone)
    fuso = _validar_fuso(payload.time_zone)

    if db.query(User).filter(User.phone == phone_e164).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Telefone já cadastrado.")

    username = payload.username or _gerar_username_unico(db, payload.full_name)
    if db.query(User).filter(User.username == username).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username já cadastrado.")

    senha_gerada = gerar_senha_aleatoria_12()
    paciente = User(
        tipo=UserType.Paciente,
        full_name=payload.full_name.strip(),
        username=username,
        password_hash=gerar_hash_senha(senha_gerada),
        age=payload.age,
        country=payload.country.upper(),
        time_zone=fuso,
        phone=phone_e164,
        ativo=True,
        tipo_recorrencia=payload.tipo_recorrencia,
        dia_semana_fixo=payload.dia_semana_fixo,
        horario_fixo=payload.horario_fixo,
        link_meet_padrao=payload.link_meet_padrao,
        psicologo_responsavel_id=current_user.id,
    )
    db.add(paciente)
    db.flush()

    if paciente.dia_semana_fixo is not None and paciente.horario_fixo:
        regenerar_consultas_recorrentes(db, paciente, current_user, semanas_horizonte=4)

    db.commit()
    db.refresh(paciente)

    mensagem = (
        f"Olá, {paciente.full_name}! Seu acesso ao Health Hub foi criado.\n"
        f"Acesse o sistema e entre com:\n"
        f"Usuário: {paciente.username}\n"
        f"Senha temporária: {senha_gerada}\n"
        f"Recomendamos alterar sua senha após o primeiro acesso."
    )
    return PacienteCreatedResponse(
        paciente=UserOut.model_validate(paciente),
        generated_password=senha_gerada,
        onboarding_message=mensagem,
    )


@router.patch("/pacientes/{paciente_id}", response_model=UserOut)
def editar_paciente(
    paciente_id: int,
    payload: PacienteUpdateByPsicologo,
    current_user: User = Depends(require_psicologo),
    db: Session = Depends(get_db),
):
    paciente = (
        db.query(User)
        .filter(
            User.id == paciente_id,
            User.tipo == UserType.Paciente,
            User.psicologo_responsavel_id == current_user.id,
        )
        .first()
    )
    if not paciente:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paciente não encontrado.")

    data = payload.model_dump(exclude_unset=True)
    if "phone" in data:
        data["phone"] = _validar_telefone_e164(data["phone"])
    if "time_zone" in data:
        data["time_zone"] = _validar_fuso(data["time_zone"])
    if "country" in data and data["country"]:
        data["country"] = data["country"].upper()

    for campo, valor in data.items():
        setattr(paciente, campo, valor)

    db.commit()
    db.refresh(paciente)
    return UserOut.model_validate(paciente)


@router.post("/horario-fixo/{solicitacao_id}/aprovar")
def aprovar_horario_fixo(
    solicitacao_id: int,
    current_user: User = Depends(require_psicologo),
    db: Session = Depends(get_db),
):
    sol = (
        db.query(SolicitacaoHorarioFixo)
        .filter(
            SolicitacaoHorarioFixo.id == solicitacao_id,
            SolicitacaoHorarioFixo.psicologa_id == current_user.id,
        )
        .first()
    )
    if not sol:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Solicitação não encontrada.")

    paciente = db.query(User).filter(User.id == sol.paciente_id).first()
    if not paciente:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paciente não encontrado.")

    paciente.tipo_recorrencia = sol.novo_tipo_recorrencia
    paciente.dia_semana_fixo = sol.novo_dia_semana
    paciente.horario_fixo = sol.novo_horario
    sol.status = StatusSolicitacao.APROVADA
    sol.decidido_em = datetime.now(timezone.utc)

    criadas = regenerar_consultas_recorrentes(db, paciente, current_user, semanas_horizonte=4)
    db.commit()
    return {"status": "aprovada", "consultas_geradas": len(criadas)}


@router.post("/horario-fixo/{solicitacao_id}/recusar")
def recusar_horario_fixo(
    solicitacao_id: int,
    payload: RecusarRequest,
    current_user: User = Depends(require_psicologo),
    db: Session = Depends(get_db),
):
    sol = (
        db.query(SolicitacaoHorarioFixo)
        .filter(
            SolicitacaoHorarioFixo.id == solicitacao_id,
            SolicitacaoHorarioFixo.psicologa_id == current_user.id,
        )
        .first()
    )
    if not sol:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Solicitação não encontrada.")
    sol.status = StatusSolicitacao.RECUSADA
    sol.justificativa = payload.justificativa
    sol.decidido_em = datetime.now(timezone.utc)
    db.commit()
    return {"status": "recusada"}


@router.get("/pacientes/{paciente_id}/relatorios")
def listar_relatorios_paciente(
    paciente_id: int,
    current_user: User = Depends(require_psicologo),
    db: Session = Depends(get_db),
):
    paciente = (
        db.query(User)
        .filter(
            User.id == paciente_id,
            User.tipo == UserType.Paciente,
            User.psicologo_responsavel_id == current_user.id,
        )
        .first()
    )
    if not paciente:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paciente não encontrado.")

    consultas = (
        db.query(Consultas)
        .filter(Consultas.paciente_id == paciente.id)
        .order_by(Consultas.data_hora_inicio.desc())
        .all()
    )
    relatorios = (
        db.query(RelatorioPaciente)
        .filter(
            RelatorioPaciente.paciente_id == paciente.id,
            RelatorioPaciente.psicologa_id == current_user.id,
        )
        .order_by(RelatorioPaciente.criado_em.desc())
        .all()
    )

    return {
        "paciente": UserOut.model_validate(paciente).model_dump(),
        "resumo_sessoes": {
            "total": len(consultas),
            "realizadas": sum(1 for c in consultas if c.status == Status.REALIZADA),
            "confirmadas": sum(1 for c in consultas if c.status == Status.CONFIRMADA),
            "canceladas": sum(1 for c in consultas if c.status == Status.CANCELADA),
        },
        "relatorios": [
            RelatorioOut(
                id=r.id,
                paciente_id=r.paciente_id,
                psicologa_id=r.psicologa_id,
                consulta_id=r.consulta_id,
                titulo=r.titulo,
                conteudo=decifrar_texto_lgpd(r.conteudo_criptografado),
                criado_em=r.criado_em,
                atualizado_em=r.atualizado_em,
            ).model_dump()
            for r in relatorios
        ],
    }


@router.post("/pacientes/{paciente_id}/relatorios", response_model=RelatorioOut, status_code=status.HTTP_201_CREATED)
def criar_relatorio_paciente(
    paciente_id: int,
    payload: RelatorioCreate,
    current_user: User = Depends(require_psicologo),
    db: Session = Depends(get_db),
):
    paciente = (
        db.query(User)
        .filter(
            User.id == paciente_id,
            User.tipo == UserType.Paciente,
            User.psicologo_responsavel_id == current_user.id,
        )
        .first()
    )
    if not paciente:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paciente não encontrado.")

    relatorio = RelatorioPaciente(
        paciente_id=paciente.id,
        psicologa_id=current_user.id,
        consulta_id=payload.consulta_id,
        titulo=payload.titulo.strip(),
        conteudo_criptografado=cifrar_texto_lgpd(payload.conteudo),
    )
    db.add(relatorio)
    db.commit()
    db.refresh(relatorio)

    return RelatorioOut(
        id=relatorio.id,
        paciente_id=relatorio.paciente_id,
        psicologa_id=relatorio.psicologa_id,
        consulta_id=relatorio.consulta_id,
        titulo=relatorio.titulo,
        conteudo=payload.conteudo,
        criado_em=relatorio.criado_em,
        atualizado_em=relatorio.atualizado_em,
    )
