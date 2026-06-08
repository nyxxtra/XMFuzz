"""Boofuzz-backed execution loop with anomaly tracking."""

from __future__ import annotations

import socket
import time
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from boofuzz import Bytes, Request, Session, Static

from config import CRASHES_DIR, RunConfig, ensure_runtime_directories
from fuzzing.payload_generator import PayloadRecord
from utils.logger import log_event


@dataclass(slots=True)
class PayloadExecution:
    """Execution result for a single payload."""

    payload_label: str
    payload_source: str
    seed_source: str | None
    payload_size: int
    payload_preview: str
    response_preview: str | None
    outcome: str
    anomaly: str | None
    latency_ms: float
    crash_path: Path | None = None


@dataclass(slots=True)
class FuzzResult:
    """Summary information from a fuzzing run."""

    total_sent: int
    anomalies: int
    crashes: list[Path]
    outcome_counts: dict[str, int]
    executions: list[PayloadExecution]
    stopped_early: bool = False


class BoofuzzRunner:
    """Run payloads against a target while keeping Boofuzz in the loop."""

    def __init__(
        self,
        config: RunConfig,
        logger: Any,
        event_callback: Callable[[dict[str, Any]], None] | None = None,
        stop_requested: Callable[[], bool] | None = None,
    ) -> None:
        self.config = config
        self.logger = logger
        self.event_callback = event_callback
        self.stop_requested = stop_requested
        ensure_runtime_directories()

    def run(
        self,
        *,
        payloads: list[PayloadRecord],
        llm_prompt: str,
        llm_output: str,
    ) -> FuzzResult:
        """Execute fuzz payloads and collect anomalies."""
        _ = self._build_session(payloads)

        crashes: list[Path] = []
        anomalies = 0
        outcome_counts: Counter[str] = Counter()
        executions: list[PayloadExecution] = []
        total_payloads = min(self.config.iterations, len(payloads))
        stopped_early = False

        for index, payload in enumerate(payloads[:total_payloads], start=1):
            if self.stop_requested is not None and self.stop_requested():
                stopped_early = True
                self._emit_event({"type": "run_stopped", "iteration": index - 1, "total_iterations": total_payloads})
                break

            preview = self._preview_payload(payload.data)
            print(f"[{index}/{total_payloads}] Sending {payload.label} ({payload.source}) preview: {preview}")

            started_at = time.perf_counter()
            outcome = self._send_payload(payload=payload.data)
            latency_ms = round((time.perf_counter() - started_at) * 1000, 2)
            outcome_counts[outcome["result"]] += 1
            log_event(
                self.logger,
                "payload_sent",
                iteration=index,
                total_iterations=total_payloads,
                target_host=self.config.target.host,
                target_port=self.config.target.port,
                transport=self.config.target.transport,
                interface=self.config.target.interface_name,
                interface_ip=self.config.target.interface_ip,
                payload_source=payload.source,
                payload_label=payload.label,
                seed_source=payload.seed_source,
                payload_size=len(payload.data),
                payload_hex=payload.data.hex(),
                payload_preview=preview,
                llm_prompt=llm_prompt,
                llm_output=llm_output,
                result=outcome["result"],
                anomaly=outcome.get("anomaly"),
                response_preview=outcome.get("response_preview"),
                latency_ms=latency_ms,
            )

            crash_path: Path | None = None
            if outcome["result"] != "success":
                anomalies += 1
                if outcome["result"] != "target_unreachable":
                    crash_path = self._save_crash_payload(index=index, payload=payload.data, outcome=outcome)
                    crashes.append(crash_path)
                    print(f"ALERT: anomaly detected, payload saved to {crash_path}")
                else:
                    print("ALERT: target refused the connection; no crash artifact saved.")

            execution = PayloadExecution(
                payload_label=payload.label,
                payload_source=payload.source,
                seed_source=payload.seed_source,
                payload_size=len(payload.data),
                payload_preview=preview,
                response_preview=outcome.get("response_preview"),
                outcome=outcome["result"],
                anomaly=outcome.get("anomaly"),
                latency_ms=latency_ms,
                crash_path=crash_path,
            )
            executions.append(execution)
            self._emit_event(
                {
                    "type": "payload_result",
                    "iteration": index,
                    "total_iterations": total_payloads,
                    "payload_label": execution.payload_label,
                    "payload_source": execution.payload_source,
                    "seed_source": execution.seed_source,
                    "payload_size": execution.payload_size,
                    "payload_preview": execution.payload_preview,
                    "response_preview": execution.response_preview,
                    "outcome": execution.outcome,
                    "anomaly": execution.anomaly,
                    "latency_ms": execution.latency_ms,
                    "crash_path": str(execution.crash_path) if execution.crash_path else None,
                    "outcome_counts": dict(outcome_counts),
                }
            )

        return FuzzResult(
            total_sent=len(executions),
            anomalies=anomalies,
            crashes=crashes,
            outcome_counts=dict(outcome_counts),
            executions=executions,
            stopped_early=stopped_early,
        )

    def _build_session(self, payloads: list[PayloadRecord]) -> Session:
        """Create a Boofuzz session and register payloads as request nodes."""
        session = Session()
        for index, payload in enumerate(payloads, start=1):
            request = Request(
                name=f"payload_{index}",
                children=(
                    Static(name=f"prefix_{index}", default_value=b""),
                    Bytes(name=f"body_{index}", default_value=payload.data, fuzzable=True),
                ),
            )
            session.connect(request)
        return session

    def _send_payload(self, *, payload: bytes) -> dict[str, Any]:
        """Send a payload and classify the result."""
        sock_type = socket.SOCK_DGRAM if self.config.target.transport.upper() == "UDP" else socket.SOCK_STREAM
        sock = socket.socket(socket.AF_INET, sock_type)
        sock.settimeout(self.config.target.recv_timeout)

        try:
            if self.config.target.interface_ip:
                sock.bind((self.config.target.interface_ip, 0))

            if sock_type == socket.SOCK_STREAM:
                sock.connect((self.config.target.host, self.config.target.port))
                sock.sendall(payload)
            else:
                sock.sendto(payload, (self.config.target.host, self.config.target.port))

            try:
                response = sock.recv(4096)
            except socket.timeout:
                return {"result": "timeout", "anomaly": "Socket timeout waiting for response."}

            if response in (b"", None):
                return {"result": "connection_failure", "anomaly": "Connection closed or empty response."}
            return {
                "result": "success",
                "response_preview": self._preview_payload(response),
            }
        except ConnectionRefusedError as exc:
            return {"result": "target_unreachable", "anomaly": f"Connection refused: {exc}"}
        except (ConnectionResetError, BrokenPipeError) as exc:
            return {"result": "crash", "anomaly": f"Connection error: {exc}"}
        except OSError as exc:
            return {"result": "failure", "anomaly": f"OS error: {exc}"}
        finally:
            try:
                sock.close()
            except Exception:
                pass

    def _save_crash_payload(self, *, index: int, payload: bytes, outcome: dict[str, Any]) -> Path:
        """Persist anomalous payloads for later analysis."""
        crash_path = CRASHES_DIR / (
            f"crash_{self.config.run_id}_{index:04d}_{outcome['result']}.bin"
        )
        crash_path.write_bytes(payload)
        return crash_path

    def _preview_payload(self, payload: bytes, width: int = 48) -> str:
        """Build a short printable preview for console logs."""
        truncated = payload[:width]
        ascii_preview = "".join(chr(byte) if 32 <= byte <= 126 else "." for byte in truncated)
        suffix = "..." if len(payload) > width else ""
        return f"{ascii_preview}{suffix}"

    def _emit_event(self, event: dict[str, Any]) -> None:
        """Push live events to interested observers if configured."""
        if self.event_callback is not None:
            self.event_callback(event)
