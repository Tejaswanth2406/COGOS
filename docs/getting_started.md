# Getting Started with CogOS

## Prerequisites

- Python 3.10+
- An [Anthropic API key](https://console.anthropic.com/)

## Installation

```bash
# 1. Unzip and enter the project
unzip cogos.zip
cd cogos

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment
cp .env.example .env
# Open .env and set: ANTHROPIC_API_KEY=sk-ant-...
```

## Verify Installation (no API key needed)

```bash
python scripts/demo.py
```

This runs all subsystems — memory, world model, goals, agents, self-model — without making any API calls.

## Run the Interactive System

```bash
python -m cogos.main
```

### Interactive Commands

| Command | Description |
|---|---|
| `/status` | Full system stats across all subsystems |
| `/reflect` | Trigger a self-reflection cycle |
| `/memory` | Show working memory and recent episodes |
| `/goals` | Show active and completed goals |
| `/world` | Show the current world model |
| `/quit` | Exit |

Any other input is processed through the full cognitive pipeline.

## Run Tests

```bash
pytest tests/ -v
```

## Configuration

Edit `.env` to adjust behaviour:

| Variable | Default | Description |
|---|---|---|
| `ANTHROPIC_API_KEY` | required | Your Anthropic API key |
| `COGOS_LOG_LEVEL` | `INFO` | Logging verbosity (`DEBUG`, `INFO`, `WARNING`) |
| `COGOS_MAX_MEMORY_EPISODES` | `1000` | Episodic memory capacity |
| `COGOS_LOOP_INTERVAL_SECONDS` | `5` | Cognitive loop tick rate |
| `COGOS_MAX_AGENTS` | `10` | Max specialist agents |

## Example Session

```
You: What is the relationship between prediction and learning?

CogOS: Prediction and learning are deeply intertwined — learning
essentially is the process of reducing prediction error. When a system
makes a prediction and observes reality, the gap between expectation
and observation is the signal that drives model updates...

You: /reflect

[Self-Reflection]
I've been exploring the relationship between prediction and cognition.
My world model currently tracks 2 objects and 2 causal links. The
most uncertain aspect of my reasoning is around consciousness...

You: /status
[System Status panel showing memory, world model, goal, LLM stats]
```

## Extending the System

See `docs/architecture.md` for a guide on adding new specialist agents,
subscribing to events, and extending the world model.
