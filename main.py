"""Interactive entrypoint for the XMFuzz+ prototype."""

from __future__ import annotations

import os
from pathlib import Path

from config import LLMConfig, ProtocolConfig, RunConfig, TargetConfig, ensure_runtime_directories
from fuzzing.boofuzz_runner import BoofuzzRunner
from fuzzing.payload_generator import PayloadGenerator
from fuzzing.pcap_loader import PcapCaptureSummary, load_pcap_payloads
from llm.ollama_client import OllamaClient
from network.interface_selector import prompt_for_interface
from protocols import get_protocol_handler, list_protocol_handlers
from utils.logger import log_event, setup_logger, write_json_artifact


SAFETY_WARNING = """
XMFuzz+ is intended for authorized security testing only.
Use this tool only against systems you own or have explicit permission to test.
Prefer local lab environments and isolated targets.
""".strip()


def prompt_text(message: str, default: str | None = None) -> str:
    """Prompt for text input with optional default."""
    suffix = f" [{default}]" if default else ""
    value = input(f"{message}{suffix}: ").strip()
    return value or (default or "")


def prompt_int(message: str, default: int | None = None, *, minimum: int = 1) -> int:
    """Prompt until the user enters a valid integer."""
    while True:
        raw = prompt_text(message, str(default) if default is not None else None)
        if raw.isdigit() and int(raw) >= minimum:
            return int(raw)
        print(f"Please enter an integer greater than or equal to {minimum}.")


def prompt_yes_no(message: str, default: bool = False) -> bool:
    """Prompt until the user enters a yes or no response."""
    default_label = "Y/n" if default else "y/N"
    while True:
        raw = input(f"{message} [{default_label}]: ").strip().lower()
        if not raw:
            return default
        if raw in {"y", "yes"}:
            return True
        if raw in {"n", "no"}:
            return False
        print("Please answer yes or no.")


def prompt_transport(default: str) -> str:
    """Prompt until the user selects TCP or UDP."""
    while True:
        transport = prompt_text("Transport type (TCP/UDP)", default).upper()
        if transport in {"TCP", "UDP"}:
            return transport
        print("Please enter either TCP or UDP.")


def prompt_protocol() -> ProtocolConfig:
    """Show protocol options and collect any custom metadata."""
    built_in_protocols = list_protocol_handlers()
    print("\nAvailable protocols:")
    for index, handler in enumerate(built_in_protocols, start=1):
        print(f"{index}. {handler.name} ({handler.transport}/{handler.default_port()})")
    custom_index = len(built_in_protocols) + 1
    print(f"{custom_index}. Custom protocol")

    while True:
        raw_value = input("\nSelect target protocol: ").strip()
        if raw_value.isdigit():
            selected = int(raw_value)
            if 1 <= selected <= len(built_in_protocols):
                handler = built_in_protocols[selected - 1]
                return ProtocolConfig(
                    name=handler.name,
                    description=handler.description,
                    port=handler.default_port(),
                    transport=handler.transport,
                )
            if selected == custom_index:
                port = prompt_int("Enter custom protocol port", minimum=1)
                transport = prompt_transport("TCP")
                description = prompt_text("Describe the custom protocol")
                return ProtocolConfig(
                    name=f"CUSTOM-{transport}",
                    description=description,
                    port=port,
                    transport=transport,
                )
        print("Invalid selection. Please enter one of the listed numbers.")


def print_wireshark_hint(protocol: ProtocolConfig, target_port: int, transport: str) -> None:
    """Explain when Wireshark will use a protocol dissector instead of raw TCP/UDP."""
    if protocol.name.startswith("CUSTOM-"):
        print(
            f"Wireshark will usually show this traffic as {transport.lower()} "
            f"unless you configure Decode As for port {target_port}."
        )
        return

    expected_port = protocol.port
    if expected_port == target_port:
        print(
            f"Wireshark should be able to dissect this traffic as {protocol.name.lower()} "
            f"on {transport}/{target_port} if the payload matches the protocol."
        )
        return

    print(
        f"Note: Wireshark often identifies {protocol.name.lower()} by its standard port "
        f"{expected_port}. On {transport}/{target_port}, it may appear under "
        f"{transport.lower()} until you use Decode As."
    )


def build_custom_prompt(protocol: ProtocolConfig) -> str:
    """Build an LLM prompt for ad hoc protocols."""
    return (
        f"Generate malformed network messages for fuzz testing a custom protocol. "
        f"Return only a JSON array of strings. Transport details: {protocol.name}. "
        f"Description: {protocol.description}. Include invalid lengths, state-machine "
        f"violations, oversized fields, malformed delimiters, encoding issues, and "
        f"unexpected sequencing."
    )


def save_prompt_artifact(run_id: str, prompt: str, llm_output: str) -> Path:
    """Persist the LLM prompt and raw model response for traceability."""
    artifact_path = Path("logs") / f"prompt_{run_id}.txt"
    artifact_path.write_text(
        f"PROMPT\n======\n{prompt}\n\nOUTPUT\n======\n{llm_output}\n",
        encoding="utf-8",
    )
    return artifact_path


def prompt_for_pcap(
    *,
    target_host: str,
    target_port: int,
    transport: str,
) -> tuple[list[bytes], PcapCaptureSummary | None]:
    """Optionally load a packet capture and extract matching payloads."""
    if not prompt_yes_no("Use a PCAP conversation to seed payload mutations", default=False):
        return [], None

    while True:
        pcap_path = Path(prompt_text("Enter path to PCAP/PCAPNG file")).expanduser()
        try:
            return load_pcap_payloads(
                str(pcap_path),
                target_host=target_host,
                target_port=target_port,
                transport=transport,
            )
        except Exception as exc:
            print(f"Failed to load PCAP: {exc}")
            if not prompt_yes_no("Try a different PCAP path", default=True):
                return [], None


def main() -> None:
    """Run the interactive XMFuzz+ workflow."""
    ensure_runtime_directories()
    print(SAFETY_WARNING)

    target_host = prompt_text("\nEnter target host", "127.0.0.1")
    selected_interface = prompt_for_interface()
    protocol = prompt_protocol()

    if protocol.transport:
        transport = protocol.transport
        if not protocol.name.startswith("CUSTOM-"):
            print(f"\nUsing protocol transport: {transport}")
    else:
        transport = prompt_transport("TCP")

    port_default = protocol.port or 1
    target_port = prompt_int("Enter target port", port_default)
    print_wireshark_hint(protocol, target_port, transport)
    iterations = prompt_int("Number of fuzz iterations", 10)
    model = prompt_text("Ollama model", os.getenv("XMFUZZ_OLLAMA_MODEL", "mistral"))
    pcap_payloads, pcap_summary = prompt_for_pcap(
        target_host=target_host,
        target_port=target_port,
        transport=transport,
    )

    llm_config = LLMConfig(model=model)
    target_config = TargetConfig(
        host=target_host,
        port=target_port,
        transport=transport,
        interface_name=selected_interface.name,
        interface_ip=selected_interface.ipv4,
    )
    run_config = RunConfig(
        target=target_config,
        protocol=protocol,
        llm=llm_config,
        iterations=iterations,
    )

    logger, log_path = setup_logger(run_config.run_id)
    log_event(
        logger,
        "run_started",
        target_host=target_host,
        target_port=target_port,
        transport=transport,
        interface=selected_interface.name,
        interface_ip=selected_interface.ipv4,
        protocol=protocol.name,
        protocol_description=protocol.description,
        iterations=iterations,
        model=model,
        pcap_path=pcap_summary.path if pcap_summary else None,
        pcap_payloads=pcap_summary.payloads_extracted if pcap_summary else 0,
    )

    if pcap_summary:
        log_event(
            logger,
            "pcap_loaded",
            path=pcap_summary.path,
            matched_packets=pcap_summary.matched_packets,
            payloads_extracted=pcap_summary.payloads_extracted,
            target_host=pcap_summary.target_host,
            target_port=pcap_summary.target_port,
            transport=pcap_summary.transport,
        )
        print(
            f"Loaded {pcap_summary.payloads_extracted} unique payloads from {pcap_summary.matched_packets} matching packets."
        )

    try:
        handler = get_protocol_handler(protocol.name)
        baseline_payloads = handler.baseline_messages(target_host)
        llm_prompt = handler.llm_prompt()
    except ValueError:
        baseline_payloads = [b"PING\r\n", b"\x00\x00\xff\xff"]
        llm_prompt = build_custom_prompt(protocol)

    ollama_client = OllamaClient(
        endpoint=llm_config.endpoint,
        model=llm_config.model,
        temperature=llm_config.temperature,
    )
    generator = PayloadGenerator(ollama_client)

    try:
        payload_batch = generator.generate(
            prompt=llm_prompt,
            baseline_payloads=baseline_payloads,
            max_llm_payloads=llm_config.max_payloads,
            iterations=iterations,
            pcap_payloads=pcap_payloads,
        )
    except Exception as exc:
        log_event(logger, "llm_error", error=str(exc))
        print(f"Failed to generate LLM payloads: {exc}")
        return

    prompt_artifact = None
    if run_config.save_prompts:
        prompt_artifact = save_prompt_artifact(
            run_config.run_id,
            payload_batch.prompt,
            payload_batch.llm_output,
        )
        print(f"Saved prompt artifact to {prompt_artifact}")

    runner = BoofuzzRunner(run_config, logger)
    result = runner.run(
        payloads=payload_batch.all_payloads,
        llm_prompt=payload_batch.prompt,
        llm_output=payload_batch.llm_output,
    )

    summary_payload = {
        "run_id": run_config.run_id,
        "target": {
            "host": target_host,
            "port": target_port,
            "transport": transport,
            "interface": selected_interface.name,
            "interface_ip": selected_interface.ipv4,
        },
        "protocol": {
            "name": protocol.name,
            "description": protocol.description,
        },
        "model": model,
        "iterations_requested": iterations,
        "payload_inventory": {
            "baseline": len(payload_batch.baseline_payloads),
            "pcap": len(payload_batch.pcap_payloads),
            "llm": len(payload_batch.llm_payloads),
            "mutation": len(payload_batch.random_payloads),
            "total_available": len(payload_batch.all_payloads),
            "total_sent": result.total_sent,
        },
        "pcap": None if not pcap_summary else {
            "path": pcap_summary.path,
            "matched_packets": pcap_summary.matched_packets,
            "payloads_extracted": pcap_summary.payloads_extracted,
        },
        "outcomes": result.outcome_counts,
        "anomalies": result.anomalies,
        "crash_files": [str(path) for path in result.crashes],
        "prompt_artifact": str(prompt_artifact) if prompt_artifact else None,
        "log_path": str(log_path),
    }
    summary_artifact = write_json_artifact(run_config.run_id, "run_summary", summary_payload)

    log_event(
        logger,
        "run_finished",
        total_sent=result.total_sent,
        anomalies=result.anomalies,
        outcome_counts=result.outcome_counts,
        crash_files=[str(path) for path in result.crashes],
        summary_artifact=str(summary_artifact),
    )

    print("\nFuzzing complete.")
    print(f"Run log: {log_path}")
    print(f"Run summary: {summary_artifact}")
    print(f"Payloads sent: {result.total_sent}")
    print(f"Anomalies detected: {result.anomalies}")
    if result.outcome_counts:
        print(f"Outcome counts: {result.outcome_counts}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nInterrupted by user.")
