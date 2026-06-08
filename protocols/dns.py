"""DNS protocol baselines and prompt templates."""

from __future__ import annotations


def default_port() -> int:
    return 53


def baseline_messages(host: str) -> list[bytes]:
    """Return baseline DNS query messages."""
    return [
        b"\x12\x34\x01\x00\x00\x01\x00\x00\x00\x00\x00\x00"
        b"\x07example\x03com\x00\x00\x01\x00\x01",
        b"\xab\xcd\x01\x00\x00\x01\x00\x00\x00\x00\x00\x00"
        b"\x03www\x07example\x03org\x00\x00\x1c\x00\x01",
    ]


def llm_prompt() -> str:
    """Prompt used to ask the LLM for malformed DNS messages."""
    return (
        "Generate malformed DNS query examples for fuzz testing. Return only a JSON "
        "array of strings. Include malformed labels, oversized names, compression "
        "pointer abuse, inconsistent section counts, invalid opcodes, and truncated "
        "records. Use escaped byte sequences when useful."
    )
