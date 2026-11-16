#!/usr/bin/env python3
"""Slovakia: the 9th term's plenary speeches from December 2024 to January
2026, from the published Hugging Face dataset PiotrSty/nrsr-steno-slovak
(16 November 2026: Chris, "find ways around the new blockers").

    python3 tools/sk_steno_hf.py --parquet FILE --attribution FILE [--since D] [--until D]
    python3 tools/sk_steno_hf.py ... --dry-run          # count, store nothing

WHY. Our 9th-term speeches run to November 2024 (SloPal, then Parlament SR's
public list until its history read stopped) and again from September 2026
(the debate record, then Parlament SR's keyed API, at most 200 records a
week since 16 November 2026, newest first: it cannot reach back). Nothing
covered December 2024 to August 2026. The Kancelária NR SR lets programs
read only www.nrsr.sk/opendata/ (21 October 2026), so we cannot read the
Digital Library's day transcripts ourselves.

THE SOURCE. PiotrSty/nrsr-steno-slovak (Hugging Face, built 5 October 2026;
robots.txt allows /): the NR SR's stenographic day transcripts (DOCX from the
Joint Czech and Slovak Digital Parliamentary Library, nrsr.sk/dl) split into
speeches, 17 December 1998 to 28 January 2026. Probed from the Mac Mini on
16 November 2026. Licence "other", per record LicenseRef-PD-Official: the
builder reads s.5 of the Slovak Copyright Act (185/2015) as leaving verbatim
official transcripts without copyright, and marks that reading as not
counsel-verified. We credit both the NR SR and the dataset on every speech.
Its filters matter for us: speeches under 500 characters were dropped (most
short interventions), so were near duplicates and non-Slovak text; the
README warns that a chair's interjection can be credited to the wrong
speaker.

    data/train-00000-of-00001.parquet   id, text, source, added, created
                                        (the sitting date), token_count,
                                        license, author ("Surname, Name, office")
    artifacts/attribution.jsonl         per id: date, document_id, term,
                                        meeting_nr (often empty), speaker,
                                        license, text_sha256, url (the nrsr.sk/dl
                                        document; read on the Mini 16 Nov 2026)

The parquet needs pyarrow, which the Mini's python lacks: the job
(jobs/sk-steno-backfill.sh) installs it into a folder of its own for this
one-off and nothing else imports it. The rows are read in batches; this
module's logic takes plain dicts, so its tests need no pyarrow.

WHAT IS STORED: speeches on our ground only (taxonomy-sk), dated from --since
(default 2024-12-01, the day after our last Parlament SR history read) to
--until (default: the dataset's end), in sk_speeches as
'nrsr-steno-hf/<dataset id>', the debate label ending in the credit. A
speech is not stored when sk_speeches already holds one by the same member
(or the same speaker string) on the same day from another source. person_id
is the PoslanecID when the speaker's "Surname, Name" is one stored member.

Exit 0 when the window was read, 3 when it stored what it could and recorded
gaps, 1 when nothing was read.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import chamber_store as cs  # noqa: E402

CC = "sk"
FEED = "sk-steno-hf"
DATASET = "PiotrSty/nrsr-steno-slovak"
DATASET_URL = "https://huggingface.co/datasets/" + DATASET
TERM = 9
DEFAULT_SINCE = "2024-12-01"
CREDIT = "NR SR, stenografická správa; dataset PiotrSty/nrsr-steno-slovak"
ID = re.compile(r"^nrsr_steno_sk_(\d+)_(\d+)$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}")
BATCH = 2000


def split_author(author):
    """("Surname, Name", office) from "Surname, Name, office"."""
    parts = [p.strip() for p in (author or "").split(",")]
    if len(parts) < 2 or not parts[0]:
        return (author or "").strip() or None, None
    name = "{0}, {1}".format(parts[0], parts[1]) if parts[1] else parts[0]
    return name, ", ".join(p for p in parts[2:] if p) or None


def load_attribution(lines):
    """{dataset id: {url, meeting, term, date}} from attribution.jsonl lines."""
    out = {}
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            r = json.loads(line)
        except ValueError:
            continue
        rid = r.get("id")
        if not rid:
            continue
        out[rid] = {"url": r.get("source_url") or r.get("url"),
                    "meeting": (r.get("meeting_nr") or r.get("meeting")
                                    or r.get("meeting_number") or r.get("schodza")),
                    "term": r.get("term") or r.get("volebne_obdobie"),
                    "date": r.get("date") or r.get("sitting_date")}
    return out


def row_of(rec, attribution):
    """A dataset record as the reader's row, or None when it has no id or date."""
    rid = str(rec.get("id") or "")
    m = ID.match(rid)
    when = str(rec.get("created") or "")
    att = attribution.get(rid) or {}
    if not DATE.match(when) and DATE.match(str(att.get("date") or "")):
        when = str(att["date"])
    if not m or not DATE.match(when):
        return None
    name, office = split_author(rec.get("author"))
    return {"id": rid, "doc": m.group(1), "date": when[:10], "speaker": name, "office": office,
            "text": (rec.get("text") or "").strip(), "url": att.get("url"),
            "meeting": att.get("meeting"), "term": att.get("term")}


def already_held(conn, row, person_id):
    """True when another source already stored this speaker's speech that day."""
    if person_id:
        hit = conn.execute("SELECT 1 FROM sk_speeches WHERE date = ? AND person_id = ? "
                           "AND speech_id NOT LIKE 'nrsr-steno-hf/%' LIMIT 1",
                           (row["date"], person_id)).fetchone()
        if hit:
            return True
    if row["speaker"]:
        return conn.execute("SELECT 1 FROM sk_speeches WHERE date = ? AND speaker = ? "
                            "AND speech_id NOT LIKE 'nrsr-steno-hf/%' LIMIT 1",
                            (row["date"], row["speaker"])).fetchone() is not None
    return False


def record(row, member, title_areas):
    from sk_chamber import role_of
    term = row["term"] or TERM
    if row["meeting"]:
        label = "{0}. schôdza NR SR ({1}. volebné obdobie)".format(row["meeting"], term)
    else:
        label = "Schôdza NR SR {0} ({1}. volebné obdobie)".format(row["date"], term)
    return {"speech_id": "nrsr-steno-hf/{0}".format(row["id"]),
            "doc_id": "nrsr-steno-hf/{0}".format(row["doc"]),
            "date": row["date"], "chamber": None,
            "debate_id": cs.short_id("nrsr-steno-hf", term, row["meeting"], row["date"]),
            "debate": "{0} [{1}]".format(label, CREDIT),
            "speaker": row["speaker"], "party": member[1] if member else None,
            "role": role_of(row["office"]), "person_id": member[0] if member else None,
            "text": row["text"], "url": row["url"] or DATASET_URL, "title_areas": title_areas}


def read_rows(run, records, attribution, since, until):
    """Store the window's speeches on our ground. Returns (seen, in window, stored, held)."""
    from sk_chamber import roster
    from src.noise import fold
    members = roster(run.conn)
    title = cs.classify_title(run.taxes, "")
    seen = window = held = 0
    for rec in records:
        seen += 1
        row = row_of(rec, attribution)
        if not row or row["date"] < since or (until and row["date"] > until) or not row["text"]:
            continue
        window += 1
        m = cs.classify_speech(run.taxes, row["text"], title)
        if not m:
            continue
        member = members.get(" ".join(fold(row["speaker"] or "").lower().split()))
        if already_held(run.conn, row, member[0] if member else None):
            held += 1
            continue
        run.speech(record(row, member, title.areas), m)
        if not run.dry_run and run.speeches % 200 == 0:
            run.conn.commit()
    return seen, window, run.speeches, held


def parquet_records(path, columns=("id", "text", "created", "author")):
    """The parquet's rows as dicts, batch by batch (pyarrow, imported here only)."""
    import pyarrow.parquet as pq                    # the job's own folder; see the docstring
    for batch in pq.ParquetFile(path).iter_batches(batch_size=BATCH, columns=list(columns)):
        for rec in batch.to_pylist():
            yield rec


def main(argv=None):
    from src import db, drain
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--parquet", required=True)
    ap.add_argument("--attribution", required=True)
    ap.add_argument("--since", default=DEFAULT_SINCE)
    ap.add_argument("--until", default=None)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    today = datetime.date.today().isoformat()
    conn = db.init_db(db.connect(args.db))
    cs.ensure_schema(conn, (CC,))
    with open(args.attribution, encoding="utf-8") as f:
        attribution = load_attribution(f)
    run = cs.Run(CC, conn, None, today, args.since, drain.Budget(86400),
                 cs.load_taxonomies(CC), dry_run=args.dry_run)
    try:
        seen, window, stored, held = read_rows(run, parquet_records(args.parquet), attribution,
                                               args.since, args.until)
    except Exception as exc:                        # noqa: BLE001 - one gap, then stop
        run.gap("nrsr-steno-hf: parquet unreadable: {0}".format(str(exc)[:160]))
        seen = window = stored = held = 0
    if not args.dry_run:
        conn.commit()
    print("sk-steno-hf: {0} record(s) read, {1} in {2}..{3}, {4} stored on our ground, {5} "
          "already held from another source{6}; {7} gap(s).".format(
              seen, window, args.since, args.until or "end", stored, held,
              " (dry run, nothing stored)" if args.dry_run else "", run.gaps))
    conn.close()
    if run.gaps:
        return 3 if seen else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
