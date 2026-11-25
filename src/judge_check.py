"""The five-minute monthly check (F4, Chris, 22 November 2026).

"Once a month, 20 random items on one page for you to mark right or wrong.
The score is tracked over time." A simple measure of whether the monitor is
getting better.

* The page, partner_site/check.html, is built by every deploy. Its 20 items
  are drawn from the judge's banked verdicts of the last 35 days with a seed
  of the month, so the same 20 stay on the page all month.
* Right / Wrong go to /api/marks (kind "check", period YYYY-MM). The deploy
  pulls every mark into data/marks/marks.json; the history table reads it,
  and the Monday publish gives the marks to the judge evaluation
  (src/evalbank.ingest_site_marks).
* On the first deploy of a month the Today page gets one line saying the
  check is ready (marker data/marks/check-<YYYY-MM>.announced).
"""

from __future__ import annotations

import datetime
import html
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIZE = 20
WINDOW_DAYS = 35


def e(text):
    return html.escape("" if text is None else str(text), quote=True)


def month_of(day):
    return day.strftime("%Y-%m")


def pick(conn, today, size=SIZE):
    """The month's items: dicts with id, title, url, score, why, feed."""
    from src import evalbank
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'judge_verdicts'").fetchone():
        return []
    conn.row_factory = __import__("sqlite3").Row
    first = (today - datetime.timedelta(days=WINDOW_DAYS)).isoformat()
    rows = conn.execute("SELECT * FROM judge_verdicts WHERE week >= ? AND mode != 'stub' AND score IS NOT NULL "
                        "ORDER BY week, item_id", (first,)).fetchall()
    if not rows:
        return []
    chosen = evalbank.pick_sample(rows, size, seed=month_of(today))
    urls = {}
    ids = [r["item_id"] for r in chosen]
    for i in range(0, len(ids), 400):
        chunk = ids[i:i + 400]
        for r in conn.execute("SELECT id, url FROM items WHERE id IN ({0})".format(",".join("?" * len(chunk))), chunk):
            urls[r[0]] = r[1]
    return [{"id": r["item_id"], "title": r["title"] or r["item_id"], "url": urls.get(r["item_id"]),
             "score": r["score"], "why": r["why"] or "", "feed": r["feed"] or "", "week": r["week"]}
            for r in chosen]


def history(marks_path):
    """[(month, right, wrong)] oldest first, from data/marks/marks.json."""
    try:
        with open(marks_path, encoding="utf-8") as handle:
            marks = (json.load(handle) or {}).get("marks") or []
    except (OSError, ValueError):
        return []
    by = {}
    for m in marks:
        if m.get("kind") != "check":
            continue
        r = by.setdefault(m.get("period") or "?", [0, 0])
        r[0 if m.get("v") == "right" else 1] += 1
    return [(k, v[0], v[1]) for k, v in sorted(by.items())]


CSS = """
.ck-wrap { max-width:60rem; }
.ck-h { display:grid; grid-template-columns:repeat(auto-fill,minmax(9rem,1fr)); gap:.6rem; margin:0 0 1rem; }
.ck-h div { background:#fff; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; padding:.7rem .9rem; }
.ck-h b { display:block; font:900 1.5rem/1.1 Roboto, sans-serif; color:#20242a; }
.ck-h span { font-size:.8rem; color:#5F6670; }
.ck-i { background:#fff; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; padding:.75rem .95rem; margin-bottom:.55rem; display:grid; grid-template-columns:minmax(0,1fr) auto; gap:.3rem 1rem; align-items:start; }
.ck-i a.t { font:700 .95rem/1.35 Roboto, sans-serif; color:#20242a; text-decoration:none; overflow-wrap:anywhere; }
.ck-i a.t:hover { color:#2F6FE0; }
.ck-s { font-size:.8rem; color:#5F6670; grid-column:1; }
.ck-b { grid-row:1 / span 2; grid-column:2; display:flex; gap:.35rem; }
.ck-b button { font:700 .8rem Roboto, sans-serif; border:1.5px solid #D6E4FD; background:#fff; color:#2F6FE0; border-radius:999px; padding:.4rem .8rem; cursor:pointer; }
.ck-b button.on.right { background:#1B7F3B; border-color:#1B7F3B; color:#fff; }
.ck-b button.on.wrong { background:#C5221F; border-color:#C5221F; color:#fff; }
.ck-n { font-size:.88rem; color:#5F6670; margin:0 0 .8rem; }
.ck-t { border-collapse:collapse; font-size:.85rem; margin-top:.4rem; }
.ck-t td, .ck-t th { padding:.3rem .7rem; border-bottom:1px solid #E4E8EE; text-align:left; }
.ck-foot { color:#8A9097; font-size:.78rem; margin-top:1.2rem; }
@media (max-width: 600px) { .ck-i { grid-template-columns:1fr; } .ck-b { grid-row:auto; grid-column:1; } }
"""

JS = r"""
(function(){
  var P = window.CK, marks = {};
  function paint(){ var n = 0, right = 0;
    [].forEach.call(document.querySelectorAll('.ck-i'), function(d){ var m = (marks[d.dataset.id] || {}).v || '';
      if (m) n++; if (m === 'right') right++;
      d.querySelector('.right').classList.toggle('on', m === 'right'); d.querySelector('.wrong').classList.toggle('on', m === 'wrong'); });
    document.getElementById('ck-n').textContent = n + ' of ' + P.size + ' marked' + (n ? ' · ' + Math.round(100 * right / n) + '% right so far' : ''); }
  function send(key, v, title){
    fetch('/api/marks?kind=check&period=' + P.month, {method: 'POST', credentials: 'same-origin',
      headers: {'Content-Type': 'application/json'}, body: JSON.stringify({key: key, v: v, title: title})})
      .then(function(r){ return r.json(); }).then(function(j){ marks = j.marks || marks; paint(); })
      .catch(function(){ document.getElementById('ck-n').textContent = 'Not saved: check the connection and try again.'; });
  }
  [].forEach.call(document.querySelectorAll('.ck-i'), function(d){
    ['right', 'wrong'].forEach(function(v){ d.querySelector('.' + v).addEventListener('click', function(){
      send(d.dataset.id, (marks[d.dataset.id] || {}).v === v ? '' : v, d.dataset.t); }); }); });
  fetch('/api/marks?kind=check&period=' + P.month, {credentials: 'same-origin'}).then(function(r){ return r.json(); })
    .then(function(j){ marks = j.marks || {}; paint(); }).catch(paint);
})();
"""


def render(items, month, past):
    from src import brand
    label = datetime.date.fromisoformat(month + "-01").strftime("%B %Y")
    rows = []
    for it in items:
        title = '<a class="t" href="{0}" target="_blank" rel="noopener">{1} ↗</a>'.format(e(it["url"]), e(it["title"])) \
            if it.get("url") else '<span class="t">{0}</span>'.format(e(it["title"]))
        rows.append('<div class="ck-i" data-id="{id}" data-t="{t}"><div>{title}</div>'
                    '<div class="ck-b"><button type="button" class="right">Right</button>'
                    '<button type="button" class="wrong">Wrong</button></div>'
                    '<div class="ck-s">Judge: {score}/3 · {why} · {feed}, week of {week}</div></div>'.format(
                        id=e(it["id"]), t=e((it["title"] or "")[:300]), title=title, score=e(it["score"]),
                        why=e(it["why"] or "no reason recorded"), feed=e(it["feed"]), week=e(it["week"])))
    hist = [(m, r, w) for m, r, w in past if r + w]
    kpis = []
    if hist:
        m, r, w = hist[-1]
        kpis.append(("{0}%".format(round(100 * r / (r + w))), "right in " + m))
        if len(hist) > 1:
            pm, pr, pw = hist[-2]
            kpis.append(("{0}%".format(round(100 * pr / (pr + pw))), "right in " + pm))
        kpis.append((str(sum(r + w for _m, r, w in hist)), "items checked so far"))
    table = ""
    if hist:
        table = ('<h3>Score by month</h3><table class="ck-t"><tr><th>Month</th><th>Right</th><th>Wrong</th><th>Score</th></tr>' +
                 "".join("<tr><td>{0}</td><td>{1}</td><td>{2}</td><td>{3}%</td></tr>".format(
                     e(m), r, w, round(100 * r / (r + w))) for m, r, w in reversed(hist)) + "</table>")
    body = "".join(rows) or '<p class="ck-n">No banked verdicts in the last {0} days to check.</p>'.format(WINDOW_DAYS)
    page = ("<!doctype html><html lang=\"en-GB\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>Monthly check · CitizenGO staff</title>"
            "<link href=\"https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&display=swap\" rel=\"stylesheet\">"
            "<style>body{font-family:Roboto,-apple-system,'Segoe UI',sans-serif;color:#20242a;margin:0}/*__BRAND_CSS__*/" + CSS +
            "</style></head><body>" + brand.header("Monthly check · " + e(label), "Was the monitor right?") +
            '<div class="ck-wrap">' +
            ('<div class="ck-h">' + "".join('<div><b>{0}</b><span>{1}</span></div>'.format(e(a), e(b)) for a, b in kpis) + '</div>' if kpis else "") +
            '<p class="ck-n" id="ck-n"></p>' + body + table +
            '<p class="ck-foot">{0} items the free judge scored in the last {1} days, the same {0} all month. '
            'Right means it belonged in the monitor with about that weight; Wrong means it should not have been '
            'there, or not like that. Marks are shared with the team and feed the judge evaluation each Monday.</p></div>'.format(
                len(items) or SIZE, WINDOW_DAYS) +
            "<script>window.CK = " + json.dumps({"month": month, "size": len(items) or SIZE}) + ";" + JS +
            "</script></body></html>")
    return brand.inject(page)


def build(site_dir, conn, today=None, marks_path=None, announce=True):
    from src import home_page, today_feed
    today = today or datetime.date.today()
    marks_path = marks_path or os.path.join(ROOT, "data", "marks", "marks.json")
    month = month_of(today)
    items = pick(conn, today)
    path = os.path.join(site_dir, "check.html")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(render(items, month, history(marks_path)), "check.html"))
    if announce and items:
        marker = os.path.join(os.path.dirname(marks_path), "check-{0}.announced".format(month))
        if not os.path.exists(marker):
            os.makedirs(os.path.dirname(marker), exist_ok=True)
            today_feed.add("*Monthly check ready*: {0} items to mark right or wrong, about five minutes. "
                           "https://parliamentary-monitor.vercel.app/check.html".format(len(items)), source="judge_check")
            with open(marker, "w", encoding="utf-8") as handle:
                handle.write(today.isoformat() + "\n")
    return path, len(items)
