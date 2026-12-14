#!/usr/bin/env python3
"""Italy: what was said and asked in the Camera dei deputati.

    python3 tools/it_chamber.py                      # the last three weeks
    python3 tools/it_chamber.py --since 2026-09-01
    python3 tools/it_chamber.py --dry-run
    python3 tools/it_chamber.py --reclassify

Parity package 11 and 10 (21 October 2026, branch speeches-questions), on the
shared chamber layer (src/chamber_store.py). The Senate is not read: its site
answers us 403 (docs/italy-scope.md), and its own SPARQL endpoint carries no
debate text.

SPEECHES: the Camera's resoconto stenografico, one page per sitting.

  * WHICH SITTINGS. dati.camera.it/sparql (the Camera's documented open-data
    endpoint, robots_guard.DOCUMENTED_APIS) has every recorded vote with its
    sitting (ocd:votazione ocd:rif_seduta seduta.rdf/s19_727, dc:date). Its
    own debate index (ocd:discussione, ocd:intervento) stopped at 17 June
    2026 when measured on 21 October 2026, four months behind, so it is not
    used for the text. The votes are current (14 October 2026 on the 21st):
    they give the sitting numbers in the window, and the run then walks the
    numbers from the lowest of them upward, through the sittings without a
    vote (a Friday of question time, a Monday general discussion), and on
    past the newest until the Camera answers an empty page twice in a row.
    The query is scoped to the legislature, and when it fails the sitting
    numbers come from the store's Camera votes (it_divisions, read by
    tools/it_rollcalls.py earlier in the weekly): 25 October 2026, Chris,
    "fix the 13 readers that stored nothing" (the unscoped query failed
    four times on the Mini on 24 October, and no speech was stored).
  * THE TEXT. www.camera.it/leg19/410?idSeduta=<NNNN>&tipo=stenografico
    (robots.txt: "User-agent: *" and nothing disallowed; dati.camera.it's
    intervento records point at the same document through
    documenti.camera.it, which redirects here). One page per sitting, 0.1 to
    1 MB, published the evening of the sitting: on Wednesday 21 October 2026
    the record of Tuesday the 20th (sitting 729, 276 contributions) was up.
    A number not yet used answers 200 with an empty page (no contribution),
    which is how the walk knows it has passed the newest.
  * THE SHAPE, measured on sitting 727 (14 October 2026): each agenda item
    is a <p class="titolo"> ("Seguito della discussione del disegno di legge:
    ..."); each contribution opens with <p class="intervento" id="sed0727.
    stenografico.tit00030.int00040">, whose first link is the speaker
    ("MARCO FURFARO (PD-IDP)", "ADOLFO URSO, Ministro delle Imprese e del made
    in Italy", "PRESIDENTE") with the Camera's own person id (idPersona) in
    its href; the paragraphs that follow (<p class="interventoVirtuale">) are
    the same turn until the next contribution or item. The House's reactions
    are printed in brackets in italics ("(Applausi dei deputati del gruppo
    ...)", "(Commenti)") and are cut before matching: they are not the
    speaker's words. The chair ("PRESIDENTE") is never stored.
  * A SPEECH is one contribution, keyed '<sitting>#<the paragraph's id>', so
    a member who speaks twice in a debate is two speeches. A sitting read in
    the last REREAD_DAYS is read again (the stenografico is revised in its
    first days), and rows it no longer matches are dropped
    (chamber_store.forget_speeches).

QUESTIONS: the sindacato ispettivo, from the same SPARQL endpoint.

  * ocd:aic of the Camera (an act whose IRI ends '_S' is the Senate's,
    published in the same dataset with the same numbers: not read here) of
    the types in KINDS (interrogazioni a risposta scritta, orale
    and in commissione, interpellanze and interpellanze urgenti) presented
    since --since: number (dc:identifier '4/09012'), date, the first
    signatory with group as the record prints it (dc:creator "BENZONI
    FABRIZIO (AZIONE-...)"), the co-signatories (counted), the ministries
    asked (ocd:destinatario, an organoGoverno with its rdfs:label), and the
    full text (dc:description, "Atto Camera Interrogazione a risposta
    scritta 4-09012 presentato da ... — Al Ministro della giustizia. — Per
    sapere ..."). Measured 21 October 2026: 1,020 written, 245 oral, 209 in
    committee and 57 interpellations since 1 September 2026.
  * The record has no subject line: a question's TITLE here is its kind and
    number followed by the opening of its own words (after the heading and
    the addressee); the row keeps the first QUESTION_WORDS characters of
    those words (the store's cap), and the question is classified on the
    title and that opening, as --reclassify reads it again.
  * ANSWERED: an ocd:risposta on the act, with ocd:endDate as the date (the
    written answer's publication in the Allegato B). The answer's text is
    src/pq_answers_it.py's business (the act's page on documenti.camera.it).

Exit codes as every chamber collector: 0, 3 (stored with gaps), 1.
"""

from __future__ import annotations

import datetime
import html as htmlmod
import json
import os
import re
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import chamber_store as cs  # noqa: E402
from src.http import FetchError  # noqa: E402

CC = "it"
FEED = "it-chamber"
LEG = 19
SPARQL = "https://dati.camera.it/sparql"
STENO = "https://www.camera.it/leg{0}/410?idSeduta={1:04d}&tipo=stenografico"
# The 16th's pages answer 404 there (14 December 2026); its records are on documenti.camera.it
# in the same layout (sed0100.stenografico.tit00010.int00010).
STENO_OLD = {16: "https://documenti.camera.it/leg16/resoconti/assemblea/html/sed{1:04d}/stenografico.htm"}


def steno_url(leg, n):
    return STENO_OLD.get(leg, STENO).format(leg, n)
ACT = ("https://documenti.camera.it/apps/commonServices/getDocumento.ashx?sezione=lavori"
       "&tipoDoc=sicross&idlegislatura={0}&ramo=camera&stile=6&idDocumento={1}")
TIMEOUT = 120
# camera.it answers "format json not implemented yet" (31 bytes) to the
# client's default Accept, which puts JSON first (src/http.get_text, as the
# Italian agenda found): the pages are asked for as HTML.
ACCEPT = {"Accept": "text/html,application/xhtml+xml"}
REREAD_DAYS = 7           # a sitting this recent is read again (the record is revised)
EMPTY_STOP = 2            # consecutive empty pages past the newest sitting end the walk
MAX_WALK = 60             # sittings read in one run, at most (a first run from September)
# A history period (--until) is bounded by its time budget instead (14 December 2026): with
# the weekly's 60, each legislature's period read its first 60 sittings (all of 2013, all of
# 2018), exited 0 and was marked done, leaving 2014-17 and 2019-25 unread. Hitting this cap
# now leaves the period partial, so the drain comes back for the rest.
MAX_WALK_HISTORY = 5000
LOOKBACK_DAYS = 21        # an empty store's walk starts from the newest voted sitting this far back
QUESTION_WORDS = cs.QUESTION_TEXT_CAP   # the opening of a question kept and classified
KINDS = {
    "INTERROGAZIONE A RISPOSTA SCRITTA": "written",
    "INTERROGAZIONE A RISPOSTA ORALE": "oral",
    "INTERROGAZIONE A RISPOSTA IN COMMISSIONE": "oral",
    "INTERROGAZIONE A RISPOSTA IMMEDIATA": "oral",
    "INTERPELLANZA": "interpellation",
    "INTERPELLANZA URGENTE": "interpellation",
}
PREFIXES = ("PREFIX ocd: <http://dati.camera.it/ocd/>\n"
            "PREFIX dc: <http://purl.org/dc/elements/1.1/>\n"
            "PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>\n")
MONTHS = {m: i for i, m in enumerate(
    ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto",
     "settembre", "ottobre", "novembre", "dicembre"), 1)}


def sparql(run, query, slug):
    """Rows of a SELECT as {var: value}. The Camera's web firewall refuses a
    query holding both '&&' and '<' (tools/it_rollcalls.py): none here does."""
    url = SPARQL + "?" + urllib.parse.urlencode(
        {"query": PREFIXES + query, "format": "application/sparql-results+json"})
    raw = run.client.get_bytes(url, FEED, slug, timeout=TIMEOUT)
    data = json.loads(raw.decode("utf-8"), strict=False)
    return [{k: v.get("value") for k, v in b.items()}
            for b in (data.get("results") or {}).get("bindings") or []]


def ymd(value):
    """'20261014' -> '2026-10-14'; None otherwise."""
    m = re.match(r"^(\d{4})(\d{2})(\d{2})", value or "")
    return "{0}-{1}-{2}".format(*m.groups()) if m else None


def compact(iso):
    return iso.replace("-", "")


# --- speeches --------------------------------------------------------------------------

def q_sittings(since, leg=LEG):
    """The sittings of legislature `leg` with a recorded vote on or after
    `since`. Scoped to the legislature (25 October 2026, Chris: "fix the 13
    readers that stored nothing"): unscoped, the query scanned every vote of
    every legislature and failed four times on the Mini in the IT weekly of
    24 October (no sitting, no speech), while the scoped vote list of
    tools/it_rollcalls.py answered in the same run; scoped, it answers in
    under a second (measured 25 October 2026: sittings 702 to 731)."""
    return ("SELECT DISTINCT ?s ?date WHERE {{ ?v a ocd:votazione ; "
            "ocd:rif_leg <http://dati.camera.it/ocd/legislatura.rdf/repubblica_{1}> ; "
            "dc:date ?date ; ocd:rif_seduta ?s . FILTER(?date >= \"{0}\") }}").format(
                compact(since), int(leg))


def _in_window(rows, since):
    """The rows dated on or after `since`: the endpoint's string FILTER lets
    some earlier votes through (sittings 702 to 705, 3 to 6 August, for a
    window from 1 September, measured 25 October 2026). A row with no
    readable date is kept."""
    return [r for r in rows if not ymd(r.get("date")) or ymd(r.get("date")) >= since]


def store_sittings(conn, since, leg=LEG):
    """The Camera sitting numbers with a vote on or after `since` in
    it_divisions, which tools/it_rollcalls.py fills earlier in the same
    weekly (25 October 2026, Chris: "fix the 13 readers that stored
    nothing"): the walk's start when dati.camera.it does not answer the
    sittings query. [] without the table (a scratch store)."""
    if conn is None:
        return []
    try:
        return sorted({int(n) for (n,) in conn.execute(
            "SELECT DISTINCT sitting FROM it_divisions WHERE chamber = 'camera' "
            "AND legislature = ? AND date >= ? AND sitting IS NOT NULL", (int(leg), since))})
    except Exception:                               # noqa: BLE001 - a store without the table
        return []


def _cause(exc):
    """A FetchError's cause ('HTTP Error 504: Gateway Time-out'), not its
    URL: the SPARQL URL alone filled the hundred characters a gap keeps, so
    the gap of 24 October 2026 never said why the query failed."""
    return str(getattr(exc, "cause", None) or exc)[:200]


def sitting_number(iri, leg=LEG):
    m = re.search(r"/s{0}_(\d+)$".format(leg), iri or "")
    return int(m.group(1)) if m else None


_P = re.compile(r'(?is)<p class="(titolo|sottotitolo|intervento|interventoVirtuale|avviso)"'
                r'(?: id="([^"]*)")?[^>]*>(.*?)</p>')
_ID_FIRST = re.compile(r'<p id="([^"]*)" class="([^"]*)"')
_PARTY = re.compile(r"^\s*\(\s*([^()]{1,60}?)\s*\)\s*\.?\s*")
_ROLE = re.compile(r"^\s*,\s*(.{1,160}?)\s*\.\s+")
# Question time and interpellations: each question is its own sub-item
# ("(Iniziative per incrementare le risorse del Servizio sanitario ...)"),
# kept as the debate's title so each is its own entry in the edition.
_QUESTION_TIME = re.compile(r"(?i)interrogazion|interpellanz")
_REACTION = re.compile(r"(?is)<em>\s*\(.*?\)\s*</em>|\((?:Applausi|Commenti|Proteste|Interruzion|"
                       r"Si ride|Ilarità|Rumori|Vive proteste|Vivi applausi|Il deputato|La deputata|"
                       r"I deputati|Le deputate|Una voce|Voci)[^()]*(?:\([^()]*\)[^()]*)*\)")
_ANCHOR = re.compile(r'(?is)^\s*<a\s[^>]*?href="([^"]*)"[^>]*>(.*?)</a>')
_DATE = re.compile(r"(?i)\b(?:lunedì|martedì|mercoledì|giovedì|venerdì|sabato|domenica)\s+"
                   r"(\d{1,2})\s+([a-z]+)\s+(20\d\d)")


def plain(fragment):
    return " ".join(htmlmod.unescape(re.sub(r"<[^>]+>", " ", fragment or "")).split())


def page_date(page):
    """The sitting's date from the stenografico's heading ('mercoledì 14 ottobre 2026')."""
    m = _DATE.search(plain((page or "")[:200000]))
    if not m or m.group(2).lower() not in MONTHS:
        return None
    return "{0}-{1:02d}-{2:02d}".format(int(m.group(3)), MONTHS[m.group(2).lower()],
                                        int(m.group(1)))


def split_label(label, rest=""):
    """(name, party, role) from the speaker's link text and the words after
    it: 'MARCO GRIMALDI' + ' (AVS). Grazie...' -> ('MARCO GRIMALDI', 'AVS',
    'member'); 'ALESSANDRA LOCATELLI' + ', Ministra per le Disabilità .
    ...' -> (name, None, 'Ministra per le Disabilità')."""
    name = " ".join((label or "").split()).rstrip(".").strip()
    m = _PARTY.match(rest or "")
    if m:
        return name, m.group(1).strip(), "member"
    if re.match(r"^\s*,\s*Segretari[oa]\b", rest or ""):
        return name, None, "Segretario"
    m = _ROLE.match(rest or "")
    if m:
        return name, None, " ".join(m.group(1).split())
    return name, None, "member"


def strip_head(rest):
    """The words after the speaker's party or role."""
    for rx in (_PARTY, _ROLE):
        m = rx.match(rest or "")
        if m:
            return rest[m.end():]
    return re.sub(r"^[.\s]+", "", rest or "")


def is_chair(label):
    return (label or "").strip().upper().startswith("PRESIDENTE")


# A secretary reading the minutes, a rapporteur's formal line: not a speech
# of their own on the matter, but the record's business. A member's role is
# 'member'; a minister's or under-secretary's is kept.
NOT_SPEECH_ROLES = re.compile(r"(?i)^segretari[oa]\b")


def turns_of(page):
    """[{'pid', 'debate', 'label', 'party', 'role', 'person_id', 'text'}] in the
    sitting's order: one per contribution, its continuation paragraphs
    joined, the House's bracketed reactions cut; the chair's turns kept
    (is_chair on the label) so the caller can leave them out."""
    turns, title, debate, cur = [], None, None, None
    # The 16th's pages put the id before the class (14 December 2026).
    page = _ID_FIRST.sub(r'<p class="\2" id="\1"', page or "")
    for cls, pid, body in _P.findall(page):
        if cls == "titolo":
            title = re.sub(r"\s*\(ore [^)]*\)\s*", " ", plain(body)).strip().rstrip(".").strip() \
                or title
            debate, cur = title, None
            continue
        if cls == "sottotitolo":
            sub = plain(body).strip().strip("()").strip()
            if title and sub and _QUESTION_TIME.search(title):
                debate = "{0}: {1}".format(title, sub)
            cur = None
            continue
        if cls == "avviso":
            cur = None
            continue
        body = _REACTION.sub(" ", body)
        if cls == "intervento":
            a = _ANCHOR.match(body)
            label, person, rest = None, None, plain(body)
            if a:
                label = plain(a.group(2))
                q = urllib.parse.parse_qs(urllib.parse.urlsplit(
                    htmlmod.unescape(a.group(1))).query)
                person = (q.get("idPersona") or [None])[0]
                rest = plain(body[a.end():])
            name, party, role = split_label(label, rest)
            words = strip_head(rest).strip()
            cur = {"pid": pid or "", "debate": debate, "label": label, "name": name,
                   "party": party, "role": role, "person_id": person,
                   "paras": [words] if words else []}
            turns.append(cur)
            continue
        if cur is not None:
            words = plain(body)
            if words:
                cur["paras"].append(words)
    for t in turns:
        t["text"] = "\n".join(p for p in t.pop("paras") if p)
    return turns


def walk_start(run, known, leg=LEG):
    """(the sitting number to start from, the numbers with a vote in the
    window): the lowest sitting with a vote in the window, else the newest
    already read, else the newest with a vote in the LOOKBACK_DAYS before
    the window; (None, []) when none is known."""
    if getattr(run, "until", None):
        # A history period asks the store's Camera votes first (14 December 2026): dati.camera.it
        # has answered 503 since 6 December and its retries spent a whole run's budget.
        nums = store_sittings(getattr(run, "conn", None), run.since, leg)
        if nums:
            return nums[0], nums
    try:
        rows = _in_window(sparql(run, q_sittings(run.since, leg), "sedute-{0}".format(run.since)),
                          run.since)
    except (FetchError, ValueError) as exc:
        run.gap("dati.camera.it sittings since {0} unreadable: {1}".format(run.since, _cause(exc)))
        rows = []
    nums = sorted({n for n in (sitting_number(r.get("s"), leg) for r in rows) if n})
    if not nums:
        # The store's Camera votes (25 October 2026): the same sitting numbers,
        # read by tools/it_rollcalls.py earlier in the weekly.
        nums = store_sittings(getattr(run, "conn", None), run.since, leg)
    if nums:
        return nums[0], nums
    if known:
        return max(known), []
    # NOTHING KNOWN AND NO VOTE IN THE WINDOW (21 October 2026). The same-day
    # read (src/country_live.py) starts from an empty scratch store with a
    # one-day window, and dati.camera.it lists a sitting's votes days late (on
    # the evening of 21 October its newest was 14 October's, while the
    # stenografici of 19, 20 and 21 October were up). So the walk starts from
    # the newest sitting with a vote in the LOOKBACK_DAYS before the window and
    # steps forward until EMPTY_STOP empty pages; only sittings dated in the
    # window are kept (speeches()).
    since = (datetime.date.fromisoformat(run.since)
             - datetime.timedelta(days=LOOKBACK_DAYS)).isoformat()
    try:
        rows = sparql(run, q_sittings(since, leg), "sedute-{0}".format(since))
    except (FetchError, ValueError) as exc:
        run.gap("dati.camera.it sittings since {0} unreadable: {1}".format(since, _cause(exc)))
        rows = []
    wider = [n for n in (sitting_number(r.get("s"), leg) for r in rows) if n] \
        or store_sittings(getattr(run, "conn", None), since, leg)
    return (max(wider) if wider else None), []


def known_sittings(conn, leg=LEG):
    """{number: (date, status)} of the sittings already read."""
    out = {}
    try:
        for doc_id, date, status in conn.execute(
                "SELECT doc_id, date, status FROM it_record_reads WHERE feed='speeches'"):
            m = re.match(r"^{0}/(\d+)$".format(leg), doc_id or "")
            if m:
                out[int(m.group(1))] = (date, status)
    except Exception:                               # noqa: BLE001 - a store without the table
        pass
    return out


def due(entry, today):
    """A sitting read before is read again while it is under REREAD_DAYS old,
    or when the last read was partial."""
    if entry is None:
        return True
    date, status = entry
    if status != "read":
        return True
    try:
        return (datetime.date.fromisoformat(today) - datetime.date.fromisoformat(date)).days \
            < REREAD_DAYS
    except (TypeError, ValueError):
        return True


def speeches(run):
    # An earlier legislature (--term, the history backfill, 23 October 2026:
    # Chris, "backfill everyone back to 2010"); the current otherwise.
    leg = int(getattr(run, "term", None) or LEG)
    known = known_sittings(run.conn, leg)
    start, voted = walk_start(run, known, leg)
    if not start:
        run.log("  [stenografici] no sitting found since {0}".format(run.since))
        return
    # The newest sitting known to exist; past it, EMPTY_STOP empty pages in a
    # row end the walk.
    top = max(voted + list(known) + [start])
    n, empty, read = start, 0, 0
    cap = MAX_WALK_HISTORY if getattr(run, "until", None) else MAX_WALK
    while not (n > top and empty >= EMPTY_STOP):
        if read >= cap:
            run.log("  [stenografici] {0} sitting(s) read this run; the rest next run".format(read))
            run.stopped = True
            return
        doc_id = "{0}/{1:04d}".format(leg, n)
        entry = known.get(n)
        if not due(entry, run.today):
            if not run.dry_run:
                cs.seen(run.conn, CC, doc_id, run.today)
                # Commit per item: never hold the write lock across a request (24 October 2026: Chris, 'fix the Ecuador lock issue now').
                run.conn.commit()
            n += 1
            continue
        if run.out_of_time("stenografici", read):
            return
        url = steno_url(leg, n)
        try:
            page = run.client.get_text(url, FEED, "stenografico-{0}-{1:04d}".format(leg, n),
                                       timeout=TIMEOUT, headers=ACCEPT)
        except FetchError as exc:
            if not cs.not_found(exc):
                run.gap("stenografico {0} unreadable: {1}".format(doc_id, str(exc)[:100]))
                if not run.dry_run:
                    run.conn.commit()
            empty += n > top
            n += 1
            continue
        turns = turns_of(page)
        if not turns:
            # A number not used yet, or a sitting whose record is not up: the
            # Camera answers an empty page. Asked again next run.
            empty += n > top
            n += 1
            continue
        empty, top = 0, max(top, n)
        read += 1
        date = page_date(page)
        if date and date >= run.since:
            process(run, n, doc_id, date, url, turns)
        n += 1


def process(run, n, doc_id, date, url, turns):
    titles, matched, chars, keep, members = {}, 0, 0, [], 0
    for t in turns:
        if not t["label"] or is_chair(t["label"]) or not t["text"] or \
                NOT_SPEECH_ROLES.match(t["role"] or ""):
            continue
        members += 1
        chars += len(t["text"])
        debate = t["debate"] or "(agenda item not printed)"
        if debate not in titles:
            titles[debate] = cs.classify_title(run.taxes, debate)
        m = cs.classify_speech(run.taxes, t["text"], titles[debate])
        if not m:
            continue
        matched += 1
        sid = "{0}#{1}".format(doc_id, t["pid"].replace("sed{0:04d}.stenografico.".format(n), ""))
        keep.append(sid)
        run.speech({"speech_id": sid, "doc_id": doc_id, "date": date, "chamber": None,
                    "debate_id": cs.short_id(doc_id, debate), "debate": debate,
                    "speaker": t["name"], "party": t["party"], "role": t["role"],
                    "person_id": t["person_id"], "text": t["text"],
                    "url": "{0}#{1}".format(url, t["pid"]) if t["pid"] else url,
                    "title_areas": titles[debate].areas}, m)
    if not run.dry_run:
        cs.forget_speeches(run.conn, CC, doc_id, keep)
    run.read(doc_id, "speeches", date, None, members, matched, chars)
    run.log("  [stenografico] {0} ({1}): {2} contribution(s), {3} on our ground".format(
        doc_id, date, members, matched))


# --- questions -------------------------------------------------------------------------

def q_questions(since, leg=LEG, until=None):
    q = ("SELECT ?a ?id ?type ?date ?creator ?desc ?end ?risp ?destl ?altro WHERE {{ "
            "?a a ocd:aic ; dc:type ?type ; dc:date ?date ; dc:identifier ?id ; "
            "ocd:rif_leg <http://dati.camera.it/ocd/legislatura.rdf/repubblica_{0}> . "
            "FILTER(?date >= \"{1}\") FILTER(!STRENDS(STR(?a), \"_S\")) "
            "OPTIONAL {{ ?a dc:creator ?creator }} OPTIONAL {{ ?a dc:description ?desc }} "
            "OPTIONAL {{ ?a ocd:endDate ?end }} OPTIONAL {{ ?a ocd:risposta ?risp }} "
            "OPTIONAL {{ ?a ocd:destinatario ?dest . ?dest rdfs:label ?destl }} "
            "OPTIONAL {{ ?a ocd:altro_firmatario ?altro }} }}").format(LEG, compact(since))
    if leg != LEG or until:
        # An earlier legislature and a period's end (the history backfill,
        # 23 October 2026: Chris, "backfill everyone back to 2010").
        q = q.replace("repubblica_{0}>".format(LEG), "repubblica_{0}>".format(leg))
        if until:
            q = q.replace('FILTER(!STRENDS', 'FILTER(?date <= "{0}") FILTER(!STRENDS'.format(
                compact(until) + "99"))
    return q


_HEAD = re.compile(r"(?is)^.*?\bseduta n\.\s*\d+\s*")
_OPENING = re.compile(r"(?s)^(?P<who>.{1,700}?)\s+[—–-]\s+(?P<to>(?:Al|Ai|Alla|Alle|Agli|All['’])"
                      r"\b.{0,600}?)\s*\.?\s+[—–-]\s+(?P<rest>.*)$")


def body_of(desc):
    """(the question's own words, the addressee as printed): the record's
    heading ("Atto Camera Interrogazione ... testo di <day>, seduta n. 715")
    cut, and the signatories and the addressee after it ("BENZONI . — Al
    Ministro della giustizia . —", or with several signatories and a plain
    hyphen, "CANTALAMESSA, STEFANI, TOSATO - Ai Ministri ... -")."""
    t = " ".join(htmlmod.unescape(desc or "").split())
    t = _HEAD.sub("", t, count=1)
    m = _OPENING.match(t)
    if m:
        to = re.sub(r"^(?:Al|Ai|Alla|Alle|Agli|All['’])\s*", "", m.group("to").strip(" ."))
        return m.group("rest").strip(), to[:1].upper() + to[1:]
    return t.strip(), None


def kind_label(kind_it, number):
    return "{0} {1}".format(kind_it.capitalize(), (number or "").replace("/", "-"))


def split_creator(creator):
    m = re.match(r"^(.*?)\s*\((.*)\)\s*$", (creator or "").strip())
    return (m.group(1).strip(), m.group(2).strip()) if m else ((creator or "").strip() or None,
                                                               None)


def group_rows(rows):
    """One record per act: SPARQL repeats an act once per addressee and co-signatory."""
    acts = {}
    for r in rows:
        a = acts.setdefault(r["a"], {"a": r["a"], "id": r.get("id"), "type": r.get("type"),
                                     "date": r.get("date"), "creator": r.get("creator"),
                                     "desc": r.get("desc"), "end": r.get("end"),
                                     "risp": r.get("risp"), "dest": [], "altro": set()})
        if r.get("destl") and r["destl"] not in a["dest"]:
            a["dest"].append(r["destl"])
        if r.get("altro"):
            a["altro"].add(r["altro"])
    return list(acts.values())


def parse_act(a, leg=LEG):
    kind = KINDS.get((a.get("type") or "").upper())
    if not kind:
        return None
    number = a.get("id") or ""
    body, addressed = body_of(a.get("desc"))
    asker, group = split_creator(a.get("creator"))
    if asker and a["altro"]:
        asker = "{0} and {1} other(s)".format(asker, len(a["altro"]))
    opening = re.sub(r"^(?:Per sapere|per sapere)\s*[–-]?\s*(?:premesso che:?)?\s*", "", body)
    title = "{0}: {1}".format(kind_label(a["type"], number), cs_clip(opening, 220))
    answered = None
    if a.get("risp"):
        answered = ymd(a.get("end")) or "yes"
    return {"question_id": "{0}/{1}".format(leg, number), "kind": kind,
            "date": ymd(a.get("date")), "title": title, "asker": asker,
            "party": group, "addressee": "; ".join(a["dest"]) or addressed,
            "answered": answered, "url": ACT.format(leg, number),
            "text": body[:QUESTION_WORDS]}


def cs_clip(text, n):
    text = " ".join((text or "").split())
    return text if len(text) <= n else text[:n - 3].rsplit(" ", 1)[0].rstrip(",;:") + "..."


def month_windows(since, until):
    """[(first, last)] calendar months covering since..until (ISO dates)."""
    import datetime
    a = datetime.date.fromisoformat(since[:10])
    b = datetime.date.fromisoformat(until[:10])
    out = []
    while a <= b:
        nxt = (a.replace(day=1) + datetime.timedelta(days=32)).replace(day=1)
        out.append((a.isoformat(), min(b, nxt - datetime.timedelta(days=1)).isoformat()))
        a = nxt
    return out


ALLEGATO_BACK = 40    # sittings before the newest speech read, for a store that has read no Allegato B


def allegato_b(run):
    """The current legislature's questions from the sittings not read yet
    (tools/it_allegato_b.py)."""
    if run.dry_run:
        run.log("  [allegato B] a dry run reads nothing here")
        return
    import it_allegato_b as ta
    pages = ta.known(run.conn, LEG)
    first = min(pages) if pages else max(1, max(list(known_sittings(run.conn)) or [1]) - ALLEGATO_BACK)
    n = ta.walk(run.conn, run.client, run.taxes, LEG, run.today, run.budget, first=first, log=run.log)
    run.docs += n["read"]
    run.segments += n["questions"]
    run.questions += n["new"]
    run.gaps += n["gaps"]
    run.stopped = run.stopped or bool(n["left"])
    run.log("  [allegato B] {read} sitting(s) read, {questions} question(s), {new} new on our ground, "
            "{answers} answer(s) dated".format(**n))


def questions(run):
    leg = int(getattr(run, "term", None) or LEG)
    until = getattr(run, "until", None)
    # A history period (--until) is asked a month at a time (8 December 2026):
    # a year's query for 2022 failed four times running, and one failure lost
    # the whole year. A month that fails is a gap of its own; the rest is kept.
    windows = month_windows(run.since, until) if until and until[:4] != "9999" else [(run.since, until)]
    rows, failed = [], 0
    for n, (first, last) in enumerate(windows):
        try:
            rows += sparql(run, q_questions(first, leg, last), "aic-{0}{1}{2}".format(
                "" if leg == LEG else "{0}-".format(leg), first,
                "" if len(windows) == 1 else "-" + last))
        except (FetchError, ValueError) as exc:
            failed += 1
            down = "503" in _cause(exc) or getattr(exc, "host_skipped", False)
            if down and len(windows) == 1 and leg == LEG and not until:
                # The weekly, while dati.camera.it is down (503 to everything
                # since 6 December 2026): the same questions are in each
                # sitting's Allegato B.
                run.log("  dati.camera.it's SPARQL does not answer ({0}); read from the sittings' "
                        "Allegato B instead".format(_cause(exc)[:60]))
                allegato_b(run)
                return
            run.gap("dati.camera.it questions since {0} unreadable: {1}".format(
                first, _cause(exc)[:100]))
            if getattr(exc, "host_skipped", False):
                break
            # A history period: two months running say so; the other ten are
            # not asked, and the run is not counted against the period.
            if "503" in _cause(exc) and failed == n + 1 and (n or len(windows) == 1):
                run.log("  {0} dati.camera.it's SPARQL answers 503".format(cs.SOURCE_DOWN))
                return
    if failed == len(windows):
        return
    listed = matched = 0
    for a in group_rows(rows):
        q = parse_act(a, leg)
        if not q or not q["date"] or q["date"] < run.since:
            # A date range opening before the window (dc:date '20240620-...'):
            # an older act, not new in the window.
            continue
        listed += 1
        m = cs.classify_question(run.taxes, q["title"], q["text"])
        if not m:
            continue
        matched += 1
        run.question(q, m)
    run.read("aic:{0}:{1}".format(run.since, run.today), "questions", run.today, None, listed,
             matched, 0)
    run.log("  [sindacato ispettivo] {0} question(s) and interpellation(s) since {1}, {2} on our "
            "ground".format(listed, run.since, matched))


if __name__ == "__main__":
    sys.exit(cs.main(CC, {"speeches": speeches, "questions": questions}, doc=__doc__))
