"""Constituencies for the Brazil federal edition (29 October 2026): a map of
the 27 states (the 26 states and the Distrito Federal) with the federal
deputies each elected, and a page per state with its results history, built
like Canada's (src/ca_constituencies.py, #514) and Australia's
(src/au_constituencies.py, #524) from the UK's parts (src/constituencies.py):
the same styles, the hemicycle of seats, the side panel, the sortable table,
the seat page's vote-share chart.

    write(site_dir, code, conn, today=None) -> [paths]     (Brazil only; [] for any other edition)

  /br/constituencies.html          the index: region tabs (Brazil, Norte, Nordeste,
                                   Centro-Oeste, Sudeste, Sul), Largest party or
                                   Governor colouring, the 513 seats by party, the
                                   map and its panel, the table
  /br/constituencies/<uf>.html     a page per state ('sp', 'df' ...)
  /geo/br-uf.geojson               the 27 states (tools/fetch_boundaries.py --br)

THE STATE IS THE CONSTITUENCY. Federal deputies are elected by open-list
proportional representation, each state one constituency of 8 to 70 seats:
a party's seats come from its votes across the state and go to its most-voted
candidates. So a state's history is seats per party at each election, never a
single member's seat, and the pages say so. Senators, the governor and the
President's result in the state are majority elections, shown with their
candidates.

Sources, all read from the store and data/geo, nothing fetched here:
br_seat_results and br_seat_parties (tools/pull_br_seat_results.py: the TSE's
results, 2018, 2022 and 2026, summed per state), br_members (the sitting
Câmara, to link a deputy re-elected in 2026 to their profile: same name and
state, one match only, never guessed). The 2026 deputies take their seats on
1 February 2027; until then the Câmara is the 2022 one, and the pages say
which is which.

TSE open data, credited on every page (src/br_tse.CREDIT). Boundaries: IBGE.
"""

from __future__ import annotations

import datetime
import glob
import os
import re
import shutil
import unicodedata

from src import constituencies as uk

e = uk.e
GEO_NAME = "br-uf"
LATEST = 2026
OTHER = "#BFC4CA"
SEATED = "1 February 2027"
LICENCE = ("Results: Tribunal Superior Eleitoral (TSE), Portal de Dados Abertos, CC BY 4.0. "
           "Boundaries: IBGE, Malha Municipal 2024.")
LIST_PR = ("Federal deputies are elected by open-list proportional representation: the whole state is one "
           "constituency, a party's seats come from its votes across the state (its candidates' votes and its own "
           "list votes), and its most-voted candidates take them. So a state's record is seats per party at each "
           "election, not a single member's seat.")


def _tse():
    from src import br_tse
    return br_tse


def _parties():
    from src import br_parties
    return br_parties


def colour(party):
    return _parties().info(party)[0] if party else OTHER


def fold(name):
    name = unicodedata.normalize("NFD", (name or "").lower())
    name = "".join(c for c in name if unicodedata.category(c) != "Mn")
    return " ".join(re.sub(r"[^a-z0-9]+", " ", name).split())


def title_case(name):
    """'LUCAS PAVANATO' -> 'Lucas Pavanato'; 'SÂMIA BOMFIM' -> 'Sâmia Bomfim'; small words lower."""
    small = {"de", "da", "do", "das", "dos", "e"}
    words = (name or "").lower().split()
    return " ".join(w if (w in small and i) else w[:1].upper() + w[1:] for i, w in enumerate(words))


# -- data ------------------------------------------------------------------------

def features():
    import json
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


def parties_by_state(conn):
    """{uf: {year: [party row, ...] by seats then votes]}} for the federal deputies."""
    out = {}
    for r in _rows(conn, "SELECT * FROM br_seat_parties WHERE office = 'federal_deputy' ORDER BY year, uf, seats DESC, votes DESC"):
        r["party"] = _parties().canonical(r["party"])           # 'PC do B' (2018) and 'PCDOB' (2026) are one party
        out.setdefault(r["uf"], {}).setdefault(r["year"], []).append(r)
    return out


def results_by_state(conn):
    """{uf: {year: {office: {round: [row, ...] by position]}}}."""
    out = {}
    for r in _rows(conn, "SELECT * FROM br_seat_results ORDER BY year, uf, office, round, position"):
        r["party"] = _parties().canonical(r["party"])
        out.setdefault(r["uf"], {}).setdefault(r["year"], {}).setdefault(r["office"], {}).setdefault(r["round"], []).append(r)
    return out


def final(race):
    """The deciding round's rows of a majority race ({round: rows}): the second round where there was one."""
    if not race:
        return []
    return race[max(race)]


def profile_links(conn, profiles_dir=None):
    """{(folded name, uf): '/br/members/<stem>.html'} for the sitting Câmara
    members whose profile the edition draws, a (name, state) two members
    share left out."""
    from src import country_pages
    if not country_pages.profiles_on("br"):
        return {}
    stems = {}
    for path in glob.glob(os.path.join(profiles_dir or country_pages.PROFILES_DIR, "br", "*.md")):
        stem = os.path.basename(path)[:-3]
        hit = re.search(r"-(camara-\d+)$", stem)
        if hit:
            stems[hit.group(1)] = "/br/members/{0}.html".format(stem)
    seen = {}
    for r in _rows(conn, "SELECT member_key, name, uf FROM br_members WHERE chamber = 'camara' AND in_office = 1"):
        seen.setdefault((fold(r["name"]), r["uf"]), []).append(r["member_key"])
    return {k: stems[v[0]] for k, v in seen.items() if len(v) == 1 and v[0] in stems}


def state_data(conn, feats=None, pbs=None, rbs=None):
    """{uf: the map's and panel's facts} for every state in the boundary file (or with results)."""
    tse = _tse()
    feats = features() if feats is None else feats
    pbs = parties_by_state(conn) if pbs is None else pbs
    rbs = results_by_state(conn) if rbs is None else rbs
    names = {f["properties"]["cd"]: f["properties"]["n"] for f in feats}
    for uf in pbs:
        if uf in tse.UF_NAMES and uf not in names:
            names[uf] = tse.UF_NAMES[uf]
    out = {}
    for uf in sorted(names):
        years = pbs.get(uf, {})
        latest = max(years) if years else None
        chips = [[p["party"], p["seats"], colour(p["party"])] for p in years.get(latest, []) if p["seats"]]
        top = chips[0] if chips else None
        res = rbs.get(uf, {}).get(latest, {}) if latest else {}
        gov = next((r for r in final(res.get("governor")) if r["elected"] == 1), None)
        pres = final(res.get("president"))
        sen = [r for r in final(res.get("senator")) if r["elected"] == 1]
        deps = sorted(res.get("federal_deputy", {}).get(1, []), key=lambda r: -(r["votes"] or 0))
        strip = []
        for y in sorted(years):
            lead = next((p for p in years[y] if p["seats"]), None)
            if lead:
                strip.append([str(y), colour(lead["party"]), lead["party"], lead["seats"]])
        out[uf] = {"n": names[uf], "s": uf.lower(), "rg": tse.REGION_OF.get(uf, ""), "yr": latest,
                   "seats": sum(c[1] for c in chips), "chips": chips,
                   "pt": top[0] if top else "No results", "c": top[2] if top else "#C9CED6",
                   "tie": bool(top and len(chips) > 1 and chips[1][1] == top[1]),
                   "gov": [title_case(gov["name"]), gov["party"], colour(gov["party"])] if gov else None,
                   "sen": [[title_case(r["name"]), r["party"], colour(r["party"])] for r in sen],
                   "pres": [[title_case(r["name"]), r["party"], r["share"], colour(r["party"])] for r in pres[:2]],
                   "pres_round": max(res["president"]) if res.get("president") else None,
                   "top": [[title_case(r["name"]), r["party"], r["votes"], colour(r["party"])] for r in deps[:3]],
                   "strip": strip}
    return out


def national(seats):
    """[(party, seats, colour)] of the federal deputies elected at the latest election, most first."""
    t = {}
    for s in seats.values():
        for p, n, c in s["chips"]:
            t[p] = (t.get(p, (0, c))[0] + n, c)
    return sorted(((p, n, c) for p, (n, c) in t.items()), key=lambda x: (-x[1], x[0]))


# -- pages -------------------------------------------------------------------------

INDEX_JS = r"""
(function(){
  var D = window.CS, SEATS = D.seats, map, layer, lyr = 'all', mode = 'party', G = null;
  function norm(s){ return String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, ''); }
  function inRegion(cd){ return lyr === 'all' || (SEATS[cd] && SEATS[cd].rg === lyr); }
  function codes(){ return Object.keys(SEATS).filter(inRegion); }
  function panel(h){ document.getElementById('cs-panel').innerHTML = h; }
  function n(x){ return x == null ? '' : x.toLocaleString('pt-BR'); }
  function fill(s){ return mode === 'party' ? s.c : (s.gov ? s.gov[2] : '#C9CED6'); }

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
    var svg = '<svg viewBox="-125 -125 250 130" class="cs-hemi" role="img" aria-label="' + total + ' federal deputies by party">' + seats.map(function(x, i){
      return '<circle cx="' + (x[1] * Math.cos(x[0])).toFixed(1) + '" cy="' + (-x[1] * Math.sin(x[0])).toFixed(1) + '" r="' + dot + '" fill="' + cols[i] + '"/>'; }).join('') +
      '<text x="0" y="-6" text-anchor="middle" font-size="22" font-weight="900" fill="#20242a">' + total + '</text></svg>';
    el.innerHTML = '<div class="cs-hemiw">' + svg + '<div style="display:grid;gap:.45rem"><div class="h"><b>' + total + ' federal deputies elected ' + D.year + (lyr === 'all' ? '' : ' in the ' + esc(lyr)) + '</b><span>' +
      (lyr === 'all' ? (Math.floor(total / 2) + 1) + ' for a majority · ' : '') + 'they take their seats on ' + esc(D.seated) + '</span></div>' +
      '<div class="cs-chips">' + rows.map(function(r){ return '<span><i style="background:' + r[1] + '"></i>' + esc(r[0]) + ' <b>' + r[2] + '</b></span>'; }).join('') + '</div></div></div>';
  }

  function who(x){ return '<div class="cs-rp"><i style="background:' + x[2] + '"></i><span><b>' + esc(x[0]) + '</b> <small class="cs-mu">' + esc(x[1]) + '</small></span></div>'; }
  function panelSeat(cd){
    var s = SEATS[cd]; if (!s) return;
    var h = '<div><h3>' + esc(s.n) + '</h3><span class="cs-mu">' + esc(s.rg) + (s.seats ? ' · ' + s.seats + ' federal deputies' : '') + '</span></div>';
    if (s.chips.length) {
      h += '<div class="cs-lvl">Federal deputies elected ' + s.yr + ', by party</div><div class="cs-bar2">' + s.chips.map(function(c){ return '<i title="' + esc(c[0]) + ' ' + c[1] + '" style="width:' + (100 * c[1] / s.seats) + '%;background:' + c[2] + '"></i>'; }).join('') + '</div>';
      h += '<div class="cs-chips">' + s.chips.map(function(c){ return '<span><i style="background:' + c[2] + '"></i>' + esc(c[0]) + ' <b>' + c[1] + '</b></span>'; }).join('') + '</div>';
    }
    if (s.top.length) h += '<div class="cs-lvl">Most-voted deputies</div>' + s.top.map(function(t){ return '<div class="cs-rp"><i style="background:' + t[3] + '"></i><span style="display:flex;justify-content:space-between;gap:.4rem"><span>' + esc(t[0]) + ' <small class="cs-mu">' + esc(t[1]) + '</small></span><b>' + n(t[2]) + '</b></span></div>'; }).join('');
    if (s.gov) h += '<div class="cs-lvl">Governor elected ' + s.yr + '</div>' + who(s.gov);
    if (s.sen.length) h += '<div class="cs-lvl">Senator' + (s.sen.length > 1 ? 's' : '') + ' elected ' + s.yr + '</div>' + s.sen.map(who).join('');
    if (s.pres.length) h += '<div class="cs-lvl">President, ' + (s.pres_round === 2 ? 'second round' : 'first round') + ' in the state</div>' + s.pres.map(function(p){ return '<div class="cs-rp"><i style="background:' + p[3] + '"></i><span style="display:flex;justify-content:space-between;gap:.4rem"><span>' + esc(p[0]) + ' <small class="cs-mu">' + esc(p[1]) + '</small></span><b>' + (p[2] != null ? p[2].toFixed(1) + '%' : '') + '</b></span></div>'; }).join('');
    if (s.strip.length > 1) h += '<div class="cs-lvl">Largest party, last ' + s.strip.length + ' elections</div><div class="cs-hist">' + s.strip.map(function(x){ return '<i title="' + esc(x[0] + ' · ' + x[2] + ' ' + x[3]) + '" style="background:' + x[1] + '"></i>'; }).join('') + '</div>' +
      '<span class="cs-mu" style="display:flex;justify-content:space-between;font-size:.7rem"><span>' + esc(s.strip[0][0]) + '</span><span>' + esc(s.strip[s.strip.length - 1][0]) + '</span></span>';
    h += '<div class="cs-btns"><a href="/br/constituencies/' + s.s + '.html">State page →</a></div>';
    panel(h);
  }

  function draw(){
    totals(); table();
    if (!map || !G) return;
    if (layer) map.removeLayer(layer);
    var seen = {}, leg = document.getElementById('cs-leg');
    layer = L.geoJSON(G, {style:function(f){ var s = SEATS[f.properties.cd] || {}, on = inRegion(f.properties.cd);
        return {color:'#fff', weight:.8, fillColor:!on ? '#E3E7EC' : (s.c ? fill(s) : '#ccc'), fillOpacity:on ? .88 : .6}; },
      onEachFeature:function(f, l){ var s = SEATS[f.properties.cd]; if (!s) return; l.bindTooltip(esc(s.n) + ' · ' + (mode === 'party' ? esc(s.pt) + (s.tie ? ' (tied)' : '') : (s.gov ? 'Governor ' + esc(s.gov[1]) : 'no governor elected')));
        l.on('click', function(){ panelSeat(f.properties.cd); }); }}).addTo(map);
    var shown = L.geoJSON({type:'FeatureCollection', features:G.features.filter(function(f){ return inRegion(f.properties.cd); })});
    if (shown.getLayers().length) map.fitBounds(shown.getBounds().pad(.03));
    codes().forEach(function(k){ var s = SEATS[k]; if (mode === 'party') seen[s.pt] = s.c; else if (s.gov) seen[s.gov[1]] = s.gov[2]; });
    leg.innerHTML = Object.keys(seen).sort().map(function(p){ return '<span><i style="background:' + seen[p] + '"></i>' + esc(p) + '</span>'; }).join('') +
      '<span class="cs-mu">' + (mode === 'party' ? 'the party with the most federal deputies elected in ' + D.year + ' in each state' : 'the governor elected in ' + D.year + ', by party') + '</span>';
  }

  var q = document.getElementById('cs-q'), body = document.getElementById('cs-body'), cnt = document.getElementById('cs-n'), sort = 'seats', dir = -1;
  function table(){
    var qq = norm(q.value);
    var rows = codes().map(function(k){ var s = SEATS[k]; return {cd:k, n:s.n, seats:s.seats, party:s.pt, ps:s.chips.length ? s.chips[0][1] : null, np:s.chips.length, gov:s.gov ? s.gov[0] + ' (' + s.gov[1] + ')' : '', rg:s.rg, s:s}; })
      .filter(function(r){ return !qq || norm(r.n + ' ' + r.cd + ' ' + r.party + ' ' + r.gov + ' ' + r.rg + ' ' + r.s.sen.map(function(x){ return x[0]; }).join(' ') + ' ' + r.s.top.map(function(x){ return x[0]; }).join(' ')).indexOf(qq) >= 0; });
    rows.sort(function(a, b){ var x = a[sort], y = b[sort]; return (x == null) - (y == null) || (x > y ? 1 : x < y ? -1 : 0) * dir; });
    body.innerHTML = '<table class="cs"><thead><tr><th data-s="n">State</th><th data-s="seats" class="n">Deputies</th><th data-s="party">Largest party</th><th data-s="ps" class="n">Its seats</th><th data-s="np" class="n">Parties elected</th><th data-s="gov">Governor elected</th><th data-s="rg">Region</th></tr></thead><tbody>' + rows.map(function(r){
        return '<tr><td><a href="/br/constituencies/' + r.s.s + '.html">' + esc(r.n) + '</a> <span class="cs-mu">' + esc(r.cd) + '</span></td><td class="n">' + r.seats + '</td><td><i class="cs-sw" style="background:' + r.s.c + '"></i>' + esc(r.party) + (r.s.tie ? ' <span class="cs-mu">(tied)</span>' : '') +
          '</td><td class="n">' + (r.ps == null ? '' : r.ps) + '</td><td class="n">' + r.np + '</td><td>' + esc(r.gov) + '</td><td>' + esc(r.rg) + '</td></tr>'; }).join('') + '</tbody></table>';
    cnt.textContent = rows.length + ' states';
    [].forEach.call(body.querySelectorAll('th[data-s]'), function(th){ th.onclick = function(){ dir = sort === th.dataset.s ? -dir : 1; sort = th.dataset.s; table(); }; });
  }
  document.getElementById('cs-tabs').addEventListener('click', function(ev){ var b = ev.target.closest('button'); if (!b) return;
    [].forEach.call(this.querySelectorAll('button'), function(x){ x.classList.toggle('on', x === b); }); lyr = b.dataset.l; draw(); });
  document.getElementById('cs-mode').addEventListener('click', function(ev){ var b = ev.target.closest('button'); if (!b) return;
    [].forEach.call(this.querySelectorAll('button'), function(x){ x.classList.toggle('on', x === b); }); mode = b.dataset.c; draw(); });
  q.addEventListener('input', function(){ table(); });

  draw();
  if (!window.L) { document.getElementById('cs-map').innerHTML = '<p class="cs-note" style="padding:1rem">The map could not load.</p>'; return; }
  map = L.map('cs-map', {zoomSnap:.25}).setView([-14, -52], 3.75);
  map.attributionControl.setPrefix('').addAttribution('Boundaries: IBGE');
  getJSON('/geo/br-uf.geojson').then(function(j){ G = j; draw(); panelSeat('SP'); });
})();
"""

MINI_JS = r"""
  if (!window.L || !document.getElementById('sp-mini')) return;
  var mini = L.map('sp-mini', {zoomControl:false, attributionControl:false, dragging:false, scrollWheelZoom:false, doubleClickZoom:false, boxZoom:false, keyboard:false});
  getJSON('/geo/br-uf.geojson').then(function(g){
    L.geoJSON(g, {filter:function(f){ return f.properties.cd !== CD; }, style:{color:'#fff', weight:.6, fillColor:'#C9CED6', fillOpacity:1}}).addTo(mini);
    var me = L.geoJSON(g.features.filter(function(f){ return f.properties.cd === CD; }), {style:{color:'#20242a', weight:2, fillColor:'#2F6FE0', fillOpacity:.55}}).addTo(mini);
    if (me.getLayers().length) { mini.invalidateSize(); mini.fitBounds(me.getBounds().pad(1.2)); }
  });
})();
"""


def seat_js():
    """The UK seat page's chart (src/constituencies.SEAT_JS) with Brazil's own small map."""
    chart = uk.SEAT_JS.split("\n  // where it is", 1)[0]
    return chart.replace("toLocaleString('en-GB')", "toLocaleString('pt-BR')") + "\n" + MINI_JS


def _head(title):
    return uk._head(title)


def index_page(seats, built, credit):
    from src import brand
    tse = _tse()
    data = {"seats": {uf: s for uf, s in seats.items()}, "year": LATEST, "seated": SEATED}
    present = {s["rg"] for s in seats.values()}
    tabs = '<button data-l="all" class="on">Brazil</button>' + "".join(
        '<button data-l="{0}">{0}</button>'.format(e(r)) for r in tse.REGIONS if r in present)
    return (_head("Constituencies · Brazil · CitizenGO staff") +
            brand.header("Brazil · Câmara dos Deputados", "Constituencies") +
            '<p class="cs-note" style="margin:0 0 .75rem">' + e(LIST_PR) + '</p>'
            '<div class="cs-bar"><div class="cs-seg" id="cs-tabs">' + tabs + '</div>'
            '<div class="cs-seg" id="cs-mode"><button data-c="party" class="on">Largest party</button><button data-c="gov">Governor</button></div>'
            '<span class="cs-qw"><input id="cs-q" type="search" placeholder="State, party or person elected" aria-label="State, party or person elected" autocomplete="off"></span>'
            '<span class="cs-note" id="cs-n"></span></div>'
            '<div class="cs-tot" id="cs-tot"></div>'
            '<div class="cs-mapwrap"><div><div id="cs-map"></div><div class="cs-leg" id="cs-leg"></div></div><div class="cs-panel" id="cs-panel"><h3>Click a state</h3><span class="cs-mu">Who it elected.</span></div></div>'
            '<div class="cs-wrap" id="cs-body"></div>'
            '<p class="cs-foot">The 27 federative units (26 states and the Distrito Federal), each one constituency for the Câmara dos Deputados '
            '(8 to 70 seats, Constitution art. 45). Map colours: the party with the most federal deputies elected in the state at the ' + str(LATEST) +
            ' general election (4 October), or the party of the governor elected (the second round of 25 October where there was one). '
            'The deputies elected in ' + str(LATEST) + ' take their seats on ' + SEATED + '; until then the Câmara is the one elected in 2022. '
            'Results: ' + e(credit) + ', the TSE\'s files summed over every municipality and zone; elections of 2018, 2022 and 2026. '
            'Parties are shown under the sigla of their day (PSL and DEM in 2018, before União Brasil). ' + e(LICENCE) + ' Built ' + e(built) + '.</p>'
            "<script>" + uk.COMMON_JS + "window.CS = " + uk._data(data) + ";" + INDEX_JS + "</script></body></html>")


def _race_table(rows, links=None, uf=""):
    t = '<table class="cs"><tr><th></th><th>Candidate</th><th>Party</th><th class="n">Votes</th><th class="n">%</th><th>Result</th></tr>'
    for r in rows:
        name = title_case(r["name"])
        link = (links or {}).get((fold(r["name"]), uf))
        t += ('<tr{0}><td><i class="cs-sw" style="background:{1}"></i></td><td>{2}</td><td>{3}{4}</td><td class="n">{5}</td>'
              '<td class="n">{6}</td><td>{7}</td></tr>').format(
            ' class="won"' if r["elected"] == 1 else "", colour(r["party"]),
            '<a href="{0}">{1}</a>'.format(e(link), e(name)) if link else e(name), e(r["party"] or ""),
            ' <span class="cs-mu">' + e(r["federation"]) + '</span>' if r.get("federation") else "",
            "{0:,}".format(r["votes"]).replace(",", ".") if r["votes"] is not None else "",
            "{0:.1f}".format(r["share"]).replace(".", ",") if r["share"] is not None else "",
            e({1: "elected", 2: "second round"}.get(r["elected"], "")) if r["elected"] else "")
    return t + "</table>"


def _num(n):
    return "{0:,}".format(n or 0).replace(",", ".")


def seat_page(uf, s, years, res, built, credit, links=None):
    """A state's page: seats per party at each election, the deputies elected at the latest, the majority races."""
    from src import brand
    order = sorted(years)
    latest = order[-1] if order else None
    # the chart: each party's share of the federal-deputy vote at each election
    fams = []
    for y in order:
        for p in years[y]:
            if (p["share"] or 0) >= 5 and p["party"] not in fams:
                fams.append(p["party"])
    chart = {"el": [str(y) for y in order], "fam": fams, "col": {f: colour(f) for f in fams},
             "sh": {str(y): {p["party"]: round(p["share"] or 0, 1) for p in years[y] if p["party"] in fams} for y in order},
             "win": {str(y): next((p["party"] for p in years[y] if p["seats"]), "") for y in order},
             "wname": {str(y): "{0} the most seats ({1})".format(next((p["party"] for p in years[y] if p["seats"]), ""),
                                                                 next((p["seats"] for p in years[y] if p["seats"]), 0)) for y in order},
             "maj": {str(y): [None, None] for y in order}}
    glance = [("Region", s["rg"]), ("Federal deputies", "{0} seats ({1})".format(s["seats"], latest) if latest else "–")]
    if s.get("gov"):
        glance.append(("Governor elected", "{0} ({1}), {2}".format(s["gov"][0], s["gov"][1], latest)))
    if s.get("sen"):
        glance.append(("Senators elected", "; ".join("{0} ({1})".format(x[0], x[1]) for x in s["sen"]) + ", {0}".format(latest)))
    if order:
        glance.append(("On record", "general elections of " + ", ".join(str(y) for y in order)))
    glance_html = '<table class="sp-kv">' + "".join("<tr><td>{0}</td><td>{1}</td></tr>".format(e(k), e(v)) for k, v in glance) + "</table>"
    # seats per party per election
    parts = sorted({p["party"] for y in order for p in years[y] if p["seats"]},
                   key=lambda x: (-sum(p["seats"] for y in order for p in years[y] if p["party"] == x), x))
    if parts:
        hist = ('<table class="cs"><tr><th>Party</th>' + "".join('<th class="n">{0}</th>'.format(y) for y in order) + "</tr>" + "".join(
            '<tr><td><i class="cs-sw" style="background:{0}"></i>{1}{2}</td>{3}</tr>'.format(
                colour(p), e(p), "*" if p in _parties().FORMER else "",
                "".join('<td class="n">{0}</td>'.format(next((x["seats"] for x in years[y] if x["party"] == p and x["seats"]), "")) for y in order))
            for p in parts) +
            '<tr class="sum"><td>All seats</td>' + "".join('<td class="n">{0}</td>'.format(sum(x["seats"] for x in years[y])) for y in order) + "</tr></table>")
        former = [p for p in parts if p in _parties().FORMER]
        if former:
            hist += '<span class="cs-note">* Under the sigla of the day: ' + e("; ".join(
                "{0} {1}".format(p, _parties().FORMER[p]) for p in former)) + '.</span>'
    else:
        hist = '<p class="cs-note">No results stored for this state yet.</p>'
    # the latest election's party votes
    votes_tbl = ""
    if latest:
        votes_tbl = ('<table class="cs"><tr><th></th><th>Party</th><th class="n">Candidates\' votes</th><th class="n">List votes</th>'
                     '<th class="n">%</th><th class="n">Seats</th></tr>' + "".join(
                         '<tr{0}><td><i class="cs-sw" style="background:{1}"></i></td><td>{2}{3}</td><td class="n">{4}</td><td class="n">{5}</td>'
                         '<td class="n">{6}</td><td class="n">{7}</td></tr>'.format(
                             ' class="won"' if p["seats"] else "", colour(p["party"]), e(p["party"]),
                             ' <span class="cs-mu">' + e(p["federation"]) + '</span>' if p["federation"] else "",
                             _num(p["nominal"]), _num(p["list_votes"]),
                             "{0:.1f}".format(p["share"]).replace(".", ",") if p["share"] is not None else "", p["seats"] or "")
                         for p in years[latest] if p["votes"] or p["seats"]) + "</table>")
    deps = sorted(res.get(latest, {}).get("federal_deputy", {}).get(1, []), key=lambda r: -(r["votes"] or 0)) if latest else []
    dep_html = (_race_table(deps, links, uf) + '<span class="cs-note">The {0} federal deputies elected in {1}, by votes; '
                '"%" is the candidate\'s share of the state\'s votes for federal deputy candidates. Elected "por QP" (within '
                'the party\'s quotient) or "por média" (on the remainders). A name links to the member\'s profile where a sitting '
                'deputy of this state has the same name.</span>').format(len(deps), latest) if deps else \
        '<p class="cs-note">No deputies stored for this state yet.</p>'
    races = []
    for y in reversed(order):
        for off, label in (("governor", "Governor"), ("senator", "Senate"), ("president", "President, the state's vote")):
            race = res.get(y, {}).get(off) or {}
            for rnd in sorted(race, reverse=True):
                rows = race[rnd]
                won = [title_case(r["name"]) + " (" + (r["party"] or "") + ")" for r in rows if r["elected"] == 1]
                lead = won or [title_case(rows[0]["name"]) + " (" + (rows[0]["party"] or "") + ")"] if rows else []
                summary = "<b>{0} · {1}{2}</b> · {3}".format(y, e(label), " · second round" if rnd == 2 else (
                    " · first round" if len(race) > 1 else ""), e(", ".join(lead)))
                races.append('<details class="sp-el"{0}><summary>{1}</summary><div class="sp-tw">{2}</div></details>'.format(
                    " open" if (y == latest and rnd == max(race) and off != "president") else "", summary,
                    _race_table(rows[:12])))
    races_html = "".join(races) or '<p class="cs-note">No majority races stored for this state yet.</p>'
    chart_card = ""
    if len(chart["el"]) > 1:
        chart_card = ('<div class="sp-card"><h3>Federal-deputy vote share since {0} <span class="cs-seg" id="sp-pick"><button data-k="A" class="on">Lines</button>'
                      '<button data-k="T">Table</button></span></h3><div class="sp-chart" id="sp-chart"></div>'
                      '<div class="cs-leg" id="sp-leg"></div><span class="cs-note">Each party\'s share of the state\'s valid votes for federal '
                      'deputy (its candidates\' and its list votes), parties with 5% or more at one election at least, under the sigla of '
                      'the day. The larger point is the party with the most seats.</span></div>').format(e(chart["el"][0]))
    body = (brand.header("State · " + e(s["rg"]), e(s["n"])) +
            '<p class="cs-note" style="margin:0 0 .75rem">' + e(LIST_PR) + '</p>' + chart_card +
            '<div class="sp-two" style="margin:.85rem 0"><div class="sp-card"><h3>At a glance</h3>{0}</div><div class="sp-card"><h3>Where it is</h3><div id="sp-mini"></div></div></div>'
            '<div class="sp-card" style="margin-bottom:.85rem"><h3>Seats per party, each election</h3><div class="sp-tw">{1}</div></div>'
            '<div class="sp-card" style="margin-bottom:.85rem"><h3>Federal deputies elected {2}</h3><div class="sp-tw">{3}</div></div>'
            '<div class="sp-card"><h3>Party votes for federal deputy, {2}</h3><div class="sp-tw">{4}</div></div>'
            '<div class="sp-card" style="margin-top:.85rem"><h3>Governor, Senate and President</h3>{5}</div>'
            '<p class="cs-foot"><a href="/br/constituencies.html">← All states</a> · The deputies elected in {2} take their seats on {6}. '
            'Results: {7}, summed over every municipality and zone. {8} Built {9}.</p>').format(
        glance_html, hist, e(latest or ""), dep_html, votes_tbl or '<p class="cs-note">No party votes stored yet.</p>', races_html,
        SEATED, e(credit), e(LICENCE), e(built))
    sp = {"chart": chart if len(chart["el"]) > 1 else {"el": []}, "cd": uf, "la": None}
    return (_head(e(s["n"]) + " · Brazil · Constituencies") + body + "<script>" + uk.COMMON_JS + "window.SP = " + uk._data(sp) + ";" +
            seat_js() + "</script></body></html>")


def write(site_dir, code, conn, today=None):
    """The index, a page per state and the served boundary file; [] for any edition but Brazil's."""
    if code != "br" or conn is None:
        return []
    from src import brand, home_page
    pbs = parties_by_state(conn)
    if not pbs:
        return []
    rbs = results_by_state(conn)
    feats = features()
    today = today or datetime.date.today()
    built = today.strftime("%-d %B %Y") if hasattr(today, "strftime") else str(today)
    credit = _tse().CREDIT
    seats = state_data(conn, feats, pbs, rbs)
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
        handle.write(home_page.wrap(brand.inject(index_page(seats, built, credit)), "br/constituencies.html"))
    written.append(path)
    for uf, s in seats.items():
        rel = "br/constituencies/{0}.html".format(s["s"])
        with open(os.path.join(site_dir, rel), "w", encoding="utf-8") as handle:
            handle.write(home_page.wrap(brand.inject(seat_page(uf, s, pbs.get(uf, {}), rbs.get(uf, {}), built, credit, links)), rel))
        written.append(os.path.join(site_dir, rel))
    return written
