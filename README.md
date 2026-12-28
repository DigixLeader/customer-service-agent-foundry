# Customer Service Agent — Microsoft AI Foundry + Claude

Agente de atención al cliente pensado para instalarse en **Microsoft AI Foundry (Azure AI
Foundry Agent Service)**. El agente de Foundry actúa como **orquestador**: recibe la consulta
del cliente y decide cuándo invocar la herramienta `generate_claude_triage`, que es la que
hace el razonamiento real — llamando a la **API de Claude (Anthropic)** con el prompt ya
diseñado (resumen, sentimiento, categoría, borrador de respuesta).

No es un producto terminado: es un esqueleto para clonar, adaptar y entender **cómo separar
la lógica de un agente (prompt, modelo, herramientas) de la plataforma donde se instala**.

## Arquitectura en una línea

```
Cliente → Azure AI Foundry Agent (orquesta, decide tool-calling)
            │
            ▼
   tool: generate_claude_triage  (Azure Function / FastAPI)
            │
            ▼
     Claude API (Anthropic) — hace el razonamiento real
            │
            ▼
   JSON estructurado: summary, sentiment, suggested_category, draft_reply
            │
            ▼
   Foundry Agent devuelve la respuesta al canal del cliente
```

Ver `docs/agent-architecture.md` para el detalle completo y por qué se decidió este split
(Foundry orquesta, Claude razona) en vez de usar un modelo nativo de Foundry para todo.

## Estructura del repo

```
├── CLAUDE.md                        # contexto raíz para Claude Code al trabajar en este repo
├── docs/
│   ├── agent-architecture.md        # por qué este split Foundry/Claude, flujo completo
│   ├── prompt-design.md             # diseño del prompt que usa la tool (XML tags, JSON de salida)
│   └── foundry-deployment.md        # pasos para instalar el agente en AI Foundry
├── agent/
│   ├── agent_definition.yaml        # spec del agente de Foundry (nombre, modelo, tools)
│   └── tools/
│       └── generate_claude_triage.json   # schema de la function tool que expone Foundry
├── src/
│   ├── claude_triage/
│   │   ├── prompt.py                # arma el prompt (misma lógica, en Python)
│   │   ├── client.py                # llamada a la API de Claude
│   │   └── schema.py                # modelos Pydantic de entrada/salida
│   ├── tool_server/
│   │   └── app.py                   # FastAPI que expone la tool para que Foundry la invoque
│   └── deploy_agent.py              # script que crea/actualiza el agente en Foundry (SDK)
├── tests/
│   ├── test_prompt.py
│   └── test_client.py               # mockea la llamada HTTP a Claude
├── requirements.txt
├── .env.example
└── .github/workflows/ci.yml         # lint + tests en cada push, sin depender de tu PC/Mac
```

## Quickstart

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # completar ANTHROPIC_API_KEY, AZURE_AI_PROJECT_ENDPOINT, etc.

# Correr la tool localmente
uvicorn src.tool_server.app:app --reload --port 8000

# Correr tests
pytest tests/

# Crear/actualizar el agente en AI Foundry (requiere az login + permisos sobre el proyecto)
python src/deploy_agent.py
```

Ver `docs/foundry-deployment.md` para el paso a paso completo de instalación en Azure AI Foundry.
