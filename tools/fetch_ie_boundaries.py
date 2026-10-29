#!/usr/bin/env python3
"""Ireland's 43 Dáil constituencies -> data/geo/ie-dail.geojson (committed;
29 October 2026, the Ireland edition's Constituencies page,
src/ie_constituencies.py). Boundaries change only at a constituency review,
so this is run by hand when one lands, from the Mac Mini.

    python3 tools/fetch_ie_boundaries.py                  # fetch and write
    python3 tools/fetch_ie_boundaries.py --from-dir DIR   # rebuild from saved pages (page-N.json)

THE SOURCE. Tailte Éireann's "Constituency Boundaries Ungeneralised -
National Electoral Boundaries - 2023" feature service (the Electoral
(Amendment) Act 2023 constituencies, first used at the 29 November 2024
general election), CC BY 4.0, © Tailte Éireann: 1,061 polygons, one feature
per island or part, each carrying its constituency's name with its seats
('Galway West (5)': 272 parts, most of them islands). Read as GeoJSON in
WGS84, 100 features a page (11 requests), through src/robots_guard with the
project's User-Agent, PACE_S seconds apart.

ROBOTS. services-eu1.arcgis.com/robots.txt answers 403 with the body
"Invalid URL" (ArcGIS Online's not-found answer for a path it does not
serve, not a WAF or a challenge). src/robots_guard reads a 4xx robots.txt
as no rules (RFC 9309 2.3.1.3). Chris confirmed it on 29 October 2026: "Yes,
treat the ArcGIS 403 as no rules". robots.txt is still asked on every run,
so if the host ever publishes rules they apply.

DISSOLVE AND SIMPLIFY, in pure Python as tools/fetch_boundaries.py --ca
(the Mini has no GDAL, pyproj or shapely; the repo's dependencies are
pyyaml and pypdf). The parts are grouped by constituency into one
MultiPolygon; parts that touch are kept as touching rings (the map draws
them as one shape: the fill is the same and the border white). Coordinates
are put on a local metric plane (equirectangular about 53.4 N: good to well
under a metre at this scale over Ireland's extent) and simplified with
fetch_boundaries.topo_simplify, so a border two constituencies share is
simplified once, the same for both (IE_TOLERANCE metres); islands under
IE_MIN_AREA square metres go, never a constituency's largest part.
Coordinates are rounded to 4 places (about 10 m).

Properties: {cd: slug of the English name, n: 'Galway West', ng: 'Gaillimh
Thiar', seats: 5, x, y: a label point}.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import fetch_boundaries as fb  # noqa: E402

FEED = "ie-boundaries"
SERVICE = ("https://services-eu1.arcgis.com/FH5XCsx8rYXqnjF5/arcgis/rest/services/"
           "ConstituencyBoundariesUngeneralised_National_Electoral_Boundaries_2023/FeatureServer/0")
QUERY = (SERVICE + "/query?where=1%3D1&outFields=ENG_NAME_VALUE,GLE_NAME_VALUE&orderByFields=ESRI_OID"
         "&resultOffset={0}&resultRecordCount={1}&geometryPrecision=6&outSR=4326&f=geojson")
PAGE = 100
PACE_S = 2.5
IE_TOLERANCE = 100.0         # metres, Douglas-Peucker, per shared arc (454 KB for the 43; 60 m was 723 KB)
IE_MIN_AREA = 5e5            # m2 (half a square kilometre): smaller islands go (never a constituency's largest part)
PLACES = 4
LAT0 = 53.4                  # the plane's standard parallel
KX = 111320.0 * math.cos(math.radians(LAT0))
KY = 110540.0
GEO_NAME = "ie-dail"
LICENCE = "© Tailte Éireann, CC BY 4.0"


def split_name(label):
    """'Galway West (5)' -> ('Galway West', 5)."""
    m = re.match(r"^(.*?)\s*\((\d+)\)\s*$", label or "")
    return (m.group(1).strip(), int(m.group(2))) if m else ((label or "").strip(), None)


def slug(name):
    import unicodedata
    s = unicodedata.normalize("NFKD", name or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def fetch_pages(client, log=print):
    """Every feature, paging until a page the server does not mark cut short."""
    out, offset = [], 0
    while True:
        page = client.get_json(QUERY.format(offset, PAGE), FEED, "page-{0}".format(offset), archive=False)
        feats = (page or {}).get("features")
        if not isinstance(feats, list):
            raise ValueError("no features in the answer at offset {0}".format(offset))
        out.extend(feats)
        log("ie-boundaries: offset {0}: {1} feature(s)".format(offset, len(feats)))
        if not (page.get("properties") or {}).get("exceededTransferLimit") and len(feats) < PAGE:
            return out
        if not feats:
            return out
        offset += len(feats)


def _plane(ring):
    return [(x * KX, y * KY) for x, y, *_ in ring]


def _ll(pt):
    return [round(pt[0] / KX, PLACES), round(pt[1] / KY, PLACES)]


def features(raw, tol=IE_TOLERANCE, min_area=IE_MIN_AREA):
    """The 43 constituencies' features from the service's parts."""
    groups = {}
    for f in raw:
        props = f.get("properties") or {}
        geom = f.get("geometry") or {}
        polys = geom.get("coordinates") or []
        if geom.get("type") == "Polygon":
            polys = [polys]
        g = groups.setdefault(props.get("ENG_NAME_VALUE"), {"ga": props.get("GLE_NAME_VALUE"), "polys": []})
        g["polys"].extend(polys)
    names = sorted(groups)
    # one "shape" a constituency: every ring of every part, in order; topo_simplify keeps the order
    shapes = [[_plane(r) for poly in groups[n]["polys"] for r in poly] for n in names]
    simple = fb.topo_simplify(shapes, tol)
    out = []
    for n, rings in zip(names, simple):
        polys, k = [], 0
        for poly in groups[n]["polys"]:
            polys.append(rings[k:k + len(poly)])
            k += len(poly)
        polys = [p for p in polys if p and len(p[0]) >= 4]
        if not polys:
            continue
        largest = max(polys, key=lambda p: abs(fb.signed_area(p[0])))
        keep = [p for p in polys if p is largest or abs(fb.signed_area(p[0])) >= min_area]
        coords = []
        for p in keep:
            poly = [r for r in ([_ll(q) for q in ring] for ring in p) if len(r) >= 4]
            poly = [[pt for i, pt in enumerate(r) if i == 0 or pt != r[i - 1]] for r in poly]
            poly = [r for r in poly if len(r) >= 4]
            if poly:
                coords.append(poly)
        lx, ly = _ll(fb.label_point(largest[0]))
        en, seats = split_name(n)
        ga, _s = split_name(groups[n]["ga"])
        out.append({"type": "Feature",
                    "properties": {"cd": slug(en), "n": en, "ng": ga, "seats": seats, "x": lx, "y": ly},
                    "geometry": {"type": "MultiPolygon", "coordinates": coords} if len(coords) > 1
                    else {"type": "Polygon", "coordinates": coords[0]}})
    out.sort(key=lambda f: f["properties"]["cd"])
    return out


def make_client():
    from src import robots_guard
    from src.http import HttpClient
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    client.set_host_throttle("services-eu1.arcgis.com", PACE_S)
    return robots_guard.guard(client, FEED)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--from-dir", help="rebuild from page-N.json files saved earlier")
    ap.add_argument("--save-dir", help="also save each page read here")
    args = ap.parse_args(argv)
    if args.from_dir:
        raw = []
        for name in sorted(os.listdir(args.from_dir)):
            if name.startswith("page-") and name.endswith(".json"):
                with open(os.path.join(args.from_dir, name), encoding="utf-8") as handle:
                    raw.extend(json.load(handle)["features"])
    else:
        raw = fetch_pages(make_client())
        if args.save_dir:
            os.makedirs(args.save_dir, exist_ok=True)
            with open(os.path.join(args.save_dir, "page-all.json"), "w", encoding="utf-8") as handle:
                json.dump({"features": raw}, handle)
    feats = features(raw)
    if len(feats) != 43:
        print("ie-boundaries: {0} constituencies, not 43: not written".format(len(feats)))
        return 3
    os.makedirs(fb.OUT, exist_ok=True)
    fb.write(GEO_NAME, feats)
    return 0


if __name__ == "__main__":
    sys.exit(main())
