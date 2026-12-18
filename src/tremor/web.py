"""``tremor web`` — the dashboard on your own machine, no Discord needed.

Serves ``web/index.html`` at http://127.0.0.1:8780 and relays the one P2PQuake
endpoint the page reads (``/v2/history``) through ``/api/history``.

Why a relay instead of letting the page call P2PQuake directly (as it does on
GitHub Pages or opened as a file)?

* **One cache for every tab.** Answers are kept for ``CACHE_SECONDS``, so ten
  open tabs refreshing every minute cost P2PQuake one request, not ten.
* **Only what the page needs goes out.** Query parameters are whitelisted
  (``codes``, ``limit``, ``offset``) and clamped, so this can't be used as an
  open proxy to anywhere else.
* **Nothing is exposed to the network.** It listens on 127.0.0.1 only and
  answers only requests whose ``Host`` is 127.0.0.1/localhost.

It never needs the Discord token: the bot and the page are independent.
"""

from __future__ import annotations

import argparse
import logging
import time
import webbrowser
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any

from aiohttp import ClientSession, ClientTimeout, web

log = logging.getLogger("tremor.web")

UPSTREAM = "https://api.p2pquake.net/v2/history"
ALLOWED_CODES = frozenset({"551", "552", "556"})   # quake reports, tsunami forecasts, EEW
CACHE_SECONDS = 10
DEFAULT_PORT = 8780
PAGE = Path(__file__).resolve().parents[2] / "web" / "index.html"

Fetch = Callable[[list[tuple[str, str]]], Awaitable[Any]]
FETCH = web.AppKey("fetch", object)


def clean_query(query) -> list[tuple[str, str]]:
    """Keep only what /v2/history understands and the page uses, within P2PQuake's limits."""
    codes = sorted({c for c in query.getall("codes", []) if c in ALLOWED_CODES})
    try:
        limit = min(max(int(query.get("limit", 10)), 1), 100)
        offset = min(max(int(query.get("offset", 0)), 0), 10_000)
    except ValueError:
        raise web.HTTPBadRequest(text="limit and offset must be numbers") from None
    return [*(("codes", c) for c in codes), ("limit", str(limit)), ("offset", str(offset))]


def create_app(page: Path = PAGE, fetch: Fetch | None = None) -> web.Application:
    """``fetch`` is injectable so tests never touch the network."""
    html = page.read_text(encoding="utf-8").replace(
        "<head>", '<head>\n<meta name="tremor-api" content="/api/history">', 1)
    cache: dict[tuple, tuple[float, Any]] = {}

    @web.middleware
    async def local_only(request: web.Request, handler):
        host = request.headers.get("Host", "")
        if host.rsplit(":", 1)[0] not in {"127.0.0.1", "localhost"}:
            raise web.HTTPForbidden(text="Tremor's local page only answers on 127.0.0.1")
        response = await handler(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    async def index(_request: web.Request) -> web.Response:
        return web.Response(text=html, content_type="text/html", headers={"Cache-Control": "no-store"})

    async def history(request: web.Request) -> web.Response:
        params = clean_query(request.query)
        key = tuple(params)
        hit = cache.get(key)
        if hit and time.monotonic() - hit[0] < CACHE_SECONDS:
            return web.json_response(hit[1], headers={"X-Cache": "hit"})
        try:
            data = await (fetch or request.app[FETCH])(params)
        except Exception as exc:  # noqa: BLE001 - the page shows "feed unavailable", the log says why
            log.warning("P2PQuake request failed: %s", exc)
            return web.json_response({"error": "P2PQuake is unreachable right now"}, status=502)
        cache[key] = (time.monotonic(), data)
        if len(cache) > 256:                       # the page asks for a handful of distinct pages
            cache.pop(min(cache, key=lambda k: cache[k][0]))
        return web.json_response(data, headers={"X-Cache": "miss"})

    app = web.Application(middlewares=[local_only])
    app.router.add_get("/", index)
    app.router.add_get("/index.html", index)
    app.router.add_get("/api/history", history)

    if fetch is None:
        async def open_session(app: web.Application):
            session = ClientSession(timeout=ClientTimeout(total=10),
                                    headers={"User-Agent": "tremor-web (+https://github.com/eujoaoemanuel/TREMOR)"})

            async def real_fetch(params):
                async with session.get(UPSTREAM, params=params) as r:
                    r.raise_for_status()
                    return await r.json()

            app[FETCH] = real_fetch
            yield
            await session.close()

        app.cleanup_ctx.append(open_session)
    return app


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="tremor web", description="Open Tremor's dashboard on this machine.")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ap.add_argument("--no-browser", action="store_true", help="don't open the browser")
    args = ap.parse_args(argv)
    if not PAGE.exists():
        raise SystemExit(f"Can't find the page at {PAGE}. Run this from the repository (run-web.bat does).")

    url = f"http://127.0.0.1:{args.port}/"

    async def announce(_app):
        print(f"\nTremor dashboard: {url}\n(only on this computer; Ctrl+C to stop)\n")
        if not args.no_browser:
            webbrowser.open(url)

    app = create_app()
    app.on_startup.append(announce)
    web.run_app(app, host="127.0.0.1", port=args.port, print=None)
