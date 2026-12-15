"""Peru's nominal vote sheets of the virtual sessions, April 2020 to February
2021 (tools/pe_sicr_votes.py; 11 December 2026).

THE SHEETS. While the Congress sat by video its electronic board was not
used: the Relatoría typed each vote as a ruled table ('SESIÓN VIRTUAL DEL
PLENO ... VOTACIÓN NOMINAL'), two halves of N.º, group, CONGRESISTA
(surnames only), SI, NO, ABST. (May 2020: A FAVOR, EN CONTRA, ABSTENCIONES),
a tick in one of the three, or AUS, LO, LE, LP written across all three; the
totals in the column heads and in 'RESULTADO DE LA VOTACIÓN' below (SI, NO,
ABSTENCIONES, AUSENTES, LICENCIAS), and the hour under it. The member in the
chair has no mark. Signed scans with no text layer, some on their side.

READING. Tesseract cannot read ruled tables with ticks, so the rules are
found in the pixels (numpy): the cells' edges are known exactly, a tick is
the one of a row's three cells with ink in it, and a row whose three cells
are one (no rule between them) holds a word. The names, groups, words and
totals are read by Tesseract from the columns with the rules taken out.

THE GUARD is src/pe_sicr.py's: the record is a parse_page record, and its
positions count only when every total printed agrees. LICENCIAS is one total
for the three kinds of leave. A sheet whose marks do not add up keeps its
totals only.
"""

from __future__ import annotations

import os
import re
import shutil
import struct
import subprocess
import tempfile

from src import ocr, pe_sicr

DARK = 170              # a pixel darker than this is ink
MONTHS = {m: i for i, m in enumerate(
    ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "setiembre",
     "octubre", "noviembre", "diciembre"), 1)}
MONTHS["septiembre"] = 9
LIKE = 0.75             # a word is another again: typed, then scanned
LEAVES = ("LO", "LE", "LP", "L25A")      # L25A: unpaid, a bare 'L' in February 2026


def is_nominal(tsv):
    """True when a page's text names the nominal form's vote."""
    _, lines = pe_sicr.read_tsv(tsv or "")
    head = pe_sicr.fold("\n".join(pe_sicr.line_text(ws) for ws in lines[:8])).upper()
    return bool(re.search(r"VOTACI.N\s+NOMINAL", head))


# --- pixels --------------------------------------------------------------------------

def pixels(data, name="page.jpg"):
    """The image as a 2-D array of grey values, through macOS sips (the Mini's
    venv has numpy and no Pillow); None without either."""
    try:
        import numpy as np
    except ImportError:
        return None
    sips = shutil.which("sips") or ("/usr/bin/sips" if os.path.exists("/usr/bin/sips") else None)
    if not sips:
        return None
    suffix = os.path.splitext(name or "")[1] or ".jpg"
    with tempfile.TemporaryDirectory(dir=os.path.realpath(tempfile.gettempdir())) as d:
        src, out = os.path.join(d, "in" + suffix), os.path.join(d, "out.bmp")
        with open(src, "wb") as fh:
            fh.write(data)
        try:
            subprocess.run([sips, "-s", "format", "bmp", src, "--out", out], capture_output=True,
                           timeout=120)
            with open(out, "rb") as fh:
                raw = fh.read()
        except (OSError, subprocess.SubprocessError):
            return None
    return bmp_grey(np, raw)


def bmp_grey(np, raw):
    if raw[:2] != b"BM":
        return None
    start, size = struct.unpack("<I", raw[10:14])[0], struct.unpack("<I", raw[14:18])[0]
    w, h = struct.unpack("<ii", raw[18:26])
    bpp = struct.unpack("<H", raw[28:30])[0]
    stride = (w * bpp + 31) // 32 * 4
    rows = np.frombuffer(raw, np.uint8, stride * abs(h), start).reshape(abs(h), stride)
    if bpp in (24, 32):
        px = rows[:, :w * bpp // 8].reshape(abs(h), w, bpp // 8)[:, :, :3].mean(axis=2)
    elif bpp in (1, 8):
        n = (start - 14 - size) // 4
        pal = np.frombuffer(raw, np.uint8, n * 4, 14 + size).reshape(n, 4)[:, :3].mean(axis=1)
        idx = np.unpackbits(rows, axis=1)[:, :w] if bpp == 1 else rows[:, :w]
        px = pal[idx]
    else:
        return None
    return px[::-1] if h > 0 else px


def pgm(np, dark):
    """The ink as a PGM, for Tesseract."""
    return b"P5\n%d %d\n255\n" % (dark.shape[1], dark.shape[0]) + \
        np.where(dark, 0, 255).astype(np.uint8).tobytes()


def long_runs(np, dark, n):
    """The ink in horizontal runs of n pixels or more."""
    d = np.concatenate([np.zeros((dark.shape[0], 1), np.int8), dark.astype(np.int8),
                        np.zeros((dark.shape[0], 1), np.int8)], axis=1)
    diff = np.diff(d, axis=1)
    out = np.zeros((dark.shape[0], dark.shape[1] + 1), np.int32)
    ys, a = np.nonzero(diff == 1)
    _, b = np.nonzero(diff == -1)
    keep = b - a >= n
    np.add.at(out, (ys[keep], a[keep]), 1)
    np.add.at(out, (ys[keep], b[keep]), -1)
    return out.cumsum(axis=1)[:, :-1] > 0


def widened(np, dark, n, axis):
    out = dark.copy()
    for k in range(1, n + 1):
        out |= np.roll(dark, k, axis) | np.roll(dark, -k, axis)
    return out


def groups(np, flags, join):
    """[(first, last)] of the runs of True, runs within `join` made one."""
    out = []
    for i in np.nonzero(flags)[0]:
        if out and i - out[-1][1] <= join:
            out[-1][1] = int(i)
        else:
            out.append([int(i), int(i)])
    return [tuple(g) for g in out]


def grid(np, dark):
    """(the 13 vertical rules' x, [(top, bottom)] rows of the left half, of the
    right half, top of the table), or None."""
    h, w = dark.shape
    u = w / 2480.0
    up = widened(np, dark, max(2, int(3 * u)), 1).T       # columns as rows
    tall = long_runs(np, up, int(0.4 * h))
    ys = np.nonzero(tall.any(axis=0))[0]
    if not len(ys):
        return None
    top, bottom = int(ys[0]), int(ys[-1])
    rules = long_runs(np, up[:, top:bottom], int(0.05 * h)).any(axis=1)
    xs = [(a + b) // 2 for a, b in groups(np, rules, int(10 * u))]
    if len(xs) not in (7, 13):
        # A pen's stroke in the margin runs long too; a rule runs down the table.
        near = int(5 * u)
        xs = [x for x in xs if up[max(0, x - near):x + near, top:bottom].any(axis=0).mean() > 0.5]
    if len(xs) not in (7, 13):
        return None
    halves = []
    for k in (2, 8)[:len(xs) // 6]:         # 7: one half alone, the other on the next page
        pad = int(14 * u)
        strip = widened(np, dark[top:bottom + int(8 * u), xs[k] + pad:xs[k + 1] - pad],
                        max(1, int(2 * u)), 0)
        marks = groups(np, strip.mean(axis=1) > 0.8, int(14 * u))
        if len(marks) < 20:
            return None
        # A mark thicker than a rule is the head's grey, whose last line is the
        # first member's top (May 2020).
        marks = [((a + b) // 2,) * 2 if b - a < 20 * u else (a, b) for a, b in marks]
        gaps = sorted(b[0] - a[1] for a, b in zip(marks, marks[1:]))
        mid = gaps[len(gaps) // 2]
        first = max((i + 1 for i, (a, b) in enumerate(zip(marks, marks[1:])) if b[0] - a[1] > 1.5 * mid),
                    default=0)
        rows, prev = [], None
        for a, b in marks[first:]:
            if prev is not None and a - prev > 0.6 * mid:
                rows.append((top + prev, top + a))
            prev = b
        shade = [strip[a - top + int(5 * u):b - top - int(5 * u)].mean() for a, b in rows]
        usual = sorted(shade)[len(shade) // 2] if shade else 0
        while len(rows) > 20 and (rows[0][1] - rows[0][0] > 1.12 * mid or shade[0] > 2 * usual + 0.05):
            rows.pop(0)                     # lines read in the head's grey
            shade.pop(0)
        halves.append(rows)
    return xs, halves[0], halves[1] if len(halves) > 1 else [], top


def tilt(np, dark):
    """How far the sheet's rules fall for each pixel to the right: the slope
    that lines the ink up best in rows."""
    h, w = dark.shape
    n = 48
    edge = [w * i // n for i in range(n + 1)]
    sums = np.stack([dark[:, a:b].sum(axis=1) for a, b in zip(edge, edge[1:])]).astype(np.float64)

    def sharp(k):
        total = np.zeros(h)
        for i in range(n):
            total += np.roll(sums[i], -int(round(k * ((edge[i] + edge[i + 1]) / 2.0 - w / 2.0))))
        return float((total ** 2).sum())
    return max((k / 4000.0 for k in range(-100, 101)), key=sharp)


def straightened(np, dark, k):
    """The ink turned back by the tilt k (two shears: a degree or so at most)."""
    h, w = dark.shape
    out = np.empty_like(dark)
    for x in range(w):
        out[:, x] = np.roll(dark[:, x], -int(round(k * (x - w / 2.0))))
    for y in range(h):
        out[y] = np.roll(out[y], int(round(k * (y - h / 2.0))))
    return out


def erased(np, dark):
    """The ink less the rules."""
    h, w = dark.shape
    u = w / 2480.0
    flat = long_runs(np, dark, int(110 * u))
    tall = long_runs(np, dark.T, int(46 * u)).T
    gone = widened(np, flat, max(1, int(2 * u)), 0) | widened(np, tall, max(1, int(2 * u)), 1)
    return dark & ~gone


# --- the sheet -----------------------------------------------------------------------

def _words(np, ink, psm=6):
    """Tesseract's words, boxes in the crop's own pixels."""
    k = 1
    while ink.shape[1] * k < 700:
        k += 1
    big = np.repeat(np.repeat(ink, k, 0), k, 1) if k > 1 else ink
    _, lines = pe_sicr.read_tsv(ocr.image_tsv(pgm(np, big), "crop.pgm", "spa", psm=psm) or "")
    return [[dict(w, x=w["x"] / k, y=w["y"] / k) for w in ws] for ws in lines]


def _column(np, ink, rows, x0, x1):
    """The text of each row's cell between x0 and x1, the column read whole."""
    if not rows:
        return []
    top, bottom = rows[0][0], rows[-1][1]
    out = [[] for _ in rows]
    for ws in _words(np, ink[top:bottom, x0:x1]):
        for w in ws:
            y = top + w["y"] + w.get("h", 0) / 2.0
            for i, (a, b) in enumerate(rows):
                if a <= y < b:
                    out[i].append(w)
                    break
    return [" ".join(w["text"] for w in sorted(ws, key=lambda w: w["x"])) for ws in out]


def results_box(np, dark, ink, foot, right):
    """The results' table under the sheet, cell by cell, as lines of words
    ('EN CONTRA', '0'): read whole, Tesseract passes over a digit that stands
    alone (May 2020)."""
    u = dark.shape[1] / 2480.0
    part = dark[foot + int(20 * u):foot + int(700 * u), :right]
    flat = long_runs(np, widened(np, part, max(1, int(2 * u)), 0), int(300 * u)).any(axis=1)
    ys = [(a + b) // 2 for a, b in groups(np, flat, int(8 * u))]
    rows = [(a, b) for a, b in zip(ys, ys[1:]) if 20 * u < b - a < 60 * u]
    if not 4 <= len(rows) <= 8:
        return []
    rows = rows[-5:] if len(rows) > 4 else rows[-3:]    # 7 May 2020 prints the three votes only
    body = widened(np, part[rows[0][0]:rows[-1][1]], max(1, int(2 * u)), 1)
    xs = [(a + b) // 2 for a, b in groups(np, body.mean(axis=0) > 0.8, int(10 * u))]
    if len(xs) != 3:
        return []
    off = foot + int(20 * u)
    out = []
    for a, b in rows:
        line = []
        for x0, x1 in zip(xs, xs[1:]):
            c = ink[off + a + int(5 * u):off + b - int(4 * u), x0 + int(6 * u):x1 - int(6 * u)]
            edge = int(30 * u)                  # room round it: Tesseract wants a margin
            c = np.pad(c, ((edge, edge), (edge, edge)))
            words = []
            for psm in (7, 10):
                words = words or [w for ws in _words(np, c, psm) for w in ws]
            if x0 == xs[1]:                     # the number's cell: its letters are digits
                words = [dict(w, text=w["text"].upper().translate(str.maketrans("AOQIL|", "400111")))
                         for w in words]
            line += words
        out.append(line)
    return out


def leave_of(text):
    t = re.sub(r"[^A-Z01]", "", pe_sicr.fold(text or "").upper()).replace("0", "O")
    t = "LO" if t == "1O" else t.replace("1", "")
    if t in ("AUS", "AUSENTE") or re.match(r"^A[UV]S?$|^.US$|^AU.$|^A[A-Z]{0,2}S$", t):
        return "AUS"
    if t in ("LO", "LE", "LP", "SUS"):
        return t
    return None


def _tight(np, ink, u):
    """The word in a cell, cut close and read again with room round it."""
    ys, xs = np.nonzero(ink)
    if not len(xs):
        return ""
    edge = int(30 * u)
    box = np.pad(ink[ys.min():ys.max() + 1, xs.min():xs.max() + 1], edge)
    return " ".join(w["text"] for ws in _words(np, box, 7) for w in ws)


def _by_likeness(np, ink, drawn, u):
    """Give a word that was not read the code of the page's words it matches
    (pe_shapes.tell: clearly, and no other as well)."""
    from src import pe_shapes                   # which reads its pixels here
    def box(y, x, slack):
        h, w = int(13 * u) + (int(5 * u) if slack else 0), int(34 * u) + (int(8 * u) if slack else 0)
        return ink[y - h:y + h, x - w:x + w].astype(np.float64)
    examples = {}
    for c, y, x in drawn:
        if c["position"]:
            examples.setdefault(c["position"], []).append(box(y, x, False))
    examples = {k: v for k, v in examples.items() if len(v) > 1}
    if len(examples) > 1:
        for c, y, x in drawn:
            if not c["position"]:
                c["position"] = pe_shapes.tell(np, examples, box(y, x, True), LIKE)


def lone_l(np, ink, u):
    """True when a cell's only ink is one narrow 'L': a stem, a foot, and
    nothing beside the stem above it."""
    ys, xs = np.nonzero(ink)
    if not len(xs):
        return False
    box = ink[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = box.shape
    if not (14 * u <= h <= 30 * u and 6 * u <= w <= 18 * u):
        return False
    stem = max(1, int(round(w * 0.45)))
    return bool(box[:, :stem].any(axis=1).mean() > 0.9 and box[int(h * 0.8):, stem:].any(axis=0).mean() > 0.7
                and box[:int(h * 0.7), int(w * 0.6):].mean() < 0.05)


def clean_name(text):
    t = re.sub(r"[^A-Za-zÁÉÍÓÚÑÜáéíóúñü' -]", " ", text or "")
    return " ".join(w for w in t.split() if len(w) > 1 or w == "Y").strip(" -").upper()


def parse(data, name="page.jpg"):
    """A nominal sheet's record as pe_sicr.parse_page gives one, or None."""
    try:
        import numpy as np
    except ImportError:
        return None
    grey = pixels(data, name)
    if grey is None:
        return None
    dark = grey < DARK
    if dark.shape[1] < 1900:                    # 200 dpi: as 400, for the rules and Tesseract
        dark = np.repeat(np.repeat(dark, 2, 0), 2, 1)
    rec = read_sheet(np, dark)
    if rec and rec.get("kind") == "half":
        k = tilt(np, dark)
        again = read_sheet(np, straightened(np, dark, k)) if abs(k) >= 0.001 else None

        def read(half):
            return len(half["cells"]), sum(1 for c in half["cells"] if c["position"] and c["name_raw"])
        return again if again and again.get("kind") == "half" and read(again) > read(rec) else rec
    if rec is None or not pe_sicr.adds_up(rec):
        # A sheet scanned crooked loses rows, its rules drifting out of line
        # (2 December 2020: half a degree, 97 of 130 members read).
        k = tilt(np, dark)
        again = read_sheet(np, straightened(np, dark, k)) if abs(k) >= 0.001 else None
        if again and (rec is None or pe_sicr.adds_up(again) or len(again["cells"]) > len(rec["cells"])):
            return again
    return rec


def read_sheet(np, dark):
    """The record of one sheet's ink, or None."""
    got = grid(np, dark)
    if got is None:
        return None
    xs, left, right, top = got
    u = dark.shape[1] / 2480.0
    ink = erased(np, dark)
    cells, pad = [], int(9 * u)
    # May 2020: the group stands before the number, and the results' box is
    # wider than the names' column.
    group_first = xs[1] - xs[0] > xs[2] - xs[1]
    # February 2026: 'Leyenda: ... L (licencia sin goce de haber)' under the table.
    under = max(rows[-1][1] for rows in (left, right) if rows) if left or right else 0
    unpaid = bool(under) and any(re.search(r"GOCE|HABER", pe_sicr.fold(pe_sicr.line_text(ws)).upper())
                                 for ws in _words(np, ink[under:under + int(60 * u)]))
    drawn = []                                  # (cell, its word's box), for the ones not read
    for rows, k in ((left, 0), (right, 6)) if right else ((left, 0),):
        names = _column(np, ink, rows, xs[k + 2] + int(3 * u), xs[k + 3] - pad)
        g = k if group_first else k + 1
        bloc = _column(np, ink, rows, xs[g] + pad, xs[g + 1] - pad)
        words = None
        for i, (a, b) in enumerate(rows):
            y0, y1 = a + int(7 * u), b - int(5 * u)
            rule = dark[y0:y1, xs[k + 4] - pad:xs[k + 4] + pad]
            pos = None
            if widened(np, rule, 2, 1).max(axis=1).mean() < 0.7 or \
                    widened(np, rule, 2, 1).mean(axis=0).max() < 0.7:
                if words is None:
                    words = _column(np, ink, rows, xs[k + 3] + pad, xs[k + 6] - pad)
                pos = leave_of(words[i])
                if pos is None:                 # the one word by itself
                    crop = ink[y0 - int(3 * u):y1, xs[k + 3] + pad:xs[k + 6] - pad]
                    pos = leave_of(" ".join(w["text"] for ws in _words(np, crop, 7) for w in ws))
                if pos is None and unpaid:
                    crop = ink[y0:y1, xs[k + 3] + pad:xs[k + 6] - pad]
                    pos = "L25A" if lone_l(np, crop, u) else leave_of(_tight(np, crop, u))
                blank = False
            else:
                got = [int(ink[y0:y1, xs[k + j] + pad:xs[k + j + 1] - pad].sum()) for j in (3, 4, 5)]
                blank = max(got) < 18 * u * u
                # A tick stands 16 pixels high inside its cell; a pen's stroke
                # across the cells is as tall as the row (16 May 2020): with
                # ink in two columns, the one it runs down says nothing.
                for j in (0, 1, 2) if sorted(got)[1] >= 18 * u * u else ():
                    tall = np.nonzero(ink[a:b, xs[k + 3 + j] + pad:xs[k + 4 + j] - pad].any(axis=1))[0]
                    if len(tall) and tall[-1] - tall[0] > 22 * u:
                        got[j] = 0
                best = max(got)
                if best >= 18 * u * u and sorted(got)[1] < 0.5 * best:
                    pos = ("SI", "NO", "ABST")[got.index(best)]
            cells.append({"bancada": clean_name(bloc[i]).replace(" ", "") or None,
                          "name_raw": clean_name(names[i]) or None, "position": pos, "blank": blank})
            if unpaid and not blank and pos not in ("SI", "NO", "ABST"):
                drawn.append((cells[-1], (a + b) // 2, (xs[k + 3] + xs[k + 6]) // 2))
    _by_likeness(np, ink, drawn, u)
    heads = [" ".join(w["text"] for ws in _words(np, ink[rows[0][0] - int(50 * u):rows[0][0] - int(3 * u),
                                                         xs[k + 3] + pad:xs[k + 6] - pad]) for w in ws)
             for rows, k in ((left, 0), (right, 6)) if rows]
    foot = max(rows[-1][1] for rows in (left, right) if rows) if left or right else dark.shape[0] // 2
    edge = xs[4] + pad if group_first else xs[3]
    above = _words(np, ink[:top + int(0.05 * dark.shape[0])])
    below = _words(np, ink[foot:, :edge], 4) + results_box(np, dark, ink, foot, edge + int(60 * u))
    if not right:
        return {"kind": "half", "cells": cells, "head": above, "foot": below, "heads": heads}
    return record(cells, above, below, heads)


def joined(first, second):
    """One vote's record from its two pages (7 May 2020: members 1 to 70, then
    71 to 130 and the results), or None when they are not such a pair: the
    results stand under the second only, and together they list the Congress."""
    def results(half):
        return any(re.search(r"RESULTADO", pe_sicr.fold(pe_sicr.line_text(ws)).upper()) for ws in half["foot"])
    if results(first) or not results(second) or \
            len(first["cells"]) + len(second["cells"]) not in pe_sicr.SIZES:
        return None
    return record(first["cells"] + second["cells"], first["head"], second["foot"],
                  first["heads"] + second["heads"],
                  three=not any(re.search(r"AUSENT|LICENC", pe_sicr.fold(pe_sicr.line_text(ws)).upper())
                                for ws in second["foot"]))


def record(cells, head, foot, heads=(), three=False):
    """The parse_page record from the cells and the words above and below."""
    up = [pe_sicr.line_text(ws) for ws in head]
    top = pe_sicr.fold("\n".join(up))
    m = re.search(r"(\d{1,2})\s+de\s+([a-z]+)\s+de[l]?\s+(20\d\d)", top, re.I)
    date = None
    if m and m.group(2).lower() in MONTHS:
        date = "{0}-{1:02d}-{2:02d}".format(m.group(3), MONTHS[m.group(2).lower()], int(m.group(1)))
    pres = re.search(r"President[ea]\s*:\s*([^\n]+)", "\n".join(up))
    subject, on, dated = [], False, False
    for t in up:
        if re.match(r"\W*ASUNTO", pe_sicr.fold(t).upper()):
            on, t = True, re.sub(r"^\W*ASUNTO\W*", "", t, flags=re.I)
        elif not on and re.search(r"PERIODO\s+DE\s+SES|SESI.N\s.*\sDE\s+20\d\d",
                                     pe_sicr.fold(t).upper()):
            dated, subject = True, []
        elif not on and dated:
            subject.append(t)       # 'ASUNTO:' stands beside the middle of three lines (May 2020)
        elif on and re.search(r"GRUPO|CONGRESISTA|ABST|PARLAMENTARIO", pe_sicr.fold(t).upper()):
            break
        if on:
            subject.append(t)
    totals, read = {}, {}
    texts = [pe_sicr.fold(pe_sicr.line_text(ws)).upper() for ws in foot]
    for i, t in enumerate(texts):
        # 'SI' alone in its small cell reads 'El]', '5l', '$|'; 'NO' reads 'HO':
        # they are the rows under the box's title (February 2026).
        t = re.sub(r"^HO(?=\W+\d)", "NO", t)
        if i and re.search(r"RESU", texts[i - 1]) and re.match(r"(NO|HO)\W", (texts + [""])[i + 1]):
            t = re.sub(r"^\S{1,3}(?=\s+\d{1,3}$)", "SI", t)
        hit = re.match(r"\W*(SI|A FAVOR|NO|EN CONTRA|ABSTENCIONES|AUSENTES|LICENCIAS)\W+([0-9OIL|]{1,3})\b", t)
        if hit:
            code = {"A FAVOR": "SI", "EN CONTRA": "NO", "ABSTENCIONES": "ABST", "AUSENTES": "AUS",
                    "LICENCIAS": "LIC"}.get(hit.group(1), hit.group(1))
            read.setdefault(code, []).append(int(re.sub(r"[IL|]", "1", hit.group(2).upper().replace("O", "0"))))
            totals.setdefault(code, read[code][0])
    # The three votes' totals stand in both halves' heads too: each is what most
    # of the three readings say, the foot's where they all differ.
    reads = [[int(x) for x in re.findall(r"\d{1,3}", h)] for h in heads]
    reads = [x for x in reads if len(x) == 3]
    for j, code in enumerate(("SI", "NO", "ABST")):
        said = [x[j] for x in reads] + (read.get(code) or [])
        top_two = [v for v in said if said.count(v) > 1]
        if top_two:
            totals[code] = top_two[0]
        elif said and code not in totals:
            totals[code] = said[0]
    tail = "\n".join(pe_sicr.line_text(ws) for ws in foot)
    if three:
        # No row for the absent or on leave: one marked so would not add up.
        totals.update(AUS=0, LIC=0)
    hour = re.search(r"\b(\d{1,2})[:.]?([0-5]\d)\s*h", tail)
    return settle({"kind": "vote", "date": date, "record": None,
                   "time": "{0:02d}:{1}".format(int(hour.group(1)), hour.group(2)) if hour else None,
                   "presiding": pres.group(1).strip() if pres else None,
                   "subject": re.sub(r"\s+", " ", " ".join(subject)).strip() or None,
                   "cells": cells, "unread": 0, "totals": totals, "apart": False, "nominal": True, "three": three})


def settle(rec):
    """The marks and totals in pe_sicr's terms. The member in the chair has no
    mark (PRES, counted in SR); the President of the Congress, when another
    chairs, may have none either, and is left out: the sheet says nothing of
    them."""
    cells = rec["cells"]
    chair = re.findall(r"\w+", pe_sicr.fold(rec["presiding"] or "").upper())
    blank = [c for c in cells if c.pop("blank", False)]
    def seated(c):
        words = [w for w in pe_sicr.fold(c["name_raw"] or "").upper().split() if len(w) > 3]
        return bool(words) and all(any(w == x or (x.endswith(w) or x.startswith(w)) and len(x) - len(w) < 3 for x in chair)
                                   for w in words)
    who = [c for c in blank if seated(c)]
    if len(blank) == 1 and not who and not chair:
        who = blank
    if len(who) == 1 and len(blank) <= 2:
        who[0]["position"] = "PRES"
        rec["cells"] = cells = [c for c in cells if c is who[0] or not any(c is b for b in blank)]
    elif 0 < len(blank) <= 3:
        # Members the sheet gives no mark (8 October 2020: the President, while
        # a vice-president chaired and voted) are left out only when the marks
        # there are make every printed number: a mark missed would be one short.
        marked = [c for c in cells if not any(c is b for b in blank)]
        n, said = pe_sicr.tally(dict(rec, cells=marked)), rec["totals"]
        if all(c["position"] and c["position"] != "PRES" for c in marked) \
                and all(said.get(k) == n.get(k, 0) for k in ("SI", "NO", "ABST", "AUS")) \
                and said.get("LIC") == sum(n.get(k, 0) for k in LEAVES):
            if len(who) == 1:
                who[0]["position"] = "PRES"
            rec["cells"] = cells = [c for c in cells if c["position"]]
    rec["unread"] = sum(1 for c in cells if not c["position"] or not c["name_raw"])
    t = rec["totals"]
    lic = t.pop("LIC", None)
    if t:
        n = pe_sicr.tally(rec)
        taken = {k: n.get(k, 0) for k in LEAVES}
        for code in pe_sicr.TOTALS:
            t.setdefault(code, None if code in ("SI", "NO", "ABST", "AUS") else 0)
        t["SR"] = n.get("SR", 0)
        t.update(taken)
        if lic is None:
            t["LO"] = None              # a lost total: only one may be
        elif sum(taken.values()) != lic:
            rec["unread"] += 1          # never trusted
    return rec
