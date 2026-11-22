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
                                  `kind` read from the subject (subject_kind)
    session_refs(row)             a division's bill as '<parl>-<session>/<bill>'
                                  ('45-1/C-218'): bill numbers restart every
                                  session, so a bare 'C-218' is two bills
    vote_kind(question)           'final', 'reject', 'amendment', 'procedural'
                                  or 'other', from the House's own wording
    speech_rows(conn, date=...)   ca_speeches in the shared speech-row shape
                                  (src/country_clips.store_rows) for the
                                  debate report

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


def session_of(key):
    """'45-1' from a division key ('commons-45-1-177'), a House sitting key
    ('45-1-142'), a committee meeting key ('45-1-JUST-10') or a Senate
    sitting key ('451/086db_2026-06-18'); '' when it cannot be told."""
    k = str(key or "")
    if k.startswith(("commons-", "senate-")):
        k = k.split("-", 1)[1]
    if "/" in k and k.split("/", 1)[0].isdigit():
        ps = k.split("/", 1)[0]
        return "{0}-{1}".format(ps[:-1], ps[-1]) if len(ps) >= 2 else ""
    bits = k.split("-")
    if len(bits) >= 2 and bits[0].isdigit() and bits[1].isdigit():
        return "{0}-{1}".format(bits[0], bits[1])
    return ""


def bill_ref(session, bill):
    """'45-1/C-218', the form a Canadian debate pack's ids take."""
    return "{0}/{1}".format(session, bill) if session and bill else None


def session_refs(row):
    """A division's bill, session-qualified: [] for a motion."""
    ref = bill_ref(row.get("session") or session_of(row.get("key")), row.get("bill_number"))
    return [ref] if ref else []


# The House's and the Senate's own wording of a question (English). Second
# reading is the vote on the principle, read as the whole text, as Germany's
# zweite Lesung is in src/country5ca.FINAL.
_KINDS = (
    ("reject", (r"not now read", r"hoist", r"be not concurred in")),
    ("amendment", (r"amendment", r"motion no\.? ?\d", r"motions? nos?\.", r"report stage motion",
                   r"subamendment")),
    ("procedural", (r"time allocation", r"closure", r"\badjourn", r"previous question",
                    r"proceed to orders of the day", r"extension of sitting", r"instruction to",
                    r"be now put")),
    ("final", (r"\b(2nd|3rd|second|third) reading", r"\bconcurrence in senate amendments",
               r"\bconcurrence at report stage")),
)


def vote_kind(question):
    import re
    q = " ".join(str(question or "").lower().split())
    for kind, pats in _KINDS:
        for p in pats:
            if re.search(p, q):
                return kind
    return "other"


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
            "SELECT division_key, date, subject, result, chamber, areas, bill_number, "
            "parliament, session, tier, yeas, nays, abstentions "
            "FROM ca_divisions ORDER BY date, division_key"):
        out.append({"key": r[0], "date": (r[1] or "")[:10], "question": r[2], "subject": r[2],
                    "result": r[3], "chamber": r[4], "areas": r[5], "bill_number": r[6],
                    "session": "{0}-{1}".format(r[7], r[8]), "tier": r[9],
                    "yes": r[10], "no": r[11], "abstain": r[12]})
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


def plain_name(label):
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
                    "debate": debate, "speaker": plain_name(r["speaker"]),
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


def subject_kind(subject):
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
                    "tier": r[7], "kind": subject_kind(r[2])[0]})
    return out


def roster(conn):
    """{member_id: {member_id, name, party, chamber, sitting}}, a senator's
    'Martin, Yonah' shown 'Yonah Martin' (as src/editions/ca.roster_names)."""
    out = {}
    for r in roster_rows(conn):
        last, sep, first = r["name"].partition(",")
        if r["chamber"] == "senate" and sep and first.strip():
            r = dict(r, name="{0} {1}".format(first.strip(), last.strip()))
        out[r["member_id"]] = r
    return out


# --- the speeches, for the debate report (22 October 2026) -------------------------------

_CHAIR = ("speaker", "chair", "président", "presidente")


# Where a person watches (and downloads) a speech's video (22 October 2026,
# speech clips). ParlVu's robots.txt disallows every automated request, so the
# tool never fetches it: it only writes the link a person opens. The House's own
# Hansard puts a video timestamp beside each intervention (#Int-<id>), and its
# committee pages embed the meeting's player at /embed/en/m/<meeting id>.
EMBED = "https://www.ourcommons.ca/embed/en/m/{0}?ml=en&vt=watch"


def watch_url(r, site_meeting_id=None, senate_url=None):
    """The page a person opens to watch the speech at its moment, or None."""
    chamber = r.get("chamber") or "commons"
    committee = (r.get("forum") or "floor") == "committee"
    if committee and chamber == "commons" and site_meeting_id:
        return EMBED.format(site_meeting_id)
    if chamber == "senate":
        return senate_url
    if not committee:
        base = _hansard_url(r.get("sitting_key"))
        sid = str(r.get("speech_id") or "")
        return "{0}#Int-{1}".format(base, sid) if base and sid.isdigit() else base
    return None


def _hansard_url(sitting_key):
    bits = str(sitting_key or "").split("-")
    return HANSARD.format(*bits) if len(bits) == 3 else None


def speech_role(label, kind=None):
    """'chair' for the Speaker or a committee chair as printed, 'interjection'
    for the collective labels ('Some hon. members'), else 'member'. A
    question-and-comment turn is the member's own words, never skipped."""
    import re
    lab = " ".join(str(label or "").split())
    low = lab.lower()
    if low.startswith(("some hon.", "an hon. member", "hon. senators")):
        return "interjection"
    if re.search(r"\(the (hon\. the |acting |deputy |assistant deputy )*speaker", low) or \
            re.match(r"^the (hon\. the |acting |deputy |assistant deputy )*speaker\b", low) or \
            re.match(r"^the (acting )?chair\b", low) or "(the chair)" in low:
        return "chair"
    return "member"


def speaker_name(label, person_id=None, names=None):
    """The roster's name when the collector resolved the speaker, else the
    label as printed without its riding or title ('Luc Thériault (Montcalm,
    BQ)' -> 'Luc Thériault', 'Hon. Pat Duncan' -> 'Pat Duncan')."""
    if person_id and names and str(person_id) in names:
        return names[str(person_id)]["name"]
    import re
    name = " ".join(str(label or "").split(" (")[0].split())
    return re.sub(r"^(the )?(right )?(hon\.|honourable)\s+", "", name, flags=re.I) or name


def debate_id(r):
    """'<chamber>/<date>/<bill or subject>' for the floor, as the edition's
    debate key (src/editions/ca.debate_key); 'committee/<meeting>' for a
    committee meeting."""
    if (r.get("forum") or "floor") == "committee":
        return "committee/{0}".format(r.get("sitting_key"))
    subject = " ".join((r.get("subject") or "").split())[:80]
    return "{0}/{1}/{2}".format(r.get("chamber") or "commons", r.get("date"), r.get("bill_number") or subject)


def speech_rows(conn, date=None, since=None, until=None):
    """ca_speeches on our ground, in the shape src/country_clips.store_rows
    gives for `<cc>_speeches`: speech_id, doc_id, date, chamber, debate_id,
    debate, speaker, party, role, person_id, excerpt, text, url, areas,
    matched_terms, tier, plus bill_number and session. The text is Hansard's
    English edition (a member who spoke French is in its official
    translation)."""
    sql = ("SELECT speech_id, sitting_key, date, time, chamber, forum, committee, subject, "
           "bill_number, kind, speaker, party, person_id, text, excerpt, areas, matched_terms "
           "FROM ca_speeches WHERE 1=1")
    args = []
    for col, op, v in (("date", "=", date), ("date", ">=", since), ("date", "<=", until)):
        if v:
            sql += " AND {0} {1} ?".format(col, op)
            args.append(v)
    cols = ("speech_id", "sitting_key", "date", "time", "chamber", "forum", "committee", "subject",
            "bill_number", "kind", "speaker", "party", "person_id", "text", "excerpt", "areas",
            "matched_terms")
    rows = [dict(zip(cols, r)) for r in conn.execute(sql + " ORDER BY date, time, speech_id", args)]
    if not rows:
        return []
    names = roster(conn)
    senate_urls, meetings, embeds = {}, {}, {}
    try:
        senate_urls = {r[0]: r[1] for r in conn.execute("SELECT sitting_key, url FROM ca_senate_sittings")}
        meetings, embeds = {}, {}
        for r in conn.execute("SELECT meeting_key, evidence_url, site_meeting_id FROM ca_committee_meetings"):
            meetings[r[0]], embeds[r[0]] = r[1], r[2]
    except Exception:                                       # noqa: BLE001
        pass
    out = []
    for r in rows:
        chamber = r["chamber"] or "commons"
        committee = (r["forum"] or "floor") == "committee"
        label = CHAMBERS.get(chamber, chamber)
        if committee:
            label = "{0} committee {1}".format(label, r["committee"] or "").strip()
            url = meetings.get(r["sitting_key"])
        elif chamber == "senate":
            url = senate_urls.get(r["sitting_key"])
        else:
            url = _hansard_url(r["sitting_key"])
        title = " ".join((r["subject"] or "").split()) or "(untitled debate)"
        if r["bill_number"] and r["bill_number"] not in title:
            title = "{0} (Bill {1})".format(title, r["bill_number"])
        out.append({
            "speech_id": r["speech_id"], "doc_id": r["sitting_key"], "date": r["date"],
            "chamber": label, "debate_id": debate_id(dict(r, chamber=chamber)), "debate": title,
            "speaker": speaker_name(r["speaker"], r["person_id"], names),
            # The party as printed with the speech, else the roster's (a
            # senator's label prints none).
            "party": r["party"] or (names.get(str(r["person_id"])) or {}).get("party") or "",
            "role": speech_role(r["speaker"], r["kind"]),
            "person_id": str(r["person_id"]) if r["person_id"] else None,
            "excerpt": r["excerpt"], "text": r["text"], "url": url, "areas": r["areas"],
            "matched_terms": r["matched_terms"], "tier": None, "bill_number": r["bill_number"],
            "session": session_of(r["sitting_key"]),
            "time": r["time"],
            "watch": watch_url(dict(r, chamber=chamber), embeds.get(r["sitting_key"]),
                               senate_urls.get(r["sitting_key"])),
        })
    return out
