from datetime import date, datetime, time, timedelta, timezone
import re
from typing import Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
import phonenumbers
from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.crypto import cifrar_texto_lgpd, decifrar_texto_lgpd
from app.core.security import (
    gerar_hash_senha,
    gerar_senha_aleatoria_12,
    require_psicologo,
)
from app.db.store import ConsultaDTO, DataStore, UserDTO, get_store
from app.models.consulta import Status
from app.models.solicitacao_horario import StatusSolicitacao
from app.models.user import UserType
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


def _gerar_username_unico(store: DataStore, full_name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", ".", full_name.lower()).strip(".")[:22] or "paciente"
    candidato = base
    sufixo = 1
    while store.get_user_by_username(candidato):
        candidato = f"{base[:20]}.{sufixo}"
        sufixo += 1
    return candidato


@router.get("/home")
def psicologo_home(
    week_start: Optional[date] = Query(default=None),
    current_user: UserDTO = Depends(require_psicologo),
    store: DataStore = Depends(get_store),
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

    todas_consultas = store.list_consultas(psicologa_id=current_user.id)
    pacientes_map = {p.id: p for p in store.list_pacientes_by_psicologo(current_user.id)}

    proxima = next(
        (
            c
            for c in todas_consultas
            if c.status == Status.CONFIRMADA and c.data_hora_inicio >= agora_utc
        ),
        None,
    )

    agenda = [
        c
        for c in todas_consultas
        if inicio_semana_utc <= c.data_hora_inicio < fim_semana_utc
    ]

    solicitacoes_horario = store.list_solicitacoes(
        psicologa_id=current_user.id, status=StatusSolicitacao.PENDENTE
    )

    def _serialize_consulta(c: ConsultaDTO) -> dict:
        d = ConsultaOut.model_validate(c).model_dump()
        pac = pacientes_map.get(c.paciente_id)
        d["paciente_nome"] = pac.full_name if pac else None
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
                "paciente_nome": (
                    pacientes_map[s.paciente_id].full_name
                    if s.paciente_id in pacientes_map
                    else None
                ),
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
    current_user: UserDTO = Depends(require_psicologo),
    store: DataStore = Depends(get_store),
):
    c = store.get_consulta_by_id(consulta_id)
    if not c or c.psicologa_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Consulta não encontrada.")
    pac = store.get_user_by_id(c.paciente_id)
    return {
        "consulta": ConsultaOut.model_validate(c).model_dump(),
        "paciente": UserOut.model_validate(pac).model_dump() if pac else None,
    }


@router.patch("/consultas/{consulta_id}/reagendar", response_model=ConsultaOut)
def reagendar_consulta_psicologo(
    consulta_id: int,
    payload: ConsultaReagendarRequest,
    current_user: UserDTO = Depends(require_psicologo),
    store: DataStore = Depends(get_store),
):
    c = store.get_consulta_by_id(consulta_id)
    if not c or c.psicologa_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Consulta não encontrada.")

    fim_utc = validar_regras_agendamento(
        store=store,
        psicologa=current_user,
        data_hora_inicio_solicitada=payload.data_hora_inicio,
        consulta_id_ignorar=c.id,
        exigir_antecedencia=False,
    )
    atualizada = store.update_consulta(
        c.id,
        {
            "data_hora_inicio": payload.data_hora_inicio.astimezone(timezone.utc),
            "data_hora_fim": fim_utc,
            "status": Status.CONFIRMADA,
        },
    )
    return ConsultaOut.model_validate(atualizada)


@router.post("/consultas/{consulta_id}/cancelar", response_model=ConsultaOut)
def cancelar_consulta_psicologo(
    consulta_id: int,
    current_user: UserDTO = Depends(require_psicologo),
    store: DataStore = Depends(get_store),
):
    c = store.get_consulta_by_id(consulta_id)
    if not c or c.psicologa_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Consulta não encontrada.")
    atualizada = store.update_consulta(c.id, {"status": Status.CANCELADA})
    return ConsultaOut.model_validate(atualizada)


@router.post("/consultas/{consulta_id}/aprovar", response_model=ConsultaOut)
def aprovar_consulta(
    consulta_id: int,
    current_user: UserDTO = Depends(require_psicologo),
    store: DataStore = Depends(get_store),
):
    c = store.get_consulta_by_id(consulta_id)
    if not c or c.psicologa_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Consulta não encontrada.")
    atualizada = store.update_consulta(c.id, {"status": Status.CONFIRMADA})
    if c.reagendamento_de_id:
        original = store.get_consulta_by_id(c.reagendamento_de_id)
        if original:
            store.update_consulta(original.id, {"status": Status.CANCELADA})
    return ConsultaOut.model_validate(atualizada)


@router.post("/consultas/{consulta_id}/recusar", response_model=ConsultaOut)
def recusar_consulta(
    consulta_id: int,
    payload: RecusarRequest,
    current_user: UserDTO = Depends(require_psicologo),
    store: DataStore = Depends(get_store),
):
    c = store.get_consulta_by_id(consulta_id)
    if not c or c.psicologa_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Consulta não encontrada.")
    atualizada = store.update_consulta(
        c.id, {"status": Status.RECUSADA, "justificativa_recusa": payload.justificativa}
    )
    return ConsultaOut.model_validate(atualizada)


@router.get("/insights")
def obter_insights(
    current_user: UserDTO = Depends(require_psicologo),
    store: DataStore = Depends(get_store),
):
    return calcular_insights_psicologo(store, current_user)


@router.get("/pacientes")
def listar_pacientes(
    q: Optional[str] = Query(default=None),
    ativo: Optional[bool] = Query(default=None),
    current_user: UserDTO = Depends(require_psicologo),
    store: DataStore = Depends(get_store),
):
    pacientes = store.list_pacientes_by_psicologo(current_user.id, q=q, ativo=ativo)
    todas_consultas = store.list_consultas(psicologa_id=current_user.id)
    agora_utc = datetime.now(timezone.utc)

    resultado = []
    for p in pacientes:
        proxima = next(
            (
                c
                for c in todas_consultas
                if c.paciente_id == p.id
                and c.status == Status.CONFIRMADA
                and c.data_hora_inicio >= agora_utc
            ),
            None,
        )
        rel_count = len(store.list_relatorios(p.id, psicologa_id=current_user.id))
        item = UserOut.model_validate(p).model_dump()
        item["proxima_consulta"] = ConsultaOut.model_validate(proxima).model_dump() if proxima else None
        item["total_relatorios"] = rel_count
        resultado.append(item)
    return resultado


@router.post("/pacientes", response_model=PacienteCreatedResponse, status_code=status.HTTP_201_CREATED)
def cadastrar_paciente(
    payload: PacienteCreateByPsicologo,
    current_user: UserDTO = Depends(require_psicologo),
    store: DataStore = Depends(get_store),
):
    phone_e164 = _validar_telefone_e164(payload.phone)
    fuso = _validar_fuso(payload.time_zone)

    if store.get_user_by_phone(phone_e164):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Telefone já cadastrado.")

    username = payload.username or _gerar_username_unico(store, payload.full_name)
    if store.get_user_by_username(username):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username já cadastrado.")

    senha_gerada = gerar_senha_aleatoria_12()
    paciente = store.create_user(
        {
            "tipo": UserType.Paciente,
            "full_name": payload.full_name.strip(),
            "username": username,
            "password_hash": gerar_hash_senha(senha_gerada),
            "age": payload.age,
            "country": payload.country.upper(),
            "time_zone": fuso,
            "phone": phone_e164,
            "ativo": True,
            "tipo_recorrencia": payload.tipo_recorrencia,
            "dia_semana_fixo": payload.dia_semana_fixo,
            "horario_fixo": payload.horario_fixo,
            "link_meet_padrao": payload.link_meet_padrao,
            "psicologo_responsavel_id": current_user.id,
        }
    )

    if paciente.dia_semana_fixo is not None and paciente.horario_fixo:
        regenerar_consultas_recorrentes(store, paciente, current_user, semanas_horizonte=4)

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
    current_user: UserDTO = Depends(require_psicologo),
    store: DataStore = Depends(get_store),
):
    paciente = store.get_user_by_id(paciente_id)
    if (
        not paciente
        or paciente.tipo != UserType.Paciente
        or paciente.psicologo_responsavel_id != current_user.id
    ):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paciente não encontrado.")

    data = payload.model_dump(exclude_unset=True)
    if "phone" in data:
        data["phone"] = _validar_telefone_e164(data["phone"])
    if "time_zone" in data:
        data["time_zone"] = _validar_fuso(data["time_zone"])
    if "country" in data and data["country"]:
        data["country"] = data["country"].upper()

    atualizado = store.update_user(paciente.id, data)
    return UserOut.model_validate(atualizado)


@router.post("/horario-fixo/{solicitacao_id}/aprovar")
def aprovar_horario_fixo(
    solicitacao_id: int,
    current_user: UserDTO = Depends(require_psicologo),
    store: DataStore = Depends(get_store),
):
    sol = store.get_solicitacao_by_id(solicitacao_id)
    if not sol or sol.psicologa_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Solicitação não encontrada.")

    paciente = store.get_user_by_id(sol.paciente_id)
    if not paciente:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paciente não encontrado.")

    paciente = store.update_user(
        paciente.id,
        {
            "tipo_recorrencia": sol.novo_tipo_recorrencia,
            "dia_semana_fixo": sol.novo_dia_semana,
            "horario_fixo": sol.novo_horario,
        },
    )
    store.update_solicitacao(
        sol.id,
        {"status": StatusSolicitacao.APROVADA, "decidido_em": datetime.now(timezone.utc)},
    )

    criadas = regenerar_consultas_recorrentes(store, paciente, current_user, semanas_horizonte=4)  # type: ignore
    return {"status": "aprovada", "consultas_geradas": len(criadas)}


@router.post("/horario-fixo/{solicitacao_id}/recusar")
def recusar_horario_fixo(
    solicitacao_id: int,
    payload: RecusarRequest,
    current_user: UserDTO = Depends(require_psicologo),
    store: DataStore = Depends(get_store),
):
    sol = store.get_solicitacao_by_id(solicitacao_id)
    if not sol or sol.psicologa_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Solicitação não encontrada.")
    store.update_solicitacao(
        sol.id,
        {
            "status": StatusSolicitacao.RECUSADA,
            "justificativa": payload.justificativa,
            "decidido_em": datetime.now(timezone.utc),
        },
    )
    return {"status": "recusada"}


@router.get("/pacientes/{paciente_id}/relatorios")
def listar_relatorios_paciente(
    paciente_id: int,
    current_user: UserDTO = Depends(require_psicologo),
    store: DataStore = Depends(get_store),
):
    paciente = store.get_user_by_id(paciente_id)
    if (
        not paciente
        or paciente.tipo != UserType.Paciente
        or paciente.psicologo_responsavel_id != current_user.id
    ):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paciente não encontrado.")

    consultas = store.list_consultas(paciente_id=paciente.id)
    relatorios = store.list_relatorios(paciente.id, psicologa_id=current_user.id)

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
    current_user: UserDTO = Depends(require_psicologo),
    store: DataStore = Depends(get_store),
):
    paciente = store.get_user_by_id(paciente_id)
    if (
        not paciente
        or paciente.tipo != UserType.Paciente
        or paciente.psicologo_responsavel_id != current_user.id
    ):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paciente não encontrado.")

    relatorio = store.create_relatorio(
        {
            "paciente_id": paciente.id,
            "psicologa_id": current_user.id,
            "consulta_id": payload.consulta_id,
            "titulo": payload.titulo.strip(),
            "conteudo_criptografado": cifrar_texto_lgpd(payload.conteudo),
        }
    )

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
