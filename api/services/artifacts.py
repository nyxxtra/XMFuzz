"""Utilities for reading run artifacts and log files."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from config import BASE_DIR, LOGS_DIR


def read_json_file(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def find_latest_artifact(prefix: str, run_id: str, suffix: str = ".json") -> Path | None:
    candidates = sorted(LOGS_DIR.glob(f"{prefix}_{run_id}*{suffix}"), key=lambda item: item.stat().st_mtime)
    return candidates[-1] if candidates else None


def list_run_summary_files() -> list[Path]:
    return sorted(LOGS_DIR.glob("run_summary_*.json"), key=lambda item: item.stat().st_mtime, reverse=True)


def parse_log_file(path: Path) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    if not path.exists():
        return entries

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        if "|" not in raw_line:
            continue
        try:
            timestamp, level, message = [part.strip() for part in raw_line.split("|", maxsplit=2)]
            payload = json.loads(message)
            entries.append(
                {
                    "timestamp": timestamp,
                    "level": level,
                    "event": payload.get("event"),
                    "message": message,
                    "payload_source": payload.get("payload_source"),
                    "payload_label": payload.get("payload_label"),
                }
            )
        except json.JSONDecodeError:
            entries.append(
                {
                    "timestamp": timestamp,
                    "level": level,
                    "event": None,
                    "message": message,
                    "payload_source": None,
                    "payload_label": None,
                }
            )
        except ValueError:
            continue
    return entries


def relativize(path: Path) -> str:
    try:
        return str(path.relative_to(BASE_DIR))
    except ValueError:
        return str(path)
