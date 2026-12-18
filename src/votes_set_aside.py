"""Duplicate vote rows, set aside and kept (Chris, 11 December 2026).

Vote records are never deleted. Where the same vote, or the same member in one
vote, is stored twice, the second row is MOVED whole to a side table beside its
own (`<table>_set_aside`: every column, then why, when, and the key of the row
that stayed), so counts and scores see it once. `restore` puts it back.

Only these, and nothing else:

  be  Bern's cantonal votes. The canton's export gives each vote a new id every
      time it is made, so the weekly stored every vote up to nine times. Same
      Tagblatt address, date, result and tallies: the first stored stays (the
      one tools/ch_cantons.keep_bern_keys goes on updating).
  pe  Peru. A re-read added a member again under another reading of the name
      ('sP AZURÍN LOAYZA, ALFREDO'). Same vote, same member, same position:
      the row with the party printed stays, then the name closest to the
      member's own.
  cl  Chile's Senate. A list read without the 2026 intake left a senator under
      the printed name ('S-?longton h., andres') beside their own row, and two
      senators stand under two ids. Same vote, same person, same position: the
      first id stays.

  perow  Peru, 72 rows by name (Chris, 15 December 2026): pe_rows_set_aside.tsv.
      Fifty votes of 2023 to 2026 held more rows than Congress has members: 52
      a member a second time under a name not linked to them, same position; 19
      the seal's ink read as a member ('ES DE LA'); one a line of the heading.
      Without them the rows agree with the printed totals. A row no longer as
      listed, or whose member's own row is not there at that position, is left.

  pediv  Peru's vote records (Chris, 13 December 2026). The re-read of 2017
      read 23 votes' record numbers another way and stored each a second time.
      Same scan, date and minute: the old row, which holds totals and no
      member's vote, moves; the one that adds up stays. Five more by name
      (Chris, 15 December 2026): NAMED below, each moved only while it still
      holds totals and no member's vote and its full copy of the same scan and
      minute is there. Seventeen more by name (Chris, 18 December 2026): PAGES
      below, the empty second copy of a sheet stored whole, moved only while
      it holds no member's vote and the copy that stays is the same scan's
      same page, adds up, holds votes and agrees with every total it printed.
      Four more by name (Chris, 18 December 2026): SHEETS below, three empty
      copies of 15 March 2018 votes and one of 17 October 2024, moved only
      while each holds no member's vote and the copy that stays is the same
      scan and subject, adds up, holds votes and agrees with every total.

  ca  Canada. Until 11 December 2026 a page break in a Prince Edward Island
      Journal split one division into two; the re-read makes it whole and
      src/ingest/prov_pe.mark_leftovers marks the old second half. It moves
      with its members' votes and its bills (CHILDREN), from the note alone.

  co  Colombia's Senate (Chris, 13 December 2026). 106 rows of one senator under
      two spellings at the same position (the key used in more votes stays), 15
      the earlier of two ballots on one question left in the later one (held
      there too), and one senator the Gaceta prints on both sides. Which
      rows was settled against the archived Gacetas, so they are a list, not a
      rule: co_votes_set_aside.tsv. A row no longer as listed is left.

A pair whose positions differ is never touched. `APPROVED` is the most rows
Chris has agreed to for each: a run that finds more moves none.
"""

import difflib
import os
import re
import unicodedata

APPROVED = {"be": 26375, "pe": 3080, "perow": 72, "cl": 412, "ca": 10, "pediv": 49, "co": 122}

SCHEMA = {
    "be": """CREATE TABLE IF NOT EXISTS ch_canton_divisions_set_aside (
        vote_key     TEXT PRIMARY KEY,
        canton       TEXT, act_key TEXT, date TEXT, subject TEXT, result TEXT,
        yes          INTEGER, no INTEGER, abstain INTEGER,
        url          TEXT, areas TEXT, matched_terms TEXT, tier INTEGER,
        first_seen   TEXT, last_seen TEXT, source_url TEXT, counts_from TEXT,
        reason       TEXT NOT NULL,
        set_aside_on TEXT NOT NULL,
        kept         TEXT                -- the vote_key of the row that stayed
    )""",
    "pe": """CREATE TABLE IF NOT EXISTS pe_votes_set_aside (
        division_key TEXT NOT NULL, name_raw TEXT NOT NULL, member_key TEXT, bancada TEXT,
        position     TEXT, inferred INTEGER,
        reason       TEXT NOT NULL,
        set_aside_on TEXT NOT NULL,
        kept         TEXT,               -- the name_raw of the row that stayed
        PRIMARY KEY (division_key, name_raw)
    ) WITHOUT ROWID""",
    "pediv": """CREATE TABLE IF NOT EXISTS pe_divisions_set_aside (
        division_key TEXT PRIMARY KEY, chamber TEXT NOT NULL, date TEXT, time TEXT, subject TEXT,
        bill_refs TEXT, source_url TEXT, provisional INTEGER, yes INTEGER, no INTEGER,
        abstain INTEGER, no_answer INTEGER, absent INTEGER, on_leave INTEGER, counts_match INTEGER,
        own_areas TEXT, areas TEXT, matched_terms TEXT, tier INTEGER, first_seen TEXT, last_seen TEXT,
        reason       TEXT NOT NULL,
        set_aside_on TEXT NOT NULL,
        kept         TEXT                -- the division_key of the row that stayed
    )""",
    "cl": """CREATE TABLE IF NOT EXISTS cl_votes_set_aside (
        division_key TEXT NOT NULL, member_key TEXT NOT NULL, position TEXT, party TEXT,
        reason       TEXT NOT NULL,
        set_aside_on TEXT NOT NULL,
        kept         TEXT,               -- the member_key of the row that stayed
        PRIMARY KEY (division_key, member_key)
    ) WITHOUT ROWID""",
    "co": """CREATE TABLE IF NOT EXISTS co_votes_set_aside (
        division_key TEXT NOT NULL, member_key TEXT NOT NULL, position TEXT,
        reason       TEXT NOT NULL,
        set_aside_on TEXT NOT NULL,
        kept         TEXT,               -- the member_key of the row that stayed, where there is one
        PRIMARY KEY (division_key, member_key)
    ) WITHOUT ROWID""",
    "ca": """CREATE TABLE IF NOT EXISTS prov_divisions_set_aside (
        division_key TEXT PRIMARY KEY, prov TEXT NOT NULL, legislature INTEGER, session INTEGER,
        date TEXT, seq TEXT, kind TEXT NOT NULL, question TEXT, vote_on TEXT, bill_key TEXT,
        stage TEXT, result TEXT, yeas INTEGER, nays INTEGER, abstentions INTEGER,
        source_url TEXT, areas TEXT, matched_terms TEXT, tier INTEGER, excerpt TEXT,
        positions_ok INTEGER, tally_note TEXT, first_seen TEXT, last_seen TEXT,
        reason       TEXT NOT NULL,
        set_aside_on TEXT NOT NULL,
        kept         TEXT                -- the division_key of the row that stayed
    )""",
}
# country: {table: (create its side table, its columns)} -- rows that hang off
# a moved row by its key and go with it, each a whole row in its own side table.
CHILDREN = {
    "ca": {
        "prov_votes": ("""CREATE TABLE IF NOT EXISTS prov_votes_set_aside (
            division_key TEXT NOT NULL, position TEXT NOT NULL, ordinal INTEGER NOT NULL,
            raw_label TEXT NOT NULL, member_key TEXT, how TEXT, party_at_vote TEXT,
            PRIMARY KEY (division_key, position, ordinal)
        ) WITHOUT ROWID""", ("division_key", "position", "ordinal", "raw_label", "member_key", "how",
                             "party_at_vote")),
        "prov_division_bills": ("""CREATE TABLE IF NOT EXISTS prov_division_bills_set_aside (
            division_key TEXT NOT NULL, bill_key TEXT NOT NULL, is_primary INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY (division_key, bill_key)
        )""", ("division_key", "bill_key", "is_primary")),
    },
}
TABLES = ("ch_canton_divisions_set_aside", "pe_votes_set_aside", "pe_divisions_set_aside", "cl_votes_set_aside",
          "prov_divisions_set_aside", "prov_votes_set_aside", "prov_division_bills_set_aside",
          "co_votes_set_aside")

# country: (table, key columns, every column)
SPEC = {
    "be": ("ch_canton_divisions", ("vote_key",),
           ("vote_key", "canton", "act_key", "date", "subject", "result", "yes", "no", "abstain",
            "url", "areas", "matched_terms", "tier", "first_seen", "last_seen", "source_url",
            "counts_from")),
    "pe": ("pe_votes", ("division_key", "name_raw"),
           ("division_key", "name_raw", "member_key", "bancada", "position", "inferred")),
    "pediv": ("pe_divisions", ("division_key",),
              ("division_key", "chamber", "date", "time", "subject", "bill_refs", "source_url",
               "provisional", "yes", "no", "abstain", "no_answer", "absent", "on_leave", "counts_match",
               "own_areas", "areas", "matched_terms", "tier", "first_seen", "last_seen")),
    "cl": ("cl_votes", ("division_key", "member_key"),
           ("division_key", "member_key", "position", "party")),
    "co": ("co_votes", ("division_key", "member_key"), ("division_key", "member_key", "position")),
    "ca": ("prov_divisions", ("division_key",),
           ("division_key", "prov", "legislature", "session", "date", "seq", "kind", "question",
            "vote_on", "bill_key", "stage", "result", "yeas", "nays", "abstentions",
            "source_url", "areas", "matched_terms", "tier", "excerpt", "positions_ok",
            "tally_note", "first_seen", "last_seen")),
}

SPEC["perow"] = SPEC["pe"]
SCHEMA["perow"] = SCHEMA["pe"]


class Unknown(Exception):
    """The table has a column this module does not carry: a move would lose it."""


def fold(text):
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    return " ".join(re.sub(r"[^a-z ]", " ", text).split())


def ensure_schema(conn, cc):
    conn.execute(SCHEMA[cc])
    for ddl, _cols in CHILDREN.get(cc, {}).values():
        conn.execute(ddl)


# --- what is a duplicate ------------------------------------------------------

def find_be(conn):
    """[(key of the repeat, reason, key kept)]. A vote that carries its
    members' positions is left (Bern's carry none)."""
    out, kept = [], {}
    for row in conn.execute(
            "SELECT vote_key, url, date, result, yes, no, abstain FROM ch_canton_divisions "
            "WHERE canton='be' AND COALESCE(url, '') != '' ORDER BY first_seen, vote_key"):
        key, facts = row[0], tuple(row[1:])
        if facts not in kept:
            kept[facts] = key
        elif not conn.execute("SELECT 1 FROM ch_canton_votes WHERE vote_key=?", (key,)).fetchone():
            out.append(((key,), "the same vote under a new export id", kept[facts]))
    return out


# Below this a second name under one member is too unlike theirs to be sure of.
NAME_LIKE = 0.8


def _like(raw, name):
    # The party code a misread column leaves before the name: 'sP ', 'Pp ', 'uDP '.
    bare = re.sub(r"^[A-Za-z]{1,4}\s+(?=[^\s,]+.*,)", "", raw) if not raw[:3].isupper() else raw
    return max(difflib.SequenceMatcher(None, fold(x), fold(name)).ratio() for x in (raw, bare))


def find_pe(conn):
    out = []
    names = dict(conn.execute("SELECT member_key, name FROM pe_members"))
    pairs = conn.execute(
        "SELECT division_key, member_key FROM pe_votes WHERE member_key IS NOT NULL "
        "GROUP BY 1, 2 HAVING COUNT(*) > 1 AND COUNT(DISTINCT COALESCE(position, '')) = 1").fetchall()
    for div, member in pairs:
        name = names.get(member) or ""
        rows = conn.execute("SELECT name_raw, bancada, inferred FROM pe_votes WHERE division_key=? "
                            "AND member_key=?", (div, member)).fetchall()
        rows = sorted(rows, key=lambda r: (bool(r[2]), not r[1], -_like(r[0], name), r[0]))
        keep = rows[0][0]
        for raw, _b, _i in rows[1:]:
            # A name the column cut ('ALVARÓN DE LA CRUZ,') is the start of theirs.
            cut = len(fold(raw).split()) > 1 and fold(name).startswith(fold(raw))
            if cut or _like(raw, name) >= NAME_LIKE:
                out.append(((div, raw), "the same member, the name read another way", keep))
    return out


def find_pediv(conn):
    """The single-chamber Congress's votes of 2017 stored again by the re-read
    of 13 December 2026. A row with any member's vote is never one; nor is one
    with two full copies to choose from."""
    out = []
    for key, url, date, time in conn.execute(
            "SELECT division_key, source_url, date, time FROM pe_divisions d WHERE chamber='congreso' "
            "AND counts_match=0 AND date LIKE '2017-%' AND time IS NOT NULL AND source_url IS NOT NULL "
            "AND last_seen < '2026-12-13' AND NOT EXISTS (SELECT 1 FROM pe_votes v WHERE "
            "v.division_key=d.division_key) ORDER BY division_key").fetchall():
        full = conn.execute(
            "SELECT division_key FROM pe_divisions d WHERE chamber='congreso' AND source_url=? AND date=? "
            "AND time=? AND division_key<>? AND counts_match=1 AND EXISTS (SELECT 1 FROM pe_votes v "
            "WHERE v.division_key=d.division_key)", (url, date, time, key)).fetchall()
        if len(full) == 1:
            out.append(((key,), "the same vote under another reading of its number", full[0][0]))
    for key, kept, reason in WHOLE_COPIES:
        if (key,) not in {k for k, _, _ in out} and same_record(conn, key, kept):
            out.append(((key,), reason, kept))
    for key, kept, reason in NAMED:
        have = conn.execute("SELECT source_url, time FROM pe_divisions d WHERE division_key=? AND "
                            "chamber='congreso' AND counts_match=0 AND NOT EXISTS (SELECT 1 FROM pe_votes v "
                            "WHERE v.division_key=d.division_key)", (key,)).fetchone()
        if have and (key,) not in {k for k, _, _ in out} and conn.execute(
                "SELECT 1 FROM pe_divisions d WHERE division_key=? AND source_url=? AND time=? AND "
                "counts_match=1 AND EXISTS (SELECT 1 FROM pe_votes v WHERE v.division_key=d.division_key)",
                (kept,) + tuple(have)).fetchone():
            out.append(((key,), reason, kept))
    taken = {k for k, _, _ in out}
    for key, kept in PAGES:
        if (key,) not in taken and same_page(conn, key, kept):
            out.append(((key,), "the same sheet stored whole under another key", kept))
    taken = {k for k, _, _ in out}
    for key, kept in SHEETS:
        if (key,) not in taken and same_sheet(conn, key, kept):
            out.append(((key,), "an empty copy of a sheet stored whole under another key", kept))
    return out


# (moves, stays): empty copies left from an earlier reading of a sheet now
# stored whole under another key, checked 18 December 2026 and set aside on
# Chris's yes of that day. The keys and minutes differ, so the scan and the
# subject say they are one sheet.
SHEETS = (
    ("congreso/07276-11012-01381", "congreso/sicr-2018-03-15-0000-p21"),
    ("congreso/07276-11013-01383", "congreso/07476-11013-01383"),
    ("congreso/sicr-2018-03-15-1859-p26", "congreso/sicr-2018-03-15-0000-p26"),
    ("congreso/31291-46863-07885", "congreso/sicr-2024-10-17-2302-p48"),
)


def _head(subject):
    """The subject's first words, without the 'Asunto:' a scan may print first
    (read 'Ásunio:' as often as not)."""
    text = subject or ""
    if ":" in text[:12]:
        text = text.split(":", 1)[1]
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", text).split())[:40]


def same_sheet(conn, key, kept):
    """`key` holds no vote; `kept` is the same scan, adds up, holds votes,
    agrees with every total `key` holds, and its subject starts the same."""
    cols = "source_url, yes, no, abstain, no_answer, absent, on_leave, counts_match, subject"
    a, b = (conn.execute("SELECT {0} FROM pe_divisions WHERE division_key=? AND chamber='congreso'".format(cols),
                         (k,)).fetchone() for k in (key, kept))
    if not a or not b or a[0] != b[0] or a[7] != 0 or b[7] != 1:
        return False
    if any(x is not None and x != y for x, y in zip(a[1:7], b[1:7])):
        return False
    if a[8] and b[8] and _head(a[8]) != _head(b[8]):
        return False
    has = [conn.execute("SELECT 1 FROM pe_votes WHERE division_key=? LIMIT 1", (k,)).fetchone() for k in (key, kept)]
    return has[0] is None and has[1] is not None


# (moves, stays): the empty second copies of sheets stored whole, read 16
# December 2026 and set aside on Chris's yes of 18 December. The minute is not
# compared: one copy may have none, or another reading of it (20:18, 20:13).
PAGES = (
    ("congreso/sicr-2011-10-06-0000-p9", "congreso/sicr-2011-10-06-2050-p9"),
    ("congreso/sicr-2011-10-20-0000-p12", "congreso/sicr-2011-10-20-1659-p12"),
    ("congreso/sicr-2011-12-14-0000-p8", "congreso/sicr-2011-12-14-1714-p8"),
    ("congreso/sicr-2015-10-01-0000-p19", "congreso/sicr-2015-10-01-1606-p19"),
    ("congreso/sicr-2015-10-15-1744-p16", "congreso/sicr-2015-10-15-0000-p16"),
    ("congreso/sicr-2015-11-05-0000-p20", "congreso/sicr-2015-11-05-1844-p20"),
    ("congreso/sicr-2015-11-11-2022-p7", "congreso/sicr-2015-11-11-0000-p7"),
    ("congreso/sicr-2015-11-19-0000-p51", "congreso/sicr-2015-11-19-2030-p51"),
    ("congreso/sicr-2013-03-23-1109-p3", "congreso/sicr-2018-03-23-1109-p3"),
    ("congreso/sicr-2021-04-23-1143-p6", "congreso/sicr-2021-04-23-0000-p6"),
    ("congreso/sicr-2021-04-23-0000-p24", "congreso/sicr-2021-04-23-1636-p24"),
    ("congreso/sicr-2021-05-06-2018-p27", "congreso/sicr-2021-05-06-2013-p27"),
    ("congreso/sicr-2021-05-13-1422-p18", "congreso/sicr-2021-05-13-0000-p18"),
    ("congreso/sicr-2021-05-33-2204-p36", "congreso/sicr-2021-05-13-2204-p36"),
    ("congreso/sicr-2021-05-14-1240-p24", "congreso/sicr-2021-05-14-0000-p24"),
    ("congreso/sicr-2021-05-21-0000-p36", "congreso/sicr-2021-05-21-1904-p36"),
    ("congreso/sicr-2021-06-16-0000-p11", "congreso/sicr-2021-06-16-1519-p11"),
)


def same_page(conn, key, kept):
    """`key` holds totals and no vote; `kept` is the same scan's same page, adds
    up, holds votes, and agrees with every total `key` printed."""
    if key.rsplit("-", 1)[-1] != kept.rsplit("-", 1)[-1]:
        return False
    cols = "source_url, yes, no, abstain, counts_match"
    a, b = (conn.execute("SELECT {0} FROM pe_divisions WHERE division_key=? AND chamber='congreso'".format(cols),
                         (k,)).fetchone() for k in (key, kept))
    if not a or not b or a[0] != b[0] or a[-1] != 0 or b[-1] != 1:
        return False
    if any(x is not None and x != y for x, y in zip(a[1:4], b[1:4])):
        return False
    has = [conn.execute("SELECT 1 FROM pe_votes WHERE division_key=? LIMIT 1", (k,)).fetchone() for k in (key, kept)]
    return has[0] is None and has[1] is not None


# Records that hold their members' votes too, each moved with them (to
# pe_votes_set_aside, reason WHOLE) only while it is the very same record as
# the one that stays: same scan and minute, same totals, the same rows of
# votes (Chris, 15 December 2026).
ROWS = {"repeat": "the same member again, the name not linked",
        "ink": "the seal's ink read as a member",
        "heading": "a line of the sheet's heading read as a member"}
WHOLE = "the votes of a record set aside whole"
WHOLE_COPIES = (
    ("congreso/sicr-2011-11-03-1517-p5", "congreso/sicr-2011-11-09-1517-p5",
     "the same sheet, read once under the file's date and once under the sitting's"),
)
SAME = "source_url, time, yes, no, abstain, no_answer, absent, on_leave, counts_match"


def same_record(conn, key, kept):
    a, b = (conn.execute("SELECT {0} FROM pe_divisions WHERE division_key=? AND chamber='congreso'".format(SAME),
                         (k,)).fetchone() for k in (key, kept))
    if not a or a != b or a[-1] != 1:
        return False
    votes = [sorted(tuple("" if v is None else v for v in r) for r in conn.execute(
        "SELECT name_raw, member_key, bancada, position, inferred FROM pe_votes WHERE division_key=?", (k,)))
        for k in (key, kept)]
    return bool(votes[0]) and votes[0] == votes[1]


# (moves, stays, why): read 14 December 2026, set aside on Chris's yes of 15 December.
NAMED = (
    ("congreso/01183-10260-00913", "congreso/04163-10260-00913",
     "the same vote under another reading of its number"),
    ("congreso/97163-10271-00924", "congreso/07163-10271-00924",
     "the same vote under another reading of its number"),
    ("congreso/07152-10194-00868", "congreso/97152-10194-00868",
     "the same vote under another reading of its number"),
    ("congreso/sicr-2017-06-15-1747-p16", "congreso/07152-10189-00861",
     "the same vote, read once by its number and once by its page"),
    ("congreso/sicr-2011-11-03-1517-p5", "congreso/sicr-2011-11-09-1517-p5",
     "the same sheet, read once under the file's date and once under the sitting's"),
)


# José Manuel Rojo Edwards Silva, whom the Senate prints with no second surname.
PRINTED = {"S-?edwards ., rojo": "S-1328"}


def _same_senator(printed, name):
    """'Longton H., Andrés' is 'Andrés Longton Herrera': the surname, the
    second surname's initial and a given name."""
    head, _, given = printed.partition(",")
    words = fold(head).split()
    first = fold(given).split()
    have = fold(name).split()
    if len(words) < 2 or not first or first[0] not in have:
        return False
    surname, initial = words[:-1], words[-1]
    for i in range(1, len(have) - len(surname)):
        if have[i:i + len(surname)] == surname and have[i + len(surname)].startswith(initial):
            return True
    return False


def find_cl(conn):
    out, taken = [], set()
    names = {k: (n, s or "") for k, n, s in conn.execute(
        "SELECT member_key, name, first_seen FROM cl_members WHERE chamber='senado'")}
    real = {k: v for k, v in names.items() if not k.startswith("S-?")}
    alias = {}
    for k in names:
        if k.startswith("S-?"):
            hits = {fold(n) for m, (n, _) in real.items()
                    if PRINTED.get(k) == m or _same_senator(names[k][0] or "", n or "")}
            alias[k] = hits.pop() if len(hits) == 1 else None
        else:
            alias[k] = fold(names[k][0])
    for k, who in alias.items():
        if not who:
            continue
        for other in real:
            if other == k or alias[other] != who:
                continue
            # A printed name gives way to an id; of two ids, the first seen stays.
            if not k.startswith("S-?") and (names[k][1], k) < (names[other][1], other):
                continue
            for (div,) in conn.execute(
                    "SELECT a.division_key FROM cl_votes a JOIN cl_votes b USING (division_key) "
                    "WHERE a.member_key=? AND b.member_key=? AND a.position=b.position",
                    (k, other)).fetchall():
                if (div, k) not in taken:
                    taken.add((div, k))
                    out.append(((div, k), "the same senator under another key", other))
    return out


LEFTOVER = "duplicate: leftover of a page-split Journal list; the full vote is stored as "


def find_ca(conn):
    """The rows src/ingest/prov_pe.mark_leftovers marked, whose full vote is
    in the store."""
    return [((key,), "the old half of a division a page break split", note[len(LEFTOVER):])
            for key, note in conn.execute(
                "SELECT division_key, tally_note FROM prov_divisions WHERE prov='pe' AND positions_ok=0 "
                "AND substr(tally_note, 1, ?) = ? ORDER BY division_key", (len(LEFTOVER), LEFTOVER))
            if conn.execute("SELECT 1 FROM prov_divisions WHERE division_key=?", (note[len(LEFTOVER):],)).fetchone()]


CO_LIST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "co_votes_set_aside.tsv")
PE_LIST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pe_rows_set_aside.tsv")


def find_co(conn):
    """The listed rows still stored as listed, the row to keep beside them."""
    def position(div, member):
        row = conn.execute("SELECT position FROM co_votes WHERE division_key=? AND member_key=?",
                           (div, member)).fetchone()
        return row[0] if row else None
    out = []
    with open(CO_LIST, encoding="utf-8") as fh:
        for line in fh:
            div, member, pos, reason, kept = line.rstrip("\n").split("\t")
            if position(div, member) == pos and (not kept or position(div, kept) == pos):
                out.append(((div, member), reason, kept or None))
    return out


def find_perow(conn):
    """The listed rows still stored as listed and linked to nobody; a repeat
    only beside its member's own row, linked, at the same position."""
    out = []
    with open(PE_LIST, encoding="utf-8") as fh:
        for line in fh:
            div, raw, pos, kind, kept = line.rstrip("\n").split("\t")
            row = conn.execute("SELECT position, member_key FROM pe_votes WHERE division_key=? AND name_raw=?",
                               (div, raw)).fetchone()
            if not row or row[0] != pos or row[1] is not None:
                continue
            if kind == "repeat" and not conn.execute(
                    "SELECT 1 FROM pe_votes WHERE division_key=? AND name_raw=? AND position=? "
                    "AND member_key IS NOT NULL", (div, kept, pos)).fetchone():
                continue
            out.append(((div, raw), ROWS[kind], kept or None))
    return out


FIND = {"be": find_be, "pe": find_pe, "perow": find_perow, "pediv": find_pediv, "cl": find_cl, "ca": find_ca, "co": find_co}


# --- the move and the way back ------------------------------------------------

def _count(conn, table):
    return conn.execute("SELECT COUNT(*) FROM {0}".format(table)).fetchone()[0]


def _mine(cc):
    """Peru's side table holds three sorts of row, told apart by their reason:
    a record's own votes (pediv), the listed rows (perow), and the rest (pe)."""
    listed = ", ".join("'{0}'".format(x.replace("'", "''")) for x in sorted(ROWS.values()))
    return {"pe": " WHERE COALESCE(reason, '') NOT IN ('{0}', {1})".format(WHOLE, listed),
            "perow": " WHERE reason IN ({0})".format(listed)}.get(cc, "")


def _aside(conn, cc, side):
    """Rows set aside against the cap."""
    return conn.execute("SELECT COUNT(*) FROM {0}{1}".format(side, _mine(cc))).fetchone()[0]


def _columns(conn, cc):
    table, keys, cols = SPEC[cc]
    have = {r[1] for r in conn.execute("PRAGMA table_info({0})".format(table))}
    if not have <= set(cols):
        raise Unknown("{0}: {1}".format(table, ", ".join(sorted(have - set(cols)))))
    return table, keys, cols


def _where(keys):
    return " AND ".join(k + "=?" for k in keys)


def _move_children(conn, cc, key, side="{0}", aside="{0}_set_aside"):
    """The rows under a moved key, whole, from `side` to `aside`."""
    for table, (_ddl, cols) in CHILDREN.get(cc, {}).items():
        have = {r[1] for r in conn.execute("PRAGMA table_info({0})".format(table))}
        if not have <= set(cols):
            raise Unknown("{0}: {1}".format(table, ", ".join(sorted(have - set(cols)))))
        src, dst = side.format(table), aside.format(table)
        n = conn.execute("INSERT INTO {0} ({1}) SELECT {1} FROM {2} WHERE division_key=?".format(
            dst, ", ".join(cols), src), key).rowcount
        if conn.execute("DELETE FROM {0} WHERE division_key=?".format(src), key).rowcount != n:
            raise RuntimeError("{0}: rows under {1} did not all move".format(src, key))


def move(conn, cc, today, cap=None, dry_run=False):
    """{table, before, after, found, moved, aside, cap}. All or nothing: over
    the cap (rows already aside included) nothing moves; a row count that does
    not add up rolls the move back."""
    ensure_schema(conn, cc)
    table, keys, cols = _columns(conn, cc)
    cap = APPROVED[cc] if cap is None else cap
    side = table + "_set_aside"
    found = FIND[cc](conn)
    before, aside = _count(conn, table), _aside(conn, cc, side)
    st = {"table": table, "before": before, "after": before, "found": len(found), "moved": 0,
          "aside": aside, "cap": cap, "over": len(found) + aside > cap}
    if dry_run or st["over"] or not found:
        return st
    conn.commit()
    try:
        for key, reason, kept in found:
            conn.execute(
                "INSERT INTO {0} ({1}, reason, set_aside_on, kept) SELECT {1}, ?, ?, ? FROM {2} "
                "WHERE {3}".format(side, ", ".join(cols), table, _where(keys)),
                (reason, today, kept) + key)
            _move_children(conn, cc, key)
            if cc == "pediv":
                _move_votes(conn, key[0], today)
            conn.execute("DELETE FROM {0} WHERE {1}".format(table, _where(keys)), key)
        after, now = _count(conn, table), _aside(conn, cc, side)
        if before - after != len(found) or now - aside != len(found):
            raise RuntimeError("{0}: {1} rows found, {2} left it, {3} arrived".format(
                table, len(found), before - after, now - aside))
    except Exception:
        conn.rollback()
        raise
    conn.commit()
    st.update(after=after, moved=len(found), aside=now)
    return st


def _move_votes(conn, key, today=None):
    """A Peru record's members' votes to pe_votes_set_aside (today given) or
    back from it, all of them or none."""
    ensure_schema(conn, "pe")
    cols = "division_key, name_raw, member_key, bancada, position, inferred"
    if today:
        n = conn.execute("INSERT INTO pe_votes_set_aside ({0}, reason, set_aside_on, kept) SELECT {0}, ?, ?, "
                         "name_raw FROM pe_votes WHERE division_key=?".format(cols), (WHOLE, today, key)).rowcount
        gone = conn.execute("DELETE FROM pe_votes WHERE division_key=?", (key,)).rowcount
    else:
        n = conn.execute("INSERT INTO pe_votes ({0}) SELECT {0} FROM pe_votes_set_aside WHERE division_key=? "
                         "AND reason=?".format(cols), (key, WHOLE)).rowcount
        gone = conn.execute("DELETE FROM pe_votes_set_aside WHERE division_key=? AND reason=?",
                            (key, WHOLE)).rowcount
    if n != gone:
        raise RuntimeError("pe_votes: the votes of {0} did not all move".format(key))


def restore(conn, cc):
    """Every row set aside, put back where its key is free. (back, left)."""
    ensure_schema(conn, cc)
    table, keys, cols = _columns(conn, cc)
    side = table + "_set_aside"
    back = left = 0
    mine = _mine(cc)        # a record's own votes come back with it (pediv), never alone
    for key in conn.execute("SELECT {0} FROM {1}{2}".format(", ".join(keys), side, mine)).fetchall():
        key = tuple(key)
        if conn.execute("SELECT 1 FROM {0} WHERE {1}".format(table, _where(keys)), key).fetchone():
            left += 1
            continue
        conn.execute("INSERT INTO {0} ({1}) SELECT {1} FROM {2} WHERE {3}".format(
            table, ", ".join(cols), side, _where(keys)), key)
        _move_children(conn, cc, key, "{0}_set_aside", "{0}")
        if cc == "pediv":
            _move_votes(conn, key[0])
        conn.execute("DELETE FROM {0} WHERE {1}".format(side, _where(keys)), key)
        back += 1
    conn.commit()
    return back, left
