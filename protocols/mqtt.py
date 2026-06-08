"""MQTT protocol baselines and prompt templates."""

from __future__ import annotations


def default_port() -> int:
    return 1883


def baseline_messages(host: str) -> list[bytes]:
    """Return baseline MQTT control packets."""
    return [
        b"\x10\x12\x00\x04MQTT\x04\x02\x00<\x00\x06client",
        b"\x82\x0b\x00\x01\x00\x07sensors\x00",
        b"\x30\x10\x00\x07sensorspayload",
    ]


def llm_prompt() -> str:
    """Prompt used to ask the LLM for malformed MQTT messages."""
    return (
        "Generate malformed MQTT packet examples for fuzz testing. Return only a JSON "
        "array of strings. Include invalid remaining lengths, broken CONNECT flags, "
        "truncated topic encodings, oversized payloads, malformed QoS combinations, "
        "and protocol violations. Use escaped byte sequences where useful."
    )
