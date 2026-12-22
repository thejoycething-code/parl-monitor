"""/alerts.html: James Bot's sitting alerts and every UK council moment (Chris, 22 December 2026).

    from src import alerts_page
    alerts_page.build(site_dir, conn)

Two parts. First, the top-three alerts James Bot has sent (committees and councils), from his ledger
data/alerts/sittings-sent.json (src/sitting_alerts.py). Then every moment on our issues the council reader found
(uk_council_moments, tools/uk_councils_pull.py and tools/uk_councils_video.py), newest meeting first, with the
speaker where the minutes or the webcast name one, the quote, and links to the minutes and the recording at the
time it was said. A meeting James Bot alerted is marked. Staff only, like the rest of the site.
"""

from __future__ import annotations

import html
import json
import os
from datetime import date, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SENT = os.path.join(ROOT, "data", "alerts", "sittings-sent.json")
DAYS = 60
ALERT_DAYS = 28

CSS = """
.al { max-width:62rem; } .al h2 { font:700 1.1rem Roboto,sans-serif; margin:1.6rem 0 .5rem; }
.al .m { border:1px solid #E6E8EB; border-radius:8px; padding:.7rem .85rem; margin:.6rem 0; }
.al .m h3 { font:700 .95rem Roboto,sans-serif; margin:0 0 .3rem; }
.al .s { color:#6B7178; font-size:.82rem; } .al ul { margin:.3rem 0 0; padding-left:1.1rem; }
.al li { margin:.35rem 0; font-size:.9rem; } .al q { font-style:italic; }
.al .tag { display:inline-block; font:700 .68rem Roboto,sans-serif; border-radius:999px; padding:.15rem .45rem;
  margin-left:.3rem; background:#E3F0E6; color:#1E5B2E; vertical-align:middle; }
.al .filter { margin:.4rem 0 .8rem; } .al .filter input { padding:.35rem .5rem; width:18rem; max-width:100%; }
"""

SCRIPT = """
<script>
(function(){var box=document.getElementById('alq');if(!box)return;box.addEventListener('input',function(){
var q=box.value.toLowerCase();document.querySelectorAll('#councils .m').forEach(function(el){
el.style.display=!q||el.textContent.toLowerCase().indexOf(q)>=0?'':'none';});});})();
</script>
"""


def e(text):
    return html.escape("" if text is None else str(text), quote=True)


def link(url, text):
    if not url or not str(url).startswith(("https://", "http://")):
        return ""
    return "<a href='{0}' target='_blank' rel='noopener'>{1}</a>".format(e(url), e(text))


def clock(seconds):
    try:
        s = int(float(seconds))
    except (TypeError, ValueError):
        return ""
    return "%d:%02d:%02d" % (s // 3600, s % 3600 // 60, s % 60) if s >= 3600 else "%d:%02d" % (s // 60, s % 60)


def at_time(video, seconds):
    """The recording at the moment: Public-i links already carry their start time; YouTube takes t=."""
    if not video:
        return ""
    if seconds in (None, "") or "start_time" in video:
        return video
    try:
        s = int(float(seconds))
    except (TypeError, ValueError):
        return video
    if "youtube.com" in video or "youtu.be" in video:
        return "%s%st=%d" % (video, "&" if "?" in video else "?", s)
    return video


def load_sent(path=SENT):
    try:
        with open(path, encoding="utf-8") as fh:
            got = json.load(fh)
        return got if isinstance(got, dict) else {}
    except (OSError, ValueError):
        return {}


def _table(conn, name):
    try:
        return {r[1] for r in conn.execute("PRAGMA table_info(%s)" % name)}
    except Exception:                                       # noqa: BLE001
        return set()


def council_meetings(conn, since):
    """Moments grouped by meeting, newest meeting first."""
    have = _table(conn, "uk_council_moments")
    if not have:
        return []
    want = ("council", "council_name", "body", "meeting_id", "meeting_date", "source_url", "speaker", "party",
            "role", "quote", "video_url", "start_seconds", "item_title", "source_kind")
    rows = conn.execute(
        "SELECT %s FROM uk_council_moments WHERE meeting_date >= ? "
        "ORDER BY meeting_date DESC, council, meeting_id, COALESCE(start_seconds, 0)" % ", ".join(
            c if c in have else "NULL" for c in want), (since,)).fetchall()
    meetings, order = {}, []
    for row in rows:
        r = dict(zip(want, row))
        key = (r["council"], r["meeting_id"])
        if key not in meetings:
            meetings[key] = {"council": r["council"], "name": r["council_name"] or r["council"], "body": r["body"],
                             "date": r["meeting_date"], "meeting_id": r["meeting_id"], "url": r["source_url"],
                             "moments": []}
            order.append(key)
        meetings[key]["moments"].append(r)
    return [meetings[k] for k in order]


def recent_alerts(sent, today, days=ALERT_DAYS):
    edge = (today - timedelta(days=days)).isoformat()
    got = [(k, v) for k, v in sent.items() if (v.get("sent") or "") >= edge]
    return sorted(got, key=lambda kv: (kv[1].get("sent") or "", kv[1].get("date") or ""), reverse=True)


def who(m):
    name = m.get("speaker") or ""
    extra = ", ".join(p for p in (m.get("party"), m.get("role")) if p)
    if name:
        return name + (" (%s)" % extra if extra else "")
    return m.get("role") or ""


def render_alerts(alerts):
    if not alerts:
        return "<p class='s'>No alert sent in the last %d days.</p>" % ALERT_DAYS
    out = []
    for key, v in alerts:
        items = "".join(
            "<li>{0}<q>{1}</q> {2}{3}</li>".format(
                "<b>%s</b>: " % e(t.get("who")) if t.get("who") else "", e(t.get("quote")),
                link(t.get("url"), "Source ↗"), " <span class='s'>%s</span>" % e(t["why"]) if t.get("why") else "")
            for t in v.get("top") or [])
        kind = "Council" if key.startswith("uk-councils:") else "Committee"
        out.append("<div class='m'><h3>{0}</h3><p class='s'>{1} · {2} meeting · sent {3}</p><ul>{4}</ul></div>".format(
            e(v.get("body") or key), e(v.get("date") or ""), kind, e(v.get("sent") or ""), items))
    return "".join(out)


def render_councils(meetings, alerted):
    if not meetings:
        return "<p class='s'>No council moment on our issues in the last %d days.</p>" % DAYS
    out = []
    for mt in meetings:
        lis = []
        for m in mt["moments"]:
            video = at_time(m.get("video_url"), m.get("start_seconds"))
            t = clock(m.get("start_seconds"))
            heard = m.get("source_kind") == "video_captions"
            lis.append("<li>{0}{1}<q>{2}</q> {3} {4}</li>".format(
                "<b>%s</b>: " % e(who(m)) if who(m) else "",
                "<span class='s'>%s</span><br>" % e(m["item_title"]) if m.get("item_title") else "",
                e(m.get("quote")),
                link(video, ("Watch at %s ↗" % t) if t else "Watch ↗"),
                "" if heard else link(m.get("source_url"), "Minutes ↗")))
        key = "uk-councils:%s:%s" % (mt["council"], mt["meeting_id"])
        out.append("<div class='m'><h3>{0}: {1}{2}</h3><p class='s'>{3} · {4} moment{5} {6}</p><ul>{7}</ul></div>".format(
            e(mt["name"]), e(mt["body"]), "<span class='tag'>Alert sent</span>" if key in alerted else "",
            e(mt["date"]), len(mt["moments"]), "" if len(mt["moments"]) == 1 else "s",
            link(mt.get("url"), "Meeting page ↗"), "".join(lis)))
    return "".join(out)


def render(alerts, meetings, alerted):
    from src import brand
    councils = len({m["council"] for m in meetings})
    body = ("<div class='al'><p class='s'>James Bot sends you the top three moments on our issues after each "
            "committee or council sitting. The alerts he sent in the last {0} days are first. Below them is every "
            "moment the UK council reader found in the last {1} days: {2} meeting{3} at {4} council{5}.</p>"
            "<h2>Alerts sent</h2>{6}"
            "<h2 id='councils-h'>UK council meetings</h2>"
            "<div class='filter'><input id='alq' type='search' placeholder='Filter by council, speaker or words'></div>"
            "<div id='councils'>{7}</div>"
            "<p class='s'>Councils on Modern.gov are read every morning at 06:20 London (tools/uk_councils_pull.py), "
            "with their webcasts where they publish them. Most minutes say \"Members\" rather than naming who spoke; "
            "a moment heard in a webcast names the councillor when the chair calls them.</p></div>").format(
        ALERT_DAYS, DAYS, len(meetings), "" if len(meetings) == 1 else "s", councils, "" if councils == 1 else "s",
        render_alerts(alerts), render_councils(meetings, alerted))
    doc = ("<!doctype html><html lang=\"en-GB\"><head><meta charset=\"utf-8\">"
           "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>Sitting alerts · CitizenGO staff</title>"
           "<link href=\"https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&display=swap\" rel=\"stylesheet\">"
           "<style>body{font-family:Roboto,-apple-system,'Segoe UI',sans-serif;color:#20242a;margin:0}/*__BRAND_CSS__*/" + CSS +
           "</style></head><body>" + brand.header("Sitting alerts", "Committees and councils: what was said on our issues") +
           body + SCRIPT + "</body></html>")
    return brand.inject(doc)


def build(site_dir, conn, today=None, sent_path=SENT):
    from src import home_page
    today = today or date.today()
    sent = load_sent(sent_path)
    meetings = council_meetings(conn, (today - timedelta(days=DAYS)).isoformat())
    page = render(recent_alerts(sent, today), meetings, set(sent))
    path = os.path.join(site_dir, "alerts.html")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(page, "alerts.html"))
    return path, len(meetings)
