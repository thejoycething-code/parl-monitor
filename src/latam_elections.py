"""Elections for the Latin America edition: /latam/elections.html, in the UK
page's layout (29 October 2026, Chris: "fill all gaps we can").

Every member country has a row: its last elections, the next ones and the
rule each date comes from (config/latam_elections.yaml, by hand: a date only
where the law fixes it or the electoral body has convened it), and its
results where an official open source publishes them:

  * Colombia: the Registraduría's mesa-a-mesa escrutinio files
    (observatorio.registraduria.gov.co/anexos/MMV_Presidente1V_2026.zip and
    MMV_Presidente2V_2026.zip), the presidential first round and run-off of
    2026, summed nationally per candidate, with blank, null and unmarked
    votes. The candidates' and parties' names are the files' own basic files
    (CANDIDATOS, PARTIDOS); the candidates' identity numbers in them are
    never read into the store. Congress 2026 (8 March): the Observatorio's
    521 MB zip is cut off by its server after about 100 seconds and the
    Registraduría refused an exception (19 November 2026), so its escrutinio
    file is read from a Hugging Face copy (CC BY 4.0) by tools/co_congress_hf.py
    on the Mac Mini: votes by list for the Senate and the House. The
    Observatorio asks that the source be cited; the page does, and credits
    the copy.
  * Uruguay: the Corte Electoral's Elecciones Nacionales 2024 on
    catalogodatos.gub.uy (Licencia de Datos Abiertos del Uruguay):
    desglose de votos (by polling station, summed per party) and the
    totals (blank and annulled votes). The run-off has no open dataset.
  * Panama: the Tribunal Electoral's 2024 tables on datosabiertos.gob.pa
    (CC0): votes for each presidential candidate (cuadro 2) and the
    Assembly's seats by party (cuadro 7).
  * Dominican Republic: the ONE's presidential votes by party and province,
    2016, 2020 and 2024 (datos.gob.do, ODbL; the file on descargas.one.gob.do,
    whose robots.txt is a 404: no rules), summed nationally.

Each source is an official open-data file, read once: an event already in
the store is not fetched again (tools/pull_latam_elections.py --refresh to
re-read). The other seven members' results are "not collected", each with
the reason (config).

    write(site_dir, code, name, conn, today) -> [paths]     (the latam edition only)
"""

from __future__ import annotations

import csv
import datetime
import io
import os
import re
import unicodedata
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(ROOT, "config", "latam_elections.yaml")
FEED = "latam-elections"

SCHEMA = (
    """CREATE TABLE IF NOT EXISTS latam_election_results (
        cc          TEXT NOT NULL,       -- 'co', 'uy', 'pa', 'do'
        event       TEXT NOT NULL,       -- 'co-2026-pres-2', 'pa-2024-assembly'
        poll_date   TEXT,                -- ISO
        title       TEXT,                -- 'Presidential election, run-off'
        option_key  TEXT NOT NULL,       -- the source's own code, or the folded name
        option      TEXT,                -- the candidate, list or party as the source prints it
        party       TEXT,                -- the candidate's party or alliance, where the source gives it
        kind        TEXT,                -- 'candidate' / 'party' / 'blank' / 'null' / 'unmarked'
        votes       INTEGER,
        share       REAL,                -- per cent of the valid votes, worked out here (blank counts as valid in Colombia)
        seats       INTEGER,             -- seats won, where the source gives them
        url         TEXT,                -- the file read
        read_at     TEXT,                -- when it was read
        PRIMARY KEY (cc, event, option_key)
    )""",
)
TABLES = ("latam_election_results",)


def ensure_schema(conn):
    for statement in SCHEMA:
        conn.execute(statement)
    conn.commit()
    return conn


class Unreadable(ValueError):
    """A file that answered but is not the file we know."""


# -- the sources --------------------------------------------------------------------

CO_OBS = "https://observatorio.registraduria.gov.co"
UY_DS = "https://catalogodatos.gub.uy/dataset/7aaa1ff0-8ea5-4302-a3e6-c2d589b484a3/resource/"
PA_DS = "https://www.datosabiertos.gob.pa/dataset/"
DO_FILE = ("https://descargas.one.gob.do/download/OGTIC/Numero_de_Votos_Validos_Obtenidos_en_las_Elecciones_Presidenciales_"
           "por_Partido_Politico_y_Alianza_segun_Provincia_y_Exterior_ONE_2016_2020_y_2024.csv")

# (cc, event, poll_date, title, url, parser name, archive the raw file?)
EVENTS = (
    ("co", "co-2026-pres-1", "2026-05-31", "Presidential election, first round",
     CO_OBS + "/anexos/MMV_Presidente1V_2026.zip", "co_mmv", False),
    ("co", "co-2026-pres-2", "2026-06-21", "Presidential election, run-off",
     CO_OBS + "/anexos/MMV_Presidente2V_2026.zip", "co_mmv", False),
    ("uy", "uy-2024-national", "2024-10-27", "National election: votes by party",
     UY_DS + "f74aa981-47d3-4165-81be-5d2abcc5f6d5/download/desglose-de-votos.csv", "uy_desglose", False),
    ("uy", "uy-2024-totals", "2024-10-27", "National election: blank and annulled votes",
     UY_DS + "0f149bb6-4fff-463b-bc3a-8ab671bcdf34/download/"
             "totales-generales-por-comision-receptora-de-votos-y-plebiscitos-constitucionales.csv", "uy_totales", True),
    ("pa", "pa-2024-president", "2024-05-05", "Presidential election",
     PA_DS + "d6cec812-c682-42ff-9e9e-0bc9960a2cc7/resource/8de5b05e-37b5-456d-8164-22892ce05f48/download/"
             "cuadro-02-presidente-3-1.csv", "pa_president", True),
    ("pa", "pa-2024-assembly", "2024-05-05", "National Assembly: seats by party",
     PA_DS + "2ece770c-024f-437e-ae81-7b210cd542fd/resource/f839d11d-862d-457d-b51f-3973ac87e266/download/"
             "cuadro-07-diputado-curules.csv", "pa_seats", True),
    ("do", "do-presidential", None, "Presidential elections, 2016, 2020 and 2024", DO_FILE, "do_one", True),
)
PAGES = {
    "co": CO_OBS + "/views/electoral/historicos-resultados.php",
    "uy": "https://catalogodatos.gub.uy/dataset/corte-electoral-elecciones-nacionales-2024",
    "pa": PA_DS + "te-votos-por-candidatos-presidente-2024",
    "do": "https://datos.gob.do/dataset/numero-de-votos-validos-obtenidos-en-las-elecciones-presidenciales-por-partido-politico-y-alianza",
}
DO_DATES = {}                # the ONE's table gives the year only; the polling days are not read on an official page


def fold(text):
    s = unicodedata.normalize("NFKD", text or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s).split())


def decode_es(raw):
    """UTF-8, else whichever of the two DOS/Windows code pages the Spanish
    accents come out right in (Panama's tables are cp850, the ONE's latin-1)."""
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
    t = (text or "").strip().replace(",", "").replace(".", "")
    return int(t) if t.isdigit() else None


def title_case(text):
    small = {"de", "del", "la", "las", "los", "y", "e"}
    words = " ".join((text or "").split()).lower().split()
    return " ".join(w.upper() if "." in w.strip(".") else w if (i and w in small) else w[:1].upper() + w[1:]
                    for i, w in enumerate(words))


def with_shares(rows, valid_kinds=("candidate", "party", "blank")):
    valid = sum(r["votes"] or 0 for r in rows if r["kind"] in valid_kinds)
    for r in rows:
        r["share"] = round(100.0 * (r["votes"] or 0) / valid, 2) if valid and r["kind"] in valid_kinds else None
    return rows


# Colombia: the mesa-a-mesa file ------------------------------------------------------

CO_SPECIAL = {996: ("blank", "Votos en blanco"), 997: ("null", "Votos nulos"), 998: ("unmarked", "Tarjetas no marcadas")}


def _co_members(z, word):
    return [n for n in z.namelist() if word in os.path.basename(n).upper() and n.upper().endswith(".TXT")]


def co_basic(z):
    """({(party, candidate): name}, {party: name}) from the basic files, which
    sit in a zip inside the zip. The candidates' identity numbers are skipped."""
    inner = [n for n in z.namelist() if re.search(r"(?i)archivos ?basicos.*\.zip$", os.path.basename(n))]
    if not inner:
        raise Unreadable("no basic files (ARCHIVOS BASICOS) in the Registraduría's zip")
    b = zipfile.ZipFile(io.BytesIO(z.read(inner[0])))
    cands, parties = {}, {}
    for n in _co_members(b, "CANDIDATOS"):
        for line in b.read(n).decode("latin-1").splitlines():
            if len(line) < 120:
                continue
            party, cand = int(line[11:16]), int(line[16:19])
            cands[(party, cand)] = title_case(line[20:70] + " " + line[70:120])
    for n in _co_members(b, "PARTIDOS"):
        for line in b.read(n).decode("latin-1").splitlines():
            if len(line) > 5 and line[:5].isdigit():
                parties[int(line[:5])] = title_case(line[5:205])
    if not cands:
        raise Unreadable("the basic files list no candidate")
    return cands, parties


def co_tally(z):
    """{(party, candidate): votes} from the ESCRUTINIO file, every mesa summed;
    with {dept: {(party, candidate): votes}} for the constituencies."""
    names = [n for n in z.namelist() if "ESCRUTINIO" in os.path.basename(n).upper() and n.lower().endswith(".csv")]
    if not names:
        raise Unreadable("no ESCRUTINIO file in the Registraduría's zip")
    total = {}
    with z.open(names[0]) as fh:
        for line in io.TextIOWrapper(fh, encoding="latin-1"):
            p = line.strip().split(";")
            if len(p) < 12 or not p[11].isdigit():
                continue
            key = (int(p[9]), int(p[10]))
            total[key] = total.get(key, 0) + int(p[11])
    if not total:
        raise Unreadable("the ESCRUTINIO file holds no votes")
    return total


def parse_co_mmv(raw):
    z = zipfile.ZipFile(io.BytesIO(raw))
    cands, parties = co_basic(z)
    rows = []
    for (party, cand), votes in co_tally(z).items():
        if party == 0 and cand in CO_SPECIAL:
            kind, label = CO_SPECIAL[cand]
            rows.append({"option_key": str(cand), "option": label, "party": None, "kind": kind, "votes": votes})
            continue
        rows.append({"option_key": "{0}-{1}".format(party, cand),
                     "option": cands.get((party, cand)) or "Candidate {0} of list {1}".format(cand, party),
                     "party": parties.get(party), "kind": "candidate", "votes": votes})
    return with_shares(rows)


# Uruguay -----------------------------------------------------------------------------

def parse_uy_desglose(raw):
    text = decode_es(raw)
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames or "Lema" not in reader.fieldnames or "CantidadVotos" not in reader.fieldnames:
        raise Unreadable("the desglose de votos has no Lema / CantidadVotos columns")
    by = {}
    for r in reader:
        lema = (r.get("Lema") or "").strip()
        if lema:
            by[lema] = by.get(lema, 0) + (_int(r.get("CantidadVotos")) or 0)
    if len(by) < 3:
        raise Unreadable("the desglose de votos lists {0} part(ies)".format(len(by)))
    return with_shares([{"option_key": fold(k), "option": k, "party": k, "kind": "party", "votes": v}
                        for k, v in by.items()], ("party",))


def parse_uy_totales(raw):
    reader = csv.DictReader(io.StringIO(decode_es(raw)))
    want = {"TotalEnBlanco": ("blank", "Votos en blanco"), "TotalAnulados": ("null", "Votos anulados"),
            "TotalVotosEmitidos": ("cast", "Votos emitidos"), "TotalHabilitados": ("electorate", "Habilitados")}
    if not reader.fieldnames or not set(want) <= set(reader.fieldnames):
        raise Unreadable("the totals file lacks the columns we know")
    sums = dict.fromkeys(want, 0)
    for r in reader:
        for k in want:
            sums[k] += _int(r.get(k)) or 0
    return [{"option_key": k, "option": want[k][1], "party": None, "kind": want[k][0], "votes": v, "share": None}
            for k, v in sums.items()]


# Panama ------------------------------------------------------------------------------

def _rows_semicolon(raw):
    return [[c.strip() for c in row] for row in csv.reader(io.StringIO(decode_es(raw)), delimiter=";")]


def parse_pa_president(raw):
    """Cuadro 2: a candidate per name in the candidates' header row; votes from
    the 'Total' row in the same column, the alliance from the row above."""
    rows = _rows_semicolon(raw)
    total = next((r for r in rows if r and r[0].lower() == "total"), None)
    alliance_row = next((r for r in rows if any(c.startswith("(1)") for c in r)), None)
    if not total or not alliance_row:
        raise Unreadable("cuadro 2 has no Total row or no alliances row")
    i = rows.index(alliance_row)
    names = next((r for r in rows[i + 1:i + 4] if sum(1 for c in r[2:] if c) >= 3), None)
    if not names:
        raise Unreadable("cuadro 2 has no candidates row")
    out = []
    for j, name in enumerate(names):
        if j < 2 or not name or j >= len(total):
            continue
        group = re.sub(r"^\(\d\)\s*", "", alliance_row[j] if j < len(alliance_row) else "")
        out.append({"option_key": fold(name), "option": name, "party": group or None, "kind": "candidate",
                    "votes": _int(total[j])})
    if len(out) < 3 or any(r["votes"] is None for r in out):
        raise Unreadable("cuadro 2's Total row does not line up with its candidates")
    return with_shares(out, ("candidate",))


def parse_pa_seats(raw):
    """Cuadro 7: each party's valid votes and seats; the alliances' own rows
    (starred) are skipped, except Libre Postulación (the independents)."""
    out = []
    for r in _rows_semicolon(raw):
        if len(r) < 4 or not r[0] or r[0].lower() == "total" or _int(r[1]) is None:
            continue
        name = r[0].strip("* ").strip()
        if r[0].startswith("*") and fold(name) != "libre postulacion":
            continue
        out.append({"option_key": fold(name), "option": name, "party": name, "kind": "party",
                    "votes": _int(r[1]), "seats": _int(r[3])})
    if sum(r["seats"] or 0 for r in out) < 50:
        raise Unreadable("cuadro 7 adds up to {0} seat(s); the Assembly has 71".format(sum(r["seats"] or 0 for r in out)))
    return with_shares(out, ("party",))


# Dominican Republic --------------------------------------------------------------------

def parse_do_one(raw):
    """{year: rows}: the ONE's file, every province and the vote abroad summed per party."""
    rows = _rows_semicolon(raw)
    head = [fold(c) for c in rows[0]] if rows else []
    if len(head) < 4 or "partidos politicos" not in head[0] or "ano" not in head[3]:
        raise Unreadable("the ONE's file has not the columns we know")
    by = {}
    for r in rows[1:]:
        if len(r) < 4 or not r[0] or _int(r[2]) is None:
            continue
        party = " ".join(r[0].split())
        by.setdefault(r[3], {}).setdefault(party, 0)
        by[r[3]][party] += _int(r[2])
    if not by:
        raise Unreadable("the ONE's file holds no votes")
    return {year: with_shares([{"option_key": fold(p), "option": p, "party": p, "kind": "party", "votes": v}
                               for p, v in parties.items()], ("party",)) for year, parties in by.items()}


# Colombia, Congress 2026: the Hugging Face copy of the escrutinio file ---------------------
#
# The Registraduría's Congress zip (521 MB) is cut off by its server after
# about 100 seconds, and the Registraduría refused any exception (19 November
# 2026, RNEC-E-2026-240006). ahenaor/colombia-congreso-2026-escrutinio on
# Hugging Face (CC BY 4.0; robots.txt allows /) is that zip's escrutinio file
# (MMV_9999.csv) as Parquet, one row per mesa, list and candidate; its README
# says its row count (180,592,545) and vote sum (41,679,780) match the
# source. tools/co_congress_hf.py reads it on the Mac Mini (pyarrow) and hands
# these functions plain dicts. The candidates' identity numbers are never read.

CO_HF_DATASET = "ahenaor/colombia-congreso-2026-escrutinio"
CO_HF_URL = "https://huggingface.co/datasets/" + CO_HF_DATASET
CO_CONGRESS_DATE = None             # no official page we read gives the polling day (config: status tbc)
CO_HF_COLUMNS = ("corporacion", "circunscripcion", "circunscripcion_nombre", "cod_partido", "partido",
                 "cod_candidato", "tipo_registro", "tipo_voto_especial", "votos")
# The copy names the special codes the other way round from the Registraduría
# (996 blank, 997 null, 998 unmarked: CO_SPECIAL, read from its own files): its
# README maps 996/997/998 to "Tarjetas no marcadas / Votos nulos / Voto en
# blanco" and says the mapping was not checked. Its TARJETAS_NO_MARCADAS rows
# are the blank votes: Senate 622,149 and House 688,913 against the
# Registraduría's published 616,998 and 681,007 blank votes (preconteo), while
# its VOTO_EN_BLANCO rows (495,785; 360,484) plus its nulls make the published
# invalid votes (1,069,091; 998,975). Read on the Mini, 22 November 2026.
CO_SPECIAL_HF = {"tarjetas no marcadas": "blank", "votos nulos": "null", "voto en blanco": "unmarked"}


CO_CIRC_NAMES = {"indigenas": "indigenous seats", "afro descendientes": "Afro-Colombian seats",
                 "internacional": "seat for Colombians abroad", "citrep": "peace seats (CITREP)"}


def co_congress_event(corporacion, circ_name):
    """(event, title) for one corporation and circunscripción, or None.

    The Senate's national list (NACIONAL) and the House's territorial seats
    (TERRITORIAL DEPARTAMENTAL) are the page's two tables; each special
    circunscripción (INDIGENAS, AFRO-DESCENDIENTES in the copy) is an event
    of its own, stored but not drawn."""
    corp, circ = fold(corporacion), fold(circ_name)
    if "senado" in corp:
        base, title = "co-2026-senate", "Congress election: Senate"
        main = circ == "nacional"
    elif "camara" in corp:
        base, title = "co-2026-house", "Congress election: House of Representatives"
        main = circ.startswith("territorial")
    else:
        return None
    if main:
        return base, title + (", national list" if base == "co-2026-senate" else ", territorial seats summed nationally")
    if not circ:
        raise Unreadable("a {0} row with no circunscripción".format(corporacion))
    return base + "-" + circ.replace(" ", "-"), title + ", " + CO_CIRC_NAMES.get(circ, title_case(circ_name))


def co_congress_sum(records):
    """{(corporacion, circ_name, cod_partido, partido, tipo_registro, special): votes}
    from the copy's rows (dicts with CO_HF_COLUMNS), mesas and candidates summed.
    A list's votes are its own (SOLO_PARTIDO) plus every candidate's."""
    out = {}
    for r in records:
        reg = str(r.get("tipo_registro") or "").upper()
        special = fold(r.get("tipo_voto_especial")) if reg == "ESPECIAL" else ""
        key = (str(r.get("corporacion") or ""), str(r.get("circunscripcion_nombre") or r.get("circunscripcion") or ""),
               "" if special else str(r.get("cod_partido") or ""), "" if special else str(r.get("partido") or ""),
               "special" if special else "list", special)
        out[key] = out.get(key, 0) + int(r.get("votos") or 0)
    return out


def co_congress_events(sums):
    """{event: (title, rows)} from co_congress_sum's totals."""
    out = {}
    for (corp, circ, code, party, what, special), votes in sums.items():
        ev = co_congress_event(corp, circ)
        if not ev:
            continue
        event, title = ev
        rows = out.setdefault(event, (title, {}))[1]
        if what == "special":
            kind = CO_SPECIAL_HF.get(special)
            if not kind:
                raise Unreadable("an unknown special vote: {0!r}".format(special))
            key, label = {"blank": ("996", "Votos en blanco"), "null": ("997", "Votos nulos"),
                          "unmarked": ("998", "Tarjetas no marcadas")}[kind]
        else:
            if not code:
                raise Unreadable("a list with no party code in {0} {1}".format(corp, circ))
            # Keyed by the list's name: a party standing in many departments
            # has a code per department list in the House (Movimiento Político
            # Pacto Histórico under four), and the national table is by party.
            label = title_case(party) or "List " + code
            key, kind = fold(label), "party"
        row = rows.setdefault(key, {"option_key": key, "option": label, "party": label if kind == "party" else None,
                                    "kind": kind, "votes": 0})
        row["votes"] += votes
    if "co-2026-senate" not in out or "co-2026-house" not in out:
        raise Unreadable("the copy has no Senate national list or no House territorial seats: {0}".format(sorted(out)))
    return {event: (title, with_shares(list(rows.values()), ("party", "blank"))) for event, (title, rows) in out.items()}


PARSERS = {"co_mmv": parse_co_mmv, "uy_desglose": parse_uy_desglose, "uy_totales": parse_uy_totales,
           "pa_president": parse_pa_president, "pa_seats": parse_pa_seats}


# -- storing -------------------------------------------------------------------------

def store(conn, cc, event, poll_date, title, rows, url, stamp):
    ensure_schema(conn)
    conn.execute("DELETE FROM latam_election_results WHERE cc = ? AND event = ?", (cc, event))
    for r in rows:
        conn.execute("INSERT INTO latam_election_results (cc, event, poll_date, title, option_key, option, party, kind, votes, "
                     "share, seats, url, read_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                     (cc, event, poll_date, title, r["option_key"], r["option"], r.get("party"), r["kind"], r["votes"],
                      r.get("share"), r.get("seats"), url, stamp))
    conn.commit()
    return len(rows)


def stored(conn, cc, event):
    try:
        return conn.execute("SELECT COUNT(*) FROM latam_election_results WHERE cc = ? AND (event = ? OR event LIKE ?)",
                            (cc, event, event + "-%")).fetchone()[0]
    except Exception:                                       # noqa: BLE001 - no table yet
        return 0


def store_do(conn, by_year, url, stamp):
    n = 0
    for year, rows in by_year.items():
        n += store(conn, "do", "do-presidential-" + year, DO_DATES.get(year), "Presidential election " + year, rows, url, stamp)
    return n


# -- reading (the page) ------------------------------------------------------------------

def load_config(path=CONFIG):
    import yaml
    with open(path, encoding="utf-8") as handle:
        return (yaml.safe_load(handle) or {}).get("members", {})


def _rows(conn, sql, args=()):
    try:
        cur = conn.execute(sql, args)
    except Exception:                                       # noqa: BLE001
        return []
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def results(conn, cc):
    """{event: {title, poll_date, url, read_at, rows}} newest first."""
    out = {}
    for r in _rows(conn, "SELECT * FROM latam_election_results WHERE cc = ? ORDER BY poll_date DESC, event, votes DESC", (cc,)):
        ev = out.setdefault(r["event"], {"title": r["title"], "poll_date": r["poll_date"], "url": r["url"],
                                         "read_at": r["read_at"], "rows": []})
        ev["rows"].append(r)
    return out


def _iso(d):
    return str(d)[:10] if d else None


def last_key(x):
    return _iso(x.get("date")) or "{0}-99".format(x.get("year") or "")


def last_html(e, x):
    """A past election: its date where an official page we read gives it,
    else its year, 'date to be confirmed' and why (status tbc, no date)."""
    if x.get("status") == "tbc" or not x.get("date"):
        return ('{0} <span class="el-mu">(date to be confirmed)</span>: {1}<br><span class="el-mu" style="font-size:.76rem">'
                'Not confirmed: {2}</span>').format(e(str(x.get("year") or "")), e(x.get("what") or ""),
                                                    e(x.get("why") or "not read on an official page"))
    src = ' <a href="{0}" target="_blank" rel="noopener">source ↗</a>'.format(e(x["source"])) if x.get("source") else ""
    return "{0}: {1}{2}".format(e(_when(_iso(x["date"]))), e(x.get("what") or ""), src)


def coming_up(cfg, today):
    """[(date or None, year, cc, entry)] every next election, dated ones soonest first."""
    out = []
    t = today.isoformat()
    for cc, m in cfg.items():
        for n in m.get("next") or []:
            d = _iso(n.get("date"))
            if d and d < t:
                continue
            out.append((d, int(n.get("year") or (d or "9999")[:4]), cc, n))
    return sorted(out, key=lambda x: (x[0] is None, x[0] or "", x[1], x[2]))


# -- the page --------------------------------------------------------------------------

def _when(iso, year=True):
    d = datetime.date.fromisoformat(iso[:10])
    return d.strftime("%-d %b %Y") if year else d.strftime("%-d %b")


def _card(e, d, year, cc, n, country):
    status = n.get("status")
    if d:
        when = '<div class="el-d">{0}<b>{1}</b>{2}</div>'.format(e(_when(d)[-8:-5]), e(d[8:10].lstrip("0")), e(d[:4]))
        cd = '<span class="el-cd" data-cd="{0}">{1}</span>'.format(e(d), e(_when(d)))
    else:
        when = '<div class="el-d">Year<b style="font-size:1rem">{0}</b>no date</div>'.format(e(str(year)))
        cd = '<span class="el-cd past">{0}</span>'.format("to be confirmed" if status == "tbc" else "date not fixed yet")
    label = {"fixed": "fixed in law", "convened": "convened by the electoral body", "rule": "by the rule"}.get(status, "")
    src = ' · <a href="{0}" target="_blank" rel="noopener">source ↗</a>'.format(e(n["source"])) if n.get("source") else ""
    why = '<div class="w">{0}</div>'.format(e("Not confirmed: " + n["why"])) if n.get("why") else ""
    return ('<div class="el-c" data-k="{0}" style="border-left-color:transparent">{1}<div><div class="k">{2}</div>'
            '<div class="t">{3}</div><div class="w">{4}</div>{5}<div class="m">{6}<span class="el-mu">{7}{8}</span></div></div></div>').format(
        e(cc), when, e(country), e(n.get("what") or ""), e(n.get("rule") or ""), why, cd, e(label), src)


def _table(e, ev, show_seats=False, limit=None):
    rows = [r for r in ev["rows"] if r["kind"] in ("candidate", "party")]
    rows.sort(key=lambda r: -(r["votes"] or 0))
    extra = [r for r in ev["rows"] if r["kind"] in ("blank", "null", "unmarked")]
    body = "".join(
        '<tr><td><b>{0}</b>{1}</td><td class="n">{2}</td><td class="n">{3}</td>{4}</tr>'.format(
            e(r["option"] or ""), '<br><span class="el-mu">{0}</span>'.format(e(r["party"])) if r["party"] and r["party"] != r["option"] else "",
            "{0:,}".format(r["votes"]) if r["votes"] is not None else "",
            "{0:.1f}%".format(r["share"]) if r["share"] is not None else "",
            '<td class="n">{0}</td>'.format(r["seats"] if r["seats"] is not None else "") if show_seats else "")
        for r in rows[:limit] if True)
    more = len(rows) - (limit or len(rows))
    tail = ('<tr><td class="el-mu">{0} more with smaller shares</td><td></td><td></td>{1}</tr>'.format(more, "<td></td>" if show_seats else "")
            if more > 0 else "")
    tail += "".join('<tr><td class="el-mu">{0}</td><td class="n">{1:,}</td><td class="n">{2}</td>{3}</tr>'.format(
        e(r["option"]), r["votes"] or 0, "{0:.1f}%".format(r["share"]) if r["share"] is not None else "", "<td></td>" if show_seats else "")
        for r in extra)
    return ('<div class="el-wrap"><table class="el" style="min-width:0"><tr><th>{0}</th><th class="n">Votes</th><th class="n">Share</th>{1}</tr>'
            .format("Candidate" if any(r["kind"] == "candidate" for r in rows) else "Party", '<th class="n">Seats</th>' if show_seats else "")
            + body + tail + '</table></div>')


def country_results(e, cc, m, evs):
    """The Recent results block for one member."""
    name = m.get("name") or cc
    res = m.get("results") or {}
    if res.get("status") != "collected" or not evs:
        why = res.get("why") or "not collected yet (tools/pull_latam_elections.py fills it)"
        return '<div class="el-c" data-k="{0}" style="display:block"><h3 style="margin:0 0 .3rem">{1}</h3><p class="el-empty">Results not collected: {2}.</p></div>'.format(
            e(cc), e(name), e(why))
    blocks = []
    for key, ev in evs.items():
        if key == "uy-2024-totals":
            continue
        if cc == "do" and key != "do-presidential-2024":
            continue
        if cc == "co" and key.startswith(("co-2026-senate-", "co-2026-house-")):
            continue                                        # the special seats: stored, not drawn
        head = '<h3 style="margin:.6rem 0 .3rem">{0}{1}</h3>'.format(
            e(ev["title"]), " · " + e(_when(ev["poll_date"])) if ev["poll_date"] else "")
        note = ""
        if cc == "co":
            note = ('<p class="el-mu" style="font-size:.78rem">Every polling station\'s count (escrutinio) summed. Shares are of the '
                    'valid votes, blank votes included, as Colombian law counts them.{0}</p>').format(
                ' Votes by list, each list\'s own votes and its candidates\' summed, from the Registraduría\'s escrutinio file as '
                'republished on Hugging Face (<a href="{0}" target="_blank" rel="noopener">{1}</a>, CC BY 4.0); seats are not '
                'shown.'.format(e(CO_HF_URL), e(CO_HF_DATASET)) if key.startswith("co-2026-senate") or key.startswith("co-2026-house") else "")
        if key == "uy-2024-national":
            tot = {r["option_key"]: r["votes"] for r in evs.get("uy-2024-totals", {}).get("rows", [])}
            if tot:
                note = ('<p class="el-mu" style="font-size:.78rem">Votes by party (lema), every polling station summed; shares are of '
                        'the votes for parties. {0:,} blank and {1:,} annulled votes of {2:,} cast. The run-off (November 2024) has '
                        'no open dataset.</p>').format(
                    tot.get("TotalEnBlanco", 0), tot.get("TotalAnulados", 0), tot.get("TotalVotosEmitidos", 0))
        if cc == "do":
            prev = {r["option_key"]: r["share"] for r in evs.get("do-presidential-2020", {}).get("rows", [])}
            if prev:
                note = '<p class="el-mu" style="font-size:.78rem">Every province and the vote abroad summed. 2020 shares: {0}.</p>'.format(
                    e("; ".join("{0} {1:.1f}%".format(r["option"], prev[r["option_key"]])
                                for r in sorted(ev["rows"], key=lambda r: -(r["votes"] or 0))[:3] if prev.get(r["option_key"]) is not None)))
        blocks.append(head + note + _table(e, ev, show_seats=key == "pa-2024-assembly", limit=8))
    src = '<p class="el-mu" style="font-size:.78rem;margin:.4rem 0 0">Source: <a href="{0}" target="_blank" rel="noopener">{1} ↗</a> ({2}), read {3}.{4}</p>'.format(
        e(PAGES.get(cc) or res.get("url") or ""), e(res.get("source") or ""), e(res.get("licence") or ""),
        e(_when(max(ev["read_at"] for ev in evs.values())[:10])),
        " Not collected: " + e(res["not_collected"]) + "." if res.get("not_collected") else "")
    return '<div class="el-c" data-k="{0}" style="display:block"><h2 style="margin:0;font-size:1.05rem">{1}</h2>{2}{3}</div>'.format(
        e(cc), e(name), "".join(blocks), src)


def page_html(conn, name, today, cfg=None):
    from src import brand, country_site, elections_page as ep
    e = ep.e
    cfg = cfg if cfg is not None else load_config()
    order = [cc for cc in country_site.members("latam") if cc in cfg] + [cc for cc in cfg if cc not in country_site.members("latam")]
    cfg = {cc: cfg[cc] for cc in order}
    t = today.isoformat()
    ups = coming_up(cfg, today)
    dated = [u for u in ups if u[0]]
    year_on = (today + datetime.timedelta(days=365)).isoformat()
    soon = [u for u in dated if u[0] <= year_on]
    evs = {cc: results(conn, cc) for cc in cfg}
    collected = [cc for cc in cfg if evs[cc]]
    lasts = sorted([(_iso(x["date"]), cc, x) for cc, m in cfg.items() for x in (m.get("last") or [])
                    if x.get("date") and x.get("status") != "tbc" and _iso(x["date"]) <= t],
                   reverse=True)
    kpis = ('<div class="el-kpis"><div><b>{0}</b><span>{1}</span></div><div><b>{2}</b><span>dated elections in the next 12 months</span></div>'
            '<div><b>{3} of {4}</b><span>members with results collected</span></div><div><b>{5}</b><span>{6}</span></div></div>').format(
        e(_when(dated[0][0], False) + " " + dated[0][0][:4]) if dated else "None",
        "next poll: " + e(cfg[dated[0][2]]["name"]) if dated else "no dated election ahead",
        len(soon), len(collected), len(cfg), e(_when(lasts[0][0], False) + " " + lasts[0][0][:4]) if lasts else "None",
        "last poll: " + e(cfg[lasts[0][1]]["name"]) if lasts else "")
    seg = ('<div class="el-bar"><div class="el-seg" id="el-upseg"><button data-v="" class="on">All</button>' + "".join(
        '<button data-v="{0}">{1}</button>'.format(e(cc), e(cfg[cc]["name"])) for cc in cfg if any(u[2] == cc for u in ups)) +
           '</div><span class="el-mu" style="font-size:.8rem">{0} listed</span></div>'.format(len(ups)))
    sec1 = ('<section class="el-sec" id="coming-up"><h2>Coming up</h2><p class="el-lede">Every member\'s next elections, soonest '
            'first. A date is shown only where the law fixes it or the electoral body has convened it; otherwise the year and '
            'the rule, and no countdown. The countdown is worked out in your browser.</p>' + seg +
            '<div class="el-list" id="el-up">' + "".join(_card(e, d, y, cc, n, cfg[cc]["name"]) for d, y, cc, n in ups) +
            '</div></section>')
    sec2 = ('<section class="el-sec" id="results"><h2>Recent results</h2><p class="el-lede">The last national election\'s '
            'results where an official open-data file publishes them: Colombia, Uruguay, Panama and the Dominican Republic. '
            'Each other member says why its results are not collected.</p><div class="el-list">' +
            "".join(country_results(e, cc, cfg[cc], evs[cc]) for cc in sorted(cfg, key=lambda c: (not evs[c], order.index(c)))) +
            '</div></section>')
    rows = []
    for cc, m in cfg.items():
        last = sorted(m.get("last") or [], key=last_key)
        nxt = [u for u in ups if u[2] == cc]
        rows.append('<tr><td><b>{0}</b><br><span class="el-mu">{1}</span></td><td>{2}</td><td>{3}</td><td class="el-mu">{4}</td><td>{5}</td></tr>'.format(
            e(m["name"]), e(m.get("body") or ""),
            "<br>".join(last_html(e, x) for x in last),
            "<br>".join(("{0}: ".format(e(_when(d))) if d else "{0}: ".format(y)) + e(n.get("what") or "") +
                        ('<br><span class="el-mu" style="font-size:.76rem">{0}</span>'.format(e(n.get("rule") or ""))) for d, y, _c, n in nxt),
            e(m.get("basis") or ""),
            "collected" if evs[cc] else '<span class="el-mu">not collected: {0}</span>'.format(
                e((m.get("results") or {}).get("why") or "awaiting the first read"))))
    sec3 = ('<section class="el-sec" id="glance"><h2>Members at a glance</h2><p class="el-lede">Each member\'s last elections, the '
            'next ones with the rule each date comes from, the legal basis, and whether its results are collected. Kept by hand '
            'in config/latam_elections.yaml, checked 29 October 2026.</p><div class="el-wrap"><table class="el"><tr><th>Country</th>'
            '<th>Last elections</th><th>Next</th><th>Legal basis</th><th>Results</th></tr>' + "".join(rows) + '</table></div></section>')
    foot = ('<p class="el-foot">Sources: Colombia, Registraduría Nacional del Estado Civil, "Históricos de resultados electorales", '
            'Observatorio, observatorio.registraduria.gov.co{0}; the Congress 2026 escrutinio file as republished by '
            'ahenaor/colombia-congreso-2026-escrutinio on Hugging Face (CC BY 4.0). Uruguay, Corte Electoral, catalogodatos.gub.uy (Licencia de Datos '
            'Abiertos del Uruguay). Panama, Tribunal Electoral, datosabiertos.gob.pa (CC0). Dominican Republic, Oficina Nacional '
            'de Estadística, datos.gob.do (ODbL). El Salvador\'s date: the TSE\'s own site. Dates and rules: each constitution and '
            'electoral law as cited, by hand.</p>').format(
        ", read " + e(_when(max(ev["read_at"] for ev in evs["co"].values())[:10])) if evs.get("co") else "")
    return ("<!doctype html><html lang=\"en-GB\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>Elections · CitizenGO staff</title>"
            "<link href=\"https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&display=swap\" rel=\"stylesheet\">"
            "<style>body{font-family:Roboto,-apple-system,'Segoe UI',sans-serif;color:#20242a;margin:0}/*__BRAND_CSS__*/" + ep.CSS +
            "</style></head><body>" + brand.header("Elections · " + e(name) + " · as of " + e(_when(t)), "Elections") + kpis +
            '<nav class="el-nav"><a href="#coming-up">Coming up</a><a href="#results">Recent results</a>'
            '<a href="#glance">Members at a glance</a></nav>' + sec1 + sec2 + sec3 + foot +
            "<script>" + ep.JS + "</script></body></html>")


def write(site_dir, code, name, conn, today):
    from src import brand, home_page
    path = os.path.join(site_dir, code, "elections.html")
    if os.path.exists(path):
        os.remove(path)
    if code != "latam":
        return []
    today = today if isinstance(today, datetime.date) else datetime.date.fromisoformat(str(today)[:10])
    try:
        cfg = load_config()
    except (OSError, ValueError):
        return []
    if not cfg:
        return []
    page = page_html(conn, name, today, cfg)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(brand.inject(page), "{0}/elections.html".format(code)))
    return [path]
