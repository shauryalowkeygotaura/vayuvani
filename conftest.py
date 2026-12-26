"""Every test runs with the public site and state folders redirected, and with no internet."""

import socket

import pytest

SITE = ("feed", "now", "share", "today", "voice")


@pytest.fixture(autouse=True)
def _isolated(tmp_path, monkeypatch):
    # CI runs tests just before it publishes public/: a test that writes there would go live.
    for m in SITE:
        monkeypatch.setattr(f"attribution.publish.{m}.PUBLIC_DIR", str(tmp_path / "public"))
    monkeypatch.setattr("attribution.run.STATE_DIR", str(tmp_path))

    connect = socket.socket.connect

    def local_only(self, address):
        if isinstance(address, tuple) and address[0] not in ("127.0.0.1", "::1", "localhost"):
            raise OSError(f"tests must not use the network: {address}")
        return connect(self, address)

    monkeypatch.setattr(socket.socket, "connect", local_only)
