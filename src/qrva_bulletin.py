"""Belgium: a written question and its answer from the Chamber's printed
bulletin, 'Questions et Réponses écrites / Schriftelijke Vragen en Antwoorden'
(QRVA), for the questions whose own page the Chamber's firewall rejects.

Built 24 December 2026. 25 questions on our ground of 2014-18 had their page
on www.lachambre.be answer 'Request Rejected' (the firewall's, every time; not
got round), and the open data holds an empty record (204) for them. Each
question's dossier id names the bulletin it first appeared in
('53-B151-0670-1251-2013201416282': legislature 53, bulletin 151, its DO number
2013201416282). The bulletins are the Chamber's own PDFs, served without check
at /QRVA/pdf/<leg>/<leg>K<nnnn>.pdf.

A BULLETIN, set in two columns (French left, Dutch right), has the late
questions (section II: asked, not answered in time) and the questions with
their answers (section III). Each question opens on 'DO <number>'; in section
III its answer follows under 'Réponse du ... / Antwoord van ...'. A question is
looked for from its own bulletin on, until a bulletin answers it or the
legislature's bulletins run out.
"""

from __future__ import annotations

import html
import re
import shutil
import subprocess
import tempfile

HOST = "https://www.lachambre.be"
PDF = HOST + "/QRVA/pdf/{0}/{0}K{1:04d}.pdf"
_WORD = re.compile(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>')
_PAGE = re.compile(r'<page width="([\d.]+)" height="([\d.]+)">')
_DOSSIER = re.compile(r"^(\d+)-B(\d{3}|xxx)-\d+-\d+-(\d{13})$")
_DO = re.compile(r"^DO (\d{13})$")
_SECTION = re.compile(r"^(I|II|III|IV)\. ")
_ANSWER = {"fr": re.compile(r"^Réponse (du|de la|de l)\b"), "nl": re.compile(r"^Antwoord van\b")}
_HEAD = re.compile(r"^(CHAMBRE|KAMER)\s+\d+e\s|^QRVA \d+ \d+$|^\d{1,4}$|^\d{2}-\d{2}-\d{4}$|^\d+ QRVA \d+ \d+$|^QRVA \d+ \d+ \d+$")
_RUNNING = re.compile(r"SESSION DE LA \d+e|ZITTING VAN DE \d+e|ZITTINGSPERIODE|LÉGISLATURE")
# The next minister's heading, printed between the last answer and the next question.
_MINISTER = re.compile(r"^(Vice-)?(premi(er|ère) ministre|eerste ?minister|ministre|minister|secrétaire d'État|"
                       r"staatssecretaris)\b", re.I)
_DATE = re.compile(r"\b(\d{1,2}) (\w+) (\d{4})\b")
MONTHS = {"janvier": 1, "février": 2, "mars": 3, "avril": 4, "mai": 5, "juin": 6, "juillet": 7, "août": 8,
          "septembre": 9, "octobre": 10, "novembre": 11, "décembre": 12,
          "januari": 1, "februari": 2, "maart": 3, "april": 4, "juni": 6, "juli": 7, "augustus": 8,
          "oktober": 10}


def where(dossier):
    """(legislature, bulletin, DO number) of a dossier id, or None; bulletin
    None where the page names none ('Bxxx')."""
    m = _DOSSIER.match(dossier or "")
    if not m:
        return None
    return int(m.group(1)), (None if m.group(2) == "xxx" else int(m.group(2))), m.group(3)


def estimate(anchors, leg, date, margin=3):
    """The bulletin to start looking in for a question of `leg` asked on `date`
    whose page names no bulletin: the latest bulletin of a question of the same
    legislature asked on or before that day, less a margin. anchors: [(leg, date,
    bulletin), ...]. None without one."""
    before = [b for l, d, b in anchors if l == leg and d and d <= date]
    return max(1, max(before) - margin) if before else None


def boxes(raw):
    exe = shutil.which("pdftotext") or "/opt/homebrew/bin/pdftotext"
    with tempfile.NamedTemporaryFile(suffix=".pdf") as fh:
        fh.write(raw)
        fh.flush()
        return subprocess.run([exe, "-bbox", "-enc", "UTF-8", fh.name, "-"], check=True, capture_output=True,
                              timeout=600).stdout.decode("utf-8", "replace")


def columns(xml):
    """{'left': [line, ...], 'right': [line, ...]}: each column's printed lines, in
    order. Which language stands left is the question's: the asker's own (the
    53rd legislature printed French left throughout, the 54th the asker's first)."""
    out = {"left": [], "right": []}
    for page in xml.split("<page ")[1:]:
        size = _PAGE.match("<page " + page)
        middle = float(size.group(1)) / 2 if size else 297.6
        for lang, side in (("left", lambda x: x < middle), ("right", lambda x: x >= middle)):
            words = sorted((float(y0) + float(y1), float(x0), html.unescape(w))
                           for x0, y0, _x1, y1, w in _WORD.findall(page) if side(float(x0)))
            line, at = [], None
            for y, x, w in words:
                if at is not None and y - at > 6:
                    out[lang].append(" ".join(w for _x, w in sorted(line)))
                    line = []
                if not line:
                    at = y
                line.append((x, w))
            if line:
                out[lang].append(" ".join(w for _x, w in sorted(line)))
    return out


def language(lines):
    head = " ".join(lines[:2])
    return "nl" if re.search(r"\bVraag nr\.", head) else "fr" if re.search(r"\bQuestion n°", head) else None


def blocks(lines):
    """{DO number: [[lines], ...]} of one column. One question sent to several
    ministers keeps its DO number and takes a number of each minister's ('Vraag
    nr. 1220' to Justice, 'nr. 1341' to the Interior): each is a block."""
    out, current = {}, None
    for text in lines:
        do = _DO.match(text)
        if do:
            current = []
            out.setdefault(do.group(1), []).append(current)
            continue
        if _SECTION.match(text) and len(text) > 40:
            current = None
        elif current is not None and not _HEAD.match(text) and not _RUNNING.search(text):
            current.append(text)
    return out


def number_of(lines):
    m = re.search(r"\b(?:Vraag nr\.|Question n°)\s*(\d+)", " ".join(lines[:2]))
    return int(m.group(1)) if m else None


def asker_language(lines):
    m = re.search(r"\((N|Fr|D)\.\)", " ".join(lines[:4]))
    return {"N": "nl", "Fr": "fr", "D": "fr"}.get(m.group(1)) if m else None


def answered_at(lines, lang):
    if lang not in _ANSWER:
        return None
    return next((i for i, t in enumerate(lines) if _ANSWER[lang].match(t)), None)


def date_of(text):
    for d, month, y in _DATE.findall(text or ""):
        if month.lower() in MONTHS:
            return "{0}-{1:02d}-{2:02d}".format(y, MONTHS[month.lower()], int(d))
    return None


def joined(lines):
    """Lines into paragraphs, words cut at the line's end mended."""
    text = ""
    for line in lines:
        if text.endswith("-") and line[:1].islower():
            text = text[:-1] + line
        else:
            text = (text + " " + line) if text else line
    return " ".join(text.split())


def read(lines, lang):
    """{'answered', 'question', 'answer', 'answered_on', 'minister'} of one block's lines."""
    cut = answered_at(lines, lang)
    if cut is None:
        return {"answered": False, "question": joined(lines), "answer": None, "answered_on": None, "minister": None}
    head = []
    for t in lines[cut:]:
        head.append(t)
        if t.rstrip().endswith(":"):
            break
    body = lines[cut + len(head):]
    # The next minister's heading (over up to four lines) after the answer's last sentence.
    for i in range(max(1, len(body) - 4), len(body)):
        if _MINISTER.match(body[i]) and re.search(r"[.)?!:\"»]$", body[i - 1].rstrip()):
            body = body[:i]
            break
    return {"answered": True, "question": joined(lines[:cut]), "answer": joined(body),
            "answered_on": date_of(joined(head)), "minister": joined(head).rstrip(":")}


def find(bulletin_text, number, lang=None, question=None):
    """The block of DO `number` (and of that minister's question number, where
    given) in a bulletin, read in `lang`, or else in the asker's own language;
    the answered one where it is printed twice (listed late, then answered). None
    when the bulletin does not print it."""
    found = {}
    for side in ("left", "right"):
        for block in blocks(bulletin_text[side]).get(number, []):
            if question is not None and number_of(block) != int(question):
                continue
            tongue = language(block)
            if tongue and (tongue not in found or answered_at(block, tongue) is not None):
                found[tongue] = block
    if not found:
        return None
    own = asker_language(next(iter(found.values())))
    use = next((k for k in (lang, own, "nl", "fr") if k in found), None)
    return dict(read(found[use], use), language=use)
