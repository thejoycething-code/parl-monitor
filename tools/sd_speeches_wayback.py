#!/usr/bin/env python3
"""Senedd (Fourth Assembly) plenary speeches on our ground, 2011 to May 2016,
from Wayback Machine copies of the Assembly's Record of Proceedings XML (14
December 2026, thread "Fill all remaining UK gaps").

    python3 tools/sd_speeches_wayback.py --budget-seconds 3600

The Record's XML export starts with the Fifth Senedd (May 2016), and the
Assembly's business site (business.senedd.wales, Plenary - Fourth Assembly =
committee 153) lists each sitting's "The Record" and "Voting Record" but
refuses us the files (an Azure firewall: never got round). The Fourth
Assembly published each sitting's Record as bilingual XML at
assemblywales.org/docs/rop_xml/YYMMDD_plenary_bilingual.xml; the Internet
Archive holds some of them (66 sittings, 2013 to 2014, counted 14 December
2026). Each <XML_Plenary_Bilingual> block is one contribution with the
member's id (the same ModernGov id the Senedd uses now), the item, and the
words as spoken plus their translation: English is the spoken text when the
contribution_language is En, the translation when it is Cy. The chair is
never stored.

The same archive holds the Record as web pages for other sittings of 2011 to
2013 (assemblywales.org/bus-home/bus-chamber-fourth-assembly-rop.htm?act=dis
&id=N): a table row per contribution, the words as spoken in one cell and
the translation in the other, the speaker by name only. The English cell is
the one with fewer common Welsh words; the speaker's member id comes from
the names the XML sittings and the Record already gave (a unique surname at
worst), and a speaker it cannot place is counted and left out. Those rows
are keyed 'sdh<page id>-<n>'.

Writes sd_events ('sda<Contribution_ID>' keys, apart from the Record's own
'sdc' ids), passage-matched like tools/sd_divisions.py. Re-runs skip
sittings with a speech held (a sitting with none is read again: a one-off
run over a few dozen files). Exit 0, 3 (stored with gaps), 1 (nothing read).
"""

from __future__ import annotations

import argparse
import datetime
import html as _html
import json
import os
import re
import sys
import time
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, filter as filt
from src.devolved import norm  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

FEED = "sd-speeches"
CDX = "https://web.archive.org/cdx/search/cdx"
RAW = "https://web.archive.org/web/{ts}id_/{url}"
PREFIXES = ("assemblywales.org/docs/rop_xml/", "www.assemblywales.org/docs/rop_xml/",
            "assembly.wales/docs/rop_xml/", "www.assembly.wales/docs/rop_xml/")
NAME = re.compile(r"/(\d{6})_plenary_bilingual\.xml$", re.I)
THROTTLE_S = 3
FLOOR, CEILING = "2010-01-01", "2016-05-10"
_CHAIR = re.compile(r"presiding officer|llywydd|dirprwy", re.I)


def _field(block, name):
    m = re.search(r"<%s>(.*?)</%s>" % (name, name), block, re.S)
    return _html.unescape(m.group(1)).strip() if m else ""


def parse_cdx(text):
    """{iso date: [(timestamp, url)] newest first} of the sitting files listed."""
    out = {}
    for line in (text or "").splitlines():
        parts = line.split()
        if len(parts) < 2 or not re.match(r"^\d{14}$", parts[0]):
            continue
        m = NAME.search(urllib.parse.urlsplit(parts[1]).path)
        if not m:
            continue
        d = m.group(1)
        out.setdefault("20{0}-{1}-{2}".format(d[:2], d[2:4], d[4:]), []).append((parts[0], parts[1]))
    return {k: sorted(set(v), reverse=True) for k, v in out.items()}


def parse_bilingual(text):
    """[(key, member_id, member_name, dated, heading, english text)], chair left out."""
    out = []
    for block in re.findall(r"<XML_Plenary_Bilingual>(.*?)</XML_Plenary_Bilingual>", text, re.S):
        mid, name = _field(block, "Member_Id"), _field(block, "Member_name_English")
        if not mid or _CHAIR.search(name):
            continue
        lang = _field(block, "contribution_language").lower()
        body = _field(block, "contribution_verbatim") if lang == "en" else _field(block, "contribution_translated")
        body = " ".join(_html.unescape(re.sub(r"<[^>]+>", " ", body or "")).split())
        if not body:
            continue
        out.append(("sda" + _field(block, "Contribution_ID"), mid, name,
                    _field(block, "MeetingDate")[:10], _field(block, "Agenda_item_english"), body))
    return out


HTML_PREFIX = "assemblywales.org/bus-home/bus-chamber-fourth-assembly-rop.htm"
# 15 December 2026: the Third Assembly's Record (to March 2011) sat on the same kind of pages, under
# bus-third-assembly; page ids are one series, so 'sdh<id>' keys never clash.
HTML_PREFIXES = (HTML_PREFIX,
                 "assemblywales.org/bus-home/bus-third-assembly/bus-chamber/bus-chamber-third-assembly-rop.htm",
                 "assemblywales.org/bus-home/bus-chamber/bus-chamber-third-assembly-rop.htm")
_PAGE_ID = re.compile(r"[?&]id=(\d+)")
_DATE = re.compile(r"(?:Monday|Tuesday|Wednesday|Thursday|Friday),?\s+(\d{1,2})\s+([A-Z][a-z]+)\s+(20\d\d)")
_MONTHS = {m: i for i, m in enumerate(("January February March April May June July August September "
                                       "October November December").split(), 1)}
_WELSH = re.compile(r"\b(yn|yr|y|mae|ac|ar|i'r|i’r|ein|eich|gan|wedi|bod|hyn|yw|nid|ond|fy|eu|dros|gyda|hefyd|rwyf|ydym)\b",
                    re.I)
_HTML_CHAIR = re.compile(r"presiding officer|llywydd|dirprwy|^the chair\b", re.I)


def parse_html_cdx(text):
    """{page id: [(timestamp, url)] newest first} of the Record pages listed."""
    out = {}
    for line in (text or "").splitlines():
        parts = line.split()
        if len(parts) < 2 or not re.match(r"^\d{14}$", parts[0]) or "act=dis" not in parts[1]:
            continue
        m = _PAGE_ID.search(parts[1])
        if m:
            out.setdefault(m.group(1), []).append((parts[0], parts[1]))
    return {k: sorted(set(v), reverse=True) for k, v in out.items()}


def _plain(fragment):
    return " ".join(_html.unescape(re.sub(r"<[^>]+>", " ", fragment)).split())


def _english_of(heading_html):
    parts = re.split(r"<br\s*/?>", heading_html, flags=re.I)
    return _plain(re.sub(r"<a[^>]*>.*?</a>|<a[^>]*/>", "", parts[-1], flags=re.S))


def html_date(page):
    m = _DATE.search(page)
    if not m or m.group(2) not in _MONTHS:
        return None
    return "{0}-{1:02d}-{2:02d}".format(m.group(3), _MONTHS[m.group(2)], int(m.group(1)))


_HTML_TIME = re.compile(r"^\d{1,2}[.:]\d{2}\s*(?:a\.m\.|p\.m\.|am|pm)?$", re.I)


def parse_rop_html(page):
    """(date, [(n, speaker, heading, english text)]) of a Record web page, chair left out."""
    day = html_date(page)
    out, heading, n, current = [], None, 0, None
    tokens = re.split(r"(<h2[^>]*>.*?</h2>|<tr[^>]*>.*?</tr>)", page, flags=re.S | re.I)
    for tok in tokens:
        if tok[:3].lower() == "<h2":
            heading = _english_of(re.sub(r"^<h2[^>]*>|</h2>$", "", tok, flags=re.I)) or heading
            current = None
            continue
        if tok[:3].lower() != "<tr":
            continue
        cells = re.findall(r"<td[^>]*>(.*?)</td>", tok, re.S | re.I)
        said = []
        for c in cells:
            m = re.search(r"<strong>(.*?)</strong>(.*)", c, re.S | re.I)
            if m and _plain(m.group(1)).endswith(":"):
                said.append((_plain(m.group(1)).rstrip(":").strip(), _plain(m.group(2))))
        if not said:
            # 15 December 2026: a speech runs on over unnamed rows; join them to the speaker above.
            # Time stamps ("2.15 p.m.") and bold-only rows (votes, procedure) are not speech.
            plain = [_plain(c) for c in cells if "<strong" not in c.lower()]
            plain = [t for t in plain if t and not _HTML_TIME.match(t)]
            if current is not None and plain:
                text = min(plain, key=lambda t: len(_WELSH.findall(t)) / max(1, len(t.split())))
                k, who, head, body = out[current]
                out[current] = (k, who, head, body + "\n\n" + text)
            elif any("<strong" in c.lower() for c in cells):
                current = None
            continue
        name, text = min(said, key=lambda st: len(_WELSH.findall(st[1])) / max(1, len(st[1].split())))
        n += 1
        name = re.sub(r"^\d+\.\s*", "", name)      # "1. Lord Elis-Thomas": the question number
        if not text or _HTML_CHAIR.search(name):
            current = None
            continue
        out.append((n, name, heading, text))
        current = len(out) - 1
    return day, out


def name_index(conn):
    """{lowercase name: member id} of every speaker the Senedd tables name."""
    idx = {}
    for table in ("sd_votes", "sd_events"):     # both carry the Senedd's own member number
        for mid, name in conn.execute("SELECT DISTINCT member_id, member_name FROM {0} "
                                      "WHERE member_id <> '' AND member_name <> ''".format(table)):
            if str(mid).isdigit():
                idx.setdefault(" ".join(norm(name).split()), str(mid))
    return idx


def resolve_name(name, idx, titles):
    """The member id of a speaker's name, or None. `titles` remembers 'The First Minister'
    once the page has said 'The First Minister (Carwyn Jones)'."""
    m = re.match(r"^(.*?)\s*\(([^()]+)\)\s*$", name)
    if m:
        titles[m.group(1).strip().lower()] = m.group(2).strip()
        name = m.group(2).strip()
    name = titles.get(name.lower(), name)
    low = " ".join(norm(re.sub(r"^(lord|the rt hon|dr)\s+", "", name.lower())).split())
    if low in idx:
        return idx[low]
    sur = low.split()[-1] if low.split() else ""
    hits = {v for k, v in idx.items() if k.split() and k.split()[-1] == sur}
    if len(hits) == 1:
        return hits.pop()
    first = low.split()[0] if len(low.split()) > 1 else None
    if first:
        hits = {v for k, v in idx.items() if k.split() and k.split()[-1] == sur and k.split()[0] == first}
        if len(hits) == 1:
            return hits.pop()
    return None


_VOTE_LINE = re.compile(r"([^<>]*?):\s*For\s+(\d+),\s*Abstain\s+(\d+),\s*Against\s+(\d+)\.?", re.I)
_ROLL_NAME = re.compile(r"^[A-Z][\w'’.-]+(?: [\w'’.-]+)?, [A-Z][\w'’. -]{0,30}$")
_GLUED = re.compile(r"^(.+?, [^,]*?[a-z.])\s?([A-Z][\w'’.-]+(?: [\w'’.-]+)?, .+)$")


def _split_glued(lines):
    """Two roll-call names the Record printed with no break between them:
    'Jones, ElinJones, Ieuan Wyn' -> 'Jones, Elin', 'Jones, Ieuan Wyn'."""
    out = []
    for line in lines:
        text = _plain(line)
        while True:
            m = _GLUED.match(text)
            if not m:
                break
            out.append(m.group(1))
            text = m.group(2)
        out.append(text)
    return out


_NDM = re.compile(r"\b(NDM\d+|OAQ\d+|LCM\d+)\b")


def _side(header):
    h = _plain(header).lower()
    if "voted for" in h:
        return "For"
    if "voted against" in h:
        return "Against"
    if "abstain" in h:
        return "Abstain"
    return None


def _surname_first(name):
    """'Davies, Andrew R.T.' -> 'Andrew R.T. Davies'."""
    if "," in name:
        sur, first = name.split(",", 1)
        return "{0} {1}".format(first.strip(), sur.strip()).strip()
    return name.strip()


def parse_rop_votes(page):
    """[(n, label, motion heading, for, abstain, against, result, [(name, side)])] of the named
    votes on a Record web page ("Voting Time"). The heading is the debate where the vote's
    motion number (NDM4897) first appears, for the taxonomy."""
    first_heading = {}
    heading = None
    for tok in re.split(r"(<h2[^>]*>.*?</h2>)", page, flags=re.S | re.I):
        if tok[:3].lower() == "<h2":
            heading = _english_of(re.sub(r"^<h2[^>]*>|</h2>$", "", tok, flags=re.I)) or heading
            current = None
            continue
        for ref in _NDM.findall(tok):
            first_heading.setdefault(ref, heading)
    out, n = [], 0
    parts = re.split(r"(<table[^>]*>.*?</table>)", page, flags=re.S | re.I)
    for i, part in enumerate(parts):
        if part[:6].lower() != "<table" or "voted for" not in part.lower():
            continue
        before = _plain(parts[i - 1][-1500:]) if i else ""
        lines = _VOTE_LINE.findall(before)
        if not lines:
            continue
        label, f, ab, ag = lines[-1]
        label = label.strip().split(". ")[-1].strip()
        votes, result, sides = [], "", []
        for row in re.findall(r"<tr[^>]*>(.*?)</tr>", part, re.S | re.I):
            cells = re.findall(r"<td[^>]*>(.*?)</td>", row, re.S | re.I)
            heads = [_side(c) for c in cells]
            if any(heads):
                sides = heads       # a header cell can carry the first name too ("...abstained:Black, Peter")
            text = _plain(row)
            if re.search(r"\bagreed\.", text, re.I) and not re.search(r"<br\s*/?>\s*[A-Z][^<,]*,", row):
                result = _plain(_english_of(re.sub(r"</?(td|p|q)[^>]*>", "", row, flags=re.I).strip()) or text)
                continue
            for side, cell in zip(sides, cells):
                if not side:
                    continue
                for nm in _split_glued(re.split(r"<br\s*/?>", cell, flags=re.I)):
                    nm = re.sub(r"^.*?(?:voted for|voted against|abstained):", "", _plain(nm), flags=re.I).strip()
                    nm = re.sub(r",\s*(?:Yr Arglwydd/)?Lord(?: [A-Z][a-z]+)?$", ", Lord", nm)    # "Elis-Thomas, Yr Arglwydd/Lord Dafydd"
                    if _ROLL_NAME.match(nm):
                        votes.append((_surname_first(nm), side))
        if not result and i + 1 < len(parts):
            m = re.search(r"([A-Z][^<>.]*?\b(?:not )?agreed)\.", _plain(parts[i + 1][:1500]))
            result = m.group(1).strip() + "." if m else ""
        ref = _NDM.search(label)
        n += 1
        out.append((n, label, first_heading.get(ref.group(1)) if ref else None,
                    int(f), int(ab), int(ag), result, votes))
    return out


def votes_from_page(conn, pid, page, day, idx, tax, wl, now):
    """Store a Record page's named votes as sd_divisions 'sdw<page>-<n>' / sd_votes:
    (divisions, on our ground, names with no Senedd number)."""
    stored, ours, unplaced = 0, 0, 0
    for n, label, heading, f, ab, ag, result, votes in parse_rop_votes(page):
        title = "{0}: {1}".format(heading, label) if heading else label
        res = filt.filter_item(tax, wl, title)
        areas = res.issue_areas or []
        key = "sdw{0}-{1}".format(pid, n)
        conn.execute(
            "INSERT INTO sd_divisions (key, meeting_id, dated, title, total_for, total_against, total_abstain, "
            "result, areas, matched_terms, tier, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(key) DO UPDATE SET title=excluded.title, areas=excluded.areas, "
            "matched_terms=excluded.matched_terms, tier=excluded.tier, last_seen=excluded.last_seen",
            (key, None, day, title, f, ag, ab, result, json.dumps(areas), json.dumps(res.matched_terms or []),
             res.tier, now, now))
        stored += 1
        ours += 1 if areas else 0
        counted = tuple(sum(1 for _, x in votes if x == side) for side in ("For", "Abstain", "Against"))
        if counted != (f, ab, ag):
            print("  [gap] sd-votes: Record page {0} vote {1} names {2} != totals {3}".format(
                pid, n, counted, (f, ab, ag)))
        for name, side in votes:
            mid = resolve_name(name, idx, {})
            if not mid:
                # the readers join Welsh votes by NAME (src/devolved.py); the Senedd's own number is
                # only known for members who sat on after 2016, so the rest carry their name as id
                unplaced += 1
                mid = "name:" + " ".join(norm(name).split())
            conn.execute("INSERT OR REPLACE INTO sd_votes (division_key, member_id, member_name, result) "
                         "VALUES (?,?,?,?)", (key, mid, name, side))
    return stored, ours, unplaced


def held_days(conn):
    return {r[0] for r in conn.execute("SELECT DISTINCT dated FROM sd_events WHERE key LIKE 'sda%'")}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--budget-seconds", type=float, default=3600)
    ap.add_argument("--gaps-ok", action="store_true")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    client = HttpClient(raw_dir=args.raw_dir)
    client.set_host_throttle("web.archive.org", THROTTLE_S)
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    now = datetime.datetime.now().isoformat(timespec="seconds")
    days, gaps = {}, []
    for prefix in PREFIXES:
        q = urllib.parse.urlencode([("url", prefix), ("matchType", "prefix"), ("filter", "statuscode:200"),
                                    ("fl", "timestamp,original")])
        try:
            for d, caps in parse_cdx(client.get_text(CDX + "?" + q, FEED, "wayback-cdx-" + prefix.replace("/", "-"),
                                                     timeout=300)).items():
                days.setdefault(d, []).extend(caps)
        except FetchError as exc:
            gaps.append("index {0}: {1}".format(prefix, str(exc)[:120]))
    days = {d: sorted(set(c), reverse=True) for d, c in days.items() if FLOOR <= d <= CEILING}
    todo = sorted((d for d in days if d not in held_days(conn)), reverse=True)
    print("sd-speeches-wayback: {0} archived sitting(s), {1} to read".format(len(days), len(todo)))
    started, read, ours = time.monotonic(), 0, 0
    for day in todo:
        if time.monotonic() - started > args.budget_seconds:
            gaps.append("budget")
            print("  time budget reached after {0} sitting(s)".format(read))
            break
        text = None
        for ts, url in days[day][:3]:
            try:
                text = client.get_text(RAW.format(ts=ts, url=url), FEED, "rop-" + day, timeout=180)
                break
            except FetchError as exc:
                err = exc
        if text is None:
            gaps.append(day)
            print("  [gap] {0}: sitting {1}: {2}".format(FEED, day, str(err)[:120]))
            continue
        n = 0
        for key, mid, name, dated, heading, body in parse_bilingual(text):
            matches = filt.match_passages(tax, wl, body, title=heading or "")
            if not matches:
                continue
            areas, terms, excerpt = filt.aggregate_passages(matches)
            if not areas:
                continue
            n += 1
            conn.execute(
                "INSERT INTO sd_events (key, member_id, member_name, dated, heading, areas, matched_terms, "
                "excerpt, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?) ON CONFLICT(key) DO UPDATE SET "
                "areas=excluded.areas, matched_terms=excluded.matched_terms, excerpt=excluded.excerpt, "
                "last_seen=excluded.last_seen",
                (key, mid, name, dated or day, heading, json.dumps(areas), json.dumps(terms), excerpt, now, now))
        conn.commit()
        read += 1
        ours += n
    if "--no-html" not in (argv if argv is not None else sys.argv):
        r2, o2, unplaced = html_pass(conn, client, tax, wl, now, started, args.budget_seconds, gaps)
        read, ours = read + r2, ours + o2
        if unplaced:
            print("  {0} speech(es) on our ground left out: speaker not placed".format(unplaced))
    if "--no-aspx" not in (argv if argv is not None else sys.argv):
        r3, o3 = aspx_pass(conn, client, tax, wl, now, started, args.budget_seconds, gaps)
        read, ours = read + r3, ours + o3
    print("sd-speeches-wayback: {0} sitting(s) read, {1} speech(es) on our ground; {2} gap(s)".format(
        read, ours, len(gaps)))
    conn.close()
    if gaps and not args.gaps_ok:
        return 3 if read else 1
    return 0

def html_pass(conn, client, tax, wl, now, started, budget, gaps):
    """The Record web pages of 2010 to 2013 (Third and Fourth Assembly): (pages read, speeches stored, unplaced)."""
    pages = {}
    for i, prefix in enumerate(HTML_PREFIXES):
        q = urllib.parse.urlencode([("url", prefix), ("matchType", "prefix"), ("filter", "statuscode:200"),
                                    ("fl", "timestamp,original")])
        name = "wayback-cdx-rop-html" + ("" if i == 0 else "-" + str(i))
        try:
            for k, v in parse_html_cdx(client.get_text(CDX + "?" + q, FEED, name, timeout=300)).items():
                pages.setdefault(k, []).extend(v)
        except FetchError as exc:
            gaps.append("html index {0}: {1}".format(i, str(exc)[:120]))
    if not pages:
        return 0, 0, 0
    pages = {k: sorted(set(v), reverse=True) for k, v in pages.items()}
    held = {r[0].split("-")[0][3:] for r in conn.execute("SELECT key FROM sd_events WHERE key LIKE 'sdh%'")}
    held &= {r[0].split("-")[0][3:] for r in conn.execute("SELECT key FROM sd_divisions WHERE key LIKE 'sdw%'")}
    if os.environ.get("SD_WAYBACK_REDO") == "1":    # re-read every page after a reader fix
        held = set()
    todo = sorted((p for p in pages if p not in held), key=int, reverse=True)
    print("sd-speeches-wayback: {0} archived Record page(s), {1} to read".format(len(pages), len(todo)))
    idx, read, ours, unplaced = name_index(conn), 0, 0, 0
    vote_totals = [0, 0, 0]
    err = None
    for pid in todo:
        if time.monotonic() - started > budget:
            gaps.append("budget")
            break
        page = None
        for ts, url in pages[pid][:3]:
            try:
                page = client.get_text(RAW.format(ts=ts, url=url), FEED, "rop-page-" + pid, timeout=180)
                break
            except FetchError as exc:
                err = exc
        if page is None:
            gaps.append(pid)
            print("  [gap] {0}: Record page {1}: {2}".format(FEED, pid, str(err)[:120]))
            continue
        day, speeches = parse_rop_html(page)
        read += 1
        if not day or not (FLOOR <= day <= CEILING):
            continue
        v = votes_from_page(conn, pid, page, day, idx, tax, wl, now)
        vote_totals[0] += v[0]
        vote_totals[1] += v[1]
        vote_totals[2] += v[2]
        titles = {}
        for n, name, heading, body in speeches:
            mid = resolve_name(name, idx, titles)
            matches = filt.match_passages(tax, wl, body, title=heading or "")
            if not matches:
                continue
            areas, terms, excerpt = filt.aggregate_passages(matches)
            if not areas:
                continue
            if not mid:
                unplaced += 1
                continue
            ours += 1
            shown = re.sub(r"^.*\(([^()]+)\)\s*$", r"\1", name)
            conn.execute(
                "INSERT INTO sd_events (key, member_id, member_name, dated, heading, areas, matched_terms, "
                "excerpt, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?) ON CONFLICT(key) DO UPDATE SET "
                "areas=excluded.areas, matched_terms=excluded.matched_terms, excerpt=excluded.excerpt, "
                "last_seen=excluded.last_seen",
                ("sdh{0}-{1}".format(pid, n), mid, shown, day, heading, json.dumps(areas), json.dumps(terms),
                 excerpt, now, now))
        conn.commit()
    print("sd-speeches-wayback: named votes {0} division(s), {1} on our ground, {2} name(s) with no Senedd number".format(
        *vote_totals))
    return read, ours, unplaced


# 15 December 2026: the Record of 2014-16 sat at www.assembly.wales/en/bus-home/pages/rop.aspx
# ?meetingid=N (Modern.gov meeting ids; the Fourth Assembly's run below 3600). Each contribution
# names its member with a Modern.gov UID link, the Senedd's own member number.
ASPX_PREFIXES = ("www.assembly.wales/en/bus-home/pages/rop.aspx", "assembly.wales/en/bus-home/pages/rop.aspx")
_MEETING = re.compile(r"(?i)[?&]meetingid=(\d+)")
_ASPX_DATE = re.compile(r'ropMeetingDateLabel">(\d{2})/(\d{2})/(20\d\d)<')
_CONTRIB = re.compile(r'class="contributionContainer"(.*?)(?=class="contributionContainer"|\Z)', re.S)


def parse_aspx_cdx(text):
    """{meeting id: [(timestamp, url), ...] newest first} of archived 2014-16 Record pages."""
    out = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) < 2:
            continue
        m = _MEETING.search(parts[1])
        if m and "language=cy" not in parts[1].lower():
            out.setdefault(m.group(1), []).append((parts[0], parts[1]))
    return {k: sorted(set(v), reverse=True) for k, v in out.items()}


def parse_rop_aspx(page):
    """(date, [(n, member uid, name, heading, english text)]) of a 2014-16 Record page,
    chair left out; (None, []) if it is not a plenary Record."""
    m = _ASPX_DATE.search(page)
    if not m or "The Record of Proceedings" not in page:
        return None, []
    day = "{0}-{1}-{2}".format(m.group(3), m.group(2), m.group(1))
    out, heading, n = [], None, 0
    current = None          # the speech an unnamed paragraph continues; None after a heading or chair
    for block in _CONTRIB.findall(page):
        heads = re.findall(r'class="agendaHeading">(.*?)</span>', block, re.S)
        if heads:
            heading = _plain(heads[-1])     # Welsh in the left column, English in the right
            heading = re.sub(r"^\d+\.\s*", "", heading).strip() or heading
            current = None
            continue
        if "agendaSubHeading" in block:
            current = None
            continue
        texts = [_plain(t) for t in re.findall(r'class="contribContainer[^"]*">(.*?)</div>', block, re.S)
                 if "contributeTypeI" not in t and "contributeTypeV" not in t]
        texts = [t for t in texts if t]
        who = re.search(r'class="memberName">(.*?)</span>.*?mgUserInfo\.aspx\?UID=(\d+)', block, re.S)
        if not who:
            # 15 December 2026: a long speech runs on over several unnamed paragraphs, each its own
            # contribution; the chair's name carries no UID, so a chair's run-on stays left out.
            if re.search(r'class="memberName">', block):
                current = None
            elif current is not None and texts:
                text = min(texts, key=lambda t: len(_WELSH.findall(t)) / max(1, len(t.split())))
                k, uid, name, head, body = out[current]
                out[current] = (k, uid, name, head, body + "\n\n" + text)
            continue
        if not texts:
            continue
        n += 1
        name = _plain(who.group(1))
        job = re.search(r'class="memberJob">(.*?)</span>', block, re.S)
        if _HTML_CHAIR.search(name) or (job and _HTML_CHAIR.search(_plain(job.group(1)))):
            current = None
            continue
        text = min(texts, key=lambda t: len(_WELSH.findall(t)) / max(1, len(t.split())))
        out.append((n, who.group(2), name, heading, text))
        current = len(out) - 1
    return day, out


def aspx_pass(conn, client, tax, wl, now, started, budget, gaps):
    """The Record pages of 2014-16: (pages read, speeches stored)."""
    pages = {}
    for prefix in ASPX_PREFIXES:
        q = urllib.parse.urlencode([("url", prefix), ("matchType", "prefix"), ("filter", "statuscode:200"),
                                    ("fl", "timestamp,original")])
        try:
            for k, v in parse_aspx_cdx(client.get_text(CDX + "?" + q, FEED, "wayback-cdx-rop-aspx-" +
                                                       prefix.split("/")[0], timeout=300)).items():
                pages.setdefault(k, []).extend(v)
        except FetchError as exc:
            gaps.append("aspx index {0}: {1}".format(prefix, str(exc)[:120]))
    pages = {k: sorted(set(v), reverse=True) for k, v in pages.items() if int(k) < 3600}
    held = {r[0].split("-")[0][3:] for r in conn.execute("SELECT key FROM sd_events WHERE key LIKE 'sdx%'")}
    if os.environ.get("SD_WAYBACK_REDO") == "1":
        held = set()
    todo = sorted((p for p in pages if p not in held), key=int, reverse=True)
    print("sd-speeches-wayback: {0} archived 2014-16 Record page(s), {1} to read".format(len(pages), len(todo)))
    read, ours, err = 0, 0, None
    for mid in todo:
        if time.monotonic() - started > budget:
            gaps.append("budget")
            break
        page = None
        for ts, url in pages[mid][:3]:
            try:
                page = client.get_text(RAW.format(ts=ts, url=url), FEED, "rop-aspx-" + mid, timeout=180)
                break
            except FetchError as exc:
                err = exc
        if page is None:
            gaps.append(mid)
            print("  [gap] {0}: Record meeting {1}: {2}".format(FEED, mid, str(err)[:120]))
            continue
        day, speeches = parse_rop_aspx(page)
        if not day:
            continue
        read += 1
        if not (FLOOR <= day <= CEILING):
            continue
        for n, uid, name, heading, body in speeches:
            matches = filt.match_passages(tax, wl, body, title=heading or "")
            if not matches:
                continue
            areas, terms, excerpt = filt.aggregate_passages(matches)
            if not areas:
                continue
            ours += 1
            conn.execute(
                "INSERT INTO sd_events (key, member_id, member_name, dated, heading, areas, matched_terms, "
                "excerpt, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?) ON CONFLICT(key) DO UPDATE SET "
                "areas=excluded.areas, matched_terms=excluded.matched_terms, excerpt=excluded.excerpt, "
                "last_seen=excluded.last_seen",
                ("sdx{0}-{1}".format(mid, n), uid, name, day, heading, json.dumps(areas), json.dumps(terms),
                 excerpt, now, now))
        conn.commit()
    return read, ours


if __name__ == "__main__":
    sys.exit(main())
