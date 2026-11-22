"""The staff site's consultations and calls for evidence page (26 October
2026): every OPEN consultation or call for evidence on our issues, closing
soonest first, each with a countdown, and a folded list of those closed
recently.

    build(site_dir, conn, area_labels) -> path of site_dir/consultations.html

Sources, all in the store already:

  * GOV.UK consultations and calls for evidence (govuk_docs, tools/govuk_docs.py),
    with Ofcom's, which the same tool reads (source 'ofcom'): regulators;
  * the devolved governments' consultations (dg_consultations,
    tools/dg_consultations.py: consult.gov.scot, gov.wales, the NI
    departments' Citizen Space);
  * Westminster select committees' calls for evidence (committee_calls,
    tools/pull_calls_for_evidence.py, the Committees API);
  * the weekly's consultation and inquiry items (items), where none of the
    above already has the same link.

What changes by the day (the countdowns, the open/closed split, the counts)
is worked out in the browser from today's date, so the page stays right
between builds. A consultation with no closing date says so; none is ever
guessed. Migration-only entries are left out, as everywhere, and so is a
devolved consultation that says on its face it is by invitation only
(src/actionable._open_to_us).
"""

from __future__ import annotations

import datetime
import html
import json
import os
import re

HIDDEN = (11,)
RECENT_DAYS = 60
DESC_CHARS = 280
GOVUK_TYPES = ("consultation", "open_consultation", "closed_consultation", "consultation_outcome",
               "call_for_evidence", "open_call_for_evidence", "closed_call_for_evidence", "call_for_evidence_outcome")
GOVUK_CLOSED = ("closed_consultation", "consultation_outcome", "closed_call_for_evidence", "call_for_evidence_outcome")
REGULATORS = ("Ofcom", "Ofsted", "Ofqual", "Equality and Human Rights Commission", "Information Commissioner's Office",
              "Charity Commission", "Competition and Markets Authority", "Human Fertilisation and Embryology Authority",
              "Human Tissue Authority", "Care Quality Commission", "General Medical Council", "Gambling Commission",
              "Advertising Standards Authority", "Office for Students")
NATION_GOVT = {"scotland": "Scottish Government", "wales": "Welsh Government", "ni": "Northern Ireland Executive",
               "nhse": "NHS England"}
# The NI departments' Citizen Space paths (consultations.nidirect.gov.uk/<slug>/)
NI_DEPTS = {"daera": "Department of Agriculture, Environment and Rural Affairs", "de": "Department of Education",
            "dfc": "Department for Communities", "dfe": "Department for the Economy", "dfi": "Department for Infrastructure",
            "dof": "Department of Finance", "doh": "Department of Health", "doj": "Department of Justice",
            "teo": "The Executive Office", "nihe": "Northern Ireland Housing Executive"}
GROUPS = (("government", "UK government"), ("parliament", "Parliament committees"), ("devolved", "Devolved"),
          ("regulators", "Regulators"))


def e(text):
    return html.escape(str(text if text is not None else ""), quote=True)


def _day(iso):
    try:
        return datetime.date.fromisoformat(str(iso)[:10]).strftime("%-d %b %Y")
    except (TypeError, ValueError):
        return ""


def _iso(value):
    value = str(value or "")[:10]
    return value if re.match(r"\d{4}-\d{2}-\d{2}$", value) else ""


def _areas(raw):
    try:
        got = json.loads(raw or "[]")
    except (TypeError, ValueError):
        got = [int(x) for x in re.findall(r"\d+", str(raw or ""))]
    return [a for a in (got if isinstance(got, list) else [got]) if a not in HIDDEN]


def _plain(text, cap=DESC_CHARS):
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(text or ""))).strip()
    return text if len(text) <= cap else text[:cap].rsplit(" ", 1)[0] + "…"


def _key(url):
    return (url or "").strip().lower().rstrip("/")


def _has(conn, table):
    return bool(conn.execute("SELECT 1 FROM sqlite_master WHERE type IN ('table', 'view') AND name=?", (table,)).fetchone())


def _kind(title, doc_type=""):
    return "Call for evidence" if ("call_for_evidence" in (doc_type or "") or "call for evidence" in (title or "").lower()
                                   or "call for views" in (title or "").lower()) else "Consultation"


def _entry(key, t, u, who, group, kind, areas, opened, closes, desc, tier, source, closed=False, seen=""):
    return {"key": key, "t": t or "", "u": u or "", "w": who, "g": group, "k": kind, "a": areas, "op": _iso(opened),
            "cl": _iso(closes), "d": desc, "tr": tier, "s": source, "x": bool(closed), "ls": _iso(seen)}


def committee_rows(conn, hidden=None):
    from src import loose
    if not _has(conn, "committee_calls"):
        return []
    found = loose.verdicts(conn)
    latest = (conn.execute("SELECT MAX(last_seen) FROM committee_calls").fetchone() or [None])[0]
    out = []
    for r in conn.execute("SELECT id, title, business_type, committees, opened, closes, scope, areas, tier, url, last_seen "
                          "FROM committee_calls"):
        areas = _areas(r[7])
        if not areas or loose.set_aside(found, "committee_calls", r[0], hidden, r[1], r[9]):
            continue
        out.append(_entry(_key(r[9]), r[1], r[9], r[3] or "Committee not named by the API", "parliament", "Call for evidence",
                          areas, r[4], r[5], _plain(r[6]), r[8], "Committees API",
                          closed=bool(latest and r[10] and r[10] < latest), seen=r[10]))
    return out


def govuk_rows(conn, hidden=None):
    from src import loose
    if not _has(conn, "govuk_docs"):
        return []
    found = loose.verdicts(conn)
    out = []
    cols = {c[1] for c in conn.execute("PRAGMA table_info(govuk_docs)")}
    excerpt = "excerpt" if "excerpt" in cols else "NULL"
    for r in conn.execute(
            "SELECT title, doc_type, organisation, closing_date, opening_date, url, areas, description, {0}, source, tier, last_seen, base_path "
            "FROM govuk_docs WHERE doc_type IN ({1})".format(excerpt, ",".join("?" * len(GOVUK_TYPES))), GOVUK_TYPES):
        areas = _areas(r[6])
        if not areas or loose.set_aside(found, "govuk_docs", r[12], hidden, r[0], r[5]):
            continue
        org, source = r[2] or "", r[9] or "govuk"
        group = "regulators" if source not in ("govuk",) or any(x in org for x in REGULATORS) else "government"
        if source == "nhs-england":
            group = "government"
        out.append(_entry(_key(r[5]), r[0], r[5], org or ("Ofcom" if source == "ofcom" else "UK Government"), group,
                          _kind(r[0], r[1]), areas, r[4], r[3], _plain(r[7] or r[8]), r[10],
                          "Ofcom" if source == "ofcom" else "GOV.UK", closed=r[1] in GOVUK_CLOSED, seen=r[11]))
    return out


def devolved_rows(conn):
    if not _has(conn, "dg_consultations"):
        return []
    from src.actionable import _open_to_us
    out = []
    for nation, title, url, summary, opened, closes, areas, tier, seen in conn.execute(
            "SELECT nation, title, url, summary, opened, closes, areas, tier, last_seen FROM dg_consultations"):
        areas = _areas(areas)
        if not areas or not _open_to_us(title, summary):
            continue
        who = NATION_GOVT.get(nation, nation or "")
        if nation == "ni":
            m = re.search(r"consultations\.nidirect\.gov\.uk/([a-z]+)/", url or "")
            who = NI_DEPTS.get(m.group(1), who) if m else who
        out.append(_entry(_key(url), title, url, who, "government" if nation == "nhse" else "devolved", _kind(title), areas,
                          opened, closes, _plain(summary), tier,
                          {"scotland": "consult.gov.scot", "wales": "gov.wales", "ni": "NI Citizen Space",
                           "nhse": "NHS England engagement hub"}.get(nation, nation),
                          seen=seen))
    return out


_INQUIRY = re.compile(r"^(?P<who>[^:]+):\s*(?P<t>.*?)\s*\((?:Inquiry|[A-Z][a-z ]+)\)(?:,\s*evidence closes.*)?$")


def item_rows(conn):
    out = []
    for iid, kind, title, url, deadline, areas, tier, captured, extra in conn.execute(
            "SELECT id, item_type, title, url, deadline, issue_areas, tier, captured_at, extra FROM items "
            "WHERE item_type IN ('consultation', 'inquiry')"):
        areas = _areas(areas)
        if not areas:
            continue
        x = {}
        try:
            x = json.loads(extra) if extra else {}
        except (TypeError, ValueError):
            pass
        if kind == "inquiry":
            m = _INQUIRY.match(title or "")
            who, t = (m.group("who"), m.group("t")) if m else ("A Westminster committee", title)
            out.append(_entry(_key(url), t, url, who, "parliament", "Call for evidence", areas, None, deadline,
                              _plain(x.get("scope") or x.get("description") or ""), tier, "Committees API", seen=captured))
        else:
            t = re.sub(r"^(Consultation|Call for evidence):\s*", "", title or "")
            out.append(_entry(_key(url), t, url, x.get("organisation") or "UK Government", "government", _kind(title), areas,
                              x.get("opening_date"), deadline, _plain(x.get("description") or ""), tier, "GOV.UK", seen=captured))
    return out


def entries(conn, labels=None, hidden=None):
    """Every entry, one per link: committee calls first, then GOV.UK, the
    devolved governments and the weekly's items."""
    labels = labels or {}
    seen, out = set(), []
    for row in committee_rows(conn, hidden) + govuk_rows(conn, hidden) + devolved_rows(conn) + item_rows(conn):
        if row["key"] in seen:
            continue
        seen.add(row["key"])
        row["a"] = [str(labels.get(a, a)) for a in row["a"]]
        del row["key"]
        out.append(row)
    return out


CSS = """
.cs-kpis { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:.6rem; margin-bottom:1rem; }
.cs-kpis button { text-align:left; background:#fff; border:2px solid transparent; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; padding:.7rem .9rem; cursor:pointer; font-family:inherit; }
.cs-kpis button.on { border-color:#4285f4; }
.cs-kpis b { display:block; font:900 1.6rem/1.1 Roboto, sans-serif; color:#20242a; }
.cs-kpis b.red { color:#B80000; }
.cs-kpis span { font-size:.8rem; color:#5F6670; }
.cs-bar { display:flex; flex-wrap:wrap; gap:.5rem; align-items:center; background:#fff; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; padding:.55rem .7rem; margin-bottom:1rem; }
.cs-seg { display:inline-flex; flex-wrap:wrap; background:#EEF1F6; border-radius:999px; padding:3px; gap:2px; }
.cs-seg button { border:0; background:none; font:700 .8rem Roboto, sans-serif; color:#5F6670; padding:.45rem .75rem; border-radius:999px; cursor:pointer; }
.cs-seg button.on { background:#fff; color:#4285f4; box-shadow:0 1px 2px #0002; }
.cs-bar select, .cs-bar input { font:500 .84rem Roboto, sans-serif; border:1.5px solid #D6E4FD; border-radius:999px; padding:.42rem .85rem; background:#fff; }
.cs-bar input { flex:1; min-width:12rem; }
.cs-list { display:grid; gap:.7rem; }
.cs-c { background:#fff; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; padding:.85rem 1rem; display:grid; grid-template-columns:minmax(0,1fr) auto; gap:.35rem 1rem; border-left:5px solid #4285f4; }
.cs-c.soon { border-left-color:#B80000; } .cs-c.nodate { border-left-color:#C9D2DE; } .cs-c.closed { border-left-color:#C9D2DE; opacity:.9; }
.cs-c a.t { font:700 .98rem/1.3 Roboto, sans-serif; color:#20242a; text-decoration:none; }
.cs-c a.t:hover { color:#2F6FE0; text-decoration:underline; }
.cs-who { font:500 .82rem Roboto, sans-serif; color:#2F6FE0; }
.cs-d { grid-column:1/-1; font-size:.86rem; color:#3C4148; line-height:1.45; margin:0; }
.cs-meta { grid-column:1/-1; display:flex; flex-wrap:wrap; gap:.35rem .5rem; align-items:center; font-size:.76rem; color:#5F6670; }
.cs-chip { align-self:start; justify-self:end; font:700 .76rem/1 Roboto, sans-serif; padding:.42rem .65rem; border-radius:999px; background:#E8F0FE; color:#2F6FE0; white-space:nowrap; }
.cs-chip.soon { background:#FDE7E7; color:#B80000; } .cs-chip.nodate, .cs-chip.closed { background:#EEF1F6; color:#5F6670; }
.cs-tag { font:700 .66rem/1 Roboto, sans-serif; letter-spacing:.04em; padding:.3rem .45rem; border-radius:999px; background:#EEF1F6; color:#5F6670; white-space:nowrap; }
.cs-tag.t1 { background:#E6F4EA; color:#1B7F3B; } .cs-tag.t2 { background:#FFF3CD; color:#7A5B00; }
.cs-s { font-size:.76rem; color:#5F6670; }
.cs-empty { color:#5F6670; font-size:.9rem; background:#fff; border-radius:14px; padding:1rem; }
.cs-closed { margin-top:1.2rem; }
.cs-closed summary { cursor:pointer; font:900 1rem/1.2 Roboto, sans-serif; color:#20242a; padding:.6rem 0; }
.cs-closed .cs-list { margin-top:.4rem; }
.cs-foot { color:#8A9097; font-size:.78rem; margin-top:1rem; max-width:52rem; }
@media (max-width: 760px) { .cs-kpis { grid-template-columns:repeat(2,minmax(0,1fr)); } .cs-c { grid-template-columns:1fr; } .cs-chip { justify-self:start; } }
"""

JS = r"""
(function(){
  var D = window.CS, grp = '', kpi = '', q = '', area = '';
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function iso(d){ return d.getFullYear() + '-' + ('0' + (d.getMonth() + 1)).slice(-2) + '-' + ('0' + d.getDate()).slice(-2); }
  function days(a, b){ return Math.round((Date.UTC(+b.slice(0,4), +b.slice(5,7) - 1, +b.slice(8,10)) - Date.UTC(+a.slice(0,4), +a.slice(5,7) - 1, +a.slice(8,10))) / 864e5); }
  var M = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
  function day(s){ return s ? (+s.slice(8,10)) + ' ' + M[+s.slice(5,7) - 1] + ' ' + s.slice(0,4) : ''; }
  var today = iso(new Date()), since = iso(new Date(Date.now() - D.recent * 864e5));
  D.rows.forEach(function(r){
    if (r.cl) { r.n = days(today, r.cl); r.open = r.n >= 0 && !r.x; }
    else { r.n = null; r.open = !r.x; }
    r.recent = !r.open && ((r.cl && r.cl >= since) || (!r.cl && r.ls && r.ls >= since));
  });
  function chip(r){
    if (!r.open) return r.cl ? '<span class="cs-chip closed">closed ' + esc(day(r.cl)) + '</span>' : '<span class="cs-chip closed">no longer open' + (r.ls ? ' · last listed ' + esc(day(r.ls)) : '') + '</span>';
    if (r.n === null) return '<span class="cs-chip nodate">no closing date given</span>';
    var t = r.n === 0 ? 'closes today' : (r.n === 1 ? 'closes tomorrow' : 'closes in ' + r.n + ' days');
    return '<span class="cs-chip' + (r.n < 7 ? ' soon' : '') + '">' + t + '</span>';
  }
  function card(r){
    var cls = !r.open ? 'closed' : (r.n === null ? 'nodate' : (r.n < 7 ? 'soon' : ''));
    var dates = (r.op ? 'Opened ' + esc(day(r.op)) : 'Opening date not given') + ' · ' + (r.cl ? (r.open ? 'Closes ' : 'Closed ') + esc(day(r.cl)) : 'No closing date given');
    return '<div class="cs-c ' + cls + '"><div><a class="t" href="' + esc(r.u) + '" target="_blank" rel="noopener">' + esc(r.t) + ' ↗</a><div class="cs-who">' + esc(r.w) + '</div></div>' + chip(r) +
      (r.d ? '<p class="cs-d">' + esc(r.d) + '</p>' : '') +
      '<div class="cs-meta"><span class="cs-tag">' + esc(r.k) + '</span>' + r.a.map(function(a){ return '<span class="cs-tag">' + esc(a) + '</span>'; }).join('') +
      (r.tr ? '<span class="cs-tag t' + r.tr + '">Tier ' + r.tr + '</span>' : '') + '<span>' + dates + '</span><span>· ' + esc(r.s) + '</span></div></div>';
  }
  function match(r){ return (!grp || r.g === grp) && (!area || r.a.indexOf(area) >= 0) && (!q || (r.t + ' ' + r.w + ' ' + r.d + ' ' + r.a.join(' ')).toLowerCase().indexOf(q) >= 0); }
  function inKpi(r){ return !kpi || (kpi === 'soon' && r.n !== null && r.n < 7) || (kpi === 'month' && r.n !== null && r.n <= 30) || (kpi === 'nodate' && r.n === null); }
  function draw(){
    var open = D.rows.filter(function(r){ return r.open && match(r); });
    var counts = {all: open.length, soon: 0, month: 0, nodate: 0};
    open.forEach(function(r){ if (r.n === null) counts.nodate++; else { if (r.n < 7) counts.soon++; if (r.n <= 30) counts.month++; } });
    Object.keys(counts).forEach(function(k){ var el = document.getElementById('cs-n-' + k); if (el) el.textContent = counts[k]; });
    var shown = open.filter(inKpi).sort(function(a, b){ return (a.n === null) - (b.n === null) || (a.n || 0) - (b.n || 0) || a.t.localeCompare(b.t); });
    document.getElementById('cs-list').innerHTML = shown.map(card).join('') || '<p class="cs-empty">No open consultation or call for evidence matches.</p>';
    document.getElementById('cs-count').textContent = shown.length + ' shown';
    var closed = D.rows.filter(function(r){ return r.recent && match(r); }).sort(function(a, b){ return (b.cl || b.ls || '').localeCompare(a.cl || a.ls || ''); });
    document.getElementById('cs-n-closed').textContent = closed.length;
    document.getElementById('cs-closed-list').innerHTML = closed.map(card).join('') || '<p class="cs-empty">Nothing on our issues closed in the last ' + D.recent + ' days.</p>';
  }
  document.getElementById('cs-grp').addEventListener('click', function(ev){ var b = ev.target.closest('button'); if (!b) return;
    [].forEach.call(this.querySelectorAll('button'), function(x){ x.classList.toggle('on', x === b); }); grp = b.dataset.v; draw(); });
  document.getElementById('cs-kpis').addEventListener('click', function(ev){ var b = ev.target.closest('button'); if (!b) return;
    [].forEach.call(this.querySelectorAll('button'), function(x){ x.classList.toggle('on', x === b); }); kpi = b.dataset.k; draw(); });
  document.getElementById('cs-q').addEventListener('input', function(){ q = this.value.toLowerCase(); draw(); });
  document.getElementById('cs-area').addEventListener('change', function(){ area = this.value; draw(); });
  draw();
})();
"""


def page_html(rows, asof, groups=GROUPS, extra="", foot="", eyebrow="Consultations"):
    """The page itself, for any list of entries (_entry): the UK's below, and
    each country edition's (src/country_consultations_page.py, 28 October 2026)."""
    from src import brand
    issues = sorted({a for r in rows for a in r["a"]})
    kpis = (("", "all", "open on our issues"), ("soon", "soon", "close within 7 days"), ("month", "month", "close within 30 days"),
            ("nodate", "nodate", "no closing date given"))
    used = {r["g"] for r in rows}
    groups = [(g, l) for g, l in groups if g in used]
    return ("<!doctype html><html lang=\"en-GB\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>Consultations and calls for evidence · CitizenGO staff</title>"
            "<link href=\"https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&display=swap\" rel=\"stylesheet\">"
            "<style>body{font-family:Roboto,-apple-system,'Segoe UI',sans-serif;color:#20242a;margin:0}/*__BRAND_CSS__*/" + CSS + "</style></head><body>" +
            brand.header(e(eyebrow) + " · as of " + e(_day(asof)), "Consultations and calls for evidence") +
            '<div class="cs-kpis" id="cs-kpis">' + "".join(
                '<button data-k="{0}" class="{3}"><b id="cs-n-{1}"{4}>0</b><span>{2}</span></button>'.format(
                    k, n, e(t), "on" if not k else "", ' class="red"' if k == "soon" else "") for k, n, t in kpis) + '</div>'
            '<div class="cs-bar"><div class="cs-seg" id="cs-grp"><button data-v="" class="on">All</button>' + "".join(
                '<button data-v="{0}">{1}</button>'.format(g, e(l)) for g, l in groups) + '</div>'
            '<select id="cs-area" aria-label="Issue"><option value="">All issues</option>' + "".join(
                '<option>{0}</option>'.format(e(a)) for a in issues) + '</select>'
            '<input id="cs-q" type="search" placeholder="Find a consultation" aria-label="Find a consultation"><span class="cs-s" id="cs-count"></span></div>'
            '<div class="cs-list" id="cs-list"></div>'
            '<details class="cs-closed"><summary>Closed recently (<span id="cs-n-closed">0</span>)</summary><div class="cs-list" id="cs-closed-list"></div></details>' +
            extra + '<p class="cs-foot">' + foot + '</p>' +
            "<script>window.CS = " + json.dumps({"rows": rows, "recent": RECENT_DAYS}, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + ";\n" + JS + "</script></body></html>")


def build(site_dir, conn, area_labels=None, today=None):
    from src import brand, home_page, loose
    today = today or datetime.date.today()
    hidden = []
    rows = entries(conn, area_labels, hidden)
    asof = max([r["ls"] for r in rows if r["ls"]] or [today.isoformat()])
    guides = ""
    try:                                   # D4: the supporter guides, one page per drafted call
        from src import supporter_guides
        real = os.path.basename(os.path.abspath(site_dir)) == "partner_site"     # tests build elsewhere: no Today line
        guides = supporter_guides.list_html(supporter_guides.build(site_dir, conn, today, announce=real))
    except Exception as exc:               # noqa: BLE001
        print("  [gap] supporter guides not built: {0}".format(exc))
    page = page_html(rows, asof, GROUPS, guides + loose.hidden_html(hidden, "consultation or call", "consultations or calls"),
                     'Open consultations and calls for evidence on our issues from GOV.UK, Ofcom, the Scottish and Welsh '
                     'Governments, the Northern Ireland departments and Westminster select committees, closing soonest first. Countdowns are '
                     'worked out from today\'s date; under 7 days is red. Where a source gives no closing date the card says so. Closed recently '
                     'covers the last {0} days. Migration-only entries are left out, as across the site.'.format(RECENT_DAYS))
    path = os.path.join(site_dir, "consultations.html")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(brand.inject(page), "consultations.html"))
    return path
