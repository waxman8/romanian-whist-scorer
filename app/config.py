"""Settings, read from environment variables."""

from __future__ import annotations

import os
import socket
from dataclasses import dataclass

LOOPBACK_HOSTS = ("127.0.0.1", "localhost", "::1")


@dataclass(frozen=True)
class Settings:
    host: str = os.getenv("WHIST_HOST", "127.0.0.1")
    # 8001 lets this app run next to the darts scorer, which uses 8000.
    port: int = int(os.getenv("WHIST_PORT", "8001"))


settings = Settings()


def lan_address() -> str | None:
    """This computer's address on the local network, or None when it is offline."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        try:
            # Connecting a UDP socket sends nothing. It only makes the system pick a network interface.
            probe.connect(("192.0.2.1", 80))
            return probe.getsockname()[0]
        except OSError:
            return None


def tv_url(current: Settings = settings) -> str | None:
    """The address to open on the TV, or None when other devices cannot reach the app."""
    if current.host in LOOPBACK_HOSTS:
        return None
    address = lan_address() if current.host == "0.0.0.0" else current.host
    return f"http://{address}:{current.port}/tv" if address else None
