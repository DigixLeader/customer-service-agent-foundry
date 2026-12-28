# Arquitectura: por qué Foundry orquesta y Claude razona

Cargar este archivo cuando la tarea toca `agent/agent_definition.yaml`, `src/deploy_agent.py`
o el contrato entre Foundry y la tool.

## El problema con usar solo el modelo nativo de Foundry

Azure AI Foundry Agent Service requiere un modelo del catálogo (GPT-4o, GPT-4.1, etc.) para
desplegar un agente — es la plataforma la que maneja el hilo de conversación, el estado y el
tool-calling loop. Pero el objetivo de este proyecto es que **el razonamiento de negocio lo
haga Claude**, no el modelo de Foundry.

La solución: el modelo de Foundry se usa con el mínimo rol posible — **orquestador delgado**
— y toda consulta de soporte se delega de inmediato a una *function tool* que internamente
llama a la API de Claude.

## Flujo completo

```
1. Cliente escribe su consulta en el canal conectado a Foundry (Teams, Web Chat, etc.)
2. El agente de Foundry (modelo orquestador) recibe el mensaje
3. Las instructions del agente (agent/agent_definition.yaml) le indican:
   "para cualquier consulta de soporte, llamá SIEMPRE a generate_claude_triage
    con el texto del cliente y el canal de origen, y devolvé su draft_reply tal cual"
4. Foundry invoca la tool generate_claude_triage (HTTP, ver src/tool_server/app.py)
5. La tool arma el prompt (src/claude_triage/prompt.py) y llama a la API de Claude
   (src/claude_triage/client.py)
6. Claude devuelve JSON: { summary, sentiment, suggested_category, draft_reply }
7. La tool devuelve ese JSON a Foundry
8. El agente de Foundry responde al cliente con draft_reply
```

## Por qué no dejar que el modelo de Foundry genere la respuesta directamente

- **Consistencia del prompt**: el prompt que arma la sugerencia (tono por canal, restricción
  de no inventar políticas/precios) está diseñado y versionado en un solo lugar
  (`src/claude_triage/prompt.py`). Si la generación quedara en manos del modelo de Foundry,
  habría que reimplementar y mantener ese mismo diseño de prompt en otro lugar.
- **Portabilidad**: la lógica de negocio (`claude_triage/`) no depende de Azure. Se puede
  testear, versionar y eventualmente exponer desde cualquier otra plataforma (Salesforce,
  un bot de Slack, etc.) sin tocarla — solo cambia quién la invoca.
- **Trazabilidad**: cada respuesta generada por Claude puede loguearse con su prompt exacto,
  independiente de los logs de Foundry.

## Nota importante sobre aprobación humana

Este repo, para mantenerse como ejemplo simple, hace que el agente responda `draft_reply`
directamente al cliente. **En un despliegue real de atención al cliente, esto normalmente no
es recomendable sin revisión humana** para casos sensibles (reclamos, cancelaciones,
reembolsos). Un patrón más seguro:

- La tool devuelve el `draft_reply` pero el agente de Foundry lo entrega a una cola/bandeja
  de un agente humano en vez de enviarlo directo al cliente, igual que el panel LWC del
  ejemplo original de Salesforce (ver historial de este repo / conversación de diseño).
- Esto se configura ajustando las `instructions` en `agent/agent_definition.yaml` y el canal
  de salida conectado al agente, no la tool en sí.

## Seguridad y secretos

- La API key de Anthropic vive en una variable de entorno (`ANTHROPIC_API_KEY`), nunca en el
  repo. En producción, en un Azure Key Vault referenciado desde la configuración de la Azure
  Function / App Service que hostea `tool_server`.
- El endpoint de la tool (`src/tool_server`) debe protegerse (API key de Azure Functions,
  o autenticación Entra ID) para que solo Foundry pueda invocarlo — no debe quedar público
  sin autenticación.
