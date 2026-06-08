"""Service helpers for Ollama metadata lookups."""

from __future__ import annotations

from typing import Any

import requests


OLLAMA_TAGS_ENDPOINT = "http://localhost:11434/api/tags"


def get_ollama_models() -> tuple[list[str], bool]:
    try:
        response = requests.get(OLLAMA_TAGS_ENDPOINT, timeout=3)
        response.raise_for_status()
        payload: dict[str, Any] = response.json()
        models = [item.get("name", "") for item in payload.get("models", []) if item.get("name")]
        return models, True
    except requests.RequestException:
        return [], False
