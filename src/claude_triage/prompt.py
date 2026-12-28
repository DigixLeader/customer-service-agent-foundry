"""Construcción del prompt enviado a Claude.

Ver docs/prompt-design.md para los principios de diseño (tags XML, formato de salida
explícito, restricciones anti-alucinación, tono por canal).
"""

MAX_MESSAGE_LENGTH = 4000


def _truncate(text: str, max_length: int = MAX_MESSAGE_LENGTH) -> str:
    if text is None:
        return ""
    return text if len(text) <= max_length else text[:max_length]


def _sanitize(value: str | None) -> str:
    return "" if not value else value.replace("<", "&lt;").replace(">", "&gt;")


def build_prompt(customer_message: str, origin: str) -> str:
    """Arma el prompt con contexto e instrucciones separados por tags XML.

    El formato de salida (JSON con forma fija) está definido acá y debe coincidir con
    claude_triage.schema.TriageResult y con agent/tools/generate_claude_triage.json.
    """
    message = _sanitize(_truncate(customer_message))
    origin_safe = _sanitize(origin)

    return (
        "<context>\n"
        f"Canal de origen: {origin_safe}\n"
        f"Mensaje del cliente: {message}\n"
        "</context>\n\n"
        "<instructions>\n"
        "Analiza el mensaje de soporte anterior y devuelve UNICAMENTE un JSON con esta "
        "forma exacta:\n"
        '{"summary": string, "sentiment": "positive|neutral|negative|urgent", '
        '"suggested_category": string, "draft_reply": string}\n'
        "El draft_reply debe ajustar el tono al canal de origen (mas breve e informal en "
        "chat, mas formal en email) y nunca inventar politicas, precios o compromisos que "
        "no esten en el mensaje del cliente. No incluyas texto fuera del JSON.\n"
        "</instructions>"
    )
