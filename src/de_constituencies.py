"""Constituencies for the Germany edition (29 October 2026): a map of the 299
Bundestag Wahlkreise with who won each and whether they took the seat, and a
page per Wahlkreis with its results history, built like Australia's
(src/au_constituencies.py, #524) and Brazil's (src/br_constituencies.py,
#536) from the UK's parts (src/constituencies.py): the same styles, the
hemicycle, the side panel, the sortable table, the seat page's vote-share
chart.

    write(site_dir, code, conn, today=None) -> [paths]     (Germany only; [] for any other edition)

  /de/constituencies.html             the index: Land tabs (Germany and each
                                      Land), First vote / Second vote / Margin
                                      colouring, the 299 Wahlkreise by the
                                      party that won the first vote, the map
                                      and its panel, the table
  /de/constituencies/<slug>.html      a page per Wahlkreis ('001-flensburg-schleswig')
  /geo/de-wk.geojson                  the 299 Wahlkreise of 2025 (tools/fetch_boundaries.py --de)

TWO VOTES. A voter's first vote (Erststimme) elects a Wahlkreis member; the
second (Zweitstimme) decides each party's share of the 630 seats, Land by
Land. Since the 2023 reform a Wahlkreis winner takes the seat only if the
party's second votes in the Land cover it (Zweitstimmendeckung): in 2025 23
did not, and those Wahlkreise have no directly elected member. The pages say
who won the first vote and whether the seat was taken.

LINKED BY NAME, AS CANADA'S (Christopher, 29 October 2026: "Yes, link by
name like Canada"). The Wahlkreise are redrawn before most elections, and
their numbers move with them: 2025's renumbering left 192 of 299 with no
earlier election under the same number, though 184 of them kept their name
(Köln I was 93 in 2021, 92 in 2025). A Wahlkreis page's history is the
results under the same name (spelling folded), whatever its number then,
back to the first election where no Wahlkreis, or more than one, bore the
name. An older result is that Wahlkreis on the boundaries of its day, never a
notional result on today's lines; a redraw that kept the name may have moved
the area, and every page says so, and names the number each election had.
The one exception is the Bundeswahlleiterin's own: the 2021 result
recalculated onto the 2025 Wahlkreise, shown as the change since 2021 in the
2025 table and said so.

Sources, all read from the store and data/geo, nothing fetched here:
de_seat_areas, de_seat_results and de_seat_list (tools/pull_de_seat_results.py:
the Bundeswahlleiterin's results, 1949-2025), de_mdb_terms and de_mdb (the
Bundestag's register: who held each Wahlkreis's direct mandate, by
Wahlperiode and Wahlkreis number; 1949's numbers were the Länder's own and
are not joined), de_members (abgeordnetenwatch's sitting members, for who
sits now and the profile links: one member per Wahlkreis and mandate, never
guessed).

Datenlizenz Deutschland - Namensnennung - 2.0 (results and boundaries),
credited on every page.
"""

from __future__ import annotations

import datetime
import glob
import json
import os
import re
import shutil

from src import constituencies as uk

e = uk.e
GEO_NAME = "de-wk"
LATEST = 2025
ELECTION_DAY = "23 February 2025"
OTHER = "#BFC4CA"
LANDS = (("all", "Germany"), ("SH", "Schleswig-Holstein"), ("HH", "Hamburg"), ("NI", "Niedersachsen"), ("HB", "Bremen"),
         ("NW", "Nordrhein-Westfalen"), ("HE", "Hessen"), ("RP", "Rheinland-Pfalz"), ("BW", "Baden-Württemberg"),
         ("BY", "Bayern"), ("SL", "Saarland"), ("BE", "Berlin"), ("BB", "Brandenburg"), ("MV", "Mecklenburg-Vorpommern"),
         ("SN", "Sachsen"), ("ST", "Sachsen-Anhalt"), ("TH", "Thüringen"))
LAND_NAMES = dict(LANDS)
LICENCE = ("Results: © Die Bundeswahlleiterin, Wiesbaden. Boundaries: © Die Bundeswahlleiterin, Statistisches Bundesamt, "
           "Wiesbaden 2024, Wahlkreiskarte für die Wahl zum 21. Deutschen Bundestag; Grundlage der Geoinformationen "
           "© Geobasis-DE / BKG 2024. Both Datenlizenz Deutschland – Namensnennung – 2.0.")
TWO_VOTES = ("Each voter has two votes. The first (Erststimme) elects the Wahlkreis's member; the second (Zweitstimme) "
             "decides each party's share of the Bundestag's 630 seats, Land by Land. Since the 2023 reform a Wahlkreis "
             "winner takes the seat only if the party's second votes in the Land cover it (Zweitstimmendeckung): in 2025, "
             "23 of the 299 winners did not, and those Wahlkreise have no directly elected member.")
NO_SEAT = "won the first vote but took no seat: the party's second votes in the Land did not cover it (Zweitstimmendeckung)"


def _parties():
    from src import de_parties
    return de_parties


def colour(party):
    return _parties().colour(party) if party else OTHER


def key(party):
    return _parties().canonical(party) if party else ""


def fold(name):
    from src import de_seat_results
    return de_seat_results.fold(name)


def slug(wkr, name):
    """'001-flensburg-schleswig', 'Köln I' (92) -> '092-koln-i'."""
    import unicodedata
    plain = unicodedata.normalize("NFD", (name or "").lower().replace("ß", "ss"))
    plain = "".join(c for c in plain if unicodedata.category(c) != "Mn")
    return "{0:03d}-{1}".format(wkr, re.sub(r"[^a-z0-9]+", "-", plain).strip("-"))


def renumbered(ar, wkr, name, before=None):
    """[(year, number)] of the linked elections (linked(), before `before` if
    given) where the Wahlkreis had another number than today's: named on the
    page beside each such result."""
    return [(y, n) for y, n in linked(ar, wkr, name) if n != wkr and (before is None or y < before)]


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


def areas(conn):
    """{year: {wkr: area row}}."""
    out = {}
    for r in _rows(conn, "SELECT * FROM de_seat_areas ORDER BY year, wkr"):
        out.setdefault(r["year"], {})[r["wkr"]] = r
    return out


def results(conn):
    """{(year, wkr): [party row, ...] by first votes, then second}."""
    out = {}
    for r in _rows(conn, "SELECT * FROM de_seat_results ORDER BY year, wkr, COALESCE(erst, -1) DESC, COALESCE(zweit, -1) DESC"):
        out.setdefault((r["year"], r["wkr"]), []).append(r)
    return out


def linked(ar, wkr, name):
    """[(year, number)], newest first: the latest election under today's number,
    then each earlier one where exactly one Wahlkreis bore this name (folded),
    whatever its number then; back to the first where none, or more than one,
    did."""
    want, out = fold(name), []
    for year in sorted(ar, reverse=True):
        if not out:
            a = ar[year].get(wkr)
            if not a or fold(a["name"]) != want:
                break
            out.append((year, wkr))
            continue
        hits = [n for n, a in ar[year].items() if fold(a["name"]) == want]
        if len(hits) != 1:
            break
        out.append((year, hits[0]))
    return out


def chain(ar, wkr, name):
    """The linked elections' years, newest first (linked())."""
    return [y for y, _n in linked(ar, wkr, name)]


def holders(conn):
    """{(year, wkr): [names]} of the direct mandates in the Bundestag's register,
    by Wahlperiode and number, in the order they were held (a by-election's
    winner second). 1949 is left out: its numbers were the Länder's own."""
    from src import de_seat_results as ds
    wp_year = {wp: y for y, wp in ds.ELECTIONS.items() if y != 1949}
    rows = _rows(conn, "SELECT t.wp, t.wkr_nummer, t.wkr_name, t.von, m.titel, m.vorname, m.adel, m.praefix, m.nachname "
                       "FROM de_mdb_terms t JOIN de_mdb m ON m.mdb_id = t.mdb_id WHERE t.mandatsart = 'Direktwahl'")
    out = {}
    for r in rows:
        year = wp_year.get(r["wp"])
        try:
            wkr = int(r["wkr_nummer"])
        except (TypeError, ValueError):
            continue
        if not year:
            continue
        name = " ".join(x for x in (r["titel"], r["vorname"], r["adel"], r["praefix"], r["nachname"]) if x)
        von = (r["von"] or "")[-4:] + (r["von"] or "")[3:5] + (r["von"] or "")[:2]
        out.setdefault((year, wkr), []).append((von, name, r["wkr_name"]))
    return {k: [n for _v, n, _w in sorted(v)] for k, v in out.items()}, {k: v[0][2] for k, v in out.items()}


def winner_name(year, a, held, held_as):
    """The first-vote winner's name, where a source says it: 2025's file, else the
    register when its Wahlkreis name (from 1994) agrees with the result file's."""
    if year == LATEST:
        return a.get("elected")
    names = held.get((year, a["wkr"]))
    if not names:
        return None
    reg = held_as.get((year, a["wkr"]))
    if reg and fold(reg) != fold(a["name"]):
        return None
    return " · then ".join(names)


def sitting(conn, profiles_dir=None):
    """{wkr: [[name, party, profile or None, 'direct'/'list'], ...]} of the sitting
    Bundestag (de_members), by the Wahlkreis each won or stood in."""
    from src import country_pages
    stems = {}
    if country_pages.profiles_on("de"):
        for path in glob.glob(os.path.join(profiles_dir or country_pages.PROFILES_DIR, "de", "*.md")):
            stem = os.path.basename(path)[:-3]
            hit = re.search(r"-(\d+)$", stem)
            if hit:
                stems[hit.group(1)] = "/de/members/{0}.html".format(stem)
    out = {}
    for r in _rows(conn, "SELECT person_id, name, party, constituency, mandate_won FROM de_members WHERE sitting = 1 "
                         "AND constituency LIKE '% (Bundestag 2025 - 2029)' ORDER BY name"):
        hit = re.match(r"\s*(\d+)\s*-", r["constituency"] or "")
        if not hit:
            continue
        how = "direct" if r["mandate_won"] == "constituency" else "list"
        out.setdefault(int(hit.group(1)), []).append([r["name"], r["party"] or "", stems.get(str(r["person_id"])), how])
    for wkr, ms in out.items():
        ms.sort(key=lambda m: (m[3] != "direct", m[0]))
    return out


def seats_data(conn, feats=None, ar=None, res=None, held=None, members=None):
    """{cd: the map's and panel's facts} for every Wahlkreis of 2025."""
    feats = features() if feats is None else feats
    ar = areas(conn) if ar is None else ar
    res = results(conn) if res is None else res
    held, held_as = holders(conn) if held is None else held
    members = sitting(conn) if members is None else members
    now = ar.get(LATEST, {})
    names = {int(f["properties"]["cd"]): f["properties"]["n"] for f in feats}
    for wkr, a in now.items():
        names.setdefault(wkr, a["name"])
    out = {}
    for wkr in sorted(names):
        a = now.get(wkr, {})
        rows = res.get((LATEST, wkr), [])
        link = linked(ar, wkr, a.get("name") or names[wkr]) if a else []
        years, num = [y for y, _n in link], dict(link)
        z = max((r for r in rows if r["zweit"]), key=lambda r: r["zweit"], default=None)
        strip = []
        for y in reversed(years[:12]):
            w = ar[y][num[y]]["winner_party"]
            strip.append([str(y), colour(w), w or "", ar[y][num[y]]["covered"]])
        runs = []
        for y in years:
            k = key(ar[y][num[y]]["winner_party"])
            if runs and runs[-1][0] == k:
                runs[-1][1] = y
            else:
                runs.append([k, y])
        cd = "{0:03d}".format(wkr)
        ms = members.get(wkr, [])
        out[cd] = {"n": a.get("name") or names[wkr], "s": slug(wkr, a.get("name") or names[wkr]), "nr": wkr,
                   "ld": a.get("land") or next((f["properties"]["ld"] for f in feats if int(f["properties"]["cd"]) == wkr), ""),
                   "wp": a.get("winner_party") or "No result", "c": colour(a.get("winner_party")) if a else "#C9CED6",
                   "cov": a.get("covered"), "won": a.get("elected"), "mj": a.get("margin"), "mjp": a.get("margin_pct"),
                   "to": a.get("turnout"), "z": z["party"] if z else None, "zc": colour(z["party"]) if z else "#C9CED6",
                   "zp": z["zweit_pct"] if z else None,
                   "top": [[colour(r["party"]), r["party"], r["erst_pct"],
                            round(r["erst_pct"] - r["erst_prev_pct"], 1) if r["erst_pct"] is not None and r["erst_prev_pct"] is not None else None]
                           for r in rows[:4] if r["erst_pct"] is not None],
                   "strip": strip, "since": runs[0][1] if runs else None, "first": years[-1] if years else None,
                   "mem": [m for m in ms if m[3] == "direct"], "lst": [m for m in ms if m[3] == "list"]}
        out[cd]["pv"] = LAND_NAMES.get(out[cd]["ld"], out[cd]["ld"])
    return out


# -- pages -------------------------------------------------------------------------

INDEX_JS = r"""
(function(){
  var D = window.CS, SEATS = D.seats, map, layer, lyr = 'all', mode = 'party', G = null;
  function norm(s){ return String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/ß/g, 'ss'); }
  function majCol(m){ return m == null ? '#ccc' : m < 2 ? '#B80000' : m < 5 ? '#F28B82' : m < 10 ? '#FAD2CF' : '#E8F0FE'; }
  function ini(n){ return String(n || '').replace(/^(Dr\.|Prof\.)\s*/g, '').split(' ').filter(Boolean).map(function(w){ return w[0]; }).slice(0, 2).join(''); }
  function inRegion(cd){ return lyr === 'all' || (SEATS[cd] && SEATS[cd].ld === lyr); }
  function codes(){ return Object.keys(SEATS).filter(inRegion); }
  function panel(h){ document.getElementById('cs-panel').innerHTML = h; }
  function pct(x){ return x == null ? '' : x.toFixed(1) + '%'; }
  function chg(x){ return x == null ? '' : (x > 0 ? '+' : '') + x.toFixed(1); }

  function totals(){
    var el = document.getElementById('cs-tot'), t = {}, pc = {}, off = {};
    codes().forEach(function(k){ var s = SEATS[k]; t[s.wp] = (t[s.wp] || 0) + 1; pc[s.wp] = s.c; if (s.cov === 0) off[s.wp] = (off[s.wp] || 0) + 1; });
    var rows = Object.keys(t).map(function(p){ return [p, pc[p], t[p]]; }).sort(function(a, b){ return b[2] - a[2] || (a[0] > b[0] ? 1 : -1); });
    var total = rows.reduce(function(a, r){ return a + r[2]; }, 0), none = Object.keys(off).reduce(function(a, p){ return a + off[p]; }, 0);
    var rings = Math.max(4, Math.round(Math.sqrt(total / 3.2))), R0 = 40, R1 = 118, radii = [], seats = [], cols = [];
    for (var r = 0; r < rings; r++) radii.push(R0 + (R1 - R0) * r / (rings - 1));
    var circ = radii.reduce(function(a, x){ return a + x; }, 0), placed = 0;
    radii.forEach(function(rad, k){ var m = k === rings - 1 ? total - placed : Math.round(total * rad / circ); placed += m;
      for (var i = 0; i < m; i++) seats.push([Math.PI * (1 - (m === 1 ? .5 : i / (m - 1))), rad]); });
    seats.sort(function(a, b){ return b[0] - a[0]; });
    rows.forEach(function(x){ var o = off[x[0]] || 0; for (var i = 0; i < x[2]; i++) cols.push([x[1], i >= x[2] - o]); });
    var dot = Math.max(1.6, Math.min(5, 82 / Math.sqrt(Math.max(total, 1))));
    var svg = '<svg viewBox="-125 -125 250 130" class="cs-hemi" role="img" aria-label="' + total + ' Wahlkreise by the party that won the first vote">' + seats.map(function(x, i){
      var c = cols[i] || ['#ccc', false];
      return '<circle cx="' + (x[1] * Math.cos(x[0])).toFixed(1) + '" cy="' + (-x[1] * Math.sin(x[0])).toFixed(1) + '" r="' + dot + '" fill="' + (c[1] ? '#fff' : c[0]) + '"' + (c[1] ? ' stroke="' + c[0] + '" stroke-width="1.2"' : '') + '/>'; }).join('') +
      '<text x="0" y="-6" text-anchor="middle" font-size="22" font-weight="900" fill="#20242a">' + total + '</text></svg>';
    el.innerHTML = '<div class="cs-hemiw">' + svg + '<div style="display:grid;gap:.45rem"><div class="h"><b>' + total + ' Wahlkreise' + (lyr === 'all' ? '' : ' in ' + esc(D.landNames[lyr])) + ' · ' + (total - none) + ' directly elected members</b><span>' +
      'by the party that won the first vote on ' + esc(D.day) + (none ? '; the ' + none + ' open circles won it but took no seat (Zweitstimmendeckung)' : '') + '</span></div>' +
      '<div class="cs-chips">' + rows.map(function(r){ return '<span><i style="background:' + r[1] + '"></i>' + esc(r[0]) + ' <b>' + r[2] + '</b>' + (off[r[0]] ? ' <small class="cs-mu">(' + off[r[0]] + ' no seat)</small>' : '') + '</span>'; }).join('') + '</div></div></div>';
  }

  function who(m){ var face = '<span class="cs-av2" style="background:#8A9097">' + esc(ini(m[0])) + '</span>';
    return '<div class="cs-rp2">' + face + '<span>' + (m[2] ? '<a href="' + esc(m[2]) + '">' + esc(m[0]) + '</a>' : '<b>' + esc(m[0]) + '</b>') + ' <small class="cs-mu">' + esc(m[1]) + '</small></span></div>'; }
  function panelSeat(cd){
    var s = SEATS[cd]; if (!s) return;
    var h = '<div><h3>' + esc(s.n) + '</h3><span class="cs-mu">Wahlkreis ' + s.nr + ' · ' + esc(s.pv) + '</span></div>';
    if (s.cov === 1 && s.won) h += '<div class="cs-who"><span class="cs-av" style="background:' + s.c + '">' + esc(ini(s.won)) + '</span><span><b>' + esc(s.won) + '</b><br><small class="cs-mu">' + esc(s.wp) + ' · directly elected ' + esc(D.day) + '</small></span><span></span></div>';
    else if (s.cov === 0) h += '<span><span class="cs-badge">No directly elected member</span></span><span class="cs-mu">The ' + esc(s.wp) + ' candidate ' + esc(D.noSeat) + '.</span>';
    if (s.top.length) {
      h += '<div class="cs-lvl">First votes, ' + D.year + ' · change on 2021</div><div class="cs-bar2">' + s.top.map(function(t){ return '<i title="' + esc(t[1]) + ' ' + pct(t[2]) + '" style="width:' + t[2] + '%;background:' + t[0] + '"></i>'; }).join('') + '<i style="flex:1;background:#EEF1F6"></i></div>';
      h += s.top.slice(0, 4).map(function(t){ return '<div class="cs-rp"><i style="background:' + t[0] + '"></i><span style="display:flex;justify-content:space-between;gap:.4rem"><span>' + esc(t[1]) + '</span><span><b>' + pct(t[2]) + '</b> <small class="cs-mu">' + chg(t[3]) + '</small></span></span></div>'; }).join('');
    }
    if (s.mj != null) h += '<span class="cs-mu">Majority <b style="color:#20242a">' + s.mj.toLocaleString('en-GB') + '</b> first votes (' + pct(s.mjp) + ')' + (s.to ? ' · turnout ' + pct(s.to) : '') + '</span>';
    if (s.z) h += '<span class="cs-mu">Second vote: <b style="color:#20242a">' + esc(s.z) + '</b> first with ' + pct(s.zp) + '</span>';
    if (s.mem.length || s.lst.length) {
      h += '<div class="cs-lvl">Sitting members from here</div>' + s.mem.map(who).join('');
      if (s.lst.length) h += '<span class="cs-mu" style="font-size:.74rem">Elected on a Land list, stood here:</span>' + s.lst.map(who).join('');
    }
    if (s.strip.length > 1) h += '<div class="cs-lvl">First-vote winner, ' + s.strip.length + ' elections under this name</div><div class="cs-hist">' + s.strip.map(function(x){ return '<i title="' + esc(x[0] + ' · ' + x[2]) + '" style="background:' + x[1] + (x[3] === 0 ? ';opacity:.4' : '') + '"></i>'; }).join('') + '</div>' +
      '<span class="cs-mu" style="display:flex;justify-content:space-between;font-size:.7rem"><span>' + esc(s.strip[0][0]) + '</span><span>' + esc(s.strip[s.strip.length - 1][0]) + '</span></span>';
    else if (s.first) h += '<span class="cs-mu">A Wahlkreis of this name only since ' + esc(s.first) + '.</span>';
    h += '<div class="cs-btns"><a href="/de/constituencies/' + s.s + '.html">Wahlkreis page →</a></div>';
    panel(h);
  }

  function fill(s){ return mode === 'party' ? s.c : mode === 'zweit' ? s.zc : majCol(s.mjp); }
  function draw(){
    totals(); table();
    if (!map || !G) return;
    if (layer) map.removeLayer(layer);
    var seen = {}, leg = document.getElementById('cs-leg');
    layer = L.geoJSON(G, {style:function(f){ var s = SEATS[f.properties.cd] || {}, on = inRegion(f.properties.cd), open = mode === 'party' && s.cov === 0;
        return {color:open ? s.c : '#fff', weight:open ? 1.6 : .5, dashArray:open ? '3 2' : null, fillColor:!on ? '#E3E7EC' : (s.c ? fill(s) : '#ccc'), fillOpacity:!on ? .6 : open ? .3 : .88}; },
      onEachFeature:function(f, l){ var s = SEATS[f.properties.cd]; if (!s) return; l.bindTooltip(esc(s.n) + ' · ' + (s.won && s.cov === 1 ? esc(s.won) + ' (' + esc(s.wp) + ')' : esc(s.wp) + (s.cov === 0 ? ', no seat' : '')));
        l.on('click', function(){ panelSeat(f.properties.cd); }); }}).addTo(map);
    var shown = L.geoJSON({type:'FeatureCollection', features:G.features.filter(function(f){ return inRegion(f.properties.cd); })});
    if (shown.getLayers().length) map.fitBounds(shown.getBounds().pad(.03));
    if (mode === 'maj') { leg.innerHTML = '<span><i style="background:#B80000"></i>under 2%</span><span><i style="background:#F28B82"></i>2–5%</span><span><i style="background:#FAD2CF"></i>5–10%</span><span><i style="background:#E8F0FE;border:1px solid #ccd"></i>10%+</span><span class="cs-mu">the first-vote majority, as a share of the valid first votes</span>'; return; }
    codes().forEach(function(k){ var s = SEATS[k]; if (mode === 'party') seen[s.wp] = s.c; else if (s.z) seen[s.z] = s.zc; });
    leg.innerHTML = Object.keys(seen).sort().map(function(p){ return '<span><i style="background:' + seen[p] + '"></i>' + esc(p) + '</span>'; }).join('') +
      '<span class="cs-mu">' + (mode === 'party' ? 'the party that won the first vote in ' + D.year + '; faded with a dashed edge where it took no seat' : 'the party first on second votes in ' + D.year) + '</span>';
  }
  function goSeat(cd){
    if (!inRegion(cd)) { lyr = 'all'; [].forEach.call(document.querySelectorAll('#cs-tabs button'), function(x){ x.classList.toggle('on', x.dataset.l === 'all'); }); draw(); }
    if (map && G) { var fs = G.features.filter(function(x){ return x.properties.cd === cd; }); if (fs.length) map.fitBounds(L.geoJSON(fs).getBounds().pad(1.5)); }
    panelSeat(cd);
  }

  var q = document.getElementById('cs-q'), body = document.getElementById('cs-body'), cnt = document.getElementById('cs-n'), sort = 'nr', dir = 1;
  function table(){
    var qq = norm(q.value);
    var rows = codes().map(function(k){ var s = SEATS[k]; return {cd:k, nr:s.nr, seat:s.n, mp:s.cov === 1 ? (s.won || '') : '', party:s.wp, cov:s.cov, mjp:s.mjp, z:s.z || '', pv:s.pv, s:s}; })
      .filter(function(r){ return !qq || norm(r.nr + ' ' + r.seat + ' ' + r.mp + ' ' + r.party + ' ' + r.pv + ' ' + r.s.lst.map(function(m){ return m[0]; }).join(' ')).indexOf(qq) >= 0; });
    rows.sort(function(a, b){ var x = a[sort], y = b[sort]; return (x == null) - (y == null) || (x > y ? 1 : x < y ? -1 : 0) * dir; });
    body.innerHTML = '<table class="cs"><thead><tr><th data-s="nr" class="n">No.</th><th data-s="seat">Wahlkreis</th><th data-s="mp">Directly elected</th><th data-s="party">First vote won by</th><th data-s="mjp" class="n">Majority</th><th data-s="z">Second vote first</th><th data-s="pv">Land</th></tr></thead><tbody>' + rows.map(function(r){
        return '<tr><td class="n">' + r.nr + '</td><td><a href="/de/constituencies/' + r.s.s + '.html">' + esc(r.seat) + '</a></td><td>' + (r.cov === 0 ? '<span class="cs-mu">none (no Zweitstimmendeckung)</span>' : esc(r.mp)) + '</td><td><i class="cs-sw" style="background:' + r.s.c + '"></i>' + esc(r.party) +
          '</td><td class="n' + (r.mjp != null && r.mjp < 2 ? ' mg' : '') + '">' + pct(r.mjp) + '</td><td><i class="cs-sw" style="background:' + r.s.zc + '"></i>' + esc(r.z) + '</td><td>' + esc(r.pv) + '</td></tr>'; }).join('') + '</tbody></table>';
    cnt.textContent = rows.length + ' Wahlkreise';
    [].forEach.call(body.querySelectorAll('th[data-s]'), function(th){ th.onclick = function(){ dir = sort === th.dataset.s ? -dir : 1; sort = th.dataset.s; table(); }; });
  }
  document.getElementById('cs-tabs').addEventListener('click', function(ev){ var b = ev.target.closest('button'); if (!b) return;
    [].forEach.call(this.querySelectorAll('button'), function(x){ x.classList.toggle('on', x === b); }); lyr = b.dataset.l; draw(); });
  document.getElementById('cs-mode').addEventListener('click', function(ev){ var b = ev.target.closest('button'); if (!b) return;
    [].forEach.call(this.querySelectorAll('button'), function(x){ x.classList.toggle('on', x === b); }); mode = b.dataset.c; draw(); });
  var sug = document.getElementById('cs-sug'), picks = [];
  function suggest(){
    var qq = norm(q.value.trim()); picks = [];
    if (qq.length < 2) { sug.hidden = true; return; }
    Object.keys(SEATS).forEach(function(k){ var s = SEATS[k];
      if (norm(s.n).indexOf(qq) >= 0 || String(s.nr) === qq) picks.push({cd:k, t:s.n, sub:'Wahlkreis ' + s.nr + ' · ' + (s.cov === 1 && s.won ? s.won + ' · ' : 'no directly elected member · ') + s.wp, rank:norm(s.n).indexOf(qq) === 0 ? 0 : 1});
      else if (s.won && norm(s.won).indexOf(qq) >= 0) picks.push({cd:k, t:s.won, sub:'Elected for ' + s.n, rank:2});
      else s.lst.forEach(function(m){ if (norm(m[0]).indexOf(qq) >= 0) picks.push({cd:k, t:m[0], sub:'List member, stood in ' + s.n, rank:3}); }); });
    picks.sort(function(a, b){ return a.rank - b.rank || (a.t > b.t ? 1 : -1); }); picks = picks.slice(0, 8);
    sug.innerHTML = picks.map(function(p, i){ return '<button type="button" data-i="' + i + '"><b>' + esc(p.t) + '</b><small>' + esc(p.sub) + '</small></button>'; }).join('') ||
      '<div class="cs-mu" style="padding:.5rem .7rem">No Wahlkreis or member matches</div>';
    sug.hidden = false;
  }
  function choose(p){ if (!p) return; sug.hidden = true; goSeat(p.cd); document.querySelector('.cs-mapwrap').scrollIntoView({behavior:'smooth', block:'start'}); }
  sug.addEventListener('mousedown', function(ev){ var b = ev.target.closest('button'); if (b) { ev.preventDefault(); choose(picks[+b.dataset.i]); } });
  q.addEventListener('keydown', function(ev){ if (ev.key === 'Enter') { ev.preventDefault(); choose(picks[0]); } if (ev.key === 'Escape') sug.hidden = true; });
  q.addEventListener('blur', function(){ setTimeout(function(){ sug.hidden = true; }, 150); });
  q.addEventListener('input', function(){ suggest(); table(); });

  draw();
  if (!window.L) { document.getElementById('cs-map').innerHTML = '<p class="cs-note" style="padding:1rem">The map could not load.</p>'; return; }
  map = L.map('cs-map', {zoomSnap:.25}).setView([51.2, 10.4], 5.75);
  map.attributionControl.setPrefix('').addAttribution('Boundaries: © Die Bundeswahlleiterin, Statistisches Bundesamt; © Geobasis-DE / BKG 2024 (dl-de/by-2-0)');
  getJSON('/geo/de-wk.geojson').then(function(j){ G = j; draw();
    var first = Object.keys(SEATS).sort(function(a, b){ return (SEATS[a].mjp == null) - (SEATS[b].mjp == null) || SEATS[a].mjp - SEATS[b].mjp; })[0];
    if (first) panelSeat(first); });
})();
"""

MINI_JS = r"""
  if (!window.L || !document.getElementById('sp-mini')) return;
  var mini = L.map('sp-mini', {zoomControl:false, attributionControl:false, dragging:false, scrollWheelZoom:false, doubleClickZoom:false, boxZoom:false, keyboard:false});
  getJSON('/geo/de-wk.geojson').then(function(g){
    L.geoJSON(g, {filter:function(f){ return f.properties.cd !== CD; }, style:{color:'#fff', weight:.6, fillColor:'#C9CED6', fillOpacity:1}}).addTo(mini);
    var me = L.geoJSON(g.features.filter(function(f){ return f.properties.cd === CD; }), {style:{color:'#20242a', weight:2, fillColor:'#2F6FE0', fillOpacity:.55}}).addTo(mini);
    if (me.getLayers().length) { mini.invalidateSize(); mini.fitBounds(me.getBounds().pad(1.5)); }
  });
})();
"""


def seat_js():
    """The UK seat page's chart (src/constituencies.SEAT_JS) with Germany's own small map."""
    return uk.SEAT_JS.split("\n  // where it is", 1)[0] + "\n" + MINI_JS


def _head(title):
    return uk._head(title)


def index_page(seats, built):
    from src import brand
    data = {"seats": seats, "landNames": LAND_NAMES, "day": ELECTION_DAY, "year": LATEST, "noSeat": NO_SEAT}
    present = {s["ld"] for s in seats.values()}
    tabs = "".join('<button data-l="{0}"{1}>{2}</button>'.format(k, ' class="on"' if k == "all" else "", e(k if k != "all" else n))
                   for k, n in LANDS if k == "all" or k in present)
    return (_head("Constituencies · Germany · CitizenGO staff") +
            brand.header("Germany · Bundestag", "Constituencies") +
            '<p class="cs-note" style="margin:0 0 .75rem">' + e(TWO_VOTES) + '</p>'
            '<div class="cs-bar"><div class="cs-seg" id="cs-tabs">' + tabs + '</div>'
            '<div class="cs-seg" id="cs-mode"><button data-c="party" class="on">First vote</button><button data-c="zweit">Second vote</button><button data-c="maj">Majority</button></div>'
            '<span class="cs-qw"><input id="cs-q" type="search" placeholder="Wahlkreis, number or member" aria-label="Wahlkreis, number or member" autocomplete="off"><span class="cs-sug" id="cs-sug" hidden></span></span>'
            '<span class="cs-note" id="cs-n"></span></div>'
            '<div class="cs-tot" id="cs-tot"></div>'
            '<div class="cs-mapwrap"><div><div id="cs-map"></div><div class="cs-leg" id="cs-leg"></div></div><div class="cs-panel" id="cs-panel"><h3>Click a Wahlkreis</h3><span class="cs-mu">Who won it and who sits for it.</span></div></div>'
            '<div class="cs-wrap" id="cs-body"></div>'
            '<p class="cs-foot">The 299 Wahlkreise of the Bundestag election of ' + ELECTION_DAY + ', on the boundaries of that election. '
            'Colours: the party whose candidate won the first vote; where the seat was not taken (no Zweitstimmendeckung, the 2023 reform) '
            'the Wahlkreis is drawn faded. Majorities: the first-vote lead over the runner-up, as a share of the valid first votes. '
            'Changes: on the 2021 result as the Bundeswahlleiterin recalculated it onto the 2025 Wahlkreise. Sitting members: the members '
            'we keep (abgeordnetenwatch), by the Wahlkreis each won or stood in; a member elected on a Land list who also stood in a '
            'Wahlkreis is shown under it. A Wahlkreis\'s history is every election under the same name, whatever its number then (as the Canada '
            'pages link theirs), on the boundaries '
            'of its day: the Wahlkreise are redrawn before most elections, so an older result is not a result on today\'s lines. '
            'Results since 1949 (the 1949 election had one vote). ' + e(LICENCE) + ' Built ' + e(built) + '.</p>'
            "<script>" + uk.COMMON_JS + "window.CS = " + uk._data(data) + ";" + INDEX_JS + "</script></body></html>")


def _n(x):
    return "{0:,}".format(x) if x is not None else ""


def _p(x):
    return "{0:.1f}".format(x) if x is not None else ""


def _results_table(year, a, rows):
    latest = year == LATEST
    t = ('<table class="cs"><tr><th></th><th>Party</th><th class="n">First votes</th><th class="n">%</th>' +
         ('<th class="n">±</th>' if latest else '') + ('<th class="n">Second votes</th><th class="n">%</th>' if year != 1949 else '') +
         ('<th class="n">±</th>' if latest else '') + '</tr>')
    for r in rows:
        if not (r["erst"] or r["zweit"]):
            continue
        t += '<tr{0}><td><i class="cs-sw" style="background:{1}"></i></td><td>{2}</td><td class="n">{3}</td><td class="n">{4}</td>'.format(
            ' class="won"' if r["party"] == a["winner_party"] else "", colour(r["party"]), e(r["party"]), _n(r["erst"]), _p(r["erst_pct"]))
        if latest:
            t += '<td class="n">{0}</td>'.format("{0:+.1f}".format(r["erst_pct"] - r["erst_prev_pct"])
                                                 if r["erst_pct"] is not None and r["erst_prev_pct"] is not None else "")
        if year != 1949:
            t += '<td class="n">{0}</td><td class="n">{1}</td>'.format(_n(r["zweit"]), _p(r["zweit_pct"]))
        if latest:
            t += '<td class="n">{0}</td>'.format("{0:+.1f}".format(r["zweit_pct"] - r["zweit_prev_pct"])
                                                 if r["zweit_pct"] is not None and r["zweit_prev_pct"] is not None else "")
        t += "</tr>"
    shown1 = sum(r["erst"] or 0 for r in rows)
    shown2 = sum(r["zweit"] or 0 for r in rows)
    if a["valid_erst"] and a["valid_erst"] - shown1 > 0 or (a["valid_zweit"] and a["valid_zweit"] - shown2 > 0):
        o1 = (a["valid_erst"] or 0) - shown1
        o2 = (a["valid_zweit"] or 0) - shown2
        t += '<tr class="sum"><td></td><td>Others (under 0.5% each)</td><td class="n">{0}</td><td class="n">{1}</td>{2}{3}{4}</tr>'.format(
            _n(o1) if o1 > 0 else "", _p(100.0 * o1 / a["valid_erst"]) if o1 > 0 and a["valid_erst"] else "", "<td></td>" if latest else "",
            '<td class="n">{0}</td><td class="n">{1}</td>'.format(_n(o2) if o2 > 0 else "", _p(100.0 * o2 / a["valid_zweit"]) if o2 > 0 and a["valid_zweit"] else "") if year != 1949 else "",
            "<td></td>" if latest else "")
    t += '<tr class="sum"><td></td><td>Valid votes</td><td class="n">{0}</td><td></td>{1}{2}{3}</tr>'.format(
        _n(a["valid_erst"]), "<td></td>" if latest else "",
        '<td class="n">{0}</td><td></td>'.format(_n(a["valid_zweit"])) if year != 1949 else "", "<td></td>" if latest else "")
    if a["margin"] is not None:
        t += '<tr class="sum"><td></td><td>First-vote majority</td><td class="n">{0}</td><td class="n">{1}</td><td colspan="4"></td></tr>'.format(
            _n(a["margin"]), _p(a["margin_pct"]))
    if a["turnout"]:
        t += '<tr class="sum"><td></td><td>Turnout</td><td class="n"></td><td class="n">{0}</td><td colspan="4"></td></tr>'.format(_p(a["turnout"]))
    return t + "</table>"


def story(ar, res, num, held, held_as):
    """The chart's series and the winners, for one Wahlkreis's linked elections
    ({year: number}, linked()), oldest first."""
    order = sorted(num)
    fams = []
    for y in order:
        for r in res.get((y, num[y]), []):
            k = key(r["party"])
            if (r["erst_pct"] or 0) >= 5 and k not in fams:
                fams.append(k)
    series, win, wname, maj = {}, {}, {}, {}
    for y in order:
        a = ar[y][num[y]]
        sh = {}
        for r in res.get((y, num[y]), []):
            k = key(r["party"])
            if k in fams and r["erst_pct"] is not None:
                sh[k] = round(sh.get(k, 0) + r["erst_pct"], 1)
        series[str(y)] = sh
        win[str(y)] = key(a["winner_party"])
        nm = winner_name(y, a, held, held_as)
        wname[str(y)] = "{0}{1}{2}".format(a["winner_party"] or "", " · " + nm if nm else "", " · no seat" if a["covered"] == 0 else "")
        maj[str(y)] = [a["margin"], a["margin_pct"]]
    return {"el": [str(y) for y in order], "fam": fams, "col": {f: colour(f) for f in fams}, "sh": series,
            "win": win, "wname": wname, "maj": maj}


def seat_page(cd, s, ar, res, built, held=None, held_as=None):
    from src import brand
    held, held_as = held or {}, held_as or {}
    wkr = s["nr"]
    link = linked(ar, wkr, s["n"]) if ar.get(LATEST, {}).get(wkr) else []
    years, num = [y for y, _n in link], dict(link)
    now = ar.get(LATEST, {}).get(wkr)
    glance = [("Land", s["pv"]), ("Number", "Wahlkreis {0}".format(wkr))]
    if now:
        glance.append(("Electorate", "{0:,} ({1})".format(now["eligible"], LATEST) if now["eligible"] else "–"))
        glance.append(("First vote", "{0}{1}, majority {2:,} ({3:.1f}%)".format(
            now["winner_party"], " (" + now["elected"] + ")" if now["elected"] else "", now["margin"] or 0, now["margin_pct"] or 0)))
        glance.append(("Seat", "taken: directly elected" if now["covered"] == 1 else "not taken: the " + (now["winner_party"] or "") +
                       " candidate " + NO_SEAT))
        if s.get("z"):
            glance.append(("Second vote", "{0} first, {1:.1f}%".format(s["z"], s["zp"] or 0)))
    if years:
        glance.append(("On record", "{0} election{1} since {2} under this name".format(
            len(years), "" if len(years) == 1 else "s", years[-1])))
        moved = renumbered(ar, wkr, s["n"])
        if moved:
            by = {}
            for y, n in moved:
                by.setdefault(n, []).append(str(y))
            glance.append(("Earlier numbers", "; ".join("{0} in {1}".format(n, ", ".join(sorted(ys))) for n, ys in by.items()) +
                           ": linked by name, on the boundaries of each election"))
    glance_html = '<table class="sp-kv">' + "".join("<tr><td>{0}</td><td>{1}</td></tr>".format(e(k), e(v)) for k, v in glance) + "</table>"
    def person(m):
        name = '<a href="{0}">{1}</a>'.format(e(m[2]), e(m[0])) if m[2] else "<b>{0}</b>".format(e(m[0]))
        return '<div class="cs-rp2"><span class="cs-av2" style="background:#8A9097">{0}</span><span>{1} <small class="cs-mu">{2}</small></span></div>'.format(
            e(uk._ini(m[0])), name, e(m[1]))
    who = ""
    if s["mem"]:
        who += '<div class="cs-lvl">Directly elected</div>' + "".join(person(m) for m in s["mem"])
    elif s.get("cov") == 0:
        who += '<p class="cs-note">No directly elected member: the {0} candidate {1}.</p>'.format(e(s["wp"]), e(NO_SEAT))
    if s["lst"]:
        who += '<div class="cs-lvl">Elected on a Land list, stood here</div>' + "".join(person(m) for m in s["lst"])
    if not who:
        who = '<p class="cs-note">No sitting member linked to this Wahlkreis in the members we keep.</p>'
    parts, decade, winners = [], None, []
    for y in years:
        a = ar[y][num[y]]
        nm = winner_name(y, a, held, held_as)
        prev = next((x for x in years if x < y), None)
        gain = prev and key(ar[prev][num[prev]]["winner_party"]) != key(a["winner_party"])
        summary = "<b>{0}</b>{5} · {1}{2}{3}{4}".format(
            y, e(a["winner_party"] or ""), " · " + e(nm) if nm else "",
            ' <span class="cs-badge">no seat</span>' if a["covered"] == 0 else "", ' <span class="sp-gain">gain</span>' if gain else "",
            ' <span class="cs-mu">(then Wahlkreis {0})</span>'.format(num[y]) if num[y] != wkr else "")
        dec = "{0}0s".format(str(y)[:3])
        if dec != decade:
            parts.append('<div class="cs-lvl" style="margin-top:.6rem">Elections in the {0}</div>'.format(dec))
            decade = dec
        parts.append('<details class="sp-el"{0}><summary>{1}</summary><div class="sp-tw">{2}</div></details>'.format(
            " open" if y == years[0] else "", summary, _results_table(y, a, res.get((y, num[y]), []))))
        winners.append((y, nm, a["winner_party"], a["covered"]))
    results_html = "<h3>Election results</h3>" + ("".join(parts) or '<p class="cs-note">No results stored for this Wahlkreis yet.</p>')
    if years and years[0] == LATEST:
        results_html += ('<span class="cs-note">2025\'s "±" is the change on the 2021 result as the Bundeswahlleiterin recalculated '
                         'it onto the 2025 Wahlkreise; the rows below are the Wahlkreis of this name as it was at each election, on that '
                         'election\'s boundaries and under the number it had then.</span>')
    mps = ('<div class="sp-tw"><table class="cs"><tr><th>Elected</th><th>First-vote winner</th><th>Party</th></tr>' + "".join(
        '<tr><td>{0}</td><td>{1}</td><td><i class="cs-sw" style="background:{2}"></i>{3}</td></tr>'.format(
            y, ("<b>" + e(nm) + "</b>" if nm else '<span class="cs-mu">not named in our sources</span>') +
            (' <span class="cs-badge">no seat</span>' if cov == 0 else ""), colour(p), e(p or "")) for y, nm, p, cov in winners) +
        '</table></div><span class="cs-note">Names: the Bundeswahlleiterin\'s 2025 members file; before 2025 the Bundestag\'s register of '
        'members (the direct mandate of each Wahlperiode under the number the Wahlkreis had then), from 1953. A Wahlkreis won at a by-election shows both '
        'members ("then").</span>') if winners else '<p class="cs-note">No results stored yet.</p>'
    chart = story(ar, res, num, held, held_as) if years else {"el": []}
    chart_card = ""
    if len(chart["el"]) > 1:
        chart_card = ('<div class="sp-card"><h3>First-vote share since {0} <span class="cs-seg" id="sp-pick"><button data-k="A" class="on">Lines</button>'
                      '<button data-k="C">Majority</button><button data-k="T">Table</button></span></h3><div class="sp-chart" id="sp-chart"></div>'
                      '<div class="cs-leg" id="sp-leg"></div><span class="cs-note">Each party\'s share of the first votes, parties with 5% or more '
                      'at one election at least, for the Wahlkreis of this name on the boundaries of each election, whatever its number then '
                      '(no result here is notional; a redraw that kept the name may have moved the area). PDS, Die Linke. and Die Linke are one line, as are the Greens\' labels. The larger point is the winner.</span></div>').format(
            e(chart["el"][0]))
    body = (brand.header("Wahlkreis {0} · {1}".format(wkr, e(s["pv"])), e(s["n"])) +
            '<p class="cs-note" style="margin:0 0 .75rem">' + e(TWO_VOTES) + '</p>' + chart_card +
            '<div class="sp-row3"><div class="sp-card"><h3>At a glance</h3>{0}</div><div class="sp-card"><h3>Where it is</h3><div id="sp-mini"></div></div>'
            '<div class="sp-card"><h3>Who sits for it</h3>{1}</div></div>'
            '<div class="sp-two"><div class="sp-card">{2}</div><div class="sp-card"><h3>First-vote winners</h3>{3}</div></div>'
            '<p class="cs-foot"><a href="/de/constituencies.html">← All Wahlkreise</a> · Results: the Bundeswahlleiterin\'s results by Wahlkreis, '
            'linked to this Wahlkreis by its name, as the Canada pages are: a redraw that kept the name may have moved the area. Parties under 0.5% of both votes are summed as others. Boundaries: the 2025 '
            'election\'s. {4} Built {5}.</p>').format(glance_html, who, results_html, mps, e(LICENCE), e(built))
    sp = {"chart": chart if len(chart["el"]) > 1 else {"el": []}, "cd": cd, "la": None}
    return (_head(e(s["n"]) + " · Germany · Constituencies") + body + "<script>" + uk.COMMON_JS + "window.SP = " + uk._data(sp) + ";" +
            seat_js() + "</script></body></html>")


def write(site_dir, code, conn, today=None):
    """The index, a page per Wahlkreis and the served boundary file; [] for any edition but Germany's."""
    if code != "de" or conn is None:
        return []
    from src import brand, home_page
    ar = areas(conn)
    if not ar.get(LATEST):
        return []
    res = results(conn)
    feats = features()
    held, held_as = holders(conn)
    today = today or datetime.date.today()
    built = today.strftime("%-d %B %Y") if hasattr(today, "strftime") else str(today)
    seats = seats_data(conn, feats, ar, res, (held, held_as))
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
        handle.write(home_page.wrap(brand.inject(index_page(seats, built)), "de/constituencies.html"))
    written.append(path)
    for cd, s in seats.items():
        rel = "de/constituencies/{0}.html".format(s["s"])
        with open(os.path.join(site_dir, rel), "w", encoding="utf-8") as handle:
            handle.write(home_page.wrap(brand.inject(seat_page(cd, s, ar, res, built, held, held_as)), rel))
        written.append(os.path.join(site_dir, rel))
    return written
