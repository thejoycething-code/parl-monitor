#!/usr/bin/env python3
"""Diputados roll calls from the Wayback Machine's copies of the Chamber's own
vote pages (votaciones.hcdn.gob.ar/votacion/<id>), for the votes no other
route holds: chiefly ids 3892 to 4030, 15 May 2019 to late 2020, which
votaciones-ar-datasets (to 15 May 2019) and ArgentinaDatos (few actas
2020-23) both miss.

    python3 tools/ar_wayback_votes.py [--db PATH] [--max-pages N] [--budget-seconds S]

WHY (5 December 2026). Chris, on a decision card ("Read Wayback copies of
Argentine Chamber vote pages to fill 2019-20?": "Yes, Wayback copies are OK"),
and in his own words the same morning: "fetch Wayback copies of HCDN vote
pages". Rule AR4 still holds for the Chamber's own hosts: only web.archive.org
is asked here, never any hcdn.gob.ar host. The archive serves each page as the
Chamber published it: title, date and time, result, majority, totals and one
row per deputy (name, bloc, province, vote).

The Wayback CDX index lists the captures (one query); every vote id that is
not stored under 'dip-vot-<id>' or 'dip-acta-<id>' and not yet read is read
once, from its newest capture that serves (older captures when it is missing),
through the raw (id_) form, 5 s apart. A vote another route holds at the same
time (tools/ar_votaciones_ds.already_held, against every route including
votaciones-ar-datasets, since the site listed most votes under two ids) is
never stored twice. Stored as
votaciones-ar-datasets stores a vote (ar_divisions/ar_votes, key
'dip-vot-<id>'), source_url the Chamber's own acta PDF where the page links
one, else the vote page; ar_reads 'wayback-votacion/<id>' records the capture.
Names are matched as ArgentinaDatos' are: one deputy or none.

Exit 3 when pages remain or gaps; the Mac Mini only (the cloud proxy refuses
archive.org).
"""

from __future__ import annotations

import argparse
import datetime
import html
import json
import os
import re
import sys
import time
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import ar_store, db, drain  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.robots_guard import GuardedClient  # noqa: E402

FEED = "ar-wayback-votes"
SOURCE = "Wayback Machine copy of votaciones.hcdn.gob.ar"
CDX = "https://web.archive.org/cdx/search/cdx"
RAW = "https://web.archive.org/web/{ts}id_/{url}"
PREFIX = "votaciones.hcdn.gob.ar/votacion/"
THROTTLE_S = 5.0
MAX_PAGES = 1000
MAX_CAPTURES = 4
GAPS_EXIT = 3
# 2 (6 December 2026): former deputies (1993-2009) added from votaciones-ar-datasets' list before
# matching; a page read under 1 that lost more than REREAD_SHARE of its names is read again.
ROSTER = 3
# 3 (8 December 2026): a former deputy whose first surname word a stored deputy
# shares is added too, unless a stored deputy with an overlapping surname (one
# the other's start, or sharing a surname word: married names, 'AGUIRRE DE
# SORIA, HILDA' and 'AGUIRRE, HILDA') has given names that fit: then it may be
# the same person and the name is left unmatched, never guessed.
REREAD_SHARE = 0.05
POSITIONS = {"AFIRMATIVO", "NEGATIVO", "ABSTENCION", "AUSENTE", "PRESIDENTE"}
COUNTED = {"AFIRMATIVO": "ayes", "NEGATIVO": "noes", "ABSTENCION": "abstentions", "AUSENTE": "absent"}


def _ds():
    import ar_votaciones_ds
    return ar_votaciones_ds


def _ad():
    import ar_argdatos
    return ar_argdatos


def parse_cdx(text):
    """{vote id: [(timestamp, original url)] newest first} of a CDX listing."""
    out = {}
    for line in (text or "").splitlines():
        parts = line.split()
        if len(parts) < 2 or not re.match(r"^\d{14}$", parts[0]):
            continue
        path = urllib.parse.urlsplit(parts[1]).path.rstrip("/")
        m = re.search(r"/votacion/(?:[^/]*/)?(\d{1,6})$", path)
        if m:
            out.setdefault(m.group(1), set()).add((parts[0], parts[1]))
    return {k: sorted(v, reverse=True) for k, v in out.items()}


def _text(fragment):
    t = re.sub(r"<!--.*?-->", " ", fragment or "", flags=re.S)
    t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    return " ".join(t.split())


def _fold(text):
    return _ad()._actas_tool()._fold(text or "").upper()


TABLE_LIVE = 'id="tabla-votos"'


def has_table(page):
    return 'id="myTable"' in page or TABLE_LIVE in page


def parse_page(page):
    """(header, rows) of one archived vote page. header: date, time, title,
    result, majority, counts, record (the acta PDF), meeting; rows: one per
    deputy {diputado, bloque, distrito, tipoVoto}."""
    mark = 'id="myTable"' if 'id="myTable"' in page else TABLE_LIVE
    head_part = page.split(mark, 1)[0]
    body = re.sub(r"<script.*?</script>|<style.*?</style>|<head\b.*?</head>", " ", head_part,
                  flags=re.S | re.I)
    lines = [ln for ln in (" ".join(html.unescape(x).split())
                           for x in re.sub(r"<[^>]+>", "\n", body).splitlines()) if ln]
    header = {"date": None, "time": None, "title": None, "result": None, "majority": None,
              "counts": {}, "record": None, "meeting": None}
    for i, ln in enumerate(lines):
        m = re.match(r"^(\d{2})/(\d{2})/(\d{4})\s*-\s*(\d{1,2}:\d{2})$", ln)
        if m and not header["date"]:
            header["date"] = "{2}-{1}-{0}".format(*m.groups()[:3])
            header["time"] = m.group(4).zfill(5)
            if i and lines[i - 1] != "Volver":
                header["title"] = lines[i - 1][:400]
            rest = lines[i + 1:i + 30]
            # the live site (18 December 2026) prints share links between
            if "Presidida por" in rest[:12]:
                rest = rest[rest.index("Presidida por") + 2:]
            if rest and rest[0].rstrip(":") == "Resultado":
                rest = rest[1:]
            if rest and _fold(rest[0]) in ("AFIRMATIVO", "NEGATIVO", "EMPATE", "APROBADO", "RECHAZADO"):
                header["result"] = _fold(rest[0])
                rest = rest[1:]
            if rest and not rest[0].isdigit() and "MOMENTO" not in _fold(rest[0]):
                header["majority"] = rest[0][:80]
            for j, x in enumerate(rest[:-1]):
                word = _fold(rest[j + 1])
                if x.isdigit() and word in ("AFIRMATIVOS", "NEGATIVOS", "ABSTENCIONES", "AUSENTES"):
                    header["counts"][{"AFIRMATIVOS": "ayes", "NEGATIVOS": "noes", "ABSTENCIONES": "abstentions",
                                      "AUSENTES": "absent"}[word]] = int(x)
        mm = re.match(r"^Per[ií]odo\s+(\d+)\s*-\s*Reuni[oó]n\s+(\d+)\s*-\s*Acta\s+(\d+)$", ln)
        if mm:
            header["meeting"] = "{0}/{1}/{2}".format(*mm.groups())
    rec = re.search(r'href="(https?://votaciones\.hcdn\.gob\.ar/[^"?]+\.pdf)', page, re.I)
    live = re.search(r'href="(/pdf/acta/\d+)"', page)
    header["record"] = rec.group(1) if rec else (
        "https://votaciones.hcdn.gob.ar" + live.group(1) if live else None)
    canon = re.search(r'<link rel="canonical" href="https?://votaciones\.hcdn\.gob\.ar/votacion/(\d+)"', page)
    header["id"] = canon.group(1) if canon else None
    rows = []
    table = page.split(mark, 1)[1] if mark in page else ""
    tbody = re.search(r"<tbody\b.*?</tbody>", table, re.S | re.I)
    for tr in re.findall(r"<tr\b.*?</tr>", tbody.group(0) if tbody else "", re.S | re.I):
        # the live site heads each row with <th scope="row">NAME</th>
        cells = [_text(c) for c in re.findall(r"<t[dh]\b[^>]*>(.*?)</t[dh]>", tr, re.S | re.I)]
        if len(cells) < 5:
            continue
        vote = _fold(cells[4])
        if vote not in POSITIONS or any(w in _fold(cells[1]) for w in _ds().PLACEHOLDER):
            continue
        rows.append({"diputado": cells[1], "bloque": cells[2] or None, "distrito": cells[3] or None,
                     "tipoVoto": vote})
    return header, rows


def held_times(conn):
    """{date: [datetime]} of every Diputados vote stored by any route. The
    Chamber's site listed most votes under two ids (votaciones-ar-datasets
    stores one), so the other id's page must find its twin here."""
    out = {}
    for date, clock in conn.execute("SELECT date, time FROM ar_divisions WHERE chamber='diputados' "
                                    "AND date IS NOT NULL"):
        t = _ds()._minutes(date, clock)
        if t:
            out.setdefault(date, []).append(t)
    return out


SUPPLIED = os.path.join(ROOT, "data", "ar", "hcdn-supplied")
_ONLINE = re.compile(r"^acta_online_(\d+)\.pdf$")


def chamber_list(folder=SUPPLIED):
    """{vote id} of every 'acta_online_<id>.pdf' the Chamber emailed us
    (<year>/received.txt): its own list of the roll calls of those years."""
    out = set()
    if not os.path.isdir(folder):
        return out
    for year in os.listdir(folder):
        path = os.path.join(folder, year, "received.txt")
        if os.path.isfile(path):
            for ln in open(path, encoding="utf-8"):
                m = _ONLINE.match(ln.strip())
                if m:
                    out.add(m.group(1))
    return out


def not_in_chamber_list(vid, listed):
    """True for an id inside the span the Chamber's own list covers that the
    list leaves out (15 December 2026: 2020's list skips 4042, 4049-4053 and
    4071-4076, the ids whose archived pages hold no vote table). No roll call
    is missing there, so it is noted, not logged as a gap."""
    if not listed or not str(vid).isdigit():
        return False
    ids = sorted(int(v) for v in listed)
    return ids[0] < int(vid) < ids[-1] and str(vid) not in listed


def held_ids(conn):
    out = set()
    for (key,) in conn.execute("SELECT division_key FROM ar_divisions WHERE chamber='diputados' "
                               "AND (division_key LIKE 'dip-vot-%' OR division_key LIKE 'dip-acta-%')"):
        tail = key.rsplit("-", 1)[-1]
        out.add(tail[len("acta_online_"):] if tail.startswith("acta_online_") else tail)
    for key, payload in conn.execute("SELECT read_key, payload FROM ar_reads WHERE read_key LIKE 'wayback-votacion/%'"):
        out.add(key.rsplit("/", 1)[-1])
    return out - reread_ids(conn)


def reread_ids(conn):
    """Ids read under an older roster that lost names: read again (the vote and
    the votes already stored are kept and topped up, never deleted)."""
    out = set()
    for key, payload in conn.execute("SELECT read_key, payload FROM ar_reads WHERE read_key LIKE 'wayback-votacion/%'"):
        try:
            d = json.loads(payload or "{}")
        except ValueError:
            continue
        lost, got = d.get("dropped") or 0, d.get("votes") or 0
        if d.get("status") == "ok" and d.get("roster", 1) < ROSTER and lost > REREAD_SHARE * (lost + got):
            out.add(key.rsplit("/", 1)[-1])
    return out


def note(conn, vid, today, payload):
    conn.execute("INSERT INTO ar_reads (read_key, kind, payload, read_on) VALUES (?,?,?,?) "
                 "ON CONFLICT(read_key) DO UPDATE SET payload=excluded.payload, read_on=excluded.read_on",
                 ("wayback-votacion/{0}".format(vid), "wayback-votacion", json.dumps(payload), today))
    conn.commit()


def fetch(client, vid, captures, tries=MAX_CAPTURES):
    """(capture timestamp, page text) from the newest capture that serves; the
    newest once more at the end."""
    err = None
    for ts, url in captures[:tries] + captures[:1]:
        try:
            page = client.get_text(RAW.format(ts=ts, url=url), FEED, "ar-wayback-votacion-{0}".format(vid),
                                   archive=False)
        except FetchError as e:
            err = e
            continue
        if 'id="myTable"' in page:
            return ts, page
    if err:
        raise err
    raise ValueError("no capture holds the vote table")


def _kin(key, roster):
    """Stored names that may be the same person as `key`: an overlapping
    surname and given names that fit."""
    surname, given = [p.strip() for p in key.split(",", 1)]
    sw, out = surname.split(), []
    for other in roster:
        if "," not in other:
            continue
        s2, g2 = [p.strip() for p in other.split(",", 1)]
        w2 = s2.split()
        overlap = sw[:len(w2)] == w2 or w2[:len(sw)] == sw or (sw and sw[0] in w2) or (w2 and w2[0] in sw)
        if overlap and _ad()._given_fits(given.split(), g2.split()):
            out.append(other)
    return out


def add_former_kin(conn, text, roster, today, wanted):
    """The former deputies votaciones-ar-datasets' list names (legisladores.csv)
    that add_former holds back only because a stored deputy shares the first
    surname word ('AYALA, JUAN CARLOS' beside a 2015 Ayala), when no stored
    deputy can be the same person (_kin). Stored as 'dip/VOT<id_hcdn>'."""
    import csv
    import io
    A, arr = _ad()._actas_tool(), _ad()._rollcalls()
    added = []
    for r in csv.DictReader(io.StringIO(text or "")):
        name, ident = (r.get("legislador") or "").strip(), (r.get("id_hcdn") or "").strip()
        key = A._name_key(name)
        if key not in wanted or not ident.isdigit() or "," not in key or name.lower().startswith(("xx", ".")) \
                or any(p in key for p in _ds().PLACEHOLDER):
            continue
        surname, given = [p.strip() for p in key.split(",", 1)]
        if not surname or not given or _ad()._match_key(key, roster) or _kin(key, roster):
            continue
        member = "dip/VOT{0}".format(ident)
        arr.store_member(conn, member, "diputados", today, name=key, as_of="0000")
        roster.setdefault(key, []).append(member)
        added.append(name)
    conn.commit()
    return added


def store_page(conn, vid, ts, page, roster, terms, held, today, tax, wl, deputies=None, again=False):
    """Stores one vote unless another route holds it. Returns (status, votes,
    dropped). `deputies` (votaciones-ar-datasets' legisladores.csv) adds the
    former deputies the page names and our roster lacks; `again` re-reads a
    vote this reader stored before (its own time is not 'another route')."""
    header, rows = parse_page(page)
    url = header["record"] or "https://votaciones.hcdn.gob.ar/votacion/{0}".format(vid)
    return store_rows(conn, "dip-vot-{0}".format(vid), header, rows, roster, terms, held, today, tax, wl,
                      deputies, again, url)


def store_rows(conn, key, header, rows, roster, terms, held, today, tax, wl, deputies=None, again=False,
               url=None):
    """store_page's work for a vote already parsed: header as parse_page
    gives it, rows {diputado, bloque, distrito, tipoVoto}. Also used by
    tools/ar_hcdn_supplied.py for the actas the Chamber emails us."""
    if not header["date"] or not rows:
        return "unreadable", 0, 0
    stamp = "{0} {1}".format(header["date"], header["time"] or "")
    if not again and _ds().already_held(held, stamp.strip()):
        return "held", 0, 0
    if deputies:
        A = _ad()._actas_tool()
        wanted = {A._name_key(r["diputado"]) for r in rows}
        _ds().add_former(conn, deputies, roster, today, wanted)
        add_former_kin(conn, deputies, roster, today, wanted)
    title = header["title"]
    exps = []
    arr = _ad()._rollcalls()
    for num, origin, year in _ad().EXPEDIENTE.findall((title or "").upper()):
        ekey = arr.dip_key("{0}-{1}-{2}".format(num, origin, year))
        if ekey and ekey not in exps:
            exps.append(ekey)
    acta = header["meeting"].rsplit("/", 1)[-1] if header["meeting"] else ""
    head = {"date": header["date"], "time": header["time"], "number": int(acta) if acta.isdigit() else None,
            "title": title, "exp_keys": exps, "result": header["result"], "majority": header["majority"],
            "counts": dict(header["counts"])}
    pos, lost = _ad().positions_for(rows, roster, header["date"], terms)
    if not head["counts"]:
        for p in pos:
            word = COUNTED.get(p["position"])
            if word:
                head["counts"][word] = head["counts"].get(word, 0) + 1
    doc = {"url": url, "date": header["date"]}
    _ad()._actas_tool().store_division(conn, doc, head, pos, today, tax, wl, key=key)
    t = _ds()._minutes(header["date"], header["time"])
    if t:
        held.setdefault(header["date"], []).append(t)
    return "ok", len(pos), len(lost)


def make_client(raw_dir=None):
    client = HttpClient(raw_dir=raw_dir or os.path.join(ROOT, "data", "raw"), throttle=THROTTLE_S)
    client.set_host_throttle("web.archive.org", THROTTLE_S)
    return GuardedClient(client, FEED)


def run(conn, client, today, budget, max_pages, log=print):
    arr, A = _ad()._rollcalls(), _ad()._actas_tool()
    q = urllib.parse.urlencode([("url", PREFIX), ("matchType", "prefix"), ("filter", "statuscode:200"),
                                ("fl", "timestamp,original")])
    try:
        listing = parse_cdx(client.get_text(CDX + "?" + q, FEED, "ar-wayback-cdx"))
    except FetchError as e:
        arr._gap(conn, today, "Wayback index of HCDN votes: {0}".format(str(e)[:160]))  # noqa: SLF001
        return None
    again = reread_ids(conn)
    have = held_ids(conn)
    left = sorted((v for v in listing if v not in have), key=int, reverse=True)
    try:
        deputies = client.get_text(_ds().LEGISLADORES, FEED, "ar-wayback-legisladores")
    except FetchError as e:
        deputies = ""
        log("  [gap] votaciones-ar-datasets deputies: {0}".format(str(e)[:120]))
    tax, wl = arr.load_terms(), arr.empty_watchlist()
    roster, terms, held = A.roster_index(conn), _ad().terms_index(conn), held_times(conn)
    stats = {"listed": len(listing), "todo": len(left), "again": len(again & set(left)), "read": 0,
             "stored": 0, "held": 0, "votes": 0,
             "dropped": 0, "gaps": 0, "skipped": 0}
    listed = chamber_list()
    for vid in left[:max_pages]:
        if budget.exhausted():
            break
        try:
            ts, page = fetch(client, vid, listing[vid])
        except ValueError as e:
            if not_in_chamber_list(vid, listed):
                note(conn, vid, today, {"source": SOURCE, "status": "not-in-chamber-list", "votes": 0})
                stats["skipped"] += 1
                continue
            arr._gap(conn, today, "Wayback HCDN vote {0}: {1}".format(vid, str(e)[:120]))  # noqa: SLF001
            stats["gaps"] += 1
            continue
        except FetchError as e:
            arr._gap(conn, today, "Wayback HCDN vote {0}: {1}".format(vid, str(e)[:120]))  # noqa: SLF001
            stats["gaps"] += 1
            continue
        status, votes, dropped = store_page(conn, vid, ts, page, roster, terms, held, today, tax, wl,
                                            deputies, vid in again)
        note(conn, vid, today, {"source": SOURCE, "capture": ts, "status": status, "votes": votes,
                                "dropped": dropped, "matcher": _ad().MATCHER, "roster": ROSTER})
        stats["read"] += 1
        stats["stored"] += status == "ok"
        stats["held"] += status == "held"
        stats["gaps"] += status == "unreadable"
        stats["votes"] += votes
        stats["dropped"] += dropped
    stats["left"] = stats["todo"] - stats["read"] - stats["gaps"] - stats["skipped"]
    if stats["stored"]:
        arr.reclassify(conn, tax)
    return stats


# --- the live site ------------------------------------------------------------------
#
# 18 December 2026: votaciones.hcdn.gob.ar answers the Mac Mini again (the
# collector's knock, 15 and 17 Dec: "VOTACIONES.HCDN.GOB.AR ANSWERED"; the
# HCDN hold reads www as open since 12 Dec). --live reads the same vote pages
# from the Chamber's own site, on the Mini only (AR4: never from a Claude
# session), robots.txt asked first and its Crawl-delay kept, 5 s apart, for
# the ids no route holds: from LIVE_FROM up to the newest id held, then on
# while ids answer (LIVE_MISSES misses in a row end it). A 404 or a page with
# no vote table is noted, not a gap; a refusal or bot page stops the run.

LIVE = "https://votaciones.hcdn.gob.ar/votacion/{0}"
LIVE_SOURCE = "votaciones.hcdn.gob.ar"
LIVE_READER = "live-2"     # 18 Dec: the live page layout (table id="tabla-votos", canonical id)
LIVE_FROM = 3892          # 15 May 2019: below it votaciones-ar-datasets holds the site
LIVE_MISSES = 25
W_NEWEST = [None]


def live_ids(have, newest):
    """Ids to ask: the unheld ones up to `newest`, newest first."""
    return [str(v) for v in range(newest, LIVE_FROM - 1, -1) if str(v) not in have]


def _status(exc):
    return getattr(getattr(exc, "cause", None), "code", None)


def run_live(conn, client, today, budget, max_pages, log=print, hold=None):
    arr, A = _ad()._rollcalls(), _ad()._actas_tool()
    if hold is None:
        from src import hcdn_hold
        hold = hcdn_hold.held(today)
    if hold:
        log("ar-wayback-votes --live: the HCDN hold is on (src/hcdn_hold.py); nothing asked")
        return {"listed": 0, "todo": 0, "again": 0, "read": 0, "stored": 0, "held": 0, "votes": 0,
                "dropped": 0, "gaps": 0, "skipped": 0, "left": 0}
    again = reread_ids(conn)
    have = held_ids(conn)
    # the newest id a stored vote has (an id noted missing is asked again
    # when it is ahead of that: the site may not have published it yet)
    nums = [int(k.rsplit("-", 1)[-1]) for (k,) in conn.execute(
        "SELECT division_key FROM ar_divisions WHERE chamber='diputados' AND "
        "(division_key LIKE 'dip-vot-%' OR division_key LIKE 'dip-acta-%')")
        if k.rsplit("-", 1)[-1].isdigit()]
    newest = max(nums) if nums else LIVE_FROM
    W_NEWEST[0] = newest
    behind = live_ids(have, newest)
    try:
        deputies = client.get_text(_ds().LEGISLADORES, FEED, "ar-wayback-legisladores")
    except FetchError as e:
        deputies = ""
        log("  [gap] votaciones-ar-datasets deputies: {0}".format(str(e)[:120]))
    tax, wl = arr.load_terms(), arr.empty_watchlist()
    roster, terms, held = A.roster_index(conn), _ad().terms_index(conn), held_times(conn)
    stats = {"listed": newest - LIVE_FROM + 1, "todo": len(behind), "again": 0, "read": 0, "stored": 0,
             "held": 0, "votes": 0, "dropped": 0, "gaps": 0, "skipped": 0, "ahead": 0}

    def one(vid, ahead=False):
        """True when the id answered with a vote table. A missing id ahead
        of the newest is not noted: it may be published later."""
        started = time.monotonic()
        before = dict(stats)
        try:
            return _one(vid, ahead)
        finally:
            what = next((k for k in ("stored", "held", "gaps", "skipped") if stats[k] != before[k]), "missing")
            log("  votacion {0}: {1} ({2:.0f}s){3}".format(vid, what, time.monotonic() - started,
                                                         " ahead" if ahead else ""))

    def _one(vid, ahead=False):
        try:
            page = client.get_text(LIVE.format(vid), FEED, "ar-votacion-{0}".format(vid))
        except FetchError as e:
            if _status(e) in (404, 410):
                if ahead:
                    return False
                note(conn, vid, today, {"source": LIVE_SOURCE, "status": "not-found", "votes": 0,
                                        "reader": LIVE_READER})
                stats["skipped"] += 1
                return False
            raise
        if not has_table(page):
            if ahead:
                return False
            note(conn, vid, today, {"source": LIVE_SOURCE, "status": "no-table", "votes": 0,
                                    "reader": LIVE_READER})
            stats["skipped"] += 1
            return False
        canon = parse_page(page)[0].get("id")
        if canon and canon != vid:
            # an id with no vote of its own serves the vote before it
            # (5854 -> 5853, 18 December 2026): noted, never stored twice
            if ahead:
                return False
            note(conn, vid, today, {"source": LIVE_SOURCE, "status": "alias", "of": canon, "votes": 0,
                                    "reader": LIVE_READER})
            stats["skipped"] += 1
            return False
        status, votes, dropped = store_page(conn, vid, today, page, roster, terms, held, today, tax, wl,
                                            deputies, vid in again)
        note(conn, vid, today, {"source": LIVE_SOURCE, "reader": LIVE_READER, "status": status, "votes": votes,
                                "dropped": dropped, "matcher": _ad().MATCHER, "roster": ROSTER})
        stats["read"] += 1
        stats["stored"] += status == "ok"
        stats["held"] += status == "held"
        stats["gaps"] += status == "unreadable"
        stats["votes"] += votes
        stats["dropped"] += dropped
        return True

    asked, misses, vid = 0, 0, newest + 1
    try:
        while misses < LIVE_MISSES and asked < max_pages and not budget.exhausted():
            asked += 1
            if one(str(vid), ahead=True):
                misses = 0
                stats["ahead"] += 1
            else:
                misses += 1
            vid += 1
        for v in behind:
            if asked >= max_pages or budget.exhausted():
                break
            asked += 1
            one(v)
    except FetchError as e:
        arr._gap(conn, today, "votaciones.hcdn.gob.ar: {0}; the run stops".format(str(e)[:160]))  # noqa: SLF001
        stats["gaps"] += 1
    done = stats["read"] + stats["skipped"] - stats["ahead"]   # 'skipped' counts ids behind only
    stats["left"] = max(0, stats["todo"] - max(0, done))
    if stats["stored"]:
        arr.reclassify(conn, tax)
    return stats


def make_live_client(raw_dir=None):
    client = HttpClient(raw_dir=raw_dir or os.path.join(ROOT, "data", "raw"), throttle=THROTTLE_S,
                        max_retries=1)
    client.set_host_throttle("votaciones.hcdn.gob.ar", THROTTLE_S)
    return GuardedClient(client, FEED)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--max-pages", type=int, default=MAX_PAGES)
    ap.add_argument("--budget-seconds", type=float, default=drain.DEFAULT_S)
    ap.add_argument("--raw-dir")
    ap.add_argument("--date")
    ap.add_argument("--live", action="store_true",
                    help="read votaciones.hcdn.gob.ar itself (the Mac Mini only; AR4)")
    args = ap.parse_args(argv)
    today = args.date or datetime.date.today().isoformat()
    conn = ar_store.ensure_schema(db.init_db(db.connect(args.db)))
    if args.live:
        stats = run_live(conn, make_live_client(args.raw_dir), today, drain.Budget(args.budget_seconds),
                         args.max_pages)
    else:
        stats = run(conn, make_client(args.raw_dir), today, drain.Budget(args.budget_seconds), args.max_pages)
    conn.commit()
    conn.close()
    if stats is None:
        return GAPS_EXIT
    if args.live:
        print("ar-votaciones (live): ids {0} back to {1}; {{todo}} unheld behind, {{ahead}} new ahead; {{read}} read "
              "({{stored}} stored, {{held}} already held), {{skipped}} missing or aliases, {{votes}} deputy votes, "
              "{{dropped}} unmatched names; {{gaps}} gap(s); {{left}} left".format(
                  W_NEWEST[0], LIVE_FROM).format(**stats))
        return GAPS_EXIT if stats["left"] > 0 or stats["gaps"] else 0
    print("ar-wayback-votes: {listed} archived vote pages listed, {todo} to read ({again} again for former deputies); {read} read this run "
          "({stored} stored, {held} already held), {votes} deputy votes, {dropped} unmatched names; "
          "{gaps} gap(s); {left} left".format(**stats))
    return GAPS_EXIT if stats["left"] > 0 or stats["gaps"] else 0


if __name__ == "__main__":
    sys.exit(main())
