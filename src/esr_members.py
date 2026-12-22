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
    ("regionalista de cantabria", "PRC"),
    ("chunta aragonesista", "CHA"),
    ("aragon teruel existe", "Teruel Existe"),
    ("teruel existe", "Teruel Existe"),
    ("agrupacion herrena", "AHI"),
    ("nueva canarias", "NC-BC"),
    ("nacionalista canario", "CC"),
    ("coalicion canaria", "CC"),
    ("partido nacionalista vasco", "PNV"),
    ("ea nv", "PNV"),
    ("sv es", "PSE-EE"),
    ("psdeg", "PSOE"),
    ("democracia ourensana", "DO"),
    ("foro asturias", "Foro"),
    ("foro", "Foro"),
    ("cn zn", "Contigo-Zurekin"),
    ("gbai", "Geroa Bai"),
    ("psn", "PSN"),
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
    ("izquierda unida", "IU"),
    ("convocatoria por asturies", "IU"),
    ("convocatoria por asturias", "IU"),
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


# --- the parliaments' own lists, scoped 11 December 2026 (docs/spain-regions-scope.md, "Members, votes,
# speeches and questions"); samples in tests/fixtures/es_regions_scope/<code>-roster.* ---------------------

# Group initials as the regional lists print them ('(GPS)', 'GPPCA', 'GPVOX') -> the plate's short party.
INITIALS = {"GPP": "PP", "GPPCA": "PP", "GPPCYL": "PP", "GPPEX": "PP", "GPS": "PSOE", "GPSOE": "PSOE",
            "GPSOCIALISTA": "PSOE", "GPV": "VOX", "GPVA": "VOX", "GPVOX": "VOX", "GPPORA": "Por Andalucía",
            "GPAA": "Adelante Andalucía", "GPCHA": "CHA", "GPPAR": "PAR", "GPTE": "Teruel Existe"}


def short_initials(text):
    key = re.sub(r"[^A-Z]", "", fold(text).upper())
    if not key:
        return None
    if key in INITIALS:
        return INITIALS[key]
    return "VOX" if "VOX" in key else short_party(text)


def _clean(text):
    return " ".join(_html.unescape(re.sub(r"<[^>]+>", " ", text or "")).split())


def parse_canarias_api(rows):
    """www.parcan.es/api/diputados/por_legislatura/<n>/?format=json: the sitting deputies (no baja_cargo)."""
    out = []
    for r in rows or []:
        if r.get("baja_cargo"):
            continue
        name = " ".join(x for x in (r.get("nombre"), r.get("apellido1"), r.get("apellido2")) if x)
        grupo = r.get("grupo") or r.get("alias_grupo")
        out.append({"key": "parcan:%s" % r.get("miembro"), "name": " ".join(name.split()), "grupo": grupo,
                    "party": short_party(r.get("alias_grupo") or "") or short_party(grupo or "")})
    return out


def parse_andalucia(page):
    """diputadosysenadores.do: each deputy's card ('Aguilar Román, José Aurelio' then '(GPS)'); the list of
    resignations after 'Listado de renuncias' is left out."""
    page = page or ""
    cut = page.find("Listado de renuncias")
    if cut > 0:
        page = page[:cut]
    rows, seen = [], set()
    for m in re.finditer(r'diputadosysenadores\.do\?codmie=(\d+)[^"]*"[^>]*>([^<]+)</a>\s*(?:<br\s*/?>)?\s*\(([^)]+)\)',
                         page):
        if m.group(1) in seen:
            continue
        seen.add(m.group(1))
        rows.append({"key": "parlamentodeandalucia:" + m.group(1), "name": given_first(_clean(m.group(2))),
                     "grupo": m.group(3).strip(), "party": short_initials(m.group(3))})
    return rows


def parse_aragon(page, past=False):
    """Quienes-somos (numleg=12): each card's name (uiddip) and '(GPPCA)' after any office; members whose
    card says they left (a closing date instead of 'Actualidad') are left out, unless `past` (an earlier
    legislature's list, where every card has its closing date)."""
    rows, seen = [], set()
    for m in re.finditer(r'uiddip%5D=(\d+)" target="_self">([^<]+)</a></h4><span>(.*?)</span>', page or "", re.S):
        if m.group(1) in seen or not (past or "Actualidad" in m.group(3)):
            continue
        seen.add(m.group(1))
        g = re.search(r"\(([A-Z][A-Za-z\-]*)\)", m.group(3))
        grupo = g.group(1) if g else _clean(m.group(3).split("<h6", 1)[0]) or None
        party = (short_initials(grupo) if g else short_party((grupo or "").replace("G.P.", "Grupo Parlamentario")))
        rows.append({"key": "cortesaragon:" + m.group(1), "name": _clean(m.group(2)), "grupo": grupo,
                     "party": party})
    return rows


def parse_cantabria(page):
    """pleno-del-parlamento-de-cantabria?page=N: name ('Alonso Venero, Juan José'), 'Diputado', party logo's alt."""
    rows = []
    for m in re.finditer(r'href="/informacion-general/composicion/([a-z0-9-]+)">([^<]+)</a></p>\s*<p><span class="label '
                         r'label-success">Diputad[oa]</span></p>(.*?)</div>', page or "", re.S):
        alt = re.search(r'alt="([^"]+)"', m.group(3))
        grupo = alt.group(1) if alt else None
        rows.append({"key": "parlamento-cantabria:" + m.group(1), "name": given_first(_clean(m.group(2))),
                     "grupo": grupo, "party": short_party(grupo or "")})
    return rows


def parse_castilla_leon(page):
    """/Organizacion/DetalleGrupo?Legislatura=12&CodigoGrupoParlamentario=X: the group's procuradores."""
    title = re.search(r"<title>(.*?)</title>", page or "", re.S)
    grupo = _clean(title.group(1)).split(":", 1)[-1].strip() if title else None
    grupo = re.sub(r"\s+en las Cortes de Castilla y Le.n$", "", grupo or "") or None
    rows = []
    for m in re.finditer(r'CodigoPersona=(\w+)".*?cc_org_ProcuradorNombre">([^<]*)</span>.*?'
                         r'cc_org_ProcuradorApellidos"><strong>([^<]*)</strong>', page or "", re.S):
        rows.append({"key": "ccyl:" + m.group(1), "name": _clean(m.group(2) + " " + m.group(3)), "grupo": grupo,
                     "party": short_party(grupo or "")})
    return rows


def parse_castilla_la_mancha(page):
    """resul_diputados.php?legislatura=11: name, province, legislature, group initials per row."""
    rows = []
    for m in re.finditer(r"abrirventana\((\d+),\s*(\d+)\);\">([^<]+)</a>.*?</tr>", page or "", re.S):
        cells = re.findall(r"<td[^>]*>(.*?)</td>", m.group(0), re.S)
        grupo = _clean(cells[-1]).replace("\xa0", " ").strip() if cells else None
        rows.append({"key": "cortesclm:" + m.group(1), "name": given_first(_clean(m.group(3))), "grupo": grupo,
                     "party": short_initials(grupo) if grupo else None})
    return rows


def parse_extremadura(page):
    """dipslegis[-12-ALTA-N]: 'verdiputado-392' name, then 'Grupo Parlamentario ... PROVINCE'."""
    rows = []
    for m in re.finditer(r'href="verdiputado-(\d+)">([^<]+)</a>\s*<p class="pn-normal">([^<]*)</p>', page or ""):
        grupo = re.sub(r"\s+(BADAJOZ|C.CERES)\s*$", "", _clean(m.group(3))) or None
        rows.append({"key": "asambleaex:" + m.group(1), "name": given_first(_clean(m.group(2))), "grupo": grupo,
                     "party": short_party(grupo or "")})
    return rows


def parse_la_rioja(page):
    """composicion-y-organos/diputados: each group's <h2> then its deputies' links."""
    rows, grupo = [], None
    for m in re.finditer(r"<h2>([^<]+)</h2>|href=\"https://www\.parlamento-larioja\.org/composicion-y-organos/"
                         r"legislatura-\d+/diputados/([a-z0-9-]+)\">([^<]+)</a>", page or ""):
        if m.group(1):
            grupo = _clean(m.group(1))
            continue
        if grupo is None:
            continue
        rows.append({"key": "parlamento-larioja:" + m.group(2), "name": _clean(m.group(3)), "grupo": grupo,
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


def parse_catalunya_history(page):
    """A group's composition history in an earlier legislature (legislatures-anteriors/.../historial-grups):
    everyone who sat in it, those who left too; the group from the page's heading."""
    head = re.search(r"Historial de la composici[oó]:\s*([^<]+)<", page or "")
    grupo = " ".join(_html.unescape(head.group(1)).split()) if head else None
    rows, seen = [], set()
    for code, text in re.findall(r'href="/web/composicio/diputats-fitxa/index\.html\?p_codi=(\d+)[^"]*"[^>]*>([^<]+)</a>',
                                 page or ""):
        if code in seen:
            continue
        seen.add(code)
        name = _HONORIFIC.sub("", " ".join(_html.unescape(text).split()))
        rows.append({"key": "parlament:" + code, "name": name, "grupo": grupo, "party": short_party(grupo or "")})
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


_SORTNAME = re.compile(r"\{\{\s*Sortname\s*\|([^|}]*)\|([^|}]*)[^}]*\}\}", re.I)


_FILE_LINK = re.compile(r"\[\[(?:Archivo|File|Imagen|Ficheiro|Fitxer):[^\]]*\]\]", re.I)


def _wiki_rows(table):
    """A wikitable's data rows, each a list of its cells (style prefixes dropped)."""
    out = []
    for raw in table.split("\n|-")[1:]:
        lines = [ln for ln in raw.split("\n") if ln.startswith("|") and not ln.startswith(("|}", "|+"))]
        cells = []
        for ln in lines:
            for c in ln[1:].split("||"):
                c = re.sub(r'^\s*(?:(?:bgcolor|align|style|scope|colspan|rowspan|width)\s*=\s*"?[^|"]*"?\s*)+\|', "", c)
                cells.append(c.strip())
        if cells:
            out.append(cells)
    return out


def _wiki_person(cell):
    """(name, article or None) of a member cell: a link, a {{Sortname}} or plain text."""
    m = _SORTNAME.search(cell or "")
    if m:
        return " ".join(("%s %s" % (m.group(1), m.group(2))).split()), None
    name, article = _link_text(cell)
    name = re.sub(r"<[^>]+>", "", name).strip()
    return name, article


def _wiki_key(prefix, name, article):
    return prefix + (article or fold(name)).replace(" ", "_")


def _section(wikitext, heading):
    m = re.search(r"^==+\s*%s\s*==+\s*$" % heading, wikitext or "", re.M)
    if not m:
        return ""
    body = wikitext[m.end():]
    end = re.search(r"^==[^=]", body, re.M)
    return body[:end.start()] if end else body


def parse_wiki_asturias(wikitext):
    """"XII Legislatura de la Junta General del Principado de Asturias", "== Diputados ==": name |
    circunscripcion | colour | party | group | took seat | left | notes. A row with a leaving date is gone."""
    body = _section(wikitext, "Diputados")
    t0 = body.find("{|")
    rows, seen = [], set()
    if t0 < 0:
        return rows
    for cells in _wiki_rows(body[t0:body.find("\n|}", t0)]):
        if len(cells) < 6:
            continue
        name, article = _wiki_person(cells[0])
        if not name or not re.search(r"[a-zá-ú]", name):
            continue
        if len(cells) > 6 and "{{" in cells[6]:          # Abandonó has a date
            continue
        key = _wiki_key("eswiki:", name, article)
        if key in seen:
            continue
        seen.add(key)
        party, target = _link_text(_FILE_LINK.sub("", cells[3]))
        grupo, _ = _link_text(cells[4])
        rows.append({"key": key, "name": name, "grupo": grupo or None,
                     "party": short_party(party) or short_party(target) or short_party(grupo)})
    return rows


def parse_wiki_pais_vasco(wikitext):
    """"Anexo:Parlamentarios de la XIII legislatura del Pais Vasco": the table captioned "activos/as";
    name ("Surname, Forename") | colour | group | colour | party | circunscripcion | alta | notes."""
    i = (wikitext or "").find("activos/as")
    if i < 0:
        return []
    t0 = wikitext.rfind("{|", 0, i)
    t1 = wikitext.find("\n|}", i)
    rows, seen = [], set()
    for cells in _wiki_rows(wikitext[t0:t1]):
        cells = [c for c in cells if c]
        if len(cells) < 3:
            continue
        name, article = _wiki_person(cells[0])
        name = given_first(name)
        if not name or not article:
            continue
        key = _wiki_key("eswiki:", name, article)
        if key in seen:
            continue
        seen.add(key)
        grupo, _ = _link_text(cells[1])
        party, target = _link_text(_FILE_LINK.sub("", cells[2]))
        rows.append({"key": key, "name": name, "grupo": grupo or None,
                     "party": short_party(party) or short_party(target) or short_party(grupo)})
    return rows


_PARTY_LABEL = re.compile(r"'''\[\[([^\]|]+)(?:\|([^\]]*))?\]\]'''")


def _parse_party_lists(body, prefix, bullet):
    """Party rows whose label is '''[[...|PARTY]]''' followed by bulleted names (an election's elected)."""
    rows, seen, party = [], set(), None
    for ln in body.split("\n"):
        s = ln.lstrip()
        if s.startswith("|<small>"):
            s = s[len("|<small>"):]
        if not s.startswith(bullet):
            m = _PARTY_LABEL.search(ln)
            if m:
                party = (m.group(2) or m.group(1)).strip()
            continue
        if not party:
            continue
        name, article = _wiki_person(s[1:].replace("'''", ""))
        if not name:
            continue
        key = _wiki_key(prefix, name, article)
        if key in seen:
            continue
        seen.add(key)
        rows.append({"key": key, "name": name, "grupo": party, "party": short_party(party) or party})
    return rows


def parse_wiki_galicia(wikitext):
    """Galician Wikipedia "Lista de deputados da XII Lexislatura do Parlamento de Galicia": the elected of
    2024 by party and province (no later replacements; config/esr-member-changes.yaml corrects)."""
    return _parse_party_lists(_section(wikitext, "Deputados elixidos"), "glwiki:", "*")


def parse_wiki_elected_table(wikitext):
    """An election article's "== Diputados electos ==" as a table (Navarra 2019): N.º | name | colour |
    {{co|k}}LIST. The list's short name is the party."""
    body = _section(wikitext, "Diputados electos")
    t0 = body.find("{|")
    rows, seen = [], set()
    if t0 < 0:
        return rows
    for cells in _wiki_rows(body[t0:body.find("\n|}", t0)]):
        if len(cells) < 3:
            continue
        name, article = _wiki_person(cells[1])
        if not name or not re.search(r"[a-zá-ú]", name):
            continue
        key = _wiki_key("eswiki:", name, article)
        if key in seen:
            continue
        seen.add(key)
        lista = (_link_text(cells[-1])[0] if "[[" in cells[-1] else
                 re.sub(r"\{\{[^}]*\}\}", "", cells[-1]).strip()) or None
        rows.append({"key": key, "name": name, "grupo": lista, "party": short_party(lista or "") or lista})
    return rows


def parse_wiki_deputies_annex(wikitext, heading="Diputados"):
    """"Anexo:Diputados de la X legislatura de Cantabria", "== Diputados ==": every deputy of the legislature,
    'Surname, Forename' linked to the article | colour | party link | took seat | left. Castilla y León's
    annexes head it "Procuradores"."""
    body = _section(wikitext, heading)
    t0 = body.find("{|")
    rows, seen = [], set()
    if t0 < 0:
        return rows
    for cells in _wiki_rows(body[t0:body.find("\n|}", t0)]):
        if len(cells) < 3:
            continue
        name, article = _wiki_person(cells[0])
        name = given_first(name)
        if not name or not article:
            continue
        key = _wiki_key("eswiki:", name, article)
        if key in seen:
            continue
        seen.add(key)
        party = next((_link_text(c)[0] for c in cells[1:] if "[[" in c), None)
        rows.append({"key": key, "name": name, "grupo": party or None, "party": short_party(party or "") or party})
    return rows


def parse_wiki_navarra(wikitext):
    """"Elecciones al Parlamento de Navarra de 2023", "== Diputados electos ==": the elected by list."""
    return _parse_party_lists(_section(wikitext, "Diputados electos"), "eswiki:", "#")


_IB_ITEM = re.compile(r"<h2>([^<]+)</h2>|showDiputado\('(\d+)','[^']*','([^']*)','([^']*)'\)")


def _title_surnames(caps):
    """'SUÁREZ I GENOVARD' -> 'Suárez i Genovard'; 'DE LAS HERAS' -> 'de las Heras'."""
    out = []
    for w in caps.split():
        lw = w.lower()
        out.append(lw if lw in _PARTICLES else "-".join(p[:1].upper() + p[1:] for p in lw.split("-")))
    return " ".join(out)


def parse_balears(page):
    """The Parlament de les Illes Balears's deputies by group (Representants/Diputats.aspx?criteria=2, read
    from the Wayback Machine): each <h2> names the group of the showDiputado(...) links after it."""
    rows, seen, grupo = [], set(), None
    for m in _IB_ITEM.finditer(_html.unescape(page or "")):
        if m.group(1):
            grupo = " ".join(m.group(1).split())
            continue
        if grupo is None or m.group(2) in seen:
            continue
        seen.add(m.group(2))
        name = "%s %s" % (" ".join(m.group(3).split()), _title_surnames(m.group(4)))
        rows.append({"key": "parlamentib:" + m.group(2), "name": name, "grupo": grupo.title(), "party": short_party(grupo)})
    return rows


_GA_CARD = re.compile(r'href="/Composicion/Deputados/(\d+)/[a-z0-9-]+"\s+alt="Ver informaci[^"]*?de \'([^\']+)\'"')


def parse_galicia(page):
    """The Parlamento de Galicia's own deputies page (/Composicion/Deputados): a card per deputy, its link
    carrying the deputy's number and 'Ver información de 'Surnames, Given''. Read from Common Crawl's copies
    (22 December 2026): the site itself does not answer us."""
    rows, seen = [], set()
    for num, printed in _GA_CARD.findall(_html.unescape(page or "")):
        if num in seen:
            continue
        seen.add(num)
        rows.append({"key": "parlamentodegalicia:" + num, "name": given_first(printed)})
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


def store(conn, region, rows, source, url, today, exclusive=False):
    """Upsert a region's rows from one source; that source's rows not read today are no longer current.
    `exclusive` (the parliament's own list): every other source's rows of the region stop being current too,
    so a fallback's copy of the same deputy never makes a name fit two rows."""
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
    if exclusive and rows:
        conn.execute("UPDATE esr_members SET current=0 WHERE region=? AND source<>?", (region, source))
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
