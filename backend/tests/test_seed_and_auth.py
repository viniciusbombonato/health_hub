from app.models.consulta import Consultas
from app.models.user import User, UserType
from tests.conftest import auth_headers


def test_seed_cria_admin_e_10_pacientes(db_session):
    admin = db_session.query(User).filter(User.username == "admin").first()
    assert admin is not None
    assert admin.tipo == UserType.Psicologo

    pacientes = db_session.query(User).filter(User.tipo == UserType.Paciente).all()
    assert len(pacientes) == 10
    assert all(p.psicologo_responsavel_id == admin.id for p in pacientes)
    assert db_session.query(Consultas).count() >= 20


def test_login_admin_e_rbac_isolamento(client):
    # Login admin válido
    resp = client.post("/api/v1/auth/login", json={"username": "admin", "password": "senhasecreta123"})
    assert resp.status_code == 200
    body = resp.json()
    assert "password_hash" not in body["user"]
    assert body["user"]["tipo"] == "psicologo"

    # Login inválido
    bad = client.post("/api/v1/auth/login", json={"username": "admin", "password": "errada"})
    assert bad.status_code == 401

    # Paciente não pode acessar rotas de psicólogo
    pac_headers = auth_headers(client, "ana.silva", "paciente123")
    r_psi = client.get("/api/v1/psicologo/insights", headers=pac_headers)
    assert r_psi.status_code == 403

    # Sem token -> 401
    assert client.get("/api/v1/paciente/dashboard").status_code == 401
