from collections import Counter
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from sqlalchemy.orm import Session

from app.models.consulta import Consultas, Status
from app.models.solicitacao_horario import SolicitacaoHorarioFixo, StatusSolicitacao
from app.models.user import User, UserType


def calcular_insights_psicologo(db: Session, psicologa: User) -> dict:
    """Calcula métricas agregadas (LGPD-safe) para a aba de Insights."""
    fuso = ZoneInfo(psicologa.time_zone)
    agora_local = datetime.now(fuso)
    inicio_semana = (agora_local - timedelta(days=agora_local.weekday())).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    fim_semana = inicio_semana + timedelta(days=7)

    pacientes = (
        db.query(User)
        .filter(
            User.tipo == UserType.Paciente,
            User.psicologo_responsavel_id == psicologa.id,
        )
        .all()
    )
    ativos = [p for p in pacientes if p.ativo]
    paises_counter = Counter(p.country for p in ativos if p.country)

    consultas = (
        db.query(Consultas)
        .filter(Consultas.psicologa_id == psicologa.id)
        .all()
    )

    atendimentos_semana = sum(
        1
        for c in consultas
        if inicio_semana.astimezone(timezone.utc)
        <= c.data_hora_inicio
        < fim_semana.astimezone(timezone.utc)
        and c.status in (Status.CONFIRMADA, Status.REALIZADA)
    )

    realizadas = sum(1 for c in consultas if c.status == Status.REALIZADA)
    canceladas = sum(1 for c in consultas if c.status == Status.CANCELADA)
    confirmadas_futuras = sum(
        1
        for c in consultas
        if c.status == Status.CONFIRMADA and c.data_hora_inicio >= datetime.now(timezone.utc)
    )
    pendentes_sessao = sum(1 for c in consultas if c.status == Status.PENDENTE_APROVACAO)
    pendentes_horario = (
        db.query(SolicitacaoHorarioFixo)
        .filter(
            SolicitacaoHorarioFixo.psicologa_id == psicologa.id,
            SolicitacaoHorarioFixo.status == StatusSolicitacao.PENDENTE,
        )
        .count()
    )

    total_concluidas_ou_canceladas = realizadas + canceladas
    taxa_comparecimento = (
        round((realizadas / total_concluidas_ou_canceladas) * 100, 1)
        if total_concluidas_ou_canceladas > 0
        else 100.0
    )
    taxa_cancelamento = (
        round((canceladas / total_concluidas_ou_canceladas) * 100, 1)
        if total_concluidas_ou_canceladas > 0
        else 0.0
    )

    horas_counter = Counter(
        c.data_hora_inicio.astimezone(fuso).strftime("%H:00")
        for c in consultas
        if c.status in (Status.CONFIRMADA, Status.REALIZADA)
    )

    return {
        "atendimentos_semana": atendimentos_semana,
        "pacientes_ativos": len(ativos),
        "total_pacientes": len(pacientes),
        "total_paises_atendidos": len(paises_counter),
        "distribuicao_paises": [
            {"country": k, "count": v} for k, v in paises_counter.most_common()
        ],
        "realizadas_total": realizadas,
        "canceladas_total": canceladas,
        "confirmadas_futuras": confirmadas_futuras,
        "taxa_comparecimento": taxa_comparecimento,
        "taxa_cancelamento": taxa_cancelamento,
        "horarios_pico": [
            {"horario": k, "count": v} for k, v in horas_counter.most_common(5)
        ],
        "pendencias_aprovacao": pendentes_sessao + pendentes_horario,
    }
