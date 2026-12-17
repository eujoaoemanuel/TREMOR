"""Copy the bot's coastline and place-name tables into web/index.html.

    python tools/sync_dashboard.py

The dashboard is a single file with no build step, so the data it shares with the
bot is pasted in. Run this after editing src/tremor/places.py or
src/tremor/assets/coast.json; tests/test_dashboard.py fails if you forget.
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from tremor import places  # noqa: E402

TABLES = ["PREF", "DIRECTION", "DIRECTION_PT", "MODIFIER", "MODIFIER_PT", "SUBREGION", "SUBREGION_PT",
          "REGION", "REGION_PT", "PT_DIRECTION_SUB"]


def js_tables() -> str:
    lines = []
    for name in TABLES:
        body = ",".join(f'"{k}":"{v}"' for k, v in getattr(places, name).items())
        lines.append(f"const {name} = {{{body}}};")
    return "\n".join(lines)


def main() -> None:
    page = ROOT / "web/index.html"
    html = page.read_text(encoding="utf-8")
    coast = (ROOT / "src/tremor/assets/coast.json").read_text(encoding="utf-8").strip()
    html, n1 = re.subn(r'(<script id="coast" type="application/json">).*?(</script>)',
                       lambda m: m.group(1) + coast + m.group(2), html, flags=re.S)
    html, n2 = re.subn(r"/\*PLACES\*/.*?/\*END PLACES\*/",
                       lambda m: "/*PLACES*/\n" + js_tables() + "\n/*END PLACES*/", html, flags=re.S)
    if n1 != 1 or n2 != 1:
        raise SystemExit("markers not found in web/index.html")
    page.write_text(html, encoding="utf-8")
    print("dashboard synced: coastline + place tables")


if __name__ == "__main__":
    main()
