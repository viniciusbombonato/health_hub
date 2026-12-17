from datetime import datetime, timedelta, timezone
import logging
from apscheduler.schedulers.background import BackgroundScheduler

from app.core.config import settings
from app.db.store import create_store
from app.models.consulta import Status
from app.services.whatsapp import processar_lembrete_consulta

logger = logging.getLogger("health_hub.scheduler")
scheduler = BackgroundScheduler()


def verificar_e_enviar_lembretes() -> int:
    """Envia lembretes para consultas confirmadas dentro da janela configurada."""
    enviados = 0
    store, db = create_store()
    try:
        agora_utc = datetime.now(timezone.utc)
        limite_utc = agora_utc + timedelta(hours=settings.REMINDER_LEAD_HOURS)
        pendentes = [
            c
            for c in store.list_consultas()
            if c.status == Status.CONFIRMADA
            and not c.lembrete_enviado
            and agora_utc <= c.data_hora_inicio <= limite_utc
        ]
        for consulta in pendentes:
            try:
                paciente = store.get_user_by_id(consulta.paciente_id)
                psicologa = store.get_user_by_id(consulta.psicologa_id)
                if not paciente or not psicologa:
                    continue
                if processar_lembrete_consulta(consulta, paciente, psicologa):
                    store.update_consulta(consulta.id, {"lembrete_enviado": True})
                    enviados += 1
            except Exception as exc:
                logger.error("Falha ao enviar lembrete #%s: %s", consulta.id, type(exc).__name__)
    finally:
        if db is not None:
            db.close()
    return enviados


def iniciar_agendador() -> None:
    if not scheduler.running:
        scheduler.add_job(
            verificar_e_enviar_lembretes,
            "interval",
            minutes=30,
            id="job_lembretes_whatsapp",
            replace_existing=True,
        )
        scheduler.start()


def parar_agendador() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)
