#!/usr/bin/env python3
"""ONE-OFF SCOPING PROBE (18 November 2026: Chris, "Fetch me 2009-18").

SITL has no pages for the LXI-LXIII (2009-18): every request 404s. The
Gaceta's vote tables for those years print party totals, and each total is a
button of a POST form (action /voto6N/.../*.php3, fields evento, nomtit and
lola[<column><sense>]) that should answer with the deputies' names. This asks,
for each legislature, the first vote table and two of its buttons, through
the collector's own client (robots.txt honoured, raw archived), and prints
what came back. Read-only: no store, no commit. Delete once the reader is
built (.github/workflows/mx-gaceta-probe.yml with it).
"""
import os
import re
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import mx_rollcalls as mxr  # noqa: E402
from src.http import FetchError  # noqa: E402


def show(label, text, n=90):
    print("----- {0} ({1} chars)".format(label, len(text)))
    lines = [ln for ln in text.splitlines() if ln.strip()]
    for ln in lines[:n]:
        print(ln[:300])


def main():
    client = mxr.make_client()
    index = mxr.decode(client.get_bytes(mxr.GACETA + "/gp_votaciones.html", mxr.FEED,
                                        "probe-gaceta-votaciones"))
    for leg in (63, 62, 61):
        hrefs = list(mxr.gaceta_lists(index, "Votaciones", leg))
        print("===== legislature {0}: {1} vote list(s): {2}".format(leg, len(hrefs), hrefs[:4]))
        if not hrefs:
            continue
        lst = mxr.decode(client.get_bytes(mxr.GACETA + hrefs[0], mxr.FEED,
                                          "probe-list-{0}".format(leg)))
        tablas = re.findall(r'href="([^"]*tabla[^"]+\.php3)"', lst)
        print("  {0} tabla link(s), first: {1}".format(len(tablas), tablas[:3]))
        if not tablas:
            show("list page", lst, 40)
            continue
        href = urllib.parse.urljoin(mxr.GACETA + hrefs[0], tablas[0])
        page = mxr.decode(client.get_bytes(href, mxr.FEED, "probe-tabla-{0}".format(leg)))
        form = re.search(r'<form[^>]*action="([^"]+)"', page, re.I)
        hidden = dict(re.findall(r'<INPUT TYPE="HIDDEN" NAME="([^"]+)" VALUE="([^"]*)"', page, re.I))
        buttons = re.findall(r'<input type="submit" name="(lola\[\d+\])" value="(\d+)"', page, re.I)
        print("  form action: {0}; hidden: {1}; {2} button(s): {3}".format(
            form and form.group(1), sorted(hidden), len(buttons), buttons[:12]))
        if not form or not buttons:
            show("tabla", page, 60)
            continue
        action = urllib.parse.urljoin(href, form.group(1))
        # Two buttons: the first party column's favor, and a contra if any.
        picks = [b for b in buttons if not b[0].startswith("lola[1")][:1]
        picks += [b for b in buttons if b[0].endswith("2]") and not b[0].startswith("lola[1")][:1]
        for name, value in picks:
            fields = dict(hidden)
            fields[name] = value
            try:
                text = client.post_form(action, fields, mxr.FEED,
                                        "probe-post-{0}-{1}".format(leg, re.sub(r"\D", "", name)),
                                        archive=True, encoding="latin-1")
            except FetchError as exc:
                print("  POST {0} {1}: FAILED {2}".format(action, name, exc.cause))
                continue
            show("POST {0} {1}={2}".format(action, name, value), text, 90)
    return 0


if __name__ == "__main__":
    sys.exit(main())
