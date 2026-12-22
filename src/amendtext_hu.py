"""Hungary (Országgyűlés): the amendment a recorded vote names (20 October
2026).

src/amendtext.py is the design; this is the Országgyűlés's source and
identifiers.

THE GAP. A Hungarian vote on an amendment carries no words of its own: its
motion is a sub-document number ('324/5', the fifth sub-document of paper
T/324), its outcome the record's formula ("módosító javaslat fenntartása
elutasítva": an amendment its mover maintained, rejected; "összegző
módosító javaslat ... elfogadva": the Legislation Committee's summary
amendment, adopted). The vote takes its paper's areas (src/hu_store.py), so
an amendment putting our ground into an unrelated bill is invisible.
Measured on the store of 20 October 2026 (sha d7507c6853d0): 67 such votes
in karzat's record to 28 August 2026; the W-API's record of the term to 19
October holds more (tools/hu_rollcalls.py --summary).

THE SOURCE. Each sub-document is a PDF beside its paper's own text, whose
link the W-API gives (iromany, "Irományszöveg":
https://www.parlament.hu/irom43/00324/00324.pdf): sub-document 5 is
.../00324/00324-0005.pdf. www.parlament.hu's robots.txt disallows nothing
(read from the Mini, 20 October 2026), and the PDFs answer the Mini without
the CAPTCHA (the Office's IP exception of 14 October 2026); elsewhere the
CAPTCHA page is a gap, never worked around. Fetched through the guarded
client, robots.txt asked.

THE LINK, by the House's own identifiers only: the vote's motion
('<izon>/<n>') -> the paper's PDF link with '-<n, four digits>' -> the
PDF's own "Iromány száma: T/324/5." line, which must name the same paper
number and sub-document, else the text is not used (a gap). A scanned PDF
whose number the text layer garbles ("T]4 [4") is accepted only when its
"... javaslat címe:" line is the paper's title; otherwise it is a gap.

THE PURPOSE is what the amendment changes: from its heading ("Módosító
javaslat", "Összegző módosító javaslat", "Túlterjeszkedő módosító
javaslat", "Zárószavazás előtti módosító javaslat") to "Indokolás" (the
justification), which stays in the body: a term there is review only. The
header above the heading (mover, the bill's title, the committee) is not
the purpose either: the bill's own title is already the vote's.
"""

from __future__ import annotations

import re

from src import amendtext, hu_store

FEED = "hu-amendment-text"
HOST_THROTTLE_S = 1.0
PURPOSE_CHARS = amendtext.OPERATIVE_CHARS
TERM_DIR = "https://www.parlament.hu/irom{1}/{0:0>5}/{0:0>5}"      # the term's own folder

_NUMBER = re.compile(r"Iromány\s*száma\s*:\s*([A-Z])\s*/\s*(\d+)\s*/\s*(\d+)", re.I)
# Headings may come glued ("Zárószavazáselőttimódosítójavaslat", a spaceless
# text layer) or with a reason after them ("Módosító javaslat
# alaptörvény-ellenesség kiküszöbölése érdekében", the HHSZ 79. § (2)
# amendment after a constitutional challenge).
# A 2007 scan's text layer adds punctuation and splits words ("Kapcsolódó
# módosító javaslat!", "Bizottsági módosító javasla t", "Módosító javaslat ?",
# irom38, probed 22 December 2026).
_HEADING = re.compile(r"^\s*(?:(?:Összegző|Túlterjeszkedő|Zárószavazás\s*el\s?őtti|Részletes\s*vitát\s*"
                      r"lezáró\s*bizottsági|Kapcsolódó|Bizottsági)\s*)?[Mm]ódosító\s*javasla\s?t(?:\s*\d+)?"
                      r"(?:\s+[^\n]{1,80}?\s+érdekében)?\s*[!?.]?\s*$", re.M)
# No heading the text layer kept (an OCR scan garbles it): the first point
# of the standard form opens the amendment.
_FIRST_POINT = re.compile(r"^\s*Módosítópont\s*sorszáma\s*:", re.M)
_REASONS = re.compile(r"^\s*Indokolás\s*$", re.M)
_TITLE = re.compile(r"javaslat\s+címe\s*:\s*(.+?)(?:\n[A-ZÁÉÍÓÖŐÚÜŰ][^\n]{0,60}:|\n\s*Önálló|\n\s*A módosító|"
                    r"\n\s*(?:Összegző|Túlterjeszkedő)?\s*[Mm]ódosító)", re.S)
_MOVER = re.compile(r"Benyújtók?\s*:\s*([^\n]+)")
# Before 2014 an amendment is a letter to the Speaker: the House's number is a
# rubber stamp the text layer garbles, the body names the bill ("a T/6391.
# számú törvényjavaslathoz az alábbi módosító javaslatot terjesztem elő:").
# A 2013 letter may end that sentence with a full stop, and its text layer
# splits words ("javaslato t / terjeszti el ő.", irom39/11210/11210-0014).
_LETTER = re.compile(r"(?:(?:terjeszt\w*|ny[úu]jt\w*|beny[úu]jt\w*|tesz\w*|javaso\w*)\s*(?:el\s?[őöo]|be)?\s*:"
                     r"|terjeszt\w*\s+el\s?[őöo]\s*\.)", re.I)
_LETTER_REASONS = re.compile(r"^\s*I\s*N\s*D\s*O\s*K\s*O\s*L\s*[ÁA]\s*S\s*:?\s*$", re.M | re.I)
_MOTION = re.compile(r"^(\d+)/(\d+)$")


def _fold(text):
    return re.sub(r"\s+", "", hu_store.norm(text or "")).lower()


def pdf_url(paper_url, izon, sub, date=None):
    """The sub-document's PDF beside the paper's own (the W-API's link); an
    earlier term's vote in that term's folder (the papers stored are the
    current term's). Until 11 December 2026 every vote since 2006 was asked
    of irom43, and 17,700 were not found."""
    if hu_store.past_term(date):
        paper_url = None
    m = re.match(r"^(https://www\.parlament\.hu/irom\d+/\d+/\d+)\.pdf$", paper_url or "")
    base = m.group(1) if m else TERM_DIR.format(int(izon), hu_store.term_of(date) or max(hu_store.TERM_STARTS))
    return "{0}-{1:0>4}.pdf".format(base, int(sub))


def own_number(text):
    """(letter, izon, sub) from the PDF's "Iromány száma: T/324/5." line, or None."""
    m = _NUMBER.search(text or "")
    return (m.group(1).upper(), m.group(2), m.group(3)) if m else None


def own_title(text):
    m = _TITLE.search(text or "")
    return hu_store.norm(m.group(1)) if m else None


def purpose(text):
    """What the amendment changes: from its heading to "Indokolás"."""
    t = text or ""
    h = _HEADING.search(t)
    start = h.end() if h else None
    if start is None:
        p = _FIRST_POINT.search(t)
        if not p:
            return ""
        start = p.start()
    r = _REASONS.search(t, start)
    return t[start:r.start() if r else len(t)].strip()


def names_paper(text, izon):
    """True when the letter names the bill it amends by the House's number."""
    # a 2007 text layer runs words together ("szólóT/4118. számú"), so only a
    # capital, digit or slash before the letter rules a match out
    # and a 2008 scan reads the slash as a lone "l", "I" or "|" between spaces
    # ("szóló T l 6374 számú"); "T14477" or '2"/6667' are not taken (a guess)
    return bool(re.search(r"(?<![A-Z0-9/])[A-Z](?:\s*/\s*|\s+[lI|]\s+){0}(?!\s*\d)\s*[./]?".format(int(izon)),
                          text or ""))


def letter_purpose(text):
    """What a letter's amendment changes: after "... terjesztem elő:" to
    "Indokolás". The sentence before it carries the bill's title, which is
    the vote's already and not what the amendment does."""
    t = text or ""
    h = _LETTER.search(t)
    if not h:
        return ""
    r = _LETTER_REASONS.search(t, h.end())
    return t[h.end():r.start() if r else len(t)].strip()


class HungaryReader(amendtext.Reader):
    cc, table, key_col = "hu", "hu_divisions", "vote_ts"
    version = "1"

    def __init__(self, client):
        self.client = client
        self._tax = None

    def taxonomy(self):
        if self._tax is None:
            from src import filter as filt
            self._tax = (hu_store.load_taxonomy(),
                         filt.Watchlist(entities=[], bill_titles=[], act_shorts=[]), None)
        return self._tax

    def candidates(self, conn):
        rows = conn.execute(
            "SELECT d.vote_ts, d.date, COALESCE(d.outcome, '') || ': ' || COALESCE(d.title, ''), "
            "d.motion, d.paper_key, d.areas, p.url, COALESCE(p.title, d.title) FROM hu_divisions d "
            "LEFT JOIN hu_papers p ON p.paper_key = d.paper_key AND d.date >= '" +
            hu_store.CURRENT_FROM + "' WHERE d.motion_kind = 'amendment' AND d.outcome LIKE '%módosító%' "
            "ORDER BY d.date DESC, d.vote_ts DESC")
        return [dict(zip(("key", "date", "title", "motion", "paper_key", "areas", "paper_url",
                          "paper_title"), r)) for r in rows]

    def refs(self, row):
        m = _MOTION.match(hu_store.norm(row.get("motion")))
        if not m:
            return []
        letter = (row.get("paper_key") or "").split("/")[0] or "?"
        return ["{0}/{1}/{2}".format(letter, m.group(1), m.group(2))]

    def fetch(self, row, refs):
        izon, sub = _MOTION.match(hu_store.norm(row["motion"])).groups()
        url = pdf_url(row.get("paper_url"), izon, sub, row.get("date"))
        try:
            raw = self.client.get_bytes(url, FEED, "irom{0}-{1}-{2}".format(
                hu_store.term_of(row.get("date")) or "", izon, sub), archive=False)
        except Exception as exc:                        # noqa: BLE001 - a gap, never fatal
            return amendtext.unreadable(refs, "{0}: {1}".format(url, str(getattr(exc, "cause", exc))[:120]))
        if raw[:5] != b"%PDF-":
            head = raw.lstrip()[:2048].lower()
            what = "a CAPTCHA page" if b"captcha" in head else "not a PDF"
            return amendtext.unreadable(refs, "{0}: {1} ({2} bytes)".format(url, what, len(raw)))
        from src.prov_fetch import pdf_text
        try:
            text = pdf_text(raw, joiner="\n")
        except Exception as exc:                        # noqa: BLE001
            return amendtext.unreadable(refs, "{0}: {1}".format(url, str(exc)[:120]))
        num = own_number(text)
        if num:
            if (num[1], num[2]) != (izon, sub):
                return amendtext.unreadable(refs, "{0} names itself {1}/{2}/{3}, not {4}/{5}".format(
                    url, num[0], num[1], num[2], izon, sub))
        elif hu_store.past_term(row.get("date")) and names_paper(text, izon):
            pass        # the House's own file for that number, and the bill it names
        else:
            title = own_title(text)
            if not title or not row.get("paper_title") or _fold(title) != _fold(row["paper_title"]):
                return amendtext.unreadable(refs, "{0}: its own number could not be read (a scan?) "
                                                  "and its title does not confirm it".format(url))
        what = purpose(text) if num or not hu_store.past_term(row.get("date")) else ""
        what = what or (letter_purpose(text) or purpose(text) if hu_store.past_term(row.get("date")) else "")
        if not what:
            return amendtext.unreadable(refs, "{0}: no 'Módosító javaslat' heading found".format(url))
        mover = _MOVER.search(text)
        label = "{0} ({1})".format(refs[0], hu_store.norm(mover.group(1))[:80]) if mover else refs[0]
        return amendtext.Lookup("ok", refs=refs + [url], texts=[amendtext.entry(
            label, "amendment", refs[0], url, what, text, purpose_chars=PURPOSE_CHARS)])


def make_reader(client):
    if hasattr(client, "set_host_throttle"):
        client.set_host_throttle("www.parlament.hu", HOST_THROTTLE_S)
    return HungaryReader(client)
