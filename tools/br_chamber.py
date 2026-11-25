#!/usr/bin/env python3
"""Brazil: the Câmara's requests for information and plenary speeches.

    python3 tools/br_chamber.py                      # the last three weeks
    python3 tools/br_chamber.py --since 2026-09-01
    python3 tools/br_chamber.py --dry-run
    python3 tools/br_chamber.py --reclassify

Parity layer 5 (docs/country-parity-handover.md), 10 October 2026. From the
Câmara's open-data API (dadosabertos.camara.leg.br/api/v2, keyless; the
source tools/br_rollcalls.py reads); the rest is src/chamber_store.py.

QUESTIONS. A deputy's written question to a minister is a Requerimento de
Informação (siglaTipo RIC; the Constitution, art. 50 para. 2, gives the
minister thirty days). Listed a hundred to a page by presentation date
(about 17 between 1 and 9 October 2026, an election month; several hundred
in a sitting month), classified on the ementa alone ("Requer informações ao
Ministro da Saúde acerca de ..."), which names the minister. For a request
on our ground the author is asked for (/proposicoes/<id>/autores, then the
deputy's party): two requests per stored item, none for the rest. Whether it
was answered is not read: the register's situation field says where the
request is, not what the minister said.

SPEECHES (11 October 2026, branch gaps-speeches), within a small budget.
The open-data API gives discursos only per deputy (513 requests a week), so
the step reads the Câmara's own search by date instead: the SitCamaraWS
service ListarDiscursosPlenario (www.camara.leg.br/SitCamaraWS/
SessoesReunioes.asmx, keyless; robots.txt disallows none of /SitCamaraWS or
/internet/sitaqweb, measured 11 October 2026) lists every plenary speech in
a date range in ONE request (August 2026: 239 speeches, 300 KB): session,
phase (Ordem do Dia, Breves Comunicações, ...), speaker with party and
state at the speech, the Câmara's own index terms (txtIndexacao) and its
summary (sumário). The index and summary are only a PRE-FILTER: a speech
whose summary or index is on our ground (tier 1 or 2; 26 of August's 239) is
then read whole, one request each, from the Câmara's speech page
(internet/sitaqweb/TextoHTML.asp, about 6 KB), and stored only if its OWN
WORDS match (the long-transcript guard, src/chamber_store.py). The words of
anyone the speech quotes taking the floor (the President's interventions,
"O SR. PRESIDENTE (...) -") and the stage notes ("(Palmas.)") are cut. So a
sitting week costs one list and a few dozen speech pages. A speech the
summary misses is missed: the summary is written by the Câmara's own
indexers and names the subjects spoken on.

The speaker's member_key comes from br_members (the Câmara's deputies, by
name and state); a guest at a solemn session has none. The list of 1 to 9
October 2026 was empty (an election week); summaries follow the sitting by
days, so Brazil is not a same-day source (no live read).
"""

from __future__ import annotations

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import chamber_store as cs  # noqa: E402
from src.http import FetchError  # noqa: E402

CC = "br"
FEED = "br-chamber"
API = "https://dadosabertos.camara.leg.br/api/v2"
PAGE = 100
MAX_PAGES = 30
PAGE_URL = "https://www.camara.leg.br/proposicoesWeb/fichadetramitacao?idProposicao={0}"


ADDRESSEE = re.compile(
    r"(?:Ministr[oa]|Minist[ée]rio|Presidente|Secret[áa]ri[oa]|Comandante|Controlador|"
    r"Advogad[oa]-Geral)\b.*?(?=,|;|\.\s|\s+(?:acerca|sobre|a respeito|em relação|referente|"
    r"quanto|para|no sentido|informações)\b|$)")
HONORIFIC = re.compile(r"^(?:(?:Excelent[íi]ssim[oa]|Exm[oa]\.?|Senhor[a]?|Sr[a]?\.?)\s+)+")


def addressee(ementa):
    """'Ministro de Estado da Saúde' from 'Requer informações ao Ministro de
    Estado da Saúde, Sr. ..., acerca de ...' (or 'ao Ministério da ...'), or None."""
    m = ADDRESSEE.search(ementa or "")
    if not m:
        return None
    return HONORIFIC.sub("", " ".join(m.group(0).split()))[:160] or None


def author(run, pid):
    """('Name', 'PARTY') of a request's first signatory, or (None, None)."""
    try:
        got = run.client.get_json("{0}/proposicoes/{1}/autores".format(API, pid), FEED,
                                  "autores-{0}".format(pid)).get("dados") or []
    except FetchError:
        return None, None
    got = sorted(got, key=lambda a: a.get("ordemAssinatura") or 99)
    if not got:
        return None, None
    name, uri = got[0].get("nome"), got[0].get("uri") or ""
    party = None
    if "/deputados/" in uri:
        try:
            dep = run.client.get_json(uri, FEED, "deputado-{0}".format(uri.rsplit("/", 1)[-1]))
            party = ((dep.get("dados") or {}).get("ultimoStatus") or {}).get("siglaPartido")
        except FetchError:
            pass
    if len(got) > 1:
        name = "{0} and {1} other(s)".format(name, len(got) - 1)
    return name, party


# The API refuses a presentation-date range much longer than three months
# (HTTP 400 for 1 March or 1 June to 22 October 2026, an answer for 1 July:
# measured 22 October 2026, branch pq-answers-fix), so a longer window (the
# questions' one-off backfill, src/chamber_store.QUESTIONS_FROM) is asked in
# slices of at most WINDOW_DAYS, newest first.
WINDOW_DAYS = 90
SPEECH_WINDOW_DAYS = 31
# The Senate's list in four-week windows (15 November 2026): every 31-day
# window from 25 February to 27 March failed, in every year 2010 to 2026,
# while every other 31-day window answered. That is the one window longer
# than a calendar month, so the Senate appears to cap a list at a month;
# 28 days is always inside it.
SENADO_WINDOW_DAYS = 28
# A speech whose words came back empty is not "read" (15 November 2026):
# every Câmara text before 2022 (3,175 of them on 14 November) came back
# without an "O SR." label and was marked read, so it would never be asked
# again. Now it is stamped status 'empty' with this reader version and asked
# again when the version changes (raise it with a fix to speech_words).
EMPTY_READER = "3"   # 3: labels split across source lines (15 November 2026)


def windows(since, until, days=WINDOW_DAYS):
    """[(start, end)] ISO slices covering since..until, newest first."""
    import datetime
    lo, hi = datetime.date.fromisoformat(since), datetime.date.fromisoformat(until)
    out = []
    while hi >= lo:
        start = max(lo, hi - datetime.timedelta(days=days - 1))
        out.append((start.isoformat(), hi.isoformat()))
        hi = start - datetime.timedelta(days=1)
    return out


def questions(run):
    listed = []
    # A past period's end (the history backfill's --until, 23 October 2026).
    until = getattr(run, "until", None) or run.today
    for start, end in windows(run.since, until):
        url = ("{0}/proposicoes?siglaTipo=RIC&dataApresentacaoInicio={1}&dataApresentacaoFim={2}"
               "&itens={3}&ordem=DESC&ordenarPor=id".format(API, start, end, PAGE))
        page = 1
        while page <= MAX_PAGES:
            try:
                got = run.client.get_json(url + "&pagina={0}".format(page), FEED,
                                          "ric-{0}-{1}-p{2}".format(start, end, page)).get("dados") or []
            except FetchError as exc:
                run.gap("requests for information {0} to {1}, page {2}: {3}".format(
                    start, end, page, str(exc)[:100]))
                return
            listed += got
            if len(got) < PAGE:
                break
            page += 1
    matched = 0
    for p in listed:
        ementa = p.get("ementa") or ""
        m = cs.classify_question(run.taxes, ementa)
        if not m:
            continue
        matched += 1
        known = run.conn.execute("SELECT asker, party FROM br_questions WHERE question_id=?",
                                 ("RIC {0}/{1}".format(p.get("numero"), p.get("ano")),)).fetchone()
        if known and known[0]:
            name, party = known
        elif run.out_of_time("request authors", matched):
            name, party = None, None
        else:
            name, party = author(run, p["id"])
        run.question({"question_id": "RIC {0}/{1}".format(p.get("numero"), p.get("ano")),
                      "kind": "request", "date": (p.get("dataApresentacao") or "")[:10],
                      "title": ementa, "text": None, "asker": name, "party": party,
                      "addressee": addressee(ementa), "answered": "untracked",
                      "url": PAGE_URL.format(p["id"])}, m)
        if not run.dry_run:
            # Commit per item: never hold the write lock across a request (24 October 2026: Chris, 'fix the Ecuador lock issue now').
            run.conn.commit()
    run.read("ric:{0}:{1}".format(run.since, until), "questions", run.today, None,
             len(listed), matched, 0)
    run.log("  [ric] {0} request(s) for information presented since {1}, {2} on our ground"
            .format(len(listed), run.since, matched))


# --- speeches ------------------------------------------------------------------------

LIST = ("https://www.camara.leg.br/SitCamaraWS/SessoesReunioes.asmx/ListarDiscursosPlenario"
        "?dataIni={0}&dataFim={1}&codigoSessao=&parteNomeParlamentar=&siglaPartido=&siglaUF=")
TEXT = ("https://www.camara.leg.br/internet/sitaqweb/TextoHTML.asp?etapa=5&nuSessao={sessao}"
        "&nuQuarto={quarto}&nuOrador={orador}&nuInsercao={insercao}&sgFaseSessao={fase}"
        "&Data={data}")
SIGLAS = (("Proposta de Emenda à Constituição", "PEC"), ("Projeto de Lei Complementar", "PLP"),
          ("Projeto de Lei", "PL"), ("Medida Provisória", "MPV"),
          ("Projeto de Decreto Legislativo", "PDL"), ("Projeto de Resolução", "PRC"))
_BILL = re.compile(r"(Proposta de Emenda à Constituição|Projeto de Lei Complementar|"
                   r"Projeto de Lei|Medida Provisória|Projeto de Decreto Legislativo|"
                   r"Projeto de Resolução)(?:\s*\([A-Z]+\))?\s+n[ºo°]\s*([\d.]+),?\s+de\s+(\d{4})")
_LABEL = re.compile(r"(?:\bO SR\.|\bA SRA\.)\s+([^()\n]{2,80}?)\s*\(([^)]*)\)\s*[-–—]\s*")
_STAGE = re.compile(r"\((?:Palmas|Pausa|Manifestação|Manifestações|Risos|Apupos|Vaias|"
                    r"Não identificad|Intervenção|Intervenções|Tumulto|Soa a campainha|"
                    r"Procede-se)[^()]*\)")


def _iso(ddmmyyyy):
    d, m, y = (ddmmyyyy or "").strip()[:10].split("/")
    return "{0}-{1}-{2}".format(y, m, d)


def _br(iso):
    y, m, d = iso.split("-")
    return "{0}/{1}/{2}".format(d, m, y)


def listed_speeches(xml_text):
    """[{sessao, data, fase, fase_desc, orador, nome, partido, uf, hora, quarto,
    insercao, indexacao, sumario}] from ListarDiscursosPlenario."""
    import xml.etree.ElementTree as ET
    out = []
    root = ET.fromstring(xml_text)
    for s in root.iter("sessao"):
        sessao = (s.findtext("codigo") or "").strip()
        data = (s.findtext("data") or "").strip()
        for f in s.iter("faseSessao"):
            for d in f.iter("discurso"):
                hora = (d.findtext("horaInicioDiscurso") or "").strip()
                out.append({
                    "sessao": sessao, "data": _iso(data) if data else None,
                    "fase": (f.findtext("codigo") or "").strip(),
                    "fase_desc": (f.findtext("descricao") or "").strip(),
                    "orador": (d.findtext("orador/numero") or "").strip(),
                    "nome": (d.findtext("orador/nome") or "").strip(),
                    "partido": (d.findtext("orador/partido") or "").strip() or None,
                    "uf": (d.findtext("orador/uf") or "").strip() or None,
                    "hora": hora[11:16] if len(hora) >= 16 else None,
                    "quarto": (d.findtext("numeroQuarto") or "").strip(),
                    "insercao": (d.findtext("numeroInsercao") or "").strip(),
                    "indexacao": (d.findtext("txtIndexacao") or "").strip(),
                    "sumario": (d.findtext("sumario") or "").strip()})
    return out


def speech_words(page):
    """The speaker's own words from a TextoHTML page: from the first
    'O SR. NAME (PARTY - UF. ...) -' label on, keeping only the turns of
    that first speaker (an interruption by the chair or a colleague is cut),
    without the stage notes."""
    t = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", page or "")
    # In an HTML page a line break in the source is a space (15 November
    # 2026): pages before 2022 break the label inside its bold tag
    # ("<b>O\nSR. EROS BIONDINI </b>"), so the label never matched and every
    # one of them read as empty. The Senate's plain text keeps its lines.
    if re.search(r"(?i)<\s*(p|br|div|b|html|body)\b", t):
        t = re.sub(r"\s*\r?\n\s*", " ", t)
    t = re.sub(r"(?i)<\s*(br|/p|/div)\b[^>]*>", "\n", t)
    import html as htmlmod
    t = htmlmod.unescape(re.sub(r"<[^>]+>", " ", t))
    t = "\n".join(" ".join(ln.split()) for ln in t.split("\n") if ln.strip())
    labels = list(_LABEL.finditer(t))
    if not labels:
        return ""
    first = " ".join(labels[0].group(1).split()).upper()
    parts = []
    for i, m in enumerate(labels):
        end = labels[i + 1].start() if i + 1 < len(labels) else len(t)
        if " ".join(m.group(1).split()).upper() == first:
            parts.append(t[m.end():end])
    words = _STAGE.sub(" ", "\n".join(parts))
    return "\n".join(" ".join(ln.split()) for ln in words.split("\n") if ln.strip())


def bill_of(sumario):
    """'PL 956/2015' named first in a summary, or None."""
    m = _BILL.search(sumario or "")
    if not m:
        return None
    sigla = next(code for words, code in SIGLAS if m.group(1) == words)
    return "{0} {1}/{2}".format(sigla, int(m.group(2).replace(".", "")), m.group(3))


def deputies(conn):
    """{(folded name, UF): member_key} of the Câmara; shared keys map to None."""
    from src.noise import fold
    out = {}
    try:
        rows = conn.execute("SELECT member_key, name, uf FROM br_members WHERE chamber = 'camara'"
                            ).fetchall()
    except Exception:                               # noqa: BLE001
        return {}
    for key, name, uf in rows:
        k = (" ".join(fold(name or "").lower().split()), uf)
        out[k] = None if k in out else key
    return out


def already_read(conn, sid):
    """True when a speech file needs no new request: read with words, or
    found empty by this reader version."""
    try:
        row = conn.execute("SELECT status, chars, version FROM {0}_record_reads "
                           "WHERE doc_id=?".format(CC), (sid,)).fetchone()
    except Exception:                               # noqa: BLE001
        return False
    if not row:
        return False
    status, chars, version = row
    return (status == "read" and (chars or 0) > 0) or (status == "empty"
                                                       and version == EMPTY_READER)


def mark_speech(run, sid, date, hit, words):
    if run.dry_run:
        return
    if words:
        cs.mark_read(run.conn, CC, sid, "speech-file", date, None, 1, hit, len(words), run.today)
    else:
        cs.mark_read(run.conn, CC, sid, "speech-file", date, EMPTY_READER, 1, 0, 0, run.today,
                     status="empty")
    run.conn.commit()


def note_empty(run, who, empty):
    """One gap line for the speeches whose text held no words."""
    if empty:
        run.gap("{0} speech text(s) came back with no words ({1}), first {2}".format(
            len(empty), who, empty[0]), permanent=True)


def speeches(run):
    """The Câmara's plenary speeches, then the Senate's (13 November 2026)."""
    camara_speeches(run)
    senado_speeches(run)


def camara_speeches(run):
    from src.noise import fold
    # A past period's end (the history backfill's --until, 23 October 2026).
    until = getattr(run, "until", None) or run.today
    # The list a month at a time, newest first (13 November 2026). The
    # history backfill asked for all of 2026 in one request on 23 October;
    # it failed twice (one attempt, 120 s) and no speech before 13 October
    # was ever stored. A month is about 250 speeches and 300 KB; a window
    # that fails is a gap and the others are still read.
    listed = []
    failed = 0
    for start, end in windows(run.since, until, SPEECH_WINDOW_DAYS):
        # The lists too may wait for a scheduled job (14 November 2026): a
        # year is twelve of them, each up to 120 s, before the first speech.
        if run.out_of_time("speech lists", len(listed)):
            break
        try:
            raw = run.client.get_text(LIST.format(_br(start), _br(end)), FEED,
                                      "discursos-{0}-{1}".format(start, end), timeout=120)
            listed += listed_speeches(raw)
        except (FetchError, ValueError, SyntaxError) as exc:
            failed += 1
            run.gap("speech list {0} to {1} unreadable: {2}".format(start, end, str(exc)[:100]))
    if failed and not listed:
        return
    # A speech is listed once, whatever window answered it.
    seen = set()
    listed = [sp for sp in listed if not ((sp["sessao"], sp["quarto"], sp["insercao"]) in seen
                                          or seen.add((sp["sessao"], sp["quarto"], sp["insercao"])))]
    members = deputies(run.conn)
    ementas = {}
    sessions = {}
    for sp in listed:
        sessions.setdefault((sp["sessao"], sp["data"]), {"n": 0, "pre": 0, "matched": 0,
                                                         "chars": 0, "done": 0})["n"] += 1
    fetched, empty = 0, []
    for sp in listed:
        sess = sessions[(sp["sessao"], sp["data"])]
        pre = cs.classify_question(run.taxes, sp["sumario"], sp["indexacao"])
        if not pre:
            sess["done"] += 1
            continue
        sess["pre"] += 1
        sid = "{0}#{1}-{2}".format(sp["sessao"], sp["quarto"], sp["insercao"])
        if already_read(run.conn, sid):
            sess["done"] += 1
            continue
        if run.out_of_time("speeches", fetched):
            break
        url = TEXT.format(sessao=sp["sessao"], quarto=sp["quarto"], orador=sp["orador"],
                          insercao=sp["insercao"], fase=sp["fase"], data=_br(sp["data"]))
        try:
            page = run.client.get_text(url, FEED, "texto-{0}-{1}-{2}".format(
                sp["sessao"], sp["quarto"], sp["insercao"]))
        except FetchError as exc:
            run.gap("speech {0} unreadable: {1}".format(sid, str(exc)[:80]))
            continue
        fetched += 1
        sess["done"] += 1
        words = speech_words(page)
        sess["chars"] += len(words)
        bill = bill_of(sp["sumario"])
        if bill and bill not in ementas:
            row = run.conn.execute("SELECT ementa FROM br_bills WHERE bill_key=?",
                                   (bill,)).fetchone()
            ementas[bill] = row[0] if row and row[0] else None
        if bill:
            debate = "{0}{1}".format(bill, ": " + ementas[bill] if ementas.get(bill) else "")
            debate_id = bill
        else:
            debate = "{0}, sessão {1}".format(sp["fase_desc"] or sp["fase"], sp["sessao"])
            debate_id = cs.short_id(sp["sessao"], sp["fase"])
        title = cs.classify_title(run.taxes, debate)
        m = cs.classify_speech(run.taxes, words, title)
        hit = 0
        if m:
            hit = 1
            sess["matched"] += 1
            key = members.get((" ".join(fold(sp["nome"]).lower().split()), sp["uf"]))
            run.speech({"speech_id": sid, "doc_id": "sessao-{0}".format(sp["sessao"]),
                        "date": sp["data"], "chamber": "Câmara dos Deputados",
                        "debate_id": debate_id, "debate": debate, "speaker": sp["nome"],
                        "party": sp["partido"], "role": "member" if key else
                        "not a deputy on the roster", "person_id": key, "text": words,
                        "url": url, "title_areas": title.areas}, m)
        if not words:
            empty.append(url)
        mark_speech(run, sid, sp["data"], hit, words)
    note_empty(run, "Câmara", empty)
    for (sessao, data), s in sorted(sessions.items(), key=lambda x: (x[0][1] or "", x[0][0])):
        run.read("sessao-{0}".format(sessao), "speeches", data,
                 "{0} pre-filtered on the summary".format(s["pre"]), s["n"], s["matched"],
                 s["chars"], "read" if s["done"] >= s["n"] else "partial")
    run.log("  [discursos] {0} plenary speech(es) since {1} in {2} session(s); {3} on our ground "
            "by the Câmara's summary, read whole; {4} on our ground in their own words".format(
                len(listed), run.since, len(sessions), sum(s["pre"] for s in sessions.values()),
                sum(s["matched"] for s in sessions.values())))


# --- the Senate's speeches (13 November 2026) -----------------------------------------
#
# Probed from the Mini on 13 November 2026 (branch claude/br-senado-probe): the
# Senate's open-data API lists every plenary speech in a date range in one
# request (/plenario/lista/discursos/<ini>/<fim>.json; October 2026: 13
# sessions, 244 speeches, 492 KB), each with the Senate's own summary
# (Resumo) and index terms (Indexacao), the speaker's CodigoParlamentar,
# party and state, and TextoIntegralTxt, the full transcript as plain text
# over the same API (/discurso/texto-integral/<id>, about 2 KB). The same
# pre-filter as the Câmara's: a speech whose summary or index is on our
# ground is read whole and stored only if its own words match. A guest
# ("Autor Externo") is stored with no person_id, as a Câmara guest is.

SENADO_LIST = "https://legis.senado.leg.br/dadosabertos/plenario/lista/discursos/{0}/{1}.json"
SENADO_TEXT = "https://legis.senado.leg.br/dadosabertos/discurso/texto-integral/{0}"


def _many(x):
    return x if isinstance(x, list) else ([x] if x else [])


def listed_senado_speeches(obj):
    """[{sessao, data, sessao_desc, id, fase, nome, tipo, codigo, partido, uf,
    indexacao, sumario, text_url}] from the Senate's DiscursosSessao JSON."""
    out = []
    sessoes = (((obj or {}).get("DiscursosSessao") or {}).get("Sessoes") or {}).get("Sessao")
    for s in _many(sessoes):
        for p in _many((s.get("Pronunciamentos") or {}).get("Pronunciamento")):
            uso = p.get("TipoUsoPalavra") or {}
            pid = str(p.get("CodigoPronunciamento") or p.get("id") or "").strip()
            if not pid:
                continue
            out.append({
                "sessao": str(s.get("CodigoSessao") or "").strip(),
                "sessao_desc": " ".join(x for x in (s.get("DescricaoSessao"),
                                                    s.get("NumeroSessao")) if x),
                "data": (p.get("Data") or s.get("DataSessao") or "")[:10] or None,
                "id": pid, "fase": (uso.get("Descricao") or uso.get("Sigla") or "").strip(),
                "nome": (p.get("NomeAutor") or "").strip(),
                "tipo": (p.get("TipoAutor") or "").strip(),
                "codigo": str(p.get("CodigoParlamentar") or "").strip() or None,
                "partido": (p.get("Partido") or "").strip() or None,
                "uf": (p.get("UF") or "").strip() or None,
                "indexacao": (p.get("Indexacao") or "").strip(),
                "sumario": (p.get("Resumo") or "").strip(),
                "text_url": (p.get("TextoIntegralTxt") or "").strip()
                or SENADO_TEXT.format(pid)})
    return out


def _ymd(iso):
    return iso.replace("-", "")


# --- the Senate before 2017, one senator at a time (25 November 2026) ---------------
#
# Probed from the Mini on 25 November 2026: the plenary list answers Sessoes
# null for every 2015 and 2016 window, even one day on which senators spoke,
# but each senator's own list (senador/{codigo}/discursos) has them, with the
# Senate's summary and index; the texts (discurso/texto-integral) carry the
# usual "O SR. NAME (PARTY - UF) -" label. The list names no session, so a
# speech is kept by its date. Senators come from each legislature's list
# (legislature 54 began 1 February 2011, one every four years); 250 in the
# 55th, so a year is about 250 list requests. Only for SENADO_BY_SENATOR:
# other years keep the plenary list, which names the session.
# The years the plenary list has nothing for (2014 and 2017 answer).
SENADO_BY_SENATOR = ("2015-01-01", "2016-12-31")
SENADOR_LIST = ("https://legis.senado.leg.br/dadosabertos/senador/{0}/discursos.json"
                "?dataInicio={1}&dataFim={2}")
SENADO_LEGISLATURA = "https://legis.senado.leg.br/dadosabertos/senador/lista/legislatura/{0}.json"
SENADOR_WINDOW_DAYS = 366


def legislatures(since, until):
    """The Senate legislatures that sat between two ISO dates (54: 2011-2015)."""
    def leg(iso):
        y, m = int(iso[:4]), int(iso[5:7])
        if m < 2:
            y -= 1
        return 54 + (y - 2011) // 4
    return list(range(leg(since), leg(until) + 1))


def _codes(obj, out):
    """Every CodigoParlamentar in a JSON tree, in order."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == "CodigoParlamentar" and str(v or "").strip():
                code = str(v).strip()
                if code not in out:
                    out.append(code)
            else:
                _codes(v, out)
    elif isinstance(obj, list):
        for v in obj:
            _codes(v, out)
    return out


def listed_senador_speeches(obj):
    """The same dicts as listed_senado_speeches, from one senator's
    DiscursosParlamentar JSON; Senate (SF) speeches only, keyed by date."""
    par = ((obj or {}).get("DiscursosParlamentar") or {}).get("Parlamentar") or {}
    ident = par.get("IdentificacaoParlamentar") or {}
    code = str(ident.get("CodigoParlamentar") or "").strip() or None
    nome = (ident.get("NomeParlamentar") or "").strip()
    out = []
    for p in _many((par.get("Pronunciamentos") or {}).get("Pronunciamento")):
        if (p.get("SiglaCasaPronunciamento") or "SF").strip() != "SF":
            continue
        pid = str(p.get("CodigoPronunciamento") or "").strip()
        if not pid:
            continue
        uso = p.get("TipoUsoPalavra") or {}
        data = (p.get("DataPronunciamento") or "")[:10] or None
        out.append({
            "sessao": "d{0}".format(data or pid), "sessao_desc": "Sessão de {0}".format(data),
            "data": data, "id": pid,
            "fase": (uso.get("Descricao") or uso.get("Sigla") or "").strip(),
            "nome": nome, "tipo": "Senador", "codigo": code,
            "partido": (p.get("SiglaPartidoParlamentarNaData") or "").strip() or None,
            "uf": (p.get("UfParlamentarNaData") or "").strip() or None,
            "indexacao": (p.get("Indexacao") or "").strip(),
            "sumario": (p.get("TextoResumo") or "").strip(),
            "text_url": SENADO_TEXT.format(pid)})
    return out


def senador_speeches(run, since, until):
    """(listed, failed) for since..until from each senator's own list."""
    codes, failed = [], 0
    for n in legislatures(since, until):
        try:
            _codes(run.client.get_json(SENADO_LEGISLATURA.format(n), FEED,
                                       "senado-legislatura-{0}".format(n), timeout=120), codes)
        except (FetchError, ValueError) as exc:
            failed += 1
            run.gap("Senate legislature {0} list unreadable: {1}".format(n, str(exc)[:100]))
    listed = []
    for code in codes:
        if run.out_of_time("Senate speech lists by senator", len(listed)):
            break
        for start, end in windows(since, until, SENADOR_WINDOW_DAYS):
            try:
                obj = run.client.get_json(SENADOR_LIST.format(code, _ymd(start), _ymd(end)),
                                          FEED, "senador-{0}-discursos-{1}-{2}".format(
                                              code, start, end), timeout=120)
                listed += listed_senador_speeches(obj)
            except (FetchError, ValueError) as exc:
                failed += 1
                run.gap("Senate speeches of senator {0}, {1} to {2}, unreadable: {3}".format(
                    code, start, end, str(exc)[:80]))
    return listed, failed


def senado_speeches(run):
    until = getattr(run, "until", None) or run.today
    listed, failed = [], 0
    if run.out_of_time("Senate speech lists", 0):
        return
    lo, hi = max(run.since, SENADO_BY_SENATOR[0]), min(until, SENADO_BY_SENATOR[1])
    if lo <= hi:
        got, bad = senador_speeches(run, lo, hi)
        listed += got
        failed += bad
    for start, end in windows(run.since, until, SENADO_WINDOW_DAYS):
        if SENADO_BY_SENATOR[0] <= start and end <= SENADO_BY_SENATOR[1]:
            continue                    # the plenary list is empty there
        if run.out_of_time("Senate speech lists", len(listed)):
            break
        try:
            obj = run.client.get_json(SENADO_LIST.format(_ymd(start), _ymd(end)), FEED,
                                      "senado-discursos-{0}-{1}".format(start, end), timeout=120)
            listed += listed_senado_speeches(obj)
        except (FetchError, ValueError) as exc:
            failed += 1
            run.gap("Senate speech list {0} to {1} unreadable: {2}".format(start, end,
                                                                         str(exc)[:100]))
    if failed and not listed:
        return
    seen = set()
    listed = [sp for sp in listed if not (sp["id"] in seen or seen.add(sp["id"]))]
    known = set()
    try:
        known = {r[0] for r in run.conn.execute(
            "SELECT member_key FROM br_members WHERE chamber = 'senado'")}
    except Exception:                               # noqa: BLE001
        pass
    sessions = {}
    for sp in listed:
        sessions.setdefault((sp["sessao"], sp["data"]), {"n": 0, "pre": 0, "matched": 0,
                                                         "chars": 0, "done": 0})["n"] += 1
    fetched, empty = 0, []
    for sp in listed:
        sess = sessions[(sp["sessao"], sp["data"])]
        if not cs.classify_question(run.taxes, sp["sumario"], sp["indexacao"]):
            sess["done"] += 1
            continue
        sess["pre"] += 1
        sid = "sf-{0}".format(sp["id"])
        if already_read(run.conn, sid):
            sess["done"] += 1
            continue
        if run.out_of_time("Senate speeches", fetched):
            break
        url = https_url(sp["text_url"])
        try:
            page = run.client.get_text(url, FEED, "senado-texto-{0}".format(sp["id"]))
        except FetchError as exc:
            run.gap("Senate speech {0} unreadable: {1}".format(sp["id"], str(exc)[:80]))
            continue
        fetched += 1
        sess["done"] += 1
        words = speech_words(page)
        sess["chars"] += len(words)
        debate = "{0}, {1}".format(sp["sessao_desc"] or "Sessão", sp["fase"]).strip(", ")
        title = cs.classify_title(run.taxes, debate)
        m = cs.classify_speech(run.taxes, words, title)
        hit = 0
        if m:
            hit = 1
            sess["matched"] += 1
            key = "senado-{0}".format(sp["codigo"]) if sp["codigo"] else None
            if key and known and key not in known:
                key = None
            run.speech({"speech_id": sid, "doc_id": "senado-sessao-{0}".format(sp["sessao"]),
                        "date": sp["data"], "chamber": "Senado Federal",
                        "debate_id": cs.short_id("sf", sp["sessao"]), "debate": debate,
                        "speaker": sp["nome"], "party": sp["partido"],
                        "role": "member" if key else "not a senator on the roster",
                        "person_id": key, "text": words,
                        "url": "https://www25.senado.leg.br/web/atividade/pronunciamentos/-/p/"
                               "pronunciamento/{0}".format(sp["id"]),
                        "title_areas": title.areas}, m)
        if not words:
            empty.append(url)
        mark_speech(run, sid, sp["data"], hit, words)
    note_empty(run, "Senate", empty)
    for (sessao, data), s in sorted(sessions.items(), key=lambda x: (x[0][1] or "", x[0][0])):
        run.read("senado-sessao-{0}".format(sessao), "speeches", data,
                 "{0} pre-filtered on the summary".format(s["pre"]), s["n"], s["matched"],
                 s["chars"], "read" if s["done"] >= s["n"] else "partial")
    run.log("  [senado discursos] {0} plenary speech(es) since {1} in {2} session(s); {3} on our "
            "ground by the Senate's summary, read whole; {4} on our ground in their own words"
            .format(len(listed), run.since, len(sessions),
                    sum(s["pre"] for s in sessions.values()),
                    sum(s["matched"] for s in sessions.values())))


def https_url(url):
    return "https://" + url[len("http://"):] if url.startswith("http://") else url


if __name__ == "__main__":
    sys.exit(cs.main(CC, {"questions": questions, "speeches": speeches}, doc=__doc__))
