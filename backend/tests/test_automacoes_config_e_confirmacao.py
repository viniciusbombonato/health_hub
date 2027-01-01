from datetime import date, datetime, timedelta, timezone
from unittest.mock import MagicMock, patch
from urllib.parse import parse_qs, urlparse

from app.core.config import settings
from app.db.store import SqlAlchemyStore
from app.models.consulta import Consultas, Status
from app.models.user import User
from app.services.scheduler import _lembretes_2h_enviados_mem, verificar_e_enviar_lembretes_detalhado
from tests.conftest import auth_headers


def test_projetada_preview_e_envio_confirmacao_nao_invasiva(client, monkeypatch):
    monkeypatch.setattr(settings, "EVOLUTION_API_URL", "https://evo.exemplo.com")
    monkeypatch.setattr(settings, "EVOLUTION_API_KEY", "secret-key")
    monkeypatch.setattr(settings, "EVOLUTION_INSTANCE", "healthhub")

    psi_headers = auth_headers(client, "admin", "senhasecreta123")
    hoje = date.today()
    inicio_semana_4 = (hoje - timedelta(days=hoje.weekday())) + timedelta(days=28)

    home = client.get(
        f"/api/v1/psicologo/home?week_start={inicio_semana_4.isoformat()}",
        headers=psi_headers,
    ).json()
    projetadas = [c for c in home["agenda_semana"] if c.get("is_projetada")]
    assert len(projetadas) >= 1
    proj = projetadas[0]
    assert proj.get("mensagem_confirmacao_preview")
    assert "confirmar" in proj["mensagem_confirmacao_preview"].lower()

    mock_resp = MagicMock(status_code=200)
    with patch("app.services.whatsapp.httpx.post", return_value=mock_resp) as mock_post:
        resp = client.post(
            "/api/v1/psicologo/consultas/projetada/enviar-confirmacao",
            headers=psi_headers,
            json={
                "paciente_id": proj["paciente_id"],
                "data_hora_inicio": proj["data_hora_inicio"],
            },
        )
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert data["status"] == "enviada"
        assert data["consulta"]["status"] == Status.PENDENTE_APROVACAO.value
        assert "/confirmar-consulta?token=" in data["link_confirmacao"]
        mock_post.assert_called_once()

    token = parse_qs(urlparse(data["link_confirmacao"]).query)["token"][0]
    cid = data["consulta"]["id"]

    # GET não altera o status (protege contra link-preview bots)
    prev = client.get(f"/api/v1/public/confirmar-consulta?token={token}")
    assert prev.status_code == 200
    assert prev.json()["status"] == Status.PENDENTE_APROVACAO.value
    assert prev.json()["pode_confirmar"] is True

    # POST confirma em 1 clique sem ler conversas do WhatsApp
    conf = client.post("/api/v1/public/confirmar-consulta", json={"token": token})
    assert conf.status_code == 200
    assert conf.json()["status"] == Status.CONFIRMADA.value

    det = client.get(f"/api/v1/psicologo/consultas/{cid}", headers=psi_headers).json()
    assert det["consulta"]["status"] == Status.CONFIRMADA.value


def test_atualizar_status_consulta_modal(client):
    psi_headers = auth_headers(client, "admin", "senhasecreta123")
    home = client.get("/api/v1/psicologo/home", headers=psi_headers).json()
    pendente = next(
        c for c in home["agenda_semana"] if c["status"] == Status.PENDENTE_APROVACAO.value
    )

    r_conf = client.patch(
        f"/api/v1/psicologo/consultas/{pendente['id']}/status",
        headers=psi_headers,
        json={"status": "confirmada"},
    )
    assert r_conf.status_code == 200
    assert r_conf.json()["status"] == "confirmada"

    r_real = client.patch(
        f"/api/v1/psicologo/consultas/{pendente['id']}/status",
        headers=psi_headers,
        json={"status": "realizada"},
    )
    assert r_real.status_code == 200
    assert r_real.json()["status"] == "realizada"

    r_bad = client.patch(
        f"/api/v1/psicologo/consultas/{pendente['id']}/status",
        headers=psi_headers,
        json={"status": "cancelada"},
    )
    assert r_bad.status_code == 400


def test_scheduler_dupla_janela_1d_e_2h(db_session, monkeypatch):
    _lembretes_2h_enviados_mem.clear()
    monkeypatch.setattr(settings, "EVOLUTION_API_URL", "https://evo.exemplo.com")
    monkeypatch.setattr(settings, "EVOLUTION_API_KEY", "secret-key")
    monkeypatch.setattr(settings, "EVOLUTION_INSTANCE", "healthhub")

    admin = db_session.query(User).filter(User.username == "admin").first()
    pac = db_session.query(User).filter(User.username == "ana.silva").first()
    agora = datetime(2027, 2, 10, 12, 0, tzinfo=timezone.utc)

    # Limpa consultas do seed para isolar o teste
    db_session.query(Consultas).delete()
    db_session.commit()

    c_1d = Consultas(
        psicologa_id=admin.id,
        paciente_id=pac.id,
        data_hora_inicio=agora + timedelta(hours=18),
        data_hora_fim=agora + timedelta(hours=18, minutes=50),
        status=Status.CONFIRMADA,
        lembrete_enviado=False,
        lembrete_2h_enviado=False,
    )
    c_2h = Consultas(
        psicologa_id=admin.id,
        paciente_id=pac.id,
        data_hora_inicio=agora + timedelta(hours=1, minutes=30),
        data_hora_fim=agora + timedelta(hours=2, minutes=20),
        status=Status.CONFIRMADA,
        lembrete_enviado=True,
        lembrete_2h_enviado=False,
    )
    db_session.add_all([c_1d, c_2h])
    db_session.commit()

    sent_texts: list[str] = []

    def fake_post(url, json=None, headers=None, timeout=None):
        sent_texts.append((json or {}).get("text", ""))
        return MagicMock(status_code=200)

    store = SqlAlchemyStore(db_session)
    with patch("app.services.whatsapp.httpx.post", side_effect=fake_post):
        res1 = verificar_e_enviar_lembretes_detalhado(store_override=store, agora_override=agora)
        assert res1 == {"confirmacoes_1d": 1, "lembretes_2h": 1}
        assert len(sent_texts) == 2
        assert any("confirmar" in t.lower() or "amanhã" in t.lower() for t in sent_texts)
        assert any("2 horas" in t.lower() for t in sent_texts)

        # Segunda execução não deve reenviar
        res2 = verificar_e_enviar_lembretes_detalhado(store_override=store, agora_override=agora)
        assert res2 == {"confirmacoes_1d": 0, "lembretes_2h": 0}


def test_configuracoes_whatsapp_templates_perfil_e_seed_markdown(client):
    psi_headers = auth_headers(client, "admin", "senhasecreta123")

    # Seed já cria relatórios no template Markdown padrão
    pacs = client.get("/api/v1/psicologo/pacientes", headers=psi_headers).json()
    ana = next(p for p in pacs if p["username"] == "ana.silva")
    rels = client.get(f"/api/v1/psicologo/pacientes/{ana['id']}/relatorios", headers=psi_headers).json()["relatorios"]
    assert len(rels) >= 1
    assert rels[0]["conteudo"].startswith("# Relatório Clínico")
    assert "- **Paciente:** Ana Beatriz Silva" in rels[0]["conteudo"]
    assert "- **Data:** " in rels[0]["conteudo"]
    assert "## Queixa / Demanda Principal" in rels[0]["conteudo"]
    assert "## Anotações da Sessão" in rels[0]["conteudo"]
    assert "## Encaminhamentos / Observações" in rels[0]["conteudo"]

    # Salvar WhatsApp (API Key não vaza em texto puro no GET)
    with patch("app.services.whatsapp.httpx.get") as mock_get:
        mock_resp = MagicMock(status_code=200)
        mock_resp.json.return_value = {"instance": {"state": "open"}}
        mock_get.return_value = mock_resp

        r_w = client.put(
            "/api/v1/psicologo/configuracoes/whatsapp",
            headers=psi_headers,
            json={
                "evolution_api_url": "https://evo.clinica.com/",
                "evolution_instance": "clinica",
                "evolution_api_key": "minha-chave-super-secreta",
            },
        )
        assert r_w.status_code == 200
        assert r_w.json()["evolution_api_key_configurada"] is True
        assert "evolution_api_key" not in r_w.json()
        assert r_w.json()["evolution_status"]["conectada"] is True

    # Salvar templates personalizados
    r_t = client.put(
        "/api/v1/psicologo/configuracoes/templates",
        headers=psi_headers,
        json={
            "template_relatorio_md": "# Meu Modelo\n- Paciente: {paciente_nome}\n- Data: {data}",
            "template_msg_lembrete_2h": "Oi {paciente_nome}, faltam 2h!",
        },
    )
    assert r_t.status_code == 200
    assert r_t.json()["template_relatorio_md"].startswith("# Meu Modelo")
    assert r_t.json()["template_msg_lembrete_2h"] == "Oi {paciente_nome}, faltam 2h!"

    # Atualizar perfil
    r_p = client.patch(
        "/api/v1/psicologo/perfil",
        headers=psi_headers,
        json={"full_name": "Dra. Helena Admin", "time_zone": "America/Sao_Paulo"},
    )
    assert r_p.status_code == 200
    assert r_p.json()["full_name"] == "Dra. Helena Admin"
