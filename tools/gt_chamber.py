#!/usr/bin/env python3
"""Guatemala: what was said in the Congreso's plenary, from the Diario de Sesiones.

    python3 tools/gt_chamber.py --dir ~/runner/gt-diarios            # every PDF in the folder
    python3 tools/gt_chamber.py --dir ~/runner/gt-diarios --dry-run  # count, store nothing
    python3 tools/gt_chamber.py --reclassify                         # re-derive areas, offline

Built 19 November 2026 (Chris: "Yes please", to loading the Congreso's reply
to information request 727-2026). The store held no Guatemalan speech at
all: congreso.gob.gt's robots.txt disallows *.pdf, and the Diario de
Sesiones is published only as PDF. The Congreso's Unidad de Acceso a la
Información Pública answered request 727-2026 (Resolución 756-2026, 18
November 2026) with 68 links to "Diario Final" PDFs, February 2024 to
September 2026, on its SharePoint. They were downloaded on the Mac Mini (the
cloud proxy refuses SharePoint) into ~/runner/gt-diarios, on the SSD, never
data/raw (30-day retention) and never the repo. Samples and the full file
table: tests/fixtures/gt/diario/README.txt.

A ONE-OFF FOLDER READ, not a feed (jobs/gt-diario-backfill.sh, its own
heartbeat): every *.pdf (or extracted *.txt) in --dir is read, whatever its
date, so --since does not filter. A document already read by this READER is
skipped, so a later batch of PDFs is added by copying it in and running the
job again. The Congreso sent a session's Diario once per decree it passed,
byte for byte the same file (so_54 of 26 November 2024 came three times):
the document is the SESSION, so a copy is read once.

THE FILE NAME is the only place the session's identity is printed whole:
"Diario Final so_44_11-11-2025 Decreto 12-2025.pdf" is the 44th ordinary
session (so; se extraordinaria, ss solemne) of 11 November 2025. The
document id is gt/diario/<so|se|ss>-<number>-<ISO date>. A file whose name
does not parse is a gap, never guessed from its contents.

THE LAYOUT (pypdf text, src/pq_scan.pdf_text; every PDF has a text layer):

  * pages 1-2: the SUMARIO and the roster (not read);
  * every page repeats "- N -", "DIARIO DE SESIONES" and "Guatemala, <date>";
  * each contribution opens on a heading line in capitals, the deputy's two
    surnames after "EL R." / "LA R." (representante): " EL R. CHIC CARDONA:
    Gracias presidente...". The chair and the Secretaría carry their office:
    "EL R. PRESIDENTE RAMOS Y RAMOS:", "LA R. SECRETARIA PAZ ROSALES:", "EL R.
    TERCER VICEPRESIDENTE ESCOBAR CASTILLO, EN FUNCIONES DE PRESIDENTE:" (that
    one sometimes wrapped before "PRESIDENTE:");
  * the agenda: "PUNTO SEXTO:  Discusión en primer debate de ...", then
    "a) Dictamen y proyecto de decreto que dispone ...  (6 416)": the debate
    a speech belongs to is the last agenda item opened, named by its own
    words, with the initiative numbers it prints;
  * stage directions in capitals in brackets, "(LLAMADO A VOTACIÓN)", dropped.

VOTES. The Diario prints each vote's tally only ("- A favor: 104 / - En
contra: 0 / - Diputados ausentes: 56"), never who voted how and never the
electronic vote's number: the positions stay those tools/gt_rollcalls.py
reads from the Congreso's vote pages. What the Diario adds is the TEXT voted
on (the article, the enmienda, the motion, read in full): each vote is a row
of gt_diario_votes, linked to its gt_divisions row by order and tallies
(see "the votes" below). Chris, 19 November 2026: "Do what's best and we can
always rework".

The chair (the presidente, or anyone "en funciones de presidente") and the
Secretaría are never stored: they call speakers and read texts aloud. A
vicepresidente speaking from the floor is a member. A speaker is joined to
gt_members (the sitting roster, which carries the profile id) or, failing
that, to the names gt_votes prints, by the heading's surnames as a run of
whole words in the deputy's name; then squashed (pypdf splits words) and
with one letter off (the Diario's own typos: "MOTTA KOLEFF"). A single
sitting member wins over the names the votes print (they spell the same
deputy several ways, and name earlier deputies with the same surnames:
Rivera Estévez Manuel de Jesús). A heading two sitting deputies share
("CIFUENTES BARRAGÁN") keeps its own label and no member is guessed, unless
the Diario adds the forenames after a comma or a full stop. Measured on the
Mini on 19 November 2026: 1,822 of 1,879 member turns (97%) resolved before
these rules for typos, single surnames and the votes' spellings.

THE DEBATE is the open agenda item, except that an item whose reading
broke off ("PUNTO PRIMERO:  Aprobación del acta de la…") opens nothing (the
chair "enmienda el trámite" for members to explain a vote), and a moción
privilegiada the chair puts to the plenary ("... entrar a conocer ... la
iniciativa 6 607, que dispone ...", or "a discusión la moción privilegiada
presentada por el diputado X que consiste en ...") becomes the debate until
the next agenda item. Before the first point, the debate is the session's
orden del día and motions. The
party is left empty: gt_members.bloque is the latest bloc, not the bloc on
the day (deputies change bloc often in Guatemala; src/gt_store.py).

Exit codes as every chamber collector: 0, 3 (stored with gaps), 1.
"""

from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import re
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import chamber_store as cs  # noqa: E402

CC = "gt"
CHAMBER = "Congreso de la República"
READER = "gt-3"     # 19 November 2026: votes and their texts; laws named in a list
DIR = os.environ.get("GT_DIARIO_DIR") or os.path.expanduser("~/runner/gt-diarios")
TIPOS = {"so": "Ordinaria", "se": "Extraordinaria", "ss": "Solemne"}


def fold(text):
    return "".join(c for c in unicodedata.normalize("NFKD", text or "")
                   if not unicodedata.combining(c)).lower()


def words(text):
    return re.findall(r"[a-z]+", fold(text))


# --- the file ----------------------------------------------------------------------

_NAME = re.compile(r"(?i)\b(so|se|ss)_(\d{1,3})_(\d{2})-(\d{2})-(\d{4})\b")


def parse_name(path):
    """(tipo, number, ISO date) from 'Diario Final so_44_11-11-2025 ...', or None."""
    m = _NAME.search(os.path.basename(path))
    if not m:
        return None
    tipo, num, dd, mm, yyyy = m.groups()
    return tipo.lower(), int(num), "{0}-{1}-{2}".format(yyyy, mm, dd)


def doc_id(tipo, number, date):
    return "gt/diario/{0}-{1}-{2}".format(tipo, number, date)


def list_files(folder):
    """[{'path', 'doc_id', 'tipo', 'number', 'date', 'sha'}] for every PDF or
    extracted text in the folder, one per session (identical copies and a
    session sent twice under different decree names collapse onto the first
    file by name), plus {'path', 'problem'} for a name that does not parse."""
    paths = sorted(glob.glob(os.path.join(folder, "*.pdf")) + glob.glob(os.path.join(folder, "*.txt")))
    out, by_doc = [], {}
    for p in paths:
        parsed = parse_name(p)
        if not parsed:
            out.append({"path": p, "problem": "file name names no session (so_NN_DD-MM-YYYY)"})
            continue
        did = doc_id(*parsed)
        with open(p, "rb") as fh:
            sha = hashlib.sha256(fh.read()).hexdigest()
        prev = by_doc.get(did)
        if prev is not None:
            prev.setdefault("copies", []).append((p, sha))
            continue
        rec = {"path": p, "doc_id": did, "tipo": parsed[0], "number": parsed[1],
               "date": parsed[2], "sha": sha}
        by_doc[did] = rec
        out.append(rec)
    return out


def read_text(path):
    if path.lower().endswith(".txt"):
        with open(path, encoding="utf-8") as fh:
            return fh.read()
    from src import pq_scan
    with open(path, "rb") as fh:
        text, _method = pq_scan.pdf_text(fh.read(), "spa")
    return text or ""


# --- the turns ---------------------------------------------------------------------

_PAGE = re.compile(r"^\s*-\s*\d+\s*-\s*$")
_RUNNING = re.compile(r"(?i)^\s*DIARIO DE SESIONES\s*$")
_DATELINE = re.compile(r"^\s*Guatemala,\s.{0,40}\d{4}\s*$")
_STAGE = re.compile(r"^\s*\([^a-záéíóúñ()]{2,120}\)\s*$")
# " EL R. CHIC CARDONA:  text" -- the label in capitals (spaces, commas and a
# stray dot allowed: "LA R . GUTIERREZ RAGUAY:", "EL R CRÚZ MONTOYA:").
_HEADING = re.compile(r"^\s*(EL|LA)\s+R\s?\.?\s+([A-ZÁÉÍÓÚÜÑ][A-ZÁÉÍÓÚÜÑ.,' ]{2,150}?)\s*:\s*(.*)$")
_WRAPPED = re.compile(r"^\s*(EL|LA)\s+R\s?\.?\s+[A-ZÁÉÍÓÚÜÑ.,' ]{3,150}\bDE\s*$")
_PUNTO = re.compile(r"^\s*PUNTO\s+[A-ZÁÉÍÓÚ]+\s*:\s*(.*)$")
_ITEM = re.compile(r"(?i)^\s*[a-z]\)\s+((?:dictamen|proyecto|iniciativa|discusi).*)$")
_INIC = re.compile(r"\((\d)\s?(\d{3})\)")
_OFFICE = re.compile(
    r"^(?:(?:PRIMER|SEGUND|TERCER|CUART|QUINT)[OA]?\s+)?(?:VICE\s?)?(?:PRESIDENT[EA]|SECRETARI[OA])\s+")
_EN_FUNCIONES = re.compile(r",?\s*EN\s+FUNCIONES\s+DE\s+PRESIDENT[EA]\s*$")


def split_label(label):
    """(office, surnames) from 'TERCER VICEPRESIDENTE ESCOBAR CASTILLO, EN FUNCIONES
    DE PRESIDENTE'; the office keeps 'en funciones de presidente'."""
    label = " ".join(label.replace(" .", ".").split()).strip(" ,.")
    office = ""
    m = _EN_FUNCIONES.search(label)
    if m:
        office = "en funciones de presidente"
        label = label[:m.start()].strip(" ,")
    m = _OFFICE.match(label + " ")
    if m:
        office = (m.group(0).strip().lower() + (" " + office if office else "")).strip()
        label = label[m.end():].strip()
    return office, label


def is_chair(office):
    """The presidente, anyone 'en funciones de presidente', or the Secretaría.
    A vicepresidente's office printed WITHOUT 'en funciones' is a member's."""
    o = office or ""
    return (o.startswith("presidente") or o.startswith("presidenta")
            or "en funciones" in o or "secretari" in o)


def _agenda_title(lines, k, first):
    """The agenda item's words: its own line and the lines that continue it, up
    to the line that closes it (a full stop, or its initiative numbers)."""
    parts = [first.strip()]
    for ln in lines[k + 1:k + 5]:
        if parts[-1].endswith((".", ":")) or _INIC.search(parts[-1]):
            break
        if (not ln.strip() or _HEADING.match(ln) or _PAGE.match(ln) or _RUNNING.match(ln)
                or _STAGE.match(ln)):
            break
        parts.append(ln.strip())
    return " ".join(" ".join(parts).split())


def turns(text):
    """[{'office', 'name', 'text', 'debate', 'iniciativas'}] from a Diario's text,
    in order; the chair's and the Secretaría's turns included (the caller drops
    them)."""
    raw = (text or "").split("\n")
    lines, skip_date = [], False
    for ln in raw:
        if _PAGE.match(ln):
            continue
        if _RUNNING.match(ln):
            skip_date = True
            continue
        if skip_date and _DATELINE.match(ln):
            skip_date = False
            continue
        skip_date = False
        if _STAGE.match(ln):
            continue
        lines.append(ln)
    out, cur = [], None
    punto, item, inic = None, None, []
    k = 0
    while k < len(lines):
        ln = lines[k]
        if _WRAPPED.match(ln) and k + 1 < len(lines) and re.match(r"^\s*PRESIDENT[EA]\s*:", lines[k + 1]):
            ln = ln.rstrip() + " " + lines[k + 1].strip()
            k += 1
        m = _PUNTO.match(ln)
        if m and _interrupted(lines, k, m.group(1)):
            # "PUNTO PRIMERO:  Aprobación del acta de la…": the Secretaría was
            # cut off ("Se enmienda el trámite") to let members explain the
            # vote just taken; the open item stands.
            k += 1
            continue
        if m and re.search(r"[A-Za-zÁÉÍÓÚáéíóúñ]{3}", m.group(1)):
            punto = _agenda_title(lines, k, m.group(1))
            item = None
            inic = ["".join(x) for x in _INIC.findall(punto)]
            cur = None
            k += 1
            continue
        if m:
            # "PUNTO QUINTO: …", a point named in passing: the open item stands.
            k += 1
            continue
        m = _ITEM.match(ln) if punto else None
        if m and (cur is None or is_chair(cur["office"])) and not _interrupted(lines, k, m.group(1)):
            item = _agenda_title(lines, k, m.group(1))
            inic = ["".join(x) for x in _INIC.findall(item)] or inic
        h = _HEADING.match(ln)
        if h:
            office, name = split_label(h.group(2))
            if name and not re.search(r"[a-záéíóúñ]", name):
                debate = " / ".join(x for x in (punto, item) if x) or None
                cur = {"office": office, "name": name, "words": [h.group(3).strip()],
                       "debate": debate, "iniciativas": list(inic)}
                out.append(cur)
                k += 1
                continue
        if cur is not None and ln.strip():
            cur["words"].append(ln.strip())
        k += 1
    for t in out:
        t["text"] = " ".join(" ".join(t.pop("words")).split())
    return _motions(out)


def _interrupted(lines, k, first):
    """An agenda line the reading broke off ('... de la…'), never finished."""
    return _agenda_title(lines, k, first).rstrip(" .").endswith(("…", "..."))


# The chair putting a moción privilegiada to the vote, or the plenary agreeing
# to it: "... de entrar a conocer en este momento la iniciativa 6 607.
# Amplío:  iniciativa 6 607, que dispone aprobar Ley que declara ...". The
# agenda is altered without a PUNTO heading, so the debate that follows is
# that initiative's.
_MOTION = re.compile(r"(?i)\bentr(?:ar|e|a|ara)\s+a\s+conocer\b[^.]{0,160}?\biniciativa"
                     r"(?:\s+de\s+ley)?(?:\s+n[úu]mero)?\s+(\d)\s?(\d{3})\b"
                     r"(?:[.,:;\s]+(?:ampl[íi]o:?\s*iniciativa\s+\d\s?\d{3},?\s*)?)?"
                     r"((?:que|la cual)\s+dispone\s+[^.]{5,220})?")


# "A discusión la moción privilegiada presentada por el diputado Adim
# Maldonado que consiste en la prórroga para el pago del impuesto ...", or
# "... la moción privilegiada presentada por la diputada Lucrecia Marroquín,
# para alterar el orden del día": a motion with no initiative number.
_MOTION_PUT = re.compile(r"(?i)\bdiscusi[óo]n\s+la\s+moci[óo]n\s+privilegiada\b"
                         r"(?:\s+(?:presentada|planteada|le[íi]da)\s+por\s+(?:el|la)\s+"
                         r"diputad[oa]\s+([^,.;]{3,60}?))?"
                         r"(?:\s*,?\s*(?:que\s+consiste\s+en|para)\s+([^.;]{5,200}))?(?=[.;]|$)")


_MOTION_OWN = re.compile(r"(?i)\b(?:presentar|presento|plantear|planteo|hacer|hago|pedir|pido|"
                         r"solicitar|solicito)\b[^.]{0,80}?\bmoci[óo]n\s+privilegiada\b")


def _motions(out):
    moved, base = None, None
    for t in out:
        if t["debate"] != base:
            base, moved = t["debate"], None
        if moved:
            t["debate"], t["iniciativas"] = moved
        if not is_chair(t["office"]) and _MOTION_OWN.search(t["text"][:600]):
            # A member presenting a motion speaks to it, not to the item open.
            t["debate"], t["iniciativas"] = "Moción privilegiada de {0}".format(t["name"].title()), []
        if is_chair(t["office"]):
            m = None
            for m in _MOTION.finditer(t["text"]):
                pass
            if m is None:
                for put in _MOTION_PUT.finditer(t["text"]):
                    who = (put.group(1) or "").strip()
                    what = (put.group(2) or "").strip(" ,")
                    moved = ("Moción privilegiada{0}{1}".format(
                        " de " + who if who else "", ": " + what if what else ""), [])
            if m:
                what = (m.group(3) or "").strip(" ,")
                moved = ("Iniciativa {0}{1}{2}".format(m.group(1), m.group(2),
                                                       ", " + what if what else ""),
                         [m.group(1) + m.group(2)])
    return out


# --- laws named in a list ------------------------------------------------------
# "Este año se han aprobado importantes decretos en materia de salud, como la
# Ley de atención integral del cáncer y la Ley de trasplante de órganos": a
# speech on electing the Junta Directiva (22 October 2024) that only NAMES our
# law among others is not a speech on our ground. A law or decree name in a
# sentence that names two or more is blanked before classifying (the stored
# text is untouched); a law named on its own, or the debate on it (its title
# matches), still counts. Chris, 19 November 2026: "Do what's best and we can
# always rework".
_LAW = re.compile(r"\b(?:[Ll]ey|[Dd]ecreto|[Cc][óo]digo)\s+(?:de|del|para|sobre|contra|que|marco|"
                  r"org[áa]nica|n[úu]mero)\b[^,.;:()]*?(?=\s*,|\s+[ye]\s+(?:la\s+|el\s+)?"
                  r"(?:[Ll]ey|[Dd]ecreto|[Cc][óo]digo)\b|\.|;|:|\(|$)")
_SENTENCE = re.compile(r"[^.;]+[.;]?")


def mask_listed_laws(text):
    """`text` with each law named in a list of two or more blanked out."""
    out = []
    for sent in _SENTENCE.findall(text or ""):
        laws = list(_LAW.finditer(sent))
        if len(laws) >= 2:
            for m in reversed(laws):
                sent = sent[:m.start()] + " " * (m.end() - m.start()) + sent[m.end():]
        out.append(sent)
    return "".join(out)


_TAXES = []


def route(text):
    """cs.reclassify's hook: the same taxonomy, on the masked text."""
    if not _TAXES:
        _TAXES.append(cs.load_taxonomies(CC))
    return _TAXES[0], mask_listed_laws(text)


# --- the votes -------------------------------------------------------------------
# The Secretaría reads each result: "El resultado de la votación es el
# siguiente: VOTOS - A favor: 99 - En contra: 34 - Diputados ausentes: 27",
# then the chair "Por lo tanto, habiendo mayoría queda aprobado el artículo 2."
# What was read and said since the last vote (the article, the enmienda, the
# motion, in full) is the question's text: the Congreso's vote pages print a
# one-line title only. Stored in gt_diario_votes, one row per vote in the
# Diario's order, and linked to gt_divisions by THE ORDER AND THE TALLIES:
# the session's divisions that day (vote pages, in session and question
# order) aligned with the Diario's votes as the longest common sequence on
# equal yes and no counts. A vote with no partner keeps division_key NULL.
_TALLY = re.compile(
    r"(?i)resultado\s+de\s+la\s+votaci[óo]n\s+es\s+el\s+siguiente\s*:?\s*(?:VOTOS)?\s*"
    r"-?\s*A\s+favor\s*:?\s*(\d+)\s*-?\s*En\s+contra\s*:?\s*(\d+)"
    r"(?:\s*-?\s*(?:Diputad[oa]s\s+)?ausentes\s*:?\s*(\d+))?")
_OUTCOME = re.compile(r"(?i)\b(?:queda(?:n)?|ha\s+sido|fue)\s+(?:aprobad|rechazad|improbad)[oa]s?\b"
                      r"[^.]{0,240}|\bno\s+(?:habiendo|alcanz|obtuv)[^.]{0,240}")
_BOILER = re.compile(
    r"(?i)[^.]*\b(?:se\s+abre\s+a\s+votaci|[úu]ltimo\s+llamado|se\s+cierra\s+la\s+votaci|"
    r"llamado\s+a\s+votaci|se\s+entrar[áa]\s+a\s+votar|no\s+habiendo\s+(?:m[áa]s\s+)?discusi|"
    r"enmienda\s+el\s+tr[áa]mite|continuar\s+con\s+el\s+tr[áa]mite)[^.]*\.?")
VOTE_TEXT = 20000      # characters kept, from the END (the text just read is nearest)


def votes(all_turns):
    """[{'seq', 'yes', 'no', 'absent', 'outcome', 'debate', 'iniciativas', 'text'}]
    in the Diario's order."""
    out, buf = [], []
    for t in all_turns:
        label = " ".join(x for x in (t["office"], t["name"]) if x).title()
        text, at = t["text"], 0
        for m in _TALLY.finditer(text):
            _piece(buf, label, text[at:m.start()])
            after = text[m.end():m.end() + 400]
            nxt = _TALLY.search(after)
            o = _OUTCOME.search(after[:nxt.start()] if nxt else after)
            said = " ".join(buf)
            if len(said) > VOTE_TEXT:
                said = "..." + said[-VOTE_TEXT:]
            out.append({"seq": len(out) + 1, "yes": int(m.group(1)), "no": int(m.group(2)),
                        "absent": int(m.group(3)) if m.group(3) else None,
                        "outcome": o.group(0).strip() if o else None, "debate": t["debate"],
                        "iniciativas": list(t["iniciativas"]), "text": said})
            at = m.end() + (o.end() if o else 0)
            buf = []
        _piece(buf, label, text[at:])
    return out


def _boiler(m):
    """A short procedural sentence goes; one naming what is voted ("se entrará a
    votar para la elección de Juan Carlos Rodil Quintana") stays."""
    sent = m.group(0)
    if len(sent) > 90 or re.search(r"(?i)\b(?:por\s+el|por\s+la|para\s+la|para\s+el)\b", sent):
        return sent
    return " "


def _piece(buf, label, words):
    words = " ".join(_BOILER.sub(_boiler, words).split())
    if re.search(r"\w{3}", words):
        buf.append("{0}: {1}".format(label, words))


from src.gt_store import DIARIO_VOTES_SCHEMA as VOTE_SCHEMA  # noqa: E402



def divisions_on(conn, date):
    """[(division_key, yes, no)] of the sitting, in session and question order.
    A sitting that runs past midnight keeps its session id, and the vote pages
    date its last votes the next day (24 November 2026: 41 of the 44 Diario
    votes left unlinked were those, e.g. session 41245 of 26 November 2024
    voting until 05:41 on the 27th). So the next day's votes of the day's
    sessions belong here, and the day's own votes of a session that began the
    day before do not."""
    try:
        rows = conn.execute(
            "SELECT d.division_key, d.yes, d.no, d.session_id, d.number, d.question_id "
            "FROM gt_divisions d WHERE d.date=? AND d.session_id NOT IN (SELECT session_id "
            "FROM gt_divisions WHERE date=date(?, '-1 day') AND session_id IS NOT NULL) "
            "UNION ALL "
            "SELECT d.division_key, d.yes, d.no, d.session_id, d.number, d.question_id "
            "FROM gt_divisions d WHERE d.date=date(?, '+1 day') AND d.session_id IN (SELECT "
            "session_id FROM gt_divisions WHERE date=? AND session_id IS NOT NULL)",
            (date, date, date, date)).fetchall()
    except Exception:                                # noqa: BLE001 - no vote tables yet
        return []

    def num(x):
        return int(x) if str(x or "").isdigit() else 0
    rows.sort(key=lambda r: (num(r[3]), r[4] if r[4] is not None else 10 ** 6, num(r[5])))
    return [(r[0], r[1], r[2]) for r in rows]


def align(dvotes, divisions):
    """{seq: division_key}: the longest common sequence on equal (yes, no)."""
    a = [(v["yes"], v["no"]) for v in dvotes]
    b = [(d[1], d[2]) for d in divisions]
    n, m = len(a), len(b)
    best = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1):
            best[i][j] = (best[i + 1][j + 1] + 1 if a[i] == b[j]
                          else max(best[i + 1][j], best[i][j + 1]))
    out, i, j = {}, 0, 0
    while i < n and j < m:
        if a[i] == b[j] and best[i][j] == best[i + 1][j + 1] + 1:
            out[dvotes[i]["seq"]] = divisions[j][0]
            i, j = i + 1, j + 1
        elif best[i + 1][j] >= best[i][j + 1]:
            i += 1
        else:
            j += 1
    return out


def relink(conn):
    """Align again every document with a Diario vote left unlinked, from the
    stored tallies (no PDF re-read): the vote pages may have arrived since, or
    the sitting ran past midnight. Returns how many votes gained a link."""
    try:
        docs = conn.execute("SELECT DISTINCT doc_id, date FROM gt_diario_votes "
                            "WHERE division_key IS NULL").fetchall()
    except Exception:                                # noqa: BLE001 - no table yet
        return 0
    gained = 0
    for did, date in docs:
        rows = conn.execute("SELECT seq, yes, no, division_key FROM gt_diario_votes WHERE "
                            "doc_id=? ORDER BY seq", (did,)).fetchall()
        links = align([{"seq": r[0], "yes": r[1], "no": r[2]} for r in rows],
                      divisions_on(conn, date))
        for seq, _y, _n, old in rows:
            new = links.get(seq)
            if new and new != old:
                gained += old is None
                conn.execute("UPDATE gt_diario_votes SET division_key=?, linked_by='order+tallies' "
                             "WHERE doc_id=? AND seq=?", (new, did, seq))
    return gained


def store_votes(conn, did, date, dvotes):
    """Replace the document's Diario votes (rows of THIS reading; the votes
    proper, gt_votes, are never touched). Returns how many were linked."""
    conn.execute(VOTE_SCHEMA)
    links = align(dvotes, divisions_on(conn, date))
    for v in dvotes:
        key = links.get(v["seq"])
        conn.execute(
            "INSERT OR REPLACE INTO gt_diario_votes (doc_id, seq, date, yes, no, absent, outcome, "
            "debate, iniciativas, text, division_key, linked_by, reader) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (did, v["seq"], date, v["yes"], v["no"], v["absent"], v["outcome"], v["debate"],
             json.dumps(v["iniciativas"]), v["text"], key, "order+tallies" if key else None,
             READER))
    return len(links)


# --- the speaker ------------------------------------------------------------------

def roster(conn):
    """[(person_id or None, display name, folded words)]: the sitting roster
    first (it carries the profile id), then every other name a vote printed."""
    out, keys = [], set()
    try:
        from src import gt_store
        for mid, name in conn.execute("SELECT member_id, name FROM gt_members WHERE name IS NOT NULL"):
            out.append((mid, name, words(name)))
            keys.add(gt_store.name_key(name))
        for (name,) in conn.execute("SELECT DISTINCT name FROM gt_votes"):
            k = gt_store.name_key(name)
            if k not in keys:
                keys.add(k)
                out.append((None, name, words(name)))
    except Exception:                               # noqa: BLE001 - an empty store resolves no one
        pass
    return out


def _run_in(needle, hay):
    n = len(needle)
    return any(hay[i:i + n] == needle for i in range(len(hay) - n + 1))


def _near(a, b):
    """True when two words differ by at most one letter (an edit), both long
    enough that one letter cannot make another surname ('Koleff', 'Kolleff')."""
    if a == b:
        return True
    if min(len(a), len(b)) < 5 or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) == 1
    short, long_ = (a, b) if len(a) < len(b) else (b, a)
    return any(long_[:i] + long_[i + 1:] == short for i in range(len(long_)))


def _run_near(needle, hay):
    """The needle as a run of words in hay with at most ONE word one letter off."""
    n = len(needle)
    for i in range(len(hay) - n + 1):
        off = [w != h for w, h in zip(needle, hay[i:i + n])]
        if sum(off) <= 1 and all(_near(w, h) for w, h in zip(needle, hay[i:i + n])):
            return True
    return False


def _pick(hits):
    """The one person the hits are: a single sitting member (gt_members, the
    roster of this legislature, which every Diario here belongs to) wins over
    the names the votes print, which may spell the same deputy another way;
    otherwise every hit must be the same name."""
    ids = {m[0] for m in hits if m[0]}
    if len(ids) == 1:
        best = next(m for m in hits if m[0])
        return best[0], best[1]
    if ids:
        return None
    people = {tuple(sorted(m[2])) for m in hits}
    return (hits[0][0], hits[0][1]) if len(people) == 1 else None


def resolve(label, members):
    """(person_id, name) of the one deputy whose name holds the heading's
    surnames as a run of whole words (and its forenames, when the Diario adds
    them), or None. Then, only if nobody matched, the surnames squashed (pypdf
    splits words) and with one letter off ('MOTTA KOLEFF', 'SANABRA ARIAS')."""
    fore = []
    m = re.match(r"^([^,.]+)[,.]\s*(.+)$", label.strip())
    if m:
        # "CIFUENTES BARRAGÁN, GLADIS CAROLINA" / "RODRÍGUEZ REYES. ALLAN
        # ESTUARDO": two deputies share the surnames, so the Diario adds the
        # forenames.
        label, fore = m.group(1), words(m.group(2))
    want = words(label)
    if not want:
        return None
    if len(want) == 1:
        # "EL R. SOLANO:" (José Carlo Solano has one surname): only when one
        # sitting member's name holds the surname, and every other name the
        # store holds with it (the votes' spellings) is that same deputy.
        hits = [h for h in members if want[0] in h[2]] if len(want[0]) >= 5 else []
        sitting = [h for h in hits if h[0]]
        if len({h[0] for h in sitting}) != 1:
            return None
        core = {w for w in sitting[0][2] if len(w) > 2}
        if any(not h[0] and not core <= set(h[2]) for h in hits):
            return None
        return sitting[0][0], sitting[0][1]

    def keep(hits):
        return [h for h in hits if all(f in h[2] for f in fore)]

    for test in (lambda h: _run_in(want, h[2]),
                 lambda h: "".join(want) in "".join(h[2]),
                 lambda h: _run_near(want, h[2])):
        hits = keep([h for h in members if test(h)])
        if hits:
            return _pick(hits)
    return None


# --- the run -----------------------------------------------------------------------

def due(conn, did):
    version, status = cs.read_state(conn, CC, did)
    return status != "read" or version is None or not version.endswith(READER)


def process(run, f, text, members):
    did, date = f["doc_id"], f["date"]
    # Before the first agenda point: the orden del día and the motions to alter it.
    debate_name = "Sesión {0} número {1}, {2}: orden del día y mociones".format(
        TIPOS.get(f["tipo"], f["tipo"]).lower(), f["number"], date)
    all_turns = turns(text)
    matched, chars, said, keep = 0, 0, 0, []
    titles = {}
    for n, t in enumerate(all_turns, 1):
        if is_chair(t["office"]) or not t["text"]:
            continue
        said += 1
        chars += len(t["text"])
        debate = t["debate"] or debate_name
        if debate not in titles:
            titles[debate] = cs.classify_title(run.taxes, debate)
        m = cs.classify_speech(run.taxes, mask_listed_laws(t["text"]), titles[debate])
        if not m:
            continue
        matched += 1
        who = resolve(t["name"], members)
        sid = "{0}#{1}".format(did, n)
        keep.append(sid)
        run.speech({"speech_id": sid, "doc_id": did, "date": date, "chamber": CHAMBER,
                    "debate_id": cs.short_id(did, debate), "debate": debate,
                    "speaker": who[1] if who else t["name"].title(), "party": None,
                    "role": "member", "person_id": who[0] if who else None,
                    "text": t["text"], "url": None, "title_areas": titles[debate].areas}, m)
    dvotes = votes(all_turns)
    linked = 0
    if not run.dry_run:
        # A speech that no longer matches is kept with empty areas, never
        # deleted (as cs.reclassify does; the edition skips it).
        for (sid,) in run.conn.execute("SELECT speech_id FROM gt_speeches WHERE doc_id=?",
                                       (did,)).fetchall():
            if sid not in keep:
                run.conn.execute("UPDATE gt_speeches SET areas='[]', matched_terms='[]', "
                                 "tier=NULL WHERE speech_id=?", (sid,))
        linked = store_votes(run.conn, did, date, dvotes)
    run.read(did, "speeches", date, "diario-{0}".format(READER), said, matched, chars,
             "read" if all_turns else "partial")
    if not all_turns:
        run.gap("{0} ({1}): no speaker heading found".format(did, os.path.basename(f["path"])),
                permanent=True)
    run.log("  [diario] {0}: {1} contribution(s), {2} on our ground; {3} vote(s), {4} linked "
            "to a division".format(did, said, matched, len(dvotes), linked))


def speeches(run):
    folder = run.folder
    if not os.path.isdir(folder):
        run.gap("no folder {0}: copy the Diario PDFs there first".format(folder))
        return
    files = list_files(folder)
    good = [f for f in files if f.get("doc_id")]
    for f in files:
        if f.get("problem"):
            run.gap("{0}: {1}".format(os.path.basename(f["path"]), f["problem"]), permanent=True)
    copies = sum(len(f.get("copies", [])) for f in good)
    run.log("  [diario] {0} file(s) in {1}: {2} session(s), {3} copy(ies) of a session already "
            "listed".format(len(files), folder, len(good), copies))
    members = roster(run.conn)
    done = 0
    for f in sorted(good, key=lambda x: x["date"]):
        if not due(run.conn, f["doc_id"]):
            continue
        if run.out_of_time("Diarios", done):
            return
        try:
            text = read_text(f["path"])
        except Exception as exc:                    # noqa: BLE001 - a broken PDF is a gap
            run.gap("{0}: no text ({1})".format(os.path.basename(f["path"]), str(exc)[:80]))
            continue
        process(run, f, text, members)
        done += 1
    if not run.dry_run:
        gained = relink(run.conn)
        if gained:
            run.log("  [diario] {0} earlier vote(s) linked to a division".format(gained))


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    ap = argparse.ArgumentParser(add_help=False)
    ap.add_argument("--dir", default=DIR)
    known, rest = ap.parse_known_args(argv)
    folder = os.path.expanduser(known.dir)

    def step(run):
        run.folder = folder
        return speeches(run)

    # The whole folder, whatever its dates: a one-off read, never the window.
    if "--since" not in rest and "--reclassify" not in rest:
        rest += ["--since", "2000-01-01"]
    return cs.main(CC, {"speeches": step}, argv=rest, doc=__doc__, budget_seconds=3600.0,
                   route=route)


if __name__ == "__main__":
    sys.exit(main())
