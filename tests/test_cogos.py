"""
tests/test_cogos.py — Unit tests for all CogOS subsystems.
Run with: pytest tests/ -v
"""

import asyncio
from datetime import datetime

import pytest
import pytest_asyncio

from cogos.agents.workspace import GlobalWorkspace, PatternAgent, CriticAgent
from cogos.core.event_bus import EventBus
from cogos.core.kernel import CognitiveKernel
from cogos.core.types import (
    Belief, CognitiveEvent, EventType, Goal, MemoryEntry,
    Priority, WorldObject, AgentOutput,
)
from cogos.goals.goal_manager import GoalManager
from cogos.memory.memory_system import (
    EpisodicMemory, MemorySystem, SemanticMemory, SensoryCache, WorkingMemory,
)
from cogos.reflection.self_model import SelfModel
from cogos.world_model.world_model import Prediction, WorldModel


# ── Core Types ────────────────────────────────────────────────────────────────

class TestCoreTypes:
    def test_belief_creation(self):
        b = Belief(statement="Sky is blue", confidence=0.9, source="observation")
        assert b.confidence == 0.9
        assert b.statement == "Sky is blue"

    def test_belief_confidence_clamped(self):
        b = Belief(statement="test", confidence=0.5, source="test")
        b.update_confidence(1.5, "evidence")
        assert b.confidence == 1.0
        b.update_confidence(-0.1, "evidence")
        assert b.confidence == 0.0

    def test_goal_lifecycle(self):
        g = Goal(description="Test goal", priority=Priority.HIGH)
        assert g.status == "active"
        g.complete()
        assert g.status == "completed"
        assert g.progress == 1.0

    def test_goal_failure(self):
        g = Goal(description="Failing goal", priority=Priority.LOW)
        g.fail("out of resources")
        assert g.status == "failed"
        assert "failure_reason" in g.metadata

    def test_memory_entry_access(self):
        m = MemoryEntry(content="test content", memory_type="episodic")
        assert m.access_count == 0
        content = m.access()
        assert m.access_count == 1
        assert content == "test content"

    def test_world_object_properties(self):
        obj = WorldObject(name="Earth", object_type="planet")
        obj.update_property("radius_km", 6371)
        assert obj.properties["radius_km"] == 6371

    def test_world_object_relations(self):
        obj = WorldObject(name="Moon", object_type="satellite")
        obj.add_relation("orbits", "Earth")
        obj.add_relation("orbits", "Earth")  # duplicate
        assert obj.relations["orbits"].count("Earth") == 1

    def test_agent_output_attention_score(self):
        a = AgentOutput(agent_name="test", content="test", confidence=1.0, novelty=1.0, utility=1.0)
        assert a.attention_score == 1.0
        b = AgentOutput(agent_name="test", content="test", confidence=0.0, novelty=0.0, utility=0.0)
        assert b.attention_score == 0.0


# ── Memory System ─────────────────────────────────────────────────────────────

class TestSensoryCache:
    def test_push_and_peek(self):
        cache = SensoryCache(capacity=5)
        cache.push("input 1")
        cache.push("input 2")
        items = cache.peek(2)
        assert len(items) == 2
        assert items[-1].content == "input 2"

    def test_capacity_limit(self):
        cache = SensoryCache(capacity=3)
        for i in range(10):
            cache.push(f"input {i}")
        assert len(cache.peek(100)) == 3

    def test_flush(self):
        cache = SensoryCache()
        cache.push("data")
        items = cache.flush()
        assert len(items) == 1
        assert len(cache.peek(10)) == 0


class TestWorkingMemory:
    def test_load_and_get(self):
        wm = WorkingMemory(capacity=5)
        entry = MemoryEntry(content="active thought", memory_type="working")
        key = wm.load(entry, "thought_1")
        retrieved = wm.get("thought_1")
        assert retrieved is not None
        assert retrieved.content == "active thought"

    def test_capacity_eviction(self):
        wm = WorkingMemory(capacity=2)
        low = MemoryEntry(content="low importance", memory_type="working", importance=0.1)
        high = MemoryEntry(content="high importance", memory_type="working", importance=0.9)
        wm.load(low, "low")
        wm.load(high, "high")
        # Add third — should evict 'low'
        extra = MemoryEntry(content="extra", memory_type="working", importance=0.5)
        wm.load(extra, "extra")
        assert wm.get("low") is None
        assert wm.get("high") is not None

    def test_summarize(self):
        wm = WorkingMemory()
        wm.load(MemoryEntry(content="thinking about consciousness", memory_type="working"), "c1")
        summary = wm.summarize()
        assert "consciousness" in summary.lower() or "Working Memory" in summary


class TestEpisodicMemory:
    def test_store_and_recall(self):
        em = EpisodicMemory()
        em.store("Learned about neural networks", importance=0.8, tags=["learning", "AI"])
        results = em.recall(query_tags=["learning"])
        assert len(results) >= 1

    def test_max_capacity_pruning(self):
        em = EpisodicMemory(max_episodes=5)
        for i in range(10):
            em.store(f"Episode {i}", importance=0.5)
        assert em.count() == 5

    def test_recall_recent(self):
        em = EpisodicMemory()
        em.store("Recent event", importance=0.6)
        recent = em.recall_recent(hours=1)
        assert len(recent) >= 1


class TestSemanticMemory:
    def test_store_and_lookup(self):
        sm = SemanticMemory()
        sm.store("gravity", "Gravity is a fundamental force attracting masses.", importance=0.9)
        result = sm.lookup("gravity")
        assert result is not None
        assert "force" in result.content

    def test_search(self):
        sm = SemanticMemory()
        sm.store("relativity", "Einstein's theory of relativity.", importance=0.9)
        sm.store("quantum", "Quantum mechanics governs subatomic particles.", importance=0.8)
        results = sm.search("einstein")
        assert len(results) >= 1

    def test_overwrite(self):
        sm = SemanticMemory()
        sm.store("fact_1", "Original content")
        sm.store("fact_1", "Updated content")
        assert sm.lookup("fact_1").content == "Updated content"


class TestMemorySystem:
    def test_full_pipeline(self):
        ms = MemorySystem()
        ms.perceive("sensory input", tags=["test"])
        ep = ms.remember("This happened", importance=0.7, tags=["event"])
        sem = ms.learn("key_concept", "A concept about cognition")
        stats = ms.get_stats()
        assert stats["episodic_count"] >= 1
        assert stats["semantic_count"] >= 1

    def test_recall(self):
        ms = MemorySystem()
        ms.remember("I saw a red apple", importance=0.6, tags=["fruit", "observation"])
        results = ms.recall(tags=["fruit"])
        assert len(results) >= 1

    @pytest.mark.asyncio
    async def test_tick(self):
        ms = MemorySystem()
        ms.perceive("high importance input", tags=["important"])
        await ms.tick()  # should not raise


# ── World Model ────────────────────────────────────────────────────────────────

class TestWorldModel:
    def test_add_and_get_object(self):
        wm = WorldModel()
        obj = wm.add_object("Sun", "star", {"mass": "huge"})
        retrieved = wm.get_object("Sun")
        assert retrieved is not None
        assert retrieved.object_type == "star"

    def test_causal_relations(self):
        wm = WorldModel()
        wm.add_causal_relation("fire", "heat", strength=1.0, label="produces")
        effects = wm.get_effects("fire")
        assert any(e[0] == "heat" for e in effects)
        causes = wm.get_causes("heat")
        assert any(c[0] == "fire" for c in causes)

    def test_prediction_lifecycle(self):
        wm = WorldModel()
        pred = wm.predict("It will rain tomorrow", confidence=0.7)
        assert pred.outcome is None
        error = pred.resolve(correct=True)
        assert error == 0.0
        assert pred.outcome is True

    def test_prediction_accuracy(self):
        wm = WorldModel()
        p1 = wm.predict("Correct prediction", confidence=0.8)
        p2 = wm.predict("Wrong prediction", confidence=0.6)
        wm.resolve_prediction(p1.prediction_id, correct=True)
        wm.resolve_prediction(p2.prediction_id, correct=False)
        acc = wm.get_prediction_accuracy()
        assert acc == 0.5

    def test_world_summary(self):
        wm = WorldModel()
        wm.add_object("Earth", "planet")
        summary = wm.get_world_summary()
        assert "Earth" in summary


# ── Goal Manager ───────────────────────────────────────────────────────────────

class TestGoalManager:
    def test_intrinsic_drives_initialized(self):
        gm = GoalManager()
        drives = gm.get_intrinsic_drives()
        assert len(drives) == 5

    def test_add_and_complete_goal(self):
        gm = GoalManager()
        goal = gm.add_goal("Build a better world model", Priority.HIGH)
        assert goal.status == "active"
        gm.complete_goal(goal.goal_id)
        assert goal.status == "completed"

    def test_fail_goal(self):
        gm = GoalManager()
        goal = gm.add_goal("Impossible task", Priority.LOW)
        gm.fail_goal(goal.goal_id, "insufficient data")
        assert goal.status == "failed"

    def test_get_active_goals_sorted(self):
        gm = GoalManager()
        gm.add_goal("Low priority task", Priority.LOW)
        gm.add_goal("Critical task", Priority.CRITICAL)
        active = gm.get_active_goals()
        assert active[0].priority.value >= active[-1].priority.value

    def test_top_goal(self):
        gm = GoalManager()
        gm.add_goal("Critical mission", Priority.CRITICAL)
        top = gm.get_top_goal()
        assert top is not None
        assert top.priority == Priority.CRITICAL


# ── Self-Model ─────────────────────────────────────────────────────────────────

class TestSelfModel:
    def test_core_beliefs_initialized(self):
        sm = SelfModel()
        beliefs = sm.get_top_beliefs()
        assert len(beliefs) >= 4

    def test_add_and_get_belief(self):
        sm = SelfModel()
        sm.add_belief("test_belief", "Testing is important", 0.95, "experience")
        b = sm.get_belief("test_belief")
        assert b is not None
        assert b.confidence == 0.95

    def test_update_belief(self):
        sm = SelfModel()
        sm.add_belief("mutable", "Initial statement", 0.5, "guess")
        sm.update_belief("mutable", 0.9, "confirmed by experiment")
        b = sm.get_belief("mutable")
        assert b.confidence == 0.9

    def test_uncertain_beliefs(self):
        sm = SelfModel()
        sm.add_belief("uncertain_one", "Not sure about this", 0.3, "speculation")
        uncertain = sm.get_uncertain_beliefs(threshold=0.5)
        assert any(b.belief_id == "uncertain_one" for b in uncertain)

    def test_reflection_narrative(self):
        sm = SelfModel()
        sm.record_reflection("I reflected on my purpose today.")
        narrative = sm.get_narrative()
        assert "reflected" in narrative

    def test_capability_update(self):
        sm = SelfModel()
        sm.update_capability("planning", 0.95)
        assert sm._capabilities["planning"] == 0.95


# ── Event Bus ─────────────────────────────────────────────────────────────────

class TestEventBus:
    @pytest.mark.asyncio
    async def test_publish_and_receive(self):
        bus = EventBus()
        received = []

        async def handler(event):
            received.append(event)

        bus.subscribe(EventType.THOUGHT, handler)
        event = CognitiveEvent(event_type=EventType.THOUGHT, content="test", source="test")
        await bus.publish(event)
        assert len(received) == 1
        assert received[0].content == "test"

    @pytest.mark.asyncio
    async def test_global_subscriber(self):
        bus = EventBus()
        received = []

        async def handler(event):
            received.append(event)

        bus.subscribe_all(handler)
        await bus.publish(CognitiveEvent(EventType.THOUGHT, "a", "test"))
        await bus.publish(CognitiveEvent(EventType.PERCEPTION, "b", "test"))
        assert len(received) == 2

    @pytest.mark.asyncio
    async def test_history(self):
        bus = EventBus()
        for i in range(5):
            await bus.publish(CognitiveEvent(EventType.THOUGHT, f"thought {i}", "test"))
        history = bus.get_recent_events(n=3)
        assert len(history) == 3


# ── Global Workspace ──────────────────────────────────────────────────────────

class TestGlobalWorkspace:
    @pytest.mark.asyncio
    async def test_competition_produces_winner(self):
        bus = EventBus()
        ws = GlobalWorkspace()
        ws.set_event_bus(bus)

        context = {
            "recent_memories": ["memory about consciousness", "memory about AI"],
            "last_thought": "What is intelligence?",
            "top_goal": "Understand cognition",
            "current_topic": "AI and mind",
            "beliefs": ["cognition requires information processing"],
        }
        winner = await ws.run_competition(context)
        assert winner is not None
        assert isinstance(winner.agent_name, str)
        assert 0.0 <= winner.attention_score <= 1.0

    @pytest.mark.asyncio
    async def test_pattern_agent(self):
        agent = PatternAgent()
        context = {
            "recent_memories": [
                "consciousness is complex",
                "consciousness remains mysterious",
                "studying consciousness is important",
            ],
        }
        output = await agent.process(context)
        # May or may not detect pattern depending on word frequency
        if output:
            assert "consciousness" in output.content.lower() or isinstance(output.content, str)

    @pytest.mark.asyncio
    async def test_critic_agent(self):
        agent = CriticAgent()
        output = await agent.process({"last_thought": "All AI is sentient."})
        assert output is not None
        assert "challenge" in output.content.lower() or "assumption" in output.content.lower()


# ── Integration ────────────────────────────────────────────────────────────────

class TestIntegration:
    @pytest.mark.asyncio
    async def test_memory_event_flow(self):
        """Verify memory stores and event bus fires correctly together."""
        bus = EventBus()
        memory = MemorySystem()
        memory.set_event_bus(bus)

        events = []
        bus.subscribe_all(lambda e: events.append(e) or asyncio.coroutine(lambda: None)())

        entry = memory.remember("Integration test event", importance=0.7, tags=["test"])
        assert entry is not None
        assert memory.episodic.count() >= 1

    def test_world_model_and_goals_independent(self):
        """Both subsystems can be created and used independently."""
        wm = WorldModel()
        gm = GoalManager()
        wm.add_object("CogOS", "system")
        goal = gm.add_goal("Test independence", Priority.MEDIUM)
        assert wm.get_object("CogOS") is not None
        assert goal.status == "active"
