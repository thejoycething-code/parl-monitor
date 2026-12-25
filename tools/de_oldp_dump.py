#!/usr/bin/env python3
"""Open Legal Data's bulk download of German court decisions (Hugging Face,
openlegaldata/court-decisions-germany), cut down to the Bundesverfassungsgericht.

Open Legal Data's robots.txt asks bulk readers to take this download rather
than its API (25 December 2026). The dataset is gated: the account behind
HF_TOKEN must have accepted its terms (Chris did, 25 December 2026, on the
project's account). The files are parquet, one folder per decision year; this
tool downloads the years asked for, keeps only court id 3 (BVerfG), and writes
one gzipped JSON line per decision with the API record's fields, for
src/court_sources/de.py to read through DE_OLDP_DUMP:

    HF_TOKEN=... PYTHONPATH=~/runner/pylib/de-oldp python3 tools/de_oldp_dump.py \\
        --years 2010-2026 --out data/raw/de-oldp/bverfg.jsonl.gz

pyarrow is needed only here, on the Mini, from its own folder (it is not a
project dependency). Parquet files are kept in --cache so a re-run downloads
nothing.
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import sys
import urllib.request

REPO = "openlegaldata/court-decisions-germany"
API = "https://huggingface.co/api/datasets/{0}/tree/main/{1}?recursive=true"
FILE = "https://huggingface.co/datasets/{0}/resolve/main/{1}"
CONFIG = "dump-20260520"
BVERFG = 3
FIELDS = ("id", "slug", "date", "file_number", "type", "ecli", "content",
          "created_date", "updated_date")


def get(url, token, dest=None):
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + token,
                                               "User-Agent": "parl-monitor (CitizenGO)"})
    with urllib.request.urlopen(req, timeout=600) as r:
        if dest is None:
            return r.read()
        tmp = dest + ".part"
        with open(tmp, "wb") as fh:
            while True:
                b = r.read(1 << 20)
                if not b:
                    break
                fh.write(b)
        os.replace(tmp, dest)


def years(spec):
    a, _, b = spec.partition("-")
    return range(int(a), int(b or a) + 1)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--years", default="2010-2026")
    ap.add_argument("--out", required=True)
    ap.add_argument("--cache", default=os.path.expanduser("~/runner/cache/de-oldp"))
    args = ap.parse_args(argv)
    token = os.environ.get("HF_TOKEN")
    if not token:
        sys.exit("HF_TOKEN is not set")
    import pyarrow.parquet as pq  # noqa: E402  (the Mini's own folder)
    os.makedirs(args.cache, exist_ok=True)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    n = 0
    tmp = args.out + ".part"
    with gzip.open(tmp, "wt", encoding="utf-8") as out:
        for y in years(args.years):
            listing = json.loads(get(API.format(REPO, "{0}/year={1}".format(CONFIG, y)), token))
            for f in listing:
                if f.get("type") != "file" or not f["path"].endswith(".parquet"):
                    continue
                dest = os.path.join(args.cache, f["path"].replace("/", "_"))
                if not (os.path.exists(dest) and os.path.getsize(dest) == f.get("size")):
                    print("  downloading", f["path"], round(f.get("size", 0) / 1e6), "MB", flush=True)
                    get(FILE.format(REPO, f["path"]), token, dest)
                pf = pq.ParquetFile(dest)
                for batch in pf.iter_batches(columns=list(FIELDS) + ["court"], batch_size=2000):
                    for rec in batch.to_pylist():
                        if (rec.get("court") or {}).get("id") != BVERFG:
                            continue
                        out.write(json.dumps({k: rec.get(k) for k in FIELDS}, ensure_ascii=False) + "\n")
                        n += 1
            print("  year", y, "done;", n, "BVerfG decisions so far", flush=True)
    os.replace(tmp, args.out)
    print(n, "BVerfG decisions written to", args.out)


if __name__ == "__main__":
    main()
