#!/usr/bin/env python3
"""Switzerland: the Federal Assembly committees' press releases, decision by decision.

    python3 tools/ch_committee_releases.py                       # new and changed releases
    python3 tools/ch_committee_releases.py --budget-seconds 600
    python3 tools/ch_committee_releases.py --discover-archive    # ask the Wayback index again
    python3 tools/ch_committee_releases.py --reclassify          # re-derive areas, no network
    python3 tools/ch_committee_releases.py --dry-run

29 October 2026 (Chris: "fill all gaps we can including exploring alternative
methods"). The parity tracker's Swiss committees cells were BLOCKED: a Swiss
committee meets in private, and its agendas, minutes and evidence are
confidential by law (Parliament Act, Art. 47 ParlG). What each committee DOES
publish, after every meeting, is a press release with its decisions: the
bills it adopted and by how many votes, the motions it tabled, the
initiatives it gave or refused effect, each citing the business number
(Geschäftsnummer, '25.082'). This reads those.

THE SOURCE. https://www.parlament.ch/press-releases/Pages/mm-<committee>-<n|s>-
<YYYY-MM-DD>.aspx ('mm-sgk-n-2026-08-21'), read in German (?lang=1031), the
language the Swiss edition reads its business titles in. robots.txt
(asked every run, src/robots_guard) disallows only /_layouts/, /_vti_bin/,
/_catalogs/ and /publish/. parlament.ch's terms: every item shown cites its
release. One request every 2.5 seconds; a 403, 429 or challenge stops the
run (the rest waits a week), never retried around.

FINDING THEM. Three routes, all to the same pages on parlament.ch:
  * sitemap0.xml lists the recent releases with their lastmod (84 on 29
    October 2026, back to March 2026): a release never read, or whose lastmod
    has moved, is read.
  * Each release links the committee's earlier releases on the same business
    ('siehe Medienmitteilungen vom 17. April 2026'); a link to one not held is
    queued.
  * For the backfill (the current legislature, from the Wintersession of
    4 December 2023), the Internet Archive's CDX index of the press-release
    folder (web.archive.org/cdx: discovery only, never the archived copy;
    approved by Chris on 29 October 2026, "Yes it can"):
    about 630 committee releases since December 2023 on 29 October 2026. The
    site's own news search runs through /_vti_bin/, which robots.txt
    disallows, so it is not used. Asked on the first run and again with
    --discover-archive.
Discovered releases wait as status 'queued' and drain newest first within
the budget (tools/collector_budget.sh), so a backfill spreads over a few
weekly runs and says so.

THE SHAPE. ch_committee_releases, one row per release (read once, again only
when the sitemap's lastmod moves; 'missing' for a 404). ch_committee_decisions,
one row per decision: each <h2> section of the release (the first under the
release's own title, with its lead), and, where a section cites several
businesses ('Weitere Geschäfte'), one row per business with the paragraphs
that cite it. The closing 'Die Kommission tagte am ...' line and the
contacts box (staff names and telephone numbers) are never stored.

CLASSIFICATION. As the Swiss speeches are (tools/ch_chamber.py): the German
list (taxonomy-atch), passage by passage, the section heading as the title
(tier 1 in a passage, or tier 2 under a tier-1 heading), with the 'IVG'
false friend masked (#104). A decision on a business config/watchlist-ch.yaml
watches takes its areas too. The page (src/country_committees_page.py) adds
the stored business's own areas (ch_businesses).
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import ch_store, db, drain  # noqa: E402
from src import chamber_store as cs  # noqa: E402
from src.http import FetchError, HostClosed, HttpClient, RobotsRefused, refusal_status  # noqa: E402
from src.robots_guard import guard  # noqa: E402

FEED = "ch-committee-releases"
SITE = "https://www.parlament.ch"
SITEMAP = SITE + "/sitemap0.xml"
PAGE = SITE + "/press-releases/Pages/{0}.aspx"
LANG = "?lang=1031"                        # German
CDX = ("https://web.archive.org/cdx/search/cdx?url=parlament.ch/press-releases/Pages/mm-"
       "&matchType=prefix&fl=original&collapse=urlkey&from={0}")
SINCE = "2023-12-04"                       # the 52nd legislature's first session
THROTTLE = 2.5

# 'mm-sgk-n-2026-08-21', 'mm-gpk-ns-2026-01-27', 'mm-rk-s-2025-02-18-2'. Not the
# delegations ('mm-int', 'mm-efta', 'mm-del-d'), whose releases are visits.
KEY = re.compile(r"(?i)/press-releases/Pages/(mm-([a-z]+)-(n|s|ns)-(\d{4}-\d{2}-\d{2})(?:-[a-z0-9]+)?)\.aspx")
SHOWN = {"SIK": "SiK"}

TITLE = re.compile(r'(?is)<h1[^>]*class="[^"]*heading-content[^"]*"[^>]*>(.*?)</h1>')
LEAD = re.compile(r'(?is)<p[^>]*class="[^"]*\blead\b[^"]*"[^>]*>(.*?)</p>')
# The release itself: the Content field, never MMInformation (the contacts).
CONTENT = re.compile(r'(?is)<div[^>]*id="[^"]*_Content_[a-z]{2}__ControlWrapper_RichHtmlField"[^>]*>(.*?)</div>')
H2 = re.compile(r"(?is)<h2[^>]*>(.*?)</h2>")
PARA = re.compile(r"(?is)</p>|</li>|<br\s*/?>\s*<br\s*/?>")
DATED = re.compile(r'(?is)<p[^>]*class="[^"]*article-date[^"]*"[^>]*>\s*\w+,\s*(\d{1,2})\.\s*(\w+)\s+(\d{4})')
MONTHS = {m: n for n, m in enumerate(("januar", "februar", "märz", "april", "mai", "juni", "juli", "august",
                                      "september", "oktober", "november", "dezember"), 1)}
TAGGED = re.compile(r"(?i)^die kommission (tagte|hat am\b.*\bgetagt\.?$)|^die (sitzung|kommission) fand am ")
# A business number: '25.082', '26.4067', '19.320'; never part of a date ('21.08.2026').
NUMBER = re.compile(r"(?<![\d.])(\d{2})\.(\d{3,4})(?![\d]|\.\d)")


def business_id(short, today=None):
    """'25.082' -> 20250082; '98.015' -> 19980015 (a year ahead of today is the 1900s)."""
    year, rest = short.split(".")
    now = (today or datetime.date.today()).year % 100
    century = 2000 if int(year) <= now + 1 else 1900
    return (century + int(year)) * 10000 + int(rest)


def numbers(text):
    out = []
    for m in NUMBER.finditer(text or ""):
        n = "{0}.{1}".format(m.group(1), m.group(2))
        if n not in out:
            out.append(n)
    return out


def parse_key(key):
    """'mm-sgk-n-2026-08-21' -> ('SGK-N', 'N', '2026-08-21'), else None."""
    m = KEY.search("/press-releases/Pages/{0}.aspx".format(key))
    if not m:
        return None
    acr, council, day = m.group(2).upper(), m.group(3).upper(), m.group(4)
    return "{0}-{1}".format(SHOWN.get(acr, acr), council), council, day


def sitemap_keys(xml):
    """{key: lastmod} for the committee releases a sitemap lists."""
    out = {}
    for m in re.finditer(r"(?is)<url>\s*<loc>([^<]+)</loc>\s*(?:<lastmod>([^<]+)</lastmod>)?", xml or ""):
        k = KEY.search(m.group(1))
        if k:
            out[k.group(1).lower()] = (m.group(2) or "").strip()
    return out


def link_keys(text):
    return sorted({m.group(1).lower() for m in KEY.finditer(text or "")})


def clean(text):
    return " ".join((text or "").replace("\u200b", "").split())


def published(markup):
    """The release's own date ('Freitag, 21. August 2026 16h30'), ISO, or None.
    It wins over the address's, which is sometimes mistyped ('mm-kv-s-2044-07-08')."""
    m = DATED.search(markup or "")
    if not m or m.group(2).lower() not in MONTHS:
        return None
    try:
        return datetime.date(int(m.group(3)), MONTHS[m.group(2).lower()], int(m.group(1))).isoformat()
    except ValueError:
        return None


def parse(markup):
    """{'title', 'date', 'sections': [{'heading', 'paras'}]} or None when the page has no release."""
    body = CONTENT.search(markup or "")
    if not body:
        return None
    title = clean(cs.html_text((TITLE.search(markup) or [None, ""])[1]))
    lead = LEAD.search(markup)
    parts = H2.split(body.group(1))
    sections = [(title, parts[0])] + [(parts[i], parts[i + 1]) for i in range(1, len(parts) - 1, 2)]
    out = []
    for n, (heading, chunk) in enumerate(sections):
        paras = [" ".join(cs.html_text(p).split()) for p in PARA.split(chunk)]
        paras = [p for p in paras if p and p != "​" and not TAGGED.match(p)]
        if n == 0 and lead:
            first = " ".join(cs.html_text(lead.group(1)).split())
            paras = ([first] if first else []) + paras
        if paras:
            out.append({"heading": clean(cs.html_text(heading)) or title, "paras": paras})
    return {"title": title, "date": published(markup), "sections": out}


def decisions(sections):
    """[(seq, business short number or '', heading, text)]: a section is one
    decision, or one per business where it cites several."""
    out = []
    for seq, s in enumerate(sections):
        cited = numbers(" ".join(s["paras"]))
        if len(cited) <= 1:
            out.append((seq, cited[0] if cited else "", s["heading"], "\n".join(s["paras"])))
            continue
        for num in cited:
            out.append((seq, num, s["heading"], "\n".join(p for p in s["paras"] if num in numbers(p))))
    return out


_TAXES = []


def taxes():
    """The German list, as tools/ch_chamber.py reads a German speech."""
    if not _TAXES:
        by_file = cs.load_taxonomies("ch", by_file=True)
        _TAXES.extend([by_file["taxonomy-atch.yaml"]] if "taxonomy-atch.yaml" in by_file else by_file.values())
    return _TAXES


def mask(text):
    """'IVG' is the disability-insurance law here unless the paragraph speaks
    of pregnancy or abortion (tools/ch_chamber.py, #104)."""
    from tools import ch_chamber
    return ch_chamber.mask(text)


def classify(heading, text, short=""):
    title = cs.classify_title(taxes(), heading)
    m = cs.classify_speech(taxes(), mask("{0}\n{1}".format(heading, text)), title)
    areas, terms, tier = set(m.areas), list(m.terms), m.tier
    if short:
        watched, hit = ch_store.watch_areas(business_id(short))
        if watched:
            areas.update(int(a) for a in watched)
            terms.append(hit)
            tier = tier or 1
    return sorted(areas), terms, (tier if areas else None)


def store_release(conn, key, url, lastmod, via, parsed, today):
    committee, council, day = parse_key(key)
    old = conn.execute("SELECT first_seen, found_by FROM ch_committee_releases WHERE release_key = ?",
                       (key,)).fetchone()
    rows = decisions(parsed["sections"]) if parsed else []
    conn.execute("DELETE FROM ch_committee_decisions WHERE release_key = ?", (key,))
    all_areas = set()
    for seq, short, heading, text in rows:
        areas, terms, tier = classify(heading, text, short)
        all_areas.update(areas)
        conn.execute("INSERT OR REPLACE INTO ch_committee_decisions (release_key, seq, short_number, business_id, "
                     "heading, text, areas, matched_terms, tier) VALUES (?,?,?,?,?,?,?,?,?)",
                     (key, seq, short, business_id(short) if short else None, heading, text,
                      ch_store.dumps(areas), json.dumps(terms, ensure_ascii=False), tier))
    conn.execute("INSERT OR REPLACE INTO ch_committee_releases (release_key, url, committee, council, date, title, "
                 "lang, lastmod, found_by, status, decisions, areas, first_seen, last_seen) "
                 "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                 (key, url, committee, council, (parsed or {}).get("date") or day,
                  parsed["title"] if parsed else None, "de", lastmod,
                  (old[1] if old and old[1] else via) or "sitemap",
                  "read" if parsed else "missing", len(rows), ch_store.dumps(sorted(all_areas)),
                  old[0] if old else today, today))
    return len(rows), bool(all_areas)


def queue(conn, key, lastmod, via, today):
    """Hold a discovered release as 'queued' until a run reads it."""
    committee, council, day = parse_key(key)
    conn.execute("INSERT OR IGNORE INTO ch_committee_releases (release_key, url, committee, council, date, lastmod, "
                 "found_by, status, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?)",
                 (key, PAGE.format(key), committee, council, day, lastmod, via, "queued", today, today))


def reclassify(conn, log=print):
    n = 0
    for key, seq, short, heading, text in conn.execute(
            "SELECT release_key, seq, short_number, heading, text FROM ch_committee_decisions").fetchall():
        areas, terms, tier = classify(heading, text, short)
        conn.execute("UPDATE ch_committee_decisions SET areas = ?, matched_terms = ?, tier = ? "
                     "WHERE release_key = ? AND seq = ? AND short_number = ?",
                     (ch_store.dumps(areas), json.dumps(terms, ensure_ascii=False), tier, key, seq, short))
        n += 1
    for (key,) in conn.execute("SELECT release_key FROM ch_committee_releases").fetchall():
        got = set()
        for (a,) in conn.execute("SELECT areas FROM ch_committee_decisions WHERE release_key = ?", (key,)):
            got.update(json.loads(a or "[]"))
        conn.execute("UPDATE ch_committee_releases SET areas = ? WHERE release_key = ?",
                     (ch_store.dumps(sorted(got)), key))
    conn.commit()
    log("ch-committee-releases: {0} decision(s) reclassified".format(n))
    return n


def pull(conn, client, today, since=SINCE, budget=None, archive=None, limit=None, log=print):
    """Read what is new; returns the run's counts. `archive` True asks the
    Wayback index, None asks it only when no release was ever found there."""
    s = {"sitemap": 0, "archive": 0, "linked": 0, "read": 0, "ours": 0, "missing": 0, "gaps": 0,
         "stopped": None}
    held = {k: (lm or "", st) for k, lm, st in conn.execute(
        "SELECT release_key, lastmod, status FROM ch_committee_releases")}

    def gap(detail):
        s["gaps"] += 1
        db.record_gap(conn, FEED, detail)

    try:
        listed = {k: lm for k, lm in sitemap_keys(client.get_text(SITEMAP, FEED, "sitemap0", archive=False)).items()
                  if parse_key(k)[2] >= since}
    except (RobotsRefused, HostClosed) as exc:
        gap("sitemap not read: {0}".format(str(exc)[:120]))
        return s
    except FetchError as exc:
        gap("sitemap unreadable: {0}".format(str(exc)[:120]))
        listed = {}
    s["sitemap"] = len(listed)
    todo = {}
    for k, lm in listed.items():
        old = held.get(k)
        if old is None or old[1] == "queued" or (lm and old[0] != lm and old[1] == "read"):
            todo[k] = (lm, "sitemap")
    ever = conn.execute("SELECT 1 FROM ch_committee_releases WHERE found_by = 'archive' LIMIT 1").fetchone()
    if archive or (archive is None and not ever):
        try:
            got = client.get_text(CDX.format(since[:4]), FEED, "wayback-cdx", archive=False, timeout=180)
            for k in link_keys(got):
                if parse_key(k)[2] >= since and k not in held and k not in todo:
                    queue(conn, k, None, "archive", today)
                    s["archive"] += 1
            conn.commit()
        except FetchError as exc:
            gap("the Wayback index unreadable (the backfill waits): {0}".format(str(exc)[:120]))
    for k, st in conn.execute("SELECT release_key, status FROM ch_committee_releases WHERE status = 'queued'"):
        todo.setdefault(k, (held.get(k, ("",))[0] or None, None))
    order = sorted(todo, key=lambda k: (parse_key(k)[2], k), reverse=True)
    log("ch-committee-releases: {0} in the sitemap, {1} queued from the Wayback index; {2} to read".format(
        s["sitemap"], s["archive"], len(order)))
    done = 0
    while order:
        key = order.pop(0)
        if limit is not None and done >= limit:
            s["stopped"] = "limit"
            break
        if budget is not None and budget.exhausted():
            log(budget.disclose("press releases", done))
            s["stopped"] = "budget"
            break
        lm, via = todo[key]
        url = PAGE.format(key)
        try:
            markup = client.get_text(url + LANG, FEED, key, archive=False)
        except (RobotsRefused, HostClosed) as exc:
            gap("{0}: stopped: {1}".format(key, str(exc)[:120]))
            s["stopped"] = "refused"
            break
        except FetchError as exc:
            if refusal_status(exc):
                gap("{0}: refused ({1}); the run stops, the rest waits a week".format(key, refusal_status(exc)))
                s["stopped"] = "refused"
                break
            if re.search(r"\b404\b", str(getattr(exc, "cause", exc))):
                store_release(conn, key, url, lm, via, None, today)
                s["missing"] += 1
                done += 1
                continue
            gap("{0}: unreadable: {1}".format(key, str(exc)[:120]))
            continue
        parsed = parse(markup)
        if parsed is None or not parsed["sections"]:
            gap("{0}: no release text found on the page".format(key))
            continue
        _n, ours = store_release(conn, key, url, lm, via, parsed, today)
        done += 1
        s["read"] += 1
        s["ours"] += int(ours)
        content = CONTENT.search(markup)
        for k in link_keys(content.group(1) if content else ""):
            if k != key and parse_key(k)[2] >= since and k not in held and k not in todo:
                queue(conn, k, None, "link", today)
                todo[k] = (None, "link")
                order.append(k)
                order.sort(key=lambda x: (parse_key(x)[2], x), reverse=True)
                s["linked"] += 1
        conn.commit()
    conn.commit()
    return s


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--since", default=SINCE)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--budget-seconds", type=float, default=drain.DEFAULT_S)
    ap.add_argument("--limit", type=int)
    ap.add_argument("--discover-archive", action="store_true", help="ask the Wayback index again")
    ap.add_argument("--reclassify", action="store_true", help="re-derive the stored decisions' areas, no network")
    ap.add_argument("--dry-run", action="store_true", help="read into an in-memory store; nothing is kept")
    args = ap.parse_args()
    conn = ch_store.ensure_schema(db.init_db(db.connect(":memory:" if args.dry_run else args.db)))
    if args.reclassify:
        reclassify(conn)
        return 0
    client = guard(HttpClient(raw_dir=args.raw_dir, throttle=THROTTLE), FEED)
    today = datetime.date.today().isoformat()
    s = pull(conn, client, today, since=args.since, budget=drain.Budget(args.budget_seconds),
             archive=True if args.discover_archive else None, limit=args.limit)
    n = lambda sql: conn.execute(sql).fetchone()[0]  # noqa: E731
    print("ch-committee-releases: {0} read ({1} on our ground), {2} missing, {3} newly linked; {4} gap(s){5}".format(
        s["read"], s["ours"], s["missing"], s["linked"], s["gaps"], " (dry run: nothing kept)" if args.dry_run else ""))
    print("  store: {0} release(s) read, {1} queued, {2} decision(s), {3} on our ground".format(
        n("SELECT COUNT(*) FROM ch_committee_releases WHERE status = 'read'"),
        n("SELECT COUNT(*) FROM ch_committee_releases WHERE status = 'queued'"),
        n("SELECT COUNT(*) FROM ch_committee_decisions"),
        n("SELECT COUNT(*) FROM ch_committee_decisions WHERE areas != '[]'")))
    conn.close()
    return 3 if s["gaps"] else 0


if __name__ == "__main__":
    sys.exit(main())
