"""Modelos de entrada/salida de la tool generate_claude_triage.

Deben mantenerse consistentes con:
- el JSON que se le pide al modelo en prompt.py
- agent/tools/generate_claude_triage.json (el schema que Foundry usa)
Ver docs/prompt-design.md.
"""
from typing import Literal

from pydantic import BaseModel, Field

Sentiment = Literal["positive", "neutral", "negative", "urgent"]


class TriageRequest(BaseModel):
    customer_message: str = Field(..., description="Texto literal del cliente.")
    origin: str = Field(
        default="unknown",
        description="Canal de origen: chat, email, web_form, etc. Afecta el tono del borrador.",
    )


class TriageResult(BaseModel):
    summary: str
    sentiment: Sentiment
    suggested_category: str
    draft_reply: str
