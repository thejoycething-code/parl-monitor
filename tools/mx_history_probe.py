#!/usr/bin/env python3
"""ONE-OFF SCOPING PROBE (5 December 2026, thread "Restore Mexico speeches and
questions"): how far back can the Chamber's speeches (the Crónica) and
proposiciones (the Gaceta's Anexo III) be read? Runs on GitHub's runners only
(the Chamber refuses UK addresses). Read-only: no store, no commit; prints a
summary and the raw archive is uploaded as an artifact. Delete once sized.

    python3 tools/mx_history_probe.py --raw-dir data/raw
"""

from __future__ import annotations

import argparse
import collections
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import mx_chamber as mc  # noqa: E402
import mx_gaceta as mg  # noqa: E402
from src.agendas import mx as mxa  # noqa: E402
from src.http import FetchError  # noqa: E402

FEED = "mx-history-probe"
# One ordinary sitting day in each spring and autumn period, LXIV to LXVI.
GACETA_DAYS = ("2018-10-02", "2019-04-02", "2019-10-01", "2020-03-03", "2020-10-06",
               "2021-04-06", "2021-10-05", "2022-04-05", "2022-10-04", "2023-03-07",
               "2023-10-03", "2024-04-02", "2024-10-01")


def leg_of(iso):
    return 64 if iso < "2021-09-01" else 65 if iso < "2024-09-01" else 66


def day_url(iso):
    """mxa.day_url for any legislature (it is fixed to the current one)."""
    return mxa.day_url(iso).replace("/Gaceta/{0}/".format(mxa.LEGISLATURE),
                                    "/Gaceta/{0}/".format(leg_of(iso)))


def get(client, url, slug):
    try:
        return mc.decode(client.get_bytes(url, FEED, slug))
    except FetchError as exc:
        print("  [fail] {0}: {1}".format(url, str(exc)[:120]))
        return None


def cronica(client):
    print("== Crónica (speeches)")
    home = get(client, mc.CRONICA, "home")
    if home is None:
        return
    pages = mc.frames(home, mc.CRONICA) + mc.index_links(home, mc.CRONICA)
    seen, docs = set(), {}
    for i, url in enumerate(pages[:8]):
        if url in seen:
            continue
        seen.add(url)
        page = get(client, url, "page-{0}".format(i))
        if page is None:
            continue
        got = mc.document_links(page, url)
        docs.update(got)
        print("  {0}: {1} dated document(s){2}".format(
            url, len(got), " {0} to {1}".format(min(got.values()), max(got.values())) if got else ""))
        undated = [(u, t) for u, t in mc.links(page, url) if not mc.date_of(u, t)]
        for u, t in undated[:80]:
            print("    link: {0} | {1}".format(u, t[:80]))
    years = collections.Counter(d[:4] for d in docs.values())
    print("  documents by year: {0}".format(dict(sorted(years.items()))))


def gaceta(client):
    print("== Gaceta (proposiciones, Anexo III)")
    for iso in GACETA_DAYS:
        url = day_url(iso)
        page = get(client, url, "day-{0}".format(iso))
        if page is None:
            continue
        anexos = mxa.anexos(page)
        third = [(c, h, t) for c, h, t in anexos if c == "III"]
        line = "  {0}: {1} anexo(s); III: {2}".format(
            iso, len(anexos), "{0} ({1})".format(third[0][1], (third[0][2] or "")[:60]) if third else "none")
        if third and third[0][1].endswith(".html"):
            ipage = get(client, mg.BASE + third[0][1], "day-{0}-III".format(iso))
            if ipage is not None:
                n = len(mg.proposiciones(ipage, iso, mg.BASE + third[0][1]))
                subs = mg.sub_pages(ipage)
                line += "; {0} proposición(es) on the page, {1} group page(s)".format(n, len(subs))
        print(line)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    args = ap.parse_args(argv)
    client = mc.make_client(args.raw_dir)
    cronica(client)
    gaceta(client)
    return 0


if __name__ == "__main__":
    sys.exit(main())
