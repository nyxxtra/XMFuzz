"""Application configuration models and helpers for XMFuzz+."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
LOGS_DIR = BASE_DIR / "logs"
CRASHES_DIR = BASE_DIR / "crashes"


def ensure_runtime_directories() -> None:
    """Ensure runtime output directories exist."""
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    CRASHES_DIR.mkdir(parents=True, exist_ok=True)


def timestamp_label() -> str:
    """Return a filesystem-safe timestamp for run artifacts."""
    return datetime.now().strftime("%Y%m%d_%H%M%S")


@dataclass(slots=True)
class TargetConfig:
    """Connection details for the fuzzing target."""

    host: str
    port: int
    transport: str
    interface_name: str
    interface_ip: str | None = None
    recv_timeout: float = 3.0


@dataclass(slots=True)
class ProtocolConfig:
    """Selected protocol metadata."""

    name: str
    description: str
    port: int | None = None
    transport: str | None = None


@dataclass(slots=True)
class LLMConfig:
    """Local Ollama configuration."""

    model: str = "mistral"
    endpoint: str = "http://localhost:11434/api/chat"
    temperature: float = 0.7
    max_payloads: int = 5


@dataclass(slots=True)
class RunConfig:
    """Top-level application settings for a fuzzing run."""

    target: TargetConfig
    protocol: ProtocolConfig
    llm: LLMConfig
    iterations: int
    run_id: str = field(default_factory=timestamp_label)
    save_prompts: bool = True
