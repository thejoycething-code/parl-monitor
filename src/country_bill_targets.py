"""Target lists for live bills in Canada, Australia and Ireland.

    from src import country_bill_targets as cbt
    files = cbt.lists(conn, "ca", chambers, today)   # {file: Markdown} for the MCP (<cc>-targets/)

Chris, 24 November 2026 ("Fill these gaps for the US and wherever else they
exist and we can: targeting sheets for bills, ..."). The UK's lists
(src/mp_brief.target_lists) and the US's (src/bill_targets.py) rank the
members of the chamber a live bill is in by the weight of their openings on
its issues (persuadable) and name the members who reliably vote with us
(allies to mobilise), with src/mp_brief.rank. This draws the same list for the
three other parliaments whose store says where a bill is now, from the same
person records as the staff site's profiles (src/country_politicians.gather),
so the two cannot disagree.

WHICH BILLS. On our issues (migration alone is left out, as everywhere), not
law and still alive in the current parliament:
  * ca: ca_bills of the latest Parliament and session, with no Royal Assent,
    neither defeated nor outside the Order of Precedence (no vote is coming);
  * au: au_bills of the latest Parliament with no assent date;
  * ie: ie_bills with status Current whose last stage is in the sitting Dail
    or Seanad (the store's `alive` flag is not kept up to date: status is).
At most MAX_BILLS a country, the latest to move first.

WHICH CHAMBER. The one the bill is in now: Canada's status names it ("At
second reading in the Senate"); Australia's and Ireland's last stage's house
does.

WHAT COUNTS AS WORDS. The free judge's readings of the member's own speeches
and questions on the bill's issues, where it has read them (Canada:
tools/ca_stance.py; Australia and Ireland: src/stance_pass.py). A reading of
0 says nothing either way and is not counted.

ON THIS BILL. Canada: the sponsor, and the member's recorded divisions on it
(by its number). Australia and Ireland: the divisions on it, by its title.

No supporters per seat and no drafted asks (the UK's). Read-only on the
store; no fetch, no AI call. Everything rests on draft readings: a lead to
check, never a charge.
"""

from __future__ import annotations

import datetime
import importlib.util
import json
import os
import re

from src import mp_brief, politicians as pol

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

COUNTRIES = ("ca", "au", "ie")
MAX_BILLS = 60
SAID = "spoken or asked"
NAMES = {"ca": "Parliament of Canada", "au": "Parliament of Australia", "ie": "Oireachtas (Ireland)"}
HOUSES = {"ca": {"mps": "House of Commons", "senators": "Senate"},
          "au": {"mps": "House of Representatives", "senators": "Senate"},
          "ie": {"tds": "Dáil", "senators": "Seanad"}}
SEAT_LABEL = {"ca": "Riding or province", "au": "Electorate or state", "ie": "Constituency or panel"}
CA_DEAD = ("Bill defeated", "Bill not proceeded with", "Outside the Order of Precedence", "Royal assent received",
           "Introduced as pro forma bill", "Awaiting royal assent")


def _areas(raw):
    try:
        got = json.loads(raw) if str(raw or "").strip().startswith("[") else \
            [int(x) for x in re.findall(r"\d+", str(raw or ""))]
    except ValueError:
        return []
    return [a for a in got if isinstance(a, int) and a not in pol.HIDDEN]


def _has(conn, table):
    return bool(conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (table,)).fetchone())


def _neg(day):
    return "".join(chr(255 - ord(c)) for c in (day or ""))


def _clip(text, n):
    text = " ".join(str(text or "").split())
    return text if len(text) <= n else text[:n - 1].rsplit(" ", 1)[0] + "..."


def _cell(text):
    return re.sub(r"\s+", " ", str(text or "")).replace("|", "/").strip()


def _title_core(title):
    """'Human Rights Bill 2026' -> 'Human Rights Bill': what a division's text names."""
    return re.sub(r"\s+(19|20)\d\d$", "", " ".join(str(title or "").split()))


def ca_house(status):
    s = status or ""
    if s.endswith("in the Senate"):
        return "senators"
    if s.endswith("in the House of Commons"):
        return "mps"
    return None


def ca_bills(conn):
    if not _has(conn, "ca_bills"):
        return []
    top = conn.execute("SELECT MAX(parliament) FROM ca_bills").fetchone()[0]
    if top is None:
        return []
    session = conn.execute("SELECT MAX(session) FROM ca_bills WHERE parliament = ?", (top,)).fetchone()[0]
    out = []
    for key, number, short, long_, status, stage, at, areas, sponsor, introduced in conn.execute(
            "SELECT bill_key, number, short_title, long_title, status, last_stage, last_stage_at, areas, "
            "sponsor_person_id, introduced_at FROM ca_bills WHERE parliament = ? AND session = ? AND royal_assent_at IS NULL",
            (top, session)):
        a, house = _areas(areas), ca_house(status)
        if not a or not house or status in CA_DEAD:
            continue
        out.append({"bill_id": key, "label": "Bill {0}".format(number), "title": short or long_ or key,
                    "url": "https://www.parl.ca/legisinfo/en/bill/{0}-{1}/{2}".format(top, session, str(number).lower()),
                    "houses": [house], "stage": status, "at": (at or "")[:10], "areas": a,
                    "needles": [r"\bBill {0}\b".format(re.escape(str(number)))], "since": (introduced or "")[:10],
                    "sponsor": str(sponsor) if sponsor else None})
    return out


def au_bills(conn):
    if not _has(conn, "au_bills"):
        return []
    top = conn.execute("SELECT MAX(parliament) FROM au_bills").fetchone()[0]
    out = []
    for bid, title, stage, chamber, at, areas, first in conn.execute(
            "SELECT bill_id, title, last_stage, last_stage_chamber, last_stage_date, areas, first_date FROM au_bills "
            "WHERE parliament = ? AND assent_date IS NULL AND act_id IS NULL", (top,)):
        a = _areas(areas)
        house = {"house": "mps", "senate": "senators"}.get((chamber or "").lower())
        if not a or not house or re.search(r"lapsed|negatived|withdrawn|not proceeding|discharged", stage or "", re.I):
            continue
        out.append({"bill_id": bid, "label": title, "title": title,
                    "url": "https://www.aph.gov.au/Parliamentary_Business/Bills_Legislation/Bills_Search_Results/"
                           "Result?bId=" + bid,
                    "houses": [house], "stage": "{0} ({1})".format(stage or "stage not recorded",
                                                                   HOUSES["au"][house]),
                    "at": (at or "")[:10], "areas": a, "needles": [re.escape(_title_core(title))], "sponsor": None,
                    "since": (first or "")[:10]})
    return out


def ie_bills(conn):
    if not _has(conn, "ie_bills"):
        return []
    current = {}
    for (house,) in conn.execute("SELECT DISTINCT last_stage_house FROM ie_bills WHERE last_stage_house LIKE '%/%'"):
        kind, _s, n = house.partition("/")
        if n.isdigit() and int(n) > current.get(kind, 0):
            current[kind] = int(n)
    sitting = {"{0}/{1}".format(k, n) for k, n in current.items()}
    out = []
    for key, title, stage, house, at, areas, url, first in conn.execute(
            "SELECT bill_key, title, last_stage, last_stage_house, last_stage_at, areas, url, introduced FROM ie_bills "
            "WHERE status = 'Current'"):
        a = _areas(areas)
        slug = {"dail": "tds", "seanad": "senators"}.get((house or "").split("/")[0])
        if not a or house not in sitting or not slug:
            continue
        out.append({"bill_id": key, "label": title, "title": title,
                    "url": url or "https://www.oireachtas.ie/en/bills/bill/{0}/".format(key),
                    "houses": [slug], "stage": "{0} ({1})".format(stage or "stage not recorded", HOUSES["ie"][slug]),
                    "at": (at or "")[:10], "areas": a, "needles": [re.escape(_title_core(title))], "sponsor": None,
                    "since": (first or "")[:10]})
    return out


READERS = {"ca": ca_bills, "au": au_bills, "ie": ie_bills}


def bills(conn, cc):
    got = READERS[cc](conn)
    got.sort(key=lambda b: (_neg(b["at"]), b["bill_id"]))
    return got[:MAX_BILLS]


def file_name(key):
    """'45-1/C-34' -> 'bill-45-1-c-34.md'."""
    return "bill-{0}.md".format(re.sub(r"[^a-z0-9]+", "-", str(key).lower()).strip("-"))


# ------------------------------------------------------------------ words

def _add(out, key, area, day, st, line):
    if not st:
        return
    out.setdefault(str(key), {}).setdefault(area, []).append((day or "", int(st), {"kind": "speech", "line": line}))


def _ca_stance():
    spec = importlib.util.spec_from_file_location("ca_stance", os.path.join(ROOT, "tools", "ca_stance.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def ca_words(conn, areas):
    """{person id: {area: [(date, stance, item)]}} from the judge's readings of Canadian speeches and questions."""
    cs = _ca_stance()
    read = cs.readings(conn)
    out = {}
    if not read:
        return out
    for sid, pid, day, raw, subject in conn.execute(
            "SELECT speech_id, person_id, date, areas, subject FROM ca_speeches WHERE person_id IS NOT NULL"):
        for a in set(_areas(raw)) & areas:
            r = cs.reading_for(read, cs.SPEECH.format(sid), a, raw)
            if r and r[0] is not None:
                _add(out, pid, a, day, r[0], subject or "")
    if _has(conn, "ca_questions") and _has(conn, "pq_answers"):
        for qid, asker, day, raw, title in conn.execute(
                "SELECT q.question_id, a.asker_id, q.date, q.areas, q.title FROM ca_questions q JOIN pq_answers a "
                "ON a.cc = 'ca' AND a.question_key = q.question_id WHERE a.asker_id IS NOT NULL"):
            for a in set(_areas(raw)) & areas:
                r = cs.reading_for(read, cs.QUESTION.format(qid), a, raw)
                if r and r[0] is not None:
                    _add(out, asker, a, day, r[0], title or "")
    return out


def pass_words(conn, cc, areas):
    """{member key: {area: [...]}} from src/stance_pass readings (Australia, Ireland)."""
    from src import stance_pass as sp
    out = {}
    for a in areas:
        for key, items in sp.member_reads(conn, cc, a).items():
            for st, day, line, _kind in items:
                _add(out, key, a, day, st, line)
    return out


def words(conn, cc, areas):
    try:
        return ca_words(conn, set(areas)) if cc == "ca" else pass_words(conn, cc, sorted(areas))
    except Exception as exc:                                # noqa: BLE001 (a store without the readings)
        print("  [gap] {0} target lists: words not read ({1})".format(cc, exc))
        return {}


# ------------------------------------------------------------------ the lists

def votes_on(person, needles, since=None):
    """The member's divisions on this bill: its number or title, on or after it was introduced
    (Ireland's Media Regulation Bill 2026 is not 2022's Online Safety and Media Regulation Bill)."""
    pats = [re.compile(n, re.I) for n in needles]
    out = []
    for v in person.get("votes") or []:
        if since and (v.get("d") or "") < since:
            continue
        text = "{0} {1}".format(v.get("bill") or "", v.get("stage") or "")
        if any(p.search(text) for p in pats):
            out.append("{0} ({1}{2})".format(v.get("word") or "?", v.get("d"),
                                             {"good": ", with us", "bad": ", against us"}.get(v.get("v"), "")))
    return out


def targets(cc, bill, by_house, today):
    today = today if hasattr(today, "isoformat") else datetime.date.fromisoformat(str(today))
    names = ", ".join(mp_brief._area(a) for a in bill["areas"])
    out = ["# Targets: {0}{1}".format(bill["label"], "" if bill["label"] == bill["title"]
                                      else " " + _clip(bill["title"], 160)), "",
           "{0}: {1}. Last moved {2}. Our issues on it: {3}. [Source]({4})".format(
               NAMES[cc], _clip(bill["stage"], 200).rstrip("."), bill["at"] or "on a date not recorded", names,
               bill["url"]),
           "", mp_brief.DRAFT.format(today.isoformat()), ""]
    for slug in bill["houses"]:
        house = HOUSES[cc][slug]
        people = [p for p in by_house.get(slug) or [] if p.get("sitting", True)]
        if not people:
            continue
        persuadable, allies = mp_brief.rank(bill, people, today, said=SAID)

        def here(p):
            got = ["sponsor"] if bill.get("sponsor") and str(p.get("key")) == bill["sponsor"] else []
            return _cell("; ".join(got + votes_on(p, bill["needles"], bill.get("since"))[:2]))
        out += ["## Persuadable in the {0} ({1})".format(house, len(persuadable)), "",
                "Ranked by the weight of their openings on these issues. Record: divisions with us / against us "
                "on them. Words are the free judge's readings of their own speeches and questions.", ""]
        if persuadable:
            out += ["| # | Member | Party | {0} | Record | On this bill | Why |".format(SEAT_LABEL[cc]),
                    "|---|---|---|---|---|---|---|"]
            for i, (_score, p, ops, w, b) in enumerate(persuadable[:mp_brief.MAX_TARGETS], 1):
                out.append("| {0} | {1} | {2} | {3} | {4} / {5} | {6} | {7} |".format(
                    i, _cell(p.get("name")), _cell(p.get("party")), _cell(p.get("seat")), w, b, here(p),
                    _cell(" ".join(s for _w, _k, s in ops[:2]))))
            if len(persuadable) > mp_brief.MAX_TARGETS:
                out += ["", "And {0} more with a weaker case.".format(len(persuadable) - mp_brief.MAX_TARGETS)]
        else:
            out.append("None on the record.")
        out += ["", "## Allies to mobilise in the {0} ({1})".format(house, len(allies)), "",
                "Vote with us on these issues at least four times in five, and have said nothing against us: "
                "ask them to speak, table amendments or rally colleagues.", ""]
        if allies:
            out += ["| Member | Party | {0} | Record | On this bill |".format(SEAT_LABEL[cc]), "|---|---|---|---|---|"]
            for _k, p, w, b in allies[:mp_brief.MAX_ALLIES]:
                out.append("| {0} | {1} | {2} | {3} / {4} | {5} |".format(
                    _cell(p.get("name")), _cell(p.get("party")), _cell(p.get("seat")), w, b, here(p)))
            if len(allies) > mp_brief.MAX_ALLIES:
                out += ["", "And {0} more.".format(len(allies) - mp_brief.MAX_ALLIES)]
        else:
            out.append("None on the record.")
        out.append("")
    return "\n".join(out).rstrip() + "\n"


def lists(conn, cc, chambers, today):
    """{file: Markdown} for every live bill of `cc` on our issues, plus list.md naming them.
    `chambers`: src/country_politicians.gather(conn, cc, ...)."""
    live = bills(conn, cc)
    by_house = {}
    for ch in chambers:
        by_house.setdefault(ch.get("slug"), []).extend(ch.get("people") or [])
    said = words(conn, cc, {a for b in live for a in b["areas"]})
    for people in by_house.values():
        for p in people:
            p["words"] = said.get(str(p.get("key")), {})
    out, rows = {}, []
    for bill in live:
        out[file_name(bill["bill_id"])] = targets(cc, bill, by_house, today)
        rows.append("| {0} | {1} | {2} | {3} |".format(
            bill["bill_id"], _cell(_clip(bill["label"] if bill["label"] == bill["title"]
                                         else "{0}: {1}".format(bill["label"], bill["title"]), 110)),
            " and ".join(HOUSES[cc][h] for h in bill["houses"]), bill["at"]))
    out["list.md"] = "\n".join([
        "# {0}: bills with a target list".format(NAMES[cc][0].upper() + NAMES[cc][1:]), "",
        "Live bills on our issues in the current parliament, latest to move first.", "",
        "| Bill id | Bill | Chamber now | Last moved |", "|---|---|---|---|"] + rows) + "\n"
    return out
