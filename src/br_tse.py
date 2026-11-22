"""The Tribunal Superior Eleitoral's open-data results files, read offline
(29 October 2026, the Brazil Elections and Constituencies pages). Shared by
tools/pull_br_elections.py and tools/pull_br_seat_results.py; this module
fetches nothing.

THE FILES. The TSE publishes each general election's results on its CDN
(cdn.tse.jus.br/estatistica/sead/odsele/; robots.txt is a 404, so no rules),
one zip per kind and year, listed on its CKAN portal's dataset page
(dadosabertos.tse.jus.br/dataset/resultados-<year>; that portal's /api/ and
?q= are disallowed, Crawl-delay 10). Each zip holds one CSV per state
(_AC.csv ... _TO.csv), the presidential race (_BR.csv) and all of them in
one (_BRASIL.csv); Latin-1, ';'-separated, every value quoted. Measured from
the Mac Mini on 29 October 2026:

  consulta_cand_<year>              every candidacy and its outcome          3 MB (2026)
                                    (DS_SIT_TOT_TURNO: ELEITO, ELEITO POR QP,
                                    ELEITO POR MÉDIA, SUPLENTE, NÃO ELEITO,
                                    2º TURNO)
  votacao_partido_munzona_<year>    votes per party, municipality and zone  23 MB
  detalhe_votacao_munzona_<year>    electorate, turnout, blank and null      4 MB
  votacao_candidato_munzona_<year>  votes per candidate, municipality, zone 455 MB

The 2026 files were rewritten on 29 October 2026 and carry the second round
of 25 October (NR_TURNO 2: the President and six governors). The 2022 and
2018 files have the same columns, but for a few vote-count names (votes()).

SUPPLEMENTARY ELECTIONS ARE NOT THE GENERAL ELECTION. A year's files also
carry the eleições suplementares held later for an office of that cycle
(CD_TIPO_ELEICAO 1): the 2022 files Roraima's governor on 21 June 2026
(CD_ELEICAO 6278), the 2018 files Mato Grosso's senator on 26 April and 15
November 2020. rows() keeps the ordinary election only (CD_TIPO_ELEICAO 2),
so a result is always the general election's.

The consulta_cand file also carries each candidate's CPF, electoral title,
date of birth, e-mail, gender, race, marital status, education and
occupation. NONE of that is read or stored: candidacy() keeps the name on
the ballot, the party, the office, the state and the outcome only.

Licence: the TSE's open data, credited as CREDIT on every page that uses it.
"""

from __future__ import annotations

import csv
import datetime
import io
import zipfile

CDN = "https://cdn.tse.jus.br/estatistica/sead/odsele/"
PORTAL = "https://dadosabertos.tse.jus.br/dataset/resultados-{0}"
HOST = "cdn.tse.jus.br"
CREDIT = "Tribunal Superior Eleitoral (TSE), Portal de Dados Abertos (dadosabertos.tse.jus.br), CC BY 4.0"
KINDS = ("consulta_cand", "votacao_partido_munzona", "detalhe_votacao_munzona", "votacao_candidato_munzona")

UFS = (("AC", "Acre"), ("AL", "Alagoas"), ("AP", "Amapá"), ("AM", "Amazonas"), ("BA", "Bahia"), ("CE", "Ceará"),
       ("DF", "Distrito Federal"), ("ES", "Espírito Santo"), ("GO", "Goiás"), ("MA", "Maranhão"),
       ("MT", "Mato Grosso"), ("MS", "Mato Grosso do Sul"), ("MG", "Minas Gerais"), ("PA", "Pará"),
       ("PB", "Paraíba"), ("PR", "Paraná"), ("PE", "Pernambuco"), ("PI", "Piauí"), ("RJ", "Rio de Janeiro"),
       ("RN", "Rio Grande do Norte"), ("RS", "Rio Grande do Sul"), ("RO", "Rondônia"), ("RR", "Roraima"),
       ("SC", "Santa Catarina"), ("SP", "São Paulo"), ("SE", "Sergipe"), ("TO", "Tocantins"))
UF_NAMES = dict(UFS)
REGIONS = {"Norte": ("AC", "AP", "AM", "PA", "RO", "RR", "TO"),
           "Nordeste": ("AL", "BA", "CE", "MA", "PB", "PE", "PI", "RN", "SE"),
           "Centro-Oeste": ("DF", "GO", "MT", "MS"), "Sudeste": ("ES", "MG", "RJ", "SP"),
           "Sul": ("PR", "RS", "SC")}
REGION_OF = {uf: r for r, ufs in REGIONS.items() for uf in ufs}

# DS_CARGO (any case) -> our office key. Vice-presidents, vice-governors and
# the senators' alternates (suplentes) are elected on their principal's ticket
# and are not stored.
OFFICES = {"PRESIDENTE": "president", "GOVERNADOR": "governor", "SENADOR": "senator",
           "DEPUTADO FEDERAL": "federal_deputy", "DEPUTADO ESTADUAL": "state_deputy",
           "DEPUTADO DISTRITAL": "state_deputy"}
OFFICE_NAMES = {"president": "President", "governor": "Governor", "senator": "Senator",
                "federal_deputy": "Federal deputy", "state_deputy": "State deputy"}
# DS_SIT_TOT_TURNO -> elected (1), into the second round (2), not (0).
ELECTED = {"ELEITO": 1, "ELEITO POR QP": 1, "ELEITO POR MÉDIA": 1, "MÉDIA": 1, "2º TURNO": 2}


class Unreadable(ValueError):
    """A TSE zip that is not the file we asked for."""


def url(kind, year):
    return "{0}{1}/{1}_{2}.zip".format(CDN, kind, year)


def office(ds_cargo):
    return OFFICES.get(" ".join((ds_cargo or "").upper().split()))


def status(ds_sit):
    """(elected code, the TSE's words) for DS_SIT_TOT_TURNO; '#NULO' is no outcome."""
    words = " ".join((ds_sit or "").upper().split())
    if words.startswith("#NULO") or words == "#NE":
        return 0, ""
    return ELECTED.get(words, 0), words


def _int(value):
    try:
        return int(str(value).strip() or 0)
    except ValueError:
        return 0


def votes(row):
    """A candidate's (or party's nominal) valid votes in one row: 2022 on
    print QT_VOTOS_NOMINAIS_VALIDOS; 2018 QT_VOTOS_NOMINAIS."""
    if "QT_VOTOS_NOMINAIS_VALIDOS" in row:
        return _int(row["QT_VOTOS_NOMINAIS_VALIDOS"])
    return _int(row.get("QT_VOTOS_NOMINAIS"))


def list_votes(row):
    """A party's list (legenda) votes in one votacao_partido row, the votes
    for candidates converted to the party included."""
    if "QT_TOTAL_VOTOS_LEG_VALIDOS" in row:
        return _int(row["QT_TOTAL_VOTOS_LEG_VALIDOS"])
    return _int(row.get("QT_VOTOS_LEGENDA_VALIDOS"))


def iso(day):
    """'04/10/2026' -> '2026-10-04' ('' when it is not a date)."""
    try:
        return datetime.datetime.strptime((day or "").strip(), "%d/%m/%Y").date().isoformat()
    except ValueError:
        return ""


def members(raw, kind, year):
    """The CSV members of a zip to read: the all-states file (_BRASIL.csv)
    alone when it is there, else every per-state file and _BR.csv."""
    try:
        zf = zipfile.ZipFile(io.BytesIO(raw) if isinstance(raw, (bytes, bytearray)) else raw)
    except zipfile.BadZipFile as exc:
        raise Unreadable("not a zip: {0}".format(exc)) from exc
    names = [n for n in zf.namelist() if n.lower().endswith(".csv") and n.split("/")[-1].startswith(kind)]
    if not names:
        raise Unreadable("no {0} CSV in the zip".format(kind))
    whole = [n for n in names if n.upper().endswith("_BRASIL.CSV")]
    return zf, (whole or sorted(names))


def rows(raw, kind, year, ufs=None):
    """Every row of a TSE zip as a dict, streamed member by member (a 455 MB
    zip is never unpacked to disk). ufs limits the per-state rows read."""
    zf, names = members(raw, kind, year)
    for name in names:
        with zf.open(name) as handle:
            reader = csv.reader(io.TextIOWrapper(handle, encoding="latin-1", newline=""), delimiter=";")
            try:
                head = next(reader)
            except StopIteration:
                continue
            if "SG_UF" not in head or "NR_TURNO" not in head:
                raise Unreadable("{0}: not a results file (no SG_UF / NR_TURNO)".format(name))
            for values in reader:
                row = dict(zip(head, values))
                if (row.get("CD_TIPO_ELEICAO") or "2").strip() != "2":
                    continue                     # an eleição suplementar, not the general election
                if ufs and row.get("SG_UF") not in ufs:
                    continue
                yield row


def candidacy(row):
    """The parts of a consulta_cand row we keep, or None for an office we
    do not store. Never the CPF, title, birth date, e-mail or the rest."""
    off = office(row.get("DS_CARGO"))
    if not off:
        return None
    won, words = status(row.get("DS_SIT_TOT_TURNO"))
    return {"year": _int(row.get("ANO_ELEICAO")), "round": _int(row.get("NR_TURNO")) or 1,
            "date": iso(row.get("DT_ELEICAO")), "uf": (row.get("SG_UF") or "").strip(), "office": off,
            "sq": (row.get("SQ_CANDIDATO") or "").strip(), "number": (row.get("NR_CANDIDATO") or "").strip(),
            "name": " ".join((row.get("NM_URNA_CANDIDATO") or row.get("NM_CANDIDATO") or "").split()),
            "party": (row.get("SG_PARTIDO") or "").strip(), "federation": _clean(row.get("SG_FEDERACAO")),
            "elected": won, "status": words, "generated": iso(row.get("DT_GERACAO"))}


def _clean(value):
    value = " ".join((value or "").split())
    return "" if value.startswith("#NULO") or value == "#NE" else value


def first_sunday_of_october(year):
    day = datetime.date(year, 10, 1)
    return day + datetime.timedelta(days=(6 - day.weekday()) % 7)


def last_sunday_of_october(year):
    day = datetime.date(year, 10, 31)
    return day - datetime.timedelta(days=(day.weekday() + 1) % 7)


def polling_days(year):
    """(first round, second round) under CF arts. 28, 29 II and 77: the first
    Sunday of October and, where needed, the last Sunday of October."""
    return first_sunday_of_october(year), last_sunday_of_october(year)
