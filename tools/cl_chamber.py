#!/usr/bin/env python3
"""Chile: what was said in both chambers' plenaries, from the session diaries
the Congress library (BCN) publishes as open data.

    python3 tools/cl_chamber.py --only speeches                                  # the weekly step
    python3 tools/cl_chamber.py --only speeches --since 2021-01-01 --until 2021-12-31
    python3 tools/cl_chamber.py --reclassify

Built 13 December 2026 (Chris: "keep going in every thread closing gaps"), on
the shared chamber layer (src/chamber_store.py).

THE SOURCE: datos.bcn.cl, the library's linked data, already read by
src/amendtext_cl.py. Its SPARQL endpoint lists every Diario de Sesión of the
Cámara and the Senate with its date; each has an Akoma Ntoso XML file of about
half a megabyte. 1990 to 5 August 2026 when measured on 13 December 2026, some
230 a year; a diary appears two to four months after its sitting, so these
speeches are for the record, not for alerts. www.camara.cl, which refuses us,
is not touched. robots.txt allows the path and asks 10 s between requests,
which is kept. Not archived: the library is the archive, and each speech keeps
its diary's address.

On 21 October 2026 this source was left because its newest files mark up no
speeches (no <speech>). They need none: every contribution opens a paragraph
with the speaker, the same way in every year read:
    El señor VIAL.-
    La señora HERNANDO (doña Marcela).-
    El señor NÚÑEZ, don Marco Antonio (Presidente).- El acta se declara aprobada.
    El señor PARIS (ministro de Salud).-
and runs to the next one, or to the next headed section. The section's heading
is the debate, usually with the bill's boletín number. The Presidency and the
secretaries are never stored, nor are the documents printed after the sitting.

WHO SPOKE. The diary prints a surname, with the given name only where two
members share it (the Senate leaves 'El señor' and 'La señora' to tell them
apart). It is joined to a member when exactly one person who voted in
that chamber within three months of the sitting bears it, with the party
they held that day; otherwise the diary's own name stands, with no party. Votes are
held from January 2010 (Cámara) and May 2007 (Senate).

Exit codes as every chamber collector: 0, 3 (stored with gaps), 1.
"""

from __future__ import annotations

import datetime
import html
import os
import re
import sys
import unicodedata
import urllib.parse
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import chamber_store as cs  # noqa: E402
from src.amendtext_cl import BCN_THROTTLE_S, SPARQL  # noqa: E402
from src.http import FetchError  # noqa: E402

CC = "cl"
FEED = "cl-chamber"
READER = "cl-1"
HOST = "datos.bcn.cl"
DOC = "https://datos.bcn.cl/recurso/cl/documento/{0}"
TIMEOUT = 150
CHAMBERS = {"camara-de-diputados": ("camara", "Cámara de Diputados"), "senado": ("senado", "Senado")}
WEEKLY_BACK = 300              # days a weekly run looks back for diaries it has not read
WEEKLY_MAX = 15                # ... and the most it reads
NEAR_DAYS = 92
LIST = """PREFIX bcn: <http://datos.bcn.cl/ontologies/bcn-resources#>
PREFIX dc: <http://purl.org/dc/elements/1.1/>
SELECT ?d ?date ?who ?title ?xml WHERE {{
 ?d a bcn:DiarioDeSesion ; dc:date ?date ; bcn:tieneAutor ?who .
 OPTIONAL {{ ?d dc:title ?title }}
 OPTIONAL {{ ?d bcn:tieneDocumentoAkomaNtoso ?xml }}
 FILTER(str(?date) >= "{0}" && str(?date) <= "{1}")
}}"""
# A diary's sections and the single voices in them, each with its XML, for the
# few files the library cannot serve (HTTP 500 on 17 diaries of 2024 to 2026,
# 15 December 2026); a short section is there as its voices and its title only.
SECTIONS = """PREFIX bcn: <http://datos.bcn.cl/ontologies/bcn-resources#>
PREFIX dc: <http://purl.org/dc/elements/1.1/>
SELECT ?s ?x ?title WHERE {{
 ?s bcn:esParteDe <http://datos.bcn.cl/recurso/cl/documento/{0}> ; bcn:descripcionXML ?x .
 OPTIONAL {{ ?up bcn:tieneSeccionRecurso ?s ; dc:title ?title }}
}}"""
WHOLE = 0.7                    # the least share of a diary's numbered paragraphs its sections must hold


def configure(client):
    if hasattr(client, "set_host_throttle"):
        client.set_host_throttle(HOST, BCN_THROTTLE_S)


def fold(text):
    norm = unicodedata.normalize("NFKD", text or "")
    return "".join(c for c in norm if not unicodedata.combining(c)).lower()


# --- the diary's text --------------------------------------------------------------------

_LABEL = re.compile(
    r"^[\s\-–—]*(?P<art>El|La|EL|LA)\s+(?:se[ñn]or(?:a|ita)?|SE[ÑN]OR(?:A|ITA)?)\s+"
    r"(?P<name>[A-ZÁÉÍÓÚÑÜÈÇ][^(),.\[\]]{1,50}?)\s*"
    r"(?:,\s*do(?:n|ña)\s+(?P<given>[^(),.\[\]]{2,40}?)\s*)?"
    r"(?P<notes>(?:[(\[][^()\[\]]{1,120}[)\]]\s*){0,3})"
    r"(?:\.\s*[-–—]+|[-–—]+\s*\.)\s*(?P<rest>.*)$", re.S)
_NOTE = re.compile(r"[(\[]\s*([^()\[\]]+?)\s*[)\]]")
_GIVEN = re.compile(r"^do(?:n|ña)\s+(.+)$", re.I)
_CHAIR = re.compile(r"^(?:(?:vice)?president[ea]|(?:pro)?secretari[oa])(?:\s+(?:general|accidental|subrogante|suplente|"
                    r"provisional|titular|jefe|de\s+la\s+(?:c[áa]mara|corporaci[óo]n)|del\s+senado))*$", re.I)
_MINISTER = re.compile(r"^(?:bi)?(?:ministr|subsecretari)", re.I)
_ASIDE = re.compile(r"^(?:v[íi]a\s+telem|de\s+pie|desde\s|por\s+v)", re.I)
_PAPERS = ("DocumentosDeLaCuenta", "DocumentoCuenta", "AnexoDeDocumentos", "Anexo")


def label(text):
    """(surname, given, office, role, woman, rest) of a paragraph that opens a
    contribution, else None. role: 'member', 'minister', 'guest' or 'chair'."""
    m = _LABEL.match(text)
    if not m:
        return None
    name = " ".join(m.group("name").split())
    letters = [c for c in name if c.isalpha()]
    if len(letters) < 2 or sum(c.isupper() for c in letters) < 0.8 * len(letters):
        return None                                    # 'El señor Secretario da lectura ...'
    given, office = m.group("given") or "", ""
    for note in _NOTE.findall(m.group("notes")):
        g = _GIVEN.match(note)
        if g:
            given = g.group(1)
        elif not _ASIDE.match(note):
            office = note
    role = ("chair" if _CHAIR.match(office) else "minister" if _MINISTER.match(office)
            else "guest" if office else "member")
    return proper(name), proper(given), office, role, m.group("art").lower() == "la", m.group("rest").strip()


_PARTICLES = {"de", "del", "la", "las", "los", "y", "von", "van"}


def proper(name):
    out = []
    for i, w in enumerate((name or "").split()):
        low = w.lower()
        out.append(low if i and low in _PARTICLES else "-".join(p[:1].upper() + p[1:] for p in low.split("-")))
    return " ".join(out)


def tag(el):
    return el.tag.rsplit("}", 1)[-1] if isinstance(el.tag, str) else ""


def words_of(el):
    return " ".join("".join(el.itertext()).split())


def paragraphs(root):
    """(debate, text) of the sitting's paragraphs in order; debate is the
    nearest heading above, None inside the documents printed after it."""
    def walk(el, debate):
        name = tag(el)
        if name == "p":
            yield debate, words_of(el)
            return
        if name in ("heading", "meta", "coverPage", "toc"):
            return
        if any((v or "") in _PAPERS for k, v in el.attrib.items() if k == "name"):
            debate = None
        elif debate is not None:
            head = next((words_of(c) for c in el if tag(c) == "heading"), "")
            debate = head or debate
        for child in el:
            for got in walk(child, debate):
                yield got
    return walk(root, "")


def contributions(raw):
    """[{'name', 'given', 'office', 'role', 'debate', 'text'}] of a diary's XML."""
    out, cur = [], None
    for debate, text in paragraphs(ET.fromstring(raw)):
        if debate is None:
            cur = None
            continue
        got = label(text)
        if got:
            name, given, office, role, woman, rest = got
            cur = {"name": name, "given": given, "office": office, "role": role, "woman": woman, "debate": debate,
                   "paras": [rest] if rest else []}
            out.append(cur)
        elif cur is not None and text:
            if debate != cur["debate"]:
                # A heading set inside a speaker's turn: the same voice, the next item.
                cur = dict(cur, debate=debate, paras=[])
                out.append(cur)
            if not re.match(r"^[-–—]", text):            # '--(Aplausos en tribunas).'
                cur["paras"].append(text)
    for c in out:
        c["text"] = "\n".join(c.pop("paras"))
    return out


# --- who spoke ---------------------------------------------------------------------------

def name_parts(name):
    """(given words, [surname words]) of a roster name in any of its forms:
    'Andrés Longton Herrera', 'Coloma C., Juan Antonio'."""
    surname, comma, given = (name or "").partition(",")
    if comma:
        return _w(given), [w for w in _w(surname)]
    words = _w(name)
    return words, words


def _w(text):
    return [w for w in re.findall(r"[a-z]+", fold(text)) if w not in _PARTICLES]


class Roll:
    """Who voted in a chamber about a date: [(member_key, name, sex)]."""

    def __init__(self, conn):
        self.conn, self.cache, self.spells = conn, {}, {}
        for key, party, start, end in conn.execute("SELECT member_key, party, start, end FROM cl_party_spells"):
            self.spells.setdefault(key, []).append((start, end or "9999", party))

    def party(self, key, date, voted=None):
        """The party of the spell that covers the date, else that of the votes about it."""
        held = [p for a, b, p in sorted(self.spells.get(key, ())) if a <= date <= b]
        return held[-1] if held else voted

    def near(self, chamber, date):
        month = date[:7]
        if (chamber, month) not in self.cache:
            mid = datetime.date.fromisoformat(month + "-15")
            a, b = ((mid + datetime.timedelta(days=d)).isoformat() for d in (-NEAR_DAYS, NEAR_DAYS))
            rows = self.conn.execute(
                "SELECT v.member_key, m.name, m.sex, MAX(v.party) FROM cl_divisions d "
                "JOIN cl_votes v ON v.division_key = d.division_key JOIN cl_members m ON m.member_key = v.member_key "
                "WHERE d.chamber=? AND d.date>=? AND d.date<? GROUP BY v.member_key", (chamber, a, b)).fetchall()
            self.cache[(chamber, month)] = [tuple(r) for r in rows]
        return self.cache[(chamber, month)]


# Two sitting senators named Larraín, 2011 to 2014: the diary prints one 'Carlos
# Larraín' and the other, Hernán (S-34), by the surname alone (16 December 2026).
BARE = {("senado", "larrain"): ("S-34", "2011-08-01", "2014-05-31")}


def bare(house, label, date, people):
    """The member a surname printed alone is always given for, else None."""
    key, start, end = BARE.get((house, fold(label).strip()), (None, "9", ""))
    return next((p for p in people if p[0] == key), None) if start <= (date or "") <= end else None


def one_person(hits):
    """The hits without a shortened name whose full one is there too: the Senate's
    votes have both 'García R., José' and 'José García Ruminot' (15 December 2026)."""
    out = dict(hits)
    for key, (person, _sex) in hits.items():
        gives, sur = name_parts(person[1])
        if "," not in person[1] or len(sur) < 2 or len(sur[-1]) > 1:
            continue
        for other, (full, _s) in hits.items():
            w = _w(full[1])
            if "," not in full[1] and set(gives) <= set(w) and any(
                    w[i:i + len(sur) - 1] == sur[:-1] and w[i + len(sur) - 1].startswith(sur[-1])
                    for i in range(1, len(w) - len(sur) + 1)):
                out.pop(key, None)
    return out


def resolve(surname, given, people, woman=None):
    """The one member of `people` the label names, else None. The surname is
    the father's, so the mother's surname alone is no match."""
    want, first = _w(surname), set(_w(given))
    if not want:
        return None
    hits = {}
    for person in people:
        name, sex = person[1], (person[2] or "")[:1].upper()
        gives, sur = name_parts(name)
        if "," in (name or ""):
            ok = sur[:len(want)] == want
        else:
            both = len(want) > 1 and want[0] not in ("van", "von")     # 'Pérez Varela': father's and mother's
            ok = any(sur[i:i + len(want)] == want for i in range(1, len(sur) - len(want) + (both or len(sur) == 2)))     # 'Baldo Prokurica'
            # García-Huidobro is one surname: 'García' is somebody else.
            ok = ok and not re.search(r"\b" + re.escape(want[-1]) + "-", fold(name))
        if ok and want and (not first or first & set(gives)):
            hits[" ".join(_w(name))] = (person, sex)
    if len(hits) > 1 and len(first) > 1:               # 'Juan Luis Castro' is not Juan Enrique
        hits = {k: v for k, v in hits.items() if first <= set(name_parts(v[0][1])[0])} or hits
    if len(hits) > 1:
        hits = one_person(hits)
    if len(hits) > 1 and woman is not None and all(sex for _p, sex in hits.values()):
        # 'Femenino', 'Mujer' / 'Masculino', 'Hombre': only where every namesake's is on file.
        hits = {k: v for k, v in hits.items() if (v[0][2].upper() in ("FEMENINO", "MUJER")) == woman}
    return next(iter(hits.values()))[0] if len(hits) == 1 else None


# --- the run -----------------------------------------------------------------------------

def diaries(run, since, until):
    """[(id, date, chamber key, title, has XML)], newest first."""
    url = SPARQL + "?" + urllib.parse.urlencode(
        {"query": LIST.format(since, until), "format": "application/sparql-results+json"})
    reply = run.client.get_json(url, FEED, "diaries-{0}-{1}".format(since, until), archive=False, timeout=TIMEOUT)
    out = {}
    for b in ((reply or {}).get("results") or {}).get("bindings") or []:
        who = b["who"]["value"].rsplit("/", 1)[-1]
        if who in CHAMBERS:
            n = b["d"]["value"].rsplit("/", 1)[-1]
            out[n] = (n, b["date"]["value"][:10], who, (b.get("title") or {}).get("value") or "", "xml" in b)
    return sorted(out.values(), key=lambda r: (r[1], r[0]), reverse=True)


def from_sections(client, n):
    """The diary's XML put together from its sections in the library's database,
    or None when they do not hold the whole. Every paragraph is numbered through
    the diary (id="akn706631-ds3-p31"), which gives the order and shows a hole;
    a section inside another ('ds6-ds7-ds8' in 'ds6-ds7') comes with it."""
    url = SPARQL + "?" + urllib.parse.urlencode(
        {"query": SECTIONS.format(n), "format": "application/sparql-results+json"})
    reply = client.get_json(url, FEED, "sections-" + n, archive=False, timeout=TIMEOUT)
    found = {}
    for b in ((reply or {}).get("results") or {}).get("bindings") or []:
        title = (b.get("title") or {}).get("value") or ""
        if title or b["s"]["value"] not in found:
            found[b["s"]["value"]] = (re.sub(r"^\s*<\?xml[^>]*\?>", "", b["x"]["value"]), title)
    parts, numbers = [], set()
    for name, (xml, title) in found.items():
        if any(name.startswith(other + "-") for other in found):
            continue
        held = [int(x) for x in re.findall(r'<p\b[^>]*\bid="[^"]*-p(\d+)"', xml)]
        if held:
            if title:
                xml = "<debateSection><heading>{0}</heading>{1}</debateSection>".format(html.escape(title), xml)
            parts.append((min(held), xml))
            numbers.update(held)
    if not numbers or len(numbers) < WHOLE * max(numbers):
        return None
    return "<diary>{0}</diary>".format("".join(xml for _, xml in sorted(parts)))


def from_text(client, n):
    """The diary's XML made from its plain text, for one with no XML file (three
    of the 27 without one since 2018 have their whole text so, 15 December
    2026; the library answers the rest with an error or one line), or None.
    The sitting runs from the opening to the editor's signature or the papers;
    a line of its own in capitals is a heading."""
    text = client.get_bytes(DOC.format(n) + ".txt", FEED, "texto-" + n, archive=False,
                            timeout=TIMEOUT).decode("utf-8-sig", "replace")
    lines = [" ".join(line.split()) for line in text.splitlines()]
    opens = [i for i, line in enumerate(lines) if re.match(r"^II\.\s+APERTURA DE LA SESI[ÓO]N$", line)]
    if not opens:
        return None
    out, heading = [], ""
    for line in lines[opens[-1]:]:
        if re.match(r"^[IVX]+\.\s*(?:OTROS )?DOCUMENTOS DE LA CUENTA", line) or re.match(r"^[A-ZÁÉÍÓÚÑ ]{8,40},$", line):
            break
        letters = [c for c in line if c.isalpha()]
        if len(letters) >= 10 and sum(c.isupper() for c in letters) > 0.9 * len(letters) and not label(line):
            heading = re.sub(r"^[IVX]+\.\s*", "", line)
            out.append("</debateSection><debateSection><heading>{0}</heading>".format(html.escape(heading)))
        elif line:
            out.append("<p>{0}</p>".format(html.escape(line)))
    return "<diary><debateSection>{0}</debateSection></diary>".format("".join(out))


def text_of(client, n):
    """The diary's XML: its file, else its sections."""
    try:
        return client.get_bytes(DOC.format(n) + ".xml", FEED, "diario-" + n, archive=False, timeout=TIMEOUT)
    except FetchError:
        raw = from_sections(client, n)
        if not raw:
            raise
        return raw


def fill_parties(conn):
    """The party of the day on stored speeches joined to a member whose party
    was not on file when they were read."""
    return conn.execute(
        "UPDATE cl_speeches SET party=(SELECT s.party FROM cl_party_spells s WHERE s.member_key=cl_speeches.person_id "
        "AND s.start<=cl_speeches.date AND COALESCE(s.end,'9999')>=cl_speeches.date ORDER BY s.start DESC LIMIT 1) "
        "WHERE party IS NULL AND person_id IN (SELECT member_key FROM cl_party_spells)").rowcount


def join_stored(conn, roll, seen_since=""):
    """Stored speeches whose speaker was left without a member, asked again of
    the roll: the label's words, the given names first where it has them.
    `seen_since`: only those stored from that day on. Each month asked about reads
    its votes, 107 s for the 46 nobody fits, and a save holds the Mini's lock."""
    n = 0
    houses = {label: key for key, label in CHAMBERS.values()}
    for speech_id, speaker, chamber, date in conn.execute(
            "SELECT speech_id, speaker, chamber, date FROM cl_speeches WHERE role='member' AND person_id IS NULL "
            "AND COALESCE(first_seen,'9999') >= ?", (seen_since,)).fetchall():
        said, people = (speaker or "").split(), roll.near(houses.get(chamber), date)
        for i in range(len(said)):
            hit = resolve(" ".join(said[i:]), " ".join(said[:i]), people) or bare(
                houses.get(chamber), speaker, date, people)
            if hit:
                n += conn.execute("UPDATE cl_speeches SET person_id=?, party=?, speaker=? WHERE speech_id=?", (
                    hit[0], roll.party(hit[0], date, hit[3]), speaker if "," in hit[1] else proper(hit[1]), speech_id)).rowcount
                break
    return n


def speeches(run):
    if not run.dry_run:
        run.log("  [bcn] {0} stored speech(es) joined to their member".format(join_stored(run.conn, Roll(run.conn))))
        fill_parties(run.conn)
    until = run.until or run.today
    since = run.since if run.until else min(run.since, (datetime.date.fromisoformat(run.today)
                                                        - datetime.timedelta(days=WEEKLY_BACK)).isoformat())
    listed = diaries(run, since, until)
    if not listed and run.until:
        run.gap("the BCN lists no session diary from {0} to {1}".format(since, until))
        return
    todo, waiting = [], 0
    for d in listed:
        version, status = cs.read_state(run.conn, CC, "bcn/" + d[0])
        if status == "read" and version == READER:
            continue
        if d[4] or run.until:                      # a past year's without XML: its plain text, if any
            todo.append(d)
        else:
            waiting += 1
    run.log("  [bcn] {0} diaries listed {1} to {2}; {3} to read, {4} with no text file yet".format(
        len(listed), since, until, len(todo), waiting))
    if not run.until:
        todo = todo[:WEEKLY_MAX]
    roll = Roll(run.conn)
    for i, d in enumerate(todo):
        if run.out_of_time("session diaries", len(todo) - i):
            return
        try:
            process(run, d, roll)
        except (FetchError, ET.ParseError) as exc:
            if not d[4] and isinstance(exc, FetchError):
                waiting += 1
                continue
            run.gap("Diario {0} of {1}: {2}: {3}".format(d[0], d[1], type(exc).__name__, str(exc)[:120]))


def process(run, diary, roll):
    n, date, who, title, has_xml = diary
    house, chamber = CHAMBERS[who]
    raw = text_of(run.client, n) if has_xml else from_text(run.client, n)
    if not raw:
        return                                     # one line saying there is no official version
    said = contributions(raw)
    people = roll.near(house, date)
    doc_id = "bcn/" + n
    matched = chars = members = named = 0
    for i, t in enumerate(said, 1):
        if t["role"] == "chair" or not t["text"]:
            continue
        chars += len(t["text"])
        hit = None
        if t["role"] == "member":
            members += 1
            hit = resolve(t["name"], t["given"], people, t["woman"])
            named += hit is not None
        about = cs.classify_title(run.taxes, t["debate"])
        m = cs.classify_speech(run.taxes, t["text"], about)
        if not m:
            continue
        matched += 1
        name = (t["given"] + " " + t["name"]).strip()
        if hit and "," not in hit[1]:
            name = proper(hit[1])
        elif t["office"]:
            name += ", " + t["office"]
        run.speech({"speech_id": "{0}#{1}".format(doc_id, i), "doc_id": doc_id, "date": date, "chamber": chamber,
                    "debate_id": cs.short_id(doc_id, t["debate"]), "debate": t["debate"] or title, "speaker": name,
                    "party": roll.party(hit[0], date, hit[3]) if hit else None, "role": t["role"], "person_id": hit[0] if hit else None,
                    "text": t["text"], "url": DOC.format(n), "title_areas": about.areas}, m)
    run.read(doc_id, house, date, READER, len(said), matched, chars, "read")
    run.log("  [bcn] {0} {1} {2}: {3} contribution(s), {4} of {5} by a member joined to the roll, "
            "{6} on our ground".format(house, date, n, len(said), named, members, matched))
    if not said:
        run.gap("Diario {0} of {1}: no speaker found in {2} bytes".format(n, date, len(raw)), permanent=True)



# --- the committees' reports (19 December 2026) ---------------------------------------
#
# The library holds no committee transcripts, but it holds the committees' reports
# on bills (bcn:InformeComisionLegislativa, 23,615 from 1990 to August 2026, some
# 500 a year), each with its committee, its bill and an Akoma Ntoso file. A report
# tells the committee's debate in reported speech, a member's turn a paragraph of
# its own:
#     'El Honorable Senador señor Macaya remarcó el alto consenso que ...'
#     'La Honorable Senadora señora Gatica felicitó la iniciativa del Ejecutivo ...'
#     'El diputado señor Longton señaló que ...'
# with what follows it on the same voice ('Agregó que ...'). That turn is what is
# stored, as the report words it, dated the report's day. Guests, advisers and the
# committee's own narration are not stored.

REPORT_READER = "cl-k1"
REPORT_WEEKLY_MAX = 15
NO_FILE = "/none"
REPORTS = """PREFIX bcn: <http://datos.bcn.cl/ontologies/bcn-resources#>
PREFIX dc: <http://purl.org/dc/elements/1.1/>
SELECT ?d ?date ?who ?com ?bill ?xml WHERE {{
 ?d a bcn:InformeComisionLegislativa ; dc:date ?date ; bcn:tieneAutor ?who .
 OPTIONAL {{ ?d bcn:tieneComision ?com }}
 OPTIONAL {{ ?d bcn:tieneProyectoDeLey ?bill }}
 OPTIONAL {{ ?d bcn:tieneDocumentoAkomaNtoso ?xml }}
 FILTER(str(?date) >= "{0}" && str(?date) <= "{1}")
}}"""
_TURN = re.compile(r"^(?P<woman>El|La)\s+(?:(?:[Hh]onorable|H\.)\s+)?(?P<office>[Ss]enador(?:a)?|[Dd]iputad[oa])\s+"
                   r"(?:señora?\s+)?(?P<name>[A-ZÁÉÍÓÚÑ][\wáéíóúñü'-]+(?:\s+(?:de\s+la\s+|del\s+|de\s+)?[A-ZÁÉÍÓÚÑ][\wáéíóúñü'-]+){0,3})"
                   r"(?:\s*\([^)]{0,60}\))?\s*,?\s+(?P<rest>[a-záéíóúñ¿].*)$")
_SAME_VOICE = re.compile(r"^(?:Agreg[óo]|Añadi[óo]|Indic[óo]|Señal[óo]|Precis[óo]|Explic[óo]|Sostuvo|Manifest[óo]|"
                         r"Recalc[óo]|Enfatiz[óo]|Plante[óo]|Destac[óo]|Expres[óo]|Afirm[óo]|Advirti[óo]|Consult[óo]|"
                         r"Pregunt[óo]|Asimismo|Adem[áa]s|Por otra parte|Por otro lado|Finalmente|En ese sentido|"
                         r"En tal sentido|Luego|A su juicio|En su opini[óo]n|Concluy[óo]|Reiter[óo]|Insisti[óo]|Hizo presente)\b")


def report_turns(raw):
    """[{'name', 'woman', 'house', 'text'}] of a committee report's XML."""
    out, cur = [], None
    for _debate, text in paragraphs(ET.fromstring(raw)):
        if not text:
            continue
        m = _TURN.match(text)
        if m:
            cur = {"name": m.group("name"), "woman": m.group("woman") == "La",
                   "house": "senado" if m.group("office").lower().startswith("senador") else "camara",
                   "paras": [text]}
            out.append(cur)
        elif cur is not None and _SAME_VOICE.match(text):
            cur["paras"].append(text)
        else:
            cur = None
    for t in out:
        t["text"] = "\n".join(t.pop("paras"))
    return out


def reports(run, since, until):
    """[(id, date, chamber key, committee, bill, has XML)], newest first."""
    url = SPARQL + "?" + urllib.parse.urlencode(
        {"query": REPORTS.format(since, until), "format": "application/sparql-results+json"})
    reply = run.client.get_json(url, FEED, "informes-{0}-{1}".format(since, until), archive=False, timeout=TIMEOUT)
    out = {}
    for b in ((reply or {}).get("results") or {}).get("bindings") or []:
        who = b["who"]["value"].rsplit("/", 1)[-1]
        n = b["d"]["value"].rsplit("/", 1)[-1]
        com = (b.get("com") or {}).get("value", "").rsplit("/", 1)[-1]
        bill = (b.get("bill") or {}).get("value", "").rsplit("/", 1)[-1]
        out[n] = (n, b["date"]["value"][:10], who, com, bill, "xml" in b)
    return sorted(out.values(), key=lambda r: (r[1], r[0]), reverse=True)


def committee_name(slug):
    """'Comisión de Hacienda del Senado' of 'comision-de-hacienda-del-senado'."""
    words = (slug or "").replace("-", " ").split()
    name = " ".join(w if w in _PARTICLES or w in ("e", "a", "en", "para", "con", "sobre") else w.capitalize()
                    for w in words)
    return re.sub(r"^Comision\b", "Comisión", name) or "Comisión"


def committees(run):
    until = run.until or run.today
    since = run.since if run.until else min(run.since, (datetime.date.fromisoformat(run.today)
                                                        - datetime.timedelta(days=WEEKLY_BACK)).isoformat())
    try:
        listed = reports(run, since, until)
    except (FetchError, ValueError) as exc:
        run.gap("the BCN's committee reports from {0} to {1}: {2}".format(since, until, str(exc)[:120]))
        return
    # A report with no Akoma Ntoso file (its plain text answers 500 too, 19 December
    # 2026) is marked once, NO_FILE, and asked again only when the library lists one.
    todo = []
    for r in listed:
        version, status = cs.read_state(run.conn, CC, "bcn-informe/" + r[0])
        if status != "read" or (version == REPORT_READER + NO_FILE and r[5]):
            todo.append(r)
    run.log("  [informes] {0} committee report(s) listed {1} to {2}; {3} to read".format(
        len(listed), since, until, len(todo)))
    if not run.until:
        todo = todo[:REPORT_WEEKLY_MAX]
    roll = Roll(run.conn)
    for i, (n, date, who, com, bill, has_xml) in enumerate(todo):
        if run.out_of_time("committee reports", len(todo) - i):
            return
        doc_id = "bcn-informe/" + n
        if not has_xml:
            run.read(doc_id, "committees", date, REPORT_READER + NO_FILE, 0, 0, 0, "read")
            run.conn.commit()
            continue
        try:
            raw = run.client.get_bytes(DOC.format(n) + ".xml", FEED, "informe-" + n, archive=False, timeout=TIMEOUT)
            said = report_turns(raw)
        except (FetchError, ET.ParseError) as exc:
            run.gap("committee report {0} of {1}: {2}: {3}".format(n, date, type(exc).__name__, str(exc)[:120]))
            continue
        debate = "{0}, informe{1}".format(committee_name(com), ", boletín " + bill if bill else "")
        about = cs.classify_title(run.taxes, debate)
        matched = chars = named = 0
        for j, t in enumerate(said, 1):
            chars += len(t["text"])
            house = t["house"]
            # 'Macaya' / 'Sebastián Cristoffanini': the given names first, where printed
            words, people, hit = t["name"].split(), roll.near(house, date), None
            for k in range(len(words)):
                hit = resolve(" ".join(words[k:]), " ".join(words[:k]), people, t["woman"])
                if hit:
                    break
            named += hit is not None
            m = cs.classify_speech(run.taxes, t["text"], about)
            if not m:
                continue
            matched += 1
            run.speech({"speech_id": "{0}#{1}".format(doc_id, j), "doc_id": doc_id, "date": date,
                        "chamber": dict(CHAMBERS.values())[house], "debate_id": cs.short_id(doc_id),
                        "debate": debate, "speaker": proper(hit[1]) if hit and "," not in hit[1] else t["name"],
                        "party": roll.party(hit[0], date, hit[3]) if hit else None, "role": "member",
                        "person_id": hit[0] if hit else None, "text": t["text"], "url": DOC.format(n),
                        "title_areas": about.areas}, m)
        run.read(doc_id, "committees", date, REPORT_READER, len(said), matched, chars, "read")
        run.conn.commit()
        run.log("  [informes] {0} {1} {2}: {3} turn(s), {4} joined to the roll, {5} on our ground".format(
            date, n, debate[:60], len(said), named, matched))

if __name__ == "__main__":
    sys.exit(cs.main(CC, {"speeches": speeches, "committees": committees}, doc=__doc__, configure=configure))
