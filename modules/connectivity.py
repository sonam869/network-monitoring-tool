"""ICMP ping connectivity checks using Windows or POSIX ping commands."""

from __future__ import annotations

import platform
import re
import subprocess
from typing import Optional

from utils.validators import validate_host


_PACKET_LOSS_PATTERNS = (
    re.compile(r"(\d+(?:\.\d+)?)%\s*(?:loss|packet loss)", re.IGNORECASE),
    re.compile(r"Lost\s*=\s*\d+\s*\([^)]*(\d+(?:\.\d+)?)%\s*loss", re.IGNORECASE),
)

_AVERAGE_PATTERNS = (
    re.compile(
        r"(?:Average|Avg)\s*[=:]?\s*(\d+(?:[.,]\d+)?)\s*ms",
        re.IGNORECASE,
    ),
    re.compile(
        r"(?:Average|avg)[^0-9]*(\d+(?:[.,]\d+)?)\s*ms",
        re.IGNORECASE,
    ),
)


def build_ping_command(host: str, count: int = 4, timeout_ms: int = 1000) -> list[str]:
    """Build an operating-system-specific ping command without a shell."""
    host = validate_host(host)

    if count < 1 or count > 10:
        raise ValueError("Ping count must be between 1 and 10.")
    if timeout_ms < 100 or timeout_ms > 10000:
        raise ValueError("Timeout must be between 100 and 10,000 milliseconds.")

    system = platform.system().lower()

    if system == "windows":
        return ["ping", "-n", str(count), "-w", str(timeout_ms), host]

    if system in {"linux", "darwin"}:
        timeout_seconds = max(1, (timeout_ms + 999) // 1000)
        return ["ping", "-c", str(count), "-W", str(timeout_seconds), host]

    raise RuntimeError(f"Unsupported operating system: {platform.system()}")


def _parse_packet_loss(output: str) -> Optional[float]:
    """Extract packet loss as a percentage."""
    for pattern in _PACKET_LOSS_PATTERNS:
        match = pattern.search(output)
        if match:
            try:
                return float(match.group(1).replace(",", "."))
            except ValueError:
                continue
    return None


def _parse_average_latency(output: str) -> Optional[float]:
    """Extract average latency in milliseconds."""
    for pattern in _AVERAGE_PATTERNS:
        match = pattern.search(output)
        if match:
            try:
                return float(match.group(1).replace(",", "."))
            except ValueError:
                continue
    return None


def parse_ping_output(output: str) -> dict:
    """Convert ping command output into structured information."""
    packet_loss = _parse_packet_loss(output)
    average_latency = _parse_average_latency(output)
    online = average_latency is not None or (
        packet_loss is not None and packet_loss < 100
    )

    return {
        "status": "Online" if online else "Offline",
        "packet_loss_percent": packet_loss,
        "average_latency_ms": average_latency,
    }


def check_connectivity(
    host: str,
    count: int = 4,
    timeout_ms: int = 1000,
) -> dict:
    """Ping a validated host and return normalized diagnostic information."""
    host = validate_host(host)

    command = build_ping_command(
        host=host,
        count=count,
        timeout_ms=timeout_ms,
    )

    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=(timeout_ms * count / 1000) + 5,
            check=False,
            shell=False,
            encoding="utf-8",
            errors="replace",
        )
    except subprocess.TimeoutExpired:
        return {
            "host": host,
            "status": "Offline",
            "packet_loss_percent": 100.0,
            "average_latency_ms": None,
            "error": "Ping operation timed out.",
            "raw_output": "",
        }
    except OSError as exc:
        return {
            "host": host,
            "status": "Offline",
            "packet_loss_percent": None,
            "average_latency_ms": None,
            "error": f"Unable to execute ping: {exc}",
            "raw_output": "",
        }

    output = "\n".join(
        part for part in (completed.stdout or "", completed.stderr or "") if part
    )
    result = parse_ping_output(output)
    result.update(
        {
            "host": host,
            "error": None if result["status"] == "Online" else "Host is unreachable.",
            "raw_output": output,
        }
    )
    return result