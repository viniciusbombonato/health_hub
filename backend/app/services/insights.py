from collections import Counter
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from app.db.store import DataStore, UserDTO
from app.models.consulta import Status
from app.models.solicitacao_horario import StatusSolicitacao
from app.models.user import RecorrenciaTipo


def calcular_insights_psicologo(store: DataStore, psicologa: UserDTO) -> dict:
    """Calcula métricas agregadas (LGPD-safe) para a aba de Insights."""
    fuso = ZoneInfo(psicologa.time_zone)
    agora_local = datetime.now(fuso)
    inicio_semana = (agora_local - timedelta(days=agora_local.weekday())).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    fim_semana = inicio_semana + timedelta(days=7)
    inicio_mes = agora_local.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    if agora_local.month == 12:
        fim_mes = inicio_mes.replace(year=agora_local.year + 1, month=1)
    else:
        fim_mes = inicio_mes.replace(month=agora_local.month + 1)

    pacientes = store.list_pacientes_by_psicologo(psicologa.id)
    ativos = [p for p in pacientes if p.ativo]
    paises_counter = Counter(p.country for p in ativos if p.country)

    consultas = store.list_consultas(psicologa_id=psicologa.id)

    atendimentos_semana = sum(
        1
        for c in consultas
        if inicio_semana.astimezone(timezone.utc)
        <= c.data_hora_inicio
        < fim_semana.astimezone(timezone.utc)
        and c.status in (Status.CONFIRMADA, Status.REALIZADA)
    )

    sessoes_mes = sum(
        1
        for c in consultas
        if inicio_mes.astimezone(timezone.utc)
        <= c.data_hora_inicio
        < fim_mes.astimezone(timezone.utc)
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
    pendentes_horario = len(
        store.list_solicitacoes(
            psicologa_id=psicologa.id,
            status=StatusSolicitacao.PENDENTE,
        )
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

    dias_labels = ["Seg", "Ter", "Qua", "Qui", "Sex"]
    dias_counter = Counter(
        c.data_hora_inicio.astimezone(fuso).weekday()
        for c in consultas
        if c.status in (Status.CONFIRMADA, Status.REALIZADA)
    )
    ocupacao_dias_semana = [
        {"dia": dias_labels[i], "count": dias_counter.get(i, 0)} for i in range(5)
    ]

    planos_counter = Counter(
        p.tipo_recorrencia.value if p.tipo_recorrencia else RecorrenciaTipo.AVULSO.value
        for p in ativos
    )
    distribuicao_planos = {
        "semanal": planos_counter.get(RecorrenciaTipo.SEMANAL.value, 0),
        "quinzenal": planos_counter.get(RecorrenciaTipo.QUINZENAL.value, 0),
        "avulso": planos_counter.get(RecorrenciaTipo.AVULSO.value, 0),
    }

    total_relatorios = sum(
        len(store.list_relatorios(p.id, psicologa_id=psicologa.id)) for p in pacientes
    )

    meta_semanal_sessoes = max(5, len(ativos))
    meta_mensal_sessoes = max(20, len(ativos) * 2)

    xp_total = (
        realizadas * 25
        + confirmadas_futuras * 10
        + len(ativos) * 30
        + total_relatorios * 15
    )
    xp_por_nivel = 250
    nivel = (xp_total // xp_por_nivel) + 1
    xp_no_nivel = xp_total % xp_por_nivel
    titulos_nivel = [
        "Clínico Iniciante",
        "Terapeuta Consistente",
        "Especialista Dedicado",
        "Mestre da Clínica",
        "Referência Health Hub",
    ]
    titulo_nivel = titulos_nivel[min(nivel - 1, len(titulos_nivel) - 1)]

    conquistas = [
        {
            "id": "primeiros_passos",
            "titulo": "Primeiros Passos",
            "descricao": "Realizar pelo menos 1 sessão clínica",
            "icone": "🌱",
            "desbloqueada": realizadas >= 1,
            "progresso": min(realizadas, 1),
            "meta": 1,
        },
        {
            "id": "ritmo_clinico",
            "titulo": "Ritmo Clínico",
            "descricao": "Alcançar 10+ sessões realizadas",
            "icone": "🔥",
            "desbloqueada": realizadas >= 10,
            "progresso": min(realizadas, 10),
            "meta": 10,
        },
        {
            "id": "consultorio_ativo",
            "titulo": "Agenda Consolidada",
            "descricao": "Manter 20+ pacientes ativos",
            "icone": "🏆",
            "desbloqueada": len(ativos) >= 20,
            "progresso": min(len(ativos), 20),
            "meta": 20,
        },
        {
            "id": "assiduidade",
            "titulo": "Assiduidade Exemplar",
            "descricao": "Taxa de comparecimento acima de 80%",
            "icone": "⭐",
            "desbloqueada": taxa_comparecimento >= 80.0 and total_concluidas_ou_canceladas > 0,
            "progresso": int(round(taxa_comparecimento)),
            "meta": 80,
        },
        {
            "id": "sem_fronteiras",
            "titulo": "Atendimento Global",
            "descricao": "Atender pacientes em 3+ países",
            "icone": "🌍",
            "desbloqueada": len(paises_counter) >= 3,
            "progresso": min(len(paises_counter), 3),
            "meta": 3,
        },
        {
            "id": "prontuario_em_dia",
            "titulo": "Prontuário em Dia",
            "descricao": "Registrar 5+ relatórios clínicos",
            "icone": "📝",
            "desbloqueada": total_relatorios >= 5,
            "progresso": min(total_relatorios, 5),
            "meta": 5,
        },
    ]

    return {
        "atendimentos_semana": atendimentos_semana,
        "sessoes_mes": sessoes_mes,
        "meta_semanal_sessoes": meta_semanal_sessoes,
        "meta_mensal_sessoes": meta_mensal_sessoes,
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
        "ocupacao_dias_semana": ocupacao_dias_semana,
        "distribuicao_planos": distribuicao_planos,
        "total_relatorios": total_relatorios,
        "gamificacao": {
            "xp_total": xp_total,
            "nivel": nivel,
            "xp_no_nivel": xp_no_nivel,
            "xp_proximo_nivel": xp_por_nivel,
            "titulo_nivel": titulo_nivel,
            "conquistas": conquistas,
        },
    }
