from datetime import date, datetime, time, timedelta, timezone
import threading
from typing import Optional
from zoneinfo import ZoneInfo
from fastapi import HTTPException, status

from app.core.config import settings
from app.db.store import ConsultaDTO, DataStore, UserDTO
from app.models.consulta import Status
from app.models.user import RecorrenciaTipo
from app.services.meet import cancelar_evento_meet, criar_evento_meet

DURACAO_CONSULTA_MINUTOS = 50
HORA_INICIO_ATENDIMENTO = 8
HORA_FIM_ATENDIMENTO = 18

scheduling_lock = threading.Lock()


def resolver_link_meet(paciente: UserDTO, link_custom: Optional[str] = None) -> str:
    """Resolve link do Meet (custom > padrão do paciente > fallback configurável)."""
    if link_custom and link_custom.strip():
        return link_custom.strip()
    if paciente.link_meet_padrao and paciente.link_meet_padrao.strip():
        return paciente.link_meet_padrao.strip()
    return settings.MEET_FALLBACK_URL


def validar_regras_agendamento(
    store: DataStore,
    psicologa: UserDTO,
    data_hora_inicio_solicitada: datetime,
    consulta_id_ignorar: Optional[int] = None,
    exigir_antecedencia: bool = True,
) -> datetime:
    """Valida regras clínicas de agendamento e retorna data_hora_fim em UTC."""
    if data_hora_inicio_solicitada.tzinfo is None:
        data_hora_inicio_solicitada = data_hora_inicio_solicitada.replace(tzinfo=timezone.utc)

    fuso_psicologa = ZoneInfo(psicologa.time_zone)
    inicio_local = data_hora_inicio_solicitada.astimezone(fuso_psicologa)
    agora = datetime.now(fuso_psicologa)

    if inicio_local.minute != 0 or inicio_local.second != 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="As consultas devem iniciar na hora cheia (ex: 08:00, 09:00, 14:00).",
        )

    if exigir_antecedencia:
        horario_minimo = agora + timedelta(hours=24)
        if inicio_local < horario_minimo:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Agendamentos/reagendamentos pelo paciente exigem 24h de antecedência. "
                    f"Próximo horário mínimo: {horario_minimo.strftime('%d/%m/%Y %H:%M')}."
                ),
            )
    elif inicio_local < agora:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Não é possível agendar em um horário que já passou.",
        )

    if inicio_local.weekday() >= 5:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Atendimentos ocorrem apenas de segunda a sexta-feira.",
        )

    if inicio_local.hour < HORA_INICIO_ATENDIMENTO or inicio_local.hour >= HORA_FIM_ATENDIMENTO:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Atendimentos permitidos apenas entre {HORA_INICIO_ATENDIMENTO:02d}:00 e {HORA_FIM_ATENDIMENTO:02d}:00.",
        )

    inicio_utc = data_hora_inicio_solicitada.astimezone(timezone.utc)
    fim_utc = inicio_utc + timedelta(minutes=DURACAO_CONSULTA_MINUTOS)

    consultas = store.list_consultas(psicologa_id=psicologa.id)
    for c in consultas:
        if consulta_id_ignorar is not None and c.id == consulta_id_ignorar:
            continue
        if c.status not in (Status.CONFIRMADA, Status.PENDENTE_APROVACAO):
            continue
        if c.data_hora_inicio < fim_utc and c.data_hora_fim > inicio_utc:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Já existe uma consulta confirmada ou pendente neste horário.",
            )

    return fim_utc


def obter_horarios_disponiveis(store: DataStore, psicologa: UserDTO, data_alvo: date) -> list[str]:
    """Retorna slots livres (HH:MM) no fuso da psicóloga para a data informada."""
    if data_alvo.weekday() >= 5:
        return []

    fuso = ZoneInfo(psicologa.time_zone)
    inicio_dia_utc = datetime.combine(data_alvo, time(HORA_INICIO_ATENDIMENTO, 0), tzinfo=fuso).astimezone(timezone.utc)
    fim_dia_utc = datetime.combine(data_alvo, time(HORA_FIM_ATENDIMENTO, 0), tzinfo=fuso).astimezone(timezone.utc)

    ocupadas = [
        c
        for c in store.list_consultas(psicologa_id=psicologa.id)
        if c.status in (Status.CONFIRMADA, Status.PENDENTE_APROVACAO)
        and inicio_dia_utc <= c.data_hora_inicio < fim_dia_utc
    ]
    horas_ocupadas = {c.data_hora_inicio.astimezone(fuso).hour for c in ocupadas}

    agora = datetime.now(fuso)
    livres: list[str] = []
    for hora in range(HORA_INICIO_ATENDIMENTO, HORA_FIM_ATENDIMENTO):
        slot = datetime.combine(data_alvo, time(hora, 0), tzinfo=fuso)
        if slot > agora and hora not in horas_ocupadas:
            livres.append(f"{hora:02d}:00")
    return livres


def regenerar_consultas_recorrentes(
    store: DataStore,
    paciente: UserDTO,
    psicologa: UserDTO,
    semanas_horizonte: int = 4,
) -> list[ConsultaDTO]:
    """Cancela sessões futuras confirmadas e gera novas conforme horário fixo aprovado."""
    if (
        paciente.dia_semana_fixo is None
        or not paciente.horario_fixo
        or paciente.tipo_recorrencia == RecorrenciaTipo.AVULSO
    ):
        return []

    agora_utc = datetime.now(timezone.utc)
    futuras = [
        c
        for c in store.list_consultas(paciente_id=paciente.id)
        if c.status == Status.CONFIRMADA and c.data_hora_inicio > agora_utc
    ]
    for c in futuras:
        cancelar_evento_meet(c, psicologa)
        store.update_consulta(
            c.id,
            {
                "status": Status.CANCELADA,
                "justificativa_recusa": "Substituída por alteração de horário fixo aprovada.",
            },
        )

    hora_int = int(paciente.horario_fixo.split(":")[0])
    fuso = ZoneInfo(psicologa.time_zone)
    hoje_local = datetime.now(fuso).date()
    dias_ate_alvo = (paciente.dia_semana_fixo - hoje_local.weekday()) % 7
    if dias_ate_alvo == 0:
        dias_ate_alvo = 7
    primeiro_dia = hoje_local + timedelta(days=dias_ate_alvo)

    existentes = store.list_consultas(psicologa_id=psicologa.id)
    passo_dias = 14 if paciente.tipo_recorrencia == RecorrenciaTipo.QUINZENAL else 7
    criadas: list[ConsultaDTO] = []

    for i in range(semanas_horizonte):
        data_sessao = primeiro_dia + timedelta(days=i * passo_dias)
        inicio_local = datetime.combine(data_sessao, time(hora_int, 0), tzinfo=fuso)
        inicio_utc = inicio_local.astimezone(timezone.utc)
        fim_utc = inicio_utc + timedelta(minutes=DURACAO_CONSULTA_MINUTOS)

        conflito = any(
            c.status in (Status.CONFIRMADA, Status.PENDENTE_APROVACAO)
            and c.data_hora_inicio < fim_utc
            and c.data_hora_fim > inicio_utc
            for c in existentes
        )
        if not conflito:
            nova = store.create_consulta(
                {
                    "psicologa_id": psicologa.id,
                    "paciente_id": paciente.id,
                    "data_hora_inicio": inicio_utc,
                    "data_hora_fim": fim_utc,
                    "status": Status.CONFIRMADA,
                    "link_reuniao": resolver_link_meet(paciente),
                }
            )
            meet_link, event_id = criar_evento_meet(
                nova, paciente, psicologa, fallback_link=nova.link_reuniao
            )
            if event_id or meet_link != nova.link_reuniao:
                nova = (
                    store.update_consulta(
                        nova.id, {"link_reuniao": meet_link, "google_event_id": event_id}
                    )
                    or nova
                )
            criadas.append(nova)
            existentes.append(nova)

    return criadas
