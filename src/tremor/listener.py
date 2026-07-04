"""Real-time listener for the P2PQuake WebSocket feed.

Yields raw JSON messages as they arrive. Handles reconnection with exponential
backoff and drops duplicate messages (the feed may deliver the same ``id`` more
than once, as noted in the P2PQuake spec).
"""

from __future__ import annotations

import asyncio
import json
import logging
from collections import deque
from collections.abc import AsyncIterator
from typing import Any

import websockets

log = logging.getLogger("tremor.listener")

WS_URL = "wss://api.p2pquake.net/v2/ws"


async def stream(url: str = WS_URL) -> AsyncIterator[dict[str, Any]]:
    """Async-iterate over feed messages, reconnecting forever on failure."""
    seen: deque[str] = deque(maxlen=512)
    backoff = 1.0

    while True:
        try:
            async with websockets.connect(url, ping_interval=30, ping_timeout=20) as ws:
                log.info("connected to P2PQuake WebSocket")
                backoff = 1.0  # reset after a successful connect
                async for raw in ws:
                    try:
                        msg = json.loads(raw)
                    except json.JSONDecodeError:
                        log.warning("could not decode frame, skipping")
                        continue

                    mid = str(msg.get("id") or msg.get("time") or "")
                    if mid and mid in seen:
                        continue
                    if mid:
                        seen.append(mid)
                    yield msg

        except (websockets.ConnectionClosed, OSError, asyncio.TimeoutError) as exc:
            log.warning("connection lost (%s); reconnecting in %.0fs", exc, backoff)
            await asyncio.sleep(backoff)
            backoff = min(backoff * 2, 60.0)
        except Exception:  # noqa: BLE001 - keep the listener alive no matter what
            log.exception("unexpected listener error; reconnecting in %.0fs", backoff)
            await asyncio.sleep(backoff)
            backoff = min(backoff * 2, 60.0)
