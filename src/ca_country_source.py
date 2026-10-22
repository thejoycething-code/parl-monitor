"""Canada (federal) as a country source for the shared country tools (22 October 2026).

The country tools -- campaign targets (src/country_campaign.py), vote
meanings, debate reports, words since the last vote -- read a country through
src/country5ca: its stance entries, its divisions, who voted how, its roster
and its 5CA rows. Canada is not in src/country5ca.SPECS and must not be: that
registry drafts, auto-confirms and rewrites config/<cc>_stance.yaml every
Sunday, and Canada's readings are written and signed by hand in
config/ca_stance.yaml (tools/ca_5ca.py, Greg amends). Joining SPECS would also
move Canada's vote page off its own path (src/country_votes.py).

So this module answers the same questions from Canada's own files, read-only:

    load(config_dir, conn)        stance entries {key: entry}, each with its
                                  `chamber` ('commons' or 'senate', from the key)
                                  and `areas` (the entry's own, else the store's)
    divisions(conn)               the store's divisions, oldest first, as
                                  {key, date, question, subject, chamber, ...}
    positions(conn, key)          [{member_id, name, party, position, derived}]
    build_rows(conn, chamber, area, entries, today)
                                  tools/ca_5ca.build_rows: CONFIRMED readings only
    roster_rows(conn)             every member, both chambers
    side(position)                'yea', 'nay', 'abstain' (a Senate abstention)
                                  or None ('Paired', 'Did not vote')
    speeches(conn, since, until)  the speeches with areas (words since the last vote)
    qualifying(conn, entries)     the divisions on our ground with stored votes,
                                  `placeable: false` left out, each with its
                                  `kind` read from the subject (vote_kind)

Nothing here writes the stance file or the store.
"""

from __future__ import annotations

import importlib.util
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CC = "ca"
NAME = "Canada"
CHAMBERS = {"commons": "House of Commons", "senate": "Senate"}
LABELS = ("Yea", "Nay")

_CA5 = None


def ca5():
    """tools/ca_5ca.py, loaded once."""
    global _CA5
    if _CA5 is None:
        spec = importlib.util.spec_from_file_location("ca_5ca", os.path.join(ROOT, "tools", "ca_5ca.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _CA5 = mod
    return _CA5


def chamber_of(key):
    k = str(key)
    if k.startswith("commons-"):
        return "commons"
    if k.startswith("senate-"):
        return "senate"
    return ""


def side(position):
    p = (position or "").strip().lower()
    if p == "yea":
        return "yea"
    if p == "nay":
        return "nay"
    if p == "abstention":
        return "abstain"
    return None


def refs(row):
    bill = row.get("bill_number") or row.get("bill")
    return [bill] if bill else []


def _stance_path(config_dir=None):
    return os.path.join(config_dir or os.path.join(ROOT, "config"), "ca_stance.yaml")


def _store_areas(conn):
    if conn is None:
        return {}
    try:
        return {r[0]: json.loads(r[1] or "[]") for r in conn.execute(
            "SELECT division_key, areas FROM ca_divisions")}
    except Exception:
        return {}


def load(config_dir=None, conn=None):
    """(divisions, bills, {}): config/ca_stance.yaml's entries, each with its
    chamber and areas. The entry's own `areas` win; otherwise the store's."""
    path = _stance_path(config_dir)
    divs = ca5().load_stance(path, section="divisions")
    bills = ca5().load_stance(path, section="bills")
    store = _store_areas(conn)
    out = {}
    for k, e in divs.items():
        e = dict(e)
        e.setdefault("chamber", chamber_of(k))
        if not e.get("areas"):
            e["areas"] = store.get(k, [])
        out[k] = e
    return out, bills, {}


def divisions(conn):
    """The store's divisions, oldest first, in the shape the country tools read."""
    out = []
    for r in conn.execute(
            "SELECT division_key, date, subject, result, chamber, areas, bill_number "
            "FROM ca_divisions ORDER BY date, division_key"):
        out.append({"key": r[0], "date": (r[1] or "")[:10], "question": r[2], "subject": r[2],
                    "result": r[3], "chamber": r[4], "areas": r[5], "bill_number": r[6]})
    return out


def _names(conn):
    names = {}
    for r in conn.execute("SELECT person_id, name, party FROM ca_members"):
        names[str(r[0])] = (r[1], r[2])
    for r in conn.execute("SELECT person_id, name, affiliation FROM ca_senators"):
        names[str(r[0])] = (r[1], r[2])
    return names


def positions(conn, key):
    """Who voted how on one division: [{member_id, name, party, position, derived}].
    The party is the caucus at the vote where the store has it."""
    names = _names(conn)
    out = []
    for r in conn.execute("SELECT person_id, position, party FROM ca_votes WHERE division_key=? "
                          "ORDER BY person_id", (str(key),)):
        name, party = names.get(str(r[0]), (None, None))
        out.append({"member_id": str(r[0]), "name": name or str(r[0]), "party": r[2] or party or "",
                    "position": r[1], "derived": False})
    return out


def build_rows(conn, chamber, area, entries, today=None, config_dir=None):
    """tools/ca_5ca.build_rows over the stance file's CONFIRMED readings, in the
    shape src/country5ca.build_rows returns: (rows, divisions, latest)."""
    _, bills, _ = load(config_dir)
    return ca5().build_rows(conn, area, chamber, entries, bills, today)


def roster_rows(conn):
    """Every member of both chambers: {member_id, name, party, chamber, sitting}."""
    out = []
    for chamber in CHAMBERS:
        for pid, m in ca5().chamber_members(conn, chamber).items():
            out.append({"member_id": str(pid), "name": m["name"], "party": m["party"] or "",
                        "chamber": chamber, "sitting": m["sitting"]})
    return out


# --- words since the last vote (src/country_since_vote.py, 22 October 2026) -----------

HANSARD = "https://www.ourcommons.ca/DocumentViewer/en/{0}-{1}/house/sitting-{2}/hansard"
EVIDENCE = "https://www.ourcommons.ca/DocumentViewer/en/{0}-{1}/{2}/meeting-{3}/evidence"
_HONORIFIC = re.compile(r"^(?:(?:the\s+)?hon\.?|right\s+hon\.?|senator|sen\.|mr\.?|mrs\.?|ms\.?|"
                        r"madam|dr\.?)\s+", re.I)


def speaker_name(label):
    """'Hon. Sean Fraser (Minister of Justice ..., Lib.)' -> 'Sean Fraser';
    'Senator Batters' -> 'Batters'. The label as printed stays in `printed`."""
    name = re.sub(r"\s*\(.*$", "", str(label or "")).strip()
    prev = None
    while prev != name:
        prev, name = name, _HONORIFIC.sub("", name).strip()
    return name


def speech_url(r):
    """The Commons Hansard or committee evidence page; None for the Senate
    (its debates pages are per sitting PDF/HTML with no stable id here)."""
    key = str(r.get("sitting_key") or "")
    parts = key.split("-")
    if r.get("chamber") == "senate":
        return None
    if r.get("forum") == "committee" and len(parts) == 4 and parts[3].isdigit():
        return EVIDENCE.format(parts[0], parts[1], parts[2], parts[3])
    if not r.get("forum") and len(parts) == 3 and all(p.isdigit() for p in parts):
        return HANSARD.format(*parts)
    return None


def speeches(conn, since=None, until=None):
    """Every stored speech with areas, oldest first, in the shape
    src/country_since_vote.speeches reads: {speech_id, date, chamber, debate,
    speaker, printed, party, role, person_id, excerpt, url, areas}. `role` is
    None: a Canadian minister is an MP (a government senator a senator) whose
    own votes are recorded, so their words are set against them like anyone's.
    `areas` is the raw JSON (the caller filters the hidden ones)."""
    sql = ("SELECT speech_id, date, chamber, forum, committee, sitting_key, rubric, subject, "
           "speaker, party, person_id, excerpt, areas FROM ca_speeches "
           "WHERE areas IS NOT NULL AND areas NOT IN ('', '[]')")
    params = []
    if since:
        sql += " AND date >= ?"
        params.append(since)
    if until:
        sql += " AND date <= ?"
        params.append(until)
    out = []
    for r in conn.execute(sql + " ORDER BY date, speech_id", params):
        r = dict(zip(("speech_id", "date", "chamber", "forum", "committee", "sitting_key", "rubric",
                      "subject", "speaker", "party", "person_id", "excerpt", "areas"), r))
        debate = r["subject"] or r["rubric"] or ""
        if r["forum"] == "committee" and r["committee"]:
            debate = "{0} committee: {1}".format(r["committee"], debate)
        out.append({"speech_id": r["speech_id"], "date": (r["date"] or "")[:10],
                    "chamber": r["chamber"] or "commons", "debate_id": r["sitting_key"],
                    "debate": debate, "speaker": speaker_name(r["speaker"]),
                    "printed": r["speaker"], "party": r["party"], "role": None,
                    "person_id": r["person_id"], "excerpt": r["excerpt"],
                    "url": speech_url(r), "areas": r["areas"]})
    return out


# The kind of a vote, read from its subject as the House and the Senate print
# it ("2nd reading of Bill C-218 ...", "... (report stage amendment)",
# "C-9 – Third Reading – Amendment (Sen. Martin)", "Time allocation for ...").
# The same words as src/country5ca.vote_kind: procedure first (an amendment to
# a time-allocation motion is still procedure), then a hoist or reasoned
# amendment (a Yes kills the bill: the sides are swapped), then amendments,
# then the vote on the text or motion itself.
KINDS = (
    ("procedural", (r"^time allocation", r"time allocation", r"^motion for closure", r"\bclosure\b",
                    r"^government business no\.", r"\(previous question\)",
                    r"adjournment of debate", r"pre-study", r"recommittal to a committee")),
    ("reject", (r"\(hoist amendment\)", r"\(reasoned amendment\)")),
    ("amendment", (r"\((?:report stage )?(?:sub)?amendment\)", r"[–-]\s*(?:sub)?amendment\b",
                   r"report on bill with amendments", r"\(motion no\. \d+\)")),
    ("final", (r"\b(?:2nd|3rd|second|third) reading\b", r"^concurrence at report stage",
               r"motion respecting senate amendments", r"^opposition motion",
               r"^private members' business m-", r"motion to concur", r"non-insistence",
               r"concurrence in commons amendments", r"main motion as amended")),
)


def vote_kind(subject):
    """('final' | 'reject' | 'amendment' | 'procedural' | 'other', the pattern)."""
    s = " ".join(str(subject or "").lower().split())
    for kind, pats in KINDS:
        for p in pats:
            if re.search(p, s):
                return kind, p
    return "other", None


def qualifying(conn, entries):
    """The divisions on our ground whose members' votes are stored
    (`areas` non-empty, positions_fetched = 1) and whose stance entry, if any,
    is not `placeable: false`; oldest first, each with `kind`. Canada's
    equivalent of src/country5ca.qualifying: every division the collector
    tagged is on the watch already (the English taxonomy and watchlist-ca)."""
    out = []
    for r in conn.execute(
            "SELECT division_key, date, subject, result, chamber, areas, bill_number, tier "
            "FROM ca_divisions WHERE positions_fetched = 1 AND areas IS NOT NULL "
            "AND areas NOT IN ('', '[]') ORDER BY date, division_key"):
        e = entries.get(r[0]) or {}
        if e.get("placeable") is False:
            continue
        out.append({"key": r[0], "date": (r[1] or "")[:10], "question": r[2], "subject": r[2],
                    "result": r[3], "chamber": r[4], "areas": r[5], "bill_number": r[6],
                    "tier": r[7], "kind": vote_kind(r[2])[0]})
    return out
