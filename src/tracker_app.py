"""The tracker app: every item we track, in one full-page partner view.

Christopher, 18 October 2026, after comparing the Hansard Society SI
Tracker: "I don't want this just for SI but all things we are tracking and
prefer the sidebar full page style". docs/tracker-shell-mockup.html is the
agreed mockup.

Built weekly from the store, read only, into partner_site/tracker/ behind the
partner passphrase:

  index.html     the app: This week, Everything we track, Watch list,
                 a page per item, Calendar. One page; the items are embedded
                 as JSON and the views are drawn in the browser.
  calendar.ics   every dated item from today on, for Outlook or Google.
  feed.xml       RSS of what changed this week (Slack and Teams read RSS).
  items.csv      the whole list.

"What changed" compares this build with the last snapshot in data/tracker/
(one file per build date): new items, stage moves, date moves and petition
signatures. Watch list, notes and "since your last visit" are per browser
(localStorage): the site has one shared passphrase and no accounts.

Only what the edition would carry: items the judge scored 2 or 3, the live
bills board, open petitions on our ground. Migration (area 11) follows the
source it comes from (Christopher, 18 October 2026: "Show migration items in
the tracker, matching what the weekly edition shows"): the UK board and the
edition's items keep it, as the edition does; petitions follow the petitions
page and other parliaments their editions, which leave it out.
"""

from __future__ import annotations

import csv
import datetime
import html
import io
import json
import os
import re

from src import issuepages
from src.partner import HIDDEN_AREAS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE = os.path.join(ROOT, "templates", "tracker_app.html")
SNAP_DIR = os.path.join(ROOT, "data", "tracker")
COUNTRY_SIDECAR = os.path.join(SNAP_DIR, "country-timelines.json")
WINDOW_DAYS = 183
CLOSED_DAYS = 90
KEEP_SNAPSHOTS = 8

FEED_TYPE = {"pq": "pq", "edm": "edm", "si": "si", "consultation": "consult",
             "committee": "evidence", "report": "report", "amendment": "amend",
             "division": "vote", "oral": "statement", "wms": "statement",
             "whatson": "event", "judgment": "judgment", "regulator": "regulator"}

COMMONS_STAGES = ("1st reading", "2nd reading", "Committee stage", "Report stage", "3rd reading")
LORDS_STAGES = ("1st reading", "2nd reading", "Committee stage", "Report stage", "3rd reading")

FLAGS = {"uk": "\U0001F1EC\U0001F1E7"}


def flag(cc):
    """Regional-indicator flag for a two-letter country code."""
    if cc in FLAGS:
        return FLAGS[cc]
    if not cc or len(cc) != 2 or not cc.isalpha():
        return ""
    return "".join(chr(0x1F1E6 + ord(ch) - ord("a")) for ch in cc.lower())


EDITION_HIDDEN = ()           # the weekly edition shows migration (area 11)


def _visible(areas, hidden=HIDDEN_AREAS):
    """Area numbers minus the hidden ones; None when only hidden areas remain."""
    shown = [a for a in areas if a not in hidden]
    if areas and not shown:
        return None
    return shown


def _clean_title(feed, title, extra=None):
    t = (title or "").strip()
    if feed == "consultation":
        t = re.sub(r"^Consultation:\s*", "", t)
    if feed == "whatson" and (extra or {}).get("description"):
        t = extra["description"].strip()          # the stored title leads with the slot ("after other business, ...")
    return t


def _date(value):
    return (value or "")[:10] or None


def _json(raw, default):
    try:
        return json.loads(raw) if raw else default
    except (ValueError, TypeError):
        return default


# --------------------------------------------------------------- bills

def bill_timeline(house, stage, title):
    """The standard Westminster journey with done/now/to-come marks.

    A [HL] bill starts in the Lords. Stages beyond the current one are
    shown as to come; nothing is dated that the board does not date.
    """
    starts_lords = "[HL]" in (title or "")
    first, second = ("Lords", "Commons") if starts_lords else ("Commons", "Lords")
    steps = [(first, s) for s in COMMONS_STAGES] + [(second, s) for s in LORDS_STAGES]
    steps.append((None, "Royal Assent"))
    stage_l = (stage or "").lower()
    now = None
    for i, (h, s) in enumerate(steps):
        if h == house and s.lower() == stage_l:
            now = i
            break
    if now is None and "royal assent" in stage_l:
        now = len(steps) - 1
    out = []
    for i, (h, s) in enumerate(steps):
        label = s if h is None else "{0} {1}".format(h, s.replace(" stage", ""))
        state = "" if now is None else ("d" if i < now else ("n" if i == now else ""))
        out.append({"label": label, "state": state})
    return out


def _movement(snapshot):
    snap = _json(snapshot, {})
    cur, prev = snap.get("current") or {}, snap.get("previous") or {}
    if not prev:
        return "new"
    if cur.get("stage") != prev.get("stage") or cur.get("status") != prev.get("status"):
        return "moved"
    return "same"


def collect_bills(conn, today, labels):
    out = []
    since = (today - datetime.timedelta(days=CLOSED_DAYS)).isoformat()
    for r in conn.execute(
            "SELECT bill_id, title, sponsor, house, stage, next_key_date, what_next, areas, status, "
            "closed_note, closed_edition, board_snapshot FROM bills_board"):
        r = dict(r)
        if r["status"] != "live" and (r["closed_edition"] or "") < since:
            continue
        areas = _visible(issuepages._areas(r["areas"]), EDITION_HIDDEN)
        if areas is None:
            continue
        nkd = r["next_key_date"] if re.match(r"\d{4}-\d{2}-\d{2}$", r["next_key_date"] or "") else None
        out.append({
            "id": "bill-{0}".format(r["bill_id"]), "type": "bill", "cc": "uk",
            "title": r["title"], "url": "https://bills.parliament.uk/bills/{0}".format(r["bill_id"]),
            "areas": [labels.get(a, str(a)) for a in areas],
            "why": None, "where": r["house"], "stage": r["stage"] if r["status"] == "live" else "Concluded",
            "next": nkd, "next_label": r["what_next"] or ("Date to be announced" if not nkd else "Next stage"),
            "status": r["status"], "moved": _movement(r["board_snapshot"]),
            "facts": [["Sponsor", r["sponsor"]], ["House", r["house"]], ["Stage", r["stage"]],
                      ["Next key date", r["next_key_date"] or "TBA"]] +
                     ([["Closed", r["closed_note"]]] if r["status"] != "live" and r["closed_note"] else []),
            "timeline": bill_timeline(r["house"], r["stage"], r["title"]) if r["status"] == "live" else [],
            "bill_id": r["bill_id"], "events": [], "links": [
                {"text": "Bill page", "url": "https://bills.parliament.uk/bills/{0}".format(r["bill_id"])},
                {"text": "Amendments", "url": "https://bills.parliament.uk/bills/{0}/amendments".format(r["bill_id"])}]})
    return out


# --------------------------------------------------------------- items

def _si_extra(item, extra, today):
    """SI facts and timeline from the stored procedure record."""
    steps = extra.get("steps") or []
    dl = extra.get("deadline") or {}
    item["facts"] = [["Procedure", extra.get("procedure")], ["Parent Act", extra.get("act")],
                     ["Laid", extra.get("laid")], ["Made", extra.get("made")],
                     ["Comes into force", extra.get("in_force")],
                     ["Scrutiny deadline", "{0} ({1} period)".format(dl["date"], dl["kind"]) if dl.get("date") else
                      ("None: needs approval by both Houses" if "affirmative" in (extra.get("procedure") or "").lower() else None)]]
    item["stage"] = extra.get("status") or item["stage"]
    if dl.get("date") and dl["date"] >= today:
        item["next"], item["next_label"] = dl["date"], "{0} period ends".format(dl["kind"].capitalize())
    elif not extra.get("concluded"):
        item["next"], item["next_label"] = None, "No scrutiny clock" if "affirmative" in (extra.get("procedure") or "").lower() else "Status"
    else:
        item["next"], item["next_label"] = None, "Concluded"
    item["events"] = [{"date": s["date"], "text": "; ".join(s["steps"]), "link": s.get("link"),
                       "houses": s.get("houses")} for s in steps]
    item["callouts"] = [{"kind": "warn" if c.get("flagged") else "info", "text": c["text"], "link": c.get("link")}
                        for c in extra.get("committees") or []]
    if extra.get("division"):
        d = extra["division"]
        item["links"].append({"text": "Commons division {0}".format(d.get("result")), "url": d.get("url")})
    if extra.get("text_link"):
        item["links"].append({"text": "Instrument text", "url": extra["text_link"]})
    marks = ("laid", "approved", "made", "force", "concluded")
    tl = []
    for s in steps:
        txt = "; ".join(s["steps"])
        if any(m in txt.lower() for m in marks) or "period ends" in txt:
            tl.append({"label": s["steps"][-1].replace(" (signed into law)", ""), "date": s["date"],
                       "state": "d" if (s["date"] or "9999") <= today else ""})
    if tl:
        nxt = next((i for i, t in enumerate(tl) if t["state"] != "d"), None)
        if nxt is not None:
            tl[nxt]["state"] = "n"
    item["timeline"] = tl[:9]


def _item_where(feed, extra, row):
    if feed == "pq":
        return "{0}, asked by {1}".format(extra.get("house") or "", extra.get("member") or "").strip(", ")
    if feed == "amendment":
        return "{0}, {1}".format(extra.get("bill") or "", extra.get("stage") or "").strip(", ")
    if feed in ("oral", "wms"):
        return "{0} {1}".format(extra.get("house") or "", (extra.get("kind") or "statement").lower()).strip()
    if feed == "whatson":
        return "{0}, {1}".format(extra.get("house") or "", extra.get("type") or "").strip(", ")
    if feed in ("committee", "report"):
        return extra.get("committee") or row.get("legislature") or "Committee"
    if feed == "consultation":
        return "UK Government (gov.uk)"
    if feed == "si":
        return "Both Houses" if "affirmative" in (extra.get("procedure") or "").lower() else "Parliament"
    return row.get("legislature") or ""


def collect_items(conn, today, labels):
    since = (today - datetime.timedelta(days=WINDOW_DAYS)).isoformat()
    t = today.isoformat()
    out = []
    for r in conn.execute(
            "SELECT id, source_feed, title, url, legislature, event_date, deadline, issue_areas, "
            "priority_tag, why_it_matters, bill_ref, extra, captured_at FROM items WHERE triage_score >= 2"):
        r = dict(r)
        feed = r["source_feed"]
        if feed not in FEED_TYPE:
            continue
        areas = _visible(issuepages._areas(r["issue_areas"]), EDITION_HIDDEN)
        if areas is None:
            continue
        when = _date(r["deadline"]) or _date(r["event_date"]) or _date(r["captured_at"])
        if (when or "") < since and feed != "si":
            continue
        extra = _json(r["extra"], {})
        deadline = _date(r["deadline"])
        item = {
            "id": re.sub(r"[^A-Za-z0-9_-]+", "-", r["id"])[:80], "type": FEED_TYPE[feed], "cc": "uk",
            "title": _clean_title(feed, r["title"], extra), "url": r["url"],
            "areas": [labels.get(a, str(a)) for a in areas], "why": r["why_it_matters"],
            "priority": r["priority_tag"], "where": _item_where(feed, extra, r),
            "stage": extra.get("decision_word") or extra.get("status") or "",
            "next": deadline or (_date(r["event_date"]) if (_date(r["event_date"]) or "") >= t else None),
            "next_label": "Closes" if deadline else ("Date" if (_date(r["event_date"]) or "") >= t else "Dated"),
            "date": _date(r["event_date"]) or _date(r["captured_at"]),
            "facts": [], "timeline": [], "events": [], "links": [], "callouts": [],
            "bill_id": extra.get("bill_id") or r["bill_ref"],
        }
        if feed == "si":
            _si_extra(item, extra, t)
        elif feed == "pq":
            item["facts"] = [["Asked by", "{0} ({1})".format(extra.get("member"), extra.get("party"))],
                             ["Department", extra.get("department")], ["House", extra.get("house")],
                             ["Answered", _date(r["event_date"])]]
            item["stage"] = "Answered {0}".format(_date(r["event_date"])) if r["event_date"] else "Tabled"
        elif feed == "amendment":
            item["facts"] = [["Bill", extra.get("bill")], ["Stage", extra.get("stage")],
                             ["Amendment", extra.get("label")], ["Moved by", extra.get("lead")],
                             ["Decision", extra.get("decision_word")]]
            item["parent"] = extra.get("bill")
        elif feed == "whatson":
            item["facts"] = [["House", extra.get("house")], ["Where", extra.get("type")],
                             ["Category", extra.get("category")], ["Members", ", ".join(extra.get("members") or [])]]
            item["stage"] = "Scheduled" if (item["next"] or "") >= t else "Held {0}".format(item["date"])
        elif feed == "consultation":
            item["stage"] = "Open" if (deadline or "") >= t else "Closed {0}".format(deadline)
        elif feed == "committee":
            item["stage"] = "Evidence open" if (deadline or "") >= t else "Evidence closed"
        elif feed in ("oral", "wms"):
            item["facts"] = [["Minister", extra.get("minister")], ["House", extra.get("house")]]
            item["stage"] = "Made {0}".format(item["date"])
        out.append(item)
    return out


# ------------------------------------------------------------ petitions

PETITION_FLOOR = 1000          # signatures; below it a petition needs weekly movement to show
PETITION_MOVING = 50           # signatures in a week


def collect_petitions(conn, today, labels, excluded=None):
    """The petitions page's own rows (latest sweep, exclusions, movement),
    less the long tail: under 1,000 signatures and gaining under 50 a week.
    All of them stay on /petitions.html."""
    from src.partner import petition_rows
    latest, base = petition_rows(conn, excluded=excluded)
    t = today.isoformat()
    out = []
    for p in base:
        r = dict(conn.execute("SELECT id, action, url, signatures, closing_date, government_response_at, "
                              "scheduled_debate_date, first_seen FROM petitions WHERE id = ?", (p["id"],)).fetchone())
        if r["closing_date"] and _date(r["closing_date"]) < t:
            continue
        gain = p["delta"]
        if r["signatures"] < PETITION_FLOOR and (gain or 0) < PETITION_MOVING and not r["scheduled_debate_date"]:
            continue
        areas = p["areas"]
        target = 10000 if r["signatures"] < 10000 else 100000
        out.append({
            "id": "pet-{0}".format(r["id"]), "type": "pet", "cc": "uk", "title": r["action"],
            "url": r["url"].replace(".json", ""), "areas": [labels.get(a, str(a)) for a in areas],
            "why": None, "where": "Westminster e-petition",
            "stage": "{0:,} signatures{1}".format(r["signatures"], " (+{0:,})".format(gain) if gain else ""),
            "next": _date(r["scheduled_debate_date"]),          # debates only on the calendar (Christopher, 23 Oct 2026)
            "next_label": "Debate" if r["scheduled_debate_date"] else "No debate scheduled",
            "signatures": r["signatures"], "gain": gain, "target": target,
            "moved": "new" if p["new"] else ("moved" if gain and gain >= 100 else "same"),
            "facts": [["Signatures", "{0:,}".format(r["signatures"])],
                      ["This week", "+{0:,}".format(gain) if gain is not None else "first reading"],
                      ["Government response", _date(r["government_response_at"]) or "at 10,000"],
                      ["Debate", _date(r["scheduled_debate_date"]) or "considered at 100,000"],
                      ["Closes", _date(r["closing_date"])]],
            "timeline": [], "events": [], "links": [{"text": "Petition page", "url": r["url"].replace(".json", "")}],
            "callouts": []})
    out.sort(key=lambda p: -(p["gain"] or 0))
    return out


# ------------------------------------------------------------ countries

def country_items(timelines_by_cc, today, labels):
    """Watched bills in other parliaments, from country_votes.timelines."""
    t = today.isoformat()
    out = []
    for cc, name, bills in timelines_by_cc:
        for b in bills:
            areas = _visible([a for a in b.get("areas") or [] if isinstance(a, int)])
            if areas is None:
                continue
            events = [{"date": e[0], "kind": e[1], "text": e[2], "link": e[3] if len(e) > 3 else None}
                      for e in b.get("events") or []]
            upcoming = [e for e in events if (e["date"] or "") > t]
            last = events[-1] if events else None
            out.append({
                "id": "{0}-{1}".format(cc, re.sub(r"[^A-Za-z0-9_-]+", "-", str(b["key"])))[:80],
                "type": "bill", "cc": cc, "country": name, "title": b["title"], "url": b.get("url"),
                "areas": [labels.get(a, str(a)) for a in areas], "why": None,
                "where": name, "stage": b.get("stage") or (last["text"][:80] if last else ""),
                "next": upcoming[0]["date"] if upcoming else None,
                "next_label": (upcoming[0]["text"][:60] if upcoming else "Last activity"),
                "date": b.get("last"), "facts": [["Parliament", name], ["Reference", str(b["key"])],
                                                  ["Introduced", b.get("introduced")], ["Stage", b.get("stage")]],
                "timeline": [], "events": events, "links": [{"text": "Source", "url": b["url"]}] if b.get("url") else [],
                "callouts": []})
    return out


def load_country_sidecar(path=COUNTRY_SIDECAR):
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
        return [(c["cc"], c["name"], c["bills"]) for c in data.get("countries", [])]
    except (OSError, ValueError, KeyError):
        return []


def write_country_sidecar(per_country, today, path=COUNTRY_SIDECAR):
    """Called by tools/make_country_votes.py with the timelines it already built.
    A run for some countries replaces those and keeps the rest."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    merged = {cc: (name, bills) for cc, name, bills in load_country_sidecar(path)}
    merged.update({cc: (name, bills) for cc, name, bills in per_country})
    data = {"built": today, "countries": [{"cc": cc, "name": name, "bills": bills}
                                          for cc, (name, bills) in sorted(merged.items())]}
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, sort_keys=True, default=list)


# --------------------------------------------------------------- related

def link_related(items):
    """Amendments, votes, questions and events to their bill, and back."""
    by_bill = {}
    for it in items:
        if it["type"] == "bill" and it.get("bill_id"):
            by_bill[it["bill_id"]] = it
    titles = {it["title"].lower(): it for it in items if it["type"] == "bill" and it["cc"] == "uk"}
    for it in items:
        it.setdefault("related", [])
        if it["type"] == "bill":
            continue
        parent = by_bill.get(it.get("bill_id"))
        if parent is None:
            low = it["title"].lower()
            parent = next((b for t, b in titles.items() if t and t in low), None)
        if parent is not None:
            it["related"].append(parent["id"])
            parent.setdefault("related", []).append(it["id"])


# ---------------------------------------------------------------- change

def snapshot(items):
    return {it["id"]: {"stage": it.get("stage"), "next": it.get("next"),
                       "signatures": it.get("signatures"), "title": it["title"], "type": it["type"]}
            for it in items}


def previous_snapshot(snap_dir, today):
    try:
        names = sorted(n for n in os.listdir(snap_dir) if re.match(r"items-\d{4}-\d{2}-\d{2}\.json$", n)
                       and n < "items-{0}.json".format(today))
    except OSError:
        return None, {}
    if not names:
        return None, {}
    with open(os.path.join(snap_dir, names[-1]), encoding="utf-8") as handle:
        return names[-1][6:16], json.load(handle)


def changes(items, prev):
    """What moved since the last build. With no earlier build to compare,
    the board's and the petitions' own movement markers stand in."""
    if not prev:
        return [{"id": it["id"], "kind": "new" if it["moved"] == "new" else "stage",
                 "text": "New this week" if it["moved"] == "new" else None,
                 "old": None, "new": it.get("stage")}
                for it in items if it.get("moved") in ("new", "moved")]
    out = []
    for it in items:
        p = prev.get(it["id"])
        if p is None:
            out.append({"id": it["id"], "kind": "new", "text": "New on the tracker"})
            continue
        if (p.get("stage") or "") != (it.get("stage") or "") and it["type"] != "pet":
            out.append({"id": it["id"], "kind": "stage", "old": p.get("stage"), "new": it.get("stage")})
        if (p.get("next") or "") != (it.get("next") or "") and it.get("next"):
            out.append({"id": it["id"], "kind": "date", "old": p.get("next"), "new": it.get("next")})
        if it["type"] == "pet" and p.get("signatures") and it.get("signatures") \
                and it["signatures"] - p["signatures"] >= 100:
            out.append({"id": it["id"], "kind": "signatures", "old": p["signatures"], "new": it["signatures"]})
    for iid, p in prev.items():
        if iid not in {it["id"] for it in items} and p.get("type") == "bill":
            out.append({"id": iid, "kind": "gone", "text": "Left the tracker", "title": p.get("title")})
    for it in items:
        if it.get("moved") in (None, "same"):
            if any(c["id"] == it["id"] for c in out):
                it["moved"] = "new" if any(c["id"] == it["id"] and c["kind"] == "new" for c in out) else "moved"
    return out


# ---------------------------------------------------------------- feeds

def _ics_escape(text):
    return re.sub(r"([,;\\])", r"\\\1", (text or "").replace("\n", " "))


def to_ics(items, today, stamp):
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//CitizenGO//Parliamentary Monitor//EN",
             "CALSCALE:GREGORIAN", "X-WR-CALNAME:Parliamentary Monitor"]
    for it in items:
        d = it.get("next")
        if not d or d < today:
            continue
        day = d.replace("-", "")
        nxt = (datetime.date.fromisoformat(d) + datetime.timedelta(days=1)).strftime("%Y%m%d")
        lines += ["BEGIN:VEVENT", "UID:{0}-{1}@parl-monitor".format(it["id"], day),
                  "DTSTAMP:{0}".format(stamp), "DTSTART;VALUE=DATE:{0}".format(day),
                  "DTEND;VALUE=DATE:{0}".format(nxt),
                  "SUMMARY:{0}".format(_ics_escape("{0}: {1}".format(it.get("next_label") or "Date", it["title"]))[:250]),
                  "CATEGORIES:{0}".format(_ics_escape(",".join(it.get("areas") or []))),
                  "DESCRIPTION:{0}".format(_ics_escape(it.get("why") or it.get("stage") or "")[:500])]
        if it.get("url"):
            lines.append("URL:{0}".format(it["url"]))
        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


def to_rss(items, change_list, today, base="https://parliamentary-monitor.vercel.app/tracker/"):
    by_id = {it["id"]: it for it in items}
    words = {"new": "New", "stage": "Moved", "date": "Date changed", "signatures": "Signatures", "gone": "Left the tracker"}
    entries = []
    for c in change_list:
        it = by_id.get(c["id"])
        title = it["title"] if it else c.get("title") or c["id"]
        detail = c.get("text") or "{0} to {1}".format(c.get("old") or "none", c.get("new") or "none")
        entries.append("<item><title>{0}: {1}</title><link>{2}#item/{3}</link><guid isPermaLink=\"false\">{3}-{4}-{5}</guid>"
                       "<description>{6}</description><pubDate>{7}</pubDate></item>".format(
                           html.escape(words.get(c["kind"], c["kind"])), html.escape(title), base, html.escape(c["id"]),
                           c["kind"], today, html.escape(detail),
                           datetime.date.fromisoformat(today).strftime("%a, %d %b %Y 06:00:00 +0000")))
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel>'
            "<title>Parliamentary Monitor: what changed</title><link>{0}</link>"
            "<description>Items on our ground that are new or moved since the last build.</description>{1}"
            "</channel></rss>\n").format(base, "".join(entries))


def to_csv(items):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["type", "country", "title", "areas", "where", "stage", "next_date", "next", "why", "url"])
    for it in items:
        w.writerow([it["type"], it.get("country") or "UK", it["title"], "; ".join(it.get("areas") or []),
                    it.get("where"), it.get("stage"), it.get("next"), it.get("next_label"), it.get("why"), it.get("url")])
    return buf.getvalue()


# ----------------------------------------------------------------- build

def collect(conn, today, labels, countries=(), excluded_petitions=None):
    items = collect_bills(conn, today, labels) + collect_items(conn, today, labels) + \
        collect_petitions(conn, today, labels, excluded_petitions) + country_items(countries, today, labels)
    for it in items:
        it.setdefault("moved", "same")
        it.setdefault("callouts", [])
        it["flag"] = flag(it["cc"])
        it["facts"] = [[k, v] for k, v in it.get("facts") or [] if v]
    link_related(items)
    return items


def render(items, change_list, meta):
    with open(TEMPLATE, encoding="utf-8") as handle:
        page = handle.read()
    payload = json.dumps({"items": items, "changes": change_list, "meta": meta},
                         ensure_ascii=False, sort_keys=True).replace("</", "<\\/")
    from src.home_page import global_bar, sidebar, sidebar_css    # the site's shared sidebar and top bar
    side = sidebar("/tracker/#tracker/all", {"tracked": len(items)}, meta.get("built"))
    page = (page.replace("/*TRACKER_DATA*/null", payload).replace("<!--SIDEBAR-->", side)
                .replace("/*__SHELL_CSS__*/", sidebar_css()))
    return global_bar(page, "tracker/index.html", marker='<div class="main">')


RECESS_NAMES = (((12, 15), (1, 10), "Christmas recess"), ((2, 5), (2, 28), "February recess"), ((3, 20), (4, 30), "Easter recess"),
                ((5, 15), (6, 15), "Whitsun recess"), ((7, 10), (9, 5), "Summer recess"), ((9, 6), (10, 20), "Conference recess"),
                ((10, 21), (11, 20), "November recess"))


def recess_name(start, label, legislature=""):
    """A non-sitting period's reason, in staff words: the source's own name
    where it gives one (the NI Assembly's "Halloween 2026", "Non-sitting
    Friday"), else the recess named from its dates (Westminster's feed says only
    "Recess - Commons"; Holyrood's names the motion)."""
    lab = (label or "").strip()
    if lab.lower().startswith("non-sitting friday"):
        return "Non-sitting Friday"
    if lab and not lab.lower().startswith("recess") and not re.match(r"^S\d+M-", lab):
        return re.sub(r"\s+\d{4}$", "", lab) + (" recess" if "recess" not in lab.lower() else "")
    try:
        d = datetime.date.fromisoformat(start)
    except ValueError:
        return "Recess"
    md = (d.month, d.day)
    if legislature != "Commons" and legislature != "Lords" and d.month == 10:
        return "October recess"                     # Holyrood's and the Assembly's autumn break, not party conferences
    for lo, hi, name in RECESS_NAMES:
        if (lo <= md <= hi) if lo <= hi else (md >= lo or md <= hi):
            return name
    return "Recess"


def calendar_meta(conn, today, items):
    """What the calendar needs beyond the items (Christopher, 25 October 2026):
    the days each House is not sitting, with why (sitting_calendar, as
    src/sitting_days.py stores it); each announced debate's prep sheet; and
    the debate pack made after a debate."""
    out = {"sitting": [], "prep": {}, "packs": []}
    lo, hi = (today - datetime.timedelta(days=14)).isoformat(), (today + datetime.timedelta(days=200)).isoformat()
    try:
        for leg, kind, start, end, label in conn.execute(
                "SELECT legislature, kind, start, end, label FROM sitting_calendar WHERE kind IN ('recess', 'non-sitting') "
                "AND end >= ? AND start <= ? ORDER BY start", (lo, hi)):
            out["sitting"].append([leg, start, end, recess_name(start, label, leg)])
    except Exception:                                       # noqa: BLE001
        pass
    try:
        from src import debate_packs as dp
        groups = {}
        until = (today + datetime.timedelta(days=42)).isoformat()
        for it in items:
            areas = [a for a in it.get("areas") or [] if a not in dp.HIDDEN]
            if it.get("type") != "event" or not areas or not (today.isoformat() <= (it.get("date") or "") <= until):
                continue
            title = dp._DAYN.sub("", dp._TIMED.sub("", it.get("title") or "")).strip()
            groups.setdefault((title, it.get("where")), []).append(it)
        for (title, _where), its in groups.items():
            first = min(i["date"] for i in its)
            slug = dp.prep_slug({"dates": [first], "title": title})
            for i in its:
                out["prep"][i["id"]] = slug
        out["packs"] = [[p["date"], p["title"], p["slug"]] for p in dp.packs()]
    except Exception:                                       # noqa: BLE001
        pass
    return out


def build(site_dir, conn, today, labels, countries=(), snap_dir=SNAP_DIR, excluded_petitions=None):
    """Write partner_site/tracker/*. Returns (path, item count, change count)."""
    t = today.isoformat()
    items = collect(conn, today, labels, countries, excluded_petitions)
    since, prev = previous_snapshot(snap_dir, t)
    change_list = changes(items, prev)
    meta = {"built": t, "since": since, "areas": sorted({a for it in items for a in it.get("areas") or []}),
            "countries": sorted({(it["cc"], it.get("country") or "United Kingdom") for it in items})}
    meta.update(calendar_meta(conn, today, items))
    out = os.path.join(site_dir, "tracker")
    os.makedirs(out, exist_ok=True)
    files = {"index.html": render(items, change_list, meta),
             "calendar.ics": to_ics(items, t, today.strftime("%Y%m%dT060000Z")),
             "feed.xml": to_rss(items, change_list, t),
             "items.csv": to_csv(items)}
    for name, text in files.items():
        with open(os.path.join(out, name), "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
    os.makedirs(snap_dir, exist_ok=True)
    with open(os.path.join(snap_dir, "items-{0}.json".format(t)), "w", encoding="utf-8") as handle:
        json.dump(snapshot(items), handle, ensure_ascii=False, sort_keys=True, indent=0)
    old = sorted(n for n in os.listdir(snap_dir) if re.match(r"items-\d{4}-\d{2}-\d{2}\.json$", n))
    for name in old[:-KEEP_SNAPSHOTS]:
        os.remove(os.path.join(snap_dir, name))
    return os.path.join(out, "index.html"), len(items), len(change_list)
