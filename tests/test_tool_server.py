from fastapi.testclient import TestClient

from src.claude_triage import client as claude_client_module
from src.claude_triage.schema import TriageResult
from src.tool_server.app import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_generate_claude_triage_devuelve_200_cuando_claude_responde_ok(monkeypatch):
    def fake_generate_triage(customer_message, origin, **kwargs):
        return TriageResult(
            summary="resumen",
            sentiment="neutral",
            suggested_category="General",
            draft_reply="Gracias por tu mensaje.",
        )

    monkeypatch.setattr(
        "src.tool_server.app.generate_triage", fake_generate_triage
    )

    response = client.post(
        "/generate_claude_triage",
        json={"customer_message": "Hola, tengo una duda", "origin": "chat"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["sentiment"] == "neutral"


def test_generate_claude_triage_devuelve_502_si_claude_falla(monkeypatch):
    def fake_generate_triage(customer_message, origin, **kwargs):
        raise claude_client_module.ClaudeCalloutError("falló el callout")

    monkeypatch.setattr(
        "src.tool_server.app.generate_triage", fake_generate_triage
    )

    response = client.post(
        "/generate_claude_triage",
        json={"customer_message": "Hola", "origin": "chat"},
    )

    assert response.status_code == 502
