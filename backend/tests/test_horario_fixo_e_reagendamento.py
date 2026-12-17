from tests.conftest import auth_headers


def test_fluxo_aprovacao_horario_fixo(client):
    pac_headers = auth_headers(client, "lucas.ferreira", "paciente123")
    psi_headers = auth_headers(client, "admin", "senhasecreta123")

    # Paciente solicita mudança para sexta-feira às 17:00 quinzenal
    sol = client.post(
        "/api/v1/paciente/horario-fixo/solicitar",
        headers=pac_headers,
        json={
            "novo_tipo_recorrencia": "quinzenal",
            "novo_dia_semana": 4,
            "novo_horario": "17:00",
            "justificativa": "Novo emprego",
        },
    )
    assert sol.status_code == 200
    sol_id = sol.json()["id"]

    # Psicólogo aprova e regenera consultas futuras
    aprov = client.post(f"/api/v1/psicologo/horario-fixo/{sol_id}/aprovar", headers=psi_headers)
    assert aprov.status_code == 200
    assert aprov.json()["status"] == "aprovada"
    assert aprov.json()["consultas_geradas"] >= 1

    # Painel do paciente já reflete o novo horário fixo
    dash = client.get("/api/v1/paciente/dashboard", headers=pac_headers).json()
    assert dash["paciente"]["tipo_recorrencia"] == "quinzenal"
    assert dash["paciente"]["dia_semana_fixo"] == 4
    assert dash["paciente"]["horario_fixo"] == "17:00"
