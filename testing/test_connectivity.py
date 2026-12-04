"""Tests for ping command construction and output parsing."""

import subprocess
from unittest.mock import Mock

import pytest

from modules.connectivity import (
    build_ping_command,
    check_connectivity,
    parse_ping_output,
)
from utils.validators import validate_host


def test_valid_ipv4_address():
    assert validate_host("127.0.0.1") == "127.0.0.1"


def test_invalid_ipv4_address():
    with pytest.raises(ValueError):
        validate_host("999.999.999.999")


def test_invalid_hostname():
    with pytest.raises(ValueError):
        validate_host("bad host name")


def test_build_windows_ping_command(monkeypatch):
    monkeypatch.setattr("modules.connectivity.platform.system", lambda: "Windows")

    command = build_ping_command("127.0.0.1", count=4, timeout_ms=1000)

    assert command == [
        "ping",
        "-n",
        "4",
        "-w",
        "1000",
        "127.0.0.1",
    ]


def test_parse_successful_ping_output():
    output = """
Pinging example.com [93.184.216.34] with 32 bytes of data:
Reply from 93.184.216.34: bytes=32 time=12ms TTL=57
Reply from 93.184.216.34: bytes=32 time=14ms TTL=57
Reply from 93.184.216.34: bytes=32 time=13ms TTL=57
Reply from 93.184.216.34: bytes=32 time=15ms TTL=57

Packets: Sent = 4, Received = 4, Lost = 0 (0% loss),
Approximate round trip times in milli-seconds:
Minimum = 12ms, Maximum = 15ms, Average = 13ms
"""

    result = parse_ping_output(output)

    assert result["status"] == "Online"
    assert result["packet_loss_percent"] == 0
    assert result["average_latency_ms"] == 13


def test_parse_unreachable_ping_output():
    output = """
Ping request could not find host invalid.example.
"""
    result = parse_ping_output(output)

    assert result["status"] == "Offline"
    assert result["packet_loss_percent"] is None
    assert result["average_latency_ms"] is None


def test_check_connectivity_mock_success(monkeypatch):
    mock_run = Mock(
        return_value=subprocess.CompletedProcess(
            args=["ping"],
            returncode=0,
            stdout="""
Packets: Sent = 4, Received = 4, Lost = 0 (0% loss),
Minimum = 10ms, Maximum = 20ms, Average = 15ms
""",
            stderr="",
        )
    )
    monkeypatch.setattr("modules.connectivity.subprocess.run", mock_run)

    result = check_connectivity("example.com", count=4, timeout_ms=1000)

    assert result["status"] == "Online"
    assert result["average_latency_ms"] == 15
    assert result["packet_loss_percent"] == 0


def test_check_connectivity_timeout(monkeypatch):
    def raise_timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired(cmd=["ping"], timeout=9)

    monkeypatch.setattr("modules.connectivity.subprocess.run", raise_timeout)

    result = check_connectivity("127.0.0.1")

    assert result["status"] == "Offline"
    assert result["packet_loss_percent"] == 100
    assert "timed out" in result["error"].lower()


def test_shell_is_never_used(monkeypatch):
    mock_run = Mock(
        return_value=subprocess.CompletedProcess(
            args=["ping"],
            returncode=1,
            stdout="",
            stderr="Destination host unreachable",
        )
    )
    monkeypatch.setattr("modules.connectivity.subprocess.run", mock_run)

    check_connectivity("127.0.0.1")

    _, kwargs = mock_run.call_args
    assert kwargs["shell"] is False