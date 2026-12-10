#!/usr/bin/env python3
"""Peru: what was said in the Congress's plenary, 2006 to July 2017.

    python3 tools/pe_chamber.py --only speeches --since 2011-07-27 --until 2016-07-26
    python3 tools/pe_chamber.py --reclassify

Built 10 December 2026 (Chris: keep filling gaps), on the shared chamber layer
(src/chamber_store.py), as a history reader only: no weekly runs it.

THE SOURCE: the Diario de los Debates, a Lotus Notes database on
www2.congreso.gob.pe. One view lists every sitting of the plenary and the
Comisión Permanente from August 2006 to 19 July 2017 (882), with its date; each sitting's
page IS its transcript (HTML, about 450 KB). Its robots.txt disallows all
(Chris, 7 December 2026: robots.txt may be ignored). Nothing later
is in it, and no other transcript was found: from there on stays a gap.

A contribution opens on 'El señor MULDER BEDOYA (GPCP).—', surnames in
capitals with the group in brackets; a presiding member is 'El señor
PRESIDENTE (Luis Iberico Núñez).—', never stored, nor is the relator. A
paragraph opening on a dash is the record's own note ('—Efectuada la
votación...'), never anyone's words.

WHO SPOKE. Surnames only, so a speaker is joined to pe_members (the Congress
sitting that day, tools/pe_congress_roster.py) when exactly one member bears
them; otherwise the record's own label is kept and no member is guessed.

The record heads no debates, so the debate is the sitting, and a speech is
classified on its own words only. Transcripts are not archived (as the
Dominican Debates are not).

Exit codes as every chamber collector: 0, 3 (stored with gaps), 1.
"""

from __future__ import annotations

import html
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import chamber_store as cs  # noqa: E402
from src import pe_store  # noqa: E402
from src.http import FetchError  # noqa: E402

import pe_congress_roster as roster  # noqa: E402
from pe_rollcalls import fold  # noqa: E402

CC = "pe"
FEED = "pe-chamber"
CHAMBER = "Congreso de la República"
HOST = "www2.congreso.gob.pe"
LIST_URL = ("https://www2.congreso.gob.pe/Sicr/DiarioDebates/Publicad.nsf/sesionespleno"
            "?OpenView&Start=1&Count=1000&ExpandView")
READER = "pe-1"
TIMEOUT = 180
THROTTLE_S = 2.0
ROSTERS = (2021, 2020, 2016, 2011, 2006)


def configure(client):
    if hasattr(client, "set_host_throttle"):
        client.set_host_throttle(HOST, THROTTLE_S)


def decode(raw):
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("cp1252", "replace")


# --- the list ------------------------------------------------------------------------

_ROW = re.compile(r'href="(/Sicr/DiarioDebates/Publicad\.nsf/[0-9a-f]{32}/([0-9a-f]{32})\?OpenDocument)">'
                  r"(.{0,400}?)</font>.{0,300}?>(\d\d)/(\d\d)/(\d{4})<", re.S | re.I)


def sittings(page):
    """[(date, id, title, url)] from the expanded view, newest first."""
    out, seen = [], set()
    for path, unid, label, mm, dd, yy in _ROW.findall(page or ""):
        if unid.lower() in seen:
            continue
        seen.add(unid.lower())
        title = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", label)).split())
        out.append(("{0}-{1}-{2}".format(yy, mm, dd), unid.lower(), title,
                    "https://" + HOST + path))
    return sorted(out, reverse=True)


# --- the transcript ------------------------------------------------------------------

# 'El señor LEÓN RIVERA (PP).—', 'La señora TAIT VILLACORTA.—'. The surnames
# in capitals keep a mid-speech 'El señor Pérez.' out.
_TURN = re.compile(r"^(?:El|La)\s+(?:señor|señora|señorita)\s+"
                   r"([A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜ,.'’ -]{2,90}?)\s*(?:\(([^)\n]{1,80})\))?\s*[.:]\s*[—–-]+\s*(.*)$", re.S)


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
            label = " ".join(m.group(1).split()).strip(" ,.")
            cur = {"label": label, "bracket": (m.group(2) or "").strip(), "role": role_of(label),
                   "words": [m.group(3).strip()] if m.group(3).strip() else []}
            out.append(cur)
        elif p[:1] in "—–":
            continue                            # the record's note
        elif cur is not None:
            cur["words"].append(p)
    for t in out:
        t["text"] = "\n".join(t.pop("words")).strip()
    return out


def role_of(label):
    l = fold(label).upper()
    if "CONSEJO DE MINISTROS" in l or l.startswith(("MINISTR", "VICEMINISTR", "PREMIER")):
        return "minister"
    if re.match(r"(VICE)?PRESIDENT[EA]\b|RELATOR|SECRETARI|OFICIAL MAYOR", l):
        return "chair"
    return "member"


# --- who spoke -----------------------------------------------------------------------

def rosters(conn):
    return {p: roster.roster_index(conn, p) for p in ROSTERS}


def resolve(label, date, rolls):
    """(member_key, surnames, given names) of the one member sitting that day
    with those surnames, or None."""
    period = roster.period_of(date, ROSTERS)
    want = fold(label).upper().replace(",", " ").split()
    if len(want) < 2 or period is None:
        return None
    hits = [m for m in rolls.get(period) or []
            if fold("{0}".format(m[1] or "")).upper().split() == want]
    return hits[0] if len(hits) == 1 else None


def person(hit):
    given = " ".join(w.capitalize() if w.isupper() else w for w in (hit[2] or "").split())
    sur = " ".join(w.capitalize() if w.isupper() else w for w in (hit[1] or "").split())
    return "{0} {1}".format(given, sur).strip()


# --- the run -------------------------------------------------------------------------

def due(conn, doc_id):
    version, status = cs.read_state(conn, CC, doc_id)
    return status != "read" or version != READER


def speeches(run):
    pe_store.ensure_schema(run.conn)
    try:
        page = decode(run.client.get_bytes(LIST_URL, FEED, "sesionespleno", timeout=TIMEOUT))
    except FetchError as exc:
        run.gap("the Diario de los Debates' list is unreadable: {0}".format(str(exc)[:120]))
        return
    listed = sittings(page)
    if not listed:
        run.gap("the Diario de los Debates lists no sitting")
        return
    todo = [s for s in listed if s[0] >= run.since and (not run.until or s[0] <= run.until)]
    run.log("  [diario] {0} sitting(s) listed, {1} in the window".format(len(listed), len(todo)))
    rolls = rosters(run.conn)
    done = 0
    for date, unid, title, url in todo:
        doc_id = "diario/" + unid
        if not due(run.conn, doc_id):
            if not run.dry_run:
                cs.seen(run.conn, CC, doc_id, run.today)
                run.conn.commit()
            continue
        if run.out_of_time("transcripts", done):
            return
        try:
            raw = run.client.get_bytes(url, FEED, "diario-" + unid, timeout=TIMEOUT, archive=False)
        except FetchError as exc:
            run.gap("the sitting of {0} ({1}) is unreadable: {2}".format(date, title, str(exc)[:100]))
            continue
        done += 1
        process(run, doc_id, date, title, url, turns(decode(raw)), rolls)
        run.conn.commit()


def process(run, doc_id, date, title, url, said, rolls):
    spoken = [t for t in said if t["role"] != "chair" and t["text"]]
    if not said:
        run.gap("the sitting of {0} ({1}): its page holds no transcript".format(date, title),
                permanent=True)
    debate = "Pleno, {0}, {1}".format(title, date)
    none = cs.classify_title(run.taxes, "")
    matched, chars = 0, 0
    for n, t in enumerate(said, 1):
        if t["role"] == "chair" or not t["text"]:
            continue
        chars += len(t["text"])
        m = cs.classify_speech(run.taxes, t["text"], none)
        if not m:
            continue
        matched += 1
        hit = resolve(t["label"], date, rolls) if t["role"] == "member" else None
        sid = "{0}#{1}".format(doc_id, n)
        run.speech({"speech_id": sid, "doc_id": doc_id, "date": date, "chamber": CHAMBER,
                    "debate_id": cs.short_id(doc_id), "debate": debate,
                    "speaker": person(hit) if hit else t["label"],
                    "party": (t["bracket"] or None) if t["role"] == "member" else None,
                    "role": t["role"], "person_id": hit[0] if hit else None,
                    "text": t["text"], "url": url, "title_areas": none.areas}, m)
    # A page with no transcript is read: it will not gain one.
    run.read(doc_id, "speeches", date, READER, len(spoken), matched, chars, "read")
    run.log("  [diario] {0} {1}: {2} contribution(s), {3} on our ground".format(
        date, title, len(spoken), matched))


if __name__ == "__main__":
    sys.exit(cs.main(CC, {"speeches": speeches}, doc=__doc__, configure=configure))
