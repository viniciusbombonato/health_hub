from datetime import datetime, timezone
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status

from app.core.security import require_paciente
from app.db.store import ConsultaDTO, DataStore, UserDTO, get_store
from app.models.consulta import Status
from app.models.solicitacao_horario import StatusSolicitacao
from app.models.user import RecorrenciaTipo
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
from app.services.meet import cancelar_evento_meet
from app.services.whatsapp import (
    notificar_consulta_cancelada,
    notificar_psicologa_solicitacao,
)

router = APIRouter(prefix="/paciente", tags=["Paciente"])


@router.get("/dashboard")
def paciente_dashboard(
    current_user: UserDTO = Depends(require_paciente),
    store: DataStore = Depends(get_store),
):
    agora_utc = datetime.now(timezone.utc)
    psicologo = (
        store.get_user_by_id(current_user.psicologo_responsavel_id)
        if current_user.psicologo_responsavel_id
        else None
    )

    consultas = store.list_consultas(paciente_id=current_user.id)
    futuras = [
        c
        for c in consultas
        if c.data_hora_inicio >= agora_utc
        and c.status in (Status.CONFIRMADA, Status.PENDENTE_APROVACAO)
    ]
    proxima = futuras[0] if futuras else None
    realizadas_count = sum(1 for c in consultas if c.status == Status.REALIZADA)

    sols = store.list_solicitacoes(
        paciente_id=current_user.id, status=StatusSolicitacao.PENDENTE
    )
    solicitacao_pendente = sols[0] if sols else None

    def _to_out(c: ConsultaDTO) -> dict:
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
        "psicologo": {"id": psicologo.id, "full_name": psicologo.full_name} if psicologo else None,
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
    background_tasks: BackgroundTasks,
    current_user: UserDTO = Depends(require_paciente),
    store: DataStore = Depends(get_store),
):
    consulta = store.get_consulta_by_id(consulta_id)
    if not consulta or consulta.paciente_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Consulta não encontrada.")
    if consulta.status not in (Status.CONFIRMADA, Status.PENDENTE_APROVACAO):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Apenas consultas confirmadas ou pendentes podem ser reagendadas.",
        )

    psicologa = store.get_user_by_id(consulta.psicologa_id)
    if not psicologa:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Psicólogo não encontrado.")

    with scheduling_lock:
        fim_utc = validar_regras_agendamento(
            store=store,
            psicologa=psicologa,
            data_hora_inicio_solicitada=payload.data_hora_inicio,
            consulta_id_ignorar=consulta.id,
            exigir_antecedencia=True,
        )

        nova_proposta = store.create_consulta(
            {
                "psicologa_id": psicologa.id,
                "paciente_id": current_user.id,
                "data_hora_inicio": payload.data_hora_inicio.astimezone(timezone.utc),
                "data_hora_fim": fim_utc,
                "status": Status.PENDENTE_APROVACAO,
                "link_reuniao": consulta.link_reuniao or resolver_link_meet(current_user),
                "reagendamento_de_id": consulta.id,
            }
        )
    background_tasks.add_task(
        notificar_psicologa_solicitacao,
        psicologa,
        current_user,
        "Solicitação de reagendamento de sessão",
    )
    return ConsultaOut.model_validate(nova_proposta)


@router.post("/consultas/{consulta_id}/cancelar", response_model=ConsultaOut)
def cancelar_sessao_paciente(
    consulta_id: int,
    background_tasks: BackgroundTasks,
    current_user: UserDTO = Depends(require_paciente),
    store: DataStore = Depends(get_store),
):
    consulta = store.get_consulta_by_id(consulta_id)
    if not consulta or consulta.paciente_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Consulta não encontrada.")
    if consulta.status == Status.REALIZADA:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Não é possível cancelar uma consulta já realizada.",
        )
    psicologa = store.get_user_by_id(consulta.psicologa_id)
    if psicologa and consulta.google_event_id:
        cancelar_evento_meet(consulta, psicologa)
    atualizada = store.update_consulta(consulta.id, {"status": Status.CANCELADA})
    if psicologa:
        background_tasks.add_task(
            notificar_consulta_cancelada,
            atualizada,
            psicologa,
            current_user.full_name,
        )
    return ConsultaOut.model_validate(atualizada)


@router.post("/horario-fixo/solicitar", response_model=SolicitacaoHorarioFixoOut)
def solicitar_alteracao_horario_fixo(
    payload: SolicitacaoHorarioFixoCreate,
    background_tasks: BackgroundTasks,
    current_user: UserDTO = Depends(require_paciente),
    store: DataStore = Depends(get_store),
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

    sol = store.create_solicitacao(
        {
            "paciente_id": current_user.id,
            "psicologa_id": current_user.psicologo_responsavel_id,
            "novo_tipo_recorrencia": payload.novo_tipo_recorrencia,
            "novo_dia_semana": payload.novo_dia_semana,
            "novo_horario": payload.novo_horario,
            "justificativa": payload.justificativa,
            "status": StatusSolicitacao.PENDENTE,
        }
    )
    psicologa = store.get_user_by_id(current_user.psicologo_responsavel_id)
    if psicologa:
        background_tasks.add_task(
            notificar_psicologa_solicitacao,
            psicologa,
            current_user,
            f"Alteração de horário fixo ({payload.novo_tipo_recorrencia.value} às {payload.novo_horario})",
        )
    return SolicitacaoHorarioFixoOut.model_validate(sol)
