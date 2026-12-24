#!/usr/bin/env python3
"""Colombia's Senate roll calls since September 2024, from the plenary actas
printed in the Gaceta del Congreso (13 November 2026).

    python3 tools/co_gaceta.py                          # the weekly step: new issues
    python3 tools/co_gaceta.py --budget-seconds 14400   # the backfill (jobs/co-gaceta-backfill.sh)
    python3 tools/co_gaceta.py --file gc_0769_2026.pdf --dry-run   # parse one local PDF
    python3 tools/co_gaceta.py --reread                 # read every Senate acta again

WHY. The Senate's open-data roll calls (datos.gov.co ucmr-52df, read by
tools/co_rollcalls.py) stop on 25 September 2024, and no other open source
names how each member voted (docs/colombia-scope.md, "Votes: the gap",
re-checked 13 November 2026: Congreso Visible has chamber totals only, the
Senate's and Cámara's open-data pages carry no votes, the datos.gov.co
catalogue has nothing newer). The plenary acta, printed in the Gaceta del
Congreso months later, is the official record of every recorded vote.

WHAT THE ACTAS HOLD (measured on Gacetas 366, 464, 738, 769 and 815 of 2026):
  * SENATE plenary actas print each nominal vote as TEXT: "Votación nominal
    a la proposición ... Proyecto de Ley número 128 de 2023 Senado ...",
    "Honorables Senadores", "Por el Sí", one senator per line, surname first
    ("Agudelo García Ana Paola", the same form as ucmr-52df, so members
    match), then "Por el No" and its names. The Secretaría's totals ("Por el
    Sí: 70 / TOTAL: 70 Votos") come just before the list. Read here.
  * CÁMARA plenary actas print the electronic register as a scanned 1-bit
    picture; the text layer has only the hand votes and the totals. Those
    issues are listed in co_gacetas (kind 'camara_acta') for an OCR pass,
    not read here.

THE SOURCE. www.redjurista.com keeps a keyless copy of every issue at
/Compilaciones2018/gacetasCongreso/<year>/gc_<NNNN>_<year>.pdf (robots.txt
allows it; current to the day before). The Imprenta Nacional's own index
(svrpubindc.imprenta.gov.co) timed out from the Mini's line on 13 November
2026. There is no index of what an issue holds, so each new number is asked
for once: the first 256 KB and the last 512 KB (two Range requests) are
enough for pypdf to read page 1, which says whether the issue is a plenary
acta, whatever the file's size (0.3 to 130 MB). Only Senate actas are then
fetched whole. A year runs to about 2,300 to 2,400 issues; a week adds about
50. Missing numbers answer a clean 404.

THE LAG. Actas appear 3 to 13 months after the sitting (the Senate's sitting
of 3 June 2025 was printed on 22 June 2026). This fills the record; it is not
an alert.

TRUST. A list is stored only when the names under "Por el Sí" and "Por el No"
add up to the totals the Secretaría read out, or fall exactly one name short
(the one-member-unknown rule, Chris 12 November 2026: stored with a
`tally_note` starting '*'), or add up exactly but print a senator on both
sides (Chris, 13 December 2026: the vote is stored, that senator's vote
unknown, so left out and named in the `tally_note`); otherwise the vote is a
[gap] line and the issue's `note`. ucmr-52df holds some votes up to 25
September 2024, keyed differently, but not all: of 217 printed for March to
September 2024, 142 fell on days it does not hold. One it does hold is
skipped (held_already); the rest are stored (13 December 2026).

Writes co_divisions / co_votes / co_members (source 'gaceta/<year>/<NNNN>')
and co_gacetas, plus the shared gaps table. ONE WRITER AT A TIME on the store.
Exit 3 when it stored what it could and recorded gaps (jobs/co-weekly.sh).
"""

from __future__ import annotations

import argparse
import datetime
import glob
import gzip
import io
import json
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import co_store, db, drain  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.robots_guard import guard  # noqa: E402

FEED = "co-gaceta"
HOST = "www.redjurista.com"
URL = "https://www.redjurista.com/Compilaciones2018/gacetasCongreso/{year}/gc_{number:04d}_{year}.pdf"
HEAD_BYTES = 256 * 1024
TAIL_BYTES = 512 * 1024
# The largest seen was 130 MB (Gaceta 815 of 2026) until Gaceta 971 of 2016, a
# plenary acta of 1.26 GB that every history run downloaded whole and then
# refused (24 December 2026). The cap is checked after the download, so it
# only spared the parse; pypdf reads a page at a time.
MAX_PDF = 1536 * 1024 * 1024
# Where the scan starts. ucmr-52df ends with the sitting of 25 September
# 2024, and an acta is never printed before its sitting, so 2024's issues
# from about September on (2024 ran to 2,269) and every later year in full.
START = {2024: 1500}
FIRST_YEAR = 2024
# The Cámara's votes are in no open data at all, so its actas are read from
# whatever year the speeches walk (tools/co_chamber.py --term) has classified,
# back to 2018 (15 December 2026: 90 Cámara actas of 2022-23 sat classified
# and never read). The Senate's stay from FIRST_YEAR: ucmr-52df holds them.
CAMARA_FIRST_YEAR = 2018
COVERED_UNTIL = "2024-09-25"     # ucmr-52df's last sitting: up to here it may hold a vote already
MISS_RUN = 25                    # consecutive 404s that mean "the year ends here (for now)"
LOOK_AHEAD = (10, 25, 50, 100, 200, 300)     # past such a run, before a year is called over
BUDGET_S = 600
GAPS_EXIT = 3
NOTHING_EXIT = 10                # --quiet-exit: the backfill skips its publish

MONTHS = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
          "julio": 7, "agosto": 8, "septiembre": 9, "setiembre": 9, "octubre": 10,
          "noviembre": 11, "diciembre": 12}


def url_for(year, number):
    return URL.format(year=year, number=number)


def gaceta_key(year, number):
    return "{0}/{1:04d}".format(year, number)


def _compact(text):
    """Upper case, no accents, no whitespace: the Senate's masthead is
    letter-spaced ('S E N A D O D E L A R E P Ú B L I C A')."""
    return re.sub(r"\s+", "", co_store_deaccent(text or "")).upper()


def co_store_deaccent(text):
    import unicodedata
    norm = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in norm if not unicodedata.combining(ch))


# --- what an issue is, from page 1 -------------------------------------------

def classify(page1):
    """'senado_acta', 'camara_acta', 'comision_acta' or 'other', from page 1's text. An acta
    issue's masthead names the chamber and its contents name the acta:
    Senate 'ACTAS DE PLENARIA' ... 'Acta número 74 de la sesión plenaria',
    Cámara 'Acta de Plenaria número 297'. Committee actas ('Acta número 23
    de 2025 Comisión Quinta') and joint sittings are 'other'."""
    flat = _compact(page1)
    head = flat[:1500]
    senate = "SENADODELAREPUBLICA" in flat      # the reader can give a name list before the masthead
    camara = "CAMARADEREPRESENTANTES" in head
    if senate and ("ACTASDEPLENARIA" in flat or "ACTADEPLENARIA" in flat) \
            and re.search(r"ACTANUMERO\d+DELASESION(?:ORDINARIA|EXTRAORDINARIA)?(?:PRESENCIAL|MIXTA|VIRTUAL|NOPRESENCIAL)?PLENARIA|ACTANUMERO\d+DELASESIONPLENARIA|ACTANUMERO\d+DELASESION(?:ORDINARIA|EXTRAORDINARIA)", flat):
        return "senado_acta"
    if camara and re.search(r"ACTADEPLENARIA(?:NUMERO|N[O°º])\d+", flat):
        return "camara_acta"
    # A committee's actas (18 December 2026): the section head 'ACTAS DE COMISIÓN',
    # either chamber's committees and the legal ones; read by co_chamber.py
    # --only committees. Before then such issues were filed 'other'.
    if "ACTASDECOMISION" in flat:
        return "comision_acta"
    return "other"


_ACTA = re.compile(
    r"Acta\s+(?:de\s+Plenaria\s+)?n[uú]mero\s+(\d+)\s+de\s+la\s+sesi[oó]n\b(.{0,160}?)"
    # 'del día martes, 1° de octubre', 'del miércoles 14 de mayo', 'presencial,
    # martes 30 de julio' (13 December 2026: 'día' was required and '1°' not
    # known, so 13 Senate issues had no date and their 82 votes were not stored)
    r"(?:d[ií]a\s+(?:(?:lunes|martes|mi[eé]rcoles|jueves|viernes|s[aá]bado|domingo)\s*,?\s*)?|"
    r"\b(?:lunes|martes|mi[eé]rcoles|jueves|viernes|s[aá]bado|domingo)\s*,?\s*)"
    r"(\d{1,2})[°º]?\s+de\s+([a-zA-Z]+)\s+(?:de|del)\s+(\d{4})", re.I | re.S)


def actas_in(text):
    """[(offset, acta number, ISO sitting date)] of every acta heading in the
    text, contents lines included (a vote takes the nearest heading above)."""
    out = []
    for m in _ACTA.finditer(text or ""):
        month = MONTHS.get(co_store_deaccent(m.group(4)).lower())
        if not month:
            continue
        try:
            date = datetime.date(int(m.group(5)), month, int(m.group(3))).isoformat()
        except ValueError:
            continue
        out.append((m.start(), int(m.group(1)), date))
    return out


# --- the votes ----------------------------------------------------------------

# Running heads and page furniture between the names of one list.
_FURNITURE = re.compile(
    r"^(?:P[aá]gina\s+\d+.*|.*G\s?ACETA\s+DEL\s+CONGRESO\s+\d+.*|\d{1,4}|=== page \d+ ===|"
    r"(?:Lunes|Martes|Mi[eé]rcoles|Jueves|Viernes|S[aá]bado|Domingo),\s+\d{1,2}\s+de\s+\w+\s+de\s+\d{4}.*)$",
    re.I)
_PARTICLES = {"de", "del", "la", "las", "los", "y", "e", "san", "da", "van", "von", "di", "el"}
_HEADING = re.compile(r"Votaci[oó]n\s+nominal\s+(?:a|al|a\s+la|a\s+los|a\s+las|de|del|de\s+la|sobre)\b", re.I)
_SIDE = re.compile(r"^Por\s+el\s+(S[ií]|No)\s*:?\s*$", re.I)
_TOTAL = re.compile(r"Por\s+el\s+(S[ií]|No)\s*:?\s*0*(\d+)", re.I)


def is_name(line):
    """'Agudelo García Ana Paola', 'Ávila Martínez Ariel Fernando',
    "D'Luyz Conde Carlos Julio": two to eight words, capitalised (particles
    aside), letters only. Sentences, totals and headings are not names."""
    line = line.strip().rstrip(".")
    if not line or len(line) > 70 or re.search(r"[0-9:;,()¿?¡!\"“”]", line):
        return False
    words = line.split()
    if not 2 <= len(words) <= 8:
        return False
    for w in words:
        if w.lower() in _PARTICLES:
            continue
        if not re.match(r"^[A-ZÁÉÍÓÚÑÜ][A-Za-zÁÉÍÓÚÑÜáéíóúñü'’\-\.]*$", w):
            return False
    return not re.match(r"^(Por|Honorables?|Senadores?|Votaci|Total|La|El|Los|Las|Con)\b", line)


# What stands between the names of one list besides the running head: the
# page's filing date ('10.XII.2024', '28.V .2025'), 'ANEXO No. 27', and a
# masthead whose letters the font garbles but whose date is plain.
_LIST_NOISE = re.compile(
    r"^(?:\d{1,2}\s?\.\s?[IVX]+\s?\.\s?\d{4}\.?|ANEXO\s+No\.?\s*\d+|"
    r".*\b(?:lunes|martes|mi[eé]rcoles|jueves|viernes|s[aá]bado|domingo),\s+\d{1,2}\s+de\s+\w+\s+de\s+\d{4}\s+P[aá]gina\s+\d+)$", re.I)
_ACCENT_FIRST = re.compile(r"(?:[oó]scar|[aá]ngel|[aá]lvar|[aá]vila|[eé]dgar|[eé]rika|[uú]rsula|[ií]ngrid|[ií]rma|[eé]dison|[aá]lex)", re.I)


def _whole_name(line):
    """pypdf splits a word at an accent now and then: 'Epiey ú Martha',
    'Barrera Rodr íguez', 'Gloria Iné s'. Put it back; a name that begins
    with the accent ('Hernández óscar Mauricio') keeps its own word."""
    def join(m):
        if _ACCENT_FIRST.match(m.group(2)):
            return m.group(1) + " " + m.group(2)
        return m.group(1) + m.group(2)
    line = re.sub(r"(\w) ([áéíóúñ][a-zñ]*)(?=\s|$)", join, line)
    return re.sub(r"([áéíóú]) ([b-df-hj-np-tv-xz])(?=\s|$)", r"\1\2", line)


def _clean_lines(block):
    """A question's lines. A division's key is made from them, so what this
    does to a line never changes: the name lists have list_lines."""
    return [re.sub(r"(\w) ([áéíóúñ])(?=\s|$)", r"\1\2", re.sub(r"\s+", " ", ln.strip()))
            for ln in block.splitlines()
            if ln.strip() and not _FURNITURE.match(ln.strip())]


def list_lines(block):
    lines = (re.sub(r"\s+", " ", ln.strip()) for ln in block.splitlines())
    return [_whole_name(ln) for ln in lines
            if ln and not _FURNITURE.match(ln) and not _LIST_NOISE.match(ln)]


def _join_split_words(text):
    # pypdf splits a kerned capital from its word now and then: 'V otos'.
    # Some issues put it on a line of its own ('V' / 'otación nominal a ...',
    # 'T' / 'OTAL:'): the heading, and the side under it, went unseen.
    return re.sub(r"(?m)\bV(?:[ ]|[ ]?\n)(ot(?:os|aci[oó]n)\b)", r"V\1", text)


def votes_in(text):
    """Every nominal vote list in an acta's text: [{question, offset, yes:
    [names], no: [names], said_yes, said_no}]. said_* are the totals the
    Secretaría read out just before the list (None when not found)."""
    text = _join_split_words(text or "")
    heads = list(_HEADING.finditer(text))
    out = []
    for i, m in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        body = text[m.start():end]
        hon = re.search(r"^\s*Honorables\s+Senador(?:es|as)\s*$", body, re.I | re.M)
        if not hon:
            continue
        question = " ".join(_clean_lines(body[:hon.start()]))   # a page break can fall inside it
        lines = list_lines(body[hon.end():])
        yes, no, side = [], [], None
        for ln in lines:
            if re.match(r"^Honorables\s+Senador(?:es|as)$", ln, re.I):
                continue                       # repeated before the other side's list
            hit = _SIDE.match(ln)
            if hit:
                side = "yes" if hit.group(1).lower().startswith("s") else "no"
                continue
            if side is None:
                continue
            if is_name(ln):
                (yes if side == "yes" else no).append(re.sub(r"\s+", " ", ln.rstrip(".")))
                continue
            break                              # the list has ended
        said = {}
        # The totals read out since the previous heading, never further back
        # (a vote whose totals are missing must not borrow the last vote's).
        since = heads[i - 1].end() if i else 0
        before = text[max(since, m.start() - 1500):m.start()]
        for side_word, n in _TOTAL.findall(before):
            said["yes" if side_word.lower().startswith("s") else "no"] = int(n)
        prev = out[-1] if out else None
        # The acta prints each side of a vote as a block of its own under the
        # same heading ("Votación Nominal a los Impedimentos ..." / Por el Sí /
        # names, then the heading again / Por el No / names): one vote. A
        # block with totals of its own above it is a new vote, even under the
        # same words (two impedimentos on one bill read alike).
        if prev and not said and not ((yes and prev["yes"]) or (no and prev["no"])) and (
                _same(prev["question"], question) or _other_half(prev, yes, no, question)):
            prev["yes"] += yes
            prev["no"] += no
            continue
        out.append({"question": question, "offset": m.start(), "yes": yes, "no": no,
                    "said_yes": said.get("yes"), "said_no": said.get("no")})
    return out


def _same(a, b):
    """The same heading printed twice. The two copies can differ by a word
    ("Proyecto de Ley" / "Proyecto Ley") or a stray quote, so compare the
    words up to the bill's number and allow one word's difference."""
    def words(q):
        return re.sub(r"[^a-z0-9 ]", " ", co_store_deaccent(q).lower()).split()
    wa, wb = words(a), words(b)
    if wa == wb:
        return True
    import difflib
    ops = difflib.SequenceMatcher(None, wa, wb, autojunk=False).get_opcodes()
    changed = sum(max(i2 - i1, j2 - j1) for tag, i1, i2, j1, j2 in ops if tag != "equal")
    return changed <= 2


def _other_half(prev, yes, no, question):
    """The second block of one vote under a heading worded otherwise ('los
    impedimentos presentados por A y B' / 'por B y A'). The numbers say so:
    the first block has both totals and all the names of one side only, and
    this one prints exactly as many names as the other side's total. The words
    must still be largely the same, so that two senators' own impedimentos
    (Gaceta 1990 of 2025) stay apart."""
    side, names = ("yes", yes) if yes else ("no", no)
    other = "no" if side == "yes" else "yes"
    if (yes and no) or not names or prev["said_" + side] != len(set(names)) \
            or not prev[other] or prev["said_" + other] != len(set(prev[other])):
        return False

    def words(q):
        return {w for w in re.sub(r"[^a-z0-9 ]", " ", co_store_deaccent(q).lower()).split()
                if len(w) > 3 and not re.match(r"honorable|senador", w)}
    mine = words(question)
    return bool(mine) and len(mine & words(prev["question"])) >= 0.75 * len(mine)


def tally(v):
    """'ok', 'partial' or None. 'ok': the names add up to what the
    Secretaría read out (a side with no total read must print no names: an
    unopposed vote prints no 'Por el No'). 'partial': exactly one name short
    on one side, nobody on both sides, nobody twice: trusted under the
    one-member-unknown rule (src/prov_store.py, Chris 12 November 2026),
    marked with an asterisk. Gaceta 769 of 2026 prints 82 names under a total
    of 83 for the omission vote on Acto Legislativo 27 of 2025."""
    if not (v["yes"] or v["no"]):
        return None
    if doubled(v):
        return None                            # someone on both sides
    # A name printed twice on one side stands for one member printed twice
    # and another left out (Gaceta 778 of 2026 prints 'Farelo Daza Carlos
    # Mario' twice under 'Por el No'): one member unknown, as below.
    short = 0
    for side in ("yes", "no"):
        said = v["said_" + side]
        names = len(set(v[side]))
        if said is None:
            if v[side]:
                return None
            continue
        if said == names:
            continue
        if said == names + 1:
            short += 1
            continue
        return None
    return "ok" if short == 0 else ("partial" if short == 1 else None)


def doubled(v):
    """The names printed under both 'Por el Sí' and 'Por el No' of one vote,
    accents and capitals aside ('Gómez Amín' / 'Gomez Amín')."""
    from tools.co_rollcalls import name_key
    no = {name_key("senado", n) for n in v["no"]}
    return sorted(n for n in set(v["yes"]) if name_key("senado", n) in no)


def on_both_sides(v):
    """Those names, when they are the vote's only fault: each side's names,
    these included, add up exactly to the total read out. Chris, 13 December
    2026: store the vote, those senators unknown, marked as the Gaceta's
    error. An eighth of the names at most: beyond that the two lists were not
    read apart."""
    yes, no, both = set(v["yes"]), set(v["no"]), doubled(v)
    if len(both) * 8 > len(yes | no) or (len(yes), len(no)) != (v["said_yes"] or 0, v["said_no"] or 0):
        return []
    return both


def agrees(v):
    return tally(v) == "ok"


NO_HEADING = "vote with no acta heading above it: "
# In the note of an issue that still leaves votes out, so it is read again once
# when the reader learns something, not at every run. Raise it then.
NOTE_MARK = "[reader 5] "

PARTIAL_NOTE = ("* one member's vote unknown, the printed names trusted: the Gaceta prints "
                "{0} name(s) under the Secretaría's totals of {1} Sí, {2} No")

BOTH_NOTE = ("* the Gaceta prints {0} under both Sí and No (its error): vote unknown, left out here; "
             "the Secretaría's totals are {1} Sí, {2} No")


REPEATED = " (votación repetida después)"


def divisions_of(text, year, number):
    """(divisions to store, notes) from one Senate acta issue's text. A
    division takes its sitting date from the nearest acta heading above it."""
    from tools.co_rollcalls import division_key, name_key, question_bill, question_keys
    heads = actas_in(text)
    out, notes = [], []
    for v in votes_in(text):
        above = [h for h in heads if h[0] < v["offset"]]
        if not above:
            notes.append(NO_HEADING + v["question"][:60])
            continue
        _, acta, date = above[-1]
        verdict, both = tally(v), on_both_sides(v)
        if verdict is None and not both:
            notes.append("acta {0} ({1}): names {2}/{3} against totals {4}/{5}: {6}".format(
                acta, date, len(v["yes"]), len(v["no"]), v["said_yes"], v["said_no"],
                v["question"][:60]))
            continue
        question = re.sub(r"^Votaci[oó]n\s+nominal\s+", "", v["question"], flags=re.I)
        question = question[:1].upper() + question[1:]
        key = division_key("senado", date, question)
        senado, camara = question_keys(question)
        bill = question_bill(question)
        other = camara if camara and camara != bill else None
        positions = {}
        names = {}
        unknown = {name_key("senado", n) for n in both}
        for side in ("yes", "no"):
            for name in v[side]:
                mk = name_key("senado", name)
                if mk in unknown:
                    continue
                positions[mk] = side
                names[mk] = name
        out.append({"division_key": key, "date": date, "acta": acta, "question": question,
                    "bill_key": bill, "other_key": other, "votes": positions, "names": names,
                    "source": "gaceta/{0}/{1:04d}".format(year, number),
                    "tally_note": PARTIAL_NOTE.format(
                        len(positions), v["said_yes"] or 0, v["said_no"] or 0)
                    if verdict == "partial" else BOTH_NOTE.format(
                        ", ".join(both), v["said_yes"] or 0, v["said_no"] or 0) if both else None})
    # One question put twice in a sitting (29-29, then 38-21) is two votes: the
    # last keeps the key, an earlier one says it was repeated.
    last = {d["division_key"]: n for n, d in enumerate(out)}
    for n, d in enumerate(out):
        if last[d["division_key"]] != n:
            again = sum(x["date"] == d["date"] and x["question"].startswith(d["question"] + REPEATED[:-1])
                        for x in out[:n])
            d["question"] += REPEATED if not again else REPEATED[:-1] + ", {0})".format(again + 1)
            d["division_key"] = division_key("senado", d["date"], d["question"])
    return out, notes


# --- one senator, one key -----------------------------------------------------

# The open-data file prefixed two senators' names with their office
# ("2do Vicepresidente Barrera Rodríguez Josué Alirio"), and the Gaceta and
# the file spell some names differently ("Laura Ester" / "Laura Esther",
# "Edwing" / "Edwin", "Blel Scaf" / "Blel Scaff"), and the Gaceta has its
# own typos ("Vaga Pérez" for "Vega Pérez"). Measured on the Mini, 13
# November 2026: 89 of 109 senators in four actas matched a stored key as
# printed; at least 14 of the other 20 were the same senator spelled
# another way. A name is matched to a stored senator when, office words
# aside, the two surnames are each within one letter and the first given
# names agree (within one letter, or the shorter a prefix of the longer:
# "Claudia" / "Claudia María" is "claudia" / "claudia"), and exactly one
# stored senator fits. Otherwise the name is a new key.
_OFFICE = re.compile(r"^(?:\d+\s*(?:er|ro|do|to|ra|da)?\s+)?(?:vice)?presidente?a?\s+", re.I)


def _plain(key):
    return _OFFICE.sub("", key.split("/", 1)[1]).split()


def _near(a, b):
    """Within one edit (insert, delete or substitute)."""
    if a == b:
        return True
    if abs(len(a) - len(b)) > 1:
        return False
    if len(a) > len(b):
        a, b = b, a
    i = 0
    while i < len(a) and a[i] == b[i]:
        i += 1
    return a[i:] == b[i + 1:] or a[i + 1:] == b[i + 1:]


def _given(a, b):
    return _near(a, b) or (a[0] == b[0] and (a.startswith(b) or b.startswith(a)))


class Senators:
    """The stored senators, to resolve a printed name to the key it already has."""

    def __init__(self, conn, division_key=None):
        self.keys = [r[0] for r in (
            conn.execute("SELECT member_key FROM co_votes WHERE division_key=?", (division_key,))
            if division_key else
            conn.execute("SELECT member_key FROM co_members WHERE chamber='senado'"))]
        self.exact = {}
        for k in self.keys:
            self.exact.setdefault(" ".join(_plain(k)), k)

    def resolve(self, key):
        words = _plain(key)
        hit = self.exact.get(" ".join(words))
        if hit:
            return hit
        if len(words) < 3:
            return key
        fits = set()
        for k in self.keys:
            other = _plain(k)
            if len(other) < 3:
                continue
            if _near(words[0], other[0]) and _near(words[1], other[1]) and _given(words[2], other[2]):
                fits.add(self.exact.get(" ".join(other), k))
        return fits.pop() if len(fits) == 1 else key

    def add(self, key):
        if key not in self.exact.values():
            self.keys.append(key)
            self.exact.setdefault(" ".join(_plain(key)), key)


def resolve_names(conn, divisions):
    """Rewrite each division's member keys to the stored senator's key. A vote
    read again keeps the keys it was stored under: by then the store knows
    more spellings, a name can resolve to another of them, and the senator
    would hold two rows in one vote (69 votes by 13 December 2026)."""
    senators = Senators(conn)
    for d in divisions:
        held = Senators(conn, d["division_key"])
        votes, names = {}, {}
        for mk, pos in d["votes"].items():
            key = held.resolve(mk)
            if key not in held.keys:
                key = senators.resolve(mk)
            if key in votes or (key != mk and key in d["votes"]):
                key = mk                       # two printed names, one senator: keep both as printed
            senators.add(key)
            votes[key] = pos
            names[key] = d["names"][mk]
        d["votes"], d["names"] = votes, names
    return divisions


# --- storing ------------------------------------------------------------------

def held_already(conn, d):
    """Does the open data hold this vote? It names the bill and not the
    question, and its totals differ from the acta's by a late vote or two. So:
    the same bill on the same day, the same side winning, the losing side
    within three. Leaning this way leaves a second near-identical vote on the
    bill out rather than storing one vote twice."""
    if d["date"] > COVERED_UNTIL:
        return False
    said = list(d["votes"].values())
    yes, no = said.count("yes"), said.count("no")
    bills = [b for b in (d["bill_key"], d["other_key"]) if b]
    for row in conn.execute("SELECT yes, no, bill_key, other_key FROM co_divisions WHERE "
                            "chamber='senado' AND date=? AND source NOT LIKE 'gaceta/%'", (d["date"],)):
        # A vote whose question names no bill can't be told apart: leave it out.
        same = not bills or row[2] in bills or (row[3] and row[3] in bills)
        if same and (row[0] > row[1]) == (yes > no) and abs(min(row[0], row[1]) - min(yes, no)) <= 3:
            return True
    return False


def store_divisions(conn, divisions, today):
    from tools.co_rollcalls import _bill_areas
    resolve_names(conn, divisions)
    for d in divisions:
        for mk, name in d["names"].items():
            conn.execute("INSERT INTO co_members (member_key, chamber, name, source, first_seen, "
                         "last_seen) VALUES (?,?,?,?,?,?) ON CONFLICT(member_key) DO UPDATE SET "
                         "last_seen=excluded.last_seen",
                         (mk, "senado", name, d["source"], today, today))
        yes = sum(1 for p in d["votes"].values() if p == "yes")
        no = sum(1 for p in d["votes"].values() if p == "no")
        conn.execute(
            "INSERT INTO co_divisions (division_key, chamber, date, question, bill_key, other_key, "
            "yes, no, source, areas, tally_note, first_seen, last_seen) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(division_key) DO UPDATE SET yes=excluded.yes, no=excluded.no, "
            "bill_key=excluded.bill_key, other_key=excluded.other_key, source=excluded.source, "
            "tally_note=excluded.tally_note, last_seen=excluded.last_seen",
            (d["division_key"], "senado", d["date"], d["question"], d["bill_key"], d["other_key"],
             yes, no, d["source"], co_store.dumps(_bill_areas(conn, d["bill_key"])),
             d.get("tally_note"), today, today))
        conn.executemany(
            "INSERT INTO co_votes (division_key, member_key, position) VALUES (?,?,?) "
            "ON CONFLICT(division_key, member_key) DO UPDATE SET position=excluded.position",
            [(d["division_key"], m, p) for m, p in d["votes"].items()])


def ledger(conn, year, number, kind, today, **cols):
    row = {"gaceta_key": gaceta_key(year, number), "year": year, "number": number,
           "kind": kind, "checked_at": today}
    row.update(cols)
    names = list(row)
    conn.execute(
        "INSERT INTO co_gacetas ({0}) VALUES ({1}) ON CONFLICT(gaceta_key) DO UPDATE SET {2}".format(
            ", ".join(names), ", ".join("?" * len(names)),
            ", ".join("{0}=excluded.{0}".format(n) for n in names if n != "gaceta_key")),
        [row[n] for n in names])


# --- fetching -----------------------------------------------------------------

def _status(exc):
    cause = getattr(exc, "cause", None)
    code = getattr(cause, "code", None)
    if isinstance(code, int):
        return code
    hit = re.search(r"HTTP(?: Error)? (\d{3})\b", str(cause or exc))
    return int(hit.group(1)) if hit else None


def pdf_pages(raw):
    import logging
    import pypdf
    # A ranged head and tail is a broken file by design: pypdf warns about
    # every object it cannot place (1,600 lines in a 42-issue run on the Mini).
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    reader = pypdf.PdfReader(io.BytesIO(raw), strict=False)
    return reader


# Some issues of about 2016-2017 embed fonts with no character map, so pypdf
# gives the glyph numbers: '6(1$'2' for 'SENADO', '5HS~EOLFD' for 'República'.
# The numbers are the usual TrueType order: ASCII less 29, the Mac accents less
# 30 to 32. Only lines that read as Spanish once put back are changed.
_SHIFTED = {i: i + 29 for i in range(3, 98)}
_SHIFTED.update({i: ord(bytes([i + 30]).decode("mac_roman")) for i in range(98, 130)})
_SHIFTED.update({ord(a): ord(b) for a, b in zip("ÈËÏÒ", "ÁÍÓÚ")})


# What only a line of glyph numbers holds: control characters, the symbols
# that stand for capitals, or a long run of capitals with no vowel sense.
_GLYPHS = re.compile(r"[\x03-\x08\x0e-\x1f$&'*+<=>@#\[\]\\^_{|}~]|[B-DF-HJ-NP-TV-Z]{6}")
_SPANISH = re.compile(r"^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9 .,;:()\-/°º\"“”¿?¡!&']+$")


def _reads(line):
    letters = [c for c in line if c.isalpha()]
    vowels = sum(1 for c in letters if co_store_deaccent(c).lower() in "aeiou")
    return len(letters) >= 0.6 * len(re.sub(r"\s", "", line)) and 0.28 <= vowels / max(1, len(letters)) <= 0.7


def _lower(line):
    letters = [c for c in line if c.isalpha()]
    return sum(1 for c in letters if c.islower()) / max(1, len(letters))


def unshift(text):
    out = []
    for line in text.split("\n"):
        if len(line.strip()) >= 6 and _GLYPHS.search(line):
            back = line.replace(" ", "\x03").translate(_SHIFTED)
            if _SPANISH.match(back) and _reads(back) and (
                    not _reads(line) or (_lower(line) < 0.25 and _lower(back) > 0.6)):
                # Some lines lose their spaces too: a name's capitals part it.
                line = back if " " in back.strip() else re.sub(
                    r"(?<=[a-záéíóúñü])(?=[A-ZÁÉÍÓÚÑ])", " ", back)
        out.append(line)
    return "\n".join(out)


def page1_text(head, tail):
    """Page 1 from the first and last bytes of a PDF (see the module head).
    The tail is laid at the end of the head; pypdf finds the xref by
    scanning when the offsets do not fit."""
    if tail is None or tail == head:
        raw = head
    elif len(tail) < TAIL_BYTES:                         # the 'last 512 KB' is the whole file
        raw = tail
    else:
        # A file under 768 KB: head and tail overlap, and joined end to end
        # every object would stand twice, out of place (13 December 2026: page
        # 1 of a quarter to a half of 2013-2017's issues read as no text).
        at = head.find(tail[:64])
        raw = head[:at] + tail if at >= 0 else head + b"\n" + tail
    try:
        return unshift(pdf_pages(raw).pages[0].extract_text() or "")
    except Exception:                                    # noqa: BLE001 - any parser failure
        return ""


def all_text(raw):
    reader = pdf_pages(raw)
    parts = []
    for i, page in enumerate(reader.pages, 1):
        try:
            parts.append("=== page {0} ===\n{1}".format(i, unshift(page.extract_text() or "")))
        except Exception as exc:                         # noqa: BLE001
            parts.append("=== page {0} ===\n[unreadable: {1}]".format(i, exc))
    return "\n".join(parts)


def peek(client, year, number):
    """(kind, page-1 text) or (None, '') when the number does not exist."""
    url = url_for(year, number)
    slug = "gc-{0}-{1:04d}".format(year, number)
    try:
        head = client.get_bytes(url, FEED, slug + "-head", first_bytes=HEAD_BYTES, archive=False)
    except FetchError as exc:
        # 416: the copy is an empty file (Gaceta 84 of 2023). A hole like a 404,
        # asked again with the holes, not an error that ends the year's scan.
        if _status(exc) in (404, 416):
            return None, ""
        raise
    if not head.startswith(b"%PDF"):
        return "other", ""
    tail = None
    if len(head) >= HEAD_BYTES:                          # a short reply was the whole file
        tail = client.get_bytes(url, FEED, slug + "-tail", last_bytes=TAIL_BYTES, archive=False)
    text = page1_text(head, tail)
    return classify(text), text


def read_issue(client, year, number):
    """The whole issue's text, archived (the extracted text, not the PDF:
    the URL is the provenance, and a Senate acta runs to 15-130 MB)."""
    url = url_for(year, number)
    slug = "gc-{0}-{1:04d}".format(year, number)
    raw = client.get_bytes(url, FEED, slug, archive=False, timeout=600)
    if len(raw) > MAX_PDF:
        raise ValueError("issue {0} is {1} bytes, over the cap".format(slug, len(raw)))
    text = all_text(raw)
    client.archive(text.encode("utf-8"), FEED, slug + "-text")
    return text, len(raw)


# --- the run ------------------------------------------------------------------

def _gap(conn, today, detail):
    conn.execute("INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?,?,?)",
                 (today, FEED, detail))


def read_and_store(conn, client, year, number, today, log=print, kind="senado_acta"):
    if kind == "camara_acta":
        return read_camara(conn, client, year, number, today, log=log)
    text, size = read_issue(client, year, number)
    return store_text(conn, text, year, number, today, size=size, log=log)


def read_camara(conn, client, year, number, today, log=print, image_text=None):
    """A Cámara acta: its register pictures through Tesseract
    (tools/co_camara_ocr.py). The OCR text is archived beside the issue's
    other raw text; the registers are kept in co_registers and settled
    after the run's reads (settle_all)."""
    from tools import co_camara_ocr as cam
    url = url_for(year, number)
    slug = "gc-{0}-{1:04d}".format(year, number)
    raw = client.get_bytes(url, FEED, slug, archive=False, timeout=600)
    if len(raw) > MAX_PDF:
        raise ValueError("issue {0} is {1} bytes, over the cap".format(slug, len(raw)))
    texts, capped = cam.ocr_issue(raw, image_text=image_text, log=log)
    client.archive(json.dumps(texts, ensure_ascii=False).encode("utf-8"), FEED, slug + "-ocr")
    # The acta's own text names the manual votes (tools/co_manual_votes.py).
    try:
        client.archive(all_text(raw).encode("utf-8"), FEED, slug + "-text")
    except Exception as exc:                             # noqa: BLE001 - the registers still count
        log("  [gap] gaceta {0}: text layer unreadable ({1})".format(gaceta_key(year, number), exc))
    registers = cam.parse_registers(texts)
    key = gaceta_key(year, number)
    cam.save_registers(conn, key, registers, today)
    note = "image cap of {0} reached: later registers not read".format(cam.MAX_IMAGES) if capped else None
    ledger(conn, year, number, "camara_acta", today, size=len(raw), divisions=len(registers),
           note=note, read_at=today)
    if note:
        _gap(conn, today, "gaceta {0}: {1}".format(key, note))
    log("co-gaceta: {0} Cámara acta: {1} image(s) read by OCR, {2} vote register(s)".format(
        key, len(texts), len(registers)))
    return 0, 1 if capped else 0


def store_text(conn, text, year, number, today, size=None, log=print):
    found, notes = divisions_of(text, year, number)
    divisions = [d for d in found if not held_already(conn, d)]
    store_divisions(conn, divisions, today)
    total = len(votes_in(text))
    said = list(notes)
    if len(found) > len(divisions):
        said.append("{0} vote(s) the open data holds already".format(len(found) - len(divisions)))
    ledger(conn, year, number, "senado_acta", today, size=size,
           actas=json.dumps([[a, d] for _, a, d in actas_in(text)][:20]),
           divisions=total, stored=len(divisions),
           note=(NOTE_MARK + "; ".join(said))[:2000],
           read_at=today)
    for n in notes:
        _gap(conn, today, "gaceta {0}: {1}".format(gaceta_key(year, number), n)[:300])
        log("  [gap] gaceta {0}: {1}".format(gaceta_key(year, number), n[:100]))
    log("co-gaceta: {0} Senate acta: {1} nominal vote(s), {2} stored".format(
        gaceta_key(year, number), total, len(divisions)))
    return len(divisions), len(notes)


def next_number(conn, year):
    row = conn.execute("SELECT MAX(number) FROM co_gacetas WHERE year=? AND kind!='missing'",
                       (year,)).fetchone()
    start = START.get(year, 1)
    return max(start, (row[0] or 0) + 1)


def list_early(conn, client, year, today, budget, log=print):
    """The issues before START[year], which the vote reading never asked for,
    newest first: a number is asked once, and a 404 is a hole."""
    have = {r[0] for r in conn.execute("SELECT number FROM co_gacetas WHERE year=?", (year,))}
    found = 0
    for number in range(START.get(year, 1) - 1, 0, -1):
        if number in have:
            continue
        if budget.exhausted():
            break
        kind, _ = peek(client, year, number)
        ledger(conn, year, number, kind or "missing", today)
        conn.commit()
        found += kind is not None
    return found


def goes_on(client, year, number):
    """The first of a few numbers further on that exists, or None. The copy
    lacks 639 to 664 of 2022, and the year was taken to end there with a
    thousand issues still to come (found 15 December 2026)."""
    for step in LOOK_AHEAD:
        if peek(client, year, number + step)[0] is not None:
            return number + step
    return None


def scan_year(conn, client, year, today, budget, closed, log=print, read=True):
    """Ask for each number after the highest known one until MISS_RUN 404s
    in a row with nothing further on (goes_on). 404s below a later hit are holes ('missing'); the trailing ones
    are not recorded, so next week asks again (the year may not be over)."""
    number = next_number(conn, year)
    misses, known = [], 0                # known: a later number that exists
    found = stored = gaps = 0
    while not budget.exhausted():
        if len(misses) >= MISS_RUN and number > known:
            known = goes_on(client, year, number) or 0
            if not known:
                break
        kind, _ = peek(client, year, number)
        if kind is None:
            misses.append(number)
        else:
            for m in misses:
                ledger(conn, year, m, "missing", today)
            misses = []
            found += 1
            if kind == "senado_acta" and not read:
                ledger(conn, year, number, kind, today)          # read_at NULL: owed
            elif kind == "senado_acta":
                try:
                    s, g = read_and_store(conn, client, year, number, today, log=log)
                    stored += s
                    gaps += g
                except (FetchError, ValueError) as exc:
                    # Classified, not read: read_at stays NULL and the next run reads it.
                    ledger(conn, year, number, kind, today, note=str(exc)[:300])
                    _gap(conn, today, "gaceta {0}: {1}".format(gaceta_key(year, number), exc)[:300])
                    log("  [gap] gaceta {0}: {1}".format(gaceta_key(year, number), str(exc)[:100]))
                    gaps += 1
            else:
                ledger(conn, year, number, kind, today)
            conn.commit()
        number += 1
    if closed and len(misses) >= MISS_RUN and number > known:
        for m in misses:
            ledger(conn, year, m, "missing", today)
        conn.commit()
    return found, stored, gaps


RECHECK_MAX = 60                 # holes asked again a run, oldest check first
RECHECK_AFTER_DAYS = 6


def recheck_holes(conn, client, today, budget, log=print, read=True):
    """A 404 below a number that exists is usually a late upload, not a gap
    in the series (13 November 2026: 21 holes between 1748 and 1782 of 2026,
    the newest issues). Ask the open years' holes again, a week after their
    last check, at most RECHECK_MAX a run. A year is open until 1 March of
    the next (its last issues are up by then); a closed year's holes stay."""
    year_now = int(today[:4])
    open_years = [year_now] + ([year_now - 1] if today < "{0}-03-01".format(year_now) else [])
    cutoff = (datetime.date.fromisoformat(today)
              - datetime.timedelta(days=RECHECK_AFTER_DAYS)).isoformat()
    rows = conn.execute(
        "SELECT year, number FROM co_gacetas WHERE kind='missing' AND checked_at <= ? "
        "AND year IN ({0}) ORDER BY checked_at, year, number LIMIT ?".format(
            ",".join("?" * len(open_years))),
        [cutoff] + open_years + [RECHECK_MAX]).fetchall()
    found = 0
    for year, number in rows:
        if budget.exhausted():
            break
        kind, _ = peek(client, year, number)
        if kind is None:
            ledger(conn, year, number, "missing", today)
        else:
            found += 1
            ledger(conn, year, number, kind, today)             # a Senate acta: read_at NULL, owed
        conn.commit()
    if found:
        log("co-gaceta: {0} late upload(s) found among {1} hole(s) asked again".format(found, len(rows)))
    return found


def archived_text(raw_dir, year, number):
    """The issue's text as read_issue archived it, or None."""
    slug = "gc-{0}-{1:04d}-text".format(year, number)
    return newest_text(glob.glob(os.path.join(raw_dir, "20*", "{0}_{1}.*".format(FEED, slug))))


def newest_text(paths):
    for path in sorted(paths, reverse=True):
        try:
            with open(path, "rb") as fh:
                raw = fh.read()
            text = (gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw).decode("utf-8", "replace")
        except (OSError, EOFError):
            continue
        if len(text) > 5000:
            return text
    return None


def reread_archived(conn, client, today, budget, log=print):
    """The Senate issues an older reader read, once each, read again from our
    own archive of their text: no request. A vote is stored on the same terms
    as any other, and one already stored keeps its key."""
    todo = conn.execute(
        "SELECT year, number, size FROM co_gacetas WHERE kind='senado_acta' AND read_at IS NOT NULL "
        "AND year >= {0} AND substr(COALESCE(note, ''), 1, ?) != ? "
        "ORDER BY year, number".format(FIRST_YEAR),
        (len(NOTE_MARK), NOTE_MARK)).fetchall()
    if not todo:
        return 0
    raw_dir = getattr(client, "raw_dir", None) or os.path.join(ROOT, "data", "raw")
    held, gaps = {}, 0
    for path in glob.glob(os.path.join(raw_dir, "20*", FEED + "_gc-*-text.*")):     # one sweep of the archive
        held.setdefault(os.path.basename(path).split("-text")[0], []).append(path)
    for year, number, size in todo:
        if budget.exhausted():
            break
        text = newest_text(held.get("{0}_gc-{1}-{2:04d}".format(FEED, year, number), []))
        if text is None:
            log("  [gap] gaceta {0}: its text is not in the archive here".format(gaceta_key(year, number)))
            gaps += 1
            continue
        gaps += store_text(conn, text, year, number, today, size=size, log=log)[1]
        conn.commit()
    return gaps


def owed(conn, camara=False):
    """(year, number, kind) of the issues still to read: Senate actas, and
    Cámara actas when Tesseract is here to read their registers. Issues before
    FIRST_YEAR are in the ledger for their speeches (tools/co_chamber.py
    --term): their Senate votes are not read (the open data has them), their
    Cámara votes are, back to CAMARA_FIRST_YEAR."""
    if camara:
        rows = conn.execute(
            "SELECT year, number, kind FROM co_gacetas WHERE read_at IS NULL AND "
            "((kind='senado_acta' AND year >= ?) OR (kind='camara_acta' AND year >= ?)) "
            "ORDER BY year, number", (FIRST_YEAR, CAMARA_FIRST_YEAR))
    else:
        rows = conn.execute(
            "SELECT year, number, kind FROM co_gacetas WHERE kind='senado_acta' AND read_at IS NULL "
            "AND year >= ? ORDER BY year, number", (FIRST_YEAR,))
    return [tuple(r) for r in rows]


def ocr_ready():
    from src import ocr
    return ocr.available("spa")


def read_owed(conn, client, today, budget, log=print, camara=None):
    gaps = 0
    camara = ocr_ready() if camara is None else camara
    for year, number, kind in owed(conn, camara=camara):
        if budget.exhausted():
            break
        try:
            gaps += read_and_store(conn, client, year, number, today, log=log, kind=kind)[1]
        except (FetchError, ValueError) as exc:
            _gap(conn, today, "gaceta {0}: {1}".format(gaceta_key(year, number), exc)[:300])
            gaps += 1
        conn.commit()
    return gaps


def run(conn, client, today, budget, log=print, reread=False, years=None, read=True, camara=None):
    """One pull: issues classified but not read, then each year's new numbers
    (`years` limits the scan, for a scratch test). read=False classifies
    only: a Senate acta is a 15 to 130 MB download at about 250 KB/s (100 to
    500 s, measured on the Mini 13 November 2026), too long for the weekly's
    hour, so the weekly lists them and jobs/co-gaceta-backfill.sh reads them."""
    gaps = 0
    if reread:
        conn.execute("UPDATE co_gacetas SET read_at=NULL WHERE kind='senado_acta'")
    if read:
        # The registers already stored get their manual votes FIRST, on a
        # share of the clock (15 December 2026): reading older actas by OCR
        # fills a three-hour run on its own, and an issue read before its text
        # was archived needs a fresh download (about two minutes each).
        from tools import co_camara_ocr
        co_camara_ocr.settle_all(conn, today, log=log)
        conn.commit()
        gaps += manual_votes(conn, client, today, drain.Budget(budget.seconds * MANUAL_SHARE), log=log)
        camara = ocr_ready() if camara is None else camara
        if not camara:
            log("  [skip] Cámara actas: OCR not available here (tesseract with spa); they stay owed")
        gaps += reread_archived(conn, client, today, budget, log=log)
        gaps += read_owed(conn, client, today, budget, log=log, camara=camara)
    if recheck_holes(conn, client, today, budget, log=log) and read:
        gaps += read_owed(conn, client, today, budget, log=log, camara=camara)   # a late acta
    this_year = int(today[:4])
    for year in years or range(FIRST_YEAR, this_year + 1):
        if budget.exhausted():
            break
        # A past year is closed once its issues are all up (redjurista had
        # 2025's last issue up by 30 December): trailing 404s are recorded.
        closed = today >= "{0}-03-01".format(year + 1)
        found, stored, g = scan_year(conn, client, year, today, budget, closed, log=log, read=read)
        gaps += g
        if found:
            log("co-gaceta: {0}: {1} new issue(s), {2} vote(s) stored".format(year, found, stored))
    if budget.exhausted():
        log("co-gaceta:" + budget.disclose(
            "issues classified in all", conn.execute("SELECT COUNT(*) FROM co_gacetas").fetchone()[0]))
    # The Cámara registers kept so far, settled against today's roster (no
    # network): new ones, and old ones the roster can now place.
    from tools import co_camara_ocr
    co_camara_ocr.settle_all(conn, today, log=log)
    _ledger_camara(conn)
    conn.commit()
    if read:
        gaps += manual_votes(conn, client, today, budget, log=log)
    return gaps


MANUAL_SHARE = 1 / 3      # of a run's clock, for the manual votes of registers already stored


def manual_votes(conn, client, today, budget, log=print):
    """The manual votes each Cámara acta's text names, added to its stored
    board registers (tools/co_manual_votes.py). An issue read before the text
    was archived is downloaded again for it, within the budget."""
    from tools import co_manual_votes as man
    raw_dir = getattr(client, "raw_dir", None) or os.path.join(ROOT, "data", "raw")
    from tools import co_camara_ocr as cam
    owed = man.owed(conn)
    people, gaps, added = man.members(conn), 0, 0
    ros = cam.roster(conn, cam.all_registers(conn)) if owed else None
    for gkey in owed:
        year, number = int(gkey[:4]), int(gkey[5:])
        text = archived_text(raw_dir, year, number)
        if text is None:
            if budget.exhausted():          # only a download waits for a later run
                continue
            try:
                text, _size = read_issue(client, year, number)
            except (FetchError, ValueError) as exc:
                _gap(conn, today, "gaceta {0}: text for manual votes: {1}".format(gkey, exc)[:300])
                gaps += 1
                continue
        added += man.apply_issue(conn, gkey, text, today, people=people, log=log, ros=ros)[1]
        man.close_issue(conn, gkey)
        conn.commit()
    left = len(man.owed(conn))
    if left:
        log("co-gaceta: manual votes:" + budget.disclose("issues owed", left))
    if added:
        log("co-gaceta: manual votes added: {0}".format(added))
    return gaps


def _ledger_camara(conn):
    conn.execute("UPDATE co_gacetas SET stored=(SELECT COUNT(*) FROM co_registers r WHERE "
                 "r.gaceta_key=co_gacetas.gaceta_key AND r.status='stored') WHERE kind='camara_acta' "
                 "AND read_at IS NOT NULL")


def summary(conn, log=print):
    rows = dict(conn.execute("SELECT kind, COUNT(*) FROM co_gacetas GROUP BY kind").fetchall())
    latest = conn.execute("SELECT MAX(date) FROM co_divisions WHERE source LIKE 'gaceta/%' "
                          "AND chamber='senado'").fetchone()[0]
    n = conn.execute("SELECT COUNT(*) FROM co_divisions WHERE source LIKE 'gaceta/%' "
                     "AND chamber='senado'").fetchone()[0]
    log("co-gaceta store: {0} issue(s) classified ({1} Senate actas, {2} Cámara actas, "
        "{3} other, {4} missing); {5} Senate division(s) from the Gaceta, latest sitting {6}".format(
            sum(rows.values()), rows.get("senado_acta", 0), rows.get("camara_acta", 0),
            rows.get("other", 0), rows.get("missing", 0), n, latest))
    reg = dict(conn.execute("SELECT status, COUNT(*) FROM co_registers GROUP BY status").fetchall())
    if reg:
        log("co-gaceta store: Cámara registers read by OCR: {0} stored, {1} not settled, "
            "{2} before the cut-off".format(reg.get("stored", 0), reg.get("gap", 0) + reg.get("unsettled", 0),
                                            reg.get("covered", 0)))


def make_client(raw_dir=None):
    client = guard(HttpClient(raw_dir=raw_dir or os.path.join(ROOT, "data", "raw")), FEED)
    client.set_host_throttle(HOST, 1.0)
    return client


def _camara_file(conn, raw, year, number, today, dry_run, save_ocr=None):
    """--file on a Cámara acta: OCR its registers and settle them against
    the store's roster (--db; a scratch copy for a test)."""
    from tools import co_camara_ocr as cam
    if raw[:1] in (b"[", b"{"):                     # a saved reading: no Tesseract
        texts, capped = [tuple(t[:1] + t[-1:]) for t in json.loads(raw.decode("utf-8"))], False
    else:
        texts, capped = cam.ocr_issue(raw)
        if save_ocr:
            with open(save_ocr, "w", encoding="utf-8") as fh:
                json.dump(texts, fh, ensure_ascii=False)
    registers = cam.parse_registers(texts)
    cam.save_registers(conn, gaceta_key(year, number), registers, today)
    known = cam.all_registers(conn)
    ros = cam.roster(conn, known)
    print("  {0} image(s) read, {1} register(s){2}; roster {3} names ({4} newly learned, not yet in co_members)".format(
        len(texts), len(registers), " (image cap hit)" if capped else "", len(ros.keys), len(ros.learned)))
    for reg in known:
        if not reg["gaceta_key"] == gaceta_key(year, number):
            continue
        votes, why = cam.settle(reg, ros)
        print("  {0} {1} {2}: {3}".format(reg["register_key"], reg["date"], (reg["question"] or "")[:60],
                                          "{0} votes{1}".format(len(votes), " *" if why else "")
                                          if votes else "not stored: " + (why or "")))
    if not dry_run:
        cam.settle_all(conn, today)
        _ledger_camara(conn)
        conn.commit()
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=None)
    ap.add_argument("--budget-seconds", type=float, default=BUDGET_S)
    ap.add_argument("--reread", action="store_true", help="read every Senate acta again")
    ap.add_argument("--no-read", action="store_true",
                    help="classify new issues only; Senate actas stay owed (the weekly)")
    ap.add_argument("--quiet-exit", action="store_true",
                    help="exit 10, writing nothing, when no acta is owed and no new issue exists")
    ap.add_argument("--file", help="parse one local PDF (or its .txt extract); with --dry-run stores nothing")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--year", type=int, help="scan this year only (a scratch test)")
    ap.add_argument("--start", type=int, help="with --year: the first number to ask for")
    args = ap.parse_args()
    if args.start and args.year:
        START[args.year] = args.start
    today = datetime.date.today().isoformat()
    conn = db.init_db(db.connect(":memory:" if args.dry_run else args.db))
    if args.file:
        raw = open(args.file, "rb").read()
        if args.file.endswith(".json"):
            text = ""
        else:
            text = raw.decode("utf-8") if args.file.endswith(".txt") else all_text(raw)
        hit = re.search(r"gc_(\d+)_(\d{4})", os.path.basename(args.file))
        number, year = (int(hit.group(1)), int(hit.group(2))) if hit else (0, 0)
        kind = classify(text.split("=== page 2 ===")[0])
        if args.file.endswith(".json"):            # an OCR reading saved by a --file run
            return _camara_file(conn, raw, year, number, today, args.dry_run)
        print("page 1 is:", kind)
        if kind == "camara_acta" and not args.file.endswith(".txt"):
            return _camara_file(conn, raw, year, number, today, args.dry_run,
                                save_ocr=re.sub(r"\.pdf$", "", args.file) + ".ocr.json")
        divisions, notes = divisions_of(text, year, number)
        for d in divisions:
            print("  {0} acta {1}{5}: {2} yes / {3} no: {4}".format(
                d["date"], d["acta"], sum(1 for p in d["votes"].values() if p == "yes"),
                sum(1 for p in d["votes"].values() if p == "no"), d["question"][:80],
                " *" if d["tally_note"] else ""))
        for n in notes:
            print("  [note]", n)
        if not args.dry_run:
            store_text(conn, text, year, number, today)
            conn.commit()
        return 0
    client = make_client(args.raw_dir)
    snapshot = ("SELECT COUNT(*), COUNT(read_at), SUM(kind != 'missing'), SUM(stored), "
                "(SELECT COUNT(*) FROM co_registers WHERE status='stored') FROM co_gacetas")
    before = conn.execute(snapshot).fetchone()
    gaps = run(conn, client, today, drain.Budget(args.budget_seconds), reread=args.reread,
               years=[args.year] if args.year else None, read=not args.no_read)
    after = conn.execute(snapshot).fetchone()
    conn.commit()
    summary(conn)
    conn.close()
    if args.quiet_exit and tuple(before) == tuple(after) and not gaps and not args.reread:
        print("co-gaceta: nothing new and nothing owed")
        return NOTHING_EXIT
    return GAPS_EXIT if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
