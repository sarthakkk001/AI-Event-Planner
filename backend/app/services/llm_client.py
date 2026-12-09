import json
import logging
import re
import time
from typing import Any

import requests
from flask import current_app

logger = logging.getLogger(__name__)


class LLMUnavailableError(Exception):
    """Raised when no LLM key is configured or the upstream provider cannot be reached."""


def _extract_json_block(text: str) -> dict[str, Any]:
    """Extract and parse a JSON object from an LLM response string."""
    cleaned = text.strip()
    # Strip markdown code fences if present
    fence_match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", cleaned, re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1)
    else:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end != -1 and end > start:
            cleaned = cleaned[start : end + 1]
    return json.loads(cleaned)


class ConfigurableLLMClient:
    """Configurable server-side LLM client supporting OpenAI, Gemini, Anthropic, and compatible APIs."""

    def __init__(
        self,
        provider: str | None = None,
        api_key: str | None = None,
        model: str | None = None,
        base_url: str | None = None,
        timeout_seconds: int | None = None,
    ):
        cfg = current_app.config if current_app else {}
        self.provider = (provider or cfg.get("AI_PROVIDER") or "openai").lower()
        self.api_key = (api_key if api_key is not None else cfg.get("AI_API_KEY") or "").strip()
        self.model = (model or cfg.get("AI_MODEL") or "gpt-4o-mini").strip()
        self.base_url = (base_url if base_url is not None else cfg.get("AI_BASE_URL") or "").strip()
        self.timeout_seconds = int(timeout_seconds or cfg.get("AI_TIMEOUT_SECONDS") or 45)

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key)

    def complete_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
        max_retries: int = 2,
    ) -> dict[str, Any]:
        """Call configured LLM provider and return parsed JSON. Raises LLMUnavailableError if unavailable."""
        if not self.is_configured:
            raise LLMUnavailableError("AI_API_KEY is not configured; using deterministic fallback.")

        last_err: Exception | None = None
        for attempt in range(max_retries + 1):
            try:
                raw_text = self._dispatch(system_prompt, user_prompt, temperature)
                parsed = _extract_json_block(raw_text)
                if not isinstance(parsed, dict):
                    raise ValueError("LLM response JSON root must be an object.")
                return parsed
            except (requests.RequestException, ValueError, json.JSONDecodeError, KeyError) as exc:
                last_err = exc
                logger.warning(
                    "LLM call attempt %s/%s failed (%s): %s",
                    attempt + 1,
                    max_retries + 1,
                    self.provider,
                    exc,
                )
                if attempt < max_retries:
                    time.sleep(0.8 * (attempt + 1))

        raise LLMUnavailableError(f"LLM provider failed after retries: {last_err}")

    def _dispatch(self, system_prompt: str, user_prompt: str, temperature: float) -> str:
        if self.provider in ("openai", "openai_compatible"):
            return self._call_openai_compatible(system_prompt, user_prompt, temperature)
        if self.provider == "anthropic":
            return self._call_anthropic(system_prompt, user_prompt, temperature)
        if self.provider == "gemini":
            return self._call_gemini(system_prompt, user_prompt, temperature)
        raise LLMUnavailableError(f"Unsupported AI_PROVIDER: {self.provider}")

    def _call_openai_compatible(self, system_prompt: str, user_prompt: str, temperature: float) -> str:
        base = self.base_url.rstrip("/") if self.base_url else "https://api.openai.com/v1"
        url = f"{base}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model,
            "temperature": temperature,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        resp = requests.post(url, headers=headers, json=payload, timeout=self.timeout_seconds)
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"]

    def _call_anthropic(self, system_prompt: str, user_prompt: str, temperature: float) -> str:
        base = self.base_url.rstrip("/") if self.base_url else "https://api.anthropic.com/v1"
        url = f"{base}/messages"
        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model or "claude-3-5-sonnet-latest",
            "max_tokens": 4096,
            "temperature": temperature,
            "system": system_prompt,
            "messages": [{"role": "user", "content": user_prompt}],
        }
        resp = requests.post(url, headers=headers, json=payload, timeout=self.timeout_seconds)
        resp.raise_for_status()
        data = resp.json()
        return data["content"][0]["text"]

    def _call_gemini(self, system_prompt: str, user_prompt: str, temperature: float) -> str:
        model_name = self.model or "gemini-2.0-flash"
        base = self.base_url.rstrip("/") if self.base_url else "https://generativelanguage.googleapis.com/v1beta"
        url = f"{base}/models/{model_name}:generateContent?key={self.api_key}"
        payload = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "temperature": temperature,
                "responseMimeType": "application/json",
            },
        }
        resp = requests.post(url, json=payload, timeout=self.timeout_seconds)
        resp.raise_for_status()
        data = resp.json()
        return data["candidates"][0]["content"]["parts"][0]["text"]
