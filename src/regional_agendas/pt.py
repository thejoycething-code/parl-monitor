"""Portugal: the two autonomous regions' legislative assemblies, forward
business (21 October 2026, UK-parity work package 16; src/regional_agenda.py
is the interface).

Portugal has two regional legislatures, the Assembleia Legislativa da Região
Autónoma dos Açores (ALRAA, Horta) and the Assembleia Legislativa da Região
Autónoma da Madeira (ALRAM, Funchal). Neither was collected before this date
(the UK-parity audit's "Regional / devolved parliaments" cell for Portugal
was NONE). Region codes are the ISO 3166-2 names without the country: 'acores'
(PT-20) and 'madeira' (PT-30).

Measured on 21 October 2026, robots.txt read through src/robots_guard first,
the monitor's own user agent:

  acores   READ. agenda.alra.pt, the Assembly's own agenda page (linked
           "Agenda Parlamentar" from www.alra.pt), is server-rendered HTML:
           the current plenary period ('Período Legislativo de Outubro de
           2026 - 20 a 23/10/2026') and its numbered order of business, one
           line per initiative with its reference ('Projeto de Decreto
           Legislativo Regional n.º 53/XIII'), its proposers in brackets and,
           once dealt with, its outcome and date ('Aprovado - 20/10/2026',
           'Transitou para a Agenda da Reunião de - 21/10/2026'). Each line
           links its record on base.alra.pt (the 4D legislative database).
           agenda.alra.pt serves no robots.txt rules that refuse us;
           www.alra.pt's disallow only /4d/. One request a run.
           The Azores sit in monthly plenary periods of three or four days,
           announced about a week ahead, so the forward horizon is the
           current or next period only. Committee convocations
           (www.alra.pt "Convocatórias") render nothing server-side: not read.
           TLS (23 October 2026: Chris, 'source the data where we are
           short'): agenda.alra.pt sends only its own certificate (CN
           *.alra.pt), not the DigiCert Global G2 TLS RSA SHA256 2020 CA1
           intermediate that signed it. A client that already holds that
           intermediate (the laptop's keychain: verified on 23 October)
           reads the page; one that does not fails verification, which is
           what the Mini's 21 October run hit on robots.txt. Verification is
           never switched off: the fix is the Assembly's server sending its
           chain (or Chris approving the public intermediate in the Mini's
           trust store); until then the Mini's run records a gap.
  madeira  BLOCKED. www.alram.pt (Umbraco) renders its plenary and committee
           meeting lists ('Lista de Reuniões do Plenário'), the events
           calendar and the document search in the browser from scripts
           under /scripts/, which robots.txt disallows, as it disallows
           *.ashx and *.asmx (the usual handlers of such calls), /umbraco/
           and /media/ (where the orders of the day and convocations are
           filed). The server-rendered pages carry only the empty templates
           ('Sem registos'). There is no open-data route. Recorded as blocked
           every run; not worked around. A written request to the ALRAM's
           services (or an open-data release) is the legitimate way in.

DATING THE AZORES LINES. A line with an outcome is dated by it (an item
'Transitou para a Agenda da Reunião de - 22/10/2026' sits on the 22nd); a
line with none is still pending in the period and is dated to the period's
next sitting day (today when the period is under way, else its first day),
with the period named in its detail: the agenda does not say which day of
the period it will be reached. The whole window is the page's, so a line
that leaves the page is removed (ra.window).
"""

from __future__ import annotations

import html as _html
import re

from src import regional_agenda as ra

CC = "pt"
TAXONOMIES = (("taxonomy-pt.yaml", "pt"),)
THROTTLES = {"agenda.alra.pt": 2.0}

AZORES_AGENDA = "https://agenda.alra.pt/"

_PERIOD = re.compile(r"Per[íi]odo Legislativo[^<]*?(?:-|–)\s*([^<]+?)\s*</strong>", re.I)
_RANGE_SAME_MONTH = re.compile(r"\b(\d{1,2})\s*(?:a|e)\s*(\d{1,2})/(\d{1,2})/(\d{4})\b")
_RANGE_CROSS = re.compile(r"\b(\d{1,2})/(\d{1,2})\s*(?:a|e)\s*(\d{1,2})/(\d{1,2})/(\d{4})\b")
_DMY = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")
_LINE = re.compile(r"<div[^>]*class='texto'[^>]*>(.*?)</div>", re.S | re.I)
_REF = re.compile(r"((?:Projeto|Proposta|Anteproposta) de [A-Za-zçãéíóúâêôà ]+? n\.º\s*\d+/[XVILC]+|"
                  r"Peti[çc][ãa]o n\.º\s*\d+/[XVILC]+|Requerimento n\.º\s*\d+/[XVILC]+|"
                  r"Voto [A-Za-zçãéíóú ]+? n\.º\s*\d+/[XVILC]+)", re.I)

# The agenda's own words for what kind of business a line is, before the
# shared multilingual guess (which reads 'Projeto de Resolução' as a bill).
_KINDS = (
    (re.compile(r"^(?:pedido de urg[êe]ncia|apresenta[çc][ãa]o em plen)", re.I), "procedural"),
    (re.compile(r"^projeto de resolu[çc][ãa]o|^voto\b", re.I), "motion"),
    (re.compile(r"^(?:projeto|proposta) de decreto|^anteproposta de lei|^proposta de lei", re.I),
     "bill stage"),
    (re.compile(r"^peti[çc][ãa]o", re.I), "petition"),
    (re.compile(r"^interpela[çc][ãa]o|pergunta oral|^requerimento", re.I), "questions"),
    (re.compile(r"^debate", re.I), "debate"),
    (re.compile(r"^parecer\b", re.I), "chamber business"),
)


def kind_of(business):
    for pattern, kind in _KINDS:
        if pattern.search(business or ""):
            return kind
    return None


def period_dates(text):
    """(first, last) ISO days of a period line: '20 a 23/10/2026',
    '28/10 a 2/11/2026', '5/11/2026'; (None, None) when unreadable."""
    t = ra.one_line(_html.unescape(text or ""))
    m = _RANGE_CROSS.search(t)
    if m:
        d1, m1, d2, m2, y = m.groups()
        y1 = int(y) - 1 if int(m1) > int(m2) else int(y)
        return ra.iso(d1, m1, y1), ra.iso(d2, m2, y)
    m = _RANGE_SAME_MONTH.search(t)
    if m:
        d1, d2, mo, y = m.groups()
        return ra.iso(d1, mo, y), ra.iso(d2, mo, y)
    days = [ra.iso(*g) for g in _DMY.findall(t)]
    days = [d for d in days if d]
    if days:
        return min(days), max(days)
    return None, None


def parse_azores(page):
    """{'period': text, 'start', 'end', 'lines': [{n, business, url,
    outcome, outcome_date}]} from agenda.alra.pt."""
    page = page or ""
    m = _PERIOD.search(page)
    period = ra.one_line(_html.unescape(re.sub(r"<[^>]+>", " ", m.group(0)))) if m else ""
    start, end = period_dates(m.group(1)) if m else (None, None)
    lines = []
    for block in _LINE.findall(page):
        a = re.search(r"<a\s+href='([^']+)'[^>]*>(.*?)</a>", block, re.S | re.I)
        if not a:
            continue
        lead = re.search(r"(\d+)\s*-\s*<a", block)
        business = ra.one_line(_html.unescape(re.sub(r"<[^>]+>", " ", a.group(2)))).rstrip(";. ")
        tail = ra.one_line(_html.unescape(re.sub(r"<[^>]+>", " ", block[a.end():])))
        tail = tail.strip(" -–\xa0")
        outcome_date = None
        dm = _DMY.search(tail)
        if dm:
            outcome_date = ra.iso(*dm.groups())
        outcome = ra.one_line(_DMY.sub("", tail)).strip(" -–") or None
        if not business:
            continue
        lines.append({"n": int(lead.group(1)) if lead else None, "business": business,
                      "url": a.group(1), "outcome": outcome, "outcome_date": outcome_date})
    return {"period": period, "start": start, "end": end, "lines": lines}


def azores_items(parsed, ctx):
    """The period's lines as forward items, dated as the module docstring
    says; lines outside today..horizon are left out."""
    start, end = parsed["start"], parsed["end"]
    if not start:
        return []
    mid = "acores:pl:{0}".format(start)
    next_day = max(start, ctx.today) if ctx.today <= (end or start) else None
    out = []
    for ln in parsed["lines"]:
        moved = ln["outcome"] and re.search(r"(?i)transitou", ln["outcome"])
        if ln["outcome_date"]:
            dated = ln["outcome_date"]
        elif next_day:
            dated = next_day
        else:
            continue
        if not ctx.in_window(dated):
            continue
        detail = "; ".join(x for x in (
            parsed["period"],
            ("{0} {1}".format(ln["outcome"], ln["outcome_date"]) if moved else
             "Outcome: {0} ({1})".format(ln["outcome"], ln["outcome_date"]) if ln["outcome"]
             else None),
            None if ln["outcome_date"] else "day within the period not fixed by the agenda")
            if x)
        ref = _REF.search(ln["business"])
        out.append(ra.item(dated, ln["business"], "Plenário", order=ln["n"], meeting_id=mid,
                           detail=detail, reference=ref.group(1) if ref else None,
                           url=ln["url"], item_type=kind_of(ln["business"]),
                           key=ra.slug(ln["business"])))
    return out


def read_acores(client, ctx):
    page = client.get_text(AZORES_AGENDA, ra.feed(CC), "agenda-acores")
    parsed = parse_azores(page)
    items = azores_items(parsed, ctx)
    if parsed["start"]:
        note = "{0}: {1} line(s) on the order of business".format(
            parsed["period"] or "plenary period", len(parsed["lines"]))
        if parsed["end"] and parsed["end"] < ctx.today:
            note += "; the period is over and the next is not announced yet"
    else:
        note = "no plenary period on the agenda page"
    return ra.RegionRead(items, [ra.window(ctx.today, ctx.until)],
                         source="agenda.alra.pt (ALRAA plenary agenda)", note=note)


MADEIRA_NOTE = ("www.alram.pt renders its plenary and committee meetings, events calendar and "
                "document search in the browser from scripts under /scripts/ (robots.txt "
                "Disallow), with *.ashx, *.asmx, /umbraco/ and /media/ (the orders of the day) "
                "also disallowed; the server-rendered pages hold only empty templates and there "
                "is no open-data route (measured 21 October 2026)")

REGIONS = {
    "acores": ra.region("Açores (ALRAA)", reader=read_acores),
    "madeira": ra.region("Madeira (ALRAM)", status="blocked", note=MADEIRA_NOTE),
}
