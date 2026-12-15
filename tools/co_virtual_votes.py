"""Colombia: the Cámara's plenary votes from the virtual sittings of 2020-2022,
read from the Gaceta del Congreso actas that print them.

WHAT THE ACTAS HOLD (15 December 2026, Gacetas 115, 118, 290, 347 and 519
of 2022). While the Cámara sat virtually it voted through an online form,
not the electronic board. Its acta prints, as scanned pictures, the form's
export for each vote ("VOTACIONES 30 DÍAS ... nombreVotacion"): one row a
member, numbered, with the time, the member's camara.gov.co address, the
sitting, the vote's number and title, and SI or NO. Members who could not
use the form voted aloud, and the acta's TEXT (it has a text layer) names
them in the Secretary's announcement, with the counts:

    Se cierra el registro y la votación es como sigue:
    Por el Sí manuales los siguientes votos:
    Katherine Miranda vota Sí
    ... para un total por el Sí de 4 votos manuales y 15 electrónicos,
    para un total por el Sí de 19 votos.
    Por el No ... 28 votos manuales y 78 electrónicos, para un total por el
    No de 106 votos.

The hand-kept sheet printed after the export repeats the manual votes with
an X in a column the OCR does not keep reliably; the text is read instead.

THE RULE: NOTHING IS GUESSED. A vote is stored only when
  * the form rows read by OCR (one per address, a row printed twice by
    overlapping pictures counted once) give, side by side, exactly the
    electronic counts the Secretary announced,
  * the manual names read from the text are as many as the manual counts
    announced, and each side's manual plus electronic count is its total,
  * every address and every name resolves to ONE representative of the
    roster of that term (config/co_former_members.yaml, from Wikipedia's
    lists of the Congress), no one twice. An address that resolves to no
    one, when it is the only one, is Chris's one-member-unknown rule: stored
    with an asterisk note. Two or more: not stored.
Everything else is listed in co_registers with the reason, as the board
registers are (tools/co_camara_ocr.py).

PAIRING. The text's announcements and the export's votes are paired in
order: each announcement takes the next export vote, by its number, whose
electronic counts are the announced ones. An announcement no export vote
fits (the Secretary misadded: Gaceta 118 of 2022 prints a correction note)
is a gap.
"""

from __future__ import annotations

import difflib
import json
import os
import re
import unicodedata
from collections import Counter, OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FORMER = os.path.join(ROOT, "config", "co_former_members.yaml")

EMAIL_MIN = 0.78         # difflib ratio an address needs against a member's address forms
EMAIL_MARGIN = 0.08      # ... and its lead over the next member
NAME_MIN = 0.80          # per word, a spoken name against a roster name

MONTHS = {"ene": 1, "feb": 2, "mar": 3, "abr": 4, "may": 5, "jun": 6, "jul": 7, "ago": 8,
          "sep": 9, "set": 9, "oct": 10, "nov": 11, "dic": 12}

# A form row: "36. 24 mar 2021 16:37:24 hector.vergara(Ycamara.gov.co Sesión
# Ordinaria del día miércoles 24 de marzo de 20... 1. PL.067-20- impedimento
# HR Zuleta NO". The OCR runs the words together ("24mar202116:3836
# alfredocuelloGcamaragowco SesiónOrdinariadeldia...").
_CAMARA = re.compile(r"c\s*[ae]\s*m\s*[aeo]\s*r\s*[ae]\s*[.,]?\s*g\s*o", re.I)
_SITTING = re.compile(r"Ses[il1][oó0]n", re.I)
_ROW_DATE = re.compile(r"(\d{1,2})\s*([a-zA-Z]{3})[a-z]*\s*(?:2\s*0\s*2\s*(\d)|z?0?2(\d))", re.I)
_TIME = re.compile(r"(\d{1,2}):?(\d{2}):?(\d{2})")
_VOTE_NO = re.compile(r"(?:de\s*2\s*0(?!\s*\d\d)|\bH\s*o\s*r?)\s*[.…·,]*[\s.\-—_|“\"'ñ]*?(?:(\d{1,2})\s*[.,:]\s*)?([A-Za-zÁÉÍÓÚáéíóúñ].*)$")
_SIDE = re.compile(r"^(s[iíl1t]|n[o0])$", re.I)
_LEAD = re.compile(r"^\W{0,3}(\d{1,3})\s*[.,]?\s")


def fold(text):
    norm = unicodedata.normalize("NFKD", text or "")
    plain = "".join(ch for ch in norm if not unicodedata.combining(ch)).lower()
    return " ".join(re.findall(r"[a-z]+", plain))


def parse_form_row(line):
    """{n, date, local, k, title, side} from one export row, or None."""
    cam = _CAMARA.search(line)
    sit = _SITTING.search(line)
    if not cam or not sit or sit.start() < cam.start():
        return None
    head = line[:cam.start()]
    times = list(_TIME.finditer(head))
    email = head[times[-1].end():] if times else head
    local = re.sub(r"[^a-z]", "", fold(email).replace(" ", ""))
    if len(local) < 5:
        return None
    tail = line[sit.start():]
    vote = None
    for vote in _VOTE_NO.finditer(tail):
        pass
    if not vote:
        return None
    k = int(vote.group(1)) if vote.group(1) else None
    rest = vote.group(2)
    words = re.findall(r"[A-Za-zÍíÑñ0-9]+", rest)
    side, cut = None, None
    for i in range(len(words) - 1, max(len(words) - 4, -1), -1):
        if _SIDE.match(words[i]):
            side = "yes" if words[i][0] in "sS" else "no"
            cut = i
            break
    if side is None:
        return None
    title = " ".join(words[:cut])
    date = None
    d = _ROW_DATE.search(head)
    if d:
        mon = MONTHS.get(d.group(2).lower()[:3])
        year = d.group(3) or d.group(4)
        if mon and year:
            date = "202{0}-{1:02d}-{2:02d}".format(year, mon, int(d.group(1)))
    lead = _LEAD.match(line)
    return {"n": int(lead.group(1)) if lead else None, "date": date, "local": local, "k": k,
            "title": title, "side": side}


def form_votes(texts):
    """[{k, date, title, rows: {local: side}, clash: [locals]}] in the order
    the export prints them. A row printed twice (overlapping pictures) counts
    once; an address read with both sides is a clash."""
    votes = OrderedDict()
    for page, text in texts:
        rows = [r for r in (parse_form_row(line.strip()) for line in (text or "").splitlines()) if r]
        # A picture is the export filtered to one vote: its rows' commonest
        # vote number is every row's (a number the OCR lost or misread).
        ks = Counter(r["k"] for r in rows if r["k"] is not None)
        if not ks:
            continue
        k, seen = ks.most_common(1)[0]
        if seen < 2 and len(ks) > 1:
            continue
        for row in rows:
            row["k"] = k
            v = votes.setdefault(row["k"], {"k": row["k"], "dates": Counter(), "titles": Counter(),
                                            "rows": {}, "numbers": {}, "clash": set(), "pages": []})
            if row["date"]:
                v["dates"][row["date"]] += 1
            if row["title"]:
                v["titles"][row["title"]] += 1
            if page not in v["pages"]:
                v["pages"].append(page)
            have = v["rows"].get(row["local"])
            if have and have != row["side"]:
                v["clash"].add(row["local"])
            v["rows"][row["local"]] = row["side"]
            if row["n"] is not None:
                v["numbers"].setdefault(row["n"], set()).add(row["local"])
    out = []
    for v in votes.values():
        v["date"] = v["dates"].most_common(1)[0][0] if v["dates"] else None
        v["title"] = v["titles"].most_common(1)[0][0] if v["titles"] else ""
        out.append(v)
    return out


# --- the roster of a term -------------------------------------------------------

PARTICLES = {"de", "del", "la", "las", "los", "y", "san"}


def term_of(date):
    """'2021-03-24' -> '2018-2022' (terms run 20 July to 19 July)."""
    y, md = int(date[:4]), date[5:]
    start = y if md >= "07-20" else y - 1
    start -= (start - 2010) % 4
    return "{0}-{1}".format(start, start + 4)


def ocr_plain(text):
    """Letters the OCR confuses in these exports made one ('carrillo' read
    'camillo', 'barraza' 'bamaza', 'luis' 'luls')."""
    for a, b in (("rr", "m"), ("rn", "m"), ("nn", "m"), ("ll", "l"), ("l", "i"), ("j", "i"), ("y", "i"),
                 ("vv", "w"), ("z", "s")):
        text = text.replace(a, b)
    return text


def words_of(name):
    return [w for w in fold(name).split() if w not in PARTICLES]


SECONDARY = 0.10          # what an address form other than given name + first surname costs


def address_forms(name):
    """{form: cost}: the addresses a member could have, letters only. The
    Cámara's are given name and first surname ('jose.lopez' for José Daniel
    López Jiménez); any other pair of the name's words costs SECONDARY (José
    Luis Correa López is 'jose.correa', not 'jose.lopez')."""
    forms = {}

    def add(form, cost):
        for f in (form, ocr_plain(form)):
            forms[f] = min(cost, forms.get(f, 1.0))

    plain = words_of(name)
    if len(plain) >= 4:
        firsts = {plain[-2]}
    elif len(plain) == 3:
        firsts = {plain[1], plain[2]}
    else:
        firsts = set(plain[1:])
    for w in (plain, fold(name).split()):
        for i in range(len(w)):
            for j in range(i + 1, len(w)):
                tail = w[j] + (w[j + 1] if j + 1 < len(w) and w[j] in PARTICLES else "")
                cost = 0.0 if i == 0 and w[j] in firsts else SECONDARY
                add(w[i] + tail, cost)
                if j + 1 < len(w):
                    add(w[i] + tail + w[j + 1][0], cost)
    return forms


class TermRoster:
    """The Cámara of one term: names from config/co_former_members.yaml, each
    with the address forms its member could have (given name and a surname,
    run together, as camara.gov.co spells them: 'alejandro.chacon')."""

    def __init__(self, names, keys=None):
        self.names = sorted(set(names))
        self.keys = keys or {}
        self.forms = {}
        for name in self.names:
            self.forms[name] = address_forms(name)
        self._cache = {}

    def key(self, name):
        from tools.co_rollcalls import name_key
        return self.keys.get(name) or name_key("camara", name)

    def by_address(self, local):
        """The member an address (letters only, as the OCR read it) belongs to, or None."""
        if local in self._cache:
            return self._cache[local]
        self._cache[local] = hit = self._address(local)
        return hit

    def scores(self, local):
        """[(score, name)], best first."""
        # The read may carry the row's date in front ('amarzozisanjosepinedog')
        # and the '@' as a letter or two behind.
        reads = set()
        heads = range(0, len(local) - 11) if len(local) > 16 else (0,)
        for h in heads:
            for t in range(3):
                r = local[h:len(local) - t]
                if len(r) >= 5:
                    reads.update((r, ocr_plain(r)))
        best = []
        for name, forms in self.forms.items():
            top = 0.0
            for f, cost in forms.items():
                for r in reads:
                    sm = difflib.SequenceMatcher(None, r, f, autojunk=False)
                    if sm.real_quick_ratio() - cost <= top or sm.quick_ratio() - cost <= top:
                        continue
                    top = max(top, sm.ratio() - cost)
            best.append((top, name))
        best.sort(reverse=True)
        return best

    def _address(self, local):
        best = self.scores(local)
        top = best[0] if best else (0, None)
        # The runner-up is another MEMBER (two spellings of one name are one).
        second = next((r for r, n in best[1:] if self.key(n) != self.key(top[1])), 0)
        return top[1] if top[0] >= EMAIL_MIN and top[0] - second >= EMAIL_MARGIN else None

    def by_name(self, spoken):
        """The member a spoken name ('Katherine Miranda', 'Crisanto Piso')
        names: every word of it close to a different word of one member's
        name, and of no other member's."""
        said = words_of(spoken)
        if len(said) < 2:
            return None
        fits = []
        for name in self.names:
            have = words_of(name)
            used, ok = set(), True
            for w in said:
                best = max(((difflib.SequenceMatcher(None, w, h).ratio(), i) for i, h in enumerate(have)
                            if i not in used), default=(0, None))
                if best[0] < NAME_MIN:
                    ok = False
                    break
                used.add(best[1])
            if ok:
                fits.append(name)
        return fits[0] if len(fits) == 1 else None


_NAMED = re.compile(r"\bRepresentantes?\b(?:\s+a\s+la\s+C[aá]mara)?\s*:?\s*((?:[A-ZÁÉÍÓÚÑ][\w’'\-]+\.?,?\s+(?:y\s+|de\s+|del\s+)?){2,}"
                    r"(?:[A-ZÁÉÍÓÚÑ][\w’'\-]+(?:,\s*|\s+y\s+|\s+)?)*)")


def names_in_text(text):
    """Full names the acta gives Representatives ('Intervención del Honorable
    Representante Faber Alberto Muñoz Cerón', 'Autores: Representantes A, B, y
    los Senadores ...'): the roster's list from Wikipedia lacks some."""
    flat = re.sub(r"\s*\n\s*", " ", re.sub(r"=== page \d+ ===\n[^\n]*\n", " ", text or ""))
    flat = flat.replace("- ", "-")
    out = set()
    for hit in _NAMED.finditer(flat):
        for part in re.split(r",\s*|\s+y\s+", hit.group(1)):
            part = re.split(r"\.\s", part + " ")[0]
            words = [w for w in part.strip(" .").split() if w]
            if any(len(w) > 2 and w.isupper() for w in words):
                continue
            if 3 <= len(words) <= 6 and all(w[0].isupper() or w.lower() in PARTICLES for w in words):
                if not set(fold(part).split()) & NOT_NAMES:
                    out.add(" ".join(words))
    return out


NOT_NAMES = {"senadores", "senador", "camara", "representantes", "representante", "ley", "proyecto",
             "honorable", "honorables", "congreso", "comision", "gaceta", "plenaria", "secretario",
             "presidente", "presidenta", "general", "doctor", "doctora", "ministro", "ministra"}


def load_roster(conn, date, text=None):
    """The TermRoster for the term holding date, keyed on stored members where
    one fits (soft_key: one name's words all in the other's), with the full
    names the acta's own text gives Representatives."""
    import yaml
    from tools.co_chamber import soft_key
    with open(FORMER, encoding="utf-8") as fh:
        terms = yaml.safe_load(fh)
    term = terms.get(term_of(date)) or {}
    names = [n for party in (term.get("camara") or {}).values() for n in party]
    known = [soft_key(n) for n in names]
    for extra in sorted(names_in_text(text)):
        mine = soft_key(extra)
        if not any(len(mine & k) >= 2 for k in known):
            names.append(extra)
            known.append(mine)
    stored = []
    if conn is not None:
        stored = [(k, soft_key(n)) for k, n in conn.execute(
            "SELECT member_key, name FROM co_members WHERE chamber='camara'")]
    keys = {}
    for name in names:
        mine = soft_key(name)
        fits = {k for k, theirs in stored if min(len(mine), len(theirs)) >= 3 and (mine <= theirs or theirs <= mine)}
        if len(fits) == 1:
            keys[name] = fits.pop()
    return TermRoster(names, keys)


# --- the Secretary's announcements --------------------------------------------------

_OPEN = re.compile(r"(?:votaci[oó]n|resultado)\s+(?:final\s+)?(?:es|fue|queda)\s+(?:como\s+sigue|la\s+siguiente)|"
                   r"(?:se\s+cierra\s+el\s+registro)", re.I)
_CLOSE = re.compile(r"ha\s+sido\s+(?:aprobad|negad|aceptad|rechazad|archivad)|Se[nñ]or[a]?\s+President|"
                    r"Publicaci[oó]n|Direcci[oó]n\s+de\s+(?:la\s+)?Presidencia|Intervenci[oó]n\s+del?|"
                    r"aprobad[oa]s?\s+(?:el|la|los|las)\s|neg(?:ado|ada)\s+(?:el|la)\s", re.I)
_PAGE = re.compile(r"=== page \d+ ===\n[^\n]*\n?")
_SIDE_HEAD = re.compile(r"^\W*(?:Por\s+el\s+(S[ÍI]|NO)\b|Manuales\s+votaron|Votaron\s+manual)", re.I)
_SIDE_ANY = re.compile(r"por\s+el\s+(s[íi]|no)\b", re.I)
WORD_NUM = {"un": 1, "uno": 1, "una": 1, "ningún": 0, "ningun": 0, "ninguno": 0, "ninguna": 0, "cero": 0,
            "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5}
_NUM = r"(\d{1,3}|un|uno|una|ning[uú]n|ninguno|ninguna|cero|dos|tres|cuatro|cinco)"
_ELECTRONIC = re.compile(_NUM + r"\s+(?:votos?\s+)?electr[oó]nic", re.I)
_MANUAL_N = re.compile(_NUM + r"\s+(?:votos?\s+)?manual|manuales\s+de\s+(\d{1,3})", re.I)
_TOTAL_N = re.compile(r"total\s+(?:de\s+)?(?:votos\s+)?(?:por\s+el\s+(?:s[íi]|no)\s+)?(?:de\s+)?(\d{1,3})", re.I)
DEBUG = False
NOT_A_NAME = {"por", "el", "votos", "voto", "manuales", "manual", "total", "para", "los", "siguientes",
              "representantes", "votaron", "electronicos", "electronico", "secretario", "presidente",
              "presidenta", "registro", "votacion", "senor", "senora", "doctor", "doctora", "si", "no",
              "general", "repito", "falta", "quien", "cierra", "abre", "esta", "ya"}


def _num(text):
    text = text.lower()
    return WORD_NUM[text] if text in WORD_NUM else int(text)


def _spoken_name(line):
    """'Betty Zorro vota S í, para un total ...' -> 'Betty Zorro'; None when the line names no one."""
    line = re.split(r",|\bvota\b|\bV\s?ota\b|\bpara\b|\bya\s+est|\d", line, maxsplit=1)[0]
    line = re.sub(r"[^\wÁÉÍÓÚÜÑáéíóúüñ'’\- ]", " ", line).strip()
    words = line.split()
    if not 2 <= len(words) <= 6:
        return None
    if set(fold(line).split()) & NOT_A_NAME:
        return None
    if not all(w[0].isupper() or w.lower() in PARTICLES for w in words):
        return None
    return line


def announcements(text):
    """[{yes: {manual: [names], electronic, total, manual_n}, no: {...}, at}] in
    the order the acta prints them."""
    flat = _PAGE.sub("\n", text or "")
    out = []
    starts = []
    for m in _OPEN.finditer(flat):
        if starts and m.start() - starts[-1] < 200:
            continue                     # "Se cierra el registro y la votación es como sigue"
        starts.append(m.end())
    for n, start in enumerate(starts):
        end = starts[n + 1] if n + 1 < len(starts) else len(flat)
        close = _CLOSE.search(flat, start, end)
        block = flat[start:close.start() if close else min(end, start + 4000)]
        if not _ELECTRONIC.search(block):
            continue
        sides = {"yes": None, "no": None}
        segs, cur = [], []
        for line in block.splitlines():
            if _SIDE_HEAD.match(line) and cur:
                segs.append(cur)
                cur = []
            cur.append(line)
        if cur:
            segs.append(cur)
        ok = True
        for seg in segs:
            if DEBUG:
                print("SEG", seg[:3], "...", seg[-2:])
            body = " ".join(seg)
            said = {("yes" if m.group(1).lower().startswith("s") else "no") for m in _SIDE_ANY.finditer(body)}
            votes_said = {("yes" if re.search(r"vota\s+s", l, re.I) else "no")
                          for l in seg if re.search(r"\bv\s?ota\s+(s|no)", l, re.I)}
            side = said or votes_said
            if len(side) != 1:
                if _ELECTRONIC.search(body) or any(_spoken_name(l) for l in seg[1:]):
                    ok = False
                continue
            side = side.pop()
            if sides[side] is not None:
                ok = False
                break
            el = list(_ELECTRONIC.finditer(body))
            tot = list(_TOTAL_N.finditer(body))
            man = list(_MANUAL_N.finditer(body))
            names = []
            for i, line in enumerate(seg):
                first = re.sub(r"^\W*(?:Por\s+el\s+(?:S[ÍI]|NO)\b\W*(?:manuales?\W*)?(?:votaron\s+manualmente\W*)?"
                               r"(?:los\s+siguientes\s+votos\W*)?|Manuales\s+votaron\W*)", "", line, flags=re.I)
                name = _spoken_name(first)
                if name:
                    names.append(name)
            sides[side] = {"manual": names,
                           "electronic": _num(el[-1].group(1)) if el else None,
                           "total": int(tot[-1].group(1)) if tot else None,
                           "manual_n": (_num(man[-1].group(1)) if man[-1].group(1) else int(man[-1].group(2)))
                           if man else None}
        if ok and sides["yes"] and sides["no"]:
            out.append({"yes": sides["yes"], "no": sides["no"], "at": start})
    return out


# --- settling and storing ----------------------------------------------------------

def side_counts(ann_side):
    """(manual names, electronic, total) with the missing figure worked out
    from the other two, or None when they do not agree."""
    names = list(OrderedDict.fromkeys(ann_side["manual"]))
    m, e, t = ann_side["manual_n"], ann_side["electronic"], ann_side["total"]
    if m is None:
        m = len(names)
    if m != len(names):
        return None
    if e is None and t is not None:
        e = t - m
    if t is None and e is not None:
        t = e + m
    if e is None or t is None or e < 0 or e + m != t:
        return None
    return names, e, t


def electronic(vote, roster):
    """({member: side}, [unresolved address sides]) from an export vote, or
    (None, reason) when one member is read with both sides."""
    got, unknown = {}, []
    for local, side in vote["rows"].items():
        name = roster.by_address(local)
        if name is None:
            unknown.append(side)
        elif got.get(name, side) != side:
            return None, "{0} read with both sides".format(name)
        else:
            got[name] = side
    return got, unknown


def settle(vote, ann, roster):
    """({member key: 'yes'/'no'}, note) or (None, reason)."""
    yes, no = side_counts(ann["yes"]), side_counts(ann["no"])
    if not yes or not no:
        return None, "the announced counts do not add up: {0}".format(
            json.dumps({k: {x: ann[k][x] for x in ("manual_n", "electronic", "total")} for k in ("yes", "no")}))
    elec, unknown = electronic(vote, roster)
    if elec is None:
        return None, unknown
    short = 0
    for side, (_n, e, _t) in (("yes", yes), ("no", no)):
        read = sum(1 for s in elec.values() if s == side) + unknown.count(side)
        if read > e or read < e - 1:
            return None, "export rows {0} {1}, announced {2} electronic".format(read, side, e)
        short += e - read
    if len(unknown) + short > 1:
        return None, "{0} address(es) match no one representative, {1} row(s) not read".format(len(unknown), short)
    votes = {roster.key(n): s for n, s in elec.items()}
    for side, (names, _e, _t) in (("yes", yes), ("no", no)):
        for spoken in names:
            name = roster.by_name(spoken)
            if name is None:
                return None, "manual voter '{0}' matches no one representative".format(spoken)
            key = roster.key(name)
            if key in votes:
                return None, "manual voter '{0}' also in the export".format(spoken)
            votes[key] = side
    note = None
    if unknown or short:
        note = ("* one member's vote unknown, the others trusted: the export (read by OCR) {0}; "
                "{1} Sí, {2} No announced").format(
                    "has an address that matches no one representative" if unknown else "lacks one row",
                    yes[2], no[2])
    return votes, note


_BILL = re.compile(r"\bP\s*[AL1I]?\s*[L1I]?\s*[EO0]?\s*[.\-]?\s*([0-9OoSIl]{2,4})\s*[-/ ]?\s*([0-9OoSIl]{2})\b")


def bill_of(title):
    """'PLO67 20 Impedimento' -> 'camara/2020/67' (the OCR reads 0 as O, 5 as S)."""
    from tools.co_rollcalls import bill_key
    hit = _BILL.search(title or "")
    if not hit:
        return None
    fix = str.maketrans("OoSIl", "00511")
    number, year = hit.group(1).translate(fix), hit.group(2).translate(fix)
    if not (number.isdigit() and year.isdigit()):
        return None
    return bill_key("{0}/{1}".format(int(number), 2000 + int(year)), "camara")


def read_counts(vote, roster):
    """(yes, no) the export's rows give, each member once."""
    if "counts" not in vote:
        elec, unknown = electronic(vote, roster)
        sides = list(elec.values()) + unknown if elec is not None else list(vote["rows"].values())
        vote["counts"] = (sides.count("yes"), sides.count("no"))
    return vote["counts"]


def pair(votes, anns, roster=None):
    """[(export vote or None, announcement)]: each announcement takes the next
    export vote whose rows give its electronic counts exactly (or, when none
    does, the next vote by number, settled to a gap)."""
    out, after = [], 0
    for ann in anns:
        y, n = side_counts(ann["yes"]), side_counts(ann["no"])
        fit = None
        for i in range(after, len(votes)):
            if roster is not None:
                ry, rn = read_counts(votes[i], roster)
            else:
                rows = list(votes[i]["rows"].values())
                ry, rn = rows.count("yes"), rows.count("no")
            if y and n and abs(ry - y[1]) + abs(rn - n[1]) <= 3:
                fit = i
                break
        if fit is None:
            out.append((None, ann))
            continue
        out.append((votes[fit], ann))
        after = fit + 1
    return out


def store(conn, gkey, vote, votes, note, roster, today):
    from tools.co_rollcalls import _bill_areas, division_key
    from src import co_store
    dkey = division_key("camara", vote["date"], "virtual {0}".format(vote["k"]))
    for name in roster.names:
        key = roster.key(name)
        if key in votes and key not in roster.keys.values():
            conn.execute("INSERT INTO co_members (member_key, chamber, name, source, first_seen, last_seen) "
                         "VALUES (?,?,?,?,?,?) ON CONFLICT(member_key) DO UPDATE SET last_seen=excluded.last_seen",
                         (key, "camara", name, READER, today, today))
    yes = sum(1 for p in votes.values() if p == "yes")
    bill = bill_of(vote["title"])
    year, number = gkey.split("/")
    conn.execute(
        "INSERT INTO co_divisions (division_key, chamber, date, question, bill_key, yes, no, source, areas, "
        "tally_note, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?) "
        "ON CONFLICT(division_key) DO UPDATE SET yes=excluded.yes, no=excluded.no, bill_key=excluded.bill_key, "
        "source=excluded.source, tally_note=excluded.tally_note, last_seen=excluded.last_seen",
        (dkey, "camara", vote["date"], "{0}. {1}".format(vote["k"], vote["title"]), bill, yes, len(votes) - yes,
         "gaceta/{0}/{1}".format(year, number), co_store.dumps(_bill_areas(conn, bill)), note, today, today))
    conn.executemany("INSERT INTO co_votes (division_key, member_key, position) VALUES (?,?,?) "
                     "ON CONFLICT(division_key, member_key) DO UPDATE SET position=excluded.position",
                     [(dkey, m, p) for m, p in votes.items()])
    return dkey


READER = "gaceta-virtual"


def read_issue(conn, gkey, texts, text, today, log=print):
    """Settle and store an acta's virtual votes. -> (stored, not stored)."""
    votes = form_votes(texts)
    if not votes:
        return 0, 0
    votes = [v for v in votes if v["date"]]
    notes = corrections(texts)
    anns = [corrected(a, notes) for a in announcements(text)]
    if not votes:
        return 0, 0
    roster = load_roster(conn, votes[0]["date"], text)
    stored = gaps = 0
    used = set()
    for vote, ann in pair(votes, anns, roster):
        if vote is None:
            gaps += 1
            continue
        used.add(vote["k"])
        got, why = settle(vote, ann, roster)
        rkey = "{0}#v{1}".format(gkey, vote["k"])
        status, dkey = "gap", None
        if got is not None:
            dkey = store(conn, gkey, vote, got, why, roster, today)
            status, stored = "stored", stored + 1
        else:
            gaps += 1
        conn.execute(
            "INSERT INTO co_registers (register_key, gaceta_key, ordinal, pages, date, time, question, totals, rows, "
            "manual, status, note, division_key, read_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(register_key) DO UPDATE SET status=excluded.status, note=excluded.note, "
            "division_key=excluded.division_key, rows=excluded.rows, totals=excluded.totals, read_at=excluded.read_at",
            (rkey, gkey, 1000 + vote["k"], json.dumps(vote["pages"]), vote["date"], None,
             "{0}. {1}".format(vote["k"], vote["title"]),
             json.dumps({s: [ann[s]["total"], None] for s in ("yes", "no")}),
             json.dumps(sorted(vote["rows"].items()), ensure_ascii=False), 0, status,
             why if status == "gap" else why, dkey, today))
    left = [v for v in votes if v["k"] not in used]
    log("co-gaceta: {0} virtual sitting: {1} export vote(s), {2} announcement(s), {3} stored, {4} not".format(
        gkey, len(votes), len(anns), stored, gaps + len(left)))
    return stored, gaps + len(left)


# --- the Secretary's corrections ("NOTA ACLARATORIA DE VOTACIÓN") ----------------

_NOTE_SIDE = re.compile(r"Por\s+el\s+(S[ÍIi]|No)\s+(\d{1,3})\s+votos?\s+(manual|electr)\w*\s+y\s+(\d{1,3})\s+"
                        r"(manual|electr)\w*\s+para\s+un\s+total\s+por\s+el\s+(?:S[ÍIi]|No)\s+de\s+(\d{1,3})", re.I)


def corrections(texts):
    """[(before, after)], each {side: (manual, electronic, total)}, from the
    correction notes the acta prints as pictures: the figures announced, then
    the figures as corrected ('por error involuntario no se realizó
    correctamente la suma de los votos electrónicos')."""
    out = []
    for _page, text in texts:
        if not re.search(r"ACLARATORIA", text or "", re.I):
            continue
        flat = re.sub(r"\s+", " ", text)
        found = []
        for m in _NOTE_SIDE.finditer(flat):
            side = "yes" if m.group(1)[0] in "Ss" else "no"
            a, b = int(m.group(2)), int(m.group(4))
            manual, elec = (a, b) if m.group(3).lower().startswith("manual") else (b, a)
            found.append((side, (manual, elec, int(m.group(6)))))
        if len(found) == 4 and [s for s, _ in found] == ["yes", "no", "yes", "no"]:
            out.append(({"yes": found[0][1], "no": found[1][1]}, {"yes": found[2][1], "no": found[3][1]}))
    return out


def corrected(ann, notes):
    """The announcement with a correction note's figures when the note's
    'before' figures are the ones announced."""
    for before, after in notes:
        if all(side_counts(ann[s]) and (len(side_counts(ann[s])[0]), side_counts(ann[s])[1], side_counts(ann[s])[2])
               == before[s] for s in ("yes", "no")):
            fixed = {"at": ann["at"], "corrected": True}
            for s in ("yes", "no"):
                m, e, t = after[s]
                if m != before[s][0]:
                    return ann
                fixed[s] = dict(ann[s], electronic=e, total=t, manual_n=m)
            return fixed
    return ann
