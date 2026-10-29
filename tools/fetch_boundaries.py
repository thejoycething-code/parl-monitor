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

    python3 tools/fetch_boundaries.py --ca [--ca-zip FederalElectoralDistricts_SHP.zip]

  ca-fed.geojson       Elections Canada, Federal Electoral Districts, 2023
                       Representation Order (open.canada.ca dataset 18bf3ea7,
                       Open Government Licence - Canada), 343 districts,
                       {cd: district number, n, nf: French name, x, y: label point}
                       (28 October 2026, the Canada edition's Constituencies page).

    python3 tools/fetch_boundaries.py --au [--au-zip AUS-March-2025-esri.zip]

  au-fed.geojson       Australian Electoral Commission, federal electoral
                       divisions as at March 2025 (the boundaries of the 3 May
                       2025 election), www.aec.gov.au/Electorates/files/2025/
                       AUS-March-2025-esri.zip, CC BY 4.0, 150 divisions,
                       {cd: slug of the name, n, x, y: label point}
                       (29 October 2026, the Australia edition's Constituencies page).

    python3 tools/fetch_boundaries.py --br [--br-zip BR_UF_2024.zip]

  br-uf.geojson        IBGE, Malha Municipal 2024, the 27 federative units
                       (states and the Distrito Federal), geoftp.ibge.gov.br/
                       organizacao_do_territorio/malhas_territoriais/
                       malhas_municipais/municipio_2024/Brasil/BR_UF_2024.zip,
                       public (IBGE), {cd: the two-letter UF, n, x, y: label point}
                       (29 October 2026, the Brazil edition's Constituencies page).

    python3 tools/fetch_boundaries.py --de [--de-zip btw25_geometrie_wahlkreise_shp_geo.zip]

  de-wk.geojson        Die Bundeswahlleiterin, the 299 Wahlkreise of the 2025
                       Bundestag election, generalised, in geographic
                       coordinates (www.bundeswahlleiterin.de/bundestagswahlen/
                       2025/wahlkreiseinteilung/downloads.html), dl-de/by-2-0,
                       {cd: the three-digit Wahlkreis number, n, ld: the Land's
                       two letters, x, y: label point}
                       (29 October 2026, the Germany edition's Constituencies page).

    python3 tools/fetch_boundaries.py --it [--it-zip Collegi_Elettorali_BasiGeografiche.zip]

  it-camera.geojson    ISTAT, Basi geografiche dei collegi elettorali 2020 (Legislative
  it-senato.geojson    Decree 177/2020, the collegi of the 25 September 2022 election),
                       www.istat.it/storage/Basi Geografiche 2022/
                       Collegi_Elettorali_BasiGeografiche.zip, CC BY 4.0 (ISTAT),
                       the 147 Camera and 74 Senato collegi uninominali,
                       {cd: 'piemonte-1-u03' (src/it_seat_results.key), n: ISTAT's
                       'Piemonte 1 - U03', x, y: label point}
                       (29 October 2026, the Italy edition's Constituencies page).

    python3 tools/fetch_boundaries.py --ch [--ch-zip swissboundaries3d_2026-01_2056_5728.shp.zip]

  ch-cantons.geojson   swisstopo, swissBOUNDARIES3D 2026-01, the KANTONSGEBIET
                       layer (the 26 cantons), data.geo.admin.ch/
                       ch.swisstopo.swissboundaries3d/swissboundaries3d_2026-01/
                       swissboundaries3d_2026-01_2056_5728.shp.zip, free
                       geodata (OGD: open use, source to be named: "© swisstopo"),
                       {cd: the two-letter canton, n, x, y: label point}
                       (29 October 2026, the Switzerland edition's Constituencies page).

    python3 tools/fetch_boundaries.py --fr --fr-file circonscriptions-legislatives-p10.geojson

  fr-circ.geojson      the 2010 circonscriptions législatives (used 2012-2024),
                       from data.gouv.fr dataset 666b1890fcffad38a387aeba
                       ("Contours géographiques des circonscriptions
                       législatives", the p10 GeoJSON: polling-station
                       contours aggregated per circonscription), Licence
                       Ouverte 2.0, {cd: '01-01', n, d: department code, x, y:
                       label point} (29 October 2026, the France edition's
                       Constituencies page). BY HAND ONLY: see FRANCE below.

ONS Open Geography is Open Government Licence; the map credits both. Shapes
are the ONS's own generalised versions, coordinates rounded to 4 places
(about 10 m), which keeps the five files under 2 MB together.

    python3 tools/fetch_boundaries.py --us [--us-zip cb_2024_us_cd119_500k.zip]

  us-cd.geojson        the Census Bureau's cartographic boundary file of the
                       119th Congress's districts, 1:500,000 (2024; public
                       domain), 441 areas (the 435 districts and the six
                       delegates: DC, PR, AS, GU, MP, VI), {cd: the Clerk's 'FL20' / 'AK00', st, d, x, y}
                       (29 October 2026, the US edition's Constituencies page).
                       Already longitude and latitude (NAD83), simplified as
                       Canada's is; the 1:20,000,000 file was too coarse for
                       city districts and the 1:500,000 one is 7 MB unsimplified.

CANADA (--ca). Elections Canada publishes the districts only as a 10 MB
shapefile in Statistics Canada's Lambert projection (NAD83), and the Mini
has no GDAL, pyproj or shapely, so this reads it in pure Python: the .dbf
and .shp records, the projection inverted from the .prj's own parameters
(Lambert conformal conic, Snyder 1987; NAD83 is WGS84 at map scale), holes
given to the outer ring holding them. Simplification is TOPOLOGY-AWARE:
the rings are cut into arcs at every vertex where more than two edges meet,
each arc is simplified once (Douglas-Peucker, CA_TOLERANCE metres, ends
kept) and both neighbours reuse that one result, so no slivers or gaps
open between districts. Islands smaller than CA_MIN_AREA go (a district's
largest ring always stays). Six multi-part districts repeat their name
comma-joined in the .dbf ("Halifax,Halifax"): the first is the name. The
zip is not kept (data/raw would grow by 10 MB a review); www12.statcan.gc.ca
is not used (Cloudflare challenge). Boundaries change only at a
redistribution, so this is run by hand when one lands.

AUSTRALIA (--au). The AEC's shapefile (22.7 MB zipped, 69 MB of .shp) is in
GDA94 longitude and latitude (EPSG:4283; GDA94 is WGS84 at map scale). It is
read with the same pure-Python reader and simplified the same topology-aware
way, in metres: each point is put on the sinusoidal projection (x = R lon
cos lat, y = R lat; equal-area, exactly invertible), simplified at
AU_TOLERANCE, and put back. The .dbf has the division's name (Elect_div) but
not its state: the page takes the state from the AEC's results. The South
Australian, Tasmanian and ACT redistributions determined in October 2026
apply from the next general election; they are not these boundaries, and
this file is re-made from the AEC's new national file when that election's
boundaries are published. www.aec.gov.au/robots.txt does not disallow
/Electorates/files/.

BRAZIL (--br). The IBGE's state file (14.7 MB zipped, 20 MB of .shp) is in
SIRGAS 2000 longitude and latitude (SIRGAS 2000 is WGS84 at map scale). It
is read with the same pure-Python reader and simplified the same
topology-aware way, in metres on the sinusoidal projection (x = R lon cos
lat, y = R lat; equal-area, exactly invertible), at BR_TOLERANCE, and put
back. The .dbf has CD_UF, NM_UF, SIGLA_UF and the region. geoftp.ibge.gov.br
has no robots.txt (a 404, so no rules). A state's federal deputies are
elected statewide, so the state is the constituency: these 27 shapes change
only if a state is created.

GERMANY (--de). The Bundeswahlleiterin's generalised Wahlkreis file (647 KB
zipped, 980 KB of .shp) comes in WGS84 longitude and latitude as well as
UTM 32; the geographic one is read, with the same pure-Python reader and the
same topology-aware simplification in sinusoidal metres (as Brazil's), at
DE_TOLERANCE. The .dbf has WKR_NR, WKR_NAME, LAND_NR and LAND_NAME.
www.bundeswahlleiterin.de has no robots.txt (a 404, so no rules). Its
licence: "© Die Bundeswahlleiterin, Statistisches Bundesamt, Wiesbaden 2024,
Wahlkreiskarte für die Wahl zum 21. Deutschen Bundestag; Grundlage der
Geoinformationen © Geobasis-DE / BKG 2024" (Datenlizenz Deutschland
Namensnennung 2.0), which the map credits. The Wahlkreise are redrawn by
statute before most elections; this file is re-made
from the next election's file when it is published.

ITALY (--it). ISTAT's zip (90 MB) holds the collegi uninominali and
plurinominali of both chambers, the circoscrizioni and a 80 MB census-tract
layer; only the two uninominali layers are read (17 and 14 MB of .shp). They
are in WGS84 UTM zone 32N metres: simplified there, the same topology-aware
way, at IT_TOLERANCE, and put back to degrees by the inverse transverse
Mercator below (Snyder 1987, the USGS series; well under a metre off over
Italy, which spans zones 32 to 34 but is drawn in 32 as ISTAT does).
www.istat.it/robots.txt has no rules. The collegi date from the 2020 redraw
(Legislative Decree 177/2020) and change only at a new one.

SWITZERLAND (--ch). swisstopo's swissBOUNDARIES3D zip (36 MB, five layers;
the canton layer's .shp is 6 MB of PolygonZ, read by the same reader, which
skips the heights) is in LV95 (EPSG:2056, CH1903+ on the Bessel ellipsoid,
oblique Mercator), already metres: it is simplified there, topology-aware,
at CH_TOLERANCE, and only then turned into WGS84 longitude and latitude with
swisstopo's published approximate formulas ("Approximate formulas for the
transformation between Swiss projection coordinates and WGS84", accurate to
about a metre: far finer than the 4-decimal rounding of the map, so no
projection library). One record per canton (KANTONSNUM, the BFS number
1-26, as the election files key them). data.geo.admin.ch's robots.txt is a
404 (no rules). The Nationalrat's constituencies are the cantons, so these
26 shapes change only if a canton's border does (Moutier moved from Bern to
Jura on 1 January 2026: the 2026 edition has it in Jura, the 2023 election
had it in Bern).

FRANCE (--fr). data.gouv.fr's robots.txt (served on static.data.gouv.fr
too) disallows /resources, where the file is, so no robot of ours fetches
it: a person downloads circonscriptions-legislatives-p10.geojson from the
dataset's page in a browser and passes it with --fr-file. The source is
GeoJSON in WGS84 degrees (5.4 MB, 559 features: the 577 seats less the 11 of
the French abroad and the 7 of New Caledonia, French Polynesia, Wallis and
Futuna and Saint-Martin/Saint-Barthélemy, which it does not draw). Each ring
is projected to sinusoidal metres, oriented as a shapefile's (outer
clockwise), simplified the same topology-aware way at FR_TOLERANCE (1.3 MB
out) and put back; the code is rewritten from the file's '0104' / 'ZA01' to
the results' '01-04' / '971-01' (src/fr_seat_results.seat_key). The
boundaries are those of the 2010 redistricting, in force for the 2012, 2017, 2022 and 2024 elections.
"""

from __future__ import annotations

import io
import json
import math
import os
import re
import struct
import sys
import time
import urllib.request
import zipfile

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


# -- Canada: Elections Canada's shapefile, read in pure Python ------------------

CA_SHP = "https://www.elections.ca/res/cir/mapsCorner/edb/FederalElectoralDistricts_SHP.zip"
CA_UA = "CitizenGO-ParlMonitor/1.0 (contact: cjoyce@citizengo.net)"
CA_TOLERANCE = 350.0         # metres, Douglas-Peucker, per shared arc
CA_MIN_AREA = 4e6            # m2: smaller islands are dropped (never a district's largest ring)
CA_PLACES = 4                # decimal places of a degree, about 10 m
CA_MAX_LAT = 84.0            # Nunavut's district runs to the Pole, which Web Mercator cannot draw: cut at 84 N, all sea
# NAD83 / Statistics Canada Lambert, used when a .prj does not say otherwise
LCC_DEFAULT = {"a": 6378137.0, "invf": 298.257222101, "lat1": 49.0, "lat2": 77.0, "lat0": 63.390675,
               "lon0": -91.8666666666667, "fe": 6200000.0, "fn": 3000000.0}


def prj_params(text):
    """Lambert conformal conic parameters from an ESRI .prj (LCC_DEFAULT where absent)."""
    out = dict(LCC_DEFAULT)
    if not text:
        return out
    m = re.search(r'SPHEROID\["[^"]*",\s*([\d.]+),\s*([\d.]+)', text)
    if m:
        out["a"], out["invf"] = float(m.group(1)), float(m.group(2))
    names = {"False_Easting": "fe", "False_Northing": "fn", "Central_Meridian": "lon0",
             "Standard_Parallel_1": "lat1", "Standard_Parallel_2": "lat2", "Latitude_Of_Origin": "lat0"}
    for name, value in re.findall(r'PARAMETER\["([^"]+)",\s*(-?[\d.]+)\]', text):
        if name in names:
            out[names[name]] = float(value)
    return out


def lcc_inverse(params):
    """(x, y) metres -> (lon, lat) degrees for a two-parallel Lambert conformal conic."""
    a = params["a"]
    f = 1 / params["invf"]
    e = math.sqrt(2 * f - f * f)
    lat1, lat2, lat0, lon0 = (math.radians(params[k]) for k in ("lat1", "lat2", "lat0", "lon0"))

    def m(p):
        return math.cos(p) / math.sqrt(1 - e * e * math.sin(p) ** 2)

    def t(p):
        return math.tan(math.pi / 4 - p / 2) / ((1 - e * math.sin(p)) / (1 + e * math.sin(p))) ** (e / 2)
    n = (math.log(m(lat1)) - math.log(m(lat2))) / (math.log(t(lat1)) - math.log(t(lat2))) if lat1 != lat2 else math.sin(lat1)
    F = m(lat1) / (n * t(lat1) ** n)
    r0 = a * F * t(lat0) ** n
    fe, fn = params["fe"], params["fn"]

    def inv(x, y):
        x, y = x - fe, r0 - (y - fn)
        r = math.copysign(math.hypot(x, y), n)
        theta = math.atan2(x, y) if n > 0 else math.atan2(-x, -y)
        tt = (r / (a * F)) ** (1 / n)
        p = math.pi / 2 - 2 * math.atan(tt)
        for _ in range(10):
            es = e * math.sin(p)
            p = math.pi / 2 - 2 * math.atan(tt * ((1 - es) / (1 + es)) ** (e / 2))
        return math.degrees(theta / n + lon0), math.degrees(p)
    return inv


def read_dbf(data):
    """[{field: text}] from a dBASE III table (the .dbf beside a shapefile)."""
    nrec, hlen, rlen = struct.unpack("<IHH", data[4:12])
    fields = [(data[i:i + 11].split(b"\0")[0].decode("latin-1"), data[i + 16]) for i in range(32, hlen - 1, 32)]
    out = []
    for r in range(nrec):
        off = hlen + r * rlen + 1
        rec = {}
        for name, size in fields:
            rec[name] = data[off:off + size].decode("utf-8", "replace").strip()
            off += size
        out.append(rec)
    return out


def read_shp(data):
    """[[ring, ...] per record] of a polygon shapefile, each ring a list of (x, y)."""
    out, pos = [], 100
    while pos + 8 <= len(data):
        _num, words = struct.unpack(">II", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + words * 2]
        pos += 8 + words * 2
        if len(body) < 44 or struct.unpack("<i", body[:4])[0] == 0:
            out.append([])
            continue
        nparts, npoints = struct.unpack("<ii", body[36:44])
        parts = list(struct.unpack("<%di" % nparts, body[44:44 + 4 * nparts])) + [npoints]
        xy = struct.unpack("<%dd" % (2 * npoints), body[44 + 4 * nparts:44 + 4 * nparts + 16 * npoints])
        out.append([[(xy[2 * k], xy[2 * k + 1]) for k in range(parts[i], parts[i + 1])] for i in range(nparts)])
    return out


def signed_area(ring):
    return sum(ring[i][0] * ring[i + 1][1] - ring[i + 1][0] * ring[i][1] for i in range(len(ring) - 1)) / 2.0


def douglas_peucker(pts, tol):
    """pts with its ends kept and every point within tol of the kept line dropped."""
    if len(pts) < 3:
        return list(pts)
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        i, j = stack.pop()
        (x1, y1), (x2, y2) = pts[i], pts[j]
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy)
        best, at = 0.0, None
        for k in range(i + 1, j):
            px, py = pts[k]
            d = abs(dy * (px - x1) - dx * (py - y1)) / length if length > 1e-9 else math.hypot(px - x1, py - y1)
            if d > best:
                best, at = d, k
        if at is not None and best > tol:
            keep[at] = True
            stack += [(i, at), (at, j)]
    return [p for p, k in zip(pts, keep) if k]


def _clean(ring):
    pts = [(round(x, 3), round(y, 3)) for x, y in ring]       # a shared vertex is the same millimetre on both sides
    out = [pts[0]]
    for p in pts[1:]:
        if p != out[-1]:
            out.append(p)
    if out[0] != out[-1]:
        out.append(out[0])
    return out


def topo_simplify(shapes, tol):
    """Simplify every ring of every shape so that a border two shapes share is
    simplified once, the same for both: rings are cut into arcs at their
    nodes (a vertex with more than two distinct neighbours over all rings),
    each arc is simplified with its ends kept, and the result is cached
    under the arc's canonical direction. A ring with no node (an island, or
    an enclave whose border is one other shape's hole) is one closed arc,
    canonicalised by its smallest point and direction."""
    rings = [[_clean(r) for r in shape] for shape in shapes]
    nb, nodes = {}, set()
    for shape in rings:
        for ring in shape:
            for i in range(len(ring) - 1):
                for p, q in ((ring[i], ring[i + 1]), (ring[i + 1], ring[i])):
                    if p in nodes:
                        continue
                    cur = nb.get(p)
                    if cur is None:
                        nb[p] = (q,)
                    elif q in cur:
                        continue
                    elif len(cur) == 1:
                        nb[p] = cur + (q,)
                    else:
                        nodes.add(p)
                        del nb[p]
    nodes |= {p for p, cur in nb.items() if len(cur) == 1}
    cache = {}

    def arc(seq):
        seq = tuple(seq)
        rev = seq[::-1]
        key, flip = (seq, False) if seq <= rev else (rev, True)
        got = cache.get(key)
        if got is None:
            got = cache[key] = douglas_peucker(list(key), tol)
        return got[::-1] if flip else got

    def ring_out(ring):
        body = ring[:-1]
        cut = [i for i, p in enumerate(body) if p in nodes]
        if not cut:                     # a closed arc: start at its smallest point, in its smaller direction
            k = body.index(min(body))
            fwd = body[k:] + body[:k]
            back = [fwd[0]] + fwd[1:][::-1]
            canon = min(fwd, back)
            got = cache.get(("ring", tuple(canon)))
            if got is None:
                got = cache[("ring", tuple(canon))] = douglas_peucker(canon + [canon[0]], tol)
            # the canonical direction may be the other way round: keep the ring's
            # own winding, which says whether it is an outer ring or a hole
            return got if (signed_area(got) > 0) == (signed_area(ring) > 0) else got[::-1]
        start = cut[0]
        rot = body[start:] + body[:start] + [body[start]]
        idx = [i for i, p in enumerate(rot) if p in nodes]
        if idx[-1] != len(rot) - 1:
            idx.append(len(rot) - 1)
        out = [rot[0]]
        for a, b in zip(idx, idx[1:]):
            out += arc(rot[a:b + 1])[1:]
        return out
    return [[ring_out(r) for r in shape] for shape in rings]


def _inside(pt, ring):
    x, y = pt
    hit, j = False, len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i]
        xj, yj = ring[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            hit = not hit
        j = i
    return hit


def label_point(ring):
    """A point for the district's label: the centroid of its largest ring, or,
    where that falls outside (a crescent), the middle of the widest span of
    the ring along the centroid's line of latitude."""
    a = signed_area(ring)
    if abs(a) < 1e-9:
        return ring[0]
    cx = sum((ring[i][0] + ring[i + 1][0]) * (ring[i][0] * ring[i + 1][1] - ring[i + 1][0] * ring[i][1])
             for i in range(len(ring) - 1)) / (6 * a)
    cy = sum((ring[i][1] + ring[i + 1][1]) * (ring[i][0] * ring[i + 1][1] - ring[i + 1][0] * ring[i][1])
             for i in range(len(ring) - 1)) / (6 * a)
    if _inside((cx, cy), ring):
        return cx, cy
    xs = sorted((ring[i][0] + (cy - ring[i][1]) * (ring[i + 1][0] - ring[i][0]) / (ring[i + 1][1] - ring[i][1]))
                for i in range(len(ring) - 1) if (ring[i][1] > cy) != (ring[i + 1][1] > cy))
    spans = [(xs[k + 1] - xs[k], (xs[k] + xs[k + 1]) / 2) for k in range(0, len(xs) - 1, 2)]
    return (max(spans)[1], cy) if spans else (cx, cy)


def polygons(rings, min_area):
    """[[outer, hole, ...], ...] from a shape's simplified rings: shapefile
    outers run clockwise, holes anticlockwise; each hole goes to the
    smallest outer holding it. Rings under min_area go, except the largest.
    Returns (polygons, the ring to label): the outer with the most vertices,
    not the largest, because the districts run out over the water and a
    bare offshore box (Sable Island in Halifax) can outsize the land."""
    rings = [r for r in rings if len(r) >= 4]
    if not rings:
        return [], None
    largest = max(rings, key=lambda r: abs(signed_area(r)))
    outers = [r for r in rings if signed_area(r) <= 0 and (abs(signed_area(r)) >= min_area or r is largest)]
    if not outers:
        outers = [largest]
    polys = [[o] for o in outers]
    for r in rings:
        if signed_area(r) > 0 and r is not largest and abs(signed_area(r)) >= min_area:
            holders = [p for p in polys if _inside(r[0], p[0])]
            if holders:
                min(holders, key=lambda p: abs(signed_area(p[0]))).append(r)
    return polys, max((p[0] for p in polys), key=len)


def ca_features(dbf, shp, prj="", tol=CA_TOLERANCE, min_area=CA_MIN_AREA, places=CA_PLACES):
    """GeoJSON features {cd, n, nf, x, y} from the district file's three parts (bytes / text)."""
    attrs, shapes = read_dbf(dbf), read_shp(shp)
    inv = lcc_inverse(prj_params(prj))
    simple = topo_simplify(shapes, tol)

    def lonlat(ring):
        out = []
        for x, y in ring:
            lon, lat = inv(x, y)
            p = [round(lon, places), round(min(lat, CA_MAX_LAT), places)]
            if not out or p != out[-1]:
                out.append(p)
        if out[0] != out[-1]:
            out.append(out[0])
        return out
    feats = []
    for rec, rings in zip(attrs, simple):
        polys, main = polygons(rings, min_area)
        if not polys:
            continue
        lx, ly = inv(*label_point(main))
        coords = [[lonlat(r) for r in poly] for poly in polys]
        coords = [[r for r in poly if len(r) >= 4] for poly in coords]
        coords = [poly for poly in coords if poly]
        feats.append({"type": "Feature",
                      "properties": {"cd": rec.get("ED_CF_NUM") or rec.get("FED_NUM"),
                                     "n": (rec.get("ED_NAMEE") or "").split(",")[0].strip(),
                                     "nf": (rec.get("CF_NOMF") or "").split(",")[0].strip(),
                                     "x": round(lx, places), "y": round(ly, places)},
                      "geometry": {"type": "MultiPolygon", "coordinates": coords} if len(coords) > 1
                      else {"type": "Polygon", "coordinates": coords[0]}})
    feats.sort(key=lambda f: f["properties"]["cd"])
    return feats


def ca_from_zip(raw):
    """The three parts of the district shapefile inside Elections Canada's zip."""
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names = z.namelist()

        def part(ext):
            hit = [n for n in names if n.lower().endswith(ext)]
            return z.read(hit[0]) if hit else b""
        return part(".dbf"), part(".shp"), part(".prj").decode("latin-1")


def fetch_ca(path=None):
    if path:
        with open(path, "rb") as handle:
            return handle.read()
    time.sleep(2.0)
    req = urllib.request.Request(CA_SHP, headers={"User-Agent": CA_UA})
    with urllib.request.urlopen(req, timeout=300) as resp:
        return resp.read()


def main_ca(zip_path=None):
    os.makedirs(OUT, exist_ok=True)
    dbf, shp, prj = ca_from_zip(fetch_ca(zip_path))
    write("ca-fed", ca_features(dbf, shp, prj))
    return 0


# -- the United States: the Census Bureau's cartographic boundary file -------------

US_ZIP = "https://www2.census.gov/geo/tiger/GENZ2024/shp/cb_2024_us_cd119_500k.zip"
US_SCALE = 1e5               # degrees -> working units (about a metre of latitude), so _clean's rounding is fine
US_TOLERANCE = 900.0         # working units, Douglas-Peucker per shared arc (about 1 km)
US_MIN_AREA = 2e6            # working units squared (about 2.5 km2): smaller islands go
US_PLACES = 4
# The Census Bureau's state FIPS codes -> postal codes (the 50 states, DC and the five territories are in the file).
US_FIPS = {"01": "AL", "02": "AK", "04": "AZ", "05": "AR", "06": "CA", "08": "CO", "09": "CT", "10": "DE", "11": "DC",
           "12": "FL", "13": "GA", "15": "HI", "16": "ID", "17": "IL", "18": "IN", "19": "IA", "20": "KS", "21": "KY",
           "22": "LA", "23": "ME", "24": "MD", "25": "MA", "26": "MI", "27": "MN", "28": "MS", "29": "MO", "30": "MT",
           "31": "NE", "32": "NV", "33": "NH", "34": "NJ", "35": "NM", "36": "NY", "37": "NC", "38": "ND", "39": "OH",
           "40": "OK", "41": "OR", "42": "PA", "44": "RI", "45": "SC", "46": "SD", "47": "TN", "48": "TX", "49": "UT",
           "50": "VT", "51": "VA", "53": "WA", "54": "WV", "55": "WI", "56": "WY", "60": "AS", "66": "GU", "69": "MP",
           "72": "PR", "78": "VI"}


def us_seat(statefp, cd):
    """'FL20', 'AK00': the House Clerk's statedistrict code. The Census
    Bureau numbers an at-large state 00 and a delegate's area 98; both are
    the Clerk's 00."""
    st = US_FIPS.get(statefp)
    if not st:
        return None
    return st + ("00" if cd in ("00", "98", "ZZ") else cd)


def us_features(dbf, shp, tol=US_TOLERANCE, min_area=US_MIN_AREA, places=US_PLACES):
    """GeoJSON features {cd: 'FL20', st, d, x, y} from the district file's parts.
    The file is in NAD83 longitude and latitude (WGS84 at map scale); the
    Aleutians west of 180 are moved to -180 and beyond, so Alaska is drawn in
    one piece. Simplified as Canada's is (topology-aware, shared arcs once)."""
    attrs, shapes = read_dbf(dbf), read_shp(shp)
    scaled = [[[((x - 360.0 if a.get("STATEFP") == "02" and x > 0 else x) * US_SCALE, y * US_SCALE) for x, y in ring]
               for ring in shape] for a, shape in zip(attrs, shapes)]
    simple = topo_simplify(scaled, tol)

    def lonlat(ring):
        out = []
        for x, y in ring:
            p = [round(x / US_SCALE, places), round(y / US_SCALE, places)]
            if not out or p != out[-1]:
                out.append(p)
        if out[0] != out[-1]:
            out.append(out[0])
        return out
    feats = []
    for rec, rings in zip(attrs, simple):
        cd = us_seat(rec.get("STATEFP"), rec.get("CD119FP"))
        polys, main = polygons(rings, min_area)
        if not cd or not polys:
            continue
        lx, ly = label_point(main)
        coords = [[r for r in (lonlat(r) for r in poly) if len(r) >= 4] for poly in polys]
        coords = [poly for poly in coords if poly]
        feats.append({"type": "Feature",
                      "properties": {"cd": cd, "st": cd[:2], "d": cd[2:],
                                     "x": round(lx / US_SCALE, places), "y": round(ly / US_SCALE, places)},
                      "geometry": {"type": "MultiPolygon", "coordinates": coords} if len(coords) > 1
                      else {"type": "Polygon", "coordinates": coords[0]}})
    feats.sort(key=lambda f: f["properties"]["cd"])
    return feats


def main_us(zip_path=None):
    """python3 tools/fetch_boundaries.py --us [--us-zip cb_2024_us_cd119_500k.zip] -> data/geo/us-cd.geojson.
    Run by hand (boundaries change at a redistricting), from the Mac Mini when it fetches."""
    os.makedirs(OUT, exist_ok=True)
    if zip_path:
        with open(zip_path, "rb") as handle:
            raw = handle.read()
    else:
        time.sleep(2.5)
        req = urllib.request.Request(US_ZIP, headers={"User-Agent": CA_UA})
        with urllib.request.urlopen(req, timeout=300) as resp:
            raw = resp.read()
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names = z.namelist()
        dbf = z.read(next(n for n in names if n.lower().endswith(".dbf")))
        shp = z.read(next(n for n in names if n.lower().endswith(".shp")))
    write("us-cd", us_features(dbf, shp))
    return 0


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


# -- Australia: the AEC's shapefile, in GDA94 degrees --------------------------

AU_ZIP = "https://www.aec.gov.au/Electorates/files/2025/AUS-March-2025-esri.zip"
AU_TOLERANCE = 250.0         # metres, Douglas-Peucker, per shared arc
AU_MIN_AREA = 2e6            # m2: smaller islands are dropped (never a division's largest ring)
EARTH_R = 6371008.8


def _sinu(ring):
    out = []
    for lon, lat in ring:
        out.append((EARTH_R * math.radians(lon) * math.cos(math.radians(lat)), EARTH_R * math.radians(lat)))
    return out


def _unsinu(x, y):
    lat = math.degrees(y / EARTH_R)
    return math.degrees(x / (EARTH_R * math.cos(math.radians(lat)))), lat


def au_features(dbf, shp, tol=AU_TOLERANCE, min_area=AU_MIN_AREA, places=CA_PLACES):
    """GeoJSON features {cd, n, x, y} from the AEC's division file (bytes)."""
    attrs = read_dbf(dbf)
    shapes = [[_sinu(r) for r in rings] for rings in read_shp(shp)]
    simple = topo_simplify(shapes, tol)

    def lonlat(ring):
        out = []
        for x, y in ring:
            lon, lat = _unsinu(x, y)
            p = [round(lon, places), round(lat, places)]
            if not out or p != out[-1]:
                out.append(p)
        if out[0] != out[-1]:
            out.append(out[0])
        return out
    feats = []
    for rec, rings in zip(attrs, simple):
        polys, main = polygons(rings, min_area)
        if not polys:
            continue
        lx, ly = _unsinu(*label_point(main))
        coords = [[lonlat(r) for r in poly] for poly in polys]
        coords = [[r for r in poly if len(r) >= 4] for poly in coords]
        coords = [poly for poly in coords if poly]
        name = (rec.get("Elect_div") or "").strip()
        feats.append({"type": "Feature",
                      "properties": {"cd": re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-"), "n": name,
                                     "x": round(lx, places), "y": round(ly, places)},
                      "geometry": {"type": "MultiPolygon", "coordinates": coords} if len(coords) > 1
                      else {"type": "Polygon", "coordinates": coords[0]}})
    feats.sort(key=lambda f: f["properties"]["cd"])
    return feats


def main_au(zip_path=None):
    """Run by hand from the Mac Mini (or with --au-zip, offline): one request,
    robots.txt asked first (src/robots_guard.probe_refusal)."""
    os.makedirs(OUT, exist_ok=True)
    if zip_path:
        with open(zip_path, "rb") as handle:
            raw = handle.read()
    else:
        sys.path.insert(0, ROOT)
        from src import robots_guard
        why = robots_guard.probe_refusal(AU_ZIP, "au-boundaries")
        if why:
            print("au boundaries: robots.txt refuses {0}: {1}".format(AU_ZIP, why))
            return 3
        time.sleep(2.5)
        req = urllib.request.Request(AU_ZIP, headers={"User-Agent": CA_UA})
        with urllib.request.urlopen(req, timeout=600) as resp:
            raw = resp.read()
    dbf, shp, _prj = ca_from_zip(raw)
    write("au-fed", au_features(dbf, shp))
    return 0


# -- Brazil: the IBGE's state file, in SIRGAS 2000 degrees ----------------------

BR_ZIP = ("https://geoftp.ibge.gov.br/organizacao_do_territorio/malhas_territoriais/malhas_municipais/"
          "municipio_2024/Brasil/BR_UF_2024.zip")
BR_TOLERANCE = 1200.0        # metres, Douglas-Peucker, per shared arc: a state map at country scale
BR_MIN_AREA = 2.5e7          # m2: smaller islands are dropped (never a state's largest ring)
BR_PLACES = 3                # decimal places of a degree, about 100 m
BR_R = 6371008.8


def _br_sinu(ring):
    return [(BR_R * math.radians(lon) * math.cos(math.radians(lat)), BR_R * math.radians(lat)) for lon, lat in ring]


def _br_unsinu(x, y):
    lat = math.degrees(y / BR_R)
    return math.degrees(x / (BR_R * math.cos(math.radians(lat)))), lat


def br_features(dbf, shp, tol=BR_TOLERANCE, min_area=BR_MIN_AREA, places=BR_PLACES):
    """GeoJSON features {cd: 'SP', n: 'São Paulo', x, y} from the IBGE's state file (bytes)."""
    attrs = read_dbf(dbf)
    shapes = [[_br_sinu(r) for r in rings] for rings in read_shp(shp)]
    simple = topo_simplify(shapes, tol)

    def lonlat(ring):
        out = []
        for x, y in ring:
            lon, lat = _br_unsinu(x, y)
            p = [round(lon, places), round(lat, places)]
            if not out or p != out[-1]:
                out.append(p)
        if out and out[0] != out[-1]:
            out.append(out[0])
        return out
    feats = []
    for rec, rings in zip(attrs, simple):
        polys, main = polygons(rings, min_area)
        if not polys:
            continue
        lx, ly = _br_unsinu(*label_point(main))
        coords = [[lonlat(r) for r in poly] for poly in polys]
        coords = [[r for r in poly if len(r) >= 4] for poly in coords]
        coords = [poly for poly in coords if poly]
        feats.append({"type": "Feature",
                      "properties": {"cd": (rec.get("SIGLA_UF") or "").strip().upper(), "n": (rec.get("NM_UF") or "").strip(),
                                     "x": round(lx, places), "y": round(ly, places)},
                      "geometry": {"type": "MultiPolygon", "coordinates": coords} if len(coords) > 1
                      else {"type": "Polygon", "coordinates": coords[0]}})
    feats.sort(key=lambda f: f["properties"]["cd"])
    return feats


def main_br(zip_path=None):
    """Run by hand from the Mac Mini (or with --br-zip, offline): one request,
    robots.txt asked first (src/robots_guard.probe_refusal)."""
    os.makedirs(OUT, exist_ok=True)
    if zip_path:
        with open(zip_path, "rb") as handle:
            raw = handle.read()
    else:
        sys.path.insert(0, ROOT)
        from src import robots_guard
        why = robots_guard.probe_refusal(BR_ZIP, "br-boundaries")
        if why:
            print("br boundaries: robots.txt refuses {0}: {1}".format(BR_ZIP, why))
            return 3
        time.sleep(2.5)
        req = urllib.request.Request(BR_ZIP, headers={"User-Agent": CA_UA})
        with urllib.request.urlopen(req, timeout=600) as resp:
            raw = resp.read()
    dbf, shp, _prj = ca_from_zip(raw)
    write("br-uf", br_features(dbf, shp))
    return 0


# -- Germany: the Bundeswahlleiterin's Wahlkreis file, in WGS84 degrees ---------

DE_ZIP = ("https://www.bundeswahlleiterin.de/dam/jcr/556bec9c-be80-4818-a368-fe6596f15f08/"
          "btw25_geometrie_wahlkreise_shp_geo.zip")
DE_TOLERANCE = 180.0         # metres, Douglas-Peucker, per shared arc (the file is generalised already)
DE_MIN_AREA = 1.5e6          # m2: smaller islands are dropped (never a Wahlkreis's largest ring)
DE_PLACES = 4
DE_LAND = {"01": "SH", "02": "HH", "03": "NI", "04": "HB", "05": "NW", "06": "HE", "07": "RP", "08": "BW",
           "09": "BY", "10": "SL", "11": "BE", "12": "BB", "13": "MV", "14": "SN", "15": "ST", "16": "TH"}


def de_features(dbf, shp, tol=DE_TOLERANCE, min_area=DE_MIN_AREA, places=DE_PLACES):
    """GeoJSON features {cd: '001', n, ld: 'SH', x, y} from the Bundeswahlleiterin's file (bytes)."""
    attrs = read_dbf(dbf)
    shapes = [[_br_sinu(r) for r in rings] for rings in read_shp(shp)]
    simple = topo_simplify(shapes, tol)

    def lonlat(ring):
        out = []
        for x, y in ring:
            lon, lat = _br_unsinu(x, y)
            p = [round(lon, places), round(lat, places)]
            if not out or p != out[-1]:
                out.append(p)
        if out and out[0] != out[-1]:
            out.append(out[0])
        return out
    feats = []
    for rec, rings in zip(attrs, simple):
        polys, main = polygons(rings, min_area)
        if not polys:
            continue
        lx, ly = _br_unsinu(*label_point(main))
        coords = [[lonlat(r) for r in poly] for poly in polys]
        coords = [[r for r in poly if len(r) >= 4] for poly in coords]
        coords = [poly for poly in coords if poly]
        land = (rec.get("LAND_NR") or "").strip().zfill(2)
        feats.append({"type": "Feature",
                      "properties": {"cd": (rec.get("WKR_NR") or "").strip().zfill(3), "n": (rec.get("WKR_NAME") or "").strip(),
                                     "ld": DE_LAND.get(land, land), "x": round(lx, places), "y": round(ly, places)},
                      "geometry": {"type": "MultiPolygon", "coordinates": coords} if len(coords) > 1
                      else {"type": "Polygon", "coordinates": coords[0]}})
    feats.sort(key=lambda f: f["properties"]["cd"])
    return feats


def main_de(zip_path=None):
    """Run by hand from the Mac Mini (or with --de-zip, offline): one request,
    robots.txt asked first (src/robots_guard.probe_refusal)."""
    os.makedirs(OUT, exist_ok=True)
    if zip_path:
        with open(zip_path, "rb") as handle:
            raw = handle.read()
    else:
        sys.path.insert(0, ROOT)
        from src import robots_guard
        why = robots_guard.probe_refusal(DE_ZIP, "de-boundaries")
        if why:
            print("de boundaries: robots.txt refuses {0}: {1}".format(DE_ZIP, why))
            return 3
        time.sleep(2.5)
        req = urllib.request.Request(DE_ZIP, headers={"User-Agent": CA_UA})
        with urllib.request.urlopen(req, timeout=600) as resp:
            raw = resp.read()
    dbf, shp, _prj = ca_from_zip(raw)
    write("de-wk", de_features(dbf, shp))
    return 0


# -- Italy: ISTAT's collegi, in WGS84 UTM 32N metres ---------------------------

IT_ZIP = "https://www.istat.it/storage/Basi%20Geografiche%202022/Collegi_Elettorali_BasiGeografiche.zip"
IT_TOLERANCE = 450.0         # metres, Douglas-Peucker, per shared arc
IT_MIN_AREA = 3e6            # m2: smaller islands are dropped (never a collegio's largest ring)
IT_PLACES = 3                # decimal places of a degree, about 100 m
IT_LAYERS = (("it-camera", "CAMERA_CollegiUNINOMINALI_2020", "CU20_DEN"),
             ("it-senato", "SENATO_CollegiUNINOMINALI_2020", "SU20_DEN"))


def utm_inverse(x, y, zone=32, a=6378137.0, invf=298.257223563, k0=0.9996):
    """(lon, lat) in degrees from UTM metres, northern hemisphere (Snyder, Map
    Projections: A Working Manual, 1987, eq. 8-12 to 8-25)."""
    f = 1.0 / invf
    e2 = f * (2 - f)
    ep2 = e2 / (1 - e2)
    m = y / k0
    mu = m / (a * (1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256))
    e1 = (1 - math.sqrt(1 - e2)) / (1 + math.sqrt(1 - e2))
    p1 = (mu + (3 * e1 / 2 - 27 * e1 ** 3 / 32) * math.sin(2 * mu) + (21 * e1 ** 2 / 16 - 55 * e1 ** 4 / 32) * math.sin(4 * mu)
          + (151 * e1 ** 3 / 96) * math.sin(6 * mu) + (1097 * e1 ** 4 / 512) * math.sin(8 * mu))
    c1 = ep2 * math.cos(p1) ** 2
    t1 = math.tan(p1) ** 2
    n1 = a / math.sqrt(1 - e2 * math.sin(p1) ** 2)
    r1 = a * (1 - e2) / (1 - e2 * math.sin(p1) ** 2) ** 1.5
    d = (x - 500000.0) / (n1 * k0)
    lat = p1 - (n1 * math.tan(p1) / r1) * (d ** 2 / 2 - (5 + 3 * t1 + 10 * c1 - 4 * c1 ** 2 - 9 * ep2) * d ** 4 / 24
                                           + (61 + 90 * t1 + 298 * c1 + 45 * t1 ** 2 - 252 * ep2 - 3 * c1 ** 2) * d ** 6 / 720)
    lon = (d - (1 + 2 * t1 + c1) * d ** 3 / 6 + (5 - 2 * c1 + 28 * t1 - 3 * c1 ** 2 + 8 * ep2 + 24 * t1 ** 2) * d ** 5 / 120) / math.cos(p1)
    return math.degrees(lon) + (zone * 6 - 183), math.degrees(lat)


def it_features(dbf, shp, den_field, tol=IT_TOLERANCE, min_area=IT_MIN_AREA, places=IT_PLACES):
    """GeoJSON features {cd: 'piemonte-1-u03', n: 'Piemonte 1 - U03', x, y} from one ISTAT collegi layer (bytes)."""
    sys.path.insert(0, ROOT)
    from src import it_seat_results
    attrs = read_dbf(dbf)
    simple = topo_simplify(read_shp(shp), tol)

    def lonlat(ring):
        out = []
        for x, y in ring:
            lon, lat = utm_inverse(x, y)
            p = [round(lon, places), round(lat, places)]
            if not out or p != out[-1]:
                out.append(p)
        if out and out[0] != out[-1]:
            out.append(out[0])
        return out
    feats = []
    for rec, rings in zip(attrs, simple):
        den = (rec.get(den_field) or "").strip()
        hit = re.match(r"^(.*) - U(\d+)$", den)
        if not hit:
            continue
        polys, main = polygons(rings, min_area)
        if not polys:
            continue
        lx, ly = utm_inverse(*label_point(main))
        coords = [[lonlat(r) for r in poly] for poly in polys]
        coords = [[r for r in poly if len(r) >= 4] for poly in coords]
        coords = [poly for poly in coords if poly]
        feats.append({"type": "Feature",
                      "properties": {"cd": it_seat_results.key("", hit.group(1), int(hit.group(2))), "n": den,
                                     "x": round(lx, places), "y": round(ly, places)},
                      "geometry": {"type": "MultiPolygon", "coordinates": coords} if len(coords) > 1
                      else {"type": "Polygon", "coordinates": coords[0]}})
    feats.sort(key=lambda f: f["properties"]["cd"])
    return feats


def it_layer(raw, stem):
    """(dbf, shp) of the layer `stem` inside ISTAT's zip."""
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names = z.namelist()

        def part(ext):
            hit = [n for n in names if n.endswith("/" + stem + ext) or n == stem + ext]
            return z.read(hit[0]) if hit else b""
        return part(".dbf"), part(".shp")


def main_it(zip_path=None):
    """Run by hand from the Mac Mini (or with --it-zip, offline): one request,
    robots.txt asked first (src/robots_guard.probe_refusal)."""
    os.makedirs(OUT, exist_ok=True)
    if zip_path:
        with open(zip_path, "rb") as handle:
            raw = handle.read()
    else:
        sys.path.insert(0, ROOT)
        from src import robots_guard
        why = robots_guard.probe_refusal(IT_ZIP, "it-boundaries")
        if why:
            print("it boundaries: robots.txt refuses {0}: {1}".format(IT_ZIP, why))
            return 3
        time.sleep(2.5)
        req = urllib.request.Request(IT_ZIP, headers={"User-Agent": CA_UA})
        with urllib.request.urlopen(req, timeout=1800) as resp:
            raw = resp.read()
    for name, stem, den in IT_LAYERS:
        dbf, shp = it_layer(raw, stem)
        write(name, it_features(dbf, shp, den))
    return 0


# -- Switzerland: swisstopo's swissBOUNDARIES3D canton layer, in LV95 metres ----

CH_ZIP = ("https://data.geo.admin.ch/ch.swisstopo.swissboundaries3d/swissboundaries3d_2026-01/"
          "swissboundaries3d_2026-01_2056_5728.shp.zip")
CH_LAYER = "KANTONSGEBIET"
CH_TOLERANCE = 180.0         # metres, Douglas-Peucker, per shared arc: Basel-Stadt and Zug still read
CH_MIN_AREA = 1.5e5          # m2: smaller exclaves go (never a canton's largest ring)
# the BFS canton numbers (the election files' kanton_nummer) -> the two-letter abbreviation
CH_CANTONS = ("ZH", "BE", "LU", "UR", "SZ", "OW", "NW", "GL", "ZG", "FR", "SO", "BS", "BL", "SH", "AR", "AI",
              "SG", "GR", "AG", "TG", "TI", "VD", "VS", "NE", "GE", "JU")


def lv95_to_wgs84(e, n):
    """(lon, lat) from LV95 (E, N) metres: swisstopo's approximate formulas (about 1 m)."""
    y, x = (e - 2600000.0) / 1e6, (n - 1200000.0) / 1e6
    lam = 2.6779094 + 4.728982 * y + 0.791484 * y * x + 0.1306 * y * x * x - 0.0436 * y ** 3
    phi = 16.9023892 + 3.238272 * x - 0.270978 * y * y - 0.002528 * x * x - 0.0447 * y * y * x - 0.0140 * x ** 3
    return lam * 100.0 / 36.0, phi * 100.0 / 36.0


def ch_features(dbf, shp, tol=CH_TOLERANCE, min_area=CH_MIN_AREA, places=CA_PLACES):
    """GeoJSON features {cd: 'ZH', n: 'Zürich', x, y} from the canton layer (bytes)."""
    attrs = read_dbf(dbf)
    simple = topo_simplify(read_shp(shp), tol)

    def lonlat(ring):
        out = []
        for x, y in ring:
            lon, lat = lv95_to_wgs84(x, y)
            p = [round(lon, places), round(lat, places)]
            if not out or p != out[-1]:
                out.append(p)
        if out and out[0] != out[-1]:
            out.append(out[0])
        return out
    feats = []
    for rec, rings in zip(attrs, simple):
        num = int(rec.get("KANTONSNUM") or 0)
        polys, main = polygons(rings, min_area)
        if not polys or not 1 <= num <= len(CH_CANTONS):
            continue
        lx, ly = lv95_to_wgs84(*label_point(main))
        coords = [[lonlat(r) for r in poly] for poly in polys]
        coords = [[r for r in poly if len(r) >= 4] for poly in coords]
        coords = [poly for poly in coords if poly]
        feats.append({"type": "Feature",
                      "properties": {"cd": CH_CANTONS[num - 1], "n": (rec.get("NAME") or "").strip(),
                                     "x": round(lx, places), "y": round(ly, places)},
                      "geometry": {"type": "MultiPolygon", "coordinates": coords} if len(coords) > 1
                      else {"type": "Polygon", "coordinates": coords[0]}})
    feats.sort(key=lambda f: CH_CANTONS.index(f["properties"]["cd"]))
    return feats


def ch_from_zip(raw, layer=CH_LAYER):
    """The .dbf and .shp of one layer of the swissBOUNDARIES3D zip (it holds five)."""
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names = [n for n in z.namelist() if layer in n.upper()]

        def part(ext):
            hit = [n for n in names if n.lower().endswith(ext)]
            return z.read(hit[0]) if hit else b""
        return part(".dbf"), part(".shp")


def main_ch(zip_path=None):
    """Run by hand from the Mac Mini (or with --ch-zip, offline): one request,
    robots.txt asked first (src/robots_guard.probe_refusal)."""
    os.makedirs(OUT, exist_ok=True)
    if zip_path:
        with open(zip_path, "rb") as handle:
            raw = handle.read()
    else:
        sys.path.insert(0, ROOT)
        from src import robots_guard
        why = robots_guard.probe_refusal(CH_ZIP, "ch-boundaries")
        if why:
            print("ch boundaries: robots.txt refuses {0}: {1}".format(CH_ZIP, why))
            return 3
        time.sleep(2.5)
        req = urllib.request.Request(CH_ZIP, headers={"User-Agent": CA_UA})
        with urllib.request.urlopen(req, timeout=600) as resp:
            raw = resp.read()
    dbf, shp = ch_from_zip(raw)
    write("ch-cantons", ch_features(dbf, shp))
    return 0


# -- France: the 2010 circonscriptions, GeoJSON in WGS84 degrees --------------------

FR_URL = ("https://static.data.gouv.fr/resources/contours-geographiques-des-circonscriptions-legislatives/"
          "20240613-191520/circonscriptions-legislatives-p10.geojson")
FR_TOLERANCE = 300.0         # metres, Douglas-Peucker, per shared arc: Paris's seats are 2-3 km across; 1.3 MB
FR_MIN_AREA = 1.5e6          # m2: smaller islands are dropped (never a seat's largest ring)
FR_PLACES = 4


def fr_features(geo, tol=FR_TOLERANCE, min_area=FR_MIN_AREA, places=FR_PLACES):
    """GeoJSON features {cd: '01-04', n, d, x, y} from the data.gouv.fr file (parsed JSON)."""
    sys.path.insert(0, ROOT)
    from src import fr_seat_results as fs
    attrs, shapes = [], []
    for f in geo.get("features", []):
        g = f.get("geometry") or {}
        polys = g.get("coordinates") or []
        if g.get("type") == "Polygon":
            polys = [polys]
        elif g.get("type") != "MultiPolygon":
            continue
        rings = []
        for poly in polys:
            for k, r in enumerate(poly):
                ring = _br_sinu([(p[0], p[1]) for p in r])
                if len(ring) < 4:
                    continue
                if (signed_area(ring) > 0) == (k == 0):      # shapefile winding: outers clockwise, holes anticlockwise
                    ring = ring[::-1]
                rings.append(ring)
        attrs.append(f.get("properties") or {})
        shapes.append(rings)
    simple = topo_simplify(shapes, tol)

    def lonlat(ring):
        out = []
        for x, y in ring:
            lon, lat = _br_unsinu(x, y)
            p = [round(lon, places), round(lat, places)]
            if not out or p != out[-1]:
                out.append(p)
        if out and out[0] != out[-1]:
            out.append(out[0])
        return out
    feats = []
    for rec, rings in zip(attrs, simple):
        polys, main = polygons(rings, min_area)
        if not polys:
            continue
        code = (rec.get("codeCirconscription") or "").strip()
        cd = fs.seat_key(rec.get("codeDepartement") or code[:-2], code[-2:])
        lx, ly = _br_unsinu(*label_point(main))
        coords = [[lonlat(r) for r in poly] for poly in polys]
        coords = [[r for r in poly if len(r) >= 4] for poly in coords]
        coords = [poly for poly in coords if poly]
        feats.append({"type": "Feature",
                      "properties": {"cd": cd, "n": "{0} · {1}".format((rec.get("nomDepartement") or "").strip(),
                                                                       (rec.get("nomCirconscription") or "").strip()),
                                     "d": cd.split("-")[0], "x": round(lx, places), "y": round(ly, places)},
                      "geometry": {"type": "MultiPolygon", "coordinates": coords} if len(coords) > 1
                      else {"type": "Polygon", "coordinates": coords[0]}})
    feats.sort(key=lambda f: f["properties"]["cd"])
    return feats


def main_fr(path=None):
    """Offline only, from a copy downloaded by hand (--fr-file): data.gouv.fr's
    robots.txt disallows /resources, so the file is never fetched here."""
    if not path:
        print("fr boundaries: data.gouv.fr's robots.txt disallows {0}; download it from the dataset page in a "
              "browser and pass --fr-file".format(FR_URL))
        return 3
    os.makedirs(OUT, exist_ok=True)
    with open(path, "rb") as handle:
        raw = handle.read()
    write("fr-circ", fr_features(json.loads(raw.decode("utf-8"))))
    return 0


if __name__ == "__main__":
    if "--fr" in sys.argv:
        fp = sys.argv[sys.argv.index("--fr-file") + 1] if "--fr-file" in sys.argv else None
        sys.exit(main_fr(fp))
    if "--ch" in sys.argv:
        zp = sys.argv[sys.argv.index("--ch-zip") + 1] if "--ch-zip" in sys.argv else None
        sys.exit(main_ch(zp))
    if "--it" in sys.argv:
        zp = sys.argv[sys.argv.index("--it-zip") + 1] if "--it-zip" in sys.argv else None
        sys.exit(main_it(zp))
    if "--de" in sys.argv:
        zp = sys.argv[sys.argv.index("--de-zip") + 1] if "--de-zip" in sys.argv else None
        sys.exit(main_de(zp))
    if "--br" in sys.argv:
        zp = sys.argv[sys.argv.index("--br-zip") + 1] if "--br-zip" in sys.argv else None
        sys.exit(main_br(zp))
    if "--au" in sys.argv:
        zp = sys.argv[sys.argv.index("--au-zip") + 1] if "--au-zip" in sys.argv else None
        sys.exit(main_au(zp))
    if "--us" in sys.argv:
        zp = sys.argv[sys.argv.index("--us-zip") + 1] if "--us-zip" in sys.argv else None
        sys.exit(main_us(zp))
    if "--ca" in sys.argv:
        zp = sys.argv[sys.argv.index("--ca-zip") + 1] if "--ca-zip" in sys.argv else None
        sys.exit(main_ca(zp))
    sys.exit(main())
