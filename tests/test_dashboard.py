import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "web" / "index.html").read_text(encoding="utf-8")


def test_inline_coastline_matches_the_bot():
    inline = re.search(r'<script id="coast" type="application/json">(.*?)</script>', HTML, re.DOTALL).group(1)
    bundled = (ROOT / "src/tremor/assets/coast.json").read_text(encoding="utf-8")
    assert json.loads(inline) == json.loads(bundled), "run: python tools/sync_dashboard.py"


def test_intensity_colours_match_the_bot():
    from tremor.constants import SCALE
    js = dict(re.findall(r'\{code:(\d+), label:"[^"]+",\s*jp:"[^"]+",\s*hex:"(#[0-9A-F]{6})"', HTML))
    assert {int(k): v for k, v in js.items()} == {c: s.hex for c, s in SCALE.items()}


def test_felt_descriptions_match_the_bot():
    from tremor.constants import FEEL
    for code, texts in FEEL.items():
        for lang, text in texts.items():
            assert f'{lang}:"{text}"' in HTML, f"FEEL[{code}][{lang}] differs between bot and dashboard"
