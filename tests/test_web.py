"""`tremor web`: the local page and its relay, with P2PQuake replaced by a fake."""

import asyncio

from aiohttp.test_utils import TestClient, TestServer

from tremor import web


def run(coro):
    return asyncio.run(coro)


async def client(tmp_path, fetch):
    page = tmp_path / "index.html"
    page.write_text("<html><head><title>t</title></head><body>震度</body></html>", encoding="utf-8")
    c = TestClient(TestServer(web.create_app(page, fetch)))
    await c.start_server()
    return c


def test_page_points_at_the_local_relay(tmp_path):
    async def go():
        c = await client(tmp_path, None)
        try:
            r = await c.get("/")
            body = await r.text()
            assert r.status == 200 and "震度" in body
            assert '<meta name="tremor-api" content="/api/history">' in body
        finally:
            await c.close()
    run(go())


def test_relay_whitelists_and_clamps_the_query(tmp_path):
    seen = []

    async def fake(params):
        seen.append(params)
        return [{"code": 551}]

    async def go():
        c = await client(tmp_path, fake)
        try:
            r = await c.get("/api/history?codes=551&codes=999&limit=5000&offset=-3&url=http://evil")
            assert r.status == 200 and await r.json() == [{"code": 551}]
        finally:
            await c.close()
    run(go())
    assert seen == [[("codes", "551"), ("limit", "100"), ("offset", "0")]]


def test_same_question_within_the_window_is_served_from_cache(tmp_path):
    calls = []

    async def fake(params):
        calls.append(params)
        return []

    async def go():
        c = await client(tmp_path, fake)
        try:
            a = await c.get("/api/history?codes=552&limit=1")
            b = await c.get("/api/history?limit=1&codes=552")
            assert a.headers["X-Cache"] == "miss" and b.headers["X-Cache"] == "hit"
        finally:
            await c.close()
    run(go())
    assert len(calls) == 1


def test_upstream_failure_is_a_clean_502(tmp_path):
    async def broken(_params):
        raise OSError("network down")

    async def go():
        c = await client(tmp_path, broken)
        try:
            r = await c.get("/api/history?codes=551")
            assert r.status == 502 and "unreachable" in (await r.json())["error"]
        finally:
            await c.close()
    run(go())


def test_bad_numbers_are_a_400(tmp_path):
    async def go():
        c = await client(tmp_path, None)
        try:
            assert (await c.get("/api/history?limit=lots")).status == 400
        finally:
            await c.close()
    run(go())


def test_other_hosts_are_refused(tmp_path):
    async def go():
        c = await client(tmp_path, None)
        try:
            r = await c.get("/", headers={"Host": "evil.example:8780"})
            assert r.status == 403
        finally:
            await c.close()
    run(go())
