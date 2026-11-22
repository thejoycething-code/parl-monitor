"""Canada (federal) vote meanings: what a Yea and what a Nay meant (22 October 2026).

src/vote_meanings.py gives every new country with recorded votes one English
line per lobby, through src/country5ca.SPECS. Canada is not in SPECS and must
not be (its Sunday drafting would rewrite the hand-signed
config/ca_stance.yaml; see src/ca_country_source.py), so vote_meanings
dispatches "ca" here for the three things that are Canada's own:

    qualifying(conn, config_dir)   the divisions on our ground, newest first: a
                                   visible area (not 11, which the edition hides)
                                   or an entry in config/ca_stance.yaml
    division_rows(conn, keys)      {key: row} for any divisions
    rule_meaning(r, stance)        {'yes', 'no', 'basis', 'quality'} or None

Everything else is vote_meanings' own and the same as for every country: a
person's line in config/vote-meanings-ca.yaml wins, then the free session
judge's, then these rules; rule lines are stored in `vote_meanings` with
source 'rule' by the Sunday `tools/vote_meanings.py --rules`.

THE RULES read the division's own subject, which both chambers write in
standard English:

    House  "2nd reading of Bill C-218, An Act to amend the Criminal Code (medical
           assistance in dying)", "3rd reading and adoption of Bill ...",
           "Concurrence at report stage of Bill ...", "Bill C-16, ... (report
           stage amendment) (Motion No. 2)", "Motion respecting Senate
           amendments to Bill ...", "Time allocation for Bill ...", "Government
           Business No. 34 (Proceedings on Bill ...)", "Opposition Motion
           (...)", "Private Members' Business M-103 (...)", "Fifth report of
           the Standing Committee on ...", "Motion for closure", each with
           "(amendment)", "(subamendment)", "(reasoned amendment)", "(previous
           question)", "(recommittal to a committee)" or "(main motion as
           amended)" where the House put one of those instead.
    Senate "Combatting Hate Act – C-9 – Third Reading – Amendment (Sen. Martin)",
           "... – Second Reading", "... – Third Reading, as amended", "... –
           Adoption of Committee Report", "... – Adjournment of Debate", the
           motions on a message from the Commons, time allocation, pre-study.

The bill is named by its number and its own purpose: the long title's
bracketed purpose ("medical assistance in dying"), else the bill's short
title from the store, else the long title. For a subject that names no bill
(the House's "3rd reading and adoption of Bill, (previous question)"), the
number comes from the store row or the stance entry's title. A meaning says
what a lobby voted FOR; which side is CitizenGO's stays the signed reading in
config/ca_stance.yaml, never here.

No network, no AI. Reads the store and the stance file; writes nothing.
"""

from __future__ import annotations

import json
import re

from src import ca_country_source as cas

HIDDEN_AREAS = (11,)          # tools/ca_monitor.HIDDEN_AREAS: collated, not shown
RULES = "rules (src/ca_vote_meanings.py)"
TITLE_CHARS = 80

DIVISIONS_SQL = (
    "SELECT d.division_key AS key, d.chamber, d.date, d.subject AS question, d.subject, "
    "d.result, d.yeas AS yes, d.nays AS no, d.abstentions AS abstain, d.areas, "
    "d.bill_number, b.short_title, b.long_title FROM ca_divisions d LEFT JOIN ca_bills b "
    "ON b.parliament = d.parliament AND b.session = d.session AND b.number = d.bill_number")


def _clean(text):
    text = " ".join(str(text or "").split())
    return text.replace(" — ", ", ").replace("—", ", ")


def _row(cur, r):
    d = dict(zip([c[0] for c in cur.description], tuple(r)))
    d["key"] = str(d["key"])
    d["date"] = str(d.get("date") or "")[:10]
    d["watch_key"] = None
    return d


def _query(conn, sql, params=()):
    cur = conn.execute(sql, params)
    return [_row(cur, r) for r in cur.fetchall()]


def visible(areas_json):
    try:
        return [a for a in json.loads(areas_json or "[]") if a not in HIDDEN_AREAS]
    except (TypeError, ValueError):
        return []


def stance(config_dir=None):
    """{division key: entry} from config/ca_stance.yaml (drafts included); {} if unreadable."""
    try:
        divs, _, _ = cas.load(config_dir)
        return divs
    except Exception:            # a missing or broken stance file names nothing
        return {}


def division_rows(conn, keys):
    """{key: row} for these division keys."""
    keys = [str(k) for k in keys]
    out = {}
    for i in range(0, len(keys), 400):
        part = keys[i:i + 400]
        for r in _query(conn, DIVISIONS_SQL + " WHERE d.division_key IN ({0})".format(
                ",".join("?" * len(part))), part):
            out[r["key"]] = r
    return out


def qualifying(conn, config_dir=None, entries=None):
    """The divisions on our ground (a visible area, or a stance entry), newest
    first. A division with a stance entry carries it as `watch_key` (the
    judge's queue offers those first)."""
    entries = stance(config_dir) if entries is None else entries
    out = []
    for r in _query(conn, DIVISIONS_SQL):
        if not (visible(r["areas"]) or r["key"] in entries):
            continue
        if r["key"] in entries:
            r["watch_key"] = r["key"]
        out.append(r)
    out.sort(key=lambda r: (r["date"], r["key"]), reverse=True)
    return out


# --- naming the bill -------------------------------------------------------------------

BILL_NO = re.compile(r"\b([CS]-\d+[A-Z]?)\b")
FORMS = re.compile(r"\s*\((report stage amendment|amendment|subamendment|reasoned amendment|"
                   r"hoist amendment|previous question|recommittal to a committee|Motion No\.?\s*\d+[A-Za-z]?)\)\s*$",
                   re.I)
FORM_WORDS = re.compile(r"amendment|hoist|previous question|recommittal|motion no|reading|report stage", re.I)


def strip_forms(subject):
    """(subject without its trailing form brackets, [forms, outermost last])."""
    s, forms = _clean(subject).rstrip(" ,"), []
    while True:
        m = FORMS.search(s)
        if not m:
            break
        forms.insert(0, m.group(1).lower())
        s = s[:m.start()].rstrip(" ,")
    return s, forms


def _brackets(text):
    """The top-level bracketed groups of a text, in order."""
    out, depth, start = [], 0, None
    for i, ch in enumerate(text or ""):
        if ch == "(":
            if depth == 0:
                start = i + 1
            depth += 1
        elif ch == ")" and depth:
            depth -= 1
            if depth == 0:
                out.append(text[start:i])
    return out


def purpose(long_title):
    """The long title's bracketed purpose ('medical assistance in dying'), not a
    year ('2025') or a procedure word."""
    text = re.sub(r",?\s*No\.\s*\d+$", "", _clean(long_title))
    if not text.endswith(")"):
        return None              # a bracket inside an Act's name, '(Money Laundering)'
    groups = _brackets(text)
    b = _clean(groups[-1]) if groups else ""
    if re.search(r"[a-z]{3}", b) and not FORM_WORDS.search(b):
        return b
    return None


def _short(text, n=TITLE_CHARS):
    text = _clean(text)
    text = re.sub(r"\s*\((19|20)\d\d\)$", "", text)
    if len(text) <= n:
        return text
    return text[:n].rsplit(" ", 1)[0].rstrip(",;:") + "…"


def describe(number, long_title=None, short_title=None):
    """'Bill C-218 (medical assistance in dying)', 'Bill C-9 (Combatting Hate
    Act)', 'Bill C-3 (An Act to amend the Citizenship Act)' or 'the bill'."""
    name = "Bill {0}".format(number) if number else "the bill"
    gist = purpose(long_title) or _clean(short_title) or (_short(long_title) if long_title else None)
    return "{0} ({1})".format(name, gist) if gist else name


def _number(r, text, entry):
    m = BILL_NO.search(text or "")
    if m:
        return m.group(1)
    if r.get("bill_number"):
        return r["bill_number"]
    m = BILL_NO.search(str((entry or {}).get("title") or ""))
    return m.group(1) if m else None


def _out(yes, no, basis):
    return {"yes": _clean(yes), "no": _clean(no), "basis": "{0}: {1}".format(RULES, basis),
            "quality": "full"}


# --- the House of Commons ----------------------------------------------------------------

COMMONS_STAGES = (
    ("second", r"^2nd reading of Bill\b,?\s*"),
    ("third", r"^3rd reading and adoption of Bill\b,?\s*"),
    ("report", r"^Concurrence at report stage of Bill\b,?\s*"),
    ("senate_amendments", r"^Motion respecting Senate amendments to Bill\b,?\s*"),
    ("time_allocation", r"^Time allocation for Bill\b,?\s*"),
    ("gov_business", r"^Government Business No\.?\s*(\d+)\s*\(Proceedings on Bill\s*"),
    ("opposition", r"^Opposition Motion\s*"),
    ("pmb", r"^Private Members'? Business\s+(M-\d+)\s*"),
    ("committee_report", r"^(\w+)\s+report of the ((?:Standing|Special Joint|Standing Joint) "
                         r"Committee on .+)$"),
    ("closure", r"^Motion for closure\b"),
    ("bill", r"^(?:Bill\s+)?[CS]-\d+[A-Z]?,\s*"),
)

STAGE_WORDS = {"second": "second reading", "third": "third reading", "report": "report stage"}


def _bill_after(rest, r, entry, base=None):
    """(number, description) for a House subject's remainder 'C-218, An Act ...'
    (`base`, the whole subject, names the number when the remainder does not)."""
    rest = _clean(rest)
    number = _number(r, base or rest, entry)
    long_title = re.sub(r"^(?:Bill\s+)?[CS]-\d+[A-Z]?,?\s*", "", rest).strip(" ,") or r.get("long_title")
    if long_title and not re.match(r"An Act", long_title):
        long_title = r.get("long_title") or long_title
    return number, describe(number, long_title, r.get("short_title"))


def _commons(r, entry):
    subject = _clean(r.get("subject") or r.get("question"))
    base, forms = strip_forms(subject)
    stage, m = None, None
    for name, pattern in COMMONS_STAGES:
        m = re.match(pattern, base, re.I)
        if m:
            stage = name
            break
    if stage is None:
        return None
    rest = base[m.end():]
    form = forms[-1] if forms else None
    if stage in ("opposition", "pmb"):
        topic = _brackets(rest)
        topic = _clean(topic[0]) if topic else None
        main_as_amended = False
        if topic and topic.endswith("(main motion as amended)"):
            topic, main_as_amended = topic[:-len("(main motion as amended)")].strip(), True
        name = ("the opposition day motion" if stage == "opposition"
                else "private member's motion {0}".format(m.group(1)))
        what = "{0} ({1})".format(name, topic) if topic else name
        if form == "amendment":
            return _out("To amend {0}.".format(what),
                        "Against the amendment; the motion stays as moved.", stage + " amendment")
        if form == "subamendment":
            return _out("To amend the proposed amendment to {0}.".format(what),
                        "Against the subamendment.", stage + " subamendment")
        if main_as_amended:
            return _out("To adopt {0}, as amended.".format(what), "Against adopting it.",
                        stage + " as amended")
        return _out("To adopt {0}.".format(what), "Against adopting it.", stage)
    if stage == "committee_report":
        what = "the {0} report of the {1}".format(m.group(1).lower(), m.group(2))
        return _out("To concur in (adopt) {0}.".format(what), "Against concurring in it.",
                    "committee report")
    if stage == "closure":
        return _out("To close the debate (closure), so the question is put at the end of the sitting.",
                    "Against closing the debate.", "closure")
    if stage == "gov_business":
        number, what = _bill_after(rest[:-1] if rest.endswith(")") else rest, r, entry)
        motion = "Government Business No. {0}".format(m.group(1))
        if form == "amendment":
            return _out("To amend {0}, the motion setting how the House deals with {1}.".format(motion, what),
                        "Against the amendment; the motion stays as moved.", "government business amendment")
        return _out("To adopt {0}, setting how the House deals with {1}.".format(motion, what),
                    "Against that motion.", "government business")
    number, what = _bill_after(rest, r, entry, base)
    if stage == "bill" and not forms:
        return None
    if form in ("report stage amendment",) or (forms and forms[0] == "report stage amendment"):
        no = [re.sub(r"\D", "", f) for f in forms if f.startswith("motion no")]
        label = "report-stage Motion No. {0}".format(no[0]) if no else "a report-stage amendment"
        return _out("To adopt {0} to {1}.".format(label, what),
                    "Against that amendment; the bill stays as the committee reported it.",
                    "report stage amendment")
    if form == "hoist amendment":
        return _out("To put off {0} for some months (a hoist amendment), which in practice drops it.".format(what),
                    "Against the hoist; the reading motion stays as moved.", "hoist amendment")
    if form == "recommittal to a committee":
        return _out("To send {0} back to a committee instead of moving on.".format(what),
                    "Against sending it back.", "recommittal")
    if stage == "time_allocation":
        return _out("To limit, by time allocation, the time left for debate on {0}.".format(what),
                    "Against limiting the debate.", "time allocation")
    if stage == "senate_amendments":
        motion = "the motion responding to the Senate's amendments to {0}".format(what)
        if form == "reasoned amendment":
            return _out("To replace {0} with the reasoned amendment's answer to the Senate.".format(motion),
                        "Against the reasoned amendment; the motion stays as moved.",
                        "senate amendments, reasoned amendment")
        if form == "amendment":
            return _out("To amend {0}.".format(motion),
                        "Against the amendment; the motion stays as moved.", "senate amendments, amendment")
        if form == "subamendment":
            return _out("To amend the proposed amendment to {0}.".format(motion),
                        "Against the subamendment.", "senate amendments, subamendment")
        return _out("To adopt {0}: accepting, amending or rejecting them as it sets out.".format(motion),
                    "Against that motion.", "senate amendments")
    words = STAGE_WORDS.get(stage)
    if words is None:
        return None
    if form == "reasoned amendment":
        return _out("To adopt a reasoned amendment: the House would decline to give {0} a {1} for "
                    "the reasons the amendment states.".format(what, words),
                    "Against the reasoned amendment; the {0} motion stays as moved.".format(words),
                    stage + " reading, reasoned amendment")
    if form == "previous question":
        return _out("To put the question now on the {0} of {1} (the previous question), with no "
                    "further amendment.".format(words, what),
                    "Against putting the question now; if lost, the motion is set aside.",
                    stage + " reading, previous question")
    if form == "amendment":
        return _out("To amend the {0} motion for {1}.".format(words, what),
                    "Against the amendment; the motion stays as moved.", stage + " reading, amendment")
    if form == "subamendment":
        return _out("To amend the proposed amendment to the {0} motion for {1}.".format(words, what),
                    "Against the subamendment.", stage + " reading, subamendment")
    if forms:
        return None
    if stage == "second":
        return _out("To give {0} a second reading: agree its principle and send it to committee.".format(what),
                    "Against giving it a second reading.", "second reading")
    if stage == "third":
        return _out("To pass {0} at third reading in the House of Commons.".format(what),
                    "Against passing it.", "third reading")
    return _out("To approve {0} at report stage, as amended so far, so it goes to third reading.".format(what),
                "Against approving it at report stage.", "report stage")


# --- the Senate ----------------------------------------------------------------------------

DASH = re.compile(r"\s+[–—-]\s+")
SENATOR = re.compile(r"\(Sen\.\s*([^)]+?)(?:,\s*P\.C\.)?\)")


def _senator(part):
    m = SENATOR.search(part)
    return "Senator {0}".format(m.group(1).strip()) if m else "a senator"


def _senate(r, entry):
    subject = _clean(r.get("subject") or r.get("question"))
    parts = DASH.split(subject)
    number = _number(r, subject, entry)
    idx = next((i for i, p in enumerate(parts) if re.fullmatch(r"[CS]-\d+[A-Z]?", p)), None)
    if idx is not None:
        title, steps = " – ".join(parts[:idx]), parts[idx + 1:]
        gist = purpose(title) or (_short(title) if not re.match(r"An Act", title) else None)
        gist = gist or _clean(r.get("short_title")) or _short(title)
        what = "Bill {0} ({1})".format(number, gist) if number else "the bill"
    else:
        steps = parts
        what = describe(number, r.get("long_title"), r.get("short_title"))
    text = " – ".join(steps)
    low = text.lower()
    stage = None
    for p in steps:
        pl = p.lower()
        if pl.startswith("third reading"):
            stage = "third reading"
        elif pl.startswith("second reading"):
            stage = "second reading"
    adjourn = bool(steps) and steps[-1].lower().startswith("adjournment of debate")
    sub = next((p for p in steps if p.lower().startswith("subamendment")), None)
    amend = next((p for p in steps if p.lower().startswith("amendment")), None)
    message = re.search(r"concur in message from house of commons|non-insistence|concurrence in commons",
                        low)
    if re.search(r"time allocation", low):
        return _out("To limit, by time allocation, the time left for Senate debate on {0}.".format(what),
                    "Against limiting the debate.", "senate time allocation")
    if re.search(r"pre-study", low):
        return _out("To have Senate committees study {0} before it reaches the Senate (pre-study).".format(what),
                    "Against the pre-study.", "senate pre-study")
    if message:
        motion = "the motion accepting the House of Commons' response on {0}".format(what)
        core = "{0}: agreeing to its amendments and not insisting on the Senate amendments it rejected".format(
            motion)
    elif amend and stage:
        core = None
        motion = "{0} at {1}".format(what, stage)
    else:
        motion = core = None
    if amend or sub:
        if sub:
            yes = "To adopt {0}'s subamendment to {1}'s amendment to {2}.".format(
                _senator(sub), _senator(amend or ""), motion or what)
            no = "Against the subamendment."
            basis = "senate subamendment"
        else:
            yes = "To adopt {0}'s amendment to {1}.".format(_senator(amend), motion or what)
            no = "Against the amendment; the {0} stays as it stood.".format(
                "motion" if message else "bill")
            basis = "senate amendment"
        if adjourn:
            item = "on " + yes[len("To adopt "):].rstrip(".")
            return _out("To adjourn the debate {0}.".format(item),
                        "Against adjourning; the debate goes on.", basis + ", adjournment")
        return _out(yes, no, basis)
    if adjourn:
        on = "{0} of {1}".format(stage, what) if stage else what
        return _out("To adjourn the debate on the {0}.".format(on),
                    "Against adjourning; the debate goes on.", "senate adjournment")
    if message:
        return _out("To adopt {0}.".format(core), "Against that motion.", "senate message from the Commons")
    if re.search(r"adoption of committee report", low):
        with_amend = "with its amendments" if "amendment" in low else "as it stands"
        return _out("To adopt the Senate committee's report on {0}, {1}.".format(what, with_amend),
                    "Against adopting the report.", "senate committee report")
    if stage == "third reading":
        amended = ", as amended" if re.search(r"third reading, as amended", low) else ""
        return _out("To pass {0} at third reading in the Senate{1}.".format(what, amended),
                    "Against passing it.", "senate third reading")
    if stage == "second reading":
        return _out("To give {0} a second reading in the Senate: agree its principle and send it to "
                    "committee.".format(what), "Against giving it a second reading.", "senate second reading")
    return None


def rule_meaning(r, entries=None):
    """{'yes', 'no', 'basis', 'quality'} for one Canadian division row, or None
    when the rules cannot read its subject (the session judge is offered it)."""
    entry = (entries or {}).get(str(r.get("key")))
    chamber = r.get("chamber") or cas.chamber_of(r.get("key"))
    got = _senate(r, entry) if chamber == "senate" else _commons(r, entry)
    if got and len(got["yes"]) > 300:
        return None
    return got


def kind_words(r, entries=None):
    """The rules' reading of the kind of vote, for the judge's queue."""
    got = rule_meaning(r, entries)
    return got["basis"].split(": ", 1)[1] if got else "not read by the rules"
