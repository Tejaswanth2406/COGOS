"""
scripts/demo.py — Demonstrates all CogOS subsystems without LLM calls.

Run this to verify the architecture works before using the full interactive mode.
Usage: python scripts/demo.py
"""

import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from cogos.agents.workspace import GlobalWorkspace
from cogos.core.event_bus import EventBus
from cogos.core.kernel import CognitiveKernel
from cogos.core.types import EventType, Priority
from cogos.goals.goal_manager import GoalManager
from cogos.memory.memory_system import MemorySystem
from cogos.reflection.self_model import SelfModel
from cogos.world_model.world_model import WorldModel


async def run_demo():
    print("=" * 60)
    print("  CogOS Architecture Demo (no LLM calls)")
    print("=" * 60)

    # Setup
    event_bus = EventBus()
    memory = MemorySystem(max_episodes=100)
    world_model = WorldModel()
    goal_manager = GoalManager()
    self_model = SelfModel()
    workspace = GlobalWorkspace()

    memory.set_event_bus(event_bus)
    world_model.set_event_bus(event_bus)
    goal_manager.set_event_bus(event_bus)
    workspace.set_event_bus(event_bus)

    print("\n[1] Memory System")
    print("-" * 40)
    memory.perceive("The sky is blue today.", tags=["observation", "nature"])
    memory.perceive("User asked about consciousness.", tags=["user_input", "philosophy"])
    ep = memory.remember("Learned that world models enable predictive reasoning.", importance=0.8, tags=["learning"])
    memory.learn("prediction_principle", "Systems that predict the future are more adaptive than reactive systems.")
    print(memory.get_context_summary())
    print(f"Stats: {memory.get_stats()}")

    print("\n[2] World Model")
    print("-" * 40)
    world_model.add_object("brain", "biological_system", {"neurons": "86 billion", "type": "organic"})
    world_model.add_object("ai_model", "computational_system", {"layers": "many", "type": "digital"})
    world_model.add_causal_relation("neurons", "thoughts", strength=0.9, label="generate")
    world_model.add_causal_relation("training_data", "ai_model", strength=0.95, label="shapes")
    pred = world_model.predict("The next input will be a question.", confidence=0.7)
    pred.resolve(correct=True)
    print(world_model.get_world_summary())
    print(f"Stats: {world_model.get_stats()}")

    print("\n[3] Goal Manager")
    print("-" * 40)
    custom_goal = goal_manager.add_goal(
        "Understand the relationship between information and consciousness",
        priority=Priority.HIGH,
    )
    sub_goal = goal_manager.add_goal(
        "Research integrated information theory",
        priority=Priority.MEDIUM,
        parent_goal_id=custom_goal.goal_id,
    )
    print(goal_manager.get_summary())
    top = goal_manager.get_top_goal()
    if top:
        print(f"Top goal task: {goal_manager.generate_task_for_goal(top)}")

    print("\n[4] Self-Model")
    print("-" * 40)
    self_model.add_belief("consciousness_uncertain", "The nature of consciousness remains deeply uncertain.", 0.95, "observation")
    self_model.add_belief("information_key", "Information processing is central to cognition.", 0.85, "reasoning")
    self_model.record_reflection("I notice I am reasoning about the very nature of cognition itself.")
    print(self_model.get_capability_summary())
    print(f"\nUncertain beliefs: {[b.statement[:50] for b in self_model.get_uncertain_beliefs(0.9)]}")

    print("\n[5] Global Workspace Competition")
    print("-" * 40)
    recent_mems = [m.content for m in memory.episodic.recall_recent(hours=1, n=5)]
    context = {
        "recent_memories": recent_mems,
        "last_thought": "Information processing enables cognition.",
        "top_goal": "Understand consciousness",
        "current_topic": "consciousness and AI",
        "beliefs": [b.statement for b in self_model.get_top_beliefs(3)],
    }
    winner = await workspace.run_competition(context)
    if winner:
        print(f"Winner: [{winner.agent_name}] (score={winner.attention_score:.2f})")
        print(f"Content: {winner.content}")

    print("\n[6] Event Bus History")
    print("-" * 40)
    recent_events = event_bus.get_recent_events(n=5)
    for ev in recent_events:
        print(f"  {ev}")

    print("\n[7] Kernel Status")
    print("-" * 40)
    kernel = CognitiveKernel(event_bus)
    kernel.register_subsystem("memory", memory, 2.0)
    kernel.register_subsystem("world_model", world_model, 1.5)
    kernel.register_subsystem("goals", goal_manager, 2.0)
    status = kernel.get_status()
    print(f"  Subsystems: {status['subsystems']}")
    print(f"  Attention: {status['attention_budget']}")

    print("\n" + "=" * 60)
    print("  Demo complete. All subsystems operational.")
    print("  Run `python -m cogos.main` for the full interactive experience.")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(run_demo())
