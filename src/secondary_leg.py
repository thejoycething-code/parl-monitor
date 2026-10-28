"""Secondary legislation for the country editions: the UK's statutory
instrument tracking (src/ingest/sis.py, tools/refresh_si_steps.py,
docs/si-mockups.html) for the other countries the monitor covers
(Chris, 19 October 2026: "a country analogue of the UK's statutory
instrument tracking").

WHAT THE UK DOES. Each SI on our ground is followed through Parliament's own
procedure record: laid, the JCSI's report, approved or annulled, debated, in
force; the scrutiny deadline (objection or approval period end) is a dated
step, and the countdown shows it (src/countdown.py). Nothing is counted in
sitting days here: a deadline is a date a source printed.

THE SHARED DESIGN. One instrument table and one step table for every
country, one module (this one), one adapter per country
(src/secondary_leg_sources/<cc>.py):

  * `sec_leg` (src/db.py), keyed (cc, inst_id), inst_id '<source>:<id>':
    the instrument, its areas, its procedure (the scrutiny route named in
    words, NULL where none exists), its latest stage and its next deadline;
  * `sec_leg_steps`, keyed (cc, inst_id, step, date, house): every dated
    step a source recorded, from the STEPS vocabulary below, with the
    source's own words as `detail`;
  * `sec_leg_runs`, one row per source and run date, as gov_doc_runs: so
    "nothing on our ground" can be told from "never read" and "read with
    gaps".

STEPS (one vocabulary, the UK's journey generalised):

    proposed            published as a draft or proposal (Canada Gazette
                        Part I, a US notice of proposed rulemaking, a draft
                        decree out for consultation)
    comment_closes      the comment or consultation deadline        DEADLINE
    made                signed, made, adopted
    registered          registered or published as made (an SOR's
                        registration, the Federal Register of Legislation,
                        the Journal officiel, BOE, Iris Oifigiuil's notice)
    laid                tabled before a House
    scrutiny_deadline   the last day a House can disallow or annul  DEADLINE
    motion              a motion (or resolution) on the instrument, to
                        disallow, annul, disapprove or approve it, given
                        notice of, introduced or moved
    disallowed, approved, motion_failed    the outcome of such a motion
                        (approved: an affirmative motion carried, a
                        decree-law convalidated, a Bundesrat's consent)
    committee           a scrutiny committee's report or opinion
    in_force            the date it comes (or came) into force
    final               a proposal's final instrument (the US final rule,
                        the Part II registration): its id is in `detail`

A deadline is a step of a DEADLINE_STEPS kind; `deadline_rows()` is the
countdown's contract, exactly as src/gov_docs.deadline_rows(): instruments on
our ground (or watched) with a deadline step in [start, end].

WHERE THE ROWS COME FROM. Mostly from what other collectors already store,
read here, never fetched twice: au_instruments (tools/au_schedule.py: the
Register's open-for-disallowance list with each House's last day, and the
scrutiny record of those on our ground), ca_gazette_items
(tools/ca_gazette.py: Part I proposed regulations with their comment
period, Part II registered regulations), us_fr_documents
(tools/us_federal_register.py: proposed rules with comments_close_on,
final rules with effective_on) and us_bills (joint resolutions of
disapproval under the Congressional Review Act), and gov_docs
(src/gov_docs.py: draft decrees with a closing date, made decrees from each
country's gazette). An adapter may also READ, through the guarded client
(robots.txt asked for every URL and redirect hop, documented APIs excepted:
src/robots_guard.guard), what no collector holds: Australia's scrutiny
record for made instruments on our ground that are no longer open for
disallowance.

ON OUR GROUND is the underlying collector's own classification (each
matched more than a title: the Gazette's notice text, the CFR index terms,
an instrument's enabling Act), the gov_docs precision gate included; area
11 (migration) alone is never on our ground (src/latam.HIDDEN_AREAS), as
everywhere. Only instruments on our ground or watched are stored.

COUNTRIES WITHOUT A SOURCE are named in GAPS with the reason, and the
coverage line says so; nothing is guessed.

WHY SOME ADAPTERS RAN EMPTY (21 October 2026, the parity audit's package 3:
AU, EU, FR, AT, CH and AR stored nothing on their first run; NL, PT, ES, BR,
HR, MX and PL one or two). Each was checked against its official source,
through src/robots_guard, on the store of that day (sha 1bb53b0adf4d):

  * WINDOW TOO SHORT (ours, fixed): the gov docs readers of the gazettes
    look back only as far as a weekly run needs (the Journal officiel 21
    days, the BOE 31, the Staatsblad 35) and gov_docs keeps only what is on
    our ground, so readers that started on 16 October never held the rest of
    the window this module mirrors. src/gov_docs.py CATCH-UP now reads the
    whole gov docs window once: the Journal officiel back 92 days found 4
    acts on our ground where 21 days found none, the BOE 2 where 31 found none.
  * NOTHING ON OUR GROUND IN WHAT WAS READ (genuine): Australia's 264
    instruments open for disallowance and 401 made in the window (the
    Register's own API): only migration instruments match; the EU's 117 most
    recent delegated acts and RPS measures (the EP's API): fisheries,
    financial standards, chemicals, food; Switzerland's 110 acts and
    ordinances in the AS (fedlex) and 34 drafts in Vernehmlassung; Austria's
    13 drafts in Begutachtung (made Verordnungen were not readable then:
    RIS was Disallow: /; since 23 October 2026 RIS-IT Support's written
    conditions let src/gov_doc_sources/at.py read the BGBl and the
    Begutachtungsentwürfe); Italy's 261 acts in the Gazzetta's 30-day list (the only
    listing it publishes); Croatia's 207 Narodne novine acts and Poland's 218
    Dziennik Ustaw acts (tier 2 matches only: textbooks, a maternity
    benefit form, a housing price decree, which the precision gate keeps
    out, as for every country).
  * THE MADE-REGULATION GATE: a made regulation needs a tier 1 term (or a
    watchlist key) in its title, a draft any match (src/gov_docs.on_ground).
    Kept as it is: the tier 2 matches seen were not ours.
  * SOURCES OUT OF REACH (honest gaps, unchanged): the French consultations
    site answered a maintenance page on 21 October (now named as such, not
    "layout changed?"); Argentina's Boletín is read a week at a time with at
    most 40 avisos opened for their words, and the Bicameral committee's
    dictámenes in the Diputados' open data stop at June 2025, most not yet
    joinable to a decree because the register's backfill is short; Brazil's
    DOU is Disallow: / (only numbered decrees, through the Senate's API);
    Portugal's Diário feeds carry only the latest issue (the daily ledger
    keeps 35 days); the Senato's SPARQL endpoint refused Italy's atti del
    Governo read on 21 October (handled by its own gate).

A mirror that kept nothing now says what its gov docs readers listed
(gov_docs_reads), so the coverage line tells "read, nothing ours" from
"never read". The editions' block shows the instruments still live, not
only those that moved this week (board_rows).

FAILING LOUD. A source that failed is a [gap] line, a gaps row under
'<cc>-secleg-<source>' and an ok=0 run row; tools/country_secondary_leg.py
exits 3 (stored with gaps) or 1 (nothing stored). The weekly step never
costs the store or the edition.

ONE WRITER AT A TIME on data/parl-monitor.db.
"""

from __future__ import annotations

import collections
import dataclasses
import datetime
import importlib
import json
import os
import re
import time
from typing import Callable, Optional

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

WINDOW_DAYS = 365            # instruments with a step in the last year (a CRA resolution stays live all Congress)
SOURCE_SECONDS = 300         # a reading source stops starting new fetches after this
STEPS = ("proposed", "comment_closes", "made", "registered", "laid", "scrutiny_deadline",
         "motion", "disallowed", "approved", "motion_failed", "committee", "in_force", "final")
DEADLINE_STEPS = ("comment_closes", "scrutiny_deadline")
# The latest stage, by precedence: an outcome outranks its motion, a final
# instrument its proposal (a later date need not mean a later stage: a
# disallowance deadline is a date ahead).
STAGE_ORDER = ("proposed", "comment_closes", "made", "registered", "laid", "committee",
               "scrutiny_deadline", "motion", "motion_failed", "approved", "disallowed",
               "final", "in_force")
STAGE_WORDS = {
    "proposed": "proposed", "comment_closes": "comments close", "made": "made",
    "registered": "registered", "laid": "laid", "scrutiny_deadline": "last day to disallow",
    "motion": "motion moved", "disallowed": "disallowed", "approved": "approved",
    "motion_failed": "motion failed", "committee": "committee report",
    "in_force": "in force", "final": "final instrument published",
}
DETAIL_CAP = 300

# Countries the editions cover with no adapter here, and why (19 October
# 2026). An adapter-less country prints this in its coverage line. Uruguay
# left this list on 20 October 2026: IMPO's decrees base is read
# (src/secondary_leg_sources/uy.py).
GAPS = {
    "be": "the Moniteur belge / Belgisch Staatsblad disallows /eli/, /cgi/, /mopdf/ and every "
          "listing path in robots.txt and belgiquelex.be answers 403 (src/gov_doc_sources/be.py); "
          "the Council of State lists royal decrees only after publication, by matter and without "
          "titles (its texts under /dbx/ are disallowed), and no route gives drafts, since its "
          "opinions on draft decrees are published only once the decree is (checked 20 October 2026)",
    "bo": "the Gaceta Oficial de Bolivia (gacetaoficialdebolivia.gob.bo) does not answer: the "
          "name resolves only through a public resolver and the host times out on ports 80 and "
          "443 from the laptop and the Mac Mini (20 October 2026); the Presidency lists five "
          "hand-picked norms, no feed",
    "gt": "the Diario de Centro América (dca.gob.gt, legal.dca.gob.gt) refuses the laptop "
          "with a Cloudflare block and its robots.txt is unread; it answered GitHub's runners "
          "on 9 October 2026, so a reader needs a runner probe first (20 October 2026); no "
          "other official host republishes the acuerdos (SGP, MINFIN, OJ, datos.gob.gt refuse)",
    "hn": "La Gaceta is listed by issue with its printed sumario (hn_gazette), which names each "
          "instrument's issuer, type and number but no subject (20 October 2026: 38 instruments "
          "in October's 12 issues), so none can be classified; the subjects are only in the "
          "PDFs (up to 28 MB an issue, not fetched)",
    "nic": "La Gaceta is read as a light check (nic_gazette_items): notices split from the "
           "page text, with no instrument number or stage; no adapter",
}

# `listed` (23 October 2026: Chris, parity for the leaders): a source that
# reads a whole register and returns only what is ours (Germany's DIP sweep
# of every Verordnung) says how many it read, so the coverage line counts
# what was read in the window, not only what was kept. None: the instruments
# returned in the window, as before.
# `skipped` (27 October 2026: Chris, "Austria build"): a source that may not
# ask its host now (Austria's RIS outside RIS-IT Support's hours,
# src/secondary_leg_sources/at.py) says why in `note` and is logged as a
# skip: no run row (the coverage line keeps its last real read) and no gap.
Got = collections.namedtuple("Got", "instruments note gaps listed skipped", defaults=(None, False))


@dataclasses.dataclass
class Source:
    code: str
    name: str
    read: Callable                       # fn(conn, client, today, log) -> got(...)
    url: str = ""
    procedure: Optional[str] = None      # the scrutiny route, in words, if one exists
    # A longer window for a source whose instruments stay live for years
    # (20 October 2026: an Argentine DNU is in force until BOTH Houses reject
    # it, with no time limit, Ley 26.122): the larger of this and the run's.
    window_days: Optional[int] = None


def got(instruments, note=None, gaps=(), listed=None, skipped=False):
    return Got(list(instruments), note, list(gaps), listed, skipped)


def one_line(value):
    return " ".join(str(value or "").replace("\xa0", " ").split())


def iso(value):
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", str(value or "").strip())
    return "{0}-{1}-{2}".format(*m.groups()) if m else None


def loads(raw):
    try:
        val = json.loads(raw) if isinstance(raw, str) else (raw or [])
    except (TypeError, ValueError):
        return []
    return list(val) if isinstance(val, list) else []


def dumps(values):
    return json.dumps(list(values or []), ensure_ascii=False)


def step(kind, date, house=None, detail=None, url=None):
    """One dated step. `date` may be None only for a step whose date no source
    printed (it is then stored with date '' and never counts as a deadline)."""
    if kind not in STEPS:
        raise ValueError("unknown step {0!r}".format(kind))
    return {"step": kind, "date": iso(date) or "", "house": house or "",
            "detail": one_line(detail)[:DETAIL_CAP] or None, "url": url}


def instrument(source, inst_id, title, kind, steps, body=None, url=None, areas=(), terms=(),
               tier=None, watch_keys=(), refs=(), procedure=None):
    """One instrument as an adapter returns it. Areas, terms and tier are the
    underlying collector's classification, carried as they are."""
    areas = sorted({int(a) for a in (loads(areas) if isinstance(areas, str) else areas or ())
                    if str(a).lstrip("-").isdigit()})
    return {"source": source, "inst_id": "{0}:{1}".format(source, inst_id),
            "title": one_line(title) or "(no title published)", "kind": one_line(kind) or None,
            "body": one_line(body) or None, "url": url, "areas": areas,
            "matched_terms": loads(terms) if isinstance(terms, str) else list(terms or ()),
            "tier": tier, "watch_keys": list(watch_keys or ()),
            "refs": [str(r) for r in refs or () if str(r).strip()],
            "procedure": procedure, "steps": [s for s in steps if s]}


def on_ground(inst):
    from src import latam
    return bool(inst.get("watch_keys")) or bool(latam.areas_of(inst.get("areas")))


def stage_of(steps, today, cc=None):
    """(stage, stage_date, deadline, deadline_kind, status) from the steps.
    The stage is the highest in STAGE_ORDER among steps dated on or before
    today (a deadline step counts once its date is set, whatever the date);
    the deadline is the soonest DEADLINE_STEPS date still ahead."""
    rank = {s: i for i, s in enumerate(STAGE_ORDER)}
    done = [s for s in steps if s["step"] in DEADLINE_STEPS or (s["date"] and s["date"] <= today)]
    best = max(done, key=lambda s: (rank.get(s["step"], -1), s["date"]), default=None)
    ahead = sorted((s for s in steps if s["step"] in DEADLINE_STEPS and s["date"]
                    and s["date"] >= today), key=lambda s: s["date"])
    dl = ahead[0] if ahead else None
    status = status_line(steps, today, cc)
    return ((best or {}).get("step"), (best or {}).get("date") or None,
            dl["date"] if dl else None, dl["step"] if dl else None, status)


def status_line(steps, today, cc=None):
    """Where the instrument is, from recorded steps only (the UK's
    sis.status_from_steps): '<Stage> <date>; comments close <date>'. `cc`
    picks the country's words for a scrutiny deadline (SCRUTINY_WORDS)."""
    rank = {s: i for i, s in enumerate(STAGE_ORDER)}
    past = sorted((s for s in steps if s["date"] and s["date"] <= today
                   and s["step"] not in DEADLINE_STEPS), key=lambda s: (rank.get(s["step"], -1), s["date"]))
    parts = []
    if past:
        last = past[-1]
        parts.append("{0} {1}".format(STAGE_WORDS[last["step"]].capitalize(), last["date"]))
    for s in sorted((s for s in steps if s["step"] in DEADLINE_STEPS and s["date"]),
                    key=lambda s: (s["date"], s["house"])):
        word = deadline_words(s["step"], cc=cc)
        house = " ({0})".format(s["house"]) if s["house"] else ""
        if s["date"] >= today:
            parts.append("{0}{1} {2}".format(word, house, s["date"]))
        elif not past or s["date"] >= past[-1]["date"]:
            parts.append("{0}{1} {2}".format(word[:-1] + "d" if word.endswith("closes") else word,
                                             house, s["date"]))
    if not parts:
        return "status not yet recorded"
    out = "; ".join(parts)
    return out[0].upper() + out[1:]


def in_window(inst, today, days=WINDOW_DAYS):
    start = (datetime.date.fromisoformat(today) - datetime.timedelta(days=days)).isoformat()
    return any(s["date"] and s["date"] >= start for s in inst["steps"])


# --- the store ---------------------------------------------------------------------

def store(conn, cc, insts, today):
    """Upsert instruments and their steps; returns the new inst_ids. Steps
    are added, never removed (a source that forgets a step does not unmake
    it); a step's detail and url are refreshed."""
    new = []
    for i in insts:
        before = conn.execute("SELECT 1 FROM sec_leg WHERE cc=? AND inst_id=?",
                              (cc, i["inst_id"])).fetchone()
        if before is None:
            new.append(i["inst_id"])
        for s in i["steps"]:
            conn.execute(
                "INSERT INTO sec_leg_steps (cc, inst_id, step, date, house, detail, url, source, "
                "first_seen) VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT(cc, inst_id, step, date, house) "
                "DO UPDATE SET detail=COALESCE(excluded.detail, sec_leg_steps.detail), "
                "url=COALESCE(excluded.url, sec_leg_steps.url)",
                (cc, i["inst_id"], s["step"], s["date"], s["house"], s["detail"], s["url"],
                 i["source"], today))
        steps = [dict(r) for r in conn.execute(
            "SELECT step, date, house, detail, url FROM sec_leg_steps WHERE cc=? AND inst_id=?",
            (cc, i["inst_id"]))]
        stage, stage_date, deadline, dl_kind, status = stage_of(steps, today, cc)
        conn.execute(
            "INSERT INTO sec_leg (cc, inst_id, title, kind, body, url, procedure, stage, stage_date, "
            "deadline, deadline_kind, status, areas, matched_terms, tier, watch_keys, refs, source, "
            "first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(cc, inst_id) DO UPDATE SET title=excluded.title, kind=excluded.kind, "
            "body=COALESCE(excluded.body, sec_leg.body), url=COALESCE(excluded.url, sec_leg.url), "
            "procedure=COALESCE(excluded.procedure, sec_leg.procedure), stage=excluded.stage, "
            "stage_date=excluded.stage_date, deadline=excluded.deadline, "
            "deadline_kind=excluded.deadline_kind, status=excluded.status, areas=excluded.areas, "
            "matched_terms=excluded.matched_terms, tier=excluded.tier, watch_keys=excluded.watch_keys, "
            "refs=excluded.refs, source=excluded.source, last_seen=excluded.last_seen",
            (cc, i["inst_id"], i["title"], i["kind"], i["body"], i["url"], i["procedure"], stage,
             stage_date, deadline, dl_kind, status, dumps(i["areas"]), dumps(i["matched_terms"]),
             i["tier"], dumps(i["watch_keys"]), dumps(i["refs"]), i["source"], today, today))
    conn.commit()
    return new


def refresh_stages(conn, cc, today):
    """Re-derive every stored instrument's stage and deadline at `today`
    (offline: a deadline that passed since the last read is no longer ahead)."""
    n = 0
    for (inst_id,) in conn.execute("SELECT inst_id FROM sec_leg WHERE cc=?", (cc,)).fetchall():
        steps = [dict(r) for r in conn.execute(
            "SELECT step, date, house, detail, url FROM sec_leg_steps WHERE cc=? AND inst_id=?",
            (cc, inst_id))]
        stage, stage_date, deadline, dl_kind, status = stage_of(steps, today, cc)
        conn.execute("UPDATE sec_leg SET stage=?, stage_date=?, deadline=?, deadline_kind=?, status=? "
                     "WHERE cc=? AND inst_id=?", (stage, stage_date, deadline, dl_kind, status, cc, inst_id))
        n += 1
    conn.commit()
    return n


def record_run(conn, cc, source, today, ok, listed, kept, note):
    # A history backfill run (PM_BACKFILL=1, 23 October 2026: Chris,
    # "backfill everyone back to 2010") is not the weekly's run: its row
    # would say the weekly's step ran. src/db.step_heartbeat, for run tables.
    if os.environ.get("PM_BACKFILL") == "1":
        return
    conn.execute(
        "INSERT INTO sec_leg_runs (cc, source, run_date, ok, listed, kept, note) VALUES "
        "(?,?,?,?,?,?,?) ON CONFLICT(cc, source, run_date) DO UPDATE SET ok=excluded.ok, "
        "listed=excluded.listed, kept=excluded.kept, note=excluded.note",
        (cc, source, today, 1 if ok else 0, listed, kept, (note or None) and str(note)[:500]))
    conn.commit()


def feed_name(cc, code):
    return "{0}-secleg-{1}".format(cc, code)


def module(cc):
    return importlib.import_module("src.secondary_leg_sources.{0}".format(cc))


def countries():
    here = os.path.join(ROOT, "src", "secondary_leg_sources")
    return tuple(sorted(f[:-3] for f in os.listdir(here)
                        if f.endswith(".py") and not f.startswith("_")))


def collect(conn, cc, client, today, log=print, mod=None, window_days=WINDOW_DAYS):
    """One country: each source read (or mirrored), on-ground instruments in
    the window stored with their steps. Returns (listed, kept, gaps)."""
    from src import db
    mod = mod or module(cc)
    total = kept_total = gaps_total = 0
    for src in mod.SOURCES:
        feed = feed_name(cc, src.code)
        started = time.monotonic()
        try:
            result = src.read(conn, client, today, log)
        except Exception as exc:                        # noqa: BLE001
            result = got([], gaps=["read failed: {0}: {1}".format(type(exc).__name__, str(exc)[:200])])
        if result.skipped:
            log("  [skip] {0}: {1}".format(feed, result.note or "not read this run"))
            continue
        for g in result.gaps:
            db.record_gap(conn, feed, g, today)
        gaps_total += len(result.gaps)
        days = max(window_days, src.window_days or 0)
        listed = [i for i in result.instruments if in_window(i, today, days)]
        ours = [dict(i, procedure=i.get("procedure") or src.procedure) for i in listed if on_ground(i)]
        new = store(conn, cc, ours, today)
        n_listed = max(len(listed), result.listed or 0)
        record_run(conn, cc, src.code, today, not result.gaps, n_listed, len(ours),
                   "; ".join(result.gaps) if result.gaps else result.note)
        for i in ours:
            _st, _sd, dl, dk, status = stage_of(i["steps"], today, cc)
            log("  [secleg] {0} {1}{2} {3}: {4} | {5}".format(
                cc, i["inst_id"], " new" if i["inst_id"] in new else "", i["areas"] or "watched",
                i["title"][:70], status))
        log("{0}: {1} in the window, {2} on our ground ({3} new){4}, {5:.0f} s.".format(
            feed, n_listed, len(ours), len(new),
            "; {0} gap(s)".format(len(result.gaps)) if result.gaps else "", time.monotonic() - started))
        total += n_listed
        kept_total += len(ours)
    refresh_stages(conn, cc, today)
    return total, kept_total, gaps_total


# --- what the renderers read ---------------------------------------------------------

# The countdown's detail words: each ends in "closes", which src/countdown
# reads as a deadline already worded (countdown._closing).
DEADLINE_WORDS = {"comment_closes": "comment period closes",
                  "scrutiny_deadline": "disallowance period closes"}
# A country whose scrutiny deadline is not a disallowance period (20 October
# 2026): Italy's is the last day for the committees' opinion on an atto del
# Governo (src/secondary_leg_sources/it.py). The EU's is a delegated act's
# objection period, and its end is COUNTED (Reg. 1182/71), never printed by
# any source: Chris, 28 October 2026, "show them labelled "counted""
# (config/decisions-eu.yaml, delegated-deadline-counted). The label sits
# inside the words, so every place that shows the deadline carries it, and
# the words still end in "closes" (src/countdown._closing).
SCRUTINY_WORDS = {"it": "opinion period closes", "eu": "objection period (counted) closes"}


def no_dash(text):
    """Editions carry no em dashes (CLAUDE.md); the Gazette's titles do."""
    return (text or "").replace("\u2014", "-").replace("\u2013", "-")


def deadline_words(step, house=None, cc=None):
    """'comment period closes', 'Senate disallowance period closes', for
    Italy 'Camera opinion period closes'."""
    words = SCRUTINY_WORDS.get(cc) if step == "scrutiny_deadline" else None
    return ("{0} ".format(house) if house else "") + (words or DEADLINE_WORDS[step])


def deadline_rows(conn, cc, start, end):
    """The countdown contract (as src/gov_docs.deadline_rows): one dict per
    deadline step in [start, end] of an instrument on our ground or watched,
    soonest first. Keys: the sec_leg row's, plus deadline_date, deadline_step,
    house and what ('comment period closes', 'Senate disallowance period closes')."""
    from src import latam
    try:
        got_rows = conn.execute(
            "SELECT l.*, s.step AS deadline_step, s.date AS deadline_date, s.house AS house "
            "FROM sec_leg_steps s JOIN sec_leg l ON l.cc = s.cc AND l.inst_id = s.inst_id "
            "WHERE s.cc = ? AND s.step IN ({0}) AND s.date >= ? AND s.date <= ? "
            "ORDER BY s.date, l.inst_id, s.house".format(",".join("?" * len(DEADLINE_STEPS))),
            (cc,) + DEADLINE_STEPS + (start, end)).fetchall()
    except Exception:                                   # noqa: BLE001 - table absent in an old store
        return []
    out = []
    for r in got_rows:
        d = dict(r)
        if not (latam.areas_of(d["areas"]) or loads(d.get("watch_keys"))):
            continue
        d["what"] = deadline_words(d["deadline_step"], d["house"], cc)
        out.append(d)
    return out


def recent_rows(conn, cc, since, until, limit=10):
    """Instruments on our ground with a step dated in (since, until], newest
    step first: the edition's 'Secondary legislation' list."""
    from src import latam
    try:
        rows = [dict(r) for r in conn.execute(
            "SELECT l.*, MAX(s.date) AS moved FROM sec_leg l JOIN sec_leg_steps s ON "
            "s.cc = l.cc AND s.inst_id = l.inst_id WHERE l.cc = ? AND s.date > ? AND s.date <= ? "
            "AND s.step NOT IN ({0}) GROUP BY l.inst_id".format(",".join("?" * len(DEADLINE_STEPS))),
            (cc, since, until) + DEADLINE_STEPS).fetchall()]
    except Exception:                                   # noqa: BLE001
        return []
    rows = [r for r in rows if latam.areas_of(r["areas"]) or loads(r.get("watch_keys"))]
    rows.sort(key=lambda r: (r["moved"] or "", r["inst_id"]), reverse=True)
    return rows[:limit]


# THE BLOCK SHOWS WHAT IS LIVE, NOT ONLY WHAT MOVED (21 October 2026, the
# parity audit's package 3). recent_rows alone gave an edition a block only in
# a week when an instrument took a dated step, so Hungary's 32 instruments and
# Italy's 7 printed a coverage line and no block, where the UK's "Secondary
# legislation" section (src/digest.render_si) lists the instruments in hand
# with their procedure and status. board_rows adds the instruments still
# live: a deadline ahead (a comment or scrutiny period still running), or a
# dated step in the last LIVE_DAYS. Each row says which; nothing is inferred,
# and the status is still read from recorded steps.
LIVE_DAYS = 92


def board_rows(conn, cc, since, until, limit=10, live_days=LIVE_DAYS):
    """Instruments on our ground for the edition's block: those that moved in
    (since, until] first (in_window True, newest step first, as recent_rows),
    then those still live at `until`: a deadline ahead, soonest first, then a
    non-deadline step in the last `live_days`, newest first. Each row carries
    'in_window', 'live' ('moved', 'deadline' or 'recent') and 'moved' (the
    date of its latest non-deadline step)."""
    from src import latam
    moved = recent_rows(conn, cc, since, until, limit=limit)
    seen = {r["inst_id"] for r in moved}
    out = [dict(r, in_window=True, live="moved") for r in moved]
    start = (datetime.date.fromisoformat(until) - datetime.timedelta(days=live_days)).isoformat()
    marks = ",".join("?" * len(DEADLINE_STEPS))
    try:
        rows = [dict(r) for r in conn.execute(
            "SELECT l.*, (SELECT MAX(s.date) FROM sec_leg_steps s WHERE s.cc = l.cc AND s.inst_id = l.inst_id "
            "AND s.step NOT IN ({0}) AND s.date <= ?) AS moved FROM sec_leg l WHERE l.cc = ?".format(marks),
            DEADLINE_STEPS + (until, cc)).fetchall()]
    except Exception:                                   # noqa: BLE001 - table absent in an old store
        rows = []
    dated, recent = [], []
    for r in rows:
        if r["inst_id"] in seen or not (latam.areas_of(r["areas"]) or loads(r.get("watch_keys"))):
            continue
        if r.get("deadline") and r["deadline"] >= until:
            dated.append(dict(r, in_window=False, live="deadline"))
        elif start <= (r.get("moved") or "") <= until:
            recent.append(dict(r, in_window=False, live="recent"))
    dated.sort(key=lambda r: (r["deadline"], r["inst_id"]))
    recent.sort(key=lambda r: (r["moved"], r["inst_id"]), reverse=True)
    return (out + dated + recent)[:limit]


def coverage_lines(conn, cc):
    """One Coverage line: each source's latest run, or the country's gap."""
    try:
        got_rows = conn.execute(
            "SELECT r.source, r.run_date, r.ok, r.listed, r.kept, r.note FROM sec_leg_runs r WHERE "
            "r.cc = ? AND r.run_date = (SELECT MAX(run_date) FROM sec_leg_runs s WHERE s.cc = r.cc "
            "AND s.source = r.source) ORDER BY r.source", (cc,)).fetchall()
    except Exception:                                   # noqa: BLE001
        got_rows = []
    if not got_rows:
        if GAPS.get(cc):
            return ["Secondary legislation: not tracked ({0}).".format(GAPS[cc])]
        return []
    names = {}
    try:
        names = {s.code: s.name for s in module(cc).SOURCES}
    except Exception:                                   # noqa: BLE001
        pass
    bits = []
    for source, run_date, ok, listed, kept, note in got_rows:
        bit = "{0}: read {1}, {2} in the window, {3} on our ground".format(
            names.get(source, source), run_date, listed or 0, kept or 0)
        if not ok:
            bit += " (gap: {0})".format((note or "partial read").rstrip("."))
        elif not kept and note and "gov docs last read" in note:
            # a mirror that kept nothing says what its readers listed (gov_docs_reads)
            bit += " ({0})".format(note[note.index("gov docs last read"):].rstrip("."))
        bits.append(bit)
    return ["Secondary legislation: " + "; ".join(bits) + "."]


# --- shared adapter helpers ----------------------------------------------------------

def norm_title(title):
    """A title for linking a draft to its made instrument within one country:
    lower case, accents and punctuation out, 'draft'/'projet de'/'Entwurf'
    words and years dropped. Exact match only (no fuzzy linking)."""
    import unicodedata
    t = unicodedata.normalize("NFD", (title or "").lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    t = re.sub(r"\b(draft|proposed|projet|projets|de|d|entwurf|referentenentwurf|eines|einer|"
               r"schema|proyecto|projeto|ontwerp|ontwerpbesluit|del|der|des|la|le|el|o|a|the|of)\b",
               " ", t)
    t = re.sub(r"\b(19|20)\d\d\b", " ", t)
    return " ".join(re.sub(r"[^a-z0-9]+", " ", t).split())


def from_gov_docs(conn, cc, today, source_code="gd", sources=None, procedure=None,
                  window_days=WINDOW_DAYS):
    """Instruments from gov_docs (src/gov_docs.py), a mirror: every
    regulation_draft (proposed; its closing_date a comment_closes DEADLINE)
    and regulation (registered: published as made) on our ground. A draft
    and a made regulation whose titles match exactly (norm_title) are one
    instrument, keyed on the draft. `sources`, if given, limits the gov_docs
    sources read (their short codes)."""
    start = (datetime.date.fromisoformat(today) - datetime.timedelta(days=window_days)).isoformat()
    try:
        rows = [dict(r) for r in conn.execute(
            "SELECT * FROM gov_docs WHERE cc = ? AND doc_type IN ('regulation', 'regulation_draft') "
            "AND (COALESCE(published, first_seen) >= ? OR closing_date >= ?)", (cc, start, today))]
    except Exception as exc:                            # noqa: BLE001
        return got([], gaps=["gov_docs unreadable: {0}".format(str(exc)[:160])])
    if sources:
        rows = [r for r in rows if r["source"] in sources]
    drafts = {}
    out = {}
    rows.sort(key=lambda r: (r["doc_type"] != "regulation_draft", r["published"] or r["first_seen"]))
    for r in rows:
        key = norm_title(r["title"])
        published = r["published"] or r["first_seen"]
        if r["doc_type"] == "regulation_draft":
            steps = [step("proposed", published, detail=r["status"], url=r["url"])]
            if r["closing_date"]:
                steps.append(step("comment_closes", r["closing_date"], url=r["url"]))
            inst = instrument(source_code, r["doc_id"], r["title"], "draft regulation", steps,
                              body=r["body"], url=r["url"], areas=r["areas"], terms=r["matched_terms"],
                              tier=r["tier"], watch_keys=loads(r["watch_keys"]), refs=[r["doc_id"]],
                              procedure=procedure)
            out[inst["inst_id"]] = inst
            if key:
                drafts.setdefault(key, inst["inst_id"])
            continue
        made = step("registered", published, detail=r["status"], url=r["url"])
        linked = drafts.get(key) if key else None
        if linked:
            inst = out[linked]
            inst["steps"] += [made, step("final", published, detail=r["doc_id"], url=r["url"])]
            inst["refs"].append(r["doc_id"])
            inst["areas"] = sorted(set(inst["areas"]) | set(int(a) for a in loads(r["areas"])))
            continue
        inst = instrument(source_code, r["doc_id"], r["title"], "regulation", [made], body=r["body"],
                          url=r["url"], areas=r["areas"], terms=r["matched_terms"], tier=r["tier"],
                          watch_keys=loads(r["watch_keys"]), refs=[r["doc_id"]], procedure=procedure)
        out[inst["inst_id"]] = inst
    n_d = sum(1 for r in rows if r["doc_type"] == "regulation_draft")
    note = "mirrored from gov_docs: {0} draft(s), {1} made".format(n_d, len(rows) - n_d)
    read = gov_docs_reads(conn, cc, sources)
    if read:
        note += "; " + read
    return got(out.values(), note=note)


def gov_docs_reads(conn, cc, sources=None):
    """What the gov docs readers this mirror depends on last read, in words
    (21 October 2026): gov_docs stores only what is on our ground, so a
    mirror that lists nothing cannot by itself tell "the gazette was read
    and nothing was ours" from "nothing was read". This says which:
    'gov docs last read 2026-10-21: jorf 474 listed, 0 on our ground; ...'."""
    try:
        rows = conn.execute(
            "SELECT r.source, r.run_date, r.ok, r.listed, r.kept FROM gov_doc_runs r WHERE r.cc = ? AND "
            "r.run_date = (SELECT MAX(run_date) FROM gov_doc_runs s WHERE s.cc = r.cc AND s.source = r.source) "
            "ORDER BY r.source", (cc,)).fetchall()
    except Exception:                                   # noqa: BLE001 - table absent in an old store
        return ""
    rows = [r for r in rows if not sources or r[0] in sources]
    if not rows:
        return "no gov docs run recorded"
    last = max(r[1] for r in rows)
    bits = ["{0} {1} listed, {2} on our ground{3}".format(src, listed or 0, kept or 0,
                                                         "" if ok else " (with gaps)")
            for src, _run, ok, listed, kept in rows]
    return "gov docs last read {0}: {1}".format(last, "; ".join(bits))


def gov_docs_source(cc, name, procedure=None, sources=None):
    """The Source for a country whose decrees come only from gov_docs."""
    def read(conn, client, today, log):
        return from_gov_docs(conn, cc, today, sources=sources, procedure=procedure)
    return Source(code="gd", name=name, read=read, procedure=procedure)


def countdown_rows(conn, cc, start, end):
    """deadline_rows as src/countdown.py Rows (kind 'deadline'), for an
    edition that renders the countdown tables itself (tools/ca_monitor.py):
    GOVT for a comment period, the House for a disallowance period."""
    from src import countdown, latam
    out = []
    for r in deadline_rows(conn, cc, start, end):
        scrutiny = r["deadline_step"] == "scrutiny_deadline"
        out.append(countdown.Row(date=r["deadline_date"], where=(r["house"] or "DEADLINE").upper()
                                 if scrutiny else "GOVT", title=no_dash(r["title"]), url=r["url"],
                                 detail=deadline_words(r["deadline_step"], cc=cc),
                                 note=one_line(r["body"]) or None, areas=latam.areas_of(r["areas"]),
                                 kind="deadline"))
    return out


def coverage_bullets(conn, cc):
    """coverage_lines as Markdown bullets, for the editions that render their
    own Coverage section (tools/au_monitor.py, ca_, ie_, us_monitor.py)."""
    try:
        return ["- **" + line.replace(": ", ":** ", 1) for line in coverage_lines(conn, cc)]
    except Exception:                                   # noqa: BLE001 - coverage never costs an edition
        return []
