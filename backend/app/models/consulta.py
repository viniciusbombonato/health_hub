from datetime import datetime, timezone
from enum import Enum as PyEnum
from typing import Optional
from sqlalchemy import String, Integer, ForeignKey, DateTime, Boolean, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import TypeDecorator

from app.db.engine import Base


class HorarioUTC(TypeDecorator):
    """Normaliza datetimes para UTC na escrita e restaura tzinfo=UTC na leitura (SQLite/Postgres)."""

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is not None:
            if value.tzinfo is None:
                value = value.replace(tzinfo=timezone.utc)
            return value.astimezone(timezone.utc)
        return value

    def process_result_value(self, value, dialect):
        if value is not None:
            if value.tzinfo is None:
                return value.replace(tzinfo=timezone.utc)
            return value.astimezone(timezone.utc)
        return value


class Status(PyEnum):
    PENDENTE_APROVACAO = "pendente_aprovacao"
    CONFIRMADA = "confirmada"
    RECUSADA = "recusada"
    REALIZADA = "realizada"
    CANCELADA = "cancelada"


class Consultas(Base):
    __tablename__ = "consultas"

    id: Mapped[int] = mapped_column(primary_key=True)
    psicologa_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    paciente_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)

    data_hora_inicio: Mapped[datetime] = mapped_column(HorarioUTC, index=True, nullable=False)
    data_hora_fim: Mapped[datetime] = mapped_column(HorarioUTC, index=True, nullable=False)

    status: Mapped[Status] = mapped_column(
        SQLEnum(Status, native_enum=False),
        default=Status.PENDENTE_APROVACAO,
        index=True,
        nullable=False,
    )
    link_reuniao: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    google_event_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    lembrete_enviado: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    lembrete_2h_enviado: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    justificativa_recusa: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    reagendamento_de_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    psicologa = relationship(
        "User", foreign_keys=[psicologa_id], back_populates="consultas_como_psicologa"
    )
    paciente = relationship(
        "User", foreign_keys=[paciente_id], back_populates="consultas_como_paciente"
    )
