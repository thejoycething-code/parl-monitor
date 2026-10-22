"""Official statistics on our ground -> stats_releases (22 October 2026).

    python3 tools/stats_watch.py [--db PATH] [--today YYYY-MM-DD]

Run by the Sunday pull (jobs/sunday-pull.sh) after tools/govuk_docs.py, so
the Monday edition can say which statistics on our issues came out last week
and which are coming, with their dates.

Why a separate collector. Chris, 22 October 2026: "are we watching for this
data?" (the abortion statistics behind the Abortion Act anniversary figures),
"we'd be interested also in stats on marriage and conceptions etc." The
monitor saw a DHSC abortion release only once it was published, as a GOV.UK
publication, and never Scotland's or Northern Ireland's; and the date of the
next release, the thing a campaign plans around, was nowhere. Statistical
titles are bland ("Conceptions in England and Wales: 2024"), so they are
matched against their own topic list, config/stats_watch.yaml, not the issue
taxonomy.

Three release calendars, read whole for the window and filtered here:

  1. GOV.UK's release calendar (the Search API, format
     statistics_announcement): every UK department and body, the ONS,
     NISRA and the Northern Ireland departments (1,766 announcements
     dated from 23 October 2026 on). Each carries a release date and a
     state: provisional, confirmed or cancelled. A release whose date has
     passed has come out. Read: announcements with a release date from
     LOOKBACK_DAYS ago to AHEAD_DAYS ahead.
  2. Public Health Scotland's forthcoming publications
     (publichealthscotland.scot/publications/forthcoming-publications/):
     the page embeds its list as JSON (`var data = {"records": [...]}`,
     read by /scripts/forthcoming-search.js). Termination of pregnancy,
     births, teenage pregnancies. robots.txt disallows /media/, not this.
  3. National Records of Scotland's upcoming publications
     (nrscotland.gov.uk/statistics-and-data/upcoming-publications/): an
     HTML table of date and title. Vital events (births, deaths,
     marriages), probable suicides.

Not read: gov.scot (answers 202, a bot challenge, to every request on 22
October 2026) and gov.wales; Wales' figures on our ground come from the ONS
and DHSC, which GOV.UK's calendar carries. Recorded in the edition's gaps
only when a read fails.

WHAT IS STORED. One row per release (key: the GOV.UK path; for PHS and NRS
the source and title, with the date when a title recurs in one read).
previous_date and date_changed_on keep a moved date, so the edition can say
"moved from 26 November"; a cancelled announcement keeps its row with its
state. A release is never deleted: once its date passes it is the record of
what came out.

FAILING LOUD. Every read that failed is a [gap] line and a gaps row for the
coming edition, and the exit status is 1.
"""

from __future__ import annotations

import argparse
import datetime
import html
import json
import os
import re
import sys
import urllib.parse

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, robots_guard, uk_civic_store  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

FEED = "stats_watch"
SEARCH = "https://www.gov.uk/api/search.json"
FIELDS = ("title", "link", "description", "release_timestamp", "statistics_announcement_state",
          "organisations", "public_timestamp", "content_store_document_type")
PAGE = 500
MAX_RESULTS = 6000
PHS_FORTHCOMING = "https://www.publichealthscotland.scot/publications/forthcoming-publications/"
NRS_UPCOMING = "https://www.nrscotland.gov.uk/statistics-and-data/upcoming-publications/"
NRS_BASE = "https://www.nrscotland.gov.uk"
LOOKBACK_DAYS = 14
AHEAD_DAYS = 180
# A recurring title (PHS's "Births in Scotland") dated more than this before
# the new date is last year's edition, not a moved date.
MOVE_MAX_DAYS = 120

_MONTHS = {m: i for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
     "november", "december"], 1)}
_TAG = re.compile(r"<[^>]+>")


# --- topics -----------------------------------------------------------------

class Topic:
    def __init__(self, key, label, areas, patterns, without=()):
        self.key, self.label, self.areas = key, label, list(areas)
        self.patterns = [_compile(p) for p in patterns]
        self.without = [_compile(p) for p in without]

    def matches(self, title):
        return any(p.search(title) for p in self.patterns) and not any(w.search(title) for w in self.without)


def _compile(term):
    """'conception*' -> \\bconception\\w*; '"looked after"' -> \\blooked after\\b.
    Case-insensitive; an all-caps term (IVF, HFEA, AI) stays case-sensitive,
    so 'ai' inside a word or sentence never matches."""
    term = str(term)
    star = term.endswith("*")
    core = re.escape(term.rstrip("*")).replace(r"\ ", r"\s+")
    rx = r"\b" + core + (r"\w*" if star else r"\b")
    return re.compile(rx) if term.rstrip("*").isupper() and len(term.rstrip("*")) <= 5 else re.compile(rx, re.I)


def load_topics(path=None):
    path = path or os.path.join(ROOT, "config", "stats_watch.yaml")
    with open(path, encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)
    topics = [Topic(k, v.get("label", k), v.get("areas", []), v.get("patterns", []), v.get("without", []))
              for k, v in (cfg.get("topics") or {}).items()]
    exclude = [_compile(p) for p in cfg.get("exclude") or []]
    return topics, exclude


def classify(title, topics, exclude):
    """(topic keys, areas) for a title on our ground, or None."""
    title = _text(title)
    if not title or any(x.search(title) for x in exclude):
        return None
    hit = [t for t in topics if t.matches(title)]
    if not hit:
        return None
    areas = []
    for t in hit:
        areas += [a for a in t.areas if a not in areas]
    return [t.key for t in hit], areas


# --- parsing ----------------------------------------------------------------

class Release:
    def __init__(self, key, source, title, producer, release_date, date_text, state, url, description=""):
        self.key, self.source, self.title, self.producer = key, source, title, producer
        self.release_date, self.date_text, self.state = release_date, date_text, state
        self.url, self.description = url, description

    def __repr__(self):
        return "Release({0!r}, {1}, {2})".format(self.title, self.release_date, self.state)


def _text(fragment):
    return html.unescape(" ".join(_TAG.sub(" ", str(fragment or "")).split()))


def parse_date_text(text):
    """'8 December 2026' / '27&nbsp;October 2026' -> '2026-12-08'; a month or a
    season ('November 2026', 'Winter 2026/27') -> None (date_text keeps it)."""
    t = _text(text).replace("\xa0", " ")
    m = re.match(r"^(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})$", t)
    if not m or m.group(2).lower() not in _MONTHS:
        return None
    try:
        return datetime.date(int(m.group(3)), _MONTHS[m.group(2).lower()], int(m.group(1))).isoformat()
    except ValueError:
        return None


def calendar_url(since, until, start=0, count=PAGE):
    q = [("filter_format", "statistics_announcement"),
         ("filter_release_timestamp", "from:{0},to:{1}".format(since, until)),
         ("count", str(count)), ("start", str(start)), ("order", "release_timestamp")]
    q += [("fields", f) for f in FIELDS]
    return SEARCH + "?" + urllib.parse.urlencode(q)


def _producer(r):
    names = []
    for o in r.get("organisations") or []:
        if isinstance(o, dict):
            n = o.get("acronym") or o.get("title")
            if n and n not in names:
                names.append(n)
    return ", ".join(names)


def parse_calendar(payload):
    """GOV.UK search payload -> ([Release], total)."""
    out = []
    for r in (payload or {}).get("results") or []:
        link = r.get("link") or ""
        if not link or not r.get("title"):
            continue
        out.append(Release(
            key=link, source="govuk-calendar", title=_text(r["title"]), producer=_producer(r),
            release_date=(r.get("release_timestamp") or "")[:10] or None,
            date_text=None, state=(r.get("statistics_announcement_state") or "").lower() or None,
            url="https://www.gov.uk" + link if link.startswith("/") else link,
            description=_text(r.get("description"))[:500]))
    return out, int((payload or {}).get("total") or 0)


def parse_phs(page):
    """PHS forthcoming page -> [Release]. The list is the page's own
    `data` object; NotSet='1' means only the month is fixed."""
    m = re.search(r"(?:var|const|let)\s+data\s*=\s*(\{.*?\})\s*;\s*</script>", page or "", re.S)
    if not m:
        return []
    try:
        records = json.loads(m.group(1)).get("records") or []
    except ValueError:
        return []
    out = []
    for r in records:
        title = _text(r.get("Title"))
        when = (r.get("DatePublished") or "")[:10]
        if not title or not when:
            continue
        month_only = str(r.get("NotSet") or "").strip() == "1"
        try:
            d = datetime.date.fromisoformat(when)
        except ValueError:
            continue
        out.append(Release(
            key=None, source="phs", title=title, producer="Public Health Scotland",
            release_date=None if month_only else when,
            date_text="{0} {1}".format(d.strftime("%B"), d.year) if month_only else None,
            state="month only" if month_only else "confirmed", url=PHS_FORTHCOMING,
            description=_text(r.get("Synopsis"))[:500]))
    return _keyed(out)


def parse_nrs(page):
    """NRS upcoming page -> [Release], from its date/title table."""
    out = []
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", page or "", re.S | re.I):
        cells = re.findall(r"<td[^>]*>(.*?)</td>", row, re.S | re.I)
        if len(cells) < 2:
            continue
        when, cell = _text(cells[0]), cells[1]
        title = _text(cell)
        if not title or when.lower() == "date":
            continue
        href = re.search(r'href="([^"]+)"', cell)
        url = urllib.parse.urljoin(NRS_BASE, html.unescape(href.group(1))) if href else NRS_UPCOMING
        iso = parse_date_text(when)
        out.append(Release(key=None, source="nrs", title=title, producer="National Records of Scotland",
                           release_date=iso, date_text=None if iso else when,
                           state="confirmed" if iso else "provisional", url=url))
    return _keyed(out)


def _slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:120]


def _keyed(releases):
    """Key a PHS or NRS release on its title; a title appearing more than
    once in one read (a quarterly dashboard) also takes its date."""
    counts = {}
    for r in releases:
        counts[r.title.lower()] = counts.get(r.title.lower(), 0) + 1
    for r in releases:
        r.key = "{0}:{1}".format(r.source, _slug(r.title))
        if counts[r.title.lower()] > 1:
            r.key += ":" + (r.release_date or _slug(r.date_text or ""))
    return releases


# --- the sweep --------------------------------------------------------------

class Sweep:
    def __init__(self, client, conn, topics, exclude, today, log=print):
        self.client, self.conn = client, conn
        self.topics, self.exclude = topics, exclude
        self.today, self.today_iso = today, today.isoformat()
        self.since = (today - datetime.timedelta(days=LOOKBACK_DAYS)).isoformat()
        self.until = (today + datetime.timedelta(days=AHEAD_DAYS)).isoformat()
        self.log = log
        self.gaps = []
        self.stats = {}

    def gap(self, detail):
        self.gaps.append(detail)
        self.log("  [gap] {0}: {1}".format(FEED, detail))

    def govuk(self):
        out, start = [], 0
        while start < MAX_RESULTS:
            try:
                payload = self.client.get_json(calendar_url(self.since, self.until, start), FEED,
                                               "calendar-{0}".format(start))
            except FetchError as exc:
                self.gap("GOV.UK release calendar failed at {0}: {1}".format(start, str(exc)[:160]))
                break
            got, total = parse_calendar(payload)
            out.extend(got)
            start += PAGE
            if not got or start >= total:
                break
        if not out and not self.gaps:
            self.gap("GOV.UK release calendar answered but held no announcements")
        self.stats["govuk"] = len(out)
        return out

    def phs(self):
        try:
            page = self.client.get_text(PHS_FORTHCOMING, FEED, "phs-forthcoming")
        except FetchError as exc:
            self.gap("Public Health Scotland forthcoming publications unreadable: {0}".format(str(exc)[:160]))
            return []
        out = parse_phs(page)
        if not out:
            self.gap("Public Health Scotland forthcoming page answered but no list parsed (layout changed?)")
        self.stats["phs"] = len(out)
        return out

    def nrs(self):
        try:
            page = self.client.get_text(NRS_UPCOMING, FEED, "nrs-upcoming")
        except FetchError as exc:
            self.gap("National Records of Scotland upcoming publications unreadable: {0}".format(str(exc)[:160]))
            return []
        out = parse_nrs(page)
        if not out:
            self.gap("National Records of Scotland upcoming page answered but no table parsed (layout changed?)")
        self.stats["nrs"] = len(out)
        return out

    def store(self, r, topic_keys, areas):
        old = self.conn.execute("SELECT release_date, previous_date, date_changed_on FROM stats_releases "
                                "WHERE key = ?", (r.key,)).fetchone()
        previous, changed = (old[1], old[2]) if old else (None, None)
        if old and old[0] and r.release_date and old[0] != r.release_date:
            gap_days = abs((datetime.date.fromisoformat(r.release_date)
                            - datetime.date.fromisoformat(old[0])).days)
            if gap_days <= MOVE_MAX_DAYS:
                previous, changed = old[0], self.today_iso
            else:                       # next year's edition of a recurring title
                previous, changed = None, None
        self.conn.execute(
            "INSERT INTO stats_releases (key, source, title, producer, release_date, date_text, state, url, "
            "topics, areas, first_seen, last_seen, previous_date, date_changed_on, description) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(key) DO UPDATE SET title=excluded.title, "
            "producer=excluded.producer, release_date=excluded.release_date, date_text=excluded.date_text, "
            "state=excluded.state, url=excluded.url, topics=excluded.topics, areas=excluded.areas, "
            "last_seen=excluded.last_seen, previous_date=excluded.previous_date, "
            "date_changed_on=excluded.date_changed_on, description=excluded.description",
            (r.key, r.source, r.title, r.producer, r.release_date, r.date_text, r.state, r.url,
             json.dumps(topic_keys), json.dumps(areas), self.today_iso, self.today_iso, previous, changed,
             r.description))
        return bool(changed and changed == self.today_iso)

    def run(self):
        releases = self.govuk() + self.phs() + self.nrs()
        kept = moved = dropped = 0
        for r in releases:
            got = classify(r.title, self.topics, self.exclude)
            if not got:
                # Off our ground now (the topic list was tightened): a stored row
                # for it goes, or the edition would list it for ever.
                dropped += self.conn.execute("DELETE FROM stats_releases WHERE key = ?", (r.key,)).rowcount
                continue
            kept += 1
            moved += self.store(r, *got)
        self.conn.commit()
        self.stats["matched"], self.stats["moved"], self.stats["dropped"] = kept, moved, dropped
        uk_civic_store.record_run(self.conn, FEED, self.today_iso, not self.gaps, len(releases), kept,
                                  "; ".join(self.gaps)[:500] or None)
        return kept


def write_gaps(conn, today, gaps):
    """The run's gaps, as rows for the edition the Sunday pull feeds."""
    edition = _week(today)
    for detail in gaps:
        conn.execute("INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?,?,?)", (edition, FEED, detail))
    conn.commit()
    return edition


def _week(today):
    if today.weekday() == 6:
        return (today + datetime.timedelta(days=1)).isoformat()
    return (today - datetime.timedelta(days=today.weekday())).isoformat()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--today", help="YYYY-MM-DD (tests and replays)")
    args = ap.parse_args(argv)
    today = datetime.date.fromisoformat(args.today) if args.today else datetime.date.today()
    conn = db.init_db(db.connect(args.db))
    client = robots_guard.guard(HttpClient(raw_dir=os.path.join(ROOT, "data", "raw")), FEED)
    topics, exclude = load_topics()
    sweep = Sweep(client, conn, topics, exclude, today)
    try:
        sweep.run()
    except Exception as exc:                                # noqa: BLE001
        sweep.gap("sweep failed: {0}".format(str(exc)[:200]))
    write_gaps(conn, today, sweep.gaps)
    s = sweep.stats
    print("stats_watch: {0} on our ground ({1}); {2} date(s) moved; {3} gap(s)".format(
        s.get("matched", 0), ", ".join("{0} {1}".format(k, s[k]) for k in ("govuk", "phs", "nrs") if k in s),
        s.get("moved", 0), len(sweep.gaps)))
    return 1 if sweep.gaps else 0


if __name__ == "__main__":
    sys.exit(main())
