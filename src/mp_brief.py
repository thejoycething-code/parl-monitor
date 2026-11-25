"""One-page briefings on a member, and target lists for the live bills on the board.

    from src import mp_brief
    mp_brief.attach(conn, chambers)                 # after politicians.gather
    text = mp_brief.brief(person, chamber, today)   # one member, one page
    text = mp_brief.targets(bill, people, today)    # one live bill

    python3 tools/mp_brief.py "Danny Kruger"        # on the laptop
    python3 tools/mp_brief.py --bill 4157           # a target list

Chris, 22 November 2026 ("Build 1, 2 ..."). The profiles hold everything; a
campaigner about to meet or ring a member needs one page, and a campaign
needs to know whom to work on. Both are read from the SAME person records the
staff site's profiles and the MCP's are drawn from (src/politicians.gather),
so none of them can disagree.

THE BRIEFING: who they are; a line on where they stand; their record per
issue (votes with and against us, and what they have said or posted with and
against us); the openings (below); their latest votes on our ground; their
own words; recent posts on our issues; said versus voted, checked records
first; their paid ads. Capped to read on one page.

OPENINGS, the reasons a member may be worth working on, from the record
alone, no AI and no guessing:

  mixed       a mixed voting record on the issue (some with us, some against;
              full weight when the smaller side is at least a quarter)
  said-with   speaks or posts with us on the issue but votes mostly against
  said-against  speaks or posts against us but votes mostly with us
  rebel       has voted against their party's majority on our ground
  contradiction  a said-versus-voted record (stronger once checked)
  engaged     has spoken, asked or posted on the issue with no vote recorded
  recent      posted on the issue in the last 90 days

THE TARGET LIST for a live board bill: the members of the House the bill is
in now, ranked by the weight of their openings on the bill's issues
(persuadable), and the members who reliably vote with us on them (allies to
mobilise: to speak, table or sign). Members with neither are left out.

Everything here rests on draft readings: a lead to check, never a charge.
Nothing is fetched, nothing is scored by a model, nothing is published.
"""

from __future__ import annotations

import datetime
import os
import re

from src import politicians as pol

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

MAX_ISSUES = 6
MAX_VOTES = 6
MAX_WORDS = 4
MAX_POSTS = 4
MAX_RECORDS = 3
MAX_TARGETS = 50
MAX_ALLIES = 200
RECENT_DAYS = 90
DRAFT = ("_Drawn from the Parliamentary Monitor's store on {0}. Stances and AUTOMATIC verdicts are draft "
         "readings: a lead to check against the linked record, never a charge to repeat._")

WEIGHTS = {"mixed": 3, "mixed-lopsided": 1, "said-with": 3, "contradiction-checked": 3, "rebel": 2,
           "said-against": 1, "contradiction": 1, "engaged": 1, "recent": 1}
# A record is "mixed" for full weight when the minority side holds at least
# this share of the votes: 8 with us and 1 against is a near ally, not a swing.
BALANCED = 0.25


def _clip(text, n):
    t = " ".join(str(text or "").split())
    return t if len(t) <= n else t[:n - 1].rsplit(" ", 1)[0] + "..."


def _area(a):
    from src import debate_packs
    return debate_packs.short_area(pol._area_name(a))


# ------------------------------------------------------------------ the record

def attach(conn, chambers):
    """Give each Westminster member p["words"]: {area: [(date, stance, item)]}
    newest first, from speeches, questions, motions and posts (src/on_record.evidence)."""
    from src import on_record
    try:
        words, _votes = on_record.evidence(conn)
    except Exception as exc:                                # noqa: BLE001
        print("  [gap] mp-brief: words not read ({0})".format(exc))
        words = {}
    by_member = {}
    for (mid, area), items in words.items():
        by_member.setdefault(str(mid), {})[area] = sorted(items, key=lambda x: x[0], reverse=True)
    seats = seat_supporters()
    try:
        from src import stance
        campaigned = {str(m) for m in stance.campaign_targets(conn)}
    except Exception:                                       # noqa: BLE001
        campaigned = set()
    for ch in chambers:
        for p in ch.get("people") or []:
            p["words"] = by_member.get(str(p.get("key")), {})
            p["supporters"] = seats.get(_seat_key(p.get("seat"))) if p.get("seat") else None
            p["campaigned"] = str(p.get("key")) in campaigned


def _seat_key(seat):
    import importlib.util
    global _PM
    if _PM is None:
        spec = importlib.util.spec_from_file_location("pressure_map", os.path.join(ROOT, "tools", "pressure_map.py"))
        _PM = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_PM)
    return _PM.norm_seat(seat)


def seat_supporters(path=None):
    """{normalised seat: CitizenGO supporters} from data/seat-supporters.csv (tools/pressure_map.py)."""
    _seat_key("")
    return _PM.supporters(path) if path else _PM.supporters()


_PM = None


def record(person, areas=None):
    """{area: {"with": n, "against": n, "said_with": n, "said_against": n,
    "last_said": date or None, "last_post": date or None}} from the votes and words."""
    out = {}

    def slot(a):
        return out.setdefault(a, {"with": 0, "against": 0, "said_with": 0, "said_against": 0,
                                  "last_said": None, "last_post": None})
    for v in person.get("votes") or []:
        if v.get("v") not in ("good", "bad"):
            continue
        for a in v.get("a") or []:
            if a in pol.HIDDEN or (areas and a not in areas):
                continue
            slot(a)["with" if v["v"] == "good" else "against"] += 1
    for a, items in (person.get("words") or {}).items():
        if a in pol.HIDDEN or (areas and a not in areas):
            continue
        s = slot(a)
        for d, st, item in items:
            s["said_with" if st > 0 else "said_against"] += 1
            day = d.isoformat() if hasattr(d, "isoformat") else str(d)
            s["last_said"] = max(s["last_said"] or "", day)
            if item.get("kind") == "post":
                s["last_post"] = max(s["last_post"] or "", day)
    return out


def openings(person, areas=None, today=None, weights=None, said="spoken or posted"):
    """[(weight, kind, sentence)], strongest first: why this member may be worth working on.
    `weights`: learned weights by kind (src/target_outcomes.learned_weights), else WEIGHTS.
    `said`: what the member's words are, in the chamber's terms (the US: cosponsored)."""
    W = dict(WEIGHTS, **(weights or {}))
    today = today or datetime.date.today()
    recent = (today - datetime.timedelta(days=RECENT_DAYS)).isoformat()
    out = []
    for a, r in record(person, areas).items():
        name, n = _area(a), r["with"] + r["against"]
        if r["with"] and r["against"]:
            kind = "mixed" if min(r["with"], r["against"]) / n >= BALANCED else "mixed-lopsided"
            out.append((W[kind], "mixed", "Mixed record on {0}: {1} vote(s) with us, {2} against.".format(
                name, r["with"], r["against"])))
        if r["said_with"] > r["said_against"] and n and r["against"] > r["with"]:
            out.append((W["said-with"], "said-with",
                        "Has {0} with us on {1} ({2} time(s)) but votes mostly against ({3} of {4}).".format(
                            said, name, r["said_with"], r["against"], n)))
        elif r["said_against"] > r["said_with"] and n and r["with"] > r["against"]:
            out.append((W["said-against"], "said-against",
                        "Has {0} against us on {1} but votes mostly with us ({2} of {3}).".format(
                            said, name, r["with"], n)))
        if not n and (r["said_with"] or r["said_against"]):
            out.append((W["engaged"], "engaged", "Has {0} on {1} ({2} time(s), {3} with "
                        "us) with no vote on it recorded.".format(
                            "spoken, asked or posted" if said == "spoken or posted" else said, name, r["said_with"] + r["said_against"],
                                                                 r["said_with"])))
        if r["last_post"] and r["last_post"] >= recent:
            out.append((W["recent"], "recent", "Posted on {0} on {1}.".format(name, r["last_post"])))
    rebels = [v for v in person.get("votes") or [] if v.get("reb")
              and (not areas or set(v.get("a") or []) & set(areas))]
    if rebels:
        last = rebels[0]
        out.append((W["rebel"], "rebel", "Has voted against their party's majority on {0} {1} {2}, most "
                    "recently on the {3} ({4}).".format("these issues" if areas else "our ground", len(rebels),
                                                       "time" if len(rebels) == 1 else "times",
                                                       _clip(last.get("bill"), 100) or "a division", last.get("d"))))
    for r in person.get("on_record") or []:
        if areas and r.get("area") not in areas:
            continue
        kind = "contradiction-checked" if r.get("checked") else "contradiction"
        out.append((W[kind], kind, "{0} on {1} ({2} then {3}){4}.".format(
            r["label"], r.get("area_name") or _area(r.get("area")), r["word"]["date"], r["vote"]["date"],
            ", confirmed on a second reading" if r.get("checked") else ", not yet checked")))
    out.sort(key=lambda x: -x[0])
    return out


def ally(person, areas=None):
    """True when the member votes with us on these issues: at least two votes
    and at least four in five with us, and nothing they said runs against us."""
    rec = record(person, areas)
    w = sum(r["with"] for r in rec.values())
    b = sum(r["against"] for r in rec.values())
    said_against = sum(r["said_against"] for r in rec.values())
    return w + b >= 2 and w >= 4 * b and not said_against


# ------------------------------------------------------------------ the briefing

def _in_one_line(person):
    rec = record(person)
    parts = []
    for a, r in sorted(rec.items(), key=lambda kv: -(kv[1]["with"] + kv[1]["against"]))[:3]:
        n = r["with"] + r["against"]
        if not n:
            continue
        share = r["with"] / n
        lean = ("with us" if share >= .8 else "mostly with us" if share >= .6 else "mixed" if share > .4
                else "mostly against us" if share > .2 else "against us")
        parts.append("{0} on {1} ({2} of {3} votes with us)".format(lean, _area(a), r["with"], n))
    if not parts:
        said = sum(r["said_with"] + r["said_against"] for r in rec.values())
        return ("No vote on our ground recorded; {0} recorded word(s) on our issues.".format(said) if said
                else "Nothing on our ground recorded yet.")
    line = "; ".join(parts)
    return line[0].upper() + line[1:] + "."


def brief(person, chamber, today):
    """One member's one-page briefing, as Markdown."""
    p, today = person, today if hasattr(today, "isoformat") else datetime.date.fromisoformat(str(today))
    who = [x for x in (chamber.get("title") or chamber.get("label"), p.get("party"), p.get("seat")) if x]
    out = ["# {0}".format(p.get("name") or "?"), "", "_One-page briefing._ " + ", ".join(who) + "."]
    if p.get("chips"):
        out.append("5CA: " + "; ".join("{0} {1}".format(a, c) for a, c in p["chips"]) + " (draft).")
    if p.get("supporters") is not None:
        out.append("CitizenGO supporters in their seat: {0}.".format(_sup(p)))
    if p.get("campaigned"):
        out.append("Named in one of our campaigns.")
    out += ["", DRAFT.format(today.isoformat()), "", "## In one line", "", _in_one_line(p), ""]

    rec = record(p)
    if rec:
        out += ["## Where they stand", "", "| Issue | Votes with us | Votes against | Said with us | Said against |",
                "|---|---|---|---|---|"]
        for a, r in sorted(rec.items(), key=lambda kv: -sum(kv[1][k] for k in ("with", "against", "said_with",
                                                                                 "said_against")))[:MAX_ISSUES]:
            out.append("| {0} | {1} | {2} | {3} | {4} |".format(_area(a), r["with"], r["against"], r["said_with"],
                                                                r["said_against"]))
        out.append("")

    ops = openings(p, today=today)
    out += ["## Openings", ""]
    out += ["- " + s for _w, _k, s in ops[:6]] or ["- None on the record: a consistent voter on our issues, "
                                                   "or not yet active on them."]
    out.append("")

    votes = [v for v in p.get("votes") or [] if v.get("v") in ("good", "bad")][:MAX_VOTES]
    if votes:
        out += ["## Latest votes on our ground", ""]
        for v in votes:
            out.append("- {0}: {1}, {2}: {3}, {4}{5}{6}".format(
                v.get("d"), v.get("bill") or "division", v.get("stage") or "", v.get("word") or "",
                "with us" if v["v"] == "good" else "against us", " (AUTOMATIC)" if v.get("auto") else "",
                "; against their party's majority" if v.get("reb") else "") + (" ({0})".format(v["u"]) if v.get("u")
                                                                                else ""))
        out.append("")

    said = [(d, st, item) for items in (p.get("words") or {}).values() for d, st, item in items
            if item.get("kind") != "post"]
    said = sorted({item["ref"]: (d, st, item) for d, st, item in said}.values(), key=lambda x: x[0], reverse=True)
    quotes = p.get("said") or []
    if said or quotes:
        out += ["## In their own words", ""]
        for q in quotes[:2]:
            text, d, topic = (list(q) + [None, None, None])[:3]
            out.append('- {0}, {1}: "{2}"'.format(d, topic, _clip(text, 300)))
        for d, st, item in said[:MAX_WORDS]:
            out.append("- {0}, {1} ({2}): {3}".format(item["date"], pol_label(item), "with us" if st > 0
                                                       else "against us", _clip(item["line"], 200)))
        out.append("")

    posts = sorted({item["ref"]: (d, st, item) for items in (p.get("words") or {}).values()
                    for d, st, item in items if item.get("kind") == "post"}.values(),
                   key=lambda x: x[0], reverse=True)
    if posts:
        out += ["## Recent posts on our issues", ""]
        for d, st, item in posts[:MAX_POSTS]:
            out.append('- {0}, {1} ({2}): "{3}" ({4})'.format(item["date"], item.get("platform") or "post",
                                                             "with us" if st > 0 else "against us",
                                                             _clip(item["line"], 220), item["ref"]))
        out.append("")

    recs = sorted(p.get("on_record") or [], key=lambda r: not r.get("checked"))[:MAX_RECORDS]
    if recs:
        from src import on_record
        out += ["## Said versus voted", "", "_" + on_record.COVERAGE_NOTE + "_", ""] + on_record.lines(recs) + [""]

    if p.get("ads"):
        from src import on_record
        out += ["## Paid political ads", ""] + on_record.ad_lines(p["ads"]) + [""]

    out += ["## More", "", "The full record: the MCP's get_member, or the member's page on the staff site."]
    return "\n".join(out).rstrip() + "\n"


def pol_label(item):
    from src import on_record
    return on_record.word_label(item)


# ------------------------------------------------------------------ target lists

HOUSE_SLUG = {"commons": "mps", "lords": "peers"}
EXTENT_FILE = os.path.join(ROOT, "config", "bill-extent.yaml")
NATIONS = ("England and Wales", "Great Britain", "United Kingdom", "Northern Ireland", "Scotland", "England", "Wales")


def abstains(person):
    """Sinn Féin MPs don't take their seats at Westminster: no ask can move a vote they never cast."""
    return (person.get("party") or "").startswith("Sinn F")


def bill_extent(bill_id, title, path=EXTENT_FILE):
    """Where the bill would apply: the hand file first, then a title that names it; None when unknown."""
    try:
        import yaml
        with open(path, encoding="utf-8") as fh:
            got = ((yaml.safe_load(fh) or {}).get("extent") or {}).get(int(bill_id))
        if got:
            return str(got)
    except (OSError, ValueError, TypeError):
        pass
    m = re.search(r"\((" + "|".join(NATIONS) + r")\)", title or "")
    return m.group(1) if m else None


def extent_note(extent):
    """The line the list and the asks carry, so no ask tells a member the law reaches voters it does not."""
    if not extent:
        return "Extent not recorded (config/bill-extent.yaml)."
    if extent == "United Kingdom":
        return "Extends to the whole United Kingdom."
    return ("Extends to {0} only. Members for seats outside it still vote on it, but it would not change the law "
            "for their constituents: an ask to them must not say it would.".format(extent))


def bill_areas(raw):
    """'6,9' or '[6, 9]' -> [6, 9], without the hidden areas."""
    got = [int(x) for x in re.findall(r"\d+", str(raw or ""))]
    return [a for a in got if a not in pol.HIDDEN]


def live_bills(conn):
    """[{bill_id, title, house, stage, next, areas}] for the board's live bills with issues we score."""
    out = []
    for bid, title, house, stage, nxt, areas in conn.execute(
            "SELECT bill_id, title, house, stage, next_key_date, areas FROM bills_board WHERE status = 'live' "
            "ORDER BY bill_id"):
        a = bill_areas(areas)
        if a and (house or "").lower() in HOUSE_SLUG:
            out.append({"bill_id": bid, "title": title, "house": house, "stage": stage, "next": nxt, "areas": a,
                        "extent": bill_extent(bid, title)})
    return out


def _norm_title(t):
    return re.sub(r"\s*\[hl\]|\s*\(.*?\)|[^a-z ]", "", (t or "").lower()).strip()


def on_this_bill(person, title):
    """The member's votes on this bill: ['Aye at Second Reading (2025-06-20, with us)']."""
    want = _norm_title(title)[:30]
    out = []
    for v in person.get("votes") or []:
        if want and _norm_title(v.get("bill")).startswith(want):
            out.append("{0} at {1} ({2}{3})".format(v.get("word") or "?", v.get("stage") or "a division", v.get("d"),
                                                    {"good": ", with us", "bad": ", against us"}.get(v.get("v"), "")))
    return out


def rank(bill, people, today, weights=None, said="spoken or posted"):
    """(persuadable, allies) for one bill: persuadable [(score, person, openings, with, against)]
    by score, then supporters in the seat; allies [(with, person, with, against)]."""
    areas = bill["areas"]
    persuadable, allies = [], []
    for p in people:
        if abstains(p):
            continue
        rec = record(p, areas)
        w = sum(r["with"] for r in rec.values())
        b = sum(r["against"] for r in rec.values())
        if ally(p, areas):
            allies.append((w, p, w, b))
            continue
        ops = openings(p, areas, today, weights, said)
        score = sum(o[0] for o in ops)
        if score >= 2:
            persuadable.append((score, p, ops, w, b))
    persuadable.sort(key=lambda x: (-x[0], -(x[1].get("supporters") or 0), x[1].get("name") or ""))
    allies.sort(key=lambda x: (-x[0], -(x[1].get("supporters") or 0), x[1].get("name") or ""))
    return persuadable, allies


def _sup(p):
    n = p.get("supporters")
    return "" if n is None else "{0:,}".format(n) if n else "under 5"


def targets(bill, people, today, weights=None, asks=None, learned=False):
    """A live bill's target list, as Markdown. `asks`: {member_id: status} of drafted asks."""
    today = today if hasattr(today, "isoformat") else datetime.date.fromisoformat(str(today))
    names = ", ".join(_area(a) for a in bill["areas"])
    persuadable, allies = rank(bill, people, today, weights)
    sf = sum(1 for p in people if abstains(p))
    asks = asks or {}
    with_seats = any(p.get("supporters") is not None for p in people)
    out = ["# Targets: {0}".format(bill["title"]), "",
           "{0}, {1}{2}. Our issues on it: {3}. Bill {4}.".format(
               bill["house"], bill["stage"] or "stage not recorded",
               ", next on {0}".format(bill["next"]) if re.match(r"\d{4}-\d\d-\d\d", str(bill.get("next") or ""))
               else "", names, bill["bill_id"]),
           "", extent_note(bill.get("extent")) + (
               " Sinn Féin's {0} MP(s) are left out: they don't take their seats, so they never vote.".format(sf)
               if sf else ""),
           "", DRAFT.format(today.isoformat()), "",
           "## Persuadable ({0})".format(len(persuadable)), "",
           "Ranked by the weight of their openings on these issues{0}, then by our supporters in their seat. "
           "Record: votes with us / against us on them.{1}".format(
               " (weights learned from past divisions)" if learned else "",
               "" if with_seats else " Supporters per seat: not loaded yet (tools/pressure_map.py)."), ""]
    if persuadable:
        out += ["| # | Member | Party | Seat | Our supporters | Record | On this bill | Why | Ask |",
                "|---|---|---|---|---|---|---|---|---|"]
        for i, (score, p, ops, w, b) in enumerate(persuadable[:MAX_TARGETS], 1):
            out.append("| {0} | {1} | {2} | {3} | {4} | {5} / {6} | {7} | {8} | {9} |".format(
                i, p.get("name"), p.get("party") or "", p.get("seat") or "", _sup(p), w, b,
                "; ".join(on_this_bill(p, bill["title"])[:2]) or "",
                (" ".join(s for _w, _k, s in ops[:2]) + (" Named in one of our campaigns." if p.get("campaigned")
                                                          else "")).replace("|", "/"),
                asks.get(int(p["key"]) if str(p.get("key", "")).isdigit() else None, "")))
        if len(persuadable) > MAX_TARGETS:
            out.append("")
            out.append("And {0} more with a weaker case.".format(len(persuadable) - MAX_TARGETS))
    else:
        out.append("None on the record.")
    out += ["", "## Allies to mobilise ({0})".format(len(allies)), "",
            "Vote with us on these issues at least four times in five, and have said nothing against: ask them "
            "to speak, table or sign.", ""]
    if allies:
        out += ["| Member | Party | Seat | Our supporters | Record | On this bill |", "|---|---|---|---|---|---|"]
        for _k, p, w, b in allies[:MAX_ALLIES]:
            out.append("| {0} | {1} | {2} | {3} | {4} / {5} | {6} |".format(
                p.get("name"), p.get("party") or "", p.get("seat") or "", _sup(p), w, b,
                "; ".join(on_this_bill(p, bill["title"])[:2])))
        if len(allies) > MAX_ALLIES:
            out += ["", "And {0} more.".format(len(allies) - MAX_ALLIES)]
    else:
        out.append("None on the record.")
    return "\n".join(out).rstrip() + "\n"


def target_lists(conn, chambers, today):
    """{bill_id: (title, Markdown)} for every live board bill, from gathered chambers."""
    from src import target_outcomes
    weights = target_outcomes.learned_weights(conn)
    asks = target_outcomes.ask_status(conn)
    by_slug = {ch["slug"]: ch["people"] for ch in chambers}
    out = {}
    for bill in live_bills(conn):
        people = by_slug.get(HOUSE_SLUG[bill["house"].lower()])
        if people:
            out[bill["bill_id"]] = (bill["title"], targets(bill, people, today, weights, asks.get(bill["bill_id"]),
                                                           learned=bool(weights)))
    return out
