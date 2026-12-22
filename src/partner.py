"""Partner edition: redacted render + static site for coalition allies.

Content decision (Christopher, 2026-08-03): partners see the full edition
including priority tags and why-lines, with the internal layer removed:

  * owner names stripped -- both the "Owner: X" fields and occurrences of
    those names inside prose ("Campaign live under Zuzana" -> "the team");
  * section 11 (MP intelligence notes) dropped entirely: it references the
    internal profiling machinery and is not partner material;
  * a short note goes under the title -- gaps footer stays (honesty
    travels well). Since 19 October 2026 the site is CitizenGO's own staff
    site (a partner layer comes later), so the note is a staff note
    (STAFF_NOTE), in line with home_page and make_5ca_tracker's BANNER_STAFF.

The site is static HTML behind a staff sign-in (Vercel edge middleware,
citizengo.net Google accounts through the connector's sign-in; since 15
December 2026, replacing the shared passphrase; fail-closed).
"""

from __future__ import annotations

import html as html_lib
import json
import os
import shutil
import re

OWNER_FIELD = re.compile(r";?\s*Owner: [^);\n]+")
MP_SECTION = re.compile(r"\n## (?:\d+\. )?(?:MP intelligence notes|Parliamentarians on our issues)\n"
                        r".*?(?=\n## |\n---)", re.S)
EMPTY_PARENS = re.compile(r" \(\s*\)")

STAFF_NOTE = ("> **CitizenGO staff edition**, prepared from Parliament's open data feeds. "
              "Priority tags reflect CitizenGO's own campaign assessment. "
              "Please do not circulate.\n")


def owner_names(markdown):
    """Names appearing in Owner fields.

    NOT sufficient on its own: sections that no longer print Owner fields
    (the deadline table) can still carry names in prose, so callers must also
    pass extra_names from the store (items.owner) -- see owners_from_store."""
    return sorted(set(re.findall(r"Owner: ([^);\n]+)", markdown)))


def owners_from_store(conn):
    """Every owner name ever recorded: the authoritative scrub list."""
    rows = conn.execute("SELECT DISTINCT owner FROM items WHERE owner IS NOT NULL "
                        "AND owner != ''").fetchall()
    return [r[0] for r in rows]


def redact(markdown, extra_names=()):
    """Strip internal ownership, keep the parliamentary substance.

    The MP intelligence section IS included (Christopher, 2026-08-05,
    reversing the 3 August scoping): it reports public-record activity by
    named parliamentarians, which allies can see. What never leaves the
    building is who internally owns a campaign, so owner fields and owner
    names in prose are still removed. Stance placements and 5CA sheets are
    a separate matter and are not part of any edition.
    """
    names = set(owner_names(markdown)) | set(extra_names)
    out = OWNER_FIELD.sub("", markdown)
    out = EMPTY_PARENS.sub("", out)
    for name in sorted(names, key=len, reverse=True):
        for token in {name} | set(name.split()):
            if len(token) < 3:
                continue
            out = re.sub(r"\bunder %s\b" % re.escape(token), "under the team", out)
            out = re.sub(r"\b%s\b" % re.escape(token), "the team", out)
    # The staff note goes after the H1 + subtitle.
    lines = out.splitlines()
    lines.insert(2, "")
    lines.insert(3, STAFF_NOTE.rstrip())
    return "\n".join(lines) + ("\n" if not out.endswith("\n") else "")


# -- minimal markdown -> HTML for the edition subset --------------------------

# Absolute or same-site relative targets: the companion page is linked as
# questions.html, which an http-only pattern left as literal markdown.
_INLINE_LINK = re.compile(
    r"\[((?:[^\[\]]|\[[^\]]*\])+)\]\(((?:https?://|/|[\w.-]+\.html)[^)\s]*)\)")
_BOLD = re.compile(r"\*\*([^*]+)\*\*")
# Single-star italics, as home_page.md: "*Sitting this week:*", "*Context:*".
_ITALIC = re.compile(r"(?<![*\w])\*([^*\n]+)\*(?![*\w])")
_KEY_LINE = re.compile(r"^\*([^*]+)\*$")


def _inline(text):
    text = html_lib.escape(text, quote=False)
    text = _BOLD.sub(r"<strong>\1</strong>", text)
    # The destination is quoted in the attribute: a '"' or "'" in it (source
    # text such as a Hansard excerpt reaching a profile) must not close the
    # attribute and open another (Vercel review on #586, 10 November 2026).
    text = _INLINE_LINK.sub(lambda m: '<a href="{0}">{1}</a>'.format(
        m.group(2).replace('"', "&quot;").replace("'", "&#x27;"), m.group(1)), text)
    for tag, cls in (("ACT", "act"), ("WATCH", "watch"), ("NOTE", "note")):
        text = text.replace("<strong>[%s]</strong>" % tag,
                            '<span class="tag %s">%s</span>' % (cls, tag))
    for k in ("PQ", "DEBATE", "VOTE", "EDM"):
        text = text.replace("<strong>%s</strong>" % k,
                            '<span class="kindchip">%s</span>' % k)
    for kind, cls in (("Consultation", "consult"), ("Evidence", "evidence")):
        text = text.replace("<strong>%s</strong>" % kind,
                            '<span class="kind %s">%s</span>' % (cls, kind.upper()))
    return text


def _inline_em(text):
    """_inline plus single-star italics (the Edition 10 markdown)."""
    return _ITALIC.sub(r"<em>\1</em>", _inline(text))


_DAYS = re.compile(r"(\d+) days")

# Hover explanations for parliamentary procedure terms (title attribute:
# native browser tooltip, works without JavaScript).
PROCEDURES = {
    "Draft affirmative": "Laid as a draft: it cannot become law until both Houses have voted to approve it.",
    "Made affirmative": "Already law when laid, but it lapses unless both Houses approve it within the statutory period (usually 28 or 40 days).",
    "Draft negative": "Laid as a draft: it becomes law unless either House objects within 40 days.",
    "Made negative": "Already law when laid: it stays law unless either House annuls it within the praying period (usually 40 days).",
}


def _proc_chip(cell_html):
    for name, blurb in PROCEDURES.items():
        if cell_html.strip() == name:
            return ('<span class="proc" title="{0}">{1}</span>'.format(
                html_lib.escape(blurb, quote=True), name))
    return cell_html


def _due_chip(cell_html):
    """Urgency-tinted deadline chip: red <=8 days, amber <=21, grey beyond."""
    m = _DAYS.search(cell_html)
    if m:
        days = int(m.group(1))
        cls = "soon" if days <= 8 else ("mid" if days <= 21 else "far")
    else:
        cls = "far"  # rolling / no countdown
    return '<span class="due %s">%s</span>' % (cls, cell_html)


def to_html(markdown, title):
    body, table, quote, in_list = [], [], [], False

    def close_list():
        nonlocal in_list
        if in_list:
            body.append("</ul>")
            in_list = False

    def flush_quote():
        """A run of "> " lines is one box; a bare ">" separates its paragraphs
        (the Big dates boxes). A one-line quote is the staff note."""
        paras, cur = [], []
        for text in quote + [""]:
            if text:
                cur.append(text)
            elif cur:
                paras.append(" ".join(cur)); cur = []
        if paras:
            body.append('<blockquote class="banner">%s</blockquote>' % "".join(
                "<p>%s</p>" % _inline_em(p) for p in paras))
        quote.clear()

    def flush_table():
        if not table:
            return
        body.append('<div class="tablewrap"><table>')
        headers = table[0]
        is_deadline_table = headers and headers[-1].strip().lower() == "closes"
        is_si_table = headers and headers[0].strip().lower() == "instrument"
        body.append("<tr>" + "".join("<th>%s</th>" % _inline_em(c) for c in headers) + "</tr>")
        for row in table[2:]:  # skip separator row
            cells = [_inline_em(c) for c in row]
            if is_deadline_table and cells:
                cells[-1] = _due_chip(cells[-1])
            if is_si_table and len(cells) >= 2:
                cells[1] = _proc_chip(cells[1])
            body.append("<tr>" + "".join("<td>%s</td>" % c for c in cells) + "</tr>")
        body.append("</table></div>")
        table.clear()

    for line in markdown.splitlines():
        stripped = line.strip()
        if stripped == ">" or stripped.startswith("> "):
            close_list(); flush_table()
            quote.append(stripped[2:].strip())
            continue
        flush_quote()
        if stripped.startswith("|"):
            close_list()
            table.append([c.strip() for c in stripped.strip("|").split("|")])
            continue
        flush_table()
        if not stripped:
            close_list()
            continue
        if stripped.startswith("### "):
            close_list(); body.append("<h3>%s</h3>" % _inline_em(stripped[4:]))
        elif stripped.startswith("## "):
            close_list(); body.append("<h2>%s</h2>" % _inline_em(stripped[3:]))
        elif stripped.startswith("# "):
            close_list(); body.append("<h1>%s</h1>" % _inline_em(stripped[2:]))
        elif stripped.startswith("- "):
            if not in_list:
                body.append("<ul>"); in_list = True
            body.append("<li>%s</li>" % _inline_em(stripped[2:]))
        elif stripped == "---":
            close_list(); body.append("<hr>")
        elif _KEY_LINE.match(stripped):
            close_list(); body.append('<p class="key">%s</p>' % _inline(stripped[1:-1]))
        else:
            close_list(); body.append("<p>%s</p>" % _inline_em(stripped))
    flush_quote()
    flush_table()
    close_list()

    return _PAGE.format(title=html_lib.escape(title), body="\n".join(body))


_PAGE = """<!doctype html>
<html lang="en-GB"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow">
<title>{title}</title>
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&display=swap" rel="stylesheet">
<style>
/* CitizenGO brand: Roboto; principal palette #4285f4 / #FFFFFF / #EEEEEE / #52575C;
   secondary palette (#DB544F, #55B159, #FFEBAD) reserved for UX elements (tags). */
body {{ font: 16px/1.6 Roboto, -apple-system, "Segoe UI", sans-serif; color: #52575C;
       background: #FFFFFF; max-width: 62rem; margin: 0 auto; padding: 0 1.5rem 2rem; }}
.masthead {{ display: flex; align-items: center; gap: .6rem; padding: 1.1rem 0;
             border-bottom: 4px solid #4285f4; margin-bottom: 1.2rem; }}
.masthead .logo {{ height: 2.6rem; width: auto; }}
.masthead .product {{ font-size: 1.05rem; font-weight: 500; color: #52575C; }}
h1 {{ font-weight: 700; color: #52575C; font-size: 1.55rem; margin: .2rem 0 .4rem; }}
h2 {{ font-weight: 700; color: #4285f4; margin-top: 2rem; font-size: 1.2rem; }}
h3 {{ font-weight: 500; color: #52575C; }}
.banner {{ background: #EEEEEE; border-left: 4px solid #4285f4; padding: .7rem 1rem;
           border-radius: 0 4px 4px 0; margin: 1rem 0; overflow-wrap: anywhere; }}
.banner p {{ margin: .35rem 0; }}
.key {{ font-style: italic; color: #52575C; opacity: .75; font-size: .88em; }}
.tag {{ display: inline-block; font-size: .72em; font-weight: 700; letter-spacing: .04em;
        padding: .1em .55em; border-radius: 3px; vertical-align: .08em; }}
.tag.act {{ background: #DB544F; color: #FFFFFF; }}
.tag.watch {{ background: #FFEBAD; color: #52575C; }}
.tag.note {{ background: #EEEEEE; color: #52575C; }}
.kind {{ display: inline-block; font-size: .68em; font-weight: 700; letter-spacing: .05em;
        border-radius: 3px; padding: .14em .5em; white-space: nowrap; }}
.kind.consult {{ background: #4285f4; color: #FFFFFF; }}
.kind.evidence {{ background: #FFFFFF; color: #4285f4; border: 1px solid #4285f4; }}
.due {{ display: inline-block; font-weight: 700; font-size: .85em; padding: .2em .65em;
       border-radius: 4px; white-space: nowrap; }}
.due.far {{ background: #EEEEEE; color: #52575C; }}
.due.mid {{ background: #FFEBAD; color: #52575C; }}
.due.soon {{ background: #DB544F; color: #FFFFFF; }}
.kindchip {{ display: inline-block; font-size: .68em; font-weight: 700; letter-spacing: .04em;
            border-radius: 999px; padding: .1em .6em; background: #4285f4; color: #FFFFFF;
            white-space: nowrap; vertical-align: .09em; }}
.proc {{ display: inline-block; font-size: .78em; font-weight: 700; color: #4285f4;
        border: 1px solid #4285f4; border-radius: 3px; padding: .08em .45em;
        white-space: nowrap; cursor: help; border-bottom-style: dotted; }}
.tablewrap {{ overflow-x: auto; }}
table {{ border-collapse: collapse; width: 100%; font-size: .92em; }}
th, td {{ border: 1px solid #EEEEEE; padding: .5rem .65rem; text-align: left;
          vertical-align: top; }}
th {{ background: #4285f4; color: #FFFFFF; font-weight: 500; }}
tr:nth-child(even) {{ background: #EEEEEE44; }}
a {{ color: #4285f4; }}
hr {{ border: 0; border-top: 1px solid #EEEEEE; margin: 2rem 0; }}
nav {{ margin: .8rem 0 1.6rem; font-size: .9em; }}
ul {{ padding-left: 1.3rem; }}
li {{ margin: .45rem 0; }}
</style></head><body>
<div class="masthead"><img class="logo" src="/brand/citizengo-logo.png" width="600" height="198" alt="CitizenGO"><span class="product">Parliamentary Monitor</span></div>
{body}
</body></html>
"""

QUESTIONS_PAGE = """# Written questions and answers in full - w/c {week}

Every question that matched our campaign areas this week, with the text as
asked and the minister's answer in full. The weekly edition groups these by
area and trims both; this page is where the untrimmed text lives.

{tables}
"""


PETITIONS_PAGE = """# E-petitions on our ground

Every open petition to Westminster, the Senedd and Holyrood matching our campaign
areas, refreshed weekly. At Westminster 10,000 signatures earn a Government
response and 100,000 a Commons debate; at the Senedd 250 earn referral to the
Petitions Committee and 10,000 a Plenary debate. The movement column is
the early warning: a petition gaining thousands a week is on its way to a
debate months before the diary shows one. Signatures as of {seen}.

{tables}
"""

HIDDEN_AREAS = (11,)   # migration: collated, never campaigned, shown nowhere


def petition_rows(conn, hidden=HIDDEN_AREAS, excluded=None):
    """The latest sweep's petitions, each with its movement since the sweep
    before. Migration-only petitions are left out, as everywhere else, and
    so are ids named in settings.petition_exclusions (already-collated rows
    included, so an exclusion takes effect on the next build, not the next
    sweep)."""
    import json
    if excluded is None:
        try:
            import yaml
            from src.ingest import petitions as _pet
            with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                   "config", "settings.yaml"), encoding="utf-8") as fh:
                excluded = _pet.exclusions(yaml.safe_load(fh) or {})
        except Exception:                                   # noqa: BLE001
            excluded = set()
    try:
        latest = conn.execute("SELECT MAX(last_seen) FROM petitions").fetchone()[0]
    except Exception:                                       # noqa: BLE001
        return None, []
    if not latest:
        return None, []
    rows = []
    for r in conn.execute(
            "SELECT id, action, url, signatures, areas, milestone, first_seen, last_seen, "
            "scheduled_debate_date, debate_reached, response_reached "
            "FROM petitions WHERE last_seen = ? ORDER BY signatures DESC", (latest,)):
        if r["id"] in excluded:
            continue
        areas = [a for a in json.loads(r["areas"] or "[]") if a not in hidden]
        if not areas:
            continue
        prev = conn.execute(
            "SELECT signatures FROM petition_snapshots WHERE petition_id = ? AND captured_at < ? "
            "ORDER BY captured_at DESC LIMIT 1", (r["id"], latest)).fetchone()
        rows.append({"id": r["id"], "action": r["action"], "url": r["url"],
                     "signatures": r["signatures"], "areas": areas, "milestone": r["milestone"],
                     "first_seen": r["first_seen"], "new": r["first_seen"] == latest,
                     "delta": (r["signatures"] - prev[0]) if prev else None,
                     "scheduled_debate_date": r["scheduled_debate_date"]})
    return latest, rows


def dv_petition_rows(conn, nation, hidden=HIDDEN_AREAS):
    """The latest sweep's devolved petitions for one nation, with movement."""
    import json
    try:
        latest = conn.execute("SELECT MAX(last_seen) FROM dv_petitions WHERE nation = ?", (nation,)).fetchone()[0]
    except Exception:                                       # noqa: BLE001
        return None, []
    if not latest:
        return None, []
    rows = []
    for r in conn.execute("SELECT key, id, action, url, signatures, areas, milestone, state, first_seen "
                          "FROM dv_petitions WHERE nation = ? AND last_seen = ? ORDER BY signatures DESC", (nation, latest)):
        areas = [a for a in json.loads(r["areas"] or "[]") if a not in hidden]
        if not areas:
            continue
        prev = conn.execute("SELECT signatures FROM dv_petition_snapshots WHERE key = ? AND captured_at < ? "
                            "ORDER BY captured_at DESC LIMIT 1", (r["key"], latest)).fetchone()
        rows.append({"id": r["id"], "action": r["action"], "url": r["url"], "signatures": r["signatures"],
                     "areas": areas, "milestone": r["milestone"] or r["state"] or "", "first_seen": r["first_seen"],
                     "new": r["first_seen"] == latest, "delta": (r["signatures"] - prev[0]) if prev else None})
    return latest, rows


def _movement(row):
    if row["delta"] is None:
        return "new to the monitor"
    d = row["delta"]
    return "{0}{1:,}".format("+" if d >= 0 else "\u2212", abs(d))


def build_petitions_page(site_dir, conn, area_labels=None):
    """The petitions companion page (Christopher, 2026-09-07). Petitions are
    kept OUT of the weekly report by his decision the same day; this page is
    where the collated record surfaces. Public record only, no judgement:
    every figure on it is petition.parliament.uk's own."""
    latest, rows = petition_rows(conn)
    devolved = [(label, dv_petition_rows(conn, nation)) for label, nation in
                (("Senedd", "wales"), ("Holyrood", "scotland"))]
    if not rows and not any(dv[1] for _, dv in devolved):
        return None
    labels = area_labels or {}

    def cell(row):
        link = "[{0}]({1})".format(row["action"].replace("|", "/"), row["url"])
        return link + (" *(new)*" if row["new"] else "")

    def areas(row):
        return ", ".join(str(labels.get(a, a)) for a in row["areas"])

    blocks = []
    movers = sorted([r for r in rows if r["delta"] is not None and r["delta"] > 0],
                    key=lambda r: -r["delta"])[:8]
    if movers:
        blocks.append("## Moving fastest this week\n")
        blocks.append("| Petition | Signatures | This week | Where it stands |")
        blocks.append("|---|---|---|---|")
        for r in movers:
            blocks.append("| {0} | {1:,} | {2} | {3} |".format(cell(r), r["signatures"], _movement(r), r["milestone"] or ""))
        blocks.append("")
    def table(rows_):
        blocks.append("| Petition | Signatures | This week | Where it stands | Areas | First seen |")
        blocks.append("|---|---|---|---|---|---|")
        for r in rows_:
            blocks.append("| {0} | {1:,} | {2} | {3} | {4} | {5} |".format(
                cell(r), r["signatures"], _movement(r), (r["milestone"] or "").replace("|", "/"),
                areas(r), r["first_seen"] or ""))
        blocks.append("")

    if rows:
        blocks.append("## Westminster ({0})\n".format(len(rows)))
        table(rows)
    # The Senedd's and Holyrood's (Christopher, 2026-09-07): the Senedd
    # refers a petition to its committee at 250 signatures and debates it
    # at 10,000; Holyrood has no signature thresholds, so its column reads
    # the petition's status instead.
    for label, (seen, dv_rows) in devolved:
        if dv_rows:
            blocks.append("## {0} ({1})\n".format(label, len(dv_rows)))
            table(dv_rows)
    markdown = PETITIONS_PAGE.format(seen=latest or max(s for s, _ in (dv for _, dv in devolved) if s),
                                     tables="\n".join(blocks))
    page = to_html(markdown, "E-petitions on our ground - {0}".format(latest))
    path = os.path.join(site_dir, "petitions.html")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(page)
    return path


# Question topics in the Breakfast Briefing's order (Christopher, 19 October
# 2026: "always place in the same order as my breakfast briefing with
# migration bottom"). The briefing's sections (breakfast-briefing compose.py
# ORDER) mapped onto areas by its action_desk.SECTION_AREAS: Religious
# Freedom, Free Speech, Marriage, Family & Education, Gender, Identity &
# Sexuality, Life. Prostitution has no briefing section and sits last but
# one; Migration is always last. Keyed on normalised area names, so
# "Gender medicine (children)" and "Gender medicine children" match.
TOPIC_ORDER = (8, 7, 9, 6, 3, 4, 5, 1, 2, 10, 13, 12, 11)
_TOPIC_NAMES = {
    8: "freedom of religion", 7: "free speech privacy and civil liberties", 9: "marriage family",
    6: "parental rights education", 3: "gender medicine children", 4: "conversion practices",
    5: "sex based rights", 1: "abortion", 2: "assisted dying", 10: "surrogacy embryology",
    13: "organ donation and transplant ethics", 12: "prostitution trafficking and sexual exploitation",
    11: "migration",
}


def _norm_topic(label):
    return " ".join(re.sub(r"[^a-z]+", " ", (label or "").lower().replace("&", " and ")).split())


def topic_rank(label):
    """Sort key for a question-topic heading: the briefing's order, an
    unknown topic just above Migration, Migration last."""
    n = _norm_topic(label)
    for i, area in enumerate(TOPIC_ORDER):
        name = _TOPIC_NAMES[area]
        if n and (n == name or n.startswith(name) or name.startswith(n)):
            return i if area != 11 else len(TOPIC_ORDER) + 1
    return len(TOPIC_ORDER)


def _question_row(r):
    """One row of the questions table. Shared by the digest rows and the
    background rows, which built it twice identically and could drift.

    The answer is carried here in FULL. The edition trims it to about
    fifty words and tells the reader the rest is on this page, so if this
    column were also a summary the promise would be empty (2026-09-24).
    Pipes are escaped: an answer quoting a table would otherwise split the
    row and silently shift every later cell one column left.
    """
    who = r.get("member") or "A member"
    detail = ", ".join(x for x in (r.get("party"), r.get("seat")) if x)
    if detail:
        who = "{0} ({1})".format(who, detail)
    heading = r.get("heading") or "Question"
    link = "[{0}]({1})".format(heading, r["url"]) if r.get("url") else heading
    cell = lambda t: " ".join((t or "").split()).replace("|", "\\|") or "-"
    answer = cell(r.get("answer_text"))
    if r.get("holding"):
        answer = "Holding answer - no substantive reply yet."
    return "| {0} | {1} | {2} | {3} | {4} | {5} | {6} |".format(
        who, link, r.get("department") or "-", r.get("house") or "-",
        r.get("date") or "-", cell(r.get("question_text")), answer)


def build_questions_page(site_dir, week, pq_rows, area_labels=None, background=None):
    """The companion page the edition's question tables link to.

    Holds every matched question with the text as asked AND the minister's
    answer in full -- the detail that would swamp the edition, which trims
    both. Same passphrase gate as the rest of the site; no owner names,
    since the rows carry none.
    """
    # Same precondition as the edition: no issue area, no appearance. An
    # "Other" heading would only advertise our false positives to allies.
    rows = [r for r in (pq_rows or []) if r.get("area")]
    if not rows:
        return None
    grouped = {}
    for row in rows:
        grouped.setdefault(row.get("area_label") or "Other", []).append(row)

    header = ("| Member | Question | Asked of | House | Answered | "
              "The question as asked | The answer given |",
              "|---|---|---|---|---|---|---|")
    blocks = []
    for label in sorted(grouped, key=lambda k: (topic_rank(k), k)):
        rows = grouped[label]
        blocks.append("## {0} ({1})\n".format(label, len(rows)))
        blocks.extend(header)       # every table repeats its header
        blocks.extend(_question_row(r) for r in rows)
        blocks.append("")
    bg = [r for r in (background or []) if r.get("area")]
    if bg:
        blocks.append("## Also captured, scored as background ({0})\n".format(len(bg)))
        blocks.append("These matched our areas but were judged background rather "
                      "than digest material, so they do not appear in the edition.\n")
        blocks.extend(header)
        blocks.extend(_question_row(r) for r in bg)
        blocks.append("")

    markdown = QUESTIONS_PAGE.format(week=week, tables="\n".join(blocks))
    page = to_html(markdown, "Written questions and answers in full - w/c {0}".format(week))
    path = os.path.join(site_dir, "questions.html")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(page)
    return path


# The other parliaments' vote pages (Christopher, 9 October 2026: "link the
# new vote pages from the partner index"). Each is built by its weekly and
# committed under partner_site/, so a page is linked only once it exists:
# never a link to a page the site does not have yet.
#
# The old partner vote trackers (msp-, ms-, mla-votes.html and the old EU
# tracker) were removed on 23 October 2026 (Chris, "Remove the partner vote
# trackers. The old pages should fall away."): Holyrood, the Senedd and the
# Assembly have pages on the shared template (src/uk_vote_pages.py), and the
# EU's eu-votes.html is the shared template's. No redirects: the old
# addresses 404.
VOTE_PAGES = (
    ("sp-votes.html", "Scottish Parliament"),
    ("sd-votes.html", "Senedd"),
    ("ni-votes.html", "Northern Ireland Assembly"),
    ("eu-votes.html", "European Parliament"),
    ("de-votes.html", "Germany"),
    ("ie-votes.html", "Ireland"),
    ("us-votes.html", "United States"),
    ("au-votes.html", "Australia"),
    # The new countries (tools/make_country_votes.py, 11 October 2026): one
    # tracker page linking each country's page, and the watched bills'
    # timelines, rather than twenty-two links here.
    ("votes-countries.html", "Other countries (tracker)"),
    ("bill-timelines.html", "Bill timelines, other countries"),
)


def vote_pages_nav(site_dir):
    """'Other parliaments' votes: ...<br>' for the vote pages present, or ''."""
    links = ['<a href="/{0}">{1}</a>'.format(f, label) for f, label in VOTE_PAGES
             if os.path.exists(os.path.join(site_dir, f))]
    if not links:
        return ""
    return "Other parliaments' votes: " + " | ".join(links) + "<br>"


def countries_5ca_nav(site_dir):
    """The link to the new countries' 5CA page, or '' while it is gated off.

    tools/make_country_5ca_web.py writes partner_site/5ca-countries.html only
    once a country has a confirmed reading that places someone, and removes
    it otherwise; the nav follows the file."""
    if not os.path.exists(os.path.join(site_dir, "5ca-countries.html")):
        return ""
    return '<a href="/5ca-countries.html">5CA: other countries</a> | '


def build_site(site_dir, week, partner_markdown, archive_weeks, pq_rows=None, pq_background=None):
    """Write edition.html (latest) + archive/<week>.html + auth middleware,
    then the home page (write_home)."""
    os.makedirs(os.path.join(site_dir, "archive"), exist_ok=True)
    # questions.html is src/questions_page.py's since 24 October 2026 (run
    # before this by run_monday, and every deploy): not rewritten here.
    title = "Parliamentary Monitor - w/c {0}".format(week)
    page = to_html(partner_markdown, title)

    nav = ('<nav><a href="/"><strong>Tracker: everything we follow</strong></a> | '
           '<a href="/uk-votes.html">How did they vote? (Westminster)</a> | '
           '<a href="/5ca-sheets.html">5CA sheets</a> | '
           '<a href="/5ca-peers.html">5CA peers</a> | '
           '<a href="/5ca-matrix.html">Cross-issue matrix</a> | '
           '<a href="/5ca-peers-matrix.html">Peers matrix</a> | '
           '<a href="/5ca.html">Five Column Analysis tracker</a> | ' +
           countries_5ca_nav(site_dir) +
           '<a href="/questions.html">Questions and answers</a> | '
           '<a href="/petitions.html">E-petitions on our ground</a> | '
           '<br>' +
           vote_pages_nav(site_dir) + 'Archive: ' +
           " | ".join('<a href="/archive/{0}.html">{0}</a>'.format(w)
                      for w in sorted(archive_weeks, reverse=True)) + "</nav>")
    index = page.replace("</h1>", "</h1>\n" + nav, 1)

    with open(os.path.join(site_dir, "edition.html"), "w", encoding="utf-8") as handle:
        handle.write(index)
    with open(os.path.join(site_dir, "archive", "{0}.html".format(week)), "w", encoding="utf-8") as handle:
        handle.write(page)
    write_archive_index(site_dir, archive_weeks)
    _write_scaffold(site_dir)
    write_home(site_dir)
    return os.path.join(site_dir, "edition.html")


def write_archive_index(site_dir, archive_weeks):
    """archive/index.html: every edition, newest first (the sidebar's Archive link)."""
    os.makedirs(os.path.join(site_dir, "archive"), exist_ok=True)
    with open(os.path.join(site_dir, "archive", "index.html"), "w", encoding="utf-8") as handle:
        handle.write(to_html("# Edition archive\n\n" + "\n".join(
            "- [Week commencing {0}](/archive/{0}.html)".format(w) for w in sorted(archive_weeks, reverse=True)),
            "Edition archive").replace("</h1>", '</h1>\n<nav><a href="/">Home</a> | '
                                       '<a href="/edition.html">This week\'s edition</a></nav>', 1))


def write_home(site_dir):
    """The site's home page is the tracker app (Christopher, 19 October 2026:
    "It should be the home of the parliamentary monitor"); the week's
    edition is /edition.html. When the tracker was not built, the edition is
    the home page instead, so the site never loses its front page."""
    # Since 19 October 2026 the home page is the week's edition as a dashboard
    # (src/home_page.py, home.html); then the tracker app; then the edition.
    source = next((p for p in (os.path.join(site_dir, "home.html"),
                               os.path.join(site_dir, "tracker", "index.html"),
                               os.path.join(site_dir, "edition.html")) if os.path.exists(p)), None)
    if source:
        shutil.copyfile(source, os.path.join(site_dir, "index.html"))
    return source


def _write_scaffold(site_dir):
    with open(os.path.join(site_dir, "middleware.js"), "w", encoding="utf-8") as handle:
        handle.write(MIDDLEWARE)
    with open(os.path.join(site_dir, "vercel.json"), "w", encoding="utf-8") as handle:
        handle.write(vercel_json())


# The site's gate (15 December 2026, Chris: "one project houses everything";
# partners get access another way, staff through their Google account). The
# website and the staff connector (mcp_server/) are one Vercel deployment
# (tools/vercel_bundle.py) answering at two addresses. This middleware:
#   - forwards the site's old address to its current one, path kept;
#   - lets the connector's own paths through untouched, on any address: the
#     connector does its own sign-in (mcp_server/lib/oauth.js);
#   - on the connector's address, shows the connector's page at / and sends
#     everything else to the website's address, so no page is ever served
#     there outside the gate;
#   - opens the calendar and RSS feeds with ?key=CALENDAR_KEY (a calendar app
#     cannot sign in), or to a signed-in browser;
#   - and lets in a browser holding a valid pm_staff session: an HS256 token
#     signed with OAUTH_SIGNING_SECRET, typ "staff-site" (mcp_server/lib/staff.js).
#     Anyone else is sent to sign in with a citizengo.net Google account.
# Fails closed: no OAUTH_SIGNING_SECRET, no session is ever valid.
MIDDLEWARE = r'''// Staff sign-in gate for the Political Monitor website (src/partner.py MIDDLEWARE).
// Generated: edit src/partner.py, not this file.
export const config = { matcher: ["/((?!favicon.ico).*)"] };

const HOME = "parliamentary-monitor.vercel.app";
const OLD = ["parl-monitor-partner.vercel.app"];
const CONNECTOR = "parl-monitor-mcp.vercel.app";
const CONNECTOR_PATHS = [
  /^\/api\/(mcp|allies)(\/|$)/,
  /^\/api\/oauth\//,
  /^\/api\/staff\/(login|session)$/,
  /^\/\.well-known\//,
  /^\/allies\/\.well-known\//,
];

const enc = new TextEncoder();

// Constant-time key check: both sides hashed to 32 bytes first, so neither
// the length nor the first differing character shows in the timing.
async function sameKey(given, expected) {
  const [a, b] = await Promise.all([given, expected].map(
    (s) => crypto.subtle.digest("SHA-256", enc.encode(s))));
  const x = new Uint8Array(a), y = new Uint8Array(b);
  let diff = 0;
  for (let i = 0; i < x.length; i++) diff |= x[i] ^ y[i];
  return diff === 0;
}

function b64url(bytes) {
  let s = "";
  for (const c of new Uint8Array(bytes)) s += String.fromCharCode(c);
  return btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

// The pm_staff cookie: this server's own HS256 token (mcp_server/lib/oauth.js).
async function staffSession(cookieHeader) {
  const secret = process.env.OAUTH_SIGNING_SECRET;
  if (!secret) return null;
  const pair = cookieHeader.split(/;\s*/).find((c) => c.startsWith("pm_staff="));
  if (!pair) return null;
  const parts = pair.slice("pm_staff=".length).split(".");
  if (parts.length !== 3) return null;
  const key = await crypto.subtle.importKey("raw", enc.encode(secret),
    { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const sig = b64url(await crypto.subtle.sign("HMAC", key, enc.encode(parts[0] + "." + parts[1])));
  if (!(await sameKey(sig, parts[2]))) return null;
  let claims;
  try {
    claims = JSON.parse(atob(parts[1].replace(/-/g, "+").replace(/_/g, "/")));
  } catch (e) {
    return null;
  }
  if (claims.typ !== "staff-site" || !claims.who) return null;
  if (!claims.exp || claims.exp < Math.floor(Date.now() / 1000)) return null;
  return claims;
}

function rewrite(url, path) {
  const to = new URL(path, url);
  return new Response(null, { headers: { "x-middleware-rewrite": to.toString() } });
}

export default async function middleware(request) {
  const url = new URL(request.url);
  const p = url.pathname;
  if (OLD.includes(url.hostname)) {
    url.hostname = HOME;
    return Response.redirect(url.toString(), 308);
  }
  if (CONNECTOR_PATHS.some((re) => re.test(p))) {
    return; // the connector's own endpoints: they do their own sign-in
  }
  if (url.hostname === CONNECTOR) {
    if (p === "/" || p === "/connector.html") return rewrite(url, "/connector.html");
    url.hostname = HOME;
    return Response.redirect(url.toString(), 308);
  }
  const signedIn = await staffSession(request.headers.get("cookie") || "");
  // The campaigns calendar feed (src/moments.py; 22 November 2026) and the
  // tracker's feeds: a calendar app or feed reader cannot sign in, so they
  // open with ?key= matching CALENDAR_KEY. Only those files; the key opens
  // nothing else. A wrong or missing key gets a plain 401, never the sign-in
  // page, which a calendar app would only store as a broken feed.
  const trackerFeed = (p.endsWith("/tracker/calendar.ics") || p.endsWith("/tracker/feed.xml")) && p.split("/").length <= 4;
  if (p === "/calendar.ics" || trackerFeed) {
    const ckey = process.env.CALENDAR_KEY;
    if (ckey && ckey.length >= 16 && await sameKey(url.searchParams.get("key") || "", ckey)) {
      return; // serve the static feed
    }
    if (signedIn) return; // a signed-in browser
    return new Response("Unauthorized", {
      status: 401,
      headers: { "content-type": "text/plain; charset=utf-8", "cache-control": "no-store" },
    });
  }
  if (signedIn) return; // serve the page
  if (request.method !== "GET" && request.method !== "HEAD") {
    return new Response("Sign in first.", {
      status: 401,
      headers: { "content-type": "text/plain; charset=utf-8", "cache-control": "no-store" },
    });
  }
  // Signed out: sign in with Google on the connector's address (the only one
  // Google knows), then come back here.
  const login = new URL("https://" + CONNECTOR + "/api/staff/login");
  login.searchParams.set("next", url.toString());
  return new Response(null, {
    status: 302,
    headers: { location: login.toString(), "cache-control": "no-store" },
  });
}
'''


# Issue pages were removed from the UK and every country edition on 23
# October 2026 (Christopher). Their old addresses, and the German ones retired
# on 20 October before them, go to the edition's home, so a link in an old
# edition, an email or a bookmark still lands somewhere. Not permanent, in
# case the pages come back in another form.
ISSUE_REDIRECTS = (
    ("/issues.html", "/"),
    ("/issue-:area.html", "/"),
    ("/de-issues.html", "/de/"),
    ("/de-issue-:area.html", "/de/"),
    ("/:code/issues.html", "/:code/"),
    ("/:code/issue-:area.html", "/:code/"),
)


def vercel_json():
    """partner_site/vercel.json: the deploy settings, and the permanent
    redirects from retired addresses (ISSUE_REDIRECTS). The page a
    redirect lands on sits behind the staff sign-in gate (middleware.js)
    like every other page."""
    conf = {"version": 2, "public": False, "github": {"enabled": False},
            "git": {"deploymentEnabled": False},
            "redirects": [{"source": a, "destination": b, "permanent": False} for a, b in ISSUE_REDIRECTS]}
    # /uk/ is the United Kingdom edition, which is the site's root (23 October
    # 2026: Chris, the UK dashboard as the template): every country edition
    # lives at /<code>/, so the UK answers at /uk/ too. Not permanent, so the
    # UK can move under /uk/ one day without browsers holding the old answer.
    conf["redirects"] += [{"source": a, "destination": b, "permanent": False} for a, b in UK_ALIAS]
    # The staff connector ships in the same deployment (15 December 2026,
    # tools/vercel_bundle.py): its OAuth discovery rewrites come from
    # mcp_server/vercel.json, so the two cannot drift, and its page's headers
    # follow the page to /connector.html (middleware.js shows it at the
    # connector's /).
    conf.update(connector_routes())
    # No search engine indexes any page, even past the sign-in gate (22
    # December 2026): the courts page carries judgments, and the Find Case Law
    # licence application promises they are never indexed.
    conf["headers"] = conf.get("headers", []) + [
        {"source": "/(.*)", "headers": [{"key": "X-Robots-Tag", "value": "noindex, nofollow"}]}]
    return json.dumps(conf, indent=2) + "\n"


def connector_routes():
    """The connector's rewrites and its page's headers, from mcp_server/vercel.json."""
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "mcp_server", "vercel.json")
    with open(path, encoding="utf-8") as handle:
        mcp = json.load(handle)
    headers = []
    for h in mcp.get("headers", []):
        if h.get("source") == "/":
            headers.append(dict(h, source="/connector.html"))
            headers.append(dict(h, has=[{"type": "host", "value": "parl-monitor-mcp.vercel.app"}]))
        else:
            headers.append(h)
    return {"rewrites": list(mcp.get("rewrites", [])), "headers": headers}


UK_ALIAS = (("/uk", "/"), ("/uk/:path*", "/:path*"))
