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

BY NAME ELSEWHERE (25 November 2026: Chris, "do all three"). Google's report
covers Brazil, Argentina, Australia, Chile, Mexico and the UK among our
countries (and India, Israel, Taiwan, New Zealand and South Africa, which we
do not monitor); there it gives no public ID, so the only link is the name.
`named_matches` is strict: the advertiser's name, less an election label
('ELEICAO 2022 ... DEPUTADO FEDERAL') and titles ('The Hon.', 'MP',
'Senador'), must be EXACTLY one member's name word for word (any order),
unique on the country's roster; Brazil's candidate accounts, which print
the legal full name, may instead hold every word of the member's name
(two or more) when that member is the only one and the account names the
member's own chamber ('DEPUTADO FEDERAL' for the Câmara, 'SENADOR'). `how` says 'name ...' and
every page that shows such a row says it was matched by name.

FEC MEDIA SPEND (source "fec", 24 November 2026). Google is one platform;
the FEC holds what a member's own campaign spent on advertising of every kind
(television, radio, mail, digital): the by-purpose totals of each principal or
authorised committee's disbursements (Schedule B), category ADVERTISING, per
two-year cycle, from the FEC's API with the repo's api.data.gov key (sent as a
header, never in a URL). One row per member, committee and cycle.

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


CAMPAIGN_DESIGNATIONS = ("P", "A")     # principal and authorised committees; never joint fundraising or leadership PACs
FEC_BY_PURPOSE = "https://api.open.fec.gov/v1/schedules/schedule_b/by_purpose/?committee_id={0}&cycle={1}&per_page=20"
FEC_COMMITTEE_URL = "https://www.fec.gov/data/committee/{0}/?cycle={1}&tab=spending"
FEC = "fec"


def us_campaign_committees(legislators, ccl_texts):
    """{committee id: bioguide} for members' principal and authorised campaign committees only."""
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
            if (len(f) >= 6 and f[0] in cand and re.match(r"C\d{8}$", f[3])
                    and f[5] in CAMPAIGN_DESIGNATIONS):
                out[f[3]] = cand[f[0]]
    return out


def advertising_of(by_purpose):
    """(total, count) of the ADVERTISING row in an FEC by_purpose reply, or (0, 0)."""
    for r in (by_purpose or {}).get("results") or []:
        if (r.get("purpose") or "").upper() == "ADVERTISING":
            return int(round(float(r.get("total") or 0))), int(r.get("count") or 0)
    return 0, 0


def store_fec(conn, cc, key, committee, cycle, total, count, today):
    """One member's committee and cycle: advertising disbursements in USD. Upserted, never deleted."""
    ensure(conn)
    t = today.isoformat() if hasattr(today, "isoformat") else str(today)
    conn.execute(
        "INSERT INTO ad_spend (cc, member_key, source, advertiser_id, advertiser, how, regions, creatives, spend, "
        "recent, last_week, url, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
        "ON CONFLICT(cc, member_key, source, advertiser_id) DO UPDATE SET creatives=excluded.creatives, "
        "spend=excluded.spend, last_seen=excluded.last_seen",
        (cc, key, FEC, "{0}/{1}".format(committee, cycle), "{0} ({1} cycle)".format(committee, cycle),
         "fec-committee " + committee, None, count, json.dumps({"USD": total} if total else {}), "{}", None,
         FEC_COMMITTEE_URL.format(committee, cycle), t, t))


def fec_due(conn, committees, cycles, today, every_days=28, limit=200):
    """[(committee, cycle)] to read this run: never read first, then the current cycle's oldest beyond
    `every_days`; a closed cycle is read once. At most `limit` (api.data.gov allows 1,000 an hour)."""
    ensure(conn)
    t = today.isoformat() if hasattr(today, "isoformat") else str(today)
    seen = {r[0]: r[1] for r in conn.execute("SELECT advertiser_id, last_seen FROM ad_spend WHERE source = ?", (FEC,))}
    stale = (today - datetime.timedelta(days=every_days)).isoformat()
    current = max(cycles) if cycles else None
    fresh, old = [], []
    for cid in sorted(committees):
        for cyc in cycles:
            last = seen.get("{0}/{1}".format(cid, cyc))
            if last is None:
                fresh.append((cid, cyc))
            elif cyc == current and last < stale and last != t:
                old.append((last, cid, cyc))
    return (fresh + [(c, y) for _l, c, y in sorted(old)])[:limit]


def fec_summary(conn, cc, key):
    """{"cycles": [(cycle, "$n", [(committee, url)])], "total": "$n"} or None."""
    try:
        rows = conn.execute("SELECT advertiser_id, spend, url FROM ad_spend WHERE cc = ? AND member_key = ? AND "
                            "source = ? ORDER BY advertiser_id", (cc, str(key), FEC)).fetchall()
    except Exception:                                       # noqa: BLE001
        return None
    by, total = {}, 0
    for aid, spend, url in rows:
        n = json.loads(spend or "{}").get("USD", 0)
        if not n:
            continue
        cid, cyc = aid.split("/", 1)
        b = by.setdefault(cyc, [0, []])
        b[0] += n
        b[1].append((cid, url))
        total += n
    if not by:
        return None
    return {"cycles": [(c, _money({"USD": by[c][0]}), by[c][1]) for c in sorted(by, reverse=True)],
            "total": _money({"USD": total})}


def fec_lines(s):
    if not s:
        return []
    out = ["- Campaign advertising (FEC): {0} across {1} cycle(s), the member's own campaign committees' "
           "disbursements filed as advertising (every medium).".format(s["total"], len(s["cycles"]))]
    for cyc, money, cmtes in s["cycles"]:
        out.append("- {0} cycle: {1} ({2})".format(cyc, money, ", ".join("[{0}]({1})".format(c, u) for c, u in cmtes)))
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


# Google's region -> our country code, where we monitor the country.
NAMED_REGIONS = {"BR": "br", "AR": "ar", "AU": "au", "CL": "cl", "MX": "mx", "GB": "uk"}
BR_FEDERAL = re.compile(r"\bDEPUTAD[OA]\s+FEDERAL\s*$", re.I)
BR_SENATE = re.compile(r"\bSENADOR[A]?\s*$", re.I)
ELECTION_LABEL = re.compile(r"^\s*ELEI[CÇ][AÃ]O\s+\d{4}\s+", re.I)
OFFICE_WORDS = {"deputado", "deputada", "federal", "estadual", "distrital", "senador", "senadora",
                "vereador", "vereadora", "prefeito", "prefeita", "governador", "governadora",
                "vice", "the", "hon", "mp", "mla", "mlc", "mhr", "senator", "dr", "diputado",
                "diputada", "dip", "sen", "candidato", "candidata", "oam", "am", "ao", "obe", "mbe",
                "cbe", "kc", "qc"}
ORG_WORDS = {"partido", "party", "ltd", "limited", "pty", "srl", "sa", "ltda", "eireli", "me",
             "comunicacion", "comunicacao", "news", "media", "group", "inc", "council", "union",
             "frente", "movimiento", "movimento", "coligacao", "federacao", "alianza", "liberal",
             "labor", "labour", "green", "greens", "nacional", "national"}


def name_words(text):
    """The folded words of a printed name, election labels and titles dropped."""
    from src.noise import fold
    t = ELECTION_LABEL.sub("", text or "")
    words = re.sub(r"[^a-z ]", " ", fold(t).replace("-", " ")).split()
    return frozenset(w for w in words if w not in OFFICE_WORDS and len(w) > 1)


def named_matches(stats, rosters):
    """[(cc, member key, row, cleaned name)]: advertisers matched to a member by
    name alone (see BY NAME ELSEWHERE). `rosters`: {cc: [(key, name)]}."""
    index = {}
    for cc, members in rosters.items():
        by = {}
        for key, name in members:
            w = name_words(name)
            if len(w) >= 2:
                by.setdefault(w, set()).add(str(key))
        index[cc] = by
    out = []
    for row in stats:
        if FEC_ID.search(row.get("Public_IDs_List") or ""):
            continue
        name = row.get("Advertiser_Name") or ""
        words = name_words(name)
        if len(words) < 2 or words & ORG_WORDS:
            continue
        for region in (row.get("Regions") or "").split(","):
            cc = NAMED_REGIONS.get(region.strip())
            if not cc or cc not in index:
                continue
            exact = index[cc].get(words, set())
            hits = exact
            if not hits and cc == "br" and ELECTION_LABEL.search(name):
                # A candidate account for the member's own chamber only:
                # 'DEPUTADO FEDERAL' for the Câmara, 'SENADOR' for the Senado.
                chamber = ("camara-" if BR_FEDERAL.search(name) else
                           "senado-" if BR_SENATE.search(name) else None)
                within = [keys for w, keys in index[cc].items() if w <= words
                          and chamber and all(k.startswith(chamber) for k in keys)]
                hits = set().union(*within) if len(within) == 1 else set()
            if len(hits) == 1:
                out.append((cc, next(iter(hits)), row, " ".join(sorted(words))))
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


def store(conn, cc, matches, recent, today, region="US", how=lambda cid: "fec-committee " + cid):
    """`matches`: [(member key, row, what links them)]; `how` words the link."""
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
            (cc, key, SOURCE, aid, row.get("Advertiser_Name"), how(cid), row.get("Regions"),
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
        rows = conn.execute("SELECT advertiser, spend, recent, last_week, url, how FROM ad_spend WHERE cc = ? AND "
                            "member_key = ? AND source = ? ORDER BY advertiser", (cc, str(key), SOURCE)).fetchall()
    except Exception:                                       # noqa: BLE001 (no table yet)
        return None
    if not rows:
        return None
    total, recent, ads = {}, {}, []
    by_name = any((r[5] or "").startswith("name ") for r in rows)
    for name, spend, rec, last, url, _how in rows:
        s, r = json.loads(spend or "{}"), json.loads(rec or "{}")
        for d, src in ((total, s), (recent, r)):
            for k, v in src.items():
                d[k] = d.get(k, 0) + v
        ads.append((name, _money(s), _money(r), last, url))
    return {"advertisers": ads, "total": _money(total), "recent": _money(recent), "by_name": by_name}


LINKED_BY = {False: "committees the FEC links to the member",
             True: "an advertiser of the member's exact name, matched by name only: check before relying on it"}


def lines(s, days=RECENT_DAYS):
    """Markdown lines for a profile."""
    if not s:
        return []
    out = ["- Election ads on Google and YouTube: {0} in all since 2018, {1} in the last {2} days (Google's "
           "political ads report; {3}).".format(s["total"], s["recent"], days, LINKED_BY[bool(s.get("by_name"))])]
    for name, spend, _rec, last, url in s["advertisers"]:
        out.append("- {0}: {1}{2} ({3})".format(name, spend, ", latest week {0}".format(last) if last else "", url))
    return out
