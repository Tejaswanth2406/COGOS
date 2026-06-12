"""
cogos/world_model/world_model.py — Causal world model with predictive updating.

Instead of storing raw facts, stores:
  - Objects with properties
  - Causal relationships between objects
  - Predictions about future states
  - Prediction error tracking (for learning)

This is the system's model of reality — not a memory of what happened,
but a structured understanding of how things work.
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import networkx as nx

from cogos.core.types import WorldObject

logger = logging.getLogger(__name__)


class Prediction:
    """A prediction the system made about the world."""

    def __init__(self, description: str, confidence: float, target_time: Optional[datetime] = None) -> None:
        self.description = description
        self.confidence = confidence
        self.target_time = target_time
        self.created_at = datetime.utcnow()
        self.outcome: Optional[bool] = None  # None=pending, True=correct, False=wrong
        self.prediction_id = f"pred_{datetime.utcnow().timestamp():.0f}"

    def resolve(self, correct: bool) -> float:
        """Resolve the prediction and return the error signal."""
        self.outcome = correct
        error = 0.0 if correct else (1.0 - self.confidence)
        logger.info(f"Prediction resolved: '{self.description[:50]}' → {'✓' if correct else '✗'} (error={error:.2f})")
        return error

    def __repr__(self) -> str:
        status = "pending" if self.outcome is None else ("✓" if self.outcome else "✗")
        return f"<Prediction [{status}] '{self.description[:40]}' conf={self.confidence:.2f}>"


class WorldModel:
    """
    The system's generative model of reality.
    Uses a directed graph to represent causal relationships.
    Continuously predicts the future and updates on error.
    """

    def __init__(self) -> None:
        self._objects: Dict[str, WorldObject] = {}
        self._causal_graph: nx.DiGraph = nx.DiGraph()
        self._predictions: List[Prediction] = []
        self._prediction_accuracy: List[bool] = []
        self._event_bus = None

    def set_event_bus(self, event_bus) -> None:
        self._event_bus = event_bus

    # ── Object Management ────────────────────────────────────────────────────

    def add_object(self, name: str, object_type: str, properties: Dict[str, Any] | None = None) -> WorldObject:
        obj = WorldObject(name=name, object_type=object_type, properties=properties or {})
        self._objects[name] = obj
        self._causal_graph.add_node(name, object_type=object_type)
        logger.debug(f"WorldModel: added object '{name}' ({object_type})")
        return obj

    def get_object(self, name: str) -> Optional[WorldObject]:
        return self._objects.get(name)

    def update_object(self, name: str, properties: Dict[str, Any]) -> Optional[WorldObject]:
        obj = self._objects.get(name)
        if obj:
            for k, v in properties.items():
                obj.update_property(k, v)
        return obj

    def add_causal_relation(self, cause: str, effect: str, strength: float = 1.0, label: str = "causes") -> None:
        """Add a directed causal edge: cause → effect."""
        for node in [cause, effect]:
            if node not in self._causal_graph:
                self._causal_graph.add_node(node)
        self._causal_graph.add_edge(cause, effect, weight=strength, label=label)
        logger.debug(f"WorldModel: '{cause}' --[{label}]--> '{effect}' (strength={strength})")

    def get_causes(self, effect: str) -> List[Tuple[str, Dict]]:
        """What causes this effect?"""
        return [
            (pred, self._causal_graph.edges[pred, effect])
            for pred in self._causal_graph.predecessors(effect)
        ]

    def get_effects(self, cause: str) -> List[Tuple[str, Dict]]:
        """What does this cause?"""
        return [
            (succ, self._causal_graph.edges[cause, succ])
            for succ in self._causal_graph.successors(cause)
        ]

    # ── Prediction Engine ─────────────────────────────────────────────────────

    def predict(self, description: str, confidence: float) -> Prediction:
        """Record a prediction about the world."""
        pred = Prediction(description, confidence)
        self._predictions.append(pred)
        return pred

    def resolve_prediction(self, prediction_id: str, correct: bool) -> Optional[float]:
        """Resolve a pending prediction and update model accuracy."""
        for pred in self._predictions:
            if pred.prediction_id == prediction_id and pred.outcome is None:
                error = pred.resolve(correct)
                self._prediction_accuracy.append(correct)
                return error
        return None

    def get_prediction_accuracy(self) -> float:
        """Overall prediction accuracy (0–1)."""
        if not self._prediction_accuracy:
            return 0.0
        return sum(self._prediction_accuracy) / len(self._prediction_accuracy)

    def get_pending_predictions(self) -> List[Prediction]:
        return [p for p in self._predictions if p.outcome is None]

    # ── World State ───────────────────────────────────────────────────────────

    def get_world_summary(self) -> str:
        lines = [f"World Model Summary ({len(self._objects)} objects, {self._causal_graph.number_of_edges()} causal links)"]
        if self._objects:
            lines.append("\nObjects:")
            for name, obj in list(self._objects.items())[:10]:
                props = ", ".join(f"{k}={v}" for k, v in list(obj.properties.items())[:3])
                lines.append(f"  - {name} ({obj.object_type}): {props or 'no properties'}")
        if self._prediction_accuracy:
            lines.append(f"\nPrediction accuracy: {self.get_prediction_accuracy():.1%}")
        return "\n".join(lines)

    def get_stats(self) -> Dict:
        return {
            "objects": len(self._objects),
            "causal_edges": self._causal_graph.number_of_edges(),
            "total_predictions": len(self._predictions),
            "pending_predictions": len(self.get_pending_predictions()),
            "prediction_accuracy": self.get_prediction_accuracy(),
        }

    async def tick(self) -> None:
        """Periodic world model maintenance."""
        pass  # Future: decay old beliefs, expire stale objects
