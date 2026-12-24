"""Draw Brazil once, as SVG paths, for the index map and the locators.

    python tools/geo.py path/to/essencial-geo

States: IBGE, Malha Municipal, simplified in essencial-geo (src/data/brasil-ufs.json).
Places: GeoNames (CC BY 4.0), except the Pantanal, which is a hand-placed label.
"""
import json
import math
import sys
from pathlib import Path

PLACES = {
    "Palmas": (-48.32766, -10.16745), "Brasília": (-47.92972, -15.77972),
    "São Paulo": (-46.63611, -23.5475), "Manaus": (-60.025, -3.10194),
    "Rio de Janeiro": (-43.18223, -22.90642), "Recife": (-34.88111, -8.05389),
    "Salvador": (-38.49096, -12.97563), "Balbina": (-59.47, -1.92),
    "Pantanal": (-57.0, -18.0),
}
R, P1, P2, LAT0, LON0 = 6371, *map(math.radians, (-2, -22, -12, -54))


def albers(lon, lat):
    """Equal-area conic, the projection used in essencial-geo."""
    lon, lat = math.radians(lon), math.radians(lat)
    n = (math.sin(P1) + math.sin(P2)) / 2
    c = math.cos(P1) ** 2 + 2 * n * math.sin(P1)
    rho = lambda a: R * math.sqrt(c - 2 * n * math.sin(a)) / n
    t = n * (lon - LON0)
    return rho(lat) * math.sin(t), -(rho(LAT0) - rho(lat) * math.cos(t))


def main(src):
    ufs = json.loads((Path(src) / "src/data/brasil-ufs.json").read_text())
    states = {f["properties"]["uf"]: [
        [albers(*p) for p in ring] for poly in f["geometry"]["coordinates"] for ring in poly
        if max(p[0] for p in ring) < -34] for f in ufs["features"]}
    pts = [p for s in states.values() for r in s for p in r]
    x0, y0 = min(p[0] for p in pts), min(p[1] for p in pts)
    k = 540 / (max(p[0] for p in pts) - x0)
    xy = lambda p: (round((p[0] - x0) * k + 10, 1), round((p[1] - y0) * k + 10, 1))
    path = lambda rings: "".join(
        "M" + "L".join("%g,%g" % xy(p) for p in r) + "Z" for r in rings)
    out = {"width": 560, "height": round((max(p[1] for p in pts) - y0) * k + 20),
           "states": {uf: path(r) for uf, r in states.items()},
           "places": {n: xy(albers(*p)) for n, p in PLACES.items()}}
    dest = Path(__file__).parent.parent / "content/brazil.json"
    dest.write_text(json.dumps(out, ensure_ascii=False))
    print(dest, out["width"], out["height"], out["places"])


main(sys.argv[1])
