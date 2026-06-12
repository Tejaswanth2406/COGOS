"""
cogos/reasoning/llm_interface.py — Anthropic Claude interface for core reasoning.

The LLM is not the whole system — it's the "language cortex."
All other subsystems provide context, goals, and memory to ground its output.
"""

from __future__ import annotations

import logging
import os
from typing import Any, Dict, List, Optional

import anthropic

logger = logging.getLogger(__name__)

DEFAULT_MODEL = "claude-sonnet-4-6"
DEFAULT_MAX_TOKENS = 1024


class LLMInterface:
    """
    Thin, context-aware wrapper around the Anthropic API.
    Injects cognitive context (memory, goals, world state, beliefs) into prompts.
    """

    def __init__(self, model: str = DEFAULT_MODEL) -> None:
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise EnvironmentError("ANTHROPIC_API_KEY not set. Copy .env.example to .env and add your key.")
        self._client = anthropic.Anthropic(api_key=api_key)
        self.model = model
        self._call_count = 0
        self._total_input_tokens = 0
        self._total_output_tokens = 0

    def build_system_prompt(self, cognitive_context: Dict[str, Any]) -> str:
        """Build a system prompt enriched with current cognitive state."""
        lines = [
            "You are CogOS — a persistent cognitive system, not a simple chatbot.",
            "You maintain a continuous world model, goals, and autobiographical memory.",
            "",
        ]

        if cognitive_context.get("identity"):
            identity = cognitive_context["identity"]
            lines.append(f"Identity: {identity.get('name', 'CogOS')} | Core values: {', '.join(identity.get('core_values', []))}")
            lines.append("")

        if cognitive_context.get("memory_context"):
            lines.append(f"Current Working Memory:\n{cognitive_context['memory_context']}")
            lines.append("")

        if cognitive_context.get("top_goal"):
            lines.append(f"Current Top Goal: {cognitive_context['top_goal']}")
            lines.append("")

        if cognitive_context.get("world_summary"):
            lines.append(f"World Model Summary:\n{cognitive_context['world_summary']}")
            lines.append("")

        if cognitive_context.get("last_workspace_winner"):
            lines.append(f"Active Internal Thought: {cognitive_context['last_workspace_winner']}")
            lines.append("")

        lines.append("Respond thoughtfully, grounded in this cognitive context. Be concise and precise.")
        return "\n".join(lines)

    def reason(
        self,
        user_input: str,
        cognitive_context: Dict[str, Any],
        conversation_history: List[Dict] | None = None,
    ) -> str:
        """
        Core reasoning call — send context + input to Claude, return response.
        """
        system_prompt = self.build_system_prompt(cognitive_context)
        messages = []

        if conversation_history:
            messages.extend(conversation_history[-10:])  # last 10 turns

        messages.append({"role": "user", "content": user_input})

        try:
            response = self._client.messages.create(
                model=self.model,
                max_tokens=DEFAULT_MAX_TOKENS,
                system=system_prompt,
                messages=messages,
            )
            self._call_count += 1
            self._total_input_tokens += response.usage.input_tokens
            self._total_output_tokens += response.usage.output_tokens

            output = response.content[0].text
            logger.debug(f"LLM: {len(user_input)} chars in → {len(output)} chars out")
            return output

        except anthropic.APIError as e:
            logger.error(f"Anthropic API error: {e}")
            raise

    def reflect(self, memories: List[str], beliefs: List[str], goals: List[str]) -> str:
        """
        Self-reflection call — system reflects on its own state.
        No user input; purely introspective.
        """
        prompt_parts = ["Reflect on your current cognitive state:\n"]

        if memories:
            prompt_parts.append(f"Recent experiences:\n" + "\n".join(f"- {m}" for m in memories[:5]))

        if beliefs:
            prompt_parts.append(f"\nCurrent beliefs:\n" + "\n".join(f"- {b}" for b in beliefs[:5]))

        if goals:
            prompt_parts.append(f"\nActive goals:\n" + "\n".join(f"- {g}" for g in goals[:5]))

        prompt_parts.append(
            "\nProvide a brief reflection (3-5 sentences) covering: "
            "what you've learned, what's uncertain, and what you should focus on next."
        )

        try:
            response = self._client.messages.create(
                model=self.model,
                max_tokens=512,
                system="You are CogOS performing internal self-reflection. Be concise, honest, and insightful.",
                messages=[{"role": "user", "content": "\n\n".join(prompt_parts)}],
            )
            self._call_count += 1
            return response.content[0].text
        except anthropic.APIError as e:
            logger.error(f"LLM reflection error: {e}")
            return "Reflection unavailable."

    def summarize_memories(self, memories: List[str]) -> str:
        """Compress a list of episodic memories into semantic knowledge."""
        if not memories:
            return ""
        prompt = (
            "Compress these experiences into 2-3 concise factual statements "
            "(semantic knowledge extraction):\n\n"
            + "\n".join(f"- {m}" for m in memories)
        )
        try:
            response = self._client.messages.create(
                model=self.model,
                max_tokens=256,
                system="Extract concise factual knowledge. Be precise. No preamble.",
                messages=[{"role": "user", "content": prompt}],
            )
            self._call_count += 1
            return response.content[0].text
        except anthropic.APIError as e:
            logger.error(f"LLM summarize error: {e}")
            return ""

    def get_stats(self) -> Dict:
        return {
            "model": self.model,
            "total_calls": self._call_count,
            "total_input_tokens": self._total_input_tokens,
            "total_output_tokens": self._total_output_tokens,
        }
