"""Structured logging utilities for XMFuzz+."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from config import LOGS_DIR, ensure_runtime_directories


def setup_logger(run_id: str) -> tuple[logging.Logger, Path]:
    """Create a logger that writes both to the console and a run log file."""
    ensure_runtime_directories()
    log_path = LOGS_DIR / f"fuzz_run_{run_id}.log"
    logger = logging.getLogger(f"xmfuzz.{run_id}")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    logger.propagate = False

    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")

    file_handler = logging.FileHandler(log_path, encoding="utf-8")
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    return logger, log_path


def log_event(logger: logging.Logger, event: str, **fields: Any) -> None:
    """Emit a structured JSON event."""
    payload = {"event": event, **fields}
    logger.info(json.dumps(payload, ensure_ascii=True, default=str))


def write_json_artifact(run_id: str, artifact_name: str, payload: dict[str, Any]) -> Path:
    """Write a JSON artifact under the logs directory for later analysis."""
    ensure_runtime_directories()
    artifact_path = LOGS_DIR / f"{artifact_name}_{run_id}.json"
    artifact_path.write_text(json.dumps(payload, indent=2, ensure_ascii=True, default=str), encoding="utf-8")
    return artifact_path
