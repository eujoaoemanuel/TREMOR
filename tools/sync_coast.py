"""Copy the bundled coastline into web/index.html so the dashboard stays one file.

    python tools/sync_coast.py

Run it after changing src/tremor/assets/coast.json. tests/test_dashboard.py
checks that the two copies match.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
coast = (ROOT / "src/tremor/assets/coast.json").read_text(encoding="utf-8").strip()
page = ROOT / "web/index.html"
html = page.read_text(encoding="utf-8")
new, n = re.subn(r'(<script id="coast" type="application/json">).*?(</script>)',
                 lambda m: m.group(1) + coast + m.group(2), html, flags=re.DOTALL)
if n != 1:
    raise SystemExit("couldn't find <script id=\"coast\"> in web/index.html")
page.write_text(new, encoding="utf-8")
print(f"coastline synced ({len(coast) // 1024} KB)")
