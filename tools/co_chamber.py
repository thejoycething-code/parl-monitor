#!/usr/bin/env python3
"""Colombia: what was said in both chambers' plenaries, from the actas printed
in the Gaceta del Congreso.

    python3 tools/co_chamber.py --only speeches                 # the weekly step: new actas
    python3 tools/co_chamber.py --only speeches --term 2025     # the Gacetas of one year
    python3 tools/co_chamber.py --only speeches --term 2019     # an older year: lists its issues, then reads them
    python3 tools/co_chamber.py --reclassify

Built 13 December 2026 (Chris: "keep going in every thread closing gaps"), on
the shared chamber layer (src/chamber_store.py).

THE SOURCE: the same issues tools/co_gaceta.py reads the votes from. Its ledger
(co_gacetas) already says which numbers are plenary actas, Senate or Cámara,
since about September 2024, so nothing is searched for here. The Senate issues'
text was archived when their votes were read (data/raw/<day>/
co-gaceta_gc-<year>-<number>-text.json.gz), so that copy is used where this machine holds it;
otherwise the issue is fetched from www.redjurista.com's keyless copy. An acta is
printed 3 to 13 months after its sitting: for the record, not for alerts.

A contribution opens on the acta's own heading, over one to four lines:
    Cámara  'Intervención del Representante a la Cámara, Santiago Osorio Marín:'
    Senate  'Con la venia de la Presidencia hace uso de la palabra la honorable
             Senadora María Angélica Guerra López, quien deja una constancia:'
and runs to the next heading of any kind: another speaker, the Presidency
('Dirección de Presidencia, ...', 'La Presidencia concede ...') or the
Secretaría. Those two are never stored. The contents list at the front ends its
entries in dots and page numbers, so it opens nothing.

THE DEBATE is the sitting: the acta heads no debates, so a speech is classified
on its own words only. An issue may print several actas; a speech takes the date
of the nearest acta heading above it.

WHO SPOKE. The acta prints given names first, the rosters (co_members) surnames
first, so the two are joined on the set of names, within the chamber; otherwise the acta's name is kept and no member is guessed.

Exit codes as every chamber collector: 0, 3 (stored with gaps), 1.
"""

from __future__ import annotations

import datetime
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import yaml  # noqa: E402

from src import chamber_store as cs  # noqa: E402
from src.http import FetchError  # noqa: E402

import co_gaceta as gaceta  # noqa: E402

CC = "co"
FEED = "co-chamber"
READERS = {"senado_acta": "co-2", "camara_acta": "co-3"}
# co-3 (15 December 2026) reads 'Intervención Representante X:', the Cámara's
# heading of 2020 and 2021, as well as 'Intervención del Representante X:'. An
# issue co-1 found speakers in stands; one it found none in is read again.
STANDS = {"camara_acta": "co-1"}
UNDATED = "/d2"                # marks an issue with no date found; raise it when actas_in learns another form
THROTTLE_S = 1.0
MAX_ISSUES = 6             # actas a weekly run reads, at most
KINDS = {"senado_acta": ("senado", "Senado de la República"),
         "camara_acta": ("camara", "Cámara de Representantes")}


def configure(client):
    if hasattr(client, "set_host_throttle"):
        client.set_host_throttle(gaceta.HOST, THROTTLE_S)


def fold(text):
    return gaceta.co_store_deaccent(text or "").lower()


# --- the text --------------------------------------------------------------------------

def issue_text(run, year, number):
    text = gaceta.archived_text(getattr(run.client, "raw_dir", None) or os.path.join(ROOT, "data", "raw"),
                                year, number)
    if text:
        return text
    raw = run.client.get_bytes(gaceta.url_for(year, number), FEED,
                               "gc-{0}-{1:04d}".format(year, number), archive=False, timeout=600)
    if len(raw) > gaceta.MAX_PDF:
        raise ValueError("{0} bytes, over the cap".format(len(raw)))
    return gaceta.all_text(raw)


# A capital kerned away from its word: 'V otación', 'T iene' (A, E, O and Y are words).
_KERNED = re.compile(r"(?<![^\W\d_])([BCDFGHJKLMNPQRSTVWXZÑ] (?=[a-záéíóúñü]{2,})|A (?=ída\b|ngel))")


def tidy(text):
    """The text's lines with page furniture dropped and kerned capitals put back."""
    lines = (re.sub(r"\s+", " ", l).strip() for l in (text or "").splitlines())
    text = "\n".join(_KERNED.sub(lambda m: m.group(0)[0], l) for l in lines if l and not gaceta._FURNITURE.match(l))
    text = re.sub(r"(?<=[a-z])¿(?=[a-zéí])", "fi", text)           # the 'fi' of some 2017 fonts: 'O¿cina'
    # A word broken at the line's end goes whole on the first line ('Aristi-' / 'zábal').
    return re.sub(r"([^\W\d_])-\n([a-záéíóúñü]+)(?: |(?=\n)|(?=[^\w]))", r"\1\2\n", text)


# --- the acta --------------------------------------------------------------------------

_NAME = r"[A-ZÁÉÍÓÚÑÜ][^\d:;.…()\"“”]{4,110}?"
_CAMARA = re.compile(
    r"^Intervenci[oó]n\s+(?P<del>(?:del|de\s+la)\s+)?(?:honorable\s+)?(?:Representante(?:\s+a\s+la\s+C[aá]mara)?|"
    r"(?P<office>(?:señora?\s+)?(?:Vicem|M)inistr[oa]\b[^:.\d]{3,110}?))\s*,?\s+(?P<name>" + _NAME + r")\s*(?::[ \n]|\.\n)",
    re.M)
_VENIA = r"Con\s+la\s+venia\s+(?:de\s+la|e\s+la|del\s+a)\s+[Pp]residencia\b"
_SENADO = re.compile(
    r"^(?:Recobra\s+el\s+uso\s+de\s+la\s+palabra|" + _VENIA + r"[^:.\d]{0,60}?,?\s+(?:hace\s+uso\s+de\s+la\s+"
    r"palabra|interviene|interpela|hacen?\s+uso))\b[^:.\d]{0,20}?\s+(?:el|la|al|a\s+la)\s+(?:(?:[Hh]onorable\s+)?Senadora?(?:\s+ponente)?|"
    r"(?P<office>(?:señora?\s+)?(?:doctora?\s+)?(?:Vicem|M)inistr[oa]\b[^:.\d]{3,110}?)|honorable\s+Representante"
    r"(?:\s+a\s+la\s+C[aá]mara)?|honorable)\s*,?\s+(?P<name>" + _NAME + r")\s*(?::[ \n]|\.\n)",
    re.M)
# Any other voice or any of the acta's own matter: the contribution above ends.
_CLOSE = re.compile(
    r"^(?:Intervenci[oó]n\s+(?:del|de\s+la|(?:honorable\s+)?Representante|(?:Vicem|M)inistr[oa])\b|" + _VENIA + r"|Recobra\s+el\s+uso\s+de\s+la\s+palabra\b|"
    r"Direcci[oó]n\s+de\s+(?:la\s+)?Presidencia\b|(?:Sub)?[Ss]ecretari[oa]\s+General\b|"
    r"La\s+Presidencia\s+(?:concede|somete|cierra|abre|pregunta|indica|interrumpe|solicita|ofrece|manifiesta|"
    r"designa|informa|ordena|da|levanta|hace|aplaza|dispone|interviene|reabre|declara|aclara|anuncia|convoca|"
    r"pide|aprueba|deja|comunica|agradece)\b|"
    r"(?:El|La)\s+(?:Presidente|Presidenta|Secretari[oa]|Subsecretari[oa]|Segund[oa]\s+Vicepresident[ea]|"
    r"Primer[oa]?\s+Vicepresident[ea])\b[^.\n]{0,60}(?:\n[^.\n]{0,60}){0,2}(?:manifiesta|informa|da\s+lectura|:)|"
    r"Por\s+(?:Secretar[ií]a|instrucciones\s+de\s+la\s+Presidencia|solicitud\s+de)\b|"
    r"La\s+Secretar[ií]a\s+(?:informa|da|deja|manifiesta|procede|abre|cierra|certifica|lee|anuncia)\b|"
    r"Palabras\s+(?:del|de\s+la)\s+|Publicaci[oó]n\s+(?:registro|ponencia)|Resultado\s+Registro|"
    r"Votaci[oó]n\s+nominal\b|Honorables\s+Senadores\s*$|Se\s+abre\s+(?:el\s+registro|la\s+votaci[oó]n)\b|"
    r"Leída\s+(?:est|la)|(?-i:INFORME\s+DE|TEXTO\s|PROYECTO\s+DE)|Cerrad[oa]\s+(?:su|la)\s+discusi[oó]n|I{1,3}V?\s*$|IV\s*$|VI{0,3}\s*$)", re.M | re.I)
_TRAIL = re.compile(r"(?:,\s*|\s+)(?:quien|qui[eé]n|manifiesta|y\s+manifiesta|para\s+(?:una|un)|deja|presenta|"
                    r"como\s+(?:autor|ponente|coordinador)|autora?\s+d|ponente|coordinador|en\s+su\s+(?:calidad|condici[oó]n))\b.*$",
                    re.S | re.I)
MIN_WORDS, MAX_WORDS = 2, 8


def clean_name(raw):
    name = _TRAIL.sub("", " ".join((raw or "").split())).strip(" ,")
    name = re.sub(r"^(?:(?:ponente|autora?|doctora?),?\s+)+", "", name, flags=re.I)
    words = name.split()
    if not MIN_WORDS <= len(words) <= MAX_WORDS:
        return None
    if any(w[0].islower() and fold(w) not in gaceta._PARTICLES for w in words):
        return None
    return name


def minister(whole):
    """('Ministro de Salud y Protección Social', 'Guillermo Alfonso Jaramillo')
    of the heading's whole run: the name follows its last comma or 'doctor'.
    Where neither marks it, the office alone names the speaker."""
    whole = _TRAIL.sub("", " ".join(whole.split())).strip(" ,")
    office, sep, name = whole.rpartition(", ")
    if not sep or "doctor" in name:
        office, sep, name = re.sub(r"\s+doctora?,?\s+", "|", whole).rpartition("|")
    name = clean_name(name) if sep else None
    return (re.sub(r"\s+doctora?$", "", office.strip(" ,")), name) if name else ("", whole)


def prose(text):
    """Column lines as paragraphs: a short line ending a sentence ends one."""
    paras, cur = [], ""
    for line in text.split("\n"):
        line = line.strip()
        if not line:
            continue
        if re.search(r"[^\W\d_]-$", cur) and line[:1].islower():
            cur = cur[:-1] + line
        else:
            cur = (cur + " " + line).strip()
        if line[-1:] in ".?!”»\"" and len(line) < 42:
            paras.append(cur)
            cur = ""
    if cur:
        paras.append(cur)
    return "\n".join(paras)


def contributions(text, kind):
    """[{'offset', 'name', 'role', 'office', 'text'}] of a tidied issue."""
    opener = _SENADO if kind == "senado_acta" else _CAMARA
    out = []
    for m in opener.finditer(text):
        raw_name, office = m.group("name"), " ".join((m.group("office") or "").split()).strip(" ,")
        if office:
            office, name = minister(office + m.string[m.end("office"):m.end("name")])
        else:
            name = clean_name(raw_name)
        if name is None:
            continue
        stop = _CLOSE.search(text, m.end())
        body = prose(text[m.end():stop.start() if stop else len(text)])
        out.append({"offset": m.start(), "plain": kind == "camara_acta" and not m.group("del"), "name": name, "role": "minister" if m.group("office") else "member",
                    "office": office, "text": body})
    return out


# 'Acta número 70 de la sesión plenaria presencial del miércoles 14 de mayo de
# 2025' (no 'día'), and the acta's opening words: 'a los veintinueve (29) días
# del mes de octubre de dos mil veinticinco (2025)'.
_ACTA = re.compile(r"Acta\s+(?:de\s+Plenaria\s+)?n[uú]mero\s+(\d+)\s+de\s+la\s+sesi[oó]n\b[^.\d]{0,160}?"
                   r"(\d{1,2})[°º]?\s+de\s+([a-z]+)\s+del?\s+(\d{4})", re.I)
# 'Acta de Plenaria número 307 de la sesión plenaria ordinaria del día martes 21
# de abril.': no year, so the weekday has to settle it.
_NO_YEAR = re.compile(r"Acta\s+(?:de\s+Plenaria\s+)?n[uú]mero\s+(\d+)\s+de\s+la\s+sesi[oó]n\b[^.\d]{0,160}?\b"
                      r"(lunes|martes|mi[eé]rcoles|jueves|viernes|s[aá]bado|domingo),?\s+"
                      r"(\d{1,2})[°º]?\s+de\s+([a-z]+)(?=\s*\.)", re.I)
WEEKDAYS = ("lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo")
_OPENING = re.compile(r"\((\d{1,2})[°º]?\)\s+d[ií]as?\s+del\s+mes\s+de\s+([a-z]+)\s+del?\s+[^()]{0,60}\((\d{4})\)", re.I)


def on_weekday(weekday, day, month, year):
    """The ISO date in the issue's year, or the one before, that fell on that weekday."""
    for y in (year, year - 1):
        try:
            got = datetime.date(y, gaceta.MONTHS.get(fold(month)) or 0, int(day))
        except ValueError:
            continue
        if WEEKDAYS[got.weekday()] == fold(weekday):
            return got.isoformat()
    return None


def actas_in(text, year=None):
    """[(offset, acta number or None, ISO date)]: every acta heading; the opening
    words only where no heading gives a date; a heading without a year last,
    read against `year`, the issue's own."""
    out = []
    for pattern in (_ACTA, _OPENING):
        for m in pattern.finditer(text):
            number, day, month, year = ((None,) + m.groups())[-4:]
            month = gaceta.MONTHS.get(fold(month))
            try:
                date = datetime.date(int(year), month or 0, int(day)).isoformat()
            except ValueError:
                continue
            out.append((m.start(), int(number) if number else None, date))
        if out:
            break
    if not out and year:
        out = [(m.start(), int(m.group(1)), date) for m in _NO_YEAR.finditer(text)
               for date in [on_weekday(m.group(2), m.group(3), m.group(4), int(year))] if date]
    return out


def sitting_of(offset, actas):
    """(acta number, ISO date) of the nearest acta heading above, or the first."""
    above = [a for a in actas if a[0] <= offset]
    hit = above[-1] if above else (actas[0] if actas else None)
    return (hit[1], hit[2]) if hit else (None, None)


# --- who spoke -------------------------------------------------------------------------

def name_key(name):
    return " ".join(sorted(w for w in re.findall(r"[a-z]+", fold(name).replace("'", ""))
                           if w not in gaceta._PARTICLES))


def rosters(conn):
    """{(chamber, the name's words in order of the alphabet): [(key, party)]}"""
    out = {}
    for key, chamber, name, party in conn.execute("SELECT member_key, chamber, name, party FROM co_members "
                                                "ORDER BY source LIKE 'gaceta%', member_key"):
        out.setdefault((chamber, name_key(name)), []).append((key, party))
    return out


def resolve(name, chamber, rolls):
    """(member_key, party) or None. The vote lists print one senator's name in
    more than one order, so the store holds a few under two keys with the very
    same words: one person, the open-data row first. A name that leaves one
    out ('Inti Asprilla Reyes') joins the only member who bears all of it."""
    key = name_key(name)
    hits = rolls.get((chamber, key)) or []
    words = set(key.split())
    if not hits and len(words) >= 3:
        fits = [v for (ch, k), v in rolls.items() if ch == chamber and words < set(k.split())]
        hits = fits[0] if len(fits) == 1 else []
    if len({party for _k, party in hits if party}) > 1:
        return None
    return hits[0] if hits else None


FORMER = os.path.join(ROOT, "config", "co_former_members.yaml")


def soft_key(name):
    """The name's words with the letters Spanish spells either way made one
    ('Losada' / 'Lozada', 'Besayle' / 'Besaile')."""
    words = re.findall(r"[a-z]+", fold(name).replace("'", ""))
    return frozenset(re.sub(r"(.)\1", r"\1", w.replace("z", "s").replace("v", "b").replace("y", "i").replace("h", ""))
                     for w in words if w not in gaceta._PARTICLES)


def former_members():
    """[(first day, last day, chamber, words, party)] from 2010 on."""
    with open(FORMER, encoding="utf-8") as fh:
        terms = yaml.safe_load(fh)
    return [(term[:4] + "-07-20", term[5:] + "-07-19", chamber, soft_key(name), party)
            for term, chambers in terms.items() for chamber, parties in chambers.items()
            for party, names in parties.items() for name in names]


def former_party(name, chamber, date, former):
    """The party of the one member of that chamber and term whose name fits: one
    of the two has every word of the other, two at least."""
    words = soft_key(name)
    fits = {(known, party) for start, end, ch, known, party in former
            if ch == chamber and start <= (date or "") <= end and min(len(words), len(known)) >= 2
            and (words <= known or known <= words)}
    return fits.pop()[1] if len(fits) == 1 else None


def fill_parties(conn, former):
    """The party on stored speeches that had none."""
    houses, n = {label: ch for ch, label in KINDS.values()}, 0
    for speech_id, speaker, house, date in conn.execute(
            "SELECT speech_id, speaker, chamber, date FROM co_speeches WHERE party IS NULL "
            "AND role='member'").fetchall():
        party = former_party(speaker, houses.get(house), date, former)
        if party:
            n += conn.execute("UPDATE co_speeches SET party=? WHERE speech_id=?", (party, speech_id)).rowcount
    return n


# --- the run ---------------------------------------------------------------------------

def due(conn, doc_id, kind):
    """Not read by this reader yet; an issue no date was found in is read again
    once the dates are read better (UNDATED)."""
    version, status = cs.read_state(conn, CC, doc_id)
    version, stands = version or "", STANDS.get(kind)
    if status != "read" or not version.startswith((READERS[kind], stands or READERS[kind])):
        return True
    date, segments = conn.execute("SELECT date, segments FROM co_record_reads WHERE doc_id=?", (doc_id,)).fetchone()
    if stands and version.startswith(stands) and not segments:
        return True
    return not date and not version.endswith(UNDATED)


def speeches(run):
    if not run.dry_run:
        fill_parties(run.conn, former_members())
    year = int(run.term) if run.term else None
    if year and (year < gaceta.FIRST_YEAR or year in gaceta.START):
        # An older year is not in the ledger yet (nor the first part of 2024):
        # list it first (a resumed run goes on where the last stopped), then
        # read what it found.
        if year in gaceta.START:
            found = gaceta.list_early(run.conn, run.client, year, run.today, run.budget, log=run.log)
        else:
            found = gaceta.scan_year(run.conn, run.client, year, run.today, run.budget, True,
                                     log=run.log, read=False)[0]
        run.log("  [gaceta] {0}: {1} more issue(s) listed".format(year, found))
        if run.out_of_time("issues listed", found):
            return
    rows = run.conn.execute(
        "SELECT gaceta_key, year, number, kind FROM co_gacetas WHERE kind IN ('senado_acta','camara_acta') "
        "AND (? IS NULL OR year = ?) ORDER BY year DESC, number DESC",
        (run.term, int(run.term) if run.term else None)).fetchall()
    run.log("  [gaceta] {0} plenary acta issue(s) in the ledger".format(len(rows)))
    if not rows:
        run.gap("no plenary acta in co_gacetas; tools/co_gaceta.py lists them first")
        return
    rolls, former, done = rosters(run.conn), former_members(), 0
    for key, year, number, kind in rows:
        doc_id = "gaceta/" + key
        if not due(run.conn, doc_id, kind):
            continue
        if run.term is None and done >= MAX_ISSUES:
            run.log("  [gaceta] {0} read, the most one run reads; the rest next run".format(done))
            return
        if run.out_of_time("actas", done):
            return
        done += 1
        try:
            text = issue_text(run, year, number)
        except (FetchError, ValueError) as exc:
            run.gap("gaceta {0} is unreadable: {1}".format(key, str(exc)[:100]))
            continue
        except Exception as exc:                    # noqa: BLE001 - a broken PDF is a gap
            run.gap("gaceta {0}: no text ({1})".format(key, str(exc)[:80]))
            continue
        process(run, doc_id, key, gaceta.url_for(year, number), kind, text, rolls, former)
        run.conn.commit()


def numbered(doc_id, said):
    """[(speech id, contribution)]. One under a heading co-1 did not know takes a
    number under the one before it ('#12.1'), so a stored speech keeps its id."""
    n, k, out = 0, 0, []
    for t in said:
        n, k = (n, k + 1) if t["plain"] else (n + 1, 0)
        out.append(("{0}#{1}".format(doc_id, "{0}.{1}".format(n, k) if k else n), t))
    return out


def process(run, doc_id, key, url, kind, text, rolls, former=()):
    chamber, chamber_name = KINDS[kind]
    text = tidy(text)
    actas = actas_in(text, key.split("/")[0])
    said = contributions(text, kind)
    if not actas:
        run.gap("gaceta {0}: no acta heading with a date, {1} contribution(s) not stored".format(
            key, len(said)), permanent=True)
    elif not said:
        run.gap("gaceta {0}: no contribution found".format(key), permanent=True)
    none = cs.classify_title(run.taxes, "")
    matched = chars = named = 0
    for speech_id, t in numbered(doc_id, said if actas else ()):
        if not t["text"]:
            continue
        chars += len(t["text"])
        hit = resolve(t["name"], chamber, rolls) if t["role"] == "member" else None
        acta, date = sitting_of(t["offset"], actas)
        if t["role"] == "member" and not (hit and hit[1]):      # the register has no party for a senator
            party = former_party(t["name"], chamber, date, former)
            hit = (hit[0] if hit else None, party) if hit or party else None
        named += hit is not None
        m = cs.classify_speech(run.taxes, t["text"], none)
        if not m:
            continue
        matched += 1
        run.speech({"speech_id": speech_id, "doc_id": doc_id, "date": date,
                    "chamber": chamber_name, "debate_id": cs.short_id(doc_id, str(acta)),
                    "debate": "{0}, plenaria{1}".format(chamber_name, ", acta {0}".format(acta) if acta else ""),
                    "speaker": "{0}, {1}".format(t["name"], t["office"]) if t["office"] else t["name"],
                    "party": hit[1] if hit else None, "role": t["role"],
                    "person_id": hit[0] if hit else None, "text": t["text"], "url": url,
                    "title_areas": none.areas}, m)
    run.read(doc_id, "speeches", actas[-1][2] if actas else None,
             READERS[kind] + ("" if actas else UNDATED), len(said), matched, chars, "read")
    run.log("  [gaceta] {0} {1} {2}: {3} contribution(s), {4} by a member on the roster, {5} on our "
            "ground".format(key, chamber, actas[-1][2] if actas else "undated", len(said), named, matched))



# --- the committees (18 December 2026) -------------------------------------------------
#
# The committees' actas are printed in the same Gaceta under 'ACTAS DE COMISIÓN':
# the Cámara's and the Senate's seven standing committees and the legal ones. A
# quarter of the issues the ledger called 'other' in a sample of 2024 and 2025
# (10 of 36). An acta opens 'COMISIÓN PRIMERA CONSTITUCIONAL PERMANENTE ACTA
# NÚMERO 44 DE 2025 (mayo 6)' (or 'AUDIENCIA PÚBLICA NÚMERO 42 DE 2024 (mayo 9)').
# A member's contribution opens on one of
#     'La Presidencia concede el uso de la palabra al honorable Representante
#      Jorge Eliécer Tamayo Marulanda:'          (the name may wrap)
#     'Representante Ana Paola García Soto:'      (a line of its own)
#     'honorable Senadora Nadia Blel Scaff:'
# and runs to the next voice. The chair ('Presidente:', 'Presidente; honorable
# Representante X:') and the secretary are never stored; nor, yet, are guests.
#
# Issues that were filed 'other' before the check existed are asked for page 1
# again in a --term run (two small requests each) and those that are committee
# actas read whole. A weekly run reads the new ones the ledger files as such.

COMMITTEE_READER = "k1"
PROBED = "p1"
MAX_COMMITTEE_ISSUES = 6         # committee actas a weekly run reads, at most
_COMMITTEE_ACTA = re.compile(
    r"(?:COMISI[OÓ]N\s+(?!COMISI)(?P<committee>[A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜ ,\n]{2,220}?)\s+)?"
    # 'AUDIENCIA PÚBLICA – VIRTUAL DE 2021' carries no number (21 December 2026)
    r"(?:ACTA(?:\s+CONJUNTA)?|AUDIENCIA\s+P[UÚ]BLICA)\s+(?:N[UÚ]MERO\s+(?P<num>\d+)|(?:[–-]\s*)?VIRTUAL)"
    r"\s+DE\s+(?P<year>\d{4})"
    # 'ACTA NÚMERO 04 DE 2025 CÁMARA (abril 1°)'; a member's name from the list beside
    # it may fall between the number and the date (20 December 2026)
    r"(?:\s+(?:C[AÁ]MARA|SENADO))?\s*(?:[^\n()]{1,60}\n\s*)?"
    r"\(\s*(?:(?P<month>[A-Za-záéíóú]+)\s+(?P<day>\d{1,2})\s*[°º]?|"
    # '(miércoles, 15 de abril de 2026)': the sitting's own year, not the acta's
    r"(?:(?:lunes|martes|mi[eé]rcoles|jueves|viernes|s[aá]bado|domingo)\s*,?\s+)?"
    r"(?P<day2>\d{1,2})\s*[°º]?\s+de\s+(?P<month2>[A-Za-záéíóú]+)\s+de(?:l)?\s+(?P<year2>\d{4}))\s*\)")
_MEMBER_HEAD = re.compile(
    r"^(?:(?P<lead>La\s+Presidencia\s+(?:le\s+)?concede\s+el\s+uso\s+de\s+la\s+palabra\s+(?:al|a\s+la|a)\s+)|"
    r"(?P<chair>(?:Presidente|Presidenta|Vicepresident[ea])\s*[;,]\s*)|"
    r"(?P<secretary>(?:Sub)?[Ss]ecretari[oa]\s*[;,]\s*))?"
    r"(?:(?:el|la)\s+)?(?:[Hh]onorable\s+)?(?P<who>Representante|Senadora?)\s+(?P<name>" + _NAME + r")\s*:",
    re.M)
# Any other voice: the contribution above ends.
_COMMITTEE_CLOSE = re.compile(
    r"^(?:La\s+Presidencia\b|(?:Presidente|Presidenta|Vicepresident[ea]|(?:Sub)?[Ss]ecretari[oa])\b[^:\n]{0,90}[:;]|"
    r"(?:Interviene|Intervenci[oó]n)\b|(?:(?:El|La)\s+)?(?:[Dd]octora?|[Ss]eñora?|(?:Vice)?[Mm]inistr[oa])\b[^:\n]{0,140}:)",
    re.M)


# A Senate committee's acta may be headed by its notice instead ('CUARTA SESIÓN
# ORDINARIA PRESENCIAL ... FECHA: martes 9 de septiembre de 2025'): its date and
# the committee it names stand for the heading (19 December 2026).
_FECHA = re.compile(r"FECHA:\s*(?:(?:lunes|martes|mi[eé]rcoles|jueves|viernes|s[aá]bado|domingo)\s*,?\s*)?"
                    r"(\d{1,2})\s+de\s+([a-zA-Z]+)\s+de\s+(\d{4})", re.I)
_NAMED = re.compile(r"Comisi[oó]n\s+((?:Primera|Segunda|Tercera|Cuarta|Quinta|Sexta|S[eé]ptima)"
                    r"(?:\s+Constitucional\s+Permanente)?(?:\s+del\s+(?:Honorable\s+)?Senado(?:\s+de\s+la\s+Rep[uú]blica)?|"
                    r"\s+de\s+la\s+C[aá]mara(?:\s+de\s+Representantes)?)?)", re.I)


# ... or only in its opening line: 'siendo las 11:12 de la mañana del día martes
# primero de septiembre de 2026' (Gaceta 2026/1593, comisiones conjuntas).
_SIENDO = re.compile(r"siendo\s+las\s+(?:[^.]|\.(?=\s*m\.)|(?<=\bm)\.){1,80}?\s+(?:d[ií]a|hoy)\s+(?:(?:lunes|martes|mi[eé]rcoles|jueves|viernes|s[aá]bado|domingo)\s*,?\s+)?"
                     r"(\d{1,2}|[a-zA-Záéíóú]+)\s*[°º]?\s+(?:\(\d{1,2}\)\s+)?de\s+([a-zA-Z]+)\s+(?:del?\s+)?(?:año\s+)?"
                     r"(?:[a-zA-Záéíóú\s]{3,40}\(\s*)?(\d{4})", re.I)   # 'de dos mil veinticinco (2025)'
# 'En Bogotá, D. C., el día miércoles 12 de abril de 2023, siendo las 9:16 a. m.': the date
# before the hour (21 December 2026); its heading, '(miércoles 12 de abril)', gives no year.
_EL_DIA = re.compile(r"\bel\s+d[ií]a\s+(?:(?:lunes|martes|mi[eé]rcoles|jueves|viernes|s[aá]bado|domingo)\s*,?\s+)?"
                     r"(\d{1,2}|[a-zA-Záéíóú]+)\s*[°º]?\s+(?:\(\d{1,2}\)\s+)?de\s+([a-zA-Z]+)\s+(?:del?\s+)?(?:año\s+)?"
                     r"(\d{4})\s*,?\s+siendo\s+las\b", re.I)
_DAY_WORDS = {w: i for i, w in enumerate(
    "primero dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince dieciseis diecisiete "
    "dieciocho diecinueve veinte veintiuno veintidos veintitres veinticuatro veinticinco veintiseis veintisiete "
    "veintiocho veintinueve treinta treinta y uno".split(), 1)}
_DAY_WORDS["uno"] = 1


def committee_actas(text):
    """[(offset, committee or None, acta number, ISO date)] of every committee acta
    heading in the text; where there is none, the notice's date (acta number None)."""
    out = []
    for m in _COMMITTEE_ACTA.finditer(text or ""):
        long_form = m.group("day2") is not None
        month = gaceta.MONTHS.get(fold(m.group("month2" if long_form else "month")))
        if not month:
            continue
        try:
            date = datetime.date(int(m.group("year2" if long_form else "year")), month,
                                 int(m.group("day2" if long_form else "day"))).isoformat()
        except ValueError:
            continue
        committee = " ".join((m.group("committee") or "").split()).strip(" ,") or None
        out.append((m.start(), committee, int(m.group("num")) if m.group("num") else None, date))
    if not out:
        m = (_FECHA.search(text or "") or _EL_DIA.search(text or "")
             or _SIENDO.search(text or ""))
        month = gaceta.MONTHS.get(fold(m.group(2))) if m else None
        if month:
            day = int(m.group(1)) if m.group(1).isdigit() else _DAY_WORDS.get(fold(m.group(1)).lower())
            try:
                date = datetime.date(int(m.group(3)), month, day).isoformat()
            except (TypeError, ValueError):
                return out
            named = _NAMED.search(text or "")
            out.append((0, " ".join(named.group(1).split()).upper() if named else None, None, date))
    return out


def committee_heads(text):
    """[(role, name)] of the voices a committee acta's text gives, in order:
    ('member', name) for a member, ('chair', None) and ('secretary', None)."""
    return [(t["role"], t["name"]) for t in committee_contributions(text, keep_all=True)]


def committee_contributions(text, keep_all=False):
    """[{'offset', 'role', 'who', 'name', 'text'}] of the members' contributions
    (and with keep_all the chair's and secretary's turns, no words)."""
    heads = []
    for m in _MEMBER_HEAD.finditer(text or ""):
        role = "chair" if m.group("chair") else "secretary" if m.group("secretary") else "member"
        name = clean_name(m.group("name")) if role == "member" else None
        if role == "member" and name is None:
            continue
        heads.append((m.start(), m.end(), role, m.group("who"), name))
    for m in _COMMITTEE_CLOSE.finditer(text or ""):
        if not any(a <= m.start() < b for a, b, *_r in heads):
            role = "secretary" if re.match(r"(?:Sub)?[Ss]ecretari", m.group(0)) else \
                "chair" if re.match(r"Presiden|Vicepresiden", m.group(0)) and m.group(0).rstrip().endswith(":") \
                and len(m.group(0).split()) <= 2 else "other"
            heads.append((m.start(), m.end(), role, None, None))
    heads.sort()
    out = []
    for i, (start, end, role, who, name) in enumerate(heads):
        if role in ("chair", "secretary"):
            if keep_all and (not out or out[-1]["role"] != role or True):
                out.append({"offset": start, "role": role, "who": None, "name": None, "text": ""})
            continue
        if role != "member":
            continue
        stop = heads[i + 1][0] if i + 1 < len(heads) else len(text)
        out.append({"offset": start, "role": "member", "who": who, "name": name,
                    "text": prose(text[end:stop])})
    return out


UNDATED_AGAIN = "/d7"          # an acta found with no date is read once more by each newer date reader
                               # (/d2 the notice's date, 19 December; /d3 the opening line, 20 December)


def committee_due(conn, doc_id):
    version, status = cs.read_state(conn, CC, doc_id)
    if status == "read" and version in (COMMITTEE_READER, COMMITTEE_READER + "/d2", COMMITTEE_READER + "/d3",
                                                 COMMITTEE_READER + "/d4", COMMITTEE_READER + "/d5",
                                                 COMMITTEE_READER + "/d6"):
        row = conn.execute("SELECT date FROM co_record_reads WHERE doc_id=?", (doc_id,)).fetchone()
        return not (row and row[0])
    return not (status == "read" and (version or "").startswith((COMMITTEE_READER, PROBED)))


def committees(run):
    """The committees' actas of a year (--term) or, weekly, the newest the ledger
    knows. A year's issues filed 'other' are asked for page 1 again first."""
    year = int(run.term) if run.term else None
    kinds = ("comision_acta", "other") if year else ("comision_acta",)
    rows = run.conn.execute(
        "SELECT gaceta_key, year, number, kind FROM co_gacetas WHERE kind IN ({0}) "
        "AND (? IS NULL OR year = ?) ORDER BY year DESC, number DESC".format(",".join("?" * len(kinds))),
        kinds + (year, year)).fetchall()
    rolls, former, done = rosters(run.conn), former_members(), 0
    run.log("  [comisiones] {0} issue(s) to look at".format(len(rows)))
    for key, y, number, kind in rows:
        doc_id = "gaceta/" + key
        if not committee_due(run.conn, doc_id):
            continue
        if year is None and done >= MAX_COMMITTEE_ISSUES:
            run.log("  [comisiones] {0} read, the most one run reads; the rest next run".format(done))
            return
        if run.out_of_time("committee actas", done):
            return
        done += 1
        if kind == "other":
            try:
                kind, _page1 = gaceta.peek(run.client, y, number)
            except FetchError as exc:
                run.gap("gaceta {0}: page 1 unreadable: {1}".format(key, str(exc)[:100]))
                continue
            if kind != "comision_acta":
                run.read(doc_id, "committee-probe", None, PROBED, 0, 0, 0, "read")
                run.conn.commit()
                continue
            run.conn.execute("UPDATE co_gacetas SET kind='comision_acta' WHERE gaceta_key=?", (key,))
            run.conn.commit()               # never hold a write across the next request
        try:
            text = issue_text(run, y, number)
        except (FetchError, ValueError) as exc:
            run.gap("gaceta {0} is unreadable: {1}".format(key, str(exc)[:100]))
            continue
        except Exception as exc:                    # noqa: BLE001 - a broken PDF is a gap
            run.gap("gaceta {0}: no text ({1})".format(key, str(exc)[:80]))
            continue
        process_committee(run, doc_id, key, gaceta.url_for(y, number), text, rolls, former)
        run.conn.commit()


def process_committee(run, doc_id, key, url, text, rolls, former=()):
    text = tidy(text)
    actas = committee_actas(text)
    said = committee_contributions(text)
    if not actas:
        run.gap("gaceta {0}: no committee acta heading with a date, {1} contribution(s) not stored".format(
            key, len(said)), permanent=True)
    none = cs.classify_title(run.taxes, "")
    matched = chars = named = 0
    for n, t in enumerate(said if actas else (), 1):
        if not t["text"]:
            continue
        chars += len(t["text"])
        before = [a for a in actas if a[0] <= t["offset"]] or actas[:1]
        _off, committee, acta, date = before[-1]
        chamber, chamber_name = KINDS["camara_acta" if t["who"] == "Representante" else "senado_acta"]
        hit = resolve(t["name"], chamber, rolls)
        if not (hit and hit[1]):
            party = former_party(t["name"], chamber, date, former)
            hit = (hit[0] if hit else None, party) if hit or party else None
        named += hit is not None
        m = cs.classify_speech(run.taxes, t["text"], none)
        if not m:
            continue
        matched += 1
        where = "Comisión " + committee.title() if committee else "Comisión"
        run.speech({"speech_id": "{0}#k{1}".format(doc_id, n), "doc_id": doc_id, "date": date,
                    "chamber": chamber_name, "debate_id": cs.short_id(doc_id, "k", str(acta)),
                    "debate": ("{0}, acta {1}".format(where, acta) if acta else where)[:400],
                    "speaker": t["name"], "party": hit[1] if hit else None, "role": "member",
                    "person_id": hit[0] if hit else None, "text": t["text"], "url": url,
                    "title_areas": none.areas}, m)
    run.read(doc_id, "committees", actas[-1][3] if actas else None,
             COMMITTEE_READER + ("" if actas else UNDATED_AGAIN), len(said), matched, chars, "read")
    run.log("  [comisiones] {0} {1}: {2} contribution(s), {3} by a member on the roster, {4} on our "
            "ground".format(key, actas[-1][3] if actas else "undated", len(said), named, matched))

if __name__ == "__main__":
    sys.exit(cs.main(CC, {"speeches": speeches, "committees": committees}, doc=__doc__, configure=configure))
