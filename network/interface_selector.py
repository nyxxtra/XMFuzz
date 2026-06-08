"""Network interface discovery and selection helpers."""

from __future__ import annotations

from dataclasses import dataclass

import netifaces


@dataclass(slots=True)
class InterfaceInfo:
    """Simplified view of a local network interface."""

    name: str
    ipv4: str | None


def list_interfaces() -> list[InterfaceInfo]:
    """Return available interfaces and their primary IPv4 address if present."""
    interfaces: list[InterfaceInfo] = []
    for name in netifaces.interfaces():
        addresses = netifaces.ifaddresses(name)
        ipv4_info = addresses.get(netifaces.AF_INET, [])
        ipv4 = ipv4_info[0].get("addr") if ipv4_info else None
        interfaces.append(InterfaceInfo(name=name, ipv4=ipv4))
    return interfaces


def prompt_for_interface() -> InterfaceInfo:
    """Show interfaces and prompt the user to pick one."""
    interfaces = list_interfaces()
    if not interfaces:
        raise RuntimeError("No network interfaces were discovered on this system.")

    print("\nAvailable interfaces:")
    for index, interface in enumerate(interfaces, start=1):
        suffix = f" ({interface.ipv4})" if interface.ipv4 else " (no IPv4)"
        print(f"{index}. {interface.name}{suffix}")

    while True:
        raw_value = input("\nSelect interface to fuzz: ").strip()
        if raw_value.isdigit():
            selected_index = int(raw_value) - 1
            if 0 <= selected_index < len(interfaces):
                return interfaces[selected_index]
        print("Invalid selection. Please enter one of the listed numbers.")
