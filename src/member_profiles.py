"""Member profiles for the new country editions, from the stores alone.

    from src import member_profiles as mp
    got = mp.build(conn, "pl", today)          # {'members': {...}, ...}
    mp.write(got, "profiles")                  # profiles/pl/*.md and index.md

    python3 tools/member_profiles.py pl        # the weekly step

Handover item 3 (docs/country-parity-handover.md): one profile per member
from the stores already collected, generalising the UK/DE/US profiles
(tools/de_profiles.py, src/us_profiles.py) to the countries built on 9-10
October 2026. Nothing here fetches, posts or DMs; it reads a store and writes
Markdown. The two fetches X6 needed are their own tools, run by their
country's weekly job before this step: tools/hr_party_history.py (Croatia's
transcripts) and tools/cl_senate_parties.py (Chile's senators, BCN).

WHAT A PROFILE HOLDS, all from the store, nothing personal:
  * identity: name as the source prints it, party, chamber, constituency or
    region, sitting or not where the source says, the source's own id;
  * party history WHERE THE SOURCE GIVES IT (Chile's militancias and the
    BCN's, Italy's Senate group spells, Croatia's transcript headings), and,
    where every vote record names the party at the vote, the parties the
    member was recorded under, first and last date;
  * every recorded position on a vote on our ground, verbatim (the record's
    own word: "Za", "AFIRMATIVO", "Dafür"), with the party at that vote and
    what that party claim rests on;
  * bills on our ground they authored or introduced, where the store links
    authors to members (by id, or by an exact name match);
  * questions on our ground they asked, where collected (Slovakia's
    interpellations, Uruguay's pedidos, Austria's Anfragen);
  * the debates on our ground they spoke in, where the edition's debate
    items name their speakers (Canada since 22 October 2026: DEBATES
    SPOKEN IN, below).

ON OUR GROUND IS THE EDITION'S CLASSIFICATION, not a second one. Votes are
taken from the country's own edition adapter (src/editions/<cc>.py, or
src/latam.py for the Latam countries) over the whole store, through the
same noise rules, mutes and session-judge scores the edition applies
(country_edition.gather, latam.country_items). A vote the edition would
leave out is not in a profile. Bills and questions use the same test the
adapters use: stored areas (migration matched but hidden, as everywhere) or
a watchlist key.

VERDICTS (20 October 2026, src/vote_verdicts.py). Which way a vote cut for
our side is a signed human judgement (config/<cc>_stance.yaml, 5CA) where a
reading is confirmed; elsewhere, since Christopher's "Apply scores for me
based on our settled positions. No human check needed.", an AUTOMATIC
verdict read from config/settled_positions.yaml by rules or the free
session judge. A recorded Yes or No on a vote with either is marked "with
us" or "against us" and tallied, and an automatic one says so on every line
("AUTOMATIC verdict ..., not signed off"). A DERIVED (X5) position is never
marked; a vote with neither shows the record only.

PARTY AT THE VOTE, three bases, always stated (X5, X6):
  * at_vote   the vote record names the party or group (PL, IT, CH, FR, ES,
              BR, AR, MX, SK, DO, SV, PE, HU, NL roll calls, and since 16
              October 2026 Canada's House and Senate, through the reader
              adapter src/editions/ca.py);
  * as_listed the record names no party; the party shown is the member
              list's, labelled "as listed, not party at the vote" (Croatia
              without a transcript sighting, Guatemala, Ecuador, Colombia,
              Belgium's group-when-stored, Chile's Senate before the BCN);
  * derived   the record names only the group (AT, PT, NL show of hands):
              each member's position is DERIVED from the group's vote by the
              store's own derived_member_positions (X5), labelled on every
              line, and never counted as a recorded position.
For Croatia and Chile the sourced history overrides the listed party where
it covers the vote's date, and says so on the line.

ATTENDANCE (additive, 11 October 2026, src/attendance.py): where the store
holds att_sittings rows (BR, FR, CL, NL, CO) each profile gains "Attendance":
each committee and the plenary, "attended N of M sittings" with the basis of
the count (a roll; a register of who was present, counted from the day the
member joined; or, for the Netherlands, who took part, never a roll); and,
where the stored votes list absences (IT, CH, PL, ES, AR, PE, DO, HU), the
plenary vote participation, labelled DERIVED with its basis. Attendance never
makes a profile on its own (has_record is unchanged).

MEMBER INTELLIGENCE (additive, 11 October 2026, src/member_intel.py): where
the store holds mi_groups / mi_interests rows for the country (BR, NL, CH,
PL, FR, IT, AT), each profile gains "Committees and groups" and "Declared
interests", flagged on our ground by the group's NAME through
config/member-intel-groups.yaml; a flagged membership counts as a record (a
profile is written for it); the index gains "Groups on our ground". Rows are
matched by the store key the source gave, else by the printed name through
the Roster (one listed member or none). Brazil's Spec has `party_line`: the
Câmara's orientação de bancada beside each position, the only published whip
line. Countries without those rows render exactly as before. France's
HATVP declarations (src/fr_hatvp.py, additive 11 October 2026) are interest
rows with a declaration date and a link: a profile shows "From the
declaration lodged with the HATVP on <date>; [the HATVP's page ...]" under
the table.

LENGTH OF SERVICE (additive, 11 October 2026, src/member_service.py): where
the store holds ms_periods / ms_party rows for the country, each profile
gains "Length of service" (serving since, earlier periods, terms, and what
the source covers; never more), the index a "Serving since" column, and
two corrections: a DERIVED position (X5: AT, PT, NL) is given only for a day
the member sat, by the group they were in on that day where the source dates
it (basis DERIVED_DAY), and an as-listed party (X6) becomes the party on the
day where a dated group spell covers it. Countries without those rows render
exactly as before.

PARTY LINE, DERIVED (additive, 19 October 2026, src/party_line.py, branch
country-member-records): the UK reads the whips per division; no parliament
here publishes one but Brazil. So for every other Spec the line is DERIVED
from the roll call: the side most of the party's Yes/No voters took on that
vote (parties of three or more, ties and the non-attached left out), for
recorded positions whose party is the party at the vote (Germany, whose
store keeps only the latest Fraktion, by the listed Fraktion: Spec
`listed_line`, labelled). Each vote row marks "against their party's
majority", the votes section counts with and against, and the index lists
the members who went against their party on our ground. A free vote looks
the same as a rebellion; the notes say so. Brazil keeps its published
orientação. Declared interests gained Germany's Nebentätigkeiten and
Canada's Ethics Commissioner registry the same day (src/member_intel.py,
src/member_registers.py), one source line each under the table; Germany's
co-signed Drucksachen (de_authorship, the EDM signatures' analogue) are its
authored items, its Anfragen its questions.

WORDS SINCE THE LAST VOTE (optional, additive, 11 October 2026,
src/country_since_vote.py): `build(..., since_vote=True)` (tools/member_profiles.py
--since-vote) gives each profile of NL, CH, AT, FR and BE (and, from 11 October
2026, HR, SK, PL and BR, whose speeches are now collected) a "Words since the
last vote" section: per area, the member's last recorded vote on it and what
they have said on it since, with excerpts. Drift is never named here (no
reads file is passed): every row reads "awaiting sign-off", "words not read"
or, for a group's vote (X5), "no drift named". Off by default; a country
without speeches, or a call without the flag, renders exactly as before.

THE EUROPEAN PARLIAMENT (21 October 2026, UK-parity package 12, branch
eu-profiles): the EU was the only edition without profiles. Its Spec reads
the MEP roster (eu_meps), each recorded roll-call position on our ground
(eu_votes) with the automatic verdicts (vote_verdicts) and the group ON THE
DAY from the EP's dated group memberships (member_service), the national
party (the same record's dated national-party memberships), questions
(eu_pqs), declared conflicts of interest (mi_interests 'eu-dci', the
member's own words) and, through the Spec's new `placement` hook, the
MEP's row of the EP's 5CA grid (briefs/eu-5ca.csv): "## 5CA placement"
on the profile and a 5CA column on the index. A Spec's `members` and
`extra` may now be a function of the store as well as SQL (the EU's
sitting test reads the service rows when they are there).

CANADA'S 5CA PLACEMENTS (22 October 2026, branch ca-stance-place): the
`placement` hook reads every federal sheet (data/5ca/ca-5ca-<chamber>-
<area>.csv, tools/ca_5ca.py, written earlier in the same weekly job) and
gives each member placed on one a "## 5CA placement" line per area, saying
which rest on SPEECH READINGS (the stance pass on their own words,
tools/ca_stance.py, signed off automatically since 9 November 2026) and
which on AUTOMATIC verdicts; the
index's 5CA column counts them. Matched by name within the sheet's chamber
(ca_members for the Commons, ca_senators for the Senate), one row to one
member or nothing.

SPECS. One `Spec` per country below, each a few SQL statements over that
country's own tables; adding a country is adding a Spec. Read-only on the
store.
"""

from __future__ import annotations

import dataclasses
import datetime
import glob
import json
import os
import re
import sqlite3
from typing import Callable, Optional

from src import run_cache  # noqa: E402
from src import country_edition as ce
from src import latam

ALL_TIME = "0000-00-00"
# Size, measured on the scoping stores (10 October 2026): every vote in full
# came to 143 MB of Markdown (France alone, 629 deputies by 1,221 votes, over
# 100 MB). A profile is a member's summary, not the vote record: the counts
# cover every vote, the table the latest MAX_VOTES_SHOWN, one row each; the
# full record stays in the store and the weekly editions. At 20 rows the 23
# scoping stores gave about 30 MB in 5,000 files (1.5 MB gzipped).
MAX_VOTES_SHOWN = 20
MAX_LINKED_SHOWN = 20
TITLE_CLIP = 140
SAMPLE_MARK = "SAMPLE PROFILE"
GENERATOR = "tools/member_profiles.py"

AT_VOTE = "at the vote, as the record names it"
DERIVED = "the group's vote, X5"
AS_LISTED = "as listed, not party at the vote, X6"
DERIVED_DAY = "the group's vote, X5, by the member's group on the day"
SPELL_ON_DAY = "on the day, from the source's dated group spells, X6"


# --- small helpers ------------------------------------------------------------------

def fold(text):
    from src.noise import fold as _fold
    return _fold(text or "")


def name_tokens(name):
    """A name as a set of folded words, titles ('Dr.', 'Mag.') and initials
    dropped: 'Auer Katrin, Mag.' and 'Katrin Auer' give the same set."""
    words = re.findall(r"[\w'-]+\.?", fold(name))
    return frozenset(w.strip("'-") for w in words
                     if not w.endswith(".") and len(w.strip("'-")) > 1)


def slug(text, n=60):
    s = re.sub(r"[^a-z0-9]+", "-", fold(text)).strip("-")
    return s[:n].strip("-") or "member"


def md(text):
    """Source text safe inside Markdown emphasis and tables, one line."""
    return ce.clean(text).replace("|", "/").replace("*", "∗").replace("_", "\\_")


def date_long(iso):
    try:
        return ce.long_date(ce.day(iso))
    except (TypeError, ValueError):
        return iso or "date not recorded"


def _rows(conn, sql, params=()):
    return ce.rows(conn, sql, params) if sql else []


def _json(raw):
    try:
        got = json.loads(raw) if isinstance(raw, str) else raw
    except (TypeError, ValueError):
        return None
    return got


# --- the member roster -------------------------------------------------------------

@dataclasses.dataclass
class Member:
    key: str
    name: str
    party: Optional[str] = None
    chamber: Optional[str] = None
    region: Optional[str] = None
    current: Optional[bool] = None
    extra: tuple = ()
    stub: bool = False                  # seen in a record only, not in the member list
    votes: list = dataclasses.field(default_factory=list)
    authored: list = dataclasses.field(default_factory=list)
    questions: list = dataclasses.field(default_factory=list)
    groups: list = dataclasses.field(default_factory=list)       # src/member_intel.py rows
    interests: list = dataclasses.field(default_factory=list)
    history: list = dataclasses.field(default_factory=list)      # (party, start, end, source)
    at_votes: list = dataclasses.field(default_factory=list)     # (party, first, last)
    service: object = None              # src/member_service.Service, where the store has one
    attendance: list = dataclasses.field(default_factory=list)   # src/attendance.py summary rows
    participation: Optional[dict] = None                         # derived plenary vote participation
    since_vote: list = dataclasses.field(default_factory=list)   # src/country_since_vote.py rows
    placement: Optional[dict] = None    # the country's 5CA row (the EU's briefs/eu-5ca.csv)
    debates: list = dataclasses.field(default_factory=list)      # DEBATES SPOKEN IN (Canada)
    # How the member is SHOWN, where that differs from the stored name
    # (senator_display): the stored name stays the key of the profile file and
    # of every name match, so only the words on the page change.
    display: Optional[str] = None
    style: Optional[str] = None         # the courtesy style a card heading carries ("The Honourable")

    @property
    def shown(self):
        """The name a page prints: the display form, else the stored name."""
        return self.display or self.name

    @property
    def styled(self):
        """The name with its courtesy style, for a heading: 'The Honourable Paula Simons'."""
        return "{0} {1}".format(self.style, self.shown) if self.style else self.shown


class Roster:
    """Members by key, and by name for records that print a name only.

    A name resolves only when exactly one member has it (folded), or exactly
    one has the same set of name words, or (for records that print a short
    form, El Salvador's "ADOLFO RIVAS" for "Adolfo Antonio Rivas Ramírez")
    exactly one member's name contains every word of a printed name of two
    words or more. Anything else is a stub member, shown under the name the
    record prints, never guessed onto a namesake."""

    def __init__(self, members):
        self.by_key = {m.key: m for m in members}
        self._full, self._tokens = {}, {}
        for m in members:
            for table, k in ((self._full, " ".join(fold(m.name).split())),
                             (self._tokens, name_tokens(m.name))):
                if k:
                    table[k] = None if k in table and table[k] != m.key else m.key
        self._listed = [(name_tokens(m.name), m.key) for m in members]
        self._short = {}

    def by_name(self, name):
        k = " ".join(fold(name).split())
        if k and self._full.get(k):
            return self._full[k]
        t = name_tokens(name)
        if len(t) < 2:
            return None
        if t in self._tokens:
            return self._tokens[t]
        if t not in self._short:
            hits = {key for toks, key in self._listed if t <= toks}
            self._short[t] = hits.pop() if len(hits) == 1 else None
        return self._short[t]

    def resolve(self, member_id=None, name=None, make_stub=True):
        if member_id is not None and str(member_id) in self.by_key:
            return self.by_key[str(member_id)]
        key = self.by_name(name) if name else None
        if key:
            return self.by_key[key]
        if not make_stub or not (name or member_id):
            return None
        stub_key = "name:" + slug(name or str(member_id), 80)
        if stub_key not in self.by_key:
            self.by_key[stub_key] = Member(stub_key, ce.clean(name) or str(member_id), stub=True)
        return self.by_key[stub_key]


# --- party spells ------------------------------------------------------------------

def spell_on(spells, date):
    """(party, source) of the spell covering an ISO date, or None."""
    d = ce.day(date)
    for party, start, end, source in spells or ():
        if (start or "") <= d and (not end or d <= end):
            return party, source
    return None


def sightings_to_spells(rows):
    """[(party, first, last, n)] from dated (date, party) sightings, merging
    consecutive sightings of one party."""
    out = []
    for date, party in sorted(rows):
        if out and out[-1][0] == party:
            out[-1][2] = date
            out[-1][3] += 1
        else:
            out.append([party, date, date, 1])
    return [tuple(s) for s in out]


def sighted_party(spells, date):
    """The party seen in debate around a date: inside a spell, or between two
    spells of the same party. None when the sightings disagree or are absent."""
    d = ce.day(date)
    before = after = None
    for party, first, last, _n in spells or ():
        if first <= d <= last:
            return party
        if last < d:
            before = party
        elif first > d and after is None:
            after = party
    return before if before is not None and before == after else None


# --- the country specs -------------------------------------------------------------

@dataclasses.dataclass
class Spec:
    cc: str
    members: str                         # SQL: key, name, party, chamber, region, current
    positions: object                    # SQL (one '?': the division) or fn(conn, key)
    basis: str = "at_vote"               # 'at_vote' | 'as_listed' | 'derived'
    listed_label: str = AS_LISTED        # how an as-listed party is labelled
    party_note: str = ""                 # the profile's line on what party means here
    vote_parties: Optional[str] = None   # SQL: member_id, name, party, first, last
    history: Optional[Callable] = None   # fn(conn) -> {member_key: [(party, start, end, source)]}
    party_at: Optional[Callable] = None  # fn(ctx, member, date, recorded) -> (party, label) or None
    authored: Optional[Callable] = None  # fn(conn, wl) -> [dict]
    questions: Optional[Callable] = None
    group_labels: Optional[str] = None   # SQL: code, label (France's organe refs)
    extra: Optional[str] = None          # SQL: key, label, value (shown under identity)
    notes: tuple = ()                    # extra lines for the profile's notes
    vote_note: Optional[Callable] = None # fn(vote) -> a short note for its table row
    position_words: Optional[dict] = None  # a source's position CODES, spelt out beside them
    party_line: Optional[Callable] = None  # fn(conn) -> fn(division, party) -> (bloc, orientation)
    listed_line: bool = False            # derive the party line from the as-listed party (DE)
    placement: Optional[Callable] = None # fn(conn, roster) -> ({member_key: row}, meta) (EU 5CA)


def sql_positions(sql):
    """fn(conn, division_key) -> [{member_id, name, party, position, derived}]
    from a statement returning member_id, name, party, position, and optionally
    a fifth column true when the position was not read but derived (Peru's
    pe_votes.inferred, 10 December 2026: shown with an asterisk)."""
    def run(conn, key):
        return [{"member_id": r[0], "name": r[1], "party": r[2], "position": r[3],
                 "derived": bool(r[4]) if len(r) > 4 else False} for r in _rows(conn, sql, (key,))]
    return run


def _pe_positions(conn, key):
    """Peru: as sql_positions, with `linked` true where the member was inferred
    as the one absent from the vote who fits a partly printed name
    (pe_votes_inferred_links, Chris 18 December 2026: linked, flagged)."""
    if _rows(conn, "SELECT name FROM sqlite_master WHERE name = 'pe_votes_inferred_links'"):
        got = _rows(conn, "SELECT v.member_key, v.name_raw, v.bancada, v.position, v.inferred, "
                          "l.rule FROM pe_votes v LEFT JOIN pe_votes_inferred_links l "
                          "ON l.division_key = v.division_key AND l.name_raw = v.name_raw "
                          "AND l.member_key = v.member_key WHERE v.division_key = ?", (key,))
    else:                                     # a store from before the links table
        got = [tuple(r) + (None,) for r in _rows(
            conn, "SELECT member_key, name_raw, bancada, position, inferred FROM pe_votes "
                  "WHERE division_key = ?", (key,))]
    return [{"member_id": r[0], "name": r[1], "party": r[2], "position": r[3],
             "derived": bool(r[4]), "linked": bool(r[5])} for r in got]


def _pe_note(v):
    if v.get("linked"):
        return ("member INFERRED: the name is only partly printed; the one member missing "
                "from this vote whose name fits it")
    return None


# Peru's printed codes, spelt out (COM, 18 December 2026: away on committee
# business, printed CO; never scored as a vote cast).
PE_POSITIONS = {"SI": "sí", "NO": "no", "ABST": "abstención", "SR": "sin respuesta",
                "AUS": "ausente", "LO": "licencia oficial", "LE": "licencia por enfermedad",
                "LP": "licencia personal", "LV": "licencia", "SUS": "suspendido",
                "PRES": "presidencia", "COM": "en comisión, away on committee business"}


def store_derived(module):
    """The store's own X5 derivation (src/<cc>_store.derived_member_positions)."""
    def run(conn, key):
        import importlib
        mod = importlib.import_module("src.{0}_store".format(module))
        conn.row_factory = None
        try:
            got = mod.derived_member_positions(conn, key)
        except sqlite3.OperationalError:
            got = []
        finally:
            conn.row_factory = sqlite3.Row
        return [dict(g, member_id=g.get("member_id")) for g in got]
    return run


def _authored_rows(conn, wl, sql, ids=None, names=None, role="author", url=None):
    """Bills on our ground with their authors, one dict per (bill, author).
    `ids(row)` gives member ids, `names(row)` printed names."""
    out = []
    for r in _rows(conn, sql):
        watched = str(r["key"]) in wl
        if not ce.on_ground(r["areas"], watched):
            continue
        base = {"key": str(r["key"]), "date": ce.day(r["date"]), "title": r["title"],
                "areas": ce.areas_of(r["areas"]), "tier": r["tier"], "watched": watched,
                "url": url(r) if url else None,
                "role": role(r) if callable(role) else role}
        for i in (ids(r) if ids else []) or []:
            out.append(dict(base, member_id=str(i), name=None))
        for n in (names(r) if names else []) or []:
            out.append(dict(base, member_id=None, name=n))
    return out


def json_list(col):
    def get(r):
        got = _json(r[col])
        return [str(x) for x in got if x] if isinstance(got, list) else []
    return get


def split_names(col, seps=r";|\n"):
    def get(r):
        raw = r[col] or ""
        got = _json(raw) if raw.strip().startswith("[") else None
        if isinstance(got, list):
            return [str(x) for x in got if x]
        return [p.strip() for p in re.split(seps, raw) if p.strip()]
    return get


# Country-specific pieces, kept beside their spec.

def _cl_history(conn):
    out = {}
    for mk, party, name, start, end in _rows(
            conn, "SELECT member_key, party, party_name, start, end FROM cl_party_spells "
                  "ORDER BY member_key, start"):
        src = "the BCN's militancies" if mk.startswith("S-") else "the Cámara's militancias"
        label = party if (party == name or not name) else "{0} ({1})".format(party, name)
        out.setdefault(mk, []).append((label, start, end, src))
    return out


def _cl_party_at(ctx, m, date, recorded):
    if m.key.startswith("D-"):
        if recorded:
            return recorded, "on the day, from the Cámara's militancias"
        return None, "no militancia covers the day"
    got = spell_on(ctx["history"].get(m.key), date)
    if got:
        return got[0].split(" (")[0], "on the day, from the BCN's party history, X6"
    return recorded or m.party, "as listed when the vote was collected, not party at the vote, X6"


def _it_history(conn):
    out = {}
    for key, groups in _rows(conn, "SELECT member_key, groups FROM it_members "
                                   "WHERE groups IS NOT NULL"):
        for g in _json(groups) or []:
            if isinstance(g, dict) and g.get("grp"):
                out.setdefault(key, []).append((g["grp"], g.get("from"), g.get("to"),
                                                "the Senate's group spells"))
    return out


def _hr_history(conn):
    rows = {}
    for slug_, date, party in _rows(conn, "SELECT slug, date, party FROM hr_party_seen"):
        rows.setdefault(slug_, []).append((date, party))
    out = {}
    for k, sightings in rows.items():
        out[k] = [(p, a, b, "the Sabor's transcripts, seen in debate {0} time(s)".format(n))
                  for p, a, b, n in sightings_to_spells(sightings)]
    return out


def _hr_party_at(ctx, m, date, recorded):
    spells = [(p, a, b, 0) for p, a, b, _s in ctx["history"].get(m.key) or ()]
    seen = sighted_party(spells, date)
    if seen:
        return seen, "seen in debate around the vote, from the Sabor's transcripts, X6"
    return recorded or m.party, ("as listed when the vote was collected, not party at the "
                                 "vote, X6")


def _hr_note(v):
    """Croatia: on a conclusion not to accept a bill, "for" was to reject it."""
    t = v.get("takeaway") or ""
    if "conclusion NOT to accept" in t:
        return "question put: a conclusion not to accept the bill, so 'for' was to reject it"
    if "has not been read" in t:
        return "question put not read yet"
    return None


def _pt_authored(conn, wl):
    from src.editions import pt
    return _authored_rows(
        conn, wl, "SELECT i.ini_key AS key, i.entered AS date, i.title, i.areas, i.tier, "
                  "i.ini_id, a.cad_id FROM pt_authors a JOIN pt_initiatives i USING (ini_key)",
        ids=lambda r: [r["cad_id"]], role="author", url=lambda r: pt.ini_url(r["ini_id"]))


def _at_items(conn, wl, questions):
    from src.editions import at
    test = "LIKE '%Anfrage%'" if questions else "NOT LIKE '%Anfrage%'"
    return _authored_rows(
        conn, wl, "SELECT item_key AS key, introduced AS date, title, areas, tier, persons, "
                  "art_long FROM at_items WHERE persons IS NOT NULL AND persons != '[]' "
                  "AND COALESCE(art_long, '') " + test,
        ids=json_list("persons"),
        role=lambda r: "named on the item ({0})".format(ce.clean(r["art_long"]) or "item"),
        url=lambda r: at.item_url(r["key"]))


def _fr_authored(conn, wl):
    from src.editions import fr
    return _authored_rows(
        conn, wl, "SELECT dossier_ref AS key, last_act_at AS date, title, areas, tier, "
                  "initiator, an_path FROM fr_dossiers WHERE initiator IS NOT NULL",
        ids=lambda r: [r["initiator"]], role="first author (initiator of the dossier)",
        url=lambda r: fr.dossier_url(r["key"], r["an_path"]))


def _be_authored(conn, wl):
    from src.editions import be

    def ids(r):
        got = _json(r["authors"]) or []
        return [a[0] for a in got if isinstance(a, list) and a and a[0]]

    def names(r):
        got = _json(r["authors"]) or []
        return [a[1] for a in got if isinstance(a, list) and len(a) > 1 and not a[0] and a[1]]
    return _authored_rows(
        conn, wl, "SELECT dossier_key AS key, deposited AS date, "
                  "COALESCE(title_fr, title_nl) AS title, areas, NULL AS tier, authors "
                  "FROM be_dossiers WHERE authors IS NOT NULL AND authors != '[]'",
        ids=ids, names=names, role="author", url=lambda r: be.dossier_url(r["key"]))


def _ch_authored(conn, wl):
    from src.editions import ch
    return _authored_rows(
        conn, wl, "SELECT short_number AS key, submission_date AS date, "
                  "COALESCE(title_de, title_fr) AS title, areas, tier, submitted_by, "
                  "business_id FROM ch_businesses WHERE COALESCE(submitted_by, '') != ''",
        names=lambda r: [r["submitted_by"]], role="submitted by",
        url=lambda r: ch.business_url(r["business_id"]))


def _names_authored(sql, col, role="author"):
    def run(conn, wl):
        return _authored_rows(conn, wl, sql, names=split_names(col), role=role)
    return run


def _sk_questions(conn, wl):
    return _authored_rows(
        conn, wl, "SELECT 'int:' || int_id AS key, submitted AS date, subject AS title, "
                  "areas, tier, questioner, addressee FROM sk_interpellations",
        names=lambda r: [r["questioner"]],
        role=lambda r: "interpellation to {0}".format(ce.clean(r["addressee"]) or "?"))


def _hu_strip_party(r):
    """hu_papers' submitters, '["Dr. Bárándy Gergely (MSZP)"]', as names."""
    return [re.sub(r"\s*\([^()]*\)\s*$", "", n).strip()
            for n in split_names("submitters")(r) if n]


HU_QUESTION_KINDS = ("K", "I", "A")
HU_QUESTION_WORDS = {"K": "written question", "I": "interpellation", "A": "urgent question"}


def _hu_question_role(r):
    return HU_QUESTION_WORDS.get(r["kind"], "question")


def _hu_questions(conn, wl):
    """Hungary's questions (15 December 2026): the sitting term's from hu_papers
    (submitters by name), earlier terms' from hu_past_papers (by member id,
    the W-API's p_azon, keyed 'term:K/123' so no two terms share a key)."""
    kinds = ", ".join("'{0}'".format(k) for k in HU_QUESTION_KINDS)
    out = _authored_rows(
        conn, wl, "SELECT paper_key AS key, submitted_on AS date, title, areas, tier, kind, "
                  "submitters FROM hu_papers WHERE kind IN ({0})".format(kinds),
        names=_hu_strip_party, role=_hu_question_role)
    if _rows(conn, "SELECT name FROM sqlite_master WHERE name = 'hu_past_papers'"):
        out += _authored_rows(
            conn, {}, "SELECT term || ':' || paper_key AS key, submitted_on AS date, title, areas, "
                      "tier, kind, submitter_ids FROM hu_past_papers WHERE kind IN ({0})".format(kinds),
            ids=json_list("submitter_ids"), role=_hu_question_role)
    return out


def _hu_authored(conn, wl):
    """Earlier terms' bills and resolutions (hu_past_papers kinds T and H), by member id."""
    if not _rows(conn, "SELECT name FROM sqlite_master WHERE name = 'hu_past_papers'"):
        return []
    return _authored_rows(
        conn, {}, "SELECT term || ':' || paper_key AS key, submitted_on AS date, title, areas, tier, "
                  "submitter_ids FROM hu_past_papers WHERE kind IN ('T', 'H')",
        ids=json_list("submitter_ids"))


def _uy_questions(conn, wl):
    return _authored_rows(
        conn, wl, "SELECT question_key AS key, date, tema AS title, areas, tier, autores, "
                  "organismo, url_oficio FROM uy_questions",
        names=split_names("autores", r";|\n| y |, (?=[A-ZÁÉÍÓÚÑ][a-záéíóúñ])"),
        role=lambda r: "pedido de informes to {0}".format(ce.clean(r["organismo"]) or "?"),
        url=lambda r: r["url_oficio"])


def _br_party_line(conn):
    """Brazil's orientação de bancada (br_orientations): fn(division, party)
    -> (bloc, orientation) for the party itself or a federation naming it
    ('Fdr PT-PCdoB-PV' for PT). The Câmara's truncated bloc names ('Bl
    UniPpFdrPsdbCid...') name no party exactly and are never matched."""
    table = {}
    for div, bloc, orientation in _rows(conn, "SELECT division_key, bloc, orientation "
                                              "FROM br_orientations"):
        table.setdefault(div, []).append((bloc, orientation))

    def lookup(div, party):
        if not party:
            return None
        p = fold(party)
        rows = table.get(div) or ()
        for bloc, orientation in rows:
            if fold(bloc) == p:
                return bloc, orientation
        for bloc, orientation in rows:
            if fold(bloc).startswith("fdr ") and p in re.split(r"[-/ ]+", fold(bloc)[4:]):
                return bloc, orientation
        return None
    return lookup


def party_line_mark(v):
    """'party line: Não' (with the federation's name when it was the federation's)."""
    pl = v.get("party_line")
    if not pl:
        return None
    bloc, orientation = pl
    whose = "" if fold(bloc) == fold(v.get("party")) else " ({0})".format(md(bloc))
    return "party line{0}: {1}".format(whose, md(orientation))


def party_line_counts(votes):
    """{'followed': n, 'differed': n, 'free vote': n, 'other': n} over the votes
    that carry an orientation; a position is compared only when both it and the
    orientation are one of Sim / Não / Abstenção / Obstrução."""
    comparable = {"sim", "nao", "abstencao", "obstrucao"}
    out = {}
    for v in votes:
        pl = v.get("party_line")
        if not pl:
            continue
        o, p = fold(pl[1]), fold(v["position"])
        if o == "liberado":
            k = "free vote"
        elif o in comparable and p in comparable:
            k = "followed" if o == p else "differed"
        else:
            k = "other"
        out[k] = out.get(k, 0) + 1
    return out


def party_line_counts_derived(votes):
    """{'with': n, 'against': n} over the votes with a derived party line."""
    from src import party_line as pl
    return pl.counts(votes)


DE_AUTHORSHIP_ROLE = {"signers": "co-signed (the signature block)",
                      "cover": "named on the cover with the Fraktion",
                      "activity": "named by DIP"}


def _de_authorship(arts, verb):
    """Germany (19 October 2026, the UK's EDM signatures' analogue): the
    Drucksachen of this Bundestag on our ground a member put their name to
    (de_authorship: the signature block of a group motion or bill, the cover
    line of a Fraktion paper, or DIP's own list), joined to the Vorgang's
    stored areas; a Vorgang the judge scored 0 is left out. Names resolve
    through the Roster (one listed member or none)."""
    marks = ",".join("'{0}'".format(a) for a in arts)

    def run(conn, wl):
        return _authored_rows(
            conn, wl, "SELECT a.vorgang_id AS key, COALESCE(a.datum, v.datum) AS date, "
                      "COALESCE(v.titel, a.titel) AS title, v.areas, v.tier, a.author, a.art, "
                      "a.source FROM de_authorship a JOIN de_vorgaenge v USING (vorgang_id) "
                      "WHERE a.wahlperiode = '21' AND a.art IN ({0}) AND (v.triage_score IS "
                      "NULL OR v.triage_score != 0)".format(marks),
            names=lambda r: [r["author"]],
            role=lambda r: "{0}: {1}".format(r["art"], DE_AUTHORSHIP_ROLE.get(r["source"], verb)),
            url=lambda r: "https://dip.bundestag.de/vorgang/-/{0}".format(r["key"]))
    return run


def _ca_authored(conn, wl):
    """Canada: bills on our ground with the sponsor's PersonId (LEGISinfo's
    detail record; tools/ca_rollcalls.fill_sponsors), House members only."""
    from src.editions import ca
    return _authored_rows(
        conn, wl, "SELECT bill_key AS key, introduced_at AS date, COALESCE(short_title, "
                  "long_title) AS title, areas, tier, sponsor_person_id, parliament, session, "
                  "number FROM ca_bills WHERE sponsor_person_id IS NOT NULL",
        ids=lambda r: [r["sponsor_person_id"]], role="sponsor",
        url=lambda r: ca.bill_url(r["parliament"], r["session"], r["number"]))


# The European Parliament (21 October 2026, UK-parity package 12, branch
# eu-profiles): the EU was the only edition without member profiles. MEPs
# are eu_meps (the EP open data's term-10 roster, with the country and the
# current political group from tools/eu_meps_enrich.py); every recorded
# position on a roll call on our ground (eu_votes) through the reader adapter
# src/editions/eu.py. The roll call names no group, so the group shown is the
# MEP's group ON THE DAY from the EP's dated group memberships
# (src/member_service.py, source eu-ep-meps), else the current group, as
# listed (X6). The national party is the EP's own dated NATIONAL_POLITICAL_
# GROUP membership (the same record, since 21 October 2026). Sitting means
# an open term-10 seat in that record; an MEP not read there yet is "not
# known". The 5CA placement is the published grid's (briefs/eu-5ca.csv,
# tools/make_eu_5ca.py), matched by name and country.

def _has_table(conn, name):
    return bool(_rows(conn, "SELECT 1 FROM sqlite_master WHERE type IN ('table', 'view') AND name=?", (name,)))


def _eu_members(conn):
    """key, name, group, chamber, country, sitting: sitting is True with an
    open term-10 EP seat in the service rows, False with only closed ones,
    None for an MEP the service source has not read."""
    seats = {}
    if _has_table(conn, "ms_periods"):
        for key, end in _rows(conn, "SELECT member_key, end FROM ms_periods WHERE cc='eu' AND "
                                    "chamber='EP' AND term='10'"):
            seats[str(key)] = seats.get(str(key), False) or end is None
    out = []
    for r in _rows(conn, "SELECT person_id, name, group_label, country FROM eu_meps"):
        out.append((r[0], r[1], r[2], "European Parliament", r[3], seats.get(str(r[0]))))
    return out


def _eu_extra(conn):
    """The national party now (an open spell), from the EP's own record."""
    if not _has_table(conn, "ms_party"):
        return []
    got = {}
    for key, party, start in _rows(conn, "SELECT member_key, party, start FROM ms_party WHERE "
                                         "cc='eu' AND kind='party' AND end IS NULL "
                                         "ORDER BY start"):
        got[str(key)] = party
    return [(k, "National party", v) for k, v in sorted(got.items())]


def _eu_questions(conn, wl):
    """MEPs' written, priority and oral questions on our ground (eu_pqs,
    keyed by the asker's EP person id), as the edition lists them: an
    unwatched question the EU judge scored 0 is left out."""
    from src.editions import eu
    cols = {r[1] for r in _rows(conn, "PRAGMA table_info(eu_pqs)")}
    score = "triage_score" if "triage_score" in cols else "NULL"
    rows = _authored_rows(
        conn, wl, "SELECT identifier AS key, date, title, areas, tier, asker, {0} AS score "
                  "FROM eu_pqs WHERE asker IS NOT NULL".format(score),
        ids=lambda r: [r["asker"]] if r["score"] != 0 or str(r["key"]) in wl else [],
        role=lambda r: eu.PQ_KIND.get((r["key"] or "?")[:1], "Question").lower(),
        url=lambda r: eu.PQ_PAGE.format(r["key"]))
    return rows


EU_5CA = os.path.join(ce.ROOT, "briefs", "eu-5ca.csv")


def _eu_placement(conn, ros, path=None):
    """({member key: {column, comments, automatic}}, {evidence, path}) from
    the EP's 5CA grid (briefs/eu-5ca.csv), matched by the name and country
    eu_meps gives (the grid is built from them): one row to one MEP, or
    nothing. ({}, None) without the sheet."""
    import csv
    path = path or EU_5CA
    if not os.path.exists(path):
        return {}, None
    by = {}
    for key, name, country in _rows(conn, "SELECT person_id, name, country FROM eu_meps"):
        k = (" ".join((name or "").split()), (country or "").strip())
        by[k] = None if k in by else str(key)
    csv.field_size_limit(1 << 24)
    out, evidence = {}, None
    with open(path, encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        evidence = next((f for f in reader.fieldnames or [] if f.startswith("Evidence")), None)
        for r in reader:
            who = " ".join((r.get("Decision-Maker") or "").split())
            automatic = who.endswith("[AUTOMATIC]")
            speech = who.endswith("[SPEECH READING]")      # 23 October 2026, src/stance_pass.py
            name = re.sub(r"\s*\[[A-Z ]+\]$", "", who).strip()
            key = by.get((name, (r.get("Country") or "").strip()))
            if key and key in ros.by_key:
                out[key] = {"column": (r.get("Column") or "").strip(),
                            "comments": ce.clean(r.get("Comments")), "automatic": automatic,
                            "speech": speech}
    signed = 0
    if evidence:
        body = evidence.split(":", 1)[-1]
        body = re.sub(r";?\s*plus \d+ AUTOMATIC verdict\(s\), not signed off\s*$", "", body)
        signed = len([x for x in re.split(r"\);\s*", body) if x.strip()])
    auto = re.search(r"plus (\d+) AUTOMATIC", evidence or "")
    return out, {"path": os.path.relpath(path, ce.ROOT), "signed": signed,
                 "automatic": int(auto.group(1)) if auto else 0}


CA_5CA = os.path.join(ce.ROOT, "data", "5ca")
CA_CHAMBERS = {"commons": ("House of Commons", "SELECT person_id, name FROM ca_members"),
               "senate": ("Senate", "SELECT person_id, name FROM ca_senators")}
CA_TAGS = re.compile(r"(\s*\[(?:FORMER|AUTOMATIC|SPEECH READING)\])+\s*$")


def _ca_placement(conn, ros, sheet_dir=None):
    """({member key: {areas: [...]}}, meta) from Canada's federal 5CA sheets
    (data/5ca/ca-5ca-<chamber>-<slug>.csv, tools/ca_5ca.py). An area is
    listed when the member is placed there (any column but 0) or a speech
    reading put them at 0. ({}, None) without a sheet."""
    import csv
    from src import intel
    sheet_dir = sheet_dir or CA_5CA
    paths = sorted(glob.glob(os.path.join(sheet_dir, "ca-5ca-*.csv")))
    if not paths:
        return {}, None
    try:
        names = intel.area_names(os.path.join(ce.ROOT, "config", "taxonomy.yaml"))
    except Exception:                                   # noqa: BLE001 - the slug stands in
        names = {}
    by_slug = {n.lower().replace(" ", "-").replace(",", ""): n for n in names.values()}
    keys = {}
    for chamber, (_, sql) in CA_CHAMBERS.items():
        by = {}
        for key, name in _rows(conn, sql):
            k = " ".join((name or "").split())
            by[k] = None if k in by else str(key)
        keys[chamber] = by
    csv.field_size_limit(1 << 24)
    out, meta = {}, {"path": os.path.relpath(sheet_dir, ce.ROOT) + "/ca-5ca-*.csv",
                     "sheets": len(paths), "speech": 0, "automatic": 0, "multi": True}
    for path in paths:
        m = re.match(r"ca-5ca-(commons|senate)-(.+)\.csv$", os.path.basename(path))
        if not m:
            continue
        chamber, slug = m.groups()
        with open(path, encoding="utf-8", newline="") as fh:
            for r in csv.DictReader(fh):
                who = " ".join((r.get("Decision-Maker") or "").split())
                column = next((c for c in ("++", "+", "0", "-", "--") if (r.get(c) or "").strip() == "1"), None)
                if not column:
                    continue                    # the Totals row and the notes under it
                speech = "[SPEECH READING]" in who
                automatic = "[AUTOMATIC]" in who
                if column == "0" and not speech:
                    continue
                key = keys[chamber].get(CA_TAGS.sub("", who).split(" (")[0].strip())
                if not key or key not in ros.by_key:
                    continue
                out.setdefault(key, {"areas": []})["areas"].append({
                    "area": by_slug.get(slug, slug.replace("-", " ")),
                    "chamber": CA_CHAMBERS[chamber][0], "column": column,
                    "based_on": (r.get("Based on") or "").strip(),
                    "confidence": (r.get("Confidence") or "").strip(),
                    "speech": speech, "automatic": automatic})
                meta["speech"] += speech
                meta["automatic"] += automatic
    return out, meta


SHEET_TAGS = re.compile(r"(\s*\[(?:FORMER|AUTOMATIC|SPEECH READING|DERIVED)\])+\s*$")


def _sheet_placement(cc):
    """fn(conn, roster) -> ({member key: {areas: [...]}}, meta) from a new
    country's 5CA sheets (data/5ca/<cc>-5ca-<chamber>-<area>.csv,
    src/country5ca.py), as _ca_placement reads Canada's (23 October 2026).
    Matched by the name the sheet prints, folded, to exactly one member of
    the profiles' roster, or nothing."""
    def run(conn, ros, sheet_dir=None):
        import csv
        from src import country5ca as c5
        from src import readings5ca as r5
        from src.latam import AREA_LABELS
        sheet_dir = sheet_dir or CA_5CA
        paths = sorted(glob.glob(os.path.join(sheet_dir, "{0}-5ca-*.csv".format(cc))))
        if not paths:
            return {}, None
        slugs = sorted(((r5.slug(n), n) for n in AREA_LABELS.values()), key=lambda p: -len(p[0]))
        spec = c5.SPECS.get(cc)
        chamber_names = {r5.slug(str(k)): v for k, v in ((spec.chambers or {}).items() if spec else ())}
        by = {}
        for m in ros.by_key.values():
            k = c5.fold(m.name)
            by[k] = None if k in by else m.key
        csv.field_size_limit(1 << 24)
        out, meta = {}, {"path": os.path.relpath(sheet_dir, ce.ROOT) + "/{0}-5ca-*.csv".format(cc),
                         "sheets": len(paths), "speech": 0, "automatic": 0, "multi": True}
        for path in paths:
            base = os.path.basename(path)[len(cc) + 5:-4]
            hit = next(((sl, n) for sl, n in slugs if base.endswith("-" + sl)), None)
            if not hit:
                continue
            chamber = base[:-(len(hit[0]) + 1)]
            with open(path, encoding="utf-8", newline="") as fh:
                for r in csv.DictReader(fh):
                    who = " ".join((r.get("Decision-Maker") or "").split())
                    column = next((c for c in ("++", "+", "0", "-", "--")
                                   if (r.get(c) or "").strip() == "1"), None)
                    if not column:
                        continue
                    speech = "[SPEECH READING]" in who
                    automatic = "[AUTOMATIC]" in who
                    if column == "0" and not speech:
                        continue
                    key = by.get(c5.fold(SHEET_TAGS.sub("", who).split(" (")[0].strip()))
                    if not key or key not in ros.by_key:
                        continue
                    out.setdefault(key, {"areas": []})["areas"].append({
                        "area": hit[1], "chamber": chamber_names.get(chamber, chamber),
                        "column": column, "based_on": (r.get("Based on") or "").strip(),
                        "confidence": (r.get("Confidence") or "").strip(),
                        "speech": speech, "automatic": automatic})
                    meta["speech"] += speech
                    meta["automatic"] += automatic
        return out, meta
    return run


AS_LISTED_ROSTER = "as listed on the member roster, not party at the vote, X6"


# The Senate's recognized groups by their full names (22 October 2026: the
# card showed "PSG"). The Senate's vote pages print the initials; the profiles
# and the vote page say the name, as sencanada.ca does on a senator's page.
CA_SENATE_GROUPS = (("ISG", "Independent Senators Group"), ("CSG", "Canadian Senators Group"),
                    ("PSG", "Progressive Senate Group"), ("C", "Conservative Party of Canada"),
                    ("GRO", "Government Representative Office"), ("Lib.", "Senate Liberal Caucus"))


# Senators' names (22 October 2026, found building the Canadian 5CA page,
# #358): the Senate's vote pages and its senator list print 'Simons, Paula',
# and ca_senators.name keeps that form, which the profile file names
# (filename) and every name match (the 5CA sheets, member_cards.fold) are
# built on. The Senate itself SHOWS a senator as 'The Honourable Paula
# Simons' (sencanada.ca's senator pages), so the pages print 'Paula Simons'
# in lists and 'The Honourable Paula Simons' where the UK card prints a
# member's title. Display only: nothing stored, keyed or filed is renamed.
CA_SENATOR_STYLE = "The Honourable"


def senator_display(name):
    """'Simons, Paula' -> 'Paula Simons'; a name with no comma is returned as it is."""
    name = " ".join(str(name or "").split())
    if name.count(",") != 1:
        return name
    surname, given = (x.strip() for x in name.split(","))
    return "{0} {1}".format(given, surname).strip() if given and surname else name


def _ca_group(column):
    """SQL: the column with the Senate's group initials spelled out."""
    return "CASE {0} {1} ELSE {0} END".format(column, " ".join(
        "WHEN '{0}' THEN '{1}'".format(a, b) for a, b in CA_SENATE_GROUPS))

SPECS = {
    "pl": Spec(
        "pl", "SELECT mp_key, name, club, 'Sejm', district, active FROM pl_members",
        sql_positions("SELECT v.mp_key, m.name, v.club, v.position FROM pl_votes v LEFT JOIN "
                      "pl_members m USING (mp_key) WHERE v.division_key = ?"),
        vote_parties="SELECT v.mp_key, NULL, v.club, MIN(d.voted_at), MAX(d.voted_at) FROM "
                     "pl_votes v JOIN pl_divisions d USING (division_key) GROUP BY 1, 3",
        party_note="The club the Sejm's vote record names at each vote."),
    "it": Spec(
        # One profile per person (src/it_people.py, 13 December 2026): a
        # deputy's keys of several legislatures read as their person_key.
        "it", "SELECT member_key, name, grp, chamber, NULL, CASE WHEN member_key LIKE 'CD:%' "
              "AND last_seen < date('now', '-400 days') THEN 0 END FROM it_members "
              "WHERE person_key IS NULL OR person_key = member_key",
        sql_positions("SELECT COALESCE(m.person_key, v.member_key), COALESCE(p.name, m.name), v.grp, "
                      "v.position FROM it_votes v LEFT JOIN it_members m USING (member_key) "
                      "LEFT JOIN it_members p ON p.member_key = m.person_key WHERE v.division_key = ?"),
        vote_parties="SELECT COALESCE(m.person_key, v.member_key), NULL, v.grp, MIN(d.date), "
                     "MAX(d.date) FROM it_votes v JOIN it_divisions d USING (division_key) "
                     "LEFT JOIN it_members m USING (member_key) WHERE v.grp IS NOT NULL "
                     "GROUP BY 1, 3",
        history=_it_history,
        party_note="The group the vote record names at each vote; the Senate's group spells "
                   "where dati.senato.it gives them."),
    "ch": Spec(
        "ch", "SELECT person_number, first_name || ' ' || last_name, party, council, "
              "COALESCE(canton_name, canton), active FROM ch_members",
        sql_positions("SELECT v.person_number, m.first_name || ' ' || m.last_name, v.parl_group, "
                      "v.position FROM ch_votes v LEFT JOIN ch_members m USING (person_number) "
                      "WHERE v.division_key = ?"),
        vote_parties="SELECT v.person_number, NULL, v.parl_group, MIN(d.date), MAX(d.date) FROM "
                     "ch_votes v JOIN ch_divisions d USING (division_key) GROUP BY 1, 3",
        extra="SELECT person_number, 'Parliamentary group (latest)', parl_group FROM ch_members",
        authored=_ch_authored,
        party_note="Party is the member's party; the vote record names the parliamentary "
                   "group (Fraktion) at each vote, which is what each vote line shows."),
    "fr": Spec(
        "fr", "SELECT acteur_ref, name, group_ref, chamber, TRIM(COALESCE(department, '') || "
              "CASE WHEN constituency IS NOT NULL THEN ', circonscription ' || constituency "
              "ELSE '' END), current FROM fr_members",
        sql_positions("SELECT v.acteur_ref, m.name, v.group_ref, v.position FROM fr_votes v "
                      "LEFT JOIN fr_members m USING (acteur_ref) WHERE v.division_key = ?"),
        vote_parties="SELECT v.acteur_ref, NULL, v.group_ref, MIN(d.date), MAX(d.date) FROM "
                     "fr_votes v JOIN fr_divisions d USING (division_key) GROUP BY 1, 3",
        group_labels="SELECT organe_ref, COALESCE(abbr, label) FROM fr_groups",
        authored=_fr_authored,
        party_note="The political group the scrutin names at each vote."),
    "es": Spec(
        "es", "SELECT name, name, grupo, 'Congreso de los Diputados', circunscripcion, "
              "baja IS NULL, MAX(legislature) FROM es_members GROUP BY name",
        sql_positions("SELECT NULL, name, grupo, position FROM es_votes WHERE division_key = ?"),
        vote_parties="SELECT NULL, v.name, v.grupo, MIN(d.date), MAX(d.date) FROM es_votes v "
                     "JOIN es_divisions d USING (division_key) GROUP BY 2, 3",
        extra="SELECT name, 'Electoral list', formacion, MAX(legislature) FROM es_members "
              "GROUP BY name",
        party_note="The parliamentary group the vote file names at each vote."),
    "nl": Spec(
        "nl", "SELECT persoon_id, name, fractie, 'Tweede Kamer', NULL, NULL FROM nl_members",
        store_derived("nl"), basis="derived",
        party_note="Most Tweede Kamer votes are by show of hands, one position per fractie; "
                   "those member positions are DERIVED (X5), given to every member the store "
                   "lists under that fractie by their latest fractie. Roll calls record each "
                   "member and are shown as recorded."),
    "be": Spec(
        "be", "SELECT member_key, name, party_group, 'Chambre / Kamer', NULL, current "
              "FROM be_members UNION ALL SELECT senator_key, name, party, 'Sénat / Senaat', "
              "designation, current FROM be_senators",
        sql_positions("SELECT member_key, member_name, group_seen, position FROM be_votes "
                      "WHERE division_key = ?"),
        basis="as_listed",
        listed_label="the member's group when the vote was stored, not party at the vote, X6",
        authored=_be_authored,
        party_note="The Chamber's vote lists print names only; the group shown is the "
                   "member's group when the vote was stored. Senators (stored since 28 "
                   "October 2026) carry the party the Dutch Wikipedia's list of the 2024-2029 "
                   "Senate prints, as listed; the Senate's own site refuses programs, and its "
                   "rare votes are not read."),
    # Germany (16 October 2026, branch de-ca-gaps): the Bundestag's current
    # members, every recorded position on a vote on our ground through the
    # reader adapter src/editions/de.py. abgeordnetenwatch names the Fraktion
    # at each vote, but the store keeps only the member's latest (de_members),
    # so the party shown is as listed (X6). Committee seats from the
    # Bundestag's own committee pages (src/member_intel.fetch_de).
    "de": Spec(
        "de", "SELECT person_id, name, REPLACE(party, char(173), ''), 'Bundestag', CASE WHEN "
              "instr(constituency, ' (Bundestag') > 0 THEN substr(constituency, 1, "
              "instr(constituency, ' (Bundestag') - 1) ELSE constituency END, "
              "sitting FROM de_members WHERE parliament = '5' AND legislature = (SELECT "
              "MAX(CAST(legislature AS INTEGER)) FROM de_members WHERE parliament = '5')",
        # The current term's mandates only: a mandate id is per term, so a
        # vote of an earlier Bundestag would make a profile for every member
        # of that term (1,259 of them on 16 October 2026).
        sql_positions("SELECT v.person_id, m.name, REPLACE(m.party, char(173), ''), v.position "
                      "FROM de_votes v JOIN de_members m USING (person_id) "
                      "WHERE v.vote_id = ? AND m.parliament = '5' AND m.legislature = (SELECT "
                      "MAX(CAST(legislature AS INTEGER)) FROM de_members WHERE parliament = '5')"),
        basis="as_listed",
        listed_label="the Fraktion at the member's latest recorded vote, X6",
        # No whip is published: the party line is derived from each roll
        # call by the listed Fraktion (de_votes keeps no party), 19 October 2026.
        listed_line=True,
        authored=_de_authorship(("Antrag", "Gesetzentwurf", "Entschließungsantrag",
                                 "Änderungsantrag"), "author"),
        questions=_de_authorship(("Kleine Anfrage", "Große Anfrage", "Schriftliche Frage",
                                  "Mündliche Frage"), "asked"),
        extra="SELECT person_id, 'Seat won', mandate_won FROM de_members WHERE parliament = '5' "
              "UNION ALL SELECT person_id, 'Electoral list', CASE WHEN instr(electoral_list, "
              "' (Bundestag') > 0 THEN substr(electoral_list, 1, instr(electoral_list, "
              "' (Bundestag') - 1) ELSE electoral_list END FROM de_members WHERE parliament = '5'",
        party_note="abgeordnetenwatch names each member's Fraktion at every vote; the store "
                   "keeps the latest one, so a vote line shows that Fraktion, labelled as "
                   "listed (X6). Positions are abgeordnetenwatch's codes (yes, no, abstain, "
                   "no_show). This term's votes only: abgeordnetenwatch gives a member a new "
                   "mandate id each term."),
    "at": Spec(
        "at", "SELECT pad, name, klub, chamber, TRIM(COALESCE(wahlkreis, '') || CASE WHEN "
              "bundesland IS NOT NULL THEN ' (' || bundesland || ')' ELSE '' END), NULL "
              "FROM at_members",
        store_derived("at"), basis="derived",
        authored=lambda conn, wl: _at_items(conn, wl, False),
        questions=lambda conn, wl: _at_items(conn, wl, True),
        party_note="The Nationalrat and Bundesrat record only each Klub's vote: every member "
                   "position here is DERIVED from it (X5), by the member's latest Klub.",
        # 23 October 2026: Chris, 'source the data where we are short'.
        notes=("Declared interests: the Parliament's own list under § 6 of the "
               "Unvereinbarkeits- und Transparenz-Gesetz (§ 9 BezBegrBVG): leading positions "
               "in companies, other paid activities, leading honorary positions and the yearly "
               "income category, as the member reported them (parlament.gv.at).",)),
    "pt": Spec(
        "pt", "SELECT cad_id, name, party, 'Assembleia da República', circle, "
              "situation LIKE 'Efetiv%' FROM pt_members",
        store_derived("pt"), basis="derived",
        authored=_pt_authored,
        party_note="Portugal votes by group: a deputy is named only when they broke from it. "
                   "Named positions are recorded facts; every other position is DERIVED from "
                   "the group's vote (X5), by the deputy's latest group, sitting deputies only."),
    "sk": Spec(
        "sk", "SELECT mp_id, name, club, 'Národná rada', region, NULL FROM sk_members",
        sql_positions("SELECT v.mp_id, m.name, v.club, v.position FROM sk_votes v LEFT JOIN "
                      "sk_members m USING (mp_id) WHERE v.voting_id = ?"),
        vote_parties="SELECT v.mp_id, NULL, v.club, MIN(d.date), MAX(d.date) FROM sk_votes v "
                     "JOIN sk_divisions d USING (voting_id) WHERE v.club IS NOT NULL "
                     "GROUP BY 1, 3",
        extra="SELECT mp_id, 'Elected on the list of', party FROM sk_members",
        questions=_sk_questions,
        position_words={"Z": "za", "P": "proti", "?": "zdržal sa", "N": "nehlasoval",
                        "0": "neprítomný"},
        party_note="The club the vote page groups each member under (no club: independent). "
                   "Positions are the Národná rada's codes, with its word beside each.",
        # 27 October 2026: Chris, "build the Zenodo readers". CC BY 4.0 asks
        # for the credit wherever the rows appear (sk_divisions.positions_src
        # 'zenodo:...'; sk_speeches 'svkcorp/...').
        notes=("Positions on votes from 2010 to 2024 that the Národná rada's own pages were not "
               "read for: Vladimír Müller, National Council of Slovak Republic Parliamentary "
               "Voting Dataset (2002 - 2024), Zenodo, doi:10.5281/zenodo.18818472, CC BY 4.0, "
               "each vote stored only where its totals agree with the Národná rada's open data. "
               "Speeches of 2010 to 2023: SVKCorp, Michal Mochtak, Zenodo "
               "doi:10.5281/zenodo.7020474, CC BY 4.0, and SloPal (NaiveNeuron), CC BY 4.0.",)),
    "hr": Spec(
        "hr", "SELECT slug, name, party, 'Hrvatski sabor', constituency, "
              "mandate = 'Aktivan' FROM hr_members",
        sql_positions("SELECT v.slug, m.name, v.party_seen, v.position FROM hr_votes v "
                      "LEFT JOIN hr_members m USING (slug) WHERE v.division_key = ?"),
        basis="as_listed", history=_hr_history, party_at=_hr_party_at, vote_note=_hr_note,
        party_note="The Sabor's vote service prints no party. Where the plenary transcripts "
                   "show the member speaking for a party on both sides of a vote's date, that "
                   "party is shown and said to come from the transcripts; otherwise the party "
                   "is the member list's when the vote was collected, as listed, not party at "
                   "the vote (X6). On a conclusion not to accept a bill, 'for' was a vote to "
                   "reject it (each vote line says what was put)."),
    "hu": Spec(
        "hu", "SELECT member_id, name, faction, 'Országgyűlés', TRIM(COALESCE(county, '') || "
              "CASE WHEN constituency_no IS NOT NULL THEN ' ' || constituency_no ELSE '' END), "
              "current FROM hu_members",
        sql_positions("SELECT member_id, name, faction, position FROM hu_votes "
                      "WHERE vote_ts = ?"),
        vote_parties="SELECT v.member_id, NULL, v.faction, MIN(d.date), MAX(d.date) FROM "
                     "hu_votes v JOIN hu_divisions d USING (vote_ts) GROUP BY 1, 3",
        party_note="The faction the vote record names at each vote, from the Országgyűlés's own "
                   "record (its W-API, since 20 October 2026; karzat's open data before it where "
                   "the W-API has not replaced a row).",
        authored=_hu_authored, questions=_hu_questions),
    "br": Spec(
        "br", "SELECT member_key, name, party, chamber, uf, in_office FROM br_members",
        sql_positions("SELECT v.member_key, m.name, v.party, v.position FROM br_votes v "
                      "LEFT JOIN br_members m USING (member_key) WHERE v.division_key = ?"),
        vote_parties="SELECT v.member_key, NULL, v.party, MIN(d.date), MAX(d.date) FROM br_votes "
                     "v JOIN br_divisions d USING (division_key) GROUP BY 1, 3",
        party_line=_br_party_line,
        party_note="The party the vote record names at each vote. Beside each Câmara "
                   "position, the orientation the party (or its federation) gave for that "
                   "vote, as the Câmara publishes it (orientação de bancada): the only whip "
                   "line any of these parliaments publishes."),
    "ar": Spec(
        "ar", "SELECT member_key, name, bloc, chamber, province, current FROM ar_members",
        sql_positions("SELECT v.member_key, m.name, v.bloc, v.position FROM ar_votes v "
                      "LEFT JOIN ar_members m USING (member_key) WHERE v.division_key = ?"),
        vote_parties="SELECT v.member_key, NULL, v.bloc, MIN(d.date), MAX(d.date) FROM ar_votes "
                     "v JOIN ar_divisions d USING (division_key) GROUP BY 1, 3",
        authored=_names_authored("SELECT exp_key AS key, published AS date, title, areas, tier, "
                                 "author FROM ar_bills WHERE author IS NOT NULL", "author"),
        party_note="The bloc the Senate's acta names at each vote. Diputados votes are not "
                   "collected (the chamber's site answers from nowhere we can reach)."),
    "mx": Spec(
        "mx", "SELECT member_key, name, party, 'Cámara de Diputados', TRIM(COALESCE(entidad, '') "
              "|| CASE WHEN distrito IS NOT NULL THEN ', ' || distrito ELSE '' END), NULL "
              "FROM mx_members UNION ALL SELECT member_key, name, party, 'Senado', NULL, NULL "
              "FROM mx_sen_members",
        sql_positions("SELECT v.member_key, m.name, v.party, v.position FROM mx_votes v "
                      "LEFT JOIN mx_members m USING (member_key) WHERE v.division_key = ?1 "
                      "UNION ALL SELECT v.member_key, m.name, v.party, v.position FROM mx_sen_votes v "
                      "LEFT JOIN mx_sen_members m USING (member_key) WHERE v.division_key = ?1"),
        vote_parties="SELECT v.member_key, NULL, v.party, MIN(d.date), MAX(d.date) FROM mx_votes "
                     "v JOIN mx_divisions d USING (division_key) GROUP BY 1, 3 UNION ALL "
                     "SELECT v.member_key, NULL, v.party, MIN(d.date), MAX(d.date) FROM mx_sen_votes "
                     "v JOIN mx_sen_divisions d USING (division_key) GROUP BY 1, 3",
        party_note="The party the vote table names at each vote (SITL for deputies, Gobernación's "
                   "SIL for senators). A Senate vote marked * has one senator's vote unknown (SIL's "
                   "list one short of its tally; the names listed trusted). Initiatives name their "
                   "presenter in a sentence, not linked to a member: authorship is not shown."),
    "cl": Spec(
        "cl", "SELECT member_key, name, party, chamber, TRIM(COALESCE(district, '') || CASE "
              "WHEN region IS NOT NULL THEN ' (' || region || ')' ELSE '' END), NULL "
              "FROM cl_members",
        sql_positions("SELECT v.member_key, m.name, v.party, v.position FROM cl_votes v "
                      "LEFT JOIN cl_members m USING (member_key) WHERE v.division_key = ?"),
        basis="at_vote", history=_cl_history, party_at=_cl_party_at,
        authored=_names_authored("SELECT boletin AS key, introduced AS date, title, areas, tier, "
                                 "authors FROM cl_bills WHERE authors IS NOT NULL AND "
                                 "authors != '[]'", "authors"),
        party_note="Deputies: the party on the day, from the Cámara's militancias. Senators: "
                   "the party on the day from the BCN's party history where it covers the "
                   "vote (X6), otherwise the party when the vote was collected, as listed."),
    "pe": Spec(
        "pe", "SELECT member_key, name, bancada, chamber, district, status = 'en-ejercicio' "
              "FROM pe_members",
        _pe_positions, vote_note=_pe_note, position_words=PE_POSITIONS,
        vote_parties="SELECT v.member_key, v.name_raw, v.bancada, MIN(d.date), MAX(d.date) FROM "
                     "pe_votes v JOIN pe_divisions d USING (division_key) GROUP BY 1, 2, 3",
        extra="SELECT member_key, 'Party', party FROM pe_members",
        authored=_names_authored("SELECT bill_key AS key, presented AS date, title, areas, tier, "
                                 "authors FROM pe_bills WHERE authors IS NOT NULL AND "
                                 "authors != '[]'", "authors"),
        party_note="The bancada the vote PDF names at each vote."),
    "ec": Spec(
        "ec", "SELECT r.name_key, r.name, r.party, 'Asamblea Nacional', r.constituency, NULL "
              "FROM ec_roster r UNION ALL SELECT m.name_key, m.name, NULL, 'Asamblea Nacional', "
              "NULL, NULL FROM ec_members m WHERE m.name_key NOT IN "
              "(SELECT name_key FROM ec_roster)",
        sql_positions("SELECT name_key, name, NULL, position FROM ec_votes "
                      "WHERE division_key = ?"),
        basis="as_listed", listed_label=AS_LISTED_ROSTER,
        party_note="The vote service prints no party; the party shown is the Asamblea's "
                   "current roster's, as listed, not party at the vote."),
    "do": Spec(
        "do", "SELECT member_key, name, party, role, TRIM(COALESCE(province, '') || CASE WHEN "
              "constituency IS NOT NULL THEN ', ' || constituency ELSE '' END), NULL "
              "FROM do_members",
        sql_positions("SELECT member_key, name, party, COALESCE(label, position) FROM do_votes "
                      "WHERE division_key = ?"),
        vote_parties="SELECT v.member_key, NULL, v.party, MIN(d.date), MAX(d.date) FROM do_votes "
                     "v JOIN do_divisions d USING (division_key) GROUP BY 1, 3",
        party_note="The party (siglas) the SIL's vote record names at each vote."),
    "sv": Spec(
        "sv", "SELECT member_id, name, party, 'Asamblea Legislativa', department, NULL "
              "FROM sv_members",
        sql_positions("SELECT NULL, name, party, position FROM sv_votes WHERE division_key = ?"
                      " AND division_key IN (SELECT division_key FROM sv_divisions WHERE positions > 0)"),
        vote_parties="SELECT NULL, v.name, v.party, MIN(d.date), MAX(d.date) FROM sv_votes v "
                     "JOIN sv_divisions d USING (division_key) WHERE d.positions > 0 GROUP BY 2, 3",
        extra="SELECT member_id, 'Seat', cargo FROM sv_members",
        party_note="The party the vote PDF names at each vote. The PDFs print names only, "
                   "matched to the member list by name (a short form such as 'ADOLFO RIVAS' only "
                   "when exactly one listed member's name contains it); a name that matches no "
                   "one, or more than one, is shown as printed, as are former deputies."),
    "gt": Spec(
        "gt", "SELECT name_key, name, bloque, 'Congreso de la República', distrito, NULL "
              "FROM gt_members",
        sql_positions("SELECT name_key, name, NULL, position FROM gt_votes "
                      "WHERE division_key = ?"),
        basis="as_listed", listed_label=AS_LISTED,
        party_note="The vote pages print no bloc, and the per-vote PDFs that might are closed "
                   "to robots: the bloc shown is the member's current one, as listed, not "
                   "party at the vote (X6, GT4)."),
    "co": Spec(
        "co", "SELECT member_key, name, party, chamber, department, NULL FROM co_members",
        sql_positions("SELECT member_key, NULL, NULL, position FROM co_votes "
                      "WHERE division_key = ?"),
        basis="as_listed", listed_label=AS_LISTED_ROSTER,
        authored=_names_authored("SELECT bill_key AS key, filed_at AS date, "
                                 "COALESCE(nickname, title) AS title, areas, tier, authors "
                                 "FROM co_bills WHERE COALESCE(authors, '') != ''", "authors"),
        party_note="Colombia's vote files print no party; the party shown is the member "
                   "list's latest, as listed, not party at the vote."),
    # Canada (16 October 2026): the House and the Senate, from the Canada
    # weekly's store through src/editions/ca.py (a reader adapter; the
    # Canada edition itself stays tools/ca_monitor.py). Senators' keys are
    # 'senator-<id>', never a House PersonId.
    "ca": Spec(
        "ca", "SELECT person_id, name, party, 'House of Commons', TRIM(COALESCE(constituency, "
              "'') || CASE WHEN province IS NOT NULL THEN ' (' || province || ')' ELSE '' END), "
              "sitting FROM ca_members UNION ALL SELECT person_id, name, " + _ca_group("affiliation") + ", 'Senate', "
              "province, NULL FROM ca_senators",
        sql_positions("SELECT v.person_id, COALESCE(m.name, s.name), "
                      + _ca_group("v.party") + ", v.position "
                      "FROM ca_votes v LEFT JOIN ca_members m ON m.person_id = v.person_id "
                      "LEFT JOIN ca_senators s ON s.person_id = v.person_id "
                      "WHERE v.division_key = ?"),
        vote_parties="SELECT v.person_id, NULL, " + _ca_group("v.party") + ", MIN(d.date), MAX(d.date) "
                     "FROM ca_votes v JOIN ca_divisions d USING (division_key) GROUP BY 1, 3",
        authored=_ca_authored, placement=_ca_placement,
        notes=("5CA placement: the federal 5CA sheets (data/5ca/ca-5ca-*.csv, tools/ca_5ca.py), "
               "matched by name within the chamber. A column comes first from votes and bill "
               "sponsorships a named person signed off (config/ca_stance.yaml); where none "
               "places the member, from SPEECH READINGS, the free session judge's reading of "
               "their own speeches and written questions (tools/ca_stance.py), signed off "
               "automatically on Chris's instruction (9 November 2026), marked so; and only then from AUTOMATIC verdicts from our settled positions, "
               "at + or - only, marked so.",),
        party_note="The caucus the House of Commons prints for each member on the recorded division "
                   "itself, and for senators the affiliation the Senate's vote page names (its "
                   "recognized group by its full name): "
                   "party at the vote. Paired members place nobody."),
    "eu": Spec(
        "eu", _eu_members,
        sql_positions("SELECT v.person_id, m.name, NULL, v.position FROM eu_votes v "
                      "LEFT JOIN eu_meps m USING (person_id) WHERE v.vote_id = ?"),
        basis="as_listed",
        listed_label="the MEP's current political group, as listed, not party at the vote, X6",
        extra=_eu_extra, questions=_eu_questions, placement=_eu_placement,
        party_note="The European Parliament's roll calls record each MEP's vote but name no "
                   "group. The political group shown at a vote is the MEP's group on that day, "
                   "from the EP's own dated group memberships (open data); where those are not "
                   "read yet, the current group, as listed, not the group at the vote (X6). "
                   "The national party is the EP's own record of the party the MEP sits for. "
                   "Positions are the EP's codes: favor, against, abstention.",
        notes=("5CA placement: the EP's 5CA grid (briefs/eu-5ca.csv, tools/make_eu_5ca.py), "
               "matched by name and country. A column comes from the roll calls on our ground "
               "a named person signed off; an MEP who attended none is placed at + or - only "
               "by AUTOMATIC verdicts from our settled positions, marked so, never ++ or --.",
               "Declared conflicts of interest: the declarations of awareness of a conflict "
               "of interest that MEPs make as rapporteur, shadow rapporteur, chair or "
               "delegation officer (Code of Conduct, Article 3), the Member's own words, from "
               "the EP Open Data API. The Declarations of private interests are only on "
               "www.europarl.europa.eu, behind a bot check we do not work around: not read.",
               "Committee seats: each MEP's current seats (member, substitute, chair, "
               "vice-chair) from the EP's own record of the MEP (open data; src/member_service.py, "
               "source eu-ep-committees), committees named by the EP's acronym and its English "
               "name.")),
    "uy": Spec(
        "uy", "SELECT name, name, party, chamber, departamento, NULL FROM uy_members",
        None, basis="as_listed", listed_label="as listed on the member roster",
        questions=_uy_questions,
        party_note="Uruguay publishes no member-level votes we can reach (the Parliament's "
                   "main site refuses us): profiles hold questions only."),
}

# THE NEW COUNTRIES' 5CA PLACEMENTS (23 October 2026: Chris, "Do whatever
# else is possible for parity"; branch stance-pass): Canada's "## 5CA
# placement" for every edition whose sheets src/country5ca.py writes
# (data/5ca/<cc>-5ca-<chamber>-<area>.csv), saying which rows rest on the
# stance pass's SPEECH READINGS (src/stance_pass.py, automatic, not signed
# off) and which on AUTOMATIC verdicts. Nothing changes for a country with no
# sheet.
SHEET_PLACEMENT = ("fr", "es", "it", "pt", "nl", "be", "at", "ch", "pl", "sk", "hr", "hu", "br",
                   "ar", "mx", "pe")
for _cc in SHEET_PLACEMENT:
    if _cc in SPECS and SPECS[_cc].placement is None:
        SPECS[_cc] = dataclasses.replace(
            SPECS[_cc], placement=_sheet_placement(_cc),
            notes=tuple(SPECS[_cc].notes) + (
                "5CA placement: the country's 5CA sheets (data/5ca/{0}-5ca-*.csv, src/country5ca.py), "
                "from votes a named person signed off; where none places the member, from SPEECH "
                "READINGS, the free session judge's reading of their own speeches and questions "
                "(src/stance_pass.py), and then from AUTOMATIC verdicts, neither signed off.".format(_cc),))

COUNTRIES = tuple(SPECS)

# The source's chamber codes, in words (anything else is shown as stored).
CHAMBERS = {
    "cl": {"camara": "Cámara de Diputadas y Diputados", "senado": "Senado"},
    "it": {"camera": "Camera dei deputati", "senato": "Senato della Repubblica"},
    "br": {"camara": "Câmara dos Deputados", "senado": "Senado Federal"},
    "ar": {"senado": "Senado", "diputados": "Cámara de Diputados"},
    "pe": {"senado": "Senado", "diputados": "Cámara de Diputados"},
    "co": {"camara": "Cámara de Representantes", "senado": "Senado"},
    "at": {"NR": "Nationalrat", "BR": "Bundesrat"},
    "ch": {"NR": "Nationalrat", "SR": "Ständerat", "BR": "Federal Council"},
    "fr": {"an": "Assemblée nationale"},
    "uy": {"representantes": "Cámara de Representantes", "senadores": "Cámara de Senadores"},
}


# --- building ------------------------------------------------------------------------

def country_name(cc):
    if cc in latam.NAMES and not os.path.exists(edition_module(cc)):
        return latam.NAMES[cc]
    return ce.adapter(cc).name


def edition_module(cc):
    return os.path.join(ce.ROOT, "src", "editions", "{0}.py".format(cc))


def watchlist(cc, config_dir=None):
    if os.path.exists(edition_module(cc)):
        return ce.watchlist_of(ce.adapter(cc), config_dir)
    return latam.watchlist(cc, config_dir)


@run_cache.cached("member_profiles.edition_items", row_factory=sqlite3.Row)
def edition_items(conn, cc, today, config_dir=None):
    """The edition's items over the whole store: the country's adapter,
    noise rules, mutes and session-judge scores, exactly as an edition."""
    conn.row_factory = sqlite3.Row
    if os.path.exists(edition_module(cc)):
        return ce.gather(conn, ce.adapter(cc), ALL_TIME, today, config_dir)
    return latam.country_items(conn, cc, ALL_TIME, today, ledger={"moves": []},
                               config_dir=config_dir)


def vote_items(conn, cc, today, config_dir=None, got=None):
    """The edition's vote items over the whole store (edition_items)."""
    got = edition_items(conn, cc, today, config_dir) if got is None else got
    return [it for it in got if it["kind"] == "vote"]


# DEBATES SPOKEN IN (22 October 2026, branch ca-debates-link). The UK card
# lists what a member said on our ground beside their votes ("spoke in N
# debates", each linked to Hansard). An edition whose debate items name who
# spoke by store key (the item's `speakers`; Canada's, src/editions/ca.py
# DEBATES: House and Senate floor debates per day, committee meetings) gives
# each member a "Debates on our ground they spoke in" section: the debate,
# where, the date and the link to the official record, newest first, the
# latest MAX_LINKED_SHOWN in the table. These are the edition's own debates
# (its classification, noise rules and the session judge's cut), never a
# second reading; a speech is activity, not a stance, and no text is shown.
# A member's debates are a record on our ground (has_record), as a question
# is: a senator who spoke on assisted dying but has cast no tracked vote now
# has a profile.

def debates_of(items):
    """{member key: [debate row]} from the edition's debate items that name
    their speakers by key."""
    out = {}
    for it in items:
        if it.get("kind") != "speech" or not it.get("speakers"):
            continue
        for sp in it["speakers"]:
            if sp.get("key"):
                out.setdefault(str(sp["key"]), []).append({
                    "key": it["key"], "date": it.get("date"), "title": it.get("title"), "url": it.get("url"),
                    "where": it.get("chamber"), "speeches": sp.get("speeches"),
                    # The areas of their own speeches there, else the debate's.
                    "areas": sp.get("areas") or it.get("areas") or []})
    return out


def _query(conn, q):
    """A Spec's SQL, or its function of the store (the EU's)."""
    return q(conn) if callable(q) else _rows(conn, q)


def roster(conn, spec):
    out = []
    for r in _query(conn, spec.members):
        if r[0] is None:
            continue
        cur = r[5]
        chamber = ce.clean(r[3]) or None
        chamber = CHAMBERS.get(spec.cc, {}).get(chamber, chamber)
        out.append(Member(str(r[0]), ce.clean(r[1]) or str(r[0]), ce.clean(r[2]) or None,
                          chamber, ce.clean(r[4]) or None,
                          None if cur is None else bool(cur)))
    if spec.cc == "ca":
        for m in out:
            if m.key.startswith("senator-"):
                m.display, m.style = senator_display(m.name), CA_SENATOR_STYLE
    ros = Roster(out)
    if spec.extra:
        for key, label, value, *_ in _query(conn, spec.extra):
            m = ros.by_key.get(str(key))
            if m and ce.clean(value):
                m.extra = m.extra + ((label, ce.clean(value)),)
    return ros


def build(conn, cc, today, config_dir=None, since_vote=False):
    """Every member's profile data for one country. Read-only. `since_vote`
    adds the optional "Words since the last vote" rows (src/country_since_vote.py)."""
    spec = SPECS[cc]
    conn.row_factory = sqlite3.Row
    ros = roster(conn, spec)
    labels = {str(a): b for a, b in _rows(conn, spec.group_labels)} if spec.group_labels else {}
    history = spec.history(conn) if spec.history else {}
    service = service_context(conn, cc, ros)
    ctx = {"history": history, "labels": labels, "service": service["by_member"]}
    for m in ros.by_key.values():
        m.party = labels.get(str(m.party), m.party) if m.party else m.party
        m.service = service["by_member"].get(m.key)
    for key, spells in history.items():
        m = ros.by_key.get(key)
        if m:
            m.history = spells
    wl = watchlist(cc, config_dir)
    unresolved = unmatched = 0
    got = edition_items(conn, cc, today, config_dir) if spec.positions else []
    items = vote_items(conn, cc, today, config_dir, got)
    for key, rows_ in debates_of(got).items():
        m = ros.by_key.get(key)
        if m is not None:
            m.debates = sorted(rows_, key=lambda r: (r["date"] or "", r["key"]), reverse=True)
    verdicts = verdicts_of(conn, cc, config_dir) if items else {}
    for it in items:
        div = it.get("division") or it["key"]
        div_rows = []
        for p in positions_of(conn, spec, div, service):
            m = ros.resolve(p.get("member_id"), p.get("name"))
            if m is None:
                continue
            if m.stub:
                unresolved += 1
            recorded = labels.get(str(p.get("party")), p.get("party"))
            party, basis = party_of(spec, ctx, m, it["date"], ce.clean(recorded) or None,
                                    p.get("derived"), p.get("basis"))
            v = {
                "date": it["date"], "title": it["title"], "key": it["key"], "division": div,
                "position": ce.clean(p.get("position")) or "(no position recorded)",
                "party": party, "basis": basis, "derived": bool(p.get("derived")),
                "linked": bool(p.get("linked")),
                "areas": it["areas"], "tier": it["tier"], "watched": it["watched"],
                "url": it["url"], "takeaway": it.get("takeaway"), "own": it.get("own"),
                "group_title": it.get("group_title"), "judge": it.get("judge"),
                "judge_why": it.get("judge_why"), "meaning": it.get("meaning")}
            m.votes.append(v)
            div_rows.append(v)
        attach_derived_line(spec, div_rows)
        attach_verdict(spec, div_rows, verdicts.get(str(div)))
    if spec.vote_parties:
        for mid, name, party, first, last in _rows(conn, spec.vote_parties):
            m = ros.resolve(mid, name, make_stub=False)
            if m and party:
                m.at_votes.append((labels.get(str(party), party), ce.day(first), ce.day(last)))
    line = spec.party_line(conn) if spec.party_line else None
    if line:
        for m in ros.by_key.values():
            for v in m.votes:
                v["party_line"] = line(v["division"], v["party"])
    for field_, fn in (("authored", spec.authored), ("questions", spec.questions)):
        for row in (fn(conn, wl) if fn else []):
            m = ros.resolve(row.get("member_id"), row.get("name"), make_stub=False)
            if m is None:
                unmatched += 1
                continue
            getattr(m, field_).append(row)
    for m in ros.by_key.values():
        m.votes.sort(key=lambda v: (v["date"], v["key"]), reverse=True)
        for lst in (m.authored, m.questions):
            lst.sort(key=lambda v: (v["date"] or "", v["key"]), reverse=True)
        m.at_votes.sort(key=lambda p: (p[1] or "", p[0]))
    intel = attach_intel(conn, cc, ros, config_dir)
    placement = None
    if spec.placement:
        rows, placement = spec.placement(conn, ros)
        for key, row in rows.items():
            ros.by_key[key].placement = row
        if placement is not None:
            placement["placed"] = len(rows)
    attendance = attach_attendance(conn, cc, ros, today)
    since = attach_since_vote(conn, cc, ros, config_dir) if since_vote else None
    # 'the European Union' reads 'the the European Union edition' in the notes.
    name = re.sub(r"^the\s+", "", country_name(cc))
    return {"cc": cc, "since_vote": since, "name": name, "today": today, "spec": spec,
            "intel": intel, "service": service, "attendance": attendance, "placement": placement,
            "members": ros.by_key, "votes": len(items), "unresolved": unresolved,
            "unmatched": unmatched,
            "attribution": attribution(conn, cc)}


def party_of(spec, ctx, m, date, recorded, derived, row_basis=None):
    if derived:
        from src import member_service as ms
        return recorded, (DERIVED_DAY if row_basis == ms.DERIVED_ON_DAY else DERIVED)
    if spec.party_at:
        got = spec.party_at(ctx, m, date, recorded)
        if got:
            return got
    if spec.basis == "at_vote" and recorded:
        return recorded, AT_VOTE
    if spec.basis == "derived" and recorded:
        return recorded, AT_VOTE
    # X6: a dated group spell covering the day beats the listed party.
    s = (ctx.get("service") or {}).get(m.key)
    g = s.group_on(date) if s is not None else None
    if g is not None:
        return g["party"], SPELL_ON_DAY
    if spec.basis == "derived":
        return m.party, spec.listed_label
    return recorded or m.party, spec.listed_label


def line_basis_ok(spec, basis):
    """True when a vote's party claim may carry a derived party line: the
    party at the vote (the record's, or a sourced history or dated spell on
    the day); for a Spec with `listed_line`, the as-listed party too."""
    b = basis or ""
    if b == AT_VOTE or b.startswith("on the day"):
        return True
    return bool(spec.listed_line) and b == spec.listed_label


def attach_derived_line(spec, rows):
    """The party line DERIVED from one division's roll call (src/party_line.py)
    onto each vote dict: `derived_line` 'with' or 'against' the majority of
    the member's party, `party_majority` 'yea' or 'nay'. Not for a country
    with a published whip line (Brazil), never for a derived (X5) position."""
    if spec.party_line or not rows:
        return
    from src import party_line as pl
    side = pl.side_for(spec.cc)
    counted = [v for v in rows if not v["derived"] and v["party"]
               and line_basis_ok(spec, v["basis"])]
    line = pl.majorities([(id(v), v["party"], v["position"]) for v in counted], side)
    for v in counted:
        s_ = side(v["position"])
        if v["party"] in line and s_ in ("yea", "nay"):
            v["party_majority"] = line[v["party"]]
            v["derived_line"] = "with" if s_ == line[v["party"]] else "against"


def verdicts_of(conn, cc, config_dir=None):
    """{division key: verdict} from src/vote_verdicts.combined (a signed
    reading, else an AUTOMATIC verdict from our settled positions); {} for a
    country it does not cover or on any failure: a profile never fails on it."""
    from src import vote_verdicts as vv
    if cc not in vv.countries():
        return {}
    try:
        return vv.combined(conn, cc, config_dir)
    except Exception:
        return {}


def attach_verdict(spec, rows, verdict):
    """`with_us` ('with' | 'against') on each RECORDED Yes or No of one
    division with a verdict, with `verdict_automatic` and `verdict_basis`;
    never on a DERIVED (X5) position."""
    if not verdict or not rows:
        return
    from src import party_line as pl
    from src import vote_verdicts as vv
    side = pl.side_for(spec.cc)
    for v in rows:
        if v["derived"]:
            continue
        w = vv.with_us(verdict, side(v["position"]))
        if w:
            v["with_us"] = w
            v["verdict_automatic"] = bool(verdict["automatic"])
            v["verdict_basis"] = verdict["basis"]


def service_context(conn, cc, ros):
    """{'by_member': {roster key: Service}, 'covers': {source: run}, 'runs':
    [...], 'dropped': 0} from src/member_service.py, empty when the store
    holds no service rows for the country."""
    from src import member_service as ms
    svc = ms.load(conn, cc)
    return {"by_member": ms.attach(svc, ros), "covers": (svc or {}).get("covers") or {},
            "runs": (svc or {}).get("runs") or [], "dropped": 0}


def positions_of(conn, spec, div, service):
    """The spec's positions for one division; for a party-group country with
    dated service rows, corrected by src/member_service.adjust_derived (a
    member who did not sit that day is left out; the group on the day)."""
    rows = spec.positions(conn, div)
    if spec.basis == "derived" and service and service["by_member"]:
        from src import member_service as ms
        rows, dropped = ms.adjust_derived(conn, spec.cc, div, rows, service["by_member"])
        service["dropped"] += dropped
    return rows


def attach_intel(conn, cc, ros, config_dir=None):
    """Committees, groups and interests (src/member_intel.py) onto the roster's
    members: by the store key the source gave, else by the printed name
    (exactly one listed member, or nothing). Each row carries `flag`, (areas,
    why) when config/member-intel-groups.yaml reads its name as on our
    ground. Returns a summary for the index, or None when the country has no
    member-intel rows."""
    from src import member_intel as mi
    groups, interests = mi.rows_for(conn, cc)
    if not groups and not interests:
        return None
    path = os.path.join(config_dir, mi.CONFIG_NAME) if config_dir else mi.CONFIG
    flags = mi.load_flags(path)
    unmatched, flagged = 0, {}
    for field_, rows, label in (("groups", groups, "group_name"),
                                ("interests", interests, "text")):
        seen = set()
        for r in rows:
            m = ros.resolve(r.get("member_key"), r.get("name"), make_stub=False)
            if m is None:
                unmatched += 1
                continue
            k = (m.key, r.get("kind"), r[label], r.get("role"), r.get("category"))
            if k in seen:
                continue
            seen.add(k)
            r = dict(r, flag=mi.flag(flags, cc, r[label]))
            getattr(m, field_).append(r)
            if r["flag"]:
                entry = flagged.setdefault((field_, r[label]), {
                    "areas": r["flag"][0], "why": r["flag"][1], "kind": r.get("kind"),
                    "members": set()})
                entry["members"].add(m.key)
    for m in ros.by_key.values():
        m.groups.sort(key=lambda g: (not g["flag"], mi.KINDS.index(g["kind"])
                                     if g["kind"] in mi.KINDS else 9, fold(g["group_name"])))
        m.interests.sort(key=lambda i: (not i["flag"], fold(i.get("category")), fold(i["text"])))
    return {"unmatched": unmatched, "flagged": flagged, "groups": len(groups),
            "interests": len(interests), "sources": mi.sources_line(conn, cc)}


def attach_attendance(conn, cc, ros, today=None):
    """Committee and plenary attendance (src/attendance.py) and the plenary
    vote participation derived from the stored votes, onto the roster's
    members: by the store key the source gave, else by the printed name
    (exactly one listed member, or nothing). Returns a summary for the notes,
    or None when the country has neither."""
    from src import attendance as att
    rows = att.summaries(conn, cc)
    part, part_basis = att.participation(conn, cc, today)
    if not rows and not part:
        return None
    unmatched = 0
    for key, lst in rows.items():
        m = ros.resolve(key, lst[0].get("name"), make_stub=False)
        if m is None:
            unmatched += 1
            continue
        m.attendance = lst
    for key, r in part.items():
        m = ros.resolve(key, r.get("name"), make_stub=False)
        if m is None:
            continue
        m.participation = r
    return {"members": len(rows), "unmatched": unmatched, "sources": att.sources_line(conn, cc),
            "participation_basis": part_basis, "rolls": sorted({x["roll"] for lst in rows.values()
                                                                 for x in lst})}


def attach_since_vote(conn, cc, ros, config_dir=None):
    """The words-since-the-last-vote rows onto the roster's members, by the
    store key (the same member ids as the 5CA roster), else by the printed
    name. None for a country without speeches and member votes."""
    from src import country_since_vote as sv
    if cc not in sv.COUNTRIES:
        return None
    got = sv.gather(conn, cc, config_dir=config_dir)
    n = 0
    for mid, rows in sv.by_member(got).items():
        m = ros.resolve(mid, rows[0]["name"], make_stub=False)
        if m is not None:
            m.since_vote = rows
            n += len(rows)
    return {"rows": n}


def attribution(conn, cc):
    """A source's attribution line, where the store records one (Hungary's
    hu_sources: karzat's CC BY data and, since 20 October 2026, the W-API)."""
    if cc != "hu":
        return None
    got = _rows(conn, "SELECT name, licence, attribution FROM hu_sources")
    return "; ".join(ce.clean(" ".join(x for x in (r[2] or r[0], r[1] and "licence " + r[1])
                                       if x)) for r in got) or None


# --- rendering ------------------------------------------------------------------------

def has_record(m):
    """A member gets a profile for a record on our ground: a vote, a bill, a
    question, or a membership or declared interest the config flags.

    Never for a Chilean Senate name the roster could not resolve (key
    'S-?<printed name>', tools/cl_rollcalls.py: a senator until March 2026, never
    guessed onto a current one): those are stubs of former senators, and each
    wrote a profile under the printed name (29 November 2026)."""
    if str(m.key).startswith("S-?"):
        return False
    return bool(m.votes or m.authored or m.questions or m.debates
                or any(g.get("flag") for g in m.groups + m.interests))


def filename(m):
    """Stable across runs: the name and the source's id ('ackar-kresimir-11-saziv'
    alone when the id already spells the name)."""
    name, key = slug(m.name, 50), slug(m.key, 40)
    return "{0}.md".format(key if key.startswith(name) else "{0}-{1}".format(name, key))


def _flags(v):
    bits = [ce.area_text(v["areas"]) or "watched"]
    if v.get("tier"):
        bits.append("tier {0}".format(v["tier"]))
    if v.get("watched"):
        bits.append("**watched**")
    return " · ".join(bits)


def short_basis(basis):
    """The party-at-the-vote basis in a table cell's words."""
    b = basis or ""
    if b == DERIVED:
        return "group's vote, X5"
    if b == DERIVED_DAY:
        return "group's vote on the day, X5"
    if b == SPELL_ON_DAY:
        return "on the day, dated spells"
    if b == AT_VOTE:
        return "at the vote"
    if "transcripts" in b:
        return "seen in debate, transcripts"
    if "BCN" in b:
        return "on the day, BCN"
    if "militancias" in b:
        return "on the day, militancias" if "no militancia" not in b else b
    if "not party at the vote" in b:
        return "as listed, not at the vote"
    return b


def spelt(spec, position):
    """A coded position with the source's own word beside it: 'Z (za)'."""
    word = (spec.position_words or {}).get(position)
    return "{0} ({1})".format(position, word) if word else position


def vote_row(spec, v):
    text = v["title"] or ""
    if v.get("group_title") and v["group_title"] != text:
        text = "{0}; on: {1}".format(text, v["group_title"]) if text else v["group_title"]
    title = md(ce.clip(text, TITLE_CLIP)) or "(no title)"
    if v.get("url"):
        title = "[{0}]({1})".format(title, v["url"])
    marks = []
    if v.get("watched"):
        marks.append("**watched**")
    if v.get("own") is False:
        marks.append("bill's areas")
    note = spec.vote_note(v) if spec.vote_note else None
    if note:
        marks.append(note)
    line = party_line_mark(v)
    if line:
        marks.append(line)
    if v.get("derived_line") == "against":
        marks.append("**against their party's majority** (derived from the roll call)")
    if v.get("with_us"):
        marks.append("**{0} us** ({1})".format(
            v["with_us"], "AUTOMATIC verdict from our settled positions, {0}, not signed off".format(
                v.get("verdict_basis")) if v.get("verdict_automatic") else "confirmed reading"))
    meant = meaning_of(spec, v)
    if meant:
        marks.append(meant)
    position = md(spelt(spec, v["position"])) + (" (DERIVED)" if v["derived"] else "")
    party = "{0} ({1})".format(md(v["party"]), short_basis(v["basis"])) if v["party"] else \
        "not known ({0})".format(short_basis(v["basis"]))
    areas = ce.area_text(v["areas"]) or "watched"
    if v.get("tier"):
        areas += ", tier {0}".format(v["tier"])
    return "| {0} | {1} | {2} | {3}{4} | {5} |".format(
        ce.short_date(v["date"]) + " " + (v["date"] or "")[:4], position, party, title,
        " · " + " · ".join(marks) if marks else "", areas)


def meaning_of(spec, v):
    """'their vote meant: to pass ... (by rule)' from src/vote_meanings.py, for
    a recorded or derived Yes or No on a watched or tier-1 vote; else None."""
    m = v.get("meaning")
    if not m:
        return None
    from src import vote_meanings
    said = vote_meanings.for_position(m, spec.cc, v["position"])
    if not said:
        return None
    return "their vote meant: {0} ({1})".format(
        md(vote_meanings.lower_first(said).rstrip(".")), vote_meanings.source_text(m))


def render_debates(m):
    """'## Debates on our ground they spoke in' (DEBATES SPOKEN IN), or []."""
    if not m.debates:
        return []
    out = ["## Debates on our ground they spoke in ({0})".format(len(m.debates)), "",
           "The edition's debates on our ground where the record names them as a speaker: a floor "
           "debate per day, or a committee meeting, with how many of its speeches on our ground were theirs and "
           "the areas those matched. Activity, not a stance; the words are at the link.", "",
           "| Date | Debate | Where | Their speeches | Areas |", "|---|---|---|---|---|"]
    for r in m.debates[:MAX_LINKED_SHOWN]:
        title = md(ce.clip(r["title"] or "", TITLE_CLIP)) or "(no title)"
        if r.get("url"):
            title = "[{0}]({1})".format(title, r["url"])
        areas = ce.area_text(r["areas"]) or "watched"
        out.append("| {0} | {1} | {2} | {3} | {4} |".format(
            (ce.short_date(r["date"]) + " " + r["date"][:4]) if r.get("date") else "", title,
            md(r.get("where") or ""), r.get("speeches") or "-", areas))
    if len(m.debates) > MAX_LINKED_SHOWN:
        out += ["", "{0} earlier debate(s) are in the store.".format(len(m.debates) - MAX_LINKED_SHOWN)]
    return out + [""]


def linked_row(r):
    title = md(ce.clip(r["title"] or "", TITLE_CLIP)) or "(no title)"
    if r.get("url"):
        title = "[{0}]({1})".format(title, r["url"])
    areas = ce.area_text(r["areas"]) or "watched"
    if r.get("watched"):
        areas += ", **watched**"
    return "| {0} | {1} | {2} | {3} | {4} |".format(
        (ce.short_date(r["date"]) + " " + r["date"][:4]) if r.get("date") else "",
        title, md(r["key"]), md(r["role"]).rstrip("."), areas)


def by_area(votes, spec=None):
    """'abortion: “pour” 3, “contre” 1; ...' over every vote."""
    areas = {}
    for v in votes:
        for a in v["areas"] or [None]:
            areas.setdefault(a, []).append(v)
    return "; ".join("{0}: {1}".format(ce.area_text([a]) if a else "watched only",
                                      position_counts(vs, spec))
                     for a, vs in sorted(areas.items(), key=lambda kv: (kv[0] is None, kv[0] or 0)))


def position_counts(votes, spec=None):
    counts = {}
    for v in votes:
        k = spelt(spec, v["position"]) if spec else v["position"]
        counts[k] = counts.get(k, 0) + 1
    return ", ".join("“{0}” {1}".format(md(k), n)
                     for k, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])))


def render_member(data, m, sample=False):
    spec, name = data["spec"], data["name"]
    out = ["# {0}".format(md(m.styled)), ""]
    if sample:
        out += ["**{0}**: built from a scoping store, never published.".format(SAMPLE_MARK), ""]
    out.append("{0}{1}. From the parliamentary monitor's store; positions are as the record "
               "gives them, marked with us or against us only where a vote has a verdict. "
               "Index: [{2} members](index.md).".format(
                   name, ", " + md(m.chamber) if m.chamber else "", name))
    out.append("")
    listed = spec.listed_label if spec.basis == "as_listed" else "latest seen in the member list"
    if spec.basis == "derived":
        listed = ("latest seen in the member list (derived positions use the group on the "
                  "vote's day, from the parliament's dated record)" if m.service is not None
                  and m.service.spells else
                  "latest seen in the member list (the group used for derived positions)")
    ident = [("Party", "{0}; {1}".format(md(m.party), listed) if m.party else
              "not given by the source")]
    if m.region:
        ident.append((region_label(data["cc"], m.chamber), md(m.region)))
    for label, value in m.extra:
        ident.append((label, md(value)))
    if m.current is not None:
        ident.append(("Status", "sitting, on the source's current list" if m.current
                      else "not on the source's current list"))
    if m.stub:
        ident.append(("Note", "named in a record but not matched to one member of the list; "
                              "shown as the record prints the name"))
    else:
        ident.append(("Source id", "`{0}`".format(m.key)))
    out += ["- **{0}:** {1}".format(k, v) for k, v in ident]
    out.append("")
    out += render_service(data, m)
    out += render_placement(data, m)
    if m.history or m.at_votes:
        out += ["## Party history", ""]
        for party, start, end, source in m.history:
            out.append("- {0}: {1} to {2} ({3})".format(
                md(party), date_long(start) if start else "start not recorded",
                date_long(end) if end else "now", source))
        if m.at_votes:
            out.append("- Recorded at votes in the store: " + "; ".join(
                "{0} (first {1}, last {2})".format(md(p), date_long(a), date_long(b))
                for p, a, b in m.at_votes) + ".")
        out.append("")
    if m.votes:
        recorded = [v for v in m.votes if not v["derived"]]
        derived = [v for v in m.votes if v["derived"]]
        out += ["## Votes on our ground ({0})".format(len(m.votes)), ""]
        if recorded:
            out.append("Recorded positions ({0}): {1}.".format(len(recorded),
                                                               position_counts(recorded, spec)))
        if derived:
            out.append("DERIVED positions ({0}, from the group's vote, X5; not recorded per "
                       "member): {1}.".format(len(derived), position_counts(derived, spec)))
        out.append("By area (every vote): {0}.".format(by_area(m.votes, spec)))
        lines = party_line_counts(m.votes)
        if lines:
            out.append("Party line (the orientation the Câmara publishes for the member's party "
                       "or federation) on {0} vote(s): {1}.".format(
                           sum(lines.values()), ", ".join(
                               "{0} {1}".format(k, lines[k]) for k in
                               ("followed", "differed", "free vote", "other") if k in lines)))
        derived_lines = party_line_counts_derived(m.votes)
        if derived_lines:
            out.append("Party line, DERIVED from the roll call (no whip is published: the side "
                       "most of their party's members who voted Yes or No took) on {0} vote(s): "
                       "with their party's majority {1}, against it {2}.".format(
                           sum(derived_lines.values()), derived_lines.get("with", 0),
                           derived_lines.get("against", 0)))
        from src import party_line as pl
        wus = pl.with_us_counts(m.votes)
        if wus:
            out.append("With us or against us, on the {0} recorded vote(s) with a verdict: with us "
                       "{1}, against us {2}{3}.".format(
                           wus.get("with", 0) + wus.get("against", 0), wus.get("with", 0),
                           wus.get("against", 0),
                           " ({0} of them on AUTOMATIC verdicts from our settled positions, not "
                           "signed off)".format(wus["automatic"]) if wus.get("automatic") else ""))
        out += ["", "{0}:".format("Every vote" if len(m.votes) <= MAX_VOTES_SHOWN else
                                  "The latest {0}".format(MAX_VOTES_SHOWN)), "",
                "| Date | Position | Party at the vote | Vote | Areas |",
                "|---|---|---|---|---|"]
        out += [vote_row(spec, v) for v in m.votes[:MAX_VOTES_SHOWN]]
        if len(m.votes) > MAX_VOTES_SHOWN:
            out += ["", "{0} earlier vote(s) on our ground are counted above; each is in the "
                        "store and in the week's edition.".format(len(m.votes) - MAX_VOTES_SHOWN)]
        out.append("")
    for title, lst in (("Bills and items on our ground they authored or introduced", m.authored),
                       ("Questions on our ground", m.questions)):
        if not lst:
            continue
        out += ["## {0} ({1})".format(title, len(lst)), "",
                "| Date | Title | Key | Role | Areas |", "|---|---|---|---|---|"]
        out += [linked_row(r) for r in lst[:MAX_LINKED_SHOWN]]
        if len(lst) > MAX_LINKED_SHOWN:
            out += ["", "{0} earlier item(s) are in the store.".format(
                len(lst) - MAX_LINKED_SHOWN)]
        out.append("")
    out += render_debates(m)
    out += render_intel(m)
    out += render_attendance(m, data.get("attendance"))
    if m.since_vote:
        from src import country_since_vote as sv
        out += sv.profile_section(m.since_vote)
    out += ["## Notes", "", "- Party: " + party_note(data),
            "- How these profiles are built, and what they never say: [the index's notes]"
            "(index.md#notes)."]
    if data.get("attribution"):
        out.append("- Source attribution: {0}.".format(data["attribution"].rstrip(".")))
    return "\n".join(out).rstrip() + "\n"


FCA_WORDS = {"++": "with us, strongly", "+": "with us", "0": "not placed", "-": "against us",
             "--": "against us, strongly"}


def render_placement(data, m):
    """'## 5CA placement' from the country's 5CA grid (the EU's
    briefs/eu-5ca.csv): the column and the grid's own comment, verbatim;
    an automatic placement says so. Nothing for a country without a grid."""
    meta = data.get("placement")
    if not meta:
        return []
    p = m.placement
    out = ["## 5CA placement", ""]
    if meta.get("multi"):
        return out + render_placements(meta, p)
    if not p or not p.get("column"):
        out += ["Not in the 5CA grid ({0}).".format(meta["path"]), ""]
        return out
    col = p["column"]
    line = "**{0}** ({1})".format(md(col), FCA_WORDS.get(col, "as the grid gives it"))
    if p.get("automatic"):
        line += ": AUTOMATIC, placed by automatic verdicts from our settled positions only, " \
                "not signed off"
    elif p.get("speech"):
        line += ": SPEECH READING, placed by the stance pass's automatic reading of their own " \
                "words, not signed off"
    elif col != "0":
        line += ": from the roll calls on our ground a named person signed off"
    out.append("- Column: " + line + ".")
    if p.get("comments"):
        out.append("- The grid's comment: " + md(p["comments"]).rstrip(".") + ".")
    out += ["- From [the grid]({0}) over {1} signed reading(s){2}.".format(
        "../../" + meta["path"], meta["signed"],
        " and {0} AUTOMATIC verdict(s)".format(meta["automatic"]) if meta.get("automatic") else ""),
        ""]
    return out


def render_placements(meta, p):
    """One line per area for a country with a sheet per chamber and area
    (Canada): the column, what it rests on, and whether a SPEECH READING or
    an AUTOMATIC verdict decided it."""
    areas = (p or {}).get("areas") or []
    if not areas:
        return ["Not placed on any 5CA sheet ({0}).".format(meta["path"]), ""]
    out = []
    for a in sorted(areas, key=lambda a: (a["chamber"], a["area"])):
        line = "- {0} ({1}): **{2}** ({3})".format(
            md(a["area"]), a["chamber"], md(a["column"]), FCA_WORDS.get(a["column"], "as the sheet gives it"))
        if a.get("speech"):
            # Canada's readings are signed off automatically (Chris, 9 November 2026).
            line += ": SPEECH READING, placed by the stance pass's reading of their own words, " \
                    "signed off automatically"
        elif a.get("automatic"):
            line += ": AUTOMATIC, placed by automatic verdicts from our settled positions only, " \
                    "not signed off"
        else:
            line += ": from votes or bills a named person signed off"
        detail = "; ".join(x for x in (a.get("based_on"), a.get("confidence")) if x)
        out.append(line + (" ({0}).".format(md(detail)) if detail else "."))
    n = sum(1 for a in areas if a.get("speech"))
    out += ["- From the sheets ({0}){1}.".format(
        meta["path"], ": {0} of these {1} rest on speech readings".format(n, len(areas)) if n else ""), ""]
    return out


def full_note(runs):
    """The notes' last words on a first term: what a FULL_HISTORY source
    (src/member_service.py, Hungary's record of every term since 1990) lets
    a profile say, and the usual caution for every other source."""
    from src import member_service as ms
    full = sorted({ms.FULL_HISTORY[r["source"]] for r in runs if r["source"] in ms.FULL_HISTORY})
    if not full:
        return "Nothing here says whether a term is a member's first."
    return ("Where the source holds every term from {0} (each member's own record), 'first "
            "elected' is the start of the first mandate in it, 'terms served' counts the terms "
            "with a mandate, and 'years of service' adds up the days of every mandate to the "
            "reading date; service before {0} is not in it. For a member whose record is not "
            "read yet, nothing is said about a first term.".format(full[0]))


def render_service(data, m):
    """'## Length of service' from src/member_service.py: only what the
    source dates, with what it covers; nothing when the country has none."""
    from src import member_service as ms
    service = data.get("service") or {}
    if not service.get("runs"):
        return []
    out = ["## Length of service", ""]
    got = ms.lines(data["cc"], m.service, service["covers"], data["today"], m.current) \
        if m.service is not None else []
    if got:
        out += ["- " + line for line in got]
    else:
        out.append("- Not in the service source read ({0}): nothing is said about this "
                   "member's service.".format("; ".join(
                       "{0}, {1}: {2}".format(r["source"], date_long(r["last_seen"]),
                                              r["covers"] or "coverage not recorded")
                       for r in service["runs"])))
    out += [""]
    for kind, words in (("group", "Group"), ("party", "Party")):
        spells = ms.merged_spells(m.service.spells, kind) if m.service is not None else []
        if spells:
            out.append("{0} spells, as the source dates them: ".format(words) + "; ".join(
                "{0} ({1} to {2})".format(md(p), date_long(a), date_long(b) if b else "now")
                for p, a, b in spells[-12:]) + ("; {0} earlier".format(len(spells) - 12)
                                               if len(spells) > 12 else "") + ".")
            out.append("")
    return out


def _group_text(g):
    bits = [md(g["role"])] if g.get("role") else []
    if g.get("start"):
        bits.append("since " + date_long(g["start"]) if len(g["start"]) == 10 else
                    "since " + g["start"])
    text = md(g["group_name"]) + (" ({0})".format(", ".join(bits)) if bits else "")
    if g.get("flag"):
        text = "**{0}** (on our ground: {1})".format(text, md(g["flag"][1]))
    return text


MAX_INTERESTS_SHOWN = 40
MAX_ATTENDANCE_SHOWN = 12


def render_attendance(m, info):
    """The member's attendance: each committee and the plenary, as the
    parliament records it, then the plenary vote participation (derived)."""
    from src import attendance as att
    if not info or not (m.attendance or m.participation):
        return []
    out = ["## Attendance", ""]
    for r in m.attendance[:MAX_ATTENDANCE_SHOWN]:
        what = "Plenary" if r["body_kind"] == "plenary" else md(r["body_name"])
        out.append("- **{0}**: {1}.".format(what, att.row_text(r)))
    if len(m.attendance) > MAX_ATTENDANCE_SHOWN:
        out.append("- {0} more body(ies) in the store.".format(
            len(m.attendance) - MAX_ATTENDANCE_SHOWN))
    if m.participation:
        out.append("- **Plenary votes** (derived): {0}, {1} to {2}.".format(
            att.participation_text(m.participation), m.participation["first"],
            m.participation["last"]))
    out.append("")
    bases = []
    for roll in sorted({r["roll"] for r in m.attendance}):
        bases.append("sittings: " + att.ROLL_WORDS[roll])
    if m.participation and info.get("participation_basis"):
        bases.append("plenary votes: " + info["participation_basis"])
    out += ["Basis: {0}. A count of what the parliament recorded, never a judgement: an "
            "absence may be leave, a mission or a pair.".format("; ".join(bases)), ""]
    return out


def render_intel(m):
    """The member's committees, groups and declared interests, flagged ones first."""
    from src import member_intel as mi
    out = []
    if m.groups:
        out += ["## Committees and groups ({0})".format(len(m.groups)), ""]
        for kind in mi.KINDS:
            gs = [g for g in m.groups if g["kind"] == kind]
            if gs:
                out.append("- **{0}:** {1}.".format(mi.KIND_WORDS[kind], "; ".join(
                    _group_text(g) for g in gs)))
        out += ["", "As the parliament records them; a group is flagged on our ground by its "
                    "name only, never by how its members vote.", ""]
    if m.interests:
        out += ["## Declared interests ({0})".format(len(m.interests)), "",
                "| Category | Interest | Function | Paid | Period |", "|---|---|---|---|---|"]
        for i in m.interests[:MAX_INTERESTS_SHOWN]:
            text = md(i["text"])
            if i.get("source") in mi.ROW_LINKED and i.get("url"):
                text += " ([statement]({0}){1})".format(
                    i["url"], ", made public " + date_long(i["declared"]) if i.get("declared")
                    else "")
            if i.get("flag"):
                text = "**{0}** (on our ground: {1})".format(text, md(i["flag"][1]))
            period = " to ".join(x for x in (i.get("start"), i.get("end") or
                                             ("now" if i.get("start") else None)) if x)
            out.append("| {0} | {1} | {2} | {3} | {4} |".format(
                md(i.get("category")) or "", text, md(i.get("role")) or "",
                md(i.get("paid")) or "", period))
        if len(m.interests) > MAX_INTERESTS_SHOWN:
            out += ["", "{0} more in the register.".format(len(m.interests) - MAX_INTERESTS_SHOWN)]
        # A dated declaration with its register page (France's HATVP, additive
        # 11 October 2026): the date it was lodged and the link, once each.
        # Since 19 October 2026 one line per source, in that source's words
        # (member_intel.SOURCE_LINES); a source whose every row is its own
        # statement (Canada's travel and gifts) links each row instead.
        by_source = {}
        for i in m.interests:
            if i.get("declared") or i.get("url"):
                by_source.setdefault(i.get("source") or "", []).append(i)
        for source, rows in sorted(by_source.items()):
            if source in mi.ROW_LINKED:
                continue
            declared = max((i.get("declared") or "" for i in rows), default="")
            urls = sorted({i.get("url") for i in rows if i.get("url")})
            url = urls[0] if len(urls) == 1 else None
            who = mi.SOURCE_NAMES.get(source, "the register")
            words = mi.SOURCE_LINES.get(source)
            if words:
                line = words.format(date=date_long(declared) if declared else "a date not given")
                if url:
                    line += "; [the source's page]({0})".format(url)
            else:
                line = "From the declaration lodged with the {0}".format(who)
                if declared:
                    line += " on {0}".format(date_long(declared))
                if url:
                    line += "; [the {0}'s page for this member]({1})".format(who, url)
            out += ["", line + "."]
        out += ["", "The register's own words; nothing here is a judgement of the interest.", ""]
    return out


def render_flagged(data, written):
    """The index's list of groups and interests on our ground, with members."""
    intel = data.get("intel") or {}
    if not intel.get("flagged"):
        return []
    members = data["members"]
    out = ["## Groups on our ground", "",
           "Committees, cross-party groups and declared interests whose NAME the config reads "
           "as on our ground (config/member-intel-groups.yaml), with the members the "
           "parliament records in them. Membership is not a stance.", ""]
    for (field_, name), e in sorted(intel["flagged"].items(),
                                    key=lambda kv: (kv[0][0], -len(kv[1]["members"]),
                                                    fold(kv[0][1]))):
        names = sorted((members[k] for k in e["members"]), key=lambda m: fold(m.name))
        listed = ", ".join("[{0}]({1})".format(md(m.shown), written[m.key]) if m.key in written
                           else md(m.shown) for m in names)
        what = "declared interest" if field_ == "interests" else e["kind"].replace("_", "-")
        out.append("- **{0}** ({1}; {2}; {3} member(s)): {4}.".format(
            md(name), what, md(e["why"]), len(names), listed))
    return out + [""]


def render_rebels(data, written):
    """The index's list of members who voted against their party's derived
    majority on our ground, most often first (src/party_line.py)."""
    rows = []
    for m in data["members"].values():
        against = [v for v in m.votes if v.get("derived_line") == "against"]
        if against:
            rows.append((m, against, sum(1 for v in m.votes if v.get("derived_line"))))
    if not rows:
        return []
    rows.sort(key=lambda r: (-len(r[1]), fold(r[0].name)))
    out = ["## Votes against their party's majority on our ground", "",
           "DERIVED from each roll call, as the UK's whip lists are read: a party's line is the "
           "side most of its members who voted Yes or No took (parties of three or more, ties "
           "left out, members with no group line never counted). A free vote or an allowed "
           "split looks the same, so this is a record to read, never a verdict.", "",
           "| Member | Party | Against | Of votes with a line | Latest |", "|---|---|---|---|---|"]
    for m, against, n in rows:
        name = "[{0}]({1})".format(md(m.shown), written[m.key]) if m.key in written else md(m.shown)
        last = against[0]
        out.append("| {0} | {1} | {2} | {3} | {4} {5}: {6} |".format(
            name, md(last["party"]) or "", len(against), n, ce.short_date(last["date"]),
            (last["date"] or "")[:4], md(ce.clip(last["title"] or "", 80))))
    return out + [""]


def party_note(data):
    """The spec's line on what party means, and, for a party-group country
    with dated service rows, that derived positions follow the day's group."""
    spec = data["spec"]
    note = spec.party_note
    if spec.basis == "derived" and (data.get("service") or {}).get("by_member"):
        note += (" Since 11 October 2026, where the parliament dates a member's seats and "
                 "group (src/member_service.py), a DERIVED position is given only for a day the "
                 "member sat, by the group they were in that day; otherwise by the latest group, "
                 "as labelled.")
    return note


def notes(data):
    spec = data["spec"]
    out = ["On our ground means what the {0} edition shows: the collector's classification "
           "(taxonomy and watchlist), the edition's noise rules and mutes, and the session "
           "judge's score where it has read the vote. Titles are the source's own, "
           "verbatim.".format(data["name"]),
           "Party: " + party_note(data),
           "In the vote table, the party's basis: 'at the vote' (the record names it), "
           "'as listed, not at the vote' (X6: the record names none), 'group's vote, X5' (the "
           "position is DERIVED from the group's vote, never recorded per member), or the "
           "party-history source that covers the day.",
           ("Verdicts: a recorded Yes or No is marked with us or against us only where the "
            "vote has a verdict: a signed reading (5CA), or an AUTOMATIC verdict from our "
            "settled positions (src/vote_verdicts.py), which every line marks as automatic and "
            "not signed off. A DERIVED (X5) position is never marked."
            if any(v.get("with_us") for m in data["members"].values() for v in m.votes) else
            "No verdicts: which way a vote cut for our side is a signed judgement (5CA) or an "
            "automatic verdict from our settled positions, and no vote here has either yet."),
           "'Their vote meant' (watched and tier-1 votes) says what the member's Yes or No did, "
           "in English, by rule from the vote's wording and the bill, by the free session judge, "
           "or as a person wrote it in config/vote-meanings-{0}.yaml (which wins); it is what "
           "the vote did, never whose side it was on.".format(data["cc"])]
    out += list(spec.notes)
    if not spec.party_line and any(v.get("derived_line") for m in data["members"].values()
                                   for v in m.votes):
        out.append("Party line: no whip line is published here, so it is DERIVED from each roll "
                   "call (src/party_line.py): the side most of the party's members who voted Yes "
                   "or No took, for parties of three or more on that vote, ties left out, "
                   "members with no group line never counted{0}. 'Against their party's "
                   "majority' marks a recorded Yes or No the other way; a free vote or an allowed "
                   "split looks the same.".format(
                       "; the party is the one listed for the member (X6), so a member who "
                       "changed group is read by their latest" if spec.listed_line else
                       "; only where the party is the party at the vote"))
    service = data.get("service") or {}
    if service.get("runs"):
        out.append("Length of service: the parliament's own record of each member's periods "
                   "(src/member_service.py; {0}). 'Serving since' is the start of the "
                   "current unbroken run of periods in the chamber, as the source dates them "
                   "(a dissolution, a ministerial post or a resignation breaks it); 'at least' "
                   "where it starts on the first day the source covers. A source that names "
                   "terms only gives no 'since'. {1}".format("; ".join(
                       "{0} read {1}: {2}".format(r["source"], date_long(r["last_seen"]),
                                                  r["covers"] or "coverage not recorded")
                       for r in service["runs"]), full_note(service["runs"])))
        if spec.basis == "derived":
            out.append("DERIVED positions follow the record of who sat: where the parliament "
                       "dates a member's seats and group, a member is given a group's vote "
                       "only for a day they sat, and by the group they were in that day "
                       "('group's vote on the day'); {0} position(s) the store's derivation "
                       "by today's group would have given were left out on that ground. A "
                       "member without dated rows is derived by their latest group, as "
                       "labelled.".format(service.get("dropped", 0)))
    intel = data.get("intel")
    if intel:
        out.append("Committees, groups and declared interests: the parliament's own open data "
                   "(src/member_intel.py; {0}). A membership is shown as recorded; a group is "
                   "flagged on our ground by its name only (config/member-intel-groups.yaml)."
                   "{1}{2}".format(intel.get("sources") or "sources not recorded",
                                   " {0} row(s) named no listed member and are not shown.".format(
                                       intel["unmatched"]) if intel.get("unmatched") else "",
                                   " Declared interests in France: the HATVP's declarations of "
                                   "interests and activities (open data, Licence Ouverte), the "
                                   "member's own items only; spouses' and collaborators' "
                                   "activities are never read."
                                   if "fr-hatvp" in (intel.get("sources") or "") else "")
                   + (" Declared interests in Germany: the Nebentätigkeiten MPs must report "
                      "to the Bundestag, as abgeordnetenwatch.de's API publishes them (CC0), "
                      "read under its written permission of 16 October 2026."
                      if "de-nebentaetigkeiten" in (intel.get("sources") or "") else "")
                   + (" Declared interests in Canada: the Conflict of Interest and Ethics "
                      "Commissioner's public registry (disclosure summaries, sponsored travel, "
                      "gifts), the member's own items only; spouses' and dependants' sections, "
                      "and any item naming a relative, are never stored. Senators: the Senate Ethics "
                      "Officer's public disclosure summaries (the latest of each senator, in the "
                      "language the senator filed in); the family members' contracts section is "
                      "never read, and a summary published only as a scanned image is not read."
                      if "ca-disclosure" in (intel.get("sources") or "") or
                      "ca-senate-disclosure" in (intel.get("sources") or "") else ""))
    att_info = data.get("attendance")
    if att_info:
        bits = []
        if att_info.get("sources"):
            bits.append("sittings from the parliament's own open data (src/attendance.py; "
                        "{0})".format(att_info["sources"]))
        if att_info.get("participation_basis"):
            bits.append("plenary vote participation derived {0}".format(
                att_info["participation_basis"]))
        out.append("Attendance: {0}. Statuses are the record's own; excused absences are "
                   "counted apart; nothing is inferred where a record lists no "
                   "absences.{1}".format("; ".join(bits), " {0} member(s) in the attendance "
                                         "record matched no listed member and are not shown."
                                         .format(att_info["unmatched"]) if
                                         att_info.get("unmatched") else ""))
    if data.get("attribution"):
        out.append("Source attribution: {0}.".format(data["attribution"].rstrip(".")))
    out.append("Generated by {0} from the store each week; do not edit by hand.".format(GENERATOR))
    return out


def render_index(data, written, sample=False):
    # Every member with a record, and every member not known to have left:
    # Portugal's list holds every deputy of past legislatures.
    members = sorted((m for m in data["members"].values()
                      if has_record(m) or m.current is not False),
                     key=lambda m: (m.stub, fold(m.name), m.key))
    with_record = [m for m in members if has_record(m)]
    out = ["# {0}: member profiles".format(data["name"]), ""]
    if sample:
        out += ["**{0}**: built from a scoping store, never published.".format(SAMPLE_MARK), ""]
    out.append("Store read {0}. {1} member(s) listed (sitting, or with a record), {2} with a "
               "record on our ground (a profile each); {3} vote(s) on our ground in the "
               "store.".format(
                   date_long(data["today"]), len(members), len(with_record), data["votes"]))
    if data["unresolved"]:
        out.append("{0} vote position(s) name someone not matched to exactly one listed "
                   "member; they are shown under the printed name.".format(data["unresolved"]))
    if data.get("unmatched"):
        out.append("{0} author or questioner line(s) on our ground name no listed member (the "
                   "government, a committee, the other chamber, or a name not matched to "
                   "exactly one member); they are not attributed.".format(data["unmatched"]))
    service = data.get("service") or {}
    since = bool(service.get("runs"))
    fca = bool(data.get("placement"))
    out += ["", "| Member | Party | Chamber | {2} | {0}Votes | Authored | "
                "Questions |{1}".format("Service | " if since else "", " 5CA |" if fca else "",
                                        region_label(data["cc"], None)),
            "|---|---|---|---|---|---|---|" + ("---|" if since else "") + ("---|" if fca else "")]
    for m in members:
        name = "[{0}]({1})".format(md(m.shown), written[m.key]) if m.key in written else md(m.shown)
        cell = ""
        if since:
            from src import member_service as ms
            cell = (md(ms.short(data["cc"], m.service, service["covers"], data["today"],
                                m.current) or "") if m.service is not None else "") + " | "
        tail = ""
        if fca:
            p = m.placement or {}
            if "areas" in p:
                n_sp = sum(1 for a in p["areas"] if a.get("speech"))
                n_au = sum(1 for a in p["areas"] if a.get("automatic"))
                tail = " {0}{1} |".format(
                    "{0} area(s)".format(len(p["areas"])),
                    " ({0})".format(", ".join(x for x in (
                        "{0} speech".format(n_sp) if n_sp else "",
                        "{0} auto".format(n_au) if n_au else "") if x)) if n_sp or n_au else "")
            else:
                tail = " {0}{1} |".format(md(p.get("column") or ""),
                                          " (auto)" if p.get("automatic") else "")
        out.append("| {0} | {1} | {2} | {3} | {7}{4} | {5} | {6} |{8}".format(
            name, md(m.party) or "", md(m.chamber) or "", md(m.region) or "",
            len(m.votes) or "", len(m.authored) or "", len(m.questions) or "", cell, tail))
    out += [""] + render_rebels(data, written) + render_flagged(data, written)
    out += ["## Notes", ""] + ["- " + n for n in notes(data)]
    return "\n".join(out).rstrip() + "\n"


# Canada's own words in our own sentences (22 October 2026): the House and the
# Senate record Yea and Nay, Canadian federal style spells "judgment", and the
# House calls a member's seat a constituency (a senator sits for a province).
# Only these exact phrases of ours are changed, never a quotation.
CA_WORDS = (("recorded Yes or No", "recorded Yea or Nay"), ("voted Yes or No", "voted Yea or Nay"),
            ("member's Yes or No", "member's Yea or Nay"), ("never a judgement", "never a judgment"),
            ("is a judgement of the interest", "is a judgment of the interest"),
            ("signed judgement", "signed judgment"), ("signed human judgement", "signed human judgment"))


def region_label(cc, chamber):
    if cc != "ca":
        return "Constituency or region"
    if chamber is None:
        return "Constituency or province"
    return "Province" if chamber == "Senate" else "Constituency (province)"


def local_words(cc, text):
    if cc == "ca":
        for old, new in CA_WORDS:
            text = text.replace(old, new)
    return text


def write(data, out_dir, sample=False):
    """Write <out_dir>/<cc>/: one file per member with a record, and index.md;
    files from earlier runs for members no longer profiled are removed.
    Returns (profiles written, files removed)."""
    target = os.path.join(out_dir, data["cc"])
    os.makedirs(target, exist_ok=True)
    written = {}
    for m in data["members"].values():
        if not has_record(m):
            continue
        fname = filename(m)
        while fname in written.values():
            fname = fname[:-3] + "-x.md"
        written[m.key] = fname
        _write(os.path.join(target, fname), local_words(data["cc"], render_member(data, m, sample)))
    _write(os.path.join(target, "index.md"), local_words(data["cc"], render_index(data, written, sample)))
    keep = set(written.values()) | {"index.md"}
    removed = 0
    for path in glob.glob(os.path.join(target, "*.md")):
        if os.path.basename(path) not in keep:
            os.remove(path)
            removed += 1
    return len(written), removed


def _write(path, text):
    old = None
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            old = fh.read()
    if old != text:
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
