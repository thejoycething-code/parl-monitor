"""Northwest Territories bills as they are moved in Hansard (16 December 2026).

The Assembly's website lists bills from the 19th Assembly on. Before it we
held only the bills a vote or the site happened to name: none of 2010 to
2012, six of about a hundred of 2013 to 2015. Every reading is moved in the
same words, and we hold the Hansard of every sitting day since 2010:

    HON. GLEN ABERNETHY: Thank you, Mr. Speaker. I move, seconded by the
    honourable Member for Tu Nedhe, that Bill 29, Human Tissue Donation Act,
    be read for the first time.
    MR. SPEAKER: ... Bill 29 has had first reading and is ready for second
    reading. ---Carried

The mover of first reading is the bill's sponsor, or, where that was not
moved on the floor (the 20th Assembly does not), the mover of second. A reading counts only when
the House's answer follows it; a notice of motion is not a reading. Nothing
is requested from any site.
"""

from __future__ import annotations

import collections
import re

from src.ingest.prov_pe_hansard_bills import same

_PAGE = re.compile(r"=====PAGE[^\n]*|\n\s*(?:Page\s+\d+\s+)?NORTHWEST TERRITORIES HANSARD[^\n]*|\n[^\n]*"
                   r"NORTHWEST TERRITORIES HANSARD\s*(?:Page\s+\d+)?[^\n]*")
_MOTION = re.compile(
    r"\bI\s+move,?\s+seconded\s+by\s+(?:(?!\bthat\s+Bill\b).){3,120}?,?\s*that\s+Bill\s+(\d{1,3})\s*[,:]?\s+"
    r"((?:(?!\bBill\s+\d|\bI\s+move\b|\bMR\. SPEAKER\b).){4,260}?)\s*,?\s*be\s+(?:now\s+)?read\s+(?:for\s+)?(?:the\s+|a\s+)?"
    r"(first|second|third)\s+time", re.I | re.S)
_LABEL = re.compile(r"\b((?:HON\.|MR\.|MRS\.|MS\.|MISS|Hon\.|Mr\.|Mrs\.|Ms\.|Miss)\s+[A-Z][\w.'’\-]*(?:\s+[A-Z][\w.'’\-]*){0,3}):")
_NEXT = re.compile(r"\bI\s+move\b", re.I)


def _name(label):
    """'HON. GLEN ABERNETHY' -> 'Hon. Glen Abernethy'."""
    def word(w):
        if re.match(r"^Mc[A-Z]{2,}$", w):       # "VINCE McKAY"
            return w[:3] + w[3:].lower()
        if not w.isupper() or len(w.strip(".")) < 2 or "." in w[:-1]:
            return w
        w = "-".join(p.capitalize() for p in w.split("-"))
        return re.sub(r"^(Mc|O['’])([a-z])", lambda m: m.group(1) + m.group(2).upper(), w)
    return " ".join(word(w) for w in label.split())


def heard(text):
    """[(number, title, stage, status, mover)] of a day's Hansard."""
    flat = re.sub(r"\s+", " ", _PAGE.sub(" ", text or ""))
    out = []
    for m in _MOTION.finditer(flat):
        rest = flat[m.end():m.end() + 60000]
        nxt = _NEXT.search(rest)
        answer = rest[:nxt.start()] if nxt else rest
        which = m.group(3).lower()
        done = re.search(r"\bhas\s+(?:now\s+)?(?:had|been\s+read)\b[^.]{0,30}\b" + which + r"|-{2,}\s*Carried|motion\s+is\s+carried", answer, re.I)
        lost = re.search(r"-{2,}\s*Defeated|motion\s+is\s+defeated", answer, re.I)
        if not done and not lost:
            continue
        labels = _LABEL.findall(flat[max(0, m.start() - 1500):m.start()])
        who = labels[-1] if labels else None
        if who and "SPEAKER" in who.upper():
            who = None
        title = re.sub(r"(?<=\d)\s*-\s*(?=\d)", "-", m.group(2))
        title = re.sub(r"^(?:entitled|the)\s+(?=An Act)", "", title.strip(" ,.:"), flags=re.I)
        out.append((m.group(1), title, which.title() + " Reading",
                    "defeated" if lost and (not done or lost.start() < done.start()) else "passed",
                    _name(who) if who else None))
    return out


def _letters(name):
    return re.sub(r"[^a-z]", "", (name or "").lower())


def _rejoined(title, words):
    """"Expen ditures" closed up: two pieces, one of them no word of any other
    title, that together are a word of several."""
    out = []
    for w in title.split():
        if out and words[out[-1] + w] >= 3 and min(words[out[-1]], words[w]) <= 2:
            out[-1] += w
        else:
            out.append(w)
    return " ".join(out)


def collate(days):
    """{(legislature, session, number): {title, sponsor, stages}} from
    [(legislature, session, date, heard)]. The title is the one moved most
    often, spelt with the fewest stray spaces ("Elect ions"); a mover's name is
    spelt as it most often is ("Rober T McLeod")."""
    titles = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    stages, mover = collections.defaultdict(dict), {}
    for leg, sess, date, lines in sorted(days, key=lambda d: d[2]):
        for number, title, stage, status, who in lines:
            key, t = (leg, sess, number), same(title)
            titles[key][t][title] += 1
            # read again on a later day (a reading rescinded, a motion lost and moved anew): the last counts
            stages[key][(t, stage)] = {"stage": stage, "date": date, "status": status}
            if who and stage != "Third Reading":
                mover.setdefault((key, t), {}).setdefault(stage, who)
    mover = {k: v.get("First Reading") or v["Second Reading"] for k, v in mover.items()}
    best, words = {}, collections.Counter(w for by in titles.values() for c in by.values() for t in c for w in t.split())
    for who, _n in collections.Counter(mover.values()).most_common():
        best.setdefault(_letters(who), who)
    out = {}
    for key, by in titles.items():
        t, spelt = max(by.items(), key=lambda x: sum(x[1].values()))
        out[key] = {"title": _rejoined(min(spelt, key=lambda s: (s.count(" "), -spelt[s])), words),
                    "sponsor": best.get(_letters(mover.get((key, t)))),
                    "heard": sum(spelt.values()),
                    "stages": sorted((v for (o, _s), v in stages[key].items() if o == t), key=lambda v: v["date"])}
    return out
