import logging
from typing import Optional
from urllib.parse import urlencode
import uuid
import httpx

from app.core.config import settings
from app.core.crypto import decifrar_texto_lgpd
from app.db.store import ConsultaDTO, UserDTO

logger = logging.getLogger("health_hub.meet")

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_CALENDAR_EVENTS_URL = "https://www.googleapis.com/calendar/v3/calendars/primary/events"
GOOGLE_CALENDAR_SCOPE = "https://www.googleapis.com/auth/calendar.events"


def google_oauth_configurado() -> bool:
    """Retorna True se as credenciais OAuth2 do Google estiverem configuradas."""
    return bool(
        settings.GOOGLE_CLIENT_ID
        and settings.GOOGLE_CLIENT_SECRET
        and settings.GOOGLE_REDIRECT_URI
    )


def gerar_url_autorizacao_google(state: str) -> str:
    """Monta a URL de consentimento OAuth2 do Google Calendar/Meet."""
    params = {
        "client_id": settings.GOOGLE_CLIENT_ID,
        "redirect_uri": settings.GOOGLE_REDIRECT_URI,
        "response_type": "code",
        "scope": GOOGLE_CALENDAR_SCOPE,
        "access_type": "offline",
        "prompt": "consent",
        "state": state,
    }
    return f"{GOOGLE_AUTH_URL}?{urlencode(params)}"


def trocar_codigo_por_refresh_token(code: str) -> str:
    """Troca o authorization code do callback OAuth2 por um refresh_token."""
    resp = httpx.post(
        GOOGLE_TOKEN_URL,
        data={
            "code": code,
            "client_id": settings.GOOGLE_CLIENT_ID,
            "client_secret": settings.GOOGLE_CLIENT_SECRET,
            "redirect_uri": settings.GOOGLE_REDIRECT_URI,
            "grant_type": "authorization_code",
        },
        timeout=15.0,
    )
    if resp.status_code != 200:
        logger.error("Falha ao trocar code Google OAuth (%s)", resp.status_code)
        raise ValueError("Não foi possível obter o token do Google.")
    data = resp.json()
    refresh_token = data.get("refresh_token")
    if not refresh_token:
        raise ValueError("Google não retornou refresh_token. Revogue o acesso e tente novamente.")
    return refresh_token


def _obter_access_token(refresh_token_cifrado: Optional[str]) -> Optional[str]:
    if not refresh_token_cifrado or not google_oauth_configurado():
        return None
    try:
        refresh_token = decifrar_texto_lgpd(refresh_token_cifrado)
        resp = httpx.post(
            GOOGLE_TOKEN_URL,
            data={
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET,
                "refresh_token": refresh_token,
                "grant_type": "refresh_token",
            },
            timeout=10.0,
        )
        if resp.status_code == 200:
            return resp.json().get("access_token")
        logger.error("Erro ao renovar access_token Google (%s)", resp.status_code)
    except Exception as exc:
        logger.error("Exceção ao renovar access_token Google: %s", type(exc).__name__)
    return None


def _extrair_link_meet(event_data: dict) -> Optional[str]:
    if event_data.get("hangoutLink"):
        return event_data["hangoutLink"]
    entry_points = event_data.get("conferenceData", {}).get("entryPoints", [])
    for ep in entry_points:
        if ep.get("entryPointType") == "video" and ep.get("uri"):
            return ep["uri"]
    return None


def criar_evento_meet(
    consulta: ConsultaDTO,
    paciente: UserDTO,
    psicologa: UserDTO,
    fallback_link: Optional[str] = None,
) -> tuple[str, Optional[str]]:
    """Cria evento no Google Calendar com Google Meet único; faz fallback seguro se offline."""
    link_padrao = (
        fallback_link
        or (paciente.link_meet_padrao.strip() if paciente.link_meet_padrao else None)
        or settings.MEET_FALLBACK_URL
    )
    access_token = _obter_access_token(psicologa.google_refresh_token_cifrado)
    if not access_token:
        return link_padrao, None

    payload = {
        "summary": f"Sessão de Psicologia - {paciente.full_name}",
        "description": f"Atendimento clínico via Health Hub (Consulta #{consulta.id}).",
        "start": {"dateTime": consulta.data_hora_inicio.isoformat(), "timeZone": "UTC"},
        "end": {"dateTime": consulta.data_hora_fim.isoformat(), "timeZone": "UTC"},
        "conferenceData": {
            "createRequest": {
                "requestId": f"hh-{consulta.id}-{uuid.uuid4().hex[:8]}",
                "conferenceSolutionKey": {"type": "hangoutsMeet"},
            }
        },
    }
    try:
        resp = httpx.post(
            f"{GOOGLE_CALENDAR_EVENTS_URL}?conferenceDataVersion=1",
            json=payload,
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=15.0,
        )
        if resp.status_code in (200, 201):
            data = resp.json()
            meet_link = _extrair_link_meet(data) or link_padrao
            event_id = data.get("id")
            logger.info("Evento Google Meet criado para consulta #%s", consulta.id)
            return meet_link, event_id
        logger.error("Erro ao criar evento Google Calendar (%s)", resp.status_code)
    except Exception as exc:
        logger.error("Exceção ao criar evento Google Calendar: %s", type(exc).__name__)

    return link_padrao, None


def atualizar_evento_meet(
    consulta: ConsultaDTO,
    paciente: UserDTO,
    psicologa: UserDTO,
) -> Optional[str]:
    """Atualiza data/hora do evento existente no Google Calendar ao reagendar."""
    if not consulta.google_event_id:
        return None
    access_token = _obter_access_token(psicologa.google_refresh_token_cifrado)
    if not access_token:
        return None

    payload = {
        "summary": f"Sessão de Psicologia - {paciente.full_name}",
        "start": {"dateTime": consulta.data_hora_inicio.isoformat(), "timeZone": "UTC"},
        "end": {"dateTime": consulta.data_hora_fim.isoformat(), "timeZone": "UTC"},
    }
    try:
        resp = httpx.patch(
            f"{GOOGLE_CALENDAR_EVENTS_URL}/{consulta.google_event_id}?conferenceDataVersion=1",
            json=payload,
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=15.0,
        )
        if resp.status_code == 200:
            logger.info("Evento Google Calendar atualizado para consulta #%s", consulta.id)
            return _extrair_link_meet(resp.json())
        logger.error("Erro ao atualizar evento Google Calendar (%s)", resp.status_code)
    except Exception as exc:
        logger.error("Exceção ao atualizar evento Google Calendar: %s", type(exc).__name__)
    return None


def cancelar_evento_meet(consulta: ConsultaDTO, psicologa: UserDTO) -> bool:
    """Remove o evento no Google Calendar quando a consulta é cancelada ou recusada."""
    if not consulta.google_event_id:
        return False
    access_token = _obter_access_token(psicologa.google_refresh_token_cifrado)
    if not access_token:
        return False

    try:
        resp = httpx.delete(
            f"{GOOGLE_CALENDAR_EVENTS_URL}/{consulta.google_event_id}",
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=10.0,
        )
        if resp.status_code in (200, 204, 410):
            logger.info("Evento Google Calendar removido para consulta #%s", consulta.id)
            return True
        logger.error("Erro ao remover evento Google Calendar (%s)", resp.status_code)
    except Exception as exc:
        logger.error("Exceção ao remover evento Google Calendar: %s", type(exc).__name__)
    return False
