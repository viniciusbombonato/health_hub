from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.security import decodificar_token_jwt
from app.db.store import DataStore, get_store
from app.models.consulta import Status
from app.schemas.domain import ConfirmacaoPublicaRequest

router = APIRouter(prefix="/public", tags=["Público"])


def _carregar_consulta_por_token(token: str, store: DataStore):
    payload = decodificar_token_jwt(token)
    if payload.get("purpose") != "confirmar_presenca":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Link de confirmação inválido.",
        )
    cid = payload.get("cid")
    pid = payload.get("pid")
    if cid is None or pid is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Token de confirmação incompleto.",
        )
    consulta = store.get_consulta_by_id(int(cid))
    if not consulta or consulta.paciente_id != int(pid):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Consulta não encontrada.",
        )
    paciente = store.get_user_by_id(consulta.paciente_id)
    psicologa = store.get_user_by_id(consulta.psicologa_id)
    if not paciente or not psicologa:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dados da consulta indisponíveis.",
        )
    return consulta, paciente, psicologa


@router.get("/confirmar-consulta")
def visualizar_confirmacao_consulta(
    token: str = Query(..., min_length=10),
    store: DataStore = Depends(get_store),
):
    """Retorna prévia segura da consulta sem alterar estado no banco (protege contra link-preview bots)."""
    consulta, paciente, psicologa = _carregar_consulta_por_token(token, store)
    pode_confirmar = consulta.status not in (Status.CANCELADA, Status.REALIZADA)
    return {
        "consulta_id": consulta.id,
        "paciente_nome": paciente.full_name,
        "psicologo_nome": psicologa.full_name,
        "data_hora_inicio": consulta.data_hora_inicio.isoformat(),
        "time_zone": paciente.time_zone,
        "status": consulta.status.value,
        "pode_confirmar": pode_confirmar,
    }


@router.post("/confirmar-consulta")
def confirmar_consulta_publica(
    payload: ConfirmacaoPublicaRequest,
    store: DataStore = Depends(get_store),
):
    """Confirma presença do paciente em 1 clique sem leitura de conversas no WhatsApp."""
    consulta, paciente, psicologa = _carregar_consulta_por_token(payload.token, store)
    if consulta.status in (Status.CANCELADA, Status.REALIZADA):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Esta consulta não pode mais ser confirmada por este link.",
        )
    if consulta.status != Status.CONFIRMADA:
        consulta = store.update_consulta(consulta.id, {"status": Status.CONFIRMADA}) or consulta
    return {
        "status": consulta.status.value,
        "consulta_id": consulta.id,
        "data_hora_inicio": consulta.data_hora_inicio.isoformat(),
        "time_zone": paciente.time_zone,
        "psicologo_nome": psicologa.full_name,
        "paciente_nome": paciente.full_name,
    }
