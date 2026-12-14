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

from src import db, filter as filt  # noqa: E402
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


def parse_rop_html(page):
    """(date, [(n, speaker, heading, english text)]) of a Record web page, chair left out."""
    day = html_date(page)
    out, heading, n = [], None, 0
    tokens = re.split(r"(<h2[^>]*>.*?</h2>|<tr[^>]*>.*?</tr>)", page, flags=re.S | re.I)
    for tok in tokens:
        if tok[:3].lower() == "<h2":
            heading = _english_of(re.sub(r"^<h2[^>]*>|</h2>$", "", tok, flags=re.I)) or heading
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
            continue
        name, text = min(said, key=lambda st: len(_WELSH.findall(st[1])) / max(1, len(st[1].split())))
        n += 1
        name = re.sub(r"^\d+\.\s*", "", name)      # "1. Lord Elis-Thomas": the question number
        if not text or _HTML_CHAIR.search(name):
            continue
        out.append((n, name, heading, text))
    return day, out


def name_index(conn):
    """{lowercase name: member id} of every speaker the Senedd tables name."""
    idx = {}
    for mid, name in conn.execute("SELECT DISTINCT member_id, member_name FROM sd_events "
                                  "WHERE member_id <> '' AND member_name <> ''"):
        idx.setdefault(name.lower().strip(), mid)
    return idx


def resolve_name(name, idx, titles):
    """The member id of a speaker's name, or None. `titles` remembers 'The First Minister'
    once the page has said 'The First Minister (Carwyn Jones)'."""
    m = re.match(r"^(.*?)\s*\(([^()]+)\)\s*$", name)
    if m:
        titles[m.group(1).strip().lower()] = m.group(2).strip()
        name = m.group(2).strip()
    name = titles.get(name.lower(), name)
    low = re.sub(r"^(lord|the rt hon|dr)\s+", "", name.lower()).strip()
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
    print("sd-speeches-wayback: {0} sitting(s) read, {1} speech(es) on our ground; {2} gap(s)".format(
        read, ours, len(gaps)))
    conn.close()
    if gaps and not args.gaps_ok:
        return 3 if read else 1
    return 0

def html_pass(conn, client, tax, wl, now, started, budget, gaps):
    """The Record web pages of 2011 to 2013: (pages read, speeches stored, unplaced)."""
    q = urllib.parse.urlencode([("url", HTML_PREFIX), ("matchType", "prefix"), ("filter", "statuscode:200"),
                                ("fl", "timestamp,original")])
    try:
        pages = parse_html_cdx(client.get_text(CDX + "?" + q, FEED, "wayback-cdx-rop-html", timeout=300))
    except FetchError as exc:
        gaps.append("html index: {0}".format(str(exc)[:120]))
        return 0, 0, 0
    held = {r[0].split("-")[0][3:] for r in conn.execute("SELECT key FROM sd_events WHERE key LIKE 'sdh%'")}
    todo = sorted((p for p in pages if p not in held), key=int, reverse=True)
    print("sd-speeches-wayback: {0} archived Record page(s), {1} to read".format(len(pages), len(todo)))
    idx, read, ours, unplaced = name_index(conn), 0, 0, 0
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
    return read, ours, unplaced


if __name__ == "__main__":
    sys.exit(main())
