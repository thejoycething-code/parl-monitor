"""Country editions on the staff site, behind a switch that is off.

Christopher, 19 October 2026: the staff site (src/home_page.py, the
dashboard home; src/tracker_app.py, the tracker; the vote pages) was made
UK-only that morning (PR #245, "Tracker: UK edition only, no Slack
mentions"). He then asked for the country equivalents to be built but not
shown until he turns them on. This module is that: every country edition
gets the UK's three tracker pages, in the UK's layout, drawn by the UK's own
renderers, and none of it reaches the site until the switch says so.

THE SWITCH. The environment variable TRACKER_COUNTRIES:

  unset, "", "0", "off", "no", "false", "none"   off (the default)
  "all", "1", "on", "yes", "true"                every country edition
  "ca,de,ie"                                     those editions only

Off, nothing here writes a file and every hook returns what the UK site had
before this module existed, so the deployed site is byte for byte what it
was (tests/test_country_site.py proves it over every committed page). The
hooks are three, all in src/home_page.py and all no-ops while off:

  switcher_groups()  the sidebar's edition switcher: a country that is on
                     moves into "Full monitor" with a link to /<code>/;
  page_edition()     which edition's sidebar a page gets: /<code>/... and the
                     country's own vote and issue pages get the country's;
  build_all()        called by run_monday.py after the UK home page.

WHAT A COUNTRY EDITION GETS, under partner_site/<code>/:

  index.html       the dashboard home: the country's latest edition
                   (editions/<code>-monitor-<date>.md) drawn by
                   home_page.render, so the cards, the big dates timeline,
                   the calendar and the bills board are the UK's. The
                   fifteen countdown editions and Germany already carry the
                   UK's This week / Further afield tables (built from the
                   country countdown rows, src/country_countdown.py); for an
                   edition in the older layout (Canada, Ireland, the US,
                   Australia, the EU, Latin America) those two tables are
                   made here from the tracker's dated items and the
                   edition's own "Dates that matter", so the calendar is
                   never empty for want of a heading.
  edition.html     the edition itself (partner.redact, partner.to_html), as
                   the UK's /edition.html.
  tracker/         the tracker app (tracker_app.render and its feeds: the
                   calendar, RSS and CSV), fed from the country tables that
                   already exist: watched bills and their dated events
                   (country_votes.timelines, through the sidecar
                   data/tracker/country-timelines.json that
                   tools/make_country_votes.py writes, or live from the
                   store), the countdown rows (agenda, regional_agenda,
                   gov_docs consultations, petition deadlines:
                   country_countdown.timeline) and gov_docs publications.
                   Where none of those holds a country's bills, the edition's
                   own bills tables stand in, and the build says so. Since
                   20 October 2026 (ground_items) it also carries the items
                   the country's weekly edition is made from over the
                   tracker's six-month window: votes (one per bill or text),
                   bills new on our ground or moved, questions, debates,
                   petitions, court rulings. Without them a quiet week left
                   Australia's tracker 1 item and the EU's 3 over stores
                   full of their own items.

  the reference pages (20 October 2026, src/country_pages.py): issue pages,
                   petitions, questions and answers, the 5CA sheets, matrix
                   and Chamber per chamber, debate packs, the edition archive,
                   the member profiles (the EU's, since 21 October 2026:
                   profiles/eu/ under /eu/members/) and the search index's
                   rows for them, drawn by the UK's
                   renderers. The sidebar (edition()) links each only when the
                   country has it; the 5CA views get the UK's toolbar
                   (fca_bar). Written before the home and the tracker so their
                   sidebars link them.

The vote tracker is the country's existing page (partner_site/<cc>-votes.html,
tools/make_country_votes.py and the per-country tools): the country's sidebar
links it, and the switch gives it the country's sidebar. Its Bill timelines
link goes to the edition's own section of /bill-timelines.html
(timelines_page, 21 October 2026), which since that date holds Germany, the
US, Ireland, Australia, the EU and Argentina too.

REUSE, NOT COPIES. Pages are drawn by home_page.render and tracker_app.render
and then given the country's sidebar (home_page.sidebar with an edition) and
the country's paths (/tracker/ becomes /<code>/tracker/). The few strings
rewritten are checked by the tests, so a change to the UK template that
moves them fails loudly rather than drawing a country page with UK links.

No Slack mentions anywhere (removed from the site in #245), and nothing here
posts anything: it writes files under the site directory, and snapshots for
"what changed" under data/tracker/countries/<code>/. Read only on the store.
Migration (area 11) stays hidden, as in every country edition.
"""

from __future__ import annotations

import datetime
import glob
import hashlib
import html
import json
import os
import re
import sqlite3
import sys
import traceback

from src import brand

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDITIONS_DIR = os.path.join(ROOT, "editions")
SNAP_DIR = os.path.join(ROOT, "data", "tracker", "countries")
SWITCH = "TRACKER_COUNTRIES"
OFF = ("", "0", "off", "no", "false", "none")
ALL = ("all", "1", "on", "yes", "true")
WINDOW_DAYS = 183               # gov_docs publications: the tracker's window (tracker_app.WINDOW_DAYS)
HIDDEN = (11,)                  # migration, hidden in every country edition
BIG_MAX = 3                     # big dates a country home marks from its watched rows (rewindow)

# The Latin America edition covers the countries without an edition of their own.
LATAM = ("co", "cl", "pe", "ec", "bo", "uy", "gt", "pa", "hn", "sv", "do")

# The vote page each edition's sidebar links: the per-country pages the
# partner site already carries (19 October 2026). Argentina's page is built
# even with no vote on our ground (21 October 2026, country_votes.KEEP_EMPTY:
# it says what the Senate record holds), so its sidebar links it too.
VOTE_PAGES = {cc: "/{0}-votes.html".format(cc) for cc in (
    "ar", "at", "au", "be", "br", "ca", "ch", "de", "es", "eu", "fr", "hr", "hu", "ie", "it",
    "mx", "nl", "pl", "pt", "sk", "us")}
VOTE_PAGES["latam"] = "/votes-countries.html"
FIVECA_COUNTRIES = os.path.join(ROOT, "partner_site", "5ca-countries.html")
_FIVECA_ANCHORS = None
# The site the country pages are being built into or wrapped in: the
# sidebar links a country's reference pages (src/country_pages.py) only when
# they are there. build_all and tools/wrap_site.py point it at their site.
SITE_DIR = os.path.join(ROOT, "partner_site")


def use_site(site_dir):
    global SITE_DIR
    SITE_DIR = site_dir


_TIMELINE_ANCHORS = {}


def timelines_page(code):
    """The edition's section of /bill-timelines.html (the `<h2 id="<cc>">`
    tools/make_country_votes.py writes; 21 October 2026), the first of its
    countries' for Latin America, else the page's top."""
    path = os.path.join(SITE_DIR, "bill-timelines.html")
    if path not in _TIMELINE_ANCHORS:
        try:
            with open(path, encoding="utf-8") as handle:
                _TIMELINE_ANCHORS[path] = set(re.findall(r'<h2 id="([a-z]+)">', handle.read()))
        except OSError:
            _TIMELINE_ANCHORS[path] = set()
    have = _TIMELINE_ANCHORS[path]
    cc = next((c for c in members(code) if c in have), None)
    return "/bill-timelines.html" + ("#" + cc if cc else "")


def fiveca_page(code):
    """The country's 5CA tracker: its section of /5ca-countries.html (the
    `cc-<code>` anchor tools/make_country_5ca_web.py writes) where that page
    has one, else the page's top."""
    global _FIVECA_ANCHORS
    if _FIVECA_ANCHORS is None:
        try:
            with open(FIVECA_COUNTRIES, encoding="utf-8") as handle:
                _FIVECA_ANCHORS = set(re.findall(r'id="cc-([a-z]+)"', handle.read()))
        except OSError:
            _FIVECA_ANCHORS = set()
    return "/5ca-countries.html" + ("#cc-{0}".format(code) if code in _FIVECA_ANCHORS else "")


# ---------------------------------------------------------------- the switch

def codes():
    """Every country edition in the sidebar's switcher, in its order."""
    from src import home_page
    return tuple(code for _group, rows in home_page.COUNTRIES for code, _n, status, _h in rows
                 if status == "dev")


def selected(value=None):
    """The editions the switch turns on, in switcher order; () when off.
    `value` stands in for the environment variable (tests, the build tool)."""
    raw = os.environ.get(SWITCH, "") if value is None else value
    raw = (raw or "").strip().lower()
    if raw in OFF:
        return ()
    known = codes()
    if raw in ALL:
        return known
    asked = {c.strip() for c in re.split(r"[,\s]+", raw) if c.strip()}
    return tuple(c for c in known if c in asked)


def name_of(code):
    from src import home_page
    for _group, rows in home_page.COUNTRIES:
        for c, name, _s, _h in rows:
            if c == code:
                return name
    return code.upper()


def _has(code, rel):
    return os.path.exists(os.path.join(SITE_DIR, code, rel))


# ONE LISTING A FOLDER (29 November 2026, Chris: "Rebuild only the pages
# whose data changed"). Every wrapped page asked for its country's 5CA
# sheets, and each ask listed the country's folder: 24,872 listings, 46 of
# the profile step's 280 seconds. The answer is kept until the folder itself
# changes (its modification time moves whenever a file in it is added,
# removed or renamed), so a sheet written mid-build is still seen.
_SHEET_KEYS = {}


def _sheet_keys(code):
    """The <key>s of <site>/<code>/5ca-sheets-<key>.html, in listing order."""
    folder = os.path.join(SITE_DIR, code)
    try:
        stamp = os.stat(folder).st_mtime_ns
    except OSError:
        return []
    got = _SHEET_KEYS.get(folder)
    if got is None or got[0] != stamp:
        keys = [re.match(r"^5ca-sheets-(.+)\.html$", os.path.basename(p)).group(1)
                for p in glob.glob(os.path.join(folder, "5ca-sheets-*.html"))]
        got = _SHEET_KEYS[folder] = (stamp, keys)
    return list(got[1])


def fiveca_sheets_page(code):
    """The country's own 5CA sheets (src/country_pages.py), its lower
    chamber first, or None when it has none."""
    from src import country_pages
    keys = _sheet_keys(code)
    if not keys:
        return None
    order = lambda k: (country_pages.CHAMBER_ORDER.index(k.split("-")[-1])         # noqa: E731
                       if k.split("-")[-1] in country_pages.CHAMBER_ORDER else 99, k)
    return "/{0}/5ca-sheets-{1}.html".format(code, sorted(keys, key=order)[0])


def edition(code):
    """The sidebar's description of a country edition: {code, name, base, tools}.
    Tools are (icon, label, href, count key, soon), as home_page.TOOLS, in
    the UK's order, each only where the country has the page (20 October
    2026, src/country_pages.py): How did they vote, the 5CA tracker (its
    section of the all-countries page), the country's 5CA sheets and matrix,
    the edition, Issue pages, Petitions, Questions and answers, Vote
    briefs (22 October 2026, where data/briefs/ has the edition's), Member
    profiles (21 October 2026, where country_pages.PROFILE_PAGES draws them)
    and Debate packs. A country without packs of its own links the UK's, labelled as
    such (Christopher, 20 October 2026: "Fix the debate packs link so it is
    reachable from all parliamentary monitor pages")."""
    base = "/{0}/".format(code)
    sheets = fiveca_sheets_page(code)
    tracker = fiveca_page(code)
    tools = [("✓", "How did they vote?", VOTE_PAGES.get(code, "/votes-countries.html"), None, False)]
    if _has(code, "5ca.html"):
        # The UK's one "5CA" entry, opening the By issue page (Canada since
        # 22 October 2026, src/ca_5ca_issues.py); its toolbar reaches the
        # sheets, matrix and Chamber of each chamber.
        tools.append(("◐", "5CA", base + "5ca.html", None, False))
    else:
        if "#cc-" in tracker or not sheets:
            tools.append(("◐", "5CA tracker", tracker, None, False))
        if sheets:
            tools.append(("◐", "5CA sheets and matrix", sheets, None, False))
    # The UK's two groups in the UK's order (Christopher, 28 October 2026: "the
    # menu side bar doesn't follow the UK structure as it should"): Tools, then
    # Parliament & Government (home_page.GOVERNMENT), each page only where the
    # edition has it. The edition's own extras sit beside their UK neighbours.
    if _has(code, "politicians.html"):
        # The UK's Politician Profiles design (src/country_politicians.py,
        # 8 November 2026: Canada) replaces the old Markdown profiles' link.
        tools.insert(1, ("☺", "Politician Profiles", base + "politicians.html", None, False))
    elif _has(code, os.path.join("members", "index.html")):
        tools.insert(1, ("☺", "Member profiles", base + "members/index.html", None, False))
    if _has(code, "constituencies.html"):        # 28 October 2026 (src/ca_constituencies.py), after profiles as the UK's
        tools.insert(2 if tools[1][1] in ("Member profiles", "Politician Profiles") else 1, ("⌂", "Constituencies", base + "constituencies.html", None, False))
    if _has(code, "elections.html"):             # 28 October 2026 (src/country_elections_page.py): the UK's place, before 5CA
        at = next((i for i, t in enumerate(tools) if t[1].startswith("5CA")), len(tools))
        tools.insert(at, ("☑", "Elections", base + "elections.html", None, False))
    if _has(code, "petitions.html"):
        tools.append(("✎", "Petitions", base + "petitions.html", None, False))
    if _has(code, "questions.html"):
        tools.append(("?", "Questions and answers", base + "questions.html", None, False))
    if _has(code, "vote-briefs.html"):           # 22 October 2026 (src/vote_brief_pages.py)
        tools.append(("⚑", "Vote briefs", base + "vote-briefs.html", None, False))
    if _has(code, "debate-packs.html"):
        tools.append(("✦", "Debate packs", base + "debate-packs.html", None, False))
    else:
        tools.append(("✦", "Debate packs (UK)", "/debate-packs.html", None, False))
    tools += [("▤", "This week's edition", base + "edition.html", None, False),
              ("≣", "Votes in every country", "/votes-countries.html", None, False)]
    if tools[0][2] == "/votes-countries.html":         # Latin America, Argentina: no page of their own
        tools = [t for t in tools if t[1] != "Votes in every country"]
    government = []
    if _has(code, "bills.html"):                 # 28 October 2026 (src/country_bills_page.py)
        government.append(("§", "Bills", base + "bills.html", None, False))
    government.append(("⇢", "Bill timelines", timelines_page(code), None, False))
    if _has(code, "committees.html"):            # 28 October 2026 (src/country_committees_page.py)
        government.append(("▤", "Committees", base + "committees.html", None, False))
    if _has(code, "consultations.html"):         # 28 October 2026 (src/country_consultations_page.py)
        government.append(("✉", "Consultations", base + "consultations.html", None, False))
    if _has(code, "statements.html"):            # 28 October 2026 (src/country_statements_page.py)
        government.append(("❝", "Statements & publications", base + "statements.html", None, False))
    if _has(code, "ministers.html"):             # 28 October 2026 (src/country_ministers_page.py)
        government.append(("♔", "Ministers & departments", base + "ministers.html", None, False))
    if _has(code, "courts.html"):                # 28 October 2026 (src/country_courts_page.py)
        government.append(("⚖", "Courts & judgments", base + "courts.html", None, False))
    if _has(code, "sittings.html"):              # 28 October 2026 (src/country_sittings_page.py)
        government.append(("▥", "Sitting calendar", base + "sittings.html", None, False))
    # "today": the edition's key-debate-today feed is on the site (country_pages,
    # 21 October 2026), so its sidebar carries the UK's badge and This week box
    # (debate_packs.country_sidebar_script, 22 October 2026).
    # The sidebar footer's Data health goes to the edition's own page (28
    # October 2026, src/country_coverage_page.py) where it has one.
    return {"code": code, "name": name_of(code), "base": base, "tools": tuple(tools), "government": tuple(government),
            "today": _has(code, "debate-today.json"),
            "health": base + "coverage.html" if _has(code, "coverage.html") else None}


def _tool(ed, *labels):
    return next((t[2] for t in ed["tools"] + ed.get("government", ()) if t[1] in labels), None)


def country_active(ed, rest):
    """The sidebar link a page inside a country edition belongs under
    ('issue-abortion.html' -> its Issue pages link), or None."""
    if rest.endswith("edition.html") or rest.startswith("archive/"):
        return ed["base"] + "edition.html"
    if rest == "petitions.html":
        return _tool(ed, "Petitions")
    if rest == "bills.html" or rest.startswith("bills/"):
        return _tool(ed, "Bills")
    if rest == "constituencies.html" or rest.startswith("constituencies/"):
        return _tool(ed, "Constituencies")
    if rest == "consultations.html":
        return _tool(ed, "Consultations")
    if rest == "sittings.html":
        return _tool(ed, "Sitting calendar")
    if rest == "elections.html":
        return _tool(ed, "Elections")
    if rest == "courts.html":
        return _tool(ed, "Courts & judgments")
    if rest == "statements.html":
        return _tool(ed, "Statements & publications")
    if rest == "committees.html":
        return _tool(ed, "Committees")
    if rest == "ministers.html":
        return _tool(ed, "Ministers & departments")
    if rest == "questions.html":
        return _tool(ed, "Questions and answers")
    if rest.startswith("5ca-") or rest == "5ca.html":
        return _tool(ed, "5CA", "5CA sheets and matrix")
    if rest.startswith("debate-packs"):
        return _tool(ed, "Debate packs")
    if rest.startswith("vote-briefs"):
        return _tool(ed, "Vote briefs")
    if rest == "politicians.html" or rest.startswith("politicians/"):
        return _tool(ed, "Politician Profiles")
    if rest.startswith("members/"):
        return _tool(ed, "Politician Profiles", "Member profiles")
    return None


# ---------------------------------------------------------------- hooks (home_page)

def switcher_groups(groups, value=None):
    """The edition switcher's groups. Off: `groups` itself, untouched. On: the
    editions switched on join "Full monitor", each linking to /<code>/."""
    on = selected(value)
    if not on:
        return groups
    out = []
    for k, (title, rows) in enumerate(groups):
        keep = tuple(r for r in rows if r[0] not in on)
        if k == 0:
            keep = keep + tuple((code, name, "live", "/{0}/".format(code))
                                for _t, rs in groups for code, name, _s, _h in rs if code in on)
        if keep:
            out.append((title, keep))
    return tuple(out)


_VOTES_PAGE = re.compile(r"^([a-z]{2})-votes\.html$")


def page_edition(path, active=None, value=None):
    """(active link, edition or None) for a page at `path` on the site. Off,
    always (active, None): every page keeps the UK sidebar."""
    on = selected(value)
    if not on:
        return active, None
    path = (path or "").lstrip("/")
    head = path.split("/", 1)[0]
    if "/" in path and head in on:
        ed = edition(head)
        return country_active(ed, path.split("/", 1)[1]) or active, ed
    m = _VOTES_PAGE.match(path)
    if m:
        cc = m.group(1)
        if cc in on:
            return "/" + path, edition(cc)
        if cc in LATAM and "latam" in on:
            return active, edition("latam")
    return active, None


# The country 5CA views' toolbar (By issue · Matrix · Chamber, one segment
# per chamber): home_page.fca_bar's for the UK, drawn the same way.
_FCA_COUNTRY = re.compile(r"^([a-z]+)/5ca-(sheets|matrix|chamber)-([a-z-]+)\.html$")
_FCA_ISSUES = re.compile(r"^([a-z]+)/5ca\.html$")       # a country's By issue page (Canada: src/ca_5ca_issues.py)
FCA_VIEW_NAMES = (("sheets", "By issue", "▥"), ("matrix", "Matrix", "▦"), ("chamber", "Chamber", "◠"))


def fca_bar(page, path):
    """A country 5CA page's toolbar, replacing any earlier one; every other
    page (the UK's among them) is returned as it is."""
    m = _FCA_COUNTRY.match(path or "")
    issues = _FCA_ISSUES.match(path or "")
    if issues and issues.group(1) in selected() and '<div class="cgo-main">' in page:
        m = issues
    elif not m or m.group(1) not in selected() or '<div class="cgo-main">' not in page:
        return page
    from src import country_pages, home_page
    code, view, key = m.groups() if m is not issues else (issues.group(1), "issues", None)
    by_issue = os.path.exists(os.path.join(SITE_DIR, code, "5ca.html")) or view == "issues"
    keys = sorted(set(_sheet_keys(code)) | ({key} if key else set()),
                  key=lambda k: (country_pages.CHAMBER_ORDER.index(k.split("-")[-1])
                                 if k.split("-")[-1] in country_pages.CHAMBER_ORDER else 99, k))
    first = key or (keys[0] if keys else None)

    def href(v):
        if v == "sheets" and by_issue:          # By issue: the one page, on this chamber
            return "/{0}/5ca.html".format(code) + ("?chamber={0}".format(key) if key else "")
        return "/{0}/5ca-{1}-{2}.html".format(code, v, first)

    current = "sheets" if view == "issues" else view
    tab = lambda v, label, icon: '<a href="{0}" class="{1}">{2} {3}</a>'.format(   # noqa: E731
        href(v), "on" if v == current else "", icon, label)
    # The chamber segment: on the By issue page the page's own Chamber row does it.
    seg = "" if view == "issues" else "".join('<a href="/{0}/5ca-{1}-{2}.html" class="{3}">{4}</a>'.format(
        code, view, k, "on" if k == key else "", html.escape(country_pages.CHAMBER_NAMES.get(k.split("-")[-1], k)))
        for k in keys)
    bar = ('<!--fca-bar--><style>{0}</style><div class="fca-bar" role="navigation" aria-label="5CA views">'
           '<span class="t">5CA</span><div class="tabs">{1}</div>{2}</div><!--/fca-bar-->').format(
               home_page.FCA_CSS, "".join(tab(*v) for v in FCA_VIEW_NAMES),
               '<div class="seg">{0}</div>'.format(seg) if seg else "")
    page = home_page._FCA_BAR.sub("", page)
    return page.replace('<div class="cgo-main">', '<div class="cgo-main">' + bar, 1)


# ---------------------------------------------------------------- the edition

def latest_edition(code, directory=None):
    """(date, markdown) of the country's latest real edition, or (None, None).
    Samples (SAMPLE EDITION) are left out, as country_edition.editions does."""
    directory = directory or EDITIONS_DIR
    best = None
    for f in sorted(glob.glob(os.path.join(directory, "{0}-monitor-*.md".format(code)))):
        m = re.search(r"-monitor-(\d{4}-\d{2}-\d{2})\.md$", f)
        if not m:
            continue
        with open(f, encoding="utf-8") as handle:
            text = handle.read()
        if "SAMPLE EDITION" in text[:3000]:
            continue
        best = (m.group(1), text)
    return best or (None, None)


_SLACK = re.compile(r"\s*[^.;>\s][^.;>]*\bslack\b[^.;]*[.;]?", re.I)


def no_slack(markdown):
    """The edition without its sentences about Slack: the site never mentions
    it (removed in #245). The EU edition's notice says "no Slack", for one."""
    out = []
    for line in (markdown or "").splitlines():
        if re.search(r"\bslack\b", line, re.I):
            line = re.sub(r"^(>?)\s+", r"\1 " if line.startswith(">") else "", _SLACK.sub("", line)).rstrip()
            if not line.strip(" >*_-"):
                continue
        out.append(line)
    return "\n".join(out) + ("\n" if (markdown or "").endswith("\n") else "")


def _long_day(iso):
    d = datetime.date.fromisoformat(iso)
    return "{0} {1} {2}".format(d.strftime("%A"), d.day, d.strftime("%B %Y"))


def _row_day(iso):
    d = datetime.date.fromisoformat(iso)
    return "{0} {1} {2}".format(d.strftime("%a"), d.day, d.strftime("%b"))


def _cell(text):
    return (text or "").replace("|", "/").replace("\n", " ").strip()


def doc_for(markdown, edition_date, items, today):
    """The parsed edition (home_page.parse), made ready for home_page.render:
    its date (a country edition's header is not the UK's), its header lines
    as a card, and This week / Further afield tables when it has none."""
    from src import country_countdown as ccd, home_page
    lines = (markdown or "").splitlines()
    cut = next((k for k, line in enumerate(lines) if line.startswith("## ")), len(lines))
    head, keep = [], [line for line in lines[:cut] if line.startswith(("# ", "*Sitting this week:*"))]
    for line in lines[1:cut]:                         # a country header is not the UK's: shown as a card
        line = line.strip()
        if not line or line.startswith("*Sitting this week:*"):
            continue
        if line.startswith("###"):
            line = "**{0}**".format(line.lstrip("# ").strip())
        head.append(line.lstrip("> ").strip().strip("_") if line.startswith((">", "_")) else line)
    doc = home_page.parse("\n".join(keep + lines[cut:]))
    if not doc.get("date") and edition_date:
        doc["date"] = _long_day(edition_date)
    if head:
        doc["sections"].insert(0, {"level": 2, "name": "About this edition", "intro": [], "tables": [],
                                   "items": [], "quotes": [], "paras": head})
    for sec in doc["sections"]:                       # the older layouts' "Coverage" is the UK's notes
        if sec["name"].lower() == "coverage":
            sec["name"] = "Coverage notes"
    # The older layouts' "Live bills" is the UK's bills board.
    if not any(s["name"].lower().startswith(("bills we track", "active bills board")) for s in doc["sections"]):
        live = next((s for s in doc["sections"] if s["name"].lower().startswith("live bills") and s["tables"]), None)
        if live is not None:
            live["name"] = "Bills we track" + live["name"][len("Live bills"):]
    names = [s["name"].lower() for s in doc["sections"]]
    if any(n.startswith(("this week", "further afield")) for n in names):
        return doc
    start = today if isinstance(today, datetime.date) else datetime.date.fromisoformat(today)
    _ws, we, fs, he = ccd.windows(start.isoformat())
    rows = []
    for it in items:
        if it.get("next") and start.isoformat() <= it["next"] <= he.isoformat():
            what = "[{0}]({1})".format(_cell(it["title"]), it["url"]) if it.get("url") else _cell(it["title"])
            if it["type"] == "bill" and it.get("next_label"):         # the bill's coming event
                what += ", " + _cell(it["next_label"])
            if it.get("why"):                                          # the UK row's italic note
                what += " *{0}*".format(_cell(it["why"]).replace("*", ""))
            rows.append((it["next"], (it.get("where") or it.get("country") or "").upper(), what,
                         " · ".join(a.lower() for a in it.get("areas") or [])))
    for sec in doc["sections"]:                       # "Dates that matter": **YYYY-MM-DD** bullets
        if sec["name"].lower().startswith("dates that matter"):
            for line in sec["items"]:
                m = re.match(r"^\*\*(\d{4}-\d{2}-\d{2})\*\*[^:]*:\s*(.*)$", line)
                if m and start.isoformat() <= m.group(1) <= he.isoformat():
                    rows.append((m.group(1), "DATE", _cell(re.split(r"(?<=[.])\s", m.group(2))[0]), ""))
    rows = sorted(set(rows))
    at = 1 if head else 0
    for label, lo, hi in (("This week · {0}".format(ccd.cd.span_label(start, we)), start, we),
                          ("Further afield · {0}".format(ccd.cd.span_label(fs, he, long=True)), fs, he)):
        mine = [r for r in rows if lo.isoformat() <= r[0] <= hi.isoformat()]
        sec = {"level": 2, "name": label, "intro": [], "items": [], "quotes": [], "tables": [],
               "paras": [] if mine else ["*Nothing dated on our issues in this window.*"]}
        if mine:
            sec["tables"].append({"head": ["When", "Where", "What", "Issue"],
                                  "rows": [[_row_day(r[0]), r[1], r[2], r[3]] for r in mine]})
        doc["sections"].insert(at, sec)
        at += 1
    return doc


def home_week(today):
    """The Monday of the week a country home shows: this week's, as the UK
    home's ("Mon 19 to Sun 25 October"); on a Saturday or Sunday the coming
    week's, which is what the weekend's editions are about."""
    today = today if isinstance(today, datetime.date) else datetime.date.fromisoformat(str(today))
    monday = today - datetime.timedelta(days=today.weekday())
    return monday + datetime.timedelta(days=7) if today.weekday() >= 5 else monday


def rewindow(doc, today):
    """The edition's This week and Further afield, re-cut to the UK home's
    week (22 October 2026). A countdown edition's This week runs from the
    edition day to the Sunday of the COMING week (country_countdown.windows),
    right for the edition but not for a home rebuilt midweek: on Wednesday 21
    October Canada's home read "Wed 21 October to Sun 1 November" and listed
    next week's sittings as this week's. Rows before the Monday are dropped
    (they are past); rows after the Sunday join Further afield. A home with
    no Big dates of its own (country_home adds the judge-scored ones when the
    country has a countdown) marks up to BIG_MAX of this week's WATCHED rows
    (the row's note says "Watched: ...", config/<cc>_watchlist.yaml) as big
    dates, as the UK home marks its own. The doc is changed in place and
    returned; a doc without dated When/Where/What tables is left alone."""
    from src import countdown as cd, home_page
    secs = [s for s in doc["sections"] if s["name"].lower().startswith(("this week", "further afield"))]
    tables = [s["tables"][0] for s in secs if s["tables"]]
    if not secs or any([h.lower() for h in t["head"][:3]] != ["when", "where", "what"] for t in tables):
        return doc
    monday = home_week(today)
    ws, we, fs, he = cd.windows(monday.isoformat())
    origin = home_page.edition_day(doc.get("date")) or monday
    head = tables[0]["head"] if tables else ["When", "Where", "What", "Issue"]
    rows = []
    for t in tables:
        for r in t["rows"]:
            when = home_page.strip_md(r[0]).replace("· BIG DATE", "").strip()
            day = home_page._when_date(when, min(origin, ws))
            if day is None:
                return doc                    # an undated row: keep the edition's own cut
            rows.append((day, r))
    rows.sort(key=lambda x: x[0])
    this = [r for d, r in rows if ws <= d <= we]
    later = [r for d, r in rows if d > we]
    if not any(s["name"].lower().startswith("big dates") for s in doc["sections"]):
        big = [r for r in this if "*Watched" in r[2] and "BIG DATE" not in r[0]][:BIG_MAX]
        if big:
            quotes = []
            for r in big:
                r[0] = r[0] + " · BIG DATE"
                d = home_page._when_date(home_page.strip_md(r[0]).replace("· BIG DATE", "").strip(), ws)
                note = re.search(r"\s\*Watched:\s*([^*]+)\*\s*$", r[2])
                quotes.append(["BIG DATE · **{0}** · {1}{2}".format(
                    "{0} {1} {2}".format(d.strftime("%A"), d.day, d.strftime("%B")), home_page.strip_md(r[1]),
                    " · " + home_page.strip_md(r[3]) if len(r) > 3 and r[3] else ""),
                    re.sub(r"\s\*[^*]+\*\s*$", "", r[2]).strip()] +
                    (["*Why it matters:* Watched: {0}".format(note.group(1).strip())] if note else []))
            at = doc["sections"].index(secs[0])
            doc["sections"].insert(at, {"level": 2, "name": "Big dates", "intro": [], "items": [],
                                        "tables": [], "paras": [], "quotes": quotes})
    for sec, label, mine in ((secs[0], "This week · " + cd.span_label(ws, we), this),
                             (secs[-1] if len(secs) > 1 else None,
                              "Further afield · " + cd.span_label(fs, he, long=True), later)):
        if sec is None:
            continue
        sec["name"] = label
        sec["tables"] = [{"head": head, "rows": mine}] if mine else []
        sec["paras"] = [] if mine else ["*Nothing dated on our issues in this window.*"]
        sec["intro"] = []
    doc["date"] = _long_day(ws.isoformat())
    return doc


# ---------------------------------------------------------------- tracker items

def _key(*parts):
    return hashlib.sha1("|".join(str(p or "") for p in parts).encode("utf-8")).hexdigest()[:10]


def _labels(areas, labels):
    return [labels.get(a, str(a)) for a in areas if isinstance(a, int) and a not in HIDDEN]


def members(code):
    return LATAM if code == "latam" else (code,)


def _cc_name(cc):
    try:
        from src import member_profiles as mp
        return mp.country_name(cc)
    except Exception:                                       # noqa: BLE001
        return name_of(cc)


def bill_items(conn, code, today, labels, sidecar, gaps):
    """Watched bills with their dated events: the sidecar, else the store."""
    from src import tracker_app
    return tracker_app.country_items(bill_timelines(conn, code, today, sidecar, gaps), today, labels)


def bill_timelines(conn, code, today, sidecar, gaps):
    """[(cc, name, bills)] for the edition: each member's timelines from the
    sidecar, else the store. Shared by the tracker and the Bills pages."""
    per = []
    for cc in members(code):
        if cc in sidecar:
            name, bills = sidecar[cc]
            per.append((cc, name, bills))
            continue
        if conn is None:
            continue
        try:
            from src import country_votes as cv
            bills = cv.timelines(conn, cc, today.isoformat())
            conn.row_factory = sqlite3.Row
            if bills:
                per.append((cc, _cc_name(cc), bills))
        except Exception:                                   # noqa: BLE001
            conn.row_factory = sqlite3.Row
            gaps.append("{0}: watched bills not read from the store ({1})".format(cc, traceback.format_exc(limit=1).strip().splitlines()[-1]))
    return per


def countdown_items(conn, code, today, labels, gaps):
    """The country countdown rows (src/country_countdown.timeline), as items."""
    from src import country_countdown as ccd, country_edition as ce
    out = []
    t = today.isoformat()
    for cc in members(code):
        if conn is None or not os.path.exists(os.path.join(ROOT, "src", "editions", "{0}.py".format(cc))):
            continue
        try:
            country = ce.adapter(cc)
            wl = ce.watchlist_of(country)
            rows = ccd.timeline(conn, country, t, wl)
        except Exception:                                   # noqa: BLE001
            gaps.append("{0}: countdown rows not read ({1})".format(cc, traceback.format_exc(limit=1).strip().splitlines()[-1]))
            continue
        finally:
            conn.row_factory = sqlite3.Row
        name = country.name
        for r in rows:
            it = r.item or {}
            detail = r.detail or ""
            kind = "pet" if it.get("petition_id") and "consultation" not in detail else \
                ("consult" if "consultation" in detail else "event")
            where = (r.where or "").title()
            out.append({
                "id": "{0}-row-{1}".format(cc, _key(r.date, r.where, r.title)), "type": kind, "cc": cc,
                "country": name, "title": r.title, "url": r.url, "areas": _labels(r.areas, labels),
                "why": r.note, "where": where, "stage": detail.capitalize() if detail else "",
                "next": r.date if r.date and r.date >= t else None,
                "next_label": ("Closes" if r.kind == "deadline" or "closes" in detail else
                               "Big date" if r.big else "Date") if r.date else (r.when_text or "Pending"),
                "date": r.date, "keys": [str(k) for k in r.keys or []],
                "facts": [["Where", where], ["What", detail], ["When", r.when], ["Context", r.context]],
                "timeline": [], "events": [], "callouts": [],
                "links": [{"text": "Source", "url": r.url}] if r.url else []})
    return out


def publication_items(conn, code, today, labels):
    """gov_docs on our ground from the tracker's window: publications as
    statements, consultations with their closing date."""
    if conn is None:
        return []
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='gov_docs'").fetchone():
        return []
    have = {r[1] for r in conn.execute("PRAGMA table_info(gov_docs)")}
    cols = ("doc_id", "cc", "title", "doc_type", "body", "published", "closing_date", "url", "areas")
    sel = ", ".join(c if c in have else "NULL AS {0}".format(c) for c in cols)
    ccs = members(code)
    since = (today - datetime.timedelta(days=WINDOW_DAYS)).isoformat()
    t = today.isoformat()
    out = []
    for r in conn.execute("SELECT {0} FROM gov_docs WHERE cc IN ({1}) AND substr(published,1,10) >= ?".format(
            sel, ",".join("?" * len(ccs))), ccs + (since,)):
        doc_id, cc, title, doc_type, body, published, closing, url, areas = r
        nums = [int(x) for x in re.findall(r"\d+", areas or "")]
        shown = _labels(nums, labels)
        if not shown:
            continue
        consult = "consult" in (doc_type or "").lower()
        closing = (closing or "")[:10] or None
        out.append({
            "id": "{0}-doc-{1}".format(cc, _key(doc_id, url)), "type": "consult" if consult else "statement",
            "cc": cc, "country": _cc_name(cc), "title": (title or "").strip() or "(no title published)",
            "url": url, "areas": shown, "why": None, "where": (body or "Government").strip(),
            "stage": ("Open" if (closing or "") >= t else "Closed {0}".format(closing)) if consult and closing
            else (doc_type or "publication").replace("_", " ").capitalize(),
            "next": closing if consult and closing and closing >= t else None,
            "next_label": "Closes" if consult else "Published",
            "date": (published or "")[:10] or None, "keys": [],
            "facts": [["Published by", body], ["Type", (doc_type or "").replace("_", " ")],
                      ["Published", (published or "")[:10]], ["Closes", closing]],
            "timeline": [], "events": [], "callouts": [],
            "links": [{"text": "Document", "url": url}] if url else []})
    return out


# The edition's own items on our ground, over the tracker's window (20 October
# 2026). Until then a country tracker held only its watched bills, its
# countdown rows and its government publications, while the UK's holds every
# live bill on our ground and every vote, question, statement and debate its
# filters kept in the last six months (tracker_app.collect). A country with a
# short watchlist and no agenda row this week drew a near-empty tracker over a
# store full of its own items: Australia 1 item (its edition: 3 divisions, 21
# debates, 16 bills before Parliament on our ground), the EU 3 (its edition:
# 10 plenary votes on our ground in 60 days), Slovakia 1 (128 prints and 881
# votes on our ground in the store). These are the items the country's weekly
# edition is made from (country_edition.gather, or latam.country_items for a
# Latin American country without an adapter), with the edition's own noise
# filters, mutes and session-judge cuts, over WINDOW_DAYS: what an edition
# would have shown in any week of the window.
GROUND_TYPE = {
    "new": "bill", "moved": "bill", "law": "bill", "updated": "bill",
    "vote": "vote", "report": "report", "ruling": "judgment", "petition": "pet",
    "question": "pq", "answer": "pq", "pedido": "pq", "speech": "event",
    "press": "statement", "gazette": "statement", "news": "statement", "regional": "statement",
}                                   # "agenda" is left out: the countdown rows carry the agenda
GROUND_STAGE = {"new": "New on our ground", "moved": "Stage move", "law": "Law",
                "updated": "Updated on the register"}
# An EU plenary vote is one division per amendment, paragraph or recital,
# titled "<text> - <reference> - <paragraph>", "<text> - Recital E" or just
# "<text>": the text, before the first " - ", is the group. Elsewhere a vote
# groups by the edition's own group, else the bill it is on (watch_key).
VOTE_TITLE_SPLIT = {"eu": " - "}


def _vote_group(it):
    if it.get("group"):
        return str(it["group"]), it.get("group_title") or it["title"]
    if it.get("watch_key"):
        return "w:" + str(it["watch_key"]), None
    sep = VOTE_TITLE_SPLIT.get(it.get("cc"))
    if sep and sep in (it.get("title") or ""):
        base = it["title"].split(sep, 1)[0].strip()
        return "t:" + base, base
    if sep:
        return "t:" + (it.get("title") or "").strip(), it.get("title")
    return "k:" + str(it["key"]), None


def _ground_raw(conn, cc, since, until):
    from src import country_edition as ce, latam
    if os.path.exists(os.path.join(ROOT, "src", "editions", "{0}.py".format(cc))):
        return ce.gather(conn, ce.adapter(cc), since, until)
    return latam.country_items(conn, cc, since, until, ledger={"moves": []})


def _gathered_cc(conn, cc, today, gaps, cache=None):
    """One country's items in the tracker's window, as its edition gathers
    them; None (and a gap) when they cannot be read. `cache` keeps them for
    the reference pages (src/country_pages.py), which read the same items."""
    since = (today - datetime.timedelta(days=WINDOW_DAYS)).isoformat()
    t = today.isoformat()
    if cache is not None and (cc, since, t) in cache:
        return cache[(cc, since, t)]
    try:
        got = _ground_raw(conn, cc, since, t)
    except Exception:                                       # noqa: BLE001
        gaps.append("{0}: the edition's items not read ({1})".format(
            cc, traceback.format_exc(limit=1).strip().splitlines()[-1]))
        got = None
    finally:
        conn.row_factory = sqlite3.Row
    if cache is not None and got is not None:
        cache[(cc, since, t)] = got
    return got


def gathered(conn, code, today, gaps, cache=None):
    """Every country of the edition's items in the tracker's window."""
    if conn is None:
        return []
    out = []
    for cc in members(code):
        out += _gathered_cc(conn, cc, today, gaps, cache) or []
    return out


def ground_items(conn, code, today, labels, gaps, cache=None):
    """The edition's items on our ground in the tracker's window, as tracker
    items: a bill once (its latest move), the votes on one bill or text as
    one item with each vote an event, every other kind as it is."""
    if conn is None:
        return []
    from src import country_edition as ce
    out = []
    for cc in members(code):
        got = _gathered_cc(conn, cc, today, gaps, cache)
        if got is None:
            continue
        name = _cc_name(cc)
        votes = {}
        for it in sorted(got, key=lambda i: (i.get("date") or "", str(i.get("key"))), reverse=True):
            kind = GROUND_TYPE.get(it.get("kind"))
            shown = _labels(it.get("areas") or [], labels)
            if kind is None or not shown:
                continue
            if kind == "vote":
                gk, gtitle = _vote_group(it)
                votes.setdefault(gk, (gtitle, []))[1].append((it, shown))
                continue
            key = str(it.get("key") or "")
            lines = [ln for ln in it.get("lines") or [] if ln]
            stage = GROUND_STAGE.get(it["kind"]) or ce.KIND_NAMES.get(it["kind"], (it["kind"],))[0].capitalize()
            ident = ("{0}-{1}".format(cc, re.sub(r"[^A-Za-z0-9_-]+", "-", key))[:80] if kind == "bill"
                     else "{0}-{1}-{2}".format(cc, it["kind"], _key(key, it.get("date"))))
            out.append({
                "id": ident, "type": kind, "cc": cc, "country": name, "ground": True,
                "title": ce.clean(it.get("title")) or key or "(no title published)", "url": it.get("url"),
                "areas": shown, "why": it.get("takeaway") or (lines[0] if lines else None),
                "where": name, "stage": ce.clean(it.get("status")) or stage,
                "next": None, "next_label": "Last activity" if kind == "bill" else "Dated",
                "date": it.get("date"), "keys": [key] + [str(k) for k in it.get("refs") or []],
                "facts": [["Reference", key], ["What", stage], ["Date", it.get("date")],
                          ["Watched", "yes" if it.get("watched") else None]],
                "timeline": [], "events": [], "callouts": [],
                "links": [{"text": "Source", "url": it["url"]}] if it.get("url") else []})
        for gk, (gtitle, rows) in votes.items():
            it, shown = rows[0]                                  # the latest vote
            areas = []
            for _i, sh in rows:
                areas += [a for a in sh if a not in areas]
            tally = next((ln for ln in it.get("lines") or [] if ln.startswith("Tally")), None)
            title = ce.clean(gtitle or it.get("title")) or "(vote title not published)"
            out.append({
                "id": "{0}-vote-{1}".format(cc, _key(gk)), "type": "vote", "cc": cc, "country": name,
                "title": title, "url": it.get("url"), "areas": areas,
                "why": it.get("takeaway") or (it["meaning"].get("yes") if isinstance(it.get("meaning"), dict) else None),
                "where": name, "stage": "{0} vote(s) on our ground".format(len(rows)) if len(rows) > 1 else (tally or "Recorded vote"),
                "next": None, "next_label": "Voted", "date": it.get("date"),
                "keys": [str(k) for k in {it.get("watch_key"), *(it.get("refs") or [])} - {None}],
                "facts": [["Votes in the window", str(len(rows))], ["Latest", it.get("date")], ["Tally", tally]],
                "timeline": [], "callouts": [],
                "events": [{"date": i.get("date"), "kind": "vote",
                            "text": ce.clip("{0}{1}".format(i.get("title") or "", "; " + next(
                                (ln for ln in i.get("lines") or [] if ln.startswith("Tally")), "")
                                if i.get("lines") else ""), 200), "link": i.get("url")}
                           for i, _s in sorted(rows, key=lambda r: r[0].get("date") or "")],
                "links": [{"text": "Source", "url": it["url"]}] if it.get("url") else []})
    return out


# The edition tables that are a bills board (first column "Bill" or
# "Dossier"). The older layouts name theirs differently (20 October 2026):
# Australia's "Before Parliament" and "Enacted this Parliament", the US's
# "Live beyond committee", "Most-backed in committee" and "Enacted this
# Congress". Until then the tracker read only "New bills" and "Bills that
# moved" from them, so a quiet week left Australia's tracker one bill while
# its edition listed 16 before Parliament on our ground.
EDITION_BOARDS = ("live bills", "bills that moved", "new bills", "bills we track",
                  "active bills board", "dossier board", "before parliament", "enacted this",
                  "live beyond committee", "most-backed in committee")
SCORE_MARK = re.compile(r"^\[\d\]\s*")          # the older layouts' "**[2]**" score before a bill


def edition_bill_items(doc, code, labels_by_name):
    """The edition's own bills tables, when no store table holds the
    country's bills (the older layouts: "Live bills", "Bills that moved")."""
    from src import home_page
    out, seen = [], set()
    for sec in doc["sections"]:
        low = sec["name"].lower()
        if not low.startswith(EDITION_BOARDS):
            continue
        for t in sec["tables"]:
            hi = [h.lower() for h in t["head"]]
            if not hi or not any(w in hi[0] for w in ("bill", "dossier")):
                continue
            col = lambda *names: next((hi.index(n) for n in names if n in hi), None)  # noqa: E731
            s, a, w, nx = col("stage"), col("areas", "issue"), col("where"), col("next")
            for r in t["rows"]:
                title = SCORE_MARK.sub("", home_page.strip_md(r[0]))
                link = re.search(r"\]\((https?://[^)\s]+)\)", r[0])
                if not title or title in seen:
                    continue
                seen.add(title)
                stage = home_page.strip_md(r[s]) if s is not None and s < len(r) else ""
                areas = [x.strip() for x in re.split(r"[·,;]", home_page.strip_md(r[a]))] if a is not None and a < len(r) else []
                areas = [labels_by_name.get(x.lower(), x[:1].upper() + x[1:]) for x in areas if x and x != "-"]
                nxt = home_page.strip_md(r[nx]) if nx is not None and nx < len(r) else ""
                m = re.match(r"^(\d{4}-\d{2}-\d{2})", nxt)
                out.append({
                    "id": "{0}-ed-{1}".format(code, _key(title)), "type": "bill", "cc": code, "country": name_of(code),
                    "title": title, "url": link.group(1) if link else None, "areas": areas, "why": None,
                    "where": home_page.strip_md(r[w]) if w is not None and w < len(r) else name_of(code),
                    "stage": stage, "next": m.group(1) if m else None,
                    "next_label": nxt if nxt and nxt not in ("-", "none set") else "Date to be announced",
                    "date": None, "keys": [], "facts": [["Stage", stage], ["From", "this week's edition"]],
                    "timeline": [], "events": [], "callouts": [],
                    "links": [{"text": "Bill page", "url": link.group(1)}] if link else []})
    return out


def _fold(title):
    """A bill's title for matching across sources: no leading reference
    ("r7553", "H.R. 1744", "PL 1904/2024"), no case, no punctuation. Token by
    token, not one regular expression: a nested pattern backtracked for
    minutes on a long all-capitals Croatian title."""
    words = (title or "").split()
    for k, w in enumerate(words[:3]):
        if any(ch.isdigit() for ch in w):
            if all(len(x) <= 5 for x in words[:k]):
                words = words[k + 1:]
            break
    return re.sub(r"\W+", " ", " ".join(words)).strip().lower()


def link_rows(items):
    """Countdown rows to the watched bill they name, and back."""
    bills = {}
    for it in items:
        if it["type"] == "bill":
            key = it["id"].split("-", 1)[1] if "-" in it["id"] else it["id"]
            bills[(it["cc"], key)] = it
    for it in items:
        it.setdefault("related", [])
        for k in it.get("keys") or []:
            b = bills.get((it["cc"], re.sub(r"[^A-Za-z0-9_-]+", "-", k)))
            if b is not None and it is not b and b["id"] not in it["related"]:
                it["related"].append(b["id"])
                b.setdefault("related", []).append(it["id"])


def collect(conn, code, today, labels, sidecar, doc=None, gaps=None, cache=None):
    """Every tracker item of a country edition, normalised as
    tracker_app.collect normalises the UK's."""
    from src import tracker_app
    gaps = [] if gaps is None else gaps
    items = bill_items(conn, code, today, labels, sidecar, gaps)
    if not items and doc is not None:
        by_name = {v.lower(): v for v in labels.values()}
        items = edition_bill_items(doc, code, by_name)
        if items:
            gaps.append("{0}: no store table holds its watched bills; the board is the edition's own bills table".format(code))
    items += countdown_items(conn, code, today, labels, gaps)
    items += publication_items(conn, code, today, labels)
    items += ground_items(conn, code, today, labels, gaps, cache)
    seen, out = set(), []
    titles = set()
    for it in items:
        if it["id"] in seen:
            continue
        if it["type"] == "bill":
            # A bill from the edition's items that the board already has under
            # another id (the edition's own bills table keys on the title).
            # Only the edition's items are matched by title: two watched bills
            # may share one (handoff §11), and both stay.
            t = _fold(it["title"])
            if it.pop("ground", False) and t and t in titles:
                continue
            titles.add(t)
        it.pop("ground", None)
        seen.add(it["id"])
        it.setdefault("moved", "same")
        it.setdefault("callouts", [])
        it["flag"] = tracker_app.flag(it["cc"])
        it["facts"] = [[k, v] for k, v in it.get("facts") or [] if v]
        out.append(it)
    link_rows(out)
    return out


# ---------------------------------------------------------------- pages

_NAV = re.compile(r'<nav class="side" id="side" aria-label="Main">.*?</nav>', re.S)

# The UK pages' own paths, and what a country page uses instead. Each pair is
# checked against the UK template by the tests.
TRACKER_SWAPS = (
    ("const isUK = i => i.cc === 'uk';", "const isUK = i => true;"),
    ("i.cc !== 'uk' ? (i.flag", "i.cc !== '{code}' ? (i.flag"),
)


def _paths(page, code):
    base = "/{0}/".format(code)
    for q in ('"', "'", "`"):
        page = page.replace(q + "/tracker/", q + base + "tracker/")
    page = page.replace('href="/questions.html"', 'href="{0}edition.html"'.format(base))
    page = page.replace('href="/5ca.html"', 'href="/5ca-countries.html"')
    page = page.replace("fetch('/search.json')", "fetch('{0}search.json')".format(base))   # the country's own index
    return page


def _with_sidebar(page, side):
    m = _NAV.search(page)
    return page[:m.start()] + side + page[m.end():] if m else page


def home(code, doc, counts, built, extra=None):
    """The dashboard home of a country edition: home_page.render's page, the
    country's sidebar and paths. `extra` is src/country_home.enrich's."""
    from src import home_page, home_template
    # The UK home's template, section for section, in the country's own
    # words (23 October 2026: Chris, the UK dashboard as the template).
    page = home_page.render(doc, counts, built, dict(extra or {}, uk_layout=True,       # the UK home's cards only
                                                     edition=home_template.edition_words(code)))
    page = _paths(page, code)
    return _with_sidebar(page, home_page.sidebar("home", counts, built, edition(code)))


def tracker_page(code, items, change_list, meta):
    from src import home_page, tracker_app
    page = tracker_app.render(items, change_list, meta)
    for old, new in TRACKER_SWAPS:
        page = page.replace(old, new.format(code=code))
    page = _paths(page, code)
    page = home_page.global_bar(page, "{0}/tracker/index.html".format(code), marker='<div class="main">')   # the edition's own search and home
    return _with_sidebar(page, home_page.sidebar("/{0}/tracker/#tracker/all".format(code),
                                                 {"tracked": len(items)}, meta.get("built"), edition(code)))


def edition_page(code, markdown, edition_date, archive=()):
    """The edition, with the UK edition's "Archive:" line under its title
    when the country has past editions (src/country_pages.py)."""
    from src import country_pages, home_page, partner
    title = "{0} Monitor - {1}".format(name_of(code), edition_date)
    page = brand.lift(partner.to_html(partner.redact(markdown), title), "This week's edition · " + html.escape(name_of(code)))
    nav = country_pages.archive_nav(code, list(archive))
    if nav:
        page = page.replace("</h1>", "</h1>\n" + nav, 1)
    return home_page.wrap(page, "{0}/edition.html".format(code))


def build_edition(site_dir, conn, code, today, labels, sidecar=None, snap_dir=None,
                  built=None, editions_dir=None):
    """Write partner_site/<code>/: the home, the edition and the tracker.
    Returns {code, files, items, changes, gaps}. Writes nothing for an
    edition the switch has not turned on."""
    from src import tracker_app
    if code not in selected():
        return {"code": code, "files": [], "items": 0, "changes": 0, "gaps": ["switched off"]}
    sidecar = {} if sidecar is None else sidecar
    gaps = []
    date, markdown = latest_edition(code, editions_dir)
    markdown = no_slack(markdown) if markdown else markdown
    doc = None
    if markdown:
        from src import home_page
        doc = home_page.parse(markdown)
    else:
        gaps.append("{0}: no edition in editions/ yet".format(code))
    cache = {}
    items = collect(conn, code, today, labels, sidecar, doc, gaps, cache)
    t = today.isoformat()
    snap_dir = snap_dir or os.path.join(SNAP_DIR, code)
    since, prev = tracker_app.previous_snapshot(snap_dir, t)
    change_list = tracker_app.changes(items, prev)
    meta = {"built": t, "since": since, "areas": sorted({a for it in items for a in it.get("areas") or []}),
            "countries": sorted({(it["cc"], it.get("country") or name_of(code)) for it in items})}
    base = os.path.join(site_dir, code)
    out = os.path.join(base, "tracker")
    os.makedirs(out, exist_ok=True)
    built = built or today.strftime("%a %d %b %Y").replace(" 0", " ")
    # The reference pages first (src/country_pages.py, 20 October 2026): the
    # sidebar of every page below links them only once they are there.
    from src import country_pages
    use_site(site_dir)
    country_pages.clear(site_dir, code)
    # The Bills pages (28 October 2026, src/country_bills_page.py) before the
    # reference pages, so every sidebar below links them.
    try:
        from src import country_bills_page
        files_bills = country_bills_page.write(site_dir, code, name_of(code), bill_timelines(conn, code, today, sidecar, gaps),
                                               labels, today, built, conn=conn)
    except Exception:                                       # noqa: BLE001
        traceback.print_exc()
        files_bills = []
        gaps.append("{0}: bills pages failed".format(code))
    try:
        from src import country_consultations_page
        files_bills += country_consultations_page.write(site_dir, code, name_of(code), conn, labels, today)
    except Exception:                                       # noqa: BLE001
        traceback.print_exc()
        gaps.append("{0}: consultations page failed".format(code))
    try:
        from src import country_coverage_page
        files_bills += country_coverage_page.write(site_dir, code, name_of(code), conn, today)
    except Exception:                                       # noqa: BLE001
        traceback.print_exc()
        gaps.append("{0}: data health page failed".format(code))
    try:
        from src import country_sittings_page
        files_bills += country_sittings_page.write(site_dir, code, name_of(code), conn, today)
    except Exception:                                       # noqa: BLE001
        traceback.print_exc()
        gaps.append("{0}: sitting calendar failed".format(code))
    try:
        from src import country_courts_page
        files_bills += country_courts_page.write(site_dir, code, name_of(code), conn, labels, today)
    except Exception:                                       # noqa: BLE001
        traceback.print_exc()
        gaps.append("{0}: courts page failed".format(code))
    try:
        from src import country_statements_page
        files_bills += country_statements_page.write(site_dir, code, name_of(code), conn, labels, today)
    except Exception:                                       # noqa: BLE001
        traceback.print_exc()
        gaps.append("{0}: statements page failed".format(code))
    try:                                         # the Latam members' areas (29 October 2026, src/latam_constituencies.py)
        from src import latam_constituencies
        files_bills += latam_constituencies.write(site_dir, code, conn, today, name_of(code))
    except Exception:                                       # noqa: BLE001
        traceback.print_exc()
        gaps.append("{0}: constituencies page failed".format(code))
    try:                                         # Canada's ridings (28 October 2026, src/ca_constituencies.py)
        from src import ca_constituencies
        files_bills += ca_constituencies.write(site_dir, code, conn, today)
    except Exception:                                       # noqa: BLE001
        traceback.print_exc()
        gaps.append("{0}: constituencies pages failed".format(code))
    try:                                         # Australia's divisions (29 October 2026, src/au_constituencies.py)
        from src import au_constituencies
        files_bills += au_constituencies.write(site_dir, code, conn, today)
    except Exception:                                       # noqa: BLE001
        traceback.print_exc()
        gaps.append("{0}: constituencies pages failed".format(code))
    if code == "ie":                             # Ireland's constituencies (29 October 2026, src/ie_constituencies.py)
        try:
            from src import ie_constituencies
            files_bills += ie_constituencies.write(site_dir, code, conn, today)
        except Exception:                                   # noqa: BLE001
            traceback.print_exc()
            gaps.append("ie: constituencies pages failed")
    try:                                         # the US's districts (29 October 2026, src/us_constituencies.py)
        from src import us_constituencies
        files_bills += us_constituencies.write(site_dir, code, conn, today)
    except Exception:                                       # noqa: BLE001
        traceback.print_exc()
        gaps.append("{0}: constituencies pages failed".format(code))
    try:                                         # Brazil's states (29 October 2026, src/br_constituencies.py)
        from src import br_constituencies
        files_bills += br_constituencies.write(site_dir, code, conn, today)
    except Exception:                                       # noqa: BLE001
        traceback.print_exc()
        gaps.append("{0}: constituencies pages failed".format(code))
    try:                                         # France's circonscriptions (29 October 2026, src/fr_constituencies.py)
        from src import fr_constituencies
        files_bills += fr_constituencies.write(site_dir, code, conn, today)
    except Exception:                                       # noqa: BLE001
        traceback.print_exc()
        gaps.append("{0}: constituencies pages failed".format(code))
    try:                                         # Switzerland's cantons (29 October 2026, src/ch_constituencies.py)
        from src import ch_constituencies
        files_bills += ch_constituencies.write(site_dir, code, conn, today)
    except Exception:                                       # noqa: BLE001
        traceback.print_exc()
        gaps.append("{0}: constituencies pages failed".format(code))
    try:                                         # Italy's collegi (29 October 2026, src/it_constituencies.py)
        from src import it_constituencies
        files_bills += it_constituencies.write(site_dir, code, conn, today)
    except Exception:                                       # noqa: BLE001
        traceback.print_exc()
        gaps.append("{0}: constituencies pages failed".format(code))
    try:                                         # Germany's Wahlkreise (29 October 2026, src/de_constituencies.py)
        from src import de_constituencies
        files_bills += de_constituencies.write(site_dir, code, conn, today)
    except Exception:                                       # noqa: BLE001
        traceback.print_exc()
        gaps.append("{0}: constituencies pages failed".format(code))
    try:
        from src import country_committees_page
        files_bills += country_committees_page.write(site_dir, code, name_of(code), conn, labels, today)
    except Exception:                                       # noqa: BLE001
        traceback.print_exc()
        gaps.append("{0}: committees page failed".format(code))
    try:
        from src import country_ministers_page
        files_bills += country_ministers_page.write(site_dir, code, name_of(code), conn, labels, today)
    except Exception:                                       # noqa: BLE001
        traceback.print_exc()
        gaps.append("{0}: ministers page failed".format(code))
    try:
        from src import country_elections_page       # 28 October 2026: Canada; Australia 29 October 2026
        files_bills += country_elections_page.write(site_dir, code, name_of(code), conn, today)
    except Exception:                                       # noqa: BLE001
        traceback.print_exc()
        gaps.append("{0}: elections page failed".format(code))
    try:
        from src import europe_elections_page        # 29 October 2026: EU + 13 European editions, config-driven
        files_bills += europe_elections_page.write(site_dir, code, name_of(code), conn, today)
    except Exception:                                       # noqa: BLE001
        traceback.print_exc()
        gaps.append("{0}: elections page failed".format(code))
    try:
        ref = country_pages.build(site_dir, conn, code, today, labels, items,
                                  gathered(conn, code, today, gaps, cache), editions_dir)
    except Exception:                                       # noqa: BLE001
        traceback.print_exc()
        ref = {"files": [], "pages": {}, "gaps": ["{0}: reference pages failed".format(code)], "search": [],
               "archive": []}
    gaps += ref["gaps"]
    files = {
        os.path.join(out, "index.html"): tracker_page(code, items, change_list, meta),
        os.path.join(out, "calendar.ics"): tracker_app.to_ics(items, t, today.strftime("%Y%m%dT060000Z")),
        os.path.join(out, "feed.xml"): tracker_app.to_rss(
            items, change_list, t, base="https://parliamentary-monitor.vercel.app/{0}/tracker/".format(code)),
        os.path.join(out, "items.csv"): tracker_app.to_csv(items),
    }
    report = {}
    if markdown:
        from src import country_home
        hdoc = rewindow(doc_for(markdown, date, items, today), today)
        hdoc, extra, report = country_home.enrich(hdoc, conn, code, today, labels, items, change_list, since)
        files[os.path.join(base, "index.html")] = home(code, hdoc, {"tracked": len(items)}, built, extra)
        files[os.path.join(base, "edition.html")] = edition_page(code, markdown, date, ref["archive"])
    for path, text in files.items():
        with open(path, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
    from src import site_search          # the home page's search box: this edition's tracker
    site_search.write(base, None, "/{0}/".format(code), extra=ref["search"])
    os.makedirs(snap_dir, exist_ok=True)
    with open(os.path.join(snap_dir, "items-{0}.json".format(t)), "w", encoding="utf-8") as handle:
        json.dump(tracker_app.snapshot(items), handle, ensure_ascii=False, sort_keys=True, indent=0)
    old = sorted(n for n in os.listdir(snap_dir) if re.match(r"items-\d{4}-\d{2}-\d{2}\.json$", n))
    for name in old[:-tracker_app.KEEP_SNAPSHOTS]:
        os.remove(os.path.join(snap_dir, name))
    return {"code": code, "files": sorted(set(files) | set(ref["files"]) | set(files_bills)), "items": len(items),
            "changes": len(change_list), "gaps": gaps, "edition": date, "home": report, "pages": ref["pages"]}


_SWITCHER = re.compile(r'<details class="edition">.*?</details>', re.S)
UK_OWN_SIDEBAR = ("index.html", "home.html", os.path.join("tracker", "index.html"))


def refresh_switcher(site_dir):
    """The UK pages that draw their own sidebar (the home page and the tracker,
    which tools/wrap_site.py leaves alone) get the switcher with the editions
    that are on, so a site built mid-week links them without waiting for the
    Monday publish. Off: touches nothing. Returns the pages changed."""
    if not selected():
        return []
    from src import home_page
    fresh = _SWITCHER.search(home_page.side_head()).group(0)
    changed = []
    for rel in UK_OWN_SIDEBAR:
        path = os.path.join(site_dir, rel)
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8") as handle:
            page = handle.read()
        out = _SWITCHER.sub(lambda _m: fresh, page, count=1)
        if out != page:
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(out)
            changed.append(rel)
    return changed


def build_all(site_dir, conn, today, labels, snap_root=None, editions_dir=None, built=None):
    """Every edition the switch turns on (the environment's TRACKER_COUNTRIES).
    Off: writes nothing, returns []."""
    on = selected()
    if not on:
        return []
    from src import tracker_app
    use_site(site_dir)
    sidecar = {cc: (name, bills) for cc, name, bills in tracker_app.load_country_sidecar()}
    out = []
    db = _store_path(conn)
    workers = max(1, int(os.environ.get("PM_BUILD_WORKERS") or 1))
    if workers > 1 and db and len(on) > 1:
        out = _build_side_by_side(on, workers, site_dir, db, today, labels, sidecar,
                                  snap_root, built, editions_dir)
        refresh_switcher(site_dir)
        return out
    for code in on:
        try:
            out.append(build_edition(site_dir, conn, code, today, labels, sidecar,
                                     os.path.join(snap_root or SNAP_DIR, code), built, editions_dir))
        except Exception:                                   # noqa: BLE001
            traceback.print_exc()
            out.append({"code": code, "files": [], "items": 0, "changes": 0,
                        "gaps": ["{0}: build failed".format(code)]})
    refresh_switcher(site_dir)
    return out


def _store_path(conn):
    if conn is None:
        return None
    try:
        rows = conn.execute("PRAGMA database_list").fetchall()
    except sqlite3.Error:
        return None
    return next((r[2] for r in rows if r[1] == "main"), None) or None


def _edition_work(code, site_dir, db, today, labels, sidecar, snap, built, editions_dir):
    import contextlib
    import io
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        use_site(site_dir)
        conn = sqlite3.connect("file:{0}?mode=ro".format(db), uri=True)
        conn.row_factory = sqlite3.Row
        try:
            got = build_edition(site_dir, conn, code, today, labels, sidecar, snap, built,
                                editions_dir)
        except Exception:                                   # noqa: BLE001
            traceback.print_exc()
            got = {"code": code, "files": [], "items": 0, "changes": 0,
                   "gaps": ["{0}: build failed".format(code)]}
        finally:
            conn.close()
    return got, buf.getvalue()


def _build_side_by_side(on, workers, site_dir, db, today, labels, sidecar, snap_root,
                        built, editions_dir):
    """THE EDITIONS SIDE BY SIDE (29 November 2026, Chris: "Do all five" of
    the deploy speed-ups): each edition in its own process (PM_BUILD_WORKERS,
    set by the deploy), its printed lines shown in the usual order. One whose
    process fails is built here instead."""
    import concurrent.futures
    import multiprocessing
    out = []
    ctx = multiprocessing.get_context("spawn")
    with concurrent.futures.ProcessPoolExecutor(max_workers=workers, mp_context=ctx) as pool:
        futures = [pool.submit(_edition_work, code, site_dir, db, today, labels, sidecar,
                               os.path.join(snap_root or SNAP_DIR, code), built, editions_dir)
                   for code in on]
        for code, fut in zip(on, futures):
            try:
                got, text = fut.result()
            except Exception:                               # noqa: BLE001
                traceback.print_exc()
                print("  [gap] country site {0}: its process failed; built here instead".format(code))
                got, text = _edition_work(code, site_dir, db, today, labels, sidecar,
                                          os.path.join(snap_root or SNAP_DIR, code), built,
                                          editions_dir)
            sys.stdout.write(text)
            sys.stdout.flush()
            out.append(got)
    return out


def summary_lines(results):
    lines = []
    for r in results:
        lines.append("country site {0}: {1} item(s), {2} change(s), edition {3}, {4} file(s)".format(
            r["code"], r["items"], r["changes"], r.get("edition") or "none", len(r["files"])))
        if r.get("pages"):
            lines.append("  pages: " + ", ".join("{0} {1}".format(k, v) for k, v in r["pages"].items()))
        lines += ["  [gap] {0}".format(g) for g in r["gaps"]]
        if r.get("home"):
            from src import country_home
            lines += ["  " + x for x in country_home.report_lines(r["code"], r["home"])]
    return lines
