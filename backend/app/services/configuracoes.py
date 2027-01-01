import re
from typing import Optional

from app.core.config import settings
from app.core.crypto import decifrar_texto_lgpd
from app.db.store import DataStore

DEFAULT_TEMPLATE_RELATORIO_MD = """# Relatório Clínico

- **Paciente:** {paciente_nome}
- **Data:** {data}

## Queixa / Demanda Principal


## Anotações da Sessão


## Encaminhamentos / Observações
"""

DEFAULT_TEMPLATE_MSG_CONFIRMACAO_PREVISTA = (
    "Olá, {paciente_nome}! Tudo bem? Podemos confirmar sua sessão com {psicologo_nome} "
    "no dia {data} às {hora}? Confirme em 1 clique: {link_confirmacao}"
)

DEFAULT_TEMPLATE_MSG_CONFIRMACAO_1D = (
    "Olá, {paciente_nome}! Sua sessão com {psicologo_nome} é amanhã ({data}) às {hora}. "
    "Pode confirmar sua presença? {link_confirmacao}"
)

DEFAULT_TEMPLATE_MSG_LEMBRETE_2H = (
    "Olá, {paciente_nome}! Lembrete: sua sessão com {psicologo_nome} começa em 2 horas, "
    "hoje às {hora}. Até breve!"
)

_PLACEHOLDER_RE = re.compile(r"\{([a-zA-Z0-9_]+)\}")


def renderizar_template(template: str, valores: dict[str, str]) -> str:
    """Substitui placeholders {chave} de forma segura sem falhar com chaves desconhecidas."""
    def _repl(match: re.Match[str]) -> str:
        chave = match.group(1)
        if chave in valores:
            return str(valores[chave])
        return match.group(0)

    return _PLACEHOLDER_RE.sub(_repl, template)


def obter_configuracao_efetiva(store: DataStore, psicologo_id: int) -> dict:
    """Retorna configuração efetiva (banco/preferências com fallback para variáveis de ambiente e padrões)."""
    cfg = store.get_configuracao(psicologo_id)

    evo_url = (cfg.evolution_api_url if cfg and cfg.evolution_api_url is not None else "") or settings.EVOLUTION_API_URL
    evo_instance = (cfg.evolution_instance if cfg and cfg.evolution_instance is not None else "") or settings.EVOLUTION_INSTANCE

    evo_key_salva: Optional[str] = None
    if cfg and cfg.evolution_api_key_cifrada:
        try:
            evo_key_salva = decifrar_texto_lgpd(cfg.evolution_api_key_cifrada)
        except Exception:
            evo_key_salva = None
    evo_key = evo_key_salva or settings.EVOLUTION_API_KEY

    return {
        "evolution_api_url": evo_url or "",
        "evolution_api_key": evo_key or "",
        "evolution_instance": evo_instance or "",
        "evolution_api_key_configurada": bool(evo_key),
        "template_relatorio_md": (
            cfg.template_relatorio_md if cfg and cfg.template_relatorio_md else DEFAULT_TEMPLATE_RELATORIO_MD
        ),
        "template_msg_confirmacao_1d": (
            cfg.template_msg_confirmacao_1d
            if cfg and cfg.template_msg_confirmacao_1d
            else DEFAULT_TEMPLATE_MSG_CONFIRMACAO_1D
        ),
        "template_msg_lembrete_2h": (
            cfg.template_msg_lembrete_2h
            if cfg and cfg.template_msg_lembrete_2h
            else DEFAULT_TEMPLATE_MSG_LEMBRETE_2H
        ),
        "template_msg_confirmacao_prevista": (
            cfg.template_msg_confirmacao_prevista
            if cfg and cfg.template_msg_confirmacao_prevista
            else DEFAULT_TEMPLATE_MSG_CONFIRMACAO_PREVISTA
        ),
    }


def obter_templates_padrao() -> dict[str, str]:
    return {
        "template_relatorio_md": DEFAULT_TEMPLATE_RELATORIO_MD,
        "template_msg_confirmacao_1d": DEFAULT_TEMPLATE_MSG_CONFIRMACAO_1D,
        "template_msg_lembrete_2h": DEFAULT_TEMPLATE_MSG_LEMBRETE_2H,
        "template_msg_confirmacao_prevista": DEFAULT_TEMPLATE_MSG_CONFIRMACAO_PREVISTA,
    }
