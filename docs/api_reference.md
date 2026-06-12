# CogOS API Reference

## build_cogos(config) → ReasoningEngine

Assembles and wires all cognitive subsystems. Returns the main interface.

```python
from cogos.main import build_cogos
from cogos.utils.config import CogOSConfig

config = CogOSConfig.from_env()
engine = build_cogos(config)
```

---

## ReasoningEngine

### `await engine.process_input(user_input: str) → str`
Run the full cognitive cycle for a user input. Returns the system's response.

### `await engine.run_reflection_cycle() → str`
Trigger autonomous self-reflection. Returns the reflection text.

### `engine.get_stats() → dict`
Return statistics: loop count, conversation turns, LLM usage.

---

## MemorySystem

### `memory.perceive(content, tags) → MemoryEntry`
Push raw input into sensory cache.

### `memory.remember(content, importance, tags) → MemoryEntry`
Store an experience in episodic memory and working memory.

### `memory.learn(key, content, importance) → MemoryEntry`
Store a distilled fact in semantic memory.

### `memory.recall(tags, n) → List[MemoryEntry]`
Retrieve relevant episodic memories by tag.

### `memory.get_context_summary() → str`
Text summary of current working memory.

---

## WorldModel

### `world_model.add_object(name, type, properties) → WorldObject`
Add an entity to the world model.

### `world_model.add_causal_relation(cause, effect, strength, label)`
Add a directed causal edge between two entities.

### `world_model.predict(description, confidence) → Prediction`
Record a prediction about the world.

### `world_model.resolve_prediction(prediction_id, correct) → float`
Resolve a prediction and return the error signal.

---

## GoalManager

### `goals.add_goal(description, priority, parent_goal_id) → Goal`
Create a new goal.

### `goals.complete_goal(goal_id) → Goal`
Mark a goal as completed.

### `goals.get_active_goals(priority) → List[Goal]`
Return active goals, optionally filtered by priority.

### `goals.get_top_goal() → Goal | None`
Return the highest-priority active goal.

---

## SelfModel

### `self_model.add_belief(key, statement, confidence, source) → Belief`
Add a new belief.

### `self_model.update_belief(key, new_confidence, evidence) → Belief`
Update confidence in an existing belief.

### `self_model.get_uncertain_beliefs(threshold) → List[Belief]`
Return beliefs below a confidence threshold.

### `self_model.record_reflection(text)`
Add a reflection to the identity narrative.

---

## GlobalWorkspace

### `await workspace.run_competition(context) → AgentOutput | None`
Run all agents, select winner by attention score, broadcast result.

### `workspace.register(agent: SpecialistAgent)`
Add a new specialist agent to the competition.

---

## EventBus

### `bus.subscribe(event_type, async_handler)`
Subscribe to a specific event type.

### `bus.subscribe_all(async_handler)`
Subscribe to all events.

### `await bus.publish(event: CognitiveEvent)`
Publish an event to all subscribers.

### `bus.get_recent_events(n, event_type) → List[CognitiveEvent]`
Retrieve recent events from history.
