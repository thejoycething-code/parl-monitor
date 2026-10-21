"""Spain: the Tribunal Constitucional's judgments, from the BOE's open-data
API (parity package 6, 21 October 2026).

THE COURT'S OWN SITE IS NOT READ: www.tribunalconstitucional.es answers
every request with a "Voight-Kampff Browser Test" (a JavaScript challenge
page, probed 20 October 2026), which is a bot wall and is not passed. Its
search system (hj.tribunalconstitucional.es) has no robots.txt and no
documented interface, and the judgments it holds are all published anyway:

THE SOURCE: every sentencia and auto the Court orders published appears in
the Boletín Oficial del Estado's "T.C. Sección del Tribunal Constitucional",
and the BOE's documented open-data API returns each day's summary as JSON:

    https://www.boe.es/datosabiertos/api/boe/sumario/YYYYMMDD

(datosabiertos, API documented at www.boe.es/datosabiertos/api/api.php;
robots.txt asked every run). Section code 'T', departamento 1410 TRIBUNAL
CONSTITUCIONAL, items under epígrafes ('Sentencias', 'Autos'). The TC
section appears on a few days a month, each time with a batch: probed over
October 2026 it was there on the 2nd, 5th and 12th. One request per BOE day
in the window (Sundays have no BOE), about 300 KB each, not archived.

THE TITLE IS THE SUMMARY. The BOE's title of a judgment is the Court's own
summary of it: "Pleno. Sentencia 59/2026, de 8 de septiembre de 2026.
Recurso de inconstitucionalidad 1301-2024. Interpuesto por el Consejo de
Gobierno ... en relación con diversos preceptos de la Ley 12/2023 ... por el
derecho a la vivienda. Competencias en materia de ...: constitucionalidad de
...". So the whole title is classified, and the date, number, formation and
case are read from its first sentences.
"""

from __future__ import annotations

import datetime
import re

from src.http import FetchError

COURT = "Tribunal Constitucional"
SOURCE = "boe.es datos abiertos (sección T.C.)"
API = "https://www.boe.es/datosabiertos/api/boe/sumario/{0}"
MONTHS = {m: i + 1 for i, m in enumerate(
    ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
     "septiembre", "octubre", "noviembre", "diciembre"))}
HEAD = re.compile(
    r"^\s*(?P<formation>[^.]+?)\.\s*(?P<what>Sentencia|Auto|Declaración)\s+(?P<num>\d+/\d{4}),\s*"
    r"de\s+(?P<d>\d{1,2})\s+de\s+(?P<m>[a-z]+)\s+de\s+(?P<y>\d{4})\.\s*(?P<rest>.*)$", re.S | re.I)
CASE = re.compile(r"^((?:Recurso|Cuestión|Conflicto|Impugnación)[^.]*?\d+-\d{4})\.?\s*", re.I)
ABBR = {"sentencia": "STC", "auto": "ATC", "declaración": "DTC"}


def _list(x):
    if x is None:
        return []
    return x if isinstance(x, list) else [x]


def days(since, today):
    """BOE days (Monday to Saturday) from since to today, newest first."""
    d = datetime.date.fromisoformat(today)
    stop = datetime.date.fromisoformat(since)
    out = []
    while d >= stop:
        if d.weekday() != 6:
            out.append(d)
        d -= datetime.timedelta(days=1)
    return out


def tc_items(sumario):
    """[(epígrafe, item)] of the TC section in one day's summary JSON."""
    out = []
    data = (sumario or {}).get("data") or {}
    for diario in _list((data.get("sumario") or {}).get("diario")):
        for sec in _list(diario.get("seccion")):
            if sec.get("codigo") != "T":
                continue
            for dep in _list(sec.get("departamento")):
                texto = dep.get("texto") or {}
                for ep in _list(texto.get("epigrafe")):
                    for it in _list(ep.get("item")):
                        out.append((ep.get("nombre") or "", it))
                for it in _list(texto.get("item")):
                    out.append(("", it))
    return out


def parse_item(item, boe_date):
    title = re.sub(r"\s+", " ", item.get("titulo") or "").strip()
    if not title:
        return None
    m = HEAD.match(title)
    row = {"kind": "ruling", "title": title, "summary": title, "decision": None,
           "url": item.get("url_html") or None, "formation": None, "case_no": None,
           "date": boe_date}
    if m:
        what = m.group("what").lower()
        num = m.group("num")
        month = MONTHS.get(m.group("m").lower())
        if month:
            row["date"] = "{0}-{1:02d}-{2:02d}".format(int(m.group("y")), month, int(m.group("d")))
        row["formation"] = m.group("formation").strip()
        case = CASE.match(m.group("rest"))
        label = "{0} {1}".format(ABBR.get(what, what.upper()), num)
        row["case_no"] = label + (", " + case.group(1) if case else "")
        row["ruling_key"] = "es:" + label.replace(" ", "")
    else:
        row["ruling_key"] = "es:" + (item.get("identificador") or title[:60])
        row["case_no"] = item.get("identificador")
    return row


def read(client, since, today, log=print, out_of_time=lambda: False):
    rows, gaps = {}, []
    failed = 0
    for d in days(since, today):
        if out_of_time():
            gaps.append("budget spent at the BOE of {0}; earlier days wait for the next run".format(d))
            break
        try:
            got = client.get_json(API.format(d.strftime("%Y%m%d")), "es-courts",
                                  "boe-sumario-" + d.isoformat(), archive=False)
        except FetchError as exc:
            # A day with no BOE answers 404: not a gap. Anything else is.
            if "404" in str(exc):
                continue
            failed += 1
            if failed <= 3:
                gaps.append("BOE summary of {0} unreadable: {1}".format(d, str(exc)[:120]))
            continue
        for _ep, it in tc_items(got):
            r = parse_item(it, d.isoformat())
            if r:
                rows[r["ruling_key"]] = r
    if failed > 3:
        gaps.append("{0} BOE summaries unreadable in all".format(failed))
    return list(rows.values()), gaps
