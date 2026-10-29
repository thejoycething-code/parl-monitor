"""Constituencies for the Ireland edition (29 October 2026): a map of the 43
Dáil constituencies with their TDs, and a page per constituency with its
results and seat history, built like Canada's (src/ca_constituencies.py) and
the UK's (src/constituencies.py) from their parts: the same styles, the
hemicycle of seats, the side panel, the sortable table, the seat page's
vote-share chart and results by decade.

    write(site_dir, code, conn, today=None) -> [paths]     (Ireland only; [] for any other edition)

  /ie/constituencies.html             the index: region tabs (all Ireland, Dublin, the rest of
                                      Leinster, Munster, Connacht and Ulster), Largest party or
                                      Turnout colouring, the Dáil by party, the map and its panel,
                                      the table
  /ie/constituencies/<slug>.html      a page per constituency
  /geo/ie-dail.geojson                the 43 constituencies (tools/fetch_ie_boundaries.py;
                                      Tailte Éireann, CC BY 4.0)

IRELAND ELECTS SEVERAL TDs A CONSTITUENCY (three to five, by the single
transferable vote), so where Canada's page has one MP and a majority, this
one has the constituency's TDs and its first-preference votes: the chart is
each party's first-preference share at each general election (the larger
point the party that won the most seats), and the "Largest party" colouring
is the party holding most of the constituency's seats (a tie goes to the
tied party with more first preferences in 2024; "Split" when even that ties).

Sources, all read from the store and data/geo, nothing fetched here:
ie_members (the sitting TDs, by their constituency's name), ie_seat_holders
(every Dáil membership since 1919, the Oireachtas members API) and
ie_seat_results (each election in the constituency's English Wikipedia
article: CC BY-SA 4.0, credited and linked at the revision read); the
member photo pack (/member-photos/ie.json; initials without one). HISTORY IS
LINKED BY NAME: a constituency's earlier results and TDs are those of the
constituency of the same name, whose boundaries changed at most reviews.
The pages say so.
"""

from __future__ import annotations

import datetime
import json
import os
import re
import shutil
import unicodedata

from src import constituencies as uk

e = uk.e
ROOT = uk.ROOT
GEO_NAME = "ie-dail"
LICENCE = "Boundaries: Tailte Éireann, CC BY 4.0."
WIKI_CREDIT = "Results: Wikipedia, CC BY-SA 4.0."
GENERAL_2024 = "2024"
SPLIT = "Split"
REGIONS = (("all", "All Ireland"), ("dub", "Dublin"), ("lei", "Rest of Leinster"), ("mun", "Munster"),
           ("cu", "Connacht and Ulster"))
_MUNSTER = ("clare", "cork", "kerry", "limerick", "tipperary", "waterford")
_CU = ("cavan", "donegal", "galway", "mayo", "roscommon", "sligo")


def region(cd):
    if cd.startswith("dublin") or cd.startswith("dun-laoghaire"):
        return "dub"
    if cd.startswith(_MUNSTER):
        return "mun"
    if cd.startswith(_CU):
        return "cu"
    return "lei"


def fold(name):
    s = unicodedata.normalize("NFKD", (name or "").replace("–", "-").replace("—", "-"))
    s = "".join(ch for ch in s if not unicodedata.combining(ch)).casefold()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s).split())


def family(party):
    from src import ie_parties
    return ie_parties.family(party)


def colour(party):
    from src import ie_parties
    return ie_parties.colour(party)


def colours():
    from src import ie_parties
    return {k: v[0] for k, v in ie_parties.PARTIES.items()}


# -- data ------------------------------------------------------------------------

def features():
    try:
        with open(os.path.join(uk.GEO, GEO_NAME + ".geojson"), encoding="utf-8") as handle:
            return json.load(handle)["features"]
    except (OSError, ValueError, KeyError):
        return []


def _rows(conn, sql, args=()):
    try:
        return conn.execute(sql, args).fetchall()
    except Exception:                                       # noqa: BLE001 - not pulled yet
        return []


def history(conn):
    """{cd: {election: [row by position]}} in the UK page's row shape."""
    out = {}
    for (c, el, pos, cand, party, votes, share, won, electorate, valid, quota, turnout, src, url) in _rows(
            conn, "SELECT current, election, position, candidate, party, votes, share, elected, electorate, valid, quota, "
                  "turnout, source, url FROM ie_seat_results ORDER BY current, election, position"):
        out.setdefault(c, {}).setdefault(el, []).append(
            {"cand": cand, "p": party, "v": votes, "s": share, "pos": pos, "won": won, "el": electorate, "to": valid,
             "q": quota, "tp": turnout, "src": src, "url": url})
    return out


def holders(conn):
    """{cd: [(house_no, name, party, start, end, member_code)]} since the 1st Dáil."""
    out = {}
    for no, name, party, start, end, code, c in _rows(
            conn, "SELECT house_no, name, party_end, start, end, member_code, current FROM ie_seat_holders "
                  "WHERE current IS NOT NULL ORDER BY house_no, start, name"):
        out.setdefault(c, []).append((no, name, party, start, end, code))
    return out


def sitting(conn, names):
    """{cd: [(member_code, name, party)]} of the sitting TDs, by their constituency's name."""
    index = {fold(n): cd for cd, n in names.items()}
    out = {}
    for code, name, party, rep in _rows(conn, "SELECT member_code, name, party, represents FROM ie_members "
                                              "WHERE house = 'dail' AND end_date IS NULL ORDER BY last_name, name"):
        cd = index.get(fold(rep))
        if cd:
            out.setdefault(cd, []).append((code, name, party))
    return out


def gens(by):
    return sorted((k for k in by if uk.is_general(k)), key=uk.order_key)


def story(by):
    """Chart series (first-preference share by family at each general
    election), the party winning most seats each time, and the strip."""
    fc = colours()
    every = sorted(by, key=uk.order_key)
    elections = gens(by)
    series, winners, names, majs = {}, {}, {}, {}
    for label in elections:
        rows = by[label]
        tot = sum(r["v"] or 0 for r in rows)
        fam, seats = {}, {}
        for r in rows:
            f = family(r["p"])
            share = r["s"] if r["s"] is not None else (100.0 * (r["v"] or 0) / tot if tot else 0)
            fam[f] = round(fam.get(f, 0) + share, 1)
            if r["won"]:
                seats[f] = seats.get(f, 0) + 1
        series[label] = fam
        top = sorted(seats.items(), key=lambda kv: -kv[1])
        winners[label] = top[0][0] if top and (len(top) == 1 or top[0][1] > top[1][1]) else None
        names[label] = ", ".join("{0} {1}".format(f, n) for f, n in top) + " (seats)" if top else ""
        majs[label] = [None, None]
    shown = [f for f in fc if any(series[x].get(f, 0) >= 5 for x in elections)]
    strip = []
    for x in every[-10:]:
        won = [family(r["p"]) for r in by[x] if r["won"]]
        best = max(set(won), key=won.count) if won else None
        strip.append([x, fc.get(best, "#BFC4CA") if best else "#BFC4CA"])
    return {"every": every, "chart": {"el": elections, "fam": shown, "col": {f: fc[f] for f in shown}, "sh": series,
                                      "win": winners, "wname": names, "maj": majs}, "strip": strip}


def largest(tds, first=None):
    """(party, colour) holding most of the seats; a tie goes to the tied party
    with more first preferences at the last general election (`first`,
    {family: share}), else (SPLIT, grey)."""
    count = {}
    for _c, _n, p in tds:
        count[family(p)] = count.get(family(p), 0) + 1
    top = sorted(count.items(), key=lambda kv: -kv[1])
    if not top:
        return "Vacant", "#C9CED6"
    tied = [f for f, n in top if n == top[0][1]]
    if len(tied) > 1:
        shares = sorted(((first or {}).get(f), f) for f in tied if (first or {}).get(f) is not None)
        if len(shares) == len(tied) and shares[-1][0] != shares[-2][0]:
            return shares[-1][1], colour(shares[-1][1])
        return SPLIT, "#8A9097"
    return top[0][0], colour(top[0][0])


def seats_data(conn, feats=None, hist=None):
    feats = features() if feats is None else feats
    hist = history(conn) if hist is None else hist
    names = {f["properties"]["cd"]: f["properties"]["n"] for f in feats}
    tds = sitting(conn, names)
    out = {}
    for f in feats:
        p = f["properties"]
        cd = p["cd"]
        by = hist.get(cd, {})
        st = story(by) if by else None
        g = by.get(GENERAL_2024) or []
        mine = tds.get(cd, [])
        tot = sum(r["v"] or 0 for r in g) or 1
        fams = {}
        for r in g:
            fams[family(r["p"])] = fams.get(family(r["p"]), 0) + (r["s"] if r["s"] is not None else 100.0 * (r["v"] or 0) / tot)
        pt, c = largest(mine, fams)
        top = [[colour(k), k, round(v, 1)] for k, v in sorted(fams.items(), key=lambda kv: -kv[1])[:5]]
        out[cd] = {"n": p["n"], "ng": p.get("ng") or "", "s": cd, "seats": p.get("seats"), "rg": region(cd),
                   "tds": [[n, party, code, colour(party)] for code, n, party in mine], "pt": pt, "c": c,
                   "to": g[0]["tp"] if g and g[0].get("tp") is not None else None,
                   "q": g[0]["q"] if g else None, "el": g[0]["el"] if g else None,
                   "top": top, "strip": st["strip"] if st else [], "first": st["every"][0] if st and st["every"] else None}
    return out


# -- pages -------------------------------------------------------------------------

INDEX_JS = r"""
(function(){
  var D = window.CS, SEATS = D.seats, map, layer, lyr = 'all', mode = 'party', G = null, PH = {}, last = null;
  function norm(s){ return String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, ''); }
  function toCol(t){ return t == null ? '#ccc' : t < 55 ? '#FAD2CF' : t < 60 ? '#F7E1B5' : t < 65 ? '#CFE3F7' : '#7FB1E6'; }
  function ini(n){ return String(n || '').split(' ').filter(Boolean).map(function(w){ return w[0]; }).slice(0, 2).join(''); }
  function face(src, name, c){ var i = esc(ini(name));
    return src ? '<span class="cs-av" style="background:' + c + '"><img src="' + esc(src) + '" alt="" loading="lazy" onerror="this.parentNode.textContent=\'' + i + '\'"></span>'
               : '<span class="cs-av" style="background:' + c + '">' + i + '</span>'; }
  getJSON('/member-photos/ie.json').then(function(j){ PH = (j && j.photos) || {}; if (last) last(); }).catch(function(){});
  function inRegion(cd){ return lyr === 'all' || (SEATS[cd] && SEATS[cd].rg === lyr); }
  function codes(){ return Object.keys(SEATS).filter(inRegion); }
  function panel(h){ document.getElementById('cs-panel').innerHTML = h; }
  function n(x){ return x == null ? '' : x.toLocaleString('en-IE'); }

  function totals(){
    var el = document.getElementById('cs-tot'), t = {}, pc = {}, total = 0;
    codes().forEach(function(k){ var s = SEATS[k]; s.tds.forEach(function(x){ t[x[1]] = (t[x[1]] || 0) + 1; pc[x[1]] = x[3]; total++; });
      var vac = (s.seats || 0) - s.tds.length; if (vac > 0) { t.Vacant = (t.Vacant || 0) + vac; pc.Vacant = '#C9CED6'; total += vac; } });
    var rows = Object.keys(t).map(function(p){ return [p, pc[p], t[p]]; }).sort(function(a, b){ return (a[0] === 'Vacant') - (b[0] === 'Vacant') || b[2] - a[2]; });
    var rings = Math.max(4, Math.round(Math.sqrt(total / 3.2))), R0 = 40, R1 = 118, radii = [], seats = [], cols = [];
    for (var r = 0; r < rings; r++) radii.push(R0 + (R1 - R0) * r / (rings - 1));
    var circ = radii.reduce(function(a, x){ return a + x; }, 0), placed = 0;
    radii.forEach(function(rad, k){ var m = k === rings - 1 ? total - placed : Math.round(total * rad / circ); placed += m;
      for (var i = 0; i < m; i++) seats.push([Math.PI * (1 - (m === 1 ? .5 : i / (m - 1))), rad]); });
    seats.sort(function(a, b){ return b[0] - a[0]; });
    rows.forEach(function(x){ for (var i = 0; i < x[2]; i++) cols.push(x[1]); });
    var dot = Math.max(1.6, Math.min(5, 82 / Math.sqrt(Math.max(total, 1))));
    var svg = '<svg viewBox="-125 -125 250 130" class="cs-hemi" role="img" aria-label="' + total + ' seats by party">' + seats.map(function(x, i){
      return '<circle cx="' + (x[1] * Math.cos(x[0])).toFixed(1) + '" cy="' + (-x[1] * Math.sin(x[0])).toFixed(1) + '" r="' + dot + '" fill="' + cols[i] + '"/>'; }).join('') +
      '<text x="0" y="-6" text-anchor="middle" font-size="22" font-weight="900" fill="#20242a">' + total + '</text></svg>';
    el.innerHTML = '<div class="cs-hemiw">' + svg + '<div style="display:grid;gap:.45rem"><div class="h"><b>' + total + ' seats in ' + codes().length + ' constituencies' + (lyr === 'all' ? '' : ' in ' + esc(D.regionNames[lyr])) + '</b><span>' +
      (lyr === 'all' ? (Math.floor(total / 2) + 1) + ' for a majority · the sitting Dáil, from the Oireachtas members record' : 'the sitting TDs, from the Oireachtas members record') + '</span></div>' +
      '<div class="cs-chips">' + rows.map(function(r){ return '<span><i style="background:' + r[1] + '"></i>' + esc(r[0]) + ' <b>' + r[2] + '</b></span>'; }).join('') + '</div></div></div>';
  }

  function panelSeat(cd){
    var s = SEATS[cd]; if (!s) return;
    var h = '<div><h3>' + esc(s.n) + '</h3><span class="cs-mu">' + (s.ng && s.ng !== s.n ? esc(s.ng) + ' · ' : '') + s.seats + ' seats</span></div>';
    h += s.tds.map(function(t){ return '<div class="cs-who">' + face(PH[t[2]], t[0], t[3]) + '<span><b>' + esc(t[0]) + '</b> TD<br><small class="cs-mu">' + esc(t[1] || '') + '</small></span><span></span></div>'; }).join('');
    if (s.tds.length < s.seats) h += '<span class="cs-mu">' + (s.seats - s.tds.length) + ' seat(s) with no sitting TD in the record</span>';
    if (s.top.length) {
      h += '<div class="cs-lvl">2024 general election, first preferences</div><div class="cs-bar2">' + s.top.map(function(t){ return '<i title="' + esc(t[1]) + ' ' + t[2] + '%" style="width:' + t[2] + '%;background:' + t[0] + '"></i>'; }).join('') + '<i style="flex:1;background:#EEF1F6"></i></div>';
      h += s.top.slice(0, 4).map(function(t){ return '<div class="cs-rp"><i style="background:' + t[0] + '"></i><span style="display:flex;justify-content:space-between;gap:.4rem"><span>' + esc(t[1]) + '</span><b>' + t[2] + '%</b></span></div>'; }).join('');
    }
    if (s.q) h += '<span class="cs-mu">Quota <b style="color:#20242a">' + n(s.q) + '</b>' + (s.to ? ' · turnout ' + s.to + '%' : '') + '</span>';
    if (s.strip.length > 1) h += '<div class="cs-lvl">Most seats won, last ' + s.strip.length + ' elections</div><div class="cs-hist">' + s.strip.map(function(x){ return '<i title="' + esc(x[0]) + '" style="background:' + x[1] + '"></i>'; }).join('') + '</div>' +
      '<span class="cs-mu" style="display:flex;justify-content:space-between;font-size:.7rem"><span>' + esc(s.strip[0][0]) + '</span><span>' + esc(s.strip[s.strip.length - 1][0]) + '</span></span>';
    h += '<div class="cs-btns"><a href="/ie/constituencies/' + s.s + '.html">Constituency page →</a></div>';
    panel(h); last = function(){ panelSeat(cd); };
  }

  function draw(){
    totals(); table();
    if (!map || !G) return;
    if (layer) map.removeLayer(layer);
    var seen = {}, leg = document.getElementById('cs-leg');
    layer = L.geoJSON(G, {style:function(f){ var s = SEATS[f.properties.cd] || {}, on = inRegion(f.properties.cd);
        return {color:'#fff', weight:.6, fillColor:!on ? '#E3E7EC' : mode === 'party' ? (s.c || '#ccc') : toCol(s.to), fillOpacity:on ? .88 : .6}; },
      onEachFeature:function(f, l){ var s = SEATS[f.properties.cd]; if (!s) return; l.bindTooltip(esc(s.n) + ' · ' + s.seats + ' seats');
        l.on('click', function(){ panelSeat(f.properties.cd); }); }}).addTo(map);
    var shown = L.geoJSON({type:'FeatureCollection', features:G.features.filter(function(f){ return inRegion(f.properties.cd); })});
    if (shown.getLayers().length) map.fitBounds(shown.getBounds().pad(.02));
    if (mode === 'to') { leg.innerHTML = '<span><i style="background:#FAD2CF"></i>under 55%</span><span><i style="background:#F7E1B5"></i>55–60%</span><span><i style="background:#CFE3F7"></i>60–65%</span><span><i style="background:#7FB1E6"></i>65%+</span>'; return; }
    codes().forEach(function(k){ seen[SEATS[k].pt] = SEATS[k].c; });
    leg.innerHTML = Object.keys(seen).sort().map(function(p){ return '<span><i style="background:' + seen[p] + '"></i>' + esc(p) + '</span>'; }).join('');
  }
  function goSeat(cd){
    if (!inRegion(cd)) { lyr = 'all'; [].forEach.call(document.querySelectorAll('#cs-tabs button'), function(x){ x.classList.toggle('on', x.dataset.l === 'all'); }); draw(); }
    if (map && G) { var fs = G.features.filter(function(x){ return x.properties.cd === cd; }); if (fs.length) map.fitBounds(L.geoJSON(fs).getBounds().pad(.6)); }
    panelSeat(cd);
  }

  var q = document.getElementById('cs-q'), body = document.getElementById('cs-body'), cnt = document.getElementById('cs-n'), sort = 'seat', dir = 1;
  function table(){
    var qq = norm(q.value);
    var rows = codes().map(function(k){ var s = SEATS[k]; return {cd:k, seat:s.n, seats:s.seats, tds:s.tds.map(function(t){ return t[0]; }).join(', '), party:s.pt, to:s.to, q:s.q, s:s}; })
      .filter(function(r){ return !qq || norm(r.seat + ' ' + r.s.ng + ' ' + r.tds + ' ' + r.party).indexOf(qq) >= 0; });
    rows.sort(function(a, b){ var x = a[sort], y = b[sort]; return (x == null) - (y == null) || (x > y ? 1 : x < y ? -1 : 0) * dir; });
    body.innerHTML = '<table class="cs"><thead><tr><th data-s="seat">Constituency</th><th data-s="seats" class="n">Seats</th><th data-s="tds">TDs</th><th data-s="party">Largest party</th><th data-s="q" class="n">Quota 2024</th><th data-s="to" class="n">Turnout 2024</th></tr></thead><tbody>' + rows.map(function(r){
        return '<tr><td><a href="/ie/constituencies/' + r.s.s + '.html">' + esc(r.seat) + '</a></td><td class="n">' + r.seats + '</td><td>' + r.s.tds.map(function(t){ return '<i class="cs-sw" style="background:' + t[3] + '"></i>' + esc(t[0]); }).join(' ') +
          '</td><td><i class="cs-sw" style="background:' + r.s.c + '"></i>' + esc(r.party) + '</td><td class="n">' + n(r.q) + '</td><td class="n">' + (r.to ? r.to + '%' : '') + '</td></tr>'; }).join('') + '</tbody></table>';
    cnt.textContent = rows.length + ' constituencies';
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
      if (norm(s.n + ' ' + s.ng).indexOf(qq) >= 0) picks.push({cd:k, t:s.n, sub:'Constituency · ' + s.seats + ' seats · ' + s.pt, rank:norm(s.n).indexOf(qq) === 0 ? 0 : 1});
      else s.tds.forEach(function(t){ if (norm(t[0]).indexOf(qq) >= 0) picks.push({cd:k, t:t[0], sub:'TD for ' + s.n, rank:2}); }); });
    picks.sort(function(a, b){ return a.rank - b.rank || (a.t > b.t ? 1 : -1); }); picks = picks.slice(0, 8);
    sug.innerHTML = picks.map(function(p, i){ return '<button type="button" data-i="' + i + '"><b>' + esc(p.t) + '</b><small>' + esc(p.sub) + '</small></button>'; }).join('') ||
      '<div class="cs-mu" style="padding:.5rem .7rem">No constituency or TD matches</div>';
    sug.hidden = false;
  }
  function choose(p){ if (!p) return; sug.hidden = true; goSeat(p.cd); document.querySelector('.cs-mapwrap').scrollIntoView({behavior:'smooth', block:'start'}); }
  sug.addEventListener('mousedown', function(ev){ var b = ev.target.closest('button'); if (b) { ev.preventDefault(); choose(picks[+b.dataset.i]); } });
  q.addEventListener('keydown', function(ev){ if (ev.key === 'Enter') { ev.preventDefault(); choose(picks[0]); } if (ev.key === 'Escape') sug.hidden = true; });
  q.addEventListener('blur', function(){ setTimeout(function(){ sug.hidden = true; }, 150); });
  q.addEventListener('input', function(){ suggest(); table(); });

  draw();
  if (!window.L) { document.getElementById('cs-map').innerHTML = '<p class="cs-note" style="padding:1rem">The map could not load.</p>'; return; }
  map = L.map('cs-map', {zoomSnap:.25}).setView([53.4, -8], 6.5);
  map.attributionControl.setPrefix('').addAttribution('Boundaries: Tailte Éireann (CC BY 4.0)');
  getJSON('/geo/ie-dail.geojson').then(function(j){ G = j; draw(); panelSeat(Object.keys(SEATS).sort()[0]); });
})();
"""

MINI_JS = r"""
  if (!window.L || !document.getElementById('sp-mini')) return;
  var mini = L.map('sp-mini', {zoomControl:false, attributionControl:false, dragging:false, scrollWheelZoom:false, doubleClickZoom:false, boxZoom:false, keyboard:false});
  getJSON('/geo/ie-dail.geojson').then(function(g){
    L.geoJSON(g, {filter:function(f){ return f.properties.cd !== CD; }, style:{color:'#fff', weight:.6, fillColor:'#C9CED6', fillOpacity:1}}).addTo(mini);
    var me = L.geoJSON(g.features.filter(function(f){ return f.properties.cd === CD; }), {style:{color:'#20242a', weight:2, fillColor:'#2F6FE0', fillOpacity:.55}}).addTo(mini);
    if (me.getLayers().length) { mini.invalidateSize(); mini.fitBounds(me.getBounds().pad(.8)); }
  });
})();
"""


def seat_js():
    """The UK seat page's chart (src/constituencies.SEAT_JS) with Ireland's own small map."""
    chart = uk.SEAT_JS.split("\n  // where it is", 1)[0]
    return chart.replace("toLocaleString('en-GB')", "toLocaleString('en-IE')") + "\n" + MINI_JS


def _head(title):
    return uk._head(title).replace('lang="en-GB"', 'lang="en-IE"')


def index_page(seats, built, wiki=False):
    from src import brand
    data = {"seats": seats, "regionNames": {k: n for k, n in REGIONS}}
    tabs = "".join('<button data-l="{0}"{1}>{2}</button>'.format(k, ' class="on"' if k == "all" else "", e(n)) for k, n in REGIONS)
    return (_head("Constituencies · Ireland · CitizenGO staff") +
            brand.header("Ireland · Dáil Éireann", "Constituencies") +
            '<div class="cs-bar"><div class="cs-seg" id="cs-tabs">' + tabs + '</div>'
            '<div class="cs-seg" id="cs-mode"><button data-c="party" class="on">Largest party</button><button data-c="to">Turnout</button></div>'
            '<span class="cs-qw"><input id="cs-q" type="search" placeholder="Constituency or TD" aria-label="Constituency or TD" autocomplete="off"><span class="cs-sug" id="cs-sug" hidden></span></span>'
            '<span class="cs-note" id="cs-n"></span></div>'
            '<div class="cs-tot" id="cs-tot"></div>'
            '<div class="cs-mapwrap"><div><div id="cs-map"></div><div class="cs-leg" id="cs-leg"></div></div><div class="cs-panel" id="cs-panel"><h3>Click a constituency</h3><span class="cs-mu">Its TDs and its results.</span></div></div>'
            '<div class="cs-wrap" id="cs-body"></div>'
            '<p class="cs-foot">The 43 Dáil constituencies of the Electoral (Amendment) Act 2023, first used at the 29 November 2024 general election, '
            'electing 174 TDs by the single transferable vote (three to five seats each). TDs: the sitting Dáil, from the Oireachtas members record. '
            'The largest party holds most of a constituency\'s seats; a tie goes to the tied party with more first preferences in 2024. Quota and turnout: the 2024 general election. '
            + (e(WIKI_CREDIT) + ' From each constituency\'s English Wikipedia article, linked on its page; history is the constituency of the '
               'same name, whatever its boundaries then. ' if wiki else '') +
            e(LICENCE) + ' Photos: the Houses of the Oireachtas, or initials. Built ' + e(built) + '.</p>'
            "<script>" + uk.COMMON_JS + "window.CS = " + uk._data(data) + ";" + INDEX_JS + "</script></body></html>")


def _results_table(rows):
    t = '<table class="cs"><tr><th></th><th>Candidate</th><th>Party</th><th class="n">First preferences</th><th class="n">%</th></tr>'
    for r in rows:
        t += '<tr{0}><td><i class="cs-sw" style="background:{1}"></i></td><td>{2}{3}</td><td>{4}</td><td class="n">{5}</td><td class="n">{6}</td></tr>'.format(
            ' class="won"' if r["won"] else "", colour(r["p"]), e(r["cand"]), ' <small class="cs-mu">(elected)</small>' if r["won"] else "",
            e(r["p"]), "{0:,}".format(r["v"]) if r["v"] is not None else "", "{0:.1f}".format(r["s"]) if r["s"] is not None else "")
    w = rows[0]
    if w.get("q"):
        t += '<tr class="sum"><td></td><td colspan="2">Quota</td><td class="n">{0:,}</td><td></td></tr>'.format(w["q"])
    if w.get("to"):
        t += '<tr class="sum"><td></td><td colspan="2">Valid poll</td><td class="n">{0:,}</td><td class="n">{1}</td></tr>'.format(
            w["to"], "{0:.1f}".format(w["tp"]) if w.get("tp") is not None else "")
    return t + ('</table><span class="cs-note">Source: <a href="{0}">Wikipedia</a> (CC BY-SA 4.0), the article on the '
                'constituency of this name</span>').format(e(w.get("url") or "#"))


def seat_page(cd, s, by, held, built):
    from src import brand
    st = story(by) if by else None
    every = st["every"] if st else []
    glance = [("Seats", str(s["seats"]))]
    if s.get("ng") and s["ng"] != s["n"]:
        glance.append(("In Irish", s["ng"]))
    if s.get("el"):
        glance.append(("Electorate", "{0:,} (2024)".format(int(s["el"]))))
    if s.get("q"):
        glance.append(("Quota", "{0:,} first preferences (2024)".format(int(s["q"]))))
    if s.get("to") is not None:
        glance.append(("Turnout", "{0}% (2024)".format(s["to"])))
    if every:
        g = [k for k in every if uk.is_general(k)]
        byes = len(every) - len(g)
        rec = "{0} general election{1} since {2}".format(len(g), "" if len(g) == 1 else "s", g[0]) if g else ""
        if byes:
            rec += " and {0} by-election{1}".format(byes, "" if byes == 1 else "s")
        glance.append(("Results on record", rec))
    if held:
        glance.append(("TDs on record", "{0} since the {1} Dáil".format(len({h[5] for h in held}), _nth(min(h[0] for h in held)))))
    glance_html = '<table class="sp-kv">' + "".join("<tr><td>{0}</td><td>{1}</td></tr>".format(e(k), e(v)) for k, v in glance) + "</table>"
    who = "".join(('<div class="cs-who"><span class="cs-av sp-face" data-pid="{0}" style="background:{1}">{2}</span><span><b>{3}</b> TD<br>'
                   '<small class="cs-mu">{4}</small></span></div>').format(e(code), e(c), e(uk._ini(n)), e(n), e(p or ""))
                  for n, p, code, c in s["tds"]) or '<p class="cs-note">No sitting TD for this constituency in the record.</p>'
    results = '<h3>Election results</h3><p class="cs-note">No results stored for this constituency yet.</p>'
    if by:
        parts, decade = [], None
        order = sorted(by, key=uk.order_key, reverse=True)
        for k in order:
            won = [x for x in by[k] if x["won"]]
            summary = "<b>{0}</b> · {1}".format(e(uk.title_of(k)), e(", ".join(x["cand"] for x in won)) or "no winner marked")
            dec = "{0}0s".format(re.search(r"\d{4}", k).group(0)[:3])
            if dec != decade:
                parts.append('<div class="cs-lvl" style="margin-top:.6rem">Elections in the {0}</div>'.format(dec))
                decade = dec
            parts.append('<details class="sp-el"{0}><summary>{1}</summary><div class="sp-tw">{2}</div></details>'.format(
                " open" if k == order[0] else "", summary, _results_table(by[k])))
        results = "<h3>Election results</h3>" + "".join(parts)
    tds = '<p class="cs-note">No TDs on record.</p>'
    if held:
        rows = []
        for no, n, p, start, end, _code in sorted(held, key=lambda h: (-h[0], h[3] or "", h[1] or "")):
            rows.append('<tr><td>{0}</td><td><b>{1}</b></td><td><i class="cs-sw" style="background:{2}"></i>{3}</td><td>{4}</td></tr>'.format(
                e(_nth(no)), e(n), e(colour(p)), e(p or ""), e(_span(start, end))))
        tds = ('<div class="sp-tw"><table class="cs"><tr><th>Dáil</th><th>TD</th><th>Party</th><th>Served</th></tr>' + "".join(rows) +
               '</table></div><span class="cs-note">Every TD returned for a constituency called {0}, from the Oireachtas members '
               'record (the 1st Dáil, 1919, onwards); its boundaries changed at most reviews.</span>').format(e(s["n"]))
    chart = st["chart"] if st else {"el": []}
    chart_card = ""
    if len(chart["el"]) > 1:
        chart_card = ('<div class="sp-card"><h3>First-preference share since {0} <span class="cs-seg" id="sp-pick"><button data-k="A" class="on">Lines</button>'
                      '<button data-k="T">Table</button></span></h3><div class="sp-chart" id="sp-chart"></div>'
                      '<div class="cs-leg" id="sp-leg"></div><span class="cs-note">Each party\'s share of the first preferences at each general '
                      'election in the constituency of this name, from its English Wikipedia article (CC BY-SA 4.0). Fine Gael includes Cumann '
                      'na nGaedheal; the larger point is the party that won the most seats. By-elections are in the results below.</span></div>').format(
            e(chart["el"][0]))
    body = (brand.header("Constituency · " + e(s["seats"]) + " seats", e(s["n"])) + chart_card +
            '<div class="sp-row3"><div class="sp-card"><h3>At a glance</h3>{0}</div><div class="sp-card"><h3>Where it is</h3><div id="sp-mini"></div></div>'
            '<div class="sp-card"><h3>Its TDs</h3>{1}</div></div>'
            '<div class="sp-two"><div class="sp-card">{2}</div><div class="sp-card"><h3>TDs since 1919</h3>{3}</div></div>'
            '<p class="cs-foot"><a href="/ie/constituencies.html">← All constituencies</a> · {4} History is the constituency of the same name. '
            'TDs: the Oireachtas members record. {5} Built {6}.</p>').format(
        glance_html, who, results, tds, e(WIKI_CREDIT) if by else "", e(LICENCE), e(built))
    sp = {"chart": chart if len(chart["el"]) > 1 else {"el": []}, "cd": cd, "la": None}
    face = ("getJSON('/member-photos/ie.json').then(function(j){ [].forEach.call(document.querySelectorAll('.sp-face'), function(f){"
            " var src = j && j.photos && j.photos[f.dataset.pid]; if (src) f.innerHTML = '<img src=\"' + esc(src) + '\" alt=\"\">'; }); }).catch(function(){});")
    return (_head(e(s["n"]) + " · Ireland · Constituencies") + body + "<script>" + uk.COMMON_JS + face + "window.SP = " + uk._data(sp) + ";" +
            seat_js() + "</script></body></html>")


def _nth(n):
    n = int(n)
    suffix = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return "{0}{1}".format(n, suffix)


def _span(start, end):
    a = (start or "")[:4]
    b = (end or "")[:4]
    return "{0}–{1}".format(a, b) if b and b != a else (a + "–" if not end else a)


def write(site_dir, code, conn, today=None):
    """The index, a page per constituency and the served boundary file; [] for any edition but Ireland's."""
    if code != "ie" or conn is None:
        return []
    from src import brand, home_page
    feats = features()
    if not feats:
        return []
    today = today or datetime.date.today()
    built = today.strftime("%-d %B %Y") if hasattr(today, "strftime") else str(today)
    hist = history(conn)
    seats = seats_data(conn, feats, hist)
    if not any(s["tds"] for s in seats.values()):
        return []
    held = holders(conn)
    base = os.path.join(site_dir, code)
    out_dir = os.path.join(base, "constituencies")
    shutil.rmtree(out_dir, ignore_errors=True)
    os.makedirs(out_dir, exist_ok=True)
    written = []
    src = os.path.join(uk.GEO, GEO_NAME + ".geojson")
    os.makedirs(os.path.join(site_dir, "geo"), exist_ok=True)
    dst = os.path.join(site_dir, "geo", GEO_NAME + ".geojson")
    shutil.copyfile(src, dst)
    written.append(dst)
    path = os.path.join(base, "constituencies.html")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(brand.inject(index_page(seats, built, bool(hist))), "ie/constituencies.html"))
    written.append(path)
    for cd, s in seats.items():
        rel = "ie/constituencies/{0}.html".format(cd)
        with open(os.path.join(site_dir, rel), "w", encoding="utf-8") as handle:
            handle.write(home_page.wrap(brand.inject(seat_page(cd, s, hist.get(cd, {}), held.get(cd, []), built)), rel))
        written.append(os.path.join(site_dir, rel))
    return written
