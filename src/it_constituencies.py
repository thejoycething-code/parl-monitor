"""Constituencies for the Italy edition (29 October 2026): maps of the
single-member collegi uninominali of the Camera dei Deputati (147) and the
Senato della Repubblica (74) with the candidate each elected, and a page per
collegio with its candidates, the lists behind them and the list results of
its collegio plurinominale, built like Australia's (src/au_constituencies.py,
#524) and Brazil's (src/br_constituencies.py, #536) from the UK's parts
(src/constituencies.py): the same styles, the hemicycle, the side panel, the
sortable table.

    write(site_dir, code, conn, today=None) -> [paths]     (Italy only; [] for any other edition)

  /it/constituencies.html                  the index: Camera / Senato switch, area
                                           tabs (Italia, Nord-ovest, Nord-est, Centro,
                                           Sud, Isole), Coalition or Margin colouring,
                                           the single-member seats by coalition, the
                                           list seats by list, the map and its panel,
                                           the table
  /it/constituencies/<chamber>-<key>.html  a page per collegio ('camera-piemonte-1-u03')
  /geo/it-camera.geojson, it-senato.geojson  ISTAT's collegi (tools/fetch_boundaries.py --it)

THE ROSATELLUM, said on every page (src/it_seat_results.py has the law): 147
of the Camera's 400 seats and 74 of the Senato's 200 are single-member,
first past the post; 245 and 122 go to lists by proportional representation
in collegi plurinominali; 8 and 4 are elected abroad. One vote counts for
both. So a collegio uninominale's page shows its candidates with the lists
behind them, and the list result of the collegio plurinominale it sits in.

ONE ELECTION ON THESE LINES. The collegi were drawn in 2020 (Legislative
Decree 177/2020) for the smaller Parliament; 25 September 2022 is the only
election held on them, so there is no seat history to show, and the pages
say so. The 2018 collegi were different (232 and 116 of them) and are not
matched to these.

WHAT IS LEFT OUT, said on the page: the Estero constituency (12 seats by
list, no collegi), and Trentino-Alto Adige's Senate seat filled from the
losing candidates' votes (Law 422/1991 as kept by the Rosatellum).

Sources, all read from the store and data/geo, nothing fetched here:
it_seat_results and it_seat_lists (tools/pull_it_seat_results.py: the
Ministero dell'Interno's 2022 open data, summed per collegio), it_members (to
link a winner to their profile: same chamber, same name, one match only,
never guessed). Results: Ministero dell'Interno (DAIT) open data;
boundaries: ISTAT, CC BY 4.0; both credited on every page.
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
GEO = {"camera": "it-camera", "senato": "it-senato"}
ELECTION = "25 September 2022"
CHAMBER_NAMES = {"camera": "Camera dei Deputati", "senato": "Senato della Repubblica"}
SEATS = {"camera": {"u": 147, "p": 245, "abroad": 8, "all": 400},
         "senato": {"u": 74, "p": 122, "abroad": 4, "all": 200}}
LICENCE = ("Results: Ministero dell'Interno, DAIT, open data (no licence is printed with them; data a public body publishes "
           "without one are open data under the Codice dell'amministrazione digitale, art. 52). Boundaries: ISTAT, Basi "
           "geografiche dei collegi elettorali 2020, CC BY 4.0.")
ROSATELLUM = ("Italy elects Parliament under the Rosatellum (Law 165/2017): in each chamber about three eighths of the seats are "
              "single-member collegi uninominali, won by the candidate with the most votes (147 of the Camera's 400, 74 of the "
              "Senato's 200); about five eighths go to party lists by proportional representation in larger collegi "
              "plurinominali (245 and 122); 8 deputies and 4 senators are elected abroad. The voter marks one ballot: a vote "
              "for a list also counts for the single-member candidate it backs, so each candidate is shown with the lists "
              "behind them.")
ONE_ELECTION = ("These collegi were drawn in 2020 for the smaller Parliament (Legislative Decree 177/2020): 25 September 2022 is "
                "the only election held on them, so there is no seat history yet. The 2018 collegi were different and are not "
                "matched to these.")
OTHER = "#BFC4CA"
AREAS = (("all", "Italia"), ("Nord-ovest", "Nord-ovest"), ("Nord-est", "Nord-est"), ("Centro", "Centro"),
         ("Sud", "Sud"), ("Isole", "Isole"))
REGION_AREA = {"Piemonte": "Nord-ovest", "Valle d'Aosta": "Nord-ovest", "Liguria": "Nord-ovest", "Lombardia": "Nord-ovest",
               "Trentino-Alto Adige": "Nord-est", "Veneto": "Nord-est", "Friuli-Venezia Giulia": "Nord-est",
               "Emilia-Romagna": "Nord-est", "Toscana": "Centro", "Umbria": "Centro", "Marche": "Centro", "Lazio": "Centro",
               "Abruzzo": "Sud", "Molise": "Sud", "Campania": "Sud", "Puglia": "Sud", "Basilicata": "Sud", "Calabria": "Sud",
               "Sicilia": "Isole", "Sardegna": "Isole"}


def _parties():
    from src import it_parties
    return it_parties


def fold(name):
    from src import it_seat_results
    return it_seat_results.fold(name)


def title_case(text):
    """'ELENA MACCANTI' -> 'Elena Maccanti'; "D'ALESSANDRO" -> "D'Alessandro"; 'BOLZANO/BOZEN' -> 'Bolzano/Bozen'."""
    def word(w):
        return "/".join("-".join("'".join(p[:1].upper() + p[1:] for p in part.split("'")) for part in half.split("-"))
                        for half in w.split("/"))
    return " ".join(word(w) for w in (text or "").lower().split())


def region(circ):
    """'LOMBARDIA 1' -> 'Lombardia'; 'TRENTINO-ALTO ADIGE/SUDTIROL' -> 'Trentino-Alto Adige'."""
    base = re.sub(r"\s+\d+$", "", (circ or "").split("/")[0].strip())
    for name in REGION_AREA:
        if fold(name) == fold(base):
            return name
    return title_case(base)


# -- data ------------------------------------------------------------------------

def features(chamber):
    try:
        with open(os.path.join(uk.GEO, GEO[chamber] + ".geojson"), encoding="utf-8") as handle:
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


def results(conn):
    """{chamber: {collegio: [candidate row, ...] by position]}}."""
    out = {}
    for r in _rows(conn, "SELECT * FROM it_seat_results ORDER BY chamber, collegio, position"):
        try:
            r["lists"] = json.loads(r["lists"] or "[]")
        except ValueError:
            r["lists"] = []
        out.setdefault(r["chamber"], {}).setdefault(r["collegio"], []).append(r)
    return out


def list_results(conn):
    """{(chamber, level, area): [list row, ...] by votes]}."""
    out = {}
    for r in _rows(conn, "SELECT * FROM it_seat_lists ORDER BY chamber, level, area, votes DESC"):
        out.setdefault((r["chamber"], r["level"], r["area"]), []).append(r)
    return out


def profile_links(conn, profiles_dir=None):
    """{(chamber, folded name): '/it/members/<stem>.html'} for the members whose
    profile the edition draws ('...-c-561' for 'C:561', '...-s-36404' for
    'S:36404'); a name two members of a chamber share is left out. The name
    is folded with its words sorted, as the results print 'NOME COGNOME'."""
    from src import country_pages
    if not country_pages.profiles_on("it"):
        return {}
    stems = {}
    for path in glob.glob(os.path.join(profiles_dir or country_pages.PROFILES_DIR, "it", "*.md")):
        stem = os.path.basename(path)[:-3]
        hit = re.search(r"-([cs])-(\d+)$", stem)
        if hit:
            stems["{0}:{1}".format(hit.group(1).upper(), hit.group(2))] = "/it/members/{0}.html".format(stem)
    seen = {}
    for r in _rows(conn, "SELECT member_key, chamber, name FROM it_members"):
        ch = {"camera": "camera", "senato": "senato"}.get(r["chamber"])
        if ch and r["member_key"] in stems:
            seen.setdefault((ch, name_key(r["name"])), []).append(r["member_key"])
    return {k: stems[v[0]] for k, v in seen.items() if len(v) == 1}


def name_key(name):
    return " ".join(sorted(fold(name).split()))


def national_lists(lres, chamber):
    """[(list short, seats, colour)] of the list seats won in the collegi plurinominali, most first."""
    p = _parties()
    t = {}
    for (ch, level, _area), rows in lres.items():
        if ch != chamber or level != "P":
            continue
        for r in rows:
            if r["seats"]:
                t[r["list"]] = t.get(r["list"], 0) + r["seats"]
    return [[p.info(k)[1], n, p.info(k)[0]] for k, n in sorted(t.items(), key=lambda kv: (-kv[1], kv[0]))]


def seat_data(conn, res=None, lres=None, links=None):
    """{chamber: {collegio: the map's and panel's facts}} for every collegio with results."""
    p = _parties()
    res = results(conn) if res is None else res
    lres = list_results(conn) if lres is None else lres
    links = profile_links(conn) if links is None else links
    out = {}
    for chamber in ("camera", "senato"):
        names = {f["properties"]["cd"]: f["properties"]["n"] for f in features(chamber)}
        for cd, rows in res.get(chamber, {}).items():
            win = next((r for r in rows if r["elected"]), rows[0])
            second = next((r for r in rows if r is not win), None)
            rg = region(win["circ"])
            coal = win["coalition"] or ""
            total = sum(r["votes"] or 0 for r in rows)
            label = "{0} – U{1:02d}".format(title_case(win["circ"]).replace("/Sudtirol", "/Südtirol"), win["number"])
            out.setdefault(chamber, {})[cd] = {
                "n": title_case(win["collegio_name"]) or label, "cd": cd, "s": "{0}-{1}".format(chamber, cd),
                "lab": label, "istat": names.get(cd), "rg": rg, "ar": REGION_AREA.get(rg, ""),
                "mp": title_case(win["candidate"]), "pt": coal, "c": p.colour_of_coalition(coal),
                "ls": [p.info(x)[1] for x in win["lists"]],
                "maj": (win["votes"] or 0) - (second["votes"] or 0) if second else None,
                "mjp": round((win["share"] or 0) - (second["share"] or 0), 1) if second else None,
                "ru": [title_case(second["candidate"]), second["coalition"]] if second else None,
                "to": total, "el": win["electors"], "tu": round(100.0 * win["voters"] / win["electors"], 1) if win["electors"] else None,
                "top": [[p.colour_of_coalition(r["coalition"]), r["coalition"], r["share"], title_case(r["candidate"])] for r in rows[:4]],
                "pl": win["pluri"], "href": links.get((chamber, name_key(win["candidate"])))}
    return out


# -- pages -------------------------------------------------------------------------

INDEX_JS = r"""
(function(){
  var D = window.CS, ALL = D.seats, ch = 'camera', SEATS = ALL[ch], map, layer, lyr = 'all', mode = 'party', G = {};
  function norm(s){ return String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, ''); }
  function majCol(m){ return m == null ? '#ccc' : m < 3 ? '#B80000' : m < 8 ? '#F28B82' : m < 15 ? '#FAD2CF' : '#E8F0FE'; }
  function inArea(cd){ return lyr === 'all' || (SEATS[cd] && SEATS[cd].ar === lyr); }
  function codes(){ return Object.keys(SEATS).filter(inArea); }
  function panel(h){ document.getElementById('cs-panel').innerHTML = h; }
  function n(x){ return x == null ? '' : x.toLocaleString('it-IT'); }

  function hemi(rows, total, label){
    var rings = Math.max(4, Math.round(Math.sqrt(total / 3.2))), R0 = 40, R1 = 118, radii = [], seats = [], cols = [];
    for (var r = 0; r < rings; r++) radii.push(R0 + (R1 - R0) * r / (rings - 1));
    var circ = radii.reduce(function(a, x){ return a + x; }, 0), placed = 0;
    radii.forEach(function(rad, k){ var m = k === rings - 1 ? total - placed : Math.round(total * rad / circ); placed += m;
      for (var i = 0; i < m; i++) seats.push([Math.PI * (1 - (m === 1 ? .5 : i / (m - 1))), rad]); });
    seats.sort(function(a, b){ return b[0] - a[0]; });
    rows.forEach(function(x){ for (var i = 0; i < x[2]; i++) cols.push(x[1]); });
    var dot = Math.max(1.6, Math.min(5, 82 / Math.sqrt(Math.max(total, 1))));
    return '<svg viewBox="-125 -125 250 130" class="cs-hemi" role="img" aria-label="' + total + ' ' + label + '">' + seats.map(function(x, i){
      return '<circle cx="' + (x[1] * Math.cos(x[0])).toFixed(1) + '" cy="' + (-x[1] * Math.sin(x[0])).toFixed(1) + '" r="' + dot + '" fill="' + (cols[i] || '#ccc') + '"/>'; }).join('') +
      '<text x="0" y="-6" text-anchor="middle" font-size="22" font-weight="900" fill="#20242a">' + total + '</text></svg>';
  }
  function chips(rows){ return '<div class="cs-chips">' + rows.map(function(r){ return '<span><i style="background:' + r[1] + '"></i>' + esc(r[0]) + ' <b>' + r[2] + '</b></span>'; }).join('') + '</div>'; }
  function totals(){
    var el = document.getElementById('cs-tot'), t = {}, pc = {}, sz = D.size[ch];
    codes().forEach(function(k){ var s = SEATS[k]; t[s.pt] = (t[s.pt] || 0) + 1; pc[s.pt] = s.c; });
    var rows = Object.keys(t).map(function(p){ return [p, pc[p], t[p]]; }).sort(function(a, b){ return b[2] - a[2] || (a[0] > b[0] ? 1 : -1); });
    var total = rows.reduce(function(a, r){ return a + r[2]; }, 0);
    var h = '<div class="cs-hemiw">' + hemi(rows, total, 'single-member seats') + '<div style="display:grid;gap:.45rem"><div class="h"><b>' + total + ' single-member seats' + (lyr === 'all' ? '' : ' in the ' + esc(lyr)) + ', ' + esc(D.chambers[ch]) + '</b><span>' +
      'won at the election of ' + esc(D.election) + ', by coalition · ' + sz.p + ' more seats by list and ' + sz.abroad + ' abroad make the ' + sz.all + '</span></div>' + chips(rows);
    if (lyr === 'all' && D.lists[ch].length) h += '<div class="cs-lvl">The ' + D.lists[ch].reduce(function(a, r){ return a + r[1]; }, 0) + ' list seats in the collegi plurinominali, by list</div>' +
      chips(D.lists[ch].map(function(r){ return [r[0], r[2], r[1]]; }));
    el.innerHTML = h + '</div></div>';
  }

  function panelSeat(cd){
    var s = SEATS[cd]; if (!s) return;
    var h = '<div><h3>' + esc(s.n) + '</h3><span class="cs-mu">' + esc(s.lab) + ' · ' + esc(s.rg) + '</span></div>';
    h += '<div class="cs-rp"><i style="background:' + s.c + '"></i><span><b>' + (s.href ? '<a href="' + esc(s.href) + '">' + esc(s.mp) + '</a>' : esc(s.mp)) + '</b> elected<br><small class="cs-mu">' + esc(s.pt) + (s.ls.length > 1 ? ' · ' + esc(s.ls.join(', ')) : '') + '</small></span></div>';
    if (s.top.length) {
      h += '<div class="cs-lvl">' + esc(D.election) + ' · candidates\' votes</div><div class="cs-bar2">' + s.top.map(function(t){ return '<i title="' + esc(t[1]) + ' ' + t[2] + '%" style="width:' + t[2] + '%;background:' + t[0] + '"></i>'; }).join('') + '<i style="flex:1;background:#EEF1F6"></i></div>';
      h += s.top.slice(0, 3).map(function(t){ return '<div class="cs-rp"><i style="background:' + t[0] + '"></i><span style="display:flex;justify-content:space-between;gap:.4rem"><span>' + esc(t[3]) + ' <small class="cs-mu">' + esc(t[1]) + '</small></span><b>' + (t[2] != null ? t[2].toFixed(1) + '%' : '') + '</b></span></div>'; }).join('');
    }
    if (s.maj != null) h += '<span class="cs-mu">Margin <b style="color:#20242a">' + n(s.maj) + '</b> votes (' + s.mjp + ' points) over ' + esc(s.ru[0]) + '</span>';
    if (s.tu != null) h += '<span class="cs-mu">Turnout ' + s.tu.toFixed(1) + '% of ' + n(s.el) + ' electors</span>';
    h += '<span class="cs-mu">' + esc(D.one) + '</span>';
    h += '<div class="cs-btns"><a href="/it/constituencies/' + s.s + '.html">Collegio page →</a></div>';
    panel(h);
  }

  function draw(){
    totals(); table();
    if (!map || !G[ch]) return;
    if (layer) map.removeLayer(layer);
    var seen = {}, leg = document.getElementById('cs-leg');
    layer = L.geoJSON(G[ch], {style:function(f){ var s = SEATS[f.properties.cd] || {}, on = inArea(f.properties.cd);
        return {color:'#fff', weight:.5, fillColor:!on ? '#E3E7EC' : mode === 'party' ? (s.c || '#ccc') : majCol(s.mjp), fillOpacity:on ? .88 : .6}; },
      onEachFeature:function(f, l){ var s = SEATS[f.properties.cd]; if (!s) return; l.bindTooltip(esc(s.n) + ' · ' + esc(s.mp));
        l.on('click', function(){ panelSeat(f.properties.cd); }); }}).addTo(map);
    var shown = L.geoJSON({type:'FeatureCollection', features:G[ch].features.filter(function(f){ return inArea(f.properties.cd); })});
    if (shown.getLayers().length) map.fitBounds(shown.getBounds().pad(.03));
    if (mode === 'maj') { leg.innerHTML = '<span><i style="background:#B80000"></i>under 3 points</span><span><i style="background:#F28B82"></i>3–8</span><span><i style="background:#FAD2CF"></i>8–15</span><span><i style="background:#E8F0FE;border:1px solid #ccd"></i>15+</span><span class="cs-mu">the winner\'s lead over the runner-up, in points</span>'; return; }
    codes().forEach(function(k){ seen[SEATS[k].pt] = SEATS[k].c; });
    leg.innerHTML = Object.keys(seen).sort().map(function(p){ return '<span><i style="background:' + seen[p] + '"></i>' + esc(p) + '</span>'; }).join('') + '<span class="cs-mu">the winner\'s coalition</span>';
  }
  function goSeat(cd){
    if (!inArea(cd)) { lyr = 'all'; [].forEach.call(document.querySelectorAll('#cs-tabs button'), function(x){ x.classList.toggle('on', x.dataset.l === 'all'); }); draw(); }
    if (map && G[ch]) { var fs = G[ch].features.filter(function(x){ return x.properties.cd === cd; }); if (fs.length) map.fitBounds(L.geoJSON(fs).getBounds().pad(1.5)); }
    panelSeat(cd);
  }

  var q = document.getElementById('cs-q'), body = document.getElementById('cs-body'), cnt = document.getElementById('cs-n'), sort = 'mjp', dir = 1;
  function table(){
    var qq = norm(q.value);
    var rows = codes().map(function(k){ var s = SEATS[k]; return {cd:k, seat:s.n, lab:s.lab, mp:s.mp, party:s.pt, maj:s.maj, mjp:s.mjp, rg:s.rg, s:s}; })
      .filter(function(r){ return !qq || norm(r.seat + ' ' + r.lab + ' ' + r.mp + ' ' + r.party + ' ' + r.rg + ' ' + r.s.ls.join(' ')).indexOf(qq) >= 0; });
    rows.sort(function(a, b){ var x = a[sort], y = b[sort]; return (x == null) - (y == null) || (x > y ? 1 : x < y ? -1 : 0) * dir; });
    body.innerHTML = '<table class="cs"><thead><tr><th data-s="seat">Collegio</th><th data-s="lab">Number</th><th data-s="mp">Elected</th><th data-s="party">Coalition</th><th data-s="maj" class="n">Margin</th><th data-s="mjp" class="n">Points</th><th data-s="rg">Region</th></tr></thead><tbody>' + rows.map(function(r){
        return '<tr><td><a href="/it/constituencies/' + r.s.s + '.html">' + esc(r.seat) + '</a></td><td class="cs-mu">' + esc(r.lab) + '</td><td>' + esc(r.mp) + '</td><td><i class="cs-sw" style="background:' + r.s.c + '"></i>' + esc(r.party) +
          '</td><td class="n' + (r.mjp != null && r.mjp < 3 ? ' mg' : '') + '">' + n(r.maj) + '</td><td class="n">' + (r.mjp != null ? r.mjp.toFixed(1) : '') + '</td><td>' + esc(r.rg) + '</td></tr>'; }).join('') + '</tbody></table>';
    cnt.textContent = rows.length + ' collegi';
    [].forEach.call(body.querySelectorAll('th[data-s]'), function(th){ th.onclick = function(){ dir = sort === th.dataset.s ? -dir : 1; sort = th.dataset.s; table(); }; });
  }
  function seg(id, fn){ document.getElementById(id).addEventListener('click', function(ev){ var b = ev.target.closest('button'); if (!b) return;
    [].forEach.call(this.querySelectorAll('button'), function(x){ x.classList.toggle('on', x === b); }); fn(b); }); }
  seg('cs-tabs', function(b){ lyr = b.dataset.l; draw(); });
  seg('cs-mode', function(b){ mode = b.dataset.c; draw(); });
  seg('cs-ch', function(b){ ch = b.dataset.h; SEATS = ALL[ch] || {}; load(); });
  var sug = document.getElementById('cs-sug'), picks = [];
  function suggest(){
    var qq = norm(q.value.trim()); picks = [];
    if (qq.length < 2) { sug.hidden = true; return; }
    Object.keys(SEATS).forEach(function(k){ var s = SEATS[k];
      if (norm(s.n + ' ' + s.lab).indexOf(qq) >= 0) picks.push({cd:k, t:s.n, sub:s.lab + ' · ' + s.mp + ' · ' + s.pt, rank:norm(s.n).indexOf(qq) === 0 ? 0 : 1});
      else if (norm(s.mp).indexOf(qq) >= 0) picks.push({cd:k, t:s.mp, sub:'Elected for ' + s.n + ' (' + s.lab + ')', rank:2}); });
    picks.sort(function(a, b){ return a.rank - b.rank || (a.t > b.t ? 1 : -1); }); picks = picks.slice(0, 8);
    sug.innerHTML = picks.map(function(p, i){ return '<button type="button" data-i="' + i + '"><b>' + esc(p.t) + '</b><small>' + esc(p.sub) + '</small></button>'; }).join('') ||
      '<div class="cs-mu" style="padding:.5rem .7rem">No collegio or candidate matches</div>';
    sug.hidden = false;
  }
  function choose(p){ if (!p) return; sug.hidden = true; goSeat(p.cd); document.querySelector('.cs-mapwrap').scrollIntoView({behavior:'smooth', block:'start'}); }
  sug.addEventListener('mousedown', function(ev){ var b = ev.target.closest('button'); if (b) { ev.preventDefault(); choose(picks[+b.dataset.i]); } });
  q.addEventListener('keydown', function(ev){ if (ev.key === 'Enter') { ev.preventDefault(); choose(picks[0]); } if (ev.key === 'Escape') sug.hidden = true; });
  q.addEventListener('blur', function(){ setTimeout(function(){ sug.hidden = true; }, 150); });
  q.addEventListener('input', function(){ suggest(); table(); });

  function first(){ return Object.keys(SEATS).sort(function(a, b){ return (SEATS[a].mjp == null) - (SEATS[b].mjp == null) || SEATS[a].mjp - SEATS[b].mjp; })[0]; }
  function load(){
    draw(); var f = first(); if (f) panelSeat(f);
    if (!map || G[ch]) return;
    getJSON('/geo/' + D.geo[ch] + '.geojson').then(function(j){ G[ch] = j; draw(); });
  }
  if (window.L) { map = L.map('cs-map', {zoomSnap:.25}).setView([42, 12.5], 5.25);
    map.attributionControl.setPrefix('').addAttribution('Boundaries: ISTAT (CC BY 4.0)'); }
  else document.getElementById('cs-map').innerHTML = '<p class="cs-note" style="padding:1rem">The map could not load.</p>';
  load();
})();
"""

SEAT_JS = r"""
(function(){
  var CD = window.SP.cd, GEO = window.SP.geo;
  if (!window.L || !document.getElementById('sp-mini')) return;
  var mini = L.map('sp-mini', {zoomControl:false, attributionControl:false, dragging:false, scrollWheelZoom:false, doubleClickZoom:false, boxZoom:false, keyboard:false});
  getJSON('/geo/' + GEO + '.geojson').then(function(g){
    L.geoJSON(g, {filter:function(f){ return f.properties.cd !== CD; }, style:{color:'#fff', weight:.6, fillColor:'#C9CED6', fillOpacity:1}}).addTo(mini);
    var me = L.geoJSON(g.features.filter(function(f){ return f.properties.cd === CD; }), {style:{color:'#20242a', weight:2, fillColor:'#2F6FE0', fillOpacity:.55}}).addTo(mini);
    if (me.getLayers().length) { mini.invalidateSize(); mini.fitBounds(me.getBounds().pad(1.2)); }
  });
})();
"""


def _head(title):
    return uk._head(title)


def _num(n):
    return "{0:,}".format(n or 0).replace(",", ".")


def _pct(x):
    return "{0:.1f}".format(x).replace(".", ",") if x is not None else ""


def index_page(seats, lists, built):
    from src import brand
    data = {"seats": seats, "lists": lists, "geo": GEO, "chambers": {"camera": "Camera", "senato": "Senato"},
            "size": SEATS, "election": ELECTION, "one": ONE_ELECTION}
    tabs = "".join('<button data-l="{0}"{1}>{2}</button>'.format(e(k), ' class="on"' if k == "all" else "", e(n)) for k, n in AREAS)
    return (_head("Constituencies · Italy · CitizenGO staff") +
            brand.header("Italy · Parlamento", "Constituencies") +
            '<p class="cs-note" style="margin:0 0 .75rem">' + e(ROSATELLUM) + '</p>'
            '<div class="cs-bar"><div class="cs-seg" id="cs-ch"><button data-h="camera" class="on">Camera</button><button data-h="senato">Senato</button></div>'
            '<div class="cs-seg" id="cs-tabs">' + tabs + '</div>'
            '<div class="cs-seg" id="cs-mode"><button data-c="party" class="on">Coalition</button><button data-c="maj">Margin</button></div>'
            '<span class="cs-qw"><input id="cs-q" type="search" placeholder="Collegio or candidate elected" aria-label="Collegio or candidate elected" autocomplete="off"><span class="cs-sug" id="cs-sug" hidden></span></span>'
            '<span class="cs-note" id="cs-n"></span></div>'
            '<div class="cs-tot" id="cs-tot"></div>'
            '<div class="cs-mapwrap"><div><div id="cs-map"></div><div class="cs-leg" id="cs-leg"></div></div><div class="cs-panel" id="cs-panel"><h3>Click a collegio</h3><span class="cs-mu">Who won it.</span></div></div>'
            '<div class="cs-wrap" id="cs-body"></div>'
            '<p class="cs-foot">The single-member collegi uninominali of the Camera dei Deputati (147) and the Senato della Repubblica (74), '
            'on the boundaries of the ' + ELECTION + ' general election. ' + e(ONE_ELECTION) + ' Map colours: the coalition of the candidate '
            'elected (the lists backing them), or the winner\'s lead over the runner-up in points of the candidates\' votes. The list seats '
            'are those the files mark elected in the collegi plurinominali. Not shown: the Estero constituency (8 deputies and 4 senators '
            'elected by list abroad, no collegi), and Trentino-Alto Adige\'s seventh senator, filled from the votes of the candidates who '
            'lost there. Valle d\'Aosta elects one deputy and one senator, first past the post, and has no list seats. Candidates\' votes '
            'include the votes cast for the lists backing them, summed over every comune. ' + e(LICENCE) + ' Built ' + e(built) + '.</p>'
            "<script>" + uk.COMMON_JS + "window.CS = " + uk._data(data) + ";" + INDEX_JS + "</script></body></html>")


def _list_tag(name):
    colour, short, _c = _parties().info(name)
    return '<i class="cs-sw" style="background:{0}"></i>{1}'.format(colour, e(short))


def seat_page(chamber, s, rows, ulists, plists, pluri_seats, built):
    """A collegio's page: its candidates and their lists, the lists' votes, the collegio plurinominale's list result."""
    from src import brand
    p = _parties()
    glance = [("Chamber", CHAMBER_NAMES[chamber]), ("Collegio", "{0} ({1})".format(s["lab"], s["istat"] or s["lab"])),
              ("Region", s["rg"])]
    if s.get("el"):
        glance.append(("Electors", "{0}; turnout {1}%".format(_num(s["el"]), _pct(s["tu"]))))
    glance.append(("Elected", "{0} ({1}), {2}".format(s["mp"], s["pt"], ELECTION)))
    if s.get("maj") is not None:
        glance.append(("Margin", "{0} votes ({1} points) over {2} ({3})".format(_num(s["maj"]), _pct(s["mjp"]), s["ru"][0], s["ru"][1])))
    if s.get("pl"):
        glance.append(("Collegio plurinominale", s["pl"].rsplit("-", 1)[-1].upper() + " (" + pluri_seats + ")"))
    glance.append(("On record", "the 2022 general election only: these collegi were drawn in 2020"))
    glance_html = '<table class="sp-kv">' + "".join("<tr><td>{0}</td><td>{1}</td></tr>".format(e(k), e(v)) for k, v in glance) + "</table>"
    who = ('<div class="cs-rp"><i style="background:{0}"></i><span><b>{1}</b><br><small class="cs-mu">{2} · elected {3}</small></span></div>').format(
        e(s["c"]), '<a href="{0}">{1}</a>'.format(e(s["href"]), e(s["mp"])) if s.get("href") else e(s["mp"]), e(s["pt"]), e(ELECTION))
    if s.get("href"):
        who += '<span class="cs-note">The profile is linked where a member of the {0} has the same name.</span>'.format(e(CHAMBER_NAMES[chamber]))
    cand = ('<table class="cs"><tr><th></th><th>Candidate</th><th>Coalition</th><th>Lists backing them</th><th class="n">Votes</th>'
            '<th class="n">%</th></tr>')
    for r in rows:
        cand += ('<tr{0}><td><i class="cs-sw" style="background:{1}"></i></td><td>{2}</td><td>{3}</td><td>{4}</td>'
                 '<td class="n">{5}</td><td class="n">{6}</td></tr>').format(
            ' class="won"' if r["elected"] else "", p.colour_of_coalition(r["coalition"]), e(title_case(r["candidate"])),
            e(r["coalition"] or ""), ", ".join(e(p.info(x)[1]) for x in r["lists"]), _num(r["votes"]), _pct(r["share"]))
    total = sum(r["votes"] or 0 for r in rows)
    cand += '<tr class="sum"><td></td><td colspan="3">Valid votes for the candidates</td><td class="n">{0}</td><td></td></tr></table>'.format(_num(total))
    cand += ('<span class="cs-note">The most-voted candidate takes the seat. A candidate\'s votes include those cast for the lists '
             'backing them; a vote for the candidate alone is shared among those lists.</span>')
    ul = ""
    if ulists:
        ul = '<table class="cs"><tr><th>List</th><th class="n">Votes</th><th class="n">%</th></tr>' + "".join(
            '<tr><td>{0}</td><td class="n">{1}</td><td class="n">{2}</td></tr>'.format(_list_tag(r["list"]), _num(r["votes"]), _pct(r["share"]))
            for r in ulists if r["votes"]) + "</table>"
    pl = ""
    if plists:
        pl = ('<table class="cs"><tr><th>List</th><th class="n">Votes</th><th class="n">%</th><th class="n">Seats</th></tr>' + "".join(
            '<tr{0}><td>{1}</td><td class="n">{2}</td><td class="n">{3}</td><td class="n">{4}</td></tr>'.format(
                ' class="won"' if r["seats"] else "", _list_tag(r["list"]), _num(r["votes"]), _pct(r["share"]), r["seats"] or "")
            for r in plists if r["votes"] or r["seats"]) + "</table>" +
            '<span class="cs-note">The list votes of every collegio uninominale in this collegio plurinominale, and the list candidates the '
            'files mark elected here. Seats are shared nationally first (lists over 3%, coalitions over 10%), then down to the '
            'circoscrizioni and collegi, so a list\'s seats here do not follow from its votes here alone.</span>')
    body = (brand.header("Collegio uninominale · " + e(CHAMBER_NAMES[chamber]), e(s["n"])) +
            '<p class="cs-note" style="margin:0 0 .75rem">' + e(ROSATELLUM) + '</p>'
            '<div class="sp-row3"><div class="sp-card"><h3>At a glance</h3>{0}</div><div class="sp-card"><h3>Where it is</h3><div id="sp-mini"></div></div>'
            '<div class="sp-card"><h3>Who represents it</h3>{1}</div></div>'
            '<div class="sp-card" style="margin:.85rem 0"><h3>Candidates, {2}</h3><div class="sp-tw">{3}</div></div>'
            '<div class="sp-two"><div class="sp-card"><h3>List votes in this collegio</h3><div class="sp-tw">{4}</div></div>'
            '<div class="sp-card"><h3>Its collegio plurinominale, by list</h3><div class="sp-tw">{5}</div></div></div>'
            '<p class="cs-foot"><a href="/it/constituencies.html">← All collegi</a> · {6} Results: the Ministero dell\'Interno\'s files, '
            'summed over every comune of the collegio. {7} Built {8}.</p>').format(
        glance_html, who, e(ELECTION), cand, ul or '<p class="cs-note">No list votes stored.</p>',
        pl or '<p class="cs-note">{0}</p>'.format("Valle d'Aosta has no list seats." if s["rg"] == "Valle d'Aosta" else
                                                   "Trentino-Alto Adige's senators are all elected in collegi (six, plus one "
                                                   "from the losing candidates' votes)." if chamber == "senato" and s["rg"] == "Trentino-Alto Adige"
                                                   else "No list results stored."),
        e(ONE_ELECTION), e(LICENCE), e(built))
    sp = {"cd": s["cd"], "geo": GEO[chamber]}
    return (_head(e(s["n"]) + " · Italy · Constituencies") + body + "<script>" + uk.COMMON_JS + "window.SP = " + uk._data(sp) + ";" +
            SEAT_JS + "</script></body></html>")


def write(site_dir, code, conn, today=None):
    """The index, a page per collegio and the served boundary files; [] for any edition but Italy's."""
    if code != "it" or conn is None:
        return []
    from src import brand, home_page
    res = results(conn)
    if not res:
        return []
    lres = list_results(conn)
    today = today or datetime.date.today()
    built = today.strftime("%-d %B %Y") if hasattr(today, "strftime") else str(today)
    seats = seat_data(conn, res, lres)
    lists = {ch: national_lists(lres, ch) for ch in ("camera", "senato")}
    base = os.path.join(site_dir, code)
    out_dir = os.path.join(base, "constituencies")
    shutil.rmtree(out_dir, ignore_errors=True)
    os.makedirs(out_dir, exist_ok=True)
    written = []
    for name in GEO.values():
        src = os.path.join(uk.GEO, name + ".geojson")
        if os.path.exists(src):
            os.makedirs(os.path.join(site_dir, "geo"), exist_ok=True)
            dst = os.path.join(site_dir, "geo", name + ".geojson")
            shutil.copyfile(src, dst)
            written.append(dst)
    path = os.path.join(base, "constituencies.html")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(brand.inject(index_page(seats, lists, built)), "it/constituencies.html"))
    written.append(path)
    for chamber, by in seats.items():
        for cd, s in by.items():
            plists = lres.get((chamber, "P", s["pl"]), []) if s["pl"] else []
            pseats = sum(r["seats"] or 0 for r in plists)
            others = sorted(x["n"] for x in by.values() if x["pl"] and x["pl"] == s["pl"])
            label = "{0} list seat{1}; its collegi uninominali: {2}".format(pseats, "" if pseats == 1 else "s", ", ".join(others))
            rel = "it/constituencies/{0}.html".format(s["s"])
            with open(os.path.join(site_dir, rel), "w", encoding="utf-8") as handle:
                handle.write(home_page.wrap(brand.inject(seat_page(chamber, s, res[chamber][cd], lres.get((chamber, "U", cd), []),
                                                                   plists, label, built)), rel))
            written.append(os.path.join(site_dir, rel))
    return written
