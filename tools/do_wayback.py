#!/usr/bin/env python3
"""The Dominican Cámara's older Actas, from the Internet Archive's copies.

    python3 tools/do_wayback.py --only speeches --since 2012-02-27 --until 2016-12-31

Built 16 December 2026. The Cámara's present system lists sittings from August
2020 (tools/do_chamber.py). Its old site served every document under a number,
and the Internet Archive kept well over a thousand of those; each was opened, and the
ones that are a sitting's whole Acta are listed in config/do_actas_copies.yaml.
They are laid out like today's Actas and are read by the same reader, with one
more way of introducing a speaker ('al diputado X, quien expresó: “').

The day is the one on the Acta's first page; with none, nothing is stored. The
speakers sat before the store's roster, which starts in 2020, so each keeps the
name as printed: no member is joined, and the party is config/former_members.yaml's
if it has the term. The votes are totals only, with no names, and are not read.

Exit codes as every chamber collector: 0, 3 (stored with gaps), 1.
"""

from __future__ import annotations

import os
import re
import sys

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import do_chamber as do  # noqa: E402
from src import chamber_store as cs  # noqa: E402
from src.http import FetchError  # noqa: E402

HOST = "web.archive.org"
LIST = os.path.join(ROOT, "config", "do_actas_copies.yaml")
# The Chamber's own address as the Archive filed it (plain HTTP, port 80): it is only
# the key of the capture, and the fetch itself goes to web.archive.org over https,
# so it is passed in like the other Wayback readers' {url}, not written as a literal.
ORIGINAL = "{0}://www.camaradediputados.gob.do:80/serve/listfile_download.aspx?id={{0}}&num=1".format("http")
RAW = "https://web.archive.org/web/{0}id_/{1}"


def copy_url(stamp, n):
    """The raw Wayback copy of the Chamber file `n` captured at `stamp`."""
    return RAW.format(stamp, ORIGINAL.format(n))
MONTHS = {m: i for i, m in enumerate(("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
                                      "septiembre", "octubre", "noviembre", "diciembre"), 1)}
_DAY = re.compile(r"\bdel dia\b.{0,60}?\((\d{1,2})\)\s*de\s+([a-z]+)\s+del?\s+((?:19|20)\d\d)")
INTRO = re.compile(do._INTRO.pattern.replace(r"(?:quien\s+", r"(?:,?\s*quien(?:,[^:“”;]{0,60},)?\s+", 1).replace(
    r"{3,200}?)\s+(?:", r"{3,200}?)\s*(?:(?<=\s)|(?=,\s*quien))(?:", 1), re.I)

_TURN = re.compile(r"\s+(?:agotó|tomó|hizo|solicitó|en\s+(?:su\s+turno|uso))\b")      # 'X agotó un turno en el que expresó'


def printed_day(text):
    """The sitting's day, from the Acta's first page."""
    m = _DAY.search(" ".join(do.fold(text).split())[:2500])
    if not m or m.group(2) not in MONTHS:
        return None
    return "{0}-{1:02d}-{2:02d}".format(m.group(3), MONTHS[m.group(2)], int(m.group(1)))


def turns(text):
    """The Acta's turns that name who spoke: 'el diputado presidente' alone is
    whoever presides, never a speaker."""
    out = []
    for t in do.acta_turns(text, INTRO):
        name = _TURN.split(t["name"])[0].strip()
        if name:
            out.append(dict(t, name=name))
    return out


def copies(path=LIST):
    """[(the day it is listed under, the site's number, the capture)], newest first."""
    with open(path, encoding="utf-8") as fh:
        rows = yaml.safe_load(fh)["actas"]
    return sorted(((str(day), int(n), str(stamp)) for n, stamp, day in rows), reverse=True)


def speeches(run):
    until = run.until or run.today
    listed = [c for c in copies() if run.since <= c[0] <= until]
    todo = [c for c in listed if do.due(run.conn, "cd/copia/{0}".format(c[1]))]
    run.log("  [copies] {0} Acta(s) copied {1} to {2}; {3} to read".format(len(listed), run.since, until, len(todo)))
    for i, (day, n, stamp) in enumerate(todo):
        if run.out_of_time("Actas", len(todo) - i):
            return
        url = copy_url(stamp, n)
        try:
            text = do.pdf_text(run.client.get_bytes(url, do.FEED, "acta-copia-{0}".format(n),
                                                    timeout=do.TIMEOUT, archive=False))
        except (FetchError, OSError, ValueError) as exc:
            run.gap("Acta {0} of {1}, the Internet Archive's copy: {2}".format(n, day, str(exc)[:120]))
            continue
        except Exception as exc:                    # noqa: BLE001 - a broken PDF is a gap
            run.gap("Acta {0} of {1}: no text ({2})".format(n, day, str(exc)[:80]))
            continue
        if printed_day(text) != day:
            run.gap("Acta {0}: its first page says {1}, the list {2}; not stored".format(n, printed_day(text), day))
            continue
        do.process(run, "cd/copia/{0}".format(n), day, url, "Acta de la sesión del {0}".format(day), "acta", turns(text), [])


def configure(client):
    if hasattr(client, "set_host_throttle"):
        client.set_host_throttle(HOST, 4.0)


if __name__ == "__main__":
    sys.exit(cs.main(do.CC, {"speeches": speeches}, doc=__doc__, configure=configure))
