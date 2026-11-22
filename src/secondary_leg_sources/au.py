"""Australia: legislative instruments and their disallowance (19 October 2026).

THE PROCEDURE. A legislative instrument is registered on the Federal Register
of Legislation, must be tabled in each House within 6 sitting days, and
either House may disallow it on a motion of which notice is given within 15
sitting days of tabling (Legislation Act 2003, ss 38-42). The Register
counts those sitting days on its own copy of the sitting calendar and
prints each House's LAST DAY; nothing is counted here.

TWO SOURCES, one adapter (code 'frl'):

  * MIRRORED: au_instruments (tools/au_schedule.py, jobs/au-weekly.sh), the
    Register's open-for-disallowance list with each House's last day and,
    for the instruments on our ground, their parliamentaryScrutiny record:
    'made', 'registered', each House's 'scrutiny_deadline' (a DEADLINE),
    and the scrutiny events (tabled -> 'laid'; a disallowance motion ->
    'motion', with the sponsor; its outcome -> 'disallowed' or
    'motion_failed'). au_instruments keeps a row after it leaves the open
    list (open=0), so the last days stand as history.
  * READ: made instruments on our ground in gov_docs (src/gov_doc_sources/
    au.py 'frl': every instrument made in the window, classified on its
    name) that au_instruments does not hold have their scrutiny record read
    from the Register's documented API (api.prod.legislation.gov.au, src/
    robots_guard.DOCUMENTED_APIS): titles('<id>')?$expand=parliamentaryScrutiny,
    at most READ_CAP a run, within the source budget. The record's own
    tabling and motion events become steps; the last days are not in it
    (the Register prints them only while an instrument is open).

NOT READ: the Senate Standing Committee for the Scrutiny of Delegated
Legislation's Delegated Legislation Monitor and its Disallowance Alert live
on www.aph.gov.au, which refuses the laptop and GitHub's runners (an Azure
WAF 403, docs/australia-scope.md); the Register's scrutiny record carries
the motions the Alert lists, so the gap is the committee's commentary, not
the motions.
"""

from __future__ import annotations

import json
import time

from src import secondary_leg as SL

CC = "au"
FRL = "https://api.prod.legislation.gov.au/v1"
SCRUTINY = FRL + "/titles('{0}')?$select=id,name&$expand=parliamentaryScrutiny"
TEXT = "https://www.legislation.gov.au/{0}/asmade"
READ_CAP = 40
PROCEDURE = ("Disallowance: tabled in each House within 6 sitting days; either House may disallow "
             "on notice given within 15 sitting days (Legislation Act 2003, ss 38-42)")
HOUSES = {"house": "House", "senate": "Senate", "HouseOfReps": "House", "Senate": "Senate"}


def event_steps(events, url):
    """Steps from the Register's scrutiny events (au_schedule.parse_scrutiny's
    compact form, or the API's own)."""
    out = []
    for e in events or []:
        kind = e.get("type") or e.get("eventType") or ""
        date = e.get("date") or (e.get("eventDate") or "")[:10]
        house = HOUSES.get(e.get("house"), e.get("house") or "")
        low = kind.lower()
        if "tabl" in low:
            out.append(SL.step("laid", date, house=house, detail=kind, url=url))
        elif "disallowancemotion" in low or "motion" in low:
            sponsor = e.get("sponsor") or e.get("disallowanceMotionSponsor")
            out.append(SL.step("motion", date, house=house,
                               detail="Notice of disallowance motion{0}".format(
                                   ", " + sponsor if sponsor else ""), url=url))
            outcome = (e.get("outcome") or e.get("motionOutcomeType") or "")
            if outcome:
                won = "disallow" in outcome.lower() and "not" not in outcome.lower()
                out.append(SL.step("disallowed" if won else "motion_failed",
                                   (e.get("expires") or e.get("disallowanceMotionExpiryDate") or date)[:10],
                                   house=house, detail=outcome, url=url))
        elif kind:
            out.append(SL.step("committee", date, house=house, detail=kind, url=url))
    return out


def from_au_instruments(row):
    url = TEXT.format(row["title_id"])
    steps = [SL.step("made", row["making_date"], url=url),
             SL.step("registered", row["registered_at"], url=url)]
    for col, house in (("last_day_house", "House"), ("last_day_senate", "Senate")):
        if row[col]:
            steps.append(SL.step("scrutiny_deadline", row[col], house=house,
                                 detail="last day for a notice of disallowance (the Register)", url=url))
    try:
        events = json.loads(row["scrutiny"] or "[]")
    except (TypeError, ValueError):
        events = []
    steps += event_steps(events, url)
    keys = [row["bill_id"]] if row["bill_id"] else []
    return SL.instrument("frl", row["title_id"], row["name"], row["collection"] or "Legislative instrument",
                         [s for s in steps if s["date"]], url=url, areas=row["areas"],
                         terms=row["matched_terms"], tier=row["tier"],
                         refs=[row["title_id"]] + SL.loads(row["enabling_acts"]) + keys,
                         procedure=PROCEDURE)


def read(conn, client, today, log):
    gaps = []
    try:
        cur = conn.execute("SELECT * FROM au_instruments")
        cols = [c[0] for c in cur.description]
        held = [dict(zip(cols, r)) for r in cur.fetchall()]
    except Exception as exc:                                # noqa: BLE001
        return SL.got([], gaps=["au_instruments unreadable: {0}".format(str(exc)[:160])])
    out = {i["inst_id"]: i for i in (from_au_instruments(r) for r in held)}
    # Made instruments on our ground that the open list does not hold.
    try:
        made = [dict(zip(("doc_id", "title", "published", "status", "url", "areas", "matched_terms",
                          "tier", "body", "watch_keys"), r)) for r in conn.execute(
            "SELECT doc_id, title, published, status, url, areas, matched_terms, tier, body, watch_keys "
            "FROM gov_docs WHERE cc='au' AND source='frl' ORDER BY published DESC")]
    except Exception:                                       # noqa: BLE001
        made = []
    extra = [m for m in made if "frl:" + m["doc_id"].split(":", 1)[-1] not in out]
    started, read_n = time.monotonic(), 0
    for m in extra:
        tid = m["doc_id"].split(":", 1)[-1]
        url = TEXT.format(tid)
        making = None
        if (m["status"] or "").startswith("Made "):
            making = SL.iso(m["status"][5:15])
        steps = [SL.step("made", making, url=url), SL.step("registered", m["published"], url=url)]
        inst = SL.instrument("frl", tid, m["title"], "Legislative instrument",
                             [s for s in steps if s["date"]], body=m["body"], url=url,
                             areas=m["areas"], terms=m["matched_terms"], tier=m["tier"],
                             watch_keys=SL.loads(m["watch_keys"]), refs=[tid], procedure=PROCEDURE)
        if SL.on_ground(inst) and client is not None and read_n < READ_CAP \
                and time.monotonic() - started < SL.SOURCE_SECONDS:
            try:
                payload = client.get_json(SCRUTINY.format(tid), "au-secleg", "scrutiny-" + tid)
                inst["steps"] += event_steps((payload or {}).get("parliamentaryScrutiny"), url)
                read_n += 1
            except Exception as exc:                        # noqa: BLE001
                gaps.append("scrutiny {0}: {1}".format(tid, str(exc)[:120]))
        out[inst["inst_id"]] = inst
    wanted = sum(1 for m in extra if SL.on_ground({"areas": SL.loads(m["areas"]),
                                                   "watch_keys": SL.loads(m["watch_keys"])}))
    note = "{0} from au_instruments, {1} made instruments from gov_docs ({2} of {3} scrutiny records " \
           "read)".format(len(held), len(extra), read_n, wanted)
    if wanted > read_n and not gaps:
        note += "; the rest wait for the next run (cap {0}, budget {1} s)".format(READ_CAP, SL.SOURCE_SECONDS)
    return SL.got(out.values(), note=note, gaps=gaps)


SOURCES = (
    SL.Source(code="frl", name="Federal Register of Legislation (disallowance list and scrutiny record)",
              url=FRL, read=read, procedure=PROCEDURE),
)
