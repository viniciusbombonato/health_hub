from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from app.core.crypto import cifrar_texto_lgpd, decifrar_texto_lgpd
from app.core.security import gerar_hash_senha
from app.db.store import DataStore, UserDTO
from app.models.consulta import Status
from app.models.solicitacao_horario import StatusSolicitacao
from app.models.user import RecorrenciaTipo, UserType

_PACIENTES_SEED = [
    ("Ana Beatriz Silva", "ana.silva", 29, "BR", "America/Sao_Paulo", "+5511991001001", RecorrenciaTipo.SEMANAL, 0, "09:00"),
    ("Lucas Ferreira", "lucas.ferreira", 34, "PT", "Europe/Lisbon", "+351912001002", RecorrenciaTipo.SEMANAL, 0, "14:00"),
    ("Mariana Costa", "mariana.costa", 27, "US", "America/New_York", "+12125550103", RecorrenciaTipo.QUINZENAL, 1, "10:00"),
    ("Rafael Oliveira", "rafael.oliveira", 41, "BR", "America/Sao_Paulo", "+5521991001004", RecorrenciaTipo.SEMANAL, 1, "15:00"),
    ("Camila Mendes", "camila.mendes", 31, "GB", "Europe/London", "+447700900105", RecorrenciaTipo.SEMANAL, 2, "11:00"),
    ("Pedro Henrique", "pedro.henrique", 38, "ES", "Europe/Madrid", "+34612001006", RecorrenciaTipo.QUINZENAL, 2, "16:00"),
    ("Juliana Rocha", "juliana.rocha", 25, "CA", "America/Toronto", "+14165550107", RecorrenciaTipo.SEMANAL, 3, "09:00"),
    ("Thiago Almeida", "thiago.almeida", 33, "JP", "Asia/Tokyo", "+819012340108", RecorrenciaTipo.SEMANAL, 3, "10:00"),
    ("Fernanda Lima", "fernanda.lima", 36, "DE", "Europe/Berlin", "+4915123450109", RecorrenciaTipo.QUINZENAL, 4, "11:00"),
    ("Gabriel Santos", "gabriel.santos", 30, "BR", "America/Sao_Paulo", "+5531991001010", RecorrenciaTipo.SEMANAL, 4, "15:00"),
    ("Beatriz Nogueira", "beatriz.nogueira", 28, "BR", "America/Sao_Paulo", "+5511991001011", RecorrenciaTipo.SEMANAL, 0, "10:00"),
    ("Bruno Carvalho", "bruno.carvalho", 44, "FR", "Europe/Paris", "+33612345012", RecorrenciaTipo.QUINZENAL, 0, "16:00"),
    ("Larissa Martins", "larissa.martins", 26, "BR", "America/Sao_Paulo", "+5541991001013", RecorrenciaTipo.SEMANAL, 1, "08:00"),
    ("Diego Ribeiro", "diego.ribeiro", 39, "IT", "Europe/Rome", "+393471234014", RecorrenciaTipo.SEMANAL, 1, "13:00"),
    ("Sofia Duarte", "sofia.duarte", 32, "PT", "Europe/Lisbon", "+351913001015", RecorrenciaTipo.QUINZENAL, 2, "09:00"),
    ("Mateus Azevedo", "mateus.azevedo", 24, "AU", "Australia/Sydney", "+61412345016", RecorrenciaTipo.SEMANAL, 2, "14:00"),
    ("Helena Barros", "helena.barros", 47, "BR", "America/Sao_Paulo", "+5551991001017", RecorrenciaTipo.SEMANAL, 3, "13:00"),
    ("Vinícius Teixeira", "vinicius.teixeira", 35, "IE", "Europe/Dublin", "+353871234018", RecorrenciaTipo.QUINZENAL, 3, "15:00"),
    ("Isabela Correia", "isabela.correia", 29, "BR", "America/Sao_Paulo", "+5581991001019", RecorrenciaTipo.SEMANAL, 4, "08:00"),
    ("Eduardo Monteiro", "eduardo.monteiro", 37, "US", "America/Chicago", "+13125550120", RecorrenciaTipo.QUINZENAL, 4, "16:00"),
]

_RELATORIOS_FICTICIOS = [
    (
        "Anamnese e Queixa Principal",
        "Sobrecarga no trabalho e dificuldade para desacelerar no período noturno.",
        "Paciente relata exaustão física e mental nos últimos meses, associada a metas elevadas e dificuldade em desligar-se das demandas profissionais fora do expediente. Demonstra boa abertura ao vínculo terapêutico.",
        "Estabelecidos objetivos terapêuticos iniciais com foco em higiene do sono e organização da rotina.",
    ),
    (
        "Evolução Clínica - Semana 2",
        "Acompanhamento de ansiedade e qualidade do sono.",
        "Boa adesão às técnicas de respiração diafragmática e ao diário de pensamentos automáticos. Paciente percebeu melhora gradual na latência do sono e menor ruminação antes de dormir.",
        "Manter registro semanal de gatilhos e praticar pausas breves ao longo do dia.",
    ),
    (
        "Acompanhamento de Rotina",
        "Limites interpessoais e comunicação no ambiente familiar.",
        "Paciente trouxe reflexões importantes sobre dificuldade em dizer não e sensação de culpa ao priorizar o próprio descanso. Trabalhada distinção entre acolhimento e sobrecarga emocional.",
        "Experimentar comunicação assertiva em pelo menos uma situação cotidiana até o próximo encontro.",
    ),
    (
        "Revisão de Plano Terapêutico",
        "Avaliação de progresso e manutenção de estratégias de enfrentamento.",
        "Consolidados avanços significativos no manejo da ansiedade e na autorregulação emocional. Paciente relata maior clareza na tomada de decisões e estabilidade na rotina semanal.",
        "Mantida frequência de sessões para fortalecimento da autonomia e prevenção de recaídas.",
    ),
]


def _formatar_relatorio_md(
    paciente_nome: str,
    data_br: str,
    queixa: str,
    anotacoes: str,
    encaminhamentos: str,
) -> str:
    return (
        "# Relatório Clínico\n\n"
        f"- **Paciente:** {paciente_nome}\n"
        f"- **Data:** {data_br}\n\n"
        "## Queixa / Demanda Principal\n"
        f"{queixa}\n\n"
        "## Anotações da Sessão\n"
        f"{anotacoes}\n\n"
        "## Encaminhamentos / Observações\n"
        f"{encaminhamentos}\n"
    )


def seed_initial_data(store: DataStore) -> None:
    """Cria/atualiza psicólogo admin e 20 pacientes com histórico, agenda semanal, pendências, cancelamentos e relatórios LGPD."""
    existing_admin = store.get_user_by_username("admin")
    if existing_admin:
        if not (existing_admin.password_hash or "").startswith("$2"):
            existing_admin = store.update_user(
                existing_admin.id,
                {"password_hash": gerar_hash_senha("senhasecreta123")},
            ) or existing_admin
        admin = existing_admin
    else:
        admin = store.create_user(
            {
                "tipo": UserType.Psicologo,
                "full_name": "Dr(a). Admin Health Hub",
                "username": "admin",
                "password_hash": gerar_hash_senha("senhasecreta123"),
                "age": 35,
                "country": "BR",
                "time_zone": "America/Sao_Paulo",
                "phone": "+5511999990000",
                "ativo": True,
            }
        )

    fuso_psi = ZoneInfo(admin.time_zone)
    hoje_local = datetime.now(fuso_psi).date()
    inicio_semana = hoje_local - timedelta(days=hoje_local.weekday())

    senha_padrao_paciente = gerar_hash_senha("paciente123")
    pacientes: list[UserDTO] = []

    for idx, (nome, uname, idade, pais, fuso, tel, rec, dia_sem, hora_str) in enumerate(_PACIENTES_SEED, start=1):
        existing_pac = store.get_user_by_username(uname)
        if existing_pac:
            updates: dict = {}
            if not (existing_pac.password_hash or "").startswith("$2"):
                updates["password_hash"] = senha_padrao_paciente
            if existing_pac.psicologo_responsavel_id is None:
                updates["psicologo_responsavel_id"] = admin.id
            if updates:
                existing_pac = store.update_user(existing_pac.id, updates) or existing_pac
            pacientes.append(existing_pac)
            continue

        p = store.create_user(
            {
                "tipo": UserType.Paciente,
                "full_name": nome,
                "username": uname,
                "password_hash": senha_padrao_paciente,
                "age": idade,
                "country": pais,
                "time_zone": fuso,
                "phone": tel,
                "ativo": True,
                "tipo_recorrencia": rec,
                "dia_semana_fixo": dia_sem,
                "horario_fixo": hora_str,
                "link_meet_padrao": f"https://meet.google.com/lookup/hh-sala-{idx:02d}",
                "psicologo_responsavel_id": admin.id,
            }
        )
        pacientes.append(p)

    agora_utc = datetime.now(timezone.utc)
    for idx, p in enumerate(pacientes):
        if store.list_consultas(paciente_id=p.id):
            # Garante que relatórios legados dos primeiros 10 pacientes sejam atualizados para Markdown padrão
            if idx < 10:
                rels_existentes = store.list_relatorios(p.id, psicologa_id=admin.id)
                if not rels_existentes:
                    data_br = hoje_local.strftime("%d/%m/%Y")
                    titulo_1, q1, a1, e1 = _RELATORIOS_FICTICIOS[idx % len(_RELATORIOS_FICTICIOS)]
                    store.create_relatorio(
                        {
                            "paciente_id": p.id,
                            "psicologa_id": admin.id,
                            "titulo": titulo_1,
                            "conteudo_criptografado": cifrar_texto_lgpd(
                                _formatar_relatorio_md(p.full_name, data_br, q1, a1, e1)
                            ),
                        }
                    )
                else:
                    for r_idx, rel in enumerate(rels_existentes):
                        try:
                            texto_atual = decifrar_texto_lgpd(rel.conteudo_criptografado)
                        except Exception:
                            continue
                        if texto_atual.startswith(f"[{p.full_name}] ") and not texto_atual.lstrip().startswith("# Relatório Clínico"):
                            data_rel_br = rel.criado_em.astimezone(fuso_psi).strftime("%d/%m/%Y")
                            _t, q, a, e = _RELATORIOS_FICTICIOS[(idx + r_idx) % len(_RELATORIOS_FICTICIOS)]
                            novo_md = _formatar_relatorio_md(p.full_name, data_rel_br, q, a, e)
                            store.update_relatorio(
                                rel.id,
                                {"conteudo_criptografado": cifrar_texto_lgpd(novo_md)},
                            )
            continue

        hora_int = int((p.horario_fixo or "09:00").split(":")[0])
        dia_sem = p.dia_semana_fixo or 0

        # 1. Sessão passada (realizada)
        data_passada = inicio_semana - timedelta(days=7) + timedelta(days=dia_sem)
        ini_passada = datetime.combine(data_passada, time(hora_int, 0), tzinfo=fuso_psi).astimezone(timezone.utc)
        store.create_consulta(
            {
                "psicologa_id": admin.id,
                "paciente_id": p.id,
                "data_hora_inicio": ini_passada,
                "data_hora_fim": ini_passada + timedelta(minutes=50),
                "status": Status.REALIZADA,
                "link_reuniao": p.link_meet_padrao,
                "lembrete_enviado": True,
            }
        )

        # 2. Sessão da semana atual + próxima semana (recorrência)
        data_atual = inicio_semana + timedelta(days=dia_sem)
        ini_atual = datetime.combine(data_atual, time(hora_int, 0), tzinfo=fuso_psi).astimezone(timezone.utc)
        status_atual = Status.REALIZADA if ini_atual <= agora_utc else Status.CONFIRMADA
        store.create_consulta(
            {
                "psicologa_id": admin.id,
                "paciente_id": p.id,
                "data_hora_inicio": ini_atual,
                "data_hora_fim": ini_atual + timedelta(minutes=50),
                "status": status_atual,
                "link_reuniao": p.link_meet_padrao,
            }
        )

        passo_dias = 14 if p.tipo_recorrencia == RecorrenciaTipo.QUINZENAL else 7
        data_futura = data_atual + timedelta(days=passo_dias)
        ini_futura = datetime.combine(data_futura, time(hora_int, 0), tzinfo=fuso_psi).astimezone(timezone.utc)
        store.create_consulta(
            {
                "psicologa_id": admin.id,
                "paciente_id": p.id,
                "data_hora_inicio": ini_futura,
                "data_hora_fim": ini_futura + timedelta(minutes=50),
                "status": Status.CONFIRMADA,
                "link_reuniao": p.link_meet_padrao,
            }
        )

        # 3. 2 horários cancelados
        if idx in (1, 4):
            data_canc = inicio_semana + timedelta(days=dia_sem)
            ini_canc = datetime.combine(data_canc, time(17, 0), tzinfo=fuso_psi).astimezone(timezone.utc)
            store.create_consulta(
                {
                    "psicologa_id": admin.id,
                    "paciente_id": p.id,
                    "data_hora_inicio": ini_canc,
                    "data_hora_fim": ini_canc + timedelta(minutes=50),
                    "status": Status.CANCELADA,
                    "link_reuniao": p.link_meet_padrao,
                    "justificativa_recusa": "Imprevisto de viagem.",
                }
            )

        # 4. 2 horários pendentes para confirmar (semana atual/próxima)
        if idx in (2, 7):
            data_pend = inicio_semana + timedelta(days=dia_sem)
            ini_pend = datetime.combine(data_pend, time(12, 0), tzinfo=fuso_psi).astimezone(timezone.utc)
            store.create_consulta(
                {
                    "psicologa_id": admin.id,
                    "paciente_id": p.id,
                    "data_hora_inicio": ini_pend,
                    "data_hora_fim": ini_pend + timedelta(minutes=50),
                    "status": Status.PENDENTE_APROVACAO,
                    "link_reuniao": p.link_meet_padrao,
                }
            )

        # 5. Relatórios fictícios criptografados (LGPD) em Markdown padrão para os primeiros 10 pacientes
        if idx < 10:
            data_br = hoje_local.strftime("%d/%m/%Y")
            titulo_1, q1, a1, e1 = _RELATORIOS_FICTICIOS[idx % len(_RELATORIOS_FICTICIOS)]
            store.create_relatorio(
                {
                    "paciente_id": p.id,
                    "psicologa_id": admin.id,
                    "titulo": titulo_1,
                    "conteudo_criptografado": cifrar_texto_lgpd(
                        _formatar_relatorio_md(p.full_name, data_br, q1, a1, e1)
                    ),
                }
            )
            if idx % 2 == 0:
                titulo_2, q2, a2, e2 = _RELATORIOS_FICTICIOS[(idx + 1) % len(_RELATORIOS_FICTICIOS)]
                data_br_2 = (hoje_local - timedelta(days=7)).strftime("%d/%m/%Y")
                store.create_relatorio(
                    {
                        "paciente_id": p.id,
                        "psicologa_id": admin.id,
                        "titulo": titulo_2,
                        "conteudo_criptografado": cifrar_texto_lgpd(
                            _formatar_relatorio_md(p.full_name, data_br_2, q2, a2, e2)
                        ),
                    }
                )

    if pacientes and not store.list_solicitacoes(paciente_id=pacientes[0].id):
        store.create_solicitacao(
            {
                "paciente_id": pacientes[0].id,
                "psicologa_id": admin.id,
                "novo_tipo_recorrencia": RecorrenciaTipo.SEMANAL,
                "novo_dia_semana": 2,
                "novo_horario": "16:00",
                "status": StatusSolicitacao.PENDENTE,
                "justificativa": "Mudança de turno no trabalho.",
            }
        )


if __name__ == "__main__":
    from app.core.config import settings
    from app.db.engine import Base, engine
    from app.db.store import create_store

    if settings.PERSISTENCE_BACKEND.lower() != "nocodebackend":
        Base.metadata.create_all(bind=engine)
    _store, _db = create_store()
    try:
        seed_initial_data(_store)
        print("Seed concluído com sucesso.")
    finally:
        if _db is not None:
            _db.close()
