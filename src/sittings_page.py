"""The staff site's sitting calendar (26 October 2026): when each of the five
legislatures sits, months ahead, side by side -- Commons, Lords, Holyrood,
the Senedd and the NI Assembly.

    build(site_dir, conn) -> path of site_dir/sittings.html

Three views, all worked out in the browser from today's date so the page
stays current between deploys: a grid with a row per legislature and a
column per day for the next four months (sitting days filled, recesses
shaded and named, non-sitting Fridays marked, weekends narrow, today
ringed); the recesses ahead, with the day each legislature is back; and per
legislature, the next sitting day and the next recess.

ONLY WHAT A SOURCE SAYS, from the sitting_calendar table that
tools/pull_sittings.py refreshes in each deploy (src/sitting_days.py lists
the routes):

  * Commons and Lords: the UK Parliament What's On API, /calendar/events/
    nonsitting.json -- each House's recesses, non-sitting Fridays and bank
    holidays (whatson-api.parliament.uk).
  * Holyrood: the Parliamentary Bureau's recess motions (e.g. S7M-00153)
    and its Business Programme motions, the Chamber days and the time
    business starts, about a fortnight ahead (data.parliament.scot).
  * Senedd: the Plenary meetings listed by the Senedd's calendar web
    service (business.senedd.wales mgWebService). Its recess pages refuse
    us (403, 16 October 2026), so no Senedd recess is shown.
  * NI Assembly: the Assembly's Recess Dates page (niassembly.gov.uk) and
    its Business Diary, each sitting with its times, about a fortnight
    ahead (data.niassembly.gov.uk).

CONFIRMED v EXPECTED, the same rules as the live Home (src/home_page.py
LIVE_JS, LEGS and `upto`), so the two pages agree. A day on a published
sitting list (a Senedd or NI Assembly plenary, a Holyrood Chamber day) is
confirmed. Up to the last day a published list reaches, a day without a
listed sitting is not a sitting. Beyond it, each legislature's usual
pattern outside recess is expected: Westminster every weekday except
recesses and listed non-sitting days (it publishes no sitting list, so
every Westminster day is expected); Holyrood's Chamber Tuesday to Thursday;
the NI Assembly's plenary Monday and Tuesday; the Senedd only on listed
plenaries, so beyond its list a day is shown as not yet published.
status() below is the same rule in Python, for the tests.
"""

from __future__ import annotations

import datetime
import html
import json
import os
import re

COMMONS, LORDS, HOLYROOD, SENEDD, NI = "Commons", "Lords", "Holyrood", "Senedd", "NI Assembly"

# (legislature, colour as the tracker's HOUSE tags, usual sitting weekdays
# (JavaScript getDay: Monday 1), whether it publishes a sitting list, the word
# for a sitting)
LEGISLATURES = (
    (COMMONS, "#0b6e4f", [1, 2, 3, 4, 5], False, "sitting"),
    (LORDS, "#9c1c2b", [1, 2, 3, 4, 5], False, "sitting"),
    (HOLYROOD, "#5b3fa0", [2, 3, 4], True, "Chamber"),
    (SENEDD, "#b4471a", [], True, "Plenary"),
    (NI, "#2f6fe0", [1, 2], True, "plenary"),
)
LISTED = ("plenary", "chamber")

SOURCES = {
    "whatson-api": ("UK Parliament What's On, non-sitting calendar", "https://whatson.parliament.uk/"),
    "data.parliament.scot": ("Scottish Parliament open data: Bureau recess and Business Programme motions",
                             "https://data.parliament.scot/"),
    "senedd-ws": ("Senedd calendar web service: Plenary meetings", "https://business.senedd.wales/"),
    "niassembly": ("NI Assembly Recess Dates page and Business Diary",
                   "https://www.niassembly.gov.uk/about-the-assembly/general-information/"),
}
HOLYROOD_MOTION = "https://www.parliament.scot/chamber-and-committees/votes-and-motions/{0}"
SENEDD_MEETING = "https://business.senedd.wales/ieListDocuments.aspx?MId={0}"
_TIME = re.compile(r"\d(?:[:.]\d|\s?[ap]m)", re.I)


def e(text):
    return html.escape(str(text if text is not None else ""), quote=True)


def _row(leg, kind, start, end, label):
    """A stored row -> [legislature, kind, start, end, name, ref, at, link]: the
    name to show (a recess's own name, "Recess" where the source gives none),
    the reference behind it, a sitting's time where the label is one."""
    label = (label or "").strip()
    name = ref = at = link = ""
    if kind in LISTED:
        if _TIME.search(label):
            at = label
        else:
            ref = label
            if leg == SENEDD and label.isdigit():
                link = SENEDD_MEETING.format(label)
    elif leg == HOLYROOD and re.match(r"S\d+M-\d+", label):
        name, ref, link = "Recess", label, HOLYROOD_MOTION.format(label)
    else:
        name = re.sub(r"\s+-\s+(Commons|Lords)$", "", label) or ("Recess" if kind == "recess" else "Not sitting")
    return [leg, kind, start, end, name, ref, at, link]


def calendar_data(conn, today=None):
    """What the page embeds: the rows from a fortnight back on, each
    legislature's rule, and the last day each published sitting list reaches."""
    today = today or datetime.date.today()
    try:
        raw = conn.execute('SELECT legislature, kind, start, "end", label, source, fetched_at FROM sitting_calendar '
                           'ORDER BY start, legislature').fetchall()
    except Exception:                                   # noqa: BLE001 - table absent
        raw = []
    since = (today - datetime.timedelta(days=14)).isoformat()
    upto, read, sources = {}, {}, {}
    for leg, kind, start, end, label, source, fetched in raw:
        if kind in LISTED and (leg not in upto or end > upto[leg]):
            upto[leg] = end
        if fetched and fetched > read.get(leg, ""):
            read[leg] = fetched
        if source:
            sources.setdefault(leg, source)
    rows = [_row(leg, kind, start, end, label) for leg, kind, start, end, label, _s, _f in raw if end >= since]
    legs = [{"k": k, "col": col, "pattern": pat, "listed": listed, "word": word, "upto": upto.get(k),
             "read": (read.get(k) or "")[:10], "src": sources.get(k, "")}
            for k, col, pat, listed, word in LEGISLATURES]
    return {"built": today.isoformat(), "legs": legs, "rows": rows}


def status(data, leg, day):
    """The rule the page's JavaScript applies, for one legislature and an ISO
    day: {"s": sit | exp | recess | nonsit | off | weekend | unknown, "r": row}.
    sit is confirmed, exp expected, unknown beyond the Senedd's list."""
    info = next(x for x in data["legs"] if x["k"] == leg)
    w = (datetime.date.fromisoformat(day).weekday() + 1) % 7          # as getDay
    def find(kinds):
        return next((r for r in data["rows"] if r[0] == leg and r[1] in kinds and r[2] <= day <= r[3]), None)
    hit = find(LISTED)
    if hit:
        return {"s": "sit", "r": hit}
    hit = find(("recess",))
    if hit:
        return {"s": "recess", "r": hit}
    if w in (0, 6):
        return {"s": "weekend"}
    hit = find(("non-sitting",))
    if hit:
        return {"s": "nonsit", "r": hit}
    if info["upto"] and day <= info["upto"]:
        return {"s": "off"}
    if info["listed"] and not info["pattern"]:
        return {"s": "unknown"}
    # A pattern that holds only up to a published calendar's last day (the
    # Canadian House, src/country_sittings_page.py); the UK's legs have none.
    if info.get("until") and day > info["until"]:
        return {"s": "unknown"}
    return {"s": "exp"} if w in info["pattern"] else {"s": "off"}


CSS = """
.sc-panel { background:#fff; border-radius:16px; box-shadow:0 1px 3px #2B2F3314; padding:.9rem 1rem; margin-bottom:1rem; }
.sc-panel h3 { font:900 1rem/1.2 Roboto, sans-serif; margin:0 0 .6rem; color:#20242a; }
.sc-s { font-size:.78rem; color:#5F6670; }
.sc-legs { display:grid; grid-template-columns:repeat(5,minmax(0,1fr)); gap:.6rem; margin-bottom:1rem; }
.sc-leg { background:#fff; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; padding:.7rem .85rem; border-top:5px solid var(--hc); font-size:.82rem; line-height:1.4; display:grid; gap:.35rem; align-content:start; }
.sc-leg b.n { font:900 .95rem Roboto, sans-serif; color:#20242a; }
.sc-leg .st { justify-self:start; font:900 .62rem Roboto, sans-serif; letter-spacing:.1em; text-transform:uppercase; border-radius:999px; padding:.15rem .5rem; background:#EEF1F6; color:#5F6670; }
.sc-leg .st.on { background:var(--hc); color:#fff; }
.sc-leg .k { font:700 .66rem Roboto, sans-serif; letter-spacing:.08em; text-transform:uppercase; color:#8A9097; display:block; }
.sc-tag { display:inline-block; font:700 .66rem/1 Roboto, sans-serif; color:#fff; background:var(--hc); border-radius:999px; padding:.3rem .5rem; white-space:nowrap; }
.sc-exp { font:700 .62rem Roboto, sans-serif; letter-spacing:.06em; text-transform:uppercase; color:#7A5B00; background:#FFF3CD; border-radius:999px; padding:.1rem .4rem; margin-left:.25rem; }
.sc-conf { font:700 .62rem Roboto, sans-serif; letter-spacing:.06em; text-transform:uppercase; color:#1B7F3B; background:#E6F4EA; border-radius:999px; padding:.1rem .4rem; margin-left:.25rem; }
.sc-scroll { overflow-x:auto; -webkit-overflow-scrolling:touch; }
table.sc-grid { border-collapse:separate; border-spacing:0 3px; table-layout:fixed; }
.sc-grid th, .sc-grid td { padding:0; height:30px; }
.sc-grid col.wd { width:24px; } .sc-grid col.we { width:9px; } .sc-grid col.nm { width:120px; }
.sc-grid th.nm, .sc-grid td.nm { position:sticky; left:0; background:#fff; z-index:2; text-align:left; font:700 .8rem Roboto, sans-serif; padding-right:.5rem; white-space:nowrap; }
.sc-grid td.nm i { display:inline-block; width:.6rem; height:.6rem; border-radius:3px; background:var(--hc); margin-right:.35rem; }
.sc-grid thead th { height:auto; font:700 .62rem Roboto, sans-serif; color:#8A9097; text-align:center; }
.sc-grid thead tr.mo th { text-align:left; font:900 .72rem Roboto, sans-serif; letter-spacing:.08em; text-transform:uppercase; color:#20242a; border-left:2px solid #D6E4FD; padding:0 0 .2rem .3rem; white-space:nowrap; overflow:hidden; }
.sc-grid thead tr.dn th.now span { display:inline-block; min-width:18px; line-height:18px; border-radius:999px; background:#d93025; color:#fff; }
.sc-grid td.c { border-right:1px solid #fff; cursor:pointer; background:#F7F9FC; }
.sc-grid td.c.sit { background:var(--hc); }
.sc-grid td.c.exp { background:var(--hc); opacity:.38; }
.sc-grid td.c.weekend { background:#EEF1F6; cursor:default; }
.sc-grid td.c.off { background:#F7F9FC; }
.sc-grid td.c.nonsit { background:repeating-linear-gradient(135deg,#fff 0 3px,#C9CED6 3px 5px); }
.sc-grid td.c.unknown { background:repeating-linear-gradient(90deg,#fff 0 2px,#E3E8F0 2px 4px); }
.sc-grid td.c.recess { background:#DDE2EA; font:700 .66rem Roboto, sans-serif; color:#3F454C; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; padding:0 .35rem; text-align:left; }
.sc-grid td.c.past { filter:grayscale(.6); opacity:.35; }
.sc-grid td.c.now { box-shadow:inset 0 0 0 2px #d93025; opacity:1; }
.sc-grid td.c.sel { box-shadow:inset 0 0 0 2px #20242a; }
.sc-key { display:flex; flex-wrap:wrap; gap:.4rem 1rem; font-size:.76rem; color:#5F6670; margin:.6rem 0 .2rem; }
.sc-key span { display:inline-flex; align-items:center; gap:.35rem; }
.sc-key i { display:inline-block; width:18px; height:12px; border-radius:2px; }
#sc-detail { min-height:1.4rem; font-size:.84rem; color:#20242a; margin-top:.4rem; }
#sc-detail a { color:#2F6FE0; font-weight:700; text-decoration:none; }
table.sc-rec { width:100%; border-collapse:collapse; font-size:.84rem; }
.sc-rec th { text-align:left; font:700 .66rem Roboto, sans-serif; letter-spacing:.08em; text-transform:uppercase; color:#8A9097; padding:.3rem .5rem; border-bottom:1px solid #EEF1F6; }
.sc-rec td { padding:.45rem .5rem; border-bottom:1px solid #EEF1F6; vertical-align:top; }
.sc-rec td a { color:#2F6FE0; text-decoration:none; }
.sc-rec tr.now td { background:#F4F7FC; }
.sc-foot { color:#8A9097; font-size:.78rem; margin-top:1rem; max-width:56rem; line-height:1.5; }
.sc-foot a { color:#5F6670; }
@media (max-width: 1100px) { .sc-legs { grid-template-columns:repeat(2,minmax(0,1fr)); } }
@media (max-width: 560px) { .sc-legs { grid-template-columns:1fr; } .sc-rec .wide { display:none; } }
"""

JS = r"""
(function(){
  var D = window.SC, DAY = 864e5, ROWS = D.rows, LEGS = {};
  D.legs.forEach(function(l){ LEGS[l.k] = l; });
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function iso(d){ return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); }
  function parse(s){ var p = s.split('-'); return new Date(+p[0], +p[1] - 1, +p[2]); }
  function add(d, n){ var x = new Date(d.getTime()); x.setDate(x.getDate() + n); return x; }
  function short(d){ return d.toLocaleDateString('en-GB', {weekday:'short'}) + ' ' + d.getDate() + ' ' + d.toLocaleDateString('en-GB', {month:'short'}); }
  function long(d){ return short(d) + ' ' + d.getFullYear(); }
  var now = new Date(), T = new Date(now.getFullYear(), now.getMonth(), now.getDate()), today = iso(T);

  // The rule, as the live Home's (src/home_page.py LIVE_JS) and status() in src/sittings_page.py.
  function find(leg, day, kinds){ for (var i = 0; i < ROWS.length; i++) { var r = ROWS[i];
    if (r[0] === leg && kinds.indexOf(r[1]) >= 0 && r[2] <= day && day <= r[3]) return r; } return null; }
  function status(leg, d){
    var s = iso(d), w = d.getDay(), L = LEGS[leg], r;
    if ((r = find(leg, s, ['plenary', 'chamber']))) return {s:'sit', r:r};
    if ((r = find(leg, s, ['recess']))) return {s:'recess', r:r};
    if (w === 0 || w === 6) return {s:'weekend'};
    if ((r = find(leg, s, ['non-sitting']))) return {s:'nonsit', r:r};
    if (L.upto && s <= L.upto) return {s:'off'};
    if (L.listed && !L.pattern.length) return {s:'unknown'};
    if (L.until && s > L.until) return {s:'unknown'};
    return {s: L.pattern.indexOf(w) >= 0 ? 'exp' : 'off'};
  }
  function sits(st){ return st.s === 'sit' || st.s === 'exp'; }
  function nextSitting(leg, from, incl){ for (var i = incl ? 0 : 1; i <= 200; i++) { var d = add(from, i), st = status(leg, d); if (sits(st)) return {d:d, st:st}; } return null; }
  function badge(st){ return st.s === 'sit' ? '<span class="sc-conf">confirmed</span>' : '<span class="sc-exp">expected</span>'; }
  function at(st){ return st.r && st.r[6] ? ', from ' + esc(st.r[6]) : ''; }
  function recName(r){ return esc(r[4]) + (r[5] ? ' (<a href="' + esc(r[7]) + '" target="_blank" rel="noopener">' + esc(r[5]) + '</a>)' : ''); }

  // ---- (1) the grid: this Monday to four months from today ----
  var start = add(T, -((T.getDay() + 6) % 7)), end = new Date(T.getFullYear(), T.getMonth() + 4, T.getDate()), days = [];
  for (var d = start; d <= end; d = add(d, 1)) days.push(d);
  var cols = '<col class="nm">' + days.map(function(d){ var w = d.getDay(); return '<col class="' + (w === 0 || w === 6 ? 'we' : 'wd') + '">'; }).join('');
  var mo = '<tr class="mo"><th class="nm"></th>', run = 0;
  days.forEach(function(d, i){ run++; var nx = days[i + 1];
    if (!nx || nx.getMonth() !== d.getMonth()) { mo += '<th colspan="' + run + '">' + (run > 4 ? d.toLocaleDateString('en-GB', {month:'long', year:'numeric'}) : '') + '</th>'; run = 0; } });
  mo += '</tr>';
  function head(fn, cls){ return '<tr class="' + cls + '"><th class="nm"></th>' + days.map(function(d){ var w = d.getDay(), we = w === 0 || w === 6;
    return '<th class="' + (iso(d) === today ? 'now' : '') + '">' + (we ? '' : '<span>' + fn(d) + '</span>') + '</th>'; }).join('') + '</tr>'; }
  var thead = mo + head(function(d){ return d.toLocaleDateString('en-GB', {weekday:'narrow'}); }, 'wd') + head(function(d){ return d.getDate(); }, 'dn');
  var body = D.legs.map(function(L){
    var cells = [], i = 0;
    while (i < days.length) {
      var d = days[i], s = iso(d), st = status(L.k, d), cls = 'c ' + st.s + (s < today ? ' past' : '') + (s === today ? ' now' : '');
      if (st.s === 'recess') {
        var j = i; while (j + 1 < days.length && iso(days[j + 1]) !== today && s !== today && (function(n){ var x = status(L.k, n); return x.s === 'recess' && x.r === st.r; })(days[j + 1])) j++;
        var span = j - i + 1;
        cells.push('<td class="' + cls + '" colspan="' + span + '" data-l="' + esc(L.k) + '" data-d="' + s + '" title="' + esc(st.r[4] + ': ' + long(parse(st.r[2])) + ' to ' + long(parse(st.r[3]))) + '">' + (span >= 3 ? esc(st.r[4]) : '') + '</td>');
        i = j + 1; continue;
      }
      var tip = short(d) + ': ' + ({sit:'sits (confirmed)', exp:'expected to sit', off:'not sitting', weekend:'weekend', nonsit:(st.r ? st.r[4] : 'not sitting'), unknown:'no sitting list published yet'})[st.s] + (st.r && st.r[6] ? ', ' + st.r[6] : '');
      cells.push('<td class="' + cls + '" data-l="' + esc(L.k) + '" data-d="' + s + '" title="' + esc(tip) + '"></td>');
      i++;
    }
    return '<tr style="--hc:' + L.col + '"><td class="nm"><i></i>' + esc(L.k) + '</td>' + cells.join('') + '</tr>';
  }).join('');
  var wide = 120 + days.reduce(function(n, d){ var w = d.getDay(); return n + (w === 0 || w === 6 ? 9 : 24); }, 0);
  document.getElementById('sc-grid').innerHTML = '<table class="sc-grid" style="width:' + wide + 'px;min-width:' + wide + 'px"><colgroup>' + cols + '</colgroup><thead>' + thead + '</thead><tbody>' + body + '</tbody></table>';
  var scroller = document.getElementById('sc-grid'), nowTh = scroller.querySelector('thead th.now');
  if (nowTh) scroller.scrollLeft = Math.max(0, nowTh.offsetLeft - 160);
  document.getElementById('sc-range').textContent = long(start) + ' to ' + long(end);

  function describe(leg, d){
    var st = status(leg, d), L = LEGS[leg], r = st.r, out = '<b>' + esc(leg) + '</b> · ' + long(d) + ': ';
    if (st.s === 'sit') out += esc(L.word === 'sitting' ? 'sits' : L.word + ' sits') + (r[6] ? ' from ' + esc(r[6]) : '') + badge(st) +
      (r[7] ? ' · <a href="' + esc(r[7]) + '" target="_blank" rel="noopener">the meeting ↗</a>' : '');
    else if (st.s === 'exp') out += 'expected to sit, on its usual pattern outside recess' + badge(st);
    else if (st.s === 'recess') { var back = nextSitting(leg, parse(r[3])); out += recName(r) + ', ' + long(parse(r[2])) + ' to ' + long(parse(r[3])) +
      (back ? '. Back ' + short(back.d) + at(back.st) + badge(back.st) : ''); }
    else if (st.s === 'nonsit') out += esc(r[4]);
    else if (st.s === 'weekend') out += 'weekend';
    else if (st.s === 'unknown') out += 'no sitting list published this far ahead';
    else out += L.listed ? 'no ' + esc(L.word) + ' on the published list' : 'not sitting';
    return out;
  }
  var detail = document.getElementById('sc-detail'), sel = null;
  scroller.addEventListener('click', function(ev){ var c = ev.target.closest('td.c'); if (!c || c.classList.contains('weekend')) return;
    if (sel) sel.classList.remove('sel'); sel = c; c.classList.add('sel'); detail.innerHTML = describe(c.dataset.l, parse(c.dataset.d)); });

  // ---- (3) per legislature: today, the next sitting day, the next recess ----
  document.getElementById('sc-legs').innerHTML = D.legs.map(function(L){
    var st = status(L.k, T), on = sits(st), nx = nextSitting(L.k, T, false), rec = null;
    for (var i = 0; i < ROWS.length; i++) { var r = ROWS[i]; if (r[0] === L.k && r[1] === 'recess' && r[3] >= today) { rec = r; break; } }
    var now = on ? 'Sitting today' + at(st) : st.s === 'recess' ? 'In recess' : st.s === 'weekend' ? 'Weekend' : st.s === 'nonsit' ? 'Not sitting today' : 'Not sitting today';
    var recLine = !rec ? (L.k === 'Senedd' ? 'No recess dates: the Senedd\'s recess pages refuse us' : 'None published') :
      (rec[2] <= today ? 'Now: ' : '') + recName(rec) + '<br>' + short(parse(rec[2])) + ' to ' + short(parse(rec[3]));
    var back = rec ? nextSitting(L.k, parse(rec[3])) : null;
    return '<div class="sc-leg" style="--hc:' + L.col + '"><b class="n">' + esc(L.k) + '</b><span class="st' + (on ? ' on' : '') + '">' + esc(now) + (on ? (st.s === 'exp' ? ' (expected)' : '') : '') + '</span>' +
      '<div><span class="k">Next sitting day</span>' + (nx ? short(nx.d) + at(nx.st) + badge(nx.st) : 'None within 200 days on what is published') + '</div>' +
      '<div><span class="k">' + (rec && rec[2] <= today ? 'Recess' : 'Next recess') + '</span>' + recLine + (back ? '<br><span class="sc-s">Back ' + short(back.d) + (back.st.s === 'exp' ? ' (expected)' : '') + '</span>' : '') + '</div>' +
      '<div class="sc-s">' + (L.listed ? (L.upto ? 'Sitting list published to ' + short(parse(L.upto)) : 'No sitting list published yet') : 'Publishes no sitting list: every sitting day is expected') + '</div></div>';
  }).join('');

  // ---- (2) the recesses ahead; the Houses together where their dates agree ----
  var rec = [];
  ROWS.forEach(function(r){ if (r[1] !== 'recess' || r[3] < today) return;
    var same = rec.filter(function(x){ return x.r[2] === r[2] && x.r[3] === r[3] && x.r[4] === r[4] && x.legs[0] !== r[0] &&
      (x.legs[0] === 'Commons' || x.legs[0] === 'Lords') && (r[0] === 'Commons' || r[0] === 'Lords'); })[0];
    if (same) same.legs.push(r[0]); else rec.push({r:r, legs:[r[0]]}); });
  rec.sort(function(a, b){ return a.r[2] < b.r[2] ? -1 : a.r[2] > b.r[2] ? 1 : D.legs.findIndex(function(l){ return l.k === a.legs[0]; }) - D.legs.findIndex(function(l){ return l.k === b.legs[0]; }); });
  document.getElementById('sc-rec').innerHTML = rec.length ? '<table class="sc-rec"><thead><tr><th>Legislature</th><th>Recess</th><th>From</th><th>To</th><th class="wide">Days</th><th>Back</th></tr></thead><tbody>' +
    rec.map(function(x){ var r = x.r, s = parse(r[2]), e = parse(r[3]), n = Math.round((e - s) / DAY) + 1;
      var back = x.legs.map(function(k){ var b = nextSitting(k, e); return b ? (x.legs.length > 1 ? esc(k) + ' ' : '') + short(b.d) + at(b.st) + (b.st.s === 'exp' ? '<span class="sc-exp">expected</span>' : '<span class="sc-conf">confirmed</span>') : '–'; }).join('<br>');
      return '<tr class="' + (r[2] <= today ? 'now' : '') + '"><td>' + x.legs.map(function(k){ return '<span class="sc-tag" style="--hc:' + LEGS[k].col + '">' + esc(k) + '</span>'; }).join(' ') + '</td><td>' + recName(r) +
        (r[2] <= today ? ' <span class="sc-s">· now</span>' : '') + '</td><td>' + long(s) + '</td><td>' + long(e) + '</td><td class="wide">' + n + '</td><td>' + back + '</td></tr>'; }).join('') + '</tbody></table>' :
    '<p class="sc-s">No recess ahead in the published calendars.</p>';
})();
"""


def _foot(data):
    read = {x["k"]: x for x in data["legs"]}
    def src(leg):
        x = read[leg]
        name, url = SOURCES.get(x["src"], ("not read yet", ""))
        when = datetime.date.fromisoformat(x["read"]).strftime("%-d %b %Y") if x["read"] else ""
        return '<b>{0}</b>: {1}{2}'.format(
            e(leg), '<a href="{0}" target="_blank" rel="noopener">{1}</a>'.format(e(url), e(name)) if url else e(name),
            " (read {0})".format(e(when)) if when else "")
    return ('<p class="sc-foot"><b>Confirmed or expected.</b> A day on a published sitting list is confirmed: a Senedd or NI '
            'Assembly plenary, a Holyrood Chamber day (with the time business starts, from the Bureau\'s Business Programme, about '
            'a fortnight ahead). Up to the last day a list reaches, a day without a listed sitting is not a sitting. Beyond it, '
            'each legislature\'s usual pattern outside recess is expected: the Commons and Lords every weekday except recesses '
            'and listed non-sitting days (Westminster publishes no sitting list, so its days are all expected); Holyrood\'s '
            'Chamber Tuesday to Thursday; the NI Assembly\'s plenary Monday and Tuesday; the Senedd only on listed plenaries. '
            'Expected days are drawn pale. Click a day for its details. Everything is worked out from today\'s date in your '
            'browser; the calendars are re-read at every deploy.</p>'
            '<p class="sc-foot"><b>Sources.</b> ' + "; ".join(src(k) for k, *_ in LEGISLATURES) +
            '. The Senedd publishes its recess dates only on pages that refuse us, so no Senedd recess is shown: a week without '
            'plenaries is simply not a sitting.</p>')


KEY = (("background:#5b3fa0", "Sits (confirmed)"), ("background:#5b3fa0;opacity:.38", "Expected to sit"),
       ("background:#DDE2EA", "Recess"), ("background:repeating-linear-gradient(135deg,#fff 0 3px,#C9CED6 3px 5px)", "Non-sitting day"),
       ("background:#F7F9FC;border:1px solid #E3E8F0", "Not sitting"),
       ("background:repeating-linear-gradient(90deg,#fff 0 2px,#E3E8F0 2px 4px)", "No list published yet"),
       ("box-shadow:inset 0 0 0 2px #d93025", "Today"))


def page_html(data, eyebrow, foot, key=KEY):
    """The page for any calendar_data()-shaped data: the UK's, and each
    country edition's (src/country_sittings_page.py, 28 October 2026)."""
    from src import brand
    keys = "".join('<span><i style="{0}"></i>{1}</span>'.format(s, e(t)) for s, t in key)
    return ("<!doctype html><html lang=\"en-GB\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>Sitting calendar · CitizenGO staff</title>"
            "<link href=\"https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&display=swap\" rel=\"stylesheet\">"
            "<style>body{font-family:Roboto,-apple-system,'Segoe UI',sans-serif;color:#20242a;margin:0}/*__BRAND_CSS__*/" + CSS + "</style></head><body>" +
            brand.header(eyebrow, "When each legislature sits") +
            '<div class="sc-legs" id="sc-legs"></div>'
            '<div class="sc-panel"><h3>The next four months <span class="sc-s" id="sc-range"></span></h3>'
            '<div class="sc-scroll" id="sc-grid"></div><div class="sc-key">' + keys + '</div><div id="sc-detail" class="sc-s">'
            'Click a day for its details.</div></div>'
            '<div class="sc-panel"><h3>Recesses ahead</h3><div id="sc-rec"></div></div>' + foot +
            "<noscript><p class=\"sc-foot\">The calendar is drawn in the browser from today's date and needs JavaScript.</p></noscript>"
            "<script>window.SC = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + ";\n" + JS + "</script></body></html>")


def build(site_dir, conn, today=None):
    from src import brand, home_page
    data = calendar_data(conn, today)
    page = page_html(data, "Sitting calendar · five legislatures", _foot(data))
    path = os.path.join(site_dir, "sittings.html")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(brand.inject(page), "sittings.html"))
    return path
