"""France: the government's answers to the Assemblée nationale's questions (19 October 2026).

src/pq_answers.py is the design; this is the Assemblée's source and
identifiers.

THE GAP. tools/fr_chamber.py keeps a question on our ground by the
Assemblée's own index of it (rubrique, analyse) and records the date its
answer appeared in the Journal officiel; the question's text and the
answer's were never read. "Coparentalité après séparation et projet
familial" told the edition nothing of what the deputy asked, or what the
minister said back.

THE SOURCE. The same nightly dumps the collector reads, from the Assemblée's
open data (data.assemblee-nationale.fr, Licence Ouverte, keyless; listed in
src/robots_guard.DOCUMENTED_APIS): Questions_ecrites.json.zip (49.7 MB, 19,009
questions écrites of the 17th legislature on 19 October 2026) and
Questions_gouvernement.json.zip (5.4 MB, 1,800 questions au gouvernement).
Each member is one question, json/QANR5L17QE18741.json, and already holds
everything this reader needs, so a run downloads each dump ONCE, on its first
fetch, and serves every question from it (the 49 MB is not archived, as the
collector does not archive it: rebuilt nightly, re-fetchable at the same URL).
A dump that cannot be downloaded or opened makes every question of its kind
"could not read the answer" for the run, without asking again per question.

THE LINK, by the Assemblée's own identifiers only: fr_questions.question_id
'QE 18741' is the dump member QANR5L17QE18741 (type and number, the uid the
dump gives the question itself). Nothing is matched on a title.

A QUESTION ÉCRITE (QE), as the dump writes it (measured 19 October 2026):
  textesQuestion.texteQuestion   the question as published in the JO (HTML)
  textesReponse.texteReponse     the answer(s) as published in the JO, each
                                 with its infoJO.dateJO; five questions of the
                                 legislature carry two (a second ministry's,
                                 or a corrected answer): both are kept, in
                                 order, the date is the latest
  minAttribs.minAttrib           the ministries the question was attributed
                                 to, in order: the LAST is the ministry that
                                 held it when answered, which is the one named
                                 (a question "attribuée" to Action et comptes
                                 publics is answered by that ministry); minInt
                                 is the ministry first asked
  cloture                        REP_PUB (12,069: réponse publiée), FM (510:
                                 fin de mandat, the deputy left or the
                                 government changed), AU (93: withdrawn by the
                                 author), ID (1: withdrawn as identical)
  signalement                    a group's "signalement" of an unanswered
                                 question (the minister is then expected to
                                 answer within ten days); kept as a ref
  auteur.identite.acteurRef      PA840721: the deputy, as fr_members.acteur_ref
A QE with an answer is 'answered'; one closed without an answer (FM, AU, ID)
is 'withdrawn' (the edition's line says "withdrawn before it was answered":
for FM, the question lapsed with the mandate); one with neither is
'unanswered'. The Assemblée publishes no due date (the Règlement's one month,
plus one, is a rule, not a date the source gives), so `due` stays empty.
Answers are unsigned in the JO: `answered_by` stays empty for a QE.

A QUESTION AU GOUVERNEMENT (QG) is oral, on Tuesday and Wednesday
afternoons: textesQuestion is null and textesReponse is the compte rendu of
the whole exchange, as HTML, every turn opened by the speaker's name in
<strong> (and, for a member of the government, the quality in <i>). The
exchange is split by those labels: the chair's turns ("Mme la présidente")
are dropped, the first other speaker is the asker and their turns before the
government's reply are the question; the turns of speakers whose quality
names a minister, a secrétaire d'État or the Premier ministre are the answer,
and the first of them is `answered_by` ("M. Marc Ferracci, ministre chargé de
l'industrie et de l'énergie"). Interruptions from the benches are neither. A
QG with a compte rendu but no government turn is unreadable, never
"unanswered"; a QG with no compte rendu yet is unanswered.

THE SÉNAT is out of scope here: its questions are not in fr_questions
(tools/fr_senat.py collects its votes only).

Language: French. The key line is the answer's own sentence, verbatim.
"""

from __future__ import annotations

import io
import json
import re
import zipfile

from src import pq_answers
from src.amendtext_fr import plain

LEGISLATURE = 17
FEED = "fr-pq-answers"
DUMPS = "https://data.assemblee-nationale.fr/static/openData/repository/{0}/questions/".format(LEGISLATURE)
DUMP_URLS = {"QE": DUMPS + "questions_ecrites/Questions_ecrites.json.zip",
             "QG": DUMPS + "questions_gouvernement/Questions_gouvernement.json.zip"}
QUESTION_PAGE = "https://questions.assemblee-nationale.fr/q{0}/{0}-{1}{2}.htm"
MEMBER = "json/QANR5L{0}{1}{2}.json"
CLOSED_UNANSWERED = {"FM": "fin de mandat", "AU": "retrait à l'initiative de l'auteur",
                     "ID": "retrait pour cause de question identique"}

# The asker as the QE's text opens (tools/fr_chamber.ASKER, the same shape).
ASKER = re.compile(r"^\s*((?:M\.|Mme)\s+[^,]{2,60}?)\s+(?:appelle|attire|interroge|demande|"
                   r"alerte|souhaite|sollicite|rappelle|signale|expose|questionne|porte)\b")
KEY = re.compile(r"^\s*(QE|QG|QOSD)\s+(\d+)\s*$")
CHAIR = re.compile(r"^(?:M\.\s+le\s+président|Mme\s+la\s+présidente)\b", re.I)
GOVERNMENT = re.compile(r"\b(?:ministre|secrétaire\s+d['’]\s*état|garde\s+des\s+sceaux|"
                        r"porte-parole\s+du\s+gouvernement)\b", re.I)
_TURN = re.compile(r"<strong>(.*?)</strong>", re.I | re.S)
_QUALITY = re.compile(r"^\s*(?:<i>(.*?)</i>)", re.I | re.S)
# The compte rendu's stage directions, "(Applaudissements sur les bancs du
# groupe LIOT.)", "(Mêmes mouvements.)": italic and in brackets, not speech.
_STAGE = re.compile(r"<i>\s*\([^<]*?\)\s*</i>", re.I | re.S)


def _one(x):
    return x[0] if isinstance(x, list) and x else x


def _all(x):
    if isinstance(x, list):
        return [e for e in x if e]
    return [x] if x else []


def _clean_name(raw):
    """'M. Charles de Courson . ' -> 'M. Charles de Courson'; 'M. Marc Ferracci,' -> 'M. Marc Ferracci'."""
    name = " ".join(plain(raw).split())
    return name.rstrip(" .,:").strip()


def turns(html_text):
    """[(name, quality, text)] of a compte rendu fragment, in order."""
    parts = _TURN.split(html_text or "")
    out = []
    for i in range(1, len(parts) - 1, 2):
        name, body = _clean_name(parts[i]), parts[i + 1]
        quality = None
        m = _QUALITY.match(body)
        if m:
            quality = " ".join(plain(m.group(1)).split()).rstrip(" .,").strip() or None
            body = body[m.end():]
        text = plain(_STAGE.sub(" ", body)).strip()
        if name:
            out.append((name, quality, text))
    return out


def parse_qg_exchange(html_text):
    """(question_text, answer_text, asker, answered_by) from a QG's compte rendu.
    answer_text is '' when no member of the government speaks."""
    asker, question, answer, by = None, [], [], None
    for name, quality, text in turns(html_text):
        if CHAIR.match(name):
            continue
        if quality and GOVERNMENT.search(quality):
            answer.append(text)
            if by is None:
                by = "{0}, {1}".format(name, quality)
            continue
        if asker is None:
            asker = name
        if name == asker and not answer:
            question.append(text)
    return "\n\n".join(t for t in question if t), "\n\n".join(t for t in answer if t), asker, by


def parse_question(q):
    """One dump question (the 'question' object) -> pq_answers.Answer."""
    code = q.get("type") or ""
    num = (q.get("identifiant") or {}).get("numero")
    uid = q.get("uid") or "{0}{1}".format(code, num)
    refs = [uid]
    url = QUESTION_PAGE.format(LEGISLATURE, num, code)
    author = (q.get("auteur") or {}).get("identite") or {}
    asker_id = author.get("acteurRef") or None
    attribs = _all((q.get("minAttribs") or {}).get("minAttrib"))
    last = (attribs[-1].get("denomination") or {}) if attribs else {}
    ministry = last.get("developpe") or (q.get("minInt") or {}).get("developpe")
    replies = _all((q.get("textesReponse") or {}).get("texteReponse"))
    dates = [((r.get("infoJO") or {}).get("dateJO") or "")[:10] for r in replies]
    answered = max([d for d in dates if d], default=None)
    for r in replies:
        jo = r.get("infoJO") or {}
        if jo.get("numJO") or jo.get("pageJO"):
            refs.append("JO {0} p. {1}".format(jo.get("numJO") or "?", jo.get("pageJO") or "?"))
    sig = q.get("signalement") or {}
    if sig.get("dateDepotSignal"):
        refs.append("signalement {0}".format(sig["dateDepotSignal"]))
    cloture = q.get("cloture") or {}
    if cloture.get("codeCloture"):
        refs.append("cloture {0}".format(cloture["codeCloture"]))

    if code == "QG":
        if not replies:
            return pq_answers.Answer("unanswered", ministry=ministry, asker_id=asker_id, url=url,
                                     refs=refs, language="fr")
        qtext, atext, asker, by = parse_qg_exchange("\n".join(r.get("texte") or "" for r in replies))
        if not atext:
            return pq_answers.unreadable("QG {0}: no member of the government speaks in the compte "
                                         "rendu".format(num), refs)
        return pq_answers.Answer("answered", question_text=qtext or None, answer_text=atext,
                                 answered=answered, ministry=ministry, answered_by=by, asker=asker,
                                 asker_id=asker_id, url=url, refs=refs, language="fr")

    tq = _all((q.get("textesQuestion") or {}).get("texteQuestion"))
    qtext = "\n\n".join(plain(t.get("texte") or "") for t in tq).strip()
    m = ASKER.match(qtext)
    asker = " ".join(m.group(1).split()) if m else None
    if not qtext:
        return pq_answers.unreadable("{0} {1}: the dump holds no question text".format(code, num), refs)
    atext = "\n\n".join(plain(r.get("texte") or "") for r in replies).strip()
    base = dict(question_text=qtext, ministry=ministry, asker=asker, asker_id=asker_id, url=url,
                refs=refs, language="fr")
    if atext:
        return pq_answers.Answer("answered", answer_text=atext, answered=answered, **base)
    if replies:
        return pq_answers.unreadable("{0} {1}: an answer is listed but its text is empty".format(
            code, num), refs)
    if cloture.get("codeCloture") in CLOSED_UNANSWERED:
        return pq_answers.Answer("withdrawn", **base)
    if cloture.get("codeCloture") == "REP_PUB":
        return pq_answers.unreadable("{0} {1}: closed 'réponse publiée' but the dump holds no "
                                     "answer".format(code, num), refs)
    return pq_answers.Answer("unanswered", **base)


class Dumps:
    """The two question dumps, each downloaded once per run on first use."""

    def __init__(self, client):
        self.client = client
        self.zips, self.errors = {}, {}

    def get(self, code):
        if code in self.zips:
            return self.zips[code]
        if code in self.errors:
            raise LookupError(self.errors[code])
        url = DUMP_URLS.get(code)
        if not url:
            self.errors[code] = "no dump for question type {0}".format(code)
            raise LookupError(self.errors[code])
        try:
            blob = self.client.get_bytes(url, FEED, "questions-" + code.lower(), archive=False,
                                         timeout=240)
            self.zips[code] = zipfile.ZipFile(io.BytesIO(blob))
        except Exception as exc:                        # noqa: BLE001 - one failure per run
            self.errors[code] = "{0} dump unreadable: {1}: {2}".format(
                code, type(exc).__name__, str(exc)[:120])
            raise LookupError(self.errors[code])
        return self.zips[code]


class FranceReader(pq_answers.Reader):
    cc = "fr"
    version = "1"
    table = "fr_questions"
    key_col = "question_id"
    member_table = "fr_members"
    member_key = "acteur_ref"
    language = "fr"

    def __init__(self, client):
        self.client = client
        self.dumps = Dumps(client)

    def candidates(self, conn):
        return pq_answers.on_ground_rows(
            conn, "SELECT question_id AS key, kind, date, title, areas, url FROM fr_questions")

    def fetch(self, row):
        m = KEY.match(str(row["key"]))
        if not m:
            return pq_answers.unreadable("question id {0!r} is not 'QE <n>' or 'QG <n>'".format(row["key"]))
        code, num = m.group(1), m.group(2)
        try:
            zf = self.dumps.get(code)
        except LookupError as exc:
            return pq_answers.unreadable(str(exc))
        name = MEMBER.format(LEGISLATURE, code, num)
        try:
            q = json.loads(zf.read(name))["question"]
        except KeyError:
            return pq_answers.unreadable("{0} {1} is not in the dump ({2})".format(code, num, name))
        except ValueError as exc:
            return pq_answers.unreadable("{0}: {1}".format(name, str(exc)[:120]))
        return parse_question(q)


def make_reader(client):
    return FranceReader(client)
