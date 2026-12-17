from datetime import date
from zoneinfo import available_timezones
import pycountry
from fastapi import APIRouter, Depends, Query

from app.core.security import get_current_user
from app.db.store import DataStore, UserDTO, get_store
from app.models.user import UserType
from app.services.agendamento import obter_horarios_disponiveis

router = APIRouter(prefix="/meta", tags=["Metadados"])

_PAISES = sorted(
    [{"codigo": p.alpha_2, "nome": p.name} for p in pycountry.countries if hasattr(p, "alpha_2")],
    key=lambda x: x["nome"],
)
_FUSOS = sorted(available_timezones())


@router.get("/paises")
def listar_paises():
    return _PAISES


@router.get("/fusos")
def listar_fusos():
    return _FUSOS


@router.get("/horarios-disponiveis")
def horarios_disponiveis(
    data: date = Query(...),
    psicologa_id: int | None = Query(default=None),
    current_user: UserDTO = Depends(get_current_user),
    store: DataStore = Depends(get_store),
):
    pid = psicologa_id or current_user.psicologo_responsavel_id or current_user.id
    psicologa = store.get_user_by_id(pid)
    if not psicologa or psicologa.tipo != UserType.Psicologo:
        return {"data": data.isoformat(), "horarios": []}
    return {"data": data.isoformat(), "horarios": obter_horarios_disponiveis(store, psicologa, data)}
