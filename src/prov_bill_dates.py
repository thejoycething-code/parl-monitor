"""The days Ontario's bills were read, from the decisions we already hold.

Ontario's bill pages give a status and no dates, and its site refuses the
pages that would. But each day's Votes and Proceedings is stored decision by
decision: "read the first time", "Carried." on second reading, a recorded vote
on third. On 15 December 2026 none of 1,847 Ontario bills had a date and 1,813
had at least one such decision. Nothing is fetched.

Only a reading that was AGREED is a date. Where a reading carried on more than
one day (a vote of the debate stored at the same stage), the last is taken:
once a bill has passed a reading the House does not put it again. A vote to
adjourn the debate, to put the question, or to amend is not the reading.
"""

from __future__ import annotations

import json
import re

from src import prov_named_bill
from src.ingest.prov_ter_bills import consistent

READINGS = ("First Reading", "Second Reading", "Third Reading")
_AGREED = re.compile(r"^(?:carried|read the (?:first|second|third) time)", re.I)
_NOT_THE_READING = re.compile(r"\badjourn|\bquestion be now put|\bbe amended\b|\bon the amendment\b|\bamendment to\b|"
                              r"\bbe discharged\b|\bclosure\b|\btime allocation\b|\ballocation of time\b|\breferred back\b", re.I)


def from_decisions(conn, prov="on", log=print):
    """Write each bill's reading dates from its stored decisions. Returns the
    bills whose dates changed. latest_stage is left as the bill's page gives
    it: these dates say what passed, not where the bill stands now."""
    days = {}
    for key, stage, date, kind, result, question, vote_on in conn.execute(
            "SELECT bill_key, stage, date, kind, result, question, vote_on FROM prov_divisions "
            "WHERE prov=? AND bill_key IS NOT NULL AND date IS NOT NULL", (prov,)):
        if stage not in READINGS or not _AGREED.match(result or ""):
            continue
        # 2010 to 2012 keep the item before in the question: the vote's own
        # sentence, where it names the reading, settles it.
        if kind == "recorded" and not prov_named_bill.ontario(question) and (
                vote_on == "amendment" or _NOT_THE_READING.search(question or "")):
            continue
        seen = days.setdefault(key, {})
        # the first reading is the earliest; the others the last time carried
        if stage not in seen or (date < seen[stage] if stage == READINGS[0] else date > seen[stage]):
            seen[stage] = date
    changed = odd = 0
    for key, stored in conn.execute("SELECT bill_key, stages FROM prov_bills WHERE prov=?", (prov,)).fetchall():
        found = days.get(key)
        if not found:
            continue
        stages, dropped = consistent([{"stage": s, "date": found[s], "status": "passed"} for s in READINGS if s in found])
        odd += bool(dropped)
        text = json.dumps(stages)
        if not stages or text == stored:
            continue
        conn.execute("UPDATE prov_bills SET stages=? WHERE bill_key=?", (text, key))
        changed += 1
    log("  {0} bills: reading dates written for {1} from our own stored decisions; {2} with dates that "
        "contradict each other, those left out".format(prov, changed, odd))
    return changed
