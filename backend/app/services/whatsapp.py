import logging
from zoneinfo import ZoneInfo
import httpx

from app.core.config import settings
from app.core.crypto import mascarar_telefone
from app.db.store import ConsultaDTO, UserDTO

logger = logging.getLogger("health_hub.whatsapp")


def formatar_mensagem_lembrete(
    consulta: ConsultaDTO, paciente: UserDTO, psicologa: UserDTO
) -> str:
    """Monta mensagem de lembrete no fuso horário local do paciente."""
    fuso_paciente = ZoneInfo(paciente.time_zone)
    inicio_local = consulta.data_hora_inicio.astimezone(fuso_paciente)

    link_info = f"\nLink de atendimento: {consulta.link_reuniao}" if consulta.link_reuniao else ""
    return (
        f"Olá, {paciente.full_name}!\n\n"
        f"Lembrete da sua sessão com {psicologa.full_name}.\n"
        f"Data: {inicio_local.strftime('%d/%m/%Y')}\n"
        f"Horário: {inicio_local.strftime('%H:%M')} ({inicio_local.tzname()})"
        f"{link_info}\n\n"
        f"Até logo!"
    )


def enviar_mensagem_whatsapp(telefone: str, mensagem: str) -> bool:
    """Envia mensagem via Evolution API ou simula em log mascarado (LGPD) em dev."""
    tel_mascarado = mascarar_telefone(telefone)
    if settings.EVOLUTION_API_URL and settings.EVOLUTION_API_KEY and settings.EVOLUTION_INSTANCE:
        try:
            url = f"{settings.EVOLUTION_API_URL.rstrip('/')}/message/sendText/{settings.EVOLUTION_INSTANCE}"
            headers = {
                "apikey": settings.EVOLUTION_API_KEY,
                "Content-Type": "application/json",
            }
            numero_limpo = telefone.replace("+", "").replace(" ", "").replace("-", "")
            resp = httpx.post(
                url,
                json={"number": numero_limpo, "text": mensagem},
                headers=headers,
                timeout=10.0,
            )
            if resp.status_code in (200, 201):
                logger.info("WhatsApp enviado via Evolution API para %s", tel_mascarado)
                return True
            logger.error("Erro Evolution API (%s) para %s", resp.status_code, tel_mascarado)
            return False
        except Exception as exc:
            logger.error("Exceção Evolution API para %s: %s", tel_mascarado, type(exc).__name__)
            return False

    logger.info("[WHATSAPP SIMULADO] Destinatário: %s", tel_mascarado)
    return True


def processar_lembrete_consulta(
    consulta: ConsultaDTO, paciente: UserDTO, psicologa: UserDTO
) -> bool:
    msg = formatar_mensagem_lembrete(consulta, paciente, psicologa)
    return enviar_mensagem_whatsapp(paciente.phone, msg)
