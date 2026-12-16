from tremor import embeds
from tremor.models import EarlyWarning, Quake, TsunamiForecast


def test_quake_embed_reads_like_a_bulletin(payload):
    e = embeds.quake_embed(Quake.from_payload(payload("quake_detail")))
    assert e.title.startswith("震度7")
    assert "M7.6" in e.title and "Noto region, Ishikawa" in e.title
    assert "[7]" in e.description
    readout = e.fields[0].value
    assert "16 km" in readout and "37.5°N 137.2°E" in readout
    assert e.colour.value == 0xB40068
    assert e.timestamp is not None
    assert any("津波警報" in f.value for f in e.fields)


def test_flash_embed_says_epicentre_pending(payload):
    e = embeds.quake_embed(Quake.from_payload(payload("quake_flash")))
    assert "Epicentre not yet determined" in e.title
    assert "Intensity flash" in e.author.name


def test_tsunami_embed_lists_grades_worst_first(payload):
    e = embeds.tsunami_embed(TsunamiForecast.from_payload(payload("tsunami")))
    assert e.title.startswith("大津波警報")
    assert e.fields[0].name.startswith("大津波警報")
    assert "lifted" in embeds.tsunami_embed(TsunamiForecast.from_payload(payload("tsunami_cancel"))).title


def test_eew_embed(payload):
    e = embeds.eew_embed(EarlyWarning.from_payload(payload("eew")))
    assert "震度6強" in e.description
    assert "#3" in e.author.name
    assert "取消" in embeds.eew_embed(EarlyWarning.from_payload(payload("eew_cancel"))).title


def test_every_embed_fits_discord_limits(payload):
    for e in (embeds.quake_embed(Quake.from_payload(payload("quake_detail"))),
              embeds.tsunami_embed(TsunamiForecast.from_payload(payload("tsunami"))),
              embeds.eew_embed(EarlyWarning.from_payload(payload("eew")))):
        assert len(e) <= 6000 and len(e.title) <= 256
        assert all(len(f.value) <= 1024 for f in e.fields)


def test_parse_jst():
    d = embeds.parse_jst("2024/01/01 16:10:00")
    assert d.utcoffset().total_seconds() == 9 * 3600 and d.hour == 16
    assert embeds.parse_jst("garbage") is None


def test_portuguese_alert(payload):
    e = embeds.quake_embed(Quake.from_payload(payload("quake_detail")), "pt")
    assert "Região de Noto, Ishikawa" in e.title
    assert "Intensidades detalhadas" in e.author.name
    assert "Shindo 7" in e.fields[0].value and "PROFUND." in e.fields[0].value
    assert any("Alerta de tsunami" in f.value for f in e.fields)
    assert any(f.name.startswith("Como é um") for f in e.fields)
    t = embeds.tsunami_embed(TsunamiForecast.from_payload(payload("tsunami")), "pt")
    assert t.title == "大津波警報 · Alerta de grande tsunami"


def test_delay_is_measured_from_the_quake(payload):
    q = Quake.from_payload(payload("quake_detail"))     # quake 16:10:00, relayed 16:22:30
    assert q.delay_seconds == 750
    assert "12 min 30 s after the quake" in embeds.quake_embed(q).fields[0].value
