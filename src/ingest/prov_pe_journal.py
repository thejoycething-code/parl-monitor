"""Prince Edward Island: recorded divisions from the Journal of the Legislative Assembly.

Built 11 December 2026 (thread "Fill remaining Canada gaps"; Chris, 10
December: "Assume permission to keep merging and doing all possible to close
gaps"). The Assembly's old website (www.assembly.pe.ca/sittings/<year><season>/
journal/<date>-journal.pdf, November 2015 to July 2019) is gone; the Wayback
Machine kept 148 daily Journals, each on a day whose Hansard is also listed
(config/prov_pe_hansard.yaml, "journals:").

WHY THE JOURNAL. The Hansard prints the Clerk's roll call as bare surnames
and no totals, and before 2024 no members table to read them against. The
Journal prints every division the same way each day:

    7:45 Hon. Mr. Speaker put the Question. A Recorded Division being sought,
    the names were recorded by the Clerk as follows:

    Nays (15)

    Hon. Richard Brown (Workforce and Advanced Learning)
    Hon. Premier
    Janice Sherry (Summerside-Wilmot)
    Leader of the Third Party
    ...
    Yeas (10)
    ...
    Motion was resolved in the Negative.

so each side has a PRINTED TOTAL to check the names against, and each member
a full name: with the district for a private member, the portfolio for a
minister. Four labels name an office, not a person ("Hon. Premier", "Hon.
Leader of the Opposition", "Leader of the Third Party", and the Speaker, who
does not vote): those are read from config/prov_pe_roles.yaml, dated from
public records; an office not covered there on the day stays unknown (the
one-member-unknown rule then applies, src/prov_store.py partial_trust).

A day with a Journal takes its divisions from the Journal; the Hansard's own
roll calls of that day are not stored (prov_pe.read_day).
"""

from __future__ import annotations

import datetime
import os
import re

import yaml

from src import prov_names as pn

ROLES = os.path.join(os.path.dirname(__file__), "..", "..", "config", "prov_pe_roles.yaml")

_TRIGGER = re.compile(r"A\s+Recorded\s+Division\s+being\s+(?:sought|requested|called)", re.I)
_HEAD = re.compile(r"^[ \t]*(Yeas|Nays)[ \t]*\((\d{1,2})\)[ \t]*$", re.M | re.I)
_PAGE_LINE = re.compile(r"^(?:JOURNAL\s+OF\s+THE\s+LEGISLATIVE\s+ASSEMBLY|\d{1,4}|"
                        r"(?:MONDAY|TUESDAY|WEDNESDAY|THURSDAY|FRIDAY|SATURDAY),?\s+\d{1,2}\s+[A-Z]+,?\s+\d{4})$", re.I)
_ENTRY = re.compile(r"^(?:Hon\.\s+)?(?:Dr\.\s+|Mr\.\s+|Mrs\.\s+|Ms\.\s+)?"
                    r"(?:(?:Hon\.\s+)?(?:Premier|Leader\s+of\s+the\s+(?:Opposition|Third\s+Party)|"
                    r"(?:Deputy\s+)?Speaker)"
                    r"|[A-Z][A-Za-z'’.\-]*(?:\s+[A-Z][A-Za-z'’.\-]*){1,4}\s*\([^)]*\))$")
_ROLE = re.compile(r"^(?:Hon\.\s+)?(?:Mr\.\s+)?(Premier|Leader\s+of\s+the\s+Opposition|Leader\s+of\s+the\s+Third\s+Party|"
                   r"(?:Deputy\s+)?Speaker)$", re.I)
ROLE_KEYS = {"premier": "premier", "leader of the opposition": "leader_of_the_opposition",
             "leader of the third party": "leader_of_the_third_party", "speaker": "speaker",
             "deputy speaker": "deputy_speaker"}


def _entries_after(text, pos, limit):
    """The member lines after a 'Yeas (N)' head, to the next head or the
    first line that is not an entry. A line opened with '(' and not closed
    runs on to the next ("Hon. Doug Currie (Health and Wellness; Family\n
    and Human Services)")."""
    names, carry = [], ""
    for line in text[pos:limit].splitlines()[1:]:
        s = " ".join(line.split())
        if not s:
            continue
        if carry:
            s, carry = carry + " " + s, ""
        if _PAGE_LINE.match(s):
            continue
        if _HEAD.match(s):
            break
        if s.count("(") > s.count(")"):
            carry = s
            continue
        if not _ENTRY.match(s):
            break
        names.append(s)
    return names


def parse(text):
    """[division]: {seq, yeas, nays, yea_labels, nay_labels, abs_labels,
    result, question, motion_text, problem}, in the order the Journal
    prints them. yeas/nays are the PRINTED totals."""
    text = text or ""
    trigs = list(_TRIGGER.finditer(text))
    out = []
    for i, trig in enumerate(trigs):
        end = trigs[i + 1].start() if i + 1 < len(trigs) else len(text)
        window_end = min(end, trig.end() + 8000)
        heads = [h for h in _HEAD.finditer(text, trig.end(), window_end)][:2]
        if not heads:
            continue
        sides = {"yeas": None, "nays": None}
        labels = {"yeas": [], "nays": []}
        for k, h in enumerate(heads):
            side = h.group(1).lower()
            if sides[side] is not None:
                break
            limit = heads[k + 1].start() if k + 1 < len(heads) else window_end
            sides[side] = int(h.group(2))
            labels[side] = _entries_after(text, h.start(), limit)
        after = text[heads[-1].end():window_end]
        word = re.search(r"resolved\s+in\s+the\s+(Negative|Affirmative)|\b(carried|defeated|lost|negatived|"
                         r"passed|adopted)\b", after, re.I)
        result = None
        if word:
            w = (word.group(1) or word.group(2)).lower()
            result = "defeated" if w in ("negative", "defeated", "lost", "negatived") else "carried"
        before = text[max(0, trig.start() - 3000):trig.start()]
        heading = list(re.finditer(r"(?:Motion\s+(?:No\.\s*)?\d+\s*\([^)]{3,200}\)|\(Bill\s+No\.\s*\d+\)|"
                                   r"Motion\s+\(No\.\s*\d+\))", before))
        question = " ".join(heading[-1].group(0).split()) if heading else None
        bill = re.findall(r"\(Bill\s+No\.\s*(\d{1,3})\)", before)
        motion = re.findall(r"Motion\s+(?:\(No\.\s*)?(\d{1,3})", before)
        problems = [s for s in ("yeas", "nays") if sides[s] is None]
        out.append({
            "seq": len(out) + 1,
            "yeas": sides["yeas"] if sides["yeas"] is not None else 0,
            "nays": sides["nays"] if sides["nays"] is not None else 0,
            "yea_labels": labels["yeas"], "nay_labels": labels["nays"], "abs_labels": [],
            "result": result, "question": question,
            "bill_number": bill[-1] if bill and (not motion or before.rfind("Bill No") > before.rfind("Motion")) else None,
            "motion_text": " ".join(before[-2500:].split()),
            "stage": ("Third Reading" if re.search(r"read\s+a\s+third\s+time|third\s+reading", before[-800:], re.I)
                      else "Second Reading" if re.search(r"read\s+a\s+second\s+time|second\s+reading", before[-800:], re.I)
                      else None),
            "vote_on": "amendment" if re.search(r"\bamendment\b", before[-600:], re.I) else "motion",
            # A side the Journal prints no head for had nobody standing.
            "problem": None})
        if problems and not (labels["yeas"] or labels["nays"]):
            out[-1]["problem"] = "no names under Yeas or Nays"
    return out


def load_roles(path=ROLES):
    """{role: [(start, end, name)]} from config/prov_pe_roles.yaml."""
    try:
        with open(path, encoding="utf-8") as fh:
            data = yaml.safe_load(fh) or {}
    except FileNotFoundError:
        return {}
    out = {}
    for role, spans in (data.get("roles") or {}).items():
        out[role] = [(str(s["from"]), str(s["to"]) if s.get("to") else None, s["name"]) for s in spans or []]
    return out


def role_holder(roles, label, date):
    """The name holding the office a label names on `date`, or None."""
    m = _ROLE.match(" ".join((label or "").split()))
    if not m:
        return None
    role = ROLE_KEYS.get(" ".join(m.group(1).lower().split()))
    for start, end, name in roles.get(role, []):
        if start <= date and (end is None or date < end):
            return name
    return None


def split_entry(label):
    """'Hon. Richard Brown (Workforce and Advanced Learning)' ->
    ('Richard Brown', 'Workforce and Advanced Learning', True)."""
    s = " ".join((label or "").split())
    minister = s.startswith("Hon.")
    s = re.sub(r"^(?:Hon\.\s+)?(?:Dr|Mr|Mrs|Ms)\.?\s+", "", re.sub(r"^Hon\.\s+", "", s))
    m = re.match(r"^(.*?)\s*\(([^)]*)\)$", s)
    return ((m.group(1).strip(), m.group(2).strip(), minister) if m else (s.strip(), None, minister))


def name_parts(full):
    """'Bradley G. Trivers' -> ('Bradley', 'Trivers'); initials dropped."""
    toks = [t for t in (full or "").split() if not re.fullmatch(r"[A-Z]\.", t)]
    if len(toks) < 2:
        return None, None
    return toks[0], toks[-1]


class JournalResolver:
    """A Journal label -> a prov_members key: the one stored Prince Edward
    Island member with that surname whose given name agrees (the same first
    name, or one the start of the other: 'Brad'/'Bradley'); else the key the
    full name makes, which the caller stores. An office is first turned into
    its holder's name (config/prov_pe_roles.yaml)."""

    def __init__(self, stored, roles, date, slug):
        self.stored, self.roles, self.date, self.slug = stored, roles, date, slug
        self.new = {}

    def resolve(self, label):
        holder = role_holder(self.roles, label, self.date)
        if _ROLE.match(" ".join((label or "").split())):
            if not holder:
                return None, "unknown: no holder of {0!r} on {1} in config/prov_pe_roles.yaml".format(label, self.date)
            full, district = holder, None
            how = "office holder (config/prov_pe_roles.yaml)"
        else:
            full, district, minister = split_entry(label)
            if minister:
                district = None
            how = "full name (the Journal)"
        given, surname = name_parts(full)
        if not surname:
            return None, "unknown: {0!r} is not a name".format(label)
        g = pn.fold(given)
        hits = sorted({k for k, sg, ss in self.stored if pn.fold(ss) == pn.fold(surname)
                       and (pn.fold(sg).split() or [""])[0][:3] == g[:3]
                       and (pn.fold(sg).split()[0].startswith(g) or g.startswith(pn.fold(sg).split()[0]))})
        if len(hits) == 1:
            return hits[0], how
        if len(hits) > 1:
            return None, "ambiguous: {0}".format(", ".join(hits))
        key = self.slug("{0} {1}".format(given, surname))
        self.new[key] = {"key": key, "name": "{0} {1}".format(given, surname), "given": given,
                         "surname": surname, "riding": district}
        return key, how + "; new member"


def parse_date(text):
    m = re.search(r"\b(?:MONDAY|TUESDAY|WEDNESDAY|THURSDAY|FRIDAY|SATURDAY),?\s+(\d{1,2})\s+([A-Z]+),?\s+(\d{4})",
                  (text or "")[:600], re.I)
    if not m:
        return None
    months = ("january", "february", "march", "april", "may", "june", "july", "august", "september",
              "october", "november", "december")
    if m.group(2).lower() not in months:
        return None
    return datetime.date(int(m.group(3)), months.index(m.group(2).lower()) + 1, int(m.group(1))).isoformat()
