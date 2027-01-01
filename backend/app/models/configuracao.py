from typing import Optional
from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.engine import Base


class PsicologoConfiguracao(Base):
    """Armazena configurações de WhatsApp (cifradas) e templates personalizados do psicólogo."""

    __tablename__ = "psicologo_configuracoes"

    id: Mapped[int] = mapped_column(primary_key=True)
    psicologo_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"), unique=True, index=True, nullable=False
    )

    evolution_api_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    evolution_api_key_cifrada: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    evolution_instance: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)

    template_relatorio_md: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    template_msg_confirmacao_1d: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    template_msg_lembrete_2h: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    template_msg_confirmacao_prevista: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
