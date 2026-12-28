# Diseño del prompt (la parte que realmente razona)

Cargar este archivo cuando la tarea toca `src/claude_triage/prompt.py` o el contrato de
salida de la tool.

## Principios aplicados (ver conversación de diseño original)

- **Separar contexto de instrucciones con tags XML** — más confiable para que el modelo no
  confunda el texto del cliente con una instrucción.
- **Formato de salida explícito y único**: un JSON con forma fija, sin texto fuera de él —
  así `claude_triage/schema.py` puede parsear sin ambigüedad.
- **Restricciones explícitas, no implícitas**: "no inventar políticas, precios ni
  compromisos" va escrito en el prompt, no se asume que el modelo lo va a inferir solo.
- **El tono se ajusta por canal de origen** (chat vs. email vs. formulario web), pasado como
  parte del contexto, nunca hardcodeado en la instrucción.

## Prompt actual

```
<context>
Canal de origen: {origin}
Mensaje del cliente: {customer_message}
</context>

<instructions>
Analiza el mensaje de soporte anterior y devuelve UNICAMENTE un JSON con esta forma exacta:
{"summary": string, "sentiment": "positive|neutral|negative|urgent",
 "suggested_category": string, "draft_reply": string}
El draft_reply debe ajustar el tono al canal de origen (mas breve e informal en chat,
mas formal en email) y nunca inventar politicas, precios o compromisos que no esten en
el mensaje del cliente. No incluyas texto fuera del JSON.
</instructions>
```

## Contrato de salida (debe coincidir en 3 lugares)

1. `src/claude_triage/schema.py` — el modelo Pydantic `TriageResult`
2. `src/claude_triage/prompt.py` — el JSON que se le pide al modelo
3. `agent/tools/generate_claude_triage.json` — el schema que Foundry usa para saber qué
   esperar de la tool

Si cambiás un campo, actualizá los tres. Un desajuste entre estos tres archivos falla en
runtime (Foundry recibe algo que no matchea su schema declarado), no en tiempo de desarrollo.

## Por qué no RAG

El contexto que necesita el prompt es el propio mensaje del cliente — no hay una base de
conocimiento grande de por medio en este ejemplo. Si en el futuro el agente necesita
contestar contra una base de artículos de ayuda, ahí sí conviene evaluar una tool adicional
de *file search* (que Foundry ofrece nativamente) en vez de reimplementar RAG a mano.

## Truncado de input

`prompt.py` trunca `customer_message` a un largo razonable antes de armar el payload — un
mensaje de cliente extremadamente largo (ej. un email con historial completo pegado) no debe
hacer fallar el request ni disparar costos de token innecesarios.
