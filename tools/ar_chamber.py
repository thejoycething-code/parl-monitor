#!/usr/bin/env python3
"""Argentina: what was said and asked in the Senado de la Nación.

    python3 tools/ar_chamber.py                      # the last three weeks
    python3 tools/ar_chamber.py --since 2026-09-01
    python3 tools/ar_chamber.py --dry-run
    python3 tools/ar_chamber.py --reclassify

Parity packages 10 and 11 (21 October 2026, branch speeches-questions), on the
shared chamber layer (src/chamber_store.py). THE SENATE ONLY. The Cámara de
Diputados (www.hcdn.gob.ar, datos.hcdn.gob.ar) is never asked from here: under
AR4 its hosts are read by the Mac Mini alone, one request a run, by
tools/ar_rollcalls.py and tools/ar_hcdn_actas.py. Diputados' speeches and
pedidos de informes are a recorded gap of this collector, not a route to find.

Both sources are listed by the Senate's own open data
(www.senado.gob.ar/micrositios/DatosAbiertos/, keyless; robots.txt on
www.senado.gob.ar shuts out only the archive crawlers, and the guard asks
for every URL):

SPEECHES: the versiones taquigráficas.

  * ExportarListadoVersionesTac/json lists every sitting with its date, kind,
    session and meeting number and the URL of its versión taquigráfica
    (/parlamentario/sesiones/<dd-mm-yyyy>/<meeting>/downloadTac, a PDF).
    The "JSON" carries trailing commas after each record's last field, which
    strict JSON refuses: they are removed before parsing (load_export).
  * The PDF (4.5 MB, 116 pages for the sitting of 24 September 2026, with a
    text layer; read with pypdf through src/pq_scan.pdf_text, no OCR): a
    cover, the authorities, who was present, an ÍNDICE of the agenda items
    ("5. Cuestión de privilegio planteada por el señor senador Abad. (S.
    1.693/26.)", "7. Carta Orgánica del Banco Central de la República
    Argentina."), then the record, each item headed again by its number and
    title, each contribution opening on its own line with the speaker and
    ".-": "Sr. Abad.-", "Sra. López, María Florencia.-", "Sr. Presidente
    (Abdala).-", "Sr. Secretario (Giustinian).-". Every page repeats a
    running head ("24 de septiembre de 2026 Sesión ordinaria Pág. 6",
    "Dirección General de Taquígrafos"), dropped. The Apéndice (inserted
    texts, the votes' annexes) is not read as speech.
  * The chair (Presidente, whoever presides) and the Secretaries are never
    stored. A senator named by surname is joined to ar_members (the sitting
    Senate, tools/ar_rollcalls.py) when exactly one sitting senator carries
    that surname (and given name, where the record prints it), and takes
    their bloc as party; otherwise the record's own label is kept and no
    member is guessed.
  * The record is published weeks after the sitting (the newest on 21 October
    2026 was of 24 September): the speeches step reads SPEECH_LOOKBACK_DAYS
    back, not the layer's three weeks; a sitting is read once its PDF is up, and
    re-read while it is under REREAD_DAYS old (the PDF says "PENDIENTE DE
    APROBACIÓN" until the Senate approves it).

QUESTIONS: pedidos de informes, from the Asuntos Entrados.

  * ExportarListadoAsuntosEntrados/json lists each sitting's Asuntos
    Entrados PDF (the list of everything that entered the Senate for it).
  * Its SENADORES section has one entry per project: "De Comunicación del
    Senador LINARES, que solicita informe sobre diversos puntos
    relacionados con ... S. 1618/26 <committee>". A project of COMUNICACIÓN
    or RESOLUCIÓN whose words ask the Executive for information (informe,
    informes, informar) is a pedido de informes, the Argentine written
    question: stored with its S. number ('S-1618/26'), the senator(s), the
    committee it went to, the sitting's date, and the entry's own words as
    its title (classified on them).
  * OLDER LAYOUT (every sitting before about 2020): the same projects sit under
    "PROYECTOS PRESENTADOS  DESTINO", a senator with several named once in a
    header ("Del Senador MARINO:") and each project below reading "De
    Comunicación, solicitando informes ...". Both layouts are read by
    entries_in(); a sitting read by an older reader (READER) is read again
    (23 October 2026: Chris, 'Do whatever else is possible for parity').
  * ANSWERED: `answered` stays 'untracked' here (the Asuntos Entrados say
    nothing of a reply against the pedido's own entry). The replies ARE
    published, on each pedido's expediente page (its table PRESIDENCIA/OFICIALES
    VARIOS: "PE RP 138/25 16-10-2025" for S-372/24): src/pq_answers_ar.py reads
    them into pq_answers after this step (tools/chamber_step.sh), 25 October
    2026: Chris, "fix the 13 readers that stored nothing".

Exit codes as every chamber collector: 0, 3 (stored with gaps), 1.
"""

from __future__ import annotations

import datetime
import json
import os
import re
import sys
import unicodedata
from urllib.parse import quote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import chamber_store as cs  # noqa: E402
from src.http import FetchError  # noqa: E402

CC = "ar"
FEED = "ar-chamber"
SENADO = "https://www.senado.gob.ar"
OPEN = SENADO + "/micrositios/DatosAbiertos/{0}/json"
VER_EXP = SENADO + "/parlamentario/comisiones/verExp/{0}.{1}/S/{2}"
TIMEOUT = 180
REREAD_DAYS = 10
MAX_PDFS = 6              # versiones taquigráficas read in one weekly run, at most
# THE RECORD COMES LATE (25 October 2026: Chris, "fix the 13 readers that stored
# nothing"). The weekly of 24 October read "0 Senate sitting(s) since 2026-10-03" and
# ar_speeches stayed empty: the newest versión taquigráfica listed was of 24 September
# (published weeks after the sitting), so the chamber layer's three-week window never
# reached a published record, and the first-run reach back to FIRST_RUN_FROM was
# skipped because the history backfill had already written ar_record_reads. The
# speeches step reads back SPEECH_LOOKBACK_DAYS instead; a sitting already read is
# only re-stamped (due()), so the wider window costs no request.
SPEECH_LOOKBACK_DAYS = 60
# THIS YEAR AND LAST (13 November 2026: the all-countries audit found 2 speeches
# stored). The 60-day window began with the reader in late October, so the 2026
# sittings before mid-September (11 with roll calls, February to August) were never
# read, and the history backfill walks forward from 2010. The weekly now reaches back
# to 1 January of the year before, newest first, MAX_PDFS a run, so the current and
# previous year fill within weeks; a sitting read once is only re-stamped (due()).
SPEECH_YEARS_BACK = 1
# What a sitting's record was read with: a read by an older reader (or none) is read
# again. 'vt-2' reads the older layout too (SUMARIO, an item's number on its own line,
# "Sr. Senador Pichetto. –"): every record before about 2011 read as 0 contributions.
VT_READER = "vt-2"
THROTTLE_S = 2.0


def configure(client):
    if hasattr(client, "set_host_throttle"):
        client.set_host_throttle("www.senado.gob.ar", THROTTLE_S)


def fold(text):
    return "".join(c for c in unicodedata.normalize("NFKD", text or "")
                   if not unicodedata.combining(c)).lower().strip()


def load_export(raw):
    """The open-data export's rows: its 'JSON' with the trailing commas cut."""
    text = raw.decode("utf-8-sig", "replace") if isinstance(raw, bytes) else (raw or "")
    text = re.sub(r",\s*([}\]])", r"\1", text)
    data = json.loads(text, strict=False)
    rows = (data.get("table") or {}).get("rows") if isinstance(data, dict) else data
    return rows or []


def local_url(url):
    """The export prints www.senado.gov.ar; the Senate's own host is .gob.ar."""
    return re.sub(r"^https?://www\.senado\.gov\.ar", SENADO, (url or "").strip())


def dmy(value):
    m = re.match(r"^(\d{1,2})-(\d{1,2})-(\d{4})$", (value or "").strip())
    return "{0}-{1:0>2}-{2:0>2}".format(m.group(3), m.group(2), m.group(1)) if m else None


def pdf_text(raw):
    from src import pq_scan
    text, _method = pq_scan.pdf_text(raw, "spa")
    return text or ""


# --- speeches --------------------------------------------------------------------------

_RUNNING = re.compile(r"(?i)^\s*(?:\d{1,2} de \w+ de \d{4} .*P[áa]g\.\s*\d+|Direcci[óo]n General de "
                      r"Taqu[íi]grafos)\s*$")
# The separator after the speaker is ".-" in the recent records ("Sr. Abad.-") and
# ". –" (an en dash) in the older ones ("Sr. Senador Pichetto. –", 1 March 2010).
_LABEL = re.compile(r"^\s*(Sra?\.\s+[A-ZÁÉÍÓÚÑ][^\n]{0,80}?)\s*\.\s*[-–—]\s*")
_NUM_ONLY = re.compile(r"^\s*(\d{1,3})\s*$")
_SENADOR = re.compile(r"(?i)^senador(?:a)?\s+")
_ITEM = re.compile(r"^\s*(\d{1,3})\.\s+(\S.*?)\s*$")
_CHAIR = re.compile(r"(?i)^sra?\.(?:president|vicepresident|secretari|prosecretari)")


def is_chair(label):
    """The presiding officer or a Secretary; the PDF's text layer can split a
    word ('Sr. Preside nte (Abdala)'), so spaces are ignored."""
    return bool(_CHAIR.match(re.sub(r"\s+", "", label or "")))


def index_items(lines):
    """[(n, title)] from the ÍNDICE, and the line where the record begins."""
    # ÍNDICE in the recent records; SUMARIO in the older ones (1 March 2010).
    start = next((i for i, ln in enumerate(lines) if fold(ln) in ("indice", "sumario")), None)
    if start is None:
        return [], 0
    items, i = [], start + 1
    while i < len(lines):
        m = _ITEM.match(lines[i])
        if m and int(m.group(1)) == len(items) + 1:
            items.append((int(m.group(1)), m.group(2).strip().rstrip(".")))
            if fold(m.group(2)).startswith("apendice"):
                return items, i + 1
        elif items and lines[i].strip() and not _RUNNING.match(lines[i]):
            if not m:
                # a title running onto a second line
                n, t = items[-1]
                items[-1] = (n, (t + " " + lines[i].strip()).rstrip("."))
        i += 1
    return items, i


def same_head(line, title):
    """A heading line that opens the item's title from the index: their first
    twelve letters, or all of the shorter ("APÉNDICE" under "Apéndice: Memoria ...")."""
    a, b = fold(line)[:12], fold(title)[:12]
    n = min(len(a), len(b))
    return n >= 6 and a[:n] == b[:n]


def vt_turns(text):
    """[{'label', 'debate', 'text'}] from a versión taquigráfica's text."""
    lines = [ln for ln in (text or "").split("\n") if not _RUNNING.match(ln)]
    items, i = index_items(lines)
    titles = dict(items)
    want, debate, cur, out = 1, None, None, []
    body = lines[i:]
    skip = -1
    for k, ln in enumerate(body):
        if k == skip:
            continue
        m = _ITEM.match(ln)
        head = m and int(m.group(1)) == want and want in titles and \
            fold(m.group(2))[:12] == fold(titles[want])[:12]
        # The older records head an item with its number alone on a line and its
        # title in capitals on the next ("1" / "IZAMIENTO DE LA BANDERA NACIONAL").
        n = _NUM_ONLY.match(ln)
        if not head and n and int(n.group(1)) == want and want in titles:
            nxt = next((j for j in range(k + 1, min(k + 4, len(body))) if body[j].strip()), None)
            if nxt is not None and same_head(body[nxt], titles[want]):
                head, skip = True, nxt
        if head:
            if fold(titles[want]).startswith("apendice"):
                break
            debate, want, cur = titles[want], want + 1, None
            continue
        lab = _LABEL.match(ln)
        if lab:
            cur = {"label": " ".join(lab.group(1).split()), "debate": debate,
                   "words": [ln[lab.end():].strip()]}
            out.append(cur)
            continue
        if cur is not None and ln.strip():
            cur["words"].append(ln.strip())
    for t in out:
        t["text"] = " ".join(" ".join(t.pop("words")).split())
    return out


def senators(conn):
    try:
        return [(r[0], r[1], r[2]) for r in conn.execute(
            "SELECT member_key, name, bloc FROM ar_members WHERE chamber='senado' AND current=1")]
    except Exception:                               # noqa: BLE001
        return []


def resolve(label, roster):
    """(member_key, name, bloc) of the one sitting senator the label names, or None.
    'Sr. Abad' -> ABAD, MAXIMILIANO; 'Sra. López, María Florencia' -> the
    López whose given names begin so."""
    who = _SENADOR.sub("", re.sub(r"^Sra?\.\s+", "", label or "").strip())
    sur, _, given = who.partition(",")
    sur, given = fold(sur), fold(given)
    hits = []
    for key, name, bloc in roster:
        s, _, g = (name or "").partition(",")
        if fold(s) == sur and (not given or fold(g).startswith(given)):
            hits.append((key, name, bloc))
    return hits[0] if len(hits) == 1 else None


def sittings(run, since=None):
    since = since or run.since
    rows = load_export(run.client.get_bytes(OPEN.format("ExportarListadoVersionesTac"), FEED,
                                            "versiones-tac", timeout=TIMEOUT))
    out = []
    for r in rows:
        date = dmy(r.get("FECHA DE SESION"))
        url = local_url(r.get("URL VESION TAQUIGRAFICA") or r.get("URL VERSION TAQUIGRAFICA"))
        if date and url and date >= since and (not run.until or date <= run.until):
            out.append((date, url, (r.get("TIPO DE SESION") or "").strip(),
                        (r.get("NRO DE REUNION") or "").strip()))
    # Newest first: with MAX_PDFS a run, the latest sittings come before the
    # year-and-more of unread ones behind them.
    return sorted(set(out), reverse=True)


def due(conn, doc_id, date, today):
    version, status = cs.read_state(conn, CC, doc_id)
    if status != "read" or version != VT_READER:
        return True
    return (datetime.date.fromisoformat(today) - datetime.date.fromisoformat(date)).days \
        < REREAD_DAYS


def speech_since(run):
    """The weekly's window, widened to SPEECH_LOOKBACK_DAYS (the record comes late)
    and to 1 January of the year before (SPEECH_YEARS_BACK); an explicit earlier
    --since (the history backfill) stands."""
    today = datetime.date.fromisoformat(run.today)
    from src import sweep
    back = (today - datetime.timedelta(days=sweep.days(SPEECH_LOOKBACK_DAYS, run.conn))).isoformat()
    if sweep.daily():
        return min(run.since, back)          # the weekly reads back to the floor
    floor = "{0}-01-01".format(today.year - SPEECH_YEARS_BACK)
    return min(run.since, back, floor)


def speeches(run):
    since = speech_since(run)
    try:
        listed = sittings(run, since)
    except (FetchError, ValueError) as exc:
        run.gap("Senate versiones taquigráficas list unreadable: {0}".format(str(exc)[:100]))
        return
    roster = senators(run.conn)
    run.log("  [taquigráficas] {0} Senate sitting(s) since {1}".format(len(listed), since))
    # MAX_PDFS bounds the weekly only. A window reaching before FIRST_RUN_FROM is the
    # history backfill: the time budget alone bounds it, and a run that stops says so
    # (run.stopped, "next run"), so the backfill does not record the period as done
    # after six records (it did on 23 October 2026: "done back to 2010-01-01" after
    # reading the first six sittings of 2010).
    cap = MAX_PDFS if run.since >= cs.FIRST_RUN_FROM else None
    fetched = 0
    for date, url, kind, meeting in listed:
        doc_id = "senado/{0}/{1}".format(date, meeting or "0")
        if not due(run.conn, doc_id, date, run.today):
            if not run.dry_run:
                cs.seen(run.conn, CC, doc_id, run.today)
                # Commit per item: never hold the write lock across a request (24 October 2026: Chris, 'fix the Ecuador lock issue now').
                run.conn.commit()
            continue
        if cap is not None and fetched >= cap:
            run.log("  [taquigráficas] {0} record(s) read, the most one run reads; the rest "
                    "next run".format(fetched))
            return
        if run.out_of_time("versiones taquigráficas", fetched):
            return
        try:
            raw = run.client.get_bytes(url, FEED, "vt-{0}-{1}".format(date, meeting),
                                       timeout=TIMEOUT)
        except FetchError as exc:
            if not cs.not_found(exc):
                run.gap("versión taquigráfica {0} unreadable: {1}".format(doc_id, str(exc)[:100]))
            continue
        fetched += 1
        if not raw[:5].startswith(b"%PDF"):
            run.gap("versión taquigráfica {0}: not a PDF".format(doc_id))
            continue
        try:
            text = pdf_text(raw)
        except Exception as exc:                    # noqa: BLE001 - a broken PDF is a gap
            run.gap("versión taquigráfica {0}: no text ({1})".format(doc_id, str(exc)[:80]))
            continue
        process(run, doc_id, date, url, kind, vt_turns(text), roster)


def process(run, doc_id, date, url, kind, turns, roster):
    titles, matched, chars, members, keep = {}, 0, 0, 0, []
    for n, t in enumerate(turns, 1):
        if is_chair(t["label"]) or not t["text"]:
            continue
        members += 1
        chars += len(t["text"])
        debate = t["debate"] or "Sesión {0} del {1}".format(kind.lower() or "", date)
        if debate not in titles:
            titles[debate] = cs.classify_title(run.taxes, debate)
        m = cs.classify_speech(run.taxes, t["text"], titles[debate])
        if not m:
            continue
        matched += 1
        who = resolve(t["label"], roster)
        sid = "{0}#{1}".format(doc_id, n)
        keep.append(sid)
        run.speech({"speech_id": sid, "doc_id": doc_id, "date": date, "chamber": "Senado",
                    "debate_id": cs.short_id(doc_id, debate), "debate": debate,
                    "speaker": who[1] if who else re.sub(r"^Sra?\.\s+", "", t["label"]),
                    "party": who[2] if who else None, "role": "member",
                    "person_id": who[0] if who else None, "text": t["text"], "url": url,
                    "title_areas": titles[debate].areas}, m)
    if not run.dry_run:
        cs.forget_speeches(run.conn, CC, doc_id, keep)
    run.read(doc_id, "speeches", date, VT_READER, members, matched, chars,
             "read" if turns else "partial")
    run.log("  [taquigráfica] {0}: {1} contribution(s), {2} on our ground".format(
        doc_id, members, matched))


# --- questions: pedidos de informes in the Asuntos Entrados ---------------------------

# Two layouts, one reader (23 October 2026: Chris, 'Do whatever else is possible for
# parity'). The projects of senators sit under "SENADORES  DESTINO" in the recent
# Asuntos Entrados and under "PROYECTOS PRESENTADOS  DESTINO" in the older ones (every
# document back to 2010 that the history backfill reads: 2 November 2011, 13 November
# 2013, 22 October 2014 and 17 July 2019 were checked). In both, a senator with several
# projects is named once in a header ending in ':' ("Del Senador CANO:", "De los
# Senadores NEGRE DE ALONSO y RODRIGUEZ SAA:", "De Ley del Senador CAPITANICH:") and
# each project below it carries only its words, or "De Comunicación, solicitando
# informes ..." (the older participle; the recent entries say "que solicita"). The
# first reader matched only the one-line "De Comunicación del Senador X, que ..." form
# under SENADORES, so every sitting before the layout change read as 0 pedidos.
# READER marks what each sitting was read with: a sitting read by an older reader is
# read again (questions(), below).
READER = "ae-2"
_TYPE = r"(Ley|Declaraci[óo]n|Comunicaci[óo]n|Resoluci[óo]n|Decreto)"
_SEN = r"S\s?e\s?n\s?a\s?d\s?o\s?r(?:a|es|as)?"      # the PDFs break words: "Se nador"
_WHO = r"de(?:l| la| los| las)\s+" + _SEN + r"\s+"
_HEAD_FULL = re.compile(r"(?is)^De\s+" + _TYPE + r"\s*,?\s*" + _WHO + r"(.+?)\s*:$")
_HEAD_WHO = re.compile(r"(?is)^D(?:e|el)(?:\s+la|\s+los|\s+las)?\s+" + _SEN + r"\s+(.+?)\s*:$")
_LEAD = re.compile(r"(?is)^De\s+" + _TYPE + r"\b.*:$")      # "De Comunicación solicitando informes sobre:"
_HEAD_TYPE = re.compile(r"(?is)^De\s+" + _TYPE + r"\s*:$")
_FULL = re.compile(r"(?is)^De\s+" + _TYPE + r"\s*,?\s*" + _WHO
                   + r"(.+?)[,;]\s+(?=[a-záéíóúñ¿“\"(])(.+)$")
_BARE = re.compile(r"(?is)^De\s+" + _TYPE + r"\s*(?:,\s*|\s+(?!de(?:l| la| los| las)\s))(.+)$")
_START = re.compile(r"(?i)^De\s+" + _TYPE + r"\b")
_LOWER = re.compile(r"[a-záéíóúñ]{2}")
_SNUM = re.compile(r"^\s*S\s*[.-]\s*(\d[\d.]*)\s*/\s*(\d{2})\b")
_NOISE = re.compile(r"Fecha de Cierre|D\s?I\s?R\s?E\s?C\s?C\s?I|M\s?E\s?S\s?A\s+D\s?E\s+E\s?N\s?T|"
                    r"\bA[ñn]o del\b|^\s*\d{1,3}\s*$")
_ASKS = re.compile(r"(?i)\binform(?:e|es|ar|aci[óo]n)\b")
TYPES = {"comunicacion": ("PC", "Proyecto de comunicación"),
         "resolucion": ("PR", "Proyecto de resolución")}


def senadores_section(text):
    """The section of an Asuntos Entrados holding the senators' projects:
    "SENADORES  DESTINO" (recent) or "PROYECTOS PRESENTADOS  DESTINO" (older)."""
    m = (re.search(r"\n\s*SENADORES\s+DESTINO", text or "")
         or re.search(r"\n\s*PROYECTOS\s+PRESENTADOS\s+DESTINO", text or ""))
    if not m:
        return ""
    rest = text[m.end():]
    end = re.search(r"\n\s*[A-ZÁÉÍÓÚ ]{8,60}\s{3,}DESTINO", rest)
    return rest[:end.start()] if end else rest


def _paragraphs(lines):
    out, cur = [], []
    for ln in lines:
        if ln.strip():
            cur.append(ln.strip())
        elif cur:
            out.append(" ".join(cur))
            cur = []
    if cur:
        out.append(" ".join(cur))
    return [" ".join(p.split()) for p in out]


def _committee(lines, i):
    """The committee lines after an S. number: upper-case lines (blank ones
    between them allowed) up to the first line with lower-case words."""
    got, j = [], i
    while j < len(lines) and len(got) < 6:
        ln = lines[j].strip()
        if ln and (_LOWER.search(ln) or _SNUM.match(ln)):
            break
        if ln:
            got.append(ln)
        elif got and j + 1 < len(lines) and not lines[j + 1].strip():
            j += 1
            break
        j += 1
    return " ".join(got) or None, j


def _names(who):
    """Senators' names as the headers print them: upper case, joined by 'y'."""
    return who if who and not _LOWER.search(re.sub(r"(?i)\b(?:y|e|otros|otras)\b", "", who)) else None


def _split_who(who, words):
    """'BASUALDO solicitando se agilice ...' (no comma after the name): the names
    up to the first lower-case word that is not part of a name, the rest back to
    the words."""
    toks = (who or "").split()
    keep = {"y", "e", "de", "del", "la", "las", "los", "el", "otros", "otras", "senador",
            "senadora", "reproducido"}
    for k, tok in enumerate(toks):
        if _LOWER.search(tok) and fold(tok).strip(",;") not in keep and tok[:1].islower():
            return " ".join(toks[:k]).strip(" ,;") or None, " ".join(toks[k:] + [words]).strip()
    return who, words


def entries_in(text):
    """Every project in the senators' section, either layout:
    [{'number', 'year', 'kind' (folded: 'ley', 'comunicacion', ...), 'senators', 'words',
    'committee'}]. A header's senators and kind carry to the entries below it."""
    lines = [ln for ln in (senadores_section(text) or "").split("\n") if not _NOISE.search(ln)]
    out, pending, kind, who, lead, i = [], [], None, None, "", 0
    while i < len(lines):
        m = _SNUM.match(lines[i])
        if not m:
            pending.append(lines[i])
            i += 1
            continue
        committee, i = _committee(lines, i + 1)
        body = []
        for para in _paragraphs(pending):
            if not _LOWER.search(para):             # a stray committee line
                continue
            h = _HEAD_FULL.match(para)
            if h and _names(h.group(2)):
                kind, who, lead, body = fold(h.group(1)), h.group(2), "", []
                continue
            h = _HEAD_TYPE.match(para)
            if h:
                kind, lead, body = fold(h.group(1)), "", []
                continue
            h = _HEAD_WHO.match(para)
            if h and _names(h.group(1)) and not _FULL.match(para):
                who, kind, lead, body = h.group(1), None, "", []
                continue
            if _LEAD.match(para):                   # an intro shared by the items below
                f = _FULL.match(para)
                b = _BARE.match(para)
                if f:
                    kind = fold(f.group(1))
                    who, lead = _split_who(f.group(2), f.group(3))
                elif b:
                    kind, lead = fold(b.group(1)), b.group(2)
                body = []
                continue
            if _START.match(para):
                body, lead = [], ""                 # a new project: what came before was not
            body.append(para)
        pending = []
        words = " ".join(body)
        e_kind, e_who = kind, who
        if lead and not _START.match(words):
            words = lead + " " + words
        f = _FULL.match(words)
        if f:
            e_kind = fold(f.group(1))
            e_who, words = _split_who(f.group(2), f.group(3))
            kind, who, lead = e_kind, e_who, ""     # the next bare entries are theirs too
        else:
            b = _BARE.match(words)
            if b:
                e_kind, words = fold(b.group(1)), b.group(2)
        if not words or not e_kind:
            continue
        out.append({"number": m.group(1).replace(".", ""), "year": m.group(2), "kind": e_kind,
                    "senators": " ".join((e_who or "").split()) or None,
                    "words": " ".join(words.split()), "committee": committee})
    return out


def requests_in(text):
    """The pedidos de informes: [{'number', 'year', 'type', 'kind', 'senators',
    'words', 'committee'}]. A project of COMUNICACIÓN or RESOLUCIÓN whose words
    ask for information."""
    out = []
    for e in entries_in(text):
        if e["kind"] not in TYPES or not _ASKS.search(e["words"]):
            continue
        code, label = TYPES[e["kind"]]
        out.append({"number": e["number"], "year": e["year"], "type": code, "kind": label,
                    "senators": e["senators"] or "", "words": e["words"],
                    "committee": e["committee"]})
    return out


def asuntos(rows, since):
    """[(date, [url, ...])] from the export, oldest first. A sitting with more than
    one Asuntos Entrados (two sessions on 1 June 2016) reads them all as one; a
    Word copy listed beside the PDF (2 November 2011) is left for the PDF; the
    file names carry spaces and accents ("SESION 17-09-14.pdf", "sesión08-06-2016.pdf"),
    sent percent-encoded (23 October 2026: Chris, 'Do whatever else is possible for
    parity')."""
    by = {}
    for r in rows:
        url = local_url(r.get("URL"))
        date = dmy(r.get("FECHA REUNION")) or (r.get("FECHA REUNION") or "")[:10]
        if not url or not re.match(r"\d{4}-\d{2}-\d{2}$", date or "") or date < since:
            continue
        url = quote(url, safe=":/%?=&")
        if url not in by.setdefault(date, []):
            by[date].append(url)
    out = []
    for date in sorted(by):
        pdfs = [u for u in by[date] if ".pdf/" in u.lower() or u.lower().endswith(".pdf")]
        out.append((date, pdfs or by[date]))
    return out


def questions(run):
    try:
        rows = load_export(run.client.get_bytes(OPEN.format("ExportarListadoAsuntosEntrados"),
                                                FEED, "asuntos-entrados", timeout=TIMEOUT))
    except (FetchError, ValueError) as exc:
        run.gap("Senate Asuntos Entrados list unreadable: {0}".format(str(exc)[:100]))
        return
    todo = asuntos(rows, run.since)
    run.log("  [asuntos entrados] {0} Senate sitting(s) since {1}".format(len(todo), run.since))
    for date, urls in todo:
        doc_id = "ae/{0}".format(date)
        version, status = cs.read_state(run.conn, CC, doc_id)
        if status == "read" and version == READER:
            if not run.dry_run:
                cs.seen(run.conn, CC, doc_id, run.today)
                run.conn.commit()
            continue
        if run.out_of_time("asuntos entrados", run.docs):
            return
        texts = []
        for url in urls:
            try:
                raw = run.client.get_bytes(url, FEED, "ae-{0}".format(date), timeout=TIMEOUT)
                texts.append(pdf_text(raw) if raw[:5].startswith(b"%PDF") else "")
            except (FetchError, ValueError) as exc:
                if not cs.not_found(exc):
                    run.gap("Asuntos Entrados {0} unreadable: {1}".format(date, str(exc)[:100]))
        text = "\n".join(t for t in texts if t)
        if not texts:
            continue
        if not text:
            run.gap("Asuntos Entrados {0}: no text".format(date))
            continue
        got = requests_in(text)
        matched = 0
        for q in got:
            title = "{0} S-{1}/{2}: {3}".format(q["kind"], q["number"], q["year"],
                                                q["words"][0].upper() + q["words"][1:])
            m = cs.classify_question(run.taxes, q["words"])
            if not m:
                continue
            matched += 1
            run.question({"question_id": "S-{0}/{1}".format(q["number"], q["year"]),
                          "kind": "request", "date": date, "title": title[:600], "text": None,
                          "asker": q["senators"].title(), "party": None,
                          "addressee": "Poder Ejecutivo" if re.search(
                              r"(?i)poder ejecutivo|ministerio|jefatura", q["words"]) else None,
                          "answered": "untracked",
                          "url": VER_EXP.format(q["number"], q["year"], q["type"])}, m)
        run.read(doc_id, "questions", date, READER, len(got), matched, len(text))
        run.log("  [asuntos entrados] {0}: {1} pedido(s) de informes, {2} on our ground".format(
            date, len(got), matched))


if __name__ == "__main__":
    sys.exit(cs.main(CC, {"speeches": speeches, "questions": questions}, doc=__doc__,
                     configure=configure))
