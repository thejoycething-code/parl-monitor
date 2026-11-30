"""Monday publish run (unattended): render the edition, post to Slack, create
the Asana reading task. Companion to the Sunday pull; handoff section 8 cron
design, extended with publishing.

  python3 run_monday.py               # this week's Monday
  python3 run_monday.py 2026-08-10    # explicit week

Human review remains available, not blocking: decisions saved into
reviews/review-<week>.md before this runs are applied (merge-preserved). If
nobody reviewed, the edition ships WATCH/NOTE-only; the ACT-owner validation
makes ownerless urgency structurally impossible in an unattended run.
"""

from __future__ import annotations

import datetime
import os
import re
import sys

import run_weekly
from src import digest, edition_thread, partner, publish

ROOT = os.path.dirname(os.path.abspath(__file__))


def summarise_edition(markdown, week, edition=None, canvas_url=None, tracker_url=None):
    """The Monday channel post (the countdown, Christopher 15 October 2026):
    header, BIG DATE lines, THIS WEEK rows, the next FURTHER AFIELD rows and
    a "+ N more" line, then the Open the edition / Vote tracker links.

    Built from the edition's countdown rows when the edition is given (the
    Monday run always gives it). Without one -- a hand call on a markdown
    file -- the big-date lines are read back from the canvas markdown.
    Returns (summary, acts, deadlines); the last two stay empty, the reading
    task they fed is retired.
    """
    from src import countdown
    if edition is not None:
        return countdown.slack_post(edition, canvas_url, tracker_url), [], []
    m = re.search(r"^### Edition (\d+)", markdown, re.M)
    lines = ["*On our issues, from {0}* · Edition {1}".format(
        countdown.day_label(week), m.group(1) if m else "?"), ""]
    for head in re.findall(r"^> \*\*BIG DATE\*\* · (.+)$", markdown, re.M):
        lines.append("*BIG DATE* " + re.sub(r"\*\*", "*", head))
    links = [x for x in (canvas_url and "<{0}|Open the edition>".format(canvas_url),
                         tracker_url and "<{0}|Vote tracker>".format(tracker_url)) if x]
    if links:
        lines += ["", " · ".join(links)]
    return "\n".join(lines), [], []


def whatson_reread_and_judge(week, judge_max=40, chunk=20, log=print):
    """Read What's On close to publication, then score what it added with the
    FREE session judge (round 2, 16 October 2026; no paid AI API).

    1. run_weekly.refresh_whatson stores the window's matched events,
       unscored (no model).
    2. tools/session_judge.sh tools/uk_whatson_judge.py: Claude Code on the
       Mini, plan allowance, at most `judge_max` items. Where claude is
       missing or not signed in (the GitHub backup run), it exits 3 with a
       [gap] line and nothing is scored: the render shows those items on
       rules alone and the Sunday pull's judge scores them next week.
    Returns the event ids the re-read saw (None when it failed)."""
    from src import db, filter as filt
    from src.http import HttpClient
    import subprocess as _sp
    ws = datetime.date.fromisoformat(week)
    conn = db.init_db(db.connect(os.path.join(ROOT, "data", run_weekly._db_name(week))))
    try:
        client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
        tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
        wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
        seen = run_weekly.refresh_whatson(client, conn, tax, wl, ws, ws + datetime.timedelta(days=6), log=log)
        try:
            # Who sits this week, read again on publication morning (round 3).
            run_weekly.refresh_sitting_days(conn, week, log=log)
        except Exception as exc:                            # noqa: BLE001
            log("sitting days: not refreshed ({0}); the Sunday read stands".format(exc))
    finally:
        conn.close()
    try:
        done = _sp.run(["bash", os.path.join(ROOT, "tools", "session_judge.sh"),
                        os.path.join(ROOT, "tools", "uk_whatson_judge.py"), str(judge_max), str(chunk)],
                       cwd=ROOT, stdout=_sp.PIPE, stderr=_sp.STDOUT, timeout=1800)
        lines = [ln.strip() for ln in (done.stdout or b"").decode("utf-8", "replace").splitlines() if ln.strip()]
        for ln in lines:
            if ln.startswith(("session judge:", "[gap]", "  [gap]")) or "[gap]" in ln:
                log("whatson judge: {0}".format(ln))
    except Exception as exc:                                # noqa: BLE001
        log("whatson judge: did not run ({0}); items render on rules alone".format(exc))
    return seen


def tracker_url():
    base = (run_weekly.load_settings().get("partner_site_url") or "").rstrip("/")
    # Westminster's vote page (23 October 2026: mp-votes.html removed; Chris,
    # "Remove the partner vote trackers").
    return base + "/uk-votes.html" if base else None


def edition_number(conn, week):
    """1 + editions before this week: order-independent, so a re-render or a
    post-render call agree (bare COUNT(*) said 'Edition 1' forever in the
    file header and drifted by call order -- found 2026-08-23)."""
    return 1 + conn.execute("SELECT COUNT(*) FROM editions WHERE "
                            "week_commencing < ?", (week,)).fetchone()[0]


def deadlines_from_store(conn, week, days=21):
    """Reviewed items whose deadline falls within the horizon, for the task."""
    import datetime as _dt
    horizon = (_dt.date.fromisoformat(week) + _dt.timedelta(days=days)).isoformat()
    rows = conn.execute(
        "SELECT title, deadline FROM items WHERE triage_score >= 2 "
        "AND deadline IS NOT NULL AND deadline >= ? AND deadline <= ? ORDER BY deadline",
        (week, horizon)).fetchall()
    return ["{0} (closes {1})".format(r["title"], r["deadline"]) for r in rows]


def mark_duplicate(path=None):
    """Record for the workflow that this run is a redundant retry slot.

    Writes `duplicate=1` to GITHUB_OUTPUT when running in Actions, and does
    nothing at all anywhere else, so a local run is unaffected.
    """
    path = path or os.environ.get("GITHUB_OUTPUT")
    if not path:
        return False
    with open(path, "a", encoding="utf-8") as handle:
        handle.write("duplicate=1\n")
    return True


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    # --no-publish renders, redacts and builds the partner site but posts
    # nothing to Slack and creates no Asana task: the way to exercise the
    # pipeline (and the Vercel deploy) without anything team-visible.
    no_publish = "--no-publish" in sys.argv or os.environ.get("NO_PUBLISH") == "1"
    week = args[0] if args else (
        datetime.date.today() - datetime.timedelta(days=datetime.date.today().weekday())
    ).isoformat()

    # THE DEVOLVED JUDGE, wired here by Christopher's decision 2026-09-06
    # rather than into the three devolved weeklies, which carry no
    # secrets by design -- the separation rule that keeps Slack tokens
    # out of the watching briefs. It runs BEFORE the edition renders so
    # its why-lines are in the edition, isolated so it can never take
    # the publish down.
    #
    # PAID AI OFF (round 3, Chris, 16 October 2026): by default this is the
    # FREE session judge (tools/session_judge.sh tools/devolved_triage.py,
    # Claude Code on the Mini's plan allowance), a catch-up for rows that
    # arrived after Sunday's jobs/uk-session-judge.sh; with nothing pending
    # it never starts a session. Where claude is missing or not signed in
    # (the GitHub backup) it is a [gap] line and the rows wait. The paid
    # API judge runs only with UK_PAID_JUDGE=1, fenced twice as before: an
    # 8-minute wall-clock budget inside (rows left over are picked up next
    # Monday; scores are once-ever, so nothing is lost) and a subprocess
    # timeout outside in case a single HTTP call wedges.
    import subprocess as _sp
    if run_weekly.paid_judge_opted_in():
        cmd, limit = [sys.executable, os.path.join(ROOT, "tools", "devolved_triage.py"),
                      "--budget-seconds", "480"], 660
    else:
        cmd, limit = ["bash", os.path.join(ROOT, "tools", "session_judge.sh"),
                      os.path.join(ROOT, "tools", "devolved_triage.py"), "40", "20"], 1500
    try:
        judged = _sp.run(cmd, cwd=ROOT, stdout=_sp.PIPE, stderr=_sp.STDOUT, timeout=limit)
        lines = [ln for ln in (judged.stdout or b"").decode("utf-8", "replace")
                 .splitlines() if ln.strip()]
        print("devolved judge: {0}".format(lines[-1].strip() if lines else "no output"))
        for ln in lines:
            if re.search(r"\[budget\]|\[gap\]|left unscored|UNSCORED|refuses", ln):
                print("  {0}".format(ln.strip()))
    except _sp.TimeoutExpired:
        print("devolved judge: hit the hard timeout (timeout=660 paid, 1500 session); rows stay "
              "unscored for next week; edition unaffected")
    except Exception as exc:
        print("devolved judge: failed ({0}); edition unaffected".format(exc))

    seen = whatson_reread_and_judge(week)
    path, edition = run_weekly.render_edition(week, run_weekly._db_name(week), with_edition=True,
                                              whatson_live=seen)
    with open(path, "r", encoding="utf-8") as handle:
        markdown = handle.read()

    from src import db
    conn = db.connect(os.path.join(ROOT, "data", run_weekly._db_name(week)))
    number = edition_number(conn, week)
    store_deadlines = deadlines_from_store(conn, week)
    scrub_names = partner.owners_from_store(conn)

    # Publishing is idempotent per week. The 2026-08-10 edition went out twice:
    # a local run after the scheduled slot failed to start, then the delayed
    # cron arrived four hours late and posted again - the delay-proof guard
    # correctly identified it as the legitimate slot, because it was. Whether
    # a run is a duplicate is a fact about what has already been published,
    # not about clocks or cron identities, so it is recorded here in the store
    # (committed by every publish, so a later runner sees an earlier one).
    conn.execute("CREATE TABLE IF NOT EXISTS publish_log ("
                 "week TEXT PRIMARY KEY, message_ts TEXT, canvas_id TEXT, "
                 "asana_gid TEXT, published_at TEXT)")
    already = conn.execute("SELECT published_at, canvas_id FROM publish_log "
                           "WHERE week = ?", (week,)).fetchone()
    force = "--force" in sys.argv
    if already and not no_publish and not force:
        print("already published for w/c {0} at {1} (canvas {2}); skipping the "
              "Slack post and Asana task. Site artefacts still regenerate. "
              "Use --force to publish again.".format(
                  week, already["published_at"], already["canvas_id"]))
        no_publish = True
        # Tell the WORKFLOW, not just the log. The Monday publish has four
        # retry slots by design, and when the primary succeeds a later slot
        # pulls a store that is now stale, does its work, and has its push
        # correctly refused by the lineage guard -- a red run and a real
        # failure alert, every Monday since at least 6 September.
        #
        # The guard is right and must not be softened. What is wrong is
        # ATTEMPTING a push that cannot succeed: a duplicate run has, by
        # definition, nothing new to publish. This is the only fact the
        # workflow needs, and it is the same fact the log line states.
        #
        # It matters more than a tidy run list. A red Monday every Monday is
        # how a team learns to ignore alerts, and a genuinely failing
        # coverage watch then ran for five days unread -- over 1,218 UPR
        # recommendations that had been missing since 3 September.
        mark_duplicate()

    secrets = publish.load_secrets()
    # The countdown summary still carries the canvas slot; edition_thread drops that
    # link and points to the thread instead.
    summary, acts, deadlines = summarise_edition(markdown, week, edition,
                                                 canvas_url=publish.CANVAS_URL_SLOT,
                                                 tracker_url=tracker_url())

    if no_publish:
        slack = {"skipped": "dry run (--no-publish): nothing posted to Slack"}
        asana = {"skipped": "dry run (--no-publish): no reading task created"}
        print("slack: {0}\nasana: {1}".format(slack["skipped"], asana["skipped"]))
        canvas_url = "(dry run)"
    else:
        # Since 30 November 2026 (Christopher): the edition goes out from James Bot as a
        # summary with the full edition in its thread, not as a parl-monitor canvas.
        slack = edition_thread.publish_edition(summary, markdown,
                                               channel=secrets.get("slack_channel_id"))
        if "skipped" in slack:     # a real run that could not post is a failure, not a quiet skip
            slack = {"error": slack["skipped"]}
        print("slack: {0}".format(slack))
        canvas_url = slack.get("permalink", "(not posted to Slack)")
        # The Asana reading task is retired with the editorial loop:
        # Christopher creates his own tasks from the monitor and the briefs.
        asana = {}
        print("asana: {0}".format(asana))
        if slack.get("message_ts"):
            conn.execute("INSERT OR REPLACE INTO publish_log "
                         "(week, message_ts, canvas_id, asana_gid, published_at) "
                         "VALUES (?, ?, ?, ?, ?)",
                         (week, slack.get("message_ts"), slack.get("canvas_id"),
                          asana.get("task_gid"),
                          datetime.datetime.now().isoformat(timespec="seconds")))
            conn.commit()
    # What the paid passes actually cost since the last edition. Recorded
    # rather than remembered: Christopher's standing instruction is to be
    # told when API funds are used, and until 2026-08-24 the only source was
    # my recollection of historic rates.
    from src import spend
    try:
        print(spend.line(conn, since=str(week)))
    except Exception as exc:                                # noqa: BLE001
        print("api spend: not available ({0})".format(exc))
    conn.close()

    # The judge evaluation corpus (Christopher, 2026-09-07): read any sample
    # or review file a human has filled in, write this week's ten-item
    # sample, and refresh the agreement report. All three are committed.
    try:
        from src import evalbank
        ev_conn = db.connect(os.path.join(ROOT, "data", run_weekly._db_name(week)))
        explicit, implicit = evalbank.ingest_samples(ev_conn, os.path.join(ROOT, "reviews"))
        # The marks made on the site (B3, F1, F4; 22 November 2026).
        site_marks = evalbank.ingest_site_marks(ev_conn, os.path.join(ROOT, "data", "marks", "marks.json"))
        if site_marks:
            print("judge eval: {0} verdict(s) labelled from the site's marks".format(site_marks))
        sample_path, n_sample = evalbank.write_sample(
            ev_conn, week, os.path.join(ROOT, "reviews", "judge-sample-{0}.md".format(week)))
        evalbank.report(ev_conn, write_to=os.path.join(ROOT, "docs", "judge-eval.md"))
        ev_conn.close()
        print("judge eval: {0} explicit and {1} implicit verdict(s) ingested; sample of {2} -> {3}; docs/judge-eval.md "
              "refreshed".format(explicit, implicit, n_sample,
                                 os.path.relpath(sample_path, ROOT) if sample_path else "none"))
    except Exception as exc:                                # noqa: BLE001
        print("judge eval: skipped ({0})".format(exc))

    # Partner edition: redacted static site, committed alongside the edition.
    import glob
    weeks = sorted(os.path.basename(f)[len("parliamentary-monitor-"):-3]
                   for f in glob.glob(os.path.join(ROOT, "editions", "parliamentary-monitor-*.md")))
    partner_md = partner.redact(markdown, extra_names=scrub_names)
    # The question tables link to a companion page carrying the full text.
    pq_conn = db.connect(os.path.join(ROOT, "data", run_weekly._db_name(week)))
    pq_edition = run_weekly.sections_from_store(
        pq_conn, digest.Edition(week_commencing=week, number=number, mode="normal"))
    # The petitions companion page: petitions are kept out of the report
    # (Christopher, 2026-09-07) and surface here instead.
    from src import intel as _intel
    from src import petitions_page as _petitions_page    # the restyled page (23 Oct 2026)
    pet_page = _petitions_page.build(
        os.path.join(ROOT, "partner_site"), pq_conn,
        _intel.area_names(os.path.join(ROOT, "config", "taxonomy.yaml")))
    # The tracker app (Christopher, 2026-10-18): every tracked item in one
    # full-page view, with calendar, RSS and CSV. Other parliaments' bills
    # (the sidecar tools/make_country_votes.py writes) wait for their own
    # country editions.
    from src import tracker_app as _tracker
    try:
        t_path, t_n, t_changed = _tracker.build(
            os.path.join(ROOT, "partner_site"), pq_conn, datetime.date.today(),
            _intel.area_names(os.path.join(ROOT, "config", "taxonomy.yaml")),
            ())   # the UK edition: Westminster and the devolved legislatures only (Christopher, 2026-10-19)
        print("tracker: {0} item(s), {1} change(s) -> {2}".format(t_n, t_changed, t_path))
    except Exception as exc:                                # noqa: BLE001
        print("tracker: skipped ({0})".format(exc))
        t_n = None
    # The UK's Vote briefs page (Christopher, 2026-10-22): the division briefs in
    # data/briefs/ as pages, before the home page so its search finds them.
    from src import vote_brief_pages as _vote_briefs
    try:
        print("vote briefs: {0} UK brief(s)".format(_vote_briefs.write_uk(os.path.join(ROOT, "partner_site"))))
    except Exception as exc:                                # noqa: BLE001
        print("vote briefs: skipped ({0})".format(exc))
    # The staff site's home page (Christopher, 2026-10-19): this edition as a
    # dashboard; partner.build_site makes it index.html.
    from src import home_page as _home
    try:
        h_path = _home.build(os.path.join(ROOT, "partner_site"), partner_md,
                             counts={"tracked": t_n, "archive": len(weeks), "issues": len(
                                 [a for a in _intel.area_names(os.path.join(ROOT, "config", "taxonomy.yaml"))
                                  if a not in partner.HIDDEN_AREAS])},
                             built=datetime.date.today().strftime("%a %d %b %Y").replace(" 0", " "),
                             db=os.path.join(ROOT, "data", "parl-monitor.db"))
        print("home page: {0}".format(h_path))
    except Exception as exc:                                # noqa: BLE001
        print("home page: skipped ({0})".format(exc))
    # The country editions' home, edition and tracker pages (src/country_site.py,
    # 19 October 2026): built only when TRACKER_COUNTRIES turns them on. Off,
    # the default, this writes nothing and prints nothing.
    from src import country_site as _country_site
    try:
        for line in _country_site.summary_lines(_country_site.build_all(
                os.path.join(ROOT, "partner_site"), pq_conn, datetime.date.today(),
                _intel.area_names(os.path.join(ROOT, "config", "taxonomy.yaml")))):
            print(line)
    except Exception as exc:                                # noqa: BLE001
        print("country site: skipped ({0})".format(exc))
    # The questions and answers page (src/questions_page.py, 24 October 2026):
    # every parliament's written questions on our issues, full width.
    from src import questions_page as _questions_page
    try:
        print("questions page: {0}".format(_questions_page.build(
            os.path.join(ROOT, "partner_site"), pq_conn,
            _intel.area_names(os.path.join(ROOT, "config", "taxonomy.yaml")))))
    except Exception as exc:                                # noqa: BLE001
        print("questions page: skipped ({0})".format(exc))
    pq_conn.close()
    site = partner.build_site(os.path.join(ROOT, "partner_site"), week, partner_md, weeks,
                              pq_rows=pq_edition.pq_rows,
                              pq_background=pq_edition.pq_background)
    print("partner site: {0}".format(site))
    print("petitions page: {0}".format(pet_page or "none (no petitions on our ground yet)"))

    # Internal 5CA tracker: regenerated weekly so the placements the team works
    # from are never staler than an edition. Written to docs/, never to
    # partner_site/ -- stance placements are our analysis, not public record.
    import subprocess
    # Refresh the Commons roster before anything that depends on it: a
    # by-election MP is otherwise absent from the vote tracker, and a departed
    # one still counted, until somebody remembers to run the tool by hand.
    for label, argv in (("roster", ["tools/pull_commons_roster.py"]),
                        # Every tracker division must have its voters in the ledger
                        # BEFORE the tracker and the 5CA sheets build. The 5CA reads
                        # placements from mp_events, and a division the title sweep
                        # cannot see ("Health Bill: Report Stage: New Clause 142")
                        # otherwise contributes nothing to anyone's placement; a NEW
                        # one also has no raw payload yet for the page to render.
                        # First run, 2026-09-10: 13 of 23 signed-off divisions.
                        ("tracker ledger", ["tools/ledger_tracker_divisions.py"]),
                        # The UK's vote pages on the shared template (src/uk_vote_pages.py):
                        # Westminster, Holyrood, the Senedd and the NI Assembly. The old
                        # partner trackers (mp-votes, msp-votes, ms-votes, mla-votes) are
                        # gone (23 October 2026: Chris, "Remove the partner vote trackers").
                        ("uk vote pages", ["tools/make_country_votes.py", "--country", "uk", "--country", "sp",
                                           "--country", "sd", "--country", "ni"]),
                        ("5ca sheets", ["tools/make_5ca_web.py"]),
                        ("5ca matrix", ["tools/make_5ca_matrix.py"]),
                        ("briefs", ["tools/make_briefs.py"]),
                        # Read each brief's Asana approval verdict and act on it
                        # (re-wired 22 November 2026, Chris: "Yes, re-wire it"; it
                        # was left out when the approval tasks came back on 31
                        # August). Before the stage updates, so a rejected brief's
                        # task is not commented on.
                        ("brief approvals", ["tools/check_brief_approvals.py"]),
                        # Tell each bill brief's review task when its bill has moved
                        # on or closed (22 November 2026, Chris: "Build 1").
                        ("brief stage updates", ["tools/brief_stage_updates.py"]),
                        # Pre-fill the Evaluate stage of every closed campaign's brief
                        # that has its petition linked (rulebook section 35).
                        ("brief evaluate", ["tools/brief_evaluate.py", "--due"]),
                        # Keep this week's target list for every live bill, for
                        # the next division to mark (22 November 2026, Chris:
                        # "build 3"; src/target_outcomes.py).
                        ("target snapshots", ["tools/target_outcomes.py", "--snapshot"]),
                        ("brief sheets", ["tools/publish_briefs_to_drive.py"]),
                        # Flag the week's debates for the evening pack task
                        # (17 Sept 2026): the week-ahead's debate-shaped items on
                        # our ground, plus any new sitting of a bill already
                        # flagged. config/debate_watch.yaml is committed by the
                        # workflow; the Mac task pulls it before reading.
                        ("debate watch", ["tools/debate_watch.py", "suggest", "--write", "--days", "10"])):
        # Each tool prints its own one-line summary; relay it rather than
        # discarding it. A log that is silent on success cannot be used to
        # tell "ran and rebuilt" from "never ran" -- and an unattended run is
        # read only through its log.
        try:
            # argv[1:] IS PASSED. It was not: the loop ran only argv[0]
            # and dropped every flag, so a tool added here with an
            # argument would quietly do something other than what this
            # list says it does.
            done = subprocess.run([sys.executable,
                                   os.path.join(ROOT, *argv[0].split("/"))]
                                  + list(argv[1:]),
                                  check=True, cwd=ROOT, stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT)
            out = (done.stdout or b"").decode("utf-8", "replace").strip().splitlines()
            # Skip library noise: a DeprecationWarning on stderr once masked
            # the Drive step's real result, which is the whole point of the
            # relay (2026-08-16).
            def _noise(line):
                low = line.lower()
                return ("warning:" in low or line.startswith((" ", "\t"))
                        or ".py:" in line.split(" ")[0])
            speaking = [l for l in out if l.strip() and not _noise(l)]
            head = speaking[0].strip() if speaking else "ok (no output)"
            if head.lower().startswith(label.lower() + ":"):
                head = head[len(label) + 1:].strip()
            print("{0}: {1}".format(label, head))
            # Detail lines are mostly tallies and output paths, but the ones
            # naming a caveat (unsigned divisions, missing data) are the whole
            # reason to read the log at all.
            for line in speaking[1:]:
                # The Drive publisher's per-brief lines are outcomes, not
                # tallies: six successful uploads once hid behind a single
                # failure head line (2026-08-31), and an unattended run is
                # read only through its log.
                if re.search(r"\bNOT\b|missing|no recorded|gap|stale|gaps"
                             r"|published|FAILED|adopted|no generated", line):
                    print("  {0}".format(line.strip()))
        except Exception as exc:
            print("{0}: failed ({1}); edition unaffected".format(label, exc))
    try:
        done = subprocess.run([sys.executable,
                               os.path.join(ROOT, "tools", "make_5ca_tracker.py"), week],
                              check=True, cwd=ROOT, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT)
        tracker_out = (done.stdout or b"").decode("utf-8", "replace").strip().splitlines()
        print("5ca tracker: {0}".format(tracker_out[0].strip() if tracker_out else "ok"))
    except Exception as exc:
        print("5ca tracker: failed ({0}); edition unaffected".format(exc))

    # Every page of the staff site in the shared sidebar (Christopher,
    # 2026-10-19), after the last step above that writes one.
    try:
        done = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "wrap_site.py"),
                               os.path.join(ROOT, "partner_site")],
                              check=True, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        print((done.stdout or b"").decode("utf-8", "replace").strip())
    except Exception as exc:
        print("wrap-site: failed ({0}); pages keep their own layout".format(exc))
    # The wrap moves every large inline data block to /assets/ (gitignored),
    # for the deploy's copy. This run commits partner_site, so the data goes
    # back into the pages first, as jobs/deploy-tracker.sh does after its
    # upload. Without it the 23 November 2026 publish committed 66 pages
    # (the tracker among them) that only work beside the Mini's assets.
    try:
        done = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "wrap_site.py"), "--inline-data",
                               os.path.join(ROOT, "partner_site")],
                              check=True, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        print((done.stdout or b"").decode("utf-8", "replace").strip())
    except Exception as exc:
        print("wrap-site --inline-data: failed ({0}); committed pages may need /assets/".format(exc))

    # The per-area CSVs are what a campaigner pastes into a Campaigns Brief, so
    # they are refreshed with the tracker rather than left at whatever date they
    # were last generated by hand.
    from src import stance as _stance
    cfg = _stance.load_overrides(os.path.join(ROOT, "config", "stance_overrides.yaml"))
    excluded = set(cfg.get("excluded_from_5ca") or [])
    # DERIVED from the taxonomy, never a literal range: `range(1, 12)`
    # silently stopped at area 11, so area 12 (prostitution and sexual
    # exploitation, added at v1.6) would have had no 5CA sheet and
    # nobody would have been told. The same hardcoded count broke two
    # tests the same day.
    from src import intel as _intel
    all_areas = set(_intel.area_names(
        os.path.join(ROOT, "config", "taxonomy.yaml")))
    # An area with NO STATED POSITION gets no sheet (26 September 2026). A 5CA
    # is built from member stance, and stance.NO_POSITION_AREAS is never
    # scored, so such an area would produce a sheet showing every member as
    # neutral -- which reads as a finding and is an absence. The same constant
    # drives both, so they cannot disagree. (Empty today; organ donation has
    # its position and is kept off the 5CA by excluded_from_5ca instead.)
    excluded |= set(_stance.NO_POSITION_AREAS)
    made = 0
    for area in sorted(all_areas - excluded):
        try:
            subprocess.run([sys.executable, os.path.join(ROOT, "tools", "make_5ca.py"),
                            str(area)], check=True, cwd=ROOT,
                           stdout=subprocess.DEVNULL)
            made += 1
        except Exception as exc:
            print("5ca sheet area {0}: failed ({1})".format(area, exc))
    print("5ca sheets refreshed: {0}".format(made))

    # The devolved sheets, which ran nowhere until 2026-09-04. Their own
    # weeklies refresh them too; here they ride along so a Monday edition
    # never quotes a devolved sheet older than the Westminster ones.
    try:
        done = subprocess.run(
            [sys.executable, os.path.join(ROOT, "tools", "devolved_5ca.py")],
            check=True, cwd=ROOT, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT)
        head = (done.stdout or b"").decode("utf-8", "replace").strip()
        print(head.splitlines()[0] if head else "devolved 5CA: no output")
    except Exception as exc:
        print("devolved 5CA: failed ({0}); edition unaffected".format(exc))

    # PRUNE. make_5ca.py writes a DATED sheet per area per run, so data/5ca
    # had reached 109 files and 47MB IN GIT -- the shape of the problem
    # that forced the store out of the repo at 88MB, growing ~11 files a
    # week. tools/prune_5ca.py was written for this and, like the devolved
    # 5CA tools, was wired nowhere. It keeps the newest set, the oldest
    # (the unregenerable baseline) and the last set of each earlier month,
    # and prints every file it removes.
    # A DRY RUN DOES NOT DELETE. NO_PUBLISH already means "this run is a
    # rehearsal": it holds back Slack and Asana. Removing 31MB of tracked
    # sheets is a larger and less obviously reversible act than deploying
    # a site, so a rehearsal reports what it WOULD free and touches
    # nothing -- the ni_classify contract, one directory over.
    rehearsal = os.environ.get("NO_PUBLISH") == "1"
    argv = [sys.executable, os.path.join(ROOT, "tools", "prune_5ca.py")]
    if not rehearsal:
        argv.append("--apply")
    try:
        done = subprocess.run(argv, check=True, cwd=ROOT,
                              stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT)
        out = (done.stdout or b"").decode("utf-8", "replace").strip().splitlines()
        freed = [ln for ln in out if "freed" in ln]
        print("5ca prune{0}: {1}".format(
            " (rehearsal, nothing deleted)" if rehearsal else "",
            freed[-1] if freed else "nothing to prune"))
    except Exception as exc:
        print("5ca prune: failed ({0}); edition unaffected".format(exc))

    print("edition: {0}".format(path))
    failures = [s for s in (slack, asana) if "error" in s]
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
