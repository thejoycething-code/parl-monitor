"""Constituencies for the Australia federal edition (29 October 2026): a map of
every House of Representatives division with its member, and a page per
division with its results history, built like Canada's (src/ca_constituencies.py,
#514) and the UK's (src/constituencies.py) from their parts: the same styles,
the hemicycle of seats, the side panel, the sortable table, the seat page's
vote-share chart and results by decade.

    write(site_dir, code, conn, today=None) -> [paths]     (Australia only; [] for any other edition)

  /au/constituencies.html             the index: state tabs (all Australia and each
                                      state and territory), Party or Majority
                                      colouring, the House by party, the map and its
                                      panel, the table
  /au/constituencies/<slug>.html      a page per division
  /geo/au-fed.geojson                 the 150 divisions (tools/fetch_boundaries.py --au)

Sources, all read from the store and data/geo, nothing fetched here:
au_seat_results (tools/pull_au_seat_results.py: the AEC Tally Room's results,
first preferences and the two-candidate-preferred count, 2004-2025, and the
by-elections since 2005), au_members (the sitting member: current = 1, house
'house', joined to a division by its electorate's name), au_elections's
polling days where the Elections page's collector has stored them (else a
by-election is labelled by its year), and the member photo pack
(/member-photos/au.json; initials without one).

SAME-NAME HISTORY. A division's record is every result under its name: the
AEC redraws boundaries between elections (and renamed Batman, Denison,
McMillan, Murray, Wakefield ... in 2018-2019), so an older result is the
division of that name on the boundaries of its day, never a notional result
on today's lines. The page says so. The South Australian, Tasmanian and ACT
redistributions determined in October 2026 apply from the next general
election: the map is the boundaries of the 2025 election and says so.

The AEC's results are Creative Commons Attribution 4.0
(www.aec.gov.au/footer/Copyright.htm); the pages credit them.
"""

from __future__ import annotations

import datetime
import json
import os
import re
import shutil

from src import constituencies as uk

e = uk.e
GEO_NAME = "au-fed"
STATES = (("all", "All Australia"), ("NSW", "New South Wales"), ("VIC", "Victoria"), ("QLD", "Queensland"),
          ("WA", "Western Australia"), ("SA", "South Australia"), ("TAS", "Tasmania"),
          ("ACT", "Australian Capital Territory"), ("NT", "Northern Territory"))
STATE_NAMES = dict(STATES)
GENERAL_2025 = "2025"
LICENCE = "Results and boundaries: © Commonwealth of Australia (Australian Electoral Commission), CC BY 4.0."
REDISTRIBUTED = ("SA", "TAS", "ACT")
REDISTRIBUTION = ("The AEC determined new boundaries for South Australia, Tasmania and the Australian Capital Territory "
                  "in October 2026; they apply from the next general election and are not drawn here.")
OTHER = "#BFC4CA"
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
# The chart's groups, by src/au_parties.canonical name, and their colours (src/au_parties.py).
FAMILIES = ("Australian Labor Party", "Liberal Party", "Liberal National Party", "National Party", "Country Liberal Party",
            "Australian Greens", "Pauline Hanson's One Nation Party", "Independent", "Others")


def _parties():
    from src import au_parties
    return au_parties


def family(party):
    full = _parties().canonical(party)
    if full.lower().startswith("independent"):
        return "Independent"
    return full if full in FAMILIES else "Others"


def colours():
    p = _parties()
    return {f: (p.info(f)[0] if f != "Others" else OTHER) for f in FAMILIES}


def colour(party):
    return colours().get(family(party), OTHER)


def short(party):
    return _parties().info(party)[1] if party else ""


def fold(name):
    return " ".join(re.sub(r"[^a-z0-9]+", " ", (name or "").lower().replace("’", "'")).split())


def slug(name):
    return uk.slug(name)


# -- data ------------------------------------------------------------------------

def features():
    try:
        with open(os.path.join(uk.GEO, GEO_NAME + ".geojson"), encoding="utf-8") as handle:
            return json.load(handle)["features"]
    except (OSError, ValueError, KeyError):
        return []


def _dates(conn):
    """{event_id: polling day} from au_elections (the Elections page's store), where it is."""
    try:
        return dict(conn.execute("SELECT event_id, poll_date FROM au_elections WHERE poll_date IS NOT NULL").fetchall())
    except Exception:                                       # noqa: BLE001 - the Elections collector not merged or run
        return {}


def label(kind, year, day):
    """'2025' for a general election, 'May 2026 by-election' (or '2008 by-election' undated)."""
    if kind == "ge":
        return str(year)
    if day:
        return "{0} {1} by-election".format(MONTHS[int(day[5:7]) - 1], day[:4])
    return "{0} by-election".format(year)


def history(conn):
    """{division slug: {label: [row, ...] by position}}, keyed on the name at each election."""
    out = {}
    try:
        cur = conn.execute("SELECT event_id, kind, year, seat, state, position, candidate, party, votes, share, swing, "
                           "elected, tcp_votes, tcp_share, majority, total_votes, source, url "
                           "FROM au_seat_results ORDER BY year, event_id, seat, position")
    except Exception:                                       # noqa: BLE001 - not pulled yet
        return out
    days = _dates(conn)
    for (eid, kind, year, seat, state, pos, cand, party, votes, share, swing, won, tcp, tcps, maj, tot,
         src, url) in cur.fetchall():
        lab = label(kind, year, days.get(eid))
        out.setdefault(slug(seat), {}).setdefault(lab, []).append(
            {"cand": cand, "p": party, "v": votes, "s": share, "ch": swing, "pos": pos, "won": won, "tcp": tcp,
             "tcps": tcps, "mj": maj, "to": tot, "src": src, "url": url, "day": days.get(eid), "seat": seat,
             "st": state, "kind": kind})
    return out


def sitting(conn):
    """[(person_id, name, party, electorate)] of the sitting House."""
    try:
        return conn.execute("SELECT person_id, name, party, electorate FROM au_members WHERE current = 1 "
                            "AND house = 'house' ORDER BY name").fetchall()
    except Exception:                                       # noqa: BLE001
        return []


def join_members(members, names):
    """{division slug: member row} by the electorate's name; a name two members share is not joined."""
    index = {}
    for row in members:
        index.setdefault(fold(row[3]), []).append(row)
    out = {}
    for cd, name in names.items():
        hits = index.get(fold(name)) or []
        if len(hits) == 1:
            out[cd] = hits[0]
    return out


def ladder_of(hist):
    labels = {k for by in hist.values() for k in by if uk.is_general(k)}
    return {k: i for i, k in enumerate(sorted(labels, key=uk.order_key))}


def story(by, ladder=None):
    """The chart's series, winners, runs held by one party and the strip, for one division."""
    fc = colours()
    every = sorted(by, key=uk.order_key)
    gens = sorted((k for k in by if uk.is_general(k)), key=uk.order_key)
    elections = []
    for lab in uk.unbroken(gens, ladder or {}):
        if sum(1 for r in by[lab] if r["won"]) != 1 or not any(r["v"] for r in by[lab]):
            break
        elections.insert(0, lab)
    series, winners, names, majs = {}, {}, {}, {}
    for lab in elections:
        rows = by[lab]
        fam = {}
        for r in rows:
            fam[family(r["p"])] = round(fam.get(family(r["p"]), 0) + (r["s"] or 0), 1)
        series[lab] = fam
        w = next(r for r in rows if r["won"])
        winners[lab] = family(w["p"])
        names[lab] = w["cand"]
        tcp_tot = sum(r["tcp"] or 0 for r in rows)
        majs[lab] = [w["mj"], round(100.0 * w["mj"] / tcp_tot, 1) if w["mj"] and tcp_tot else None]
    shown = [f for f in fc if any(series[x].get(f, 0) >= 5 for x in elections)]
    runs = []
    for lab in reversed(every):
        won = [r for r in by[lab] if r["won"]] or by[lab][:1]
        f = family(won[0]["p"])
        if runs and runs[-1][0] == f:
            runs[-1][1] = lab
        else:
            runs.append([f, lab, lab, won[0]["p"]])
    strip = [[x, fc.get(family((next((r for r in by[x] if r["won"]), by[x][0]))["p"]), OTHER)] for x in every[-10:]]
    return {"every": every, "chart": {"el": elections, "fam": shown, "col": {f: fc[f] for f in shown}, "sh": series,
                                      "win": winners, "wname": names, "maj": majs},
            "runs": runs, "strip": strip}


def seats_data(conn, feats=None, hist=None, ladder=None):
    """{division slug: the map's and panel's facts} for every division in the boundary
    file (or, without it, every division of the 2025 election)."""
    feats = features() if feats is None else feats
    hist = history(conn) if hist is None else hist
    lad = ladder_of(hist) if ladder is None else ladder
    names = {f["properties"]["cd"]: f["properties"]["n"] for f in feats}
    for cd, by in hist.items():
        if GENERAL_2025 in by and cd not in names:
            names[cd] = by[GENERAL_2025][0]["seat"]
    mps = join_members(sitting(conn), names)
    out = {}
    for cd in sorted(names):
        by = hist.get(cd, {})
        st = story(by, lad) if by else None
        latest = st["every"][-1] if st and st["every"] else GENERAL_2025
        rl = by.get(latest, [])
        state = (by.get(GENERAL_2025) or rl or [{}])[0].get("st") or ""
        win = next((r for r in rl if r["won"]), rl[0] if rl else {})
        top = [[colour(x["p"]), x["p"] or "Other", x["s"], x["cand"]] for x in rl[:4] if x["s"] is not None]
        mp = mps.get(cd)
        party = mp[2] if mp else None          # a division with no sitting member in the roster is Vacant
        prev = [k for k in (st["every"] if st else []) if uk.is_general(k)]
        g_now, g_before = (by.get(prev[-1]) if prev else None), (by.get(prev[-2]) if len(prev) > 1 else None)
        f_now = family(next((r for r in g_now if r["won"]), g_now[0])["p"]) if g_now else None
        f_before = family(next((r for r in g_before if r["won"]), g_before[0])["p"]) if g_before else None
        out[cd] = {"n": names[cd], "s": cd, "st": state, "pv": STATE_NAMES.get(state, state),
                   "mp": mp[1] if mp else None, "pid": str(mp[0]) if mp else None,
                   "pt": party or "Vacant", "c": colour(party) if party else "#C9CED6",
                   "maj": win.get("mj"), "ts": win.get("tcps"), "tv": win.get("to"),
                   "top": top, "strip": st["strip"] if st else [], "lab": uk.title_of(latest) if rl else "2025 general election",
                   "since": st["runs"][0][1] if st and st["runs"] else None, "first": st["every"][0] if st and st["every"] else None,
                   "gain": f_before if f_now and f_before and f_now != f_before and prev[-1] == GENERAL_2025 else None,
                   "by": [win.get("day"), latest] if latest and "by-election" in latest else None,
                   "won": win.get("cand"), "redist": state in REDISTRIBUTED}
    return out


# -- pages -------------------------------------------------------------------------

INDEX_JS = r"""
(function(){
  var D = window.CS, SEATS = D.seats, map, layer, lyr = 'all', mode = 'party', G = null, PH = {}, last = null;
  function norm(s){ return String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, ''); }
  function majCol(m){ return m == null ? '#ccc' : m < 2000 ? '#B80000' : m < 6000 ? '#F28B82' : m < 12000 ? '#FAD2CF' : '#E8F0FE'; }
  function ini(n){ return String(n || '').split(' ').filter(Boolean).map(function(w){ return w[0]; }).slice(0, 2).join(''); }
  function face(src, name, c){ var i = esc(ini(name));
    return src ? '<span class="cs-av" style="background:' + c + '"><img src="' + esc(src) + '" alt="" loading="lazy" onerror="this.parentNode.textContent=\'' + i + '\'"></span>'
               : '<span class="cs-av" style="background:' + c + '">' + i + '</span>'; }
  getJSON('/member-photos/au.json').then(function(j){ PH = (j && j.photos) || {}; if (last) last(); }).catch(function(){});
  function inRegion(cd){ return lyr === 'all' || (SEATS[cd] && SEATS[cd].st === lyr); }
  function codes(){ return Object.keys(SEATS).filter(inRegion); }
  function panel(h){ document.getElementById('cs-panel').innerHTML = h; }
  function n(x){ return x == null ? '' : x.toLocaleString('en-AU'); }

  function totals(){
    var el = document.getElementById('cs-tot'), t = {}, pc = {};
    codes().forEach(function(k){ var s = SEATS[k]; t[s.pt] = (t[s.pt] || 0) + 1; pc[s.pt] = s.c; });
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
    var svg = '<svg viewBox="-125 -125 250 130" class="cs-hemi" role="img" aria-label="' + total + ' divisions by party">' + seats.map(function(x, i){
      return '<circle cx="' + (x[1] * Math.cos(x[0])).toFixed(1) + '" cy="' + (-x[1] * Math.sin(x[0])).toFixed(1) + '" r="' + dot + '" fill="' + cols[i] + '"/>'; }).join('') +
      '<text x="0" y="-6" text-anchor="middle" font-size="22" font-weight="900" fill="#20242a">' + total + '</text></svg>';
    el.innerHTML = '<div class="cs-hemiw">' + svg + '<div style="display:grid;gap:.45rem"><div class="h"><b>' + total + ' divisions' + (lyr === 'all' ? '' : ' in ' + esc(D.stateNames[lyr])) + (t.Vacant ? ' · ' + (total - t.Vacant) + ' members' : '') + '</b><span>' +
      (lyr === 'all' ? (Math.floor(total / 2) + 1) + ' for a majority · the sitting House, from the members we keep' : 'the sitting members, from the members we keep') + '</span></div>' +
      '<div class="cs-chips">' + rows.map(function(r){ return '<span><i style="background:' + r[1] + '"></i>' + esc(r[0]) + ' <b>' + r[2] + '</b></span>'; }).join('') + '</div></div></div>';
  }

  function panelSeat(cd){
    var s = SEATS[cd]; if (!s) return;
    var top = s.top;
    var h = '<div><h3>' + esc(s.n) + '</h3><span class="cs-mu">' + esc(s.pv) + '</span></div>';
    if (s.mp) h += '<div class="cs-who">' + face(PH[s.pid], s.mp, s.c) + '<span><b>' + esc(s.mp) + '</b> MP<br><small class="cs-mu">' + esc(s.pt) + '</small></span><span></span></div>';
    else h += '<span class="cs-mu">No sitting member in the members we keep' + (s.won ? ' · last elected: <b style="color:#20242a">' + esc(s.won) + '</b>' : '') + '</span>';
    if (s.by) h += '<span><span class="cs-badge">' + esc(s.by[1]) + '</span></span>';
    else if (s.gain) h += '<span><span class="cs-badge">Gained from ' + esc(s.gain) + ' in 2025 (the division of this name in 2022)</span></span>';
    else if (s.since) h += '<span class="cs-mu">Held by the same party since ' + esc(s.since) + (s.since === s.first && s.first !== '2025' ? ' (our records begin then)' : '') + '</span>';
    if (top.length) {
      h += '<div class="cs-lvl">' + esc(s.lab) + ' · first preferences</div><div class="cs-bar2">' + top.map(function(t){ return '<i title="' + esc(t[1]) + ' ' + t[2] + '%" style="width:' + t[2] + '%;background:' + t[0] + '"></i>'; }).join('') + '<i style="flex:1;background:#EEF1F6"></i></div>';
      h += top.slice(0, 3).map(function(t){ return '<div class="cs-rp"><i style="background:' + t[0] + '"></i><span style="display:flex;justify-content:space-between;gap:.4rem"><span>' + esc(t[1]) + ' <small class="cs-mu">' + esc(t[3]) + '</small></span><b>' + t[2] + '%</b></span></div>'; }).join('');
    }
    if (s.maj != null) h += '<span class="cs-mu">Two-candidate-preferred margin <b style="color:#20242a">' + n(s.maj) + '</b>' + (s.ts ? ' (' + s.ts + '% to the winner)' : '') + '</span>';
    if (s.redist) h += '<span class="cs-mu">' + esc(D.redist) + '</span>';
    if (s.strip.length > 1) h += '<div class="cs-lvl">Who won, last ' + s.strip.length + ' elections</div><div class="cs-hist">' + s.strip.map(function(x){ return '<i title="' + esc(x[0]) + '" style="background:' + x[1] + '"></i>'; }).join('') + '</div>' +
      '<span class="cs-mu" style="display:flex;justify-content:space-between;font-size:.7rem"><span>' + esc(s.strip[0][0]) + '</span><span>' + esc(s.strip[s.strip.length - 1][0]) + '</span></span>';
    h += '<div class="cs-btns"><a href="/au/constituencies/' + s.s + '.html">Division page →</a></div>';
    panel(h); last = function(){ panelSeat(cd); };
  }

  function draw(){
    totals(); table();
    if (!map || !G) return;
    if (layer) map.removeLayer(layer);
    var seen = {}, leg = document.getElementById('cs-leg');
    layer = L.geoJSON(G, {style:function(f){ var s = SEATS[f.properties.cd] || {}, on = inRegion(f.properties.cd);
        return {color:'#fff', weight:.5, fillColor:!on ? '#E3E7EC' : mode === 'party' ? (s.c || '#ccc') : majCol(s.maj), fillOpacity:on ? .88 : .6}; },
      onEachFeature:function(f, l){ var s = SEATS[f.properties.cd]; if (!s) return; l.bindTooltip(esc(s.n) + (s.mp ? ' · ' + esc(s.mp) : ''));
        l.on('click', function(){ panelSeat(f.properties.cd); }); }}).addTo(map);
    // all Australia: the mainland and Tasmania, not the external territories some divisions carry
    if (lyr === 'all') map.fitBounds([[-44, 112], [-10, 154]]);
    else { var shown = L.geoJSON({type:'FeatureCollection', features:G.features.filter(function(f){ return inRegion(f.properties.cd); })});
      if (shown.getLayers().length) map.fitBounds(lyr === 'ACT' ? [[-35.95, 148.75], [-35.1, 149.4]] : lyr === 'NSW' ? [[-37.6, 141], [-28.1, 153.7]] : lyr === 'WA' ? [[-35.2, 112.8], [-13.6, 129.1]] : lyr === 'NT' ? [[-26.1, 128.9], [-10.9, 138.1]] : shown.getBounds().pad(.02)); }
    if (mode === 'maj') { leg.innerHTML = '<span><i style="background:#B80000"></i>under 2,000</span><span><i style="background:#F28B82"></i>2,000–6,000</span><span><i style="background:#FAD2CF"></i>6,000–12,000</span><span><i style="background:#E8F0FE;border:1px solid #ccd"></i>12,000+</span>'; return; }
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
    var rows = codes().map(function(k){ var s = SEATS[k]; return {cd:k, seat:s.n, mp:s.mp || '', party:s.pt, maj:s.maj, ts:s.ts, pv:s.st, s:s}; })
      .filter(function(r){ return !qq || norm(r.seat + ' ' + r.mp + ' ' + r.party + ' ' + r.s.pv).indexOf(qq) >= 0; });
    rows.sort(function(a, b){ var x = a[sort], y = b[sort]; return (x == null) - (y == null) || (x > y ? 1 : x < y ? -1 : 0) * dir; });
    body.innerHTML = '<table class="cs"><thead><tr><th data-s="seat">Division</th><th data-s="mp">Member</th><th data-s="party">Party</th><th data-s="maj" class="n">TCP margin</th><th data-s="ts" class="n">Winner\'s TCP</th><th data-s="pv">State</th></tr></thead><tbody>' + rows.map(function(r){
        return '<tr><td><a href="/au/constituencies/' + r.s.s + '.html">' + esc(r.seat) + '</a></td><td>' + esc(r.mp) + '</td><td><i class="cs-sw" style="background:' + r.s.c + '"></i>' + esc(r.party) +
          '</td><td class="n' + (r.maj != null && r.maj < 2000 ? ' mg' : '') + '">' + n(r.maj) + '</td><td class="n">' + (r.ts ? r.ts.toFixed(1) + '%' : '') + '</td><td>' + esc(r.pv) + '</td></tr>'; }).join('') + '</tbody></table>';
    cnt.textContent = rows.length + ' divisions';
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
      if (norm(s.n).indexOf(qq) >= 0) picks.push({cd:k, t:s.n, sub:'Division · ' + (s.mp || 'no sitting member') + ' · ' + s.pt, rank:norm(s.n).indexOf(qq) === 0 ? 0 : 1});
      else if (s.mp && norm(s.mp).indexOf(qq) >= 0) picks.push({cd:k, t:s.mp, sub:'Member for ' + s.n, rank:2}); });
    picks.sort(function(a, b){ return a.rank - b.rank || (a.t > b.t ? 1 : -1); }); picks = picks.slice(0, 8);
    sug.innerHTML = picks.map(function(p, i){ return '<button type="button" data-i="' + i + '"><b>' + esc(p.t) + '</b><small>' + esc(p.sub) + '</small></button>'; }).join('') ||
      '<div class="cs-mu" style="padding:.5rem .7rem">No division or member matches</div>';
    sug.hidden = false;
  }
  function choose(p){ if (!p) return; sug.hidden = true; goSeat(p.cd); document.querySelector('.cs-mapwrap').scrollIntoView({behavior:'smooth', block:'start'}); }
  sug.addEventListener('mousedown', function(ev){ var b = ev.target.closest('button'); if (b) { ev.preventDefault(); choose(picks[+b.dataset.i]); } });
  q.addEventListener('keydown', function(ev){ if (ev.key === 'Enter') { ev.preventDefault(); choose(picks[0]); } if (ev.key === 'Escape') sug.hidden = true; });
  q.addEventListener('blur', function(){ setTimeout(function(){ sug.hidden = true; }, 150); });
  q.addEventListener('input', function(){ suggest(); table(); });

  draw();
  if (!window.L) { document.getElementById('cs-map').innerHTML = '<p class="cs-note" style="padding:1rem">The map could not load.</p>'; return; }
  map = L.map('cs-map', {zoomSnap:.25}).setView([-27, 134], 3.75);
  map.attributionControl.setPrefix('').addAttribution('Boundaries: Australian Electoral Commission (CC BY 4.0)');
  getJSON('/geo/au-fed.geojson').then(function(j){ G = j; draw();
    var first = Object.keys(SEATS).sort(function(a, b){ return (SEATS[a].maj == null) - (SEATS[b].maj == null) || SEATS[a].maj - SEATS[b].maj; })[0];
    if (first) panelSeat(first); });
})();
"""

MINI_JS = r"""
  if (!window.L || !document.getElementById('sp-mini')) return;
  var mini = L.map('sp-mini', {zoomControl:false, attributionControl:false, dragging:false, scrollWheelZoom:false, doubleClickZoom:false, boxZoom:false, keyboard:false});
  getJSON('/geo/au-fed.geojson').then(function(g){
    L.geoJSON(g, {filter:function(f){ return f.properties.cd !== CD; }, style:{color:'#fff', weight:.6, fillColor:'#C9CED6', fillOpacity:1}}).addTo(mini);
    var mine = g.features.filter(function(f){ return f.properties.cd === CD; });
    var me = L.geoJSON(mine, {style:{color:'#20242a', weight:2, fillColor:'#2F6FE0', fillOpacity:.55}}).addTo(mini);
    if (me.getLayers().length) { mini.invalidateSize();
      // the division's own label point and its mainland part, not an island territory far off (Norfolk, Christmas Island)
      var p = mine[0].properties, b = me.getBounds();
      if (b.getEast() - b.getWest() > 12) b = L.latLngBounds([[p.y - 2, p.x - 2], [p.y + 2, p.x + 2]]);
      mini.fitBounds(b.pad(1.2)); }
  });
})();
"""


def seat_js():
    """The UK seat page's chart (src/constituencies.SEAT_JS) with Australia's own small map."""
    chart, marker = uk.SEAT_JS.split("\n  // where it is", 1)[0], "toLocaleString('en-GB')"
    return chart.replace(marker, "toLocaleString('en-AU')") + "\n" + MINI_JS


def _head(title):
    return uk._head(title).replace('lang="en-GB"', 'lang="en-AU"')


def index_page(seats, built):
    from src import brand
    data = {"seats": seats, "stateNames": STATE_NAMES, "redist": REDISTRIBUTION}
    present = {s["st"] for s in seats.values()}
    tabs = "".join('<button data-l="{0}"{1}>{2}</button>'.format(k, ' class="on"' if k == "all" else "", e(k if k != "all" else n))
                   for k, n in STATES if k == "all" or k in present)
    return (_head("Constituencies · Australia · CitizenGO staff") +
            brand.header("Australia · House of Representatives", "Constituencies") +
            '<div class="cs-bar"><div class="cs-seg" id="cs-tabs">' + tabs + '</div>'
            '<div class="cs-seg" id="cs-mode"><button data-c="party" class="on">Party</button><button data-c="maj">Margin</button></div>'
            '<span class="cs-qw"><input id="cs-q" type="search" placeholder="Division or member" aria-label="Division or member" autocomplete="off"><span class="cs-sug" id="cs-sug" hidden></span></span>'
            '<span class="cs-note" id="cs-n"></span></div>'
            '<div class="cs-tot" id="cs-tot"></div>'
            '<div class="cs-mapwrap"><div><div id="cs-map"></div><div class="cs-leg" id="cs-leg"></div></div><div class="cs-panel" id="cs-panel"><h3>Click a division</h3><span class="cs-mu">Its member and its results.</span></div></div>'
            '<div class="cs-wrap" id="cs-body"></div>'
            '<p class="cs-foot">The 150 divisions (electorates) of the House of Representatives on the boundaries of the 3 May 2025 general election. '
            + e(REDISTRIBUTION) + ' Members: the sitting House, from the members we keep (OpenAustralia\'s data). Margins: the two-candidate-preferred '
            'count at the latest election in each division (the 2025 general election, or a by-election since); under 2,000 in red. Results: the AEC\'s '
            'Tally Room, first preferences and the two-candidate-preferred count, from 2004. A division\'s history is every result under its name, on '
            'the boundaries of the day: the AEC redraws boundaries between elections, so an older result is not a result on today\'s lines. '
            + e(LICENCE) + ' Photos: credited on the <a href="/photo-credits.html">photo credits</a> page, or initials. Built ' + e(built) + '.</p>'
            "<script>" + uk.COMMON_JS + "window.CS = " + uk._data(data) + ";" + INDEX_JS + "</script></body></html>")


def _results_table(rows, fc):
    t = ('<table class="cs"><tr><th></th><th>Candidate</th><th>Party</th><th class="n">First pref.</th><th class="n">%</th>'
         '<th class="n">±</th><th class="n">TCP</th></tr>')
    for r in rows:
        t += ('<tr{0}><td><i class="cs-sw" style="background:{1}"></i></td><td>{2}</td><td>{3}</td><td class="n">{4}</td>'
              '<td class="n">{5}</td><td class="n">{6}</td><td class="n">{7}</td></tr>').format(
            ' class="won"' if r["won"] else "", fc.get(family(r["p"]), OTHER), e(r["cand"]), e(r["p"] or ""),
            "{0:,}".format(r["v"]) if r["v"] is not None else "", "{0:.1f}".format(r["s"]) if r["s"] is not None else "",
            "{0:+.1f}".format(r["ch"]) if r["ch"] is not None else "",
            "{0:.1f}%".format(r["tcps"]) if r["tcps"] is not None else "")
    w = next((r for r in rows if r["won"]), rows[0])
    if w["mj"] is not None:
        t += '<tr class="sum"><td></td><td colspan="2">Two-candidate-preferred margin</td><td class="n">{0:,}</td><td colspan="3"></td></tr>'.format(w["mj"])
    if w["to"]:
        t += '<tr class="sum"><td></td><td colspan="2">Formal first preferences</td><td class="n">{0:,}</td><td colspan="3"></td></tr>'.format(w["to"])
    note = ""
    if w.get("src") == "aec-tcp-polling-places":
        note = " · the AEC's by-election download gives who was elected and the party, not the full count"
    return t + '</table><span class="cs-note">Source: <a href="{0}">the AEC Tally Room</a>{1}</span>'.format(e(w["url"] or "#"), note)


def seat_page(cd, s, by, built, ladder=None):
    from src import brand
    fc = colours()
    st = story(by, ladder) if by else None
    every = st["every"] if st else []
    glance = [("State or territory", s["pv"])]
    if s.get("tv"):
        glance.append(("Formal first preferences", "{0:,} ({1})".format(s["tv"], s["lab"].replace(" general election", ""))))
    if s.get("maj") is not None:
        over = " over " + s["top"][1][1] if len(s["top"]) > 1 else ""
        glance.append(("TCP margin", "{0:,} votes{1}{2}".format(s["maj"], " ({0:.1f}% to the winner)".format(s["ts"]) if s.get("ts") else "", "")))
    if st and st["runs"]:
        runs = st["runs"]
        held = "{0} since {1}".format(runs[0][3], runs[0][1])
        if runs[0][1] == every[0] and every[0] != "2025":
            held += " (our records begin then)"
        if len(runs) > 1:
            held += "; " + uk.span(runs[1])
        glance.append(("Held by", held))
    if every:
        gens = [k for k in every if uk.is_general(k)]
        byes = len(every) - len(gens)
        rec = "the 2025 general election only" if gens == ["2025"] else "{0} general elections since {1}".format(len(gens), gens[0]) if gens else ""
        if byes:
            rec += " and {0} by-election{1}".format(byes, "" if byes == 1 else "s")
        glance.append(("On record", rec + ", under this name"))
    if s.get("redist"):
        glance.append(("Boundaries", REDISTRIBUTION))
    glance_html = '<table class="sp-kv">' + "".join("<tr><td>{0}</td><td>{1}</td></tr>".format(e(k), e(v)) for k, v in glance) + "</table>"
    if s.get("mp"):
        who = ('<div class="cs-who"><span class="cs-av" id="sp-face" data-pid="{0}" style="background:{1}">{2}</span><span><b>{3}</b> MP<br>'
               '<small class="cs-mu">{4}</small></span></div>').format(e(s["pid"]), e(s["c"]), e(uk._ini(s["mp"])), e(s["mp"]), e(s["pt"]))
    else:
        who = '<p class="cs-note">No sitting member for this division in the members we keep{0}.</p>'.format(
            "; the last elected was " + e(s["won"]) if s.get("won") else "")
    results, mps = "", ""
    if by:
        order = sorted(by, key=uk.order_key, reverse=True)
        winners = {k: family((next((r for r in by[k] if r["won"]), by[k][0]))["p"]) for k in by}
        parts, decade = [], None
        for k in order:
            nxt = next((x for x in order if uk.order_key(x) < uk.order_key(k)), None)
            won = [x for x in by[k] if x["won"]] or by[k][:1]
            gain = nxt and winners[k] != winners[nxt]
            summary = "<b>{0}</b> · {1} <span class=\"cs-mu\">({2})</span>{3}".format(
                e(uk.title_of(k)), e(" and ".join(x["cand"] for x in won)), e(won[0]["p"] or ""),
                ' <span class="sp-gain">gain</span>' if gain else "")
            dec = "{0}0s".format(re.search(r"\d{4}", k).group(0)[:3])
            if dec != decade:
                parts.append('<div class="cs-lvl" style="margin-top:.6rem">Elections in the {0}</div>'.format(dec))
                decade = dec
            parts.append('<details class="sp-el"{0}><summary>{1}</summary><div class="sp-tw">{2}</div></details>'.format(
                " open" if k == order[0] else "", summary, _results_table(by[k], fc)))
        results = "<h3>Election results</h3>" + "".join(parts)
        held = []
        for k in every:
            w = next((x for x in by[k] if x["won"]), by[k][0])
            if not held or held[-1][1] != w["cand"]:
                held.append([uk.title_of(k).replace(" general election", ""), w["cand"], w["p"]])
        mps = '<div class="sp-tw"><table class="cs"><tr><th>Elected</th><th>Member</th><th>Party</th></tr>' + "".join(
            '<tr><td>{0}</td><td><b>{1}</b></td><td><i class="cs-sw" style="background:{2}"></i>{3}</td></tr>'.format(
                e(k), e(n), fc.get(family(p), OTHER), e(p or "")) for k, n, p in reversed(held)) + "</table></div>"
    else:
        results = '<h3>Election results</h3><p class="cs-note">No results stored for this division yet.</p>'
    chart = st["chart"] if st else {"el": []}
    chart_card = ""
    if len(chart["el"]) > 1:
        chart_card = ('<div class="sp-card"><h3>First-preference share since {0} <span class="cs-seg" id="sp-pick"><button data-k="A" class="on">Lines</button>'
                      '<button data-k="C">Margin</button><button data-k="T">Table</button></span></h3><div class="sp-chart" id="sp-chart"></div>'
                      '<div class="cs-leg" id="sp-leg"></div><span class="cs-note">Our chart of general elections: the AEC\'s first preferences from 2004, '
                      'for the division of this name on the boundaries of each election (the AEC redraws them between elections; no result here is '
                      'notional). The margin is the two-candidate-preferred lead. The Liberal National Party of Queensland is shown as itself. The larger '
                      'point is the winner. By-elections are in the results below.</span></div>').format(e(chart["el"][0]))
    body = (brand.header("Division · " + e(s["pv"]), e(s["n"])) + chart_card +
            '<div class="sp-row3"><div class="sp-card"><h3>At a glance</h3>{0}</div><div class="sp-card"><h3>Where it is</h3><div id="sp-mini"></div></div>'
            '<div class="sp-card"><h3>Who represents it</h3>{1}</div></div>'
            '<div class="sp-two"><div class="sp-card">{2}</div><div class="sp-card"><h3>Members elected</h3>{3}</div></div>'
            '<p class="cs-foot"><a href="/au/constituencies.html">← All divisions</a> · Results: the AEC Tally Room, matched to this division by '
            'its name. Boundaries: the AEC (the 2025 election\'s). {4} Built {5}.</p>').format(
        glance_html, who, results, mps or '<p class="cs-note">No results stored yet.</p>', e(LICENCE), e(built))
    sp = {"chart": chart if len(chart["el"]) > 1 else {"el": []}, "cd": cd, "la": None}
    face = ("getJSON('/member-photos/au.json').then(function(j){ var f = document.getElementById('sp-face'); var src = f && j && j.photos && j.photos[f.dataset.pid];"
            " if (src) f.innerHTML = '<img src=\"' + esc(src) + '\" alt=\"\">'; }).catch(function(){});")
    return (_head(e(s["n"]) + " · Australia · Constituencies") + body + "<script>" + uk.COMMON_JS + face + "window.SP = " + uk._data(sp) + ";" +
            seat_js() + "</script></body></html>")


def write(site_dir, code, conn, today=None):
    """The index, a page per division and the served boundary file; [] for any edition but Australia's."""
    if code != "au" or conn is None:
        return []
    from src import brand, home_page
    feats = features()
    hist = history(conn)
    if not hist:
        return []
    today = today or datetime.date.today()
    built = today.strftime("%-d %B %Y") if hasattr(today, "strftime") else str(today)
    lad = ladder_of(hist)
    seats = seats_data(conn, feats, hist, lad)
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
        handle.write(home_page.wrap(brand.inject(index_page(seats, built)), "au/constituencies.html"))
    written.append(path)
    for cd, s in seats.items():
        rel = "au/constituencies/{0}.html".format(s["s"])
        with open(os.path.join(site_dir, rel), "w", encoding="utf-8") as handle:
            handle.write(home_page.wrap(brand.inject(seat_page(cd, s, hist.get(cd, {}), built, lad)), rel))
        written.append(os.path.join(site_dir, rel))
    return written
