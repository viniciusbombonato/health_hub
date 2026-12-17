from app.core.crypto import mascarar_telefone
from app.models.relatorio import RelatorioPaciente
from tests.conftest import auth_headers


def test_relatorio_criptografado_lgpd_e_senha_12_digitos(client, db_session):
    psi_headers = auth_headers(client, "admin", "senhasecreta123")
    pac_headers = auth_headers(client, "ana.silva", "paciente123")

    # 1. Cadastro de novo paciente gera senha aleatória de 12 caracteres
    novo = client.post(
        "/api/v1/psicologo/pacientes",
        headers=psi_headers,
        json={
            "full_name": "Clara Nogueira",
            "age": 28,
            "phone": "+5511988887777",
            "country": "BR",
            "time_zone": "America/Sao_Paulo",
            "tipo_recorrencia": "semanal",
            "dia_semana_fixo": 2,
            "horario_fixo": "13:00",
        },
    )
    assert novo.status_code == 201, novo.text
    data_novo = novo.json()
    assert len(data_novo["generated_password"]) == 12
    assert data_novo["generated_password"] in data_novo["onboarding_message"]
    pac_id = data_novo["paciente"]["id"]

    # 2. Criação de relatório clínico armazena ciphertext no banco
    texto_sensivel = "Relato confidencial sobre ansiedade severa no trabalho."
    rel = client.post(
        f"/api/v1/psicologo/pacientes/{pac_id}/relatorios",
        headers=psi_headers,
        json={"titulo": "Sessão 1", "conteudo": texto_sensivel},
    )
    assert rel.status_code == 201
    assert rel.json()["conteudo"] == texto_sensivel

    row = db_session.query(RelatorioPaciente).filter(RelatorioPaciente.paciente_id == pac_id).first()
    assert row is not None
    assert texto_sensivel not in row.conteudo_criptografado

    # 3. Paciente não pode acessar relatórios clínicos
    forbidden = client.get(f"/api/v1/psicologo/pacientes/{pac_id}/relatorios", headers=pac_headers)
    assert forbidden.status_code == 403

    # 4. Mascaramento de telefone para logs LGPD
    assert mascarar_telefone("+5511999998888") == "+5511****8888"
