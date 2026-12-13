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

# "Yeas (13)", and on 12 June and 5 December 2018 "(Yeas 16)".
_HEAD = re.compile(r"^[ \t]*\(?(Yeas|Nays)[ \t]*\(?(\d{1,2})\)[ \t]*$", re.M | re.I)
# "=====PAGE" is what prov_fetch.pdf_text puts between pages: a list of names
# runs on over it ("Yeas (18)" at the foot of a page, 22 November 2018).
_PAGE_LINE = re.compile(r"^(?:=====PAGE|JOURNAL\s+OF\s+THE\s+LEGISLATIVE\s+ASSEMBLY|\d{1,4}|"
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


def _looks_like_entry(s):
    return bool(_ENTRY.match(s) or _ROLE.match(s)
                or re.match(r"^(?:Hon\.\s+)?[A-Z][A-Za-z'’.\-]*(?:\s+[A-Z][A-Za-z'’.\-]*){1,4}\s*\(", s))


def _entries_after(text, pos, limit):
    """(names, end) for the member lines after a 'Yeas (N)' head, to the next
    head or the first line that is not an entry. A line whose '(' is not
    closed runs on to the next, unless the next is itself an entry (the
    Journal sometimes drops the ')': "Hon. Doug Currie (Education, Early
    Learning and Culture", 7 April 2016)."""
    names, carry, end = [], "", None
    lines = text[pos:limit].splitlines(True)
    at = pos + len(lines[0]) if lines else pos
    for raw in lines[1:]:
        here, at = at, at + len(raw)
        s = " ".join(raw.split())
        if not s:
            continue
        if _PAGE_LINE.match(s):
            continue
        if carry:
            if _looks_like_entry(s) or _HEAD.match(s):
                names.append(carry + ")")
                carry = ""
            else:
                s, carry = carry + " " + s, ""
        if _HEAD.match(s):
            end = here
            break
        if s.count("(") > s.count(")"):
            carry = s
            continue
        if not _ENTRY.match(s):
            end = here
            break
        names.append(s)
    if carry:
        names.append(carry + ")")
    return names, (end if end is not None else at)


def parse(text):
    """[division]: {seq, yeas, nays, yea_labels, nay_labels, abs_labels,
    result, question, motion_text, problem}, in the order the Journal
    prints them. yeas/nays are the PRINTED totals. A division is a
    'Yeas (N)' or 'Nays (N)' head, with the other side's head when it
    follows straight after the first side's names; what is said before the
    first head is the question."""
    text = text or ""
    heads = list(_HEAD.finditer(text))
    groups, i = [], 0
    while i < len(heads):
        h = heads[i]
        names, end = _entries_after(text, h.start(), heads[i + 1].start() if i + 1 < len(heads) else len(text))
        group = [(h, names)]
        if i + 1 < len(heads):
            nxt = heads[i + 1]
            gap = text[end:nxt.start()]
            gap = "\n".join(l for l in gap.splitlines() if l.strip() and not _PAGE_LINE.match(" ".join(l.split())))
            if nxt.group(1).lower() != h.group(1).lower() and not gap.strip():
                names2, end = _entries_after(text, nxt.start(),
                                             heads[i + 2].start() if i + 2 < len(heads) else len(text))
                group.append((nxt, names2))
                i += 1
        groups.append((group, end))
        i += 1
    out = []
    prev_end = 0
    for group, end in groups:
        first = group[0][0]
        sides = {"yeas": None, "nays": None}
        labels = {"yeas": [], "nays": []}
        for h, names in group:
            sides[h.group(1).lower()] = int(h.group(2))
            labels[h.group(1).lower()] = names
        after = text[end:end + 1500]
        word = re.search(r"resolved\s+in\s+the\s+(Negative|Affirmative)|\b(carried|defeated|lost|negatived|"
                         r"passed|adopted)\b", after, re.I)
        result = None
        if word:
            w = (word.group(1) or word.group(2)).lower()
            result = "defeated" if w in ("negative", "defeated", "lost", "negatived") else "carried"
        before = text[max(prev_end, first.start() - 3000):first.start()]
        prev_end = end
        heading = list(re.finditer(r"(?:Motion\s+(?:No\.\s*)?\d+\s*\([^)]{3,200}\)|\(Bill\s+No\.\s*\d+\)|"
                                   r"Motion\s+\(No\.\s*\d+\))", before))
        question = " ".join(heading[-1].group(0).split()) if heading else None
        bill = re.findall(r"\(Bill\s+No\.\s*(\d{1,3})\)", before)
        motion = re.findall(r"Motion\s+(?:\(No\.\s*)?(\d{1,3})", before)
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
            "problem": None if (labels["yeas"] or labels["nays"]) else "no names under Yeas or Nays"})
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
    if not m:
        return s.strip(), None, minister
    # A district is hyphenated ("Summerside-Wilmot"); a portfolio printed
    # without "Hon." ("Robert Henderson (Health and Wellness)") is not one.
    district = re.sub(r"\s*[–—-]\s*", "-", m.group(2).strip())
    return m.group(1).strip(), (district if "-" in district else None), minister


def name_parts(full):
    """'Bradley G. Trivers' -> ('Bradley', 'Trivers'); initials dropped."""
    toks = [t for t in (full or "").split() if not re.fullmatch(r"[A-Z]\.", t)]
    if len(toks) < 2:
        return None, None
    return toks[0], toks[-1]


def _near(a, b):
    """One letter changed, added, dropped, or two neighbours swapped."""
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        diff = [i for i in range(len(a)) if a[i] != b[i]]
        return len(diff) == 1 or (len(diff) == 2 and diff[1] == diff[0] + 1
                                  and a[diff[0]] == b[diff[1]] and a[diff[1]] == b[diff[0]])
    short, long_ = (a, b) if len(a) < len(b) else (b, a)
    return any(long_[:i] + long_[i + 1:] == short for i in range(len(long_)))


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
        if not hits:
            # A misprinted surname ("McIssac", 20 December 2017): the ONE
            # stored member with the same first name and a surname one
            # letter or one swap away.
            hits = sorted({k for k, sg, ss in self.stored
                           if (pn.fold(sg).split() or [""])[0] == g and _near(pn.fold(ss), pn.fold(surname))})
            if len(hits) == 1:
                return hits[0], how + "; surname misprinted"
            hits = [] if len(hits) != 1 else hits
        if len(hits) == 1:
            return hits[0], how
        if len(hits) > 1:
            return None, "ambiguous: {0}".format(", ".join(hits))
        key = self.slug("{0} {1}".format(given, surname))
        self.new[key] = {"key": key, "name": "{0} {1}".format(given, surname), "given": given,
                         "surname": surname, "riding": district}
        return key, how + "; new member"


def parse_date(text):
    # "LEDNESDAY, 10 JULY 2019" is the Journal's own misprint.
    head = (text or "")[:600]
    m = re.search(r"\b(?:MONDAY|TUESDAY|[WL]EDNESDAY|THURSDAY|FRIDAY|SATURDAY),?\s+(\d{1,2})\s+([A-Z]+),?\s+(\d{4})",
                  head, re.I)
    # "TUESDAY, NOVEMBER 17 2015". Whichever form the page prints first is the
    # sitting's: "Journals for Friday, 27 November, 2015 were adopted" follows it.
    m2 = re.search(r"\b(?:MONDAY|TUESDAY|[WL]EDNESDAY|THURSDAY|FRIDAY|SATURDAY),?\s+([A-Z]+)\s+(\d{1,2}),?\s+(\d{4})",
                   head, re.I)
    if m2 and (not m or m2.start() < m.start()):
        day, month, year = m2.group(2), m2.group(1), m2.group(3)
    elif m:
        day, month, year = m.group(1), m.group(2), m.group(3)
    else:
        return None
    months = ("january", "february", "march", "april", "may", "june", "july", "august", "september",
              "october", "november", "december")
    if month.lower() not in months:
        return None
    return datetime.date(int(year), months.index(month.lower()) + 1, int(day)).isoformat()
