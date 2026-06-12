"""
cogos/main.py — Main entry point. Assembles and runs CogOS.

Wires all subsystems together and starts the interactive cognitive loop.
"""

from __future__ import annotations

import asyncio
import logging

from rich.console import Console
from rich.panel import Panel
from rich.text import Text

from cogos.agents.workspace import GlobalWorkspace
from cogos.core.event_bus import EventBus
from cogos.core.kernel import CognitiveKernel
from cogos.goals.goal_manager import GoalManager
from cogos.memory.memory_system import MemorySystem
from cogos.perception.perception_engine import PerceptionEngine
from cogos.reasoning.llm_interface import LLMInterface
from cogos.reasoning.reasoning_engine import ReasoningEngine
from cogos.reflection.self_model import SelfModel
from cogos.utils.config import CogOSConfig
from cogos.utils.logging_setup import setup_logging
from cogos.world_model.world_model import WorldModel

console = Console()
logger = logging.getLogger(__name__)


def build_cogos(config: CogOSConfig) -> ReasoningEngine:
    """
    Assemble and wire all cognitive subsystems.
    Returns the main ReasoningEngine interface.
    """
    # Core infrastructure
    event_bus = EventBus()
    kernel = CognitiveKernel(event_bus)

    # Cognitive subsystems
    memory = MemorySystem(max_episodes=config.max_memory_episodes)
    world_model = WorldModel()
    goal_manager = GoalManager()
    self_model = SelfModel()
    workspace = GlobalWorkspace()
    perception = PerceptionEngine(event_bus)

    # Set event bus connections
    memory.set_event_bus(event_bus)
    world_model.set_event_bus(event_bus)
    goal_manager.set_event_bus(event_bus)
    workspace.set_event_bus(event_bus)

    # LLM + Reasoning
    llm = LLMInterface()
    engine = ReasoningEngine(
        llm_interface=llm,
        memory_system=memory,
        world_model=world_model,
        goal_manager=goal_manager,
        global_workspace=workspace,
        event_bus=event_bus,
        self_model=self_model,
    )

    # Register all subsystems with kernel
    kernel.register_subsystem("memory", memory, attention_weight=2.0)
    kernel.register_subsystem("world_model", world_model, attention_weight=1.5)
    kernel.register_subsystem("goal_manager", goal_manager, attention_weight=2.0)
    kernel.register_subsystem("workspace", workspace, attention_weight=1.0)
    kernel.register_subsystem("reasoning_engine", engine, attention_weight=3.0)

    # Seed world model with foundational objects
    world_model.add_object("CogOS", "cognitive_system", {"version": "1.0", "status": "running"})
    world_model.add_object("user", "human_agent", {"interaction_count": 0})
    world_model.add_causal_relation("user", "CogOS", strength=0.9, label="interacts_with")

    # Seed initial memory
    memory.learn("cogos_purpose", "CogOS is a persistent cognitive system designed to think, remember, and learn continuously.")
    memory.learn("llm_role", "The LLM is the language cortex; all other subsystems provide grounding context.")

    logger.info("CogOS assembled successfully.")
    return engine


def print_status(engine: ReasoningEngine) -> None:
    """Print a rich status panel."""
    stats_lines = []
    stats_lines.append(f"Memory: {engine.memory.get_stats()}")
    stats_lines.append(f"World: {engine.world.get_stats()}")
    stats_lines.append(f"Goals: {engine.goals.get_stats()}")
    stats_lines.append(f"LLM: {engine.llm.get_stats()}")
    stats_lines.append(f"Workspace: {engine.workspace.get_stats()}")
    stats_lines.append(f"Self-model: {engine.self_model.get_stats()}")

    console.print(Panel(
        "\n".join(stats_lines),
        title="[bold cyan]CogOS System Status[/bold cyan]",
        border_style="cyan",
    ))


async def run_interactive(engine: ReasoningEngine) -> None:
    """Run the interactive REPL."""
    console.print(Panel(
        "[bold green]CogOS — Cognitive Operating System[/bold green]\n"
        "A persistent AI with memory, goals, and continuous reflection.\n\n"
        "Commands: [cyan]/status[/cyan] [cyan]/reflect[/cyan] [cyan]/memory[/cyan] [cyan]/goals[/cyan] [cyan]/world[/cyan] [cyan]/quit[/cyan]",
        border_style="green",
    ))

    while True:
        try:
            user_input = console.input("\n[bold yellow]You:[/bold yellow] ").strip()
        except (EOFError, KeyboardInterrupt):
            console.print("\n[dim]Shutting down CogOS...[/dim]")
            break

        if not user_input:
            continue

        # Built-in commands
        if user_input == "/quit":
            break
        elif user_input == "/status":
            print_status(engine)
            continue
        elif user_input == "/reflect":
            console.print("[dim]Running reflection cycle...[/dim]")
            reflection = await engine.run_reflection_cycle()
            console.print(Panel(reflection, title="[magenta]Self-Reflection[/magenta]", border_style="magenta"))
            continue
        elif user_input == "/memory":
            console.print(Panel(engine.memory.get_context_summary(), title="[blue]Working Memory[/blue]", border_style="blue"))
            recent = engine.memory.episodic.recall_recent(hours=1, n=5)
            if recent:
                lines = [f"• {m.content[:80]}" for m in recent]
                console.print(Panel("\n".join(lines), title="[blue]Recent Episodes[/blue]", border_style="blue"))
            continue
        elif user_input == "/goals":
            console.print(Panel(engine.goals.get_summary(), title="[yellow]Goals[/yellow]", border_style="yellow"))
            continue
        elif user_input == "/world":
            console.print(Panel(engine.world.get_world_summary(), title="[green]World Model[/green]", border_style="green"))
            continue

        # Process through cognitive pipeline
        console.print("[dim]Thinking...[/dim]")
        response = await engine.process_input(user_input)
        console.print(f"\n[bold cyan]CogOS:[/bold cyan] {response}")


async def main() -> None:
    config = CogOSConfig.from_env()
    setup_logging(config.log_level)

    engine = build_cogos(config)
    await run_interactive(engine)


if __name__ == "__main__":
    asyncio.run(main())
