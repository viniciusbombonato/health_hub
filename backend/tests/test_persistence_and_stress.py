import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo
import httpx
from fastapi.testclient import TestClient

from app.db.repositories.nocode_repo import NoCodeBackendRepository
from app.db.seed import seed_initial_data
from app.db.store import NoCodeBackendStore, get_store
from app.main import app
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


def test_nocodebackend_store_e2e_seed_e_rotas():
    tables: dict[str, list[dict]] = {
        "users": [],
        "consultas": [],
        "solicitacoes_horario_fixo": [],
        "relatorios_paciente": [],
    }
    counters = {t: 0 for t in tables}

    def handler(request: httpx.Request) -> httpx.Response:
        parts = request.url.path.strip("/").split("/")
        action = parts[0]
        table = parts[1]
        if action == "read":
            return httpx.Response(200, json={"data": list(tables[table])})
        if action == "create":
            counters[table] += 1
            row = json.loads(request.content.decode("utf-8"))
            row["id"] = counters[table]
            tables[table].append(row)
            return httpx.Response(201, json={"id": row["id"], "status": "created"})
        if action == "update":
            rid = int(parts[2])
            patch = json.loads(request.content.decode("utf-8"))
            for item in tables[table]:
                if item["id"] == rid:
                    item.update(patch)
            return httpx.Response(200, json={"id": rid, "status": "updated"})
        return httpx.Response(404)

    repo = NoCodeBackendRepository(
        base_url="https://api.nocodebackend.test",
        instance="778170_health_hub",
        api_key="key-test",
        transport=httpx.MockTransport(handler),
    )
    ncb_store = NoCodeBackendStore(repo=repo)
    seed_initial_data(ncb_store)

    app.dependency_overrides[get_store] = lambda: ncb_store
    try:
        with TestClient(app) as c:
            psi_headers = auth_headers(c, "admin", "senhasecreta123")
            ins = c.get("/api/v1/psicologo/insights", headers=psi_headers)
            assert ins.status_code == 200
            assert ins.json()["pacientes_ativos"] == 10

            home = c.get("/api/v1/psicologo/home", headers=psi_headers)
            assert home.status_code == 200
            assert home.json()["proxima_consulta"] is not None
    finally:
        app.dependency_overrides.clear()
