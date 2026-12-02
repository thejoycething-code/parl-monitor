"""Coverage and data health (Christopher, 26 October 2026: "Build 16. Add to
the same area where the Index is linked"): what the monitor reads, when each
source last ran, the gaps it recorded, and how much each part of the store
holds.

    build(site_dir, conn) -> path of site_dir/coverage.html

From the store only: source_runs (each job's last run and note), gaps (every
[gap] line a run recorded, by feed), and row counts and newest dates for the
tables the staff pages are built from. How old a run is, and so whether it is
late, is worked out in the browser from today's date, so the page stays true
between builds. Linked from the sidebar footer, beside Index.
"""

from __future__ import annotations

import datetime
import html
import json
import os

e = lambda t: html.escape(str(t if t is not None else ""), quote=True)       # noqa: E731

GAP_DAYS = 14
# (table, what it is, the column holding its newest date, or None)
TABLES = (
    ("items", "Tracked items (questions, events, statements, judgments)", "event_date"),
    ("bills_board", "Bills on the board", "last_update"),
    ("bill_amendments", "Amendments to tracked bills", "last_seen"),
    ("uk_petitions", "UK Parliament petitions", "last_seen"),
    ("pq_awaiting", "Written questions awaiting an answer", "seen"),
    ("govuk_docs", "GOV.UK documents on our issues", "last_seen"),
    ("edm_signatures", "Early day motion signature counts", "edition"),
    ("members", "Members of both Houses", None),
    ("member_post", "Members' posts (government, committees, parties)", None),
    ("seat_results", "General election and by-election results", "poll_date"),
    ("seat_info", "Seat facts from Wikipedia", None),
    ("council", "Councils", None),
    ("councillors", "Councillors", "next_election"),
    ("local_results", "Local election results by ward", "election"),
    ("sitting_calendar", "Sitting calendar (recesses, plenaries, Chamber days)", "fetched_at"),
    ("sp_agenda", "Holyrood forward business", "dated"),
    ("sd_agenda", "Senedd forward business", "dated"),
    ("ni_agenda", "NI Assembly committee business", "dated"),
)


def _rows(conn, sql, args=()):
    try:
        return conn.execute(sql, args).fetchall()
    except Exception:                                       # noqa: BLE001
        return []


def collect(conn, today=None):
    today = today or datetime.date.today()
    runs = [{"s": s, "r": (r or "")[:19], "n": n or ""} for s, r, _rid, n in _rows(
        conn, "SELECT source, last_run, run_id, note FROM source_runs ORDER BY source")]
    since = (today - datetime.timedelta(days=GAP_DAYS)).isoformat()
    gaps = {}
    for edition, feed, detail in _rows(conn, "SELECT edition, feed, detail FROM gaps WHERE edition >= ? ORDER BY edition DESC", (since,)):
        g = gaps.setdefault(feed, {"f": feed, "n": 0, "last": edition, "ex": []})
        g["n"] += 1
        if len(g["ex"]) < 3 and detail not in g["ex"]:
            g["ex"].append(detail[:240])
    tables = []
    for name, what, col in TABLES:
        n = _rows(conn, "SELECT COUNT(*) FROM {0}".format(name))
        if not n:
            tables.append({"t": name, "w": what, "n": None, "d": None})
            continue
        newest = _rows(conn, "SELECT MAX({0}) FROM {1}".format(col, name))[0][0] if col else None
        tables.append({"t": name, "w": what, "n": n[0][0], "d": str(newest)[:10] if newest else None})
    from src import access_requests as ar
    asks = ar.load()
    return {"runs": runs, "gaps": ar.tag(sorted(gaps.values(), key=lambda g: (-g["n"], g["f"])), asks), "tables": tables,
            "access": asks, "gap_days": GAP_DAYS, "built": today.isoformat()}


CSS = """
.cv-bar { display:flex; flex-wrap:wrap; gap:.5rem; align-items:center; background:#fff; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; padding:.55rem .7rem; margin-bottom:1rem; }
.cv-bar input { flex:1; min-width:14rem; font:500 .86rem Roboto, sans-serif; border:1.5px solid #D6E4FD; border-radius:999px; padding:.45rem .9rem; }
.cv-kpis { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:.75rem; margin-bottom:1rem; }
.cv-kpis div { background:#fff; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; padding:.75rem .9rem; } .cv-kpis b { display:block; font:900 1.5rem Roboto, sans-serif; } .cv-kpis span { color:#5F6670; font-size:.82rem; }
.cv-card { background:#fff; border-radius:16px; box-shadow:0 1px 3px #2B2F3314; padding:1rem 1.15rem; margin-bottom:1rem; overflow-x:auto; }
.cv-card h3 { margin:0 0 .5rem; font:900 1.05rem Roboto, sans-serif; } .cv-card h3 span { font:500 .8rem Roboto, sans-serif; color:#8A9097; margin-left:.4rem; }
table.cv { border-collapse:collapse; width:100%; font-size:.86rem; } .cv th { font:700 .66rem Roboto, sans-serif; letter-spacing:.08em; text-transform:uppercase; color:#8A9097; text-align:left; padding:.55rem .6rem; border-bottom:1px solid #E3E8F0; }
.cv td { padding:.5rem .6rem; border-bottom:1px solid #EEF1F6; vertical-align:top; } .cv td.n { text-align:right; font-variant-numeric:tabular-nums; }
.cv-ok, .cv-late, .cv-old, .cv-none { font:700 .7rem Roboto, sans-serif; border-radius:999px; padding:.12rem .5rem; white-space:nowrap; }
.cv-ok { background:#E6F4EA; color:#137333; } .cv-late { background:#FFF3CD; color:#8a5a00; } .cv-old { background:#FCEBEA; color:#B23A35; } .cv-none { background:#EEF1F6; color:#5F6670; }
.cv-wait { font:700 .7rem Roboto, sans-serif; border-radius:999px; padding:.12rem .5rem; white-space:nowrap; background:#E8F0FE; color:#1A56C4; margin-left:.35rem; }
.cv-ex { color:#5F6670; font-size:.8rem; margin-top:.2rem; } .cv-note { color:#8A9097; font-size:.8rem; }
@media (max-width: 800px) { .cv-kpis { grid-template-columns:1fr 1fr; } }
"""

JS = r"""
(function(){
  var D = window.CV, q = document.getElementById('cv-q');
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  var today = new Date(); today.setHours(0, 0, 0, 0);
  function age(iso){ if (!iso) return null; var p = iso.slice(0, 10).split('-'); var d = new Date(+p[0], +p[1] - 1, +p[2]); return Math.round((today - d) / 864e5); }
  function chip(days){ if (days == null) return '<span class="cv-none">never</span>';
    var c = days <= 8 ? 'cv-ok' : days <= 15 ? 'cv-late' : 'cv-old';
    return '<span class="' + c + '">' + (days === 0 ? 'today' : days === 1 ? 'yesterday' : days + ' days ago') + '</span>'; }
  function draw(){
    var qq = (q.value || '').toLowerCase();
    var runs = D.runs.filter(function(r){ return !qq || (r.s + ' ' + r.n).toLowerCase().indexOf(qq) >= 0; })
      .sort(function(a, b){ return (age(b.r) || 1e9) - (age(a.r) || 1e9); });
    var late = D.runs.filter(function(r){ var a = age(r.r); return a == null || a > 8; }).length;
    document.getElementById('cv-k').innerHTML = '<div><b>' + D.runs.length + '</b><span>sources with a recorded run</span></div><div><b>' + late + '</b><span>last ran more than 8 days ago</span></div>' +
      '<div><b>' + D.gaps.length + '</b><span>feeds with gaps in the last ' + D.gap_days + ' days</span></div><div><b>' + D.gaps.reduce(function(a, g){ return a + g.n; }, 0).toLocaleString('en-GB') + '</b><span>gap lines in the last ' + D.gap_days + ' days</span></div>';
    document.getElementById('cv-runs').innerHTML = '<table class="cv"><tr><th>Source</th><th>Last run</th><th></th><th>Note</th></tr>' + runs.map(function(r){
      return '<tr><td><b>' + esc(r.s) + '</b></td><td>' + esc(r.r ? r.r.slice(0, 10) : '') + '</td><td>' + chip(age(r.r)) + '</td><td class="cv-note">' + esc(r.n) + '</td></tr>'; }).join('') + '</table>';
    var gaps = D.gaps.filter(function(g){ return !qq || (g.f + ' ' + g.ex.join(' ')).toLowerCase().indexOf(qq) >= 0; });
    document.getElementById('cv-gaps').innerHTML = gaps.length ? '<table class="cv"><tr><th>Feed</th><th class="n">Gap lines</th><th>Latest</th><th>Examples</th></tr>' + gaps.map(function(g){
      return '<tr><td><b>' + esc(g.f) + '</b>' + (g.pending ? '<span class="cv-wait">access pending</span>' : '') + '</td><td class="n">' + g.n.toLocaleString('en-GB') + '</td><td>' + esc(g.last) + '</td><td>' + g.ex.map(function(x){ return '<div class="cv-ex">' + esc(x) + '</div>'; }).join('') + '</td></tr>'; }).join('') + '</table>'
      : '<p class="cv-note">No gaps recorded' + (qq ? ' matching the search' : '') + '.</p>';
    var asks = (D.access || []).filter(function(a){ return !qq || (a.cc + ' ' + a.what + ' ' + a.hosts.join(' ') + ' ' + a.note).toLowerCase().indexOf(qq) >= 0; });
    document.getElementById('cv-access').innerHTML = asks.length ? '<table class="cv"><tr><th>What</th><th>Asked</th><th>Last chased</th><th>With</th></tr>' + asks.map(function(a){
      return '<tr><td><b>' + esc(a.what) + '</b><span class="cv-wait">access pending</span><div class="cv-ex">' + esc(a.hosts.join(', ')) + '</div><div class="cv-ex">' + esc(a.note) + '</div></td><td>' + esc(a.asked) + '</td><td>' + esc(a.last) + '</td><td class="cv-note">' + esc(a["with"]) + '</td></tr>'; }).join('') + '</table>'
      : '<p class="cv-note">No access requests pending' + (qq ? ' matching the search' : '') + '.</p>';
    document.getElementById('cv-tables').innerHTML = '<table class="cv"><tr><th>What</th><th>Table</th><th class="n">Rows</th><th>Newest</th></tr>' + D.tables.map(function(t){
      return '<tr><td>' + esc(t.w) + '</td><td class="cv-note">' + esc(t.t) + '</td><td class="n">' + (t.n == null ? '<span class="cv-none">missing</span>' : t.n.toLocaleString('en-GB')) + '</td><td>' + esc(t.d || '') + '</td></tr>'; }).join('') + '</table>';
  }
  q.addEventListener('input', draw); draw();
})();
"""


def page(data, eyebrow="Coverage", hint="e.g. NI, Holyrood, petitions"):
    """The page for any collect()-shaped data: the UK's, and each country
    edition's (src/country_coverage_page.py, 28 October 2026)."""
    from src import brand
    return ("<!doctype html><html lang=\"en-GB\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
            "<title>Data health · CitizenGO staff</title><link href=\"https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&display=swap\" rel=\"stylesheet\">"
            "<style>body{font-family:Roboto,-apple-system,'Segoe UI',sans-serif;color:#20242a;margin:0}/*__BRAND_CSS__*/" + CSS + "</style></head><body>" +
            brand.header(e(eyebrow), "Data health") +
            '<div class="cv-kpis" id="cv-k"></div>'
            '<div class="cv-bar"><input id="cv-q" type="search" placeholder="Filter sources and gaps, ' + e(hint) + '" aria-label="Filter"></div>'
            '<div class="cv-card"><h3>Sources<span>when each job last ran; over 8 days is late</span></h3><div id="cv-runs"></div></div>'
            '<div class="cv-card"><h3>Gaps<span>what a run could not read, by feed, last {0} days</span></h3><div id="cv-gaps"></div></div>'
            '<div class="cv-card"><h3>Access pending<span>sites we asked for access; not read until they answer</span></h3><div id="cv-access"></div></div>'
            '<div class="cv-card"><h3>What the store holds<span>row counts and newest dates, as built {1}</span></h3><div id="cv-tables"></div></div>'
            '<p class="cv-note">A gap is a source the monitor tried and could not read in full (a site refusing us, a changed page, an unanswered robots.txt). '
            'It is recorded, never guessed around. Built from the store\'s source_runs and gaps tables.</p>'.format(data["gap_days"], e(data["built"])) +
            "<script>window.CV = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + ";" + JS + "</script></body></html>")


def build(site_dir, conn):
    from src import brand, home_page
    path = os.path.join(site_dir, "coverage.html")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(brand.inject(page(collect(conn))), "coverage.html"))
    return path
