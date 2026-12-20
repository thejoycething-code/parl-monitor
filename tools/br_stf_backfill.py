#!/usr/bin/env python3
"""Brazil's Supremo Tribunal Federal: collegiate judgments (acórdãos) back to
2010 (20 December 2026, thread "Close and merge more data gaps").

br_rulings held only what the weekly Informativo STF reported since June
2026, and the Informativo's index has failed to load since 12 December. The
Court's jurisprudence search answers openly (no challenge, no login):

    POST https://jurisprudencia.stf.jus.br/api/search/search
    {"query": {"bool": {"filter": [{"term": {"base": "acordaos"}},
               {"range": {"julgamento_data": {"gte": ..., "lte": ...}}}]}},
     "size": 250, "from": n, "sort": [...], "_source": [...]}

Every acórdão of the Plenário and both Turmas, with its case ("ADPF 442",
"HC 124306"), judgment date, formation and ementa (the official headnote).
About 10,000 a year; read a month at a time, 250 a request, 2 s apart (about
800 requests for 2010-2026).

WHAT IS STORED: the Plenário's judgments on our ground (areas other than 11
alone), and a Turma's only on a strong (tier 1) match outside drug law
(keep()), classified on the case, the ementa and any tese, so the store
gains a few hundred rows, not 170,000. Key 'br:stf:<the search's id>' (sjur...), which
the Informativo's keys ('br:ADI 7.512/AM') never collide with. Held rows
are left as they are; re-running is safe.

    python3 tools/br_stf_backfill.py [--since 2010-01] [--until 2026-12] [--dry-run]
"""

from __future__ import annotations

import argparse
import calendar
import datetime
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import courts, db  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

CC = "br"
API = "https://jurisprudencia.stf.jus.br/api/search/search"
COURT = "Supremo Tribunal Federal"
SOURCE = "jurisprudencia.stf.jus.br (acórdãos)"
PAGE = 250
FIELDS = ["titulo", "julgamento_data", "orgao_julgador", "ementa_texto", "inteiro_teor_url",
          "documental_tese_texto", "acordao_ata", "processo_classe_processual_unificada_extenso"]
FEED = "br-courts"


def body(first, last, offset):
    return {"query": {"bool": {"filter": [
        {"term": {"base": "acordaos"}},
        {"range": {"julgamento_data": {"gte": first, "lte": last}}}]}},
        "size": PAGE, "from": offset, "track_total_hits": True,
        "sort": [{"julgamento_data": "asc"}, {"id": "asc"}], "_source": FIELDS}


def post(client, payload, slug, tries=3, pause=10):
    """One search request through src/http.py; a POST is not retried there,
    so a failed page is tried again here (the search is read-only)."""
    for i in range(tries):
        try:
            return client.post_json(API, json.dumps(payload), FEED, slug, archive=False, timeout=90)
        except FetchError:
            if i == tries - 1:
                raise
            time.sleep(pause * (i + 1))


def row_of(hit):
    s = hit.get("_source") or {}
    case = (s.get("titulo") or "").strip()
    ementa = (s.get("ementa_texto") or "").strip()
    tese = s.get("documental_tese_texto")
    if isinstance(tese, list):
        tese = " ".join(t for t in tese if t)
    summary = " | ".join(x for x in (tese and "Tese: " + tese.strip(), ementa) if x) or None
    kind = s.get("processo_classe_processual_unificada_extenso") or ""
    return {"ruling_key": "br:stf:" + hit["_id"], "court": COURT, "kind": "ruling",
            "case_no": case or None, "date": (s.get("julgamento_data") or "")[:10] or None,
            "title": "{0}: {1}".format(case, kind.title()) if kind else case,
            "summary": summary, "decision": (s.get("acordao_ata") or "").strip() or None,
            "formation": s.get("orgao_julgador"), "url": s.get("inteiro_teor_url"),
            "source": SOURCE}


def months(since, until):
    y, m = int(since[:4]), int(since[5:7])
    while (y, m) <= (int(until[:4]), int(until[5:7])):
        last = calendar.monthrange(y, m)[1]
        yield "{0:04d}-{1:02d}-01".format(y, m), "{0:04d}-{1:02d}-{2:02d}".format(y, m, last)
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def classify(tax, row):
    return courts.classify(tax, row["title"], row["summary"])


def keep(row, areas, tier):
    """The Plenário's judgments on our ground; a Turma's only on a strong
    (tier 1) match outside drug law alone. The Turmas decide thousands of
    habeas corpus a year whose headnotes cite the drugs law (Lei 11.343) or
    a defendant's pregnancy; HC 124306 (abortion, Primeira Turma, 2016)
    still passes."""
    if not courts.on_ground(areas):
        return False
    if (row.get("formation") or "").lower().startswith("tribunal pleno"):
        return True
    return tier == 1 and not set(areas) <= {11, 15}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--since", default="2010-01")
    ap.add_argument("--until", default=datetime.date.today().isoformat()[:7])
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--pause", type=float, default=2.0)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    today = datetime.date.today().isoformat()
    tax = courts.load_taxonomy(CC)
    conn = db.init_db(db.connect(":memory:" if args.dry_run else args.db))
    client = HttpClient(raw_dir=args.raw_dir, throttle=args.pause)
    read = new = 0
    per_year, gaps = {}, []
    for first, last in months(args.since, args.until):
        offset, total = 0, None
        while total is None or offset < total:
            try:
                reply = post(client, body(first, last, offset),
                             "stf-acordaos-{0}-{1}".format(first[:7], offset))
            except (FetchError, ValueError) as exc:
                gaps.append("{0} from {1}: {2}".format(first[:7], offset, str(exc)[:140]))
                break
            hits = (reply.get("result") or {}).get("hits") or {}
            total = (hits.get("total") or {}).get("value") or 0
            batch = hits.get("hits") or []
            if not batch:
                break
            read += len(batch)
            for hit in batch:
                row = row_of(hit)
                areas, _terms, tier = classify(tax, row)
                if not keep(row, areas, tier):
                    continue
                if conn.execute("SELECT 1 FROM br_rulings WHERE ruling_key=?",
                                (row["ruling_key"],)).fetchone():
                    continue
                fresh, _ = courts.upsert(conn, CC, row, tax, today)
                new += fresh
                per_year[first[:4]] = per_year.get(first[:4], 0) + fresh
            offset += len(batch)
        conn.commit()
        if first.endswith("-12-01"):
            print("  {0}: {1} read so far, {2} on our ground stored".format(first[:4], read, new),
                  flush=True)
    for g in gaps:
        conn.execute("INSERT INTO gaps (edition, feed, detail) VALUES (?,?,?)",
                     (today, "br-courts", "STF acórdãos backfill " + g))
    conn.commit()
    print("br-stf backfill: {0} acórdão(s) read, {1} on our ground stored; per year {2}; "
          "{3} gap(s){4}".format(read, new, dict(sorted(per_year.items())), len(gaps),
                                 " (dry run, nothing stored)" if args.dry_run else ""))
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
