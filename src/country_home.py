"""The country homes' sections, from the store: the UK home's cards for every edition.

Christopher, 19 October 2026: the country homes (src/country_site.py, behind
TRACKER_COUNTRIES, still off) carried only This week, About this edition, In
brief, the regional sections, the calendar and the bills board. The UK home
(src/home_page.py) has a header strip, big dates, further afield, the five
clearest parliamentarians, courts, statements and publications, what
ministers were asked, what changed since last Monday, decisions needed and
the bills board across every legislature. He asked for the same on every
country, "reusing the UK renderers and feeding them from existing country
data", and for a section with no data to be left out or to say plainly that
it is not collected: never filled.

HOW. Every card is drawn by home_page.render, unchanged for the UK. This
module only gives the parsed edition (home_page.parse, via
country_site.doc_for) the sections those renderers read, built from what the
store and the repo already hold, and hands render() the few words that
differ (the publications card is not "Government and NHS"; the 5CA cards come
from the 5CA sheets, not this week's debates). `enrich` does it all and
returns (doc, extra, report); `report` says, per section, what was drawn from
what, or why nothing was (the build prints it as `[gap]` lines).

THE SECTIONS, and where each comes from (read only, every one):

  header strip   "N big dates this week" is the UK's headline over the Big
                 dates the doc carries. The sitting line is the edition's own
                 (country_countdown.sitting_line wrote it into every countdown
                 edition); an edition without one gets it here, from
                 sitting_line over the latest agenda run (country_agenda), or,
                 for Ireland, from the Oireachtas schedule days the Irish
                 collector stores (ie_schedule_days, with the schedule's own
                 "resumes on" note). Canada and Germany store no forward
                 sitting calendar, so their line is left out, never guessed.
  big dates      the edition's (country_countdown's judge-scored rows, at
                 most three); an edition without them gets them here from the
                 same timeline, mark_big and context_for. A context that is a
                 recorded vote prints "Last vote:" as the UK's does; one that
                 is the judge's why-line (no vote on that bill in the store)
                 prints "Why it matters:", never "Last vote".
  further afield always drawn: the countdown editions print an empty window
                 as an italic line the home page used to skip (Spain's and
                 Germany's homes lacked the card), so it is made a paragraph.
  parliamentarians  the UK's five cards (strongest first, at least one voice
                 against us when there is one, a stance label, one line) from
                 the country's published 5CA sheets (data/5ca/<cc>-5ca-*.csv,
                 written by src/country5ca.py and the per-country 5CA tools
                 from CONFIRMED readings only, src/readings5ca.py). Strongest
                 is ++ or --, then the most recent basis, then the most
                 evidence. Germany's edition table of speeches is replaced by
                 these cards. A country whose sheets place nobody yet (no
                 reading signed) gets no card.
  courts         the edition's own court section (Canada's Supreme Court,
                 Germany's Constitutional Court, the US Supreme Court), as the
                 UK's "Courts" card. Countries with no court collector have
                 none.
  statements and publications  gov_docs on our ground from the last
                 PUBLICATIONS_DAYS, newest first, each with its body and type
                 (consultations still open are calendar rows instead, as in
                 the editions).
  ministers      "What ministers were asked, and what they said": pq_answers
                 (the country question-and-answer table being built on
                 branch country-pq-answers, src/db.py; nothing is drawn from
                 it while it is absent or empty), then the chamber layer's
                 <cc>_questions, Ireland's ie_questions and Germany's
                 Bundestag questions (de_vorgaenge), from the last
                 QUESTIONS_DAYS. An answer is quoted verbatim (pq_answers'
                 key_line); Ireland's is the collector's one-line summary and
                 says so; a question with no answer stored says "tabled", not
                 "answered". The edition's own question tables are folded in
                 (Key questions as the UK folds its own; Germany's and
                 Ireland's question sections are this card's rows).
  what changed   the tracker's snapshot diff (tracker_app.changes against the
                 last snapshot in data/tracker/countries/<code>/, which
                 country_site writes on every build). The first build has no
                 earlier snapshot, so the card is left out until the second.
  decisions      config/decisions-<cc>.yaml through src/decisions.py, as the
                 UK's config/decisions.yaml: open decisions counting down,
                 recent outcomes, and why-lines calling something an open
                 decision with no log entry. Only Germany keeps a log.
  bills          the edition's board, renamed "Bills we track, all
                 legislatures", with the regional and state bills on our
                 ground the store holds (REGIONAL below) added under their
                 region. A country whose regional collector stores acts or
                 votes but no bills (Poland's regional acts, Germany's
                 Länder divisions) keeps its edition's regional card instead.

No Slack, nothing posted, nothing written: this module only reads.
Migration (area 11) stays hidden, as in every country edition.
"""

from __future__ import annotations

import csv
import datetime
import glob
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIVECA_DIR = os.path.join(ROOT, "data", "5ca")
CONFIG = os.path.join(ROOT, "config")
HIDDEN = (11,)
PUBLICATIONS_DAYS = 56          # eight weeks: gov_docs is thin (25 rows on 19 October 2026)
QUESTIONS_DAYS = 21             # three weeks, as the editions' key questions (country_countdown)
QUESTIONS_MAX = 12
REGIONAL_DAYS = 365
REGIONAL_MAX = 12

SECTIONS = ("header", "big dates", "further afield", "parliamentarians", "courts", "publications",
            "ministers", "what changed", "decisions", "bills")


# ---------------------------------------------------------------- small helpers

def _table(conn, name):
    if conn is None:
        return False
    return bool(conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone())


def _cols(conn, name):
    return {r[1] for r in conn.execute("PRAGMA table_info({0})".format(name))}


def _select(conn, table, cols, where="", params=()):
    """Rows as dicts; a column the table lacks reads as None."""
    have = _cols(conn, table)
    sel = ", ".join(c if c in have else "NULL AS {0}".format(c) for c in cols)
    cur = conn.execute("SELECT {0} FROM {1} {2}".format(sel, table, where), params)
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def _areas(raw):
    """Visible area ids of a stored areas value ("[5]", "[1, 7]", a list)."""
    if isinstance(raw, (list, tuple)):
        nums = [int(x) for x in raw if str(x).isdigit()]
    else:
        nums = [int(x) for x in re.findall(r"\d+", raw or "")]
    return [a for a in nums if a not in HIDDEN]


def _clean(text):
    return " ".join((text or "").split())


def _cell(text):
    """Safe inside the home page's own markdown (home_page.md): no pipes, no
    square brackets to break a link, no stray asterisks."""
    return _clean(text).replace("|", "/").replace("[", "(").replace("]", ")").replace("*", "")


def _clip(text, n):
    text = _clean(text)
    return text if len(text) <= n else text[:n - 1].rsplit(" ", 1)[0] + "…"


def _day(iso):
    """'2026-10-16' -> '16 Oct'."""
    d = datetime.date.fromisoformat(iso[:10])
    return "{0} {1}".format(d.day, d.strftime("%b"))


def _issue(areas, labels):
    return " · ".join(labels.get(a, str(a)) for a in areas)


def _section(name, intro=None, items=None, paras=None, tables=None, quotes=None, level=2):
    return {"level": level, "name": name, "intro": list(intro or []), "items": list(items or []),
            "paras": list(paras or []), "tables": list(tables or []), "quotes": list(quotes or [])}


def _find(doc, *prefixes):
    return [s for s in doc["sections"] if s["name"].lower().startswith(prefixes)]


def _drop(doc, *prefixes):
    doc["sections"] = [s for s in doc["sections"] if not s["name"].lower().startswith(prefixes)]


def _put(doc, sec, *prefixes):
    """Replace the doc's sections named by `prefixes` with `sec`, in the
    first one's place (or at the end)."""
    at = next((k for k, s in enumerate(doc["sections"]) if s["name"].lower().startswith(prefixes)), None)
    _drop(doc, *prefixes)
    if at is None:
        doc["sections"].append(sec)
    else:
        doc["sections"].insert(min(at, len(doc["sections"])), sec)


def _adapter(code):
    """The countdown adapter (src/editions/<cc>.py), or None."""
    if not os.path.exists(os.path.join(ROOT, "src", "editions", "{0}.py".format(code))):
        return None
    from src import country_edition as ce
    return ce.adapter(code)


# ---------------------------------------------------------------- 1. header strip

_IE_RESUMES = re.compile(r"resumes on \w+,? (\d{1,2}) (\w+) (\d{4})", re.I)
IE_CHAMBERS = (("dail", "Dáil"), ("seanad", "Seanad"))


def ie_sitting(conn, today):
    """Ireland's sitting line from the Oireachtas schedule days the Irish
    collector stores (tools/ie_schedule.py: one row per chamber and day,
    'listed' when the schedule lists business, with the schedule's own note)."""
    from src import country_countdown as ccd
    if not _table(conn, "ie_schedule_days"):
        return []
    ws, we, _fs, _he = ccd.windows(today.isoformat())
    parts = []
    for key, name in IE_CHAMBERS:
        rows = _select(conn, "ie_schedule_days", ("date", "status", "note", "last_seen"),
                       "WHERE chamber = ? AND date >= ? AND date <= ? ORDER BY date",
                       (key, ws.isoformat(), we.isoformat()))
        if not rows:
            continue
        read = max(r["last_seen"] or "" for r in rows)
        listed = [datetime.date.fromisoformat(r["date"]) for r in rows if r["status"] == "listed"]
        note = next((r["note"] for r in rows if r["note"]), "")
        m = _IE_RESUMES.search(note or "")
        if listed:
            parts.append("{0} sitting (business listed {1})".format(name, ccd._days_text(listed)))
        elif m:
            parts.append("{0} resumes {1} {2} (schedule read {3})".format(
                name, m.group(1), m.group(2)[:3], _day(read)))
        else:
            parts.append("{0}: nothing on the published schedule this week (read {1})".format(name, _day(read)))
    return parts


def sitting(conn, code, today):
    """(parts, note): the sitting line for an edition that has none."""
    if conn is None:
        return [], "no store"
    if code == "ie":
        parts = ie_sitting(conn, today)
        return parts, None if parts else "no Oireachtas schedule days stored for this week"
    country = _adapter(code)
    if country is None:
        return [], "no sitting calendar is collected for this edition"
    from src import country_countdown as ccd
    from src import country_edition as ce
    rows = ccd.timeline(conn, country, today.isoformat(), ce.watchlist_of(country))
    line, missing = ccd.sitting_line(conn, country, today.isoformat(), rows)
    if not line:
        return [], "no published sitting calendar read ({0})".format(", ".join(missing) or "none")
    return [p.strip() for p in line.split(" · ") if p.strip()], None


# ---------------------------------------------------------------- 2. big dates

def _vote_context(ctx):
    return bool(re.match(r"^the last .*? (?:was|were) ", ctx or ""))


def mark_contexts(doc):
    """A big date's context that is not a recorded vote is the judge's
    why-line: say so (home_page._timeline prints "Why it matters:")."""
    n = 0
    for sec in _find(doc, "big dates"):
        for q in sec["quotes"]:
            for k, line in enumerate(q):
                if line.startswith("*Context:*"):
                    ctx = line[len("*Context:*"):].strip()
                    if ctx and not _vote_context(ctx) and not ctx.startswith("Why it matters:"):
                        q[k] = "*Context:* Why it matters: " + ctx
                    n += 1
    return n


def live_big_dates(conn, code, today, labels):
    """A Big dates section from the countdown timeline, for an edition that
    printed none: mark_big's rows with context_for's context. None when the
    country has no countdown adapter or no row scored 3."""
    country = _adapter(code)
    if country is None or conn is None:
        return None
    from src import countdown as cd
    from src import country_countdown as ccd
    from src import country_edition as ce
    from src import home_page
    t = today.isoformat()
    wl = ce.watchlist_of(country)
    rows = ccd.timeline(conn, country, t, wl)
    big = ccd.mark_big(rows, t)
    if not big:
        return None
    votes = ccd.votes_for_context(conn, country, t, wl)
    for r in big:
        r.context = ccd.context_for(r, votes, today.year)
    block = cd.render_big_dates(big, ce.AREA_LABELS)
    got = home_page.parse(block or "")
    return got["sections"][0] if got["sections"] else None


# ---------------------------------------------------------------- 3. further afield

def open_windows(doc):
    """An empty This week / Further afield prints its italic line as a
    paragraph, so the home page draws the card rather than skipping it."""
    for sec in _find(doc, "this week", "further afield"):
        if not sec["tables"] and not sec["paras"] and not sec["items"]:
            sec["paras"] = ["*{0}*".format(x.strip("*")) for x in sec["intro"]] or \
                ["*Nothing dated on our issues in this window.*"]
            sec["intro"] = []


# ---------------------------------------------------------------- 4. parliamentarians (5CA)

STRENGTH = (("++", "With us, strongly"), ("--", "Against us, strongly"), ("-", "Against us"), ("+", "With us"))
CHAMBERS = {"commons": "Commons", "senate": "Senate", "bundestag": "Bundestag", "congreso": "Congreso",
            "an": "Assemblée nationale", "senat": "Sénat", "dail": "Dáil", "seanad": "Seanad", "sejm": "Sejm",
            "house": "House", "lords": "Lords"}
_AGO = re.compile(r"(this week|(\d+) (day|week|month|year)s? ago|a (day|week|month|year) ago|today|yesterday)", re.I)
_UNIT = {"day": 1, "week": 7, "month": 30, "year": 365}


def _age(based_on):
    """Days ago of a 5CA row's 'Based on' ('a vote, 3 years ago'); 99999 unknown."""
    m = _AGO.search(based_on or "")
    if not m:
        return 99999
    if m.group(1).lower() in ("this week", "today", "yesterday"):
        return 0
    if m.group(2):
        return int(m.group(2)) * _UNIT[m.group(3).lower()]
    return _UNIT[m.group(4).lower()]


def _sheet_parts(path, code):
    """('Commons', 'Abortion') from data/5ca/ca-5ca-commons-abortion.csv."""
    m = re.match(r"^{0}-5ca-([a-z]+)-(.+)\.csv$".format(re.escape(code)), os.path.basename(path))
    if not m:
        return None, None
    chamber = CHAMBERS.get(m.group(1), m.group(1).title())
    return chamber, m.group(2).replace("-", " ").capitalize()


def placements(code, directory=None):
    """Every placed member of the country's 5CA sheets, their strongest
    placement first: [{name, meta, label, area, chamber, based_on,
    confidence, evidence, profile, rank, age, areas}]."""
    directory = directory or FIVECA_DIR
    csv.field_size_limit(1 << 24)
    best = {}
    for path in sorted(glob.glob(os.path.join(directory, "{0}-5ca-*.csv".format(code)))):
        chamber, area = _sheet_parts(path, code)
        if not chamber:
            continue
        with open(path, encoding="utf-8", newline="") as handle:
            for r in csv.DictReader(handle):
                col = next((c for c, _l in STRENGTH if (r.get(c) or "").strip() not in ("", "0")), None)
                who = _clean(r.get("Decision-Maker"))
                if not col or not who:
                    continue
                label = dict(STRENGTH)[col]
                try:
                    evidence = int(r.get("Evidence items") or 0)
                except ValueError:
                    evidence = 0
                p = {"who": who, "label": label, "area": area, "chamber": chamber,
                     "based_on": _clean(r.get("Based on")), "confidence": _clean(r.get("Confidence")),
                     "evidence": evidence, "profile": (r.get("Profile") or "").strip(),
                     "rank": 0 if col in ("++", "--") else 1, "age": _age(r.get("Based on"))}
                key = (p["rank"], p["age"], -p["evidence"])
                cur = best.get(who)
                if cur is None:
                    p["areas"] = {area}
                    best[who] = p
                else:
                    cur["areas"].add(area)
                    if key < (cur["rank"], cur["age"], -cur["evidence"]):
                        p["areas"] = cur["areas"]
                        best[who] = p
    order = lambda p: (p["rank"], p["age"], -len(p["areas"]), -p["evidence"], p["who"])  # noqa: E731
    got = sorted(best.values(), key=order)
    # With us and against us in turn within a strength: a vote that places
    # forty members the same way would otherwise fill the five cards with one
    # side, in alphabetical order (home_page._people keeps this order on a tie).
    out = []
    for rank in (0, 1):
        sides = [[p for p in got if p["rank"] == rank and p["label"].startswith(w)] for w in ("With", "Against")]
        for k in range(max(len(sides[0]), len(sides[1]))):
            out += [side[k] for side in sides if k < len(side)]
    return out


def _member_cell(who):
    """'Michael Cooper (Conservative) - St. Albert—Sturgeon River' ->
    'Michael Cooper (Conservative, St. Albert—Sturgeon River)': the UK
    card reads the name before the bracket and the bracket as the meta."""
    name, _, rest = who.partition("(")
    if not rest:
        return _cell(who)
    groups = re.findall(r"\(([^()]*)\)", "(" + rest)
    tail = re.search(r"\)\s*-\s*(.+)$", who)
    meta = ", ".join(x.strip() for x in groups + ([tail.group(1)] if tail else []) if x.strip())
    return "{0} ({1})".format(_cell(name), _cell(meta)) if meta else _cell(name)


def people_section(code, directory=None, limit=None):
    """The UK's "Parliamentarians on our issues" table (Member | Direction |
    What they argued) from the 5CA sheets, strongest first; None when no
    sheet places anyone."""
    got = placements(code, directory)
    if not got:
        return None, 0
    rows = []
    for p in got[:limit] if limit else got:
        line = "{0} ({1}): placed on {2}; {3}.".format(p["area"], p["chamber"], p["based_on"] or "the sheet's evidence",
                                                      p["confidence"] or "confidence not stated")
        more = len(p["areas"]) - 1
        if more:
            line += " Placed on {0} other issue{1} too.".format(more, "" if more == 1 else "s")
        name = _member_cell(p["who"])
        if p["profile"].startswith("http"):
            first, _, rest = name.partition(" (")
            name = "[{0}]({1})".format(first, p["profile"]) + (" (" + rest if rest else "")
        rows.append([name, p["label"], _cell(line)])
    sec = _section("Parliamentarians on our issues", tables=[{"head": ["Member", "Direction", "What they argued"],
                                                            "rows": rows}])
    return sec, len(got)


# ---------------------------------------------------------------- 5. courts

_COURT = re.compile(r"\b(court|tribunal|gericht)\b", re.I)


def courts(doc):
    """The edition's court section as the UK's "Courts" card: its own words,
    the court's name as the card's first line. Returns the names found."""
    found = []
    for sec in doc["sections"]:
        low = sec["name"].lower()
        if low == "courts" or not _COURT.search(sec["name"]) or low.startswith(("coverage", "reference")):
            continue
        found.append(sec["name"])
        sec["intro"] = ["{0}.".format(re.sub(r"\s*\(\d+\)$", "", sec["name"]))] + sec["intro"]
        sec["name"] = "Courts"
        sec["level"] = 2
    return found


# ---------------------------------------------------------------- 6. statements and publications

def publications_section(conn, code, today, labels):
    """gov_docs on our ground from the last PUBLICATIONS_DAYS, newest first,
    in the UK's list form ('16 Oct · [title](url) (body, type) · Issue')."""
    from src import country_site
    if not _table(conn, "gov_docs"):
        return None, "gov_docs is not in the store"
    ccs = country_site.members(code)
    since = (today - datetime.timedelta(days=PUBLICATIONS_DAYS)).isoformat()
    rows = _select(conn, "gov_docs", ("title", "doc_type", "body", "published", "closing_date", "url", "areas"),
                   "WHERE cc IN ({0}) AND substr(published,1,10) >= ? AND substr(published,1,10) <= ?".format(
                       ",".join("?" * len(ccs))), tuple(ccs) + (since, today.isoformat()))
    items = []
    for r in sorted(rows, key=lambda r: r["published"] or "", reverse=True):
        areas = _areas(r["areas"])
        if not areas or not r["url"] or not r["published"]:
            continue
        kind = (r["doc_type"] or "").replace("_", " ").lower()
        if "consult" in kind and (r["closing_date"] or "")[:10] >= today.isoformat():
            continue                                    # still open: a calendar row, not a publication
        bits = ", ".join(x for x in (_cell(r["body"]), _cell(kind)) if x)
        items.append("{0} · [{1}]({2}){3} · {4}".format(
            _day(r["published"]), _cell(r["title"]) or "(no title published)", r["url"],
            " ({0})".format(bits) if bits else "", _issue(areas, labels)))
    if not items:
        return None, "no gov_docs publication on our ground in the last {0} days".format(PUBLICATIONS_DAYS)
    return _section("Government publications", items=items), None


# ---------------------------------------------------------------- 7. what ministers were asked

def _pq_answers(conn, ccs, since, until):
    """{(cc, question_key): row} from pq_answers (branch country-pq-answers;
    {} while the table is absent or empty)."""
    if not _table(conn, "pq_answers"):
        return {}
    cols = ("cc", "question_key", "status", "question_text", "answer_text", "answered", "ministry",
            "answered_by", "asker", "url", "key_line", "areas", "tier")
    rows = _select(conn, "pq_answers", cols, "WHERE cc IN ({0}) AND (substr(answered,1,10) BETWEEN ? AND ? "
                   "OR answered IS NULL)".format(",".join("?" * len(ccs))), tuple(ccs) + (since, until))
    return {(r["cc"], str(r["question_key"])): r for r in rows}


def question_rows(conn, code, today, days=QUESTIONS_DAYS):
    """Questions on our ground from the last `days` (QUESTIONS_DAYS on the
    home; six months on the country's questions page, src/country_pages.py):
    [{title, url, who, dept, when, verb, asked, answer, note, why, areas}],
    answered first, newest first. Sources: pq_answers, <cc>_questions,
    ie_questions, de_vorgaenge (the Bundestag's questions)."""
    from src import country_site
    ccs = country_site.members(code)
    t = today.isoformat()
    since = (today - datetime.timedelta(days=days)).isoformat()
    pqa = _pq_answers(conn, ccs, since, t)
    used, out = set(), []

    def answer_of(a):
        if not a or (a["status"] or "") not in ("answered", "partial") or not a["answered"]:
            return None
        text = a["key_line"] or _clip(a["answer_text"], 300)
        return text or None

    for cc in ccs:
        table = "{0}_questions".format(cc)
        if cc == "ie" and _table(conn, "ie_questions"):
            for r in _select(conn, "ie_questions", ("question_key", "date", "asker", "party", "department",
                                                     "heading", "question", "answered", "answer_takeaway",
                                                     "why_it_matters", "areas", "tier", "triage_score", "url"),
                             "WHERE date >= ? AND date <= ?", (since, t)):
                areas = _areas(r["areas"])
                if not areas or (r["triage_score"] is not None and r["triage_score"] < 2):
                    continue
                a = pqa.get((cc, str(r["question_key"])))
                used.add((cc, str(r["question_key"])))
                answer = answer_of(a)
                note = ""
                if not answer and r["answered"] and r["answer_takeaway"]:
                    answer, note = r["answer_takeaway"], "summary, not the minister's words"
                out.append({"title": r["heading"] or "Parliamentary question", "url": r["url"],
                            "who": "{0} ({1})".format(r["asker"], r["party"]) if r["party"] else r["asker"],
                            "dept": r["department"] or "the Government",
                            "date": (a or {}).get("answered") or r["date"], "answered": bool(answer),
                            "asked": r["question"], "answer": answer, "note": note,
                            "why": r["why_it_matters"] if (r["triage_score"] or 0) >= 2 else "", "areas": areas})
        elif _table(conn, table) and {"question_id", "asker", "addressee"} <= _cols(conn, table):
            for r in _select(conn, table, ("question_id", "kind", "date", "title", "text", "asker", "party",
                                            "addressee", "answered", "url", "areas", "tier"),
                             "WHERE date >= ? AND date <= ?", (since, t)):
                areas = _areas(r["areas"])
                if not areas:
                    continue
                a = pqa.get((cc, str(r["question_id"])))
                used.add((cc, str(r["question_id"])))
                answer = answer_of(a)
                out.append({"title": r["title"] or "Question", "url": r["url"],
                            "who": "{0} ({1})".format(r["asker"], r["party"]) if r["party"] else (r["asker"] or "A member"),
                            "dept": (a or {}).get("ministry") or (r["addressee"] or "the government").split(";")[0],
                            "date": (a or {}).get("answered") if answer else r["date"], "answered": bool(answer),
                            "asked": (a or {}).get("question_text") or r["text"], "answer": answer, "note": "",
                            "why": "", "areas": areas})
    if code == "de" and _table(conn, "de_vorgaenge"):
        for r in _select(conn, "de_vorgaenge", ("vorgang_id", "titel", "vorgangstyp", "initiative", "datum",
                                                 "stand", "areas", "triage_score", "why_it_matters"),
                         "WHERE (vorgangstyp LIKE '%Frage%' OR vorgangstyp LIKE '%Anfrage%') AND datum >= ? "
                         "AND datum <= ?", (since, t)):
            areas = _areas(r["areas"])
            if not areas or (r["triage_score"] is not None and r["triage_score"] < 2):
                continue
            out.append({"title": r["titel"], "url": "https://dip.bundestag.de/vorgang/{0}".format(r["vorgang_id"]),
                        "who": "{0} ({1})".format(r["initiative"] or "Members", r["vorgangstyp"]),
                        "dept": "the Federal Government", "date": r["datum"], "answered": False,
                        "asked": "", "answer": None, "why": r["why_it_matters"] or "",
                        "note": "", "areas": areas, "stage": r["stand"]})
    for (cc, key), a in pqa.items():                     # answers whose question no table above holds
        if (cc, key) in used or not answer_of(a):
            continue
        areas = _areas(a["areas"])
        if not areas:
            continue
        out.append({"title": _clip(a["question_text"], 120) or "Question", "url": a["url"],
                    "who": a["asker"] or "A member", "dept": a["ministry"] or "the government",
                    "date": a["answered"], "answered": True, "asked": a["question_text"],
                    "answer": answer_of(a), "note": "", "why": "", "areas": areas})
    out.sort(key=lambda q: q["date"] or "", reverse=True)
    out.sort(key=lambda q: not q["answered"])
    return out


def ministers_section(conn, code, today, labels):
    """The UK's "What ministers were asked" section (grouped paragraphs, as
    home_page._ministers reads them) from question_rows; None when none."""
    if conn is None:
        return None, "no store"
    qs = question_rows(conn, code, today)
    if not qs:
        return None, "no question on our ground stored in the last {0} days".format(QUESTIONS_DAYS)
    shown = qs[:QUESTIONS_MAX]
    answered = sum(1 for q in qs if q["answered"])
    groups = {}
    for q in shown:
        groups.setdefault(labels.get(q["areas"][0], str(q["areas"][0])), []).append(q)
    paras = []
    for area, rows in groups.items():
        paras.append("**{0}** ({1} question{2})".format(area, len(rows), "" if len(rows) == 1 else "s"))
        for q in rows:
            when = _day(q["date"]) if q["date"] else "date not published"
            if not q["answered"] and q.get("stage"):
                when += " ({0})".format(_cell(q["stage"]))
            title = _cell(q["title"]).replace(" asked ", " asked: ")
            head = "**[{0}]({1})** - {2} asked {3}, {4} {5}".format(
                title, q["url"] or "#", _cell(q["who"]).replace(" asked ", " "),
                _cell(q["dept"]).replace(", answered", " answered").replace(", tabled", " tabled"),
                "answered" if q["answered"] else "tabled", when)
            paras.append(head)
            if q["asked"]:
                paras.append("*Asked:* " + _clip(q["asked"], 400))
            if q["answer"]:
                paras.append("*Answered* ({0}): {1}".format(q["note"], _clip(q["answer"], 500)) if q["note"]
                             else "*Answered:* " + _clip(q["answer"], 500))
            if q["why"]:
                paras.append("*Why it matters:* " + _clip(q["why"], 300))
    intro = "{0} question{1} on our issues from the last three weeks, {2} with an answer in the store".format(
        len(qs), "" if len(qs) == 1 else "s", answered)
    if len(qs) > len(shown):
        intro += "; the {0} shown are the answered first, then the newest".format(len(shown))
    sec = _section("What ministers were asked - and what they said", intro=[intro + "."], paras=paras)
    note = None
    if not _table(conn, "pq_answers"):
        note = "pq_answers not in the store yet (branch country-pq-answers): answers from the question tables only"
    return sec, note


# ---------------------------------------------------------------- 8. what changed

def changed_rows(change_list, items, prev_date):
    """The UK card's rows from the tracker's snapshot diff."""
    from src import home_page
    e = home_page.e
    by_id = {it["id"]: it for it in items}

    def link(it, title=None):
        title = title or (it or {}).get("title") or "an item"
        url = (it or {}).get("url")
        return '<a href="{0}">{1}</a>'.format(e(url), e(_clip(title, 120))) if url else "<b>{0}</b>".format(e(_clip(title, 120)))
    rows = []
    for c in change_list:
        it = by_id.get(c["id"])
        if c["kind"] == "new":
            rows.append('<div><span class="chg new">NEW</span> {0} on the tracker</div>'.format(link(it)))
        elif c["kind"] == "stage":
            rows.append('<div><span class="chg up">MOVED</span> {0}{1}</div>'.format(
                link(it), " now at <b>{0}</b>".format(e(c.get("new"))) if c.get("new") else ""))
        elif c["kind"] == "date":
            rows.append('<div><span class="chg">DATE</span> {0}: next date now <b>{1}</b></div>'.format(
                link(it), e(c.get("new"))))
        elif c["kind"] == "signatures":
            rows.append('<div><span class="chg up">+{0:,}</span> {1}: <b>{2:,}</b></div>'.format(
                c["new"] - c["old"], link(it), c["new"]))
        elif c["kind"] == "gone":
            rows.append('<div><span class="chg">GONE</span> {0} left the tracker</div>'.format(link(None, c.get("title"))))
    order = {"new": 0, "up": 1}
    rows.sort(key=lambda r: order.get(re.search(r'class="chg ?(\w*)"', r).group(1), 2))
    return rows


def dated_rows(items, today, days=7):
    """(rows, since): the UK card's rows from the tracker items dated in the
    last `days` days, newest first, for an edition with no snapshot yet."""
    from src import home_page
    e = home_page.e
    t = today if isinstance(today, datetime.date) else datetime.date.fromisoformat(str(today)[:10])
    since = (t - datetime.timedelta(days=days)).isoformat()
    label = {"vote": ("up", "VOTE"), "bill": ("", "BILL"), "pq": ("", "QUESTION"), "event": ("", "DEBATE"),
             "pet": ("", "PETITION"), "judgment": ("", "COURT"), "consult": ("", "CONSULTATION")}
    rows = []
    for it in sorted(items, key=lambda i: i.get("date") or "", reverse=True):
        d = it.get("date") or ""
        if not (since <= d <= t.isoformat()):
            continue
        cls, word = label.get(it.get("type"), ("", (it.get("type") or "item").upper()))
        title = _clip(it.get("title") or "an item", 120)
        link = '<a href="{0}">{1}</a>'.format(e(it["url"]), e(title)) if it.get("url") else "<b>{0}</b>".format(e(title))
        stage = it.get("stage") or ""
        rows.append('<div><span class="chg {0}">{1}</span> {2}{3} <span class="mu">({4})</span></div>'.format(
            cls, word, link, ": " + e(stage) if stage and stage.lower() not in title.lower() else "", e(_day(d))))
    return rows[:12], since


# ---------------------------------------------------------------- 9. decisions

def decisions_section(code, today, items, config_dir=None):
    """config/decisions-<cc>.yaml through src/decisions.py, as the UK's
    block, every line a bullet (home_page._decisions draws bullets)."""
    from src import decisions
    path = os.path.join(config_dir or CONFIG, "decisions-{0}.yaml".format(code))
    if not os.path.exists(path):
        return None, "no decisions log (config/decisions-{0}.yaml)".format(code)
    log = decisions.load(path)
    rows = decisions.collect(log, [(it.get("title"), it.get("why")) for it in items], today.isoformat(), today)
    bullets = []
    for r in rows["open"]:
        # A log entry with no decide-by date (Canada's draft log of 22 October
        # 2026 sets none the record does not give) says so once, not as
        # "decide by no date set; no date set".
        bullets.append("{0} Owner: {1}; {2}.".format(
            _cell(r["decision"]), _cell(r.get("owner")) or "unassigned",
            "decide by {0}; {1}".format(_day(r["decide_by"]), decisions._status(r).replace("**", ""))
            if r["decide_by"] else "no decide-by date set"))
    for r in rows["decided"]:
        bullets.append("Decided {0}: {1} — {2}.".format(_day(r["decided_on"]), _cell(r["decision"]),
                                                       _cell(r.get("outcome")) or "decided"))
    for u in rows["unlogged"]:
        bullets.append("Called an open decision, not yet logged: {0}".format(_cell(u["title"])))
    if not bullets:
        return None, "the decisions log has nothing open"
    return _section("Decisions needed", intro=["From config/decisions-{0}.yaml: who decides, and by when".format(code)],
                    items=bullets), None


# ---------------------------------------------------------------- 10. bills, all legislatures

# Regional and state bills the store holds, per edition: (table, region column,
# title, stage, date, url, key, extra WHERE). Only bill tables: Poland's
# regional acts (plr_acts) and Germany's Länder divisions are not bills.
REGIONAL = {
    "es": ("esr_bills", "region", "title", "status", "presented", "url", "bill_key", ""),
    "ca": ("prov_bills", "prov", "title_en", "latest_stage", "last_seen", "page_url", "bill_key",
           "AND royal_assent IS NULL AND tier = 1"),
    "au": ("aus_bills", "state", "title", "stage", "stage_date", "url", "bill_key", ""),
    "br": ("brs_bills", "uf", "title", "status", "status_date", "url", "bill_key", ""),
    "ar": ("arp_bills", "province", "title", "status", "presented", "url", "bill_key", ""),
    "it": ("it_reg_acts", "region", "title", "status", "status_date", "url", "act_key", ""),
    "ch": ("ch_canton_acts", "canton", "title", "status", "status_date", "url", "act_key", ""),
    "at": ("atl_items", "land", "title", "status", "date", "url", "item_key", ""),
    "be": ("ber_docs", "parliament", "title", "status", "date", "url", "doc_key", ""),
}
REGION_NAMES = {
    "es": {"an": "Andalucía", "ar": "Aragón", "as": "Asturias", "ib": "Illes Balears", "cn": "Canarias",
           "cb": "Cantabria", "cl": "Castilla y León", "cm": "Castilla-La Mancha", "ct": "Cataluña",
           "vc": "Comunitat Valenciana", "ex": "Extremadura", "ga": "Galicia", "md": "Madrid", "mc": "Murcia",
           "nc": "Navarra", "pv": "País Vasco", "ri": "La Rioja"},
    "ca": {"ab": "Alberta", "bc": "British Columbia", "mb": "Manitoba", "nb": "New Brunswick",
           "nl": "Newfoundland and Labrador", "ns": "Nova Scotia", "on": "Ontario", "pe": "Prince Edward Island",
           "qc": "Quebec", "sk": "Saskatchewan"},
}
_CLOSED = re.compile(r"\b(cerrad[oa]|caducad[oa]|retirad[oa]|rechazad[oa]|withdrawn|defeated|lapsed|died|"
                     r"royal assent|sanction\w*|sancionad[oa]|aprobad[oa]|promulgad[oa]|assented|enacted|"
                     r"arquivad[oa]|archiviat[oa]|erledigt|abgeschrieben|landtagsbeschluss|aangenomen|verworpen)\b",
                     re.I)


def regional_rows(conn, code, today, labels):
    """[[bill, where, stage, issue]] for the edition's regional and state
    bills on our ground, still in passage, from the last REGIONAL_DAYS."""
    spec = REGIONAL.get(code)
    if conn is None or spec is None or not _table(conn, spec[0]):
        return [], 0
    table, region, title, stage, date, url, key, extra = spec
    since = (today - datetime.timedelta(days=REGIONAL_DAYS)).isoformat()
    got = _select(conn, table, (region, title, stage, date, url, key, "areas", "last_seen"),
                  "WHERE areas IS NOT NULL AND areas NOT IN ('', '[]') AND COALESCE(substr({0},1,10), last_seen) >= ? {1}"
                  .format(date, extra), (since,))
    if code == "ca":                                    # a province's current legislature only
        latest = {}
        for r in _select(conn, table, ("prov", "legislature"), "WHERE legislature IS NOT NULL"):
            try:
                latest[r["prov"]] = max(latest.get(r["prov"], 0), int(r["legislature"]))
            except (TypeError, ValueError):
                continue
        keep = {(r["prov"], r["bill_key"]) for r in _select(conn, table, ("prov", "bill_key", "legislature"))
                if str(r["legislature"]) == str(latest.get(r["prov"]))}
        got = [r for r in got if (r[region], r[key]) in keep]
    rows = []
    for r in sorted(got, key=lambda r: (r[date] or r["last_seen"] or ""), reverse=True):
        areas = _areas(r["areas"])
        st = _clean(r[stage])
        if not areas or _CLOSED.search(st or ""):
            continue
        name = _cell(r[title]) or str(r[key])
        cell = "[{0}]({1})".format(_clip(name, 160), r[url]) if r[url] else _clip(name, 160)
        where = REGION_NAMES.get(code, {}).get((r[region] or "").lower(), (r[region] or "").upper())
        rows.append([cell, _cell(where), _cell(st) or "-", _issue(areas, labels)])
    return rows[:REGIONAL_MAX], len(rows)


def bills_section(doc, conn, code, today, labels):
    """The edition's board as "Bills we track, all legislatures", with a
    Stage column, and the regional bills (REGIONAL) added under their region."""
    secs = _find(doc, "bills we track", "active bills board")
    board = secs[0] if secs else None
    regional, total = regional_rows(conn, code, today, labels)
    if board is None and not regional:
        return None, 0
    if board is None:
        board = _section("Bills we track", tables=[{"head": ["Bill", "Where", "Stage", "Next", "Issue"], "rows": []}])
        doc["sections"].append(board)
    board["name"] = "Bills we track, all legislatures"
    board["level"] = 2
    if regional:
        t = board["tables"][0] if board["tables"] else {"head": ["Bill", "Where", "Stage", "Next", "Issue"], "rows": []}
        if not board["tables"]:
            board["tables"].append(t)
        hi = [h.lower() for h in t["head"]]
        if "stage" not in hi:                           # the countdown board has no Stage column: add one
            at = (hi.index("where") + 1) if "where" in hi else 1
            t["head"].insert(at, "Stage")
            for r in t["rows"]:
                r.insert(min(at, len(r)), "")
            hi = [h.lower() for h in t["head"]]
        col = {n: hi.index(n) for n in ("where", "stage", "next", "issue") if n in hi}
        for bill, where, stage, issue in regional:
            row = [""] * len(t["head"])
            row[0] = bill
            for name, value in (("where", where), ("stage", stage), ("issue", issue)):
                if name in col:
                    row[col[name]] = value
            if "next" in col:
                row[col["next"]] = "none set"
            t["rows"].append(row)
        if total > len(regional):
            board["paras"].append("*{0} more regional bill{1} on our ground in the store; the {2} most recent shown.*"
                                  .format(total - len(regional), "" if total - len(regional) == 1 else "s",
                                          len(regional)))
    return board, len(regional)


# ---------------------------------------------------------------- all together

def enrich(doc, conn, code, today, labels, items, change_list=None, prev_date=None, fiveca_dir=None,
           config_dir=None):
    """Give the parsed edition the UK home's sections (module docstring).
    Returns (doc, extra, report): extra for home_page.render, report
    {section: (count or None, note)} for the build's summary."""
    report = {}
    # 1. the header strip
    if not doc.get("sitting"):
        parts, note = sitting(conn, code, today)
        doc["sitting"] = parts
        report["header"] = (len(parts) or None, note)
    else:
        report["header"] = (len(doc["sitting"]), "from the edition")
    # 2. big dates
    if not _find(doc, "big dates"):
        sec = live_big_dates(conn, code, today, labels)
        if sec is not None:
            doc["sections"].insert(0, sec)
    n = mark_contexts(doc)
    bigs = sum(len(s["quotes"]) for s in _find(doc, "big dates"))
    report["big dates"] = (bigs or None, None if bigs else "no agenda row the session judge scored 3 in the window")
    # 3. further afield
    open_windows(doc)
    if not _find(doc, "further afield"):
        report["further afield"] = (None, "the edition has no Further afield window")
    else:
        rows = sum(len(t["rows"]) for s in _find(doc, "further afield") for t in s["tables"])
        report["further afield"] = (rows, None if rows else "nothing dated on our issues in the window (shown as such)")
    # 4. parliamentarians
    sec, placed = people_section(code, fiveca_dir)
    if sec is not None:
        _put(doc, sec, "parliamentarians on our issues")
        report["parliamentarians"] = (placed, None)
    else:
        _drop(doc, "parliamentarians on our issues")
        report["parliamentarians"] = (None, "no 5CA sheet places anyone yet (no confirmed reading)")
    # 5. courts
    found = courts(doc)
    report["courts"] = (len(found) or None, "; ".join(found) if found else "no court section in the edition (no court collector)")
    # 6. publications
    sec, note = publications_section(conn, code, today, labels) if conn is not None else (None, "no store")
    _drop(doc, "government publications")
    if sec is not None:
        doc["sections"].append(sec)
    report["publications"] = (len(sec["items"]) if sec else None, note)
    # 7. ministers
    sec, note = ministers_section(conn, code, today, labels)
    if sec is not None:
        _put(doc, sec, "what ministers were asked", "written and oral questions", "questions this week")
    q = sum(1 for p in (sec or {}).get("paras", []) if p.startswith("**["))
    report["ministers"] = (q or None, note)
    # 8. what changed
    rows = changed_rows(change_list or [], items, prev_date) if prev_date else []
    since = None
    if not prev_date:
        # No snapshot to compare with yet (the deploy keeps them from 21
        # October 2026): the card shows the tracker's items dated in the
        # last seven days instead, so a country home never opens empty.
        rows, since = dated_rows(items, today)
        if not rows:                                   # a quiet week: the last month instead
            rows, since = dated_rows(items, today, days=30)
    report["what changed"] = (len(rows) or None, (
        "nothing moved since the tracker's snapshot of {0}".format(prev_date) if prev_date else
        "no snapshot yet: {0} item(s) dated since {1}".format(len(rows), since)))
    # 9. decisions
    sec, note = decisions_section(code, today, items, config_dir)
    _drop(doc, "decisions needed")
    if sec is not None:
        doc["sections"].append(sec)
    report["decisions"] = (len(sec["items"]) if sec else None, note)
    # 10. bills
    board, regional = bills_section(doc, conn, code, today, labels)
    report["bills"] = (sum(len(t["rows"]) for t in board["tables"]) if board else None,
                       "{0} regional or state bill(s) added".format(regional) if regional else
                       ("no regional bill table for this edition" if code not in REGIONAL else
                        "no regional bill on our ground in passage"))
    from src import country_site
    extra = {
        "changed": rows,
        "changed_sub": ("From the tracker, against its snapshot of {0}.".format(_day(prev_date)) if prev_date else
                        "From the tracker's items dated since {0}. The week-on-week comparison starts once a "
                        "week of snapshots has been kept.".format(_day(since))),
        "pubs_words": {"group": "Government, on our issues",
                       "sub": "From the last {0} weeks, newest first, each with its source.".format(PUBLICATIONS_DAYS // 7)},
        "people_words": {"link": country_site.fiveca_page(code),
                         "sub": "The five clearest placements on the 5CA sheets, strongest first: confirmed "
                                "readings of recorded votes and speeches.",
                         "more": country_site.fiveca_page(code),
                         "more_text": "All {0} placed on the 5CA sheets →"},
    }
    return doc, extra, report


def report_lines(code, report):
    """'[gap]' lines for the sections drawn from nothing, and one summary."""
    drawn = [k for k in SECTIONS if report.get(k, (None,))[0]]
    lines = ["country home {0}: {1}".format(code, ", ".join(drawn) or "nothing beyond the edition")]
    for k in SECTIONS:
        n, note = report.get(k, (None, None))
        if not n and note:
            lines.append("  [gap] {0} {1}: {2}".format(code, k, note))
    return lines
