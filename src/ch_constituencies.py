"""Constituencies for the Switzerland federal edition (29 October 2026): a
map of the 26 cantons with the Nationalrat members each elected, and a page
per canton with its results since 1991, built like Brazil's
(src/br_constituencies.py, #536), whose states are list-PR constituencies
too, from the UK's parts (src/constituencies.py): the same styles, the
hemicycle of seats, the side panel, the sortable table, the seat page's
vote-share chart.

    write(site_dir, code, conn, today=None) -> [paths]     (Switzerland only; [] for any other edition)

  /ch/constituencies.html          the index: language-region tabs (Switzerland,
                                   German-speaking, French-speaking, Italian-speaking,
                                   bilingual), Most seats or Strongest party
                                   colouring, the 200 seats by party, the map and
                                   its panel, the table
  /ch/constituencies/<cd>.html     a page per canton ('zh', 'ge' ...)
  /geo/ch-cantons.geojson          the 26 cantons (tools/fetch_boundaries.py --ch)

THE CANTON IS THE CONSTITUENCY. The Nationalrat's 200 seats are shared out
among the cantons by population, and each canton elects its members by list
proportional representation (the six one-seat cantons by plurality): a
party's seats come from its lists' votes across the canton. So a canton's
history is seats and vote share per party at each election, never a single
member's seat, and the pages say so. The Ständerat (two members a canton,
one for each former half-canton) is elected under cantonal law, mostly by
majority over up to two rounds: shown with every candidate.

Sources, all read from the store and data/geo, nothing fetched here:
ch_seat_parties and ch_seat_results (tools/pull_ch_seat_results.py: the
BFS's time series by canton and party, 1991-2023, the 2023 Nationalrat
members elected and both Ständerat rounds of 2023), ch_members (the sitting
Federal Assembly, to link a member elected in 2023 to their profile: same
surname, first name and canton, one match only, never guessed). Members who
have left since 2023 are shown as elected, without a link.

BFS open data, credited on every page (src/ch_seat_results.CREDIT).
Boundaries: swisstopo, swissBOUNDARIES3D 2026 (Moutier is in Jura from 1
January 2026; it voted in Bern in 2023: the pages say so).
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
GEO_NAME = "ch-cantons"
LATEST = 2023
NEXT = "24 October 2027"
LICENCE = ("The BFS's files are under opendata.swiss's \"open use, the source must be provided\" terms. "
           "Boundaries: © swisstopo, swissBOUNDARIES3D 2026, free geodata (open use, the source named).")
LIST_PR = ("The canton is the constituency. The Nationalrat's 200 seats are shared out among the 26 cantons by population "
           "(at least one each); each canton elects its members by list proportional representation, a party's seats coming "
           "from its lists' votes across the canton, and the six cantons with one seat (UR, OW, NW, GL, AR, AI) elect by "
           "plurality. So a canton's record is seats and vote share per party at each election, not a single member's seat. "
           "The Ständerat has two members a canton (one for OW, NW, BS, BL, AR and AI), elected under cantonal law: by "
           "majority in most cantons, often over two rounds, by proportional representation in Jura and Neuchâtel, and at "
           "the Landsgemeinde in Appenzell Innerrhoden.")
MOUTIER = ("Moutier moved from Bern to Jura on 1 January 2026; the map is the 2026 boundaries, the 2023 results are "
           "Bern's and Jura's of their day.")
NAMES = {"ZH": "Zürich", "BE": "Bern", "LU": "Luzern", "UR": "Uri", "SZ": "Schwyz", "OW": "Obwalden", "NW": "Nidwalden",
         "GL": "Glarus", "ZG": "Zug", "FR": "Fribourg", "SO": "Solothurn", "BS": "Basel-Stadt", "BL": "Basel-Landschaft",
         "SH": "Schaffhausen", "AR": "Appenzell Ausserrhoden", "AI": "Appenzell Innerrhoden", "SG": "St. Gallen",
         "GR": "Graubünden", "AG": "Aargau", "TG": "Thurgau", "TI": "Ticino", "VD": "Vaud", "VS": "Valais",
         "NE": "Neuchâtel", "GE": "Genève", "JU": "Jura"}
# The tabs: the cantons by official language (bilingual: FR, VS and BE German and French; GR three).
REGIONS = (("German-speaking", ("ZH", "LU", "UR", "SZ", "OW", "NW", "GL", "ZG", "SO", "BS", "BL", "SH", "AR", "AI",
                                "SG", "AG", "TG")),
           ("French-speaking", ("VD", "NE", "GE", "JU")),
           ("Italian-speaking", ("TI",)),
           ("Multilingual", ("BE", "FR", "VS", "GR")))
REGION_OF = {cd: r for r, cds in REGIONS for cd in cds}


def _parties():
    from src import ch_parties
    return ch_parties


def colour(pid):
    return _parties().colour(pid)


def label(pid, party=""):
    return _parties().short(pid, party)


def fold(name):
    name = unicodedata.normalize("NFD", (name or "").lower())
    name = "".join(c for c in name if unicodedata.category(c) != "Mn")
    return " ".join(re.sub(r"[^a-z0-9]+", " ", name).split())


def _num(n):
    return "{0:,}".format(n).replace(",", "’") if n is not None else ""     # 12’345, the Swiss way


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


def parties_by_canton(conn):
    """{canton: {year: [party row, ...] by seats then share]}} ('CH' the country)."""
    out = {}
    for r in _rows(conn, "SELECT * FROM ch_seat_parties ORDER BY year, canton, seats DESC, share DESC"):
        r["label"] = label(r["party_id"], r["party"])
        out.setdefault(r["canton"], {}).setdefault(r["year"], []).append(r)
    return out


def results_by_canton(conn):
    """{canton: {council: {year: {round: [row, ...] by position]}}}."""
    out = {}
    for r in _rows(conn, "SELECT * FROM ch_seat_results ORDER BY year, canton, council, round, position"):
        r["label"] = label(r["party_id"], r["party"])
        out.setdefault(r["canton"], {}).setdefault(r["council"], {}).setdefault(r["year"], {}).setdefault(r["round"], []).append(r)
    return out


def elected_sr(by_year):
    """The Ständerat members elected at the latest election, from whichever round elected them."""
    if not by_year:
        return []
    rounds = by_year[max(by_year)]
    return [r for rnd in sorted(rounds) for r in rounds[rnd] if r["elected"] == 1]


def _first(name):
    return (fold(name).split() or [""])[0]


def profile_links(conn, profiles_dir=None):
    """{(folded surname, canton, folded first name): '/ch/members/<stem>.html'}
    for the sitting members whose profile the edition draws; a key two
    sitting members share is left out (two Hesses sit for Bern: Erich and
    Lorenz, told apart by the first name)."""
    from src import country_pages
    if not country_pages.profiles_on("ch"):
        return {}
    stems = {}
    for path in glob.glob(os.path.join(profiles_dir or country_pages.PROFILES_DIR, "ch", "*.md")):
        stem = os.path.basename(path)[:-3]
        hit = re.search(r"-(\d+)$", stem)
        if hit:
            stems[int(hit.group(1))] = "/ch/members/{0}.html".format(stem)
    seen = {}
    for r in _rows(conn, "SELECT person_number, first_name, last_name, canton FROM ch_members "
                         "WHERE active = 1 AND council IN ('NR', 'SR')"):
        seen.setdefault((fold(r["last_name"]), r["canton"], _first(r["first_name"])), []).append(r["person_number"])
    return {k: stems[v[0]] for k, v in seen.items() if len(v) == 1 and v[0] in stems}


def link_of(links, r):
    """The profile of a candidate row: surname, canton and first name one sitting member's."""
    first = _first(r.get("name"))
    return (links or {}).get((fold(r.get("last_name")), r.get("canton"), first)) if first else None


def canton_data(conn, feats=None, pbc=None, rbc=None):
    """{canton: the map's and panel's facts} for every canton in the boundary file (or with results)."""
    feats = features() if feats is None else feats
    pbc = parties_by_canton(conn) if pbc is None else pbc
    rbc = results_by_canton(conn) if rbc is None else rbc
    names = {f["properties"]["cd"]: f["properties"]["n"] for f in feats}
    for cd in pbc:
        if cd in NAMES and cd not in names:
            names[cd] = NAMES[cd]
    out = {}
    for cd in sorted(names, key=lambda c: list(NAMES).index(c) if c in NAMES else 99):
        years = pbc.get(cd, {})
        latest = max(years) if years else None
        rows = years.get(latest, [])
        chips = [[p["label"], p["seats"], colour(p["party_id"])] for p in rows if p["seats"]]
        top = chips[0] if chips else None
        strong = max(rows, key=lambda p: p["share"] or 0) if rows else None
        nr = sorted(rbc.get(cd, {}).get("NR", {}).get(latest, {}).get(1, []), key=lambda r: -(r["votes"] or 0)) if latest else []
        sr = elected_sr(rbc.get(cd, {}).get("SR", {}))
        strip = []
        for y in sorted(years):
            lead = max(years[y], key=lambda p: p["share"] or 0)
            strip.append([str(y), colour(lead["party_id"]), lead["label"], lead["share"]])
        out[cd] = {"n": names[cd], "s": cd.lower(), "rg": REGION_OF.get(cd, ""), "yr": latest,
                   "seats": sum(c[1] for c in chips), "chips": chips,
                   "pt": top[0] if top else "No results", "c": top[2] if top else "#C9CED6",
                   "tie": bool(top and len(chips) > 1 and chips[1][1] == top[1]),
                   "st": [strong["label"], strong["share"], colour(strong["party_id"])] if strong else None,
                   "shares": [[p["label"], p["share"], colour(p["party_id"])] for p in sorted(rows, key=lambda p: -(p["share"] or 0))[:5]],
                   "sr": [[r["name"], r["label"], colour(r["party_id"])] for r in sr],
                   "top": [[r["name"], r["label"], r["votes"], colour(r["party_id"])] for r in nr[:3]],
                   "strip": strip}
    return out


# -- pages -------------------------------------------------------------------------

INDEX_JS = r"""
(function(){
  var D = window.CS, SEATS = D.seats, map, layer, lyr = 'all', mode = 'party', G = null;
  function norm(s){ return String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, ''); }
  function inRegion(cd){ return lyr === 'all' || (SEATS[cd] && SEATS[cd].rg === lyr); }
  function codes(){ return Object.keys(SEATS).filter(inRegion); }
  function panel(h){ document.getElementById('cs-panel').innerHTML = h; }
  function n(x){ return x == null ? '' : x.toLocaleString('de-CH'); }
  function fill(s){ return mode === 'party' ? s.c : (s.st ? s.st[2] : '#C9CED6'); }

  function totals(){
    var el = document.getElementById('cs-tot'), t = {}, pc = {};
    codes().forEach(function(k){ SEATS[k].chips.forEach(function(c){ t[c[0]] = (t[c[0]] || 0) + c[1]; pc[c[0]] = c[2]; }); });
    var rows = Object.keys(t).map(function(p){ return [p, pc[p], t[p]]; }).sort(function(a, b){ return b[2] - a[2] || (a[0] > b[0] ? 1 : -1); });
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
    var svg = '<svg viewBox="-125 -125 250 130" class="cs-hemi" role="img" aria-label="' + total + ' Nationalrat members by party">' + seats.map(function(x, i){
      return '<circle cx="' + (x[1] * Math.cos(x[0])).toFixed(1) + '" cy="' + (-x[1] * Math.sin(x[0])).toFixed(1) + '" r="' + dot + '" fill="' + cols[i] + '"/>'; }).join('') +
      '<text x="0" y="-6" text-anchor="middle" font-size="22" font-weight="900" fill="#20242a">' + total + '</text></svg>';
    el.innerHTML = '<div class="cs-hemiw">' + svg + '<div style="display:grid;gap:.45rem"><div class="h"><b>' + total + ' Nationalrat members elected ' + D.year + (lyr === 'all' ? '' : ' in the ' + esc(lyr) + ' cantons') + '</b><span>' +
      (lyr === 'all' ? (Math.floor(total / 2) + 1) + ' for a majority · ' : '') + 'the next election is on ' + esc(D.next) + '</span></div>' +
      '<div class="cs-chips">' + rows.map(function(r){ return '<span><i style="background:' + r[1] + '"></i>' + esc(r[0]) + ' <b>' + r[2] + '</b></span>'; }).join('') + '</div></div></div>';
  }

  function who(x){ return '<div class="cs-rp"><i style="background:' + x[2] + '"></i><span><b>' + esc(x[0]) + '</b> <small class="cs-mu">' + esc(x[1]) + '</small></span></div>'; }
  function panelSeat(cd){
    var s = SEATS[cd]; if (!s) return;
    var h = '<div><h3>' + esc(s.n) + '</h3><span class="cs-mu">' + esc(cd) + ' · ' + esc(s.rg) + (s.seats ? ' · ' + s.seats + ' Nationalrat seat' + (s.seats > 1 ? 's' : '') : '') + '</span></div>';
    if (s.chips.length) {
      h += '<div class="cs-lvl">Nationalrat members elected ' + s.yr + ', by party</div><div class="cs-bar2">' + s.chips.map(function(c){ return '<i title="' + esc(c[0]) + ' ' + c[1] + '" style="width:' + (100 * c[1] / s.seats) + '%;background:' + c[2] + '"></i>'; }).join('') + '</div>';
      h += '<div class="cs-chips">' + s.chips.map(function(c){ return '<span><i style="background:' + c[2] + '"></i>' + esc(c[0]) + ' <b>' + c[1] + '</b></span>'; }).join('') + '</div>';
    }
    if (s.shares.length) h += '<div class="cs-lvl">Party strength ' + s.yr + '</div>' + s.shares.slice(0, 4).map(function(p){ return '<div class="cs-rp"><i style="background:' + p[2] + '"></i><span style="display:flex;justify-content:space-between;gap:.4rem"><span>' + esc(p[0]) + '</span><b>' + (p[1] != null ? p[1].toFixed(1) + '%' : '') + '</b></span></div>'; }).join('');
    if (s.top.length) h += '<div class="cs-lvl">Most-voted members elected</div>' + s.top.map(function(t){ return '<div class="cs-rp"><i style="background:' + t[3] + '"></i><span style="display:flex;justify-content:space-between;gap:.4rem"><span>' + esc(t[0]) + ' <small class="cs-mu">' + esc(t[1]) + '</small></span><b>' + n(t[2]) + '</b></span></div>'; }).join('');
    if (s.sr.length) h += '<div class="cs-lvl">Ständerat elected ' + s.yr + '</div>' + s.sr.map(who).join('');
    if (s.strip.length > 1) h += '<div class="cs-lvl">Strongest party, last ' + s.strip.length + ' elections</div><div class="cs-hist">' + s.strip.map(function(x){ return '<i title="' + esc(x[0] + ' · ' + x[2] + ' ' + (x[3] != null ? x[3].toFixed(1) + '%' : '')) + '" style="background:' + x[1] + '"></i>'; }).join('') + '</div>' +
      '<span class="cs-mu" style="display:flex;justify-content:space-between;font-size:.7rem"><span>' + esc(s.strip[0][0]) + '</span><span>' + esc(s.strip[s.strip.length - 1][0]) + '</span></span>';
    h += '<div class="cs-btns"><a href="/ch/constituencies/' + s.s + '.html">Canton page →</a></div>';
    panel(h);
  }

  function draw(){
    totals(); table();
    if (!map || !G) return;
    if (layer) map.removeLayer(layer);
    var seen = {}, leg = document.getElementById('cs-leg');
    layer = L.geoJSON(G, {style:function(f){ var s = SEATS[f.properties.cd] || {}, on = inRegion(f.properties.cd);
        return {color:'#fff', weight:.8, fillColor:!on ? '#E3E7EC' : (s.c ? fill(s) : '#ccc'), fillOpacity:on ? .88 : .6}; },
      onEachFeature:function(f, l){ var s = SEATS[f.properties.cd]; if (!s) return; l.bindTooltip(esc(s.n) + ' · ' + (mode === 'party' ? esc(s.pt) + (s.tie ? ' (tied)' : '') : (s.st ? esc(s.st[0]) + ' ' + s.st[1].toFixed(1) + '%' : 'no result')));
        l.on('click', function(){ panelSeat(f.properties.cd); }); }}).addTo(map);
    var shown = L.geoJSON({type:'FeatureCollection', features:G.features.filter(function(f){ return inRegion(f.properties.cd); })});
    if (shown.getLayers().length) map.fitBounds(shown.getBounds().pad(.03));
    codes().forEach(function(k){ var s = SEATS[k]; if (mode === 'party') seen[s.pt] = s.c; else if (s.st) seen[s.st[0]] = s.st[2]; });
    leg.innerHTML = Object.keys(seen).sort().map(function(p){ return '<span><i style="background:' + seen[p] + '"></i>' + esc(p) + '</span>'; }).join('') +
      '<span class="cs-mu">' + (mode === 'party' ? 'the party with the most Nationalrat members elected in ' + D.year + ' in each canton' : 'the party with the largest share of the Nationalrat vote in ' + D.year) + '</span>';
  }

  var q = document.getElementById('cs-q'), body = document.getElementById('cs-body'), cnt = document.getElementById('cs-n'), sort = 'seats', dir = -1;
  function table(){
    var qq = norm(q.value);
    var rows = codes().map(function(k){ var s = SEATS[k]; return {cd:k, n:s.n, seats:s.seats, party:s.pt, ps:s.chips.length ? s.chips[0][1] : null, np:s.chips.length, st:s.st ? s.st[0] : '', sh:s.st ? s.st[1] : null, sr:s.sr.map(function(x){ return x[0] + ' (' + x[1] + ')'; }).join(', '), rg:s.rg, s:s}; })
      .filter(function(r){ return !qq || norm(r.n + ' ' + r.cd + ' ' + r.party + ' ' + r.st + ' ' + r.sr + ' ' + r.rg + ' ' + r.s.top.map(function(x){ return x[0]; }).join(' ')).indexOf(qq) >= 0; });
    rows.sort(function(a, b){ var x = a[sort], y = b[sort]; return (x == null) - (y == null) || (x > y ? 1 : x < y ? -1 : 0) * dir; });
    body.innerHTML = '<table class="cs"><thead><tr><th data-s="n">Canton</th><th data-s="seats" class="n">Seats</th><th data-s="party">Most seats</th><th data-s="ps" class="n">Its seats</th><th data-s="np" class="n">Parties elected</th><th data-s="st">Strongest party</th><th data-s="sh" class="n">Its share</th><th data-s="sr">Ständerat</th></tr></thead><tbody>' + rows.map(function(r){
        return '<tr><td><a href="/ch/constituencies/' + r.s.s + '.html">' + esc(r.n) + '</a> <span class="cs-mu">' + esc(r.cd) + '</span></td><td class="n">' + r.seats + '</td><td><i class="cs-sw" style="background:' + r.s.c + '"></i>' + esc(r.party) + (r.s.tie ? ' <span class="cs-mu">(tied)</span>' : '') +
          '</td><td class="n">' + (r.ps == null ? '' : r.ps) + '</td><td class="n">' + r.np + '</td><td>' + esc(r.st) + '</td><td class="n">' + (r.sh == null ? '' : r.sh.toFixed(1) + '%') + '</td><td>' + esc(r.sr) + '</td></tr>'; }).join('') + '</tbody></table>';
    cnt.textContent = rows.length + ' cantons';
    [].forEach.call(body.querySelectorAll('th[data-s]'), function(th){ th.onclick = function(){ dir = sort === th.dataset.s ? -dir : 1; sort = th.dataset.s; table(); }; });
  }
  document.getElementById('cs-tabs').addEventListener('click', function(ev){ var b = ev.target.closest('button'); if (!b) return;
    [].forEach.call(this.querySelectorAll('button'), function(x){ x.classList.toggle('on', x === b); }); lyr = b.dataset.l; draw(); });
  document.getElementById('cs-mode').addEventListener('click', function(ev){ var b = ev.target.closest('button'); if (!b) return;
    [].forEach.call(this.querySelectorAll('button'), function(x){ x.classList.toggle('on', x === b); }); mode = b.dataset.c; draw(); });
  q.addEventListener('input', function(){ table(); });

  draw();
  if (!window.L) { document.getElementById('cs-map').innerHTML = '<p class="cs-note" style="padding:1rem">The map could not load.</p>'; return; }
  map = L.map('cs-map', {zoomSnap:.25}).setView([46.8, 8.2], 7.5);
  map.attributionControl.setPrefix('').addAttribution('Boundaries: © swisstopo');
  getJSON('/geo/ch-cantons.geojson').then(function(j){ G = j; draw(); panelSeat('ZH'); });
})();
"""

MINI_JS = r"""
  if (!window.L || !document.getElementById('sp-mini')) return;
  var mini = L.map('sp-mini', {zoomControl:false, attributionControl:false, dragging:false, scrollWheelZoom:false, doubleClickZoom:false, boxZoom:false, keyboard:false});
  getJSON('/geo/ch-cantons.geojson').then(function(g){
    L.geoJSON(g, {filter:function(f){ return f.properties.cd !== CD; }, style:{color:'#fff', weight:.6, fillColor:'#C9CED6', fillOpacity:1}}).addTo(mini);
    var me = L.geoJSON(g.features.filter(function(f){ return f.properties.cd === CD; }), {style:{color:'#20242a', weight:2, fillColor:'#2F6FE0', fillOpacity:.55}}).addTo(mini);
    if (me.getLayers().length) { mini.invalidateSize(); mini.fitBounds(me.getBounds().pad(1.2)); }
  });
})();
"""


def seat_js():
    """The UK seat page's chart (src/constituencies.SEAT_JS) with Switzerland's own small map."""
    chart = uk.SEAT_JS.split("\n  // where it is", 1)[0]
    return chart.replace("toLocaleString('en-GB')", "toLocaleString('de-CH')") + "\n" + MINI_JS


def _head(title):
    return uk._head(title)


def index_page(seats, built):
    from src import brand, ch_seat_results
    data = {"seats": seats, "year": LATEST, "next": NEXT}
    present = {s["rg"] for s in seats.values()}
    tabs = '<button data-l="all" class="on">Switzerland</button>' + "".join(
        '<button data-l="{0}">{0}</button>'.format(e(r)) for r, _cds in REGIONS if r in present)
    return (_head("Constituencies · Switzerland · CitizenGO staff") +
            brand.header("Switzerland · Nationalrat and Ständerat", "Constituencies") +
            '<p class="cs-note" style="margin:0 0 .75rem">' + e(LIST_PR) + '</p>'
            '<div class="cs-bar"><div class="cs-seg" id="cs-tabs">' + tabs + '</div>'
            '<div class="cs-seg" id="cs-mode"><button data-c="party" class="on">Most seats</button><button data-c="share">Strongest party</button></div>'
            '<span class="cs-qw"><input id="cs-q" type="search" placeholder="Canton, party or person elected" aria-label="Canton, party or person elected" autocomplete="off"></span>'
            '<span class="cs-note" id="cs-n"></span></div>'
            '<div class="cs-tot" id="cs-tot"></div>'
            '<div class="cs-mapwrap"><div><div id="cs-map"></div><div class="cs-leg" id="cs-leg"></div></div><div class="cs-panel" id="cs-panel"><h3>Click a canton</h3><span class="cs-mu">Who it elected.</span></div></div>'
            '<div class="cs-wrap" id="cs-body"></div>'
            '<p class="cs-foot">The 26 cantons, each one constituency for the Nationalrat (1 to 36 seats in ' + str(LATEST) + ') and for the Ständerat. '
            'Map colours: the party with the most Nationalrat members elected in the canton at the ' + str(LATEST) + ' general election (22 October), '
            'ties drawn in the first party\'s colour; or the party with the largest share of the canton\'s Nationalrat vote ("party strength"). '
            'The tabs group the cantons by official language. The next general election is on ' + NEXT + '. ' + e(MOUTIER) + ' '
            'Results: ' + e(ch_seat_results.CREDIT) + ': the Nationalrat by canton and party since 1991, the members elected in ' + str(LATEST) +
            ' and the Ständerat\'s ' + str(LATEST) + ' rounds. Parties under the name of their day (CVP and BDP before Die Mitte, 2021); '
            '"Others" is the BFS\'s Übrige, every smaller party and independent together. ' + e(LICENCE) + ' Built ' + e(built) + '.</p>'
            "<script>" + uk.COMMON_JS + "window.CS = " + uk._data(data) + ";" + INDEX_JS + "</script></body></html>")


def _race_table(rows, links=None, council="NR"):
    t = ('<table class="cs"><tr><th></th><th>Candidate</th><th>Party</th>' + ('<th>List</th>' if council == "NR" else "") +
         '<th class="n">Votes</th>' + ('<th class="n">%</th>' if council == "SR" else "") + '<th>Result</th></tr>')
    for r in rows:
        link = link_of(links, r)
        t += ('<tr{0}><td><i class="cs-sw" style="background:{1}"></i></td><td>{2}</td><td>{3}</td>{4}<td class="n">{5}</td>{6}<td>{7}</td></tr>').format(
            ' class="won"' if r["elected"] == 1 else "", colour(r["party_id"]),
            '<a href="{0}">{1}</a>'.format(e(link), e(r["name"])) if link else e(r["name"]), e(r["label"]),
            "<td>{0}</td>".format(e(r.get("list_name") or "")) if council == "NR" else "",
            _num(r["votes"]) if r["votes"] is not None else ('tacit' if r.get("list_name") == "tacit" else "–"),
            '<td class="n">{0}</td>'.format("{0:.1f}".format(r["share"]) if r.get("share") is not None else "") if council == "SR" else "",
            "elected" if r["elected"] == 1 else "")
    return t + "</table>"


def chart_of(years):
    """The seat page's chart: each party's share at each election, parties with 5% or more at one at least."""
    order = sorted(years)
    fams = []
    for y in order:
        for p in sorted(years[y], key=lambda p: -(p["share"] or 0)):
            if (p["share"] or 0) >= 5 and p["label"] not in fams and p["party_id"] != 35:
                fams.append(p["label"])
    cols = {}
    for y in order:
        for p in years[y]:
            if p["label"] in fams:
                cols[p["label"]] = colour(p["party_id"])
    lead = {y: max(years[y], key=lambda p: (p["seats"] or 0, p["share"] or 0)) for y in order}
    return {"el": [str(y) for y in order], "fam": fams, "col": cols,
            "sh": {str(y): {p["label"]: round(p["share"] or 0, 1) for p in years[y] if p["label"] in fams} for y in order},
            "win": {str(y): lead[y]["label"] for y in order},
            "wname": {str(y): "{0} the most seats ({1})".format(lead[y]["label"], lead[y]["seats"]) if lead[y]["seats"] else
                      "{0} the largest share".format(lead[y]["label"]) for y in order},
            "maj": {str(y): [None, None] for y in order}}


def seat_page(cd, s, years, res, built, links=None):
    """A canton's page: seats and shares per party at each election, the members elected, the Ständerat races."""
    from src import brand, ch_seat_results
    order = sorted(years)
    latest = order[-1] if order else None
    chart = chart_of(years) if order else {"el": []}
    glance = [("Language", s["rg"]), ("Nationalrat", "{0} seat{1} ({2})".format(s["seats"], "s" if s["seats"] != 1 else "", latest) if latest else "–")]
    if s.get("st"):
        glance.append(("Strongest party", "{0}, {1:.1f}% ({2})".format(s["st"][0], s["st"][1] or 0, latest)))
    if s.get("sr"):
        glance.append(("Ständerat", "; ".join("{0} ({1})".format(x[0], x[1]) for x in s["sr"]) + ", elected {0}".format(LATEST)))
    if order:
        glance.append(("On record", "Nationalrat elections of " + ", ".join(str(y) for y in order)))
    if cd in ("BE", "JU"):
        glance.append(("Boundaries", MOUTIER))
    glance_html = '<table class="sp-kv">' + "".join("<tr><td>{0}</td><td>{1}</td></tr>".format(e(k), e(v)) for k, v in glance) + "</table>"
    # seats per party per election
    ids = {}
    for y in order:
        for p in years[y]:
            if p["seats"]:
                ids.setdefault(p["party_id"], p["label"])
    parts = sorted(ids, key=lambda i: (-sum(p["seats"] for y in order for p in years[y] if p["party_id"] == i), ids[i]))
    former = _parties().FORMER
    if parts:
        hist = ('<table class="cs"><tr><th>Party</th>' + "".join('<th class="n">{0}</th>'.format(y) for y in order) + "</tr>" + "".join(
            '<tr><td><i class="cs-sw" style="background:{0}"></i>{1}{2}</td>{3}</tr>'.format(
                colour(i), e(ids[i]), "*" if i in former else "",
                "".join('<td class="n">{0}</td>'.format(next((x["seats"] for x in years[y] if x["party_id"] == i and x["seats"]), "")) for y in order))
            for i in parts) +
            '<tr class="sum"><td>All seats</td>' + "".join('<td class="n">{0}</td>'.format(sum(x["seats"] for x in years[y])) for y in order) + "</tr></table>")
        gone = [i for i in parts if i in former]
        if gone:
            hist += '<span class="cs-note">* ' + e("; ".join("{0} {1}".format(ids[i], former[i]) for i in gone)) + '.</span>'
    else:
        hist = '<p class="cs-note">No results stored for this canton yet.</p>'
    # the latest election's parties, with the change on the one before
    votes_tbl = ""
    if latest:
        before = {p["party_id"]: p for p in years.get(order[-2], [])} if len(order) > 1 else {}
        rows = sorted(years[latest], key=lambda p: (-(p["seats"] or 0), -(p["share"] or 0)))
        votes_tbl = ('<table class="cs"><tr><th></th><th>Party</th><th class="n">Lists</th><th class="n">Candidates</th><th class="n">Share %</th>'
                     '<th class="n">±</th><th class="n">Seats</th><th class="n">±</th></tr>' + "".join(
                         '<tr{0}><td><i class="cs-sw" style="background:{1}"></i></td><td>{2}</td><td class="n">{3}</td><td class="n">{4}</td>'
                         '<td class="n">{5}</td><td class="n">{6}</td><td class="n">{7}</td><td class="n">{8}</td></tr>'.format(
                             ' class="won"' if p["seats"] else "", colour(p["party_id"]), e(p["label"]),
                             p["lists"] if p["lists"] is not None else "", p["candidates"] if p["candidates"] is not None else "",
                             "{0:.1f}".format(p["share"]) if p["share"] is not None else "",
                             "{0:+.1f}".format(p["share"] - before[p["party_id"]]["share"]) if p["share"] is not None and p["party_id"] in before
                             and before[p["party_id"]]["share"] is not None else "",
                             p["seats"] or "", "{0:+d}".format(p["seats"] - before[p["party_id"]]["seats"]) if p["party_id"] in before and
                             p["seats"] != before[p["party_id"]]["seats"] else "")
                         for p in rows if p["share"] or p["seats"]) + "</table>"
                     '<span class="cs-note">Share: the party\'s "party strength", its share of the canton\'s Nationalrat vote. Changes on {0}; '
                     'Die Mitte\'s change is not shown against the CVP and the BDP it replaced.</span>'.format(order[-2] if len(order) > 1 else "–"))
    nr = sorted(res.get("NR", {}).get(LATEST, {}).get(1, []), key=lambda r: -(r["votes"] or 0))
    nr_html = (_race_table(nr, links, "NR") + '<span class="cs-note">The {0} member{1} elected in {2}, by votes (a candidate\'s votes '
               'are the ballots naming them, twice where a voter cumulated them). A name links to the member\'s profile where a sitting member '
               'of this canton has the same name. Members who have left since are shown as elected.</span>').format(
                   len(nr), "s" if len(nr) != 1 else "", LATEST) if nr else \
        '<p class="cs-note">No members stored for this canton yet.</p>'
    races = []
    sr = res.get("SR", {})
    for y in sorted(sr, reverse=True):
        for rnd in sorted(sr[y], reverse=True):
            rows = sr[y][rnd]
            won = ["{0} ({1})".format(r["name"], r["label"]) for r in rows if r["elected"] == 1]
            lead = won or ["no one elected; a second round followed"]
            summary = "<b>{0} · Ständerat · {1}</b> · {2}".format(y, "second round" if rnd == 2 else "first round", e(", ".join(lead)))
            races.append('<details class="sp-el"{0}><summary>{1}</summary><div class="sp-tw">{2}</div></details>'.format(
                " open" if rnd == max(sr[y]) else "", summary, _race_table(rows[:14], links, "SR")))
    races_html = "".join(races) or '<p class="cs-note">No Ständerat results stored for this canton yet.</p>'
    if cd == "AI":
        races_html += '<span class="cs-note">Appenzell Innerrhoden elects its member of the Ständerat at the Landsgemeinde, in April, by show of hands: there is no vote count.</span>'
    elif any(r.get("list_name") == "tacit" for rr in sr.get(LATEST, {}).values() for r in rr):
        races_html += '<span class="cs-note">Tacit election (stille Wahl): as many candidates as seats, elected without a vote.</span>'
    chart_card = ""
    if len(chart["el"]) > 1:
        chart_card = ('<div class="sp-card"><h3>Nationalrat vote share since {0} <span class="cs-seg" id="sp-pick"><button data-k="A" class="on">Lines</button>'
                      '<button data-k="T">Table</button></span></h3><div class="sp-chart" id="sp-chart"></div>'
                      '<div class="cs-leg" id="sp-leg"></div><span class="cs-note">Each party\'s "party strength", its share of the canton\'s '
                      'Nationalrat vote, parties with 5% or more at one election at least, under the name of the day. The larger point is the '
                      'party with the most seats (in a one-seat canton, the party that won it).</span></div>').format(e(chart["el"][0]))
    body = (brand.header("Canton · " + e(s["rg"]), e(s["n"])) +
            '<p class="cs-note" style="margin:0 0 .75rem">' + e(LIST_PR) + '</p>' + chart_card +
            '<div class="sp-two" style="margin:.85rem 0"><div class="sp-card"><h3>At a glance</h3>{0}</div><div class="sp-card"><h3>Where it is</h3><div id="sp-mini"></div></div></div>'
            '<div class="sp-card" style="margin-bottom:.85rem"><h3>Nationalrat seats per party, each election</h3><div class="sp-tw">{1}</div></div>'
            '<div class="sp-card" style="margin-bottom:.85rem"><h3>Nationalrat members elected {2}</h3><div class="sp-tw">{3}</div></div>'
            '<div class="sp-card"><h3>Nationalrat parties, {4}</h3><div class="sp-tw">{5}</div></div>'
            '<div class="sp-card" style="margin-top:.85rem"><h3>Ständerat</h3>{6}</div>'
            '<p class="cs-foot"><a href="/ch/constituencies.html">← All cantons</a> · The next general election is on {7}. '
            'Results: {8}. {9} Built {10}.</p>').format(
        glance_html, hist, LATEST, nr_html, e(latest or ""), votes_tbl or '<p class="cs-note">No party results stored yet.</p>', races_html,
        NEXT, e(ch_seat_results.CREDIT), e(LICENCE), e(built))
    sp = {"chart": chart if len(chart["el"]) > 1 else {"el": []}, "cd": cd, "la": None}
    return (_head(e(s["n"]) + " · Switzerland · Constituencies") + body + "<script>" + uk.COMMON_JS + "window.SP = " + uk._data(sp) + ";" +
            seat_js() + "</script></body></html>")


def write(site_dir, code, conn, today=None):
    """The index, a page per canton and the served boundary file; [] for any edition but Switzerland's."""
    if code != "ch" or conn is None:
        return []
    from src import brand, home_page
    pbc = parties_by_canton(conn)
    if not pbc:
        return []
    rbc = results_by_canton(conn)
    feats = features()
    today = today or datetime.date.today()
    built = today.strftime("%-d %B %Y") if hasattr(today, "strftime") else str(today)
    seats = canton_data(conn, feats, {k: v for k, v in pbc.items() if k != "CH"}, rbc)
    links = profile_links(conn)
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
        handle.write(home_page.wrap(brand.inject(index_page(seats, built)), "ch/constituencies.html"))
    written.append(path)
    for cd, s in seats.items():
        rel = "ch/constituencies/{0}.html".format(s["s"])
        with open(os.path.join(site_dir, rel), "w", encoding="utf-8") as handle:
            handle.write(home_page.wrap(brand.inject(seat_page(cd, s, pbc.get(cd, {}), rbc.get(cd, {}), built, links)), rel))
        written.append(os.path.join(site_dir, rel))
    return written
