"""The staff site's Committees page (26 October 2026): committee scrutiny on
our issues across Westminster (Commons, Lords and joint committees),
Holyrood, the Senedd and the Northern Ireland Assembly. A tab per
legislature; a card per inquiry that opens in place to its terms of
reference, evidence sessions with their witnesses, and its reports and
Government responses; and a "coming up" strip of the next evidence sessions,
worked out in the browser from the reader's own date, so the page never goes
stale between builds.

    build(site_dir, conn, areas) -> path of site_dir/committees.html

SOURCES, all as the store holds them; nothing is inferred:
  * Westminster: committee_business, committee_sessions, committee_witnesses
    and committee_publications (tools/pull_committees.py, from the Committees
    API, committees-api.parliament.uk): business of this Parliament whose
    title or terms of reference the taxonomy matches, plus every inquiry the
    weekly's committee feed put in items. A witness who is an MP or a peer
    links to their profile (/politicians/mps/<id>.html, /politicians/peers/
    <id>.html) where the API gives the member's id.
  * Stormont: ni_agenda (the Assembly's committee agendas) rows the taxonomy
    matched, one card per subject, a session per agenda slot.
  * Senedd: sd_agenda rows of bodies other than Plenary, and sd_committees
    for each committee's next meeting.
  * Holyrood: sp_agenda rows of bodies other than the Chamber, and
    sp_committees for the committees sitting this session.
  Each devolved tab says what is not collected: the stores hold agendas, not
  inquiries' terms of reference, witness lists, reports or responses.

Open calls for evidence have a page of their own (/consultations.html); a
card shows its committee's deadline and links there. Migration-only business
is left out, as everywhere (partner.HIDDEN_AREAS).
"""

from __future__ import annotations

import datetime
import html
import json
import os
import re

HIDDEN = (11,)
LEGISLATURES = (
    ("westminster", "Westminster"),
    ("holyrood", "Holyrood"),
    ("senedd", "Senedd"),
    ("stormont", "Stormont"),
)
SCOPE_CHARS = 900


def e(text):
    return html.escape(str(text if text is not None else ""), quote=True)


def _day(iso):
    try:
        return datetime.date.fromisoformat(str(iso)[:10]).strftime("%-d %B %Y")
    except (TypeError, ValueError):
        return ""


def _table(conn, name):
    return bool(conn.execute("SELECT 1 FROM sqlite_master WHERE type IN ('table', 'view') AND name=?", (name,)).fetchone())


def _areas(raw):
    try:
        return [int(a) for a in json.loads(raw or "[]")]
    except (TypeError, ValueError):
        return []


def _shown(areas):
    return [a for a in areas if a not in HIDDEN]


def summary(scope, limit=SCOPE_CHARS):
    """The terms of reference as the source wrote them, cut at a paragraph
    (or, failing that, a sentence) near `limit` characters."""
    text = (scope or "").strip()
    if len(text) <= limit:
        return text, False
    paras, out = text.split("\n\n"), ""
    for p in paras:
        if out and len(out) + len(p) + 2 > limit:
            break
        out = (out + "\n\n" + p) if out else p
    if len(out) > limit:
        cut = out[:limit]
        stop = max(cut.rfind(". "), cut.rfind("? "))
        out = cut[:stop + 1] if stop > limit // 3 else cut.rsplit(" ", 1)[0] + " …"
    return out, True


def member_link(member_id, house):
    if not member_id:
        return ""
    if house == "Commons":
        return "/politicians/mps/{0}.html".format(int(member_id))
    if house == "Lords":
        return "/politicians/peers/{0}.html".format(int(member_id))
    return ""


def westminster(conn, labels, today, hidden=None):
    """Inquiries on our issues; one the session judge scored 0 (src/loose.py)
    goes to `hidden`."""
    from src import loose
    if not _table(conn, "committee_business"):
        return []
    found = loose.verdicts(conn)
    item_areas = {}
    if _table(conn, "items"):
        for iid, areas in conn.execute("SELECT id, issue_areas FROM items WHERE item_type = 'inquiry'"):
            m = re.match(r"committee:(\d+)$", iid or "")
            if m:
                item_areas[int(m.group(1))] = _areas(areas)
    cards = []
    opp = opposition_names()
    for b in conn.execute("SELECT * FROM committee_business WHERE kept = 1 ORDER BY id DESC").fetchall():
        b = dict(b)
        areas = _shown(_areas(b["areas"]) or item_areas.get(b["id"], []))
        if not areas or loose.set_aside(found, "committee_business", b["id"], hidden, b["title"], b["url"]):
            continue
        sessions = []
        for s in conn.execute("SELECT * FROM committee_sessions WHERE business_id = ? ORDER BY start", (b["id"],)).fetchall():
            wit = []
            for w in conn.execute("SELECT * FROM committee_witnesses WHERE activity_id = ? ORDER BY position", (s["activity_id"],)):
                orgs = json.loads(w["organisations"] or "[]")
                wit.append({"n": w["name"], "o": [[o.get("name") or "", o.get("role") or ""] for o in orgs],
                            "m": member_link(w["member_id"], w["member_house"])})
            sessions.append({"d": s["start"], "e": s["end"], "ty": s["activity_type"] or "", "loc": s["location"] or "",
                             "tr": s["transcript_url"] or "", "w": wit})
        pubs = [dict(p) for p in conn.execute(
            "SELECT * FROM committee_publications WHERE business_id = ? ORDER BY published DESC, id DESC", (b["id"],))]
        written = written_rows(conn, b["id"], opp)
        answered = {p["response_to"] for p in pubs if p["response_to"]}
        periods = json.loads(b["evidence_periods"] or "[]")
        open_calls = [p for p in periods if p.get("open") or (p.get("end") and p["end"][:10] >= today.isoformat())]
        sc, cut = summary(b["scope"])
        cards.append({
            "i": "w{0}".format(b["id"]), "t": b["title"], "ty": b["type"] or "", "c": b["committee"] or "",
            "h": b["house"] or "", "st": "closed" if b["close_date"] and b["close_date"] <= today.isoformat() else "open",
            "od": b["open_date"] or "", "cd": b["close_date"] or "", "sc": sc, "more": cut, "u": b["url"],
            "ar": [labels.get(a, str(a)) for a in areas],
            "ev": [{"e": p.get("end") or "", "o": bool(p in open_calls)} for p in periods if p.get("type") in (None, "WrittenEvidence")],
            "s": sessions,
            "p": [{"d": p["published"] or "", "ty": p["type"] or "", "t": p["description"], "u": p["url"],
                   "dep": p["responding_department"] or "", "rt": p["response_to"] or 0, "id": p["id"],
                   "ans": p["id"] in answered} for p in pubs],
            "we": written})
    return cards


def opposition_names(path=None):
    """{lower-case name: organisation} from config/opposition.yaml, for G3's flag."""
    import yaml
    path = path or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config", "opposition.yaml")
    try:
        with open(path, encoding="utf-8") as fh:
            orgs = (yaml.safe_load(fh) or {}).get("orgs") or []
    except (OSError, ValueError):
        return {}
    return {n.lower(): o["name"] for o in orgs for n in (o.get("names") or [o.get("name")]) if n}


def written_rows(conn, business_id, opp=None):
    """G3: who submitted written evidence, the other side's campaigns first (by
    config/opposition.yaml). [{n, u, d, opp}]."""
    if not _table(conn, "committee_written_evidence"):
        return []
    opp = opp or {}
    out = []
    for r in conn.execute("SELECT * FROM committee_written_evidence WHERE business_id = ? ORDER BY published DESC, id DESC",
                          (business_id,)):
        names = json.loads(r["organisations"] or "[]") or json.loads(r["witnesses"] or "[]")
        label = ", ".join(names) or (r["reference"] or "Submission {0}".format(r["id"]))
        hit = next((org for n in names for key, org in opp.items() if key in n.lower()), None)
        out.append({"n": label, "u": r["url"] or "", "d": r["published"] or "", "opp": hit or ""})
    out.sort(key=lambda w: (not w["opp"],))
    return out


GENERIC = re.compile(r"(?i)^(oral|written)?\s*(briefing|evidence|submission|paper)s?(\s+(from|by)\b.*)?$")


def _subject(business):
    """An agenda item's subject: the text before its first ' - ', ' – ' or ':',
    passing over a lead-in that names only the kind of item ('Oral Briefing:
    Ending Violence Against Women and Girls Strategy - officials')."""
    parts = [p.strip() for p in re.split(r"\s+[-–—]\s+|:\s+", business or "") if p.strip()]
    while len(parts) > 1 and GENERIC.match(parts[0]):
        parts.pop(0)
    return parts[0] if parts else (business or "").strip()


def agenda_cards(rows, prefix, labels, today):
    """Cards from agenda rows [(dated, committee, business, kind, when, url, areas)],
    one per committee and subject, a session per row."""
    groups = {}
    for dated, committee, business, kind, when, url, areas in rows:
        shown = _shown(_areas(areas))
        if not shown:
            continue
        key = (committee or "", _subject(business).lower())
        g = groups.setdefault(key, {"c": committee or "", "t": _subject(business), "ar": set(), "s": []})
        g["ar"].update(shown)
        g["s"].append({"d": dated, "e": "", "ty": kind or "", "loc": when or "", "tr": "", "w": [], "b": business, "u": url or ""})
    cards = []
    for n, g in enumerate(sorted(groups.values(), key=lambda g: max(s["d"] for s in g["s"]), reverse=True)):
        g["s"].sort(key=lambda s: s["d"])
        cards.append({"i": "{0}{1}".format(prefix, n), "t": g["t"], "ty": "Agenda items", "c": g["c"], "h": "",
                      "st": "open" if g["s"][-1]["d"][:10] >= today.isoformat() else "closed",
                      "od": g["s"][0]["d"], "cd": "", "sc": "", "more": False, "u": "",
                      "ar": [labels.get(a, str(a)) for a in sorted(g["ar"])], "ev": [], "s": g["s"], "p": []})
    return cards


def stormont(conn, labels, today):
    if not _table(conn, "ni_agenda"):
        return [], ""
    rows = conn.execute("SELECT dated, committee, business, item_type, session, NULL, areas FROM ni_agenda "
                        "ORDER BY dated, event_id, item_order").fetchall()
    span = conn.execute("SELECT COUNT(*), MIN(dated), MAX(dated) FROM ni_agenda").fetchone()
    cards = agenda_cards(rows, "n", labels, today)
    note = ("From the Assembly's committee agendas: {0} agenda items held, {1} to {2}; each card is one subject on "
            "our issues and each line a slot on a committee's agenda, as the Assembly titles it. Not collected: inquiry "
            "terms of reference, witness lists, committee reports and Executive responses, which the Assembly "
            "publishes on its committee pages rather than in the open data the monitor reads.").format(
                span[0], _day(span[1]), _day(span[2])) if span and span[0] else ""
    return cards, note


def devolved(conn, table, body_skip, committees_sql, labels, today, name):
    cards, held, span, committees = [], 0, (None, None), []
    if _table(conn, table):
        rows = conn.execute("SELECT dated, body, business, item_type, item_time, url, areas FROM {0} WHERE body != ? "
                            "ORDER BY dated, item_order".format(table), (body_skip,)).fetchall()
        held = len(rows)
        if rows:
            span = (rows[0][0], rows[-1][0])
        cards = agenda_cards(rows, table[:2], labels, today)
    try:
        committees = [list(r) for r in conn.execute(committees_sql)]
    except Exception:                                   # noqa: BLE001  (a store without the table)
        committees = []
    return cards, held, span, committees


def page_html(legs, kpis, today, extra, foot, legislatures=LEGISLATURES, eyebrow="Committees", first="westminster"):
    """The page for any set of legs (each {label, cards, committees, note,
    about}): the UK's, and each country edition's (src/country_committees_page.py,
    28 October 2026). `foot` is HTML; `first` is the tab shown first."""
    from src import brand
    js = JS if first == "westminster" else JS.replace("'westminster'", json.dumps(first).replace('"', "'"))
    issues = sorted({a for leg in legs.values() for c in leg["cards"] for a in c["ar"]})
    data = {"legs": legs}
    return ("<!doctype html><html lang=\"en-GB\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>Committees on our issues · CitizenGO staff</title>"
            "<link href=\"https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&display=swap\" rel=\"stylesheet\">"
            "<style>body{font-family:Roboto,-apple-system,'Segoe UI',sans-serif;color:#20242a;margin:0}/*__BRAND_CSS__*/" + CSS + "</style></head><body>" +
            brand.header(eyebrow + " · built " + e(_day(today)), "Committee scrutiny on our issues") +
            '<div class="cm-kpis" id="cm-kpis">' + "".join(
                '<button data-k="{0}"><b>{1}</b><span>{2}</span></button>'.format(k, n, e(t)) for k, n, t in kpis) + '</div>'
            '<div class="cm-panel cm-up"><h3>Coming up</h3><div class="cm-strip" id="cm-up"></div></div>'
            '<div class="cm-bar"><div class="cm-seg" id="cm-leg">' + "".join(
                '<button data-v="{0}" class="{1}">{2} <small>{3}</small></button>'.format(
                    s, "on" if s == first else "", e(l), len(legs[s]["cards"])) for s, l in legislatures) + '</div>'
            '<div class="cm-seg" id="cm-house"><button data-v="" class="on">All</button><button data-v="Commons">Commons</button>'
            '<button data-v="Lords">Lords</button><button data-v="Joint">Joint</button></div>' +
            '<div class="cm-seg" id="cm-st"><button data-v="" class="on">All</button><button data-v="open">Open</button>'
            '<button data-v="closed">Closed</button></div>'
            '<select id="cm-area" aria-label="Issue"><option value="">All issues</option>' + "".join(
                '<option>{0}</option>'.format(e(a)) for a in issues) + '</select>'
            '<input id="cm-q" type="search" placeholder="Find an inquiry, witness or organisation" aria-label="Find">'
            '<span class="cm-s" id="cm-count"></span></div>'
            '<p class="cm-about" id="cm-about"></p>'
            '<div class="cm-list" id="cm-list"></div>'
            '<div class="cm-panel" id="cm-comm-p"><h3>Committees</h3><div class="cm-comm" id="cm-comm"></div></div>' +
            extra + '<p class="cm-foot">' + foot + '</p>' +
            "<script>window.CM = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") +
            ";\n" + js + "</script></body></html>")


def build(site_dir, conn, area_labels=None, today=None):
    from src import brand, home_page, loose
    today = today or datetime.date.today()
    labels = {int(k): v for k, v in (area_labels or {}).items() if str(k).isdigit()}
    legs = {}
    hidden = []
    west = westminster(conn, labels, today, hidden)
    have_west = _table(conn, "committee_business") and conn.execute("SELECT 1 FROM committee_business LIMIT 1").fetchone()
    legs["westminster"] = {
        "label": "Westminster", "cards": west, "committees": [],
        "note": "" if have_west else "Not collected yet: the first pull of the Committees API (tools/pull_committees.py) has not run.",
        "about": ("Commons, Lords and joint committees, from the Committees API: business of this Parliament (since July 2024) "
                  "whose title or terms of reference touch our issues. Click a card for its sessions, witnesses and publications.")}
    sp_cards, sp_held, sp_span, sp_comm = devolved(
        conn, "sp_agenda", "Chamber",
        "SELECT name, NULL FROM sp_committees WHERE valid_until IS NULL OR valid_until >= date('now') ORDER BY name",
        labels, today, "Holyrood")
    legs["holyrood"] = {
        "label": "Holyrood", "cards": sp_cards, "committees": sp_comm, "note": "",
        "about": ("Committee agenda items on our issues from parliament.scot's What's on (" + (
            "{0} committee items held, {1} to {2}".format(sp_held, _day(sp_span[0]), _day(sp_span[1])) if sp_held else
            "no committee agenda held yet: the Parliament publishes them a few days ahead, and the store holds the Chamber's only") +
            "). Not collected: inquiries, calls for views, witnesses, reports and Scottish Government responses.")}
    sd_cards, sd_held, sd_span, sd_comm = devolved(
        conn, "sd_agenda", "Plenary",
        "SELECT name, next_meeting FROM sd_committees WHERE committee_id != '908' ORDER BY name",
        labels, today, "Senedd")
    legs["senedd"] = {
        "label": "Senedd", "cards": sd_cards, "committees": sd_comm, "note": "",
        "about": ("Committee agenda items on our issues from the Senedd's meetings service (" + (
            "{0} committee items held, {1} to {2}".format(sd_held, _day(sd_span[0]), _day(sd_span[1])) if sd_held else
            "no committee agenda held") + "). Not collected: inquiries' terms of reference, consultations, witness lists, "
            "reports and Welsh Government responses.")}
    ni_cards, ni_note = stormont(conn, labels, today)
    ni_comm = []
    if _table(conn, "ni_committees"):
        ni_comm = [[n, None] for (n,) in conn.execute("SELECT name FROM ni_committees ORDER BY name")]
    legs["stormont"] = {"label": "Stormont", "cards": ni_cards, "committees": ni_comm, "note": "",
                        "about": ni_note or "No committee agenda held for the Assembly."}
    for slug, leg in legs.items():
        if not leg["cards"] and not leg["note"]:
            leg["empty"] = "No committee business on our issues in what the store holds."
    n_open = sum(1 for c in west if c["st"] == "open")
    n_ev = sum(1 for c in west if any(p["o"] for p in c["ev"]))
    n_rep = sum(1 for c in west for p in c["p"] if p["ty"] == "Report")
    n_unans = sum(1 for c in west for p in c["p"] if p["ty"] == "Report" and not p["ans"])
    kpis = [("", len(west), "Westminster business on our issues"), ("open", n_open, "still open"),
            ("evidence", n_ev, "taking written evidence"), ("report", n_rep, "reports published") if not n_unans else
            ("noresp", n_unans, "reports with no Government response listed")]
    page = page_html(legs, kpis, today, loose.hidden_html(hidden, "Westminster inquiry", "Westminster inquiries"),
                     'Every date, witness and publication is the legislature\'s own, as the monitor last collected it. '
                     'Open calls for evidence, with their deadlines, are on <a href="/consultations.html">Consultations</a>. '
                     'Links to committees.parliament.uk are Parliament\'s canonical addresses.')
    path = os.path.join(site_dir, "committees.html")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(brand.inject(page), "committees.html"))
    return path


CSS = """
.cm-kpis { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:.6rem; margin-bottom:1rem; }
.cm-kpis button { text-align:left; background:#fff; border:2px solid transparent; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; padding:.7rem .9rem; cursor:pointer; font-family:inherit; }
.cm-kpis button.on { border-color:#4285f4; }
.cm-kpis b { display:block; font:900 1.6rem/1.1 Roboto, sans-serif; color:#20242a; }
.cm-kpis span { font-size:.8rem; color:#5F6670; }
.cm-panel { background:#fff; border-radius:16px; box-shadow:0 1px 3px #2B2F3314; padding:.9rem 1rem; margin-bottom:1rem; }
.cm-panel h3 { font:900 1rem/1.2 Roboto, sans-serif; margin:0 0 .6rem; color:#20242a; }
.cm-strip { display:flex; gap:.6rem; overflow-x:auto; padding-bottom:.2rem; }
.cm-strip .u { flex:0 0 15rem; background:#F4F7FC; border-radius:10px; padding:.55rem .65rem; font-size:.8rem; cursor:pointer; display:grid; gap:.2rem; }
.cm-strip .u:hover { background:#E8F0FE; }
.cm-strip .d { font:900 .74rem/1.15 Roboto, sans-serif; color:#2F6FE0; text-transform:uppercase; }
.cm-bar { display:flex; flex-wrap:wrap; gap:.5rem; align-items:center; background:#fff; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; padding:.55rem .7rem; margin-bottom:.6rem; }
.cm-seg { display:inline-flex; background:#EEF1F6; border-radius:999px; padding:3px; gap:2px; }
.cm-seg button { border:0; background:none; font:700 .8rem Roboto, sans-serif; color:#5F6670; padding:.45rem .75rem; border-radius:999px; cursor:pointer; }
.cm-seg button small { font-weight:500; opacity:.75; }
.cm-seg button.on { background:#fff; color:#4285f4; box-shadow:0 1px 2px #0002; }
.cm-bar select, .cm-bar input { font:500 .84rem Roboto, sans-serif; border:1.5px solid #D6E4FD; border-radius:999px; padding:.42rem .85rem; background:#fff; }
.cm-bar input { flex:1; min-width:12rem; }
.cm-about { color:#5F6670; font-size:.84rem; margin:.2rem 0 .8rem; max-width:60rem; }
.cm-list { display:grid; grid-template-columns:repeat(auto-fill,minmax(20rem,1fr)); gap:.7rem; margin-bottom:1rem; }
.cm-c { background:#fff; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; padding:.85rem .95rem; display:grid; gap:.45rem; cursor:pointer; border-left:5px solid transparent; align-content:start; }
.cm-c.open { border-left-color:#4285f4; }
.cm-c.open-detail { grid-column:1/-1; cursor:default; }
.cm-c b.t { font:700 .95rem/1.3 Roboto, sans-serif; color:#20242a; }
.cm-row { display:flex; justify-content:space-between; align-items:baseline; gap:.5rem; flex-wrap:wrap; }
.cm-s { font-size:.76rem; color:#5F6670; }
.cm-tag { font:700 .66rem/1 Roboto, sans-serif; letter-spacing:.04em; padding:.3rem .45rem; border-radius:999px; background:#EEF1F6; color:#5F6670; white-space:nowrap; }
.cm-tag.open { background:#E8F0FE; color:#2F6FE0; } .cm-tag.ev { background:#FFF3CD; color:#7A5B00; }
.cm-tag.Commons { background:#E6F4EA; color:#1B7F3B; } .cm-tag.Lords { background:#FCE8E6; color:#B80000; } .cm-tag.Joint { background:#F3E8FD; color:#6A1B9A; }
.cm-det { display:none; grid-template-columns:minmax(0,1.2fr) minmax(0,1fr); gap:1rem; border-top:1px solid #EEF1F6; padding-top:.7rem; }
.cm-c.open-detail .cm-det { display:grid; }
.cm-det h4 { font:900 .82rem/1.2 Roboto, sans-serif; margin:.2rem 0 .45rem; color:#20242a; text-transform:uppercase; letter-spacing:.03em; }
.cm-sc { font-size:.85rem; line-height:1.45; white-space:pre-line; color:#20242a; }
.cm-box { background:#F4F7FC; border-radius:10px; padding:.55rem .7rem; font-size:.83rem; }
.cm-box + .cm-box { margin-top:.45rem; }
.cm-box a, .cm-foot a, .cm-about a { font-weight:700; color:#2F6FE0; text-decoration:none; }
.cm-box ul { margin:.3rem 0 0; padding-left:1.1rem; } .cm-box li { margin:.15rem 0; }
.cm-comm { display:grid; grid-template-columns:repeat(auto-fill,minmax(17rem,1fr)); gap:.3rem .9rem; font-size:.82rem; }
.cm-empty { color:#5F6670; font-size:.9rem; }
.cm-foot { color:#8A9097; font-size:.78rem; margin-top:1rem; max-width:52rem; }
@media (max-width: 980px) { .cm-det { grid-template-columns:1fr; } .cm-kpis { grid-template-columns:repeat(2,minmax(0,1fr)); } }
"""

JS = r"""
(function(){
  var D = window.CM, cur = 'westminster', house = '', st = '', kpi = '', q = '', area = '';
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  var MON = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
  function day(iso){ if (!iso) return ''; var p = iso.slice(0, 10).split('-'); return (+p[2]) + ' ' + MON[+p[1] - 1] + ' ' + p[0]; }
  function hm(iso){ var t = (iso || '').slice(11, 16); if (!t || t === '00:00') return ''; var h = +t.slice(0, 2), m = t.slice(3);
    return (h % 12 || 12) + (m === '00' ? '' : '.' + m) + (h < 12 ? 'am' : 'pm'); }
  function now(){ var d = new Date(); function z(n){ return (n < 10 ? '0' : '') + n; }
    return d.getFullYear() + '-' + z(d.getMonth() + 1) + '-' + z(d.getDate()); }
  var TODAY = now();
  function evOpen(c){ return c.ev.filter(function(p){ return p.o && (!p.e || p.e.slice(0, 10) >= TODAY); }); }
  function wit(w){ var who = w.m ? '<a href="' + esc(w.m) + '">' + esc(w.n) + '</a>' : esc(w.n);
    var o = w.o.map(function(x){ return esc(x[1] ? x[1] + ', ' + x[0] : x[0]); }).join('; ');
    return '<li>' + who + (o ? ' <span class="cm-s">· ' + o + '</span>' : '') + '</li>'; }
  function sess(s){
    var head = '<b>' + day(s.d) + (hm(s.d) ? ', ' + hm(s.d) : '') + '</b>' + (s.ty ? ' · ' + esc(s.ty) : '') + (s.loc ? ' <span class="cm-s">· ' + esc(s.loc) + '</span>' : '');
    var body = s.b ? '<br>' + (s.u ? '<a href="' + esc(s.u) + '" target="_blank" rel="noopener">' + esc(s.b) + ' ↗</a>' : esc(s.b)) : '';
    var ws = s.w && s.w.length ? '<ul>' + s.w.map(wit).join('') + '</ul>' : (s.b ? '' : '<br><span class="cm-s">No witnesses listed.</span>');
    return '<div class="cm-box">' + head + body + ws + (s.tr ? '<br><a href="' + esc(s.tr) + '" target="_blank" rel="noopener">Transcript ↗</a>' : '') + '</div>'; }
  function pub(p){ return '<div class="cm-box"><b>' + esc(p.ty) + '</b> · ' + day(p.d) + '<br><a href="' + esc(p.u) + '" target="_blank" rel="noopener">' + esc(p.t) + ' ↗</a>' +
    (p.ty === 'Report' ? '<br><span class="cm-s">' + (p.ans ? 'Government response published' : 'No Government response listed yet') + (p.dep ? ' · responding: ' + esc(p.dep) : '') + '</span>' : '') + '</div>'; }
  function face(c){
    var ev = evOpen(c), reps = c.p.filter(function(p){ return p.ty === 'Report'; }), resp = c.p.filter(function(p){ return p.ty === 'Government Response' || p.rt; });
    var nw = c.s.reduce(function(n, s){ return n + (s.w ? s.w.length : 0); }, 0);
    var bits = [c.s.length + ' ' + (c.su ? c.su[c.s.length === 1 ? 0 : 1] : (c.s.length === 1 ? 'session' : 'sessions'))];
    if (nw) bits.push(nw + (nw === 1 ? ' witness' : ' witnesses'));
    if (reps.length) bits.push('report ' + day(reps[0].d));
    if (resp.length) bits.push('response ' + day(resp[0].d));
    return '<div class="cm-row"><span class="cm-s">' + esc(c.c || 'Committee not named by the API') + '</span>' + (c.h ? '<span class="cm-tag ' + esc(c.h) + '">' + esc(c.h) + '</span>' : '') + '</div>' +
      '<b class="t">' + esc(c.t) + '</b>' +
      (ev.length ? '<div><span class="cm-tag ev">Written evidence closes ' + day(ev[0].e) + (hm(ev[0].e) ? ', ' + hm(ev[0].e) : '') + '</span> <a class="cm-s" href="/consultations.html">Consultations →</a></div>' : '') +
      '<div class="cm-row"><span class="cm-s">' + bits.join(' · ') + '</span><span class="cm-tag ' + (c.st === 'open' ? 'open' : '') + '">' +
      (c.ty === 'Agenda items' ? (c.st === 'open' ? 'On the agenda' : 'Past agenda') : (c.st === 'open' ? 'Open' : 'Closed ' + day(c.cd))) + '</span></div>' +
      '<span class="cm-s">' + esc(c.ar.join(', ')) + (c.ty && c.ty !== 'Agenda items' ? ' · ' + esc(c.ty) : '') + '</span>'; }
  function detail(c){
    var left = (c.sc ? '<h4>Terms of reference</h4><div class="cm-sc">' + esc(c.sc) + '</div>' + (c.more ? '<p class="cm-s">Cut short: the full text is on the inquiry page.</p>' : '') : '') +
      (c.u ? '<p><a class="cm-s" href="' + esc(c.u) + '" target="_blank" rel="noopener"><b>The inquiry on committees.parliament.uk ↗</b></a>' + (c.od ? ' <span class="cm-s">· opened ' + day(c.od) + '</span>' : '') + '</p>' : '') +
      (c.ev.length ? '<h4>Written evidence</h4>' + c.ev.map(function(p){ return '<div class="cm-box">' + (p.o && (!p.e || p.e.slice(0, 10) >= TODAY) ? 'Open: closes ' : 'Closed ') + day(p.e) + (hm(p.e) ? ', ' + hm(p.e) : '') + '</div>'; }).join('') : '') +
      (c.we && c.we.length ? '<h4>Who submitted written evidence (' + c.we.length + ')</h4>' + c.we.slice(0, 40).map(function(w){
        return '<div class="cm-box">' + (w.opp ? '<span class="cm-tag" style="background:#FDE7E7;color:#B80000">Other side</span> ' : '') +
          (w.u ? '<a href="' + esc(w.u) + '" target="_blank" rel="noopener">' + esc(w.n) + ' ↗</a>' : esc(w.n)) + (w.d ? ' <span class="cm-s">' + day(w.d) + '</span>' : '') + '</div>'; }).join('') +
        (c.we.length > 40 ? '<p class="cm-s">And ' + (c.we.length - 40) + ' more on the inquiry page.</p>' : '') : '') +
      (c.p.length ? '<h4>Publications</h4>' + c.p.map(pub).join('') : (c.ty === 'Agenda items' ? '' : '<h4>Publications</h4><p class="cm-s">No report or response yet.</p>'));
    var right = '<h4>' + (c.sh || (c.ty === 'Agenda items' ? 'On the agenda' : 'Evidence sessions')) + '</h4>' + (c.s.length ? c.s.slice().reverse().map(sess).join('') : '<p class="cm-s">No public session listed.</p>');
    return '<div class="cm-det"><div>' + left + '</div><div>' + right + '</div></div>'; }
  function card(c){ return '<div class="cm-c ' + (c.st === 'open' ? 'open' : '') + '" id="' + esc(c.i) + '">' + face(c) + detail(c) + '</div>'; }
  function text(c){ return (c.t + ' ' + c.c + ' ' + c.ar.join(' ') + ' ' + c.s.map(function(s){ return (s.b || '') + ' ' + (s.w || []).map(function(w){ return w.n + ' ' + w.o.map(function(x){ return x.join(' '); }).join(' '); }).join(' '); }).join(' ')).toLowerCase(); }
  function keep(c){
    if (house && c.h !== house) return false;
    if (st && c.st !== st) return false;
    if (area && c.ar.indexOf(area) < 0) return false;
    if (kpi === 'open' && c.st !== 'open') return false;
    if (kpi === 'evidence' && !evOpen(c).length) return false;
    if (kpi === 'report' && !c.p.some(function(p){ return p.ty === 'Report'; })) return false;
    if (kpi === 'noresp' && !c.p.some(function(p){ return p.ty === 'Report' && !p.ans; })) return false;
    return !q || text(c).indexOf(q) >= 0; }
  function draw(){
    var L = D.legs[cur], rows = L.cards.filter(keep);
    document.getElementById('cm-house').style.display = cur === 'westminster' ? '' : 'none';
    document.getElementById('cm-about').textContent = L.about || '';
    document.getElementById('cm-list').innerHTML = L.note ? '<p class="cm-empty">' + esc(L.note) + '</p>' :
      (rows.map(card).join('') || '<p class="cm-empty">' + esc(L.cards.length ? 'Nothing matches.' : (L.empty || 'Nothing held.')) + '</p>');
    document.getElementById('cm-count').textContent = L.note ? '' : rows.length + ' of ' + L.cards.length;
    var cm = L.committees || [];
    document.getElementById('cm-comm-p').style.display = cm.length ? '' : 'none';
    document.getElementById('cm-comm').innerHTML = cm.map(function(x){ return '<div>' + esc(x[0]) + (x[1] ? ' <span class="cm-s">· next meets ' + day(x[1]) + '</span>' : '') + '</div>'; }).join('');
  }
  function up(){
    var all = [];
    Object.keys(D.legs).forEach(function(k){ D.legs[k].cards.forEach(function(c){ c.s.forEach(function(s){
      if (s.d && s.d.slice(0, 10) >= TODAY) all.push({k: k, c: c, s: s}); }); }); });
    all.sort(function(a, b){ return a.s.d < b.s.d ? -1 : a.s.d > b.s.d ? 1 : 0; });
    document.getElementById('cm-up').innerHTML = all.slice(0, 12).map(function(x, n){
      var w = (x.s.w || []).slice(0, 3).map(function(w){ return esc(w.n); }).join(', ') + ((x.s.w || []).length > 3 ? ' …' : '');
      return '<div class="u" data-n="' + n + '"><span class="d">' + day(x.s.d).slice(0, -5) + (hm(x.s.d) ? ' · ' + hm(x.s.d) : '') + ' · ' + esc(D.legs[x.k].label) + '</span>' +
        '<b>' + esc(x.c.t) + '</b><span class="cm-s">' + esc(x.c.c) + '</span>' + (w ? '<span class="cm-s">' + w + '</span>' : (x.s.b && x.s.b !== x.c.t ? '<span class="cm-s">' + esc(x.s.b) + '</span>' : '')) + '</div>'; }).join('') ||
      '<p class="cm-empty">No evidence session on our issues is listed from today.</p>';
    document.getElementById('cm-up').onclick = function(ev){ var u = ev.target.closest('.u'); if (!u) return; var x = all[+u.dataset.n];
      pick('cm-leg', x.k); cur = x.k; house = ''; st = ''; kpi = ''; q = ''; area = ''; reset(); draw();
      var el = document.getElementById(x.c.i); if (el) { el.classList.add('open-detail'); el.scrollIntoView({behavior: 'smooth', block: 'start'}); } };
  }
  function pick(id, v){ [].forEach.call(document.getElementById(id).querySelectorAll('button'), function(b){ b.classList.toggle('on', b.dataset.v === v); }); }
  function reset(){ pick('cm-house', ''); pick('cm-st', ''); document.getElementById('cm-q').value = ''; document.getElementById('cm-area').value = '';
    [].forEach.call(document.querySelectorAll('#cm-kpis button'), function(b){ b.classList.remove('on'); }); }
  function seg(id, set){ var el = document.getElementById(id); el.addEventListener('click', function(ev){ var b = ev.target.closest('button'); if (!b) return;
    pick(id, b.dataset.v); set(b.dataset.v); draw(); }); }
  seg('cm-leg', function(v){ cur = v; });
  seg('cm-house', function(v){ house = v; });
  seg('cm-st', function(v){ st = v; });
  document.getElementById('cm-kpis').addEventListener('click', function(ev){ var b = ev.target.closest('button'); if (!b) return;
    var on = !b.classList.contains('on'); [].forEach.call(this.querySelectorAll('button'), function(x){ x.classList.remove('on'); });
    if (on) b.classList.add('on'); kpi = on ? b.dataset.k : ''; if (cur !== 'westminster') { cur = 'westminster'; pick('cm-leg', cur); } draw(); });
  document.getElementById('cm-q').addEventListener('input', function(){ q = this.value.toLowerCase(); draw(); });
  document.getElementById('cm-area').addEventListener('change', function(){ area = this.value; draw(); });
  document.getElementById('cm-list').addEventListener('click', function(ev){ if (ev.target.closest('a')) return; var c = ev.target.closest('.cm-c');
    if (c && !ev.target.closest('.cm-det')) c.classList.toggle('open-detail'); });
  up(); draw();
})();
"""
