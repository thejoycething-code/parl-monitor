"""The European Union: a READER adapter for the shared country frameworks
(19 October 2026): the countdown layout of the EU edition
(src/country_countdown.py through tools/eu_monitor.py) and the shared agenda
(src/agenda.py, src/agendas/eu.py: plenary debates and votes, committee
meetings).

WHY A READER AND NOT AN EDITION. tools/eu_monitor.py renders the edition and
its DM; nothing here renders it.

ITEMS are the plenary divisions on our ground (eu_divisions; migration
hidden), each carrying the dossier its label names ('2022-0155') as
`watch_key`, for a big date's Context line.

TIMELINE_EXTRA: Commission initiatives open for feedback on the Better
Regulation portal whose window closes inside the horizon (eu_consultations,
tools/eu_monitor's own collector), on our ground, as COMMISSION rows,
"feedback closes".

THE WATCHLIST is config/eu_watchlist.yaml's dossiers, keyed by the API's
process id ('2022-0155'), as eu_dossiers is.

QUESTIONS, CITIZENS' INITIATIVES AND COURT JUDGMENTS (20 October 2026).
The EU edition has listed all three since September (tools/eu_monitor.py),
but this reader gave the shared frameworks divisions only, so the EU
tracker (src/country_site.ground_items) held none of them. Now:

  * QUESTIONS (kind "question"): MEPs' written, priority and oral
    questions on our ground (eu_pqs, tools/eu_pqs.py), keyed by the
    Parliament's identifier ('E-10-2026-003976'), so the government's
    answer (pq_answers, cc 'eu', src/pq_answers_eu.py) lands under each
    through country_edition.gather and the countdown's Key questions table
    (src/country_countdown.key_questions; 'eu' is in ADAPTER_QUESTIONS).
    The asker is the MEP roster's name (eu_meps).
  * CITIZENS' INITIATIVES (kind "petition"): ECIs on our ground the
    register listed in the window (eu_ecis, tools/eu_eci.py), with the
    signature count, the movement since the previous weekly read, the
    status, and, for one collecting signatures, its collection dates. One
    whose collection closes inside the countdown's eight weeks is also a
    DEADLINE row (timeline_extra, `eci_deadline_rows`).
  * COURT JUDGMENTS (kind "ruling"): the Court of Justice, the General
    Court and the European Court of Human Rights on our ground (eu_judgments,
    tools/eu_courts.py), one item per case: the court, the case number
    (the CELEX number read as 'C-666/24' / 'T-133/23'; HUDOC's application
    number), the date and one line (HUDOC's conclusion; for Luxembourg,
    which search term found it: EUR-Lex gives no more without a human).
    A HUDOC legal summary or press release on a case already listed joins
    that case's entry.

The EU judge's score (tools/eu_triage.py, these tables' triage_score):
an unwatched question, initiative or judgment it scored 0 is left out, as
an unwatched item the edition judge scored 0 leaves every other edition;
its why-line is the item's takeaway where the judge wrote one. Migration
(area 11) stays hidden.
Read-only on the store.
"""

from __future__ import annotations

import datetime
import os
import re

from src import agenda
from src import country_edition as ce

COMMISSION = "COMMISSION"
ECI = "ECI"
PQ_PAGE = "https://www.europarl.europa.eu/doceo/document/{0}_EN.html"
PQ_KIND = {"E": "Written question", "P": "Priority question", "O": "Oral question"}
ECI_RULE = ("One million statements of support, with each country's minimum reached in at "
            "least seven member states, oblige the Commission to respond.")
# HUDOC's document types, in the order one case's documents are preferred.
HUDOC = (("HEJUD", "judgment"), ("Committee Judgment", "committee judgment"),
         ("HEDEC", "decision"), ("Resolution - Execution", "resolution on executing the judgment"),
         ("CLIN", "legal summary"), ("HECOM", "communicated case"), ("PR", "press release"))
# CELEX sector-6 document codes (the two letters after the year).
CELEX_DOC = {"CJ": "judgment", "TJ": "judgment", "CO": "order", "TO": "order", "TB": "order",
             "CC": "Advocate General's opinion", "CN": "request for a preliminary ruling or new case",
             "TN": "new case", "CA": "notice of the judgment", "TA": "notice of the judgment"}
HUDOC_LABEL = dict(HUDOC)
HUDOC_RANK = {k: i for i, (k, _l) in enumerate(HUDOC)}
CELEX = re.compile(r"^6(\d{4})([A-Z]{2})(\d{4})")
WHEN = re.compile(r"\b(?:of|on) (\d{1,2} [A-Z][a-z]+ \d{4})")


def watchlist(config_dir=None):
    import yaml
    path = os.path.join(config_dir or ce.CONFIG, "eu_watchlist.yaml")
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as fh:
        raw = yaml.safe_load(fh) or {}
    return {str(d["process_id"]): d for d in raw.get("dossiers") or [] if d.get("process_id")}


# THE SAME-DAY VOTE BRIEF (22 October 2026, UK-parity package 11, branch
# eu-vote-briefs). src/country_vote_brief.py reads Parliament roll calls
# through items() like any country's votes, so each vote now also carries:
#   * `positions`: every MEP's recorded position (eu_votes: favor, against,
#     abstention) with the political group as the roster stands (eu_meps,
#     tools/eu_meps_enrich.py: the CURRENT group, so an MEP who changed group
#     since the vote shows the new one; said in `rebels_note`), and
#     `rebels`, the MEPs who voted against their group's majority (the
#     non-attached have no line to break). A vote with no names (an
#     electronic vote without a roll call) says so instead.
#   * `group` and `group_title`: the vote item's subject (the label before
#     " — "), so a report's dozens of split and amendment votes make ONE brief
#     a day (the brief groups by group and date), not one each; `final` marks the vote on the text as a whole (or
#     the provisional agreement), which the brief puts first.
# The tally line now carries the Parliament's own outcome ("ADOPTED" /
# "REJECTED") as the record words it, never derived from the numbers, and
# the item links the sitting's roll-call annex (RCV_URL).
POS_YES, POS_NO, POS_ABSTAIN = ("favor",), ("against",), ("abstention",)
GROUP_SHORT = {
    "Group of the European People's Party (Christian Democrats)": "EPP",
    "Group of the Progressive Alliance of Socialists and Democrats in the European Parliament": "S&D",
    "Patriots for Europe Group": "PfE",
    "European Conservatives and Reformists Group": "ECR",
    "Renew Europe Group": "Renew",
    "Group of the Greens/European Free Alliance": "Greens/EFA",
    "The Left group in the European Parliament - GUE/NGL": "The Left",
    "Europe of Sovereign Nations Group": "ESN",
    "Non-attached Members": "NI",
}
NON_ATTACHED = ("NI",)
# The sitting's roll-call annex to the minutes (every roll call with each
# MEP's vote), the record a reader opens; the brief links it, as Germany's
# links its poll. Only a link for people: our readers use the Open Data API
# (www.europarl.europa.eu answers our client a bot challenge).
RCV_URL = "https://www.europarl.europa.eu/doceo/document/PV-10-{0}-RCV_EN.html"
GROUP_NOTE = "Group as the Parliament's roster stands now (eu_meps), not necessarily at the vote."
NO_NAMES = "No MEP is named: the record holds the tally only (an electronic vote without a roll call)."
FINAL = re.compile(r"as a whole|ensemble du texte|single vote|vote unique|provisional agreement|"
                   r"accord provisoire|vorläufige einigung", re.I)


def short_group(label):
    return GROUP_SHORT.get((label or "").strip(), ce.clean(label) or None)


def positions(conn, vote_id):
    """[(name, group, position)] as stored for one roll call."""
    try:
        got = ce.rows(conn, "SELECT COALESCE(m.name, v.person_id) AS name, m.group_label AS grp, "
                            "v.position FROM eu_votes v LEFT JOIN eu_meps m ON m.person_id = "
                            "v.person_id WHERE v.vote_id = ? ORDER BY m.name", (vote_id,))
    except Exception:                                   # noqa: BLE001 - a store without the tables
        return []
    return [(ce.clean(r["name"]), short_group(r["grp"]), r["position"]) for r in got]


def subject_of(label):
    """(the vote item's subject, the decision's own words) from a stored label
    'Subject — A10-0220/2026 - Name - § 85/2'."""
    head, _, tail = (label or "").partition(" \u2014 ")
    return head.strip(), tail.strip()


def items(conn, since, until, wl):
    from src.agendas import eu as eu_agenda
    out = []
    for r in ce.rows(conn, "SELECT * FROM eu_divisions WHERE date > ? AND date <= ? ORDER BY date",
                     (since, until)):
        refs = eu_agenda.refs_of(r["label"])
        areas = ce.areas_of(r["areas"])
        watched = any(k in wl for k in refs)
        if not areas and not watched:
            continue
        outcome = r["outcome"] if "outcome" in r.keys() else None
        tally = ce.tally_line(r["favor"] or 0, r["against"] or 0, r["abstention"] or 0,
                              (outcome or "").lower() or None)
        pos = positions(conn, r["vote_id"])
        subject, decision = subject_of(r["label"])
        out.append(ce.vote("eu", r["vote_id"], r["date"], ce.clean(r["label"]), areas, r["tier"],
                           watched, [tally], watch_key=refs[0] if refs else None,
                           url=RCV_URL.format(r["date"]) if r["date"] else None,
                           group=subject or None,
                           group_title=subject or None,
                           final=bool(FINAL.search(decision or "")),
                           positions=pos or None,
                           rebels=ce.rebels(pos, POS_YES, POS_NO, skip=NON_ATTACHED) if pos else None,
                           rebels_note=GROUP_NOTE if pos else NO_NAMES))
        # The EU judge's own score (tools/eu_triage.py, eu_divisions.triage_score,
        # an inherited roll call carrying its text's), for the post-review brief
        # (src/country_vote_brief.run_judged). Not `judge`: that key is the
        # edition session judge's (src/edition_judge.annotate overwrites it).
        keys = r.keys()
        out[-1].update(eu_judge=r["triage_score"] if "triage_score" in keys else None,
                       eu_judge_why=ce.clean(r["why_it_matters"]) if "why_it_matters" in keys
                       else None)
    return out


def _scored_out(r, watched=False):
    """The EU judge scored the row 0 and nothing watches it."""
    keys = r.keys()
    return "triage_score" in keys and r["triage_score"] == 0 and not watched


def _why(r):
    return ce.clean(r["why_it_matters"]) if "why_it_matters" in r.keys() else ""


def questions(conn, since, until, wl):
    out = []
    for r in ce.rows(conn, "SELECT p.*, m.name AS asker_name FROM eu_pqs p LEFT JOIN eu_meps m "
                           "ON m.person_id = p.asker WHERE " + ce.window_sql("p.date")
                     + " ORDER BY p.date, p.identifier", (since, until)):
        watched = r["identifier"] in wl
        if not ce.on_ground(r["areas"], watched) or _scored_out(r, watched):
            continue
        what = PQ_KIND.get((r["identifier"] or "?")[:1], "Question")
        asker = ce.clean(r["asker_name"])
        take = what + (" from {0}".format(asker) if asker else "")
        why = _why(r)
        it = ce.item("eu", "question", r["identifier"], r["date"], r["title"], ce.areas_of(r["areas"]),
                     r["tier"], watched, url=PQ_PAGE.format(r["identifier"]), terms=r["matched_terms"],
                     takeaway=take + (". " + why if why else ""))
        # For the countdown's Key questions table (src/country_countdown.key_questions).
        it.update(asker=asker or None)
        out.append(it)
    return out


def _count(n):
    return "{0:,}".format(n) if n is not None else "not published"


def eci_items(conn, since, until, wl):
    """ECIs on our ground the register listed in the window, dated the day
    first seen when that is in the window, else the last read in it."""
    out = []
    for r in ce.rows(conn, "SELECT * FROM eu_ecis WHERE substr(first_seen,1,10) <= ? AND "
                           "substr(last_seen,1,10) > ? ORDER BY reg_num", (until, since)):
        watched = r["reg_num"] in wl
        if not ce.on_ground(r["areas"], watched) or _scored_out(r, watched):
            continue
        new = since < (r["first_seen"] or "")[:10] <= until
        date = (r["first_seen"] if new else min(r["last_seen"], until))[:10]
        ongoing = (r["status"] or "").upper() == "ONGOING"
        line = "Signatures: {0}".format(_count(r["supporters"]))
        if r["prev_supporters"] is not None and r["supporters"] is not None \
                and r["supporters"] != r["prev_supporters"]:
            line += " ({0:+,} since the previous weekly read)".format(
                r["supporters"] - r["prev_supporters"])
        lines = [line + "."]
        keys = r.keys()
        deadline = r["deadline"] if "deadline" in keys else None
        start = r["collection_start"] if "collection_start" in keys else None
        if ongoing:
            if deadline or start:
                lines.append("Collection: {0}{1}.".format(
                    "opened {0}".format(ce.long_date(start)) if start else "opening date not read",
                    ", closes {0}".format(ce.long_date(deadline)) if deadline else
                    ", closing date not read"))
            else:
                lines.append("Collection: its dates are not read yet (tools/eu_eci.py reads them "
                             "from the register's details record).")
        lines.append(ECI_RULE)
        status = {"ONGOING": "collecting signatures", "ANSWERED": "answered by the Commission",
                  "VERIFICATION": "signatures being verified"}.get((r["status"] or "").upper(),
                                                                  ce.clean(r["status"]).lower())
        take = "European Citizens' Initiative {0}, {1}: {2} signatures{3}".format(
            r["reg_num"], status, _count(r["supporters"]),
            "; closes {0}".format(ce.short_date(deadline)) if ongoing and deadline else "")
        why = _why(r)
        out.append(ce.item("eu", "petition", r["reg_num"], date, r["title"], ce.areas_of(r["areas"]),
                           r["tier"], watched, status=status, url=r["support_link"] or None,
                           lines=lines, terms=r["matched_terms"],
                           takeaway=take + (". " + why if why else "")))
    return out


def eci_deadline_rows(conn, today, until, wl):
    """ECIs on our ground whose collection closes today to `until`: DEADLINE
    rows for the countdown's tables."""
    out = []
    try:
        got = ce.rows(conn, "SELECT * FROM eu_ecis WHERE status = 'ONGOING' AND deadline >= ? "
                            "AND deadline <= ? ORDER BY deadline", (today, until))
    except Exception:                                   # noqa: BLE001 - a store before the column
        return out
    for r in got:
        watched = r["reg_num"] in wl
        if not ce.on_ground(r["areas"], watched) or _scored_out(r, watched):
            continue
        it = ce.item("eu", "agenda", "eci:" + r["reg_num"], r["deadline"][:10], r["title"],
                     ce.areas_of(r["areas"]), r["tier"], watched, status="collecting signatures",
                     url=r["support_link"] or None, terms=r["matched_terms"])
        it.update(where="DEADLINE", detail="citizens' initiative closes",
                  extra="{0} signatures".format(_count(r["supporters"])), deadline=True, keys=[])
        out.append(it)
    return out


def case_number(r):
    """'C-666/24' / 'T-133/23' from a CELEX number; HUDOC's application number."""
    m = CELEX.match(r["app_no"] or "")
    if m and str(r["item_id"]).startswith("CJEU:"):
        return "{0}-{1}/{2}".format("T" if m.group(2).startswith("T") else "C",
                                    int(m.group(3)), m.group(1)[2:])
    app = (r["app_no"] or "").strip()
    return "" if app in ("", "-") else "Application no. " + app.replace(";", ", ")


def court_of(r):
    """(court, document): 'Court of Justice', 'judgment'."""
    if str(r["item_id"]).startswith("CJEU:"):
        m = CELEX.match(r["app_no"] or "")
        code = m.group(2) if m else ""
        court = "General Court" if code.startswith("T") or (r["doc_type"] or "").startswith(
            "General Court") else "Court of Justice"
        return court, CELEX_DOC.get(code, "document")
    dt = r["doc_type"] or ""
    if dt == "Resolution - Execution":
        return "Committee of Ministers (Council of Europe)", HUDOC_LABEL[dt]
    return "European Court of Human Rights", HUDOC_LABEL.get(dt, dt or "document")


def _case_date(r):
    if r["date"]:
        return r["date"][:10]
    m = WHEN.search(r["case_name"] or "")
    if m:
        try:
            return datetime.datetime.strptime(m.group(1), "%d %B %Y").date().isoformat()
        except ValueError:
            return None
    return None


def _fold(name):
    name = re.sub(r"^(case of|judgment|decision)\s+", "", (name or "").strip(), flags=re.I)
    return " ".join(re.sub(r"[^a-z0-9]+", " ", name.split(" - ")[0].lower()).split())


def ruling_items(conn, since, until, wl):
    """One item per case (see COURT JUDGMENTS in the module docstring)."""
    cases, order = {}, []
    got = []
    for r in ce.rows(conn, "SELECT * FROM eu_judgments ORDER BY date, item_id"):
        d = _case_date(r)
        if not d or not (since < d <= until):
            continue
        watched = r["item_id"] in wl
        if not ce.on_ground(r["areas"], watched) or _scored_out(r, watched):
            continue
        got.append((r, d, watched))
    names = {}
    for r, d, watched in got:
        num = case_number(r)
        court, _doc = court_of(r)
        k = (court, num) if num else (court, "doc:" + str(r["item_id"]))
        if not num and (r["doc_type"] or "") == "PR":
            k = names.get(_fold(r["case_name"]), k)
        if k not in cases:
            cases[k] = []
            order.append(k)
        cases[k].append((r, d, watched))
        if num:
            names.setdefault(_fold(r["case_name"]), k)
    out = []
    for k in order:
        docs = sorted(cases[k], key=lambda x: (HUDOC_RANK.get(x[0]["doc_type"] or "", 0), x[1]))
        r, d, _w = docs[0]
        court, doc = court_of(r)
        num = case_number(r)
        conclusion = ce.clean(r["conclusion"])
        if conclusion.startswith("found by search term:"):
            line = ("EUR-Lex's case-law search found it on the term '{0}'; the reasoning is on "
                    "the page, for a person to read.".format(conclusion.split(":", 1)[1].strip()))
        elif conclusion:
            line = "Conclusion: " + ce.clip(conclusion, 240)
        else:
            line = None
        lines = [x for x in [line] if x]
        if r["respondent"]:
            lines.append("Respondent state: {0}.".format(ce.clean(r["respondent"])))
        for o, od, _ow in docs[1:]:
            lines.append("Also: {0}, {1}{2}.".format(court_of(o)[1], ce.short_date(od),
                                                   " ({0})".format(o["url"]) if o["url"] else ""))
        take = "{0}{1}, {2}".format(doc, ", " + num if num else "", ce.long_date(d))
        why = _why(r)
        areas = sorted({a for o, _d, _w in docs for a in ce.areas_of(o["areas"])})
        tiers = [o["tier"] for o, _d, _w in docs if o["tier"]]
        # A Luxembourg title is boilerplate ("Judgment of the General Court
        # (Intermediate Chamber) of 30 September 2026."), the same for every
        # case decided that day, and the editions fold items of one kind
        # with one title into one (country_edition.collapse_titles): the
        # case number leads, so four cases stay four.
        title = r["case_name"]
        if num and str(r["item_id"]).startswith("CJEU:"):
            title = "{0}: {1}".format(num, title)
        it = ce.item("eu", "ruling", r["item_id"], max(x[1] for x in docs), title, areas,
                     min(tiers) if tiers else None, any(w for _r, _d, w in docs),
                     status=court, url=r["url"], lines=lines, terms=r["matched_terms"],
                     takeaway=take + (". " + why if why else ""), refs=[num] if num else None)
        it.update(document=doc, case=num or None, source_title=r["case_name"])
        out.append(it)
    return out


def all_items(conn, since, until, wl):
    return (items(conn, since, until, wl) + questions(conn, since, until, wl)
            + eci_items(conn, since, until, wl) + ruling_items(conn, since, until, wl))


def timeline_rows(conn, today, until, wl):
    return feedback_rows(conn, today, until, wl) + eci_deadline_rows(conn, today, until, wl)


def feedback_rows(conn, today, until, wl):
    out = []
    for r in ce.rows(conn, "SELECT * FROM eu_consultations WHERE closes >= ? AND closes <= ? "
                           "ORDER BY closes", (today, until)):
        areas = ce.areas_of(r["areas"])
        if not areas:
            continue
        it = ce.item("eu", "agenda", "hys:" + str(r["key"]), r["closes"][:10], r["title"], areas,
                     r["tier"], False, url=r["url"], terms=r["matched_terms"], body=r["summary"] or "")
        it.update(where=COMMISSION, detail="feedback closes", deadline=True, keys=[], extra=None)
        out.append(it)
    return out


COUNTRY = ce.Country(
    cc="eu", name="the European Union", chamber="European Parliament", language="English",
    taxonomies=(("taxonomy.yaml", None),),
    items=all_items, flag=":flag-eu:", watchlist=watchlist,
    week_ahead=agenda.week_ahead_fn("eu"), ahead_note=agenda.ahead_note_fn("eu"),
    members_note="Roll-call votes record every MEP's position with the political group.",
    coverage=("A reader for the shared frameworks (the countdown and the shared agenda); "
              "tools/eu_monitor.py renders the edition.",),
    timeline_extra=timeline_rows,
)
