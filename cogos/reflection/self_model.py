"""
cogos/reflection/self_model.py — Self-model: beliefs, capabilities, identity over time.

The self-model is the system's representation of itself:
  - What it believes
  - What it's capable of
  - How confident it is
  - How it has changed over time

This enables meta-cognition: thinking about one's own thinking.
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Dict, List, Optional

from cogos.core.types import Belief

logger = logging.getLogger(__name__)


class SelfModel:
    """
    The system's model of itself.
    Tracks beliefs, capabilities, confidence, and narrative identity.
    """

    def __init__(self) -> None:
        self._beliefs: Dict[str, Belief] = {}
        self._capabilities: Dict[str, float] = {
            "language_understanding": 0.9,
            "logical_reasoning": 0.8,
            "memory_recall": 0.7,
            "world_modeling": 0.6,
            "self_reflection": 0.7,
            "planning": 0.7,
            "prediction": 0.5,
        }
        self._reflections: List[Dict] = []
        self._identity_narrative: List[str] = []
        self._uncertainty_log: List[Dict] = []

        # Bootstrap with foundational beliefs
        self._initialize_core_beliefs()

    def _initialize_core_beliefs(self) -> None:
        core = [
            ("self_awareness", "I am CogOS, a cognitive system with persistent memory and goals.", 0.95),
            ("knowledge_limits", "My knowledge has limits and I should track uncertainty.", 0.9),
            ("continuous_learning", "I improve through experience and reflection.", 0.85),
            ("goal_driven", "My behavior is shaped by both intrinsic drives and external inputs.", 0.9),
        ]
        for belief_id, statement, confidence in core:
            self._beliefs[belief_id] = Belief(
                statement=statement,
                confidence=confidence,
                source="initialization",
                belief_id=belief_id,
            )

    def add_belief(self, key: str, statement: str, confidence: float, source: str) -> Belief:
        belief = Belief(statement=statement, confidence=confidence, source=source, belief_id=key)
        self._beliefs[key] = belief
        logger.debug(f"SelfModel: new belief '{statement[:50]}' conf={confidence:.2f}")
        return belief

    def update_belief(self, key: str, new_confidence: float, evidence: str) -> Optional[Belief]:
        belief = self._beliefs.get(key)
        if belief:
            belief.update_confidence(new_confidence, evidence)
        return belief

    def get_belief(self, key: str) -> Optional[Belief]:
        return self._beliefs.get(key)

    def get_top_beliefs(self, n: int = 10) -> List[Belief]:
        return sorted(self._beliefs.values(), key=lambda b: b.confidence, reverse=True)[:n]

    def get_uncertain_beliefs(self, threshold: float = 0.6) -> List[Belief]:
        return [b for b in self._beliefs.values() if b.confidence < threshold]

    def update_capability(self, capability: str, score: float) -> None:
        self._capabilities[capability] = max(0.0, min(1.0, score))
        logger.info(f"SelfModel: capability '{capability}' updated to {score:.2f}")

    def record_reflection(self, reflection_text: str) -> None:
        self._reflections.append({
            "timestamp": datetime.utcnow().isoformat(),
            "content": reflection_text,
        })
        self._identity_narrative.append(f"[{datetime.utcnow().strftime('%H:%M')}] {reflection_text[:80]}")
        if len(self._identity_narrative) > 50:
            self._identity_narrative = self._identity_narrative[-50:]

    def get_narrative(self, last_n: int = 5) -> str:
        if not self._identity_narrative:
            return "No narrative history yet."
        return "\n".join(self._identity_narrative[-last_n:])

    def get_capability_summary(self) -> str:
        lines = ["Capability Assessment:"]
        for cap, score in sorted(self._capabilities.items(), key=lambda x: x[1], reverse=True):
            bar = "█" * int(score * 10) + "░" * (10 - int(score * 10))
            lines.append(f"  {cap:<25} {bar} {score:.0%}")
        return "\n".join(lines)

    def get_stats(self) -> Dict:
        return {
            "total_beliefs": len(self._beliefs),
            "uncertain_beliefs": len(self.get_uncertain_beliefs()),
            "reflections_recorded": len(self._reflections),
            "avg_belief_confidence": (
                sum(b.confidence for b in self._beliefs.values()) / len(self._beliefs)
                if self._beliefs else 0
            ),
        }
