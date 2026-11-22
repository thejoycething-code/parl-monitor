"""Constituencies for the France edition (29 October 2026): a map of the 577
circonscriptions législatives with the deputy each elected, and a page per
circonscription with its results history, built like Australia's
(src/au_constituencies.py, #524) and Canada's (src/ca_constituencies.py, #514)
from the UK's parts (src/constituencies.py): the same styles, the hemicycle of
seats, the side panel, the sortable table, the seat page's vote-share chart.

    write(site_dir, code, conn, today=None) -> [paths]     (France only; [] for any other edition)

  /fr/constituencies.html             the index: region tabs (all of metropolitan
                                      France, each region, the overseas seats, the
                                      French abroad), Elected 2024 / Group now /
                                      Margin colouring, the seats, the map and its
                                      panel, the table
  /fr/constituencies/<dd-nn>.html     a page per circonscription ('01-01', '2a-02', 'zz-11')
  /geo/fr-circ.geojson                559 circonscriptions (tools/fetch_boundaries.py --fr), when
                                      data/geo has it: data.gouv.fr's robots.txt keeps the source
                                      from our robots, so it is made from a copy downloaded by
                                      hand; without it the index has no map and says why

TWO ROUNDS, ONE SEAT. Each circonscription elects one deputy: in the first
round with more than half the votes cast and a quarter of the registered
electors, otherwise in a second round a week later between the candidates
with 12.5% of the registered electors (or the top two). The pages show both
rounds of the 2017, 2022 and 2024 general elections, all on the boundaries
of the 2010 redistricting (used from 2012 to 2024), so a seat's history is
the same seat each time; earlier elections were on other boundaries and are
not shown.

WHO SITS NOW is fr_members (the Assemblée's sitting deputies, current = 1,
joined to a seat by department and number; a seat two current members
share, or none, is left unjoined), with the group of fr_groups. It may not
be the deputy elected in 2024: a deputy who joins the government is
replaced by their substitute (suppléant), and a seat whose election was
annulled or whose deputy resigned goes to a by-election (élection
partielle), which the Ministry's general-election files do not hold. The
pages say which is which.

The 11 seats of the French abroad and the 7 of New Caledonia, French
Polynesia, Wallis and Futuna and Saint-Martin/Saint-Barthélemy are not in
the boundary file: they are in the table, the tabs and their own pages, not
on the map. Results: the Ministère de l'Intérieur on data.gouv.fr, Licence
Ouverte (src/fr_seat_results.CREDIT); boundaries: data.gouv.fr, Licence
Ouverte 2.0. Nothing fetched here.
"""

from __future__ import annotations

import datetime
import glob
import json
import os
import re
import shutil
import unicodedata

from src import constituencies as uk

e = uk.e
GEO_NAME = "fr-circ"
LATEST = 2024
OTHER = "#BFC4CA"
LICENCE = "Results: Ministère de l'Intérieur, data.gouv.fr, Licence Ouverte / Open Licence."
GEO_LICENCE = ("Boundaries: \"Contours géographiques des circonscriptions législatives\", data.gouv.fr, "
               "Licence Ouverte 2.0.")
NO_MAP = ("The map is not drawn yet: the circonscription boundaries are on data.gouv.fr, whose robots.txt disallows "
          "automated downloads, so the file is added by hand (tools/fetch_boundaries.py --fr --fr-file).")
SUMMED = ("The 2017 and 2022 results are the Ministry's polling-station results summed by data.gouv.fr per seat and "
          "candidate, which can differ by a vote or two from the proclaimed totals; who was elected follows from "
          "them by the rules of the two rounds. 2024's are the Ministry's circonscription file, with its own "
          "\"élu\".")
BOUNDARIES = ("The boundaries are those of the 2010 redistricting, used at the 2012, 2017, 2022 and 2024 general "
              "elections, so every result here is on the same 577 seats.")
TWO_ROUNDS = ("Each circonscription elects one deputy in two rounds: in the first with more than half the votes cast "
              "and a quarter of the registered electors, otherwise in a second round a week later between the "
              "candidates with 12.5% of the registered electors (or the top two), where the most votes wins.")
SITTING = ("The sitting deputy may not be the one elected in 2024: a deputy who joins the government is replaced by "
           "their substitute (suppléant), and a vacated seat goes to a by-election, which these results do not hold.")
OVERSEAS = "Outre-mer"
ABROAD = "Français de l'étranger"
# Metropolitan departments by region (the 2016 regions)
REGIONS = (
    ("Auvergne-Rhône-Alpes", "01 03 07 15 26 38 42 43 63 69 73 74"),
    ("Bourgogne-Franche-Comté", "21 25 39 58 70 71 89 90"),
    ("Bretagne", "22 29 35 56"),
    ("Centre-Val de Loire", "18 28 36 37 41 45"),
    ("Corse", "2A 2B"),
    ("Grand Est", "08 10 51 52 54 55 57 67 68 88"),
    ("Hauts-de-France", "02 59 60 62 80"),
    ("Île-de-France", "75 77 78 91 92 93 94 95"),
    ("Normandie", "14 27 50 61 76"),
    ("Nouvelle-Aquitaine", "16 17 19 23 24 33 40 47 64 79 86 87"),
    ("Occitanie", "09 11 12 30 31 32 34 46 48 65 66 81 82"),
    ("Pays de la Loire", "44 49 53 72 85"),
    ("Provence-Alpes-Côte d'Azur", "04 05 06 13 83 84"),
)
REGION_OF = {d: r for r, ds in REGIONS for d in ds.split()}
# fr_members.department spellings that the results' department names do not fold to
DEPT_ALIASES = {"saint barthelemy et saint martin": "ZX", "saint martin saint barthelemy": "ZX", "reunion": "974"}


def region(dept):
    if dept == "ZZ":
        return ABROAD
    return REGION_OF.get(dept) or (OVERSEAS if dept[:2] in ("97", "98") or dept == "ZX" else "")


def _parties():
    from src import fr_parties
    return fr_parties


def colour(nuance):
    return _parties().colour(nuance) if nuance else OTHER


def fold(name):
    name = unicodedata.normalize("NFD", (name or "").lower())
    name = "".join(c for c in name if unicodedata.category(c) != "Mn")
    return " ".join(re.sub(r"[^a-z0-9]+", " ", name).split())


def display(name):
    """'Christophe MAÎTRE' -> 'Christophe Maître'; 'Charles DE LA VERPILLIÈRE' -> 'Charles de La Verpillière';
    'Marine LE PEN' -> 'Marine Le Pen'. The first name is kept as printed."""
    words = (name or "").split()
    out = []
    for i, w in enumerate(words):
        if w.isupper() and len(w) > 1 or w in ("D'",):
            low = w.lower()
            if i and low in ("de", "du", "des", "d'"):
                w = low
            elif i and low.startswith("d'") and len(low) > 2:
                w = "d'" + low[2:3].upper() + low[3:]
            else:
                w = "-".join("'".join(p[:1].upper() + p[1:] for p in part.split("'")) for part in low.split("-"))
        out.append(w)
    return " ".join(out).replace("d' ", "d'")


def slug(cd):
    return cd.lower()


# -- data ------------------------------------------------------------------------

def features():
    try:
        with open(os.path.join(uk.GEO, GEO_NAME + ".geojson"), encoding="utf-8") as handle:
            return json.load(handle)["features"]
    except (OSError, ValueError, KeyError):
        return []


def _rows(conn, sql, args=()):
    try:
        cur = conn.execute(sql, args)
    except Exception:                                       # noqa: BLE001 - not pulled yet
        return []
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def history(conn):
    """({circ: {year: {round: [candidate, ...] by votes]}}, {circ: {year: {round: totals}}})."""
    res, tot = {}, {}
    for r in _rows(conn, "SELECT * FROM fr_seat_results ORDER BY year, round, circ, position"):
        res.setdefault(r["circ"], {}).setdefault(r["year"], {}).setdefault(r["round"], []).append(r)
    for r in _rows(conn, "SELECT * FROM fr_seat_totals ORDER BY year, round, circ"):
        tot.setdefault(r["circ"], {}).setdefault(r["year"], {})[r["round"]] = r
    return res, tot


def winner(year_rounds):
    """(the elected candidate, the deciding round) of one year's {round: rows}, or (None, None)."""
    for rnd in sorted(year_rounds or {}, reverse=True):
        w = next((c for c in year_rounds[rnd] if c["elected"]), None)
        if w:
            return w, rnd
    return None, None


def sitting(conn):
    """[(acteur_ref, name, department, constituency, group abbr)] of the sitting Assemblée."""
    return [(r["acteur_ref"], r["name"], r["department"], r["constituency"], r["abbr"]) for r in _rows(
        conn, "SELECT m.acteur_ref, m.name, m.department, m.constituency, g.abbr FROM fr_members m "
              "LEFT JOIN fr_groups g ON g.organe_ref = m.group_ref WHERE m.chamber = 'an' AND m.current = 1 ORDER BY m.name")]


def join_members(members, dept_names):
    """{circ: member row} by department name (folded, via dept_names {fold: code}) and number; a seat two share is left out."""
    index = {}
    for row in members:
        code = dept_names.get(fold(row[2])) or DEPT_ALIASES.get(fold(row[2]))
        try:
            num = int(str(row[3]).strip())
        except (TypeError, ValueError):
            continue
        if code:
            index.setdefault("{0}-{1:02d}".format(code, num), []).append(row)
    return {cd: hits[0] for cd, hits in index.items() if len(hits) == 1}


def profile_links(profiles_dir=None):
    """{acteur_ref: '/fr/members/<stem>.html'} for the deputies whose profile the edition draws."""
    from src import country_pages
    if not country_pages.profiles_on("fr"):
        return {}
    out = {}
    for path in glob.glob(os.path.join(profiles_dir or country_pages.PROFILES_DIR, "fr", "*.md")):
        stem = os.path.basename(path)[:-3]
        hit = re.search(r"-(pa\d+)$", stem)
        if hit:
            out[hit.group(1).upper()] = "/fr/members/{0}.html".format(stem)
    return out


def margin(rows):
    """[votes, percentage points] between the first two of a round's rows, or [None, None]."""
    if len(rows) < 2:
        return [rows[0]["votes"], round(rows[0]["share"] or 0, 1)] if rows else [None, None]
    return [(rows[0]["votes"] or 0) - (rows[1]["votes"] or 0), round((rows[0]["share"] or 0) - (rows[1]["share"] or 0), 1)]


def seats_data(conn, feats=None, hist=None, members=None, links=None):
    """{circ: the map's and panel's facts} for every seat with results or a shape."""
    feats = features() if feats is None else feats
    res, tot = history(conn) if hist is None else hist
    names = {}
    for cd, by in tot.items():
        latest = by[max(by)]
        t = latest[min(latest)]
        names[cd] = (t["dept"], t["dept_name"], t["num"], t["circ_name"])
    for f in feats:
        p = f["properties"]
        if p["cd"] not in names:
            dn, _, label = p["n"].partition(" · ")
            names[p["cd"]] = (p["d"], dn, int(p["cd"].split("-")[1]), label)
    dept_names = {fold(dn): d for d, dn, _n, _l in names.values()}
    mps = join_members(sitting(conn) if members is None else members, dept_names)
    links = profile_links() if links is None else links
    out = {}
    for cd in sorted(names):
        dept, dn, num, label = names[cd]
        by = res.get(cd, {})
        years = sorted(by)
        latest = years[-1] if years else None
        w, rnd = winner(by.get(latest)) if latest else (None, None)
        deciding = by.get(latest, {}).get(rnd, []) if w else []
        first = by.get(latest, {}).get(1, []) if latest else []
        mp = mps.get(cd)
        gcol, gname = _parties().group(mp[4]) if mp else (OTHER, "")
        strip = []
        for y in years:
            wy, _r = winner(by[y])
            if wy:
                strip.append([str(y), colour(wy["nuance"]), wy["nuance"], display(wy["name"])])
        before = strip[-2] if len(strip) > 1 else None
        t = tot.get(cd, {}).get(latest, {}).get(rnd or 1) if latest else None
        out[cd] = {"n": "{0} · {1}".format(dn, label or "circonscription {0}".format(num)), "dn": dn, "d": dept,
                   "num": num, "s": slug(cd), "rg": region(dept),
                   "won": display(w["name"]) if w else None, "wn": w["nuance"] if w else None,
                   "c": colour(w["nuance"]) if w else "#C9CED6", "r1": rnd == 1, "yr": latest,
                   "mg": margin(deciding)[1] if w else None, "mv": margin(deciding)[0] if w else None,
                   "top": [[colour(x["nuance"]), x["nuance"], x["share"], display(x["name"])] for x in deciding[:3]],
                   "t1": [[colour(x["nuance"]), x["nuance"], x["share"], display(x["name"])] for x in first[:4]],
                   "turn": round(100.0 * t["voters"] / t["registered"], 1) if t and t["registered"] else None,
                   "mp": mp[1] if mp else None, "pid": mp[0] if mp else None, "grp": mp[4] if mp else None,
                   "gc": gcol if mp else "#C9CED6", "gn": gname, "prof": links.get(mp[0]) if mp else None,
                   "same": bool(mp and w and fold(mp[1]) == fold(w["name"])),
                   "gain": [before[2], before[0]] if before and w and _parties().bloc(before[2]) != _parties().bloc(w["nuance"]) else None,
                   "strip": strip, "map": False}
    for f in feats:
        if f["properties"]["cd"] in out:
            out[f["properties"]["cd"]]["map"] = True
    return out


# -- pages -------------------------------------------------------------------------

INDEX_JS = r"""
(function(){
  var D = window.CS, SEATS = D.seats, map, layer, lyr = 'metro', mode = 'party', G = null;
  function norm(s){ return String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, ''); }
  function majCol(m){ return m == null ? '#ccc' : m < 2 ? '#B80000' : m < 5 ? '#F28B82' : m < 10 ? '#FAD2CF' : '#E8F0FE'; }
  function inRegion(cd){ var s = SEATS[cd]; if (!s) return false;
    return lyr === 'all' || (lyr === 'metro' ? (s.rg !== D.overseas && s.rg !== D.abroad) : s.rg === lyr); }
  function codes(){ return Object.keys(SEATS).filter(inRegion); }
  function panel(h){ document.getElementById('cs-panel').innerHTML = h; }
  function n(x){ return x == null ? '' : x.toLocaleString('fr-FR'); }
  function key(s){ return mode === 'group' ? [s.grp || 'Vacant', s.gc] : [s.wn || 'No result', s.c]; }

  function totals(){
    var el = document.getElementById('cs-tot'), t = {}, pc = {};
    codes().forEach(function(k){ var x = key(SEATS[k]); t[x[0]] = (t[x[0]] || 0) + 1; pc[x[0]] = x[1]; });
    var rows = Object.keys(t).map(function(p){ return [p, pc[p], t[p]]; }).sort(function(a, b){ return (a[0] === 'Vacant') - (b[0] === 'Vacant') || b[2] - a[2]; });
    var total = rows.reduce(function(a, r){ return a + r[2]; }, 0);
    if (!total) { el.innerHTML = '<span class="cs-mu">No results stored yet.</span>'; return; }
    var rings = Math.max(4, Math.round(Math.sqrt(total / 3.2))), R0 = 40, R1 = 118, radii = [], seats = [], cols = [];
    for (var r = 0; r < rings; r++) radii.push(R0 + (R1 - R0) * r / (rings - 1));
    var circ = radii.reduce(function(a, x){ return a + x; }, 0), placed = 0;
    radii.forEach(function(rad, k){ var m = k === rings - 1 ? total - placed : Math.round(total * rad / circ); placed += m;
      for (var i = 0; i < m; i++) seats.push([Math.PI * (1 - (m === 1 ? .5 : i / (m - 1))), rad]); });
    seats.sort(function(a, b){ return b[0] - a[0]; });
    rows.forEach(function(x){ for (var i = 0; i < x[2]; i++) cols.push(x[1]); });
    var dot = Math.max(1.6, Math.min(5, 82 / Math.sqrt(Math.max(total, 1))));
    var svg = '<svg viewBox="-125 -125 250 130" class="cs-hemi" role="img" aria-label="' + total + ' seats">' + seats.map(function(x, i){
      return '<circle cx="' + (x[1] * Math.cos(x[0])).toFixed(1) + '" cy="' + (-x[1] * Math.sin(x[0])).toFixed(1) + '" r="' + dot + '" fill="' + cols[i] + '"/>'; }).join('') +
      '<text x="0" y="-6" text-anchor="middle" font-size="22" font-weight="900" fill="#20242a">' + total + '</text></svg>';
    var where = lyr === 'all' ? '' : lyr === 'metro' ? ' in metropolitan France' : ' · ' + esc(lyr);
    el.innerHTML = '<div class="cs-hemiw">' + svg + '<div style="display:grid;gap:.45rem"><div class="h"><b>' + total + ' circonscriptions' + where + '</b><span>' +
      (mode === 'group' ? 'the sitting deputies by Assemblée group, from the members we keep' : 'the deputies elected in ' + D.year + ', by the Ministry\'s nuance') +
      (lyr === 'all' ? ' · 289 for a majority' : '') + '</span></div>' +
      '<div class="cs-chips">' + rows.map(function(r){ return '<span><i style="background:' + r[1] + '"></i>' + esc(r[0]) + ' <b>' + r[2] + '</b></span>'; }).join('') + '</div></div></div>';
  }

  function bar(top){ return '<div class="cs-bar2">' + top.map(function(t){ return '<i title="' + esc(t[1]) + ' ' + t[2] + '%" style="width:' + t[2] + '%;background:' + t[0] + '"></i>'; }).join('') + '<i style="flex:1;background:#EEF1F6"></i></div>' +
    top.map(function(t){ return '<div class="cs-rp"><i style="background:' + t[0] + '"></i><span style="display:flex;justify-content:space-between;gap:.4rem"><span>' + esc(t[3]) + ' <small class="cs-mu">' + esc(t[1]) + '</small></span><b>' + (t[2] != null ? t[2].toFixed(1) + '%' : '') + '</b></span></div>'; }).join(''); }
  function panelSeat(cd){
    var s = SEATS[cd]; if (!s) return;
    var h = '<div><h3>' + esc(s.n) + '</h3><span class="cs-mu">' + esc(s.rg) + (s.map ? '' : ' · not on the map') + '</span></div>';
    if (s.mp) h += '<div class="cs-rp"><i style="background:' + s.gc + '"></i><span><b>' + (s.prof ? '<a href="' + esc(s.prof) + '">' + esc(s.mp) + '</a>' : esc(s.mp)) + '</b> sits now<br><small class="cs-mu">' + esc(s.gn || s.grp || '') + '</small></span></div>';
    else h += '<span class="cs-mu">No sitting deputy for this seat in the members we keep.</span>';
    if (s.won) h += '<span class="cs-mu">Elected ' + s.yr + (s.r1 ? ' in the first round' : '') + ': <b style="color:#20242a">' + esc(s.won) + '</b> (' + esc(s.wn) + ')' + (s.mp && !s.same ? ' · ' + esc(D.notSame) : '') + '</span>';
    if (s.gain) h += '<span><span class="cs-badge">Won from ' + esc(s.gain[0]) + ', who held it after ' + esc(s.gain[1]) + '</span></span>';
    if (s.top.length) h += '<div class="cs-lvl">' + s.yr + ' · ' + (s.r1 ? 'first round (decisive)' : 'second round') + '</div>' + bar(s.top);
    if (!s.r1 && s.t1.length) h += '<div class="cs-lvl">' + s.yr + ' · first round</div>' + bar(s.t1);
    if (s.mg != null) h += '<span class="cs-mu">Winning margin <b style="color:#20242a">' + s.mg.toFixed(1) + ' points</b> (' + n(s.mv) + ' votes)' + (s.turn ? ' · turnout ' + s.turn + '%' : '') + '</span>';
    if (s.strip.length > 1) h += '<div class="cs-lvl">Who won, ' + s.strip[0][0] + '–' + s.strip[s.strip.length - 1][0] + '</div>' + s.strip.map(function(x){ return '<div class="cs-rp"><i style="background:' + x[1] + '"></i><span>' + esc(x[0]) + ' · ' + esc(x[3]) + ' <small class="cs-mu">' + esc(x[2]) + '</small></span></div>'; }).join('');
    h += '<div class="cs-btns"><a href="/fr/constituencies/' + s.s + '.html">Seat page →</a></div>';
    panel(h);
  }

  function draw(){
    totals(); table();
    if (!map || !G) return;
    if (layer) map.removeLayer(layer);
    var seen = {}, leg = document.getElementById('cs-leg');
    layer = L.geoJSON(G, {style:function(f){ var s = SEATS[f.properties.cd] || {}, on = inRegion(f.properties.cd);
        return {color:'#fff', weight:.4, fillColor:!on ? '#E3E7EC' : mode === 'maj' ? majCol(s.mg) : mode === 'group' ? (s.gc || '#ccc') : (s.c || '#ccc'), fillOpacity:on ? .88 : .6}; },
      onEachFeature:function(f, l){ var s = SEATS[f.properties.cd]; if (!s) return; l.bindTooltip(esc(s.n) + (s.mp ? ' · ' + esc(s.mp) : ''));
        l.on('click', function(){ panelSeat(f.properties.cd); }); }}).addTo(map);
    var shown = L.geoJSON({type:'FeatureCollection', features:G.features.filter(function(f){ return inRegion(f.properties.cd); })});
    if (lyr === 'metro' || lyr === 'all') map.fitBounds([[41.3, -5.2], [51.1, 9.6]]);
    else if (shown.getLayers().length && lyr !== D.overseas) map.fitBounds(shown.getBounds().pad(.03));
    else if (lyr === D.overseas) map.fitBounds([[-22, -62], [17, 56]]);
    if (mode === 'maj') { leg.innerHTML = '<span><i style="background:#B80000"></i>under 2 points</span><span><i style="background:#F28B82"></i>2–5</span><span><i style="background:#FAD2CF"></i>5–10</span><span><i style="background:#E8F0FE;border:1px solid #ccd"></i>10+</span><span class="cs-mu">the winner\'s lead in the deciding round, ' + D.year + '</span>'; return; }
    codes().forEach(function(k){ var x = key(SEATS[k]); seen[x[0]] = x[1]; });
    leg.innerHTML = Object.keys(seen).sort().map(function(p){ return '<span><i style="background:' + seen[p] + '"></i>' + esc(p) + '</span>'; }).join('');
  }
  function goSeat(cd){
    if (!inRegion(cd)) { lyr = 'all'; reg.value = ''; [].forEach.call(document.querySelectorAll('#cs-tabs button'), function(x){ x.classList.toggle('on', x.dataset.l === 'all'); }); draw(); }
    if (map && G) { var fs = G.features.filter(function(x){ return x.properties.cd === cd; }); if (fs.length) map.fitBounds(L.geoJSON(fs).getBounds().pad(1.5)); }
    panelSeat(cd);
  }

  var q = document.getElementById('cs-q'), body = document.getElementById('cs-body'), cnt = document.getElementById('cs-n'), sort = 'mg', dir = 1;
  function table(){
    var qq = norm(q.value);
    var rows = codes().map(function(k){ var s = SEATS[k]; return {cd:k, seat:s.n, won:s.won || '', wn:s.wn || '', mp:s.mp || '', grp:s.grp || '', mg:s.mg, turn:s.turn, rg:s.rg, s:s}; })
      .filter(function(r){ return !qq || norm(r.seat + ' ' + r.cd + ' ' + r.won + ' ' + r.wn + ' ' + r.mp + ' ' + r.grp + ' ' + r.rg).indexOf(qq) >= 0; });
    rows.sort(function(a, b){ var x = a[sort], y = b[sort]; return (x == null) - (y == null) || (x > y ? 1 : x < y ? -1 : 0) * dir; });
    body.innerHTML = '<table class="cs"><thead><tr><th data-s="seat">Circonscription</th><th data-s="won">Elected ' + D.year + '</th><th data-s="wn">Nuance</th><th data-s="mp">Sits now</th><th data-s="grp">Group</th><th data-s="mg" class="n">Margin (pts)</th><th data-s="turn" class="n">Turnout</th><th data-s="rg">Region</th></tr></thead><tbody>' + rows.map(function(r){
        return '<tr><td><a href="/fr/constituencies/' + r.s.s + '.html">' + esc(r.seat) + '</a></td><td>' + esc(r.won) + '</td><td><i class="cs-sw" style="background:' + r.s.c + '"></i>' + esc(r.wn) +
          '</td><td>' + (r.s.prof ? '<a href="' + esc(r.s.prof) + '">' + esc(r.mp) + '</a>' : esc(r.mp)) + '</td><td><i class="cs-sw" style="background:' + r.s.gc + '"></i>' + esc(r.grp) + '</td><td class="n' + (r.mg != null && r.mg < 2 ? ' mg' : '') + '">' + (r.mg == null ? '' : r.mg.toFixed(1)) +
          '</td><td class="n">' + (r.turn == null ? '' : r.turn.toFixed(1) + '%') + '</td><td>' + esc(r.rg) + '</td></tr>'; }).join('') + '</tbody></table>';
    cnt.textContent = rows.length + ' circonscriptions';
    [].forEach.call(body.querySelectorAll('th[data-s]'), function(th){ th.onclick = function(){ dir = sort === th.dataset.s ? -dir : 1; sort = th.dataset.s; table(); }; });
  }
  var reg = document.getElementById('cs-reg');
  document.getElementById('cs-tabs').addEventListener('click', function(ev){ var b = ev.target.closest('button'); if (!b) return;
    [].forEach.call(this.querySelectorAll('button'), function(x){ x.classList.toggle('on', x === b); }); lyr = b.dataset.l; reg.value = ''; draw(); });
  reg.addEventListener('change', function(){ if (!reg.value) return; lyr = reg.value;
    [].forEach.call(document.querySelectorAll('#cs-tabs button'), function(x){ x.classList.remove('on'); }); draw(); });
  document.getElementById('cs-mode').addEventListener('click', function(ev){ var b = ev.target.closest('button'); if (!b) return;
    [].forEach.call(this.querySelectorAll('button'), function(x){ x.classList.toggle('on', x === b); }); mode = b.dataset.c; draw(); });
  var sug = document.getElementById('cs-sug'), picks = [];
  function suggest(){
    var qq = norm(q.value.trim()); picks = [];
    if (qq.length < 2) { sug.hidden = true; return; }
    Object.keys(SEATS).forEach(function(k){ var s = SEATS[k];
      if (norm(s.n).indexOf(qq) >= 0) picks.push({cd:k, t:s.n, sub:(s.mp || 'no sitting deputy') + (s.grp ? ' · ' + s.grp : ''), rank:norm(s.n).indexOf(qq) === 0 ? 0 : 1});
      else if (s.mp && norm(s.mp).indexOf(qq) >= 0) picks.push({cd:k, t:s.mp, sub:'Deputy for ' + s.n, rank:2});
      else if (s.won && norm(s.won).indexOf(qq) >= 0) picks.push({cd:k, t:s.won, sub:'Elected ' + s.yr + ' in ' + s.n, rank:3}); });
    picks.sort(function(a, b){ return a.rank - b.rank || (a.t > b.t ? 1 : -1); }); picks = picks.slice(0, 8);
    sug.innerHTML = picks.map(function(p, i){ return '<button type="button" data-i="' + i + '"><b>' + esc(p.t) + '</b><small>' + esc(p.sub) + '</small></button>'; }).join('') ||
      '<div class="cs-mu" style="padding:.5rem .7rem">No circonscription or deputy matches</div>';
    sug.hidden = false;
  }
  function choose(p){ if (!p) return; sug.hidden = true; goSeat(p.cd); document.querySelector('.cs-mapwrap').scrollIntoView({behavior:'smooth', block:'start'}); }
  sug.addEventListener('mousedown', function(ev){ var b = ev.target.closest('button'); if (b) { ev.preventDefault(); choose(picks[+b.dataset.i]); } });
  q.addEventListener('keydown', function(ev){ if (ev.key === 'Enter') { ev.preventDefault(); choose(picks[0]); } if (ev.key === 'Escape') sug.hidden = true; });
  q.addEventListener('blur', function(){ setTimeout(function(){ sug.hidden = true; }, 150); });
  q.addEventListener('input', function(){ suggest(); table(); });

  draw();
  var close = Object.keys(SEATS).sort(function(a, b){ return (SEATS[a].mg == null) - (SEATS[b].mg == null) || SEATS[a].mg - SEATS[b].mg; })[0];
  if (!D.hasMap) { var box = document.getElementById('cs-map'); box.style.height = 'auto'; box.style.background = '#F4F7FC';
    box.innerHTML = '<p class="cs-note" style="padding:1rem">' + esc(D.noMap) + '</p>'; if (close) panelSeat(close); return; }
  if (!window.L) { document.getElementById('cs-map').innerHTML = '<p class="cs-note" style="padding:1rem">The map could not load.</p>'; return; }
  map = L.map('cs-map', {zoomSnap:.25}).setView([46.6, 2.4], 5.5);
  map.attributionControl.setPrefix('').addAttribution('Boundaries: data.gouv.fr (Licence Ouverte 2.0)');
  getJSON('/geo/fr-circ.geojson').then(function(j){ G = j; draw();
    var first = Object.keys(SEATS).filter(function(k){ return SEATS[k].map; }).sort(function(a, b){ return (SEATS[a].mg == null) - (SEATS[b].mg == null) || SEATS[a].mg - SEATS[b].mg; })[0];
    if (first) panelSeat(first); });
})();
"""

MINI_JS = r"""
  if (!window.L || !document.getElementById('sp-mini')) return;
  if (!window.SP.onmap) { document.getElementById('sp-mini').innerHTML = '<p class="cs-note" style="padding:1rem">' + esc(window.SP.offmap) + '</p>'; return; }
  var mini = L.map('sp-mini', {zoomControl:false, attributionControl:false, dragging:false, scrollWheelZoom:false, doubleClickZoom:false, boxZoom:false, keyboard:false});
  getJSON('/geo/fr-circ.geojson').then(function(g){
    L.geoJSON(g, {filter:function(f){ return f.properties.cd !== CD; }, style:{color:'#fff', weight:.6, fillColor:'#C9CED6', fillOpacity:1}}).addTo(mini);
    var me = L.geoJSON(g.features.filter(function(f){ return f.properties.cd === CD; }), {style:{color:'#20242a', weight:2, fillColor:'#2F6FE0', fillOpacity:.55}}).addTo(mini);
    if (me.getLayers().length) { mini.invalidateSize(); mini.fitBounds(me.getBounds().pad(1.2)); }
  });
})();
"""


def seat_js():
    """The UK seat page's chart (src/constituencies.SEAT_JS) with France's own small map."""
    chart = uk.SEAT_JS.split("\n  // where it is", 1)[0]
    return chart.replace("toLocaleString('en-GB')", "toLocaleString('fr-FR')").replace(
        "<span>Majority</span>", "<span>Margin</span>") + "\n" + MINI_JS


def _head(title):
    return uk._head(title)


def index_page(seats, built, credit, has_map=True):
    from src import brand
    data = {"seats": seats, "year": LATEST, "overseas": OVERSEAS, "abroad": ABROAD,
            "notSame": "not the deputy who sits now", "hasMap": has_map, "noMap": NO_MAP}
    present = {s["rg"] for s in seats.values()}
    tabs = ('<button data-l="metro" class="on">Metropolitan France</button><button data-l="all">All 577</button>' +
            "".join('<button data-l="{0}">{1}</button>'.format(e(k), e(lab)) for k, lab in ((OVERSEAS, "Overseas"), (ABROAD, "French abroad"))
                    if k in present))
    regions = ('<select id="cs-reg" aria-label="Region"><option value="">A region…</option>' +
               "".join('<option value="{0}">{0}</option>'.format(e(r)) for r, _ds in REGIONS if r in present) + "</select>")
    return (_head("Constituencies · France · CitizenGO staff") +
            brand.header("France · Assemblée nationale", "Constituencies") +
            '<p class="cs-note" style="margin:0 0 .75rem">' + e(TWO_ROUNDS) + ' ' + e(BOUNDARIES) + '</p>'
            '<div class="cs-bar"><div class="cs-seg" id="cs-tabs">' + tabs + '</div>' + regions +
            '<div class="cs-seg" id="cs-mode"><button data-c="party" class="on">Elected 2024</button><button data-c="group">Group now</button><button data-c="maj">Margin</button></div>'
            '<span class="cs-qw"><input id="cs-q" type="search" placeholder="Circonscription, department or deputy" aria-label="Circonscription, department or deputy" autocomplete="off"><span class="cs-sug" id="cs-sug" hidden></span></span>'
            '<span class="cs-note" id="cs-n"></span></div>'
            '<div class="cs-tot" id="cs-tot"></div>'
            '<div class="cs-mapwrap"><div><div id="cs-map"></div><div class="cs-leg" id="cs-leg"></div></div><div class="cs-panel" id="cs-panel"><h3>Click a circonscription</h3><span class="cs-mu">Its deputy and its results.</span></div></div>'
            '<div class="cs-wrap" id="cs-body"></div>'
            '<p class="cs-foot">The 577 circonscriptions of the Assemblée nationale. Map colours: the Ministry\'s nuance of the deputy elected at the '
            '30 June and 7 July 2024 general election, the Assemblée group of the deputy who sits now, or the winner\'s lead in the deciding round. '
            + e(SITTING) + ' The 11 seats of the French abroad and the 7 of New Caledonia, French Polynesia, Wallis and Futuna and Saint-Martin/'
            'Saint-Barthélemy are not in the boundary file: they are in the table and the tabs. Nuances are the Ministry\'s for each election '
            '(FN and REM in 2017, NUP in 2022, UG and UXD in 2024), never relabelled. ' + e(SUMMED) + ' Results: ' + e(credit) + '. ' + e(LICENCE) +
            (' ' + e(GEO_LICENCE) if has_map else ' ' + e(NO_MAP)) + ' Built ' + e(built) + '.</p>'
            "<script>" + uk.COMMON_JS + "window.CS = " + uk._data(data) + ";" + INDEX_JS + "</script></body></html>")


def _num(n):
    return "{0:,}".format(n).replace(",", " ") if n is not None else ""


def _pct(x):
    return "{0:.2f}".format(x).replace(".", ",") if x is not None else ""


def _round_table(rows, tot):
    t = ('<table class="cs"><tr><th></th><th>Candidate</th><th>Nuance</th><th class="n">Votes</th><th class="n">% cast</th>'
         '<th>Result</th></tr>')
    for r in rows:
        t += ('<tr{0}><td><i class="cs-sw" style="background:{1}"></i></td><td>{2}</td><td>{3}</td><td class="n">{4}</td>'
              '<td class="n">{5}</td><td>{6}</td></tr>').format(
            ' class="won"' if r["elected"] else "", colour(r["nuance"]), e(display(r["name"])),
            '<abbr title="{0}">{1}</abbr>'.format(e(_parties().info(r["nuance"])[1]), e(r["nuance"] or "")),
            _num(r["votes"]), _pct(r["share"]), "elected" if r["elected"] else "")
    if tot:
        t += ('<tr class="sum"><td></td><td colspan="2">Votes cast · blank · spoilt</td><td class="n">{0}</td><td colspan="2">'
              '{1} · {2}</td></tr><tr class="sum"><td></td><td colspan="2">Registered · turnout</td><td class="n">{3}</td>'
              '<td colspan="2">{4}</td></tr>').format(
            _num(tot["expressed"]), _num(tot["blank"]), _num(tot["spoilt"]), _num(tot["registered"]),
            "{0:.1f}%".format(100.0 * tot["voters"] / tot["registered"]) if tot["registered"] and tot["voters"] is not None else "")
    return t + "</table>"


def story(by):
    """The seat page's chart: each bloc's first-round share at each election, the winner's bloc, the margin."""
    p = _parties()
    years = sorted(by)
    sh, win, wname, maj = {}, {}, {}, {}
    for y in years:
        fam = {}
        for r in by[y].get(1, []):
            b = p.bloc(r["nuance"])
            fam[b] = round(fam.get(b, 0) + (r["share"] or 0), 1)
        sh[str(y)] = fam
        w, rnd = winner(by[y])
        win[str(y)] = p.bloc(w["nuance"]) if w else ""
        wname[str(y)] = "{0} ({1})".format(display(w["name"]), w["nuance"]) if w else ""
        m = margin(by[y].get(rnd, [])) if w else [None, None]
        maj[str(y)] = m
    shown = [b for b in p.BLOCS if any(sh[str(y)].get(b, 0) >= 5 for y in years)]
    return {"el": [str(y) for y in years], "fam": shown, "col": {b: p.BLOC_COLOURS[b] for b in shown},
            "sh": {k: {b: v for b, v in s.items() if b in shown} for k, s in sh.items()}, "win": win, "wname": wname, "maj": maj}


def seat_page(cd, s, by, tot, built, credit, has_map=True):
    from src import brand
    years = sorted(by, reverse=True)
    glance = [("Department", "{0} ({1})".format(s["dn"], s["d"])), ("Region", s["rg"])]
    if s.get("won"):
        glance.append(("Elected {0}".format(s["yr"]), "{0} ({1}){2}".format(s["won"], s["wn"], ", in the first round" if s["r1"] else "")))
    if s.get("mg") is not None:
        glance.append(("Margin", "{0:.1f} points, {1} votes".format(s["mg"], _num(s["mv"]))))
    if s.get("turn") is not None:
        glance.append(("Turnout", "{0:.1f}% ({1}, {2} round)".format(s["turn"], s["yr"], "first" if s["r1"] else "second")))
    if years:
        glance.append(("On record", "general elections of " + ", ".join(str(y) for y in sorted(by)) + ", both rounds"))
    glance_html = '<table class="sp-kv">' + "".join("<tr><td>{0}</td><td>{1}</td></tr>".format(e(k), e(v)) for k, v in glance) + "</table>"
    if s.get("mp"):
        name = '<a href="{0}">{1}</a>'.format(e(s["prof"]), e(s["mp"])) if s.get("prof") else e(s["mp"])
        who = ('<div class="cs-rp"><i style="background:{0}"></i><span><b>{1}</b><br><small class="cs-mu">{2}</small></span></div>'
               '{3}').format(e(s["gc"]), name, e(s["gn"] or s["grp"] or ""),
                             "" if s.get("same") or not s.get("won") else '<p class="cs-note">{0} {1}</p>'.format(
                                 e("Elected in {0}: {1} ({2}).".format(s["yr"], s["won"], s["wn"])), e(SITTING)))
    else:
        who = '<p class="cs-note">No sitting deputy for this seat in the members we keep{0}.</p>'.format(
            "; elected in {0}: {1}".format(s["yr"], e(s["won"])) if s.get("won") else "")
    parts = []
    for i, y in enumerate(years):
        w, rnd = winner(by[y])
        for r in sorted(by[y], reverse=True):
            label = "second round" if r == 2 else ("first round, decisive" if rnd == 1 else "first round")
            summary = "<b>{0} · {1}</b>{2}".format(y, label, " · {0} <span class=\"cs-mu\">({1})</span>".format(
                e(display(w["name"])), e(w["nuance"])) if w and r == rnd else "")
            if w and r == rnd and i + 1 < len(years):
                wp, _ = winner(by[years[i + 1]])
                if wp and _parties().bloc(wp["nuance"]) != _parties().bloc(w["nuance"]):
                    summary += ' <span class="sp-gain">gain</span>'
            parts.append('<details class="sp-el"{0}><summary>{1}</summary><div class="sp-tw">{2}</div></details>'.format(
                " open" if i == 0 else "", summary, _round_table(by[y][r], tot.get(y, {}).get(r))))
    results = "<h3>Election results</h3>" + ("".join(parts) or '<p class="cs-note">No results stored for this seat yet.</p>')
    held = [[x[0], x[3], x[2], x[1]] for x in reversed(s["strip"])]
    mps = ('<div class="sp-tw"><table class="cs"><tr><th>Elected</th><th>Deputy</th><th>Nuance</th></tr>' + "".join(
        '<tr><td>{0}</td><td><b>{1}</b></td><td><i class="cs-sw" style="background:{2}"></i>{3}</td></tr>'.format(
            e(y), e(n), e(c), e(nu)) for y, n, nu, c in held) + "</table></div>") if held else '<p class="cs-note">No results stored yet.</p>'
    chart = story(by) if by else {"el": []}
    chart_card = ""
    if len(chart["el"]) > 1:
        chart_card = ('<div class="sp-card"><h3>First-round share by bloc since {0} <span class="cs-seg" id="sp-pick"><button data-k="A" class="on">Lines</button>'
                      '<button data-k="C">Margin</button><button data-k="T">Table</button></span></h3><div class="sp-chart" id="sp-chart"></div>'
                      '<div class="cs-leg" id="sp-leg"></div><span class="cs-note">Each bloc\'s share of the first-round votes cast, blocs with 5% or more '
                      'at one election at least. The blocs are our grouping of the Ministry\'s nuances (Left: FI, NUP, UG, SOC, COM, ECO, DVG ...; '
                      'Centre: REM, ENS, MoDem, Horizons, UDI, DVC; Right: LR, DVD, DLF, DSV; Far right: FN, RN, UXD, REC, EXD). The larger point '
                      'is the winner\'s bloc; the margin is the winner\'s lead in the deciding round, in points.</span></div>').format(e(chart["el"][0]))
    body = (brand.header("Circonscription · " + e(s["rg"]), e(s["n"])) +
            '<p class="cs-note" style="margin:0 0 .75rem">' + e(TWO_ROUNDS) + '</p>' + chart_card +
            '<div class="sp-row3"><div class="sp-card"><h3>At a glance</h3>{0}</div><div class="sp-card"><h3>Where it is</h3><div id="sp-mini"></div></div>'
            '<div class="sp-card"><h3>Who sits now</h3>{1}</div></div>'
            '<div class="sp-two"><div class="sp-card">{2}</div><div class="sp-card"><h3>Deputies elected</h3>{3}</div></div>'
            '<p class="cs-foot"><a href="/fr/constituencies.html">← All circonscriptions</a> · {4} Results: {5}. {6} Built {7}.</p>').format(
        glance_html, who, results, mps, e(BOUNDARIES + " " + SUMMED), e(credit), e(LICENCE), e(built))
    sp = {"chart": chart if len(chart["el"]) > 1 else {"el": []}, "cd": cd, "la": None, "onmap": s.get("map", False),
          "offmap": (NO_MAP if not has_map else "Not on the map: the boundary file has no shape for this seat" + (
              " (the French abroad vote by country of residence)." if s["d"] == "ZZ" else "."))}
    return (_head(e(s["n"]) + " · France · Constituencies") + body + "<script>" + uk.COMMON_JS + "window.SP = " + uk._data(sp) + ";" +
            seat_js() + "</script></body></html>")


def write(site_dir, code, conn, today=None):
    """The index, a page per circonscription and the served boundary file; [] for any edition but France's."""
    if code != "fr" or conn is None:
        return []
    from src import brand, fr_seat_results, home_page
    hist = history(conn)
    if not hist[0]:
        return []
    feats = features()
    today = today or datetime.date.today()
    built = today.strftime("%-d %B %Y") if hasattr(today, "strftime") else str(today)
    credit = fr_seat_results.CREDIT
    seats = seats_data(conn, feats, hist)
    base = os.path.join(site_dir, code)
    out_dir = os.path.join(base, "constituencies")
    shutil.rmtree(out_dir, ignore_errors=True)
    os.makedirs(out_dir, exist_ok=True)
    written = []
    src = os.path.join(uk.GEO, GEO_NAME + ".geojson")
    if os.path.exists(src):
        os.makedirs(os.path.join(site_dir, "geo"), exist_ok=True)
        dst = os.path.join(site_dir, "geo", GEO_NAME + ".geojson")
        shutil.copyfile(src, dst)
        written.append(dst)
    path = os.path.join(base, "constituencies.html")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(brand.inject(index_page(seats, built, credit, bool(feats))), "fr/constituencies.html"))
    written.append(path)
    res, tot = hist
    for cd, s in seats.items():
        rel = "fr/constituencies/{0}.html".format(s["s"])
        with open(os.path.join(site_dir, rel), "w", encoding="utf-8") as handle:
            handle.write(home_page.wrap(brand.inject(seat_page(cd, s, res.get(cd, {}), tot.get(cd, {}), built, credit, bool(feats))), rel))
        written.append(os.path.join(site_dir, rel))
    return written
