#!/usr/bin/env python3
"""Spain's regional deputies of the PREVIOUS legislatures (those that sat from January 2022 to each region's
current one), into esr_members marked current=0, and each stored regional speech's speaker linked to one
deputy (esr_speeches.person_id), 22 December 2026.

The regional speeches go back to 2022 (tools/esr_chamber.py), but esr_members held the current deputies only,
so a speaker of an earlier legislature matched no one. This reads, per region:

  * the parliament's own list of the earlier legislature where it takes the legislature as a parameter
    (Aragon, Castilla y Leon, Castilla-La Mancha, Canarias's API, Extremadura's four pages), or its Wayback
    copy from the earlier legislature where it takes none (Andalusia, 15 November 2025), with the parsers
    src/esr_members.py already has for the current list;
  * the Spanish (or Galician) Wikipedia's article on the earlier legislature (Madrid, Asturias, Galicia,
    the Basque Country, Navarre), likewise;
  * Wikidata: every P39 statement of the region's deputy position held at any time from 1 January 2022 to
    the start of the current legislature (thin for some regions, so it is joined to the others, not a fallback).

Rows are written with current=0 and source 'prev-own', 'prev-own-cc' (Common Crawl), 'prev-wiki' or 'prev-wikidata'; a key another source
stored (a deputy re-elected, under the same key) is left as it is, and the same source's row is refreshed. Nothing is deleted, and the weekly's own reads
(tools/esr_members.py) never make these rows current: they upsert their own keys only.

THE LINK (--link, offline): a speech's printed speaker, folded, against every stored deputy of its region
(current or not), under src/esr_members.match_party's rule: one's words all among the other's, at least two
in common, and exactly one person fitting; a speaker printed by two surnames alone is matched against full
lists only (a parliament's own, Wikipedia's), never Wikidata's, which may lack the real speaker. Only a speech with no person_id is given one; one that fits no
one, or two, keeps NULL. Speeches by the government's members (role 'government') are not linked.

    python3 tools/esr_members_prev.py                 # read every region's earlier rosters, store
    python3 tools/esr_members_prev.py --only es-ar    # one region
    python3 tools/esr_members_prev.py --link          # link speeches only (no network)
    python3 tools/esr_members_prev.py --dry-run       # read and print counts, store nothing
"""

from __future__ import annotations

import argparse
import datetime
import os
import re
import sys
from urllib.parse import quote, urlencode

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, es_regions_store, esr_members as esm  # noqa: E402
from src.http import FetchError  # noqa: E402

import esr_members as cur  # noqa: E402

FEED = esm.FEED
SINCE = "2022-01-01"

# region -> the earlier legislatures' own lists: (urls, parser, json?)
OWN = {
    "es-ar": ([("https://www.cortesaragon.es/Quienes-somos.2250.0.html?&no_cache=1"
                "&tx_t3comunicacion_pi3%5Bnumleg%5D=" + str(n)) for n in (11, 10)], lambda page: esm.parse_aragon(page, past=True), False),
    "es-cl": (["https://www.ccyl.es/Organizacion/DetalleGrupo?Legislatura=11&CodigoGrupoParlamentario=" + g
               for g in ("POPULAR", "SOCIALISTA", "VOX", "MIXTO")], esm.parse_castilla_leon, False),
    "es-cm": (["https://www.cortesclm.es/web2/paginas/resul_diputados.php?legislatura=10"],
              esm.parse_castilla_la_mancha, False),
    "es-cn": (["https://www.parcan.es/api/diputados/por_legislatura/10/?format=json"], esm.parse_canarias_api, True),
    "es-ex": (["https://www.asambleaex.es/dipslegis-11"] + ["https://www.asambleaex.es/dipslegis-11-ALTA-%d" % n
                                                            for n in (21, 41, 61)], esm.parse_extremadura, False),
    # The XII (2022-2026): the parliament's list takes no legislature, so its Wayback copy of 15 November 2025
    # (109 deputies), read with the current list's parser.
    "es-an": (["https://web.archive.org/web/20251115123329id_/https://www.parlamentodeandalucia.es/webdinamica/"
               "portal-web-parlamento/composicionyfuncionamiento/diputadosysenadores.do"], esm.parse_andalucia, False),
    # Catalonia's XIII (2021-2024): each group's composition history on the Parlament's own pages, every
    # deputy who sat, those who left too (22 December 2026: Basha Changue Canalejo, Ignacio Martín Blanco)
    "es-ct": (["https://www.parlament.cat/web/composicio/legislatures-anteriors/XIII-XIV-legislatura/historial-grups/"
               "index.html?p_codi=%d&p_mesa=S&p_ordre=GRUP_PARLAMENTARI&p_tipus=BIOGRAFIA" % c
               for c in (31, 35, 36, 37, 38, 39, 43, 52, 195)], esm.parse_catalunya_history, False),
    # The X (2019-2023): the parliament's list by group, its Wayback copy of 22 March 2023 (59 deputies)
    "es-ib": (["https://web.archive.org/web/20230322215703id_/https://www.parlamentib.es/Representants/"
               "Diputats.aspx?criteria=2"], esm.parse_balears, False),
}
# region -> (config file, parser): the parliament's own list as Common Crawl kept it, each copy its WARC record
# fetched by byte range (22 December 2026: Galicia's XI, the deputies who came in during the term too)
CC_OWN = {
    "es-ga": (os.path.join(ROOT, "config", "esr-ga-deputados-cc.json"), esm.parse_galicia),
}
# region -> (article, parser, wiki language): the earlier legislature's article
WIKI = {
    # A list: each article in turn. Madrid's XIII (the current one) for its deputies the own list lacks
    # (Carmona Osorio, Arce García: 22 December 2026)
    "es-md": [("XII Legislatura de la Asamblea de Madrid", esm.parse_wiki_pleno, "es"),
              ("Anexo:Diputados de la XIII legislatura de la Comunidad de Madrid", esm.parse_wiki_deputies_annex, "es"),
              ("Anexo:Diputados de la XII legislatura de la Comunidad de Madrid", esm.parse_wiki_deputies_annex, "es")],
    # Asturias: both legislatures' annexes too, every deputy who sat (González Vegas, Braña Santos, Venta Cueli
    # of the XII and Blanco Urizar of the XI were in no list: 22 December 2026)
    "es-as": [("XI Legislatura de la Junta General del Principado de Asturias", esm.parse_wiki_asturias, "es"),
              ("Anexo:Diputados de la XII legislatura de Asturias", esm.parse_wiki_deputies_annex, "es"),
              ("Anexo:Diputados de la XI legislatura de Asturias", esm.parse_wiki_deputies_annex, "es")],
    # and the XII's Spanish annex, one table with no heading, of deputies sitting now, those who came in since
    # the Galician list was made too (Grueira Fernández, Vázquez Suárez: 22 December 2026); its group column
    # is read as a logo, so only the names are kept
    "es-ga": [("Lista de deputados da XI Lexislatura do Parlamento de Galicia", esm.parse_wiki_galicia, "gl"),
              ("Anexo:Diputados de la XII legislatura de Galicia", lambda w: [
                  dict(r, grupo=None, party=None) for r in esm.parse_wiki_deputies_annex("== Diputados ==\n" + (w or ""))], "es")],
    "es-pv": ("Anexo:Parlamentarios de la XII legislatura del País Vasco", esm.parse_wiki_pais_vasco, "es"),
    # Navarra: the 2019 election's table, then both legislatures' annexes, every member who sat (Unzu Gárate,
    # Regúlez Álvarez came in during the X: 22 December 2026)
    "es-nc": [("Elecciones al Parlamento de Navarra de 2019", esm.parse_wiki_elected_table, "es"),   # a table
              ("Anexo:Parlamentarios forales de la X legislatura de Navarra",
               lambda w: esm.parse_wiki_deputies_annex(w, "Parlamentarios"), "es"),
              ("Anexo:Parlamentarios forales de la XI legislatura de Navarra",
               lambda w: esm.parse_wiki_deputies_annex(w, "Parlamentarios"), "es")],
    # The Balearics: both legislatures' annexes (Sanz Igual of the X, Gómez Estévez of the XI: no list had them)
    "es-ib": [("Anexo:Diputados de la X legislatura de las Islas Baleares", esm.parse_wiki_deputies_annex, "es"),
              ("Anexo:Diputados de la XI legislatura de las Islas Baleares", esm.parse_wiki_deputies_annex, "es")],
    "es-ri": ("Elecciones al Parlamento de La Rioja de 2019", esm.parse_wiki_elected_table, "es"),
    # with the XI's annex: those of this legislature who left (López Marcano, who died in March 2026)
    "es-cb": [("Anexo:Diputados de la X legislatura de Cantabria", esm.parse_wiki_deputies_annex, "es"),
              ("Anexo:Diputados de la XI legislatura de Cantabria", esm.parse_wiki_deputies_annex, "es")],
    # Every deputy of the legislature, those who left before its end too (22 December 2026): the own lists'
    # copies hold only those sitting on the day (Andalusia's XII: Rodríguez Tamayo, Mora Grande)
    # and the XI (2018-22), whose deputies asked the questions of early 2022 (Valpuesta Bermúdez, Barranco García)
    "es-an": [("Anexo:Diputados de la XII legislatura de Andalucía", esm.parse_wiki_deputies_annex, "es"),
              ("Anexo:Diputados de la XI legislatura de Andalucía", esm.parse_wiki_deputies_annex, "es")],
    # Extremadura's X (2019-23), XI (2023-25) and XII (since the election of 21 December 2025): speeches go
    # back to January 2022 (Rodríguez Lucero, Salazar Pachón of the X: 22 December 2026)
    "es-ex": [("Anexo:Diputados de la XI legislatura de Extremadura", esm.parse_wiki_deputies_annex, "es"),
              ("Anexo:Diputados de la X legislatura de Extremadura", esm.parse_wiki_deputies_annex, "es"),
              ("Anexo:Diputados de la XII legislatura de Extremadura", esm.parse_wiki_deputies_annex, "es")],
    "es-vc": ("Anexo:Diputados de la X legislatura de la Comunidad Valenciana", esm.parse_wiki_deputies_annex, "es"),
    # Canarias: the current legislature's annex, for its deputies who have left (the parliament's list holds
    # those sitting only)
    "es-cn": ("Anexo:Diputados de la XI legislatura de Canarias", esm.parse_wiki_deputies_annex, "es"),
    "es-cl": ("Anexo:Procuradores de la XI legislatura de Castilla y León",
              lambda w: esm.parse_wiki_deputies_annex(w, "Procuradores"), "es"),
}
# region -> (deputy position, first day of the current legislature); tools/esr_members.WIKIDATA's, and the
# regions it reads from their own lists.
WIKIDATA = dict(cur.WIKIDATA)
WIKIDATA.update({"es-ct": ("Q18714088", "2024-05-12"), "es-md": ("Q22998436", "2023-05-28"),
                 "es-mu": ("Q29996650", "2023-05-28"), "es-cm": ("Q22998723", "2023-05-28"),
                 "es-cn": ("Q58337991", "2023-05-28"), "es-cb": ("Q43183194", "2023-05-28")})


def wikidata_prev_query(position, since, before):
    """Every holder of a deputy position whose statement ran at any time from `since` to `before`."""
    return ("SELECT ?p ?pLabel ?gLabel ?ptyLabel WHERE {\n"
            " ?p p:P39 ?st . ?st ps:P39 wd:%s .\n"
            " OPTIONAL { ?st pq:P580 ?s } OPTIONAL { ?st pq:P582 ?e }\n"
            " OPTIONAL { ?st pq:P2937 ?t . OPTIONAL { ?t wdt:P580 ?ts } OPTIONAL { ?t wdt:P582 ?te } }\n"
            " FILTER(COALESCE(?s, ?ts) < \"%sT00:00:00Z\"^^xsd:dateTime &&\n"
            "        COALESCE(?e, ?te, \"2100-01-01T00:00:00Z\"^^xsd:dateTime) >= \"%sT00:00:00Z\"^^xsd:dateTime)\n"
            " OPTIONAL { ?st pq:P4100 ?g } OPTIONAL { ?p wdt:P102 ?pty }\n"
            " SERVICE wikibase:label { bd:serviceParam wikibase:language \"es,ca,eu,gl,en\". } }"
            % (position, before, since))


def read_region(client, region, log=print):
    """[(rows, source, url)] for one region: every source that answered; a failed one is logged."""
    out = []
    if region in OWN:
        urls, parse, is_json = OWN[region]
        rows, seen = [], set()
        for i, url in enumerate(urls):
            try:
                got = (parse(client.get_json(url, FEED, "%s-prev-own-%d" % (region, i))) if is_json
                       else parse(client.get_text(url, FEED, "%s-prev-own-%d" % (region, i),
                                                     fallback_encoding=cur.PAGE_FALLBACK)))
            except (FetchError, ValueError, TypeError) as e:
                log("  [gap] %s: %s earlier list %s: %s" % (FEED, region, url, str(e)[:100]))
                continue
            for r in got:
                if r["key"] not in seen:
                    seen.add(r["key"])
                    rows.append(r)
        out.append((rows, "prev-own", urls[0]))
    if region in CC_OWN:
        out.extend(read_cc_own(client, region, log))
    entries = WIKI.get(region, [])
    for i, (article, parse, lang) in enumerate(entries if isinstance(entries, list) else [entries]):
        api = cur.WIKI_API.replace("//es.", "//%s." % lang)
        url = api + "?" + urlencode([("action", "parse"), ("page", article), ("prop", "wikitext|revid"),
                                     ("format", "json"), ("formatversion", "2"), ("maxlag", "5")])
        page = "https://%s.wikipedia.org/wiki/" % lang + quote(article.replace(" ", "_"))
        try:
            p = (client.get_json(url, FEED, region + "-prev-wiki" + ("-%d" % i if i else "")) or {}).get("parse") or {}
            out.append((parse(p.get("wikitext") or ""), "prev-wiki", page))
        except FetchError as e:
            log("  [gap] %s: %s earlier article: %s" % (FEED, region, str(e)[:100]))
    if region in WIKIDATA:
        position, before = WIKIDATA[region]
        url = cur.SPARQL + "?format=json&query=" + quote(wikidata_prev_query(position, SINCE, before), safe="")
        try:
            out.append((esm.parse_wikidata(client.get_json(url, FEED, region + "-prev-wikidata")),
                        "prev-wikidata", "https://www.wikidata.org/wiki/" + position))
        except FetchError as e:
            log("  [gap] %s: %s Wikidata: %s" % (FEED, region, str(e)[:100]))
    return out


def read_cc_own(client, region, log=print):
    """[(rows, 'prev-own-cc', url)]: every Common Crawl copy of the region's own list, rows of all copies together
    (one deputy once). A copy that cannot be read is logged as a gap."""
    import json
    from src.ingest.prov_pe import Unreadable, warc_body
    path, parse = CC_OWN[region]
    with open(path, encoding="utf-8") as f:
        copies = json.load(f)["copies"]
    rows, seen = [], set()
    for i, c in enumerate(copies):
        end = int(c["offset"]) + int(c["length"]) - 1
        try:
            record = client._ranged(c["warc"], FEED, "%s-prev-own-cc-%d" % (region, i),
                                    "bytes={0}-{1}".format(c["offset"], end))
            got = parse(warc_body(record, c["url"]).decode("utf-8", "replace"))
        except (FetchError, Unreadable, OSError, ValueError) as e:
            log("  [gap] %s: %s Common Crawl copy %s: %s" % (FEED, region, c["timestamp"], str(e)[:100]))
            continue
        for r in got:
            if r["key"] not in seen:
                seen.add(r["key"])
                rows.append(r)
    # its own source: a deputy Wikipedia already lists keeps that row (ranked after prev-wiki), so one person's
    # speeches are not split between two keys; a deputy only Wikidata knew is now on a full list
    return [(rows, "prev-own-cc", copies[0]["url"])] if copies else []


def store_prev(conn, region, rows, source, url, today):
    """Insert rows as not current; a key already stored is left alone. Returns rows added."""
    n = 0
    for r in rows:
        had = conn.execute("SELECT source FROM esr_members WHERE region=? AND member_key=?",
                           (region, r["key"])).fetchone()
        if had is None:
            conn.execute(
                "INSERT INTO esr_members (region, member_key, name, party, grupo, source, source_url, current, "
                "first_seen, last_seen) VALUES (?,?,?,?,?,?,?,0,?,?)",
                (region, r["key"], r["name"], r.get("party"), r.get("grupo"), source, url, today, today))
            n += 1
        elif had[0] == source:
            # this run's own earlier row: refreshed (a name once stored garbled is corrected), still not current
            conn.execute("UPDATE esr_members SET name=?, party=?, grupo=?, source_url=?, last_seen=? "
                         "WHERE region=? AND member_key=? AND current=0",
                         (r["name"], r.get("party"), r.get("grupo"), url, today, region, r["key"]))
    return n


THIN = ("wikidata", "prev-wikidata")


# Other forms of a given name that one deputy is printed under (22 December 2026: Galicia's Diario prints
# JOSÉ RAMÓN GÓMEZ BESTEIRO, Wikipedia Xosé Ramón; MONTSE PRADO CORES is María Monserrat Prado Cores). Only
# given names: a surname is never changed, so two people of the same surnames stay two.
GIVEN = {"xose": "jose", "josep": "jose", "pepe": "jose", "xoan": "juan", "xan": "juan", "montse": "montserrat",
         "monserrat": "montserrat", "nacho": "ignacio", "xabier": "javier", "xavier": "javier", "jordi": "jorge",
         "pere": "pedro", "lluis": "luis", "miquel": "miguel", "paco": "francisco", "manolo": "manuel",
         "lola": "dolores", "concha": "concepcion", "charo": "rosario", "toni": "antonio", "quique": "enrique",
         "rafa": "rafael", "pili": "pilar", "chelo": "consuelo", "xesus": "jesus", "xurxo": "jorge",
         # the Basque Diario's Amaia Martínez Grisaleña is Wikipedia's María Amaya Martínez Grisaleña
         "amaya": "amaia"}


def _words(name):
    """A name's words, a given name in one form, an initial ('Oscar A. Fernandez Calle') left out."""
    return [GIVEN.get(w, w) for w in esm.words(name) if len(w.strip(".")) > 1]


def _one_person(names):
    """True when every name is the same person written more or less fully ('Ana González Cachero', 'Ana Isabel
    González Cachero'): each pair's words, one set within the other."""
    sets = [set(_words(n)) for n in names]
    return all(a <= b or b <= a for i, a in enumerate(sets) for b in sets[i + 1:])


def person_of(members, name, loose=True):
    """members [(name, key, current, source)] -> the one person's key fitting `name` (match_party's rule), a
    current row's key first, then a parliament's own; None when no one or two people fit."""
    asked = set(_words(name))
    said = _words(name)
    if len(said) == 2 and said[0] == said[1]:
        # The same surname twice (GÓMEZ GÓMEZ, CURBELO CURBELO): a full list's one name that has it twice
        fits = [m for m in members if m[3] not in THIN and _words(m[0]).count(said[0]) >= 2]
        if not fits or not _one_person([n for n, *_ in fits]):
            return None
        rank = {"own": 0, "prev-own": 1, "eswiki": 2, "prev-wiki": 3, "prev-own-cc": 3.5, "bulletin": 4}
        fits.sort(key=lambda f: (-int(f[2] or 0), rank.get(f[3], 9), f[1]))
        return fits[0][1]
    if len(asked) < 2:
        return None
    fits = []
    for row_name, key, current, source in members:
        have = set(_words(row_name))
        small, big = (asked, have) if len(asked) <= len(have) else (have, asked)
        if len(asked & have) >= 2 and small <= big:
            fits.append((row_name, key, current, source))
    if len(asked) == 2:
        # Surnames alone: only a parliament's or Wikipedia's full list, never Wikidata's thin one, where the
        # real speaker may be missing and another deputy of the same two surnames would take the speech.
        fits = [f for f in fits if f[3] not in THIN]
        if not fits and loose:
            # A list giving one surname only ('Covadonga Tomé' for TOMÉ NESTAL): the one two-word name whose
            # surname is the speaker's first, from a full list (22 December 2026, Asturias). Not a short form
            # whose fuller one is known ('Pablo González' is Pablo González Menéndez, never GONZÁLEZ VEGAS),
            # unless that fuller one is the speaker's own (Ana Pontón, Ana Belén Pontón Mondelo: PONTÓN MONDELO).
            first = _words(name)[0]
            sets = [set(_words(m[0])) for m in members]
            fits = [m for m, s in zip(members, sets) if m[3] not in THIN and len(s) == 2
                    and _words(m[0])[1] == first and not any(s < o and not asked <= o for o in sets)]
    if fits and not _one_person([n for n, *_ in fits]):
        # Two people share the words but not their order (JIMÉNEZ DÍAZ: Mario Jesús Jiménez Díaz, not María
        # Rocío Díaz Jiménez; DE MIGUEL PÉREZ: Irene de Miguel Pérez, not Luis Miguel Pérez Escanilla): the one
        # whose name ends in the speaker's words, in that order (22 December 2026)
        fits = [f for f in fits if _words(f[0])[-len(said):] == said]
    if not fits or not _one_person([n for n, *_ in fits]):
        return None
    rank = {"own": 0, "prev-own": 1, "eswiki": 2, "prev-wiki": 3, "prev-own-cc": 3.5, "bulletin": 4, "wikidata": 5,
            "prev-wikidata": 6}
    fits.sort(key=lambda f: (-int(f[2] or 0), rank.get(f[3], 9), f[1]))
    return fits[0][1]


def person_of_mended(members, name):
    """A name a PDF split inside a word ('OLA VE BALLARENA', 'ÁLV AREZ', 'UNZU GARA TE': Navarra's Diarios set
    some letter pairs apart): the two pieces joined, where one is of three letters or fewer, when exactly one
    such joining fits one person (22 December 2026)."""
    parts = name.split()
    keys = set()
    for i in range(len(parts) - 1):
        a, b = parts[i], parts[i + 1]
        if min(len(a), len(b)) > 3 or len(a) + len(b) < 5:
            continue
        key = person_of(members, " ".join(parts[:i] + [a + b] + parts[i + 2:]), loose=False)
        if key:
            keys.add(key)
    return keys.pop() if len(keys) == 1 else None


def link_speeches(conn, log=print):
    """Give each regional speech with no person_id the one deputy of its region its speaker fits. Returns
    {region: (speeches looked at, linked)}."""
    members = {}
    for region, name, key, current, source in conn.execute(
            "SELECT region, name, member_key, current, source FROM esr_members"):
        members.setdefault(region, []).append((name, key, current, source))
    out = {}
    rows = conn.execute("SELECT speech_id, doc_id, speaker FROM esr_speeches "
                        "WHERE person_id IS NULL AND COALESCE(role, '') <> 'government'").fetchall()
    cache = {}
    speakers = {("es-" + (doc or "").split(":", 1)[0], speaker) for _, doc, speaker in rows if speaker}
    loose = {}
    for region, speaker in speakers:
        if region in members:
            cache[(region, speaker)] = None
            if region == "es-pv":
                # Basque text puts the ergative on the last surname (MARTÍNEZ GRISALEÑAK, GIL VEGASEK). Tried
                # first: CARMELO BARRIO BAROJAK otherwise fits a short 'Carmelo Barrio' row, another key for him
                for cut in ("k", "ek"):
                    if not cache[(region, speaker)] and speaker[-len(cut):].lower() == cut:
                        cache[(region, speaker)] = person_of(members[region], speaker[:-len(cut)], loose=False)
            if not cache[(region, speaker)]:
                cache[(region, speaker)] = person_of(members[region], speaker, loose=False)
            if not cache[(region, speaker)]:
                cache[(region, speaker)] = person_of_mended(members[region], speaker)
            if not cache[(region, speaker)]:
                key = person_of(members[region], speaker)
                if key:
                    loose.setdefault((region, key), []).append(speaker)
    # A one-surname fit stands only when no other speaker of the region takes the same deputy
    # (GARCÍA GONZÁLEZ and GARCÍA RODRÍGUEZ cannot both be 'Sergio García'), but for a fuller form of the
    # same speaker (COVADONGA TOMÉ NESTAL beside TOMÉ NESTAL)
    taken = {}
    for (r, s), k in cache.items():
        if k:
            taken.setdefault((r, k), set()).add(s)
    for doc, speaker, pid in conn.execute(
            "SELECT DISTINCT doc_id, speaker, person_id FROM esr_speeches WHERE person_id IS NOT NULL"):
        taken.setdefault(("es-" + (doc or "").split(":", 1)[0], pid), set()).add(speaker or "")
    for (region, key), names in loose.items():
        if len(names) == 1 and _one_person([names[0]] + sorted(taken.get((region, key), ()))):
            cache[(region, names[0])] = key
    for sid, doc, speaker in rows:
        region = "es-" + (doc or "").split(":", 1)[0]
        if region not in members or not speaker:
            continue
        k = (region, speaker)
        seen, linked = out.get(region, (0, 0))
        if cache[k]:
            conn.execute("UPDATE esr_speeches SET person_id=? WHERE speech_id=? AND person_id IS NULL",
                         (cache[k], sid))
            linked += 1
        out[region] = (seen + 1, linked)
    conn.commit()
    for region in sorted(out):
        log("esr-members link %s: %d of %d speeches linked" % (region, out[region][1], out[region][0]))
    return out


def first_asker(asker):
    """The first named asker as 'Given Surnames': 'Díaz Varela, Noa Susana e Álvarez Martínez, Luis Manuel' ->
    'Noa Susana Díaz Varela'; 'Ortega Otero, Marina e 2 máis' -> 'Marina Ortega Otero'. A group or office
    has no person and fits no deputy."""
    first = (asker or "").split(";")[0].strip()
    first = re.sub(r"\s+(?:e|y|i)\s+\d+\s+(?:m[aá]is|m[aá]s|m[eé]s)\.?$", "", first, flags=re.I)
    first = re.split(r"\s+(?:e|y|i)\s+(?=[^,;]+,)", first, maxsplit=1)[0] if first.count(",") > 1 else first
    return esm.given_first(first) if first else ""


def ex_first_asker(asker):
    """Extremadura's askers as stored before 22 December 2026: the page's 'Surnames, Given; Surnames, Given' turned
    about at its first comma alone, so 'Vega Prieto, Soraya ;' became 'Soraya ; Vega Prieto'. The first asker is the
    given name before the first ';' and the surnames after the last ';' (up to a comma)."""
    parts = (asker or "").split(";")
    if len(parts) < 2 or not (" ;" in asker or "," in parts[-1]):
        return first_asker(asker)     # the reader's own form since then: 'Soraya Vega Prieto; Manuel Mejias Tapia'
    given, surnames = parts[0].strip(), parts[-1].split(",")[0].strip()
    return "{0} {1}".format(given, surnames) if given and surnames and "," not in given else first_asker(asker)


def link_questions(conn, log=print):
    """Give each regional question with no person_id its first asker's deputy, by person_of's strict rule (no
    one-surname fits). Returns {region: (questions looked at, linked)}."""
    members = {}
    for region, name, key, current, source in conn.execute(
            "SELECT region, name, member_key, current, source FROM esr_members"):
        members.setdefault(region, []).append((name, key, current, source))
    out, cache = {}, {}
    for qid, asker in conn.execute("SELECT question_id, asker FROM esr_questions WHERE person_id IS NULL").fetchall():
        region = "es-" + (qid or "").split(":", 1)[0]
        if region not in members:
            continue
        name = ex_first_asker(asker) if region == "es-ex" else first_asker(asker)
        if (region, name) not in cache:
            cache[(region, name)] = (person_of(members[region], name, loose=False)
                                     or person_of_mended(members[region], name)) if name else None
        seen, linked = out.get(region, (0, 0))
        if cache[(region, name)]:
            conn.execute("UPDATE esr_questions SET person_id=? WHERE question_id=? AND person_id IS NULL",
                         (cache[(region, name)], qid))
            linked += 1
        out[region] = (seen + 1, linked)
    conn.commit()
    for region in sorted(out):
        log("esr-members link %s: %d of %d questions linked" % (region, out[region][1], out[region][0]))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir")
    ap.add_argument("--only", help="comma-separated regions")
    ap.add_argument("--link", action="store_true", help="link speeches only (offline)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    conn = None if args.dry_run else es_regions_store.ensure_schema(db.init_db(db.connect(args.db)))
    gaps = 0
    if not args.link:
        client = cur.make_client(args.raw_dir)
        today = datetime.date.today().isoformat()
        regions = sorted(set(OWN) | set(CC_OWN) | set(WIKI) | set(WIKIDATA))
        if args.only:
            regions = [r for r in regions if r in args.only.split(",")]
        for region in regions:
            for rows, source, url in read_region(client, region, log=lambda m: print(m)):
                added = 0 if conn is None else store_prev(conn, region, rows, source, url, today)
                print("esr-members prev %s %s: %d read, %d added" % (region, source, len(rows), added))
                if not rows:
                    gaps += 1
            if conn is not None:
                conn.commit()
    if conn is not None:
        link_speeches(conn)
        link_questions(conn)
        conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
