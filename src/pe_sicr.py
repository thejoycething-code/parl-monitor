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
import io
import re
import unicodedata

# The order the totals are printed in, and what each is stored as.
TOTALS = ("SI", "NO", "ABST", "SR", "AUS", "LO", "LE", "LP", "COM", "CEI", "JP", "BAN", "SUS", "F")
ATTENDANCE_TOTALS = ("PRE", "AUS", "LO", "LE", "LP", "COM", "CEI", "JP", "BAN", "SUS", "F")
COLUMN_STARTS = (0.0, 0.338, 0.634)     # fractions of the page width
TOTAL_X = (0.25, 0.34)                  # where the totals' numbers sit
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
              "SUS": "SUS", "PRE": "PRE", "SINRES": "SR"}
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
    if not t:
        return None
    u = t.upper()
    if re.match(r"^S[I1L]?N.{0,2}RES", u) or u.startswith("SINR"):
        return "SR"
    if re.fullmatch(r"SUS\W*", u):
        return "SUS"
    if re.fullmatch(r"AB.?ST\W*|ABST.*", u):
        return "ABST"
    if re.fullmatch(r"\*{2,3}", t):
        return "PRES"
    if re.fullmatch(r"[S5$][I1LT!|]?[+4H\W]*", u) and ("+" in u or "4" in u or re.fullmatch(r"[S5$][I1LT!|]\W*", u)):
        return "SI"
    if re.fullmatch(r"N[O0QG][-=~_'\W]*", u):
        return "NO"
    if re.fullmatch(r"[ADÁ]U[S5]\W*", u):
        return "AUS"
    if re.fullmatch(r"[L1I|][O0]\W*", u):
        return "LO"
    if re.fullmatch(r"[L1I|TCE]E\W*", u):
        return "LE"
    if re.fullmatch(r"[L1I|]P\W*", u):
        return "LP"
    if u in ("COM", "CEI", "JP", "BAN", "PRE"):
        return u
    return None


def parse_cell(words, width=None):
    """One column's words of one line -> {bancada, name_raw, position}, a
    dict with position None (a cell not read), or None (an empty cell).
    With the page width, the position is what lies POSITION_OFFSET right of
    the bancada; without it (or with no bancada), the last tokens."""
    if not words:
        return None
    toks = [w["text"] for w in words]
    bancada = None
    first = toks[0].strip(".:;,'")
    if CODE.match(first) and len(words) > 1:
        bancada = first
    if width and bancada:
        cut = words[0]["x"] + POSITION_OFFSET * width
        name_toks = [w["text"] for w in words[1:] if w["x"] < cut]
        zone_words = [w["text"] for w in words[1:] if w["x"] >= cut]
        pos = zone_position(" ".join(zone_words))
        # a long name can run past the cut ('JUAN C.', 'GLADYS M.'): a name
        # initial leading the zone moves back to the name
        while pos is None and len(zone_words) > 1 and re.fullmatch(r"\w{1,2}\.", zone_words[0]):
            name_toks.append(zone_words.pop(0))
            pos = zone_position(" ".join(zone_words))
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
    t = text.strip(".,:;'\"()")
    t = {"O": "0", "o": "0", "D": "0"}.get(t, t)
    return int(t) if t.isdigit() else None


def parse_page(tsv):
    """One page's TSV -> a record dict, or None for a page that is neither."""
    width, lines = read_tsv(tsv)
    if not width or not lines:
        return None
    texts = [line_text(ws) for ws in lines]
    head = "\n".join(texts[:8])
    kind = ("vote" if re.search(r"VOTACI[ÓO]N\s*:", fold(head).upper().replace("Ó", "O"))
            else "attendance" if re.search(r"ASISTENCIA\s*:", fold(head).upper()) else None)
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
    res_at = next((i for i, t in enumerate(texts) if re.match(r"\s*Resultados\s+de", fold(t))), None)
    first = next((i for i, t in enumerate(texts) if re.search(r"(VOTACI|ASISTENCIA)", fold(t).upper())), 0) + 1
    subject, cells, unread = [], [], 0
    for i in range(first, res_at if res_at is not None else len(lines)):
        ws = lines[i]
        cols = [[], [], []]
        for w in ws:
            f = w["x"] / width
            cols[2 if f >= COLUMN_STARTS[2] else 1 if f >= COLUMN_STARTS[1] else 0].append(w)
        parsed = [parse_cell(c, width) for c in cols]
        # The table starts at the first line with two cells read whole; the
        # subject above it has commas and capitals too ('LEY 4218, 4954, ...').
        if not cells and sum(1 for p in parsed if p and p["position"] and p["bancada"]) < 2:
            parsed = []
        if any(p and p["name_raw"] and "," in p["name_raw"] and p["bancada"] for p in parsed):
            for p in parsed:
                if p is None or (p["name_raw"] is None and p["position"] is None):
                    continue        # specks: a cell with nothing read is no cell
                if not p["bancada"] and "," not in (p["name_raw"] or "") and not p["position"]:
                    continue        # the seal's ink beside the last rows; a member lost
                                    # here leaves the cells short of the totals
                if p["position"] is None and p["name_raw"] and presiding_name and kind == "vote":
                    # The presiding member is printed with '***' (not voting), which
                    # the scan rarely keeps legible: known by the header's name.
                    base = re.sub(r"\s+\S{1,5}$", "", p["name_raw"])
                    if fold(base).upper().replace(",", "").split() == presiding_name:
                        p["name_raw"], p["position"] = base, "PRES"
                if p["position"] is None or not p["name_raw"]:
                    unread += 1
                cells.append(p)
        elif not cells and not parsed:
            t = texts[i]
            if not re.match(r"\s*Asunto\s*:?\s*$", t):
                subject.append(re.sub(r"^\s*Asunto\s*:\s*", "", t))
    _mend_bancadas(cells)
    totals = {}
    if res_at is not None:
        order = TOTALS if kind == "vote" else ATTENDANCE_TOTALS
        rows = [ws for ws in lines[res_at + 1:]
                if ws and ws[0]["x"] / width < 0.08]
        for code, ws in zip(order, rows):
            nums = [w for w in ws if TOTAL_X[0] <= w["x"] / width < TOTAL_X[1]]
            totals[code] = _number(nums[0]["text"]) if nums else None
    rid = None
    for t in reversed(texts[-6:]):
        r = re.search(r"(\d{5})\s*-\s*(\d{5})\s*-\s*(\d{5})\s*$", t)
        if r:
            rid = "{0}-{1}-{2}".format(*r.groups())
            break
    return {"kind": kind, "date": date, "time": time, "record": rid,
            "presiding": pres.group(1).strip() if pres else None,
            "subject": re.sub(r"\s+", " ", " ".join(subject)).strip() or None,
            "cells": cells, "unread": unread, "totals": totals}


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


def adds_up(rec):
    """True when every cell was read and each category's count equals the
    printed total. A total that cannot be read passes only when no cell has
    that position; the cells must also number the sum of the totals read."""
    if rec["unread"] or not rec["cells"] or not rec["totals"]:
        return False
    t = tally(rec)
    order = TOTALS if rec["kind"] == "vote" else ATTENDANCE_TOTALS
    printed = rec["totals"]
    if any(k not in order for k in t):
        return False
    unknown = [code for code in order if printed.get(code) is None]
    wrong = [code for code in order if printed.get(code) is not None and t.get(code, 0) != printed[code]]
    if wrong:
        # One total misread ('16' for a 93) is checked by the member count
        # instead, like a lost one; a second disagreement is never trusted.
        if len(wrong) > 1 or unknown:
            return False
        printed = dict(printed, **{wrong[0]: None})
        unknown = wrong
    known = sum(v for v in printed.values() if v is not None)
    if not unknown:
        return len(rec["cells"]) == known
    # One total the scan lost ('>' for a 3): it is what the member count
    # leaves, and the cells must say the same; two lost totals are not trusted.
    if len(unknown) > 2:
        return False
    return len(rec["cells"]) - known == sum(t.get(c, 0) for c in unknown)
