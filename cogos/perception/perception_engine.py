"""
cogos/perception/perception_engine.py — Normalizes and enriches incoming inputs.

Takes raw inputs (text, structured data) and transforms them into
cognitive events the rest of the system can process.
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

from cogos.core.types import CognitiveEvent, EventType, Priority

logger = logging.getLogger(__name__)


class PerceptionEngine:
    """
    Normalizes raw inputs into CognitiveEvents.
    Applies basic tagging, importance estimation, and routing.
    """

    def __init__(self, event_bus) -> None:
        self.event_bus = event_bus
        self._input_count = 0

    def _estimate_importance(self, text: str) -> float:
        """Heuristic importance scoring."""
        text_lower = text.lower()
        high_signal = ["important", "urgent", "critical", "error", "fail", "discover", "learn"]
        low_signal = ["hello", "hi", "ok", "yes", "no", "thanks"]

        if any(w in text_lower for w in high_signal):
            return 0.8
        if any(w in text_lower for w in low_signal) and len(text) < 20:
            return 0.2
        # Length heuristic
        return min(0.9, 0.3 + len(text) / 500)

    def _extract_tags(self, text: str) -> List[str]:
        """Simple keyword-based tag extraction."""
        tags = []
        text_lower = text.lower()
        tag_map = {
            "question": ["?", "what", "why", "how", "when", "who", "where"],
            "command": ["do ", "make", "create", "build", "run", "execute"],
            "information": ["is ", "are ", "was ", "fact", "because"],
            "reflection": ["think", "believe", "feel", "wonder", "reflect"],
        }
        for tag, keywords in tag_map.items():
            if any(kw in text_lower for kw in keywords):
                tags.append(tag)
        return tags

    async def process(self, raw_input: str, source: str = "user") -> CognitiveEvent:
        """Transform raw text input into a CognitiveEvent."""
        self._input_count += 1
        importance = self._estimate_importance(raw_input)
        tags = self._extract_tags(raw_input)

        event = CognitiveEvent(
            event_type=EventType.PERCEPTION,
            content={
                "text": raw_input,
                "source": source,
                "importance": importance,
                "tags": tags,
            },
            source=f"perception:{source}",
            priority=Priority.HIGH if importance > 0.7 else Priority.MEDIUM,
            metadata={"input_index": self._input_count, "char_count": len(raw_input)},
        )

        await self.event_bus.publish(event)
        return event

    def get_stats(self) -> Dict:
        return {"total_inputs_processed": self._input_count}
