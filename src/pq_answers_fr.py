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

THE SÉNAT (23 October 2026: Chris, parity for the leaders). Its questions
are in fr_questions since tools/fr_chamber.py reads data.senat.fr's one-year
CSV, keyed on the Sénat's own reference ('SEQ251006348', 'SEQ25110538G'),
which the CSV gives with the question's page on www.senat.fr
(/questions/base/<year>/q<reference>.html; robots.txt allows it and is
asked through the guarded client). The CSV has no texts, so the page is
read, one request a question, and nothing is matched on a title: the page
is the reference's own. Its two sections, as the page prints them
(measured 23 October 2026):

  section#question   h2 "Question de Mme DUMONT Françoise (Var - Les
                     Républicains) publiée le 23/10/2025", then the text
  section#answer     h2 "Réponse du Ministère de l'agriculture, ... publiée
                     le 20/08/2026", then the answer (for a question
                     d'actualité, the exchange in the chamber as the JO
                     prints it); or "La question a été retirée pour cause
                     de fin de mandat." with no heading

An answer heading with text: 'answered' (the ministry and the date from the
heading); a withdrawal or lapse ("retirée", "caduque"): 'withdrawn'; neither:
'unanswered' (the Sénat publishes no due date). The asker is the heading's
name as printed; senators are not in fr_members (the Assemblée's roster), so
asker_id stays empty. The page's furniture (the aside, "À voir aussi") is
outside both sections and never read.

Language: French. The key line is the answer's own sentence, verbatim.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import re
import time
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
# EARLIER LEGISLATURES (23 October 2026: Chris, "backfill everyone back to
# 2010"). The repository keeps each legislature's dumps under its own number,
# the 14th's and 15th's named with the numeral (Questions_ecrites_XV.json.zip,
# asked live that day; the 15th's hold one file a question, as the current
# ones). A question of an earlier legislature is keyed 'QE <leg>/<n>' (a
# number repeats from one legislature to the next); 'QE <n>' stays the 17th's.
ARCHIVED = {14: "XIV", 15: "XV"}
LEGISLATURES = (14, 15, 16, 17)
_DUMP_NAMES = {"QE": ("questions_ecrites", "Questions_ecrites"),
               "QG": ("questions_gouvernement", "Questions_gouvernement")}


def dump_url(leg, code):
    """The question dump of one legislature and type ('QE', 'QG')."""
    folder, name = _DUMP_NAMES[code]
    return ("https://data.assemblee-nationale.fr/static/openData/repository/{0}/questions/"
            "{1}/{2}{3}.json.zip".format(leg, folder, name,
                                         "_" + ARCHIVED[leg] if leg in ARCHIVED else ""))


def _question_lists(node):
    """Every list of question records inside a single-file export."""
    if isinstance(node, list):
        if node and isinstance(node[0], dict) and "identifiant" in node[0]:
            yield node
        else:
            for x in node:
                yield from _question_lists(x)
    elif isinstance(node, dict):
        if "identifiant" in node and "type" in node:
            yield [node]
            return
        for v in node.values():
            yield from _question_lists(v)


def dump_records(zf):
    """Every question object of a dump: a file a question (json/...), or one
    export file holding them all (an older legislature's)."""
    names = [n for n in zf.namelist() if n.endswith(".json")]
    if len(names) == 1 and "/" not in names[0]:
        for lst in _question_lists(json.loads(zf.read(names[0]))):
            for q in lst:
                yield q.get("question", q) if isinstance(q, dict) else q
        return
    for n in names:
        try:
            yield json.loads(zf.read(n))["question"]
        except (KeyError, ValueError):
            continue
CLOSED_UNANSWERED = {"FM": "fin de mandat", "AU": "retrait à l'initiative de l'auteur",
                     "ID": "retrait pour cause de question identique"}

# The asker as the QE's text opens (tools/fr_chamber.ASKER, the same shape).
ASKER = re.compile(r"^\s*((?:M\.|Mme)\s+[^,]{2,60}?)\s+(?:appelle|attire|interroge|demande|"
                   r"alerte|souhaite|sollicite|rappelle|signale|expose|questionne|porte)\b")
KEY = re.compile(r"^\s*(QE|QG|QOSD)\s+(?:(\d+)/)?(\d+)\s*$")
SENATE_KEY = re.compile(r"^SEQ(\d{2})\d{2}\d+[A-Z]?$")
SENATE_PAGE = "https://www.senat.fr/questions/base/20{0}/q{1}.html"
_SECTION = r'<section id="{0}"[^>]*>(.*?)</section>'
_H2 = re.compile(r"<h2[^>]*>(.*?)</h2>", re.S | re.I)
_MUTED = re.compile(r'<p class="text-muted">.*?</p>', re.S | re.I)
_BOLD = re.compile(r'<p class="fw-bold">.*?</p>', re.S | re.I)
_PUBLISHED = re.compile(r"publi(?:é|&eacute;)e le (\d{2})/(\d{2})/(\d{4})", re.I)
_ASKED_BY = re.compile(r"^Question de (.+?) \(", re.S)
_ANSWER_FROM = re.compile(r"^Réponse (?:du|de la|de l['’]|des) (.+?)\s+publi", re.S | re.I)
_WITHDRAWN = re.compile(r"retirée|caduque|transformée", re.I)
CHAIR = re.compile(r"^(?:M\.\s+le\s+président|Mme\s+la\s+présidente)\b", re.I)
GOVERNMENT = re.compile(r"\b(?:ministre|secrétaire\s+d['’]\s*état|garde\s+des\s+sceaux|"
                        r"porte-parole\s+du\s+gouvernement)\b", re.I)
_TURN = re.compile(r"<strong>(.*?)</strong>", re.I | re.S)
# The 14th's questions of 2012-13 open a turn in <b> (1,214 of its 4,717).
_TURN_B = re.compile(r"<b>(.*?)</b>", re.I | re.S)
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
    if len(parts) == 1:
        parts = _TURN_B.split(html_text or "")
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


def _jo(value):
    """A JO date as ISO ('14/01/2015' in the archived legislatures' dumps)."""
    v = (value or "").strip()
    m = re.match(r"^(\d{2})/(\d{2})/(\d{4})", v)
    return "{0}-{1}-{2}".format(m.group(3), m.group(2), m.group(1)) if m else v[:10]


def parse_question(q, leg=LEGISLATURE):
    """One dump question (the 'question' object) -> pq_answers.Answer."""
    code = q.get("type") or ""
    num = (q.get("identifiant") or {}).get("numero")
    uid = q.get("uid") or "{0}{1}".format(code, num)
    refs = [uid]
    url = QUESTION_PAGE.format(leg, num, code)
    author = (q.get("auteur") or {}).get("identite") or {}
    asker_id = author.get("acteurRef") or None
    attribs = _all((q.get("minAttribs") or {}).get("minAttrib"))
    last = (attribs[-1].get("denomination") or {}) if attribs else {}
    ministry = last.get("developpe") or (q.get("minInt") or {}).get("developpe")
    replies = _all((q.get("textesReponse") or {}).get("texteReponse"))
    dates = [_jo((r.get("infoJO") or {}).get("dateJO")) for r in replies]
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


def _section(page, name):
    m = re.search(_SECTION.format(name), page or "", re.S | re.I)
    return m.group(1) if m else None


def _text(fragment):
    body = _MUTED.sub(" ", _BOLD.sub(" ", _H2.sub(" ", fragment or "", count=1)))
    paras = (" ".join(plain(p).split()) for p in re.split(r"</p>|(?:<br\s*/?>\s*){2}", body, flags=re.I))
    # a question d'actualité's exchange: the chair's turns are not speech
    return "\n\n".join(p for p in paras if p and not CHAIR.match(p))


def _iso(m):
    return "{0}-{1}-{2}".format(m.group(3), m.group(2), m.group(1)) if m else None


def parse_senate_page(page, url):
    """A Sénat question's page -> pq_answers.Answer (see THE SÉNAT above)."""
    q = _section(page, "question")
    if q is None:
        return pq_answers.unreadable("the Sénat page has no question section (has it changed?)", [url])
    head = " ".join(plain((_H2.search(q) or [None, ""])[1]).split())
    m = _ASKED_BY.match(head)
    asker = " ".join(m.group(1).split()) if m else None
    qtext = _text(q)
    base = dict(question_text=qtext or None, asker=asker, url=url, refs=[url.rsplit("/q", 1)[-1][:-5]],
                language="fr")
    a = _section(page, "answer")
    ahead = " ".join(plain((_H2.search(a or "") or [None, ""])[1]).split())
    if a is not None and ahead.lower().startswith("réponse"):
        atext = _text(a)
        mm = _ANSWER_FROM.match(ahead)
        ministry = " ".join(mm.group(1).split()) if mm else None
        if ministry and not ministry.lower().startswith(("ministère", "secrétariat", "premier")):
            ministry = "Ministère " + ministry
        if not atext:
            return pq_answers.unreadable("Sénat answer heading with no text", base["refs"])
        return pq_answers.Answer("answered", answer_text=atext, answered=_iso(_PUBLISHED.search(ahead)),
                                 ministry=ministry, **base)
    if a is not None and _WITHDRAWN.search(plain(a)):
        return pq_answers.Answer("withdrawn", **base)
    return pq_answers.Answer("unanswered", **base)


# ONE DOWNLOAD A RUN (22 December 2026). tools/fr_chamber.py reads the same
# 49 MB Questions_ecrites dump minutes before this reader does, and the daily
# sweep fetched it twice (the second time in Range parts: 1,164 s, enough to
# run fr-weekly past its hour). Whoever reads a current dump first keeps it here
# for DUMP_CACHE_HOURS; the other uses that copy. Not committed (.gitignore).
DUMP_CACHE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                          "data", ".dump-cache")
DUMP_CACHE_HOURS = 6


def _dump_path(url):
    return os.path.join(DUMP_CACHE, hashlib.sha1(url.encode("utf-8")).hexdigest()[:16] + "-" +
                        url.rstrip("/").rsplit("/", 1)[-1])


def cached_dump(url, now=None):
    """The bytes kept for url within DUMP_CACHE_HOURS, or None."""
    if os.environ.get("PM_DUMP_CACHE") == "0":
        return None
    path = _dump_path(url)
    try:
        age = (now or time.time()) - os.path.getmtime(path)
        if age > DUMP_CACHE_HOURS * 3600:
            return None
        with open(path, "rb") as fh:
            return fh.read()
    except OSError:
        return None


def keep_dump(url, blob):
    """Keep a freshly read dump for the run's other reader. Never fails the run."""
    if os.environ.get("PM_DUMP_CACHE") == "0":
        return
    try:
        os.makedirs(DUMP_CACHE, exist_ok=True)
        tmp = _dump_path(url) + ".part"
        with open(tmp, "wb") as fh:
            fh.write(blob)
        os.replace(tmp, _dump_path(url))
    except OSError:
        pass


class Dumps:
    """The two question dumps, each downloaded once per run on first use."""

    def __init__(self, client):
        self.client = client
        self.zips, self.errors = {}, {}

    def get(self, code, leg=LEGISLATURE):
        k = code if leg == LEGISLATURE else (code, leg)
        if k in self.zips:
            return self.zips[k]
        if k in self.errors:
            raise LookupError(self.errors[k])
        url = DUMP_URLS.get(code) if leg == LEGISLATURE else (
            dump_url(leg, code) if code in _DUMP_NAMES and leg in LEGISLATURES else None)
        if not url:
            self.errors[k] = "no dump for question type {0} of the {1}th".format(code, leg)
            raise LookupError(self.errors[k])
        try:
            slug = "questions-" + code.lower() + ("" if leg == LEGISLATURE else "-{0}".format(leg))
            # In Range parts where the client offers it (9 December 2026): the
            # host drops whole GETs of the 14th's 134 MB QE dump part-way.
            blob = cached_dump(url)
            if blob is None:
                parts = getattr(self.client, "get_bytes_in_parts", None)
                blob = (parts(url, FEED, slug, timeout=45) if callable(parts)
                        else self.client.get_bytes(url, FEED, slug, archive=False, timeout=600))
                self.zips[k] = zipfile.ZipFile(io.BytesIO(blob))
                keep_dump(url, blob)
            else:
                self.zips[k] = zipfile.ZipFile(io.BytesIO(blob))
        except Exception as exc:                        # noqa: BLE001 - one failure per run
            self.errors[k] = "{0} dump unreadable: {1}: {2}".format(
                code, type(exc).__name__, str(exc)[:120])
            raise LookupError(self.errors[k])
        return self.zips[k]

    def find(self, code, leg, num):
        """The question object, from a file-a-question dump or an export's index."""
        zf = self.get(code, leg)
        name = MEMBER.format(leg, code, num)
        if name in zf.NameToInfo:
            return json.loads(zf.read(name))["question"]
        idx = self.zips.get(("index", code, leg))
        if idx is None:
            idx = {str((q.get("identifiant") or {}).get("numero")): q for q in dump_records(zf)}
            self.zips[("index", code, leg)] = idx
        if str(num) not in idx:
            raise KeyError(name)
        return idx[str(num)]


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

    def recheck(self, row):
        """An earlier legislature's questions lapsed when it ended, and its dumps
        are archived: re-checking one re-downloaded a dump of up to 134 MB a run
        (fr-weekly spent 824 s on pq-answers in the daily sweep, 20 December
        2026, most of it on the 14th's dump)."""
        m = KEY.match(str(row["key"]))
        return not (m and m.group(2) and int(m.group(2)) < LEGISLATURE)

    def fetch(self, row):
        sm = SENATE_KEY.match(str(row["key"]))
        if sm:
            url = row["url"] if str(row["url"] or "").startswith("https://www.senat.fr/") else \
                SENATE_PAGE.format(sm.group(1), row["key"])
            try:
                page = self.client.get_text(url, FEED, "senat-{0}".format(row["key"]))
            except Exception as exc:                    # noqa: BLE001 - a gap, never "unanswered"
                return pq_answers.unreadable("{0}: {1}: {2}".format(url, type(exc).__name__, str(exc)[:120]))
            return parse_senate_page(page, url)
        m = KEY.match(str(row["key"]))
        if not m:
            return pq_answers.unreadable("question id {0!r} is not 'QE <n>' or 'QG <n>'".format(row["key"]))
        code, leg, num = m.group(1), int(m.group(2) or LEGISLATURE), m.group(3)
        name = MEMBER.format(leg, code, num)
        try:
            q = self.dumps.find(code, leg, num)
        except LookupError as exc:
            return pq_answers.unreadable(str(exc))
        except KeyError:
            return pq_answers.unreadable("{0} {1} is not in the dump ({2})".format(code, num, name))
        except ValueError as exc:
            return pq_answers.unreadable("{0}: {1}".format(name, str(exc)[:120]))
        return parse_question(q, leg)


def make_reader(client):
    return FranceReader(client)
