"""Constituencies for the Latin America edition: /latam/constituencies.html
(29 October 2026, Chris: "fill all gaps we can"), a tab per member country,
as the edition's other pages, built like the Canada (#514) and Australia
pages' tables.

Each tab is a table of the country's electoral areas (the units its
legislature's members are elected in, or the presidential vote is counted
in) with the sitting members our store holds for each, and the area's
results where an official open-data file publishes them:

  * Panama, the 39 circuits (circuitos electorales): the deputies the
    Tribunal Electoral proclaimed in 2024, with their votes, share and how
    each was elected (cuadro 6), and each party's valid votes (cuadro 4),
    datosabiertos.gob.pa, CC0.
  * Uruguay, the 19 departments: the 2024 national election's votes by
    party (the Corte Electoral's desglose de votos, catalogodatos.gub.uy,
    Licencia de Datos Abiertos del Uruguay), the Chamber's members by
    department.
  * Colombia, the 33 departments and the vote abroad: the 2026 presidential
    run-off and first round by department (the Registraduría's mesa-a-mesa
    escrutinio files; the Observatorio asks that the source be cited, and
    the page does), the House's members by department. Congress 2026's file
    (521 MB) is cut off by the server, so the House's own results are not
    collected.
  * Dominican Republic, the 32 provinces and the vote abroad: the 2024
    presidential votes by province (the ONE, datos.gob.do, ODbL), the
    deputies by province and circunscripción.
  * Chile (Senate circunscripciones), Peru, Bolivia (Senate, by
    department), Guatemala, Honduras and El Salvador: the sitting members by
    area from our store; results not collected, each for the reason given.
  * Ecuador: no member's area is published by the source we read.

NO BOUNDARIES. No member has an official open boundary file we can use
today: Colombia's DANE geoportal times out and colombiaenmapas is a
single-page app; catalogodatos.gub.uy lists no departmental boundaries;
Panama's Tribunal Electoral publishes no circuit shapes. Chile's BCN
comunas file may be reused with credit (BCN: "pueden usar libremente esta
información, señalando como fuente a la Biblioteca del Congreso Nacional"),
but the Chamber's members carry no district in our store and Servel's
results are not collected, so a district map would be empty: not built.

Nothing is fetched here: tools/pull_latam_seat_results.py fills
latam_seat_results (each file read once).

    write(site_dir, code, conn, today=None) -> [paths]      (the latam edition only)
"""

from __future__ import annotations

import csv
import datetime
import html as _html
import io
import os
import re
import unicodedata
import zipfile

FEED = "latam-seat-results"

SCHEMA = (
    """CREATE TABLE IF NOT EXISTS latam_seat_results (
        cc          TEXT NOT NULL,       -- 'pa', 'uy', 'co', 'do'
        event       TEXT NOT NULL,       -- 'pa-2024-assembly', 'co-2026-pres-2'
        area_code   TEXT NOT NULL,       -- the source's own code: '8.2', 'MO', '01', or the folded province
        area        TEXT,                -- 'Circuito 8.2', 'Montevideo', 'Antioquia'
        parent      TEXT,                -- the province or comarca a circuit is in
        option_key  TEXT NOT NULL,       -- the party, candidate or total ('cast', 'valid', 'blank', 'null')
        option      TEXT,
        party       TEXT,
        kind        TEXT,                -- 'party' / 'candidate' / 'elected' / 'blank' / 'null' / 'unmarked' / 'total'
        votes       INTEGER,
        share       REAL,                -- per cent of the area's valid votes, worked out here (the source's own for 'elected')
        elected     INTEGER,             -- 1 for a proclaimed member
        note        TEXT,                -- how a member was elected: 'Residuo', 'Candidato Más Votado'
        url         TEXT,
        read_at     TEXT,
        PRIMARY KEY (cc, event, area_code, option_key)
    )""",
)
TABLES = ("latam_seat_results",)


def ensure_schema(conn):
    for statement in SCHEMA:
        conn.execute(statement)
    conn.commit()
    return conn


class Unreadable(ValueError):
    """A file that answered but is not the file we know."""


# -- the sources ----------------------------------------------------------------------

CO_OBS = "https://observatorio.registraduria.gov.co"
UY_DS = "https://catalogodatos.gub.uy/dataset/7aaa1ff0-8ea5-4302-a3e6-c2d589b484a3/resource/"
PA_DS = "https://www.datosabiertos.gob.pa/dataset/"
DO_FILE = ("https://descargas.one.gob.do/download/OGTIC/Numero_de_Votos_Validos_Obtenidos_en_las_Elecciones_Presidenciales_"
           "por_Partido_Politico_y_Alianza_segun_Provincia_y_Exterior_ONE_2016_2020_y_2024.csv")

# (cc, event, title, url, parser, archive the raw file?)
EVENTS = (
    ("pa", "pa-2024-assembly", "National Assembly, 5 May 2024: valid votes by party",
     PA_DS + "dc084863-e4d0-4dc6-84d3-f59ca364149f/resource/c97296b3-b534-436e-abcf-fa1ff460b04a/download/cuadro-04-diputado-pp-1.csv",
     "pa_parties", True),
    ("pa", "pa-2024-elected", "National Assembly, 5 May 2024: the deputies proclaimed",
     PA_DS + "8c4c4aef-f154-4f83-86a8-ed261afab29a/resource/9eee83e4-4928-4350-9a55-98cbbc1b23e2/download/cuadro-06-diputado-proclamados.csv",
     "pa_elected", True),
    ("uy", "uy-2024-national", "National election, 27 October 2024: votes by party",
     UY_DS + "f74aa981-47d3-4165-81be-5d2abcc5f6d5/download/desglose-de-votos.csv", "uy_desglose", False),
    ("co", "co-2026-pres-2", "Presidential run-off, 21 June 2026",
     CO_OBS + "/anexos/MMV_Presidente2V_2026.zip", "co_mmv", False),
    ("co", "co-2026-pres-1", "Presidential election, first round, 31 May 2026",
     CO_OBS + "/anexos/MMV_Presidente1V_2026.zip", "co_mmv", False),
    ("do", "do-2024-presidential", "Presidential election, 19 May 2024", DO_FILE, "do_one", True),
)
SOURCES = {
    "pa": ("Tribunal Electoral, Elecciones Generales 2024, cuadros 4 and 6", PA_DS + "te-proclamados-diputados-2024", "CC0"),
    "uy": ("Corte Electoral, Elecciones Nacionales 2024, desglose de votos",
           "https://catalogodatos.gub.uy/dataset/corte-electoral-elecciones-nacionales-2024", "Licencia de Datos Abiertos del Uruguay"),
    "co": ("Registraduría Nacional del Estado Civil, \"Históricos de resultados electorales\", Observatorio",
           CO_OBS + "/views/electoral/historicos-resultados.php", "cited as the Observatorio asks"),
    "do": ("Oficina Nacional de Estadística (ONE), presidential votes by party and province",
           "https://datos.gob.do/dataset/numero-de-votos-validos-obtenidos-en-las-elecciones-presidenciales-por-partido-politico-y-alianza",
           "ODbL"),
}
UY_DEPTS = {"MO": "Montevideo", "CA": "Canelones", "MA": "Maldonado", "RO": "Rocha", "TT": "Treinta y Tres",
            "CL": "Cerro Largo", "RV": "Rivera", "AR": "Artigas", "SA": "Salto", "PA": "Paysandú", "RN": "Río Negro",
            "SO": "Soriano", "CO": "Colonia", "SJ": "San José", "FS": "Flores", "FD": "Florida", "LA": "Lavalleja",
            "DU": "Durazno", "TA": "Tacuarembó"}
CO_DEPTS = {"01": "Antioquia", "03": "Atlántico", "05": "Bolívar", "07": "Boyacá", "09": "Caldas", "11": "Cauca",
            "12": "Cesar", "13": "Córdoba", "15": "Cundinamarca", "16": "Bogotá D.C.", "17": "Chocó", "19": "Huila",
            "21": "Magdalena", "23": "Nariño", "24": "Risaralda", "25": "Norte de Santander", "26": "Quindío",
            "27": "Santander", "28": "Sucre", "29": "Tolima", "31": "Valle del Cauca", "40": "Arauca", "44": "Caquetá",
            "46": "Casanare", "48": "La Guajira", "50": "Guainía", "52": "Meta", "54": "Guaviare",
            "56": "San Andrés, Providencia y Santa Catalina", "60": "Amazonas", "64": "Putumayo", "68": "Vaupés",
            "72": "Vichada", "88": "Abroad (consulates)"}
CO_SPECIAL = {996: ("blank", "Votos en blanco"), 997: ("null", "Votos nulos"), 998: ("unmarked", "Tarjetas no marcadas")}


def fold(text):
    s = unicodedata.normalize("NFKD", text or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s).split())


def decode_es(raw):
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        pass
    best, score = None, -1
    for enc in ("cp850", "latin-1"):
        text = raw.decode(enc, errors="replace")
        got = sum(text.count(c) for c in "áéíóúñÁÉÍÓÚÑ")
        if got > score:
            best, score = text, got
    return best


def _int(text):
    t = (text or "").strip().replace(",", "")
    return int(t) if t.isdigit() else None


def _float(text):
    try:
        return float((text or "").strip())
    except ValueError:
        return None


def title_case(text):
    small = {"de", "del", "la", "las", "los", "y", "e"}
    words = " ".join((text or "").split()).lower().split()
    return " ".join(w.upper() if "." in w.strip(".") else w if (i and w in small) else w[:1].upper() + w[1:]
                    for i, w in enumerate(words))


def shares(rows, kinds=("party", "candidate", "blank")):
    """Each area's shares of its valid votes, in place."""
    by = {}
    for r in rows:
        if r["kind"] in kinds:
            by[r["area_code"]] = by.get(r["area_code"], 0) + (r["votes"] or 0)
    for r in rows:
        if r["kind"] in kinds and by.get(r["area_code"]):
            r["share"] = round(100.0 * (r["votes"] or 0) / by[r["area_code"]], 2)
    return rows


def _semicolon(raw):
    return [[c.strip() for c in row] for row in csv.reader(io.StringIO(decode_es(raw)), delimiter=";")]


# Panama ---------------------------------------------------------------------------------

def parse_pa_parties(raw):
    """Cuadro 4: each circuit's valid votes per party, blank and null votes. 'N/P'
    (the party fielded no list there) is no row."""
    rows = _semicolon(raw)
    head = next((r for r in rows if "PRD" in r), None)
    if not head:
        raise Unreadable("cuadro 4 has no row of party names")
    first = head.index("PRD")
    last = next(i for i in range(first, len(head)) if head[i].lower().startswith("votos en"))
    parties = head[first:last]
    out, province = [], None
    for r in rows:
        if len(r) <= last + 2 or not r[0] or r[0].lower() == "total":
            continue
        m = re.match(r"^Circuito\s+(\d+\.\d+)$", r[0])
        if not m:
            if _int(r[4]) is not None:
                province = r[0]
            continue
        code = m.group(1)
        base = {"area_code": code, "area": "Circuito " + code, "parent": province}
        for k, label in (("cast", 4), ("valid", 5)):
            out.append(dict(base, option_key=k, option="Votes cast" if k == "cast" else "Valid votes", party=None, kind="total",
                            votes=_int(r[label])))
        for j, party in enumerate(parties):
            v = _int(r[first + j])
            if v is not None:
                out.append(dict(base, option_key=fold(party), option=party, party=party, kind="party", votes=v))
        out.append(dict(base, option_key="blank", option="Votos en blanco", party=None, kind="blank", votes=_int(r[last])))
        out.append(dict(base, option_key="null", option="Votos nulos", party=None, kind="null", votes=_int(r[last + 2])))
    if len({r["area_code"] for r in out}) < 30:
        raise Unreadable("cuadro 4 lists {0} circuit(s); Panama has 39".format(len({r["area_code"] for r in out})))
    return shares(out, ("party",))


def parse_pa_elected(raw):
    """Cuadro 6: the deputies proclaimed in each circuit, with votes, share,
    party and how each was elected (the circuit's first row carries its code)."""
    out, code = [], None
    for r in _semicolon(raw):
        if len(r) < 12:
            continue
        if re.match(r"^\d+\.\d+$", r[0]):
            code = r[0]
        if not code or not r[7] or _int(r[8]) is None:
            continue
        out.append({"area_code": code, "area": "Circuito " + code, "parent": None, "option_key": "elected-" + fold(r[7]),
                    "option": " ".join(r[7].split()), "party": r[10] or None, "kind": "elected", "votes": _int(r[8]),
                    "share": _float(r[9]), "elected": 1, "note": r[11] or None})
    if len(out) < 60:
        raise Unreadable("cuadro 6 lists {0} deputies; the Assembly has 71".format(len(out)))
    return out


# Uruguay -------------------------------------------------------------------------------

def parse_uy_desglose(raw):
    reader = csv.DictReader(io.StringIO(decode_es(raw)))
    if not reader.fieldnames or not {"Departamento", "Lema", "CantidadVotos"} <= set(reader.fieldnames):
        raise Unreadable("the desglose de votos has no Departamento / Lema / CantidadVotos columns")
    by = {}
    for r in reader:
        dep, lema = (r.get("Departamento") or "").strip(), (r.get("Lema") or "").strip()
        if dep and lema:
            by[(dep, lema)] = by.get((dep, lema), 0) + (_int(r.get("CantidadVotos")) or 0)
    if not by:
        raise Unreadable("the desglose de votos holds no votes")
    return shares([{"area_code": dep, "area": UY_DEPTS.get(dep, dep), "parent": None, "option_key": fold(lema),
                    "option": lema, "party": lema, "kind": "party", "votes": v} for (dep, lema), v in by.items()])


# Colombia ------------------------------------------------------------------------------

def _co_basic(z):
    inner = [n for n in z.namelist() if re.search(r"(?i)archivos ?basicos.*\.zip$", os.path.basename(n))]
    if not inner:
        raise Unreadable("no basic files (ARCHIVOS BASICOS) in the Registraduría's zip")
    b = zipfile.ZipFile(io.BytesIO(z.read(inner[0])))
    cands, parties = {}, {}
    for n in b.namelist():
        base = os.path.basename(n).upper()
        if base.startswith("CANDIDATOS"):
            for line in b.read(n).decode("latin-1").splitlines():
                if len(line) >= 120:              # the identity number (from column 120) is never read
                    cands[(int(line[11:16]), int(line[16:19]))] = title_case(line[20:70] + " " + line[70:120])
        elif base.startswith("PARTIDOS"):
            for line in b.read(n).decode("latin-1").splitlines():
                if len(line) > 5 and line[:5].isdigit():
                    parties[int(line[:5])] = title_case(line[5:205])
    if not cands:
        raise Unreadable("the basic files list no candidate")
    return cands, parties


def parse_co_mmv(raw):
    """Every mesa's escrutinio summed per department and candidate."""
    z = zipfile.ZipFile(io.BytesIO(raw))
    cands, parties = _co_basic(z)
    names = [n for n in z.namelist() if "ESCRUTINIO" in os.path.basename(n).upper() and n.lower().endswith(".csv")]
    if not names:
        raise Unreadable("no ESCRUTINIO file in the Registraduría's zip")
    tally = {}
    with z.open(names[0]) as fh:
        for line in io.TextIOWrapper(fh, encoding="latin-1"):
            p = line.strip().split(";")
            if len(p) < 12 or not p[11].isdigit():
                continue
            key = (p[1], int(p[9]), int(p[10]))
            tally[key] = tally.get(key, 0) + int(p[11])
    if not tally:
        raise Unreadable("the ESCRUTINIO file holds no votes")
    out = []
    for (dept, party, cand), votes in tally.items():
        base = {"area_code": dept, "area": CO_DEPTS.get(dept, "Department " + dept), "parent": None}
        if party == 0 and cand in CO_SPECIAL:
            kind, label = CO_SPECIAL[cand]
            out.append(dict(base, option_key=str(cand), option=label, party=None, kind=kind, votes=votes))
        else:
            out.append(dict(base, option_key="{0}-{1}".format(party, cand), kind="candidate", votes=votes,
                            option=cands.get((party, cand)) or "Candidate {0} of list {1}".format(cand, party),
                            party=parties.get(party)))
    return shares(out)


# Dominican Republic ----------------------------------------------------------------------

DO_PROVINCES = {fold(p) for p in (
    "Distrito Nacional", "Azua", "Baoruco", "Barahona", "Dajabón", "Duarte", "Elías Piña", "El Seibo", "Espaillat",
    "Independencia", "La Altagracia", "La Romana", "La Vega", "María Trinidad Sánchez", "Monte Cristi", "Pedernales",
    "Peravia", "Puerto Plata", "Hermanas Mirabal", "Samaná", "San Cristóbal", "San Juan", "San Pedro de Macorís",
    "Sánchez Ramírez", "Santiago", "Santiago Rodríguez", "Valverde", "Monseñor Nouel", "Monte Plata", "Hato Mayor",
    "San José de Ocoa", "Santo Domingo", "Recintos penitenciarios")}


def parse_do_one(raw, year="2024"):
    """The year's votes by party and province; every country abroad summed as
    'En el Exterior', where the three overseas circunscripciones elect deputies."""
    rows = _semicolon(raw)
    head = [fold(c) for c in rows[0]] if rows else []
    if len(head) < 4 or "partidos politicos" not in head[0] or "ano" not in head[3]:
        raise Unreadable("the ONE's file has not the columns we know")
    out = {}
    for r in rows[1:]:
        if len(r) < 4 or r[3] != year or _int(r[2]) is None:
            continue
        party, prov = " ".join(r[0].split()), " ".join(r[1].split())
        if fold(prov) not in DO_PROVINCES:
            prov = "En el Exterior"
        key = (fold(prov), fold(party))
        if key in out:
            out[key]["votes"] += _int(r[2])
        else:
            out[key] = {"area_code": fold(prov), "area": prov, "parent": None, "option_key": fold(party), "option": party,
                        "party": party, "kind": "party", "votes": _int(r[2])}
    if not out:
        raise Unreadable("the ONE's file holds no {0} votes".format(year))
    return shares(list(out.values()))


PARSERS = {"pa_parties": parse_pa_parties, "pa_elected": parse_pa_elected, "uy_desglose": parse_uy_desglose,
           "co_mmv": parse_co_mmv, "do_one": parse_do_one}


def store(conn, cc, event, rows, url, stamp):
    ensure_schema(conn)
    conn.execute("DELETE FROM latam_seat_results WHERE cc = ? AND event = ?", (cc, event))
    for r in rows:
        conn.execute("INSERT OR REPLACE INTO latam_seat_results (cc, event, area_code, area, parent, option_key, option, party, "
                     "kind, votes, share, elected, note, url, read_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                     (cc, event, r["area_code"], r["area"], r.get("parent"), r["option_key"], r["option"], r.get("party"),
                      r["kind"], r["votes"], r.get("share"), r.get("elected"), r.get("note"), url, stamp))
    conn.commit()
    return len(rows)


def stored(conn, cc, event):
    try:
        return conn.execute("SELECT COUNT(*) FROM latam_seat_results WHERE cc = ? AND event = ?", (cc, event)).fetchone()[0]
    except Exception:                                       # noqa: BLE001
        return 0


# -- reading: the store's sitting members by area ---------------------------------------------

CURRENT_DAYS = 21            # a member last seen within three weeks of the table's latest read is sitting

# cc -> (label of the area, SQL giving name, party, area, last_seen), or None
MEMBERS = {
    "co": ("department (House of Representatives)",
           "SELECT name, party, department, last_seen FROM co_members WHERE chamber = 'camara' AND department IS NOT NULL"),
    "cl": ("Senate circunscripción",
           "SELECT name, party, 'Circunscripción ' || district, last_seen FROM cl_members WHERE chamber = 'senado' "
           "AND district IS NOT NULL AND district != ''"),
    "pe": ("electoral district (Chamber of Deputies)",
           "SELECT name, party, district, last_seen FROM pe_members WHERE chamber = 'diputados' AND status = 'en-ejercicio'"),
    "ec": None,
    "bo": ("department (Senate)",
           "SELECT name, COALESCE(party_code, party), department, last_seen FROM bo_members WHERE chamber = 'senado' "
           "AND titular = 1 AND department IS NOT NULL"),
    "uy": ("department (Chamber of Representatives)",
           "SELECT name, party, departamento, last_seen FROM uy_members WHERE chamber = 'representantes'"),
    "gt": ("electoral district (Congress)", "SELECT name, bloque, distrito, last_seen FROM gt_members"),
    "pa": ("electoral circuit (National Assembly)",
           "SELECT name, party, REPLACE(circuit, '-', '.'), last_seen FROM pa_members WHERE circuit IS NOT NULL"),
    "hn": ("department (National Congress)",
           "SELECT display_name, party, departamento, last_seen FROM hn_members WHERE is_active = 1"),
    "sv": ("department (Legislative Assembly)",
           "SELECT name, party, department, last_seen FROM sv_members WHERE lower(cargo) NOT LIKE '%suplente%'"),
    "do": ("province (Chamber of Deputies)",
           "SELECT name, party || CASE WHEN constituency IS NOT NULL AND constituency NOT IN ('', 'n/a') "
           "THEN ', ' || constituency ELSE '' END, province, last_seen FROM do_members WHERE lower(role) LIKE 'diputad%'"),
}
NOT_COLLECTED = {
    "cl": "Servel publishes its results behind its own results application, not as files our collectors can read; "
          "the Chamber's members carry no district in the Cámara's open data we read, so only the Senate is shown",
    "pe": "ONPE's results service answers our collectors with HTTP 403",
    "ec": "the CNE's sites are behind an Incapsula challenge, and the Asamblea's data we read gives no member's province",
    "bo": "the OEP refused our collectors; the Chamber of Deputies' site gives no member's constituency, so only the Senate is shown",
    "gt": "the TSE's sites answer our collectors with HTTP 403 (Cloudflare)",
    "hn": "the CNE's sites are behind a Cloudflare challenge",
    "sv": "the TSE publishes its results as PDF reports, not data our collectors can read",
}


def _rows(conn, sql, args=()):
    try:
        return conn.execute(sql, args).fetchall()
    except Exception:                                       # noqa: BLE001 - a store without the table
        return []


def plain_member(name):
    """'Velasquez Garcia, Miguel Angel' -> 'Miguel Angel Velasquez Garcia'; capitals to title case."""
    name = " ".join((name or "").split())
    if "," in name:
        last, _, first = name.partition(",")
        name = first.strip() + " " + last.strip()
    return title_case(name) if name.isupper() else name


def sitting(conn, cc):
    """{folded area: (area as printed, [(name, party)])} of the members sitting now."""
    spec = MEMBERS.get(cc)
    if not spec:
        return {}
    got = _rows(conn, spec[1])
    if not got:
        return {}
    latest = max((r[3] or "")[:10] for r in got)
    try:
        cut = (datetime.date.fromisoformat(latest) - datetime.timedelta(days=CURRENT_DAYS)).isoformat()
    except ValueError:
        cut = ""
    out = {}
    for name, party, area, seen in got:
        if not area or (seen or "")[:10] < cut:
            continue
        label = area.replace("-", " ").title() if cc == "pe" else title_case(area) if area.isupper() else area
        if cc == "pe" and party:
            party = party.replace("-", " ").title()
        slot = out.setdefault(_area_key(cc, area), (label, []))
        if (plain_member(name), party) not in slot[1]:
            slot[1].append((plain_member(name), party))
    return out


ALIASES = {
    "co": {"valle": "valle del cauca", "san andres": "san andres providencia y santa catalina",
           "san andres y providencia": "san andres providencia y santa catalina",
           "camara internacional": "abroad consulates"},
    "do": {"bahoruco": "baoruco", "montecristi": "monte cristi", "exterior": "en el exterior"},
}


def _area_key(cc, area):
    if cc == "pa":                               # the circuit's own code, '8.2'
        return (area or "").strip()
    k = fold(area)
    return ALIASES.get(cc, {}).get(k, k)


def results(conn, cc):
    """{event: {area_code: {area, parent, rows}}}."""
    out = {}
    for row in _rows(conn, "SELECT event, area_code, area, parent, option, party, kind, votes, share, elected, note, read_at "
                           "FROM latam_seat_results WHERE cc = ? ORDER BY event, area_code, votes DESC", (cc,)):
        ev, code, area, parent = row[:4]
        slot = out.setdefault(ev, {}).setdefault(code, {"area": area, "parent": parent, "rows": [], "read_at": row[11]})
        slot["rows"].append(dict(zip(("option", "party", "kind", "votes", "share", "elected", "note"), row[4:11])))
    return out


# -- the page ---------------------------------------------------------------------------

def e(text):
    return _html.escape(str(text if text is not None else ""), quote=True)


def _pct(v):
    return "{0:.1f}%".format(v) if v is not None else ""


def _members_html(members):
    if not members:
        return '<span class="el-mu">none held</span>'
    return "<br>".join("{0}{1}".format(e(n), ' <span class="el-mu">({0})</span>'.format(e(p)) if p else "") for n, p in members)


def _result_html(slot, top=3):
    rows = [r for r in slot["rows"] if r["kind"] in ("party", "candidate")]
    if not rows:
        return '<span class="el-mu">not collected</span>'
    lead = rows[0]
    second = rows[1] if len(rows) > 1 else None
    line = '<b>{0}</b> {1}{2}'.format(e(lead["option"]), _pct(lead["share"]),
                                       ' <span class="el-mu">over {0} {1}</span>'.format(e(second["option"]), _pct(second["share"]))
                                       if second else "")
    rest = "".join('<tr><td>{0}{1}</td><td class="n">{2:,}</td><td class="n">{3}</td></tr>'.format(
        e(r["option"]), ' <span class="el-mu">{0}</span>'.format(e(r["party"])) if r["party"] and r["party"] != r["option"] else "",
        r["votes"] or 0, _pct(r["share"])) for r in rows)
    return line + ('<details><summary class="el-mu" style="cursor:pointer;font-size:.76rem">all {0}</summary>'
                   '<table class="el" style="min-width:0;font-size:.78rem">{1}</table></details>'.format(len(rows), rest)
                   if len(rows) > top else "")


def _elected_html(slot):
    rows = [r for r in slot["rows"] if r["kind"] == "elected"]
    return "<br>".join('<b>{0}</b> <span class="el-mu">({1})</span> {2:,} · {3} <span class="el-mu">{4}</span>'.format(
        e(r["option"]), e(r["party"] or ""), r["votes"] or 0, _pct(r["share"]), e(r["note"] or "")) for r in rows)


def country_tab(conn, cc, name):
    """(inner HTML, number of areas)."""
    sit = sitting(conn, cc)
    res = results(conn, cc)
    spec = MEMBERS.get(cc)
    if cc == "pa":
        parties, elected = res.get("pa-2024-assembly", {}), res.get("pa-2024-elected", {})
        codes = sorted(set(parties) | set(elected) | set(sit), key=lambda c: [int(x) for x in re.findall(r"\d+", c)] or [999])
        body = "".join('<tr data-q="{0}"><td><b>{1}</b><br><span class="el-mu">{2}</span></td><td>{3}</td><td>{4}</td><td>{5}</td></tr>'.format(
            e(fold(" ".join([c, (parties.get(c) or {}).get("parent") or ""] + [n for n, _p in sit.get(c, ("", []))[1]]))),
            e("Circuito " + c), e((parties.get(c) or {}).get("parent") or ""),
            _elected_html(elected[c]) if c in elected else '<span class="el-mu">not collected</span>',
            _result_html(parties[c]) if c in parties else '<span class="el-mu">not collected</span>',
            _members_html(sit.get(c, ("", []))[1])) for c in codes)
        head = "<th>Circuit</th><th>Proclaimed in 2024</th><th>Valid votes by party, 2024</th><th>Sitting deputies</th>"
        lede = ("Panama's 39 electoral circuits: the deputies the Tribunal Electoral proclaimed on 5 May 2024 (votes, share of "
                "the circuit's valid votes and how each was elected: candidato más votado, cociente, medio cociente or residuo), "
                "each party's valid votes there, and the deputies sitting now (the Asamblea's own list).")
        n = len(codes)
    elif cc in ("uy", "co", "do"):
        main = [ev for ev in ("uy-2024-national", "co-2026-pres-2", "do-2024-presidential") if ev in res]
        main_ev = res.get(main[0]) if main else {}
        first = res.get("co-2026-pres-1", {}) if cc == "co" else {}
        keyed = {_area_key(cc, s["area"]): (code, s) for code, s in main_ev.items()}
        keys = list(keyed) + [k for k in sit if k not in keyed]
        if cc == "co":
            keys.sort(key=lambda k: (keyed[k][0] if k in keyed else "99", k))
        else:
            keys.sort(key=lambda k: fold(keyed[k][1]["area"] if k in keyed else sit[k][0]))
        rows = []
        for k in keys:
            code, s = keyed.get(k, (None, None))
            area = s["area"] if s else sit[k][0]
            rows.append('<tr data-q="{0}"><td><b>{1}</b></td><td>{2}</td>{3}<td>{4}</td></tr>'.format(
                e(fold(" ".join([area] + [n for n, _p in sit.get(k, ("", []))[1]]))), e(area),
                _result_html(s) if s else '<span class="el-mu">not collected</span>',
                ('<td>{0}</td>'.format(_result_html(first[code]) if code in first else '<span class="el-mu">not collected</span>')
                 if cc == "co" else ""), _members_html(sit.get(k, ("", []))[1])))
        body = "".join(rows)
        label = {"uy": "2024 national election, by party", "co": "2026 presidential run-off",
                 "do": "2024 presidential election, by party"}[cc]
        head = "<th>{0}</th><th>{1}</th>{2}<th>Sitting members</th>".format(
            "Department" if cc != "do" else "Province", e(label), "<th>2026 first round</th>" if cc == "co" else "")
        lede = {
            "uy": "Uruguay's 19 departments: the 27 October 2024 national election's votes by party (every polling station's "
                  "count summed; shares of the votes for parties) and the Chamber of Representatives' members by department.",
            "co": "Colombia's 33 departments and the vote abroad: the 2026 presidential run-off and first round, every polling "
                  "station's count (escrutinio) summed (shares of the valid votes, blank included), and the House of "
                  "Representatives' members by department. The House's own 2026 results are not collected: the Registraduría's "
                  "521 MB Congress file is cut off by its server. Special seats (indigenous, Afro-Colombian, abroad, peace) are "
                  "listed where the store names them.",
            "do": "The Dominican Republic's 32 provinces and the vote abroad: the 19 May 2024 presidential votes by party (the "
                  "ONE's table), and the deputies by province and circunscripción.",
        }[cc]
        n = len(keys)
    else:
        if not spec:
            return ('<p class="el-empty">Not collected: {0}.</p>'.format(e(NOT_COLLECTED.get(cc, "no source"))), 0)
        keys = sorted(sit, key=lambda k: [int(x) for x in re.findall(r"\d+", k)] or [k])
        body = "".join('<tr data-q="{0}"><td><b>{1}</b></td><td>{2}</td></tr>'.format(
            e(fold(" ".join([sit[k][0]] + [m for m, _p in sit[k][1]]))), e(sit[k][0]), _members_html(sit[k][1])) for k in keys)
        head = "<th>{0}</th><th>Sitting members</th>".format(e(spec[0][:1].upper() + spec[0][1:]))
        lede = "{0}: the sitting members by {1}, from our store. Results not collected: {2}.".format(
            e(name), e(spec[0]), e(NOT_COLLECTED.get(cc, "no open source")))
        n = len(keys)
        if not keys:
            return ('<p class="el-empty">{0}: no member with an area is held yet. Results not collected: {1}.</p>'.format(
                e(name), e(NOT_COLLECTED.get(cc, "no open source"))), 0)
    src = ""
    if cc in SOURCES and res:
        title, url, lic = SOURCES[cc]
        read = max(s["read_at"] for ev in res.values() for s in ev.values())
        src = '<p class="el-mu" style="font-size:.78rem;margin:.5rem 0 0">Results: <a href="{0}" target="_blank" rel="noopener">{1} ↗</a> ({2}), read {3}. Members: our store.</p>'.format(
            e(url), e(title), e(lic), e(read[:10]))
    return ('<p class="el-lede">{0}</p><div class="el-wrap"><table class="el"><tr>{1}</tr>{2}</table></div>{3}'.format(
        lede, head, body, src), n)


TAB_JS = r"""
(function(){
  var seg = document.getElementById('lc-tabs'), q = document.getElementById('lc-q');
  function show(v){ [].forEach.call(document.querySelectorAll('.lc-sec'), function(s){ s.hidden = s.getAttribute('data-t') !== v; });
    [].forEach.call(seg.querySelectorAll('button'), function(b){ b.classList.toggle('on', b.dataset.v === v); }); }
  seg.addEventListener('click', function(ev){ var b = ev.target.closest('button'); if (b) show(b.dataset.v); });
  q.addEventListener('input', function(){ var v = q.value.toLowerCase().normalize('NFKD').replace(/[̀-ͯ]/g, '');
    [].forEach.call(document.querySelectorAll('.lc-sec tr[data-q]'), function(tr){ tr.hidden = !!v && tr.getAttribute('data-q').indexOf(v) < 0; }); });
})();
"""


def page_html(conn, name, today):
    from src import brand, country_site, elections_page as ep
    members = list(country_site.members("latam"))
    with_results = [cc for cc in ("pa", "uy", "co", "do") if cc in members]
    order = with_results + [cc for cc in members if cc not in with_results]
    tabs = []
    for cc in order:
        inner, n = country_tab(conn, cc, country_site._cc_name(cc))
        tabs.append((cc, country_site._cc_name(cc), inner, n))
    n_res = sum(1 for cc in with_results if results(conn, cc))
    kpis = ('<div class="el-kpis"><div><b>{0}</b><span>member countries</span></div><div><b>{1}</b><span>electoral areas shown</span></div>'
            '<div><b>{2}</b><span>with results by area (official open data)</span></div><div><b>0</b><span>with boundaries: '
            'no official open file we can use</span></div></div>').format(len(order), sum(t[3] for t in tabs), n_res)
    bar = ('<div class="el-bar"><div class="el-seg" id="lc-tabs">' + "".join(
        '<button data-v="{0}" class="{1}">{2}</button>'.format(e(cc), "on" if i == 0 else "", e(lab)) for i, (cc, lab, _h, _n) in enumerate(tabs)) +
           '</div><input id="lc-q" type="search" placeholder="Find an area or member" aria-label="Find"></div>')
    secs = "".join('<section class="el-sec lc-sec" data-t="{0}"{1}><h2>{2}</h2>{3}</section>'.format(
        e(cc), "" if i == 0 else " hidden", e(lab), inner) for i, (cc, lab, inner, _n) in enumerate(tabs))
    foot = ('<p class="el-foot">Results: Panama, Tribunal Electoral (datosabiertos.gob.pa, CC0); Uruguay, Corte Electoral '
            '(catalogodatos.gub.uy, Licencia de Datos Abiertos del Uruguay); Colombia, Registraduría Nacional del Estado Civil, '
            '"Históricos de resultados electorales", Observatorio, observatorio.registraduria.gov.co; Dominican Republic, '
            'Oficina Nacional de Estadística (datos.gob.do, ODbL). Members: each legislature\'s own lists as our weeklies last '
            'read them (a member last seen within three weeks of the latest read). No map: no member country has an official '
            'open boundary file we can use.</p>')
    return ("<!doctype html><html lang=\"en-GB\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>Constituencies · CitizenGO staff</title>"
            "<link href=\"https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&display=swap\" rel=\"stylesheet\">"
            "<style>body{font-family:Roboto,-apple-system,'Segoe UI',sans-serif;color:#20242a;margin:0}/*__BRAND_CSS__*/" + ep.CSS +
            "</style></head><body>" + brand.header("Constituencies · " + e(name) + " · as of " + e(today.strftime("%-d %b %Y")),
                                                   "Constituencies") +
            kpis + bar + secs + foot + "<script>" + TAB_JS + "</script></body></html>")


def write(site_dir, code, conn, today=None, name="Latin America (11)"):
    """/latam/constituencies.html; [] for any other edition or without a store."""
    from src import brand, home_page
    if code != "latam" or conn is None:
        return []
    today = today or datetime.date.today()
    today = today if isinstance(today, datetime.date) else datetime.date.fromisoformat(str(today)[:10])
    path = os.path.join(site_dir, code, "constituencies.html")
    if os.path.exists(path):
        os.remove(path)
    from src import country_site
    if not any(results(conn, cc) or sitting(conn, cc) for cc in country_site.members(code)):
        return []
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(brand.inject(page_html(conn, name, today)), "latam/constituencies.html"))
    return [path]
