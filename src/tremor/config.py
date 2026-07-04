"""Runtime configuration, loaded from environment variables (or a .env file)."""

from __future__ import annotations

import os
from dataclasses import dataclass

try:  # optional: load a local .env during development
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # pragma: no cover
    pass


@dataclass(slots=True)
class Config:
    token: str
    alert_channel_id: int
    # Only push alerts at or above this JMA intensity (maxScale code). 30 = 震度3.
    min_scale: int = 30
    # Also relay Earthquake Early Warnings (EEW), which can be noisy.
    relay_eew: bool = True

    @classmethod
    def from_env(cls) -> "Config":
        token = os.environ.get("DISCORD_TOKEN", "").strip()
        channel = os.environ.get("ALERT_CHANNEL_ID", "").strip()
        if not token:
            raise RuntimeError("DISCORD_TOKEN is not set. See .env.example.")
        if not channel.isdigit():
            raise RuntimeError("ALERT_CHANNEL_ID must be a numeric channel id.")
        return cls(
            token=token,
            alert_channel_id=int(channel),
            min_scale=int(os.environ.get("MIN_SCALE", "30")),
            relay_eew=os.environ.get("RELAY_EEW", "true").lower() == "true",
        )
