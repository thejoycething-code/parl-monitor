#!/usr/bin/env python3
"""Portugal: the Assembleia da República's written questions and requests.

    python3 tools/pt_chamber.py                      # the last three weeks
    python3 tools/pt_chamber.py --since 2026-09-01
    python3 tools/pt_chamber.py --dry-run
    python3 tools/pt_chamber.py --reclassify

Parity layer 5 (docs/country-parity-handover.md), 10 October 2026. From the
Assembleia's open data (parlamento.pt, the dataset pages
tools/pt_rollcalls.py already discovers files through); the rest is
src/chamber_store.py.

QUESTIONS. PerguntasRequerimentos, one file for the legislature
(RequerimentosXVII_json.txt, 7.8 MB, three requests to find and fetch):
4,076 in the XVII on 10 October 2026, 2,801 written questions (perguntas)
and 1,275 requests (requerimentos), each with its subject (Assunto), its
authors and their group (Autores: nome, GP), the date sent, and each
addressee (Destinatarios: nomeEntidade) with the replies received
(respostas: dataResposta). Classified on the Assunto alone; the first
answer's date is recorded, its PDF never read. A question is keyed on its
legislature, session, type and number ('XVII/2/P/17').

SPEECHES (21 October 2026, parity package 11, branch speeches-questions).
The Intervencoes dataset is still empty for the XVII (docs/portugal-scope.md),
so the plenary record is read from the Diário da Assembleia da República, I
Série, on debates.parlamento.pt, the Assembleia's own catalogue of its
debates:

  * /catalogo/r3/dar/01/<leg>/<session> lists the session's issues
    ('/catalogo/r3/dar/01/17/02/007/2026-09-30': issue 7, the sitting of 30
    September 2026);
  * the issue's page with ?sft=true ("Texto Completo") carries the whole
    issue as text, page by page (<div class="waypointMarker" data-page="4">),
    about 0.5 MB for a 132-page issue. robots.txt disallows the search, the
    PDF page exports and a list of query parameters (q, from, to, nDiario,
    pPeriodo, deputado, org, ...); sft is not among them, and the guard asks
    for every URL. Crawl-delay 20 s, which the guard applies to the host.
  * Measured 21 October 2026: the newest issue was of 30 September (issue 7,
    published 1 October), so the record follows the sitting by about three
    weeks. That lag matched the weekly's 21-day lookback, so most issues
    were published already outside it and never read (only 3 of the first
    14 of session 2 by 13 November). The weekly now looks back
    DAR_LOOKBACK_DAYS (120) and reads every issue in that span it has not
    read, at most MAX_ISSUES a run. Not a same-day source.

THE SHAPE. The text is the official record's, extracted by the Assembleia
("obtido de forma automática ... podendo conter erros"), with lines broken
mid-sentence and each page's running head ("I SÉRIE — NÚMERO 7", the date,
the page number), which are dropped. Every contribution opens with the
record's label and a dash: "O Sr. Almiro Moreira (PSD): —", "A Sr.ª
Secretária (Germana Rocha): —", "O Sr. Ministro de Estado e das Finanças
(Joaquim Miranda Sarmento): —", and a speaker already named in the sitting
again without the name ("O Sr. Ministro de Estado e das Finanças: —"). A
bracket holding a parliamentary group's code is the member's party; one
holding a name is an office-holder's name, the label before it the office.
The chair (Presidente, Vice-Presidente) and the Mesa's secretaries are never
stored; the House's reactions ("(Aplausos do PSD.)", "(Risos)", "(Protestos
do CH.)") are cut before matching. A one-line interjection ("Muito bem!") is
a contribution like any other and simply matches nothing.

THE DEBATE a speech belongs to is the agenda item the chair last announced:
the chair's sentence naming a Projeto or Proposta de Lei, a Projeto de
Resolução or a Petição, or the "ponto N da ordem do dia"; before any, the
sitting itself ("Reunião plenária de 30 de setembro de 2026"). A speech is
keyed '<leg>/<session>/<issue>#<n>', its order in the issue; an issue is read
once (the I Série is published final).
"""

from __future__ import annotations

import html as htmlmod
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import chamber_store as cs  # noqa: E402
from src.http import FetchError  # noqa: E402
import pt_rollcalls as pt  # noqa: E402

CC = "pt"
LEG = pt.CURRENT_LEGISLATURE
DATASET = ("/Cidadania/Paginas/DAPerguntasRequerimentos.aspx", "Requerimentos")
DETAIL = ("https://www.parlamento.pt/ActividadeParlamentar/Paginas/"
          "DetalhePerguntaRequerimento.aspx?BID={0}")
KINDS = {"Pergunta": ("written", "P"), "Requerimento": ("request", "R")}


def parse(rec):
    kind, code = KINDS.get(rec.get("Tipo"), ("written", "P"))
    authors = rec.get("Autores") or []
    first = authors[0] if authors else {}
    asker = first.get("nome")
    if asker and len(authors) > 1:
        asker = "{0} and {1} other(s)".format(asker, len(authors) - 1)
    to = [d.get("nomeEntidade") for d in rec.get("Destinatarios") or [] if d.get("nomeEntidade")]
    replies = [r.get("dataResposta") for d in rec.get("Destinatarios") or []
               for r in d.get("respostas") or [] if r.get("dataResposta")]
    return {"question_id": "{0}/{1}/{2}/{3}".format(rec.get("Legislatura") or LEG,
                                                    rec.get("Sessao"), code, rec.get("Nr")),
            "kind": kind, "date": (rec.get("DataEnvio") or rec.get("DtEntrada") or "")[:10],
            "title": rec.get("Assunto") or "", "text": None, "asker": asker,
            "party": first.get("GP"), "addressee": "; ".join(dict.fromkeys(to)) or None,
            "answered": min(replies)[:10] if replies else None,
            "url": DETAIL.format(rec.get("Id")) if rec.get("Id") else None}


def leg_of(run):
    """The legislature read (roman): --term (the history backfill, 23 October
    2026: Chris, "backfill everyone back to 2010") or the current."""
    return str(getattr(run, "term", None) or LEG).upper()


def questions(run):
    pt.DATASETS.setdefault("questions", DATASET)
    leg = leg_of(run)
    until = getattr(run, "until", None)
    try:
        recs = pt.fetch_dataset(run.client, "questions", leg)
    except (FetchError, ValueError) as exc:
        run.gap("PerguntasRequerimentos {0} unreadable: {1}".format(leg, str(exc)[:100]))
        return
    listed = matched = 0
    for rec in recs if isinstance(recs, list) else []:
        q = parse(rec)
        if until and q["date"] and q["date"] > until:
            continue
        if not q["date"] or q["date"] <= run.since:
            # Re-read an older question only to record its answer, when stored.
            if q["answered"] and run.conn.execute(
                    "SELECT 1 FROM pt_questions WHERE question_id=? AND answered IS NULL",
                    (q["question_id"],)).fetchone() and not run.dry_run:
                run.conn.execute("UPDATE pt_questions SET answered=?, last_seen=? WHERE "
                                 "question_id=?", (q["answered"], run.today, q["question_id"]))
            continue
        listed += 1
        m = cs.classify_question(run.taxes, q["title"])
        if not m:
            continue
        matched += 1
        run.question(q, m)
    run.read("perguntas:{0}:{1}".format(run.since, run.today), "questions", run.today, None,
             listed, matched, 0)
    run.log("  [perguntas] {0} sent since {1}, {2} on our ground".format(
        listed, run.since, matched))


# --- speeches: the Diário da Assembleia da República, I Série ------------------------

DAR = "https://debates.parlamento.pt"
DAR_FEED = "pt-dar"
LEG_NUM = {"XI": "11", "XII": "12", "XIII": "13", "XIV": "14", "XV": "15", "XVI": "16",
           "XVII": "17", "XVIII": "18"}
MAX_ISSUES = 12           # issues read in one run, at most (each costs 20 s of crawl-delay)
# The record follows the sitting by about three weeks, as long as the
# weekly's default lookback (21 days): an issue was often published already
# outside the window and never read (13 November 2026: 3 of the session's
# first 14 issues read). The current legislature's weekly therefore looks
# back DAR_LOOKBACK_DAYS by sitting date, skipping issues already read
# (no request for those), within MAX_ISSUES a run.
DAR_LOOKBACK_DAYS = 120
# An earlier legislature (--term, the history backfill): every session of it,
# and as many issues as the run's budget allows (at 20 s each, robots.txt).
MAX_ISSUES_TERM = 400
_ISSUE = re.compile(r'href="(/catalogo/r3/dar/01/(\d+)/(\d+)/(\d+)/(\d{4}-\d{2}-\d{2}))"')
_SESSION = re.compile(r'href="/catalogo/r3/dar/01/(\d+)/(\d+)"')
_PAGE = re.compile(r'(?is)<div class="waypointMarker" data-page="\d+">(.*?)</div>')
_PARA = re.compile(r"(?is)<p>(.*?)</p>")
_RUNNING = re.compile(r"(?i)^(?:I SÉRIE\s*[—–-]\s*NÚMERO \d+|\d{1,2} DE [A-ZÇ]+ DE \d{4}|\d{1,4})$")
_LABEL = re.compile(r"(?:(?<=\s)|^)(?:O|A)\s+Sr\.(?:ª)?\s+([A-ZÁÉÍÓÚÂÊÔÃÕÇ][^:—()]{0,140}?)"
                    r"\s*(?:\(([^()]{1,80})\))?\s*:\s*[—–]\s*")
_REACTION = re.compile(r"\((?:Aplausos|Risos|Protestos|Vozes|Pausa|Murmúrios|Apartes|Burburinho|"
                       r"Manifestações|Palmas|Sinais|Neste momento|O orador|A oradora)[^()]{0,200}\)")
_GROUP = re.compile(r"^[A-Z][A-Za-z]{0,4}(?:-[A-Z]{1,3})?$")
_CHAIR = re.compile(r"(?i)^(?:presidente|vice-presidente|secretári[oa])\b")
_ITEM = re.compile(r"(?i)\b(?:Projetos? de Lei|Propostas? de Lei|Projetos? de Resolução|"
                   r"Petição|Petições|ponto)\b")
_ANNOUNCE = re.compile(r"(?i)\b(?:passamos|segue-se|vamos agora|ponto \d+|ponto seguinte|"
                       r"\w+ ponto|discussão|debate|apreciação)\b")
_CLOSING = re.compile(r"(?i)\bfim d[eo]st[ea] ponto|encerramento deste ponto")
_ABBREV = re.compile(r"\b(n|N|Sr|Srs|Sr\.ª|art|Dr|Dra|al)\.(?=\s*[ºªo]|\s|ª)")
MONTHS_PT = ("janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto",
             "setembro", "outubro", "novembro", "dezembro")


def dar_text(page):
    """The issue's text, one string, the running heads dropped."""
    out = []
    for block in _PAGE.findall(page or ""):
        for p in _PARA.findall(block):
            t = " ".join(htmlmod.unescape(re.sub(r"<[^>]+>", " ", p)).split())
            if t and not _RUNNING.match(t):
                out.append(t)
    return " ".join(out)


def dar_turns(text):
    """[{'label', 'office', 'name', 'party', 'chair', 'text'}] in order."""
    marks = list(_LABEL.finditer(text or ""))
    out, names = [], {}
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        label, bracket = " ".join(m.group(1).split()), (m.group(2) or "").strip()
        words = " ".join(_REACTION.sub(" ", text[m.end():end]).split())
        party = bracket if bracket and _GROUP.match(bracket) else None
        if party or not bracket:
            # A member ('Almiro Moreira (PSD)'), or an office named again
            # without its holder ('Ministro de Estado e das Finanças').
            name = names.get(label) if not party else label
            office = None if party else label
            if not party and name is None and not _CHAIR.match(label):
                name = label if not re.search(r"(?i)\b(minist|secretári|deputad)", label) else None
        else:
            office, name = label, bracket
            names[label] = bracket
        out.append({"label": label, "office": office, "name": name, "party": party,
                    "chair": bool(_CHAIR.match(label)), "text": words})
    return out


def agenda_item(words):
    """The agenda item a chair's turn announces: its first sentence naming an
    initiative, a petition or a point of the order of the day AND announcing
    it ("Passamos ao ponto 5 ..., que consiste na apreciação ... dos Projetos
    de Lei n.os ..."); None when it announces none."""
    flat = _ABBREV.sub(lambda m: m.group(1) + "\u2024", words or "")
    for sentence in re.split(r"(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÂÊÔÃÕÇ])", flat):
        if _ITEM.search(sentence) and _ANNOUNCE.search(sentence) and len(sentence) > 30 \
                and not _CLOSING.search(sentence):
            return cs_clip(sentence.replace("\u2024", ".").strip(" ,;:."), 240)
    return None


def sitting_title(date):
    y, mo, d = date.split("-")
    return "Reunião plenária de {0} de {1} de {2}".format(int(d), MONTHS_PT[int(mo) - 1], y)


def issues(run):
    """[(path, leg, session, issue, date)] of the current legislature's latest
    sessions, oldest first."""
    roman = leg_of(run)
    leg = LEG_NUM.get(roman, "17")
    page = run.client.get_text("{0}/catalogo/r3/dar/01/{1}".format(DAR, leg), DAR_FEED,
                               "dar-leg-{0}".format(leg), archive=False)
    sessions = sorted({int(s) for lg, s in _SESSION.findall(page) if lg == leg})
    if roman == LEG:
        sessions = sessions[-2:]
    out = set()
    for ses in sessions:
        listing = run.client.get_text("{0}/catalogo/r3/dar/01/{1}/{2:02d}".format(DAR, leg, ses),
                                      DAR_FEED, "dar-{0}-{1:02d}".format(leg, ses), archive=False)
        for path, lg, sn, num, date in _ISSUE.findall(listing):
            if lg == leg and int(sn) == ses:
                out.add((path, lg, sn, num, date))
    return sorted(out, key=lambda x: (x[4], x[3]))


def dar_since(run, roman, until):
    """The earliest sitting date the speeches step reads: the run's --since,
    or for the current legislature's weekly (no --until) DAR_LOOKBACK_DAYS
    back when that is earlier, because the record lags the sitting."""
    if roman != LEG or until != "9999":
        return run.since
    import datetime
    back = (datetime.date.fromisoformat(run.today)
            - datetime.timedelta(days=DAR_LOOKBACK_DAYS)).isoformat()
    return min(run.since, back)


def speeches(run):
    try:
        listed = issues(run)
    except (FetchError, ValueError) as exc:
        run.gap("Diário da Assembleia catalogue unreadable: {0}".format(str(exc)[:100]))
        return
    until = getattr(run, "until", None) or "9999"
    roman = leg_of(run)
    since = dar_since(run, roman, until)
    todo = [x for x in listed if since <= x[4] <= until]
    cap = MAX_ISSUES if roman == LEG else MAX_ISSUES_TERM
    run.log("  [DAR] {0} issue(s) of the I Série since {1}".format(len(todo), since))
    fetched = 0
    for path, lg, sn, num, date in todo:
        doc_id = "{0}/{1}/{2}".format(roman, sn, num)
        if cs.read_state(run.conn, CC, doc_id)[1] == "read":
            if not run.dry_run:
                cs.seen(run.conn, CC, doc_id, run.today)
                # Commit per item: never hold the write lock across a request (24 October 2026: Chris, 'fix the Ecuador lock issue now').
                run.conn.commit()
            continue
        if fetched >= cap:
            run.log("  [DAR] {0} issue(s) read this run; the rest next run".format(fetched))
            return
        if run.out_of_time("Diário issues", fetched):
            return
        url = DAR + path + "?sft=true"
        try:
            page = run.client.get_text(url, DAR_FEED, "dar-{0}-{1}-{2}".format(lg, sn, num),
                                       timeout=180)
        except FetchError as exc:
            if not cs.not_found(exc):
                run.gap("Diário {0} unreadable: {1}".format(doc_id, str(exc)[:100]))
                if not run.dry_run:
                    run.conn.commit()
            if getattr(exc, "host_skipped", False):
                # 8 December 2026: the full text answers a browser check
                # (src/http.py BROWSER_CHECK_PAGE); the host is closed for
                # the run, and the rest waits for the next.
                return
            continue
        fetched += 1
        dar_issue(run, doc_id, date, DAR + path, dar_text(page))


def dar_issue(run, doc_id, date, url, text):
    turns = dar_turns(text)
    debate = sitting_title(date)
    titles, matched, chars, members, n = {}, 0, 0, 0, 0
    for t in turns:
        n += 1
        if t["chair"]:
            debate = agenda_item(t["text"]) or debate
            continue
        if not t["text"]:
            continue
        members += 1
        chars += len(t["text"])
        if debate not in titles:
            titles[debate] = cs.classify_title(run.taxes, debate)
        m = cs.classify_speech(run.taxes, t["text"], titles[debate])
        if not m:
            continue
        matched += 1
        run.speech({"speech_id": "{0}#{1}".format(doc_id, n), "doc_id": doc_id, "date": date,
                    "chamber": None, "debate_id": cs.short_id(doc_id, debate), "debate": debate,
                    "speaker": t["name"] or t["label"], "party": t["party"],
                    "role": t["office"] or "member", "person_id": None, "text": t["text"],
                    "url": url, "title_areas": titles[debate].areas}, m)
    run.read(doc_id, "speeches", date, None, members, matched, chars,
             "read" if turns else "partial")
    run.log("  [DAR] {0} ({1}): {2} contribution(s), {3} on our ground".format(
        doc_id, date, members, matched))


def cs_clip(text, n):
    text = " ".join((text or "").split())
    return text if len(text) <= n else text[:n - 3].rsplit(" ", 1)[0].rstrip(",;:") + "..."


if __name__ == "__main__":
    sys.exit(cs.main(CC, {"questions": questions, "speeches": speeches}, doc=__doc__))
