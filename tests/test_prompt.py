from src.claude_triage.prompt import MAX_MESSAGE_LENGTH, build_prompt


def test_build_prompt_incluye_contexto_e_instrucciones():
    prompt = build_prompt("Mi pedido llegó roto", origin="chat")

    assert "<context>" in prompt
    assert "<instructions>" in prompt
    assert "Mi pedido llegó roto" in prompt
    assert "chat" in prompt


def test_build_prompt_trunca_mensajes_largos():
    long_message = "x" * (MAX_MESSAGE_LENGTH + 500)

    prompt = build_prompt(long_message, origin="email")

    # El mensaje incluido en el prompt no debe superar el máximo configurado.
    assert ("x" * (MAX_MESSAGE_LENGTH + 1)) not in prompt


def test_build_prompt_escapa_tags_para_no_romper_el_formato():
    prompt = build_prompt("Probando <context> inyectado", origin="chat")

    assert "<context> inyectado" not in prompt
    assert "&lt;context&gt;" in prompt


def test_build_prompt_usa_unknown_implicito_si_no_se_sanitiza_origin_vacio():
    prompt = build_prompt("Hola", origin="")

    # No debe romper, aunque el caller debería mandar "unknown" por default (ver schema.py).
    assert "Canal de origen:" in prompt
