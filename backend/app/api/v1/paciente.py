from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import require_paciente
from app.db.engine import get_db
from app.models.consulta import Consultas, Status
from app.models.solicitacao_horario import SolicitacaoHorarioFixo, StatusSolicitacao
from app.models.user import RecorrenciaTipo, User
from app.schemas.domain import (
    ConsultaOut,
    ConsultaReagendarRequest,
    SolicitacaoHorarioFixoCreate,
    SolicitacaoHorarioFixoOut,
)
from app.services.agendamento import (
    resolver_link_meet,
    scheduling_lock,
    validar_regras_agendamento,
)

router = APIRouter(prefix="/paciente", tags=["Paciente"])


@router.get("/dashboard")
def paciente_dashboard(
    current_user: User = Depends(require_paciente),
    db: Session = Depends(get_db),
):
    agora_utc = datetime.now(timezone.utc)
    psicologo = (
        db.query(User).filter(User.id == current_user.psicologo_responsavel_id).first()
        if current_user.psicologo_responsavel_id
        else None
    )

    consultas = (
        db.query(Consultas)
        .filter(Consultas.paciente_id == current_user.id)
        .order_by(Consultas.data_hora_inicio.asc())
        .all()
    )

    futuras = [
        c
        for c in consultas
        if c.data_hora_inicio >= agora_utc
        and c.status in (Status.CONFIRMADA, Status.PENDENTE_APROVACAO)
    ]
    proxima = futuras[0] if futuras else None
    realizadas_count = sum(1 for c in consultas if c.status == Status.REALIZADA)

    solicitacao_pendente = (
        db.query(SolicitacaoHorarioFixo)
        .filter(
            SolicitacaoHorarioFixo.paciente_id == current_user.id,
            SolicitacaoHorarioFixo.status == StatusSolicitacao.PENDENTE,
        )
        .order_by(SolicitacaoHorarioFixo.criado_em.desc())
        .first()
    )

    def _to_out(c: Consultas) -> dict:
        out = ConsultaOut.model_validate(c).model_dump()
        out["psicologa_nome"] = psicologo.full_name if psicologo else None
        return out

    return {
        "paciente": {
            "id": current_user.id,
            "full_name": current_user.full_name,
            "time_zone": current_user.time_zone,
            "tipo_recorrencia": current_user.tipo_recorrencia.value if current_user.tipo_recorrencia else None,
            "dia_semana_fixo": current_user.dia_semana_fixo,
            "horario_fixo": current_user.horario_fixo,
        },
        "psicologo": {
            "id": psicologo.id,
            "full_name": psicologo.full_name,
        }
        if psicologo
        else None,
        "resumo": {
            "consultas_realizadas": realizadas_count,
            "consultas_futuras": len(futuras),
            "total_consultas": len(consultas),
        },
        "proxima_consulta": _to_out(proxima) if proxima else None,
        "consultas_futuras": [_to_out(c) for c in futuras],
        "solicitacao_horario_pendente": (
            SolicitacaoHorarioFixoOut.model_validate(solicitacao_pendente).model_dump()
            if solicitacao_pendente
            else None
        ),
    }


@router.post("/consultas/{consulta_id}/reagendar", response_model=ConsultaOut)
def solicitar_reagendamento_sessao(
    consulta_id: int,
    payload: ConsultaReagendarRequest,
    current_user: User = Depends(require_paciente),
    db: Session = Depends(get_db),
):
    consulta = (
        db.query(Consultas)
        .filter(Consultas.id == consulta_id, Consultas.paciente_id == current_user.id)
        .first()
    )
    if not consulta:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Consulta não encontrada.")
    if consulta.status not in (Status.CONFIRMADA, Status.PENDENTE_APROVACAO):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Apenas consultas confirmadas ou pendentes podem ser reagendadas.",
        )

    psicologa = db.query(User).filter(User.id == consulta.psicologa_id).first()
    if not psicologa:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Psicólogo não encontrado.")

    with scheduling_lock:
        fim_utc = validar_regras_agendamento(
            db=db,
            psicologa=psicologa,
            data_hora_inicio_solicitada=payload.data_hora_inicio,
            consulta_id_ignorar=consulta.id,
            exigir_antecedencia=True,
        )

        nova_proposta = Consultas(
            psicologa_id=psicologa.id,
            paciente_id=current_user.id,
            data_hora_inicio=payload.data_hora_inicio.astimezone(timezone.utc),
            data_hora_fim=fim_utc,
            status=Status.PENDENTE_APROVACAO,
            link_reuniao=consulta.link_reuniao or resolver_link_meet(current_user),
            reagendamento_de_id=consulta.id,
        )
        db.add(nova_proposta)
        db.commit()
        db.refresh(nova_proposta)
    return ConsultaOut.model_validate(nova_proposta)


@router.post("/consultas/{consulta_id}/cancelar", response_model=ConsultaOut)
def cancelar_sessao_paciente(
    consulta_id: int,
    current_user: User = Depends(require_paciente),
    db: Session = Depends(get_db),
):
    consulta = (
        db.query(Consultas)
        .filter(Consultas.id == consulta_id, Consultas.paciente_id == current_user.id)
        .first()
    )
    if not consulta:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Consulta não encontrada.")
    if consulta.status == Status.REALIZADA:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Não é possível cancelar uma consulta já realizada.",
        )
    consulta.status = Status.CANCELADA
    db.commit()
    db.refresh(consulta)
    return ConsultaOut.model_validate(consulta)


@router.post("/horario-fixo/solicitar", response_model=SolicitacaoHorarioFixoOut)
def solicitar_alteracao_horario_fixo(
    payload: SolicitacaoHorarioFixoCreate,
    current_user: User = Depends(require_paciente),
    db: Session = Depends(get_db),
):
    if payload.novo_tipo_recorrencia not in (RecorrenciaTipo.SEMANAL, RecorrenciaTipo.QUINZENAL):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Horário fixo deve ser semanal ou quinzenal.",
        )
    if not current_user.psicologo_responsavel_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Paciente sem psicólogo responsável vinculado.",
        )

    hora_int = int(payload.novo_horario.split(":")[0])
    if hora_int < 8 or hora_int >= 18:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Horário fixo deve estar entre 08:00 e 17:00.",
        )

    sol = SolicitacaoHorarioFixo(
        paciente_id=current_user.id,
        psicologa_id=current_user.psicologo_responsavel_id,
        novo_tipo_recorrencia=payload.novo_tipo_recorrencia,
        novo_dia_semana=payload.novo_dia_semana,
        novo_horario=payload.novo_horario,
        justificativa=payload.justificativa,
        status=StatusSolicitacao.PENDENTE,
    )
    db.add(sol)
    db.commit()
    db.refresh(sol)
    return SolicitacaoHorarioFixoOut.model_validate(sol)
