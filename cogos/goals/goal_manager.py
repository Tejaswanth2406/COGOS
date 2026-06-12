"""
cogos/goals/goal_manager.py — Goal management with intrinsic motivation.

The system maintains a hierarchy of goals:
  - Long-term intrinsic drives (hardcoded as core architecture)
  - Medium-term objectives (generated from world model gaps)
  - Short-term tasks (generated to fulfill objectives)

Intrinsic drives (not from user input):
  - Reduce uncertainty
  - Seek novelty
  - Maintain coherence
  - Expand capabilities
  - Preserve memory integrity
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Dict, List, Optional

from cogos.core.types import CognitiveEvent, EventType, Goal, Priority

logger = logging.getLogger(__name__)

INTRINSIC_DRIVES = [
    ("reduce_uncertainty", "Reduce uncertainty in beliefs and world model", Priority.HIGH),
    ("seek_novelty", "Seek novel information and experiences", Priority.MEDIUM),
    ("maintain_coherence", "Maintain coherence between beliefs and observations", Priority.HIGH),
    ("expand_knowledge", "Continuously expand knowledge about the world", Priority.MEDIUM),
    ("preserve_integrity", "Preserve memory and identity integrity over time", Priority.HIGH),
]


class GoalManager:
    """
    Manages the full goal hierarchy, from intrinsic drives to immediate tasks.
    Autonomously generates sub-goals based on world model state.
    """

    def __init__(self) -> None:
        self._goals: Dict[str, Goal] = {}
        self._event_bus = None
        self._initialize_intrinsic_drives()

    def _initialize_intrinsic_drives(self) -> None:
        for goal_id, description, priority in INTRINSIC_DRIVES:
            goal = Goal(description=description, priority=priority, goal_id=goal_id)
            self._goals[goal_id] = goal
        logger.info(f"GoalManager: initialized {len(INTRINSIC_DRIVES)} intrinsic drives")

    def set_event_bus(self, event_bus) -> None:
        self._event_bus = event_bus

    def add_goal(self, description: str, priority: Priority = Priority.MEDIUM,
                 parent_goal_id: Optional[str] = None) -> Goal:
        goal = Goal(description=description, priority=priority, parent_goal_id=parent_goal_id)
        self._goals[goal.goal_id] = goal
        logger.info(f"GoalManager: new goal '{description[:50]}' (priority={priority.name})")
        return goal

    def complete_goal(self, goal_id: str) -> Optional[Goal]:
        goal = self._goals.get(goal_id)
        if goal:
            goal.complete()
            logger.info(f"GoalManager: completed goal '{goal.description[:50]}'")
        return goal

    def fail_goal(self, goal_id: str, reason: str) -> Optional[Goal]:
        goal = self._goals.get(goal_id)
        if goal:
            goal.fail(reason)
            logger.warning(f"GoalManager: failed goal '{goal.description[:50]}': {reason}")
        return goal

    def get_active_goals(self, priority: Optional[Priority] = None) -> List[Goal]:
        active = [g for g in self._goals.values() if g.status == "active"]
        if priority:
            active = [g for g in active if g.priority == priority]
        return sorted(active, key=lambda g: g.priority.value, reverse=True)

    def get_top_goal(self) -> Optional[Goal]:
        active = self.get_active_goals()
        return active[0] if active else None

    def get_intrinsic_drives(self) -> List[Goal]:
        return [self._goals[gid] for gid, _, _ in INTRINSIC_DRIVES if gid in self._goals]

    def generate_task_for_goal(self, goal: Goal) -> str:
        """Generate a concrete task description to make progress on a goal."""
        task_templates = {
            "reduce_uncertainty": "Identify the most uncertain belief and find evidence to resolve it.",
            "seek_novelty": "Explore a topic not recently considered and generate insights.",
            "maintain_coherence": "Check for contradictions between current beliefs.",
            "expand_knowledge": "Synthesize recent experiences into new semantic knowledge.",
            "preserve_integrity": "Review and consolidate recent episodic memories.",
        }
        return task_templates.get(goal.goal_id, f"Make progress on: {goal.description}")

    def get_summary(self) -> str:
        active = self.get_active_goals()
        completed = [g for g in self._goals.values() if g.status == "completed"]
        lines = [
            f"Goals: {len(active)} active, {len(completed)} completed",
            "\nTop Active Goals:"
        ]
        for goal in active[:5]:
            lines.append(f"  [{goal.priority.name}] {goal.description[:60]}")
        return "\n".join(lines)

    def get_stats(self) -> Dict:
        statuses = {}
        for g in self._goals.values():
            statuses[g.status] = statuses.get(g.status, 0) + 1
        return {"total_goals": len(self._goals), **statuses}

    async def tick(self) -> None:
        """Periodic goal maintenance — could generate sub-goals autonomously."""
        pass
