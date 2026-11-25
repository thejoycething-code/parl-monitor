"""The edition on the site, marked in place (B3 and F1, 22 November 2026).

B3 "Rate items in place": a thumbs up or down on each item of the site's
copy of the edition; the judge evaluation reads the marks.
F1 "Why this item": the matched words and the judge's one-line reason under
each item, with a "wrong" button (saved as a thumbs down).

The edition page itself is written by the Monday publish from markdown
(src/partner.py to_html). The deploy adds this on top, idempotently:

* partner_site/edition-items.json: for every link on the page that is an
  item in the store, its id, matched words, judge's score and reason;
* partner_site/edition-marks.js: the controls, which read that file and the
  week's marks from /api/marks (partner_site/api/marks.js);
* one <script> tag in edition.html.

Marks reach the judge evaluation through data/marks/marks.json
(tools/pull_marks.mjs) and src/evalbank.ingest_site_marks.
"""

from __future__ import annotations

import json
import os
import re

TAG = '<script src="/edition-marks.js" defer></script>'
_HREF = re.compile(r'href="(https?://[^"]+)"')

JS = r"""
(function(){
  var main = document.querySelector('.cgo-page') || document.body;
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  var css = document.createElement('style');
  css.textContent = '.em-bar{display:inline-flex;gap:.25rem;align-items:center;margin-left:.4rem;vertical-align:middle}' +
    '.em-bar button{font:600 .72rem Roboto,sans-serif;border:1px solid #D6E4FD;background:#fff;color:#2F6FE0;border-radius:999px;padding:.12rem .45rem;cursor:pointer}' +
    '.em-bar button.on{background:#2F6FE0;color:#fff;border-color:#2F6FE0}.em-bar button.down.on{background:#C5221F;border-color:#C5221F}' +
    '.em-why{display:block;font:500 .78rem/1.4 Roboto,sans-serif;color:#5F6670;margin:.3rem 0 0;padding:.35rem .55rem;background:#F4F6FA;border-radius:8px}' +
    '.em-why b{color:#20242a}';
  document.head.appendChild(css);
  fetch('/edition-items.json', {credentials: 'same-origin'}).then(function(r){ return r.ok ? r.json() : null; }).then(function(D){
    if (!D || !D.items) return;
    var period = D.week, marks = {};
    function send(key, v, title, bar){
      fetch('/api/marks?kind=edition&period=' + period, {method: 'POST', credentials: 'same-origin',
        headers: {'Content-Type': 'application/json'}, body: JSON.stringify({key: key, v: v, title: title})})
        .then(function(r){ return r.json(); }).then(function(j){ marks = j.marks || marks; paint(); })
        .catch(function(){ bar.title = 'Not saved: try again'; });
    }
    var bars = [];
    function paint(){ bars.forEach(function(b){ var m = (marks[b.key] || {}).v || '';
      b.el.querySelector('.up').classList.toggle('on', m === 'up'); b.el.querySelector('.down').classList.toggle('on', m === 'down'); }); }
    [].forEach.call(main.querySelectorAll('a[href^="http"]'), function(a){
      var it = D.items[a.getAttribute('href')];
      if (!it) return;
      var host = a.closest('tr') ? a.closest('tr').lastElementChild : (a.closest('blockquote,li,p') || a.parentNode);
      if (!host || host.querySelector('.em-bar[data-id="' + it.id + '"]')) return;
      var bar = document.createElement('span'); bar.className = 'em-bar'; bar.dataset.id = it.id;
      bar.innerHTML = '<button type="button" class="why" title="Why this item">Why?</button>' +
        '<button type="button" class="up" title="Good call">&#128077;</button>' +
        '<button type="button" class="down" title="Wrong call">&#128078;</button>' +
        '<button type="button" class="copy" title="Copy as a two-line message">Copy</button>';
      var why = document.createElement('span'); why.className = 'em-why'; why.hidden = true;
      why.innerHTML = (it.terms && it.terms.length ? '<b>Matched:</b> ' + esc(it.terms.join(', ')) + ' · ' : '') +
        '<b>Judge:</b> ' + (it.score != null ? esc(it.score) + '/3 · ' : '') + esc(it.why || 'no reason recorded') +
        ' <button type="button" class="wrong" style="font:700 .72rem Roboto,sans-serif;border:0;background:none;color:#C5221F;cursor:pointer">Wrong</button>';
      host.appendChild(bar); host.appendChild(why);
      var title = a.textContent.slice(0, 300);
      bar.querySelector('.why').onclick = function(){ why.hidden = !why.hidden; };
      bar.querySelector('.copy').onclick = function(){ var b = this, msg = '*' + a.textContent.replace(/\s+/g, ' ').trim() + '*\n' + a.href;
        if (window.cgoCopy) window.cgoCopy(msg, b); else if (navigator.clipboard) navigator.clipboard.writeText(msg); };
      bar.querySelector('.up').onclick = function(){ send(it.id, (marks[it.id] || {}).v === 'up' ? '' : 'up', title, bar); };
      bar.querySelector('.down').onclick = function(){ send(it.id, (marks[it.id] || {}).v === 'down' ? '' : 'down', title, bar); };
      why.querySelector('.wrong').onclick = function(){ send(it.id, 'down', title, bar); };
      bars.push({key: it.id, el: bar});
    });
    if (!bars.length) return;
    fetch('/api/marks?kind=edition&period=' + period, {credentials: 'same-origin'}).then(function(r){ return r.json(); })
      .then(function(j){ marks = j.marks || {}; paint(); }).catch(function(){});
  }).catch(function(){});
})();
"""


def _terms(raw):
    try:
        got = json.loads(raw or "[]")
    except ValueError:
        return []
    out = []
    for t in got if isinstance(got, list) else []:
        t = t if isinstance(t, str) else (t[0] if isinstance(t, (list, tuple)) and t else None)
        if t and t not in out:
            out.append(t)
    return out[:8]


def items_for(conn, urls):
    """{url: {id, terms, why, score}} for the page's links that are items."""
    if not urls:
        return {}
    out = {}
    urls = sorted(set(urls))
    has_verdicts = conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'judge_verdicts'").fetchone()
    for i in range(0, len(urls), 400):
        chunk = urls[i:i + 400]
        rows = conn.execute(
            "SELECT id, url, matched_terms, why_it_matters, triage_score, captured_at FROM items "
            "WHERE url IN ({0}) ORDER BY captured_at".format(",".join("?" * len(chunk))), chunk).fetchall()
        for r in rows:
            out[r[1]] = {"id": r[0], "terms": _terms(r[2]), "why": r[3] or "", "score": r[4]}
    if has_verdicts:
        for url, it in out.items():
            v = conn.execute("SELECT score, why FROM judge_verdicts WHERE item_id = ? ORDER BY week DESC LIMIT 1",
                             (it["id"],)).fetchone()
            if v:
                it["score"] = v[0] if v[0] is not None else it["score"]
                it["why"] = v[1] or it["why"]
    return out


def latest_week(conn):
    row = conn.execute("SELECT MAX(week_commencing) FROM editions").fetchone()
    return row[0] if row and row[0] else None


def apply(site_dir, conn):
    """Write the JSON and JS and tag edition.html. Returns (items, tagged)."""
    path = os.path.join(site_dir, "edition.html")
    if not os.path.exists(path):
        return 0, False
    with open(path, encoding="utf-8") as handle:
        page = handle.read()
    week = latest_week(conn)
    items = items_for(conn, _HREF.findall(page))
    with open(os.path.join(site_dir, "edition-items.json"), "w", encoding="utf-8") as handle:
        json.dump({"week": week, "items": items}, handle, ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(site_dir, "edition-marks.js"), "w", encoding="utf-8") as handle:
        handle.write(JS.strip() + "\n")
    tagged = False
    if TAG not in page and week:
        page = page.replace("</body>", TAG + "</body>", 1) if "</body>" in page else page + TAG
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(page)
        tagged = True
    return len(items), tagged
