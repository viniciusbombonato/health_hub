from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import String, Text, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.engine import Base
from app.models.consulta import HorarioUTC


class RelatorioPaciente(Base):
    """Armazena relatórios clínicos com conteúdo criptografado em repouso (LGPD)."""

    __tablename__ = "relatorios_paciente"

    id: Mapped[int] = mapped_column(primary_key=True)
    paciente_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    psicologa_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    consulta_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("consultas.id"), nullable=True
    )

    titulo: Mapped[str] = mapped_column(String(160), nullable=False)
    conteudo_criptografado: Mapped[str] = mapped_column(Text, nullable=False)

    criado_em: Mapped[datetime] = mapped_column(
        HorarioUTC, default=lambda: datetime.now(timezone.utc), nullable=False
    )
    atualizado_em: Mapped[datetime] = mapped_column(
        HorarioUTC,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    paciente = relationship("User", foreign_keys=[paciente_id])
    psicologa = relationship("User", foreign_keys=[psicologa_id])
