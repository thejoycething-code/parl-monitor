"""Switzerland: the Federal Council's answers to the Federal Assembly's questions (19 October 2026).

src/pq_answers.py is the design; this is the Parliament Services' source and
identifiers.

THE GAP. tools/ch_rollcalls.py stores every business (Geschäft / objet) with
its title and submitted text, matched in German and French (and Italian);
an interpellation (Ip., D.Ip.), a written question (A, DA) or a Fragestunde
question (Fra.) on our ground was one entry in the edition with its title and
nothing of what the Federal Council said back (src/editions/ch.py QUESTIONS).

THE SOURCE. The Parliament Services' documented OData service
(ws.parlament.ch/odata.svc, keyless, the service tools/ch_rollcalls.py and
tools/ch_chamber.py read; listed in src/robots_guard.DOCUMENTED_APIS). The
Business entity carries, per language record (DE, FR, IT, and RM and EN that
copy one of them), the submitted text (SubmittedText), the Federal Council's
answer (FederalCouncilResponseText, HTML), the day the Federal Council
adopted it (FederalCouncilProposalDate), the responsible department
(ResponsibleDepartmentName) and the status; its BusinessRoles hold the
author (Role 7, "Urheber(-in)"), whose MemberCouncilNumber is the member's
PersonNumber, i.e. ch_members.person_number (measured: MemberCouncil 4272 is
PersonNumber 4272). A parliamentary group's question (Fraktion) has a role
with a ParlGroupNumber and no member: no asker id.

ONE REQUEST FOR SEVERAL QUESTIONS. candidates() notes which questions this
run will have to fetch (not in pq_answers, read by an older reader version,
or unanswered and due a re-check); the first fetch of a run asks for that
question and the next BATCH-1 of them, newest first, in one request
(`ID eq a or ID eq b ...`, the three languages, BusinessRoles expanded), and
later fetches are served from what came back. The link is the
Geschäftsnummer: ch_businesses.business_id (20263867) is Business.ID, and the
edition's item key is the printed number, ch_businesses.short_number
('26.3867'), which is this reader's key. Nothing is matched on a title.

WHICH LANGUAGE (Switzerland has two taxonomies, German and French). The
question and its answer are stored ONCE, in one language:
  1. a Fragestunde answer, and some others, exist in the original language
     only, and the other records say so ("Die Antwort des Bundesrates
     existiert nur in französischer Sprache."): the language with the real
     text is the original, and it is the one stored;
  2. otherwise the texts are translated into every language and the service
     does not say which is the original (Person.NativeLanguage is empty for
     all 254 sitting members, measured 19 October 2026), so the GERMAN record
     is stored: the reference language of the Federal Council's documents and
     the one the edition's titles use (src/editions/ch.title_of).
The key line is then in that language, and `language` says which.
The re-tag reads both of the country's lists (taxonomy-atch and taxonomy-fr,
the edition's COUNTRY.taxonomies) over whichever language was stored, with
Switzerland's IVG mask (tools/ch_chamber.mask: 'IVG' outside a pregnancy
context is the disability-insurance act, not an abortion) as tools/ch_chamber
does for a speech whose language it cannot route. The collector has already
matched the title and the submitted text in German and in French, so the
re-tag's gain here is small: the answer's matches go to review only.

STATUS. An answer in any language is 'answered', dated
FederalCouncilProposalDate (the day the Federal Council adopted it; the
status date when that is empty). With no answer: 'Zurückgezogen' and
'Abgeschrieben' are 'withdrawn' (the edition says "withdrawn before it was
answered"; a written-off question lapsed unanswered); 'Erledigt' (closed)
with no answer anywhere is unreadable, said so, never "unanswered"; anything
else ('Eingereicht') is 'unanswered'. The Federal Council answers an
interpellation by the next session, but the service publishes no due date,
so `due` stays empty.

The ministry printed is the responsible department, in the stored language
("Justiz- und Polizeidepartement"); the answer is the Federal Council's
(`answered_by`: "Bundesrat", "Conseil fédéral", "Consiglio federale").
"""

from __future__ import annotations

import datetime
import html
import re
import urllib.parse

from src import pq_answers

FEED = "ch-pq-answers"
ODATA = "https://ws.parlament.ch/odata.svc/"
CURIA = "https://www.parlament.ch/{0}/ratsbetrieb/suche-curia-vista/geschaeft?AffairId={1}"
QUESTIONS = ("Ip.", "D.Ip.", "Fra.", "A", "DA")       # src/editions/ch.QUESTIONS
LANGS = ("DE", "FR", "IT")
BATCH = 15
AUTHOR_ROLE = 7
SELECT = ("ID,Language,BusinessShortNumber,BusinessTypeAbbreviation,Title,SubmittedText,"
          "FederalCouncilResponseText,FederalCouncilProposalDate,BusinessStatusText,"
          "BusinessStatusDate,ResponsibleDepartmentName,ResponsibleDepartmentAbbreviation,"
          "SubmittedBy,BusinessRoles/Role,BusinessRoles/MemberCouncilNumber,"
          "BusinessRoles/ParlGroupNumber")
FEDERAL_COUNCIL = {"DE": "Bundesrat", "FR": "Conseil fédéral", "IT": "Consiglio federale"}
# "Die Antwort des Bundesrates existiert nur in französischer Sprache." and
# its French and Italian forms: the text is in another language's record.
PLACEHOLDER = re.compile(r"(?i)existiert\s+nur\s+in|n['’]existe\s+qu['’]en|existe\s+uniquement\s+en|"
                         r"esiste\s+(?:solo|soltanto|unicamente)\s+in|disponibile\s+solo\s+in")
NAMED = (("DE", re.compile(r"(?i)deutscher\s+sprache|qu['’]en\s+allemand|in\s+(?:lingua\s+)?tedesc")),
         ("FR", re.compile(r"(?i)französischer\s+sprache|qu['’]en\s+français|in\s+(?:lingua\s+)?frances")),
         ("IT", re.compile(r"(?i)italienischer\s+sprache|qu['’]en\s+italien|in\s+(?:lingua\s+)?italian")))
WITHDRAWN = ("zurückgezogen", "abgeschrieben")
CLOSED = ("erledigt",)

# tools/ch_chamber.mask, the same rule (tools/ is not a package).
IVG = re.compile(r"\bIVG\b")
ABORTION_CONTEXT = re.compile(r"(?i)avort|grossesse|schwanger|abtreib|abbruch|interruzione")


def mask(text):
    return "\n".join(p if ABORTION_CONTEXT.search(p) else IVG.sub("Invalidenversicherungsgesetz", p)
                     for p in (text or "").split("\n"))


_DATE = re.compile(r"/Date\((-?\d+)([+-]\d{4})?\)/")


def odata_date(value):
    """'/Date(1788307200000)/' -> '2026-09-02' (tools/ch_rollcalls.odata_date: the
    offset is in minutes and applied before the date is taken)."""
    hit = _DATE.match(value or "")
    if not hit:
        return None
    secs = int(hit.group(1)) / 1000.0
    if hit.group(2):
        sign = 1 if hit.group(2)[0] == "+" else -1
        secs += sign * int(hit.group(2)[1:]) * 60
    return (datetime.datetime(1970, 1, 1) + datetime.timedelta(seconds=secs)).date().isoformat()


def plain(markup):
    """The service's HTML -> text, paragraphs and list items on their own lines."""
    if not isinstance(markup, str):
        return ""
    text = re.sub(r"<\s*(?:br|/p|/li|/h\d|/div)\s*/?>", "\n", markup, flags=re.I)
    text = re.sub(r"<\s*li[^>]*>", "\n- ", text, flags=re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text).replace("\xa0", " ")
    return "\n".join(" ".join(p.split()) for p in text.splitlines() if p.strip())


def is_placeholder(text):
    return bool(text) and len(text) < 400 and bool(PLACEHOLDER.search(text))


def rows(payload):
    d = (payload or {}).get("d")
    if isinstance(d, list):
        return d
    if isinstance(d, dict):
        return d.get("results") or []
    return []


def _roles(rec):
    br = rec.get("BusinessRoles")
    if isinstance(br, dict):
        br = br.get("results")
    return br or []


def choose_language(by_lang):
    """The language to store: the one whose answer is real where another
    record says the answer exists only in it, else German (see the module
    docstring); with no answer at all, the same rule on the question."""
    for field in ("FederalCouncilResponseText", "SubmittedText"):
        texts = {lg: plain(r.get(field)) for lg, r in by_lang.items()}
        real = [lg for lg in LANGS if texts.get(lg) and not is_placeholder(texts[lg])]
        if not real:
            continue
        for lg in LANGS:
            t = texts.get(lg) or ""
            if is_placeholder(t):
                for named, pat in NAMED:
                    if pat.search(t) and named in real:
                        return named
        return real[0]                                  # LANGS order: German first
    return "DE" if "DE" in by_lang else next(iter(by_lang), None)


def parse_business(recs, key=None):
    """The service's language records of one business -> pq_answers.Answer."""
    by_lang = {}
    for r in recs:
        lg = (r.get("Language") or "").upper()
        if lg in LANGS:
            by_lang[lg] = r
    if not by_lang:
        return pq_answers.unreadable("business {0}: no German, French or Italian record".format(key))
    lang = choose_language(by_lang)
    rec = by_lang[lang]
    de = by_lang.get("DE") or rec
    bid = rec.get("ID")
    number = rec.get("BusinessShortNumber") or key
    refs = [str(number), "AffairId {0}".format(bid)]
    qtext = plain(rec.get("SubmittedText"))
    if is_placeholder(qtext):
        qtext = ""
    atext = plain(rec.get("FederalCouncilResponseText"))
    if is_placeholder(atext):
        atext = ""
    author = next((b for b in _roles(rec) if b.get("Role") == AUTHOR_ROLE and b.get("MemberCouncilNumber")),
                  None)
    base = dict(question_text=qtext or None, ministry=rec.get("ResponsibleDepartmentName") or None,
                asker=rec.get("SubmittedBy") or de.get("SubmittedBy") or None,
                asker_id=str(author["MemberCouncilNumber"]) if author else None,
                url=CURIA.format(lang.lower(), bid), refs=refs, language=lang.lower())
    if atext:
        return pq_answers.Answer("answered", answer_text=atext,
                                 answered=odata_date(rec.get("FederalCouncilProposalDate"))
                                 or odata_date(rec.get("BusinessStatusDate")),
                                 answered_by=FEDERAL_COUNCIL.get(lang), **base)
    status = (de.get("BusinessStatusText") or "").strip()
    low = status.lower()
    if any(w in low for w in WITHDRAWN):
        return pq_answers.Answer("withdrawn", **base)
    if any(w in low for w in CLOSED):
        return pq_answers.unreadable("{0}: closed ('{1}') with no Federal Council answer in any "
                                     "language".format(number, status), refs)
    return pq_answers.Answer("unanswered", **base)


def business_url(ids):
    flt = "({0}) and ({1})".format(" or ".join("ID eq {0}".format(int(i)) for i in ids),
                                   " or ".join("Language eq '{0}'".format(lg) for lg in LANGS))
    params = [("$filter", flt), ("$expand", "BusinessRoles"), ("$select", SELECT),
              ("$format", "json")]
    return ODATA + "Business?" + urllib.parse.urlencode(params, quote_via=urllib.parse.quote,
                                                        safe="$',():/")


class SwitzerlandReader(pq_answers.Reader):
    cc = "ch"
    version = "1"
    table = "ch_businesses"
    key_col = "short_number"
    member_table = "ch_members"
    member_key = "person_number"
    language = "de"

    def __init__(self, client):
        self.client = client
        self.todo = []            # business ids this run will fetch, newest first
        self.got = {}             # business id -> [records], or an error string

    def taxonomy(self):
        from src import chamber_store as cs
        return cs.load_taxonomies(self.cc), cs.empty_watchlist(), mask

    def candidates(self, conn):
        from src.editions.ch import title_of
        sql = ("SELECT short_number AS key, business_id, business_type, submission_date AS date, "
               "title_de, title_fr, areas FROM ch_businesses WHERE short_number IS NOT NULL AND "
               "business_type IN ({0})".format(",".join("?" * len(QUESTIONS))))
        out = pq_answers.on_ground_rows(conn, sql, QUESTIONS)
        today = pq_answers.today_iso()
        for r in out:
            r["title"] = title_of(r.get("title_de"), r.get("title_fr"))
        todo = []
        for r in sorted(out, key=lambda r: (r.get("date") or "", str(r["key"])), reverse=True):
            a, checked, version = pq_answers.cached(conn, self.cc, r["key"])
            if a is None or str(version) != str(self.version) or (
                    a.status in ("unanswered", "partial") and pq_answers._due_for_recheck(checked, today)):
                todo.append(r["business_id"])
        self.todo = todo
        return out

    def _load(self, bid):
        ids = [bid]
        if bid in self.todo:
            i = self.todo.index(bid)
            ids += [x for x in self.todo[i + 1:] if x not in self.got][:BATCH - 1]
        try:
            url, recs, page = business_url(ids), [], 0
            while url:
                payload = self.client.get_json(url, FEED, "business-{0}-p{1}".format(bid, page))
                recs.extend(rows(payload))
                d = (payload or {}).get("d")
                url = d.get("__next") if isinstance(d, dict) else None
                if url and "$format=" not in url:
                    url += "&$format=json"
                page += 1
        except Exception as exc:                        # noqa: BLE001 - fail loud per question
            self.got[bid] = "{0}: {1}".format(type(exc).__name__, str(exc)[:160])
            return
        for i in ids:
            self.got[i] = [r for r in recs if r.get("ID") == i]

    def fetch(self, row):
        bid = row.get("business_id")
        if bid is None:
            return pq_answers.unreadable("{0}: no Geschäftsnummer stored".format(row["key"]))
        bid = int(bid)
        if bid not in self.got:
            self._load(bid)
        got = self.got.pop(bid, None)
        if isinstance(got, str):
            return pq_answers.unreadable(got)
        if not got:
            return pq_answers.unreadable("{0} (AffairId {1}) is not in the OData service".format(
                row["key"], bid))
        return parse_business(got, row["key"])


def make_reader(client):
    return SwitzerlandReader(client)
