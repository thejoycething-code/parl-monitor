"""Mexico: the Suprema Corte de Justicia de la Nación's press releases on
its rulings (parity package 6, 21 October 2026).

THE THINNEST OF THE COURT SOURCES, and why. Every source that would name a
case is closed to us: the Semanario Judicial's API (sjf2.scjn.gob.mx) and
www2.scjn.gob.mx answer an Incapsula bot challenge; the Buscador Jurídico
(bj.scjn.gob.mx) answers 403 to robots.txt itself, which the guard reads
as a refusal; the press releases' own pages (www.internet2.scjn.gob.mx)
loop on a JavaScript "Loading" redirect. None of these is passed.

THE SOURCE: the comunicados list on www.scjn.gob.mx (robots.txt: the
standard Drupal file; /multimedia/ is allowed),

    https://www.scjn.gob.mx/multimedia/comunicados?field_c9s_fecha_de_publicacion_value=1&page=<n>

(value=1 is the current year), ten a page, newest first: the number
("Comunicado 147"), the link (comunicado.asp?id=8570, not followed) and the
headline, which for a ruling IS its summary: "La Suprema Corte valida
reglas para promover entornos alimentarios saludables en las escuelas."
Three to five a week; two pages a week.

NO DATE. The list gives none, and the release pages are walled. A release
first seen on a weekly run is dated that day (the rulings it reports were
given in the days before); the first run's seed is stored with no date,
so it never reaches an edition, and a stored release keeps the date it was
first given.

KINDS. A headline that reports the Court deciding ("La Suprema Corte
valida / invalida / resuelve / declara / confirma / ordena ...") is a
ruling; anything else (a reform proposal, an event) is a 'press' row,
stored and never shown.

WHAT IS CLASSIFIED: the headline.
"""

from __future__ import annotations

import html as htmllib
import re

from src.http import FetchError

COURT = "Suprema Corte de Justicia de la Nación"
SOURCE = "scjn.gob.mx (comunicados)"
LIST = "https://www.scjn.gob.mx/multimedia/comunicados?field_c9s_fecha_de_publicacion_value=1&page={0}"
ROW = re.compile(r'views-field-title">\s*(Comunicado\s+\d+)\s*</td>\s*<td[^>]*>\s*<a href="([^"]+)"[^>]*>(.*?)</a>',
                 re.S)
RULING = re.compile(r"^(?:La Suprema Corte|La SCJN|El Pleno de la (?:Suprema Corte|SCJN))\s+(?:\w+\s+)?"
                    r"(valida|invalida|resuelve|declara|confirma|ordena|garantiza|protege|establece|"
                    r"reconoce|determina|fortalece|elimina|ampara|niega|concede|precisa|reafirma|"
                    r"desestima|sobresee|analiza|define|fija)\b", re.I)
PAGES_WEEKLY = 2
PAGES_SEED = 4


def parse(page_html):
    rows = []
    for num, href, raw in ROW.findall(page_html or ""):
        headline = re.sub(r"\s+", " ", htmllib.unescape(re.sub(r"<[^>]+>", " ", raw))).strip()
        rid = re.search(r"id=(\d+)", href)
        key = "mx:" + (rid.group(1) if rid else num.split()[-1])
        rows.append({
            "ruling_key": key,
            "kind": "ruling" if RULING.search(headline) else "press",
            "case_no": num,
            "title": "{0}: {1}".format(num, headline),
            "summary": headline,
            "decision": None,
            "formation": None,
            "url": htmllib.unescape(href),
        })
    return rows


def read(client, since, today, log=print, out_of_time=lambda: False, known=None):
    known = known or {}
    seed = not known
    rows, gaps = {}, []
    for page in range(PAGES_SEED if seed else PAGES_WEEKLY):
        if out_of_time():
            break
        try:
            html = client.get_text(LIST.format(page), "mx-courts", "comunicados-{0}".format(page),
                                   archive=False)
        except FetchError as exc:
            gaps.append("the comunicados list (page {0}) was unreadable: {1}".format(page, str(exc)[:140]))
            break
        got = parse(html)
        if not got:
            if page == 0:
                gaps.append("the comunicados list carried no release; its markup may have changed")
            break
        for r in got:
            if r["ruling_key"] in known:
                r["date"] = known[r["ruling_key"]]
            else:
                r["date"] = None if seed else today
            rows.setdefault(r["ruling_key"], r)
    return list(rows.values()), gaps
