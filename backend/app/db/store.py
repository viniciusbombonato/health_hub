from dataclasses import dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Optional, Protocol
import httpx
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.engine import SessionLocal
from app.db.repositories.nocode_repo import NoCodeBackendRepository
from app.models.configuracao import PsicologoConfiguracao
from app.models.consulta import Consultas, Status
from app.models.relatorio import RelatorioPaciente
from app.models.solicitacao_horario import SolicitacaoHorarioFixo, StatusSolicitacao
from app.models.user import RecorrenciaTipo, User, UserType


def _parse_dt(val) -> Optional[datetime]:
    if val is None or isinstance(val, datetime):
        if isinstance(val, datetime) and val.tzinfo is None:
            return val.replace(tzinfo=timezone.utc)
        return val
    s = str(val).strip()
    if not s or s.upper() == "NULL":
        return None
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _fmt_dt_mysql(dt: Optional[datetime]) -> Optional[str]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


@dataclass
class UserDTO:
    id: int
    tipo: UserType
    full_name: str
    username: str
    password_hash: str
    age: int
    country: str
    time_zone: str
    phone: str
    ativo: bool
    tipo_recorrencia: Optional[RecorrenciaTipo] = None
    dia_semana_fixo: Optional[int] = None
    horario_fixo: Optional[str] = None
    link_meet_padrao: Optional[str] = None
    psicologo_responsavel_id: Optional[int] = None
    google_refresh_token_cifrado: Optional[str] = None


@dataclass
class ConsultaDTO:
    id: int
    psicologa_id: int
    paciente_id: int
    data_hora_inicio: datetime
    data_hora_fim: datetime
    status: Status
    link_reuniao: Optional[str] = None
    google_event_id: Optional[str] = None
    lembrete_enviado: bool = False
    lembrete_2h_enviado: bool = False
    justificativa_recusa: Optional[str] = None
    reagendamento_de_id: Optional[int] = None


@dataclass
class SolicitacaoHorarioDTO:
    id: int
    paciente_id: int
    psicologa_id: int
    novo_tipo_recorrencia: RecorrenciaTipo
    novo_dia_semana: int
    novo_horario: str
    status: StatusSolicitacao
    justificativa: Optional[str] = None
    criado_em: datetime = None  # type: ignore
    decidido_em: Optional[datetime] = None


@dataclass
class RelatorioDTO:
    id: int
    paciente_id: int
    psicologa_id: int
    consulta_id: Optional[int]
    titulo: str
    conteudo_criptografado: str
    criado_em: datetime
    atualizado_em: datetime


@dataclass
class ConfiguracaoDTO:
    psicologo_id: int
    evolution_api_url: Optional[str] = None
    evolution_api_key_cifrada: Optional[str] = None
    evolution_instance: Optional[str] = None
    template_relatorio_md: Optional[str] = None
    template_msg_confirmacao_1d: Optional[str] = None
    template_msg_lembrete_2h: Optional[str] = None
    template_msg_confirmacao_prevista: Optional[str] = None


class DataStore(Protocol):
    """Interface unificada de persistência para SQLAlchemy e NoCodeBackend."""

    def get_user_by_id(self, user_id: int) -> Optional[UserDTO]: ...
    def get_user_by_username(self, username: str) -> Optional[UserDTO]: ...
    def get_user_by_phone(self, phone: str) -> Optional[UserDTO]: ...
    def list_pacientes_by_psicologo(
        self, psicologo_id: int, q: Optional[str] = None, ativo: Optional[bool] = None
    ) -> list[UserDTO]: ...
    def create_user(self, data: dict) -> UserDTO: ...
    def update_user(self, user_id: int, data: dict) -> Optional[UserDTO]: ...

    def get_consulta_by_id(self, consulta_id: int) -> Optional[ConsultaDTO]: ...
    def list_consultas(
        self,
        psicologa_id: Optional[int] = None,
        paciente_id: Optional[int] = None,
    ) -> list[ConsultaDTO]: ...
    def create_consulta(self, data: dict) -> ConsultaDTO: ...
    def update_consulta(self, consulta_id: int, data: dict) -> Optional[ConsultaDTO]: ...

    def get_solicitacao_by_id(self, sol_id: int) -> Optional[SolicitacaoHorarioDTO]: ...
    def list_solicitacoes(
        self,
        psicologa_id: Optional[int] = None,
        paciente_id: Optional[int] = None,
        status: Optional[StatusSolicitacao] = None,
    ) -> list[SolicitacaoHorarioDTO]: ...
    def create_solicitacao(self, data: dict) -> SolicitacaoHorarioDTO: ...
    def update_solicitacao(self, sol_id: int, data: dict) -> Optional[SolicitacaoHorarioDTO]: ...

    def list_relatorios(
        self, paciente_id: int, psicologa_id: Optional[int] = None
    ) -> list[RelatorioDTO]: ...
    def create_relatorio(self, data: dict) -> RelatorioDTO: ...
    def update_relatorio(self, relatorio_id: int, data: dict) -> Optional[RelatorioDTO]: ...
    def delete_relatorio(self, relatorio_id: int) -> bool: ...

    def get_configuracao(self, psicologo_id: int) -> Optional[ConfiguracaoDTO]: ...
    def upsert_configuracao(self, psicologo_id: int, data: dict) -> ConfiguracaoDTO: ...


class SqlAlchemyStore:
    def __init__(self, db: Session):
        self.db = db

    @staticmethod
    def _to_user(u: User) -> UserDTO:
        return UserDTO(
            id=u.id,
            tipo=u.tipo,
            full_name=u.full_name,
            username=u.username,
            password_hash=u.password_hash,
            age=u.age,
            country=u.country,
            time_zone=u.time_zone,
            phone=u.phone,
            ativo=u.ativo,
            tipo_recorrencia=u.tipo_recorrencia,
            dia_semana_fixo=u.dia_semana_fixo,
            horario_fixo=u.horario_fixo,
            link_meet_padrao=u.link_meet_padrao,
            psicologo_responsavel_id=u.psicologo_responsavel_id,
            google_refresh_token_cifrado=u.google_refresh_token_cifrado,
        )

    @staticmethod
    def _to_consulta(c: Consultas) -> ConsultaDTO:
        return ConsultaDTO(
            id=c.id,
            psicologa_id=c.psicologa_id,
            paciente_id=c.paciente_id,
            data_hora_inicio=c.data_hora_inicio,
            data_hora_fim=c.data_hora_fim,
            status=c.status,
            link_reuniao=c.link_reuniao,
            google_event_id=c.google_event_id,
            lembrete_enviado=c.lembrete_enviado,
            lembrete_2h_enviado=bool(getattr(c, "lembrete_2h_enviado", False)),
            justificativa_recusa=c.justificativa_recusa,
            reagendamento_de_id=c.reagendamento_de_id,
        )

    @staticmethod
    def _to_sol(s: SolicitacaoHorarioFixo) -> SolicitacaoHorarioDTO:
        return SolicitacaoHorarioDTO(
            id=s.id,
            paciente_id=s.paciente_id,
            psicologa_id=s.psicologa_id,
            novo_tipo_recorrencia=s.novo_tipo_recorrencia,
            novo_dia_semana=s.novo_dia_semana,
            novo_horario=s.novo_horario,
            status=s.status,
            justificativa=s.justificativa,
            criado_em=s.criado_em,
            decidido_em=s.decidido_em,
        )

    @staticmethod
    def _to_rel(r: RelatorioPaciente) -> RelatorioDTO:
        return RelatorioDTO(
            id=r.id,
            paciente_id=r.paciente_id,
            psicologa_id=r.psicologa_id,
            consulta_id=r.consulta_id,
            titulo=r.titulo,
            conteudo_criptografado=r.conteudo_criptografado,
            criado_em=r.criado_em,
            atualizado_em=r.atualizado_em,
        )

    def get_user_by_id(self, user_id: int) -> Optional[UserDTO]:
        u = self.db.query(User).filter(User.id == user_id).first()
        return self._to_user(u) if u else None

    def get_user_by_username(self, username: str) -> Optional[UserDTO]:
        u = self.db.query(User).filter(User.username == username).first()
        return self._to_user(u) if u else None

    def get_user_by_phone(self, phone: str) -> Optional[UserDTO]:
        u = self.db.query(User).filter(User.phone == phone).first()
        return self._to_user(u) if u else None

    def list_pacientes_by_psicologo(
        self, psicologo_id: int, q: Optional[str] = None, ativo: Optional[bool] = None
    ) -> list[UserDTO]:
        query = self.db.query(User).filter(
            User.tipo == UserType.Paciente,
            User.psicologo_responsavel_id == psicologo_id,
        )
        if q:
            termo = f"%{q.strip().lower()}%"
            query = query.filter(User.full_name.ilike(termo) | User.username.ilike(termo))
        if ativo is not None:
            query = query.filter(User.ativo == ativo)
        return [self._to_user(u) for u in query.order_by(User.full_name.asc()).all()]

    def create_user(self, data: dict) -> UserDTO:
        u = User(**data)
        self.db.add(u)
        self.db.commit()
        self.db.refresh(u)
        return self._to_user(u)

    def update_user(self, user_id: int, data: dict) -> Optional[UserDTO]:
        u = self.db.query(User).filter(User.id == user_id).first()
        if not u:
            return None
        for k, v in data.items():
            setattr(u, k, v)
        self.db.commit()
        self.db.refresh(u)
        return self._to_user(u)

    def get_consulta_by_id(self, consulta_id: int) -> Optional[ConsultaDTO]:
        c = self.db.query(Consultas).filter(Consultas.id == consulta_id).first()
        return self._to_consulta(c) if c else None

    def list_consultas(
        self,
        psicologa_id: Optional[int] = None,
        paciente_id: Optional[int] = None,
    ) -> list[ConsultaDTO]:
        query = self.db.query(Consultas)
        if psicologa_id is not None:
            query = query.filter(Consultas.psicologa_id == psicologa_id)
        if paciente_id is not None:
            query = query.filter(Consultas.paciente_id == paciente_id)
        return [
            self._to_consulta(c)
            for c in query.order_by(Consultas.data_hora_inicio.asc()).all()
        ]

    def create_consulta(self, data: dict) -> ConsultaDTO:
        c = Consultas(**data)
        self.db.add(c)
        self.db.commit()
        self.db.refresh(c)
        return self._to_consulta(c)

    def update_consulta(self, consulta_id: int, data: dict) -> Optional[ConsultaDTO]:
        c = self.db.query(Consultas).filter(Consultas.id == consulta_id).first()
        if not c:
            return None
        for k, v in data.items():
            setattr(c, k, v)
        self.db.commit()
        self.db.refresh(c)
        return self._to_consulta(c)

    def get_solicitacao_by_id(self, sol_id: int) -> Optional[SolicitacaoHorarioDTO]:
        s = self.db.query(SolicitacaoHorarioFixo).filter(SolicitacaoHorarioFixo.id == sol_id).first()
        return self._to_sol(s) if s else None

    def list_solicitacoes(
        self,
        psicologa_id: Optional[int] = None,
        paciente_id: Optional[int] = None,
        status: Optional[StatusSolicitacao] = None,
    ) -> list[SolicitacaoHorarioDTO]:
        query = self.db.query(SolicitacaoHorarioFixo)
        if psicologa_id is not None:
            query = query.filter(SolicitacaoHorarioFixo.psicologa_id == psicologa_id)
        if paciente_id is not None:
            query = query.filter(SolicitacaoHorarioFixo.paciente_id == paciente_id)
        if status is not None:
            query = query.filter(SolicitacaoHorarioFixo.status == status)
        return [
            self._to_sol(s)
            for s in query.order_by(SolicitacaoHorarioFixo.criado_em.desc()).all()
        ]

    def create_solicitacao(self, data: dict) -> SolicitacaoHorarioDTO:
        s = SolicitacaoHorarioFixo(**data)
        self.db.add(s)
        self.db.commit()
        self.db.refresh(s)
        return self._to_sol(s)

    def update_solicitacao(self, sol_id: int, data: dict) -> Optional[SolicitacaoHorarioDTO]:
        s = self.db.query(SolicitacaoHorarioFixo).filter(SolicitacaoHorarioFixo.id == sol_id).first()
        if not s:
            return None
        for k, v in data.items():
            setattr(s, k, v)
        self.db.commit()
        self.db.refresh(s)
        return self._to_sol(s)

    def list_relatorios(
        self, paciente_id: int, psicologa_id: Optional[int] = None
    ) -> list[RelatorioDTO]:
        query = self.db.query(RelatorioPaciente).filter(RelatorioPaciente.paciente_id == paciente_id)
        if psicologa_id is not None:
            query = query.filter(RelatorioPaciente.psicologa_id == psicologa_id)
        return [
            self._to_rel(r)
            for r in query.order_by(RelatorioPaciente.criado_em.desc()).all()
        ]

    def create_relatorio(self, data: dict) -> RelatorioDTO:
        r = RelatorioPaciente(**data)
        self.db.add(r)
        self.db.commit()
        self.db.refresh(r)
        return self._to_rel(r)

    def delete_relatorio(self, relatorio_id: int) -> bool:
        r = self.db.query(RelatorioPaciente).filter(RelatorioPaciente.id == relatorio_id).first()
        if not r:
            return False
        self.db.delete(r)
        self.db.commit()
        return True

    def update_relatorio(self, relatorio_id: int, data: dict) -> Optional[RelatorioDTO]:
        r = self.db.query(RelatorioPaciente).filter(RelatorioPaciente.id == relatorio_id).first()
        if not r:
            return None
        for k, v in data.items():
            setattr(r, k, v)
        r.atualizado_em = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(r)
        return self._to_rel(r)

    @staticmethod
    def _to_cfg(c: PsicologoConfiguracao) -> ConfiguracaoDTO:
        return ConfiguracaoDTO(
            psicologo_id=c.psicologo_id,
            evolution_api_url=c.evolution_api_url,
            evolution_api_key_cifrada=c.evolution_api_key_cifrada,
            evolution_instance=c.evolution_instance,
            template_relatorio_md=c.template_relatorio_md,
            template_msg_confirmacao_1d=c.template_msg_confirmacao_1d,
            template_msg_lembrete_2h=c.template_msg_lembrete_2h,
            template_msg_confirmacao_prevista=c.template_msg_confirmacao_prevista,
        )

    def get_configuracao(self, psicologo_id: int) -> Optional[ConfiguracaoDTO]:
        c = (
            self.db.query(PsicologoConfiguracao)
            .filter(PsicologoConfiguracao.psicologo_id == psicologo_id)
            .first()
        )
        return self._to_cfg(c) if c else None

    def upsert_configuracao(self, psicologo_id: int, data: dict) -> ConfiguracaoDTO:
        c = (
            self.db.query(PsicologoConfiguracao)
            .filter(PsicologoConfiguracao.psicologo_id == psicologo_id)
            .first()
        )
        if not c:
            c = PsicologoConfiguracao(psicologo_id=psicologo_id, **data)
            self.db.add(c)
        else:
            for k, v in data.items():
                setattr(c, k, v)
        self.db.commit()
        self.db.refresh(c)
        return self._to_cfg(c)


def _opt_str(val) -> Optional[str]:
    if val is None:
        return None
    s = str(val).strip()
    if not s or s.upper() == "NULL":
        return None
    return s


def _opt_int(val) -> Optional[int]:
    s = _opt_str(val)
    if s is None:
        return None
    return int(s)


def _bool_val(val, default: bool = False) -> bool:
    s = _opt_str(val)
    if s is None:
        return default
    if s.lower() in ("true", "sim", "yes"):
        return True
    if s.lower() in ("false", "nao", "não", "no"):
        return False
    return bool(int(s))


class NoCodeBackendStore:
    """Implementação do DataStore via REST Data API do NoCodeBackend."""

    def __init__(self, repo: Optional[NoCodeBackendRepository] = None):
        self.repo = repo or NoCodeBackendRepository()

    @staticmethod
    def _row_to_user(r: dict) -> UserDTO:
        rec_raw = _opt_str(r.get("tipo_recorrencia"))
        return UserDTO(
            id=int(r["id"]),
            tipo=UserType(str(r["tipo"]).strip().lower()),
            full_name=r.get("full_name") or "",
            username=r.get("username") or "",
            password_hash=r.get("password_hash") or "",
            age=_opt_int(r.get("age")) or 0,
            country=r.get("country") or "BR",
            time_zone=_opt_str(r.get("time_zone")) or "America/Sao_Paulo",
            phone=r.get("phone") or "",
            ativo=_bool_val(r.get("ativo"), default=True),
            tipo_recorrencia=RecorrenciaTipo(rec_raw) if rec_raw else None,
            dia_semana_fixo=_opt_int(r.get("dia_semana_fixo")),
            horario_fixo=_opt_str(r.get("horario_fixo")),
            link_meet_padrao=_opt_str(r.get("link_meet_padrao")),
            psicologo_responsavel_id=_opt_int(r.get("psicologo_responsavel_id")),
            google_refresh_token_cifrado=_opt_str(r.get("google_refresh_token_cifrado")),
        )

    @staticmethod
    def _row_to_consulta(r: dict) -> ConsultaDTO:
        return ConsultaDTO(
            id=int(r["id"]),
            psicologa_id=int(r["psicologa_id"]),
            paciente_id=int(r["paciente_id"]),
            data_hora_inicio=_parse_dt(r["data_hora_inicio"]),  # type: ignore
            data_hora_fim=_parse_dt(r["data_hora_fim"]),  # type: ignore
            status=Status(str(r["status"]).strip().lower()),
            link_reuniao=_opt_str(r.get("link_reuniao")),
            google_event_id=_opt_str(r.get("google_event_id")),
            lembrete_enviado=_bool_val(r.get("lembrete_enviado"), default=False),
            lembrete_2h_enviado=_bool_val(r.get("lembrete_2h_enviado"), default=False),
            justificativa_recusa=_opt_str(r.get("justificativa_recusa")),
            reagendamento_de_id=_opt_int(r.get("reagendamento_de_id")),
        )

    @staticmethod
    def _row_to_sol(r: dict) -> SolicitacaoHorarioDTO:
        return SolicitacaoHorarioDTO(
            id=int(r["id"]),
            paciente_id=int(r["paciente_id"]),
            psicologa_id=int(r["psicologa_id"]),
            novo_tipo_recorrencia=RecorrenciaTipo(str(r["novo_tipo_recorrencia"]).strip().lower()),
            novo_dia_semana=int(r["novo_dia_semana"]),
            novo_horario=r["novo_horario"],
            status=StatusSolicitacao(str(r["status"]).strip().lower()),
            justificativa=_opt_str(r.get("justificativa")),
            criado_em=_parse_dt(r["criado_em"]),  # type: ignore
            decidido_em=_parse_dt(r.get("decidido_em")),
        )

    @staticmethod
    def _row_to_rel(r: dict) -> RelatorioDTO:
        return RelatorioDTO(
            id=int(r["id"]),
            paciente_id=int(r["paciente_id"]),
            psicologa_id=int(r["psicologa_id"]),
            consulta_id=_opt_int(r.get("consulta_id")),
            titulo=r["titulo"],
            conteudo_criptografado=r["conteudo_criptografado"],
            criado_em=_parse_dt(r["criado_em"]),  # type: ignore
            atualizado_em=_parse_dt(r["atualizado_em"]),  # type: ignore
        )

    @staticmethod
    def _serialize(data: dict) -> dict:
        out: dict = {}
        for k, v in data.items():
            if isinstance(v, (UserType, RecorrenciaTipo, Status, StatusSolicitacao)):
                out[k] = v.value
            elif isinstance(v, bool):
                out[k] = 1 if v else 0
            elif isinstance(v, datetime):
                out[k] = _fmt_dt_mysql(v)
            else:
                out[k] = v
        return out

    def _all_users(self) -> list[UserDTO]:
        rows = self.repo.list_records("users", {"limit": 1000})
        return [self._row_to_user(r) for r in rows]

    def get_user_by_id(self, user_id: int) -> Optional[UserDTO]:
        return next((u for u in self._all_users() if u.id == user_id), None)

    def get_user_by_username(self, username: str) -> Optional[UserDTO]:
        return next((u for u in self._all_users() if u.username == username), None)

    def get_user_by_phone(self, phone: str) -> Optional[UserDTO]:
        return next((u for u in self._all_users() if u.phone == phone), None)

    def list_pacientes_by_psicologo(
        self, psicologo_id: int, q: Optional[str] = None, ativo: Optional[bool] = None
    ) -> list[UserDTO]:
        res = [
            u
            for u in self._all_users()
            if u.tipo == UserType.Paciente and u.psicologo_responsavel_id == psicologo_id
        ]
        if q:
            termo = q.strip().lower()
            res = [u for u in res if termo in u.full_name.lower() or termo in u.username.lower()]
        if ativo is not None:
            res = [u for u in res if u.ativo == ativo]
        return sorted(res, key=lambda u: u.full_name.lower())

    def create_user(self, data: dict) -> UserDTO:
        payload = self._serialize(data)
        resp = self.repo.create_record("users", payload)
        new_id = resp.get("id") or resp.get("insertId") or resp.get("data", {}).get("id")
        if new_id is not None:
            found = self.get_user_by_id(int(new_id))
            if found:
                return found
        return self.get_user_by_username(payload["username"])  # type: ignore

    def update_user(self, user_id: int, data: dict) -> Optional[UserDTO]:
        self.repo.update_record("users", user_id, self._serialize(data))
        return self.get_user_by_id(user_id)

    def get_consulta_by_id(self, consulta_id: int) -> Optional[ConsultaDTO]:
        return next((c for c in self.list_consultas() if c.id == consulta_id), None)

    def list_consultas(
        self,
        psicologa_id: Optional[int] = None,
        paciente_id: Optional[int] = None,
    ) -> list[ConsultaDTO]:
        rows = self.repo.list_records("consultas", {"limit": 1000})
        res = [self._row_to_consulta(r) for r in rows]
        if psicologa_id is not None:
            res = [c for c in res if c.psicologa_id == psicologa_id]
        if paciente_id is not None:
            res = [c for c in res if c.paciente_id == paciente_id]
        return sorted(res, key=lambda c: c.data_hora_inicio)

    def create_consulta(self, data: dict) -> ConsultaDTO:
        payload = self._serialize(data)
        payload.setdefault("lembrete_enviado", 0)
        resp = self.repo.create_record("consultas", payload)
        new_id = int(resp.get("id") or resp.get("insertId") or resp.get("data", {}).get("id"))
        return self.get_consulta_by_id(new_id)  # type: ignore

    def update_consulta(self, consulta_id: int, data: dict) -> Optional[ConsultaDTO]:
        payload = self._serialize(data)
        try:
            self.repo.update_record("consultas", consulta_id, payload)
        except httpx.HTTPStatusError:
            if "lembrete_2h_enviado" in payload:
                payload.pop("lembrete_2h_enviado", None)
                if payload:
                    self.repo.update_record("consultas", consulta_id, payload)
            else:
                raise
        return self.get_consulta_by_id(consulta_id)

    def get_solicitacao_by_id(self, sol_id: int) -> Optional[SolicitacaoHorarioDTO]:
        return next((s for s in self.list_solicitacoes() if s.id == sol_id), None)

    def list_solicitacoes(
        self,
        psicologa_id: Optional[int] = None,
        paciente_id: Optional[int] = None,
        status: Optional[StatusSolicitacao] = None,
    ) -> list[SolicitacaoHorarioDTO]:
        rows = self.repo.list_records("solicitacoes_horario_fixo", {"limit": 1000})
        res = [self._row_to_sol(r) for r in rows]
        if psicologa_id is not None:
            res = [s for s in res if s.psicologa_id == psicologa_id]
        if paciente_id is not None:
            res = [s for s in res if s.paciente_id == paciente_id]
        if status is not None:
            res = [s for s in res if s.status == status]
        return sorted(res, key=lambda s: s.criado_em, reverse=True)

    def create_solicitacao(self, data: dict) -> SolicitacaoHorarioDTO:
        now = datetime.now(timezone.utc)
        payload = self._serialize({"criado_em": now, **data})
        resp = self.repo.create_record("solicitacoes_horario_fixo", payload)
        new_id = int(resp.get("id") or resp.get("insertId") or resp.get("data", {}).get("id"))
        return self.get_solicitacao_by_id(new_id)  # type: ignore

    def update_solicitacao(self, sol_id: int, data: dict) -> Optional[SolicitacaoHorarioDTO]:
        self.repo.update_record("solicitacoes_horario_fixo", sol_id, self._serialize(data))
        return self.get_solicitacao_by_id(sol_id)

    def list_relatorios(
        self, paciente_id: int, psicologa_id: Optional[int] = None
    ) -> list[RelatorioDTO]:
        rows = self.repo.list_records("relatorios_paciente", {"limit": 1000})
        res = [self._row_to_rel(r) for r in rows if int(r["paciente_id"]) == paciente_id]
        if psicologa_id is not None:
            res = [r for r in res if r.psicologa_id == psicologa_id]
        return sorted(res, key=lambda r: r.criado_em, reverse=True)

    def create_relatorio(self, data: dict) -> RelatorioDTO:
        now = datetime.now(timezone.utc)
        payload = self._serialize({"criado_em": now, "atualizado_em": now, **data})
        resp = self.repo.create_record("relatorios_paciente", payload)
        new_id = int(resp.get("id") or resp.get("insertId") or resp.get("data", {}).get("id"))
        rels = self.list_relatorios(int(data["paciente_id"]))
        return next(r for r in rels if r.id == new_id)

    def delete_relatorio(self, relatorio_id: int) -> bool:
        self.repo.delete_record("relatorios_paciente", relatorio_id)
        return True

    def update_relatorio(self, relatorio_id: int, data: dict) -> Optional[RelatorioDTO]:
        now = datetime.now(timezone.utc)
        payload = self._serialize({"atualizado_em": now, **data})
        self.repo.update_record("relatorios_paciente", relatorio_id, payload)
        rows = self.repo.list_records("relatorios_paciente", {"limit": 1000})
        found = next((self._row_to_rel(r) for r in rows if int(r["id"]) == relatorio_id), None)
        return found

    @staticmethod
    def _prefs_path() -> Path:
        return Path("health_hub_prefs.json")

    def _read_prefs(self) -> dict:
        p = self._prefs_path()
        if not p.exists():
            return {}
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            return {}

    def _write_prefs(self, prefs: dict) -> None:
        self._prefs_path().write_text(
            json.dumps(prefs, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def get_configuracao(self, psicologo_id: int) -> Optional[ConfiguracaoDTO]:
        prefs = self._read_prefs()
        row = prefs.get(str(psicologo_id))
        if not isinstance(row, dict):
            return None
        return ConfiguracaoDTO(
            psicologo_id=psicologo_id,
            evolution_api_url=row.get("evolution_api_url"),
            evolution_api_key_cifrada=row.get("evolution_api_key_cifrada"),
            evolution_instance=row.get("evolution_instance"),
            template_relatorio_md=row.get("template_relatorio_md"),
            template_msg_confirmacao_1d=row.get("template_msg_confirmacao_1d"),
            template_msg_lembrete_2h=row.get("template_msg_lembrete_2h"),
            template_msg_confirmacao_prevista=row.get("template_msg_confirmacao_prevista"),
        )

    def upsert_configuracao(self, psicologo_id: int, data: dict) -> ConfiguracaoDTO:
        prefs = self._read_prefs()
        key = str(psicologo_id)
        current = prefs.get(key) if isinstance(prefs.get(key), dict) else {}
        current.update(data)
        prefs[key] = current
        self._write_prefs(prefs)
        return self.get_configuracao(psicologo_id)  # type: ignore


def create_store() -> tuple[DataStore, Optional[Session]]:
    if settings.PERSISTENCE_BACKEND.lower() == "nocodebackend":
        return NoCodeBackendStore(), None
    db = SessionLocal()
    return SqlAlchemyStore(db), db


def get_store():
    store, db = create_store()
    try:
        yield store
    finally:
        if db is not None:
            db.close()
