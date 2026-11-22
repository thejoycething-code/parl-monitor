"""Brazil: the Supremo Tribunal Federal's collegiate judgments, from the
weekly Informativo STF (parity package 6, 21 October 2026).

THE SOURCE: the Court's own weekly digest of its Plenário and Turmas
judgments, published as a Word-exported HTML page (windows-1252):

    https://www.stf.jus.br/arquivo/informativo/documento/informativo<N>.htm

(robots.txt of www.stf.jus.br: none, 404; portal.stf.jus.br disallows only
/processos, never fetched). N rises by one a week (1233 on 19 October
2026); an edition not yet published answers 404. The reader takes the
newest number from the edition index page (portal.stf.jus.br/textos/
verTexto.asp?servico=informativoSTF, "Última edição: 1233/2026"), tries
one beyond it, and walks back until an edition is
older than `since`, at most MAX_EDITIONS a run.

Each judgment in an edition is a block: the area headline, a title ending
in the case ("Percentual mínimo de servidores de carreira para cargos
comissionados – ADI 7.512/AM"), an optional "Tese fixada" (repercussão
geral), "Resumo:" and the one-paragraph holding, the reasoning, and the
case citation with the judgment's date ("julgamento finalizado em
07.10.2026"). Three to eight a week.

NOT READ: the jurisprudence search (jurisprudencia.stf.jus.br, a POST-only
API behind an application page), Corte Aberta (transparencia.stf.jus.br
answers 403 even for robots.txt), and the news site (its decision stories
are the same judgments, told for the press).

WHAT IS CLASSIFIED: the title, the tese and the resumo; never the
reasoning.
"""

from __future__ import annotations

import html as htmllib
import re

from src import courts
from src.http import FetchError

COURT = "Supremo Tribunal Federal"
SOURCE = "stf.jus.br (Informativo STF)"
EDITION = "https://www.stf.jus.br/arquivo/informativo/documento/informativo{0}.htm"
INDEX = "https://portal.stf.jus.br/textos/verTexto.asp?servico=informativoSTF"
MAX_EDITIONS = 20
PARA = re.compile(r"<p[^>]*>(.*?)</p>", re.S | re.I)
CASE = re.compile(r"\s[–—\-\u0096]\s*((?:ADI|ADC|ADO|ADPF|RE|ARE|AI|HC|RHC|MS|RMS|MI|Rcl|Pet|Inq|AP|ACO|"
                  r"AO|STP|SL|SS|EP|IF|RE-AgR|ARE-AgR)\s*[\d.]+[^–—]*)$")
JULGADO = re.compile(r"julgamento\s+(?:virtual\s+)?(?:finalizado\s+em|em)\s+(\d{2})\.(\d{2})\.(\d{4})")
PUBLISHED = re.compile(r"Data\s+de\s+divulga\S*\s*:?\s*(\d{1,2})\s+de\s+(\w+)\s+de\s+(\d{4})", re.I)
NUMBER = re.compile(r"[ÚU]ltima\s+edi\S*\s*:?\s*(\d{3,5})/\d{4}", re.I)
MONTHS = {m: i + 1 for i, m in enumerate(
    ("janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto",
     "setembro", "outubro", "novembro", "dezembro"))}


def _plain(fragment):
    return re.sub(r"\s+", " ", htmllib.unescape(re.sub(r"<[^>]+>", " ", fragment or ""))).strip()


def published(text):
    m = PUBLISHED.search(text or "")
    if not m or m.group(2).lower() not in MONTHS:
        return None
    return "{0}-{1:02d}-{2:02d}".format(int(m.group(3)), MONTHS[m.group(2).lower()], int(m.group(1)))


def parse_edition(page_html, number):
    """(publication date, rows) for one edition."""
    paras = [p for p in (_plain(x) for x in PARA.findall(page_html or "")) if p]
    pub = published(" ".join(paras[:40]))
    rows = []
    for i, p in enumerate(paras):
        if not p.startswith("Resumo"):
            continue
        title, case, tese = None, None, None
        for j in range(i - 1, max(-1, i - 8), -1):
            q = paras[j]
            if q.startswith("Tese fixada") and j + 1 < i and not tese:
                tese = paras[j + 1] if q.rstrip(":") == "Tese fixada" else q
                continue
            m = CASE.search(q)
            if m:
                title, case = q[:m.start()].strip(), m.group(1).strip()
                break
        resumo = p.split(":", 1)[1].strip() if ":" in p and len(p) > 9 else (paras[i + 1] if i + 1 < len(paras) else "")
        date = None
        for q in paras[i + 1:i + 40]:
            if q.startswith("Resumo"):
                break
            d = JULGADO.search(q)
            if d:
                date = "{0}-{1}-{2}".format(d.group(3), d.group(2), d.group(1))
                break
        if not case:
            continue
        rows.append({
            "ruling_key": "br:" + re.sub(r"\s+", " ", re.sub(r"\(\s*", "(", re.sub(r"\s*\)", ")", case))),
            "kind": "ruling",
            "case_no": case,
            "date": date or pub,
            "title": "{0}: {1}".format(case, title) if title else case,
            "summary": " | ".join(x for x in (tese and "Tese: " + tese, resumo) if x) or None,
            "decision": resumo or None,
            "formation": "Informativo {0}".format(number),
            "url": EDITION.format(number),
        })
    return pub, rows


def latest_number(index_html):
    """The newest edition the index links (its .htm, else "Última edição")."""
    linked = [int(n) for n in re.findall(r"documento/informativo(\d{3,5})\.htm", index_html or "")]
    if linked:
        return max(linked)
    m = NUMBER.search(_plain(index_html))
    return int(m.group(1)) if m else None


def read(client, since, today, log=print, out_of_time=lambda: False):
    rows, gaps = {}, []
    try:
        top = latest_number(client.get_bytes(INDEX, "br-courts", "informativo-index",
                                             archive=False).decode("utf-8", "replace"))
    except FetchError as exc:
        return [], ["the Informativo index was unreadable: {0}".format(str(exc)[:120])]
    if top is None:
        return [], ["the Informativo index names no latest edition; its markup may have changed"]
    n = top + 1                      # the index can lag a day: try one beyond it
    for _ in range(MAX_EDITIONS + 1):
        if out_of_time():
            gaps.append("budget spent at Informativo {0}; older editions wait".format(n))
            break
        try:
            raw = client.get_bytes(EDITION.format(n), "br-courts", "informativo-{0}".format(n),
                                   archive=False)
        except FetchError as exc:
            if "404" not in str(exc) or n <= top:
                gaps.append("Informativo {0} unreadable: {1}".format(n, str(exc)[:120]))
            n -= 1
            continue
        pub, got = parse_edition(raw.decode("cp1252", "replace"), n)
        if not got and n <= top:
            gaps.append("Informativo {0} parsed to no judgment; its markup may have changed".format(n))
        for r in got:
            rows[r["ruling_key"]] = r
        if pub and pub < since:
            break
        n -= 1
    return list(rows.values()), gaps
