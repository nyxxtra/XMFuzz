"""Protocol registry for XMFuzz+."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from . import coap, dns, ftp, http, mqtt, smtp


@dataclass(frozen=True, slots=True)
class ProtocolHandler:
    """Functions needed to support a protocol in the framework."""

    name: str
    description: str
    transport: str
    default_port: Callable[[], int]
    baseline_messages: Callable[[str], list[bytes]]
    llm_prompt: Callable[[], str]


PROTOCOLS: dict[str, ProtocolHandler] = {
    "HTTP": ProtocolHandler(
        name="HTTP",
        description="Hypertext Transfer Protocol",
        transport="TCP",
        default_port=http.default_port,
        baseline_messages=http.baseline_messages,
        llm_prompt=http.llm_prompt,
    ),
    "MQTT": ProtocolHandler(
        name="MQTT",
        description="MQ telemetry transport",
        transport="TCP",
        default_port=mqtt.default_port,
        baseline_messages=mqtt.baseline_messages,
        llm_prompt=mqtt.llm_prompt,
    ),
    "DNS": ProtocolHandler(
        name="DNS",
        description="Domain Name System",
        transport="UDP",
        default_port=dns.default_port,
        baseline_messages=dns.baseline_messages,
        llm_prompt=dns.llm_prompt,
    ),
    "SMTP": ProtocolHandler(
        name="SMTP",
        description="Simple Mail Transfer Protocol",
        transport="TCP",
        default_port=smtp.default_port,
        baseline_messages=smtp.baseline_messages,
        llm_prompt=smtp.llm_prompt,
    ),
    "FTP": ProtocolHandler(
        name="FTP",
        description="File Transfer Protocol control channel",
        transport="TCP",
        default_port=ftp.default_port,
        baseline_messages=ftp.baseline_messages,
        llm_prompt=ftp.llm_prompt,
    ),
    "COAP": ProtocolHandler(
        name="CoAP",
        description="Constrained Application Protocol",
        transport="UDP",
        default_port=coap.default_port,
        baseline_messages=coap.baseline_messages,
        llm_prompt=coap.llm_prompt,
    ),
}


def list_protocol_handlers() -> list[ProtocolHandler]:
    """Return built-in handlers in display order."""
    return list(PROTOCOLS.values())


def get_protocol_handler(name: str) -> ProtocolHandler:
    """Return a protocol handler by name."""
    try:
        return PROTOCOLS[name.upper()]
    except KeyError as exc:
        raise ValueError(f"Unsupported protocol: {name}") from exc
