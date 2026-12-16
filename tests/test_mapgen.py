import io

from PIL import Image

from tremor import mapgen
from tremor.models import Quake


def test_draws_offline_with_the_epicentre_in_the_middle(payload):
    png = mapgen.render_quake(Quake.from_payload(payload("quake_detail")))
    img = Image.open(io.BytesIO(png)).convert("RGB")
    assert img.size == (800, 480)
    r, g, b = img.getpixel((400, 240))          # the red × sits on the centre pixel
    assert r > 180 and g < 80 and b < 80


def test_projection_round_trips():
    p = mapgen.Projection(137.2, 37.5, 7, 1600, 960)
    x, y = p(137.2, 37.5)
    assert (round(x), round(y)) == (800, 480)
    lon, lat = p.inverse(*p(140.0, 35.0))
    assert abs(lon - 140.0) < 1e-6 and abs(lat - 35.0) < 1e-6


def test_coastline_covers_japan():
    lons = [pt[0] for poly in mapgen.coastline() for ring in poly for pt in ring]
    lats = [pt[1] for poly in mapgen.coastline() for ring in poly for pt in ring]
    assert min(lons) < 123 and max(lons) > 148 and min(lats) < 25 and max(lats) > 45


def test_no_location_no_map(payload):
    assert mapgen.render_quake(Quake.from_payload(payload("quake_flash"))) is None


def test_missing_coastline_still_draws(monkeypatch, payload):
    def broken():
        raise FileNotFoundError("coast.json")
    monkeypatch.setattr(mapgen, "coastline", broken)
    assert mapgen.render_quake(Quake.from_payload(payload("quake_detail")))
