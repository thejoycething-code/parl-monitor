"""The staff site's home page: this week's edition as a dashboard.

Christopher, 19 October 2026: "make it like the weekly slack monitor and base
this current week of that data", in the Campaign styling
(docs/cgo-app-mockups.html, direction 3), with a left sidebar linking the
main tools (How did your MP vote, the 5CA and the rest), showing the UK
edition and offering the countries where full monitors are planned. The
agreed mockup is docs/cgo-dashboard-mockup.html. The site is CitizenGO's own
staff site for now; a partner layer comes later.

Built from the edition markdown run_monday.py writes (the redacted copy the
site already publishes as edition.html), section by section: the sections
the weekly edition carries get their own cards, and any section this module
does not know is still shown, as a plain card, so a change to the edition
never drops content from the home page. Read only.

    build(site_dir, markdown, week, counts) -> path of home.html

partner.write_home makes home.html the site's index.html.
"""

from __future__ import annotations

import datetime
import html
import json
import os
import re

from src import country_site, home_template, parties
from src.partner import _inline, topic_rank

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE = os.path.join(ROOT, "templates", "home_page.html")

# The edition switcher. "live": a full monitor on this site; "dev": a weekly
# edition already runs, the full monitor is being built; "plan": planned.
COUNTRIES = (
    ("Full monitor", (("gb", "United Kingdom", "live", "/"),)),
    ("Weekly edition now, monitor in development", (
        ("eu", "European Union", "dev", None), ("ie", "Ireland", "dev", None),
        ("us", "United States", "dev", None), ("au", "Australia", "dev", None),
        ("ca", "Canada", "dev", None), ("de", "Germany", "dev", None),
        ("fr", "France", "dev", None), ("es", "Spain", "dev", None),
        ("it", "Italy", "dev", None), ("pl", "Poland", "dev", None),
        ("pt", "Portugal", "dev", None), ("nl", "Netherlands", "dev", None),
        ("be", "Belgium", "dev", None), ("at", "Austria", "dev", None),
        ("ch", "Switzerland", "dev", None), ("hr", "Croatia", "dev", None),
        ("hu", "Hungary", "dev", None), ("sk", "Slovakia", "dev", None),
        ("mx", "Mexico", "dev", None), ("br", "Brazil", "dev", None),
        ("ar", "Argentina", "dev", None), ("latam", "Rest of Latin America", "dev", None))),
    ("Planned", (("un", "United Nations", "plan", "/un/members.html"),  # member states and envoys (src/un_profiles.py, 18 Dec 2026)
                  ("africa", "Africa", "plan", None))),
)
STATUS_WORD = {"live": "LIVE", "dev": "SOON", "plan": "PLANNED"}

# (icon, label, href, count key or None, soon)
TOOLS = (
    # Westminster's vote page on the shared template since 23 October 2026
    # (src/uk_vote_pages.py; Chris, "Remove the partner vote trackers"): the
    # old /mp-votes.html is gone and not redirected.
    # Politician Profiles take the place of "How did they vote?" (Christopher, 23
    # October 2026): every MP, peer, MSP, MS and MLA, each with their votes under
    # the profile (src/politicians.py); the vote pages stay, linked from there.
    ("✓", "Politician Profiles", "/politicians.html", None, False),
    ("⌂", "Constituencies & Councils", "/constituencies.html", None, False),     # councils added 25 Oct 2026
    ("☑", "Elections", "/elections.html", None, False),                       # src/elections_page.py (26 Oct 2026)
    ("◐", "5CA", "/5ca.html", None, False),      # By issue and Matrix, MPs and peers: the page's own toolbar
    ("✎", "Petitions", "/petitions.html", "petitions", False),
    ("?", "Questions and answers", "/questions.html", None, False),
    ("⚑", "Vote briefs", "/vote-briefs.html", None, False),        # the division briefs (src/vote_brief_pages.py, 22 October 2026)
    ("⚖", "Vote forecast", "/vote-forecast.html", None, False),    # upcoming votes member by member, with leverage (tools/make_vote_forecast.py, 27 November 2026)
    ("✪", "Campaign briefs", "/campaign-briefs.html", None, False),  # RF4 briefs with their 5CA (src/campaign_brief_pages.py, 18 November 2026)
    ("✦", "Debate packs", "/debate-packs.html", None, False),     # UK library (src/debate_packs.py, 20 October 2026)
)

# The UK edition's second group (Christopher, 26 October 2026: "Suggest a sidebar
# category to house all of these"): Parliament's and government's business.
# Bills leads it; Acts and SIs live inside Bills.
GOVERNMENT = (
    ("§", "Bills", "/bills.html", None, False),           # Acts and SIs inside it (src/bills_page.py)
    ("▤", "Committees", "/committees.html", None, False),
    ("☎", "Sitting alerts", "/alerts.html", None, False),   # James Bot's top three + UK council moments (src/alerts_page.py, 22 December 2026)
    ("✉", "Consultations", "/consultations.html", None, False),
    ("✍", "Early day motions", "/edms.html", None, False),
    ("❝", "Statements & publications", "/statements.html", None, False),
    ("♔", "Ministers & departments", "/ministers.html", None, False),
    ("⚖", "Courts & judgments", "/courts.html", None, False),
    ("▥", "Sitting calendar", "/sittings.html", None, False),
)


def flag(code):
    if code == "gb":
        return "\U0001F1EC\U0001F1E7"
    if code == "eu":
        return "\U0001F1EA\U0001F1FA"
    if code == "un":
        return "\U0001F1FA\U0001F1F3"
    if code == "latam":
        return "\U0001F30E"
    if code == "africa":
        return "\U0001F30D"
    return "".join(chr(0x1F1E6 + ord(c) - ord("a")) for c in code)


# ---------------------------------------------------------------- parsing

_ITALIC = re.compile(r"(?<![*\w])\*([^*\n]+)\*(?![*\w])")


def md(text):
    """Inline markdown to HTML: escape, bold, links (partner._inline), italics."""
    return _ITALIC.sub(r"<em>\1</em>", _inline(text or ""))


def strip_md(text):
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text or "")
    return re.sub(r"[*_`]", "", text).strip()


def _cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def parse(markdown):
    """{title, edition, date, sitting: [..], sections: [{level, name, intro,
    tables: [{head, rows}], items: [..], quotes: [[..]], paras: [..]}]}"""
    out = {"title": None, "edition": None, "date": None, "sitting": [], "sections": []}
    lines = (markdown or "").splitlines()
    cur = None
    quote = None
    table = None

    def section(level, name):
        return {"level": level, "name": name.strip(), "intro": [], "tables": [], "items": [],
                "quotes": [], "paras": []}

    for raw in lines:
        line = raw.rstrip()
        if line.startswith("# ") and out["title"] is None:
            out["title"] = line[2:].strip()
            continue
        m = re.match(r"^###\s+Edition\s+(\d+)\s*·\s*([^·]+)", line)
        if m and cur is None:
            out["edition"], out["date"] = int(m.group(1)), m.group(2).strip()
            continue
        m = re.match(r"^###\s+Week commencing.*\|\s*Edition\s+(\d+)", line)
        if m and cur is None:
            out["edition"] = int(m.group(1))
            continue
        m = re.match(r"^\*Sitting this week:\*\s*(.*)$", line)
        if m:
            out["sitting"] = [s.strip() for s in m.group(1).split(" · ") if s.strip()]
            continue
        m = re.match(r"^(#{2,3})\s+(.*)$", line)
        if m:
            cur = section(len(m.group(1)), m.group(2))
            out["sections"].append(cur)
            quote = table = None
            continue
        if cur is None:
            continue
        if line.startswith(">"):
            text = line[1:].strip()
            if quote is None:
                quote = []
                cur["quotes"].append(quote)
            if text:
                quote.append(text)
            continue
        quote = None
        if line.startswith("|"):
            cells = _cells(line)
            if table is None:
                table = {"head": cells, "rows": []}
                cur["tables"].append(table)
            elif not all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
                table["rows"].append(cells)
            continue
        table = None
        if re.match(r"^\s*[-*]\s+", line):
            cur["items"].append(re.sub(r"^\s*[-*]\s+", "", line))
        elif line.strip():
            if line.strip().startswith("*") and line.strip().endswith("*") and not cur["tables"] \
                    and not cur["items"] and not cur["quotes"]:
                cur["intro"].append(line.strip().strip("*"))
            else:
                cur["paras"].append(line.strip())
    return out


def big_dates(section):
    """Blockquotes 'BIG DATE · **day** · WHERE · issue' + title + context."""
    out = []
    for q in section["quotes"]:
        head = strip_md(q[0]).split(" · ") if q else []
        when = head[1] if len(head) > 1 else ""
        where = head[2] if len(head) > 2 else ""
        issue = " · ".join(head[3:]) if len(head) > 3 else ""
        body = [x for x in q[1:] if not x.startswith(("*Context:*", "*Why it matters:*"))]
        ctx = next((x for x in q[1:] if x.startswith("*Context:*")), "")
        why = next((x for x in q[1:] if x.startswith("*Why it matters:*")), "")
        out.append({"when": when, "where": where, "issue": issue,
                    "body": body[0] if body else "", "context": ctx.replace("*Context:*", "").strip(),
                    "why": why.replace("*Why it matters:*", "").strip()})
    return out


# ---------------------------------------------------------------- render

def e(text):
    return html.escape(str(text or ""), quote=True)


PLACE = {"COMMONS": "p-c", "LORDS": "p-l", "NI ASSEMBLY": "p-ni", "JOINT COMMITTEE": "p-jc",
         "HOLYROOD": "p-ni", "SENEDD": "p-ni", "OFCOM": "p-of", "NI GOVT": "p-gov"}


def place(where):
    w = strip_md(where).upper()
    return '<span class="pill {0}">{1}</span>'.format(PLACE.get(w, "p-gov"), e(w))


SIDEBAR_MOBILE = """
@media (max-width: 980px) {
  .cgo-app { grid-template-columns:minmax(0,1fr) !important; }
  .side { position:fixed; inset:0 auto 0 0; width:17rem; z-index:60; transform:translateX(-100%); transition:transform .2s; }
  .side.open { transform:none; box-shadow:0 0 0 100vmax #0006; }
  .cgo-burger { display:block !important; }
  /* C1 phone pass (22 November 2026): the search bar (z-index 60) covered
     the menu button and the open sidebar on every wrapped page. */
  .side { z-index:80 !important; }
  .cgo-burger { z-index:85 !important; box-shadow:none !important; }
  .side.open ~ .cgo-burger { display:none !important; }
}"""


def sidebar_css():
    """The sidebar's styles (and the palette they use), lifted from the home
    page template so a tool page built elsewhere -- the MP vote page, the 5CA
    -- carries exactly the same sidebar."""
    with open(TEMPLATE, encoding="utf-8") as handle:
        t = handle.read()
    # The palette is scoped to the sidebar, so a page's own variables (the MP
    # vote page has its own --line) are untouched.
    root = t[t.index(":root"):t.index("}", t.index(":root")) + 1].replace(":root", ".side, .cgo-burger", 1)
    side = t[t.index("/* ---------- sidebar ---------- */"):t.index("/* ---------- main ---------- */")]
    return root + "\n" + side + """
.cgo-app { display:grid; grid-template-columns:17rem minmax(0,1fr); min-height:100vh; }
/* A host page's own generic rules must not restyle the sidebar (the MP vote
   page styles .logo as its old top-bar lockup). */
.side { font:15px/1.5 Roboto, -apple-system, "Segoe UI", sans-serif; color:var(--ink); text-align:left; }
.side .logo { font-size:15px; font-weight:400; letter-spacing:normal; text-transform:none; color:var(--head); }
.side .logo b { text-transform:none; letter-spacing:normal; }
.side a { text-decoration:none; }
.cgo-main { min-width:0; }
.cgo-burger { display:none; position:fixed; top:10px; left:10px; z-index:55; background:var(--blue); color:#fff;
  border:0; border-radius:10px; width:40px; height:40px; font-size:1.2rem; cursor:pointer; box-shadow:0 4px 12px #0003; }
.menu span.dim, .menu a.dim { display:flex; align-items:center; gap:.5rem; padding:.35rem .5rem; border-radius:8px; color:#8A9097; font-size:.86rem; }
.nav span.off { display:flex; align-items:center; gap:.65rem; padding:.42rem .55rem; color:#8A9097; font-size:.9rem; }
""" + SIDEBAR_MOBILE


SHELL_SCRIPT = """<script>
document.addEventListener('click', e => { const d = document.querySelector('.edition'); if (d && d.open && !d.contains(e.target)) d.open = false; });
</script>"""


def shell(active, counts=None, built=None, edition=None):
    """(open, close) HTML that wraps a tool page's body in the shared sidebar
    (a country edition's sidebar when `edition` is given: src/country_site.py)."""
    return ('<div class="cgo-app">' + sidebar(active, counts, built, edition) +
            '<button class="cgo-burger" aria-label="Menu" onclick="document.getElementById(\'side\').classList.toggle(\'open\')">&#9776;</button>'
            '<div class="cgo-main">', '</div></div>' + SHELL_SCRIPT)


# Which sidebar link is "on" for a page the shell wraps, by its path on the site.
ACTIVE = (
    (r"^5ca(-.*)?\.html$", "/5ca.html"),
    (r"^(home|index)\.html$", "home"), (r"^politicians(/.*)?\.html$", "/politicians.html"),
    (r"^(uk|sp|sd|ni)-votes\.html$", "/politicians.html"), (r"^(constituencies|councils)(/.*)?\.html$", "/constituencies.html"), (r"^bills(/.*)?\.html$", "/bills.html"), (r"^elections\.html$", "/elections.html"), (r"^committees\.html$", "/committees.html"), (r"^alerts\.html$", "/alerts.html"), (r"^consultations(/.*)?\.html$", "/consultations.html"), (r"^edms\.html$", "/edms.html"), (r"^statements\.html$", "/statements.html"), (r"^ministers\.html$", "/ministers.html"), (r"^meetings\.html$", "/ministers.html"), (r"^courts\.html$", "/courts.html"), (r"^sittings\.html$", "/sittings.html"), (r"^petitions\.html$", "/petitions.html"), (r"^debate-packs(/.*)?\.html$", "/debate-packs.html"), (r"^questions\.html$", "/questions.html"),
    (r"^vote-briefs(/.*)?\.html$", "/vote-briefs.html"), (r"^vote-forecast\.html$", "/vote-forecast.html"), (r"^vote-day/.*\.html$", "/bills.html"),
    (r"^today\.html$", "/today.html"), (r"^jobs\.html$", "/jobs.html"), (r"^check\.html$", "/today.html"),
    (r"^campaign-briefs(/.*)?\.html$", "/campaign-briefs.html"),

)
WRAP_CSS = """
/* A page wrapped in the shell (tools/wrap_site.py): its own centred body
   becomes a centred column beside the sidebar. */
body[data-cgo] { max-width:none !important; margin:0 !important; padding:0 !important; }
body[data-cgo] .masthead { display:none; }      /* the old partner lockup: the sidebar carries the name now */
.cgo-page { max-width:68rem; margin:0 auto; padding:1rem 1.5rem 3rem; }
@media (max-width: 980px) { .cgo-page { padding:3.4rem 1rem 2rem; } }
"""


def active_for(path):
    """The sidebar link a site path belongs under ('issue-abortion.html' -> '/issues.html')."""
    for pattern, href in ACTIVE:
        if re.search(pattern, path):
            return href
    return None


def wrap(page, path):
    """Put a page built elsewhere into the shared sidebar. A page that already
    has it gets the current sidebar in place, so wrapping twice is harmless.
    A lean member profile page (src/country_pages.py, LEAN_MARK) is left
    alone: its edition's shell script draws the sidebar."""
    if "data-cgo-lean" in page[:2000]:
        return page
    if 'id="side"' in page and ("data-cgo" in page or 'class="cgo-app"' in page):
        return global_bar(fca_bar(_refresh(page, path), path), path)      # ours: bring the sidebar up to date
    if path in ("home.html", "index.html") and _NAV.search(page):
        # This week keeps its own layout (no top bar) but gets today's sidebar,
        # so a sidebar change (the key-debate badge and box, 20 October 2026)
        # reaches it at the next deploy, not the next Monday.
        return _refresh(page, path)
    if "cgo-app" in page or 'id="side"' in page:       # its own sidebar (the tracker, the home page)
        return page
    active, edition = country_site.page_edition(path, active_for(path))
    top, bottom = shell(active, edition=edition)
    css = "<style>" + sidebar_css() + WRAP_CSS + "</style>"
    page = page.replace("</head>", css + "</head>", 1) if "</head>" in page else css + page
    m = re.search(r"<body\b[^>]*>", page)
    if m:
        tag = m.group(0)[:-1] + " data-cgo>"
        page = page[:m.start()] + tag + top + '<div class="cgo-page">' + page[m.end():]
    else:
        page = top + '<div class="cgo-page">' + page
    end = page.rfind("</body>")
    tail = "</div>" + bottom
    return global_bar(fca_bar(page[:end] + tail + page[end:] if end >= 0 else page + tail, path), path)


# The 5CA's four views under one sidebar link, switched by a toolbar that
# stays at the top of the page (Christopher, 19 October 2026, option 2 of
# docs/5ca-nav-mockups/), and since the same day a third view, the Chamber
# (docs/cgo-5ca-chamber-controls.html). path -> (House, view).
FCA_VIEWS = {"5ca.html": ("c", "i"), "5ca-matrix.html": ("c", "m"), "5ca-chamber.html": ("c", "ch"),
             "5ca-peers.html": ("l", "i"), "5ca-peers-matrix.html": ("l", "m"), "5ca-peers-chamber.html": ("l", "ch")}
_FCA_PATH = {v: k for k, v in FCA_VIEWS.items()}
_FCA_BAR = re.compile(r"<!--fca-bar-->.*?<!--/fca-bar-->", re.S)
FCA_CSS = """
.fca-bar { position:sticky; top:0; z-index:40; display:flex; align-items:center; gap:1.2rem; flex-wrap:wrap;
  padding:.6rem 2rem; background:#fffffff2; backdrop-filter:blur(6px); border-bottom:1px solid #E3E8F0;
  font-family:Roboto,-apple-system,"Segoe UI",sans-serif; }
.fca-bar a { text-decoration:none; }
.fca-bar .t { font-size:1.05rem; font-weight:900; color:#2B2F33; }
.fca-bar .tabs { display:flex; gap:.3rem; }
.fca-bar .tabs a { border-radius:9px; padding:.4rem .8rem; font-weight:700; font-size:.86rem; color:#52575C; }
.fca-bar .tabs a:hover { background:#F4F7FC; }
.fca-bar .tabs a.on { background:#EEF4FF; color:#4285f4; }
.fca-bar .seg { margin-left:auto; display:inline-flex; background:#fff; border:1px solid #D6E4FD; border-radius:999px; padding:3px; }
.fca-bar .seg a { border-radius:999px; padding:.3rem 1rem; font-weight:700; font-size:.82rem; color:#4285f4; }
.fca-bar .seg a.on { background:#4285f4; color:#fff; }
@media (max-width: 980px) { .fca-bar { padding:.55rem 1rem .55rem 3.6rem; gap:.6rem; } .fca-bar .seg { margin-left:0; } }"""


# The slim blue bar on every page (Christopher, 20 October 2026, option U5
# of docs/cgo-universal-search-options.html, "a slim U5"): the site search
# across the middle and a way back to This week at the top right. Self-
# contained (its own style and script) so any page can carry it.
_GBAR = re.compile(r"<!--gbar-->.*?<!--/gbar-->", re.S)
GBAR_CSS = """
.gbar { position:relative; z-index:60; display:flex; align-items:center; gap:.8rem; padding:.55rem 2rem; background:#4285f4;
  font-family:Roboto,-apple-system,"Segoe UI",sans-serif; }
.gbar .gs { position:relative; flex:1; max-width:40rem; margin:0 auto; }
.gbar .gs input { width:100%; border:0; border-radius:999px; padding:.5rem 1rem .5rem 2.2rem; font:inherit; font-size:.9rem; color:#2B2F33;
  background:#fff; }
.gbar .gs::before { content:"\\2315"; position:absolute; left:.85rem; top:50%; transform:translateY(-52%); color:#8A9097; font-size:1rem; pointer-events:none; z-index:1; }
.gbar .gs input:focus { outline:3px solid #ffffff80; }
.gbar .home { flex:none; display:inline-flex; align-items:center; gap:.35rem; color:#fff; text-decoration:none; font-size:.84rem; font-weight:700;
  border:1px solid #ffffff73; background:#ffffff1f; border-radius:999px; padding:.38rem .9rem; }
.gbar .home:hover { background:#ffffff38; text-decoration:none; }
.gres { position:absolute; left:0; right:0; top:calc(100% + .4rem); background:#fff; border-radius:14px; box-shadow:0 16px 40px #2B2F3340;
  max-height:70vh; overflow:auto; padding:.4rem; color:#52575C; text-align:left; }
.gres h6 { margin:.5rem .6rem .2rem; font-size:.62rem; letter-spacing:.09em; text-transform:uppercase; color:#8A9097; }
.gres a { display:block; padding:.45rem .6rem; border-radius:9px; color:#2B2F33; text-decoration:none; }
.gres a:hover, .gres a.on { background:#EEF4FF; text-decoration:none; }
.gres a b { font-weight:500; } .gres a mark { background:#FFE58F; color:inherit; border-radius:2px; }
.gres a small { display:block; font-size:.74rem; color:#8A9097; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.gres .none { padding:.7rem; font-size:.86rem; color:#8A9097; }
.gres .chips { display:flex; flex-wrap:wrap; gap:.3rem; padding:.3rem .4rem .45rem; border-bottom:1px solid #EEF1F6; margin-bottom:.2rem; }
.gres .chips button { font:600 .72rem Roboto, sans-serif; border:1px solid #D6E4FD; background:#fff; color:#52575C; border-radius:999px; padding:.22rem .6rem; cursor:pointer; }
.gres .chips button.on { background:#4285f4; border-color:#4285f4; color:#fff; }
.gres .chips i { width:1px; background:#E4E8EE; margin:0 .15rem; }
.gres .all { display:block; text-align:center; font-size:.8rem; font-weight:700; color:#4285f4; border-top:1px solid #EEF1F6; margin-top:.3rem; }
@media (max-width: 980px) { .gbar { padding:.5rem .8rem .5rem 3.6rem; } .gbar .home span { display:none; } }"""
GBAR_JS = """(function () {
  const box = document.getElementById('gq'), res = document.getElementById('gres');
  if (!box) return;
  const INDEX = box.dataset.index;
  let rows = null, sel = -1;
  const ORDER = ["MP", "Seat", "Council", "Peer", "Bill", "Issue", "Question", "Petition", "Event", "Statement", "Amendment", "Vote", "SI", "Consultation", "Evidence call", "Report", "Judgment", "EDM"];
  const fold = s => (s || "").normalize("NFD").replace(/\\p{M}/gu, "").toLowerCase();
  const esc = s => String(s).replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
  const mark = (s, ws) => { let o = esc(s); ws.forEach(w => { if (w.length > 1) o = o.replace(new RegExp("(" + w.replace(/[.*+?^${}()|[\\]\\\\]/g, "\\\\$&") + ")", "ig"), "<mark>$1</mark>"); }); return o; };
  const load = () => rows ? Promise.resolve(rows) : fetch(INDEX).then(r => r.json()).then(d => { rows = d.map(x => Object.assign(x, {f: fold(x.t + " " + x.s + " " + x.k + " " + (x.x || ""))})); return rows; });
  // A postcode (S1, 25 October 2026): the seat from postcodes.io (ONS data), then
  // its MP and seat page from the index, and the Holyrood seat in Scotland.
  const PC = /^[A-Z]{1,2}\\d[A-Z\\d]?\\s*\\d[A-Z]{2}$/i;
  // A postcode district on its own (BB1) or half-typed (BB1 7): the seats it covers.
  const OUT = /^([A-Z]{1,2}\d[A-Z\d]?)(\s+\d[A-Z]?)?$/i;
  let pcGo = false;
  function district(q) {
    Promise.all([load(), fetch('https://api.postcodes.io/outcodes/' + encodeURIComponent(q.match(OUT)[1])).then(r => r.json())]).then(([all, j]) => {
      const r = j && j.result;
      if (!r) { res.innerHTML = '<div class="none">No postcode district \u201c' + esc(q.toUpperCase()) + '\u201d.</div>'; res.hidden = false; return; }
      let n = 0;
      res.innerHTML = '<h6>Seats in ' + esc(r.outcode) + '</h6>' + (r.parliamentary_constituency || []).map(seat => {
        const page = all.find(x => x.k === 'Seat' && fold(x.t) === fold(seat));
        return page ? '<a href="' + esc(page.u) + '" data-n="' + (n++) + '"><b>' + esc(seat) + '</b><small>Constituency page</small></a>' : '';
      }).join('');
      res.hidden = false;
    }).catch(() => { res.innerHTML = '<div class="none">Postcode lookup is unavailable right now.</div>'; res.hidden = false; });
  }
  function postcode(q) {
    res.innerHTML = '<div class="none">Looking up ' + esc(q.toUpperCase()) + '\u2026</div>'; res.hidden = false;
    Promise.all([load(), fetch('https://api.postcodes.io/postcodes/' + encodeURIComponent(q)).then(r => r.json())]).then(([all, j]) => {
      const r = j && j.result;
      if (!r) { res.innerHTML = '<div class="none">No seat found for \u201c' + esc(q) + '\u201d.</div>'; res.hidden = false; pcGo = false; return; }
      const seat = r.parliamentary_constituency_2024 || r.parliamentary_constituency || '';
      const page = all.find(x => x.k === 'Seat' && fold(x.t) === fold(seat)), mp = all.find(x => x.k === 'MP' && fold(x.s).endsWith(fold(seat)));
      let h = '<h6>' + esc(seat || 'Your seat') + '</h6>';
      if (mp) h += '<a href="' + esc(mp.u) + '" data-n="0"><b>' + esc(mp.t) + '</b><small>MP · ' + esc(mp.s) + '</small></a>';
      if (page) h += '<a href="' + esc(page.u) + '" data-n="1"><b>' + esc(page.t) + '</b><small>Constituency page</small></a>';
      if (r.scottish_parliamentary_constituency) h += '<a href="/politicians.html#msps" data-n="2"><b>MSPs for ' + esc(r.scottish_parliamentary_constituency) + '</b><small>Holyrood constituency and region</small></a>';
      if (r.country === 'Northern Ireland' && page) h += '<a href="' + esc(page.u) + '" data-n="3"><b>MLAs for ' + esc(seat) + '</b><small>NI Assembly, listed on the seat page</small></a>';
      if (r.country === 'Wales') h += '<a href="/politicians.html#ms" data-n="4"><b>Senedd members</b><small>Senedd constituency for this area</small></a>';
      res.innerHTML = h; res.hidden = false;
      if (pcGo && page) location.href = page.u;      // Enter pressed before the lookup came back: go to the seat
      pcGo = false;
    }).catch(() => { res.innerHTML = '<div class="none">Postcode lookup is unavailable right now.</div>'; res.hidden = false; pcGo = false; });
  }
  // C3 (22 November 2026): chips for type, date and country over the grouped
  // results. Type narrows to one group (and shows up to 30 of it); date reads
  // a row's "d" (the item's own date, where the index has one); "All
  // countries" adds every country edition's own index to this one.
  let fType = '', fDate = '', fAll = false, others = null;
  const CODES = (box.dataset.codes || '').split(' ').filter(Boolean);
  const loadAll = () => others ? Promise.resolve(others) : Promise.all(CODES.map(c => fetch('/' + c + '/search.json').then(r => r.ok ? r.json() : []).then(d => d.map(x => Object.assign(x, {c: c, f: fold(x.t + " " + x.s + " " + x.k + " " + (x.x || "") + " " + c)}))).catch(() => []))).then(ls => (others = [].concat(...ls)));
  const since = d => { const t = new Date(); t.setDate(t.getDate() - d); return t.toISOString().slice(0, 10); };
  function chips(kinds) {
    const b = (attr, v, label, on) => '<button type="button" data-' + attr + '="' + esc(v) + '" class="' + (on ? 'on' : '') + '">' + esc(label) + '</button>';
    return '<div class="chips">' + b('type', '', 'All', !fType) + kinds.map(k => b('type', k, k + (k.endsWith('s') ? '' : 's'), fType === k)).join('') +
      '<i></i>' + b('date', '', 'Any time', !fDate) + b('date', '31', 'Past month', fDate === '31') + b('date', '366', 'Past year', fDate === '366') +
      (CODES.length ? '<i></i>' + b('all', '', 'This edition', !fAll) + b('all', '1', 'All countries', fAll) : '') + '</div>';
  }
  res.addEventListener('mousedown', e => { const c = e.target.closest('.chips button'); if (!c) return; e.preventDefault();
    if ('type' in c.dataset) fType = c.dataset.type; else if ('date' in c.dataset) fDate = c.dataset.date; else fAll = !!c.dataset.all;
    run(); box.focus(); });
  function run() {
    const q = box.value.trim(), ws = fold(q).split(/\\s+/).filter(Boolean);
    if (!ws.length) { res.hidden = true; return; }
    if (PC.test(q)) { postcode(q); return; }
    if (OUT.test(q) && /\d/.test(q) && !/^\d/.test(q)) { district(q); return; }
    Promise.all([load(), fAll ? loadAll() : Promise.resolve([])]).then(([own, more]) => {
      const all = own.concat(more);
      const matched = all.filter(x => ws.every(w => x.f.includes(w)));
      const kinds = ORDER.filter(k => matched.some(x => x.k === k)).concat([...new Set(matched.map(x => x.k))].filter(k => ORDER.indexOf(k) < 0));
      const cut = fDate ? since(+fDate) : '';
      const hits = matched.filter(x => (!fType || x.k === fType) && (!cut || (x.d && x.d >= cut)))
        .sort((a, b) => (ORDER.indexOf(a.k) - ORDER.indexOf(b.k)) || (fold(b.t).startsWith(ws[0]) - fold(a.t).startsWith(ws[0])) || ((b.d || '') > (a.d || '') ? 1 : -1));
      const g = {}; hits.slice(0, fType ? 60 : 40).forEach(x => (g[x.k] = g[x.k] || []).push(x));
      let n = 0; sel = -1;
      const tag = x => x.c ? '<small>' + esc(x.c.toUpperCase()) + ' edition</small>' : '';
      res.innerHTML = (matched.length ? chips(kinds) : '') + (hits.length ? Object.entries(g).map(([k, xs]) => '<h6>' + esc(k) + (k.endsWith("s") ? "" : "s") + '</h6>' +
          xs.slice(0, fType ? 30 : 6).map(x => '<a href="' + esc(x.u) + '" data-n="' + (n++) + '"><b>' + mark(x.t, ws) + '</b><small>' + mark(x.s, ws) + (x.d ? ' · ' + esc(x.d) : '') + '</small>' + tag(x) + '</a>').join("")).join("")
        : '<div class="none">Nothing matches \u201c' + esc(q) + '\u201d' + (fType || fDate ? ' with these filters' : '') + '.</div>');
      res.hidden = false;
    }).catch(() => { res.innerHTML = '<div class="none">Search is unavailable right now.</div>'; res.hidden = false; });
  }
  box.addEventListener('input', run);
  box.addEventListener('focus', () => { load(); if (box.value.trim()) run(); });
  box.addEventListener('keydown', e => {
    const ls = [...res.querySelectorAll('a[data-n]')];
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); sel = Math.max(0, Math.min(ls.length - 1, sel + (e.key === 'ArrowDown' ? 1 : -1)));
      ls.forEach((a, i) => a.classList.toggle('on', i === sel)); if (ls[sel]) ls[sel].scrollIntoView({block: 'nearest'}); }
    else if (e.key === 'Enter') { const a = ls[sel >= 0 ? sel : 0]; if (a && !/Looking up/.test(res.textContent)) location.href = a.href; else if (PC.test(box.value.trim())) pcGo = true; }
    else if (e.key === 'Escape') { res.hidden = true; box.blur(); }
  });
  document.addEventListener('click', e => { if (!box.parentNode.contains(e.target)) res.hidden = true; });
  document.addEventListener('keydown', e => { if (e.key === '/' && document.activeElement !== box && !/input|textarea|select/i.test(document.activeElement.tagName)) { e.preventDefault(); box.focus(); } });
})();"""


def site_base(path):
    """'/' for the UK site; '/<code>/' for a page inside a country edition."""
    m = re.match(r"^([a-z]+)/", path or "")          # "latam" is five letters
    return "/{0}/".format(m.group(1)) if m and m.group(1) in {c for c, *_ in _country_codes()} else "/"


def _country_codes():
    return [(code,) for _g, rows in country_site.switcher_groups(COUNTRIES) for code, *_r in rows]


def global_bar(page, path, marker='<div class="cgo-main">'):
    """Put the slim blue bar at the top of a page's main column, replacing
    any earlier one. Other pages are returned as they are."""
    if marker not in page:
        return page
    base = site_base(path)
    bar = ('<!--gbar--><style>{0}</style><div class="gbar" role="search"><div class="gs">'
           '<input id="gq" type="search" autocomplete="off" data-index="{1}search.json" data-codes="{3}" '
           'placeholder="Search questions, Bills, MPs, peers, petitions, issues, or a postcode …" aria-label="Search the monitor">'
           '<div class="gres" id="gres" hidden></div></div></div>'
           # No home link in the bar (Christopher, 21 October 2026): the sidebar's logo and This week do that.
           '<script>{2}</script><!--/gbar-->').format(GBAR_CSS, base, GBAR_JS,
                                                      " ".join(c for (c,) in _country_codes() if c != "gb"))
    page = _GBAR.sub("", page)
    return page.replace(marker, marker + bar, 1)


def fca_bar(page, path):
    """Put the 5CA toolbar (By issue · Matrix, MPs / Peers) at the top of a
    5CA view, replacing any earlier one; other pages are returned as they are."""
    view = FCA_VIEWS.get(path)
    if not view:
        return country_site.fca_bar(page, path)       # a country edition's 5CA views; else unchanged
    if '<div class="cgo-main">' not in page:
        return page
    house, kind = view
    tab = lambda k, label, icon: '<a href="/{0}" class="{1}">{2} {3}</a>'.format(
        _FCA_PATH[(house, k)], "on" if kind == k else "", icon, label)
    seg = lambda h, label: '<a href="/{0}" class="{1}">{2}</a>'.format(_FCA_PATH[(h, kind)], "on" if house == h else "", label)
    bar = ('<!--fca-bar--><style>{0}</style><div class="fca-bar" role="navigation" aria-label="5CA views">'
           '<span class="t">5CA</span><div class="tabs">{1}{2}</div><div class="seg">{3}{4}</div></div><!--/fca-bar-->').format(
               FCA_CSS, tab("i", "By issue", "▥"), tab("m", "Matrix", "▦") + tab("ch", "Chamber", "◠"), seg("c", "MPs"), seg("l", "Peers"))
    page = _FCA_BAR.sub("", page)
    return page.replace('<div class="cgo-main">', '<div class="cgo-main">' + bar, 1)


_NAV = re.compile(r'<nav class="side" id="side" aria-label="Main">.*?</nav>', re.S)


# The foot (Christopher, 25 October 2026, F5 with F7): one line, links
# underlined, no "Built" date (the live site is rebuilt every weekday).
FOOT_CSS = (".side .foot a { display:inline !important; color:inherit !important; text-decoration:underline; text-underline-offset:2px; padding:0 !important; } "
            ".side .foot a:hover { color:#2F6FE0 !important; }")


def _refresh(page, path):
    """A page wrapped (or built with shell()) earlier gets today's sidebar, so
    a link dropped from the sidebar (the editions, 19 October 2026) goes from
    every page at the next wrap, keeping the page's own "Built" stamp."""
    m = _NAV.search(page)
    if not m:
        return page
    built = re.search(r'<div class="foot">Built (.*?) · ', m.group(0))
    active, edition = country_site.page_edition(path, active_for(path))
    fresh = sidebar(active, built=html.unescape(built.group(1)) if built else None, edition=edition)
    page = page[:m.start()] + fresh + page[m.end():]
    # A page wrapped before the footer links (25 October 2026) has the old
    # sidebar styles: the new footer gets its own rules so it never runs together.
    # A page whose styles moved to /assets/ (tools/wrap_site.externalise) has them there.
    if "text-underline-offset:2px; padding:0 !important" not in page and "data-cgo-ext" not in page and "</head>" in page:
        page = page.replace("</head>", "<style>" + FOOT_CSS + "</style></head>", 1)
    return page


def side_head(edition=None):
    """Logo and the edition switcher: the top of every page's sidebar
    (the home page and the tracker views). The country editions join the
    switcher only when TRACKER_COUNTRIES turns them on (src/country_site.py);
    switched off, this is the UK edition's switcher unchanged."""
    menu = []
    # The edition being read is marked in the switcher, the United Kingdom at
    # the site's root (23 October 2026: Chris, the UK dashboard as the template).
    current = edition["code"] if edition and edition.get("code") else "gb"
    for group, rows in country_site.switcher_groups(COUNTRIES):
        menu.append("<h6>{0}</h6>".format(e(group)))
        for code, name, status, href in rows:
            cls = ("" if status == "live" else "dim") + (" cur" if code == current else "")
            menu.append('<{0} {1}class="{2}"{7}>{3} {4} <span class="st {5}">{6}</span></{0}>'.format(
                "a" if href else "span", 'href="{0}" '.format(href) if href else "",
                cls.strip(), flag(code), e(name), status, STATUS_WORD[status],
                ' aria-current="page"' if code == current else ""))
    home = "/{0}/".format(edition["code"]) if edition and edition.get("code") else "/"
    return """<a class="logo" href="{home}" title="Home"><i>GO</i><span><b>Parliamentary Monitor</b><small>CitizenGO staff edition</small></span></a>
  <details class="edition">
    <summary><span class="flag">{0}</span><span><b>{2}</b><small>&#9679; Live edition</small></span><span class="car">&#9662;</span></summary>
    <div class="menu">{1}</div>
  </details>""".format(flag(edition["code"] if edition else "gb"), "".join(menu),
                       e(edition["name"]) if edition else "United Kingdom", home=home)


def sidebar(active="home", counts=None, built=None, edition=None):
    counts = counts or {}
    base = edition["base"] if edition else "/"          # a country edition's pages live under /<code>/
    def nav(icon, label, href, n=None, on=False, soon=False):
        on = on or (href is not None and href == active)
        tail = '<span class="soon">SOON</span>' if soon else ('<span class="n">{0}</span>'.format(e(n)) if n else "")
        tag = "a" if href else "span"
        return '<{0} {1}class="{2}"><span class="nic">{3}</span>{4}{5}</{0}>'.format(
            tag, 'href="{0}" '.format(e(href)) if href else "", "on" if on else ("off" if soon else ""),
            icon, e(label), tail)
    tools = "".join(nav(i, label, href, counts.get(key) if key else None, soon=soon)
                    for i, label, href, key, soon in (edition["tools"] if edition else TOOLS))
    government = edition.get("government", ()) if edition else GOVERNMENT    # a country edition's own (28 October 2026)
    if government:
        tools += "<h6>Parliament &amp; Government</h6>" + "".join(
            nav(i, label, href, counts.get(key) if key else None, soon=soon) for i, label, href, key, soon in government)
    return """<nav class="side" id="side" aria-label="Main">
  {head}
  <div class="nav">
    {home}{cal}
    <h6>Tools</h6>{tools}
  </div>
  {copy}<div class="foot"><a href="/site-index.html">Index</a> · <a href="{health}">Data health</a> · <a href="/jobs.html">Jobs</a> · <a href="/photo-credits.html">Photo credits</a> · Staff only</div>{today}
</nav>""".format(
        head=side_head(edition),
        health=e((edition or {}).get("health") or "/coverage.html"),
        home=nav("◉", "Home", base, None, active == "home") + (
            "" if edition else nav("☀", "Today", "/today.html", None, active == "/today.html")),
        cal=nav("▦", "Calendar", base + "tracker/#calendar", None, active == "calendar"),
        tools=tools,
        # Key debate today (debate packs 8A/8C, 20 October 2026): a badge on the
        # Debate packs link and a box on This week, UK edition only.
        # Since 22 October 2026 a country edition gets it too, over its own
        # /<code>/debate-today.json, when its build wrote one.
        today=_today_script(edition), copy=COPY_SCRIPT)


# C5 (22 November 2026, "Copy as Slack or WhatsApp text"): a Copy button
# beside the title of every bill, vote, brief, pack and profile page, giving a
# clean two-line message (the title, then the link). In the sidebar so every
# wrapped page carries the current version. The edition's items get theirs
# from src/edition_marks.py.
COPY_SCRIPT = r"""<script>
(function(){
  if (window.cgoCopy) return;
  window.cgoCopy = function(text, btn){
    function done(){ if (btn) { var t = btn.textContent; btn.textContent = 'Copied'; setTimeout(function(){ btn.textContent = t; }, 1400); } }
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(done, fallback); else fallback();
    function fallback(){ var a = document.createElement('textarea'); a.value = text; document.body.appendChild(a); a.select();
      try { document.execCommand('copy'); done(); } catch (e) {} a.remove(); }
  };
  document.addEventListener('DOMContentLoaded', function(){
    if (!/^\/(([a-z]{2})\/)?(bills|vote-briefs|campaign-briefs|debate-packs|politicians|constituencies|petitions)\/./.test(location.pathname)) return;
    var h = document.querySelector('.cgo-main h1'); if (!h || h.querySelector('.cgo-copy')) return;
    var b = document.createElement('button'); b.type = 'button'; b.className = 'cgo-copy'; b.textContent = 'Copy as a message';
    b.style.cssText = 'margin-left:.6rem;vertical-align:middle;font:700 .74rem Roboto,sans-serif;border:1.5px solid #D6E4FD;background:#fff;color:#2F6FE0;border-radius:999px;padding:.3rem .7rem;cursor:pointer';
    b.onclick = function(){ var t = h.cloneNode(true); var c = t.querySelector('.cgo-copy'); if (c) c.remove();
      window.cgoCopy('*' + t.textContent.replace(/\s+/g, ' ').trim() + '*\n' + location.origin + location.pathname, b); };
    h.appendChild(b);
  });
})();
</script>"""


def _today_script(edition=None):
    from src import debate_packs
    if not edition:
        return debate_packs.sidebar_script()
    code = edition.get("code")
    if not code or not edition.get("today"):
        return ""
    return debate_packs.country_sidebar_script(code)


def _card(title, body, link=None, sub=None):
    head = '<h2>{0}{1}</h2>'.format(e(title), ' <a href="{0}">{1}</a>'.format(e(link[0]), e(link[1])) if link else "")
    return '<div class="card">{0}{1}{2}</div>'.format(head, '<p class="sub">{0}</p>'.format(md(sub)) if sub else "", body)


def empty_card(sid, line):
    """A skeleton section with nothing to show: the same card, its heading
    and link, and one honest line (src/home_template.py; 23 October 2026:
    Chris, the UK dashboard as the template)."""
    return home_template.tag(_card(home_template.HEADING[sid], '<p class="gap">{0}</p>'.format(e(line)),
                                   link=home_template.LINKS.get(sid)), sid)


def _generic(sec):
    """Any section: its intro, tables, lists and paragraphs, as written."""
    parts = []
    for t in sec["tables"]:
        parts.append('<div class="tw"><table class="bills cardable"><tr>{0}</tr>{1}</table></div>'.format(
            "".join("<th>{0}</th>".format(e(h)) for h in t["head"]),
            "".join("<tr>{0}</tr>".format("".join('<td data-l="{0}">{1}</td>'.format(
                e(t["head"][k]) if k < len(t["head"]) else "", md(c)) for k, c in enumerate(r))) for r in t["rows"])))
    if sec["items"]:
        parts.append('<ul class="plain">{0}</ul>'.format("".join("<li>{0}</li>".format(md(i)) for i in sec["items"])))
    for p in sec["paras"]:
        parts.append('<p class="para">{0}</p>'.format(md(p)))
    for q in sec["quotes"]:
        parts.append('<blockquote>{0}</blockquote>'.format("<br>".join(md(x) for x in q)))
    return _card(sec["name"], "".join(parts), sub=" ".join(sec["intro"]) or None)


def _this_week(sec):
    t = sec["tables"][0] if sec["tables"] else None
    if not t or [h.lower() for h in t["head"][:3]] != ["when", "where", "what"]:
        return _generic(sec)
    days, order = {}, []
    for r in t["rows"]:
        when = strip_md(r[0])
        big = "BIG DATE" in when
        key = when.replace("· BIG DATE", "").strip()
        if key not in days:
            days[key] = {"big": False, "rows": []}
            order.append(key)
        days[key]["big"] |= big
        days[key]["rows"].append(r)
    blocks = []
    for key in order:
        d = days[key]
        m = re.match(r"(\w{3})\s+(\d+)", key)
        dt = '<small>{0}</small>{1}'.format(e(m.group(1)), e(m.group(2))) if m else \
            '<small>{0}</small>{1}'.format(*(e(x) for x in (key.split(" ", 1) + [""])[:2]))
        evs = []
        for r in d["rows"]:
            what = r[2]
            note = re.search(r"\s\*([^*]+)\*\s*$", what)
            main = what[:note.start()] if note else what
            evs.append('<div class="ev">{0} {1}{2}{3}</div>'.format(
                place(r[1]), md(main), '<span class="why">{0}</span>'.format(e(note.group(1))) if note else "",
                ' <span class="issue">{0}</span>'.format(e(strip_md(r[3]))) if len(r) > 3 and r[3] else ""))
        blocks.append('<div class="day"><span class="dt{0}">{1}</span><div>{2}</div></div>'.format(
            " bigd" if d["big"] else "", dt, "".join(evs)))
    tail = "".join('<p class="sub" style="margin:.6rem 0 0">{0}</p>'.format(md(p.strip("*"))) for p in sec["paras"])
    return _card(sec["name"], "".join(blocks) + tail, link=("/tracker/#calendar", "Calendar →"))


def _rows(sec):
    """A dated When/Where/What table's rows; [] for a window whose only
    content is the editions' "*Nothing on our issues ...*" line (so an empty
    window still folds, 21 October 2026); None for anything else."""
    t = sec["tables"][0] if sec and sec["tables"] else None
    if not t:
        if sec and not sec["items"] and all(p.strip().startswith("*Nothing") for p in sec["paras"]):
            return []                # no rows, or only the "*Nothing ...*" line (which parse may drop)
        return None
    if [h.lower() for h in t["head"][:3]] != ["when", "where", "what"]:
        return None
    return t["rows"]


def _day_blocks(rows, start, big_days=()):
    """Rows grouped by day under a date tile. An important date is marked by
    the tile alone, turned red (Christopher, 20 October 2026, option M4 of
    docs/cgo-key-date-options.html): no "BIG DATE" label anywhere. Each day
    carries an id so the calendar can jump to it."""
    days, order = {}, []
    for r in rows:
        when = strip_md(r[0])
        key = when.replace("· BIG DATE", "").strip()
        if key not in days:
            days[key] = {"big": False, "rows": [], "date": _when_date(key, start)}
            order.append(key)
        days[key]["big"] |= "BIG DATE" in when or days[key]["date"] in big_days
        days[key]["rows"].append(r)
    blocks = []
    for key in order:
        d = days[key]
        m = re.match(r"(\w{3})\s+(\d+)", key)
        dt = '<small>{0}</small>{1}'.format(e(m.group(1)), e(m.group(2))) if m else \
            '<small>{0}</small>{1}'.format(*(e(x) for x in (key.split(" ", 1) + [""])[:2]))
        evs = []
        for r in d["rows"]:
            what = r[2]
            note = re.search(r"\s\*([^*]+)\*\s*$", what)
            main = what[:note.start()] if note else what
            evs.append('<div class="ev">{0} {1}{2}{3}</div>'.format(
                place(r[1]), md(main), '<span class="why">{0}</span>'.format(e(note.group(1))) if note else "",
                ' <span class="issue">{0}</span>'.format(e(strip_md(r[3]))) if len(r) > 3 and r[3] else ""))
        blocks.append('<div class="day"{0}><span class="dt{1}">{2}</span><div>{3}</div></div>'.format(
            ' id="day-{0}"'.format(d["date"].isoformat()) if d["date"] else "", " bigd" if d["big"] else "", dt, "".join(evs)))
    return "".join(blocks)


def _short(text, n=60):
    text = strip_md(text).strip()
    return text if len(text) <= n else text[:n].rsplit(" ", 1)[0].rstrip(" ,;:-") + "…"


def further_line(rows, start, big_days=(), big_titles=()):
    """The closed Further afield line (Christopher, 20 October 2026): lead
    with the biggest upcoming item when there is one, otherwise the next."""
    dated = [(_when_date(strip_md(r[0]).replace("· BIG DATE", "").strip(), start), r) for r in rows]
    dated = [(d, r) for d, r in dated if d]
    if not dated:
        return "{0} items".format(len(rows))
    # The key date itself, not just any item on its day: match the big date's
    # title (27 Oct 2026 had the Immigration Bill and the Courts Bill).
    titles = {re.sub(r"\W+", " ", strip_md(t)).strip().lower()[:40] for t in big_titles}
    is_key = lambda r: "BIG DATE" in strip_md(r[0]) or re.sub(r"\W+", " ", strip_md(r[2])).strip().lower()[:40] in titles \
        or any(t and t in re.sub(r"\W+", " ", strip_md(r[2])).lower() for t in titles)
    big = [(d, r) for d, r in dated if is_key(r)] or [(d, r) for d, r in dated if d in big_days]
    d, r = (big or dated)[0]
    link = re.search(r"\[((?:[^\[\]]|\[[^\]]*\])+)\]\(([^)\s]+)\)", r[2])
    title = _short(link.group(1) if link else r[2].split(", ")[0])
    house = strip_md(r[1]).title().replace("Ni ", "NI ").replace("Govt", "Government")
    when = "{0} {1} {2}".format(d.strftime("%a"), d.day, d.strftime("%b"))
    last = max(x for x, _ in dated)
    to = "{0} {1} {2}".format(last.strftime("%a"), last.day, last.strftime("%b"))
    if big:
        return 'Next key date: <b>{0}</b>, {1} ({2}) · {3} items to {4}'.format(e(when), e(title), e(house), len(rows), e(to))
    return 'Next: <b>{0}</b>, {1} ({2}) · then {3} more to {4}'.format(e(when), e(title), e(house), len(rows) - 1, e(to))


def week_card(this_sec, further_sec, start, big_days=(), big_titles=()):
    """This week, with Further afield folded underneath it (option F1)."""
    rows = _rows(this_sec)
    if rows is None:
        return _generic(this_sec) if this_sec else ""
    body = _day_blocks(rows, start, big_days)
    body += "".join('<p class="sub" style="margin:.6rem 0 0">{0}</p>'.format(md(p.strip("*"))) for p in this_sec["paras"])
    later = _rows(further_sec)
    if later:        # (a Further afield that is not a dated table keeps its own card: see render)
        body += ('<details class="fa"><summary><b>Further afield</b><span>{0}</span><i>Show</i></summary>{1}</details>').format(
            further_line(later, start, big_days, big_titles), _day_blocks(later, start, big_days))
    elif later == [] and further_sec:
        body += '<div class="fa fa-none"><b>Further afield</b> <span>Nothing on our issues in the published agendas yet.</span></div>'
    return _card(this_sec["name"], body)


def _further(sec):
    t = sec["tables"][0] if sec["tables"] else None
    if not t or [h.lower() for h in t["head"][:3]] != ["when", "where", "what"]:
        return _generic(sec)
    rows = []
    for r in t["rows"]:
        what = re.sub(r"\s\*[^*]+\*\s*$", "", r[2])
        rows.append('<div class="later"><span class="d">{0}</span><span>{1} {2}</span></div>'.format(
            e(strip_md(r[0]).replace("· BIG DATE", "").strip()), place(r[1]), md(what)))
    return _card(sec["name"].split(" · ")[0], "".join(rows), link=("/tracker/#calendar", "Calendar →"),
                 sub=sec["name"].split(" · ")[1] if " · " in sec["name"] else None)


def _questions(sec):
    t = sec["tables"][0] if sec["tables"] else None
    if not t or len(t["head"]) < 4:
        return _generic(sec)
    rows = ['<div class="q"><span class="who">{0} · {1}</span><b>{2}</b>{3}</div>'.format(
        e(strip_md(r[0])), e(strip_md(r[1]).title()), md(r[2]), md(r[3])) for r in t["rows"][:5]]
    more = len(t["rows"]) - 5
    if more > 0:
        rows.append('<p class="sub" style="margin:.5rem 0 0"><a href="/questions.html">{0} more in Questions and answers</a></p>'.format(more))
    return _card(sec["name"], "".join(rows), link=("/questions.html", "All Q&A →"))


def _decisions(sec):
    if not sec["items"]:
        return ""
    return '<div class="decide"><h2>{0}</h2>{1}<ul>{2}</ul></div>'.format(
        e(sec["name"]), '<p>{0}</p>'.format(md(" ".join(sec["intro"]))) if sec["intro"] else "",
        "".join("<li>{0}</li>".format(md(i)) for i in sec["items"]))


# Stage tracks (Christopher, 19 October 2026, proposal 5 of
# docs/home-ui-mockups.html): where each bill is, not just its stage name.
_WM_STAGES = (("1st reading", "first reading"), ("2nd reading", "second reading"), ("committee",),
              ("report",), ("3rd reading", "third reading"))
_HOLYROOD_STAGES = (("stage 1",), ("stage 2",), ("stage 3",))
_NI_STAGES = (("second stage",), ("committee",), ("consideration stage", "consideration"),
              ("further consideration",), ("final stage",))


def _stage_index(text, stages):
    low = text.lower()
    hits = [i for i, names in enumerate(stages) if any(n in low for n in names)]
    return max(hits) if hits else None


def stage_track(name, where, stage):
    """[(house, state)] for a bill's stage track, state 'done', 'now' or ''; or
    None when the stage is not one the track knows. Westminster runs five
    stages a House, the starting House first ("[HL]" in the title is a Lords
    bill); Holyrood three; Stormont five."""
    low, wh = (stage or "").lower(), (where or "").lower()
    if "royal assent" in low:
        return None
    if "holyrood" in wh or "scotland" in wh:
        i = _stage_index(low, _HOLYROOD_STAGES)
        return None if i is None else [("s", "done" if k < i else "now" if k == i else "") for k in range(3)]
    if "ni assembly" in wh or "stormont" in wh:
        if "further consideration" in low:
            i = 3
        else:
            i = _stage_index(low, _NI_STAGES)
        return None if i is None else [("ni", "done" if k < i else "now" if k == i else "") for k in range(5)]
    m = re.match(r"^\s*(commons|lords)\b", low)
    i = _stage_index(low, _WM_STAGES)
    if not m or i is None:
        return None
    houses = ("lords", "commons") if "[hl]" in (name or "").lower() else ("commons", "lords")
    pos = houses.index(m.group(1)) * 5 + i
    return [("c" if houses[k // 5] == "commons" else "l", "done" if k < pos else "now" if k == pos else "")
            for k in range(10)]


def _track_html(track, houses):
    if not track:
        return ""
    return ('<div class="trk" role="img" aria-label="{0}">{1}</div><div class="trk-l">{2}</div>').format(
        "Stage {0} of {1}".format(next((k + 1 for k, (_, st) in enumerate(track) if st == "now"), len(track)), len(track)),
        "".join('<i class="{0} {1}"></i>'.format(h, st) for h, st in track),
        "".join("<span>{0}</span>".format(e(x)) for x in houses))


def _bills(sec, uk=True):
    t = sec["tables"][0] if sec["tables"] else None
    if not t or "bill" not in t["head"][0].lower():
        return _generic(sec)
    hi = [h.lower() for h in t["head"]]
    col = lambda name: hi.index(name) if name in hi else None
    w, s, n, i, mv = col("where"), col("stage"), col("next"), col("issue"), col("movement")
    rows = []
    for r in t["rows"]:
        move = strip_md(r[mv]) if mv is not None and mv < len(r) else ""
        if move.strip(" -").lower() in ("", "no change"):
            move = ""           # only movement gets a badge: silence already says no change
        chip = ""
        if move:
            cls = "new" if move.upper().startswith("NEW") else ("up" if "moved" in move else "same")
            chip = '<span class="mv {0}">{1}</span>'.format(cls, e(move))
        sub = " · ".join(strip_md(r[k]) for k in (w, i) if k is not None and k < len(r) and r[k].strip())
        where_ = strip_md(r[w]) if w is not None and w < len(r) else ""
        stage_ = strip_md(r[s]) if s is not None and s < len(r) else ""
        track = stage_track(strip_md(r[0]), where_, stage_)
        if track and track[0][0] in ("c", "l"):
            first = "Lords" if track[0][0] == "l" else "Commons"
            labels = (first, "Lords" if first == "Commons" else "Commons", "Assent")
        else:
            labels = ("Stage 1", "Stage 3") if track and track[0][0] == "s" else (("Second stage", "Final stage") if track else ())
        nxt = md(r[n]) if n is not None and n < len(r) else ""
        rows.append('<tr><td data-l="Bill"><b>{0}</b>{1}<span class="lg">{2}</span></td>'
                    '<td data-l="Stage" class="stg">{3}{4}</td><td data-l="Next">{5}</td></tr>'.format(
                        _bill_link(r[0]) if uk else md(r[0]), " " + chip if chip else "", e(sub), md(r[s]) if s is not None else "",
                        _track_html(track, labels), "" if strip_md(nxt) == "none set" else nxt))
    return _card(sec["name"], '<table class="bills cardable"><tr><th>Bill</th><th>Progress</th><th>Next</th></tr>{0}</table>'.format(
        "".join(rows)), link=("/bills.html", "All bills →") if uk else None)       # the Bills section is the UK edition's


def _bill_link(cell):
    """A Bills card row's name, linked to its page in the Bills section
    (bills/<slug>.html, src/bills_page.py; 26 October 2026)."""
    from src import bills_page
    name = strip_md(cell)
    return '<a href="/bills/{0}.html">{1}</a>'.format(e(bills_page.slug(name)), e(name)) if name else md(cell)


# "tabled" (19 October 2026): a country question the store holds no answer for yet
# (src/country_home.py); the UK edition always says "answered".
_ASKED = re.compile(r"^\*\*\[(.+?)\*\* - (.*?) asked (.*?), (answered|tabled) (.*)$")
_GROUP = re.compile(r"^\*\*([^*\[]+)\*\* \((\d+) questions?\)$")


def _key_rows(key_sec):
    """The edition's Key questions table as {url, label, who, title, when, house, why}."""
    t = key_sec["tables"][0] if key_sec and key_sec["tables"] else None
    if not t or len(t["head"]) < 4:
        return []
    out = []
    for r in t["rows"]:
        m = re.match(r"^\[([^\]]+)\]\(([^)\s]+)\),?\s*(.*)$", r[2].strip())
        if not m:
            continue
        who, _, title = m.group(3).partition(": ")
        out.append({"label": m.group(1), "url": m.group(2), "who": who.strip(), "title": title.strip() or m.group(1),
                    "when": strip_md(r[0]), "house": strip_md(r[1]).title(), "why": r[3]})
    return out


def _tail(url):
    return (url or "").rstrip("/").rsplit("/", 1)[-1].lower()


def _who(text):
    """'Name (Party, Seat)' -> (name, party, seat), surviving a nested
    parenthesis in the party: 'Rachael Maskell (Labour (Co-op), York Central)'."""
    text = strip_md(text or "").strip()
    if " (" not in text or not text.endswith(")"):
        return text, "", ""
    cut = text.index(" (")
    party, _, seat = text[cut + 2:-1].partition(", ")
    return text[:cut], party, seat


def member_html(text):
    """A member as the whole site shows one: the name, the shared party tag,
    the seat (src/parties.py; Christopher, 20 October 2026)."""
    name, party, seat = _who(text)
    if party and party not in parties.PARTIES:     # another country's party: no colour on the UK list yet
        return "<b>{0}</b>".format(e(strip_md(text or "").strip()))      # as before, unchanged
    if not party:
        return "<b>{0}</b>".format(e(name))
    return "<b>{0}</b> {1}{2}".format(e(name), parties.tag(party), e(seat))


def _ministers(sec, key_sec=None):
    """Every written answer the edition carries, grouped by issue: who asked
    which department, why it matters, and the question and answer behind a
    click (Christopher, 2026-10-19: "maybe this should be expanded").

    The edition's Key questions are folded in (Christopher, 19 October 2026,
    proposal 2 of docs/home-ui-mockups.html): a KEY badge on the answer the
    group carries, key answers first in each group. Only questions with an
    answer to show are drawn (Christopher, 23 October 2026). Groups follow
    the Breakfast Briefing's order, Migration last."""
    groups, cur, q = [], None, None
    for line in sec["paras"]:
        g = _GROUP.match(line)
        if g:
            cur = {"area": g.group(1).strip(), "n": int(g.group(2)), "qs": []}
            groups.append(cur)
            continue
        a = _ASKED.match(line)
        if a and cur is not None:
            links = re.findall(r"\[([^\]]+)\]\(([^)]+)\)", "[" + a.group(1))
            q = {"links": links, "who": a.group(2), "dept": a.group(3), "when": a.group(5), "verb": a.group(4),
                 "asked": [], "answer": "", "answer_note": "", "why": ""}
            cur["qs"].append(q)
            continue
        if q is None:
            continue
        if line.startswith("*Asked:*"):
            q["asked"].append(line[len("*Asked:*"):].strip())
        elif line.startswith("*Answered"):
            m = re.match(r"^\*Answered(?::\*|\*\s*\(([^)]*)\):)\s*(.*)$", line)
            if m:
                q["answer_note"], q["answer"] = m.group(1) or "", m.group(2)
        elif line.startswith("*Why it matters:*"):
            q["why"] = line[len("*Why it matters:*"):].strip()
    for k in _key_rows(key_sec):
        hit = next((q for g in groups for q in g["qs"]
                    if any(u == k["url"] or _tail(u) == _tail(k["url"]) for _, u in q["links"])), None)
        if hit:
            hit["key"] = True
        # A key question the grouped answers do not carry has no answer text
        # to show, so it is left off (Christopher, 23 October 2026: "only
        # show questions with answers on the home page").
    for g in groups:            # a tabled question, or one whose answer the store lacks: off the home too
        drop = [q for q in g["qs"] if not q["answer"]]
        g["qs"] = [q for q in g["qs"] if q["answer"]]
        g["n"] = max(g["n"] - sum(max(len(q["links"]), 1) for q in drop), len(g["qs"]))
    groups = [g for g in groups if g["qs"]]
    if not groups:
        lead = " ".join(sec["intro"]) or "Written answers on our issues."
        return _card(sec["name"], '<p class="para">{0}</p>'.format(md(lead)),
                     link=("/questions.html", "Read them all →"))
    groups.sort(key=lambda g: topic_rank(g["area"]))   # stable: the edition's order within a rank
    blocks = []
    for k, g in enumerate(groups):
        cards = []
        for q in sorted(g["qs"], key=lambda q: not q.get("key")):
            title = ", ".join(t for t, _ in q["links"])
            badge = '<span class="key">KEY</span>' if q.get("key") else ""
            who = '<div class="qa-who">{0} asked <b>{1}</b></div>'.format(member_html(q["who"]), e(q["dept"]))
            qa = ('<details><summary>Question and answer</summary><div class="qa-q"><span>Asked</span>{0}</div>'
                  '<div class="qa-a"><span>Answered{1}</span>{2}</div></details>').format(
                      "".join("<p>{0}</p>".format(md(x)) for x in q["asked"]),
                      " ({0})".format(e(q["answer_note"])) if q["answer_note"] else "", md(q["answer"])) if q["asked"] or q["answer"] else ""
            cards.append(
                '<div class="qa{0}"><div class="qa-top">{1}<a href="{2}">{3}</a><span class="qa-d">{8} {4}</span></div>'
                '{5}{6}{7}</div>'.format(
                    " is-key" if q.get("key") else "", badge, e(q["links"][0][1]) if q["links"] else "#", e(title),
                    e(q["when"]), who, '<div class="qa-why">{0}</div>'.format(md(q["why"])) if q["why"] else "", qa,
                    e(q.get("verb") or "answered")))
        nk = sum(1 for q in g["qs"] if q.get("key"))
        blocks.append('<details class="qg"{0}><summary><b>{1}</b><span>{2} question{3}{4}</span></summary>{5}</details>'.format(
            " open" if k == 0 else "", e(g["area"]), g["n"], "" if g["n"] == 1 else "s",
            " · {0} key".format(nk) if nk else "", "".join(cards)))
    intro = strip_md(sec["intro"][0]).strip("*") if sec["intro"] else ""
    nkeys = sum(1 for g in groups for q in g["qs"] if q.get("key"))
    lead = " ".join(x for x in (intro, "{0} key, marked and first in their issue.".format(nkeys) if nkeys else "",
                                "Grouped by issue; the full question and answer are one click away.") if x)
    return '<div class="card"><h2>{0} <a href="/questions.html">All questions →</a></h2>{1}{2}</div>'.format(
        e(sec["name"].replace(" - ", ", ")), '<p class="sub">{0}</p>'.format(e(lead)), "".join(blocks))


# ---------------------------------------------------------------- big dates timeline

_MONTHS = {m: i for i, m in enumerate(("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"), 1)}


def edition_day(text):
    """'Monday 19 October 2026' -> date, or None."""
    m = re.search(r"(\d{1,2})\s+([A-Za-z]{3})[a-z]*\s+(\d{4})", text or "")
    if not m or m.group(2).lower() not in _MONTHS:
        return None
    return datetime.date(int(m.group(3)), _MONTHS[m.group(2).lower()], int(m.group(1)))


def _when_date(when, start):
    """'Thursday 22 October' in the edition's week or after -> date."""
    m = re.search(r"(\d{1,2})\s+([A-Za-z]{3})", when or "")
    if not m or m.group(2).lower() not in _MONTHS or start is None:
        return None
    d = datetime.date(start.year, _MONTHS[m.group(2).lower()], int(m.group(1)))
    return d if d >= start - datetime.timedelta(days=7) else d.replace(year=start.year + 1)


def _chips(issue):
    return "".join('<span class="ichip">{0}</span>'.format(e(i.strip())) for i in issue.split(" · ") if i.strip())


def _timeline(bigs, start):
    """The edition's big dates on a line from the start of the week, a card
    under each (Christopher chose the timeline, mockup v3, 19 October 2026).
    The countdown and the today marker are worked out in the browser, so
    the page reads right on Wednesday as well as Monday."""
    dated = [(b, _when_date(b["when"], start)) for b in bigs]
    days = [d for _, d in dated if d]
    span = max(((max(days) - start).days if days and start else 0), 1)
    nodes, cards = [], []
    for b, d in dated:
        iso = d.isoformat() if d else ""
        if d and start:
            nodes.append('<div class="tl-node" style="left:{0:.1f}%"><i></i><span>{1}</span></div>'.format(
                4 + 92 * max((d - start).days, 0) / span, e("{0} {1} {2}".format(d.strftime("%a"), d.day, d.strftime("%b")))))
        ctx = re.sub(r"^the last .*? (?:was|were) ", "", b["context"]) if b["context"] else ""
        # A country big date with no recorded vote to cite carries the judge's
        # why-line instead (src/country_home.py marks it): never "Last vote".
        why = re.match(r"^Why it matters:\s*", ctx)
        label, ctx = ("Why it matters:", ctx[why.end():]) if why else ("Last vote:", ctx)
        if why and b.get("why"):
            ctx = ""   # the session judge's own why-line (below) replaces the scorer's
        cards.append('<div class="tl-card"><div class="tl-top">{0}<span class="cdn" data-date="{1}">{2}</span></div>'
                     '<b>{3}</b>{4}{5}</div>'.format(
                         place(b["where"]) if b["where"] else "", iso, e(b["when"]), md(b["body"]), _chips(b["issue"]),
                         ('<div class="ctx2"><b>{1}</b> {0}</div>'.format(md(ctx), label) if ctx else "") +
                         # A country edition's why-line (src/country_whylines.py); the UK's big dates carry none.
                         ('<div class="ctx2">{0}</div>'.format(md(b["why"])) if b.get("why") else "")))
    line = ""
    if nodes:
        line = ('<div class="tl" data-start="{0}" data-end="{1}"><div class="tl-line"></div>'
                '<span class="tl-today" hidden>Today</span>{2}</div>').format(
                    start.isoformat(), (start + datetime.timedelta(days=span)).isoformat(), "".join(nodes))
    return ('<div class="card bigwrap"><h2>Big dates <a href="/tracker/#calendar">Calendar →</a></h2>'
            '<p class="sub">The headline events of the next fortnight.</p>{0}<div class="tl-cards">{1}</div></div>').format(
                line, "".join(cards))


# ---------------------------------------------------------------- calendar module

def calendar_events(doc, start):
    """Every dated row the edition carries (this week, further afield, big
    dates) as {date, where, title, big, issue}, one per date and title."""
    seen, out = set(), []
    def add(when, where, what, issue, big):
        d = _when_date(strip_md(when), start)
        what = re.sub(r"\s\*[^*]+\*\s*$", "", what)
        link = re.search(r"\[((?:[^\[\]]|\[[^\]]*\])+)\]\(([^)\s]+)\)", what)   # the thing itself, when linked
        title = strip_md(link.group(1) if link else what.split(", ")[0]).strip()
        if not d or not title or (d, title) in seen:
            return
        seen.add((d, title))
        out.append({"date": d, "where": strip_md(where), "title": title, "big": big, "issue": strip_md(issue),
                    "url": link.group(2) if link else None})
    for sec in doc["sections"]:
        low = sec["name"].lower()
        if low.startswith("big dates"):
            for b in big_dates(sec):
                add(b["when"], b["where"], b["body"], b["issue"], True)
        elif low.startswith(("this week", "further afield")):
            for t in sec["tables"]:
                if [h.lower() for h in t["head"][:3]] != ["when", "where", "what"]:
                    continue
                for r in t["rows"]:
                    if len(r) >= 3:
                        add(r[0], r[1], r[2], r[3] if len(r) > 3 else "", "BIG DATE" in r[0])
    for ev in out:          # a row marked BIG DATE in the table is the big date itself
        ev["big"] = ev["big"] or any(o["big"] and o["date"] == ev["date"] for o in out if o["title"] == ev["title"])
    return sorted(out, key=lambda ev: (ev["date"], not ev["big"], ev["title"]))


def _calendar(doc, start):
    """The calendar beside This week: a month grid from the edition's dated
    rows, one month at a time with arrows, a dot on each day with business and
    red for an important date. Clicking a day jumps to it in This week or
    Further afield; today is marked in the browser. Without script, every
    month shows."""
    if start is None:
        return ""
    events = calendar_events(doc, start)
    if not events:
        return ""
    by_day = {}
    for ev in events:
        by_day.setdefault(ev["date"], []).append(ev)
    first = start.replace(day=1)
    last = max(by_day)
    months, m = [], first
    while m <= last and len(months) < 3:
        months.append(m)
        m = (m.replace(day=28) + datetime.timedelta(days=4)).replace(day=1)
    grids = []
    for k, m in enumerate(months):
        nxt = (m.replace(day=28) + datetime.timedelta(days=4)).replace(day=1)
        cells = ['<span class="cal-h">{0}</span>'.format(d) for d in "MTWTFSS"]
        cells += ['<span></span>'] * m.weekday()
        d = m
        while d < nxt:
            evs = by_day.get(d, [])
            cls = "hot" if any(x["big"] for x in evs) else ("has" if evs else "")
            tip = "; ".join("{0}: {1}".format(x["where"], x["title"]) for x in evs)
            if evs:
                cells.append('<button type="button" class="cal-d {0}" data-date="{1}" title="{2}">{3}</button>'.format(
                    cls, d.isoformat(), e(tip), d.day))
            else:
                cells.append('<span class="cal-d" data-date="{0}">{1}</span>'.format(d.isoformat(), d.day))
            d += datetime.timedelta(days=1)
        grids.append('<div class="cal-m" data-i="{0}"><div class="cal-top"><button type="button" class="cal-nav" data-step="-1" aria-label="Previous month">&#8249;</button>'
                     '<b>{1}</b><button type="button" class="cal-nav" data-step="1" aria-label="Next month">&#8250;</button></div>'
                     '<div class="cal-g">{2}</div></div>'.format(k, e(m.strftime("%B %Y")), "".join(cells)))
    # The calendar marks days and jumps to them in This week or Further
    # afield; it no longer lists the business a second time (Christopher,
    # 20 October 2026: "we need to somehow deal with repeat items").
    return ('<div class="card cal"><h2>Calendar <a href="/tracker/#calendar">Full calendar →</a></h2>'
            '{0}<p class="sub cal-key"><i class="cal-k has"></i>business <i class="cal-k hot"></i>important date · click a day to go to it</p></div>').format(
                "".join(grids))


# ---------------------------------------------------------------- store enrichment

def enrich(db_path, doc):
    """What the edition markdown does not carry, read from the store when
    there is one: ministerial statements with their House, petition counts a
    week apart, and Parliament member ids for photos. Read only; any failure
    leaves the page as the markdown alone would draw it."""
    out = {"statements": [], "petitions": {}, "members": {}, "sitting": []}
    if not db_path or not os.path.exists(db_path):
        return out
    import sqlite3
    start = edition_day(doc.get("date"))
    try:
        conn = sqlite3.connect("file:{0}?mode=ro".format(db_path), uri=True)
    except sqlite3.Error:
        return out
    try:
        if start:
            since = (start - datetime.timedelta(days=7)).isoformat()
            rows = conn.execute(
                "SELECT title, url, event_date, why_it_matters, issue_areas FROM items "
                "WHERE item_type = 'statement' AND event_date >= ? AND event_date < ? AND COALESCE(tier, 9) <= 2 "
                "ORDER BY event_date", (since, start.isoformat())).fetchall()
            merged = {}
            for title, url, day, why, areas in rows:
                m = re.match(r"^(WMS|Oral statement) \((Commons|Lords)\):\s*(.*)$", title or "")
                kind, house, name = (m.group(1), m.group(2), m.group(3).strip()) if m else ("Statement", "", title)
                key = name.lower()
                s = merged.setdefault(key, {"title": name, "url": url, "kind": "Written statement" if kind == "WMS" else "Oral statement",
                                            "houses": [], "date": day, "why": why, "areas": _area_ids(areas)})
                s["houses"].append((house, day))
                s["url"] = s["url"] or url
            out["statements"] = list(merged.values())
        ids = []
        for sec in doc["sections"]:
            if sec["name"].lower().startswith("petitions"):
                for t in sec["tables"]:
                    for r in t["rows"]:
                        m = re.search(r"/petitions/(\d+)", r[0])
                        if m:
                            ids.append(int(m.group(1)))
        for pid in ids:
            snaps = conn.execute("SELECT captured_at, signatures FROM petition_snapshots WHERE petition_id = ? "
                                 "ORDER BY captured_at DESC LIMIT 2", (pid,)).fetchall()
            if len(snaps) == 2:
                out["petitions"][pid] = (snaps[0][1], snaps[1][1])
        for mid, name in conn.execute("SELECT id, name FROM members"):
            out["members"].setdefault(name, mid)
        # The sitting calendar for the live page (25 October 2026): recesses,
        # non-sitting days and Senedd plenaries from a week back to four months
        # on, so the browser can roll the week over and say why a day is empty
        # without a rebuild.
        if start:
            out["sitting"] = [list(r) for r in conn.execute(
                'SELECT legislature, kind, start, "end", label FROM sitting_calendar WHERE "end" >= ? AND start <= ? ORDER BY start',
                ((start - datetime.timedelta(days=7)).isoformat(), (start + datetime.timedelta(days=130)).isoformat()))]
    except sqlite3.Error:
        pass
    finally:
        conn.close()
    return out


def _area_ids(raw):
    """The store's issue_areas ("[5]", "[1, 7]") as ints."""
    return [int(x) for x in re.findall(r"\d+", raw or "")]


_AREA_NAMES = None


def area_label(area):
    """Area id -> the edition's heading name (config/taxonomy.yaml)."""
    global _AREA_NAMES
    if _AREA_NAMES is None:
        try:
            from src import intel
            _AREA_NAMES = intel.area_names(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                                        "config", "taxonomy.yaml"))
        except Exception:                                   # noqa: BLE001
            _AREA_NAMES = {}
    return _AREA_NAMES.get(area)


# ---------------------------------------------------------------- merged and new cards

_PUB = re.compile(r"^([^·\[]+?)\s*·\s*\[([^\]]+)\]\(([^)]+)\)\s*(?:\(([^)]*)\))?\s*(?:·\s*(.*))?$")


def _source(url):
    host = re.sub(r"^https?://(www\.)?", "", url or "").split("/")[0]
    if host.endswith("parliament.uk"):
        return "Parliament", "src-parl"
    if host.endswith("nhs.uk"):
        return "NHS England", "src-nhs"
    if host.endswith("gov.uk"):
        return "GOV.UK", "src-gov"
    return (host or "Other"), "src-oth"


# The card's words for the UK. A country edition (src/country_home.py) passes
# its own: its publications are not "Government and NHS", nor all from the week.
PUBS_WORDS = {"group": "Government and NHS, on our issues", "sub": "From the last week, each with its source."}


def _statements_and_publications(pubs, statements, extra, year, shown=2, words=None):
    """Ministerial statements, news releases and guidance in one card, each
    with its source (Christopher, 2026-10-19: "Group with news releases and
    included source. Merge to one card"). Since 19 October 2026 (proposal 6
    of docs/home-ui-mockups.html): statements to Parliament first, in the
    Breakfast Briefing's issue order with Migration last; then publications,
    newest first, the first `shown` open and the rest behind one tap."""
    words = dict(PUBS_WORDS, **(words or {}))
    pub_rows, st_rows = [], []
    for it in (pubs or {}).get("items", []):
        m = _PUB.match(it)
        if not m:
            pub_rows.append(("", "Other", "src-oth", "", md(it), "", "", 99))
            continue
        day, title, url, dept_kind, issues = m.groups()
        dept, _, kind = (dept_kind or "").rpartition(", ")
        src, cls = _source(url)
        d = edition_day("{0} {1}".format(day.strip(), year))
        pub_rows.append((d.isoformat() if d else "", src, cls, kind.capitalize() if dept else dept_kind or "",
                         '<a href="{0}">{1}</a>'.format(e(url), e(title)), "",
                         " · ".join(x for x in (dept or "", issues or "") if x), 99))
    if extra:
        # The edition chooses which statements matter; the store adds their
        # House, date and title. Keep the store's rows the edition carries.
        chosen = {strip_md(x).strip() for x in (statements or {}).get("items", [])}
        if chosen:
            extra = [s for s in extra if (s["why"] or "").strip() in chosen] or extra
        for s in extra:
            houses = s["houses"]
            where = houses[0][0] if len(houses) == 1 else " and ".join(
                "{0} {1}".format(h, datetime.date.fromisoformat(d).strftime("%-d %b")) for h, d in houses)
            url = s["url"] or "https://questions-statements.parliament.uk/written-statements?SearchTerm={0}".format(
                re.sub(r"\s+", "+", re.sub(r"[^\w\s]", "", s["title"])))
            areas = s.get("areas") or []
            rank = min((topic_rank(area_label(a) or "") for a in areas), default=99)
            st_rows.append((s["date"], "Parliament", "src-parl", "{0}, {1}".format(s["kind"], where),
                            '<a href="{0}">{1}</a>'.format(e(url), e(s["title"])), md(s["why"] or ""),
                            " · ".join(x for x in (area_label(a) for a in areas) if x), rank))
    else:
        for it in (statements or {}).get("items", []):
            st_rows.append(("", "Parliament", "src-parl", "Statement", md(it), "", "", 99))
    if not pub_rows and not st_rows:
        return ""
    st_rows.sort(key=lambda r: r[0], reverse=True)
    st_rows.sort(key=lambda r: r[7])                    # issue order; newest first within an issue
    pub_rows.sort(key=lambda r: r[0], reverse=True)

    def row(r):
        d, src, cls, kind, link, why, meta, _ = r
        return ('<div class="sp"><div class="sp-top"><span class="src {0}">{1}</span><span class="sp-kind">{2}</span>'
                '<span class="sp-d">{3}</span></div>{4}{5}{6}</div>').format(
                    cls, e(src), e(kind), e(datetime.date.fromisoformat(d).strftime("%-d %b")) if d else "", link,
                    '<div class="sp-why">{0}</div>'.format(why) if why else "",
                    '<div class="meta">{0}</div>'.format(e(meta)) if meta else "")
    parts = []
    if st_rows:
        parts.append('<div class="grp">Statements to Parliament</div>' + "".join(row(r) for r in st_rows))
    if pub_rows:
        rest = pub_rows[shown:]
        parts.append('<div class="grp">{0}</div>'.format(e(words["group"])) + "".join(row(r) for r in pub_rows[:shown]) + (
            '<details class="more"><summary>{0} more publication{1}</summary>{2}</details>'.format(
                len(rest), "" if len(rest) == 1 else "s", "".join(row(r) for r in rest)) if rest else ""))
    return ('<div class="card"><h2>Statements and publications <a href="/statements.html">All →</a></h2>'
            '<p class="sub">{1}</p>{0}</div>').format("".join(parts), e(words["sub"]))


def _what_changed(doc, extra):
    """Since last Monday: bills new to the board or moved on (the edition's
    Movement column), and our petitions' signatures a week apart."""
    rows = []
    for sec in doc["sections"]:
        low = sec["name"].lower()
        if low.startswith(("bills we track", "active bills board")) and sec["tables"]:
            t = sec["tables"][0]
            hi = [h.lower() for h in t["head"]]
            if "movement" not in hi:
                continue
            mv, st = hi.index("movement"), (hi.index("stage") if "stage" in hi else None)
            for r in t["rows"]:
                move = strip_md(r[mv]).lower() if mv < len(r) else ""
                stage = strip_md(r[st]) if st is not None and st < len(r) else ""
                if move.startswith("new"):
                    rows.append('<div><span class="chg new">NEW</span> {0} on the board{1}</div>'.format(
                        md(r[0]), ", " + e(stage) if stage else ""))
                elif "moved" in move:
                    rows.append('<div><span class="chg up">MOVED</span> {0}{1}</div>'.format(
                        md(r[0]), " now at <b>{0}</b>".format(e(stage)) if stage else ""))
        if low.startswith("petitions") and sec["tables"] and extra.get("petitions"):
            for r in sec["tables"][0]["rows"]:
                m = re.search(r"/petitions/(\d+)", r[0])
                pair = extra["petitions"].get(int(m.group(1))) if m else None
                if pair and pair[0] > pair[1]:
                    rows.append((pair[0] - pair[1], '<div><span class="chg up">+{0:,}</span> {1}: <b>{2:,}</b></div>'.format(
                        pair[0] - pair[1], md(r[0]), pair[0])))
    bills = [r for r in rows if isinstance(r, str)]
    pets = [r[1] for r in sorted((r for r in rows if not isinstance(r, str)), key=lambda x: -x[0])[:3]]
    return what_changed_card(bills + pets)


def what_changed_card(rows, sub=None):
    """The card around rows already drawn ('<div><span class="chg ...">');
    "" when there are none. A country edition's rows come from its tracker
    snapshots (src/country_home.py)."""
    if not rows:
        return ""
    return '<div class="card"><h2>What changed since last Monday</h2>{1}<div class="lst">{0}</div></div>'.format(
        "".join(rows), '<p class="sub">{0}</p>'.format(e(sub)) if sub else "")


_RANK = {"with us, strongly": 0, "against us, strongly": 0, "against us": 1, "with us": 2}


# The card's words for the UK. A country edition's five come from its 5CA
# sheets, not this week's debates (src/country_home.py), and say so.
PEOPLE_WORDS = {"link": "/5ca.html", "sub": "The five clearest voices this week, strongest first, from debates on our ground.",
                "more": "/tracker/#tracker/all", "more_text": "All {0} who spoke this week →"}


def _people(sec, members=None, words=None):
    """The five clearest voices this week, strongest first, with their
    photos (Christopher, 2026-10-19: "Limit ... to 5 and include photos")."""
    members = members or {}
    words = dict(PEOPLE_WORDS, **(words or {}))
    found = []
    for t in sec["tables"]:
        hi = [h.lower() for h in t["head"]]
        if "direction" not in hi:
            continue
        d = hi.index("direction")
        for r in t["rows"]:
            found.append((_RANK.get(strip_md(r[d]).lower(), 9), len(found), r, d))
    if not found:
        return _generic(sec)
    found.sort()
    top = [f for f in found if f[0] < 9][:5] or found[:5]
    against = [f for f in found if strip_md(f[2][f[3]]).lower().startswith("against")]
    if against and not any(f in against for f in top):      # a run of allies would hide the one voice against us
        top = top[:4] + against[:1]
    rows = []
    for _, _, r, d in top:
        label = strip_md(r[0])
        name = re.sub(r"\s*\(.*$", "", label).strip()
        _n, party, seat = _who(re.sub(r"\s*\(x\d+\)$", "", label))
        direction = strip_md(r[d])
        low = direction.lower()
        cls = "with" if low.startswith("with us") else ("against" if low.startswith("against") else "neutral")
        mid = members.get(name)
        if mid:
            face = '<img class="ph" src="https://members-api.parliament.uk/api/Members/{0}/Thumbnail" alt="">'.format(int(mid))
        else:
            initials = "".join(w[0] for w in name.split()[:2] if w[:1].isalpha()).upper()
            face = '<span class="av {0}">{1}</span>'.format(cls, e(initials))
        link = re.search(r"\]\(([^)]+)\)", r[0])
        rows.append('<div class="pp-row">{0}<div class="pp-b"><a href="{1}">{2}</a> <span class="st2 {3}">{4}</span>'
                    '<small>{5}</small><p>{6}</p></div></div>'.format(
                        face, e(link.group(1)) if link else "#", e(name), cls, e(direction),
                        (parties.tag(party) if party else "") + e(seat),
                        md(r[d + 1]) if d + 1 < len(r) else ""))
    return ('<div class="card"><h2>{0} <a href="{3}">5CA →</a></h2>'
            '<p class="sub">{4}</p>{1}'
            '<p class="sub" style="margin:.5rem 0 0"><a href="{5}">{2}</a></p></div>').format(
                e(sec["name"]), "".join(rows), e(words["more_text"].format(len(found))), e(words["link"]),
                e(words["sub"]), e(words["more"]))


# Section name (lower case, prefix) -> (renderer, column). Since 19 October
# 2026 (Christopher's markup of docs/cgo-home-mockup-v4.html) the home page
# leaves out recorded votes, amendments, secondary legislation and petitions;
# they stay in the tracker and on their own pages.
LAYOUT = (
    ("top lines", _generic, "main"), ("what's on", _generic, "main"),
("what ministers were asked", _ministers, "main"),
    # Christopher, 20 October 2026: Decisions needed comes off the home page;
    # Early day motions and Courts move to the right-hand column.
    ("early day motions", _generic, "side"), ("courts", _generic, "side"),
    ("key questions", _questions, "side"),
)
SKIP = ("big dates", "reference", "coverage notes", "recorded votes", "votes and amendments",
        "amendments to watched", "secondary legislation", "petitions", "this week", "further afield",
        "bills we track", "active bills board", "government publications", "statements and announcements",
        "parliamentarians on our issues", "decisions needed")


def _not_sitting(line):
    """A sitting-line part that says the chamber does not sit: the UK's
    "in recess"; a country's "no plenary on the published agenda" or
    "nothing on the published agenda" (src/country_countdown.sitting_line)."""
    low = line.lower()
    return "recess" in low or "no plenary" in low or "nothing on the published" in low


# Home as a live page (Christopher, 24 October 2026: "I want the home page
# live"; 25 October: W1, C2, H3, and "it should be possible to keep fluid
# without" a daily rebuild). The deploy refreshes the data on weekdays; the
# browser does the rest from today's date (see the script's own note).
LIVE_JS = r"""<style>
.day.past{display:none}.wk-past-on .day.past{display:flex;opacity:.55}
.day.today .dt{outline:3px solid #d93025;outline-offset:2px}
.live-today{font:900 .62rem Roboto,sans-serif;letter-spacing:.1em;color:#d93025;margin-left:.35rem;vertical-align:.1em}
.live-new{font:900 .6rem Roboto,sans-serif;background:#d93025;color:#fff;border-radius:999px;padding:.12rem .38rem;margin-right:.3rem;vertical-align:.12em}
.live-past{background:none;border:0;padding:.4rem 0 0;font:700 .8rem Roboto,sans-serif;color:#2F6FE0;cursor:pointer}
.day.empty .dt{opacity:.6}.day.empty .why-empty{color:#8A9097;font-size:.85rem;padding-top:.45rem}
.day.weekend .dt{background:transparent;border:1px dashed #cfd7e4}
.live-range{font:500 .8rem Roboto,sans-serif;color:#8A9097;margin-left:.5rem}
.hero.live{padding-bottom:1.2rem}.hero.live h1{font-size:1.45rem;margin:.2rem 0 .7rem}.hero.live+.wrap{margin-top:1rem}
.wrap>.grid:first-child{margin-top:0}
.st-board{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:.5rem;max-width:60rem}
.st-tile{background:#ffffff24;border-radius:12px;padding:.55rem .7rem;font-size:.8rem;line-height:1.35}
.st-tile b{display:block;font:900 .9rem Roboto,sans-serif}
.st-tile .st{display:inline-block;font:900 .62rem Roboto,sans-serif;letter-spacing:.1em;text-transform:uppercase;border-radius:999px;padding:.1rem .45rem;margin:.25rem 0 .15rem}
.st-tile .st.on{background:#fff;color:#1a56c4}.st-tile .st.off{background:#00000026;color:#fff}
@media (max-width:900px){.st-board{grid-template-columns:repeat(2,minmax(0,1fr))}}
.cal-live .cal-g{grid-template-columns:repeat(7,1fr)}.cal-live .cal-d.past{opacity:.4}.cal-live .cal-d.now{outline:2px solid #20242a;font-weight:900}
.cal-live .cal-wk{grid-column:1/-1;font:700 .62rem Roboto,sans-serif;letter-spacing:.1em;color:#8A9097;text-transform:uppercase;text-align:left;margin-top:.2rem}
</style><script>
(function(){
  // Home as a live page (24 and 25 October 2026). Everything below is worked
  // out in the browser from today's date, so the page rolls over at midnight
  // without a rebuild: the week card is the next seven days (W1), Further
  // afield the fourteen after (kept folded), the calendar four weeks from this
  // Sunday (C2), the hero a status board for each legislature (H3), and an
  // empty day says why (the sitting calendar, window.HOME_SIT).
  var SIT = window.HOME_SIT || [], DAY = 864e5;
  function iso(d){ return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); }
  function parse(s){ var p = s.split('-'); return new Date(+p[0], +p[1] - 1, +p[2]); }
  function add(d, n){ var x = new Date(d.getTime()); x.setDate(x.getDate() + n); return x; }
  function wd(d){ return d.toLocaleDateString('en-GB', {weekday:'short'}); }
  function short(d){ return wd(d) + ' ' + d.getDate() + ' ' + d.toLocaleDateString('en-GB', {month:'short'}); }
  var now = new Date(), T = new Date(now.getFullYear(), now.getMonth(), now.getDate()), today = iso(T);

  // ---- the sitting calendar ----
  // the last day each published sitting list reaches: beyond it, the usual pattern, marked "expected"
  var upto = {}; SIT.forEach(function(r){ if (r[1] === 'chamber' || r[1] === 'plenary') upto[r[0]] = upto[r[0]] && upto[r[0]] > r[3] ? upto[r[0]] : r[3]; });
  function period(leg, day, kinds){ for (var i = 0; i < SIT.length; i++) { var r = SIT[i];
    if (r[0] === leg && kinds.indexOf(r[1]) >= 0 && r[2] <= day && day <= r[3]) return r; } return null; }
  var LEGS = {
    Westminster: function(d){ var s = iso(d), w = d.getDay(); if (w === 0 || w === 6) return {on:false, why:'weekend'};
      var c = period('Commons', s, ['recess', 'non-sitting']), l = period('Lords', s, ['recess', 'non-sitting']);
      if (c && l) return {on:false, why:c[1] === 'recess' ? 'recess' : 'not sitting', p:c};
      return {on:true, who:(c ? 'Lords' : l ? 'Commons' : 'Commons and Lords')}; },
    Holyrood: function(d){ var s = iso(d), w = d.getDay(), r = period('Holyrood', s, ['recess']), c = period('Holyrood', s, ['chamber']);
      if (c) return {on:true, at:c[4]};
      if (r) return {on:false, why:'recess', p:r};
      if (upto.Holyrood && s <= upto.Holyrood) return {on:false, why:w === 0 || w === 6 ? 'weekend' : 'no chamber business'};
      if (w < 2 || w > 4) return {on:false, why:w === 0 || w === 6 ? 'weekend' : 'no chamber business'}; return {on:true, expected:true}; },
    Senedd: function(d){ var s = iso(d), p = period('Senedd', s, ['plenary']); return p ? {on:true, at:p[4] && /\d[:.]\d/.test(p[4]) ? p[4] : ''} : {on:false, why:'no plenary'}; },
    'NI Assembly': function(d){ var s = iso(d), w = d.getDay(), r = period('NI Assembly', s, ['recess']), p = period('NI Assembly', s, ['plenary']);
      if (p) return {on:true, at:p[4]};
      if (r) return {on:false, why:'recess', p:r};
      if (upto['NI Assembly'] && s <= upto['NI Assembly']) return {on:false, why:w === 0 || w === 6 ? 'weekend' : 'no plenary'};
      if (w < 1 || w > 2) return {on:false, why:w === 0 || w === 6 ? 'weekend' : 'no plenary'}; return {on:true, expected:true}; }
  };
  function next(leg, from){ for (var i = 1; i <= 130; i++) { var d = add(from, i); if (LEGS[leg](d).on) return d; } return null; }
  function whyEmpty(d){
    var w = d.getDay();
    if (!SIT.length) return w === 0 || w === 6 ? 'Weekend.' : 'Nothing on our issues on the published agendas.';
    if (w === 0 || w === 6) return 'Weekend: nothing sits.';
    var on = [], off = [];
    Object.keys(LEGS).forEach(function(k){ var st = LEGS[k](d);
      if (st.on) on.push((k === 'Westminster' ? st.who : k) + (st.expected ? ' (expected)' : ''));
      else if (st.why === 'recess') off.push(k === 'Westminster' ? 'Commons and Lords in recess' : k + ' in recess');
      else if (k === 'Westminster' && st.why === 'not sitting') off.push('Commons and Lords not sitting'); });
    if (!on.length) return 'Nothing sits' + (off.length ? ': ' + off.join(', ') + '.' : '.');
    return 'Nothing on our issues. Sitting: ' + on.join(', ') + '.' + (off.length ? ' ' + off.join(', ') + '.' : '');
  }

  // ---- W1: the next seven days, then fourteen in Further afield ----
  var all = [].slice.call(document.querySelectorAll('.day[id^="day-"]'));
  var events = {};
  all.forEach(function(el){ var k = el.id.slice(4); var big = !!el.querySelector('.dt.bigd');
    events[k] = events[k] ? (events[k] === 'hot' || big ? 'hot' : 'has') : (big ? 'hot' : 'has'); });
  var fa = document.querySelector('details.fa'), card = all.length ? all[0].closest('.card') : null;
  var main = null; all.forEach(function(el){ if (!main && !el.closest('details.fa')) main = el.parentNode; });
  if (card && SIT.length) {
    if (!main) { main = document.createElement('div'); var h2 = card.querySelector('h2'); h2.parentNode.insertBefore(main, h2.nextSibling); }
    var byDay = {}; all.forEach(function(el){ byDay[el.id.slice(4)] = el; });
    var anchor = main.querySelector('.day') || null, past = 0;
    all.forEach(function(el){ if (el.id.slice(4) < today && !el.closest('details.fa')) { el.classList.add('past'); past++; } });
    [].slice.call(main.querySelectorAll('.day:not([id])')).forEach(function(el){ el.classList.add('past'); past++; });   // the edition's "All week"
    var before = fa && fa.parentNode === main ? fa : null;
    var tail = null;
    for (var i = 0; i < 7; i++) {
      var d = add(T, i), k = iso(d), el = byDay[k];
      if (!el) {
        el = document.createElement('div'); el.className = 'day empty' + (d.getDay() === 0 || d.getDay() === 6 ? ' weekend' : ''); el.id = 'day-' + k;
        el.innerHTML = '<span class="dt"><small>' + wd(d) + '</small>' + d.getDate() + '</span><div class="why-empty">' + whyEmpty(d) + '</div>';
      }
      main.insertBefore(el, before);
      if (k === today) { el.classList.add('today'); var t = el.querySelector('.ev') || el.querySelector('.why-empty'); if (t) t.insertAdjacentHTML('afterbegin', '<span class="live-today">TODAY</span> '); }
    }
    [].slice.call(main.querySelectorAll('p.sub')).forEach(function(p){ main.insertBefore(p, before); });
    if (past) {
      var b = document.createElement('button'); b.className = 'live-past';
      var lab = function(on){ return (on ? 'Hide ' : 'Show ') + past + ' earlier day' + (past > 1 ? 's' : ''); };
      b.textContent = lab(false); b.onclick = function(){ b.textContent = lab(main.classList.toggle('wk-past-on')); };
      main.insertBefore(b, main.firstChild);
    }
    var h = card.querySelector('h2'); if (h) { var a = h.querySelector('a'); h.innerHTML = 'Next 7 days<span class="live-range">' + short(T) + ' – ' + short(add(T, 6)) + '</span>'; if (a) h.appendChild(a); }
    if (fa) {
      var box = fa, items = 0, key = null, last = null;
      [].slice.call(fa.querySelectorAll('.day')).forEach(function(el){ el.remove(); });
      for (var j = 7; j < 21; j++) { var dd = add(T, j), kk = iso(dd), e2 = byDay[kk];
        if (e2 && e2.parentNode !== main) { box.appendChild(e2); items += e2.querySelectorAll('.ev').length; last = dd;
          if (!key && e2.querySelector('.dt.bigd')) key = [dd, e2]; } }
      var first = key || (function(){ var x = box.querySelector('.day'); return x ? [parse(x.id.slice(4)), x] : null; })();
      var sum = fa.querySelector('summary span');
      if (!items) { fa.outerHTML = '<div class="fa fa-none"><b>Further afield</b> <span>Nothing on our issues in the 14 days to ' + short(add(T, 20)) + '.</span></div>'; }
      else if (sum && first) {
        var ev = first[1].querySelector('.ev a') || first[1].querySelector('.ev');
        var title = (ev ? ev.textContent : '').replace(/\s+/g, ' ').trim(); if (title.length > 60) title = title.slice(0, 58).replace(/\s\S*$/, '') + '…';
        sum.innerHTML = (key ? 'Next key date: ' : 'Next: ') + '<b>' + short(first[0]) + '</b>, ' + title.replace(/[&<>]/g, '') + ' · ' + items + ' item' + (items > 1 ? 's' : '') + ' to ' + short(last);
      }
    }
  }

  // ---- C2: the calendar, four weeks from this Sunday ----
  var cal = document.querySelector('.card.cal');
  if (cal) {
    var sun = add(T, -T.getDay()), cells = ['S','M','T','W','T','F','S'].map(function(x){ return '<span class="cal-h">' + x + '</span>'; });
    for (var w = 0; w < 4; w++) {
      cells.push('<span class="cal-wk">' + (w === 0 ? 'This week' : w === 1 ? 'Next week' : 'From ' + short(add(sun, 7 * w))) + '</span>');
      for (var q = 0; q < 7; q++) { var cd = add(sun, 7 * w + q), ck = iso(cd), cls = events[ck] || '';
        if (ck < today) cls += ' past'; if (ck === today) cls += ' now';
        cells.push(events[ck] ? '<button type="button" class="cal-d ' + cls + '" data-date="' + ck + '">' + cd.getDate() + '</button>' : '<span class="cal-d ' + cls + '" data-date="' + ck + '">' + cd.getDate() + '</span>'); }
    }
    var head = cal.querySelector('h2');
    [].slice.call(cal.querySelectorAll('.cal-m')).forEach(function(m){ m.remove(); });
    var g = document.createElement('div'); g.className = 'cal-m cal-live on';
    g.innerHTML = '<div class="cal-top"><b>' + short(sun) + ' – ' + short(add(sun, 27)) + '</b></div><div class="cal-g">' + cells.join('') + '</div>';
    head.parentNode.insertBefore(g, head.nextSibling);
    g.addEventListener('click', function(ev){ var b = ev.target.closest('button.cal-d'); if (!b) return;
      var target = document.getElementById('day-' + b.dataset.date);
      if (!target) { location.href = '/tracker/#calendar'; return; }
      var det = target.closest('details'); if (det) det.open = true;
      if (target.classList.contains('past')) { var m2 = target.parentNode; if (!m2.classList.contains('wk-past-on')) { var pb = m2.querySelector('.live-past'); if (pb) pb.click(); } }
      target.scrollIntoView({behavior:'smooth', block:'center'}); });
  }

  // ---- H3: the status board in the hero ----
  var hero = document.querySelector('.hero');
  if (hero && SIT.length) {
    var tiles = Object.keys(LEGS).map(function(k){
      var st = LEGS[k](T), nx = st.on ? null : next(k, T), line = '', label;
      if (st.on) label = (k === 'Senedd' || k === 'NI Assembly' ? 'Plenary today' : k === 'Holyrood' ? 'Chamber today' : 'Sitting today') + (st.at ? ' · ' + st.at : '') + (st.expected ? ' (expected)' : '');
      else if (st.why === 'recess') label = (st.p && st.p[3] === today ? 'Recess ends today' : 'Recess' + (st.p && st.p[3] ? ' until ' + short(parse(st.p[3])) : ''));
      else label = 'Not sitting today';
      if (nx) { var ns = LEGS[k](nx); line = (ns.expected ? 'Expected ' : '') + (k === 'Senedd' || k === 'NI Assembly' ? (ns.expected ? 'plenary ' : 'Next plenary ') : k === 'Holyrood' ? (ns.expected ? 'chamber ' : 'Chamber back ') : 'Back ') + short(nx) + (ns.at ? ', ' + ns.at : ''); }
      else if (st.on) { var after = next(k, T), as = after ? LEGS[k](after) : null; line = after ? 'Next ' + short(after) + (as.at ? ', ' + as.at : '') + (as.expected ? ' (expected)' : '') : ''; }
      if (k === 'Westminster') { for (var z = 1; z <= 21; z++) { var rz = period('Commons', iso(add(T, z)), ['recess']); if (rz && rz[2] > today) { line += (line ? ' · ' : '') + 'recess ' + short(parse(rz[2])); break; } } }
      return '<div class="st-tile"><b>' + k + '</b><span class="st ' + (st.on ? 'on' : 'off') + '">' + label + '</span><br><span>' + line + '</span></div>';
    });
    var ed = hero.querySelector('.ed'); if (ed) ed.textContent = 'United Kingdom · ' + T.toLocaleDateString('en-GB', {weekday:'long', day:'numeric', month:'long', year:'numeric'});
    var sittingNow = Object.keys(LEGS).filter(function(k){ return LEGS[k](T).on; });
    var h1 = hero.querySelector('h1'); if (h1) h1.textContent = sittingNow.length ? 'Sitting today: ' + sittingNow.map(function(k){ return k === 'Westminster' ? LEGS[k](T).who : k; }).join(', ') : 'Nothing sits today';
    var sit = hero.querySelector('.sitting'); if (sit) { sit.className = 'st-board'; sit.innerHTML = tiles.join(''); }
    hero.classList.add('live');
  }

  // ---- NEW since the reader's last visit ----
  var KEY = 'pm-home-seen', seen = null, items2 = document.querySelectorAll('.ev, .lst > div, .q, .later');
  try { seen = JSON.parse(localStorage.getItem(KEY) || 'null'); } catch (e) {}
  var now_seen = [];
  items2.forEach(function(el){
    var h = 0, t = (el.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 160);
    for (var i = 0; i < t.length; i++) h = (h * 31 + t.charCodeAt(i)) | 0;
    now_seen.push(h);
    if (seen && seen.indexOf(h) < 0) el.insertAdjacentHTML('afterbegin', '<span class="live-new">NEW</span>');
  });
  try { localStorage.setItem(KEY, JSON.stringify(now_seen)); } catch (e) {}
})();
</script>"""


def render(doc, counts=None, built=None, extra=None):
    extra = extra or {}
    start = edition_day(doc.get("date"))
    bigs, coverage = [], []
    main, side = [], []
    named = {}
    for sec in doc["sections"]:
        low = sec["name"].lower()
        named.setdefault(next((k for k in SKIP if low.startswith(k)), low), sec)
    folded = any(k.startswith("what ministers were asked") for k in named)     # key questions live in that card
    for sec in doc["sections"]:
        low = sec["name"].lower()
        if low.startswith("big dates"):
            bigs = big_dates(sec)
            continue
        if low.startswith("coverage notes"):
            coverage = sec["items"]
            continue
        if low.startswith(SKIP) or (not sec["tables"] and not sec["items"] and not sec["paras"] and not sec["quotes"]):
            continue
        if folded and low.startswith("key questions"):
            continue
        if extra.get("uk_layout") and low.startswith(("top lines", "what's on")):
            continue          # the UK home has neither; a country's stay on its edition page
        for prefix, fn, colname in LAYOUT:
            if low.startswith(prefix):
                html_ = fn(sec, named.get("key questions")) if fn is _ministers else fn(sec)
                if prefix == "courts" and not extra.get("uk_layout") and html_.startswith('<div class="card"><h2>'):
                    # The UK's courts page (src/courts_page.py, 26 October 2026); a country home keeps its card as it was.
                    html_ = html_.replace("</h2>", ' <a href="/courts.html">All →</a></h2>', 1)
                (main if colname == "main" else side).append((prefix, html_))
                break
        else:
            # A country home shows only the UK home's cards (Christopher, 21
            # October 2026: "each country loads like the UK homepage but with
            # its own data"); its other edition sections stay on edition.html.
            if not extra.get("uk_layout"):
                main.append((low, _generic(sec)))
    # The right column, top to bottom: the calendar, what changed, statements and
    # publications, decisions (Christopher, 19 October 2026: "move statements
    # above decisions"); key questions only when there is no written-answers
    # card to fold them into. Parliamentarians moved to the left column to
    # balance the two (docs/home-ui-mockups.html, proposal 3).
    order = ["statements", "key questions", "early day motions", "courts"]
    # A country edition (src/country_home.py) hands over its own "what changed"
    # rows and the words for its publications and 5CA cards; the UK, none.
    # What changed sits under the calendar, beside This week (Christopher,
    # 20 October 2026: "Move what changed since last Monday up to below the
    # calendar").
    changed = (what_changed_card(extra["changed"], extra.get("changed_sub"))
               if extra.get("changed") is not None else _what_changed(doc, extra))
    side.append(("statements", _statements_and_publications(
        named.get("government publications"), named.get("statements and announcements"), extra.get("statements"),
        start.year if start else datetime.date.today().year, words=extra.get("pubs_words"))))
    if "parliamentarians on our issues" in named:
        main.append(("parliamentarians", _people(named["parliamentarians on our issues"], extra.get("members"),
                                                 words=extra.get("people_words"))))
    # THE TEMPLATE (23 October 2026: Chris, the UK dashboard as the template).
    # Every edition's home carries the same sections in the same order
    # (src/home_template.SKELETON); one an edition has no data for is the
    # same card with an honest line, never dropped. Key questions with no
    # written-answers card to fold into become that card's rows.
    ed = extra.get("edition") or home_template.edition_words()
    gaps = extra.get("gaps") or {}
    gap = lambda sid: home_template.gap_line(sid, ed, gaps)                  # noqa: E731
    if not any(k.startswith("what ministers were asked") for k, _h in main):
        keyq = next((kv for kv in side if kv[0].startswith("key questions")), None)
        if keyq is not None:
            side.remove(keyq)
            stub = {"name": home_template.HEADING["ministers"], "intro": [], "paras": [], "tables": [],
                    "items": [], "quotes": []}
            main.append(("what ministers were asked", _ministers(stub, named.get("key questions"))))
    slots = {"what ministers were asked": "ministers", "parliamentarians": "parliamentarians",
             "statements": "statements", "early day motions": "edms", "courts": "courts"}

    def fill_slots(col, wanted):
        out = []
        for k, h in col:
            sid = next((v for p, v in slots.items() if k.startswith(p)), None)
            if sid is None:
                out.append((k, home_template.tag(h, "x-" + re.sub(r"[^a-z0-9]+", "-", k).strip("-")[:40])))
            elif h:
                out.append((k, home_template.tag(h, sid)))
        have = {next((v for p, v in slots.items() if k.startswith(p)), None) for k, _h in out}
        for prefix, sid in wanted:
            if sid not in have:
                out.append((prefix, empty_card(sid, gap(sid))))
        return out

    main = fill_slots(main, (("what ministers were asked", "ministers"), ("parliamentarians", "parliamentarians")))
    side = fill_slots(side, (("statements", "statements"), ("early day motions", "edms"), ("courts", "courts")))
    side.sort(key=lambda kv: next((i for i, k in enumerate(order) if kv[0].startswith(k)), len(order)))
    # Main column: further afield straight after this week (which runs full
    # width above), then the written answers, the parliamentarians, then
    # anything else in edition order.
    first = ("further afield", "what ministers were asked", "parliamentarians")
    main.sort(key=lambda kv: first.index(kv[0]) if kv[0] in first else len(first))

    big_days = {_when_date(b["when"], start or datetime.date.today()) for b in bigs}
    # Further afield folds under This week when both are dated tables; an
    # older edition's prose or other table keeps its own card, as before.
    further = named.get("further afield")
    if further and (_rows(further) is None or _rows(named.get("this week")) is None):
        main.insert(0, ("further afield", home_template.tag(_further(further), "x-further-afield")))
    words = {1: "One", 2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six"}
    if bigs:
        headline = "{0} big date{1} this week".format(words.get(len(bigs), str(len(bigs))), "" if len(bigs) == 1 else "s")
    else:
        headline = home_template.headline(ed)
    sitting = "".join('<span class="{0}">{1}</span>'.format("off" if _not_sitting(s) else "", md(s)) for s in doc["sitting"])
    if not sitting:
        sitting = '<span class="off gap">{0}</span>'.format(e(gap("header")))
    with open(TEMPLATE, encoding="utf-8") as handle:
        page = handle.read()
    # The header names the edition and its legislature (the UK's at the root).
    edition_line = "{0} · {1} · {2}".format(
        ed["name"], ed["legislature"], "Week of {0}".format(doc["date"]) if doc["date"] else "This week")
    counts = dict(counts or {})
    this_week = named.get("this week")
    bills = named.get("bills we track") or named.get("active bills board")
    # This week and the calendar side by side at the top, Further afield
    # folded under This week, every item once (Christopher, 20 October
    # 2026; docs/cgo-home-week-options-2.html, F1). The big-date cards
    # repeated This week, so the dates are marked in the list instead.
    week = (week_card(this_week, named.get("further afield"), start or datetime.date.today(), big_days,
                      [re.sub(r"\]\(.*", "", b["body"]).strip("*[") for b in bigs]) if this_week else "")
    week = home_template.tag(week, "this-week") or empty_card("this-week", gap("this-week"))
    cal = home_template.tag(_calendar(doc, start), "calendar") or empty_card("calendar", gap("calendar"))
    changed = home_template.tag(changed, "what-changed") or empty_card("what-changed", gap("what-changed"))
    fill = {
        "TITLE": e("{0} · Parliamentary Monitor · CitizenGO".format(ed["name"])),
        "EDITION_CODE": e(ed["code"]),
        "SIDEBAR": sidebar("home", counts, built),
        "EDITION_LINE": e(edition_line),
        "HEADLINE": e(headline),
        "SITTING": sitting,
        "BIGS": "",
        # One section, two columns (Christopher, 25 October 2026: "don't create a new
        # row until we get to the full width Bills"): this week leads the left
        # column, the calendar and what changed lead the right.
        "THIS_WEEK": "",
        "MAIN": week + "".join(h for _, h in main),
        # The UK's RF4 campaign briefs with their 5CA (Chris, 18 November 2026:
        # "viewable from the UK dashboard"), under what changed.
        "SIDE": cal + changed + (extra.get("campaign_briefs_card") or "")
                + "".join(h for _, h in side),
        "BOTTOM": home_template.tag(_bills(bills, uk=ed.get("code") == home_template.UK), "bills") if bills else empty_card("bills", gap("bills")),
        "COVERAGE": '<ul class="cov"><li><b>Coverage notes:</b> {0}</li></ul>'.format(
            "; ".join(md(c) for c in coverage)) if coverage else "",
    }
    for k, v in fill.items():
        page = page.replace("{{" + k + "}}", v)
    page = parties.inject(page)
    live = "<script>window.HOME_SIT = " + json.dumps(extra.get("sitting") or [], separators=(",", ":")).replace("</", "<\\/") + ";</script>"
    return page.replace("</body>", live + LIVE_JS + "</body>", 1)


def _campaign_briefs_card():
    """The UK Home's Campaign briefs card (src/campaign_brief_pages.py); never fatal."""
    try:
        from src import campaign_brief_pages
        return home_template.tag(campaign_brief_pages.home_card(campaign_brief_pages.briefs()),
                                 "x-campaign-briefs")
    except Exception:                                   # noqa: BLE001
        return ""


def build(site_dir, markdown, counts=None, built=None, db=None):
    """Write site_dir/home.html from the week's edition, enriched from the
    store at db when given. Returns its path."""
    doc = parse(markdown)
    from src import site_search          # the search box's index (20 October 2026)
    site_search.write(site_dir, db)
    path = os.path.join(site_dir, "home.html")
    with open(path, "w", encoding="utf-8") as handle:
        extra = enrich(db, doc)
        if (extra.get("edition") or home_template.edition_words()).get("code") == home_template.UK:
            extra = dict(extra, campaign_briefs_card=_campaign_briefs_card())
        handle.write(render(doc, counts, built, extra))
    return path
