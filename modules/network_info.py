"""Local network and system interface information."""

from __future__ import annotations

import ipaddress
import platform
import socket
import subprocess
from typing import Iterable


def get_hostname() -> str:
    """Return the local computer hostname."""
    try:
        return socket.gethostname()
    except OSError:
        return "Unknown"


def get_local_ip() -> str:
    """Return the IP used for an external route when possible."""
    sock: socket.socket | None = None

    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.settimeout(0.1)

        # This does not transmit a packet. It asks the OS routing system
        # which local interface would be used to reach this address.
        sock.connect(("8.8.8.8", 80))
        return sock.getsockname()[0]
    except OSError:
        try:
            return socket.gethostbyname(socket.gethostname())
        except socket.gaierror:
            return "127.0.0.1"
    finally:
        if sock is not None:
            sock.close()


def get_network_interfaces() -> list[dict]:
    """Return basic IPv4 and IPv6 interface information."""
    interfaces: dict[str, dict] = {}

    try:
        addresses = socket.getaddrinfo(
            socket.gethostname(),
            None,
            family=socket.AF_UNSPEC,
            type=socket.SOCK_STREAM,
        )
    except socket.gaierror:
        addresses = []

    for address in addresses:
        family, _type, _protocol, _canonical_name, sockaddr = address

        if family == socket.AF_INET:
            address_text = sockaddr[0]
            address_version = "IPv4"
        elif family == socket.AF_INET6:
            address_text = sockaddr[0].split("%", 1)[0]
            address_version = "IPv6"
        else:
            continue

        try:
            ipaddress.ip_address(address_text)
        except ValueError:
            continue

        interface_name = "Hostname Address"

        if interface_name not in interfaces:
            interfaces[interface_name] = {
                "interface": interface_name,
                "IPv4": [],
                "IPv6": [],
                "status": "Up",
            }

        interfaces[interface_name][address_version].append(address_text)

    for information in interfaces.values():
        information["IPv4"] = sorted(set(information["IPv4"]))
        information["IPv6"] = sorted(set(information["IPv6"]))

    return list(interfaces.values())


def parse_windows_gateway(output: str) -> list[str]:
    """Extract default gateway IPv4 and IPv6 values from ipconfig output."""
    gateways: list[str] = []
    lines = output.splitlines()

    for line in lines:
        stripped = line.strip()

        if not stripped.startswith("Default Gateway"):
            continue

        gateway_text = stripped.split(":", 1)[-1].strip()

        if not gateway_text:
            continue

        for candidate in gateway_text.replace(",", " ").split():
            candidate = candidate.rstrip(".")

            try:
                ipaddress.ip_address(candidate)
            except ValueError:
                continue

            if candidate not in gateways:
                gateways.append(candidate)

    return gateways


def get_default_gateways() -> list[str]:
    """Get default gateways using a fixed operating-system command."""
    if platform.system().lower() != "windows":
        return []

    try:
        completed = subprocess.run(
            ["ipconfig"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
            shell=False,
            encoding="utf-8",
            errors="replace",
        )
    except (OSError, subprocess.TimeoutExpired):
        return []

    return parse_windows_gateway(completed.stdout or "")