from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field

from app.models.user import UserType, RecorrenciaTipo
from app.models.consulta import Status
from app.models.solicitacao_horario import StatusSolicitacao


class UserOut(BaseModel):
    id: int
    tipo: UserType
    full_name: str
    username: str
    age: int
    country: str
    time_zone: str
    phone: str
    ativo: bool
    tipo_recorrencia: Optional[RecorrenciaTipo] = None
    dia_semana_fixo: Optional[int] = None
    horario_fixo: Optional[str] = None
    link_meet_padrao: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1)
    password: str = Field(..., min_length=1)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=6)


class ConsultaOut(BaseModel):
    id: int
    paciente_id: int
    psicologa_id: int
    data_hora_inicio: datetime
    data_hora_fim: datetime
    status: Status
    link_reuniao: Optional[str] = None
    google_event_id: Optional[str] = None
    lembrete_enviado: bool = False
    lembrete_2h_enviado: bool = False
    justificativa_recusa: Optional[str] = None
    reagendamento_de_id: Optional[int] = None
    paciente_nome: Optional[str] = None
    psicologa_nome: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class ConsultaReagendarRequest(BaseModel):
    data_hora_inicio: datetime


class ConfirmarProjetadaRequest(BaseModel):
    paciente_id: int
    data_hora_inicio: datetime
    apenas_confirmar: bool = False


class ConsultaStatusUpdateRequest(BaseModel):
    status: Status


class ConfirmacaoPublicaRequest(BaseModel):
    token: str = Field(..., min_length=10)


class ConfiguracaoWhatsappUpdate(BaseModel):
    evolution_api_url: str = Field(default="", max_length=500)
    evolution_api_key: Optional[str] = Field(default=None, max_length=500)
    evolution_instance: str = Field(default="", max_length=120)


class ConfiguracaoTemplatesUpdate(BaseModel):
    template_relatorio_md: Optional[str] = None
    template_msg_confirmacao_1d: Optional[str] = None
    template_msg_lembrete_2h: Optional[str] = None
    template_msg_confirmacao_prevista: Optional[str] = None
    restaurar_padroes: bool = False


class PerfilPsicologoUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    age: Optional[int] = Field(default=None, gt=0, lt=130)
    phone: Optional[str] = Field(default=None, min_length=6, max_length=30)
    country: Optional[str] = Field(default=None, min_length=2, max_length=50)
    time_zone: Optional[str] = None


class RecusarRequest(BaseModel):
    justificativa: Optional[str] = Field(default=None, max_length=255)


class SolicitacaoHorarioFixoCreate(BaseModel):
    novo_tipo_recorrencia: RecorrenciaTipo = Field(..., description="semanal ou quinzenal")
    novo_dia_semana: int = Field(..., ge=0, le=4)
    novo_horario: str = Field(..., pattern=r"^\d{2}:00$")
    justificativa: Optional[str] = Field(default=None, max_length=255)


class SolicitacaoHorarioFixoOut(BaseModel):
    id: int
    paciente_id: int
    psicologa_id: int
    novo_tipo_recorrencia: RecorrenciaTipo
    novo_dia_semana: int
    novo_horario: str
    status: StatusSolicitacao
    justificativa: Optional[str] = None
    criado_em: datetime
    decidido_em: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class PacienteCreateByPsicologo(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    username: Optional[str] = Field(default=None, min_length=3, max_length=30)
    age: int = Field(..., gt=0, lt=130)
    phone: str = Field(..., min_length=6, max_length=30)
    country: str = Field(default="BR", min_length=2, max_length=50)
    time_zone: str = Field(default="America/Sao_Paulo")
    tipo_recorrencia: RecorrenciaTipo = Field(default=RecorrenciaTipo.SEMANAL)
    dia_semana_fixo: Optional[int] = Field(default=None, ge=0, le=4)
    horario_fixo: Optional[str] = Field(default=None, pattern=r"^\d{2}:00$")
    link_meet_padrao: Optional[str] = Field(default=None, max_length=500)


class PacienteCreatedResponse(BaseModel):
    paciente: UserOut
    generated_password: str
    onboarding_message: str


class PacienteUpdateByPsicologo(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    phone: Optional[str] = Field(default=None, min_length=6, max_length=30)
    country: Optional[str] = Field(default=None, min_length=2, max_length=50)
    time_zone: Optional[str] = None
    ativo: Optional[bool] = None
    tipo_recorrencia: Optional[RecorrenciaTipo] = None
    dia_semana_fixo: Optional[int] = Field(default=None, ge=0, le=4)
    horario_fixo: Optional[str] = Field(default=None, pattern=r"^\d{2}:00$")
    link_meet_padrao: Optional[str] = Field(default=None, max_length=500)


class EnviarBoasVindasRequest(BaseModel):
    mensagem: str = Field(..., min_length=1, max_length=2000)


class SugerirHorariosRequest(BaseModel):
    opcao_1: datetime
    opcao_2: datetime
    mensagem_extra: Optional[str] = Field(default=None, max_length=500)


class RelatorioCreate(BaseModel):
    titulo: str = Field(..., min_length=2, max_length=160)
    conteudo: str = Field(..., min_length=1)
    consulta_id: Optional[int] = None


class RelatorioOut(BaseModel):
    id: int
    paciente_id: int
    psicologa_id: int
    consulta_id: Optional[int] = None
    titulo: str
    conteudo: str
    criado_em: datetime
    atualizado_em: datetime
