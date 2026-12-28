"""Crea o actualiza el agente en Azure AI Foundry a partir de agent/agent_definition.yaml.

Requiere:
  - az login previo (usa DefaultAzureCredential)
  - AZURE_AI_PROJECT_ENDPOINT configurado
  - TOOL_SERVER_URL configurado (URL pública donde corre src/tool_server/app.py)

Uso:
  python src/deploy_agent.py                 # crea o actualiza el agente
  python src/deploy_agent.py --test "mensaje" # además, envía un mensaje de prueba

Nota: este script asume el SDK azure-ai-projects (paquete "azure-ai-projects" en
requirements.txt). La forma exacta de los objetos puede variar entre versiones del SDK —
revisar la documentación oficial de Azure AI Foundry Agent Service si cambia la API.
"""
import argparse
import json
import os
import sys
from pathlib import Path

import yaml
from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential

REPO_ROOT = Path(__file__).resolve().parent.parent
AGENT_DEFINITION_PATH = REPO_ROOT / "agent" / "agent_definition.yaml"


def load_agent_definition() -> dict:
    with open(AGENT_DEFINITION_PATH, encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_tool_schema(reference: str) -> dict:
    tool_path = REPO_ROOT / reference
    with open(tool_path, encoding="utf-8") as f:
        return json.load(f)


def build_tool_definitions(definition: dict, tool_server_url: str) -> list[dict]:
    tools = []
    for tool_entry in definition.get("tools", []):
        schema = load_tool_schema(tool_entry["reference"])
        schema["function"]["endpoint"] = f"{tool_server_url.rstrip('/')}/generate_claude_triage"
        tools.append(schema)
    return tools


def get_client() -> AIProjectClient:
    endpoint = os.environ.get("AZURE_AI_PROJECT_ENDPOINT")
    if not endpoint:
        sys.exit("AZURE_AI_PROJECT_ENDPOINT no está configurada.")
    return AIProjectClient(endpoint=endpoint, credential=DefaultAzureCredential())


def create_or_update_agent(client: AIProjectClient, definition: dict, tools: list[dict]):
    existing = None
    for agent in client.agents.list_agents():
        if agent.name == definition["name"]:
            existing = agent
            break

    if existing:
        print(f"Actualizando agente existente: {existing.id}")
        return client.agents.update_agent(
            agent_id=existing.id,
            model=definition["model"]["deployment_name"],
            instructions=definition["instructions"],
            tools=tools,
            temperature=definition["model"].get("temperature", 0.0),
        )

    print("Creando agente nuevo...")
    return client.agents.create_agent(
        name=definition["name"],
        description=definition.get("description", ""),
        model=definition["model"]["deployment_name"],
        instructions=definition["instructions"],
        tools=tools,
        temperature=definition["model"].get("temperature", 0.0),
    )


def send_test_message(client: AIProjectClient, agent_id: str, message: str):
    thread = client.agents.create_thread()
    client.agents.create_message(thread_id=thread.id, role="user", content=message)
    run = client.agents.create_and_process_run(thread_id=thread.id, agent_id=agent_id)

    print(f"Run status: {run.status}")
    messages = client.agents.list_messages(thread_id=thread.id)
    for msg in messages:
        if msg.role == "assistant":
            print("Respuesta del agente:\n", msg.content)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--test", help="Mensaje de prueba a enviar al agente tras crearlo/actualizarlo")
    args = parser.parse_args()

    tool_server_url = os.environ.get("TOOL_SERVER_URL")
    if not tool_server_url:
        sys.exit("TOOL_SERVER_URL no está configurada (URL pública de src/tool_server).")

    definition = load_agent_definition()
    tools = build_tool_definitions(definition, tool_server_url)

    client = get_client()
    agent = create_or_update_agent(client, definition, tools)
    print(f"Agente listo: id={agent.id} name={definition['name']}")

    if args.test:
        send_test_message(client, agent.id, args.test)


if __name__ == "__main__":
    main()
