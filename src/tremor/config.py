"""Runtime configuration, read from environment variables (or a local ``.env``)."""

from __future__ import annotations

import os
from dataclasses import dataclass

from .constants import scale_from_label

try:  # optional: load a local .env during development
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # pragma: no cover
    pass

LIVE_WS = "wss://api.p2pquake.net/v2/ws"
SANDBOX_WS = "wss://api-realtime-sandbox.p2pquake.net/v2/ws"


class ConfigError(RuntimeError):
    """Raised with a message meant to be read by a person, not a stack trace."""


def _bool(value: str | None, default: bool) -> bool:
    if value is None or value.strip() == "":
        return default
    return value.strip().lower() in {"1", "true", "yes", "on", "sim"}


def _min_scale(raw: str | None) -> int:
    raw = (raw or "30").strip()
    if raw.isdigit() and int(raw) >= 10:          # already a JMA code: 30, 45, 55…
        return int(raw)
    code = scale_from_label(raw)                   # or what a person types: 3, 5-, 5弱…
    if code is None:
        raise ConfigError(
            f"MIN_SCALE={raw!r} isn't a shindo level. Use 1–7 with - or + for 5 and 6 "
            "(e.g. 3, 5-, 6+), or a JMA code like 30 or 45."
        )
    return code


def _lang(raw: str | None) -> str:
    lang = (raw or "en").strip().lower()[:2]
    if lang not in ("en", "pt"):
        raise ConfigError(f"ALERT_LANG={raw!r}: use en (English) or pt (português).")
    return lang


@dataclass(slots=True)
class Config:
    token: str
    alert_channel_id: int
    min_scale: int = 30            # only alert at or above this intensity (30 = 震度3)
    relay_eew: bool = True         # earthquake early warnings (緊急地震速報)
    dashboard_url: str = ""        # where /map points; empty hides the link
    ws_url: str = LIVE_WS          # set TREMOR_SANDBOX=true to rehearse with test data
    lang: str = "en"               # alert language: en | pt

    @classmethod
    def from_env(cls) -> Config:
        token = os.environ.get("DISCORD_TOKEN", "").strip()
        channel = os.environ.get("ALERT_CHANNEL_ID", "").strip()
        if not token or token == "your-bot-token-here":
            raise ConfigError("DISCORD_TOKEN is empty. Paste your bot token into .env.")
        if not channel.isdigit():
            raise ConfigError(
                "ALERT_CHANNEL_ID must be the numeric channel id "
                "(Developer Mode → right-click the channel → Copy Channel ID)."
            )
        sandbox = _bool(os.environ.get("TREMOR_SANDBOX"), False)
        return cls(
            token=token,
            alert_channel_id=int(channel),
            min_scale=_min_scale(os.environ.get("MIN_SCALE")),
            relay_eew=_bool(os.environ.get("RELAY_EEW"), True),
            dashboard_url=os.environ.get("DASHBOARD_URL", "").strip(),
            ws_url=SANDBOX_WS if sandbox else LIVE_WS,
            lang=_lang(os.environ.get("ALERT_LANG")),
        )
