#!/usr/bin/env python3
"""Colombia: the Congress election of March 2026 (Senate and House),
from the Hugging Face copy of the Registraduría's escrutinio file
(22 November 2026: Chris, "Build it from the mirror").

    python3 tools/co_congress_hf.py --data DIR            # DIR holds the copy's data/ folder
    python3 tools/co_congress_hf.py --data DIR --dry-run  # sum and print, store nothing

WHY. The Registraduría's Observatorio publishes the Congress 2026
mesa-a-mesa zip (521 MB), but its server cuts the download off after about
100 seconds, and on 19 November 2026 the Registraduría refused any IP or
User-Agent exception (RNEC-E-2026-240006): official channels only. We do not
work around their server.

THE SOURCE. ahenaor/colombia-congreso-2026-escrutinio (Hugging Face, built
19 September 2026, CC BY 4.0; huggingface.co robots.txt: Allow /): the
zip's escrutinio file, MMV_CONGRESO_2026/mmvESCRUTINIOCongreso2026/
MMV_9999.csv (9.08 GB), as ZSTD Parquet partitioned by cod_corporacion and
cod_departamento, one row per mesa, list and candidate, joined to the zip's
basic files. Its README says the row count (180,592,545) and the vote sum
(41,679,780) match the source at every step, and that the 996/997/998
special-vote names were not checked against the Registraduría's spec. It is
one person's consolidation, so the job prints each list's national votes
for a check against the CNE's declarations before the page trusts it. We
credit the Registraduría and the dataset on the page.

WHAT IS READ AND STORED. Only src/latam_elections.CO_HF_COLUMNS: never the
candidates' identity numbers (candidato_cedula), never names or mesas. Each
corporation and circunscripción's lists, blank, null and unmarked votes,
summed nationally, go to latam_election_results as co-2026-senate,
co-2026-house and one event per special circunscripción. The parquet needs
pyarrow, which the Mini's python lacks: jobs/co-congress-hf.sh installs it
into a folder of its own; the summing logic takes plain dicts, so the tests
need no pyarrow.

Exit 0 when stored, 1 when nothing could be read.
"""

from __future__ import annotations

import argparse
import datetime
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import latam_elections as le  # noqa: E402

BATCH = 200_000


def parquet_files(data_dir):
    """Every data_*.parquet under DIR (the copy also holds macOS .DS_Store files)."""
    out = []
    for base, _dirs, files in os.walk(data_dir):
        out += [os.path.join(base, f) for f in files if f.endswith(".parquet")]
    return sorted(out)


def partition(path, name):
    """The value of a hive partition folder (cod_corporacion=001) in PATH, or None."""
    for part in path.replace(os.sep, "/").split("/"):
        if part.startswith(name + "="):
            return part.split("=", 1)[1]
    return None


def parquet_records(paths):
    """Every row's CO_HF_COLUMNS as dicts (pyarrow, imported here only). The
    hive partition folders are not read as columns: corporacion is a column."""
    import pyarrow.parquet as pq                    # the job's own folder; see the docstring
    for path in paths:
        pf = pq.ParquetFile(path)
        have = set(pf.schema_arrow.names)
        cols = [c for c in le.CO_HF_COLUMNS if c in have]
        missing = {"corporacion", "cod_partido", "tipo_registro", "votos"} - have
        if missing:
            raise le.Unreadable("{0} lacks {1}".format(path, sorted(missing)))
        corp_code = partition(path, "cod_corporacion")
        for batch in pf.iter_batches(batch_size=BATCH, columns=cols):
            for rec in batch.to_pylist():
                rec["cod_corporacion"] = corp_code
                yield rec


def report(events, log=print):
    for event, (title, rows) in sorted(events.items()):
        total = sum(r["votes"] for r in rows)
        log("{0}: {1}: {2:,} votes, {3} list(s)".format(event, title, total, sum(r["kind"] == "party" for r in rows)))
        for r in sorted(rows, key=lambda r: -r["votes"])[:20]:
            log("  {0:>12,}  {1:>6}  {2}".format(r["votes"], "{0:.2f}%".format(r["share"]) if r["share"] is not None else "",
                                              r["option"]))


def main(argv=None):
    from src import db
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--data", required=True, help="the copy's data/ folder (its parquet files)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    paths = parquet_files(args.data)
    if not paths:
        print("co-congress-hf: no parquet under {0}".format(args.data))
        return 1
    try:
        events = le.co_congress_events(le.co_congress_sum(parquet_records(paths)))
    except (le.Unreadable, OSError, ValueError) as exc:
        print("co-congress-hf: unreadable: {0}".format(str(exc)[:300]))
        return 1
    report(events)
    print("co-congress-hf: {0} parquet file(s), {1:,} votes in {2} event(s)".format(
        len(paths), sum(r["votes"] for _t, rows in events.values() for r in rows), len(events)))
    if args.dry_run:
        return 0
    conn = le.ensure_schema(db.init_db(db.connect(args.db)))
    stamp = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()
    for event, (title, rows) in events.items():
        le.store(conn, "co", event, le.CO_CONGRESS_DATE, title, rows, le.CO_HF_URL, stamp)
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
