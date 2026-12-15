#!/usr/bin/env python3
"""Ecuador: the plenary's minutes from the Internet Archive's copies.

    python3 tools/ec_wayback.py --only speeches --since 2009-07-31 --until 2023-05-17

Built 15 December 2026: the Asamblea's own archive (tools/ec_chamber.py)
answered 502 for most of two days. The Internet Archive holds some 220 of its
plenary minutes, 2009 to 2021, at their own addresses. A file's folder is its
checksum, which is the id ec_chamber stores it under, so a sitting read here is
never read or stored again when the archive is back, nor the other way round.

Only files named as the plenary's are read ('AN-09-11-083.pdf'): the same
catalogue holds committees' minutes ('2._Acta_de_la_sesi__n_No._2023-2025-045'
is the Justice committee's) and attendance lists under other names. The day is the one
printed on the minutes' first page, else the one in the file's name, and it must
fall in the term the name gives; with neither, nothing is stored.

Some captures stop at exactly 5 MB. Of a file's captures the largest is read,
and a copy without a PDF's last line is refused: stored as read, it would keep
the whole file out for good.

Exit codes as every chamber collector: 0, 3 (stored with gaps), 1.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import ec_chamber as ec  # noqa: E402
from src import chamber_store as cs  # noqa: E402
from src.http import FetchError  # noqa: E402

HOST = "web.archive.org"
CDX = ("https://web.archive.org/cdx/search/cdx?url=archivo.asambleanacional.gob.ec/uploads/&matchType=prefix"
       "&filter=statuscode:200&filter=mimetype:application/pdf&fl=timestamp,original,length")
COPY = "https://web.archive.org/web/{0}id_/{1}"
_FILE = re.compile(r"^(\d{14}) (https?://\S+/([0-9a-f]{64})/(\S+)\.pdf) (-?\d+)$")
_NAME = re.compile(r"^AN-(\d\d)-(\d\d)-(\d{2,3})(?!\d)")
_DAY = re.compile(r"(20\d\d)(\d\d)(\d\d)_?$")


def copies(listing):
    """The plenary's minutes in the archive's list of captures, newest term first."""
    out, sizes = {}, {}
    for line in listing.splitlines():
        m = _FILE.match(line.strip())
        n = m and _NAME.match(m.group(4))
        if not n:
            continue
        a, b, acta = n.groups()
        day = _DAY.search(m.group(4))
        doc_id = "archivo/" + m.group(3)[:16]
        if int(m.group(5)) <= sizes.get(doc_id, -1):
            continue
        sizes[doc_id] = int(m.group(5))
        out[doc_id] = {"id": doc_id, "slug": m.group(4), "acta": acta, "date": None,
                       "filed": ec.listed_date("-".join(day.groups())) if day else None,
                       "term": ("20{0}-05-14".format(a), "20{0}-07-31".format(b)),
                       "copy": COPY.format(m.group(1), m.group(2))}
    return sorted(out.values(), key=lambda e: (e["term"], e["acta"]), reverse=True)


def speeches(run):
    until = run.until or run.today
    listing = run.client.get_bytes(CDX, ec.FEED, "copies-list", archive=False, timeout=ec.TIMEOUT)
    listed = [e for e in copies(listing.decode("utf-8", "replace"))
              if e["term"][0] <= until and e["term"][1] >= run.since]
    todo = [e for e in listed if cs.read_state(run.conn, ec.CC, e["id"]) != (ec.READER, "read")]
    run.log("  [copies] {0} set(s) of minutes copied {1} to {2}; {3} to read".format(
        len(listed), run.since, until, len(todo)))
    if not listed:
        run.gap("the Internet Archive lists no copy of the plenary's minutes")
    roll = ec.Roll(run.conn)
    for i, e in enumerate(todo):
        if run.out_of_time("plenary minutes", len(todo) - i):
            return
        try:
            ec.process(run, e, roll)
        except (ec.TooSlow, FetchError, subprocess.SubprocessError, OSError) as exc:
            run.gap("acta {0} ({1}), the Internet Archive's copy: {2}: {3}".format(
                e["acta"], e["slug"], type(exc).__name__, str(exc)[:120]))


def configure(client):
    if hasattr(client, "set_host_throttle"):
        client.set_host_throttle(HOST, 4.0)


if __name__ == "__main__":
    sys.exit(cs.main(ec.CC, {"speeches": speeches}, doc=__doc__, configure=configure))
