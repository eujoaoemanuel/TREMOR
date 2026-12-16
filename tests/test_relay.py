import asyncio

import pytest

from tremor import bot as botmod
from tremor.config import Config
from tremor.models import EarlyWarning, Quake


class FakeMessage:
    def __init__(self, embed):
        self.embed, self.edits = embed, 0

    async def edit(self, *, embed, attachments):
        self.embed, self.edits = embed, self.edits + 1


class FakeChannel:
    def __init__(self):
        self.sent = []

    async def send(self, *, embed, files=None):
        m = FakeMessage(embed)
        self.sent.append(m)
        return m


@pytest.fixture
def tremor(monkeypatch):
    async def no_map(_q):
        return None
    monkeypatch.setattr(botmod.mapgen, "render_quake_async", no_map)
    t = botmod.Tremor.__new__(botmod.Tremor)          # skip discord.Client network setup
    t.config = Config(token="x", alert_channel_id=1, min_scale=30)
    t._posted = botmod.OrderedDict()
    return t


def test_one_message_per_earthquake_edited_as_reports_arrive(tremor, payload):
    ch = FakeChannel()
    asyncio.run(tremor.on_quake(ch, Quake.from_payload(payload("quake_flash"))))
    asyncio.run(tremor.on_quake(ch, Quake.from_payload(payload("quake_detail"))))
    assert len(ch.sent) == 1
    assert ch.sent[0].edits == 1
    assert "Noto region" in ch.sent[0].embed.title


def test_below_threshold_and_foreign_are_ignored(tremor, payload):
    ch = FakeChannel()
    asyncio.run(tremor.on_quake(ch, Quake.from_payload(payload("quake_shallow_small"))))  # 震度2
    asyncio.run(tremor.on_quake(ch, Quake.from_payload(payload("quake_foreign"))))
    assert ch.sent == []


def test_test_eews_never_reach_the_channel(tremor, payload):
    ch = FakeChannel()
    asyncio.run(tremor.on_eew(ch, EarlyWarning.from_payload(payload("eew_test"))))
    assert ch.sent == []


def test_eew_cancellation_edits_the_original(tremor, payload):
    ch = FakeChannel()
    asyncio.run(tremor.on_eew(ch, EarlyWarning.from_payload(payload("eew"))))
    asyncio.run(tremor.on_eew(ch, EarlyWarning.from_payload(payload("eew_cancel"))))
    assert len(ch.sent) == 1 and "取消" in ch.sent[0].embed.title


def test_orphan_cancellation_is_silent(tremor, payload):
    ch = FakeChannel()
    asyncio.run(tremor.on_eew(ch, EarlyWarning.from_payload(payload("eew_cancel"))))
    assert ch.sent == []
