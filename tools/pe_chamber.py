#!/usr/bin/env python3
"""Peru: what was said in the plenary, 1992 to today: the Congress, then the
Senate and the Cámara de Diputados that replaced it in July 2026.

    python3 tools/pe_chamber.py --only speeches --since 2021-07-26 --until 2026-07-25
    python3 tools/pe_chamber.py --reclassify

Built 10 December 2026 (Chris: keep filling gaps), on the shared chamber layer
(src/chamber_store.py). jobs/pe-weekly.sh reads the two chambers' new sittings;
the years before come by the history backfill (src/history_plans.py).

SINCE JULY 2026 each chamber lists its sittings on its own site, one row a
day, with the transcript's PDF in the row (PLO-2026-15-SENADO.pdf, up within
days). A row without one yet is asked again next week.

THE CONGRESS, TO JULY 2026: the Diario de los Debates, a Lotus Notes database on
www2.congreso.gob.pe. One view lists every sitting of the plenary and the
Comisión Permanente with its date, 3,268 of them from December 1992 to 14 July
2026; a sitting's page IS its transcript (HTML, about 450 KB), and where the
page is empty (most of 1992 to 1997) its PDF is read instead. The view answers
at most 1,000 rows, headings counted, so it is asked again from the last row's
position until it ends: until 14 December 2026 only the first 1,000 were read,
which is why the record looked as if it ran from 2006 to July 2017. Its
robots.txt disallows all (Chris, 7 December 2026: robots.txt may be ignored).

A contribution opens on 'El señor MULDER BEDOYA (GPCP).—', surnames in
capitals with the group in brackets; a presiding member is 'El señor
PRESIDENTE (Luis Iberico Núñez).—', never stored, nor is the relator. A
paragraph opening on a dash is the record's own note ('—Efectuada la
votación...'), never anyone's words.

WHO SPOKE. Surnames only, so a speaker is joined to pe_members (the Congress
sitting that day, tools/pe_congress_roster.py) when exactly one member bears
them; otherwise the record's own label is kept and no member is guessed. From 1995 to
2006 the members are the authors each Congress's bill register lists (surnames
and given names unmarked, so the record's own label says where to cut); before
1995 there is no list, and speakers stand under the record's label.

The record heads no debates, so the debate is the sitting, and a speech is
classified on its own words only. Transcripts are not archived (as the
Dominican Debates are not).

Exit codes as every chamber collector: 0, 3 (stored with gaps), 1.
"""

from __future__ import annotations

import base64
import datetime
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
from urllib.parse import quote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import yaml  # noqa: E402

from src import chamber_store as cs  # noqa: E402
from src import pe_store  # noqa: E402
from src.http import FetchError  # noqa: E402

import pe_congress_roster as roster  # noqa: E402
from pe_rollcalls import fold  # noqa: E402

CC = "pe"
FEED = "pe-chamber"
CHAMBER = "Congreso de la República"
HOST = "www2.congreso.gob.pe"
BASE = "https://www2.congreso.gob.pe/Sicr/DiarioDebates/Publicad.nsf/"
LIST_URL = BASE + "SesionesPleno?ReadViewEntries&start={0}&count=1000&ExpandView"
VIEW = BASE + "064c07d196c23bb8052577fa005d6513/"      # the same view, as a page's address names it
MAX_LIST_PAGES = 25
CONGRESS_END = "2026-07-25"        # its last day; the new chambers' first sittings were on the 24th
# chamber: (what the store calls it, its sittings' page, pe_members' period)
CHAMBERS = {"senado": ("Senado", "https://senado.congreso.gob.pe/sesiones_del_pleno/", "2026-2031"),
            "diputados": ("Cámara de Diputados", "https://diputados.congreso.gob.pe/sesiones-del-pleno/",
                          "2026-2031")}
CHAMBERS_FROM = "2026-07-24"
READER = "pe-2"           # 2 (14 December 2026): an empty page's PDF; speakers printed with their name
TIMEOUT = 180
THROTTLE_S = 2.0
ROSTERS = (2021, 2020, 2016, 2011, 2006)


def configure(client):
    if hasattr(client, "set_host_throttle"):
        for host in (HOST, "senado.congreso.gob.pe", "diputados.congreso.gob.pe"):
            client.set_host_throttle(host, THROTTLE_S)


def decode(raw):
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("cp1252", "replace")


# --- the list ------------------------------------------------------------------------

_ENTRY = re.compile(r"<viewentry\s+position=\"([\d.]+)\"(.*?)</viewentry>", re.S)


def list_page(xml):
    """([(date, id, title, url, pdf url or None)], the last row's position, rows
    in the page) of one answer of the view."""
    out, last, n = [], None, 0
    for position, body in _ENTRY.findall(xml or ""):
        last, n = position, n + 1
        unid = re.search(r'unid="([0-9A-F]{32})"', body, re.I)
        day = re.search(r"<datetime>(\d{4})(\d\d)(\d\d)", body)
        if not unid or not day:                 # a heading, or Notes' 'Replication or Save Conflict'
            continue
        link = html.unescape(" ".join(re.findall(r"<text>(.*?)</text>", body, re.S)))
        title = " ".join(re.sub(r"<[^>]*>", " ", link).strip(" []").split()) or "Sesión"
        name = re.search(r"/\$FILE/([^'\"<>]+?\.pdf)", link, re.I)
        u = unid.group(1)
        out.append(("-".join(day.groups()), u.lower(), title, VIEW + u.lower() + "?OpenDocument",
                    BASE + "SesionesPleno/{0}/$FILE/{1}".format(u, quote(name.group(1))) if name else None))
    return out, last, n


def sittings(client, log=print):
    """Every sitting, newest first. The view ends where a page adds no row
    under the position it was asked from."""
    rows, at = {}, "1"
    for _ in range(MAX_LIST_PAGES):
        got, last, n = list_page(decode(client.get_bytes(LIST_URL.format(at), FEED, "sesionespleno-" + at,
                                                         timeout=TIMEOUT)))
        for r in got:
            rows.setdefault(r[1], r)
        if not n or last == at:
            break
        at = last
    else:
        log("  [diario] the list did not end in {0} pages".format(MAX_LIST_PAGES))
    return sorted(rows.values(), reverse=True)


_PDF_LINK = re.compile(r'href="(https?://[^"]+/((?:PLO|SLO|TLO|CLO|JUN|PER|EXT)-?[^"/]*?(?:SENADO|DIPUTADOS))[^"/]*\.pdf)"', re.I)


def chamber_sittings(page):
    """[(date, id, title, pdf url)] of a chamber's sittings page, newest first:
    the rows that carry a transcript. The id is the file's name without the
    suffix a second upload gets ('PLO-2026-2-DIPUTADOS-1.pdf')."""
    out = []
    for row in re.findall(r"(?is)<tr\b.*?</tr>", page or ""):
        day = re.search(r">\s*(\d\d)/(\d\d)/(\d{4})\s*<", row)
        pdf = _PDF_LINK.search(row)
        if not day or not pdf:
            continue
        title = re.search(r"(?s)sesion-texto[^>]*>(.*?)<", row)
        name = pdf.group(2).upper()
        out.append(("-".join(reversed(day.groups())), name,
                    " ".join(html.unescape(title.group(1)).split()) if title
                    else "Sesión del " + "/".join(day.groups()), html.unescape(pdf.group(1))))
    return sorted(set(out), reverse=True)


# --- the transcript ------------------------------------------------------------------

# 'El señor LEÓN RIVERA (PP).—', 'La señora TAIT VILLACORTA.—'. The surnames
# in capitals keep a mid-speech 'El señor Pérez.' out. A name in small letters
# may follow ('La señora MINISTRA DE ECONOMÍA Y FINANZAS, María Antonieta Alva
# Luperdi.—', 'El señor CÁCERES VELÁSQUEZ, Róger (FNTC).—'), and the record
# sometimes forgets the closing bracket or the full stop.
_WHO = (r"^(?:El|La)\s+(?:señor|señora|señorita)\s+([A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜ,.'’{0} -]{{2,90}}?)"
        r"(?:,\s*((?:[a-zñ]+\s+){{0,3}}[A-ZÁÉÍÓÚÑ][a-zñáéíóúü][^.()—–:]{{1,70}}?))?"
        r"\s*(?:\(([^)\n.—–]{{1,80}})\)?)?\s*")
_TURN = re.compile(_WHO.format("") + r"(?:[.:]\s*[—–-]+|[—–]+)\s*(.*)$", re.S)
# In the PDFs the dash may be missing too ('El señor ALVA ORLANDINI
# (CODE-AP).'), and a name can run on to the next line.
_PDF_TURN = re.compile(_WHO.format(r"\n") + r"(?:[.:]\s*[—–-]+|[—–]+|[.:](?=\s))\s*", re.M)
# The first reader's turn (pe-1), kept for the ids it gave out: numbered().
_TURN_1 = re.compile(r"^(?:El|La)\s+(?:señor|señora|señorita)\s+"
                     r"([A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜ,.'’ -]{2,90}?)\s*(?:\(([^)\n]{1,80})\))?\s*[.:]\s*[—–-]+\s*(.*)$", re.S)
_CP1252 = {0x91: "‘", 0x92: "’", 0x93: "“", 0x94: "”", 0x96: "–", 0x97: "—"}      # some PDFs' raw bytes


def turn_of(m):
    label = " ".join(m.group(1).split()).strip(" ,.")
    name = " ".join((m.group(2) or "").split())
    return {"label": "{0}, {1}".format(label, name) if name else label,
            "bracket": " ".join((m.group(3) or "").split()), "role": role_of(label)}


def paragraphs(page):
    body = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", page or "")
    body = re.sub(r"(?i)<(?:p|br|div|tr|li)\b[^>]*>", "\x00", body)
    body = html.unescape(re.sub(r"<[^>]+>", "", body))
    return [p for p in (" ".join(x.split()) for x in body.split("\x00")) if p]


def turns(page):
    """[{'label', 'bracket', 'role', 'text'}] in order; role 'chair', 'member'
    or 'minister'."""
    out, cur = [], None
    for p in paragraphs(page):
        m = _TURN.match(p)
        if m:
            cur = dict(turn_of(m), plain=bool(_TURN_1.match(p)), words=[m.group(4).strip()] if m.group(4).strip() else [])
            out.append(cur)
        elif p[:1] in "—–":
            continue                            # the record's note
        elif cur is not None:
            cur["words"].append(p)
    for t in out:
        t["text"] = "\n".join(t.pop("words")).strip()
    return out


def pdf_turns(text):
    """turns() of a sitting's PDF, from its text in reading order."""
    text = (text or "").replace("\f", "\n").translate(_CP1252)
    marks = list(_PDF_TURN.finditer(text))
    out = []
    for m, nxt in zip(marks, marks[1:] + [None]):
        body = text[m.end():nxt.start() if nxt else len(text)]
        paras = [" ".join(p.split()) for p in re.split(r"\n\s*\n", body)]
        out.append(dict(turn_of(m), text="\n".join(p for p in paras if p and p[:1] not in "—–")))
    return out


def pdf_text(raw):
    exe = shutil.which("pdftotext") or "/opt/homebrew/bin/pdftotext"
    with tempfile.NamedTemporaryFile(suffix=".pdf") as fh:
        fh.write(raw)
        fh.flush()
        return subprocess.run([exe, "-enc", "UTF-8", fh.name, "-"], check=True, capture_output=True,
                              timeout=300).stdout.decode("utf-8", "replace")


def acta_text(raw):
    """A committee's minutes as text: the text layer, or Tesseract's reading when the
    file is a scan with none ('Microsoft: Print To PDF' of a scanned page; 20 December
    2026). OCR on the Mini is Chris's go of 10 October 2026 (src/ocr.py); where
    Tesseract is missing the empty text stands and the minutes stay undated."""
    text = pdf_text(raw)
    if len(text.strip()) >= SCAN_BELOW:
        return text
    from src import ocr
    return ocr.scan_text(raw, "spa") or text


SCAN_BELOW = 200              # characters: under this a file is taken for a scan


# Who is heard without a seat: the accused's lawyer, the Fiscal de la Nación, the
# Defensor del Pueblo, a former minister. Until 15 December 2026 they stood as members.
GUEST = re.compile(r"(ABOGAD[OA] DEFENSOR|EX ?(MINISTR|PRESIDENT|VOCAL|JUEZ)|FISCAL (DE|SUPREM)|DEFENSORA? DEL PUEBLO|CONTRALORA? |"
                   r"REPRESENTANTE DE|MIEMBRO (TITULAR )?DE|COPRESIDENT|ENCARGAD[OA] DE|(PRIMER|SEGUND)[AO]? VICEPRESIDENT)")


def role_of(label):
    l = fold(label).upper()
    if GUEST.match(l):
        return "guest"
    if "CONSEJO DE MINISTROS" in l or l.startswith(("MINISTR", "VICEMINISTR", "PREMIER")):
        return "minister"
    if re.match(r"(VICE)?PRESIDENT[EA]\b|RELATOR|SECRETARI|OFICIAL MAYOR", l):
        return "chair"
    return "member"


# --- who spoke -----------------------------------------------------------------------

# The Congresses before the rosters: (label, first day, day after the last, the
# register's search form, whose authors list has no mark between surnames and
# given names: 'Acuña Peralta César').
EARLY = (("2001-2006", "2001-07-27", "2006-07-27", "CLProLey2001.nsf/searchForm?OpenForm"),
         ("2000-2001", "2000-07-27", "2001-07-27", "CLProLey2000.nsf/searchForm?OpenForm"),
         ("1995-2000", "1995-07-27", "2000-07-27", "CLProLey1995.nsf/searchForm?OpenForm"),
         ("1992-1995", "1992-12-01", "1995-07-27", None))     # no register: config/pe_ccd_members.yaml
CCD = os.path.join(ROOT, "config", "pe_ccd_members.yaml")


def ccd_members():
    """[(surnames as printed, 'Surnames, Given names', party)] of the Congreso
    Constituyente Democrático."""
    with open(CCD, encoding="utf-8") as fh:
        rows = yaml.safe_load(fh)["members"]
    return [(fold(s).upper().split(), r["name"], r["party"])
            for r in rows for s in [r["name"].split(",")[0]] + r.get("also", [])]


def resolve_ccd(label, members):
    want, given = split_label(label)
    hits = {(name, party) for surnames, name, party in members if surnames == want}
    if len(hits) > 1:
        hits = {h for h in hits if given & set(fold(h[0].split(", ")[1]).upper().split())}
    return hits.pop() if len(want) > 1 and len(hits) == 1 else None


def early_rosters(run):
    """{label: [names as the register prints them]} of the Congresses the run's
    window touches."""
    out = {}
    for label, start, end, form in EARLY:
        if run.since >= end or (run.until and run.until < start):
            continue
        if not form:
            out[label] = ccd_members()
            continue
        try:
            page = roster._decode(run.client.get_bytes(roster.REGISTERS + form, FEED, "register-" + label,
                                                       timeout=TIMEOUT, archive=False))
        except FetchError as exc:
            run.gap("the {0} bill register's authors are unreadable: {1}".format(label, str(exc)[:100]))
            continue
        out[label] = roster.form_unsplit(page)
        if not out[label]:
            run.gap("the {0} bill register's form lists no author".format(label))
    return out


# Members of 2001 to 2006 the Diario prints otherwise than the register does: with
# a husband's surname, without a hyphen, 'Gonzales' for 'González'.
PRINTED = {"2001-2006": {
    "DE LA MATA DE PUENTE": "De La Mata Fernández, Judith",
    "DE LA PUENTE HAYA DE BESACCIA": "De La Puente Haya, Elvira",
    "SANCHEZ PINEDO DE ROMERO": "Sánchez Pinedo, Luz Doris",
    "TOWNSEND DIEZ CANSECO": "Townsend Diez-Canseco, Ana Elena",
    "MARTINEZ GONZALES": "Martínez González, Michel",
    "VARGAS GALVEZ DE BENAVIDES": "Vargas de Benavides, Emma",
    "HILDEBRANDT PEREZ TREVINO": "Hildebrandt Pérez-Treviño, Martha",
    "CHAVEZ COSSIO DE OCAMPO": "Chávez Cossío, Martha",
    "CABANILLAS BUSTAMANTE DE LLANOS": "Cabanillas Bustamante, Mercedes"}}


def printed_early(label, date):
    """(period, 'Surnames, Given names') of one of those, or None."""
    period = next((p for p, start, end, _ in EARLY if start <= (date or "") < end), None)
    name = PRINTED.get(period, {}).get(" ".join(split_label(label)[0]).replace("-", " "))
    return (period, name) if name else None


def resolve_early(label, date, early):
    """(period label, 'Surnames, Given names') of the one author whose name opens
    with the record's surnames, or None."""
    if printed_early(label, date):
        return printed_early(label, date)
    period = next((p for p, start, end, _ in EARLY if start <= date < end), None)
    want, given = split_label(label)
    if len(want) < 2 or not early.get(period):
        return None
    if period == "1992-1995":
        hit = resolve_ccd(label, early[period])
        return (period, hit[0]) if hit else None
    hits = []
    for name in early[period]:
        words = name.split()
        if len(words) > len(want) and [fold(w).upper() for w in words[:len(want)]] == want:
            hits.append((" ".join(words[:len(want)]), " ".join(words[len(want):])))
    if len(hits) > 1 and given:
        hits = [h for h in hits if given & set(fold(h[1]).upper().split())]
    return (period, "{0}, {1}".format(*hits[0])) if len(hits) == 1 else None


def early_member(run, label, date, early):
    """resolve()'s answer for those years; the member is kept in pe_members."""
    hit = resolve_early(label, date, early)
    if not hit:
        return None
    period, name = hit
    surnames, given = name.split(", ", 1)
    if not printed_early(label, date):
        name = "{0}, {1}".format(proper(surnames), proper(given))
    party = (resolve_ccd(label, early[period]) or (None, None))[1] if period == "1992-1995" else None
    if run.dry_run:
        return roster.member_key(period, name), surnames, given
    return keep_early(run.conn, period, name, party, run.today), surnames, given


def keep_early(conn, period, name, party, today):
    """The member's row in pe_members, and its key."""
    key = roster.member_key(period, name)
    conn.execute(
        "INSERT INTO pe_members (member_key, chamber, name, period, party, first_seen, last_seen) "
        "VALUES (?,?,?,?,?,?,?) ON CONFLICT(member_key) DO UPDATE SET last_seen=excluded.last_seen",
        (key, "congreso", name, period, party, today, today))
    return key


def proper(words):
    return " ".join(w.capitalize() if w.isupper() else w for w in (words or "").split())


def split_label(label):
    """(['CACERES', 'VELASQUEZ'], {'ROGER'}) of 'CÁCERES VELÁSQUEZ, Róger'."""
    m = re.match(r"(.+?),\s*([A-ZÁÉÍÓÚÑ][a-zñáéíóúü].*)$", label)
    surnames, given = (m.group(1), m.group(2)) if m else (label, "")
    return (fold(surnames).upper().replace(",", " ").split(), set(fold(given).upper().split()))


def rosters(conn):
    return {p: roster.roster_index(conn, p) for p in ROSTERS}


def chamber_roster(conn, chamber):
    """The same rows for one of the two chambers: (key, surnames, given, bancada)."""
    out = []
    for key, name, bancada in conn.execute(
            "SELECT member_key, name, bancada FROM pe_members WHERE chamber=? AND period=?",
            (chamber, CHAMBERS[chamber][2])):
        surnames, _, given = (name or "").partition(",")
        out.append((key, surnames.strip(), given.strip(), bancada))
    return out


def period_of(date):
    """The roster of that day. Between the dissolution of 30 September 2019 and
    the next Congress the Permanent Commission of the old one went on sitting."""
    return roster.period_of(date, ROSTERS) or (2016 if "2019-10-01" <= (date or "") < "2020-03-16" else None)


def resolve(label, date, rolls):
    """`rolls`: the Congress's rosters by period, or one chamber's own list.
    (member_key, surnames, given names) of the one member sitting that day
    with those surnames (and the given name, where the record prints one), or
    None."""
    members = rolls if isinstance(rolls, list) else rolls.get(period_of(date))
    want, given = split_label(label)
    want = " ".join(want).replace("-", " ").split()
    if len(want) < 2 or not members:
        return None
    named = lambda words: [m for m in members if fold("{0}".format(m[1] or "")).upper().replace("-", " ").split() == words]
    hits = named(want)
    if not hits and "DE" in want[2:]:           # 'CHÁVEZ COSSÍO DE OCAMPO': the list leaves the husband's name out
        hits = named(want[:want.index("DE", 2)])
    if not hits:                                # 'VALLE RIESTRA GONZÁLEZ' / 'Gonzales'
        soft = [w.replace("Z", "S") for w in want]
        hits = [m for m in members if fold("{0}".format(m[1] or "")).upper().replace("Z", "S").replace("-", " ").split() == soft]
    if len(hits) > 1 and given:
        hits = [m for m in hits if given & set(fold(m[2] or "").upper().split())]
    return hits[0] if len(hits) == 1 else None


def resolve_name(name, date, rolls):
    """resolve() of a name printed with or without its given names first
    ('Karla Schaefer Cuculiza', 'Muñante Barrios'): the surnames are tried from
    the whole name down to its last two words."""
    words = (name or "").split()
    for k in range(0, max(len(words) - 1, 1)):
        label = " ".join(words[k:]).upper() + (", " + " ".join(words[:k]) if k else "")
        hit = resolve(label, date, rolls)
        if hit:
            return hit
    for j in (2, 3):                    # 'Alayza Maccera Rossana Herminia': the surnames first
        if len(words) > j:
            hit = resolve(" ".join(words[:j]).upper() + ", " + " ".join(words[j:]), date, rolls)
            if hit:
                return hit
    return None


def person(hit):
    return "{0} {1}".format(proper(hit[2]), proper(hit[1])).strip()


def link_stored(conn, rolls):
    """The member on stored speeches that have none: their surnames as the
    record prints them, or the name a later reading gave them (until 15 December
    2026 a re-read kept the name and dropped the link)."""
    names, n, today = {}, 0, datetime.date.today().isoformat()
    for period in ROSTERS:
        for m in rolls.get(period) or ():
            names.setdefault((period, fold(person(m)).upper()), set()).add(m[0])
    for speech_id, speaker, date in conn.execute(
            "SELECT speech_id, speaker, date FROM pe_speeches WHERE person_id IS NULL AND role='member' "
            "AND chamber=?", (CHAMBER,)).fetchall():
        if role_of(speaker or "") == "guest":
            conn.execute("UPDATE pe_speeches SET role='guest', party=NULL WHERE speech_id=?", (speech_id,))
            continue
        early = printed_early(speaker or "", date)
        hit = (keep_early(conn, early[0], early[1], None, today),) if early else resolve(speaker or "", date, rolls)
        keys = {hit[0]} if hit else names.get((period_of(date), fold(speaker or "").upper()), ())
        if len(keys) == 1:
            n += conn.execute("UPDATE pe_speeches SET person_id=? WHERE speech_id=?",
                              (next(iter(keys)), speech_id)).rowcount
    return n


GROUP_DAYS = 31
UNGROUPED = {"NA", "NOAG"}


def _printed_groups(conn, keys):
    """{member: [(date, group)]} as the named votes and the member's own other
    speeches print it. The two abbreviate apart ('GPFP' on a vote sheet, 'FP' in
    the Diario), so a vote's is put as that Congress's speeches mostly had it on
    the days a member has both. 'NA' and 'NOAG' (no agrupado) are a state, not a
    spelling: never translated. A group counts only if the member's own speeches
    print it in that Congress: the sheets are scans, and Yeni Vilcatoma's 'NA' of
    2016 reads 'FA'. Any other is kept as None, evidence of nothing."""
    said, voted = {}, {}
    for key, date, group in conn.execute("SELECT person_id, substr(date,1,10), party FROM pe_speeches "
                                         "WHERE person_id IS NOT NULL AND role='member' AND party<>''"):
        said.setdefault(key, set()).add((date, group))
    for key in set(said) | set(keys):
        voted[key] = set(conn.execute("SELECT DISTINCT substr(d.date,1,10), v.bancada FROM pe_votes v JOIN pe_divisions d "
                                      "ON d.division_key=v.division_key WHERE v.member_key=? AND v.bancada<>'' "
                                      "AND d.date<>''", (key,)).fetchall())
    pairs = {}
    for key, rows in said.items():
        there = {}
        for date, group in voted[key]:
            there.setdefault(date, set()).add(group)
        for date, group in rows:
            if len(there.get(date, ())) == 1:
                c = pairs.setdefault((key.rpartition("/")[0], min(there[date])), {})
                c[group] = c.get(group, 0) + 1
    def put(key, group):
        if group in UNGROUPED:
            return "NA"
        c = pairs.get((key.rpartition("/")[0], group))
        best = max(sorted(c), key=c.get) if c else group
        return best if best in {g for _date, g in said.get(key, ())} - UNGROUPED else None

    return {key: sorted({(d, put(key, g)) for d, g in voted[key]} | said.get(key, set()), key=lambda x: (x[0], x[1] or ""))
            for key in keys}


def group_on(date, printed, days=GROUP_DAYS):
    """The group a member sat in that day: the nearest one printed before and the
    nearest after, the day itself counting as both, when they are the same and
    each within a month. Nothing where the member changed group in between."""
    day = datetime.date.fromisoformat(date[:10])
    before = [x for x in printed if x[0] <= date[:10]]
    after = [x for x in printed if x[0] >= date[:10]]
    if not before or not after:
        return None
    if max((day - datetime.date.fromisoformat(before[-1][0])).days,
           (datetime.date.fromisoformat(after[0][0]) - day).days) > days:
        return None
    groups = {g for d, g in before if d == before[-1][0]} | {g for d, g in after if d == after[0][0]}
    return groups.pop() if len(groups) == 1 else None


def fill_groups(conn):
    """The group on stored speeches whose bracket the Diario left out."""
    blank = conn.execute("SELECT speech_id, person_id, date FROM pe_speeches WHERE role='member' "
                         "AND COALESCE(party,'')='' AND person_id IS NOT NULL AND date<>''").fetchall()
    printed = _printed_groups(conn, {b[1] for b in blank}) if blank else {}
    n = 0
    for speech_id, key, date in blank:
        group = group_on(date, printed[key])
        if group:
            n += conn.execute("UPDATE pe_speeches SET party=? WHERE speech_id=?", (group, speech_id)).rowcount
    return n


# --- the run -------------------------------------------------------------------------

def due(conn, doc_id):
    version, status = cs.read_state(conn, CC, doc_id)
    return status != "read" or version != READER


def first_readers(t):
    """Whether the first reader (pe-1) saw this turn open: a name in small
    letters, a missing full stop or bracket hid it."""
    return t.get("plain", True)


def numbered(doc_id, said):
    """[(speech id, turn)]. A turn the first reader missed takes a number under
    the one before it ('#12.1'), so every speech it stored keeps its id."""
    n, k, out = 0, 0, []
    for t in said:
        if first_readers(t):
            n, k = n + 1, 0
            out.append(("{0}#{1}".format(doc_id, n), t))
        else:
            k += 1
            out.append(("{0}#{1}.{2}".format(doc_id, n, k), t))
    return out


def transcript(client, unid, url, pdf):
    """(turns, the address they were read at): the sitting's page, else its PDF."""
    said = turns(decode(client.get_bytes(url, FEED, "diario-" + unid, timeout=TIMEOUT, archive=False)))
    if said or not pdf:
        return said, url
    raw = client.get_bytes(pdf, FEED, "diario-pdf-" + unid, timeout=TIMEOUT, archive=False)
    return pdf_turns(pdf_text(raw)), pdf


def speeches(run):
    pe_store.ensure_schema(run.conn)
    if not run.dry_run:
        for period in (2006, 2011):             # names the register's own list prints badly or leaves out
            roster.store_roster(run.conn, period, roster.CUTS.get(period, ()) + roster.EXTRA.get(period, ()), run.today)
        run.log("  [diario] {0} stored speech(es) linked to their member".format(
            link_stored(run.conn, rosters(run.conn))))
        run.conn.commit()
    if not run.until or run.until >= CHAMBERS_FROM:
        for chamber in CHAMBERS:
            chamber_speeches(run, chamber)
    if run.since <= CONGRESS_END:
        congress_speeches(run)


def chamber_speeches(run, chamber):
    label, url, _ = CHAMBERS[chamber]
    try:
        page = decode(run.client.get_bytes(url, FEED, chamber + "-sesiones", timeout=TIMEOUT))
    except FetchError as exc:
        run.gap("the {0}'s sittings are unreadable: {1}".format(label, str(exc)[:120]))
        return
    listed = chamber_sittings(page)
    if not listed:
        run.gap("the {0}'s page lists no transcript".format(label))
        return
    members = chamber_roster(run.conn, chamber)
    done = 0
    for date, name, title, pdf in listed:
        doc_id = "{0}/{1}".format(chamber, name)
        if date < run.since or (run.until and date > run.until) or not due(run.conn, doc_id):
            continue
        if run.out_of_time("transcripts", done):
            return
        try:
            said = pdf_turns(pdf_text(run.client.get_bytes(pdf, FEED, "diario-" + name, timeout=TIMEOUT,
                                                           archive=False)))
        except (FetchError, subprocess.SubprocessError) as exc:
            run.gap("the {0}'s sitting of {1} is unreadable: {2}".format(label, date, str(exc)[:100]))
            continue
        done += 1
        process(run, doc_id, date, title, pdf, said, members, label)
        run.conn.commit()


def congress_speeches(run):
    try:
        listed = sittings(run.client, run.log)
    except FetchError as exc:
        run.gap("the Diario de los Debates' list is unreadable: {0}".format(str(exc)[:120]))
        return
    if not listed:
        run.gap("the Diario de los Debates lists no sitting")
        return
    todo = [s for s in listed if s[0] >= run.since and (not run.until or s[0] <= run.until)]
    run.log("  [diario] {0} sitting(s) listed, {1} in the window".format(len(listed), len(todo)))
    rolls = rosters(run.conn)
    rolls["early"] = early_rosters(run)
    done = 0
    for date, unid, title, url, pdf in todo:
        doc_id = "diario/" + unid
        if not due(run.conn, doc_id):
            if not run.dry_run:
                cs.seen(run.conn, CC, doc_id, run.today)
                run.conn.commit()
            continue
        if run.out_of_time("transcripts", done):
            return
        try:
            said, at = transcript(run.client, unid, url, pdf)
        except (FetchError, subprocess.SubprocessError) as exc:
            run.gap("the sitting of {0} ({1}) is unreadable: {2}".format(date, title, str(exc)[:100]))
            continue
        done += 1
        process(run, doc_id, date, title, at, said, rolls)
        run.conn.commit()


def process(run, doc_id, date, title, url, said, rolls, chamber=CHAMBER):
    spoken = [t for t in said if t["role"] != "chair" and t["text"]]
    if not said:
        run.gap("the sitting of {0} ({1}): neither its page nor its PDF holds a transcript".format(date, title),
                permanent=True)
    debate = "Pleno, {0}, {1}".format(title, date) if chamber == CHAMBER else "{0}, {1}".format(chamber, title)
    none = cs.classify_title(run.taxes, "")
    matched, chars = 0, 0
    held = dict(run.conn.execute("SELECT speech_id, text FROM pe_speeches WHERE doc_id=?", (doc_id,)))
    for sid, t in numbered(doc_id, said):
        if t["role"] == "chair" or not t["text"]:
            continue
        chars += len(t["text"])
        m = cs.classify_speech(run.taxes, t["text"], none)
        if not m:
            if len(t["text"]) < len(held.get(sid) or "") and not run.dry_run:
                # The first reader ran the next speaker's words into this one,
                # and what matched was theirs: the row stays, off our ground.
                run.conn.execute("UPDATE pe_speeches SET text=?, excerpt=?, areas='[]', matched_terms='[]' "
                                 "WHERE speech_id=?", (t["text"], t["text"][:300], sid))
            continue
        matched += 1
        hit = resolve(t["label"], date, rolls) if t["role"] == "member" else None
        if not hit and t["role"] == "member" and isinstance(rolls, dict) and rolls.get("early"):
            hit = early_member(run, t["label"], date, rolls["early"])
        run.speech({"speech_id": sid, "doc_id": doc_id, "date": date, "chamber": chamber,
                    "debate_id": cs.short_id(doc_id), "debate": debate,
                    "speaker": person(hit) if hit else t["label"],
                    "party": (t["bracket"] or None) if t["role"] == "member" else None,
                    "role": t["role"], "person_id": hit[0] if hit else None,
                    "text": t["text"], "url": url, "title_areas": none.areas}, m)
    # A page with no transcript is read: it will not gain one.
    run.read(doc_id, "speeches", date, READER, len(spoken), matched, chars, "read")
    run.log("  [diario] {0} {1}: {2} contribution(s), {3} on our ground".format(
        date, title, len(spoken), matched))



# --- the Senate's committees (19 December 2026) ----------------------------------------
#
# Each of the Senate's committees has a page of its sittings
# (senado.congreso.gob.pe/comisiones/<year>/<committee>/sesiones/) with the
# sitting's documents: the agenda, guests' slides and the acta of an earlier
# sitting, offered for approval ('SO-008-ACTA-30-11-2026', 'Acta'). The acta is
# a PDF of minutes in reported speech, dated in its head ('Lima, martes 24 de
# noviembre de 2026'); a member's turn is a paragraph of its own:
#     'La señora senadora Alcorta Suero (RP) informó sobre 2 proposiciones ...'
#     'El señor senador Morales Ramírez (JPP) informó que el plan de trabajo ...'
# and that paragraph is what is stored, as the record words it. The chair ('El
# señor presidente ...') is never stored. The Cámara de Diputados lists no
# committee pages yet (19 December 2026).

SENATE = "https://senado.congreso.gob.pe"
SENATE_COMMITTEES = SENATE + "/comisiones/{0}/"
# pe-k2 (19 December 2026): a sitting's acta is listed twice, once under the sitting
# and once under the next one for approval, under two document ids: it is now kept
# as the committee's acta of that day, so the second copy is the same record.
COMMITTEE_READER = "pe-k4"     # k4: scans read by OCR (20 December 2026)
COMMITTEE_READERS = ("pe-k1", "pe-k2", "pe-k3", "pe-k4")
# pe-k3 (19 December 2026): the turn as other committees write it ('El senador
# Muñante Barrios señaló ...', 'Participó la senadora Karla Schaefer Cuculiza quien
# señaló ...', no party), and the date in words ('jueves veintinueve de octubre').
# An acta an earlier reader found no turn in is read again.
_COMMITTEE_LINK = re.compile(r'href="(?:https://senado\.congreso\.gob\.pe)?/comisiones/(\d{4})/([a-z0-9-]+)/"')
_DOCUMENT = re.compile(r'href="/\?cco_documento=([0-9a-f-]{36})"[^>]*>(.*?)</a>', re.S)
_ACTA_DATE = re.compile(r"Lima,\s+(?:(?:lunes|martes|mi[eé]rcoles|jueves|viernes|s[aá]bado|domingo)\s*,?\s+)?"
                        r"(\d{1,2})\s+de\s+([a-záéíóú]+)\s+(?:de|del)\s+(\d{4})", re.I)
_ACTA_COMMITTEE = re.compile(r"(COMISI[ÓO]N\s+(?:DE\s+|ESPECIAL\s+|MULTIPARTIDARIA\s+)?[A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ ,\n]{3,160}?)\s*\n\s*(?:\d{4}|Periodo|“)")
_SENATOR = re.compile(r"^(?:(?:El|La)\s+(?:señora?\s+)?(?:senador|diputad[oa]|congresista)a?|"
                      r"Particip[óo]\s+(?:el|la)\s+(?:señora?\s+)?(?:senador|diputad[oa]|congresista)a?)\s+"
                      r"(?P<name>[A-ZÁÉÍÓÚÑ][\wáéíóúñü'-]+(?:\s+(?:de\s+la\s+|del\s+|de\s+)?[A-ZÁÉÍÓÚÑ][\wáéíóúñü'-]+){1,4}?)"
                      r"\s*(?:\((?P<party>[^()\n]{1,15})\))?\s*,?\s+(?:quien\s+)?(?=[a-záéíóúñ])")
_DAY_WORDS = {w: i for i, w in enumerate(
    "uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince dieciséis diecisiete "
    "dieciocho diecinueve veinte veintiuno veintidós veintitrés veinticuatro veinticinco veintiséis veintisiete "
    "veintiocho veintinueve treinta treintaiuno".split(), 1)}
_WORD_DATE = re.compile(r"(?:lunes|martes|mi[eé]rcoles|jueves|viernes|s[aá]bado|domingo|Lima,\s+el)\s+(?:(\d{1,2})|([a-záéíóúñ]+))\s+"
                        r"de\s+([a-záéíóú]+)(?:\s+(?:de|del)\s+(\d{4}))?", re.I)
_NARRATION = re.compile(r"^(?:(?:El|La)\s+señora?\b|Seguido|Acto\s+seguido|Siendo\s+las|A\s+continuaci[oó]n|Luego|"
                        r"Finalmente|Al\s+no\s+haber|Sometid[oa]|Se\s+(?:aprob|dio|levant|registr)|[IVX]+\.\s|"
                        r"Concluid[oa]|No\s+habiendo)")
_PAGE = re.compile(r"Pág\.\s*\d+\s+de\s+\d+")
_HEADING_DATE = re.compile(r"^\s*(\d{1,2})\s+DE\s+([A-ZÁÉÍÓÚ]+)\s+DE(?:L)?\s+(\d{4})\s*$", re.M)
MONTHS = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7, "agosto": 8,
          "septiembre": 9, "setiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12}


def senate_committees(page):
    """[(year, slug)] of a year's committee pages."""
    return sorted({(y, slug) for y, slug in _COMMITTEE_LINK.findall(page or "")})


def committee_actas(page):
    """[(document id, label)] of the actas a committee's sittings page offers."""
    out, seen = [], set()
    for doc, inner in _DOCUMENT.findall(page or ""):
        inner = re.sub(r'<span class="screen-reader-text">.*?</span>', " ", inner, flags=re.S)
        label = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", inner)).split())
        if re.search(r"(?i)\bacta\b", label) and not re.search(r"(?i)sumilla", label) and doc not in seen:
            seen.add(doc)
            out.append((doc, label))
    return out


def acta_parts(text):
    """(ISO date or None, committee or None, [(name, party, paragraph)]) of an acta's text."""
    text = (text or "").replace("\f", "\n")
    m = _ACTA_DATE.search(text)
    date = None
    if m and MONTHS.get(fold(m.group(2)).lower()):
        try:
            date = datetime.date(int(m.group(3)), MONTHS[fold(m.group(2)).lower()], int(m.group(1))).isoformat()
        except ValueError:
            date = None
    if not date:
        w = _WORD_DATE.search(text)
        month = MONTHS.get(fold(w.group(3)).lower()) if w else None
        day = (int(w.group(1)) if w.group(1) else _DAY_WORDS.get(w.group(2).lower())) if month else None
        year = w.group(4) if w and w.group(4) else (re.search(r"(?<!\d)(20\d\d)(?!\d)", text) or [None, None])[1] if month else None
        if day and year:
            try:
                date = datetime.date(int(year), month, day).isoformat()
            except ValueError:
                date = None
    if not date:
        h = _HEADING_DATE.search(text)         # '19 DE AGOSTO DE 2026', a heading line of its own
        month = MONTHS.get(fold(h.group(2)).lower()) if h else None
        if month:
            try:
                date = datetime.date(int(h.group(3)), month, int(h.group(1))).isoformat()
            except ValueError:
                date = None
    c = _ACTA_COMMITTEE.search(text)
    committee = " ".join(c.group(1).split()).strip(" ,") if c else None
    # A turn opens a line of its own and runs to a blank line or the next line
    # that opens a turn or the record's own narration.
    said, cur = [], None
    for line in text.split("\n") + [""]:
        line = _PAGE.sub(" ", line).strip()
        if line and not re.search(r"[a-záéíóúñ]", line) and len(line) > 12 or line.startswith(("“DECENIO", "“AÑO")):
            continue                                  # the page's running head
        s = _SENATOR.match(line)
        if cur and (not line or s or _NARRATION.match(line)):
            said.append((cur[0], cur[1], " ".join(" ".join(cur[2]).split())))
            cur = None
        if s:
            cur = (" ".join(s.group("name").split()), (s.group("party") or "").strip() or None, [line])
        elif cur:
            cur[2].append(line)
    return date, committee, said


_LABEL_DATE = (re.compile(r"(?<!\d)(20\d\d)-(\d\d)-(\d\d)(?!\d)"), re.compile(r"(?<!\d)(\d\d)-(\d\d)-(20\d\d)(?!\d)"),
               re.compile(r"(?<!\d)(\d\d)\.(\d\d)\.(20\d\d|\d\d)(?!\d)"),                    # '15.09.26', '04.09.2026'
               re.compile(r"(?<!\d)(\d\d)(\d\d)(20\d\d)(?!\d)"), re.compile(r"(?<!\d)(\d\d)(\d\d)(\d\d)(?!\d)"))


_LABEL_MONTH = re.compile(r"(?<!\d)(\d{1,2})\s*(ene|feb|mar|abr|may|jun|jul|ago|sept?|set|oct|nov|dic)[a-z]*\.?\s*(20\d\d|\d\d)(?!\d)", re.I)
_MONTH3 = {"ene": 1, "feb": 2, "mar": 3, "abr": 4, "may": 5, "jun": 6, "jul": 7, "ago": 8, "sep": 9, "sept": 9,
           "set": 9, "oct": 10, "nov": 11, "dic": 12}


_LABEL_WORDS = re.compile(r"(?<!\d)(\d{1,2})\s+de\s+([a-záéíóú]+)\s+de(?:l)?\s+(20\d\d)", re.I)


def label_date(label):
    """The sitting's date a document's label carries ('Sexta Ord_2026-10-06-ACTA',
    'SO-008-ACTA-30-11-2026', 'CCRYRREE 08092026', 'CCRYRREE 290926'), or None."""
    for i, rx in enumerate(_LABEL_DATE):
        m = rx.search(label or "")
        if not m:
            continue
        y, mo, d = (m.group(1), m.group(2), m.group(3)) if i == 0 else (m.group(3), m.group(2), m.group(1))
        try:
            return datetime.date(int(y if len(y) == 4 else "20" + y), int(mo), int(d)).isoformat()
        except ValueError:
            continue
    m = _LABEL_WORDS.search(label or "")          # 'celebrada el 25 de noviembre de 2026', 'setiembres'
    if m:
        month = next((n for name, n in MONTHS.items() if fold(m.group(2)).lower().startswith(name)), None)
        if month:
            try:
                return datetime.date(int(m.group(3)), month, int(m.group(1))).isoformat()
            except ValueError:
                pass
    m = _LABEL_MONTH.search(label or "")
    if m:
        y = m.group(3) if len(m.group(3)) == 4 else "20" + m.group(3)
        try:
            return datetime.date(int(y), _MONTH3[m.group(2).lower()], int(m.group(1))).isoformat()
        except ValueError:
            return None
    return None


def empty_read(conn, doc_id):
    """An earlier reader read the acta and found no turn in it."""
    row = conn.execute("SELECT segments FROM pe_record_reads WHERE doc_id=?", (doc_id,)).fetchone()
    return bool(row) and not row[0]


def committees(run):
    """The Senate committees' actas, every year from 2026 to this one."""
    pe_store.ensure_schema(run.conn)
    members = chamber_roster(run.conn, "senado")
    none = cs.classify_title(run.taxes, "")
    done = 0
    for year in range(2026, int(run.today[:4]) + 1):
        try:
            listing = decode(run.client.get_bytes(SENATE_COMMITTEES.format(year), FEED,
                                                  "senado-comisiones-{0}".format(year), timeout=TIMEOUT))
        except FetchError as exc:
            run.gap("the Senate's committees of {0} are unreadable: {1}".format(year, str(exc)[:100]))
            continue
        for y, slug in senate_committees(listing):
            url = "{0}/comisiones/{1}/{2}/sesiones/".format(SENATE, y, slug)
            try:
                page = decode(run.client.get_bytes(url, FEED, "senado-comision-" + slug, timeout=TIMEOUT))
            except FetchError as exc:
                run.gap("the Senate committee {0}'s sittings are unreadable: {1}".format(slug, str(exc)[:100]))
                continue
            for doc, label in committee_actas(page):
                copy_id = "senado/comision/" + doc
                version, status = cs.read_state(run.conn, CC, copy_id)
                if status == "read" and (version or "").startswith(COMMITTEE_READERS) and not (
                        version != COMMITTEE_READER and empty_read(run.conn, copy_id)):
                    continue
                if run.out_of_time("committee actas", done):
                    return
                pdf = "{0}/?cco_documento={1}".format(SENATE, doc)
                try:
                    text = acta_text(run.client.get_bytes(pdf, FEED, "acta-" + doc, timeout=TIMEOUT, archive=False))
                except (FetchError, subprocess.SubprocessError) as exc:
                    run.gap("the Senate committee acta {0} ({1}) is unreadable: {2}".format(doc, label, str(exc)[:100]))
                    continue
                done += 1
                date, committee, said = acta_parts(text)
                date = date or label_date(label)
                doc_id = "senado/comision/{0}/{1}".format(slug, date) if date else copy_id
                if doc_id != copy_id:
                    version, status = cs.read_state(run.conn, CC, doc_id)
                    if version != COMMITTEE_READER and empty_read(run.conn, doc_id):
                        status = None                    # an earlier reader found no turn: read again
                    # pe-k1 kept a copy under its document id: the same day and turns is the same acta
                    twin = run.conn.execute(
                        "SELECT 1 FROM pe_record_reads WHERE feed='committees' AND version='pe-k1' AND date=? "
                        "AND segments=? AND status='read' AND doc_id LIKE 'senado/comision/%'",
                        (date, len(said))).fetchone() if said else None
                    if status == "read" or twin:         # the same sitting's acta, listed again
                        run.read(copy_id, "committees", date, COMMITTEE_READER, 0, 0, 0, "read")
                        run.conn.commit()
                        continue
                if not date:
                    run.gap("the Senate committee acta {0} ({1}) has no date".format(doc, label), permanent=True)
                where = proper(committee) if committee else proper(slug.replace("-", " "))
                matched = chars = 0
                for i, (name, party, para) in enumerate(said if date else (), 1):
                    chars += len(para)
                    m = cs.classify_speech(run.taxes, para, none)
                    if not m:
                        continue
                    matched += 1
                    hit = resolve_name(name, date, members)
                    run.speech({"speech_id": "{0}#{1}".format(doc_id, i), "doc_id": doc_id, "date": date,
                                "chamber": "Senado", "debate_id": cs.short_id(doc_id),
                                "debate": "{0}, acta ({1})".format(where, label)[:400],
                                "speaker": person(hit) if hit else name, "party": party,
                                "role": "member", "person_id": hit[0] if hit else None,
                                "text": para, "url": pdf, "title_areas": none.areas}, m)
                run.read(doc_id, "committees", date, COMMITTEE_READER, len(said), matched, chars, "read")
                if doc_id != copy_id:
                    run.read(copy_id, "committees", date, COMMITTEE_READER, 0, 0, 0, "read")
                run.conn.commit()
                run.log("  [comisiones] {0} {1} ({2}): {3} turn(s), {4} on our ground".format(
                    date or "undated", where, label, len(said), matched))

# THE CÁMARA DE DIPUTADOS' COMMITTEES (20 December 2026). The Cámara's own
# committee pages list no documents; its sittings are in the Congress's session
# viewer (wb2server.congreso.gob.pe/visor-sesiones), whose API answers 401 without
# the Basic credentials the viewer's own script sends for every visitor. Chris
# approved sending them (decision card, 20 December 2026): they are the public
# page's, used here as the page uses them and nowhere else. If the API ever asks
# for a real sign-in or a CAPTCHA, the step records a gap and stops.
#   GET sesiones/criterios                   committees (codTipoParl D), annual periods
#   GET sesiones/busqueda?...&comision=<id>  a committee's sittings in a period
#   GET sesiones/<idSesion>                  the agenda: actasAnteriores, the minutes
#                                            of earlier sittings, as files
# Each minutes file is a PDF in reported speech ('La diputada Liliana Milagros
# Takayama Jiménez, informó que ...'), read like the Senate's.
VIEWER_API = "https://api.congreso.gob.pe/service-portal-publico/sesiones"
VIEWER_LOGIN = "Basic " + base64.b64encode(b"userNamePortal:passwordPortal").decode("ascii")
CAMARA_READER = "pe-dk4"       # dk2: the date as a heading line; dk3: more label forms, minutes only;
                               # dk4: scans read by OCR.
                               # Minutes an earlier reader found undated are read again.
CAMARA_TYPE = "D"
_INTERNAL = ("https://api.congreso.net", "https://svr-appserver2.congreso.net")


def viewer(run, path, slug):
    raw = run.client.get_bytes("{0}/{1}".format(VIEWER_API, path), FEED, slug, timeout=TIMEOUT,
                               headers={"Authorization": VIEWER_LOGIN, "Accept": "application/json"})
    return json.loads(decode(raw)).get("result")


def public_url(url):
    """The file link as the viewer opens it: its internal host swapped for the public one."""
    for host in _INTERNAL:
        if (url or "").startswith(host):
            return "https://api.congreso.gob.pe" + url[len(host):]
    return url


def camara_committees(run):
    """The Cámara de Diputados' committee minutes, from the session viewer."""
    pe_store.ensure_schema(run.conn)
    members = chamber_roster(run.conn, "diputados")
    none = cs.classify_title(run.taxes, "")
    try:
        crit = viewer(run, "criterios", "visor-criterios")
    except (FetchError, ValueError) as exc:
        run.gap("the session viewer's committee list is unreadable: {0}".format(str(exc)[:120]))
        return
    years = sorted({p["perLegId"] for p in crit.get("periodosAnuales") or []
                    if p.get("perLegId") and "2026" <= str(p["perLegId"]) <= run.today[:4]
                    and (p.get("fecIni") or "") <= run.today}, reverse=True)
    comms = [c for c in crit.get("comisiones") or [] if c.get("codTipoParl") == CAMARA_TYPE and c.get("perParId")]
    done = 0
    for year in years:
        for c in comms:
            q = urllib.parse.urlencode({
                "periodoParlamentario": c["perParId"], "codigoTipoParlamento": CAMARA_TYPE,
                "periodoLegislativo": year, "tipoComision": c.get("tipoComisionId") or "",
                "comision": c["comisionId"], "sesion": "", "descentralizada": "false", "conjunta": "false",
                "continuada": "false", "fechaInicio": "", "fechaFin": "", "fecha": ""})
            try:
                sittings = viewer(run, "busqueda?" + q, "visor-comision-{0}-{1}".format(c["comisionId"], year)) or []
            except (FetchError, ValueError) as exc:
                run.gap("the Cámara committee {0}'s sittings of {1} are unreadable: {2}".format(
                    c.get("nombreComision"), year, str(exc)[:100]))
                continue
            for sitting in sittings:
                sid = sitting.get("idSesion")
                state_id = "diputados/sesion/{0}".format(sid)
                if cs.read_state(run.conn, CC, state_id) == (CAMARA_READER, "read"):
                    continue                    # a newer reader visits each sitting once more
                if run.out_of_time("Cámara committee minutes", done):
                    return
                try:
                    agenda = (viewer(run, str(sid), "visor-sesion-{0}".format(sid)) or {}).get("agenda") or {}
                except (FetchError, ValueError) as exc:
                    run.gap("the Cámara sitting {0} is unreadable: {1}".format(sid, str(exc)[:100]))
                    continue
                for f in agenda.get("actasAnteriores") or []:
                    done += camara_acta(run, c, f, members, none)
                # a sitting is read for good once the next has listed its minutes; one still
                # convened may list more, so only one more than three weeks old is marked
                held = sitting.get("fecha") or ""
                iso = "{2}-{1}-{0}".format(*held.split("/")) if held.count("/") == 2 else None
                if iso and iso < (datetime.date.fromisoformat(run.today) - datetime.timedelta(days=21)).isoformat():
                    run.read(state_id, "committees", iso, CAMARA_READER, 0, 0, 0, "read")
                run.conn.commit()


def camara_acta(run, committee, f, members, none):
    """One minutes file. 1 when it was fetched, 0 when it was read before."""
    url = public_url(f.get("idAlfresco") or "")
    m = re.search(r"idDocument=([0-9a-f-]{36})", url)
    label = f.get("nombreArchivo") or f.get("descripcion") or ""
    if not m or not re.search(r"(?i)\bacta", label):
        return 0                # the agenda also links bills, work plans and lists of letters
    doc_id = "diputados/comision/" + m.group(1)
    version, status = cs.read_state(run.conn, CC, doc_id)
    if status == "read" and not (version != CAMARA_READER and not run.conn.execute(
            "SELECT date FROM pe_record_reads WHERE doc_id=?", (doc_id,)).fetchone()[0]):
        return 0
    try:
        text = acta_text(run.client.get_bytes(url, FEED, "acta-" + m.group(1), timeout=TIMEOUT, archive=False))
    except (FetchError, subprocess.SubprocessError) as exc:
        run.gap("the Cámara committee minutes {0} ({1}) are unreadable: {2}".format(m.group(1), label, str(exc)[:100]))
        return 1
    date, _, said = acta_parts(text)
    date = date or label_date(label)
    where = "Comisión de {0}".format(committee.get("nombreComision") or "").strip()
    if not date:
        run.gap("the Cámara committee minutes {0} ({1}) have no date".format(m.group(1), label), permanent=True)
    matched = chars = 0
    for i, (name, party, para) in enumerate(said if date else (), 1):
        chars += len(para)
        hit_m = cs.classify_speech(run.taxes, para, none)
        if not hit_m:
            continue
        matched += 1
        hit = resolve_name(name, date, members)
        run.speech({"speech_id": "{0}#{1}".format(doc_id, i), "doc_id": doc_id, "date": date,
                    "chamber": "Cámara de Diputados", "debate_id": cs.short_id(doc_id),
                    "debate": "{0}, acta ({1})".format(where, label)[:400],
                    "speaker": person(hit) if hit else name, "party": party or (hit[3] if hit else None),
                    "role": "member", "person_id": hit[0] if hit else None,
                    "text": para, "url": url, "title_areas": none.areas}, hit_m)
    run.read(doc_id, "committees", date, CAMARA_READER, len(said), matched, chars, "read")
    run.conn.commit()
    run.log("  [diputados-comisiones] {0} {1} ({2}): {3} turn(s), {4} on our ground".format(
        date or "undated", where, label, len(said), matched))
    return 1


if __name__ == "__main__":
    sys.exit(cs.main(CC, {"speeches": speeches, "committees": committees, "camara-committees": camara_committees}, lookback_days=60, doc=__doc__, configure=configure))
