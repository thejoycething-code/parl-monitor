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
import json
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


class Felicitas:
    """The two queries over a (robots-guarded) src/http client."""

    def __init__(self, client):
        self.client = client
        self.requests = 0
        if hasattr(client, "set_host_throttle"):
            client.set_host_throttle("www.parlament.hu", THROTTLE_S)

    def _post(self, query, params, body, slug):
        url = BASE + query + "?" + params
        self.requests += 1
        return self.client.post_json(url, json.dumps(body, ensure_ascii=False), FEED, slug)

    def votes(self, since, until, today):
        """Every vote from `since` to `until` (ISO dates), oldest first, paged."""
        out, page = [], 0
        while True:
            reply = self._post(LIST_QUERY, "page={0}&size={1}&order=idopont".format(
                page, PAGE_SIZE), list_body(since, until, today),
                "list-{0}-{1}-p{2}".format(since, until, page))
            got = rows(reply)
            out.extend(got)
            size = total_size(reply)
            page += 1
            if not got or size is None or len(out) >= size or page > 50:
                return out

    def voters(self, vote_id, value=None):
        """Every member's position on the vote (value None), or those who voted
        `value`: ([(p_azon, name, faction, word)], the reply's totalSize)."""
        reply = self._post(VOTERS_QUERY, "page=0&size=-1", voters_body(vote_id, value),
                           "voters-{0}-{1}".format(vote_id, (value or "all").lower()))
        return parse_voters(reply), total_size(reply)
