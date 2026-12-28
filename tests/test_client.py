import json

import httpx
import pytest

from src.claude_triage.client import ClaudeCalloutError, generate_triage

SUCCESS_BODY = {
    "content": [
        {
            "text": json.dumps(
                {
                    "summary": "Cliente reporta pedido no entregado",
                    "sentiment": "negative",
                    "suggested_category": "Shipping",
                    "draft_reply": "Gracias por escribirnos, estamos revisando tu pedido.",
                }
            )
        }
    ]
}


def _mock_client(status_code: int, json_body: dict) -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code, json=json_body)

    transport = httpx.MockTransport(handler)
    return httpx.Client(transport=transport)


def test_generate_triage_devuelve_resultado_parseado(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    client = _mock_client(200, SUCCESS_BODY)

    result = generate_triage("No llegó mi pedido", "email", client=client)

    assert result.sentiment == "negative"
    assert result.suggested_category == "Shipping"
    assert result.draft_reply


def test_generate_triage_lanza_error_si_la_api_falla(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    client = _mock_client(500, {"error": "internal"})

    with pytest.raises(ClaudeCalloutError):
        generate_triage("No llegó mi pedido", "email", client=client)


def test_generate_triage_lanza_error_si_la_respuesta_no_es_json_valido(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    client = _mock_client(200, {"content": [{"text": "esto no es json"}]})

    with pytest.raises(ClaudeCalloutError):
        generate_triage("No llegó mi pedido", "email", client=client)


def test_generate_triage_requiere_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)

    with pytest.raises(RuntimeError):
        generate_triage("Hola", "chat")
