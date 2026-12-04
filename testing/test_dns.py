"""Tests for DNS lookup behavior."""

from unittest.mock import Mock

import dns.exception
import dns.resolver
import pytest

from modules.dns_lookup import lookup_dns, resolve_records
from utils.validators import validate_host


def test_valid_domain():
    assert validate_host("example.com") == "example.com"


def test_invalid_domain():
    with pytest.raises(ValueError):
        validate_host("bad domain name")


def test_resolve_ipv4_records(monkeypatch):
    mock_answer = [
        Mock(to_text=lambda: "93.184.216.34"),
    ]

    mock_resolver = Mock()
    mock_resolver.resolve.return_value = mock_answer

    mock_resolver_factory = Mock(return_value=mock_resolver)
    monkeypatch.setattr(
        "modules.dns_lookup.dns.resolver.Resolver",
        mock_resolver_factory,
    )

    records = resolve_records("example.com", "A")

    assert records == ["93.184.216.34"]
    mock_resolver.resolve.assert_called_once_with("example.com", "A")
    assert mock_resolver.timeout == 3.0
    assert mock_resolver.lifetime == 5.0


def test_resolve_mx_records(monkeypatch):
    mock_record = Mock()
    mock_record.preference = 10
    mock_record.exchange = Mock(to_text=lambda *args: "mail.example.com.")

    mock_resolver = Mock()
    mock_resolver.resolve.return_value = [mock_record]

    monkeypatch.setattr(
        "modules.dns_lookup.dns.resolver.Resolver",
        lambda: mock_resolver,
    )

    records = resolve_records("example.com", "MX")

    assert records == ["10 mail.example.com."]
    mock_resolver.resolve.assert_called_once_with("example.com", "MX")


def test_lookup_dns_handles_nxdomain(monkeypatch):
    def raise_nxdomain(*args, **kwargs):
        raise dns.resolver.NXDOMAIN()

    mock_resolver = Mock()
    mock_resolver.resolve.side_effect = raise_nxdomain

    monkeypatch.setattr(
        "modules.dns_lookup.dns.resolver.Resolver",
        lambda: mock_resolver,
    )

    result = lookup_dns("does-not-exist.example")

    assert result["A"] == []
    assert result["AAAA"] == []
    assert "NXDOMAIN" in result["errors"]["A"]


def test_lookup_dns_handles_timeout(monkeypatch):
    def raise_timeout(*args, **kwargs):
        raise dns.exception.Timeout()

    mock_resolver = Mock()
    mock_resolver.resolve.side_effect = raise_timeout

    monkeypatch.setattr(
        "modules.dns_lookup.dns.resolver.Resolver",
        lambda: mock_resolver,
    )

    result = lookup_dns("example.com", timeout=1.0, lifetime=2.0)

    assert result["A"] == []
    assert "timed out" in result["errors"]["A"].lower()


def test_lookup_dns_handles_no_answer(monkeypatch):
    mock_resolver = Mock()
    mock_resolver.resolve.side_effect = dns.resolver.NoAnswer()

    monkeypatch.setattr(
        "modules.dns_lookup.dns.resolver.Resolver",
        lambda: mock_resolver,
    )

    result = lookup_dns("example.com")

    assert result["A"] == []
    assert "No A record" in result["errors"]["A"]


def test_lookup_dns_returns_supported_records(monkeypatch):
    mock_resolver = Mock()

    def resolve(_domain, record_type):
        data = {
            "A": ["93.184.216.34"],
            "AAAA": ["2606:2800:220:1:248:1893:25c8:1946"],
            "MX": [],
            "NS": ["a.iana-servers.net."],
        }

        if record_type == "MX":
            raise dns.resolver.NoAnswer()
        if record_type == "A":
            mock_answer = [Mock(to_text=lambda: data["A"][0])]
            return mock_answer
        if record_type == "AAAA":
            mock_answer = [Mock(to_text=lambda: data["AAAA"][0])]
            return mock_answer

        mock_answer = [Mock(to_text=lambda value=None: data["NS"][0])]
        return mock_answer

    mock_resolver.resolve.side_effect = resolve

    monkeypatch.setattr(
        "modules.dns_lookup.dns.resolver.Resolver",
        lambda: mock_resolver,
    )

    result = lookup_dns("example.com")

    assert result["A"] == ["93.184.216.34"]
    assert result["AAAA"] == ["2606:2800:220:1:248:1893:25c8:1946"]
    assert result["NS"] == ["a.iana-servers.net."]
    assert "MX" in result["errors"]