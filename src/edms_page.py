"""The staff site's early day motions page (26 October 2026): every Commons
early day motion of the current session on our issues, in the site's card
style (src/petitions_page.py, src/questions_page.py).

    build(site_dir, conn, area_labels) -> path of site_dir/edms.html

Each card: the motion's title, linked to edm.parliament.uk; its primary
sponsor, linked to their Politician Profile (/politicians/mps/<id>.html) with
the party tag (src/parties.py); the date tabled; the signature count with a
sparkline of signatures over time; signatures in the last seven days; every
signatory with their party colour, expandable; and its status (withdrawn, a
prayer against a negative statutory instrument, an amendment). Sort by most
signatures, newest or fastest growing (most signatures in the last seven
days); filter by issue area, the sponsor's party and a search. Counts at the
top.

Source, all collected by tools/pull_edms.py from UK Parliament's Oral
Questions and Motions API: the edms and edm_signatories tables. The sparkline
and every "last seven days" figure are drawn in the browser from each
signatory's own signing time (CreatedWhen), against the viewer's today, so
the page never goes stale between deploys; the weekly counts in
edm_signatures (run_weekly.sweep_edms) cover only motions the sweep terms
found and only from the week we first saw them, so they are not used here.
Migration-only motions are left out, as everywhere. Withdrawn signatures are
not counted or listed. Nothing is scored: a card is here because
src/filter.py matched its title, text or SI.
"""

from __future__ import annotations

import datetime
import html
import json
import os

HIDDEN = (11,)


def e(text):
    return html.escape(str(text if text is not None else ""), quote=True)


def _day(iso):
    try:
        return datetime.date.fromisoformat(str(iso)[:10]).strftime("%-d %b %Y")
    except (TypeError, ValueError):
        return ""


def _areas(raw):
    try:
        return [int(a) for a in json.loads(raw or "[]")]
    except (TypeError, ValueError):
        return []


def _rows(conn, sql, args=()):
    cur = conn.execute(sql, args)
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def motions(conn, labels, hidden=None):
    """The page's rows: one per motion on our issues, signatories oldest first.
    A motion the session judge scored 0 (src/loose.py) goes to `hidden`."""
    from src import loose
    found = loose.verdicts(conn)
    signed = {}
    for s in _rows(conn, "SELECT edm_id, member_id, name, party, sponsoring_order, signed FROM edm_signatories "
                         "WHERE COALESCE(withdrawn, 0) = 0 ORDER BY signed, sponsoring_order"):
        signed.setdefault(s["edm_id"], []).append(
            [s["member_id"], s["name"] or "", s["party"] or "", (s["signed"] or "")[:10], s["sponsoring_order"] or 0])
    out = []
    for m in _rows(conn, "SELECT * FROM edms ORDER BY date_tabled DESC, id DESC"):
        areas = _areas(m["areas"])
        if not [a for a in areas if a not in HIDDEN]:
            continue
        if loose.set_aside(found, "edms", m["id"], hidden, m["title"], m["url"]):
            continue
        s = signed.get(m["id"], [])
        out.append({
            "i": m["id"], "u": m["uin"] or "", "t": m["title"] or "", "x": m["motion_text"] or "", "url": m["url"],
            "d": m["date_tabled"] or "", "sp": [m["member_id"], m["sponsor"] or "", m["party"] or ""],
            "n": len(s) if s else (m["signatures"] or 0), "ar": [str(labels.get(a, a)) for a in areas],
            "st": "withdrawn" if m["status"] == "Withdrawn" else "", "pr": m["prayer_si"] or "",
            "am": m["amendment_to"], "s": s})
    return out


CSS = """
.ed-kpis { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:.6rem; margin-bottom:1rem; }
.ed-kpis div { background:#fff; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; padding:.7rem .9rem; }
.ed-kpis b { display:block; font:900 1.6rem/1.1 Roboto, sans-serif; color:#20242a; font-variant-numeric:tabular-nums; }
.ed-kpis div > span { font-size:.8rem; color:#5F6670; }
.ed-bar { display:flex; flex-wrap:wrap; gap:.5rem; align-items:center; background:#fff; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; padding:.55rem .7rem; margin-bottom:1rem; }
.ed-seg { display:inline-flex; background:#EEF1F6; border-radius:999px; padding:3px; gap:2px; }
.ed-seg button { border:0; background:none; font:700 .8rem Roboto, sans-serif; color:#5F6670; padding:.45rem .75rem; border-radius:999px; cursor:pointer; }
.ed-seg button.on { background:#fff; color:#4285f4; box-shadow:0 1px 2px #0002; }
.ed-bar select, .ed-bar input { font:500 .84rem Roboto, sans-serif; border:1.5px solid #D6E4FD; border-radius:999px; padding:.42rem .85rem; background:#fff; }
.ed-bar input { flex:1; min-width:12rem; }
.ed-list { display:grid; gap:.7rem; }
.ed-c { background:#fff; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; padding:.85rem 1rem; display:grid; grid-template-columns:minmax(0,1fr) 11rem; gap:.4rem 1rem; }
.ed-c.withdrawn { opacity:.75; }
.ed-c a.t { font:700 1rem/1.3 Roboto, sans-serif; color:#20242a; text-decoration:none; }
.ed-c a.t:hover { color:#2F6FE0; }
.ed-meta { font-size:.8rem; color:#5F6670; display:flex; flex-wrap:wrap; gap:.25rem .6rem; align-items:center; }
.ed-meta a { color:#20242a; font-weight:700; text-decoration:none; }
.ed-meta a:hover { color:#2F6FE0; }
.ed-num { grid-row:1 / span 2; grid-column:2; text-align:right; display:grid; gap:.2rem; align-content:start; }
.ed-n { font:900 1.5rem/1 Roboto, sans-serif; color:#20242a; font-variant-numeric:tabular-nums; }
.ed-n small { font:500 .74rem Roboto, sans-serif; color:#5F6670; }
.ed-g { font:700 .78rem Roboto, sans-serif; color:#1B7F3B; }
.ed-g.zero { color:#8A9097; font-weight:500; }
.ed-tag { font:700 .66rem/1 Roboto, sans-serif; letter-spacing:.04em; padding:.3rem .45rem; border-radius:999px; background:#EEF1F6; color:#5F6670; white-space:nowrap; }
.ed-tag.withdrawn { background:#FDE7E7; color:#B80000; } .ed-tag.prayer { background:#FFF3CD; color:#7A5B00; } .ed-tag.amend { background:#E8F0FE; color:#2F6FE0; }
.ed-who { grid-column:1 / -1; font-size:.8rem; line-height:1.9; color:#20242a; }
.ed-who a { color:#20242a; text-decoration:none; margin-right:.55rem; white-space:nowrap; }
.ed-who a:hover { color:#2F6FE0; }
.ed-who button, .ed-c details summary { font:700 .76rem Roboto, sans-serif; color:#2F6FE0; background:none; border:0; cursor:pointer; padding:0; }
.ed-c details { grid-column:1 / -1; font-size:.84rem; color:#3A4048; }
.ed-c details p { margin:.4rem 0 0; max-width:60rem; }
.ed-s { font-size:.76rem; color:#5F6670; }
.ed-empty { color:#5F6670; font-size:.9rem; }
.ed-foot { color:#8A9097; font-size:.78rem; margin-top:1rem; max-width:52rem; }
@media (max-width: 760px) { .ed-kpis { grid-template-columns:repeat(2,minmax(0,1fr)); } .ed-c { grid-template-columns:1fr; } .ed-num { grid-row:auto; grid-column:1; text-align:left; } }
"""

JS = r"""
(function(){
  var D = window.ED, sort = 'most', q = '', area = '', party = '', open = {};
  var DAY = 864e5, today = new Date(), t0 = new Date(today.getFullYear(), today.getMonth(), today.getDate());
  function iso(d){ return d.getFullYear() + '-' + ('0' + (d.getMonth() + 1)).slice(-2) + '-' + ('0' + d.getDate()).slice(-2); }
  var weekAgo = iso(new Date(t0.getTime() - 6 * DAY));
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function f(n){ return Number(n || 0).toLocaleString('en-GB'); }
  function day(s){ if (!s) return ''; var d = new Date(s + 'T12:00:00'); return d.toLocaleDateString('en-GB', {day:'numeric', month:'short', year:'numeric'}); }
  function mp(id, name, p){ return id ? '<a href="/politicians/mps/' + esc(id) + '.html">' + ptag(p) + esc(name) + '</a>' : ptag(p) + esc(name); }
  D.rows.forEach(function(m){ m.w = m.s.filter(function(s){ return s[3] >= weekAgo; }).length; });
  // Cumulative signatures, one point a week from the day tabled to today.
  function spark(m){
    var dates = m.s.map(function(s){ return s[3]; }).filter(Boolean);
    if (!m.d || dates.length < 2) return '';
    var start = new Date(m.d + 'T12:00:00').getTime(), weeks = Math.max(1, Math.ceil((t0.getTime() - start) / (7 * DAY))), pts = [];
    for (var k = 0; k <= weeks; k++) { var cut = iso(new Date(Math.min(start + k * 7 * DAY, t0.getTime())));
      pts.push(dates.filter(function(x){ return x <= cut; }).length); }
    var w = 160, h = 34, mx = Math.max.apply(0, pts) || 1;
    var xy = pts.map(function(v, i){ return (i * (w - 2) / Math.max(1, pts.length - 1) + 1).toFixed(1) + ',' + (h - 2 - v / mx * (h - 4)).toFixed(1); }).join(' ');
    return '<svg width="100%" height="' + h + '" viewBox="0 0 ' + w + ' ' + h + '" preserveAspectRatio="none" aria-label="Signatures since ' + esc(day(m.d)) + '">' +
      '<polyline fill="none" stroke="#4285f4" stroke-width="2" vector-effect="non-scaling-stroke" points="' + xy + '"/></svg>';
  }
  function card(m){
    var tags = (m.st === 'withdrawn' ? '<span class="ed-tag withdrawn">WITHDRAWN</span>' : '') +
      (m.pr ? '<span class="ed-tag prayer" title="' + esc(m.pr) + '">PRAYER</span>' : '') + (m.am ? '<span class="ed-tag amend">AMENDMENT</span>' : '');
    var shown = open[m.i] ? m.s : m.s.slice(0, 10);
    var who = m.s.length ? '<div class="ed-who"><span class="ed-s">Signed by </span>' + shown.map(function(s){ return mp(s[0], s[1], s[2]); }).join('') +
      (m.s.length > 10 ? '<button data-more="' + m.i + '">' + (open[m.i] ? 'Show fewer' : 'Show all ' + f(m.s.length)) + '</button>' : '') + '</div>' : '';
    return '<div class="ed-c ' + m.st + '"><div><a class="t" href="' + esc(m.url) + '" target="_blank" rel="noopener">' + esc(m.t) + ' ↗</a></div>' +
      '<div class="ed-num"><span class="ed-n">' + f(m.n) + ' <small>signature' + (m.n === 1 ? '' : 's') + '</small></span>' + spark(m) +
      '<span class="ed-g' + (m.w ? '' : ' zero') + '">' + (m.w ? '+' + f(m.w) + ' in the last 7 days' : 'none in the last 7 days') + '</span></div>' +
      '<div class="ed-meta"><span>EDM ' + esc(m.u) + '</span><span>' + mp(m.sp[0], m.sp[1], m.sp[2]) + '</span><span>tabled ' + esc(day(m.d)) + '</span>' +
      '<span>' + esc(m.ar.join(', ')) + '</span>' + tags + '</div>' + who +
      (m.x ? '<details><summary>Motion text</summary><p>' + esc(m.x) + '</p>' + (m.pr ? '<p class="ed-s">Prays against: ' + esc(m.pr) + '</p>' : '') + '</details>' : '') + '</div>';
  }
  function draw(){
    var rows = D.rows.filter(function(m){
      return (!area || m.ar.indexOf(area) >= 0) && (!party || m.sp[2] === party) &&
        (!q || (m.t + ' ' + m.x + ' ' + m.u + ' ' + m.sp[1] + ' ' + m.s.map(function(s){ return s[1]; }).join(' ')).toLowerCase().indexOf(q) >= 0); });
    rows.sort(sort === 'new' ? function(a, b){ return a.d < b.d ? 1 : a.d > b.d ? -1 : b.i - a.i; } :
      sort === 'fast' ? function(a, b){ return b.w - a.w || b.n - a.n; } : function(a, b){ return b.n - a.n || (a.d < b.d ? 1 : -1); });
    document.getElementById('ed-list').innerHTML = rows.map(card).join('') || '<p class="ed-empty">No motion matches.</p>';
    document.getElementById('ed-count').textContent = rows.length + ' of ' + D.rows.length;
  }
  document.getElementById('ed-week').textContent = f(D.rows.reduce(function(t, m){ return t + m.w; }, 0));
  document.getElementById('ed-sort').addEventListener('click', function(ev){ var b = ev.target.closest('button'); if (!b) return;
    [].forEach.call(this.querySelectorAll('button'), function(x){ x.classList.toggle('on', x === b); }); sort = b.dataset.v; draw(); });
  document.getElementById('ed-q').addEventListener('input', function(){ q = this.value.toLowerCase(); draw(); });
  document.getElementById('ed-area').addEventListener('change', function(){ area = this.value; draw(); });
  document.getElementById('ed-party').addEventListener('change', function(){ party = this.value; draw(); });
  document.getElementById('ed-list').addEventListener('click', function(ev){ var b = ev.target.closest('button[data-more]'); if (!b) return;
    open[b.dataset.more] = !open[b.dataset.more]; draw(); });
  draw();
})();
"""


def build(site_dir, conn, area_labels=None):
    from src import brand, home_page, loose, parties
    labels = area_labels or {}
    hidden = []
    rows = motions(conn, labels, hidden)
    seen = (conn.execute("SELECT MAX(seen), MIN(session_start) FROM edms").fetchone() or (None, None))
    since = seen[1]
    signers = {s[0] for m in rows for s in m["s"]}
    kpis = [(str(len(rows)), "motions on our issues this session"),
            ("{0:,}".format(sum(m["n"] for m in rows)), "signatures on them"),
            ("{0:,}".format(len(signers)), "MPs who signed one"),
            ('<span id="ed-week">0</span>', "signatures in the last 7 days")]
    issues = sorted({a for m in rows for a in m["ar"]})
    sponsor_parties = sorted({m["sp"][2] for m in rows if m["sp"][2]})
    eyebrow = "Early day motions · session from {0}{1}".format(
        e(_day(since)) if since else "?", " · as of " + e(_day(seen[0])) if seen[0] else "")
    page = ("<!doctype html><html lang=\"en-GB\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>Early day motions · CitizenGO staff</title>"
            "<link href=\"https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&display=swap\" rel=\"stylesheet\">"
            "<style>body{font-family:Roboto,-apple-system,'Segoe UI',sans-serif;color:#20242a;margin:0}/*__BRAND_CSS__*//*__PARTY_CSS__*/" + CSS +
            "</style></head><body>" + brand.header(eyebrow, "Early day motions on our issues") +
            '<div class="ed-kpis">' + "".join('<div><b>{0}</b><span>{1}</span></div>'.format(n, e(t)) for n, t in kpis) + '</div>'
            '<div class="ed-bar"><div class="ed-seg" id="ed-sort"><button data-v="most" class="on">Most signatures</button>'
            '<button data-v="new">Newest</button><button data-v="fast">Fastest growing</button></div>'
            '<select id="ed-area" aria-label="Issue"><option value="">All issues</option>' +
            "".join('<option>{0}</option>'.format(e(a)) for a in issues) + '</select>'
            '<select id="ed-party" aria-label="Sponsor\'s party"><option value="">Any sponsor\'s party</option>' +
            "".join('<option>{0}</option>'.format(e(p)) for p in sponsor_parties) + '</select>'
            '<input id="ed-q" type="search" placeholder="Find a motion, sponsor or signatory" aria-label="Find a motion">'
            '<span class="ed-s" id="ed-count"></span></div>'
            '<div class="ed-list" id="ed-list">' + ('' if rows else '<p class="ed-empty">No early day motion on our issues collected yet.</p>') + '</div>' +
            loose.hidden_html(hidden, "motion") +
            '<p class="ed-foot">Every Commons early day motion of the session whose title, text or prayed-against instrument matches our '
            'issue taxonomy, from UK Parliament\'s Oral Questions and Motions API. Signatures count every name not withdrawn, sponsors included; '
            'the line shows them building week by week from the day the motion was tabled, and "the last 7 days" counts from today. '
            'A prayer asks for a negative statutory instrument to be annulled. Migration-only motions are left out.</p>'
            "<script>/*__PARTY_JS__*/\nwindow.ED = " + json.dumps({"rows": rows}, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") +
            ";" + JS + "</script></body></html>")
    path = os.path.join(site_dir, "edms.html")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(brand.inject(parties.inject(page)), "edms.html"))
    return path
