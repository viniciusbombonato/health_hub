from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo
import httpx

from app.db.repositories.nocode_repo import NoCodeBackendRepository
from tests.conftest import auth_headers


def test_insights_multiplos_paises(client):
    psi_headers = auth_headers(client, "admin", "senhasecreta123")
    ins = client.get("/api/v1/psicologo/insights", headers=psi_headers)
    assert ins.status_code == 200
    data = ins.json()
    assert data["pacientes_ativos"] == 10
    assert data["total_paises_atendidos"] >= 7


def test_nocodebackend_adapter_mock():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/read/users"):
            return httpx.Response(200, json={"data": [{"id": 1, "username": "admin"}]})
        if request.url.path.endswith("/create/users"):
            return httpx.Response(201, json={"id": 2, "status": "created"})
        return httpx.Response(404)

    repo = NoCodeBackendRepository(
        base_url="https://api.nocodebackend.test",
        instance="hh-prod",
        api_key="key-test",
        transport=httpx.MockTransport(handler),
    )
    assert repo.health_check() is True
    users = repo.list_records("users")
    assert len(users) == 1
    created = repo.create_record("users", {"username": "novo"})
    assert created["id"] == 2


def test_stress_concorrencia_anti_choque(client):
    pac_headers = auth_headers(client, "ana.silva", "paciente123")
    dash = client.get("/api/v1/paciente/dashboard", headers=pac_headers).json()
    cid = dash["proxima_consulta"]["id"]

    fuso = ZoneInfo("America/Sao_Paulo")
    alvo = datetime.now(fuso).date() + timedelta(days=18)
    while alvo.weekday() >= 5:
        alvo += timedelta(days=1)
    dt_alvo = datetime.combine(alvo, time(13, 0), tzinfo=fuso).isoformat()

    def tentar_reagendar(_):
        return client.post(
            f"/api/v1/paciente/consultas/{cid}/reagendar",
            headers=pac_headers,
            json={"data_hora_inicio": dt_alvo},
        ).status_code

    with ThreadPoolExecutor(max_workers=8) as pool:
        codigos = list(pool.map(tentar_reagendar, range(12)))

    assert codigos.count(200) == 1
    assert codigos.count(409) == 11
