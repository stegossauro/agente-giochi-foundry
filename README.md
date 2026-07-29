# Game Identifier Agent (Azure AI Foundry)

## Business Problem

Multi-agent systems break down when one agent's output can't be reliably consumed by the next. This project solves that at the interface level: a CLI that identifies a video game from a free-text description via an agent published on Azure AI Foundry, but instead of returning plain text, it emits a self-describing JSON envelope (agent identity, timestamp, original request, result, conversation id) as JSON Lines — so any downstream agent or service can consume it without parsing free text.

## Architecture

```
        description (text)
                │
                ▼
┌──────────────────────────────┐
│  agente_giochi.py            │
│  AIProjectClient + AzureKey  │
│  → published Foundry agent   │
└──────────────────────────────┘
                │
   JSON envelope (stdout, JSON Lines)
                │
                ▼
┌──────────────────────────────┐
│  another agent / service     │
│  (consumes the JSON input)   │
└──────────────────────────────┘
```

## Tech Stack

- Python 3.10+
- Azure AI Foundry (`AIProjectClient`, key-based auth)
- OpenAI-compatible client via `get_openai_client()`

## Setup & Run

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install python-dotenv

cp .env.example .env   # set endpoint_giochi and api_key_giochi

python agente_giochi.py "a block-building game, cubic world, survival"
```

Interactive mode (multi-turn, context kept via `response_id`):

```bash
python agente_giochi.py
```

Pipe to a downstream agent:

```bash
python agente_giochi.py "cubic world, blocks, crafting" | python downstream_agent.py
```

## JSON Output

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

## Security

Credentials live only in `.env` (git-ignored). Rotate immediately from the Azure AI Foundry portal if exposed.

## License

MIT
