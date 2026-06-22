"""Identify a game from its description by invoking the agent published on the
Azure AI Foundry portal through AIProjectClient with key-based authentication
(AzureKeyCredential).

The output is serialized to JSON, so it can be piped (stdin/stdout) to another
agent or service for further processing.

Usage:
    python agente_giochi.py "a block-building game, cubic world, survival..."
    python agente_giochi.py            # interactive mode, with memory across turns

Example pipeline to another agent:
    python agente_giochi.py "cubic world, blocks" | python downstream_agent.py
"""

import json
import os
import sys
from datetime import datetime, timezone

from azure.ai.projects import AIProjectClient
from azure.core.credentials import AzureKeyCredential
from dotenv import load_dotenv

load_dotenv()

ENDPOINT = os.getenv("endpoint_giochi")
API_KEY = os.getenv("api_key_giochi")
AGENT_NAME = "agente-primario2"
AGENT_VERSION = "12"
EXIT_COMMANDS = {"quit", "exit"}


def identify(openai_client, description: str, previous_response_id: str | None = None):
    """Send the description to the published agent.

    Returns (response_text, response_id) — the response_id must be passed to the
    next call to keep the conversation context.
    """
    kwargs = {}
    if previous_response_id is not None:
        kwargs["previous_response_id"] = previous_response_id
    response = openai_client.responses.create(
        input=description,
        extra_body={"agent_reference": {
            "name": AGENT_NAME,
            "version": AGENT_VERSION,
            "type": "agent_reference",
        }},
        **kwargs,
    )
    return response.output_text, response.id


def _coerce_result(text: str):
    """If the agent already replied in JSON, return it as an object; otherwise
    return the raw text. This keeps the `result` field machine-readable when
    possible."""
    try:
        return json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return text


def build_envelope(description: str, text: str, response_id: str) -> dict:
    """Build the standard JSON envelope to pass to the next agent."""
    return {
        "agent": {"name": AGENT_NAME, "version": AGENT_VERSION},
        "status": "ok",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "request": {"description": description},
        "result": _coerce_result(text),
        "response_id": response_id,
    }


def emit(envelope: dict) -> None:
    """Print the envelope as a single JSON line (JSON Lines), ideal for being
    read line by line by a downstream process."""
    print(json.dumps(envelope, ensure_ascii=False))


def main() -> None:
    if not ENDPOINT or not API_KEY:
        emit({
            "status": "error",
            "error": "missing variables in the .env file: endpoint_giochi and/or api_key_giochi.",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
        sys.exit(1)

    project_client = AIProjectClient(
        endpoint=ENDPOINT,
        credential=AzureKeyCredential(API_KEY),
    )
    openai_client = project_client.get_openai_client(api_key=API_KEY)

    description_arg = " ".join(sys.argv[1:]).strip()

    if description_arg:
        text, response_id = identify(openai_client, description_arg)
        emit(build_envelope(description_arg, text, response_id))
        return

    # Interactive mode: the guidance goes to stderr so it does not pollute the
    # JSON stream on stdout (which stays consumable by another agent).
    print(
        "Describe the game and press Enter. Add more details to narrow it down "
        "(empty line or type 'quit' to exit).\n",
        file=sys.stderr,
    )
    previous_response_id = None
    while True:
        try:
            description = input("Description> ").strip()
        except (EOFError, KeyboardInterrupt):
            print(file=sys.stderr)
            break
        if not description or description.lower() in EXIT_COMMANDS:
            break
        text, previous_response_id = identify(openai_client, description, previous_response_id)
        emit(build_envelope(description, text, previous_response_id))


if __name__ == "__main__":
    main()
