"""Payload generation logic combining protocol templates, LLM output, and mutations."""

from __future__ import annotations

import ast
import json
import random
import re
from dataclasses import dataclass
from typing import Any, Iterable

from llm.ollama_client import OllamaClient, OllamaResult


SYSTEM_PROMPT = (
    "You are a protocol fuzzing assistant. Produce malformed test cases only. "
    "Prefer diverse, compact examples. If asked for JSON, return JSON only."
)


@dataclass(slots=True)
class PayloadRecord:
    """A concrete payload plus provenance metadata."""

    data: bytes
    source: str
    label: str
    seed_source: str | None = None


@dataclass(slots=True)
class PayloadBatch:
    """Generated payloads and the LLM artefacts used to create them."""

    prompt: str
    llm_output: str
    baseline_payloads: list[PayloadRecord]
    pcap_payloads: list[PayloadRecord]
    llm_payloads: list[PayloadRecord]
    random_payloads: list[PayloadRecord]

    @property
    def all_payloads(self) -> list[PayloadRecord]:
        return [
            *self.baseline_payloads,
            *self.pcap_payloads,
            *self.llm_payloads,
            *self.random_payloads,
        ]


class PayloadGenerator:
    """Generate fuzz inputs from protocol samples and local LLM guidance."""

    def __init__(self, ollama_client: OllamaClient) -> None:
        self.ollama_client = ollama_client

    def generate(
        self,
        *,
        prompt: str,
        baseline_payloads: list[bytes],
        max_llm_payloads: int,
        iterations: int,
        pcap_payloads: list[bytes] | None = None,
    ) -> PayloadBatch:
        """Build baseline, PCAP-seeded, LLM-generated, and random payloads."""
        llm_result = self.ollama_client.chat(prompt=prompt, system_prompt=SYSTEM_PROMPT)
        baseline_records = [
            PayloadRecord(data=payload, source="baseline", label=f"baseline_{index}")
            for index, payload in enumerate(baseline_payloads, start=1)
        ]
        pcap_records = [
            PayloadRecord(data=payload, source="pcap", label=f"pcap_{index}")
            for index, payload in enumerate(pcap_payloads or [], start=1)
        ]
        llm_records = self._parse_payloads(llm_result, max_llm_payloads)
        random_records = self._build_random_mutations(
            seed_payloads=[*baseline_records, *pcap_records, *llm_records],
            iterations=iterations,
        )
        return PayloadBatch(
            prompt=llm_result.prompt,
            llm_output=llm_result.raw_output,
            baseline_payloads=baseline_records,
            pcap_payloads=pcap_records,
            llm_payloads=llm_records,
            random_payloads=random_records,
        )

    def _parse_payloads(self, result: OllamaResult, max_payloads: int) -> list[PayloadRecord]:
        """Parse model output into concrete payload records."""
        candidates = self._decode_output_to_strings(result.raw_output)
        payloads: list[PayloadRecord] = []
        for index, candidate in enumerate(candidates[:max_payloads], start=1):
            payloads.append(
                PayloadRecord(
                    data=self._string_to_bytes(candidate),
                    source="llm",
                    label=f"llm_{index}",
                )
            )
        return payloads

    def _decode_output_to_strings(self, raw_output: str) -> list[str]:
        """Try several tolerant parsers while preferring actual payload fields."""
        raw_output = raw_output.strip()
        if not raw_output:
            return []

        normalized = self._strip_markdown_fences(raw_output)
        for parser in (json.loads, ast.literal_eval):
            try:
                parsed = parser(normalized)
            except (ValueError, SyntaxError):
                continue
            extracted = self._extract_string_candidates(parsed)
            if extracted:
                return extracted

        regex_matches = self._extract_json_string_fields(normalized)
        if regex_matches:
            return regex_matches

        lines = []
        for line in normalized.splitlines():
            candidate = line.strip("-* \t,")
            if not candidate:
                continue
            if candidate in {"[", "]", "{", "}"}:
                continue
            if re.match(r'^"?(name|description|malformed_requests)"?\s*:', candidate):
                continue
            if candidate.startswith("```"):
                continue
            lines.append(candidate)
        return lines

    def _strip_markdown_fences(self, raw_output: str) -> str:
        """Remove surrounding code fences and prefatory text."""
        if "```" in raw_output:
            match = re.search(r"```(?:json)?\s*(.*?)```", raw_output, re.DOTALL | re.IGNORECASE)
            if match:
                return match.group(1).strip()
        return raw_output

    def _extract_string_candidates(self, value: Any) -> list[str]:
        """Extract candidate payload strings from nested structured content."""
        results: list[str] = []

        def visit(node: Any) -> None:
            if isinstance(node, str):
                stripped = node.strip()
                if stripped:
                    results.append(stripped)
                return

            if isinstance(node, list):
                for item in node:
                    visit(item)
                return

            if isinstance(node, dict):
                preferred_keys = ("payload", "request", "message", "data", "raw")
                for key in preferred_keys:
                    if key in node:
                        visit(node[key])
                if results:
                    return
                for item in node.values():
                    visit(item)

        visit(value)
        return self._dedupe_preserve_order(results)

    def _extract_json_string_fields(self, raw_output: str) -> list[str]:
        """Fallback extraction for semi-structured model output."""
        matches = re.findall(r'"(?:payload|request|message|data|raw)"\s*:\s*"((?:\\.|[^"\\])*)"', raw_output)
        decoded: list[str] = []
        for match in matches:
            try:
                decoded.append(json.loads(f'"{match}"'))
            except json.JSONDecodeError:
                decoded.append(match)
        return self._dedupe_preserve_order(decoded)

    def _string_to_bytes(self, value: str) -> bytes:
        """Interpret escaped strings like \\x41 while preserving plain text cases."""
        try:
            return value.encode("utf-8").decode("unicode_escape").encode("latin1")
        except UnicodeDecodeError:
            return value.encode("utf-8", errors="replace")

    def _build_random_mutations(
        self,
        *,
        seed_payloads: list[PayloadRecord],
        iterations: int,
    ) -> list[PayloadRecord]:
        """Create additional randomized mutations around known-good shapes."""
        seeds = list(self._non_empty(seed_payloads))
        if not seeds:
            return []

        mutation_count = max(1, iterations)
        records: list[PayloadRecord] = []
        for index in range(1, mutation_count + 1):
            seed = random.choice(seeds)
            records.append(
                PayloadRecord(
                    data=self._mutate_bytes(seed.data),
                    source="mutation",
                    label=f"mutation_{index}",
                    seed_source=seed.label,
                )
            )
        return records

    def _mutate_bytes(self, original: bytes) -> bytes:
        """Apply a few simple byte-level mutations for breadth."""
        data = bytearray(original)
        if not data:
            data.extend(b"A")

        action = random.choice(["flip", "repeat", "insert", "delete", "append"])
        if action == "flip":
            for _ in range(min(3, len(data))):
                index = random.randrange(len(data))
                data[index] = random.randrange(256)
        elif action == "repeat":
            chunk = bytes(data[: min(len(data), random.randint(1, 8))])
            data.extend(chunk * random.randint(2, 8))
        elif action == "insert":
            index = random.randrange(len(data))
            data[index:index] = bytes(random.randrange(256) for _ in range(random.randint(1, 16)))
        elif action == "delete" and len(data) > 1:
            start = random.randrange(len(data))
            end = min(len(data), start + random.randint(1, 8))
            del data[start:end]
        elif action == "append":
            data.extend(bytes(random.randrange(256) for _ in range(random.randint(1, 32))))
        return bytes(data)

    def _non_empty(self, payloads: Iterable[PayloadRecord]) -> Iterable[PayloadRecord]:
        """Yield only non-empty payloads."""
        for payload in payloads:
            if payload.data:
                yield payload

    def _dedupe_preserve_order(self, values: list[str]) -> list[str]:
        """Remove duplicates while keeping source order stable."""
        seen: set[str] = set()
        deduped: list[str] = []
        for value in values:
            if value in seen:
                continue
            seen.add(value)
            deduped.append(value)
        return deduped
