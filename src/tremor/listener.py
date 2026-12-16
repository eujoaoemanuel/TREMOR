"""Real-time listener for the P2PQuake WebSocket feed.

Yields decoded JSON messages as they arrive, reconnecting forever with
exponential backoff. The feed can deliver the same message twice (see the
P2PQuake spec), so duplicates are dropped by id.
"""

from __future__ import annotations

import asyncio
import json
import logging
from collections import deque
from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import websockets

from .config import LIVE_WS

log = logging.getLogger("tremor.listener")


@dataclass(slots=True)
class FeedStatus:
    """What /status reports. Updated by :func:`stream` as it runs."""

    connected: bool = False
    last_message_at: datetime | None = None
    reconnects: int = 0


async def stream(url: str = LIVE_WS, status: FeedStatus | None = None) -> AsyncIterator[dict[str, Any]]:
    status = status or FeedStatus()
    seen: deque[str] = deque(maxlen=1024)
    backoff = 1.0

    while True:
        try:
            async with websockets.connect(url, ping_interval=30, ping_timeout=20) as ws:
                log.info("connected to %s", url)
                status.connected, backoff = True, 1.0
                async for raw in ws:
                    try:
                        msg = json.loads(raw)
                    except json.JSONDecodeError:
                        log.warning("undecodable frame, skipped")
                        continue
                    mid = str(msg.get("id") or msg.get("_id") or "")
                    if mid and mid in seen:
                        continue
                    if mid:
                        seen.append(mid)
                    status.last_message_at = datetime.now(UTC)
                    yield msg
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001 - the listener must outlive any error
            status.connected = False
            status.reconnects += 1
            log.warning("feed lost (%s: %s); retrying in %.0fs", type(exc).__name__, exc, backoff)
            await asyncio.sleep(backoff)
            backoff = min(backoff * 2, 60.0)
        else:
            status.connected = False
