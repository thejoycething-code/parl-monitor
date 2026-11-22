"""The US Congress's own parts of a Politician Profile (src/country_politicians.py).

Chris, 18 November 2026: "build the politician profile pages for the US".
The US profiles had the UK design's votes since 9 November, but not the
record the older US vote page shows beside them. This adds, from the store
alone:

  bills     the bills on our ground a member sponsored or cosponsored
            (us_bills, us_cosponsors), newest first, and a withdrawn
            cosponsorship as the public reversal it is;
  speeches  their floor speeches on our ground in the Congressional Record
            (us_record_speeches), one line and a link each, never the text;
  service   every spell in the House and the Senate and each party, from
            congress-legislators (src/member_service.py, ms_periods), for the
            Biography tab's "In Congress" panel and the Timeline's elections.

NEVER A RAW KEYWORD HIT (CLAUDE.md). A bill or a speech is shown only once
the judge has scored it 2 or 3 (tools/us_triage.py; the free session judge
on the Mini), or, for a bill, once a human has read it in
config/us_stance.yaml. A keyword match the judge has not reached yet is left
off, so the profiles fill in as the judge works through the backfill
(10,000 bills of the 111th to 117th Congresses were unscored on 18 November
2026). Speeches and bills show activity, never direction: nothing here
places a member (tools/us_5ca.py does that, under Chris's rules).

    events(conn, bill_keys=()) -> {"bill": {bioguide: rows}, "debate": {...}}
    history(conn, today)       -> {bioguide: {"served": [...], "parties": [...]}}

rows are (ISO date, line, url), the shape src/politicians.py draws. Read-only
on the store. No fetch, no AI call.
"""

from __future__ import annotations

import json

from src import us_profiles

# The judge's 2 and 3 are squarely ours; 1 is "tangential, background only"
# (the AI-data bills, memorial tributes that mention a term in passing) and 0
# "not ours"; None is "not judged yet".
MIN_SCORE = 2
SMALL = {"a", "an", "and", "as", "at", "by", "for", "from", "in", "of", "on", "or", "the", "to", "with", "v", "v."}
CHAMBER = {"house": "House", "senate": "Senate"}
SECTION = {"house": "House floor", "senate": "Senate floor", "extensions": "Extensions of Remarks"}


def _ours(areas, score, read=False):
    try:
        got = json.loads(areas or "[]")
    except ValueError:
        got = []
    return bool(got) and (read or (score is not None and score >= MIN_SCORE))


def _unshout(text):
    """The Record's capitals in title case: 'HYDE AMENDMENT'S 50TH
    ANNIVERSARY' -> "Hyde Amendment's 50th Anniversary"."""
    if not text or any(c.islower() for c in text):
        return text
    words = text.lower().split(" ")
    return " ".join(w if (i and w in SMALL) or w[:1].isdigit() else w[:1].upper() + w[1:]
                    for i, w in enumerate(words))


def _title(text, n=160):
    text = _unshout(" ".join((text or "").split()))
    return text if len(text) <= n else text[:n - 1].rsplit(" ", 1)[0] + "…"


def events(conn, bill_keys=()):
    """{"bill": {bioguide: [(date, line, url)]}, "debate": {...}}, newest first."""
    read = set(bill_keys or ())
    bills = {}
    for key, title, sponsor, introduced, areas, score in conn.execute(
            "SELECT bill_key, title, sponsor, introduced, areas, triage_score FROM us_bills "
            "WHERE areas IS NOT NULL AND areas NOT IN ('', '[]')"):
        if _ours(areas, score, key in read):
            bills[key] = (us_profiles.bill_label(key), _title(title), us_profiles.bill_url(key), sponsor, introduced)
    out_b = {}
    for key, (label, title, url, sponsor, introduced) in bills.items():
        if sponsor:
            out_b.setdefault(sponsor, []).append(((introduced or "")[:10], "Sponsored {0} · {1}".format(label, title), url))
    for key, who, at, withdrawn in conn.execute(
            "SELECT bill_key, bioguide, sponsored_at, withdrawn_at FROM us_cosponsors"):
        b = bills.get(key)
        if b is None or not who:
            continue
        if withdrawn:
            line = "Withdrew cosponsorship of {0} · {1} (cosponsored {2})".format(b[0], b[1], (at or "")[:10] or "date not recorded")
            out_b.setdefault(who, []).append((withdrawn[:10], line, b[2]))
        else:
            out_b.setdefault(who, []).append(((at or "")[:10], "Cosponsored {0} · {1}".format(b[0], b[1]), b[2]))
    out_s = {}
    for who, date, title, url, areas, score, section, chamber in conn.execute(
            "SELECT bioguide, date, title, url, areas, triage_score, section, chamber FROM us_record_speeches "
            "WHERE bioguide IS NOT NULL ORDER BY date DESC, speech_key"):
        if not _ours(areas, score):
            continue
        where = SECTION.get(section) or CHAMBER.get(chamber) or ""
        out_s.setdefault(who, []).append(((date or "")[:10], "Spoke in: {0}{1}".format(
            _title(title, 140) or "a debate", " ({0})".format(where) if where else ""), url))
    for got in (out_b, out_s):
        for rows in got.values():
            rows.sort(key=lambda r: r[0], reverse=True)
    return {"bill": out_b, "debate": out_s}


def history(conn, today):
    """{bioguide: {"served": [(start, end or None, seat)], "parties": [(party, start, end or None)]}}
    from congress-legislators' terms; an end after today is still open ("now")."""
    from src import member_service as ms
    from src.older_vote_pages import STATES
    try:
        svc = ms.load(conn, "us")
    except Exception:                                       # noqa: BLE001
        svc = None
    if not svc:
        return {}
    t = today.isoformat() if hasattr(today, "isoformat") else str(today)

    def until(end):
        return None if not end or end >= t else end
    out = {}
    for key, s in svc["by_key"].items():
        served = []
        for chamber, start, end, periods in ms.runs(s.periods):
            seat = (periods[-1].get("seat") or "") if periods else ""
            state, _, district = seat.partition("-")
            where = STATES.get(state, state)
            if district and district != "AL":
                where += ", district {0}".format(district.lstrip("0") or district)
            elif district == "AL":
                where += ", at large"
            served.append((start, until(end), "{0} · {1}".format(CHAMBER.get(chamber, chamber or "Congress"), where).strip(" ·")))
        parties = []
        for p in sorted(s.spells, key=lambda p: p.get("start") or ""):
            if p.get("kind") != "party" or not p.get("party"):
                continue
            if parties and parties[-1][0] == p["party"]:
                parties[-1][2] = until(p.get("end"))
                continue
            parties.append([p["party"], p.get("start"), until(p.get("end"))])
        if served or parties:
            out[key] = {"served": served, "parties": [tuple(x) for x in parties]}
    return out
