"""Member intelligence for the new country editions: committees, cross-party
groups and registers of interests, from each parliament's own open data.

    from src import member_intel as mi
    mi.ensure(conn)
    got = mi.collect(conn, client, "br", today)      # fetch, parse, replace
    mi.groups_by_member(conn, "br")                  # what the profiles read

    python3 tools/member_intel.py br nl ch           # the weekly step

The parity layer "member intelligence" (docs/country-parity-handover.md),
generalising the UK's tools/pull_interests.py (register of interests),
tools/load_appgs.py (APPGs, the cross-party groups) and the committee side
of tools/pull_pbc_attendance.py to the countries built on 9-10 October 2026.
The UK tables (member_interest, appg_officers, committee_attendance) are
keyed on Westminster member ids and are left as they are; the new countries
share three tables of their own, one row per membership or declared
interest, keyed by country and source:

  mi_groups     committee, cross-party group (Brazil's frentes parlamentares,
                France's groupes d'études), delegation or inquiry membership;
  mi_interests  a declared interest (the Tweede Kamer's nevenfuncties, the
                Swiss Interessenbindungen);
  mi_runs       when each source was last read in full, and what it gave.

WHAT EACH COUNTRY READS (probed 11 October 2026; every source is the
parliament's own open data, no key, no login, nothing behind a bot check):

  br  Câmara dos Deputados, dadosabertos.camara.leg.br (open data): the
      frentes parlamentares of the 57th legislature and their members, and
      every deputy's open organ memberships (committees, CPIs; the bulk
      file orgaosDeputados-L57, one request). The fronts on our ground
      (config/member-intel-groups.yaml) are read every week, the other
      fronts an eighth a week in rotation (a front's members take about 3 s
      to answer); --full reads every front.
  nl  Tweede Kamer, gegevensmagazijn OData v4 (CC0): current committee
      seats (CommissieZetelVastPersoon) and current nevenfuncties
      (PersoonNevenfunctie), sitting members only.
  ch  Swiss Parliament, ws.parlament.ch OData (open data): committee
      memberships (MemberCommittee) and the register of interests
      (PersonInterest, the Interessenbindungen).
  pl  Sejm API (api.sejm.gov.pl): every committee of the 10th term with its
      members, one request.
  fr  Assemblée nationale open data (Licence Ouverte), AMO10: committees,
      délégations, commissions d'enquête, missions and the groupes d'études
      (cross-party) of every sitting deputy. Friendship groups (GA) are left
      out: 4,900 memberships of bilateral groups, none on our ground.
  it  Camera dei deputati, dati.camera.it SPARQL (CC BY): the current organ
      memberships of the 19th legislature's deputies (committees, giunte,
      inquiries), matched to the store's members by name. The Senate's
      SPARQL refuses the laptop (403, 10 October); not read.
  at  Austrian Parliament, the Filter API behind parlament.gv.at (list 250,
      the "Ausschüsse" tab of each biography): every committee function of
      the current Nationalrat period and of the Bundesrat, two requests.

  de  Bundestag (16 October 2026, branch de-ca-gaps): every committee's and
      sub-body's members (ordinary and deputy, with any function:
      Vorsitzende, Obmann) from the Bundestag's own committee pages, the
      members fragment each page loads (/ajax/member/..., allowed by
      robots.txt and asked through the guard), about 75 requests a week.
      The Bundestag does not publish committee seats or Nebentätigkeiten
      as data: its open-data downloads (MdB-Stammdaten) carry neither, and
      its biography XML sits under /xml/, which robots.txt disallows. The
      Nebentätigkeiten exist as data only at abgeordnetenwatch (sidejobs,
      CC0); read since 19 October 2026 (Chris's decision; built off on 16
      October) under abgeordnetenwatch's written permission for /api/v2/
      (robots_guard.PERMISSIONS, #229), 2.5 s between requests (#196).
      DE_SIDEJOBS=0 switches it off.

COMMITTEE SEATS FOR SIX MORE COUNTRIES (20 October 2026, branch
parity-committees, UK-parity package 5). Every source is the parliament's
own publication; the HTML ones are asked through src/robots_guard:

  hr  Hrvatski sabor, www.sabor.hr/hr/radna-tijela/odbori-i-povjerenstva
      (the 29 committees of the 11th Sabor) and each committee's page: its
      Predsjednik/ca, Potpredsjednik/ca and Članovi, each linking the
      member's page, whose slug is hr_members' key. "Imenovani članovi"
      (outside experts the Sabor appoints) are not members of parliament and
      are left out. 30 requests.
  pt  Assembleia da República open data, OrgaoComposicao<leg>_json.txt
      (DAComposicaoOrgaos.aspx, the same folder pattern as InformacaoBase):
      every committee, sub-committee and working group of the XVII
      legislature with each deputy's current situation (Efetivo / Suplente,
      sioDtFim empty) and office (Presidente, Vice-Presidente...), keyed by
      depCadId = pt_members.cad_id. Three requests, 5 MB.
  be  Chamber, www.dekamer.be committee composition pages (LstCom.cfm, the
      list; com.cfm?com=<id>, each committee): Voorzitter(s),
      Ondervoorzitters, Vaste Leden, Plaatsvervangers, by party, each
      linking the member's cvview54 key = be_members.member_key. robots.txt
      asks 5 s between requests: about 40 requests, 3.5 minutes.
  ie  Oireachtas API /v1/members (Dáil 34, Seanad 27): each member's
      committees with their own date range and role; current ones only
      (memberDateRange end empty). Added beside the register (ie-register).
  us  congress-legislators (public domain, unitedstates.github.io):
      committee-membership-current.json and committees-current.json, every
      committee and subcommittee seat by bioguide with its title (Chairman,
      Ranking Member). Added beside the financial disclosures (us-fd).
  ar  (21 October 2026, package 7) Senado de la Nación, www.senado.gob.ar's
      committee pages: every body on its list (the Senate's permanent
      committees and the bicameral ones) with its Integrantes table, senators
      keyed 'sen/<id>' = ar_members; deputies on bicameral bodies by printed
      name. About 50 requests. The Cámara de Diputados is not read.
  cl  (21 October 2026, package 7) Senado, tramitacion.senado.cl/wspublico/
      comisiones.php: every Senate committee with its members, one request;
      senators keyed 'S-<PARLID>' = cl_members.
  co  (21 October 2026, branch co-committees) both chambers' own sites:
      the Cámara's committee pages (each committee's "Integrantes" page
      loads its seats from www.camara.gov.co/wp-admin/admin-ajax.php, which
      robots.txt allows by name; 21 committees, 317 seats on the day) and
      the Senate's (www.senado.gov.co/index.php/comisiones/..., 27 pages, 16
      of which list members: 224 seats, the bicameral committees' 52
      representatives' seats among them). Members matched to co_members by name,
      exactly one or none (fetch_co's comment). About 50 requests. Colombia
      publishes no committee seats as open data (datos.gov.co's member files
      are 2018-22 and 2024-25).
  sk  NOT BUILT: the Národná rada's committee pages (sid=vybory) are not in
      its open data, and since 20 October 2026 www.nrsr.sk answers with a
      BunkerWeb bot check and a robots.txt that disallows everything. Never
      worked around; a gap until the open data carries committees.

NOT BUILT, and why (docs/country-parity-handover.md has the table):
  * Austria's interests: BUILT 23 October 2026 from the Parliament's own
    § 9 BezBegrBVG lists (src/member_registers.py fetch_at, two JSON pages);
    meineabgeordneten.at (AT5, licence) is not needed.
  * Spain: the Cortes were dissolved on 5 October (RD 806/2026); declarations
    are scanned PDFs. Committee seats wait for the new Cortes: not before
    23 December 2026 (Chris, 21 October 2026, UK-parity package 7: revisit
    then; the weekly page already carries the dissolved Congreso's rows).
  * Argentina's Cámara de Diputados (its committees are read only through the
    bicameral bodies on the Senate's pages, above).
  * Chile's Cámara: its committee service still lists the 2022-26 members
    (the Senate's own service is read since 21 October 2026, above).
  * Colombia: eleven of the Senate's 27 committee pages list nobody on 21
    October 2026 (the five accidental committees, Crédito Público,
    Relaciones Exteriores, Acreditación Documental, Infancia y Adolescencia,
    Vigilancia de Organismos de Control, Parlamento Andino), and four of the Cámara's
    21 (Víctimas, Enfoque Territorial, Organismo Electoral, Afro) list no
    member for 2026-2027: their seats are read the week they are printed.
    Most senators of 2026-2030 have no co_members key (its senators come
    from the 2017-2024 roll-call file), so their seats carry the printed
    name only.
  * Whip lines: only Brazil publishes one (the Câmara's orientação de
    bancada per vote, already in br_orientations); the profiles show it
    beside each Brazilian position. No other country publishes a whip.

CANADA WHILE THE HOUSE REFUSES US (22 October 2026, src/ca_member_derived.py):
  ca  the Senate's own committee pages (sencanada.ca, 'ca-senate-committees':
      Chair, Deputy Chair and members of every Senate committee; the joint
      committees' pages redirect to www.parl.ca and are not asked) and its
      contact list ('ca-senate-contacts': each senator's office telephone,
      fax and e-mail, into mi_contacts, a table of its own; the staff column
      never read); and the House and joint committee seats DERIVED from the
      evidence and minutes already in the raw archive
      ('ca-committees-derived', DERIVED_SOURCES: the members marked Chair,
      Vice-Chair or member who spoke at each committee's latest meeting read,
      and the REGS minutes' list of the members present, with the meeting's
      number and date in the role). The parliamentary associations
      (parl.ca/diplomacy) stay a gap: nothing of them was stored before the
      refusal. MPs' contact details are published only on www.ourcommons.ca;
      since 22 October 2026 (Chris, more of the House from openparliament.ca
      while the House refuses us) tools/ca_openparliament.py reads them as
      openparliament.ca republishes them (e-mail, Hill telephone, the House
      page), each sitting MP at most weekly, into mi_contacts (source
      'ca-openparliament-contacts', put_contact below), only while the House
      refuses us.

FRANCE'S HATVP DECLARATIONS (additive, 11 October 2026, src/fr_hatvp.py,
tools/fr_hatvp.py): the declarations of interests and activities of sitting
députés and sénateurs, the declarant's OWN items only, into mi_interests
(source 'fr-hatvp') with the declaration's date (`declared`) and the HATVP's
page for the member (`url`), two columns ensure() adds to an older store.
mi_downloads keeps the file's validators so the 80 MB XML is downloaded only
when it changed. Spouses' and collaborators' sections never reach this
module (src/fr_hatvp.py skips them at parse time).

WHAT A ROW SAYS. Names and titles verbatim; the member's store key where the
source gives the store's own id (member_key), otherwise only the printed name
and the source's id (member_ref), resolved by src/member_profiles.py's
Roster at render time: exactly one listed member or nothing. Membership is a
fact the parliament records; flagging a group "on our ground" is the
config's reading of the group's NAME (config/member-intel-groups.yaml), never
a claim about how the member votes.

REFRESH. A source read in full replaces every row it gave before (one
transaction); a source that fails leaves last run's rows standing and is a
[gap] line. Nothing here posts or DMs.
"""

from __future__ import annotations

import collections
import datetime
import io
import json
import os
import re
import sqlite3
import zipfile
from urllib.parse import quote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_NAME = "member-intel-groups.yaml"
CONFIG = os.path.join(ROOT, "config", CONFIG_NAME)
FEED = "member-intel"

KINDS = ("committee", "cross_party", "delegation", "inquiry", "other")
KIND_WORDS = {"committee": "Committees", "cross_party": "Cross-party groups",
              "delegation": "Delegations", "inquiry": "Inquiries",
              "other": "Other bodies"}

SCHEMA = (
    """CREATE TABLE IF NOT EXISTS mi_groups (
        cc          TEXT NOT NULL,
        source      TEXT NOT NULL,      -- 'br-frentes', 'nl-commissies', ...
        member_key  TEXT,               -- the store's member key, when the source gives its id
        member_ref  TEXT,               -- the source's own person id
        name        TEXT,               -- the member as the source prints them
        kind        TEXT NOT NULL,      -- committee | cross_party | delegation | inquiry | other
        group_type  TEXT,               -- the source's own word ('Comissão Permanente', 'GE')
        group_key   TEXT NOT NULL,
        group_name  TEXT NOT NULL,      -- verbatim
        role        TEXT,               -- 'Membro', 'Voorzitter', 'Titolare', verbatim
        start       TEXT,
        end         TEXT,
        last_seen   TEXT NOT NULL
    )""",
    "CREATE INDEX IF NOT EXISTS mi_groups_cc ON mi_groups (cc, member_key)",
    """CREATE TABLE IF NOT EXISTS mi_interests (
        cc          TEXT NOT NULL,
        source      TEXT NOT NULL,
        member_key  TEXT,
        member_ref  TEXT,
        name        TEXT,
        category    TEXT,               -- the register's own category, verbatim
        text        TEXT NOT NULL,      -- the declared interest, verbatim
        role        TEXT,               -- function in the body, where given
        paid        TEXT,               -- the register's own word on payment
        start       TEXT,
        end         TEXT,
        last_seen   TEXT NOT NULL,
        declared    TEXT,               -- the declaration's own date, where the register dates it
        url         TEXT                -- the register's page for the member, where it has one
    )""",
    "CREATE INDEX IF NOT EXISTS mi_interests_cc ON mi_interests (cc, member_key)",
    """CREATE TABLE IF NOT EXISTS mi_runs (
        cc          TEXT NOT NULL,
        source      TEXT NOT NULL,
        last_seen   TEXT NOT NULL,      -- last successful read
        full_ran    TEXT,               -- last read of everything (Brazil's fronts)
        groups      INTEGER,
        interests   INTEGER,
        note        TEXT,
        PRIMARY KEY (cc, source)
    )""",
    # A member's contact details as the parliament publishes them for the
    # member's public role (22 October 2026: Canada's senators, from the
    # Senate's own contact list; src/ca_member_derived.py). Office details
    # only: never a staff member's, never a home address.
    """CREATE TABLE IF NOT EXISTS mi_contacts (
        cc          TEXT NOT NULL,
        source      TEXT NOT NULL,
        member_key  TEXT,
        member_ref  TEXT,
        name        TEXT,
        email       TEXT,
        phone       TEXT,
        fax         TEXT,
        web         TEXT,               -- the member's page on the parliament's site
        last_seen   TEXT NOT NULL
    )""",
    "CREATE INDEX IF NOT EXISTS mi_contacts_cc ON mi_contacts (cc, member_key)",
    # A big file read only when it changed (France's HATVP declarations,
    # src/fr_hatvp.py): its validators and when it was last checked and read.
    """CREATE TABLE IF NOT EXISTS mi_downloads (
        url           TEXT PRIMARY KEY,
        last_modified TEXT,
        etag          TEXT,
        size          INTEGER,
        last_seen     TEXT,             -- last conditional request (checked), answered or 304
        fetched       TEXT              -- last full download and parse
    )""",
)

# Columns added after the first release of mi_interests (additive, 11 October
# 2026, France's HATVP round): ensure() adds them to an older store.
ADDED_COLUMNS = (("mi_interests", "declared", "TEXT"), ("mi_interests", "url", "TEXT"))

# The register's name for a source, where a profile names it beside the
# declaration date and link.
SOURCE_NAMES = {"fr-hatvp": "HATVP", "ie-register": "Register of Members' Interests",
                "ca-disclosure": "Conflict of Interest and Ethics Commissioner",
                "ca-travel": "Conflict of Interest and Ethics Commissioner",
                "ca-gifts": "Conflict of Interest and Ethics Commissioner",
                "ca-senate-disclosure": "Senate Ethics Officer",
                "de-nebentaetigkeiten": "abgeordnetenwatch.de (Nebentätigkeiten)",
                "us-fd": "Clerk of the House (financial disclosure reports)",
                "us-efd": "Secretary of the Senate (eFD financial disclosure reports)"}

# Sources whose rows are DERIVED from the store, not a parliament's own list
# (22 October 2026, src/ca_member_derived.py): the member card marks them.
DERIVED_SOURCES = {"ca-committees-derived"}

# A profile's line under the interests table, per source ({date}: the latest
# declaration date of the member's rows), 19 October 2026. A source in
# ROW_LINKED has a statement per row: each row links its own.
SOURCE_LINES = {
    "ie-register": "From the Register of Members' Interests published on {date} (Ethics in "
                   "Public Office Acts); the member's own entries, entries naming a relative "
                   "never stored",
    "ca-disclosure": "From the disclosure summary the Conflict of Interest and Ethics "
                     "Commissioner made public on {date} (Conflict of Interest Code for "
                     "Members of the House of Commons); spouses' and dependants' sections "
                     "never stored",
    "ca-senate-disclosure": "From the public disclosure summary as of {date} the Senate Ethics "
                            "Officer made public (Ethics and Conflict of Interest Code for "
                            "Senators); the family members' section and any item naming a "
                            "relative never stored",
    "de-nebentaetigkeiten": "Nebentätigkeiten as the Bundestag publishes them, compiled by "
                            "abgeordnetenwatch.de (CC0); latest change recorded {date}",
}
SOURCE_LINES["us-fd"] = ("From the annual financial disclosure report filed with the Clerk of "
                         "the House on {date}; the Member's own entries (spouse's, dependent "
                         "child's and joint entries never stored). Financial disclosure data: by "
                         "law (5 U.S.C. 13107(c)) not for any commercial use or for soliciting "
                         "money for any political, charitable or other purpose")
SOURCE_LINES["us-efd"] = ("From the annual financial disclosure report filed with the Secretary "
                          "of the Senate (eFD) on {date}; the Senator's own entries (spouse's, "
                          "dependent child's and joint entries never stored). Financial disclosure "
                          "data: by law (5 U.S.C. 13107(c)) not for any commercial use or for "
                          "soliciting money for any political, charitable or other purpose; never "
                          "used in a donation ask")
# UK-parity package 6 (21 October 2026, src/member_registers.py).
SOURCE_NAMES.update({"eu-dci": "European Parliament (declarations of awareness of a conflict of "
                               "interest)",
                     "pt-ofertas": "Assembleia da República (Registo de Ofertas, Deslocações e "
                                   "Hospitalidades)",
                     "be-mandaten": "Court of Audit (lists of mandates, offices and professions)",
                     "br-tse-bens": "Tribunal Superior Eleitoral (candidates' declared assets)",
                     "ar-ddjj": "Oficina Anticorrupción (declaraciones juradas patrimoniales)"})
SOURCE_LINES.update({
    "be-mandaten": "From the list of mandates, offices and professions the Court of Audit "
                   "published on {date} (laws of 2 May 1995 and 26 June 2004): the member's own "
                   "list as filed, remuneration as the Court publishes it (an amount or a band); "
                   "the asset declaration is sealed and never published",
    "br-tse-bens": "Assets the member declared to the Tribunal Superior Eleitoral as a candidate "
                   "in the {date} general election (Lei 9.504/97), the TSE's open data; an asset "
                   "described as held with a spouse is never stored",
    "ar-ddjj": "From the public part of the member's {date} Declaración Jurada Patrimonial "
               "Integral (Ley 25.188), published by the Oficina Anticorrupción as open data; "
               "the family group's file is never read",
})
# UK-parity package 8 (21 October 2026, src/member_registers.py).
SOURCE_NAMES.update({"cl-infoprobidad": "InfoProbidad (Declaración de Intereses y Patrimonio)",
                     "hu-vagyonnyilatkozat": "Országgyűlés (vagyonnyilatkozatok, C) rész)",
                     "hr-povezana-drustva": "Povjerenstvo za odlučivanje o sukobu interesa "
                                            "(povezana društva)"})
SOURCE_LINES.update({
    "cl-infoprobidad": "From the member's own Declaración de Intereses y Patrimonio of {date} "
                       "(Ley 20.880), published by InfoProbidad (CC BY 4.0): activities, "
                       "companies and other sources of conflict only; the spouse's and "
                       "dependants' sections and the declared family are never read",
    "hu-vagyonnyilatkozat": "From Part C (economic interests) of the member's own declaration "
                            "of assets, income and interests, as of {date} (Act XXXVI of 2012, "
                            "Annex 1), published by the Országgyűlés; family members' "
                            "declarations are never published, and an item naming a relative is "
                            "never stored",
    "hr-povezana-drustva": "Companies in which the member holds a stake of their own, from the "
                           "register of connected companies of the Commission for the Resolution "
                           "of Conflicts of Interest (open data); stakes of family members never "
                           "stored",
})
ROW_LINKED = {"ca-travel", "ca-gifts", "eu-dci", "pt-ofertas"}

TABLES = ("mi_groups", "mi_interests", "mi_runs", "mi_downloads", "mi_contacts")


def ensure(conn):
    for stmt in SCHEMA:
        conn.execute(stmt)
    for table, col, typ in ADDED_COLUMNS:
        have = {r[1] for r in conn.execute("PRAGMA table_info({0})".format(table))}
        if col not in have:
            conn.execute("ALTER TABLE {0} ADD COLUMN {1} {2}".format(table, col, typ))
    conn.commit()
    return conn


def has_tables(conn):
    try:
        got = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND "
                           "name='mi_groups'").fetchone()
    except sqlite3.Error:
        return False
    return bool(got)


# --- small helpers -------------------------------------------------------------------

def clean(text):
    return re.sub(r"\s+", " ", str(text or "")).strip()


def iso(text):
    """'2025-02-26T00:00:00', '20250226', '/Date(1791555761747)/', '26/02/2025' ->
    '2025-02-26'; a month alone, '02/2025' or '2025-02', -> '2025-02'."""
    s = clean(text)
    if not s:
        return None
    m = re.match(r"/Date\((-?\d+)", s)
    if m:
        return datetime.datetime.utcfromtimestamp(int(m.group(1)) / 1000).date().isoformat()
    m = re.match(r"(\d{4})-?(\d{2})-?(\d{2})", s)
    if m:
        return "{0}-{1}-{2}".format(*m.groups())
    m = re.match(r"(\d{2})[./](\d{2})[./](\d{4})", s)
    if m:
        return "{2}-{1}-{0}".format(*m.groups())
    # A month alone (HATVP: '05/2022'), additive 11 October 2026.
    m = re.match(r"(\d{2})/(\d{4})$", s)
    if m:
        return "{1}-{0}".format(*m.groups())
    m = re.match(r"(\d{4})-(\d{2})$", s)
    if m:
        return s
    m = re.match(r"(\d{4})$", s)
    return m.group(1) if m else None


def group(member_key=None, member_ref=None, name=None, kind="committee", group_type=None,
          group_key=None, group_name=None, role=None, start=None, end=None):
    return {"member_key": member_key, "member_ref": None if member_ref is None else
            str(member_ref), "name": clean(name) or None, "kind": kind,
            "group_type": clean(group_type) or None, "group_key": str(group_key or group_name),
            "group_name": clean(group_name), "role": clean(role) or None,
            "start": iso(start), "end": iso(end)}


def interest(member_key=None, member_ref=None, name=None, category=None, text=None,
             role=None, paid=None, start=None, end=None, declared=None, url=None):
    return {"member_key": member_key, "member_ref": None if member_ref is None else
            str(member_ref), "name": clean(name) or None, "category": clean(category) or None,
            "text": clean(text), "role": clean(role) or None, "paid": clean(paid) or None,
            "start": iso(start), "end": iso(end), "declared": iso(declared),
            "url": clean(url) or None}


# --- the store -------------------------------------------------------------------------

def put_contact(conn, cc, source, contact, today):
    """Replace ONE member's contact row of a source read member by member
    (22 October 2026: Canada's MPs from openparliament.ca, each at most weekly,
    tools/ca_openparliament.py), so a run cut short by its budget never drops
    the members it did not reach. A member with nothing published keeps no row.
    Returns 1 when a row was written."""
    conn.execute("DELETE FROM mi_contacts WHERE cc=? AND source=? AND member_key=?",
                 (cc, source, contact.get("member_key")))
    if not (contact.get("email") or contact.get("phone") or contact.get("web")):
        return 0
    conn.execute(
        "INSERT INTO mi_contacts (cc, source, member_key, member_ref, name, email, phone, fax, web, "
        "last_seen) VALUES (?,?,?,?,?,?,?,?,?,?)",
        (cc, source, contact.get("member_key"), contact.get("member_ref"), contact.get("name"),
         contact.get("email"), contact.get("phone"), contact.get("fax"), contact.get("web"), today))
    return 1


def stamp_contacts(conn, cc, source, today, full, note):
    """mi_runs for a contacts-only source read member by member."""
    old = conn.execute("SELECT full_ran FROM mi_runs WHERE cc=? AND source=?", (cc, source)).fetchone()
    conn.execute("INSERT OR REPLACE INTO mi_runs (cc, source, last_seen, full_ran, groups, interests, note) "
                 "VALUES (?,?,?,?,0,0,?)",
                 (cc, source, today, today if full else (old[0] if old else None), note))


def replace(conn, cc, source, today, groups=(), interests=(), full=None, note=None,
            contacts=None):
    """Swap one source's rows for this run's, in one transaction. `contacts`
    (mi_contacts rows) replaces that source's contact rows when given."""
    groups = [g for g in groups if g["group_name"]]
    interests = [i for i in interests if i["text"]]
    with conn:
        if contacts is not None:
            conn.execute("DELETE FROM mi_contacts WHERE cc=? AND source=?", (cc, source))
            conn.executemany(
                "INSERT INTO mi_contacts (cc, source, member_key, member_ref, name, email, phone, "
                "fax, web, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?)",
                [(cc, source, c.get("member_key"), c.get("member_ref"), c.get("name"),
                  c.get("email"), c.get("phone"), c.get("fax"), c.get("web"), today)
                 for c in contacts if c.get("email") or c.get("phone") or c.get("web")])
        conn.execute("DELETE FROM mi_groups WHERE cc=? AND source=?", (cc, source))
        conn.execute("DELETE FROM mi_interests WHERE cc=? AND source=?", (cc, source))
        conn.executemany(
            "INSERT INTO mi_groups (cc, source, member_key, member_ref, name, kind, group_type, "
            "group_key, group_name, role, start, end, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            [(cc, source, g["member_key"], g["member_ref"], g["name"], g["kind"],
              g["group_type"], g["group_key"], g["group_name"], g["role"], g["start"], g["end"],
              today) for g in groups])
        conn.executemany(
            "INSERT INTO mi_interests (cc, source, member_key, member_ref, name, category, text, "
            "role, paid, start, end, last_seen, declared, url) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            [(cc, source, i["member_key"], i["member_ref"], i["name"], i["category"], i["text"],
              i["role"], i["paid"], i["start"], i["end"], today, i.get("declared"), i.get("url"))
             for i in interests])
        old = conn.execute("SELECT full_ran FROM mi_runs WHERE cc=? AND source=?",
                           (cc, source)).fetchone()
        conn.execute(
            "INSERT OR REPLACE INTO mi_runs (cc, source, last_seen, full_ran, groups, interests, note) "
            "VALUES (?,?,?,?,?,?,?)",
            (cc, source, today, today if full else (old[0] if old else None), len(groups),
             len(interests), note))
    return len(groups), len(interests)


def replace_member(conn, cc, source, member_key, today, groups, note):
    """Swap ONE member's rows of a source read member by member (ParlInfo:
    tools/ca_parlinfo.py), and restamp the source's mi_runs row with its
    totals. full_ran stays NULL: a member-by-member source is never read
    whole in one run. `note` is a callable (members) -> str."""
    with conn:
        conn.execute("DELETE FROM mi_groups WHERE cc=? AND source=? AND member_key=?",
                     (cc, source, member_key))
        conn.executemany(
            "INSERT INTO mi_groups (cc, source, member_key, member_ref, name, kind, group_type, "
            "group_key, group_name, role, start, end, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            [(cc, source, member_key, g["member_ref"], g["name"], g["kind"], g["group_type"],
              g["group_key"], g["group_name"], g["role"], g["start"], g["end"], today)
             for g in groups])
        n = conn.execute("SELECT COUNT(*), COUNT(DISTINCT member_key) FROM mi_groups WHERE cc=? "
                         "AND source=?", (cc, source)).fetchone()
        conn.execute("INSERT OR REPLACE INTO mi_runs (cc, source, last_seen, full_ran, groups, "
                     "interests, note) VALUES (?, ?, ?, NULL, ?, 0, ?)",
                     (cc, source, today, n[0], note(n[1])))


def download_row(conn, url):
    """(last_modified, etag, size, last_seen, fetched) for a big file, or None."""
    return conn.execute("SELECT last_modified, etag, size, last_seen, fetched FROM mi_downloads "
                        "WHERE url=?", (url,)).fetchone()


def record_download(conn, url, today, headers=None, fetched=False):
    """Stamp a conditional check (last_seen) and, when the file was read, its new
    validators and `fetched` (France's HATVP declarations, src/fr_hatvp.py)."""
    h = {k.lower(): v for k, v in (headers or {}).items()}
    old = download_row(conn, url)
    size = h.get("content-length")
    with conn:
        conn.execute(
            "INSERT INTO mi_downloads (url, last_modified, etag, size, last_seen, fetched) "
            "VALUES (?,?,?,?,?,?) ON CONFLICT(url) DO UPDATE SET "
            "last_modified=excluded.last_modified, etag=excluded.etag, size=excluded.size, "
            "last_seen=excluded.last_seen, fetched=excluded.fetched",
            (url,
             h.get("last-modified") or (old[0] if old else None),
             h.get("etag") or (old[1] if old else None),
             int(size) if size and str(size).isdigit() else (old[2] if old else None),
             today, today if fetched else (old[4] if old else None)))


def member_keys(conn, sql):
    """The store's member keys (a set), or None when the table is absent or
    empty: a collector then keeps every row rather than none."""
    try:
        got = {str(r[0]) for r in conn.execute(sql)}
    except sqlite3.Error:
        return None
    return got or None


# --- which groups are on our ground ----------------------------------------------------

def load_flags(path=CONFIG):
    """{cc: [(compiled pattern, areas, why)]} from config/member-intel-groups.yaml."""
    if not os.path.exists(path):
        return {}
    import yaml
    with open(path, encoding="utf-8") as fh:
        raw = yaml.safe_load(fh) or {}
    out = {}
    for cc, rules in raw.items():
        for r in rules or []:
            out.setdefault(cc, []).append(
                (re.compile(r["match"], re.I), tuple(r.get("areas") or ()), r.get("why") or ""))
    return out


def fold(text):
    from src.noise import fold as _fold
    return _fold(text or "")


def flag(flags, cc, group_name):
    """(areas, why) when a group's name is on our ground for this country, else None."""
    name = fold(group_name)
    for pat, areas, why in flags.get(cc, ()):
        if pat.search(name):
            return areas, why
    return None


# --- what the profiles read ---------------------------------------------------------------

def rows_for(conn, cc):
    """(groups, interests) for a country, current rows only, as dicts."""
    if not has_tables(conn):
        return [], []
    conn.row_factory = sqlite3.Row
    groups = [dict(r) for r in conn.execute(
        "SELECT * FROM mi_groups WHERE cc=? ORDER BY kind, group_name, role", (cc,))]
    interests = [dict(r) for r in conn.execute(
        "SELECT * FROM mi_interests WHERE cc=? ORDER BY category, text", (cc,))]
    return groups, interests


def sources_line(conn, cc):
    """'br-frentes 11 October 2026 (3,412 rows); ...' for the profile notes."""
    if not has_tables(conn):
        return None
    got = conn.execute("SELECT source, last_seen, groups, interests FROM mi_runs WHERE cc=? "
                       "ORDER BY source", (cc,)).fetchall()
    return "; ".join("{0} read {1} ({2} row(s))".format(s, r, (g or 0) + (i or 0))
                     for s, r, g, i in got) or None


# --- the parsers (pure; fixtures in tests/fixtures/member_intel/) ---------------------------

# Brazil -----------------------------------------------------------------------------------

def parse_br_fronts(pages):
    """[{id, titulo}] from the pages of /frentes?idLegislatura=57."""
    out = []
    for page in pages:
        for f in (page or {}).get("dados") or []:
            if f.get("id") and f.get("titulo"):
                out.append({"id": str(f["id"]), "titulo": clean(f["titulo"])})
    return out


def parse_br_front_members(front, reply):
    return [group(member_key="camara-{0}".format(d["id"]), member_ref=d["id"], name=d.get("nome"),
                  kind="cross_party", group_type="Frente parlamentar", group_key=front["id"],
                  group_name=front["titulo"], role=d.get("titulo"), start=d.get("dataInicio"),
                  end=d.get("dataFim"))
            for d in (reply or {}).get("dados") or [] if d.get("id")]


def br_organ_kind(name):
    n = fold(name)
    if "inquerito" in n or n.startswith("cpi"):
        return "inquiry"
    if "comissao" in n or "conselho de etica" in n:
        return "committee"
    if "frente" in n:
        return "cross_party"
    if "delegacao" in n or "grupo parlamentar" in n:
        return "delegation"
    return "other"


def parse_br_organs(reply, today):
    """Open memberships from the bulk file orgaosDeputados-L57.json (one row
    per deputy per organ and cargo; dataFim '' while open)."""
    out = []
    for d in (reply or {}).get("dados") or []:
        end = iso(d.get("dataFim"))
        if end and end < today:
            continue
        m = re.search(r"/deputados/(\d+)", d.get("uriDeputado") or "")
        o = re.search(r"/orgaos/(\d+)", d.get("uriOrgao") or "")
        if not m:
            continue
        organ = d.get("nomePublicacaoOrgao") or d.get("nomeOrgao")
        out.append(group(member_key="camara-{0}".format(m.group(1)), member_ref=m.group(1),
                         name=d.get("nomeDeputado"),
                         kind=br_organ_kind(d.get("nomeOrgao") or organ),
                         group_type=d.get("siglaOrgao"), group_key=o.group(1) if o else organ,
                         group_name=organ, role=d.get("cargo"), start=d.get("dataInicio"),
                         end=end))
    return out


def br_rotation(fronts, today, weeks=8):
    """This week's share of every front, so that all are read within `weeks`
    runs (ISO week number modulo `weeks`, fronts in id order)."""
    week = datetime.date.fromisoformat(today).isocalendar()[1] % weeks
    ordered = sorted(fronts, key=lambda f: int(f["id"]) if f["id"].isdigit() else 0)
    return [f for i, f in enumerate(ordered) if i % weeks == week]


# Netherlands ------------------------------------------------------------------------------

def parse_nl_seats(rows, substitute=False, keep=None):
    out = []
    for r in rows:
        zetel = r.get("CommissieZetel") or {}
        com = zetel.get("Commissie") or {}
        pid = r.get("Persoon_Id")
        if not pid or r.get("Verwijderd") or com.get("Verwijderd") or com.get("DatumInactief"):
            continue
        if keep is not None and pid not in keep:
            continue
        # The contactgroepen (bilateral, with the Bundestag, the Belgian, French,
        # British and US parliaments) are the Kamer's cross-party groups: kind
        # cross_party since 21 October 2026 (UK-parity package 8).
        contact = (com.get("Soort") == "Contactgroepen" or
                   clean(com.get("NaamNL")).lower().startswith("contactgroep"))
        out.append(group(member_key=pid, member_ref=pid,
                         kind="cross_party" if contact else "committee",
                         group_type=com.get("Inhoudsopgave") or com.get("Soort"),
                         group_key=com.get("Id"), group_name=com.get("NaamNL") or com.get("NaamWebNL"),
                         role=r.get("Functie") or ("Plv. lid" if substitute else "Lid"),
                         start=r.get("Van"), end=r.get("TotEnMet")))
    return out


def parse_nl_nevenfuncties(rows, keep=None):
    out = []
    for r in rows:
        pid = r.get("PersoonId")
        if not pid or r.get("Verwijderd"):
            continue
        if keep is not None and pid not in keep:
            continue
        out.append(interest(member_key=pid, member_ref=pid, category="Nevenfunctie",
                            text=r.get("Omschrijving"), paid=r.get("VergoedingSoort"),
                            start=r.get("PeriodeVan"), end=r.get("PeriodeTotEnMet")))
    return out


# Switzerland -----------------------------------------------------------------------------

def ch_committee_kind(type_name, name):
    n = fold("{0} {1}".format(type_name or "", name or ""))
    if "untersuchung" in n or "puk" in n.split():
        return "inquiry"
    if "delegation" in n:
        return "delegation"
    return "committee"


def parse_ch_committees(rows):
    out = []
    for r in rows:
        if not r.get("PersonNumber") or not r.get("CommitteeName"):
            continue
        out.append(group(member_key=str(r["PersonNumber"]), member_ref=r["PersonNumber"],
                         name="{0} {1}".format(r.get("FirstName") or "", r.get("LastName") or ""),
                         kind=ch_committee_kind(r.get("CommitteeTypeName"), r["CommitteeName"]),
                         group_type=r.get("CommitteeTypeName"),
                         group_key=r.get("CommitteeNumber"), group_name=r["CommitteeName"],
                         role=r.get("CommitteeFunctionName")))
    return out


def parse_ch_interests(rows):
    out = []
    for r in rows:
        if not r.get("PersonNumber") or not r.get("InterestName"):
            continue
        paid = r.get("Paid")
        out.append(interest(member_key=str(r["PersonNumber"]), member_ref=r["PersonNumber"],
                            name="{0} {1}".format(r.get("FirstName") or "", r.get("LastName") or ""),
                            category=r.get("InterestTypeText"), text=r["InterestName"],
                            role=r.get("FunctionInAgencyText"),
                            paid=None if paid is None else ("bezahlt" if paid else "ehrenamtlich")))
    return out


# Poland ----------------------------------------------------------------------------------

PL_KINDS = {"INVESTIGATIVE": "inquiry", "STANDING": "committee", "EXTRAORDINARY": "committee"}


def parse_pl_committees(reply, term):
    out = []
    for c in reply or []:
        for m in c.get("members") or []:
            if m.get("id") is None:
                continue
            out.append(group(member_key="{0}/{1}".format(term, m["id"]), member_ref=m["id"],
                             name="{0} {1}".format(m.get("firstName") or "", m.get("lastName") or ""),
                             kind=PL_KINDS.get(c.get("type"), "committee"),
                             group_type=c.get("type"), group_key=c.get("code"),
                             group_name=c.get("name"), role=m.get("function") or "członek",
                             start=m.get("joinDate")))
    return out


# France ----------------------------------------------------------------------------------

# AMO organ types kept, and what each is. GA (friendship groups), the
# political groups and parties, the constituencies, the government and
# ministries are not memberships this layer is about.
FR_TYPES = {
    "COMPER": "committee", "CNPS": "committee", "COMNL": "committee", "CMP": "committee",
    "CNPE": "inquiry",
    "DELEG": "delegation", "DELEGBUREAU": "delegation", "OFFPAR": "delegation",
    "API": "delegation",
    "GE": "cross_party", "GEVI": "cross_party",
    "MISINFO": "other", "MISINFOCOM": "other", "MISINFOPRE": "other", "ORGEXTPARL": "other",
}


def _as_list(x):
    return x if isinstance(x, list) else ([] if x is None else [x])


def _ref(x):
    return x.get("#text") if isinstance(x, dict) else x


def parse_fr_amo(raw):
    """Memberships from the AMO10 zip's bytes: the organs it ships, and each
    acteur's active mandates in a kept organ type."""
    z = zipfile.ZipFile(io.BytesIO(raw))
    organs = {}
    for n in z.namelist():
        if "/organe/" in n:
            o = json.loads(z.read(n)).get("organe") or {}
            organs[_ref(o.get("uid"))] = (o.get("libelle"), o.get("codeType"))
    out = []
    for n in z.namelist():
        if "/acteur/" not in n:
            continue
        a = json.loads(z.read(n)).get("acteur") or {}
        uid = _ref(a.get("uid"))
        ident = (a.get("etatCivil") or {}).get("ident") or {}
        name = "{0} {1}".format(ident.get("prenom") or "", ident.get("nom") or "")
        for m in _as_list((a.get("mandats") or {}).get("mandat")):
            kind = FR_TYPES.get(m.get("typeOrgane"))
            if not kind or m.get("dateFin"):
                continue
            for ref in _as_list((m.get("organes") or {}).get("organeRef")):
                label, code = organs.get(_ref(ref), (None, None))
                out.append(group(member_key=uid, member_ref=uid, name=name, kind=kind,
                                 group_type=code or m.get("typeOrgane"), group_key=_ref(ref),
                                 group_name=label or _ref(ref),
                                 role=(m.get("infosQualite") or {}).get("libQualite"),
                                 start=m.get("dateDebut")))
    return out


# Italy -----------------------------------------------------------------------------------

def it_organ_kind(name):
    n = fold(name)
    if "inchiesta" in n:
        return "inquiry"
    if "delegazione" in n:
        return "delegation"
    if "commissione" in n or "giunta" in n or "comitato" in n:
        return "committee"
    return "other"


def parse_it_camera(bindings):
    out, seen = [], set()
    for b in bindings:
        d = b.get("d") or ""
        m = re.search(r"/d(\d+)_\d+$", d)
        ref = m.group(1) if m else d
        org = b.get("org") or ""
        title = b.get("title") or re.sub(r"\s*\([\d.]+-?[\d.]*\)?$", "", b.get("label") or "")
        key = (ref, org, b.get("type"), b.get("start"))
        if b.get("end") or key in seen:
            continue
        seen.add(key)
        out.append(group(member_ref=ref, name="{0} {1}".format(b.get("first") or "",
                                                               b.get("surname") or ""),
                         kind=it_organ_kind(title), group_type=None,
                         group_key=org.rsplit("/", 1)[-1], group_name=title,
                         role=b.get("type"), start=b.get("start")))
    return out


def q_it_camera(leg):
    return ("PREFIX ocd: <http://dati.camera.it/ocd/>\n"
            "PREFIX dc: <http://purl.org/dc/elements/1.1/>\n"
            "PREFIX foaf: <http://xmlns.com/foaf/0.1/>\n"
            "SELECT ?d ?first ?surname ?org ?title ?label ?type ?start ?end WHERE {{ "
            "?d a ocd:deputato ; ocd:rif_leg <http://dati.camera.it/ocd/legislatura.rdf/"
            "repubblica_{0}> ; ocd:membro ?m . ?m ocd:rif_organo ?org . "
            "OPTIONAL {{ ?d foaf:firstName ?first }} OPTIONAL {{ ?d foaf:surname ?surname }} "
            "OPTIONAL {{ ?org dc:title ?title }} "
            "OPTIONAL {{ ?m <http://www.w3.org/2000/01/rdf-schema#label> ?label }} "
            "OPTIONAL {{ ?m dc:type ?type }} OPTIONAL {{ ?m ocd:startDate ?start }} "
            "OPTIONAL {{ ?m ocd:endDate ?end }} }}").format(int(leg))


# Austria ---------------------------------------------------------------------------------

def parse_at_committees(reply, keep=None):
    """Rows of list 250: [GP, sort, Funktion, label, nrbr, url, PAD, fromDate,
    Ausschuss, Gremium, gp_text, BEGINNDATUM_ISO, ...]. The Bundesrat has no
    periods: its list holds every function since 1945, the current ones marked
    'BR-aktuell' in the nrbr column; only those are kept."""
    out = []
    for r in (reply or {}).get("rows") or []:
        if len(r) < 12 or not r[6] or not r[8] or r[4] == "BR":
            continue
        pad = str(r[6])
        if keep is not None and pad not in keep:
            continue
        name = clean(r[8])
        n = fold(name)
        kind = "inquiry" if "untersuchungsausschuss" in n else (
            "delegation" if "delegation" in n else "committee")
        out.append(group(member_key=pad, member_ref=pad, kind=kind, group_type=r[9],
                         group_key="{0}:{1}".format(r[0], name), group_name=name,
                         role=r[2], start=r[11]))
    return out


# Germany ---------------------------------------------------------------------------------

DE_SITE = "https://www.bundestag.de"
DE_INDEX = DE_SITE + "/ausschuesse"
DE_SKIP = ("weitere_gremien",)
# Sub-bodies listed under a committee (Unterausschüsse, the Kinderkommission,
# the Vertrauensgremium); a hearing or a sitting page has a number in it.
DE_SUB_SKIP = re.compile(r"\d|anhoerung|sitzung|termine|tagesordnung|wp\d", re.I)
DE_CARD = re.compile(r'(?s)<a title="([^"]*)" href="[^"]*/biografien/[^"]*-(\d+)" data-id="\d+"'
                     r'.*?</a>')
DE_P = re.compile(r'(?s)<p class="bt-teaser-person-mitgliedschaft"[^>]*>(.*?)</p>')
DE_FRAKTION = re.compile(r'(?s)<p class="bt-person-fraktion">(.*?)</p>')
DE_FUNKTION = re.compile(r'(?s)<p class="bt-person-funktion">(.*?)</p>')
DE_MEMBERS_URL = re.compile(r'data-dataloader-url="(/ajax/member/de/ausschuesse/[^"]+)"')
DE_TITLE = re.compile(r"<title>\s*(.*?)\s*(?:-\s*Deutscher Bundestag)?\s*</title>", re.S)
DE_ROLE = {"ordentliche mitglieder": "ordentliches Mitglied",
           "stellvertretende mitglieder": "stellvertretendes Mitglied"}
# abgeordnetenwatch's sidejobs (Nebentätigkeiten as data, CC0). Built OFF on
# 16 October 2026; ON since 19 October 2026 at Chris's request (branch
# country-member-records): the written permission of 16 October 2026
# (robots_guard.PERMISSIONS, #229) covers the API prefix and MP profiles, of
# which the Nebentätigkeiten are a part. DE_SIDEJOBS=0 switches it off.
# A page of 1,000 a request, 2.5 s apart (#196): well inside "at most 1
# request per second, 30 per minute".
DE_SIDEJOBS = ("https://www.abgeordnetenwatch.de/api/v2/sidejobs?"
               "mandates%5Bentity.parliament_period%5D={0}&range_start={1}&range_end={2}")
DE_PERIOD = "161"
DE_PAGE = 1000
DE_SIDEJOBS_GAP = 2.5


def de_committee_links(markup):
    """['/ausschuesse/<slug>', '/ausschuesse/<slug>/<sub>'] from the index:
    every committee and the bodies listed under one, never a hearing page."""
    out = []
    for path in re.findall(r'href="(/ausschuesse/[^"#?]+)"', markup or ""):
        parts = path.strip("/").split("/")
        if len(parts) == 2 and parts[1] not in DE_SKIP:
            out.append(path)
        elif len(parts) == 3 and not DE_SUB_SKIP.search(parts[2]):
            out.append(path)
    return list(dict.fromkeys(out))


def de_committee_page(markup):
    """(the committee's name, the members fragment's path or None)."""
    t = DE_TITLE.search(markup or "")
    m = DE_MEMBERS_URL.search(markup or "")
    return (html_text(t.group(1)) if t else None), (m.group(1) if m else None)


def html_text(fragment):
    import html as _html
    return clean(_html.unescape(re.sub(r"<[^>]+>", " ", fragment or ""))).replace("\u00ad", "")


def de_name(printed):
    """'Esken, Saskia' -> 'Saskia Esken'; 'Storch, Beatrix von' -> 'Beatrix von Storch'."""
    last, _, first = (printed or "").partition(",")
    first = first.strip()
    particle = ""
    m = re.search(r"\s+(von|zu|van|de|von der|von und zu)$", first)
    if m:
        particle, first = m.group(1), first[:m.start()].strip()
    return clean(" ".join(x for x in (first, particle, last.strip()) if x))


def parse_de_committee(markup, committee, group_key, keys=None):
    """mi_groups rows for one committee's members fragment: the member as
    printed, the Bundestag's own biography id (member_ref), ordinary or
    deputy membership and any function ('Vorsitzende', 'Obmann'), verbatim.
    `keys` maps a folded name to the store's de_members key (one Bundestag
    member of the current term), or None."""
    out = []
    for m in DE_CARD.finditer(markup or ""):
        block = m.group(0)
        member = DE_P.search(block)
        func = DE_FUNKTION.search(block)
        frak = DE_FRAKTION.search(block)
        role = DE_ROLE.get(html_text(member.group(1)).lower(), html_text(member.group(1))) \
            if member else None
        if func and html_text(func.group(1)):
            role = "{0}; {1}".format(html_text(func.group(1)), role) if role else \
                html_text(func.group(1))
        name = de_name(html_text(m.group(1)))
        n = fold(re.sub(r"\b(Dr|Prof)\.\s*", "", name))
        kind = "inquiry" if "untersuchungsausschuss" in fold(committee) else "committee"
        out.append(group(member_key=(keys or {}).get(n), member_ref=m.group(2), name=name,
                         kind=kind, group_type=html_text(frak.group(1)) if frak else None,
                         group_key=group_key, group_name=committee, role=role))
    return out


def de_keys(conn):
    """{folded 'First Last': person_id} for the Bundestag's current members
    whose name is unique (titles left out); the rest resolve by name at
    render time, or not at all."""
    got = {}
    try:
        rows = conn.execute("SELECT person_id, name FROM de_members WHERE parliament='5' AND "
                            "legislature=?", (DE_PERIOD,)).fetchall()
    except sqlite3.Error:
        return {}
    for pid, name in rows:
        n = fold(re.sub(r"\b(Dr|Prof)\.\s*", "", name or ""))
        got.setdefault(n, []).append(str(pid))
    return {k: v[0] for k, v in got.items() if len(v) == 1}


def de_mandates(conn):
    """Every current-term Bundestag mandate id in the store (de_members)."""
    try:
        return {str(r[0]) for r in conn.execute(
            "SELECT person_id FROM de_members WHERE parliament='5' AND legislature=?",
            (DE_PERIOD,))}
    except sqlite3.Error:
        return set()


def parse_de_sidejobs(reply, keep=None):
    """mi_interests rows from abgeordnetenwatch's sidejobs: the member's own
    declared activity (label, organisation), the published income level
    where there is one, the date it was last changed. Never anyone else's.
    A sidejob lists every mandate of its holder (earlier terms too); `keep`,
    the current term's mandate ids, keeps one row per sidejob (19 October
    2026: 6,888 rows for 4,677 sidejobs without it)."""
    out = []
    for d in (reply or {}).get("data") or []:
        for mandate in d.get("mandates") or []:
            if keep and str(mandate.get("id")) not in keep:
                continue
            org = (d.get("sidejob_organization") or {}).get("label")
            text = clean(d.get("label"))
            if org:
                text = "{0}, {1}".format(text, clean(org)) if text else clean(org)
            level = d.get("income_level")
            out.append(interest(member_key=str(mandate.get("id")),
                                member_ref=str(mandate.get("id")),
                                name=re.sub(r"\s*\([^()]*\d{4}[^()]*\)\s*$", "",
                                            mandate.get("label") or ""),
                                category=d.get("job_title_extra"), text=text,
                                paid="income level {0}".format(level) if level else None,
                                declared=d.get("data_change_date")))
    return out


def fetch_de(conn, client, today, log=print, **_):
    """Germany: every Bundestag committee's members from the Bundestag's own
    committee pages (the index, each committee's page, its members
    fragment: about 75 requests, robots.txt asked through the guard); and
    the Nebentätigkeiten from abgeordnetenwatch (off with DE_SIDEJOBS=0)."""
    from src.robots_guard import guard
    g = guard(client, FEED)
    keys = de_keys(conn)
    rows, read, missing = [], 0, []
    for path in de_committee_links(g.get_text(DE_INDEX, FEED, "de-ausschuesse")):
        slug = path.strip("/").replace("/", "-")
        name, members = de_committee_page(g.get_text(DE_SITE + path, FEED, "de-" + slug[:80]))
        if not members or not name:
            missing.append(slug)
            continue
        rows += parse_de_committee(g.get_text(DE_SITE + members, FEED,
                                              "de-members-" + slug[:80]), name, slug, keys)
        read += 1
    if not read:
        raise ValueError("no Bundestag committee's members were read")
    log("  de: {0} committee seat(s) in {1} bod(ies); {2} matched to a store member; no "
        "member list on {3}".format(len(rows), read, sum(1 for r in rows if r["member_key"]),
                                   ", ".join(missing) or "none"))
    out = {"de-ausschuesse": (rows, [], True, "{0} bodies read".format(read))}
    if os.environ.get("DE_SIDEJOBS", "1") != "0":
        # Through the guard: robots_guard.PERMISSIONS holds abgeordnetenwatch's
        # written permission for /api/v2/ (16 October 2026), so no robots.txt
        # read; its fair-use limit (at most 1 request a second, 30 a minute)
        # is kept by the 2.5 s host throttle of #196.
        if getattr(client, "set_host_throttle", None):
            client.set_host_throttle("www.abgeordnetenwatch.de", DE_SIDEJOBS_GAP)
        ints, start = [], 0
        current = de_mandates(conn)
        while True:
            got = g.get_json(DE_SIDEJOBS.format(DE_PERIOD, start, DE_PAGE), FEED,
                             "de-sidejobs-{0}".format(start))
            ints += parse_de_sidejobs(got, keep=set(keys.values()) | current)
            total = (((got or {}).get("meta") or {}).get("result") or {}).get("total") or 0
            start += DE_PAGE
            if start >= total or not (got or {}).get("data"):
                break
        from src import member_registers as mr
        kept = mr.keep(ints)
        log("  de: {0} Nebentätigkeit(en) from abgeordnetenwatch, {1} naming a relative "
            "dropped".format(len(kept), len(ints) - len(kept)))
        ints = kept
        out["de-nebentaetigkeiten"] = ([], ints, True, "abgeordnetenwatch sidejobs (CC0)")
    # The Parlamentariergruppen's boards (21 October 2026).
    return _with(out, "de-parlamentariergruppen", fetch_de_groups, log, conn, client, today)


# --- the fetchers ---------------------------------------------------------------------------

BR_API = "https://dadosabertos.camara.leg.br/api/v2"
BR_LEGISLATURE = 57
BR_ORGANS = "https://dadosabertos.camara.leg.br/arquivos/orgaosDeputados/json/orgaosDeputados-L{0}.json"
NL_API = "https://gegevensmagazijn.tweedekamer.nl/OData/v4/2.0/"
CH_API = "https://ws.parlament.ch/odata.svc/"
PL_API = "https://api.sejm.gov.pl/sejm"
PL_TERM = 10
FR_AMO10 = ("https://data.assemblee-nationale.fr/static/openData/repository/{0}/amo/"
            "deputes_actifs_mandats_actifs_organes/"
            "AMO10_deputes_actifs_mandats_actifs_organes.json.zip")
FR_LEGISLATURE = 17
IT_CAMERA_SPARQL = "https://dati.camera.it/sparql"
IT_LEGISLATURE = 19
AT_LIST_250 = "https://www.parlament.gv.at/Filter/api/filter/data/250?js=eval&showAll=true"
AT_GP = "XXVIII"


def _odata_q(**params):
    return "&".join("{0}={1}".format(k.replace("_", "$", 1) if k.startswith("_") else k,
                                     quote(v, safe="(),'=$*")) for k, v in params.items())


def fetch_br(conn, client, today, log=print, full=False, flags=None):
    """Brazil: every sitting deputy's organs (one bulk file); the fronts on our
    ground every run, and an eighth of the rest in rotation, so every front is
    re-read within eight weeks (each front's members are one request of 3 s or
    so: all 320 at once would take a quarter of an hour). `full` reads every
    front now."""
    flags = load_flags() if flags is None else flags
    out = {}
    # Asked gzipped (21 October 2026): 7.8 MB broke off mid-download on the
    # Mini four times on 17 October; 305 KB compressed (src/attendance.BR_HOST).
    from src import attendance
    attendance.gzip_br(client)
    organs = parse_br_organs(client.get_json(BR_ORGANS.format(BR_LEGISLATURE), FEED,
                                             "br-orgaos-L{0}".format(BR_LEGISLATURE)), today)
    out["br-orgaos"] = (organs, [], True, None)
    log("  br: {0} open organ membership(s)".format(len(organs)))
    pages, page = [], 1
    while True:
        got = client.get_json("{0}/frentes?idLegislatura={1}&itens=100&pagina={2}".format(
            BR_API, BR_LEGISLATURE, page), FEED, "br-frentes-{0}".format(page))
        pages.append(got)
        if not got.get("dados") or len(got["dados"]) < 100:
            break
        page += 1
    fronts = parse_br_fronts(pages)
    ours = [f for f in fronts if flag(flags, "br", f["titulo"])]
    chosen = fronts if full else ours + [f for f in br_rotation(fronts, today) if f not in ours]
    rows = []
    for f in chosen:
        rows += parse_br_front_members(f, client.get_json(
            "{0}/frentes/{1}/membros".format(BR_API, f["id"]), FEED,
            "br-frente-{0}".format(f["id"])))
    # Last run's rows stand for the fronts not read this week (a front no
    # longer listed for the legislature is dropped).
    chosen_ids = {f["id"] for f in chosen}
    listed = {f["id"] for f in fronts}
    cols = ("member_key", "member_ref", "name", "kind", "group_type", "group_key",
            "group_name", "role", "start", "end")
    for r in conn.execute("SELECT {0} FROM mi_groups WHERE cc='br' AND "
                          "source='br-frentes'".format(", ".join(cols))):
        if r[5] not in chosen_ids and r[5] in listed:
            rows.append(dict(zip(cols, tuple(r))))
    out["br-frentes"] = (rows, [], full, "{0} of {1} front(s) read this run".format(
        len(chosen), len(fronts)))
    log("  br: {0} of {1} front(s) read ({2} on our ground{3})".format(
        len(chosen), len(fronts), len(ours), ", every front" if full else ", rest in rotation"))
    # The TSE's declared assets of members in office (21 October 2026).
    from src import member_registers as mr
    return _with_sources(out, "br-tse-bens", mr.fetch_br, log, conn, client, today)


def _nl_all(client, entity, query, slug):
    rows, url, n = [], "{0}{1}?{2}".format(NL_API, entity, query), 0
    while url:
        got = client.get_json(url, FEED, "{0}-{1}".format(slug, n))
        rows += got.get("value") or []
        url = got.get("@odata.nextLink")
        n += 1
    return rows


def fetch_nl(conn, client, today, log=print, **_):
    keep = member_keys(conn, "SELECT persoon_id FROM nl_members")
    expand = "CommissieZetel($expand=Commissie)"
    seats = parse_nl_seats(_nl_all(client, "CommissieZetelVastPersoon", _odata_q(
        _filter="Verwijderd eq false and TotEnMet eq null", _expand=expand), "nl-vast"), keep=keep)
    seats += parse_nl_seats(_nl_all(client, "CommissieZetelVervangerPersoon", _odata_q(
        _filter="Verwijderd eq false and TotEnMet eq null", _expand=expand), "nl-vervanger"),
        substitute=True, keep=keep)
    neven = parse_nl_nevenfuncties(_nl_all(client, "PersoonNevenfunctie", _odata_q(
        _filter="Verwijderd eq false and (PeriodeTotEnMet eq null or IsActief eq true)"),
        "nl-neven"), keep=keep)
    log("  nl: {0} committee seat(s), {1} nevenfunctie(s)".format(len(seats), len(neven)))
    return {"nl-commissies": (seats, [], True, None), "nl-nevenfuncties": ([], neven, True, None)}


def _ch_all(client, entity, slug, page=1000):
    rows, skip = [], 0
    while True:
        got = client.get_json("{0}{1}?$filter=Language%20eq%20'DE'&$top={2}&$skip={3}"
                              "&$format=json".format(CH_API, entity, page, skip), FEED,
                              "{0}-{1}".format(slug, skip))
        batch = got.get("d") or []
        if isinstance(batch, dict):
            batch = batch.get("results") or []
        rows += batch
        if len(batch) < page:
            return rows
        skip += page


def fetch_ch(conn, client, today, log=print, **_):
    keep = member_keys(conn, "SELECT person_number FROM ch_members WHERE active=1")
    coms = [g for g in parse_ch_committees(_ch_all(client, "MemberCommittee", "ch-committees"))
            if keep is None or g["member_key"] in keep]
    ints = [i for i in parse_ch_interests(_ch_all(client, "PersonInterest", "ch-interests"))
            if keep is None or i["member_key"] in keep]
    log("  ch: {0} committee membership(s), {1} declared interest(s)".format(len(coms),
                                                                             len(ints)))
    out = {"ch-committees": (coms, [], True, None), "ch-interests": ([], ints, True, None)}
    # The registers of parliamentary and friendship groups (Art. 63 ParlG),
    # 21 October 2026 (UK-parity package 8): a failure is a [gap] line.
    return _with_sources(out, "ch-gruppen", fetch_ch_groups, log, conn, client, today)


def fetch_pl(conn, client, today, log=print, **_):
    rows = parse_pl_committees(client.get_json("{0}/term{1}/committees".format(PL_API, PL_TERM),
                                               FEED, "pl-committees"), PL_TERM)
    log("  pl: {0} committee membership(s)".format(len(rows)))
    out = {"pl-committees": (rows, [], True, None)}
    # The bilateral groups (Sejm API), 21 October 2026 (UK-parity package 8).
    return _with(out, "pl-bilateralne", fetch_pl_groups, log, conn, client, today)


def fetch_fr(conn, client, today, log=print, **_):
    raw = client.get_bytes(FR_AMO10.format(FR_LEGISLATURE), FEED, "fr-amo10")
    rows = parse_fr_amo(raw)
    log("  fr: {0} membership(s) from AMO10".format(len(rows)))
    return {"fr-organes": (rows, [], True, None)}


def fetch_it(conn, client, today, log=print, **_):
    url = "{0}?query={1}&format={2}".format(IT_CAMERA_SPARQL, quote(q_it_camera(IT_LEGISLATURE)),
                                           quote("application/sparql-results+json"))
    got = client.get_json(url, FEED, "it-camera-organi")
    bindings = [{k: v.get("value") for k, v in b.items()}
                for b in (got.get("results") or {}).get("bindings") or []]
    rows = parse_it_camera(bindings)
    log("  it: {0} Camera organ membership(s)".format(len(rows)))
    out = {"it-camera-organi": (rows, [], True, "Camera only; the Senate's SPARQL refuses us")}
    # The IPU group's bilateral sections' presidents (23 October 2026: Chris, 'source the data where we are short').
    return _with(out, "it-uip-sezioni", fetch_it_groups, log, conn, client, today)


def fetch_at(conn, client, today, log=print, **_):
    keep = member_keys(conn, "SELECT pad FROM at_members")
    rows = []
    for gp in (AT_GP, "BR"):
        rows += parse_at_committees(client.post_json(AT_LIST_250, json.dumps({"GP": [gp]}), FEED,
                                                     "at-ausschuesse-{0}".format(gp)), keep=keep)
    log("  at: {0} committee function(s)".format(len(rows)))
    out = {"at-ausschuesse": (rows, [], True, None)}
    # The § 9 BezBegrBVG register (src/member_registers.py; 23 October 2026:
    # Chris, 'source the data where we are short'): a failure is a [gap] line.
    from src import member_registers as mr
    out = _with_sources(out, "at-unvtrans", mr.fetch_at, log, conn, client, today)
    # The bilateral parliamentary groups (the Parliament's list), 21 October
    # 2026 (UK-parity package 8): a failure is a [gap] line.
    return _with(out, "at-bilaterale-gruppen", fetch_at_groups, log, conn, client, today)


# Croatia (20 October 2026) ----------------------------------------------------------------

HR_SITE = "https://www.sabor.hr"
HR_LIST = HR_SITE + "/hr/radna-tijela/odbori-i-povjerenstva"
HR_COMMITTEE = re.compile(r'href="(?:/index\.php)?(/hr/radna-tijela/[^"?#]+-\d+-saziv)"')
HR_ROLE = re.compile(r'<h3 class="funkcija-naziv">([^<]+)</h3>')
HR_MEMBER = re.compile(r'<a href="/hr/zastupnici/([a-z0-9-]+-\d+-saziv)">([^<]+)</a>')
HR_TITLE = re.compile(r"(?s)<title>\s*(.*?)\s*(?:\|[^<]*)?</title>")


def hr_committee_links(page):
    return list(dict.fromkeys(HR_COMMITTEE.findall(page or "")))


def parse_hr_committee(page, path, keep=None):
    """Seats on one Sabor committee: each member link under its function
    heading (Predsjednica, Potpredsjednik, Članovi). The appointed outside
    members carry no member link and are never read."""
    import html as _html
    title = HR_TITLE.search(page or "")
    name = clean(_html.unescape(re.sub(r"<[^>]+>", " ", title.group(1)))) if title else path
    start = (page or "").find("membership-view")
    if start < 0:
        return []
    end = page.find("imenovani_clanovi", start)
    block = page[start:end if end > 0 else None]
    marks = [(m.start(), "role", clean(_html.unescape(m.group(1)))) for m in HR_ROLE.finditer(block)]
    marks += [(m.start(), "member", (m.group(1), clean(_html.unescape(m.group(2)))))
              for m in HR_MEMBER.finditer(block)]
    out, role = [], None
    for _pos, what, value in sorted(marks, key=lambda x: x[0]):
        if what == "role":
            role = value
            continue
        slug, printed = value
        if keep is not None and slug not in keep:
            continue
        kind = "inquiry" if "istražn" in name.lower() else "committee"
        out.append(group(member_key=slug, member_ref=slug, name=printed, kind=kind,
                         group_type="Radno tijelo", group_key=path.rsplit("/", 1)[-1],
                         group_name=name, role=role))
    return out


def fetch_hr(conn, client, today, log=print, **_):
    from src.robots_guard import guard
    g = guard(client, FEED)
    keep = member_keys(conn, "SELECT slug FROM hr_members")
    links = hr_committee_links(g.get_text(HR_LIST, FEED, "hr-radna-tijela"))
    if not links:
        raise ValueError("the Sabor's committee list links no committee")
    rows, empty = [], []
    for path in links:
        got = parse_hr_committee(g.get_text(HR_SITE + path, FEED, "hr-" + path.rsplit("/", 1)[-1][:80]),
                                 path, keep)
        if not got:
            empty.append(path.rsplit("/", 1)[-1])
        rows += got
    log("  hr: {0} committee seat(s) on {1} committee(s); none listed on {2}".format(
        len(rows), len(links) - len(empty), ", ".join(empty) or "none"))
    out = {"hr-odbori": (rows, [], True, "{0} committees read".format(len(links) - len(empty)))}
    # The interparliamentary friendship groups (21 October 2026, UK-parity
    # package 8) and the members' own companies (src/member_registers.py):
    # each a [gap] line on failure, never the committees'.
    out = _with(out, "hr-skupine-prijateljstva", fetch_hr_groups, log, conn, client, today)
    from src import member_registers as mr
    return _with_sources(out, "hr-povezana-drustva", mr.fetch_hr, log, conn, client, today)


# Argentina (21 October 2026, UK-parity package 7) --------------------------------------------
#
# The Senate's own committee pages (www.senado.gob.ar, robots.txt allows
# /parlamentario/): the list (/parlamentario/comisiones/, 49 bodies on 21
# October 2026: the Senate's permanent committees, the bicameral committees
# and the Banca de la Mujer), and each body's page (/comisiones/info/<id>),
# whose "Integrantes" table gives every member with Cargo (PRESIDENTE,
# VICEPRESIDENTE, SECRETARIO, VOCAL), Cámara, Bloque and Distrito. A
# senator's name links /senadores/senador/<id>, which is ar_members' key
# 'sen/<id>'; a deputy on a bicameral committee has no link and is kept by
# printed name only (resolved at render: exactly one listed member or
# nothing). The Cámara de Diputados' own committee pages (www.hcdn.gob.ar)
# are not asked: that host is not read at all (Chris, 21 October 2026).
AR_SITE = "https://www.senado.gob.ar"
AR_LIST = AR_SITE + "/parlamentario/comisiones/"
_AR_LINK = re.compile(r"<a[^>]+href=['\"]/parlamentario/comisiones/info/(\d+)['\"][^>]*>(.*?)</a>", re.S)
_AR_ROW = re.compile(r"<tr>(.*?)</tr>", re.S)
_AR_CELL = re.compile(r"<td[^>]*>(.*?)</td>", re.S)
_AR_SENATOR = re.compile(r"/senadores/senador/(\d+)")


def ar_committee_links(page):
    """[(id, name)] of every body the Senate's committee list links, once each."""
    import html as _html
    out = {}
    for cid, label in _AR_LINK.findall(page or ""):
        name = clean(_html.unescape(re.sub(r"<[^>]+>", " ", label)))
        if name and cid not in out:
            out[cid] = name
    return list(out.items())


def parse_ar_committee(page, cid, name, keep=None):
    """Seats on one body: the Integrantes table's rows (photo, name, Cargo,
    Cámara, Bloque, Distrito). `keep`, when given, is the set of ar_members
    keys: a senator not in it keeps only the printed name."""
    import html as _html
    start = (page or "").find('id="Integrantes"')
    if start < 0:
        return []
    end = page.find("</table>", start)
    block = page[start:end if end > 0 else None]
    heads = [clean(_html.unescape(re.sub(r"<[^>]+>", " ", h))).lower()
             for h in re.findall(r"<th[^>]*>(.*?)</th>", block, re.S)]
    col = {h: i for i, h in enumerate(heads)}
    if "nombre y apellido" not in col or "cargo" not in col:
        return []
    bicameral = "cámara" in col           # only the bicameral bodies' tables have a Cámara column
    out = []
    for row in _AR_ROW.findall(block):
        cells = [clean(_html.unescape(re.sub(r"<[^>]+>", " ", c))) for c in _AR_CELL.findall(row)]
        raw_cells = _AR_CELL.findall(row)
        if len(cells) < len(heads):
            continue
        sen = _AR_SENATOR.search(raw_cells[col["nombre y apellido"]])
        printed, role = cells[col["nombre y apellido"]], cells[col["cargo"]]
        chamber = cells[col["cámara"]] if bicameral else "Senado"
        if not printed:
            continue
        key = "sen/{0}".format(sen.group(1)) if sen else None
        if key and keep is not None and key not in keep:
            key = None
        out.append(group(member_key=key, member_ref=key or None, name=printed, kind="committee",
                         group_type="Comisión bicameral ({0})".format(chamber.capitalize()) if bicameral
                         else "Comisión del Senado", group_key=cid, group_name=name,
                         role=role.capitalize() or None))
    return out


def fetch_ar_committees(conn, client, today, log=print, **_):
    from src.robots_guard import guard
    g = guard(client, FEED)
    keep = member_keys(conn, "SELECT member_key FROM ar_members") if conn.execute(
        "SELECT 1 FROM sqlite_master WHERE name = 'ar_members'").fetchone() else None
    links = ar_committee_links(g.get_text(AR_LIST, FEED, "ar-senado-comisiones"))
    if not links:
        raise ValueError("the Senate's committee list links no committee")
    rows, empty = [], []
    for cid, name in links:
        got = parse_ar_committee(g.get_text("{0}/parlamentario/comisiones/info/{1}".format(AR_SITE, cid),
                                            FEED, "ar-senado-comision-{0}".format(cid)), cid, name, keep)
        if not got:
            empty.append(cid)
        rows += got
    log("  ar: {0} committee seat(s) on {1} body(ies) of the Senate's list; none listed on {2}".format(
        len(rows), len(links) - len(empty), ", ".join(empty) or "none"))
    return {"ar-senado-comisiones": (rows, [], True, "{0} of {1} bodies list members".format(
        len(links) - len(empty), len(links)))}


# Chile's Senate (21 October 2026, UK-parity package 7) ---------------------------------------
#
# The Senate's documented public web service (tramitacion.senado.cl/wspublico/,
# robots.txt asked): comisiones.php gives every committee (Permanente,
# Especial, the budget sub-committees) with its members in one XML reply:
# PARLID (cl_members' key 'S-<PARLID>' for a senator), the names, CARGO
# (Senador/a, Diputado/a: a mixed committee lists deputies too, kept by
# printed name) and FUNCION ('presidente' or empty). The e-mail addresses in
# the reply are not read. The Cámara's committee service still lists the
# 2022-26 members (see NOT BUILT) and is not used for seats.
CL_SENATE_COMMITTEES = "https://tramitacion.senado.cl/wspublico/comisiones.php"


def parse_cl_senate_committees(raw, keep=None):
    import xml.etree.ElementTree as ET
    root = ET.fromstring(raw)
    out = []
    for c in root.iter("comision"):
        cid, name = clean(c.findtext("id")), clean(c.findtext("nombre"))
        if not (cid and name):
            continue
        kind_word = clean(c.findtext("tipo")) or None
        for i in c.iter("integrante"):
            pid = clean(i.findtext("PARLID"))
            cargo = clean(i.findtext("CARGO"))
            printed = clean(" ".join(clean(i.findtext(t)) for t in
                                     ("NOMBRE", "APELLIDO_PATERNO", "APELLIDO_MATERNO")))
            if not printed:
                continue
            senator = cargo.lower().startswith("senador")
            key = "S-{0}".format(pid) if senator and pid else None
            if key and keep is not None and key not in keep:
                key = None
            func = clean(i.findtext("FUNCION"))
            out.append(group(member_key=key, member_ref=key, name=printed,
                             kind="inquiry" if "investigadora" in name.lower() else "committee",
                             group_type="Comisión {0} del Senado".format(kind_word.lower())
                             if kind_word else "Comisión del Senado",
                             group_key=cid, group_name="Comisión " + name if not name.lower().startswith(
                                 ("comisión", "comision")) else name,
                             role=func.capitalize() if func else ("Integrante" if senator else cargo)))
    return out


def fetch_cl(conn, client, today, log=print, **_):
    from src.robots_guard import guard
    g = guard(client, FEED)
    keep = member_keys(conn, "SELECT member_key FROM cl_members WHERE chamber = 'senado'") \
        if conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'cl_members'").fetchone() else None
    rows = parse_cl_senate_committees(g.get_bytes(CL_SENATE_COMMITTEES, FEED, "cl-senado-comisiones"),
                                      keep)
    if not rows:
        raise ValueError("the Senate's committee service listed no member")
    bodies = len({r["group_key"] for r in rows})
    log("  cl: {0} Senate committee seat(s) on {1} committee(s)".format(len(rows), bodies))
    out = {"cl-senado-comisiones": (rows, [], True, "{0} committees read".format(bodies))}
    # The legislators' own declared activities and companies (InfoProbidad,
    # src/member_registers.py), 21 October 2026 (UK-parity package 8).
    from src import member_registers as mr
    return _with_sources(out, "cl-infoprobidad", mr.fetch_cl, log, conn, client, today)


# Colombia (21 October 2026, branch co-committees) ---------------------------------------------
#
# Both chambers' own sites, asked through src/robots_guard. Neither publishes
# committee seats as open data: datos.gov.co's member files are the 2018-22
# Senate (sjwx-dr6n) and the 2024-25 Cámara (5pt5-nxdp), so neither is read.
#
# THE CÁMARA. Each committee's "Integrantes" page (a WordPress page, found
# through the site's own search, /wp-json/wp/v2/search, and read through
# /wp-json/wp/v2/pages) loads its members from admin-ajax.php (action
# cargar_contenido_legislatura, the page's comision_id and the legislatura it
# selects by default). robots.txt disallows /wp-admin/ but allows
# admin-ajax.php by name, the route the bill register already uses
# (tools/co_rollcalls.py). The reply is HTML with the seats as GeoJSON
# (geojsonData): a feature per seat with the member's name, cargo
# ('Presidente', 'Vicepresidente', 'Integrante'), agrupación and es_secretaria
# (1 for the committee's staff, left out). Telephone numbers, e-mails and
# offices are in the reply and are not read. 21 committees on 21 October 2026.
#
# THE SENATE. www.senado.gov.co's committee pages (Joomla; /index.php/
# comisiones/<group>/<slug>, every one linked from /index.php/comisiones):
# the Mesa Directiva (Presidente/a, Vicepresidente/a) and the members as the
# page prints them, in one of four layouts ('* Name — Party', '• Name —
# Party', 'Honorable Senadora Name' / 'Honorable Representante a la Cámara
# Name' on the bicameral ones, or an 'Integrantes:' list of upper-case names
# each followed by its party). Secretaries and coordinators are staff, left
# out. Party is not stored (the member list has it).
#
# MEMBER KEYS. co_members keys a member by chamber and folded name
# ('camara/abasolo gomez alejandra gabriela', tools/co_rollcalls.name_key),
# and no source prints an id both share. A seat takes the key only when
# exactly one listed member of that chamber has the name (folded, the same
# words in any order, or every word of a printed name of two words or more:
# src/member_profiles.Roster); otherwise member_key stays NULL with the
# printed name, and the profiles resolve it the same way at render. Senators
# of 2026-2030 are mostly not in co_members (its senators come from the
# 2017-2024 roll-call file), so most Senate seats stay unkeyed.
CO_CAMARA = "https://www.camara.gov.co"
CO_CAMARA_SEARCH = CO_CAMARA + "/wp-json/wp/v2/search?search=integrantes&subtype=page&per_page=100"
CO_CAMARA_PAGES = CO_CAMARA + "/wp-json/wp/v2/pages?include={0}&per_page=100&_fields=id,link,title,content"
CO_CAMARA_AJAX = CO_CAMARA + "/wp-admin/admin-ajax.php"
CO_SENADO = "https://www.senado.gov.co"
CO_SENADO_LIST = CO_SENADO + "/index.php/comisiones"
_CO_SENADO_LINK = re.compile(
    r'href="(?:https://www\.senado\.gov\.co)?/index\.php/comisiones/'
    r'(constitucionales|comisiones-legales|especiales|accidentales)/([a-z0-9-]+)"')
_CO_SENADO_GROUP = {"constitucionales": "Comisión constitucional permanente del Senado",
                    "comisiones-legales": "Comisión legal del Senado",
                    "especiales": "Comisión especial del Senado",
                    "accidentales": "Comisión accidental del Senado"}
_CO_MESA = re.compile(r"^(presidente|presidenta|presidencia|(?:primer |primera |segundo |segunda )?"
                      r"vicepresidente|(?:primer |primera |segundo |segunda )?vicepresidenta|"
                      r"vicepresidencia)"
                      r"\s*(?::\s*(.*))?$", re.I)
_CO_STAFF = re.compile(r"^(secretari|subsecretari|coordinador|asesor|conductor|mecan[óo]graf|"
                       r"auxiliar|jefe|profesional|t[ée]cnic)", re.I)
# 'H.S.', 'H.R', 'HH.SS.', 'H. ', 'H: ', 'H.- ', 'Honorable ' before a name, then
# 'Senador(a)' / 'Representante a la Cámara'.
_CO_PREFIX = re.compile(r"^(?:hh?\s*[.:\-]+\s*(?:(?:ss?|rr?)\b\s*\.?\s*)?|hh?\.?\s*(?:ss?|rr?)\b\.?\s*|"
                        r"honorables?\s+)", re.I)
_CO_TITLE = re.compile(r"^(?:senador(?:a|es)?|representantes?(?:\s+a\s+la\s+c[áa]mara)?)\b\s*[.:]?\s*",
                       re.I)
_CO_STOP = re.compile(r"^(direcci[óo]n|ubicaci[óo]n|tel[ée]fono|correo|contacto|canales|conmutador|"
                      r"extensi[óo]n|horario|p[áa]gina web|capitolio nacional|ir a comisiones|"
                      r"informe|rendici[óo]n|dependencias)", re.I)
_CO_NOT_NAME = re.compile(r"\b(comisi[óo]n|senado|c[áa]mara|congreso|edificio|ley|art[íi]culo|"
                          r"rep[úu]blica|integra\w*|mesa|directiva|sesi[óo]n|legislatura|comunicado|prensa|"
                          r"bolet[íi]n|noticias?|documentos?|resoluci[óo]n|informaci[óo]n)\b", re.I)


def co_html_lines(page):
    """The text of an HTML page as stripped lines, one per block."""
    import html as _html
    t = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", page or "")
    t = re.sub(r"(?i)<br\s*/?>|</(p|li|div|h\d|td|tr|span|strong|b)>", "\n", t)
    t = _html.unescape(re.sub(r"<[^>]+>", " ", t)).replace("\xa0", " ")
    return [clean(line) for line in t.split("\n") if clean(line)]


def co_chamber_of(printed, default):
    """'camara' or 'senado' from the honorific a page prints before a name."""
    p = fold(re.sub(r"^\s*\d{1,2}[.)]\s*|^[*•·]\s*", "", printed or ""))
    if re.match(r"^hh?[\s.:\-]*rr?\b", p) or re.match(r"^(\S+\s+){0,2}representantes?\b", p):
        return "camara"
    if re.match(r"^hh?[\s.:\-]*ss?\b", p) or re.match(r"^(\S+\s+){0,2}senador", p):
        return "senado"
    return default


def co_plain_name(printed):
    """'H.S. Andrés Eduardo Forero Molina — Centro Democrático' -> the name;
    'Honorable Representante a la Cámara Arledy Alvarado Patiño' -> the name;
    '1. H. Senador SELMEN DAVID ARANA CANO (Cambio Radical)' -> 'Selmen David
    Arana Cano' (a name printed in capitals is title-cased)."""
    name = re.split(r"\s+[—–]\s+|\s+-\s+", printed or "", maxsplit=1)[0]
    name = re.sub(r"^\s*\d{1,2}[.)]\s*|^[*•·\-]\s*", "", name.strip())
    name = re.sub(r"[“\"][^”\"]*[”\"]", " ", name)          # a nickname: 'Pulido “Jota Pe”'
    name = re.sub(r"\([^)]*\)", " ", name)                 # the party: 'Guevara Villabón (Partido MIRA)'
    for _ in range(2):
        name = _CO_TITLE.sub("", _CO_PREFIX.sub("", name.strip()))
    name = clean(name.strip(" .,;:"))
    return name.title() if name == name.upper() else name


def _co_looks_like_name(text):
    words = (text or "").split()
    if not 2 <= len(words) <= 8 or len(text) > 70 or re.search(r"[\d:@/()]", text):
        return False
    if _CO_NOT_NAME.search(text):
        return False
    return all(w[:1].isupper() or w.lower() in ("de", "del", "la", "las", "los", "y", "da")
               for w in words)


def co_name_keys(conn):
    """{chamber: Roster} over co_members, or {} when the table is absent."""
    from src.member_profiles import Roster
    try:
        rows = conn.execute("SELECT member_key, chamber, name FROM co_members").fetchall()
    except sqlite3.Error:
        return {}
    member = collections.namedtuple("member", "key name")
    by = {}
    for key, chamber, name in rows:
        by.setdefault(chamber, []).append(member(key, name or key.split("/", 1)[-1]))
    return {chamber: Roster(members) for chamber, members in by.items()}


def co_match(rosters, chamber, name):
    """co_members' key for a printed name: exactly one listed member of that
    chamber (src/member_profiles.Roster.by_name), else None."""
    roster = (rosters or {}).get(chamber)
    return roster.by_name(name) if roster and name else None


def co_camara_committee_pages(pages):
    """[(comision_id, legislatura_id, legislatura, name)] from the WordPress
    pages that load a committee's members (`var comision_id`); the staff
    pages ('Integrantes Secretaría General') carry none and are skipped."""
    import html as _html
    out = []
    for p in pages or []:
        body = ((p.get("content") or {}).get("rendered") or "")
        cid = re.search(r"var comision_id\s*=\s*'(\d+)'", body)
        if not cid:
            continue
        sel = re.search(r"<option value=\"(\d+)\"\s+selected=['\"]selected['\"]\s*>\s*([\d-]+)", body)
        head = re.search(r"(?s)<h[12][^>]*>(.*?)</h[12]>", body)
        name = clean(_html.unescape(re.sub(r"<[^>]+>", " ", head.group(1)))) if head else ""
        if not name:
            name = clean(_html.unescape(re.sub(r"<[^>]+>", " ", (p.get("title") or {}).get("rendered", ""))))
        name = clean(re.sub(r"^integrantes\s*[-–—:]?\s*", "", name, flags=re.I))
        if name and not name.lower().startswith("comisi"):
            name = "Comisión " + name[:1].upper() + name[1:]
        if sel:
            out.append((cid.group(1), sel.group(1), sel.group(2), name))
    return out


def co_camara_group_type(name):
    low = fold(name)
    if re.search(r"\b(primera|segunda|tercera|cuarta|quinta|sexta|septima)\b", low) and \
            "legal" not in low and "especial" not in low:
        return "Comisión constitucional permanente de la Cámara"
    for word, label in (("legal", "Comisión legal de la Cámara"),
                        ("especial", "Comisión especial de la Cámara"),
                        ("accidental", "Comisión accidental de la Cámara")):
        if word in low:
            return label
    return "Comisión de la Cámara"


def parse_co_camara_committee(reply, comision_id, name, rosters=None):
    """Seats on one Cámara committee from admin-ajax's reply: the geojsonData
    features with a name that are not the committee's staff."""
    i = (reply or "").find("geojsonData = ")
    if i < 0:
        return []
    try:
        data, _end = json.JSONDecoder().raw_decode(reply[i + len("geojsonData = "):])
    except ValueError:
        return []
    seen, out = {}, []
    for f in data.get("features") or []:
        p = f.get("properties") or {}
        printed = clean(p.get("nombre"))
        if not printed or p.get("es_secretaria") in (1, "1"):
            continue
        role = clean(p.get("cargo")) or "Integrante"
        k = fold(printed)
        if k in seen:                          # the Mesa Directiva also sits among the members
            if seen[k]["role"] == "Integrante" and role != "Integrante":
                seen[k]["role"] = role
            continue
        ref = re.sub(r"^.*/representantes/", "", (p.get("url_perfil") or "").rstrip("/")) or None
        key = co_match(rosters, "camara", printed)
        g = group(member_key=key, member_ref=key or ref, name=printed, kind="committee",
                  group_type=co_camara_group_type(name), group_key="camara/{0}".format(comision_id),
                  group_name=name, role=role)
        seen[k] = g
        out.append(g)
    return out


def co_senado_committee_links(page):
    """[(group, slug)] of every committee the Senate's committee menu links."""
    out = []
    for grp, slug in _CO_SENADO_LINK.findall(page or ""):
        if (grp, slug) not in out:
            out.append((grp, slug))
    return out


def co_senado_committee_name(page):
    import html as _html
    m = re.search(r"(?s)<title>\s*(.*?)\s*</title>", page or "")
    name = clean(_html.unescape(m.group(1))) if m else ""
    return re.sub(r"\s*[-|]\s*Senado.*$", "", name, flags=re.I)


def parse_co_senado_committee(page, grp, slug, rosters=None):
    """Seats on one Senate committee page (layouts in the comment above)."""
    lines = co_html_lines(page)
    start = next((i for i, line in enumerate(lines) if line.startswith("Está aquí")), 0)
    end = next((i for i, line in enumerate(lines) if i > start and
                re.match(r"(?i)^(capitolio nacional\. plaza|ir a comisiones)", line)), len(lines))
    lines = lines[start:end]                     # the article: no menus, no footer
    name = co_senado_committee_name(page)
    if "Descripción" in lines:
        j = lines.index("Descripción")
        if j > 0 and lines[j - 1].lower().startswith("comisi"):
            name = lines[j - 1]
    mesa, members = {}, []                       # folded name -> role; [(printed, chamber)]
    i = 0
    while i < len(lines):
        line = lines[i]
        if _CO_STOP.match(line) and members:
            break
        m = _CO_MESA.match(line)
        if m:
            who = m.group(2) or (lines[i + 1] if i + 1 < len(lines) else "")
            plain = co_plain_name(who)
            if _co_looks_like_name(plain) and not _CO_STAFF.match(plain):
                mesa[fold(plain)] = (m.group(1).capitalize(), co_chamber_of(who, "senado"), plain)
            i += 1 if m.group(2) else 2
            continue
        if _CO_STAFF.match(line):
            i += 1
            continue
        if re.match(r"^([*•·]|\d{1,2}[.)])\s*\S", line) or \
                re.match(r"(?i)^(honorables?\s+(senador|representante)|hh?[\s.:\-]*(ss?|rr?)\b[\s.]|"
                         r"h[\s.:\-]+(senador|representante))", line) or re.search(r"\s[—–]\s", line):
            plain = co_plain_name(line)
            if _co_looks_like_name(plain):
                members.append((plain, co_chamber_of(re.sub(r"^[*•·]\s*", "", line), "senado")))
        i += 1
    if not members:
        # The list layout: under 'Integrantes:' or 'Honorables Senadores que
        # la integran:', a name (upper case on some pages), then its party on
        # the next line. The last such heading is the list (the first is the
        # page's tab).
        heads = [k for k, line in enumerate(lines)
                 if re.match(r"(?i)^(integrantes|honorables? senador\w* que la integran)\s*:?$", line)]
        k = heads[-1] + 1 if heads else len(lines)
        while k < len(lines) and not _CO_STOP.match(lines[k]):
            plain = co_plain_name(lines[k])
            if not _co_looks_like_name(plain):
                break
            members.append((plain, co_chamber_of(lines[k], "senado")))
            k += 2
    if not members:
        # A bare list of names in capitals ('ÁVILA MARTÍNEZ ARIEL FERNANDO'),
        # surname first, one a line: the longest run of three or more.
        run, best = [], []
        for line in lines:
            plain = co_plain_name(line)
            if line == line.upper() and re.search(r"[A-ZÁÉÍÓÚÑ]", line) and _co_looks_like_name(plain) \
                    and fold(plain) not in mesa and not _CO_STAFF.match(plain):
                run.append(plain)
                continue
            best = run if len(run) > len(best) else best
            run = []
        best = run if len(run) > len(best) else best
        if len(best) >= 3:
            members = [(plain, "senado") for plain in best]
    out, seen = [], set()
    for plain, chamber in members + [(v[2], v[1]) for v in mesa.values()]:
        k = fold(plain)
        if k in seen:
            continue
        seen.add(k)
        role = mesa.get(k, ("Integrante",))[0]
        if role == "Integrante":                  # 'Nicolás Gómez Medina' and 'José Nicolás Gómez Medina'
            hit = [mk for mk in mesa if set(mk.split()) <= set(k.split()) or
                   set(k.split()) <= set(mk.split())]
            if len(hit) == 1:
                role = mesa[hit[0]][0]
                seen.add(hit[0])
        key = co_match(rosters, chamber, plain)
        out.append(group(member_key=key, member_ref=key, name=plain, kind="committee",
                         group_type=_CO_SENADO_GROUP.get(grp, "Comisión del Senado") +
                         (" (Representante)" if chamber == "camara" else ""),
                         group_key="senado/{0}".format(slug), group_name=name, role=role))
    return out


def fetch_co_camara(conn, client, today, log=print):
    from src.robots_guard import guard
    g = guard(client, FEED)
    rosters = co_name_keys(conn)
    hits = g.get_json(CO_CAMARA_SEARCH, FEED, "co-camara-integrantes-search")
    ids = [str(h["id"]) for h in hits or [] if "integrantes" in (h.get("url") or "")
           and "/representantes/" not in (h.get("url") or "")]
    if not ids:
        raise ValueError("the Cámara's search found no Integrantes page")
    committees = co_camara_committee_pages(g.get_json(CO_CAMARA_PAGES.format(",".join(ids)), FEED,
                                                      "co-camara-integrantes-pages"))
    if not committees:
        raise ValueError("no Integrantes page loads a committee's members")
    rows, empty, legislaturas = [], [], set()
    for cid, leg_id, leg, name in committees:
        reply = g.post_form(CO_CAMARA_AJAX, {"action": "cargar_contenido_legislatura",
                                             "legislatura_id": leg_id, "comision_id": cid},
                            FEED, "co-camara-comision-{0}".format(cid), archive=True)
        got = parse_co_camara_committee(reply, cid, name, rosters)
        legislaturas.add(leg)
        if not got:
            empty.append(name)
        rows += got
    log("  co: {0} Cámara committee seat(s) on {1} of {2} committee(s) (legislatura {3}), {4} "
        "matched to co_members; none listed on: {5}".format(
            len(rows), len(committees) - len(empty), len(committees), ", ".join(sorted(legislaturas)),
            sum(1 for r in rows if r["member_key"]), "; ".join(empty) or "none"))
    return rows, "{0} of {1} committees list members, legislatura {2}".format(
        len(committees) - len(empty), len(committees), ", ".join(sorted(legislaturas)))


def fetch_co_senado(conn, client, today, log=print):
    from src.robots_guard import guard
    g = guard(client, FEED)
    rosters = co_name_keys(conn)
    links = co_senado_committee_links(g.get_text(CO_SENADO_LIST, FEED, "co-senado-comisiones"))
    if not links:
        raise ValueError("the Senate's committee menu links no committee")
    rows, empty = [], []
    for grp, slug in links:
        page = g.get_text("{0}/index.php/comisiones/{1}/{2}".format(CO_SENADO, grp, slug), FEED,
                          "co-senado-comision-{0}".format(slug))
        got = parse_co_senado_committee(page, grp, slug, rosters)
        if not got:
            empty.append(slug)
        rows += got
    log("  co: {0} Senate committee seat(s) on {1} of {2} committee page(s), {3} matched to "
        "co_members; none listed on: {4}".format(len(rows), len(links) - len(empty), len(links),
                                                 sum(1 for r in rows if r["member_key"]),
                                                 ", ".join(empty) or "none"))
    return rows, "{0} of {1} committee pages list members".format(len(links) - len(empty), len(links))


def fetch_co(conn, client, today, log=print, **_):
    """Colombia: the Cámara's and the Senate's committee seats, two sources;
    one failing is a [gap] line and leaves its last rows, never the other's.
    Both failing raises, so the run says so (exit 3)."""
    out, failed = {}, []
    for source, fetch in (("co-camara-comisiones", fetch_co_camara),
                          ("co-senado-comisiones", fetch_co_senado)):
        try:
            rows, note = fetch(conn, client, today, log=log)
        except Exception as exc:              # noqa: BLE001 - one chamber is a gap, never the other's
            log("  [gap] member-intel {0}: {1}; last run's rows kept".format(source, str(exc)[:160]))
            failed.append(source)
            continue
        out[source] = (rows, [], True, note)
    if not out:
        raise ValueError("neither chamber's committee pages could be read ({0})".format(
            ", ".join(failed)))
    return out


# Portugal (20 October 2026) ---------------------------------------------------------------

PT_ORGANS = "/Cidadania/Paginas/DAComposicaoOrgaos.aspx"
PT_LEG = "XVII"
PT_SECTIONS = (("Comissoes", "committee"), ("SubComissoes", "committee"),
               ("GruposTrabalho", "other"))


def _pt_list(x):
    return x if isinstance(x, list) else ([x] if isinstance(x, dict) else [])


def parse_pt_organs(data, keep=None):
    """Current seats from OrgaoComposicao<leg>: each committee's (and
    sub-committee's and working group's) members whose situation has no end,
    the situation (Efetivo, Suplente) or the office (Presidente) as role."""
    out = []
    for section, kind in PT_SECTIONS:
        for organ in _pt_list((data or {}).get(section)):
            det = organ.get("DetalheOrgao") or {}
            name = clean(det.get("nomeSigla"))
            if not name:
                continue
            okind = "inquiry" if "inquérito" in name.lower() else kind
            for m in _pt_list(organ.get("HistoricoComposicao")):
                cad = m.get("depCadId")
                key = str(int(cad)) if isinstance(cad, (int, float)) else clean(cad) or None
                if keep is not None and key not in keep:
                    continue
                current = [s for s in _pt_list(m.get("depSituacao"))
                           if not s.get("sioDtFim") and "inativ" not in (s.get("sioDes") or "").lower()]
                if not current:
                    continue
                sit = current[-1]
                offices = [c.get("carDes") for c in _pt_list(m.get("depCargo"))
                           if c.get("carDes") and not c.get("carDtFim")]
                out.append(group(member_key=key, member_ref=key, name=m.get("depNomeParlamentar"),
                                 kind=okind, group_type=section,
                                 group_key=str(int(det["idOrgao"])) if det.get("idOrgao") else name,
                                 group_name=name, role=", ".join(offices) or sit.get("sioTipMem"),
                                 start=sit.get("sioDtInicio")))
    return out


def fetch_pt(conn, client, today, log=print, **_):
    from src.robots_guard import guard
    from tools import pt_rollcalls as pt
    g = guard(client, FEED)
    page = g.get_text(pt.SITE + PT_ORGANS, FEED, "pt-orgaos")
    folder = pt.folder_link(page, PT_LEG)
    if not folder:
        raise ValueError("DAComposicaoOrgaos lists no {0} Legislatura".format(PT_LEG))
    link = pt.json_link(g.get_text(folder, FEED, "pt-orgaos-folder"), "OrgaoComposicao", PT_LEG)
    if not link:
        raise ValueError("no OrgaoComposicao{0}_json.txt".format(PT_LEG))
    data = json.loads(g.get_bytes(link, FEED, "pt-orgaocomposicao", timeout=300).decode("utf-8-sig"))
    rows = parse_pt_organs(data, member_keys(conn, "SELECT cad_id FROM pt_members"))
    log("  pt: {0} current committee seat(s)".format(len(rows)))
    out = {"pt-orgaos": (rows, [], True, "OrgaoComposicao{0}".format(PT_LEG))}
    # The friendship groups and the register of gifts, travel and
    # hospitality (21 October 2026).
    out = _with(out, "pt-amizade", fetch_pt_groups, log, conn, client, today)
    from src import member_registers as mr
    return _with_sources(out, "pt-ofertas", mr.fetch_pt, log, conn, client, today)


# Belgium (20 October 2026) ----------------------------------------------------------------

BE_SITE = "https://www.dekamer.be/kvvcr/"
BE_LIST = BE_SITE + "showpage.cfm?section=/comm&language=nl&cfm=/site/wwwcfm/comm/LstCom.cfm"
BE_COMMITTEE = BE_SITE + "showpage.cfm?section=/comm&language=nl&cfm=/site/wwwcfm/comm/com.cfm?com={0}"
BE_HEAD = re.compile(r"(?is)<h4>\s*(.*?)\s*</h4>")
BE_LINK = re.compile(r'(?i)com\.cfm\?com=(\d+)">([^<]+)</a>')
BE_SECTION = re.compile(r"(?i)<p>\s*<b>([^<:]+):</b>")
BE_MEMBER = re.compile(r'(?i)cvview54\.cfm\?key=(\d+)">([^<]+)</a>')
BE_PARTY = re.compile(r"(?i)<b>([^<:]+):</b>")
BE_KINDS = (("onderzoek", "inquiry"), ("werkgroep", "other"))


def parse_be_list(page):
    """[(com id, name, heading)] in the list's order."""
    marks = [(m.start(), "head", clean(m.group(1))) for m in BE_HEAD.finditer(page or "")]
    marks += [(m.start(), "com", (m.group(1), clean(m.group(2)))) for m in BE_LINK.finditer(page or "")]
    out, head, seen = [], None, set()
    for _p, what, v in sorted(marks, key=lambda x: x[0]):
        if what == "head":
            head = v
        elif v[0] not in seen:
            seen.add(v[0])
            out.append((v[0], v[1], head))
    return out


def parse_be_committee(page, com_id, name, heading=None, keep=None):
    """Seats on one Chamber committee: every member link under its section
    (Voorzitter(s), Ondervoorzitters, Vaste Leden, Plaatsvervangers) and
    party label. A member who chairs and sits is listed under both."""
    kind = next((k for w, k in BE_KINDS if w in (heading or "").lower()), "committee")
    marks = [(m.start(), "section", clean(m.group(1))) for m in BE_SECTION.finditer(page or "")]
    marks += [(m.start(), "party", clean(m.group(1))) for m in BE_PARTY.finditer(page or "")]
    marks += [(m.start(), "member", (m.group(1), clean(m.group(2))))
              for m in BE_MEMBER.finditer(page or "")]
    out, section, party, seen = [], None, None, set()
    for pos, what, v in sorted(marks, key=lambda x: (x[0], x[1] != "section")):
        if what == "section":
            section, party = v, None
        elif what == "party":
            if v != section:
                party = v
        elif section:
            key, printed = v
            if (keep is not None and key not in keep) or (key, section) in seen:
                continue
            seen.add((key, section))
            out.append(group(member_key=key, member_ref=key, name=printed, kind=kind,
                             group_type=heading, group_key=com_id, group_name=name,
                             role=section))
    return out


def fetch_be(conn, client, today, log=print, **_):
    from src.robots_guard import guard
    g = guard(client, FEED)
    coms = parse_be_list(g.get_text(BE_LIST, FEED, "be-lstcom", fallback_encoding="cp1252"))
    if not coms:
        raise ValueError("the Chamber's committee list links no committee")
    keep = member_keys(conn, "SELECT member_key FROM be_members WHERE current = 1")
    rows, empty = [], []
    for com_id, name, heading in coms:
        got = parse_be_committee(g.get_text(BE_COMMITTEE.format(com_id), FEED,
                                            "be-com-" + com_id, fallback_encoding="cp1252"),
                                 com_id, name, heading, keep)
        if not got:
            empty.append(name)
        rows += got
    log("  be: {0} committee seat(s) on {1} bod(ies); no member listed on {2}".format(
        len(rows), len(coms) - len(empty), len(empty)))
    out = {"be-commissies": (rows, [], True, "{0} bodies read".format(len(coms) - len(empty)))}
    # The Court of Audit's lists of mandates (21 October 2026).
    # The Belgian IPU group's bilateral sections (23 October 2026: Chris, 'source the data where we are short').
    out = _with(out, "be-ipu-sections", fetch_be_groups, log, conn, client, today)
    from src import member_registers as mr
    return _with_sources(out, "be-mandaten", mr.fetch_be, log, conn, client, today)


# Ireland's committees (20 October 2026) ---------------------------------------------------

IE_MEMBERS = "https://api.oireachtas.ie/v1/members?chamber={0}&house_no={1}&limit=500"
IE_HOUSES = (("dail", 34), ("seanad", 27))


def parse_ie_committees(reply, keep=None):
    """Current committee seats from /v1/members: each member's committees
    whose own membership has not ended, with the role the API gives."""
    out = []
    for r in (reply or {}).get("results") or []:
        m = r.get("member") or {}
        code = m.get("memberCode")
        if keep is not None and code not in keep:
            continue
        for ms in m.get("memberships") or []:
            ms = ms.get("membership") or {}
            if (ms.get("dateRange") or {}).get("end"):
                continue
            for c in ms.get("committees") or []:
                if (c.get("memberDateRange") or {}).get("end") or c.get("mainStatus") not in (None, "Live"):
                    continue
                names = c.get("committeeName") or [{}]
                roles = [x.get("title") or x.get("role") for x in (c.get("role") or [])
                         if isinstance(x, dict)] or [x for x in (c.get("role") or []) if isinstance(x, str)]
                out.append(group(member_key=code, member_ref=code, name=m.get("fullName"),
                                 kind="committee", group_type=", ".join(c.get("committeeType") or []),
                                 group_key=c.get("committeeCode") or c.get("uri"),
                                 group_name=names[-1].get("nameEn"),
                                 role=", ".join(r_ for r_ in roles if r_) or "Member",
                                 start=(c.get("memberDateRange") or {}).get("start")))
    return out


def fetch_ie_committees(conn, client, today, log=print):
    keep = member_keys(conn, "SELECT member_code FROM ie_members")
    rows = []
    for chamber, no in IE_HOUSES:
        rows += parse_ie_committees(client.get_json(IE_MEMBERS.format(chamber, no), FEED,
                                                    "ie-members-{0}-{1}".format(chamber, no)), keep)
    log("  ie: {0} current committee seat(s)".format(len(rows)))
    return rows


# The US's committees (20 October 2026) ----------------------------------------------------

US_LEGISLATORS = "https://unitedstates.github.io/congress-legislators/"


def parse_us_committees(membership, committees, keep=None):
    """Seats from congress-legislators: each committee and subcommittee
    (thomas_id + the subcommittee's suffix) with the member's title."""
    names = {}
    for c in committees or []:
        names[c.get("thomas_id")] = (c.get("name"), c.get("type"))
        for sc in c.get("subcommittees") or []:
            names[c.get("thomas_id") + str(sc.get("thomas_id"))] = (
                "{0}: Subcommittee on {1}".format(c.get("name"), sc.get("name")), c.get("type"))
    out = []
    for cid, seats in (membership or {}).items():
        name, chamber = names.get(cid, (None, None))
        if not name:
            continue
        for seat in seats or []:
            key = seat.get("bioguide")
            if keep is not None and key not in keep:
                continue
            out.append(group(member_key=key, member_ref=key, name=seat.get("name"),
                             kind="committee", group_type=chamber, group_key=cid,
                             group_name=name, role=seat.get("title") or (
                                 "Member ({0})".format(seat["party"]) if seat.get("party") else "Member")))
    return out


def fetch_us_committees(conn, client, today, log=print):
    rows = parse_us_committees(
        client.get_json(US_LEGISLATORS + "committee-membership-current.json", FEED, "us-committee-membership"),
        client.get_json(US_LEGISLATORS + "committees-current.json", FEED, "us-committees-current"),
        member_keys(conn, "SELECT bioguide FROM us_members"))
    log("  us: {0} committee and subcommittee seat(s)".format(len(rows)))
    return rows


# Cross-party groups (UK-parity package 6, 21 October 2026, branch registers-groups) ----
#
# The UK's APPGs have counterparts in four more parliaments that publish their
# membership themselves (each source the parliament's own page or file, asked
# through src/robots_guard):
#
#   de  the Bundestag's Parlamentariergruppen (bilateral friendship groups, 46
#       in the 21st term): one page, /europa_internationales/parlamentariergruppen,
#       carries every group's Vorstand (chair and deputy chairs) as biography
#       cards, keyed by the Bundestag's biography id (231 seats, 21 October).
#       The full memberships are not published.
#   us  the Committee on House Administration's list of Congressional Member
#       Organizations (the caucuses registered under the House rules), a PDF
#       linked from cha.house.gov/congressional-member-and-staff-organizations
#       ("119th Congress CMO List"): each caucus with its officers (Chair /
#       Co-Chairs), Representatives and Senators. Each caucus keeps its own
#       membership list, so only officers are known. Staff designees printed
#       under each officer (name, e-mail, telephone) are skipped line by line
#       and never stored. Matched to us_members by name, unique matches only.
#   ca  the Parliament of Canada's 13 parliamentary associations, each with
#       its executive and every member (www.parl.ca/diplomacy/en/associations/
#       <code>/members, links to the member's ourcommons or sencanada page,
#       the store's keys; the four interparliamentary groups publish no
#       members page); and the friendship groups page, the groups that advise
#       the Parliament of their chairs (two All-Party Parliamentary Groups
#       among them), chairs only. robots.txt disallows only the diplomacy
#       search and the error page: 15 requests.
#   pt  the Assembleia's Grupos Parlamentares de Amizade, open data
#       (DAGPA.aspx, GrupoDeAmizadeXVII_json.txt, the same folder pattern as
#       the committees): every group with its current members and offices
#       (Presidente, Vice-Presidente, Membro), matched to pt_members by name
#       (the file gives no deputy id).
#
# NOT BUILT, and why (21 October 2026; revised the same day by UK-parity
# package 8, which built the EP's intergroups, Austria, Switzerland, Poland's
# bilateral groups, Croatia and the Netherlands' contactgroepen: see that
# section below): Italy's intergruppi (not bodies of either House: no
# official list; dati.camera.it carries none, and the bilateral sections of
# the Italian IPU group are on internazionale.camera.it, which answers 403,
# robots.txt included; it answered on 23 October 2026: the sections'
# presidents are read since, fetch_it_groups); Poland's zespoły parlamentarne (www.sejm.gov.pl,
# robots.txt disallows everything but Googlebot; not in the Sejm API);
# Australia (aph.gov.au 403); Ireland (no Oireachtas list of friendship or
# all-party groups: friendship groups are convened under the Ceann
# Comhairle but no membership is published; www.oireachtas.ie answered 503
# to most pages on 21 October 2026); Spain (the Cortes dissolved on 5
# October; the Senate's grupos de amistad page answers 403, robots.txt
# included); Belgium (the bilateral IPU sections are only on
# ipu.senate.be, 403; read since 23 October 2026, fetch_be_groups); Hungary (the 2026-2030 friendship groups are still
# being formed: the House's list PDF names the groups only, and the
# memberships are served by an undocumented POST query behind the website's
# own widget, not the W-API, which has no such service: not used);
# Argentina, Mexico and the Latam members (see UK-parity package 8 below).

DE_PG = DE_SITE + "/europa_internationales/parlamentariergruppen"
DE_PG_BLOCK = re.compile(r'<div class="bt-parlamentarierguppe"[^>]*data-id="(group_\d+)"[^>]*>')
DE_PG_NAME = re.compile(r"(?s)<h3>\s*(.*?)\s*</h3>")


def parse_de_groups(markup, keys=None):
    """The Vorstand of every Parlamentariergruppe on the Bundestag's page."""
    parts = DE_PG_BLOCK.split(markup or "")
    out = []
    for gid, block in zip(parts[1::2], parts[2::2]):
        name = DE_PG_NAME.search(block)
        if not name:
            continue
        name = html_text(name.group(1))
        for r in parse_de_committee(block, name, gid, keys):
            r.update(kind="cross_party", group_type="Parlamentariergruppe",
                     role=r["role"] or "Vorstand")
            out.append(r)
    return out


def fetch_de_groups(conn, client, today, log=print):
    from src.robots_guard import guard
    rows = parse_de_groups(guard(client, FEED).get_text(DE_PG, FEED, "de-parlamentariergruppen"),
                           de_keys(conn))
    if not rows:
        raise ValueError("the Bundestag's Parlamentariergruppen page listed no board")
    log("  de: {0} Parlamentariergruppen board seat(s) in {1} group(s), {2} matched".format(
        len(rows), len({r["group_key"] for r in rows}), sum(1 for r in rows if r["member_key"])))
    return rows


US_CHA = "https://cha.house.gov/congressional-member-and-staff-organizations"
US_CMO_LINK = re.compile(r'(?s)href="([^"]+\.pdf)"[^>]*>\s*(\d{3})(?:st|nd|rd|th) Congress CMO List')
US_OFFICER = re.compile(r"^(Rep\.|Sen\.|Del\.|Res\. Comm\.|Resident Commissioner)\s+(.+?)\s*$")
US_CHAIRS = re.compile(r"^(Chairs?|Co-?Chairs?|Chair/Co-Chair\(s\)|Chair\(s\)/Co-Chair\(s\))\s*:?\s*$", re.I)
US_STAFF = re.compile(r"^[•●▪\-]|@|\(\d{3}\)|\d{3}[-.\s]\d{3}[-.\s]?\d{0,4}|^[\d\s\-().]+$")
US_FURNITURE = re.compile(r"^(\d{3}(?:st|nd|rd|th) Congress|Organizations \(CMOs\)|Updated \d|All Members "
                          r"listed|own membership list|Congressional Member\s*$)", re.I)


def us_cmo_link(markup):
    """(pdf url, congress) of the newest CMO list linked from the CHA page."""
    got = sorted(((int(c), u) for u, c in US_CMO_LINK.findall(markup or "")), reverse=True)
    if not got:
        return None
    c, u = got[0]
    return ("https:" + u if u.startswith("//") else
            "https://cha.house.gov" + u if u.startswith("/") else u), c


def parse_us_cmo(text):
    """[(caucus, 'Rep.'/'Sen.', printed name)] from the CMO list's text: each
    caucus's name is the line (or two) before its 'Chair/Co-Chair(s):' line;
    officers follow; the staff lines under them are skipped, never kept."""
    out, caucus, buf = [], None, []
    for raw in (text or "").splitlines():
        ln = clean(raw)
        if not ln or US_FURNITURE.match(ln):
            continue
        if US_CHAIRS.match(ln):
            # Every line since the last officer or staff line is the name
            # (long names wrap over two or three lines).
            if buf:
                caucus = clean(" ".join(buf))
            buf = []
            continue
        m = US_OFFICER.match(ln)
        if m:
            if caucus:
                out.append((caucus, m.group(1), m.group(2)))
            buf = []
            continue
        if US_STAFF.search(ln):
            buf = []
            continue
        buf.append(ln)
    return out


def _us_variants(name):
    """'Charles J. "Chuck" Fleischmann' -> {'charles fleischmann', 'chuck
    fleischmann', 'charles j chuck fleischmann'}: the printed form, and first
    (or nickname) plus surname, middle initials and suffixes left out."""
    nick = re.findall(r'["“”]([^"“”]+)["“”]', name or "")
    plain = re.sub(r'["“”][^"“”]+["“”]', " ", name or "")
    words = [w for w in fold(re.sub(r"[.,\-]", " ", plain)).split()
             if w not in ("jr", "sr", "ii", "iii", "iv")]
    out = {" ".join(fold(re.sub(r"[.,\-\"“”]", " ", name or "")).split())}
    if len(words) >= 2:
        firsts = [words[0]] + [fold(x) for x in nick]
        for f in firsts:
            out.add("{0} {1}".format(f, words[-1]))
            if len(words) > 2 and len(words[-2]) > 1:     # a two-word surname
                out.add("{0} {1} {2}".format(f, words[-2], words[-1]))
    return out


def us_name_keys(conn):
    """{(chamber, variant): bioguide} for unique name variants in us_members,
    and {(chamber, 'surname:<s>'): [(first, bioguide)]} for the fallback."""
    got = {}
    try:
        rows = conn.execute("SELECT bioguide, name, chamber FROM us_members").fetchall()
    except sqlite3.Error:
        return {}
    for key, name, chamber in rows:
        for v in _us_variants(name):
            got.setdefault((chamber, v), set()).add(key)
        words = fold(re.sub(r'["“”][^"“”]+["“”]|[.,\-]', " ", name or "")).split()
        words = [w for w in words if w not in ("jr", "sr", "ii", "iii", "iv")]
        if words:
            got.setdefault((chamber, "surname:" + words[-1]), set()).add((words[0][:1], key))
    out = {}
    for k, v in got.items():
        if k[1].startswith("surname:"):
            out[k] = sorted(v)
        elif len(v) == 1:
            out[k] = next(iter(v))
    return out


def us_match(keys, chamber, name):
    """The bioguide of one officer: a unique name variant, else the only
    member of that chamber with the surname and the same first initial."""
    for v in sorted(_us_variants(name)):
        if (chamber, v) in keys:
            return keys[(chamber, v)]
    words = fold(re.sub(r"[.,\-]", " ", name or "")).split()
    if not words:
        return None
    cands = keys.get((chamber, "surname:" + words[-1])) or []
    hit = {k for initial, k in cands if initial == words[0][:1]}
    return next(iter(hit)) if len(hit) == 1 else None


def us_cmo_rows(officers, keys, congress=None):
    out = []
    for caucus, title, name in officers:
        chamber = "senate" if title.startswith("Sen") else "house"
        key = us_match(keys, chamber, name)
        out.append(group(member_key=key, member_ref=key, name=name, kind="cross_party",
                         group_type="Congressional Member Organization{0}".format(
                             " ({0}th Congress)".format(congress) if congress else ""),
                         group_key=fold(caucus), group_name=caucus, role="Chair/Co-Chair"))
    return out


def fetch_us_cmo(conn, client, today, log=print):
    from src import member_registers as mr
    from src.robots_guard import guard
    g = guard(client, FEED)
    link = us_cmo_link(g.get_text(US_CHA, FEED, "us-cha-cmo-page"))
    if not link:
        raise ValueError("the CHA page links no CMO list")
    url, congress = link
    # archive=False: the list prints each officer's staff (names, e-mails, telephones).
    officers = parse_us_cmo(mr.pdf_text(g.get_bytes(url, FEED, "us-cmo-list", archive=False,
                                                    timeout=120)))
    rows = us_cmo_rows(officers, us_name_keys(conn), congress)
    if not rows:
        raise ValueError("the CMO list gave no officer")
    log("  us: {0} caucus officer seat(s) in {1} Congressional Member Organization(s) "
        "({2}th Congress), {3} matched".format(len(rows), len({r["group_key"] for r in rows}),
                                               congress, sum(1 for r in rows if r["member_key"])))
    return rows


CA_DIPLO = "https://www.parl.ca/diplomacy/en/"
CA_ORG_LINK = re.compile(r'href="/diplomacy/en/(associations|groups)/([a-z]{4})"[^>]*>(.*?)</a>', re.S)
CA_MEMBER_LINK = re.compile(r"""<a href\s*=\s*['"]([^'"]+)['"][^>]*>\s*([^<]+?)\s*</a>""")
CA_ROLE_HEAD = re.compile(r'<h3 class="h5">([^<]+)</h3>')
CA_TITLES = re.compile(r"^(?:the\s+)?(?:hon\.|right hon\.|rt\. hon\.)\s+|,\s*(?:p\.c\.|m\.p\.|senator|"
                       r"c\.p\.|député|sénateur|sénatrice)", re.I)


def ca_org_links(markup):
    """[(kind, code, name)] of the associations or groups an index page lists."""
    out = []
    for kind, code, text in CA_ORG_LINK.findall(markup or ""):
        name = html_text(text)
        name = re.sub(r"^[A-Z]{4}\s+", "", name)
        if name and (kind, code) not in [(k, c) for k, c, _ in out]:
            out.append((kind, code, name))
    return out


def ca_member_key(href, name, senators=None):
    """The store key from a member's link: ourcommons '.../88369' or
    '...(105121)' -> '88369'; sencanada '.../senator/2801' -> 'senator-2801';
    a senator's page by slug resolves by name through `senators`."""
    m = re.search(r"ourcommons\.ca/.*?(?:/|\()(\d{4,})\)?/?$", href or "")
    if m:
        return m.group(1)
    m = re.search(r"sencanada\.ca/\w+/senator/(\d+)", href or "")
    if m:
        return "senator-" + m.group(1)
    # A senator's page by slug, or a personal site: by name, unique only.
    return (senators or {}).get(fold(ca_plain_name(name)))


def ca_plain_name(printed):
    out = printed or ""
    for _ in range(3):
        out = CA_TITLES.sub("", out.strip())
    return clean(out)


def parse_ca_members(markup, code, name, kind, senators=None):
    """Every member of one association or group, with the executive office
    where the member holds one ('Co-Chairs', 'Vice-Chairs', ...)."""
    page = markup or ""
    roles = {}
    i = page.find("All Members")
    executive, everyone = (page[:i], page[i:]) if i >= 0 else (page, "")
    for block in re.split(r'(?=<h3 class="h5">)', executive):
        head = CA_ROLE_HEAD.search(block)
        if not head:
            continue
        for href, printed in CA_MEMBER_LINK.findall(block):
            roles.setdefault(href, html_text(head.group(1)))
    seen, out = set(), []
    for href, printed in CA_MEMBER_LINK.findall(everyone) + CA_MEMBER_LINK.findall(executive):
        if not re.search(r"ourcommons|sencanada", href) or href in seen:
            continue
        seen.add(href)
        key = ca_member_key(href, printed, senators)
        out.append(group(member_key=key, member_ref=key, name=ca_plain_name(html_text(printed)),
                         kind="cross_party", group_type="Parliamentary association" if
                         kind == "associations" else "Interparliamentary group", group_key=code,
                         group_name=name, role=roles.get(href, "Member")))
    return out


def parse_ca_friendship(markup, senators=None):
    """The friendship groups table: each group with its chair(s) or contact."""
    out = []
    for row in re.findall(r"(?s)<tr>(.*?)</tr>", markup or ""):
        cells = re.findall(r"(?s)<td>(.*?)</td>", row)
        if len(cells) < 2:
            continue
        gname = html_text(cells[0])
        for href, printed in CA_MEMBER_LINK.findall(cells[1]):
            key = ca_member_key(href, printed, senators)
            out.append(group(member_key=key, member_ref=key, name=ca_plain_name(html_text(printed)),
                             kind="cross_party", group_type="Friendship group",
                             group_key=fold(gname), group_name=gname, role="Chair or contact"))
    return out


def ca_senator_keys(conn):
    """{folded 'Given Surname': person_id} from ca_senators' 'Surname, Given'
    and the sitting House members' names, for links that carry no id."""
    got = {}
    try:
        rows = conn.execute("SELECT person_id, name FROM ca_senators").fetchall()
        rows += conn.execute("SELECT person_id, name FROM ca_members WHERE sitting = 1").fetchall()
    except sqlite3.Error:
        return {}
    for pid, name in rows:
        last, _, first = (name or "").partition(",")
        n = clean("{0} {1}".format(first, last)) if first else clean(last)
        got.setdefault(fold(n), set()).add(str(pid))
    return {k: next(iter(v)) for k, v in got.items() if len(v) == 1}


def fetch_ca_groups(conn, client, today, log=print):
    from src.robots_guard import guard
    g = guard(client, FEED)
    senators = ca_senator_keys(conn)
    from src.http import FetchError
    # The associations only: the four interparliamentary groups publish no
    # members page (/groups/<code>/members answers 404, 21 October 2026).
    orgs = [o for o in ca_org_links(g.get_text(CA_DIPLO + "associations", FEED,
                                               "ca-diplomacy-associations"))
            if o[0] == "associations"]
    if not orgs:
        raise ValueError("the diplomacy pages list no parliamentary association")
    rows, missing = [], []
    for kind, code, name in orgs:
        try:
            page = g.get_text("{0}{1}/{2}/members".format(CA_DIPLO, kind, code), FEED,
                              "ca-diplomacy-{0}".format(code))
        except FetchError as exc:
            missing.append(code)
            log("  [gap] ca: {0}'s members page: {1}".format(code, str(exc)[:120]))
            continue
        rows += parse_ca_members(page, code, name, kind, senators)
    rows += parse_ca_friendship(g.get_text(CA_DIPLO + "friendship-groups", FEED,
                                           "ca-diplomacy-friendship"), senators)
    log("  ca: {0} membership(s) of {1} parliamentary association(s) and the friendship groups' "
        "chairs; {2} matched".format(len(rows), len(orgs) - len(missing),
                                     sum(1 for r in rows if r["member_key"])))
    return rows


def parse_pt_friendship(data, keys=None):
    """Current members of each Grupo Parlamentar de Amizade (DataFim empty),
    office as role; `keys` maps a folded name to pt_members.cad_id."""
    out = []
    for grp in data or []:
        gname = clean(grp.get("Nome"))
        if not gname:
            continue
        for m in grp.get("Composicao") or []:
            if clean(m.get("DataFim")):
                continue
            key = str(m["Id"]) if m.get("Id") else (keys or {}).get(fold(m.get("Nome")))
            out.append(group(member_key=key, member_ref=key, name=m.get("Nome"), kind="cross_party",
                             group_type="Grupo Parlamentar de Amizade",
                             group_key=str(grp.get("Id") or gname),
                             group_name="Grupo Parlamentar de Amizade {0}".format(gname),
                             role=m.get("Cargo"), start=(m.get("DataInicio") or "")[:10]))
    return out


def fetch_pt_groups(conn, client, today, log=print):
    from src.robots_guard import guard
    from tools import pt_rollcalls as pt
    g = guard(client, FEED)
    folder = pt.folder_link(g.get_text(pt.SITE + "/Cidadania/Paginas/DAGPA.aspx", FEED, "pt-gpa"),
                            PT_LEG)
    if not folder:
        raise ValueError("DAGPA lists no {0} Legislatura".format(PT_LEG))
    link = pt.json_link(g.get_text(folder, FEED, "pt-gpa-folder"), "GrupoDeAmizade", PT_LEG)
    if not link:
        raise ValueError("no GrupoDeAmizade{0}_json.txt".format(PT_LEG))
    data = json.loads(g.get_bytes(link, FEED, "pt-grupodeamizade", timeout=300).decode("utf-8-sig"))
    keys = {}
    try:
        names = {}
        for cad, name in conn.execute("SELECT cad_id, name FROM pt_members WHERE legislature=?",
                                      (PT_LEG,)):
            names.setdefault(fold(name), set()).add(str(cad))
        keys = {k: next(iter(v)) for k, v in names.items() if len(v) == 1}
    except sqlite3.Error:
        pass
    rows = parse_pt_friendship(data, keys)
    log("  pt: {0} seat(s) in {1} friendship group(s), {2} matched".format(
        len(rows), len({r["group_key"] for r in rows}), sum(1 for r in rows if r["member_key"])))
    return rows


# --- UK-parity package 8 (21 October 2026, branch groups-registers-more) --------------
#
# Cross-party groups for more editions, each from the parliament's own
# publication (registers of interests: src/member_registers.py, same day):
#
#   ch  the Federal Assembly's two registers under Article 63 ParlG, kept by
#       the Parliamentary Services and republished at the start of each month
#       as PDFs on www.parlament.ch (/centers/documents/de/
#       gruppen-der-bundesversammlung.pdf, 290 pages, and
#       freundschaftsgruppe-bundesversammlung.pdf, 77 pages; robots.txt
#       allows /centers/documents/, asked at run time): the parlamentarische
#       Gruppen (subject groups, 140 on 5 October 2026: "Christ+Politik",
#       "Familienpolitik", "LGBTI", "Menschenhandel", "Patientenverfügung und
#       Selbstbestimmung" among them) and the parlamentarische
#       Freundschaftsgruppen (42 bilateral groups). Each group starts a page:
#       its name (German, French, Italian), its presidents ("Dominik
#       Blunschy, Co-Präsident/in"), its secretariat, constitution date,
#       purpose and activities, then every member as "Surname Given
#       NR/CN/CN Fraktion M-E SZ". The SECRETARIAT block (a lobbyist's or an
#       association's staff member, with telephone and e-mail) is skipped
#       line by line and never stored: only council members are rows.
#       Members are matched to ch_members (sitting members) by surname,
#       given name and canton; a president is a member whose name the
#       presidents' list prints in the other order, with the register's
#       own word for the office ("Co-Präsident/in", "Coprésident/e").
#       Two requests and about a minute of pypdf a week.
#   pl  the Sejm API's bilateral groups (/sejm/term10/bilateralGroups, a
#       documented API: 87 polsko-... grupy parlamentarne on 21 October
#       2026), each group with its members (chairman, vice_chairman,
#       member; senators who joined are marked and keep their printed name
#       only), current memberships only (no membershipEnd). 88 requests.
#       The zespoły parlamentarne (the Sejm's subject groups, the closer
#       match to the UK's APPGs) are only on www.sejm.gov.pl, whose
#       robots.txt disallows every agent but Googlebot, and are not in the
#       API: a gap.
#   at  the Parliament's list of the 42 Bilaterale Parlamentarische Gruppen of
#       the XXVIII legislative period (one PDF, /dokument/eu-internationales/
#       bilaterales/Bilaterale_Parlamentarische_Gruppen.PDF, regenerated
#       daily; robots.txt allows it): one group a page, its Obmann or Obfrau,
#       then members of the Nationalrat and the Bundesrat side by side by
#       party, read with pypdf's layout mode. Names only (academic titles and
#       post-nominals dropped), matched to at_members by their words: 501
#       seats, all matched, on 21 October 2026.
#   hr  the Sabor's 80 interparliamentary friendship groups of the 11th
#       saziv (/hr/medunarodna-suradnja/skupine-prijateljstva, then each
#       group's page): the Voditelj and the Članovi, each linking the
#       member's page, whose slug is hr_members' key. The group's contact (a
#       Sabor official's e-mail) is outside the block read. 81 requests.
#   nl  the Tweede Kamer's five contactgroepen (with the Bundestag and the
#       Belgian, French, British and US parliaments) were already read with
#       the committee seats (CommissieZetelVastPersoon); since this day they
#       are kind cross_party, not committee (parse_nl_seats).
#   eu  the intergroups, from the EP Open Data API (fetch_eu_intergroups,
#       below): 28 in the 10th term.
#   ec  the Asamblea Nacional's Grupos Interparlamentarios de Amistad
#       (fetch_ec, below): 16 groups.
#
# NOT BUILT here, and why (21 October 2026):
#   ar  the Cámara de Diputados publishes its Grupos Parlamentarios de Amistad
#       (one PDF a period, 2026-2027: 67 groups) on www3.hcdn.gob.ar, but
#       hcdn.gob.ar is not read at all (Chris, 21 October 2026); the Senate's
#       own page (/micrositios/RInternacionalesOrganismos) still lists the
#       2021-23 groups (DP 82/2022): stale, not read. Its Grupos page
#       (/micrositios/RInternacionalesGrupos) lists the 2026 groups (DPP
#       42/26): read since 23 October 2026, fetch_ar_groups.
#   mx  the grupos de amistad are in the Chamber's Gaceta and on senado.gob.mx:
#       every Chamber host times out on robots.txt from the UK, the Senate's
#       answer 403.
#   cl  the Cámara's grupos interparlamentarios (camara.cl) answer a Cloudflare
#       403; the Senate's site 403.
#   pe  the ligas parlamentarias de amistad are on www3.congreso.gob.pe, whose
#       robots.txt ("Disallow: /*%2F*") our guard reads as disallowing the
#       pages: not read.
#   co  no official list (groups are ad hoc accidental committees).
#   uy, gt  the parliaments' sites answer 403; bo, do, hn, pa, sv: no list of
#       cross-party groups located (El Salvador's grupos parlamentarios are
#       the party caucuses).

CH_DOCS = "https://www.parlament.ch/centers/documents/de/"
CH_GROUP_PDFS = (("ch-gruppen", "gruppen-der-bundesversammlung.pdf", "Parlamentarische Gruppe"),
                 ("ch-freundschaftsgruppen", "freundschaftsgruppe-bundesversammlung.pdf",
                  "Parlamentarische Freundschaftsgruppe"))
CH_PAGE = re.compile(r"^\s*\d+/\d+\s*$")
CH_PRESIDENTS = re.compile(r"^Präsident/innen\s*/")
CH_SECRETARIAT = re.compile(r"^(?:Co-)?Sekretariat\s*/")
CH_CONSTITUTED = re.compile(r"^Konstituierung\s*/")
CH_MEMBERS = re.compile(r"^Mitglieder\s*/\s*Membres")
CH_MEMBER = re.compile(r"^(.+?)\s+(NR/CN/CN|SR/CE/CS)\s+(?:(?:Fraktion|Groupe|Gruppo)\s+(\S+)|"
                       r"Fraktionslos|Hors groupe|Non iscritto)\s+([A-Z]{2})\s*$")
CH_STAND = re.compile(r"Stand\s*/\s*état\s*/\s*stato:\s*(\d{2}\.\d{2}\.\d{4})")


def ch_group_name(line):
    """'Aktive Mobilität ()' -> 'Aktive Mobilität'."""
    return clean(re.sub(r"\(\s*\)\s*$", "", line or ""))


def parse_ch_register(text, group_type="Parlamentarische Gruppe", keys=None):
    """mi_groups rows from the text of one of the Article 63 ParlG registers:
    every council member of every group, presidents with their office.
    `keys` maps (folded 'surname given', canton) to ch_members.person_number."""
    lines = [l.strip() for l in (text or "").splitlines()]
    starts = [i for i, l in enumerate(lines) if CH_PRESIDENTS.match(l)]
    out = []
    for n, at in enumerate(starts):
        # The name: the first line of the page the group starts on.
        name, j = None, at - 1
        while j >= 0 and not CH_PAGE.match(lines[j]):
            j -= 1
        for l in lines[j + 1:at]:
            if l and not CH_PAGE.match(l):
                name = ch_group_name(l)
                break
        if not name:
            continue
        end = starts[n + 1] if n + 1 < len(starts) else len(lines)
        presidents, members, mode = [], [], "presidents"
        for l in lines[at + 1:end]:
            if CH_SECRETARIAT.match(l) or CH_CONSTITUTED.match(l):
                mode = "skip"            # the secretariat's staff and contacts: never stored
            elif CH_MEMBERS.match(l):
                mode = "members"
            elif mode == "presidents" and "," in l:
                who, _, office = l.rpartition(",")
                presidents.append((clean(who), clean(office)))
            elif mode == "members":
                m = CH_MEMBER.match(l)
                if m:
                    members.append((clean(m.group(1)), m.group(2)[:2], m.group(4)))
        offices = {frozenset(fold(w).split()): o for w, o in presidents}
        seen = set()
        for printed, council, canton in members:
            tokens = frozenset(fold(printed).split())
            role = offices.get(tokens, "Mitglied")
            seen.add(tokens)
            key = (keys or {}).get((fold(printed), canton)) or (keys or {}).get((fold(printed), None))
            out.append(group(member_key=key, member_ref=key, name=printed, kind="cross_party",
                             group_type=group_type, group_key=name, group_name=name, role=role))
        for who, office in presidents:              # a president not on the members' list
            if frozenset(fold(who).split()) not in seen:
                out.append(group(name=who, kind="cross_party", group_type=group_type,
                                 group_key=name, group_name=name, role=office))
    return out


def ch_keys(conn):
    """{(folded 'surname given', canton): person_number} for sitting members;
    (name, None) too where the name alone is unique."""
    out, names = {}, collections.Counter()
    try:
        rows = conn.execute("SELECT person_number, first_name, last_name, canton FROM ch_members "
                            "WHERE active=1").fetchall()
    except sqlite3.Error:
        return out
    for pn, first, last, canton in rows:
        n = fold("{0} {1}".format(last or "", first or ""))
        out[(n, canton)] = str(pn)
        names[n] += 1
    for pn, first, last, canton in rows:
        n = fold("{0} {1}".format(last or "", first or ""))
        if names[n] == 1:
            out[(n, None)] = str(pn)
    return out


def fetch_ch_groups(conn, client, today, log=print):
    """Switzerland's registers of parliamentary and friendship groups."""
    from src.robots_guard import guard
    from src.member_registers import pdf_text
    g = guard(client, FEED)
    keys = ch_keys(conn)
    out = {}
    for source, pdf, group_type in CH_GROUP_PDFS:
        # archive=False: each group's secretariat (a staff member's name,
        # telephone and e-mail) is printed beside the members.
        text = pdf_text(g.get_bytes(CH_DOCS + pdf, FEED, source, timeout=300, archive=False))
        rows = parse_ch_register(text, group_type, keys)
        if not rows:
            raise ValueError("{0}: no group read".format(pdf))
        stand = CH_STAND.search(text)
        note = "register as of {0}".format(iso(stand.group(1))) if stand else None
        out[source] = (rows, [], True, note)
        log("  ch: {0} seat(s) in {1} {2}(s){3}, {4} matched".format(
            len(rows), len({r["group_key"] for r in rows}), group_type,
            " ({0})".format(note) if note else "", sum(1 for r in rows if r["member_key"])))
    return out


PL_BILATERAL_ROLES = {"chairman": "przewodniczący", "vice_chairman": "wiceprzewodniczący",
                      "secretary": "sekretarz", "member": "członek"}


def parse_pl_bilateral(detail, term):
    """Current members of one Sejm bilateral group (/bilateralGroups/<id>)."""
    out = []
    name = clean((detail or {}).get("name"))
    if not name:
        return out
    for m in detail.get("members") or []:
        if m.get("membershipEnd") or not m.get("name"):
            continue
        senator = bool(m.get("senator"))
        key = None if senator or not m.get("id") else "{0}/{1}".format(term, m["id"])
        printed = clean(m["name"])
        # 'Romowicz Bartosz' (surname first) -> 'Bartosz Romowicz', as pl_members prints it.
        bits = printed.split(" ")
        if len(bits) >= 2:
            printed = " ".join(bits[1:] + bits[:1])
        out.append(group(member_key=key, member_ref=key or None, name=printed + (
            " (senator)" if senator else ""), kind="cross_party",
            group_type="Grupa bilateralna", group_key=str(detail.get("id") or name),
            group_name=name, role=PL_BILATERAL_ROLES.get(m.get("type"), m.get("type")),
            start=m.get("membershipStart")))
    return out


def fetch_pl_groups(conn, client, today, log=print):
    """Poland's bilateral parliamentary groups (Sejm API)."""
    groups = client.get_json("{0}/term{1}/bilateralGroups".format(PL_API, PL_TERM), FEED,
                             "pl-bilateral")
    rows = []
    for gr in groups or []:
        if gr.get("id") is None:
            continue
        rows += parse_pl_bilateral(client.get_json("{0}/term{1}/bilateralGroups/{2}".format(
            PL_API, PL_TERM, gr["id"]), FEED, "pl-bilateral-{0}".format(gr["id"])), PL_TERM)
    if not rows:
        raise ValueError("the Sejm API listed no bilateral group member")
    log("  pl: {0} seat(s) in {1} bilateral group(s)".format(
        len(rows), len({r["group_key"] for r in rows})))
    return rows


AT_BILATERAL = ("https://www.parlament.gv.at/dokument/eu-internationales/bilaterales/"
                "Bilaterale_Parlamentarische_Gruppen.PDF")
AT_GROUP_HEAD = re.compile(r"^\s*Parlamentarische Gruppe\s*$")
AT_CHAIR = re.compile(r"^\s*(Obmann|Obfrau|Obleute)\s*:\s*(.+?)\s*$")
AT_PARTY = re.compile(r"^([A-Za-zÖÜÄöüä]+)\s*:\s{2,}")


def at_plain_name(printed):
    """'Mag. Dr. Julia Deutsch' / 'Barbara Teiber, MA' / 'a Claudia Arpa' (the
    superscript of 'Mag.a' on its own line) -> 'Julia Deutsch' ...: academic
    titles and post-nominals dropped."""
    s = clean(printed).split(",")[0]
    words = [w for w in s.split() if "." not in w and len(w) > 1 and not w.startswith("(") and
             w not in ("MA", "BA", "MSc", "MBA", "MLS", "BEd", "MEd", "PhD", "LL.M.", "MAS", "Bakk")]
    return " ".join(words)


def parse_at_bilateral(pages, keys=None):
    """mi_groups rows from the layout text of the Parliament's list of the
    bilateral parliamentary groups: one group a page (the first pages are the
    summary of chairs, skipped); members of the Nationalrat and the
    Bundesrat side by side, by party; the chair (Obmann / Obfrau) named
    above them. `keys` maps a frozenset of folded name words to
    at_members.pad."""
    out = []
    for page in pages or []:
        lines = page.splitlines()
        head = [i for i, l in enumerate(lines) if AT_GROUP_HEAD.match(l)]
        if not head:
            continue
        chair_at = next((i for i in range(head[0] + 1, len(lines)) if AT_CHAIR.match(lines[i])),
                        None)
        if chair_at is None:
            continue
        name = clean(" ".join(lines[head[0] + 1:chair_at]))
        m = AT_CHAIR.match(lines[chair_at])
        office, chair = m.group(1), frozenset(fold(at_plain_name(m.group(2))).split())
        cols = next((i for i in range(chair_at, len(lines)) if "Bundesrat:" in lines[i]), None)
        if cols is None:
            continue
        split = lines[cols].index("Bundesrat:") - 2
        for l in lines[cols + 1:]:
            l = AT_PARTY.sub(lambda mm: " " * len(mm.group(0)), l)
            for chamber, part in (("Nationalrat", l[:split]), ("Bundesrat", l[split:])):
                who = at_plain_name(part)
                if not who:
                    continue
                tokens = frozenset(fold(who).split())
                key = (keys or {}).get(tokens)
                out.append(group(member_key=key, member_ref=key, name=who, kind="cross_party",
                                 group_type="Bilaterale Parlamentarische Gruppe ({0})".format(chamber),
                                 group_key=name, group_name="Parlamentarische Gruppe " + name,
                                 role=office if tokens == chair else "Mitglied"))
    return out


def at_keys(conn):
    """{frozenset of folded name words: pad}, from at_members' 'Auer Katrin,
    Mag.' (unique names only)."""
    got = {}
    try:
        rows = conn.execute("SELECT pad, name FROM at_members").fetchall()
    except sqlite3.Error:
        return {}
    for pad, name in rows:
        k = frozenset(fold(at_plain_name(name)).split())
        got.setdefault(k, set()).add(str(pad))
    return {k: next(iter(v)) for k, v in got.items() if len(v) == 1}


def fetch_at_groups(conn, client, today, log=print):
    """Austria's bilateral parliamentary groups (the Parliament's list, PDF)."""
    from src.robots_guard import guard
    from src.member_registers import pdf_layout_pages
    raw = guard(client, FEED).get_bytes(AT_BILATERAL, FEED, "at-bilaterale-gruppen", timeout=300)
    rows = parse_at_bilateral(pdf_layout_pages(raw), at_keys(conn))
    if not rows:
        raise ValueError("the list of bilateral groups named no member")
    log("  at: {0} seat(s) in {1} bilateral group(s), {2} matched".format(
        len(rows), len({r["group_key"] for r in rows}), sum(1 for r in rows if r["member_key"])))
    return rows


HR_FRIENDS = HR_SITE + "/hr/medunarodna-suradnja/skupine-prijateljstva"
HR_FRIENDS_LINK = re.compile(
    r'href="(/hr/medunarodna-suradnja/meduparlamentarna-skupina-prijateljstva-[a-z0-9-]+-saziv)"')
HR_SUBTITLE = re.compile(r'(?s)<div class="sub-title">\s*<h2>(.*?)</h2>')
HR_FRIEND = re.compile(r'<a id="clanstvo-\d+" href="/hr/zastupnici/([a-z0-9-]+-\d+-saziv)">([^<]+)</a>')


def hr_friendship_links(page):
    return list(dict.fromkeys(HR_FRIENDS_LINK.findall(page or "")))


def parse_hr_friendship(page, path, keep=None):
    """Seats in one interparliamentary friendship group: the Voditelj (head)
    and Članovi, each a member link. The group's contact (a Sabor official's
    e-mail, printed below the members) is outside the block read."""
    import html as _html
    title = HR_SUBTITLE.search(page or "")
    name = clean(_html.unescape(re.sub(r"<[^>]+>", " ", title.group(1)))) if title else None
    start = (page or "").find("view-display-id-clanstva")
    if not name or start < 0:
        return []
    end = page.find("view-display-id-contact", start)
    block = page[start:end if end > 0 else None]
    marks = [(m.start(), "role", clean(_html.unescape(m.group(1)))) for m in HR_ROLE.finditer(block)]
    marks += [(m.start(), "member", (m.group(1), clean(_html.unescape(m.group(2)))))
              for m in HR_FRIEND.finditer(block)]
    out, role = [], None
    for _pos, what, value in sorted(marks, key=lambda x: x[0]):
        if what == "role":
            role = value
            continue
        slug, printed = value
        out.append(group(member_key=slug if keep is None or slug in keep else None,
                         member_ref=slug, name=printed, kind="cross_party",
                         group_type="Međuparlamentarna skupina prijateljstva",
                         group_key=path.rsplit("/", 1)[-1], group_name=name, role=role))
    return out


def fetch_hr_groups(conn, client, today, log=print):
    """Croatia's interparliamentary friendship groups (the Sabor's pages)."""
    from src.robots_guard import guard
    g = guard(client, FEED)
    keep = member_keys(conn, "SELECT slug FROM hr_members")
    links = hr_friendship_links(g.get_text(HR_FRIENDS, FEED, "hr-skupine-prijateljstva"))
    if not links:
        raise ValueError("the Sabor's page links no friendship group")
    rows = []
    for path in links:
        rows += parse_hr_friendship(g.get_text(HR_SITE + path, FEED,
                                               "hr-" + path.rsplit("/", 1)[-1][:80]), path, keep)
    log("  hr: {0} seat(s) in {1} of {2} friendship group(s), {3} matched".format(
        len(rows), len({r["group_key"] for r in rows}), len(links),
        sum(1 for r in rows if r["member_key"])))
    return rows


# The European Parliament's intergroups (21 October 2026, UK-parity package
# 8). The intergroups (cross-party groups of Members, Rule 35 of the Rules of
# Procedure, declared to the Conference of Presidents each term) are
# published on www.europarl.europa.eu behind its WAF challenge (never
# fetched), but the EP Open Data API (a documented API, exempt in
# robots_guard.DOCUMENTED_APIS) carries them as corporate bodies of
# classification WORKING_GROUP labelled 'IG10-01' ... 'IG10-28' in the 10th
# term (prefLabel 'Intergroup on Anti-Corruption' ...), and each Member's
# record (/meps/<id>) lists their memberships of them with dates and role.
# There is no per-group member list, so every sitting Member's record is read
# (about 720 requests, at EU_THROTTLE_S apart: the API's 500-requests-per-5-
# minutes limit, as tools/eu_meps_enrich.py) within a time budget of 15
# minutes, which reached 527 on 21 October 2026; each week starts 500
# Members further on, and a Member not reached this run keeps last run's
# rows, so every record is read at least once a fortnight. The record's other fields
# (birthday, place of birth, e-mail) are never read into a row. Each
# intergroup's name is one request, asked once per run.

EU_API_BASE = "https://data.europarl.europa.eu/api/v2/"
EU_MEPS_CURRENT = EU_API_BASE + "meps/show-current?format=application%2Fld%2Bjson&offset=0&limit=1000"
EU_MEP = EU_API_BASE + "meps/{0}?format=application%2Fld%2Bjson"
EU_BODY = EU_API_BASE + "corporate-bodies/{0}?format=application%2Fld%2Bjson&language=en"
EU_IG_LABEL = re.compile(r"^IG10-\d+$")
EU_THROTTLE_S = 0.65
EU_BUDGET_S = 900


def eu_role(uri):
    word = (uri or "").rsplit("/", 1)[-1].replace("_", " ").strip().lower()
    return word[:1].upper() + word[1:] if word else None


def parse_eu_memberships(record):
    """[(org id, role, start, end)] of a Member's current WORKING_GROUP
    memberships, from /meps/<id>."""
    data = (record or {}).get("data") or [record or {}]
    out = []
    for m in (data[0] if data else {}).get("hasMembership") or []:
        if not str(m.get("membershipClassification", "")).endswith("WORKING_GROUP"):
            continue
        during = m.get("memberDuring") or {}
        if during.get("endDate"):
            continue
        org = str(m.get("organization") or "").rsplit("/", 1)[-1]
        if org:
            out.append((org, eu_role(m.get("role")), during.get("startDate"), None))
    return out


def eu_body(reply):
    """(label, English name) of a corporate body."""
    d = ((reply or {}).get("data") or [{}])[0]
    pref = d.get("prefLabel") or {}
    return d.get("label"), (pref.get("en") if isinstance(pref, dict) else pref) or d.get("label")


def fetch_eu_intergroups(conn, client, today, log=print, budget_s=EU_BUDGET_S, throttle=None):
    import time
    from src.robots_guard import guard
    client = guard(client, FEED)
    throttle = EU_THROTTLE_S if throttle is None else throttle
    started = time.monotonic()
    current = client.get_json(EU_MEPS_CURRENT, FEED, "eu-meps-current")
    meps = [(str(d.get("identifier")), d.get("label")) for d in (current or {}).get("data") or []
            if d.get("identifier")]
    if not meps:
        raise ValueError("the EP API listed no sitting Member")
    # A run reads about 500 records in the budget (measured 21 October 2026:
    # 527 of 719 in 15 minutes), so each week starts 500 further on: every
    # Member is read at least once a fortnight.
    week = datetime.date.fromisoformat(today).isocalendar()[1]
    start = (week * 500) % len(meps)
    meps = meps[start:] + meps[:start]
    bodies, rows, read, unread = {}, [], set(), []
    for n, (pid, label) in enumerate(meps):
        if time.monotonic() - started > budget_s:
            unread = [p for p, _ in meps[n:]]
            break
        if n and throttle:
            time.sleep(throttle)
        # archive=False: the record carries the Member's birthday and e-mail.
        rec = client.get_json(EU_MEP.format(pid), FEED, "eu-mep-{0}".format(pid), archive=False)
        read.add(pid)
        for org, role, start, end in parse_eu_memberships(rec):
            if org not in bodies:
                bodies[org] = eu_body(client.get_json(EU_BODY.format(org), FEED,
                                                      "eu-body-{0}".format(org)))
            code, name = bodies[org]
            if not EU_IG_LABEL.match(code or ""):
                continue
            rows.append(group(member_key=pid, member_ref=pid, name=label, kind="cross_party",
                              group_type="Intergroup", group_key=code, group_name=name,
                              role=role, start=start, end=end))
    # Members not reached keep last run's rows.
    cols = ("member_key", "member_ref", "name", "kind", "group_type", "group_key",
            "group_name", "role", "start", "end")
    if unread:
        keep = set(unread)
        for r in conn.execute("SELECT {0} FROM mi_groups WHERE cc='eu' AND "
                              "source='eu-intergroups'".format(", ".join(cols))):
            if r[0] in keep:
                rows.append(dict(zip(cols, tuple(r))))
    log("  eu: {0} intergroup seat(s) in {1} intergroup(s), {2} of {3} Member record(s) read{4}"
        .format(len(rows), len({r["group_key"] for r in rows}), len(read), len(meps),
                "; the rest next run, last rows kept" if unread else ""))
    return {"eu-intergroups": (rows, [], not unread,
                               "{0} of {1} Members read".format(len(read), len(meps)))}


# Ecuador (21 October 2026, UK-parity package 8) -----------------------------------------
#
# The Asamblea Nacional's Grupos Interparlamentarios de Amistad of the
# 2025-2029 period, constituted by resolution of the Presidency
# (PAN-NAOP-...-2025), are listed on one page of www.asambleanacional.gob.ec
# (/es/contenido/grupos-interparlamentarios-de-amistad-0; robots.txt allows
# it, Crawl-delay 1 honoured by the guard): a table of each group's country,
# Presidente, Secretario/a and Miembros (17 groups on 21 October 2026). Names
# only: matched to ec_members by the folded sorted name tokens
# (src/ec_store.name_key), unique matches only. One request.

EC_GROUPS = ("https://www.asambleanacional.gob.ec/es/contenido/"
             "grupos-interparlamentarios-de-amistad-0")


def _ec_text(cell):
    import html as _html
    return clean(_html.unescape(re.sub(r"<[^>]+>", " ", (cell or "").replace("&nbsp;", " "))))


def parse_ec_groups(markup, keys=None):
    """mi_groups rows from the friendship groups' table: every member, the
    president and the secretary with their office."""
    import html as _html
    from src.ec_store import name_key
    out = []
    for row in re.findall(r"(?s)<tr>(.*?)</tr>", markup or ""):
        cells = re.findall(r"(?s)<td[^>]*>(.*?)</td>", row)
        if len(cells) < 4 or "<strong>" in cells[0]:
            continue
        country = _ec_text(cells[0])
        if not country:
            continue
        officers = {}
        for cell, office in ((cells[1], "Presidente"), (cells[2], "Secretario/a")):
            who = _ec_text(cell)
            if who:
                officers[name_key(who)] = (who, office)
        members = [clean(_html.unescape(re.sub(r"<[^>]+>", " ", m))).lstrip("- ").strip()
                   for m in re.split(r"<br\s*/?>", cells[3].replace("&nbsp;", " "))]
        members = [m for m in members if m]
        gname = "Grupo Interparlamentario de Amistad Ecuador - {0}".format(country)
        seen = set()
        for who in members + [w for k, (w, _) in officers.items()]:
            k = name_key(who)
            if k in seen:
                continue
            seen.add(k)
            key = (keys or {}).get(k)
            out.append(group(member_key=key, member_ref=key, name=who, kind="cross_party",
                             group_type="Grupo Interparlamentario de Amistad", group_key=country,
                             group_name=gname, role=officers.get(k, (None, "Miembro"))[1]))
    return out


def ec_keys(conn):
    got = {}
    try:
        for mid, key in conn.execute("SELECT member_id, name_key FROM ec_members"):
            got.setdefault(key, set()).add(str(mid))
    except sqlite3.Error:
        return {}
    return {k: next(iter(v)) for k, v in got.items() if len(v) == 1}


def fetch_ec(conn, client, today, log=print, **_):
    """Ecuador: the Asamblea's interparliamentary friendship groups."""
    from src.robots_guard import guard
    rows = parse_ec_groups(guard(client, FEED).get_text(EC_GROUPS, FEED, "ec-grupos-amistad"),
                           ec_keys(conn))
    if not rows:
        raise ValueError("the Asamblea's page listed no friendship group")
    log("  ec: {0} seat(s) in {1} friendship group(s), {2} matched".format(
        len(rows), len({r["group_key"] for r in rows}), sum(1 for r in rows if r["member_key"])))
    return {"ec-grupos-amistad": (rows, [], True, None)}


# --- Tier-2 cross-party groups (23 October 2026: Chris, 'source the data where we are short') ---
#
# Three more editions' friendship groups, each from the parliament's own
# publication, asked through src/robots_guard (one or two requests a week each):
#
#   ar  the Senate's Grupos Parlamentarios de Amistad, as constituted by DPP
#       42/26: www.senado.gob.ar/micrositios/RInternacionalesGrupos (robots.txt
#       shuts out only the Internet Archive's crawlers). One accordion panel a
#       group (the country), its Presidencia and Vicepresidencia, then every
#       member as 'SURNAME, Given'. Matched to ar_members (senators) by the
#       folded name, unique matches only. The page carried the 2021-23 groups
#       until this term's decree; on 23 October 2026 it lists the 2026 groups
#       (the Organismos page package 8 looked at is a different list). The
#       Cámara de Diputados' groups stay unread (www3.hcdn.gob.ar: AR4).
#   it  the Italian IPU group's Sezioni bilaterali di amicizia, XIX
#       legislature: internazionale.camera.it/uip/bilaterali-amicizia links
#       the current list of section presidents (a PDF, 'REV16 ... 16 gennaio
#       2025'), 85 sections, each 'N. COUNTRY  On./Sen. Given SURNAME  GROUP'.
#       Presidents only (the list prints no members), deputies and senators,
#       matched to it_members of the right House by their name words, unique
#       matches only. internazionale.camera.it answered 403 in package 8 (21
#       October 2026) and 200 on 23 October 2026: a refusal is a [gap] line.
#   be  the Belgian IPU group's 74 bilateral sections (groupes d'amitié) of
#       the federal Parliament: ipu.senate.be/ipu/sections_fr.html, by regional
#       group, each section's president and vice-president as '(M./Mme Name,
#       Chambre|Sénat, party)'. Officers only (the page prints no members; it
#       points to the sections' secretaries, who are staff and never read).
#       Chamber members matched to be_members by their name words; senators
#       keep the printed name. Answered 403 on 21 October 2026, 200 on 23
#       October 2026.
#
# Still NOT BUILT, and why (23 October 2026): ie (friendship groups are
# convened under the Ceann Comhairle; the Oireachtas publishes no list or
# membership: oireachtas.ie/en/inter-parliamentary-work/ says only that they
# exist); au (aph.gov.au's Parliamentary Friendship Groups pages: its WAF
# answers us 403, no other publisher); es (the Cortes dissolved on 5 October
# 2026; the new Cortes' grupos de amistad not before 23 December 2026, and
# www.senado.es answers 403); hu (the W-API has no friendship-group service;
# parlament.hu's pages are behind a CAPTCHA for the laptop and the
# memberships behind an undocumented widget POST); mx (every Chamber host
# times out on robots.txt from the UK, the Senate 403); cl (camara.cl
# Cloudflare 403; the Senate publishes no list); pe (the 2026-2031 ligas are
# being re-formed in the new bicameral Congress, and www3.congreso.gob.pe's
# robots.txt disallows the pages as the guard reads it); co (groups are ad hoc
# accidental committees, no list); uy, gt (403); bo, do, hn, pa, sv (no list).

AR_FRIENDS = AR_SITE + "/micrositios/RInternacionalesGrupos"
_AR_FR_PANEL = re.compile(
    r'(?s)class="accordion-toggle"[^>]*>(.*?)<span.*?class="accordion-inner">(.*?)</div>')
_AR_FR_DECREE = re.compile(r"seg[uú]n\s*<a[^>]*>\s*(DPP\s*[\d/]+)")
_AR_FR_OFFICE = re.compile(r"^(Presidencia|Vicepresidencia|Secretar[ií]a)\s*:\s*(.+)$")
_AR_FR_NAME = re.compile(r"^([^,a-zß-öø-ÿ]+),\s*([^,]+)$")   # 'SURNAME, Given': the surname in capitals


def ar_friend_name(text):
    """'ÁVILA,, Beatriz Luisa' / 'TERENZI,Edith Elizabeth' / 'GOERLING LARA,
    Enrique. Martín' -> 'SURNAME, Given' as printed, its typos tidied; None
    for a line that is not a name (a regional group's list of countries)."""
    s = clean(re.sub(r",+\s*", ", ", text or "").replace(".", " "))
    m = _AR_FR_NAME.match(s)
    return "{0}, {1}".format(clean(m.group(1)), clean(m.group(2))) if m else None


def _br_lines(fragment):
    import html as _html
    s = re.sub(r"\s+", " ", fragment or "")             # the source's own line wraps are spaces
    s = re.sub(r"(?i)<br\s*/?>|</p>", "\n", s)
    s = _html.unescape(re.sub(r"<[^>]+>", " ", s)).replace("\xa0", " ")
    return [clean(l) for l in s.split("\n") if clean(l)]


def _name_index(rows, words=None):
    """{folded key: member_key} from (member_key, name) rows, unique names only."""
    got = {}
    for key, name in rows:
        k = words(name) if words else fold(name)
        if k:
            got.setdefault(k, set()).add(str(key))
    return {k: next(iter(v)) for k, v in got.items() if len(v) == 1}


def _rows_or_empty(conn, sql):
    try:
        return conn.execute(sql).fetchall()
    except sqlite3.Error:
        return []


def parse_ar_friendship(page, keys=None):
    """mi_groups rows from the Senate's friendship-group page: every member
    of each group, with the Presidencia and Vicepresidencia as roles."""
    import html as _html
    decree = _AR_FR_DECREE.search(page or "")
    decree = clean(decree.group(1)) if decree else None
    out = []
    for head, body in _AR_FR_PANEL.findall(page or ""):
        country = clean(_html.unescape(re.sub(r"<[^>]+>", " ", head)))
        if not country:
            continue
        seen = set()
        for line in _br_lines(body):
            m = _AR_FR_OFFICE.match(line)
            role, who = (m.group(1), m.group(2)) if m else ("Integrante", line)
            who = ar_friend_name(who)
            if not who or fold(who) in seen:
                continue
            seen.add(fold(who))
            key = (keys or {}).get(fold(who))
            out.append(group(member_key=key, member_ref=key, name=who, kind="cross_party",
                             group_type="Grupo Parlamentario de Amistad (Senado{0})".format(
                                 ", " + decree if decree else ""),
                             group_key=country, group_name="Grupo de Amistad con " + country,
                             role=role))
    return out


def fetch_ar_groups(conn, client, today, log=print):
    """Argentina: the Senate's Grupos Parlamentarios de Amistad (one page)."""
    from src.robots_guard import guard
    keys = _name_index(_rows_or_empty(
        conn, "SELECT member_key, name FROM ar_members WHERE chamber = 'senado' AND current = 1"))
    rows = parse_ar_friendship(guard(client, FEED).get_text(
        AR_FRIENDS, FEED, "ar-senado-grupos-amistad", archive=False), keys)  # the page names its staff
    if not rows:
        raise ValueError("the Senate's page listed no friendship group")
    log("  ar: {0} seat(s) in {1} friendship group(s), {2} matched".format(
        len(rows), len({r["group_key"] for r in rows}), sum(1 for r in rows if r["member_key"])))
    return rows


IT_UIP_SITE = "https://internazionale.camera.it"
IT_UIP_SECTIONS = IT_UIP_SITE + "/uip/bilaterali-amicizia"
_IT_UIP_PDF = re.compile(r'href="(/sites/internazionale/files/[^"]+\.pdf)"', re.I)
_IT_UIP_ROW = re.compile(r"^\s*(\d+)\.\s+(.+?)\s{2,}(On\.|Sen\.|Pres\.)\s+(.+?)\s{2,}(\S.*?)\s*$")
_IT_UIP_REV = re.compile(r"(REV\d+[_ ]\s*\d{1,2}\s+\w+\s+\d{4})")


def it_uip_pdf_link(page):
    got = _IT_UIP_PDF.findall(page or "")
    return IT_UIP_SITE + got[0] if got else None


def _it_words(name):
    return frozenset(w for w in fold(name).replace("'", " ").replace("’", " ").split() if len(w) > 1)


def parse_it_uip_sections(pages, camera=None, senato=None):
    """mi_groups rows, one a section: its president ('On.' a deputy, 'Sen.' a
    senator), the section's name with any continuation lines (the countries a
    grouped section covers)."""
    out, cur = [], None
    text = "\n".join(pages or [])
    rev = _IT_UIP_REV.search(text)
    for line in text.splitlines():
        m = _IT_UIP_ROW.match(line)
        if m:
            num, country, title, who, party = m.groups()
            cur = {"num": num, "country": clean(country), "title": title, "who": clean(who),
                   "party": clean(party)}
            out.append(cur)
            continue
        if cur is not None:
            indent = len(line) - len(line.lstrip())
            if line.strip() and indent < 30 and not re.match(r"^\s*\d+\s*$", line):
                # The countries column wrapping (a grouped section's list); a
                # wrapped party label sits far right and is not read.
                cur["country"] = clean(cur["country"] + " " + re.split(r"\s{3,}", line.strip())[0])
            elif not line.strip():
                cur = None
    rows = []
    for s in out:
        # 'Pres. CASINI': the section the IPU group's own President (a
        # senator in the XIX) keeps; looked up in both Houses.
        senator = s["title"] != "On."
        key = ((senato if senator else camera) or {}).get(_it_words(s["who"]))
        if key is None and s["title"] == "Pres.":
            hits = [k for w, k in list((senato or {}).items()) + list((camera or {}).items())
                    if _it_words(s["who"]) <= w]
            key = hits[0] if len(hits) == 1 else None
        name = re.sub(r"\s+", " ", s["country"]).strip(" ,")
        rows.append(group(member_key=key, member_ref=key, name=s["who"], kind="cross_party",
                          group_type="Sezione bilaterale di amicizia UIP ({0})".format(
                              "Senato" if senator else "Camera"),
                          group_key=s["num"], group_name="Sezione bilaterale di amicizia " + name,
                          role="Presidente"))
    return rows, (rev.group(1) if rev else None)


def fetch_it_groups(conn, client, today, log=print):
    """Italy: the presidents of the Italian IPU group's bilateral sections."""
    from src.robots_guard import guard
    from src.member_registers import pdf_layout_pages
    g = guard(client, FEED)
    link = it_uip_pdf_link(g.get_text(IT_UIP_SECTIONS, FEED, "it-uip-sezioni"))
    if not link:
        raise ValueError("the IPU group's page links no list of sections")
    camera = _name_index(_rows_or_empty(conn, "SELECT member_key, name FROM it_members "
                                              "WHERE chamber = 'camera' AND (person_key IS NULL "
                                              "OR person_key = member_key)"), _it_words)
    senato = _name_index(_rows_or_empty(conn, "SELECT member_key, name FROM it_members "
                                              "WHERE chamber = 'senato'"), _it_words)
    rows, rev = parse_it_uip_sections(pdf_layout_pages(g.get_bytes(link, FEED, "it-uip-sezioni-pdf",
                                                                   timeout=120)), camera, senato)
    if not rows:
        raise ValueError("the list of sections named no president")
    log("  it: {0} section president(s) ({1}), {2} matched".format(
        len(rows), rev or "undated", sum(1 for r in rows if r["member_key"])))
    return rows


BE_IPU_SECTIONS = "https://ipu.senate.be/ipu/sections_fr.html"
_BE_SECTION = re.compile(r"^(.+?)\s*\((M\.|Mme)\s+(.+?),\s*(Chambre|S[ée]nat),?\s+(.+?)\)(?:\s*-\s*\(.*\))?$")
_BE_VICE = re.compile(r"^\(Vice-Pr[ée]sidente?\s*:\s*(M\.|Mme)\s+(.+?),\s*(Chambre|S[ée]nat),\s*(.+?)\)$")
_BE_REGION = re.compile(r"(?s)<B>(.*?)</B>", re.I)


def _be_words(name):
    return frozenset(fold(name).replace("-", " ").split())


def parse_be_ipu_sections(markup, keys=None):
    """mi_groups rows: each section's president and vice-president, Chamber
    members matched to be_members by their name words."""
    import html as _html
    out, region = [], None
    for part in re.split(r"(?is)(<B>.*?</B>)", markup or ""):
        if part[:3].upper() == "<B>":
            region = clean(_html.unescape(re.sub(r"<[^>]+>", " ", part)))
            continue
        section = None
        for line in _br_lines(part):
            m = _BE_SECTION.match(line)
            v = _BE_VICE.match(line)
            if m and not line.startswith("("):
                section = clean(m.group(1))
                who, house, party, role = m.group(3), m.group(4), m.group(5), "Président(e)"
            elif v and section:
                who, house, party, role = v.group(2), v.group(3), v.group(4), "Vice-président(e)"
            else:
                continue
            chamber = house == "Chambre"
            key = (keys or {}).get(_be_words(who)) if chamber else None
            out.append(group(member_key=key, member_ref=key, name=clean(who), kind="cross_party",
                             group_type="Section bilatérale UIP ({0}; {1})".format(
                                 house, region or "Groupe belge"),
                             group_key=section, group_name="Section bilatérale " + section,
                             role=role))
    return out


def fetch_be_groups(conn, client, today, log=print):
    """Belgium: the officers of the Belgian IPU group's bilateral sections."""
    from src.robots_guard import guard
    keys = _name_index(_rows_or_empty(conn, "SELECT member_key, name FROM be_members "
                                            "WHERE current = 1"), _be_words)
    rows = parse_be_ipu_sections(guard(client, FEED).get_text(
        BE_IPU_SECTIONS, FEED, "be-ipu-sections", archive=False), keys)  # a staff e-mail in its head
    if not rows:
        raise ValueError("the Belgian IPU group's page listed no section")
    log("  be: {0} officer(s) of {1} bilateral section(s), {2} matched".format(
        len(rows), len({r["group_key"] for r in rows}), sum(1 for r in rows if r["member_key"])))
    return rows


def _with_sources(out, label, fetch, log, *args, **kw):
    """Add another module's sources ({source: (groups, interests, full,
    note)}) to a country's reply; a failure is a [gap] line and leaves those
    sources' last rows standing, never the country's other sources."""
    try:
        got = fetch(*args, log=log, **kw)
    except Exception as exc:                  # noqa: BLE001 - one source is a gap, never the country's run
        log("  [gap] member-intel {0}: {1}; last run's rows kept".format(label, str(exc)[:160]))
        return out
    out.update(got)
    return out


def _with(out, source, fetch, log, *args):
    """Add a second source's seats to a country's reply; its failure is a
    [gap] line and leaves its last rows standing, never the first source's."""
    try:
        rows = fetch(*args, log=log)
    except Exception as exc:                  # noqa: BLE001 - one source is a gap, never the country's run
        log("  [gap] member-intel {0}: {1}; last run's rows kept".format(source, str(exc)[:160]))
        return out
    out[source] = (rows, [], True, None)
    return out


def fetch_ie(conn, client, today, log=print, **kw):
    """Ireland's Register of Members' Interests (src/member_registers.py) and,
    since 20 October 2026, its committee seats (Oireachtas API)."""
    from src import member_registers as mr
    out = mr.fetch_ie(conn, client, today, log=log, **kw)
    return _with(out, "ie-committees", fetch_ie_committees, log, conn, client, today)


def fetch_ca(conn, client, today, log=print, **kw):
    """Canada's Ethics Commissioner's public registry (src/member_registers.py)
    and, since 21 October 2026, the parliamentary associations, groups and
    friendship groups (parl.ca/diplomacy, refused since that day: a [gap]
    line, last rows kept). Since 22 October 2026 (src/ca_member_derived.py)
    also the Senate's own committee pages and contact list (sencanada.ca),
    and the House and joint committee seats DERIVED from the evidence and
    minutes already in the raw archive (no fetch)."""
    from src import ca_member_derived as cd
    from src import member_registers as mr
    out = mr.fetch_ca(conn, client, today, log=log, **kw)
    out = _with(out, "ca-associations", fetch_ca_groups, log, conn, client, today)
    out = _with_sources(out, "ca-senate", cd.senate_intel, log, conn, client, today)
    return _with(out, cd.DERIVED_GROUPS, ca_derived_committees, log, conn, client, today)


def ca_derived_committees(conn, client, today, log=print):
    """src/ca_member_derived.committees_from_records over the client's raw archive."""
    from src import ca_member_derived as cd
    raw = getattr(client, "raw_dir", None) or getattr(getattr(client, "_client", None), "raw_dir",
                                                      None) or os.path.join(ROOT, "data", "raw")
    return cd.committees_from_records(conn, raw, log=log)


def fetch_us(conn, client, today, log=print, **kw):
    """US House Members' financial disclosures (src/us_disclosures.py)."""
    from src import us_disclosures as fd
    out = fd.fetch_us(conn, client, today, log=log, **kw)
    # Committee seats (congress-legislators), 20 October 2026.
    out = _with(out, "us-committees", fetch_us_committees, log, conn, client, today)
    # Caucus officers (the CHA's CMO list), 21 October 2026.
    return _with(out, "us-cmo", fetch_us_cmo, log, conn, client, today)


def fetch_eu(conn, client, today, log=print, **kw):
    """The European Parliament's declared conflicts of interest (EP Open
    Data, src/member_registers.py), 21 October 2026, and its intergroups.

    25 October 2026 (Chris: "fix the 13 readers that stored nothing"): the
    declarations are a source of their own (_with_sources), as Argentina's
    are. On 24 October their FetchError (/meps-declarations answered HTTP
    500) ended this function before the intergroups were asked, so neither
    stored a row; now a failure of either is a [gap] line and the other is
    still read. Only when both fail is it the country's failure."""
    from src import member_registers as mr
    out = _with_sources({}, mr.EU_SOURCE, mr.fetch_eu, log, conn, client, today, **kw)
    # The intergroups (EP Open Data, 21 October 2026, UK-parity package 8).
    out = _with_sources(out, "eu-intergroups", fetch_eu_intergroups, log, conn, client, today)
    if not out:
        raise ValueError("neither the declared conflicts nor the intergroups were read")
    return out


def fetch_ar(conn, client, today, log=print, **kw):
    """Argentina: the Senate's committee seats (fetch_ar_committees, UK-parity
    package 7) and, as a second source, the national legislators'
    declarations (the Oficina Anticorrupción's open data,
    src/member_registers.py), both 21 October 2026. A failure of the
    declarations is a [gap] line and never costs the committee seats."""
    from src import member_registers as mr
    out = fetch_ar_committees(conn, client, today, log=log, **kw)
    # The Senate's friendship groups (23 October 2026: Chris, 'source the data where we are short').
    out = _with(out, "ar-senado-grupos-amistad", fetch_ar_groups, log, conn, client, today)
    return _with_sources(out, "ar-declaraciones", mr.fetch_ar, log, conn, client, today, **kw)


def fetch_hu(conn, client, today, log=print, **kw):
    """Hungary: Part C (economic interests) of the members' own declarations
    (src/member_registers.py), 21 October 2026. The committee seats are
    written by tools/hu_rollcalls.py (W-API, source 'hu-bizottsagok')."""
    from src import member_registers as mr
    return mr.fetch_hu(conn, client, today, log=log, **kw)


FETCHERS = {"br": fetch_br, "nl": fetch_nl, "ch": fetch_ch, "pl": fetch_pl, "fr": fetch_fr,
            "it": fetch_it, "at": fetch_at, "de": fetch_de, "ie": fetch_ie, "ca": fetch_ca,
            "us": fetch_us, "hr": fetch_hr, "pt": fetch_pt, "be": fetch_be, "eu": fetch_eu,
            "ar": fetch_ar, "cl": fetch_cl, "co": fetch_co, "hu": fetch_hu,
            "ec": fetch_ec}
COUNTRIES = tuple(FETCHERS)


def collect(conn, client, cc, today, log=print, full=False):
    """Fetch one country's sources and replace their rows. Returns
    {source: (groups, interests)}. A fetch error propagates: nothing of this
    country is replaced, last run's rows stand."""
    ensure(conn)
    got = FETCHERS[cc](conn, client, today, log=log, full=full)
    done = {}
    for source, row in got.items():
        groups, interests, full_, note = row[:4]
        contacts = row[4] if len(row) > 4 else None
        done[source] = replace(conn, cc, source, today, groups, interests, full=full_, note=note,
                               contacts=contacts)
    return done
