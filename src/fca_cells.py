"""One 5CA Comments cell, kept to a size a sheet can hold.

A brief's 5CA sheet (briefs/<slug>-5ca.csv: tools/make_briefs.py,
src/country_briefs.py, tools/de_briefs.py) carried each member's whole
evidence record in one Comments cell, up to 263,000 characters, while Google
Sheets stops a cell at 50,000. The 5CA sheets in the repo came to about 600 MB
(19 November 2026: Chris, "look for more data savings"). The cell now keeps
its evidence items, in the order written (flags first, then newest first), up
to CAP characters, and says how many it left out. The full record stays in the
store and on the member's profile; nothing is deleted from either.

    cap(text)            -> the cell, at most about CAP characters
    compact_csv(path)    -> rewrite one sheet in place; returns bytes saved
"""

from __future__ import annotations

import csv
import io
import os

CAP = 2000
SEP = " | "
TAIL = "{0}+{1} more item{2}: the full record is on the member's profile"


def cap(text, limit=CAP):
    text = text or ""
    if len(text) <= limit:
        return text
    items = text.split(SEP)
    room = limit - len(SEP) - len(TAIL.format("", 99999, "s"))    # the tail always fits
    kept, size = [], 0
    for item in items:
        add = len(item) + (len(SEP) if kept else 0)
        if kept and size + add > room:
            break
        if not kept and len(item) > room:
            item = item[:room - 1].rsplit(" ", 1)[0] + "…"
            add = len(item)
        kept.append(item)
        size += add
    left = len(items) - len(kept)
    if left:
        kept.append(TAIL.format("", left, "" if left == 1 else "s"))
    return SEP.join(kept)


def compact_csv(path, limit=CAP):
    """Cap every over-long cell of a 5CA sheet; 0 when nothing changes."""
    csv.field_size_limit(1 << 30)
    with open(path, encoding="utf-8", newline="") as handle:
        raw = handle.read()
    rows = list(csv.reader(io.StringIO(raw)))
    if not any(len(c) > limit for r in rows for c in r):
        return 0
    buf = io.StringIO()
    w = csv.writer(buf)
    for r in rows:
        w.writerow([cap(c, limit) for c in r])
    out = buf.getvalue()
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(out)
    return len(raw.encode("utf-8")) - len(out.encode("utf-8"))
