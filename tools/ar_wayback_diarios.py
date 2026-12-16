#!/usr/bin/env python3
"""Argentina: the Cámara de Diputados' speeches, from the Wayback Machine's
copies of its Diario de Sesiones (16 December 2026, gaps push under Chris's
"Close gaps for another 2 hours").

THE GAP. ar_speeches held the Senate only: every hcdn.gob.ar host is closed
to us (Cloudflare; AR4: no Claude session and no reader asks an hcdn host).
Chris (5 December 2026): Wayback copies of HCDN pages are allowed, from
web.archive.org only.

THE SOURCE. The Wayback Machine lists about 560 Diario PDFs of periods 128
to 144 (2010 to 2026) under
www4.hcdn.gob.ar/dependencias/dtaquigrafos/diarios/periodo-NNN/ (some
folders spelt 'período-'), named '<period>-<MM>-<DD>.pdf' (often with a
suffix: '-2') or 'diario_<YYYYMMDD><NN>.pdf'. Most sittings appear under
both names: one read per sitting date and meeting. Some captures are cut
short (exactly 1 MiB, no trailer): every capture of a file is tried, the
largest first, until pypdf opens one.

THE TEXT is a versión taquigráfica in the Senate's layout ("SUMARIO", the
numbered items, then "Sr. Apellido.- ..."): tools/ar_chamber.vt_turns reads
it. Speakers are matched to ar_members (chamber 'diputados', any term) by
surname, given names when printed; an ambiguous surname keeps the printed
label and no person id.

Only web.archive.org is asked. Each sitting read is marked in
ar_record_reads ('diputados/<date>/<n>', reader DIARIO_READER), so a run
cut short resumes. Exit 3 is gaps.
"""

from __future__ import annotations

import argparse
import datetime
import io
import os
import re
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import ar_store, chamber_store as cs, db, drain  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

import ar_chamber as ac  # noqa: E402

CC = "ar"
FEED = "ar-wayback-diarios"
CDX = "https://web.archive.org/cdx/search/cdx"
RAW = "https://web.archive.org/web/{ts}id_/{url}"
HOST_PATH = "www4.hcdn.gob.ar/dependencias/dtaquigrafos/diarios/"
FIRST_PERIOD, LAST_PERIOD = 128, 144          # 2010 .. 2026
DIARIO_READER = "dd-1"
THROTTLE_S = 5.0
MAX_CAPTURES = 4
GAPS_EXIT = 3

_PER = re.compile(r"/per(?:i|%C3%AD|í)odo-(\d{3})/", re.I)
_DIARIO = re.compile(r"diario_(\d{4})(\d{2})(\d{2})(\d{1,2})\.pdf$", re.I)
_SHORT = re.compile(r"/(\d{3})-(\d{2})-(\d{2})(?:-(\d{1,2}))?\.pdf$", re.I)


def period_year(period, month):
    """The calendar year of a month in a period: period 128 opens on
    1 March 2010; January and February belong to the next year."""
    year = period + 1882
    return year + 1 if month < 3 else year


def sitting_of(url):
    """(date, meeting) a Diario URL names, or None (names with no date)."""
    path = urllib.parse.unquote(urllib.parse.urlsplit(url).path)
    m = _DIARIO.search(path)
    if m:
        try:
            d = datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            return None
        return d.isoformat(), int(m.group(4))
    m = _SHORT.search(path)
    if m:
        period, month, day = int(m.group(1)), int(m.group(2)), int(m.group(3))
        try:
            d = datetime.date(period_year(period, month), month, day)
        except ValueError:
            return None
        return d.isoformat(), int(m.group(4) or 1)
    return None


def parse_cdx(text):
    """{(date, meeting): [(length, timestamp, original), ...] largest first}."""
    out = {}
    for line in (text or "").splitlines():
        parts = line.split()
        if len(parts) < 3 or not re.match(r"^\d{14}$", parts[0]):
            continue
        ts, url = parts[0], parts[1]
        length = int(parts[2]) if parts[2].isdigit() else 0
        if not url.lower().endswith(".pdf"):
            continue
        per = _PER.search(url)
        if not per or not FIRST_PERIOD <= int(per.group(1)) <= LAST_PERIOD:
            continue
        key = sitting_of(url)
        if key:
            out.setdefault(key, set()).add((length, ts, url))
    return {k: sorted(v, reverse=True) for k, v in out.items()}


def deputies(conn):
    try:
        return [(r[0], r[1], r[2]) for r in conn.execute(
            "SELECT MAX(member_key), name, MAX(bloc) FROM ar_members WHERE chamber='diputados' "
            "GROUP BY name")]
    except Exception:  # noqa: BLE001 - no roster yet
        return []


def opens(data):
    try:
        import logging
        import pypdf
        logging.getLogger("pypdf").setLevel(logging.CRITICAL)
        return len(pypdf.PdfReader(io.BytesIO(data)).pages) > 0
    except Exception:  # noqa: BLE001 - a cut-short capture
        return False


def fetch(client, key, captures, tries=MAX_CAPTURES):
    """(capture, PDF bytes) of the first whole capture, largest first."""
    err = None
    for length, ts, url in captures[:tries]:
        try:
            data = client.get_bytes(RAW.format(ts=ts, url=url), FEED,
                                    "ar-diario-{0}-{1}".format(*key), timeout=180)
        except FetchError as e:
            err = e
            continue
        if data[:5] == b"%PDF-" and opens(data):
            return (ts, url), data
    if err:
        raise err
    raise ValueError("no whole capture (every copy cut short or not a PDF)")


def store(conn, taxes, key, capture, turns, roster, today):
    date, meeting = key
    doc_id = "diputados/{0}/{1}".format(date, meeting)
    url = RAW.format(ts=capture[0], url=capture[1])
    titles, matched, members, chars, keep = {}, 0, 0, 0, []
    for n, t in enumerate(turns, 1):
        if ac.is_chair(t["label"]) or not t["text"]:
            continue
        members += 1
        chars += len(t["text"])
        debate = t["debate"] or "Sesión del {0}".format(date)
        if debate not in titles:
            titles[debate] = cs.classify_title(taxes, debate)
        m = cs.classify_speech(taxes, t["text"], titles[debate])
        if not m:
            continue
        matched += 1
        who = ac.resolve(t["label"], roster)
        sid = "{0}#{1}".format(doc_id, n)
        keep.append(sid)
        cs.store_speech(conn, CC, {
            "speech_id": sid, "doc_id": doc_id, "date": date, "chamber": "Diputados",
            "debate_id": cs.short_id(doc_id, debate), "debate": debate,
            "speaker": who[1] if who else re.sub(r"^Sra?\.\s+", "", t["label"]),
            "party": who[2] if who else None, "role": "member",
            "person_id": who[0] if who else None, "text": t["text"], "url": url,
            "title_areas": titles[debate].areas}, m, today)
    cs.forget_speeches(conn, CC, doc_id, keep)
    cs.mark_read(conn, CC, doc_id, "speeches", date, DIARIO_READER, members, matched, chars, today,
                 "read" if turns else "partial")
    conn.commit()
    return members, matched


def done(conn):
    try:
        return {r[0] for r in conn.execute(
            "SELECT doc_id FROM ar_record_reads WHERE doc_id LIKE 'diputados/%' AND version=? "
            "AND status='read'", (DIARIO_READER,))}
    except Exception:  # noqa: BLE001
        return set()


def gap(conn, today, detail, log=print):
    log("  [gap] {0}: {1}".format(FEED, detail))
    conn.execute("INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?,?,?)", (today, FEED, detail))
    conn.commit()


def make_client(raw_dir=None):
    client = HttpClient(raw_dir=raw_dir or os.path.join(ROOT, "data", "raw"), throttle=THROTTLE_S)
    client.set_host_throttle("web.archive.org", THROTTLE_S)
    return client


def listing(client):
    q = urllib.parse.urlencode([("url", HOST_PATH), ("matchType", "prefix"), ("filter", "statuscode:200"),
                                ("fl", "timestamp,original,length")])
    return parse_cdx(client.get_text(CDX + "?" + q, FEED, "ar-diarios-cdx"))


def run(conn, client, today, budget, max_docs, log=print):
    try:
        listed = listing(client)
    except FetchError as e:
        gap(conn, today, "Wayback index of Diputados Diarios: {0}".format(str(e)[:160]), log)
        return None
    have = done(conn)
    todo = sorted((k for k in listed if "diputados/{0}/{1}".format(*k) not in have), reverse=True)
    roster, taxes = deputies(conn), cs.load_taxonomies(CC)
    stats = {"listed": len(listed), "todo": len(todo), "read": 0, "turns": 0, "matched": 0, "gaps": 0}
    for key in todo[:max_docs]:
        if budget.exhausted():
            break
        try:
            capture, data = fetch(client, key, listed[key])
            text = ac.pdf_text(data)
        except (FetchError, ValueError) as e:
            gap(conn, today, "Diario {0} n {1}: {2}".format(key[0], key[1], str(e)[:120]), log)
            stats["gaps"] += 1
            continue
        except Exception as e:  # noqa: BLE001 - one bad PDF is a gap
            gap(conn, today, "Diario {0} n {1}: no text ({2})".format(key[0], key[1], type(e).__name__), log)
            stats["gaps"] += 1
            continue
        turns = ac.vt_turns(text)
        members, matched = store(conn, taxes, key, capture, turns, roster, today)
        log("  Diario {0} n {1}: {2} contribution(s), {3} on our ground".format(key[0], key[1], members, matched))
        stats["read"] += 1
        stats["turns"] += members
        stats["matched"] += matched
    stats["left"] = stats["todo"] - stats["read"] - stats["gaps"]
    return stats


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--max-docs", type=int, default=400)
    ap.add_argument("--budget-seconds", type=float, default=drain.DEFAULT_S)
    ap.add_argument("--raw-dir")
    ap.add_argument("--date")
    args = ap.parse_args(argv)
    today = args.date or datetime.date.today().isoformat()
    conn = ar_store.ensure_schema(db.init_db(db.connect(args.db)))
    cs.ensure_schema(conn, [CC])
    stats = run(conn, make_client(args.raw_dir), today, drain.Budget(args.budget_seconds), args.max_docs)
    conn.commit()
    conn.close()
    if stats is None:
        return GAPS_EXIT
    print("ar-wayback-diarios: {listed} sitting(s) listed, {todo} to read; {read} read this run, "
          "{turns} contribution(s), {matched} on our ground; {gaps} gap(s); {left} left".format(**stats))
    return GAPS_EXIT if stats["gaps"] else 0


if __name__ == "__main__":
    sys.exit(main())
