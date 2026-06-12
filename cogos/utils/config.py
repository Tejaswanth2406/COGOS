"""
cogos/utils/config.py — Configuration loading from environment.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Optional

from dotenv import load_dotenv

load_dotenv()


@dataclass
class CogOSConfig:
    anthropic_api_key: str
    log_level: str
    max_memory_episodes: int
    loop_interval_seconds: float
    max_agents: int

    @classmethod
    def from_env(cls) -> "CogOSConfig":
        api_key = os.getenv("ANTHROPIC_API_KEY", "")
        if not api_key:
            raise EnvironmentError(
                "ANTHROPIC_API_KEY not found.\n"
                "1. Copy .env.example to .env\n"
                "2. Add your Anthropic API key\n"
                "3. Re-run the application"
            )
        return cls(
            anthropic_api_key=api_key,
            log_level=os.getenv("COGOS_LOG_LEVEL", "INFO"),
            max_memory_episodes=int(os.getenv("COGOS_MAX_MEMORY_EPISODES", "1000")),
            loop_interval_seconds=float(os.getenv("COGOS_LOOP_INTERVAL_SECONDS", "5")),
            max_agents=int(os.getenv("COGOS_MAX_AGENTS", "10")),
        )
