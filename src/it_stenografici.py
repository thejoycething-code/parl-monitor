"""The Camera dei Deputati's roll calls of 2008 to 2018 (legislatures 16 and
17), read from the printed sitting record (11 December 2026).

dati.camera.it answers 503, and Openpolis holds no vote of either
legislature. The stenografico's PDF on documenti.camera.it ends with an annex,
"VOTAZIONI QUALIFICATE EFFETTUATE MEDIANTE PROCEDIMENTO ELETTRONICO": for
every 13 votes an index (what was voted, the totals, the result) and a grid
with one row per deputy and one column per vote.

Pure parsing: nothing here fetches or stores (tools/it_stenografici.py does).
The grid is read from word positions (`pdftotext -bbox`), never from spacing:
a blank cell has no letter, so only its column says which vote it belongs to.

    F for, C against, A abstained, M on mission, V voted in a secret ballot,
    T presiding, P took part in a vote short of the quorum, X not in office;
    a blank is a deputy who did not vote.

A vote whose column does not add up to its printed totals keeps the totals
and no positions, unless the record's own list is a few names short and that
alone explains it (cut_short). A printed name that fits no deputy, or two, is never
guessed: that row is left out and named.
"""

from __future__ import annotations

import html
import json
import os
import re
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEPUTIES = os.path.join(ROOT, "config", "it-camera-deputies.json")

# Where a sitting's record may be, in the order asked. The 16th moved to the
# 17th's layout part-way (13 December 2026: sitting 625 of 20 April 2012 is the
# last under _dati/; 626 on are under leg16/resoconti), so its later sittings
# answer 404 at the old address.
URLS = {16: ("https://documenti.camera.it/_dati/leg16/lavori/stenografici/sed{0:03d}/SINTERO.pdf",
             "https://documenti.camera.it/leg16/resoconti/assemblea/html/sed{0:04d}/stenografico.pdf"),
        17: ("https://documenti.camera.it/leg17/resoconti/assemblea/html/sed{0:04d}/stenografico.pdf",),
        18: ("https://documenti.camera.it/leg18/resoconti/assemblea/html/sed{0:04d}/stenografico.pdf",),
        19: ("https://documenti.camera.it/leg19/resoconti/assemblea/html/sed{0:04d}/stenografico.pdf",)}

# The sitting legislature (15 December 2026): dati.camera.it, the weekly's
# source, has been down since 6 December, so its newest votes are read from
# the sitting records too, from the sitting after the newest one any other
# source holds (tools/it_stenografici.py --legislature 19).
CURRENT = 19


def urls(leg, sitting):
    """The addresses to try for one sitting's record, in order."""
    return [u.format(sitting) for u in URLS[leg]]
# Each legislature's last sitting on the Camera's own lists (leg16.camera.it/207,
# www.camera.it/leg17/207): 22 January 2013 and 17 January 2018.
# The 18th (15 December 2026): sitting 741 of 28 September 2022 is its last
# record at that address (742 on answer 404).
LAST = {16: 739, 17: 905, 18: 741, 19: 9999}
END = {16: "2013-03-14", 17: "2018-03-22", 18: "2022-10-12", 19: None}
START = {16: "2008-04-29", 17: "2013-03-15", 18: "2018-03-23", 19: "2022-10-13"}


def in_term(leg, date):
    """Whether a record's printed date falls inside its legislature. The
    Camera serves the 19th's sitting 9 (10 November 2022) at the 18th's
    address for sitting 9 (found 16 December 2026), so the address alone
    does not say which legislature a record is."""
    if not date:
        return False
    return START[leg] <= date and (END[leg] is None or date <= END[leg])

LETTERS = {"F": "aye", "C": "no", "A": "abstain", "M": "mission", "V": "secret",
           "T": "present", "P": "present"}
OUTCOMES = {"appr": "Approvata", "resp": "Respinta", "annu": "Annullata", "manc": "Mancanza del numero legale"}
MONTHS = {m: i for i, m in enumerate(
    "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split(), 1)}

_WORD = re.compile(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="[\d.]+">(.*?)</word>')
_LIST = re.compile(r"(INDICE )?ELENCO N\. ?\d+ DI \d+ [-(]? ?\(?VOTAZIONI DAL N\. ?(\d+) AL N\. ?(\d+)")
_HEADER = re.compile(r"SEDUTA\s+(?:[A-Z]+\s+)?DE?I?(?:L(?:L['’])?|\s+[A-ZÌ]+)\s*(\d{1,2}|1[O°oº])\s+([A-Z]+)\s+(\d{4})"
                     r"\s*[—–-]\s*N\s*\.\s*(\d+)")


# --- words ---------------------------------------------------------------------------

def pages_of(bbox):
    """[[(xmin, y, xmax, text), ...] per page] from `pdftotext -bbox`."""
    out = []
    for chunk in bbox.split("<page ")[1:]:
        out.append([(float(a), float(b), float(c), html.unescape(t))
                    for a, b, c, t in _WORD.findall(chunk)])
    return out


def _split(word):
    """A run of letters printed as one word ('FCFFCFFF-----', on a page set in
    another font) as its single letters: the grid's are evenly spaced."""
    x0, y, x1, text = word
    step = (x1 - x0) / len(text)
    return [(x0 + i * step, y, x0 + (i + 1) * step, c) for i, c in enumerate(text)]


def rows_of(words, tolerance=4.0):
    """Words grouped into printed lines, top to bottom, each left to right."""
    lines = []
    for w in sorted(words, key=lambda w: (w[1], w[0])):
        if lines and abs(lines[-1][0][1] - w[1]) <= tolerance:
            lines[-1].append(w)
        else:
            lines.append([w])
    return [sorted(line) for line in lines]


def _text(words):
    return " ".join(w[3] for w in words)


def _kind(lines):
    """('index' | 'grid', first vote, last vote) of a page, or None."""
    for line in lines:
        hit = _LIST.search(_text(line))
        if hit:
            return ("index" if hit.group(1) else "grid"), int(hit.group(2)), int(hit.group(3))
    return None


def sitting_header(text):
    """(ISO date, sitting number) from the running header, or (None, None).
    A header with a misprinted month ("LULGIO", 16th, sitting 496) is passed
    over for the next page's."""
    hit = next((h for h in _HEADER.finditer(text or "") if h.group(2).lower() in MONTHS), None)
    if not hit:
        return None, None
    day = int(re.sub(r"[O°oº]$", "", hit.group(1)))
    return ("{0}-{1:02d}-{2:02d}".format(hit.group(3), MONTHS[hit.group(2).lower()], day),
            int(hit.group(4)))


# --- the index ------------------------------------------------------------------------

_COUNTS = ("Pres", "Vot", "Ast", "Magg", "Fav", "Contr", "Miss")


def parse_index(lines):
    """{number: {label, secret, outcome, Pres, Vot, Ast, Magg, Fav, Contr,
    Miss}} of one index page. A figure belongs to the heading it is printed
    under (both are right-aligned); a blank figure is None."""
    head = next((ln for ln in lines if {"Pres", "Vot", "Fav", "Contr"} <= {w[3] for w in ln}), None)
    if not head:
        return {}
    cols = {w[3]: w[2] for w in head if w[3] in _COUNTS}
    left = min(w[0] for w in head if w[3] == "Pres") - 6
    out = {}
    for line in lines:
        if line[0][1] <= head[0][1]:
            continue
        num = line[0][3]
        if not num.isdigit() or line[0][0] > 100 or len(line) < 3 or \
                not re.match(r"^(Nom|Seg|Pal)", line[1][3]):
            continue
        rec = {c: None for c in _COUNTS}
        label = []
        rec["secret"] = line[1][3].lower().startswith("seg")
        rec["outcome"] = None
        for w in line[2:]:
            if w[0] < left and not (w[3].isdigit() and w[2] > left):
                label.append(w[3])
            elif w[3].isdigit():
                name = min(cols, key=lambda c: abs(cols[c] - w[2]))
                # 'Fav' is narrower than its figures, 'Miss' right of them.
                if abs(cols[name] - w[2]) <= 12 and rec[name] is None:
                    rec[name] = int(w[3])
            elif re.match(r"^[A-Z][a-z]+\.?$", w[3]):
                rec["outcome"] = OUTCOMES.get(w[3].lower()[:4], w[3])
        rec["label"] = " ".join(label)
        out[int(num)] = rec
    return out


# --- the grid -------------------------------------------------------------------------

def parse_grid(lines, first, last):
    """[(printed name, {vote number: letter or None})] of one grid page."""
    head = next((ln for ln in lines if [w[3] for w in ln].count("DEPUTATI") == 2), None)
    if not head:
        return []
    n = last - first + 1
    starts = [w[0] for w in head if w[3] == "DEPUTATI"]
    # The column numbers: on the heading's line or within two lines of it (a
    # vote above 9 prints its tens above its units; from 2017 both are lower).
    top = head[0][1]
    digits = [c for line in lines for w in line if abs(w[1] - top) <= 14 and re.match(r"^\d+$", w[3])
              for c in _split(w)]
    body = max([w[1] for w in digits] + [top]) + 4
    blocks = []
    for i, x in enumerate(starts):
        hi = starts[i + 1] if i + 1 < len(starts) else 1e9
        cols = sorted((w[0] + w[2]) / 2 for w in digits if x < w[0] < hi)
        # A two-digit heading prints its tens on the same line or the one above.
        uniq = []
        for c in cols:
            if not uniq or c - uniq[-1] > 4:
                uniq.append(c)
        blocks.append(uniq)
    if any(len(b) < n for b in blocks):
        return []
    split = blocks[0][-1] + 3
    out = []
    for line in lines:
        if line[0][1] <= body:
            continue
        for side, cols in enumerate(blocks):
            part = [w for w in line if (w[0] < split) == (side == 0)]
            part = [c for w in part for c in (
                _split(w) if w[0] >= cols[0] - 5 and re.match(r"^[FCAMVTPX-]{2,}$", w[3]) else [w])]
            name, cells = _assign(part, cols, n, first, 0.0)
            if name and not any(cells.values()):
                shift = _shift(part, cols, n)
                if shift:
                    name, cells = _assign(part, cols, n, first, shift)
            if name:
                printed = " ".join(name)
                if re.search(r"[A-ZÀ-Ý]{2}", printed) and not re.search(r"[a-z]{3}|\d|€", printed):
                    out.append((printed, {first + i: cells.get(first + i) for i in range(n)}))
    return out


def _assign(part, cols, n, first, shift):
    """(name words, {vote: letter}) of one row's half, its letters read
    `shift` points to the right of where they are printed."""
    name, cells = [], {}
    for w in part:
        mid = (w[0] + w[2]) / 2 - shift
        near = min(range(len(cols)), key=lambda i: abs(cols[i] - mid))
        if len(w[3]) == 1 and w[3] in "FCAMVTPX" and abs(cols[near] - mid) <= 4:
            if near < n:
                cells[first + near] = w[3]
        elif w[0] - shift < cols[0] - 5 and w[3] != "-":
            name.append(w[3])
    return name, cells


def _shift(part, cols, n=None):
    """How far a row's letters all sit off their columns, when every one is
    off by the same amount (16/674, 13 December 2026: a row whose name holds
    an accented capital, 'LUCÀ', 'LIBÈ', is printed a character cell, half a
    column, to the left), or 0.0. Read only for a row none of whose letters
    met a column. Half a column could be either way: the shift that seats
    the most letters in distinct columns wins, leftward on a tie."""
    if len(cols) < 2:
        return 0.0
    n = n or len(cols)
    step = (cols[-1] - cols[0]) / (len(cols) - 1)
    mids = [(w[0] + w[2]) / 2 for w in part
            if len(w[3]) == 1 and w[3] in "FCAMVTPX-" and (w[0] + w[2]) / 2 > cols[0] - step]
    if len(mids) < 2:
        return 0.0
    offs = sorted(abs(min((m - c for c in cols), key=abs)) for m in mids)
    d = offs[len(offs) // 2]
    if not 4 < d <= step / 2 + 1 or any(abs(o - d) > 1.5 for o in offs):
        return 0.0

    def seated(s):
        taken = set()
        for m in mids:
            near = min(range(len(cols)), key=lambda i: abs(cols[i] - (m - s)))
            if abs(cols[near] - (m - s)) <= 1.5 and near < n:
                taken.add(near)
        return len(taken)
    return max((-d, d), key=seated)


def parse_annex(bbox):
    """(votes {number: index record + 'cells' {printed name: letter}},
    notes [str]) of one sitting's vote annex."""
    votes, notes = {}, []
    for words in pages_of(bbox):
        lines = rows_of(words)
        kind = _kind(lines)
        if not kind:
            continue
        what, first, last = kind
        if what == "index":
            for num, rec in parse_index(lines).items():
                rec["cells"] = {}
                votes[num] = rec
            continue
        grid = parse_grid(lines, first, last)
        if not grid:
            notes.append("grid of votes {0} to {1} unreadable".format(first, last))
        for name, cells in grid:
            for num, letter in cells.items():
                if num in votes:
                    votes[num]["cells"][name] = letter
    return votes, notes


def adds_up(rec):
    """True when the grid's column equals the printed totals."""
    cells = [c for c in rec["cells"].values() if c]
    n = lambda letter: cells.count(letter)  # noqa: E731
    if rec["secret"]:
        return n("V") + n("A") == rec["Pres"] or n("V") == rec["Pres"] or n("V") == rec["Vot"]
    return (n("F") == (rec["Fav"] or 0) and n("C") == (rec["Contr"] or 0)
            and n("A") == (rec["Ast"] or 0))


ROWS = 629      # 630 deputies, less the Speaker, who is not listed


def cut_short(rec):
    """How many rows the record left out, when that alone explains a grid
    that does not add up (from 2017 a list's last page can lose its final
    names): no total exceeded, and no more votes short than names missing.
    Else 0."""
    missing = ROWS - len(rec["cells"])
    if rec["secret"] or not 0 < missing <= 12:
        return 0
    cells = list(rec["cells"].values())
    short = [(rec[total] or 0) - cells.count(letter) for letter, total in
             (("F", "Fav"), ("C", "Contr"), ("A", "Ast"))]
    return missing if min(short) >= 0 and sum(short) <= missing else 0


# --- what was voted on --------------------------------------------------------------------

_BILL = re.compile(r"\b(?:d\.?\s?d\.?\s?l|p\.?\s?d\.?\s?l|d\.\s?l|disegno di legge|proposta di legge)\.?\s*"
                   r"(?:cost\.?\s*)?(?:n\.?\s*)?(?:C\.\s*)?(\d+)([^;]*)", re.I)
_ODG = re.compile(r"\b(?:odg|o\.d\.g\.)\b.*?\b9/(\d+)", re.I)
_OWN_MATTER = re.compile(r"^\s*(?:Moz|Ris|Doc|Com|Dim|Calend|Inv|Prop\. (?:di )?(?:mod|canc)|Rich|Verb|"
                         r"Comunic|Relaz|Inform)", re.I)
_SUFFIX = re.compile(r"-((?:bis|ter|quater)(?:-+[B-Z])?|[B-Z])\b")


def own_bill(label):
    """'T.U. pdl 259 e abb.-B - em. 6.6' -> ('259-B', True); the committee's
    '-A' is not a reading. (None, False) when the label names no bill."""
    hit = _BILL.search(label or "")
    if hit:
        rest = re.split(r"\s-\s|-\s*odg", hit.group(2), 1)[0]
        suffix = _SUFFIX.search(rest)
        return hit.group(1) + ("-" + suffix.group(1).replace("--", "-") if suffix else ""), True
    hit = _ODG.search(label or "")
    return (hit.group(1), False) if hit else (None, False)


def subjects(votes):
    """{number: (bill number or None, inferred 0/1, title)}. The annex prints
    the bill at the first vote of a run ('Ddl 1310-A - em. 2.1') and only the
    amendment after it ('em. 2.2'), until the next matter."""
    out, bill, prefix = {}, None, None
    for num in sorted(votes):
        label = votes[num]["label"]
        own, named = own_bill(label)
        if named:
            bill, prefix = own, re.split(r"\s+-\s+", label, 1)[0]
            prefix = re.split(r"\s*-\s*odg\b", prefix, 1, flags=re.I)[0]
            out[num] = (own, 0, label)
        elif _OWN_MATTER.search(label):
            bill = prefix = None
            out[num] = (None, 0, label)
        elif own:
            # An order of the day names its bill by number alone; the run's
            # bill with that number is the same reading.
            same = bill if bill and bill.split("-")[0] == own else own
            if same != bill:
                bill, prefix = same, None
            out[num] = (same, 0, label)
        elif bill:
            out[num] = (bill, 1, "{0} - {1}".format(prefix, label) if prefix else label)
        else:
            out[num] = (None, 0, label)
    return out


_JOIN = re.compile(r"(\w)-\s+(?=[a-zà-ù])")
_ACT = re.compile(r"(?:[Dd]isegn[oi]|[Pp]ropost[ae]) di legge((?:(?!A\.\s?C\.).){12,1200}?)"
                  r"\(A\.\s?C\.[\s:]*([^)]{1,200})\)")
_MOTION = re.compile(r"Mozion[ei]\s([^:]{0,900}?1-\d{3,6}[^:]{0,80}?)(?::|concernent[ei])\s*([^()]{10,400})\(")
_NOT_TITLE = re.compile(r"\((?:Approvat|Già approvat|Modificat|Presentat|Rinviat|Articolo|Collegat|Testo risult)[^()]*\)?", re.I)


def index_titles(text):
    """({bill number: title}, [(the motions' numbers, subject)]) from the
    sitting's own index (`pdftotext`, reading order, its first pages)."""
    flat = re.sub(r"\.{4,}[\s\d,]*", " ", text or "")
    flat = _JOIN.sub(r"\1", re.sub(r"\s+", " ", flat))
    bills = {}
    for hit in _ACT.finditer(flat):
        title = _NOT_TITLE.sub(" ", hit.group(1))
        # 'S. 1082 - Senatori X ed altri: <title>', ': Fucci; Grillo ed altri: <title>'
        parts = [p for p in re.split(r":\s+", title) if len(p.strip()) > 12]
        if not parts:
            continue
        title = parts[-1] if len(parts) > 1 else parts[0]
        title = re.sub(r"\s+", " ", title).strip(" .;,-–:")
        for number in re.findall(r"\d+", hit.group(2)):
            if len(title) > 12 and len(number) <= 4:
                bills.setdefault(number, title[:600])
    motions = [(hit.group(1), re.sub(r"\s+", " ", hit.group(2)).strip(" .;,")[:300])
               for hit in _MOTION.finditer(flat)]
    return bills, motions


def motion_subject(label, motions):
    """The subject the sitting's index gives a motion the label names by
    number ('Moz. Di Pietro e a 1-336' in 'Mozioni Di Pietro ... n. 1-00336')."""
    for number in re.findall(r"\b1-(\d+)", label or ""):
        for text, subject in motions:
            if re.search(r"\b1\s?-\s?0*{0}\b".format(int(number)), text):
                return subject
    return None


# --- names -----------------------------------------------------------------------------

def tokens(name):
    text = unicodedata.normalize("NFKD", name or "")
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r"['’`´]", "", text).replace("-", " ").upper()
    return [t for t in re.split(r"\s+", text) if t]


_PARTICLES = {"DE", "DI", "DEL", "DELLA", "DELLO", "DEGLI", "DAL", "DALLA", "LA", "LO", "LI", "DA", "VAN", "VON"}


def _printed(name):
    return re.sub(r"\s+", " ", re.sub(r"['`´]", "’", name or "")).strip().upper()


class Deputies:
    """Printed names ('BERNINI MASSIMILIANO', 'ABRIGNANI') -> Camera IDs, for
    one legislature. The surname is the end of the full name; a given name
    is printed only where two share a surname. A date settles two fits only
    when just one of them was in office."""

    def __init__(self, leg, path=DEPUTIES):
        with open(path, encoding="utf-8") as fh:
            rows = json.load(fh)[str(leg)]
        self.rows = {r[0]: r for r in rows}
        self.alias, self.names = {}, []
        for r in rows:
            for printed in r[4:]:
                self.alias[_printed(printed)] = r[0]
            self.names.append((r[0], tokens(r[1])))

    @staticmethod
    def _fits(printed, full):
        """Printed = the last k words of the full name, then given names; the
        last printed word may be cut ('ANTO.')."""
        for k in range(1, len(full) + 1):
            surname, given = full[-k:], full[:-k]
            if len(printed) < k:
                break
            if given and given[-1] in _PARTICLES:
                continue            # 'POLI' is not 'De Poli', nor 'LUCA' 'De Luca'
            head, rest = printed[:k], list(printed[k:])
            if head != surname:
                if k != len(printed) or head[:-1] != surname[:-1] or not (
                        head[-1].endswith(".") and surname[-1].startswith(head[-1][:-1])):
                    continue
            if all(any(g == t or (t.endswith(".") and g.startswith(t[:-1])) for g in given) for t in rest):
                return True
        return False

    def resolve(self, printed, date=None):
        toks = tokens(printed)
        if _printed(printed) in self.alias:
            return self.alias[_printed(printed)]
        hits = [cid for cid, full in self.names if self._fits(toks, full)]
        if len(hits) > 1 and date:
            hits = [c for c in hits if (self.rows[c][2] or "") <= date <= (self.rows[c][3] or "9999")]
        return hits[0] if len(hits) == 1 else None

    def name(self, cid):
        return self.rows[cid][1]

    def last_day(self, cid, leg):
        if END[leg] is None:                  # the sitting legislature
            return self.rows[cid][3]
        return min(self.rows[cid][3] or END[leg], END[leg])
