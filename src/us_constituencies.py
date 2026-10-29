"""Constituencies for the US edition (29 October 2026): a map of every House
district with its Representative, and a page per district with its results
and the members who have held its number, built like Canada's
(src/ca_constituencies.py, #514) from the UK page's parts (src/constituencies.py):
the same styles, hemicycle, side panel, sortable table, the seat page's
vote-share chart and results by cycle.

    write(site_dir, code, conn, today=None) -> [paths]     (the US only; [] for any other edition)

  /us/constituencies.html             the index: region tabs (all, the Census regions),
                                      Party or Margin colouring, the House by party,
                                      the map and its panel, the table
  /us/constituencies/<slug>.html      a page per district ('florida-20')
  /geo/us-cd.geojson                  the 441 areas (tools/fetch_boundaries.py --us)

Sources, all read from the store and data/geo, nothing fetched here:
us_house_roll (the House Clerk's member file: the sitting member or the
vacancy), us_seat_terms (congress-legislators: every House term since 1789,
by state and district number), us_seat_results (the FEC's "Federal Elections"
spreadsheets, 2016 to 2022 as of 29 October 2026) and the member photo pack
(/member-photos/us.json; initials without one). All public domain.

A DISTRICT NUMBER IS NOT A PLACE. The map is the 119th Congress's (the
Census Bureau's 2024 file); the 2022 results were cast on the lines drawn
after the 2020 census, some since redrawn, and the earlier ones on the
2010s' lines; the members who held a number before held whatever ground it
covered then. Every page says so where it shows them.
"""

from __future__ import annotations

import datetime
import json
import os
import re
import shutil

from src import constituencies as uk
from src import us_parties

e = uk.e
GEO_NAME = "us-cd"
STATES = {
    "AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas", "CA": "California", "CO": "Colorado",
    "CT": "Connecticut", "DE": "Delaware", "FL": "Florida", "GA": "Georgia", "HI": "Hawaii", "ID": "Idaho",
    "IL": "Illinois", "IN": "Indiana", "IA": "Iowa", "KS": "Kansas", "KY": "Kentucky", "LA": "Louisiana", "ME": "Maine",
    "MD": "Maryland", "MA": "Massachusetts", "MI": "Michigan", "MN": "Minnesota", "MS": "Mississippi", "MO": "Missouri",
    "MT": "Montana", "NE": "Nebraska", "NV": "Nevada", "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico",
    "NY": "New York", "NC": "North Carolina", "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma", "OR": "Oregon",
    "PA": "Pennsylvania", "RI": "Rhode Island", "SC": "South Carolina", "SD": "South Dakota", "TN": "Tennessee",
    "TX": "Texas", "UT": "Utah", "VT": "Vermont", "VA": "Virginia", "WA": "Washington", "WV": "West Virginia",
    "WI": "Wisconsin", "WY": "Wyoming", "AS": "American Samoa", "DC": "District of Columbia", "GU": "Guam",
    "MP": "Northern Mariana Islands", "PR": "Puerto Rico", "VI": "U.S. Virgin Islands"}
TERRITORIES = ("AS", "DC", "GU", "MP", "PR", "VI")       # a delegate (Puerto Rico's resident commissioner): no floor vote
# The Census Bureau's four regions; the territories are on the map and under "All" only.
REGIONS = (("all", "All", ()),
           ("ne", "Northeast", ("CT", "ME", "MA", "NH", "RI", "VT", "NJ", "NY", "PA")),
           ("mw", "Midwest", ("IL", "IN", "MI", "OH", "WI", "IA", "KS", "MN", "MO", "NE", "ND", "SD")),
           ("so", "South", ("DE", "DC", "FL", "GA", "MD", "NC", "SC", "VA", "WV", "AL", "KY", "MS", "TN", "AR", "LA", "OK", "TX")),
           ("we", "West", ("AZ", "CO", "ID", "MT", "NV", "NM", "UT", "WY", "AK", "CA", "HI", "OR", "WA")))
FAMILIES = ("Republican", "Democrat", "Libertarian", "Green", "Independent", "Others")
OTHER = us_parties.OTHER
CREDIT = ("Boundaries: U.S. Census Bureau, cartographic boundary file of the 119th Congress's districts (2024). Results: "
          "the Federal Election Commission's Federal Elections. Members: the Clerk of the House and congress-legislators. "
          "All public domain.")


def family(party):
    k = us_parties.key(party)
    return {"R": "Republican", "D": "Democrat", "L": "Libertarian", "G": "Green", "I": "Independent"}.get(k, "Others")


def colours():
    return {"Republican": us_parties.COLOURS["R"], "Democrat": us_parties.COLOURS["D"], "Libertarian": us_parties.COLOURS["L"],
            "Green": us_parties.COLOURS["G"], "Independent": us_parties.COLOURS["I"], "Others": OTHER}


def colour(party):
    return colours().get(family(party), OTHER)


def _ordinal(n):
    n = int(n)
    return "{0}{1}".format(n, "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th"))


def seat_name(cd):
    """'FL20' -> "Florida's 20th district"; 'AK00' -> 'Alaska at large'; 'DC00' -> 'District of Columbia (delegate)'."""
    st, d = cd[:2], cd[2:]
    name = STATES.get(st, st)
    if st in TERRITORIES:
        return name + (" (resident commissioner)" if st == "PR" else " (delegate)")
    if d == "00":
        return name + " at large"
    return "{0}'s {1} district".format(name, _ordinal(d))


def short_name(cd):
    """'FL-20', 'AK-AL'."""
    return "{0}-{1}".format(cd[:2], "AL" if cd[2:] == "00" else cd[2:].lstrip("0") or "0")


def slug(cd):
    """'FL20' -> 'florida-20'; 'AK00' -> 'alaska-at-large'."""
    return uk.slug(STATES.get(cd[:2], cd[:2])) + ("-at-large" if cd[2:] == "00" else "-" + str(int(cd[2:])))


def region_of(cd):
    return next((k for k, _n, sts in REGIONS[1:] if cd[:2] in sts), None)


# -- data ------------------------------------------------------------------------

def _q(conn, sql, args=()):
    try:
        return conn.execute(sql, args).fetchall()
    except Exception:                                       # noqa: BLE001 - not pulled yet
        return []


def features():
    try:
        with open(os.path.join(uk.GEO, GEO_NAME + ".geojson"), encoding="utf-8") as handle:
            return json.load(handle)["features"]
    except (OSError, ValueError, KeyError):
        return []


def roll(conn):
    cols = ("seat", "bioguide", "name", "party", "sworn_date", "vacant", "predecessor", "predecessor_party", "vacated", "cause")
    return {r[0]: dict(zip(cols, r)) for r in _q(conn, "SELECT " + ", ".join(cols) + " FROM us_house_roll")}


def results(conn):
    """{seat: {election: [row, ...] most votes first}}."""
    out = {}
    for seat, el, day, cand, party, votes, share, total, won, inc, note, url in _q(
            conn, "SELECT seat, election, poll_date, candidate, party, votes, share, total, elected, incumbent, note, url "
                  "FROM us_seat_results ORDER BY seat, election, COALESCE(votes, -1) DESC"):
        out.setdefault(seat, {}).setdefault(el, []).append(
            {"cand": cand, "p": party, "v": votes, "s": share, "to": total, "won": won, "inc": inc, "note": note,
             "url": url, "day": day})
    return out


def spans(conn):
    """{seat: [[first start, last end, name, party, bioguide], ...] oldest first}:
    each member's unbroken run of terms for the number (terms a week or less
    apart are one run, as congress-legislators ends one on 3 January and
    starts the next when the Congress meets)."""
    out = {}
    for seat, bio, start, end, name, party in _q(conn, "SELECT seat, bioguide, start, end, name, party FROM us_seat_terms "
                                                       "ORDER BY seat, start, bioguide"):
        runs = out.setdefault(seat, [])
        mine = next((r for r in reversed(runs) if r[4] == bio), None)
        if mine and mine[1] and (datetime.date.fromisoformat(start) - datetime.date.fromisoformat(mine[1][:10])).days <= 7:
            mine[1] = end
            mine[3] = party or mine[3]
        else:
            runs.append([start, end, name, party, bio])
    for runs in out.values():
        runs.sort(key=lambda r: r[0])
    return out


def _held_since(runs, party, today):
    """The year from which the number has been held by `party` without a break, from its terms."""
    since = None
    for r in sorted(runs, key=lambda r: r[0], reverse=True):
        if (r[0] or "9") > today:
            continue
        if us_parties.key(r[3]) != us_parties.key(party) or not us_parties.key(party):
            break
        since = r[0][:4]
    return since


def story(by):
    """The UK seat_story's chart shape for the FEC cycles we hold."""
    fc = colours()
    elections = sorted(k for k in by if any(r["v"] for r in by[k]))
    series, winners, names, majs = {}, {}, {}, {}
    for label in elections:
        rows = by[label]
        fam = {}
        for r in rows:
            if r["s"] is not None:
                fam[family(r["p"])] = round(fam.get(family(r["p"]), 0) + r["s"], 1)
        series[label] = fam
        w = next((r for r in rows if r["won"]), None)
        winners[label] = family(w["p"]) if w else None
        names[label] = w["cand"] if w else "no winner marked"
        second = next((r for r in rows if r is not w and r["v"]), None)
        mj = (w["v"] - second["v"]) if w and w["v"] and second else None
        majs[label] = [mj, round(100.0 * mj / w["to"], 1) if mj is not None and w["to"] else None]
    shown = [f for f in FAMILIES if any(series[x].get(f, 0) >= 5 for x in elections)]
    return {"el": elections, "fam": shown, "col": {f: fc[f] for f in shown}, "sh": series, "win": winners,
            "wname": names, "maj": majs}


def seats_data(conn, feats=None, res=None, runs=None, today=None):
    """{seat: the map's and panel's facts} for every area in the boundary file
    (or, without it, every seat on the Clerk's roll)."""
    feats = features() if feats is None else feats
    res = results(conn) if res is None else res
    runs = spans(conn) if runs is None else runs
    members = roll(conn)
    t = (today or datetime.date.today()).isoformat()
    codes = sorted({f["properties"]["cd"] for f in feats} | set(members))
    out = {}
    for cd in codes:
        m = members.get(cd) or {}
        by = res.get(cd, {})
        latest = max(by) if by else None
        rl = by.get(latest, [])
        tot = sum(x["v"] or 0 for x in rl) or 1
        top = [[colour(x["p"]), us_parties.name(x["p"]) or x["p"] or "Other", round(x["s"] if x["s"] is not None else 100.0 * (x["v"] or 0) / tot, 1),
                x["cand"]] for x in rl[:4] if x["v"]]
        w = next((x for x in rl if x["won"]), None)
        second = next((x for x in rl if x is not w and x["v"]), None)
        maj = (w["v"] - second["v"]) if w and w["v"] and second else None
        party = m.get("party") if m.get("bioguide") else None
        strip = [[r[0][:4], colour(r[3])] for r in runs.get(cd, [])[-10:]]
        out[cd] = {"n": seat_name(cd), "sn": short_name(cd), "s": slug(cd), "st": cd[:2], "pv": STATES.get(cd[:2], cd[:2]),
                   "rg": region_of(cd), "mp": m.get("name") if party else None, "pid": m.get("bioguide") if party else None,
                   "pt": us_parties.name(party) if party else "Vacant", "c": us_parties.colour(party) if party else "#C9CED6",
                   "sw": m.get("sworn_date"), "maj": maj, "lab": "{0} general election".format(latest) if latest else None,
                   "top": top, "tv": tot if rl else None, "strip": strip,
                   "since": _held_since(runs.get(cd, []), party, t) if party else None,
                   "first": runs[cd][0][0][:4] if runs.get(cd) else None,
                   "del": cd[:2] in TERRITORIES, "won": w["cand"] if w else None,
                   "pred": m.get("predecessor") if not party else None, "cause": m.get("cause") if not party else None}
    return out


# -- pages -------------------------------------------------------------------------

INDEX_JS = r"""
(function(){
  var D = window.CS, SEATS = D.seats, REG = D.regions, map, layer, lyr = 'all', mode = 'party', G = null, PH = {}, last = null;
  function norm(s){ return String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, ''); }
  function majCol(m){ return m == null ? '#ccc' : m < 5000 ? '#B80000' : m < 20000 ? '#F28B82' : m < 50000 ? '#FAD2CF' : '#E8F0FE'; }
  function ini(n){ return String(n || '').split(' ').filter(Boolean).map(function(w){ return w[0]; }).slice(0, 2).join(''); }
  function face(src, name, c){ var i = esc(ini(name));
    return src ? '<span class="cs-av" style="background:' + c + '"><img src="' + esc(src) + '" alt="" loading="lazy" onerror="this.parentNode.textContent=\'' + i + '\'"></span>'
               : '<span class="cs-av" style="background:' + c + '">' + i + '</span>'; }
  getJSON('/member-photos/us.json').then(function(j){ PH = (j && j.photos) || {}; if (last) last(); }).catch(function(){});
  function inRegion(cd){ var r = REG[lyr]; return !r.length || r.indexOf(cd.slice(0, 2)) >= 0; }
  function codes(){ return Object.keys(SEATS).filter(inRegion); }
  function panel(h){ document.getElementById('cs-panel').innerHTML = h; }
  function n(x){ return x == null ? '' : x.toLocaleString('en-US'); }

  function totals(){
    var el = document.getElementById('cs-tot'), t = {}, pc = {};
    codes().forEach(function(k){ var s = SEATS[k]; if (s.del) return; t[s.pt] = (t[s.pt] || 0) + 1; pc[s.pt] = s.c; });
    var rows = Object.keys(t).map(function(p){ return [p, pc[p], t[p]]; }).sort(function(a, b){ return (a[0] === 'Vacant') - (b[0] === 'Vacant') || b[2] - a[2]; });
    var total = rows.reduce(function(a, r){ return a + r[2]; }, 0);
    var rings = Math.max(4, Math.round(Math.sqrt(total / 3.2))), R0 = 40, R1 = 118, radii = [], seats = [], cols = [];
    for (var r = 0; r < rings; r++) radii.push(R0 + (R1 - R0) * r / (rings - 1));
    var circ = radii.reduce(function(a, x){ return a + x; }, 0), placed = 0;
    radii.forEach(function(rad, k){ var m = k === rings - 1 ? total - placed : Math.round(total * rad / circ); placed += m;
      for (var i = 0; i < m; i++) seats.push([Math.PI * (1 - (m === 1 ? .5 : i / (m - 1))), rad]); });
    seats.sort(function(a, b){ return b[0] - a[0]; });
    rows.forEach(function(x){ for (var i = 0; i < x[2]; i++) cols.push(x[1]); });
    var dot = Math.max(1.6, Math.min(5, 82 / Math.sqrt(Math.max(total, 1))));
    var svg = '<svg viewBox="-125 -125 250 130" class="cs-hemi" role="img" aria-label="' + total + ' districts by party">' + seats.map(function(x, i){
      return '<circle cx="' + (x[1] * Math.cos(x[0])).toFixed(1) + '" cy="' + (-x[1] * Math.sin(x[0])).toFixed(1) + '" r="' + dot + '" fill="' + cols[i] + '"/>'; }).join('') +
      '<text x="0" y="-6" text-anchor="middle" font-size="22" font-weight="900" fill="#20242a">' + total + '</text></svg>';
    el.innerHTML = '<div class="cs-hemiw">' + svg + '<div style="display:grid;gap:.45rem"><div class="h"><b>' + total + ' districts' + (lyr === 'all' ? '' : ' in the ' + esc(D.regionNames[lyr])) + (t.Vacant ? ' · ' + (total - t.Vacant) + ' Representatives' : '') + '</b><span>' +
      (lyr === 'all' ? (Math.floor(total / 2) + 1) + ' for a majority · the sitting House, from the Clerk\'s roll; the six delegates are not counted' : 'the sitting Representatives, from the Clerk\'s roll') + '</span></div>' +
      '<div class="cs-chips">' + rows.map(function(r){ return '<span><i style="background:' + r[1] + '"></i>' + esc(r[0]) + ' <b>' + r[2] + '</b></span>'; }).join('') + '</div></div></div>';
  }

  function panelSeat(cd){
    var s = SEATS[cd]; if (!s) return;
    var top = s.top, lead = top.length > 1 ? (top[0][2] - top[1][2]).toFixed(1) : null;
    var h = '<div><h3>' + esc(s.n) + '</h3><span class="cs-mu">' + esc(s.sn) + (s.del ? ' · non-voting' : '') + '</span></div>';
    if (s.mp) h += '<div class="cs-who">' + face(PH[s.pid], s.mp, s.c) + '<span><b>' + esc(s.mp) + '</b><br><small class="cs-mu">' + esc(s.pt) + (s.sw ? ' · sworn in ' + esc(new Date(s.sw).toLocaleDateString('en-GB', {day:'numeric', month:'short', year:'numeric'})) : '') + '</small></span><span></span></div>';
    else h += '<span class="cs-mu">Vacant' + (s.pred ? ': ' + esc(s.cause || ('last held by ' + s.pred)) : '') + '</span>';
    if (s.since) h += '<span class="cs-mu">This number held by the same party since ' + esc(s.since) + (s.since === s.first ? ' (our records begin then)' : '') + '</span>';
    if (top.length) {
      h += '<div class="cs-lvl">' + esc(s.lab) + ' <small>(the district of this number then)</small></div><div class="cs-bar2">' + top.map(function(t){ return '<i title="' + esc(t[1]) + ' ' + t[2] + '%" style="width:' + t[2] + '%;background:' + t[0] + '"></i>'; }).join('') + '<i style="flex:1;background:#EEF1F6"></i></div>';
      h += top.slice(0, 3).map(function(t){ return '<div class="cs-rp"><i style="background:' + t[0] + '"></i><span style="display:flex;justify-content:space-between;gap:.4rem"><span>' + esc(t[1]) + ' <small class="cs-mu">' + esc(t[3]) + '</small></span><b>' + t[2] + '%</b></span></div>'; }).join('');
    }
    if (s.maj != null) h += '<span class="cs-mu">Margin <b style="color:#20242a">' + n(s.maj) + '</b>' + (lead ? ' (' + lead + ' points)' : '') + '</span>';
    if (s.strip.length > 1) h += '<div class="cs-lvl">Party of the last ' + s.strip.length + ' members for this number</div><div class="cs-hist">' + s.strip.map(function(x){ return '<i title="' + esc(x[0]) + '" style="background:' + x[1] + '"></i>'; }).join('') + '</div>' +
      '<span class="cs-mu" style="display:flex;justify-content:space-between;font-size:.7rem"><span>' + esc(s.strip[0][0]) + '</span><span>' + esc(s.strip[s.strip.length - 1][0]) + '</span></span>';
    h += '<div class="cs-btns"><a href="/us/constituencies/' + s.s + '.html">District page →</a></div>';
    panel(h); last = function(){ panelSeat(cd); };
  }

  function draw(){
    totals(); table();
    if (!map || !G) return;
    if (layer) map.removeLayer(layer);
    var seen = {}, leg = document.getElementById('cs-leg');
    layer = L.geoJSON(G, {style:function(f){ var s = SEATS[f.properties.cd] || {}, on = inRegion(f.properties.cd);
        return {color:'#fff', weight:.5, fillColor:!on ? '#E3E7EC' : mode === 'party' ? (s.c || '#ccc') : majCol(s.maj), fillOpacity:on ? .88 : .6}; },
      onEachFeature:function(f, l){ var s = SEATS[f.properties.cd]; if (!s) return; l.bindTooltip(esc(s.sn) + (s.mp ? ' · ' + esc(s.mp) : ' · vacant'));
        l.on('click', function(){ panelSeat(f.properties.cd); }); }}).addTo(map);
    // all: the lower 48 (Alaska, Hawaii and the territories are a pan away, or under West)
    if (lyr === 'all') map.fitBounds([[24.5, -125], [49.5, -66.9]]);
    else { var shown = L.geoJSON({type:'FeatureCollection', features:G.features.filter(function(f){ return inRegion(f.properties.cd); })});
      if (shown.getLayers().length) map.fitBounds(shown.getBounds().pad(.02)); }
    if (mode === 'maj') { leg.innerHTML = '<span><i style="background:#B80000"></i>under 5,000</span><span><i style="background:#F28B82"></i>5,000–20,000</span><span><i style="background:#FAD2CF"></i>20,000–50,000</span><span><i style="background:#E8F0FE;border:1px solid #ccd"></i>50,000+</span><span class="cs-mu">the latest FEC result we hold, on the lines then</span>'; return; }
    codes().forEach(function(k){ seen[SEATS[k].pt] = SEATS[k].c; });
    leg.innerHTML = Object.keys(seen).sort().map(function(p){ return '<span><i style="background:' + seen[p] + '"></i>' + esc(p) + '</span>'; }).join('');
  }
  function goSeat(cd){
    if (!inRegion(cd)) { lyr = 'all'; [].forEach.call(document.querySelectorAll('#cs-tabs button'), function(x){ x.classList.toggle('on', x.dataset.l === 'all'); }); draw(); }
    if (map && G) { var fs = G.features.filter(function(x){ return x.properties.cd === cd; }); if (fs.length) map.fitBounds(L.geoJSON(fs).getBounds().pad(1.5)); }
    panelSeat(cd);
  }

  var q = document.getElementById('cs-q'), body = document.getElementById('cs-body'), cnt = document.getElementById('cs-n'), sort = 'maj', dir = 1;
  function table(){
    var qq = norm(q.value);
    var rows = codes().map(function(k){ var s = SEATS[k]; return {cd:k, seat:s.sn, mp:s.mp || '', party:s.pt, maj:s.maj, pv:s.pv, s:s}; })
      .filter(function(r){ return !qq || norm(r.seat + ' ' + r.s.n + ' ' + r.mp + ' ' + r.party + ' ' + r.pv).indexOf(qq) >= 0; });
    rows.sort(function(a, b){ var x = a[sort], y = b[sort]; return (x == null) - (y == null) || (x > y ? 1 : x < y ? -1 : 0) * dir; });
    body.innerHTML = '<table class="cs"><thead><tr><th data-s="seat">District</th><th data-s="mp">Representative</th><th data-s="party">Party</th><th data-s="maj" class="n">Latest margin</th><th data-s="pv">State</th></tr></thead><tbody>' + rows.map(function(r){
        return '<tr><td><a href="/us/constituencies/' + r.s.s + '.html">' + esc(r.seat) + '</a></td><td>' + esc(r.mp) + '</td><td><i class="cs-sw" style="background:' + r.s.c + '"></i>' + esc(r.party) +
          '</td><td class="n' + (r.maj != null && r.maj < 5000 ? ' mg' : '') + '">' + n(r.maj) + '</td><td>' + esc(r.pv) + '</td></tr>'; }).join('') + '</tbody></table>';
    cnt.textContent = rows.length + ' districts';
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
      if (norm(s.n + ' ' + s.sn).indexOf(qq) >= 0) picks.push({cd:k, t:s.n, sub:s.sn + ' · ' + (s.mp || 'vacant') + ' · ' + s.pt, rank:norm(s.n).indexOf(qq) === 0 ? 0 : 1});
      else if (s.mp && norm(s.mp).indexOf(qq) >= 0) picks.push({cd:k, t:s.mp, sub:'Representative for ' + s.n, rank:2}); });
    picks.sort(function(a, b){ return a.rank - b.rank || (a.t > b.t ? 1 : -1); }); picks = picks.slice(0, 8);
    sug.innerHTML = picks.map(function(p, i){ return '<button type="button" data-i="' + i + '"><b>' + esc(p.t) + '</b><small>' + esc(p.sub) + '</small></button>'; }).join('') ||
      '<div class="cs-mu" style="padding:.5rem .7rem">No district or Representative matches</div>';
    sug.hidden = false;
  }
  function choose(p){ if (!p) return; sug.hidden = true; goSeat(p.cd); document.querySelector('.cs-mapwrap').scrollIntoView({behavior:'smooth', block:'start'}); }
  sug.addEventListener('mousedown', function(ev){ var b = ev.target.closest('button'); if (b) { ev.preventDefault(); choose(picks[+b.dataset.i]); } });
  q.addEventListener('keydown', function(ev){ if (ev.key === 'Enter') { ev.preventDefault(); choose(picks[0]); } if (ev.key === 'Escape') sug.hidden = true; });
  q.addEventListener('blur', function(){ setTimeout(function(){ sug.hidden = true; }, 150); });
  q.addEventListener('input', function(){ suggest(); table(); });

  draw();
  if (!window.L) { document.getElementById('cs-map').innerHTML = '<p class="cs-note" style="padding:1rem">The map could not load.</p>'; return; }
  map = L.map('cs-map', {zoomSnap:.25}).setView([38, -96], 4);
  map.attributionControl.setPrefix('').addAttribution('Boundaries: U.S. Census Bureau (public domain)');
  getJSON('/geo/us-cd.geojson').then(function(j){ G = j; draw();
    var first = Object.keys(SEATS).sort(function(a, b){ return (SEATS[a].maj == null) - (SEATS[b].maj == null) || SEATS[a].maj - SEATS[b].maj; })[0];
    if (first) panelSeat(first); });
})();
"""

MINI_JS = r"""
  if (!window.L || !document.getElementById('sp-mini')) return;
  var mini = L.map('sp-mini', {zoomControl:false, attributionControl:false, dragging:false, scrollWheelZoom:false, doubleClickZoom:false, boxZoom:false, keyboard:false});
  getJSON('/geo/us-cd.geojson').then(function(g){
    L.geoJSON(g, {filter:function(f){ return f.properties.cd !== CD; }, style:{color:'#fff', weight:.6, fillColor:'#C9CED6', fillOpacity:1}}).addTo(mini);
    var me = L.geoJSON(g.features.filter(function(f){ return f.properties.cd === CD; }), {style:{color:'#20242a', weight:2, fillColor:'#2F6FE0', fillOpacity:.55}}).addTo(mini);
    if (me.getLayers().length) { mini.invalidateSize(); mini.fitBounds(me.getBounds().pad(1.2)); }
  });
})();
"""


def seat_js():
    """The UK seat page's chart (src/constituencies.SEAT_JS) with the US's own small map."""
    chart, marker = uk.SEAT_JS.split("\n  // where it is", 1)[0], "toLocaleString('en-GB')"
    return chart.replace(marker, "toLocaleString('en-US')") + "\n" + MINI_JS


def _head(title):
    return uk._head(title).replace('lang="en-GB"', 'lang="en-US"')


def index_page(seats, built, cycles):
    from src import brand
    data = {"seats": seats, "regions": {k: list(v) for k, _n, v in REGIONS}, "regionNames": {k: n for k, n, _v in REGIONS}}
    tabs = "".join('<button data-l="{0}"{1}>{2}</button>'.format(k, ' class="on"' if k == "all" else "", e(n)) for k, n, _v in REGIONS)
    held = ", ".join(cycles) if cycles else "none yet"
    return (_head("Constituencies · United States · CitizenGO staff") +
            brand.header("United States · House of Representatives", "Constituencies") +
            '<div class="cs-bar"><div class="cs-seg" id="cs-tabs">' + tabs + '</div>'
            '<div class="cs-seg" id="cs-mode"><button data-c="party" class="on">Party</button><button data-c="maj">Margin</button></div>'
            '<span class="cs-qw"><input id="cs-q" type="search" placeholder="District, state or Representative" aria-label="District, state or Representative" autocomplete="off"><span class="cs-sug" id="cs-sug" hidden></span></span>'
            '<span class="cs-note" id="cs-n"></span></div>'
            '<div class="cs-tot" id="cs-tot"></div>'
            '<div class="cs-mapwrap"><div><div id="cs-map"></div><div class="cs-leg" id="cs-leg"></div></div><div class="cs-panel" id="cs-panel"><h3>Click a district</h3><span class="cs-mu">Its Representative and its results.</span></div></div>'
            '<div class="cs-wrap" id="cs-body"></div>'
            '<p class="cs-foot">The 435 districts of the 119th Congress, as the Census Bureau drew them in 2024, and the six delegates\' '
            'areas (the District of Columbia, Puerto Rico, American Samoa, Guam, the Northern Mariana Islands and the Virgin Islands). '
            'Representatives: the House Clerk\'s roll. Results and margins: the FEC\'s Federal Elections for the general elections we hold ('
            + e(held) + '); the FEC has not yet published its 2024 House results as a spreadsheet, so the latest margin is from the district '
            'of the same number at the last election held, on the lines in force then: a state may redraw its districts after a census '
            'and, in some states, between censuses, so an older result or member for a number may be for different ground. '
            'Margins under 5,000 votes in red. ' + e(CREDIT) + ' Photos: the member photos of Congress (public domain, GPO). '
            'Built ' + e(built) + '.</p>'
            "<script>" + uk.COMMON_JS + "window.CS = " + uk._data(data) + ";" + INDEX_JS + "</script></body></html>")


def _results_table(rows, fc):
    t = '<table class="cs"><tr><th></th><th>Candidate</th><th>Party</th><th class="n">Votes</th><th class="n">%</th></tr>'
    for r in rows:
        t += '<tr{0}><td><i class="cs-sw" style="background:{1}"></i></td><td>{2}{3}</td><td>{4}</td><td class="n">{5}</td><td class="n">{6}</td></tr>'.format(
            ' class="won"' if r["won"] else "", fc.get(family(r["p"]), OTHER), e(r["cand"]),
            ' <small class="cs-mu">(incumbent)</small>' if r.get("inc") else "", e(us_parties.name(r["p"]) or r["p"] or ""),
            "{0:,}".format(r["v"]) if r["v"] is not None else e(r.get("note") or ""), "{0:.1f}".format(r["s"]) if r["s"] is not None else "")
    w = next((r for r in rows if r["won"]), None)
    second = next((r for r in rows if r is not w and r["v"]), None)
    if w and w["v"] and second:
        t += '<tr class="sum"><td></td><td colspan="2">Margin</td><td class="n">{0:,}</td><td class="n">{1:.1f}</td></tr>'.format(
            w["v"] - second["v"], 100.0 * (w["v"] - second["v"]) / w["to"] if w["to"] else 0)
    if rows and rows[0]["to"]:
        t += '<tr class="sum"><td></td><td colspan="2">Votes cast</td><td class="n">{0:,}</td><td></td></tr>'.format(rows[0]["to"])
    return t + '</table><span class="cs-note">Source: <a href="{0}">the FEC, Federal Elections {1}</a> (House results by state). {2}</span>'.format(
        e(rows[0]["url"] or "#"), e((rows[0].get("day") or "")[:4]), "" if w else "The FEC marks no winner for this contest.")


def seat_page(cd, s, by, runs, built):
    from src import brand
    fc = colours()
    glance = [("State", s["pv"]), ("District", s["sn"] + (" (non-voting)" if s["del"] else ""))]
    if s.get("mp"):
        glance.append(("Representative", "{0} ({1}){2}".format(s["mp"], s["pt"], ", sworn in " + uk_day(s["sw"]) if s.get("sw") else "")))
    if s.get("since"):
        glance.append(("This number held by", "{0} since {1}{2}".format(s["pt"], s["since"], " (our records begin then)" if s["since"] == s["first"] else "")))
    if s.get("maj") is not None and s.get("lab"):
        glance.append(("Latest margin", "{0:,} votes, {1} (on the lines then)".format(s["maj"], s["lab"])))
    if runs:
        glance.append(("On record", "{0} member{1} for this number since {2}".format(
            len({r[4] for r in runs}), "" if len({r[4] for r in runs}) == 1 else "s", runs[0][0][:4])))
    glance_html = '<table class="sp-kv">' + "".join("<tr><td>{0}</td><td>{1}</td></tr>".format(e(k), e(v)) for k, v in glance) + "</table>"
    if s.get("mp"):
        who = ('<div class="cs-who"><span class="cs-av" id="sp-face" data-pid="{0}" style="background:{1}">{2}</span><span><b>{3}</b><br>'
               '<small class="cs-mu">{4}</small></span></div>').format(e(s["pid"]), e(s["c"]), e(uk._ini(s["mp"])), e(s["mp"]), e(s["pt"]))
    else:
        who = '<p class="cs-note">Vacant on the Clerk\'s roll{0}.</p>'.format(": " + e(s["cause"]) if s.get("cause") else
                                                                               "; last held by " + e(s["pred"]) if s.get("pred") else "")
    if by:
        parts = []
        for k in sorted(by, reverse=True):
            won = [x for x in by[k] if x["won"]]
            summary = "<b>{0} general election</b> · {1}".format(
                e(k), "{0} <span class=\"cs-mu\">({1})</span>".format(e(won[0]["cand"]), e(us_parties.name(won[0]["p"]) or won[0]["p"] or ""))
                if won else '<span class="cs-mu">no winner marked</span>')
            parts.append('<details class="sp-el"{0}><summary>{1}</summary><div class="sp-tw">{2}</div></details>'.format(
                " open" if k == max(by) else "", summary, _results_table(by[k], fc)))
        results = ("<h3>Election results</h3><p class=\"cs-note\">For the district of this number at each election, on the lines "
                   "in force then.</p>" + "".join(parts))
    else:
        results = '<h3>Election results</h3><p class="cs-note">No FEC result stored for this number yet.</p>'
    if runs:
        rows = "".join('<tr><td>{0}</td><td><b>{1}</b></td><td><i class="cs-sw" style="background:{2}"></i>{3}</td></tr>'.format(
            e("{0}–{1}".format(r[0][:4], (r[1] or "")[:4] if r[1] and (r[1] or "") < built_iso(built) else "")), e(r[2]),
            e(colour(r[3])), e(us_parties.name(r[3]) or r[3] or "")) for r in reversed(runs))
        mps = ('<div class="sp-tw" style="max-height:28rem;overflow:auto"><table class="cs"><tr><th>Served</th><th>Representative</th>'
               '<th>Party</th></tr>' + rows + '</table></div><span class="cs-note">Every House term served for this district number, '
               'from congress-legislators. The number is not the place: each redistricting (after every census, and in some states '
               'between) moved its lines, and at-large members are listed under 00 whatever the state\'s districts were.</span>')
    else:
        mps = '<p class="cs-note">No terms stored for this number yet.</p>'
    chart = story(by) if by else {"el": []}
    chart_card = ""
    if len(chart["el"]) > 1:
        chart_card = ('<div class="sp-card"><h3>Vote share since {0} <span class="cs-seg" id="sp-pick"><button data-k="A" class="on">Lines</button>'
                      '<button data-k="C">Margin</button><button data-k="T">Table</button></span></h3><div class="sp-chart" id="sp-chart"></div>'
                      '<div class="cs-leg" id="sp-leg"></div><span class="cs-note">General elections from the FEC\'s Federal Elections. '
                      'Each point is the district of this number at that election: the lines drawn after the 2010 census to 2020, '
                      'after the 2020 census from 2022 (some states have redrawn since), so a change may be the map\'s, not the '
                      'voters\'. A candidate on several party lines (New York, Connecticut) is counted once, under the major party. '
                      'The larger point is the winner.</span></div>').format(e(chart["el"][0]))
    body = (brand.header("District · " + e(s["pv"]), e(s["n"])) + chart_card +
            '<div class="sp-row3"><div class="sp-card"><h3>At a glance</h3>{0}</div><div class="sp-card"><h3>Where it is</h3><div id="sp-mini"></div></div>'
            '<div class="sp-card"><h3>Who represents it</h3>{1}</div></div>'
            '<div class="sp-two"><div class="sp-card">{2}</div><div class="sp-card"><h3>Members for this number</h3>{3}</div></div>'
            '<p class="cs-foot"><a href="/us/constituencies.html">← All districts</a> · {4} Built {5}.</p>').format(
        glance_html, who, results, mps, e(CREDIT), e(built))
    sp = {"chart": chart if len(chart["el"]) > 1 else {"el": []}, "cd": cd, "la": None}
    face = ("getJSON('/member-photos/us.json').then(function(j){ var f = document.getElementById('sp-face'); var src = f && j && j.photos && j.photos[f.dataset.pid];"
            " if (src) f.innerHTML = '<img src=\"' + esc(src) + '\" alt=\"\">'; }).catch(function(){});")
    return (_head(e(s["n"]) + " · United States · Constituencies") + body + "<script>" + uk.COMMON_JS + face + "window.SP = " +
            uk._data(sp) + ";" + seat_js() + "</script></body></html>")


def uk_day(iso):
    try:
        return datetime.date.fromisoformat(str(iso)[:10]).strftime("%-d %B %Y")
    except ValueError:
        return str(iso)


def built_iso(built):
    """The build day as ISO from the footer's '29 October 2026' (a term ending after it is still running)."""
    try:
        return datetime.datetime.strptime(built, "%d %B %Y").date().isoformat()
    except ValueError:
        return "9999"


def write(site_dir, code, conn, today=None):
    """The index, a page per district and the served boundary file; [] for any edition but the US's."""
    if code != "us" or conn is None:
        return []
    from src import brand, home_page
    feats = features()
    if not feats and not roll(conn):
        return []
    today = today or datetime.date.today()
    built = today.strftime("%-d %B %Y") if hasattr(today, "strftime") else str(today)
    res, runs = results(conn), spans(conn)
    seats = seats_data(conn, feats, res, runs, today if hasattr(today, "isoformat") else None)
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
    cycles = sorted({k for by in res.values() for k in by})
    path = os.path.join(base, "constituencies.html")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(brand.inject(index_page(seats, built, cycles)), "us/constituencies.html"))
    written.append(path)
    for cd, s in seats.items():
        rel = "us/constituencies/{0}.html".format(s["s"])
        with open(os.path.join(site_dir, rel), "w", encoding="utf-8") as handle:
            handle.write(home_page.wrap(brand.inject(seat_page(cd, s, res.get(cd, {}), runs.get(cd, []), built)), rel))
        written.append(os.path.join(site_dir, rel))
    return written
