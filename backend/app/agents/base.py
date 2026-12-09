import time
from typing import Any

from app.services.llm_client import ConfigurableLLMClient, LLMUnavailableError


class BaseAgent:
    """Base contract for all specialized agents in The Agent Trio."""

    agent_name: str = "base"
    system_prompt: str = ""

    def __init__(self, llm_client: ConfigurableLLMClient | None = None):
        self.llm = llm_client or ConfigurableLLMClient()

    def _run_with_fallback(
        self,
        user_prompt: str,
        fallback_fn,
        temperature: float = 0.2,
    ) -> tuple[dict[str, Any], str, int]:
        """Execute LLM JSON completion with deterministic fallback and timing."""
        started = time.perf_counter()
        mode = "llm"
        try:
            result = self.llm.complete_json(
                system_prompt=self.system_prompt,
                user_prompt=user_prompt,
                temperature=temperature,
            )
        except LLMUnavailableError:
            mode = "deterministic_fallback"
            result = fallback_fn()
        duration_ms = int((time.perf_counter() - started) * 1000)
        return result, mode, duration_ms
