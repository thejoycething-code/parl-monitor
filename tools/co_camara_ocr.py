"""Colombia: the Cámara's plenary roll calls since September 2024, read by OCR
from the vote registers the Gaceta del Congreso prints in each Cámara acta.

WHY OCR (13 November 2026). The Cámara publishes no per-member votes for
the 2022-2026 Congress anywhere we can read (docs/colombia-scope.md). Its
plenary actas, printed in the Gaceta del Congreso months later, carry the
electronic register of every named vote ("Nombre de la votación ... Inicio
de la votación ... Resultados de la Votación"), but as a scanned 1-bit
picture with no text layer. Tesseract (spa) on the Mac Mini reads it,
unevenly: a clean sheet gives nearly every row; a sheet with shaded rows
gives a third of them. Measured on Gacetas 366, 464 and 738 of 2026.

THE RULE: NOTHING IS GUESSED. A register is stored only when
  * its printed totals are read (and agree with their own percentages; a
    total the OCR broke is restored from the other side's count and
    percentage only when the restored figure gives the printed percentage
    to the hundredth),
  * every row read resolves to ONE known representative, no one twice,
  * and the rows' own tally equals the printed totals, or falls exactly one
    short (Chris's one-member-unknown rule of 12 November 2026: stored with
    that member unknown and an asterisk note).
Everything else is kept as a parsed register with its reason (co_registers)
and listed as a gap; a later run settles it again when the roster grows.
A unanimous register (one side 100%) needs only the names: every row
voted that way, whatever the OCR made of the vote cell.

WHO IS WHO. The store's Cámara roster (co_members, from the 2026 attendance
file) covers the 2026-2030 Congress only. Representatives of 2022-2026 are
learned from the registers themselves: a name printed identically in at
least LEARN_MIN separate registers is a representative (OCR does not make
the same error the same way that often), unless it is a stored member
spelled another way (SAME_PERSON) or a near spelling of a name printed
at least three times as often (OUTNUMBER), which is then the same person.
Two real representatives with near names are both learned, and a row that
fits both equally is left unread (MATCH_MARGIN), never given to either. Each printed
row is matched to the roster by spelling similarity (difflib) and must beat
the next-best candidate clearly.
"""

from __future__ import annotations

import difflib
import json
import re
import unicodedata

LEARN_MIN = 3            # registers a printed name must appear in, identically, to be learned
MATCH_MIN = 0.86         # difflib ratio a row's name needs against a roster name
MATCH_MARGIN = 0.05      # ... and its lead over the next-best roster name
SAME_PERSON = 0.93       # a learned name this close to a stored member is that member ("Jhon"/"John")
OUTNUMBER = 3            # a learned name this close to one printed 3x as often is a misreading of it
PCT_EXACT = 0.006        # a restored total must give the printed percentage to the hundredth
PCT_LOOSE = 0.6          # a read total agrees with its percentage within this many points

READER = "gaceta-ocr"

_HEADER = re.compile(r"Nombre\s+de\s+la\s+votaci[oó0]n\s*[:;.]?\s*(.*)", re.I)
_START = re.compile(r"Inicio\s+de\s+la\s+votaci[oó0]n\s*[:;.]?\s*(\d{1,2})/(\d{1,2})/(\d{4})"
                    r"(?:\s+(\d{1,2}):(\d{2})(?::(\d{2}))?)?", re.I)
# A sheet kept by hand when the electronic board failed ("TEMA A VOTAR ...
# SESION PLENARIA ... APELLIDOS Y NOMBRES | SI | NO" with X marks): the OCR
# loses which column the X is in, so it is never stored, but it ends the
# register above it.
_MANUAL = re.compile(r"TEMA\s+A\s+VOTAR", re.I)
_RESULTS = re.compile(r"Resultados\s+de\s+[lt]a\s+votaci", re.I)
# "No 65 74,31%", "si . 109 100%", "Si 2 25,29%"
_TOTAL = re.compile(r"^\W*(S[iíI1l]|N[oO0])\b\W*(\d{1,3})\s+(\d{1,3}(?:[.,]\d{1,2})?)\s*%", re.I)
_YES = re.compile(r"^[sS5$][iíÍIl1sS]{0,2}[.,:;]?$")
_NO = re.compile(r"^[NnHhRrPpVv][oOóÓ0a][sS]?[.,:;]?$")
_WORD = re.compile(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+")


def fold(text):
    norm = unicodedata.normalize("NFKD", text or "")
    plain = "".join(ch for ch in norm if not unicodedata.combining(ch)).lower()
    return " ".join(re.findall(r"[a-z]+", plain))


def vote_of(cell):
    cell = (cell or "").strip()
    if _YES.match(cell):
        return "yes"
    if _NO.match(cell):
        return "no"
    return None


def _total(line):
    hit = _TOTAL.match(line.strip())
    if not hit:
        return None
    side = "yes" if hit.group(1)[0] in "sS" else "no"
    return side, int(hit.group(2)), float(hit.group(3).replace(",", "."))


def parse_row(line):
    """(printed name, vote cell or None) for a register row, else None. A row
    is a short lead (the row number, often garbled: '19,', 'ES.', 'TL') and
    at least two name words; the vote is the last of the final three tokens
    that reads as Sí or No."""
    tokens = line.replace(".", " . ").replace(",", " , ").split()
    tokens = [t for t in tokens if t not in (".", ",")]
    if len(tokens) < 3 or len(tokens[0]) > 5:
        return None
    lead, rest = tokens[0], tokens[1:]
    if not (re.search(r"\d", lead) or len(lead) <= 3):
        return None
    cell, cut = None, len(rest)
    for i in range(len(rest) - 1, max(len(rest) - 4, 0) - 1, -1):
        if vote_of(rest[i]):
            cell, cut = rest[i], i
            break
    words = []
    for t in rest[:cut]:
        words.extend(_WORD.findall(t))
    words = [w for w in words if len(w) >= 2 or w.upper() == "D"]
    if len(words) < 2 or sum(len(w) for w in words) < 8:
        return None
    if {w.upper() for w in words} & {"APELLIDOS", "NOMBRES"}:
        return None
    if not any(w.isupper() or w[:1].isupper() for w in words):
        return None
    return " ".join(words), cell


def parse_registers(texts):
    """[register] from the OCR texts of an issue's images, in page order. A
    register runs from its 'Nombre de la votación' line until the next one;
    rows above the first header (a register continued from a page we did
    not read) are dropped."""
    out, cur, in_name = [], None, False
    for page, text in texts:
        for raw in (text or "").splitlines():
            line = raw.strip()
            if not line:
                continue
            head = _HEADER.search(line)
            if head:
                cur = {"question": head.group(1).strip(), "date": None, "time": None,
                       "totals": {}, "rows": [], "pages": [page]}
                out.append(cur)
                in_name = True
                continue
            if _MANUAL.search(line):
                cur = {"question": line, "date": None, "time": None, "manual": True,
                       "totals": {}, "rows": [], "pages": [page]}
                out.append(cur)
                in_name = False
                continue
            if cur is None:
                continue
            start = _START.search(line)
            if start:
                d, m, y, hh, mm, ss = start.groups()
                cur["date"] = "{0}-{1:02d}-{2:02d}".format(y, int(m), int(d))
                if hh:
                    cur["time"] = "{0:02d}:{1}:{2}".format(int(hh), mm, ss or "00")
                in_name = False
                continue
            if _RESULTS.search(line):
                in_name = False
                continue
            if in_name:
                cur["question"] = (cur["question"] + " " + line).strip()
                continue
            tot = _total(line)
            if tot:
                side, n, pct = tot
                cur["totals"].setdefault(side, [n, pct])
                continue
            row = parse_row(line)
            if row:
                cur["rows"].append(list(row))
                if page not in cur["pages"]:
                    cur["pages"].append(page)
    return out


# --- totals ---------------------------------------------------------------

def totals(reg):
    """(yes, no, restored) from the printed totals, or None when they cannot
    be trusted. A side not printed is 0 (the register prints only the sides
    that got votes: 'si 109 100%')."""
    t = reg.get("totals") or {}
    if not t:
        return None
    y, py = t.get("yes", [0, 0.0])
    n, pn = t.get("no", [0, 0.0])
    if y + n == 0:
        return None

    def fits(a, b, pa, pb, tol):
        total = a + b
        return abs(100.0 * a / total - pa) <= tol and abs(100.0 * b / total - pb) <= tol

    # Read as printed when either side's count gives its own percentage (the
    # OCR breaks percentages more often than counts: "81,10%" for 81,40%);
    # the rows' tally must then agree with the counts as well (settle).
    total = y + n
    if any(abs(100.0 * c / total - p) <= PCT_LOOSE for c, p in ((y, py), (n, pn)) if c):
        return y, n, False
    options = set()
    if "yes" in t and "no" in t:
        if pn > 0:                     # the Sí count broke: from the No count and both percentages
            y2 = round(n * py / pn)
            if y2 + n and fits(y2, n, py, pn, PCT_EXACT * 100):
                options.add((y2, n))
        if py > 0:
            n2 = round(y * pn / py)
            if y + n2 and fits(y, n2, py, pn, PCT_EXACT * 100):
                options.add((y, n2))
    if len(options) == 1:
        y2, n2 = options.pop()
        return y2, n2, True
    return None


# --- the roster -----------------------------------------------------------

class Roster:
    """Folded name -> member key, from the stored Cámara members plus the
    names learned from the registers (module head)."""

    def __init__(self, members, printed_counts):
        from tools.co_rollcalls import name_key
        self.keys = {}
        self.names = {}
        self.learned = set()
        self._cache = {}
        for key, name in members:
            f = fold(name)
            if f:
                self.keys.setdefault(f, key)
                self.names.setdefault(key, name)
        learned = sorted(((c, f, n) for f, (c, n) in printed_counts.items() if c >= LEARN_MIN),
                         key=lambda x: (-x[0], x[1]))
        stored = set(self.keys)
        for count, f, name in learned:
            if f in self.keys:
                continue
            g, r, _ = self._best(f)
            if g and g in stored and r >= SAME_PERSON:
                continue                            # the stored member, spelled another way
            if g and r >= MATCH_MIN and printed_counts.get(g, (0, ""))[0] >= OUTNUMBER * count:
                continue                            # a misreading of a name printed far more often
            key = name_key("camara", name)
            self.keys[f] = key
            self.names.setdefault(key, name)
            self.learned.add(key)

    def _best(self, f):
        """(best roster fold, its ratio, the runner-up's ratio). Ratios under
        FLOOR are not worked out (difflib's quick bounds first): no decision
        turns on them, and a run settles thousands of rows."""
        floor = MATCH_MIN - MATCH_MARGIN - 0.01
        scored = []
        for g in self.keys:
            best = 0.0
            for a in ((f, f[:len(g)]) if len(f) > len(g) + 2 else (f,)):   # trailing junk after the name
                sm = difflib.SequenceMatcher(None, a, g, autojunk=False)
                if sm.real_quick_ratio() >= floor and sm.quick_ratio() >= floor:
                    best = max(best, sm.ratio())
            if best >= floor:
                scored.append((best, g))
        scored.sort(reverse=True)
        if not scored:
            return None, 0.0, 0.0
        second = scored[1][0] if len(scored) > 1 else 0.0
        return scored[0][1], scored[0][0], second

    def resolve(self, printed):
        f = fold(printed)
        if not f:
            return None
        if f in self.keys:
            return self.keys[f]
        if f not in self._cache:
            g, r, second = self._best(f)
            self._cache[f] = self.keys[g] if g and r >= MATCH_MIN and r - second >= MATCH_MARGIN else None
        return self._cache[f]


def printed_counts(registers):
    """{folded name: (registers it is printed in, the printed form)}."""
    counts = {}
    for reg in registers:
        seen = set()
        for name, _ in reg["rows"]:
            f = fold(name)
            if f and f not in seen:
                seen.add(f)
                c, n = counts.get(f, (0, name))
                counts[f] = (c + 1, n)
    return counts


# --- settling one register --------------------------------------------------

PARTIAL_NOTE = ("* one member's vote unknown, the printed names trusted: the register (read by "
                "OCR) gives {0} name(s) under totals of {1} Sí, {2} No")


def settle(reg, roster):
    """(votes {member key: 'yes'/'no'}, tally_note) or (None, reason)."""
    if reg.get("manual"):
        return None, "hand-kept sheet (marks in columns the OCR does not keep)"
    if not reg.get("date"):
        return None, "no start date read"
    tot = totals(reg)
    if tot is None:
        return None, "totals unreadable: {0}".format(json.dumps(reg.get("totals")))
    yes_t, no_t, _ = tot
    unanimous = "yes" if no_t == 0 else ("no" if yes_t == 0 else None)
    votes, unread, twice = {}, 0, 0
    for name, cell in reg["rows"]:
        key = roster.resolve(name)
        side = unanimous or vote_of(cell)
        if key is None or side is None:
            unread += 1
            continue
        if key in votes:
            twice += 1
            continue
        votes[key] = side
    yes = sum(1 for s in votes.values() if s == "yes")
    no = len(votes) - yes
    short = (yes_t + no_t) - (yes + no)
    detail = "rows {0} read {1}+{2} unread {3} twice {4}, totals {5}+{6}".format(
        len(reg["rows"]), yes, no, unread, twice, yes_t, no_t)
    if twice or yes > yes_t or no > no_t or short > 1 or unread > 1:
        return None, detail
    if short == 0:                       # an unread line beside a full tally is not a row
        return votes, None
    if short == 1:
        return votes, PARTIAL_NOTE.format(len(votes), yes_t, no_t)
    return None, detail


# --- the bill a register names ------------------------------------------------

# "PL.510/25 SUBSIDIO ...", "PAL.213/25 MESADA CATORCE ...", OCR'd as
# "P1.540/25" or "PL.:540/25.": the Cámara's own number and year.
_REG_BILL = re.compile(r"^\W*P\s*A?\s*[L1l|I]?\s*[.:,]+\s*[.:]?\s*(\d{1,4})\s*/\s*(\d{2}(?:\d{2})?)\b")


def register_bill(question):
    from tools.co_rollcalls import bill_key
    hit = _REG_BILL.search(question or "")
    if not hit:
        return None
    number, year = hit.groups()
    year = int(year) + (2000 if len(year) == 2 else 0)
    return bill_key("{0}/{1}".format(int(number), year), "camara")


def register_division_key(reg):
    """Keyed on the board's start time, which a fresh OCR reads the same
    way more often than it reads the question."""
    from tools.co_rollcalls import division_key
    basis = "register {0}".format(reg["time"]) if reg.get("time") else reg.get("question")
    return division_key("camara", reg["date"], basis)


# --- the store ------------------------------------------------------------------

def register_key(gaceta_key, ordinal):
    return "{0}#{1}".format(gaceta_key, ordinal)


def save_registers(conn, gaceta_key, registers, today):
    """Keep every register an issue's OCR gave, settled or not. A re-read
    replaces the rows of registers not yet stored; a stored one is kept as
    it was (its votes are in co_votes, which are never deleted)."""
    for i, reg in enumerate(registers, 1):
        key = register_key(gaceta_key, i)
        row = conn.execute("SELECT status FROM co_registers WHERE register_key=?", (key,)).fetchone()
        if row and row[0] == "stored":
            continue
        conn.execute(
            "INSERT INTO co_registers (register_key, gaceta_key, ordinal, pages, date, time, question, "
            "totals, rows, manual, status, note, read_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(register_key) DO UPDATE SET pages=excluded.pages, date=excluded.date, "
            "time=excluded.time, question=excluded.question, totals=excluded.totals, rows=excluded.rows, "
            "manual=excluded.manual, status=excluded.status, note=excluded.note, read_at=excluded.read_at",
            (key, gaceta_key, i, json.dumps(reg.get("pages")), reg.get("date"), reg.get("time"),
             reg.get("question"), json.dumps(reg.get("totals"), ensure_ascii=False),
             json.dumps(reg.get("rows"), ensure_ascii=False), 1 if reg.get("manual") else 0,
             "unsettled", None, today))


def _load(row):
    key, gkey, date, time, question, tot, rows, manual, status = row
    return {"register_key": key, "gaceta_key": gkey, "date": date, "time": time,
            "question": question, "totals": json.loads(tot or "{}"),
            "rows": json.loads(rows or "[]"), "manual": bool(manual), "status": status}


def all_registers(conn):
    return [_load(r) for r in conn.execute(
        "SELECT register_key, gaceta_key, date, time, question, totals, rows, manual, status "
        "FROM co_registers ORDER BY register_key")]


def roster(conn, registers):
    members = conn.execute("SELECT member_key, name FROM co_members WHERE chamber='camara'").fetchall()
    return Roster([tuple(m) for m in members], printed_counts(r for r in registers if not r["manual"]))


def store_register(conn, reg, votes, note, roster_, today):
    from tools.co_rollcalls import _bill_areas
    from src import co_store
    dkey = register_division_key(reg)
    for mk in votes:
        if mk in roster_.learned:
            conn.execute("INSERT INTO co_members (member_key, chamber, name, source, first_seen, "
                         "last_seen) VALUES (?,?,?,?,?,?) ON CONFLICT(member_key) DO UPDATE SET "
                         "last_seen=excluded.last_seen",
                         (mk, "camara", roster_.names.get(mk), "gaceta-ocr", today, today))
    yes = sum(1 for p in votes.values() if p == "yes")
    no = len(votes) - yes
    bill = register_bill(reg["question"])
    year, number = reg["gaceta_key"].split("/")
    source = "gaceta/{0}/{1}".format(year, number)
    conn.execute(
        "INSERT INTO co_divisions (division_key, chamber, date, question, bill_key, yes, no, source, "
        "areas, tally_note, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?) "
        "ON CONFLICT(division_key) DO UPDATE SET yes=excluded.yes, no=excluded.no, "
        "bill_key=excluded.bill_key, source=excluded.source, tally_note=excluded.tally_note, "
        "last_seen=excluded.last_seen",
        (dkey, "camara", reg["date"], reg["question"], bill, yes, no, source,
         co_store.dumps(_bill_areas(conn, bill)), note, today, today))
    conn.executemany(
        "INSERT INTO co_votes (division_key, member_key, position) VALUES (?,?,?) "
        "ON CONFLICT(division_key, member_key) DO UPDATE SET position=excluded.position",
        [(dkey, m, p) for m, p in votes.items()])
    return dkey


def settle_all(conn, today, log=print):
    """Settle every register not yet stored against today's roster. Cheap
    (no network, no OCR): run after every read, and again when the roster
    grows. Returns (stored now, still open)."""
    from tools.co_gaceta import COVERED_UNTIL
    registers = all_registers(conn)
    ros = roster(conn, registers)
    stored, still = 0, 0
    for reg in registers:
        if reg["status"] == "stored":
            continue
        if reg.get("date") and reg["date"] <= COVERED_UNTIL:
            conn.execute("UPDATE co_registers SET status='covered', note=? WHERE register_key=?",
                         ("the Senate file era; the Cámara published no names then either", reg["register_key"]))
            continue
        votes, why = settle(reg, ros)
        if votes is None:
            conn.execute("UPDATE co_registers SET status='gap', note=? WHERE register_key=?",
                         (why, reg["register_key"]))
            still += 1
            continue
        dkey = store_register(conn, reg, votes, why, ros, today)
        conn.execute("UPDATE co_registers SET status='stored', note=?, division_key=? "
                     "WHERE register_key=?", (why, dkey, reg["register_key"]))
        stored += 1
    if stored or still:
        log("co-gaceta: Cámara registers: {0} stored now, {1} not settled (counts or names "
            "do not agree; kept with the reason in co_registers)".format(stored, still))
    return stored, still


# --- reading an issue -------------------------------------------------------------

MIN_IMAGE_BYTES = 4000      # logos and rules; a register image is tens of KB
MAX_IMAGES = 400            # per issue; more is recorded as a gap


def issue_images(raw):
    """(page number, name, bytes) for each embedded image, page by page (a
    Cámara acta runs to 100 MB: nothing is held beyond the current page)."""
    from src import ocr
    from tools.co_gaceta import pdf_pages
    reader = pdf_pages(raw)
    for n, page in enumerate(reader.pages, 1):
        try:
            imgs = [(img.name, img.data) for img in page.images]
        except Exception:                                # noqa: BLE001 - no Pillow, or a bad stream
            imgs = ocr._raw_images(page)
        for name, data in imgs:
            if len(data) >= MIN_IMAGE_BYTES:
                yield n, name, data


def upscaled(data, name, factor=2, run=None):
    """The image at twice its size, as PNG bytes, by macOS's own `sips` (no
    Pillow in the runner's venv); None where sips is absent or fails."""
    import os
    import shutil
    import subprocess
    import tempfile
    run = run or subprocess.run
    sips = shutil.which("sips") or ("/usr/bin/sips" if os.path.exists("/usr/bin/sips") else None)
    if not sips:
        return None
    work = tempfile.mkdtemp(dir=os.path.realpath(tempfile.gettempdir()))
    try:
        src = os.path.join(work, "in" + (os.path.splitext(name or "")[1] or ".tif"))
        dst = os.path.join(work, "out.png")
        with open(src, "wb") as fh:
            fh.write(data)
        width = run([sips, "-g", "pixelWidth", src], capture_output=True, text=True, timeout=60)
        hit = re.search(r"pixelWidth:\s*(\d+)", width.stdout or "")
        if not hit:
            return None
        run([sips, "-s", "format", "png", "--resampleWidth", str(int(hit.group(1)) * factor),
             src, "--out", dst], capture_output=True, timeout=120)
        if not os.path.exists(dst):
            return None
        with open(dst, "rb") as fh:
            return fh.read()
    except (OSError, subprocess.SubprocessError):
        return None
    finally:
        shutil.rmtree(work, ignore_errors=True)


def row_score(text):
    """Rows with a readable vote: how a reading of one image is judged."""
    n = 0
    for line in (text or "").splitlines():
        row = parse_row(line.strip())
        if row and vote_of(row[1]):
            n += 1
    return n


def best_reading(data, name, run_ocr=None, upscale=upscaled):
    """The best of three Tesseract readings of one register picture.
    Measured on the Mini, 13 November 2026: no one setting wins. On the
    shaded sheets (Gaceta 738) the native size reads best (psm 6 or 4) and
    a 2x upscale loses rows; on a clean sheet (464, image 2) a 2x upscale
    with psm 4 read 41 rows of about 45 against 34 at native size. About a
    second an image for all three."""
    from src import ocr
    run_ocr = run_ocr or (lambda d, n, psm: ocr.image_text(d, n, lang="spa", psm=psm))
    readings = [run_ocr(data, name, 6) or "", run_ocr(data, name, 4) or ""]
    big = upscale(data, name) if upscale else None
    if big:
        readings.append(run_ocr(big, "big.png", 4) or "")
    return max(readings, key=row_score)


def ocr_issue(raw, image_text=None, log=print):
    """[(page, text)] for the issue's images, and whether the cap was hit."""
    image_text = image_text or best_reading
    texts, capped = [], False
    for i, (page, name, data) in enumerate(issue_images(raw)):
        if i >= MAX_IMAGES:
            capped = True
            break
        texts.append((page, image_text(data, name) or ""))
    return texts, capped
