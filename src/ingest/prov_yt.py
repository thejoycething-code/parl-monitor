"""Yukon Legislative Assembly: roster and recorded divisions.

Driven by tools/prov_collect.py --prov yt (9 November 2026). Scope:
docs/canada-provinces-scope.md (Yukon).

REACH. yukonassembly.ca sat behind a Cloudflare challenge for every address
we tried, GitHub's runners included, and a challenge is never worked around.
The Assembly's staff allowlisted the Mac Mini's address (31.51.160.193,
tested 30 October 2026), so this collector runs from the Mini only. On
GitHub's backup it meets the challenge and says so as a gap; nothing is
stored from a challenge page (prov_fetch refuses HTML that is not the page
asked for). robots.txt (read at run time) disallows only Drupal's admin
paths.

  * ROSTER. /mlas lists the sitting Members: the member page slug (the
    member_key: '/member/brad-cathers'), the name as printed ('Hon. Brad
    Cathers'), the electoral district and the party. The listing is the
    current Legislature only, so its party is stored UNDATED
    (party_dated=0) and never written on a vote as a dated fact (the
    party at the vote comes from the day's Hansard, which lists the Members
    by party: prov_yt_hansard.store_party_list, 14 December 2026); the
    Speaker (Yvonne Clarke) is listed like any Member and does not vote.
  * PAST MEMBERS (10 November 2026). /members/past-members has a tab per
    past Legislature (35th back to the 32nd) listing every caucus AT
    DISSOLUTION: "Hon. Ranj Pillai - Premier / Member for Porter Creek
    South / Liberal Party". Stored as that Legislature's terms (source
    'past-members'), so an earlier session's divisions and Hansard resolve.
    Most former Members have no page; their key is the site's slug of the
    name. A Member who left before dissolution is not listed, and a vote or
    speech of theirs stays unresolved (the tally check says so).
  * RECORDS. The Journals page (/house-business/journals) lists, per
    Legislature and session, one PDF per SITTING PERIOD: the compiled
    Journals once a sitting has ended ('2026 Spring Sitting Journals'), the
    running Votes and Proceedings while it is under way ('vps-2026-fall-
    sitting.pdf', updated in place). Each row prints its date range, so only
    the records a window touches are fetched. File names are taken from the
    page, never constructed.
  * DAYS. Inside a record each sitting day is one Votes and Proceedings
    numbered "No. 38", and every page carries the running header "2026 Fall
    Sitting - 11 - No. 39 - October 6, 2026". A division is dated by the
    header of the page it is printed on. Each day is stored as its own
    sitting ('<record url>#No.38'), so a running V&P read again next week
    adds its new days and leaves the days already read alone.
  * DIVISIONS. "... the question being put, it was agreed to on the
    following recorded division:" then YEA, three columns of SURNAMES and
    the printed total (on a line of its own, or at the start or end of a
    name line), then NAY the same way. The printed totals are the tally
    check. Surnames resolve against the roster (prov_names: unique or
    nothing).

  * BILLS (10 November 2026). /house-business/progress-bills is one page
    with a tab per Legislature and session, from the 36th back to the 31st
    (2002), each holding a Progress of Bills table per sitting, newest
    first, "as of" the end of that sitting: No., title (linking the bill's
    PDF as introduced), a mark, the sponsor's surname, then the dates of
    First Reading, Second Reading, Reported by Committee, Third Reading and
    Assent. A bill's newest row is its status. There is no bill page: the
    PDF is the text, read for the bills a window touches (or watched).
"""

from __future__ import annotations

import datetime
import html as _html
import re
from urllib.parse import urljoin

from src import prov_classify as pc, prov_names as pn, prov_store as ps
from src.prov_fetch import Unreadable, pdf_text

PROV = "yt"
CURRENT_SESSION = "36-1"
BASE = "https://yukonassembly.ca"
ROSTER = BASE + "/mlas"
PAST_MEMBERS = BASE + "/members/past-members"
JOURNALS = BASE + "/house-business/journals"
BILLS = BASE + "/house-business/progress-bills"

ORDINALS = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6,
            "seventh": 7, "eighth": 8, "ninth": 9, "tenth": 10}
MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august",
          "september", "october", "november", "december")


def parse_session(code):
    m = re.match(r"^(\d{1,2})-(\d)$", (code or "").strip())
    if not m:
        raise ValueError("Yukon session must look like 36-1, not {0!r}".format(code))
    return int(m.group(1)), int(m.group(2))


def long_date(text):
    """'October 6, 2026' -> '2026-10-06'; None when it is not a date."""
    m = re.match(r"^\s*([A-Za-z]+)\.?\s+(\d{1,2}),\s*(\d{4})\s*$", text or "")
    if not m or m.group(1).lower() not in MONTHS:
        return None
    try:
        return datetime.date(int(m.group(3)), MONTHS.index(m.group(1).lower()) + 1,
                             int(m.group(2))).isoformat()
    except ValueError:
        return None


# -- roster -----------------------------------------------------------------

_ROSTER_ROW = re.compile(
    r'<div class="views-row">\s*<a href="(/member/[^"]+?)\s*">\s*(?:<img src="([^"]*)">)?\s*'
    r'<h3>\s*(.*?)\s*</h3>\s*<h5>(.*?)</h5>\s*<p><strong>(.*?)</strong></p>\s*<p>(.*?)</p>', re.S)
_PARTICLES = {"van", "von", "de", "del", "der", "la", "le", "st.", "mac"}


def _split_name(bare):
    """(given, surname): 'Geraldine Van Bibber' -> ('Geraldine', 'Van Bibber')."""
    parts = bare.split()
    if len(parts) >= 3 and parts[-2].lower() in _PARTICLES:
        return " ".join(parts[:-2]) or None, " ".join(parts[-2:])
    return " ".join(parts[:-1]) or None, (parts[-1] if parts else None)


_HONORIFIC = re.compile(r"^(?:Hon\.|Honourable|Mr\.|Ms\.|Mrs\.|Dr\.)\s+", re.I)


def _plain(fragment):
    return re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", fragment or ""))).strip()


def parse_roster(html):
    """[{key, name, surname, given, riding, party, photo, href}] from /mlas."""
    out = []
    for href, photo, name, _role, riding, party in _ROSTER_ROW.findall(html or ""):
        printed = _plain(name)
        bare = _HONORIFIC.sub("", printed)
        given, surname = _split_name(bare)
        out.append({"key": href.rsplit("/", 1)[-1].strip(), "name": bare,
                    "surname": surname, "given": given,
                    "riding": _plain(riding) or None, "party": _plain(party) or None,
                    "photo": photo or None, "href": urljoin(BASE, href.strip())})
    return out


def fetch_roster(ctx, legislature):
    html = ctx.text(ROSTER, "roster")
    if not html:
        return 0
    rows = parse_roster(html)
    if not rows:
        ctx.gap("yt roster: no members parsed from {0}".format(ROSTER))
        return 0
    if ctx.dry_run:
        return len(rows)
    current = legislature == parse_session(CURRENT_SESSION)[0]
    if current:
        ctx.conn.execute("UPDATE prov_members SET sitting=0 WHERE prov=?", (PROV,))
    for r in rows:
        ps.upsert_member(ctx.conn, PROV, r["key"], name=r["name"], surname=r["surname"],
                         given=r["given"], riding=r["riding"], party=r["party"],
                         sitting=1 if current else None, page_url=r["href"])
        ps.replace_terms(ctx.conn, PROV, r["key"], [{
            "legislature": legislature, "party": r["party"], "riding": r["riding"],
            "start": None, "end": None, "party_dated": 0}], "roster", legislature=legislature)
    ctx.conn.commit()
    ctx.log("  yt roster: {0} member(s)".format(len(rows)))
    return len(rows)


_PAST_TAB = re.compile(r'<div\s+class="tabs--content__item[^"]*"\s*>')
_PAST_LEG = re.compile(r"dissolution of the\s+(\d+)\s*(?:<sup>)?\s*(?:st|nd|rd|th)", re.I)
_PAST_ENTRY = re.compile(r"<p>(.*?)</p>", re.S)
_PAST_SLUG = re.compile(r'href="(?:https?:)?//yukonassembly\.ca/member/([a-z0-9\-]+)"')


def _bare(fragment):
    """Text with tags dropped, not spaced: 'Harpe<a>r' is 'Harper'."""
    return re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", "", fragment or ""))
                  .replace("\xa0", " ")).strip()


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def parse_past_members(html):
    """[{legislature, key, name, surname, given, riding, party, href}] from
    /members/past-members: one tab per past Legislature (32nd on), each
    listing its caucuses AT DISSOLUTION, "Name - role<br>Member for X<br>
    Party". A Member who left before dissolution is not listed. Former
    Members have no page of their own, so the key is the site's slug of
    their name, which is what a page has where one exists (currie-dixon)."""
    out = []
    starts = [m.start() for m in _PAST_TAB.finditer(html or "")]
    for i, s in enumerate(starts):
        chunk = html[s: starts[i + 1] if i + 1 < len(starts) else len(html)]
        leg = _PAST_LEG.search(chunk)
        if not leg:
            continue
        for entry in _PAST_ENTRY.findall(chunk):
            lines = [_bare(x) for x in re.split(r"<br\s*/?>", entry)]
            if len(lines) < 3 or not lines[1].startswith("Member for"):
                continue
            name = _HONORIFIC.sub("", re.split(r"\s+-\s*|\*", lines[0])[0]).strip()
            if len(name.split()) < 2:
                continue
            given, surname = _split_name(name)
            linked = _PAST_SLUG.search(entry)
            key = linked.group(1) if linked else slug(name)
            out.append({"legislature": int(leg.group(1)), "key": key, "name": name,
                        "surname": surname, "given": given,
                        "riding": lines[1][len("Member for"):].strip() or None,
                        "party": lines[2] or None,
                        "href": BASE + "/member/" + key if linked else None})
    return out


def fetch_past_members(ctx, legislature=None):
    """Store past Legislatures' Members (all of them, or one) as terms, so
    that their divisions and Hansard resolve. A current Member keeps the
    name and riding the roster gave."""
    html = ctx.text(PAST_MEMBERS, "past-members")
    if not html:
        return 0
    every = parse_past_members(html)
    if not every:
        ctx.gap("yt past members: none parsed from {0}".format(PAST_MEMBERS))
        return 0
    rows = [r for r in every if legislature is None or r["legislature"] == legislature]
    if not rows:                   # a Legislature before the page's first (32nd)
        return 0
    if ctx.dry_run:
        return len(rows)
    known = {k for (k,) in ctx.conn.execute("SELECT member_key FROM prov_members WHERE prov=?", (PROV,))}
    for r in rows:
        if r["key"] in known:                      # the roster's name stands; the
            ps.upsert_member(ctx.conn, PROV, r["key"], surname=r["surname"],   # split is shared
                             given=r["given"])
        else:
            ps.upsert_member(ctx.conn, PROV, r["key"], name=r["name"], surname=r["surname"],
                             given=r["given"], riding=r["riding"], party=r["party"], sitting=0,
                             page_url=r["href"])
            known.add(r["key"])
        ps.replace_terms(ctx.conn, PROV, r["key"], [{
            "legislature": r["legislature"], "party": r["party"], "riding": r["riding"],
            "start": None, "end": None, "party_dated": 0}], "past-members",
            legislature=r["legislature"])
    ctx.conn.commit()
    ctx.log("  yt past members: {0} seat(s)".format(len(rows)))
    return len(rows)



def add_reviewed_members(conn, path=None):
    """`legislature_members:` (16 December 2026) -- the Members of a Legislature
    older than the past-members page (the 31st, 2002-2006), so that the bare
    surname its progress tables give a bill names someone. A Member the store
    already holds keeps every field; only the term is added."""
    known = {k for (k,) in conn.execute("SELECT member_key FROM prov_members WHERE prov=?", (PROV,))}
    n = 0
    for e in pn._reviewed(PROV, "legislature_members", ("legislature", "document", "verified_against",
                                                        "why", "members"), path):
        leg = int(e["legislature"])
        for m in e["members"]:
            key = m["member"]
            if key not in known:
                given, surname = _split_name(m["name"])
                ps.upsert_member(conn, PROV, key, name=m["name"], surname=surname, given=given,
                                 riding=m["riding"], party=m["party"], sitting=0)
                known.add(key)
            ps.replace_terms(conn, PROV, key, [{
                "legislature": leg, "party": m["party"], "riding": m["riding"],
                "start": str(m["start"]) if m.get("start") else None,
                "end": str(m["end"]) if m.get("end") else None, "party_dated": 0}],
                "members-reviewed", legislature=leg)
            n += 1
    return n


# A Legislature's first sitting: the Clerk reads the returns to the writs,
# "the Electoral District of Mount Lorne, Steve Cardiff;" (2006) or
# "“Mount Lorne-Southern Lakes, Kevin Barr;" (2011). The past-members page
# lists each Legislature AT DISSOLUTION, so a Member who died or resigned
# before it (Todd Hardy, 2010) or is missing there (Steve Cardiff) is found
# here (12 November 2026).
_ELECTED_HEAD = re.compile(r"REPORT ON MEMBERS ELECTED", re.I)
_ELECTED_ROW = re.compile(
    r"^[\s“\"]*(?:the\s+Electoral\s+District\s+of\s+)?"
    r"([A-Z][A-Za-z.'’ -]{2,40}?)\s*,\s*([A-Z][A-Za-z.'’ -]{2,40}?)\s*[;.]\s*$", re.M)


def parse_members_elected(text):
    """[(riding, name)] from a first sitting's Hansard, or []."""
    head = _ELECTED_HEAD.search(text or "")
    if not head:
        return []
    body = text[head.end():head.end() + 4000]
    out = []
    for m in _ELECTED_ROW.finditer(body):
        riding = re.sub(r"\s+", " ", m.group(1)).strip()
        name = re.sub(r"\s+", " ", m.group(2)).strip()
        if len(name.split()) < 2 or riding.lower().startswith(("signed", "sincerely")):
            continue
        out.append((riding, name))
    return out


def add_members_elected(ctx, legislature, rows):
    """Store each elected Member whose surname holds no term in `legislature`
    yet: never a second key for a Member the past-members page has (its
    Hanson, read here as Liz). Party is not in the returns, so it is left empty."""
    have = {(sn or "").lower() for (sn,) in ctx.conn.execute(
        "SELECT m.surname FROM prov_members m JOIN prov_member_terms t "
        "ON t.prov=m.prov AND t.member_key=m.member_key WHERE m.prov=? AND t.legislature=?",
        (PROV, legislature))}
    known = {k for (k,) in ctx.conn.execute("SELECT member_key FROM prov_members WHERE prov=?", (PROV,))}
    # A reviewed other surname of a Member with a term here is that Member:
    # the 34th's returns print "Jeanie Dendys", the past-members page "Jeanie
    # McLean". Without this a second key "jeanie-dendys" (12 November 2026)
    # made every "Dendys" in 180 divisions ambiguous.
    seated = {k for (k,) in ctx.conn.execute(
        "SELECT member_key FROM prov_member_terms WHERE prov=? AND legislature=?", (PROV, legislature))}
    also = {a["surname"].lower(): str(a["member"]) for a in pn.load_other_surnames(PROV)
            if str(a["member"]) in seated}
    added = 0
    for riding, name in rows:
        given, surname = _split_name(name)
        if surname.lower() in also:
            stale = slug(name)
            if stale != also[surname.lower()]:      # a key an earlier read made
                ps.replace_terms(ctx.conn, PROV, stale, [], "members-elected", legislature=legislature)
            continue
        if surname.lower() in have:
            continue
        key = slug(name)
        if key not in known:
            ps.upsert_member(ctx.conn, PROV, key, name=name, surname=surname, given=given,
                             riding=riding, party=None, sitting=0, page_url=None)
            known.add(key)
        ps.replace_terms(ctx.conn, PROV, key, [{
            "legislature": legislature, "party": None, "riding": riding,
            "start": None, "end": None, "party_dated": 0}], "members-elected",
            legislature=legislature)
        have.add(surname.lower())
        added += 1
    ctx.conn.commit()
    return added


def fetch_members_elected(ctx, legislature):
    """The returns read at the Legislature's first sitting, from Hansard."""
    from src.ingest import prov_yt_hansard as yh          # it imports this module
    days = yh.list_days(ctx, "{0}-1".format(legislature))
    if not days:
        return 0
    first = min(days, key=lambda d: d["date"])
    raw = ctx.bytes(first["url"], "hansard-yt-{0}".format(first["key"]), archive=True)
    if raw is None:
        return 0
    try:
        rows = parse_members_elected(pdf_text(raw))
    except Unreadable as exc:
        ctx.gap("yt {0}: {1}".format(first["url"], exc))
        return 0
    if not rows:
        ctx.gap("yt {0}: no members elected read from the first sitting".format(first["url"]))
        return 0
    if ctx.dry_run:
        return len(rows)
    added = add_members_elected(ctx, legislature, rows)
    ctx.log("  yt members elected ({0}th): {1} read, {2} added".format(legislature, len(rows), added))
    return added


# -- the Journals page ------------------------------------------------------

_TAB = re.compile(r'<div\s+class="tabs--content__item[^"]*"\s*>')
_TAB_LEG = re.compile(r"Journals of the\s+(\d+)\s*(?:<sup>)?(?:st|nd|rd|th)", re.I)
_SESSION_HEAD = re.compile(r"<h3>\s*([A-Za-z]+)\s+Session\b[^<]*</h3>", re.I)
_RECORD_ROW = re.compile(
    r"<tr>\s*<td>\s*([A-Za-z]+\s+\d{1,2},\s*\d{4})\s*-\s*([A-Za-z]+\s+\d{1,2},\s*\d{4})\s*</td>\s*"
    r'<td>\s*<a href="([^"]+\.pdf)"[^>]*>(.*?)</a>', re.S | re.I)


# The 25th Legislature (1982) is the first elected on party lines whose
# Journals the page lists; the territorial council before it is not read.
OLDEST_LEGISLATURE = 25
_OLD_FILE = re.compile(r'href="([^"]*/Journals-(\d+)-(\d+)-(\d{4}-\d{2}-\d{2})-(\d{4}-\d{2}-\d{2})\.pdf)"', re.I)


def list_records(html):
    """[{legislature, session, first, last, url, label}] from the Journals
    page: every sitting period's PDF under a Legislature tab and a session
    heading. Older tabs with another layout list nothing here."""
    out = []
    starts = [m.start() for m in _TAB.finditer(html or "")]
    for i, s in enumerate(starts):
        chunk = html[s: starts[i + 1] if i + 1 < len(starts) else len(html)]
        leg = _TAB_LEG.search(chunk)
        if not leg:
            continue
        heads = [(m.start(), ORDINALS.get(m.group(1).lower())) for m in _SESSION_HEAD.finditer(chunk)]
        for m in _RECORD_ROW.finditer(chunk):
            sess = None
            for pos, n in heads:
                if pos < m.start():
                    sess = n
            first, last = long_date(m.group(1)), long_date(m.group(2))
            if not (sess and first and last):
                continue
            out.append({"legislature": int(leg.group(1)), "session": sess, "first": first,
                        "last": last, "url": urljoin(BASE + "/", _html.unescape(m.group(3))),
                        "label": _plain(m.group(4))})
    # Before the 34th Legislature (10 November 2026: back to the 28th, 1992)
    # the tabs list each sitting period's Journals as a bare link whose file
    # name carries it all: Journals-33-1-2015-04-02-2015-05-28.pdf (and a
    # "-Motions" twin, the motions index, which records no division). The
    # same file-name reading also finds sitting periods of the 34th and 35th
    # that the table rows above miss (a row in another layout): 2019 Fall,
    # 2023 Spring, 2024 Fall and 2025 Spring.
    have = {r["url"] for r in out}
    for m in _OLD_FILE.finditer(html or ""):
        url = urljoin(BASE + "/", _html.unescape(m.group(1)))
        if url in have or int(m.group(2)) < OLDEST_LEGISLATURE:
            continue
        have.add(url)
        out.append({"legislature": int(m.group(2)), "session": int(m.group(3)), "first": m.group(4),
                    "last": m.group(5), "url": url,
                    "label": "Journals {0}-{1}, {2} to {3}".format(m.group(2), m.group(3), m.group(4), m.group(5))})
    return out


def list_sessions(ctx):
    html = ctx.text(JOURNALS, "journals")
    seen = {}
    for r in list_records(html or ""):
        code = "{0}-{1}".format(r["legislature"], r["session"])
        s = seen.setdefault(code, {"code": code, "first": r["first"], "last": r["last"]})
        s["first"], s["last"] = min(s["first"], r["first"]), max(s["last"], r["last"])
    return sorted(seen.values(), key=lambda s: s["first"])


# -- the Votes and Proceedings ----------------------------------------------

_DAY_HEADER = re.compile(r"No\.\s*(\d{1,3})\s*[–—-]\s*([A-Z][a-z]+\.?\s+\d{1,2},\s*\d{4})")
_OLD_DAY_NO = re.compile(r"^\s*No\.\s*(\d{1,3})\s*$")
_OLD_DAY_DATE = re.compile(r"(?m)^\s*(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),\s+"
                           r"([A-Z][a-z]+\.?\s+\d{1,2},\s*\d{4})\s*$")
_LIST_HEAD = re.compile(r"^\s*(YEA|NAY)S?\s*(\d{1,3})?\s*$")
# The total leads or trails a name line, or (pypdf 6.14, 2015) sits between
# two of its names: "Hanson White  Barr 6 Stick Tredger Silver".
_TOTAL_EDGE = re.compile(r"^\s*(\d{1,3})\s+|\s+(\d{1,3})\s*$|\s+(\d{1,3})\s+")
_RESULT = re.compile(r"\b(agreed to|negatived|defeated|carried)\b", re.I)
_STAGE = re.compile(r"\b(First|Second|Third) Reading\b|\b(Committee of the Whole)\b")
_BILL = re.compile(r"\bBill (?:No\.\s*|#\s?)(\d+)\b")   # "Bill #6" until 2013
# A heading after a list ("SPEAKER'S STATEMENT", "CASTING VOTE") ends it.
# "PAIRED" (the pairs of the 2020 sittings, 8 and 22 December 2020) ends it
# too: a pair is no vote.
_CAPS_HEAD = re.compile(r"^(?:[A-Z][A-Z'’]+(?:\s+[A-Z][A-Z'’]+)+|PAIR(?:ED|S))\s*:?\s*$")


def _rejoin_split_surname(names, line, tokens):
    """A surname broken over two lines ("Mitchell Fairclo" / "ugh Cardiff",
    Journals, 6 October 2010): when the line opens with a lower-case piece that
    completes the last name read into a known surname, glue it back and return
    the rest of the line. Otherwise the line comes back unchanged."""
    head, _sep, tail = line.partition(" ")
    if not head[:1].islower():
        return line
    last = names[-1].rsplit(" ", 1)[-1]
    if pn.fold(last + head) not in tokens:
        return line
    if tail.strip() and not pn.is_name_line(tail.strip(), tokens):
        return line
    names[-1] = names[-1] + head
    return tail.strip()


def _take_list(lines, i, tokens):
    """(name lines, printed total or None, next index) after a YEA/NAY head.
    A total may stand on its own line or lead or trail a name line."""
    names, total = [], None
    n = len(lines)
    while i < n:
        raw = lines[i]
        s = raw.strip()
        if s.isdigit():                    # the printed total (before the furniture
            total = int(s) if total is None else total   # test, which takes it for a page number)
            i += 1
            if total == 0 and not names:   # "NAY / 0": an empty list; the next line is a
                break                      # heading ("Document Filed", 26 March 2014)
            continue
        if not s or pn.is_furniture(raw) or _DAY_HEADER.search(s):
            i += 1
            continue
        if _LIST_HEAD.match(s) or _CAPS_HEAD.match(s):
            break
        m = _TOTAL_EDGE.search(s)
        rest = s
        if m:
            rest = (s[:m.start()] + " " + s[m.end():]).strip()
        if names and not pn.is_name_line(rest, tokens):
            rest = _rejoin_split_surname(names, rest, tokens)
        if rest and not pn.is_name_line(rest, tokens):
            break
        if m:
            total = int(m.group(1) or m.group(2) or m.group(3)) if total is None else total
        if rest:
            names.append(rest)
        i += 1
    return names, total, i


CONTEXT_LINES = 60
# The clause that puts the question ("A debate arising on the motion for
# Second Reading of Bill No. 203, ...", "The debate continuing on Motion No.
# 195 and the question being put") and the heading of the item it belongs to
# (a motion's "Motion No. 160 — ...", a bill's "The following bill was called
# for ..."). The window above can reach back past the item into earlier ones,
# so a bill or stage is read only from the clause, or, when the clause names
# neither a bill nor a motion (an amendment), from the item since its heading.
_CLAUSE = re.compile(r"(?:\bA debate (?:arising|having started)|\bThe debate continuing)\b", re.I)
_ITEM = re.compile(r"\bMotion No\.\s*\d+\s*[\u2014\u2013-]|\bThe following bill was called\b", re.I)


_ADJOURN = re.compile(r"THAT (?:the House do now adjourn|debate be now adjourned)\W+The question being put[^.]*$")


def _question_on(question):
    """(bills, stages) the division is on. The clause putting the question
    first; when it names no bill (an amendment, or a motion about a bill:
    Motion No. 195, rescinding Bill No. 8's Third Reading), the item since its
    heading gives the bill. A stage comes from the clause, or from a bill's
    item, never from a motion's text ("recommitted to Committee of the Whole"
    is what the motion asks, not where the House is).

    With no heading above it, the question has only the day's earlier business
    before it, so the clause alone is read: until 15 December 2026 some 70
    votes on motions, amendments and the Address in Reply were stored on a
    bill, or at a stage, that was merely mentioned earlier that day."""
    if _ADJOURN.search(question):
        return [], []
    clauses = list(_CLAUSE.finditer(question))
    clause = question[clauses[-1].start():] if clauses else question[-250:]
    items = list(_ITEM.finditer(question))
    item = question[items[-1].start():] if items else clause
    bills = _BILL.findall(clause) or _BILL.findall(item)
    stages = _STAGE.findall(clause)
    if not stages and not re.match(r"Motion No\.", item):
        stages = _STAGE.findall(item)
    return bills, stages


def _stored_question(question, limit=600):
    """The division's question as stored and classified: its item from the
    heading (the motion's title and text, or the bill called), and, when that
    runs long (a Speaker's ruling before the division), the item's opening
    and the putting clause, never the ruling's tail alone."""
    items = list(_ITEM.finditer(question))
    item = question[items[-1].start():] if items else question
    if len(item) <= limit:
        return item if items else question[-limit:]
    amend = item.rfind("in amendment thereto")        # an amendment's own wording
    clauses = list(_CLAUSE.finditer(item))
    start = amend if amend >= 0 else (clauses[-1].start() if clauses else len(item) - 200)
    clause = item[start:][-300:]
    return item[:limit - len(clause) - 3].rstrip() + " \u2026 " + clause


_PAGE_NO = re.compile(r"^\s*-\s*\d{1,4}\s*-\s*$")   # " -  23  - ", a page number


def parse_vp(text, vocab):
    """({day number: date}, [division]) from a record's text. A division:
    {seq (within its day), number (the day's 'No.'), date, yeas, nays,
    yea_labels, nay_labels, question, result, stage, bill_number, vote_on,
    problem}."""
    lines = (text or "").splitlines()
    tokens = pn.vocab_tokens(vocab)
    days, out, context = {}, [], []
    number = date = None
    per_day = {}
    i, n = 0, len(lines)
    while i < n:
        line = lines[i]
        hd = _DAY_HEADER.search(line)
        if hd:
            d = long_date(hd.group(2))
            if d:
                number, date = int(hd.group(1)), d
                days.setdefault(number, d)
            i += 1
            continue
        old = _OLD_DAY_NO.match(line)
        if old:
            # Before the 34th Legislature: "No. 190" on its own line, then
            # "VOTES AND PROCEEDINGS ... Thursday, April 2, 2015" below it.
            ahead = "\n".join(l for l in lines[i + 1:i + 24] if l.strip())[:600]   # blank lines between, 2010
            wd = _OLD_DAY_DATE.search(ahead)
            if "VOTES AND PROCEEDINGS" in ahead and wd and long_date(wd.group(1)):
                number, date = int(old.group(1)), long_date(wd.group(1))
                days.setdefault(number, date)
                i += 1
                continue
        head = _LIST_HEAD.match(line)
        if head and head.group(1) == "YEA":
            yea_lines, yeas, i = _take_list(lines, i + 1, tokens)
            if head.group(2):
                yeas = int(head.group(2))
            nay_lines, nays, problem = [], None, None
            while i < n and (not lines[i].strip() or _PAGE_NO.match(lines[i])):
                i += 1          # the NAY list can start on the next page
            nh = _LIST_HEAD.match(lines[i]) if i < n else None
            if nh and nh.group(1) == "NAY":
                nay_lines, nays, i = _take_list(lines, i + 1, tokens)
                if nh.group(2):
                    nays = int(nh.group(2))
            else:
                problem = "no NAY list after the YEA list"
            question = re.sub(r"\s+", " ", " ".join(context)).strip()
            sentence = question.rsplit(". ", 1)[-1]
            results = _RESULT.findall(sentence) or _RESULT.findall(question)
            bills, stages = _question_on(question)
            per_day[number] = per_day.get(number, 0) + 1
            out.append({
                "seq": per_day[number], "number": number, "date": date,
                "yeas": yeas, "nays": nays,
                "yea_labels": pn.split_name_run(yea_lines, vocab),
                "nay_labels": pn.split_name_run(nay_lines, vocab),
                "question": _stored_question(question) or None,
                "result": results[-1].lower() if results else None,
                "stage": (stages[-1][0] + " Reading" if stages[-1][0] else stages[-1][1])
                if stages else None,
                "bill_number": bills[-1] if bills else None,
                "vote_on": "amendment" if re.search(r"\bamendment\b", sentence, re.I) else "motion",
                "problem": problem if yeas is not None or problem else "no printed YEA total"})
            context = []
            continue
        if not pn.is_furniture(line):
            # Everything since the last division or day header: a Speaker's
            # ruling between a motion and its division can run past a dozen
            # lines, and the bill and stage are the latest named.
            context.append(line)
            context = context[-CONTEXT_LINES:]
        i += 1
    return days, out


def resolve_division(raw, resolver, date, legislature, document=None, reviewed=None, division_key=None):
    """Votes resolved and the tally verdict. With `reviewed` and the
    division's key, a printed total the Hansard poll shows to be a misprint
    is replaced (hansard_totals with `replaces:`, config/prov_record.yaml)
    in `raw` itself, so the division is stored with the corrected total."""
    notes = []
    if reviewed is not None and division_key:
        why = reviewed.roll(division_key, raw)
        if why:
            notes.append(why)
        for position, field in (("Yea", "yeas"), ("Nay", "nays")):
            total, why = reviewed.total(division_key, position, raw.get(field))
            raw[field] = total
            if why:
                notes.append(why)
    votes = []
    for position, labels in (("Yea", raw["yea_labels"]), ("Nay", raw["nay_labels"])):
        for k, label in enumerate(labels, 1):
            key, how = resolver.resolve(label, date, legislature, document=document)
            votes.append({"position": position, "ordinal": k, "raw_label": label,
                          "member_key": key, "how": how,
                          "party_at_vote": resolver.party_at(key, date, legislature) if key else None})
    if reviewed is not None and division_key:
        # A member the Journals count and leave out, whom the Hansard poll of
        # the same division names ("Hon. Mr. Graham: Agree.", 20 April 2016).
        notes += reviewed.add(division_key, votes, {"Yea": raw["yeas"], "Nay": raw["nays"]},
                              getattr(resolver, "base", resolver), date, legislature)
    ok, note = ps.tally({"Yea": raw["yeas"], "Nay": raw["nays"]}, votes)
    if raw.get("problem"):
        ok, note = False, "; ".join(x for x in (raw["problem"], note) if x)
    note = "; ".join(x for x in [note] + notes if x) or None
    return votes, ok, note


def day_url(url, number):
    return "{0}#No.{1}".format(url, number)


def read_record(ctx, record, resolver, wl, vocab):
    """Read one sitting period's PDF and store every day in the window not
    read cleanly before. Returns (days stored, divisions, gaps)."""
    leg, sess, url = record["legislature"], record["session"], record["url"]
    raw = ctx.bytes(url, "vp-{0}-{1}-{2}".format(leg, sess, record["first"]))
    if raw is None:
        return 0, 0, 1
    try:
        text = pdf_text(raw)
    except Unreadable as exc:
        ctx.gap("yt {0}: {1}".format(url, exc))
        return 0, 0, 1
    days, divisions = parse_vp(text, vocab)
    if not days:
        ctx.gap("yt {0}: no sitting day header ('No. N - Month D, YYYY') parsed".format(url))
        return 0, 0, 1
    stored = divs = gaps = 0
    reviewed = pn.ReviewedDivisions.load(PROV)
    for number, date in sorted(days.items()):
        if not ctx.in_window(date):
            continue
        link = day_url(url, number)
        if not ctx.refresh and ps.sitting_done(ctx.conn, link):
            continue
        day_gaps = n_day = 0
        for d in (x for x in divisions if x["number"] == number):
            n_day += 1
            dkey = ps.division_key(PROV, leg, sess, date, d["seq"])
            votes, ok, note = resolve_division(d, resolver, date, leg, document=url, reviewed=reviewed,
                                               division_key=dkey)
            bkey = ps.bill_key(PROV, leg, sess, d["bill_number"]) if d["bill_number"] else None
            res = pc.classify(ctx.tax, wl, PROV, texts=[d["question"]], bill_key=bkey)
            if not ok:
                day_gaps += 1
                ctx.gap("{0}: tally check failed ({1}); positions not trusted".format(dkey, note))
            ps.store_division(ctx.conn, {
                "division_key": dkey, "prov": PROV, "legislature": leg, "session": sess,
                "date": date, "seq": d["seq"], "kind": "recorded", "question": d["question"],
                "vote_on": d["vote_on"], "bill_key": bkey, "also_bill_keys": [],
                "stage": d["stage"], "result": d["result"],
                "yeas": d["yeas"], "nays": d["nays"], "abstentions": None, "source_url": link,
                "areas": res.areas, "matched_terms": res.terms, "tier": res.tier,
                "excerpt": res.excerpt, "positions_ok": 1 if ok else 0, "tally_note": note,
                "votes": votes})
        ps.store_sitting(ctx.conn, PROV, ps.sitting_key(PROV, leg, sess, date), date, link,
                         divisions=n_day, status="gap" if day_gaps else "ok")
        stored += 1
        divs += n_day
        gaps += day_gaps
    ctx.conn.commit()
    return stored, divs, gaps


# -- bills ------------------------------------------------------------------

_BILL_STAGES = (("first reading", "First Reading"), ("second reading", "Second Reading"),
                ("reported by committee", "Reported by Committee"),
                ("third reading", "Third Reading"), ("assent", "Royal Assent"))
_TAB_OPTION = re.compile(r'<option value="(tab-[\w-]+)">([^<]+)</option>')
_TAB_ITEM = re.compile(r'<div\s+class="tabs--content__item[^"]*\b(tab-\d+-\d+)\b[^"]*"\s*>')
_TAB_SESSION = re.compile(r"(\d{1,2})(?:st|nd|rd|th)\s+Legislature\s*[-\u2013\u2014]\s*([A-Za-z]+)\s+Session",
                          re.I)


def _cell_text(cell):
    return re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", cell))).replace("\xa0", " ").strip()


def _bill_date(text, order="dmy"):
    """'October 6, 2026'; or an older table's two-digit date, '06-11-13',
    which some tables print day-month-year and others year-month-day
    ('11-12-01' is 1 December 2011): `order` says which (_short_order)."""
    d = long_date(text)
    if d:
        return d
    m = re.match(r"^\s*(\d{1,2})-(\d{1,2})-(\d{1,2})\s*$", text or "")
    if not m:
        return None
    a, b, c = (int(x) for x in m.groups())
    day, month, year = (a, b, c) if order == "dmy" else (c, b, a)
    try:
        return datetime.date(2000 + year, month, day).isoformat()
    except ValueError:
        return None


def _short_order(cells, years):
    """'dmy' or 'ymd' for one table's two-digit dates: the reading that puts
    more of them inside the session's years (its tab's '(2006-2011)'), and,
    on a tie, keeps each row's dates in order."""
    def score(order):
        n = 0
        for row in cells:
            ds = [d for d in (_bill_date(x, order) for x in row) if d]
            n += sum(1 for d in ds if not years or years[0] <= int(d[:4]) <= years[1])
            n += 1 if ds == sorted(ds) else 0
        return n
    return "ymd" if score("ymd") > score("dmy") else "dmy"


def parse_bills(html):
    """[{legislature, session, number, title, href, sponsor, government,
    stages: [{stage, date}]}] from the Progress of Bills page: every tab,
    each bill once, from its newest sitting's row."""
    t = html or ""
    labels = {k: _html.unescape(v).replace("\xa0", " ") for k, v in _TAB_OPTION.findall(t)}
    items = list(_TAB_ITEM.finditer(t))
    out, seen = [], set()
    for i, m in enumerate(items):
        hit = _TAB_SESSION.search(labels.get(m.group(1), ""))
        if not hit or hit.group(2).lower() not in ORDINALS:
            continue
        leg, sess = int(hit.group(1)), ORDINALS[hit.group(2).lower()]
        span = re.search(r"\((\d{4})\s*[-\u2013]\s*(\d{4})\)", labels.get(m.group(1), ""))
        years = (int(span.group(1)), int(span.group(2))) if span else None
        chunk = t[m.end(): items[i + 1].start() if i + 1 < len(items) else len(t)]
        for table in re.findall(r"(?is)<table\b.*?</table>", chunk):
            rows = re.findall(r"(?is)<tr[^>]*>(.*?)</tr>", table)
            cols, government = None, True
            order = _short_order([[_cell_text(c) for c in re.findall(r"(?is)<td[^>]*>(.*?)</td>", r)][4:]
                                  for r in rows], years)
            for row in rows:
                cells = re.findall(r"(?is)<td[^>]*>(.*?)</td>", row)
                texts = [_cell_text(c) for c in cells]
                low = [x.lower() for x in texts]
                if low and low[0] == "no." and "title" in low:
                    cols = low
                    continue
                if len(cells) == 1:
                    if "other than government" in low[0]:
                        government = False
                    elif "government bills" in low[0]:
                        government = True
                    continue
                if not cols or len(cells) < len(cols) or not re.match(r"^\d{1,4}$", texts[0]):
                    continue
                number = str(int(texts[0]))
                if (leg, sess, number) in seen:
                    continue
                seen.add((leg, sess, number))
                link = re.search(r'href="([^"]+\.pdf)"', cells[cols.index("title")], re.I)
                stages = []
                for col, name in _BILL_STAGES:
                    if col in cols:
                        d = _bill_date(texts[cols.index(col)], order)
                        if d and years and not years[0] <= int(d[:4]) <= years[1]:
                            d = None               # a misprint ('0-12-15'): not a date of this session
                        if d:
                            stages.append({"stage": name, "date": d})
                out.append({"legislature": leg, "session": sess, "number": number,
                            "title": texts[cols.index("title")] or None,
                            "href": urljoin(BASE + "/", "https:" + link.group(1)
                                            if link.group(1).startswith("//") else link.group(1))
                            if link else None,
                            "sponsor": texts[cols.index("member")] if "member" in cols else None,
                            "government": government, "stages": stages})
    return out


def fetch_bills(ctx, legislature, session, wl):
    html = ctx.text(BILLS, "progress-bills")
    items = [b for b in parse_bills(html or "") if (b["legislature"], b["session"]) == (legislature, session)]
    if html and not items:
        ctx.gap("yt bills {0}-{1}: no bills parsed from {2}".format(legislature, session, BILLS))
    if ctx.dry_run:
        return {"bills": len(items)}
    texts = 0
    windowed = bool(ctx.since or ctx.until)
    for it in items:
        key = ps.bill_key(PROV, legislature, session, it["number"])
        record = {"bill_key": key, "prov": PROV, "legislature": legislature, "session": session,
                  "number": it["number"], "title_en": it["title"], "sponsor": it["sponsor"],
                  "is_government": 1 if it["government"] else 0, "stages": it["stages"],
                  "page_url": BILLS, "text_url": it["href"],
                  "latest_stage": it["stages"][-1]["stage"] if it["stages"] else None,
                  "royal_assent": next((s["date"] for s in it["stages"] if s["stage"] == "Royal Assent"),
                                       None)}
        have = ctx.conn.execute("SELECT text_read FROM prov_bills WHERE bill_key=?", (key,)).fetchone()
        wanted = (not windowed or any(ctx.in_window(s["date"]) for s in it["stages"])
                  or pc.watched_bill(PROV, key) is not None)
        body = None
        if it["href"] and wanted and not (have and have[0] and not ctx.refresh) and not ctx.stop():
            raw = ctx.bytes(it["href"], "bill-{0}-{1}-{2}".format(legislature, session, it["number"]))
            if raw is not None:
                try:
                    body = pdf_text(raw)
                except Unreadable as exc:
                    ctx.gap("yt bill {0}: {1}".format(key, exc))
        if body is None and have and have[0]:
            ps.store_bill(ctx.conn, dict(record, text_read=0, areas=None))
            continue
        texts += 1 if body else 0
        res = pc.classify(ctx.tax, wl, PROV, title=it["title"], texts=[body] if body else [], bill_key=key)
        ps.store_bill(ctx.conn, dict(record, text_read=1 if body else 0, areas=res.areas,
                                     matched_terms=res.terms, tier=res.tier, excerpt=res.excerpt))
    ctx.conn.commit()
    ctx.log("  yt bills {0}-{1}: {2} listed, {3} text(s) read".format(legislature, session, len(items), texts))
    return {"bills": len(items), "bill_texts": texts}


def make_resolver(conn, record=None):
    return pn.Resolver.from_conn(conn, PROV).with_record(PROV, record)


def collect(ctx, session=CURRENT_SESSION, roster=True, bills=True):
    legislature, sess = parse_session(session)
    ctx.tax = pc.load_taxonomy()
    wl = pc.load_watchlist(PROV)
    stats = {}
    if roster and legislature == parse_session(CURRENT_SESSION)[0]:
        stats["members"] = fetch_roster(ctx, legislature)
    elif roster:
        stats["members"] = fetch_past_members(ctx, legislature)
        if legislature >= 32:          # Hansard online from the 32nd (2006)
            stats["members"] += fetch_members_elected(ctx, legislature)
    listing = ctx.text(JOURNALS, "journals")
    records = [r for r in list_records(listing or "")
               if r["legislature"] == legislature and r["session"] == sess
               and (not ctx.since or r["last"] >= ctx.since)
               and (not ctx.until or r["first"] <= ctx.until)]
    if listing and not list_records(listing):
        ctx.gap("yt Journals: no sitting period parsed from {0}".format(JOURNALS))
    stats["records_listed"] = len(records)
    if ctx.dry_run:
        return stats
    if bills:
        stats.update(fetch_bills(ctx, legislature, sess, wl))
    base = make_resolver(ctx.conn)
    resolver = pn.Aliased(base, pn.load_aliases(PROV), base=base)
    vocab = base.surname_vocab()
    read = days = divs = gaps = 0
    for r in sorted(records, key=lambda r: r["first"]):
        if ctx.stop():
            break
        ctx.records_read += 1
        n_days, n, g = read_record(ctx, r, resolver, wl, vocab)
        read += 1
        days += n_days
        divs += n
        gaps += g
    stats.update({"records_read": read, "days_read": days, "divisions": divs, "tally_gaps": gaps})
    return stats
