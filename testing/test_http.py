"""Mocked tests for HTTP and HTTPS website checking."""

from unittest.mock import Mock

import pytest
import requests

from modules.http_checker import check_http
from utils.validators import validate_url


def test_valid_http_url():
    assert validate_url("http://example.com") == "http://example.com"


def test_valid_https_url():
    assert validate_url("https://example.com/path") == (
        "https://example.com/path"
    )


def test_invalid_url_missing_scheme():
    with pytest.raises(ValueError):
        validate_url("example.com")


def test_http_200(monkeypatch):
    response = Mock()
    response.status_code = 200
    response.reason = "OK"
    response.url = "https://example.com/"
    response.headers = {"Content-Type": "text/html"}

    monkeypatch.setattr(
        "modules.http_checker.requests.request",
        lambda *args, **kwargs: response,
    )

    result = check_http("https://example.com")

    assert result["success"] is True
    assert result["status_code"] == 200
    assert result["response_time_ms"] >= 0


def test_http_404(monkeypatch):
    response = Mock()
    response.status_code = 404
    response.reason = "Not Found"
    response.url = "https://example.com/missing"
    response.headers = {}

    monkeypatch.setattr(
        "modules.http_checker.requests.request",
        lambda *args, **kwargs: response,
    )

    result = check_http("https://example.com/missing")

    assert result["success"] is False
    assert result["status_code"] == 404
    assert result["reason"] == "Not Found"


def test_http_head_method(monkeypatch):
    mock_request = Mock(
        return_value=Mock(
            status_code=200,
            reason="OK",
            url="https://example.com",
            headers={"Content-Type": "text/html"},
        )
    )
    monkeypatch.setattr(
        "modules.http_checker.requests.request",
        mock_request,
    )

    result = check_http(
        "https://example.com",
        method="HEAD",
        timeout=3.0,
    )

    assert result["method"] == "HEAD"
    _, kwargs = mock_request.call_args
    assert kwargs["method"] == "HEAD"
    assert kwargs["timeout"] == 3.0


def test_connection_timeout(monkeypatch):
    def raise_timeout(*args, **kwargs):
        raise requests.exceptions.Timeout()

    monkeypatch.setattr(
        "modules.http_checker.requests.request",
        raise_timeout,
    )

    result = check_http("https://example.com")

    assert result["success"] is False
    assert "timed out" in result["error"].lower()


def test_connection_error(monkeypatch):
    def raise_connection_error(*args, **kwargs):
        raise requests.exceptions.ConnectionError("Connection refused")

    monkeypatch.setattr(
        "modules.http_checker.requests.request",
        raise_connection_error,
    )

    result = check_http("https://example.com")

    assert result["success"] is False
    assert "Connection error" in result["error"]


def test_ssl_error(monkeypatch):
    def raise_ssl_error(*args, **kwargs):
        raise requests.exceptions.SSLError("Certificate verify failed")

    monkeypatch.setattr(
        "modules.http_checker.requests.request",
        raise_ssl_error,
    )

    result = check_http("https://example.com")

    assert result["success"] is False
    assert "SSL certificate error" in result["error"]


def test_unsupported_method():
    with pytest.raises(ValueError):
        check_http("https://example.com", method="POST")