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
HOST_PATH_3 = "www3.hcdn.gob.ar/dependencias/dtaquigrafos/diarios/"   # 2025 on
FIRST_PERIOD, LAST_PERIOD = 128, 144          # 2010 .. 2026
DIARIO_READER = "dd-3"
THROTTLE_S = 5.0
NEAR_DAYS = 120          # a voter within this of the sitting is a candidate speaker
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
    # One sitting printed under both names ('128-05-04.pdf' and
    # 'diario_201005047.pdf'): on a date with any 'diario_' file, the short
    # names are the same sittings again, dropped.
    # When the date has one 'diario_' sitting, the short-name copies join
    # its captures (some 'diario_' copies are cut at 1 MiB, the short-name
    # file whole); with two sittings that day they are dropped.
    full = {}
    for k, v in out.items():
        if any(_DIARIO.search(u) for _, _, u in v):
            full.setdefault(k[0], []).append(k)
    merged = {}
    for k, v in out.items():
        if k[0] not in full or k in full[k[0]]:
            merged.setdefault(k, set()).update(v)
        elif len(full[k[0]]) == 1:
            merged.setdefault(full[k[0]][0], set()).update(v)
    return {k: sorted(v, reverse=True) for k, v in merged.items()}


_OPENING = re.compile(r"(?i)^\s*[-–—]\s*En\s+(?:la\s+Ciudad|Buenos\s+Aires)")
_PAGE = re.compile(r"\s*\(P[áa]g\.\s*\d+\.?\)\s*")
_CAPS = re.compile(r"^[^a-záéíóúñ]*[A-ZÁÉÍÓÚÑ]{3}[^a-záéíóúñ]*$")
_HYPHEN = re.compile(r"(\w)-\s*\n\s*([a-záéíóúñ])")


def dd_turns(text):
    """[{'label', 'debate', 'text'}] from a Diario de Sesiones. The record
    starts at '–En la Ciudad Autónoma de Buenos Aires, ...' (after the
    SUMARIO, printed 'SUM ARIO' in 2018; the newest records have none); an
    item is its number alone on a line and its title in capitals below
    (the body's heading, which can differ from the SUMARIO's: 'MODIFICACIONES
    AL CÓDIGO CIVIL', 2010); words broken at line ends are joined."""
    t = _HYPHEN.sub(r"\1\2", text or "")
    lines = [ln for ln in t.split("\n") if not ac._RUNNING.match(ln)]
    start = next((i for i, ln in enumerate(lines) if _OPENING.match(ln)), None)
    if start is None:
        start = next((i for i, ln in enumerate(lines) if ac._LABEL.match(ln)), len(lines))
    body = lines[start:]
    debate, cur, out, k, item = None, None, [], 0, 0
    while k < len(body):
        ln = body[k]
        n = ac._NUM_ONLY.match(ln)
        # items run in order: a page number alone over a running head in
        # capitals ('CÁMARA DE DIPUTADOS DE LA NACIÓN') is not one
        if n and k + 1 < len(body) and item < int(n.group(1)) \
                and (int(n.group(1)) <= item + 5 or ac.fold(body[k + 1]).startswith("apendice")) \
                and _CAPS.match(body[k + 1].strip() or "x") \
                and not re.match(r"(?i)\s*(c[áa]mara de diputados|reuni[óo]n)", body[k + 1]):
            heads, j = [], k + 1
            while j < len(body) and body[j].strip() and _CAPS.match(body[j].strip()) \
                    and not ac._LABEL.match(body[j]) and len(heads) < 4 \
                    and ac.fold(body[j]).strip() != "antecedentes":
                heads.append(body[j].strip())
                j += 1
            if heads and re.match(r"(?i)proyecto\s+de\s+(ley|resoluci|declaraci|comunicaci)", ac.fold(heads[0])):
                # the bills printed under ANTECEDENTES, numbered from 1 again
                # (2018-06-13): not items
                heads = []
            if heads:
                item = int(n.group(1))
                debate = _PAGE.sub(" ", " ".join(heads)).strip().rstrip(".")
                if ac.fold(debate).startswith("apendice"):
                    break
                cur, k = None, j
                continue
        lab = ac._LABEL.match(ln)
        if lab:
            cur = {"label": " ".join(lab.group(1).split()), "debate": debate,
                   "words": [ln[lab.end():].strip()]}
            out.append(cur)
        elif cur is not None and ln.strip():
            cur["words"].append(ln.strip())
        k += 1
    for x in out:
        x["text"] = " ".join(" ".join(x.pop("words")).split())
    return out


_INITIALS = re.compile(r"\s*\(((?:[A-ZÁÉÍÓÚÑ]\.?\s*){1,4})\)\s*$")       # '(A. L.)', '(G.P)'


def hits(label, roster):
    """Every roster entry the label can name: surname, then given names
    ('Sra. López, María') or initials ('Sr. Rossi (A. L.)') when printed."""
    who = _SENADOR_OR_DIP.sub("", re.sub(r"^Sra?\.\s+", "", label or "").strip())
    inits = []
    m = _INITIALS.search(who)
    if m:
        inits = [c for c in ac.fold(m.group(1)) if c.isalpha()]
        who = who[:m.start()]
    sur, _, given = who.partition(",")
    # the roster can have lost an Ñ ('DEL CAO, NICOLAS' for Del Caño)
    lost = ac.fold(re.sub(r"[ñÑ]", "", sur))
    sur, given = ac.fold(sur), ac.fold(given)
    out = []
    for key, name, bloc in roster:
        s, _, g = (name or "").partition(",")
        if ac.fold(s) not in (sur, lost):
            continue
        if given and not ac.fold(g).startswith(given):
            continue
        if inits and [w[0] for w in ac.fold(g).split() if w][:len(inits)] != inits:
            continue
        out.append((key, name, bloc))
    return out


_SENADOR_OR_DIP = re.compile(r"(?i)^(?:senador|diputad)[oa]?\s+")


def resolve(label, voters, everyone=()):
    """The one deputy the label names: among those who voted near the
    sitting first (ar_members keeps only a deputy's latest term, so term
    dates leave out Carrió in 2010); the whole list only when no voter has
    the surname. Two candidates: unmatched, never a guess ('Sra. Alonso',
    2010)."""
    near = hits(label, voters)
    if near:
        return near[0] if len(near) == 1 else None
    far = hits(label, everyone)
    return far[0] if len(far) == 1 else None


def deputies(conn, date=None):
    """(voters near `date`, everyone): (key, name, bloc) lists. Voters are
    the deputies with a roll-call vote within NEAR_DAYS of the sitting."""
    try:
        rows = conn.execute("SELECT member_key, name, bloc FROM ar_members "
                            "WHERE chamber='diputados'").fetchall()
    except Exception:  # noqa: BLE001 - no roster yet
        return [], []
    people = {}
    for key, name, bloc in rows:
        people.setdefault(key, (key, name, bloc))
    everyone = list({p[1]: p for p in people.values()}.values())
    if not date:
        return [], everyone
    d = datetime.date.fromisoformat(date)
    lo = (d - datetime.timedelta(days=NEAR_DAYS)).isoformat()
    hi = (d + datetime.timedelta(days=NEAR_DAYS)).isoformat()
    try:
        keys = {r[0] for r in conn.execute(
            "SELECT DISTINCT v.member_key FROM ar_votes v JOIN ar_divisions d "
            "ON d.division_key = v.division_key WHERE d.chamber='diputados' AND d.date BETWEEN ? AND ?",
            (lo, hi))}
    except Exception:  # noqa: BLE001 - no votes table
        keys = set()
    return [people[k] for k in keys if k in people], everyone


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


def fetch_live(client, key, captures):
    """(capture, PDF bytes) from the Chamber's own server (18 December 2026:
    www4.hcdn.gob.ar answers the Mac Mini again) for a sitting whose every
    archived copy is cut short: each distinct original URL once, robots.txt
    asked first. The Mini only (AR4)."""
    err = None
    for url in dict.fromkeys(u for _l, _t, u in captures):
        url = re.sub(r"^http://", "https://", url if "://" in url else "https://" + url)
        try:
            data = client.get_bytes(url, FEED, "ar-diario-live-{0}-{1}".format(*key), timeout=180)
        except FetchError as e:
            err = e
            continue
        if data[:5] == b"%PDF-" and opens(data):
            return (None, url), data
    if err:
        raise err
    raise ValueError("the Chamber's own copy is cut short or not a PDF too")


def store(conn, taxes, key, capture, turns, roster, today):
    date, meeting = key
    doc_id = "diputados/{0}/{1}".format(date, meeting)
    url = RAW.format(ts=capture[0], url=capture[1]) if capture[0] else capture[1]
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
        who = resolve(t["label"], *roster)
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
    """The archive's Diarios under www4 and (from 2025, 18 December 2026)
    www3, merged by sitting."""
    text = []
    for i, prefix in enumerate((HOST_PATH, HOST_PATH_3)):
        q = urllib.parse.urlencode([("url", prefix), ("matchType", "prefix"), ("filter", "statuscode:200"),
                                    ("fl", "timestamp,original,length")])
        try:
            text.append(client.get_text(CDX + "?" + q, FEED, "ar-diarios-cdx" + ("" if i == 0 else "-www3")))
        except FetchError:
            if i == 0:
                raise
    return parse_cdx("\n".join(text))


def run(conn, client, today, budget, max_docs, log=print, live=None):
    try:
        listed = listing(client)
    except FetchError as e:
        gap(conn, today, "Wayback index of Diputados Diarios: {0}".format(str(e)[:160]), log)
        return None
    have = done(conn)
    todo = sorted((k for k in listed if "diputados/{0}/{1}".format(*k) not in have), reverse=True)
    taxes = cs.load_taxonomies(CC)
    stats = {"listed": len(listed), "todo": len(todo), "read": 0, "turns": 0, "matched": 0, "gaps": 0}
    for key in todo[:max_docs]:
        if budget.exhausted():
            break
        try:
            try:
                capture, data = fetch(client, key, listed[key])
            except ValueError:
                if live is None:
                    raise
                capture, data = fetch_live(live, key, listed[key])
            text = ac.pdf_text(data)
        except (FetchError, ValueError) as e:
            why = "{0} ({1})".format(getattr(e, "url", ""), getattr(e, "cause", "")) if isinstance(e, FetchError) else str(e)
            gap(conn, today, "Diario {0} n {1}: {2}".format(key[0], key[1], why[-240:]), log)
            stats["gaps"] += 1
            continue
        except Exception as e:  # noqa: BLE001 - one bad PDF is a gap
            gap(conn, today, "Diario {0} n {1}: no text ({2})".format(key[0], key[1], type(e).__name__), log)
            stats["gaps"] += 1
            continue
        turns = dd_turns(text)
        members, matched = store(conn, taxes, key, capture, turns, deputies(conn, key[0]), today)
        log("  Diario {0} n {1}: {2} contribution(s), {3} on our ground".format(key[0], key[1], members, matched))
        stats["read"] += 1
        stats["turns"] += members
        stats["matched"] += matched
    stats["left"] = stats["todo"] - stats["read"] - stats["gaps"]
    return stats


# --- recent sittings from the Chamber's own servers --------------------------------
#
# 18 December 2026: the archive holds few Diarios after 2024 (2025: 8
# sittings read, 2026: 2), and the Chamber's servers answer the Mac Mini
# again. For each day with a Diputados vote since RECENT_FROM whose Diario is
# not read, the day's first vote page on votaciones.hcdn.gob.ar names its
# sitting ('Período 143 - Reunión 22 - Acta 2'); the sitting's Diario is then
# asked at www4 under the name the archive shows the Chamber uses
# (periodo-<P>/diario_<YYYYMMDD><R>.pdf, the sitting's first day). Two
# requests a sitting, robots.txt first, 5 s apart; the Mini only (AR4).

RECENT_FROM = "2024-01-01"
VOTE_PAGE = "https://votaciones.hcdn.gob.ar/votacion/{0}"
DIARIO_URL = "https://{3}.hcdn.gob.ar/dependencias/dtaquigrafos/diarios/periodo-{0}/diario_{1}{2}.pdf"
DIARIO_HOSTS = ("www3", "www4")     # www3 from 2025 (the archive's copies), www4 before
_MEETING = re.compile(r"Per[ií]odo\s+(\d+)\s*-\s*Reuni[oó]n\s+(\d+)")


def vote_days(conn, since=RECENT_FROM):
    """[(date, first acta id)] of the days with a Diputados vote since `since`."""
    return [(d, a) for d, a in conn.execute(
        "SELECT date, MIN(acta_id) FROM ar_divisions WHERE chamber='diputados' AND date >= ? "
        "AND acta_id IS NOT NULL GROUP BY date ORDER BY date", (since,))]


def meeting_of(page):
    m = _MEETING.search(re.sub(r"<[^>]+>", " ", page or ""))
    return (int(m.group(1)), int(m.group(2))) if m else None


def recent(conn, client, today, budget, log=print, since=RECENT_FROM):
    have = done(conn)
    read_dates = {d.split("/")[1] for d in have}
    days = [(d, a) for d, a in vote_days(conn, since) if d not in read_dates]
    taxes = cs.load_taxonomies(CC)
    stats = {"days": len(days), "sittings": 0, "read": 0, "turns": 0, "matched": 0, "gaps": 0, "missing": 0}
    sittings = {}
    for date, acta in days:
        if budget.exhausted():
            break
        try:
            page = client.get_text(VOTE_PAGE.format(acta), FEED, "ar-votacion-{0}".format(acta))
        except FetchError as e:
            gap(conn, today, "vote page {0} ({1}): {2} ({3})".format(acta, date, getattr(e, "url", ""),
                                                                    getattr(e, "cause", "")), log)
            stats["gaps"] += 1
            break                       # a refusal ends the step for the run
        meet = meeting_of(page)
        if meet and meet not in sittings:
            sittings[meet] = date       # the sitting's first day with a vote
    stats["sittings"] = len(sittings)
    for (period, reunion), date in sorted(sittings.items(), key=lambda kv: kv[1]):
        key = (date, reunion)
        if "diputados/{0}/{1}".format(*key) in have or budget.exhausted():
            continue
        # a sitting runs past midnight: its first vote may carry the next day's date
        day = datetime.date.fromisoformat(date)
        tries = [(h, d) for d in (day, day - datetime.timedelta(days=1)) for h in DIARIO_HOSTS]
        data, url, refused = None, None, None
        for host, d in tries:
            if "diputados/{0}/{1}".format(d.isoformat(), reunion) in have:
                data = b""
                break
            url = DIARIO_URL.format(period, d.strftime("%Y%m%d"), reunion, host)
            try:
                data = client.get_bytes(url, FEED, "ar-diario-live-{0}-{1}".format(d.isoformat(), reunion),
                                        timeout=180)
                key = (d.isoformat(), reunion)
                break
            except FetchError as e:
                if getattr(getattr(e, "cause", None), "code", None) == 404:
                    continue
                refused = e
                break
        if refused is not None:
            gap(conn, today, "Diario {0} n {1}: {2} ({3})".format(date, reunion, url, getattr(refused, "cause", "")), log)
            stats["gaps"] += 1
            break
        if data == b"":
            log("  Diario {0} n {1}: already read under {2}".format(date, reunion, d.isoformat()))
            continue                    # read already under the day before
        if data is None:
            log("  Diario {0} n {1}: not published (www3/www4, that day or the day before)".format(date, reunion))
            stats["missing"] += 1
            continue
        date = key[0]
        if data[:5] != b"%PDF-" or not opens(data):
            gap(conn, today, "Diario {0} n {1}: {2} is cut short or not a PDF".format(date, reunion, url), log)
            stats["gaps"] += 1
            continue
        try:
            turns = dd_turns(ac.pdf_text(data))
        except Exception as e:  # noqa: BLE001 - one bad PDF is a gap
            gap(conn, today, "Diario {0} n {1}: no text ({2})".format(date, reunion, type(e).__name__), log)
            stats["gaps"] += 1
            continue
        members, matched = store(conn, taxes, key, (None, url), turns, deputies(conn, date), today)
        log("  Diario {0} n {1}: {2} contribution(s), {3} on our ground ({4})".format(date, reunion, members, matched, url.split("/")[2]))
        stats["read"] += 1
        stats["turns"] += members
        stats["matched"] += matched
    return stats


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--max-docs", type=int, default=400)
    ap.add_argument("--budget-seconds", type=float, default=drain.DEFAULT_S)
    ap.add_argument("--raw-dir")
    ap.add_argument("--date")
    ap.add_argument("--recent", action="store_true",
                    help="also read sittings since RECENT_FROM from the Chamber's own servers "
                         "(the Mac Mini only, AR4; not while the HCDN hold is on)")
    ap.add_argument("--live-fallback", action="store_true",
                    help="a sitting with no whole archived copy is asked of www4.hcdn.gob.ar itself "
                         "(the Mac Mini only, AR4; not while the HCDN hold is on)")
    args = ap.parse_args(argv)
    today = args.date or datetime.date.today().isoformat()
    conn = ar_store.ensure_schema(db.init_db(db.connect(args.db)))
    cs.ensure_schema(conn, [CC])
    live = None
    if args.live_fallback:
        from src import hcdn_hold
        from src.robots_guard import GuardedClient
        if not hcdn_hold.held(today):
            live = GuardedClient(make_client(args.raw_dir), FEED)
    budget = drain.Budget(args.budget_seconds)
    stats = run(conn, make_client(args.raw_dir), today, budget, args.max_docs, live=live)
    if args.recent:
        from src import hcdn_hold
        from src.robots_guard import GuardedClient
        if hcdn_hold.held(today):
            print("ar-wayback-diarios --recent: the HCDN hold is on; nothing asked")
        else:
            r = recent(conn, GuardedClient(make_client(args.raw_dir), FEED), today, budget)
            print("ar-wayback-diarios --recent: {days} day(s) with votes unread, {sittings} sitting(s); "
                  "{read} Diario(s) read from the Chamber's servers, {turns} contribution(s), {matched} on our ground; "
                  "{missing} not published; {gaps} gap(s)".format(**r))
            if stats is not None:
                stats["gaps"] += r["gaps"]
    conn.commit()
    conn.close()
    if stats is None:
        return GAPS_EXIT
    print("ar-wayback-diarios: {listed} sitting(s) listed, {todo} to read; {read} read this run, "
          "{turns} contribution(s), {matched} on our ground; {gaps} gap(s); {left} left".format(**stats))
    return GAPS_EXIT if stats["gaps"] else 0


if __name__ == "__main__":
    sys.exit(main())
