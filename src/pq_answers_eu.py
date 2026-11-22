"""European Parliament: the answer to an MEP's written question (19 October 2026).

src/pq_answers.py is the design; this is the European Parliament's source
and identifiers.

THE GAP. tools/eu_pqs.py keeps each written question on our ground in
eu_pqs by its identifier, date, English title and the author's person id:
the title only, matched on its words. What the MEP asked, and what the
Commission (or the Council, or the High Representative) said back, sat in
the documents.

THE SOURCE. The Parliament's documented Open Data API
(data.europarl.europa.eu/api/v2/, in robots_guard.DOCUMENTED_APIS like the
collector's own reads): parliamentary-questions/<identifier> gives the
question's record, its author and addressee (workHadParticipation), its
English expression's documents, and under inverse_answers_to the answer's
own record (<identifier>-ASW: its date and its documents). The documents
are .docx files on the same host's distribution shelves
(data.europarl.europa.eu/distribution/reds_iMaQp/<id>/<id>_en.docx and
reds_iMaQp_Asw/<id>-ASW/<id>-ASW_en.docx): NOT under /api/, so robots.txt
is asked for them (it allows everything, with a Crawl-delay of 2 s, which
the guard honours). The .docx is read with src/eudoc.paragraphs (a zip and
its word/document.xml; no dependency), as the adopted texts are.

THE LINK is the question's own identifier ('E-10-2026-002605') and its
answer's ('E-10-2026-002605-ASW'), read off the question's record. Never a
title.

WHAT IS STORED:
  * question_text: the question document from its 'Subject:' line to its
    'Submitted:' line (the heading, rule and author lines dropped).
  * answer_text: the answer document after its date line '(31.8.2026)'.
  * answered: the answer record's document_date.
  * answered_by / ministry: 'Answer given by Mr Brunner on behalf of the
    European Commission' -> 'Mr Brunner', 'European Commission' (else the
    addressee organisation in the question's record).
  * asker / asker_id: the authors as printed in the record's English
    alternative title ('... - Rule 144 - Dan-Ştefan Motreanu (PPE)'), and
    the first author's person id, which joins eu_meps.
  * status: 'answered' with an ASW record, else 'unanswered' (the Rules
    give the Commission six weeks; no due date is published per question).

THE EDITION (tools/eu_monitor.py) puts the answer's one line under each
written question it lists.
"""

from __future__ import annotations

import re

from src import eudoc, pq_answers

DOC = ("https://data.europarl.europa.eu/api/v2/parliamentary-questions/{0}"
       "?format=application%2Fld%2Bjson")
PAGE = "https://www.europarl.europa.eu/doceo/document/{0}_EN.html"
FEED = "eu-pq-answers"
KEY = re.compile(r"^[EOP]-\d{1,2}-\d{4}-\d{6}$")
GIVEN = re.compile(r"^Answer given by (.+?)(?:\s+on behalf of (?:the )?(.+))?$", re.I)
DATE_LINE = re.compile(r"^\((\d{1,2})\.(\d{1,2})\.(\d{4})\)$")
ORGS = {"COM": "European Commission", "EU_COMMISSION": "European Commission",
        "CONSILIUM": "Council of the European Union", "EU_COUNCIL": "Council of the European Union",
        "VPHR": "Vice-President / High Representative"}


def _record(reply):
    data = (reply or {}).get("data") if isinstance(reply, dict) else None
    return data[0] if isinstance(data, list) and data else None


def askers(record):
    """The authors as printed: the English alternative title's tail after the Rule."""
    for expr in record.get("is_realized_by") or []:
        alt = (expr.get("title_alternative") or {}).get("en")
        if alt:
            hit = re.search(r"\bRule \d+\w*\s+-\s+(.+)$", alt)
            if hit:
                names = [n.strip() for n in re.split(r",\s*(?![^()]*\))", hit.group(1)) if n.strip()]
                if len(names) > 3:
                    return "{0} and {1} others".format(", ".join(names[:3]), len(names) - 3)
                return ", ".join(names)
    return None


def _has_role(p, role):
    """Whether a participation carries the role. The API gives
    participation_role as one IRI or, for some 2023 questions, a LIST of
    them (24 October 2026: 'list' object has no attribute 'endswith' on
    E-9-2023-003157 and four more)."""
    roles = p.get("participation_role") or []
    if isinstance(roles, str):
        roles = [roles]
    return any(str(r).endswith("/" + role) for r in roles)


def author_id(record):
    for p in record.get("workHadParticipation") or []:
        if _has_role(p, "AUTHOR"):
            for who in p.get("had_participant_person") or []:
                return str(who).rsplit("/", 1)[-1]
    for who in record.get("creator") or []:
        if str(who).startswith("person/"):
            return str(who).rsplit("/", 1)[-1]
    return None


def addressee(record):
    for p in record.get("workHadParticipation") or []:
        if _has_role(p, "ADDRESSEE"):
            for org in p.get("had_participant_organization") or []:
                code = str(org).rsplit("/", 1)[-1]
                return ORGS.get(code, code)
    return None


def question_text(paras):
    """From the 'Subject:' line to the 'Submitted:' line."""
    out, on = [], False
    for p in paras:
        if not on and p.lower().startswith("subject:"):
            on = True
        if on:
            if p.lower().startswith("submitted:"):
                break
            out.append(p)
    return "\n".join(out) if out else "\n".join(paras)


def answer_parts(paras):
    """(answered_by, on behalf of, text) from the answer document."""
    by = org = None
    text_from = 0
    for i, p in enumerate(paras[:10]):
        hit = GIVEN.match(p)
        if hit:
            by, org = hit.group(1).strip(), (hit.group(2) or "").strip() or None
        nxt = paras[i + 1] if i + 1 < len(paras) else ""
        if by and not org and nxt.lower().startswith("on behalf of"):
            org = re.sub(r"^on behalf of (?:the )?", "", nxt, flags=re.I).strip()
        if DATE_LINE.match(p):
            text_from = i + 1
            break
    return by, org, "\n".join(paras[text_from:]) if text_from else "\n".join(paras)


class EuropeanParliamentReader(pq_answers.Reader):
    cc = "eu"
    version = "1"
    table = "eu_pqs"
    key_col = "identifier"
    member_table = "eu_meps"
    member_key = "person_id"
    language = "en"

    def __init__(self, client):
        self.client = client

    def taxonomy(self):
        import os
        from src import filter as filt
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        return ([filt.load_taxonomy(os.path.join(root, "config", "taxonomy.yaml"))],
                filt.load_watchlist(os.path.join(root, "config", "watchlist.yaml")), None)

    def candidates(self, conn):
        return pq_answers.on_ground_rows(
            conn, "SELECT identifier AS key, date, title, areas FROM eu_pqs")

    def _docx(self, record, slug):
        url = eudoc.url_from_record(record, "docx", "en")
        if not url:
            return None, None
        blob = self.client.get_bytes(url, FEED, slug, archive=False)
        return url, eudoc.paragraphs(blob)

    def fetch(self, row):
        key = str(row["key"])
        if not KEY.match(key):
            return pq_answers.unreadable("not an EP question identifier: {0}".format(key))
        rec = _record(self.client.get_json(DOC.format(key), FEED, key, archive=False))
        if rec is None or rec.get("identifier") != key:
            return pq_answers.unreadable("no record for {0}".format(key))
        _, qparas = self._docx(rec, key)
        if not qparas:
            return pq_answers.unreadable("no English question document for {0}".format(key))
        common = dict(question_text=question_text(qparas), asker=askers(rec),
                      asker_id=author_id(rec), language="en")
        answers = [a for a in rec.get("inverse_answers_to") or []
                   if str(a.get("identifier") or "").startswith(key + "-ASW")]
        if not answers:
            return pq_answers.Answer("unanswered", url=PAGE.format(key), refs=[key], **common)
        asw = sorted(answers, key=lambda a: a.get("document_date") or "")[-1]
        aid = asw.get("identifier")
        _, aparas = self._docx(asw, aid)
        if not aparas:
            return pq_answers.unreadable("no English answer document for {0}".format(aid),
                                         [key, aid])
        by, org, text = answer_parts(aparas)
        return pq_answers.Answer(
            "answered", answer_text=text, answered=(asw.get("document_date") or "")[:10] or None,
            ministry=org or addressee(rec), answered_by=by, url=PAGE.format(aid),
            refs=[key, aid], **common)


def make_reader(client):
    return EuropeanParliamentReader(client)
