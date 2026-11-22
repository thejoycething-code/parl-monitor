"""The campaigns calendar: every upcoming moment on our issues, as a page and a feed a calendar app subscribes to.

    from src import moments
    got = moments.gather(conn, today)
    moments.write(site_dir, conn, today)      # calendar.html and calendar.ics

Chris, 22 November 2026 ("build 5"). The board's next dates, the bills'
scheduled sittings, consultations and calls for evidence closing, committee
hearings, What's On, and the anniversaries in config/moments.yaml, merged
into one list. Each bill moment carries the bill's page and how to get its
target list and briefings from the MCP.

THE FEED: partner_site/calendar.ics, served past the password gate only with
?key= matching the Vercel variable CALENDAR_KEY (src/partner.py's
middleware). Subscribe in Google Calendar with "From URL":
https://parliamentary-monitor.vercel.app/calendar.ics?key=<CALENDAR_KEY>.
No key set in Vercel, no feed: the page still works behind the password.

Read-only on the store. Built at each tracker deploy (jobs/deploy-tracker.sh).
"""

from __future__ import annotations

import datetime
import hashlib
import html
import json
import os
import re

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(ROOT, "config", "moments.yaml")
SITE = "https://parliamentary-monitor.vercel.app"
HORIZON_DAYS = 180
ISO = re.compile(r"^\d{4}-\d\d-\d\d")
KINDS = {"bill": "Bill", "sitting": "Bill sitting", "consultation": "Consultation closes",
         "evidence": "Call for evidence closes", "hearing": "Committee hearing", "whatson": "In Parliament",
         "anniversary": "Anniversary"}


def _q(conn, sql, args=()):
    try:
        return conn.execute(sql, args).fetchall()
    except Exception:                                       # noqa: BLE001 (a store without the table)
        return []


def _areas(raw):
    try:
        got = json.loads(raw) if isinstance(raw, str) and raw.strip().startswith("[") else \
            [int(x) for x in re.findall(r"\d+", str(raw or ""))]
    except ValueError:
        return []
    return [a for a in got if isinstance(a, int) and a != 11]          # migration: never campaigned


def _bill_page(title):
    from src import bills_page
    return "{0}/bills/{1}.html".format(SITE, bills_page.slug(title))


def _bill_note(bid):
    return ("Target list: ask the Parliamentary Monitor for get_bill_targets {0} (asks: true for drafted asks). "
            "Any member: get_member_brief.".format(bid))


def gather(conn, today, horizon=HORIZON_DAYS, config=CONFIG):
    """[{date, kind, title, url, note, key}] from today to the horizon, by date."""
    today = today if hasattr(today, "isoformat") else datetime.date.fromisoformat(str(today))
    t0, t1 = today.isoformat(), (today + datetime.timedelta(days=horizon)).isoformat()
    out = []

    def add(day, kind, title, url=None, note=None, key=None):
        day = (day or "")[:10]
        if ISO.match(day) and t0 <= day <= t1:
            out.append({"date": day, "kind": kind, "title": " ".join((title or "").split()), "url": url,
                        "note": note, "key": key or "{0}:{1}:{2}".format(kind, day, title)})

    live = _q(conn, "SELECT bill_id, title, stage, next_key_date, what_next, areas FROM bills_board "
                    "WHERE status = 'live'")
    titles = {}
    for bid, title, stage, nxt, what, areas in live:
        if not _areas(areas):
            continue
        titles[bid] = title
        add(nxt, "bill", "{0}: {1}".format(title, what or stage or "next stage"), _bill_page(title), _bill_note(bid),
            "bill:{0}:{1}".format(bid, nxt))
    for bid, desc, house, sittings in _q(conn, "SELECT bill_id, description, house, sittings FROM uk_bill_stages"):
        if bid not in titles:
            continue
        try:
            days = json.loads(sittings or "[]")
        except ValueError:
            days = []
        for d in days:
            if any(m["key"] == "bill:{0}:{1}".format(bid, str(d)[:10]) for m in out):
                continue                                    # the board's own date already says it
            add(str(d), "sitting", "{0}: {1} ({2})".format(titles[bid], desc or "a sitting", house or ""),
                _bill_page(titles[bid]), _bill_note(bid), "sitting:{0}:{1}:{2}".format(bid, d, desc))
    for title, closing, url, areas, kind in _q(conn, "SELECT title, closing_date, url, areas, doc_type FROM govuk_docs "
                                                     "WHERE closing_date IS NOT NULL"):
        if _areas(areas) and "consult" in (kind or "consultation"):
            add(closing, "consultation", title, url)
    for bid_, title, periods, url in _q(conn, "SELECT id, title, evidence_periods, url FROM committee_business "
                                              "WHERE kept = 1"):
        try:
            for p in json.loads(periods or "[]"):
                add(str(p.get("end") or ""), "evidence", title, url, key="evidence:{0}:{1}".format(bid_, p.get("end")))
        except (ValueError, AttributeError):
            pass
    for start, title, kind, url in _q(conn, "SELECT s.start, b.title, s.activity_type, b.url FROM committee_sessions s "
                                            "JOIN committee_business b ON b.id = s.business_id WHERE b.kept = 1"):
        add(start, "hearing", "{0}: {1}".format(title, kind or "session"), url)
    for day, title, url in _q(conn, "SELECT event_date, title, url FROM items WHERE source_feed = 'whatson' "
                                    "AND tier = 1"):
        add(day, "whatson", title, url)
    try:
        with open(config, encoding="utf-8") as fh:
            dates = (yaml.safe_load(fh) or {}).get("anniversaries") or []
    except OSError:
        dates = []
    for a in dates:
        m = re.match(r"^(\d\d)-(\d\d)$", str(a.get("date") or ""))
        if not m:
            continue
        for year in (today.year, today.year + 1):
            try:
                day = datetime.date(year, int(m.group(1)), int(m.group(2)))
            except ValueError:
                continue
            add(day.isoformat(), "anniversary", a.get("title"), a.get("url"), a.get("note"),
                "anniversary:{0}:{1}".format(day.isoformat(), a.get("title")))
    seen, unique = set(), []
    for m in sorted(out, key=lambda m: (m["date"], m["kind"], m["title"])):
        k = (m["date"], m["title"].lower())
        if k not in seen:
            seen.add(k)
            unique.append(m)
    return unique


def _ics_text(text):
    return re.sub(r"([,;\\])", r"\\\1", (text or "").replace("\r", "")).replace("\n", "\\n")


def _fold(line):
    out, raw = [], line.encode("utf-8")
    while len(raw) > 74:
        cut = 74
        while (raw[cut] & 0xC0) == 0x80:                    # never split a character
            cut -= 1
        out.append(raw[:cut].decode("utf-8"))
        raw = b" " + raw[cut:]
    out.append(raw.decode("utf-8"))
    return "\r\n".join(out)


def ics(moments, stamp):
    """The feed: all-day events, one per moment, stable UIDs so updates replace."""
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//CitizenGO//Parliamentary Monitor//EN",
             "CALSCALE:GREGORIAN", "METHOD:PUBLISH", "X-WR-CALNAME:Parliamentary Monitor: our issues",
             "X-WR-TIMEZONE:Europe/London", "REFRESH-INTERVAL;VALUE=DURATION:PT12H"]
    for m in moments:
        day = m["date"].replace("-", "")
        end = (datetime.date.fromisoformat(m["date"]) + datetime.timedelta(days=1)).strftime("%Y%m%d")
        desc = "\n".join(x for x in (m.get("note"), m.get("url")) if x)
        lines += ["BEGIN:VEVENT",
                  "UID:" + hashlib.sha1(m["key"].encode("utf-8")).hexdigest() + "@parliamentary-monitor",
                  "DTSTAMP:" + stamp, "DTSTART;VALUE=DATE:" + day, "DTEND;VALUE=DATE:" + end,
                  "SUMMARY:" + _ics_text("{0}: {1}".format(KINDS[m["kind"]], m["title"])),
                  "CATEGORIES:" + _ics_text(KINDS[m["kind"]]), "TRANSP:TRANSPARENT"]
        if desc:
            lines.append("DESCRIPTION:" + _ics_text(desc))
        if m.get("url"):
            lines.append("URL:" + m["url"])
        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    return "\r\n".join(_fold(l) for l in lines) + "\r\n"


def page(moments, today):
    """calendar.html: the moments by month, behind the password like every page."""
    e = html.escape
    rows, month = [], None
    for m in moments:
        mon = datetime.date.fromisoformat(m["date"]).strftime("%B %Y")
        if mon != month:
            rows.append("<h2>{0}</h2>".format(e(mon)))
            month = mon
        title = '<a href="{0}">{1}</a>'.format(e(m["url"]), e(m["title"])) if m.get("url") else e(m["title"])
        rows.append('<div class="mo"><span class="d">{0}</span><span class="k k-{1}">{2}</span><span>{3}{4}</span>'
                    '</div>'.format(e(datetime.date.fromisoformat(m["date"]).strftime("%a %d %b")), e(m["kind"]),
                                    e(KINDS[m["kind"]]), title,
                                    '<br><small>{0}</small>'.format(e(m["note"])) if m.get("note") else ""))
    return """<!doctype html><html lang="en-GB"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Campaigns calendar</title>
<style>
body {{ font: 15px/1.55 Roboto, system-ui, sans-serif; color:#20242a; max-width:60rem; margin:0 auto; padding:1rem; }}
h1 {{ font-size:1.4rem; }} h2 {{ font-size:1rem; margin:1.4rem 0 .3rem; color:#5F6670; }}
.mo {{ display:grid; grid-template-columns:7rem 11rem minmax(0,1fr); gap:.6rem; padding:.35rem 0;
       border-bottom:1px solid #EEF1F6; }}
.d {{ font-family: ui-monospace, monospace; color:#5F6670; font-size:.85rem; }}
.k {{ font-size:.75rem; font-weight:700; text-transform:uppercase; letter-spacing:.04em; color:#2F6FE0; }}
small {{ color:#5F6670; }} a {{ color:#20242a; }}
@media (max-width: 40rem) {{ .mo {{ grid-template-columns:1fr; gap:0; }} }}
</style></head><body>
<h1>Campaigns calendar</h1>
<p>Every upcoming moment on our issues for the next six months: bill stages and sittings, consultations and
calls for evidence closing, committee hearings, business in Parliament, and anniversaries. {n} moment(s), as of
{today}.</p>
<p><b>Subscribe in Google Calendar:</b> Other calendars, From URL, then
<code>{site}/calendar.ics?key=</code> followed by the calendar key (ask Chris). It refreshes on its own.</p>
{rows}
</body></html>
""".format(n=len(moments), today=e(today.isoformat() if hasattr(today, "isoformat") else str(today)), site=SITE,
           rows="\n".join(rows) or "<p>Nothing scheduled yet.</p>")


def write(site_dir, conn, today):
    got = gather(conn, today)
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    with open(os.path.join(site_dir, "calendar.ics"), "w", encoding="utf-8", newline="") as fh:
        fh.write(ics(got, stamp))
    with open(os.path.join(site_dir, "calendar.html"), "w", encoding="utf-8") as fh:
        fh.write(page(got, today))
    return len(got)
