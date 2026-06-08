"""PCAP parsing helpers for harvesting payload seeds from real traffic."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class PcapCaptureSummary:
    """Summary of payloads extracted from a packet capture."""

    path: str
    matched_packets: int
    payloads_extracted: int
    transport: str
    target_host: str
    target_port: int


def load_pcap_payloads(
    path: str,
    *,
    target_host: str,
    target_port: int,
    transport: str,
) -> tuple[list[bytes], PcapCaptureSummary]:
    """Load application payloads from packets matching the selected flow."""
    capture_path = Path(path).expanduser()
    if not capture_path.exists():
        raise FileNotFoundError(f"PCAP file was not found: {capture_path}")

    try:
        from scapy.all import IP, IPv6, Raw, TCP, UDP, rdpcap
    except ImportError as exc:
        raise RuntimeError(
            "PCAP support requires scapy. Install it with 'pip install scapy' or use the updated requirements.txt."
        ) from exc

    packets = rdpcap(str(capture_path))
    target_transport = transport.upper()
    transport_layer = TCP if target_transport == "TCP" else UDP
    payloads: list[bytes] = []
    seen: set[bytes] = set()
    matched_packets = 0

    for packet in packets:
        if transport_layer not in packet or Raw not in packet:
            continue

        layer = packet[transport_layer]
        src_host = None
        dst_host = None
        if IP in packet:
            src_host = packet[IP].src
            dst_host = packet[IP].dst
        elif IPv6 in packet:
            src_host = packet[IPv6].src
            dst_host = packet[IPv6].dst

        if layer.sport != target_port and layer.dport != target_port:
            continue
        if target_host and target_host not in {src_host, dst_host}:
            continue

        payload = bytes(packet[Raw].load)
        if not payload:
            continue

        matched_packets += 1
        if payload in seen:
            continue
        seen.add(payload)
        payloads.append(payload)

    summary = PcapCaptureSummary(
        path=str(capture_path),
        matched_packets=matched_packets,
        payloads_extracted=len(payloads),
        transport=target_transport,
        target_host=target_host,
        target_port=target_port,
    )
    return payloads, summary
