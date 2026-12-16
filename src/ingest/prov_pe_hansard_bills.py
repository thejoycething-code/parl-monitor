"""Prince Edward Island's bills as the Clerk reads them in Hansard
(16 December 2026).

The Assembly's bill pages sit behind a Radware challenge we never work round,
and this week's Orders of the Day list only live bills, so no bill of the
sessions of 2021 to 2025 was held while 18 recorded votes were on one. The
Clerk names every bill at each reading, and Hansard prints it:

    Clerk: An Act to Amend the Audit Act, Bill No. 109, read a first time.
    Clerk: Order No. 2, An Act to Amend the Health Information Act, Bill No.
    3, ordered for third reading.
    Clerk: Bill No. 3, An Act to Amend the Health Information Act, read a
    third time.                                            (2019, 2023 on)

A bill is stored with its title and the readings heard on the days we hold;
one heard on no held day stays unlisted, and the Clerk does not say who
moved it, so there is no sponsor. Nothing is requested from any site.
"""

from __future__ import annotations

import collections
import re

_LINE = re.compile(r"\bClerk:\s*(.{5,420}?)(?=\b(?:Speaker|Clerk|Chair)(?:\s*\([^)]*\))?:|\bMadam\s+Clerk:|$)", re.S)
_PAGE = re.compile(r"=====PAGE|HANSARD PEI LEGISLATIVE ASSEMBLY|PEI LEGISLATIVE ASSEMBLY\s+HANSARD|"
                   r"\b\d{1,2} [A-Z]{3,9} \d{4}\s+\d{1,5}\b")
_NO = r"Bill\s*(?:No\s*[.,]?\s*)?(\d{1,3})"
_FRONT = re.compile(r"^(?:Order\s+No\.?\s*\d+,?\s*)?" + _NO + r"\s*,\s*(.+?)\s*,?\s*(?:has been )?"
                    r"(?:(read)\s+(?:a|for the)\s+(first|second|third)\s+time|ordered for|in committee)", re.I)
_BACK = re.compile(r"^(?:Order\s+No\.?\s*\d+,?\s*)?(.+?)\s*,?\s*\(?" + _NO + r"\)?\s*,?\s*(?:"
                   r"(read)\s+(?:a|for the)\s+(first|second|third)\s+time|ordered for|in committee|as ordered)", re.I)
_TITLE = re.compile(r"^(?:An?|The|[A-Z0-9(])[^?]{3,220}$")


def heard(text):
    """[(number, title, 'First Reading' or None)] of a day's Hansard."""
    flat = re.sub(r"\s+", " ", _PAGE.sub(" ", text or ""))
    out = []
    for m in _LINE.finditer(flat):
        line = m.group(1).strip()
        f, b = _FRONT.match(line), _BACK.match(line)
        if f:
            number, title, read, which = f.groups()
        elif b:
            title, number, read, which = b.groups()
        else:
            continue
        title = title.strip(" ,.")
        if not _TITLE.match(title) or re.search(r"\bBill No\b|\bread a\b|\bmoved\b", title):
            continue
        out.append((number, title, which.title() + " Reading" if read else None))
    return out


def same(title):
    return re.sub(r"[^a-z0-9]", "", re.sub(r"^(?:an?|the)\s+", "", title.lower()))


def collate(days):
    """{(legislature, session, number): {title, heard, stages}} from [(legislature,
    session, date, heard)]. The title heard most often is the bill's, the
    first heard on a tie. "An Act to Amend the Police Act, Bill No. 14" (12
    May 2021) was Bill 114 the day before: a number that ends a longer one of
    the same title, heard no oftener, is a slip and is dropped."""
    titles, stages = collections.defaultdict(collections.OrderedDict), collections.defaultdict(dict)
    for leg, sess, date, lines in sorted(days, key=lambda d: d[2]):
        for number, title, stage in lines:
            key, t = (leg, sess, number), same(title)
            titles[key].setdefault(t, [title, 0])[1] += 1
            if stage:
                stages[key].setdefault((t, stage), date)
    best = {k: max(v.items(), key=lambda x: x[1][1]) for k, v in titles.items()}
    out = {}
    for key, (t, (title, n)) in best.items():
        if any(k[:2] == key[:2] and k[2] != key[2] and k[2].endswith(key[2]) and o == t and m >= n
               for k, (o, (_x, m)) in best.items()):
            continue
        out[key] = {"title": title, "heard": n, "stages": [
            {"stage": s, "date": d, "status": "passed"}
            for (o, s), d in sorted(stages[key].items(), key=lambda x: x[1]) if o == t]}
    return out
