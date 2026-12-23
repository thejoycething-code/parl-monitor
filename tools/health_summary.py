"""The daily health summary: one DM at 07:30 London (docs/mac-mini-runner.md, step 5).

    python3 tools/health_summary.py              # print it
    python3 tools/health_summary.py --dm         # and DM it
    python3 tools/health_summary.py --logs DIR --offline   # a copy of the logs, no GitHub

Jobs now run in two places, the Mac Mini first and GitHub as the backup, and
neither one's failure alerts say what the other did. This says it all at once:

  * stalled Mini runs first (20 October 2026, tools/stall_check.py): a run
    with a start line and no done or FAILED line past its JOB_TIMEOUT plus a
    margin, or a job holding the runner lock that long. The stall watch DMs
    them within half an hour; this repeats them every morning;
  * what ran in the last 24 hours on the Mini (from its own logs) and on
    GitHub, what failed, and what is running or queued now;
  * GitHub Actions minutes: the last 24 hours by trigger, the 7-day
    average, and how many whole days in a row came in under 60 -- the
    plan's bar for making the repo private again (7 in a row);
  * the new countries (11 October 2026, src/country_health.py): ONE compact
    section per region, Europe and Latam, plus a line for their shared jobs
    (daily vote briefs, the editions session judge): failed and stale jobs
    first, then step gaps in each job's last run (edition, vote briefs, judge,
    agenda, chamber, courts, backfill, ...), editions behind their cadence and
    these countries' overdue sources. A clean region is one line;
  * the published store's size (11 October 2026), with a warning once it
    nears GitHub's 2 GiB per-asset limit (tools/db_state.py size_warnings);
  * every overdue source from tools/coverage.py, EVERY day, with the ones
    first seen in the last day marked NEW (the new countries' under their
    region instead). The coverage watch itself now
    alerts only on new or worsening problems (coverage.py --state), so this
    is where a known one stays visible.

Never fails the job: a summary that cannot reach GitHub or the store says so
in its own text, because silence would read as "all well".
"""

from __future__ import annotations

import datetime
import json
import os
import re
import sqlite3
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

REPO = "thejoycething-code/parl-monitor"
LOGS = os.path.join(os.path.expanduser("~"), "runner", "logs")
STATE = os.path.join(ROOT, "data", "coverage-state.json")
LOCK_JOB = os.path.join(os.path.expanduser("~"), "runner", "locks", "state", "job")
SELF = "health"
# Runs of these say nothing about the pipeline: the alerter fires on every
# completed run and skips itself unless one failed.
GITHUB_IGNORE = {"Failure alert"}

START = re.compile(r"^(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ) mini_run (\S+) \(ref ")
DONE = re.compile(r"^(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ) mini_run (\S+) done")
FAILED = re.compile(r"^\s+FAILED at (.+)$")
# Printed by tools/mini_run.sh just before it starts itself again for the
# collect phase ("collecting outside ...") or the judge's score phase
# ("scoring outside ...").
PHASE_SPLIT = "outside the writers' lock first"


def _ts(text):
    return datetime.datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(
        tzinfo=datetime.timezone.utc)


def mini_runs_full(lines):
    """[(job, started, outcome, gaps)] from one mini_run log, oldest first.

    As mini_runs, at any age, and with each run's own "[gap]" lines (stripped)
    for the country section (src/country_health.py, 11 October 2026).
    """
    runs, cur, rerun = [], None, False
    for line in lines:
        m = START.match(line)
        if m:
            # After "re-running the new one" the wrapper starts over in the
            # same process: one run, not an unfinished one and a second.
            if cur and rerun and cur[0] == m.group(2):
                rerun = False
                continue
            if cur:
                runs.append(cur)
            cur, rerun = [m.group(2), _ts(m.group(1)), "running", []], False
            continue
        if cur is None:
            continue
        # The same holds for a run split into phases (14 November 2026,
        # tools/mini_run.sh): the wrapper starts itself again for the collect
        # or score phase and the child prints the start line again. Until 22
        # November every such run read as one "never finished" plus one done.
        if "re-running the new one" in line or PHASE_SPLIT in line:
            rerun = True
            continue
        if DONE.match(line):
            cur[2] = "ok"
            runs.append(cur)
            cur = None
            continue
        f = FAILED.match(line)
        if f:
            cur[2] = "FAILED at " + f.group(1).strip()
            runs.append(cur)
            cur = None
            continue
        # A gap printed again in the same run (the save phase re-running the
        # new wrapper reprints the score phase's refusals) is one gap.
        if "[gap]" in line and line.strip() not in cur[3]:
            cur[3].append(line.strip())
    if cur:
        runs.append(cur)
    return [tuple(r) for r in runs]


def mini_runs(lines, since):
    """[(job, started, outcome)] from one mini_run log, newest last.

    outcome: "ok", "FAILED at <stage>: <why>", or "running" when the log
    ends inside a run (it may still be going, or it died without a word).
    """
    return [(j, s, o) for j, s, o, _g in mini_runs_full(lines) if s >= since]


def read_mini_full(logs):
    """Every run in the Mini's logs (the last 400 kB of each), with its gap
    lines, oldest first; None when there are no logs."""
    runs = []
    if not os.path.isdir(logs):
        return None
    for name in sorted(os.listdir(logs)):
        if not name.endswith(".log") or name.startswith("test-"):
            continue
        path = os.path.join(logs, name)
        with open(path, encoding="utf-8", errors="replace") as handle:
            handle.seek(max(0, os.path.getsize(path) - 400_000))
            runs.extend(mini_runs_full(handle.read().splitlines()))
    return sorted((r for r in runs if r[0] != SELF), key=lambda r: r[1])


# A WEEKLY RUN INSIDE A DAILY SWEEP (23 December 2026): tools/sweep_region.py runs each
# country's weekly in daily mode and logs "== es-weekly: exit 0 in 2294s" in the sweep's
# own log, not a mini_run start/done pair in es-weekly.log. Without these the country
# section called Spain, France and Brazil "stale" (last ok 11 days ago) though their
# collectors had run cleanly every morning.
SWEEP_MEMBER = re.compile(r"^== ([a-z0-9-]+): exit 0 in \d+s")


def sweep_oks(lines):
    """{job: [started]} for each sweep member that exited 0, dated by its sweep's start."""
    out, started = {}, None
    for line in lines:
        m = START.match(line)
        if m:
            started = _ts(m.group(1))
            continue
        m = SWEEP_MEMBER.match(line)
        if m and started:
            out.setdefault(m.group(1), []).append(started)
    return out


def read_sweep_oks(logs):
    """sweep_oks over every sweep-*.log (the last 400 kB of each); {} when there are none."""
    out = {}
    if not os.path.isdir(logs):
        return out
    for name in sorted(os.listdir(logs)):
        if not (name.startswith("sweep-") and name.endswith(".log")):
            continue
        path = os.path.join(logs, name)
        with open(path, encoding="utf-8", errors="replace") as handle:
            handle.seek(max(0, os.path.getsize(path) - 400_000))
            for job, times in sweep_oks(handle.read().splitlines()).items():
                out.setdefault(job, []).extend(times)
    return out


def read_mini(logs, since, full=None):
    full = read_mini_full(logs) if full is None else full
    if full is None:
        return None
    return [(j, s, o) for j, s, o, _g in full if s >= since]


def read_github(since):
    """[(workflow, created, status, conclusion)] since `since`, or None."""
    out = subprocess.run(
        ["gh", "run", "list", "-R", REPO, "-L", "200", "--json",
         "workflowName,createdAt,status,conclusion"],
        capture_output=True, text=True)
    if out.returncode:
        return None
    try:
        rows = json.loads(out.stdout)
    except ValueError:
        return None
    return [(r["workflowName"], _ts(r["createdAt"]), r["status"], r.get("conclusion") or "")
            for r in rows
            if r["workflowName"] not in GITHUB_IGNORE and _ts(r["createdAt"]) >= since]


# GITHUB MINUTES (docs/mac-mini-runner.md, "Going private"). A public repo's
# billing page shows none, so they are counted the way billing counts them:
# each job's run time rounded UP to the minute; skipped jobs bill nothing.
PRIVATE_BAR = 60          # minutes a day
PRIVATE_DAYS = 7          # whole days in a row under the bar
TRIGGERS = (("workflow_dispatch", "hand-started"), ("schedule", "schedule"),
            ("push", "push"), ("workflow_run", "alerts"))


def job_minutes(jobs):
    """Billable-style minutes of one run's jobs: each rounded up, skipped free."""
    total = 0
    for job in jobs:
        if job.get("conclusion") in (None, "skipped") or not job.get("started_at") \
                or not job.get("completed_at"):
            continue
        secs = (_ts(job["completed_at"]) - _ts(job["started_at"])).total_seconds()
        if secs > 0:
            total += -(-int(secs) // 60)
    return total


def _gh_json_pages(path):
    out = subprocess.run(["gh", "api", "--paginate", path], capture_output=True, text=True)
    if out.returncode:
        raise RuntimeError(out.stderr.strip()[:200])
    dec, text, i, pages = json.JSONDecoder(), out.stdout, 0, []
    while i < len(text):
        while i < len(text) and text[i].isspace():
            i += 1
        if i < len(text):
            page, i = dec.raw_decode(text, i)
            pages.append(page)
    return pages


def read_minutes(now, days=PRIVATE_DAYS + 1):
    """[(created, event, minutes)] for every run in the last `days` days, or None."""
    import concurrent.futures
    since = (now - datetime.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        runs = [r for page in _gh_json_pages(
            "repos/{0}/actions/runs?per_page=100&created=>={1}".format(REPO, since))
            for r in page.get("workflow_runs", [])]

        def one(run):
            jobs = [j for page in _gh_json_pages(
                "repos/{0}/actions/runs/{1}/jobs?per_page=100&filter=all".format(REPO, run["id"]))
                for j in page.get("jobs", [])]
            return (_ts(run["created_at"]), run["event"], job_minutes(jobs))

        with concurrent.futures.ThreadPoolExecutor(8) as pool:
            return list(pool.map(one, runs))
    except Exception:                                        # noqa: BLE001
        return None


def minutes_summary(rows, now):
    """{last24, by_trigger, week, per_day, streak} from read_minutes' rows.

    per_day and the streak count WHOLE UTC days only (today is partial): the
    streak is how many days in a row, ending yesterday, came in under the bar.
    """
    since = now - datetime.timedelta(hours=24)
    last = [(e, m) for c, e, m in rows if c >= since]
    by = {}
    for event, mins in last:
        by[event] = by.get(event, 0) + mins
    today = now.date()
    per_day = {}
    for created, _e, mins in rows:
        day = created.date()
        if day < today:
            per_day[day] = per_day.get(day, 0) + mins
    week_days = [today - datetime.timedelta(days=k) for k in range(1, PRIVATE_DAYS + 1)]
    week = sum(per_day.get(d, 0) for d in week_days)
    streak = 0
    for d in week_days:
        if per_day.get(d, 0) >= PRIVATE_BAR:
            break
        streak += 1
    return {"last24": sum(m for _e, m in last), "by_trigger": by, "week": week,
            "per_day": per_day, "streak": streak}


def overdue_found(db_path, state_path, today):
    """[(key, age, text, is_new)] from coverage.check, or None if the store is
    unreadable. The key lets the country section (src/country_health.py) take
    the new countries' problems out of the general list."""
    import coverage
    if not os.path.exists(db_path):
        return None
    conn = sqlite3.connect(db_path)
    found = []
    try:
        lines = coverage.check(conn, today=today, log=lambda *a: None, quiet=True, found=found)
    except sqlite3.Error:
        return None
    finally:
        conn.close()
    state = coverage.load_state(state_path)
    fresh = {(today - datetime.timedelta(days=1)).isoformat(), today.isoformat()}
    return [(key, age, text, state.get(key, {}).get("first", today.isoformat()) in fresh)
            for (key, age), text in zip(found, lines)]


def overdue_sources(db_path, state_path, today):
    """[(text, is_new)] from coverage.check, or None if the store is unreadable."""
    found = overdue_found(db_path, state_path, today)
    return None if found is None else [(t, n) for _k, _a, t, n in found]


def store_size(sidecar_path):
    """Lines on the published store's size, from the committed sidecar, with
    db_state's size warnings (the split is the next step past 2 GiB per
    release asset). None when the sidecar cannot be read."""
    import db_state
    try:
        with open(sidecar_path, encoding="utf-8") as handle:
            side = json.load(handle) or {}
    except (OSError, ValueError):
        return None
    size, gz = side.get("bytes"), side.get("gz_bytes")
    if not size:
        return None
    out = ["• {0:.2f} GB{1}; GitHub's limit is {2:.2f} GB per asset".format(
        size / 1e9, ", {0:.2f} GB compressed".format(gz / 1e9) if gz else " (published uncompressed)",
        db_state.ASSET_LIMIT / 1e9)]
    out.extend("• :warning: " + line for line in db_state.size_warnings(size, gz))
    return out


RAW_WARN_BYTES = 50 * 10 ** 9


def raw_size(sidecar_path):
    """A line on the raw archive's size on GitHub (13 November 2026, Chris:
    keep every day for now, look again at about 50 GB), from data/raw.json.
    None when the sidecar cannot be read."""
    try:
        with open(sidecar_path, encoding="utf-8") as handle:
            folders = (json.load(handle) or {}).get("folders") or {}
    except (OSError, ValueError):
        return None
    total = sum(int((f or {}).get("bytes") or 0) for f in folders.values())
    if not total:
        return None
    line = "• raw archive on GitHub: {0:.1f} GB in {1} folder(s)".format(total / 1e9, len(folders))
    if total >= RAW_WARN_BYTES:
        line = ("• :warning: raw archive on GitHub: {0:.1f} GB, past {1:.0f} GB: time to decide how many "
                "days to keep (docs/mac-mini.md)").format(total / 1e9, RAW_WARN_BYTES / 1e9)
    return [line]


def disk_lines():
    """The Mini's free disk (tools/disk_check.py; 14 November 2026)."""
    try:
        import disk_check
        line = disk_check.health_line()
    except Exception:                                        # noqa: BLE001
        return []
    return [line] if line else []


PASS_PAT_WARN_DAYS = 14


def pass_lines(runner=None, now=None):
    """The Mini's secrets from Proton Pass (tools/mini_secrets.sh, 22 November
    2026): a warning when the last rebuild failed, when the last good copy is
    over a day old, or when the runner's PAT expires within 14 days
    (PASS_PAT_EXPIRES=YYYY-MM-DD in ~/runner/settings). Silent otherwise, and
    silent without the marker ~/runner/secrets-from-pass."""
    runner = runner or os.path.join(os.path.expanduser("~"), "runner")
    now = now or datetime.datetime.now(datetime.timezone.utc)
    if not os.path.exists(os.path.join(runner, "secrets-from-pass")):
        return []

    def read(name):
        try:
            with open(os.path.join(runner, name), encoding="utf-8") as handle:
                return handle.read().strip()
        except OSError:
            return ""

    out = []
    good, error = read("secrets-state/last-good"), read("secrets-state/last-error")
    if error:
        out.append("• :warning: secrets from Proton Pass: the last rebuild failed ({0}); jobs run on "
                   "the copy from {1}".format(error[:160], good or "before the switch"))
    elif good:
        try:
            when = datetime.datetime.strptime(good, "%Y-%m-%dT%H:%M:%SZ").replace(
                tzinfo=datetime.timezone.utc)
            if now - when > datetime.timedelta(days=1):
                out.append("• :warning: secrets from Proton Pass: last rebuilt {0}".format(good))
        except ValueError:
            pass
    for line in read("settings").splitlines():
        if line.startswith("PASS_PAT_EXPIRES="):
            try:
                day = datetime.date.fromisoformat(line.split("=", 1)[1].strip().strip("'\""))
            except ValueError:
                continue
            left = (day - now.date()).days
            if left <= PASS_PAT_WARN_DAYS:
                out.append("• :warning: the Mini's Proton Pass PAT expires {0} ({1} days): make a new "
                           "one and replace it in the Keychain (docs/mac-mini.md)".format(day, left))
    return out


META_TOKEN_WARN_DAYS = 10


def meta_token_lines(runner=None, now=None):
    """The Meta Ad Library token's expiry (tools/mp_ads.py; 22 November 2026,
    Chris: "Build ... 6"): META_AD_TOKEN_EXPIRES=YYYY-MM-DD in
    ~/runner/settings, a warning from ten days before. Silent without it."""
    runner = runner or os.path.join(os.path.expanduser("~"), "runner")
    now = now or datetime.datetime.now(datetime.timezone.utc)
    try:
        with open(os.path.join(runner, "settings"), encoding="utf-8") as handle:
            lines = handle.read().splitlines()
    except OSError:
        return []
    out = []
    for line in lines:
        if not line.startswith("META_AD_TOKEN_EXPIRES="):
            continue
        try:
            day = datetime.date.fromisoformat(line.split("=", 1)[1].strip().strip("'\""))
        except ValueError:
            continue
        left = (day - now.date()).days
        if left <= META_TOKEN_WARN_DAYS:
            out.append("• :warning: the Meta Ad Library token {0} {1}{2}: make a new long-lived one, "
                       "replace it in Proton Pass and update META_AD_TOKEN_EXPIRES (tools/mp_ads.py)".format(
                           "expired" if left < 0 else "expires", day,
                           "" if left < 0 else " ({0} days)".format(left)))
    return out


def ip_watch_lines(offline=False):
    """The Mini's public address against the sites that allowlisted it
    (tools/ip_watch.py, 13 December 2026). Never fails the summary."""
    if offline:
        return []
    try:
        import ip_watch
        return ip_watch.watch_lines()
    except Exception as exc:                                # noqa: BLE001
        return ["• the address watch failed: {0}".format(str(exc)[:160])]


def _http_json(url, headers):
    import urllib.request
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def monthly_cost_lines(now=None, db_path=None, marker_dir=None, minutes=None, http=None, pg_size=None):
    """H4 (Chris, 22 November 2026, "Monthly cost line"): once a month, the
    first health run of a London month, one line each for GitHub's Actions
    minutes, the MCP copy's Supabase disk, Vercel's deployments, the Meta
    token's expiry and the monitor's X reads. A part that cannot be read
    says so in its line; the whole thing never raises. Returns [] on the
    other days (marker data/health/costs-<YYYY-MM>.sent)."""
    now = now or datetime.datetime.now(datetime.timezone.utc)
    from zoneinfo import ZoneInfo
    local = now.astimezone(ZoneInfo("Europe/London"))
    month = local.strftime("%Y-%m")
    marker_dir = marker_dir or os.path.join(ROOT, "data", "health")
    marker = os.path.join(marker_dir, "costs-{0}.sent".format(month))
    if os.path.exists(marker):
        return []
    http = http or _http_json
    first = local.replace(day=1, hour=0, minute=0, second=0, microsecond=0).astimezone(datetime.timezone.utc)
    prev = (local.replace(day=1) - datetime.timedelta(days=1))
    out = ["\n*Monthly costs* ({0})".format(prev.strftime("%B %Y") if local.day <= 7 else local.strftime("%B %Y so far"))]
    since = (first if local.day > 7 else prev.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
             .astimezone(datetime.timezone.utc))
    try:
        rows = minutes if minutes is not None else read_minutes(now, days=(now - since).days + 1)
        if rows is None:
            raise ValueError("Actions not readable")
        used = sum(m for c, _e, m in rows if since <= c < (first if local.day <= 7 else now))
        out.append("• GitHub Actions: {0:,} minutes".format(int(round(used))))
    except Exception as exc:                                 # noqa: BLE001
        out.append("• GitHub Actions: not read ({0})".format(str(exc)[:80]))
    try:
        size = pg_size() if pg_size else None
        if size is None:
            dsn = os.environ.get("PM_SYNC_DSN")
            if not dsn:
                raise ValueError("no PM_SYNC_DSN on this machine")
            import psycopg
            with psycopg.connect(dsn) as pg:
                size = pg.execute("SELECT pg_database_size(current_database())").fetchone()[0]
        out.append("• Supabase (the MCP copy): {0:.2f} GB on disk".format(size / 1e9))
    except Exception as exc:                                 # noqa: BLE001
        out.append("• Supabase: not read ({0})".format(str(exc)[:80]))
    try:
        token = os.environ.get("VERCEL_TOKEN")
        if not token:
            raise ValueError("no VERCEL_TOKEN on this machine")
        team = os.environ.get("VERCEL_ORG_ID") or "team_rpnwoDBcJ5Wz1K5P8UCTGY2k"
        project = os.environ.get("VERCEL_PROJECT_ID") or "prj_Cv2N8QJyqEKqdtphNT5X79sIVYsq"
        got = http("https://api.vercel.com/v6/deployments?projectId={0}&teamId={1}&since={2}&limit=100".format(
            project, team, int(since.timestamp() * 1000)), {"Authorization": "Bearer " + token})
        deps = got.get("deployments") or []
        failed = sum(1 for d in deps if (d.get("state") or d.get("readyState")) == "ERROR")
        out.append("• Vercel: {0}{1} deployment(s) of the staff site, {2} failed".format(
            len(deps), "+" if (got.get("pagination") or {}).get("next") else "", failed))
    except Exception as exc:                                 # noqa: BLE001
        out.append("• Vercel: not read ({0})".format(str(exc)[:80]))
    expiry = None
    try:
        with open(os.path.join(os.path.expanduser("~"), "runner", "settings"), encoding="utf-8") as handle:
            for line in handle:
                if line.startswith("META_AD_TOKEN_EXPIRES="):
                    expiry = line.split("=", 1)[1].strip().strip("'\"")
    except OSError:
        pass
    out.append("• Meta Ad Library token: {0}".format(
        "expires {0}".format(expiry) if expiry else "expiry not recorded (META_AD_TOKEN_EXPIRES)"))
    try:
        conn = sqlite3.connect("file:{0}?mode=ro".format(db_path or os.path.join(ROOT, "data", "parl-monitor.db")), uri=True)
        n = conn.execute("SELECT COUNT(*) FROM social_seen WHERE platform = 'X' AND fetched_on >= ?",
                         (since.date().isoformat(),)).fetchone()[0]
        out.append("• X: {0:,} public posts read by the monitor (no paid API)".format(n))
    except Exception as exc:                                 # noqa: BLE001
        out.append("• X: not read ({0})".format(str(exc)[:80]))
    try:
        os.makedirs(marker_dir, exist_ok=True)
        with open(marker, "w", encoding="utf-8") as handle:
            handle.write(now.isoformat() + "\n")
    except OSError:
        pass
    return out


def backfill_lines(db_path, now=None):
    """The X and Facebook post backfill's progress (tools/social_posts.py;
    22 November 2026, Chris: "Build ... 4"): accounts still to look up, posts
    still to read, the last week's pace and a rough finish. Silent once both
    are done, or without the tables."""
    now = now or datetime.datetime.now(datetime.timezone.utc)
    try:
        conn = sqlite3.connect("file:{0}?mode=ro".format(db_path), uri=True)
    except sqlite3.Error:
        return []
    try:
        import social_posts as sp
        if not sp._has(conn, "social_seen"):
            return []
        accounts, unread = sp.left(conn)
        if not accounts and not unread:
            return []
        week = (now.date() - datetime.timedelta(days=7)).isoformat()
        done = conn.execute("SELECT COUNT(*) FROM social_seen WHERE fetched_on >= ?", (week,)).fetchone()[0]
    except Exception as exc:                                # noqa: BLE001
        return ["• social posts backfill: progress not read ({0})".format(str(exc)[:120])]
    finally:
        conn.close()
    line = "• social posts backfill: {0:,} account(s) still to look up, {1:,} post(s) still to read; ".format(
        accounts, unread)
    if done:
        days = unread / (done / 7.0)
        line += "{0:,} read in the last 7 days, so about {1} at this pace (done about {2})".format(
            done, "{0:.0f} day(s)".format(days) if days < 14 else "{0:.0f} weeks".format(days / 7),
            (now.date() + datetime.timedelta(days=round(days))).isoformat())
    else:
        line += "none read in the last 7 days"
    return [line]


def london(when):
    try:
        from zoneinfo import ZoneInfo
        return when.astimezone(ZoneInfo("Europe/London")).strftime("%a %H:%M")
    except Exception:                                        # noqa: BLE001
        return when.strftime("%a %H:%MZ")


BULK_LOGIN = "Open States bulk files now need a login"   # tools/us_states.BULK_LOGIN
META_REFUSED = "Meta Ad Library token refused"          # tools/mp_ads.TOKEN_REFUSED


def source_warnings(full):
    """Lines for a source that changed under us, from each job's LATEST run
    whatever its age (a weekly says it once a week; this repeats it every
    morning until a run reads it again): Open States' bulk files answering
    with a sign-in page (22 November 2026)."""
    last = {}
    for job, started, outcome, gaps in full or []:
        last[job] = (started, gaps)
    out = []
    for job, (started, gaps) in sorted(last.items()):
        hit = [g for g in gaps if BULK_LOGIN in g]
        if hit:
            out.append("• :warning: {0} ({1} at {2}, {3} session file(s)); the state "
                       "legislatures fall back to the API's daily cap".format(
                           BULK_LOGIN, job, london(started), len(hit)))
        if any(META_REFUSED in g for g in gaps):
            out.append("• :warning: {0} ({1} at {2}): members' paid ads are not being read; make a new "
                       "long-lived token and replace it in Proton Pass (tools/mp_ads.py)".format(
                           META_REFUSED, job, london(started)))
    return out


def render(now, mini, github, overdue, running_job, minutes=None, countries=None,
           moved=0, country_jobs=(), store=None, stalls=None, warnings=None):
    """The summary text. `countries`: the lines of src/country_health.section,
    placed after the Mini and GitHub runs; `moved`: how many overdue sources
    that section took out of the general list (said in its heading);
    `country_jobs`: the jobs whose failures that section names, so the Mini
    list does not name them twice; `stalls`: tools/stall_check's findings,
    first, and not named again as "never finished"."""
    out = ["*parl-monitor health, {0} London*".format(london(now))]
    stalled = set()
    if stalls:
        import stall_check
        out.append("\n*Stalled Mini runs*")
        for stall in stalls:
            stalled.add(stall["job"])
            out.append("• :rotating_light: " + stall_check.line(stall, now, london))
    if warnings:
        out.append("\n*Sources that changed*")
        out.extend(warnings)

    out.append("\n*Mac Mini, last 24h*")
    if mini is None:
        out.append("• no Mini logs found (is this running on the Mini?)")
    elif not mini:
        out.append("• nothing ran")
    else:
        failed = [r for r in mini if r[2].startswith("FAILED")]
        ok = [r for r in mini if r[2] == "ok"]
        out.append("• {0} run(s): {1} ok, {2} failed".format(len(mini), len(ok), len(failed)))
        hidden = 0
        for job, started, outcome in failed:
            if job in country_jobs:
                hidden += 1
                continue
            out.append("• :x: {0} at {1}: {2}".format(job, london(started), outcome[10:][:160]))
        for job, started, outcome in mini:
            if outcome == "running" and job != running_job and job not in stalled:
                if job in country_jobs:
                    hidden += 1
                    continue
                out.append("• :warning: {0} at {1} never finished".format(job, london(started)))
        if hidden:
            out.append("• {0} more on the new countries' jobs: see Country editions".format(hidden))
    if running_job:
        out.append("• running now: {0}".format(running_job))

    out.append("\n*GitHub, last 24h*")
    if github is None:
        out.append("• could not read GitHub's runs")
    elif not github:
        out.append("• nothing ran")
    else:
        bad = [r for r in github if r[3] in ("failure", "cancelled", "timed_out", "startup_failure")]
        live = [r for r in github if r[2] in ("queued", "in_progress", "waiting", "pending")]
        out.append("• {0} run(s), {1} failed, {2} running or queued (backup runs the "
                   "Mini covered count as ok)".format(len(github), len(bad), len(live)))
        # One line per workflow: a job retried eight times by hand is one
        # problem, and eight lines of it bury the one-off below it.
        by_name = {}
        for name, created, _s, concl in bad:
            by_name.setdefault(name, []).append((created, concl))
        for name, fails in sorted(by_name.items(), key=lambda kv: -max(c for c, _x in kv[1]).timestamp()):
            latest, concl = max(fails)
            out.append("• :x: {0}: {1}{2}, latest {3}".format(
                name, concl, " x{0}".format(len(fails)) if len(fails) > 1 else "", london(latest)))
        for name, created, status, _c in live:
            out.append("• :hourglass: {0}: {1} since {2}".format(name, status, london(created)))

    if countries:
        out.extend(countries)

    out.append("\n*GitHub minutes*")
    if minutes is None:
        out.append("• could not count GitHub's minutes")
    else:
        named = dict(TRIGGERS)
        parts = ["{0} {1}".format(named.get(e, e), m) for e, m in
                 sorted(minutes["by_trigger"].items(), key=lambda kv: -kv[1]) if m]
        out.append("• last 24h: {0}{1}".format(minutes["last24"],
                                                " ({0})".format(", ".join(parts)) if parts else ""))
        out.append("• last 7 whole days: {0}, about {1} a day".format(
            minutes["week"], round(minutes["week"] / PRIVATE_DAYS)))
        if minutes["streak"] >= PRIVATE_DAYS:
            out.append("• :white_check_mark: {0} days in a row under {1}: ready to make the repo "
                       "private".format(minutes["streak"], PRIVATE_BAR))
        else:
            out.append("• {0} day(s) in a row under {1} ({2} needed before going private)".format(
                minutes["streak"], PRIVATE_BAR, PRIVATE_DAYS))

    if store:
        out.append("\n*Store*")
        out.extend(store)

    out.append("\n*Overdue sources*{0}".format(
        " (the new countries' {0} are under Country editions)".format(moved) if moved else ""))
    if overdue is None:
        out.append("• could not read the store, so coverage is unknown")
    elif not overdue:
        out.append("• none: every pipeline and feed is within its cadence")
    else:
        new = sum(1 for _t, n in overdue if n)
        out.append("• {0} overdue, {1} new".format(len(overdue), new))
        for text, is_new in sorted(overdue, key=lambda x: not x[1]):
            out.append("• {0}{1}".format("*NEW* " if is_new else "", text))
    return "\n".join(out)


def minutes_or_none(now):
    rows = read_minutes(now)
    return None if rows is None else minutes_summary(rows, now)


def _arg(argv, name):
    if name in argv and argv.index(name) + 1 < len(argv):
        return argv[argv.index(name) + 1]
    return None


def needs_attention(path=None):
    """True when the jobs status feed (data/status.json, written by health.sh
    just before this) lists anything worst-first, or cannot be read."""
    path = path or os.path.join(ROOT, "data", "status.json")
    try:
        with open(path, encoding="utf-8") as handle:
            feed = json.load(handle)
    except (OSError, ValueError):
        return True
    return bool(feed.get("attention") or feed.get("errors"))


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    now = datetime.datetime.now(datetime.timezone.utc)
    since = now - datetime.timedelta(hours=24)
    running = None
    try:
        with open(LOCK_JOB, encoding="utf-8") as handle:
            running = handle.read().strip() or None
    except OSError:
        pass
    if running == SELF:
        running = None
    logs = _arg(argv, "--logs") or LOGS
    full = read_mini_full(logs)
    found = overdue_found(os.path.join(ROOT, "data", "parl-monitor.db"), STATE, now.date())
    countries, rest, moved = None, None if found is None else [(t, n) for _k, _a, t, n in found], 0
    from src import country_health
    try:
        import coverage
        countries, rest = country_health.section(full, found, now, london, running,
                                                 coverage.PIPELINES, ROOT,
                                                 sweep_oks=read_sweep_oks(logs))
        moved = 0 if found is None else len(found) - len(rest)
    except Exception as exc:                                # noqa: BLE001
        countries = ["\n*Country editions (new countries)*",
                     "• the country section failed: {0}".format(str(exc)[:160])]
    offline = "--offline" in argv
    stalls = None
    try:
        import stall_check
        stalls = stall_check.check(now, logs=logs)
    except Exception as exc:                                # noqa: BLE001
        print("stall check failed: {0}".format(exc))
    text = render(now, read_mini(logs, since, full), None if offline else read_github(since),
                  rest, running, None if offline else minutes_or_none(now),
                  countries=countries, moved=moved,
                  country_jobs=country_health.all_jobs() if countries else (),
                  store=(store_size(os.path.join(ROOT, "data", "parl-monitor.db.json")) or [])
                  + (raw_size(os.path.join(ROOT, "data", "raw.json")) or [])
                  + disk_lines() + pass_lines() + meta_token_lines() + ip_watch_lines(offline)
                  + (monthly_cost_lines(now) if "--dm" in argv else [])
                  + backfill_lines(os.path.join(ROOT, "data", "parl-monitor.db"), now) or None,
                  stalls=stalls, warnings=source_warnings(full))
    print(text)
    if "--dm" in argv:
        from src import publish
        try:
            # The Today page (A1): an all-clear morning waits on the page;
            # a morning with something wrong is still a DM.
            result = publish.slack_dm(publish.load_secrets(), text, urgent=needs_attention())
        except Exception as exc:                            # noqa: BLE001
            result = {"error": str(exc)}
        print("\nDM: {0}".format(result.get("error") or result.get("skipped") or "sent"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
