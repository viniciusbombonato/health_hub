from datetime import datetime, timedelta, timezone
import logging
from typing import Optional
from apscheduler.schedulers.background import BackgroundScheduler

from app.db.store import DataStore, create_store
from app.models.consulta import Status
from app.services.configuracoes import obter_configuracao_efetiva
from app.services.whatsapp import processar_confirmacao_1d, processar_lembrete_2h

logger = logging.getLogger("health_hub.scheduler")
scheduler = BackgroundScheduler()

# Fallback em memória caso o backend NoCodeBackend ainda não possua a coluna lembrete_2h_enviado
_lembretes_2h_enviados_mem: set[tuple[int, str]] = set()


def verificar_e_enviar_lembretes_detalhado(
    store_override: Optional[DataStore] = None,
    agora_override: Optional[datetime] = None,
) -> dict[str, int]:
    """Executa as duas janelas automáticas: confirmação 1 dia antes e lembrete 2 horas antes."""
    confirmacoes_1d = 0
    lembretes_2h = 0

    if store_override is not None:
        store, db = store_override, None
    else:
        store, db = create_store()

    try:
        agora_utc = agora_override or datetime.now(timezone.utc)
        if agora_utc.tzinfo is None:
            agora_utc = agora_utc.replace(tzinfo=timezone.utc)

        limite_1d_utc = agora_utc + timedelta(hours=24)
        limite_2h_utc = agora_utc + timedelta(hours=2)

        consultas = store.list_consultas()
        cfg_cache: dict[int, dict] = {}

        def _get_cfg(psicologo_id: int) -> dict:
            if psicologo_id not in cfg_cache:
                cfg_cache[psicologo_id] = obter_configuracao_efetiva(store, psicologo_id)
            return cfg_cache[psicologo_id]

        # 1. Janela de 1 dia antes (2h < delta <= 24h): pede confirmação
        pendentes_1d = [
            c
            for c in consultas
            if c.status in (Status.CONFIRMADA, Status.PENDENTE_APROVACAO)
            and not c.lembrete_enviado
            and limite_2h_utc < c.data_hora_inicio <= limite_1d_utc
        ]
        for consulta in pendentes_1d:
            try:
                paciente = store.get_user_by_id(consulta.paciente_id)
                psicologa = store.get_user_by_id(consulta.psicologa_id)
                if not paciente or not psicologa:
                    continue
                cfg = _get_cfg(psicologa.id)
                if processar_confirmacao_1d(consulta, paciente, psicologa, cfg=cfg):
                    store.update_consulta(consulta.id, {"lembrete_enviado": True})
                    confirmacoes_1d += 1
            except Exception as exc:
                logger.error("Falha ao enviar confirmação 1d #%s: %s", consulta.id, type(exc).__name__)

        # 2. Janela de 2 horas antes (0 < delta <= 2h): apenas lembra da consulta
        pendentes_2h = [
            c
            for c in consultas
            if c.status == Status.CONFIRMADA
            and not c.lembrete_2h_enviado
            and (c.id, c.data_hora_inicio.isoformat()) not in _lembretes_2h_enviados_mem
            and agora_utc < c.data_hora_inicio <= limite_2h_utc
        ]
        for consulta in pendentes_2h:
            try:
                paciente = store.get_user_by_id(consulta.paciente_id)
                psicologa = store.get_user_by_id(consulta.psicologa_id)
                if not paciente or not psicologa:
                    continue
                cfg = _get_cfg(psicologa.id)
                if processar_lembrete_2h(consulta, paciente, psicologa, cfg=cfg):
                    store.update_consulta(consulta.id, {"lembrete_2h_enviado": True})
                    _lembretes_2h_enviados_mem.add((consulta.id, consulta.data_hora_inicio.isoformat()))
                    lembretes_2h += 1
            except Exception as exc:
                logger.error("Falha ao enviar lembrete 2h #%s: %s", consulta.id, type(exc).__name__)
    finally:
        if db is not None:
            db.close()

    return {"confirmacoes_1d": confirmacoes_1d, "lembretes_2h": lembretes_2h}


def verificar_e_enviar_lembretes() -> int:
    """Envia confirmações (1d antes) e lembretes (2h antes) e retorna o total enviado."""
    res = verificar_e_enviar_lembretes_detalhado()
    return res["confirmacoes_1d"] + res["lembretes_2h"]


def iniciar_agendador() -> None:
    if not scheduler.running:
        scheduler.add_job(
            verificar_e_enviar_lembretes,
            "interval",
            minutes=10,
            id="job_lembretes_whatsapp",
            replace_existing=True,
        )
        scheduler.start()


def parar_agendador() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)
