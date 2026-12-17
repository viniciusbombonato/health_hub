from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from tests.conftest import auth_headers


def _proximo_dia_util(hora: int, minuto: int = 0, dias_a_frente: int = 4) -> datetime:
    fuso = ZoneInfo("America/Sao_Paulo")
    alvo = datetime.now(fuso).date() + timedelta(days=dias_a_frente)
    while alvo.weekday() >= 5:
        alvo += timedelta(days=1)
    return datetime.combine(alvo, time(hora, minuto), tzinfo=fuso)


def test_edge_cases_regras_agendamento(client):
    pac_headers = auth_headers(client, "ana.silva", "paciente123")
    dash = client.get("/api/v1/paciente/dashboard", headers=pac_headers).json()
    consulta_id = dash["proxima_consulta"]["id"]

    # 1. Minuto quebrado (14:30) deve falhar
    dt_quebrado = _proximo_dia_util(14, 30)
    r1 = client.post(
        f"/api/v1/paciente/consultas/{consulta_id}/reagendar",
        headers=pac_headers,
        json={"data_hora_inicio": dt_quebrado.isoformat()},
    )
    assert r1.status_code == 400

    # 2. Fim de semana (sábado) deve falhar
    fuso = ZoneInfo("America/Sao_Paulo")
    sabado = datetime.now(fuso).date() + timedelta(days=3)
    while sabado.weekday() != 5:
        sabado += timedelta(days=1)
    dt_sabado = datetime.combine(sabado, time(10, 0), tzinfo=fuso)
    r2 = client.post(
        f"/api/v1/paciente/consultas/{consulta_id}/reagendar",
        headers=pac_headers,
        json={"data_hora_inicio": dt_sabado.isoformat()},
    )
    assert r2.status_code == 400

    # 3. Fora do horário comercial (18:00) deve falhar
    dt_18 = _proximo_dia_util(18, 0)
    r3 = client.post(
        f"/api/v1/paciente/consultas/{consulta_id}/reagendar",
        headers=pac_headers,
        json={"data_hora_inicio": dt_18.isoformat()},
    )
    assert r3.status_code == 400

    # 4. Antecedência < 24h pelo paciente deve falhar
    dt_curta = datetime.now(fuso).replace(minute=0, second=0, microsecond=0) + timedelta(hours=2)
    r4 = client.post(
        f"/api/v1/paciente/consultas/{consulta_id}/reagendar",
        headers=pac_headers,
        json={"data_hora_inicio": dt_curta.isoformat()},
    )
    assert r4.status_code == 400


def test_fuso_internacional_e_anti_choque(client):
    # Paciente em Tóquio envia horário em Asia/Tokyo correspondente a 12:00 BRT (dia útil)
    pac_jp = auth_headers(client, "thiago.almeida", "paciente123")
    dash = client.get("/api/v1/paciente/dashboard", headers=pac_jp).json()
    cid = dash["proxima_consulta"]["id"]

    dt_brt = _proximo_dia_util(12, 0, dias_a_frente=10)
    dt_tokyo = dt_brt.astimezone(ZoneInfo("Asia/Tokyo"))

    ok = client.post(
        f"/api/v1/paciente/consultas/{cid}/reagendar",
        headers=pac_jp,
        json={"data_hora_inicio": dt_tokyo.isoformat()},
    )
    assert ok.status_code == 200, ok.text
    assert ok.json()["status"] == "pendente_aprovacao"

    # Outro paciente tentando exatamente o mesmo horário deve receber 409 Conflict
    pac_br = auth_headers(client, "ana.silva", "paciente123")
    dash_br = client.get("/api/v1/paciente/dashboard", headers=pac_br).json()
    cid_br = dash_br["proxima_consulta"]["id"]

    choque = client.post(
        f"/api/v1/paciente/consultas/{cid_br}/reagendar",
        headers=pac_br,
        json={"data_hora_inicio": dt_brt.isoformat()},
    )
    assert choque.status_code == 409
