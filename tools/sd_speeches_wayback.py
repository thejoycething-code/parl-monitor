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
    print("sd-speeches-wayback: {0} sitting(s) read, {1} speech(es) on our ground; {2} gap(s)".format(
        read, ours, len(gaps)))
    conn.close()
    if gaps and not args.gaps_ok:
        return 3 if read else 1
    return 0
if __name__ == "__main__":
    sys.exit(main())
