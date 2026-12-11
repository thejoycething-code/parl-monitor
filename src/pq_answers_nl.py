"""Netherlands: the government's answer to a Kamervraag (19 October 2026).

src/pq_answers.py is the design; this is the Tweede Kamer's source and
identifiers.

THE GAP. tools/nl_chamber.py keeps a written question (nl_questions) by its
zaak's onderwerp: "Het bericht dat ..." or "Het artikel '...'" says what the
member read, not what they asked, and nothing of what the minister said
back. The questions themselves, and the answer, are documents of the zaak.

THE SOURCE. The Tweede Kamer's documented OData API
(gegevensmagazijn.tweedekamer.nl/OData/v4/2.0/, keyless, in
robots_guard.DOCUMENTED_APIS like the collector's own reads), the route
src/amendtext_nl.py already takes for motions and amendments: the zaak by
its Nummer, with its Documents and its ZaakActors expanded, then each
document's own file (Document(<id>)/resource). MEASURED 19 October 2026 on
the 250 written-question zaken opened since 1 June 2026:

    'Schriftelijke vragen'            the questions as tabled (PDF, a few Word)
    'Antwoord schriftelijke vragen'   the answer: a Word file while it is new
                                      (the ministry's own text, "AH 388"), a
                                      PDF once printed in the Aanhangsel van
                                      de Handelingen ("ah-tk-20252026-2638")
    'Mededeling (uitstel antwoord)'   the minister's notice that the answer
                                      will be late (93 of 250 zaken)

184 of the 250 had an answer, 66 had none yet; every zaak marked Afgedaan
had an answer document. officielebekendmakingen.nl publishes the Aanhangsel
as XML too, but only once printed and under its own number; the portal
holds the same text from the day the answer is sent, under the zaak's own
number, so it is the one route.

THE LINK is the Kamer's own: the zaaknummer the collector stored (the
edition item's key) -> that zaak's documents by Soort. Never a title.

THE TEXTS. The question's text is the 'Schriftelijke vragen' document,
whole, page furniture and footnotes taken out. The answer's text is the
answer document(s) after the "Antwoord van minister X (Portfolio)
(ontvangen <date>)" heading, with the questions it repeats (Aanhangsel
PDFs and ministry Word files both print each question above its answer)
taken out: a sentence of the answer document whose opening is a sentence of
the question document is the question, not the answer. So the answer's text
is the minister's words, and the key line is never the member's question.
A nader antwoord (a second answer document) is read with the first, the
answer date being the latest.

STATUS. An answer document: 'answered'. None: 'unanswered' (the portal
publishes no due date; a Mededeling of delay is noted in refs). The asker
is the ZaakActor 'Indiener' (co-signers 'Medeindiener' named after), whose
Persoon_Id is nl_members.persoon_id. The ministry is the 'Gericht aan'
actor's Functie that names the answering portfolio, as printed ("minister
van Asiel en Migratie"), else the portfolio as the heading prints it.

ORAL QUESTIONS (mondelinge vragen), read since 20 October 2026 (branch
gaps-europe). Their zaak holds the question's subject only; the answer is
spoken in the plenary's vragenuur. Until now they were skipped, because no
identifier runs from the zaak to the turn. The open data does mark them,
though, in two places that meet:

  * the zaak (Soort 'Mondelinge vragen') hangs from the agendapunt of a
    Vragenuur ACTIVITEIT (OData: Zaak -> Agendapunt -> Activiteit, Soort
    'Vragenuur'), which gives the DAY it was put;
  * that day's plenary verslag (the VLOS XML that tools/nl_chamber.py's
    speeches feed reads, OData Verslag(<id>)/resource) holds the Vragenuur
    activiteit with one <activiteithoofd soort="Vraag"> per question, each
    carrying <zaak soort="Mondelinge vragen"> with the asker ("Vragen El
    Boujdaini") and the subject, and every turn's speaker TYPED
    (<spreker soort="Tweede Kamerlid" | "Minister" | "Staatssecretaris">).

The VLOS's own objectids are not the OData zaak's Id (measured 20 October
2026: zaak 2026Z22087 is 3973db8a-... in OData and 7b9c13be-... in the
verslag), so the block is found WITHIN THE ONE VRAGENUUR the zaak's own
agendapunt names, by its asker: the zaak's Indiener (ActorNaam "S. El
Boujdaini", initials dropped) must equal the block's asker, folded. Members
ask one question each in a vragenuur, so this is unique; when it is not, the
block's printed subject must open the zaak's subject as well, and when that
still leaves none or two, the question is unreadable with that reason. No
title is matched across days or across the record.

What is stored: the question's text is the asker's opening turn(s), before
the first government turn; the answer is every turn of a speaker the verslag
types as Minister, Staatssecretaris or Minister-president, in order, with
the supplementaries' answers (the vragenuur is a dialogue: the first turn
answers the question, the rest answer the follow-ups, and the key line is
chosen from all of them); answered is the vragenuur's date; answered_by the
first government speaker as printed, ministry their printed function. The
verslag read is the best version published (Eindpublicatie, else the latest
Tussenpublicatie, which is cumulative); the refs say which, so an
uncorrected read is never mistaken for the corrected Handelingen. A question
whose vragenuur has not been held is 'unanswered'; one held whose verslag is
not published yet is unreadable ("no verslag yet") and read next week.
"""

from __future__ import annotations

import re
import unicodedata
from urllib.parse import quote

from src import pq_answers

BASE = "https://gegevensmagazijn.tweedekamer.nl/OData/v4/2.0/"
FEED = "nl-pq-answers"
PUBLIC = "https://www.tweedekamer.nl/kamerstukken/kamervragen/detail?id={0}"

QUESTION_SOORT = re.compile(r"^schriftelijke vragen\b", re.I)
ANSWER_SOORT = re.compile(r"^antwoord schriftelijke vragen\b", re.I)
DELAY_SOORT = re.compile(r"^mededeling\b.*uitstel", re.I)
WITHDRAWN_SOORT = re.compile(r"intrekking|ingetrokken", re.I)

# Page furniture of the Kamer's printed questions and Aanhangsel, and the
# ministry Word file's opening lines.
FURNITURE = re.compile(
    r"^(?:(?:ah|kv)-tk-\S+|ISSN\b.*|[’']s-Gravenhage \d{4}|Tweede Kamer, vergaderjaar .*|"
    r"Tweede Kamer der Staten-Generaal|Vergaderjaar \d{4}\s*[–-]\s*\d{4}.*|"
    r"Aanhangsel van de Handelingen|Vragen gesteld door de leden der Kamer.*|"
    r"regering gegeven antwoorden|AH \d+|\d{0,4}Z\d{5}|\d{1,4}|=====PAGE)$")
MARKERS = re.compile(r"^\d{1,3}(?:\s+\d{1,3})*$")          # footnote markers on their own line
FOOTNOTE = re.compile(r"^\d{1,3}\s+(?!\d)\S")
FOOTNOTE_WORDS = re.compile(r"https?:|www\.|Kamerstuk|Handelingen|«|\b(?:19|20)\d{2}\b")
DOCX_FOOTNOTE = re.compile(r"^\[\d{1,3}\]\s")
HEADER = re.compile(
    r"Antwoord van (?:de )?((?:[Mm]inister|[Ss]taatssecretaris|[Mm]inister-[Pp]resident)\b[^()]{0,80}?)"
    r"\s*\(([^()]{2,120})\)(.{0,400}?)\(ontvangen\s+([^()]{6,40})\)\.?", re.S)
SEE_ALSO = re.compile(r"^\s*Zie ook Aanhangsel Handelingen[^\n]*?nr\.\s*\d+\.?\s*", re.I)
HEADINGS = re.compile(
    r"\b(?:Antwoord(?: op)?(?: (?:de )?vra(?:ag|gen))? \d+[a-z]?"
    r"(?:(?:\s*,\s*|\s+en\s+|\s*t/m\s*|\s+tot en met\s+)\d+[a-z]?)*|Vraag \d+[a-z]?)\b\)?\s*:?")
BARE = re.compile(r"^(?:Antwoord|Vraag|\(?\d{1,3}[a-z]?[).]?)\s*:?$", re.I)     # a heading left alone
QUESTION_MATCH = 60          # the normalised opening of a sentence compared with the question
QUESTION_MIN = 25


def _norm(text):
    text = unicodedata.normalize("NFKD", text or "")
    return "".join(c for c in text.lower() if c.isalnum())


def document_text(raw, content_type=""):
    """(text, kind) of a document file: Word (docx) paragraphs or PDF pages."""
    if raw[:2] == b"PK":
        from src.au_states_votes import docx_paragraphs
        return "\n".join(p.strip() for p in docx_paragraphs(raw) if p and p.strip()), "docx"
    if raw[:5] == b"%PDF-":
        from src.prov_fetch import pdf_text
        return pdf_text(raw), "pdf"
    raise ValueError("not a Word file or a PDF ({0}, {1} bytes)".format(content_type or "?", len(raw)))


def _page_lines(page):
    lines = [ln.strip() for ln in page.split("\n")]
    lines = [ln for ln in lines if ln and not FURNITURE.match(ln)]
    # Footnotes sit at a page's foot: the topmost numbered line in the last
    # twenty from which no question or answer heading follows, when the block
    # reads as a citation (a link, a Kamerstuk, a date).
    start = None
    for i in range(len(lines) - 1, max(-1, len(lines) - 21), -1):
        if re.match(r"^(?:Vraag|Antwoord)\b", lines[i]):
            break
        if FOOTNOTE.match(lines[i]) and FOOTNOTE_WORDS.search(" ".join(lines[i:])):
            start = i
    if start is not None:
        lines = lines[:start]
    return [ln for ln in lines if not MARKERS.match(ln) and not DOCX_FOOTNOTE.match(ln)]


def clean(text, kind="pdf"):
    """The document's text without page furniture, footnotes or their markers;
    a PDF's broken lines joined (hyphenation undone), each question or answer
    heading on its own line. A Word file keeps its paragraphs."""
    pages = re.split(r"\n?=====PAGE\n?", text or "")
    lines = []
    for page in pages:
        lines += _page_lines(page)
    if kind == "docx":
        return "\n".join(lines).strip()
    out = ""
    for ln in lines:
        if not out:
            out = ln
        elif re.match(r"^(?:Vraag|Antwoord)\b", ln) or re.fullmatch(r"(?:Vraag|Antwoord)(?: op)?(?: vra(?:ag|gen))? \d+[a-z]?", out.rsplit("\n", 1)[-1]):
            out += "\n" + ln
        elif re.search(r"[a-zà-ÿ]-$", out) and re.match(r"^[a-zà-ÿ]", ln):
            out = out[:-1] + ln
        else:
            out += " " + ln
    return out.strip()


def header(text):
    """(answered_by, portfolio, also, received, end offset) from the answer's heading."""
    m = HEADER.search(text or "")
    if not m:
        return None
    by = " ".join(m.group(1).split())
    also = " ".join(m.group(3).split()).strip(" ,") or None
    return by, " ".join(m.group(2).split()), also, " ".join(m.group(4).split()), m.end()


def answer_only(body, question_text):
    """The minister's words: the answer document's body with its headings
    and the question sentences it repeats taken out."""
    q = _norm(question_text)
    body = SEE_ALSO.sub("", body or "")
    segs = [s.strip() for s in HEADINGS.sub("\n", body).split("\n")]
    kept = []
    for seg in segs:
        if not seg or BARE.match(seg):
            continue
        sents = pq_answers.sentences(seg)
        keep = []
        for s in sents:
            n = _norm(s)
            if len(n) >= QUESTION_MIN and q and n[:QUESTION_MATCH] in q:
                continue
            # Footnote markers off the end. By rstrip: the pattern this used to
            # be took exponential time on a long run of digits (2021Z10449
            # hung every run, and the 840 older questions behind it).
            asks = s.rstrip(" \t\r\n\xa0[]0123456789").endswith("?")
            if asks and (not q or (len(n) >= 8 and n in q)):
                continue
            if not BARE.match(s):
                keep.append(s)
        if keep:
            kept.append(" ".join(keep))
    return "\n\n".join(kept).strip()


def _iso(odata_date):
    return (odata_date or "")[:10] or None


class NetherlandsReader(pq_answers.Reader):
    cc, table, key_col = "nl", "nl_questions", "question_id"
    member_table, member_key = "nl_members", "persoon_id"
    language = "nl"
    version = "1"

    def __init__(self, client):
        self.client = client

    def candidates(self, conn):
        # Written and oral questions (oral since 20 October 2026: the
        # vragenuur's verslag, module docstring).
        return pq_answers.on_ground_rows(
            conn, "SELECT question_id AS key, date, title, kind, areas, url FROM nl_questions "
                  "WHERE COALESCE(kind, 'written') IN ('written', 'oral')")

    def _get(self, doc, nummer):
        res = "{0}Document({1})/resource".format(BASE, doc["Id"])
        raw = self.client.get_bytes(res, FEED, "doc-{0}".format(doc.get("DocumentNummer")),
                                    archive=False)
        return document_text(raw, doc.get("ContentType"))

    def fetch(self, row):
        nummer = str(row["key"])
        url = ("{0}Zaak?$filter=Nummer%20eq%20'{1}'%20and%20Verwijderd%20eq%20false"
               "&$expand=Document($select=Id,Soort,DocumentNummer,Volgnummer,Datum,ContentType,"
               "Verwijderd),ZaakActor($select=ActorNaam,ActorFractie,Relatie,Functie,Persoon_Id)"
               .format(BASE, quote(nummer)))
        try:
            zaken = (self.client.get_json(url, FEED, "zaak-{0}".format(nummer), archive=False)
                     or {}).get("value") or []
        except Exception as exc:                        # noqa: BLE001 - fail loud
            return pq_answers.unreadable("OData zaak {0}: {1}".format(nummer, str(exc)[:120]),
                                         [nummer])
        if len(zaken) != 1:
            return pq_answers.unreadable("OData returned {0} zaken numbered {1}".format(
                len(zaken), nummer), [nummer])
        if (zaken[0].get("Soort") or "").strip().lower() == "mondelinge vragen":
            return self.read_oral(zaken[0], nummer)
        return self.read_zaak(zaken[0], nummer)

    # -- oral questions: the vragenuur's verslag ------------------------------------

    def _json(self, url, slug):
        return (self.client.get_json(url, FEED, slug, archive=False) or {}).get("value") or []

    def vragenuur_of(self, zaak_id, nummer):
        """(date, status) of the Vragenuur activiteit the zaak's agendapunt hangs from."""
        url = ("{0}Zaak({1})/Agendapunt?$expand=Activiteit($select=Soort,Datum,Status,Verwijderd)"
               "&$select=Id,Verwijderd".format(BASE, zaak_id))
        acts = [ap.get("Activiteit") or {} for ap in self._json(url, "agendapunt-{0}".format(nummer))
                if not ap.get("Verwijderd")]
        acts = [a for a in acts if (a.get("Soort") or "") == "Vragenuur" and not a.get("Verwijderd")]
        if not acts:
            return None, None
        a = sorted(acts, key=lambda a: a.get("Datum") or "")[-1]
        return _iso(a.get("Datum")), a.get("Status")

    def verslag(self, date):
        """(xml bytes, version words) of the day's plenary verslag, best version; cached per day."""
        cache = self.__dict__.setdefault("_verslagen", {})
        if date in cache:
            return cache[date]
        url = ("{0}Vergadering?$filter=Datum%20eq%20{1}%20and%20Soort%20eq%20'Plenair'%20and%20"
               "Kamer%20eq%20'Tweede%20Kamer'%20and%20Verwijderd%20eq%20false&$expand=Verslag("
               "$select=Id,Soort,Status,GewijzigdOp,Verwijderd)&$select=Id".format(BASE, date))
        versions = [v for vg in self._json(url, "vergadering-{0}".format(date))
                    for v in vg.get("Verslag") or [] if not v.get("Verwijderd")]
        if not versions:
            cache[date] = (None, None)
            return cache[date]
        best = sorted(versions, key=lambda v: (VERSION_RANK.get(v.get("Soort"), 0),
                                               v.get("GewijzigdOp") or ""))[-1]
        raw = self.client.get_bytes("{0}Verslag({1})/resource".format(BASE, best["Id"]), FEED,
                                    "verslag-{0}-{1}".format(date, best["Id"][:8]), archive=False)
        cache[date] = (raw, "{0} ({1})".format(best.get("Soort"), best.get("Status") or "?"))
        return cache[date]

    def read_oral(self, z, nummer):
        actors = z.get("ZaakActor") or []
        lead = [a for a in actors if a.get("Relatie") == "Indiener"]
        asked = [a for a in actors if a.get("Relatie") == "Gericht aan"]
        refs = [nummer]
        a = pq_answers.Answer("unanswered", refs=refs, language=self.language,
                              asker="; ".join(x.get("ActorNaam") for x in lead if x.get("ActorNaam"))
                              or None, asker_id=(lead[0].get("Persoon_Id") if lead else None),
                              url=PUBLIC.format(quote(nummer)))
        try:
            date, status = self.vragenuur_of(z["Id"], nummer)
        except Exception as exc:                        # noqa: BLE001 - fail loud
            return pq_answers.unreadable("the vragenuur of oral question {0}: {1}".format(
                nummer, str(exc)[:120]), refs)
        if not date:
            return pq_answers.unreadable("oral question {0} hangs from no Vragenuur activiteit".format(
                nummer), refs)
        refs.append("vragenuur {0}".format(date))
        if (status or "") != "Uitgevoerd" or date > pq_answers.today_iso():
            return a
        try:
            raw, version = self.verslag(date)
        except Exception as exc:                        # noqa: BLE001
            return pq_answers.unreadable("the verslag of {0}: {1}".format(date, str(exc)[:120]), refs)
        if not raw:
            return pq_answers.unreadable("no verslag yet of the vragenuur of {0}".format(date), refs)
        try:
            blocks = vragenuur_blocks(raw)
        except Exception as exc:                        # noqa: BLE001
            return pq_answers.unreadable("the verslag of {0} unreadable: {1}".format(
                date, str(exc)[:120]), refs)
        block, why = match_block(blocks, lead[0].get("ActorNaam") if lead else None,
                                 z.get("Onderwerp"))
        if block is None:
            return pq_answers.unreadable("oral question {0}, vragenuur of {1}: {2}".format(
                nummer, date, why), refs)
        refs.append("verslag {0}".format(version))
        q, gov = oral_texts(block)
        a.question_text = q or None
        if not gov:
            return pq_answers.unreadable("oral question {0}: no government turn under its block in the "
                                         "verslag of {1}".format(nummer, date), refs)
        a.status = "answered"
        a.answer_text = "\n\n".join(t["text"] for t in gov)
        a.answered = date
        first = gov[0]
        a.answered_by = " ".join(x for x in (first["soort"], first["name"]) if x) or None
        functie = first["functie"]
        hit = [x.get("Functie") for x in asked if x.get("Functie") and functie
               and _norm(x.get("Functie")) == _norm(functie)]
        a.ministry = hit[0] if hit else functie
        refs.append("{0} government turn(s), answered orally".format(len(gov)))
        return a

    def read_zaak(self, z, nummer, get=None):
        get = get or self._get
        docs = sorted((d for d in z.get("Document") or [] if not d.get("Verwijderd")),
                      key=lambda d: ((d.get("Datum") or "")[:10], d.get("Volgnummer") or 0))
        qdocs = [d for d in docs if QUESTION_SOORT.match((d.get("Soort") or "").strip())]
        adocs = [d for d in docs if ANSWER_SOORT.match((d.get("Soort") or "").strip())]
        delays = [d for d in docs if DELAY_SOORT.match((d.get("Soort") or "").strip())]
        withdrawn = [d for d in docs if WITHDRAWN_SOORT.search(d.get("Soort") or "")]
        refs = [nummer] + [d.get("DocumentNummer") for d in qdocs + adocs + delays + withdrawn
                           if d.get("DocumentNummer")]
        actors = z.get("ZaakActor") or []
        lead = [a for a in actors if a.get("Relatie") == "Indiener"]
        co = [a for a in actors if a.get("Relatie") == "Medeindiener"]
        asked = [a for a in actors if a.get("Relatie") == "Gericht aan"]
        names = [a.get("ActorNaam") for a in lead + co if a.get("ActorNaam")]
        a = pq_answers.Answer("unanswered", refs=refs, language=self.language,
                              asker="; ".join(names) or None,
                              asker_id=(lead[0].get("Persoon_Id") if lead else None),
                              url=PUBLIC.format(quote(nummer)))
        if qdocs:
            try:
                text, kind = get(qdocs[-1], nummer)
            except Exception as exc:                    # noqa: BLE001
                return pq_answers.unreadable("question document {0} of zaak {1}: {2}".format(
                    qdocs[-1].get("DocumentNummer"), nummer, str(exc)[:120]), refs)
            a.question_text = clean(text, kind) or None
        if withdrawn and not adocs:
            a.status = "withdrawn"
            return a
        if not adocs:
            return a
        bodies, by, ministry = [], None, None
        for d in adocs:
            try:
                text, kind = get(d, nummer)
            except Exception as exc:                    # noqa: BLE001
                return pq_answers.unreadable("answer document {0} of zaak {1}: {2}".format(
                    d.get("DocumentNummer"), nummer, str(exc)[:120]), refs)
            body = clean(text, kind)
            h = header(body)
            if h:
                by, portfolio = h[0], h[1]
                hit = [x.get("Functie") for x in asked
                       if x.get("Functie") and _norm(portfolio) and
                       _norm(x.get("Functie")).endswith(_norm(portfolio))]
                ministry = hit[0] if hit else portfolio
                body = body[h[4]:]
            bodies.append(answer_only(body, a.question_text))
        text = "\n\n".join(b for b in bodies if b).strip()
        if not text:
            return pq_answers.unreadable("answer document(s) {0} of zaak {1} hold no text".format(
                ", ".join(d.get("DocumentNummer") or "?" for d in adocs), nummer), refs)
        a.status, a.answer_text = "answered", text
        a.answered = _iso(adocs[-1].get("Datum"))
        a.ministry, a.answered_by = ministry, by
        a.url = "{0}&did={1}".format(PUBLIC.format(quote(nummer)), adocs[-1].get("DocumentNummer"))
        return a


# -- the vragenuur in a VLOS verslag (oral questions) --------------------------------

VERSION_RANK = {"Eindpublicatie": 2, "Tussenpublicatie": 1}
GOVERNMENT = ("minister", "staatssecretaris", "minister-president")
LABEL = re.compile(r"^[^.!?]{1,120}:$")


def _local(tag):
    return tag.rsplit("}", 1)[-1]


def _kid(el, name):
    for c in el:
        if _local(c.tag) == name:
            return c
    return None


def _flat(el):
    return " ".join("".join(el.itertext()).split()) if el is not None else ""


def vragenuur_blocks(xml_bytes):
    """[{asker, subject, turns: [{soort, name, functie, chair, text}]}], one per
    <activiteithoofd soort="Vraag"> of the verslag's Vragenuur activiteit(en)."""
    import xml.etree.ElementTree as ET
    root = ET.fromstring(xml_bytes)
    out = []
    for act in root.iter():
        if _local(act.tag) != "activiteit" or act.get("soort") != "Vragenuur":
            continue
        for head in act:
            if _local(head.tag) != "activiteithoofd" or head.get("soort") != "Vraag":
                continue
            zaak = next((z for z in head.iter() if _local(z.tag) == "zaak"
                         and z.get("soort") == "Mondelinge vragen"), None)
            if zaak is None:
                continue
            asker = re.sub(r"^Vragen\s+", "", _flat(_kid(zaak, "titel")), flags=re.I)
            turns = []
            for t in head.iter():
                if _local(t.tag) not in ("woordvoerder", "interrumpant"):
                    continue
                sp, tekst = _kid(t, "spreker"), _kid(t, "tekst")
                if sp is None or tekst is None:
                    continue
                paras = []
                for al in tekst.iter():
                    if _local(al.tag) != "alinea":
                        continue
                    items = [_flat(i) for i in al if _local(i.tag) == "alineaitem"] or [_flat(al)]
                    if not paras and items and LABEL.match(items[0]):
                        items = items[1:]
                    line = " ".join(i for i in items if i)
                    if line:
                        paras.append(line)
                turns.append({"soort": sp.get("soort") or "",
                              "name": _flat(_kid(sp, "verslagnaam")) or _flat(_kid(sp, "achternaam")),
                              "functie": _flat(_kid(sp, "functie")) or None,
                              "chair": _flat(_kid(t, "isvoorzitter")).lower() == "true",
                              "text": "\n".join(paras)})
            out.append({"asker": asker, "subject": _flat(_kid(zaak, "onderwerp")), "turns": turns})
    return out


def surname(actor_naam):
    """'S.P.A. Erkens' -> 'Erkens', 'S. El Boujdaini' -> 'El Boujdaini'."""
    return re.sub(r"^(?:[A-Z][a-z]?\.\s*)+", "", (actor_naam or "").strip())


def match_block(blocks, indiener, subject):
    """(block, None) for the zaak's own question in one vragenuur, else (None, why)."""
    who = _norm(surname(indiener))
    if not who:
        return None, "the zaak names no Indiener"
    hits = [b for b in blocks if _norm(b["asker"]) == who]
    if len(hits) > 1:
        subj = _norm(subject)
        hits = [b for b in hits if _norm(b["subject"])[:60] and _norm(b["subject"])[:60] in subj]
    if len(hits) == 1:
        return hits[0], None
    return None, "{0} question block(s) for {1} among {2} in the verslag".format(
        len(hits), surname(indiener), len(blocks))


def oral_texts(block):
    """(question text, [government turns]) of one vragenuur block."""
    asker = _norm(block["asker"])
    gov, q = [], []
    for t in block["turns"]:
        if t["chair"] or not t["text"]:
            continue
        if (t["soort"] or "").lower() in GOVERNMENT:
            gov.append(t)
        elif not gov and _norm(t["name"]) == asker:
            q.append(t["text"])
    return "\n\n".join(q).strip(), gov


def make_reader(client):
    return NetherlandsReader(client)
