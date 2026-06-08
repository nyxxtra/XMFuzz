"""CoAP protocol baselines and prompt templates."""

from __future__ import annotations


def default_port() -> int:
    return 5683


def baseline_messages(host: str) -> list[bytes]:
    """Return baseline CoAP datagrams."""
    return [
        b"\x40\x01\x12\x34\xb4test\xffhello",
        b"\x50\x02\x56\x78\xb3api\x04temp",
    ]


def llm_prompt() -> str:
    """Prompt used to ask the LLM for malformed CoAP messages."""
    return (
        "Generate malformed CoAP datagram examples for fuzz testing. Return only a JSON "
        "array of strings. Include invalid token lengths, malformed options, oversized "
        "payload markers, bad message IDs, illegal code classes, and protocol violations. "
        "Use escaped byte sequences where useful."
    )
