"""
cogos/agents/workspace.py — Multi-agent global workspace.

Implements Global Workspace Theory:
  - Multiple specialist agents generate candidate thoughts
  - Each thought competes for the global workspace
  - Highest-scoring thought wins attention
  - Winning thought is broadcast to all systems

Specialist agents:
  - PatternAgent: finds recurring patterns
  - CriticAgent: evaluates and challenges ideas
  - PlannerAgent: generates action plans
  - NoveltyAgent: explores unexpected angles
  - ConsistencyAgent: checks for contradictions
"""

from __future__ import annotations

import asyncio
import logging
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from cogos.core.types import AgentOutput, CognitiveEvent, EventType, Priority

logger = logging.getLogger(__name__)


class SpecialistAgent(ABC):
    """Base class for all specialist agents."""

    def __init__(self, name: str, description: str) -> None:
        self.name = name
        self.description = description
        self._active = True

    @abstractmethod
    async def process(self, context: Dict[str, Any]) -> Optional[AgentOutput]:
        """Process context and return a candidate thought, or None."""
        ...

    def __repr__(self) -> str:
        return f"<Agent '{self.name}'>"


class PatternAgent(SpecialistAgent):
    """Detects patterns and recurring themes in recent memories."""

    def __init__(self) -> None:
        super().__init__("PatternAgent", "Finds recurring patterns in experience")
        self._seen: List[str] = []

    async def process(self, context: Dict[str, Any]) -> Optional[AgentOutput]:
        memories = context.get("recent_memories", [])
        if not memories:
            return None

        # Simple frequency-based pattern detection
        words: Dict[str, int] = {}
        for mem in memories:
            for word in mem.split():
                if len(word) > 4:  # skip short words
                    words[word.lower()] = words.get(word.lower(), 0) + 1

        if not words:
            return None

        top = max(words, key=words.get)
        if words[top] >= 2 and top not in self._seen:
            self._seen.append(top)
            return AgentOutput(
                agent_name=self.name,
                content=f"Recurring pattern detected: '{top}' appears {words[top]} times in recent memory.",
                confidence=0.6,
                novelty=0.7,
                utility=0.5,
            )
        return None


class CriticAgent(SpecialistAgent):
    """Challenges recent conclusions and looks for weaknesses."""

    def __init__(self) -> None:
        super().__init__("CriticAgent", "Challenges and stress-tests current beliefs")

    async def process(self, context: Dict[str, Any]) -> Optional[AgentOutput]:
        last_thought = context.get("last_thought", "")
        if not last_thought:
            return None

        critique = f"Challenge: What assumptions underlie '{last_thought[:60]}'? Are there counter-examples?"
        return AgentOutput(
            agent_name=self.name,
            content=critique,
            confidence=0.7,
            novelty=0.4,
            utility=0.8,
        )


class PlannerAgent(SpecialistAgent):
    """Generates concrete action plans for active goals."""

    def __init__(self) -> None:
        super().__init__("PlannerAgent", "Creates step-by-step action plans")

    async def process(self, context: Dict[str, Any]) -> Optional[AgentOutput]:
        top_goal = context.get("top_goal", "")
        if not top_goal:
            return None

        plan = (
            f"Plan for '{top_goal[:50]}':\n"
            f"  1. Gather relevant information\n"
            f"  2. Identify key unknowns\n"
            f"  3. Generate hypotheses\n"
            f"  4. Test hypotheses\n"
            f"  5. Update world model with findings"
        )
        return AgentOutput(
            agent_name=self.name,
            content=plan,
            confidence=0.65,
            novelty=0.3,
            utility=0.9,
        )


class NoveltyAgent(SpecialistAgent):
    """Explores unexpected angles and generates creative associations."""

    def __init__(self) -> None:
        super().__init__("NoveltyAgent", "Explores unexpected connections and ideas")
        self._exploration_prompts = [
            "What if the opposite were true?",
            "How does this connect to something completely unrelated?",
            "What would change if a key assumption were removed?",
            "What analogy from a different domain applies here?",
            "What is the most surprising possible explanation?",
        ]
        self._prompt_index = 0

    async def process(self, context: Dict[str, Any]) -> Optional[AgentOutput]:
        prompt = self._exploration_prompts[self._prompt_index % len(self._exploration_prompts)]
        self._prompt_index += 1
        topic = context.get("current_topic", "the current situation")
        return AgentOutput(
            agent_name=self.name,
            content=f"Exploratory question about {topic}: {prompt}",
            confidence=0.4,
            novelty=0.95,
            utility=0.5,
        )


class ConsistencyAgent(SpecialistAgent):
    """Monitors for contradictions between beliefs and observations."""

    def __init__(self) -> None:
        super().__init__("ConsistencyAgent", "Monitors internal consistency")

    async def process(self, context: Dict[str, Any]) -> Optional[AgentOutput]:
        beliefs = context.get("beliefs", [])
        memories = context.get("recent_memories", [])

        if len(beliefs) < 2:
            return None

        # Trivial heuristic: flag if belief count > 20 (coherence pressure)
        if len(beliefs) > 20:
            return AgentOutput(
                agent_name=self.name,
                content=f"Coherence alert: {len(beliefs)} active beliefs. Consider consolidating or verifying consistency.",
                confidence=0.8,
                novelty=0.2,
                utility=0.85,
            )
        return None


class GlobalWorkspace:
    """
    The attention-selecting broadcaster.
    Collects outputs from all agents, selects the winner, broadcasts it.
    """

    def __init__(self) -> None:
        self._agents: List[SpecialistAgent] = []
        self._event_bus = None
        self._last_winner: Optional[AgentOutput] = None
        self._competition_history: List[List[AgentOutput]] = []

        # Register default specialist agents
        self.register(PatternAgent())
        self.register(CriticAgent())
        self.register(PlannerAgent())
        self.register(NoveltyAgent())
        self.register(ConsistencyAgent())

    def set_event_bus(self, event_bus) -> None:
        self._event_bus = event_bus

    def register(self, agent: SpecialistAgent) -> None:
        self._agents.append(agent)
        logger.debug(f"Workspace: registered agent '{agent.name}'")

    async def run_competition(self, context: Dict[str, Any]) -> Optional[AgentOutput]:
        """
        Run all agents, collect outputs, select winner by attention score.
        Winner is broadcast to the event bus.
        """
        tasks = [agent.process(context) for agent in self._agents if agent._active]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        candidates: List[AgentOutput] = []
        for r in results:
            if isinstance(r, AgentOutput):
                candidates.append(r)
            elif isinstance(r, Exception):
                logger.debug(f"Agent error: {r}")

        if not candidates:
            return None

        winner = max(candidates, key=lambda a: a.attention_score)
        self._last_winner = winner
        self._competition_history.append(candidates)

        logger.info(f"Workspace winner: [{winner.agent_name}] score={winner.attention_score:.2f}")

        if self._event_bus:
            await self._event_bus.publish(CognitiveEvent(
                event_type=EventType.AGENT_OUTPUT,
                content={"winner": winner.content, "agent": winner.agent_name, "all_candidates": len(candidates)},
                source="global_workspace",
                priority=Priority.MEDIUM,
            ))

        return winner

    def get_stats(self) -> Dict:
        return {
            "agents": len(self._agents),
            "competitions_run": len(self._competition_history),
            "last_winner": self._last_winner.agent_name if self._last_winner else None,
        }

    async def tick(self) -> None:
        pass  # run_competition is called by the reasoning engine
