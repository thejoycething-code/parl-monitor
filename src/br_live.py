"""Brazil's same-day debate read: the Senate's shorthand notes (29 October 2026).

The Câmara's speeches (tools/br_chamber.py) come from its summaries, which
follow the sitting by days, so Brazil had no same-day source
(src/country_live.NOT_QUALIFYING, 23 October 2026). The SENATE publishes its
notas taquigráficas through its documented open-data API
(legis.senado.leg.br/dadosabertos, in src/robots_guard.DOCUMENTED_APIS):

    /plenario/agenda/dia/{YYYYMMDD}.json      the day's plenary sittings
    /taquigrafia/notas/sessao/{idSessao}      a sitting's notes
    /comissao/agenda/{YYYYMMDD}               the day's committee meetings
    /taquigrafia/notas/reuniao/{idReuniao}    a meeting's notes

A sitting's notes come in "quartos", the shorthand service's 4-minute takes,
each with its start and end time (dataInicio, dataFim), a sequence number,
a stage ("etapa"), its text, and the speakers in it (itens: name, bloc,
party, state). This module is the adapter for src/country_live.py, like
src/ie_live.py and src/ca_live.py: it reads ONE day and hands each passage
on our ground to the live read's Capture run (run.speech). Nothing is
stored.

A PASSAGE is one speaker's turn: from the label "O SR. NAME (Bloco .../PARTY
- UF. Para discursar.) –" to the next label, across quartos when a turn runs
on. Its time is the start of the quarto its label is in. The chair (O SR.
PRESIDENTE) is never kept, nor the stage notes ("(Pausa.)", "(Soa a
campainha.)"), as in the Câmara's speeches. Each passage is classified on
its own words exactly as a Brazilian speech is (chamber_store.classify_speech
with the sitting as the title, Brazil's taxonomies), so the feed and the
speeches step can never disagree about what is on our ground.

THE STAGE ("etapa"). The Senate's API documents no codes. Every quarto of
the 7 October and 28 October 2026 sittings, read on 29 October, carried
etapa 3 (and codStatusGrupoItem 3): the finished notes' stage. A passage any
of whose quartos carries another etapa is said plainly to be NOT YET REVISED
(its words may still change); etapa 3 is printed as such, never as "revised
by the speaker", which the API does not say.

HOW SOON. Not yet measured: the Senate did not sit on 29 October 2026, the
day this was built, and the 28 October sitting (16:24 to 18:52 Brasília)
was complete with 37 quartos by the next afternoon. The read is safe at any
time: a sitting or meeting whose notes are not out answers 404 or an empty
list, which is "nothing published yet" (logged, not a gap), and a sitting
read mid-flight gives the quartos out so far; a re-run reads the day again.
The delay is to be measured at the next sitting (QUALIFYING['br']).

RELATION TO THE SPEECHES STEP. tools/br_chamber.py stores only the Câmara's
speeches (ids '<sessao>#<quarto>-<insercao>' from the Câmara's own service);
no step stores the Senate's. These passages are read into the live read's
throwaway store only (ids 'sf-<sessao>#<quarto codigo>-<n>', or
'sf-reuniao-<id>#...'), so nothing is stored twice.

COMMITTEES. The meeting notes endpoint is read with the same parser. Its
reply shape is unverified: no Senate committee met between the election
recess and 29 October 2026. A reply without quartos is logged as "no notes"
(not a gap); cancelled and secret meetings are skipped.

Pacing: at least 2.5 s between requests to legis.senado.leg.br (configure()).
"""

from __future__ import annotations

import re
import unicodedata

from src import chamber_store as cs
from src.http import FetchError

CC = "br"
FEED = "br-live"
HOST = "legis.senado.leg.br"
MIN_INTERVAL_S = 2.5
API = "https://legis.senado.leg.br/dadosabertos"
PLENARY_DAY = API + "/plenario/agenda/dia/{0}.json"
PLENARY_NOTES = API + "/taquigrafia/notas/sessao/{0}"
COMMITTEE_DAY = API + "/comissao/agenda/{0}"
COMMITTEE_NOTES = API + "/taquigrafia/notas/reuniao/{0}"
CHAMBER = "Senado"            # src/country5ca.SPECS['br'].chambers['senado']
SETTLED_ETAPA = "3"
MAX_MEETINGS = 25

_LABEL = re.compile(r"(?:\bO SR\.|\bA SRA\.)\s+([^()\n]{2,80}?)\s*\(([^()]*)\)\s*[-–—]\s*")
_STAGE = re.compile(r"\((?:Palmas|Pausa|Manifestação|Manifestações|Risos|Apupos|Vaias|"
                    r"Não identificad|Intervenção|Intervenções|Tumulto|Soa a campainha|"
                    r"Procede-se|Fora do microfone)[^()]*\)")
_AFFIL = re.compile(r"^(?:(?P<bloc>.+?)/)?(?P<party>[A-ZÀ-Ú][A-Za-zÀ-ú0-9 ]{0,24}?)\s*-\s*"
                    r"(?P<uf>[A-Z]{2})$")
CHAIR = {"PRESIDENTE", "PRESIDENTA"}


def configure(client):
    """At least 2.5 s between requests to the Senate (src/country_live.read_day)."""
    pace = getattr(client, "set_host_throttle", None)
    if pace:
        pace(HOST, MIN_INTERVAL_S)


def _fold(text):
    t = unicodedata.normalize("NFKD", text or "")
    return " ".join("".join(c for c in t if not unicodedata.combining(c)).lower().split())


def _list(x):
    if x is None:
        return []
    return x if isinstance(x, list) else [x]


def affiliation(paren):
    """(bloc, party, uf, remarks) from the label's parentheses, e.g.
    'Bloco Parlamentar Pelo Brasil/PT - RS. Para discursar.'."""
    parts = [p.strip() for p in re.split(r"\.\s+|\.$", paren or "") if p.strip()]
    for i, p in enumerate(parts):
        m = _AFFIL.match(p)
        if m:
            rest = parts[:i] + parts[i + 1:]
            return (m.group("bloc"), m.group("party").strip(), m.group("uf"), rest)
    return None, None, None, parts


def stage_note(etapas):
    """The plain words for a passage's stage."""
    other = sorted(e for e in etapas if e != SETTLED_ETAPA)
    if not etapas:
        return "stage not given"
    if other:
        return "NOT YET REVISED (etapa {0}): the words may still change".format(", ".join(other))
    return "etapa {0}, the stage of finished notes".format(SETTLED_ETAPA)


def notes_of(reply):
    """The notasTaquigraficas dict of a reply, or None."""
    if not isinstance(reply, dict):
        return None
    n = reply.get("notasTaquigraficas", reply)
    return n if isinstance(n, dict) and "quartos" in n else None


def passages(notes):
    """[{speaker, bloc, party, uf, remarks, chair, time, quarto, n, etapas, text,
    orador}] in order, one per speaker's turn."""
    quartos = sorted(_list(notes.get("quartos")),
                     key=lambda q: int(q.get("sequencia") or 0) if str(
                         q.get("sequencia") or "0").isdigit() else 0)
    out, cur = [], None
    for q in quartos:
        text = q.get("texto") or ""
        etapa = str(q.get("etapa") or "").strip()
        oradores = {}
        for it in _list(q.get("itens")):
            o = it.get("orador") if isinstance(it, dict) else None
            if isinstance(o, dict) and o.get("nome"):
                oradores[_fold(o["nome"])] = o
        labels = list(_LABEL.finditer(text))
        head = text[:labels[0].start()] if labels else text
        if cur is not None and head.strip():
            cur["text"].append(head)
            if etapa:
                cur["etapas"].add(etapa)
        for i, m in enumerate(labels):
            end = labels[i + 1].start() if i + 1 < len(labels) else len(text)
            name = " ".join(m.group(1).split())
            paren = " ".join(m.group(2).split())
            chair = name.upper() in CHAIR
            bloc, party, uf, remarks = affiliation(paren)
            if chair:                           # 'PRESIDENTE (Davi Alcolumbre. Bloco ...)'
                name = paren.split(".")[0].strip()
                remarks = remarks[1:]
            cur = {"speaker": name, "bloc": bloc, "party": party, "uf": uf,
                   "remarks": remarks, "chair": chair,
                   "time": (q.get("dataInicio") or "")[11:16] or None,
                   "quarto": str(q.get("codigo") or q.get("sequencia") or ""), "n": i,
                   "etapas": {etapa} if etapa else set(), "text": [text[m.end():end]],
                   "orador": oradores.get(_fold(name))}
            out.append(cur)
    for p in out:
        words = _STAGE.sub(" ", "\n".join(p["text"]))
        p["text"] = "\n".join(" ".join(ln.split()) for ln in words.split("\n") if ln.strip())
    return out


def senators(conn):
    """({member_key}, {(folded name, UF): member_key}) of the Senate."""
    keys, by_name = set(), {}
    try:
        rows = conn.execute("SELECT member_key, name, uf FROM br_members WHERE chamber = 'senado'"
                            ).fetchall()
    except Exception:                               # noqa: BLE001
        return keys, by_name
    for key, name, uf in rows:
        keys.add(key)
        k = (_fold(name), uf)
        by_name[k] = None if k in by_name else key
    return keys, by_name


def _person(p, members):
    keys, by_name = members
    o = p.get("orador") or {}
    code = o.get("codigoOriginal")
    if code and "senado-{0}".format(code) in keys:
        return "senado-{0}".format(code)
    return by_name.get((_fold(o.get("nome") or p["speaker"]), o.get("siglaUF") or p["uf"]))


def from_notes(run, notes, date, doc_id, debate_id, debate, url, members):
    """Hand each passage on our ground to run.speech; (passages, on our ground, chars)."""
    title = cs.classify_title(run.taxes, debate)
    n = matched = chars = 0
    for p in passages(notes):
        if p["chair"] or not p["text"]:
            continue
        n += 1
        chars += len(p["text"])
        m = cs.classify_speech(run.taxes, p["text"], title)
        if not m:
            continue
        matched += 1
        o = p.get("orador") or {}
        party = o.get("siglaPartido") or p["party"]
        uf = o.get("siglaUF") or p["uf"]
        bloc = o.get("nomeBloco") or p["bloc"]
        stage = stage_note(p["etapas"])
        key = _person(p, members)
        when = p["time"] or "--:--"
        excerpt = "[{0}, {1}] {2}".format(when, stage, m.excerpt or "")
        run.speech({"speech_id": "{0}#{1}-{2}".format(doc_id, p["quarto"], p["n"]),
                    "doc_id": doc_id, "date": date, "chamber": CHAMBER,
                    "debate_id": debate_id, "debate": debate,
                    "speaker": (o.get("nome") or p["speaker"]).strip(),
                    "party": party, "uf": uf, "bloc": bloc, "time": p["time"],
                    "etapa": ",".join(sorted(p["etapas"])) or None, "stage": stage,
                    "revised": None if not p["etapas"] else not (p["etapas"] - {SETTLED_ETAPA}),
                    "remarks": p["remarks"],
                    "role": "member" if key else "not a senator on the roster",
                    "person_id": key, "text": p["text"], "url": url,
                    "title_areas": title.areas},
                   cs.Match(m.areas, m.terms, m.tier, excerpt))
    return n, matched, chars


def _get(run, url, slug, what):
    """The reply, or None when nothing is published yet (404) or on a gap."""
    try:
        return run.client.get_json(url, FEED, slug)
    except FetchError as exc:
        if "404" in str(exc):
            run.log("  [senado] {0}: no notes published yet".format(what))
        else:
            run.gap("{0} unreadable: {1}".format(what, str(exc)[:120]))
    except ValueError as exc:
        run.gap("{0}: not JSON: {1}".format(what, str(exc)[:80]))
    return None


def sittings(reply):
    """[(codigo, label)] of the day's Senate (SF) plenary sittings."""
    s = ((reply or {}).get("AgendaPlenario") or {}).get("Sessoes") or {}
    out = []
    for x in _list(s.get("Sessao") if isinstance(s, dict) else s):
        if not isinstance(x, dict) or (x.get("Casa") or "SF") != "SF" or not x.get("CodigoSessao"):
            continue
        if re.search(r"(?i)cancelad|não realizad", x.get("SituacaoSessao") or ""):
            continue
        num = re.sub(r"(?i)\s*sess[aã]o\s*$", "", (x.get("NumeroSessao") or "").strip())
        label = "{0} {1}".format(num, (x.get("TipoSessao") or "").strip().lower()).strip()
        out.append((str(x["CodigoSessao"]), label or "sessão"))
    return out


def meetings(reply):
    """[(codigo, label)] of the day's committee meetings held or under way:
    cancelled, not held and secret ones are left out."""
    r = (((reply or {}).get("AgendaReuniao") or {}).get("reunioes") or {})
    out = []
    for x in _list(r.get("reuniao") if isinstance(r, dict) else r):
        if not isinstance(x, dict) or not x.get("codigo"):
            continue
        if str(x.get("secreta")).lower() == "true":
            continue
        if re.search(r"(?i)cancelad|não realizad", " ".join(
                str(x.get(k) or "") for k in ("situacao", "status", "descricaoDeNaoRealizacao"))):
            continue
        col = x.get("colegiadoCriador") or {}
        out.append((str(x["codigo"]), "{0}: {1}".format(col.get("sigla") or "Comissão",
                                                        x.get("titulo") or x.get("descricao")
                                                        or "reunião")))
    return out


def speeches(run):
    """The Senate's shorthand notes for run.today, to run.speech()."""
    date = run.today
    ymd = date.replace("-", "")
    members = senators(run.conn)
    reads = []
    day = _get(run, PLENARY_DAY.format(ymd), "senado-agenda-" + date,
               "the Senate's plenary agenda for " + date)
    for codigo, label in sittings(day) if day is not None else []:
        reads.append(("sf-{0}".format(codigo), PLENARY_NOTES.format(codigo),
                      "Plenário do Senado, {0} ({1})".format(label, date),
                      "senado-notas-" + codigo))
    com = _get(run, COMMITTEE_DAY.format(ymd), "senado-comissoes-" + date,
               "the Senate's committee agenda for " + date)
    for codigo, label in (meetings(com) if com is not None else [])[:MAX_MEETINGS]:
        reads.append(("sf-reuniao-{0}".format(codigo), COMMITTEE_NOTES.format(codigo),
                      "{0} ({1})".format(label, date), "senado-reuniao-" + codigo))
    if not reads:
        run.log("  [senado] no plenary sitting or committee meeting listed for {0}".format(date))
        return
    done = 0
    for doc_id, url, debate, slug in reads:
        if run.out_of_time("senado notes", done):
            break
        reply = _get(run, url, slug, debate)
        done += 1
        if reply is None:
            continue
        notes = notes_of(reply)
        if notes is None or not _list(notes.get("quartos")):
            run.log("  [senado] {0}: no notes yet".format(debate))
            continue
        n, matched, chars = from_notes(run, notes, date, doc_id, doc_id, debate, url, members)
        stages = {str(q.get("etapa") or "") for q in _list(notes.get("quartos"))}
        run.read(doc_id, "speeches", date, "shorthand notes, etapa {0}".format(
            ",".join(sorted(s for s in stages if s)) or "?"), n, matched, chars)
        run.log("  [senado] {0}: {1} quarto(s), {2} passage(s), {3} on our ground".format(
            debate, len(_list(notes.get("quartos"))), n, matched))
