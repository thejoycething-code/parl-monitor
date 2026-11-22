"""Same-day alerts (handoff section 8, run_alerts.py, Phase 2).

Chris, 22 November 2026: "Build 5 and 6": a same-day ping for the events
that otherwise wait for Monday's edition, plus consultation open and
closing reminders. Every existing alert DMs Chris alone; so does this
(his answer the same day: "DM to me only").

TRIGGERS. The handoff's five, less (b) "division scheduled or announced"
(Parliament publishes no schedule of divisions; What's On, trigger c, is
the nearest signal and the division watch briefs the vote itself), plus
the three the audit of 22 November found had no same-day alert:

    stage     a stage sitting within 7 days on a live board bill      (a)
    moved     a live board bill's current stage differs from the board's
    whatson   a board bill on the next sitting day's business         (c)
    si        a new SI whose name matches an acts_watch short title  (d)
    opened    a GOV.UK consultation open now on a tier-1 term or a
              watchlist entity, not yet in the store                 (e)
    uq        an urgent question on our issues, today or yesterday
    closing   a tier-1 consultation or call for evidence 14, 7, 3 or 1
              days from closing (the nearest threshold not yet sent)

DEDUPE on (trigger, ref, date) as the handoff says, in the ledger
data/alerts/sent.json, so two slots a day and a late rerun speak once.
Entries older than KEEP_DAYS are pruned.

NOT TRIAGED, SO NOT PUBLISHED. These are the filter's matches (tier 1 or a
watchlist entity only, never a tier-2 keyword alone), sent to one person as
a heads-up and labelled as unreviewed. Nothing here reaches an edition or a
channel, and nothing here writes the store.
"""

from __future__ import annotations

import datetime
import json
import os
import re

from src import filter as filt
from src.http import FetchError
from src.ingest import bills as bills_ingest
from src.ingest import consultations as cons_ingest
from src.ingest import oral
from src.ingest import sis as sis_ingest
from src.ingest import whatson

STAGE_WINDOW_DAYS = 7
CLOSING_THRESHOLDS = (14, 7, 3, 1)
KEEP_DAYS = 120
LOOKAHEAD_DAYS = 14          # What's On: how far to look for the next sitting day
SI_RECENT_DAYS = 3           # an SI laid within this many days counts as new
UQ_TEXT_CAP = 20000

_TAG = re.compile(r"<[^>]+>")
_HL = re.compile(r"\s*\[HL\]\s*$", re.I)


# -- the ledger ----------------------------------------------------------------

def load_ledger(path):
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as handle:
        try:
            return json.load(handle) or {}
        except ValueError:
            return {}


def save_ledger(path, ledger, today):
    cutoff = (today - datetime.timedelta(days=KEEP_DAYS)).isoformat()
    kept = {k: v for k, v in ledger.items() if v >= cutoff}
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(kept, handle, indent=1, sort_keys=True)
        handle.write("\n")
    os.replace(tmp, path)
    return kept


def key(trigger, ref, date):
    return "{0}|{1}|{2}".format(trigger, ref, date)


# -- what the store already knows ---------------------------------------------

def board_bills(conn):
    """[(bill_id, title, stage)] for the live board, by ID."""
    return [(int(r[0]), r[1] or "", r[2] or "") for r in conn.execute(
        "SELECT bill_id, title, stage FROM bills_board WHERE status = 'live' ORDER BY bill_id")]


def _has(conn, table):
    return bool(conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


def known_urls(conn):
    """Every consultation URL the store already holds (so 'opened' means new)."""
    urls = set()
    for r in conn.execute("SELECT url FROM items WHERE item_type IN ('consultation', 'inquiry')"):
        if r[0]:
            urls.add(_norm_url(r[0]))
    if _has(conn, "govuk_docs"):
        for r in conn.execute("SELECT url FROM govuk_docs"):
            if r[0]:
                urls.add(_norm_url(r[0]))
    return urls


def _norm_url(url):
    u = (url or "").strip().rstrip("/")
    u = re.sub(r"^https?://(www\.)?", "", u)
    return u.lower()


# -- triggers -------------------------------------------------------------------
# Each returns [alert dict]: trigger, ref, date (the dedupe date), line.

def stage_alerts(client, board, today, gaps):
    out = []
    horizon = today + datetime.timedelta(days=STAGE_WINDOW_DAYS)
    for bill_id, title, board_stage in board:
        try:
            bill = bills_ingest.load_bill(client, bill_id)
        except FetchError as exc:
            gaps.append("bill {0}: {1}".format(bill_id, _why(exc)))
            continue
        name = bill.short_title or title
        url = bills_ingest.bill_page_url(bill_id)
        for stage in bill.stages:
            for d in stage.sittings:
                if today <= d <= horizon:
                    out.append({"trigger": "stage", "ref": bill_id, "date": d.isoformat(),
                                "line": "{0}: {1}{2} on {3}. {4}".format(
                                    name, stage.description or "a stage",
                                    " ({0})".format(stage.house) if stage.house else "",
                                    _day(d), url)})
        now = (bill.current_stage or "").strip()
        if now and board_stage and now.lower() != board_stage.strip().lower():
            out.append({"trigger": "moved", "ref": bill_id, "date": now,
                        "line": "{0} has moved: now {1}{2} (the board had {3}). {4}".format(
                            name, now, " in the {0}".format(bill.current_house)
                            if bill.current_house and bill.current_house != "Unassigned" else "",
                            board_stage, url)})
    return out


def next_sitting_day(events, today):
    days = sorted({e.start_date for e in events
                   if e.start_date and e.start_date > today
                   and (e.type or "").lower() == "main chamber"})
    return days[0] if days else None


def _bill_matches(event, bill_id, title):
    if event.bill_id and int(event.bill_id) == bill_id:
        return True
    core = _HL.sub("", title or "").strip().lower()
    if len(core) < 12:          # too short to match on text safely
        return False
    text = " ".join(x for x in (event.description, event.bill_name) if x).lower()
    return core in text


def whatson_alerts(client, board, today, gaps):
    if not board:
        return []
    try:
        events = whatson.fetch_events(client, today + datetime.timedelta(days=1),
                                      today + datetime.timedelta(days=LOOKAHEAD_DAYS))
    except FetchError as exc:
        gaps.append("What's On: {0}".format(_why(exc)))
        return []
    day = next_sitting_day(events, today)
    if not day:
        return []
    out = []
    for bill_id, title, _stage in board:
        for e in events:
            if e.start_date == day and _bill_matches(e, bill_id, title):
                where = " ".join(x for x in (e.house, e.type) if x)
                out.append({"trigger": "whatson", "ref": bill_id, "date": day.isoformat(),
                            "line": "{0} is on {1}'s business ({2}): {3}. {4}".format(
                                title, _day(day), where or "Parliament",
                                _short(e.description or e.bill_name),
                                whatson.event_url(e))})
                break
    return out


def si_alerts(client, watchlist, today, gaps):
    out = []
    since = today - datetime.timedelta(days=SI_RECENT_DAYS)
    for act in (watchlist.acts_raw or []):
        short = (act or {}).get("short")
        if not short:
            continue
        try:
            found = sis_ingest.fetch_sis(client, short)
        except FetchError as exc:
            gaps.append("SIs {0!r}: {1}".format(short, _why(exc)))
            continue
        for si in found:
            laid = si.laid_date
            if laid and since <= laid <= today and short.lower() in (si.name or "").lower():
                out.append({"trigger": "si", "ref": si.id, "date": laid.isoformat(),
                            "line": "New SI under the {0} Act: {1} ({2}, laid {3}). {4}".format(
                                short, si.name, si.procedure or "procedure not given", _day(laid), si.tracker_url)})
    return out


def opened_alerts(client, taxonomy, watchlist, known, today, gaps):
    try:
        found = cons_ingest.fetch_open_consultations(client)
    except FetchError as exc:
        gaps.append("GOV.UK consultations: {0}".format(_why(exc)))
        return []
    out = []
    for c in found:
        if not c.title or _norm_url(c.url) in known:
            continue
        r = filt.filter_item(taxonomy, watchlist, c.title, " ".join(c.organisations or []))
        if not (r.tier == 1 or r.watchlist_hits):
            continue
        closes = " Closes {0}.".format(_day(c.end_date)) if c.end_date else ""
        out.append({"trigger": "opened", "ref": _norm_url(c.url), "date": "open",
                    "line": "Consultation open: {0} ({1}).{2} Matched: {3}. {4}".format(
                        c.title, ", ".join(c.organisations or []) or "UK Government", closes,
                        ", ".join((r.matched_terms + r.watchlist_hits)[:4]), c.url)})
    return out


def _debate_text(payload):
    parts = []
    for item in payload.get("Items") or []:
        if item.get("ItemType") == "Contribution":
            parts.append(_TAG.sub(" ", item.get("Value") or ""))
    return " ".join(" ".join(parts).split())[:UQ_TEXT_CAP]


def uq_alerts(client, taxonomy, watchlist, today, gaps):
    out = []
    for day in (today - datetime.timedelta(days=1), today):
        for house in ("Commons", "Lords"):
            try:
                tree = client.get_json(
                    "{0}/overview/sectiontrees.json?section=Debate&date={1}&house={2}".format(
                        oral.API, day.isoformat(), house),
                    "hansard", "tree-{0}-{1}-Debate".format(house, day.isoformat()))
            except FetchError as exc:
                gaps.append("Hansard {0} {1}: {2}".format(house, day, _why(exc)))
                continue
            for title, tag, ext in oral.sections(tree):
                if oral.TAGS.get(tag) != "Urgent Question":
                    continue
                try:
                    payload = client.get_json("{0}/debates/debate/{1}.json".format(oral.API, ext),
                                              "hansard", "debate-{0}".format(ext), archive=False)
                except FetchError as exc:
                    gaps.append("Hansard UQ {0!r}: {1}".format(title, _why(exc)))
                    continue
                r = filt.filter_item(taxonomy, watchlist, title or "", _debate_text(payload))
                if not (r.tier == 1 or r.watchlist_hits):
                    continue
                url = "https://hansard.parliament.uk/{0}/{1}/debates/{2}/".format(house, day.isoformat(), ext)
                out.append({"trigger": "uq", "ref": ext, "date": day.isoformat(),
                            "line": "Urgent question ({0}, {1}): {2}. Matched: {3}. {4}".format(
                                house, _day(day), (title or "").strip(),
                                ", ".join((r.matched_terms + r.watchlist_hits)[:4]), url)})
    return out


def closing_bucket(days_left):
    """The nearest threshold at or above days_left, or None once past them all."""
    for t in sorted(CLOSING_THRESHOLDS):
        if days_left <= t:
            return t
    return None


def closing_alerts(conn, today):
    from src import consultations_page
    out = []
    for row in consultations_page.entries(conn):
        if row.get("x") or row.get("tr") != 1 or not row.get("cl"):
            continue
        try:
            closes = datetime.date.fromisoformat(row["cl"][:10])
        except ValueError:
            continue
        left = (closes - today).days
        if left < 0 or left > max(CLOSING_THRESHOLDS):
            continue
        bucket = closing_bucket(left)
        when = "today" if left == 0 else ("tomorrow" if left == 1 else "in {0} days".format(left))
        out.append({"trigger": "closing", "ref": _norm_url(row.get("u")) or row.get("t"), "date": str(bucket),
                    "line": "Closes {0} ({1}): {2}, {3}. {4}".format(
                        when, _day(closes), row.get("t"), row.get("w") or "", row.get("u") or "")})
    return out


# -- the run --------------------------------------------------------------------

ORDER = ("moved", "stage", "whatson", "uq", "si", "opened", "closing")
HEADINGS = {"moved": "Board bills that moved", "stage": "Stages in the next 7 days",
            "whatson": "On the next sitting day", "uq": "Urgent questions",
            "si": "New SIs under watched Acts", "opened": "Consultations just opened",
            "closing": "Consultations closing"}


def collect(conn, client, taxonomy, watchlist, today, only=None):
    """Every alert the triggers raise today, before dedupe, plus fetch gaps."""
    gaps = []
    board = board_bills(conn)
    run = set(only or ORDER)
    found = []
    if run & {"stage", "moved"}:
        found += [a for a in stage_alerts(client, board, today, gaps) if a["trigger"] in run]
    if "whatson" in run:
        found += whatson_alerts(client, board, today, gaps)
    if "uq" in run:
        found += uq_alerts(client, taxonomy, watchlist, today, gaps)
    if "si" in run:
        found += si_alerts(client, watchlist, today, gaps)
    if "opened" in run:
        found += opened_alerts(client, taxonomy, watchlist, known_urls(conn), today, gaps)
    if "closing" in run:
        found += closing_alerts(conn, today)
    return found, gaps


def fresh(found, ledger):
    """Alerts not yet sent, one per key, in ORDER."""
    seen, out = set(), []
    for a in sorted(found, key=lambda a: ORDER.index(a["trigger"])):
        k = key(a["trigger"], a["ref"], a["date"])
        if k in ledger or k in seen:
            continue
        seen.add(k)
        out.append(a)
    return out


def due_within_a_day(alert, today):
    """Urgent enough for a DM under the Today page (A1, 22 November 2026):
    something due today or tomorrow, or an urgent question on our issues.
    Everything else waits on the morning page."""
    trig, date = alert.get("trigger"), str(alert.get("date") or "")
    if trig == "uq":
        return True
    if trig == "closing":
        return date in ("0", "1")
    if trig in ("stage", "whatson"):
        try:
            return (datetime.date.fromisoformat(date) - today).days <= 1
        except ValueError:
            return False
    return False


def message(alerts, today, gaps=()):
    lines = ["Same-day alerts, {0} (filter matches, not yet reviewed)".format(_day(today))]
    for trig in ORDER:
        group = [a for a in alerts if a["trigger"] == trig]
        if not group:
            continue
        lines.append("")
        lines.append("*{0}*".format(HEADINGS[trig]))
        lines.extend("- " + a["line"] for a in group)
    if gaps:
        lines.append("")
        lines.append("Could not check: " + "; ".join(gaps[:6]) + (" and {0} more".format(len(gaps) - 6)
                                                                  if len(gaps) > 6 else ""))
    return "\n".join(lines)


def _why(exc):
    """The cause alone (the URL is in the archive log), so the DM stays short."""
    return str(getattr(exc, "cause", None) or exc)


def _day(d):
    return "{0} {1}".format(d.strftime("%A"), d.day) + d.strftime(" %B")


def _short(text, cap=140):
    t = " ".join((text or "").split())
    return t if len(t) <= cap else t[:cap].rsplit(" ", 1)[0] + "..."
