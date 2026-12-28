# Instalación en Microsoft AI Foundry

Cargar este archivo cuando la tarea es desplegar o reconfigurar el agente en Azure AI Foundry.

## Prerrequisitos

- Un proyecto de **Azure AI Foundry** creado (portal.azure.com o ai.azure.com).
- `az` CLI instalado y autenticado (`az login`), con acceso al proyecto de Foundry.
- Un endpoint público (o accesible desde Azure) donde corra `src/tool_server` — por ejemplo
  una Azure Function o un App Service. Para pruebas locales se puede exponer con `ngrok` o
  similar; para producción, desplegar como Azure Function (recomendado, serverless).
- Una API key de Anthropic (`ANTHROPIC_API_KEY`) cargada como variable de entorno segura en
  donde corra `tool_server` (Azure Key Vault + referencia en la configuración de la Function
  / App Service, no como variable de entorno plana en producción).

## Paso 1 — Desplegar la tool (`src/tool_server`)

```bash
# Ejemplo con Azure Functions Core Tools, asumiendo que el proyecto ya está
# empaquetado como Azure Function (ver carpeta function_app/ si se adapta este ejemplo)
func azure functionapp publish <nombre-de-tu-function-app>
```

Anotar la URL pública resultante (ej. `https://nimbuscare-triage.azurewebsites.net`) — se usa
en el paso 3.

## Paso 2 — Crear el agente en Foundry

`src/deploy_agent.py` usa el SDK `azure-ai-projects` para crear (o actualizar, si ya existe)
el agente a partir de `agent/agent_definition.yaml`:

```bash
export AZURE_AI_PROJECT_ENDPOINT="https://<tu-proyecto>.services.ai.azure.com/api/projects/<proyecto>"
export TOOL_SERVER_URL="https://nimbuscare-triage.azurewebsites.net"

python src/deploy_agent.py
```

El script:

1. Lee `agent/agent_definition.yaml` (nombre, modelo orquestador, instructions).
2. Lee `agent/tools/generate_claude_triage.json` (schema de la tool) y lo registra como
   *function tool* del agente, apuntando a `TOOL_SERVER_URL`.
3. Crea el agente si no existe, o actualiza su definición si ya existe (idempotente).

## Paso 3 — Conectar un canal

Desde el portal de Azure AI Foundry, asociar el agente creado a un canal (Web Chat embebido,
Microsoft Teams, o la API de Foundry directamente si otro sistema va a conversar con él).

## Paso 4 — Probar

```bash
python src/deploy_agent.py --test "Hola, hice un pedido hace 10 días y todavía no llega"
```

(`deploy_agent.py` incluye un modo `--test` que envía un mensaje de prueba al agente recién
creado y muestra la respuesta final, para validar que el tool-calling a Claude funciona antes
de conectar un canal real.)

## Troubleshooting

- **El agente responde pero sin pasar por Claude**: revisar que las `instructions` en
  `agent_definition.yaml` fuercen explícitamente el uso de la tool para cualquier consulta de
  soporte — un modelo orquestador puede "decidir" responder directo si la instrucción no es
  suficientemente explícita.
- **Error 401 al llamar la tool**: la API key de Anthropic no está disponible en el entorno
  donde corre `tool_server` — revisar la configuración de variables de entorno / Key Vault.
- **Timeout del tool-calling**: Foundry tiene un timeout por invocación de tool; si el callout
  a Claude tarda mucho, revisar el timeout configurado en `src/claude_triage/client.py`.
