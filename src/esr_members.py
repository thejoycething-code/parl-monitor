"""Spain's regional deputies and their parties, for the name plate of a clip whose
source gives the name only (4 December 2026: a Murcia clip from the Asamblea's
YouTube channel showed "Rubén Martínez Alpañez" with no party).

    from src import esr_members as esm
    rows = esm.parse_canarias(html)               # [{"key", "name", "grupo", "party"}]
    esm.store(conn, "es-cn", rows, "own", url, today)
    esm.party_of(conn, "es-mu", "Rubén Martínez Alpañez")   # 'VOX', or None

SOURCES (tools/esr_members.py reads them; each region's own list where it is
reachable, then the Spanish Wikipedia, then Wikidata):

  * OWN LISTS: the Parlamento de Canarias ("por grupo parlamentario") and the
    Parlament de Catalunya ("per circumscripció electoral"), both pages that
    group each deputy under the parliamentary group, with the parliament's own
    id. Murcia (firewall 400), Madrid (Sucuri), the Illes Balears (connection
    reset) and Castilla-La Mancha (robots.txt disallows /web2/) are not.
  * THE SPANISH WIKIPEDIA (Action API): Madrid's "XIII Legislatura de la
    Asamblea de Madrid", whose "Pleno" table gives every member with group and
    party. The other regions have no current-legislature list there.
  * THE OFFICIAL BULLETIN: the Junta Electoral's proclamation of the deputies
    elected, as the region's bulletin printed it (Murcia: BORM 14 June 2023,
    anuncio 3692, "se proclama electos a los siguientes candidatos", each name
    with its list). It is the list as elected: a deputy who has since left the
    group is corrected from config/esr-member-changes.yaml (a press-sourced
    note per deputy), and one who took a seat later is simply not matched.
    Castilla-La Mancha: the Junta Electoral's list of the 33 elected in the
    DOCM (16 June 2023, 2023/5411), whose robots.txt forbids every document:
    read once a month under Chris's override of 4 December 2026, that notice
    only.
  * WIKIDATA: every current P39 statement of the region's deputy position
    (no end, started in the current legislature), with the statement's P4100
    (parliamentary group) or the person's P102 (party). Thin on 4 December 2026
    (Murcia, Castilla-La Mancha and Canarias none), so a region read only from
    Wikidata may leave a deputy unmatched: the plate then shows the name only.

THE MATCH (party_of): the asked name and a current row's name, folded, one's
words all among the other's, at least two words in common, and exactly one
current row of the region fitting. A name that fits two rows, or none, gives
None: a wrong party on a plate is worse than none.
"""

from __future__ import annotations

import html as _html
import re
import unicodedata

FEED = "esr-members"
_PARTICLES = {"de", "del", "la", "las", "los", "y", "i", "e", "da", "do", "dos", "das"}

# Short party names as a plate shows them, from a group's or party's full name: the most specific first
# ("Agrupación Socialista Gomera" before "socialista"). A mixed group or a non-attached member gives None.
SHORT = (
    ("agrupacion socialista gomera", "ASG"),
    ("agrupacion herrena", "AHI"),
    ("nueva canarias", "NC-BC"),
    ("nacionalista canario", "CC"),
    ("coalicion canaria", "CC"),
    ("partido nacionalista vasco", "PNV"),
    ("eaj pnv", "PNV"),
    ("bildu", "EH Bildu"),
    ("bloque nacionalista galego", "BNG"),
    ("union del pueblo navarro", "UPN"),
    ("geroa bai", "Geroa Bai"),
    ("contigo", "Contigo-Zurekin"),
    ("zurekin", "Contigo-Zurekin"),
    ("candidatura d unitat popular", "CUP"),
    ("esquerra republicana", "ERC"),
    ("junts", "Junts"),
    ("comuns", "Comuns"),
    ("alianca catalana", "Aliança Catalana"),
    ("mes per mallorca", "Més per Mallorca"),
    ("mes per menorca", "Més per Menorca"),
    ("mas madrid", "Más Madrid"),
    ("vox", "VOX"),
    ("podemos", "Podemos"),
    ("sumar", "Sumar"),
    ("socialistes", "PSC"),
    ("partit dels socialistes", "PSC"),
    ("socialista de euskadi", "PSE-EE"),
    ("socialista de navarra", "PSN"),
    ("psoe", "PSOE"),
    ("socialista", "PSOE"),
    ("popular", "PP"),
    ("pp", "PP"),
    ("upn", "UPN"),
)
_NONE = ("mixto", "mixt", "no adscrit", "no adscrita", "no adscrito")


def fold(text):
    text = unicodedata.normalize("NFKD", str(text or ""))
    text = "".join(c for c in text if not unicodedata.combining(c)).casefold()
    text = re.sub(r"[‐-―\-'’.,()/·]", " ", text)
    return " ".join(text.split())


def words(name):
    return [w for w in fold(name).split() if w not in _PARTICLES]


def short_party(text):
    """'Grupo Parlamentario de VOX en Cataluña' -> 'VOX'; a mixed group or unknown -> None."""
    f = " %s " % fold(text)
    if not f.strip() or any(" %s " % n in f or f.strip().startswith(n) for n in _NONE):
        return None
    for key, short in SHORT:
        if " %s " % key in f:
            return short
    return None


def given_first(printed):
    """'González Alonso, Jana María' -> 'Jana María González Alonso'."""
    printed = " ".join(_html.unescape(printed or "").split())
    if "," in printed:
        surnames, given = printed.split(",", 1)
        return "%s %s" % (given.strip(), surnames.strip())
    return printed


def parse_canarias(page):
    """The Parlamento de Canarias's deputies by group (/composicion/diputados/busqueda_por_grupo_parlamentario/<n>/)."""
    rows, grupo = [], None
    for m in re.finditer(r'class="panel-heading"[^>]*>([^<]+)<|href="/composicion/diputados/diputado/(\d+)/">\s*([^<]+?)\s*</a>',
                         page or ""):
        if m.group(1):
            grupo = " ".join(_html.unescape(m.group(1)).split())
            continue
        if grupo is None:
            continue
        rows.append({"key": "parcan:" + m.group(2), "name": given_first(m.group(3)), "grupo": grupo,
                     "party": short_party(grupo)})
    return rows


_HONORIFIC = re.compile(r"^(?:(?:M\.\s*)?H\.|I\.|Hble\.|Molt\s+Hble\.)?\s*Sr[a]?\.\s*", re.I)


def parse_catalunya(page):
    """The Parlament de Catalunya's deputies by constituency and group (diputats per circumscripció)."""
    rows, seen, grupo = [], set(), None
    for m in re.finditer(r"<dt><span>([^<]+)</span></dt>|href=\"/web/composicio/diputats-fitxa/index\.html\?p_codi=(\d+)[^\"]*\">([^<]+)</a>",
                         page or ""):
        if m.group(1):
            grupo = " ".join(_html.unescape(m.group(1)).split())
            continue
        if grupo is None or m.group(2) in seen:
            continue
        seen.add(m.group(2))
        name = _HONORIFIC.sub("", " ".join(_html.unescape(m.group(3)).split()))
        rows.append({"key": "parlament:" + m.group(2), "name": name, "grupo": grupo, "party": short_party(grupo)})
    return rows


_LINK = re.compile(r"\[\[([^\]|]+)(?:\|([^\]]*))?\]\]")
_TEMPLATE = re.compile(r"\{\{[^{}]*\}\}")


def _link_text(cell):
    """The visible text of a wikitext cell's first link, templates dropped."""
    cell = _TEMPLATE.sub("", cell or "")
    m = _LINK.search(cell)
    if not m:
        return " ".join(re.sub(r"'''?", "", cell).split()), None
    return " ".join((m.group(2) or m.group(1)).split()), m.group(1).strip()


def parse_wiki_pleno(wikitext, heading="Pleno"):
    """A legislature article's members table (name | group | party), as the Spanish Wikipedia's
    "XIII Legislatura de la Asamblea de Madrid" prints it under "== Pleno ==" ."""
    m = re.search(r"^==+\s*%s\s*==+\s*$" % re.escape(heading), wikitext or "", re.M)
    if not m:
        return []
    body = wikitext[m.end():]
    end = re.search(r"^==[^=]", body, re.M)
    body = body[:end.start()] if end else body
    t0 = body.find("{|")
    t1 = body.find("|}", t0)
    if t0 < 0 or t1 < 0:
        return []
    rows = []
    for raw in body[t0:t1].split("\n|-")[1:]:
        cells = [c for c in re.split(r"\n\s*\||\|\|", "\n" + raw) if c.strip()]
        cells = [c for c in cells if not re.match(r"\s*bgcolor=", c.strip()) or "[[" in c]
        cells = [re.sub(r"^\s*(?:bgcolor|align|style)\s*=[^|]*\|", "", c) for c in cells]
        if len(cells) < 3:
            continue
        name, article = _link_text(cells[0])
        grupo, _ = _link_text(cells[1])
        party, _ = _link_text(cells[-1])
        if not name or not article:
            continue
        rows.append({"key": "eswiki:" + article.replace(" ", "_"), "name": name, "grupo": grupo,
                     "party": short_party(party) or short_party(grupo)})
    return rows


def wikidata_query(position, since):
    """Current holders of a regional deputy position (no end, started since `since`, or in a term that did)."""
    return ("SELECT ?p ?pLabel ?gLabel ?ptyLabel WHERE {\n"
            " ?p p:P39 ?st . ?st ps:P39 wd:%s . FILTER NOT EXISTS { ?st pq:P582 ?e }\n"
            " OPTIONAL { ?st pq:P580 ?s } OPTIONAL { ?st pq:P2937 ?t . ?t wdt:P580 ?ts }\n"
            " FILTER(COALESCE(?s, ?ts) >= \"%sT00:00:00Z\"^^xsd:dateTime)\n"
            " OPTIONAL { ?st pq:P4100 ?g } OPTIONAL { ?p wdt:P102 ?pty }\n"
            " SERVICE wikibase:label { bd:serviceParam wikibase:language \"es,ca,eu,gl,en\". } }"
            % (position, since))


def parse_wikidata(reply):
    """SPARQL rows -> one row per person; the group's short party first, else the party's when only one."""
    people = {}
    for b in ((reply or {}).get("results") or {}).get("bindings") or []:
        qid = ((b.get("p") or {}).get("value") or "").rsplit("/", 1)[-1]
        name = (b.get("pLabel") or {}).get("value") or ""
        if not re.fullmatch(r"Q\d+", qid) or not name or re.fullmatch(r"Q\d+", name):
            continue
        r = people.setdefault(qid, {"key": "wikidata:" + qid, "name": name, "groups": set(), "parties": set()})
        g = (b.get("gLabel") or {}).get("value")
        if g and not re.fullmatch(r"Q\d+", g):
            r["groups"].add(g)
        p = (b.get("ptyLabel") or {}).get("value")
        if p and short_party(p):
            r["parties"].add(short_party(p))
    rows = []
    for r in people.values():
        from_groups = {short_party(g) for g in r["groups"]} - {None}
        party = (from_groups.pop() if len(from_groups) == 1
                 else r["parties"].copy().pop() if len(r["parties"]) == 1 and not from_groups else None)
        rows.append({"key": r["key"], "name": r["name"], "grupo": "; ".join(sorted(r["groups"])) or None,
                     "party": party})
    return sorted(rows, key=lambda r: r["key"])


_PROCLAIMED = re.compile(r"\(\s*(\d{1,3})\s*\)\s*([^()\n]+?)\s*\(([^()\n]+)\)")


def title_name(printed):
    """'RUBEN MARTINEZ ALPAÑEZ' -> 'Ruben Martinez Alpañez'; 'MARIA DE LA CONCEPCION' keeps 'de la' small."""
    out = []
    for w in " ".join(printed.split()).split(" "):
        out.append(w.lower() if w.lower() in _PARTICLES else w[:1].upper() + w[1:].lower())
    return " ".join(out)


def parse_proclamation(text, key_prefix):
    """A Junta Electoral's proclamation of the elected, as a bulletin prints it: '(40) RUBEN MARTINEZ
    ALPAÑEZ (VOX)', numbered from 1, after 'se proclama electos'. Rows keyed `key_prefix:<n>`."""
    text = text or ""
    at = re.search(r"proclama[n]?\s+electo", text, re.I)
    if not at:
        return []
    rows, seen = [], set()
    for m in _PROCLAIMED.finditer(text, at.end()):
        n, name, lista = int(m.group(1)), m.group(2), m.group(3)
        if n in seen or n != len(seen) + 1 or not re.fullmatch(r"[A-ZÁÉÍÓÚÑÜÇ' .\-]+", name.strip()):
            break                                   # the list ends where the numbering does
        seen.add(n)
        rows.append({"key": "%s:%d" % (key_prefix, n), "name": title_name(name), "grupo": lista.strip(),
                     "party": short_party(lista)})
    return rows


_DOCM_LINE = re.compile(r"^\s*D\.(?:ª|a)?\s+(.+?)\s*\(([^()]+)\)\s*$", re.M)


def parse_docm_elected(text, key_prefix):
    """The Junta Electoral de Castilla-La Mancha's 'Relación de diputados que han obtenido escaño', as the DOCM
    printed it (16 June 2023, 2023/5411): 'D.ª Josefa Navarrete Pérez (PSOE)' by constituency, up to the
    'Resumen'. Rows keyed `key_prefix:<n>` in printed order."""
    text = text or ""
    at = re.search(r"Relaci[oó]n de diputados que han obtenido esca[nñ]o", text, re.I)
    if not at:
        return []
    end = re.search(r"\nResumen de los resultados", text[at.end():])
    part = text[at.end():at.end() + end.start()] if end else text[at.end():]
    return [{"key": "%s:%d" % (key_prefix, i), "name": " ".join(m.group(1).split()), "grupo": m.group(2).strip(),
             "party": short_party(m.group(2))}
            for i, m in enumerate(_DOCM_LINE.finditer(part), 1)]


def apply_changes(rows, changes):
    """Corrections since the source was printed: [{"name", "party" (None: no party on the plate)}, ...].
    A change matching no row, or two, is returned unapplied, so the caller can say so."""
    unapplied = []
    for ch in changes or []:
        asked = set(words(ch.get("name")))
        hits = [r for r in rows if len(asked) >= 2 and asked <= set(words(r["name"]))]
        if len(hits) != 1:
            unapplied.append(ch)
            continue
        hits[0]["party"] = short_party(ch["party"]) if ch.get("party") else None
        hits[0]["grupo"] = ch.get("grupo") or hits[0].get("grupo")
    return unapplied


def store(conn, region, rows, source, url, today):
    """Upsert a region's rows from one source; that source's rows not read today are no longer current."""
    for r in rows:
        conn.execute(
            "INSERT INTO esr_members (region, member_key, name, party, grupo, source, source_url, current, "
            "first_seen, last_seen) VALUES (?,?,?,?,?,?,?,1,?,?) ON CONFLICT(region, member_key) DO UPDATE SET "
            "name=excluded.name, party=excluded.party, grupo=excluded.grupo, source=excluded.source, "
            "source_url=excluded.source_url, current=1, last_seen=excluded.last_seen",
            (region, r["key"], r["name"], r["party"], r.get("grupo"), source, url, today, today))
    keys = [r["key"] for r in rows]
    conn.execute("UPDATE esr_members SET current=0 WHERE region=? AND source=? AND member_key NOT IN (%s)"
                 % ",".join("?" * len(keys)), [region, source] + keys)
    return len(rows)


def party_of(conn, region, name):
    """The short party of the one current deputy of `region` whose name fits `name`, else None."""
    if conn is None or not name:
        return None
    try:
        got = conn.execute("SELECT name, party FROM esr_members WHERE region=? AND current=1",
                           (region,)).fetchall()
    except Exception:                       # no table yet (a store before 4 December 2026)
        return None
    return match_party(got, name)


def match_party(got, name):
    """[(listed name, party)] and an asked name -> the one listed person's party under the rule above, else None."""
    asked = set(words(name))
    fits = []
    for row_name, party in got:
        have = set(words(row_name))
        small = asked if len(asked) <= len(have) else have
        if len(asked & have) >= 2 and small <= (have if small is asked else asked):
            fits.append((row_name, party))
    people = {fold(n) for n, _p in fits}
    if len(people) != 1:
        return None
    parties = {p for _n, p in fits if p}
    return parties.pop() if len(parties) == 1 else None
