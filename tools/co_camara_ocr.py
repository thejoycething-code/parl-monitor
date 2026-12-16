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

ONE PERSON, TWO KEYS (15 December 2026). Learning kept some OCR misreadings
as members of their own when both spellings were printed often ("AUURE" and
"ALJURE MARTINEZ WILLIAM FERNEY", "CRISTO CORREAJAIRO" and "CRISTO CORREA
JAIRO HUMBERTO"): that split a member's record in two, and a row spelled a
third way fitted both, so it was left unread and its register with it.
same_people() names such pairs: spelled the same without spaces, or as close
as SAME_PERSON word for word, AND never both in one vote (two real members
with near names vote in the same sittings). The spelling with more votes is
the member; the other's votes are moved to it (never deleted) and its
printed form is read as the member's.
"""

from __future__ import annotations

import difflib
from collections import Counter
import json
import re
import unicodedata

LEARN_MIN = 3            # registers a printed name must appear in, identically, to be learned
MATCH_MIN = 0.90         # difflib ratio a row's name needs against a roster name
MATCH_MARGIN = 0.05      # ... and its lead over the next-best roster name
SAME_PERSON = 0.93       # a learned name this close to a stored member is that member ("Jhon"/"John")
OUTNUMBER = 3            # a learned name this close to one printed 3x as often is a misreading of it
PCT_EXACT = 0.006        # points: a restored count must give its printed percentage to the hundredth
PCT_LOOSE = 0.6          # points: a read count agrees with its percentage within this many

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
# "No 65 74,31%", "si . 109 100%", and as the OCR breaks the side: "CN . 99 100%".
_TOTAL = re.compile(r"^\W*(\S{1,3}?)\W*(\d{1,3})\s+(\d{1,3}(?:[.,]\d{1,2})?)\s*%\W*$", re.I)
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
    """(side, count, percent): side 'yes', 'no', or '?' when the OCR broke it."""
    hit = _TOTAL.match(line.strip())
    if not hit:
        return None
    word = hit.group(1).lower()
    side = "yes" if re.match(r"^[s5$][iíl1]?$", word) else "no" if re.match(r"^[n][o0]?$", word) else "?"
    pct = float(hit.group(3).replace(",", "."))
    if pct > 100:
        return None
    return side, int(hit.group(2)), pct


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


# Attendance rows carry the moment each member registered: "1. ABASOLO
# GOMEZ ALEJANDRA GABRIELA 2026-09-23 10:29:48". The attendance report
# ("Reporte de la sesión", "Presentes", "Ausentes") reads almost perfectly
# (unshaded, measured on Gaceta 1712), so it is the roster's best source.
_STAMP = re.compile(r"\b20\d\d\s*[-/.]\s*\d\d\s*[-/.]\s*\d\d\b")
_ATTENDANCE = re.compile(r"Registro\s+de\s+asistencia|Reporte\s+de\s+la\s+sesi|Total\s+congresistas", re.I)
# The footer the board prints under each picture of a register:
# "[734be843-bbad-4b24-b79b-54595d39fbe8]". It ends that picture.
_FOOTER = re.compile(r"^\W*[0-9a-z]{6,8}-[0-9a-z]{3,4}-[0-9a-z]{3,4}-", re.I)
# A hand-kept sheet's heading as the OCR breaks it ("REGISTROMANYAL") and
# its column heading ("[PJ APELLIDOSYNOMBRES | st | NO |").
_MANUAL_HEAD = re.compile(r"REGISTRO\s*MAN|APELLIDOS\s*Y?\s*NOMBRES", re.I)


def lead_number(line):
    """The row number when the OCR kept it whole ('19,' -> 19), else None."""
    hit = re.match(r"^\s*(\d{1,3})\s*[.,:;]?\s+\D", line)
    return int(hit.group(1)) if hit else None


def _new(out, page, question, kind):
    reg = {"question": question, "date": None, "time": None, "totals": {}, "rows": [],
           "numbers": [], "pages": [page]}
    if kind == "manual":
        reg["manual"] = True
    elif kind == "attendance":
        reg["attendance"] = True
    out.append(reg)
    return reg


def parse_registers(texts):
    """[register] from the OCR texts of an issue's pictures, in page order.

    A register runs from its 'Nombre de la votación' line over the pictures
    that follow, until another heading. What breaks a register off: a hand-
    kept sheet (its heading, or its bracketed table rows), an attendance
    report (rows stamped with a date and time) and a picture of something
    else entirely (a letter: a picture with no row in it, after the
    register's footer). Rows above the first heading are dropped. Attendance
    reports are returned too (attendance=True): they are never votes, but
    the roster learns from them."""
    out, cur, in_name, closed = [], None, False, False
    for page, text in texts:
        rows_here = 0
        for raw in (text or "").splitlines():
            line = raw.strip()
            if not line:
                continue
            head = _HEADER.search(line)
            if head:
                cur = _new(out, page, head.group(1).strip(), "vote")
                in_name, closed = True, False
                continue
            # (Bracketed rows are no sign of a hand-kept sheet: a shaded row of
            # the register can open with "[" too, "[E OSORIO AGUIAR CARLOS
            # EDWARD". A sheet whose heading the OCR loses leaks its rows into
            # the register above, whose count then fails: never stored.)
            if _MANUAL.search(line) or _MANUAL_HEAD.search(line):
                if not (cur and cur.get("manual")):
                    cur = _new(out, page, line, "manual")
                    in_name, closed = False, False
                if _MANUAL.search(line) and cur["question"] != line and not cur["rows"]:
                    cur["question"] = line
                continue
            if _ATTENDANCE.search(line) or (_STAMP.search(line) and parse_row(_STAMP.split(line)[0] + " x")):
                if not (cur and cur.get("attendance")):
                    cur = _new(out, page, line if _ATTENDANCE.search(line) else "attendance", "attendance")
                    in_name, closed = False, False
                if _STAMP.search(line):
                    row = parse_row(_STAMP.split(line)[0])
                    if row:
                        cur["rows"].append([row[0], None])
                continue
            if cur is None:
                continue
            if _FOOTER.match(line):
                closed = True              # the picture ends; the next one may go on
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
            if cur.get("attendance"):
                continue
            row = parse_row(line)
            if row:
                cur["rows"].append(list(row))
                rows_here += 1
                num = lead_number(line)
                if num is not None:
                    cur["numbers"].append(num)
                if page not in cur["pages"]:
                    cur["pages"].append(page)
        if closed and rows_here == 0 and cur is not None and not cur.get("manual"):
            cur = None                     # a picture of something else after the register's end
    return out


# --- totals ---------------------------------------------------------------

def last_number(reg):
    """The register's last row number, when the OCR kept enough of them: the
    largest number read that is no more than the rows read plus two (a
    garbled lead reads as 280 or 540) and has a run of its predecessors."""
    nums = set(reg.get("numbers") or [])
    cap = len(reg.get("rows") or []) + 2
    good = [n for n in nums if n <= cap and sum(1 for k in range(n - 5, n) if k in nums) >= 3]
    return max(good) if good else None


def totals(reg):
    """(yes, no, how) from the printed totals, or None when they cannot be
    trusted. A side not printed is 0 (the register prints only the sides that
    got votes: 'si 109 100%'). `how` says what was restored, if anything:

      'read'      both counts as printed, at least one agreeing with its percentage;
      'restored'  a count the OCR broke ("Si 2 25,29%" beside "No 65"), from the
                  other count: the result must give its own printed percentage to
                  the hundredth;
      'percent'   only one side read: the total is the one whole number that
                  gives that side's printed percentage to the hundredth;
      'numbered'  only one side read and its percentage too rough for that: the
                  total is the register's last row number, which must agree
                  with the percentage within PCT_LOOSE;
      'unanimous' 100% printed with the side unreadable ("CN . 99 100%"):
                  the side every readable vote cell shows, when most are readable.
    The rows' own tally must still equal the result (settle)."""
    t = dict(reg.get("totals") or {})
    if "?" in t and t["?"][1] == 100.0 and not ({"yes", "no"} & set(t)):
        cells = [vote_of(c) for _, c in reg.get("rows") or []]
        read = [c for c in cells if c]
        if read and len(read) >= 0.6 * len(cells) and len(set(read)) == 1:
            t[read[0]] = t["?"]
            how = "unanimous"
        else:
            return None
    else:
        how = None
    t.pop("?", None)
    if not t:
        return None
    sides = {k: v for k, v in t.items() if k in ("yes", "no")}
    if len(sides) == 1:
        side, (n, p) = next(iter(sides.items()))
        other = "no" if side == "yes" else "yes"
        if p == 100.0:
            total = n
            how = how or "read"
        elif p <= 0 or n == 0:
            return None
        else:
            exact = [T for T in range(max(n, int(n * 100 / p) - 2), int(n * 100 / p) + 3)
                     if abs(100.0 * n / T - p) <= PCT_EXACT]
            last = last_number(reg)
            if len(exact) == 1:
                total, how = exact[0], "percent"
            elif last and last > n and abs(100.0 * n / last - p) <= PCT_LOOSE:
                total, how = last, "numbered"
            else:
                return None
        counts = {side: n, other: total - n}
        return counts["yes"], counts["no"], how
    (y, py), (n, pn) = sides["yes"], sides["no"]
    if y + n == 0:
        return None
    total = y + n
    if any(abs(100.0 * c / total - p) <= PCT_LOOSE for c, p in ((y, py), (n, pn)) if c):
        return y, n, "read"
    options = set()
    if pn > 0:                         # the Sí count broke: from the No count and both percentages
        y2 = round(n * py / pn)
        if y2 + n and abs(100.0 * y2 / (y2 + n) - py) <= PCT_EXACT:
            options.add((y2, n))
    if py > 0:
        n2 = round(y * pn / py)
        if y + n2 and abs(100.0 * n2 / (y + n2) - pn) <= PCT_EXACT:
            options.add((y, n2))
    if len(options) == 1:
        y2, n2 = options.pop()
        return y2, n2, "restored"
    return None


# --- the roster -----------------------------------------------------------

class Roster:
    """Folded name -> member key, from the stored Cámara members plus the
    names learned from the registers (module head)."""

    def __init__(self, members, printed_counts, same=None):
        from tools.co_rollcalls import name_key
        same = same or {}
        self.keys = {}
        self.names = {}
        self.learned = set()
        self._cache = {}
        self._tight, self._counts = _KeyIndex(), _KeyIndex(Counter)
        for key, name in members:
            f = fold(name)
            if f:
                self.keys.setdefault(f, key)
                self.names.setdefault(key, name)
        learned = sorted(((c, f, n) for f, (c, n) in printed_counts.items() if c >= LEARN_MIN),
                         key=lambda x: (-x[0], x[1]))
        stored = set(self.keys)
        for count, f, name in learned:
            if f in self.keys or not looks_like_a_name(f):
                continue
            longer = [g for g in self.keys if g.startswith(f + " ") or f.startswith(g + " ")]
            if len(longer) == 1:                    # the same member, a given name more or less:
                self.keys[f] = self.keys[longer[0]]     # the printed form becomes an alias
                continue
            if longer:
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
        self.keys = {f: same.get(k, k) for f, k in self.keys.items()}

    def _best(self, f):
        """(best roster fold, its score, the runner-up's score); see score()."""
        floor = MATCH_MIN - MATCH_MARGIN - 0.01
        have = Counter(f.replace(" ", ""))
        scored = []
        for g in self.keys:
            gt = self._tight[g]
            common = sum((have & self._counts[g]).values())
            if 2.0 * common / (len(gt) + common) < floor:      # the most score() could give
                continue
            r = score(f, gt)
            if r >= floor:
                scored.append((r, g))
        scored.sort(reverse=True)
        if not scored:
            return None, 0.0, 0.0
        # The runner-up is the best spelling of ANOTHER member (a member can
        # have two spellings, "mosquera torres james" for "... hermenegildo").
        others = [r for r, g in scored if self.keys[g] != self.keys[scored[0][1]]]
        return scored[0][1], scored[0][0], (others[0] if others else 0.0)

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


# Words of the pages around the registers that a learned "name" must not hold
# ("PLENARIA ORDEN DEL DIA PROYECTOS" was read off a heading three times).
NOT_NAMES = {"plenaria", "orden", "dia", "proyecto", "proyectos", "sesion", "votacion", "camara",
             "representantes", "representante", "congreso", "republica", "colombia", "secretaria",
             "general", "registro", "asistencia", "presentes", "ausentes", "total", "congresistas",
             "apellidos", "nombres", "ley", "acto", "legislativo", "informe", "ponencia", "articulado",
             "impedimento", "impedimentos", "proposicion", "proposiciones", "tema", "votar", "manual",
             "excusa", "resolucion", "bogota", "pagina", "gaceta", "reporte", "fecha", "hora"}


def looks_like_a_name(f):
    words = f.split()
    return (2 <= len(words) <= 7 and not (set(words) & NOT_NAMES)
            and all(len(w) >= 2 or w == "d" for w in words))


class _KeyIndex(dict):
    """fold -> its spaceless form (or letter counts), made on first use."""

    def __init__(self, kind=str):
        super().__init__()
        self.kind = kind

    def __missing__(self, g):
        tight = g.replace(" ", "")
        self[g] = tight if self.kind is str else Counter(tight)
        return self[g]


def score(printed, name):
    """How well a printed row spells a roster name (both folded; the name
    without spaces): difflib's ratio over the stretch of the row that lines
    up with the name, so a garbled row number or junk read off the shading
    ("ya e cavendano fino cristian danilo ooo sn") costs nothing, while every
    letter of the name the row lacks or gets wrong does, and words the OCR
    ran together ("aguirrejuvinag ingrid") cost nothing either. The stretch
    must start at a word break of the row (within a letter) and end at one: a short
    name never scores well inside a longer one ("gonzalez hernando" in
    "gonzalez hernandez jose"); then the whole row is compared."""
    tight = printed.replace(" ", "")
    breaks = {0, len(tight)}
    pos = 0
    for word in printed.split():
        breaks.update((pos, pos + len(word)))
        pos += len(word)
    sm = difflib.SequenceMatcher(None, tight, name, autojunk=False)
    blocks = [b for b in sm.get_matching_blocks() if b.size]
    if not blocks:
        return 0.0
    first = blocks[0].a - blocks[0].b              # where the name would start in the row
    last = blocks[-1].a + blocks[-1].size + (len(name) - blocks[-1].b - blocks[-1].size)
    starts = any(abs(first - b) <= 1 for b in breaks)            # a letter glued on in front
    ends = last in breaks or last >= len(tight)                    # or the row's last letter lost
    if not (starts and ends):                      # whole against whole, lengths must agree
        return sm.ratio() - 0.05 * abs(len(tight) - len(name))
    matched = sum(b.size for b in blocks)
    span = blocks[-1].a + blocks[-1].size - blocks[0].a
    return 2.0 * matched / (len(name) + span)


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


MAX_STRAY = 3            # lines that look like rows but name nobody, beside a full tally


def settle(reg, roster):
    """(votes {member key: 'yes'/'no'}, tally_note) or (None, reason).

    A row whose name is read but whose vote cell is not is settled by the
    totals only when they leave no choice: when every remaining vote is on
    one side (98 Sí and 2 No printed, 96 Sí and 2 No read, two names left:
    both Sí). reg['deduced'] counts them."""
    reg["deduced"] = 0
    if reg.get("attendance"):
        return None, "attendance report (not a vote)"
    if reg.get("manual"):
        return None, "hand-kept sheet (marks in columns the OCR does not keep)"
    if not reg.get("date"):
        return None, "no start date read"
    tot = totals(reg)
    if tot is None:
        return None, "totals unreadable: {0}".format(json.dumps(reg.get("totals")))
    yes_t, no_t, _ = tot
    unanimous = "yes" if no_t == 0 else ("no" if yes_t == 0 else None)
    votes, pending, stray, twice = {}, [], 0, 0
    for name, cell in reg["rows"]:
        key = roster.resolve(name)
        if key is None:
            stray += 1
            continue
        if key in votes or key in pending:
            twice += 1
            continue
        side = unanimous or vote_of(cell)
        if side is None:
            pending.append(key)
        else:
            votes[key] = side

    def counts():
        y = sum(1 for v in votes.values() if v == "yes")
        return y, len(votes) - y

    yes, no = counts()
    detail = "rows {0} read {1}+{2} cell unread {3} name unread {4} twice {5}, totals {6}+{7}".format(
        len(reg["rows"]), yes, no, len(pending), stray, twice, yes_t, no_t)
    if twice or yes > yes_t or no > no_t or stray > MAX_STRAY:
        return None, detail
    if pending:
        if no_t - no == 0 and yes_t - yes >= len(pending):
            side = "yes"
        elif yes_t - yes == 0 and no_t - no >= len(pending):
            side = "no"
        else:
            return None, detail
        for key in pending:
            votes[key] = side
        reg["deduced"] = len(pending)
        yes, no = counts()
    short = (yes_t + no_t) - (yes + no)
    if short == 0:
        return votes, None
    if short == 1:
        return votes, PARTIAL_NOTE.format(len(votes), yes_t, no_t)
    return None, detail


# --- the bill a register names ------------------------------------------------

# "PL.510/25 SUBSIDIO ...", "PAL.213/25 MESADA CATORCE ...", OCR'd as
# "P1.540/25" or "PL.:540/25."; in 2024 "PL.233-2023C", "PLE.224-2023C": the Cámara's own number and year.
_REG_BILL = re.compile(r"^\W*P\s*A?\s*[L1l|I]?\s*[EO0]?\s*[.:,]+\s*[.:]?\s*(\d{1,4})\s*[/-]\s*(\d{2}(?:\d{2})?)(?:C\b|\b)")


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
    way more often than it reads the question. A register whose own date line
    was not read (mend_dates) is keyed on its place in the issue: a sitting
    can put the same question to the vote twice."""
    from tools.co_rollcalls import division_key
    basis = "register {0}".format(reg["time"]) if reg.get("time") else reg.get("question")
    if reg.get("mended") and not reg.get("time"):
        basis = "register {0}".format(reg["register_key"])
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


def same_people(conn):
    """{key: the key of the same person}, for Cámara member keys that are
    one person spelled two ways (module head)."""
    votes = dict(conn.execute("SELECT member_key, COUNT(*) FROM co_votes WHERE member_key LIKE 'camara/%' "
                              "GROUP BY member_key"))
    learned = {r[0] for r in conn.execute("SELECT member_key FROM co_members WHERE chamber='camara' "
                                          "AND source='gaceta-ocr'")}
    keys = sorted(r[0] for r in conn.execute("SELECT member_key FROM co_members WHERE chamber='camara'"))
    same = {}
    for i, a in enumerate(keys):
        ta, wa = a.split("/", 1)[1], len(a.split())
        for b in keys[i + 1:]:
            tb = b.split("/", 1)[1]
            if ta.replace(" ", "") != tb.replace(" ", "") and not (
                    wa == len(b.split()) and difflib.SequenceMatcher(
                        None, ta.replace(" ", ""), tb.replace(" ", ""), autojunk=False).ratio() >= SAME_PERSON):
                continue
            # A spelling whose votes were moved already has none left; it is
            # still the member's (its printed form must keep reading as them).
            # Only a spelling learned from the registers may have none.
            if not (votes.get(a) or votes.get(b)) or any(
                    not votes.get(k) and k not in learned for k in (a, b)):
                continue
            if conn.execute("SELECT 1 FROM co_votes x JOIN co_votes y ON x.division_key=y.division_key "
                            "WHERE x.member_key=? AND y.member_key=? LIMIT 1", (a, b)).fetchone():
                continue
            keep, drop = sorted((a, b), key=lambda k: (-votes.get(k, 0), k))
            same[drop] = keep
    for k in list(same):                     # a chain of three spellings ends at one key
        seen = {k}
        while same[k] in same and same[k] not in seen:
            seen.add(same[k])
            same[k] = same[same[k]]
    return same


def merge_same_people(conn, same, log=print):
    """Move each misspelled key's votes to the member's key. Never deletes:
    a vote the member already has in that division stays where it is."""
    moved = 0
    for drop, keep in sorted(same.items()):
        moved += conn.execute(
            "UPDATE co_votes SET member_key=? WHERE member_key=? AND division_key NOT IN "
            "(SELECT division_key FROM co_votes WHERE member_key=?)", (keep, drop, keep)).rowcount
    if moved:
        log("co-gaceta: Cámara: {0} vote(s) moved from {1} misspelled member key(s) to the member's own".format(
            moved, len(same)))
    return moved


def roster(conn, registers):
    members = conn.execute("SELECT member_key, name FROM co_members WHERE chamber='camara'").fetchall()
    return Roster([tuple(m) for m in members], printed_counts(r for r in registers if not r["manual"]),
                  same=same_people(conn))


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


FIRST_SITTING = "2010-07-20"


def mend_dates(registers):
    """A register whose start date the OCR lost, or read as a year that cannot
    be ('16/06/7025'), takes the date of its issue's other registers when they
    all agree: an acta is one sitting. Where they do not, or none was read, an
    impossible date becomes None. Returns the registers changed."""
    def possible(reg):
        return bool(reg.get("date")) and FIRST_SITTING <= reg["date"] <= reg["gaceta_key"][:4] + "-12-31"
    dates = {}
    for reg in registers:
        if possible(reg):
            dates.setdefault(reg["gaceta_key"], set()).add(reg["date"])
    changed = []
    for reg in registers:
        if possible(reg):
            continue
        seen = dates.get(reg["gaceta_key"]) or ()
        new = next(iter(seen)) if len(seen) == 1 else None
        if new is None and reg["status"] == "stored":
            continue
        reg["mended"] = new is not None
        if new != reg.get("date"):
            reg["date"] = new
            changed.append(reg)
    return changed


def settle_all(conn, today, log=print):
    """Settle every register not yet stored against today's roster. Cheap
    (no network, no OCR): run after every read, and again when the roster
    grows. Returns (stored now, still open)."""
    registers = all_registers(conn)
    for reg in mend_dates(registers):
        conn.execute("UPDATE co_registers SET date=? WHERE register_key=?", (reg["date"], reg["register_key"]))
        if reg["status"] == "stored":        # its key keeps the misread date; the date shown is right
            conn.execute("UPDATE co_divisions SET date=? WHERE division_key=(SELECT division_key FROM "
                         "co_registers WHERE register_key=?)", (reg["date"], reg["register_key"]))
    merge_same_people(conn, same_people(conn), log=log)
    ros = roster(conn, registers)
    stored, still, printed = 0, 0, set()
    for reg in registers:
        # One sheet printed again in the same acta (2024/1876 prints an
        # impedimento's three times) is one vote, not three: without a start
        # time of its own, the same question and totals are the same sheet.
        sheet = (reg["gaceta_key"], fold(reg["question"] or ""), json.dumps(reg["totals"], sort_keys=True))
        repeated = bool(reg["totals"]) and not reg.get("time") and sheet in printed
        printed.add(sheet)
        if reg["status"] == "stored":
            continue
        if repeated:
            conn.execute("UPDATE co_registers SET status='repeat', note='the same question and totals as another "
                         "register of this issue' WHERE register_key=?", (reg["register_key"],))
            continue
        votes, why = settle(reg, ros)
        if reg.get("attendance"):
            conn.execute("UPDATE co_registers SET status='attendance', note=NULL WHERE register_key=?",
                         (reg["register_key"],))
            continue
        if votes is None:
            conn.execute("UPDATE co_registers SET status='gap', note=? WHERE register_key=?",
                         (why, reg["register_key"]))
            still += 1
            continue
        dkey = store_register(conn, reg, votes, why, ros, today)
        info = "; ".join(x for x in (why, "{0} vote cell(s) unreadable, settled by the totals".format(
            reg["deduced"]) if reg.get("deduced") else None) if x) or None
        conn.execute("UPDATE co_registers SET status='stored', note=?, division_key=? "
                     "WHERE register_key=?", (info, dkey, reg["register_key"]))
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
        # pypdf lists a page's pictures by name as text (Im0, Im1, Im13, Im2);
        # the page draws them Im0, Im1, Im2, Im13 (measured on Gaceta 1712).
        imgs = sorted(imgs, key=lambda item: [int(x) if x.isdigit() else x
                                              for x in re.split(r"(\d+)", str(item[0]))])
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
