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

  issues.html, issue-<area>.html
                 one page per campaign area, the UK's issue pages
                 (src/issuepages.py) generalised, as Germany's were
                 (src/de_issuepages.py): the bills we track on the area
                 (the tracker's bills, with stage and what is next), what the
                 edition carried in the last six months, every recorded vote
                 with its tally, what a Yes meant (src/vote_meanings.py) and
                 its VERDICT where the store holds one (see VERDICTS), the
                 debates, the questions with the government's answer
                 (pq_answers' key line), the petitions, the government's
                 publications (gov_docs) and secondary legislation (sec_leg).
                 Germany's page adds what de_issuepages has always shown: who
                 has spoken and how the stance pass read them, the committee
                 papers, the Constitutional Court and the Bundestag's and the
                 Länder's recorded votes. The older German pages
                 (/de-issues.html) are left as they are. The page's own
                 drawing is the UK's: Markdown through partner.to_html.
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
                 countries (Christopher, 20 October 2026: not yet).
  archive/index.html, archive/<date>.html
                 every past edition (editions/<code>-monitor-<date>.md,
                 samples left out), as the UK's archive/; the edition page
                 links it, as the UK's does.
  search.json    the country's search index (src/site_search.py) gains its
                 issue pages, petitions, questions, debate packs and the
                 members its 5CA sheets list.

WHAT IS NOT BUILT, AND WHY
  * debate-today.json, the UK's "key debate today" feed: the country live
    watch (src/country_live.py, tools/country_debate_today.py) runs as the
    16:45 weekday scheduled task for the Netherlands, Switzerland, France and
    Belgium, into a throwaway in-memory store, and keeps nothing a page could
    read. Until it stores its result there is no feed to publish.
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
    "ogy": "Országgyűlés", "nrsr": "Národná rada", "br": "Bundesrat",
}
# The order a country's chambers are listed in: the lower house first.
CHAMBER_ORDER = ("commons", "house", "bundestag", "congreso", "an", "dail", "sejm", "nr", "kamer",
                 "camara", "camera", "tk", "ar", "ogy", "nrsr", "senate", "senat", "seanad", "sr",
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
    return bool(conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone())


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
        return {s.code: s.name for s in getattr(mod, "SOURCES", ())}
    except Exception:                                       # noqa: BLE001
        return {}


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


def petitions_page(code, rows, labels):
    """The UK petitions page's Markdown for a country, or None with no rows."""
    from src import country_site
    if not rows:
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
    return PETITIONS_PAGE.format(country=country_site.name_of(code), tables="\n".join(blocks))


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


def questions_page(code, rows, labels):
    from src import country_site, partner
    if not rows:
        return None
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


def issue_data(area, label, tracker_items, gathered, questions, petitions, docs, secleg, verdict_map, today):
    """Everything the edition holds on one area, for issue_page."""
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
        votes.append({"date": it.get("date"), "title": it.get("title"), "url": it.get("url"),
                      "tally": tally[len("Tally:"):].strip() if tally else "",
                      "yes": m.get("yes") or m.get("meaning_yes") or "",
                      "verdict": verdict_map.get((it.get("cc"), vote_meanings.item_key(it)))})
    data["votes"] = sorted(votes, key=lambda v: v["date"] or "", reverse=True)
    data["debates"] = sorted([it for it in gathered if it.get("kind") == "speech" and on(it)
                              and (it.get("date") or "") >= since], key=lambda it: it.get("date") or "", reverse=True)
    data["questions"] = [q for q in questions if area in q["areas"]]
    data["petitions"] = [p for p in petitions if area in p["areas"]]
    data["docs"] = [d for d in docs or [] if area in _nums(d["areas"])]
    data["secleg"] = [s for s in secleg or [] if area in _nums(s["areas"])]
    return data


SECTION_KEYS = ("bills", "items", "votes", "debates", "questions", "petitions", "docs", "secleg")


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
        out += ["## Recorded votes ({0})".format(len(data["votes"])), "",
                "| Date | Vote | Tally | What a Yes meant | Verdict |", "|---|---|---|---|---|"]
        for v in data["votes"]:
            out.append("| {0} | {1} | {2} | {3} | {4} |".format(v["date"] or "", _link(v["title"], v["url"]),
                                                               _x(v["tally"]) or "-", _x(v["yes"]) or "-",
                                                               _x(v["verdict"]) or "not decided"))
        out += ["", "*A verdict, which way a vote cut for us, is shown only where one has been settled; "
                "\"not decided\" means none has. What a Yes meant is the vote's own wording in English "
                "(src/vote_meanings.py), never a verdict.*", ""]
    if data["debates"]:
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


def german_extra(conn, area, name, today):
    """What Germany's issue pages (src/de_issuepages.py) show that the
    generic page does not: who has spoken, committee papers, the
    Constitutional Court and the Bundestag's and Länder's recorded votes.
    Drawn by de_issuepages.render itself, its title and banner left off."""
    from src import de_issuepages
    data = de_issuepages.collect(conn, area, today)
    for k in ("bills", "scored", "petitions"):              # the generic page has these
        data[k] = []
    if not any(data[k] for k in ("voices", "reports", "court", "divisions")):
        return ""
    text = de_issuepages.render(data, name, today)
    cut = text.find("\n## ")
    return text[cut + 1:].strip() if cut >= 0 else ""


# ---------------------------------------------------------------- the 5CA

FCA_COLS = ("++", "+", "0", "-", "--")


def fiveca_sheets(code, labels, directory=None):
    """{chamber part: {"name", "areas": [(area, label)], "rows": {area: [row]}}}
    from the country's published 5CA sheets. A row: {who, name, party, seat,
    col (index into FCA_COLS), evidence}. Totals, footers and former members
    are left out, as the UK sheets count sitting members only."""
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
    page = page.replace(SHEETS_NOTE_UK, "Placements come from {0}'s 5CA sheets: a member is placed\nonly by readings a "
                        "named person has signed off, and DERIVED marks a party group's vote.".format(html.escape(country)))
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
    page = debate_packs.render([row for _f, row in packs], None, "", {})
    base = "/{0}/debate-packs/".format(code)
    page = page.replace('href="/debate-packs/', 'href="' + base)
    page = page.replace("UK packs only for now. Footage is Parliament's, licensed by the Parliamentary Recording Unit: "
                        "check its terms before a clip goes into anything public.",
                        "{0}'s packs: the pack, the members and the onside check, in the parliament's own "
                        "language. No clips or social for the countries yet.".format(country_site.name_of(code)))
    lede = ("One pack per key debate in Parliament: the round-up, the onside check, the report, the videos, "
            "the key quotes and the social posts.")
    if lede not in page:
        raise ValueError("debate packs template changed: the lede is not the UK's")
    page = page.replace(lede, "One pack per key debate in {0}: the pack, the members and the onside check.".format(
        country_site.name_of(code)))
    return parties.inject(brand.inject(page))


def pack_page(code, folder, row):
    """One country pack's page: its pack.md (or roundup.md), in the pack
    page's look, through debate_packs.markdown."""
    from src import brand, debate_packs, parties
    text = debate_packs._read(os.path.join(folder, "pack.md")) or debate_packs._read(os.path.join(folder, "roundup.md"))
    check = debate_packs._read(os.path.join(folder, "checklist.md"))
    e = html.escape
    body = '<div class="pk-panel pk-md">' + debate_packs.markdown(text, drop_title=True) + '</div>'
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


def country_name(code):
    from src import country_site
    return country_site.name_of(code)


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
        out[rel] = page
    index = partner.to_html("# Edition archive: {0}\n\n".format(country_site.name_of(code)) + "\n".join(
        "- [Edition of {1}](/{0}/archive/{1}.html)".format(code, d) for d, _p in eds),
        "Edition archive - {0}".format(country_site.name_of(code))).replace(
        "</h1>", '</h1>\n<nav><a href="/{0}/">This week</a> | <a href="/{0}/edition.html">This week\'s edition</a></nav>'.format(code), 1)
    rel = "{0}/archive/index.html".format(code)
    out[rel] = index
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
          fiveca_dir=None, packs_dir=None):
    """Write the edition's reference pages under site_dir/<code>/. Returns
    {"files": [paths], "pages": {kind: count}, "gaps": [lines], "search": [rows]}."""
    from src import country_site, home_page, partner
    country = country_site.name_of(code)
    base = os.path.join(site_dir, code)
    files, gaps, search, pages = {}, [], [], {}

    # Petitions and questions first: the issue pages use them.
    pet_rows, pet_read = petition_rows(conn, code, today)
    md = petitions_page(code, pet_rows, labels)
    if md:
        files[os.path.join(base, "petitions.html")] = partner.to_html(md, "Petitions on our ground - {0}".format(country))
        search += [{"k": "Petition", "t": r["action"], "s": " · ".join(x for x in (r["where"], r["milestone"]) if x),
                    "u": "/{0}/petitions.html".format(code)} for r in pet_rows]
    else:
        gaps.append("{0} petitions: {1}".format(code, "nothing on our ground listed" if pet_read else "not collected"))
    pages["petitions"] = len(pet_rows)

    qs = question_rows(conn, code, today, gathered)
    md = questions_page(code, qs, labels)
    if md:
        files[os.path.join(base, "questions.html")] = partner.to_html(md, "Questions and answers - {0}".format(country))
        search += [{"k": "Question", "t": q["title"] or "Question", "s": " · ".join(
            x for x in (q.get("who"), q.get("dept"), (q.get("date") or "")[:10]) if x),
            "u": "/{0}/questions.html".format(code)} for q in qs]
    else:
        gaps.append("{0} questions: none on our ground stored in six months".format(code))
    pages["questions"] = len(qs)

    # Issue pages.
    docs, secleg = gov_doc_rows(conn, code, today), sec_leg_rows(conn, code, today)
    vmap = verdicts(conn, country_site.members(code)) if conn is not None else {}
    missing = collected(conn, code, gathered, pet_read, docs, secleg, qs)
    index = ["# Issues: {0}".format(country), "",
             "One page per campaign area: the bills we track, the edition's items, the recorded votes, debates, "
             "questions and answers, petitions, government publications and secondary legislation the {0} monitor "
             "holds on it. Refreshed with the edition.".format(country), "",
             "| Area | Bills we track | Items since {0} | Votes | Debates | Questions | Petitions |".format(
                 (today - datetime.timedelta(days=WINDOW_DAYS)).isoformat()), "|---|---|---|---|---|---|---|"]
    n_issue = 0
    for area in sorted(a for a in labels if a not in HIDDEN):
        name = labels[area]
        data = issue_data(area, name, tracker_items, gathered, qs, pet_rows, docs, secleg, vmap, today)
        extra = german_extra(conn, area, name, today) if code == "de" and conn is not None else ""
        rel = "issue-{0}.html".format(slug(name))
        files[os.path.join(base, rel)] = partner.to_html(
            issue_page(data, name, country, today, missing, extra), "{0} - {1} issue page".format(name, country))
        n_issue += 1
        index.append("| [{0}](/{1}/{2}) | {3} | {4} | {5} | {6} | {7} | {8} |".format(
            name, code, rel, len(data["bills"]), len(data["items"]), len(data["votes"]), len(data["debates"]),
            len(data["questions"]), len(data["petitions"])))
        search.append({"k": "Issue", "t": name, "s": "Issue page: everything on our ground in {0}".format(country),
                       "u": "/{0}/{1}".format(code, rel)})
    index.append("")
    if missing:
        index += ["*Not collected for {0}: {1}.*".format(country, "; ".join(missing)), ""]
    if vmap:
        index += ["*Verdicts on recorded votes: {0} in the store.*".format(len(vmap)), ""]
    else:
        index += ["*No vote verdicts in the store yet: every vote says \"not decided\" until one is settled.*", ""]
    files[os.path.join(base, "issues.html")] = partner.to_html("\n".join(index), "Issues - {0}".format(country))
    pages["issues"] = n_issue + 1

    # The 5CA.
    n_fca = 0
    for ch in fiveca_sheets(code, labels, fiveca_dir):
        for name, page in fiveca_pages(code, ch, today).items():
            files[os.path.join(base, name)] = page
            n_fca += 1
        _sheets, _matrix, members = fiveca_dataset(ch)
        search += [{"k": "Member", "t": m["n"], "s": " · ".join(x for x in (m["p"], ch["name"]) if x and x != "Unknown"),
                    "u": "/{0}/5ca-sheets-{1}.html".format(code, ch["key"])} for m in members.values()]
    if not n_fca:
        gaps.append("{0} 5CA: no published 5CA sheet places anyone".format(code))
    pages["5ca"] = n_fca

    # Debate packs.
    packs = country_packs(code, packs_dir)
    if packs:
        files[os.path.join(base, "debate-packs.html")] = packs_library(code, packs)
        for folder, row in packs:
            files[os.path.join(base, "debate-packs", row["slug"] + ".html")] = pack_page(code, folder, row)
            search.append({"k": "Event", "t": row["title"], "s": "Debate pack · {0}".format(row["date"]),
                           "u": "/{0}/debate-packs/{1}.html".format(code, row["slug"])})
    pages["debate packs"] = len(packs) + (1 if packs else 0)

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
    return {"files": sorted(files), "pages": pages, "gaps": gaps, "search": search,
            "archive": [d for d, _p in eds]}


def clear(site_dir, code):
    """Remove the reference pages an earlier build wrote (a pack or a 5CA
    chamber that has gone must not linger)."""
    base = os.path.join(site_dir, code)
    for pattern in ("issue-*.html", "issues.html", "petitions.html", "questions.html", "5ca-*.html",
                    "debate-packs.html"):
        for p in glob.glob(os.path.join(base, pattern)):
            os.remove(p)
    for sub in ("debate-packs", "archive"):
        shutil.rmtree(os.path.join(base, sub), ignore_errors=True)
