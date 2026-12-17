import re
from pathlib import Path

from tremor import places


def test_translations():
    assert places.english("石川県能登地方") == "Noto region, Ishikawa"
    assert places.english("福島県沖") == "Off Fukushima"
    assert places.english("長野県南部") == "Southern Nagano"
    assert places.english("日向灘") == "Hyūganada Sea"
    assert places.english("十勝地方南部") == "Southern Tokachi region"
    assert places.english("台湾付近") == "台湾付近"            # unknown: falls back to Japanese
    assert places.bilingual(None) == "Epicentre not yet determined"


def _js_table(html: str, name: str) -> dict[str, str]:
    body = re.search(rf"const {name}\s*=\s*\{{(.*?)\}};", html, re.DOTALL).group(1)
    return dict(re.findall(r'"([^"]+)"\s*:\s*"([^"]+)"', body))


def test_dashboard_tables_match_python():
    html = (Path(__file__).resolve().parents[1] / "web" / "index.html").read_text(encoding="utf-8")
    for name in ("PREF", "DIRECTION", "DIRECTION_PT", "MODIFIER", "MODIFIER_PT", "SUBREGION", "SUBREGION_PT",
                 "REGION", "REGION_PT", "PT_DIRECTION_SUB"):
        assert _js_table(html, name) == getattr(places, name), f"{name} drifted between bot and dashboard"


def test_portuguese_names():
    assert places.translate("福島県沖", "pt") == "Mar de Fukushima"
    assert places.translate("長野県南部", "pt") == "Sul de Nagano"
    assert places.translate("石川県能登地方", "pt") == "Região de Noto, Ishikawa"
    assert places.translate("十勝地方南部", "pt") == "Sul da região de Tokachi"
    assert places.translate("日向灘", "pt") == "Mar de Hyūga"
    assert places.translate("石川県能登地方", "ja") == "石川県能登地方"
