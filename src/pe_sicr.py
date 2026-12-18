"""Peru's plenary vote records of 2006-2026, read from the scans the
Congress's Relatoría lists on SICR (tools/pe_sicr_votes.py; 9 December 2026).

THE RECORDS. One PDF a session ("Asistencias y votaciones de la sesión del
19-10-2023"), a Lexmark scan with no text layer, one page an attendance
(ASISTENCIA) or a vote (VOTACIÓN) record printed by the chamber's electronic
system: a header (legislature, presiding member, 'Sesión del ...', 'VOTACIÓN:
Fecha: 19/10/2023 Hora: 10:34 am', 'Asunto:' and the subject), then every
congresista in three columns, each cell 'BANCADA SURNAMES, GIVEN POSITION'
('APP ACUÑA PERALTA, MARÍA GRIMANEZA SI +++'), then 'Resultados de VOTACIÓN'
with the totals in a fixed order (SI, NO, Abst., SinRes, Aus, LO, LE, LP,
Com, CEI, JP, Ban, Sus, F) beside the group table, and the record's id at the
foot ('26133 - 38300 - 06664').

READING. Tesseract's TSV (word boxes) for each page, so a cell is cut by its
position on the page, not by guessing where one name ends and the next
bancada begins: the three columns start at about 4%, 34% and 64% of the
width on every layout measured (1653 px JPEG pages of 2023, 4960 px CCITT
pages of 2019). The totals are the number at about 29% of the width on each
line under 'Resultados de'.

THE GUARD (9 December 2026, the coordinator's rule, as for Quebec and the
Dominican Republic): positions are stored ONLY when the cells read add up to
the printed totals, category by category; a cell whose name or position
cannot be read is counted as unread, so a record with one is never trusted.
A record that does not add up keeps its totals and subject, flagged
counts_match = 0, with no positions. Names are never guessed: a name that
does not match exactly one member is stored as printed with no member_key.
"""

from __future__ import annotations

import csv
import difflib
import io
import itertools
import re
import unicodedata

# The order the totals are printed in, and what each is stored as.
TOTALS = ("SI", "NO", "ABST", "SR", "AUS", "LO", "LE", "LP", "L25A", "COM", "CEI", "JP", "BAN", "SUS", "F", "REP")
ATTENDANCE_TOTALS = ("PRE", "AUS", "LO", "LE", "LP", "L25A", "COM", "CEI", "JP", "BAN", "SUS", "F", "REP")
# The totals' labels (2006-2025: Comisión, CEI, Junta, Bancada; 2026: 'Lic. sin
# goce de haber (L25A)' and none of those four), read by name, not by order.
TOTAL_LABELS = (
    ("SR", r"^S\S{0,2}N\s*R|^SINRES"), ("SUS", r"^SUSP"), ("SI", r"^[S5$][I1L!|T]{0,2}[\W4H]*\+|^SI\b"),
    ("NO", r"^N[O0Q]\W"), ("ABST", r"^A\S?ST|^ABS"), ("AUS", r"^AUSENT"), ("PRE", r"^PRESENT"),
    ("LO", r"OFICIAL|\(LO\)"), ("LE", r"ENFERMEDAD|\(LE\)"), ("L25A", r"GOCE|HABER|L25A"),
    ("LP", r"PERSONAL|\(LP\)"), ("CEI", r"INTERNACIONAL|\(CEI\)"), ("COM", r"^COMISION|\(COM\)"),
    ("JP", r"PORTAVOCES"), ("BAN", r"^BANCADA"), ("F", r"^FALLEC"),
    ("REP", r"^REPRESENT|\(REP\)"))
COLUMN_STARTS = (0.0, 0.338, 0.634)     # fractions of the page width
TOTAL_X = (0.25, 0.34)                  # where the totals' numbers sit (to 0.35 in 2026)
ABSENT_LATER = ("L25A", "COM", "CEI", "JP", "BAN", "REP")   # categories a year's form may not print: 0
SIZES = (129, 130, 131, 119, 120)       # members printed: the Congress's size, one out
CONGRESS = 130                          # its members since July 2011
OWN_ROW_UNTIL = "2016-01-01"             # the form that leaves the presiding member out of its totals
CODE = re.compile(r"^[A-Z][A-Z0-9-]{0,9}$")


def fold(text):
    return "".join(c for c in unicodedata.normalize("NFKD", text or "")
                   if not unicodedata.combining(c))


def read_tsv(tsv):
    """(page width, [[word dict] per line, top to bottom]) from Tesseract's TSV."""
    rows = list(csv.DictReader(io.StringIO(tsv), delimiter="\t", quoting=csv.QUOTE_NONE))
    width = 0
    lines = {}
    for r in rows:
        if r.get("level") == "1":
            width = width or int(r["width"])
        if r.get("level") != "5" or not (r.get("text") or "").strip():
            continue
        key = (int(r["block_num"]), int(r["par_num"]), int(r["line_num"]))
        lines.setdefault(key, []).append({"x": int(r["left"]), "y": int(r["top"]),
                                          "w": int(r["width"]), "text": r["text"].strip(),
                                          "conf": float(r["conf"])})
    out = sorted((sorted(ws, key=lambda w: w["x"]) for ws in lines.values()),
                 key=lambda ws: min(w["y"] for w in ws))
    return width, out


def line_text(ws):
    return " ".join(w["text"] for w in ws)


def position_of(tokens):
    """(position, tokens left) from a cell's tokens read from the end, or
    (None, tokens) when the cell ends in nothing a position can be."""
    toks = list(tokens)
    marker = None
    while toks and re.fullmatch(r"[-+=~_—–:.!,|]{2,}|[+]{1,3}|[-=]{1,3}", toks[-1]):
        marker = toks.pop()
    if not toks:
        return None, toks
    t = fold(toks[-1]).strip(".,:;'\"|")
    u = t.upper()
    if marker and "+" in marker and re.fullmatch(r"[S5$][I1Il!|]?", t, re.I):
        return "SI", toks[:-1]
    if marker and re.search(r"[-=]", marker) and re.fullmatch(r"N[O0]", u):
        return "NO", toks[:-1]
    # A position glued to its marker: 'SI+++', 'NO---', 'SIo-ve+' is not read.
    if re.fullmatch(r"S[I1L]\+{2,3}", u):
        return "SI", toks[:-1]
    if re.fullmatch(r"N[O0][-=]{2,3}", u):
        return "NO", toks[:-1]
    # The position read and a marker misread after it: 'SI 444', 'SI te', 'NO e'.
    if len(toks) >= 2 and len(toks[-1]) <= 4 and not re.fullmatch(r"[A-ZÁÉÍÓÚÑ]{2,}", toks[-1]):
        prev = fold(toks[-2]).strip(".,:;'\"|").upper()
        if prev in ("SI", "S1", "SL", "$I", "5I", "ST"):
            return "SI", toks[:-2]
        if prev in ("NO", "N0", "NQ", "NG"):
            return "NO", toks[:-2]
    # 'SIpHe-', 'SI-': the position and its marker run together.
    if re.fullmatch(r"S[I1l][^A-Za-z]*|SI[a-z+\-=]+[^ ]*", t):
        return "SI", toks[:-1]
    if re.fullmatch(r"ST", t) and marker is None:
        return "SI", toks[:-1]
    if re.fullmatch(r"N[OQ0G][^A-Za-z]*|NOS", t):
        return "NO", toks[:-1]
    simple = {"SI": "SI", "NO": "NO", "ABST": "ABST", "AUS": "AUS", "LO": "LO", "L0": "LO",
              "LE": "LE", "LP": "LP", "COM": "COM", "CEI": "CEI", "JP": "JP", "BAN": "BAN",
              "SUS": "SUS", "PRE": "PRE", "SINRES": "SR",
              # 'CO': at an ordinary committee's session, printed by 2018's
              # sheets (Chris, 18 December 2026: COM, never scored)
              "CO": "COM"}
    if u in simple and (u not in ("SI", "NO") or marker is None or len(toks) > 1):
        return simple[u], toks[:-1]
    return None, toks


POSITION_OFFSET = 0.225     # a cell's position starts this far (of the page width)
                            # right of its bancada: 0.246 to 0.264 measured, and
                            # no name word starts past 0.20


def zone_position(text):
    """What the position zone of a cell reads as, its marks run together
    ('SI+++', 'SI444', 'NO---', "NO'--", 'aus', 'Abst.', 'SinRes', 'LE'),
    or None. Close misreads of a single letter are taken ('ST' SI, 'dus'
    AUS, 'tE' LE): a wrong one cannot pass the guard, which counts every
    category against its printed total."""
    t = re.sub(r"\s+", "", fold(text or "")).lstrip("\"'`.,:;")
    t = re.sub(r"^\$(?=[1IRi4+])", "S", t)         # '$I+++', '$144.'
    if re.fullmatch(r"[iI]?[+4H]{2,3}\W*", t) and "+" in t:
        return "SI"                                  # 'i++', '+44': the marks alone
    t = re.sub(r"^[\W_]+(?=\w)", "", t)          # '—5I+++': a rule's dash before the mark
    if not t:
        return None
    u = t.upper()
    if re.match(r"^S[I1L]?N.{0,2}RES", u) or u.startswith("SINR") or re.match(r"^S[I1L]?[NM][A-Z]?[RKFP]?ES\W*$", u):
        return "SR"
    if re.fullmatch(r"SUS\W*", u):
        return "SUS"
    if u.rstrip(".,:;-") in ("REP", "LR"):
        return "REP"                                 # on representation (2006-2016; 'LR' from 2016)
    if re.fullmatch(r"AD.?ST\W*", u):
        return "ABST"
    if re.fullmatch(r"S[I1][+4HMT7»]*\+[+4HMT7»]*", u) and len(u) >= 4:
        return "SI"
    if re.fullmatch(r"[RT]US\W*", u):
        return "AUS"
    if re.fullmatch(r"P[RAU]E\W*", u):
        return "PRE"
    if re.fullmatch(r"AB.?ST\W*|ABST.*", u):
        return "ABST"
    if re.fullmatch(r"\*{2,3}", t):
        return "PRES"
    # 10 December 2026, from the 2021-26 votes that did not add up: the
    # mark's tail misread ('SIT+++', 'SI+2+', 'Si HH', 'SE++'), or the
    # letters lost and only the marks left ('i++', '++4' SI; 'Ny-===',
    # 'MO.--=', 'NI=>' NO), or the first letter lost ('us' AUS).
    if re.fullmatch(r"[S5$][I1LT!|E]?T?[+4HI2*:\-5]*", u) and re.search(r"[+4H]", u[1:]) \
            and len(re.findall(r"[+4H]", u)) >= 2 or u == "SIT":
        return "SI"
    if re.fullmatch(r"[NM][A-Z0-9();.:]{0,3}[-=~_<>]+\W*", u) and re.search(r"[-=]", u):
        return "NO"
    if re.fullmatch(r"N[O0]M{1,3}\W*", u):
        return "NO"                                  # 'NO mm': the dashes read as m's
    if re.fullmatch(r"U[S5]\W*", u):
        return "AUS"
    if re.fullmatch(r"AB.{0,3}ST\W*", u):
        return "ABST"
    if re.fullmatch(r"[S5$][I1LT!|]?[+4H\W]*", u) and ("+" in u or "4" in u or re.fullmatch(r"[S5$][I1LT!|]\W*", u)):
        return "SI"
    if re.fullmatch(r"N[O0QGD][-=~_'\W]*", u) or re.fullmatch(r"M[O0][-=~_]+\W*", u):
        return "NO"
    if re.fullmatch(r"[ADÁ34QJ][A-Z0-9]?U[S5]\W*", u):
        return "AUS"
    if re.fullmatch(r"[L1I|][O0]\W*", u):
        return "LO"
    if re.fullmatch(r"[L1I|TCE]E\W*", u):
        return "LE"
    if re.fullmatch(r"[L1I|]P\W*", u):
        return "LP"
    if re.fullmatch(r"[L1I|][2Z][5S][A4]\W*", u):
        return "L25A"
    if u in ("COM", "CEI", "JP", "BAN", "PRE"):
        return u
    if re.fullmatch(r"(?:C[O0]|FA)[.,]?", u):
        return "COM" if u[0] == "C" else "F"         # 26 September 2018's form cuts 'Com' and prints 'FA'
    if re.match(r"[^\W\d_]{3,}\s", (text or "").strip()) and (text or "").strip()[:3].isupper():
        return None                                  # 'SOL SI+++': a name's word first (parse_cell)
    return _loose_mark(u)


def _loose_mark(u):
    """The 2010-2013 forms' small typewriter marks, a letter or two misread
    (13 December 2026): 'HO=--', 'KO===', 'WNO-=-' NO; 'SIr++', 'S51+++',
    'Sie.»' SI; 'SNIReS', '5nRes', 'SKRES' SinRes; '2us', 'nus' AUS. Each kind
    keeps the one feature the others lack (dashes, pluses, 'RE', 'US'), and
    what it says still has to add up, category by category."""
    if len(u) > 9:
        return None
    if re.fullmatch(r"[35][1I]\W*[+4]{2,3}", u):
        return "SI"                                  # '31 +++'
    if re.fullmatch(r"[S5$]{1,2}[A-Z0-9]{0,3}RE\w{0,3}\W*", u):
        return "SR"
    if "+" not in u and re.match(r"W?[NHKWRM]\W?[OQ0DG]", u) and len(re.findall(r"[-=~_<>»”]", u)) >= 2:
        return "NO"
    if re.match(r"[S5$]{1,2}[I1LTHE!|+4]", u) and len(re.findall(r"[+]", u)) >= 1 and len(u) >= 3 \
            and not re.search(r"[-=]{2}", u):
        return "SI"
    if re.fullmatch(r"[S$][5S$]?[I1L]\w{0,3}[\W]*|SH\W*", u) and len(u) <= 6 and u not in ("SIN", "SL", "S1"):
        return "SI"
    if re.fullmatch(r"[^S5$\W]?U[S5]\W*", u):
        return "AUS"
    return None


def parse_cell(words, width=None, edge=None):
    """One column's words of one line -> {bancada, name_raw, position}, a
    dict with position None (a cell not read), or None (an empty cell).
    With the page width, the position is what lies POSITION_OFFSET right of
    the bancada; without it (or with no bancada), the last tokens. With the
    x its column's bancadas start at (edge), a first word too far right of it
    is the name's, its group not read ('SALGADO RUBIANES, LUZ')."""
    if not words:
        return None
    toks = [w["text"] for w in words]
    bancada = None
    while len(words) > 2 and re.fullmatch(r"[\W_]{1,3}", toks[0]):
        words, toks = words[1:], toks[1:]          # '|', '—': a rule's ink before the group
    first = re.sub(r"^[\W_]+|[\W_]+$", "", toks[0])    # 'NGP.—', 'GPFP.' (13 December 2026)
    if len(first) <= 3 and first.isalpha() and first != first.upper():
        first = first.upper()                      # 'sP', 'pp' (10 December 2026)
    lost = bool(width and edge is not None and words[0]["x"] - edge > 0.025 * width)
    if CODE.match(first) and len(words) > 1 and not lost:
        bancada = first
    if width and (bancada or lost):
        cut = (edge if lost else words[0]["x"]) + POSITION_OFFSET * width
        named = words if lost else words[1:]
        name_toks = [w["text"] for w in named if w["x"] < cut]
        zone_words = [w["text"] for w in named if w["x"] >= cut]
        pos = zone_position(" ".join(zone_words))
        # a long name can run past the cut ('JUAN C.', 'GLADYS M.'): a name
        # initial leading the zone moves back to the name
        while pos is None and len(zone_words) > 1 and re.fullmatch(r"\w{1,2}\.", zone_words[0]):
            name_toks.append(zone_words.pop(0))
            pos = zone_position(" ".join(zone_words))
        # 'PÉREZ TELLO DE RODRÍGUEZ, MARÍA SOL PRE', '..., FREDDY FERNAN NO---'
        # (10 December 2026): whole name words lead the zone, the mark is last.
        for i in range(1, len(zone_words) if pos is None else 0):
            if not re.fullmatch(r"[^\W\d_]{2,}", zone_words[i - 1]):
                break
            tail = zone_position(" ".join(zone_words[i:]))
            if tail:
                name_toks, pos = name_toks + zone_words[:i], tail
                break
        rest = name_toks
    else:
        pos, rest = position_of(toks)
        if bancada and rest and rest[0] == toks[0]:
            rest = rest[1:]
    name = " ".join(rest).strip()
    if not name or ("," not in name and not (bancada and pos and len(rest) >= 2)):
        return {"bancada": bancada, "name_raw": name or None, "position": pos if name else None}
    name = re.sub(r"\s+", " ", re.sub(r"[^\w,. ÁÉÍÓÚÑÜáéíóúñü'-]", "", name)).strip(" .")
    return {"bancada": bancada, "name_raw": name, "position": pos}


def _number(text):
    t = text.strip(".,:;'\"()-")
    if re.search(r"\d", t) or t == "SO":
        t = t.replace("O", "0").replace("S", "5")     # '1O', 'SO': a 0 and a 5
    t = {"O": "0", "o": "0", "D": "0", "l": "1", "I": "1", "|": "1", "!": "1"}.get(t, t)
    return int(t) if t.isdigit() else None


def _less_the_seal(cells):
    """The cells without a row made of the seal's ink: no comma and eight letters
    at most ('ES', '¿3%', 'ES DE LA') in a page that has the whole Congress's 130
    rows without it. Nineteen votes of 2023 to 2026 and one of October 2024 not
    trusted had such a 131st member, on leave by a stray 'LE' or 'LO' (15
    December 2026). With fewer rows it may be a member whose name was lost,
    as one of 10 May 2012 is, and stays."""
    def ink(c):
        name = c["name_raw"] or ""
        return "," not in name and sum(1 for x in name if x.isalpha()) <= 8
    real = [c for c in cells if not ink(c)]
    return real if len(real) == CONGRESS else cells


def parse_page(tsv):
    """One page's TSV -> a record dict, or None for a page that is neither."""
    width, lines = read_tsv(tsv)
    if not width or not lines:
        return None
    texts = [line_text(ws) for ws in lines]
    head = "\n".join(texts[:8])
    kind = ("vote" if re.search(r"VOTACI[ÓO]N\W{0,6}(?::|FECHA)", fold(head).upper().replace("Ó", "O"))
            else "attendance" if re.search(r"ASISTENCIA\W{0,6}(?::|FECHA)", fold(head).upper()) else None)
    if not kind:
        return None
    m = re.search(r"Fecha\s*:?\s*(\d{1,2})/(\d{1,2})/(\d{4})\s*Hora\s*:?\s*(\d{1,2}):(\d{2})\s*([ap])\.?\s*m",
                  fold(head), re.I)
    date = time = None
    if m:
        date = "{0}-{1:02d}-{2:02d}".format(m.group(3), int(m.group(2)), int(m.group(1)))
        hh = int(m.group(4)) % 12 + (12 if m.group(6).lower() == "p" else 0)
        time = "{0:02d}:{1}".format(hh, m.group(5))
    pres = re.search(r"Presidente\s*:\s*([^\n]+)", head)
    presiding_name = fold(pres.group(1)).upper().replace(",", "").split() if pres else None
    header_top = fold("\n".join(texts[:4])).upper()
    res_at = next((i for i, t in enumerate(texts) if re.match(r"\s*Resultados\s+de", fold(t))), None)
    if res_at is None:      # its first words lost: the group table's head is on the same line
        res_at = next((i for i, t in enumerate(texts) if i > 8 and re.search(r"Grupo\s+Parlam", fold(t))), None)
    first = next((i for i, t in enumerate(texts) if re.search(r"(VOTACI|ASISTENCIA)", fold(t).upper())), 0) + 1
    subject, cells, unread = [], [], 0
    starts = column_starts(lines, first, res_at, width)
    last = res_at if res_at is not None else len(lines)

    def columns(ws):
        cols = [[], [], []]
        for w in ws:
            f = w["x"] / width
            cols[2 if f >= starts[2] else 1 if f >= starts[1] else 0].append(w)
        return cols
    edges = column_edges([columns(ws) for ws in lines[first:last]], width)
    mark_x = [[], [], []]       # where each column's marks are printed
    for i in range(first, last):
        cols = columns(lines[i])
        parsed = [parse_cell(c, width, edge) for c, edge in zip(cols, edges)]
        # The table starts at the first line with two cells read whole; the
        # subject above it has commas and capitals too ('LEY 4218, 4954, ...').
        if not cells and sum(1 for p in parsed if p and p["position"] and p["bancada"]) < 2 \
                and sum(1 for c, p in zip(cols, parsed) if _laid_out(c, p, width)) < 2:
            parsed = []
        if any(p and p["name_raw"] and "," in p["name_raw"] and p["bancada"] for p in parsed):
            for p in parsed:
                if p is None or (p["name_raw"] is None and p["position"] is None):
                    continue        # specks: a cell with nothing read is no cell
                if "," not in (p["name_raw"] or "") and not p["position"]:
                    continue        # the seal's ink beside the last rows; a member lost
                                    # here leaves the cells short of the totals
                if not p["position"] and (not p["bancada"] or (p["name_raw"] or "").endswith(",")):
                    continue        # the seal's words with a comma ('ARE DE LA REGA,'),
                                    # 10 December 2026: no group and no mark; a member
                                    # lost so leaves the cells short too, so not trusted
                if p["position"] is None and p["name_raw"] and presiding_name and kind == "vote":
                    # The presiding member is printed with '***' (not voting), which
                    # the scan rarely keeps legible: known by the header's name.
                    base = re.sub(r"\s+\S{1,5}$", "", p["name_raw"])
                    for name in (p["name_raw"], base):
                        if fold(name).upper().replace(",", "").split() == presiding_name:
                            p["name_raw"], p["position"] = name, "PRES"
                if p["position"] is None and kind == "vote" and "," in (p["name_raw"] or "") \
                        and fold(p["name_raw"]).upper() in header_top:
                    p["position"] = "PRES"      # the header's Presidente, its label under the seal
                if p["position"] is None or not p["name_raw"]:
                    unread += 1
                k = next(j for j, q in enumerate(parsed) if q is p)
                ys = sorted(w["y"] for w in cols[k])
                p["at"] = (k, ys[len(ys) // 2] / width)
                if p["position"] and zone_position(cols[k][-1]["text"]) == p["position"]:
                    mark_x[k].append(cols[k][-1]["x"] / width)
                cells.append(p)
        elif not cells and not parsed:
            t = texts[i]
            if not re.match(r"\s*Asunto\s*:?\s*$", t):
                subject.append(re.sub(r"^\s*Asunto\s*:\s*", "", t))
    cells = _less_the_seal(cells)
    unread = sum(1 for c in cells if c["position"] is None or not c["name_raw"])
    _mend_bancadas(cells)
    if kind == "vote" and not any(c["position"] == "PRES" for c in cells):
        chair = _in_the_chair([c for c in cells if not c["position"]], texts[:6])
        if chair:
            chair["position"] = "PRES"
            unread -= 1
    totals, rep_row = {}, False
    if res_at is not None:
        order = TOTALS if kind == "vote" else ATTENDANCE_TOTALS
        totals = read_totals(lines[res_at + 1:], width, order)
        rep_row = "REP" in totals
        for code in order:
            totals.setdefault(code, 0 if code in ABSENT_LATER and totals else None)
        if totals.get("LP") is None and rep_row:
            totals["LP"] = 0        # the 2006-2016 form: 'Representación (Rep)' and no personal leave
    rid = None
    for t in reversed(texts[-6:]):
        r = re.search(r"(\d{5})\s*-\s*(\d{5})\s*-\s*(\d{5})\s*$", t)
        if r:
            rid = "{0}-{1}-{2}".format(*r.groups())
            break
    return {"kind": kind, "date": date, "time": time, "record": rid,
            "presiding": pres.group(1).strip() if pres else None,
            "subject": re.sub(r"\s+", " ", " ".join(subject)).strip() or None,
            "cells": cells, "unread": unread, "totals": totals,
            # where a crop finds the totals and each column's marks, in page
            # widths (tools/pe_sicr_votes.py, read_crops and settle)
            "totals_y": lines[res_at][0]["y"] / width if res_at is not None else None,
            "marks_x": [sorted(xs)[len(xs) // 2] if len(xs) >= 5 else None for xs in mark_x],
            "head": texts[:6],
            "apart": rep_row}         # the 2006-2016 form: totals without the presiding member


def read_totals(lines, width, order):
    """{code: number or None} for the results table's rows."""
    totals = {}
    for ws in lines:
        if not ws or ws[0]["x"] / width >= 0.12:
            continue
        label = [w for w in ws if w["x"] / width < TOTAL_X[0] + 0.01]
        code = total_code(" ".join(w["text"] for w in label))
        if code not in order or code in totals:
            continue
        nums = [w for w in ws if TOTAL_X[0] + 0.01 <= w["x"] / width < TOTAL_X[1] + 0.01
                and not w["text"].startswith("(")]
        totals[code] = _number(nums[0]["text"]) if nums else None
    return totals


def crop_marks(tsv, scale, left, top, column, cells):
    """{cell index: position} from one column's marks read on their own. The
    crop's corner is (left, top) and its words' pixels are 1/scale of a page
    width; a mark goes to the cell on its line, nearer than half a row."""
    mine = sorted((c["at"][1], i) for i, c in enumerate(cells) if c.get("at") and c["at"][0] == column)
    if len(mine) < 2:
        return {}
    gaps = sorted(b[0] - a[0] for a, b in zip(mine, mine[1:]))
    row = gaps[len(gaps) // 2]
    out = {}
    for ws in read_tsv(tsv)[1]:
        ys = sorted(w["y"] for w in ws)
        y, text = top + ys[len(ys) // 2] / scale, [w["text"] for w in ws]
        near, i = min((abs(y - cy), i) for cy, i in mine)
        # a long name's end comes into the crop before its mark
        pos = zone_position(" ".join(text)) or (zone_position(text[-1]) if len(text) > 1 else None)
        if near < 0.45 * row and pos and i not in out:
            out[i] = pos
    return out


def missing_rows(cells):
    """[(column, y)] of the lines between two read lines of a column where the
    spacing says one, two or three more are printed, and above a column's
    first when the other columns start higher."""
    out = []
    tops = [min([c["at"][1] for c in cells if c.get("at") and c["at"][0] == k], default=None) for k in range(3)]
    for k in range(3):
        ys = sorted(c["at"][1] for c in cells if c.get("at") and c["at"][0] == k)
        if len(ys) < 20:
            continue
        gaps = sorted(b - a for a, b in zip(ys, ys[1:]))
        row = gaps[len(gaps) // 2]
        top = min(t for t in tops if t is not None)
        out += [(k, ys[0] - row * i) for i in range(1, min(3, round((ys[0] - top) / row)) + 1)]
        for a, b in zip(ys, ys[1:]):
            n = round((b - a) / row)
            if 2 <= n <= 4:
                out += [(k, a + (b - a) * i / n) for i in range(1, n)]
    return out


def row_mark(words):
    """The mark a line's crop holds, its first letters enough: nothing else
    stands there, and the rough 2011 scans leave the signs after them as any
    letters ('NQana', 'HQ', 'SI0p+', '514+w+')."""
    if not words:
        return None
    pos = zone_position(" ".join(words)) or zone_position(words[0])
    if pos:
        return pos
    t = re.sub(r"^[^\w$]+", "", fold(words[0])).upper()
    for rx, code in ((r"[NHMK][O0QG]", "NO"), (r"S[I1]?[NM]R", "SR"), (r"[S5$][I1L4]", "SI"),
                     (r"A[BI]\W?5?ST", "ABST"), (r"[4LI1]E\b", "LE")):
        if re.match(rx, t):
            return code
    return None


def row_cell(tsv, scale, left, mark_x):
    """The cell in one line's crop: the mark is what stands where the column's
    marks do, the name what stands before it. left and mark_x are in page
    widths, scale the crop's pixels to a page width."""
    words = [dict(w, x=w["x"] / scale + left) for ws in read_tsv(tsv)[1] for w in ws]
    words.sort(key=lambda w: w["x"])
    zone = [w["text"] for w in words if w["x"] >= mark_x - 0.012]
    pos = row_mark(zone)
    rest = [w for w in words if w["x"] < mark_x - 0.012]
    bancada = None
    while rest and re.fullmatch(r"[\W_]{1,3}", rest[0]["text"]):
        rest = rest[1:]
    if len(rest) > 1 and CODE.match(rest[0]["text"].strip(".,")) and "," not in rest[0]["text"]:
        if rest[1]["x"] - rest[0]["x"] >= 0.025:
            bancada, rest = rest[0]["text"].strip("."), rest[1:]
    name = re.sub(r"[^\w,. '-]", "", " ".join(w["text"] for w in rest)).strip(" .")
    return {"bancada": bancada, "name_raw": re.sub(r"\s+", " ", name) or None, "position": pos}


VOTES = ("SI", "NO", "ABST")


def settle(recs, totals, marks):
    """The vote a page's readings and its crops' (13 December 2026) make
    together, or None. totals: [{code: number}] and marks: [{cell: position}],
    one per crop reading, the cells numbered as combine(recs) has them.

    Each member takes the position most readings gave; a total the page lost,
    or the crops read differently, is the crops'. If that does not add up, one
    or two members whose readings disagree may take another position READ FOR
    THEM, when exactly one way of doing so makes every category agree. A
    dispute between voting yes, no and abstaining is never settled so: the
    totals are no evidence of which member it was. On the 2006-2016 form the
    member the header names as presiding does not vote, whatever their '***' was
    read as."""
    base = combine(recs)
    if any("REP" in t for t in totals) or any(r.get("apart") for r in recs):
        base["apart"] = True        # the 2006-2016 form's own row
        if base["totals"].get("LP") is None:
            base["totals"]["LP"] = 0
    said = {}
    for r in recs:
        for c in r["cells"]:
            if c.get("name_raw") and c.get("position"):
                said.setdefault(fold(c["name_raw"]).upper(), []).append(c["position"])
    cells, other = [], []
    for i, c in enumerate(base["cells"]):
        got = said.get(fold(c.get("name_raw") or "").upper(), []) + [m[i] for m in marks if m.get(i)]
        pos = c["position"]
        if got and pos != "PRES":
            n = max(got.count(v) for v in got)
            if pos is None or got.count(pos) < n:
                pos = next(v for v in got if got.count(v) == n)
        cells.append(dict(c, position=pos))
        other += [(i, v) for v in dict.fromkeys(got)
                  if v != pos and pos != "PRES" and not (v in VOTES and pos in VOTES)]
    if base.get("apart") and not any(c["position"] == "PRES" for c in cells):
        seat = _in_the_chair(cells, base.get("head") or [])
        for i, c in enumerate(cells):
            if c is seat:
                cells[i] = dict(c, position="PRES")
                other = [o for o in other if o[0] != i]

    def made(flips, tot):
        new = list(cells)
        for i, v in flips:
            new[i] = dict(new[i], position=v)
        return dict(base, cells=new, totals=tot,
                    unread=sum(1 for c in new if not c["position"] or not c["name_raw"]))
    crop = {k: [t[k] for t in totals if t.get(k) is not None] for k in base["totals"]}
    crop = {k: max(v, key=v.count) if v else None for k, v in crop.items()}
    filled = {k: crop[k] if v is None else v for k, v in base["totals"].items()}
    reread = {k: v if crop[k] is None else crop[k] for k, v in base["totals"].items()}
    tables = [filled] + ([reread] if reread != filled else [])
    # A total read more than one way is the one the members' cells count, if
    # any reading of it was that: the number was read there, not supposed.
    mine = [tally(dict(base, cells=cells)), tally(dict(base, cells=[c for c in cells if c["position"] != "PRES"]))]
    agreed = []
    for t in mine:
        ways = {k: [r["totals"].get(k) for r in recs] + [x.get(k) for x in totals] for k in filled}
        agreed.append({k: t.get(k, 0) if t.get(k, 0) in ways[k] else reread[k] for k in filled})
    for tot in tables + agreed:
        rec = made((), tot)
        if adds_up(rec) or infer_one(rec):
            return rec
    for tot in tables:
        for n in (1, 2):
            hits = [rec for flips in itertools.combinations(other, n) if len({i for i, _ in flips}) == n
                    for rec in (made(flips, tot),)
                    if (not rec["unread"] and _exact(rec)) or (n == 1 and infer_one(rec))]
            if len(hits) == 1:
                return hits[0]
            if hits:
                break
    return None


def _exact(rec):
    """Every category equal to its printed total, none lost that a cell is in."""
    rec = _apart(rec) if rec.get("apart") and _apart(rec) else rec
    t = tally(rec)
    return all(rec["totals"].get(code) == t.get(code, 0) or (rec["totals"].get(code) is None and not t.get(code))
               for code in TOTALS) and sum(t.values()) == len(rec["cells"]) and all(k in TOTALS for k in t)


def _in_the_chair(unread, head):
    """The one unread cell whose member the header's 'Presidente:' names, read
    through the seal that covers it ('*** Piso ENROARA E 'ONUNEZ, LUIS'), or
    None: the name must end a header line at least two thirds alike and no
    other unread cell come near. The presiding member's '***' reads as
    anything ('ERA', 'told'); the totals still have to agree."""
    scores = []
    for c in unread:
        name = fold(c["name_raw"] or "").upper()
        if "," not in name:
            continue
        best = max([difflib.SequenceMatcher(None, name, fold(t).upper()[-k:]).ratio()
                    for t in head for k in (len(name) - 3, len(name), len(name) + 2)] or [0])
        scores.append((best, c))
    scores.sort(key=lambda x: -x[0])
    if scores and scores[0][0] >= 0.66 and (len(scores) == 1 or scores[1][0] <= scores[0][0] - 0.15):
        return scores[0][1]
    return None


def column_edges(rows, width):
    """The x each column's bancadas start at: the middle one of the cells set
    out as bancada, gap, name; None for a column with fewer than five."""
    out = []
    for k in range(3):
        xs = sorted(r[k][0]["x"] for r in rows if len(r[k]) > 2
                    and CODE.match(re.sub(r"^[\W_]+|[\W_]+$", "", r[k][0]["text"]))
                    and 0.03 <= (r[k][1]["x"] - r[k][0]["x"]) / width <= 0.06
                    and any("," in w["text"] for w in r[k][1:]))
        out.append(xs[len(xs) // 2] if len(xs) >= 5 else None)
    return out


def _laid_out(words, parsed, width):
    """True for a cell set out as the table's cells are, whatever its mark
    reads as: a group's code, the name about 0.04 of the width after it, a
    comma in it and something where the mark is printed."""
    if not parsed or not parsed["bancada"] or "," not in (parsed["name_raw"] or ""):
        return False
    words = [w for w in words if re.search(r"\w", w["text"])]
    return len(words) > 2 and 0.03 <= (words[1]["x"] - words[0]["x"]) / width <= 0.06 \
        and 0.23 <= (words[-1]["x"] - words[0]["x"]) / width <= 0.30


def total_code(label):
    """The category a totals row's label names, or None."""
    t = fold(label).upper().strip()
    for code, rx in TOTAL_LABELS:
        if re.search(rx, t):
            return code
    return None


def column_starts(lines, first, res_at, width):
    """The three columns' left edges for this page, from where the bancada
    codes the results table lists sit in the member table (2026's margin is
    wider than earlier years'); COLUMN_STARTS when they cannot be found."""
    if res_at is None:
        return COLUMN_STARTS
    codes = set()
    for ws in lines[res_at + 1:]:
        inside = [w for w in ws if 0.29 <= w["x"] / width < 0.40 and len(w["text"]) >= 2
                  and CODE.match(w["text"]) and not w["text"].isdigit()]
        if inside:                           # 2026 prints the totals' numbers in this band too
            codes.add(inside[0]["text"])     # a group's code, not 'NO' of 'NO AGRUPADOS'
    codes.discard("NO")
    xs = sorted(w["x"] / width for ws in lines[first:res_at] for w in ws if w["text"] in codes)
    groups, cur = [], []
    for x in xs:
        if cur and x - cur[-1] > 0.1:
            groups.append(cur)
            cur = []
        cur.append(x)
    if cur:
        groups.append(cur)
    groups = [g for g in groups if len(g) >= 5]
    if len(groups) != 3:
        return COLUMN_STARTS
    return (0.0,) + tuple(g[len(g) // 2] - 0.015 for g in groups[1:])


def _near(a, b):
    """True when a and b differ by one letter swapped, added or dropped."""
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) == 1
    short, long_ = sorted((a, b), key=len)
    return any(long_[:i] + long_[i + 1:] == short for i in range(len(long_)))


def _mend_bancadas(cells):
    """A bancada code read once or twice on a page and one letter from a code
    read at least five times as often ('GPEP' twice beside 52 'GPFP') is
    that code. A bancada is
    never a guard: the positions add up or not whatever it says."""
    counts = {}
    for c in cells:
        if c.get("bancada"):
            counts[c["bancada"]] = counts.get(c["bancada"], 0) + 1
    for c in cells:
        b = c.get("bancada")
        if b and counts.get(b, 0) <= 2:
            near = [k for k, n in counts.items() if n >= 5 * counts[b] and _near(b, k)]
            if len(near) == 1:
                c["bancada"] = near[0]


def tally(rec):
    """Positions counted as the totals count them: the presiding member
    ('***', PRES) is in SinRes."""
    out = {}
    for c in rec["cells"]:
        if c["position"]:
            k = "SR" if c["position"] == "PRES" else c["position"]
            out[k] = out.get(k, 0) + 1
    return out


def _apart(rec):
    """The record less its presiding member, or None unless it names exactly
    one. The 2006-2016 forms' totals leave them out ('no se considera al
    Congresista que ejerce la Presidencia'); the later ones count them in
    SinRes."""
    cells = [c for c in rec["cells"] if c["position"] != "PRES"]
    return dict(rec, cells=cells, less_chair=True) if len(cells) == len(rec["cells"]) - 1 else None


def infer_one(rec):
    """(index, position) of the one cell a vote leaves unread when the totals
    prove it, else None (10 December 2026). Chris's rulings: a vote one name
    short of the Clerk's count is trusted with that member's position flagged,
    and "positions proven from attendance + totals are scored, flagged; merely
    probable ones are not scored" (the Dominican actas, 19 November). Proven
    here means all of: a vote, exactly one unread cell (a named member under
    the seal, usually the last of the list), every printed total read, the
    cells numbering their sum, and the read positions short of the totals by
    exactly one in exactly one category and matching in every other. Two
    unread cells, a lost total or any other difference: None."""
    if rec.get("kind") != "vote" or not rec.get("cells") or not rec.get("totals"):
        return None
    unread = [i for i, c in enumerate(rec["cells"]) if not c["position"]]
    if len(unread) != 1 or not rec["cells"][unread[0]].get("name_raw") \
            or "," not in rec["cells"][unread[0]]["name_raw"]:
        return None
    if rec.get("apart") and not any(c["position"] == "PRES" for c in rec["cells"]):
        # 2006-2016: one member presides, never in the totals. All others read
        # and adding up, with nobody read as presiding: the unread one is.
        rest = [c for i, c in enumerate(rec["cells"]) if i != unread[0]]
        if _matches(dict(rec, cells=rest, less_chair=True)):
            return unread[0], "PRES"
    printed = rec["totals"]
    if any(printed.get(code) is None for code in TOTALS):
        # A blank total is a proven 0 when the others already count every
        # member (the 2016-2021 form prints no personal leave); otherwise lost.
        printed = _blanks_proven(rec)
        if printed is None:
            return None
    want = sum(printed[code] for code in TOTALS)
    if len(rec["cells"]) == want:
        t = tally(rec)
    elif len(rec["cells"]) == want + 1 and _apart(rec):
        t = tally(_apart(rec))      # the totals leave the presiding member out
    else:
        return None
    if any(k not in TOTALS for k in t):
        return None
    short = [code for code in TOTALS if printed[code] - t.get(code, 0) != 0]
    if len(short) != 1 or printed[short[0]] - t.get(short[0], 0) != 1:
        return None
    return unread[0], short[0]


def _blanks_proven(rec):
    """The totals with each unread one as 0, when the read ones already number
    the members (less the one presiding, on the forms that leave them out);
    else None."""
    printed = {code: rec["totals"].get(code) for code in TOTALS}
    known = sum(v for v in printed.values() if v is not None)
    n = len(rec["cells"])
    if known == n or (known == n - 1 and rec.get("apart") and _apart(rec)):
        return {code: v or 0 for code, v in printed.items()}
    return None


def combine(recs):
    """Several readings of one vote page as one record (11 December 2026): the
    fullest reading's cells, each with the position most readings gave that
    name, and each total as most readings gave it; the fullest reading's own
    where they tie. Only ever a candidate: adds_up and infer_one decide."""
    base = max(recs, key=lambda r: (len(r["cells"]), -r["unread"]))

    def most(values, own):
        values = [v for v in values if v is not None]
        if not values:
            return own
        n = max(values.count(v) for v in values)
        return own if own is not None and values.count(own) == n else \
            next(v for v in values if values.count(v) == n)
    said = {}
    for r in recs:
        for c in r["cells"]:
            if c.get("name_raw") and c.get("position"):
                said.setdefault(fold(c["name_raw"]).upper(), []).append(c["position"])
    cells = [dict(c, position=most(said.get(fold(c.get("name_raw") or "").upper(), []), c["position"]))
             for c in base["cells"]]
    codes = [k for r in recs for k in r["totals"]]
    totals = {k: most([r["totals"].get(k) for r in recs], base["totals"].get(k))
              for k in dict.fromkeys(codes)}
    return dict(base, cells=cells, totals=totals,
                record=base["record"] or next((r["record"] for r in recs if r["record"]), None),
                date=base["date"] or next((r["date"] for r in recs if r["date"]), None),
                time=base["time"] or next((r["time"] for r in recs if r["time"]), None),
                unread=sum(1 for c in cells if not c["position"] or not c["name_raw"]))


def adds_up(rec):
    """True when every cell was read and each category's count equals the
    printed total. A total that cannot be read passes only when no cell has
    that position; the cells must also number the sum of the totals read."""
    if rec["unread"] or not rec["cells"] or not rec["totals"]:
        return False
    apart = _apart(rec)
    if apart and (rec.get("apart") or "" < (rec.get("date") or "") < OWN_ROW_UNTIL):
        # This form's totals never count the member presiding. Counted as a
        # 'SinRes' they hid a real one read as 'SI': 77 for a printed 76, and
        # the 6 'SinRes' printed (10 November 2011, 10:44; 15 December 2026).
        return _matches(apart)
    return _matches(rec) or (apart is not None and _matches(apart))


def _matches(rec):
    """Every category's cells against its printed total. With every member's
    cell read (SIZES), a total that is blank or a stray digit ('Bancada 2')
    for a category no cell is in proves nothing is missing: whoever it counted
    would be one too many in a category that agrees (13 December 2026)."""
    t = tally(rec)
    order = TOTALS if rec["kind"] == "vote" else ATTENDANCE_TOTALS
    printed = {code: rec["totals"].get(code) for code in order}
    n = len(rec["cells"])
    whole = n + bool(rec.get("less_chair")) in SIZES
    if any(k not in order for k in t) or sum(t.values()) != n:
        return False
    blank = [code for code in order if printed[code] is None and not t.get(code)]
    if whole:
        printed = {code: 0 if v is None and not t.get(code) else v for code, v in printed.items()}
    unknown = [code for code in order if printed[code] is None]
    wrong = [code for code in order if printed[code] is not None and t.get(code, 0) != printed[code]]
    if whole and not unknown and wrong and not any(t.get(code) for code in wrong):
        return True
    if wrong:
        # One total misread ('16' for a 93) is checked by the member count
        # instead, like a lost one; a second disagreement is never trusted.
        # The count is the Congress's size (130 since July 2011, 120 before),
        # or the total is one out: 11 December 2026, for until then a column
        # of cells lost from the biggest total passed.
        # Nor beside a blank total: 84 SI for a printed 83 may be the one
        # member the blank counted.
        return len(wrong) == 1 and not unknown and not blank and \
            (whole or abs(t.get(wrong[0], 0) - printed[wrong[0]]) <= 1)
    if not unknown:
        return n == sum(printed.values())
    # Up to two totals the scan lost ('>' for a 3): what the member count
    # leaves, so every member must have been read (13 December 2026: a cell
    # lost from the very column whose total was lost used to pass).
    return len(unknown) <= 2 and whole
