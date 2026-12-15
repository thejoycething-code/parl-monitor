#!/usr/bin/env python3
"""Bolivia: what was said in the Cámara de Diputados' plenary, and how each
member voted when the roll was called, from the chamber's own record.

    python3 tools/bo_chamber.py --only speeches                                  # the weekly step
    python3 tools/bo_chamber.py --only speeches --since 2024-01-01 --until 2024-12-31
    python3 tools/bo_chamber.py --reclassify

Built 13 December 2026 (Chris: "keep going in every thread closing gaps"), on
the shared chamber layer (src/chamber_store.py).

THE SOURCE: "El Redactor", the verbatim record, one PDF a month with its own
text (some 400 pages, 4 to 10 MB), listed on
diputados.gob.bo/el-redactor-camara-de-diputados/. November 2023 to December
2024 and September 2025 to September 2026 when measured on 13 December 2026;
a month appears one to two months after its end. Not archived here: each
speech keeps its volume's address. The Senado publishes none.
A few sittings are held away from La Paz and are read the same.

THE TEXT. Each sitting opens with its number and 'LA PAZ, MIERCOLES 06 DE MAYO
DE 2026', and each contribution with its speaker:
    DIP. AÑEZ YAMBA WILSON: Gracias, Presidenta ...
    PRESIDENTA: Queda APROBADO ...
The chair and the secretaries are never stored. The debate is the bill the
chair or a secretary last named alone, by its number, with the title we hold.

THE ROLL-CALL VOTES. The chamber votes by show of hands or on a board whose
names it never releases; but a member may ask for the 'votación nominal', and
then the secretary reads the roll and the record prints each answer:
    SECRETARIO: Solís Valencia William Marcelo.
    DIP. SOLÍS VALENCIA WILLIAM MARCELO: No, a la Dispensación.
Those are the only named votes Bolivia publishes (bo_divisions, bo_votes). An
answer that is not plainly yes, no or an abstention is stored in its own words
with no position, and the count beside the totals announced.

Exit codes as every chamber collector: 0, 3 (stored with gaps), 1.
"""

from __future__ import annotations

import datetime
import difflib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import bo_store, chamber_store as cs  # noqa: E402
from src.http import FetchError  # noqa: E402

CC = "bo"
FEED = "bo-chamber"
READER = "bo-1"
HOST = "diputados.gob.bo"
PAGE = "https://diputados.gob.bo/el-redactor-camara-de-diputados/"
TIMEOUT = 600
CHAMBER = "Cámara de Diputados"
WEEKLY_BACK = 200              # days a weekly run looks back for volumes it has not read
MONTHS = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
          "noviembre", "diciembre")


def configure(client):
    if hasattr(client, "set_host_throttle"):
        client.set_host_throttle(HOST, 2.0)


def fold(text):
    norm = unicodedata.normalize("NFKD", text or "")
    return "".join(c for c in norm if not unicodedata.combining(c)).lower()


def volumes(page):
    """[{'id', 'month', 'url'}] of the list page, newest first: 'id' is the
    page's own slug, '10-redactor-agosto-2da-parte-2024'."""
    out = []
    for slug, rest in re.findall(r'data-title="([^"]*redactor[^"]*)"(.*?)</script>', page, re.S):
        src = re.search(r'"source":"([^"]+\.pdf)"', rest)
        when = re.search(r"({0})\b.*?(20\d\d)".format("|".join(MONTHS)), fold(slug))
        if src and when:
            out.append({"id": slug, "month": "{0}-{1:02d}".format(when.group(2), MONTHS.index(when.group(1)) + 1),
                        "url": html.unescape(src.group(1)).replace("\\/", "/")})
    return sorted(out, key=lambda v: (v["month"], v["id"]), reverse=True)


def pdf_text(raw):
    exe = shutil.which("pdftotext") or "/opt/homebrew/bin/pdftotext"
    with tempfile.NamedTemporaryFile(suffix=".pdf") as fh:
        fh.write(raw)
        fh.flush()
        return subprocess.run([exe, "-enc", "UTF-8", fh.name, "-"], check=True, capture_output=True,
                              timeout=600).stdout.decode("utf-8", "replace")


# --- the record's text -------------------------------------------------------------------

_DATE = re.compile(r"(?:^|\b(?:la paz|cochabamba|santa cruz|sucre|oruro|potosi|tarija|trinidad|cobija|el alto),?\s+)"
                   r"(?:[a-z]+,?\s+)?(\d{1,2})\s*(?:[°º]\s*)?de\s+([a-z]+)\s+(?:de\s+|del\s+)?(20\d\d)")
_HEAD = re.compile(r"^\W{0,3}\d{0,3}\s*[ªº°a]?\.?\s*(?:\w+\s+){0,3}sesi[o]n\b.{0,60}$")
_LABEL = re.compile(r"^\W{0,3}((?:[A-ZÁÉÍÓÚÜÑ][A-ZÁÉÍÓÚÜÑ.,'’()°ª/ -]{2,110}?))\s*:\s*(.*)$")
_GLUED = re.compile(r"(?<=[a-záéíóúñ])((?:VICE)?PRESIDENT[EA]|SECRETARI[OA])(?=(?:, DIP\. [^:]{3,60})?:)")
_CHAIR = re.compile(r"^(?:(?:PRIMER[AO]?|SEGUND[AO]|TERCER[AO]?|CUART[AO])\s+)?(?:VICE\s?)?(?:PRESIDENT[EA]|SECRETARI[OA])\b")
_MEMBER = re.compile(r"^DIP(?:UTAD[OA])?\b[.,]?\s*(.+)$")
_MINISTER = re.compile(r"\b(?:VICE)?MINISTR[OA]\b")
# The capitals that open a clause of a bill or a report, not a speaker.
_CLAUSE = re.compile(r"^(?:DECRETA|RESUELVE|CONSIDERANDO|POR\s+(?:TANTO|CUANTO)|ART[IÍ]CULO|DISPOSICI|ANTECEDENTES|"
                     r"CONCLUSI|RECOMENDACI|OBJETO|FUNDAMENT|EXPOSICI|ORDEN\s+DEL|HORAS|PROYECTO|LEY\b|LA\s+ASAMBLEA|"
                     r"LA\s+C[AÁ]MARA|MOTIVO|VISTOS|NOTA|MARCO|AN[AÁ]LISIS|INFORME|REF|PUNTO|T[IÍ]TULO|CAP[IÍ]TULO|"
                     r"PREGUNTA|RESPUESTA|CONTENIDO|[IVX]+\b)")
_SPACED = re.compile(r"^\W*(?:c[aá]mara\s+de\s+diputados\s*/\s*el\s+redactor\s*/.{4,30}|c[aá]mara\s+de\s+diputados|e\s*l\s*r\s*e\s*d\s*a\s*c\s*t\s*o\s*r)\W*$", re.I)
_PL = re.compile(r"proyecto\s+de\s+ley\s*(?P<a>c\.?\s*[sd]\.?)?\s*(?:n[°ºo.\s]{0,4})?(?:(?P<b>c\.?\s*[sd]\.?)\s*(?:n[°ºo.\s]{0,4})?)?"
                 r"(?P<n>\d{1,4})\s*/\s*(?P<y>20\d\d)\s*[-–]\s*(?P<z>20\d\d)", re.I)


def body_lines(text):
    """The lines without the running heads: the chamber's name, 'E L R E DACTO R',
    'M AYO 2 0 2 6' and the page number."""
    months = {m + y for m in MONTHS for y in ("20" + str(n) for n in range(19, 60))}
    for line in text.replace("\f", "\n").splitlines():
        line = line.strip()
        if not line or _SPACED.match(line) or re.match(r"^\d{1,4}$", line) or \
                re.sub(r"\s+", "", fold(line)) in months:
            continue
        for part in _GLUED.sub(r"\n\1", line).split("\n"):
            yield part


def day_in(line):
    m = _DATE.search(" ".join(fold(line).split()))
    if not m or m.group(2).replace("setiembre", "septiembre") not in MONTHS:
        return None
    try:
        return datetime.date(int(m.group(3)), MONTHS.index(m.group(2).replace("setiembre", "septiembre")) + 1,
                             int(m.group(1))).isoformat()
    except ValueError:
        return None


def year_of(volume_id, date):
    """The date with its volume's year, when the heading prints the volume's month
    of another year: '5 de febrero de 2025' in February 2026's."""
    when = re.search(r"({0})\b.*?(20\d\d)".format("|".join(MONTHS)), fold(volume_id or ""))
    if when and date and MONTHS.index(when.group(1)) + 1 == int(date[5:7]) and when.group(2) != date[:4]:
        return when.group(2) + date[4:]
    return date


def redate(conn):
    """Stored speeches of a sitting whose heading misprints the year: the date put
    right, and the party, taken for the wrong Asamblea, left for former_members.fill.
    The speech_id stands. Returns how many."""
    wrong = [(year_of(doc, date), key) for key, doc, date in conn.execute("SELECT speech_id, doc_id, date FROM bo_speeches")
             if year_of(doc, date) != date]
    conn.executemany("UPDATE bo_speeches SET date=?, party=NULL WHERE speech_id=?", wrong)
    return len(wrong)


def opening(lines, i):
    """(title, date) when line i is a sitting's own heading: not the notice of
    the next one, which an 'ORDEN DEL DÍA' follows, nor the index's."""
    if not _HEAD.match(fold(lines[i])) or lines[i] != lines[i].upper():
        return None
    for j in range(i + 1, min(i + 5, len(lines))):
        date = day_in(lines[j])
        if date:
            after = lines[j + 1:j + 14]
            if any(re.match(r"^\W*(?:ORDEN\s+DEL\s+D|HORAS?\b)", a) for a in after[:4]):
                return None
            return (" ".join(lines[i].split()), date) if any(label(a) for a in after) else None
    return None


def label(line):
    """(kind, name, rest) of a line that opens a contribution, else None."""
    m = _LABEL.match(line)
    if not m:
        return None
    who, rest = " ".join(m.group(1).split()).strip(" .,-"), m.group(2) or ""
    if _CHAIR.match(who):
        return "chair", who, rest
    got = _MEMBER.match(who)
    if got:
        return "member", re.sub(r"\s*\(.*$", "", got.group(1)).strip(" .,"), rest
    if _CLAUSE.match(who) or len(who.split()) < 2 or len(who.split()) > 14:
        return None
    if _MINISTER.search(who):
        return "minister", who, rest
    return ("guest", who, rest) if re.match(r"^(?:SR|SRA|SE[ÑN]OR|SE[ÑN]ORA|ING|LIC|DR|DRA|ABG|ABOG|ARQ|GRAL|CNL|PROF|"
                                            r"HNO|HNA|REPRESENTANTE|DIRECTOR|DIRECTORA|SEN|SENADOR|SENADORA|ALCALDE|"
                                            r"ALCALDESA|GOBERNADOR|GOBERNADORA)\b", who) else None


def sittings(text):
    """[{'title', 'date', 'turns': [{'kind', 'name', 'text', 'bills'}]}]."""
    out, cur, lines = [], None, list(body_lines(text))
    for i, line in enumerate(lines):
        head = opening(lines, i)
        if head:
            if not out or (out[-1]["title"], out[-1]["date"]) != head:
                out.append({"title": head[0], "date": head[1], "turns": []})
            cur = None
            continue
        if not out:
            continue
        got = label(line)
        if got:
            cur = {"kind": got[0], "name": got[1], "lines": [got[2]]}
            out[-1]["turns"].append(cur)
        elif cur is not None and not re.match(r"^[-–—]\s*(?:Re)?[Aa]sume\b", line):
            cur["lines"].append(line)
    for s in out:
        for t in s["turns"]:
            t["text"] = paragraphs(t.pop("lines"))
    return out


def paragraphs(lines):
    """Lines joined; one that ends a sentence well short of the margin ends a paragraph."""
    out, buf = [], ""
    for line in lines:
        line = " ".join(line.split())
        if not line:
            continue
        buf = (buf + " " + line).strip()
        if line[-1] in ".?!”\"" and len(line) < 95:
            out.append(buf)
            buf = ""
    if buf:
        out.append(buf)
    return "\n".join(out)


def bill_keys(text):
    """The bills a passage names by number, as bo_bills keys them."""
    out = []
    for m in _PL.finditer(text):
        house = re.sub(r"[^sd]", "", (m.group("a") or m.group("b") or "").lower())
        key = "PL {0}/{1}-{2} C{3}".format(int(m.group("n")), m.group("y"), m.group("z"), (house or "d").upper())
        if key not in out:
            out.append(key)
    return out


# --- who spoke ---------------------------------------------------------------------------

def tokens(name):
    return [t for t in re.findall(r"[a-z]+", fold(name)) if t not in ("de", "del", "la", "las", "los", "y")]


def close(want, have):
    """Every word of the shorter name within a letter or two of its own word in the other."""
    few, many = sorted((list(want), list(have)), key=len)
    left = list(many)
    for word in few:
        best = max(left, key=lambda w: difflib.SequenceMatcher(None, word, w).ratio())
        if difflib.SequenceMatcher(None, word, best).ratio() < (0.75 if len(word) < 6 else 0.82):
            return False
        left.remove(best)
    return True


class Roster:
    """The Cámara's members as the store has them: {key: (name, party)}."""

    def __init__(self, conn):
        self.people = [(r[0], r[1], set(tokens(r[1])), r[2]) for r in conn.execute(
            "SELECT member_key, name, COALESCE(party, party_code) FROM bo_members WHERE chamber='diputados'")]

    def resolve(self, printed):
        """The one member whose name holds every word printed, or is held by it
        (two words at least), else None."""
        want = set(tokens(printed))
        if len(want) < 2:
            return None
        hits = [p for p in self.people if len(p[2]) > 1 and (want <= p[2] or p[2] <= want)]
        if hits or len(want) < 3:
            return hits[0] if len(hits) == 1 else None
        # 'GUITIERREZ CATACORA CONSTANCIO': a letter or two off one member's name, and no other's.
        near = [p for p in self.people if len(p[2]) >= 3 and close(want, p[2])]
        return near[0] if len(near) == 1 else None


def proper(name):
    small = {"de", "del", "la", "las", "los", "y"}
    return " ".join(w if i and w in small else w[:1].upper() + w[1:]
                    for i, w in enumerate((name or "").lower().split()))


# --- the roll called ---------------------------------------------------------------------

MIN_ROLL = 15                  # fewer answers in a row are a conversation, not a roll
_YES = re.compile(r"\b(?:si|afirmativ[oa]|positiv[oa]|a favor|aprobad[oa]|apruebo|apoyo|(?:voy|voto) por la dispensacion)\b")
_NO = re.compile(r"\b(?:no|negativ[oa]|en contra|rechazo|rechazad[oa])\b")
_ABSTAIN = re.compile(r"\b(?:abst\w+|blanco)\b")


SHORT = 60                     # characters of an answer that is a vote and little else
TAIL = 170                     # of a longer one, where its speaker says how they vote
_SAYS = {
    "No": re.compile(
        r"(?<!no )\b(?:rechazo|rechazamos|voy a rechazar|rechaza cien)\b|\bvoto\W+(?:\w+\W+){0,3}(?:no|negativo|en contra)\b|"
        r"\bvot(?:o|ar) (?:por el no|en contra)\b|(?:^|[,.;:] )no (?:a (?:la|el|los|las|esta|este)\b|por )|[,.;:] no\W*$|^no[,.;]|"
        r"\bno (?:voy|vamos) a (?:apoyar|respaldar|aprobar)\b"),
    "Sí": re.compile(
        r"\bvoto\W+(?:\w+\W+){0,3}(?:sí|si|afirmativo|positivo|a favor|apoyo|apoyar|aprobación|aprobado)\b|"
        r"\bvot(?:o|ar) (?:por el sí|a favor)\b|(?:^|[,.;:] )sí (?:a (?:la|el|los|las|esta|este)\b|por )|[,.;:] sí\W*$|^sí[,.;]|"
        r"(?<!no )\b(?:voy|vamos) a (?:apoyar|respaldar|aprobar)\b|\b(?:apoyo|apoyamos|apruebo|aprobamos) (?:a )?(?:la|esta|el|este)\b|"
        r"\bapoyo es a\b|(?:^|[,.;:] )(?:apruebo|aprobado|positivo)\W*$"),
    "Abstención": re.compile(r"\bme abst\w+|\b(?:voto|votar) (?:es )?(?:en )?blanco\b"),
}


def position(words):
    """'Sí', 'No', 'Abstención' or None where the answer is not plain. A short
    answer is read whole; a speech with the vote in it only by what its end
    (or its first word) says of the vote, and not at all when that says two."""
    plain = " ".join(re.sub(r"\([^()]*\)", " ", (words or "").lower()).split())
    said = fold(plain)
    if len(said) <= SHORT:
        abstain, yes, no = _ABSTAIN.search(said), _YES.search(said), _NO.search(said)
        if abstain:
            return None if yes or no else "Abstención"
        if yes and no:
            return "Sí" if yes.start() <= 1 else "No" if no.start() <= 1 else None
        if yes or no:
            return "Sí" if yes else "No"
    tail = plain[-TAIL:]
    found = {side for side, pattern in _SAYS.items() if pattern.search(tail)}
    return found.pop() if len(found) == 1 else None


def quoted(words):
    """What is kept of an answer: all of a short one, the end of a long one."""
    words = " ".join(words.split())
    return words if len(words) <= 220 else "... " + words[-215:]


def is_call(turn):
    """A secretary reading names off the roll: capitalised words and little else."""
    text = re.sub(r"\([^()]*\)", " ", turn["text"])
    words = re.findall(r"[^\W\d_]+", text)
    return turn["kind"] == "chair" and turn["name"].startswith("SECRETARI") and 2 <= len(words) and \
        len(text) < 400 and sum(w[:1].isupper() or fold(w) in ("de", "del", "la", "y") for w in words) >= 0.85 * len(words)


def rolls(turns):
    """[(first, last, {turn number})] of each roll called: the member's turn
    that answers a secretary's call, while such answers keep coming."""
    answers = [i for i in range(1, len(turns)) if turns[i]["kind"] == "member"
               and is_call(turns[i - 1]) and called(turns[i - 1]["text"], turns[i]["name"])]
    out, run = [], []
    for i in answers:
        if run and i - run[-1] > 24:
            out.append(run)
            run = []
        run.append(i)
    out.append(run)
    # An election to a post is called the same way, each answer a list of names.
    return [(r[0], r[-1], set(r)) for r in out
            if len(r) >= MIN_ROLL and 2 * sum(position(turns[i]["text"]) is not None for i in r) >= len(r)]


def called(call, name):
    want, have = set(tokens(name)), set(tokens(call))
    return len(want & have) >= min(2, len(want))


_SIDE = r"(?:por\s+(?:el|la|lo)\s+{0}\b|{1})"
_SIDES = (_SIDE.format("(?:si|afirmativ[oa]|positiv[oa])", "a\\s+favor"),
          _SIDE.format("(?:no|negativ[oa])", "en\\s+contra"))


def announced(turns, last):
    """(yes, no) as read out after a roll: 'por él sí, sesenta y cuatro (64)'
    or 'cincuenta y seis (56) por el sí'; (None, None) unless both are there."""
    text = fold(" ".join(t["text"] for t in turns[last:last + 14] if t["kind"] == "chair"))
    for form in (r"\((\d{{1,3}})\)\W*(?:votos?\W+)?(?:votaron\s+|han\s+votado\s+)?{0}", r"{0}\W+(?:[a-z]+\W+){{0,6}}?\((\d{{1,3}})\)"):
        got = [re.search(form.format(side), text) for side in _SIDES]
        if all(got):
            return int(got[0].group(1)), int(got[1].group(1))
    return None, None


# --- the run -----------------------------------------------------------------------------

def speeches(run):
    until = run.until or run.today
    since = run.since if run.until else min(run.since, (datetime.date.fromisoformat(run.today)
                                                        - datetime.timedelta(days=WEEKLY_BACK)).isoformat())
    page = run.client.get_bytes(PAGE, FEED, "redactor", timeout=120).decode("utf-8", "replace")
    listed = volumes(page)
    if not listed:
        run.gap("the Redactor's page lists no volume")
        return
    todo = []
    for v in listed:
        if not since[:7] <= v["month"] <= until[:7]:
            continue
        version, status = cs.read_state(run.conn, CC, "redactor/" + v["id"])
        if status != "read" or version != READER:
            todo.append(v)
    run.log("  [redactor] {0} volumes listed, {1} to read from {2} to {3}".format(len(listed), len(todo), since, until))
    roster = Roster(run.conn)
    for i, v in enumerate(todo):
        if run.out_of_time("Redactor volumes", len(todo) - i):
            return
        try:
            process(run, v, roster)
        except (FetchError, subprocess.SubprocessError, OSError) as exc:
            run.gap("El Redactor {0}: {1}: {2}".format(v["id"], type(exc).__name__, str(exc)[:120]))


def process(run, volume, roster):
    raw = run.client.get_bytes(volume["url"], FEED, volume["id"], archive=False, timeout=TIMEOUT)
    doc_id = "redactor/" + volume["id"]
    held = sittings(pdf_text(raw))
    said = matched = chars = members = named = votes = 0
    for s in held:
        s["printed"], s["date"] = s["date"], year_of(volume["id"], s["date"])
        debate, about, bill = "", None, None
        titles = {"printed": printed_titles(s)}
        called_over = rolls(s["turns"])
        for a, b, answers in called_over:
            votes += store_roll(run, volume, s, a, b, answers, roster, titles)
        skip = {i for _a, _b, answers in called_over for i in answers if len(s["turns"][i]["text"]) <= 200}
        for i, t in enumerate(s["turns"], 1):
            if t["kind"] == "chair":
                keys = bill_keys(t["text"])
                if len(keys) == 1 and keys[0] != bill:
                    bill, about = keys[0], None
                    debate = bill_title(run.conn, bill, titles)
                continue
            said += 1
            chars += len(t["text"])
            if i - 1 in skip or not t["text"]:
                continue
            who = roster.resolve(t["name"]) if t["kind"] == "member" else None
            members += t["kind"] == "member"
            named += who is not None
            if about is None:
                about = cs.classify_title(run.taxes, debate)
            m = cs.classify_speech(run.taxes, t["text"], about)
            if not m:
                continue
            matched += 1
            title = debate or s["title"]
            run.speech({"speech_id": "{0}#{1}#{2}".format(doc_id, s["printed"] + "-" + cs.short_id(s["title"])[:4], i),
                        "doc_id": doc_id, "date": s["date"], "chamber": CHAMBER,
                        "debate_id": cs.short_id(doc_id, s["date"], title), "debate": title,
                        "speaker": who[1] if who else proper(t["name"]), "party": who[3] if who else None,
                        "role": t["kind"], "person_id": who[0] if who else None, "text": t["text"],
                        "url": volume["url"], "title_areas": about.areas}, m)
    run.read(doc_id, "speeches", held[-1]["date"] if held else volume["month"] + "-01", READER, said, matched, chars,
             "read")
    run.log("  [redactor] {0}: {1} sitting(s), {2} contribution(s), {3} of {4} by a member on the roster, {5} on our "
            "ground, {6} roll(s) called".format(volume["id"], len(held), said, named, members, matched, votes))
    if not held:
        run.gap("El Redactor {0}: no sitting found in {1} bytes".format(volume["id"], len(raw)), permanent=True)


def printed_titles(sitting):
    """{bill key: the title the orders of the day print after its number, in
    quotation marks}, for a bill the store has no title of."""
    out = {}
    for t in sitting["turns"]:
        if t["kind"] != "chair":
            continue
        text = " ".join(t["text"].split())
        for m in _PL.finditer(text):
            got = re.match(r"\W{0,4}[“\"«]+\s*([^”\"»]{12,400})", text[m.end():m.end() + 420])
            if got and got.group(1) == got.group(1).upper():
                out.setdefault(bill_keys(m.group(0))[0], got.group(1).strip(" .,"))
    return out


def bill_title(conn, key, cache):
    if key not in cache:
        row = conn.execute("SELECT title FROM bo_bills WHERE bill_key=?", (key,)).fetchone()
        title = row[0] if row and row[0] else cache.get("printed", {}).get(key)
        cache[key] = key + (": " + " ".join(title.split())[:300] if title else "")
    return cache[key]


def store_roll(run, volume, sitting, first, last, answers, roster, titles):
    """One roll called, with each answer. Returns 1."""
    turns = sitting["turns"]
    asked = [t["text"] for t in turns[max(0, first - 12):first] if t["kind"] == "chair"
             and not is_call(t)]
    bill = next((k[0] for k in (bill_keys(t["text"]) for t in reversed(turns[:first]) if t["kind"] == "chair")
                 if len(k) == 1), None)
    question = next((q for q in reversed(asked) if re.search(r"vota|nominal|consult", fold(q))), asked[-1] if asked else "")
    title = bill_title(run.conn, bill, titles) if bill else ""
    key = "bo-dip-{0}-{1}".format(sitting.get("printed", sitting["date"]), cs.short_id(volume["id"], sitting["title"], first)[:6])
    rows, seen = [], set()
    for i in sorted(answers):
        t = turns[i]
        who = roster.resolve(t["name"])
        member = who[0] if who else "name/" + "-".join(tokens(t["name"]))
        if member in seen:
            continue
        seen.add(member)
        rows.append((key, member, who[1] if who else proper(t["name"]), position(t["text"]), quoted(t["text"])))
    yes, no = announced(turns, last)
    m = cs.classify_title(run.taxes, title + ". " + question)
    areas, terms, tier = m.areas, m.terms, m.tier
    if run.dry_run:
        return 1
    count = {p: sum(r[3] == p for r in rows) for p in ("Sí", "No", "Abstención")}
    run.conn.execute(
        "INSERT INTO bo_divisions (division_key, chamber, date, sitting, bill_key, title, question, yes, no, abstain, "
        "unclear, announced_yes, announced_no, url, areas, matched_terms, tier, first_seen, last_seen) VALUES "
        "(?,'diputados',?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(division_key) DO UPDATE SET "
        "bill_key=excluded.bill_key, title=excluded.title, question=excluded.question, yes=excluded.yes, "
        "no=excluded.no, abstain=excluded.abstain, unclear=excluded.unclear, announced_yes=excluded.announced_yes, "
        "announced_no=excluded.announced_no, url=excluded.url, areas=excluded.areas, "
        "matched_terms=excluded.matched_terms, tier=excluded.tier, last_seen=excluded.last_seen",
        (key, sitting["date"], sitting["title"], bill, title or None, question[:600], count["Sí"], count["No"],
         count["Abstención"], sum(r[3] is None for r in rows), yes, no, volume["url"], cs.dumps(areas),
         json.dumps(terms, ensure_ascii=False), tier, run.today, run.today))
    run.conn.executemany("INSERT INTO bo_votes (division_key, member_key, name, position, words) VALUES (?,?,?,?,?) "
                         "ON CONFLICT(division_key, member_key) DO UPDATE SET name=excluded.name, "
                         "position=excluded.position, words=excluded.words", rows)
    run.log("  [redactor] roll called {0} on {1}: {2} yes, {3} no, {4} abstained, {5} unclear; announced {6} to {7}"
            .format(sitting["date"], bill or "?", count["Sí"], count["No"], count["Abstención"],
                    sum(r[3] is None for r in rows), yes, no))
    return 1


if __name__ == "__main__":
    sys.exit(cs.main(CC, {"speeches": speeches}, doc=__doc__, configure=configure))
