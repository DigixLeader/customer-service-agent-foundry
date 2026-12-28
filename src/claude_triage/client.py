"""Llamada directa a la API de Claude (Anthropic).

Sin SDK de terceros a propósito: mantiene el payload bajo control total y facilita mockear
la llamada HTTP en tests (ver tests/test_client.py).
"""
import json
import os

import httpx

from .prompt import build_prompt
from .schema import TriageResult

ANTHROPIC_API_URL = "https://api.anthropic.com/v1/messages"
ANTHROPIC_VERSION = "2023-06-01"
DEFAULT_MODEL = "claude-sonnet-4-5"
DEFAULT_TIMEOUT_SECONDS = 20.0


class ClaudeCalloutError(Exception):
    """El callout a la API de Claude falló (status != 200) o la respuesta no parseó."""


def _api_key() -> str:
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise RuntimeError(
            "ANTHROPIC_API_KEY no está configurada. Ver .env.example y docs/foundry-deployment.md."
        )
    return key


def generate_triage(
    customer_message: str,
    origin: str,
    *,
    client: httpx.Client | None = None,
) -> TriageResult:
    """Arma el prompt, llama a Claude y devuelve el resultado ya parseado y validado.

    `client` es inyectable para tests (ver tests/test_client.py que mockea la respuesta HTTP).
    """
    prompt = build_prompt(customer_message, origin)

    payload = {
        "model": DEFAULT_MODEL,
        "max_tokens": 1024,
        "messages": [{"role": "user", "content": prompt}],
    }
    headers = {
        "x-api-key": _api_key(),
        "anthropic-version": ANTHROPIC_VERSION,
        "content-type": "application/json",
    }

    owns_client = client is None
    http_client = client or httpx.Client(timeout=DEFAULT_TIMEOUT_SECONDS)

    try:
        response = http_client.post(ANTHROPIC_API_URL, json=payload, headers=headers)
    finally:
        if owns_client:
            http_client.close()

    if response.status_code != 200:
        raise ClaudeCalloutError(
            f"Claude API respondió {response.status_code}: {response.text}"
        )

    return _parse_response(response.json())


def _parse_response(body: dict) -> TriageResult:
    try:
        model_text = body["content"][0]["text"]
        parsed = json.loads(model_text)
        return TriageResult(**parsed)
    except (KeyError, IndexError, json.JSONDecodeError, TypeError) as exc:
        raise ClaudeCalloutError(f"No se pudo parsear la respuesta de Claude: {exc}") from exc
