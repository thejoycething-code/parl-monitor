"""Members' political ad spend, from Google's political ads transparency data (24 November 2026).

    from src import ad_spend
    entries = ad_spend.zip_directory(tail_bytes)                 # {name: (offset, csize, method)}
    rows = ad_spend.read_csv(entry_bytes)                         # [dict]
    linked = ad_spend.us_links(legislators, ccl_texts)            # {committee id: bioguide}
    ad_spend.summary(conn, "us", "S001214")                       # for a profile

    python3 tools/pull_ad_spend.py            # the weekly step (jobs/us-weekly.sh)

Chris, 24 November 2026: "members' political ad spend". Meta's Ad Library
(tools/mp_ads.py) waits on a token; Google publishes its political ads
report as open data with no key: one zip, google-political-ads-transparency-
bundle.zip on storage.googleapis.com (about 300 MB, updated weekly). Only two
of its files are needed and the zip's own directory says where each lies, so
the reader asks for those byte ranges alone (about 3.5 MB a week):

  * google-political-ads-advertiser-stats.csv: every advertiser verified for
    election ads, its regions, its public IDs ("FEC ID C00..." in the US) and
    its total spend since 2018 in each currency;
  * google-political-ads-advertiser-weekly-spend.csv: each advertiser's spend
    week by week, for the last RECENT_DAYS.

WHO IS A MEMBER'S ADVERTISER. Never a name guess in the US: an advertiser is
a member's when one of its FEC IDs is a committee the FEC links to the
member's candidacy (the FEC's candidate-committee linkage file, ccl<yy>.zip,
keyed on the candidate IDs congress-legislators lists for each member).
Elsewhere (not yet built) the only link would be the name, and a page that
shows one would say so.

Stored in ad_spend, one row per member and advertiser. Spend is the
advertiser's own total as Google reports it, in each currency it paid in,
never converted. Read-only on the network beyond those files; no AI, no key.
"""

from __future__ import annotations

import csv
import datetime
import io
import json
import re
import struct
import zlib

BUNDLE = "https://storage.googleapis.com/political-csv/google-political-ads-transparency-bundle.zip"
STATS = "google-political-ads-advertiser-stats.csv"
WEEKLY = "google-political-ads-advertiser-weekly-spend.csv"
TAIL = 65536                         # the zip's directory sits in its last few KB
RECENT_DAYS = 90
ADVERTISER_URL = "https://adstransparency.google.com/advertiser/{0}?region={1}&topic=political"
SOURCE = "google"
FEC_ID = re.compile(r"FEC ID (C\d{8})")




def ensure(conn):
    from src import db
    conn.execute(db.AD_SPEND_SQL)


# --- the zip, by ranges ---------------------------------------------------------------

def zip_directory(tail):
    """{name: (local header offset, compressed size, method)} from the zip's last bytes. The central
    directory ends where the end record begins, so where `tail` sits in the file follows from the
    record's own offset; raises ValueError when the directory is not all in `tail`."""
    i = tail.rfind(b"PK\x05\x06")
    if i < 0:
        raise ValueError("no end of central directory in the last {0} bytes".format(len(tail)))
    n = struct.unpack("<H", tail[i + 10:i + 12])[0]
    size, offset = struct.unpack("<II", tail[i + 12:i + 20])
    p = i - size
    if p < 0:
        raise ValueError("the central directory starts before the bytes read")
    out = {}
    for _ in range(n):
        if tail[p:p + 4] != b"PK\x01\x02":
            raise ValueError("bad central directory entry")
        method = struct.unpack("<H", tail[p + 10:p + 12])[0]
        csize = struct.unpack("<I", tail[p + 20:p + 24])[0]
        fl, el, cl = struct.unpack("<HHH", tail[p + 28:p + 34])
        local = struct.unpack("<I", tail[p + 42:p + 46])[0]
        out[tail[p + 46:p + 46 + fl].decode("utf-8")] = (local, csize, method)
        p += 46 + fl + el + cl
    return out


def entry_range(entry):
    """(first, last) byte to ask for one entry: its local header (30 bytes plus a name and extra field of
    at most 64 KB each, generous by far for these files) and its data."""
    local, csize, _m = entry
    return local, local + 30 + 1024 + csize


def inflate(raw):
    """The entry's bytes from a range starting at its local header."""
    if raw[:4] != b"PK\x03\x04":
        raise ValueError("not a local file header")
    method = struct.unpack("<H", raw[8:10])[0]
    fl, el = struct.unpack("<HH", raw[26:30])
    body = raw[30 + fl + el:]
    if method == 0:
        return body
    if method != 8:
        raise ValueError("compression method {0} not read".format(method))
    return zlib.decompressobj(-15).decompress(body)


def read_csv(data):
    return list(csv.DictReader(io.StringIO(data.decode("utf-8", "replace"))))


# --- whose advertiser -------------------------------------------------------------------

def us_links(legislators, ccl_texts):
    """{committee id: bioguide}: every committee the FEC links to a candidate ID congress-legislators
    gives a member. `ccl_texts`: the FEC's ccl<yy>.txt files (CAND_ID|..|..|CMTE_ID|..)."""
    cand = {}
    for m in legislators or []:
        bio = (m.get("id") or {}).get("bioguide")
        for f in (m.get("id") or {}).get("fec") or []:
            if bio:
                cand[f] = bio
    out = {}
    for text in ccl_texts:
        for line in text.splitlines():
            f = line.split("|")
            if len(f) >= 4 and f[0] in cand and re.match(r"C\d{8}$", f[3]):
                out[f[3]] = cand[f[0]]
    return out


def spend_of(row):
    """{"USD": 4100, ...} from a CSV row's Spend_* columns, nonzero only."""
    out = {}
    for k, v in row.items():
        if k and k.startswith("Spend_") and v not in (None, "", "0"):
            try:
                n = int(float(v))
            except ValueError:
                continue
            if n:
                out[k[6:]] = n
    return out


def us_matches(stats, links):
    """[(bioguide, row, committee)] for advertisers whose FEC IDs are a member's committees."""
    out = []
    for row in stats:
        for cid in FEC_ID.findall(row.get("Public_IDs_List") or ""):
            if cid in links:
                out.append((links[cid], row, cid))
                break
    return out


def recent_spend(weekly, ids, today, days=RECENT_DAYS):
    """{advertiser id: ({"USD": n}, latest week)} over the weeks starting in the last `days`."""
    since = (today - datetime.timedelta(days=days)).isoformat()
    out = {}
    for row in weekly:
        aid = row.get("Advertiser_ID")
        if aid not in ids:
            continue
        week = row.get("Week_Start_Date") or ""
        spent = spend_of(row)
        if not spent:
            continue
        total, last = out.get(aid, ({}, ""))
        if week >= since:
            for k, v in spent.items():
                total[k] = total.get(k, 0) + v
        out[aid] = (total, max(last, week))
    return out


def store(conn, cc, matches, recent, today, region="US"):
    ensure(conn)
    t = today.isoformat() if hasattr(today, "isoformat") else str(today)
    for key, row, cid in matches:
        aid = row["Advertiser_ID"]
        rec, last = recent.get(aid, ({}, ""))
        conn.execute(
            "INSERT INTO ad_spend (cc, member_key, source, advertiser_id, advertiser, how, regions, creatives, spend, "
            "recent, last_week, url, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(cc, member_key, source, advertiser_id) DO UPDATE SET advertiser=excluded.advertiser, "
            "how=excluded.how, regions=excluded.regions, creatives=excluded.creatives, spend=excluded.spend, "
            "recent=excluded.recent, last_week=excluded.last_week, url=excluded.url, last_seen=excluded.last_seen",
            (cc, key, SOURCE, aid, row.get("Advertiser_Name"), "fec-committee " + cid, row.get("Regions"),
             int(row.get("Total_Creatives") or 0), json.dumps(spend_of(row), sort_keys=True),
             json.dumps(rec, sort_keys=True), last or None, ADVERTISER_URL.format(aid, region), t, t))
    return len(matches)


# --- for the pages ----------------------------------------------------------------------

def _money(spend):
    parts = []
    for cur, n in sorted((spend or {}).items(), key=lambda kv: -kv[1]):
        parts.append("${0:,}".format(n) if cur == "USD" else "{0:,} {1}".format(n, cur))
    return ", ".join(parts) or "nothing"


def summary(conn, cc, key):
    """{"advertisers": [(name, spend, recent, last_week, url)], "total": str, "recent": str} or None."""
    try:
        rows = conn.execute("SELECT advertiser, spend, recent, last_week, url FROM ad_spend WHERE cc = ? AND "
                            "member_key = ? AND source = ? ORDER BY advertiser", (cc, str(key), SOURCE)).fetchall()
    except Exception:                                       # noqa: BLE001 (no table yet)
        return None
    if not rows:
        return None
    total, recent, ads = {}, {}, []
    for name, spend, rec, last, url in rows:
        s, r = json.loads(spend or "{}"), json.loads(rec or "{}")
        for d, src in ((total, s), (recent, r)):
            for k, v in src.items():
                d[k] = d.get(k, 0) + v
        ads.append((name, _money(s), _money(r), last, url))
    return {"advertisers": ads, "total": _money(total), "recent": _money(recent)}


def lines(s, days=RECENT_DAYS):
    """Markdown lines for a profile."""
    if not s:
        return []
    out = ["- Election ads on Google and YouTube: {0} in all since 2018, {1} in the last {2} days (Google's "
           "political ads report; committees the FEC links to the member).".format(s["total"], s["recent"], days)]
    for name, spend, _rec, last, url in s["advertisers"]:
        out.append("- {0}: {1}{2} ({3})".format(name, spend, ", latest week {0}".format(last) if last else "", url))
    return out
