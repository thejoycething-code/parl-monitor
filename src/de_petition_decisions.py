"""Decided Bundestag petitions: the Petitionsausschuss's Sammelübersichten.

Christopher, 29 October 2026 ("fill all gaps we can including exploring
alternative methods"): the parity tracker's Germany petitions PAGE cell. The
page listed only the e-petitions open for co-signature (de_petitions,
tools/de_petitions.py): what is being asked, never what the Bundestag did
with it. The committee's decisions are published as Drucksachen in DIP
(search.dip.bundestag.de, the API the German tools already use):
`drucksache?f.titel=Sammelübersicht&f.wahlperiode=21` listed 338 on 29
October 2026, the newest 21/8591 of 14 October. Each is a Beschlussempfehlung
of the committee -- "Sammelübersicht 351 ... Beschlüsse vom 14. Oktober 2026"
-- that the plenary then adopts; DIP's vorgangsposition for the Vorgang
(vorgangstyp Petition) carries that plenary Beratung with its Beschlusstenor
("Annahme der Vorlage", "einstimmig").

THE TEXT (DIP /drucksache-text, the PDF's text). Each Sammelübersicht is a
run of numbered Beschlussempfehlungen; each names what is to happen to the
petitions under it ("der Bundesregierung ... als Material zu überweisen",
"die Petitionsverfahren abzuschließen", often both, numbered), then a table
of petitions: Lfd. Nr., Aktenzeichen ("Pet 4-21-11-8006-012967", wrapped
over two lines), the petitioner's place of residence, and the subject
(Inhalt der Eingabe). The subject is printed either as a heading above the
rows it governs or, in a table with that column, after the place on each
row. "noch Beschlussempfehlung N" continues N on the next page.

NO PETITIONER'S PLACE IS STORED, EVER. The Wohnsitz column is a private
person's town and postcode; it is never written to the store or a page. A
subject printed after the place on the row cannot be cut from the place by
layout alone ("59229 Ahlen Erbrecht"), so it is resolved from the
Aktenzeichen: its fourth segment is the committee's subject code (483 is
Erbrecht wherever it is headed), learnt from the headed rows of every
Sammelübersicht read; failing that, the row's text is matched against the
subjects already known, longest first. A subject not resolved either way is
stored empty, never guessed from the row.

THE OUTCOME. The recommendation is stored verbatim; `outcome` is the
committee's own key phrases in order (zur Berücksichtigung, zur Erwägung,
als Material, zur Kenntnis, Überweisung, Zuleitung, Abschluss), which the page
glosses in English.

NO JOIN TO THE E-PETITIONS, measured on 29 October 2026: the e-petition
pages carry only their portal Id-Nr. (197118), never the Aktenzeichen the
Sammelübersicht prints, so a Pet number cannot be matched to a stored
e-petition. `join_epetitions` matches only an Aktenzeichen the e-petition
record itself carries (none do today), so the day the portal prints one the
join fills without a change here.
"""

from __future__ import annotations

import json
import re

SCHEMA = (
    """CREATE TABLE IF NOT EXISTS de_petition_lists (
        drucksache_id TEXT PRIMARY KEY,   -- DIP's document id: '291649'
        dokumentnummer TEXT,              -- '21/8591'
        number       INTEGER,             -- the Sammelübersicht's own number: 351
        wahlperiode  INTEGER,
        date         TEXT,                -- the Drucksache's date
        decided      TEXT,                -- 'Beschlüsse vom ...': the committee's sitting
        protocol     TEXT,                -- the committee's Protokoll Nr.: '21/41'
        aktualisiert TEXT,                -- DIP's stamp: re-read when it moves
        pdf_url      TEXT,
        vorgang_id   TEXT,
        entries      INTEGER,             -- petitions read from the text
        plenary_date TEXT,                -- the plenary's Beratung, where DIP lists one
        plenary_tenor TEXT,               -- 'Annahme der Vorlage', verbatim
        plenary_result TEXT,              -- 'einstimmig', verbatim
        plenary_protocol TEXT,            -- 'BT-Plenarprotokoll 21/14'
        plenary_url  TEXT,
        read_at      TEXT,
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    # One row per petition in a Sammelübersicht. The petitioner's place of
    # residence is NEVER stored (see the module docstring).
    """CREATE TABLE IF NOT EXISTS de_petition_decisions (
        drucksache_id TEXT NOT NULL,
        lfd          INTEGER NOT NULL,    -- Lfd. Nr. in the Sammelübersicht
        pet_number   TEXT NOT NULL,       -- 'Pet 4-21-11-8006-012967'
        subject_code TEXT,                -- the Aktenzeichen's fourth segment: '8006'
        subject      TEXT,                -- Inhalt der Eingabe, verbatim; NULL if unresolved
        recommendation_no INTEGER,
        recommendation TEXT,              -- the committee's recommendation, verbatim
        outcome      TEXT,                -- JSON: its key phrases, in order
        areas        TEXT,                -- JSON: taxonomy-de on subject + recommendation
        matched_terms TEXT,
        epetition_id TEXT,                -- de_petitions.petition_id, where one matches
        PRIMARY KEY (drucksache_id, lfd)
    ) WITHOUT ROWID""",
    "CREATE INDEX IF NOT EXISTS de_petition_decisions_pet ON de_petition_decisions (pet_number)",
)

TABLES = ("de_petition_lists", "de_petition_decisions")


def ensure_schema(conn):
    for stmt in SCHEMA:
        conn.execute(stmt)
    conn.commit()
    return conn


# --- the text ------------------------------------------------------------------------

_REC = re.compile(r"(?m)^[ \t]*(noch[ \t]+)?Beschlussempfehlung[ \t]+(\d+)[ \t]*$")
_SUBJ = re.compile(r"(?m)^[ \t]*Inhalt der Eingabe[ \t]*$")
_STOP = re.compile(r"^(Lfd\.|\d+[ \t]+Pet[ \t]|(noch[ \t]+)?Beschlussempfehlung[ \t]+\d)")
_INLINE = re.compile(r"(?m)^[ \t]*Wohnsitz des Einsenders[ \t]+Inhalt der Eingabe[ \t]*$")
_ROW = re.compile(r"(?m)^[ \t]*(\d+)[ \t]+Pet[ \t]+(\d)-(\d\d)-(\d\d)-(\d+)-[ \t]*\n?[ \t]*(\d{6}[a-z]?)\b")
_HEADER = re.compile(r"(?m)^[ \t]*(Lfd\.|Nr\.|Aktenzeichen der|Eingabe|Wohnsitz des|Einsenders|"
                     r"Wohnsitz des Einsenders(?: Inhalt der Eingabe)?|Inhalt der Eingabe)[ \t]*$")
_NUMBER = re.compile(r"S\s*a\s*m\s*m\s*e\s*l\s*ü\s*b\s*e\s*r\s*s\s*i\s*c\s*h\s*t\s+(\d+)")
_DECIDED = re.compile(r"Beschlüsse vom (\d{1,2})\.\s*([A-Za-zäöüÄÖÜ]+)\s+(\d{4})(?:\s*\(Protokoll Nr\.\s*([\d/]+)\))?")
_FOOT = re.compile(r"(?s)\n\s*Gesamtherstellung:.*$")
_MONTHS = {"januar": 1, "februar": 2, "märz": 3, "april": 4, "mai": 5, "juni": 6, "juli": 7,
           "august": 8, "september": 9, "oktober": 10, "november": 11, "dezember": 12}


def _ws(text):
    return " ".join((text or "").split())


def _clean_rec(text):
    """The recommendation as one paragraph: table headers dropped, words
    split at a line end ('Ölbronn-\\nDürrn' never reaches here) rejoined."""
    t = _HEADER.sub("", text or "")
    t = re.sub(r"(\w)-\s*\n\s*(?=[a-zäöüß])", r"\1", t)
    return _ws(t)


OUTCOMES = (
    ("Berücksichtigung", re.compile(r"(?i)zur\s+Berücksichtigung")),
    ("Erwägung", re.compile(r"(?i)zur\s+Erwägung")),
    ("Material", re.compile(r"(?i)als\s+Material")),
    ("Kenntnis", re.compile(r"(?i)zur\s+Kenntnis\s+zu\s+geben|zur\s+Kenntnis\s+gegeben")),
    ("Zuleitung", re.compile(r"(?i)zuzuleiten")),
    ("Überweisung", re.compile(r"(?i)\bzu\s+überweisen")),
    ("Abschluss", re.compile(r"(?i)abzuschließen")),
)
GLOSS = {"Berücksichtigung": "referred to the government for action (zur Berücksichtigung)",
         "Erwägung": "referred to the government for consideration (zur Erwägung)",
         "Material": "referred to the government as material (als Material)",
         "Kenntnis": "passed for information (zur Kenntnis)",
         "Zuleitung": "forwarded (zugeleitet)",
         "Überweisung": "referred to the government (überwiesen)",
         "Abschluss": "closed (abgeschlossen)"}


def outcome(recommendation):
    """The committee's key phrases in the order its text gives them. A plain
    'zu überweisen' counts only where no stronger referral is named."""
    found = []
    for name, rx in OUTCOMES:
        m = rx.search(recommendation or "")
        if m:
            found.append((m.start(), name))
    names = [n for _p, n in sorted(found)]
    if "Überweisung" in names and set(names) & {"Berücksichtigung", "Erwägung", "Material"}:
        names.remove("Überweisung")
    return names


def gloss(names):
    return "; ".join(GLOSS.get(n, n) for n in names) or "recommendation not classified"


def _iso_de(day, month, year):
    m = _MONTHS.get((month or "").lower())
    return "{0}-{1:02d}-{2:02d}".format(int(year), m, int(day)) if m else None


def head(text):
    """{number, decided, protocol} from the Sammelübersicht's first page."""
    n = _NUMBER.search(text or "")
    d = _DECIDED.search(text or "")
    return {"number": int(n.group(1)) if n else None,
            "decided": _iso_de(d.group(1), d.group(2), d.group(3)) if d else None,
            "protocol": d.group(4) if d and d.group(4) else None}


def parse(text, known=None):
    """[{lfd, pet_number, subject_code, subject, recommendation_no,
    recommendation, outcome}] in the order printed. `known` is {subject_code:
    subject} learnt from earlier Sammelübersichten (see the docstring); the
    codes headed in this text are added to it. Never returns a place."""
    text = _FOOT.sub("", (text or "").replace("\r", ""))
    known = dict(known or {})
    events = []
    for m in _REC.finditer(text):
        events.append((m.start(), m.end(), "rec", m))
    for m in _SUBJ.finditer(text):
        lines = []
        for line in text[m.end():].split("\n")[1:5]:
            line = line.strip()
            if not line or _STOP.match(line):
                if lines or (line and _STOP.match(line)):
                    break
                continue
            lines.append(line)
        if lines:
            events.append((m.start(), m.end(), "subj", " ".join(lines)))
    for m in _INLINE.finditer(text):
        events.append((m.start(), m.end(), "inline", m))
    for m in _ROW.finditer(text):
        events.append((m.start(), m.end(), "row", m))
    events.sort(key=lambda e: e[0])
    recs, rows = {}, []
    cur, subject, inline = None, None, False
    for i, (start, end, kind, m) in enumerate(events):
        nxt = events[i + 1][0] if i + 1 < len(events) else len(text)
        if kind == "rec":
            cur = int(m.group(2))
            if not m.group(1):                      # a new recommendation, not 'noch'
                subject, inline = None, False
                body = _clean_rec(text[end:nxt])
                if body:
                    recs[cur] = body
        elif kind == "subj":
            subject, inline = _ws(m), False
        elif kind == "inline":
            inline, subject = True, None
        else:
            code = m.group(5)
            pet = "Pet {0}-{1}-{2}-{3}-{4}".format(m.group(2), m.group(3), m.group(4), code, m.group(6))
            rows.append({"lfd": int(m.group(1)), "pet_number": pet, "subject_code": code,
                         "subject": None if inline else subject, "recommendation_no": cur,
                         "_tail": _ws(text[end:nxt]) if inline else ""})
            if subject and not inline:
                known.setdefault(code, subject)
    vocab = sorted(set(known.values()), key=len, reverse=True)
    out = []
    for r in rows:
        tail = r.pop("_tail")
        if r["subject"] is None:
            r["subject"] = known.get(r["subject_code"]) or next(
                (s for s in vocab if tail.endswith(" " + s) or tail == s), None)
        rec = recs.get(r["recommendation_no"]) or ""
        r["recommendation"] = rec or None
        r["outcome"] = outcome(rec)
        out.append(r)
    return out


def known_subjects(conn):
    """{subject_code: subject} from every row already stored with a subject."""
    try:
        got = conn.execute("SELECT subject_code, subject, COUNT(*) FROM de_petition_decisions WHERE subject "
                           "IS NOT NULL AND subject_code IS NOT NULL GROUP BY subject_code, subject").fetchall()
    except Exception:                                       # noqa: BLE001 - a store without the table
        return {}
    best = {}
    for code, subject, n in got:
        if code not in best or n > best[code][1]:
            best[code] = (subject, n)
    return {c: s for c, (s, _n) in best.items()}


def classify(tax, wl, subject, recommendation):
    """(areas, terms) on the subject and the recommendation's words."""
    from src import filter as filt
    body = "\n\n".join(x for x in (subject, recommendation) if x)
    if not body:
        return [], []
    hits = filt.match_passages(tax, wl, body, title=subject or "")
    areas, terms, _excerpt = filt.aggregate_passages(hits)
    return sorted(set(int(a) for a in areas or [])), sorted(set(terms or []))


def join_epetitions(conn):
    """Link a decided petition to a stored e-petition by Aktenzeichen, where
    the e-petition record carries one (none did on 29 October 2026)."""
    try:
        cols = {c[1] for c in conn.execute("PRAGMA table_info(de_petitions)")}
    except Exception:                                       # noqa: BLE001
        return 0
    if "aktenzeichen" not in cols:
        return 0
    cur = conn.execute("UPDATE de_petition_decisions SET epetition_id = (SELECT p.petition_id FROM de_petitions p "
                       "WHERE p.aktenzeichen = de_petition_decisions.pet_number) WHERE epetition_id IS NULL")
    return cur.rowcount or 0


# --- the page --------------------------------------------------------------------------

PAGE_MAX = 150


def decided_rows(conn, limit=PAGE_MAX):
    """The decided petitions on our ground, grouped as the committee groups
    them: one row per Sammelübersicht, recommendation and subject, newest
    first. [{subject, pets, recommendation, outcome, decided, plenary, list,
    list_url, areas}]"""
    try:
        got = conn.execute(
            "SELECT d.drucksache_id, d.recommendation_no, d.subject, d.pet_number, d.recommendation, d.outcome, "
            "d.areas, d.epetition_id, l.dokumentnummer, l.number, l.decided, l.date, l.pdf_url, l.plenary_date, "
            "l.plenary_tenor, l.plenary_result FROM de_petition_decisions d JOIN de_petition_lists l "
            "ON l.drucksache_id = d.drucksache_id WHERE d.areas IS NOT NULL AND d.areas != '[]' "
            "ORDER BY COALESCE(l.decided, l.date) DESC, d.lfd").fetchall()
    except Exception:                                       # noqa: BLE001 - a store without the tables
        return []
    groups = {}
    for (did, rno, subject, pet, rec, out, areas, epet, num, n, decided, date, pdf, pdate, tenor, result) in got:
        g = groups.setdefault((did, rno, subject or ""), {
            "subject": subject or "(subject not printed)", "pets": [], "epetitions": [],
            "recommendation": rec or "", "outcome": json.loads(out or "[]"),
            "decided": decided or date, "list": "Sammelübersicht {0} (Drucksache {1})".format(n, num) if n else
            "Drucksache {0}".format(num), "list_url": pdf, "areas": set(),
            "plenary": "{0} {1}{2}".format(tenor or "adopted", pdate, " ({0})".format(result) if result else "")
            if pdate else "not yet before the plenary"})
        g["pets"].append(pet)
        if epet:
            g["epetitions"].append(epet)
        g["areas"].update(json.loads(areas or "[]"))
    out = list(groups.values())[:limit]
    for g in out:
        g["areas"] = sorted(g["areas"])
    return out
