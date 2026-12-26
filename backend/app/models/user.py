from enum import Enum as PyEnum
from typing import Optional
from sqlalchemy import String, Integer, Boolean, ForeignKey, Text, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.engine import Base


class UserType(PyEnum):
    Psicologo = "psicologo"
    Paciente = "paciente"


class RecorrenciaTipo(PyEnum):
    SEMANAL = "semanal"
    QUINZENAL = "quinzenal"
    AVULSO = "avulso"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    tipo: Mapped[UserType] = mapped_column(
        SQLEnum(UserType, native_enum=False), nullable=False, index=True
    )
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    username: Mapped[str] = mapped_column(String(30), nullable=False, unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    age: Mapped[int] = mapped_column(Integer, nullable=False)

    country: Mapped[str] = mapped_column(String(50), nullable=False)
    time_zone: Mapped[str] = mapped_column(String(50), default="America/Sao_Paulo", nullable=False)
    phone: Mapped[str] = mapped_column(String(30), nullable=False, unique=True, index=True)

    ativo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Configurações de atendimento recorrente (para pacientes)
    tipo_recorrencia: Mapped[Optional[RecorrenciaTipo]] = mapped_column(
        SQLEnum(RecorrenciaTipo, native_enum=False),
        default=RecorrenciaTipo.SEMANAL,
        nullable=True,
    )
    dia_semana_fixo: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    horario_fixo: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    link_meet_padrao: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    google_refresh_token_cifrado: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    psicologo_responsavel_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id"), nullable=True, index=True
    )

    consultas_como_paciente: Mapped[list["Consultas"]] = relationship(
        "Consultas",
        foreign_keys="[Consultas.paciente_id]",
        back_populates="paciente",
    )
    consultas_como_psicologa: Mapped[list["Consultas"]] = relationship(
        "Consultas",
        foreign_keys="[Consultas.psicologa_id]",
        back_populates="psicologa",
    )
