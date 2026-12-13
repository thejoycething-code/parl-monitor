"""Prince Edward Island: recorded divisions the Clerk reads out by office and
riding (11 December 2026).

The Hansards of 2010-14 and 2020-22 print no YEAS / NAYS lists. After "[The
bells were rung]" the Speaker asks each side to rise and the Clerk names the
members standing in a sentence:

    Speaker: Hon. members, those voting against the motion, please stand.
    Clerk: The hon. Member from Montague-Kilmuir, the hon. Minister of
    Fisheries and Communities, ... and the hon. Member from Morell-Donagh.

The Clerk may be interrupted and take the list up again ("Clerk: - the hon.
Member from ..."). A riding names its member through the day's roster; an
office names whoever the same Hansard shows answering to it ("Speaker: The
hon. Minister of Finance. Ms. Compton: ..."), or, for the Premier and the
party leaders, config/prov_pe_roles.yaml. A label nobody answers to stays
unresolved, and the division untrusted. PEI prints no totals: the counts are
the Clerk's lists, as for the later YEAS / NAYS days (prov_pe.ROLL_NOTE).
"""

from __future__ import annotations

import datetime
import re
from collections import Counter

import yaml

from src import prov_names as pn
from src.ingest import prov_pe_journal as pj

_BELLS = re.compile(r"\[\s*(?:The\s+)?bells?\s+(?:were|was)\s+rung\s*\]", re.I)
# The Speaker's call to one side: "those voting against the motion, please
# stand", "Those members not wishing to support the motion please rise",
# "All those voting for the motion, please stand".
_CALL = re.compile(r"(?P<said>(?:those|all|anyone|members)\b[^:]{0,200}?\bplease\s+(?:rise|stand)\b)", re.I | re.S)
_NAY_WORDS = re.compile(r"\b(?:against|not\s+wishing|oppos\w*|not\s+support\w*|not\s+in\s+favou?r|voting\s+nay)", re.I)
_LABEL = re.compile(r"^(?:[A-Z][A-Za-z.'’\-]*\s){0,4}?[A-Z][A-Za-z.'’\-]*\s*(?:\([^)]*\))?:", re.M)
# "Clerk:", "Clerk Assistant and Clerk of Committees:" (13 May 2014).
_CLERK = re.compile(r"^(?:Committee\s+)?Clerk(?:\s+Assistant)?(?:\s+and\s+Clerk\s+of\s+Committees)?\s*:\s*", re.M)
_PAGE = re.compile(r"^=====PAGE\s*\n(?:HANSARD[^\n]*\n|\s*\n|\d{1,5}\s*\n)*", re.M)
_RESULT = re.compile(r"\b(carried|passed|carries|adopted|defeated|lost|fails|negatived)\b", re.I)


def _flat(text):
    """Page breaks out, lines joined; a word split at a hyphen across lines
    ("Montague-\\nKilmuir") kept whole."""
    s = _PAGE.sub("", text or "")
    s = re.sub(r"-\s*\n\s*", "-", s)
    return " ".join(s.split())


def labels(sentence):
    """'The hon. Member from X, the hon. Premier and the hon. Minister of A
    and B.' -> ['Member from X', 'Premier', 'Minister of A and B']."""
    s = _flat(sentence).strip().lstrip("–—-").strip()
    # The list ends at its full stop: what follows is the Clerk speaking
    # ("... Summerside-South Drive. For the members attending virtually, I'm
    # just going to ask you ...", 1 March 2022).
    end = re.search(r"(?<!\bhon)(?<!\bHon)(?<!\bSt)(?<!\bDr)(?<!\bMr)(?<!\bMs)\.\s+(?=[A-Z][a-z]+\s+[a-z])", s)
    if end:
        s = s[:end.start()]
    s = s.rstrip(".–—- ").strip()
    s = re.sub(r"(?:(?<=\s)|^)\d{3,5}\s+", "", s)        # a page number left in the run
    # A new member starts at "the hon." (after a comma, a semicolon, a dash
    # or "and"), or at "the Member from" after a comma or semicolon; "and
    # the Minister of Justice" without "hon." is the same member's second
    # portfolio (24 November 2020).
    sep = r"(?:[,;]|\s[–—](?:\s*[–—])*)?\s*(?:\band\s+)?"
    parts = re.split(sep + r"(?=\bthe\s+hon\.)|(?:[,;])\s*(?:and\s+)?(?=\bthe\s+Member\s+(?:from|for)\b)", s,
                     flags=re.I)
    out = []
    for p in parts:
        p = re.sub(r"^(?:\d{1,5}\s+)?(?:the\s+)?(?:hon\.\s*)?", "", p.strip(), flags=re.I).strip(" ,.;–—-")
        p = re.sub(r"-\s+", "-", p)
        if p:
            out.append(p)
    return out


def _clerk_list(text, start, stop):
    """The Clerk's names after a call: the next Clerk turn (none if the
    Speaker speaks first), and, while a turn ends broken off with a dash,
    the Clerk's next turn too, members' asides passed over. (sentence, end)."""
    parts, pos, end = [], start, start
    while True:
        clerk = _CLERK.search(text, pos, stop)
        if not clerk:
            break
        between = text[pos:clerk.start()]
        if re.search(r"^Speaker\s*:", between, re.M) and (not parts or _CALL.search(between)):
            break
        nxt = _LABEL.search(text, clerk.end(), stop)
        chunk = text[clerk.end():nxt.start() if nxt else stop]
        parts.append(chunk)
        pos = end = nxt.start() if nxt else stop
        if not _flat(chunk).rstrip().endswith(("–", "—", "-")):
            break
    return " ".join(parts), end


def parse(text):
    """[division] in prov_pe.parse_votes' shape, labels as printed (office or
    riding), one per '[The bells were rung]' that the Clerk answers."""
    text = text or ""
    bells = list(_BELLS.finditer(text))
    out = []
    for i, b in enumerate(bells):
        stop = bells[i + 1].start() if i + 1 < len(bells) else min(len(text), b.end() + 15000)
        lists = {"Yea": [], "Nay": []}
        heard = set()
        last = b.end()
        calls = [c for c in _CALL.finditer(text, b.end(), stop)][:4]
        for j, call in enumerate(calls):
            side = "Nay" if _NAY_WORDS.search(call.group("said")) else "Yea"
            if side in heard:
                break                                  # the next division's calls
            heard.add(side)
            limit = calls[j + 1].start() if j + 1 < len(calls) else stop
            sentence, end = _clerk_list(text, call.end(), limit)
            if sentence:
                lists[side] += labels(sentence)
                last = end
            if len(heard) == 2:
                break
        if not (lists["Yea"] or lists["Nay"]):
            continue
        after = text[last:last + 1500]
        said = re.search(r"Speaker\s*:\s*(.{0,300})", after, re.S)
        word = _RESULT.search(said.group(1)) if said else None
        result = None if not word else (
            "defeated" if word.group(1).lower() in ("defeated", "lost", "fails", "negatived") else "carried")
        before = text[max(0, b.start() - 6000):b.start()]
        moved = list(re.finditer(r"I\s+move[^.]{0,40}?that\s[^.]{5,500}\.", before, re.S))
        question = " ".join(moved[-1].group(0).split()) if moved else None
        look = text[max(0, b.start() - 60000):b.start()]
        bills = list(re.finditer(r"\bBill\s+(?:No\.\s*)?(\d{1,3})\b", look))
        motions = list(re.finditer(r"\bMotion\s+(?:No\.\s*)?(\d{1,3})\b", look))
        bill = bills[-1].group(1) if bills else None
        if motions and (not bills or motions[-1].start() > bills[-1].start()):
            bill = None
            question = question or "Motion {0}".format(motions[-1].group(1))
        q = (question or "") + " " + " ".join(before[-1500:].split())
        stage = ("Third Reading" if re.search(r"read\s+a\s+third\s+time|third\s+reading", q, re.I) else
                 "Second Reading" if re.search(r"read\s+a\s+second\s+time|second\s+reading", q, re.I) else None)
        out.append({
            "seq": len(out) + 1, "yeas": len(lists["Yea"]), "nays": len(lists["Nay"]),
            "yea_labels": lists["Yea"], "nay_labels": lists["Nay"], "abs_labels": [],
            "question": question, "motion_text": " ".join(before[-2500:].split()),
            "result": result, "stage": stage, "bill_number": bill,
            "vote_on": "amendment" if re.search(r"\bamendment\b", question or "", re.I) else "motion",
            "problem": None})
    return out


_RECOGNISED = re.compile(
    r"^Speaker\s*:\s*(?:The\s+)?hon\.\s+(?P<office>(?:Minister|Premier|Deputy\s+Premier|Leader|Government|Opposition)"
    r"[^:.]{0,160}?)\.\s*\n(?:\s*\n|=====PAGE[^\n]*\n|HANSARD[^\n]*\n|\d{1,5}\s*\n)*"
    r"\s*(?P<label>(?:Mr\.|Ms\.|Mrs\.|Dr\.|Premier|Hon\.)\s*[A-Z][A-Za-z'’\-]+(?:\s[A-Z][A-Za-z'’\-]+)?)\s*:",
    re.M)
# An office is capitalised words joined by "of", "and", "the" and commas:
# "Minister of Fisheries, Aquaculture and Rural Development", never "...
# speaking to the bill".
_OFFICE_WORDS = re.compile(r"^(?:[A-Z][A-Za-z'’\-]*|of|and|the|for)(?:,?\s+(?:[A-Z][A-Za-z'’\-]*|of|and|the|for))*$")


def office_key(office):
    return pn.fold(re.sub(r"[^A-Za-z ]+", " ", _flat(office))).replace(" ", "")


def recognised(text):
    """[(office key, surname)]: each time the Speaker recognises an office
    and a member answers to it."""
    out = []
    for m in _RECOGNISED.finditer(text or ""):
        office = _flat(m.group("office"))
        if _OFFICE_WORDS.match(office):
            out.append((office_key(office), m.group("label").split()[-1]))
    return out


def learn_offices(dated, date, days=3):
    """{office key: surname} on `date`, from [(date, text)]: who answered to
    the office on the `days` nearest days it was recognised, when that is at
    least three quarters of the times it was recognised, and at least twice
    (an acting minister answers now and then). A cabinet changes within a session (Transportation
    and Infrastructure had three ministers in the 66th Assembly), so the
    whole session often has no one holder."""
    at = datetime.date.fromisoformat(date)
    seen = {}
    for day, text in dated:
        for office, surname in recognised(text):
            seen.setdefault(office, {}).setdefault(day, Counter())[surname] += 1
    out = {}
    for office, by_day in seen.items():
        away = {d: abs((datetime.date.fromisoformat(d) - at).days) for d in by_day}
        close = [d for d in by_day if away[d] <= 120] or list(by_day)
        close = sorted(close, key=lambda d: (away[d], d))
        # The vote's own day first: who answered to the office in the House
        # that day is who was called by it (an acting minister on the days
        # around it hid Mark McLane, Finance, November 2022). Then the
        # nearest days, then three times as many.
        for near in ([d for d in close if not away[d]], close[:days], close[:3 * days]):
            counts = sum((by_day[d] for d in near), Counter())
            if not counts:
                continue
            surname, n = counts.most_common(1)[0]
            if n >= 2 and n >= 0.75 * sum(counts.values()):
                out[office] = surname
                break
    return out


def load_offices(path=pj.ROLES):
    """[(office key, from, to, name)] of config/prov_pe_roles.yaml `offices`."""
    with open(path, encoding="utf-8") as f:
        rows = (yaml.safe_load(f) or {}).get("offices") or []
    return [(office_key(r["office"]), str(r["from"]), str(r["to"]), r["name"]) for r in rows]


class SpokenResolver:
    """A roll-call label -> member key: 'Member from <riding>' by the day's
    roster; an office by who answered to it in the session's Hansards
    nearest the day (learn_offices) or, for the Premier and party leaders,
    config/prov_pe_roles.yaml. resolve_all() leaves unresolved any two
    labels of one division that would name the same member."""

    def __init__(self, members, texts, date, roles=None):
        self.members = members
        self.date = date
        self.roles = pj.load_roles() if roles is None else roles
        self.offices = learn_offices(texts, date)
        self.dated = {k: name for k, start, end, name in load_offices() if start <= date < end}

    def _by(self, field, value):
        want = pn.fold(value or "").replace(" ", "").replace("-", "")
        hits = {m["key"] for m in self.members
                if pn.fold(m.get(field) or "").replace(" ", "").replace("-", "") == want}
        return hits.pop() if len(hits) == 1 else None

    def resolve(self, label):
        flat = " ".join((label or "").split())
        m = re.match(r"(?i)member\s+(?:from|for)\s+(.+)$", flat)
        if m:
            key = self._by("riding", m.group(1))
            return (key, "riding (the day's roster)") if key else (
                None, "unknown: no member for {0!r} on the day's roster".format(m.group(1)))
        # "Premier and Minister of Justice and Public Safety" (27 November 2015)
        name = pj.role_holder(self.roles, re.sub(r"(?i)^(premier)\s+and\s.*$", r"\1", flat), self.date)
        if name:
            key = self._by("name", name)
            if key:
                return key, "office (config/prov_pe_roles.yaml)"
        want = office_key(flat)
        if want in self.dated:
            key = self._by("name", self.dated[want])
            if key:
                return key, "office (config/prov_pe_roles.yaml)"
        hits = {s for k, s in self.offices.items() if k == want}
        if not hits:
            # The Clerk names the whole portfolio ("Minister of Finance and
            # Deputy Premier"); the Speaker may recognise only its first part.
            hits = {s for k, s in self.offices.items()
                    if len(k) >= 16 and (want.startswith(k) or k.startswith(want))}
        if not hits:
            # Two portfolios of one minister, the Speaker recognising either
            # ("Minister of Agriculture and Land and the Minister of Justice
            # and Public Safety", 24 November 2020).
            parts = re.split(r"(?i)\s+and\s+(?:the\s+)?(?=minister\s+of\b)", flat)
            if len(parts) > 1:
                hits = {s for k, s in self.offices.items() if k in {office_key(p) for p in parts}}
        if len(hits) == 1:
            key = self._by("surname", hits.pop())
            if key:
                return key, "office (answered to it in the session's Hansards)"
        return None, "unknown: nobody answered to {0!r} that session".format(flat)

    def resolve_all(self, labels):
        got = [self.resolve(l) for l in labels]
        keys = Counter(k for k, _ in got if k)
        return [(None, "unknown: {0} would be named twice".format(k)) if k and keys[k] > 1 else (k, how)
                for k, how in got]
