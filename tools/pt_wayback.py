#!/usr/bin/env python3
"""Portugal: the plenary's full record from the Internet Archive's copies.

    python3 tools/pt_wayback.py --only speeches --term XII --since 2011-06-20 --until 2015-10-22

Built 15 December 2026. debates.parlamento.pt has answered a browser check
since December, which is never defeated, so no past legislature's Diário could
be read; the Assembleia's open data gives summaries in its place from the XIII
on (tools/pt_chamber.py, interventions) but holds none for the XI and the XII.
The Internet Archive took the same pages years before the check: of the XII's
460 issues in its index, 338 have their full text ("?sft=true", any other
parameter beside it leaves the text whole).

The reading, the ids ('XII/1/003') and the address a speech keeps are
pt_chamber's, so an issue read here is never read or stored again there. Of an
issue's copies the largest is read. It must hold its pages from 1 on without a
hole and the sitting's close ("Está encerrada a sessão.", or the hour and the list of
absentees); a copy that
does not is a gap, and the issue stays unread. A day the store already holds
the Assembleia's summaries for is left alone: the two would tell one speech twice.

Exit codes as every chamber collector: 0, 3 (stored with gaps), 1.
"""

from __future__ import annotations

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import pt_chamber as pc  # noqa: E402
from src import chamber_store as cs  # noqa: E402
from src.http import FetchError  # noqa: E402

HOST = "web.archive.org"
CDX = ("https://web.archive.org/cdx/search/cdx?url=debates.parlamento.pt/catalogo/r3/dar/01/{0}/&matchType=prefix"
       "&filter=statuscode:200&filter=urlkey:.*sft=true.*&fl=timestamp,original,length")
COPY = "https://web.archive.org/web/{0}id_/{1}"
_LINE = re.compile(r"^(\d{14}) (https?://\S*(/catalogo/r3/dar/01/(\d+)/(\d+)/(\d+)/(\d{4}-\d\d-\d\d))\?\S*) (-?\d+)$")
_PAGES = re.compile(r'class="waypointMarker" data-page="(\d+)"')
# Or, however the chair put it, the hour and then the lists printed after a sitting.
_CLOSED = re.compile(r"(?i)\bencerrad[ao]\s+(?:a\s+|os?\s+)?(?:sessão|reunião|trabalhos)|\bencerrar\s+a\s+(?:sessão|reunião)|"
                     r"\bencerrados\s+os\s+(?:nossos\s+)?trabalhos|"
                     r"\bEram?\s[^.]{3,60}\.\s+(?:Deputados\s+(?:que|não)|Declaraç|Presenças\s+e\s+faltas)")


def copies(listing):
    """[(date, path, session, issue, address of the largest copy)], oldest first."""
    best = {}
    for line in listing.splitlines():
        m = _LINE.match(line.strip())
        if m:
            ts, url, path, _leg, ses, num, date, size = m.groups()
            if int(size) > best.get((ses, num), (-1,))[0]:
                best[(ses, num)] = (int(size), date, path, COPY.format(ts, url))
    return sorted((date, path, ses, num, copy) for (ses, num), (_n, date, path, copy) in best.items())


def whole(page, text):
    """None, or what the copy lacks."""
    numbers = [int(n) for n in _PAGES.findall(page or "")]
    if not numbers or numbers != list(range(1, len(numbers) + 1)):
        return "its pages are not whole"
    return None if _CLOSED.search(text) else "the sitting is not closed in it"


def speeches(run):
    roman = pc.leg_of(run)
    until = run.until or run.today
    listing = run.client.get_text(CDX.format(pc.LEG_NUM[roman]), pc.DAR_FEED, "copies-" + roman,
                                  archive=False, timeout=180)
    listed = [c for c in copies(listing) if run.since <= c[0] <= until]
    if not listed:
        run.gap("the Internet Archive lists no copy of the Diário of the {0}".format(roman))
        return
    told = {d for (d,) in run.conn.execute("SELECT DISTINCT date FROM pt_speeches WHERE speech_id LIKE 'int:%'")}
    todo = [c for c in listed if c[0] not in told
            and cs.read_state(run.conn, pc.CC, "{0}/{1}/{2}".format(roman, c[2], c[3]))[1] != "read"]
    run.log("  [copies] {0} issue(s) of the {1} copied; {2} to read".format(len(listed), roman, len(todo)))
    for i, (date, path, ses, num, copy) in enumerate(todo):
        if run.out_of_time("Diário issues", len(todo) - i):
            return
        doc_id = "{0}/{1}/{2}".format(roman, ses, num)
        try:
            page = run.client.get_text(copy, pc.DAR_FEED, "copy-{0}-{1}-{2}".format(roman, ses, num),
                                       archive=False, timeout=180)
        except FetchError as exc:
            run.gap("Diário {0}, the Internet Archive's copy: {1}".format(doc_id, str(exc)[:100]))
            continue
        text = pc.dar_text(page)
        lacks = whole(page, text)
        if lacks:
            run.gap("Diário {0} ({1}), the Internet Archive's copy: {2}".format(doc_id, date, lacks), permanent=True)
            continue
        pc.dar_issue(run, doc_id, date, pc.DAR + path, text)
        if not run.dry_run:
            run.conn.commit()


def configure(client):
    if hasattr(client, "set_host_throttle"):
        client.set_host_throttle(HOST, 4.0)


if __name__ == "__main__":
    sys.exit(cs.main(pc.CC, {"speeches": speeches}, doc=__doc__, configure=configure))
