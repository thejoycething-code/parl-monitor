#!/usr/bin/env python3
"""ACT Legislative Assembly divisions 2010 on from the Wayback Machine's
copies of the Assembly's daily Hansard PDFs (16 December 2026, the gap push:
aus_divisions held ACT divisions for 2026 only).

www.hansard.act.gov.au and www.parliament.act.gov.au answer the Mac Mini an
Azure Application Gateway 403 (16 December 2026), so the history read
(act-since-2010) listed nothing. That refusal is not got round: only
web.archive.org is asked, as for Tasmania (tools/au_tas_wayback.py, Chris's
2 December approval of Wayback copies), never an ACT Assembly host.

The CDX index lists the archived day PDFs under /hansard/<n>th-assembly/
<year>/PDF/ (P20220208.pdf, 20220208.pdf, tP260924.pdf proofs; a final
outranks its proof for a day). Each is read once, from its newest capture
that serves, through the raw (id_) form, with the weekly reader's own parser
(src/au_states_votes.act_vote_pages + parse_act) and stored as it stores them
('act:<date>:...' through au_states._store_record), noted in aus_reads as
'act-wayback:<file name>'. A day another route already read keeps its record.

    python3 tools/au_act_wayback.py [--db PATH] [--max-files N] [--budget-seconds S]

Exit 3 when files remain or gaps (the Mini's backfill runs it again), 0 when
every listed file is read. The Mac Mini only: the cloud proxy refuses archive.org.
"""

from __future__ import annotations

import argparse
import datetime
import os
import re
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import au_states_votes as votes, db, drain  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.robots_guard import GuardedClient  # noqa: E402

FEED = "au-act-wayback"
CDX = "https://web.archive.org/cdx/search/cdx"
RAW = "https://web.archive.org/web/{ts}id_/{url}"
THROTTLE_S = 5.0
MAX_FILES = 150
MAX_CAPTURES = 3
PREFIX = "www.hansard.act.gov.au/hansard/"
PDF_NAME = re.compile(r"^(t?)P?(\d{8}|\d{6})\.pdf$", re.I)
CHAMBER = "Legislative Assembly"
SINCE = "2010-01-01"


def parse_cdx(text):
    out = []
    for line in (text or "").splitlines():
        parts = line.split()
        if len(parts) >= 2 and re.match(r"^\d{14}$", parts[0]):
            out.append((parts[0], parts[1]))
    return out


def candidates(rows, since=SINCE):
    """{date: {date, name, proof, ts, url, captures}}: one day PDF per sitting
    day, the final over the proof, each with its captures newest first."""
    out = {}
    for ts, url in rows:
        path = urllib.parse.urlsplit(url).path
        if "/pdf/" not in path.lower():
            continue
        name = urllib.parse.unquote(path.rsplit("/", 1)[-1])
        m = PDF_NAME.match(name)
        if not m:
            continue
        ymd = m.group(2) if len(m.group(2)) == 8 else "20" + m.group(2)
        date = "{0}-{1}-{2}".format(ymd[:4], ymd[4:6], ymd[6:8])
        try:
            datetime.date.fromisoformat(date)
        except ValueError:
            continue
        if date < since:
            continue
        proof = bool(m.group(1))
        cur = out.get(date)
        if cur and cur["proof"] < proof:
            continue                       # a final already listed for the day
        if cur and cur["proof"] == proof and cur["name"].lower() == name.lower():
            cur["captures"].append((ts, url))
            if ts > cur["ts"]:
                cur.update(ts=ts, url=url)
            continue
        if cur and cur["proof"] == proof and ts <= cur["ts"]:
            continue
        out[date] = {"date": date, "name": name, "proof": proof, "ts": ts, "url": url,
                     "captures": [(ts, url)]}
    for item in out.values():
        item["captures"] = sorted(set(item["captures"]), reverse=True)
    return out


def read_files(conn):
    return {r[0][len("act-wayback:"):].lower() for r in conn.execute(
        "SELECT source FROM aus_reads WHERE source LIKE 'act-wayback:%'")}


def done_days(conn):
    return {d for d, t in conn.execute(
        "SELECT date, toc_id FROM aus_hansard_days WHERE state='act' AND chamber=?", (CHAMBER,)) if t}


def note(conn, key, today, n, status):
    conn.execute("INSERT INTO aus_reads (source, last_seen, items, status) VALUES (?,?,?,?) "
                 "ON CONFLICT(source) DO UPDATE SET last_seen=excluded.last_seen, items=excluded.items, "
                 "status=excluded.status", ("act-wayback:" + key, today, n, status))
    conn.commit()


def fetch(client, item, tries=MAX_CAPTURES):
    caps = item.get("captures") or [(item["ts"], item["url"])]
    slug = "act-wayback-" + re.sub(r"[^A-Za-z0-9.-]+", "-", item["name"])
    err = None
    for ts, url in caps[:tries] + caps[:1]:
        try:
            raw = client.get_bytes(RAW.format(ts=ts, url=url), FEED, slug, archive=False)
        except FetchError as e:
            err = e
            continue
        item.update(ts=ts, url=url)
        return raw
    raise err


def divisions(raw):
    from src.prov_fetch import pdf_rows, pdf_text
    pages = pdf_text(raw).split("\n=====PAGE\n")
    sel = votes.act_vote_pages(pages)
    divs = votes.parse_act(pdf_rows(raw, pages=sel), sel) if sel else []
    return mend_sides(divs, raw)


def _sides(d):
    return sum(v[1] == "aye" for v in d["votes"]), sum(v[1] == "no" for v in d["votes"])


def mend_sides(divs, raw, layout=None):
    """Divisions whose lists do not fit their counts are read again from
    `pdftotext -layout` (2010: overlapping fragments put names on the wrong
    side). A list from the laid-out text is kept when no side runs over its
    count and it names more members than the first reading kept right."""
    bad = [d for d in divs if _sides(d) != (d["ayes"], d["noes"])]
    if not bad:
        return divs
    try:
        if layout is None:
            import au_states as st
            layout = st._pdftotext_layout(raw)
        other = votes.parse_act_layout(layout)
    except Exception:  # no poppler here, or it could not read the file
        return divs
    if len(other) != len(divs):
        return divs
    for d, o in zip(divs, other):
        if _sides(d) == (d["ayes"], d["noes"]) or (o["ayes"], o["noes"]) != (d["ayes"], d["noes"]):
            continue
        a, n = _sides(o)
        da, dn = _sides(d)
        kept = len(d["votes"]) if da <= d["ayes"] and dn <= d["noes"] else 0
        if a <= d["ayes"] and n <= d["noes"] and a + n > kept:
            d["votes"] = o["votes"]
    return divs


def read_one(conn, client, tax, item, today):
    import au_states as st
    if item["date"] in done_days(conn):
        return "held", 0, 0
    raw = fetch(client, item)
    divs = divisions(raw)
    ours = st._store_record(conn, tax, "act", item["date"], CHAMBER, divs, item["url"], today,
                            "wayback {0} {1}".format(item["ts"], item["name"]))
    return READ_OK, len(divs), ours


def make_client(raw_dir=None):
    client = HttpClient(raw_dir=raw_dir or os.path.join(ROOT, "data", "raw"), throttle=THROTTLE_S)
    client.set_host_throttle("web.archive.org", THROTTLE_S)
    return GuardedClient(client, FEED)


# The reader that stops at full lists and reads names only (18 December
# 2026) notes its reads "ok2". Every run forgets the days the first reader
# noted "ok" (a run of it may save after this reader's first run), so they
# are read again, and drops votes keyed on text that is not a member's name.
READ_OK = "ok8"  # ok8: 'A yes' heads, letter-spaced surnames, sides from the laid-out text (22 December 2026); ok3: initials kept; ok4: two columns run together split; ok5: column cut fits the ayes count; ok6: one-fragment rows by column lengths (18 December 2026); ok7: 'Noe' + 's' fragments joined (20 December 2026)


def _note_date(name):
    m = re.search(r"(\d{6,8})", name or "")
    if not m:
        return None
    ymd = m.group(1) if len(m.group(1)) == 8 else "20" + m.group(1)
    return "{0}-{1}-{2}".format(ymd[:4], ymd[4:6], ymd[6:8])


def mend_first_reader(conn, today):
    """Forget the first reader's days and drop its non-name votes; the
    number of non-name keys dropped."""
    old = [src for (src,) in conn.execute("SELECT source FROM aus_reads WHERE source LIKE 'act-wayback:%' "
                                          "AND status='ok'")]
    for src in old:
        date = _note_date(src[len("act-wayback:"):])
        if date:
            conn.execute("DELETE FROM aus_hansard_days WHERE state='act' AND date=? AND toc_id LIKE 'wayback %'",
                         (date,))
        conn.execute("DELETE FROM aus_reads WHERE source=?", (src,))
    # Days read before the initials fix ('Miss C Burch' was dropped; noted
    # ok2) whose lists do not add up: forget them so they are read again.
    short = {d for (d,) in conn.execute(
        "SELECT DISTINCT h.date FROM aus_hansard_days h JOIN aus_divisions d ON d.state=h.state AND d.date=h.date "
        "WHERE h.state='act' AND h.toc_id LIKE 'wayback %' "
        "AND ((SELECT COUNT(*) FROM aus_votes v WHERE v.division_key=d.division_key AND v.vote IN ('aye', 'no')) "
        "!= COALESCE(d.ayes, 0) + COALESCE(d.noes, 0) "
        # or a side longer than its count (2010: names on the wrong side, the total right)
        "OR (SELECT COUNT(*) FROM aus_votes v WHERE v.division_key=d.division_key AND v.vote='aye') > d.ayes "
        "OR (SELECT COUNT(*) FROM aus_votes v WHERE v.division_key=d.division_key AND v.vote='no') > d.noes)")}
    if short:
        for (src,) in conn.execute("SELECT source FROM aus_reads WHERE source LIKE 'act-wayback:%' "
                                   "AND status IN ('ok2', 'ok3', 'ok4', 'ok5', 'ok6', 'ok7')").fetchall():
            d = _note_date(src[len("act-wayback:"):])
            if d in short:
                conn.execute("DELETE FROM aus_reads WHERE source=?", (src,))
                conn.execute("DELETE FROM aus_hansard_days WHERE state='act' AND date=? AND toc_id LIKE 'wayback %'",
                             (d,))
    junk = [k for k, n in conn.execute("SELECT member_key, name FROM aus_members WHERE state='act' "
                                       "AND member_key LIKE 'act:name:%'") if not votes.act_is_name(n)]
    for k in junk:
        conn.execute("DELETE FROM aus_votes WHERE member_key=?", (k,))
        conn.execute("DELETE FROM aus_members WHERE member_key=?", (k,))
    conn.commit()
    return len(junk)


def run(conn, client, tax, today, budget, max_files):
    import au_states as st
    q = urllib.parse.urlencode([("url", PREFIX), ("matchType", "prefix"), ("filter", "statuscode:200"),
                                ("filter", r"original:.*/[Pp][Dd][Ff]/t?P?\d{6,8}\.pdf"),
                                ("fl", "timestamp,original")])
    try:
        rows = parse_cdx(client.get_text(CDX + "?" + q, FEED, "act-wayback-cdx"))
    except FetchError as e:
        st._gap(conn, today, "ACT Wayback index: {0}".format(st._cause(e)))
        return None
    mend_first_reader(conn, today)
    todo = candidates(rows)
    seen = read_files(conn)
    left = sorted((d for d in todo if todo[d]["name"].lower() not in seen), reverse=True)
    stats = {"files": len(todo), "read": 0, "divisions": 0, "ours": 0, "held": 0, "gaps": 0}
    for date in left[:max_files]:
        item = todo[date]
        if budget.exhausted():
            break
        try:
            status, n, ours = read_one(conn, client, tax, item, today)
        except FetchError as e:
            st._gap(conn, today, "ACT Wayback {0}: {1}".format(item["name"], st._cause(e)))
            stats["gaps"] += 1
            continue
        except Exception as e:                                  # noqa: BLE001
            st._gap(conn, today, "ACT Wayback {0}: unreadable ({1})".format(item["name"], str(e)[:80]))
            note(conn, item["name"].lower(), today, 0, "unreadable")
            stats["gaps"] += 1
            continue
        note(conn, item["name"].lower(), today, n, status)
        stats["read"] += 1
        stats["divisions"] += n
        stats["ours"] += ours
        stats["held"] += status == "held"
    stats["left"] = len(left) - stats["read"] - stats["gaps"]
    stats["folded"] = st.mend_act_names(conn)
    return stats


def main(argv=None):
    import au_states as st
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--max-files", type=int, default=MAX_FILES)
    ap.add_argument("--budget-seconds", type=float, default=drain.DEFAULT_S)
    ap.add_argument("--raw-dir")
    ap.add_argument("--date")
    args = ap.parse_args(argv)
    today = args.date or datetime.date.today().isoformat()
    conn = db.init_db(db.connect(args.db))
    from src import au_states_store
    au_states_store.ensure_schema(conn)
    stats = run(conn, make_client(args.raw_dir), st.load_taxonomy(None), today,
                drain.Budget(args.budget_seconds), args.max_files)
    conn.commit()
    conn.close()
    if stats is None:
        return 3
    print("au-act-wayback: {files} archived day records listed; {read} read this run ({held} days already "
          "held), {divisions} divisions stored, {ours} on our ground; {gaps} gap(s); {left} left".format(**stats))
    return 3 if stats["left"] > 0 or stats["gaps"] else 0


if __name__ == "__main__":
    sys.exit(main())
