"""Pydantic API models for the XMFuzz+ GUI service."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


PayloadSource = Literal["baseline", "pcap", "llm", "mutation"]
RunState = Literal["idle", "running", "completed", "error"]
OutcomeType = Literal["success", "timeout", "failure", "target_unreachable", "crash", "connection_failure"]


class CustomProtocolInput(BaseModel):
    message_format: str = ""
    encoding: str = "utf-8"


class RunConfigInput(BaseModel):
    target_host: str = Field(..., min_length=1)
    target_port: int = Field(..., ge=1, le=65535)
    transport: Literal["TCP", "UDP"]
    protocol: str
    interface_name: str
    iterations: int = Field(..., ge=1)
    ollama_model: str = Field(..., min_length=1)
    enable_pcap: bool = False
    pcap_path: str | None = None
    custom_protocol: CustomProtocolInput | None = None


class PayloadView(BaseModel):
    id: str
    content: str
    source: PayloadSource
    seed_id: str | None = None
    protocol: str
    size: int


class PayloadResultView(BaseModel):
    payload_id: str
    response: str | None = None
    outcome: OutcomeType
    latency: float
    anomaly: str | None = None
    source: PayloadSource
    seed_id: str | None = None
    crash_path: str | None = None


class ArtifactEntry(BaseModel):
    kind: str
    path: str
    label: str


class LogEntry(BaseModel):
    timestamp: str
    level: str
    event: str | None = None
    message: str
    payload_source: str | None = None
    payload_label: str | None = None


class RunSummaryView(BaseModel):
    run_id: str
    state: RunState
    started_at: datetime | None = None
    completed_at: datetime | None = None
    config: RunConfigInput | None = None
    payloads: list[PayloadView] = Field(default_factory=list)
    results: list[PayloadResultView] = Field(default_factory=list)
    logs: list[LogEntry] = Field(default_factory=list)
    artifacts: list[ArtifactEntry] = Field(default_factory=list)
    outcome_counts: dict[str, int] = Field(default_factory=dict)
    anomalies: int = 0
    error: str | None = None


class RunStatusView(BaseModel):
    state: RunState
    current_run_id: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    current_iteration: int = 0
    total_iterations: int = 0
    outcome_counts: dict[str, int] = Field(default_factory=dict)
    current_payload: PayloadView | None = None
    current_result: PayloadResultView | None = None
    pcap_payload_count: int = 0
    error: str | None = None


class StartRunResponse(BaseModel):
    accepted: bool
    run_id: str
    status: RunStatusView


class InterfacesResponse(BaseModel):
    items: list[dict[str, str | None]]


class ModelsResponse(BaseModel):
    items: list[str]
    connected: bool


class ProtocolOption(BaseModel):
    name: str
    description: str
    transport: str
    default_port: int


class ProtocolsResponse(BaseModel):
    items: list[ProtocolOption]
