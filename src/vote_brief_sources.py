"""The daily vote briefs' direct readers: the last few days of votes, read
from sources that publish them the same day cheaply and openly, into a
THROWAWAY store (src/country_vote_brief.py, "two ways in").

One reader per country, each a thin layer over the country's own collector
(tools/<cc>_rollcalls.py): the collector's parsers, classifiers and storing
functions write the recent votes, the bills they are on and the positions
on our ground into a scratch sqlite file that holds nothing else, so the
edition adapter reads it exactly as it reads the store, and the brief keys
each vote exactly as the weekly run will. Nothing here writes the store,
and the scratch file is deleted after the run (tools/country_vote_briefs.py
--daily).

Each reader has two halves:

  collect(conn, client, since, today, log) -> votes stored. The votes on or
      after `since` and everything needed to classify them. Large parent
      lists the weekly collector already archives (the Sejm's print and
      process lists) are fetched with archive=False, as tools/ie_division_brief.py
      does for the Oireachtas bill list; the vote payloads are archived.
  positions(conn, client, today, log, keys) -> votes completed. Member
      positions for the votes the brief would send (`keys`: their division
      keys, from the brief's own candidates) that have none yet; without
      `keys`, for every vote on our ground or watched. Nothing is fetched
      for any other vote.

Measured costs per run on a sitting day (9-10 October 2026 shapes):

  nl  1 request (decisions with zaak, dossier and every position, $expand)
  pl  2 + 1 per sitting in the window + 1 per vote on our ground; the
      prints' processes from data/vote-briefs/pl-parents.json, which the
      weekly writes from the store; nothing beyond the 2 when no sitting
  ch  1 session list + 1 vote list per current session + business batches
      (40 a request, DE and FR) + 1 per vote on our ground; the Ständerat
      publishes only per session, so its votes come with the weekly
  br  Senado: 1 request (positions included); Câmara: the API's vote list
      (100 a page) + 1 detail per nominal vote + 1 per bill named + 1 per
      vote on our ground. The Câmara's bulk year files (8 MB) stay the
      weekly's.
  it  Senate: 2 SPARQL queries + 1 for the bills voted + 1 per vote on our
      ground; Camera: 1 Openpolis page + 1 per vote on our ground (its
      positions read 'SEC' until the Camera's record arrives: held).

  ca  House of Commons (16 October 2026): 1 request (the session's division
      list, every division with its result and tallies) + 1 per division
      the brief would send (each member's position and caucus). The Senate
      publishes its votes on web pages read by the weekly: its votes come
      with the Canada weekly (Tuesdays).

France's open data is one 27 MB nightly zip (docs/france-scope.md), and
reading only its newest members by HTTP range was tried on 10 October 2026
and refused (its CDN answered two successive range requests from two
different builds of the file, 26,987,736 and 26,960,828 bytes), so until
21 October French votes were briefed only after the Saturday collection.

ADDED ON BRANCH day-sweep-more (21 October 2026, parity package 4: the
countries briefed only after their weekly), measured from the laptop:

  fr  the Assemblée's own scrutin pages, not the zip: the list, newest
      first, 100 a page (756 KB; 100 scrutins were the three PLFSS sitting
      days to 20 October), each classified on its title and joined to its
      dossier by the text's name against data/vote-briefs/fr-parents.json
      (the weekly writes it); then the scrutin's own page (172 KB, every
      deputy by group and position, PA ids as the zip's acteurRef) for the
      votes the brief would send, at most FR_POSITIONS a run. robots.txt asks
      30 s between requests: 1 list page and nothing else on a quiet day
      (33 s); 29 scrutins in the window to 21 October, none tier 1.
  hu  the W-API (token on the Mini alone): the paper list, szavazasok day by
      day over the window (3-4 requests), the member list and szavazas for
      each open vote on our ground. Not run from the laptop (no token): built
      on the fixtures in tests/fixtures/hu/wapi.
  hr  the current session's agenda page (181 KB, 8 s), the sessions from
      data/vote-briefs/hr-parents.json (the 1.3 MB index, 38 s, only
      without it), then the vote record and item page for each voted item
      on our ground the weekly does not hold yet (1 on 21 October).
  be  the plenary listing, the two member lists and the newest two plenary
      records (Crawl-delay 5 s): about 30 s; sittings 144 and 145 (13 and 15
      October) on 21 October.
  ar  the Senate's actas listing for the year (one POST), and for each acta
      in the window its detail page and the expedientes it names, all on
      www.senado.gob.ar (never hcdn, AR4); no acta since 18 October on 21
      October (43 in the 40 days before, 4 minutes).
  at  the Termine of the window (one POST), each plenary Tagesordnung, and
      the history page of each item on our ground they take (Klub votes):
      5-9 s; the Bundesrat's 8 October vote on XXVIII/I/590 found that way.

ADDED ON BRANCH eu-vote-briefs (22 October 2026, parity package 11):

  eu  the European Parliament's plenary roll calls (the Open Data API): the
      year's meetings (one 576 KB call; nothing more on a day with no sitting
      in the window), each sitting's vote results (one call, 62-164 KB) and
      one decision call per vote under a tier-1 or watched item (at most
      EU_EVENTS a run, none already briefed). Measured from the laptop: 46 s
      for 19-22 October 2026 (three sittings, 21 voted items, none on our
      ground); a replay of 16-17 September 2026 read 2 decisions and 1,113
      positions and briefed the Hong Kong resolution, in 59 s.

NOT DAILY: Portugal. Its only same-day record of plenary votes is a PDF per
sitting ("Resultado de Votações", a grid of X marks per group that only a
layout-aware extraction reads), and its votes carry no identifier the
weekly's open-data record (Iniciativas<LEG>_json.txt, 97 MB) uses: a daily
brief could not be keyed as the weekly keys it, so the two would brief the
same vote twice. Portugal stays briefed after its weekly. Slovakia (nrsr.sk
behind a bot check) and Mexico (hosts refuse UK connections) are not read.
"""

from __future__ import annotations

import json
import os
import re
import sys
import sqlite3
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, "tools")
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

from src.http import FetchError  # noqa: E402

DAILY = ("nl", "pl", "ch", "br", "it", "de", "ca", "hu", "fr", "hr", "be", "ar", "at", "eu", "sk")


def _ground(areas_json, *watched):
    """On our ground: a shown area, or watched."""
    try:
        areas = json.loads(areas_json or "[]")
    except (TypeError, ValueError):
        areas = []
    return any(a != 11 for a in areas) or any(watched)


def _wanted(keys, key, areas_json, *watched):
    """Fetch positions for this vote? Only for the votes the brief would send
    (`keys`, from src/country_vote_brief.candidates); without them, for every
    vote on our ground or watched."""
    if keys is not None:
        return key in keys
    return _ground(areas_json, *watched)



def _throttle(client, host, seconds):
    """The collector's per-host spacing on the daily client, where it has one."""
    setter = getattr(client, "set_host_throttle", None)
    if setter:
        setter(host, seconds)


class NoArchive:
    """A client whose get_json never archives: for the parent lists the weekly
    collector archives already."""

    def __init__(self, client):
        self.client = client

    def get_json(self, url, feed, slug, timeout=None, archive=True):
        return self.client.get_json(url, feed, slug, timeout=timeout, archive=False)

    def __getattr__(self, name):
        return getattr(self.client, name)


# --- the Netherlands ----------------------------------------------------------------

class NL:
    """One OData query brings each decision with its zaak, dossier and every
    position (tools/nl_rollcalls.pull_decisions). Positions arrive up to a
    day after the result; the brief holds such a vote (positions_pending)."""

    @staticmethod
    def collect(conn, client, since, today, log=print):
        import nl_rollcalls as nlr
        tax = nlr.load_taxonomy(log=lambda *_a: None)
        n = nlr.pull_decisions(conn, client, today, since, tax, log=log, max_pages=6)
        if n["gaps"] and not n["read"]:
            raise ValueError("the Open Data Portaal's decisions were not read")
        return n["stored"]

    @staticmethod
    def positions(conn, client, today, log=print, keys=None):
        return 0                      # they come with the decision, or not yet


# --- Poland -------------------------------------------------------------------------

class PL:
    """The Sejm API: the votings index says which sittings voted in the
    window; a sitting's vote list carries the headers; a vote's detail every
    deputy's position and club. A vote is classified by the prints it cites,
    resolved to their legislative process (tools/pl_rollcalls.store_division).

    The print-to-process map comes from the store, not the API: the term's
    print list is 1.8 MB, and on 10 October 2026 it and the single-print
    endpoint both timed out four times running while the vote endpoints
    answered at once. So each weekly run (tools/country_vote_briefs.py
    --country pl --send) writes data/vote-briefs/pl-parents.json: every
    process on our ground or watched, with its areas, terms and tier, and
    the prints that belong to it. A process opened since the last weekly is
    not in it; its votes are classified on their own words until then."""

    PARENTS = "pl-parents.json"

    @staticmethod
    def export(conn):
        """{processes: [...], prints: {print_key: process_key}} for the
        processes on our ground or watched, from the store."""
        wl = _watch("pl")
        procs = [dict(r) for r in conn.execute(
            "SELECT process_key, term, number, title, document_type, start_date, "
            "areas, matched_terms, tier FROM pl_processes")
            if _ground(r["areas"], r["process_key"] in wl)]
        keys = {p["process_key"] for p in procs}
        prints = {r[0]: r[1] for r in conn.execute(
            "SELECT print_key, process_key FROM pl_prints WHERE process_key IS NOT NULL")
            if r[1] in keys}
        return {"processes": procs, "prints": prints}

    @staticmethod
    def seed(conn, parents, today):
        for p in parents.get("processes") or []:
            conn.execute(
                "INSERT OR REPLACE INTO pl_processes (process_key, term, number, title, "
                "document_type, start_date, areas, matched_terms, tier, first_seen, "
                "last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (p["process_key"], p["term"], p["number"], p.get("title"),
                 p.get("document_type"), p.get("start_date"), p.get("areas"),
                 p.get("matched_terms"), p.get("tier"), today, today))
        for print_key, process_key in (parents.get("prints") or {}).items():
            term, _, number = print_key.partition("/")
            conn.execute("INSERT OR REPLACE INTO pl_prints (print_key, term, number, process_key, "
                         "first_seen, last_seen) VALUES (?,?,?,?,?,?)",
                         (print_key, int(term), number, process_key, today, today))

    @staticmethod
    def collect(conn, client, since, today, log=print, parents_dir=None):
        import pl_rollcalls as plr
        parents = load_parents("pl", parents_dir)
        terms = [p["term"] for p in (parents or {}).get("processes") or [] if p.get("term")]
        if terms:
            term = max(int(t) for t in terms)          # one request fewer
        else:
            term, _ = plr.current_term(client.get_json(plr.TERMS, plr.FEED, "brief-terms",
                                                       archive=False))
        if term is None:
            raise ValueError("no current term in the Sejm's term list")
        index = client.get_json(plr.VOTE_INDEX.format(term), plr.FEED,
                                "brief-votings-{0}".format(term))
        sittings = sorted({d["proceeding"] for d in index or []
                           if (d.get("date") or "")[:10] >= since and int(d.get("votingsNum") or 0)})
        if not sittings:
            log("pl: no Sejm votes since {0}".format(since))
            return 0
        if parents is None:
            log("  pl: no {0} yet (the weekly writes it); votes classified on their own words".format(
                PL.PARENTS))
        else:
            PL.seed(conn, parents, today)
        tax = plr.load_taxonomy()
        n = 0
        for s in sittings:
            got = client.get_json(plr.SITTING.format(term, s), plr.FEED,
                                  "brief-sitting-{0}-{1}".format(term, s))
            for v in got or []:
                if (v.get("date") or "")[:10] >= since:
                    plr.store_division(conn, v, term, tax, today)
                    n += 1
        conn.commit()
        log("pl: {0} Sejm vote(s) since {1} at sitting(s) {2}".format(
            n, since, ", ".join(str(s) for s in sittings)))
        return n

    @staticmethod
    def positions(conn, client, today, log=print, keys=None):
        import pl_rollcalls as plr
        todo = [r for r in conn.execute(
            "SELECT division_key, term, sitting, number, areas, process_keys FROM pl_divisions "
            "WHERE positions IS NULL").fetchall()
            if _wanted(keys, r[0], r[4], *(k in _watch("pl") for k in json.loads(r[5] or "[]")))]
        if not todo:
            return 0
        plr.pull_members(conn, client, todo[0][1], today, log=log)
        done = 0
        for key, term, sitting, number, _a, _p in todo:
            v = client.get_json(plr.VOTE.format(term, sitting, number), plr.FEED,
                                "vote-{0}-{1}-{2}".format(term, sitting, number))
            if v.get("votes"):
                plr.store_positions(conn, key, v, term)
                done += 1
        conn.commit()
        return done


# --- Switzerland ---------------------------------------------------------------------

class CH:
    """The Parliament's OData service: the Nationalrat's votes of the current
    session, the businesses they are on (German and French, for the
    classification), and each vote's Voting rows on our ground."""

    @staticmethod
    def collect(conn, client, since, today, log=print):
        import ch_rollcalls as chr_
        sessions = chr_.pull_sessions(conn, client, today)
        live = [s for s in sessions if s["start"] and s["start"] <= today
                and (s["end"] or today) >= since]
        if not live:
            log("ch: no session since {0}".format(since))
            return 0
        tax = chr_.Taxonomies()
        for s in live:
            chr_.pull_nr_session(conn, client, tax, s["id"], today, log=log)
        conn.execute("DELETE FROM ch_votes WHERE division_key IN (SELECT division_key FROM "
                     "ch_divisions WHERE date < ?)", (since,))
        conn.execute("DELETE FROM ch_divisions WHERE date < ? OR date IS NULL", (since,))
        ids = [b for (b,) in conn.execute(
            "SELECT DISTINCT business_id FROM ch_divisions WHERE business_id IS NOT NULL")]
        chr_.refetch_businesses(conn, client, tax, today, ids, log=log)
        chr_.derive_division_areas(conn, tax)
        (n,) = conn.execute("SELECT COUNT(*) FROM ch_divisions").fetchone()
        log("ch: {0} Nationalrat vote(s) since {1}".format(n, since))
        return n

    @staticmethod
    def positions(conn, client, today, log=print, keys=None):
        import ch_rollcalls as chr_
        from src import ch_store
        wl = _watch("ch")
        done = 0
        for key, vote_id, areas, bid in conn.execute(
                "SELECT division_key, vote_id, areas, business_id FROM ch_divisions WHERE "
                "council='NR' AND COALESCE(positions, 0) = 0").fetchall():
            watched = bid is not None and (str(bid) in wl or
                                           ch_store.short_number(int(bid)) in wl)
            if not _wanted(keys, key, areas, watched):
                continue
            got = chr_.fetch_nr_positions(conn, client, vote_id, today)
            if got:
                chr_.store_positions(conn, key, got, tally=True)
                done += 1
        conn.commit()
        return done


# --- Brazil --------------------------------------------------------------------------

CAMARA_LIST = ("{0}/votacoes?dataInicio={1}&dataFim={2}&itens=100&ordem=ASC"
               "&ordenarPor=dataHoraRegistro")
_PLACAR = re.compile(r"Sim:\s*(\d+)\s*;\s*N[ãa]o:\s*(\d+)(?:\s*;\s*Absten[çc][ãa]o:\s*(\d+))?"
                     r"(?:\s*;\s*Total:\s*(\d+))?", re.I)
# The older wording: 'Resultado:  18 votos "Sim", 19 votos "Não".' (2334926-27).
_PLACAR_OLD = re.compile(r"(\d+)\s+votos?\s+\W?Sim\W?\s*,\s*(\d+)\s+votos?\s+\W?N[ãa]o", re.I)


def camara_nominal(rec):
    """A Câmara API vote list record -> a division dict when it was NOMINAL.
    The list carries no totals; a nominal vote's description ends with its
    count ('... Sim: 346; Não: 46; Abstenção: 3; Total: 395.', or in the
    older wording '18 votos "Sim", 19 votos "Não"'; measured on the nominal
    votes of 1-3 September 2026 and the bulk fixture), and a symbolic one
    has none. A nominal vote described some other way is the weekly's (the
    bulk year file's totals)."""
    desc = rec.get("descricao") or ""
    hit = _PLACAR.search(desc)
    if hit:
        yes, no = int(hit.group(1)), int(hit.group(2))
        total = int(hit.group(4)) if hit.group(4) else None
        other = (total - yes - no) if total is not None else int(hit.group(3) or 0)
    else:
        hit = _PLACAR_OLD.search(desc)
        if not hit:
            return None
        yes, no, other = int(hit.group(1)), int(hit.group(2)), 0
    approved = rec.get("aprovacao")
    return {"chamber": "camara", "source_id": rec["id"],
            "date": (rec.get("data") or "")[:10] or None,
            "organ": (rec.get("siglaOrgao") or "").strip() or None,
            "description": desc.strip() or None,
            "result": {1: "approved", 0: "rejected"}.get(approved if isinstance(approved, int)
                                                         else None),
            "yes": yes, "no": no, "other": max(other, 0), "secret": 0}


def camara_affected(detail):
    """The proposições a vote affected, from its detail, in the shape of
    tools/br_rollcalls.parse_camara_links (the bulk file's links)."""
    import br_rollcalls as brr
    out = []
    for p in ((detail or {}).get("dados") or {}).get("proposicoesAfetadas") or []:
        if not p.get("id"):
            continue
        b = {"camara_id": brr._int(p["id"]), "sigla": brr._clean(p.get("siglaTipo")),
             "numero": brr._int(p.get("numero")), "ano": brr._int(p.get("ano")),
             "ementa": brr._clean(p.get("ementa"))}
        b["bill_key"] = brr.bill_key(b["sigla"], b["numero"], b["ano"], b["camara_id"])
        if all(x["camara_id"] != b["camara_id"] for x in out):
            out.append(b)
    return out


class BR:
    """The Senado's vote API (one call, positions included) and the Câmara's
    API v2: its vote list, the detail of each nominal vote (the bills it
    affected), each bill's record (keywords) and the votes of those on our
    ground. Classification is tools/br_rollcalls.reclassify over the scratch
    store, the weekly's own."""

    @staticmethod
    def collect(conn, client, since, today, log=print):
        import br_rollcalls as brr
        n = 0
        rows = client.get_json("{0}/votacao?dataInicio={1}&dataFim={2}".format(
            brr.SENADO, since, today), brr.FEED, "brief-senado-votacao-{0}".format(since))
        for d in brr.parse_senado_votacoes(rows if isinstance(rows, list) else []):
            if d["bill"]:
                brr.store_bill(conn, d["bill"], today, log=log)
            dkey = brr.store_division(conn, d, today, bill=d["bill"],
                                      linked=[d["bill"]] if d["bill"] else [])
            brr.store_positions(conn, dkey, d["positions"], d["date"], "senado", today)
            n += 1
        url, page = CAMARA_LIST.format(brr.CAMARA_API, since, today), 0
        nominal = []
        while url and page < 20:
            got = client.get_json(url, brr.FEED, "brief-camara-votacoes-{0}-p{1}".format(since, page))
            nominal += [d for d in (camara_nominal(r) for r in got.get("dados") or []) if d]
            url = next((l.get("href") for l in got.get("links") or [] if l.get("rel") == "next"),
                       None)
            page += 1
        for d in nominal:
            detail = client.get_json("{0}/votacoes/{1}".format(brr.CAMARA_API, d["source_id"]),
                                     brr.FEED, "brief-camara-votacao-" + d["source_id"])
            linked = camara_affected(detail)
            for b in linked:
                brr.store_bill(conn, b, today, log=log)
            brr.store_division(conn, d, today, bill=brr.main_bill(linked), linked=linked)
            n += 1
        conn.commit()
        brr.pull_bill_details(conn, client, today, log=log)
        brr.reclassify(conn, tax=brr.load_taxonomy(), log=lambda *_a: None)
        log("br: {0} nominal vote(s) since {1} ({2} in the Câmara)".format(n, since, len(nominal)))
        return n

    @staticmethod
    def positions(conn, client, today, log=print, keys=None):
        import br_rollcalls as brr
        wl, want = _watch("br"), keys
        done = 0
        for dkey, sid, date, areas, bkey, linked in conn.execute(
                "SELECT division_key, source_id, date, areas, bill_key, linked_bills FROM "
                "br_divisions WHERE chamber='camara' AND COALESCE(positions_fetched, 0)=0").fetchall():
            bills = [bkey] + json.loads(linked or "[]")
            if not _wanted(want, dkey, areas, *(k in wl for k in bills if k)):
                continue
            raw = client.get_json("{0}/votacoes/{1}/votos".format(brr.CAMARA_API, sid), brr.FEED,
                                  "camara-votos-" + sid, archive=False)
            got = brr.parse_camara_votos(raw)
            if got:
                brr.store_positions(conn, dkey, got, date, "camara", today)
                try:
                    orient = client.get_json("{0}/votacoes/{1}/orientacoes".format(
                        brr.CAMARA_API, sid), brr.FEED, "brief-camara-orientacoes-" + sid)
                    brr.store_orientations(conn, dkey, [
                        (r.get("siglaBancada") or r.get("siglaPartidoBloco"),
                         r.get("orientacaoVoto")) for r in orient.get("dados") or []
                        if (r.get("siglaBancada") or r.get("siglaPartidoBloco"))
                        and r.get("orientacaoVoto")])
                except (FetchError, ValueError):
                    pass              # the orientations are a line, not the brief
                done += 1
        conn.commit()
        return done


# --- Italy ---------------------------------------------------------------------------

def q_bills_by_fase(leg, fases):
    import it_rollcalls as itr
    inlist = ", ".join('"{0}"'.format(f.replace('"', "")) for f in fases)
    return itr.PREFIXES + """SELECT ?d ?fase ?iddl ?titolo ?breve ?natura ?iniz ?pres ?stato ?statodata ?nlegge ?dlegge WHERE {{
 ?d a osr:Ddl ; osr:legislatura {0} ; osr:fase ?fase ; osr:titolo ?titolo .
 OPTIONAL {{ ?d osr:idDdl ?iddl }} OPTIONAL {{ ?d osr:titoloBreve ?breve }}
 OPTIONAL {{ ?d osr:natura ?natura }} OPTIONAL {{ ?d osr:descrIniziativa ?iniz }}
 OPTIONAL {{ ?d osr:dataPresentazione ?pres }} OPTIONAL {{ ?d osr:statoDdl ?stato }}
 OPTIONAL {{ ?d osr:dataStatoDdl ?statodata }} OPTIONAL {{ ?d osr:numeroLegge ?nlegge }}
 OPTIONAL {{ ?d osr:dataLegge ?dlegge }}
 FILTER(STR(?fase) IN ({1})) }} LIMIT {2}""".format(int(leg), inlist, itr.SPARQL_CAP)


def q_teseo_by_fase(leg, fases):
    import it_rollcalls as itr
    inlist = ", ".join('"{0}"'.format(f.replace('"', "")) for f in fases)
    return itr.PREFIXES + """SELECT DISTINCT ?d ?label WHERE {{
 ?d a osr:Ddl ; osr:legislatura {0} ; osr:fase ?fase ; osr:classificazione ?c .
 ?c osr:livello ?liv ; dc:subject ?t . ?t skos:prefLabel ?label
 FILTER(STR(?fase) IN ({1}) && STR(?liv) = "Generale") }} LIMIT {2}""".format(
        int(leg), inlist, itr.SPARQL_CAP)


class IT:
    """The Senate's SPARQL endpoint for its votes (the latest sittings), the
    readings they are on and each vote's positions; Openpolis for the
    Camera's newest votes and their positions. The bills come first so each
    vote is classified with its reading's areas, as the weekly does."""

    CAMERA_PAGE = 200

    @staticmethod
    def collect(conn, client, since, today, log=print):
        import it_rollcalls as itr
        leg = itr.LEGISLATURE
        tax = itr.filt.load_taxonomy(itr.taxonomy_path(), country=itr.TAXONOMY_COUNTRY)
        wl = itr.empty_watchlist()
        _throttle(client, itr.SENATO_HOST, itr.SENATO_INTERVAL)
        senate, camera, failed = [], [], []
        try:                  # the two chambers' sources fail apart (dati.senato.it 403, 10 Oct)
            hi = int(itr.sparql(client, itr.q_senate_max_sitting(leg),
                                "brief-senate-max-sitting")[0]["hi"])
            senate = [d for d in itr.parse_senate_votes(itr.sparql(
                client, itr.q_senate_votes(leg, max(hi - 3, 0), hi + 1),
                "brief-senate-votes-{0}".format(hi))).values() if (d["date"] or "") >= since]
        except (FetchError, ValueError, KeyError, IndexError, TypeError) as exc:
            log("  [gap] it: the Senate's SPARQL endpoint did not answer: {0}; the Senate's "
                "votes from Openpolis instead".format(str(exc)[:100]))
            try:
                senate = IT.senate_from_openpolis(client, since, today, log)
            except (FetchError, ValueError) as exc2:
                failed.append("Senate")
                log("  [gap] it: Openpolis did not give the Senate's votes either: {0}".format(
                    str(exc2)[:100]))
        try:
            url = itr.OPENPOLIS.format(leg) + "votings/?branch=C&page_size={0}".format(IT.CAMERA_PAGE)
            data = client.get_json(url, itr.FEED, "brief-camera-votings-{0}".format(today))
            camera = [v for v in itr.parse_camera_list(data.get("results"), leg)
                      if (v["date"] or "") >= since]
        except (FetchError, ValueError) as exc:
            failed.append("Camera")
            log("  [gap] it: Openpolis did not answer: {0}".format(str(exc)[:100]))
        if len(failed) == 2:
            raise ValueError("neither chamber's source answered")
        sittings = {}
        for v in camera:
            sittings.setdefault(v["sitting"], []).append(v)
        for votes in sittings.values():
            bills = itr.infer_camera_bills(votes, leg)
            for v in votes:
                v["bill_key"], v["bill_inferred"] = bills.get(v["key"], (None, 0))
                v["bill_keys"] = [v["bill_key"]] if v["bill_key"] else []
        fases = sorted({k.split("/", 1)[1] for d in senate + camera for k in itr._keys(d) if "/" in k})
        if fases and not itr.senato_gate(client).closed and "Senate" not in failed:
            try:
                rows = itr.sparql(client, q_bills_by_fase(leg, fases), "brief-bills-{0}".format(today))
                subj = itr.sparql(client, q_teseo_by_fase(leg, fases), "brief-teseo-{0}".format(today))
                for b in itr.attach_subjects(itr.parse_bills(rows, leg), subj).values():
                    itr.store_bill(conn, b, itr.classify_bill(tax, wl, b), today)
            except (FetchError, ValueError) as exc:
                log("  [gap] it: the readings voted on were not read: {0}".format(str(exc)[:100]))
        for d in senate + camera:
            itr.store_division(conn, d, tax, wl, today)
        conn.commit()
        log("it: {0} Senate and {1} Camera vote(s) since {2}".format(len(senate), len(camera), since))
        return len(senate) + len(camera)

    # At most this many Senate votes are read one by one from Openpolis a run
    # (about 5 s each) when the Senate's endpoint refuses; the rest is a gap.
    SENATE_DETAIL_CAP = 40

    @staticmethod
    def senate_from_openpolis(client, since, today, log=print):
        """The Senate's votes since `since` from Openpolis (21 October 2026:
        dati.senato.it refusing our address, tools/it_rollcalls.py), read
        ONLY when the Senate's own endpoint has refused: it is the primary
        source again since 22 October 2026 (the webmaster's reply). The list
        names them; each is read once for its bills, as the Senate's own list
        gives them, so its areas are the weekly's."""
        import it_rollcalls as itr
        url = itr.OPENPOLIS.format(itr.LEGISLATURE) + "votings/?branch=S&page_size={0}".format(
            IT.CAMERA_PAGE)
        data = client.get_json(url, itr.FEED, "brief-senate-votings-{0}".format(today))
        idents = [r.get("identifier") for r in data.get("results") or []
                  if ((r.get("sitting") or {}).get("date") or "") >= since and r.get("identifier")]
        out = []
        for ident in idents[:IT.SENATE_DETAIL_CAP]:
            d, _p, _pub = itr.parse_openpolis_senate_detail(
                itr.senate_detail_openpolis(client, ident), itr.LEGISLATURE)
            if d:
                out.append(d)
        if len(idents) > IT.SENATE_DETAIL_CAP:
            log("  [gap] it: {0} Senate vote(s) since {1} on Openpolis; the first {2} read, the "
                "weekly reads the rest".format(len(idents), since, IT.SENATE_DETAIL_CAP))
        return out

    @staticmethod
    def positions(conn, client, today, log=print, keys=None):
        import it_rollcalls as itr
        wl = _watch("it")
        todo = [r for r in conn.execute(
            "SELECT division_key, chamber, date, areas, bill_keys FROM it_divisions WHERE "
            "positions_fetched=0").fetchall()
            if _wanted(keys, r[0], r[3], *(k in wl for k in json.loads(r[4] or "[]")))]
        if not todo:
            return 0
        members = {}
        if any(r[1] == "senato" for r in todo):
            members, _ = itr.pull_senators(conn, client, today, log=log)
        done = 0
        names = itr.SenatorNames(members)
        for key, chamber, date, _a, _k in todo:
            if chamber == "senato":
                # the Senate's endpoint, else Openpolis (21 October 2026)
                positions, used = itr.senate_positions(conn, client, today, key, date, members,
                                                       names)
                if positions is None:
                    log("  it {0}: positions not yet on Openpolis".format(key))
                    continue
                conn.execute("UPDATE it_divisions SET positions_source=? WHERE division_key=?",
                             (used, key))
            else:
                ident = key[len("camera-"):]
                rec = client.get_json(itr.OPENPOLIS.format(itr.LEGISLATURE) + "votings/{0}/".format(ident),
                                      itr.FEED, "camera-voting-" + ident)
                counts, plist, published = itr.parse_camera_detail(rec)
                if not published:
                    log("  it {0}: positions not yet published (all 'SEC')".format(key))
                    continue
                conn.execute("UPDATE it_divisions SET ayes=?, noes=?, abstentions=? WHERE "
                             "division_key=?", (counts["ayes"], counts["noes"],
                                                counts["abstentions"], key))
                positions = []
                for member, name, grp, position in plist:
                    itr.upsert_member(conn, member, "camera", name, grp, None, today)
                    positions.append((member, position, grp))
            if positions:
                itr.store_positions(conn, key, positions)
                done += 1
        conn.commit()
        return done


# --- Canada -------------------------------------------------------------------------

class CA:
    """The House of Commons' own XML (tools/ca_rollcalls.py): the session's
    division list in one request, the divisions on or after `since`
    classified and stored by the collector's own functions (the English
    taxonomy, config/watchlist-ca.yaml and its bill keys); member positions,
    a request per division, only for the votes the brief would send. The
    House publishes a division the day it is taken. The list is fetched with
    archive=False, as the weekly does (it is the whole session); the
    position payloads the brief cites are archived."""

    @staticmethod
    def collect(conn, client, since, today, log=print, parents_dir=None):
        import ca_rollcalls as car
        from src import filter as filt
        session = car.CURRENT_SESSION
        tax = filt.load_taxonomy(car.TAXONOMY)
        wl = filt.load_watchlist(car.WATCHLIST)
        import xml.etree.ElementTree as ET
        try:
            text = client.get_text(car.divisions_url(session), car.FEED,
                                   "brief-divisions-" + session, archive=False)
        except FetchError as exc:
            if not CA.refused(exc):
                raise
            log("ca: the House refused the division list ({0}); reading openparliament.ca "
                "instead".format(str(exc)[:100]))
            return CA.collect_openparliament(conn, client, since, today, tax, wl, log=log,
                                            parents_dir=parents_dir)
        try:
            rows = car.parse_divisions(text)
        except ET.ParseError as exc:
            raise ValueError("the House's division list did not parse: {0}".format(exc))
        n = 0
        for d in rows:
            if (d.get("date") or "")[:10] < since or d.get("number") is None:
                continue
            res = car.classify_division(tax, wl, d["subject"], d["parliament"], d["session"],
                                        d["bill_number"])
            car.store_division(conn, d, res, today)
            n += 1
        conn.commit()
        log("ca: {0} House division(s) since {1} of {2} in {3}".format(n, since, len(rows),
                                                                     session))
        return n

    # THE HOUSE'S FALLBACK, openparliament.ca (17 November 2026: Chris, "Try
    # and solve with workarounds first", when www.ourcommons.ca refused the
    # Mini again from 16 November). The same fallback the weekly has used
    # since 22 October 2026 (tools/ca_openparliament.py, Chris's approval
    # that day; its API host a documented API in src/robots_guard), read
    # only when the House refuses the division list: a 401/403/429 or the
    # host closed by the breaker. The new divisions since `since` (one or two
    # requests) and the ballots of those the brief would send. Each
    # politician's House PersonId and party come from
    # data/vote-briefs/ca-parents.json, which the weekly's brief step writes
    # from ca_openparl_politicians, so a ballot read asks nothing more; a
    # politician the weekly has not met is looked up once
    # (/politicians/<slug>/). Without that file the ballots wait for the
    # weekly. Every row carries source='openparliament'.

    @staticmethod
    def refused(exc):
        from src.http import refusal_status
        return bool(getattr(exc, "host_skipped", False) or refusal_status(exc))

    @staticmethod
    def export(conn):
        """ca-parents.json: {"politicians": {slug: [person_id, party,
        {membership url: party}]}} from ca_openparl_politicians."""
        out = {}
        try:
            rows = conn.execute("SELECT slug, person_id, party, memberships FROM "
                                "ca_openparl_politicians WHERE person_id IS NOT NULL").fetchall()
        except sqlite3.Error:
            rows = []
        for slug, pid, party, ships in rows:
            try:
                ships = json.loads(ships or "{}") or {}
            except ValueError:
                ships = {}
            out[slug] = [pid, party, ships]
        return {"politicians": out}

    @staticmethod
    def seed(conn, parents, today):
        import ca_openparliament as op
        n = 0
        for slug, (pid, party, ships) in ((parents or {}).get("politicians") or {}).items():
            op.remember(conn, slug, pid, today, party=party, memberships=ships or {})
            n += 1
        conn.commit()
        return n

    @staticmethod
    def collect_openparliament(conn, client, since, today, tax, wl, log=print, parents_dir=None):
        import ca_openparliament as op
        import ca_rollcalls as car
        _throttle(client, op.API_HOST, op.THROTTLE_S)
        session = car.CURRENT_SESSION
        parl, sess = car.parse_session(session)
        known = CA.seed(conn, load_parents("ca", parents_dir), today)
        if not known:
            log("  [gap] ca: no {0}; positions wait for the weekly".format(
                os.path.relpath(parents_path("ca", parents_dir))))
        rows = op.paged(client, "/votes/", {"session": session, "date__gte": since, "limit": 500},
                        "brief-votes-" + session)
        n = 0
        for v in sorted(rows, key=lambda x: int(x.get("number") or 0)):
            d = op.division_from_api(v)
            if (d["parliament"], d["session"]) != (parl, sess) or (d["date"] or "")[:10] < since:
                continue
            res = car.classify_division(tax, wl, d["subject"], parl, sess, d["bill_number"])
            key = car.store_division(conn, d, res, today)
            conn.execute("UPDATE ca_divisions SET source=? WHERE division_key=?", (op.SOURCE, key))
            n += 1
        conn.commit()
        log("ca: {0} House division(s) since {1} from openparliament.ca ({2} listed)".format(
            n, since, len(rows)))
        return n

    @staticmethod
    def positions(conn, client, today, log=print, keys=None):
        import ca_rollcalls as car
        watched = _watch("ca")
        todo = [r for r in conn.execute(
            "SELECT division_key, parliament, session, number, areas, bill_number, source FROM "
            "ca_divisions WHERE chamber = 'commons' AND positions_fetched = 0").fetchall()
            if _wanted(keys, r[0], r[4], r[5] and "{0}-{1}/{2}".format(r[1], r[2], r[5])
                       in watched)]
        done = 0
        import ca_openparliament as op
        fallback = [r[:5] for r in todo if r[6] == op.SOURCE]
        if fallback and not conn.execute("SELECT 1 FROM ca_openparl_politicians LIMIT 1").fetchone():
            # No map of politicians yet: each ballot would cost a lookup, some
            # 340 a division a second apart. Left for the weekly instead.
            log("  [gap] ca: {0} division(s) left without positions until the weekly writes "
                "ca-parents.json".format(len(fallback)))
            fallback = []
        if fallback:
            got, _gaps = op.fetch_ballots(conn, client, today, fallback, log=log)
            done += got
        todo = [r for r in todo if r[6] != op.SOURCE]
        for key, parl, sess, number, _a, _b, _s in todo:
            try:
                text = client.get_text(car.DIVISION.format(parl, sess, number), car.FEED,
                                       "brief-division-{0}".format(key))
                got = car.parse_participants(text)
            except (FetchError, SyntaxError) as exc:     # ET.ParseError is a SyntaxError
                log("  [gap] ca {0}: positions not read: {1}".format(key, str(exc)[:120]))
                continue
            if got:
                car.store_positions(conn, key, got, today)
                done += 1
        conn.commit()
        return done


# --- shared -------------------------------------------------------------------------

def parents_path(cc, directory=None):
    from src import country_vote_brief as cvb
    return os.path.join(directory or cvb.LEDGER_DIR, "{0}-parents.json".format(cc))


def load_parents(cc, directory=None):
    path = parents_path(cc, directory)
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


# --- Germany ------------------------------------------------------------------------

class DE:
    """The Bundestag's recorded votes from abgeordnetenwatch (16 October 2026):
    the legislature's newest votes, sorted by date (1 request), and one
    request per vote dated in the window, which carries every member's
    position and Fraktion (tools/de_rollcalls.pull with `since`). Measured
    that day: the vote of the same morning was already listed. A quiet day
    costs 2 requests (the current legislature, the list).

    abgeordnetenwatch's robots.txt disallows /api/v2/; its Product Owner
    granted written permission on 16 October 2026 (robots_guard.PERMISSIONS,
    docs/robots-runtime.md "Written permissions"), daily vote briefs named.
    So this reader uses the daily job's guarded client as it comes: the
    permission lets /api/v2/ pass without a robots.txt read, anything else
    is asked. At most one request every 2.5 s (their limits: 30 a minute,
    fair use 1 a second); a 429 is retried after a wait (src/http.py)."""

    HOST = "www.abgeordnetenwatch.de"

    @staticmethod
    def collect(conn, client, since, today, log=print):
        import de_rollcalls as der
        setter = getattr(client, "set_host_throttle", None)
        if setter:
            setter(DE.HOST, der.SPACING_S)
        tax = der.filt.load_taxonomy(der.TAXONOMY)
        wl = der.filt.load_watchlist(der.WATCHLIST)
        seen, new, gaps = der.pull(conn, client, today, log=log, tax=tax, wl=wl, since=since)
        if gaps and not new:
            raise ValueError("abgeordnetenwatch's votes were not read ({0} gap(s))".format(gaps))
        log("de: {0} recorded vote(s) since {1}".format(new, since))
        return new

    @staticmethod
    def positions(conn, client, today, log=print, keys=None):
        return 0                      # they come with the vote



# --- the European Parliament (22 October 2026, branch eu-vote-briefs) ----------

EU_EVENTS = 60           # decision (roll call) fetches a run, at most
EU_TEXT_DAYS = 28        # adopted texts the weekly exports, for votes that inherit their areas


class EU:
    """Plenary roll calls from the Parliament's Open Data API (UK-parity
    package 11), through tools/eu_rollcalls.pull, the weekly's and the EU day
    sweep's own collector: the year's meetings (one 576 KB call, which also
    says whether any sitting fell in the window), then for each sitting in the
    window its vote results (one call: every voted item with its labels and
    decision ids, 160 KB on a Strasbourg Tuesday) and, for the items the brief
    could send, each decision (one call: the tallies, the outcome as the
    Parliament words it, and every MEP's position when it was a roll call).

    SAME DAY. Measured on 21 October 2026: the day's vote results (10 voted
    items, 400 decisions on the budget day) were in the API by 00:35 Brussels
    time that night, and 20 October's the evening before; the 21:40 London
    run reads the day's votes. The labels are French or multilingual until
    the English arrives a day or two later (src/eulabel.english_label picks
    the English segment of the multilingual label), so a vote may be briefed
    under its provisional label; the weekly heals the store's labels.

    ONLY WHAT THE BRIEF COULD SEND. A decision is fetched only under a voted
    item that is tier 1 on our ground or names a watched dossier
    (config/eu_watchlist.yaml, by procedure id): the brief sends nothing
    else. Decisions already briefed (data/vote-briefs/eu.json) are never
    fetched again, and at most EU_EVENTS are fetched a run, so a report with
    a hundred split votes costs about two minutes at most; the rest are read
    by the next run (06:40 or 21:40) and the Saturday weekly's brief step.

    WHAT THE THROWAWAY STORE CANNOT KNOW, the weekly's export gives it
    (data/vote-briefs/eu-parents.json, written by the EU weekly's brief step):
    each MEP's name and political group (eu_meps, which would otherwise cost
    one request an MEP), and the adopted texts of the last EU_TEXT_DAYS
    (eu_texts), from which a vote whose own label matches nothing inherits
    its areas (tools/eu_rollcalls.inherit_from_text). A text adopted this
    week is not in it yet, so such a vote waits for the weekly."""

    PARENTS = "eu-parents.json"
    HOST = "data.europarl.europa.eu"

    @staticmethod
    def export(conn):
        meps = {str(r[0]): [r[1], r[2]] for r in conn.execute(
            "SELECT person_id, name, group_label FROM eu_meps")}
        cut = conn.execute("SELECT date('now', ?)", ("-{0} days".format(EU_TEXT_DAYS),)).fetchone()[0]
        texts = [dict(r) for r in conn.execute(
            "SELECT identifier, date, title, procedure, areas, matched_terms, tier, body_read, "
            "triage_score FROM eu_texts WHERE date >= ? AND body_read IS NOT NULL AND areas IS "
            "NOT NULL AND areas != '[]'", (cut,))]
        return {"meps": meps, "texts": texts}

    @staticmethod
    def seed(conn, parents, today):
        import eu_meps_enrich
        eu_meps_enrich.ensure_columns(conn)       # group_label is the enricher's column
        for pid_, (name, group) in (parents.get("meps") or {}).items():
            conn.execute("INSERT OR REPLACE INTO eu_meps (person_id, name, group_label, first_seen, "
                         "last_seen) VALUES (?,?,?,?,?)", (pid_, name, group, today, today))
        for t in parents.get("texts") or []:
            conn.execute("INSERT OR REPLACE INTO eu_texts (identifier, date, title, procedure, areas, "
                         "matched_terms, tier, body_read, triage_score, first_seen, last_seen) "
                         "VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                         (t["identifier"], t.get("date"), t.get("title"), t.get("procedure"),
                          t.get("areas"), t.get("matched_terms"), t.get("tier"), t.get("body_read"),
                          t.get("triage_score"), today, today))

    @staticmethod
    def briefed(ledger_dir=None):
        """The decision ids already briefed, from the ledger's keys
        ('eu|<decision id>|<date>|<title hash>')."""
        from src import country_vote_brief as cvb
        return {k.split("|")[1] for k in cvb.done(cvb.load("eu", ledger_dir)) if k.count("|") >= 3}

    @staticmethod
    def collect(conn, client, since, today, log=print, parents_dir=None, ledger_dir=None):
        import datetime
        import eu_rollcalls as eur
        from src.agendas import eu as eu_agenda
        from src.editions import eu as eu_edition
        _throttle(client, EU.HOST, 0.65)
        days = max(1, (datetime.date.fromisoformat(today) - datetime.date.fromisoformat(since)).days)
        sittings = [(sid, d) for sid, d in eur.past_sittings(client, today, days) if d > since]
        if not sittings:
            log("eu: no plenary sitting since {0}".format(since))
            return 0
        parents = load_parents("eu", parents_dir)
        if parents is None:
            log("  eu: no {0} yet (the weekly writes it): MEPs unnamed, no inherited areas".format(
                EU.PARENTS))
        else:
            EU.seed(conn, parents, today)
        watch = set(eu_edition.watchlist())

        def only(label, tier, areas):
            return tier == 1 or bool(set(eu_agenda.refs_of(label)) & watch)

        seen, matched, gaps = eur.pull(conn, client, today, log=log, sittings=sittings,
                                       skip=EU.briefed(ledger_dir), only=only,
                                       max_events=EU_EVENTS)
        if gaps and not matched and not seen:
            raise ValueError("the Parliament's vote results were not read ({0} gap(s))".format(gaps))
        (n,) = conn.execute("SELECT COUNT(*) FROM eu_divisions").fetchone()
        log("eu: {0} voted item(s) at {1} sitting(s) since {2}; {3} on our ground to brief, "
            "{4} decision(s) read".format(seen, len(sittings), since, matched, n))
        return n

    @staticmethod
    def positions(conn, client, today, log=print, keys=None):
        return 0                      # they come with the decision


# --- Hungary (21 October 2026, branch day-sweep-more) ---------------------------

HU_POSITIONS = 25        # szavazas records a run, one a second (only the votes on our ground)


def _days(since, today):
    """Every calendar day after `since` up to `today`, ISO."""
    import datetime
    d, end, out = (datetime.date.fromisoformat(since) + datetime.timedelta(days=1),
                   datetime.date.fromisoformat(today), [])
    while d <= end:
        out.append(d.isoformat())
        d += datetime.timedelta(days=1)
    return out


class HU:
    """The Országgyűlés's W-API (src/hu_wapi.py), as tools/hu_rollcalls.py
    reads it: the paper list (iromanyok, one request: the titles a vote is
    classified by, joined by the paper's number in the term, never by
    title), the votes of each day in the window (szavazasok, asked DAY BY DAY
    as the weekly asks them: karzat met a 400-row cap), stored and linked by
    the collector's own store_division and link_divisions; then each open
    vote on our ground, watched or under HU4 gets its record (szavazas: every
    member's position by name and group), joined to the sitting members
    (kepviselok, one request) by name, at most HU_POSITIONS a run. A secret
    ballot has no positions. The token (HU_WAPI_TOKEN) is on the Mac Mini
    alone, never written down or logged (src/hu_wapi.redact); without it the
    reader is a [gap] line. The W-API answers the Mini (its IP is exempt from
    the CAPTCHA in front of www.parlament.hu); a CAPTCHA page is a gap, never
    worked around (hu_wapi.Blocked)."""

    @staticmethod
    def collect(conn, client, since, today, log=print):
        import hu_rollcalls as hur
        from src import hu_store, hu_wapi
        api = hu_wapi.Wapi(client, log=log)
        if not api.token:
            raise ValueError("no W-API token ({0}): the Mini's ~/runner/env holds it".format(
                hu_wapi.TOKEN_ENV))
        tax, wl = hu_store.load_taxonomy(), hu_store.watchlist()
        try:
            for p in hu_wapi.parse_papers(api.get("iromanyok", archive=False)):
                hur.store_paper_row(conn, p, tax, wl, today)
            izon = hur.by_izon(conn)
            n = 0
            for day in _days(since, today):
                got = hu_wapi.parse_vote_list(api.get(
                    "szavazasok", p_datum_tol=hu_wapi.api_date(day), p_datum_ig=hu_wapi.api_date(day)))
                if len(got) >= 400:
                    log("  [gap] hu: szavazasok {0}: {1} rows, at the API's cap".format(day, len(got)))
                for v in got:
                    hur.store_division(conn, v, tax, wl, today, izon)
                    n += 1
            conn.commit()
            hur.link_divisions(conn, tax, wl)
            todo = [r[0] for r in conn.execute(
                "SELECT vote_ts FROM hu_divisions WHERE secret = 0 AND COALESCE(positions_read, 0) = 0 "
                "AND (areas != '[]' OR rule IS NOT NULL OR watched = 1) ORDER BY vote_ts DESC")]
            read = 0
            if todo:
                listed = hu_wapi.parse_members(api.get("kepviselok", archive=False))
                hur.store_members(conn, listed, today)
                index = hur.member_index(conn, listed)
                for ts in todo[:HU_POSITIONS]:
                    v = hu_wapi.parse_vote(api.get("szavazas", p_szavdatum=ts))
                    if v and v["ts"] == ts:
                        hur.store_positions(conn, v, index, today)
                        read += 1
                if len(todo) > HU_POSITIONS:
                    log("  hu: {0} vote(s) on our ground left for the weekly".format(
                        len(todo) - HU_POSITIONS))
            conn.commit()
        except hu_wapi.WapiError as exc:      # its message is redacted; FetchError's is not
            raise ValueError("the W-API: {0}".format(exc)) from None
        log("hu: {0} vote(s) since {1}; positions read for {2} on our ground".format(n, since, read))
        return n

    @staticmethod
    def positions(conn, client, today, log=print, keys=None):
        return 0                      # read with the votes, for those on our ground


# --- France (21 October 2026, branch day-sweep-more) ----------------------------

FR_LIST = "https://www.assemblee-nationale.fr/dyn/{0}/scrutins?page={1}&limit={2}"
FR_SCRUTIN = "https://www.assemblee-nationale.fr/dyn/{0}/scrutins/{1}"
FR_PAGE = 100            # 756 KB a page; 100 scrutins were three sitting days of the PLFSS
FR_MAX_PAGES = 2         # robots.txt asks 30 s between requests to the host
FR_POSITIONS = 3         # scrutin pages a run (30 s each); the rest are held and read next run
FR_MONTHS = {"janvier": 1, "février": 2, "fevrier": 2, "mars": 3, "avril": 4, "mai": 5,
             "juin": 6, "juillet": 7, "août": 8, "aout": 8, "septembre": 9, "octobre": 10,
             "novembre": 11, "décembre": 12, "decembre": 12}
_FR_BLOC = re.compile(r'data-id="VTANR5L(\d+)V(\d+)\s*/')
_FR_HEAD = re.compile(r"^Scrutin public (?:(solennel|ordinaire) )?n°\s*(\d+)\s+(?:sur\s+)?(.*)$",
                      re.I | re.S)
_FR_SEANCE = re.compile(r"séance du \w+ (\d{1,2})(?:er)? (\w+) (\d{4})", re.I)
_FR_COUNT = {"pour": re.compile(r"Pour l'adoption\s*:\s*(\d+)"),
             "contre": re.compile(r"Contre\s*:\s*(\d+)"),
             "abstentions": re.compile(r"Abstentions?\s*:\s*(\d+)")}
_FR_RESULT = re.compile(r"L'Assembl[ée]e nationale (a adopté|n'a pas adopté)")
_FR_GROUP = re.compile(r'<li class="_no-border" data-organe-id="(PO\d+)">.*?<a class="h5"[^>]*>([^<]+)</a>',
                       re.S)
_FR_POS = re.compile(r'<span class="h6 [^"]*">\s*(Pour|Contre|Abstentions?|Non[- ]votants?(?: volontaires?)?)\s*</span>',
                     re.I)
_FR_DEPUTE = re.compile(r'data-acteur-id="(PA\d+)[^"]*">\s*<a href="/dyn/deputes/PA\d+"[^>]*>([^<]+)</a>')
_FR_ANCHOR = re.compile(r'<ul id="groupe([A-Za-z0-9-]+)"')
FR_WORDS = {"pour": "pour", "contre": "contre", "abstention": "abstention",
            "non votant": "nonVotant", "non votant volontaire": "nonVotantVolontaire"}
FR_MISES = re.compile(r"Mises au point", re.I)


def fr_word(heading):
    """'Non-votants' / 'Non votant' -> 'nonVotant', as the zip stores it."""
    w = re.sub(r"s\b", "", heading.lower().replace("-", " "))
    return FR_WORDS.get(" ".join(w.split()))


def _fr_text(fragment):
    import html as htmlmod
    t = re.sub(r"<[^>]+>", " ", fragment or "")
    return " ".join(htmlmod.unescape(t).replace("’", "'").replace("\xa0", " ").split())


def fr_scrutins(markup, legislature):
    """The AN's scrutin list (newest first) -> [scrutin dict], in the shape of
    tools/fr_rollcalls.parse_scrutin without positions: number, date (the
    sitting's), title (the zip's titre: what follows "Scrutin public n° N
    sur"), vote type (SPS for a solemn vote, else SPO), result and the
    tallies the list prints."""
    out = []
    starts = [m for m in _FR_BLOC.finditer(markup)]
    for i, m in enumerate(starts):
        seg = markup[m.start(): starts[i + 1].start() if i + 1 < len(starts) else len(markup)]
        if int(m.group(1)) != int(legislature):
            continue
        text = _fr_text(re.sub(r'data-dataJson="[^"]*"', "", seg))
        link = re.search(r'<a class="link h6"[^>]*>(.*?)</a>', seg, re.S)
        head = _FR_HEAD.match(_fr_text(link.group(1)) if link else "")
        day = _FR_SEANCE.search(text)
        if not head or not day or day.group(2).lower() not in FR_MONTHS:
            continue
        counts = {k: (int(rx.search(text).group(1)) if rx.search(text) else None)
                  for k, rx in _FR_COUNT.items()}
        res = _FR_RESULT.search(text)
        title = head.group(3).strip()
        out.append({"uid": "VTANR5L{0}V{1}".format(legislature, m.group(2)),
                    "legislature": int(legislature), "number": int(m.group(2)),
                    "date": "{0}-{1:02d}-{2:02d}".format(int(day.group(3)),
                                                         FR_MONTHS[day.group(2).lower()],
                                                         int(day.group(1))),
                    "vote_type": "SPS" if (head.group(1) or "").lower() == "solennel" else "SPO",
                    "result": ("adopté" if res.group(1) == "a adopté" else "rejeté") if res else None,
                    "title": title[0].lower() + title[1:] if title else None,
                    "dossier_ref": None, "pour": counts["pour"], "contre": counts["contre"],
                    "abstentions": counts["abstentions"], "non_votants": None, "positions": []})
    return out


def fr_positions(markup):
    """A scrutin's page -> ([(acteur_ref, name, group_ref, position)],
    {group_ref: (abbr, label)}): every deputy under their group as the page
    lays it out ("Répartition des votes par groupe")."""
    votes, groups = [], {}
    blocks = list(_FR_ANCHOR.finditer(markup))
    for i, b in enumerate(blocks):
        seg = markup[b.start(): blocks[i + 1].start() if i + 1 < len(blocks) else len(markup)]
        cut = FR_MISES.search(seg)          # the corrections after the last group are not votes
        seg = seg[:cut.start()] if cut else seg
        g = _FR_GROUP.search(seg)
        if not g:
            continue
        ref, label = g.group(1), _fr_text(g.group(2))
        groups[ref] = (b.group(1), label)
        heads = list(_FR_POS.finditer(seg))
        for j, h in enumerate(heads):
            part = seg[h.end(): heads[j + 1].start() if j + 1 < len(heads) else len(seg)]
            word = fr_word(h.group(1))
            for acteur, name in _FR_DEPUTE.findall(part):
                votes.append((acteur, _fr_text(name), ref, word))
    return votes, groups


class FR:
    """The Assemblée nationale's own pages (robots.txt read through the guard;
    it asks 30 s between requests, which src/robots_guard honours): the
    scrutin list, newest first, 100 a page (756 KB), read until a page
    reaches scrutins of the window's start, at most FR_MAX_PAGES; each
    scrutin is classified on its own title by tools/fr_rollcalls.store_division
    (config/taxonomy-fr.yaml, the false friends masked) and joined to its
    dossier by the text's name against the dossiers the weekly exports
    (data/vote-briefs/fr-parents.json: every dossier on our ground or
    watched, its title and its texts' titles; written by the weekly's brief
    step), so a watched dossier's amendment votes are watched here too.
    Positions: the scrutin's own page (every deputy by group and position,
    the deputy's PA id the zip's acteurRef), only for the votes the brief
    would send, at most FR_POSITIONS a run; a vote whose page is not read
    yet is held (POSITIONS_LATER) and read next run. The 27 MB nightly zip
    stays the weekly's (FR3). Measured 21 October 2026: 30-33 s a request."""

    PARENTS = "fr-parents.json"

    @staticmethod
    def export(conn):
        wl = _watch("fr")
        out = []
        for r in conn.execute("SELECT dossier_ref, legislature, title, doc_titles, areas, "
                              "matched_terms, tier FROM fr_dossiers"):
            if not _ground(r[4], r[0] in wl):
                continue
            docs = [t for t in json.loads(r[3] or "[]") if re.match(r"^\s*(?:projet|proposition) de",
                                                                    t, re.I)]
            out.append({"uid": r[0], "legislature": r[1], "title": r[2], "doc_titles": docs,
                        "areas": r[4], "matched_terms": r[5], "tier": r[6]})
        return {"dossiers": out}

    @staticmethod
    def seed(conn, parents, today):
        dossiers = {}
        for d in (parents or {}).get("dossiers") or []:
            conn.execute("INSERT OR REPLACE INTO fr_dossiers (dossier_ref, legislature, title, "
                         "doc_titles, areas, matched_terms, tier, first_seen, last_seen) "
                         "VALUES (?,?,?,?,?,?,?,?,?)",
                         (d["uid"], d.get("legislature"), d.get("title"),
                          json.dumps(d.get("doc_titles") or [], ensure_ascii=False),
                          d.get("areas"), d.get("matched_terms"), d.get("tier"), today, today))
            dossiers[d["uid"]] = {"title": d.get("title"), "doc_titles": d.get("doc_titles") or []}
        return dossiers

    @staticmethod
    def collect(conn, client, since, today, log=print, parents_dir=None):
        import fr_rollcalls as frr
        from src import filter as filt
        leg = frr.LEGISLATURE
        tax = filt.load_taxonomy(frr.taxonomy_path(), country=frr.TAXONOMY_COUNTRY)
        wl = frr.empty_watchlist()
        parents = load_parents("fr", parents_dir)
        index = frr.title_index(FR.seed(conn, parents, today))
        if parents is None:
            log("  fr: no {0} yet (the weekly writes it); votes classified on their own "
                "words".format(FR.PARENTS))
        n = 0
        for page in range(1, FR_MAX_PAGES + 1):
            got = fr_scrutins(client.get_text(FR_LIST.format(leg, page, FR_PAGE), frr.FEED,
                                              "brief-list-{0}-p{1}".format(leg, page),
                                              archive=False), leg)
            if not got and page == 1:
                raise ValueError("the scrutin list has changed: no scrutin found on page 1")
            for s in got:
                if s["date"] <= since:
                    continue
                frr.store_division(conn, s, tax, wl, today, index)
                n += 1
            if len(got) < FR_PAGE or got[-1]["date"] <= since:
                break                       # the list's end, or the window's start reached
        else:
            log("  fr: {0} pages read; older scrutins of the window wait for the weekly".format(
                FR_MAX_PAGES))
        conn.commit()
        log("fr: {0} scrutin(s) since {1}".format(n, since))
        return n

    @staticmethod
    def positions(conn, client, today, log=print, keys=None):
        import fr_rollcalls as frr
        todo = [r for r in conn.execute(
            "SELECT d.division_key, d.legislature, d.number, d.areas, d.dossier_ref FROM fr_divisions d "
            "WHERE d.chamber = 'an' AND NOT EXISTS (SELECT 1 FROM fr_votes v WHERE "
            "v.division_key = d.division_key) ORDER BY d.number DESC").fetchall()
            if _wanted(keys, r[0], r[3], r[4] in _watch("fr"))]
        done = 0
        for key, leg, number, _a, _d in todo[:FR_POSITIONS]:
            try:
                votes, groups = fr_positions(client.get_text(
                    FR_SCRUTIN.format(leg, number), frr.FEED, "brief-scrutin-{0}".format(key)))
            except FetchError as exc:
                log("  [gap] fr {0}: positions not read: {1}".format(key, str(exc)[:120]))
                continue
            if not votes:
                log("  [gap] fr {0}: the scrutin page lists no deputy".format(key))
                continue
            for ref, (abbr, label) in groups.items():
                conn.execute("INSERT OR IGNORE INTO fr_groups (organe_ref, chamber, abbr, label) "
                             "VALUES (?,?,?,?)", (ref, "an", abbr, label))
            for acteur, name, group, word in votes:
                conn.execute("INSERT OR IGNORE INTO fr_members (acteur_ref, chamber, name, group_ref, "
                             "current, as_of, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?)",
                             (acteur, "an", name, group, 1, today, today, today))
                conn.execute("INSERT OR REPLACE INTO fr_votes (division_key, acteur_ref, position, "
                             "group_ref, by_delegation, cause, intended) VALUES (?,?,?,?,?,?,?)",
                             (key, acteur, word, group, 0, None, None))
            done += 1
        if len(todo) > FR_POSITIONS:
            log("  fr: {0} scrutin page(s) left for the next run".format(len(todo) - FR_POSITIONS))
        conn.commit()
        return done


# --- Croatia (21 October 2026, branch day-sweep-more) ---------------------------

HR_VOTES = 30            # vote records a run (the items on our ground, voted, not yet held)


class HR:
    """The Sabor's own pages and the vote service its item pages call
    (tools/hr_rollcalls.py; robots.txt read through the guard, 1 s apart). The
    current session's agenda (one page, 181 KB, 8 s on 21 October 2026; the
    session index the weekly reads first is 1.3 MB and 38 s, so the daily
    pass takes the sessions from data/vote-briefs/hr-parents.json, which the
    weekly's brief step writes, and reads the index only without it), each
    item stored and classified by the collector (config/taxonomy-hr.yaml,
    config/watchlist-hr.yaml by bill and agenda item); then, for each item
    whose status says the vote was held ("Glasovanje provedeno") and that is
    on our ground or watched and not already held by the weekly (the
    parents' list), its vote record (every member's position) and its item
    page's status sentence (whether Za meant rejecting the bill: a
    conclusion not to accept it). A vote taken before the window is stored
    and left to the window's filter. A session opened since the weekly is
    met only through the index, without the parents file."""

    PARENTS = "hr-parents.json"

    @staticmethod
    def export(conn):
        sessions = [list(r) for r in conn.execute(
            "SELECT session_id, session_no FROM hr_items WHERE session_id IS NOT NULL "
            "GROUP BY session_id ORDER BY session_id DESC LIMIT 2")]
        ids = [s[0] for s in sessions]
        voted = [r[0] for r in conn.execute(
            "SELECT DISTINCT i.tid FROM hr_items i JOIN hr_divisions d ON d.tid = i.tid "
            "WHERE i.session_id IN ({0})".format(",".join("?" * len(ids)) or "NULL"), ids)]
        return {"sessions": sessions, "voted": sorted(voted)}

    @staticmethod
    def collect(conn, client, since, today, log=print, parents_dir=None):
        import hr_rollcalls as hr
        _throttle(client, "www.sabor.hr", hr.THROTTLE_S)
        saziv, node = hr.CURRENT_SAZIV, hr.SAZIV_NODE[hr.CURRENT_SAZIV]
        tax = hr.load_taxonomy()
        parents = load_parents("hr", parents_dir) or {}
        sessions = [(int(s[0]), s[1], "{0}. sjednica".format(s[1])) for s in
                    parents.get("sessions") or []]
        if not sessions:
            log("  hr: no {0} yet (the weekly writes it); the session index is read".format(
                HR.PARENTS))
            sessions = hr.parse_sessions(client.get_text(hr.AGENDA_INDEX.format(node), hr.FEED,
                                                         "brief-agenda-index-{0}".format(saziv),
                                                         archive=False))[:1]
            if not sessions:
                raise ValueError("the agenda index names no session")
        held = {int(t) for t in parents.get("voted") or []}
        items = 0
        for sid, sno, label in sessions[:1]:
            page = client.get_text(hr.AGENDA.format(node, sid), hr.FEED,
                                   "brief-agenda-{0}-{1}".format(saziv, sid), archive=False)
            got, declared = hr.parse_agenda(page)
            if not got:
                raise ValueError("agenda {0}: no item parsed".format(label))
            for it in got:
                hr.store_item(conn, it, saziv, sid, sno, tax, today)
            items += len(got)
        conn.commit()
        todo = [r[0] for r in conn.execute(
            "SELECT tid FROM hr_items WHERE status_id = ? AND areas IS NOT NULL AND areas != '[]' "
            "ORDER BY tid DESC", (hr.VOTED,)) if r[0] not in held]
        stored = 0
        for tid in todo[:HR_VOTES]:
            try:
                v = hr.parse_vote(client.get_json(hr.VOTE.format(tid), hr.FEED,
                                                  "vote-{0}".format(tid)))
            except (FetchError, ValueError) as exc:
                log("  [gap] hr: vote {0} not read: {1}".format(tid, str(exc)[:100]))
                continue
            if v is None:
                continue
            hr.store_vote(conn, tid, v, saziv, today)
            stored += 1
        conn.commit()
        recent = conn.execute("SELECT COUNT(*) FROM hr_divisions WHERE substr(voted_at,1,10) > ? "
                              "AND substr(voted_at,1,10) <= ?", (since, today)).fetchone()[0]
        if recent:
            hr.pull_outcomes(conn, client, today, log=log)
        log("hr: {0} agenda item(s) read; {1} vote(s) on our ground read, {2} since {3}".format(
            items, stored, recent, since))
        return recent

    @staticmethod
    def positions(conn, client, today, log=print, keys=None):
        return 0                      # they come with the vote record


# --- Belgium (21 October 2026, branch day-sweep-more) ---------------------------

BE_SITTINGS = 2          # the newest plenary records read a run (Crawl-delay 5 s)


class BE:
    """The Chamber's own website (tools/be_rollcalls.py; robots.txt asks 5 s
    between requests, which the guard honours): the plenary listing (one
    request), the newest BE_SITTINGS records (the Integraal Verslag / Compte
    rendu intégral, whose annex lists every member's position by name), each
    parsed and stored by the collector's own parse_sitting and store_sitting
    (the division's own Dutch and French headings classified with
    taxonomy-nl and taxonomy-fr, the dossier by config/watchlist-be.yaml),
    and the two member lists (sitting and legislature) the names are
    resolved against, with each member's group. A record dated before the
    window is read and left to the window's filter. The Chamber publishes the
    record of a Thursday sitting the next day or so; what is not up yet
    comes the next run."""

    @staticmethod
    def collect(conn, client, since, today, log=print):
        import be_rollcalls as be
        _throttle(client, "www.lachambre.be", be.CRAWL_DELAY_S)
        leg = be.CURRENT_LEGISLATURE
        listed = be.parse_sitting_list(be.decode(client.get_bytes(be.CRI_LIST, be.FEED,
                                                                   "brief-cri-list", archive=False)), leg)
        if not listed:
            raise ValueError("the plenary listing names no sitting of legislature {0}".format(leg))
        be.pull_members(conn, client, today, leg)
        index = be.member_index(conn)
        n, dates = 0, []
        for number in listed[-BE_SITTINGS:]:
            raw = client.get_bytes(be.CRIV.format(leg, number), be.FEED,
                                   "criv-{0}-{1}".format(leg, number))
            parsed = be.parse_sitting(raw, leg, number)
            dates.append(parsed["date"])
            if (parsed["date"] or "") <= since:
                continue
            for problem in parsed["problems"]:
                log("  [gap] be: " + problem)
            got, unresolved = be.store_sitting(conn, leg, number, raw, parsed, today, index)
            n += got
            if unresolved:
                log("  [gap] be: {0} name(s) matched no member".format(len(unresolved)))
        conn.commit()
        log("be: sittings {0} ({1}); {2} division(s) since {3}".format(
            ", ".join(str(x) for x in listed[-BE_SITTINGS:]), ", ".join(d or "?" for d in dates),
            n, since))
        return n

    @staticmethod
    def positions(conn, client, today, log=print, keys=None):
        return 0                      # they come with the record


# --- Argentina, the Senate (21 October 2026, branch day-sweep-more) -------------

class AR:
    """The Senate's own pages (tools/ar_rollcalls.py; never www.hcdn.gob.ar or
    datos.hcdn.gob.ar, AR4: Diputados votes are not published openly, AR2):
    the year's actas listing (one form POST, as the weekly asks it), each
    acta dated in the window with its detail page (every senator's position,
    bloc and province), the expedientes it names (or those of the Orden del
    Día it names) from the Senate's verExp pages, classified on their titles
    (config/taxonomy-es.yaml for country "ar"), and the sitting Senate (one
    request) the positions are joined to. Stored by the collector's own
    store_division."""

    @staticmethod
    def collect(conn, client, since, today, log=print):
        import ar_rollcalls as arr
        from src import filter as filt
        _throttle(client, "www.senado.gob.ar", arr.SENADO_THROTTLE_S)
        tax = filt.load_taxonomy(arr.TAXONOMY_ES, country=arr.TAXONOMY_COUNTRY)
        wl = arr.empty_watchlist()
        year = int(today[:4])
        page = client.post_form(arr.ACTAS, {"busqueda_actas[anio]": str(year),
                                            "busqueda_actas[titulo]": ""},
                                arr.FEED, "brief-senado-actas-{0}".format(year), archive=False)
        actas = [a for a in arr.parse_actas(page) if a["date"] > since]
        if not actas:
            if "detalleActa" not in page and "<tr>" not in page:
                raise ValueError("the actas listing has changed shape")
            log("ar: no Senate acta since {0}".format(since))
            return 0
        try:
            arr.pull_senators(conn, client, today)
        except (FetchError, ValueError) as exc:     # the acta names each senator anyway
            log("  [gap] ar: the sitting Senate not read: {0}".format(str(exc)[:100]))
        resolve = arr.HistoricRoster(client)
        n = 0
        for a in actas:
            if not a["exps"] and a["orders"]:
                exps, _read, _gaps = arr.orden_expedientes(conn, client, today, a["orders"], log=log)
                a = dict(a, exps=exps)
            for exp_key, number, origin, eyear, tipo in a["exps"]:
                if not conn.execute("SELECT 1 FROM ar_bills WHERE exp_key = ? AND title IS NOT NULL",
                                    (exp_key,)).fetchone():
                    arr.fetch_senate_expediente(conn, client, today, tax, wl, exp_key, number,
                                                origin, eyear, tipo, log)
            detail = None
            if a["has_detail"]:
                try:
                    detail = arr.parse_acta_detail(client.get_text(
                        arr.ACTA_DETAIL.format(a["acta_id"]), arr.FEED,
                        "senado-acta-{0}".format(a["acta_id"])))
                except FetchError as exc:            # not stored: the weekly reads it
                    log("  [gap] ar: acta {0} not read: {1}".format(a["acta_id"], str(exc)[:100]))
                    continue
                if not detail["votes"]:
                    log("  [gap] ar: acta {0}: no positions parsed".format(a["acta_id"]))
                    continue
            _areas, dropped = arr.store_division(conn, a, detail, tax, wl, today, resolve=resolve)
            if dropped:
                log("  [gap] ar: acta {0}: {1} unidentified senator(s)".format(a["acta_id"],
                                                                              len(dropped)))
            n += 1
        conn.commit()
        log("ar: {0} Senate acta(s) since {1}".format(n, since))
        return n

    @staticmethod
    def positions(conn, client, today, log=print, keys=None):
        return 0                      # they come with the acta


# --- Austria (21 October 2026, branch day-sweep-more) ---------------------------

AT_SITTINGS = 4          # plenary Tagesordnungen read a run (both chambers)
AT_DETAILS = 25          # history pages a run (the items on our ground the sittings took)


class AT:
    """The Parliament's Open Data (www.parlament.gv.at, CC BY 4.0, robots.txt
    asked through the guard, which also refuses the few hundred history pages
    it disallows): the Termine list for the window (filter 600, one POST, as
    src/agendas/at.py asks it for the days ahead), the Tagesordnung of each
    plenary sitting held in it (one HTML document each, parsed by
    src/agendas/at.parse_to into points and the item keys they print: '(620
    d.B.)' is 'XXVIII/I/620'), each point classified on its own words with
    config/taxonomy-atch.yaml and config/watchlist-at.yaml by key; then the
    history page of each item on our ground or watched (?json=TRUE), whose
    stages carry every vote taken on it by Klub, stored by the collector's
    own store_page. Klub votes: member positions are derived (X5), never
    named. The weekly's whole-period list (17 MB) is not read."""

    @staticmethod
    def collect(conn, client, since, today, log=print):
        import datetime
        import at_rollcalls as atr
        from src.agendas import at as at_agenda
        _throttle(client, atr.HOST, atr.THROTTLE_S)
        start = (datetime.date.fromisoformat(since) + datetime.timedelta(days=1)).isoformat()
        body = json.dumps({"GREMIUM": at_agenda.GREMIEN, "DATERANGE": [start, today]})
        entries = at_agenda.parse_termine(client.post_json(
            at_agenda.TERMINE, body, at_agenda.FEED, "brief-termine-{0}".format(start), timeout=120))
        plenary = [e for e in entries if (e.get("type") or "").startswith("Plenar")
                   and e["to_path"] and e["date"] and start <= e["date"] <= today]
        if not plenary:
            log("at: no plenary sitting since {0}".format(since))
            return 0
        tax = atr.filt.load_taxonomy(atr.TAXONOMY, country=atr.TAXONOMY_COUNTRY)
        wl = atr.empty_watchlist()
        wanted = {}
        for e in plenary[:AT_SITTINGS]:
            page = client.get_text(at_agenda.HOST + e["to_path"], at_agenda.FEED,
                                   "to-" + e["to_path"], archive=False)
            # A Bundesrat agenda prints the Nationalrat's documents ('590 d.B.'),
            # whose history pages carry the Bundesrat's votes too: keyed in the
            # legislative period, not under 'BR'.
            for pt in at_agenda.parse_to(page, dict(e, gp=atr.CURRENT_GP)):
                for ref in pt["refs"]:
                    res = atr.classify_item(tax, wl, ref, pt["title"])
                    if atr.on_our_ground(res.issue_areas) or res.watchlist_hits:
                        wanted.setdefault(ref, (pt["title"], res, e["gremium"]))
        n = 0
        for ref, (title, res, gremium) in list(wanted.items())[:AT_DETAILS]:
            chamber = "BR" if ref.startswith("BR/") else "NR"
            try:
                page = client.get_json(atr.DETAIL.format("/gegenstand/" + ref), atr.FEED,
                                       "detail-" + ref)
            except FetchError as exc:
                log("  [gap] at {0}: history page not read: {1}".format(ref, str(exc)[:100]))
                continue
            content = (page or {}).get("content") or {}
            own = atr.strip_tags(content.get("title")) if isinstance(content, dict) else None
            areas = atr.at_store.dumps(res.issue_areas)
            conn.execute(
                "INSERT OR IGNORE INTO at_items (item_key, gp, chamber, ityp, title, areas, "
                "matched_terms, tier, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?)",
                (ref, ref.split("/")[0], chamber, ref.split("/")[1] if "/" in ref else None,
                 own or title, areas,
                 atr.at_store.dumps((res.matched_terms or []) + (res.watchlist_hits or [])),
                 res.tier, today, today))
            atr.store_page(conn, ref, chamber, page, areas, today)
            n += 1
        conn.commit()
        recent = conn.execute("SELECT COUNT(*) FROM at_divisions WHERE substr(date,1,10) > ? "
                              "AND substr(date,1,10) <= ?", (since, today)).fetchone()[0]
        log("at: {0} plenary sitting(s) since {1}; {2} item(s) on our ground read, {3} vote(s) "
            "in the window".format(len(plenary), since, n, recent))
        return recent

    @staticmethod
    def positions(conn, client, today, log=print, keys=None):
        return 0                      # Klub votes come with the history page

# --- Slovakia (26 November 2026) -----------------------------------------------------

class SK:
    """The Národná rada's open data (www.nrsr.sk/opendata/, the only part of the
    site the Kancelária lets programs read since 21 October 2026): the term's
    sittings (General/Meetings, small) and, only when a sitting sat in the
    window, the term's vote list (Voting/Votings, about 3.2 MB, totals only),
    parsed, classified and stored by tools/sk_rollcalls.py's own functions.
    Chris, 26 November 2026: read Slovakia daily in sitting weeks, so a vote on
    a watched print (9/1439) is briefed the next morning, not the next Tuesday.

    A vote takes its print's areas, and a print's areas come mostly from its
    documents, which only the store holds: each weekly brief step writes
    data/vote-briefs/sk-parents.json (every print on our ground or watched,
    with its areas, terms and tier), and this reader seeds the scratch store
    from it. A watched print missing from it still gets its watchlist areas.

    No member positions: no source has published who voted how since
    20 October 2026 (docs/slovakia-scope.md), so positions() reads nothing
    and Slovakia is not in country_vote_brief.POSITIONS_LATER."""

    PARENTS = "sk-parents.json"

    @staticmethod
    def export(conn):
        """{bills: [...]} for the prints on our ground or watched, from the store."""
        wl = _watch("sk")
        bills = [dict(r) for r in conn.execute(
            "SELECT bill_key, term, tlac, type_name, title, delivered, areas, matched_terms, tier "
            "FROM sk_bills").fetchall()
            if _ground(r["areas"], r["bill_key"] in wl)]
        return {"bills": bills}

    @staticmethod
    def seed(conn, parents, today):
        for b in (parents or {}).get("bills") or []:
            conn.execute(
                "INSERT OR REPLACE INTO sk_bills (bill_key, term, tlac, type_name, title, delivered, "
                "areas, matched_terms, tier, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (b["bill_key"], b["term"], b["tlac"], b.get("type_name"), b.get("title"),
                 b.get("delivered"), b.get("areas"), b.get("matched_terms"), b.get("tier"),
                 today, today))

    @staticmethod
    def seed_watched(conn, today):
        """A watched print the parents file does not hold yet: its watchlist areas."""
        from src import sk_store
        for key, (areas, _why) in sk_store.watchlist().items():
            if conn.execute("SELECT 1 FROM sk_bills WHERE bill_key=?", (key,)).fetchone():
                continue
            term, _, tlac = key.partition("/")
            conn.execute(
                "INSERT INTO sk_bills (bill_key, term, tlac, areas, matched_terms, tier, first_seen, "
                "last_seen) VALUES (?,?,?,?,?,?,?,?)",
                (key, int(term), tlac, sk_store.dumps(sorted(areas)),
                 sk_store.dumps(["watch:" + key]), 2, today, today))

    @staticmethod
    def collect(conn, client, since, today, log=print, parents_dir=None):
        import sk_rollcalls as skr
        from src.agendas import sk as ag
        meetings = client.get_json(ag.MEETINGS, ag.FEED, "brief-meetings-term{0}".format(ag.TERM),
                                   archive=False)
        sat = [m for m in meetings or [] if ag.last_day(m) >= since]
        if not sat:
            log("sk: no sitting of the Národná rada since {0}; the vote list not read".format(since))
            return 0
        votings = client.get_json(ag.VOTINGS, skr.FEED, "brief-votings-term{0}".format(ag.TERM),
                                  timeout=120, archive=False)
        parents = load_parents("sk", parents_dir)
        if parents is None:
            log("  sk: no {0} yet (the weekly writes it); votes classified on their own words and "
                "the watchlist".format(SK.PARENTS))
        SK.seed(conn, parents, today)
        SK.seed_watched(conn, today)
        tax, wl = skr.load_taxonomy(), skr.empty_watchlist()
        n = 0
        for v in skr.parse_votings(votings):
            if v["term"] != ag.TERM or (v["date"] or "")[:10] < since:
                continue
            skr.store_division(conn, v, tax, wl, today)
            n += 1
        conn.commit()
        log("sk: {0} vote(s) since {1} at sitting(s) {2}".format(
            n, since, ", ".join(str(m.get("meetingNr")) for m in sat)))
        return n

    @staticmethod
    def positions(conn, client, today, log=print, keys=None):
        return 0                      # none published since 20 October 2026


def save_parents(cc, conn, directory=None):
    """Write data/vote-briefs/<cc>-parents.json from the store, for a reader
    that has an `export`. Returns the path, or None."""
    reader = READERS.get(cc)
    if reader is None or not hasattr(reader, "export"):
        return None
    got = reader.export(conn)
    path = parents_path(cc, directory)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(got, fh, ensure_ascii=False, indent=0, sort_keys=True)
        fh.write("\n")
    return path


def _watch(cc):
    """The country's watchlist keys (config/watchlist-<cc>.yaml), as strings."""
    from src import latam
    return {str(k) for k in latam.watchlist(cc)}


READERS = {"nl": NL, "pl": PL, "ch": CH, "br": BR, "it": IT, "de": DE, "ca": CA,
           "hu": HU, "fr": FR, "hr": HR, "be": BE, "ar": AR, "at": AT, "eu": EU, "sk": SK}


def urlencode(**kw):
    return urllib.parse.urlencode(kw)
