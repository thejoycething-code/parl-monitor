"""Target lists for live bills outside Westminster: the US Congress first.

    from src import bill_targets as bt
    files = bt.us_lists(conn, chambers, today)      # {file: Markdown} for the MCP (us-targets/)

    python3 tools/bill_targets.py us --bills        # the bills that get a list
    python3 tools/bill_targets.py us --bill 119/hr/21

Chris, 24 November 2026 ("Fill these gaps for the US and wherever else they
exist and we can: targeting sheets for bills, ..."). The UK's lists
(src/mp_brief.target_lists, 22 November 2026) rank the members of the House a
live board bill is in by the weight of their openings on its issues
(persuadable) and name the members who reliably vote with us (allies to
mobilise). This draws the same list for the US Congress, with the UK's own
ranking (src/mp_brief.rank, openings, ally), from the same person records the
staff site's US profiles are drawn from (src/country_politicians.gather), so
the two cannot disagree.

WHICH BILLS. The US has no board; a bill gets a list when it is in the 119th
Congress (or later), not law, and any of:
  * a signed reading in config/us_stance.yaml (we know which side is ours);
  * the free judge scored it 3 (core to our issues) and it moved in the last
    RECENT_DAYS;
  * it is on the floor or committee schedule ahead (us_schedule).
At most MAX_BILLS, the soonest scheduled first, then the latest to move.

WHICH CHAMBER. The one the bill is in now, read from its latest action: a
House bill that passed the House (or was received in the Senate) is the
Senate's; a Senate bill that passed the Senate is the House's; otherwise the
chamber it began in. A bill whose next step is in conference or on the
President's desk gets both chambers' lists in one file.

WHAT COUNTS AS WORDS. US speeches carry no stance reading yet, but a signed
bill reading does: sponsoring or cosponsoring a bill read with us (or against
us) counts as the member's words on its issues (sponsor and cosponsor alike,
one each), so "cosponsors with us but votes against" is an opening, exactly
as the UK's "speaks with us but votes against". A withdrawn cosponsorship is
not counted.

ON THIS BILL. Sponsor, cosponsor (since when) or withdrawn, from
us_cosponsors, and the member's roll calls on the bill.

No supporters per seat (data/seat-supporters.csv is the UK's) and no drafted
asks yet (src/target_asks is the UK's). Read-only on the store; no fetch, no
AI call. Everything rests on draft readings: a lead to check, never a charge.
"""

from __future__ import annotations

import datetime
import json
import os
import re

from src import mp_brief, politicians as pol

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

MAX_BILLS = 60
RECENT_DAYS = 180
FIRST_CONGRESS = 119
SAID = "cosponsored"

# Latest actions that move a bill to the other chamber, or to both.
TO_SENATE = re.compile(r"received in the senate|passed (the )?house|on passage passed|agreed to in house|"
                       r"motion to suspend the rules and pass the bill.*agreed to", re.I)
TO_HOUSE = re.compile(r"received in the house|passed senate|passed the senate|message on senate action sent to "
                      r"the house|agreed to in senate", re.I)
BOTH = re.compile(r"conference|presented to president|to president|resolving differences", re.I)
HOUSE_TYPES = ("hr", "hres", "hjres", "hconres")


def bill_label(key):
    """'119/hr/21' -> 'H.R. 21'."""
    names = {"hr": "H.R.", "s": "S.", "hres": "H.Res.", "sres": "S.Res.", "hjres": "H.J.Res.",
             "sjres": "S.J.Res.", "hconres": "H.Con.Res.", "sconres": "S.Con.Res."}
    try:
        _c, kind, num = (key or "").split("/")
    except ValueError:
        return key or ""
    return "{0} {1}".format(names.get(kind, kind.upper()), num)


def bill_url(key):
    from src import us_profiles
    return us_profiles.bill_url(key)


def file_name(key):
    """'119/hr/21' -> 'bill-119-hr-21.md' (the MCP's get_bill_targets takes '119/hr/21' or 'H.R. 21')."""
    return "bill-{0}.md".format(re.sub(r"[^a-z0-9]+", "-", str(key).lower()).strip("-"))


def where_now(bill_type, latest_action):
    """('House',), ('Senate',) or both: the chamber(s) whose votes decide the next step."""
    act = latest_action or ""
    if BOTH.search(act):
        return ("House", "Senate")
    house_bill = bill_type in HOUSE_TYPES
    if house_bill and TO_SENATE.search(act):
        return ("Senate",)
    if not house_bill and TO_HOUSE.search(act):
        return ("House",)
    return ("House",) if house_bill else ("Senate",)


def _areas(raw):
    try:
        got = json.loads(raw) if isinstance(raw, str) else (raw or [])
    except ValueError:
        return []
    return [a for a in got if isinstance(a, int) and a not in pol.HIDDEN]


def readings(path=None):
    """{bill key: +1 / -1} from the SIGNED bill readings in config/us_stance.yaml (sponsored's sign)."""
    from src import readings5ca as r5
    out = {}
    for key, e in r5.load_stance(path or os.path.join(ROOT, "config", "us_stance.yaml"), "bills").items():
        if e.get("draft") or not e.get("signed"):
            continue
        v = e.get("sponsored") if e.get("sponsored") is not None else e.get("cosponsored")
        if isinstance(v, (int, float)) and v:
            out[key] = 1 if v > 0 else -1
    return out


def _scheduled(conn, today):
    """{bill key: (date, 'House markup')} for the next scheduled event on or after today."""
    out = {}
    t = today.isoformat()
    try:
        rows = conn.execute("SELECT bill_key, chamber, kind, COALESCE(date, week_of) FROM us_schedule "
                            "WHERE COALESCE(date, week_of) >= ? AND COALESCE(status, '') NOT IN "
                            "('removed', 'cancelled', 'postponed') ORDER BY 4", (t,)).fetchall()
    except Exception:                                       # noqa: BLE001 (no schedule table)
        return out
    for key, chamber, kind, day in rows:
        out.setdefault(key, (day, "{0} {1}".format((chamber or "").title(), kind or "event")))
    return out


def us_bills(conn, today, read=None):
    """[{bill_id, title, label, url, house(s), stage, next, next_label, areas, reading}] that get a list."""
    today = today if hasattr(today, "isoformat") else datetime.date.fromisoformat(str(today))
    read = readings() if read is None else read
    sched = _scheduled(conn, today)
    since = (today - datetime.timedelta(days=RECENT_DAYS)).isoformat()
    out = []
    for key, kind, title, areas, action, at, law, score, congress in conn.execute(
            "SELECT bill_key, bill_type, title, areas, latest_action, latest_action_at, law, triage_score, congress "
            "FROM us_bills WHERE congress >= ?", (FIRST_CONGRESS,)):
        if law:
            continue
        a = _areas(areas)
        if not a:
            continue
        why = ("reading" if key in read else "scheduled" if key in sched
               else "core" if score == 3 and (at or "") >= since else None)
        if not why:
            continue
        nxt = sched.get(key)
        out.append({"bill_id": key, "title": title or key, "label": bill_label(key), "url": bill_url(key),
                    "houses": where_now(kind, action), "stage": (action or "").strip(), "at": (at or "")[:10],
                    "next": nxt[0] if nxt else "", "next_label": nxt[1] if nxt else "", "areas": a,
                    "reading": read.get(key), "why": why})
    out.sort(key=lambda b: (0 if b["next"] else 1, b["next"] or "", "" if b["next"] else _neg(b["at"]), b["bill_id"]))
    return out[:MAX_BILLS]


def _neg(day):
    """A sort key that puts the latest date first."""
    return "".join(chr(255 - ord(c)) for c in (day or ""))


def us_words(conn, read):
    """{bioguide: {area: [(date, stance, item)]}} from sponsoring or cosponsoring a bill with a signed
    reading: the member's own act for or against us on its issues."""
    if not read:
        return {}
    areas_of, title_of, sponsor_of = {}, {}, {}
    marks = ",".join("?" * len(read))
    for key, title, areas, sponsor, introduced in conn.execute(
            "SELECT bill_key, title, areas, sponsor, introduced FROM us_bills WHERE bill_key IN ({0})".format(marks),
            list(read)):
        areas_of[key], title_of[key] = _areas(areas), title or key
        if sponsor:
            sponsor_of[key] = (sponsor, (introduced or "")[:10])
    acts = [(who, key, day, "Sponsored") for key, (who, day) in sponsor_of.items()]
    acts += [(who, key, (at or "")[:10], "Cosponsored") for key, who, at in conn.execute(
        "SELECT bill_key, bioguide, sponsored_at FROM us_cosponsors WHERE withdrawn_at IS NULL "
        "AND bill_key IN ({0})".format(marks), list(read))]
    out = {}
    for who, key, day, verb in acts:
        stance = read[key]
        item = {"date": day, "kind": "bill", "ref": bill_url(key), "stance": stance,
                "line": "{0} {1} · {2}".format(verb, bill_label(key), title_of.get(key, ""))}
        try:
            d = datetime.date.fromisoformat(day)
        except ValueError:
            d = datetime.date(1900, 1, 1)
        for a in areas_of.get(key) or []:
            out.setdefault(who, {}).setdefault(a, []).append((d, stance, item))
    for by_area in out.values():
        for items in by_area.values():
            items.sort(key=lambda x: x[0], reverse=True)
    return out


def on_bill(conn, key):
    """{bioguide: 'Sponsor' / 'Cosponsor since 2025-01-03' / 'Withdrew cosponsorship 2025-04-01'}."""
    out = {}
    row = conn.execute("SELECT sponsor FROM us_bills WHERE bill_key = ?", (key,)).fetchone()
    if row and row[0]:
        out[row[0]] = "Sponsor"
    for who, at, withdrawn in conn.execute(
            "SELECT bioguide, sponsored_at, withdrawn_at FROM us_cosponsors WHERE bill_key = ?", (key,)):
        out[who] = ("Withdrew cosponsorship {0}".format(withdrawn[:10]) if withdrawn
                    else "Cosponsor since {0}".format((at or "")[:10] or "date not recorded"))
    return out


def votes_on(person, label, congress=None):
    """['Yea (2025-01-14, with us)'] for the member's roll calls on this bill: its label, in its
    Congress (H.R. 7 of the 115th is another bill)."""
    from src import us_store
    want = re.compile(r"^{0}\b".format(re.escape(label)))
    out = []
    for v in person.get("votes") or []:
        if congress and v.get("d") and us_store.congress_on(v["d"]) != congress:
            continue
        if want.match(v.get("bill") or ""):
            out.append("{0} ({1}{2})".format(v.get("word") or "?", v.get("d"),
                                             {"good": ", with us", "bad": ", against us"}.get(v.get("v"), "")))
    return out


def _congress(key):
    try:
        return int(str(key).split("/")[0])
    except ValueError:
        return None


def attach_words(chambers, words):
    for ch in chambers:
        for p in ch.get("people") or []:
            p["words"] = words.get(str(p.get("key")), {})


def _cell(text):
    return re.sub(r"\s+", " ", str(text or "")).replace("|", "/").strip()


def _clip(text, n):
    text = _cell(text)
    return text if len(text) <= n else text[:n - 1].rstrip() + "…"


def _side(reading):
    return {1: "with us (signed reading)", -1: "against us (signed reading)"}.get(reading, "no signed reading")


def targets(bill, by_house, today, sponsors):
    """One US bill's target list, as Markdown. `by_house`: {'House': people, 'Senate': people}."""
    today = today if hasattr(today, "isoformat") else datetime.date.fromisoformat(str(today))
    names = ", ".join(mp_brief._area(a) for a in bill["areas"])
    out = ["# Targets: {0} {1}".format(bill["label"], _clip(bill["title"], 160)), "",
           "{0}. Latest action ({1}): {2}{3}. Our issues on it: {4}. The bill is {5}. [Congress.gov]({6})".format(
               " and ".join(bill["houses"]), bill["at"] or "date not recorded", _clip(bill["stage"], 200).rstrip(".") or "none recorded",
               "; next: {0} {1}".format(bill["next_label"], bill["next"]) if bill["next"] else "",
               names, _side(bill.get("reading")), bill["url"]),
           "", mp_brief.DRAFT.format(today.isoformat()), ""]
    for house in bill["houses"]:
        people = [p for p in by_house.get(house) or [] if p.get("sitting", True)]
        if not people:
            continue
        persuadable, allies = mp_brief.rank(bill, people, today, said=SAID)
        out += ["## Persuadable in the {0} ({1})".format(house, len(persuadable)), "",
                "Ranked by the weight of their openings on these issues. Record: roll calls with us / against us "
                "on them. Cosponsoring a bill with a signed reading counts as their words.", ""]
        if persuadable:
            out += ["| # | Member | Party | State or district | Record | On this bill | Why |",
                    "|---|---|---|---|---|---|---|"]
            for i, (_score, p, ops, w, b) in enumerate(persuadable[:mp_brief.MAX_TARGETS], 1):
                here = [sponsors[p["key"]]] if p.get("key") in sponsors else []
                out.append("| {0} | {1} | {2} | {3} | {4} / {5} | {6} | {7} |".format(
                    i, _cell(p.get("name")), _cell(p.get("party")), _cell(p.get("seat")), w, b,
                    _cell("; ".join(here + votes_on(p, bill["label"], _congress(bill["bill_id"]))[:2])),
                    _cell(" ".join(s for _w, _k, s in ops[:2]))))
            if len(persuadable) > mp_brief.MAX_TARGETS:
                out += ["", "And {0} more with a weaker case.".format(len(persuadable) - mp_brief.MAX_TARGETS)]
        else:
            out.append("None on the record.")
        out += ["", "## Allies to mobilise in the {0} ({1})".format(house, len(allies)), "",
                "Vote with us on these issues at least four times in five, and have cosponsored nothing against "
                "us: ask them to speak, cosponsor or whip.", ""]
        if allies:
            out += ["| Member | Party | State or district | Record | On this bill |", "|---|---|---|---|---|"]
            for _k, p, w, b in allies[:mp_brief.MAX_ALLIES]:
                here = [sponsors[p["key"]]] if p.get("key") in sponsors else []
                out.append("| {0} | {1} | {2} | {3} / {4} | {5} |".format(
                    _cell(p.get("name")), _cell(p.get("party")), _cell(p.get("seat")), w, b,
                    _cell("; ".join(here + votes_on(p, bill["label"], _congress(bill["bill_id"]))[:2]))))
            if len(allies) > mp_brief.MAX_ALLIES:
                out += ["", "And {0} more.".format(len(allies) - mp_brief.MAX_ALLIES)]
        else:
            out.append("None on the record.")
        out.append("")
    return "\n".join(out).rstrip() + "\n"


def us_lists(conn, chambers, today, read=None):
    """{file: Markdown} for every US bill that gets a list, plus list.md naming them.
    `chambers`: src/country_politicians.gather(conn, 'us', ...)."""
    read = readings() if read is None else read
    attach_words(chambers, us_words(conn, read))
    by_house = {}
    for ch in chambers:
        house = "Senate" if ch.get("slug") == "senators" else "House"
        by_house.setdefault(house, []).extend(ch.get("people") or [])
    out, rows = {}, []
    for bill in us_bills(conn, today, read):
        out[file_name(bill["bill_id"])] = targets(bill, by_house, today, on_bill(conn, bill["bill_id"]))
        rows.append("| {0} | {1} | {2} | {3} | {4} |".format(
            bill["bill_id"], bill["label"], _clip(bill["title"], 90), " and ".join(bill["houses"]),
            bill["next"] or bill["at"]))
    out["list.md"] = "\n".join([
        "# US bills with a target list", "",
        "Bills in the 119th Congress, not law, on our issues: signed readings, scheduled bills, and bills the "
        "judge found core to our issues that moved in the last {0} days.".format(RECENT_DAYS), "",
        "| Bill id | Bill | Title | Chamber now | Next or last moved |", "|---|---|---|---|---|"] + rows) + "\n"
    return out
