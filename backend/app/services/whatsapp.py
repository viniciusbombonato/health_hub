import logging
import re
from typing import Optional
from zoneinfo import ZoneInfo
import httpx

from app.core.config import settings
from app.core.crypto import mascarar_telefone
from app.db.store import ConsultaDTO, UserDTO

logger = logging.getLogger("health_hub.whatsapp")


def evolution_configurada() -> bool:
    """Retorna True se URL, API Key e Instância da Evolution API estiverem definidas."""
    return bool(
        settings.EVOLUTION_API_URL
        and settings.EVOLUTION_API_KEY
        and settings.EVOLUTION_INSTANCE
    )


def _limpar_numero(telefone: str) -> str:
    return re.sub(r"\D", "", telefone)


def _formatar_data_hora_local(dt, time_zone: str) -> tuple[str, str, str]:
    fuso = ZoneInfo(time_zone)
    local = dt.astimezone(fuso)
    return local.strftime("%d/%m/%Y"), local.strftime("%H:%M"), local.tzname() or time_zone


def formatar_mensagem_lembrete(
    consulta: ConsultaDTO, paciente: UserDTO, psicologa: UserDTO
) -> str:
    """Monta mensagem de lembrete no fuso horário local do paciente."""
    data_str, hora_str, tz_str = _formatar_data_hora_local(
        consulta.data_hora_inicio, paciente.time_zone
    )
    link_info = f"\nLink do Google Meet: {consulta.link_reuniao}" if consulta.link_reuniao else ""
    return (
        f"Olá, {paciente.full_name}!\n\n"
        f"Lembrete da sua sessão com {psicologa.full_name}.\n"
        f"Data: {data_str}\n"
        f"Horário: {hora_str} ({tz_str})"
        f"{link_info}\n\n"
        f"Até logo!"
    )


def enviar_mensagem_whatsapp(telefone: str, mensagem: str) -> bool:
    """Envia mensagem via Evolution API ou simula em log mascarado (LGPD) em dev."""
    tel_mascarado = mascarar_telefone(telefone)
    if evolution_configurada():
        try:
            url = f"{settings.EVOLUTION_API_URL.rstrip('/')}/message/sendText/{settings.EVOLUTION_INSTANCE}"
            headers = {
                "apikey": settings.EVOLUTION_API_KEY,
                "Content-Type": "application/json",
            }
            numero_limpo = _limpar_numero(telefone)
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


def verificar_status_evolution() -> dict:
    """Consulta o estado da instância na Evolution API."""
    if not evolution_configurada():
        return {"configurada": False, "conectada": False, "estado": "simulacao"}

    url = f"{settings.EVOLUTION_API_URL.rstrip('/')}/instance/connectionState/{settings.EVOLUTION_INSTANCE}"
    try:
        resp = httpx.get(
            url,
            headers={"apikey": settings.EVOLUTION_API_KEY},
            timeout=6.0,
        )
        if resp.status_code == 200:
            data = resp.json()
            state = data.get("instance", {}).get("state") or data.get("state") or "unknown"
            return {
                "configurada": True,
                "conectada": state == "open",
                "estado": state,
            }
        return {"configurada": True, "conectada": False, "estado": f"erro_{resp.status_code}"}
    except Exception as exc:
        logger.warning("Falha ao checar status Evolution API: %s", type(exc).__name__)
        return {"configurada": True, "conectada": False, "estado": "inacessivel"}


def processar_lembrete_consulta(
    consulta: ConsultaDTO, paciente: UserDTO, psicologa: UserDTO
) -> bool:
    msg = formatar_mensagem_lembrete(consulta, paciente, psicologa)
    return enviar_mensagem_whatsapp(paciente.phone, msg)


def notificar_consulta_confirmada(
    consulta: ConsultaDTO, paciente: UserDTO, psicologa: UserDTO
) -> bool:
    data_str, hora_str, tz_str = _formatar_data_hora_local(
        consulta.data_hora_inicio, paciente.time_zone
    )
    link_info = f"\nLink do Google Meet: {consulta.link_reuniao}" if consulta.link_reuniao else ""
    msg = (
        f"Olá, {paciente.full_name}!\n\n"
        f"Sua consulta com {psicologa.full_name} foi CONFIRMADA.\n"
        f"Data: {data_str}\n"
        f"Horário: {hora_str} ({tz_str})"
        f"{link_info}"
    )
    return enviar_mensagem_whatsapp(paciente.phone, msg)


def notificar_consulta_recusada(
    consulta: ConsultaDTO,
    paciente: UserDTO,
    psicologa: UserDTO,
    justificativa: Optional[str] = None,
) -> bool:
    data_str, hora_str, tz_str = _formatar_data_hora_local(
        consulta.data_hora_inicio, paciente.time_zone
    )
    motivo = f"\nMotivo: {justificativa}" if justificativa else ""
    msg = (
        f"Olá, {paciente.full_name}.\n\n"
        f"Sua solicitação de horário com {psicologa.full_name} para {data_str} às {hora_str} ({tz_str}) não pôde ser aprovada."
        f"{motivo}\n\n"
        f"Acesse o Health Hub para escolher outro horário."
    )
    return enviar_mensagem_whatsapp(paciente.phone, msg)


def notificar_consulta_reagendada(
    consulta: ConsultaDTO, paciente: UserDTO, psicologa: UserDTO
) -> bool:
    data_str, hora_str, tz_str = _formatar_data_hora_local(
        consulta.data_hora_inicio, paciente.time_zone
    )
    link_info = f"\nLink do Google Meet: {consulta.link_reuniao}" if consulta.link_reuniao else ""
    msg = (
        f"Olá, {paciente.full_name}!\n\n"
        f"Sua consulta com {psicologa.full_name} foi reagendada.\n"
        f"Nova data: {data_str}\n"
        f"Novo horário: {hora_str} ({tz_str})"
        f"{link_info}"
    )
    return enviar_mensagem_whatsapp(paciente.phone, msg)


def notificar_consulta_cancelada(
    consulta: ConsultaDTO, destinatario: UserDTO, autor_nome: str
) -> bool:
    data_str, hora_str, tz_str = _formatar_data_hora_local(
        consulta.data_hora_inicio, destinatario.time_zone
    )
    msg = (
        f"Olá, {destinatario.full_name}.\n\n"
        f"A consulta de {data_str} às {hora_str} ({tz_str}) foi cancelada por {autor_nome}."
    )
    return enviar_mensagem_whatsapp(destinatario.phone, msg)


def notificar_horario_fixo_decisao(
    paciente: UserDTO,
    psicologa: UserDTO,
    aprovada: bool,
    justificativa: Optional[str] = None,
) -> bool:
    if aprovada:
        msg = (
            f"Olá, {paciente.full_name}!\n\n"
            f"{psicologa.full_name} aprovou sua alteração de horário fixo no Health Hub. "
            f"Suas próximas sessões já estão atualizadas no painel."
        )
    else:
        motivo = f"\nMotivo: {justificativa}" if justificativa else ""
        msg = (
            f"Olá, {paciente.full_name}.\n\n"
            f"Sua solicitação de alteração de horário fixo com {psicologa.full_name} não foi aprovada.{motivo}"
        )
    return enviar_mensagem_whatsapp(paciente.phone, msg)


def notificar_psicologa_solicitacao(
    psicologa: UserDTO, paciente: UserDTO, resumo: str
) -> bool:
    msg = (
        f"Health Hub - Nova solicitação de {paciente.full_name}:\n"
        f"{resumo}\n\n"
        f"Acesse o painel para aprovar ou recusar."
    )
    return enviar_mensagem_whatsapp(psicologa.phone, msg)


def notificar_sugestao_horarios(
    paciente: UserDTO,
    psicologa: UserDTO,
    opcao_1,
    opcao_2,
    mensagem_extra: Optional[str] = None,
) -> bool:
    d1, h1, tz1 = _formatar_data_hora_local(opcao_1, paciente.time_zone)
    d2, h2, tz2 = _formatar_data_hora_local(opcao_2, paciente.time_zone)
    extra = f"\n\nObs.: {mensagem_extra}" if mensagem_extra else ""
    msg = (
        f"Olá, {paciente.full_name}!\n\n"
        f"{psicologa.full_name} sugeriu duas opções de horário para sua sessão:\n"
        f"1) {d1} às {h1} ({tz1})\n"
        f"2) {d2} às {h2} ({tz2})"
        f"{extra}\n\n"
        f"Por favor, responda por aqui ou acesse o Health Hub para confirmar."
    )
    return enviar_mensagem_whatsapp(paciente.phone, msg)
