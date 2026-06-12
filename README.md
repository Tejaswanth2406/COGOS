<img width="1905" height="825" alt="image" src="https://github.com/user-attachments/assets/7e770831-d831-44f4-ab56-954e50913fd3" />
# CogOS — Cognitive Operating System

A production-grade Python implementation of the layered cognitive architecture described in the theoretical framework above.

## Overview

CogOS is not just an AI wrapper. It is a persistent cognitive loop system with:

- **Cognitive Kernel** — attention allocation, goal scheduling, identity persistence
- **Multi-layer Memory** — sensory cache → working memory → episodic → semantic
- **World Model** — causal object/event graph with predictive updating
- **Goal Manager** — intrinsic motivation, goal hierarchies, autonomous task generation
- **Reflection Engine** — meta-cognition, self-critique, belief tracking
- **Multi-Agent Workspace** — competing specialist agents, global workspace theory
- **Continuous Cognitive Loop** — runs asynchronously, not just on prompt
- **Self-Model** — tracks capabilities, uncertainty, identity across time

## Architecture

```
Perception Layer
      ↓
Global Workspace (attention economy)
      ↓
 ┌────┴────────────────┐
World Model      Memory System      Goal System
 └────┬────────────────┘
      ↓
Reasoning Layer (LLM + Planners)
      ↓
Reflection Layer
      ↓
Self-Model Layer
      ↓
Action Layer
      ↓
Continuous Learning
```

## Quick Start

```bash
pip install -r requirements.txt
cp .env.example .env
# Add your ANTHROPIC_API_KEY to .env

python -m cogos.main
```

## Running the Demo

```bash
python scripts/demo.py
```

## Running Tests

```bash
pytest tests/ -v
```

## Project Structure

```
cogos/
├── cogos/
│   ├── core/           # Kernel, event bus, base types
│   ├── memory/         # Multi-layer memory system
│   ├── agents/         # Specialist sub-agents, global workspace
│   ├── reasoning/      # LLM interface, planner, critic
│   ├── world_model/    # Causal world model, predictions
│   ├── goals/          # Goal manager, intrinsic motivation
│   ├── perception/     # Perception engine, input normalization
│   ├── reflection/     # Meta-cognition, self-model, belief tracker
│   └── utils/          # Logging, config, helpers
├── tests/
├── docs/
└── scripts/
```
