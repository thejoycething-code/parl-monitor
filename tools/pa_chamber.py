#!/usr/bin/env python3
"""Panama: what was said in the Asamblea's plenary and its committees, from the
actas on Legispan.

    python3 tools/pa_chamber.py --only speeches                                  # the weekly step
    python3 tools/pa_chamber.py --only speeches --since 2019-07-01 --until 2024-06-30
    python3 tools/pa_chamber.py --reclassify

Built 13 December 2026 (Chris: "keep going in every thread closing gaps"), on
the shared chamber layer (src/chamber_store.py).

THE SOURCE: the search tools/pa_tallies.py reads the vote counts from
(legispan.asamblea.gob.pa, the page's own /api/search/record). Each record is
one acta with its whole text in `content`: 7,148 of the plenary and some 6,300
of the committees on 13 December 2026, newest first, the newest about seven
weeks old. The text starts about 2000; older actas are scans with none. Records
come 20 a page, 2 to 4 MB; a window's first page is found by halving (a dozen
one-record requests). Not archived: the acta is the record, its id and PDF
address the provenance.

A contribution opens on a line of its own, a dash and the speaker in capitals,
and runs to the next:
    —H.D. MANOLO RUIZ CASTILLO
    —H.D. JHONATHAN VEGA, COMISIONADO
    —S.E. FELIPE CHAPMAN, MINISTRO DE ECONOMÍA Y FINANZAS
    —TITO RODRÍGUEZ MENA, PRESIDENTE
Whoever is in the chair and the secretaries are never stored. The actas of
2010 drop letters and spaces here and there (OCR), and a name is kept as read.

THE DEBATE is the sitting: an acta heads no debates, so a speech is classified
on its own words only.

WHO SPOKE. Deputies are joined to the roster (pa_members, the 2024-2029
Asamblea) from 1 July 2024 on, when one member alone bears every word of the
printed name. Before that the acta's name stands; the party is the one the
Tribunal Electoral proclaimed that deputy for (config/pa_former_deputies.yaml,
2009 on), when one deputy alone fits.

Exit codes as every chamber collector: 0, 3 (stored with gaps), 1.
"""

from __future__ import annotations

import datetime
import difflib
import functools
import itertools
import os
import re
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import yaml  # noqa: E402

from src import chamber_store as cs  # noqa: E402
from src import sweep  # noqa: E402  (daily sweeps, 16 December 2026)
from src.http import FetchError  # noqa: E402

import pa_tallies as legispan  # noqa: E402

CC = "pa"
FEED = "pa-chamber"
READER = "pa-1"
HOST = "legispan.asamblea.gob.pa"
THROTTLE_S = 2.0
LIMIT = legispan.LIMIT
TERM_FROM = "2024-07-01"       # the roster's term
OVERLAP_DAYS = 45              # a weekly run looks this far under the newest acta it holds
MAX_PAGES = 8                  # ... and reads at most this many pages of each kind


def configure(client):
    if hasattr(client, "set_host_throttle"):
        client.set_host_throttle(HOST, THROTTLE_S)


def fold(text):
    norm = unicodedata.normalize("NFKD", text or "")
    return "".join(c for c in norm if not unicodedata.combining(c)).lower()


# --- the acta's text ---------------------------------------------------------------------

_HEAD = re.compile(r"^\s*[-—–]{1,2}\s*(?P<who>[^\W\d_][^\n]{3,130}?)\s*$")
_FURNITURE = re.compile(r"^(?:\d{1,4}|Acta\s+de\s+la\s+sesi[oó]n\b.{0,40}|Correspondiente\s+al?\s+\d.{0,40}|"
                        r"(?:\d+\s+)?Acta\s+\d+\s+de\s+la\s+Comisi[oó]n\b.{0,120})$", re.I)
# Misspelt now and then ('PRESDIENTE', 'SUBSECRTARIO'); the 2010 text runs a
# name and its office together ('DANACASTAÑEDAPRESIDENTA').
_CHAIR = re.compile(r"\W*(?:(?:vice\s*)?pres\w{0,3}d\w{0,3}ent[ea]|(?:sub\s*)?secr\w*tari[oa]\w*|relatora?)\b", re.I)
_CHAIR_RUN_ON = re.compile(r"(?:president[ea]|secretari[oa](?:general)?)(?:encargad[oa])?$", re.I)
_CHAIR_AFTER = re.compile(r"\.\S*\s+(?:president[ea]|(?:sub)?secretari[oa]\s+general)\b", re.I)
_CHAIRS = tuple(a + b for a in ("presidente", "presidenta", "secretario", "secretariogeneral", "subsecretario",
                                "subsecretariogeneral") for b in ("", "encargado", "encargada")) + ("todos",)
_TITLE = re.compile(r"^(?:(?:H\s*\.\s*D\s|(?:H\s*\.?\s*D|H[OE]|S\s*\.?\s*E|L[I1l]?C(?:D?[AO])?|L1CDO|LICD[AO]|DRA?|ING|MGTE?RA?|MAG|PROF|ARQ|"
                    r"SR(?:A|TA)?)\s*\.+)\s*|H\.?D\.?\s+)", re.I)
_PARTICLES = {"de", "del", "la", "las", "los", "y", "e", "da", "di"}


def capitals(text):
    letters = [c for c in text if c.isalpha()]
    return len(letters) >= 5 and sum(c.isupper() for c in letters) >= 0.8 * len(letters)


def heading(line):
    """The speaker's line without its dash, or None: mostly capitals, so a
    dash that opens a list or an aside is not one."""
    m = _HEAD.match(line)
    if not m:
        return None
    who = " ".join(m.group("who").split())
    return who if capitals(who) else None


def proper(name):
    """'MANOLO RUIZ DE LEÓN' as 'Manolo Ruiz de León'."""
    out = []
    for i, w in enumerate(name.split()):
        low = w.lower()
        out.append(low if i and low in _PARTICLES else "-".join(p[:1].upper() + p[1:] for p in low.split("-")))
    return " ".join(out)


def is_chair(bare):
    """A heading with no name in it, or with the Presidency's or a secretary's
    office run into the name, the OCR's misreadings included ('SECRET ARIO')."""
    if _CHAIR.match(bare) or _CHAIR_AFTER.search(bare) or (" " not in bare and _CHAIR_RUN_ON.search(bare)):
        return True
    letters = re.sub(r"[^a-z]", "", fold(bare))
    return any(difflib.SequenceMatcher(None, letters, c).ratio() >= 0.88 for c in _CHAIRS)


def speaker(who):
    """(name, office, role) of a heading: 'member' (H.D., honorable diputado),
    'minister' (S.E., or a minister's office), 'guest', or 'chair' for the
    Presidency, the secretaries and the relator."""
    name, _, office = who.partition(",")
    name, office = name.strip(), office.strip()
    title = _TITLE.match(name)
    deputy = bool(title) and re.match(r"H\s*\.?\s*[DOE]", title.group(0), re.I) is not None
    bare = _TITLE.sub("", name).strip(" .")
    if is_chair(bare) or (_CHAIR.match(office) and (deputy or not title or re.match(r"\W*(?:sub\s*)?(?:secre|relator)", office, re.I))):
        return None, None, "chair"
    if re.search(r"\b(?:vice)?ministr[oa]\b", office or bare, re.I):
        role = "minister"
    elif deputy:
        role, office = "member", ""
    else:
        role = "guest"
    return proper(bare), office.lower(), role


def prose(lines):
    paras, cur = [], ""
    for line in lines:
        line = " ".join(line.split())
        if not line:
            if cur and cur[-1] in ".?!:;”\"»":
                paras.append(cur)
                cur = ""
        elif not _FURNITURE.match(line):
            cur = (cur + " " + line).strip()
    if cur:
        paras.append(cur)
    return "\n".join(paras)


def contributions(content):
    """[{'name', 'office', 'role', 'text'}] in the acta's order, the chair's
    and the secretaries' included (role 'chair', no name)."""
    out, cur, body = [], None, []
    for line in (content or "").replace("\x0c", "\n").split("\n"):
        who = heading(line)
        if who is None:
            # An office too long for its line runs on, still in capitals.
            if cur is not None and not body and cur["office"] and capitals(line):
                cur["office"] += " " + " ".join(line.split()).lower()
                continue
            body.append(line)
            continue
        if cur is not None:
            cur["text"] = prose(body)
        name, office, role = speaker(who)
        cur, body = {"name": name, "office": office, "role": role, "text": ""}, []
        out.append(cur)
    if cur is not None:
        cur["text"] = prose(body)
    return out


# --- who spoke ---------------------------------------------------------------------------

def words(name):
    """A double letter is one: the roster's 'ISSAC' is the acta's 'Isaac'.
    An initial says nothing ('LENIN A ULATE')."""
    return frozenset(re.sub(r"(.)\1", r"\1", w) for w in re.findall(r"[a-z]+", fold(name)) if w not in _PARTICLES and len(w) > 1)


def roll(conn):
    try:
        return [(r[0], r[1], words(r[2])) for r in conn.execute("SELECT member_id, party, name FROM pa_members")]
    except Exception:                                   # noqa: BLE001 - no roster yet
        return []


def resolve(name, date, members):
    """The one deputy whose roster name has every word of the acta's, or who
    stands in the roster with fewer ('LUIS EDUARDO CAMACHO' for the acta's 'Luis
    Eduardo Camacho Castro', 15 December 2026). A short roster name is checked
    against the fuller one the deputy was proclaimed under before: 'Benicio Enisio
    Robinson González' is not the deputy Benicio Enacio Robinson Grajales."""
    said = words(name)
    if (date or "") < TERM_FROM or len(said) < 2:
        return None
    hits = [m for m in members if said <= m[2]]
    if not hits:
        full = [f[2] for f in former_deputies()]
        hits = [m for m in members if len(m[2]) >= 2 and m[2] <= said
                and all(said <= f or f <= said for f in full if m[2] < f)]
    return hits[0] if len(hits) == 1 else None


FORMER = os.path.join(ROOT, "config", "pa_former_deputies.yaml")


@functools.lru_cache(maxsize=1)
def former_deputies():
    """[(first day, last day, words, party)] of 2009 to 2024."""
    with open(FORMER, encoding="utf-8") as fh:
        terms = yaml.safe_load(fh)
    return [(term + "-07-01", "{0}-06-30".format(int(term) + 5), words(name), party)
            for term, parties in terms.items() for party, names in parties.items() for name in names]


def former_party(name, date, former):
    """The party of the one deputy of that term whose name fits: one of the two
    has every word of the other, two at least."""
    said = words(name)
    fits = {(known, party) for start, end, known, party in former
            if start <= (date or "") <= end and min(len(said), len(known)) >= 2 and (said <= known or known <= said)}
    if fits:
        return fits.pop()[1] if len(fits) == 1 else None
    return misread(name, date)


def _run(name):
    return re.sub(r"[^a-z]", "", fold(name))


@functools.lru_cache(maxsize=1)
def _printed():
    """[(first day, last day, the letters of a name run together, whose, party)]:
    every two words or more of each deputy's name, in their order."""
    with open(FORMER, encoding="utf-8") as fh:
        terms = yaml.safe_load(fh)
    out = []
    for term, parties in terms.items():
        for party, names in parties.items():
            for name in names:
                sur, comma, given = name.partition(",")
                w = [x for x in re.findall(r"[a-z]+", fold(given + " " + sur if comma else name)) if len(x) > 1]
                for n in range(2, len(w) + 1):
                    for some in itertools.combinations(w, n):
                        if sum(x not in _PARTICLES for x in some) > 1:
                            out.append((term + "-07-01", "{0}-06-30".format(int(term) + 5), "".join(some), name, party))
    return out


@functools.lru_cache(maxsize=None)
def misread(name, date):
    """The party of the one deputy a scan's slip can be ('Rogello Paredes',
    'Leandroávila'): two letters out at most in a name of twelve or more, one in
    a shorter one, and nobody else of that term as near."""
    said = _run(name)
    if len(said) < 9:
        return None
    near = {}
    for start, end, known, whose, party in _printed():
        if start <= (date or "") <= end and abs(len(known) - len(said)) <= 2:
            same = sum(b.size for b in difflib.SequenceMatcher(None, said, known, autojunk=False).get_matching_blocks())
            out = max(len(said), len(known)) - same
            if out <= (2 if len(said) >= 12 else 1):
                near[whose] = (min(out, near.get(whose, (9,))[0]), party)
    best = min((v[0] for v in near.values()), default=None)
    parties = {v[1] for v in near.values() if v[0] == best}
    return parties.pop() if len(parties) == 1 and len(near) == 1 else None


def substitutes(conn):
    """[(first day, last day, words, party)] of this term's substitutes, each
    under the party of the deputy they were elected with (pa_members.substitutes)."""
    try:
        rows = conn.execute("SELECT substitutes, party FROM pa_members WHERE substitutes IS NOT NULL AND party IS NOT NULL")
    except Exception:                                   # noqa: BLE001 - no roster yet
        return []
    return [(TERM_FROM, "9999", words(name), party) for name, party in rows.fetchall()] + [
        f for f in former_deputies() if f[0] >= TERM_FROM]


def respell(name, people):
    """A name of this term with each slip put right: a word of five letters or
    more that nobody on the roster has becomes the only one there like it
    ('Isaac Mosauera', 'Benisio'). Who it is, the usual rules then say."""
    known = {w for who in people for w in who[2]}
    out = []
    for w in (name or "").split():
        like = [] if len(w) < 5 or words(w) <= known else [
            k for k in known if len(k) > 4 and difflib.SequenceMatcher(None, fold(w), k, autojunk=False).ratio() >= 0.8]
        out.append(like[0] if len(like) == 1 else w)
    return " ".join(out)


def fill_parties(conn, former):
    """The party on stored speeches that have none: of 2009 to 2024 from the
    proclaimed lists, since then from the roster, with the deputy."""
    n, members, subs = 0, roll(conn), substitutes(conn)
    for speech_id, speaker, date in conn.execute(
            "SELECT speech_id, speaker, date FROM pa_speeches WHERE party IS NULL AND role='member' AND date >= ?",
            (TERM_FROM,)).fetchall():
        hit = resolve(speaker, date, members)
        if not hit and not former_party(speaker, date, subs):
            speaker = respell(speaker, members + subs)
            # A deputy and a substitute both fit: the party only, never a person.
            hit = None if former_party(speaker, date, subs) else resolve(speaker, date, members)
        if not hit:
            party = former_party(speaker, date, subs)
            if party:
                n += conn.execute("UPDATE pa_speeches SET party=? WHERE speech_id=?", (party, speech_id)).rowcount
        if hit:
            n += conn.execute("UPDATE pa_speeches SET person_id=?, party=? WHERE speech_id=?",
                              (str(hit[0]), hit[1], speech_id)).rowcount
    for speech_id, speaker, date in conn.execute(
            "SELECT speech_id, speaker, date FROM pa_speeches WHERE party IS NULL AND role='member' AND date < ?",
            (TERM_FROM,)).fetchall():
        party = former_party(speaker, date, former)
        if party:
            n += conn.execute("UPDATE pa_speeches SET party=? WHERE speech_id=?", (party, speech_id)).rowcount
    return n


# --- the run -----------------------------------------------------------------------------

def page_of(run, kind, page, limit=LIMIT):
    reply = run.client.get_json(legispan.API.format(page, limit, kind), FEED,
                                "{0}-{1}-p{2}".format(kind.lower(), limit, page),
                                archive=False, timeout=legispan.TIMEOUT)
    return legispan.records(reply, kind), (reply or {}).get("count") or 0


def first_page(run, kind, until):
    """The page (of LIMIT) that holds the newest acta dated `until` or before."""
    if not until:
        return 1
    one, count = page_of(run, kind, 1, limit=1)
    low, high = 1, max(1, count)                       # the list runs newest first
    while low < high:
        mid = (low + high) // 2
        one, _ = page_of(run, kind, mid, limit=1)
        if one and one[0][2] and one[0][2] > until:
            low = mid + 1
        else:
            high = mid
    return max(1, (low - 1) // LIMIT + 1)


def speeches(run):
    members, former = roll(run.conn), former_deputies()
    if not run.dry_run:
        run.log("  [legispan] {0} stored speech(es) given their deputy's party".format(fill_parties(run.conn, former)))
        run.conn.commit()
    run.former = former + substitutes(run.conn)
    for kind in legispan.KINDS:
        read_kind(run, kind, members)


def read_kind(run, kind, members):
    label = "pleno" if kind == "PLENARY" else "comisiones"
    stop = run.since
    if not run.until:
        newest = run.conn.execute("SELECT MAX(date) FROM pa_record_reads WHERE feed=?", (label,)).fetchone()[0]
        if newest:
            stop = (datetime.date.fromisoformat(newest)
                    - datetime.timedelta(days=sweep.days(OVERLAP_DAYS, run.conn))).isoformat()
    try:
        page = first_page(run, kind, run.until)
        first, blank = page, 0
        while True:
            if run.out_of_time("pages of actas", page - first):
                break
            if not run.until and page >= first + MAX_PAGES:
                run.log("  [legispan] {0}: {1} pages read, the most one run reads".format(label, MAX_PAGES))
                break
            actas, _count = page_of(run, kind, page)
            if not actas:
                break
            for rec in actas:
                date = rec[2] or ""
                if date < stop or (run.until and date > run.until):
                    continue
                blank += process(run, rec, label, members)
            run.conn.commit()
            if min(r[2] or "" for r in actas) < stop:
                break
            page += 1
        if blank:
            run.log("  [legispan] {0}: {1} acta(s) on the site with no text yet, or none at all".format(label, blank))
    except (FetchError, ValueError) as exc:
        run.gap("Legispan {0}: {1}".format(label, str(exc)[:120]))


def process(run, rec, label, members):
    """1 when the record has no text to read, else 0."""
    acta_id, title, date, pdf, content, body = rec
    doc_id = "legispan/" + acta_id
    version, status = cs.read_state(run.conn, CC, doc_id)
    if status == "read" and version == READER:
        return 0
    if len(content) < 1000:                            # '... no hubo sesión': a page of 250 letters
        return 1
    said = contributions(content)
    place = "Pleno" if body is None else "Comisión de " + proper(re.sub(r"^DE\s+", "", body, flags=re.I))
    none = cs.classify_title(run.taxes, "")
    matched = chars = named = 0
    for n, t in enumerate(said, 1):
        if t["role"] == "chair" or not t["text"]:
            continue
        chars += len(t["text"])
        hit = resolve(t["name"], date, members) if t["role"] == "member" else None
        if not hit and t["role"] == "member":
            party = former_party(t["name"], date, getattr(run, "former", ()))
            hit = (None, party) if party else None
        named += hit is not None
        m = cs.classify_speech(run.taxes, t["text"], none)
        if not m:
            continue
        matched += 1
        run.speech({"speech_id": "{0}#{1}".format(doc_id, n), "doc_id": doc_id, "date": date,
                    "chamber": "Asamblea Nacional", "debate_id": cs.short_id(doc_id, place),
                    "debate": place, "speaker": "{0}, {1}".format(t["name"], t["office"]) if t["office"] else t["name"],
                    "party": hit[1] if hit else None, "role": t["role"],
                    "person_id": str(hit[0]) if hit and hit[0] is not None else None, "text": t["text"], "url": pdf,
                    "title_areas": none.areas}, m)
    run.read(doc_id, label, date, READER, len(said), matched, chars, "read")
    run.log("  [legispan] {0} {1}: {2} contribution(s), {3} by a deputy on the roster, {4} on our ground".format(
        title, date, len(said), named, matched))
    if not said:
        run.gap("{0}: {1} characters and no speaker heading".format(title, len(content)), permanent=True)
    return 0


if __name__ == "__main__":
    sys.exit(cs.main(CC, {"speeches": speeches}, doc=__doc__, configure=configure))
