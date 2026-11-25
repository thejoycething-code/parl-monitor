"""The job grid and effort versus yield (H1 and H5, 22 November 2026).

H1 "Job grid on the staff site": every Mini job as a green, amber or red tile
from the jobs status feed (tools/status_feed.py), with its last run, next
run and why it failed. Easier to read than the 07:30 DM on a busy morning.

H5 "Effort versus yield by country": for each edition, the lines worth
reading per week (rows, bullets and big dates above Reference, averaged over
the last four weeks' editions) against the Mini job time that country cost
(from the Mini's logs, last 28 days). Some countries may cost hours for very
little; the table shows which, and pausing one stays Chris's call.

Built by the deploy (tools/make_jobs_page.py), which runs on the Mini and so
can read its logs. Nothing here writes anywhere but the page.
"""

from __future__ import annotations

import datetime
import glob
import html
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WINDOW_DAYS = 28

# Edition file prefix -> (label, the jobs that make it). A job not named here
# counts towards the edition whose code it starts with ("pl-weekly" -> pl).
EDITIONS = {
    "parliamentary-monitor": ("United Kingdom", ("sunday-pull", "monday-publish", "uk-session-judge", "alerts",
                                                 "division-watch", "day-sweep", "devolved-watch", "sp-weekly",
                                                 "sd-weekly", "ni-weekly", "vote-briefs-daily", "evening-chain",
                                                 "edition-publish", "pressure-map", "brief-narratives")),
    "latam-monitor": ("Rest of Latin America", ("bo-weekly", "cl-weekly", "co-weekly", "do-weekly", "ec-weekly",
                                                "gt-weekly", "hn-weekly", "pa-weekly", "pe-weekly", "sv-weekly",
                                                "uy-weekly", "latam-monthly")),
    "prov-monitor": ("Regional parliaments", ("prov-weekly", "prov-session-judge")),
    "eu-monitor": ("European Union", ("eu-weekly", "eu-day-sweep", "eu-second-pass", "europe-session-judge")),
}
NAMES = {"ar": "Argentina", "at": "Austria", "au": "Australia", "be": "Belgium", "br": "Brazil", "ca": "Canada",
         "ch": "Switzerland", "de": "Germany", "es": "Spain", "fr": "France", "hr": "Croatia", "hu": "Hungary",
         "ie": "Ireland", "it": "Italy", "mx": "Mexico", "nl": "Netherlands", "pl": "Poland", "pt": "Portugal",
         "sk": "Slovakia", "us": "United States"}

_DATED = re.compile(r"^(.+)-(\d{4}-\d{2}-\d{2})\.md$")
_TS = re.compile(r"^(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ) mini_run (\S+) (\(ref |done)")


def e(text):
    return html.escape("" if text is None else str(text), quote=True)


# -- effort: job time from the Mini's logs ------------------------------------------

def run_spans(lines):
    """[(job, started, seconds)] for every run that logged "done"."""
    out, open_ = [], {}
    for line in lines:
        m = _TS.match(line)
        if not m:
            continue
        when = datetime.datetime.strptime(m.group(1), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)
        job = m.group(2)
        if m.group(3) == "(ref ":
            open_.setdefault(job, when)          # a re-run of the same process keeps the first start
        elif job in open_:
            start = open_.pop(job)
            out.append((job, start, (when - start).total_seconds()))
    return out


def job_seconds(logs, now, days=WINDOW_DAYS):
    """{job: seconds} over the last `days` days, or None without logs."""
    if not os.path.isdir(logs):
        return None
    since = now - datetime.timedelta(days=days)
    total = {}
    for path in glob.glob(os.path.join(logs, "*.log")):
        if os.path.basename(path).startswith("test-"):
            continue
        with open(path, encoding="utf-8", errors="replace") as handle:
            handle.seek(max(0, os.path.getsize(path) - 2_000_000))
            for job, start, secs in run_spans(handle.read().splitlines()):
                if start >= since and 0 <= secs < 86400:
                    total[job] = total.get(job, 0) + secs
    return total


# -- yield: lines worth reading per edition --------------------------------------------

def edition_lines(text):
    """Rows, bullets and big dates above '## Reference' (headers and the
    table rule lines are not lines worth reading; nor are "nothing" lines)."""
    body = text.split("\n## Reference", 1)[0]
    n = 0
    for line in body.splitlines():
        s = line.strip()
        if s.startswith("| ") and not set(s) <= set("|-: ") and not re.match(r"^\|\s*(When|Petition|Answered|Date|Bill)\s*\|", s):
            n += 1
        elif s.startswith(("- ", "* ")) or re.match(r"^\d+\. ", s):
            n += 1
        elif s.startswith("> **BIG DATE"):
            n += 1
    return n


def yields(editions_dir, today, days=WINDOW_DAYS):
    """{edition prefix: (editions, average lines)} for editions dated in the window."""
    first = (today - datetime.timedelta(days=days)).isoformat()
    got = {}
    for path in glob.glob(os.path.join(editions_dir, "*.md")):
        m = _DATED.match(os.path.basename(path))
        if not m or m.group(2) < first or m.group(2) > today.isoformat():
            continue
        with open(path, encoding="utf-8", errors="replace") as handle:
            got.setdefault(m.group(1), []).append(edition_lines(handle.read()))
    return {k: (len(v), sum(v) / len(v)) for k, v in got.items() if v}


def effort_rows(seconds, ylds):
    """[{edition, label, editions, lines_week, hours_week, lines_per_hour, jobs}] worst first."""
    seconds = seconds or {}
    claimed = {j for _p, (_l, jobs) in EDITIONS.items() for j in jobs}
    rows = []
    for prefix in sorted(set(ylds) | set(EDITIONS)):
        if prefix in EDITIONS:
            label, jobs = EDITIONS[prefix]
        else:
            cc = prefix.split("-", 1)[0]
            if cc not in NAMES:
                continue
            label = NAMES[cc]
            jobs = tuple(sorted(j for j in seconds if j.startswith(cc + "-") and j not in claimed))
        n, avg = ylds.get(prefix, (0, 0.0))
        lines_week = avg * n / (WINDOW_DAYS / 7) if n else 0.0
        hours = sum(seconds.get(j, 0) for j in jobs) / 3600 / (WINDOW_DAYS / 7)
        rows.append({"edition": prefix, "label": label, "editions": n, "lines_week": lines_week,
                     "hours_week": hours, "lines_per_hour": (lines_week / hours) if hours else None,
                     "jobs": [j for j in jobs if seconds.get(j)]})
    rows.sort(key=lambda r: (r["lines_per_hour"] if r["lines_per_hour"] is not None else 1e9, -r["hours_week"]))
    return rows


# -- the page -------------------------------------------------------------------

COLOUR = {"ok": "g", "running": "b", "missed": "a", "never_run": "a", "failed": "r"}
WORD = {"ok": "OK", "running": "Running", "missed": "Missed its slot", "never_run": "Never run", "failed": "Failed"}

CSS = """
.jb-k { display:flex; flex-wrap:wrap; gap:.5rem; margin:0 0 1rem; }
.jb-k span { background:#fff; border-radius:999px; box-shadow:0 1px 3px #2B2F3314; padding:.35rem .8rem; font:700 .82rem Roboto, sans-serif; }
.jb-grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(14rem,1fr)); gap:.6rem; }
.jb-t { background:#fff; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; padding:.7rem .85rem; border-top:4px solid #8A9097; min-width:0; }
.jb-t.g { border-top-color:#1B7F3B; } .jb-t.a { border-top-color:#E8A200; } .jb-t.r { border-top-color:#C5221F; } .jb-t.b { border-top-color:#4285F4; }
.jb-t b { font:700 .92rem Roboto, sans-serif; display:block; overflow-wrap:anywhere; }
.jb-t .st { font:700 .72rem Roboto, sans-serif; letter-spacing:.03em; text-transform:uppercase; color:#5F6670; }
.jb-t.r .st { color:#C5221F; } .jb-t.a .st { color:#9A6B00; } .jb-t.g .st { color:#1B7F3B; }
.jb-t p { margin:.3rem 0 0; font-size:.8rem; color:#3A4048; overflow-wrap:anywhere; }
.jb-t p.why { color:#C5221F; }
.jb-h { font:700 1.05rem Roboto, sans-serif; margin:1.6rem 0 .3rem; }
.jb-s { font-size:.82rem; color:#5F6670; margin:0 0 .7rem; max-width:52rem; }
.jb-tw { overflow-x:auto; background:#fff; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; }
.jb-tab { border-collapse:collapse; width:100%; font-size:.84rem; }
.jb-tab th, .jb-tab td { padding:.45rem .7rem; border-bottom:1px solid #E4E8EE; text-align:left; white-space:nowrap; }
.jb-tab td.n, .jb-tab th.n { text-align:right; font-variant-numeric:tabular-nums; }
.jb-tab tr.low td { background:#FFF6E5; }
.jb-foot { color:#8A9097; font-size:.78rem; margin-top:1rem; }
"""


def _when(iso):
    from src.today_feed import london
    d = london(iso) if iso else None
    return d.strftime("%a %-d %b %H:%M") if d else "-"


def render(status, rows):
    from src import brand
    jobs = (status or {}).get("jobs") or []
    order = {"failed": 0, "missed": 1, "never_run": 2, "running": 3, "ok": 4}
    jobs = sorted(jobs, key=lambda j: (order.get(j.get("status"), 9), j.get("job") or ""))
    counts = {}
    for j in jobs:
        counts[j.get("status")] = counts.get(j.get("status"), 0) + 1
    tiles = []
    for j in jobs:
        st = j.get("status") or "never_run"
        why = j.get("last_outcome") if st == "failed" else None
        extra = ""
        if j.get("runs_7d") is not None:
            extra = "<p>{0} run(s) in 7 days{1}</p>".format(
                j["runs_7d"], ", {0} failed".format(j["failed_7d"]) if j.get("failed_7d") else "")
        tiles.append(
            '<div class="jb-t {c}"><span class="st">{w}</span><b>{job}</b>'
            '<p>Last run {last}{gaps}</p><p>Next {next}</p>{why}{extra}</div>'.format(
                c=COLOUR.get(st, ""), w=e(WORD.get(st, st)), job=e(j.get("job")), last=e(_when(j.get("last_run"))),
                gaps=e(", {0} gap(s)".format(j["last_gaps"])) if j.get("last_gaps") else "",
                next=e(_when(j.get("next_slot")) if j.get("next_slot") else "when queued"),
                why='<p class="why">{0}</p>'.format(e(why[:240])) if why else "", extra=extra))
    head = (status or {}).get("summary", {}).get("headline") or "No status read"
    kpis = "".join('<span>{0} {1}</span>'.format(counts.get(k, 0), e(WORD[k])) for k in ("failed", "missed", "running", "ok") if counts.get(k))
    table = ""
    if rows:
        med = sorted(r["lines_per_hour"] for r in rows if r["lines_per_hour"] is not None)
        low = med[len(med) // 4] if len(med) >= 4 else None
        trs = []
        for r in rows:
            cls = ' class="low"' if low is not None and r["lines_per_hour"] is not None and r["lines_per_hour"] <= low else ""
            trs.append('<tr{0}><td>{1}</td><td class="n">{2}</td><td class="n">{3:.0f}</td><td class="n">{4:.1f}</td>'
                       '<td class="n">{5}</td><td>{6}</td></tr>'.format(
                           cls, e(r["label"]), r["editions"], r["lines_week"], r["hours_week"],
                           "{0:.0f}".format(r["lines_per_hour"]) if r["lines_per_hour"] is not None else "-",
                           e(", ".join(r["jobs"]) or "-")))
        table = ('<h2 class="jb-h">Effort versus yield by edition</h2>'
                 '<p class="jb-s">The last {0} days. Lines are rows, bullets and big dates above Reference in the '
                 'edition; hours are Mini job time from its logs. Lowest lines per hour first; the bottom quarter is '
                 'shaded. Pausing a country is your call.</p>'
                 '<div class="jb-tw"><table class="jb-tab"><tr><th>Edition</th><th class="n">Editions</th>'
                 '<th class="n">Lines a week</th><th class="n">Job hours a week</th><th class="n">Lines per hour</th>'
                 '<th>Jobs</th></tr>{1}</table></div>').format(WINDOW_DAYS, "".join(trs))
    page = ("<!doctype html><html lang=\"en-GB\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>Jobs · CitizenGO staff</title>"
            "<link href=\"https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&display=swap\" rel=\"stylesheet\">"
            "<style>body{font-family:Roboto,-apple-system,'Segoe UI',sans-serif;color:#20242a;margin:0}/*__BRAND_CSS__*/" + CSS +
            "</style></head><body>" + brand.header("Jobs · as of " + e(_when((status or {}).get("generated_at"))) + " London",
                                                   "Mini jobs: " + e(head)) +
            '<div class="jb-k">' + kpis + '</div><div class="jb-grid">' + "".join(tiles) + '</div>' + table +
            '<p class="jb-foot">From the jobs status feed (data/status.json, tools/status_feed.py) written by this '
            'deploy on the Mac Mini. Amber: missed its slot or never run; red: the last run failed.</p>'
            "</body></html>")
    return brand.inject(page)


def build(site_dir, status, logs, editions_dir=None, now=None):
    from src import home_page
    now = now or datetime.datetime.now(datetime.timezone.utc)
    rows = effort_rows(job_seconds(logs, now), yields(editions_dir or os.path.join(ROOT, "editions"), now.date()))
    path = os.path.join(site_dir, "jobs.html")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(render(status, rows), "jobs.html"))
    return path, len((status or {}).get("jobs") or []), len(rows)
