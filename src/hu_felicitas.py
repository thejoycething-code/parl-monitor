"""Hungary's recorded votes from the Országgyűlés's public website (13 November
2026): the JSON service behind www.parlament.hu/web/guest/szavazasok.

WHY. Since the 4 November weekly the W-API (src/hu_wapi.py) answers HTTP 401
to our access code (docs/api-notes.md, "Hungary: W-API 401"); the Office has
been asked to fix it. The rest of www.parlament.hu answers the Mac Mini
normally (the Office exempted its address from the CAPTCHA on 2 November;
robots.txt is `User-Agent: *` / `Disallow:`). The site's new votes pages are
filled by script from a JSON service, "felicitas", that needs no token: the
same lists any visitor's browser reads. Probed from the Mini on 13 November
2026 with Chris's go-ahead (two GETs of the page definitions, five POSTs of
the queries); the replies are tests/fixtures/hu/felicitas/.

THE QUERIES (POST, JSON body; paging and order in the URL):

    {BASE}szavazasok-registry/szavazasok-query-provider/szavazas-lista-query
        ?page=0&size=N&order=idopont
        {"pCiklus": 43, "hCiklusElejeLimit": "2026-05-09",
         "pIdoszakEleje": "2026-11-03", "pIdoszakVege": "2026-11-13",
         "pIdopont": "2026-11-13"}
      -> every vote in the range: id (a UUID), idopont (UTC, '...Z'),
         szavazasiMod, eredmeny, igen, nem, tartozkodas, szavazasOka (the
         outcome, as the W-API's <ok>), ciklus, and szavazasTargya (a nested
         table: the paper or sub-document voted on, 'T/961' or '961/2', its
         title and its sponsors).

    {BASE}szavazasok-registry/szavazasok-query-provider/
        szavazat-by-szavazas-and-tipus-list-query?page=0&size=-1
        {"pSzavazasId": "<id>", "pSzavazatErtek": "IGEN", "pFrakcioId": null}
      -> the members who voted that way: kepviseloId (the W-API's p_azon,
         'b007', '0032'), nev, frakcioNev, szavazatErtek ('Igen').

With pSzavazatErtek null the same query lists every member with their
position in szavazatTipus (szavazatErtek then reads 'Összesen'): 'Igen',
'Nem', 'Tartózkodás', 'Jelen, nem szavazott', 'Nem szavazott', 'Előre
bejelentett hiányzó' (measured from the Mini on 13 November 2026 on the final
vote on T/961: 199 rows, 115/38/4/9/23/10, matching the vote's header). The
parameter's other values (ELORE_BEJELENTETT_HIANYZO, NEM_SZAVAZOTT,
JELEN_NEM_SZAVAZOTT, NEM_ERTEKU_FRAKCIO_ELLENI_SZAVAZAT, ...) filter that
list; NEM_ERTEKU_FRAKCIO_ELLENI_SZAVAZAT is everyone who voted no or
abstained, not members breaking with their group, so it is not used. One
unfiltered call per vote reads all six positions.

Every reply is {metadata: {fields: [{name, ...}]}, groups, response: {page,
pageSize, totalSize, ...}, rows: [[...]]}; a row is a list in the fields'
order, and a nested table carries its own metadata and rows.

KEYS. A vote is stored on its timestamp in Budapest time, 'YYYY.MM.DD.HH:MM:SS',
the W-API's key (src/hu_store.py), converted from the service's UTC. A vote
the store already holds under a key a few hours away (the same day, motion and
tally) keeps its stored key: that guards against an offset this reader has
not yet seen measured against the W-API's own times.
"""

from __future__ import annotations

import datetime
import html.parser
import json
import re
from zoneinfo import ZoneInfo

BASE = "https://www.parlament.hu/felicitas/api/query/select/"
LIST_QUERY = "szavazasok-registry/szavazasok-query-provider/szavazas-lista-query"
VOTERS_QUERY = ("szavazasok-registry/szavazasok-query-provider/"
                "szavazat-by-szavazas-and-tipus-list-query")
FEED = "hu-felicitas"
THROTTLE_S = 2.0
PAGE_SIZE = 100
TERM = 43
TERM_START = "2026-05-09"
# Earlier terms (15 November 2026): the history drain reads their votes here
# while the W-API refuses our access code (tools/hu_felicitas.py --term N).
# (first day, last day), as src/history_plans.py's Hungary periods.
TERMS = {42: ("2022-05-02", "2026-05-08"), 41: ("2018-05-08", "2022-05-01"),
         40: ("2014-05-06", "2018-05-07"), 39: ("2010-05-14", "2014-05-05"),
         38: ("2006-05-16", "2010-05-13")}
BUDAPEST = ZoneInfo("Europe/Budapest")

# The positions the unfiltered list carries, as the store names them
# (src/hu_store.POSITIONS), and the vote's tally each must match.
TALLIED = (("igen", "yes"), ("nem", "no"), ("tartozkodott", "abstain"))


def rows(reply):
    """A query reply's rows as dicts, nested tables included."""
    if not isinstance(reply, dict):
        return []
    names = [f.get("name") for f in (reply.get("metadata") or {}).get("fields") or []]
    out = []
    for r in reply.get("rows") or []:
        d = {}
        for name, value in zip(names, r):
            if isinstance(value, dict) and "rows" in value:
                value = rows(value)
            d[name] = value
        out.append(d)
    return out


def total_size(reply):
    try:
        return int(((reply or {}).get("response") or {}).get("totalSize"))
    except (TypeError, ValueError):
        return None


def local_ts(utc):
    """'2026-11-03T12:35:18Z' -> '2026.11.03.13:35:18' (Budapest), or None."""
    try:
        t = datetime.datetime.strptime((utc or "").strip(), "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return None
    t = t.replace(tzinfo=datetime.timezone.utc).astimezone(BUDAPEST)
    return t.strftime("%Y.%m.%d.%H:%M:%S")


def _int(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def _t(v):
    return " ".join(str(v or "").replace("\xa0", " ").split())


def parse_vote(d):
    """One vote-list row -> the vote dict tools/hu_rollcalls.store_division
    takes, with `felicitas_id`; None when it has no time."""
    ts = local_ts(d.get("idopont"))
    if not ts:
        return None
    yes, no, abstain = _int(d.get("igen")), _int(d.get("nem")), _int(d.get("tartozkodas"))
    total = _int(d.get("osszesSzavazat"))
    if total is None and None not in (yes, no, abstain):
        total = yes + no + abstain
    motions = []
    for m in d.get("szavazasTargya") or []:
        by = []
        for b in m.get("iromanyBenyujto") or []:
            if isinstance(b, dict) and _t(b.get("benyujto")):
                by.append(_t(b.get("benyujto")))
        if not by and _t(m.get("kepviseloNeve")):
            by.append(_t(m.get("kepviseloNeve")))
        motions.append({"iromany": _t(m.get("iromanySzam")) or None,
                        "title": _t(m.get("iromanyCim")) or None,
                        "outcome": _t(d.get("szavazasOka")) or None, "by": by})
    return {"ts": ts, "date": "{0}-{1}-{2}".format(ts[0:4], ts[5:7], ts[8:10]),
            "time": ts[11:], "mode": _t(d.get("szavazasiMod")) or None,
            "yes": yes, "no": no, "abstain": abstain, "total": total,
            "result": _t(d.get("eredmeny")) or None, "note": _t(d.get("megjegyzes")) or None,
            "motions": motions, "felicitas_id": _t(d.get("id")) or None,
            "utc": _t(d.get("idopont"))}


def parse_voters(reply):
    """A voters reply -> [(p_azon, name, faction, the record's word)]; the
    word is szavazatTipus, the member's own position even in the unfiltered
    list, where szavazatErtek reads 'Összesen'."""
    out = []
    for d in rows(reply):
        out.append((_t(d.get("kepviseloId")) or None, _t(d.get("nev")),
                    _t(d.get("frakcioNev")) or None,
                    _t(d.get("szavazatTipus") or d.get("szavazatErtek"))))
    return out


def list_body(since, until, today, term=TERM, term_start=TERM_START):
    return {"pCiklus": term, "hCiklusElejeLimit": term_start, "pIdoszakEleje": since,
            "pIdoszakVege": until, "pIdopont": today}


def voters_body(vote_id, value):
    return {"pSzavazasId": vote_id, "pSzavazatErtek": value, "pFrakcioId": None}


class Challenged(ValueError):
    """The site answered its CAPTCHA page, not JSON. Never worked around: the
    object asks nothing more (13 December 2026, when the Mini's address changed
    and the Office's exemption no longer covered it)."""


class Felicitas:
    """The two queries over a (robots-guarded) src/http client."""

    def __init__(self, client):
        self.client = client
        self.requests = 0
        self.challenged = False
        if hasattr(client, "set_host_throttle"):
            client.set_host_throttle("www.parlament.hu", THROTTLE_S)

    def _post(self, query, params, body, slug):
        if self.challenged:
            raise Challenged("not asked: www.parlament.hu answered a CAPTCHA page this run")
        url = BASE + query + "?" + params
        self.requests += 1
        try:
            return self.client.post_json(url, json.dumps(body, ensure_ascii=False), FEED, slug)
        except json.JSONDecodeError as exc:
            if "captcha" not in (exc.doc or "")[:4096].lower():
                raise
            self.challenged = True
            raise Challenged("www.parlament.hu answered a CAPTCHA page (bot-management); "
                             "nothing more asked this run") from None

    def votes(self, since, until, today, term=TERM, term_start=TERM_START):
        """Every vote from `since` to `until` (ISO dates), oldest first, paged.
        self.listed_total is the size the service reported (more than were
        returned when the 50-page cap stopped the listing)."""
        out, page = [], 0
        self.listed_total = None
        while True:
            reply = self._post(LIST_QUERY, "page={0}&size={1}&order=idopont".format(
                page, PAGE_SIZE), list_body(since, until, today, term, term_start),
                "list-{0}-{1}-p{2}".format(since, until, page))
            got = rows(reply)
            out.extend(got)
            size = total_size(reply)
            self.listed_total = size
            page += 1
            if not got or size is None or len(out) >= size or page > 50:
                return out

    def voters(self, vote_id, value=None):
        """Every member's position on the vote (value None), or those who voted
        `value`: ([(p_azon, name, faction, word)], the reply's totalSize)."""
        reply = self._post(VOTERS_QUERY, "page=0&size=-1", voters_body(vote_id, value),
                           "voters-{0}-{1}".format(vote_id, (value or "all").lower()))
        return parse_voters(reply), total_size(reply)


# --- the rest of the record (15 November 2026) ----------------------------------
#
# Mapped from the Mini on 15 November 2026 (33 anonymous requests, Chris's
# "merge and fill other gaps"; replies in tests/fixtures/hu/felicitas/
# 2026-11-15/, README.md there names each query and body). Every member id is
# the W-API's p_azon; papers, sitting days, speeches and committees carry
# UUIDs. Times are UTC ('...Z'), dates are read in Budapest time.
#
#   papers     iromany-esemeny-benyujto-szerint-query  the term's papers in a
#              date range ({pMultiCiklus: [43], pMultiIdoszakEleje, ...Vege}),
#              newest first: iromanyId, iromanyNev 'K/1091', iromanyFotipus,
#              iromanyCime, benyujtasDatuma, benyujto [...], allapot
#   one paper  onallo-iromany-adatlap-for-intra-query  ({pId: iromanyId}):
#              type, character, procedure, status, text link
#              iromany-esemenyek-lista-query           its events, with the
#              speech number ('39/52', the W-API's form) and the vote's id
#   speeches   egy-kepviselo-felszolalasai-query        every speech in a date
#              range: sitting day number, speech number, the roles
#              (felszólalás, ülésvezetés, ...), the agenda items, the speaker
#              felszolalas-adatlap-query                one speech with its
#              full text (HTML) and the speaker's id and office
#   members    kepviselo-adatok-query_v2 / -frakcioja-query_v2 /
#              -valasztasi-adatok-query_v2              ({pId: p_azon}): name
#              and group, the group spells, the mandates of every term

SITE = "https://www.parlament.hu"
PAPERS_QUERY = ("iromanyadatok-iromany-registry/iromanyok-query-provider/"
                "iromany-esemeny-benyujto-szerint-query")
PAPER_QUERY = ("iromanyadatokonlyintra-registry/onallo-iromany-adatlap-for-intra-query-provider/"
               "onallo-iromany-adatlap-for-intra-query")
PAPER_EVENTS_QUERY = "iromanyexportok-registry/iromany-adatlap-query-provider/iromany-esemenyek-lista-query"
SPEECHES_QUERY = ("plenarisulesadatok-plenarisules-registry/plenaris-ules-adatok-query-provider/"
                  "egy-kepviselo-felszolalasai-query")
SPEECH_QUERY = ("plenarisulesadatok-plenarisules-registry/plenaris-ules-adatok-query-provider/"
                "felszolalas-adatlap-query")
MEMBER_QUERIES = {
    "details": "registry/kepviselo-query-provider/kepviselo-adatok-query_v2",
    "groups": "registry/kepviselo-query-provider/kepviselo-frakcioja-query_v2",
    "mandates": "registry/kepviselo-query-provider/kepviselo-valasztasi-adatok-query_v2",
}


def local_date(utc):
    """'2026-05-08T22:00:00Z' -> '2026-05-09' (Budapest), or None."""
    ts = local_ts(utc)
    return "{0}-{1}-{2}".format(ts[0:4], ts[5:7], ts[8:10]) if ts else None


def _utc(v):
    """The service's UTC times, with or without milliseconds -> '...Z' seconds."""
    v = _t(v)
    m = re.match(r"^(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(?:\.\d+)?Z$", v)
    return m.group(1) + "Z" if m else None


def _date_of(v):
    """A UTC time or a plain ISO date -> the Budapest date."""
    u = _utc(v)
    if u:
        return local_date(u)
    m = re.match(r"^(\d{4}-\d\d-\d\d)$", _t(v))
    return m.group(1) if m else None


def _submitters(items):
    out = []
    for b in items or []:
        if isinstance(b, dict) and _t(b.get("benyujto")):
            out.append(_t(b.get("benyujto")))
    return out


def parse_paper_row(d):
    """One papers-list row -> {paper_key, izon, kind, main_type, title,
    submitted_on, submitters, status, felicitas_id}; None without a number."""
    key = _t(d.get("iromanyNev"))
    if "/" not in key:
        return None
    return {"paper_key": key, "izon": key.split("/", 1)[1], "kind": key.split("/", 1)[0],
            "main_type": _t(d.get("iromanyFotipus")) or None,
            "title": _t(d.get("iromanyCime")) or None,
            "submitted_on": _date_of(d.get("benyujtasDatuma")),
            "submitters": _submitters(d.get("benyujto")),
            "status": _t(d.get("allapot")) or None, "felicitas_id": _t(d.get("iromanyId")) or None}


def parse_paper(header, events):
    """A paper's header and events replies -> the detail dict
    tools/hu_rollcalls.store_paper_detail takes (its keys, None where the
    service gives nothing: the gazette issue and the promulgation stay the
    gazette reader's)."""
    got = rows(header)
    if not got:
        return None
    h = got[0]
    key = _t(h.get("iromanyNev"))
    if "/" not in key:
        return None
    text = None
    for s in h.get("iromanyszoveg") or []:
        link = _t((s or {}).get("iromanyszovegLink"))
        if link:
            text = link if link.startswith("http") else SITE + link
            break
    last = re.search(r"/(\d+)\s*$", _t(h.get("utolsoModositoIromanySzam")))
    evs = []
    for n, e in enumerate(sorted(rows(events), key=lambda e: _t(e.get("esemenyIdeje"))), 1):
        evs.append({"seq": n, "date": _date_of(e.get("esemenyIdeje")),
                    "description": _t(e.get("esemenyfajtaNev")) or None,
                    "related": _t(e.get("kapcsolodoSzemelyOnalloBizottsag")) or None,
                    "note": _t(e.get("megjegyzes")) or None,
                    "speech": _t(e.get("felszolalasSzam")) or None})
    return {"paper_key": key, "izon": key.split("/", 1)[1], "title": _t(h.get("iromanyCim")) or None,
            "type": _t(h.get("tipus")) or None, "main_type": _t(h.get("fotipus")) or None,
            "character": _t(h.get("jelleg")) or None,
            "submitted_on": _date_of(h.get("benyujtasDatum")),
            "status": _t(h.get("allapot")) or None,
            "procedure": _t(h.get("targyalasiMod")) or None, "mk_issue": None,
            "promulgated_on": None, "promulgation_no": None, "addressee": None,
            "submitters": _submitters(h.get("benyujtok")), "text_url": text, "page_url": None,
            "last_sub": int(last.group(1)) if last else None, "events": evs}


def _first_int(v):
    m = re.match(r"\s*(\d+)", str(v or ""))
    return int(m.group(1)) if m else None


def parse_speech_row(d):
    """One speeches-list row -> {felicitas_id, day_id, day_no, date, seq,
    kinds, items, papers, member_id, name, has_text}; None without numbers.
    A row standing for several numbered speeches ('2 - 4 - 6 - 8', the chair's
    turns between them) keeps its first number."""
    day_no, seq = _int(d.get("ulesnapSorszama")), _first_int(d.get("felszolalasSorszama"))
    if day_no is None or seq is None:
        return None
    papers = []
    for p in d.get("onalloInditvanyok") or []:
        if isinstance(p, dict):
            k = _t(p.get("iromanySzama") or p.get("iromanyNev") or p.get("iromanyszam"))
            if k:
                papers.append(k)
    return {"felicitas_id": _t(d.get("felszolalasId")) or None,
            "day_id": _t(d.get("ulesnapId")) or None, "day_no": day_no,
            "date": _date_of(d.get("ulesnapKezdete")), "seq": seq,
            "kinds": [_t(x.get("esemenyfajtaNeve")) for x in d.get("szerepek") or []
                      if isinstance(x, dict) and _t(x.get("esemenyfajtaNeve"))],
            "items": [_t(x.get("esemenyfajtaNeve")) for x in d.get("napirendiPontok") or []
                      if isinstance(x, dict) and _t(x.get("esemenyfajtaNeve"))],
            "papers": papers, "member_id": _t(d.get("kepviseloId")) or None,
            "name": _t(d.get("kepviseloNev")) or None,
            "has_text": d.get("szovegMegjelenhet") is not False}


def html_paragraphs(html):
    """The speech's HTML -> its paragraphs as plain text, one per line."""
    import html as _html
    out = []
    for p in re.split(r"(?i)</p\s*>", html or ""):
        t = _t(_html.unescape(re.sub(r"<[^>]+>", " ", p)))
        if t:
            out.append(t)
    return "\n".join(out)


def parse_speech(reply):
    """One speech -> {text, member_id, name, party, position, kinds, papers}."""
    got = rows(reply)
    if not got:
        return None
    s = got[0]
    label = _t(s.get("felszolalo"))
    m = re.match(r"^(.*?)\s*\(([^()]+)\)\s*$", label)
    kinds, papers = [], []
    for k in s.get("felszolalasTipusa") or []:
        if not isinstance(k, dict):
            continue
        if _t(k.get("esemenyNeve")):
            kinds.append(_t(k.get("esemenyNeve")))
        for p in k.get("kapcsolodoIromanyok") or []:
            if isinstance(p, dict) and _t(p.get("iromanySzama")):
                papers.append(_t(p.get("iromanySzama")))
    return {"text": html_paragraphs(s.get("felszolalasSzovege")),
            "member_id": _t(s.get("felszolaloId")) or None,
            "name": m.group(1) if m else (label or None), "party": m.group(2) if m else None,
            "position": _t(s.get("tisztseg")) or None, "kinds": kinds, "papers": papers}


def parse_member(details, groups, mandates):
    """A member's three replies -> {'member_id', 'name', 'faction', 'active',
    'mandates': [...], 'groups': [...]} in src/hu_wapi.parse_mandates' shape."""
    from src import hu_wapi
    d = (rows(details) or [{}])[0]
    ms, gs = [], []
    for v in rows(mandates):
        ciklus = _t(v.get("ciklus") or v.get("cikus")) or None
        district = _t(v.get("valasztasiKerulet")) or None
        start = _date_of(v.get("mandatumKezdete"))
        if not (ciklus or start):
            continue
        ms.append({"ciklus": ciklus, "term": hu_wapi.term_number(ciklus),
                   "elected_on": _date_of(v.get("megvalasztasNapja")), "start": start,
                   "end": _date_of(v.get("mandatumVege")), "district": district,
                   "kind": hu_wapi.mandate_kind(district)})
    for g in rows(groups):
        group = _t(g.get("frakcioNev"))
        if not group:
            continue
        ciklus = _t(g.get("ciklus") or g.get("cikus")) or None
        gs.append({"ciklus": ciklus, "term": hu_wapi.term_number(ciklus), "group": group,
                   "start": _date_of(g.get("frakcioTagsagKezdete")),
                   "end": _date_of(g.get("frakcioTagsagVege"))})

    def order(x):
        return (x["start"] or "", x["ciklus"] or "")
    return {"member_id": _t(d.get("id")) or None, "name": _t(d.get("nev")) or None,
            "faction": _t(d.get("frakcioNev")) or None,
            "active": d.get("kepviseloAktivE"), "office": _t(d.get("allamiTisztseg")) or None,
            "mandates": sorted(ms, key=order), "groups": sorted(gs, key=order)}


class FelicitasRecord(Felicitas):
    """The papers, speeches and members queries, over the same client."""

    def _paged(self, query, body, slug, size=PAGE_SIZE, order=None, cap=50):
        out, page = [], 0
        while True:
            params = "page={0}&size={1}".format(page, size) + ("&order=" + order if order else "")
            reply = self._post(query, params, body, "{0}-p{1}".format(slug, page))
            got = rows(reply)
            out.extend(got)
            total = total_size(reply)
            page += 1
            if not got or total is None or len(out) >= total or page >= cap:
                return out

    def papers(self, since, until, term=TERM):
        return self._paged(PAPERS_QUERY, {"pMultiCiklus": [term], "pMultiIdoszakEleje": since,
                                          "pMultiIdoszakVege": until},
                           "papers-{0}-{1}".format(since, until))

    def paper(self, paper_id):
        header = self._post(PAPER_QUERY, "page=0&size=20", {"pId": paper_id},
                            "paper-{0}".format(paper_id))
        events = self._post(PAPER_EVENTS_QUERY, "page=0&size=-1", {"pId": paper_id},
                            "paper-events-{0}".format(paper_id))
        return parse_paper(header, events)

    def speeches(self, since, until, term=TERM):
        return self._paged(SPEECHES_QUERY, {"pMultiCiklus": [term], "pMultiIdoszakEleje": since,
                                            "pMultiIdoszakVege": until},
                           "speeches-{0}-{1}".format(since, until))

    def speech(self, speech_id):
        return parse_speech(self._post(SPEECH_QUERY, "page=0&size=20", {"pId": speech_id},
                                       "speech-{0}".format(speech_id)))

    def member(self, member_id):
        got = {name: self._post(q, "page=0&size=-1", {"pId": member_id},
                                "member-{0}-{1}".format(name, member_id))
               for name, q in MEMBER_QUERIES.items()}
        return parse_member(got["details"], got["groups"], got["mandates"])


# --- committees (15 November 2026) -------------------------------------------------
#
# Mapped from the Mini on 15 November 2026 (fixtures in tests/fixtures/hu/
# felicitas/2026-11-15/, branch claude/hu-felicitas-fixtures-3). The site has
# no page listing the committees: the list is the domain of the meeting
# invitations search's committee filter (768 bodies since 1990; the ones with
# UUID ids are the current term's, 40 on 15 November). Per committee:
#
#   bizottsag-mini-adatlap-query  type, the W-API's code ('43-002E' in
#                                 honlapUrl), active, main or sub-committee,
#                                 founding and end dates
#   bizottsag-tagjai-query        the seats: p_azon, name, office, group
#                                 (a sub-committee's list came back empty)
#   bizottsag-ulesei              the meetings held, newest first: date, number,
#                                 public or closed, length, the minutes' PDF
#
#   meghivo-szurt-for-www         the invitations in a date range, ids only
#   hivatalos-meghivo-html/<id>   one invitation as a small public HTML page
#                                 (GET; what the committee page itself loads):
#                                 committee and room (the two h2), date and
#                                 time (div.idopont), the agenda
#                                 (li.alpont-tartalom). The page ends with the
#                                 site's bot-management cookie script; it is
#                                 never run, only the markup is read.

COMMITTEES_URL = ("https://www.parlament.hu/felicitas/api/query/execute/DOMAINS/"
                  "bizottsagadatok-bizottsag-meghivo/meghivo-szurt-query-for-www/"
                  "domain-query-p-bizottsag")
COMMITTEE_BASE = "bizottsagadatok-bizottsag-registry/bizottsag-query-provider/"
COMMITTEE_QUERY = COMMITTEE_BASE + "bizottsag-mini-adatlap-query"
COMMITTEE_MEMBERS_QUERY = COMMITTEE_BASE + "bizottsag-tagjai-query"
COMMITTEE_MEETINGS_QUERY = COMMITTEE_BASE + "bizottsag-ulesei"
INVITATIONS_QUERY = "bizottsagadatok-bizottsag-meghivo/meghivo-queries/meghivo-szurt-for-www"
INVITATION_URL = ("https://www.parlament.hu/felicitas/api/query/resource/bizottsagadatok-"
                  "bizottsag-meghivo/hivatalos-meghivo-query-provider/hivatalos-meghivo-html/{0}")
MONTHS = {m: i + 1 for i, m in enumerate((
    "január", "február", "március", "április", "május", "június", "július", "augusztus",
    "szeptember", "október", "november", "december"))}
UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")


def parse_committee_list(reply):
    """The domain reply -> [(uuid, name)]: the current term's bodies only
    (earlier terms' committees carry numeric ids)."""
    out = []
    for r in (reply or {}).get("rows") or [] if isinstance(reply, dict) else []:
        if isinstance(r, list) and len(r) >= 2 and UUID.match(_t(r[0])):
            out.append((_t(r[0]), _t(r[1])))
    return out


def wapi_committee_id(honlap):
    """'43-002E' -> '002E' (the W-API's id); None when it is not one."""
    m = re.match(r"^\d+-([0-9A-Za-z]+)$", _t(honlap))
    return m.group(1) if m else None


def parse_committee(reply):
    """bizottsag-mini-adatlap-query -> {uuid, wapi_id, name, kind, main,
    active, code, created, ended}, or None."""
    got = rows(reply)
    if not got or not _t(got[0].get("bizottsagNev")):
        return None
    d = got[0]
    return {"uuid": _t(d.get("bizottsagId")) or None,
            "wapi_id": wapi_committee_id(d.get("honlapUrl")),
            "name": _t(d.get("bizottsagNev")), "kind": _t(d.get("bizottsagTipus")) or None,
            "main": d.get("nemAlbizottsag") is not False, "active": d.get("aktivBizottsag"),
            "code": _t(d.get("bizottsagAllandoKod")) or None,
            "created": _date_of(d.get("letrahozasDatuma")),
            "ended": _date_of(d.get("megszuntetesDatuma"))}


def parse_committee_members(reply):
    """bizottsag-tagjai-query -> [{member_id, name, faction, role}], the office
    verbatim ('elnök', 'alelnök', 'tag'). The site marks some names with a
    trailing '*' (a footnote); it is dropped from the name."""
    seats = []
    for d in rows(reply):
        for m in d.get("bizottsagiTagok") or []:
            name = _t(m.get("kepviseloNev")).rstrip("*").strip()
            mid = _t(m.get("kepviseloId")) or None
            if mid or name:
                seats.append({"member_id": mid, "name": name or None,
                              "faction": _t(m.get("frakcioNeve")) or None,
                              "role": _t(m.get("tisztsegNeve")) or None})
    return seats


def parse_committee_meetings(reply):
    """bizottsag-ulesei -> [{date, time, number, kind, url}] in Budapest time,
    the minutes' PDF as the url when there is one."""
    out = []
    for d in rows(reply):
        ts = local_ts(_utc(d.get("ulesDatuma")))
        if not ts:
            continue
        path = _t(d.get("jegyzokonyvPath"))
        out.append({"date": "{0}-{1}-{2}".format(ts[0:4], ts[5:7], ts[8:10]),
                    "time": ts[11:16], "number": _t(d.get("evenBeluliSorszam")) or None,
                    "kind": _t(d.get("ulesTipusa")) or None,
                    "url": (SITE + path) if path.startswith("/") else None})
    return out


class FelicitasCommittees(FelicitasRecord):
    """The committees' queries, over the same client."""

    def committees(self):
        self.requests += 1
        return parse_committee_list(self.client.post_json(
            COMMITTEES_URL, json.dumps({"states": {}}), FEED, "committees"))

    def _one(self, query, uuid, slug, params="page=0&size=-1"):
        return self._post(query, params, {"pId": uuid, "pEgyBizottsag": uuid,
                                          "pInputBizottsag": uuid},
                          "{0}-{1}".format(slug, uuid))

    def committee(self, uuid):
        return parse_committee(self._one(COMMITTEE_QUERY, uuid, "committee"))

    def committee_members(self, uuid):
        return parse_committee_members(self._one(COMMITTEE_MEMBERS_QUERY, uuid, "committee-members"))

    def committee_meetings(self, uuid):
        return parse_committee_meetings(self._one(
            COMMITTEE_MEETINGS_QUERY, uuid, "committee-meetings",
            params="page=0&size=20&order=-ulesDatuma"))


class _InvitationParser(html.parser.HTMLParser):
    """Collects the text of the invitation's marked parts. Script content is
    dropped (the site's cookie script is never run or read)."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []          # (tag, classes) of the open elements
        self.h2, self.idopont, self.footnote, self.modified, self.items = [], [], [], [], []
        self.item = None

    def _in(self, cls):
        return any(cls in c for _, c in self.stack)

    def handle_starttag(self, tag, attrs):
        classes = (dict(attrs).get("class") or "").split()
        if tag in ("br", "meta", "img", "hr", "input", "link"):
            return
        self.stack.append((tag, classes))
        if tag == "h2":
            self.h2.append([])
        if tag == "li" and "alpont-tartalom" in classes:
            self.item = []
        if tag == "div" and self.item is not None and self.item and self.item[-1] != "\n":
            self.item.append("\n")

    def handle_endtag(self, tag):
        while self.stack:
            t, classes = self.stack.pop()
            if t == "li" and "alpont-tartalom" in classes and self.item is not None:
                self.items.append(self.item)
                self.item = None
            if t == tag:
                break

    def handle_data(self, data):
        if any(t == "script" for t, _ in self.stack) or not self.stack:
            return
        if self._in("footnote-ct"):
            self.footnote.append(data)
        elif self._in("idopont"):
            self.idopont.append(data)
        elif self._in("utolso-modositas"):
            self.modified.append(data)
        elif self.stack[-1][0] == "h2" and self.h2:
            self.h2[-1].append(data)
        elif self.item is not None:
            self.item.append(data)


def invitation_when(text):
    """'2026. november 18-án (szerda) 9:00 órakor' -> ('2026-11-18', '09:00');
    (None, None) when it is not one."""
    t = _t(text).lower()
    m = re.search(r"(\d{4})\.\s*([a-záéíóöőúüű]+)\s+(\d{1,2})", t)
    if not m or m.group(2) not in MONTHS:
        return None, None
    date = "{0}-{1:02d}-{2:02d}".format(m.group(1), MONTHS[m.group(2)], int(m.group(3)))
    h = re.search(r"(\d{1,2})[:.](\d{2})\s*óra", t)
    return date, ("{0:0>2}:{1}".format(*h.groups()) if h else None)


def parse_invitation(page):
    """One invitation's HTML -> {committee, place, date, time, note, agenda,
    modified}; None when the page holds no invitation (a challenge page, an
    error)."""
    if not page or "hivatalos-meghivo" not in page:
        return None
    p = _InvitationParser()
    p.feed(page)
    p.close()
    date, time_ = invitation_when("".join(p.idopont))
    h2 = [_t("".join(x)) for x in p.h2]
    if not date or not h2 or not h2[0]:
        return None
    agenda = []
    for item in p.items:
        lines = [_t(x) for x in "".join(item).split("\n")]
        text = " ".join(x for x in lines if x)
        if text:
            agenda.append(text)
    m = re.search(r"(\d{4})\.\s*(\d{1,2})\.\s*(\d{1,2})\.", "".join(p.modified))
    return {"committee": h2[0], "place": h2[1] if len(h2) > 1 and h2[1] else None,
            "date": date, "time": time_, "note": _t("".join(p.footnote)) or None,
            "agenda": agenda,
            "modified": "{0}-{1:0>2}-{2:0>2}".format(*m.groups()) if m else None}


class FelicitasInvitations(FelicitasCommittees):
    """The committees' meeting invitations, over the same client."""

    def invitations(self, since, until, term=TERM):
        got = self._paged(INVITATIONS_QUERY, {"pCiklus": term, "pIdoszakEleje": since,
                                              "pIdoszakVege": until},
                          "invitations-{0}-{1}".format(since, until), size=50)
        return [_t(d.get("meghivoId")) for d in got if _t(d.get("meghivoId"))]

    def invitation(self, invitation_id):
        self.requests += 1
        return parse_invitation(self.client.get_text(INVITATION_URL.format(invitation_id), FEED,
                                                     "invitation-{0}".format(invitation_id)))
