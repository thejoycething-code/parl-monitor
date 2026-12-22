"""The site's Index (Christopher, 25 October 2026, option I2): every page on
the monitor with a line on what it is for, linked from the foot of the sidebar
(S2) in place of "Everything we track" in the menu. Tracked items are found by
search, the Calendar and the pages themselves; their item pages stay.

    write(site_dir) -> path of site_dir/site-index.html
"""

from __future__ import annotations

import html
import os

PAGES = (
    ("Home", "/", "What's on this week and what changed, rebuilt every weekday morning."),
    ("Calendar", "/tracker/#calendar", "Every dated item: sittings, Bill stages, deadlines, petition debates; four parliaments."),
    ("Politician Profiles", "/politicians.html", "Every MP, peer, MSP, MS and MLA: card, votes, debates, questions, biography."),
    ("Constituencies & Councils", "/constituencies.html", "Every seat and council on one map: MPs, MSPs, MSs, MLAs and councillors, results history and local elections; search by postcode."),
    ("Elections", "/elections.html", "Elections coming up, recent results, and the councils voting next May."),
    ("5CA", "/5ca.html", "Where each member stands, issue by issue, in five columns."),
    ("Petitions", "/petitions.html", "E-petitions on our issues at Westminster, the Senedd and Holyrood."),
    ("Questions and answers", "/questions.html", "Written questions on our issues and what the answers revealed."),
    ("Vote briefs", "/vote-briefs.html", "One brief per division on our issues, with how members voted."),
    ("Debate packs", "/debate-packs.html", "Video, transcript, quotes and quote cards for every key debate."),
    ("Bills", "/bills.html", "Every bill we track, its stage, our amendments and what comes next; Acts and the regulations made under them."),
    ("Committees", "/committees.html", "Committee inquiries, evidence sessions, witnesses and reports on our issues, in all five legislatures."),
    ("Sitting alerts", "/alerts.html", "James Bot's top three after each committee or council sitting, and every UK council moment on our issues."),
    ("Consultations", "/consultations.html", "Open consultations and calls for evidence on our issues, closing soonest first."),
    ("Early day motions", "/edms.html", "Commons EDMs on our issues: who tabled them, who signed, how fast they grow."),
    ("Statements & publications", "/statements.html", "Ministerial statements and government publications on our issues, searchable."),
    ("Ministers & departments", "/ministers.html", "Who in government answers for each of our issues, across the UK and devolved governments."),
    ("Courts & judgments", "/courts.html", "Judgments and cases on our issues, with the courts' own summaries."),
    ("Sitting calendar", "/sittings.html", "When each legislature sits, months ahead: confirmed days, expected days and recesses."),
)
ALSO = (
    ("Prep sheets", "/debate-packs.html#coming", "Before each announced debate: what's at stake, who's likely to speak, our lines."),
    ("Country editions", None, "The other parliaments' editions: choose one from the country menu at the top of the sidebar."),
    ("Data health", "/coverage.html", "When each source last ran, what it could not read, and how much the store holds."),
    ("Photo credits", "/photo-credits.html", "Where the members' portraits come from, and their licences."),
)

CSS = """
.ix-h { font:900 .72rem Roboto, sans-serif; letter-spacing:.12em; text-transform:uppercase; color:#8A9097; margin:1.4rem 0 .6rem; }
.ix-g { display:grid; grid-template-columns:repeat(auto-fill, minmax(15rem, 1fr)); gap:.7rem; }
.ix-c { background:#fff; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; padding:.85rem 1rem; display:grid; gap:.25rem; text-decoration:none; color:#20242a; }
a.ix-c:hover { box-shadow:0 0 0 2px #4285f4; }
.ix-c b { font:900 1rem Roboto, sans-serif; color:#2F6FE0; } .ix-c span { font-size:.86rem; color:#5F6670; line-height:1.45; }
.ix-foot { color:#8A9097; font-size:.82rem; margin-top:1.2rem; max-width:44rem; }
"""


def render():
    from src import brand
    e = html.escape

    def cards(rows):
        return '<div class="ix-g">' + "".join(
            ('<a class="ix-c" href="{1}"><b>{0}</b><span>{2}</span></a>' if href else '<div class="ix-c"><b>{0}</b><span>{2}</span></div>').format(
                e(name), e(href or "", quote=True), e(line)) for name, href, line in rows) + '</div>'
    return ("<!doctype html><html lang=\"en-GB\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
            "<title>Index · CitizenGO staff</title><link href=\"https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&display=swap\" rel=\"stylesheet\">"
            "<style>body{font-family:Roboto,-apple-system,'Segoe UI',sans-serif;color:#20242a;margin:0}/*__BRAND_CSS__*/" + CSS + "</style></head><body>" +
            brand.header("Index", "Everything on the monitor") +
            '<div class="ix-h">The site</div>' + cards(PAGES) + '<div class="ix-h">Also on the site</div>' + cards(ALSO) +
            '<p class="ix-foot">Looking for a particular Bill, petition, question or debate? Use the search bar at the top of every page, or the '
            'Calendar for anything dated.</p></body></html>')


def write(site_dir):
    from src import brand, home_page
    path = os.path.join(site_dir, "site-index.html")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(brand.inject(render()), "site-index.html"))
    return path
