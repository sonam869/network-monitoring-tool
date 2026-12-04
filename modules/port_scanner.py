"""Safe, authorized TCP port checks using the socket module."""

from __future__ import annotations

import socket
from typing import Iterable

from utils.validators import validate_host, validate_port


# Only these ports may be scanned.
ALLOWED_PORTS = (22, 53, 80, 443, 8080)

# Used only for display purposes.
COMMON_SERVICES = {
    20: "FTP data",
    21: "FTP",
    22: "SSH",
    25: "SMTP",
    53: "DNS",
    80: "HTTP",
    110: "POP3",
    143: "IMAP",
    443: "HTTPS",
    465: "SMTPS",
    587: "SMTP submission",
    993: "IMAPS",
    995: "POP3S",
    3306: "MySQL",
    3389: "RDP",
    5432: "PostgreSQL",
    8080: "HTTP alternate",
    8443: "HTTPS alternate",
}


def get_service_name(port: int) -> str:
    """Return a common service name or a generic TCP service label."""
    try:
        return socket.getservbyport(port, "tcp")
    except (OSError, socket.error):
        return COMMON_SERVICES.get(port, "Unknown")


def validate_scan_ports(
    ports: Iterable[int | str],
) -> list[int]:
    """Validate requested ports and restrict them to the allowed list."""
    values: list[int] = []

    for raw_port in ports:
        port = validate_port(raw_port)

        if port not in ALLOWED_PORTS:
            raise ValueError(
                f"Port {port} is not in the authorized scan list: "
                f"{', '.join(map(str, ALLOWED_PORTS))}"
            )

        if port not in values:
            values.append(port)

    if not values:
        raise ValueError("Select at least one port.")

    return values


def check_tcp_port(
    host: str,
    port: int,
    timeout: float = 1.5,
) -> dict:
    """Check one authorized TCP port."""
    normalized_host = validate_host(host)
    normalized_port = validate_port(port)

    if normalized_port not in ALLOWED_PORTS:
        raise ValueError(f"Port {normalized_port} is not allowed.")

    if timeout < 0.1 or timeout > 10:
        raise ValueError("Timeout must be between 0.1 and 10 seconds.")

    sock: socket.socket | None = None

    try:
        sock = socket.socket(
            socket.AF_INET,
            socket.SOCK_STREAM,
        )
        sock.settimeout(timeout)

        try:
            result = sock.connect_ex((normalized_host, normalized_port))
        except socket.gaierror:
            return {
                "host": normalized_host,
                "port": normalized_port,
                "service": get_service_name(normalized_port),
                "status": "Unknown",
                "status_detail": "Hostname or IP address could not be resolved.",
                "error": "Address resolution failed.",
            }
        except socket.timeout:
            return {
                "host": normalized_host,
                "port": normalized_port,
                "service": get_service_name(normalized_port),
                "status": "Filtered/Unknown",
                "status_detail": "Connection timed out.",
                "error": "Connection timed out.",
            }
        except OSError as exc:
            return {
                "host": normalized_host,
                "port": normalized_port,
                "service": get_service_name(normalized_port),
                "status": "Unknown",
                "status_detail": "Socket operation failed.",
                "error": str(exc),
            }

        if result == 0:
            status = "Open"
            detail = "TCP connection established."
            error = None
        elif result in {111, 61, 10061}:
            status = "Closed"
            detail = "TCP connection refused."
            error = None
        else:
            status = "Filtered/Unknown"
            detail = f"Socket returned connection code {result}."
            error = f"Connection code {result}."

        return {
            "host": normalized_host,
            "port": normalized_port,
            "service": get_service_name(normalized_port),
            "status": status,
            "status_detail": detail,
            "error": error,
        }

    finally:
        if sock is not None:
            try:
                sock.close()
            except OSError:
                pass


def scan_ports(
    host: str,
    ports: Iterable[int | str],
    timeout: float = 1.5,
) -> list[dict]:
    """Check a list of approved TCP ports on one host."""
    normalized_host = validate_host(host)
    normalized_ports = validate_scan_ports(ports)

    results: list[dict] = []

    for port in normalized_ports:
        results.append(
            check_tcp_port(
                host=normalized_host,
                port=port,
                timeout=timeout,
            )
        )

    return results