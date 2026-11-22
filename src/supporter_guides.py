"""Supporter guides to consultations (D4; Chris, 22 November 2026).

    from src import supporter_guides as sg
    sg.points(draft, guide)          # the three points a supporter can make
    sg.build(site_dir, conn, today)  # partner_site/consultations/guide/<file>.html, one per drafted call

"From the drafted responses: a plain guide with three points supporters can
make in their own words, and the link to respond." For every open
consultation or call for evidence with a drafted response
(src/response_drafts), the deploy writes a one-page guide on the staff site:
what it is, who runs it, when it closes, three points in plain words, how to
respond well, and the link. The consultations page lists them.

Where the points come from: the session judge writes them with the response
(tools/response_drafts.py asks for a GUIDE block, kept in response_guides);
for a draft made before that, the first three headings of the draft and the
first sentence under each.

STAFF ONLY. A guide is a draft for the campaign team to check and use in an
email or post; nothing here is sent to supporters or published.
"""

from __future__ import annotations

import datetime
import html
import os
import re

SITE = "https://parliamentary-monitor.vercel.app"
GUIDES_SQL = """CREATE TABLE IF NOT EXISTS response_guides (
  -- Three points a supporter can make, written by the session judge with the
  -- drafted response (tools/response_drafts.py; D4, 22 November 2026).
  key TEXT PRIMARY KEY, guide TEXT NOT NULL, drafted_on TEXT NOT NULL
)"""
SKIP_HEADINGS = re.compile(r"^(who|about|introduction|summary|conclusion|response|citizengo)", re.I)


def e(text):
    return html.escape("" if text is None else str(text), quote=True)


def _has(conn, table):
    return bool(conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (table,)).fetchone())


def _first_sentence(text, cap=240):
    t = " ".join(re.sub(r"[*_#>`]", "", text or "").split())
    m = re.match(r"(.+?[.!?])(\s|$)", t)
    t = m.group(1) if m else t
    return t if len(t) <= cap else t[:cap - 1].rsplit(" ", 1)[0] + "..."


def guide_points(guide):
    """The judge's GUIDE block -> up to three points (bullets or lines)."""
    out = []
    for line in (guide or "").splitlines():
        line = re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", line).strip()
        if line and not line.upper().startswith(("GUIDE", "END GUIDE")):
            out.append(line)
    return out[:3]


def draft_points(draft):
    """A draft with no guide: its first three real headings, each with the first sentence under it."""
    lines = (draft or "").splitlines()
    out = []
    for i, line in enumerate(lines):
        m = re.match(r"^\s*(?:#{1,4}\s+(.+)|\*\*(.+?)\*\*\s*:?\s*)$", line)
        if not m:
            continue
        head = (m.group(1) or m.group(2) or "").strip().rstrip(":")
        if i == 0 or SKIP_HEADINGS.match(head) or re.match(r"^(question\s*)?\d+[.:)]?$", head, re.I):
            continue
        body = ""
        for nxt in lines[i + 1:]:
            if re.match(r"^\s*(#{1,4}\s|\*\*.+\*\*\s*:?\s*$)", nxt):
                break
            if nxt.strip() and not nxt.strip().startswith("[CHECK]"):
                body = _first_sentence(nxt)
                break
        out.append(head + (": " + body if body else ""))
        if len(out) == 3:
            break
    return out


def points(draft, guide=None):
    return guide_points(guide) or draft_points(draft)


def file_name(key):
    return re.sub(r"[^a-z0-9]+", "-", key.lower()).strip("-")[:90] + ".html"


CSS = """
.sg { max-width:46rem; }
.sg .lead { font-size:1rem; color:#3A4048; line-height:1.5; }
.sg ol { padding-left:1.3rem; } .sg li { margin:.55rem 0; line-height:1.5; }
.sg .box { background:#fff; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; padding:.9rem 1.1rem; margin:1rem 0; }
.sg .go { display:inline-block; background:#2F6FE0; color:#fff; font:700 .95rem Roboto, sans-serif; border-radius:999px; padding:.65rem 1.2rem; text-decoration:none; }
.sg .note { color:#8A9097; font-size:.8rem; margin-top:1.4rem; }
.sg .draft { display:inline-block; font:700 .7rem Roboto, sans-serif; letter-spacing:.04em; background:#FFF3CD; color:#7A5B00; border-radius:999px; padding:.25rem .55rem; }
"""


def page(call, pts, today):
    from src import brand
    closes = datetime.date.fromisoformat(call["closes"]).strftime("%-d %B %Y") if call.get("closes") else None
    kind = "consultation" if call["kind"] == "consultation" else "call for evidence"
    body = (brand.header("Supporter guide · draft", e(call["title"])) + '<div class="sg">'
            '<p><span class="draft">DRAFT FOR THE CAMPAIGN TEAM: CHECK BEFORE USE</span></p>'
            '<p class="lead">{who} has opened a {kind}{closes}. Anyone can respond, and every response is read. '
            'Here are three points you can make. Please put them in your own words: personal, thoughtful '
            'responses carry the most weight, and identical ones may be counted as one.</p>'.format(
                who=e(call.get("body") or "The Government"), kind=e(kind),
                closes=", open until {0}".format(e(closes)) if closes else "")
            + '<div class="box"><h2 style="margin:.1rem 0 .4rem;font:900 1.1rem Roboto,sans-serif">Three points to make</h2><ol>' +
            "".join("<li>{0}</li>".format(e(p)) for p in pts) + '</ol></div>'
            '<div class="box"><h2 style="margin:.1rem 0 .4rem;font:900 1.1rem Roboto,sans-serif">How to respond</h2><ol>'
            '<li>Open the {kind} with the button below and read the questions.</li>'
            '<li>Answer the questions that matter to you; you do not have to answer them all.</li>'
            '<li>Say who you are (a parent, a teacher, a patient, a carer) if it helps your answer.</li>'
            '<li>Be courteous and specific. Submit before {deadline}.</li></ol>'
            '<p><a class="go" href="{url}" target="_blank" rel="noopener">Respond to the {kind} ↗</a></p></div>'
            '<p class="note">Drawn on {today} from CitizenGO UK\'s drafted response (src/response_drafts). The points are '
            'drafts: check them against the {kind} before they go into any email or post. Nothing here is sent.</p>'
            '</div>').format(kind=e(kind), deadline=e(closes or "it closes"), url=e(call["url"]), today=e(today.isoformat()))
    doc = ("<!doctype html><html lang=\"en-GB\"><head><meta charset=\"utf-8\">"
           "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>Supporter guide: " + e(call["title"]) +
           " · CitizenGO staff</title><link href=\"https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&display=swap\" "
           "rel=\"stylesheet\"><style>body{font-family:Roboto,-apple-system,'Segoe UI',sans-serif;color:#20242a;margin:0}"
           "/*__BRAND_CSS__*/" + CSS + "</style></head><body>" + body + "</body></html>")
    return brand.inject(doc)


def build(site_dir, conn, today=None, announce=True, marker_dir=None):
    """Write a guide for every open call with a drafted response; returns [(call, rel path)]."""
    from src import home_page, response_drafts as rd, today_feed
    today = today or datetime.date.today()
    if not _has(conn, "response_drafts"):
        return []
    drafts = {k: (d, st) for k, d, st in conn.execute(
        "SELECT key, draft, status FROM response_drafts WHERE status NOT IN ('skipped', 'rejected')")}
    guides = {k: g for k, g in conn.execute("SELECT key, guide FROM response_guides")} if _has(conn, "response_guides") else {}
    out_dir = os.path.join(site_dir, "consultations", "guide")
    marker_dir = marker_dir or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "guides")
    made = []
    for call in rd.open_calls(conn, today):
        got = drafts.get(call["key"])
        if not got:
            continue
        pts = points(got[0], guides.get(call["key"]))
        if not pts:
            continue
        os.makedirs(out_dir, exist_ok=True)
        name = file_name(call["key"])
        rel = "consultations/guide/" + name
        with open(os.path.join(out_dir, name), "w", encoding="utf-8") as handle:
            handle.write(home_page.wrap(page(call, pts, today), rel))
        made.append((call, rel))
        marker = os.path.join(marker_dir, name[:-5] + ".announced")
        if announce and not os.path.exists(marker):
            os.makedirs(marker_dir, exist_ok=True)
            today_feed.add("*Supporter guide ready* (draft): {0}, closes {1}. {2}/{3}".format(
                call["title"], call["closes"] or "with no deadline given", SITE, rel), source="supporter_guides")
            with open(marker, "w", encoding="utf-8") as handle:
                handle.write(today.isoformat() + "\n")
    return made


def list_html(made):
    """The consultations page's section listing the guides."""
    if not made:
        return ""
    return ('<section style="margin-top:1.4rem"><h2 style="font:900 1.1rem Roboto,sans-serif">Supporter guides (drafts)</h2>'
            '<p class="cs-s">Three points supporters can make in their own words, from our drafted responses. For the campaign '
            'team to check and use; nothing is sent.</p><ul>' +
            "".join('<li><a href="/{0}">{1}</a> <span class="cs-s">closes {2}</span></li>'.format(
                e(rel), e(c["title"]), e(c["closes"] or "no deadline given")) for c, rel in made) + "</ul></section>")
