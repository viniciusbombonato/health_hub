from unittest.mock import MagicMock, patch
from urllib.parse import parse_qs, urlparse

from app.core.config import settings
from app.models.consulta import Status
from tests.conftest import auth_headers


def test_integracoes_status_padrao(client):
    headers = auth_headers(client, "admin", "senhasecreta123")
    resp = client.get("/api/v1/psicologo/integracoes/status", headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["evolution"]["configurada"] is False
    assert data["evolution"]["estado"] == "simulacao"
    assert data["google_meet"]["conectado"] is False


def test_enviar_boas_vindas_evolution_api(client, monkeypatch):
    monkeypatch.setattr(settings, "EVOLUTION_API_URL", "https://evo.exemplo.com")
    monkeypatch.setattr(settings, "EVOLUTION_API_KEY", "secret-key")
    monkeypatch.setattr(settings, "EVOLUTION_INSTANCE", "healthhub")

    headers = auth_headers(client, "admin", "senhasecreta123")
    pacs = client.get("/api/v1/psicologo/pacientes", headers=headers).json()
    paciente_id = pacs[0]["id"]

    mock_resp = MagicMock()
    mock_resp.status_code = 201

    with patch("app.services.whatsapp.httpx.post", return_value=mock_resp) as mock_post:
        resp = client.post(
            f"/api/v1/psicologo/pacientes/{paciente_id}/enviar-boas-vindas",
            headers=headers,
            json={"mensagem": "Olá! Seu acesso foi criado."},
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "enviada"
        mock_post.assert_called_once()
        call_kwargs = mock_post.call_args.kwargs
        assert call_kwargs["headers"]["apikey"] == "secret-key"
        assert call_kwargs["json"]["text"] == "Olá! Seu acesso foi criado."


def test_enviar_lembrete_manual_e_marcar_enviado(client, monkeypatch):
    monkeypatch.setattr(settings, "EVOLUTION_API_URL", "https://evo.exemplo.com")
    monkeypatch.setattr(settings, "EVOLUTION_API_KEY", "secret-key")
    monkeypatch.setattr(settings, "EVOLUTION_INSTANCE", "healthhub")

    headers = auth_headers(client, "admin", "senhasecreta123")
    home = client.get("/api/v1/psicologo/home", headers=headers).json()
    consulta = home["proxima_consulta"] or home["agenda_semana"][0]

    mock_resp = MagicMock()
    mock_resp.status_code = 200

    with patch("app.services.whatsapp.httpx.post", return_value=mock_resp) as mock_post:
        resp = client.post(
            f"/api/v1/psicologo/consultas/{consulta['id']}/lembrete",
            headers=headers,
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "enviado"
        mock_post.assert_called_once()

    det = client.get(f"/api/v1/psicologo/consultas/{consulta['id']}", headers=headers).json()
    assert det["consulta"]["lembrete_enviado"] is True


def test_google_oauth_e_geracao_meet_ao_aprovar_reagendar_cancelar(client, monkeypatch):
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "cid-123")
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_SECRET", "csec-456")
    monkeypatch.setattr(
        settings,
        "GOOGLE_REDIRECT_URI",
        "http://localhost:8000/api/v1/psicologo/integracoes/google/callback",
    )

    headers = auth_headers(client, "admin", "senhasecreta123")
    connect_resp = client.get("/api/v1/psicologo/integracoes/google/connect", headers=headers)
    assert connect_resp.status_code == 200
    auth_url = connect_resp.json()["auth_url"]
    state = parse_qs(urlparse(auth_url).query)["state"][0]

    token_exchange_resp = MagicMock(status_code=200)
    token_exchange_resp.json.return_value = {"refresh_token": "rt-google-secret"}
    with patch("app.services.meet.httpx.post", return_value=token_exchange_resp):
        cb_resp = client.get(
            f"/api/v1/psicologo/integracoes/google/callback?code=auth-code-1&state={state}",
            follow_redirects=False,
        )
        assert cb_resp.status_code == 307
        assert "google=conectado" in cb_resp.headers["location"]

    status_resp = client.get("/api/v1/psicologo/integracoes/status", headers=headers)
    assert status_resp.json()["google_meet"]["conectado"] is True

    # Busca consulta pendente para aprovar (ou cria via reagendamento do paciente)
    home = client.get("/api/v1/psicologo/home", headers=headers).json()
    pendente = next(
        (c for c in home["agenda_semana"] if c["status"] == Status.PENDENTE_APROVACAO.value),
        home["agenda_semana"][0],
    )

    access_resp = MagicMock(status_code=200)
    access_resp.json.return_value = {"access_token": "ya29.access"}
    calendar_create_resp = MagicMock(status_code=200)
    calendar_create_resp.json.return_value = {
        "id": "evt-google-999",
        "hangoutLink": "https://meet.google.com/abc-defg-hij",
    }

    with patch("app.services.meet.httpx.post", side_effect=[access_resp, calendar_create_resp]):
        aprovar_resp = client.post(
            f"/api/v1/psicologo/consultas/{pendente['id']}/aprovar",
            headers=headers,
        )
        assert aprovar_resp.status_code == 200
        aprovada = aprovar_resp.json()
        assert aprovada["link_reuniao"] == "https://meet.google.com/abc-defg-hij"
        assert aprovada["google_event_id"] == "evt-google-999"

    # Cancelar deve remover evento no Google Calendar
    delete_resp = MagicMock(status_code=204)
    with (
        patch("app.services.meet.httpx.post", return_value=access_resp),
        patch("app.services.meet.httpx.delete", return_value=delete_resp) as mock_del,
    ):
        cancel_resp = client.post(
            f"/api/v1/psicologo/consultas/{pendente['id']}/cancelar",
            headers=headers,
        )
        assert cancel_resp.status_code == 200
        assert cancel_resp.json()["status"] == Status.CANCELADA.value
        mock_del.assert_called_once()


def test_sugerir_horarios_e_excluir_relatorio(client, monkeypatch):
    monkeypatch.setattr(settings, "EVOLUTION_API_URL", "https://evo.exemplo.com")
    monkeypatch.setattr(settings, "EVOLUTION_API_KEY", "secret-key")
    monkeypatch.setattr(settings, "EVOLUTION_INSTANCE", "healthhub")

    headers = auth_headers(client, "admin", "senhasecreta123")
    home = client.get("/api/v1/psicologo/home", headers=headers).json()
    pendente = next(
        c for c in home["agenda_semana"] if c["status"] == Status.PENDENTE_APROVACAO.value
    )

    mock_resp = MagicMock(status_code=200)
    with patch("app.services.whatsapp.httpx.post", return_value=mock_resp) as mock_post:
        sug_resp = client.post(
            f"/api/v1/psicologo/consultas/{pendente['id']}/sugerir-horarios",
            headers=headers,
            json={
                "opcao_1": "2026-12-29T14:00:00Z",
                "opcao_2": "2026-12-30T16:00:00Z",
                "mensagem_extra": "Me avise qual prefere.",
            },
        )
        assert sug_resp.status_code == 200
        assert sug_resp.json()["status"] == "sugestoes_enviadas"
        mock_post.assert_called_once()

    # Criar e excluir relatório
    pacs = client.get("/api/v1/psicologo/pacientes", headers=headers).json()
    pid = pacs[0]["id"]
    rel_create = client.post(
        f"/api/v1/psicologo/pacientes/{pid}/relatorios",
        headers=headers,
        json={"titulo": "Teste Exclusão", "conteudo": "Conteúdo temporário"},
    )
    assert rel_create.status_code == 201
    rid = rel_create.json()["id"]

    rel_del = client.delete(
        f"/api/v1/psicologo/pacientes/{pid}/relatorios/{rid}",
        headers=headers,
    )
    assert rel_del.status_code == 200
    assert rel_del.json()["status"] == "excluido"
