"""The single-chamber Congress's members for a past period, from the Congress's
own bill register (10 December 2026), so the SICR vote records
(tools/pe_sicr_votes.py) can name their voters.

    python3 tools/pe_congress_roster.py --period 2021          # the 2021-2026 Congress
    python3 tools/pe_congress_roster.py --period 2021 --relink # and link stored votes

SOURCE. SPLey (`api.congreso.gob.pe/spley-portal-service/proyecto-ley/
lista-con-filtro`, the request tools/pe_rollcalls.py sends) lists every
proposal of a period with its authors, "Surname Surname, Given Names" as the
Congress spells them. A member of the period is a name that authors a
congressional proposal ('NNNN/YYYY-CR'); the executive's, the courts' and the
citizens' proposals are left out. A member who authored nothing in five years
is not on it, and their printed votes stay gaps. SPLey holds 2021 onward
only.

2016-2021 (10 December 2026) was two Congresses, the one elected in 2016
(dissolved 30 September 2019) and the one elected in January 2020, so it is
two rosters, both from the 2016-2021 bill register (Lotus Notes,
www2.congreso.gob.pe/Sicr/TraDocEstProc/CLProLey2016.nsf):
  * 2020 (2020-2021): the register's search form lists its authors
    ("SURNAMES  GIVEN NAMES", two spaces between), 137 names: the 2020
    Congress's 130 and their replacements;
  * 2016 (2016-2019): each proposal's page lists its authors the same way;
    every congressional proposal presented before 1 October 2019 is read
    (4,849; the register answers each in about 25 s, so it fills over several
    runs, resumable: pe_roster_docs remembers each; each run relinks).
SICR's 2016 files hold both Congresses' votes: a vote is linked against the
roster of the Congress sitting on its date.

2011-2016 and 2006-2011 (10 December 2026): each Congress's own register's
search form lists its authors, as 2020's does (131 names for 2011-2016). The
2006-2011 one prints no mark between surnames and given names; the Congress's
own vote records print the comma, and a name is cut where they cut it.

STORE. pe_members, chamber 'congreso', member_key 'congreso/<period>/<slug>',
period '2021-2026'. Never deleted; a name seen again is stamped last_seen.

LINKING (--relink). A printed vote name is linked to a member only when it
matches exactly one member of the period, accent-folded, surnames and given
names as prefixes (the record cuts long names to its column), or is so few
letters from one member, and so many from every other, that it can be no one
else's (resolve_near, resolve_loose); anything else stays unlinked (member_key NULL, the name as printed) and is a gap, never a
guess. Only votes still unlinked are touched.
"""
from __future__ import annotations

import argparse
import collections
import datetime
import functools
import json
import html
import time
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, pe_store  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.robots_guard import guard  # noqa: E402

import pe_rollcalls as rc  # noqa: E402
from pe_rollcalls import fold  # noqa: E402

FEED = "pe-congress-roster"
PERIODS = {2021: ("2021-2026", "2021-07-26", "2026-07-26"),
           2020: ("2020-2021", "2020-03-16", "2021-07-26"),
           2016: ("2016-2019", "2016-07-27", "2019-10-01"),
           2011: ("2011-2016", "2011-07-27", "2016-07-27"),
           2006: ("2006-2011", "2006-07-27", "2011-07-27")}
# Periods one register's search form lists the members of, and that form.
FORMS = {2020: ("2016-2021", "CLProLey2016.nsf/searchFormv2?OpenForm"),
         2011: ("2011-2016", "CLProLey2011.nsf/searchFormv2?OpenForm"),
         2006: ("2006-2011", "CLProLey2006.nsf/searchForm?OpenForm")}
# SICR's file periods that hold more than one Congress's votes.
SICR_SPLIT = {2016: (2016, 2020)}
# 2006-2011 authors no vote record says where to cut, as it spells them another
# way ('Pérez Treviño', 'Claudio Mauricio', 'Teixeira') or prints no comma
# (Valle Riestra); cut by hand, 15 December 2026.
CUTS = {2006: ("Bedoya de Vivanco, Javier Alonso", "Fujimori Fujimori, Santiago",
               "Hildebrandt Pérez-Treviño, Martha", "Mulder Bedoya, Claude Maurice",
               "Rivas Texeira, Martín Amado",
               "Valle Riestra Gonzales Olaechea, Javier Maximiliano Alfredo Hipól")}
# Members the register's authors list leaves out, though the Congress's records
# print them in every vote of their time: Javier Diez Canseco (died in May 2013)
# and Michael Urtecho (to December 2013).
EXTRA = {2011: ("DIEZ CANSECO CISNEROS, JAVIER", "URTECHO MEDINA, WILSON MICHAEL")}
THROTTLE_S = 2.0
REGISTERS = "https://www2.congreso.gob.pe/Sicr/TraDocEstProc/"
REGISTER = REGISTERS + "CLProLey2016.nsf/"
REGISTER_VIEW = REGISTER + "Local%20Por%20Numero?OpenView&Start={0}&Count=1000"


def period_of(date, periods=None):
    """The roster period (a PERIODS key) whose Congress sat on `date`, or None."""
    for p in (periods or PERIODS):
        _, start, end = PERIODS[p]
        if date and start <= date < end:
            return p
    return None


def _decode(raw):
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("iso-8859-1")


def register_name(text):
    """'Glave Remy  Marisa' (two spaces between surnames and given names) ->
    'Glave Remy, Marisa'; None without the two spaces."""
    text = html.unescape(text or "").replace("\xa0", " ").strip(" ,")
    if not re.search(r"\S {2,}\S", text):
        return None
    s, g = re.split(r" {2,}", text, maxsplit=1)
    return "{0}, {1}".format(re.sub(r"\s+", " ", s).strip(), re.sub(r"\s+", " ", g).strip())


def form_authors(page):
    """The 2020 Congress's members: the register search form's authors list."""
    m = re.search(r'<select[^>]*name="word3"[^>]*>(.*?)</select>', page, re.S | re.I)
    out = {}
    for opt in re.findall(r"<option[^>]*>([^<\n]*)", m.group(1) if m else "", re.I):
        name = register_name(opt)
        if name:
            out[name] = 1
    return out


def form_unsplit(page):
    """The 2006-2011 register's authors: names with no mark between surnames
    and given names ('Abugattás Majluf Daniel Fernando')."""
    m = re.search(r'<select[^>]*name="word3"[^>]*>(.*?)</select>', page, re.S | re.I)
    out = []
    for opt in re.findall(r"<option[^>]*>([^<\n]*)", m.group(1) if m else "", re.I):
        name = re.sub(r"\s+", " ", html.unescape(opt).replace("\xa0", " ")).strip()
        if name and not name.startswith("<"):
            out.append(name)
    return out


def split_by_votes(names, printed):
    """({'Surnames, Given': 1}, [names not split]): each unsplit name cut where
    the vote records print the comma. Only when every record that prints those
    surnames, and one of the given names, cuts it in the same place."""
    cuts = {}
    for p in printed:
        sur, _, given = p.partition(",")
        key = tuple(fold(sur).upper().split())
        if key and given.strip():
            cuts.setdefault(key, set()).update(fold(given).upper().split())
    out, left = {}, []
    for name in names:
        words = name.split()
        up = [fold(w).upper() for w in words]
        at = [i for i in range(1, len(words)) if cuts.get(tuple(up[:i]), set()) & set(up[i:])]
        if len(at) == 1:
            out["{0}, {1}".format(" ".join(words[:at[0]]), " ".join(words[at[0]:]))] = 1
        else:
            left.append(name)
    return out, left


def view_rows(page):
    """[(doc path, number, presented ISO date)] of one register view page."""
    out = []
    for path, num, pres in re.findall(
            r'href="([^"]+\?OpenDocument)">(\d{5})</a>.*?<td[^>]*>.*?</td>\s*<td[^>]*><font[^>]*>'
            r'(\d\d/\d\d/\d{4})</font>', page, re.S):
        mm, dd, yy = pres.split("/")
        out.append((html.unescape(path), num, "{0}-{1}-{2}".format(yy, mm, dd)))
    return out


def doc_authors(page):
    """(proponent, [authors]) of one proposal's page."""
    prop = re.search(r"Proponente:.*?<font[^>]*>([^<]*)</font>", page, re.S)
    grp = re.search(r"Grupo Parlamentario:.*?<p>(.*?)</td>", page, re.S)
    names = []
    if grp:
        text = re.sub(r"<[^>]+>", "", grp.group(1))
        names = [n for n in (register_name(x) for x in text.split(",")) if n]
    return (prop.group(1).strip() if prop else None), names


def authors_of(rows):
    """Congress members named as authors in SPLey rows: {name: count}."""
    out = {}
    for rec in rows:
        if not re.search(r"-CR\s*$", rec.get("proyectoLey") or ""):
            continue
        for name in (rec.get("autores") or "").split(";"):
            name = re.sub(r"\s+", " ", name).strip()
            if "," in name:
                out[name] = out.get(name, 0) + 1
    return out


def member_key(period_label, name):
    return "congreso/{0}/{1}".format(period_label, re.sub(r"[^a-z0-9]+", "-", fold(name).lower()).strip("-"))


def store_roster(conn, period, names, today):
    label = PERIODS[period][0]
    for name in sorted(names):
        conn.execute(
            "INSERT INTO pe_members (member_key, chamber, name, period, first_seen, last_seen) "
            "VALUES (?,?,?,?,?,?) ON CONFLICT(member_key) DO UPDATE SET last_seen=excluded.last_seen",
            (member_key(label, name), "congreso", name, label, today, today))
    conn.commit()
    return len(names)


@functools.lru_cache(maxsize=None)
def _key(text):
    """Folded, upper, punctuation out, and the two letters Tesseract confuses on
    these records read as one: V and W ('SILWANA', 'WARGAS'), I and T ('MAMANT',
    'NOELTA'). Both sides are read the same way, so this never joins two names
    that differ otherwise, and a name that then fits two members fits none."""
    t = fold(text or "").upper().replace("W", "V").replace("T", "I")
    return re.sub(r"\s+", " ", re.sub(r"[^A-Z ]", " ", t)).strip()


def resolve(members, name_raw):
    """resolve_once on the name as printed, then without a leading token the
    reader may have taken from the bancada column ('sP', 'AP-PIS', 'APPIS')."""
    hit = resolve_once(members, name_raw)
    toks = (name_raw or "").split()
    if hit is None and len(toks) > 2 and "," not in toks[0]:
        hit = resolve_once(members, " ".join(toks[1:]))
    clean = _unspecked(name_raw)
    if hit is None and clean != (name_raw or ""):
        hit = resolve_once(members, clean)
    return hit


def _unspecked(name_raw):
    """The name without what a speck or the seal left at its ends (13 December
    2026): ', SEGURA IZQUIERDO, CÉSAR', 'ALCORTA SUERO, LOURDES CU', 'APAZA
    ORDÓÑEZ, JUSTINIANO OSI'. The records print capitals only, so a last word
    with anything else in it, or of three letters or fewer, is no given name;
    the first given name always stays and has to be the member's."""
    s, comma, g = re.sub(r"^[\W_]+", "", name_raw or "").partition(",")
    toks = g.split()
    while len(toks) > 1 and (len(toks[-1]) <= 3 or not toks[-1].isalpha() or toks[-1] != toks[-1].upper()):
        toks.pop()
    return s + ", " + " ".join(toks) if comma and toks else s


def resolve_once(members, name_raw):
    """The one member a printed name names, or None. Surnames must be the
    member's (the record may cut the last one short); every printed given name
    must be one of the member's, in order, the last possibly cut short or an
    initial ('ERNESTO' for 'Carlos Ernesto', 'JUAN C' for 'Juan Carlos'). A name
    with no comma must be the member's whole name. Two or more candidates: None."""
    name = (name_raw or "").strip()
    if "," not in name and len(name.split()) > 1:
        # The nominal sheets of 2020-21 print surnames alone (src/pe_nominal.py).
        alone = [m[0] for m in members if _key(m[1]) == _key(name)]
        if len(alone) == 1:
            return alone[0]
    if "," in name:
        s_raw, g_raw = name.split(",", 1)
    else:
        s_raw, g_raw = name, None
    s, g = _key(s_raw), _key(g_raw or "").split()
    if not s:
        return None
    hits = []
    for m in members:
        ms, mg = _key(m[1]), _key(m[2]).split()
        if g_raw is None:
            if _key(m[1] + " " + m[2]) == s:
                hits.append(m[0])
            continue
        if not (ms == s or (len(s) >= 6 and ms.startswith(s))):
            continue
        i, ok = 0, bool(g)
        for j, tok in enumerate(g):
            last = j == len(g) - 1
            while i < len(mg) and not (mg[i] == tok or (last and (len(tok) >= 3 or len(tok) == 1) and mg[i].startswith(tok))):
                i += 1
            if i == len(mg):
                ok = False
                break
            i += 1
        if ok:
            hits.append(m[0])
    return hits[0] if len(hits) == 1 else None


def roster_index(conn, period):
    """[(key, surname, given, bancada)] of the period's Congress members."""
    out = []
    for key, name, bancada in conn.execute(
            "SELECT member_key, name, bancada FROM pe_members WHERE chamber='congreso' AND period=?",
            (PERIODS[period][0],)):
        s, g = rc._surname_given(name or "")
        out.append((key, s, g, bancada))
    return out


# A name the register and the vote records print too differently to compare:
# Gladys Echaíz Ramos, viuda de Núñez Izaga, is 'Echaíz de Núñez Izaga' in one
# and 'Echaíz Ramos Vda de Núñez' in the other.
# Claude Maurice Mulder Bedoya votes as 'MULDER BEDOYA, MAURICIO'; Tito Valle
# Ramírez as 'WILLYAM TITO'; Carmen Rosa Núñez Campos as 'NÚÑEZ DE ACUÑA' to 19
# November 2015 and 'NÚÑEZ CAMPOS' from the 25th, never both in one vote (the
# register misplaces her comma); María Teresa Céspedes Cárdenas as 'CÉSPEDES
# CÁRDENAS DE VELÁSQUEZ'. Each pair of surnames is one member's in that Congress
# (checked 13 December 2026). Keys are written as _key reads them.
# (Written as _key reads them: T as I, W as V.) The ruled sheets of 17 February
# 2026 print surnames and one given name, read with letters lost; each below fits
# one member of the Congress only (18 December 2026).
ALIASES = {2021: {"ECHAIZ RAMOS": "congreso/2021-2026/echaiz-de-nunez-izaga-gladys-margot",
                  "ECHA RAMOS YDA DE NUNEZ": "congreso/2021-2026/echaiz-de-nunez-izaga-gladys-margot",
                  "ECHAN RAMOS YDA DE NUNEZ": "congreso/2021-2026/echaiz-de-nunez-izaga-gladys-margot",
                  "BUSIAMANIE ERNESIO": "congreso/2021-2026/bustamante-donayre-carlos-ernesto",
                  "BLSIAMANIE ERNESIO": "congreso/2021-2026/bustamante-donayre-carlos-ernesto",
                  "EUSIAMANIE ERNESIO": "congreso/2021-2026/bustamante-donayre-carlos-ernesto",
                  "JERIORE": "congreso/2021-2026/jeri-ore-jose-enrique",
                  "JERIOAE": "congreso/2021-2026/jeri-ore-jose-enrique",
                  "SP AZURIIN LOAYZA": "congreso/2021-2026/azurin-loayza-alfredo"},
           2020: {"CESPEDES CARDENAS DE": "congreso/2020-2021/cespedes-cardenas-maria-teresa"},
           2016: {"MULDER BEDOYA": "congreso/2016-2019/mulder-bedoya-claude-maurice",
                  "HERESI CHICOMA": "congreso/2016-2019/heresi-chicoma-saleh-carlos-salvador",
                  "CHOQUEHUANCA DE": "congreso/2016-2019/choquehuanca-de-villanueva-ana-maria",
                  "PONCE VILLARREAL": "congreso/2016-2019/ponce-villarreal-de-vargas-yesenia"},
           2006: {"MULDER BEDOYA": "congreso/2006-2011/mulder-bedoya-claude-maurice",
                  "BELMONI CASSINELLI": "congreso/2006-2011/belmont-cassinelli-ricardo"},
           2011: {"MULDER BEDOYA": "congreso/2011-2016/mulder-bedoya-claude-maurice",
                  "OMONIE DURAND": "congreso/2011-2016/omonte-durand-maria-del-carmen",
                  "ANDRADE CARMONA": "congreso/2011-2016/andrade-carmona-fernando",
                  "PEREZ IELLO DE": "congreso/2011-2016/perez-tello-de-rodriguez-maria-soledad",
                  "VALLE RAMIREZ": "congreso/2011-2016/valle-ramirez-tito",
                  "NUNEZ DE ACUNA": "congreso/2011-2016/nunez-campos-carmen-rosa",
                  "NUNEZ CAMPOS": "congreso/2011-2016/nunez-campos-carmen-rosa"}}
# The same members' names as the records print them in full, for a misread one.
PRINTED = {2006: ("MULDER BEDOYA CLAUDIO MAURICIO", "BELMONT CASSINELLI RICARDO PABLO"),
           2011: ("OMONTE DURAND DE DYER MARIA", "ANDRADE CARMONA FERNANDO JUAN", "VALLE RAMIREZ WILLYAM TITO",
                  "NUNEZ DE ACUNA ROSA", "PEREZ TELLO DE RODRIGUEZ MARIA SOL"),
           2016: ("CHOQUEHUANCA DE V ANA MARIA", "PONCE VILLARREAL DE V YESENIA"),
           2020: ("CESPEDES CARDENAS DE VELASQUEZ M",),
           2021: ("ECHAIZ RAMOS VDA DE NUNEZ GLADYS",)}
NEAR = 3        # letters a misread name may differ by ...
CLEAR = 4       # ... when the next member is at least this many further off


def _distance(a, b):
    """Levenshtein."""
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        new = [i]
        for j, y in enumerate(b, 1):
            new.append(min(row[j] + 1, new[-1] + 1, row[j - 1] + (x != y)))
        row = new
    return row[-1]


DIGITS = str.maketrans("013458", "OLJASB")


def _read(text):
    """_key, with the V Tesseract reads as 'VW' or 'WV' put back, and a digit
    inside a word as the letter it stands for ('Cassine11i', '305É')."""
    text = re.sub(r"(?=\S*[^\W\d_])\S+", lambda m: m.group(0).translate(DIGITS), text or "")
    return _key(text).replace("VV", "V")


def resolve_near(members, name_raw):
    """The member a misread name can only be ('HETIDINGER BALLESTEROS, MNELCY'
    is Heidinger Ballesteros, Nelcy): at most NEAR letters off, with every other
    member of that Congress CLEAR letters further. None otherwise."""
    s, _, g = (name_raw or "").partition(",")
    s, g = _read(s), _read(g)
    if len(s) < 8 or len(g) < 3:
        return None
    n, found = len(g.split()), []
    for m in members:
        mg = _read(m[2]).split()
        found.append((_distance(s, _read(m[1])) + min(
            _distance(g, " ".join(mg[:n])), _distance(g, " ".join(mg))), m[0]))
    found.sort()
    if found and found[0][0] <= NEAR and (
            len(found) == 1 or found[1][0] >= found[0][0] + CLEAR):
        return found[0][1]
    return None


def _far(a, b, most):
    """True when the letters alone put two names more than `most` apart."""
    return abs(len(a) - len(b)) > most or sum((_letters(a) - _letters(b)).values()) > most


_letters = functools.lru_cache(maxsize=None)(collections.Counter)


def printings(members, period):
    """{member key: [(a name the record may print for them, its given names)]}:
    the surnames with the given names cut after each, with any one of them, or
    alone (the sheets of 2020-21), and PRINTED."""
    out = {}
    for m in members:
        s, g = _read(m[1]), _read(m[2]).split()
        out[m[0]] = [(s + " " + " ".join(g[:j]), j) for j in range(1, len(g) + 1)] + [
            (s + " " + x, 1) for x in g[1:]] + [(s, 0)]
    for name in PRINTED.get(period, ()):
        for start, key in ALIASES[period].items():
            if _key(name).startswith(start) and key in out:
                out[key].append((_read(name), 1))
    return out


def resolve_loose(names, name_raw):
    """The member a badly misread name can only be, from printings(): whatever
    stands for the comma ('DIEZ CANSECO CISNEROS. JAVIER'), with the group read
    into it ('AP-FA DIEZ ...'), a letter or two off in surnames alone ('HUAMAN
    MACHACA'), or the front lost or spoilt and the rest, a surname and the given
    names, exact ('ROQUE, JESÚS ORLANDO', 'LAR IDES GAVIDIA, WALTER').
    Every other member has to be CLEAR letters further off, or not to end so."""
    toks = _read(name_raw).split()
    for cut in (0, 1, 2):
        t = " ".join(toks[cut:])
        if len(t) < 10 or len(toks) < cut + 2 or any(len(w) > 6 for w in toks[:cut]):
            break
        found = []
        for key, prints in names.items():
            near = [(_distance(t, x), not given) for x, given in prints if not _far(t, x, NEAR + CLEAR)]
            if near:
                found.append(min(near) + (key,))
        found.sort()
        if found and found[0][0] <= min(len(t) // 6, NEAR - found[0][1]) and (
                len(found) == 1 or found[1][0] >= found[0][0] + CLEAR):
            return found[0][2]
    for cut in range(len(toks) - 1):
        t = " ".join(toks[cut:])
        if len(t) < 12:
            break
        hits = {key for key, prints in names.items() for x, given in prints
                if 0 < given < len(toks) - cut and (" " + x if cut else x).endswith((" " if cut else "") + t)}
        if hits:
            return hits.pop() if len(hits) == 1 else None
    return None


SPOILT = 0.4    # of a name's letters, at most, when only the day's few missing members can be meant


def who_is_missing(names, free, members):
    """{name: member_key}: whom each badly misread name of one vote can only be
    (15 December 2026). Every sheet prints every member once, so a name the stamp
    or a pen spoilt ('fono ASCONACEN DERÓN, WALTER YONNI') is one of free: the
    members on that day's other sheets and not linked on this one. It has to be
    within SPOILT of one, CLEAR letters further from each other, and no second
    name of the vote may be that member's too."""
    full = {m[0]: (_read(m[1] + " " + m[2]), _read(m[1])) for m in members if m[0] in free}
    best = {}
    for name in names:
        t = _read(name)
        if len(t) < 8:
            continue
        near = sorted((min([_distance(t, whole)] + ([] if "," in name else [_distance(t, alone)])), key)
                      for key, (whole, alone) in full.items())
        if near and near[0][0] <= len(t) * SPOILT and (len(near) == 1 or near[1][0] >= near[0][0] + CLEAR):
            best[name] = near[0][1]
    taken = collections.Counter(best.values())
    return {name: key for name, key in best.items() if taken[key] == 1}


LEFT = 0.6      # ... and of its letters, at most, wrong
NEARER = 2      # letters a spoilt name must be nearer its member than to anyone else, when the sheet has no other gap


def whoever_is_left(names, missing, members):
    """{name: member_key} for a sheet with exactly as many unlinked names as the
    day has members not linked on it (16 December 2026): each of them is one of
    those. A name is linked only to the one it is nearest to of the whole
    Congress, by NEARER letters, and only if it is that member's nearest name
    too; a name that says nothing stays unlinked."""
    if not names or len(names) != len(missing):
        return {}
    full = {m[0]: (_read(m[1] + " " + m[2]), _read(m[1])) for m in members}
    best = {}
    for name in names:
        t = _read(name)
        if len(t) < 8:
            continue
        near = sorted((min([_distance(t, whole)] + ([] if "," in name else [_distance(t, alone)])), key)
                      for key, (whole, alone) in full.items())
        if near[0][1] in missing and near[0][0] < len(t) * LEFT and (
                len(near) == 1 or near[1][0] >= near[0][0] + NEARER):
            best[name] = near[0][1]
    taken = collections.Counter(best.values())
    return {name: key for name, key in best.items() if taken[key] == 1}


def by_given_names(names, missing, members):
    """{name: member_key} where the stamp took the surname but left two given
    names whole ('TAGA PARARES, GUILLERMO ALEJANDRC'): linked when one member
    alone of that Congress has them, and is not on the sheet (16 December 2026)."""
    two = [(m[0], _read(" ".join(m[2].split()[:2]))) for m in members if len(m[2].split()) > 1]
    best = {}
    for name in names:
        t = _read(re.sub(r"\s+(?:SI|NO|LP|LE|LO|AUS|ABST)\W*$", "", name, flags=re.I))
        own = {key for key, g in two if len(g) >= 10 and len(t) >= len(g) and _distance(t[-len(g):], g) <= 1}
        if len(own) == 1 and own <= missing:
            best[name] = own.pop()
    taken = collections.Counter(best.values())
    return {name: key for name, key in best.items() if taken[key] == 1}



def _close(word, other):
    """A misread word and a printed one: one letter off (two from eight letters),
    or the word the end of the other, of seven letters or more ('QUIPIONDO')."""
    if len(word) >= 7 and other.endswith(word):
        return True
    return _distance(word, other) <= (2 if len(word) >= 8 else 1)


def by_surname(names, missing, members):
    """{name: member_key} for a sheet's names that no other rule linked (18
    December 2026). Every sheet prints every member once, so a misread name is one
    of the members the sheet has no row for. It is linked when exactly one of them
    has a surname that one of its words (five letters at least) nearly is, and,
    when its given name is legible, a given name close to it too; no second name
    of the vote may be that member's."""
    words = {m[0]: (_read(m[1]).split() + [_read(m[1]).replace(" ", "")], _read(m[2]).split())
             for m in members if m[0] in missing}
    best = {}
    for name in names:
        surname, _, given = (name or "").partition(",")
        mine = [w for w in _read(surname).split() if len(w) >= 5]
        theirs = [w for w in _read(given).split() if len(w) >= 4]
        if not mine:
            continue
        fits = {key for key, (sur, giv) in words.items()
                if any(_close(w, x) for w in mine for x in sur)
                and (not theirs or any(_close(w, x) for w in theirs for x in giv))}
        if len(fits) == 1:
            best[name] = fits.pop()
    taken = collections.Counter(best.values())
    return {name: key for name, key in best.items() if taken[key] == 1}

def relink_by_sheet(conn, period):
    """who_is_missing over the period's votes that still hold an unlinked name;
    returns how many were linked."""
    _, start, end = PERIODS[period]
    members = roster_index(conn, period)
    votes = collections.defaultdict(list)
    for date, key, name in conn.execute(
            "SELECT d.date, v.division_key, v.name_raw FROM pe_votes v JOIN pe_divisions d USING (division_key) "
            "WHERE v.member_key IS NULL AND d.chamber='congreso' AND d.counts_match=1 AND d.date >= ? AND d.date < ?",
            (start, end)).fetchall():
        votes[date, key].append(name)
    days, linked = {}, 0
    for (date, key), names in sorted(votes.items()):
        if date not in days:
            days[date] = {k for k, in conn.execute(
                "SELECT v.member_key FROM pe_votes v JOIN pe_divisions d USING (division_key) WHERE d.chamber='congreso' "
                "AND d.date=? AND v.member_key IS NOT NULL GROUP BY v.member_key HAVING COUNT(*) > 1", (date,))}
        here = {k for k, in conn.execute("SELECT member_key FROM pe_votes WHERE division_key=? AND member_key IS NOT NULL",
                                         (key,))}
        missing = days[date] - here
        found = who_is_missing(names, missing, members)
        # The whole Congress here: a member misread on every sheet of the day is in no day's list.
        found.update(by_given_names([n for n in names if n not in found],
                                    {m[0] for m in members} - here - set(found.values()), members))
        rest = [n for n in names if n not in found]
        found.update(whoever_is_left(rest, missing - set(found.values()), members))
        rest = [n for n in names if n not in found]
        found.update(by_surname(rest, {m[0] for m in members} - here - set(found.values()), members))
        for name, mkey in found.items():
            conn.execute("UPDATE pe_votes SET member_key=? WHERE division_key=? AND name_raw=? AND member_key IS NULL",
                         (mkey, key, name))
            linked += 1
    conn.commit()
    return linked


# Chris, 18 December 2026 ("Link them, flagged"): a partly printed name
# ('HUMBERTO', 'V LOBOS, ROLANDO') is linked when exactly one member of the
# sitting is missing from that vote and shares a word with the print; every
# such link is written to pe_votes_inferred_links (flagged, undoable with
# undo_one_absent). A surname two members share, a print two members fit and a
# print that names no one stay as printed.
# (the table, pe_votes_inferred_links, is declared in src/pe_store.py)
_FILLER = {"DEL", "LOS", "LAS", "VDA", "VIUDA", "SUS", "ABST", "AUS"}


def _words(text):
    return {w for w in re.findall(r"[A-Z]{3,}", fold(text or "").upper()) if w not in _FILLER}


def link_one_absent(conn, period, today=None):
    """The flagged links above, over the period's votes; returns how many."""
    _, start, end = PERIODS[period]
    members = roster_index(conn, period)
    if not members:
        return 0
    pe_store.ensure_schema(conn)
    surnames = collections.Counter(fold(m[1] or "").upper() for m in members)
    shared = {s for s, n in surnames.items() if n > 1}
    words = {m[0]: _words("{0} {1}".format(m[1], m[2])) for m in members}
    shared_words = set().union(*[_words(s) for s in shared]) if shared else set()
    votes = collections.defaultdict(list)
    for date, key, name in conn.execute(
            "SELECT d.date, v.division_key, v.name_raw FROM pe_votes v JOIN pe_divisions d USING (division_key) "
            "WHERE v.member_key IS NULL AND d.chamber='congreso' AND d.date >= ? AND d.date < ? "
            "AND COALESCE(v.position, '') <> 'PRES'", (start, end)).fetchall():
        votes[date, key].append(name)
    roster_keys = set(words)
    days, linked = {}, 0
    for (date, key), names in sorted(votes.items()):
        if date not in days:
            days[date] = {k for k, in conn.execute(
                "SELECT v.member_key FROM pe_votes v JOIN pe_divisions d USING (division_key) WHERE d.chamber='congreso' "
                "AND d.date=? AND v.member_key IS NOT NULL GROUP BY v.member_key HAVING COUNT(*) > 1", (date,))}
        here = {k for k, in conn.execute("SELECT member_key FROM pe_votes WHERE division_key=? AND member_key IS NOT NULL",
                                         (key,))}
        missing = (days[date] & roster_keys) - here
        found = {}
        for name in names:
            said = _words(name)
            if not said or said & shared_words:
                continue
            fits = [k for k in missing if said & words[k]]
            if len(fits) == 1 and fold(next(m[1] for m in members if m[0] == fits[0]) or "").upper() not in shared:
                found[name] = fits[0]
        taken = collections.Counter(found.values())
        for name, mkey in found.items():
            if taken[mkey] > 1:
                continue            # two prints would be one member: neither
            conn.execute("UPDATE pe_votes SET member_key=? WHERE division_key=? AND name_raw=? AND member_key IS NULL",
                         (mkey, key, name))
            conn.execute("INSERT OR REPLACE INTO pe_votes_inferred_links VALUES (?,?,?,'one-absent',?)",
                         (key, name, mkey, today or datetime.date.today().isoformat()))
            linked += 1
    conn.commit()
    return linked


def undo_one_absent(conn):
    """Unlink every flagged link above; returns how many."""
    pe_store.ensure_schema(conn)
    rows = conn.execute("SELECT division_key, name_raw, member_key FROM pe_votes_inferred_links").fetchall()
    for key, name, mkey in rows:
        conn.execute("UPDATE pe_votes SET member_key=NULL WHERE division_key=? AND name_raw=? AND member_key=?",
                     (key, name, mkey))
    conn.execute("DELETE FROM pe_votes_inferred_links")
    conn.commit()
    return len(rows)


def relink(conn, period):
    """Link the period's unlinked SICR votes; (linked, still unlinked names).
    Never a second row of one vote to the same member: a misread name's row may
    stand beside the member's own (10 December 2026)."""
    _, start, end = PERIODS[period]
    members = roster_index(conn, period)
    linked, left = 0, set()
    rows = conn.execute(
        "SELECT v.division_key, v.name_raw FROM pe_votes v JOIN pe_divisions d USING (division_key) "
        "WHERE v.member_key IS NULL AND d.chamber='congreso' AND d.date >= ? AND d.date < ?",
        (start, end)).fetchall()
    aliases = {a: k for a, k in ALIASES.get(period, {}).items() if any(m[0] == k for m in members)}
    near, names = {}, printings(members, period)
    for key, name in rows:
        mkey = resolve(members, name or "")
        if not mkey:
            if name not in near:
                near[name] = resolve_near(members, name) or next(
                    (k for a, k in aliases.items() if _key(name).startswith(a)), None) or resolve_loose(
                        names, name)
            mkey = near[name]
        if mkey and not conn.execute("SELECT 1 FROM pe_votes WHERE division_key=? AND member_key=? "
                                     "LIMIT 1", (key, mkey)).fetchone():
            conn.execute("UPDATE pe_votes SET member_key=? WHERE division_key=? AND name_raw=? "
                         "AND member_key IS NULL", (mkey, key, name))
            linked += 1
        else:
            left.add(name)
    conn.commit()
    by_sheet = relink_by_sheet(conn, period) + link_one_absent(conn, period)
    if by_sheet:
        left = {n for n, in conn.execute(
            "SELECT DISTINCT v.name_raw FROM pe_votes v JOIN pe_divisions d USING (division_key) "
            "WHERE v.member_key IS NULL AND d.chamber='congreso' AND d.date >= ? AND d.date < ?", (start, end))}
    return linked + by_sheet, left


def relink_questions(conn, period=2021):
    """The askers of the Congress's information requests (tools/pe_questions.py,
    'congreso/PI ...': the 2021-2026 Congress's, stored on 9 December 2026, a
    day before its roster). Returns (askers linked, names left)."""
    if period != 2021:
        return 0, set()
    members = roster_index(conn, period)
    linked, left, known = 0, set(), {}
    for key, askers, keys in conn.execute(
            "SELECT question_key, askers, asker_keys FROM pe_questions WHERE chamber='congreso' "
            "AND asker_keys LIKE '%null%'").fetchall():
        names, keys = json.loads(askers or "[]"), json.loads(keys or "[]")
        if len(names) != len(keys):
            continue
        new = list(keys)
        for i, name in enumerate(names):
            if new[i] is not None:
                continue
            if name not in known:
                known[name] = resolve(members, name) or resolve_near(members, name) or next(
                    (k for a, k in ALIASES[period].items() if _key(name).startswith(a)
                     and any(m[0] == k for m in members)), None)
            new[i] = known[name]
            if new[i]:
                linked += 1
            else:
                left.add(name)
        if new != keys:
            conn.execute("UPDATE pe_questions SET asker_keys=? WHERE question_key=?",
                         (json.dumps(new), key))
    conn.commit()
    return linked, left


def pull_register(conn, client, period, today, budget_s=None, log=print):
    """The 2016 or 2020 Congress from the 2016-2021 register; (stored, gaps, finished)."""
    if period in FORMS:
        years, form = FORMS[period]
        try:
            page = _decode(client.get_bytes(REGISTERS + form, FEED, "register-form", archive=False, timeout=120))
        except FetchError as exc:
            db.record_gap(conn, FEED, "{0} register's form unreadable: {1}".format(years, str(exc)[:110]), today)
            return 0, 1, True
        names, gaps = form_authors(page), 0
        if not names:
            # 2006-2011: no mark between surnames and given names; the period's
            # own vote records, read before this, say where each is cut.
            _, start, end = PERIODS[period]
            printed = [r[0] for r in conn.execute(
                "SELECT DISTINCT v.name_raw FROM pe_votes v JOIN pe_divisions d USING (division_key) "
                "WHERE d.chamber='congreso' AND d.counts_match=1 AND d.date>=? AND d.date<? "
                "AND v.name_raw LIKE '%,%'", (start, end))]
            names, left = split_by_votes(form_unsplit(page), printed)
            for cut in CUTS.get(period, ()):
                if cut.replace(",", "") in left:
                    left.remove(cut.replace(",", ""))
                    names[cut] = 1
            if left:
                gaps = 1
                db.record_gap(conn, FEED, "{0} register: {1} author(s) printed with no mark between "
                              "surnames and given names, and no vote record to say: {2}".format(
                                  years, len(left), "; ".join(left[:40])), today)
        if not names:
            db.record_gap(conn, FEED, "{0} register's form lists no author".format(years), today)
            return 0, 1, True
        names = dict(names, **{x: 1 for x in EXTRA.get(period, ())})
        n = store_roster(conn, period, names, today)
        log("pe-congress-roster {0}: {1} member(s) on the register's authors list".format(period, n))
        return n, gaps, True
    label, start, end = PERIODS[period]
    done = {r[0] for r in conn.execute("SELECT number FROM pe_roster_docs WHERE period=?", (label,))}
    t0, gaps, rows, at = time.monotonic(), 0, [], 1
    while True:
        try:
            page = _decode(client.get_bytes(REGISTER_VIEW.format(at), FEED, "register-view-{0}".format(at),
                                            archive=False))
        except FetchError as exc:
            db.record_gap(conn, FEED, "2016-2021 register view at {0} unreadable: {1}".format(at, str(exc)[:100]),
                          today)
            return 0, 1, False
        got = view_rows(page)
        rows.extend(got)
        if len(got) < 1000 or got[-1][2] >= end:
            break
        at += 1000
    # Newest first (13 December 2026): the first 1,429 proposals gave all who sat
    # from 2016; those who took a seat in 2018-19 sign only the last ones.
    todo = [r for r in rows if start <= r[2] < end and r[1] not in done][::-1]
    log("pe-congress-roster 2016: {0} proposal(s) presented {1} to {2}, {3} to read".format(
        sum(1 for r in rows if start <= r[2] < end), start, end, len(todo)))
    names, read, t0 = {}, 0, time.monotonic()        # the clock is the proposals'
    for path, num, _ in todo:
        if budget_s and time.monotonic() - t0 > budget_s:
            log("  time budget ({0:.0f} s) reached after {1} proposal(s); the rest next run".format(budget_s, read))
            break
        try:
            page = _decode(client.get_bytes("https://www2.congreso.gob.pe" + path, FEED,
                                            "register-doc-{0}".format(num), archive=False))
        except FetchError as exc:
            db.record_gap(conn, FEED, "2016-2021 register proposal {0} unreadable: {1}".format(num, str(exc)[:90]),
                          today)
            gaps += 1
            continue
        prop, authors = doc_authors(page)
        if prop == "Congreso":
            got = {a: 1 for a in authors}
            store_roster(conn, period, got, today)
            names.update(got)
        conn.execute("INSERT OR REPLACE INTO pe_roster_docs VALUES (?,?,?,?,?)",
                     (label, num, prop, len(authors), today))
        conn.commit()
        read += 1
    finished = read == len(todo)
    total = conn.execute("SELECT COUNT(*) FROM pe_members WHERE chamber='congreso' AND period=?",
                         (label,)).fetchone()[0]
    log("pe-congress-roster 2016: {0} proposal(s) read this run; {1} member(s) named as authors so far".format(
        read, total))
    return total, gaps, finished


# --- bill authors, 2006-2021 (18 December 2026) -----------------------------------
# The registers' lists (tools/pe_rollcalls.py REGISTER_BILLS) give a bill's
# number, dates, status and title; its own page gives the proponent and the
# authors. Read one page at a time at the register's pace (~25 s), bills on our
# ground first, the rest after; resumable (pe_bill_docs). An author is stored
# by the member's own roster name when exactly one member of the Congress then
# sitting matches, else as printed.

def _cells(page):
    return [c for c in (html.unescape(t).replace("\xa0", " ").strip()
                        for t in re.split(r"<[^>]+>", page)) if c and c != ","]


def doc_bill(page):
    """(number as printed, proponent, [authors 'Surname, Given']) of a bill page."""
    num = re.search(r"Expediente.*?(\d{5}/\d{4}-[A-Z]+)", page, re.S)
    prop, names = doc_authors(page)
    head = re.search(r">\s*Autores\s*<(.*?)(?:Adherentes|Seguimiento)", page, re.S)
    if head:
        cells = [c for c in _cells("<" + head.group(1)) if c not in ("(*)", ":")]
        names = [n for n in (register_name(c) for c in cells) if n]
    return (num.group(1) if num else None), prop, names


def _members_then(conn, period, date):
    """The roster of the Congress that sat on a bill's date: [(key, surname, given, bancada)]."""
    if period == 2016:
        p = period_of(date, (2016, 2020))
        return roster_index(conn, p) if p else roster_index(conn, 2016) + roster_index(conn, 2020)
    return roster_index(conn, period)


def pull_bill_authors(conn, client, period, today, budget_s=None, log=print, ours_only=False):
    """Proponent and authors of the register's bills; (read, linked, gaps, finished)."""
    label, nsf, _start, _end = rc.REGISTER_BILLS[period]
    done = {k for k, in conn.execute("SELECT bill_key FROM pe_bill_docs WHERE bill_key LIKE ?",
                                     ("%/" + label,))}
    bills = conn.execute("SELECT bill_key, number, presented, areas FROM pe_bills WHERE period=? AND chamber='congreso'",
                         (period,)).fetchall()
    todo = sorted((b for b in bills if b[0] not in done),
                  key=lambda b: (not rc.on_our_ground(json.loads(b[3] or "[]")), b[1]))
    if ours_only:
        todo = [b for b in todo if rc.on_our_ground(json.loads(b[3] or "[]"))]
    log("pe-congress-roster {0} bill authors: {1} bill(s), {2} read before, {3} to read ({4} on our ground)".format(
        label, len(bills), len(done), len(todo), sum(1 for b in todo if rc.on_our_ground(json.loads(b[3] or "[]")))))
    if not todo:
        return 0, 0, 0, True
    paths, at = {}, 1
    while True:
        url = "{0}{1}/Local%20Por%20Numero?OpenView&Start={2}&Count=1000".format(rc.REGISTERS, nsf, at)
        try:
            rows = view_rows(_decode(client.get_bytes(url, FEED, "bills-view-{0}-{1}".format(period, at),
                                                      archive=False, timeout=180)))
        except FetchError as exc:
            db.record_gap(conn, FEED, "{0} register view at {1} unreadable: {2}".format(label, at, str(exc)[:100]),
                          today)
            return 0, 0, 1, False
        paths.update({int(num): path for path, num, _ in rows})
        if len(rows) < 1000:
            break
        at += 1000
    t0, read, linked, gaps = time.monotonic(), 0, 0, 0
    members = {}
    for key, number, presented, _areas in todo:
        if budget_s and time.monotonic() - t0 > budget_s:
            log("  time budget ({0:.0f} s) reached after {1} bill page(s); the rest next run".format(budget_s, read))
            break
        path = paths.get(number)
        if not path:
            db.record_gap(conn, FEED, "{0} bill {1}: not in the register's list".format(label, key), today)
            gaps += 1
            continue
        try:
            page = _decode(client.get_bytes("https://www2.congreso.gob.pe" + path, FEED,
                                            "bill-doc-{0}-{1}".format(period, number), archive=False, timeout=180))
        except FetchError as exc:
            db.record_gap(conn, FEED, "{0} bill {1} page unreadable: {2}".format(label, key, str(exc)[:90]), today)
            gaps += 1
            continue
        printed, prop, names = doc_bill(page)
        then = period_of(presented, (2016, 2020)) if period == 2016 else period
        if then not in members:
            members[then] = _members_then(conn, period, presented)
            members[then, "names"] = {m[0]: n for m in members[then]
                                      for n, in conn.execute("SELECT name FROM pe_members WHERE member_key=?",
                                                             (m[0],))}
        stored, n_linked = [], 0
        for name in names:
            mkey = resolve(members[then], name)
            if mkey:
                n_linked += 1
                stored.append(members[then, "names"].get(mkey) or name)
            else:
                stored.append(name)
        conn.execute("UPDATE pe_bills SET proponent=COALESCE(?, proponent), authors=? WHERE bill_key=?",
                     (prop, json.dumps(stored, ensure_ascii=False), key))
        conn.execute("INSERT OR REPLACE INTO pe_bill_docs VALUES (?,?,?,?,?,?)",
                     (key, printed, prop, len(names), n_linked, today))
        conn.commit()
        read += 1
        linked += n_linked
    finished = read + gaps == len(todo) and not gaps
    log("pe-congress-roster {0} bill authors: {1} page(s) read this run, {2} author(s) linked to a member, "
        "{3} gap(s)".format(label, read, linked, gaps))
    return read, linked, gaps, finished


def pull(conn, client, period, today, log=print, budget_s=None):
    """(authors stored, gaps)."""
    if period == 2016 or period in FORMS:
        n, gaps, finished = pull_register(conn, client, period, today, budget_s=budget_s, log=log)
        return n, gaps + (0 if finished else 1)
    names, row_start, total = {}, 0, None
    while total is None or row_start < total:
        try:
            reply = client.post_json(rc.SPLEY, rc.bill_request(period, "C", row_start), FEED,
                                     "spley-{0}-C-{1}".format(period, row_start),
                                     headers={"Content-Type": "application/json"})
        except (FetchError, ValueError) as exc:
            db.record_gap(conn, FEED, "SPLey {0} row {1} unreadable: {2}".format(
                period, row_start, str(exc)[:110]), today)
            return 0, 1
        data = (reply or {}).get("data") or {}
        rows = data.get("proyectos") or []
        total = int(data.get("rowsTotal") or 0)
        if not rows:
            break
        for n, c in authors_of(rows).items():
            names[n] = names.get(n, 0) + c
        row_start += len(rows)
    if not names:
        db.record_gap(conn, FEED, "SPLey lists no congressional author for {0}".format(period), today)
        return 0, 1
    n = store_roster(conn, period, names, today)
    log("pe-congress-roster {0}: {1} proposal(s) read, {2} member(s) named as authors".format(
        period, total or row_start, n))
    return n, 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--period", type=int, choices=sorted(PERIODS), default=2021)
    ap.add_argument("--relink", action="store_true", help="link the period's stored, unlinked votes")
    ap.add_argument("--bill-authors", action="store_true",
                    help="read the 2016, 2011 or 2006 register's bill pages for proponent and authors "
                         "(bills on our ground first; resumable)")
    ap.add_argument("--ours-only", action="store_true", help="--bill-authors: only bills on our ground")
    ap.add_argument("--budget-seconds", type=float, default=None, help="2016: stop reading proposals after this")
    args = ap.parse_args(argv)
    today = datetime.date.today().isoformat()
    conn = db.init_db(db.connect(args.db))
    pe_store.ensure_schema(conn)
    client = guard(HttpClient(raw_dir=args.raw_dir, throttle=THROTTLE_S), FEED)
    if args.bill_authors:
        if args.period not in rc.REGISTER_BILLS:
            print("--bill-authors reads the 2016, 2011 or 2006 register")
            return 2
        _read, _linked, gaps, finished = pull_bill_authors(conn, client, args.period, today,
                                                           budget_s=args.budget_seconds,
                                                           ours_only=args.ours_only)
        conn.close()
        return 0 if finished and not gaps else 3
    n, gaps = pull(conn, client, args.period, today, budget_s=args.budget_seconds)
    if args.relink:
        linked, left = relink(conn, args.period)
        print("pe-congress-roster {0}: {1} vote(s) linked; {2} printed name(s) still unlinked".format(
            args.period, linked, len(left)))
        n, unnamed = relink_questions(conn, args.period)
        if n or unnamed:
            print("pe-congress-roster {0}: {1} question asker(s) linked; {2} name(s) matched to "
                  "none{3}".format(args.period, n, len(unnamed),
                                   ": " + "; ".join(sorted(unnamed)[:20]) if unnamed else ""))
        if left:
            db.record_gap(conn, FEED, "{0} Congress: {1} printed name(s) match no member or more than one, "
                          "kept as printed: {2}".format(args.period, len(left),
                                                         "; ".join(sorted(left)[:40])), today)
            gaps += 1
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
