"""The staff site's courts page, "Courts and judgments" (Christopher, 26 October
2026): UK court cases on our issues, newest first and grouped by month, with a
filter for the court (Supreme Court, Court of Appeal, High Court, tribunals,
Scottish and Northern Ireland courts), the issue, the year and a search.

    build(site_dir, conn, areas) -> path of site_dir/courts.html

Three kinds of row, each in its source's own words, never summarised here:

  * Judgments. The judgments the weekly sweep stored (items, feed 'judgment';
    run_weekly.sweep_judgments over The National Archives' Find Case Law):
    court, neutral citation, date, case name and the passage of the judgment
    the sweep matched, linked to the judgment. Supreme Court judgments also
    come from the Court's own case pages (uksc_cases, tools/pull_judgments.py),
    whose "Issue" is the Court's own statement of the question decided; where
    both have a judgment (same neutral citation) they are one row.
  * Pending in the Supreme Court: appeals with permission granted, issued,
    listed for hearing, heard and awaiting judgment, or with a hand-down date
    announced (uksc_cases), dated by the hand-down, the hearing or the
    permission decision.
  * Permission to appeal: applications lodged and refused, with the panel's
    reasons where the Court gives them.

No other court publishes a list of pending appeals or hearings that the
monitor can read openly: the Court of Appeal's and High Court's daily cause
lists are on the Courts and Tribunals Judiciary site as daily files, and Find
Case Law carries judgments only. Find Case Law's terms require a separate
licence for computational analysis (see tools/pull_judgments.py), so no new
judgment is fetched for this page; it shows what the store already holds.

Migration-only cases are left out, as everywhere (partner.HIDDEN_AREAS).
"""

from __future__ import annotations

import datetime
import html
import json
import os
import re

HIDDEN = (11,)
# (slug, label) for the court filter, in the page's order.
GROUPS = (("uksc", "Supreme Court"), ("jcpc", "Privy Council"), ("ca", "Court of Appeal"), ("hc", "High Court"),
          ("trib", "Tribunals"), ("coroner", "Coroners' reports"), ("scot", "Scottish courts"), ("ni", "Northern Ireland courts"))
PENDING = ("permission to appeal granted", "appeal issued", "hearing listed", "awaiting judgment", "judgment scheduled")
OJL = "https://caselaw.nationalarchives.gov.uk/open-justice-licence"
OGL = "https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/"


def e(text):
    return html.escape(str(text if text is not None else ""), quote=True)


def _day(iso):
    try:
        return datetime.date.fromisoformat(str(iso)[:10]).strftime("%-d %B %Y")
    except (TypeError, ValueError):
        return ""


def court_group(court, ncn=None):
    """The filter group for a court, from its neutral citation first, then its name."""
    c = (ncn or "").upper()
    name = (court or "").lower()
    if "UKPC" in c or "privy council" in name:
        return "jcpc"
    if "UKSC" in c or "supreme court" in name:
        return "uksc"
    if re.search(r"\bNI[A-Z]+\b", c) or "northern ireland" in name:
        return "ni"
    if re.search(r"\b(CSOH|CSIH|HCJAC|HCJ|SAC|SC[A-Z]{2,})\b", c) or re.search(r"court of session|sheriff|high court of justiciary|scotland", name):
        return "scot"
    if re.search(r"\b(UKUT|UKFTT|EAT|UKEAT|UKAIT|UKIPTRIB)\b", c) or "tribunal" in name:
        return "trib"
    if "EWCA" in c or "court of appeal" in name:
        return "ca"
    if "EWHC" in c or "high court" in name or "ewfc" in c.lower() or "family court" in name:
        return "hc"
    return "hc"


def _areas(raw):
    try:
        got = json.loads(raw or "[]")
    except (TypeError, ValueError):
        return []
    return [a for a in got if a not in HIDDEN]


def _extra(raw):
    try:
        return json.loads(raw or "{}") or {}
    except (TypeError, ValueError):
        return {}


def _table(conn, name):
    return conn.execute("SELECT 1 FROM sqlite_master WHERE type IN ('table', 'view') AND name=?", (name,)).fetchone() is not None


def stored_judgments(conn):
    """The weekly sweep's judgments (items, feed 'judgment') on our issues."""
    if not _table(conn, "items"):
        return []
    out = []
    for title, url, day, areas, extra in conn.execute(
            "SELECT title, url, event_date, issue_areas, extra FROM items WHERE item_type = 'judgment' AND event_date IS NOT NULL"):
        ar = _areas(areas)
        if not ar:
            continue
        x = _extra(extra)
        court, ncn = x.get("court") or "", x.get("ncn") or ""
        name = title or ""
        if court and name.startswith(court + ": "):
            name = name[len(court) + 2:]
        if ncn and name.endswith(ncn):
            name = name[:-len(ncn)]
        out.append({"k": "judgment", "c": court_group(court, ncn), "cn": court, "n": ncn, "d": str(day)[:10],
                    "t": " ".join(name.split()), "s": " ".join((x.get("excerpt") or "").split()),
                    "sl": "Passage from the judgment" if x.get("excerpt") else "", "u": url, "ul": "Read the judgment",
                    "a": ar, "st": "Judgment"})
    return out


def stored_rulings(conn):
    """The Scottish and NI courts' rulings and the employment tribunals'
    decisions (uk_court_rulings: tools/uk_courts.py, tools/uk_tribunals.py,
    tools/ni_tribunals.py) on our issues. Until 22 December 2026 the page read
    neither. A Northern Ireland tribunal decision has no address of its own:
    its link is the tribunal's search, and the case reference finds it."""
    if not _table(conn, "uk_court_rulings"):
        return []
    out = []
    for key, court, title, ncn, day, url, areas, excerpt in conn.execute(
            "SELECT key, court, title, ncn, decided, url, areas, excerpt FROM uk_court_rulings "
            "WHERE areas IS NOT NULL AND areas != '[]' AND decided IS NOT NULL AND decided != ''"):
        ar = _areas(areas)
        if not ar:
            continue
        tribunal = key.startswith(("et:", "eat:", "utaac:", "nit:", "tra:"))
        coroner = key.startswith("pfd:")
        ul = ("Find it on the tribunal's decision search (case " + (ncn or "") + ")" if key.startswith("nit:")
              else "Read the outcome on GOV.UK" if key.startswith("tra:")
              else "Read the report on the Judiciary's site" if coroner
              else "Read it on the Judiciary's site" if key.startswith("jud:")
              else "Read the decision on GOV.UK" if tribunal else "Read the judgment")
        out.append({"k": "judgment", "c": "coroner" if coroner else "trib" if tribunal else court_group(court, ncn),
                    "jud": key.startswith("jud:"),
                    "cn": court or "",
                    "n": ncn or "", "d": str(day)[:10], "t": " ".join((title or "").split()),
                    "s": " ".join((excerpt or "").split()), "sl": "Passage from the decision" if excerpt else "",
                    "u": url, "ul": ul,
                    "a": ar, "st": "Report" if coroner else "Decision" if tribunal else "Judgment"})
    return out


def supreme_court(conn, hidden=None):
    """The Supreme Court's own case pages (uksc_cases) on our issues; one the
    session judge scored 0 (src/loose.py) goes to `hidden`."""
    from src import loose
    if not _table(conn, "uksc_cases"):
        return []
    found = loose.verdicts(conn)
    cols = ("case_id", "title", "status", "issue", "date_of_issue", "pta_decision", "pta_date", "pta_reasons",
            "hearing_start", "hearing_end", "judgment_due", "judgment_date", "ncn", "appealed", "restrictions", "url", "areas")
    out = []
    for r in conn.execute("SELECT " + ", ".join(cols) + " FROM uksc_cases"):
        r = dict(zip(cols, r))
        ar = _areas(r["areas"])
        if not ar or loose.set_aside(found, "uksc_cases", r["case_id"], hidden, r["title"] or r["case_id"], r["url"]):
            continue
        status = (r["status"] or "").strip()
        low = status.lower()
        privy = (r["case_id"] or "").startswith("JCPC/")
        row = {"c": "jcpc" if privy else "uksc", "cn": "Privy Council" if privy else "Supreme Court", "n": r["ncn"] or "",
               "t": r["title"] or r["case_id"], "id": r["case_id"],
               "s": r["issue"] or "", "sl": "The Court's statement of the issue" if r["issue"] else "", "u": r["url"],
               "ul": "The case on the Privy Council's site" if privy else "The case on the Supreme Court's site", "a": ar, "st": status, "x": bool(r["restrictions"]),
               "ap": r["appealed"] or "", "rs": r["pta_reasons"] or ""}
        if r["judgment_date"]:
            row.update(k="judgment", d=r["judgment_date"], st="Judgment")
        elif low in PENDING or ((not low or low.startswith("permission to appeal")) and "granted" in (r["pta_decision"] or "").lower()):
            when = r["judgment_due"] or r["hearing_start"] or r["pta_date"] or r["date_of_issue"]
            note = ("Judgment to be handed down " + _day(r["judgment_due"]) if r["judgment_due"] else
                    "Heard " + _day(r["hearing_start"]) + (" to " + _day(r["hearing_end"]) if r["hearing_end"] and r["hearing_end"] != r["hearing_start"] else "")
                    if r["hearing_start"] else
                    "Permission " + (r["pta_decision"] or "granted").lower() + " " + _day(r["pta_date"]) if r["pta_date"] else "")
            if r["hearing_start"] and not r["judgment_due"] and r["hearing_start"] > datetime.date.today().isoformat():
                note = "Hearing listed for " + _day(r["hearing_start"])
            row.update(k="pending", d=when, w=note, due=r["judgment_due"] or "", hs=r["hearing_start"] or "")
        elif "refused" in low or "refused" in (r["pta_decision"] or "").lower():
            row.update(k="pta", d=r["pta_date"] or r["date_of_issue"], st="Permission to appeal refused",
                       w="Refused " + _day(r["pta_date"]) if r["pta_date"] else "")
        elif low.startswith("permission to appeal"):
            row.update(k="pta", d=r["date_of_issue"], st="Permission to appeal applied for",
                       w="Application issued " + _day(r["date_of_issue"]) if r["date_of_issue"] else "")
        else:
            continue                    # a status the page does not know: never guessed
        if row.get("d"):
            out.append(row)
    return out


def _name_key(title):
    """'Ms L Young -v- Manchester City Council' and 'Ms L Young v Manchester City
    Council: 2401234/2024' -> one key."""
    t = re.sub(r"\s*-v-\s*", " v ", (title or "").lower()).split(":")[0]
    return re.sub(r"[^a-z0-9]+", "", t)


def rows(conn, hidden=None):
    """Every row for the page, newest first; a Supreme Court judgment the sweep
    also stored is one row, the Court's Issue as its summary and both links."""
    sc, by_ncn = [], {}
    for r in supreme_court(conn, hidden):
        key = r["n"].replace(" ", "") if r["k"] == "judgment" and r["n"] else None
        if key and key in by_ncn:              # linked cases decided in one judgment: one row
            first = by_ncn[key]
            first["t"] += "; " + r["t"]
            first["id"] += ", " + r["id"]
            first["a"] = sorted(set(first["a"]) | set(r["a"]))
            continue
        if key:
            by_ncn[key] = r
        sc.append(r)
    out = list(sc)
    fcl = stored_judgments(conn)
    seen = set(by_ncn) | {(j["n"] or "").replace(" ", "") for j in fcl if j["n"]}
    rulings = stored_rulings(conn)
    names = {_name_key(r["t"]) for r in rulings if not r["jud"]}
    for r in rulings:
        # A judgment the Judiciary's site and Find Case Law, the Supreme Court
        # or GOV.UK's tribunal decisions also publish shows once, from there.
        if r.pop("jud") and ((r["n"] and r["n"].replace(" ", "") in seen) or _name_key(r["t"]) in names):
            continue
        out.append(r)
    for j in fcl:
        twin = by_ncn.get((j["n"] or "").replace(" ", ""))
        if twin:
            twin["u2"], twin["u2l"] = twin["u"], twin["ul"]
            twin["u"], twin["ul"] = j["u"], j["ul"]
            twin["a"] = sorted(set(twin["a"]) | set(j["a"]))
            continue
        out.append(j)
    return sorted(out, key=lambda r: (str(r["d"]), r.get("n") or ""), reverse=True)


CSS = """
.ct-kpis { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:.6rem; margin-bottom:1rem; }
.ct-kpis button { text-align:left; background:#fff; border:2px solid transparent; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; padding:.7rem .9rem; cursor:pointer; font-family:inherit; }
.ct-kpis button.on { border-color:#4285f4; }
.ct-kpis b { display:block; font:900 1.6rem/1.1 Roboto, sans-serif; color:#20242a; }
.ct-kpis span { font-size:.8rem; color:#5F6670; }
.ct-bar { display:flex; flex-wrap:wrap; gap:.5rem; align-items:center; background:#fff; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; padding:.55rem .7rem; margin-bottom:1rem; }
.ct-seg { display:inline-flex; flex-wrap:wrap; background:#EEF1F6; border-radius:999px; padding:3px; gap:2px; }
.ct-seg button { border:0; background:none; font:700 .8rem Roboto, sans-serif; color:#5F6670; padding:.45rem .75rem; border-radius:999px; cursor:pointer; }
.ct-seg button.on { background:#fff; color:#4285f4; box-shadow:0 1px 2px #0002; }
.ct-bar select, .ct-bar input { font:500 .84rem Roboto, sans-serif; border:1.5px solid #D6E4FD; border-radius:999px; padding:.42rem .85rem; background:#fff; }
.ct-bar input { flex:1; min-width:12rem; }
.ct-grid { display:grid; grid-template-columns:minmax(0,1.7fr) minmax(0,1fr); gap:1rem; align-items:start; }
.ct-month { font:900 .8rem/1 Roboto, sans-serif; letter-spacing:.06em; text-transform:uppercase; color:#5F6670; margin:1rem 0 .5rem; }
.ct-month:first-child { margin-top:0; }
.ct-list { display:grid; gap:.6rem; }
.ct-c { background:#fff; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; padding:.85rem .95rem; display:grid; gap:.4rem; border-left:5px solid #D6E4FD; }
.ct-c.pending { border-left-color:#F4B400; } .ct-c.pta { border-left-color:#C5CAD1; }
.ct-c b.t { font:700 .95rem/1.3 Roboto, sans-serif; color:#20242a; }
.ct-row { display:flex; flex-wrap:wrap; justify-content:space-between; align-items:baseline; gap:.3rem .6rem; }
.ct-s { font-size:.78rem; color:#5F6670; }
.ct-q { font-size:.86rem; line-height:1.45; color:#30353b; margin:0; }
.ct-q i { font-style:normal; font-size:.72rem; font-weight:700; color:#5F6670; display:block; margin-bottom:.1rem; }
.ct-tag { font:700 .66rem/1 Roboto, sans-serif; letter-spacing:.04em; padding:.3rem .45rem; border-radius:999px; background:#E8F0FE; color:#2F6FE0; white-space:nowrap; }
.ct-tag.pending { background:#FFF3CD; color:#7A5B00; } .ct-tag.pta { background:#EEF1F6; color:#5F6670; }
.ct-c a { font-weight:700; color:#2F6FE0; text-decoration:none; font-size:.82rem; }
.ct-warn { font-size:.76rem; color:#7A5B00; background:#FFF8E1; border-radius:8px; padding:.35rem .55rem; }
.ct-side { display:grid; gap:1rem; }
.ct-panel { background:#fff; border-radius:16px; box-shadow:0 1px 3px #2B2F3314; padding:.9rem 1rem; }
.ct-panel h3 { font:900 1rem/1.2 Roboto, sans-serif; margin:0 0 .6rem; color:#20242a; }
.ct-cal { display:grid; gap:.4rem; }
.ct-cal div { display:grid; grid-template-columns:4.2rem minmax(0,1fr); gap:.6rem; align-items:center; background:#F4F7FC; border-radius:9px; padding:.5rem .6rem; font-size:.82rem; }
.ct-cal .d { font:900 .74rem/1.15 Roboto, sans-serif; color:#2F6FE0; text-align:center; text-transform:uppercase; }
.ct-cal a { color:#20242a; text-decoration:none; font-weight:700; }
.ct-empty { color:#5F6670; font-size:.9rem; }
.ct-foot { color:#8A9097; font-size:.78rem; margin-top:1rem; max-width:52rem; }
.ct-foot a { color:#5F6670; }
@media (max-width: 980px) { .ct-grid { grid-template-columns:1fr; } .ct-kpis { grid-template-columns:repeat(2,minmax(0,1fr)); } }
"""

JS = r"""
(function(){
  var D = window.CT, kind = '', court = '', area = '', year = '', q = '';
  var MONTHS = ['January','February','March','April','May','June','July','August','September','October','November','December'];
  var TAG = {judgment: 'Judgment', pending: 'Pending', pta: 'Permission to appeal'};
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function day(iso){ var p = String(iso || '').split('-'); return p.length < 3 ? '' : (+p[2]) + ' ' + MONTHS[+p[1] - 1] + ' ' + p[0]; }
  function card(r){
    var head = '<div class="ct-row"><span class="ct-s">' + esc(r.cn) + (r.n ? ' · <b>' + esc(r.n) + '</b>' : '') + (r.id ? ' · ' + esc(r.id) : '') + ' · ' + esc(day(r.d)) + '</span>' +
      '<span class="ct-tag ' + r.k + '">' + esc(r.k === 'judgment' ? TAG.judgment : r.st || TAG[r.k]) + '</span></div>';
    var body = '<b class="t">' + esc(r.t) + '</b>' + (r.w ? '<span class="ct-s">' + esc(r.w) + '</span>' : '') +
      (r.s ? '<p class="ct-q"><i>' + esc(r.sl) + '</i>' + esc(r.s) + '</p>' : '') +
      (r.rs ? '<p class="ct-q"><i>The panel\'s reasons</i>' + esc(r.rs) + '</p>' : '') +
      (r.x ? '<span class="ct-warn">Reporting restrictions apply to this case: see the Court\'s page before naming anyone.</span>' : '');
    var foot = '<div class="ct-row"><span class="ct-s">' + esc(r.ar) + (r.ap ? ' · appeal from ' + esc(r.ap) : '') + '</span><span>' +
      (r.u ? '<a href="' + esc(r.u) + '" target="_blank" rel="noopener">' + esc(r.ul) + ' ↗</a>' : '') +
      (r.u2 ? ' · <a href="' + esc(r.u2) + '" target="_blank" rel="noopener">' + esc(r.u2l) + ' ↗</a>' : '') + '</span></div>';
    return '<div class="ct-c ' + r.k + '">' + head + body + foot + '</div>';
  }
  function draw(){
    var got = D.rows.filter(function(r){
      return (!kind || r.k === kind) && (!court || r.c === court) && (!area || r.ar.indexOf(area) >= 0) &&
        (!year || String(r.d).slice(0, 4) === year) && (!q || (r.t + ' ' + r.n + ' ' + r.s + ' ' + r.cn + ' ' + (r.id || '')).toLowerCase().indexOf(q) >= 0); });
    var out = [], last = '';
    got.forEach(function(r){ var m = String(r.d).slice(0, 7);
      if (m !== last) { var p = m.split('-'); out.push('<h2 class="ct-month">' + MONTHS[+p[1] - 1] + ' ' + p[0] + '</h2>'); last = m; }
      out.push(card(r)); });
    document.getElementById('ct-list').innerHTML = out.join('') || '<p class="ct-empty">' + esc(D.rows.length ? 'No case matches.' : D.empty) + '</p>';
    document.getElementById('ct-count').textContent = got.length + ' of ' + D.rows.length;
  }
  var seg = document.getElementById('ct-court');
  seg.addEventListener('click', function(ev){ var b = ev.target.closest('button'); if (!b) return;
    [].forEach.call(seg.querySelectorAll('button'), function(x){ x.classList.toggle('on', x === b); }); court = b.dataset.v; draw(); });
  document.getElementById('ct-kpis').addEventListener('click', function(ev){ var b = ev.target.closest('button'); if (!b) return;
    var on = !b.classList.contains('on') && b.dataset.k; [].forEach.call(this.querySelectorAll('button'), function(x){ x.classList.remove('on'); });
    if (on) b.classList.add('on'); kind = on ? b.dataset.k : ''; draw(); });
  document.getElementById('ct-q').addEventListener('input', function(){ q = this.value.toLowerCase(); draw(); });
  document.getElementById('ct-area').addEventListener('change', function(){ area = this.value; draw(); });
  document.getElementById('ct-year').addEventListener('change', function(){ year = this.value; draw(); });
  draw();
})();
"""


def page_html(data, eyebrow, side, groups=GROUPS, counts=None, empty="No court case on our issues is stored yet."):
    """The page for any rows()-shaped data (r["ar"] already a string): the UK's,
    and each country edition's (src/country_courts_page.py, 28 October 2026).
    `side` is the right-hand panels, the closing div and the notes below."""
    from src import brand
    counts = counts or [("", len(data), "cases on our issues")] + [
        (k, sum(1 for r in data if r["k"] == k), w) for k, w in (
            ("judgment", "judgments"), ("pending", "pending in the Supreme Court"), ("pta", "permission to appeal"))]
    issues = sorted({a.strip() for r in data for a in r["ar"].split(",") if a.strip()})
    years = sorted({str(r["d"])[:4] for r in data}, reverse=True)
    present = {r["c"] for r in data}
    newest = max((r["d"] for r in data if r["k"] == "judgment"), default=None)
    return ("<!doctype html><html lang=\"en-GB\"><head><meta charset=\"utf-8\">"
            "<meta name=\"robots\" content=\"noindex, nofollow\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>Courts and judgments · CitizenGO staff</title>"
            "<link href=\"https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&display=swap\" rel=\"stylesheet\">"
            "<style>body{font-family:Roboto,-apple-system,'Segoe UI',sans-serif;color:#20242a;margin:0}/*__BRAND_CSS__*/" + CSS + "</style></head><body>" +
            brand.header(eyebrow + (" · latest judgment " + e(_day(newest)) if newest else ""), "Courts and judgments") +
            '<div class="ct-kpis" id="ct-kpis">' + "".join('<button data-k="{0}"><b>{1}</b><span>{2}</span></button>'.format(k, n, e(w)) for k, n, w in counts) + '</div>'
            '<div class="ct-bar"><div class="ct-seg" id="ct-court"><button data-v="" class="on">All courts</button>' + "".join(
                '<button data-v="{0}"{1}>{2}</button>'.format(s, "" if s in present else ' title="Nothing on our issues stored yet"', e(l)) for s, l in groups) + '</div>'
            '<select id="ct-area" aria-label="Issue"><option value="">All issues</option>' + "".join('<option>{0}</option>'.format(e(a)) for a in issues) + '</select>'
            '<select id="ct-year" aria-label="Year"><option value="">All years</option>' + "".join('<option>{0}</option>'.format(e(y)) for y in years) + '</select>'
            '<input id="ct-q" type="search" placeholder="Find a case, citation or word" aria-label="Find a case"><span class="ct-s" id="ct-count"></span></div>'
            '<div class="ct-grid"><div class="ct-list" id="ct-list"></div><div class="ct-side">'
            + side +
            "<script>window.CT = " + json.dumps({"rows": data, "empty": empty},
                                               ensure_ascii=False, separators=(",", ":")) + ";\n" + JS + "</script></body></html>")


def build(site_dir, conn, area_labels=None, today=None):
    from src import brand, home_page, loose
    today = today or datetime.date.today()
    labels = area_labels or {}
    hidden = []
    data = rows(conn, hidden)
    for r in data:
        r["ar"] = ", ".join(str(labels.get(a, a)) for a in r.pop("a"))
    t = today.isoformat()
    coming = sorted(((r.get("due") or r.get("hs"), r) for r in data
                     if r["k"] == "pending" and max(r.get("due") or "", r.get("hs") or "") >= t), key=lambda x: x[0])
    cal = "".join('<div><span class="d">{0}</span><span><a href="{1}" target="_blank" rel="noopener">{2}</a><br><span class="ct-s">{3}</span></span></div>'.format(
        e(_day(d)[:-5]), e(r["u2"] if r.get("u2") else r["u"]), e(r["t"]), "Judgment hand-down" if r.get("due") == d else "Hearing")
        for d, r in coming[:8] if d) or '<p class="ct-empty">No Supreme Court hearing or hand-down on our issues is listed.</p>'
    page = page_html(data, "Courts", ('<div class="ct-panel"><h3>Coming up in the Supreme Court</h3><div class="ct-cal">' + cal + '</div><p class="ct-s" style="margin:.6rem 0 0">'
            'Hearings and hand-downs from the Court\'s hearing list and future judgments page.</p></div>'
            '<div class="ct-panel"><h3>What is here</h3><p class="ct-s" style="margin:0">'
            '<b>Judgments</b>: judgments on our issues the weekly sweep has stored, from the Supreme Court, the Court of Appeal and the High Court '
            '(Administrative Court, Family Division, King\'s Bench) of England and Wales since September 2026; the Scottish courts\' opinions '
            'and the Northern Ireland courts\' decisions back to 2010; and Employment Tribunal and Employment Appeal Tribunal decisions on belief, '
            'sex and our other issues back to 2017; Upper Tribunal (Administrative Appeals Chamber) decisions on GOV.UK; and Northern Ireland '
            'Industrial Tribunal and Fair Employment Tribunal decisions on religious belief, political opinion and sexual orientation back to 2007. '
            'Privy Council appeals (the Caribbean, Bermuda and other jurisdictions) on our issues back to 2009. '
            'Coroners\' prevention of future deaths reports on our issues back to 2013. '
            'Teacher misconduct panel outcomes (the Teaching Regulation Agency) on our issues back to 2012. '
            '<b>Not yet here</b>: the full run of judgments of the courts of England and Wales before September 2026, which waits on a licence '
            'from The National Archives to read them in bulk; until then, the judgments the Judiciary publishes on its own site (from 2019) are here. <b>Pending</b>: Supreme Court appeals granted permission, listed, heard or '
            'awaiting judgment. <b>Permission to appeal</b>: applications to the Supreme Court lodged or refused.</p></div></div></div>' +
            loose.hidden_html(hidden, "Supreme Court case") +
            '<p class="ct-foot">Every summary is the source\'s own words: for a Supreme Court case, the Court\'s statement of the issue; for other '
            'judgments, the passage of the judgment that matched our issues (the store keeps no headnote). Nothing is summarised by AI; the weekly judge only reads each Supreme Court case once to set aside any that is not, in fact, on our issues. '
            'Judgments from <a href="https://caselaw.nationalarchives.gov.uk/" target="_blank" rel="noopener">Find Case Law</a>, The National Archives. A judgment Find Case Law takes down leaves this page at the next weekly check. '
            'Contains information licensed under the <a href="' + OJL + '" target="_blank" rel="noopener">Open Justice Licence v2.0</a>. '
            'Scottish opinions from the <a href="https://www.scotcourts.gov.uk/" target="_blank" rel="noopener">Scottish Courts and Tribunals Service</a>; '
            'Northern Ireland decisions from <a href="https://www.judiciaryni.uk/" target="_blank" rel="noopener">Judiciary NI</a>; employment tribunal '
            'decisions from <a href="https://www.gov.uk/employment-tribunal-decisions" target="_blank" rel="noopener">GOV.UK</a> and, for Northern '
            'Ireland, the <a href="https://www.employmenttribunalsni.co.uk/" target="_blank" rel="noopener">Office of the Industrial Tribunals and the '
            'Fair Employment Tribunal</a>. '
            'Coroners\' reports and judgments from the <a href="https://www.judiciary.uk/" target="_blank" rel="noopener">Courts and '
            'Tribunals Judiciary</a> (Crown copyright), Supreme Court cases from <a href="https://www.supremecourt.uk/" target="_blank" rel="noopener">supremecourt.uk</a> and Privy Council '
            'cases from <a href="https://www.jcpc.uk/" target="_blank" rel="noopener">jcpc.uk</a>: contain public sector '
            'information licensed under the <a href="' + OGL + '" target="_blank" rel="noopener">Open Government Licence v3.0</a>. '
            'Migration-only cases are left out, as everywhere on the site.</p>'))
    path = os.path.join(site_dir, "courts.html")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(brand.inject(page), "courts.html"))
    return path
