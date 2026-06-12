"""
cogos/reasoning/reasoning_engine.py — Orchestrates full cognitive cycle.

The reasoning engine drives the Observe → Remember → Reflect → Plan → Act loop.
It coordinates all subsystems and calls the LLM at the right moments.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from cogos.core.types import CognitiveEvent, EventType, Priority

logger = logging.getLogger(__name__)


class ReasoningEngine:
    """
    Orchestrates the full cognitive loop:
    1. Gather context from all subsystems
    2. Run global workspace competition
    3. Call LLM with enriched context
    4. Store result in memory
    5. Update world model
    6. Publish result
    """

    def __init__(
        self,
        llm_interface,
        memory_system,
        world_model,
        goal_manager,
        global_workspace,
        event_bus,
        self_model,
    ) -> None:
        self.llm = llm_interface
        self.memory = memory_system
        self.world = world_model
        self.goals = goal_manager
        self.workspace = global_workspace
        self.event_bus = event_bus
        self.self_model = self_model
        self._conversation_history: List[Dict] = []
        self._last_response: str = ""
        self._loop_count = 0

    def _gather_context(self) -> Dict[str, Any]:
        """Assemble cognitive context from all subsystems."""
        recent_memories = [
            m.content for m in self.memory.episodic.recall_recent(hours=2, n=10)
        ]
        top_goal = self.goals.get_top_goal()
        beliefs = self.self_model.get_top_beliefs(n=5)

        return {
            "identity": {"name": "CogOS", "core_values": ["accuracy", "curiosity", "consistency"]},
            "memory_context": self.memory.get_context_summary(),
            "top_goal": top_goal.description if top_goal else "No active goal",
            "world_summary": self.world.get_world_summary(),
            "last_workspace_winner": None,  # filled below
            "recent_memories": recent_memories,
            "last_thought": self._last_response,
            "current_topic": "general cognition",
            "beliefs": [b.statement for b in beliefs],
        }

    async def process_input(self, user_input: str) -> str:
        """
        Full cognitive cycle triggered by user input.
        Returns the system's response.
        """
        self._loop_count += 1

        # 1. Perceive
        self.memory.perceive(user_input, tags=["user_input"])

        # 2. Gather context
        context = self._gather_context()

        # 3. Run agent competition
        workspace_winner = await self.workspace.run_competition(context)
        if workspace_winner:
            context["last_workspace_winner"] = workspace_winner.content

        # 4. Reason with LLM
        response = self.llm.reason(
            user_input=user_input,
            cognitive_context=context,
            conversation_history=self._conversation_history,
        )
        self._last_response = response

        # 5. Store in memory
        importance = 0.7  # user interactions are significant
        self.memory.remember(
            f"User asked: '{user_input[:100]}' → Response: '{response[:100]}'",
            importance=importance,
            tags=["conversation", "user_input"],
        )

        # 6. Update conversation history
        self._conversation_history.append({"role": "user", "content": user_input})
        self._conversation_history.append({"role": "assistant", "content": response})
        if len(self._conversation_history) > 30:
            self._conversation_history = self._conversation_history[-30:]

        # 7. Publish event
        await self.event_bus.publish(CognitiveEvent(
            event_type=EventType.THOUGHT,
            content={"input": user_input[:80], "output": response[:80]},
            source="reasoning_engine",
            priority=Priority.HIGH,
        ))

        return response

    async def run_reflection_cycle(self) -> str:
        """Autonomous reflection — not triggered by user input."""
        recent = [m.content for m in self.memory.episodic.recall_recent(hours=1, n=8)]
        beliefs = [b.statement for b in self.self_model.get_top_beliefs(n=5)]
        goals = [g.description for g in self.goals.get_active_goals()[:3]]

        reflection = self.llm.reflect(recent, beliefs, goals)

        self.memory.remember(f"Self-reflection: {reflection}", importance=0.8, tags=["reflection", "introspection"])
        self.self_model.record_reflection(reflection)

        await self.event_bus.publish(CognitiveEvent(
            event_type=EventType.REFLECTION,
            content={"reflection": reflection[:120]},
            source="reasoning_engine",
            priority=Priority.MEDIUM,
        ))

        logger.info(f"Reflection cycle complete: '{reflection[:80]}'")
        return reflection

    async def tick(self) -> None:
        """Called each kernel tick — run background reasoning if appropriate."""
        # Every 6th tick, run an autonomous reflection
        if self._loop_count > 0 and self._loop_count % 6 == 0:
            try:
                await self.run_reflection_cycle()
            except Exception as e:
                logger.warning(f"Reflection cycle error: {e}")

    def get_stats(self) -> Dict:
        return {
            "loop_count": self._loop_count,
            "conversation_turns": len(self._conversation_history) // 2,
            "llm_stats": self.llm.get_stats(),
        }
