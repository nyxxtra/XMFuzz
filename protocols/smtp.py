"""SMTP protocol baselines and prompt templates."""

from __future__ import annotations


def default_port() -> int:
    return 25


def baseline_messages(host: str) -> list[bytes]:
    """Return baseline SMTP exchanges to mutate around."""
    return [
        f"EHLO {host}\r\n".encode("utf-8"),
        b"MAIL FROM:<sender@example.com>\r\n",
        b"RCPT TO:<recipient@example.com>\r\n",
        b"DATA\r\nSubject: fuzz\r\n\r\nhello\r\n.\r\n",
    ]


def llm_prompt() -> str:
    """Prompt used to ask the LLM for malformed SMTP messages."""
    return (
        "Generate malformed SMTP command examples for fuzz testing. Return only a JSON "
        "array of strings. Include invalid command sequencing, malformed mailbox syntax, "
        "oversized arguments, illegal line endings, bad DATA termination, and protocol "
        "violations. Use escaped byte sequences when useful."
    )
