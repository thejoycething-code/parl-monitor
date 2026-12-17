"""The country editions' reference pages: the UK section's tools, for every country.

Christopher, 20 October 2026: the country sections of the staff site
(src/country_site.py, switched on with TRACKER_COUNTRIES=all since PR #263)
had a home, the edition and the tracker, while the UK section also carries
issue pages, petitions, questions and answers, the 5CA (chamber, matrix and
sheets), debate packs, an archive of past editions and the site search. He
asked for the same on every country: "reuse the UK renderers (pass a
country), mirror their look exactly, link them from the country sidebar,
show a link only when the country has the page"; no social clips for the
countries yet, nothing to Slack; a section with no data is left out or says
plainly that it is not collected, never filled.

WHAT EACH COUNTRY EDITION GETS, under partner_site/<code>/ (beside the home,
the edition and the tracker that country_site writes):

  (no issue pages) the issue pages were removed from every edition on 23
                 October 2026 (Christopher); their addresses, and Germany's
                 older /de-issue*.html ones, redirect to the edition's home
                 (partner.ISSUE_REDIRECTS, in partner_site/vercel.json). The
                 per-area helpers below (issue_data, issue_html,
                 german_extra) are no longer called for pages.
  petitions.html the UK's petitions page (partner.build_petitions_page): the
                 movers, then one table per platform, from country_petitions
                 (src/petitions.py), with Germany's Bundestag e-petitions
                 (de_petitions), Canada's House e-petitions (ca_petitions)
                 and the European Citizens' Initiatives (eu_ecis). The UK's
                 six columns, signature movement from the snapshots.
  questions.html the UK's questions and answers page
                 (partner.build_questions_page): grouped by area in the
                 Breakfast Briefing's order, one row per question with who
                 asked, the answering ministry, the date, the question as
                 asked and the government's key line (pq_answers.key_line,
                 the one sentence the editions quote; never the whole
                 answer), linked to the source. From country_home.question_rows
                 over six months (pq_answers, <cc>_questions, ie_questions,
                 the Bundestag's questions) and the edition's own question
                 items for a country whose questions live elsewhere (the EU's
                 written questions, the chamber layer's).
  5ca-sheets-<chamber>.html, 5ca-matrix-<chamber>.html, 5ca-chamber-<chamber>.html
                 the UK's 5CA pages (tools/make_5ca_web.py's sheets and
                 Chamber views, templates/fca_matrix.html), one set per
                 chamber, fed from the country's published 5CA sheets
                 (data/5ca/<cc>-5ca-<chamber>-<area>.csv: src/country5ca.py's
                 publishable gate for the new countries, the per-country 5CA
                 tools for Canada, Germany, Ireland, the US and Australia).
                 The EU's is one cross-issue set, 5ca-*-ep.html, from
                 briefs/eu-5ca.csv (tools/make_eu_5ca.py; eu_sheet, 21
                 October 2026).
                 The partner dataset only (no confidence, flags or moves), as
                 the UK's partner pages. The UK words that do not travel are
                 swapped (FCA_SWAPS, checked against the UK templates by the
                 tests): "MPs" and "peers" become members, the postcode
                 lookup (UK postcodes only) is not offered.
  debate-packs.html, debate-packs/<slug>.html
                 the UK's library (src/debate_packs.render) over the
                 country's own packs in data/packs/<cc>-<date>-<slug>/ that
                 are real: a pack marked "sample" (the two Italian ones made
                 from a test store on 10 October) is left out. Each pack's
                 page is its own pack.md, or a German pack's roundup.md, in
                 the pack page's look. No clips and no social for the
                 countries (Christopher, 20 October 2026: not yet). Since
                 21 October 2026 each weekly makes the packs itself for the
                 big debates of the coming fortnight
                 (src/country_packs_auto.py), and their English staff
                 summary (summary.md) heads the page.
  members/index.html, members/<file>.html
                 the member profiles (src/member_profiles.py's
                 profiles/<cc>/, written by the weekly) as pages: the index
                 with every member, then one page per member with a record on
                 our ground, links between them made the site's. Since 21
                 October 2026, for the countries in PROFILE_PAGES: the
                 European Parliament (719 sitting MEPs on 21 October 2026; the EU was the
                 one edition without profiles), and the same day every
                 country with profiles (PROFILE_PAGES = "all"; some 9,300
                 pages, each LEAN: its content, one shared stylesheet and
                 the edition's members/shell.js for the sidebar). Latin
                 America's countries each have members/<cc>/. The sidebar
                 links them as "Member profiles"; the search index gains a
                 small row per profile.
  vote-briefs.html, vote-briefs/<brief>.html
                 the edition's vote briefs (data/briefs/, the same-day and
                 post-review briefs DMed to Chris), newest first with the
                 date, vote, outcome, the with-us verdict where one exists
                 and the "briefed after the weekly review" marker, filters
                 by month and area, and one page per brief; linked from the
                 sidebar ("Vote briefs") only where the edition has briefs.
                 src/vote_brief_pages.py has the rules (22 October 2026).
  archive/index.html, archive/<date>.html
                 every past edition (editions/<code>-monitor-<date>.md,
                 samples left out), as the UK's archive/; the edition page
                 links it, as the UK's does.
  search.json    the country's search index (src/site_search.py) gains its
                 issue pages, petitions, questions, debate packs and the
                 members its 5CA sheets list.

  debate-today.json
                 the UK's "key debate today" feed (src/debate_packs.today_data:
                 built, events, packs), for the countries whose chamber
                 publishes the day's speeches the same day (src/country_live.
                 QUALIFYING: the Netherlands, Switzerland, France, Belgium,
                 21 October 2026, UK-parity package 15; Ireland and Italy
                 the same day, package 10). `events` are the
                 country's agenda points on our ground or watched in the next
                 eight days (country_agenda), in the UK's shape; `packs` its
                 packs of the last two days; and `live` the 16:45 read of
                 the day (tools/country_debate_today.py --write keeps it in
                 data/debate-today/<cc>.json, a committed file, not the
                 store: country_live's FEED note says why), when it is at most
                 two days old: the debates on our ground with their speaker
                 counts and the key debate. No member is named.

WHAT IS NOT BUILT, AND WHY
  * social clips: Christopher, 20 October 2026, "not yet".

VERDICTS. A vote's verdict (which way it cut for CitizenGO) is a signed
reading where one is confirmed, else (20 October 2026, branch
country-verdicts) an AUTOMATIC verdict from our settled positions
(src/vote_verdicts.py, config/settled_positions.yaml, table vote_verdicts).
`verdicts()` reads both through vote_verdicts.combined once the store has
that table, and words each so an automatic one always says "automatic, not
signed off"; the other tables in VERDICT_TABLES are still read for any
country it does not cover. A vote with neither says nothing was decided,
and no verdict is ever inferred here.

Read only on the store; writes only under the site directory. Migration
(area 11) is hidden, as everywhere.
"""

from __future__ import annotations

import csv
import datetime
import glob
import html
import json
import os
import re
import shutil
import sys

from src import brand

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIVECA_DIR = os.path.join(ROOT, "data", "5ca")
PACKS_DIR = os.path.join(ROOT, "data", "packs")
HIDDEN = (11,)
WINDOW_DAYS = 183               # six months, as the UK's issue pages and the tracker

# The verdict a country vote carries, once branch country-verdicts lands: the
# first of these tables the store has, read as (cc, division_key) -> verdict.
# Columns are looked up by name, so a table that calls them otherwise is
# named here, not guessed at render time.
VERDICT_TABLES = (
    ("country_vote_verdicts", "cc", "division_key", "verdict"),
    ("country_verdicts", "cc", "division_key", "verdict"),
)

# The chambers the 5CA sheets name in their file names, as staff say them.
CHAMBER_NAMES = {
    "commons": "House of Commons", "senate": "Senate", "house": "House of Representatives",
    "bundestag": "Bundestag", "congreso": "Congreso", "an": "Assemblée nationale", "senat": "Sénat",
    "dail": "Dáil", "seanad": "Seanad", "sejm": "Sejm", "nr": "Nationalrat", "sr": "Ständerat",
    "kamer": "Kamer", "camara": "Câmara dos Deputados", "camera": "Camera dei Deputati",
    "senato": "Senato", "tk": "Tweede Kamer", "ar": "Assembleia da República",
    "ogy": "Országgyűlés", "nrsr": "Národná rada", "br": "Bundesrat", "ep": "European Parliament",
}
# The order a country's chambers are listed in: the lower house first.
CHAMBER_ORDER = ("commons", "house", "bundestag", "congreso", "an", "dail", "sejm", "nr", "kamer",
                 "camara", "camera", "tk", "ar", "ogy", "nrsr", "ep", "senate", "senat", "seanad", "sr",
                 "senato", "br")


# ---------------------------------------------------------------- helpers

def _labels_visible(areas, labels):
    return [labels.get(a, str(a)) for a in areas if isinstance(a, int) and a not in HIDDEN]


def _nums(raw):
    """Visible area numbers of a stored areas value (JSON list, '2,6', a list)."""
    if isinstance(raw, (list, tuple)):
        got = [int(x) for x in raw if str(x).isdigit()]
    else:
        got = [int(x) for x in re.findall(r"\d+", raw or "")]
    return [a for a in got if a not in HIDDEN]


def _table(conn, name):
    if conn is None:
        return False
    return bool(conn.execute("SELECT 1 FROM sqlite_master WHERE type IN ('table', 'view') AND name=?", (name,)).fetchone())


def _select(conn, table, cols, where="", params=()):
    from src import country_home
    return country_home._select(conn, table, cols, where, params)


def _x(text):
    """Safe in a Markdown table cell: one line, no pipes."""
    return " ".join((text or "").split()).replace("|", "/")


def _link(text, url):
    text = _x(text).replace("[", "(").replace("]", ")") or "(no title published)"
    return "[{0}]({1})".format(text, url) if url else text


def _clip(text, n):
    text = " ".join((text or "").split())
    return text if len(text) <= n else text[:n - 1].rsplit(" ", 1)[0] + "…"


def _write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)
    return path


def slug(name):
    from src import issuepages
    return issuepages.slug(name)


def area_by_slug(labels):
    """{slug: area} for the UK names and the country editions' names
    ('religious-freedom' and 'freedom-of-religion' are both area 8)."""
    from src import latam
    out = {}
    for table in (labels, latam.AREA_LABELS):
        for a, name in table.items():
            out[slug(name)] = a
    return out


# ---------------------------------------------------------------- verdicts (hook)

def verdict_source(conn):
    """(table, cc column, key column, verdict column) of the first verdict
    table the store holds, or None (branch country-verdicts not landed)."""
    for spec in VERDICT_TABLES:
        if _table(conn, spec[0]):
            have = {r[1] for r in conn.execute("PRAGMA table_info({0})".format(spec[0]))}
            if set(spec[1:]) <= have:
                return spec
    return None


def verdict_words(cc, v):
    """'with us: Za (automatic, not signed off; rules, high confidence)' or
    'with us: Za (signed reading)' for one src/vote_verdicts verdict."""
    from src import vote_verdicts as vv
    yes, no = vv.source(cc).labels
    side = yes if v["side"] == "yes" else no
    if not v["automatic"]:
        return "with us: {0} (signed reading)".format(side)
    return "with us: {0} (automatic, not signed off; {1}{2})".format(
        side, v["basis"], ", {0} confidence".format(v["confidence"]) if v.get("confidence") else "")


def _vote_verdicts(conn, ccs):
    """{(cc, key): words} from src/vote_verdicts.combined, once the store has
    its table; {} before then or on any failure (a page never fails on it)."""
    from src import vote_verdicts as vv
    if not _table(conn, vv.TABLE):
        return {}
    out = {}
    for cc in ccs:
        if cc not in vv.countries():
            continue
        try:
            got = vv.combined(conn, cc)
        except Exception:
            continue
        for k, v in got.items():
            out[(cc, str(k))] = verdict_words(cc, v)
    return out


def verdicts(conn, ccs):
    """{(cc, division key): verdict} for the edition's countries: a signed
    reading or an AUTOMATIC verdict (src/vote_verdicts.py), else a row of a
    VERDICT_TABLES table; {} until the store has one. Never inferred here."""
    out = _vote_verdicts(conn, ccs)
    spec = verdict_source(conn)
    if not spec:
        return out
    table, c_cc, c_key, c_verdict = spec
    for r in conn.execute("SELECT {0}, {1}, {2} FROM {3} WHERE {0} IN ({4})".format(
            c_cc, c_key, c_verdict, table, ",".join("?" * len(ccs))), tuple(ccs)):
        if r[2]:
            out.setdefault((r[0], str(r[1])), str(r[2]))
    return out


# ---------------------------------------------------------------- petitions

def _source_names(cc):
    try:
        from src import petitions
        mod = petitions.module(cc)
        # NAMES: codes whose rows another collector writes (Australia's, read
        # from the Hansard by tools/au_petitions.py; 29 October 2026).
        return dict(getattr(mod, "NAMES", {}), **{s.code: s.name for s in getattr(mod, "SOURCES", ())})
    except Exception:                                       # noqa: BLE001
        return {}


def _page_window(cc, today):
    """The first ISO day a country's petitions page shows, when its source
    module sets PAGE_WINDOW_DAYS (Australia's are petitions already
    presented, read from the Hansard, with no platform listing to drop
    them: 29 October 2026); else None."""
    try:
        from src import petitions
        days = getattr(petitions.module(cc), "PAGE_WINDOW_DAYS", None)
    except Exception:                                       # noqa: BLE001
        days = None
    return (today - datetime.timedelta(days=days)).isoformat() if days else None


def _page_notes(code):
    """Each member country's PAGE_NOTE (what its petitions page does not
    collect, said on the page), from its petition source module."""
    from src import country_site
    out = []
    for cc in country_site.members(code):
        try:
            from src import petitions
            note = getattr(petitions.module(cc), "PAGE_NOTE", None)
        except Exception:                                   # noqa: BLE001
            note = None
        if note:
            out.append(note)
    return out


def petition_rows(conn, code, today):
    """Every petition, initiative and consultation on our ground the store
    lists for the edition, as the UK page's rows: [{where, id, action, url,
    signatures, delta, milestone, areas, first_seen, new, closes}].
    Returns (rows, sources read)."""
    from src import country_site
    if conn is None:
        return [], []
    ccs = country_site.members(code)
    t = today.isoformat()
    rows, read = [], []
    if _table(conn, "country_petitions"):
        for cc in ccs:
            names = _source_names(cc)
            window = _page_window(cc, today)
            latest = {r[0]: r[1] for r in conn.execute(
                "SELECT source, MAX(last_seen) FROM country_petitions WHERE cc = ? GROUP BY source", (cc,))}
            if latest:
                read.append(cc)
            for r in _select(conn, "country_petitions", (
                    "item_id", "source", "kind", "title", "status", "opened", "closes", "signatures",
                    "url", "areas", "watch_keys", "first_seen", "last_seen", "body"), "WHERE cc = ?", (cc,)):
                areas = _nums(r["areas"])
                watched = r["watch_keys"] not in (None, "", "[]")
                if not areas and not watched:
                    continue
                if r["last_seen"] != latest.get(r["source"]):
                    continue                     # no longer listed by its platform
                if window and (r["opened"] or "") < window:
                    continue                     # presented before the country's PAGE_WINDOW_DAYS
                prev = conn.execute("SELECT signatures FROM country_petition_snapshots WHERE cc = ? AND item_id = ? "
                                    "AND captured_at < ? ORDER BY captured_at DESC LIMIT 1",
                                    (cc, r["item_id"], r["last_seen"])).fetchone()
                status = " ".join(x for x in (r["status"] or "",) if x)
                if r["closes"]:
                    status = "{0}{1}closes {2}".format(status, "; " if status else "", r["closes"][:10])
                rows.append({"where": names.get(r["source"]) or (r["source"] or "").upper() or country_site.name_of(cc),
                             "cc": cc, "id": r["item_id"], "action": r["title"] or "(no title published)",
                             "url": r["url"], "signatures": r["signatures"],
                             "delta": (r["signatures"] - prev[0]) if prev and prev[0] is not None and r["signatures"] is not None else None,
                             "milestone": status, "areas": areas, "first_seen": r["first_seen"],
                             "new": r["first_seen"] == r["last_seen"], "closes": (r["closes"] or "")[:10] or None,
                             "kind": r["kind"]})
    if "de" in ccs and _table(conn, "de_petitions"):
        read.append("de")
        for r in _select(conn, "de_petitions", ("petition_id", "title", "closes", "signatures", "url", "areas",
                                                 "first_seen", "last_seen"), "WHERE closes >= ?", (t,)):
            areas = _nums(r["areas"])
            if not areas:
                continue
            prev = None
            if _table(conn, "de_petition_snapshots"):
                cols = {c[1] for c in conn.execute("PRAGMA table_info(de_petition_snapshots)")}
                if {"petition_id", "captured_at", "signatures"} <= cols:
                    prev = conn.execute("SELECT signatures FROM de_petition_snapshots WHERE petition_id = ? "
                                        "AND captured_at < ? ORDER BY captured_at DESC LIMIT 1",
                                        (r["petition_id"], r["last_seen"])).fetchone()
            rows.append({"where": "Bundestag e-petitions", "cc": "de", "id": r["petition_id"], "action": r["title"],
                         "url": r["url"], "signatures": r["signatures"],
                         "delta": (r["signatures"] - prev[0]) if prev and prev[0] is not None and r["signatures"] is not None else None,
                         "milestone": "open for co-signature; closes {0}".format(r["closes"][:10]), "areas": areas,
                         "first_seen": r["first_seen"], "new": r["first_seen"] == r["last_seen"],
                         "closes": r["closes"][:10], "kind": "petition"})
    if "ca" in ccs and _table(conn, "ca_petitions"):
        read.append("ca")
        since = (today - datetime.timedelta(days=WINDOW_DAYS)).isoformat()
        for r in _select(conn, "ca_petitions", ("petition_id", "kind", "prayer", "opened", "closed", "presented",
                                                 "response_tabled", "signatures", "areas", "first_seen", "last_seen"),
                         "WHERE (closed >= ? OR presented >= ? OR response_tabled >= ?)",
                         (since, since, since)):              # open, or closed, presented or answered in six months
            areas = _nums(r["areas"])
            if not areas:
                continue
            if r["response_tabled"]:
                stands = "government response tabled {0}".format(r["response_tabled"][:10])
            elif r["presented"]:
                stands = "presented to the House {0}".format(r["presented"][:10])
            elif r["closed"]:
                stands = "open for signature; closes {0}".format(r["closed"][:10])
            else:
                stands = "open"
            pid = r["petition_id"]
            rows.append({"where": "House of Commons petitions", "cc": "ca", "id": pid,
                         "action": _clip(r["prayer"], 200) or pid,
                         "url": "https://www.ourcommons.ca/petitions/en/Petition/Details?Petition={0}".format(pid),
                         "signatures": r["signatures"], "delta": None, "milestone": stands, "areas": areas,
                         "first_seen": r["first_seen"], "new": False, "closes": (r["closed"] or "")[:10] or None,
                         "kind": (r["kind"] or "petition").lower()})
    if "eu" in ccs and _table(conn, "eu_ecis"):
        read.append("eu")
        for r in _select(conn, "eu_ecis", ("reg_num", "title", "status", "supporters", "prev_supporters",
                                            "support_link", "areas", "first_seen", "last_seen", "deadline")):
            areas = _nums(r["areas"])
            if not areas or (r["status"] or "").upper() not in ("ONGOING", "VERIFICATION", "COLLECTION"):
                continue
            rows.append({"where": "European Citizens' Initiatives", "cc": "eu", "id": r["reg_num"],
                         "action": r["title"], "url": r["support_link"], "signatures": r["supporters"],
                         "delta": (r["supporters"] - r["prev_supporters"]) if r["supporters"] is not None and r["prev_supporters"] is not None else None,
                         "milestone": " ".join(x for x in ((r["status"] or "").lower(), "closes {0}".format(r["deadline"][:10]) if r["deadline"] else "") if x),
                         "areas": areas, "first_seen": r["first_seen"], "new": False,
                         "closes": (r["deadline"] or "")[:10] or None, "kind": "initiative"})
    rows.sort(key=lambda r: -(r["signatures"] or 0))
    return rows, sorted(set(read))


def _movement(row):
    if row["delta"] is None:
        return "new to the monitor" if row.get("new") else "-"
    d = row["delta"]
    return "{0}{1:,}".format("+" if d >= 0 else "−", abs(d))


PETITIONS_PAGE = """# Petitions on our ground: {country}

Every petition, citizens' initiative and consultation on our campaign areas that {country}'s platforms list, as each platform last listed it, refreshed with the edition. Signatures and dates are each platform's own; the movement column is the change since the monitor's previous reading of it. The editions say when one crosses a threshold or is about to close.

{tables}
"""


def decided_block(decided, labels):
    """Germany's decided petitions (src/de_petition_decisions.py): the
    Petitions Committee's recommendation and the plenary's vote, one row per
    recommendation and subject in a Sammelübersicht."""
    from src import de_petition_decisions as dpd
    decided = [g for g in decided or () if _labels_visible(g["areas"], labels)]   # migration alone: not shown
    if not decided:
        return []
    out = ["## Decided by the Bundestag ({0})\n".format(len(decided)),
           "The Petitions Committee's recommendations on petitions on our ground and the plenary's vote on them, "
           "from the committee's Sammelübersichten in DIP, newest first. One row per recommendation and subject; "
           "petitions are listed by the committee's Aktenzeichen only (the Sammelübersichten print no petitioner's "
           "name, and the place they print is not shown).\n",
           "| Subject | Petitions | Committee's recommendation | Outcome | Plenary | Decided | Areas |",
           "|---|---|---|---|---|---|---|"]
    for g in decided:
        pets = g["pets"]
        shown = ", ".join(pets[:3]) + (" and {0} more".format(len(pets) - 3) if len(pets) > 3 else "")
        out.append("| {0} | {1}: {2} | {3} | {4} | {5} | {6} | {7} |".format(
            _x(g["subject"]), len(pets), _x(shown), _x(_clip(g["recommendation"], 240)) or "-",
            _x(dpd.gloss(g["outcome"])), _x(g["plenary"]),
            _link("{0}, {1}".format(g["decided"] or "", g["list"]), g["list_url"]),
            ", ".join(_labels_visible(g["areas"], labels))))
    out.append("")
    return out


def petitions_page(code, rows, labels, decided=None):
    """The UK petitions page's Markdown for a country, or None with no rows."""
    from src import country_site
    if not rows and not decided_block(decided, labels):
        return None

    def cell(r):
        return _link(r["action"], r["url"]) + (" *(new)*" if r.get("new") else "")

    def sig(r):
        return "{0:,}".format(r["signatures"]) if r["signatures"] is not None else "not published"

    blocks = []
    movers = sorted([r for r in rows if r["delta"] is not None and r["delta"] > 0], key=lambda r: -r["delta"])[:8]
    if movers:
        blocks += ["## Moving fastest\n", "| Petition | Signatures | Since last reading | Where it stands |", "|---|---|---|---|"]
        blocks += ["| {0} | {1} | {2} | {3} |".format(cell(r), sig(r), _movement(r), _x(r["milestone"])) for r in movers]
        blocks.append("")
    groups = {}
    for r in rows:
        groups.setdefault(r["where"], []).append(r)
    for where in sorted(groups, key=lambda w: -len(groups[w])):
        rs = groups[where]
        blocks += ["## {0} ({1})\n".format(where, len(rs)),
                   "| Petition | Signatures | Since last reading | Where it stands | Areas | First seen |",
                   "|---|---|---|---|---|---|"]
        blocks += ["| {0} | {1} | {2} | {3} | {4} | {5} |".format(
            cell(r), sig(r), _movement(r), _x(r["milestone"]), ", ".join(_labels_visible(r["areas"], labels)),
            r["first_seen"] or "") for r in rs]
        blocks.append("")
    blocks += decided_block(decided, labels)
    notes = "".join("*{0}*\n\n".format(n) for n in _page_notes(code))
    return PETITIONS_PAGE.format(country=country_site.name_of(code), tables=notes + "\n".join(blocks))


# ---------------------------------------------------------------- questions

_FROM = re.compile(r"\bfrom (.+?) to (.+?)(?:;|$)")


def question_rows(conn, code, today, gathered):
    """Every question on our ground from the last six months, with its answer
    where the store has one: country_home.question_rows over WINDOW_DAYS,
    then the edition's own question items that no table above held."""
    from src import country_home
    out = []
    if conn is not None:
        for q in country_home.question_rows(conn, code, today, days=WINDOW_DAYS):
            out.append(dict(q, key_line=q["answer"], ministry=q["dept"]))
    seen = {q["url"] for q in out if q.get("url")} | {_x(q["title"]).lower() for q in out}
    since = (today - datetime.timedelta(days=WINDOW_DAYS)).isoformat()
    for it in gathered:
        if it.get("kind") not in ("question", "answer") or (it.get("date") or "") < since:
            continue
        if (it.get("url") and it["url"] in seen) or _x(it.get("title")).lower() in seen:
            continue
        seen.add(it.get("url") or _x(it.get("title")).lower())
        ans = it.get("answer") or {}
        m = _FROM.search(it.get("takeaway") or "")
        answered = ans.get("status") in ("answered", "partial") or it["kind"] == "answer"
        out.append({"title": it.get("title"), "url": it.get("url"),
                    "who": m.group(1) if m else "", "dept": ans.get("ministry") or (m.group(2) if m else ""),
                    "date": ans.get("answered") or it.get("date"), "answered": bool(answered),
                    "asked": "", "answer": ans.get("key_line"), "key_line": ans.get("key_line"),
                    "note": "", "why": it.get("judge_why") or "", "areas": _nums(it.get("areas")),
                    "takeaway": it.get("takeaway")})
    out = [q for q in out if q["areas"]]
    out.sort(key=lambda q: q["date"] or "", reverse=True)
    return out


QUESTIONS_PAGE = """# Questions and answers: {country}

Every question to the government on our campaign areas in the last six months, with the government's answer where the store holds one. The answer column carries the key line the editions quote, the one sentence of the answer that says the most, verbatim and in the original language; the full answer is at the link. A question without an answer stored says so.

{tables}
"""

# ANSWERED EARLIER (23 October 2026: Chris, parity for the leaders). The UK
# keeps every written question of the session with its answer; a country
# whose store holds answers older than six months (Canada's written questions
# from earlier Parliaments, read from openparliament.ca's Hansard; France's
# whole legislature) shows the most recent EARLIER_MAX of them under the
# six months' tables, newest first, so the page is not empty of answers when
# the latest ones cannot be read (Canada's 45th Parliament, whose answers
# are only on the House's refused site). Answered questions only; the same
# columns plus the issue.
EARLIER_MAX = 100
EARLIER_DAYS = 365 * 20


def earlier_rows(conn, code, today, limit=EARLIER_MAX):
    """Answered questions on our ground dated before the six months, newest
    first, at most `limit`: country_home.question_rows over EARLIER_DAYS."""
    from src import country_home
    if conn is None:
        return []
    cut = (today - datetime.timedelta(days=WINDOW_DAYS)).isoformat()
    try:
        rows = country_home.question_rows(conn, code, today, days=EARLIER_DAYS)
    except Exception:                                   # noqa: BLE001 - never costs the page
        return []
    out = [dict(q, key_line=q["answer"], ministry=q["dept"]) for q in rows
           if q["answered"] and q.get("answer") and (q["date"] or "") < cut and q["areas"]]
    out.sort(key=lambda q: q["date"] or "", reverse=True)
    return out[:limit]


def earlier_block(rows, labels):
    if not rows:
        return ""
    out = ["## Answered earlier (the {0} most recent before the last six months)".format(len(rows)), "",
           "| Member | Question | Asked of | Answered | Issue | The answer's key line |",
           "|---|---|---|---|---|---|"]
    for q in rows:
        out.append("| {0} | {1} | {2} | {3} | {4} | “{5}” |".format(
            _x(q["who"]) or "-", _link(q["title"], q.get("url")), _x(q["dept"]) or "-",
            (q["date"] or "")[:10] or "-", _x(", ".join(labels.get(a, str(a)) for a in q["areas"])),
            _x(q["key_line"])))
    return "\n".join(out) + "\n"


def questions_page(code, rows, labels, earlier=None):
    from src import country_site, partner
    if not rows and not earlier:
        return None
    if not rows:
        return QUESTIONS_PAGE.format(country=country_site.name_of(code), tables=(
            "*No question on our ground in the last six months.*\n\n" + earlier_block(earlier, labels)))
    grouped = {}
    for q in rows:
        grouped.setdefault(labels.get(q["areas"][0], str(q["areas"][0])), []).append(q)
    head = ("| Member | Question | Asked of | Date | The question as asked | The answer's key line |",
            "|---|---|---|---|---|---|")
    blocks = []
    for label in sorted(grouped, key=lambda k: (partner.topic_rank(k), k)):
        rs = grouped[label]
        blocks += ["## {0} ({1})\n".format(label, len(rs))] + list(head)
        for q in rs:
            if q.get("key_line"):
                answer = "“{0}”{1}".format(_x(q["key_line"]), " ({0})".format(q["note"]) if q.get("note") else "")
            elif q["answered"]:
                answer = "Answered; no key line stored."
            else:
                answer = "No answer stored yet."
            blocks.append("| {0} | {1} | {2} | {3} | {4} | {5} |".format(
                _x(q["who"]) or "-", _link(q["title"], q.get("url")), _x(q["dept"]) or "-",
                (q["date"] or "")[:10] or "-", _x(_clip(q.get("asked") or q.get("takeaway") or "", 400)) or "-",
                answer))
        blocks.append("")
    if earlier:
        blocks.append(earlier_block(earlier, labels))
    return QUESTIONS_PAGE.format(country=country_site.name_of(code), tables="\n".join(blocks))


# ---------------------------------------------------------------- issue pages

def gov_doc_rows(conn, code, today):
    from src import country_site
    if not _table(conn, "gov_docs"):
        return None
    ccs = country_site.members(code)
    since = (today - datetime.timedelta(days=WINDOW_DAYS)).isoformat()
    if not conn.execute("SELECT 1 FROM gov_docs WHERE cc IN ({0}) LIMIT 1".format(",".join("?" * len(ccs))), ccs).fetchone():
        return None                                         # not collected for this country
    return _select(conn, "gov_docs", ("title", "doc_type", "body", "published", "closing_date", "url", "areas"),
                   "WHERE cc IN ({0}) AND substr(published,1,10) >= ? ORDER BY published DESC".format(
                       ",".join("?" * len(ccs))), tuple(ccs) + (since,))


def sec_leg_rows(conn, code, today):
    from src import country_site
    if not _table(conn, "sec_leg"):
        return None
    ccs = country_site.members(code)
    if not conn.execute("SELECT 1 FROM sec_leg WHERE cc IN ({0}) LIMIT 1".format(",".join("?" * len(ccs))), ccs).fetchone():
        return None
    since = (today - datetime.timedelta(days=WINDOW_DAYS)).isoformat()
    return _select(conn, "sec_leg", ("title", "kind", "body", "url", "stage", "stage_date", "deadline", "status", "areas",
                                     "first_seen"),
                   "WHERE cc IN ({0}) AND (COALESCE(stage_date, first_seen) >= ? OR deadline >= ?) "
                   "ORDER BY COALESCE(stage_date, first_seen) DESC".format(",".join("?" * len(ccs))),
                   tuple(ccs) + (since, today.isoformat()))


EDITION_KINDS = ("new", "moved", "law", "updated", "report", "ruling", "gazette", "press", "news", "pedido", "regional")


def issue_data(area, label, tracker_items, gathered, questions, petitions, docs, secleg, verdict_map, today,
               articles=None):
    """Everything the edition holds on one area, for issue_page. `articles`
    is vote_articles' {(cc, key): article or purpose} for the grouping."""
    since = (today - datetime.timedelta(days=WINDOW_DAYS)).isoformat()
    on = lambda it: area in _nums(it.get("areas"))                      # noqa: E731
    data = {"area": area, "since": since}
    data["bills"] = sorted([it for it in tracker_items if it["type"] == "bill" and label in (it.get("areas") or [])],
                           key=lambda it: (it.get("next") or "9999", it["title"]))
    data["items"] = sorted([it for it in gathered if it.get("kind") in EDITION_KINDS and on(it)
                            and (it.get("date") or "") >= since], key=lambda it: it.get("date") or "", reverse=True)
    from src import vote_meanings
    votes = []
    for it in gathered:
        if it.get("kind") != "vote" or not on(it) or (it.get("date") or "") < since:
            continue
        tally = next((ln for ln in it.get("lines") or [] if ln.startswith("Tally")), "")
        m = it.get("meaning") or {}
        key = vote_meanings.item_key(it)
        votes.append({"date": it.get("date"), "title": it.get("title"), "url": it.get("url"),
                      "tally": tally[len("Tally:"):].strip() if tally else "",
                      "yes": m.get("yes") or m.get("meaning_yes") or "",
                      "verdict": verdict_map.get((it.get("cc"), key)),
                      "bill": _bill_key(it), "bill_title": it.get("group_title") or "",
                      "final": bool(it.get("final")),
                      "article": vote_article(it.get("title")) or (articles or {}).get((it.get("cc"), key))})
    data["votes"] = sorted(votes, key=lambda v: v["date"] or "", reverse=True)
    data["debates"] = sorted([it for it in gathered if it.get("kind") == "speech" and on(it)
                              and (it.get("date") or "") >= since], key=lambda it: it.get("date") or "", reverse=True)
    data["questions"] = [q for q in questions if area in q["areas"]]
    data["petitions"] = [p for p in petitions if area in p["areas"]]
    data["docs"] = [d for d in docs or [] if area in _nums(d["areas"])]
    data["secleg"] = [s for s in secleg or [] if area in _nums(s["areas"])]
    return data


# ---------------------------------------------------------------- votes, grouped (VOTES, GROUPED)

# Christopher, 20 October 2026: France's assisted-dying page listed 396
# recorded votes, one row per amendment. A bill with more than GROUP_OVER
# votes on a page is now drawn as one row per article (or, where no article
# is given, per kind of amendment), each with its count, its dates, a tally
# summary ("38 votes: 31 rejected, 7 adopted") and the group's verdict where
# every vote in it shares one (else "mixed"); the votes themselves are in a
# <details> under the row, each with its own tally, what a Yes meant, its
# verdict and its link. Final and whole-bill votes (the edition's `final`
# flag) are kept out of the groups, as their own rows above them. A page
# with no bill over the threshold is drawn exactly as before.
#
# THE BILL is the edition's own grouping key for a vote (`group`: the
# French dossier, the Polish print, the Italian act, ...); a vote without
# one is never grouped. THE ARTICLE is read from the vote's own title, else
# from the start of its amendment's text (amendment_text, read in
# vote_articles); nothing is guessed from anywhere else. WHETHER A VOTE
# CARRIED is the parliament's recorded result where one is stored ("adopté",
# "Verworpen", "Negatived", ...), else the tally's for against against (a
# simple majority); a tie or a tally we cannot read says "result not
# recorded".

GROUP_OVER = 5                  # group a bill's votes when it has more than this many on the page
OTHERS = "Other votes on the bill, one per article or purpose"
VOTE_GROUPS_TOKEN = "@@VOTE-GROUPS@@"   # where vote_groups_html goes into the page

_SUFFIX = r"(?:\s(?:bis|ter|quater|quinquies|sexies|septies|octies|nonies|decies|(?-i:[A-Z]))(?!\w))?"
_ARTICLE_FR = re.compile(r"\b(à|après|avant) l['’]article (premier|liminaire|\d+[a-z]?" + _SUFFIX + r")\b", re.I)
_ARTICLE_IT = re.compile(r"\bEmm?\.\s*(\d+)\.(\d+)")
_ARTICLE = re.compile(r"(?:\b(?:article|articles|artikel|artículo|articolo|artigo|art\.|čl\.|clause|section)|§)\s*"
                      r"(premier|\d+[a-z]?" + _SUFFIX + r"|(?-i:[IVXLC]+)\b)", re.I)
_ARTICLE_START = re.compile(r"^\s*(?:(?:w|in|im|v|à|a|en|no|na|al)\s+)?(?:art\.|artikel|article|artículo|articolo|"
                            r"artigo|čl\.|clause|section|§)\s*(\d+[a-z]?|(?-i:[IVXLC]+)\b)", re.I)
_ADOPTED = ("adopt", "aangenomen", "agreed", "carried", "passed", "approvat", "elfogadva", "prešiel",
            "przyjęt", "angenommen", "aprobad", "aprovad", "accepted")
_REJECTED = ("rejet", "verworpen", "negatived", "defeated", "respint", "elutasítva", "neprešiel", "odrzuc",
             "abgelehnt", "rechaz", "rejeitad", "lost", "rejected", "not carried")
_TALLY = re.compile(r"([\d,]+) for, ([\d,]+) against")
_RESULT = re.compile(r"result as recorded: “([^”]*)”")


def _bill_key(it):
    g = it.get("group")
    if not g:
        return None
    return "/".join(str(x) for x in g) if isinstance(g, (list, tuple)) else str(g)


def vote_article(text):
    """'Article 3', 'After article 3', 'Before article 3' from a vote's
    title, or None. Article numbers stay as the parliament writes them."""
    text = text or ""
    m = _ARTICLE_FR.search(text)
    if m:
        where = {"à": "Article", "après": "After article", "avant": "Before article"}[m.group(1).lower()]
        return "{0} {1}".format(where, m.group(2))
    m = _ARTICLE_IT.search(text)
    if m:
        return ("After article {0}" if m.group(2).startswith("0") else "Article {0}").format(m.group(1))
    m = _ARTICLE.search(text)
    if m:
        return "Article {0}".format(m.group(1))
    return None


def vote_articles(conn, gathered):
    """{(cc, key): article or purpose} for the vote items, from the stored
    amendment text (amendment_text): an article named at the start of the
    amendment's own text ("w art. 1 ...", "V čl. I ..."), else the kind of
    paper voted on ("amendement", "motie"). Read only; {} without the table."""
    if not _table(conn, "amendment_text"):
        return {}
    from src import vote_meanings
    want = {}
    for it in gathered:
        if it.get("kind") == "vote" and it.get("group"):
            want.setdefault(it.get("cc"), set()).add(vote_meanings.item_key(it))
    out = {}
    for cc, keys in want.items():
        keys = sorted(keys)
        for i in range(0, len(keys), 500):
            chunk = keys[i:i + 500]
            for r in conn.execute("SELECT division_key, texts FROM amendment_text WHERE cc = ? AND division_key IN ({0})".format(
                    ",".join("?" * len(chunk))), (cc,) + tuple(chunk)):
                try:
                    texts = json.loads(r[1] or "[]")
                except ValueError:
                    continue
                if not texts:
                    continue
                first = texts[0] or {}
                m = _ARTICLE_START.search(first.get("purpose") or "")
                if m:
                    out[(cc, str(r[0]))] = "Article {0}".format(m.group(1))
                elif first.get("kind"):
                    out[(cc, str(r[0]))] = "{0}, no article given".format(first["kind"])
    return out


def vote_outcome(tally):
    """'adopted', 'rejected' or None from a vote row's tally text."""
    m = _RESULT.search(tally or "")
    if m:
        said = m.group(1).lower()
        if any(w in said for w in _REJECTED):           # "neprešiel" before "prešiel"
            return "rejected"
        if any(w in said for w in _ADOPTED):
            return "adopted"
    m = _TALLY.search(tally or "")
    if m:
        yes, no = (int(x.replace(",", "")) for x in m.groups())
        if yes != no:
            return "adopted" if yes > no else "rejected"
    return None


def _stem(title):
    """A vote title's opening words, as a purpose when no article is given."""
    t = re.split(r"[\d,;:.(]| - ", " ".join((title or "").split()), 1)[0].strip()
    return _clip(t, 60) or "Other votes"


def group_votes(votes):
    """(finals, groups, rest) for a page's votes, or None when no bill has
    more than GROUP_OVER of them (the page is then drawn as before). finals:
    every final or whole-bill vote; groups: [{bill, bill_title, label,
    votes}] for the bills over the threshold; rest: every other vote."""
    count = {}
    for v in votes:
        if v.get("bill"):
            count[v["bill"]] = count.get(v["bill"], 0) + 1
    big = {b for b, n in count.items() if n > GROUP_OVER}
    if not big:
        return None
    finals = [v for v in votes if v.get("final")]
    groups, rest = {}, []
    for v in votes:
        if v.get("final"):
            continue
        if v.get("bill") in big:
            label = v.get("article") or _stem(v.get("title"))
            groups.setdefault((v["bill"], label), {"bill": v["bill"], "bill_title": v.get("bill_title") or "",
                                                   "label": label, "votes": []})["votes"].append(v)
        else:
            rest.append(v)
    for b in big:                         # a row of one vote is no grouping: one row for them all
        ones = [k for k, g in groups.items() if g["bill"] == b and len(g["votes"]) == 1]
        if len(ones) > 1:
            merged = {"bill": b, "bill_title": groups[ones[0]]["bill_title"], "label": OTHERS, "votes": []}
            for k in ones:
                merged["votes"] += groups.pop(k)["votes"]
            merged["votes"].sort(key=lambda v: v["date"] or "", reverse=True)
            groups[(b, OTHERS)] = merged

    def order(g):                         # articles in their order, then the purposes
        label = g["label"]
        m = re.match(r"(Before article|Article|After article) (\d+|premier|liminaire)", label)
        if not m:
            return (3 if label == OTHERS else 1 if label.startswith(("Article", "After", "Before")) else 2, 0, 0, label)
        num = {"liminaire": 0, "premier": 1}.get(m.group(2)) if not m.group(2).isdigit() else int(m.group(2))
        return (0, num, ("Before article", "Article", "After article").index(m.group(1)), label)
    latest = {}
    for g in groups.values():
        latest[g["bill"]] = max([latest.get(g["bill"], "")] + [v["date"] or "" for v in g["votes"]])
    out = sorted(groups.values(), key=lambda g: (-_daynum(latest[g["bill"]]), g["bill"], order(g)))
    return finals, out, rest


def _daynum(date):
    try:
        return datetime.date.fromisoformat((date or "")[:10]).toordinal()
    except ValueError:
        return 0


def group_summary(g):
    """{n, dates, tally, verdict} for one group's row."""
    vs = g["votes"]
    dates = sorted(v["date"] or "" for v in vs if v.get("date"))
    span = "" if not dates else dates[0] if dates[0] == dates[-1] else "{0} to {1}".format(dates[0], dates[-1])
    outs = [vote_outcome(v["tally"]) for v in vs]
    parts = ["{0} {1}".format(outs.count(k), word) for k, word in (("rejected", "rejected"), ("adopted", "adopted"),
                                                                    (None, "result not recorded")) if outs.count(k)]
    tally = "{0} vote{1}: {2}".format(len(vs), "" if len(vs) == 1 else "s", ", ".join(parts))
    verdicts = {v.get("verdict") or "not decided" for v in vs}
    return {"n": len(vs), "dates": span, "tally": tally, "verdict": verdicts.pop() if len(verdicts) == 1 else "mixed"}


VOTE_GROUPS_CSS = (
    "<style>.vg{margin:.6rem 0 1.2rem;font-size:.95em}"
    ".vg-row,.vg summary{display:grid;grid-template-columns:minmax(9rem,2.2fr) 3.5rem 1.6fr 2.2fr 1.4fr;"
    "gap:.6rem;padding:.4rem .5rem;border-bottom:1px solid #EEEEEE}"
    ".vg-row.vg-th{font-weight:700;border-bottom:2px solid #C8D0DC}"
    ".vg-bill{font-weight:700;background:#EEEEEE;padding:.45rem .5rem;margin-top:.6rem}"
    ".vg summary{cursor:pointer;list-style:none}.vg summary::-webkit-details-marker{display:none}"
    ".vg summary span:first-child::before{content:'\\25B8  ';color:#4285f4}"
    ".vg details[open] summary span:first-child::before{content:'\\25BE  '}"
    ".vg details[open] summary{background:#F6F8FB}"
    ".vg details .tablewrap{margin:.3rem 0 .9rem 1.2rem}.vg details table{font-size:.92em}"
    "@media (max-width:640px){.vg-row,.vg summary{grid-template-columns:1fr 1fr}.vg-row.vg-th{display:none}}"
    "</style>")


def vote_groups_html(groups):
    """The grouped votes: per bill a heading, per article one line (a
    <details> summary: the article or purpose, the count, the dates, the
    tally summary and the verdict) that opens on a table of its votes."""
    e = html.escape

    def link(text, url):
        text = e(" ".join((text or "").split()) or "(no title published)")
        return '<a href="{0}">{1}</a>'.format(e(url, quote=True), text) if url else text

    out, bill = [], None
    out.append('<div class="vg-row vg-th"><span>Article or purpose</span><span>Votes</span><span>Dates</span>'
               "<span>Tally</span><span>Verdict</span></div>")
    for g in groups:
        if g["bill"] != bill:
            bill = g["bill"]
            n = sum(len(x["votes"]) for x in groups if x["bill"] == bill)
            name = g["bill_title"] or bill
            out.append('<div class="vg-bill">{0}{1}: {2} vote{3}</div>'.format(
                e(name), "" if name == bill else " ({0})".format(e(bill)), n, "" if n == 1 else "s"))
        sm = group_summary(g)
        inner = ["<tr><th>Date</th><th>Vote</th><th>Tally</th><th>What a Yes meant</th><th>Verdict</th></tr>"]
        for v in g["votes"]:
            inner.append("<tr><td>{0}</td><td>{1}</td><td>{2}</td><td>{3}</td><td>{4}</td></tr>".format(
                e(v["date"] or ""), link(v["title"], v.get("url")), e(_x(v["tally"])) or "-",
                e(_x(v["yes"])) or "-", e(_x(v["verdict"])) or "not decided"))
        out.append('<details><summary><span>{0}</span><span>{1}</span><span>{2}</span><span>{3}</span>'
                   '<span>{4}</span></summary><div class="tablewrap"><table>{5}</table></div></details>'.format(
                       e(g["label"]), sm["n"], e(sm["dates"]) or "-", e(sm["tally"]), e(sm["verdict"]), "".join(inner)))
    return VOTE_GROUPS_CSS + '<div class="vg">' + "".join(out) + "</div>"


def issue_html(data, name, country, today, not_collected=(), extra=""):
    """One area's page as HTML: issue_page's Markdown through
    partner.to_html, with the grouped votes put in where it marks them."""
    from src import partner
    page = brand.lift(partner.to_html(issue_page(data, name, country, today, not_collected, extra),
                                      "{0} - {1} issue page".format(name, country)), "Issue page · " + html.escape(country))
    grouped = group_votes(data["votes"])
    if grouped:
        page = page.replace("<p>{0}</p>".format(VOTE_GROUPS_TOKEN), vote_groups_html(grouped[1]), 1)
    return page


SECTION_KEYS = ("bills", "items", "votes", "debates", "questions", "petitions", "docs", "secleg")


# ---------------------------------------------------------------- debates, with who spoke (DEBATES)

# Christopher, 22 October 2026, "build the Canadian debates link": an
# edition whose debate items say who spoke (the item's `speakers`: name,
# party as the record printed it, store key; Canada's, src/editions/ca.py
# DEBATES) gets the UK issue page's fuller Debates table: one row per debate
# and day (a committee: per meeting), the chamber, who spoke, each member
# linked to their profile on this site where they have one, the witnesses
# for a committee, and the debate linked to the official record. An edition
# whose items carry no speakers keeps the three-column table.
SPEAKERS_SHOWN = 8              # members named in a row; the rest are counted
WITNESSES_SHOWN = 4


def link_speakers(gathered, profiles_dir=None):
    """Give each named speaker of a debate item the address of their profile
    page (src/member_cards.profile_url: the profile files the weekly wrote),
    where they have one. In place; returns how many were linked."""
    from src import member_cards
    index, linked = {}, 0
    for it in gathered:
        if it.get("kind") != "speech" or not it.get("speakers"):
            continue
        cc = it.get("cc")
        if cc not in index:
            try:
                index[cc] = member_cards.profile_urls(cc, profiles_dir or member_cards.PROFILES_DIR)
            except Exception:                               # noqa: BLE001
                index[cc] = {}
        for sp in it["speakers"]:
            if sp.get("key") and not sp.get("url"):
                sp["url"] = member_cards.profile_url(index[cc], sp["key"], sp.get("roster") or sp.get("name"))
            linked += bool(sp.get("url"))
    return linked


def _speaker_md(sp):
    name = _x(sp.get("name")).replace("[", "(").replace("]", ")") or "an unnamed speaker"
    name = "[{0}]({1})".format(name, sp["url"]) if sp.get("url") else name
    return name + (" ({0})".format(_x(sp["party"])) if sp.get("party") else "")


def debates_table(debates):
    """The Debates section for items that say who spoke (DEBATES)."""
    out = ["## Debates ({0})".format(len(debates)), "",
           "*One row per debate and day, or per committee meeting, on our ground by the edition's own "
           "classification. The debate links to the official record; a member's name links their "
           "profile here. A speech is activity, not a stance. Why it is here: the session judge's line where "
           "it has read the debate, else the terms it was matched on.*", "",
           "| Date | Debate | Chamber | Who spoke | Why it is here |", "|---|---|---|---|---|"]
    for it in debates:
        sps = it.get("speakers") or []
        who = ", ".join(_speaker_md(sp) for sp in sps[:SPEAKERS_SHOWN])
        if len(sps) > SPEAKERS_SHOWN:
            who += " and {0} more".format(len(sps) - SPEAKERS_SHOWN)
        wit = it.get("witnesses") or []
        if wit:
            who += ("; " if who else "") + "witnesses: " + "; ".join(_x(w) for w in wit[:WITNESSES_SHOWN]) + (
                " and {0} more".format(len(wit) - WITNESSES_SHOWN) if len(wit) > WITNESSES_SHOWN else "")
        said = it.get("judge_why") or (
            "matched on: " + ", ".join(it["terms"][:4]) if it.get("terms") else it.get("takeaway") or "")
        out.append("| {0} | {1} | {2} | {3} | {4} |".format(
            it.get("date") or "", _link(_clip(it.get("title") or "", 200), it.get("url")),
            _x(it.get("chamber")) or "-", who or "-", _x(_clip(said, 300)) or "-"))
    return out + [""]


def issue_page(data, name, country, today, not_collected=(), extra=""):
    """One area's page, in the UK issue page's Markdown."""
    out = ["# {0} - {1}".format(name, country), "",
           "Everything the {0} monitor holds on this area: the bills we track, what the edition carried since "
           "{1}, the recorded votes, debates, questions and answers, petitions, government publications and "
           "secondary legislation. Public record and the monitor's own scoring; refreshed with the edition. "
           "Generated {2}.".format(country, data["since"], today.isoformat()), ""]
    if data["bills"]:
        out += ["## Bills we track ({0})".format(len(data["bills"])), "",
                "| Bill | Stage | Next key date | Last activity |", "|---|---|---|---|"]
        for b in data["bills"]:
            ref = next((str(k) for k in b.get("keys") or [] if k), "")
            title = _link(b["title"], b.get("url")) + (" ({0})".format(_x(ref)) if ref and ref not in b["title"] else "")
            where = _x(b.get("where")) if b.get("where") not in (None, "", "-", country) else ""
            stage = ", ".join(x for x in (where, _x(_clip(b.get("stage") or "", 120))) if x)
            nxt = "{0}: {1}".format(b["next"], _x(b.get("next_label"))) if b.get("next") else "none set"
            out.append("| {0} | {1} | {2} | {3} |".format(title, stage or "-", nxt, b.get("date") or "-"))
        out.append("")
    if data["items"]:
        from src import country_edition as ce
        out += ["## In the editions ({0})".format(len(data["items"])), "", "| Date | Type | Item | Why it matters |",
                "|---|---|---|---|"]
        for it in data["items"]:
            kind = ce.KIND_NAMES.get(it["kind"], (it["kind"],))[0]
            out.append("| {0} | {1} | {2} | {3} |".format(it.get("date") or "", kind, _link(it.get("title"), it.get("url")),
                                                         _x(it.get("judge_why") or it.get("takeaway")) or "-"))
        out.append("")
    if data["votes"]:
        head = ["| Date | Vote | Tally | What a Yes meant | Verdict |", "|---|---|---|---|---|"]

        def rows(vs):
            return ["| {0} | {1} | {2} | {3} | {4} |".format(v["date"] or "", _link(v["title"], v["url"]),
                                                            _x(v["tally"]) or "-", _x(v["yes"]) or "-",
                                                            _x(v["verdict"]) or "not decided") for v in vs]
        out += ["## Recorded votes ({0})".format(len(data["votes"])), ""]
        grouped = group_votes(data["votes"])
        if not grouped:
            out += head + rows(data["votes"])
        else:
            finals, groups, rest = grouped
            n = sum(len(g["votes"]) for g in groups)
            out += ["*A bill with more than {0} votes here is shown one row per article (or per kind of vote where "
                    "no article is given); open a row to see each of its votes. Final and whole-bill votes are listed "
                    "first.*".format(GROUP_OVER), ""]
            if finals:
                out += ["### Final and whole-bill votes ({0})".format(len(finals)), ""] + head + rows(finals) + [""]
            out += ["### Amendments and other votes, by bill and article ({0} votes in {1} rows)".format(n, len(groups)),
                    "", VOTE_GROUPS_TOKEN, ""]
            if rest:
                out += ["### Other votes ({0})".format(len(rest)), ""] + head + rows(rest)
        out += ["", "*A verdict, which way a vote cut for us, is shown only where one has been settled; "
                "\"not decided\" means none has. What a Yes meant is the vote's own wording in English "
                "(src/vote_meanings.py), never a verdict.*", ""]
    if data["debates"] and any(it.get("speakers") is not None for it in data["debates"]):
        out += debates_table(data["debates"])
    elif data["debates"]:
        out += ["## Debates ({0})".format(len(data["debates"])), "", "| Date | Debate | What was said |", "|---|---|---|"]
        for it in data["debates"]:
            said = it.get("judge_why") or it.get("takeaway") or next(iter(it.get("lines") or []), "")
            out.append("| {0} | {1} | {2} |".format(it.get("date") or "", _link(it.get("title"), it.get("url")),
                                                   _x(_clip(said, 300)) or "-"))
        out.append("")
    if data["questions"]:
        out += ["## Questions and answers ({0})".format(len(data["questions"])), "",
                "| Date | Question | Asked of | The answer's key line |", "|---|---|---|---|"]
        for q in data["questions"]:
            ans = "“{0}”".format(_x(q["key_line"])) if q.get("key_line") else (
                "answered; no key line stored" if q["answered"] else "no answer stored yet")
            out.append("| {0} | {1} | {2} | {3} |".format((q["date"] or "")[:10], _link(q["title"], q.get("url")),
                                                         _x(q["dept"]) or "-", ans))
        out.append("")
    if data["petitions"]:
        out += ["## Petitions ({0})".format(len(data["petitions"])), "",
                "| Platform | Petition | Signatures | Where it stands |", "|---|---|---|---|"]
        for p in data["petitions"]:
            out.append("| {0} | {1} | {2} | {3} |".format(
                _x(p["where"]), _link(p["action"], p["url"]),
                "{0:,}".format(p["signatures"]) if p["signatures"] is not None else "not published", _x(p["milestone"])))
        out.append("")
    if data["docs"]:
        out += ["## Government publications ({0})".format(len(data["docs"])), "",
                "| Date | Document | Published by | Type |", "|---|---|---|---|"]
        for d in data["docs"]:
            out.append("| {0} | {1} | {2} | {3} |".format((d["published"] or "")[:10], _link(d["title"], d["url"]),
                                                         _x(d["body"]) or "-", _x((d["doc_type"] or "").replace("_", " ")) or "-"))
        out.append("")
    if data["secleg"]:
        out += ["## Secondary legislation ({0})".format(len(data["secleg"])), "",
                "| Measure | Made by | Stage | Deadline |", "|---|---|---|---|"]
        for s in data["secleg"]:
            stage = ", ".join(x for x in (_x(s["stage"]), (s["stage_date"] or "")[:10]) if x)
            out.append("| {0} | {1} | {2} | {3} |".format(_link(s["title"], s["url"]), _x(s["body"]) or "-",
                                                         stage or _x(s["status"]) or "-", (s["deadline"] or "")[:10] or "-"))
        out.append("")
    if extra:
        out += [extra, ""]
    if not any(data[k] for k in SECTION_KEYS) and not extra:
        out += ["*Nothing on this area in the store in the last six months. That is what has been "
                "collected for {0}, not what exists.*".format(country), ""]
    if not_collected:
        out += ["*Not collected for {0}: {1}. Those sections are left out rather than shown empty.*".format(
            country, "; ".join(not_collected)), ""]
    return "\n".join(out)


# Germany's own sections (moved here from src/de_issuepages.py on 20 October
# 2026, when the older /de-issues.html pages it built were retired: these
# pages carry everything they showed, and partner_site/vercel.json sends the
# old addresses here). Read only, as there; the reasoning is kept with it.

DE_DIRECTION = {2: "with us, strongly", 1: "with us", 0: "neutral or unclear",
                -1: "against us", -2: "against us, strongly"}


def de_seat(constituency, mandate_won):
    """The seat a member HOLDS, never the one they stood in.

    abgeordnetenwatch's `constituency` is where they were a candidate, and
    mandate_won says whether they won it. Three members share "103 -
    München-Giesing": one won it and two entered from the list. Printing the
    constituency for all of them told a reader that Fabian Jacobi represents
    Köln I -- he stood there and came in on the Landesliste, and a campaign
    mobilising Köln I constituents to write to "their MP" would have been
    writing to the wrong person.
    """
    if mandate_won == "constituency" and constituency:
        return constituency
    if mandate_won == "list":
        return "list ({0})".format(constituency.split(" (")[0]) if constituency else "list"
    return "-"


def _de_has(row, area):
    try:
        return area in json.loads(row["areas"] or "[]")
    except (TypeError, ValueError, IndexError, KeyError):
        return False


def _de_rows(conn, sql, params=()):
    try:
        return conn.execute(sql, params).fetchall()
    except Exception:                                       # noqa: BLE001
        return []                      # a table this store predates


def german_collect(conn, area, today):
    """Germany's own sections for one area: members who have SPOKEN on it
    with their stance placement and the seat they hold, committee reports and
    laid papers, the Constitutional Court's cases and the Bundestag's and
    Länder's recorded votes (de_divisions). Read only."""
    since = (today - datetime.timedelta(days=WINDOW_DAYS)).isoformat()
    got = {}
    got["voices"] = [r for r in _de_rows(
        conn,
        "SELECT s.speaker, s.party, s.date, s.excerpt, s.areas, st.stance, "
        "m.constituency, m.mandate_won, m.profile_url "
        "FROM de_speeches s "
        "LEFT JOIN stance st ON st.ref = 'de-speech:' || s.speech_id "
        "LEFT JOIN de_members m ON m.person_id = s.person_id "
        "WHERE s.date >= ? AND s.areas IS NOT NULL ORDER BY s.date DESC",
        (since,)) if _de_has(r, area)]
    got["reports"] = [r for r in _de_rows(
        conn, "SELECT * FROM de_committee_reports WHERE datum >= ? AND areas "
        "IS NOT NULL ORDER BY datum DESC", (since,)) if _de_has(r, area)]
    got["court"] = [r for r in _de_rows(
        conn, "SELECT * FROM de_judgments WHERE areas IS NOT NULL "
        "ORDER BY case_no") if _de_has(r, area)]
    got["divisions"] = [r for r in _de_rows(
        conn, "SELECT * FROM de_divisions WHERE areas IS NOT NULL "
        "ORDER BY date DESC") if _de_has(r, area)]
    return got


def german_render(data):
    """Germany's own sections in the issue page's Markdown, or "". No stance
    placement of an individual is presented as a verdict, and what a
    division meant is never inferred: tallies only."""
    x = lambda s: " ".join((s or "").split()).replace("|", "/")   # noqa: E731
    out = []
    if data["voices"]:
        out += ["## Who has spoken ({0})".format(len(data["voices"])), "",
                "*A member's own words, with how the stance pass read them "
                "and the seat they hold. A directly elected member answers to "
                "a constituency; a list member does not, which changes who "
                "can usefully write to them.*", "",
                "| Date | Member | Fraktion | Seat | Read as | Said |",
                "|---|---|---|---|---|---|"]
        for v in data["voices"]:
            out.append("| {0} | {1} | {2} | {3} | {4} | {5} |".format(
                v["date"] or "?", x(v["speaker"]), x(v["party"]) or "-",
                de_seat(v["constituency"], v["mandate_won"]),
                DE_DIRECTION.get(v["stance"], "not yet scored"), x(v["excerpt"])[:150]))
        out.append("")
    if data["reports"]:
        out += ["## Committee reports and laid papers ({0})".format(len(data["reports"])), "",
                "| Date | Committee | Paper |", "|---|---|---|"]
        for r in data["reports"]:
            out.append("| {0} | {1} | {2} |".format(
                r["datum"] or "?", x(r["committee"]) or "not yet published by DIP", x(r["titel"])[:130]))
        out.append("")
    if data["court"]:
        out += ["## Before the Constitutional Court ({0})".format(len(data["court"])), "",
                "*The court publishes a stage, never a judgment date.*", "",
                "| Case | Senate | Stage | About |", "|---|---|---|---|"]
        for c in data["court"]:
            out.append("| {0} | {1} | {2} | {3} |".format(
                c["case_no"], x(c["senat"]) or "?", x(c["stage"]) or "?", x(c["subject"])[:150]))
        out.append("")
    if data["divisions"]:
        out += ["## Recorded votes ({0})".format(len(data["divisions"])), "",
                "**No verdicts.** Tallies only: which way a German division "
                "ran for us is a signed human judgement.", "",
                "| Date | Parliament | Vote | Tally |", "|---|---|---|---|"]
        for d in data["divisions"]:
            out.append("| {0} | {1} | {2} | {3} yes / {4} no |".format(
                d["date"] or "?", x(d["parliament_label"]) or "?", x(d["label"]), d["yes"] or 0, d["no"] or 0))
        out.append("")
    return "\n".join(out).strip()


def german_extra(conn, area, name, today):
    """What Germany's issue pages show that the generic page does not: who
    has spoken, committee papers, the Constitutional Court and the
    Bundestag's and Länder's recorded votes. "" when the store holds none."""
    return german_render(german_collect(conn, area, today))


# ---------------------------------------------------------------- the 5CA

FCA_COLS = ("++", "+", "0", "-", "--")


# The EU's 5CA (21 October 2026, branch eu-5ca-page). The European Parliament
# has one cross-issue grid, not a sheet per area: tools/make_eu_5ca.py places
# every MEP over the signed EP readings (and, for an MEP with none attended,
# the automatic verdicts, at + or - only) in briefs/eu-5ca.csv, the sheet
# already published, in the Brief template's shape (Decision-Maker | Country
# | Group | Column | Comments). Until then the staff site's EU edition had no
# 5CA page (country_pages globbed data/5ca/eu-5ca-*.csv, which nothing
# writes). It is drawn here as one chamber with one "area", all the signed
# readings together, the Group as the party and the member state as the
# seat. Column 0 is "no signed reading attended", not a placement, so those
# MEPs are left out, as make_eu_5ca's own count ("places 716") leaves them.
# The CSV carries no evidence count: with the store at hand it is the
# number of readings (signed, or automatic for an [AUTOMATIC] row) the MEP
# voted on either way; without it, the least the column needs (++ and -
# two, + and -- one), so a page never claims more than the grid shows.
EU_SHEET = os.path.join(ROOT, "briefs", "eu-5ca.csv")
EU_AREA = ("all", "All signed EP readings")
EU_MIN_EVIDENCE = {"++": 2, "+": 1, "-": 2, "--": 1}


def _eu_evidence(conn):
    """{(name, country): (signed readings voted on, automatic ones)} from
    the store, or {} without the EP tables."""
    if conn is None or not (_table(conn, "eu_votes") and _table(conn, "eu_meps")
                            and _table(conn, "eu_divisions")):
        return {}
    _tools()
    import make_eu_5ca
    signed = {d["vote_id"] for d in make_eu_5ca.signed_divisions(conn)}
    auto = {d["vote_id"] for d in make_eu_5ca.automatic_divisions(conn)}
    if not (signed or auto):
        return {}
    names = {r[0]: (r[1], r[2]) for r in conn.execute("SELECT person_id, name, country FROM eu_meps")}
    out = {}
    for pid, vote_id in conn.execute("SELECT person_id, vote_id FROM eu_votes "
                                     "WHERE position IN ('favor', 'against')"):
        key = names.get(pid)
        if key is None or (vote_id not in signed and vote_id not in auto):
            continue
        s_n, a_n = out.get(key, (0, 0))
        out[key] = (s_n + (vote_id in signed), a_n + (vote_id in auto))
    return out


def eu_sheet(path=None, conn=None):
    """The EP's chamber, in fiveca_sheets' shape, from briefs/eu-5ca.csv,
    or None when the sheet is missing or places nobody."""
    path = path or EU_SHEET
    if not os.path.exists(path):
        return None
    csv.field_size_limit(1 << 24)
    counts = _eu_evidence(conn)
    rows = []
    with open(path, encoding="utf-8", newline="") as handle:
        for r in csv.DictReader(handle):
            who = " ".join((r.get("Decision-Maker") or "").split())
            col = (r.get("Column") or "").strip()
            if not who or col not in EU_MIN_EVIDENCE:
                continue
            automatic = "[AUTOMATIC]" in who
            name = re.sub(r"\s*\[[A-Z]+\]$", "", who).strip()
            country = (r.get("Country") or "").strip()
            signed_n, auto_n = counts.get((name, country), (0, 0))
            evidence = (auto_n if automatic else signed_n) or EU_MIN_EVIDENCE[col]
            rows.append({"who": who, "name": name + (" [AUTOMATIC]" if automatic else ""),
                         "party": (r.get("Group") or "").strip() or "Unknown",
                         "seat": country or "-", "col": FCA_COLS.index(col), "evidence": evidence,
                         "derived": False})
    if not rows:
        return None
    return {"cc": "eu", "part": "ep", "name": CHAMBER_NAMES["ep"], "areas": [EU_AREA],
            "rows": {EU_AREA[0]: rows}, "note": (
                "Placements come from the European Parliament's 5CA grid (briefs/eu-5ca.csv): a member is "
                "placed\nby the EP roll calls on our ground that a named person has signed off; an MEP who "
                "attended none is\nplaced at + or - only by automatic verdicts from our settled positions "
                "and marked AUTOMATIC.")}


def fiveca_sheets(code, labels, directory=None, eu_path=None, conn=None):
    """{chamber part: {"name", "areas": [(area, label)], "rows": {area: [row]}}}
    from the country's published 5CA sheets. A row: {who, name, party, seat,
    col (index into FCA_COLS), evidence}. Totals, footers and former members
    are left out, as the UK sheets count sitting members only. The EU's one
    cross-issue grid comes from briefs/eu-5ca.csv (eu_sheet)."""
    from src import country_site
    directory = directory or FIVECA_DIR
    by_slug = area_by_slug(labels)
    csv.field_size_limit(1 << 24)
    out = {}
    for cc in country_site.members(code):
        for path in sorted(glob.glob(os.path.join(directory, "{0}-5ca-*.csv".format(cc)))):
            m = re.match(r"^{0}-5ca-([a-z]+)-(.+)\.csv$".format(re.escape(cc)), os.path.basename(path))
            if not m or re.search(r"\d{4}-\d{2}-\d{2}$", m.group(2)):
                continue
            part, area = m.group(1), by_slug.get(m.group(2))
            if part not in CHAMBER_NAMES or area is None or area in HIDDEN:
                continue
            ch = out.setdefault((cc, part), {"cc": cc, "part": part, "name": CHAMBER_NAMES[part], "areas": [], "rows": {}})
            rows = []
            with open(path, encoding="utf-8", newline="") as handle:
                for r in csv.DictReader(handle):
                    who = " ".join((r.get("Decision-Maker") or "").split())
                    if not who or who.startswith(("Totals", "Readings for")) or "[FORMER]" in who:
                        continue
                    col = next((k for k, c in enumerate(FCA_COLS) if (r.get(c) or "").strip() == "1"), None)
                    if col is None:
                        continue
                    try:
                        evidence = int(r.get("Evidence items") or 0)
                    except ValueError:
                        evidence = 0
                    name = re.sub(r"\s*\[[A-Z]+\]$", "", who)
                    name = name.split(" (")[0].split(" - ")[0].strip()
                    if (cc, part) == ("ca", "senate"):
                        # The sheet keeps the Senate's 'Simons, Paula' (the
                        # profiles match on it); the page shows 'Paula Simons'.
                        from src.member_profiles import senator_display
                        name = senator_display(name)
                    seat = (r.get("Where") or r.get("Seat") or r.get("Province") or "").strip()
                    if not seat:
                        tail = re.search(r"\)\s*-\s*(.+?)(?:\s*\[[A-Z]+\])?$", who)
                        seat = tail.group(1) if tail else ""
                    rows.append({"who": who, "name": name, "party": (r.get("Party") or "").strip() or "Unknown",
                                 "seat": seat or "-", "col": col, "evidence": evidence,
                                 "derived": "[DERIVED]" in who})
            if rows:
                ch["areas"].append((area, labels.get(area, str(area))))
                ch["rows"][area] = rows
    chambers = [c for c in out.values() if c["rows"]]
    if "eu" in country_site.members(code):
        ep = eu_sheet(eu_path, conn)
        if ep:
            chambers.append(ep)
    chambers.sort(key=lambda c: (c["cc"], CHAMBER_ORDER.index(c["part"]) if c["part"] in CHAMBER_ORDER else 99))
    for c in chambers:
        c["areas"].sort(key=lambda a: a[1])
        c["key"] = c["part"] if len({x["cc"] for x in chambers}) == 1 else "{0}-{1}".format(c["cc"], c["part"])
    return chambers


def fiveca_dataset(chamber):
    """The UK pages' partner datasets for one chamber: (sheets/chamber
    dataset, matrix dataset, members by id)."""
    members, ids = {}, {}
    placements = {}
    for area, _label in chamber["areas"]:
        key = str(area)
        placements[key] = {}
        for r in chamber["rows"][area]:
            mid = ids.setdefault(r["who"], len(ids) + 1)
            members.setdefault(mid, {"i": mid, "n": r["name"] + (" [DERIVED]" if r["derived"] else ""),
                                     "p": r["party"], "s": r["seat"]})
            placements[key][str(mid)] = [r["col"], r["evidence"], -1, -1]
    sheets = {"members": list(members.values()), "placements": placements, "reasons": [], "moves": {}, "since": None}
    rank = {0: 2, 1: 1, 2: 0, 3: -1, 4: -2}
    mx = {}
    areas = chamber["areas"]
    for index, (area, _label) in enumerate(areas):
        for mid, (col, n, _t, _r) in ((int(k), v) for k, v in placements[str(area)].items()):
            m = mx.setdefault(mid, dict(members[mid], c=[None] * len(areas), f=[None] * len(areas), e=0))
            if n:                                   # no evidence: a dash, never a zero (make_5ca_matrix)
                m["c"][index] = col
                m["e"] += n
    for m in mx.values():
        placed = [v for v in m["c"] if v is not None]
        m["t"] = sum(rank[v] for v in placed)
        m["w"] = sum(1 for v in placed if rank[v] > 0)
        m["a"] = sum(1 for v in placed if rank[v] < 0)
    matrix = {"areas": [label for _a, label in areas], "members": sorted(mx.values(), key=lambda m: -m["t"])}
    return sheets, matrix, members


# The UK templates' words that do not travel, and what a country page says.
# Each old string is checked against the UK template by the tests, so a
# change there fails loudly rather than drawing a country page with UK words.
FCA_SWAPS_SHEETS = (
    ('(HOUSE === "Commons" ? " MPs" : " peers")', '" members"'),
    ("House of __HOUSE__ &middot;", "__CHAMBER__ &middot;"),
    ('placeholder="Name, constituency, party or postcode"', 'placeholder="Name, seat or party"'),
    ("if (/\\d/.test(q.value)) await postcode(q.value);", ""),
)
FCA_SWAPS_MATRIX = (
    ('placeholder="Find a member: name, constituency, party or postcode"', 'placeholder="Find a member: name, seat or party"'),
    # The UK card's photo is the Members API thumbnail by UK member id; a
    # country's member ids here are the sheet's row numbers (fiveca_dataset),
    # so the UK URL drew a stranger's portrait or a broken image (found 22
    # October 2026). A country card shows the member's initials, as the UK
    # card does when its image fails (src/member_cards.py has the photos).
    ("""'<div class="mc"><img class="ph" loading="lazy" alt="" src="https://members-api.parliament.uk/api/Members/' + m.i + '/Thumbnail">'""",
     """'<div class="mc"><span class="ph" style="display:inline-flex;align-items:center;justify-content:center;'"""
     """ + 'flex:none;font-weight:700;font-size:15px;color:#4285f4;background:#EAF1FE">' + esc(String(m.n).replace(/\\s*\\[[A-Z]+\\]$/, '')"""
     """.split(/[\\s,]+/).filter(Boolean).slice(0, 2).map(w => w[0].toUpperCase()).join('')) + '</span>'"""),
    ("if (/\\d/.test(q.value)) await postcode(q.value);", ""),
)
FCA_SWAPS_CHAMBER = (
    ('const WHO = HOUSE === "Commons" ? "MPs" : "peers";', 'const WHO = "members";'),
)
SHEETS_NOTE_UK = ("Placements are suggestions\nfrom the evidence ledger, strongest evidence first: a recorded vote "
                  "outranks a speech, a\nspeech a motion, a motion a question, and a free vote outranks a whipped one.")
FCA_BANNER = (
    "<strong>CitizenGO staff edition.</strong> Prepared by CitizenGO from {country}'s published record: every "
    "placement is a member's own recorded votes (and, where the sheet says so, speeches) on readings CitizenGO "
    "has reviewed and signed off; a member marked DERIVED carries their party group's vote, not one of their own. "
    "The gradient is CitizenGO's campaign assessment, not the member's stated position, and is a working draft. "
    "Please do not circulate.")


def _swap(page, swaps, what):
    for old, new in swaps:
        if old not in page:
            raise ValueError("5CA template changed: {0!r} not in the UK {1} template".format(old, what))
        page = page.replace(old, new)
    return page


def _tools():
    tools = os.path.join(ROOT, "tools")
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import make_5ca_web
    import make_5ca_matrix
    return make_5ca_web, make_5ca_matrix


def fiveca_pages(code, chamber, today):
    """{file name: page} for one chamber: sheets, matrix and Chamber, drawn
    from the UK's templates."""
    from src import brand, country_site, parties
    web, matrix_tool = _tools()
    sheets, matrix, _members = fiveca_dataset(chamber)
    country = country_site.name_of(code)
    cname = chamber["name"] + ("" if len(country_site.members(code)) == 1 else " ({0})".format(country_site.name_of(chamber["cc"])))
    banner = FCA_BANNER.format(country=country_site.name_of(chamber["cc"]))
    options = "".join('<option value="{0}">{1}</option>'.format(a, html.escape(label)) for a, label in chamber["areas"])
    stamp = today.isoformat()
    data = json.dumps(sheets, separators=(",", ":"), ensure_ascii=False)
    page = _swap(web.PAGE, FCA_SWAPS_SHEETS, "sheets")
    page = page.replace(SHEETS_NOTE_UK, chamber.get("note") or (
        "Placements come from {0}'s 5CA sheets: a member is placed\nonly by readings a "
        "named person has signed off, and DERIVED marks a party group's vote.".format(html.escape(country))))
    page = (brand.inject(parties.inject(page)).replace("__BANNER__", banner)
            .replace("__HOUSE_NAME__", html.escape(cname)).replace("__CHAMBER__", html.escape(cname))
            .replace("__WHO__", "members").replace("__PROFILE_PREFIX__", "")
            .replace("__TITLE__", "Five Column Analysis sheets - {0}".format(html.escape(cname)))
            .replace("__SUBTITLE__", "working sheets").replace("__HOUSE__", "Commons")
            .replace("__AREA_OPTIONS__", options).replace("__STAMP__", stamp)
            .replace("__DATASET__", data.replace("</", "<\\/")))
    with open(matrix_tool.TEMPLATE, encoding="utf-8") as handle:
        mpage = _swap(handle.read(), FCA_SWAPS_MATRIX, "matrix")
    mpage = (brand.inject(parties.inject(mpage)).replace("__BANNER__", banner)
             .replace("__TITLE__", "Cross-issue matrix - {0}".format(html.escape(cname)))
             .replace("__HOUSE_LABEL__", html.escape(cname)).replace("__WHO__", "members")
             .replace("__PROFILE_PREFIX__", "").replace("__STAMP__", stamp)
             .replace("__DATASET__", json.dumps(matrix, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")))
    with open(web.CHAMBER_TEMPLATE, encoding="utf-8") as handle:
        cpage = _swap(handle.read(), FCA_SWAPS_CHAMBER, "chamber")
    monday = today - datetime.timedelta(days=today.weekday())
    cpage = (brand.inject(parties.inject(cpage)).replace("__BANNER__", banner)
             .replace("__HOUSE_NAME__", html.escape(cname)).replace("__HOUSE_LABEL__", html.escape(cname))
             .replace("__HOUSE__", "Commons").replace("__AREA_OPTIONS__", options)
             .replace("__STAMP__", "{0} {1}".format(monday.day, monday.strftime("%B %Y")))
             .replace("__DATASET__", data.replace("</", "<\\/")))
    key = chamber["key"]
    return {"5ca-sheets-{0}.html".format(key): page, "5ca-matrix-{0}.html".format(key): mpage,
            "5ca-chamber-{0}.html".format(key): cpage}


# ---------------------------------------------------------------- debate packs

def country_packs(code, root=None):
    """The edition's real packs, newest first: (folder, row). A pack marked
    "sample" is left out; a German pack (src/de_debatepack.py) has no
    pack.json and is read from its roundup."""
    from src import country_site, debate_packs
    root = root or PACKS_DIR
    names = debate_packs._area_names()
    out = []
    for cc in country_site.members(code):
        for folder in sorted(glob.glob(os.path.join(root, "{0}-*".format(cc), ""))):
            slug_ = os.path.basename(folder.rstrip(os.sep))
            m = re.match(r"^{0}-(\d{{4}}-\d{{2}}-\d{{2}})-".format(cc), slug_)
            if not m:
                continue
            meta = {}
            try:
                with open(os.path.join(folder, "pack.json"), encoding="utf-8") as handle:
                    meta = json.load(handle)
            except (OSError, ValueError):
                meta = {}
            if meta.get("sample"):
                continue
            body = debate_packs._read(os.path.join(folder, "pack.md")) or debate_packs._read(os.path.join(folder, "roundup.md"))
            if not body:
                continue
            title = meta.get("title") or next((ln[2:].strip() for ln in body.splitlines() if ln.startswith("# ")), slug_)
            who = re.search(r"(\d+) speakers?", body)
            yes, no, blank = debate_packs.onside(debate_packs._read(os.path.join(folder, "checklist.md")))
            out.append((folder, {
                "slug": slug_, "title": title, "house": meta.get("chamber") or "", "place": CHAMBER_NAMES.get(
                    meta.get("chamber") or "", (meta.get("chamber") or country_site.name_of(cc)).title()),
                "date": meta.get("date") or m.group(1),
                "areas": [debate_packs.short_area(names[a]) for a in (meta.get("areas") or []) if a in names and a != 11],
                "speakers": int(who.group(1)) if who else len(meta.get("speakers") or []), "contributions": None,
                "yes": yes, "no": no, "blank": blank,
                "parts": [label for label, files in debate_packs.PARTS if any(os.path.exists(os.path.join(folder, f)) for f in files)]}))
    out.sort(key=lambda p: (p[1]["date"], p[1]["slug"]), reverse=True)
    return out


def packs_library(code, packs):
    """The UK library page (debate_packs.render) over the country's packs,
    linked under /<code>/debate-packs/."""
    from src import brand, country_site, debate_packs, parties
    page = debate_packs.render([row for _f, row in packs], None, "", {}, root=None)    # no UK quote search or allies board
    # The library's key-debate box read the UK's feed (/debate-today.json) and
    # linked the UK's live page (found 22 October 2026): the country's own.
    if debate_packs.TODAY_JS not in page:
        raise ValueError("debate packs template changed: the key-debate script is not the UK's")
    page = page.replace(debate_packs.TODAY_JS, debate_packs.country_today_js(code))
    page = page.replace(debate_packs.UK_LEDE, "")             # the UK's own sources and its Clips page
    base = "/{0}/debate-packs/".format(code)
    page = page.replace('href="/debate-packs/', 'href="' + base)
    page = page.replace("UK packs only for now. Footage and thumbnails are Parliament's, licensed by the Parliamentary Recording Unit: "
                        "check its terms before a clip goes into anything public.",
                        "{0}'s packs: the pack, the members and the onside check, in the parliament's own "
                        "language. No clips or social for the countries yet.".format(country_site.name_of(code)))
    lede = "One pack per key debate in Parliament: the round-up, the report, the videos, the key quotes and the social posts."
    if lede not in page:
        raise ValueError("debate packs template changed: the lede is not the UK's")
    page = page.replace(lede, "One pack per key debate in {0}: the pack, the members and the onside check.".format(
        country_site.name_of(code)))
    if not packs:
        note = empty_library_note(code)
        if note and EMPTY_UK in page:
            page = page.replace(EMPTY_UK, html.escape(note))
    return parties.inject(brand.inject(page))


EMPTY_UK = "No debate packs yet. The evening check makes one when a key debate happens."


def empty_library_note(code):
    """What an edition's empty pack library says (23 October 2026: Chris, 'source
    the data where we are short'): the trigger and window of the weekly that
    makes its packs (src/country_packs_auto.py), or None for an edition no
    weekly makes packs for."""
    from src import country_packs_auto as cpa
    from src import country_site
    ccs = [cc for cc in country_site.members(code) if cc in cpa.COUNTRIES]
    if not ccs:
        return None
    days = max(cpa.window_days(cc) for cc in ccs)
    return ("No debate pack yet for {0}. The weekly makes one for a big date, a watched bill on a "
            "chamber's agenda or a plenary debate on our issues in the next {1} days, and refreshes it "
            "each week until the debate; nothing has met that yet.").format(
                country_site.name_of(code), days)


def pack_page(code, folder, row):
    """One country pack's page: its pack.md (or roundup.md), in the pack
    page's look, through debate_packs.markdown, with the English staff
    summary (summary.md) first where the weekly wrote one."""
    from src import brand, debate_packs, parties
    text = debate_packs._read(os.path.join(folder, "pack.md")) or debate_packs._read(os.path.join(folder, "roundup.md"))
    check = debate_packs._read(os.path.join(folder, "checklist.md"))
    e = html.escape
    body = '<div class="pk-panel pk-md">' + debate_packs.markdown(text, drop_title=True) + '</div>'
    # The English staff summary of a pack the weekly made (src/country_packs_auto.py,
    # 21 October 2026), above the pack in the country's language.
    summary = debate_packs._read(os.path.join(folder, "summary.md"))
    if summary:
        body = ('<div class="pk-panel pk-md"><h3>For staff, in English</h3>'
                + debate_packs.markdown(summary, drop_title=True) + '</div>') + body
    if check:
        body += '<div class="pk-panel pk-md"><h3>The check</h3>' + debate_packs.markdown(check, drop_title=True) + '</div>'
    head = brand.header(row["title"], "{0} · {1}".format(row["place"], row["date"]))
    page = ("<!doctype html><html lang=\"en-GB\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
            "<title>{0} · Debate pack</title>"
            "<link href=\"https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&family=Roboto+Mono:wght@500&display=swap\" rel=\"stylesheet\">"
            "<style>body{{font-family:Roboto,-apple-system,'Segoe UI',sans-serif;color:#20242a;margin:0}}/*__BRAND_CSS__*//*__PARTY_CSS__*/"
            "{1}</style></head><body>{2}<p class=\"dp-lede\"><a href=\"/{3}/debate-packs.html\">All {4} packs</a></p>"
            "{5}</body></html>").format(
                e(row["title"]), debate_packs.PAGE_CSS + debate_packs.CSS, head, code,
                e(country_name(code)), body)
    return parties.inject(brand.inject(page))


# ---------------------------------------------------------------- member profiles

# Member profiles on the staff site (21 October 2026, branch eu-profiles,
# UK-parity package 12): profiles/<cc>/ (src/member_profiles.py, written by
# each weekly) drawn as pages under /<code>/members/, the index first, and
# linked from the country's sidebar ("Member profiles") only when they are
# there. Switched on for the European Parliament first, the edition built
# with them.
#
# Every country with profiles (21 October 2026, branch profile-pages-all;
# Christopher: "Build for all pages"). Some 9,300 profiles in 25 folders, so
# the cost was measured before switching on (the PR has the figures). What
# keeps it inside the deploy's limits (Vercel: 15,000 files a CLI
# deployment, 100 MB of source on Hobby, 1 GB on Pro; uploads a day 5,000
# free, 40,000 Pro, counting only files whose bytes changed):
#
# - A profile page is LEAN: its own content only. A wrapped page carries the
#   sidebar's HTML, its styles and the search bar's script inline, some 20 kB
#   a page, which over 9,300 pages is ~185 MB of copies. A lean page links
#   one stylesheet for the whole site (/profile-pages.css: the partner page's
#   styles, the sidebar's and the wrap's) and one script per edition
#   (/<code>/members/shell.js), which writes the edition's sidebar and search
#   bar in place as the page parses (document.write from a same-origin,
#   parser-blocking script: no flash, the same sidebar as every other page).
#   home_page.wrap leaves a lean page alone (LEAN_MARK); the shell script is
#   rebuilt with every build, so a sidebar change reaches the profiles at the
#   next deploy as it reaches every other page.
# - A lean page holds no build stamp, so a deploy uploads only the profiles
#   whose Markdown changed that week, not all 9,300.
# - The pages are not committed (.gitignore: partner_site/*/members/): they
#   are derived from the committed profiles/ Markdown and both deploys
#   rebuild them (the Monday publish's country_site.build_all, the Deploy
#   tracker's tools/make_country_tracker.py).
# - The Latin America edition covers several countries: each gets its own
#   folder, /latam/members/<cc>/, under one index listing them.
# - Family entries are never shown: the profiles never store them
#   (src/member_profiles.py), and a section whose heading names a spouse,
#   partner, dependant or family member is dropped here as well
#   (FAMILY_HEADING), so a source that one day adds one cannot reach a page.
#
# PROFILE_PAGES says which countries are on: "all", or a tuple of country
# codes to switch on in batches should the deploy ever need it.
PROFILES_DIR = os.path.join(ROOT, "profiles")
PROFILE_PAGES = "all"
PROFILE_CSS = "profile-pages.css"            # at the site's root, shared by every edition
LEAN_MARK = "data-cgo-lean"                  # home_page.wrap leaves a page with it alone
_MD_LINK = re.compile(r"\]\(([^)\s/:]+?)\.md(#[\w-]+)?\)")
FAMILY_HEADING = re.compile(
    r"famil|spouse|\bpartners?\b|dependant|dependent|\brelatives?\b|c[oô]njuge|c[oó]nyuge|"
    r"conjoint|ehegatt|ehepartner|lebenspartner|echtgeno|coniuge|ma[lł]żon", re.I)


def profiles_on(cc):
    """True when the country's profiles are drawn as pages."""
    return PROFILE_PAGES == "all" or cc in PROFILE_PAGES


def profile_files(code, directory=None):
    """[(cc, index path, [profile paths])] of the edition's real profiles: a
    directory whose index says SAMPLE is left out, as is a country not
    switched on (PROFILE_PAGES)."""
    from src import country_site
    directory = directory or PROFILES_DIR
    out = []
    for cc in country_site.members(code):
        if not profiles_on(cc):
            continue
        index = os.path.join(directory, cc, "index.md")
        if not os.path.exists(index):
            continue
        with open(index, encoding="utf-8") as handle:
            if "SAMPLE PROFILE" in handle.read(3000):
                continue
        files = sorted(p for p in glob.glob(os.path.join(directory, cc, "*.md"))
                       if os.path.basename(p) != "index.md")
        out.append((cc, index, files))
    return out


def members_base(code, cc=None):
    """Where an edition's profiles are served: /<code>/members/, or for an
    edition of several countries (Latin America) /<code>/members/<cc>/."""
    from src import country_site
    if cc and len(country_site.members(code)) > 1:
        return "/{0}/members/{1}/".format(code, cc)
    return "/{0}/members/".format(code)


def no_family(text):
    """The Markdown without any section whose heading names a family member
    (FAMILY_HEADING): the heading and everything to the next heading of the
    same or a higher level."""
    out, skip = [], None
    for line in text.splitlines(keepends=True):
        m = re.match(r"(#{2,6}) ", line)
        if m:
            level = len(m.group(1))
            if skip is not None and level <= skip:
                skip = None
            if skip is None and FAMILY_HEADING.search(line):
                skip = level
                continue
        if skip is None:
            out.append(line)
    return "".join(out)


def profile_markdown(code, text, fca_page=None, base=None):
    """A profile's Markdown with its links made the site's: another profile
    ('x.md', 'index.md#notes') -> <base>x.html (base: /<code>/members/ by
    default); the 5CA grid's CSV -> the edition's 5CA sheets page, where it
    has one. The escapes the Markdown keeps for GitHub (\\_, `code`) are
    dropped: the site's renderer reads neither. A family section never
    passes (no_family)."""
    base = base or "/{0}/members/".format(code)
    text = no_family(text)
    text = _MD_LINK.sub(lambda m: "]({0}{1}.html{2})".format(
        base, os.path.basename(m.group(1)), m.group(2) or ""), text)
    grid = re.compile(r"\[([^\]]+)\]\((?:\.\./)+briefs/[\w.-]+\.csv\)")
    text = grid.sub(lambda m: "[{0}]({1})".format(m.group(1), fca_page) if fca_page
                    else m.group(1), text)
    return text.replace("\\_", "_").replace("`", "")


_LEAN_PAGE = ("<!doctype html>\n<html lang=\"en-GB\"><head><meta charset=\"utf-8\">\n"
              "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
              "<meta name=\"robots\" content=\"noindex, nofollow\">\n<title>{title}</title>\n"
              "<link rel=\"stylesheet\" href=\"/{css}\">\n</head><body data-cgo " + LEAN_MARK + ">"
              "<script src=\"{shell}\"></script><div class=\"cgo-page\">\n{body}\n</div></div></div>"
              "</body></html>\n")


def lean_page(code, markdown, title):
    """A profile page that carries its own content only (see above): the
    partner renderer's body, the shared stylesheet and the edition's shell
    script."""
    from src import partner
    full = partner.to_html(markdown, title)
    body = full[full.index("<body>") + len("<body>"):full.rindex("</body>")]
    body = re.sub(r'\s*<div class="masthead">.*?</div>\n?', "", body, count=1, flags=re.S).strip()
    return _LEAN_PAGE.format(title=html.escape(title), css=PROFILE_CSS,
                             shell="/{0}/members/shell.js".format(code), body=body)


def lean_assets(site_dir, code):
    """{path: text} of what a lean page loads: the shared stylesheet and the
    edition's shell script, cut from a page wrapped exactly as any other
    page of the edition's members/ is (home_page.wrap), so the two cannot
    drift."""
    from src import home_page, partner
    marker = "@@CONTENT@@"
    page = home_page.wrap(partner.to_html("# " + marker, "x"), "{0}/members/x.html".format(code))
    head = page[:page.index("</head>")]
    css = "\n".join(re.findall(r"<style>(.*?)</style>", head, re.S))
    start = page.index(">", page.index("<body")) + 1
    top = page[start:page.index('<div class="cgo-page">')]
    tail = page[page.rindex("</div>", 0, page.index("</body>")) + len("</div>"):page.index("</body>")]
    scripts = "".join(re.findall(r"<script>.*?</script>", tail, re.S))
    js = ("/* The edition's sidebar and search bar for its lean member profile pages "
          "(src/country_pages.py). Rebuilt with every build. */\n"
          "document.write({0});\n").format(json.dumps(top + scripts, ensure_ascii=False))
    return {os.path.join(site_dir, PROFILE_CSS): css,
            os.path.join(site_dir, code, "members", "shell.js"): js}


def profile_pages(code, directory=None, fca=None):
    """{relative path: page} and search rows for the edition's member
    profiles: /<code>/members/index.html and one LEAN page per profile (an
    edition of several countries: an index of them, then each country's
    index and profiles under members/<cc>/). `fca` is the 5CA sheets page
    the grid link goes to (this build's, else what is on disk). The search
    rows are kept small: name, "Profile" and the party, the page."""
    from src import country_site, partner
    pages, search = {}, []
    country = country_site.name_of(code)
    fca = fca or country_site.fiveca_sheets_page(code)
    found = profile_files(code, directory)
    several = len(country_site.members(code)) > 1
    listing = []
    for cc, index, files in found:
        base = members_base(code, cc)
        rel_base = base.lstrip("/")
        cname = country_site._cc_name(cc) if several else country
        with open(index, encoding="utf-8") as handle:
            md = profile_markdown(code, handle.read(), fca, base)
        pages[rel_base + "index.html"] = brand.lift(partner.to_html(md, "Member profiles - {0}".format(cname)),
                                                    "Member profiles · " + html.escape(cname), "Members and their record on our issues")
        listing.append((cc, cname, base, len(files)))
        for path in files:
            with open(path, encoding="utf-8") as handle:
                raw = handle.read()
            name = next((ln[2:].strip() for ln in raw.splitlines() if ln.startswith("# ")),
                        os.path.basename(path)[:-3]).replace("\\_", "_")
            rel = rel_base + os.path.basename(path)[:-3] + ".html"
            pages[rel] = lean_page(code, profile_markdown(code, raw, fca, base),
                                   "{0} - {1} member profile".format(name, cname))
            party = re.search(r"^- \*\*Party:\*\* ([^;\n]+)", raw, re.M)
            search.append({"k": "Member", "t": name, "s": " · ".join(
                x for x in ("Profile", party.group(1).strip() if party else None,
                            cname if several else None) if x), "u": "/" + rel})
    if code == "ca":
        prov_pages, prov_search = provincial_profile_pages(code, directory, fca)
        if prov_pages and "ca/members/index.html" in pages:
            with open(os.path.join(directory or PROFILES_DIR, "ca", "index.md"), encoding="utf-8") as handle:
                md = profile_markdown(code, handle.read(), fca, members_base(code, "ca"))
            md += ("\n\nProvincial and territorial members: [profiles by legislature]"
                   "(/ca/members/provinces.html).\n")
            pages["ca/members/index.html"] = brand.lift(
                partner.to_html(md, "Member profiles - {0}".format(country)),
                "Member profiles · " + html.escape(country), "Members and their record on our issues")
        pages.update(prov_pages)
        search += prov_search
    if several and listing:
        md = ["# {0}: member profiles".format(country), "",
              "One profile per member with a record on our ground, country by country.", "",
              "| Country | Profiles |", "|---|---|"]
        md += ["| [{0}]({1}index.html) | {2} |".format(n, b, k) for _cc, n, b, k in listing]
        pages["{0}/members/index.html".format(code)] = brand.lift(partner.to_html(
            "\n".join(md), "Member profiles - {0}".format(country)), "Member profiles · " + html.escape(country),
            "Members and their record on our issues")
    return pages, search



MOVED_FILE = "assets/members-moved.json"     # read by tools/wrap_site.py to fix the links


def retire_member_pages(site_dir, moved, built, directory=None, also=()):
    """Remove the old member pages of the countries whose Politician
    Profiles were built (src/country_politicians.py, RECORD_SECTIONS: 19
    November 2026, Chris), and say where each went; (removed, moved).

    built: the country codes with profiles this deploy. moved: {old url: new
    url} from country_politicians.write. Only pages this build generated from
    profiles/<cc>/ are removed (each profile's page and the country's index);
    Canada's provincial pages (/ca/members/provinces.html, /ca/members/<prov>/)
    stay. Writes MOVED_FILE: {"moved": {old: new}, "gone": [old, ...]}; an
    index goes to the edition's Politician Profiles. Never touches the
    profiles' Markdown, the store or any record."""
    from src import country_politicians as cpol, country_site
    gone, moved = [], dict(moved or {})
    eds = {}
    for cc in built:
        eds.setdefault(cpol.edition_of(cc), set()).add(cc)
    for ed, ccs in sorted(eds.items()):
        members = country_site.members(ed)
        for cc, index, files in profile_files(ed, directory):
            if cc not in ccs:
                continue
            base = members_base(ed, cc)
            folder = os.path.join(site_dir, base.strip("/"))
            for path in files + [index]:
                url = base + os.path.basename(path)[:-3] + ".html"
                target = os.path.join(folder, os.path.basename(path)[:-3] + ".html")
                if os.path.exists(target):
                    os.remove(target)
                    gone.append(url)
                if path == index:
                    moved[url] = "/{0}/politicians.html".format(ed)
        if len(members) > 1 and all(cc in ccs for cc in members):
            top = "/{0}/members/index.html".format(ed)
            target = os.path.join(site_dir, top.strip("/"))
            if os.path.exists(target):
                os.remove(target)
                gone.append(top)
            moved[top] = "/{0}/politicians.html".format(ed)
        shell = os.path.join(site_dir, ed, "members", "shell.js")
        if os.path.exists(shell) and not any(n.endswith(".html") for _b, _d, names in os.walk(os.path.dirname(shell))
                                             for n in names):
            os.remove(shell)
    # also: whole folders (or single pages) of old pages to retire, Canada's
    # provincial profiles once src/prov_politicians.py built theirs.
    for prefix in also:
        target = os.path.join(site_dir, prefix.strip("/"))
        paths = [target] if prefix.endswith(".html") else [
            os.path.join(b, n) for b, _d, names in os.walk(target) for n in names if n.endswith(".html")]
        for path in paths:
            if os.path.isfile(path):
                os.remove(path)
                gone.append("/" + os.path.relpath(path, site_dir).replace(os.sep, "/"))
    gone_set = set(gone)
    moved = {k: v for k, v in moved.items() if k in gone_set or k.endswith("/index.html")}
    out = os.path.join(site_dir, MOVED_FILE)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as handle:
        json.dump({"moved": moved, "gone": sorted(gone_set | set(moved))}, handle, ensure_ascii=False, sort_keys=True)
    _retire_search(site_dir, moved, gone_set | set(moved))
    return len(gone), len(moved)


def _retire_search(site_dir, moved, gone):
    """Each search index's rows for a retired page: pointed at the profile,
    or left out when the member has none."""
    for base, dirs, names in os.walk(site_dir):
        dirs[:] = [d for d in dirs if d not in (".vercel", ".git", "assets", "politicians", "members")]
        if "search.json" not in names:
            continue
        path = os.path.join(base, "search.json")
        try:
            with open(path, encoding="utf-8") as handle:
                data = json.load(handle)
        except (OSError, ValueError):
            continue
        rows = data.get("rows") if isinstance(data, dict) else data
        if not isinstance(rows, list):
            continue
        kept, changed = [], False
        for row in rows:
            u = row.get("u") if isinstance(row, dict) else None
            if u in gone:
                changed = True
                if u in moved and not u.endswith("/index.html"):
                    kept.append(dict(row, u=moved[u]))
                continue
            kept.append(row)
        if changed:
            if isinstance(data, dict):
                data["rows"] = kept
            else:
                data = kept
            with open(path, "w", encoding="utf-8") as handle:
                json.dump(data, handle, ensure_ascii=False, separators=(",", ":"))


PROV_PROFILES = "ca-prov"                     # tools/prov_profiles.py's folder under profiles/


def provincial_profile_pages(code, directory=None, fca=None):
    """({relative path: page}, search rows) for Canada's provincial and
    territorial member profiles (tools/prov_profiles.py, 10 November 2026):
    /ca/members/provinces.html over every legislature, then each
    legislature's index and LEAN profiles under /ca/members/<prov>/."""
    from src import partner
    root = os.path.join(directory or PROFILES_DIR, PROV_PROFILES)
    top = os.path.join(root, "index.md")
    if not os.path.exists(top):
        return {}, []
    pages, search = {}, []
    with open(top, encoding="utf-8") as handle:
        md = re.sub(r"\]\(([a-z]{2})/index\.md\)", r"](/ca/members/\1/index.html)", handle.read())
    pages["ca/members/provinces.html"] = brand.lift(
        partner.to_html(md.replace("`", ""), "Member profiles - Canada's provinces and territories"),
        "Member profiles · provinces and territories", "Provincial members and their record on our issues")
    for prov in sorted(os.listdir(root)):
        index = os.path.join(root, prov, "index.md")
        if not os.path.isdir(os.path.join(root, prov)) or not os.path.exists(index):
            continue
        base = "/ca/members/{0}/".format(prov)
        rel_base = base.lstrip("/")
        with open(index, encoding="utf-8") as handle:
            raw = handle.read().replace("](../index.md)", "](/ca/members/provinces.html)")
        title = next((ln[2:].strip() for ln in raw.splitlines() if ln.startswith("# ")), prov)
        pages[rel_base + "index.html"] = brand.lift(
            partner.to_html(profile_markdown(code, raw, fca, base), title),
            html.escape(title), "Members and their record on our issues")
        for path in sorted(glob.glob(os.path.join(root, prov, "*.md"))):
            if os.path.basename(path) == "index.md":
                continue
            with open(path, encoding="utf-8") as handle:
                raw = handle.read()
            name = next((ln[2:].strip() for ln in raw.splitlines() if ln.startswith("# ")),
                        os.path.basename(path)[:-3]).replace("\\_", "_")
            rel = rel_base + os.path.basename(path)[:-3] + ".html"
            pages[rel] = lean_page(code, profile_markdown(code, raw, fca, base),
                                   "{0} - provincial member profile".format(name))
            party = re.search(r"^- \*\*Party:\*\* ([^;\n]+)", raw, re.M)
            search.append({"k": "Member", "t": name, "s": " · ".join(
                x for x in ("Profile", party.group(1).strip() if party else None, prov.upper()) if x),
                "u": "/" + rel})
    return pages, search


def country_name(code):
    from src import country_site
    return country_site.name_of(code)


# ---------------------------------------------------------------- key debate today

TODAY_DAYS = 8                  # the UK feed's events window (debate_packs.today_data)
LIVE_MAX_AGE = 2                # days a 16:45 read stays in the feed


def debate_today(conn, code, today, packs, feed_dir=None):
    """The country's debate-today.json (the UK's shape plus `live`), or None
    for a country with no same-day source (src/country_live.QUALIFYING)."""
    from src import country_debatepack, country_live, country_site, debate_packs
    ccs = [cc for cc in country_site.members(code) if cc in country_live.QUALIFYING]
    if not ccs:
        return None
    names = debate_packs._area_names()
    end = (today + datetime.timedelta(days=TODAY_DAYS)).isoformat()
    events = []
    for cc in ccs:
        pts = (country_debatepack.agenda_points(conn, cc, today.isoformat(), end) or []) if conn is not None else []
        for p in pts:
            areas = [a for a in p.get("areas") or [] if a not in HIDDEN]
            if not (p.get("watch_keys") or (p.get("tier") and areas)):
                continue
            events.append({"dates": [p["date"]], "title": p.get("title") or "", "where": p.get("body") or "",
                           "house": p.get("body") or "", "lead": None,
                           "areas": [debate_packs.short_area(names[a]) for a in areas if a in names],
                           "url": p.get("url"), "time": p.get("time"), "watched": bool(p.get("watch_keys"))})
    since = (today - datetime.timedelta(days=2)).isoformat()
    recent = [{"date": r["date"], "slug": r["slug"], "title": r["title"], "place": r["place"],
               "speakers": r["speakers"], "blank": r["blank"], "yes": r["yes"], "parts": r["parts"]}
              for _f, r in packs if r["date"] >= since]
    live = {}
    oldest = (today - datetime.timedelta(days=LIVE_MAX_AGE)).isoformat()
    for cc in ccs:
        rec = country_live.load_feed(cc, feed_dir)
        if rec and (rec.get("date") or "") >= oldest:
            rec = dict(rec)
            for d in rec.get("debates") or []:
                d["area_names"] = [debate_packs.short_area(names[a]) for a in d.get("areas") or [] if a in names]
            live[cc] = rec
    return {"built": today.isoformat(), "cc": code, "events": events, "packs": recent,
            "live": live.get(code) if len(ccs) == 1 else live,
            "note": None if live else "No same-day read in the last {0} days (the 16:45 read keeps "
                                      "data/debate-today/<cc>.json).".format(LIVE_MAX_AGE)}


# ---------------------------------------------------------------- archive

def editions(code, directory=None):
    """[(date, path)] of the edition's real editions, newest first."""
    from src import country_site
    directory = directory or country_site.EDITIONS_DIR
    out = []
    for f in glob.glob(os.path.join(directory, "{0}-monitor-*.md".format(code))):
        m = re.search(r"-monitor-(\d{4}-\d{2}-\d{2})\.md$", f)
        if not m:
            continue
        with open(f, encoding="utf-8") as handle:
            if "SAMPLE EDITION" in handle.read(3000):
                continue
        out.append((m.group(1), f))
    return sorted(out, reverse=True)


def archive_nav(code, dates):
    """The UK edition's 'Archive:' line, for a country edition page."""
    if not dates:
        return ""
    return '<nav>Archive: <a href="/{0}/archive/">all editions</a> | '.format(code) + " | ".join(
        '<a href="/{0}/archive/{1}.html">{1}</a>'.format(code, d) for d in dates[:12]) + "</nav>"


def archive_pages(code, eds):
    """{relative path: page} for the archive: an index and one page per edition."""
    from src import country_site, partner
    out = {}
    for date, path in eds:
        with open(path, encoding="utf-8") as handle:
            md = country_site.no_slack(handle.read())
        rel = "{0}/archive/{1}.html".format(code, date)
        page = partner.to_html(partner.redact(md), "{0} Monitor - {1}".format(country_site.name_of(code), date))
        out[rel] = brand.lift(page, "Edition archive · " + html.escape(country_site.name_of(code)))
    index = partner.to_html("# Edition archive: {0}\n\n".format(country_site.name_of(code)) + "\n".join(
        "- [Edition of {1}](/{0}/archive/{1}.html)".format(code, d) for d, _p in eds),
        "Edition archive - {0}".format(country_site.name_of(code))).replace(
        "</h1>", '</h1>\n<nav><a href="/{0}/">Home</a> | <a href="/{0}/edition.html">This week\'s edition</a></nav>'.format(code), 1)
    rel = "{0}/archive/index.html".format(code)
    out[rel] = brand.lift(index, "Edition archive · " + html.escape(country_site.name_of(code)), "Every past edition")
    return out


# ---------------------------------------------------------------- the build

def collected(conn, code, gathered, petitions_read, docs, secleg, questions):
    """The sections a country's store does not collect at all, in words."""
    from src import country_site
    ccs = country_site.members(code)
    missing = []
    if not petitions_read:
        missing.append("petitions")
    if docs is None:
        missing.append("government publications")
    if secleg is None:
        missing.append("secondary legislation")
    if not any(it.get("kind") == "speech" for it in gathered) and code != "de":
        missing.append("debates (no speech collector feeds the edition)")
    has_q = bool(questions) or any(_table(conn, "{0}_questions".format(cc)) for cc in ccs) or (
        conn is not None and _table(conn, "pq_answers") and conn.execute(
            "SELECT 1 FROM pq_answers WHERE cc IN ({0}) LIMIT 1".format(",".join("?" * len(ccs))), ccs).fetchone())
    if not has_q:
        missing.append("questions")
    return missing


def build(site_dir, conn, code, today, labels, tracker_items, gathered, editions_dir=None,
          fiveca_dir=None, packs_dir=None, feed_dir=None, eu_5ca=None, profiles_dir=None,
          briefs_dir=None):
    """Write the edition's reference pages under site_dir/<code>/. Returns
    {"files": [paths], "pages": {kind: count}, "gaps": [lines], "search": [rows]}."""
    from src import country_site, home_page, partner
    country = country_site.name_of(code)
    base = os.path.join(site_dir, code)
    files, gaps, search, pages = {}, [], [], {}

    # Petitions and questions first: the issue pages use them.
    pet_rows, pet_read = petition_rows(conn, code, today)
    decided = []
    if conn is not None and "de" in country_site.members(code):
        from src import de_petition_decisions
        decided = de_petition_decisions.decided_rows(conn)
    md = petitions_page(code, pet_rows, labels, decided=decided)
    if md:
        files[os.path.join(base, "petitions.html")] = brand.lift(partner.to_html(md, "Petitions on our ground - {0}".format(country)),
                                                                    "Petitions · " + html.escape(country), "Petitions on our issues")
        search += [{"k": "Petition", "t": r["action"], "s": " · ".join(x for x in (r["where"], r["milestone"]) if x),
                    "u": "/{0}/petitions.html".format(code)} for r in pet_rows]
    else:
        gaps.append("{0} petitions: {1}".format(code, "nothing on our ground listed" if pet_read else "not collected"))
    pages["petitions"] = len(pet_rows)

    qs = question_rows(conn, code, today, gathered)
    older = earlier_rows(conn, code, today)
    md = questions_page(code, qs, labels, earlier=older)
    if md:
        files[os.path.join(base, "questions.html")] = brand.lift(partner.to_html(md, "Questions and answers - {0}".format(country)),
                                                                    "Questions and answers · " + html.escape(country),
                                                                    "Questions to the government on our issues")
        search += [{"k": "Question", "t": q["title"] or "Question", "s": " · ".join(
            x for x in (q.get("who"), q.get("dept"), (q.get("date") or "")[:10]) if x),
            "u": "/{0}/questions.html".format(code)} for q in qs]
    else:
        gaps.append("{0} questions: none on our ground stored in six months".format(code))
    pages["questions"] = len(qs)
    pages["questions_earlier"] = len(older)

    # Issue pages were removed on 23 October 2026 (Christopher): every
    # edition's old /<code>/issue*.html addresses redirect to its home
    # (partner.vercel_json); clear() still sweeps any left from earlier builds.

    # The 5CA.
    n_fca, first_sheets = 0, None
    for ch in fiveca_sheets(code, labels, fiveca_dir, eu_path=eu_5ca, conn=conn):
        first_sheets = first_sheets or "/{0}/5ca-sheets-{1}.html".format(code, ch["key"])
        for name, page in fiveca_pages(code, ch, today).items():
            files[os.path.join(base, name)] = page
            n_fca += 1
        _sheets, _matrix, members = fiveca_dataset(ch)
        search += [{"k": "Member", "t": m["n"], "s": " · ".join(x for x in (m["p"], ch["name"]) if x and x != "Unknown"),
                    "u": "/{0}/5ca-sheets-{1}.html".format(code, ch["key"])} for m in members.values()]
    if code == "ca":                       # the UK's By issue page, every chamber (src/ca_5ca_issues.py)
        from src import ca_5ca_issues
        for name, page in ca_5ca_issues.page(labels, conn, site_dir, today, fiveca_dir).items():
            files[os.path.join(base, name)] = page
            n_fca += 1
    if not n_fca:
        gaps.append("{0} 5CA: no published 5CA sheet places anyone".format(code))
    pages["5ca"] = n_fca

    # Debate packs.
    packs = country_packs(code, packs_dir)
    if not packs and empty_library_note(code):
        # No pack yet (23 October 2026: Chris, 'source the data where we are
        # short'): the library still goes up, saying when the weekly makes one,
        # instead of no page at all.
        files[os.path.join(base, "debate-packs.html")] = packs_library(code, packs)
    if packs:
        files[os.path.join(base, "debate-packs.html")] = packs_library(code, packs)
        for folder, row in packs:
            files[os.path.join(base, "debate-packs", row["slug"] + ".html")] = pack_page(code, folder, row)
            search.append({"k": "Event", "t": row["title"], "s": "Debate pack · {0}".format(row["date"]),
                           "u": "/{0}/debate-packs/{1}.html".format(code, row["slug"])})
    pages["debate packs"] = len(packs) + (1 if packs else 0)

    # Key debate today (the UK's debate-today.json), for the same-day countries.
    feed = debate_today(conn, code, today, packs, feed_dir)
    if feed is not None:
        files[os.path.join(base, "debate-today.json")] = json.dumps(feed, ensure_ascii=False,
                                                                    separators=(",", ":"))
    pages["debate today"] = 1 if feed is not None else 0

    # Vote briefs (22 October 2026): data/briefs/ as pages (src/vote_brief_pages.py).
    from src import vote_brief_pages
    vb_pages, vb_search, vb_rows = vote_brief_pages.pages(code, conn, briefs_dir)
    for rel, page in vb_pages.items():
        files[os.path.join(site_dir, rel)] = page
    search += vb_search
    pages["vote briefs"] = len(vb_rows)

    # Member profiles (21 October 2026): profiles/<cc>/ as pages, where on.
    # The lean profile pages are written as they are (never wrapped), after
    # the wrapped pages, with the shell script cut from the edition's sidebar
    # as it then stands (the index page on disk: the "Member profiles" link).
    prof, prof_search = profile_pages(code, profiles_dir, first_sheets)
    lean = {}
    for rel, page in prof.items():
        (lean if LEAN_MARK in page else files)[os.path.join(site_dir, rel)] = page
    search += prof_search
    pages["member profiles"] = len(prof)

    # The archive.
    eds = editions(code, editions_dir)
    arch = archive_pages(code, eds) if eds else {}
    for rel, page in arch.items():
        files[os.path.join(site_dir, rel)] = page
    pages["archive"] = len(arch)

    for path, text in files.items():                      # every page on disk first: the sidebar
        _write(path, text)                                 # and the 5CA toolbar link what is there
    for path, text in files.items():
        if path.endswith(".html"):
            _write(path, home_page.wrap(text, os.path.relpath(path, site_dir).replace(os.sep, "/")))
    if lean:
        lean.update(lean_assets(site_dir, code))
        for path, text in lean.items():
            _write(path, text)
        files.update(lean)
    return {"files": sorted(files), "pages": pages, "gaps": gaps, "search": search,
            "archive": [d for d, _p in eds]}


def clear(site_dir, code):
    """Remove the reference pages an earlier build wrote (a pack or a 5CA
    chamber that has gone must not linger)."""
    base = os.path.join(site_dir, code)
    for pattern in ("issue-*.html", "issues.html", "petitions.html", "questions.html", "5ca-*.html", "5ca.html",
                    "debate-packs.html", "debate-today.json", "vote-briefs.html"):
        for p in glob.glob(os.path.join(base, pattern)):
            os.remove(p)
    for sub in ("debate-packs", "archive", "members", "vote-briefs"):
        shutil.rmtree(os.path.join(base, sub), ignore_errors=True)
