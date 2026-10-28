"""Constituencies for the Canada federal edition (28 October 2026): a map of
every House of Commons riding with its MP, and a page per riding with its
results history, built like the UK's (src/constituencies.py) and from its
parts: the same styles, the hemicycle of seats, the side panel, the
sortable table, the seat page's vote-share chart and results by decade.

    write(site_dir, code, conn, today=None) -> [paths]     (Canada only; [] for any other edition)

  /ca/constituencies.html             the index: region tabs (all Canada, the Atlantic,
                                      Quebec, Ontario, the Prairies, Alberta, British
                                      Columbia, the North), Party or Majority colouring,
                                      the House by party, the map and its panel, the table
  /ca/constituencies/<slug>.html      a page per riding
  /geo/ca-fed.geojson                 the 343 districts (tools/fetch_boundaries.py --ca)

Sources, all read from the store and data/geo, nothing fetched here:
ca_seat_results (tools/pull_ca_seat_results.py: Elections Canada's official
results, keyed on the 2023 district number), ca_members (the sitting MP:
`sitting` = 1, joined to a district by its name and province, today's or the
one it had at the 2025 election), profiles/ca/ (an MP's profile page where
there is one) and the member photo pack (/member-photos/ca.json; initials
without one). Elections Canada's data is Open Government Licence - Canada;
the page says so.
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
ROOT = uk.ROOT
GEO_NAME = "ca-fed"
PROVINCES = {"10": "Newfoundland and Labrador", "11": "Prince Edward Island", "12": "Nova Scotia",
             "13": "New Brunswick", "24": "Quebec", "35": "Ontario", "46": "Manitoba", "47": "Saskatchewan",
             "48": "Alberta", "59": "British Columbia", "60": "Yukon", "61": "Northwest Territories", "62": "Nunavut"}
REGIONS = (("all", "All Canada", ()), ("atl", "Atlantic", ("10", "11", "12", "13")), ("qc", "Quebec", ("24",)),
           ("on", "Ontario", ("35",)), ("pr", "Prairies", ("46", "47")), ("ab", "Alberta", ("48",)),
           ("bc", "British Columbia", ("59",)), ("no", "North", ("60", "61", "62")))
GENERAL_2025 = "2025"
NOTIONAL = "2021 notional"
LICENCE = "Contains information licensed under the Open Government Licence – Canada."
WIKIPEDIA = "wikipedia"
WIKI_CREDIT = "Results before 2004: Wikipedia, CC BY-SA 4.0."
OTHER, IND = "#BFC4CA", "#6E7378"
SHORT = {"Conservative": "CPC", "Liberal": "LPC", "NDP": "NDP", "Bloc Québécois": "BQ", "Green Party": "GPC",
         "People's Party": "PPC", "Independent": "Ind"}


def colours():
    """The House's parties as the Canada 5CA sheets colour them (src/ca_5ca_issues.py)."""
    try:
        from src import ca_5ca_issues
        out = {k: v[2] for k, v in ca_5ca_issues.PARTY_NAMES["commons"].items()}
    except Exception:                                       # noqa: BLE001
        out = {"Conservative": "#1A4782", "Liberal": "#D71920", "NDP": "#F37021", "Bloc Québécois": "#33B2CC",
               "Green Party": "#3D9B35"}
    out.update({"People's Party": "#4E2A84", "Reform / Alliance": "#3CB371", "Social Credit": "#90C060",
                "Independent": IND, "Others": OTHER})
    return out


def family(party):
    """The chart's groups: the House's parties, Independent, and everyone else."""
    p = party or ""
    low = p.lower()
    if low.startswith("independent") or low == "no affiliation":
        return "Independent"
    if "green" in low:
        return "Green Party"
    if low.startswith("ndp") or "new democratic" in low or low == "ccf" or "co-operative commonwealth" in low:
        return "NDP"                        # the CCF before 1961
    if low.startswith("reform") or "alliance" in low and "canadian" in low:
        return "Reform / Alliance"
    if "social credit" in low or "créditiste" in low or "creditiste" in low:
        return "Social Credit"
    if low.startswith("bloc"):
        return "Bloc Québécois"
    if low.startswith("people's party"):
        return "People's Party"
    if low.startswith("liberal"):
        return "Liberal"
    if low.startswith("conservative") or low.startswith("progressive conservative") or low.startswith("liberal-conservative") \
            or low in ("pc", "unionist"):
        return "Conservative"               # the Progressive Conservatives and the historical Conservatives
    return "Others"


def colour(party):
    return colours().get(family(party), OTHER)


def fold(name):
    s = (name or "").split("/")[0].replace("--", " ").replace("’", "'")
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch)).casefold()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s).split())


def slug(name):
    """'Abitibi—Témiscamingue' -> 'abitibi-temiscamingue' (accents folded, not dropped)."""
    s = unicodedata.normalize("NFKD", name or "")
    return uk.slug("".join(ch for ch in s if not unicodedata.combining(ch)))


def province_code(name):
    n = fold(name)
    return next((k for k, v in PROVINCES.items() if fold(v) == n), None)


# -- data ------------------------------------------------------------------------

def features():
    try:
        with open(os.path.join(uk.GEO, GEO_NAME + ".geojson"), encoding="utf-8") as handle:
            return json.load(handle)["features"]
    except (OSError, ValueError, KeyError):
        return []


def history(conn):
    """{2023 number: {election: [row, ...] by position}} in the UK page's row shape."""
    out = {}
    try:
        cur = conn.execute("SELECT current, election, poll_date, seat, candidate, party, votes, share, change, position, "
                           "elected, incumbent, electorate, turnout, majority, link, source, url "
                           "FROM ca_seat_results ORDER BY current, election, position")
    except Exception:                                       # noqa: BLE001 - not pulled yet
        return out
    for (c, el, day, seat, cand, party, votes, share, change, pos, won, inc, electorate, turnout, maj,
         link, src, url) in cur.fetchall():
        out.setdefault(c, {}).setdefault(el, []).append(
            {"cand": cand, "p": party, "v": votes, "s": share, "ch": change, "pos": pos, "won": won, "inc": inc,
             "el": electorate, "to": turnout, "mj": maj, "src": src, "url": url, "day": day, "seat": seat, "link": link})
    return out


def sitting(conn):
    """[(person_id, name, party, constituency, province)] of the sitting House."""
    try:
        return conn.execute("SELECT person_id, name, party, constituency, province FROM ca_members "
                            "WHERE sitting = 1 ORDER BY name").fetchall()
    except Exception:                                       # noqa: BLE001
        return []


def past_members(conn):
    """{(province prefix, folded riding): [(name, party, first_seen, last_seen, person_id)]} of members no longer sitting."""
    out = {}
    try:
        rows = conn.execute("SELECT person_id, name, party, constituency, province, first_seen, last_seen FROM ca_members "
                            "WHERE COALESCE(sitting, 0) = 0 AND constituency IS NOT NULL").fetchall()
    except Exception:                                       # noqa: BLE001
        return out
    for pid, name, party, seat, prov, first, last in rows:
        pc = province_code(prov)
        if pc:
            out.setdefault((pc, fold(seat)), []).append((name, party, first, last, pid))
    return out


def profiles(directory=None):
    """{person_id: '/ca/members/<file>.html'} for the profiles the edition publishes."""
    directory = directory or os.path.join(ROOT, "profiles", "ca")
    out = {}
    for path in glob.glob(os.path.join(directory, "*.md")):
        base = os.path.basename(path)[:-3]
        m = re.search(r"-(\d+)$", base)
        if m and base != "index":
            out[m.group(1)] = "/ca/members/{0}.html".format(base)
    return out


def names_by_code(feats, hist):
    """{2023 number: {folded names}}: today's English and French, and the 2025 results' own."""
    out = {}
    for f in feats:
        p = f["properties"]
        out.setdefault(p["cd"], set()).update(x for x in (fold(p.get("n")), fold(p.get("nf"))) if x)
    for code, by in hist.items():
        for r in by.get(GENERAL_2025, [])[:1]:
            out.setdefault(code, set()).add(fold(r["seat"]))
    return out


def join_members(members, names):
    """{2023 number: member row} by name within the province; a name two districts share is not joined."""
    index = {}
    for code, folded in names.items():
        for n in folded:
            index.setdefault((code[:2], n), set()).add(code)
    out = {}
    for row in members:
        pc = province_code(row[4])
        hits = index.get((pc, fold(row[3]))) or set()
        if len(hits) == 1:
            out.setdefault(next(iter(hits)), row)
    return out


HOLE = (2004, 2011)          # the general elections a store may not hold yet (read since 28 October 2026)


def _year(label):
    return int(re.search(r"\d{4}", label).group(0))


def chart_labels(by, ladder=None):
    """General elections for the chart, oldest first: the riding's unbroken
    run of single-member general elections back from 2025 (a gap in the
    ladder of every general election we hold, or a two-member result, ends
    it), with the 2021 notional result where the 2021 riding of its name is
    not on record."""
    gens = sorted((k for k in by if uk.is_general(k)), key=uk.order_key)
    if "2021" not in gens and NOTIONAL in by:
        gens = sorted(gens + [NOTIONAL], key=uk.order_key)
    ladder = dict(ladder or {})
    if NOTIONAL in gens:
        ladder[NOTIONAL] = ladder.get("2021", ladder.get(NOTIONAL))
    out = []
    for label in uk.unbroken(gens, ladder):
        if sum(1 for r in by[label] if r["won"]) != 1:
            break
        out.insert(0, label)
    return out


def ladder_of(hist):
    labels = {k for by in hist.values() for k in by if uk.is_general(k) or k == NOTIONAL}
    labels.discard(NOTIONAL)
    return {k: i for i, k in enumerate(sorted(labels, key=uk.order_key))}


def story(by, ladder=None):
    """The UK seat_story's shape: chart series, winners, runs held by one party, the strip."""
    fc = colours()
    every = sorted((k for k in by if k != NOTIONAL), key=uk.order_key)
    elections = chart_labels(by, ladder)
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
        winners[label] = family(w["p"])
        names[label] = w["cand"] if label != NOTIONAL else "notional, on today's lines"
        majs[label] = [w["mj"], round(100.0 * w["mj"] / w["to"], 1) if w["mj"] and w["to"] else None]
    shown = [f for f in fc if any(series[x].get(f, 0) >= 5 for x in elections)]
    runs = []
    oldest = next((k for k in elections if k != NOTIONAL), None) or (every[-1] if every else None)
    # Where the store does not hold the 2004-2011 general elections (HOLE: a
    # store from before they were read), a run never
    # crosses them, so "held since" claims nothing the record does not show.
    hole = bool(oldest) and _year(oldest) < HOLE[0] and any(_year(k) > HOLE[1] for k in elections) \
        and not any(HOLE[0] <= _year(k) <= HOLE[1] for k in (ladder or {}))
    if hole:
        oldest = next(k for k in elections if _year(k) > HOLE[1])
    for label in reversed(every):
        if oldest is None or uk.order_key(label) < uk.order_key(oldest):
            break                           # a run is told back to the riding's unbroken single-member record only
        won = [r for r in by[label] if r["won"]] or by[label][:1]
        f = family(won[0]["p"])
        if runs and runs[-1][0] == f:
            runs[-1][1] = label
        else:
            runs.append([f, label, label, won[0]["p"]])
    strip = [[x, fc.get(family(by[x][0]["p"]), OTHER)] for x in every[-10:]]
    return {"every": every, "chart": {"el": elections, "fam": shown, "col": {f: fc[f] for f in shown}, "sh": series,
                                      "win": winners, "wname": names, "maj": majs},
            "runs": runs, "strip": strip, "hole": hole}


def seats_data(conn, feats=None, hist=None, prof=None, ladder=None):
    """{2023 number: the map's and panel's facts} for every district in the boundary file
    (or, without it, every district the 2025 results hold)."""
    feats = features() if feats is None else feats
    hist = history(conn) if hist is None else hist
    prof = profiles() if prof is None else prof
    names = names_by_code(feats, hist)
    lad = ladder_of(hist)
    mps = join_members(sitting(conn), names)
    fc = colours()
    by_code = {f["properties"]["cd"]: f["properties"] for f in feats}
    codes = sorted(set(by_code) | {c for c, by in hist.items() if GENERAL_2025 in by})
    out = {}
    for code in codes:
        p = by_code.get(code, {})
        by = hist.get(code, {})
        st = story(by, ladder if ladder is not None else lad) if by else None
        g25 = by.get(GENERAL_2025, [])
        name = p.get("n") or (g25[0]["seat"] if g25 else code)
        latest = st["every"][-1] if st and st["every"] else GENERAL_2025
        rl = by.get(latest, [])
        tot = sum(x["v"] or 0 for x in rl) or 1
        top = [[fc.get(family(x["p"]), OTHER), x["p"] or "Other", round(x["s"] if x["s"] is not None else 100.0 * (x["v"] or 0) / tot, 1),
                x["cand"]] for x in rl[:4]]
        mp = mps.get(code)
        winner = rl[0] if rl else None
        party = mp[2] if mp else None          # a riding with no sitting MP in the roster is Vacant, not its last winner's
        n21 = by.get(NOTIONAL, [])
        f21, f25 = (family(n21[0]["p"]) if n21 else None), (family(g25[0]["p"]) if g25 else None)
        win = rl[0] if rl else {}
        out[code] = {"n": name, "nf": p.get("nf") or "", "s": slug(name) + "-" + code, "pv": PROVINCES.get(code[:2], ""),
                     "mp": mp[1] if mp else None, "pid": str(mp[0]) if mp else None,
                     "prof": prof.get(str(mp[0])) if mp else None, "pt": party or "Vacant", "c": colour(party) if party else "#C9CED6",
                     "maj": win.get("mj"), "to": round(100.0 * win["to"] / win["el"]) if win.get("to") and win.get("el") else None,
                     "el": win.get("el"), "tv": win.get("to"),
                     "top": top, "strip": st["strip"] if st else [], "lab": uk.title_of(latest) if rl else "2025 general election",
                     "since": st["runs"][0][1] if st and st["runs"] else None, "first": st["every"][0] if st and st["every"] else None,
                     "hole": bool(st and st["hole"]),
                     "gain": f21 if f21 and f25 and f21 != f25 else None,
                     "by": [win.get("day"), latest] if latest and "by-election" in latest and (win.get("day") or "") >= "2025-04-28" else None,
                     "won": winner["cand"] if winner else None}
    return out


# -- pages -------------------------------------------------------------------------

INDEX_JS = r"""
(function(){
  var D = window.CS, SEATS = D.seats, REG = D.regions, map, layer, lyr = 'all', mode = 'party', G = null, PH = {}, last = null;
  function norm(s){ return String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, ''); }
  function majCol(m){ return m == null ? '#ccc' : m < 1000 ? '#B80000' : m < 5000 ? '#F28B82' : m < 10000 ? '#FAD2CF' : '#E8F0FE'; }
  function ini(n){ return String(n || '').split(' ').filter(Boolean).map(function(w){ return w[0]; }).slice(0, 2).join(''); }
  function face(src, name, c){ var i = esc(ini(name));
    return src ? '<span class="cs-av" style="background:' + c + '"><img src="' + esc(src) + '" alt="" loading="lazy" onerror="this.parentNode.textContent=\'' + i + '\'"></span>'
               : '<span class="cs-av" style="background:' + c + '">' + i + '</span>'; }
  getJSON('/member-photos/ca.json').then(function(j){ PH = (j && j.photos) || {}; if (last) last(); }).catch(function(){});
  function inRegion(cd){ var r = REG[lyr]; return !r.length || r.indexOf(cd.slice(0, 2)) >= 0; }
  function codes(){ return Object.keys(SEATS).filter(inRegion); }
  function panel(h){ document.getElementById('cs-panel').innerHTML = h; }
  function n(x){ return x == null ? '' : x.toLocaleString('en-CA'); }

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
    var svg = '<svg viewBox="-125 -125 250 130" class="cs-hemi" role="img" aria-label="' + total + ' ridings by party">' + seats.map(function(x, i){
      return '<circle cx="' + (x[1] * Math.cos(x[0])).toFixed(1) + '" cy="' + (-x[1] * Math.sin(x[0])).toFixed(1) + '" r="' + dot + '" fill="' + cols[i] + '"/>'; }).join('') +
      '<text x="0" y="-6" text-anchor="middle" font-size="22" font-weight="900" fill="#20242a">' + total + '</text></svg>';
    el.innerHTML = '<div class="cs-hemiw">' + svg + '<div style="display:grid;gap:.45rem"><div class="h"><b>' + total + ' ridings' + (lyr === 'all' ? '' : ' in ' + esc(D.regionNames[lyr])) + (t.Vacant ? ' · ' + (total - t.Vacant) + ' MPs' : '') + '</b><span>' +
      (lyr === 'all' ? (Math.floor(total / 2) + 1) + ' for a majority · the sitting House, from the House roster' : 'the sitting MPs, from the House roster') + '</span></div>' +
      '<div class="cs-chips">' + rows.map(function(r){ return '<span><i style="background:' + r[1] + '"></i>' + esc(r[0]) + ' <b>' + r[2] + '</b></span>'; }).join('') + '</div></div></div>';
  }

  function panelSeat(cd){
    var s = SEATS[cd]; if (!s) return;
    var top = s.top, lead = top.length > 1 ? (top[0][2] - top[1][2]).toFixed(1) : null;
    var h = '<div><h3>' + esc(s.n) + '</h3><span class="cs-mu">' + esc(s.pv) + (s.nf && s.nf !== s.n ? ' · ' + esc(s.nf) : '') + '</span></div>';
    if (s.mp) h += '<div class="cs-who">' + face(PH[s.pid], s.mp, s.c) + '<span>' + (s.prof ? '<a href="' + esc(s.prof) + '">' + esc(s.mp) + '</a>' : '<b>' + esc(s.mp) + '</b>') + ' MP<br><small class="cs-mu">' + esc(s.pt) + '</small></span><span></span></div>';
    else h += '<span class="cs-mu">No sitting MP in the House roster' + (s.won ? ' · last elected: <b style="color:#20242a">' + esc(s.won) + '</b>' : '') + '</span>';
    if (s.by) h += '<span><span class="cs-badge">By-election ' + esc(new Date(s.by[0]).toLocaleDateString('en-CA', {day:'numeric', month:'long', year:'numeric'})) + '</span></span>';
    else if (s.gain) h += '<span><span class="cs-badge">Gained from ' + esc(s.gain) + ' in 2025 (on the 2021 notional result)</span></span>';
    else if (s.since) h += '<span class="cs-mu">Held by the same party since ' + esc(s.since) + (s.hole && s.since === '2015' ? ' (2004–2011 not yet in our records)' : s.since === s.first && s.first !== '2025' ? ' (our records begin then)' : '') + '</span>';
    if (top.length) {
      h += '<div class="cs-lvl">' + esc(s.lab) + '</div><div class="cs-bar2">' + top.map(function(t){ return '<i title="' + esc(t[1]) + ' ' + t[2] + '%" style="width:' + t[2] + '%;background:' + t[0] + '"></i>'; }).join('') + '<i style="flex:1;background:#EEF1F6"></i></div>';
      h += top.slice(0, 3).map(function(t){ return '<div class="cs-rp"><i style="background:' + t[0] + '"></i><span style="display:flex;justify-content:space-between;gap:.4rem"><span>' + esc(t[1]) + ' <small class="cs-mu">' + esc(t[3]) + '</small></span><b>' + t[2] + '%</b></span></div>'; }).join('');
    }
    if (s.maj != null) h += '<span class="cs-mu">Majority <b style="color:#20242a">' + n(s.maj) + '</b>' + (lead ? ' (' + lead + ' points)' : '') + (s.to ? ' · turnout ' + s.to + '%' : '') + '</span>';
    if (s.strip.length > 1) h += '<div class="cs-lvl">Who won, last ' + s.strip.length + ' elections</div><div class="cs-hist">' + s.strip.map(function(x){ return '<i title="' + esc(x[0]) + '" style="background:' + x[1] + '"></i>'; }).join('') + '</div>' +
      '<span class="cs-mu" style="display:flex;justify-content:space-between;font-size:.7rem"><span>' + esc(s.strip[0][0]) + '</span><span>' + esc(s.strip[s.strip.length - 1][0]) + '</span></span>';
    h += '<div class="cs-btns"><a href="/ca/constituencies/' + s.s + '.html">Riding page →</a>' + (s.prof ? '<a href="' + esc(s.prof) + '">MP profile →</a>' : '') + '</div>';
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
    // all Canada: the provinces and the territories' south, not the Arctic seas Mercator swells
    if (lyr === 'all') map.fitBounds([[42, -140], [70, -52]]);
    else { var shown = L.geoJSON({type:'FeatureCollection', features:G.features.filter(function(f){ return inRegion(f.properties.cd); })});
      if (shown.getLayers().length) map.fitBounds(shown.getBounds().pad(.02)); }
    if (mode === 'maj') { leg.innerHTML = '<span><i style="background:#B80000"></i>under 1,000</span><span><i style="background:#F28B82"></i>1,000–5,000</span><span><i style="background:#FAD2CF"></i>5,000–10,000</span><span><i style="background:#E8F0FE;border:1px solid #ccd"></i>10,000+</span>'; return; }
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
    var rows = codes().map(function(k){ var s = SEATS[k]; return {cd:k, seat:s.n, mp:s.mp || '', party:s.pt, maj:s.maj, to:s.to, pv:s.pv, s:s}; })
      .filter(function(r){ return !qq || norm(r.seat + ' ' + r.s.nf + ' ' + r.mp + ' ' + r.party + ' ' + r.pv).indexOf(qq) >= 0; });
    rows.sort(function(a, b){ var x = a[sort], y = b[sort]; return (x == null) - (y == null) || (x > y ? 1 : x < y ? -1 : 0) * dir; });
    body.innerHTML = '<table class="cs"><thead><tr><th data-s="seat">Riding</th><th data-s="mp">MP</th><th data-s="party">Party</th><th data-s="maj" class="n">Majority</th><th data-s="to" class="n">Turnout</th><th data-s="pv">Province or territory</th></tr></thead><tbody>' + rows.map(function(r){
        return '<tr><td><a href="/ca/constituencies/' + r.s.s + '.html">' + esc(r.seat) + '</a></td><td>' + (r.s.prof ? '<a href="' + esc(r.s.prof) + '">' + esc(r.mp) + '</a>' : esc(r.mp)) + '</td><td><i class="cs-sw" style="background:' + r.s.c + '"></i>' + esc(r.party) +
          '</td><td class="n' + (r.maj != null && r.maj < 1000 ? ' mg' : '') + '">' + n(r.maj) + '</td><td class="n">' + (r.to ? r.to + '%' : '') + '</td><td>' + esc(r.pv) + '</td></tr>'; }).join('') + '</tbody></table>';
    cnt.textContent = rows.length + ' ridings';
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
      if (norm(s.n + ' ' + s.nf).indexOf(qq) >= 0) picks.push({cd:k, t:s.n, sub:'Riding · ' + (s.mp || 'no sitting MP') + ' · ' + s.pt, rank:norm(s.n).indexOf(qq) === 0 ? 0 : 1});
      else if (s.mp && norm(s.mp).indexOf(qq) >= 0) picks.push({cd:k, t:s.mp, sub:'MP for ' + s.n, rank:2}); });
    picks.sort(function(a, b){ return a.rank - b.rank || (a.t > b.t ? 1 : -1); }); picks = picks.slice(0, 8);
    sug.innerHTML = picks.map(function(p, i){ return '<button type="button" data-i="' + i + '"><b>' + esc(p.t) + '</b><small>' + esc(p.sub) + '</small></button>'; }).join('') ||
      '<div class="cs-mu" style="padding:.5rem .7rem">No riding or MP matches</div>';
    sug.hidden = false;
  }
  function choose(p){ if (!p) return; sug.hidden = true; goSeat(p.cd); document.querySelector('.cs-mapwrap').scrollIntoView({behavior:'smooth', block:'start'}); }
  sug.addEventListener('mousedown', function(ev){ var b = ev.target.closest('button'); if (b) { ev.preventDefault(); choose(picks[+b.dataset.i]); } });
  q.addEventListener('keydown', function(ev){ if (ev.key === 'Enter') { ev.preventDefault(); choose(picks[0]); } if (ev.key === 'Escape') sug.hidden = true; });
  q.addEventListener('blur', function(){ setTimeout(function(){ sug.hidden = true; }, 150); });
  q.addEventListener('input', function(){ suggest(); table(); });

  draw();
  if (!window.L) { document.getElementById('cs-map').innerHTML = '<p class="cs-note" style="padding:1rem">The map could not load.</p>'; return; }
  map = L.map('cs-map', {zoomSnap:.25}).setView([56, -96], 3.5);
  map.attributionControl.setPrefix('').addAttribution('Boundaries: Elections Canada (OGL – Canada)');
  getJSON('/geo/ca-fed.geojson').then(function(j){ G = j; draw();
    var first = Object.keys(SEATS).sort(function(a, b){ return (SEATS[a].maj == null) - (SEATS[b].maj == null) || SEATS[a].maj - SEATS[b].maj; })[0];
    if (first) panelSeat(first); });
})();
"""

MINI_JS = r"""
  if (!window.L || !document.getElementById('sp-mini')) return;
  var mini = L.map('sp-mini', {zoomControl:false, attributionControl:false, dragging:false, scrollWheelZoom:false, doubleClickZoom:false, boxZoom:false, keyboard:false});
  getJSON('/geo/ca-fed.geojson').then(function(g){
    L.geoJSON(g, {filter:function(f){ return f.properties.cd !== CD; }, style:{color:'#fff', weight:.6, fillColor:'#C9CED6', fillOpacity:1}}).addTo(mini);
    var me = L.geoJSON(g.features.filter(function(f){ return f.properties.cd === CD; }), {style:{color:'#20242a', weight:2, fillColor:'#2F6FE0', fillOpacity:.55}}).addTo(mini);
    if (me.getLayers().length) { mini.invalidateSize(); mini.fitBounds(me.getBounds().pad(1.2)); }
  });
})();
"""


def seat_js():
    """The UK seat page's chart (src/constituencies.SEAT_JS) with Canada's own small map."""
    chart, marker = uk.SEAT_JS.split("\n  // where it is", 1)[0], "toLocaleString('en-GB')"
    return chart.replace(marker, "toLocaleString('en-CA')") + "\n" + MINI_JS


def _head(title):
    return uk._head(title).replace('lang="en-GB"', 'lang="en-CA"')


def index_page(seats, built, wiki=False):
    from src import brand
    region_codes = {k: list(v) for k, _n, v in REGIONS}
    data = {"seats": seats, "regions": region_codes, "regionNames": {k: n for k, n, _v in REGIONS}}
    tabs = "".join('<button data-l="{0}"{1}>{2}</button>'.format(k, ' class="on"' if k == "all" else "", e(n)) for k, n, _v in REGIONS)
    return (_head("Constituencies · Canada · CitizenGO staff") +
            brand.header("Canada · House of Commons", "Constituencies") +
            '<div class="cs-bar"><div class="cs-seg" id="cs-tabs">' + tabs + '</div>'
            '<div class="cs-seg" id="cs-mode"><button data-c="party" class="on">Party</button><button data-c="maj">Majority</button></div>'
            '<span class="cs-qw"><input id="cs-q" type="search" placeholder="Riding or MP" aria-label="Riding or MP" autocomplete="off"><span class="cs-sug" id="cs-sug" hidden></span></span>'
            '<span class="cs-note" id="cs-n"></span></div>'
            '<div class="cs-tot" id="cs-tot"></div>'
            '<div class="cs-mapwrap"><div><div id="cs-map"></div><div class="cs-leg" id="cs-leg"></div></div><div class="cs-panel" id="cs-panel"><h3>Click a riding</h3><span class="cs-mu">Its MP and its results.</span></div></div>'
            '<div class="cs-wrap" id="cs-body"></div>'
            '<p class="cs-foot">The 343 ridings (electoral districts) of the 2023 Representation Order, first used at the 28 April 2025 general election. '
            'MPs: the sitting House, from the House of Commons roster we keep. Majorities and turnout: the latest election in each riding (the 2025 general election, or a '
            'by-election since); majorities under 1,000 in red; turnout is valid votes as a share of electors. Results: Elections Canada\'s official voting results; '
            'the 2021 result on today\'s lines is Elections Canada\'s transposition of the vote. The districts reach out over the water, as Elections Canada draws them. '
            + (e(WIKI_CREDIT) + ' (from each riding\'s article, for the riding of its name). ' if wiki else '') +
            'Boundaries: Elections Canada, Federal Electoral Districts (2023). ' + e(LICENCE) +
            ' Photos: Wikimedia Commons, credited on the <a href="/photo-credits.html">photo credits</a> page. Built ' + e(built) + '.</p>'
            "<script>" + uk.COMMON_JS + "window.CS = " + uk._data(data) + ";" + INDEX_JS + "</script></body></html>")


def _results_table(rows, fc):
    t = '<table class="cs"><tr><th></th><th>Candidate</th><th>Party</th><th class="n">Votes</th><th class="n">%</th><th class="n">±</th></tr>'
    for r in rows:
        t += '<tr{0}><td><i class="cs-sw" style="background:{1}"></i></td><td>{2}{3}</td><td>{4}</td><td class="n">{5}</td><td class="n">{6}</td><td class="n">{7}</td></tr>'.format(
            ' class="won"' if r["won"] else "", fc.get(family(r["p"]), OTHER), e(r["cand"]),
            ' <small class="cs-mu">(sitting MP)</small>' if r.get("inc") else "", e(r["p"]),
            "{0:,}".format(r["v"]) if r["v"] is not None else "", "{0:.1f}".format(r["s"]) if r["s"] is not None else "",
            "{0:+.1f}".format(r["ch"]) if r["ch"] is not None else "")
    w = rows[0]
    if w["mj"] is not None and w["to"] and sum(1 for r in rows if r["won"]) == 1:
        t += '<tr class="sum"><td></td><td colspan="2">Majority</td><td class="n">{0:,}</td><td class="n">{1:.1f}</td><td></td></tr>'.format(
            w["mj"], 100.0 * w["mj"] / w["to"])
    if w["to"]:
        t += '<tr class="sum"><td></td><td colspan="2">Valid votes</td><td class="n">{0:,}</td><td class="n">{1}</td><td></td></tr>'.format(
            w["to"], "{0:.1f}".format(100.0 * w["to"] / w["el"]) if w["el"] else "")
    if w.get("src") == WIKIPEDIA:
        return t + ('</table><span class="cs-note">Source: <a href="{0}">Wikipedia</a> (CC BY-SA 4.0), the article on the riding of '
                    'this name</span>').format(e(w["url"] or "#"))
    order = "2003" if (w.get("day") or "9") < "2015-10-19" else "2013"
    how = {"same name": " · the riding of the same name on the {0} boundaries ({1})".format(order, e(w.get("seat") or "")),
           "transposition": " · Elections Canada's transposition of the 2021 vote to today's boundaries"}.get(w.get("link"), "")
    return t + '</table><span class="cs-note">Source: <a href="{0}">Elections Canada</a>{1}</span>'.format(e(w["url"] or "#"), how)


def seat_page(code, s, by, past, built, ladder=None):
    from src import brand
    fc = colours()
    st = story(by, ladder) if by else None
    every = st["every"] if st else []
    glance = [("Province or territory", s["pv"]), ("District number", code)]
    if s.get("nf") and s["nf"] != s["n"]:
        glance.append(("In French", s["nf"]))
    names = sorted({r["seat"] for k, rows in by.items() for r in rows[:1] if r.get("seat") and fold(r["seat"]) != fold(s["n"]) and k != NOTIONAL})
    if names:
        glance.append(("Also known as", ", ".join(names)))
    if s.get("el"):
        glance.append(("Electors", "{0:,} ({1})".format(s["el"], s["lab"].replace(" general election", ""))))
    if s.get("to"):
        glance.append(("Turnout", "{0}% of electors cast a valid vote".format(s["to"])))
    if s.get("maj") is not None:
        over = " over " + s["top"][1][1] if len(s["top"]) > 1 else ""
        pct = " ({0:.1f}%)".format(100.0 * s["maj"] / s["tv"]) if s.get("tv") else ""
        glance.append(("Majority", "{0:,} votes{1}{2}".format(s["maj"], pct, over)))
    if st and st["runs"]:
        runs = st["runs"]
        held = "{0} since {1}".format(runs[0][3], runs[0][1])
        if st["hole"] and runs[0][1] == "2015":
            held += " (the 2004–2011 elections are not yet in our records)"
        elif runs[0][1] == every[0] and every[0] != "2025":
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
        if NOTIONAL in by:
            rec += ", with the 2021 result on today's boundaries"
        glance.append(("On record", rec))
    glance_html = '<table class="sp-kv">' + "".join("<tr><td>{0}</td><td>{1}</td></tr>".format(e(k), e(v)) for k, v in glance) + "</table>"
    if s.get("mp"):
        name = '<a href="{0}">{1}</a>'.format(e(s["prof"]), e(s["mp"])) if s.get("prof") else "<b>{0}</b>".format(e(s["mp"]))
        who = ('<div class="cs-who"><span class="cs-av" id="sp-face" data-pid="{0}" style="background:{1}">{2}</span><span>{3} MP<br>'
               '<small class="cs-mu">{4}</small></span>{5}</div>').format(
            e(s["pid"]), e(s["c"]), e(uk._ini(s["mp"])), name, e(s["pt"]),
            '<a href="{0}">Profile →</a>'.format(e(s["prof"])) if s.get("prof") else "")
    else:
        who = '<p class="cs-note">No sitting MP for this riding in the House roster we keep{0}.</p>'.format(
            "; the last elected was " + e(s["won"]) if s.get("won") else "")
    if past:
        who += '<div class="cs-lvl">Earlier MPs for a riding of this name in our records</div>' + "".join(
            '<div class="cs-rp"><i style="background:{0}"></i><span>{1} <small class="cs-mu">{2}</small></span></div>'.format(
                e(colour(p)), e(n), e(p or ""))         # no dates: the roster's are when we first and last saw a row, not service
            for n, p, _first, _last, _pid in sorted(past, key=lambda x: x[0] or ""))
        who += '<span class="cs-note">From the House divisions and debates we hold, since 2010; not the House\'s own record of service.</span>'
    results, mps = "", ""
    if by:
        order = sorted(by, key=uk.order_key, reverse=True)
        real = [k for k in order if k != NOTIONAL]
        winners = {k: family(by[k][0]["p"]) for k in by}
        parts, decade = [], None
        for k in order:
            if k == NOTIONAL:
                summary = "<b>2021 notional</b> · the 2021 result on today's boundaries (Elections Canada's transposition)"
            else:
                nxt = next((x for x in real if uk.order_key(x) < uk.order_key(k)), None)
                if k == "2025" and NOTIONAL in by:
                    nxt = NOTIONAL
                won = [x for x in by[k] if x["won"]] or by[k][:1]
                gain = nxt and winners[k] != winners[nxt] and not (st and st["hole"] and _year(nxt) < HOLE[0] and _year(k) > HOLE[1])
                summary = "<b>{0}</b> · {1} <span class=\"cs-mu\">({2})</span>{3}".format(
                    e(uk.title_of(k)), e(" and ".join(x["cand"] for x in won)), e(won[0]["p"]),
                    ' <span class="sp-gain">gain</span>' if gain else "")
            dec = "{0}0s".format(re.search(r"\d{4}", k).group(0)[:3])
            if dec != decade:
                parts.append('<div class="cs-lvl" style="margin-top:.6rem">Elections in the {0}</div>'.format(dec))
                decade = dec
            parts.append('<details class="sp-el"{0}><summary>{1}</summary><div class="sp-tw">{2}</div></details>'.format(
                " open" if real and k == real[0] else "", summary, _results_table(by[k], fc)))
        results = "<h3>Election results</h3>" + "".join(parts)
        held, sitting_ = [], set()
        for k in every:
            won = [x for x in by[k] if x["won"]] or by[k][:1]
            for w in won:
                if w["cand"] not in sitting_:
                    held.append([uk.title_of(k).replace(" general election", ""), w["cand"], w["p"]])
            names_ = {w["cand"] for w in won}
            sitting_ = sitting_ | names_ if not uk.is_general(k) else names_
        mps = '<div class="sp-tw"><table class="cs"><tr><th>Elected</th><th>MP</th><th>Party</th></tr>' + "".join(
            '<tr><td>{0}</td><td><b>{1}</b></td><td><i class="cs-sw" style="background:{2}"></i>{3}</td></tr>'.format(
                e(k), e(n), fc.get(family(p), OTHER), e(p)) for k, n, p in reversed(held)) + "</table></div>"
    else:
        results = '<h3>Election results</h3><p class="cs-note">No results stored for this riding yet.</p>'
    chart = st["chart"] if st else {"el": []}
    wiki = any(r.get("src") == WIKIPEDIA for rows in by.values() for r in rows)
    chart_card = ""
    if len(chart["el"]) > 1:
        chart_card = ('<div class="sp-card"><h3>Vote share since {0} <span class="cs-seg" id="sp-pick"><button data-k="A" class="on">Lines</button>'
                      '<button data-k="C">Majority</button><button data-k="T">Table</button></span></h3><div class="sp-chart" id="sp-chart"></div>'
                      '<div class="cs-leg" id="sp-leg"></div><span class="cs-note">Our chart of general elections: Elections Canada\'s official results '
                      'from 2004{1}. Before 2025 the riding is the one of the same name (on the 2003 boundaries to 2011, the 2013 ones from 2015), or, where the name changed, the 2021 result transposed '
                      'to today\'s boundaries ("2021 notional"). Conservative includes the Progressive Conservatives and the historical Conservatives; '
                      'NDP includes the CCF; Reform / Alliance is the Reform Party and the Canadian Alliance. The larger point is the winner. '
                      'By-elections are in the results below.{2}</span></div>').format(
            e(chart["el"][0].replace(" notional", "")), ", the riding\'s Wikipedia article before 2004 (CC BY-SA 4.0)" if wiki else "",
            " The general elections of 2004 to 2011 are not yet in our records: the chart steps from 2000 to 2015." if st and st["hole"] else "")
    body = (brand.header("Riding · " + e(s["pv"]), e(s["n"])) + chart_card +
            '<div class="sp-row3"><div class="sp-card"><h3>At a glance</h3>{0}</div><div class="sp-card"><h3>Where it is</h3><div id="sp-mini"></div></div>'
            '<div class="sp-card"><h3>Who represents it</h3>{1}</div></div>'
            '<div class="sp-two"><div class="sp-card">{2}</div><div class="sp-card"><h3>MPs</h3>{3}</div></div>'
            '<p class="cs-foot"><a href="/ca/constituencies.html">← All ridings</a> · Results: Elections Canada\'s official voting results. '
            '{6}Boundaries: Elections Canada (2023). {4} Built {5}.</p>').format(
        glance_html, who, results, mps or '<p class="cs-note">No results stored yet.</p>', e(LICENCE), e(built),
        e(WIKI_CREDIT) + " " if wiki else "")
    sp = {"chart": chart if len(chart["el"]) > 1 else {"el": []}, "cd": code, "la": None}
    face = ("getJSON('/member-photos/ca.json').then(function(j){ var f = document.getElementById('sp-face'); var src = f && j && j.photos && j.photos[f.dataset.pid];"
            " if (src) f.innerHTML = '<img src=\"' + esc(src) + '\" alt=\"\">'; }).catch(function(){});")
    return (_head(e(s["n"]) + " · Canada · Constituencies") + body + "<script>" + uk.COMMON_JS + face + "window.SP = " + uk._data(sp) + ";" +
            seat_js() + "</script></body></html>")


def write(site_dir, code, conn, today=None, prof=None):
    """The index, a page per riding and the served boundary file; [] for any edition but Canada's."""
    if code != "ca" or conn is None:
        return []
    from src import brand, home_page
    feats = features()
    hist = history(conn)
    if not feats and not hist:
        return []
    today = today or datetime.date.today()
    built = today.strftime("%-d %B %Y") if hasattr(today, "strftime") else str(today)
    lad = ladder_of(hist)
    seats = seats_data(conn, feats, hist, prof, lad)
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
        wiki = any(r.get("src") == WIKIPEDIA for by in hist.values() for rows in by.values() for r in rows)
        handle.write(home_page.wrap(brand.inject(index_page(seats, built, wiki)), "ca/constituencies.html"))
    written.append(path)
    past = past_members(conn)
    for cd, s in seats.items():
        rel = "ca/constituencies/{0}.html".format(s["s"])
        mine = [p for p in past.get((cd[:2], fold(s["n"])), []) if p[0] != s.get("mp")]
        with open(os.path.join(site_dir, rel), "w", encoding="utf-8") as handle:
            handle.write(home_page.wrap(brand.inject(seat_page(cd, s, hist.get(cd, {}), mine, built, lad)), rel))
        written.append(os.path.join(site_dir, rel))
    return written
