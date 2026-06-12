"""
cogos/core/types.py — Foundational data types for the Cognitive OS.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional


class Priority(Enum):
    LOW = 1
    MEDIUM = 5
    HIGH = 8
    CRITICAL = 10


class EventType(Enum):
    PERCEPTION = "perception"
    THOUGHT = "thought"
    MEMORY_STORE = "memory_store"
    MEMORY_RECALL = "memory_recall"
    GOAL_CREATED = "goal_created"
    GOAL_COMPLETED = "goal_completed"
    GOAL_FAILED = "goal_failed"
    REFLECTION = "reflection"
    ACTION = "action"
    WORLD_UPDATE = "world_update"
    PREDICTION = "prediction"
    SELF_MODEL_UPDATE = "self_model_update"
    AGENT_OUTPUT = "agent_output"


@dataclass
class CognitiveEvent:
    """An event flowing through the cognitive system."""
    event_type: EventType
    content: Any
    source: str
    timestamp: datetime = field(default_factory=datetime.utcnow)
    event_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    priority: Priority = Priority.MEDIUM
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __repr__(self) -> str:
        return f"<Event {self.event_type.value} from={self.source} id={self.event_id}>"


@dataclass
class Belief:
    """A belief the system holds about the world or itself."""
    statement: str
    confidence: float  # 0.0 to 1.0
    source: str
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    belief_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    evidence: List[str] = field(default_factory=list)

    def update_confidence(self, new_confidence: float, evidence: str) -> None:
        self.confidence = max(0.0, min(1.0, new_confidence))
        self.evidence.append(evidence)
        self.updated_at = datetime.utcnow()

    def __repr__(self) -> str:
        return f"<Belief '{self.statement[:40]}...' conf={self.confidence:.2f}>"


@dataclass
class Goal:
    """A goal the system is pursuing."""
    description: str
    priority: Priority
    created_at: datetime = field(default_factory=datetime.utcnow)
    goal_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    parent_goal_id: Optional[str] = None
    sub_goals: List[str] = field(default_factory=list)
    status: str = "active"  # active, completed, failed, paused
    progress: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)

    def complete(self) -> None:
        self.status = "completed"
        self.progress = 1.0

    def fail(self, reason: str) -> None:
        self.status = "failed"
        self.metadata["failure_reason"] = reason

    def __repr__(self) -> str:
        return f"<Goal '{self.description[:40]}' status={self.status} priority={self.priority.name}>"


@dataclass
class MemoryEntry:
    """A unit of stored memory."""
    content: str
    memory_type: str  # sensory, working, episodic, semantic
    timestamp: datetime = field(default_factory=datetime.utcnow)
    memory_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    importance: float = 0.5
    access_count: int = 0
    tags: List[str] = field(default_factory=list)
    associations: List[str] = field(default_factory=list)  # IDs of related memories

    def access(self) -> str:
        self.access_count += 1
        return self.content

    def __repr__(self) -> str:
        return f"<Memory [{self.memory_type}] '{self.content[:40]}...' imp={self.importance:.2f}>"


@dataclass
class WorldObject:
    """An entity in the world model."""
    name: str
    object_type: str
    properties: Dict[str, Any] = field(default_factory=dict)
    relations: Dict[str, List[str]] = field(default_factory=dict)  # relation_type → [object names]
    object_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    last_observed: datetime = field(default_factory=datetime.utcnow)
    confidence: float = 1.0

    def update_property(self, key: str, value: Any) -> None:
        self.properties[key] = value
        self.last_observed = datetime.utcnow()

    def add_relation(self, relation: str, target: str) -> None:
        self.relations.setdefault(relation, [])
        if target not in self.relations[relation]:
            self.relations[relation].append(target)

    def __repr__(self) -> str:
        return f"<WorldObject '{self.name}' type={self.object_type}>"


@dataclass
class AgentOutput:
    """Output from a specialist sub-agent."""
    agent_name: str
    content: str
    confidence: float
    novelty: float = 0.5
    utility: float = 0.5
    timestamp: datetime = field(default_factory=datetime.utcnow)

    @property
    def attention_score(self) -> float:
        """Bid for attention in the global workspace."""
        return (self.confidence * 0.4 + self.novelty * 0.3 + self.utility * 0.3)

    def __repr__(self) -> str:
        return f"<AgentOutput from={self.agent_name} score={self.attention_score:.2f}>"
