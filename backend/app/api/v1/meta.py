from datetime import date
from zoneinfo import available_timezones
import pycountry
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.engine import get_db
from app.models.user import User, UserType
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
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    pid = psicologa_id or current_user.psicologo_responsavel_id or current_user.id
    psicologa = db.query(User).filter(User.id == pid, User.tipo == UserType.Psicologo).first()
    if not psicologa:
        return {"data": data.isoformat(), "horarios": []}
    return {"data": data.isoformat(), "horarios": obter_horarios_disponiveis(db, psicologa, data)}
