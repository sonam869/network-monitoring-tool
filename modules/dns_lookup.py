"""DNS lookup functionality using dnspython."""

from __future__ import annotations

import dns.exception
import dns.resolver

from utils.validators import validate_host


SUPPORTED_RECORD_TYPES = ("A", "AAAA", "MX", "NS")


def resolve_records(
    domain: str,
    record_type: str,
    timeout: float = 3.0,
    lifetime: float = 5.0,
) -> list[str]:
    """Resolve one DNS record type for a domain."""
    normalized_domain = validate_host(domain)

    record_type = record_type.upper().strip()
    if record_type not in SUPPORTED_RECORD_TYPES:
        raise ValueError(
            f"Unsupported DNS record type. "
            f"Choose one of: {', '.join(SUPPORTED_RECORD_TYPES)}."
        )

    resolver = dns.resolver.Resolver()
    resolver.timeout = timeout
    resolver.lifetime = lifetime

    answers = resolver.resolve(normalized_domain, record_type)
    values: list[str] = []

    if record_type == "MX":
        for answer in answers:
            values.append(
                f"{int(answer.preference)} {answer.exchange.to_text()}"
            )
    elif record_type == "NS":
        for answer in answers:
            values.append(answer.to_text())
    else:
        for answer in answers:
            values.append(answer.to_text())

    return sorted(set(values))


def lookup_dns(
    domain: str,
    timeout: float = 3.0,
    lifetime: float = 5.0,
) -> dict:
    """Look up A, AAAA, MX, and NS records for a domain."""
    normalized_domain = validate_host(domain)

    result = {
        "domain": normalized_domain,
        "A": [],
        "AAAA": [],
        "MX": [],
        "NS": [],
        "errors": {},
    }

    for record_type in SUPPORTED_RECORD_TYPES:
        try:
            result[record_type] = resolve_records(
                normalized_domain,
                record_type,
                timeout=timeout,
                lifetime=lifetime,
            )
        except dns.resolver.NXDOMAIN:
            result["errors"][record_type] = (
                "Domain name does not exist (NXDOMAIN)."
            )
        except dns.resolver.NoNameservers:
            result["errors"][record_type] = (
                "No responsive DNS nameservers were available."
            )
        except dns.resolver.NoAnswer:
            result["errors"][record_type] = (
                f"No {record_type} record was found."
            )
        except dns.exception.Timeout:
            result["errors"][record_type] = "DNS lookup timed out."
        except dns.exception.DNSException:
            result["errors"][record_type] = (
                f"DNS lookup failed for the {record_type} record."
            )

    return result