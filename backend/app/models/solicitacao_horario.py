from datetime import datetime, timezone
from enum import Enum as PyEnum
from typing import Optional
from sqlalchemy import String, Integer, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.engine import Base
from app.models.consulta import HorarioUTC
from app.models.user import RecorrenciaTipo


class StatusSolicitacao(PyEnum):
    PENDENTE = "pendente"
    APROVADA = "aprovada"
    RECUSADA = "recusada"


class SolicitacaoHorarioFixo(Base):
    __tablename__ = "solicitacoes_horario_fixo"

    id: Mapped[int] = mapped_column(primary_key=True)
    paciente_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    psicologa_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)

    novo_tipo_recorrencia: Mapped[RecorrenciaTipo] = mapped_column(
        SQLEnum(RecorrenciaTipo, native_enum=False), nullable=False
    )
    novo_dia_semana: Mapped[int] = mapped_column(Integer, nullable=False)
    novo_horario: Mapped[str] = mapped_column(String(10), nullable=False)

    status: Mapped[StatusSolicitacao] = mapped_column(
        SQLEnum(StatusSolicitacao, native_enum=False),
        default=StatusSolicitacao.PENDENTE,
        nullable=False,
        index=True,
    )
    justificativa: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    criado_em: Mapped[datetime] = mapped_column(
        HorarioUTC, default=lambda: datetime.now(timezone.utc), nullable=False
    )
    decidido_em: Mapped[Optional[datetime]] = mapped_column(HorarioUTC, nullable=True)

    paciente = relationship("User", foreign_keys=[paciente_id])
    psicologa = relationship("User", foreign_keys=[psicologa_id])
