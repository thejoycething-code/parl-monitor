#!/usr/bin/env python3
"""Ecuador's Corte Constitucional before 2019, from the Court's own search
service (22 December 2026, thread "Close and merge more data gaps").

    python3 tools/ec_buscador_backfill.py              # the whole register (Mini)
    python3 tools/ec_buscador_backfill.py --max-pages 5 --dry-run

WHY: tools/ec_courts.py reads the Court's WordPress summaries, which start in
June 2019, so ec_rulings held nothing from the earlier Court (2008-19: the
'SIN-CC', 'SEP-CC', 'SCN-CC' sentencias) or the 2019 judgments that never got
a summary post.

THE SOURCE: buscador.corteconstitucional.gob.ec, the Court's public search
page (no sign-in, no CAPTCHA). Its page calls a JSON service:

    POST /buscador-externo/rest/api/sentencia/100_BUSCR_SNTNCIA
    {"dato": base64(urlquote(json(params)))}

answering {"totalFilas": N, "dato": [{"resolucion": {...}}]}, 20 a page
whatever pageSize asks. A full-text word that every ruling holds ('la')
lists the whole register (9,538 rulings on 22 December 2026). Each carries
the ruling's number, decision date (epoch ms, Ecuador time), the Court's
own subject line ('motivo'), its topic tags ('metadatasentencia'), the
operative decision and the judgment PDF in the Court's case system (esacc).

WHAT IS STORED: one row per ruling, key 'ec:<number>' (the key ec_courts.py
gives the same judgment, so the two never double up). A key already held is
LEFT AS IT IS: the WordPress row carries the Court's plain-language summary,
which is better than the subject line. Classified on subject line + tags +
decision. Paging by relevance can shift between requests, so a second word
('de') is walked too and the union kept.

Collect in a lane on the Mini (jobs/ec-buscador-backfill.sh). Re-running is
safe. Exit 3: stored what it could and recorded gaps.
"""

from __future__ import annotations

import argparse
import base64
import datetime
import json
import os
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import courts, db  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

CC = "ec"
FEED = "ec-buscador"
COURT = "Corte Constitucional del Ecuador"
API = ("https://buscador.corteconstitucional.gob.ec/buscador-externo/rest/api/"
       "sentencia/100_BUSCR_SNTNCIA")
PDF = "https://esacc.corteconstitucional.gob.ec/storage/api/v1/10_DWL_FL/"
FICHA = "https://buscador.corteconstitucional.gob.ec/buscador-externo/principal/fichaSentencia?numero="
SOURCE = "buscador.corteconstitucional.gob.ec"
WORDS = ("la", "de")
PAGE_SIZE = 20
MAX_PAGES = 700
THROTTLE_S = 2.0
ECUADOR = datetime.timezone(datetime.timedelta(hours=-5))

PARAMS = {
    "numSentencia": "", "numeroCausa": "", "textoSentencia": "", "motivo": "", "metadata": "",
    "subBusqueda": "", "tipoLegitimado": 0, "legitimados": "", "tipoAcciones": [],
    "materias": [], "intereses": [], "decisiones": [], "jueces": [], "derechoDemandado": [],
    "derechosTratado": [], "derechosVulnerado": [], "temaEspecificos": [], "conceptos": [],
    "fechaNotificacion": "", "fechaDecision": "", "sort": "", "precedenteAprobado": "",
    "precedentePropuesto": "", "tipoNormas": [], "asuntos": [], "analisisMerito": "",
    "novedad": "", "merito": "", "paginacion": {"page": 1, "pageSize": PAGE_SIZE, "total": 0,
                                                "contar": True}}


def body_for(word, page):
    p = json.loads(json.dumps(PARAMS))
    p["textoSentencia"] = word
    p["paginacion"]["page"] = page
    packed = base64.b64encode(urllib.parse.quote(json.dumps(p)).encode()).decode()
    return json.dumps({"dato": packed})


def day(ms):
    if not ms:
        return None
    try:
        return datetime.datetime.fromtimestamp(int(ms) / 1000, ECUADOR).date().isoformat()
    except (TypeError, ValueError, OverflowError, OSError):
        return None


def pdf_url(res):
    for d in res.get("documento") or []:
        if d.get("uuid") and d.get("carpeta"):
            ref = json.dumps({"carpeta": d["carpeta"], "uuid": d["uuid"]}, separators=(",", ":"))
            return PDF + base64.b64encode(ref.encode()).decode()
    return None


def row_from(item):
    res = (item or {}).get("resolucion") or {}
    num = (res.get("numero") or "").strip()
    if not num:
        return None
    motivo = courts.flat(res.get("motivo") or "")
    tags = "; ".join(t.strip() for t in (res.get("metadatasentencia") or "").split(";")
                     if t.strip())
    decision = "; ".join(d.get("resumendecision") or "" for d in res.get("decision") or []
                         if d.get("resumendecision")) or None
    action = ", ".join(sorted({c.get("tipoaccion") for c in res.get("causa") or []
                               if c.get("tipoaccion")}))
    lead = motivo if len(motivo) <= 160 else motivo[:160].rsplit(" ", 1)[0] + "\u2026"
    summary = motivo + ((" Temas: " + tags + ".") if tags else "")
    return {
        "ruling_key": "ec:" + num, "court": COURT, "kind": "ruling", "case_no": num,
        "date": day(res.get("fechadecision")) or day(res.get("fechanotificacion")),
        "title": "Sentencia {0}: {1}".format(num, lead) if lead else "Sentencia " + num,
        "summary": summary or None, "decision": courts.clip(decision, 600) if decision else None,
        "formation": action or None,
        "url": pdf_url(res) or FICHA + urllib.parse.quote(num, safe=""),
        "source": SOURCE,
    }


def held(conn):
    return {r[0] for r in conn.execute("SELECT ruling_key FROM ec_rulings")}


def pull(conn, client, today, tax, words=WORDS, max_pages=MAX_PAGES, log=print):
    """Returns (seen, new, ours, gaps)."""
    known = held(conn)
    seen, new, ours, gaps = set(), 0, 0, 0
    for word in words:
        total = None
        for page in range(1, max_pages + 1):
            try:
                got = client.post_json(API, body_for(word, page), FEED,
                                       "{0}-p{1}".format(word, page),
                                       headers={"Content-Type": "application/json; charset=utf-8"})
            except (FetchError, ValueError) as exc:
                db.record_gap(conn, FEED, "search '{0}' page {1} unreadable: {2}".format(
                    word, page, str(exc)[:120]), today)
                conn.commit()
                gaps += 1
                continue
            total = got.get("totalFilas") if total is None else total
            items = got.get("dato") or []
            for item in items:
                row = row_from(item)
                if row is None or row["ruling_key"] in seen:
                    continue
                seen.add(row["ruling_key"])
                if row["ruling_key"] in known:
                    continue
                is_new, areas = courts.upsert(conn, CC, row, tax, today)
                known.add(row["ruling_key"])
                new += is_new
                if courts.on_ground(areas):
                    ours += 1
                    log("  [court] {0} {1} {2}: {3}".format(row["date"], row["ruling_key"], areas,
                                                         row["title"][:70]))
            conn.commit()
            if not items or (total and page * PAGE_SIZE >= total):
                break
        log("ec-buscador: '{0}' listed {1}; {2} distinct so far".format(word, total, len(seen)))
    return len(seen), new, ours, gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--max-pages", type=int, default=MAX_PAGES)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    today = datetime.date.today().isoformat()
    tax = courts.load_taxonomy(CC)
    conn = db.init_db(db.connect(":memory:" if args.dry_run else args.db))
    client = HttpClient(raw_dir=args.raw_dir, throttle=THROTTLE_S)
    seen, new, ours, gaps = pull(conn, client, today, tax, max_pages=args.max_pages)
    print("ec-buscador: {0} ruling(s) listed, {1} new, {2} new on our ground{3}.".format(
        seen, new, ours, " (dry run, nothing stored)" if args.dry_run else ""))
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
