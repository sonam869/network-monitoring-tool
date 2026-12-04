"""Tests for local network information discovery."""

import subprocess
from unittest.mock import Mock

from modules.network_info import (
    get_default_gateways,
    get_hostname,
    get_local_ip,
    parse_windows_gateway,
)


def test_get_hostname(monkeypatch):
    monkeypatch.setattr(
        "modules.network_info.socket.gethostname",
        lambda: "TEST-PC",
    )
    assert get_hostname() == "TEST-PC"


def test_get_local_ip(monkeypatch):
    mock_socket = Mock()
    mock_socket.getsockname.return_value = ("192.168.1.25", 12345)

    monkeypatch.setattr(
        "modules.network_info.socket.socket",
        lambda *args, **kwargs: mock_socket,
    )

    assert get_local_ip() == "192.168.1.25"
    mock_socket.close.assert_called_once()


def test_parse_windows_gateway():
    output = """
Windows IP Configuration

Ethernet adapter Ethernet:
   IPv4 Address. . . . . . . . . . . : 192.168.1.25
   Default Gateway . . . . . . . . . : 192.168.1.1
   Link-local IPv6 Address . . . . . : fe80::1234
   Default Gateway . . . . . . . . : fe80::1
"""

    gateways = parse_windows_gateway(output)

    assert "192.168.1.1" in gateways
    assert "fe80::1" in gateways


def test_get_windows_gateways(monkeypatch):
    mock_completed = subprocess.CompletedProcess(
        args=["ipconfig"],
        returncode=0,
        stdout="""
Ethernet adapter Ethernet:
   IPv4 Address. . . . . . . . . . . : 192.168.1.25
   Default Gateway . . . . . . . . . : 192.168.1.1
""",
        stderr="",
    )

    monkeypatch.setattr(
        "modules.network_info.platform.system",
        lambda: "Windows",
    )
    monkeypatch.setattr(
        "modules.network_info.subprocess.run",
        lambda *args, **kwargs: mock_completed,
    )

    assert get_default_gateways() == ["192.168.1.1"]