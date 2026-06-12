"""
cogos/core/kernel.py — Cognitive Kernel: attention allocation, scheduling, identity persistence.

Analogous to an OS kernel but for cognition:
  - Memory management (what to keep/forget)
  - Attention allocation (what gets compute)
  - Goal scheduling (what to pursue)
  - Identity persistence (who am I across time)
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime
from typing import TYPE_CHECKING, Dict, List, Optional

from cogos.core.types import CognitiveEvent, EventType, Goal, Priority

if TYPE_CHECKING:
    from cogos.core.event_bus import EventBus

logger = logging.getLogger(__name__)


class CognitiveKernel:
    """
    The core scheduler and resource allocator for the cognitive system.
    All subsystems register with the kernel and receive compute budgets.
    """

    def __init__(self, event_bus: "EventBus") -> None:
        self.event_bus = event_bus
        self.identity: Dict = {
            "name": "CogOS",
            "version": "1.0.0",
            "created_at": datetime.utcnow().isoformat(),
            "core_values": ["accuracy", "curiosity", "consistency", "growth"],
            "core_goals": ["reduce uncertainty", "expand knowledge", "maintain coherence"],
        }
        self._registered_subsystems: Dict[str, "SubsystemBase"] = {}
        self._attention_budget: Dict[str, float] = {}  # subsystem → attention weight
        self._running = False
        self._loop_count = 0
        self._start_time: Optional[datetime] = None

    def register_subsystem(self, name: str, subsystem, attention_weight: float = 1.0) -> None:
        """Register a cognitive subsystem with an initial attention weight."""
        self._registered_subsystems[name] = subsystem
        self._attention_budget[name] = attention_weight
        logger.info(f"Kernel: registered subsystem '{name}' (weight={attention_weight})")

    def set_attention(self, subsystem_name: str, weight: float) -> None:
        """Dynamically adjust attention allocation to a subsystem."""
        if subsystem_name in self._attention_budget:
            self._attention_budget[subsystem_name] = max(0.0, min(10.0, weight))

    def get_uptime_seconds(self) -> float:
        if self._start_time is None:
            return 0.0
        return (datetime.utcnow() - self._start_time).total_seconds()

    def get_status(self) -> Dict:
        return {
            "identity": self.identity,
            "uptime_seconds": self.get_uptime_seconds(),
            "loop_count": self._loop_count,
            "running": self._running,
            "subsystems": list(self._registered_subsystems.keys()),
            "attention_budget": self._attention_budget,
        }

    async def tick(self) -> None:
        """Single cognitive tick — fire all subsystem loops in priority order."""
        self._loop_count += 1
        sorted_systems = sorted(
            self._registered_subsystems.items(),
            key=lambda x: self._attention_budget.get(x[0], 1.0),
            reverse=True,
        )
        tasks = []
        for name, subsystem in sorted_systems:
            if hasattr(subsystem, "tick"):
                tasks.append(asyncio.create_task(subsystem.tick()))

        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    async def start(self, loop_interval: float = 5.0) -> None:
        """Start the continuous cognitive loop."""
        self._running = True
        self._start_time = datetime.utcnow()
        logger.info(f"Cognitive kernel started (loop_interval={loop_interval}s)")

        await self.event_bus.publish(CognitiveEvent(
            event_type=EventType.THOUGHT,
            content={"type": "kernel_start", "identity": self.identity},
            source="kernel",
            priority=Priority.HIGH,
        ))

        while self._running:
            try:
                await self.tick()
                await asyncio.sleep(loop_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Kernel tick error: {e}", exc_info=True)

    def stop(self) -> None:
        self._running = False
        logger.info("Cognitive kernel stopped.")
