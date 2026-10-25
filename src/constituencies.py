"""Constituencies (Christopher, 25 October 2026): a map of every seat with who
represents it at each level, and a page per Westminster seat with its results
history.

    write(site_dir, conn) -> (index path, seat pages written)

The index (round 5 mock-ups): layer tabs (Westminster, Holyrood, Senedd,
Stormont, Councils), the party totals for that layer (T3, a chamber of dots), a Leaflet
map with a side panel for the clicked seat, then the sortable table. The UK
and Ireland only: Ireland and the Isle of Man are drawn grey for context.

A seat page: our own vote-share chart (lines, majority, or a table) over the
seat's unbroken single-member run, At a glance (the seat's facts), where it
is, who represents it (the people), every result we hold, its MPs, and the
MP's 5CA lines.

Sources: Members API tables (members, member_seat) for the sitting MP and
majority; seat_results (tools/pull_seat_results.py) for history; sp_members,
sd_members, ni_members for devolved members; data/geo (tools/
fetch_boundaries.py, ONS OGL and Natural Earth) for the shapes, served from
/geo/. A seat's Holyrood or Senedd constituency and its council are the ones
holding the seat's centre point. An Assembly constituency has the same area
as the Westminster seat ("East Belfast" is "Belfast East").
"""

from __future__ import annotations

import html
import json
import os
import re
import shutil
import unicodedata

e = lambda t: html.escape(str(t if t is not None else ""), quote=True)       # noqa: E731

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEO = os.path.join(ROOT, "data", "geo")
GENERAL_ELECTION = "2024-07-04"     # a later member_seat date is a by-election
SERVED = ("westminster", "holyrood", "senedd", "councils", "context")


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", (name or "").lower()).strip("-")


def norm(name):
    s = unicodedata.normalize("NFKD", (name or "").lower().replace("&", "and"))
    s = "".join(ch for ch in s if not unicodedata.combining(ch))       # "Glyndŵr" = "Glyndwr"
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s).split())


# The Assembly still sits on the 2008 constituencies; Westminster redrew Northern
# Ireland in 2024 and renamed one seat. The rest keep their names, with small
# boundary changes, so a Westminster seat's MLAs are those of the Assembly seat
# it grew from.
NI_ASSEMBLY = {"belfast south and mid down": "south belfast"}


def ni_key(name):
    """'Belfast East' and 'East Belfast' are one seat."""
    n = norm(name)
    return " ".join(sorted(NI_ASSEMBLY.get(n, n).split()))


# -- parties -------------------------------------------------------------------

def colour(party):
    from src import parties
    c = parties.info(party)[0]
    if c != parties.DEFAULT or not party:
        return c
    p = party.lower()
    for key, name in (("labour", "Labour"), ("conservative", "Conservative"), ("liberal democrat", "Liberal Democrat"),
                      ("green", "Green Party"), ("reform", "Reform UK"), ("alliance", "Alliance"),
                      ("social democratic", "Social Democratic & Labour Party"), ("independent", "Independent")):
        if key in p:
            return parties.info(name)[0]
    return c


def family(p):
    s = (p or "").lower()
    if "social democratic and labour" in s or "social democratic & labour" in s:      # before "labour"
        return "SDLP"
    if "labour" in s:
        return "Labour"
    if "conservative" in s or ("unionist" in s and "ulster" not in s and "democratic" not in s and "traditional" not in s):
        return "Conservative"
    if "liberal" in s or "social democratic party" in s or s.startswith("sdp") or s == "alliance (sdp-liberal)":
        return "Lib Dem / Liberal"
    if "ukip" in s or "independence party" in s or "brexit" in s or "reform" in s:
        return "Reform / UKIP"
    if "green" in s:
        return "Green"
    if "scottish national" in s or s == "snp":
        return "SNP"
    if "plaid" in s:
        return "Plaid Cymru"
    if "workers party" in s:
        return "Workers Party"
    if "sinn" in s:
        return "Sinn Féin"
    if "democratic unionist" in s:
        return "DUP"
    if "ulster unionist" in s:
        return "UUP"
    if s.startswith("alliance"):
        return "Alliance"
    if s.startswith("independent") or s == "speaker":
        return "Independent"
    return "Others"


def family_colours():
    return {"Conservative": colour("Conservative"), "Labour": colour("Labour"), "Lib Dem / Liberal": colour("Liberal Democrat"),
            "Reform / UKIP": colour("Reform UK"), "Green": colour("Green Party"), "SNP": colour("Scottish National Party"),
            "Plaid Cymru": colour("Plaid Cymru"), "Workers Party": colour("Workers Party of Britain"),
            "Sinn Féin": colour("Sinn Féin"), "DUP": colour("Democratic Unionist Party"), "SDLP": colour("Social Democratic & Labour Party"),
            "UUP": colour("Ulster Unionist Party"), "Alliance": colour("Alliance"), "Independent": "#6E7378", "Others": "#BFC4CA"}


SHORT = {"Lib Dem / Liberal": "Lib Dem", "Reform / UKIP": "Reform", "Workers Party": "Workers", "Plaid Cymru": "Plaid"}


def order_key(label):
    year = int(re.search(r"\d{4}", label).group(0))
    return year + {"Jan": .1, "Feb": .2, "Oct": .8, "Dec": .9}.get(label[:3], .5)


# -- geometry ------------------------------------------------------------------

def _load(name):
    try:
        with open(os.path.join(GEO, name + ".geojson"), encoding="utf-8") as handle:
            return json.load(handle)["features"]
    except (OSError, ValueError, KeyError):
        return []


def _polys(geom):
    return geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]


def centre(geom):
    ring = max((p[0] for p in _polys(geom)), key=len)
    return sum(x for x, _y in ring) / len(ring), sum(y for _x, y in ring) / len(ring)


def inside(pt, geom):
    x, y = pt
    for poly in _polys(geom):
        ring, hit, j = poly[0], False, len(poly[0]) - 1
        for i in range(len(ring)):
            xi, yi = ring[i][:2]
            xj, yj = ring[j][:2]
            if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
                hit = not hit
            j = i
        if hit:
            return True
    return False


def holding(pt, features, key):
    for f in features:
        if inside(pt, f["geometry"]):
            return f["properties"].get(key)
    return None


# -- data ----------------------------------------------------------------------

def westminster(conn):
    rows = []
    for mid, name, party, seat, majority, electorate, turnout, result, date in conn.execute(
            "SELECT m.id, m.name, m.party, m.seat, s.majority, s.electorate, s.turnout, s.result, s.election_date "
            "FROM members m LEFT JOIN member_seat s ON s.member_id = m.id WHERE m.current_mp = 1 AND m.seat IS NOT NULL ORDER BY m.seat"):
        rows.append({"seat": seat, "slug": slug(seat), "mid": str(mid), "mp": name, "party": party, "maj": majority,
                     "el": electorate, "to": turnout, "res": result or "", "date": (date or "")[:10]})
    return rows


def devolved(conn):
    out = {"holyrood": [], "senedd": [], "stormont": []}
    try:
        for pid, name, pref, party, seat in conn.execute(
                "SELECT person_id, name, preferred_name, party, constituency FROM sp_members WHERE is_current = 1"):
            full = (pref or name.split(", ", 1)[-1]) + " " + name.split(", ", 1)[0] if ", " in (name or "") else name
            out["holyrood"].append({"seat": seat or "", "name": full, "party": party or "No party", "href": "/politicians/msps/{0}.html".format(pid)})
    except Exception:                                       # noqa: BLE001
        pass
    try:
        for pid, name, party, post in conn.execute("SELECT person_id, name, party, post FROM sd_members WHERE end_date IS NULL OR end_date = ''"):
            out["senedd"].append({"seat": post or "", "name": name, "party": party, "href": "/politicians/ms/{0}.html".format(pid)})
    except Exception:                                       # noqa: BLE001
        pass
    try:
        latest = conn.execute("SELECT MAX(last_seen) FROM ni_members").fetchone()[0] or ""
        for pid, name, party, seat in conn.execute(
                "SELECT person_id, COALESCE(display_name, name), party, constituency FROM ni_members "
                "WHERE last_seen = '' OR last_seen IS NULL OR last_seen >= date(?, '-14 day')", (latest,)):
            out["stormont"].append({"seat": seat or "", "name": name, "party": party, "href": "/politicians/mlas/{0}.html".format(pid)})
    except Exception:                                       # noqa: BLE001
        pass
    for k in out:
        out[k].sort(key=lambda r: (r["seat"], r["name"]))
    return out


def history(conn):
    """{seat code: {election: [row, ...] by position}} from seat_results (empty if not pulled)."""
    out = {}
    try:
        for cur, el, cand, party, votes, share, change, pos, won, electorate, turnout, maj, src, url in conn.execute(
                "SELECT current, election, candidate, party, votes, share, change, position, elected, electorate, turnout, "
                "majority, source, url FROM seat_results ORDER BY current, election, position"):
            out.setdefault(cur, {}).setdefault(el, []).append(
                {"cand": cand, "p": party, "v": votes, "s": share, "ch": change, "pos": pos, "won": won,
                 "el": electorate, "to": turnout, "mj": maj, "src": src, "url": url})
    except Exception:                                       # noqa: BLE001
        pass
    return out


def unbroken(every, ladder):
    """every, newest first, up to the first general election the seat missed."""
    out, last = [], None
    for label in reversed(every):
        k = ladder.get(label)
        if last is not None and k is not None and k != last - 1:
            break
        out.append(label)
        last = k
    return out


def seat_story(by, ladder=None):
    """What a seat's results say: the chart's run, winners, holders, last 10 winners.

    ladder: {election: index} over every general election we hold, so a seat
    that did not exist for a while (Leeds East, 1918-1955) breaks its run there.
    """
    fc = family_colours()
    every = sorted((k for k in by if "notional" not in k), key=order_key)
    recent = unbroken(every, ladder or {})
    elections, uncontested = [], []
    for label in recent:
        if sum(1 for r in by[label] if r["won"]) != 1:
            break
        if all(r["v"] is None for r in by[label]):
            uncontested.append(label)
            continue
        elections.insert(0, label)
    series, winners, names, majs = {}, {}, {}, {}
    for label in elections:
        rows = by[label]
        tot = sum(r["v"] or 0 for r in rows)
        fam = {}
        for r in rows:
            share = r["s"] if r["s"] is not None else (100.0 * (r["v"] or 0) / tot if tot else 0)
            fam[family(r["p"])] = round(fam.get(family(r["p"]), 0) + share, 1)
        series[label] = fam
        w = rows[0]
        winners[label], names[label] = family(w["p"]), w["cand"]
        majs[label] = [w["mj"], round(100.0 * w["mj"] / w["to"], 1) if w["mj"] and w["to"] else None]
    names = {k: names[k] for k in elections}
    shown = [f for f in fc if any(series[x].get(f, 0) >= 5 for x in elections)]
    # unbroken runs by one party, newest first, through the single-member era
    runs = []
    for label in recent:
        won = [r for r in by[label] if r["won"]]
        if len(won) != 1:
            break
        f = family(won[0]["p"])
        if runs and runs[-1][0] == f:
            runs[-1][1] = label
        else:
            runs.append([f, label, label])
    strip = [[x, fc[family(by[x][0]["p"])]] for x in every[-10:]]
    return {"every": every, "chart": {"el": elections, "fam": shown, "col": {f: fc[f] for f in shown}, "sh": series,
                                      "win": winners, "wname": names, "maj": majs},
            "uncontested": uncontested, "runs": runs, "strip": strip}


def chips(site_dir):
    from src import politicians
    return politicians.fiveca_chips(site_dir)


def ladder_of(hist):
    labels = {k for by in hist.values() for k in by if "notional" not in k}
    return {k: i for i, k in enumerate(sorted(labels, key=order_key))}


def map_data(rows, dv, hist, ladder):
    """SEATS (by ONS code, for the map and its side panel) and DEV (Holyrood, Senedd, regions)."""
    fc = family_colours()
    pcon, hol, sen = _load("westminster"), _load("holyrood"), _load("senedd")
    regions, councils = _load("holyrood-regions"), _load("councils")
    by_name = {norm(r["seat"]): r for r in rows}

    def member(m):
        return [m["name"], m["party"], m["href"], colour(m["party"])]
    mlas, msp_by, ms_by = {}, {}, {}
    for m in dv["stormont"]:
        mlas.setdefault(ni_key(m["seat"]), []).append(member(m))
    for m in dv["holyrood"]:      # the store shortens one region: "Central Scot and Lothians West"
        msp_by.setdefault(norm(m["seat"]).replace("central scot and", "central scotland and"), []).append(member(m))
    for m in dv["senedd"]:
        ms_by.setdefault(norm(m["seat"]), []).append(member(m))
    dev = {"hol": {}, "sen": {}, "reg": {}}
    for f in hol:
        p = f["properties"]
        region = holding(centre(f["geometry"]), regions, "n")
        m = msp_by.get(norm(p["n"]), [])
        dev["hol"][p["cd"]] = {"n": p["n"], "m": m, "r": region, "c": m[0][3] if m else "#ccc"}
        if region:
            dev["reg"][region] = msp_by.get(norm(region), [])
    for f in sen:
        p = f["properties"]
        m = ms_by.get(norm(p["n"]), [])
        tally = {}
        for x in m:
            tally[x[1]] = tally.get(x[1], 0) + 1
        top = max(tally, key=tally.get) if tally else None
        dev["sen"][p["cd"]] = {"n": p["n"], "m": m, "c": colour(top) if top else "#ccc"}
    nations = {"E": "England", "S": "Scotland", "W": "Wales", "N": "Northern Ireland"}
    seats, stories = {}, {}
    for f in pcon:
        cd, name = f["properties"]["cd"], f["properties"].get("n")
        r = by_name.get(norm(name))
        if not r:
            continue
        x, y = f["properties"].get("x"), f["properties"].get("y")
        pt = (x, y) if x is not None and y is not None else centre(f["geometry"])
        by = hist.get(cd, {})
        story = seat_story(by, ladder) if by else None
        stories[cd] = story
        r24 = by.get("2024", [])
        tot = sum(x["v"] or 0 for x in r24) or 1
        top = []
        for x in r24[:4]:
            fam = family(x["p"])
            top.append([fc[fam], SHORT.get(fam, fam) if fam != "Others" else (x["p"] or "Other")[:22],
                        round(x["s"] if x["s"] is not None else 100.0 * (x["v"] or 0) / tot, 1), x["cand"]])
        n19 = by.get("2019 notional", [])
        f19, f24 = (family(n19[0]["p"]) if n19 else None), (family(r24[0]["p"]) if r24 else None)
        d = []
        if cd[0] == "S":
            d = ["hol", holding(pt, hol, "cd")]
        elif cd[0] == "W":
            d = ["sen", holding(pt, sen, "cd")]
        seats[cd] = {"n": r["seat"], "s": r["slug"], "mp": r["mp"], "mid": r["mid"], "pt": r["party"], "c": colour(r["party"]),
                     "maj": r["maj"], "to": round(100.0 * r["to"] / r["el"]) if r.get("el") and r.get("to") else None,
                     "la": holding(pt, councils, "n"), "nat": nations.get(cd[0], ""),
                     "mla": mlas.get(ni_key(r["seat"]), []) if cd[0] == "N" else [],
                     "top": top, "strip": story["strip"] if story else [],
                     "since": story["runs"][0][1] if story and story["runs"] else None,
                     "gain": f19 if f19 and f24 and f19 != f24 else None,
                     "first": story["every"][0] if story and story["every"] else None, "d": d if d and d[1] else [],
                     "by": [r["date"], r["res"]] if r.get("date") and r["date"] != GENERAL_ELECTION else None}
    return seats, dev, stories


CSS = """
.cs-bar { display:flex; flex-wrap:wrap; gap:.5rem; align-items:center; background:#fff; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; padding:.55rem .7rem; margin-bottom:.75rem; }
.cs-bar input, .cs-bar select { font:500 .86rem Roboto, sans-serif; border:1.5px solid #D6E4FD; border-radius:999px; padding:.45rem .9rem; background:#fff; }
.cs-bar input { flex:1; min-width:14rem; }
.cs-seg { display:inline-flex; background:#EEF1F6; border-radius:999px; padding:3px; gap:2px; }
.cs-seg button { border:0; background:none; font:700 .8rem Roboto, sans-serif; color:#5F6670; padding:.42rem .75rem; border-radius:999px; cursor:pointer; }
.cs-seg button.on { background:#fff; color:#4285f4; box-shadow:0 1px 2px #0002; }
.cs-tot { background:#fff; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; padding:.65rem .8rem; margin-bottom:.75rem; display:grid; gap:.45rem; }
.cs-tot .h { display:flex; gap:.6rem; align-items:baseline; flex-wrap:wrap; } .cs-tot .h b { font:900 1rem Roboto, sans-serif; } .cs-tot .h span { color:#8A9097; font-size:.8rem; }
.cs-hemiw { display:grid; grid-template-columns:15rem minmax(0,1fr); gap:1rem; align-items:center; } .cs-hemi { width:100%; display:block; }
@media (max-width: 700px) { .cs-hemiw { grid-template-columns:1fr; } .cs-hemi { max-width:15rem; } }
.cs-chips { display:flex; flex-wrap:wrap; gap:.4rem; } .cs-chips span { display:inline-flex; gap:.4rem; align-items:center; padding:.25rem .6rem; border-radius:999px; background:#F4F7FC; font-size:.82rem; }
.cs-chips i { width:.6rem; height:.6rem; border-radius:2px; display:inline-block; }
.cs-mapwrap { display:grid; grid-template-columns:minmax(0,1fr) 19rem; gap:.75rem; margin-bottom:1rem; }
#cs-map { height:38rem; border-radius:14px; background:#dbe7f3; }
.cs-leg { display:flex; flex-wrap:wrap; gap:.75rem; font-size:.76rem; color:#5F6670; margin-top:.4rem; } .cs-leg i { display:inline-block; width:.62rem; height:.62rem; border-radius:2px; margin-right:.3rem; vertical-align:-1px; }
.cs-panel { background:#fff; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; padding:.85rem; display:grid; gap:.5rem; align-content:start; font-size:.84rem; max-height:38rem; overflow:auto; }
.cs-panel h3 { margin:0; font:900 1.05rem Roboto, sans-serif; } .cs-mu { color:#8A9097; } .cs-panel a { color:#2F6FE0; font-weight:700; text-decoration:none; }
.cs-lvl { font:700 .64rem Roboto, sans-serif; letter-spacing:.1em; color:#8A9097; text-transform:uppercase; margin-top:.25rem; }
.cs-who { display:grid; grid-template-columns:2.4rem minmax(0,1fr) auto; gap:.6rem; align-items:center; }
.cs-av { width:2.4rem; height:2.4rem; border-radius:50%; display:grid; place-items:center; color:#fff; font:900 .8rem Roboto, sans-serif; text-shadow:0 0 2px #0006; }
.cs-rp { display:grid; grid-template-columns:.62rem minmax(0,1fr); gap:.45rem; align-items:start; } .cs-rp > i { width:.62rem; height:.62rem; border-radius:2px; margin-top:.3rem; }
.cs-bar2 { display:flex; height:.75rem; border-radius:4px; overflow:hidden; gap:2px; } .cs-bar2 i { display:block; height:100%; }
.cs-hist { display:flex; gap:2px; } .cs-hist i { flex:1; height:.85rem; border-radius:2px; }
.cs-btns { display:flex; gap:.4rem; } .cs-btns a { flex:1; text-align:center; padding:.45rem; border-radius:8px; background:#EEF1F6; font-size:.78rem; }
.cs-badge { display:inline-block; font:700 .68rem Roboto, sans-serif; padding:.12rem .45rem; border-radius:999px; background:#FFF3CD; color:#6b5300; }
.cs-wrap { background:#fff; border-radius:16px; box-shadow:0 1px 3px #2B2F3314; overflow-x:auto; }
table.cs { border-collapse:collapse; width:100%; font-size:.88rem; min-width:42rem; }
.cs th { font:700 .66rem Roboto, sans-serif; letter-spacing:.08em; text-transform:uppercase; color:#8A9097; text-align:left; padding:.65rem .8rem; border-bottom:1px solid #E3E8F0; cursor:pointer; white-space:nowrap; }
.cs td { padding:.6rem .8rem; border-bottom:1px solid #EEF1F6; }
.cs td a { color:#20242a; font-weight:700; text-decoration:none; } .cs td a:hover { color:#2F6FE0; }
.cs td.n, .cs th.n { font-variant-numeric:tabular-nums; text-align:right; } .cs .mg { color:#B80000; font-weight:700; }
.cs-sw { display:inline-block; width:.6rem; height:.6rem; border-radius:2px; margin-right:.35rem; }
.cs-chip { font:700 .72rem Roboto, sans-serif; padding:.2rem .45rem; border-radius:5px; background:#EEF1F6; color:#5F6670; }
.cs-chip.s2, .cs-chip.s1 { background:#E9F6EA; color:#2E7D32; } .cs-chip.sm1, .cs-chip.sm2 { background:#FCEBEA; color:#B23A35; }
.cs-note, .cs-foot { color:#8A9097; font-size:.8rem; } .cs-foot a { color:#2F6FE0; }
.sp-card { background:#fff; border-radius:16px; box-shadow:0 1px 3px #2B2F3314; padding:1rem 1.15rem; display:grid; gap:.5rem; align-content:start; min-width:0; }
.sp-card a { color:#2F6FE0; font-weight:700; text-decoration:none; }
.sp-card h3 { margin:0; font:900 1rem Roboto, sans-serif; display:flex; justify-content:space-between; align-items:center; gap:.5rem; flex-wrap:wrap; }
.sp-row3 { display:grid; grid-template-columns:1.2fr 1fr 1fr; gap:.85rem; margin:.85rem 0; }
.sp-two { display:grid; grid-template-columns:minmax(0,1.3fr) minmax(0,1fr); gap:.85rem; align-items:start; }
.sp-kv { width:100%; border-collapse:collapse; font-size:.86rem; } .sp-kv td { padding:.4rem .3rem; border-bottom:1px solid #EEF1F6; vertical-align:top; } .sp-kv td:first-child { color:#8A9097; width:6.5rem; }
#sp-mini { height:15rem; border-radius:10px; background:#dbe7f3; }
.sp-chart { position:relative; } .sp-chart svg { width:100%; height:auto; display:block; overflow:visible; }
.sp-tip { position:absolute; pointer-events:none; background:#fff; border:1px solid #E3E8F0; box-shadow:0 4px 14px #0002; border-radius:8px; padding:.5rem .65rem; font-size:.78rem; min-width:11rem; display:none; z-index:5; }
.sp-tip b { display:block; margin-bottom:.25rem; } .sp-tip div { display:flex; justify-content:space-between; gap:.75rem; } .sp-tip i { display:inline-block; width:.5rem; height:.5rem; border-radius:2px; margin-right:.3rem; }
details.sp-el { border-top:1px solid #EEF1F6; padding:.4rem 0; } details.sp-el summary { cursor:pointer; font-size:.84rem; }
.sp-gain { font:700 .64rem Roboto, sans-serif; background:#FFF3CD; color:#6b5300; border-radius:4px; padding:.05rem .35rem; margin-left:.25rem; }
.cs tr.won td { font-weight:700; } .cs tr.sum td { color:#8A9097; }
@media (max-width: 900px) { .cs-mapwrap, .sp-two, .sp-row3 { grid-template-columns:1fr; } #cs-map { height:26rem; } }
"""

COMMON_JS = r"""
function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
function getJSON(u){ return fetch(u).then(function(r){ return r.json(); }); }
var LAND = {color:'#b9c1cc', weight:.6, fillColor:'#E3E7EC', fillOpacity:1};
var NOTE = {'Ireland':'Ireland · a separate state', 'Isle of Man':'Isle of Man · Crown Dependency, governed by Tynwald'};
"""

INDEX_JS = r"""
(function(){
  var D = window.CS, SEATS = D.seats, DEV = D.dev, G = {}, map, layers = [], lyr = 'pcon', mode = 'party';
  var TAB = {pcon:'westminster', hol:'holyrood', sen:'senedd', ni:'stormont', lad:'councils'};
  function norm(s){ return String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, ''); }
  function majCol(m){ return m == null ? '#ccc' : m < 1000 ? '#B80000' : m < 5000 ? '#F28B82' : m < 10000 ? '#FAD2CF' : '#E8F0FE'; }
  function ini(n){ return String(n || '').replace(/^(Mr|Mrs|Ms|Miss|Dr|Sir|Dame) /, '').split(' ').filter(Boolean).map(function(w){ return w[0]; }).slice(0, 2).join(''); }
  function short(p){ return String(p).replace('Scottish National Party','SNP').replace('Democratic Unionist Party','DUP').replace('Social Democratic & Labour Party','SDLP').replace('Social Democratic and Labour Party','SDLP').replace('Traditional Unionist Voice','TUV').replace('Ulster Unionist Party','UUP').replace('Scottish Conservative and Unionist Party','Scottish Conservative').replace('No Party Affiliation','No party'); }
  function rep(c, name, role, party, href){ return '<div class="cs-rp"><i style="background:' + c + '"></i><span>' + (href ? '<a href="' + esc(href) + '">' + esc(name) + '</a>' : '<b>' + esc(name) + '</b>') + ' ' + role + '<br><small class="cs-mu">' + esc(party) + '</small></span></div>'; }
  function panel(h){ document.getElementById('cs-panel').innerHTML = h; }

  // ---- totals ----
  function totals(){
    var el = document.getElementById('cs-tot'), t = {}, pc = {}, label, coop = 0;
    function add(p, c){ p = p === 'Labour (Co-op)' ? 'Labour' : p; t[p] = (t[p] || 0) + 1; pc[p] = pc[p] || c; }
    if (lyr === 'pcon') { Object.keys(SEATS).forEach(function(k){ var s = SEATS[k]; add(s.pt, s.c); if (s.pt === 'Labour (Co-op)') coop++; }); label = 'MPs'; }
    else if (lyr === 'hol') { Object.keys(DEV.hol).forEach(function(k){ DEV.hol[k].m.forEach(function(m){ add(m[1], m[3]); }); }); Object.keys(DEV.reg).forEach(function(k){ DEV.reg[k].forEach(function(m){ add(m[1], m[3]); }); }); label = 'MSPs'; }
    else if (lyr === 'sen') { Object.keys(DEV.sen).forEach(function(k){ DEV.sen[k].m.forEach(function(m){ add(m[1], m[3]); }); }); label = 'MSs'; }
    else if (lyr === 'ni') { Object.keys(SEATS).forEach(function(k){ SEATS[k].mla.forEach(function(m){ add(m[1], m[3]); }); }); label = 'MLAs'; }
    else { el.innerHTML = '<div class="h"><b>361 councils</b><span>Councillors by party: Democracy Club\'s open data, still to add</span></div>'; return; }
    var rows = Object.keys(t).map(function(p){ return [p, pc[p], t[p]]; }).sort(function(a, b){ return b[2] - a[2]; });
    var total = rows.reduce(function(a, r){ return a + r[2]; }, 0);
    // T3 (Christopher, 25 October 2026): the chamber as a hemicycle of dots, largest party from the left, with the counts beside it
    var rings = Math.max(4, Math.round(Math.sqrt(total / 3.2))), R0 = 40, R1 = 118, radii = [], seats = [], cols = [];
    for (var r = 0; r < rings; r++) radii.push(R0 + (R1 - R0) * r / (rings - 1));
    var circ = radii.reduce(function(a, x){ return a + x; }, 0), placed = 0;
    radii.forEach(function(rad, k){ var m = k === rings - 1 ? total - placed : Math.round(total * rad / circ); placed += m;
      for (var i = 0; i < m; i++) seats.push([Math.PI * (1 - (m === 1 ? .5 : i / (m - 1))), rad]); });
    seats.sort(function(a, b){ return b[0] - a[0]; });
    rows.forEach(function(x){ for (var i = 0; i < x[2]; i++) cols.push(x[1]); });
    var dot = Math.max(1.6, Math.min(5, 82 / Math.sqrt(total)));
    var svg = '<svg viewBox="-125 -125 250 130" class="cs-hemi" role="img" aria-label="' + total + ' ' + label + ' by party">' + seats.map(function(x, i){
      return '<circle cx="' + (x[1] * Math.cos(x[0])).toFixed(1) + '" cy="' + (-x[1] * Math.sin(x[0])).toFixed(1) + '" r="' + dot + '" fill="' + cols[i] + '"/>'; }).join('') +
      '<text x="0" y="-6" text-anchor="middle" font-size="22" font-weight="900" fill="#20242a">' + total + '</text></svg>';
    el.innerHTML = '<div class="cs-hemiw">' + svg + '<div style="display:grid;gap:.45rem"><div class="h"><b>' + total + ' ' + label + '</b><span>' + (Math.floor(total / 2) + 1) + ' for a majority' + (coop ? ' · Labour includes ' + coop + ' Labour Co-op' : '') + '</span></div>' +
      '<div class="cs-chips">' + rows.map(function(r){ return '<span><i style="background:' + r[1] + '"></i>' + esc(short(r[0])) + ' <b>' + r[2] + '</b></span>'; }).join('') + '</div></div></div>';
  }

  // ---- side panel ----
  function panelSeat(cd){
    var s = SEATS[cd]; if (!s) return;
    var mp = String(s.mp).replace(/^(Mr|Mrs|Ms|Miss|Dr) /, ''), top = s.top, lead = top.length > 1 ? (top[0][2] - top[1][2]).toFixed(1) : null;
    var h = '<div><h3>' + esc(s.n) + '</h3><span class="cs-mu">' + esc(s.nat) + (s.la ? ' · ' + esc(s.la) : '') + '</span></div>';
    h += '<div class="cs-who"><span class="cs-av" style="background:' + s.c + '">' + esc(ini(mp)) + '</span><span><a href="/politicians/mps/' + s.mid + '.html">' + esc(mp) + '</a> MP<br><small class="cs-mu">' + esc(s.pt) + '</small></span><span></span></div>';
    if (s.by) h += '<span><span class="cs-badge">By-election ' + esc(new Date(s.by[0]).toLocaleDateString('en-GB', {day:'numeric', month:'long', year:'numeric'})) + (s.by[1] ? ' · ' + esc(s.by[1]) : '') + '</span></span>';
    else if (s.gain) h += '<span><span class="cs-badge">Gained from ' + esc(s.gain) + ' in 2024</span></span>';
    else if (s.since) h += '<span class="cs-mu">Held by the same party since ' + esc(s.since) + '</span>';
    if (top.length) {
      h += '<div class="cs-lvl">2024 general election</div><div class="cs-bar2">' + top.map(function(t){ return '<i title="' + esc(t[1]) + ' ' + t[2] + '%" style="width:' + t[2] + '%;background:' + t[0] + '"></i>'; }).join('') + '<i style="flex:1;background:#EEF1F6"></i></div>';
      h += top.slice(0, 3).map(function(t){ return '<div class="cs-rp"><i style="background:' + t[0] + '"></i><span style="display:flex;justify-content:space-between;gap:.4rem"><span>' + esc(t[1]) + ' <small class="cs-mu">' + esc(t[3]) + '</small></span><b>' + t[2] + '%</b></span></div>'; }).join('');
    }
    if (s.maj != null && !s.by) h += '<span class="cs-mu">Majority <b style="color:#20242a">' + s.maj.toLocaleString('en-GB') + '</b>' + (lead ? ' (' + lead + ' points)' : '') + (s.to ? ' · turnout ' + s.to + '%' : '') + '</span>';
    if (s.strip.length > 1) h += '<div class="cs-lvl">Who won, last ' + s.strip.length + ' elections</div><div class="cs-hist">' + s.strip.map(function(x){ return '<i title="' + esc(x[0]) + '" style="background:' + x[1] + '"></i>'; }).join('') + '</div>' +
      '<span class="cs-mu" style="display:flex;justify-content:space-between;font-size:.7rem"><span>' + esc(s.strip[0][0]) + '</span><span>Results back to ' + esc(s.first) + '</span><span>' + esc(s.strip[s.strip.length - 1][0]) + '</span></span>';
    var also = '';
    if (s.d.length && s.d[0] === 'hol' && DEV.hol[s.d[1]]) { var hh = DEV.hol[s.d[1]]; also += hh.m.map(function(m){ return rep(m[3], m[0], 'MSP', hh.n + ' · ' + m[1], m[2]); }).join('') + '<span class="cs-mu" style="font-size:.76rem">Plus ' + (DEV.reg[hh.r] || []).length + ' regional MSPs for ' + esc(hh.r) + '</span>'; }
    if (s.d.length && s.d[0] === 'sen' && DEV.sen[s.d[1]]) { var ss = DEV.sen[s.d[1]]; also += '<div class="cs-rp"><i style="background:' + ss.c + '"></i><span><b>' + ss.m.length + ' MSs</b> for ' + esc(ss.n) + '<br><small class="cs-mu">' + ss.m.map(function(m){ return '<a href="' + esc(m[2]) + '">' + esc(m[0]) + '</a>'; }).join(', ') + '</small></span></div>'; }
    if (s.mla.length) also += '<div class="cs-rp"><i style="background:#999"></i><span><b>' + s.mla.length + ' MLAs</b><br><small class="cs-mu">' + s.mla.map(function(m){ return '<a href="' + esc(m[2]) + '">' + esc(m[0]) + '</a> (' + esc(short(m[1])) + ')'; }).join(', ') + '</small></span></div>';
    if (s.la) also += '<div class="cs-rp"><i style="background:#7aa7ff"></i><span><b>' + esc(s.la) + '</b> council<br><small class="cs-mu">Councillors: Democracy Club\'s open data, still to add</small></span></div>';
    if (also) h += '<div class="cs-lvl">Also represented by</div>' + also;
    h += '<div class="cs-btns"><a href="/constituencies/' + s.s + '.html">Seat page →</a><a href="/politicians/mps/' + s.mid + '.html">MP profile →</a></div>';
    panel(h);
  }
  function others(test){ return L.geoJSON(G.westminster, {filter:function(f){ return test(f.properties.cd); }, style:{color:'#fff', weight:.4, fillColor:'#C9CED6', fillOpacity:.9}, interactive:false}); }
  function add(l){ layers.push(l.addTo(map)); return l; }
  function draw(){
    totals(); table();
    if (!map) return;
    layers.forEach(function(l){ map.removeLayer(l); }); layers = [];
    var leg = document.getElementById('cs-leg'), seen = {};
    if (lyr === 'lad') {
      add(L.geoJSON(G.councils, {style:{color:'#fff', weight:.6, fillColor:'#7aa7ff', fillOpacity:.6}, onEachFeature:function(f, l){
        l.bindTooltip(esc(f.properties.n));
        l.on('click', function(){ panel('<h3>' + esc(f.properties.n) + '</h3><div class="cs-lvl">Council</div><span class="cs-mu">Councillors and control: Democracy Club\'s open data, still to add</span><div class="cs-lvl">Westminster seats centred here</div>' +
          Object.keys(SEATS).filter(function(k){ return SEATS[k].la === f.properties.n; }).map(function(k){ var s = SEATS[k]; return rep(s.c, s.n, '', s.mp + ' · ' + s.pt, '/constituencies/' + s.s + '.html'); }).join('')); });
      }}));
      leg.innerHTML = '<span><i style="background:#7aa7ff"></i>Local councils (361)</span>'; return;
    }
    if (lyr === 'hol' || lyr === 'sen') {
      var nat = lyr === 'hol' ? 'S' : 'W', GG = lyr === 'hol' ? G.holyrood : G.senedd, DD = lyr === 'hol' ? DEV.hol : DEV.sen;
      add(others(function(cd){ return cd[0] !== nat; }));
      var lay = add(L.geoJSON(GG, {style:function(f){ return {color:'#fff', weight:.6, fillColor:(DD[f.properties.cd] || {}).c || '#ccc', fillOpacity:.88}; }, onEachFeature:function(f, l){
        var s = DD[f.properties.cd]; if (!s) return; l.bindTooltip(esc(s.n));
        l.on('click', function(){
          var h = '<h3>' + esc(s.n) + '</h3>';
          if (lyr === 'hol') { h += '<div class="cs-lvl">Constituency MSP</div>' + s.m.map(function(m){ return rep(m[3], m[0], 'MSP', m[1], m[2]); }).join('');
            h += '<div class="cs-lvl">' + esc(s.r) + ' · regional MSPs</div>' + (DEV.reg[s.r] || []).map(function(m){ return rep(m[3], m[0], 'MSP', m[1], m[2]); }).join(''); }
          else h += '<div class="cs-lvl">' + s.m.length + ' MSs</div>' + s.m.map(function(m){ return rep(m[3], m[0], 'MS', m[1], m[2]); }).join('');
          panel(h); });
      }}));
      Object.keys(DD).forEach(function(k){ DD[k].m.forEach(function(m){ seen[m[1]] = m[3]; }); });
      map.fitBounds(lay.getBounds().pad(.05));
    } else {
      if (lyr === 'ni') add(others(function(cd){ return cd[0] !== 'N'; }));
      var wl = add(L.geoJSON(G.westminster, {filter:function(f){ return lyr !== 'ni' || f.properties.cd[0] === 'N'; },
        style:function(f){ var s = SEATS[f.properties.cd] || {}; return {color:'#fff', weight:.5, fillColor:mode === 'party' ? (s.c || '#ccc') : majCol(s.maj), fillOpacity:.88}; },
        onEachFeature:function(f, l){ var s = SEATS[f.properties.cd]; if (!s) return; l.bindTooltip(esc(s.n) + ' · ' + esc(s.mp)); l.on('click', function(){ panelSeat(f.properties.cd); }); }}));
      if (lyr === 'ni') map.fitBounds(wl.getBounds().pad(.6));
      Object.keys(SEATS).forEach(function(k){ var s = SEATS[k]; if (lyr !== 'ni') seen[s.pt] = s.c; else s.mla.forEach(function(m){ seen[m[1]] = m[3]; }); });
      if (lyr === 'pcon' && mode === 'maj') { leg.innerHTML = '<span><i style="background:#B80000"></i>under 1,000</span><span><i style="background:#F28B82"></i>1,000–5,000</span><span><i style="background:#FAD2CF"></i>5,000–10,000</span><span><i style="background:#E8F0FE;border:1px solid #ccd"></i>10,000+</span>'; return; }
    }
    leg.innerHTML = Object.keys(seen).sort().map(function(p){ return '<span><i style="background:' + seen[p] + '"></i>' + esc(short(p)) + '</span>'; }).join('');
  }
  function goSeat(cd){
    if (lyr !== 'pcon') { lyr = 'pcon'; [].forEach.call(document.querySelectorAll('#cs-tabs button'), function(x){ x.classList.toggle('on', x.dataset.l === 'pcon'); }); draw(); }
    var f = (G.westminster || []).filter ? null : null;
    if (map && G.westminster) { var fs = G.westminster.features.filter(function(x){ return x.properties.cd === cd; }); if (fs.length) map.fitBounds(L.geoJSON(fs).getBounds().pad(2.5)); }
    panelSeat(cd);
  }

  // ---- table ----
  var q = document.getElementById('cs-q'), body = document.getElementById('cs-body'), n = document.getElementById('cs-n'), sort = 'maj', dir = 1, area = '', pcSeat = '';
  var PC = /^[A-Z]{1,2}\d[A-Z\d]?\s*\d[A-Z]{2}$/i;
  function chip(c){ if (!c) return ''; var k = {'++':'s2','+':'s1','0':'s0','-':'sm1','--':'sm2'}[c] || ''; return '<span class="cs-chip ' + k + '">' + esc(c) + '</span>'; }
  function table(){
    var cur = TAB[lyr], qq = norm(q.value);
    if (cur === 'westminster') {
      var rows = D.westminster.filter(function(r){ return pcSeat ? norm(r.seat) === norm(pcSeat) : (!qq || norm(r.seat + ' ' + r.mp + ' ' + r.party).indexOf(qq) >= 0); });
      rows.sort(function(a, b){ var x = a[sort], y = b[sort]; if (sort === 'to') { x = a.el ? a.to / a.el : 0; y = b.el ? b.to / b.el : 0; }
        return (x == null) - (y == null) || (x > y ? 1 : x < y ? -1 : 0) * dir; });
      body.innerHTML = '<table class="cs"><thead><tr><th data-s="seat">Seat</th><th data-s="mp">MP</th><th data-s="party">Party</th><th data-s="maj" class="n">Majority</th><th data-s="to" class="n">Turnout</th><th>Council</th><th>' +
        (area ? esc(area) : 'Issue') + ' (5CA)</th></tr></thead><tbody>' + rows.map(function(r){
          var s = SEATS[r.cd] || {};
          return '<tr><td><a href="/constituencies/' + r.slug + '.html">' + esc(r.seat) + '</a></td><td><a href="/politicians/mps/' + r.mid + '.html">' + esc(r.mp) + '</a></td><td><i class="cs-sw" style="background:' + (s.c || '#ccc') + '"></i>' + esc(r.party) +
            '</td><td class="n' + (r.maj != null && r.maj < 1000 ? ' mg' : '') + '">' + (r.maj == null ? '' : r.maj.toLocaleString('en-GB')) + '</td><td class="n">' +
            (r.el ? Math.round(100 * r.to / r.el) + '%' : '') + '</td><td>' + esc(s.la || '') + '</td><td>' + chip(area ? (D.chips[r.mid] || {})[area] : '') + '</td></tr>'; }).join('') + '</tbody></table>';
      n.textContent = rows.length + ' seats';
      [].forEach.call(body.querySelectorAll('th[data-s]'), function(th){ th.onclick = function(){ dir = sort === th.dataset.s ? -dir : 1; sort = th.dataset.s; table(); }; });
    } else if (cur === 'councils') {
      var by = {}; Object.keys(SEATS).forEach(function(k){ var s = SEATS[k]; if (s.la) (by[s.la] = by[s.la] || []).push(s); });
      var names = Object.keys(by).filter(function(c){ return !qq || norm(c + ' ' + by[c].map(function(s){ return s.n; }).join(' ')).indexOf(qq) >= 0; }).sort();
      body.innerHTML = '<table class="cs"><thead><tr><th>Council</th><th>Westminster seats centred in it</th></tr></thead><tbody>' + names.map(function(c){
        return '<tr><td><b>' + esc(c) + '</b></td><td>' + by[c].map(function(s){ return '<a href="/constituencies/' + s.s + '.html">' + esc(s.n) + '</a>'; }).join(', ') + '</td></tr>'; }).join('') + '</tbody></table>';
      n.textContent = names.length + ' councils';
    } else {
      var list = D.devolved[cur].filter(function(r){ return !qq || norm(r.seat + ' ' + r.name + ' ' + r.party).indexOf(qq) >= 0; });
      body.innerHTML = '<table class="cs"><thead><tr><th>Seat or region</th><th>Member</th><th>Party</th></tr></thead><tbody>' + list.map(function(r){
        return '<tr><td>' + esc(r.seat) + '</td><td><a href="' + r.href + '">' + esc(r.name) + '</a></td><td>' + esc(r.party) + '</td></tr>'; }).join('') + '</tbody></table>';
      n.textContent = list.length + ' members';
    }
  }
  document.getElementById('cs-tabs').addEventListener('click', function(ev){ var b = ev.target.closest('button'); if (!b) return;
    [].forEach.call(this.querySelectorAll('button'), function(x){ x.classList.toggle('on', x === b); }); lyr = b.dataset.l; pcSeat = '';
    if (map && (lyr === 'pcon' || lyr === 'lad')) map.setView([54.6, -3.6], 5.5); draw(); });
  document.getElementById('cs-mode').addEventListener('click', function(ev){ var b = ev.target.closest('button'); if (!b) return;
    [].forEach.call(this.querySelectorAll('button'), function(x){ x.classList.toggle('on', x === b); }); mode = b.dataset.c; draw(); });
  document.getElementById('cs-area').onchange = function(){ area = this.value; table(); };
  q.addEventListener('input', function(){ var v = q.value.trim(); pcSeat = '';
    if (PC.test(v)) { fetch('https://api.postcodes.io/postcodes/' + encodeURIComponent(v)).then(function(r){ return r.json(); }).then(function(j){
      var res = j && j.result; if (res) { pcSeat = res.parliamentary_constituency_2024 || res.parliamentary_constituency || '';
        var hit = Object.keys(SEATS).filter(function(k){ return norm(SEATS[k].n) === norm(pcSeat); })[0]; if (hit) goSeat(hit); }
      table(); }).catch(table); return; }
    table(); });

  // ---- map ----
  draw();
  if (!window.L) { document.getElementById('cs-map').innerHTML = '<p class="cs-note" style="padding:1rem">The map could not load.</p>'; return; }
  map = L.map('cs-map', {zoomSnap:.25}).setView([54.6, -3.6], 5.5);
  map.attributionControl.setPrefix('').addAttribution('Boundaries: ONS (OGL), Natural Earth');
  Promise.all(['westminster', 'holyrood', 'senedd', 'councils', 'context'].map(function(k){ return getJSON('/geo/' + k + '.geojson').then(function(j){ G[k] = j; }); })).then(function(){
    L.geoJSON(G.context, {style:LAND, onEachFeature:function(f, l){ l.bindTooltip(NOTE[f.properties.n] || f.properties.n, {sticky:true}); }}).addTo(map);
    draw();
    var first = Object.keys(SEATS).sort(function(a, b){ return (SEATS[a].maj == null) - (SEATS[b].maj == null) || SEATS[a].maj - SEATS[b].maj; })[0];
    panelSeat(first);
  });
})();
"""

SEAT_JS = r"""
(function(){
  var CH = window.SP.chart, CD = window.SP.cd, LA = window.SP.la;
  var box = document.getElementById('sp-chart'); if (box && CH.el.length > 1) {
  var W = 1040, Hh = 320, L0 = 44, R0 = 128, T0 = 14, B0 = 30, el = CH.el, n = el.length;
  var px = function(i){ return L0 + i * (W - L0 - R0) / (n - 1); };
  var top = Math.max.apply(null, el.map(function(e){ var v = Object.keys(CH.sh[e]).map(function(k){ return CH.sh[e][k]; }); return Math.max.apply(null, v.concat([0])); }));
  top = Math.min(100, Math.ceil(top / 10) * 10 || 10);
  var py = function(v){ return Hh - B0 - v * (Hh - B0 - T0) / top; }, ink = '#8A9097', grid = '#E3E8F0';
  function axes(maxv, unit){ var g = ''; for (var v = 0; v <= maxv; v += 10) { var y = Hh - B0 - v * (Hh - B0 - T0) / maxv;
      g += '<line x1="' + L0 + '" x2="' + (W - R0 + 8) + '" y1="' + y + '" y2="' + y + '" stroke="' + grid + '" stroke-width="' + (v ? 1 : 1.5) + '"/><text x="' + (L0 - 8) + '" y="' + (y + 3.5) + '" font-size="10.5" text-anchor="end" fill="' + ink + '">' + v + (v === maxv ? (unit || '%') : '') + '</text>'; }
    var every = n > 24 ? 2 : 1;
    el.forEach(function(e, i){ if (i % every === 0 || i === n - 1) g += '<text x="' + px(i) + '" y="' + (Hh - 10) + '" font-size="10.5" text-anchor="middle" fill="' + ink + '">' +
      e.replace(/^(Jan|Feb|Oct|Dec) (\d\d)(\d\d)$/, function(m, mo, a, b){ return mo[0] + '’' + b; }).replace(/^(\d\d)(\d\d)$/, function(m, a, b){ return i === 0 || i === n - 1 || b === '00' ? m : '’' + b; }) + '</text>'; });
    return g; }
  function tipHtml(e){ var s = CH.sh[e], ks = Object.keys(s).sort(function(a, b){ return s[b] - s[a]; }), m = CH.maj[e];
    return '<b>' + e + ' · ' + esc(CH.wname[e]) + '</b>' + ks.map(function(k){ return '<div><span><i style="background:' + (CH.col[k] || '#BFC4CA') + '"></i>' + esc(k) + '</span><span>' + s[k].toFixed(1) + '%</span></div>'; }).join('') +
      (m && m[0] ? '<div style="color:#8A9097;margin-top:.25rem"><span>Majority</span><span>' + m[0].toLocaleString('en-GB') + (m[1] != null ? ' (' + m[1] + '%)' : '') + '</span></div>' : ''); }
  function hover(svg, xs){ var tip = document.createElement('div'); tip.className = 'sp-tip'; box.appendChild(tip); var cross = svg.querySelector('#sp-cross');
    svg.addEventListener('mousemove', function(ev){ var r = svg.getBoundingClientRect(), x = (ev.clientX - r.left) * W / r.width, best = 0;
      xs.forEach(function(v, i){ if (Math.abs(v - x) < Math.abs(xs[best] - x)) best = i; });
      if (cross) { cross.setAttribute('x1', xs[best]); cross.setAttribute('x2', xs[best]); cross.style.display = ''; }
      tip.innerHTML = tipHtml(el[best]); tip.style.display = 'block'; var left = xs[best] * r.width / W + 14; if (left + 200 > r.width) left = xs[best] * r.width / W - 210; tip.style.left = left + 'px'; tip.style.top = '20px'; });
    svg.addEventListener('mouseleave', function(){ tip.style.display = 'none'; if (cross) cross.style.display = 'none'; }); }
  var draws = {
    A: function(){ var g = axes(top), ends = [];
      CH.fam.forEach(function(f){ var seg = [], segs = [];
        el.forEach(function(e, i){ var v = CH.sh[e][f]; if (v != null && v > 0) seg.push([px(i), py(v), CH.win[e] === f]); else if (seg.length) { segs.push(seg); seg = []; } }); if (seg.length) segs.push(seg);
        segs.forEach(function(s){ g += '<polyline fill="none" stroke="' + CH.col[f] + '" stroke-width="2" stroke-linejoin="round" points="' + s.map(function(p){ return p[0] + ',' + p[1]; }).join(' ') + '"/>';
          s.forEach(function(p){ g += '<circle cx="' + p[0] + '" cy="' + p[1] + '" r="' + (p[2] ? 6 : 3.5) + '" fill="' + CH.col[f] + '" stroke="#fff" stroke-width="2"/>'; }); });
        var last = CH.sh[el[n - 1]][f]; if (last) ends.push([py(last), f, last]); });
      ends.sort(function(a, b){ return a[0] - b[0]; }); for (var i = 1; i < ends.length; i++) if (ends[i][0] - ends[i - 1][0] < 13) ends[i][0] = ends[i - 1][0] + 13;
      ends.forEach(function(e){ g += '<text x="' + (W - R0 + 14) + '" y="' + (e[0] + 4) + '" font-size="11" fill="#20242a"><tspan font-weight="700">' + e[2].toFixed(0) + '%</tspan> ' + esc(e[1].replace(' / Liberal', '').replace(' / UKIP', '')) + '</text>'; });
      g += '<line id="sp-cross" y1="' + T0 + '" y2="' + (Hh - B0) + '" stroke="#20242a" stroke-width="1" stroke-dasharray="3 3" style="display:none"/>';
      return [g, el.map(function(e, i){ return px(i); })]; },
    C: function(){ var mx = Math.max.apply(null, el.map(function(e){ return (CH.maj[e] && CH.maj[e][1]) || 0; })); mx = Math.ceil(mx / 10) * 10 || 10;
      var bw = Math.max(4, (W - L0 - R0) / n - 6), g = axes(mx, '% lead'), xs = [], yb = Hh - B0;
      el.forEach(function(e, i){ var m = (CH.maj[e] && CH.maj[e][1]) || 0, h = m * (Hh - B0 - T0) / mx; xs.push(px(i));
        g += '<rect x="' + (px(i) - bw / 2) + '" y="' + (yb - h) + '" width="' + bw + '" height="' + h + '" rx="3" fill="' + (CH.col[CH.win[e]] || '#BFC4CA') + '"/>';
        if (i && CH.win[e] !== CH.win[el[i - 1]]) g += '<text x="' + px(i) + '" y="' + (yb - h - 6) + '" font-size="10" font-weight="700" text-anchor="middle" fill="#20242a">gain</text>'; });
      return [g, xs]; }
  };
  function table(){ var t = '<table class="cs"><tr><th>Election</th><th>Won</th>' + CH.fam.map(function(f){ return '<th class="n">' + esc(f) + '</th>'; }).join('') + '</tr>';
    el.slice().reverse().forEach(function(e){ t += '<tr><td>' + e + '</td><td>' + esc(CH.wname[e]) + '</td>' + CH.fam.map(function(f){ var v = CH.sh[e][f]; return '<td class="n">' + (v ? v.toFixed(1) : '') + '</td>'; }).join('') + '</tr>'; }); return t + '</table>'; }
  function render(k){ box.innerHTML = ''; if (k === 'T') { box.innerHTML = '<div style="max-height:22rem;overflow:auto">' + table() + '</div>'; return; }
    var r = draws[k](); box.innerHTML = '<svg viewBox="0 0 ' + W + ' ' + Hh + '" role="img" aria-label="Vote share by party">' + r[0] + '</svg>'; hover(box.querySelector('svg'), r[1]); }
  document.getElementById('sp-pick').addEventListener('click', function(ev){ var b = ev.target.closest('button'); if (!b) return;
    [].forEach.call(this.querySelectorAll('button'), function(x){ x.classList.toggle('on', x === b); }); render(b.dataset.k); });
  document.getElementById('sp-leg').innerHTML = CH.fam.map(function(f){ return '<span><i style="background:' + CH.col[f] + '"></i>' + esc(f) + '</span>'; }).join('');
  render('A'); }

  // where it is: the seat, its neighbours, its council dashed, Ireland for context
  if (!window.L || !document.getElementById('sp-mini')) return;
  var mini = L.map('sp-mini', {zoomControl:false, attributionControl:false, dragging:false, scrollWheelZoom:false, doubleClickZoom:false, boxZoom:false, keyboard:false});
  Promise.all(['westminster', 'councils', 'context'].map(function(k){ return getJSON('/geo/' + k + '.geojson'); })).then(function(g){
    L.geoJSON(g[2], {style:LAND}).addTo(mini);
    L.geoJSON(g[0], {filter:function(f){ return f.properties.cd !== CD; }, style:{color:'#fff', weight:.6, fillColor:'#C9CED6', fillOpacity:1}}).addTo(mini);
    L.geoJSON(g[1], {filter:function(f){ return f.properties.n === LA; }, style:{color:'#4285f4', weight:1.5, fill:false, dashArray:'4'}}).addTo(mini);
    var me = L.geoJSON(g[0].features.filter(function(f){ return f.properties.cd === CD; }), {style:{color:'#20242a', weight:2, fillColor:'#2F6FE0', fillOpacity:.55}}).addTo(mini);
    if (me.getLayers().length) { mini.invalidateSize(); mini.fitBounds(me.getBounds().pad(1.5)); }
  });
})();
"""

LEAFLET = ('<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css">'
           '<script src="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js"></script>')


def _head(title):
    return ("<!doctype html><html lang=\"en-GB\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
            "<title>" + title + "</title><link href=\"https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&display=swap\" rel=\"stylesheet\">" + LEAFLET +
            "<style>body{font-family:Roboto,-apple-system,'Segoe UI',sans-serif;color:#20242a;margin:0}/*__BRAND_CSS__*/" + CSS + "</style></head><body>")


def _data(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def index_page(rows, dv, ch, areas, seats, dev):
    from src import brand
    code = {s["s"]: cd for cd, s in seats.items()}
    for r in rows:
        r["cd"] = code.get(r["slug"])
    data = {"westminster": rows, "devolved": dv, "chips": {mid: dict(c) for mid, c in ch.items()}, "seats": seats, "dev": dev}
    return (_head("Constituencies · CitizenGO staff") + brand.header("Constituencies", "Every seat, and who represents it") +
            '<div class="cs-bar"><div class="cs-seg" id="cs-tabs"><button data-l="pcon" class="on">Westminster</button><button data-l="hol">Holyrood</button>'
            '<button data-l="sen">Senedd</button><button data-l="ni">Stormont</button><button data-l="lad">Councils</button></div>'
            '<div class="cs-seg" id="cs-mode"><button data-c="party" class="on">Party</button><button data-c="maj">Majority</button></div>'
            '<input id="cs-q" type="search" placeholder="Seat, member or postcode" aria-label="Seat, member or postcode">'
            '<select id="cs-area" aria-label="Issue"><option value="">Issue column…</option>' + "".join('<option>{0}</option>'.format(e(a)) for a in areas) + '</select>'
            '<span class="cs-note" id="cs-n"></span></div>'
            '<div class="cs-tot" id="cs-tot"></div>'
            '<div class="cs-mapwrap"><div><div id="cs-map"></div><div class="cs-leg" id="cs-leg"></div></div><div class="cs-panel" id="cs-panel"><h3>Click a seat</h3><span class="cs-mu">Who represents it at every level.</span></div></div>'
            '<div class="cs-wrap" id="cs-body"></div>'
            '<p class="cs-foot">Westminster: the 2024 general election (and any by-election since), from the UK Parliament Members API; majorities under '
            '1,000 in red. Holyrood and the Senedd on their May 2026 boundaries. A seat\'s council, Holyrood or Senedd constituency is the one holding its centre. Stormont is drawn on the 2024 Westminster lines; the Assembly still uses its 2008 constituencies, which differ slightly. '
            'A postcode is looked up with postcodes.io (ONS data). Boundaries: ONS Open Geography (Open Government Licence) and Natural Earth.</p>'
            "<script>" + COMMON_JS + "window.CS = " + _data(data) + ";" + INDEX_JS + "</script></body></html>")


def _results_table(rows, fc):
    t = ('<table class="cs"><tr><th></th><th>Candidate</th><th>Party</th><th class="n">Votes</th><th class="n">%</th><th class="n">±</th></tr>')
    for r in rows:
        t += '<tr{0}><td><i class="cs-sw" style="background:{1}"></i></td><td>{2}</td><td>{3}</td><td class="n">{4}</td><td class="n">{5}</td><td class="n">{6}</td></tr>'.format(
            ' class="won"' if r["won"] else "", fc[family(r["p"])], e(r["cand"]), e(r["p"]),
            "{0:,}".format(r["v"]) if r["v"] is not None else "", "{0:.1f}".format(r["s"]) if r["s"] is not None else "",
            "{0:+.1f}".format(r["ch"]) if r["ch"] is not None else "")
    w = rows[0]
    if w["mj"]:
        t += '<tr class="sum"><td></td><td colspan="2">Majority</td><td class="n">{0:,}</td><td class="n">{1}</td><td></td></tr>'.format(
            w["mj"], "{0:.1f}".format(100.0 * w["mj"] / w["to"]) if w["to"] else "")
    if w["to"]:
        t += '<tr class="sum"><td></td><td colspan="2">Valid votes</td><td class="n">{0:,}</td><td class="n">{1}</td><td></td></tr>'.format(
            w["to"], "{0:.1f}".format(100.0 * w["to"] / w["el"]) if w["el"] else "")
    src = "Parliament's election results" if w["src"] == "parliament" else "Wikipedia (CC BY-SA)"
    return t + '</table><span class="cs-note">Source: <a href="{0}">{1}</a></span>'.format(e(w["url"] or "#"), src)


def span(run):
    """['Labour', '1955', '2019'] -> 'Labour 1955–2019'; one election -> 'Sinn Féin in 2017'."""
    return "{0} in {1}".format(run[0], run[1]) if run[1] == run[2] else "{0} {1}–{2}".format(*run)


def _ini(name):
    words = re.sub(r"^(Mr|Mrs|Ms|Miss|Dr|Sir|Dame) ", "", name or "").split()
    return "".join(w[0] for w in words[:2])


def seat_page(r, seat, story, by, ch, dev):
    from src import brand
    fc = family_colours()
    mp = re.sub(r"^(Mr|Mrs|Ms|Miss|Dr) ", "", r["mp"] or "")
    every = story["every"] if story else []
    # At a glance: the seat's facts
    glance = [("Nation", seat.get("nat") or "")]
    if seat.get("la"):
        glance.append(("Council area", seat["la"]))
    if r.get("el"):
        glance.append(("Electorate", "{0:,} ({1})".format(r["el"], (r.get("date") or "2024")[:4])))
    if r.get("el") and r.get("to"):
        glance.append(("Turnout", "{0:.1f}%".format(100.0 * r["to"] / r["el"])))
    if r.get("maj") is not None:
        over = ""
        if r.get("date") == GENERAL_ELECTION and len(seat.get("top") or []) > 1:
            over = " over " + seat["top"][1][1]
        pct = " ({0:.1f}%)".format(100.0 * r["maj"] / r["to"]) if r.get("to") else ""
        glance.append(("Majority", "{0:,} votes{1}{2}".format(r["maj"], pct, over)))
    by_election = r.get("date") and r["date"] != GENERAL_ELECTION
    if story and story["runs"]:
        runs = story["runs"]
        if by_election and family(r["party"]) != runs[0][0]:
            held = "{0} since the {1} by-election; {2}".format(r["party"], r["date"][:4], span(runs[0]))
        else:
            held = "{0} since {1}".format(runs[0][0], runs[0][1])
            if len(runs) > 1:
                held += "; " + span(runs[1])
        glance.append(("Held by", held))
    if every:
        single = story["chart"]["el"][0] if story["chart"]["el"] else None
        glance.append(("On record", "the 2024 general election only (a new seat)" if len(every) == 1 else
                       "{0} general elections since {1}".format(len(every), every[0]) +
                       ("; one MP since {0}".format(single) if single and single != every[0] else "")))
    if by_election and r.get("res"):
        glance.append(("By-election", "{0} · {1}".format(r["date"], r["res"])))
    glance_html = '<table class="sp-kv">' + "".join("<tr><td>{0}</td><td>{1}</td></tr>".format(e(k), e(v)) for k, v in glance) + "</table>"
    # Who represents it: the people
    when = ""
    if r.get("date"):
        y, m = r["date"][:4], int(r["date"][5:7] or 1)
        when = " · elected {0} {1}".format(("January February March April May June July August September October November December").split()[m - 1], y)
    who = ('<div class="cs-who"><span class="cs-av" style="background:{0}">{1}</span><span><a href="/politicians/mps/{2}.html">{3}</a> MP<br>'
           '<small class="cs-mu">{4}{5}</small></span><a href="/politicians/mps/{2}.html">Profile →</a></div>').format(
        e(seat.get("c") or "#999"), e(_ini(mp)), e(r["mid"]), e(mp), e(r["party"]), e(when))
    d = seat.get("d") or []
    if d and d[0] == "hol" and d[1] in dev["hol"]:
        h = dev["hol"][d[1]]
        who += '<div class="cs-lvl">Holyrood · {0}</div>'.format(e(h["n"])) + "".join(
            '<div class="cs-rp"><i style="background:{0}"></i><span><a href="{1}">{2}</a> MSP<br><small class="cs-mu">{3}</small></span></div>'.format(
                e(m[3]), e(m[2]), e(m[0]), e(m[1])) for m in h["m"])
        regional = dev["reg"].get(h["r"]) or []
        if regional:
            who += '<span class="cs-note">Regional MSPs for {0}: {1}</span>'.format(
                e(h["r"]), ", ".join('<a href="{0}">{1}</a>'.format(e(m[2]), e(m[0])) for m in regional))
    if d and d[0] == "sen" and d[1] in dev["sen"]:
        s = dev["sen"][d[1]]
        who += '<div class="cs-lvl">Senedd · {0}</div>'.format(e(s["n"])) + '<span class="cs-note">{0}</span>'.format(
            ", ".join('<a href="{0}">{1}</a> ({2})'.format(e(m[2]), e(m[0]), e(m[1])) for m in s["m"]))
    if seat.get("mla"):
        who += '<div class="cs-lvl">NI Assembly · {0} MLAs</div>'.format(len(seat["mla"])) + "".join(
            '<div class="cs-rp"><i style="background:{0}"></i><span><a href="{1}">{2}</a> MLA<br><small class="cs-mu">{3}</small></span></div>'.format(
                e(m[3]), e(m[2]), e(m[0]), e(m[1])) for m in seat["mla"])
    if seat.get("la"):
        who += '<div class="cs-lvl">{0} council</div><span class="cs-note">The wards in this seat and their councillors: Democracy Club\'s open data, still to add.</span>'.format(e(seat["la"]))
    # results and MPs
    results, mps = "", ""
    if by:
        order = sorted(by, key=order_key, reverse=True)
        newest = [k for k in order if "notional" not in k][0]
        results = '<h3>{0} general election</h3>'.format(e(newest)) + _results_table(by[newest], fc)
        older = [k for k in order if k != newest]
        winners = {k: family(by[k][0]["p"]) for k in by}
        folds = []
        for i, k in enumerate(older):
            nxt = next((x for x in older[i + 1:] if "notional" not in x), None)
            gain = "notional" not in k and nxt and winners[k] != winners[nxt]
            label = "{0} · on the 2024 boundaries (Parliament's estimate)".format(k) if "notional" in k else "{0} · {1} <span class=\"cs-mu\">({2})</span>{3}".format(
                e(k), e(by[k][0]["cand"]), e(by[k][0]["p"]), ' <span class="sp-gain">gain</span>' if gain else "")
            folds.append('<details class="sp-el"><summary><b>{0}</summary>{1}</details>'.format(
                label.replace(" · ", "</b> · ", 1) if "</b>" not in label else label, _results_table(by[k], fc)))
        if folds:
            results += '<div class="cs-lvl" style="margin-top:.5rem">Earlier elections</div>' + "".join(folds)
        held = []
        for k in every:
            won = [x for x in by[k] if x["won"]]
            for w in won:
                if not held or held[-1][1] != w["cand"]:
                    held.append([k, w["cand"], w["p"]])
        mps = '<table class="cs"><tr><th>Elected</th><th>MP</th><th>Party</th></tr>' + "".join(
            '<tr><td>{0}</td><td><b>{1}</b></td><td><i class="cs-sw" style="background:{2}"></i>{3}</td></tr>'.format(
                e(k), e(n), fc[family(p)], e(p)) for k, n, p in reversed(held)) + "</table>"
    else:
        results = '<h3>Results</h3><p class="cs-note">No results stored for this seat yet.</p>'
    mp_chips = " ".join('<span class="cs-chip {0}">{1} {2}</span>'.format(
        {"++": "s2", "+": "s1", "-": "sm1", "--": "sm2"}.get(c, ""), e(c), e(a)) for a, c in (ch.get(r["mid"]) or []))
    chart = story["chart"] if story else {"el": []}
    chart_card = ""
    if len(chart["el"]) > 1:
        chart_card = ('<div class="sp-card"><h3>Vote share since {0} <span class="cs-seg" id="sp-pick"><button data-k="A" class="on">Lines</button>'
                      '<button data-k="C">Majority</button><button data-k="T">Table</button></span></h3><div class="sp-chart" id="sp-chart"></div>'
                      '<div class="cs-leg" id="sp-leg"></div><span class="cs-note">Our chart, from the results we store: Parliament\'s for 2010–2024, the seat\'s '
                      'Wikipedia article for earlier elections (CC BY-SA). The larger point is the winner. Lib Dem / Liberal includes the SDP and the Alliance; '
                      'Reform / UKIP includes the Brexit Party.{1}</span></div>').format(
            e(chart["el"][0]), " Before {0} the seat elected more than one MP or did not exist; those results are listed below.".format(e(chart["el"][0]))
            if every and every[0] != chart["el"][0] else "")
    nat = (seat.get("nat") or "").replace("England", "England")
    body = (brand.header("Constituency · " + e(nat), e(r["seat"])) + chart_card +
            '<div class="sp-row3"><div class="sp-card"><h3>At a glance</h3>{0}</div><div class="sp-card"><h3>Where it is</h3><div id="sp-mini"></div></div>'
            '<div class="sp-card"><h3>Who represents it</h3>{1}</div></div>'
            '<div class="sp-two"><div class="sp-card">{2}</div><div style="display:grid;gap:.85rem;align-content:start">'
            '<div class="sp-card"><h3>MPs</h3>{3}</div><div class="sp-card"><h3>On our issues</h3>{4}</div></div></div>'
            '<p class="cs-foot"><a href="/constituencies.html">← All constituencies</a></p>').format(
        glance_html, who, results, mps or '<p class="cs-note">No results stored yet.</p>',
        mp_chips or '<span class="cs-note">No 5CA lines for this MP yet.</span>')
    sp = {"chart": chart if len(chart["el"]) > 1 else {"el": []}, "cd": seat.get("cd"), "la": seat.get("la"), "colour": seat.get("c")}
    return (_head(e(r["seat"]) + " · Constituencies") + body + "<script>" + COMMON_JS + "window.SP = " + _data(sp) + ";" + SEAT_JS + "</script></body></html>")


def write(site_dir, conn):
    from src import brand, home_page, intel
    rows, dv = westminster(conn), devolved(conn)
    ch = chips(site_dir)
    hist = history(conn)
    ladder = ladder_of(hist)
    seats, dev, stories = map_data(rows, dv, hist, ladder)
    areas = [a for a in intel.area_names(os.path.join(ROOT, "config", "taxonomy.yaml")).values() if a != "Migration"]
    geo_dir = os.path.join(site_dir, "geo")
    os.makedirs(geo_dir, exist_ok=True)
    for name in SERVED:
        src = os.path.join(GEO, name + ".geojson")
        if os.path.exists(src):
            shutil.copyfile(src, os.path.join(geo_dir, name + ".geojson"))
    path = os.path.join(site_dir, "constituencies.html")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(brand.inject(index_page(rows, dv, ch, areas, seats, dev)), "constituencies.html"))
    out_dir = os.path.join(site_dir, "constituencies")
    os.makedirs(out_dir, exist_ok=True)
    by_slug = {s["s"]: (cd, s) for cd, s in seats.items()}
    mlas_by = {}
    for m in dv["stormont"]:
        mlas_by.setdefault(ni_key(m["seat"]), []).append([m["name"], m["party"], m["href"], colour(m["party"])])
    for r in rows:
        cd, seat = by_slug.get(r["slug"], (None, None))
        if seat is None:      # no boundary match (or no geo files): still a page, without history or map
            seat = {"c": colour(r["party"]), "mla": mlas_by.get(ni_key(r["seat"]), []), "d": [], "top": []}
        seat = dict(seat, cd=cd)
        rel = "constituencies/{0}.html".format(r["slug"])
        with open(os.path.join(site_dir, rel), "w", encoding="utf-8") as handle:
            handle.write(home_page.wrap(brand.inject(seat_page(r, seat, stories.get(cd), hist.get(cd, {}), ch, dev)), rel))
    return path, len(rows)
