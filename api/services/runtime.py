"""Runtime manager that bridges the fuzzing engine and GUI APIs."""

from __future__ import annotations

import asyncio
import json
import logging
import threading
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from config import BASE_DIR, LLMConfig, ProtocolConfig, RunConfig, TargetConfig, ensure_runtime_directories
from fuzzing.boofuzz_runner import BoofuzzRunner
from fuzzing.pcap_loader import load_pcap_payloads
from fuzzing.payload_generator import PayloadBatch, PayloadGenerator, PayloadRecord
from llm.ollama_client import OllamaClient
from network.interface_selector import list_interfaces
from protocols import get_protocol_handler, list_protocol_handlers
from utils.logger import log_event, setup_logger, write_json_artifact

from api.models import ArtifactEntry, LogEntry, PayloadResultView, PayloadView, ProtocolOption, RunConfigInput, RunStatusView, RunSummaryView
from api.services.artifacts import find_latest_artifact, list_run_summary_files, read_json_file, relativize
from api.services.event_bus import EventBus
from api.services.ollama import get_ollama_models


@dataclass(slots=True)
class ActiveRunState:
    run_id: str | None = None
    state: str = "idle"
    started_at: datetime | None = None
    completed_at: datetime | None = None
    config: RunConfigInput | None = None
    payloads: list[PayloadView] = field(default_factory=list)
    results: list[PayloadResultView] = field(default_factory=list)
    logs: list[LogEntry] = field(default_factory=list)
    artifacts: list[ArtifactEntry] = field(default_factory=list)
    outcome_counts: dict[str, int] = field(default_factory=dict)
    anomalies: int = 0
    current_iteration: int = 0
    total_iterations: int = 0
    current_payload: PayloadView | None = None
    current_result: PayloadResultView | None = None
    pcap_payload_count: int = 0
    error: str | None = None
    stop_requested: bool = False


class EventLogHandler(logging.Handler):
    """Logging handler that mirrors JSON log events into runtime state."""

    def __init__(self, manager: "RunManager") -> None:
        super().__init__()
        self.manager = manager

    def emit(self, record: logging.LogRecord) -> None:
        message = record.getMessage()
        payload_source = None
        payload_label = None
        event_name = None
        try:
            parsed = json.loads(message)
            payload_source = parsed.get("payload_source")
            payload_label = parsed.get("payload_label")
            event_name = parsed.get("event")
        except json.JSONDecodeError:
            pass

        entry = LogEntry(
            timestamp=datetime.fromtimestamp(record.created).isoformat(timespec="seconds"),
            level=record.levelname,
            event=event_name,
            message=message,
            payload_source=payload_source,
            payload_label=payload_label,
        )
        self.manager.append_log(entry)
        self.manager.event_bus.publish({"type": "log", "entry": entry.model_dump(mode="json")})


class RunManager:
    """Owns current run state, history loading, and live event publication."""

    def __init__(self) -> None:
        ensure_runtime_directories()
        self.event_bus = EventBus()
        self.active = ActiveRunState()
        self._thread: threading.Thread | None = None
        self._lock = threading.Lock()

    def attach_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        self.event_bus.attach_loop(loop)

    def list_protocols(self) -> list[ProtocolOption]:
        return [
            ProtocolOption(
                name=handler.name,
                description=handler.description,
                transport=handler.transport,
                default_port=handler.default_port(),
            )
            for handler in list_protocol_handlers()
        ]

    def list_interfaces(self) -> list[dict[str, str | None]]:
        return [{"name": item.name, "ipv4": item.ipv4} for item in list_interfaces()]

    def get_models(self) -> tuple[list[str], bool]:
        return get_ollama_models()

    def start_run(self, config_input: RunConfigInput) -> RunStatusView:
        with self._lock:
            if self.active.state == "running":
                raise RuntimeError("A fuzzing run is already in progress.")

            run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
            self.active = ActiveRunState(run_id=run_id, state="running", started_at=datetime.now(), config=config_input)
            self._thread = threading.Thread(target=self._run_worker, args=(config_input, run_id), daemon=True)
            self._thread.start()
            self.event_bus.publish({"type": "run_started", "run_id": run_id, "status": self.status().model_dump(mode="json")})
            return self.status()

    def stop_run(self) -> RunStatusView:
        with self._lock:
            if self.active.state != "running":
                return self.status()
            self.active.stop_requested = True
            self.event_bus.publish({"type": "stop_requested", "run_id": self.active.run_id})
            return self.status()

    def status(self) -> RunStatusView:
        return RunStatusView(
            state=self.active.state,
            current_run_id=self.active.run_id,
            started_at=self.active.started_at,
            completed_at=self.active.completed_at,
            current_iteration=self.active.current_iteration,
            total_iterations=self.active.total_iterations,
            outcome_counts=self.active.outcome_counts,
            current_payload=self.active.current_payload,
            current_result=self.active.current_result,
            pcap_payload_count=self.active.pcap_payload_count,
            error=self.active.error,
        )

    def payloads(self) -> list[PayloadView]:
        return self.active.payloads

    def logs(self) -> list[LogEntry]:
        return self.active.logs

    def artifacts(self) -> list[ArtifactEntry]:
        return self.active.artifacts

    def current_run_summary(self) -> RunSummaryView:
        return RunSummaryView(
            run_id=self.active.run_id or "",
            state=self.active.state,
            started_at=self.active.started_at,
            completed_at=self.active.completed_at,
            config=self.active.config,
            payloads=self.active.payloads,
            results=self.active.results,
            logs=self.active.logs,
            artifacts=self.active.artifacts,
            outcome_counts=self.active.outcome_counts,
            anomalies=self.active.anomalies,
            error=self.active.error,
        )

    def run_history(self) -> list[RunSummaryView]:
        items: list[RunSummaryView] = []
        for path in list_run_summary_files():
            data = read_json_file(path)
            items.append(
                RunSummaryView(
                    run_id=data.get("run_id", path.stem),
                    state=data.get("state", "completed"),
                    started_at=datetime.fromisoformat(data["started_at"]) if data.get("started_at") else None,
                    completed_at=datetime.fromisoformat(data["completed_at"]) if data.get("completed_at") else None,
                    config=RunConfigInput.model_validate(data.get("config")) if data.get("config") else None,
                    payloads=[PayloadView.model_validate(item) for item in data.get("payloads", [])],
                    results=[PayloadResultView.model_validate(item) for item in data.get("results", [])],
                    logs=[LogEntry.model_validate(item) for item in data.get("logs", [])],
                    artifacts=[ArtifactEntry.model_validate(item) for item in data.get("artifacts", [])],
                    outcome_counts=data.get("outcome_counts", {}),
                    anomalies=data.get("anomalies", 0),
                    error=data.get("error"),
                )
            )
        return items

    def get_run_summary(self, run_id: str) -> RunSummaryView:
        if self.active.run_id == run_id:
            return self.current_run_summary()

        summary_path = find_latest_artifact("run_summary", run_id)
        if summary_path is None:
            raise FileNotFoundError(f"Run summary for {run_id} was not found.")
        data = read_json_file(summary_path)
        return RunSummaryView(
            run_id=data.get("run_id", run_id),
            state=data.get("state", "completed"),
            started_at=datetime.fromisoformat(data["started_at"]) if data.get("started_at") else None,
            completed_at=datetime.fromisoformat(data["completed_at"]) if data.get("completed_at") else None,
            config=RunConfigInput.model_validate(data.get("config")) if data.get("config") else None,
            payloads=[PayloadView.model_validate(item) for item in data.get("payloads", [])],
            results=[PayloadResultView.model_validate(item) for item in data.get("results", [])],
            logs=[LogEntry.model_validate(item) for item in data.get("logs", [])],
            artifacts=[ArtifactEntry.model_validate(item) for item in data.get("artifacts", [])],
            outcome_counts=data.get("outcome_counts", {}),
            anomalies=data.get("anomalies", 0),
            error=data.get("error"),
        )

    def append_log(self, entry: LogEntry) -> None:
        self.active.logs.append(entry)

    def _run_worker(self, config_input: RunConfigInput, run_id: str) -> None:
        logger = None
        bridge_handler: EventLogHandler | None = None
        try:
            target_interface_ip = next((item.get("ipv4") for item in self.list_interfaces() if item["name"] == config_input.interface_name), None)
            protocol_config = self._build_protocol_config(config_input)
            llm_config = LLMConfig(model=config_input.ollama_model)
            run_config = RunConfig(
                target=TargetConfig(
                    host=config_input.target_host,
                    port=config_input.target_port,
                    transport=config_input.transport,
                    interface_name=config_input.interface_name,
                    interface_ip=target_interface_ip,
                ),
                protocol=protocol_config,
                llm=llm_config,
                iterations=config_input.iterations,
                run_id=run_id,
            )
            logger, log_path = setup_logger(run_id)
            bridge_handler = EventLogHandler(self)
            logger.addHandler(bridge_handler)

            pcap_payloads: list[bytes] = []
            pcap_summary: dict[str, Any] | None = None
            if config_input.enable_pcap and config_input.pcap_path:
                payloads, summary = load_pcap_payloads(
                    config_input.pcap_path,
                    target_host=config_input.target_host,
                    target_port=config_input.target_port,
                    transport=config_input.transport,
                )
                pcap_payloads = payloads
                pcap_summary = asdict(summary)
                self.active.pcap_payload_count = summary.payloads_extracted

            try:
                handler = get_protocol_handler(protocol_config.name)
                baseline_payloads = handler.baseline_messages(config_input.target_host)
                llm_prompt = handler.llm_prompt()
            except ValueError:
                baseline_payloads = [b"PING\r\n", b"\x00\x00\xff\xff"]
                llm_prompt = self._build_custom_prompt(protocol_config)

            ollama_client = OllamaClient(endpoint=llm_config.endpoint, model=llm_config.model, temperature=llm_config.temperature)
            generator = PayloadGenerator(ollama_client)
            payload_batch: PayloadBatch = generator.generate(
                prompt=llm_prompt,
                baseline_payloads=baseline_payloads,
                max_llm_payloads=llm_config.max_payloads,
                iterations=config_input.iterations,
                pcap_payloads=pcap_payloads,
            )
            prompt_artifact = self._save_prompt_artifact(run_id, payload_batch.prompt, payload_batch.llm_output)
            payload_views = [self._to_payload_view(item, protocol_config.name) for item in payload_batch.all_payloads]
            self.active.payloads = payload_views
            self.active.total_iterations = min(config_input.iterations, len(payload_views))
            self.active.artifacts = [
                ArtifactEntry(kind="prompt", path=relativize(prompt_artifact), label="Prompt Artifact"),
                ArtifactEntry(kind="log", path=relativize(log_path), label="Run Log"),
            ]
            self.event_bus.publish({
                "type": "payload_inventory",
                "run_id": run_id,
                "payloads": [item.model_dump(mode="json") for item in payload_views],
                "pcap_summary": pcap_summary,
            })

            log_event(
                logger,
                "run_started",
                target_host=config_input.target_host,
                target_port=config_input.target_port,
                transport=config_input.transport,
                interface=config_input.interface_name,
                interface_ip=target_interface_ip,
                protocol=protocol_config.name,
                protocol_description=protocol_config.description,
                iterations=config_input.iterations,
                model=config_input.ollama_model,
                pcap_path=config_input.pcap_path,
                pcap_payloads=len(pcap_payloads),
            )

            runner = BoofuzzRunner(
                run_config,
                logger,
                event_callback=self._handle_runner_event,
                stop_requested=lambda: self.active.stop_requested,
            )
            result = runner.run(payloads=payload_batch.all_payloads, llm_prompt=payload_batch.prompt, llm_output=payload_batch.llm_output)

            self.active.results = [self._to_result_view(item) for item in result.executions]
            self.active.outcome_counts = result.outcome_counts
            self.active.anomalies = result.anomalies
            self.active.current_result = self.active.results[-1] if self.active.results else None
            self.active.current_iteration = result.total_sent
            self.active.state = "completed"
            self.active.completed_at = datetime.now()
            if result.stopped_early:
                self.active.error = "Run stopped by operator."

            for crash in result.crashes:
                self.active.artifacts.append(ArtifactEntry(kind="crash", path=relativize(crash), label=Path(crash).name))

            boofuzz_db = self._find_latest_boofuzz_db()
            if boofuzz_db is not None:
                self.active.artifacts.append(ArtifactEntry(kind="boofuzz", path=relativize(boofuzz_db), label=boofuzz_db.name))

            summary_path = self._write_run_summary(prompt_artifact)
            self.active.artifacts.append(ArtifactEntry(kind="summary", path=relativize(summary_path), label="Run Summary"))
            log_event(
                logger,
                "run_finished",
                total_sent=result.total_sent,
                anomalies=result.anomalies,
                outcome_counts=result.outcome_counts,
                crash_files=[str(path) for path in result.crashes],
                summary_artifact=str(summary_path),
                stopped_early=result.stopped_early,
            )
            self.event_bus.publish({"type": "run_completed", "run_id": run_id, "summary": self.current_run_summary().model_dump(mode="json")})
        except Exception as exc:
            self.active.state = "error"
            self.active.completed_at = datetime.now()
            self.active.error = str(exc)
            self.event_bus.publish({"type": "run_error", "run_id": run_id, "error": str(exc), "status": self.status().model_dump(mode="json")})
        finally:
            if logger is not None and bridge_handler is not None:
                logger.removeHandler(bridge_handler)

    def _handle_runner_event(self, event: dict[str, Any]) -> None:
        if event.get("type") == "payload_result":
            self.active.current_iteration = event["iteration"]
            self.active.outcome_counts = event.get("outcome_counts", {})
            payload = next((item for item in self.active.payloads if item.id == event["payload_label"]), None)
            self.active.current_payload = payload
            self.active.current_result = PayloadResultView(
                payload_id=event["payload_label"],
                response=event.get("response_preview"),
                outcome=event["outcome"],
                latency=event["latency_ms"],
                anomaly=event.get("anomaly"),
                source=event["payload_source"],
                seed_id=event.get("seed_source"),
                crash_path=event.get("crash_path"),
            )
        self.event_bus.publish(event)

    def _build_protocol_config(self, config_input: RunConfigInput) -> ProtocolConfig:
        if config_input.protocol.upper() == "CUSTOM":
            description = config_input.custom_protocol.message_format if config_input.custom_protocol else "Custom protocol"
            return ProtocolConfig(
                name=f"CUSTOM-{config_input.transport}",
                description=description,
                port=config_input.target_port,
                transport=config_input.transport,
            )
        handler = get_protocol_handler(config_input.protocol)
        return ProtocolConfig(name=handler.name, description=handler.description, port=config_input.target_port, transport=config_input.transport)

    def _build_custom_prompt(self, protocol: ProtocolConfig) -> str:
        return (
            f"Generate malformed network messages for fuzz testing a custom protocol. "
            f"Return only a JSON array of strings. Transport details: {protocol.name}. "
            f"Description: {protocol.description}. Include invalid lengths, state-machine "
            f"violations, oversized fields, malformed delimiters, encoding issues, and unexpected sequencing."
        )

    def _save_prompt_artifact(self, run_id: str, prompt: str, llm_output: str) -> Path:
        artifact_path = BASE_DIR / "logs" / f"prompt_{run_id}.txt"
        artifact_path.write_text(f"PROMPT\n======\n{prompt}\n\nOUTPUT\n======\n{llm_output}\n", encoding="utf-8")
        return artifact_path

    def _to_payload_view(self, payload: PayloadRecord, protocol: str) -> PayloadView:
        return PayloadView(
            id=payload.label,
            content=self._format_payload_preview(payload.data),
            source=payload.source,
            seed_id=payload.seed_source,
            protocol=protocol,
            size=len(payload.data),
        )

    def _to_result_view(self, execution: Any) -> PayloadResultView:
        return PayloadResultView(
            payload_id=execution.payload_label,
            response=execution.response_preview,
            outcome=execution.outcome,
            latency=execution.latency_ms,
            anomaly=execution.anomaly,
            source=execution.payload_source,
            seed_id=execution.seed_source,
            crash_path=str(execution.crash_path) if execution.crash_path else None,
        )

    def _write_run_summary(self, prompt_artifact: Path) -> Path:
        payload = {
            "run_id": self.active.run_id,
            "state": self.active.state,
            "started_at": self.active.started_at.isoformat() if self.active.started_at else None,
            "completed_at": self.active.completed_at.isoformat() if self.active.completed_at else None,
            "config": self.active.config.model_dump(mode="json") if self.active.config else None,
            "payloads": [item.model_dump(mode="json") for item in self.active.payloads],
            "results": [item.model_dump(mode="json") for item in self.active.results],
            "logs": [item.model_dump(mode="json") for item in self.active.logs],
            "artifacts": [item.model_dump(mode="json") for item in self.active.artifacts],
            "outcome_counts": self.active.outcome_counts,
            "anomalies": self.active.anomalies,
            "error": self.active.error,
            "prompt_artifact": relativize(prompt_artifact),
        }
        return write_json_artifact(self.active.run_id or "unknown", "run_summary", payload)

    def _find_latest_boofuzz_db(self) -> Path | None:
        boofuzz_dir = BASE_DIR / "boofuzz-results"
        if not boofuzz_dir.exists():
            return None
        candidates = sorted(boofuzz_dir.glob("*.db"), key=lambda item: item.stat().st_mtime)
        return candidates[-1] if candidates else None

    def _format_payload_preview(self, data: bytes, width: int = 96) -> str:
        preview = data[:width]
        text = "".join(chr(byte) if 32 <= byte <= 126 else "." for byte in preview)
        return f"{text}{'...' if len(data) > width else ''}"


manager = RunManager()
