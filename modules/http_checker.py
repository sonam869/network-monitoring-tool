"""HTTP and HTTPS website checking."""

from __future__ import annotations

import time

import requests

from utils.validators import validate_url


def check_http(
    url: str,
    method: str = "GET",
    timeout: float = 5.0,
) -> dict:
    """Request a URL and return normalized HTTP diagnostic information."""
    normalized_url = validate_url(url)
    normalized_method = method.upper().strip()

    if normalized_method not in {"GET", "HEAD"}:
        raise ValueError("Method must be GET or HEAD.")

    if timeout < 0.5 or timeout > 30:
        raise ValueError("Timeout must be between 0.5 and 30 seconds.")

    headers = {
        "User-Agent": "Network-Monitoring-Diagnostic-Tool/1.0",
        "Accept": "*/*",
    }

    started = time.perf_counter()

    try:
        response = requests.request(
            method=normalized_method,
            url=normalized_url,
            headers=headers,
            timeout=timeout,
            allow_redirects=True,
            verify=True,
        )
        elapsed_seconds = time.perf_counter() - started

        return {
            "url": normalized_url,
            "method": normalized_method,
            "status_code": response.status_code,
            "reason": response.reason,
            "response_time_ms": round(elapsed_seconds * 1000, 2),
            "final_url": response.url,
            "headers": dict(response.headers),
            "success": 200 <= response.status_code < 400,
            "error": None,
        }

    except requests.exceptions.SSLError as exc:
        return {
            "url": normalized_url,
            "method": normalized_method,
            "status_code": None,
            "reason": None,
            "response_time_ms": None,
            "final_url": None,
            "headers": {},
            "success": False,
            "error": f"SSL certificate error: {exc}",
        }

    except requests.exceptions.Timeout:
        return {
            "url": normalized_url,
            "method": normalized_method,
            "status_code": None,
            "reason": None,
            "response_time_ms": None,
            "final_url": None,
            "headers": {},
            "success": False,
            "error": "Request timed out.",
        }

    except requests.exceptions.ConnectionError as exc:
        return {
            "url": normalized_url,
            "method": normalized_method,
            "status_code": None,
            "reason": None,
            "response_time_ms": None,
            "final_url": None,
            "headers": {},
            "success": False,
            "error": f"Connection error: {exc}",
        }

    except requests.exceptions.RequestException as exc:
        return {
            "url": normalized_url,
            "method": normalized_method,
            "status_code": None,
            "reason": None,
            "response_time_ms": None,
            "final_url": None,
            "headers": {},
            "success": False,
            "error": f"HTTP request failed: {exc}",
        }