"""HTTP protocol baselines and prompt templates."""

from __future__ import annotations


def default_port() -> int:
    return 80


def baseline_messages(host: str) -> list[bytes]:
    """Return baseline HTTP requests to mutate around."""
    return [
        (
            f"GET / HTTP/1.1\r\nHost: {host}\r\nUser-Agent: XMFuzz+\r\n"
            "Accept: */*\r\nConnection: close\r\n\r\n"
        ).encode("utf-8"),
        (
            f"POST /submit HTTP/1.1\r\nHost: {host}\r\nUser-Agent: XMFuzz+\r\n"
            "Content-Type: application/x-www-form-urlencoded\r\n"
            "Content-Length: 7\r\nConnection: close\r\n\r\nname=a"
        ).encode("utf-8"),
    ]


def llm_prompt() -> str:
    """Prompt used to ask the LLM for malformed HTTP messages."""
    return (
        "Generate malformed HTTP request examples useful for fuzz testing. "
        "Return only a JSON array of strings. Include edge cases such as invalid "
        "headers, oversized fields, conflicting content lengths, encoding issues, "
        "broken methods, malformed chunking, and protocol violations."
    )
