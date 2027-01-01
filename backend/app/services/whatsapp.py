from datetime import datetime, timedelta
import logging
import re
from typing import Optional
from zoneinfo import ZoneInfo
import httpx

from app.core.config import settings
from app.core.crypto import mascarar_telefone
from app.core.security import criar_token_jwt
from app.db.store import ConsultaDTO, UserDTO
from app.services.configuracoes import (
    DEFAULT_TEMPLATE_MSG_CONFIRMACAO_1D,
    DEFAULT_TEMPLATE_MSG_CONFIRMACAO_PREVISTA,
    DEFAULT_TEMPLATE_MSG_LEMBRETE_2H,
    renderizar_template,
)

logger = logging.getLogger("health_hub.whatsapp")


def _resolver_evo_cfg(evo_cfg: Optional[dict] = None) -> tuple[str, str, str]:
    url = (evo_cfg or {}).get("evolution_api_url") or settings.EVOLUTION_API_URL
    key = (evo_cfg or {}).get("evolution_api_key") or settings.EVOLUTION_API_KEY
    inst = (evo_cfg or {}).get("evolution_instance") or settings.EVOLUTION_INSTANCE
    return (url or "").strip(), (key or "").strip(), (inst or "").strip()


def evolution_configurada(evo_cfg: Optional[dict] = None) -> bool:
    """Retorna True se URL, API Key e Instância da Evolution API estiverem definidas."""
    url, key, inst = _resolver_evo_cfg(evo_cfg)
    return bool(url and key and inst)


def _limpar_numero(telefone: str) -> str:
    return re.sub(r"\D", "", telefone)


def _formatar_data_hora_local(dt: datetime, time_zone: str) -> tuple[str, str, str]:
    fuso = ZoneInfo(time_zone)
    local = dt.astimezone(fuso)
    return local.strftime("%d/%m/%Y"), local.strftime("%H:%M"), local.tzname() or time_zone


def gerar_token_confirmacao_consulta(consulta_id: int, paciente_id: int) -> str:
    """Gera token JWT assinado para confirmação não invasiva em 1 clique."""
    return criar_token_jwt(
        {"purpose": "confirmar_presenca", "cid": consulta_id, "pid": paciente_id},
        expires_delta=timedelta(hours=72),
    )


def gerar_link_confirmacao_consulta(consulta_id: int, paciente_id: int) -> str:
    """Monta URL pública de confirmação em 1 clique."""
    token = gerar_token_confirmacao_consulta(consulta_id, paciente_id)
    return f"{settings.FRONTEND_URL.rstrip('/')}/confirmar-consulta?token={token}"


def formatar_mensagem_confirmacao_prevista(
    data_hora_inicio: datetime,
    paciente: UserDTO,
    psicologa: UserDTO,
    link_confirmacao: str = "(link de confirmação gerado no envio)",
    template: Optional[str] = None,
) -> str:
    """Monta mensagem curta pedindo confirmação para uma sessão prevista/recorrente."""
    data_str, hora_str, _tz_str = _formatar_data_hora_local(data_hora_inicio, paciente.time_zone)
    tpl = (template or "").strip() or DEFAULT_TEMPLATE_MSG_CONFIRMACAO_PREVISTA
    return renderizar_template(
        tpl,
        {
            "paciente_nome": paciente.full_name,
            "psicologo_nome": psicologa.full_name,
            "data": data_str,
            "hora": hora_str,
            "link_confirmacao": link_confirmacao,
        },
    )


def formatar_mensagem_confirmacao_1d(
    consulta: ConsultaDTO,
    paciente: UserDTO,
    psicologa: UserDTO,
    link_confirmacao: Optional[str] = None,
    template: Optional[str] = None,
) -> str:
    """Monta mensagem curta de 1 dia antes pedindo confirmação."""
    data_str, hora_str, _tz_str = _formatar_data_hora_local(
        consulta.data_hora_inicio, paciente.time_zone
    )
    link = link_confirmacao or gerar_link_confirmacao_consulta(consulta.id, paciente.id)
    tpl = (template or "").strip() or DEFAULT_TEMPLATE_MSG_CONFIRMACAO_1D
    return renderizar_template(
        tpl,
        {
            "paciente_nome": paciente.full_name,
            "psicologo_nome": psicologa.full_name,
            "data": data_str,
            "hora": hora_str,
            "link_confirmacao": link,
        },
    )


def formatar_mensagem_lembrete_2h(
    consulta: ConsultaDTO,
    paciente: UserDTO,
    psicologa: UserDTO,
    template: Optional[str] = None,
) -> str:
    """Monta mensagem curta de 2 horas antes apenas lembrando da consulta."""
    data_str, hora_str, _tz_str = _formatar_data_hora_local(
        consulta.data_hora_inicio, paciente.time_zone
    )
    tpl = (template or "").strip() or DEFAULT_TEMPLATE_MSG_LEMBRETE_2H
    return renderizar_template(
        tpl,
        {
            "paciente_nome": paciente.full_name,
            "psicologo_nome": psicologa.full_name,
            "data": data_str,
            "hora": hora_str,
        },
    )


def formatar_mensagem_lembrete(
    consulta: ConsultaDTO, paciente: UserDTO, psicologa: UserDTO
) -> str:
    """Monta mensagem de lembrete no fuso horário local do paciente."""
    data_str, hora_str, tz_str = _formatar_data_hora_local(
        consulta.data_hora_inicio, paciente.time_zone
    )
    return (
        f"Olá, {paciente.full_name}!\n\n"
        f"Lembrete da sua sessão com {psicologa.full_name}.\n"
        f"Data: {data_str}\n"
        f"Horário: {hora_str} ({tz_str})\n\n"
        f"Até logo!"
    )


def enviar_mensagem_whatsapp(
    telefone: str, mensagem: str, evo_cfg: Optional[dict] = None
) -> bool:
    """Envia mensagem via Evolution API ou simula em log mascarado (LGPD) em dev."""
    tel_mascarado = mascarar_telefone(telefone)
    if evolution_configurada(evo_cfg):
        url_base, api_key, instance = _resolver_evo_cfg(evo_cfg)
        try:
            url = f"{url_base.rstrip('/')}/message/sendText/{instance}"
            headers = {
                "apikey": api_key,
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


def verificar_status_evolution(evo_cfg: Optional[dict] = None) -> dict:
    """Consulta o estado da instância na Evolution API."""
    if not evolution_configurada(evo_cfg):
        return {"configurada": False, "conectada": False, "estado": "simulacao"}

    url_base, api_key, instance = _resolver_evo_cfg(evo_cfg)
    url = f"{url_base.rstrip('/')}/instance/connectionState/{instance}"
    try:
        resp = httpx.get(
            url,
            headers={"apikey": api_key},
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


def processar_confirmacao_1d(
    consulta: ConsultaDTO,
    paciente: UserDTO,
    psicologa: UserDTO,
    cfg: Optional[dict] = None,
) -> bool:
    tpl = (cfg or {}).get("template_msg_confirmacao_1d")
    msg = formatar_mensagem_confirmacao_1d(consulta, paciente, psicologa, template=tpl)
    return enviar_mensagem_whatsapp(paciente.phone, msg, evo_cfg=cfg)


def processar_lembrete_2h(
    consulta: ConsultaDTO,
    paciente: UserDTO,
    psicologa: UserDTO,
    cfg: Optional[dict] = None,
) -> bool:
    tpl = (cfg or {}).get("template_msg_lembrete_2h")
    msg = formatar_mensagem_lembrete_2h(consulta, paciente, psicologa, template=tpl)
    return enviar_mensagem_whatsapp(paciente.phone, msg, evo_cfg=cfg)


def processar_lembrete_consulta(
    consulta: ConsultaDTO,
    paciente: UserDTO,
    psicologa: UserDTO,
    cfg: Optional[dict] = None,
) -> bool:
    msg = formatar_mensagem_lembrete(consulta, paciente, psicologa)
    return enviar_mensagem_whatsapp(paciente.phone, msg, evo_cfg=cfg)


def notificar_consulta_confirmada(
    consulta: ConsultaDTO,
    paciente: UserDTO,
    psicologa: UserDTO,
    cfg: Optional[dict] = None,
) -> bool:
    data_str, hora_str, tz_str = _formatar_data_hora_local(
        consulta.data_hora_inicio, paciente.time_zone
    )
    msg = (
        f"Olá, {paciente.full_name}!\n\n"
        f"Sua consulta com {psicologa.full_name} foi CONFIRMADA.\n"
        f"Data: {data_str}\n"
        f"Horário: {hora_str} ({tz_str})"
    )
    return enviar_mensagem_whatsapp(paciente.phone, msg, evo_cfg=cfg)


def notificar_consulta_recusada(
    consulta: ConsultaDTO,
    paciente: UserDTO,
    psicologa: UserDTO,
    justificativa: Optional[str] = None,
    cfg: Optional[dict] = None,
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
    return enviar_mensagem_whatsapp(paciente.phone, msg, evo_cfg=cfg)


def notificar_consulta_reagendada(
    consulta: ConsultaDTO,
    paciente: UserDTO,
    psicologa: UserDTO,
    cfg: Optional[dict] = None,
) -> bool:
    data_str, hora_str, tz_str = _formatar_data_hora_local(
        consulta.data_hora_inicio, paciente.time_zone
    )
    msg = (
        f"Olá, {paciente.full_name}!\n\n"
        f"Sua consulta com {psicologa.full_name} foi reagendada.\n"
        f"Nova data: {data_str}\n"
        f"Novo horário: {hora_str} ({tz_str})"
    )
    return enviar_mensagem_whatsapp(paciente.phone, msg, evo_cfg=cfg)


def notificar_consulta_cancelada(
    consulta: ConsultaDTO,
    destinatario: UserDTO,
    autor_nome: str,
    cfg: Optional[dict] = None,
) -> bool:
    data_str, hora_str, tz_str = _formatar_data_hora_local(
        consulta.data_hora_inicio, destinatario.time_zone
    )
    msg = (
        f"Olá, {destinatario.full_name}.\n\n"
        f"A consulta de {data_str} às {hora_str} ({tz_str}) foi cancelada por {autor_nome}."
    )
    return enviar_mensagem_whatsapp(destinatario.phone, msg, evo_cfg=cfg)


def notificar_horario_fixo_decisao(
    paciente: UserDTO,
    psicologa: UserDTO,
    aprovada: bool,
    justificativa: Optional[str] = None,
    cfg: Optional[dict] = None,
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
    return enviar_mensagem_whatsapp(paciente.phone, msg, evo_cfg=cfg)


def notificar_psicologa_solicitacao(
    psicologa: UserDTO,
    paciente: UserDTO,
    resumo: str,
    cfg: Optional[dict] = None,
) -> bool:
    msg = (
        f"Health Hub - Nova solicitação de {paciente.full_name}:\n"
        f"{resumo}\n\n"
        f"Acesse o painel para aprovar ou recusar."
    )
    return enviar_mensagem_whatsapp(psicologa.phone, msg, evo_cfg=cfg)


def notificar_sugestao_horarios(
    paciente: UserDTO,
    psicologa: UserDTO,
    opcao_1: datetime,
    opcao_2: datetime,
    mensagem_extra: Optional[str] = None,
    cfg: Optional[dict] = None,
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
    return enviar_mensagem_whatsapp(paciente.phone, msg, evo_cfg=cfg)
