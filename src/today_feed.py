"""The Today page: one morning page instead of a stream of DMs (A1).

Chris, 22 November 2026 (monitor ideas board, pick A1): "A Today page on the
staff site that gathers the alerts, petition and opposition watch, health and
anything waiting on you, newest first with a seen tick. DMs only for things
due within a day."

HOW IT WORKS

* `publish.slack_dm` asks `routed()` first. When the Mac Mini runs a job
  (tools/mini_run.sh exports TODAY_PAGE=1) and the message is not urgent, the
  text is written here as one small file instead of being sent:

      data/today/<YYYY-MM-DD>/<HHMMSS>-<source>-<sha8>.json

  One file per message, so two jobs (and the Mini's lanes) never edit the same
  file and a pull-rebase never conflicts. mini_run.sh commits data/ as usual.
* Urgent messages still go as DMs: job failures, disk warnings, live debates,
  and same-day alerts due within a day (run_alerts splits its own message).
  `URGENT_SOURCES` lists the scripts whose every DM is urgent; a caller can
  also say `urgent=True`.
* The deploy (jobs/deploy-tracker.sh, weekdays 06:45 London) builds
  partner_site/today.html from the last `DAYS` days of files plus the jobs
  status feed, so the page is ready before the working day. Weekend messages
  wait for Monday's page, which is the point.
* Off the Mini (GitHub's backup runs, a laptop, the tests) TODAY_PAGE is
  unset and every DM is sent exactly as before.

The page keeps "seen" ticks in the reader's browser (localStorage): a tick is
a reading aid, not a record, and nothing is written back.
"""

from __future__ import annotations

import datetime
import glob
import hashlib
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FEED_DIR = os.path.join(ROOT, "data", "today")
DAYS = 7             # the page shows this many days of messages
KEEP_DAYS = 45       # older day folders are pruned by the page build

# Scripts whose every DM is urgent (still sent straight away). The name is the
# script's file name without .py, as `source_name()` reads it from argv.
URGENT_SOURCES = {
    "alert_failure",        # a job failed
    "disk_check",           # the Mini's disk is filling
    "ssd_watch",            # the runner's SSD is missing
    "stall_check", "stall_watch",
    "live_debate", "country_live_debate",     # a debate on our issues is on now
}

# How each source reads on the page: (label, group). Unknown sources show
# their script name in the "Other" group.
SOURCES = {
    "run_alerts": ("Same-day alerts", "Alerts"),
    "latam_alerts": ("Latin America alerts", "Alerts"),
    "health_summary": ("Mini health", "Health"),
    "petition_watch": ("Petition watch", "Watch"),
    "opposition_watch": ("Opposition watch", "Watch"),
    "division_brief": ("Division brief", "Votes"),
    "devolved_brief": ("Devolved vote brief", "Votes"),
    "vote_day": ("Vote-day sheet", "Votes"),
    "response_drafts": ("Consultation response drafts", "Waiting on you"),
    "supporter_guides": ("Supporter guide", "Waiting on you"),
    "iterable_export": ("Supporter export", "Waiting on you"),
    "day_sweep": ("Day sweep", "Watch"),
    "eu_day_sweep": ("EU day sweep", "Watch"),
    "debate_report": ("Debate report", "Debates"),
    "country_debate_report": ("Country debate report", "Debates"),
    "post_un_calls": ("UN calls", "Watch"),
    "country_edition": ("Country edition", "Editions"),
    "country5ca_post": ("Country 5CA", "Editions"),
    "prov_monitor": ("Regional edition", "Editions"),
    "latam_monitor": ("Latin America edition", "Editions"),
}
for _code in ("ie", "de", "us", "eu", "ca", "au"):
    SOURCES[_code + "_monitor"] = ("{0} edition".format(_code.upper()), "Editions")

GROUP_ORDER = ("Waiting on you", "Alerts", "Votes", "Debates", "Watch", "Health", "Editions", "Other")


def enabled():
    """True when DMs that are not urgent go to the Today page (the Mini)."""
    return os.environ.get("TODAY_PAGE") == "1"


def source_name(argv0=None):
    """The calling script's name, 'tools/petition_watch.py' -> 'petition_watch'."""
    name = os.path.basename(argv0 if argv0 is not None else (sys.argv[0] if sys.argv else ""))
    return re.sub(r"\.py$", "", name) or "unknown"


def is_urgent(source, urgent=None):
    if urgent is not None:
        return bool(urgent)
    return source in URGENT_SOURCES


def routed(source=None, urgent=None):
    """Should this DM go to the Today page instead of Slack?"""
    return enabled() and not is_urgent(source or source_name(), urgent)


def add(text, source=None, when=None, feed_dir=None, job=None):
    """Write one message to the feed. Returns the file's path."""
    feed_dir = feed_dir or FEED_DIR
    source = source or source_name()
    when = when or datetime.datetime.now(datetime.timezone.utc)
    digest = hashlib.sha256((source + "\n" + text).encode("utf-8")).hexdigest()[:8]
    day_dir = os.path.join(feed_dir, when.strftime("%Y-%m-%d"))
    os.makedirs(day_dir, exist_ok=True)
    safe = re.sub(r"[^a-z0-9_-]+", "-", source.lower())[:40] or "unknown"
    path = os.path.join(day_dir, "{0}-{1}-{2}.json".format(when.strftime("%H%M%S"), safe, digest))
    record = {"at": when.isoformat(timespec="seconds"), "source": source, "text": text,
              "job": job or os.environ.get("MINI_JOB") or os.environ.get("JOB") or None}
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(record, handle, ensure_ascii=False, indent=1)
        handle.write("\n")
    return path


def load(feed_dir=None, days=DAYS, today=None):
    """Messages from the last `days` days, newest first."""
    feed_dir = feed_dir or FEED_DIR
    today = today or datetime.date.today()
    first = (today - datetime.timedelta(days=days - 1)).isoformat()
    out = []
    for day_dir in sorted(glob.glob(os.path.join(feed_dir, "????-??-??"))):
        if os.path.basename(day_dir) < first:
            continue
        for path in sorted(glob.glob(os.path.join(day_dir, "*.json"))):
            try:
                with open(path, encoding="utf-8") as handle:
                    rec = json.load(handle)
            except (OSError, ValueError):
                continue
            if not isinstance(rec, dict) or not rec.get("text"):
                continue
            rec["id"] = os.path.basename(path)[:-5]
            out.append(rec)
    out.sort(key=lambda r: (r.get("at") or "", r["id"]), reverse=True)
    return out


def prune(feed_dir=None, keep_days=KEEP_DAYS, today=None):
    """Delete day folders older than keep_days. Returns how many went."""
    import shutil
    feed_dir = feed_dir or FEED_DIR
    today = today or datetime.date.today()
    cut = (today - datetime.timedelta(days=keep_days)).isoformat()
    gone = 0
    for day_dir in glob.glob(os.path.join(feed_dir, "????-??-??")):
        if os.path.basename(day_dir) < cut:
            shutil.rmtree(day_dir, ignore_errors=True)
            gone += 1
    return gone


# -- the page -------------------------------------------------------------------

def e(text):
    return html.escape("" if text is None else str(text), quote=True)


_LINK = re.compile(r"<(https?://[^|>\s]+)\|([^>]+)>")          # Slack's <url|label>
_BARE = re.compile(r"<(https?://[^|>\s]+)>")
_MDLINK = re.compile(r"\[([^\]]+)\]\((https?://[^)\s]+)\)")
_URL = re.compile(r"(?<![\"'=>])(https?://[^\s<]+[^\s<.,;:)\]])")
_BOLD = re.compile(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])")


def slack_html(text):
    """Slack mrkdwn (and the odd markdown link) as safe HTML."""
    links = []

    def keep(url, label):
        links.append('<a href="{0}" target="_blank" rel="noopener">{1}</a>'.format(e(url), e(label)))
        return "\x00{0}\x00".format(len(links) - 1)

    text = _LINK.sub(lambda m: keep(m.group(1), m.group(2)), text)
    text = _BARE.sub(lambda m: keep(m.group(1), m.group(1)), text)
    text = _MDLINK.sub(lambda m: keep(m.group(2), m.group(1)), text)
    text = _URL.sub(lambda m: keep(m.group(1), re.sub(r"^https?://(www\.)?", "", m.group(1))[:60]), text)
    out = e(text)
    out = _BOLD.sub(r"<b>\1</b>", out)
    out = re.sub(r"\x00(\d+)\x00", lambda m: links[int(m.group(1))], out)
    return out.replace("\n", "<br>")


def first_line(text, n=140):
    line = next((l.strip() for l in text.splitlines() if l.strip()), "")
    line = _LINK.sub(lambda m: m.group(2), line)
    line = re.sub(r"[*_`]", "", line)
    return line if len(line) <= n else line[: n - 1].rstrip() + "…"


def label_for(source):
    return SOURCES.get(source, (source.replace("_", " ").capitalize(), "Other"))


def london(iso):
    try:
        from zoneinfo import ZoneInfo
        dt = datetime.datetime.fromisoformat(iso)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=datetime.timezone.utc)
        return dt.astimezone(ZoneInfo("Europe/London"))
    except (ValueError, TypeError):
        return None


CSS = """
.td-wrap { max-width:60rem; }
.td-top { display:flex; flex-wrap:wrap; gap:.5rem; align-items:center; margin:0 0 1rem; }
.td-top button { font:700 .8rem Roboto, sans-serif; border:1.5px solid #D6E4FD; background:#fff; color:#2F6FE0; border-radius:999px; padding:.42rem .85rem; cursor:pointer; }
.td-top .td-n { font-size:.85rem; color:#5F6670; }
.td-att { background:#fff; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; padding:.8rem 1rem; margin-bottom:1rem; border-left:4px solid #C5221F; }
.td-att.ok { border-left-color:#1B7F3B; }
.td-att h2 { font:700 1rem Roboto, sans-serif; margin:0 0 .35rem; }
.td-att ul { margin:.2rem 0 0 1.1rem; padding:0; font-size:.88rem; }
.td-day { font:700 .78rem Roboto, sans-serif; letter-spacing:.05em; text-transform:uppercase; color:#5F6670; margin:1.2rem 0 .5rem; }
.td-item { background:#fff; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; margin-bottom:.55rem; }
.td-item summary { list-style:none; cursor:pointer; display:grid; grid-template-columns:auto minmax(0,1fr) auto; gap:.7rem; align-items:center; padding:.7rem .9rem; }
.td-item summary::-webkit-details-marker { display:none; }
.td-tick { width:1.3rem; height:1.3rem; border-radius:50%; border:2px solid #C4CAD3; display:inline-grid; place-items:center; font-size:.75rem; color:#fff; background:#fff; cursor:pointer; padding:0; }
.td-item.seen .td-tick { background:#1B7F3B; border-color:#1B7F3B; }
.td-item.seen summary .td-t { color:#5F6670; font-weight:500; }
.td-t { font:700 .93rem/1.35 Roboto, sans-serif; color:#20242a; overflow-wrap:anywhere; }
.td-s { display:block; font:500 .76rem Roboto, sans-serif; color:#5F6670; margin-top:.15rem; }
.td-g { font:700 .66rem/1 Roboto, sans-serif; letter-spacing:.04em; padding:.3rem .45rem; border-radius:999px; background:#EEF1F6; color:#5F6670; white-space:nowrap; }
.td-g.Waiting { background:#FDE7E7; color:#B80000; } .td-g.Alerts { background:#FFF3CD; color:#7A5B00; } .td-g.Votes { background:#E8F0FE; color:#2F6FE0; }
.td-body { padding:0 1rem .9rem 2.9rem; font-size:.88rem; line-height:1.5; color:#3A4048; overflow-wrap:anywhere; }
.td-body a { color:#2F6FE0; }
.td-empty { color:#5F6670; font-size:.9rem; }
.td-foot { color:#8A9097; font-size:.78rem; margin-top:1.2rem; }
.td-item.hide { display:none; }
@media (max-width: 600px) { .td-body { padding-left:1rem; } .td-item summary { grid-template-columns:auto minmax(0,1fr); } .td-g { grid-column:2; justify-self:start; } }
"""

JS = r"""
(function(){
  var KEY = 'today-seen', seen = {};
  try { seen = JSON.parse(localStorage.getItem(KEY) || '{}') || {}; } catch (e) { seen = {}; }
  var items = [].slice.call(document.querySelectorAll('.td-item')), hide = false;
  function save(){ try { localStorage.setItem(KEY, JSON.stringify(seen)); } catch (e) {} }
  function count(){ var n = items.filter(function(d){ return !seen[d.dataset.id]; }).length;
    document.getElementById('td-n').textContent = n ? n + ' not seen yet' : 'All seen'; }
  function paint(d){ d.classList.toggle('seen', !!seen[d.dataset.id]); d.classList.toggle('hide', hide && !!seen[d.dataset.id]); }
  items.forEach(function(d){
    paint(d);
    d.querySelector('.td-tick').addEventListener('click', function(ev){ ev.preventDefault(); ev.stopPropagation();
      if (seen[d.dataset.id]) delete seen[d.dataset.id]; else seen[d.dataset.id] = 1; save(); paint(d); count(); });
    d.addEventListener('toggle', function(){ if (d.open && !seen[d.dataset.id]) { seen[d.dataset.id] = 1; save(); paint(d); count(); } });
  });
  document.getElementById('td-all').addEventListener('click', function(){ items.forEach(function(d){ seen[d.dataset.id] = 1; paint(d); }); save(); count(); });
  document.getElementById('td-hide').addEventListener('click', function(){ hide = !hide; this.textContent = hide ? 'Show seen' : 'Hide seen'; items.forEach(paint); });
  count();
})();
"""


def attention_html(status):
    """The jobs status feed's verdict as the page's first card."""
    if not status:
        return ('<div class="td-att"><h2>Mini health: no status read</h2>'
                '<p class="td-s">The jobs status feed was not available to this build. '
                '<a href="/jobs.html">Jobs</a></p></div>')
    att = status.get("attention") or []
    head = (status.get("summary") or {}).get("headline") or ("All clear" if not att else "{0} item(s) need attention".format(len(att)))
    when = london(status.get("generated_at") or "")
    stamp = when.strftime("%a %d %b %H:%M") if when else "?"
    rows = "".join("<li>{0}</li>".format(e(a)) for a in att[:12])
    more = '<p class="td-s">{0} more on <a href="/jobs.html">Jobs</a>.</p>'.format(len(att) - 12) if len(att) > 12 else ""
    return ('<div class="td-att{0}"><h2>Mini health: {1}</h2><span class="td-s">As of {2} London · '
            '<a href="/jobs.html">All jobs</a></span>{3}{4}</div>').format(
                "" if att else " ok", e(head), e(stamp), "<ul>{0}</ul>".format(rows) if rows else "", more)


def render(items, status=None, built=None):
    """The whole page (the sidebar goes on in tools/wrap_site.py)."""
    from src import brand
    built = built or datetime.datetime.now(datetime.timezone.utc)
    when = london(built.isoformat())
    days = {}
    for rec in items:
        local = london(rec.get("at") or "")
        key = local.strftime("%A %-d %B") if local else "Undated"
        days.setdefault(key, []).append((local, rec))
    blocks = []
    for day, recs in days.items():
        blocks.append('<h3 class="td-day">{0}</h3>'.format(e(day)))
        for local, rec in recs:
            label, group = label_for(rec.get("source") or "")
            blocks.append(
                '<details class="td-item" data-id="{id}"><summary><button class="td-tick" type="button" '
                'aria-label="Mark seen">✓</button><span><span class="td-t">{title}</span>'
                '<span class="td-s">{label} · {time}</span></span><span class="td-g {gclass}">{group}</span></summary>'
                '<div class="td-body">{body}</div></details>'.format(
                    id=e(rec["id"]), title=e(first_line(rec["text"])), label=e(label),
                    time=e(local.strftime("%H:%M") if local else ""), gclass=e(group.split()[0]),
                    group=e(group), body=slack_html(rec["text"])))
    body = "".join(blocks) or '<p class="td-empty">Nothing in the last {0} days.</p>'.format(DAYS)
    eyebrow = "Today · built {0} London".format(when.strftime("%a %-d %b %H:%M") if when else "")
    page = ("<!doctype html><html lang=\"en-GB\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>Today · CitizenGO staff</title>"
            "<link href=\"https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&display=swap\" rel=\"stylesheet\">"
            "<style>body{font-family:Roboto,-apple-system,'Segoe UI',sans-serif;color:#20242a;margin:0}/*__BRAND_CSS__*/" + CSS +
            "</style></head><body>" + brand.header(eyebrow, "Today") +
            '<div class="td-wrap">' + attention_html(status) +
            '<div class="td-top"><span class="td-n" id="td-n"></span><button id="td-all" type="button">Mark all seen</button>'
            '<button id="td-hide" type="button">Hide seen</button>'
            '<a class="td-n" href="/check.html">Monthly check</a> · <a class="td-n" href="/jobs.html">Jobs</a></div>' + body +
            '<p class="td-foot">Everything the monitor would have sent you by DM in the last {0} days, newest first. '
            'Urgent things (failures, a debate on now, anything due within a day) still come by DM as well. '
            'Ticks are kept in this browser only.</p></div>'.format(DAYS) +
            "<script>" + JS + "</script></body></html>")
    return brand.inject(page)


def build(site_dir, feed_dir=None, status=None, today=None):
    from src import home_page
    page = render(load(feed_dir, today=today), status)
    path = os.path.join(site_dir, "today.html")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(page, "today.html"))
    return path
