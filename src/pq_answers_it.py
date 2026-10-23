"""Italy: the Government's answer to a Camera question or interpellation (21 October 2026).

src/pq_answers.py is the design; this is the Camera dei deputati's source and
identifiers.

THE QUESTIONS are tools/it_chamber.py's (it_questions): the sindacato
ispettivo of the XIX legislature from dati.camera.it's SPARQL endpoint,
keyed '19/<number>' ('19/4/09012': an interrogazione a risposta scritta is
numbered 4/..., an oral one 3/..., one in committee 5/..., an interpellanza
2/...), classified on the opening of the question's own words.

THE SOURCE. The act's page on documenti.camera.it, the "sicross" scheda the
SPARQL record links as its dc:relation:

    getDocumento.ashx?sezione=lavori&tipoDoc=sicross&idlegislatura=19
        &ramo=camera&stile=6&idDocumento=<number>

(robots.txt on documenti.camera.it disallows only two unrelated paths; asked
through the guard every run). Measured on 4/02299 (answered) and 4/09012
(not yet) on 21 October 2026, 14 KB a page:

  * <div class="testoAtto">: the question as published in the Allegato B,
    its heading ("Atto Camera / Interrogazione a risposta scritta 4-02299 /
    presentato da / GIOVINE Silvio / testo di / Mercoledì 7 febbraio 2024,
    seduta n. 240") and then the text, ending "(4-02299)";
  * <div class="testoRisposta">, only once answered: "Risposta scritta
    pubblicata Giovedì 28 maggio 2026 nell'allegato B della seduta n. 667",
    the answer in italics, and the signatory (<span class="autoreRisposta">
    "Il Sottosegretario di Stato per l'interno": Wanda Ferro);
  * "Attuale delegato a rispondere: MINISTERO DELL'INTERNO", the ministry
    that answers (the record's own words), and the first signatory with the
    Camera's person id (idPersona in the link to the deputy's page).

An oral question or interpellation is answered in the chamber or in
committee, not in the Allegato B: its page then has no testoRisposta, and
the iter says "SVOLTO" or "RISPOSTA GOVERNO" with a date. That is
'answered' with no text (the answer is in that sitting's stenografico,
which tools/it_chamber.py reads as speeches), never 'unanswered'.

THE LINK is the act's own number, from the stored key: nothing is matched on
a title.

STATUS: 'answered' with the testoRisposta, or an iter phase of an answer
(RISPOSTA PUBBLICATA, SVOLTO, RISPOSTA GOVERNO) with its date; 'withdrawn'
when the iter says RITIRATO; else 'unanswered'. The Camera publishes no due
date for an Italian question, so none is given.
"""

from __future__ import annotations

import html as htmlmod
import re

from src import pq_answers

FEED = "it-pq-answers"
LEG = 19
ACT = ("https://documenti.camera.it/apps/commonServices/getDocumento.ashx?sezione=lavori"
       "&tipoDoc=sicross&idlegislatura={0}&ramo=camera&stile=6&idDocumento={1}")
TIMEOUT = 90
ACCEPT = {"Accept": "text/html,application/xhtml+xml"}   # camera.it's hosts refuse a JSON-first Accept
MONTHS = {m: i for i, m in enumerate(
    ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto",
     "settembre", "ottobre", "novembre", "dicembre"), 1)}

_DIV = r'(?is)<div[^>]*class="{0}"[^>]*>(.*?)(?=<div[^>]*class="(?:testoRisposta|testoAtto)"|<h6>|</body>)'
_TESTO = re.compile(_DIV.format("testoAtto"))
_RISPOSTA = re.compile(_DIV.format("testoRisposta"))
_CENTRA = re.compile(r'(?is)<div class="centra">.*?</div>\s*</div>')
_AUTHOR = re.compile(r'(?is)<span class="autoreRisposta"[^>]*>(.*?)</span>\s*:?\s*(?:<a[^>]*>(.*?)</a>)?')
_PUBLISHED = re.compile(r"(?i)Risposta scritta pubblicata\s+\w+\s+(\d{1,2})\s+([a-z]+)\s+(\d{4})")
_DELEGATO = re.compile(r'(?is)Attuale delegato a rispondere:\s*</span>\s*([^<]+)')
_FIRST = re.compile(r'(?is)<span class="primoFirmatario">.*?idPersona=(\d+).*?'
                    r'<span class="nominativo">(.*?)</span>(.*?)</span>\s*</div>')
_GROUP = re.compile(r'(?is)<span class="gruppoParlamentare">(.*?)</span>')
_PHASES = re.compile(r"(?is)<h6>Fasi iter:\s*</h6>\s*<div>\s*<blockquote>(.*?)</blockquote>")
_PHASE_DATE = re.compile(r"(?i)\b(RISPOSTA PUBBLICATA|SVOLTO|RISPOSTA GOVERNO|RITIRATO|CONCLUSO)"
                         r"\b[^0-9<]*?(\d{2})/(\d{2})/(\d{4})")


def plain(fragment):
    t = re.sub(r"(?i)<br\s*/?>", "\n", fragment or "")
    t = re.sub(r"(?i)</p>", "\n", t)
    t = htmlmod.unescape(re.sub(r"<[^>]+>", " ", t))
    lines = [" ".join(ln.split()) for ln in t.split("\n")]
    return "\n".join(ln for ln in lines if ln)


def number_of(key):
    """'19/4/09012' -> '4/09012'; None for another shape. Earlier
    legislatures since the history backfill (23 October 2026): leg_of(key)."""
    m = re.match(r"^(\d+)/(\d/\d+)$", (key or "").strip())
    return m.group(2) if m and int(m.group(1)) in LEGISLATURES else None


LEGISLATURES = (16, 17, 18, 19)


def leg_of(key):
    m = re.match(r"^(\d+)/", (key or "").strip())
    return int(m.group(1)) if m else LEG


def parse_page(page):
    """{'question', 'answer', 'published', 'phases': {phase: iso}, 'ministry',
    'answered_by', 'asker', 'asker_id', 'group'} from one act's page."""
    out = {"question": None, "answer": None, "published": None, "phases": {},
           "ministry": None, "answered_by": None, "asker": None, "asker_id": None,
           "group": None}
    m = _TESTO.search(page or "")
    if m:
        out["question"] = plain(_CENTRA.sub(" ", m.group(1))) or None
    m = _RISPOSTA.search(page or "")
    if m:
        block = m.group(1)
        p = _PUBLISHED.search(plain(block))
        if p and p.group(2).lower() in MONTHS:
            out["published"] = "{0}-{1:02d}-{2:02d}".format(int(p.group(3)),
                                                            MONTHS[p.group(2).lower()],
                                                            int(p.group(1)))
        a = _AUTHOR.search(block)
        if a:
            office = plain(a.group(1))
            who = plain(a.group(2) or "")
            out["answered_by"] = ", ".join(x for x in (who, office) if x) or None
            block = block[:a.start()]
        text = plain(_CENTRA.sub(" ", block))
        text = re.sub(r"^R\s*isposta\s*\.\s*[—–-]\s*", "", text)
        out["answer"] = text or None
    m = _DELEGATO.search(page or "")
    if m:
        out["ministry"] = " ".join(htmlmod.unescape(m.group(1)).split()) or None
    m = _FIRST.search(page or "")
    if m:
        out["asker_id"] = m.group(1)
        out["asker"] = " ".join(plain(m.group(2)).split()) or None
        g = _GROUP.search(m.group(3) or "")
        out["group"] = plain(g.group(1)) if g else None
    m = _PHASES.search(page or "")
    if m:
        for phase, d, mo, y in _PHASE_DATE.findall(plain(m.group(1)).upper()):
            out["phases"].setdefault(phase.upper(), "{0}-{1}-{2}".format(y, mo, d))
    return out


def answer_from(got, row, number):
    """The Answer for one parsed page."""
    url = ACT.format(leg_of(row["key"]), number)
    asker = got["asker"]
    if asker and got["group"]:
        asker = "{0} ({1})".format(asker, got["group"])
    a = pq_answers.Answer("unanswered", question_text=got["question"], asker=asker,
                          asker_id=got["asker_id"], url=url, refs=[row["key"]],
                          language="it", ministry=got["ministry"])
    phases = got["phases"]
    if got["answer"]:
        a.status = "answered"
        a.answer_text = got["answer"]
        a.answered = got["published"] or phases.get("RISPOSTA PUBBLICATA") or \
            phases.get("CONCLUSO")
        a.answered_by = got["answered_by"]
        return a
    for phase in ("RISPOSTA PUBBLICATA", "SVOLTO", "RISPOSTA GOVERNO"):
        if phase in phases:
            a.status = "answered"
            a.answered = phases[phase]
            a.refs.append("{0} {1}".format(phase.lower(), phases[phase]))
            return a
    if "RITIRATO" in phases:
        a.status = "withdrawn"
    return a


class ItalyReader(pq_answers.Reader):
    cc = "it"
    version = "1"
    table = "it_questions"
    key_col = "question_id"
    member_table = None
    member_key = None
    language = "it"

    def __init__(self, client):
        self.client = client

    def candidates(self, conn):
        return [dict(r, key=r["question_id"]) for r in pq_answers.on_ground_rows(
            conn, "SELECT question_id, kind, date, title, areas, url, answered FROM it_questions")]

    def fetch(self, row):
        number = number_of(row["key"])
        if not number:
            return pq_answers.unreadable("not a Camera act key of the XIX: {0}".format(row["key"]))
        leg = leg_of(row["key"])
        page = self.client.get_text(ACT.format(leg, number), FEED,
                                    "aic-{0}{1}".format("" if leg == LEG else "{0}-".format(leg),
                                                        number.replace("/", "-")), timeout=TIMEOUT,
                                    headers=ACCEPT)
        got = parse_page(page)
        if not got["question"]:
            return pq_answers.unreadable("the act's page for {0} has no question text".format(
                number), [row["key"]])
        return answer_from(got, row, number)


def make_reader(client):
    return ItalyReader(client)
