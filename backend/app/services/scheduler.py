from datetime import datetime, timedelta, timezone
import logging
from apscheduler.schedulers.background import BackgroundScheduler

from app.core.config import settings
from app.db.engine import SessionLocal
from app.models.consulta import Consultas, Status
from app.services.whatsapp import processar_lembrete_consulta

logger = logging.getLogger("health_hub.scheduler")
scheduler = BackgroundScheduler()


def verificar_e_enviar_lembretes() -> int:
    """Envia lembretes para consultas confirmadas dentro da janela configurada."""
    enviados = 0
    with SessionLocal() as db:
        agora_utc = datetime.now(timezone.utc)
        limite_utc = agora_utc + timedelta(hours=settings.REMINDER_LEAD_HOURS)
        pendentes = (
            db.query(Consultas)
            .filter(
                Consultas.status == Status.CONFIRMADA,
                Consultas.lembrete_enviado.is_(False),
                Consultas.data_hora_inicio >= agora_utc,
                Consultas.data_hora_inicio <= limite_utc,
            )
            .all()
        )
        for consulta in pendentes:
            try:
                if processar_lembrete_consulta(consulta):
                    consulta.lembrete_enviado = True
                    db.commit()
                    enviados += 1
            except Exception as exc:
                db.rollback()
                logger.error("Falha ao enviar lembrete #%s: %s", consulta.id, type(exc).__name__)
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
