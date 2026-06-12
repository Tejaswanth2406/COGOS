# CogOS Architecture

## Overview

CogOS is structured as a layered cognitive stack. Each layer has a single responsibility and communicates exclusively through the central `EventBus`.

```
┌─────────────────────────────────────────┐
│           Perception Layer              │
│   PerceptionEngine — input tagging,     │
│   importance scoring, event routing     │
└──────────────────┬──────────────────────┘
                   │ CognitiveEvent
┌──────────────────▼──────────────────────┐
│         Cognitive Kernel                │
│   Attention allocation, subsystem       │
│   scheduling, identity persistence      │
└──┬────────────┬────────────┬────────────┘
   │            │            │
┌──▼──┐    ┌───▼───┐   ┌────▼────┐
│World│    │Memory │   │  Goals  │
│Model│    │System │   │Manager  │
└──┬──┘    └───┬───┘   └────┬────┘
   └───────────┼────────────┘
               │
┌──────────────▼──────────────────────────┐
│         Global Workspace                │
│  Specialist agents compete for          │
│  attention. Winner is broadcast.        │
│                                         │
│  PatternAgent  CriticAgent              │
│  PlannerAgent  NoveltyAgent             │
│  ConsistencyAgent                       │
└──────────────┬──────────────────────────┘
               │
┌──────────────▼──────────────────────────┐
│         Reasoning Engine                │
│  Orchestrates the full cognitive loop.  │
│  Calls LLM with enriched context.       │
└──────────────┬──────────────────────────┘
               │
┌──────────────▼──────────────────────────┐
│         LLM Interface                   │
│  Claude (claude-sonnet-4-6)             │
│  The "language cortex" — not the        │
│  whole system, just one component.      │
└──────────────┬──────────────────────────┘
               │
┌──────────────▼──────────────────────────┐
│         Reflection Layer                │
│  SelfModel — beliefs, capabilities,     │
│  narrative identity, meta-cognition     │
└─────────────────────────────────────────┘
```

## Memory Layers

| Layer | Capacity | Retention | Purpose |
|---|---|---|---|
| Sensory Cache | 20 items | Seconds | Raw input buffer |
| Working Memory | 10 slots | Current session | Active reasoning context |
| Episodic Memory | 1000 items | Long-term | Autobiographical history |
| Semantic Memory | Unlimited | Permanent | Distilled knowledge |

## Cognitive Loop

Each kernel tick executes:

```
1. Perceive        — normalize and tag incoming input
2. Remember        — load relevant memories into working memory
3. Compete         — run specialist agent competition
4. Reason          — call LLM with full cognitive context
5. Store           — save response as episodic memory
6. Reflect         — periodic self-reflection (every 6 ticks)
7. Update          — update world model and self-model
```

## Global Workspace Theory

Multiple specialist agents run in parallel and produce candidate thoughts. Each thought has:
- **Confidence** — how certain the agent is
- **Novelty** — how surprising or new the thought is
- **Utility** — how useful it is for current goals

The attention score = `confidence × 0.4 + novelty × 0.3 + utility × 0.3`

The highest-scoring thought wins the workspace and is broadcast to all subsystems.

## Event Types

| Event | Source | Subscribers |
|---|---|---|
| `PERCEPTION` | PerceptionEngine | Memory, WorldModel |
| `THOUGHT` | ReasoningEngine | SelfModel, Memory |
| `REFLECTION` | ReasoningEngine | SelfModel |
| `MEMORY_STORE` | MemorySystem | — |
| `GOAL_CREATED` | GoalManager | ReasoningEngine |
| `AGENT_OUTPUT` | GlobalWorkspace | ReasoningEngine |
| `WORLD_UPDATE` | WorldModel | ReasoningEngine |
| `SELF_MODEL_UPDATE` | SelfModel | — |

## Extending CogOS

### Adding a new specialist agent

```python
from cogos.agents.workspace import SpecialistAgent
from cogos.core.types import AgentOutput

class MyAgent(SpecialistAgent):
    def __init__(self):
        super().__init__("MyAgent", "Describe what this agent does")

    async def process(self, context: dict) -> AgentOutput | None:
        # Inspect context, return a thought or None
        return AgentOutput(
            agent_name=self.name,
            content="My thought about the current situation",
            confidence=0.7,
            novelty=0.5,
            utility=0.6,
        )

# Register it
workspace.register(MyAgent())
```

### Adding a new event subscriber

```python
from cogos.core.types import EventType

async def on_reflection(event):
    print(f"System reflected: {event.content}")

event_bus.subscribe(EventType.REFLECTION, on_reflection)
```
