from datetime import date, timedelta
from tests.conftest import auth_headers


def test_projecao_recorrente_semanal_e_quinzenal_home(client):
    psi_headers = auth_headers(client, "admin", "senhasecreta123")

    hoje = date.today()
    inicio_semana_atual = hoje - timedelta(days=hoje.weekday())

    # Semana +4 (4 semanas à frente — além do seed de 1 semana)
    semana_4 = inicio_semana_atual + timedelta(days=28)
    resp_s4 = client.get(
        f"/api/v1/psicologo/home?week_start={semana_4.isoformat()}",
        headers=psi_headers,
    )
    assert resp_s4.status_code == 200
    data_s4 = resp_s4.json()
    agenda_s4 = data_s4["agenda_semana"]

    # Deve projetar pacientes semanais (ex: Ana Beatriz Silva) e quinzenais com paridade par
    semanais_s4 = [c for c in agenda_s4 if c["tipo_recorrencia"] == "semanal" and c["is_projetada"]]
    assert len(semanais_s4) >= 1
    assert all(c["id"] is None for c in semanais_s4)

    # Mariana Costa é quinzenal (seed cria semana atual e +14 dias -> paridade par)
    mariana_s4 = [c for c in agenda_s4 if c["paciente_nome"] == "Mariana Costa"]
    assert len(mariana_s4) == 1
    assert mariana_s4[0]["is_projetada"] is True

    # Semana +3 (ímpar em relação à semana atual) — Mariana Costa (quinzenal) NÃO deve aparecer
    semana_3 = inicio_semana_atual + timedelta(days=21)
    resp_s3 = client.get(
        f"/api/v1/psicologo/home?week_start={semana_3.isoformat()}",
        headers=psi_headers,
    )
    assert resp_s3.status_code == 200
    agenda_s3 = resp_s3.json()["agenda_semana"]
    mariana_s3 = [c for c in agenda_s3 if c["paciente_nome"] == "Mariana Costa"]
    assert len(mariana_s3) == 0

    # Semana passada (-2 semanas) — não deve projetar consultas falsas no passado
    semana_passada = inicio_semana_atual - timedelta(days=14)
    resp_pass = client.get(
        f"/api/v1/psicologo/home?week_start={semana_passada.isoformat()}",
        headers=psi_headers,
    )
    assert resp_pass.status_code == 200
    projetadas_pass = [c for c in resp_pass.json()["agenda_semana"] if c.get("is_projetada")]
    assert len(projetadas_pass) == 0


def test_projecao_nao_duplica_quando_paciente_ja_tem_consulta_na_semana(client):
    psi_headers = auth_headers(client, "admin", "senhasecreta123")
    hoje = date.today()
    inicio_semana_atual = hoje - timedelta(days=hoje.weekday())

    # Na semana atual, pacientes semanais do seed já têm consultas reais;
    # não deve haver projeção duplicada para o mesmo paciente na mesma semana.
    resp = client.get(
        f"/api/v1/psicologo/home?week_start={inicio_semana_atual.isoformat()}",
        headers=psi_headers,
    )
    assert resp.status_code == 200
    agenda = resp.json()["agenda_semana"]
    ana_consultas = [c for c in agenda if c["paciente_nome"] == "Ana Beatriz Silva"]
    assert len(ana_consultas) == 1
    assert ana_consultas[0]["is_projetada"] is False


def test_insights_gamificado_e_infografico(client):
    psi_headers = auth_headers(client, "admin", "senhasecreta123")
    resp = client.get("/api/v1/psicologo/insights", headers=psi_headers)
    assert resp.status_code == 200
    data = resp.json()

    assert "sessoes_mes" in data
    assert data["meta_mensal_sessoes"] >= 20
    assert data["meta_semanal_sessoes"] >= 5
    assert len(data["ocupacao_dias_semana"]) == 5
    assert set(data["distribuicao_planos"].keys()) == {"semanal", "quinzenal", "avulso"}
    assert data["total_relatorios"] >= 10

    gam = data["gamificacao"]
    assert gam["xp_total"] > 0
    assert gam["nivel"] >= 1
    assert len(gam["conquistas"]) == 6
    conquistas_map = {c["id"]: c for c in gam["conquistas"]}
    assert conquistas_map["primeiros_passos"]["desbloqueada"] is True
    assert conquistas_map["consultorio_ativo"]["desbloqueada"] is True
    assert conquistas_map["prontuario_em_dia"]["desbloqueada"] is True
