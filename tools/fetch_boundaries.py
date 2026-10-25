#!/usr/bin/env python3
"""Boundary files for the Constituencies map -> data/geo/ (committed; boundaries
change only at a review, so re-run by hand when one lands).

    python3 tools/fetch_boundaries.py

  westminster.geojson  ONS, Westminster constituencies July 2024 (BUC), {cd, n, x, y: its ONS label point}
  holyrood.geojson     ONS, Scottish Parliament constituencies May 2026, {cd, n}
  holyrood-regions.geojson  ONS, Scottish Parliament regions May 2026, {n}
  senedd.geojson       ONS, Senedd constituencies May 2026, {cd, n}
  councils.geojson     ONS, local authority districts May 2024 (BUC), {cd, n, x, y: its ONS label point}
  context.geojson      Natural Earth admin-0 (public domain): Ireland and the
                       Isle of Man, drawn grey around the UK, {n}

ONS Open Geography is Open Government Licence; the map credits both. Shapes
are the ONS's own generalised versions, coordinates rounded to 4 places
(about 10 m), which keeps the five files under 2 MB together.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "geo")
ONS = ("https://services1.arcgis.com/ESMARspQHYMw9BZ9/arcgis/rest/services/{0}/FeatureServer/0/query"
       "?where=1%3D1&outFields=*&f=geojson&geometryPrecision=4{1}")
SIMPLIFY = "&maxAllowableOffset=0.004"
NATURAL_EARTH = ("https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/"
                 "ne_10m_admin_0_countries.geojson")
LAYERS = (
    ("westminster", "Westminster_Parliamentary_Constituencies_July_2024_Boundaries_UK_BUC", "", {"cd": "PCON24CD", "n": "PCON24NM", "x": "LONG", "y": "LAT"}),
    ("holyrood", "SPC_MAY_2026_SC_BGC", SIMPLIFY, {"cd": "SPC26CD", "n": "SPC26NM"}),
    ("holyrood-regions", "SPR_MAY_2026_SC_BGC", SIMPLIFY, {"n": "SPR26NM"}),
    ("senedd", "SENC_MAY_2026_WA_BGC", SIMPLIFY, {"cd": "SENC26CD", "n": "SENC26NM"}),
    ("councils", "Local_Authority_Districts_May_2024_Boundaries_UK_BUC", "", {"cd": "LAD24CD", "n": "LAD24NM"}),
)
CONTEXT = ("Ireland", "Isle of Man")


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "CitizenGO parliamentary monitor"})
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read().decode("utf-8"))


def rounded(geom, places=4, step=1):
    def ring(r):
        pts = r[::step] if len(r) > 40 else r
        if pts[-1] != r[-1]:
            pts = pts + [r[-1]]
        return [[round(x, places), round(y, places)] for x, y, *_ in pts]
    if geom["type"] == "Polygon":
        return {"type": "Polygon", "coordinates": [ring(r) for r in geom["coordinates"]]}
    return {"type": "MultiPolygon", "coordinates": [[ring(r) for r in p] for p in geom["coordinates"]]}


def write(name, features):
    path = os.path.join(OUT, name + ".geojson")
    with open(path, "w", encoding="utf-8") as handle:
        json.dump({"type": "FeatureCollection", "features": features}, handle, ensure_ascii=False, separators=(",", ":"))
    print("%-18s %4d features  %7d bytes" % (name, len(features), os.path.getsize(path)))


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, service, extra, keep in LAYERS:
        data = fetch(ONS.format(service, extra))
        write(name, [{"type": "Feature", "properties": {k: f["properties"][v] for k, v in keep.items()},
                      "geometry": rounded(f["geometry"])} for f in data["features"] if f.get("geometry")])
    ne = fetch(NATURAL_EARTH)
    write("context", [{"type": "Feature", "properties": {"n": f["properties"]["ADMIN"]},
                       "geometry": rounded(f["geometry"], 3, 3)}
                      for f in ne["features"] if f["properties"]["ADMIN"] in CONTEXT])
    return 0


if __name__ == "__main__":
    sys.exit(main())
