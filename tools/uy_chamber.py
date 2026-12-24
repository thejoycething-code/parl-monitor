#!/usr/bin/env python3
"""Uruguay: what was said in the Cámara de Representantes, February 2020 on.

    python3 tools/uy_chamber.py --only speeches            # the weekly step: up to 4 new Diarios
    python3 tools/uy_chamber.py --only speeches --since 2020-02-15 --until 2025-02-14
    python3 tools/uy_chamber.py --reclassify

Built 13 December 2026 (Chris: "keep going in every thread closing gaps"), on
the shared chamber layer (src/chamber_store.py).

THE SOURCE: the Diario de Sesiones PDFs tools/uy_diario.py reads the vote
totals from, found the same way (uy_sittings, filled by tools/uy_rollcalls.py
from the Cámara's own index). The Diario is the whole transcript. It appears
months after the sitting, so these speeches are for the record, not for alerts.
Files before February 2020, and a few since, are no longer on the site (404):
those are read from the Internet Archive's copy where it took one (archived();
15 December 2026: 298 of the 682 listed, all 43 of 2019 and 21 of 2018). The Senate is not
read: parlamento.gub.uy refuses us.

THE TEXT. Two layouts: two columns to 2021 or so, one column since. pypdf's
plain text keeps the columns in reading order but drops stray spaces into
words ('eut anasia', 'de l embrión'), which would hide a term; its layout mode
spaces words rightly but sets the columns side by side. So the plain text is
read, and two pieces are joined only when the layout text of the SAME Diario
holds the joined word and not both pieces as words of their own (mend()).

A contribution opens on 'SEÑOR PREVE COCCO (Federico).-' and runs to the next
one or to the next numbered section ('9.- Muerte digna. (Regulación)'), whose
title is the debate. A line of its own in brackets is the record's note
('(Murmullos)'); the dash after it ('——') resumes whoever was speaking. The
Presidency and the Secretaría are never stored.

WHO SPOKE. The current legislature's roll is the only one held (uy_members),
so a speaker since 15 February 2025 is joined to it when exactly one name on it
fits the surnames and the given name; before that the Diario's own name is
kept, with no party, and no member is guessed.

Exit codes as every chamber collector: 0, 3 (stored with gaps), 1.
"""

from __future__ import annotations

import datetime
import io
import os
import re
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import chamber_store as cs  # noqa: E402
from src import sweep  # noqa: E402  (daily sweeps, 16 December 2026)
from src.http import FetchError  # noqa: E402

CC = "uy"
FEED = "uy-chamber"
CHAMBER = "Cámara de Representantes"
HOST = "www.diputados.gub.uy"
READER = "uy-1"
TIMEOUT = 180
THROTTLE_S = 2.0
ARCHIVE = "web.archive.org"
ARCHIVE_S = 4.0
CDX = ("https://web.archive.org/cdx/search/cdx?url=diputados.gub.uy/wp-content/uploads/&matchType=prefix"
       "&filter=original:.*/(d%7CDiario-%3F)%5B0-9%5D%7B4%7D%5B%5E/%5D*%5C.pdf&filter=statuscode:200&collapse=urlkey&fl=timestamp,original")
COPY = "https://web.archive.org/web/{0}id_/{1}"
MAX_PDFS = 4               # Diarios a weekly run reads, at most
WEEKLY_DAYS = 400          # the index runs months behind the sittings
ROLL_FROM = "2025-02-15"   # the L legislature, whose roll uy_members holds


# The end of 2008, whose index the Cámara no longer gives: ten Diarios it put up in
# 2014 and took down again, so no address of the site's: the Internet Archive's copy
# is read, over https. Nº 3546 is the sitting on the sexual and reproductive health
# bill, vetoed ten days later (16 December 2026).
EARLY = tuple((n, date, None) for n, date in (
    (3545, "2008-10-22"), (3546, "2008-11-04"), (3547, "2008-11-05"), (3548, "2008-11-11"),
    (3549, "2008-11-12"), (3550, "2008-11-18"), (3551, "2008-11-26"), (3552, "2008-12-01"),
    (3553, "2008-12-02"), (3554, "2008-12-03")))


def configure(client):
    if hasattr(client, "set_host_throttle"):
        client.set_host_throttle(HOST, THROTTLE_S)
        client.set_host_throttle(ARCHIVE, ARCHIVE_S)


def fold(text):
    return "".join(c for c in unicodedata.normalize("NFD", text or "")
                   if unicodedata.category(c) != "Mn").lower()


# --- the text --------------------------------------------------------------------------

_LETTERS = re.compile(r"[^\W\d_]+")
ONE_LETTER = frozenset("aeouyó")


def pdf_texts(raw):
    """(plain, layout) text of a PDF."""
    import pypdf
    pages = pypdf.PdfReader(io.BytesIO(raw)).pages
    return ("\n".join(p.extract_text() or "" for p in pages),
            "\n".join(p.extract_text(extraction_mode="layout") or "" for p in pages))


def vocabulary(layout):
    return {w for w in (m.lower() for m in _LETTERS.findall(layout or ""))
            if len(w) > 1 or w in ONE_LETTER}


def mend(line, words):
    """The line with pypdf's stray spaces taken out of its words."""
    lead = line[:len(line) - len(line.lstrip())]
    toks = line.split()
    out = []
    for tok in toks:
        while out:
            a = re.search(r"[^\W\d_]+$", out[-1])
            b = re.match(r"[^\W\d_]+", tok)
            if not (a and b):
                break
            left, right = a.group(0).lower(), b.group(0).lower()
            if left + right in words and not (left in words and right in words):
                tok = out.pop() + tok
                continue
            break
        out.append(tok)
    return lead + " ".join(out)


_RUNNING = re.compile(r"C[ÁA]MARA DE REPRESENTANTES")
_DAY = re.compile(r"(?i)\b(?:lunes|martes|mi[ée]rcoles|jueves|viernes|s[áa]bado|domingo)\b.*\b20\d\d")


def lines_of(plain, layout):
    """The Diario's lines, words mended, running heads dropped."""
    words = vocabulary(layout)
    for line in (plain or "").splitlines():
        if _RUNNING.search(line) and _DAY.search(line):
            continue
        yield mend(line, words)


# --- the transcript ----------------------------------------------------------------------

# 'SEÑOR PREVE COCCO (Federico).-', 'SEÑORA MINISTRA DE SALUD PÚBLICA (Karina Rando).-'.
_TURN = re.compile(r"^\s*SEÑORA?\s+([A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜ,.'’ -]{1,90}?)\s*(?:\(([^)\n]{1,80})\))?\s*"
                   r"\.\s*[-–—]\s*(.*)$")
_MANY = re.compile(r"^\s*(?:VARIOS|VARIAS)?\s*SEÑOR(?:ES|AS)\s+[A-ZÁÉÍÓÚÑÜ ]{4,60}\.\s*[-–—]")
_SECTION = re.compile(r"^\s*(\d{1,3})\s*\.-\s+(\S.*?)\s*$")
_LEADER = re.compile(r"\.{5,}|…{2,}")
_NOTE = re.compile(r"^\s*\([^()]*(?:\([^()]*\)[^()]*)*\)\s*\.?\s*$")
SECTION_SKIP = 4           # a section number this far past the last is a list, not a section


def role_of(label):
    l = fold(label).upper()
    if l.startswith(("MINISTR", "SUBSECRETARI", "PROSECRETARIA DE LA PRES")):
        return "minister"
    if re.match(r"(VICE)?PRESIDENT[EA]\b|PRO?SECRETARI|SECRETARI", l):
        return "chair"
    return "member"


def _join(text, line):
    line = line.strip()
    broken = re.search(r"[^\W\d_]( ?-)$", text)          # 'depar-' / 'parti -', then 'cular'
    if broken and line[:1].islower():
        return text[:broken.start(1)] + line
    return (text + " " + line).strip()


def turns(lines):
    """[{'label', 'given', 'role', 'section', 'debate', 'text'}] in order."""
    lines = list(lines)
    first = next((i for i, l in enumerate(lines) if _TURN.match(l)), None)
    if first is None:
        return []
    start = next((i for i in range(first, -1, -1) if re.match(r"^\s*1\s*\.-\s", lines[i])
                  and not _LEADER.search(lines[i])), 0)
    out, cur, number, title, titling = [], None, 0, "", False
    for line in lines[start:]:
        if not line.strip():
            titling = False
            continue
        s = _SECTION.match(line)
        if s and not _LEADER.search(line) and number < int(s.group(1)) <= number + SECTION_SKIP:
            number, title, cur, titling = int(s.group(1)), s.group(2), None, True
            continue
        m = _TURN.match(line)
        if m:
            titling = False
            label = " ".join(m.group(1).split()).strip(" ,.")
            cur = {"label": label, "given": " ".join((m.group(2) or "").split()),
                   "role": role_of(label), "section": number, "debate": title,
                   "paras": [m.group(3).strip()] if m.group(3).strip() else []}
            out.append(cur)
            continue
        if titling:
            if line[:1].isspace() or line.lstrip()[:1] in "—–(" or title[-1:] in ".)":
                titling = False
            else:
                title = _join(title, line)
                continue
        if _MANY.match(line):
            cur = None
            continue
        if cur is None or _NOTE.match(line):
            continue
        dashed = line.lstrip()[:1] in "—–"
        text = line.strip().lstrip("—–").strip()
        if not text:
            continue
        # A leading space is the Diario's paragraph indent.
        if dashed or line[:1].isspace() or not cur["paras"]:
            cur["paras"].append(text)
        else:
            cur["paras"][-1] = _join(cur["paras"][-1], text)
    for t in out:
        t["text"] = "\n".join(t.pop("paras")).strip()
    return out


# --- who spoke ---------------------------------------------------------------------------

def roll(conn):
    """[(name as stored, surnames, given names, party)] of the current roll."""
    out = []
    for name, party in conn.execute("SELECT name, party FROM uy_members WHERE chamber='representantes'"):
        sur, _, given = (name or "").partition(",")
        out.append((name, fold(sur).split(), fold(given).split(), party))
    return out


def resolve(label, given, date, members):
    """The one member of the current roll the Diario's name is, or None."""
    sur, first = fold(label).split(), fold(given).split()
    if (date or "") < ROLL_FROM or not sur or not first:
        return None
    hits = [m for m in members if m[1][:len(sur)] == sur and all(g in m[2] for g in first)]
    return hits[0] if len(hits) == 1 else None


def title_case(words):
    return " ".join(w if w.lower() in ("de", "del", "la", "los", "las", "y") and w.islower()
                    else w.capitalize() for w in (words or "").split())


def speaker(t):
    if t["role"] != "member":
        return "{0} ({1})".format(title_case(t["label"]), t["given"]) if t["given"] else title_case(t["label"])
    return "{0} {1}".format(t["given"], title_case(t["label"])).strip()


def archived(listing):
    """{Diario number: address of the archive's copy} from its list of captures;
    the file under its plain name before a second upload ('d4221-1.pdf'), and a
    'd' file before the Diarios the site also held as 'Diario-4180_S034DEFINITIVO.pdf'
    (2015 to January 2019, some of them in no other copy)."""
    out = {}
    for line in listing.splitlines():
        m = re.match(r"(\d{14}) (https?://\S+/(d|Diario-?)(\d{4})(\D[^/]*)?\.pdf)$", line.strip())
        if not m:
            continue
        rank = 0 if m.group(3) == "d" and not m.group(5) else 1 if m.group(3) == "d" else 2
        number = int(m.group(4))
        if number not in out or rank < out[number][0]:
            out[number] = (rank, COPY.format(m.group(1), m.group(2)))
    return {number: copy for number, (_, copy) in out.items()}


def fetch(run, diario, url):
    """(the PDF, the address it was read from). A file the site no longer has, or
    cannot give now (502 all round on 15 December 2026), is asked of the Internet
    Archive; with no copy there, the site's own answer stands. No address (EARLY):
    the Archive alone."""
    try:
        if not url:
            raise FetchError("Diario {0}".format(diario), FEED, "d{0}".format(diario), 0, "taken down, and no copy")
        return run.client.get_bytes(url, FEED, "d{0}".format(diario), timeout=TIMEOUT, archive=False), url
    except FetchError as exc:
        if getattr(run, "copies", None) is None:
            try:
                run.copies = archived(run.client.get_bytes(CDX, FEED, "archive-list", timeout=TIMEOUT,
                                                           archive=False).decode("utf-8", "replace"))
            except FetchError as why:
                run.gap("the Internet Archive's list of copies is unreadable: {0}".format(str(why)[:100]))
                run.copies = {}
        if diario not in run.copies:
            raise exc
        copy = run.copies[diario]
        return run.client.get_bytes(copy, FEED, "d{0}".format(diario), timeout=TIMEOUT, archive=False), copy


# Files before this day were taken off the site (checked 15 and 18 December
# 2026; www.diputados.gub.uy now refuses the Mini, so the 404 no longer shows).
REMOVED_BEFORE = "2020-02-15"


def removed(run, diario, date):
    """True for a Diario of before February 2020 the site no longer holds and
    the Internet Archive never copied: gone for good, not owed. Only once the
    Archive's list was read, so a failed list never closes a day."""
    return bool(date and date < REMOVED_BEFORE and getattr(run, "copies", None)
                and diario not in run.copies)


# --- the run -----------------------------------------------------------------------------

def due(conn, doc_id):
    version, status = cs.read_state(conn, CC, doc_id)
    return status != "read" or version != READER


def speeches(run):
    weekly = run.until is None and run.since >= cs.FIRST_RUN_FROM
    since = run.since
    if weekly:
        since = min(since, (datetime.date.fromisoformat(run.today)
                            - datetime.timedelta(days=sweep.days(WEEKLY_DAYS, run.conn))).isoformat())
    todo = run.conn.execute(
        "SELECT diario, date, url FROM uy_sittings WHERE chamber='representantes' AND url IS NOT NULL "
        "AND date >= ? AND (? IS NULL OR date <= ?) ORDER BY date DESC, diario DESC",
        (since, run.until, run.until)).fetchall()
    todo += [d for d in reversed(EARLY) if since <= d[1] and (run.until or "9999") >= d[1]]
    run.log("  [diario] {0} sitting(s) listed since {1}".format(len(todo), since))
    if not todo and not weekly:
        run.gap("no Diario is listed between {0} and {1}; tools/uy_rollcalls.py reads the "
                "index first".format(since, run.until))
        return
    members, done = roll(run.conn), 0
    for diario, date, url in todo:
        doc_id = "diario/{0}".format(diario)
        if not due(run.conn, doc_id):
            if not run.dry_run:
                cs.seen(run.conn, CC, doc_id, run.today)
                run.conn.commit()
            continue
        if weekly and done >= MAX_PDFS:
            run.log("  [diario] {0} read, the most one run reads; the rest next run".format(done))
            return
        if run.out_of_time("Diarios", done):
            return
        done += 1
        try:
            raw, url = fetch(run, diario, url)
        except FetchError as exc:
            run.gap("Diario {0} ({1}) is unreadable: {2}".format(diario, date, str(exc)[:100]),
                    permanent=cs.not_found(exc) or removed(run, diario, date))
            continue
        try:
            said = turns(lines_of(*pdf_texts(raw)))
        except Exception as exc:                    # noqa: BLE001 - a broken PDF is a gap
            # An Internet Archive copy cut short (its 5 MB limit, 18 December
            # 2026) never mends: the site's own file is gone.
            run.gap("Diario {0} ({1}): no text ({2})".format(diario, date, str(exc)[:80]),
                    permanent="web.archive.org/" in (url or "") and bool(date and date < REMOVED_BEFORE))
            continue
        process(run, doc_id, date, url, said, members)
        run.conn.commit()


def process(run, doc_id, date, url, said, members):
    if not said:
        # An assembly without quorum prints no debate; a scan has no text.
        run.gap("{0} ({1}): no contribution found".format(doc_id, date), permanent=True)
    titles, spoken, matched, chars = {}, 0, 0, 0
    for n, t in enumerate(said, 1):
        if t["role"] == "chair" or not t["text"]:
            continue
        spoken += 1
        chars += len(t["text"])
        debate = re.sub(r" ([.,)])", r"\1", t["debate"]) or "Sesión de {0}".format(date)
        if debate not in titles:
            titles[debate] = cs.classify_title(run.taxes, debate)
        m = cs.classify_speech(run.taxes, t["text"], titles[debate])
        if not m:
            continue
        matched += 1
        who = resolve(t["label"], t["given"], date, members) if t["role"] == "member" else None
        run.speech({"speech_id": "{0}#{1}".format(doc_id, n), "doc_id": doc_id, "date": date,
                    "chamber": CHAMBER, "debate_id": cs.short_id(doc_id, re.sub(r"\W+", " ", fold(debate))),
                    "debate": debate, "speaker": speaker(t), "party": who[3] if who else None,
                    "role": t["role"], "person_id": who[0] if who else None,
                    "text": t["text"], "url": url, "title_areas": titles[debate].areas}, m)
    run.read(doc_id, "speeches", date, READER, spoken, matched, chars, "read")
    run.log("  [diario] {0} {1}: {2} contribution(s), {3} on our ground".format(
        doc_id, date, spoken, matched))


if __name__ == "__main__":
    sys.exit(cs.main(CC, {"speeches": speeches}, doc=__doc__, configure=configure))
