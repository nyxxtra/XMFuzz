"""Minimal Ollama chat client used for local payload generation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import requests


@dataclass(slots=True)
class OllamaResult:
    """Structured response from the Ollama API."""

    prompt: str
    raw_output: str


class OllamaClient:
    """Small REST client for the local Ollama chat endpoint."""

    def __init__(
        self,
        endpoint: str = "http://localhost:11434/api/chat",
        model: str = "mistral",
        temperature: float = 0.7,
        timeout: int = 60,
    ) -> None:
        self.endpoint = endpoint
        self.model = model
        self.temperature = temperature
        self.timeout = timeout

    def chat(self, prompt: str, system_prompt: str | None = None) -> OllamaResult:
        """Send a prompt to Ollama and return the generated text."""
        messages: list[dict[str, str]] = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        response = requests.post(
            self.endpoint,
            json={
                "model": self.model,
                "messages": messages,
                "stream": False,
                "options": {"temperature": self.temperature},
            },
            timeout=self.timeout,
        )
        response.raise_for_status()
        payload: dict[str, Any] = response.json()

        message = payload.get("message", {})
        content = message.get("content", "")
        if not isinstance(content, str):
            raise ValueError("Unexpected Ollama response: missing text content.")
        return OllamaResult(prompt=prompt, raw_output=content)
