from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo
from sqlalchemy.orm import Session

from app.core.crypto import cifrar_texto_lgpd
from app.core.security import gerar_hash_senha
from app.models.consulta import Consultas, Status
from app.models.relatorio import RelatorioPaciente
from app.models.solicitacao_horario import SolicitacaoHorarioFixo, StatusSolicitacao
from app.models.user import RecorrenciaTipo, User, UserType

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
]


def seed_initial_data(db: Session) -> None:
    """Cria psicólogo admin e 10 pacientes com histórico, agenda semanal e relatórios LGPD."""
    if db.query(User).filter(User.username == "admin").first():
        return

    admin = User(
        tipo=UserType.Psicologo,
        full_name="Dr(a). Admin Health Hub",
        username="admin",
        password_hash=gerar_hash_senha("senhasecreta123"),
        age=35,
        country="BR",
        time_zone="America/Sao_Paulo",
        phone="+5511999990000",
        ativo=True,
    )
    db.add(admin)
    db.flush()

    fuso_psi = ZoneInfo(admin.time_zone)
    hoje_local = datetime.now(fuso_psi).date()
    inicio_semana = hoje_local - timedelta(days=hoje_local.weekday())

    senha_padrao_paciente = gerar_hash_senha("paciente123")
    pacientes: list[User] = []

    for idx, (nome, uname, idade, pais, fuso, tel, rec, dia_sem, hora_str) in enumerate(_PACIENTES_SEED, start=1):
        p = User(
            tipo=UserType.Paciente,
            full_name=nome,
            username=uname,
            password_hash=senha_padrao_paciente,
            age=idade,
            country=pais,
            time_zone=fuso,
            phone=tel,
            ativo=True,
            tipo_recorrencia=rec,
            dia_semana_fixo=dia_sem,
            horario_fixo=hora_str,
            link_meet_padrao=f"https://meet.google.com/lookup/hh-sala-{idx:02d}",
            psicologo_responsavel_id=admin.id,
        )
        db.add(p)
        pacientes.append(p)

    db.flush()

    agora_utc = datetime.now(timezone.utc)
    for idx, p in enumerate(pacientes):
        hora_int = int((p.horario_fixo or "09:00").split(":")[0])
        dia_sem = p.dia_semana_fixo or 0

        # 1. Sessão passada (realizada) na semana anterior
        data_passada = inicio_semana - timedelta(days=7) + timedelta(days=dia_sem)
        ini_passada = datetime.combine(data_passada, time(hora_int, 0), tzinfo=fuso_psi).astimezone(timezone.utc)
        db.add(
            Consultas(
                psicologa_id=admin.id,
                paciente_id=p.id,
                data_hora_inicio=ini_passada,
                data_hora_fim=ini_passada + timedelta(minutes=50),
                status=Status.REALIZADA,
                link_reuniao=p.link_meet_padrao,
                lembrete_enviado=True,
            )
        )

        # 2. Sessão da semana atual ou próxima semana (garante consultas futuras confirmadas)
        data_atual = inicio_semana + timedelta(days=dia_sem)
        ini_atual = datetime.combine(data_atual, time(hora_int, 0), tzinfo=fuso_psi).astimezone(timezone.utc)
        if ini_atual <= agora_utc:
            # Marca como realizada se já passou esta semana e cria próxima semana confirmada
            status_atual = Status.REALIZADA
            data_futura = data_atual + timedelta(days=7)
            ini_futura = datetime.combine(data_futura, time(hora_int, 0), tzinfo=fuso_psi).astimezone(timezone.utc)
            db.add(
                Consultas(
                    psicologa_id=admin.id,
                    paciente_id=p.id,
                    data_hora_inicio=ini_futura,
                    data_hora_fim=ini_futura + timedelta(minutes=50),
                    status=Status.CONFIRMADA,
                    link_reuniao=p.link_meet_padrao,
                )
            )
        else:
            status_atual = Status.CONFIRMADA

        db.add(
            Consultas(
                psicologa_id=admin.id,
                paciente_id=p.id,
                data_hora_inicio=ini_atual,
                data_hora_fim=ini_atual + timedelta(minutes=50),
                status=status_atual,
                link_reuniao=p.link_meet_padrao,
            )
        )

        # 3. Algumas consultas canceladas e pendentes para enriquecer agenda e insights
        if idx in (1, 4):
            data_canc = inicio_semana + timedelta(days=dia_sem)
            ini_canc = datetime.combine(data_canc, time(17, 0), tzinfo=fuso_psi).astimezone(timezone.utc)
            db.add(
                Consultas(
                    psicologa_id=admin.id,
                    paciente_id=p.id,
                    data_hora_inicio=ini_canc,
                    data_hora_fim=ini_canc + timedelta(minutes=50),
                    status=Status.CANCELADA,
                    link_reuniao=p.link_meet_padrao,
                    justificativa_recusa="Imprevisto de viagem.",
                )
            )

        if idx == 2:
            data_pend = inicio_semana + timedelta(days=7 + 3)
            ini_pend = datetime.combine(data_pend, time(16, 0), tzinfo=fuso_psi).astimezone(timezone.utc)
            db.add(
                Consultas(
                    psicologa_id=admin.id,
                    paciente_id=p.id,
                    data_hora_inicio=ini_pend,
                    data_hora_fim=ini_pend + timedelta(minutes=50),
                    status=Status.PENDENTE_APROVACAO,
                    link_reuniao=p.link_meet_padrao,
                )
            )

        # 4. Relatório clínico inicial criptografado (LGPD) para os 3 primeiros pacientes
        if idx < 3:
            db.add(
                RelatorioPaciente(
                    paciente_id=p.id,
                    psicologa_id=admin.id,
                    titulo="Avaliação Inicial e Evolução Clínica",
                    conteudo_criptografado=cifrar_texto_lgpd(
                        f"Paciente {p.full_name} apresentou boa adesão ao plano {p.tipo_recorrencia.value}. "
                        "Evolução positiva na regulação emocional e rotina de sono."
                    ),
                )
            )

    # Solicitação de alteração de horário fixo pendente
    db.add(
        SolicitacaoHorarioFixo(
            paciente_id=pacientes[0].id,
            psicologa_id=admin.id,
            novo_tipo_recorrencia=RecorrenciaTipo.SEMANAL,
            novo_dia_semana=2,
            novo_horario="16:00",
            status=StatusSolicitacao.PENDENTE,
            justificativa="Mudança de turno no trabalho.",
        )
    )

    db.commit()
