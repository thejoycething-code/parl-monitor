"""Colombia: the Cámara's MANUAL votes, read from each acta's text and added to
the board registers already stored (tools/co_camara_ocr.py).

WHY (15 December 2026). A Cámara plenary vote is cast on the electronic
board, and members who cannot use it vote aloud. The board register the
acta prints as a picture (what co_camara_ocr stores) holds the electronic
votes only. The manual ones, often 10 to 30 a vote, are named in the acta's
own text, in the Secretary's announcement:

    Se cierra el registro, el resultado de la votación es el siguiente:
    Por el SÍ: 1 voto manual de la Representante Irma Luz Herrera y 11
    votos electrónicos, para un total de 12 votos por el SÍ.
    Por el NO: han votado manualmente los Representantes:
    Catherine Juvinao
    ...
    Para un total de 18 votos manuales por el NO, 72 votos electrónicos
    para un total por el NO de 90 votos.

("votos digitales" is the same thing; "se retira el voto manual de X,
porque lo hizo de manera electrónica" takes a name back off the list.)

THE RULE: NOTHING IS GUESSED. An announcement is used only when
  * each side's names, after the withdrawals, are as many as its announced
    manual count, and electronic plus manual is its total where one is said,
  * its electronic counts are exactly the stored register's printed totals
    (that is how it is paired with its register: in order, the next
    register of the issue whose totals they are).
Each name is added only when it fits ONE Cámara member (every word of it
close to a different word of the member's name, and no other member's)
who has no position in that vote yet. A name that fits no one, or two,
is left out and counted in the note: the electronic votes stay as stored.

A REGISTER WHOSE PRINTED TOTALS THE OCR COULD NOT READ (status 'gap',
"totals unreadable") takes its totals from the announcement only when the
order leaves no choice: it is the one register between two paired ones (or
an end of the issue) and the announcement between their announcements is
the only one there; a count the OCR did read must be the announced one; and
its rows, read against the roster, must tally EXACTLY to the announced
electronic counts (no asterisk). Then it is stored like any register and
the announcement's manual votes are added to it.
"""

from __future__ import annotations

import difflib
import json
import re
import unicodedata

MARK = "manual votes from the acta text"
DEBUG = False
NAME_MIN = 0.80

_OPEN = re.compile(r"(?:resultado\s+(?:de\s+la\s+votaci[oó]n\s+)?(?:es|fue)\s+(?:el\s+siguiente|como\s+sigue)|"
                   r"votaci[oó]n\s+(?:final\s+)?(?:es|fue|queda)\s+(?:como\s+sigue|la\s+siguiente))", re.I)
_CLOSE = re.compile(r"\bha(?:n)?\s+sido\s+(?:aprobad|negad|aceptad|rechazad|archivad)|Publicaci[oó]n\s+regist|"
                    r"PUBLICACI[OÓ]N|Direcci[oó]n\s+de\s+(?:la\s+)?Presidencia|Intervenci[oó]n\s+del?\b", re.I)
_PAGE = re.compile(r"=== page \d+ ===\n[^\n]*\n?")
_SIDE_HEAD = re.compile(r"^\W*(?:Y\s+)?(?:Por\s+el\s+(?:S\s?[ÍIí]|NO)\b|Han\s+votado\b|"
                        r"(?:Cero|Ning[uú]n\w*|\d{1,3})\s+votos?\s+(?:manual|electr|digital)[^.]*?por\s+el\s+(?:S\s?[ÍIí]|NO)\b)", re.I)
_SIDE_OF = re.compile(r"por\s+el\s+(S\s?[ÍIí]|NO)\b", re.I)
WORDS = {"un": 1, "uno": 1, "una": 1, "ningún": 0, "ningun": 0, "ninguno": 0, "ninguna": 0, "cero": 0,
         "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5}
_N = r"(\d{1,3}|un|uno|una|ning[uú]n|ninguno|ninguna|cero|dos|tres|cuatro|cinco)"
_ELEC = re.compile(_N + r"\s+(?:votos?\s+)?(?:electr[oó]nic|digital)", re.I)
_MAN = re.compile(_N + r"\s+(?:votos?\s+)?manual|manuales\s+(?:por\s+el\s+(?:s[íi]|no)\s+)?de\s+(\d{1,3})", re.I)
_TOTAL = re.compile(r"total\s+(?:de\s+)?(?:votos\s+)?(?:por\s+el\s+(?:s\s?[íi]|no)\s+)?(?:de\s+)?(\d{1,3})\s+votos?"
                    r"(?:\s+por\s+el\s+(?:s\s?[íi]|no))?|total\s+por\s+el\s+(?:s\s?[íi]|no)\s+de\s+(\d{1,3})", re.I)
_INLINE = re.compile(r"voto\s+manual\s+del?\s+(?:la\s+)?(?:Representante\s+|doctora?\s+)?"
                     r"([A-ZÁÉÍÓÚÑ][\w'’\-]+(?:\s+(?:de\s+|del\s+|la\s+)?[A-ZÁÉÍÓÚÑ][\w'’\-]+){1,5})")
_WITHDRAW = re.compile(r"se\s+retira\s+(?:el\s+)?voto\s+(?:manual\s+)?(?:de\s+)?(?:la\s+|el\s+)?(?:Representante\s+)?"
                       r"([A-ZÁÉÍÓÚÑ][\w'’\-]+(?:\s+(?:de\s+|del\s+|la\s+)?[A-ZÁÉÍÓÚÑ][\w'’\-]+){1,5})", re.I)
PARTICLES = {"de", "del", "la", "las", "los", "y", "san"}
NOT_A_NAME = {"por", "el", "votos", "voto", "manuales", "manual", "total", "para", "los", "siguientes",
              "representantes", "representante", "votaron", "electronicos", "electronico", "secretario",
              "presidente", "presidenta", "registro", "votacion", "senor", "senora", "doctor", "doctora",
              "si", "no", "general", "repito", "falta", "quien", "cierra", "abre", "esta", "ya", "han",
              "votado", "manualmente", "digitales", "resultado", "siguiente", "se", "retira", "porque",
              "hizo", "manera", "electronica", "cero", "nota", "relatoria", "subsecretario", "direccion"}


def fold(text):
    norm = unicodedata.normalize("NFKD", text or "")
    plain = "".join(ch for ch in norm if not unicodedata.combining(ch)).lower()
    return " ".join(re.findall(r"[a-z]+", plain))


def _num(word):
    word = word.lower()
    return WORDS[word] if word in WORDS else int(word)


def _line_name(line):
    """'Juan Camilo Londoño Barrera.' -> the name; None when the line names no one."""
    line = re.split(r",|\bvota\b|\bpara\b|\bya\s+vot|\d", line, maxsplit=1)[0]
    line = re.sub(r"[^\wÁÉÍÓÚÜÑáéíóúüñ'’\- ]", " ", line).strip()
    words = line.split()
    if not 2 <= len(words) <= 6:
        return None
    if set(fold(line).split()) & NOT_A_NAME:
        return None
    if not all(w[0].isupper() or w.lower() in PARTICLES for w in words):
        return None
    return line


def _side(head):
    """The side a heading line (and the line after it, for 'Han votado
    manualmente los siguientes / Representantes por el SÍ:') names, or None."""
    hit = _SIDE_OF.search(head)
    if not hit:
        return None
    return "yes" if hit.group(1).lower().startswith("s") else "no"


def parse_side(lines):
    """{names, manual, electronic, total} from one side's lines."""
    body = re.sub(r"\s+", " ", " ".join(lines))
    names = []
    first = re.sub(r"^\W*Por\s+el\s+(?:S\s?[ÍIí]|NO)\b[\s:,;.]*", "", lines[0], flags=re.I)
    for i, line in enumerate([first] + lines[1:]):
        if re.search(r"han\s+votado|votaron|voto\s+manual|votos?\s+manuales|electr[oó]nic|digital|total", line, re.I):
            continue
        name = _line_name(line)
        if name:
            names.append(name)
    names += [m.group(1) for m in _INLINE.finditer(_WITHDRAW.sub(" ", body))]
    for m in _WITHDRAW.finditer(body):
        gone = set(words_of(m.group(1)))
        hit = [n for n in names if gone <= set(words_of(n)) or set(words_of(n)) <= gone]
        if len(hit) == 1:
            names.remove(hit[0])
    seen, unique = set(), []
    for n in names:
        if fold(n) not in seen:
            seen.add(fold(n))
            unique.append(n)
    el = list(_ELEC.finditer(body))
    man = list(_MAN.finditer(body))
    tot = list(_TOTAL.finditer(body))
    return {"names": unique,
            "electronic": _num(el[-1].group(1)) if el else None,
            "manual": (_num(man[-1].group(1)) if man[-1].group(1) else int(man[-1].group(2))) if man else None,
            "total": int(tot[-1].group(1) or tot[-1].group(2)) if tot else None}


def check(side):
    """(names, electronic, total) when the side's figures agree, else None."""
    names, m, e, t = side["names"], side["manual"], side["electronic"], side["total"]
    if m is None:
        m = len(names) if names else 0
    if m != len(names):
        return None
    if e is None and t is not None:
        e = t - m
    if t is None and e is not None:
        t = e + m
    if e is None or e < 0 or e + m != t:
        return None
    return names, e, t


def announcements(text):
    """[{yes, no}] in the order the acta prints them: each side's names, and its
    electronic and total counts as announced (None when they do not agree)."""
    flat = _PAGE.sub("\n", text or "")
    starts = []
    for m in _OPEN.finditer(flat):
        if starts and m.start() - starts[-1] < 120:
            continue
        starts.append(m.end())
    out = []
    for n, start in enumerate(starts):
        end = starts[n + 1] if n + 1 < len(starts) else len(flat)
        close = _CLOSE.search(flat, start, end)
        block = flat[start:close.start() if close else min(end, start + 5000)]
        sides, cur, head = {}, None, None
        lines = block.splitlines()
        for i, line in enumerate(lines):
            new = _side(line + " " + (lines[i + 1] if i + 1 < len(lines) else "")) if _SIDE_HEAD.match(line) else None
            if new and new == head:
                cur.append(line)             # "Por el NO:" then "Cero votos manuales por el NO ..."
            elif _SIDE_HEAD.match(line):
                if cur:
                    sides.setdefault(head, []).append(cur)
                cur, head = [line], new
            elif cur is not None:
                cur.append(line)
        if cur:
            sides.setdefault(head, []).append(cur)
        if set(sides) != {"yes", "no"} or any(len(v) != 1 for v in sides.values()):
            if DEBUG:
                print("SIDES", {k: len(v) for k, v in sides.items()})
            continue
        parsed = {s: parse_side(sides[s][0]) for s in ("yes", "no")}
        if not any(p["electronic"] is not None or p["manual"] is not None for p in parsed.values()):
            continue
        out.append({s: check(parsed[s]) for s in ("yes", "no")} | {"raw": parsed})
    return out


# --- members ---------------------------------------------------------------------

def words_of(name):
    return [w for w in fold(name).split() if w not in PARTICLES]


MARGIN = 0.15            # a spoken name's lead over the next member


def _plain(word):
    return word.replace("jhon", "john").replace("y", "i").replace("z", "s").replace("v", "b")


class Members:
    """The Cámara's members as stored (co_members): a spoken name -> key.
    Two stored spellings of one person (an OCR misreading learned as a name,
    'escaf tuerino agmeth jose') are one member: the spelling with more votes
    stands for both."""

    def __init__(self, rows, weight=None):
        self.rows = [(k, [_plain(w) for w in words_of(n)]) for k, n in rows if n]
        self.weight = weight or {}
        self._cache = {}

    def _score(self, said, have):
        used, total = set(), 0.0
        for w in said:
            best = max(((difflib.SequenceMatcher(None, w, h).ratio(), i) for i, h in enumerate(have)
                        if i not in used), default=(0, None))
            if best[0] < NAME_MIN:
                return None
            used.add(best[1])
            total += best[0]
        return total

    def find(self, spoken):
        said = [_plain(w) for w in words_of(spoken)]
        if len(said) < 2:
            return None
        if tuple(said) in self._cache:
            return self._cache[tuple(said)]
        scored = sorted(((sc, key) for key, have in self.rows if len(have) >= len(said) - 1
                         for sc in [self._score(said, have)] if sc is not None), reverse=True)
        hit = None
        if scored:
            top, key = scored[0]
            same = [k for sc, k in scored if top - sc < MARGIN]
            if len(same) > 1:
                first = key.split("/", 1)[1]
                if all(difflib.SequenceMatcher(None, first, k.split("/", 1)[1]).ratio() >= 0.9 for k in same):
                    hit = max(same, key=lambda k: (self.weight.get(k, 0), k))
            else:
                hit = key
        self._cache[tuple(said)] = hit
        return hit


def members(conn):
    weight = dict(conn.execute("SELECT member_key, COUNT(*) FROM co_votes WHERE member_key LIKE 'camara/%' "
                               "GROUP BY member_key"))
    return Members(conn.execute("SELECT member_key, name FROM co_members WHERE chamber='camara'").fetchall(),
                   weight)


# --- pairing and adding -----------------------------------------------------------

def registers_of(conn, gkey):
    from tools import co_camara_ocr as cam
    out = []
    for key, status, note, dkey, raw, manual in conn.execute(
            "SELECT register_key, status, note, division_key, totals, manual FROM co_registers "
            "WHERE gaceta_key=? AND register_key NOT LIKE '%#v%' ORDER BY ordinal", (gkey,)):
        if manual or status == "attendance":
            continue
        printed = json.loads(raw or "{}")
        t = cam.totals({"totals": printed, "rows": [], "numbers": []})
        out.append({"key": key, "status": status, "note": note or "", "division": dkey,
                    "totals": (t[0], t[1]) if t else None, "printed": printed})
    return out


def pair(regs, anns):
    """[(register, announcement)]: each announcement takes the next register
    whose printed totals are its electronic counts."""
    out, after = [], 0
    for ann in anns:
        if not ann["yes"] or not ann["no"]:
            continue
        want = (ann["yes"][1], ann["no"][1])
        for i in range(after, len(regs)):
            if regs[i]["totals"] == want:
                out.append((regs[i], ann))
                after = i + 1
                break
    return out


def add(conn, reg, ann, people, today):
    """Add an announcement's manual votes to a stored register's division.
    -> (added, left out)."""
    dkey = reg["division"]
    have = dict(conn.execute("SELECT member_key, position FROM co_votes WHERE division_key=?", (dkey,)))
    added, left = 0, []
    for side in ("yes", "no"):
        for spoken in ann[side][0]:
            key = people.find(spoken)
            if key is None:
                left.append(spoken)
                continue
            if key in have:
                if have[key] != side:
                    left.append(spoken)
                continue
            conn.execute("INSERT INTO co_votes (division_key, member_key, position) VALUES (?,?,?)",
                         (dkey, key, side))
            have[key] = side
            added += 1
    yes = sum(1 for p in have.values() if p == "yes")
    said = "{0}: +{1}{2}; {3} Sí, {4} No announced".format(
        MARK, added, ", {0} name(s) not matched ({1})".format(len(left), ", ".join(left))[:300] if left else "",
        ann["yes"][2], ann["no"][2])
    conn.execute("UPDATE co_divisions SET yes=?, no=?, tally_note=TRIM(COALESCE(tally_note || '; ', '') || ?), "
                 "last_seen=? WHERE division_key=?", (yes, len(have) - yes, said, today, dkey))
    conn.execute("UPDATE co_registers SET note=TRIM(COALESCE(note || '; ', '') || ?) WHERE register_key=?",
                 (said, reg["key"]))
    return added, len(left)


UNREAD = "totals unreadable"
FROM_TEXT = ("totals unreadable, taken from the acta text's announced electronic count "
             "({0} S\u00ed, {1} No); the rows tally to it exactly")


def _agrees(printed, ann):
    """No count the OCR read contradicts the announcement: a side read
    whole (its count and its percentage of the announced total agree) must
    be the announced count."""
    y, n = ann["yes"][1], ann["no"][1]
    for side, want in (("yes", y), ("no", n)):
        got = printed.get(side)
        if got and y + n and abs(100.0 * got[0] / (y + n) - got[1]) <= 0.6 and got[0] != want:
            return False
    return True


def unread_pairs(regs, anns, pairs):
    """[(register, announcement)] for registers with unreadable totals that
    sit alone between two paired registers (or an end), with exactly one
    announcement between theirs."""
    anns = [a for a in anns if a["yes"] and a["no"]]
    where = {id(r): i for i, r in enumerate(regs)}
    told = {id(a): i for i, a in enumerate(anns)}
    marks = [(-1, -1)] + sorted((where[id(r)], told[id(a)]) for r, a in pairs) + [(len(regs), len(anns))]
    out = []
    for (r0, a0), (r1, a1) in zip(marks, marks[1:]):
        between, said = regs[r0 + 1:r1], anns[a0 + 1:a1]
        if len(between) == 1 and len(said) == 1 and between[0]["status"] == "gap" \
                and between[0]["note"].startswith(UNREAD) and _agrees(between[0]["printed"], said[0]):
            out.append((between[0], said[0]))
    return out


def store_unread(conn, reg, ann, ros, today):
    """Settle a register on the announced electronic counts; store it only
    when its rows tally to them exactly. -> the stored register, or None."""
    from tools import co_camara_ocr as cam
    full = cam._load(conn.execute(
        "SELECT register_key, gaceta_key, date, time, question, totals, rows, manual, status "
        "FROM co_registers WHERE register_key=?", (reg["key"],)).fetchone())
    y, n = ann["yes"][1], ann["no"][1]
    if not y + n:
        return None
    full["totals"] = {side: [c, round(100.0 * c / (y + n), 2)] for side, c in (("yes", y), ("no", n)) if c}
    full["numbers"] = []
    votes, why = cam.settle(full, ros)
    if votes is None or why is not None or full.get("deduced"):
        return None
    dkey = cam.store_register(conn, full, votes, None, ros, today)
    note = FROM_TEXT.format(y, n)
    conn.execute("UPDATE co_registers SET status='stored', note=?, division_key=? WHERE register_key=?",
                 (note, dkey, reg["key"]))
    return dict(reg, status="stored", note=note, division=dkey)


def apply_issue(conn, gkey, text, today, people=None, log=print, ros=None):
    """Add the manual votes of one issue's stored registers, storing first
    any register whose unreadable totals the announcements settle. ->
    (registers done, votes added, names left out)."""
    from tools import co_camara_ocr as cam
    people = people or members(conn)
    regs = registers_of(conn, gkey)
    anns = announcements(text)
    pairs = pair(regs, anns)
    unread = unread_pairs(regs, anns, pairs)
    settled = 0
    if unread:
        ros = ros or cam.roster(conn, cam.all_registers(conn))
        for reg, ann in unread:
            done_reg = store_unread(conn, reg, ann, ros, today)
            if done_reg:
                pairs.append((done_reg, ann))
                settled += 1
        if settled:
            log("co-gaceta: {0}: {1} register(s) with unreadable totals stored on the announced "
                "counts".format(gkey, settled))
    done = votes = left = 0
    for reg, ann in pairs:
        if reg["status"] != "stored" or MARK in reg["note"] or not reg["division"]:
            continue
        a, l = add(conn, reg, ann, people, today)
        done, votes, left = done + 1, votes + a, left + l
    if done:
        log("co-gaceta: {0}: manual votes added to {1} register(s): +{2}, {3} name(s) not matched".format(
            gkey, done, votes, left))
    return done, votes, left


def owed(conn):
    """Issues with a stored register the manual votes have not been added
    to, or a register with unreadable totals the text was not yet read for
    (co_gacetas.note carries MARK once it was)."""
    return [r[0] for r in conn.execute(
        "SELECT DISTINCT gaceta_key FROM co_registers WHERE status='stored' AND register_key NOT LIKE '%#v%' "
        "AND (note IS NULL OR note NOT LIKE ?) UNION SELECT DISTINCT r.gaceta_key FROM co_registers r "
        "LEFT JOIN co_gacetas g ON g.gaceta_key=r.gaceta_key WHERE r.status='gap' AND r.note LIKE ? "
        "AND r.register_key NOT LIKE '%#v%' AND (g.note IS NULL OR g.note NOT LIKE ?) ORDER BY 1",
        ("%" + MARK + "%", UNREAD + "%", "%" + MARK + "%"))]


def close_issue(conn, gkey):
    """Mark the issue's other stored registers read for manual votes: the
    text announced none that fits them (counts that do not add up, or no
    announcement found), so the issue is not downloaded again."""
    conn.execute("UPDATE co_registers SET note=TRIM(COALESCE(note || '; ', '') || ?) WHERE gaceta_key=? "
                 "AND status='stored' AND register_key NOT LIKE '%#v%' AND (note IS NULL OR note NOT LIKE ?)",
                 (MARK + ": no announcement fits", gkey, "%" + MARK + "%"))
    conn.execute("UPDATE co_gacetas SET note=TRIM(COALESCE(note || '; ', '') || ?) WHERE gaceta_key=? "
                 "AND (note IS NULL OR note NOT LIKE ?)", (MARK + ": read", gkey, "%" + MARK + "%"))
