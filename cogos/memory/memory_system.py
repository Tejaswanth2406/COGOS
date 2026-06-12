"""
cogos/memory/memory_system.py — Multi-layer memory architecture.

Layers (shortest → longest retention):
  1. Sensory Cache     — raw recent inputs, very short-lived
  2. Working Memory    — active context for current reasoning
  3. Episodic Memory   — autobiographical event history
  4. Semantic Memory   — distilled facts and knowledge

Memories flow upward through compression:
  Sensory → Working → Episode → Semantic (via LLM summarization)
"""

from __future__ import annotations

import logging
from collections import deque
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple

from cogos.core.types import CognitiveEvent, EventType, MemoryEntry, Priority

logger = logging.getLogger(__name__)


class SensoryCache:
    """Ultra-short-term buffer — keeps only the last N raw inputs."""

    def __init__(self, capacity: int = 20) -> None:
        self._buffer: deque[MemoryEntry] = deque(maxlen=capacity)

    def push(self, content: str, tags: List[str] | None = None) -> MemoryEntry:
        entry = MemoryEntry(
            content=content,
            memory_type="sensory",
            importance=0.3,
            tags=tags or [],
        )
        self._buffer.append(entry)
        return entry

    def flush(self) -> List[MemoryEntry]:
        items = list(self._buffer)
        self._buffer.clear()
        return items

    def peek(self, n: int = 5) -> List[MemoryEntry]:
        return list(self._buffer)[-n:]


class WorkingMemory:
    """
    Active reasoning context — what the system is currently 'thinking about'.
    Limited capacity forces selective attention.
    """

    def __init__(self, capacity: int = 10) -> None:
        self._slots: Dict[str, MemoryEntry] = {}
        self._capacity = capacity

    def load(self, entry: MemoryEntry, slot_name: Optional[str] = None) -> str:
        """Load a memory into working memory. Evicts lowest-importance if full."""
        key = slot_name or entry.memory_id

        if len(self._slots) >= self._capacity and key not in self._slots:
            # Evict least important
            evict_key = min(self._slots, key=lambda k: self._slots[k].importance)
            del self._slots[evict_key]
            logger.debug(f"Working memory: evicted '{evict_key}'")

        self._slots[key] = entry
        return key

    def get(self, key: str) -> Optional[MemoryEntry]:
        entry = self._slots.get(key)
        if entry:
            entry.access()
        return entry

    def get_all(self) -> List[MemoryEntry]:
        return list(self._slots.values())

    def clear_slot(self, key: str) -> None:
        self._slots.pop(key, None)

    def summarize(self) -> str:
        if not self._slots:
            return "Working memory is empty."
        lines = [f"- [{e.memory_type}] {e.content[:80]}" for e in self._slots.values()]
        return "Working Memory:\n" + "\n".join(lines)


class EpisodicMemory:
    """
    Long-term autobiographical memory.
    Stores experiences as structured episodes with timestamps.
    """

    def __init__(self, max_episodes: int = 1000) -> None:
        self._episodes: List[MemoryEntry] = []
        self._max_episodes = max_episodes

    def store(self, content: str, importance: float = 0.5, tags: List[str] | None = None) -> MemoryEntry:
        entry = MemoryEntry(
            content=content,
            memory_type="episodic",
            importance=importance,
            tags=tags or [],
        )
        self._episodes.append(entry)

        # Prune low-importance old memories if over capacity
        if len(self._episodes) > self._max_episodes:
            self._episodes.sort(key=lambda e: e.importance, reverse=True)
            self._episodes = self._episodes[: self._max_episodes]

        return entry

    def recall(self, query_tags: List[str] | None = None, n: int = 10) -> List[MemoryEntry]:
        """Retrieve relevant episodes, optionally filtered by tags."""
        candidates = self._episodes
        if query_tags:
            candidates = [
                e for e in self._episodes
                if any(t in e.tags for t in query_tags)
            ]
        # Sort by recency + importance
        candidates = sorted(
            candidates,
            key=lambda e: (e.importance * 0.4 + (1 / max(1, (datetime.utcnow() - e.timestamp).seconds + 1)) * 0.6),
            reverse=True,
        )
        for e in candidates[:n]:
            e.access()
        return candidates[:n]

    def recall_recent(self, hours: float = 1.0, n: int = 20) -> List[MemoryEntry]:
        cutoff = datetime.utcnow() - timedelta(hours=hours)
        recent = [e for e in self._episodes if e.timestamp > cutoff]
        return recent[-n:]

    def count(self) -> int:
        return len(self._episodes)


class SemanticMemory:
    """
    Distilled knowledge base — compressed, generalized facts.
    Items here represent learned beliefs rather than raw experiences.
    """

    def __init__(self) -> None:
        self._knowledge: Dict[str, MemoryEntry] = {}  # key → entry

    def store(self, key: str, content: str, importance: float = 0.7, tags: List[str] | None = None) -> MemoryEntry:
        entry = MemoryEntry(
            content=content,
            memory_type="semantic",
            importance=importance,
            tags=tags or [],
        )
        self._knowledge[key] = entry
        return entry

    def lookup(self, key: str) -> Optional[MemoryEntry]:
        entry = self._knowledge.get(key)
        if entry:
            entry.access()
        return entry

    def search(self, keyword: str) -> List[Tuple[str, MemoryEntry]]:
        keyword_lower = keyword.lower()
        return [
            (k, e) for k, e in self._knowledge.items()
            if keyword_lower in k.lower() or keyword_lower in e.content.lower()
        ]

    def all_keys(self) -> List[str]:
        return list(self._knowledge.keys())

    def count(self) -> int:
        return len(self._knowledge)


class MemorySystem:
    """
    Unified interface to all memory layers.
    Handles compression pipeline: sensory → working → episodic → semantic.
    """

    def __init__(self, max_episodes: int = 1000) -> None:
        self.sensory = SensoryCache()
        self.working = WorkingMemory()
        self.episodic = EpisodicMemory(max_episodes)
        self.semantic = SemanticMemory()
        self._event_bus = None

    def set_event_bus(self, event_bus) -> None:
        self._event_bus = event_bus

    def perceive(self, content: str, tags: List[str] | None = None) -> MemoryEntry:
        """Push raw input into sensory cache."""
        return self.sensory.push(content, tags)

    def remember(self, content: str, importance: float = 0.5, tags: List[str] | None = None) -> MemoryEntry:
        """Store an experience in episodic memory."""
        entry = self.episodic.store(content, importance, tags)
        self.working.load(entry)
        return entry

    def learn(self, key: str, content: str, importance: float = 0.7) -> MemoryEntry:
        """Store a distilled fact in semantic memory."""
        return self.semantic.store(key, content, importance)

    def recall(self, tags: List[str] | None = None, n: int = 5) -> List[MemoryEntry]:
        """Recall relevant memories across episodic store."""
        return self.episodic.recall(tags, n)

    def get_context_summary(self) -> str:
        """Generate a text summary of current working memory context."""
        return self.working.summarize()

    def get_stats(self) -> Dict:
        return {
            "sensory_buffer": len(self.sensory.peek(100)),
            "working_memory_slots": len(self.working.get_all()),
            "episodic_count": self.episodic.count(),
            "semantic_count": self.semantic.count(),
        }

    async def tick(self) -> None:
        """Called each cognitive loop — flush sensory into episodic if significant."""
        recent = self.sensory.peek(5)
        for entry in recent:
            if entry.importance > 0.5 and entry.access_count == 0:
                self.episodic.store(entry.content, entry.importance, entry.tags)
