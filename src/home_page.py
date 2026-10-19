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

import html
import os
import re

from src.partner import _inline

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
    ("Planned", (("un", "United Nations", "plan", None), ("africa", "Africa", "plan", None))),
)
STATUS_WORD = {"live": "LIVE", "dev": "SOON", "plan": "PLANNED"}

# (icon, label, href, count key or None, soon)
TOOLS = (
    ("✓", "How did your MP vote?", "/mp-votes.html", None, False),
    ("◐", "5CA tracker", "/5ca.html", None, False),
    ("▤", "5CA sheets and matrix", "/5ca-sheets.html", None, False),
    ("◎", "Issue pages", "/issues.html", "issues", False),
    ("✎", "Petitions", "/petitions.html", "petitions", False),
    ("?", "Questions and answers", "/questions.html", None, False),
    ("⇢", "Bill timelines", "/bill-timelines.html", None, False),
    ("◍", "Votes in other countries", "/votes-countries.html", None, False),
    ("✦", "Debate packs", None, None, True),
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
        body = [x for x in q[1:] if not x.startswith("*Context:*")]
        ctx = next((x for x in q[1:] if x.startswith("*Context:*")), "")
        out.append({"when": when, "where": where, "issue": issue,
                    "body": body[0] if body else "", "context": ctx.replace("*Context:*", "").strip()})
    return out


_VOTE = re.compile(r"\[([^\]]+)\]\(([^)]+)\),\s*(\w+)\s*\(Ayes\s*([\d,]+),\s*Noes\s*([\d,]+)\)")


def votes(item):
    """'Tue 13 Oct · **Commons** · Bill: [Amendment 1](u), rejected (Ayes 196, Noes 304); ...'"""
    parts = item.split(" · ")
    when = strip_md(parts[0]) if parts else ""
    house = strip_md(parts[1]) if len(parts) > 1 else ""
    rest = " · ".join(parts[2:]) if len(parts) > 2 else item
    found = []
    last = ""
    for m in _VOTE.finditer(rest):
        prefix = strip_md(rest[:m.start()].split(";")[-1].strip().rstrip(":").strip())
        prefix = prefix or last                 # "Bill: [Am 1](..), ...; [Am 18](..)" shares the bill
        last = prefix
        label = m.group(1) if not prefix else "{0}: {1}".format(prefix, m.group(1))
        found.append({"when": when, "house": house, "label": label.strip(": "), "url": m.group(2),
                      "result": m.group(3), "ayes": int(m.group(4).replace(",", "")),
                      "noes": int(m.group(5).replace(",", ""))})
    return found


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


def shell(active, counts=None, built=None):
    """(open, close) HTML that wraps a tool page's body in the shared sidebar."""
    return ('<div class="cgo-app">' + sidebar(active, counts, built) +
            '<button class="cgo-burger" aria-label="Menu" onclick="document.getElementById(\'side\').classList.toggle(\'open\')">&#9776;</button>'
            '<div class="cgo-main">', '</div></div>' + SHELL_SCRIPT)


# Which sidebar link is "on" for a page the shell wraps, by its path on the site.
ACTIVE = (
    (r"^mp-votes\.html$", "/mp-votes.html"), (r"^5ca\.html$", "/5ca.html"),
    (r"^5ca-", "/5ca-sheets.html"), (r"^(de-)?issues?(-.*)?\.html$", "/issues.html"),
    (r"^petitions\.html$", "/petitions.html"), (r"^questions\.html$", "/questions.html"),
    (r"^bill-timelines\.html$", "/bill-timelines.html"), (r"-votes\.html$|^votes-countries\.html$", "/votes-countries.html"),
    (r"^edition\.html$", "/edition.html"), (r"^archive/", "/archive/"),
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
    has it is returned unchanged, so wrapping twice is harmless."""
    if "cgo-app" in page or 'id="side"' in page:       # has the sidebar (or its own, as the tracker)
        return page
    top, bottom = shell(active_for(path))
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
    return page[:end] + tail + page[end:] if end >= 0 else page + tail


def side_head():
    """Logo and the edition switcher: the top of every page's sidebar
    (the home page and the tracker views)."""
    menu = []
    for group, rows in COUNTRIES:
        menu.append("<h6>{0}</h6>".format(e(group)))
        for code, name, status, href in rows:
            menu.append('<{0} {1}class="{2}">{3} {4} <span class="st {5}">{6}</span></{0}>'.format(
                "a" if href else "span", 'href="{0}" '.format(href) if href else "",
                "" if status == "live" else "dim", flag(code), e(name), status, STATUS_WORD[status]))
    return """<div class="logo"><i>GO</i><span><b>Parliamentary Monitor</b><small>CitizenGO staff edition</small></span></div>
  <details class="edition">
    <summary><span class="flag">{0}</span><span><b>United Kingdom</b><small>&#9679; Live edition</small></span><span class="car">&#9662;</span></summary>
    <div class="menu">{1}</div>
  </details>""".format(flag("gb"), "".join(menu))


def sidebar(active="home", counts=None, built=None):
    counts = counts or {}
    def nav(icon, label, href, n=None, on=False, soon=False):
        on = on or (href is not None and href == active)
        tail = '<span class="soon">SOON</span>' if soon else ('<span class="n">{0}</span>'.format(e(n)) if n else "")
        tag = "a" if href else "span"
        return '<{0} {1}class="{2}"><span class="nic">{3}</span>{4}{5}</{0}>'.format(
            tag, 'href="{0}" '.format(e(href)) if href else "", "on" if on else ("off" if soon else ""),
            icon, e(label), tail)
    tools = "".join(nav(i, label, href, counts.get(key) if key else None, soon=soon)
                    for i, label, href, key, soon in TOOLS)
    return """<nav class="side" id="side" aria-label="Main">
  {head}
  <div class="nav">
    {home}{cal}{track}
    <h6>Tools</h6>{tools}
    <h6>Editions</h6>{edition}{archive}
  </div>
  <div class="foot">{built}CitizenGO staff only</div>
</nav>""".format(
        head=side_head(),
        home=nav("◉", "This week", "/", counts.get("edition"), active == "home"),
        cal=nav("▦", "Calendar", "/tracker/#calendar", None, active == "calendar"),
        track=nav("≡", "Everything we track", "/tracker/#tracker/all", counts.get("tracked"), active == "tracker"),
        tools=tools,
        edition=nav("✉", "This week's edition (as in Slack)", "/edition.html"),
        archive=nav("◷", "Archive", "/archive/", counts.get("archive")),
        built="Built {0} · ".format(e(built)) if built else "")


def _card(title, body, link=None, sub=None):
    head = '<h2>{0}{1}</h2>'.format(e(title), ' <a href="{0}">{1}</a>'.format(e(link[0]), e(link[1])) if link else "")
    return '<div class="card">{0}{1}{2}</div>'.format(head, '<p class="sub">{0}</p>'.format(md(sub)) if sub else "", body)


def _generic(sec):
    """Any section: its intro, tables, lists and paragraphs, as written."""
    parts = []
    for t in sec["tables"]:
        parts.append('<div class="tw"><table class="bills"><tr>{0}</tr>{1}</table></div>'.format(
            "".join("<th>{0}</th>".format(e(h)) for h in t["head"]),
            "".join("<tr>{0}</tr>".format("".join("<td>{0}</td>".format(md(c)) for c in r)) for r in t["rows"])))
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


def _petitions(sec):
    t = sec["tables"][0] if sec["tables"] else None
    if not t or "signatures" not in [h.lower() for h in t["head"]]:
        return _generic(sec)
    hi = [h.lower() for h in t["head"]]
    si, wi = hi.index("signatures"), (hi.index("where it stands") if "where it stands" in hi else None)
    rows = []
    for r in t["rows"]:
        try:
            n = int(re.sub(r"\D", "", r[si]))
        except ValueError:
            n = 0
        width = min(100.0, n / 1000.0) if n < 100000 else 100.0
        rows.append('<div class="pet"><b>{0}</b><div class="meter"><i style="width:{1:.1f}%{2}"></i><u style="left:10%"></u></div>'
                    '<div class="meta"><span>{3:,}</span><span>{4}</span></div></div>'.format(
                        md(r[0]), width, ";background:var(--green)" if n >= 100000 else "", n,
                        md(r[wi]) if wi is not None else ""))
    return _card(sec["name"], "".join(rows), link=("/petitions.html", "All on our ground →"),
                 sub=" ".join(sec["intro"]) or None)


def _questions(sec):
    t = sec["tables"][0] if sec["tables"] else None
    if not t or len(t["head"]) < 4:
        return _generic(sec)
    rows = ['<div class="q"><span class="who">{0} · {1}</span><b>{2}</b>{3}</div>'.format(
        e(strip_md(r[0])), e(strip_md(r[1]).title()), md(r[2]), md(r[3])) for r in t["rows"][:5]]
    more = len(t["rows"]) - 5
    if more > 0:
        rows.append('<p class="sub" style="margin:.5rem 0 0">{0} more in the edition.</p>'.format(more))
    return _card(sec["name"], "".join(rows), link=("/questions.html", "All Q&A →"))


def _publications(sec):
    if not sec["items"]:
        return _generic(sec)
    rows = []
    for it in sec["items"]:
        # "16 Oct · [Title](url) (Department, kind) · Issue · Issue"
        m = re.match(r"^([^·\[]+?)\s*·\s*(\[[^\]]+\]\([^)]+\))\s*(?:\(([^)]*)\))?\s*(?:·\s*(.*))?$", it)
        if not m:
            rows.append('<div class="pub">{0}</div>'.format(md(it)))
            continue
        meta = " · ".join(x for x in (m.group(1), m.group(3), m.group(4)) if x)
        rows.append('<div class="pub">{0}<div class="meta">{1}</div></div>'.format(md(m.group(2)), e(strip_md(meta))))
    return _card(sec["name"], "".join(rows))


def _decisions(sec):
    if not sec["items"]:
        return ""
    return '<div class="decide"><h2>{0}</h2>{1}<ul>{2}</ul></div>'.format(
        e(sec["name"]), '<p>{0}</p>'.format(md(" ".join(sec["intro"]))) if sec["intro"] else "",
        "".join("<li>{0}</li>".format(md(i)) for i in sec["items"]))


def _bills(sec):
    t = sec["tables"][0] if sec["tables"] else None
    if not t or "bill" not in t["head"][0].lower():
        return _generic(sec)
    hi = [h.lower() for h in t["head"]]
    col = lambda name: hi.index(name) if name in hi else None
    w, s, n, i, mv = col("where"), col("stage"), col("next"), col("issue"), col("movement")
    rows = []
    for r in t["rows"]:
        move = strip_md(r[mv]) if mv is not None and mv < len(r) else ""
        chip = ""
        if move:
            cls = "new" if move.upper().startswith("NEW") else ("up" if "moved" in move else "same")
            chip = '<span class="mv {0}">{1}</span>'.format(cls, e(move))
        sub = " · ".join(strip_md(r[k]) for k in (w, i) if k is not None and k < len(r) and r[k].strip())
        rows.append('<tr><td><b>{0}</b><span class="lg">{1}</span></td><td class="hide-s">{2}</td><td>{3}</td><td>{4}</td></tr>'.format(
            md(r[0]), e(sub), md(r[s]) if s is not None else "", md(r[n]) if n is not None else "", chip))
    return _card(sec["name"], '<table class="bills"><tr><th>Bill</th><th class="hide-s">Stage</th><th>Next</th><th></th></tr>{0}</table>'.format(
        "".join(rows)), link=("/tracker/#tracker/bill", "Tracker →"))


def _votes(sec):
    found = [v for it in sec["items"] for v in votes(it)]
    if not found:
        return _generic(sec)
    rows = []
    for v in found:
        total = max(v["ayes"] + v["noes"], 1)
        rows.append('<div class="vote"><div class="t"><span>{0} · {1} · <a href="{2}">{3}</a></span><b>{4} {5}–{6}</b></div>'
                    '<div class="vbar"><i style="width:{7:.1f}%;background:var(--blue)"></i><i style="width:{8:.1f}%;background:#B8C0CA"></i></div>'
                    '<div class="meta"><span>Ayes {5}</span><span>Noes {6}</span></div></div>'.format(
                        e(v["when"]), e(v["house"]), e(v["url"]), e(v["label"]), e(v["result"].capitalize()),
                        v["ayes"], v["noes"], v["ayes"] / total * 100, v["noes"] / total * 100))
    return _card(sec["name"], "".join(rows), link=("/mp-votes.html", "How did your MP vote? →"),
                 sub=" ".join(sec["intro"]) or None)


def _amendments(sec):
    t = sec["tables"][0] if sec["tables"] else None
    if not t or "amendment" not in [h.lower() for h in t["head"]]:
        return _generic(sec)
    hi = [h.lower() for h in t["head"]]
    a, b, who, why = hi.index("amendment"), 0, hi.index("moved by") if "moved by" in hi else None, \
        hi.index("why it matters") if "why it matters" in hi else None
    rows = []
    for r in t["rows"][:6]:
        label = re.sub(r"\[Amendment (\d{5,})\]", r"[Am. \1]", r[a])     # long ids: keep the link, shorten the text
        rows.append('<div class="am"><span class="lbl">{0}</span><div><span class="amh">{1}{2}</span><div>{3}</div></div></div>'.format(
            md(label), e(strip_md(r[b])), " · " + e(strip_md(r[who])) if who is not None else "",
            md(r[why]) if why is not None and why < len(r) else ""))
    more = len(t["rows"]) - 6
    return _card(sec["name"], "".join(rows) + ('<p class="sub" style="margin:.5rem 0 0">{0} more in <a href="/edition.html">the edition</a>.</p>'.format(more) if more > 0 else ""),
                 sub=" ".join(sec["intro"]) or None)


def _people(sec):
    tables = sec["tables"]
    if not tables:
        return _generic(sec)
    rows = []
    for t in tables:
        hi = [h.lower() for h in t["head"]]
        if "direction" not in hi:
            continue
        d = hi.index("direction")
        for r in t["rows"]:
            name = strip_md(r[0])
            initials = "".join(w[0] for w in re.sub(r"\(.*?\)", "", name).split()[:2] if w[:1].isalpha()).upper()
            direction = strip_md(r[d])
            low = direction.lower()
            cls = "with" if low.startswith("with us") else ("against" if low.startswith("against") else "neutral")
            rows.append('<div class="face"><span class="av {0}">{1}</span><span>{2}<small>{3}</small></span><span class="st2 {0}">{4}</span></div>'.format(
                cls, e(initials), md(re.sub(r"\s*\(x\d+\)", "", r[0])), md(r[d + 1]) if d + 1 < len(r) else "", e(direction)))
    if not rows:
        return _generic(sec)
    shown = rows[:8]
    more = len(rows) - len(shown)
    return _card(sec["name"], "".join(shown) + ('<p class="sub" style="margin:.5rem 0 0">{0} more in <a href="/edition.html">the edition</a>.</p>'.format(more) if more > 0 else ""),
                 link=("/5ca.html", "5CA →"))


def _si(sec):
    t = sec["tables"][0] if sec["tables"] else None
    if not t:
        return _generic(sec)
    rows = ['<div class="si"><span class="badge">SI</span><div>{0}<div class="meta">{1} · {2}</div></div></div>'.format(
        md(r[0]), md(r[1]) if len(r) > 1 else "", md(r[2]) if len(r) > 2 else "") for r in t["rows"]]
    return _card(sec["name"], "".join(rows), link=("/tracker/#tracker/si", "Tracker →"))


def _ministers(sec):
    n = len(re.findall(r"^\*\*\[", "\n".join(sec["paras"]), re.M))
    lead = " ".join(sec["intro"]) or "Written answers on our issues."
    return _card(sec["name"], '<p class="para">{0}</p>'.format(md(lead)),
                 link=("/questions.html", "Read them all →"))


# Section name (lower case, prefix) -> (renderer, column)
LAYOUT = (
    ("top lines", _generic, "main"), ("this week", _this_week, "main"), ("what's on", _generic, "main"),
    ("recorded votes", _votes, "main"), ("votes and amendments", _generic, "main"),
    ("bills we track", _bills, "main"), ("active bills board", _bills, "main"),
    ("amendments to watched", _amendments, "main"), ("secondary legislation", _si, "main"),
    ("parliamentarians on our issues", _people, "side"), ("what ministers were asked", _ministers, "side"),
    ("decisions needed", _decisions, "side"), ("petitions", _petitions, "side"),
    ("further afield", _further, "main"), ("key questions", _questions, "side"),
    ("government publications", _publications, "side"),
)
SKIP = ("big dates", "reference", "coverage notes")


def render(doc, counts=None, built=None):
    bigs = []
    main, side = [], []
    coverage = []
    for sec in doc["sections"]:
        low = sec["name"].lower()
        if low.startswith("big dates"):
            bigs = big_dates(sec)
            continue
        if low.startswith("coverage notes"):
            coverage = sec["items"]
            continue
        if low in SKIP or (not sec["tables"] and not sec["items"] and not sec["paras"] and not sec["quotes"]):
            continue
        for prefix, fn, colname in LAYOUT:
            if low.startswith(prefix):
                (main if colname == "main" else side).append(fn(sec))
                break
        else:
            main.append(_generic(sec))
    tops = ["decide" in h for h in side]
    side = [h for h, t in zip(side, tops) if t] + [h for h, t in zip(side, tops) if not t]   # decisions first

    words = {1: "One", 2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six"}
    if bigs:
        headline = "{0} big date{1} this week".format(words.get(len(bigs), str(len(bigs))), "" if len(bigs) == 1 else "s")
    else:
        headline = "This week in Parliament"
    big_html = "".join(
        '<div class="big b{0}"><span class="when">{1} {2}</span><b>{3}</b><span class="iss">{4}</span>{5}</div>'.format(
            i % 3, e(b["when"]), place(b["where"]) if b["where"] else "", md(b["body"]), e(b["issue"]),
            '<div class="ctx">{0}</div>'.format(md(b["context"])) if b["context"] else "") for i, b in enumerate(bigs))
    sitting = "".join('<span class="{0}">{1}</span>'.format("off" if "recess" in s.lower() else "", md(s)) for s in doc["sitting"])
    with open(TEMPLATE, encoding="utf-8") as handle:
        page = handle.read()
    edition_line = "Edition {0} · {1}".format(doc["edition"], doc["date"]) if doc["edition"] and doc["date"] else \
        ("Edition {0}".format(doc["edition"]) if doc["edition"] else "This week's edition")
    counts = dict(counts or {})
    counts.setdefault("edition", "Ed. {0}".format(doc["edition"]) if doc["edition"] else None)
    fill = {
        "SIDEBAR": sidebar("home", counts, built),
        "EDITION_LINE": e(edition_line),
        "HEADLINE": e(headline),
        "SITTING": sitting,
        "BIGS": '<div class="bigs">{0}</div>'.format(big_html) if bigs else "",
        "MAIN": "".join(main),
        "SIDE": "".join(side),
        "COVERAGE": '<ul class="cov"><li><b>Coverage notes:</b> {0}</li></ul>'.format(
            "; ".join(md(c) for c in coverage)) if coverage else "",
    }
    for k, v in fill.items():
        page = page.replace("{{" + k + "}}", v)
    return page


def build(site_dir, markdown, counts=None, built=None):
    """Write site_dir/home.html from the week's edition. Returns its path."""
    doc = parse(markdown)
    path = os.path.join(site_dir, "home.html")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(render(doc, counts, built))
    return path
