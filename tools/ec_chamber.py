#!/usr/bin/env python3
"""Ecuador: what was said in the Asamblea Nacional's plenary, from the minutes
its own archive publishes.

    python3 tools/ec_chamber.py --only speeches                                  # the weekly step
    python3 tools/ec_chamber.py --only speeches --since 2023-01-01 --until 2023-12-31
    python3 tools/ec_chamber.py --reclassify

Built 13 December 2026 (Chris: "keep going in every thread closing gaps"), on
the shared chamber layer (src/chamber_store.py).

THE SOURCE: archivo.asambleanacional.gob.ec, the Archivo-Biblioteca's open
catalogue (AtoM; its robots.txt disallows nothing). Each plenary sitting since
July 2009 is one entry: the term in the title ("ACTAS ASAMBLEA NACIONAL
2023-2025"), the date, the acta's number and agenda, and a scanned PDF of the
verbatim minutes with the scanner's own text layer (Canon), 5 to 25 MB. The
entry's thumbnail gives the file's address, so a list page of 100 is enough to
find 100 of them. The sittings of the term that began in May 2025 are listed
without their files ("Original Digital object not accessible" to the public);
most are left alone, and read by the weekly step once the archive opens them
(17 sittings of 2025 were open on 13 December 2026). Not
archived here: the archive is the archive, and each speech keeps its entry's
address.

THE TEXT is a machine's reading of a scan: the scanner's own layer, or, where
the file has none (2009 to 2012, and some of 2020 and 2025), Tesseract's on the
Mac Mini (src/ocr.py). A contribution opens a line:
    LA ASAMBLEÍSTA CABEZAS CASTILLO PAOLA. Gracias, señor presidente ...
    EL SEÑOR PRESIDENTE. Tiene la palabra ...
    INTERVENCIÓN DE LA ABOGADA ALICIA CONTERO, ESPECIALISTA ... .
and the scanner misreads some letters ('ASAMBLEfSTA', 'pALAcIos orro'), so the
opening words are compared, not matched. The chair and the secretaries, who read
whole reports aloud, are never stored.

When the archive is down (502 for most of 14 and 15 December 2026),
tools/ec_wayback.py reads the Internet Archive's copies of the same files.

WHO SPOKE. The minutes print two surnames and a given name. It is joined to a
member when exactly one who voted within three months of the sitting (before
June 2012, when the votes begin, one on the members' register) is close enough
to it letter by letter, and no other is near; otherwise the minutes' own name
stands. Party: only for the term now sitting, the one the roster covers.

Exit codes as every chamber collector: 0, 3 (stored with gaps), 1.
"""

from __future__ import annotations

import contextlib
import datetime
import difflib
import html
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import unicodedata
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import chamber_store as cs, ocr  # noqa: E402
from src.http import FetchError  # noqa: E402

CC = "ec"
FEED = "ec-chamber"
READER = "ec-1"
HOST = "archivo.asambleanacional.gob.ec"
BASE = "https://" + HOST
TIMEOUT = 300
SLOW = 900                     # seconds a file may take in all: the archive sometimes trickles 2 KB a second,
#                                which no read timeout notices (13 December 2026: 22 minutes for 2 MB)
SLOW_STOP = 2                  # files in a row that slow: the rest wait for another day
PAGE = 100
MAX_PAGES = 600
CHAMBER = "Asamblea Nacional"
# The entries' titles name the term; (first day, the words searched for).
TERMS = (("2025-05-14", "2025-2027"), ("2025-05-14", "2025-2029"), ("2023-11-17", "2023-2025"),
         ("2021-05-14", "2021-2023"), ("2019-05-14", "2019-2021"), ("2017-05-14", "2017-2019"),
         ("2015-05-14", "2015-2017"), ("2013-05-14", "2013-2015"), ("2011-07-31", "2011-2013"),
         ("2009-07-31", "2009-2011"))
WEEKLY_BACK = 300              # days a weekly run looks back for minutes it has not read
WEEKLY_MAX = 6                 # ... and the most it reads
NEAR_DAYS = 92
SITTING_TERM = "2025-05-14"


def configure(client):
    if hasattr(client, "set_host_throttle"):
        client.set_host_throttle(HOST, 2.0)


def fold(text):
    norm = unicodedata.normalize("NFKD", text or "")
    return "".join(c for c in norm if not unicodedata.combining(c)).lower()


def like(a, b):
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()


# --- the archive's list ------------------------------------------------------------------

_TITLE = re.compile(r"^actas?[\s-]+(?:de\s+la\s+)?(?:asamblea\s+nacional\s+)?20\d\d\s*-\s*20\d\d\b")
_ISO = re.compile(r"\b(20\d\d)-(\d\d)-(\d\d)\b")
_US = re.compile(r"\b(\d{1,2})/(\d{1,2})/(20\d\d)\b")


def listed_date(text):
    """'2024-02-08' or the older entries' month first '10/28/2010'."""
    m = _ISO.search(text)
    if m:
        y, mo, d = (int(x) for x in m.groups())
    else:
        m = _US.search(text)
        if not m:
            return None
        mo, d, y = (int(x) for x in m.groups())
        if mo > 12:
            mo, d = d, mo
    try:
        return datetime.date(y, mo, d).isoformat()
    except ValueError:
        return None


def entries(page):
    """[{'slug', 'date', 'filed', 'acta', 'pdf', 'id'}] of a list page: the plenary's minutes only."""
    out = []
    for art in re.findall(r"<article.*?</article>", page, re.S):
        slug = re.search(r'href="/index\.php/([^"?;]+)"', art)
        head = re.search(r'title="([^"]*)"', art)
        if not slug or not head or not _TITLE.match(" ".join(fold(html.unescape(head.group(1))).split())):
            continue
        thumb = re.search(r'src="(/uploads/r/(?!static)[^"]+?)_14\d\.\w+"', art)
        words = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", art)).split())
        after = re.split(r"documental simple|Subserie", words, maxsplit=1)[-1]
        acta = re.search(r"\bACTA\s+(?:N\W{0,4})?(\d{1,4}(?:\s?-?[A-Z]\b)?)", after[:120], re.I) or \
            (re.search(r"(?:^|[/_])(\d{1,4}(?:-[A-Z])?)_+20\d{6}$", thumb.group(1)) if thumb else None)
        filed = re.search(r"_+(20\d\d)(\d\d)(\d\d)$", thumb.group(1)) if thumb else None
        filed = listed_date("-".join(filed.groups())) if filed else None
        out.append({"slug": html.unescape(slug.group(1)), "date": listed_date(after[:60]) or filed, "filed": filed,
                    "acta": acta.group(1) if acta else "", "pdf": thumb.group(1) + ".pdf" if thumb else None,
                    # The file's folder is its own checksum: 18 files are entered twice.
                    "id": "archivo/" + (thumb.group(1).split("/")[-2][:16] if thumb else html.unescape(slug.group(1)))})
    return out


def count(page):
    m = re.search(r"Mostrando\s+(\d+)\s+resultados?", page)
    return int(m.group(1)) if m else None


def listing(run, since, until):
    """Every sitting the archive lists in the window, newest first."""
    out, ends = {}, None
    for i, (first, term) in enumerate(TERMS):
        ends = next((f for f, _t in reversed(TERMS[:i]) if f > first), "9999")
        if first > until or ends <= since:
            continue
        page_no = 1
        while True:
            url = BASE + "/index.php/informationobject/browse?" + urllib.parse.urlencode(
                {"topLod": 0, "onlyMedia": 1, "sq0": 'actas "{0}"'.format(term), "sf0": "title", "limit": PAGE, "page": page_no})
            page = run.client.get_bytes(url, FEED, "list-{0}-{1}".format(term, page_no), archive=False,
                                        timeout=TIMEOUT).decode("utf-8", "replace")
            n = count(page)
            if n is None:
                break                                  # none listed
            for e in entries(page):
                if e["date"] and since <= e["date"] <= until:
                    out.setdefault(e["id"], e)
            if page_no * PAGE >= n:
                break
            page_no += 1
    return sorted(out.values(), key=lambda e: (e["date"], e["slug"]), reverse=True)


# --- the minutes' text -------------------------------------------------------------------

MIN_LAYER = 100                # characters a page below which a scan has no text layer


def pdf_text(raw):
    """(text, pages) by pdftotext in reading order: the scanner's text layer."""
    with tempfile.NamedTemporaryFile(suffix=".pdf") as fh:
        fh.write(raw)
        fh.flush()
        out = subprocess.run([ocr_path("pdftotext"), "-enc", "UTF-8", fh.name, "-"], check=True,
                             capture_output=True, timeout=300).stdout.decode("utf-8", "replace")
    return out, max(1, out.count("\f"))


def ocr_path(name):
    return shutil.which(name) or "/opt/homebrew/bin/" + name


def minutes(raw):
    """(text, reader) of a set of minutes: the scan's own text layer, else the
    pages read here by Tesseract (about a second a page); (None, why) where
    neither is to be had."""
    text, pages = pdf_text(raw)
    if len(text) >= MIN_LAYER * pages:
        return text, "layer"
    got = ocr.rendered_pdf_text(raw, lang="spa", max_pages=MAX_PAGES)
    if got is None:
        return None, "a scan with no text layer, and " + (ocr.why_not("spa") or "no pdftoppm here")
    return "\f".join(t for _n, t in got), "ocr"


MONTHS = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
          "noviembre", "diciembre")
_PRINTED = re.compile(r"^\W*([0-9OIl]{1,2})\s+de\s+([a-z]{4,12})\s+de[l]?\s+([0-9ol]{4})\W*$")


def printed_date(text):
    """The date under the acta's number on its first page, where legible."""
    for line in text[:3000].splitlines():
        m = _PRINTED.match(fold(line).strip())
        if not m:
            continue
        month = max(MONTHS, key=lambda w: like(w, m.group(2)))
        try:
            day, year = (int(g.replace("o", "0").replace("l", "1").replace("i", "1")) for g in (m.group(1), m.group(3)))
            return datetime.date(year, MONTHS.index(month) + 1, day).isoformat() if like(month, m.group(2)) > 0.7 \
                else None
        except ValueError:
            return None
    return None


def sitting_date(printed, filed, listed):
    """The day two of the three agree on (the minutes' first page, the file's
    name, the archive's entry: the archive files acta 969 of 15 October 2024
    under 2025), else the minutes' own, else the file's."""
    if listed in (printed, filed) or not (printed or filed):
        return listed
    return printed or filed


_OPEN = re.compile(r"^\W{0,3}(EL|LA|E[Ll1I]|L[Aa])\s+(\S{4,14})[\s.,]+(\S.{2,70}?)\s*(?:[.'’\"”,;:]+(?=\s|$)|\.(?=\S))\s*(.*)$")
_GUEST = re.compile(r"^\W{0,3}INTERVENCI\S{1,3}\s+DE(?:L|\s+LA|\s+EL)?\s+(.{5,200}?)\.(?:\s+(.*))?$")
_MOVE = re.compile(r"^\W{0,3}(?:RE\W?)?ASUME\s+LA\s+DIRECCI", re.I)
_PAGE_NO = re.compile(r"^\W*p\S{2,6}na\s+\S+\s+de\s+\S+\W*$", re.I)
_ACTA = re.compile(r"^\W*acta\s+\S{1,6}(?:\s?-?\s?[a-z])?\W*$", re.I)
_CHAIRS = ("presidente", "presidenta", "vicepresidente", "vicepresidenta", "secretario", "secretaria",
           "prosecretario", "prosecretaria")
_ITEM = re.compile(r"^.{0,160}?[\"“”'‘]\s*(?:punto\s+)?(\d{1,2})\s*[.,]\s+([A-ZÁÉÍÓÚÑ].{15,400}?)(?:[.]\s*[-\"“”]|[\"“”]|$)",
                   re.S)
_PEOPLE = re.compile(r"\b(?:SE[ÑN]ORA?|DOCTORA?|ABOGAD[OA]|ECONOMISTA|INGENIER[OA]|LICENCIAD[OA]|MAG[IÍ]STER|MINISTR[OA]|"
                     r"CIUDADAN[OA]|ARQUITECT[OA]|GENERAL|CORONEL|PROFESORA?)\b")


def upper_share(text):
    letters = [c for c in text if c.isalpha()]
    return sum(c.isupper() for c in letters) / len(letters) if letters else 0


def opening(line):
    """(kind, name, rest) of a line that opens a contribution, else None.
    kind: 'member', 'chair', 'minister' or 'guest'."""
    m = _OPEN.match(line)
    if m:
        second, name, rest = fold(m.group(2)), " ".join(m.group(3).split()), m.group(4)
        word = re.sub(r"[^a-z]", "", fold(name).split()[0]) if name.split() else ""
        if like(second, "asambleista") >= 0.72:
            return ("member", name, rest) if upper_share(name) >= 0.5 and len(name.split()) <= 7 else None
        if second[:2] == "se" and max(like(second, "senor"), like(second, "senora")) >= 0.6:
            if max(like(word, c) for c in _CHAIRS) >= 0.75:
                return "chair", name, rest
            if upper_share(name) >= 0.6 and upper_share(m.group(2)) >= 0.5:
                return ("minister" if like(word[:8], "ministro") >= 0.8 else "guest"), name, rest
        return None
    m = _GUEST.match(line)
    if m and upper_share(m.group(1)) >= 0.7:
        who = m.group(1)
        kind = "member" if like(fold(who.split()[0]), "asambleista") >= 0.72 else \
            "minister" if "ministr" in fold(who.split(",")[0]) else "guest"
        if kind == "member":
            who = " ".join(who.split()[1:]).split(",")[0]
        return kind, who, m.group(2) or ""
    return None


def body_lines(text):
    """The minutes' lines without the running heads and page numbers."""
    skip = 0
    for line in text.replace("\f", "\n\f").splitlines():
        line = line.strip("\f ").rstrip()
        low = fold(line)
        if _PAGE_NO.match(line):
            skip = 0
            continue
        if 12 <= len(line) <= 32 and like(low, "republica del ecuador") >= 0.6:
            skip = 4                                   # the crest's scrawl, down to 'Acta 898'
            continue
        if _ACTA.match(line):
            skip = 0
            continue
        if skip and line:
            skip -= 1
            if len(line) < 25 and not re.search(r"[a-záéíóú]{4,}\s+[a-záéíóú]{2,}", line):
                continue
            skip = 0
        line = re.sub(r"^\s*[|¦]\s+|\s+[|¦]\s*$", "", line)
        yield re.sub(r"(?:\s+|(?<=\.))[-=_.~]*[-=_]{3,}[\W_mno]*$", "", line)                  # the typed rule: '. ------'



def contributions(text):
    """[{'kind', 'name', 'text', 'debate'}] in order."""
    out, cur, debate, held = [], None, "", ""

    def close():
        nonlocal debate
        if cur is None:
            return
        cur["text"] = paragraphs(cur.pop("lines"))
        if cur["kind"] == "chair":
            m = _ITEM.match(cur["text"][:700].replace("\n", " "))
            if m:
                debate = " ".join(m.group(2).split())
    lines = list(body_lines(text)) + [""]
    for i, line in enumerate(lines):
        if held:
            line, held = held + " " + line, ""
        got = opening(line) if line else None
        if got is None and line and upper_share(line) >= 0.7 and len(line) < 400:
            if _MOVE.match(line):
                got = ("chair", "", "")
            elif re.match(r"^\W{0,3}(?:INTERVENCI|(?:EL|LA)\s+ASAMBLE)", line) and i + 1 < len(lines) and \
                    any(lines[i + 1:i + 3]):
                held = line                            # the name runs on to the next line
                continue
        if got:
            kind, name, rest = got
            if cur is not None and kind == cur["kind"] == "guest" and like(fold(name), fold(cur["name"])) > 0.8:
                cur["lines"].append(rest)              # a guest's heading, printed again on each page
                continue
            close()
            cur = {"kind": kind, "name": name, "debate": debate, "lines": [rest]}
            out.append(cur)
        elif cur is not None:
            cur["lines"].append(line)
    close()
    for t in out:
        t.setdefault("text", "")
    return out


def paragraphs(lines):
    """The scan's lines joined; a blank one ends a paragraph only after a full stop."""
    out, buf = [], ""
    for line in lines:
        line = " ".join((line or "").split())
        if not line:
            if buf and buf[-1] in ".?!\"”":
                out.append(buf)
                buf = ""
        elif buf.endswith("-") and line[:1].islower():
            buf = buf[:-1] + line
        else:
            buf = (buf + " " + line).strip()
    if buf:
        out.append(buf)
    return "\n".join(out)


# --- who spoke ---------------------------------------------------------------------------

def tokens(name):
    letters = fold(name).translate(str.maketrans("0159", "olso"))         # the scanner's digits in a name
    return [t for t in re.findall(r"[a-z]+", letters) if len(t) > 1 and t not in ("de", "la", "del", "los")]


def closeness(want, have):
    """0 to 1: how well each word of the minutes' name finds its own word in a member's."""
    left, total, weight = list(have), 0.0, 0
    for w in want:
        if not left:
            return 0.0
        best = max(left, key=lambda h: like(w, h))
        score = like(w, best)
        if score < 0.45:
            return 0.0
        left.remove(best)
        total += score * len(w)
        weight += len(w)
    return total / weight if weight else 0.0


def resolve(name, people):
    """The one member the minutes' name is close to, else None."""
    want = tokens(name)
    if len(want) < 2:
        return None
    ranked = sorted(((closeness(want, tokens(p)), p) for p in people), reverse=True)
    if not ranked or ranked[0][0] < 0.82:
        return None
    if len(ranked) > 1 and ranked[0][0] - ranked[1][0] < 0.06:
        return None
    return ranked[0][1]


class Roll:
    """Who sat about a date, and the party of those who sit now."""

    def __init__(self, conn):
        self.conn, self.cache = conn, {}
        self.register = [r[0] for r in conn.execute("SELECT name FROM ec_members")]
        self.parties = [(tokens(n), p) for n, p in conn.execute(
            "SELECT name, party FROM ec_roster WHERE party IS NOT NULL")]

    def near(self, date):
        month = date[:7]
        if month not in self.cache:
            mid = datetime.date.fromisoformat(month + "-15")
            a, b = ((mid + datetime.timedelta(days=d)).isoformat() for d in (-NEAR_DAYS, NEAR_DAYS))
            rows = self.conn.execute("SELECT DISTINCT v.name, v.name_key FROM ec_divisions d JOIN ec_votes v ON "
                                     "v.division_key = d.division_key WHERE d.date>=? AND d.date<=?", (a, b))
            self.cache[month] = list({k: n for n, k in rows}.values()) or self.register
        return self.cache[month]

    def party(self, name, date):
        if date < SITTING_TERM:
            return None
        hits = {p for t, p in self.parties if set(t) == set(tokens(name))}
        return hits.pop() if len(hits) == 1 else None


_SMALL = {"de", "del", "la", "las", "los", "y"}


def proper(name):
    words = [w.lower() for w in (name or "").split()]
    return " ".join(w if i and w in _SMALL else w[:1].upper() + w[1:] for i, w in enumerate(words))


# --- the run -----------------------------------------------------------------------------

def speeches(run):
    until = run.until or run.today
    since = run.since if run.until else min(run.since, (datetime.date.fromisoformat(run.today)
                                                        - datetime.timedelta(days=WEEKLY_BACK)).isoformat())
    listed = listing(run, since, until)
    if not listed and run.until:
        run.gap("the Asamblea's archive lists no plenary minutes from {0} to {1}".format(since, until))
        return
    todo, closed = [], 0
    for e in listed:
        version, status = cs.read_state(run.conn, CC, e["id"])
        if status == "read" and version == READER:
            continue
        if e["pdf"]:
            todo.append(e)
        else:
            closed += 1
    run.log("  [archivo] {0} sittings listed {1} to {2}; {3} to read, {4} with no file open".format(
        len(listed), since, until, len(todo), closed))
    if not run.until:
        todo = todo[:WEEKLY_MAX]
    roll, slow = Roll(run.conn), 0
    for i, e in enumerate(todo):
        if run.out_of_time("plenary minutes", len(todo) - i):
            return
        try:
            process(run, e, roll)
            slow = 0
        except TooSlow as exc:
            slow += 1
            run.gap("acta {0} of {1} ({2}): {3}".format(e["acta"] or "?", e["date"], e["slug"], exc))
            if slow == SLOW_STOP:
                run.gap("the archive is too slow today: {0} set(s) of minutes left for the next run".format(
                    len(todo) - i - 1))
                return
        except (FetchError, subprocess.SubprocessError, OSError) as exc:
            run.gap("acta {0} of {1} ({2}): {3}: {4}".format(e["acta"] or "?", e["date"], e["slug"],
                                                             type(exc).__name__, str(exc)[:120]))


class TooSlow(Exception):
    """Not an OSError: the client would take one for a failure to retry."""


@contextlib.contextmanager
def within(seconds):
    """Raise TooSlow when the block takes longer; no limit off the main thread."""
    if threading.current_thread() is not threading.main_thread():
        yield
        return

    def late(_signum, _frame):
        raise TooSlow("not read in {0} seconds".format(seconds))
    before = signal.signal(signal.SIGALRM, late)
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, before)


def process(run, entry, roll):
    with within(SLOW):
        raw = run.client.get_bytes(entry.get("copy") or BASE + entry["pdf"], FEED, "acta-" + entry["slug"][:60], archive=False,
                                   timeout=TIMEOUT)
    doc_id, url = entry["id"], entry.get("copy") or BASE + "/index.php/" + entry["slug"]
    if not raw.startswith(b"%PDF"):
        run.gap("acta {0} of {1} ({2}): the file is not a PDF".format(entry["acta"] or "?", entry["date"],
                                                                      entry["slug"]))
        return
    if entry.get("copy") and b"%%EOF" not in raw[-2048:]:
        run.gap("acta {0} ({1}): the copy is cut short at {2} bytes".format(entry["acta"], entry["slug"], len(raw)),
                permanent=True)
        return
    text, reader = minutes(raw)
    if text is None:
        run.gap("acta {0} of {1} ({2}): {3}".format(entry["acta"] or "?", entry["date"], entry["slug"], reader))
        return
    if entry.get("copy"):                  # no entry of the archive's beside it: the copy's own date, in its term
        date = next((d for d in (printed_date(text), entry["filed"]) if d and entry["term"][0] <= d <= entry["term"][1]),
                    None)
        if not date:
            run.gap("acta {0} ({1}): no date to be read in the copy".format(entry["acta"], entry["slug"]), permanent=True)
            return
    else:
        date = sitting_date(printed_date(text), entry["filed"], entry["date"])
    said = contributions(text)
    people = roll.near(date)
    matched = chars = members = named = 0
    for i, t in enumerate(said, 1):
        if t["kind"] == "chair" or len(t["text"]) < 3:
            continue
        chars += len(t["text"])
        hit = None
        if t["kind"] == "member":
            members += 1
            hit = resolve(t["name"], people)
            named += hit is not None
        about = cs.classify_title(run.taxes, t["debate"])
        m = cs.classify_speech(run.taxes, t["text"], about)
        if not m:
            continue
        matched += 1
        debate = t["debate"] or "Sesión del Pleno" + (", acta " + entry["acta"] if entry["acta"] else "")
        run.speech({"speech_id": "{0}#{1}".format(doc_id, i), "doc_id": doc_id, "date": date, "chamber": CHAMBER,
                    "debate_id": cs.short_id(doc_id, debate), "debate": debate,
                    "speaker": proper(hit or t["name"]), "party": roll.party(hit, date) if hit else None,
                    "role": t["kind"], "person_id": hit, "text": t["text"], "url": url,
                    "title_areas": about.areas}, m)
    run.read(doc_id, "speeches", date, READER, len(said), matched, chars, "read")
    run.log("  [archivo] acta {0} {1}: {2} contribution(s), {3} of {4} by a member joined to the roll, "
            "{5} on our ground{6}".format(entry["acta"] or entry["slug"], date, len(said), named, members, matched,
                                          " (read by OCR)" if reader == "ocr" else ""))
    if not said:
        run.gap("acta {0} of {1} ({2}): no speaker found in {3} characters of text".format(
            entry["acta"] or "?", date, entry["slug"], len(text)), permanent=True)


if __name__ == "__main__":
    sys.exit(cs.main(CC, {"speeches": speeches}, doc=__doc__, configure=configure))
