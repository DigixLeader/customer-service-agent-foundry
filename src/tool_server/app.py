"""Servidor HTTP delgado que expone generate_claude_triage como tool para Foundry.

Solo valida el request y delega a claude_triage. No contiene lógica de negocio —
ver docs/agent-architecture.md.

Debe protegerse con autenticación (API key de Azure Functions o Entra ID) antes de
exponerse en producción: Foundry es el único llamador esperado.
"""
from fastapi import FastAPI, HTTPException

from src.claude_triage.client import ClaudeCalloutError, generate_triage
from src.claude_triage.schema import TriageRequest, TriageResult

app = FastAPI(
    title="generate_claude_triage tool server",
    description="Expone el triage de IA (Claude) como function tool para Azure AI Foundry.",
)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/generate_claude_triage", response_model=TriageResult)
def generate_claude_triage(request: TriageRequest) -> TriageResult:
    try:
        return generate_triage(request.customer_message, request.origin)
    except ClaudeCalloutError as exc:
        # 502: el problema es con el upstream (Claude), no con el request del cliente.
        raise HTTPException(status_code=502, detail=str(exc)) from exc
