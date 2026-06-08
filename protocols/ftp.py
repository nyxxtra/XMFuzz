"""FTP protocol baselines and prompt templates."""

from __future__ import annotations


def default_port() -> int:
    return 21


def baseline_messages(host: str) -> list[bytes]:
    """Return baseline FTP control messages."""
    return [
        b"USER anonymous\r\n",
        b"PASS guest@\r\n",
        b"SYST\r\n",
        b"LIST /\r\n",
    ]


def llm_prompt() -> str:
    """Prompt used to ask the LLM for malformed FTP commands."""
    return (
        "Generate malformed FTP control-channel command examples for fuzz testing. "
        "Return only a JSON array of strings. Include invalid command ordering, "
        "oversized path arguments, malformed PORT/PASV parameters, bad CRLF handling, "
        "authentication state violations, and protocol violations."
    )
