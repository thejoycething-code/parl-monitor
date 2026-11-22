"""The staff site's Statements and publications archive (26 October 2026):
what government and Parliament have stated or published on our issues,
searchable and filterable, grouped by month, newest first.

    build(site_dir, conn, areas) -> path of site_dir/statements.html

Sources, all read from the store as the collectors left them:

  * statements (tools/pull_statements.py): written ministerial statements
    from the Written Statements API, and oral statements and urgent
    questions from the Hansard API, both Houses, since July 2024, kept when
    the taxonomy matched. The same statement made in both Houses is one
    entry with both Houses.
  * items with item_type 'statement' (run_weekly.py's wms and oral feeds):
    the week's statements, with the 'why it matters' line triage wrote. An
    item the statements table also has lends it that line; one it does not
    have is shown from its own title ("WMS (Commons): ...").
  * govuk_docs (tools/govuk_docs.py): GOV.UK guidance, policy papers, news,
    speeches, research and consultation outcomes on our issues, with
    govuk_text_reads counted in the footer (the texts read to find them).

Every row is a source's own: title, date, department and House as the
source gives them; the excerpt is the passage the taxonomy matched. Nothing
is summarised or scored here. Devolved government statements (Scottish
Government, Welsh Government, Northern Ireland Executive) are not collected
yet, and the footer says so. The data is embedded as JSON; the browser
filters, groups and pages it.
"""

from __future__ import annotations

import datetime
import html
import json
import os
import re

KINDS = (   # key, label, group
    ("written", "Written statement", "Statements to Parliament"),
    ("oral", "Oral statement", "Statements to Parliament"),
    ("urgent", "Urgent question", "Statements to Parliament"),
    ("guidance", "Guidance", "GOV.UK publications"),
    ("policy", "Policy paper", "GOV.UK publications"),
    ("news", "News", "GOV.UK publications"),
    ("speech", "Speech", "GOV.UK publications"),
    ("research", "Research and statistics", "GOV.UK publications"),
    ("consultation", "Consultation", "GOV.UK publications"),
    ("outcome", "Consultation outcome", "GOV.UK publications"),
    ("other", "Other publication", "GOV.UK publications"),
)
# GOV.UK's content_store_document_type -> our kind.
DOC_KINDS = {
    "guidance": "guidance", "detailed_guide": "guidance", "statutory_guidance": "guidance",
    "policy_paper": "policy", "impact_assessment": "policy",
    "news_story": "news", "press_release": "news", "world_news_story": "news",
    "speech": "speech", "authored_article": "speech",
    "research": "research", "official_statistics": "research", "national_statistics": "research",
    "independent_report": "research",
    "consultation": "consultation", "open_consultation": "consultation", "closed_consultation": "consultation",
    "consultation_outcome": "outcome",
}
_ITEM_TITLE = re.compile(r"^(WMS|Oral statement|Urgent Question|Private Notice Question) \((Commons|Lords)\):\s*(.*)$")


def e(text):
    return html.escape(str(text if text is not None else ""), quote=True)


def _areas(raw):
    return [int(x) for x in re.findall(r"\d+", raw or "")]


def _table(conn, name):
    return conn.execute("SELECT 1 FROM sqlite_master WHERE type IN ('table', 'view') AND name=?", (name,)).fetchone() is not None


def _norm(title):
    return re.sub(r"[^a-z0-9]+", " ", (title or "").lower()).strip()


def parliament_rows(conn, hidden=None):
    """Statements to Parliament, both Houses' copies merged into one entry.
    One the session judge scored 0 (src/loose.py) goes to `hidden`; its
    why-line fills "why it matters" where the weekly review wrote none."""
    from src import loose
    found = loose.verdicts(conn)
    why = {}
    weekly = []
    if _table(conn, "items"):
        for iid, title, url, day, w, areas, tier in conn.execute(
                "SELECT id, title, url, event_date, why_it_matters, issue_areas, tier FROM items WHERE item_type = 'statement'"):
            if w:
                why[iid] = w
            weekly.append((iid, title, url, day, w, areas, tier))
    raw, have = [], set()
    if _table(conn, "statements"):
        for (sid, kind, house, made, title, dept, minister, url, excerpt, areas, tier, linked) in conn.execute(
                "SELECT id, kind, house, made, title, department, minister, url, excerpt, areas, tier, linked FROM statements"):
            have.add(sid)
            if loose.set_aside(found, "statements", sid, hidden, title, url):
                continue
            raw.append({"id": sid, "k": kind, "house": house, "d": made, "t": (title or "").strip(), "dp": dept or "",
                        "w": minister or "", "u": url or "", "x": excerpt or "", "a": _areas(areas), "tier": tier,
                        "why": why.get(sid) or found.get(loose.item_id("statements", sid), (0, ""))[1], "linked": json.loads(linked or "[]")})
    for iid, title, url, day, w, areas, tier in weekly:
        if iid in have or not day:
            continue
        m = _ITEM_TITLE.match(title or "")
        kind, house, name = (m.group(1), m.group(2), m.group(3).strip()) if m else ("WMS", "", (title or "").strip())
        raw.append({"id": iid, "k": {"WMS": "written", "Oral statement": "oral"}.get(kind, "urgent"), "house": house,
                    "d": day[:10], "t": name, "dp": "", "w": "", "u": url or "", "x": "", "a": _areas(areas),
                    "tier": tier, "why": w or "", "linked": []})
    # One entry per statement: the other House's copy (linked, or the same
    # title, kind and department within ten days) joins it.
    raw.sort(key=lambda r: (r["d"], 0 if r["house"] == "Commons" else 1))
    out, by_id, by_key = [], {}, {}
    for r in raw:
        key = (r["k"], _norm(r["t"]), r["dp"])
        host = next((by_id[x] for x in r["linked"] if x in by_id), None)
        if host is None and key in by_key:
            cand = by_key[key]
            if (datetime.date.fromisoformat(r["d"]) - datetime.date.fromisoformat(cand["d"])).days <= 10 and \
                    r["house"] not in [h[0] for h in cand["hs"]]:
                host = cand
        if host is not None:
            host["hs"].append([r["house"], r["d"], r["u"]])
            host["a"] = sorted(set(host["a"]) | set(r["a"]))
            host["tier"] = min(x for x in (host["tier"], r["tier"], 9) if x is not None)
            host["why"] = host["why"] or r["why"]
            host["x"] = host["x"] or r["x"]
            host["dp"] = host["dp"] or r["dp"]
            by_id[r["id"]] = host
            continue
        entry = dict(r, hs=[[r["house"], r["d"], r["u"]]])
        out.append(entry)
        by_id[r["id"]] = entry
        by_key[key] = entry
    return out


def govuk_rows(conn, hidden=None):
    from src import loose
    if not _table(conn, "govuk_docs"):
        return []
    found = loose.verdicts(conn)
    out = []
    for path, title, doc_type, org, day, url, areas, desc, tier, source in conn.execute(
            "SELECT base_path, title, doc_type, organisation, public_updated_at, url, areas, description, tier, source "
            "FROM govuk_docs WHERE public_updated_at IS NOT NULL"):
        link = url or ("https://www.gov.uk" + path if (path or "").startswith("/") else "")
        if loose.set_aside(found, "govuk_docs", path, hidden, title, link):
            continue
        out.append({"id": "govuk:" + (path or url or title), "k": DOC_KINDS.get(doc_type or "", "other"),
                    "dt": (doc_type or "").replace("_", " "), "d": day[:10], "t": title or "",
                    "dp": "; ".join(x.strip() for x in (org or "").split(";") if x.strip()), "w": "",
                    "u": url or ("https://www.gov.uk" + path if (path or "").startswith("/") else ""),
                    "x": desc or "", "a": _areas(areas), "tier": tier,
                    "why": found.get(loose.item_id("govuk_docs", path), (0, ""))[1], "hs": [],
                    "src": {"ofcom": "Ofcom", "nhs-england": "NHS England"}.get(source or "", "GOV.UK")})
    return out


def entries(conn, labels, hidden=None):
    """[{...}] for the page, newest first, in the JSON's short keys."""
    rows = parliament_rows(conn, hidden) + govuk_rows(conn, hidden)
    rows.sort(key=lambda r: (r["d"], r["t"]), reverse=True)
    data = []
    for r in rows:
        data.append({
            "d": r["d"], "k": r["k"], "t": r["t"], "u": r["u"], "dp": r["dp"], "w": r.get("w") or "",
            "h": [[h, d, u] for h, d, u in r.get("hs") or [] if h],
            "a": [str(labels.get(a, a)) for a in r["a"]], "y": r.get("why") or "", "x": r.get("x") or "",
            "s": 1 if r.get("tier") == 1 else 0, "src": r.get("src") or "Parliament", "dt": r.get("dt") or ""})
    return data


CSS = """
.st-bar { display:flex; flex-wrap:wrap; gap:.5rem; align-items:center; background:#fff; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; padding:.55rem .7rem; margin-bottom:.6rem; }
.st-bar select, .st-bar input[type=search] { font:500 .84rem Roboto, sans-serif; border:1.5px solid #D6E4FD; border-radius:999px; padding:.42rem .85rem; background:#fff; max-width:100%; }
.st-bar input[type=search] { flex:1; min-width:12rem; }
.st-bar label { font:500 .8rem Roboto, sans-serif; color:#5F6670; display:inline-flex; gap:.3rem; align-items:center; }
.st-months { display:flex; gap:.35rem; overflow-x:auto; padding:.15rem 0 .6rem; margin-bottom:.4rem; }
.st-months button { flex:none; border:0; background:#EEF1F6; font:700 .76rem Roboto, sans-serif; color:#5F6670; padding:.4rem .7rem; border-radius:999px; cursor:pointer; }
.st-months button.on { background:#4285f4; color:#fff; }
.st-months button small { font-weight:500; opacity:.8; margin-left:.25rem; }
.st-m { font:900 1.05rem/1.2 Roboto, sans-serif; color:#20242a; margin:1.1rem 0 .5rem; display:flex; gap:.5rem; align-items:baseline; }
.st-m span { font:500 .8rem Roboto, sans-serif; color:#8A9097; }
.st-list { display:grid; gap:.55rem; }
.st-c { background:#fff; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; padding:.75rem .95rem; display:grid; gap:.35rem; border-left:5px solid #4285f4; }
.st-c.gov { border-left-color:#1B7F3B; }
.st-top { display:flex; flex-wrap:wrap; gap:.35rem .6rem; align-items:center; font-size:.76rem; color:#5F6670; }
.st-kind { font:700 .66rem/1 Roboto, sans-serif; letter-spacing:.04em; text-transform:uppercase; padding:.3rem .5rem; border-radius:999px; background:#E8F0FE; color:#2F6FE0; }
.st-c.gov .st-kind { background:#E6F4EA; color:#1B7F3B; }
.st-d { font-weight:700; color:#20242a; }
.st-c a.t { font:700 .98rem/1.3 Roboto, sans-serif; color:#20242a; text-decoration:none; }
.st-c a.t:hover { color:#2F6FE0; text-decoration:underline; }
.st-why { font-size:.86rem; color:#20242a; background:#FFF8E1; border-radius:8px; padding:.4rem .55rem; }
.st-x { font-size:.84rem; color:#454B53; line-height:1.45; }
.st-meta { display:flex; flex-wrap:wrap; gap:.3rem; }
.st-tag { font:500 .72rem/1 Roboto, sans-serif; padding:.28rem .5rem; border-radius:999px; background:#EEF1F6; color:#5F6670; }
.st-tag.broad { background:#fff; border:1px dashed #C9D0DA; }
.st-s { font-size:.78rem; color:#5F6670; }
.st-more { margin:1rem auto 0; display:block; border:0; background:#4285f4; color:#fff; font:700 .85rem Roboto, sans-serif; padding:.6rem 1.2rem; border-radius:999px; cursor:pointer; }
.st-empty { color:#5F6670; font-size:.9rem; }
.st-foot { color:#8A9097; font-size:.78rem; margin-top:1.2rem; max-width:56rem; line-height:1.5; }
@media (max-width: 700px) { .st-bar select { flex:1 1 45%; } }
"""

JS = r"""
(function(){
  var D = window.ST, rows = D.rows, PAGE = 60, shown = PAGE;
  var f = {area: '', kind: '', dept: '', month: '', q: '', strong: false};
  var KL = {}, KG = {}; D.kinds.forEach(function(k){ KL[k[0]] = k[1]; KG[k[0]] = k[2]; });
  var MONTHS = ['January','February','March','April','May','June','July','August','September','October','November','December'];
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function day(iso){ var p = iso.split('-'); return +p[2] + ' ' + MONTHS[+p[1] - 1].slice(0, 3) + ' ' + p[0]; }
  function mon(m){ var p = m.split('-'); return MONTHS[+p[1] - 1] + ' ' + p[0]; }
  rows.forEach(function(r){ r.m = r.d.slice(0, 7); r.z = (r.t + ' ' + r.dp + ' ' + r.w + ' ' + r.x + ' ' + r.y + ' ' + r.a.join(' ')).toLowerCase(); });
  function match(r, skipMonth){
    return (!f.area || r.a.indexOf(f.area) >= 0) && (!f.kind || (f.kind.charAt(0) === '@' ? KG[r.k] === f.kind.slice(1) : r.k === f.kind)) &&
      (!f.dept || r.dp.split('; ').indexOf(f.dept) >= 0) && (skipMonth || !f.month || r.m === f.month) &&
      (!f.strong || r.s) && (!f.q || f.q.split(/\s+/).every(function(w){ return r.z.indexOf(w) >= 0; }));
  }
  function card(r){
    var gov = KG[r.k] !== 'Statements to Parliament';
    var houses = r.h.length > 1 ? r.h.map(function(h){ return h[2] ? '<a href="' + esc(h[2]) + '" target="_blank" rel="noopener">' + esc(h[0]) + ' ' + esc(day(h[1]).slice(0, -5)) + '</a>' : esc(h[0]); }).join(' and ') :
      (r.h.length ? esc(r.h[0][0]) : '');
    return '<div class="st-c' + (gov ? ' gov' : '') + '"><div class="st-top"><span class="st-kind">' + esc(KL[r.k] || r.k) + '</span><span class="st-d">' + esc(day(r.d)) + '</span>' +
      (houses ? '<span>' + houses + '</span>' : '') + (r.dp ? '<span>' + esc(r.dp) + '</span>' : '') + (gov && r.src !== 'GOV.UK' ? '<span>' + esc(r.src) + '</span>' : '') + '</div>' +
      (r.u ? '<a class="t" href="' + esc(r.u) + '" target="_blank" rel="noopener">' + esc(r.t) + ' ↗</a>' : '<b class="t">' + esc(r.t) + '</b>') +
      (r.w ? '<span class="st-s">' + esc(r.w) + '</span>' : '') +
      (r.y ? '<div class="st-why"><b>Why it matters:</b> ' + esc(r.y) + '</div>' : '') +
      (r.x ? '<div class="st-x">' + esc(r.x) + '</div>' : '') +
      '<div class="st-meta">' + r.a.map(function(a){ return '<span class="st-tag">' + esc(a) + '</span>'; }).join('') +
      (r.s ? '' : '<span class="st-tag broad" title="Matched a broader (tier 2) term or a watched name only">broader match</span>') + '</div></div>';
  }
  function months(){
    var n = {}; rows.forEach(function(r){ if (match(r, true)) n[r.m] = (n[r.m] || 0) + 1; });
    var all = D.months.filter(function(m){ return n[m]; });
    document.getElementById('st-months').innerHTML = '<button data-m="" class="' + (f.month ? '' : 'on') + '">All months</button>' + all.map(function(m){
      return '<button data-m="' + m + '" class="' + (f.month === m ? 'on' : '') + '">' + esc(mon(m).replace(/^(\w{3})\w*/, '$1')) + '<small>' + n[m] + '</small></button>'; }).join('');
  }
  function draw(){
    var hit = rows.filter(function(r){ return match(r, false); }), out = [], last = '';
    hit.slice(0, shown).forEach(function(r){
      if (r.m !== last) { last = r.m; var c = hit.filter(function(x){ return x.m === r.m; }).length;
        out.push('<h2 class="st-m">' + esc(mon(r.m)) + '<span>' + c + ' on our issues</span></h2>'); }
      out.push(card(r));
    });
    document.getElementById('st-list').innerHTML = out.join('') || '<p class="st-empty">Nothing matches. Clear a filter or the search.</p>';
    document.getElementById('st-count').textContent = hit.length + ' of ' + rows.length;
    var more = document.getElementById('st-more');
    more.style.display = hit.length > shown ? '' : 'none';
    more.textContent = 'Show ' + Math.min(PAGE, hit.length - shown) + ' more (' + (hit.length - shown) + ' left)';
    months();
  }
  function on(id, ev, fn){ document.getElementById(id).addEventListener(ev, function(x){ fn.call(this, x); shown = PAGE; draw(); }); }
  on('st-area', 'change', function(){ f.area = this.value; });
  on('st-kind', 'change', function(){ f.kind = this.value; });
  on('st-dept', 'change', function(){ f.dept = this.value; });
  on('st-strong', 'change', function(){ f.strong = this.checked; });
  on('st-q', 'input', function(){ f.q = this.value.toLowerCase().trim(); });
  on('st-months', 'click', function(ev){ var b = ev.target.closest('button'); if (b) f.month = b.dataset.m; });
  document.getElementById('st-more').addEventListener('click', function(){ shown += PAGE; draw(); });
  draw();
})();
"""


def page_html(data, today, eyebrow, title, foot, kinds=KINDS, extra="", labels=None):
    """The page for any entries()-shaped data: the UK's, and each country
    edition's (src/country_statements_page.py, 28 October 2026). `foot` is
    HTML."""
    from src import brand
    labels = labels or {}
    months = sorted({r["d"][:7] for r in data}, reverse=True)
    # Issue order as the taxonomy numbers them, Migration last (as the Breakfast Briefing).
    order = [str(labels[k]) for k in sorted(labels, key=lambda k: (k == 11, k))]
    used = {a for r in data for a in r["a"]}
    issues = [a for a in order if a in used] + sorted(used - set(order))
    depts = {}
    for r in data:
        for dp in (r["dp"].split("; ") if r["dp"] else []):
            depts[dp] = depts.get(dp, 0) + 1
    kinds_used = {r["k"] for r in data}
    groups = []
    for key, label, group in kinds:
        if key in kinds_used:
            if not groups or groups[-1][0] != group:
                groups.append((group, []))
            groups[-1][1].append((key, label))
    kind_opts = "".join('<optgroup label="{0}"><option value="@{0}">All {1}</option>{2}</optgroup>'.format(
        e(g), e(g if g.startswith("GOV") else g[0].lower() + g[1:]), "".join('<option value="{0}">{1}</option>'.format(k, e(l)) for k, l in ks)) for g, ks in groups)
    payload = json.dumps({"rows": data, "months": months, "kinds": [list(k) for k in kinds]},
                         ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return ("<!doctype html><html lang=\"en-GB\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>Statements and publications · CitizenGO staff</title>"
            "<link href=\"https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&display=swap\" rel=\"stylesheet\">"
            "<style>body{font-family:Roboto,-apple-system,'Segoe UI',sans-serif;color:#20242a;margin:0}/*__BRAND_CSS__*/" + CSS + "</style></head><body>" +
            brand.header(eyebrow + " · as of " + e(today.strftime("%-d %B %Y")), title) +
            '<div class="st-bar"><select id="st-area" aria-label="Issue"><option value="">All issues</option>' +
            "".join('<option>{0}</option>'.format(e(a)) for a in issues) + '</select>'
            '<select id="st-kind" aria-label="Kind"><option value="">All kinds</option>' + kind_opts + '</select>'
            '<select id="st-dept" aria-label="Department"><option value="">All departments</option>' +
            "".join('<option value="{0}">{0} ({1})</option>'.format(e(d), n) for d, n in sorted(depts.items(), key=lambda x: (-x[1], x[0]))) +
            '</select><input id="st-q" type="search" placeholder="Search titles, excerpts, ministers" aria-label="Search">'
            '<label><input id="st-strong" type="checkbox"> Strong matches only</label><span class="st-s" id="st-count"></span></div>'
            '<div class="st-months" id="st-months"></div>'
            '<div class="st-list" id="st-list"></div><button class="st-more" id="st-more" type="button">Show more</button>' +
            extra + '<p class="st-foot">' + foot + '</p>' +
            "<script>window.ST = " + payload + ";\n" + JS + "</script></body></html>")


def build(site_dir, conn, area_labels=None, today=None):
    from src import brand, home_page, loose
    today = today or datetime.date.today()
    labels = area_labels or {}
    hidden = []
    data = entries(conn, labels, hidden)
    n_parl = sum(1 for r in data if r["src"] == "Parliament")
    reads = 0
    try:
        reads = conn.execute("SELECT COUNT(*) FROM govuk_text_reads").fetchone()[0]
    except Exception:                                       # noqa: BLE001
        reads = 0
    first = min((r["d"] for r in data if r["src"] == "Parliament"), default="")
    page = page_html(data, today, "Statements and publications", "What government and Parliament have said on our issues",
                     e(
                "Statements to Parliament ({0}): written ministerial statements from the UK Parliament Written Statements API, "
                "and oral statements and urgent questions from Hansard, both Houses, since {1}. The same statement made in "
                "both Houses is shown once, with a link for each. Lords oral statements are read when their title matches our "
                "issues or repeats a Commons statement kept here, so a Lords-only statement whose title does not say so is missed. "
                "GOV.UK publications ({2}) come from the weekly GOV.UK read ({3} texts read so far). "
                "Devolved government statements (Scottish Government, Welsh Government, Northern Ireland Executive) are not "
                "collected yet. Every entry is kept because it matched the monitor's issue taxonomy; \"broader match\" marks "
                "one that matched only a broader term or a watched name. The excerpt is the passage that matched; \"why it "
                "matters\" appears where the weekly review or the weekly judge wrote one.").format(
                    "{0:,}".format(n_parl), _long(first) if first else "July 2024", "{0:,}".format(len(data) - n_parl),
                    "{0:,}".format(reads)),
                     extra=loose.hidden_html(hidden, "statement or publication", "statements or publications"), labels=labels)
    path = os.path.join(site_dir, "statements.html")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(brand.inject(page), "statements.html"))
    return path


def _long(iso):
    try:
        return datetime.date.fromisoformat(iso[:10]).strftime("%B %Y")
    except ValueError:
        return iso
