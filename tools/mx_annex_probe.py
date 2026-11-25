#!/usr/bin/env python3
"""ONE-OFF SCOPING PROBE (25 November 2026): on 21 days from 2026-06-01 to
2026-10-23 the Gaceta's Anexo III (proposiciones con punto de acuerdo) is a
PDF, not a page, and tools/mx_gaceta.py records a gap. RUNS ON GITHUB'S
RUNNERS ONLY (the Chamber's hosts refuse UK addresses). For a few of those
days it reads the day issue, follows Anexo III, saves the PDF to --out and
prints its page count and the first characters pypdf extracts, so a reader
can be built on real files. No store, no secrets, no commit. Delete once
mx_gaceta.py reads the PDFs.

    python3 tools/mx_annex_probe.py --out "$RUNNER_TEMP/annex"
"""

from __future__ import annotations

import argparse
import io
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import mx_gaceta  # noqa: E402
from src.agendas import mx as mxa  # noqa: E402

DAYS = ("2026-10-23", "2026-09-17", "2026-07-22")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--days", nargs="*", default=list(DAYS))
    args = ap.parse_args(argv)
    os.makedirs(args.out, exist_ok=True)
    import pypdf
    client = mx_gaceta.make_client(os.path.join(args.out, "raw"))
    for iso in args.days:
        page = mxa.decode(client.get_bytes(mxa.day_url(iso), mx_gaceta.FEED, "gaceta-" + iso))
        third = [(c, h, t) for c, h, t in mxa.anexos(page) if c.startswith("III")]
        print("== {0}: anexos III {1}".format(iso, third))
        for code, href, _t in third[:2]:
            if not href.lower().endswith(".pdf"):
                continue
            data = client.get_bytes(mx_gaceta.BASE + href, mx_gaceta.FEED, "gaceta-{0}-{1}-pdf".format(iso, code))
            name = "{0}-{1}.pdf".format(iso.replace("-", ""), code)
            with open(os.path.join(args.out, name), "wb") as f:
                f.write(data)
            reader = pypdf.PdfReader(io.BytesIO(data))
            texts = [(p.extract_text() or "") for p in reader.pages]
            whole = "\n".join(texts)
            print("-- {0}: {1} bytes, {2} pages, {3} chars, 'punto de acuerdo' x{4}".format(
                name, len(data), len(reader.pages), len(whole),
                len(re.findall(r"punto de acuerdo", whole, re.I))))
            print(whole[:3000])
            print("-- last page:")
            print(texts[-1][-1500:] if texts else "")
    return 0


if __name__ == "__main__":
    sys.exit(main())
