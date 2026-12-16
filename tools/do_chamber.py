#!/usr/bin/env python3
"""Dominican Republic: what was said in the Cámara de Diputados.

    python3 tools/do_chamber.py                      # the weekly window (see speech_since)
    python3 tools/do_chamber.py --since 2020-08-16 --until 2024-08-15   # a past period
    python3 tools/do_chamber.py --dry-run
    python3 tools/do_chamber.py --reclassify

Built 13 November 2026 (Chris: "proceed filling other gaps"; the store held
no Dominican speech at all), on the shared chamber layer
(src/chamber_store.py). THE CHAMBER ONLY: the Senate publishes actas with
vote totals and no transcript the SIL serves.

THE SOURCE: the SIL Ciudadano's session documents, the same open JSON API
tools/do_rollcalls.py and src/amendtext_do.py read:

  * www.diputadosrd.gob.do/sil/api/sesion/documentos?page=1&id=<sesionId>&periodoId=<p>
    lists a sitting's documents. A recent sitting lists "Debates de la sesión
    N del ..." (the verbatim transcript, posted the day after: 94 pages for
    28 October 2026). Once the sitting's "Acta N del ..." is published (two to
    nine months later) the Debates entry is gone and the Acta stands in its
    place: every sitting checked from June 2026 back to July 2022 (13) listed
    an Acta and no Debates. Samples: tests/fixtures/do/debates/README.txt.
  * s-sil.camaradediputados.gob.do:8095/ReportesGenerales/VerDocumento?documentoId=<id>
    serves the PDF (text layer, read with pypdf through src/pq_scan, no OCR).

TWO LAYOUTS, one reader each:

  * DEBATES: each contribution opens on a heading line, "Diputado Amado
    Antonio Díaz Jiménez:", "Diputada vicepresidenta en funciones de
    presidenta Dharuelly Leany D'Aza Caraballo:", then the words in curly
    quotes (on the same line or the next). "A viva voz..." marks an off-mic
    remark (never stored). Every page repeats a five-line running head and
    "Página N de M", dropped.
  * ACTA: an index of the agenda and its speakers first (not read), then a
    narrative record in which each contribution is introduced in the third
    person, "En uso de su turno, el diputado Miguel Ángel de los Santos
    Figueroa expresó:  “...”", the verb varying (dijo, precisó, señaló,
    indicó...), then the quoted words. The vote blocks ("Votación 001 /
    Sometida a votación ... que dice: “...”") are not speech and carry no
    such introduction. Pages repeat "ACTA NO. N DEL ... PÁGINA NO. N DE M".

pypdf breaks words with stray spaces ("Pacheco Os oria", "d iputado"): the
introductions allow them, and a speaker is joined to do_members (every
deputy a vote record names, both periods) by the name with spaces and
accents removed, exactly or as the one roster name the label contains.
Otherwise the record's own label is kept and no member is guessed.

The chair (the presidente or whoever presides "en funciones de
presidente/a") and the Secretaría are never stored. The transcripts carry
no agenda headings, so the debate is the sitting (the document's own name);
a speech is classified on its own words only (the chamber layer's tier-1
passage rule).

WHICH SITTINGS: do_sessions (written by tools/do_rollcalls.py, both periods),
newest first, from speech_since() (the weekly) or --since/--until (the
history plan, the 2020-2024 period). A sitting with neither document yet is
read when one appears (not a gap). A sitting already read is not read again
when its Debates give way to the Acta (the words are the same); a new
READER version re-reads.

PDFs are not archived (archive=False, as src/amendtext_do.py does for the
same actas: 2 to 3 MB each); the session listings are.

Exit codes as every chamber collector: 0, 3 (stored with gaps), 1.
"""

from __future__ import annotations

import datetime
import json
import os
import re
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import chamber_store as cs  # noqa: E402
from src.http import FetchError  # noqa: E402

CC = "do"
FEED = "do-chamber"
CHAMBER = "Cámara de Diputados"
DOCS = "https://www.diputadosrd.gob.do/sil/api/sesion/documentos?page=1&id={0}&periodoId={1}"
DOC_URL = "https://s-sil.camaradediputados.gob.do:8095/ReportesGenerales/VerDocumento?documentoId={0}"
PERIOD_IDS = {"2024-2028": 2761, "2020-2024": 2760}
DEFAULT_PERIOD_ID = 2761
TIMEOUT = 180
THROTTLE_S = 1.0
MAX_PDFS = 6              # transcripts read in one weekly run, at most
SPEECH_LOOKBACK_DAYS = 60
SPEECH_YEARS_BACK = 1     # the weekly reaches back to 1 January of last year
READER = "do-2"     # 17 November 2026: acta intros without el/la, "quien ...", phrases


def configure(client):
    if hasattr(client, "set_host_throttle"):
        client.set_host_throttle("www.diputadosrd.gob.do", THROTTLE_S)
        client.set_host_throttle("s-sil.camaradediputados.gob.do", THROTTLE_S)


def fold(text):
    return "".join(c for c in unicodedata.normalize("NFKD", text or "")
                   if not unicodedata.combining(c)).lower()


def squash(text):
    """Letters only, folded: 'Pacheco Os oria' and 'PACHECO OSORIA' agree."""
    return re.sub(r"[^a-z]", "", fold(text))


def pdf_text(raw):
    from src import pq_scan
    text, _method = pq_scan.pdf_text(raw, "spa")
    return text or ""


def pick_document(listing):
    """(kind, documentoId, name) of the sitting's transcript: its Debates if
    listed, else its Acta (never a 'Minuta'), else None."""
    rows = (listing or {}).get("results") or []
    for kind, pattern in (("debates", r"^debates de la sesi"), ("acta", r"^acta\s+\d")):
        for r in rows:
            name = (r.get("documento") or "").strip()
            if re.match(pattern, fold(name)) and r.get("id"):
                return kind, r["id"], name
    return None


# --- the speaker -------------------------------------------------------------------

# The offices printed before a name: "presidente", "vicepresidenta en funciones
# de presidenta", "secretario ad hoc".
_OFFICE = re.compile(r"(?i)^(?:(?:vice\s?)?p\s?r\s?e\s?s\s?i\s?d\s?e\s?n\s?t\s?[ea]|"
                     r"s\s?e\s?c\s?r\s?e\s?t\s?a\s?r\s?i\s?[oa]|en\s+funciones\s+de|ad\s+hoc|"
                     r"interin[oa]|\s)+\b")


def split_label(label):
    """('presidente' | '', name) from 'presidente Alfredo Pacheco Osoria'."""
    label = " ".join((label or "").split())
    m = _OFFICE.match(label)
    office = m.group(0).strip() if m else ""
    return office, label[m.end():].strip() if m else label


def is_chair(office):
    """Whoever presides (the presidente, or anyone 'en funciones de presidente/a')
    or the Secretaría; spaces ignored (pypdf splits words). A vicepresidente
    speaking from the floor is a member like any other."""
    o = squash(office)
    return o.startswith("president") or "enfuncionesdepresident" in o or "secretari" in o


def roster(conn):
    try:
        return [(r[0], r[1], r[2]) for r in conn.execute(
            "SELECT member_key, name, party FROM do_members WHERE name IS NOT NULL")]
    except Exception:                               # noqa: BLE001
        return []


def resolve(name, members):
    """(member_key, name, party) of the one deputy the name is, or None."""
    want = squash(name)
    if len(want) < 6:
        return None
    exact = [m for m in members if squash(m[1]) == want]
    if len(exact) == 1:
        return exact[0]
    if exact:
        return None
    inside = [m for m in members if len(squash(m[1])) >= 8
              and (squash(m[1]) in want or want in squash(m[1]))]
    return inside[0] if len(inside) == 1 else None


# --- the debates layout ------------------------------------------------------------

_DEB_RUNNING = re.compile(
    r"(?i)^\s*(?:C[ÁA]MARA DE DIPUTADOS(?: DE LA REP[ÚU]BLICA DOMINICANA)?|"
    r"DEPARTAMENTO DE ELABORACI[ÓO]N DE ACTAS.*|UNIDAD DE TRANSCRIPCIONES.*|"
    r"DEBATES DE LA SESI[ÓO]N .*|P[áa]gina \d+ de \d+|=== page \d+ ===)\s*$")
_HEADING = re.compile(r"^\s*D\s?i\s?p\s?u\s?t\s?a\s?d\s?([oa])\s+([^“\"”:]{3,200}?)\s*:\s*(.*)$")
_VIVA = re.compile(r"(?i)^\s*a viva voz")
_OPEN = ("“", "\"")


def debates_turns(text):
    """[{'office', 'name', 'text'}] from a Debates transcript's text."""
    lines = [ln for ln in (text or "").split("\n") if not _DEB_RUNNING.match(ln)]
    out, cur = [], None
    for k, ln in enumerate(lines):
        m = _HEADING.match(ln)
        if m:
            rest = m.group(3).strip()
            nxt = rest or next((x.strip() for x in lines[k + 1:k + 4] if x.strip()), "")
            if nxt.startswith(_OPEN):
                office, name = split_label(m.group(2))
                cur = {"office": office, "name": name, "words": [rest] if rest else []}
                out.append(cur)
                continue
        if _VIVA.match(ln):
            cur = None
            continue
        if cur is not None and ln.strip():
            cur["words"].append(ln.strip())
    return [_finish(t) for t in out]


def _finish(t):
    words = " ".join(" ".join(t.pop("words")).split())
    words = words.strip()
    if words[:1] in _OPEN:
        words = words[1:]
    # The quoted words end at the closing quote ("”." or "”"); anything after
    # it belongs to no one (a page's stray line).
    end = words.rfind("”")
    if end > 0:
        words = words[:end]
    t["text"] = words.strip()
    return t


# --- the acta layout ---------------------------------------------------------------

_ACTA_RUNNING = re.compile(r"(?i)^\s*(?:C[ÁA]MARA DE DIPUTADOS|ACTA NO\.? .*P[ÁA]GINA NO\.? .*|"
                           r"=== page \d+ ===)\s*$")
# "..., el diputado Miguel Ángel de los Santos Figueroa expresó:  “", the
# office and name lazily up to one verb word (which may itself be split).
# "la diputada X expresó: “", and (17 November 2026, actas 233710 and
# 247434) without "el/la", with "quien" or "se" before the verb, and with a
# phrase after it: "diputado X quien expuso lo transcrito a continuación: “",
# "... quien señaló lo siguiente: “", "... se manifestó como sigue: “",
# "... desarrolló la siguiente intervención: “". The phrase must start with
# lo/la/las/como so a name is never cut short into a "verb". "hizo uso de la
# palabra y dijo" too. A "name" holding another "Diputado" is a list of
# signatories (a committee's report), not a speaker.
_INTRO = re.compile(r"\b(?:(?:el|la)\s+)?d\s?i\s?p\s?u\s?t\s?a\s?d\s?([oa])\s+"
                    r"([^:“”\n.;,]{3,200}?)\s+(?:quien\s+|se\s+|hizo\s+uso\s+de\s+la\s+palabra\s+y\s+)?(?!dice\b|dicen\b|quien\b)([a-záéíóúñ]{1,14})"
                    r"(?:\s+(?:lo|la|las|como)\b[^:“”.;]{0,40}?)?\s*:\s*“", re.I)


_LISTED = re.compile(r"(?i)\bd\s?i\s?p\s?u\s?t\s?a\s?d\s?[oa]")


def acta_turns(text, intro=_INTRO):
    """[{'office', 'name', 'text'}] from an Acta's narrative record."""
    body = "\n".join(ln for ln in (text or "").split("\n") if not _ACTA_RUNNING.match(ln))
    flat = " ".join(body.split())
    out = []
    for m in intro.finditer(flat):
        start = m.end()
        end = flat.find("”", start)
        if end < 0:
            continue
        office, name = split_label(m.group(2))
        if _LISTED.search(name):
            continue
        out.append({"office": office, "name": name, "text": flat[start:end].strip()})
    return out


# --- the run -----------------------------------------------------------------------

def speech_since(run):
    """The weekly's window, widened to SPEECH_LOOKBACK_DAYS and to 1 January of
    the year before; an explicit earlier --since (the history plan) stands."""
    today = datetime.date.fromisoformat(run.today)
    from src import sweep
    back = (today - datetime.timedelta(days=sweep.days(SPEECH_LOOKBACK_DAYS, run.conn))).isoformat()
    if sweep.daily():
        return min(run.since, back)          # the weekly reads back to the floor
    floor = "{0}-01-01".format(today.year - SPEECH_YEARS_BACK)
    return min(run.since, back, floor)


def sittings(run, since):
    """[(date, session_id, number, period)] from do_sessions, newest first."""
    rows = run.conn.execute(
        "SELECT date, session_id, number, period FROM do_sessions WHERE date >= ? "
        "AND (? IS NULL OR date <= ?) ORDER BY date DESC, session_id DESC",
        (since, run.until, run.until)).fetchall()
    return [tuple(r) for r in rows if r[0]]


def due(conn, doc_id):
    version, status = cs.read_state(conn, CC, doc_id)
    return status != "read" or version is None or not version.endswith(READER)


def speeches(run):
    since = speech_since(run)
    listed = sittings(run, since)
    members = roster(run.conn)
    run.log("  [debates] {0} sitting(s) since {1}".format(len(listed), since))
    if not listed and run.until:
        # A past period whose sittings the votes backfill has not stored yet:
        # a gap, so the history plan does not record the period done empty.
        run.gap("no sittings stored between {0} and {1}; tools/do_rollcalls.py "
                "--period reads them first".format(since, run.until))
        return
    cap = MAX_PDFS if run.since >= cs.FIRST_RUN_FROM else None
    fetched = 0
    for date, sid, number, period in listed:
        doc_id = "cd/sesion/{0}".format(sid)
        if not due(run.conn, doc_id):
            if not run.dry_run:
                cs.seen(run.conn, CC, doc_id, run.today)
                run.conn.commit()
            continue
        if cap is not None and fetched >= cap:
            run.log("  [debates] {0} transcript(s) read, the most one run reads; the rest "
                    "next run".format(fetched))
            return
        if run.out_of_time("transcripts", fetched):
            return
        try:
            listing = run.client.get_json(
                DOCS.format(sid, PERIOD_IDS.get(period, DEFAULT_PERIOD_ID)), FEED,
                "sesion-docs-{0}".format(sid))
        except (FetchError, ValueError) as exc:
            run.gap("documents of session {0} ({1}) unreadable: {2}".format(
                number, date, str(exc)[:100]))
            continue
        doc = pick_document(listing)
        if doc is None:
            continue                                # neither posted yet: read when it is
        kind, doc_no, name = doc
        url = DOC_URL.format(doc_no)
        try:
            raw = run.client.get_bytes(url, FEED, "{0}-{1}".format(kind, doc_no),
                                       timeout=TIMEOUT, archive=False)
        except FetchError as exc:
            if not cs.not_found(exc):
                run.gap("{0} {1} of session {2} unreadable: {3}".format(
                    kind, doc_no, number, str(exc)[:100]))
            continue
        fetched += 1
        try:
            text = pdf_text(raw)
        except Exception as exc:                    # noqa: BLE001 - a broken PDF is a gap
            run.gap("{0} {1} of session {2}: no text ({3})".format(kind, doc_no, number,
                                                                  str(exc)[:80]))
            continue
        turns = debates_turns(text) if kind == "debates" else acta_turns(text)
        process(run, doc_id, date, url, name, kind, turns, members)


def process(run, doc_id, date, url, debate, kind, turns, members):
    title = cs.classify_title(run.taxes, debate)
    matched, chars, said, keep = 0, 0, 0, []
    # A re-read in a newer READER finds turns the old one missed, which
    # shifts the turn numbers: a speech already stored keeps its id (found
    # by its words), so a stance read against it stays on it; a new one
    # gets an id of this version.
    known = {} if run.dry_run else {
        (text or "")[:200]: sid for sid, text in run.conn.execute(
            "SELECT speech_id, text FROM {0}_speeches WHERE doc_id=?".format(CC), (doc_id,)).fetchall()}
    taken = set(known.values())
    for n, t in enumerate(turns, 1):
        if is_chair(t["office"]) or not t["text"]:
            continue
        said += 1
        chars += len(t["text"])
        m = cs.classify_speech(run.taxes, t["text"], title)
        if not m:
            continue
        matched += 1
        who = resolve(t["name"], members)
        sid = known.get(t["text"][:200])
        if sid is None:
            sid = "{0}#{1}".format(doc_id, n)
            if sid in taken:
                sid = "{0}#{1}-{2}".format(doc_id, n, READER)
        taken.add(sid)
        keep.append(sid)
        run.speech({"speech_id": sid, "doc_id": doc_id, "date": date, "chamber": CHAMBER,
                    "debate_id": cs.short_id(doc_id), "debate": debate,
                    "speaker": who[1] if who else t["name"],
                    "party": who[2] if who else None, "role": "member",
                    "person_id": who[0] if who else None, "text": t["text"], "url": url,
                    "title_areas": title.areas}, m)
    if not run.dry_run:
        cs.forget_speeches(run.conn, CC, doc_id, keep)
    run.read(doc_id, "speeches", date, "{0}-{1}".format(kind, READER), said, matched, chars,
             "read" if turns else "partial")
    run.log("  [{0}] {1}: {2} contribution(s), {3} on our ground".format(
        kind, doc_id, said, matched))


if __name__ == "__main__":
    sys.exit(cs.main(CC, {"speeches": speeches}, doc=__doc__, configure=configure))
