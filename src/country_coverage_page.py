"""Data health for the country editions: /<code>/coverage.html.

Christopher, 28 October 2026 ("Start A3"): the UK parity tracker's package
A3. The UK's Data health page (src/coverage_page.py, "Coverage") shows when
each source last ran, the gaps runs recorded in the last 14 days, and what
the store holds. Every country's runs and gaps are already in the same store
(source_runs, gaps), and so are its tables; this module picks out the
edition's own and draws them with the UK's page():

  * runs: a source_runs name that starts with the country's name or its code
    ("Germany weekly", "FR chamber", "MX states"), plus the edition's own
    extra names (Canada's provinces, the Latin American monitor's jobs);
  * gaps: a feed that starts "<cc>-" (Canada's "prov-" too);
  * tables: every "<cc>_..." table, and every shared table with a cc column
    counted for the edition's countries only, with the newest of its
    last_seen / seen / date columns.

Read-only; nothing is inferred about a source the store does not name.

    write(site_dir, code, name, conn, today) -> [paths]
"""

from __future__ import annotations

import datetime
import os
import re

from src import coverage_page as cv

EXTRA_RUNS = {"ca": ("Provinces",), "latam": ("Latam",), "us": ("US ",), "eu": ("EU ",)}
EXTRA_FEEDS = {"ca": ("prov-",)}
DATE_COLS = ("last_seen", "seen", "date", "dated", "voted", "first_seen")
WHAT = (("_members", "Members"), ("_rollcalls", "Recorded votes"), ("_votes", "Votes"), ("_positions", "Members' votes"),
        ("_bills", "Bills"), ("_agenda", "Agenda"), ("_speeches", "Speeches"), ("_questions", "Written questions"),
        ("_pq", "Written questions"), ("_committees", "Committees"), ("_sittings", "Sittings"), ("_items", "Items"),
        ("_petitions", "Petitions"), ("_courts", "Court rulings"), ("_judgments", "Judgments"))


def _rows(conn, sql, args=()):
    try:
        return conn.execute(sql, args).fetchall()
    except Exception:                                       # noqa: BLE001
        return []


def _names(code):
    from src import country_site
    ccs = country_site.members(code)
    names = {country_site.name_of(code)} | {country_site._cc_name(cc) for cc in ccs}
    return ccs, {n for n in names if n}


def _what(table, cc):
    rest = table[len(cc):]
    for suffix, label in WHAT:
        if rest.startswith(suffix):
            return label
    return rest.strip("_").replace("_", " ").capitalize() or table


def collect(conn, code, today=None):
    today = today or datetime.date.today()
    ccs, names = _names(code)
    prefixes = tuple(n + " " for n in names) + tuple(cc.upper() + " " for cc in ccs) + EXTRA_RUNS.get(code, ())
    runs = [{"s": s, "r": (r or "")[:19], "n": n or ""} for s, r, _rid, n in _rows(
        conn, "SELECT source, last_run, run_id, note FROM source_runs ORDER BY source") if s.startswith(prefixes)]
    feeds = tuple(cc + "-" for cc in ccs) + EXTRA_FEEDS.get(code, ())
    since = (today - datetime.timedelta(days=cv.GAP_DAYS)).isoformat()
    gaps = {}
    for edition, feed, detail in _rows(conn, "SELECT edition, feed, detail FROM gaps WHERE edition >= ? ORDER BY edition DESC", (since,)):
        if not (feed or "").startswith(feeds):
            continue
        g = gaps.setdefault(feed, {"f": feed, "n": 0, "last": edition, "ex": []})
        g["n"] += 1
        if len(g["ex"]) < 3 and detail not in g["ex"]:
            g["ex"].append((detail or "")[:240])
    tables = []
    names_all = [r[0] for r in _rows(conn, "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
    for t in names_all:
        cols = [c[1] for c in _rows(conn, "PRAGMA table_info({0})".format(t))]
        newest_col = next((c for c in DATE_COLS if c in cols), None)
        own = next((cc for cc in ccs if t.startswith(cc + "_")), None)
        if own:
            where, args, what = "", (), _what(t, own) + ("" if len(ccs) == 1 else " ({0})".format(own.upper()))
        elif "cc" in cols:
            where, args = " WHERE cc IN ({0})".format(",".join("?" * len(ccs))), tuple(ccs)
            what = t.replace("_", " ").capitalize() + " (shared table, this edition's rows)"
        else:
            continue
        n = _rows(conn, "SELECT COUNT(*) FROM {0}{1}".format(t, where), args)
        if not n or not n[0][0]:
            continue
        newest = _rows(conn, "SELECT MAX({0}) FROM {1}{2}".format(newest_col, t, where), args)[0][0] if newest_col else None
        tables.append({"t": t, "w": what, "n": n[0][0], "d": str(newest)[:10] if newest else None})
    tables.sort(key=lambda x: (x["w"].startswith(tuple(w for _s, w in WHAT)) is False, x["t"]))
    from src import access_requests as ar
    asks = ar.for_cc(ar.load(), set(ccs))
    return {"runs": runs, "gaps": ar.tag(sorted(gaps.values(), key=lambda g: (-g["n"], g["f"])), asks), "tables": tables,
            "access": asks, "gap_days": cv.GAP_DAYS, "built": today.isoformat()}


def write(site_dir, code, name, conn, today):
    from src import brand, home_page
    path = os.path.join(site_dir, code, "coverage.html")
    if os.path.exists(path):
        os.remove(path)
    if conn is None:
        return []
    today = today if isinstance(today, datetime.date) else datetime.date.fromisoformat(str(today)[:10])
    data = collect(conn, code, today)
    if not data["runs"] and not data["tables"]:
        return []
    hint = "e.g. " + ", ".join(sorted({re.split(r"\s", r["s"])[-1] for r in data["runs"]})[:3]) if data["runs"] else "a source"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(brand.inject(cv.page(data, "Coverage · " + name, hint)), "{0}/coverage.html".format(code)))
    return [path]
