# Game identifier agent (Azure AI Foundry)

A Python CLI that identifies a video game from a textual description by invoking
an **agent published on Azure AI Foundry**. The output is serialized to
**JSON (JSON Lines)** so it can be piped to another agent or service for
downstream processing.

---

## Table of contents

- [Why JSON output](#why-json-output)
- [Architecture](#architecture)
- [Requirements](#requirements)
- [Installation](#installation)
- [Configuration (`.env`)](#configuration-env)
- [Usage](#usage)
  - [One-shot mode](#one-shot-mode-command-line-argument)
  - [Interactive mode](#interactive-mode-with-memory)
  - [Pipeline to another agent](#pipeline-to-another-agent)
- [JSON output format](#json-output-format)
- [Project files](#project-files)
- [Security](#security)

---

## Why JSON output

In a chain of agents, what matters is that one agent's result is
**machine-readable**: a second agent must be able to consume it without having
to parse free text. That is why `agente_giochi.py` no longer prints just the
textual reply, but a structured, self-describing **JSON envelope** (which agent
replied, timestamp, original request, result, conversation id).

The stream uses the **JSON Lines** format (one JSON object per line): this makes
it readable line by line by a downstream process, even in multi-turn
interactive mode.

## Architecture

```
                 description (text)
                        │
                        ▼
        ┌──────────────────────────────┐
        │       agente_giochi.py        │
        │  AIProjectClient + AzureKey   │
        │  → published Foundry agent    │
        └──────────────────────────────┘
                        │
                  JSON envelope          (stdout, JSON Lines)
                        │
                        ▼
        ┌──────────────────────────────┐
        │      another agent / service  │
        │     (consumes the JSON input) │
        └──────────────────────────────┘
```

Authentication is performed with a **key** (`AzureKeyCredential`); the
OpenAI-compatible client is obtained from `AIProjectClient.get_openai_client()`
and the published agent is referenced via `extra_body.agent_reference`
(name + version).

## Requirements

- Python 3.10+ (the `str | None` syntax is used)
- An agent published on Azure AI Foundry with endpoint and API key

## Installation

```bash
python -m venv .venv
source .venv/bin/activate        # on Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install python-dotenv        # used to load the .env file
```

> Note: `requirements.txt` lists `azure-ai-project` and `openai`.
> `python-dotenv` is also required to load the `.env` file.

## Configuration (`.env`)

Copy `.env.example` to `.env` and fill in the real values:

```bash
cp .env.example .env
```

Variables used by `agente_giochi.py`:

| Variable          | Description                                    |
|-------------------|------------------------------------------------|
| `endpoint_giochi` | Azure AI Foundry project endpoint              |
| `api_key_giochi`  | API key for key-based authentication           |

The `.env` file is **not committed** (it is in `.gitignore`).

## Usage

### One-shot mode (command-line argument)

```bash
python agente_giochi.py "a block-building game, cubic world, survival"
```

Prints a single JSON line with the result.

### Interactive mode (with memory)

```bash
python agente_giochi.py
```

Enter the description and press Enter; add more details to narrow it down. The
context is kept across turns thanks to the `response_id` returned by the agent
and passed back to the next call (`previous_response_id`). Empty line or
`quit`/`exit` to leave.

In this mode the guidance and prompts are written to **stderr**, while only the
clean JSON stream stays on **stdout**, consumable by another process.

### Pipeline to another agent

Since the output is JSON on stdout, it can be passed downstream directly:

```bash
python agente_giochi.py "cubic world, blocks, crafting" | python downstream_agent.py
```

On the consumer side, in Python:

```python
import json, sys

for line in sys.stdin:
    envelope = json.loads(line)
    if envelope.get("status") != "ok":
        continue
    game = envelope["result"]      # dict if the agent replies in JSON, otherwise string
    # ... process the result ...
```

## JSON output format

Successful response (`status: "ok"`):

```json
{
  "agent": { "name": "agente-primario2", "version": "12" },
  "status": "ok",
  "timestamp": "2026-06-22T19:30:00.000000+00:00",
  "request": { "description": "cubic world, blocks, survival" },
  "result": "Minecraft",
  "response_id": "resp_abc123"
}
```

| Field         | Type             | Meaning                                                                      |
|---------------|------------------|------------------------------------------------------------------------------|
| `agent`       | object           | Name and version of the invoked Foundry agent                                |
| `status`      | string           | `"ok"` or `"error"`                                                           |
| `timestamp`   | string (ISO 8601, UTC) | When the response was produced                                          |
| `request`     | object           | The description sent to the agent                                            |
| `result`      | object \| string | The agent result. If the agent already replies in JSON it is returned as an **object**, otherwise as **raw text** |
| `response_id` | string           | Response id, used to keep context across subsequent turns                    |

On configuration error:

```json
{
  "status": "error",
  "error": "missing variables in the .env file: endpoint_giochi and/or api_key_giochi.",
  "timestamp": "2026-06-22T19:30:00.000000+00:00"
}
```

> The `result` field is "smart": the `_coerce_result` function tries to parse
> the agent's reply as JSON. If it succeeds, the result is a nested object
> (maximum interoperability with the downstream agent); otherwise it stays a
> string.

## Project files

| File                | Description                                                            |
|---------------------|-----------------------------------------------------------------------|
| `agente_giochi.py`  | Main CLI: identifies the game and produces the JSON envelope           |
| `az_call_agent.py`  | Minimal example of invoking a Foundry agent (reference)               |
| `requirements.txt`  | Python dependencies                                                    |
| `.env.example`      | Environment variables template                                         |
| `.gitignore`        | Excludes `.env`, Python cache, system/editor files                    |

## Security

- Credentials live **only** in the `.env` file, excluded from version control.
- Never commit real keys or endpoints: use `.env.example` as a template.
- If a key has been exposed, **rotate it** from the Azure AI Foundry portal.
