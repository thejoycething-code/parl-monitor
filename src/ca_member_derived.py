"""Canadian member cards while the House of Commons refuses us: what the
store already holds, and what the Senate publishes on its own host.

    from src import ca_member_derived as cd
    cd.service_from_store(conn, today)            # ms_periods rows, precision 'derived'
    cd.senate_service(conn, client, today)        # ms_periods rows, the Senate's appointment dates
    cd.senate_committees(conn, client, today)     # mi_groups rows, the Senate's committee pages
    cd.senate_contacts(conn, client, today)       # mi_contacts rows, the Senate's contact list
    cd.committees_from_records(conn, raw_dir)     # mi_groups rows, DERIVED from stored evidence and minutes

    (src/member_service.fetch_ca and src/member_intel.fetch_ca call these;
    tools/member_service.py ca and tools/member_intel.py ca are the weekly steps.)

WHY (Christopher, 22 October 2026). The Canadian member cards (src/member_cards.py,
PR #356) lacked "serving since", committees, contact details and
associations, because every one of them came from the House of Commons'
own hosts (www.ourcommons.ca, www.noscommunes.ca, www.parl.ca and
lop.parl.ca), which refused our address from 21 to 27 October 2026
(src/http.py's breaker; Parlinfo answered a Cloudflare bot check before
that). Nothing here asks those hosts anything, and nothing here works round
the refusal. Two routes instead:

  1. DERIVED FROM THE STORE, and labelled as derived everywhere it is shown:
     * "in our records since": each member's first recorded division or
       speech in the store (ca_votes on ca_divisions' dates; ca_speeches,
       floor and committee, House and Senate). The store keeps only the
       divisions and speeches ON OUR GROUND, from March 2010, so this is
       when the member first appears in OUR records, never when they were
       first elected or appointed: the card says "in our records since",
       not "serving since" (src/member_service.py, precision 'derived').
     * committee seats seen at the latest meeting read: each House (and
       joint) committee's most recent meeting whose evidence XML is in the
       raw archive (tools/ca_committees.py archives every one it reads). The
       evidence prints no membership list, but it marks each speaker's
       Affiliation Type: 35/36 the Chair or Joint Chair, 40 a Vice-Chair, 47
       a member of the committee, 2 an MP taking part who is not marked a
       member (observed across the nine key committees' latest meetings, 22
       October 2026; not documented, and a substitute sitting that day is
       typed 47 too). Members typed 35, 36, 40 or 47 who SPOKE are recorded
       as present at that meeting, with its number and date. Members who
       did not speak are not in the evidence, so this undercounts a
       committee. And the Standing Joint Committee for the Scrutiny of
       Regulations' latest minutes in the archive (src/secondary_leg_sources/
       ca.py reads them for the regulations' steps): "Representing the House
       of Commons: ..." is the minutes' own list of the members present.
       Rows go to mi_groups as source 'ca-committees-derived', role
       "Present at meeting N (date)", group_type saying derived.

  2. OFFICIAL COPIES ON A HOST THAT ANSWERS: the Senate of Canada's own site
     (sencanada.ca, robots.txt empty, asked through src/robots_guard on every
     run), whose pages are the Senate's record of its own members:
     * the senators list (SenatorsAjax/GetSenators?displayFor=senatorslist):
       each sitting senator's "Date of nomination", read as a day-precision
       period in the Senate (source 'ca-senate-list'): a senator sits from
       appointment until retirement, so this IS "serving since". The list's
       "Date of retirement" is the senator's 75th birthday, so it is never
       read: it would store a date of birth;
     * the contact list (displayFor=senatorscontactinformation): each
       senator's office telephone, fax and e-mail, as the Senate publishes
       them for the member's public role, into mi_contacts (source
       'ca-senate-contacts'). The staff column is never read;
     * every committee's membership (CommitteesAjax/GetCommitteeMembership,
       its CommitteeId and SessionId read from the committee's own page):
       Chair, Deputy Chair and members, current session (source
       'ca-senate-committees'). The ex officio members and the "membership
       changes" log on the same partial are left out. The four joint
       committees (AMAD, BCAN, BILI, REGS) are not asked: their sencanada.ca
       pages answer 302 to www.parl.ca, which refuses us (JOINT, below).
     About 55 requests a run, one a second.

MATCHING (never guessed): a senator is keyed 'senator-<sencanada id>' (the
store's key). The Senate's pages link each senator by slug
(/en/senators/adler-charles/); a slug is resolved by the senators list's
printed name equal, character for character, to exactly one ca_senators
name ('Adler, Charles S.'), else by the senatorId the senator's own page
carries (one request). An MP in the evidence is matched by the riding the
label prints, equal (accents and dashes folded) to exactly one SITTING
member's constituency, and the label's surname must be in that member's
name; in the REGS minutes (names only) by the full name equal to exactly
one sitting member's. Anything else is left out and counted.

WHAT WAS LOOKED FOR AND NOT USED (22 October 2026, recorded so nobody
searches again):
  * open.canada.ca (CKAN, Open Government Licence - Canada): no House of
    Commons dataset of members, roles, committees, affiliations or contact
    details. Parliament is not a Government of Canada institution: what the
    portal holds about the House is departments' briefing binders for their
    appearances before committees, the Federal Electoral Districts
    boundaries, and Elections Canada's official voting results for the
    42nd, 43rd and 44th general elections.
  * Elections Canada results (elections.ca and the portal copies, OGL): each
    riding's candidates and the elected one, but no member id, so an MP's
    first election could be joined only by name: not used (never guessed).
  * MPs' contact details: published only on www.ourcommons.ca (refused).
    No other official host lists them. A gap until the House answers.
  * Parliamentary associations and interparliamentary groups: published
    only at www.parl.ca/diplomacy (refused); nothing of them was stored
    before the refusal (no association page reached the raw archive), and
    the Senate's senator pages list committees only. A gap.
  * Parlinfo (lop.parl.ca): a Cloudflare bot check before the refusal. A gap.
    Still a bot check on 22 October 2026 (tools/ca_parlinfo.py asks one
    profile a week and records the gap; each MP's ParlInfo id is kept from
    Wikidata for the day it answers).

Nothing here posts or DMs. Pure parsers, tested in
tests/test_ca_member_derived.py.
"""

from __future__ import annotations

import glob
import gzip
import html as htmlmod
import os
import re
import sqlite3
import unicodedata
import xml.etree.ElementTree as ET

FEED = "member-intel"
SENATE = "https://sencanada.ca"
SENATE_LIST = SENATE + "/umbraco/surface/SenatorsAjax/GetSenators?displayFor=senatorslist"
SENATE_CONTACTS = (SENATE + "/umbraco/surface/SenatorsAjax/GetSenators?"
                   "displayFor=senatorscontactinformation")
SENATE_COMMITTEES = SENATE + "/umbraco/surface/CommitteesAjax/GetCommitteeListPartialView?parlsession="
SENATE_COMMITTEE = SENATE + "/en/committees/{0}/"
SENATE_MEMBERSHIP = (SENATE + "/umbraco/surface/CommitteesAjax/GetCommitteeMembership?"
                     "CommitteeId={0}&SessionId={1}")
SENATOR_PAGE = SENATE + "/en/senators/{0}/"

# The joint committees' pages on sencanada.ca answer 302 to www.parl.ca
# (/en/committees/amad/ -> www.parl.ca/Committees/en/AMAD, 22 October 2026),
# which refuses us: never asked. Their House side is derived below; their
# senators' seats are not read while parl.ca refuses us.
JOINT = ("AMAD", "BCAN", "BILI", "REGS")

# Source names (ms_runs / mi_runs).
RECORDS = "ca-store-records"            # member_service, precision 'derived'
SENATE_SERVICE = "ca-senate-list"       # member_service, day precision
SENATE_GROUPS = "ca-senate-committees"  # member_intel, official
SENATE_CONTACT = "ca-senate-contacts"   # member_intel, mi_contacts
DERIVED_GROUPS = "ca-committees-derived"  # member_intel, derived

# The evidence's Affiliation Types that mark a member of the committee
# (tools/ca_committees.py names 28 witness, 35/36 chair, 26/27 officers).
MEMBER_TYPES = {"35": "Chair", "36": "Joint Chair", "40": "Vice-Chair", "47": "Member"}
ROLE_RANK = {"Joint Chair": 3, "Chair": 3, "Vice-Chair": 2, "Member": 1}
SESSION = (45, 1)

RECORDS_COVERS = ("DERIVED from the store's own records, not the parliament's record of anyone's "
                  "service: the first division (positions kept for the divisions on our ground) "
                  "or speech (Hansard, Senate Debates, House, joint and Senate committees, on our "
                  "ground) recorded for the member, from March 2010; the House of Commons' own "
                  "member roles are not read while it refuses us")
SENATE_COVERS = ("the Senate of Canada's list of sitting senators (sencanada.ca): each senator's "
                 "date of nomination; a senator sits from then until retirement")


def fold(text):
    """Accents, case, dashes and punctuation folded: 'Mississauga—Erin Mills'
    and 'mississauga erin mills' are the same riding."""
    t = unicodedata.normalize("NFKD", htmlmod.unescape(str(text or "")))
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    return " ".join(re.findall(r"[a-z0-9]+", t))


def plain(markup):
    t = re.sub(r"(?s)<script.*?</script>|<style.*?</style>", " ", markup or "")
    return " ".join(htmlmod.unescape(re.sub(r"<[^>]+>", " ", t)).split())


# --- 1. in our records since (derived) ------------------------------------------------------

def first_records(conn):
    """{person_id: (first ISO date, last ISO date, chamber)} over the store's
    divisions (positions) and speeches. Chamber is the chamber of the first
    record: 'House of Commons' or 'Senate'."""
    got = {}

    def take(pid, day, chamber):
        if not pid or not day:
            return
        day = str(day)[:10]
        old = got.get(pid)
        if old is None:
            got[pid] = [day, day, chamber]
            return
        if day < old[0]:
            old[0], old[2] = day, chamber
        if day > old[1]:
            old[1] = day
    q = ("SELECT v.person_id, MIN(d.date), MAX(d.date), d.chamber FROM ca_votes v "
         "JOIN ca_divisions d USING (division_key) GROUP BY v.person_id, d.chamber")
    for pid, a, b, ch in conn.execute(q):
        take(pid, a, _chamber(ch, pid))
        take(pid, b, _chamber(ch, pid))
    q = ("SELECT person_id, MIN(date), MAX(date) FROM ca_speeches WHERE person_id IS NOT NULL "
         "AND person_id <> '' GROUP BY person_id")
    for pid, a, b in conn.execute(q):
        take(pid, a, _chamber(None, pid))
        take(pid, b, _chamber(None, pid))
    return {k: tuple(v) for k, v in got.items()}


def _chamber(chamber, pid):
    if str(pid).startswith("senator-") or chamber == "senate":
        return "Senate"
    return "House of Commons"


def service_from_store(conn, today, log=print):
    """(periods, spells, meta) for member_service: one 'derived' period per
    member with a record, start the first record, end the last."""
    from src import member_service as ms
    names = {}
    for sql in ("SELECT person_id, name FROM ca_members", "SELECT person_id, name FROM ca_senators"):
        try:
            names.update({str(k): n for k, n in conn.execute(sql)})
        except sqlite3.Error:
            pass
    periods = []
    for pid, (first, last, chamber) in sorted(first_records(conn).items()):
        periods.append(ms.period(pid, pid, names.get(pid), chamber, None, first, last, "derived"))
    log("  ca: {0} member(s) with a first record in the store".format(len(periods)))
    return periods, [], {"covers": RECORDS_COVERS, "covers_from": "2010-03-04",
                         "note": "derived from the store, no fetch"}


# --- 2. the Senate's own pages ------------------------------------------------------------

ROW = re.compile(r"(?s)<tr>(.*?)</tr>")
CELL = re.compile(r"(?s)<td[^>]*>(.*?)</td>")
SLUG = re.compile(r'href="/en/senators/([a-z0-9-]+)/?"')


def parse_senators_list(markup):
    """[{slug, name, affiliation, province, appointed}] from the senators list.
    The retirement column (the 75th birthday) is never read."""
    out = []
    for row in ROW.findall(markup or ""):
        cells = CELL.findall(row)
        hit = SLUG.search(cells[0]) if cells else None
        if not hit or len(cells) < 4:
            continue
        day = re.search(r"\d{4}-\d{2}-\d{2}", cells[3])
        out.append({"slug": hit.group(1), "name": plain(cells[0]), "affiliation": plain(cells[1]),
                    "province": plain(cells[2]), "appointed": day.group(0) if day else None})
    return out


def parse_senator_contacts(markup):
    """[{slug, name, phone, fax, email}] from the contact list. The staff
    column (the senators' employees) is never read."""
    out = []
    for row in ROW.findall(markup or ""):
        cells = CELL.findall(row)
        hit = SLUG.search(cells[0]) if cells else None
        if not hit or len(cells) < 5:
            continue
        mail = re.search(r'mailto:([^"\s]+@[^"\s]+)"', cells[4])
        out.append({"slug": hit.group(1), "name": plain(cells[0]),
                    "phone": plain(cells[2]) or None, "fax": plain(cells[3]) or None,
                    "email": htmlmod.unescape(mail.group(1)) if mail else (plain(cells[4]) or None)})
    return out


def parse_committee_list(markup):
    """[(acronym, name)] from the Senate's committee menu, once each."""
    out = []
    for block in re.findall(r'(?s)<a [^>]*href="/en/committees/([a-z]{4})/[0-9-]*"[^>]*>(.*?)</a>',
                            markup or ""):
        acr, inner = block
        names = re.findall(r'(?s)class="sc-committee-list-item-name[^"]*"[^>]*>(.*?)</span>', inner)
        name = plain(names[0]) if names else acr.upper()
        if acr.upper() not in [a for a, _ in out]:
            out.append((acr.upper(), name))
    return out


def committee_ids(page):
    """(CommitteeId, SessionId) from a committee's own page, or None."""
    m = re.search(r"CommitteeId&quot;:(\d+),&quot;SessionId&quot;:(\d+)", page or "")
    return (m.group(1), m.group(2)) if m else None


def committee_title(page):
    """'Standing Senate Committee on Foreign Affairs and International Trade'."""
    m = re.search(r"<title>\s*([^<(]+?)\s*(?:\(|</title>)", page or "")
    return htmlmod.unescape(m.group(1)).strip() if m else None


def parse_membership(markup):
    """[(slug, printed name, role)] of a committee's current members: the
    cards before the ex officio note and the membership-changes log."""
    page = markup or ""
    cut = min([i for i in (page.find("The following are ex officio"),
                           page.find("Committee membership changes")) if i >= 0] or [len(page)])
    page = page[:cut]
    out, seen = [], set()
    for block in re.split(r'(?=<h3 class="h5">)', page)[1:]:
        role = plain(re.match(r'<h3 class="h5">(.*?)</h3>', block, re.S).group(1))
        for slug, name in re.findall(r'<a href="/en/senators/([a-z0-9-]+)/?">\s*([^<]+?)\s*</a>',
                                     block):
            if slug not in seen:
                seen.add(slug)
                out.append((slug, htmlmod.unescape(name), role))
    return out


def senator_id_in(page):
    m = re.search(r"senatorId&quot;:(\d+)", page or "") or re.search(r"senatorId=(\d+)", page or "")
    return m.group(1) if m else None


class SenateKeys:
    """Slug -> 'senator-<id>': the list's printed name equal to exactly one
    ca_senators name, else the senator's own page's senatorId."""

    def __init__(self, conn, listed, client=None, log=print):
        by_name = {}
        try:
            for pid, name in conn.execute("SELECT person_id, name FROM ca_senators"):
                by_name.setdefault((name or "").strip(), set()).add(str(pid))
        except sqlite3.Error:
            pass
        self.keys, self.client, self.log = {}, client, log
        self.by_page = 0
        for s in listed:
            hits = by_name.get(s["name"].strip()) or set()
            if len(hits) == 1:
                self.keys[s["slug"]] = next(iter(hits))

    def key(self, slug):
        if slug in self.keys:
            return self.keys[slug]
        if self.client is None:
            return None
        from src.http import FetchError
        try:
            page = self.client.get_text(SENATOR_PAGE.format(slug), FEED, "ca-senator-" + slug,
                                        archive=False)
        except FetchError as exc:
            self.log("  [gap] ca: senator page {0}: {1}".format(slug, str(exc)[:120]))
            self.keys[slug] = None
            return None
        sid = senator_id_in(page)
        self.by_page += 1
        self.keys[slug] = "senator-" + sid if sid else None
        return self.keys[slug]


def _guarded(client):
    from src.robots_guard import GuardedClient, guard
    return client if isinstance(client, GuardedClient) else guard(client, FEED)


def _senators(client):
    return parse_senators_list(client.get_text(SENATE_LIST, FEED, "ca-senate-senators-list",
                                               archive=False))


def senate_service(conn, client, today, log=print):
    """(periods, spells, meta) for member_service: each sitting senator's
    nomination date as a day-precision Senate period, still open."""
    from src import member_service as ms
    g = _guarded(client)
    listed = _senators(g)
    if not listed:
        raise ValueError("the Senate's senators list lists nobody")
    keys = SenateKeys(conn, listed, g, log)
    periods, missing = [], 0
    for s in listed:
        key = keys.key(s["slug"])
        if not key or not s["appointed"]:
            missing += 1
            continue
        periods.append(ms.period(key, s["slug"], s["name"], "Senate", None, s["appointed"], None,
                                 "day", s["affiliation"], None, s["province"]))
    log("  ca: {0} senator(s) on the Senate's list, {1} with a key and a nomination date "
        "({2} key(s) from the senator's own page)".format(len(listed), len(periods), keys.by_page))
    return periods, [], {"covers": SENATE_COVERS, "covers_from": None,
                         "note": "{0} of {1} senators keyed".format(len(periods), len(listed))}


def senate_contacts(conn, client, today, log=print, listed=None, keys=None):
    """mi_contacts rows (dicts) for every senator on the contact list."""
    g = _guarded(client)
    listed = listed if listed is not None else _senators(g)
    keys = keys or SenateKeys(conn, listed, g, log)
    rows = []
    for c in parse_senator_contacts(g.get_text(SENATE_CONTACTS, FEED, "ca-senate-contacts",
                                               archive=False)):
        key = keys.key(c["slug"])
        if not key:
            continue
        rows.append({"member_key": key, "member_ref": c["slug"], "name": c["name"],
                     "email": c["email"], "phone": c["phone"], "fax": c["fax"],
                     "web": SENATOR_PAGE.format(c["slug"])})
    log("  ca: {0} senator contact row(s)".format(len(rows)))
    return rows


def senate_committees(conn, client, today, log=print, listed=None, keys=None):
    """mi_groups rows (dicts) for every Senate (and joint) committee's current
    senators, from the Senate's own committee pages."""
    from src import member_intel as mi
    from src.http import FetchError
    g = _guarded(client)
    listed = listed if listed is not None else _senators(g)
    keys = keys or SenateKeys(conn, listed, g, log)
    committees = parse_committee_list(g.get_text(SENATE_COMMITTEES, FEED, "ca-senate-committee-list",
                                                 archive=False))
    if not committees:
        raise ValueError("the Senate's committee list lists no committee")
    rows, gaps, unkeyed = [], [], 0
    for acr, short in committees:
        if acr in JOINT:
            continue
        try:
            page = g.get_text(SENATE_COMMITTEE.format(acr.lower()), FEED,
                              "ca-senate-committee-" + acr.lower(), archive=False)
            ids = committee_ids(page)
            if not ids:
                gaps.append(acr)
                continue
            members = parse_membership(g.get_text(SENATE_MEMBERSHIP.format(*ids), FEED,
                                                  "ca-senate-membership-" + acr.lower(),
                                                  archive=False))
        except FetchError as exc:
            gaps.append(acr)
            log("  [gap] ca: Senate committee {0}: {1}".format(acr, str(exc)[:120]))
            continue
        title = committee_title(page) or short
        joint = "joint" in title.lower()
        for slug, printed, role in members:
            key = keys.key(slug)
            if not key:
                unkeyed += 1
                continue
            rows.append(mi.group(member_key=key, member_ref=slug, name=printed, kind="committee",
                                 group_type="Joint committee" if joint else "Senate committee",
                                 group_key=acr, group_name=title, role=role))
    log("  ca: {0} Senate committee seat(s) on {1} committee page(s); {2} not keyed{3}".format(
        len(rows), len([a for a, _ in committees if a not in JOINT]) - len(gaps), unkeyed,
        "; no members read for " + ", ".join(gaps) if gaps else ""))
    return rows


def senate_intel(conn, client, today, log=print):
    """{source: (groups, interests, full, note, contacts)} for member_intel:
    the Senate's committee seats and contact details, one list read for both."""
    g = _guarded(client)
    listed = _senators(g)
    if not listed:
        raise ValueError("the Senate's senators list lists nobody")
    keys = SenateKeys(conn, listed, g, log)
    from src.http import FetchError
    out = {}
    try:
        contacts = senate_contacts(conn, g, today, log, listed, keys)
        out[SENATE_CONTACT] = ([], [], True, "{0} senator(s)' office contact details from the "
                               "Senate's contact list (sencanada.ca)".format(len(contacts)), contacts)
    except FetchError as exc:
        log("  [gap] member-intel {0}: {1}; last run's rows kept".format(SENATE_CONTACT,
                                                                          str(exc)[:160]))
    out[SENATE_GROUPS] = (senate_committees(conn, g, today, log, listed, keys), [], True,
                          "the Senate's committee pages (sencanada.ca)")
    return out


# --- 1b. committee seats derived from stored evidence and minutes --------------------------

LABEL = re.compile(r"^(?:The (?:Joint )?(?:Vice-)?Chair\s*\()?(?:(?:Hon\.|Mr\.|Mrs\.|Ms\.|Dr\.)\s+)?"
                   r"(?P<name>[^()]+?)\s*\((?P<inner>[^()]+)\)\)?\s*$")


def parse_label(label):
    """(name, riding, party) from an evidence label: 'Arpan Khanna (Oxford,
    CPC)', 'The Chair (Iqra Khalid (Mississauga—Erin Mills, Lib.))'. A label
    without a riding (a later, short one) gives (name, None, None)."""
    lab = " ".join((label or "").replace(":", " ").split())
    m = LABEL.match(lab)
    if not m:
        return None, None, None
    inner = m.group("inner")
    head, _, tail = inner.rpartition(",")
    if not head:
        return m.group("name").strip(), None, None
    return m.group("name").strip(), head.strip(), tail.strip()


def evidence_members(xml_text):
    """(committee name, [(name, riding, role)]) of the members the evidence
    marks (Affiliation Type 35, 36, 40, 47) with a riding in their label."""
    root = ET.fromstring(xml_text.lstrip("﻿").encode("utf-8"))
    title = None
    for item in root.iter("ExtractedItem"):
        if item.get("Name") == "InstitutionDebate":
            title = " ".join("".join(item.itertext()).split())
    out = {}
    for aff in root.iter("Affiliation"):
        role = MEMBER_TYPES.get(aff.get("Type") or "")
        if not role:
            continue
        name, riding, _party = parse_label("".join(aff.itertext()))
        if not riding or riding.lower().startswith("senator"):
            continue
        k = (fold(name), fold(riding))
        if k not in out or ROLE_RANK[role] > ROLE_RANK[out[k][2]]:
            out[k] = (name, riding, role)
    return title, list(out.values())


PRESENT = re.compile(r"Representing the House of Commons(?: by videoconference)?:\s*(.+?)\s*\(\d+\)")
PRESIDING = re.compile(r"the joint chairs?,\s*(.+?),\s*presiding", re.I)


def minutes_members(markup):
    """[(name, role)] of the House members the REGS minutes list as present
    ('Representing the House of Commons: A, B and C (3)'), joint chair first
    where the minutes name who presided."""
    text = plain(markup)
    chairs = set()
    m = PRESIDING.search(text)
    if m:
        for n in re.split(r",\s*|\s+and\s+", m.group(1)):
            chairs.add(fold(re.sub(r"^(?:the\s+)?(?:Right\s+)?Honourable\s+", "", n.strip(),
                                   flags=re.I)))
    out = []
    for block in PRESENT.findall(text):
        for n in re.split(r",\s*|\s+and\s+", block):
            n = re.sub(r"^(?:the\s+)?(?:Right\s+)?Honourable\s+", "", n.strip(), flags=re.I)
            if n and fold(n) not in [fold(x) for x, _ in out]:
                out.append((n, "Joint Chair" if fold(n) in chairs else "Member"))
    return out


class Sitting:
    """Sitting MPs by riding and by full name: exactly one, or nothing."""

    def __init__(self, conn):
        self.by_riding, self.by_name, self.names = {}, {}, {}
        for pid, name, riding in conn.execute(
                "SELECT person_id, name, constituency FROM ca_members WHERE sitting = 1"):
            self.names[str(pid)] = name
            if riding:
                self.by_riding.setdefault(fold(riding), set()).add(str(pid))
            if name:
                self.by_name.setdefault(fold(name), set()).add(str(pid))

    def by_label(self, name, riding):
        hits = self.by_riding.get(fold(riding)) or set()
        if len(hits) != 1:
            return None
        pid = next(iter(hits))
        surname = (fold(name).split() or [""])[-1]
        return pid if surname and surname in fold(self.names.get(pid)).split() else None

    def by_full_name(self, name):
        hits = self.by_name.get(fold(name)) or set()
        return next(iter(hits)) if len(hits) == 1 else None


def _raw(raw_dir, slug):
    """The newest archived copy of a raw slug ('ca-committees_xml-45-1-just-38'), or None."""
    got = sorted(glob.glob(os.path.join(raw_dir, "*", slug + ".json.gz")))
    if not got:
        return None
    with gzip.open(got[-1], "rb") as fh:
        return fh.read().decode("utf-8-sig", "replace")


def long_date(iso_):
    from src import member_service as ms
    return ms.long_date(iso_)


def committees_from_records(conn, raw_dir, session=SESSION, log=print):
    """mi_groups rows (dicts), DERIVED: the members present at each House and
    joint committee's latest meeting whose evidence is in the raw archive,
    and at the latest REGS meeting whose minutes are."""
    from src import member_intel as mi
    sitting = Sitting(conn)
    rows, missing, unmatched = [], [], 0
    p, s = session
    latest = conn.execute(
        "SELECT committee, number, date FROM ca_committee_meetings WHERE parliament=? AND session=? "
        "AND status='read' AND COALESCE(chamber, 'commons') <> 'senate' ORDER BY committee, "
        "number DESC", (p, s)).fetchall()
    done = set()
    for acr, number, day in latest:
        if acr in done:
            continue
        text = _raw(raw_dir, "ca-committees_xml-{0}-{1}-{2}-{3}".format(p, s, acr.lower(), number))
        if text is None:
            continue
        done.add(acr)
        try:
            title, members = evidence_members(text)
        except ET.ParseError:
            missing.append(acr)
            continue
        for name, riding, role in members:
            pid = sitting.by_label(name, riding)
            if not pid:
                unmatched += 1
                continue
            rows.append(mi.group(
                member_key=pid, member_ref=pid, name=name, kind="committee",
                group_type="House committee (derived: present at its latest meeting read)",
                group_key=acr, group_name=title or acr,
                role="{0}, present at meeting {1} ({2}); derived from the evidence".format(
                    role, number, long_date(day))))
    missing += sorted({a for a, _n, _d in latest} - done - set(missing))
    regs = _regs(conn, raw_dir, session, sitting)
    rows += regs[0]
    unmatched += regs[1]
    log("  ca: {0} derived committee seat(s) from {1} committee(s)' latest evidence{2}; {3} "
        "speaker(s) not matched{4}".format(
            len(rows), len(done), " and the REGS minutes" if regs[0] else "", unmatched,
            "; no archived evidence for " + ", ".join(missing) if missing else ""))
    return rows


def _regs(conn, raw_dir, session, sitting):
    from src import member_intel as mi
    from src.secondary_leg_sources import ca as sl
    p, s = session
    meetings = sl.parse_regs_meetings(_raw(raw_dir, "ca-secleg-regs_regs-meetings-{0}-{1}".format(p, s))
                                      or "")
    for number, day in sorted(meetings, reverse=True):
        text = _raw(raw_dir, "ca-secleg-regs_regs-minutes-{0}".format(number))
        if text is None:
            continue
        rows, unmatched = [], 0
        for name, role in minutes_members(text):
            pid = sitting.by_full_name(name)
            if not pid:
                unmatched += 1
                continue
            rows.append(mi.group(
                member_key=pid, member_ref=pid, name=name, kind="committee",
                group_type="Joint committee (derived: present at its latest meeting read)",
                group_key="REGS", group_name="Standing Joint Committee for the Scrutiny of Regulations",
                role="{0}, present at meeting {1} ({2}); derived from the minutes".format(
                    role, number, long_date(day))))
        return rows, unmatched
    return [], 0
