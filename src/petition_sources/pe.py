"""Peru: citizens' legislative initiatives (iniciativas ciudadanas) filed in
the Congress.

Probed 21 October 2026 (parity package 8, branch petitions-more).

WHAT ONE IS. Article 107 of the Constitution and Law 26300 let citizens
file a bill backed by signatures of 0.3 per cent of the electorate, checked
by RENIEC; a constitutional reform needs 0.3 per cent too and,
if Congress rejects it, can be taken to a referendum with 10 per cent. Once
filed it is a proyecto de ley like any other, numbered with the suffix
"-IC" ("11821/2024-IC") and proponent "Iniciativas Ciudadanas".

THE ROUTE. The Congress's bills service (api.congreso.gob.pe, the
spley-portal JSON tools/pe_rollcalls.py reads weekly; robots.txt allows
it): POST /spley-portal-service/proyecto-ley/lista-con-filtro with the
parliamentary period and chamber code, 100 rows a page. The service
returns no proponent id to filter on (proponenteId is null on every row),
so the current period's bills are listed for the three chamber codes (the
Senate S, the Chamber of Deputies D, and C for the unicameral Congress's
carry-overs) and the citizens' ones kept here: a proyectoLey ending "-IC"
or desProponente "Iniciativas Ciudadanas". Rare: 1 in 13,000 bills of the
2021-2026 Congress (the reform of article 206 to bar a constituent
assembly, filed 1 July 2025, "EN COMISIÓN"); none yet among the 642 bills
of the 2026 period on 21 October 2026. Kept for INITIATIVE_DAYS after filing.
The 2021-2026 period is not re-read (the store, like tools/pe_rollcalls.py,
follows the current period only).

Not covered, and why (21 October 2026):

  * Signature drives still collecting (ONPE's "kits electorales" for
    initiatives, referendums and recalls): they name the promoters, private
    people, and no listing on an official host was found.
  * Congress's "Foro Legislativo Virtual" (opinions on bills): not a
    petition and no list with counts was found.

No edition of its own: Peru is in the monthly Latam edition (src/latam.py
PETITIONS), classified with taxonomy-es for Peru, as its bills are.
"""

from __future__ import annotations

import datetime
import json
import re

from src import petitions as P

CC = "pe"
TAXONOMIES = (("taxonomy-es.yaml", "pe"),)
LIST = "https://api.congreso.gob.pe/spley-portal-service/proyecto-ley/lista-con-filtro"
ITEM = "https://wb2server.congreso.gob.pe/spley-portal/#/expediente/{0}/{1}"
PERIOD = 2026             # the bicameral Congress elected in April 2026
CODES = ("S", "D", "C")
PAGE_SIZE = 100           # 10 December 2026: SPLey answers 400 to any page over 100 rows
                          # (tools/pe_rollcalls.py); at 1,000 every read failed from then
MAX_PAGES = 150           # per code; the 2021-2026 Congress filed about 15,000
INITIATIVE_DAYS = 730
CITIZENS = re.compile(r"(?i)iniciativas?\s+ciudadanas?")


def request(period, code, row_start, page_size=PAGE_SIZE):
    """The body the public portal sends (tools/pe_rollcalls.bill_request)."""
    return json.dumps({"perParId": period, "codTipoParl": code, "perLegId": None,
                       "comisionId": None, "estadoId": None, "congresistaId": None,
                       "grupoParlamentarioId": None, "proponenteId": None,
                       "legislaturaId": None, "fecPresentacionDesde": None,
                       "fecPresentacionHasta": None, "pleyNum": None, "palabras": None,
                       "tipoFirmanteId": None, "conAcumulado": False,
                       "pageSize": page_size, "rowStart": row_start})


def is_citizens(rec):
    return (str(rec.get("proyectoLey") or "").strip().upper().endswith("-IC")
            or bool(CITIZENS.search(rec.get("desProponente") or "")))


def parse(rows, today):
    since = (datetime.date.fromisoformat(today)
             - datetime.timedelta(days=INITIATIVE_DAYS)).isoformat()
    out = []
    for r in rows or []:
        key = str(r.get("proyectoLey") or "").strip()
        presented = (r.get("fecPresentacion") or "")[:10]
        if not key or not is_citizens(r) or presented < since:
            continue
        out.append(P.entry("ic", key, r.get("titulo"), kind="initiative",
                           status=r.get("desEstado"), opened=presented,
                           body="Congreso de la República",
                           author="ciudadanos (0,3 % del electorado)",
                           url=ITEM.format(r.get("perParId") or PERIOD, r.get("pleyNum")),
                           refs=[key]))
    return out


def fetch(client, today, log=print):
    entries, gaps, read = [], [], 0
    for code in CODES:
        start = 0
        for _ in range(MAX_PAGES):
            try:
                reply = client.post_json(LIST, request(PERIOD, code, start), "pe-petitions",
                                         "spley-{0}-{1}".format(code, start))
            except Exception as exc:                # noqa: BLE001
                gaps.append("Congress bills {0}/{1} row {2} unreadable: {3}".format(
                    PERIOD, code, start, str(exc)[:120]))
                break
            data = (reply or {}).get("data") or {}
            rows = data.get("proyectos") or []
            entries += parse(rows, today)
            read += len(rows)
            start += len(rows)
            if not rows or start >= int(data.get("rowsTotal") or 0):
                break
    return P.fetched(entries, gaps=gaps, note="{0} bills of the {1} period read".format(
        read, PERIOD))


SOURCES = (
    P.Source(code="ic", name="citizens' legislative initiatives (Congreso)", kind="initiative",
             fetch=fetch),
)
