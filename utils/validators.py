"""Input-validation helpers for network diagnostics."""

from __future__ import annotations

import ipaddress
import re
from urllib.parse import urlparse


HOSTNAME_PATTERN = re.compile(
    r"^(?=.{1,253}$)"
    r"(?!-)"
    r"[a-zA-Z0-9-]{1,63}"
    r"(?:\.[a-zA-Z0-9-]{1,63})*"
    r"\.?$"
)


def validate_host(value: str) -> str:
    """Validate and normalize an IP address or domain name."""
    if not isinstance(value, str):
        raise ValueError("Host must be a string.")

    host = value.strip()

    if not host:
        raise ValueError("Host cannot be empty.")

    if len(host) > 253:
        raise ValueError("Host is too long.")

    try:
        return str(ipaddress.ip_address(host))
    except ValueError:
        pass
    if re.fullmatch(r"\d+(?:\.\d+){3}", host):
        ip_addr = ipaddress.ip_address(host)
        if not isinstance(ip_addr, ipaddress.IPv4Address):
            raise ValueError("Invalid IPv4 address.")
    if host.endswith("."):
        normalized = host[:-1]
    else:
        normalized = host

    if len(normalized) > 253:
        raise ValueError("Hostname is too long.")

    labels = normalized.split(".")
    if any(not label for label in labels):
        raise ValueError("Hostname contains an empty label.")

    for label in labels:
        if len(label) > 63:
            raise ValueError("A hostname label cannot exceed 63 characters.")
        if label.startswith("-") or label.endswith("-"):
            raise ValueError("Hostname labels cannot start or end with a hyphen.")
        if not re.fullmatch(r"[A-Za-z0-9-]+", label):
            raise ValueError("Hostname contains invalid characters.")

    if not HOSTNAME_PATTERN.fullmatch(host):
        raise ValueError("Invalid hostname format.")

    return normalized.lower()


def validate_port(port: int | str) -> int:
    """Validate a TCP port number."""
    try:
        value = int(port)
    except (TypeError, ValueError) as exc:
        raise ValueError("Port must be an integer.") from exc

    if value < 1 or value > 65535:
        raise ValueError("Port must be between 1 and 65535.")

    return value


def validate_url(value: str) -> str:
    """Validate an absolute HTTP or HTTPS URL."""
    if not isinstance(value, str):
        raise ValueError("URL must be a string.")

    url = value.strip()

    if not url:
        raise ValueError("URL cannot be empty.")

    parsed = urlparse(url)

    if parsed.scheme.lower() not in {"http", "https"}:
        raise ValueError("URL must begin with http:// or https://.")

    if not parsed.netloc:
        raise ValueError("URL must include a hostname.")

    # Validate the hostname portion rather than trusting the full URL.
    host = parsed.hostname
    if not host:
        raise ValueError("URL contains an invalid hostname.")

    validate_host(host)

    return url