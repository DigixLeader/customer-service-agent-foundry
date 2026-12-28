# Contexto del proyecto — Customer Service Agent (AI Foundry + Claude)

Este archivo es lo primero que Claude Code debe leer. Contiene lo **estable** del proyecto.
Detalle específico de cada capa vive en `docs/` y se carga solo cuando la tarea lo necesita.

## Qué es este proyecto

Un agente de atención al cliente que se instala como **Azure AI Foundry Agent**. Foundry
orquesta la conversación (decide cuándo llamar herramientas, maneja el hilo con el cliente),
pero el razonamiento de negocio (resumen, sentimiento, categoría, borrador de respuesta) lo
hace **Claude**, invocado desde una function tool que Foundry llama.

No se usa un modelo del catálogo de Foundry para generar la respuesta final — solo para la
orquestación mínima que la plataforma requiere.

## Stack

- Python 3.11+
- FastAPI para exponer la tool (`src/tool_server`)
- SDK `azure-ai-projects` para crear/actualizar el agente en Foundry (`src/deploy_agent.py`)
- Llamada directa a la API de Anthropic (`src/claude_triage/client.py`) — sin SDK de terceros,
  para mantener el control total del payload y poder loguear/mockear fácil en tests
- Pydantic para los modelos de entrada/salida de la tool

## Convenciones del proyecto

- **`src/claude_triage/`**: lógica de negocio pura (prompt + parsing), sin dependencias de
  FastAPI ni de Azure. Debe poder testearse sin levantar ningún servidor.
- **`src/tool_server/`**: la capa HTTP que Foundry invoca. Delgada — solo valida el request,
  llama a `claude_triage` y devuelve el JSON que la tool declara en su schema.
- **Nunca** hardcodear API keys. Todo secreto sale de variables de entorno (`.env`, nunca
  commiteado — ver `.env.example`).
- **El prompt vive en un solo lugar** (`src/claude_triage/prompt.py`), nunca duplicado entre
  `agent/` y `src/`.

## Comandos frecuentes

```bash
# Instalar dependencias
pip install -r requirements.txt

# Correr la tool localmente
uvicorn src.tool_server.app:app --reload --port 8000

# Tests
pytest tests/ -v

# Lint
ruff check src/ tests/

# Deploy / actualización del agente en Foundry (requiere az login)
python src/deploy_agent.py
```

## Reglas de negocio no obvias

- El agente de Foundry **nunca responde directamente al cliente sin pasar por la tool** en
  consultas de soporte — la instrucción del agente (`agent/agent_definition.yaml`) lo fuerza
  explícitamente.
- `draft_reply` es siempre un **borrador**: en este ejemplo se devuelve tal cual al canal,
  pero en un despliegue real debería pasar por un paso de aprobación humana antes de enviarse
  — ver la nota en `docs/agent-architecture.md`.
- El modelo nunca debe inventar políticas, precios o compromisos — esa restricción va
  explícita en el prompt (`src/claude_triage/prompt.py`), no es responsabilidad de Foundry.

## Reglas para el propio Claude Code al trabajar acá

- Cualquier cambio al prompt va en `src/claude_triage/prompt.py` y debe reflejarse en
  `docs/prompt-design.md` si cambia el contrato de salida (los campos del JSON).
- Si el contrato de salida de la tool cambia, actualizar también
  `agent/tools/generate_claude_triage.json` (el schema que Foundry usa para saber qué
  parámetros pasar y qué esperar de vuelta) — los tres deben quedar consistentes.
- No mezclar lógica de Azure/Foundry dentro de `claude_triage/` — esa carpeta debe poder
  testearse y reutilizarse fuera de este proyecto específico.
