"""Tests for safe TCP port checking."""

from unittest.mock import Mock

import pytest

from modules.port_scanner import (
    ALLOWED_PORTS,
    check_tcp_port,
    scan_ports,
    validate_scan_ports,
)


def test_allowed_port_list_is_limited():
    assert 80 in ALLOWED_PORTS
    assert 443 in ALLOWED_PORTS
    assert len(ALLOWED_PORTS) <= 10


def test_validate_scan_ports():
    assert validate_scan_ports([80, "443", 80]) == [80, 443]


def test_reject_disallowed_port():
    with pytest.raises(ValueError):
        validate_scan_ports([25])


def test_reject_empty_port_list():
    with pytest.raises(ValueError):
        validate_scan_ports([])


def test_check_open_port(monkeypatch):
    mock_socket = Mock()
    mock_socket.connect_ex.return_value = 0
    monkeypatch.setattr(
        "modules.port_scanner.socket.socket",
        lambda *args, **kwargs: mock_socket,
    )

    result = check_tcp_port("127.0.0.1", 80)

    assert result["status"] == "Open"
    assert result["port"] == 80
    mock_socket.close.assert_called_once()


def test_check_closed_port(monkeypatch):
    mock_socket = Mock()
    mock_socket.connect_ex.return_value = 111
    monkeypatch.setattr(
        "modules.port_scanner.socket.socket",
        lambda *args, **kwargs: mock_socket,
    )

    result = check_tcp_port("127.0.0.1", 80)

    assert result["status"] == "Closed"


def test_check_filtered_port(monkeypatch):
    mock_socket = Mock()
    mock_socket.connect_ex.side_effect = TimeoutError()

    monkeypatch.setattr(
        "modules.port_scanner.socket.socket",
        lambda *args, **kwargs: mock_socket,
    )

    result = check_tcp_port("127.0.0.1", 80)

    assert result["status"] == "Filtered/Unknown"


def test_check_timeout(monkeypatch):
    mock_socket = Mock()
    mock_socket.connect_ex.side_effect = TimeoutError()

    monkeypatch.setattr(
        "modules.port_scanner.socket.socket",
        lambda *args, **kwargs: mock_socket,
    )

    result = check_tcp_port("127.0.0.1", 80, timeout=1.0)

    assert "timed out" in result["status_detail"].lower()


def test_scan_ports(monkeypatch):
    monkeypatch.setattr(
        "modules.port_scanner.check_tcp_port",
        lambda host, port, timeout: {
            "host": host,
            "port": port,
            "service": "Test",
            "status": "Open",
            "status_detail": "TCP connection established.",
            "error": None,
        },
    )

    results = scan_ports(
        "127.0.0.1",
        [80, 443],
        timeout=1.0,
    )

    assert len(results) == 2
    assert [result["port"] for result in results] == [80, 443]


def test_reject_disallowed_port_at_check():
    with pytest.raises(ValueError):
        check_tcp_port("127.0.0.1", 25)