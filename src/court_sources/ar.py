"""Argentina: the Corte Suprema de Justicia de la Nación's new rulings, from
its Secretaría de Jurisprudencia's "Novedades" (parity package 6, 21
October 2026).

THE SOURCE: the Court's case-law service on sjconsulta.csjn.gov.ar
(robots.txt: none, 404). Its "Novedades" page is filled from

    https://sjconsulta.csjn.gov.ar/sjconsulta/novedades/paginarNovedades.html?indice=<offset>

which answers JSON, ten records a call, newest first; `indice` is a
RECORD offset (0, 10, 20 ...). Each record is a ruling the Secretaría has
analysed: fecha ('14/10/2026'), codigo (the document's id),
identificadorExpediente (the case number, 'CIV 084871/2016/4/RH002'),
caratula (the parties), titulo (the Secretaría's subject line), cabecilla
(its summary of what the Court decided, one to three paragraphs), materia,
and flags (inconstitucional, sentenciaArbitraria). Five to ten a week in
batches on acuerdo days: one to three calls a week, at most MAX_PAGES.

NOT READ: the news agency CIJ (www.cij.gov.ar redirects into a path
www.csjn.gov.ar's robots.txt disallows), the acordadas list (a POST behind
a CSRF token), datos.csjn.gov.ar (its robots.txt disallows /api/, and it
holds administrative data only).

WHAT IS CLASSIFIED: the titulo and the cabecilla.
"""

from __future__ import annotations

from src import courts
from src.http import FetchError

COURT = "Corte Suprema de Justicia de la Nación"
SOURCE = "sjconsulta.csjn.gov.ar (Novedades)"
API = "https://sjconsulta.csjn.gov.ar/sjconsulta/novedades/paginarNovedades.html?indice={0}"
DOC = "https://sjconsulta.csjn.gov.ar/sjconsulta/documentos/verDocumentoByIdLinksJSP.html?idDocumento={0}"
MAX_PAGES = 15


def iso(fecha):
    try:
        d, m, y = (fecha or "").strip().split("/")
        return "{0}-{1:02d}-{2:02d}".format(int(y), int(m), int(d))
    except ValueError:
        return None


def parse(doc):
    rows = []
    for r in (doc or {}).get("Records") or []:
        code = str(r.get("codigo") or "").strip()
        date = iso(r.get("fecha"))
        if not code or not date:
            continue
        titulo = courts.flat(r.get("titulo") or "")
        exp = courts.flat(r.get("identificadorExpediente") or "")
        flags = [w for w, k in (("declara inconstitucionalidad", "inconstitucional"),
                                ("sentencia arbitraria", "sentenciaArbitraria"))
                 if str(r.get(k)).lower() == "true"]
        rows.append({
            "ruling_key": "ar:" + code,
            "kind": "ruling",
            "case_no": exp or None,
            "date": date,
            "title": "{0}{1}".format(titulo or exp, " ({0})".format(courts.flat(r.get("caratula") or ""))
                                      if r.get("caratula") else ""),
            "summary": courts.flat(r.get("cabecilla") or "") or None,
            "decision": "; ".join(flags) or None,
            "formation": courts.flat(r.get("materiaSecretaria") or r.get("materia") or "") or None,
            "url": DOC.format(code),
        })
    return rows


def read(client, since, today, log=print, out_of_time=lambda: False):
    rows, gaps = {}, []
    for page in range(MAX_PAGES):
        if out_of_time():
            gaps.append("budget spent at offset {0}; the next run reads the rest".format(page * 10))
            break
        try:
            doc = client.get_json(API.format(page * 10), "ar-courts", "novedades-{0}".format(page * 10))
        except (FetchError, ValueError) as exc:
            gaps.append("Novedades (offset {0}) unreadable: {1}".format(page * 10, str(exc)[:140]))
            break
        got = parse(doc)
        if not got:
            if page == 0:
                gaps.append("Novedades answered no record; the service may have changed")
            break
        for r in got:
            if r["date"] <= today:
                rows[r["ruling_key"]] = r
        if min(r["date"] for r in got) < since:
            break
    else:
        gaps.append("{0} pages of Novedades read without reaching {1}".format(MAX_PAGES, since))
    return [r for r in rows.values() if r["date"] >= since], gaps
