"""
cogos/core/event_bus.py — Async event bus connecting all cognitive subsystems.
"""

from __future__ import annotations

import asyncio
import logging
from collections import defaultdict
from typing import Callable, Coroutine, Dict, List

from cogos.core.types import CognitiveEvent, EventType

logger = logging.getLogger(__name__)


class EventBus:
    """
    Central pub/sub event bus.
    Every cognitive subsystem communicates through this bus,
    mimicking the Global Workspace's broadcast architecture.
    """

    def __init__(self) -> None:
        self._subscribers: Dict[EventType, List[Callable]] = defaultdict(list)
        self._global_subscribers: List[Callable] = []
        self._history: List[CognitiveEvent] = []
        self._max_history = 500
        self._lock = asyncio.Lock()

    def subscribe(self, event_type: EventType, handler: Callable[[CognitiveEvent], Coroutine]) -> None:
        """Subscribe to a specific event type."""
        self._subscribers[event_type].append(handler)
        logger.debug(f"Subscribed {handler.__qualname__} to {event_type.value}")

    def subscribe_all(self, handler: Callable[[CognitiveEvent], Coroutine]) -> None:
        """Subscribe to all events (global workspace observer)."""
        self._global_subscribers.append(handler)

    async def publish(self, event: CognitiveEvent) -> None:
        """Publish an event to all relevant subscribers."""
        async with self._lock:
            self._history.append(event)
            if len(self._history) > self._max_history:
                self._history = self._history[-self._max_history:]

        handlers = self._subscribers.get(event.event_type, []) + self._global_subscribers
        if not handlers:
            return

        tasks = []
        for handler in handlers:
            try:
                tasks.append(asyncio.create_task(handler(event)))
            except Exception as e:
                logger.error(f"Error scheduling handler {handler.__qualname__}: {e}")

        if tasks:
            results = await asyncio.gather(*tasks, return_exceptions=True)
            for r in results:
                if isinstance(r, Exception):
                    logger.error(f"Handler raised exception: {r}")

    def get_recent_events(self, n: int = 20, event_type: EventType | None = None) -> List[CognitiveEvent]:
        """Retrieve recent events, optionally filtered by type."""
        events = self._history if event_type is None else [
            e for e in self._history if e.event_type == event_type
        ]
        return events[-n:]

    def clear_history(self) -> None:
        self._history.clear()
