"""The same-day division brief (Christopher, 2026-09-07: "Build the division brief")."""

import datetime
import importlib.util
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src.ingest.divisions import Division, Voter  # noqa: E402

spec = importlib.util.spec_from_file_location("division_brief", os.path.join(ROOT, "tools", "division_brief.py"))
brief = importlib.util.module_from_spec(spec)
spec.loader.exec_module(brief)


def V(mid, name, party, vote, seat="Seat"):
    return Voter(member_id=mid, name=name, party=party, seat=seat, vote=vote)


def D(div_id=9001, title="Terminally Ill Adults (End of Life) Bill: Second Reading", ayes=3, noes=2):
    return Division(id=div_id, house="Commons", number=12, title=title,
                    date=datetime.date(2026, 9, 11), aye_count=ayes, no_count=noes)


VOTERS = [V(4858, "Danny Kruger", "Conservative", "no", "East Wiltshire"),
          V(4923, "Kim Leadbeater", "Labour", "aye", "Spen Valley"),
          V(5298, "Lauren Edwards", "Labour (Co-op)", "aye", "Rochester"),
          V(7, "A Liberal", "Liberal Democrat", "aye"),
          V(8, "B Tory", "Conservative", "no")]


class TallyTests(unittest.TestCase):
    def test_party_splits_merge_coop_and_order_by_size(self):
        splits = brief.party_splits(VOTERS)
        self.assertEqual(splits[0], ("Conservative", 0, 2))
        self.assertEqual(splits[1], ("Labour", 2, 0))
        self.assertNotIn("Labour (Co-op)", [p for p, _, _ in splits])

    def test_anchors_report_lobbies_not_verdicts(self):
        rows = dict(brief.anchor_lobbies("Terminally Ill Adults (End of Life) Bill: Second Reading", VOTERS))
        self.assertEqual(rows, {"Danny Kruger": "no", "Kim Leadbeater": "aye", "Lauren Edwards": "aye"})
        self.assertEqual(brief.anchor_lobbies("Crime and Policing Bill: New Clause 1", VOTERS), [])

    def test_an_absent_anchor_is_said_to_be_absent(self):
        rows = dict(brief.anchor_lobbies("Terminally Ill Adults", VOTERS[:2]))
        self.assertEqual(rows["Lauren Edwards"], "did not vote")

    def test_lobby_changes_name_the_switchers_only(self):
        previous = [V(4858, "Danny Kruger", "Conservative", "no"),
                    V(7, "A Liberal", "Liberal Democrat", "no"),      # now aye
                    V(99, "Gone Member", "Labour", "aye")]           # absent today
        changes = brief.lobby_changes(VOTERS, previous)
        self.assertEqual([(c[0], c[3], c[4]) for c in changes], [("A Liberal", "no", "aye")])

    def test_a_member_in_both_lobbies_abstained_and_is_not_a_switcher(self):
        """THE BUG THIS CAUGHT. Wendy Chamberlain was recorded Aye and No on
        the 2025 Third Reading (a deliberate abstention); comparing the
        division with itself reported her as changing lobby."""
        voters = VOTERS + [V(55, "Both Ways", "Liberal Democrat", "aye"), V(55, "Both Ways", "Liberal Democrat", "no")]
        self.assertEqual([v.name for v in brief.both_lobbies(voters)], ["Both Ways"])
        self.assertEqual(brief.lobby_changes(voters, voters), [])


class BriefTests(unittest.TestCase):
    def test_the_brief_carries_result_party_table_anchors_and_lists(self):
        md = brief.brief_markdown(D(), VOTERS, generated="now")
        self.assertIn("**Result: Ayes 3, Noes 2 — passed by 1.**", md)
        self.assertIn("| Conservative | 0 | 2 | 2 |", md)
        self.assertIn("- Danny Kruger: **No**", md)
        self.assertIn("## Ayes (3)", md)
        self.assertIn("**Labour** (2): Kim Leadbeater (Spen Valley); Lauren Edwards (Rochester)", md)
        self.assertIn("https://votes.parliament.uk/Votes/Commons/Division/9001", md)
        self.assertIn("prep_division.py --date 2026-09-11 --our-side aye|no --division 9001", md)

    def test_the_brief_names_no_vote_good_or_bad(self):
        """Meaning is signed by a human through prep_division; this is the record."""
        md = brief.brief_markdown(D(), VOTERS, generated="now")
        for word in ("GOOD", "BAD", "our side", "Verdict:"):
            self.assertNotIn(word, md)

    def test_lobby_changes_render_when_a_comparison_exists(self):
        previous = [V(7, "A Liberal", "Liberal Democrat", "no")]
        md = brief.brief_markdown(D(), VOTERS, previous, "the 2025 Third Reading", generated="now")
        self.assertIn("## Changed lobby since the 2025 Third Reading", md)
        self.assertIn("| A Liberal | Liberal Democrat | Seat | No | Aye |", md)
        self.assertIn("4 of today's voters had no vote in the comparison division", md)

    def test_the_dm_is_short_and_links_the_brief(self):
        text = brief.dm_text(D(), VOTERS, "https://github.com/x/brief.md")
        self.assertIn("Ayes 3, Noes 2 — passed by 1.", text)
        self.assertIn("By party: Conservative 0–2; Labour 2–0; Liberal Democrat 1–0.", text)
        self.assertIn("Anchors: Danny Kruger No; Kim Leadbeater Aye; Lauren Edwards Aye.", text)
        self.assertIn("https://github.com/x/brief.md", text)
        self.assertIn("No meaning is attached", text)


class FakeClient:
    """Answers the two list URLs and one detail URL; counts detail fetches."""

    def __init__(self, divisions, voters):
        self.divisions, self.voters, self.detail_calls = divisions, voters, 0

    def get_json(self, url, feed, slug):
        if "commonsvotes" in url and "search" in url:
            return [{"DivisionId": d.id, "Number": d.number, "Title": d.title,
                     "Date": d.date.isoformat() + "T00:00:00", "AyeCount": d.aye_count,
                     "NoCount": d.no_count} for d in self.divisions]
        if "lordsvotes" in url:
            return []
        self.detail_calls += 1
        d = self.divisions[0]
        return {"DivisionId": d.id, "Number": d.number, "Title": d.title,
                "Date": d.date.isoformat() + "T00:00:00", "AyeCount": d.aye_count, "NoCount": d.no_count,
                "Ayes": [{"MemberId": v.member_id, "Name": v.name, "Party": v.party, "MemberFrom": v.seat}
                         for v in self.voters if v.vote == "aye"],
                "Noes": [{"MemberId": v.member_id, "Name": v.name, "Party": v.party, "MemberFrom": v.seat}
                         for v in self.voters if v.vote == "no"]}


class RunTests(unittest.TestCase):
    def test_a_division_on_our_ground_is_briefed_once(self):
        out = tempfile.mkdtemp()
        client = FakeClient([D()], VOTERS)
        sent = []
        logs = []
        from unittest import mock
        fake = lambda secrets, text, transport=None: sent.append(text) or {"ok": True, "message_ts": "1"}
        with mock.patch.object(brief.publish, "slack_dm", fake):
            brief.run("2026-09-11", out_dir=out, client=client, secrets={}, log=logs.append)
            self.assertTrue(os.path.exists(os.path.join(out, "division-c9001.md")))
            self.assertEqual(len(sent), 1)
            # second run the same afternoon: nothing rewritten, nothing resent
            brief.run("2026-09-11", out_dir=out, client=client, secrets={}, log=logs.append)
        self.assertEqual(len(sent), 1)
        self.assertEqual(client.detail_calls, 1)
        self.assertTrue(any("already briefed" in l for l in logs))

    def test_a_division_off_our_ground_is_ignored(self):
        out = tempfile.mkdtemp()
        client = FakeClient([D(title="Finance Bill: Clause 12")], VOTERS)
        logs = []
        brief.run("2026-09-11", out_dir=out, client=client, dm=False, log=logs.append)
        self.assertEqual(os.listdir(out), [])
        self.assertTrue(any("0 on our ground" in l for l in logs))


class OneMessageTests(unittest.TestCase):
    def test_several_divisions_make_one_dm(self):
        """The rehearsal on the six divisions of 20 June 2025 sent six DMs."""
        out = tempfile.mkdtemp()
        divs = [D(9001, "Terminally Ill Adults (End of Life) Bill: Second Reading"),
                D(9002, "Terminally Ill Adults (End of Life) Bill: Amendment 1")]
        client = FakeClient(divs, VOTERS)
        sent = []
        from unittest import mock
        with mock.patch.object(brief.publish, "slack_dm",
                               lambda s, text, transport=None: sent.append(text) or {"ok": True}):
            brief.run("2026-09-11", out_dir=out, client=client, secrets={}, log=lambda *_: None)
        self.assertEqual(len(sent), 1)
        self.assertIn("*2 divisions on our ground today.*", sent[0])
        self.assertEqual(sent[0].count("Ayes 3, Noes 2"), 2)


class WiringTests(unittest.TestCase):
    def test_the_watch_runs_on_sitting_days_and_holds_no_store(self):
        import plistlib
        src = open(os.path.join(ROOT, ".github", "workflows", "division-watch.yml"), encoding="utf-8").read()
        # The sitting days are the Mac Mini's slots since 22 October 2026
        # (GitHub keeps no cron): Mon-Thu, and Fridays for Private Members' Bills.
        with open(os.path.join(ROOT, "ops", "launchd",
                               "net.citizengo.parlmonitor.division-watch.plist"), "rb") as fh:
            days = {s["Weekday"] for s in plistlib.load(fh)["StartCalendarInterval"]}
        self.assertEqual(days, {1, 2, 3, 4, 5})
        self.assertNotIn("cron:", src)
        # The work lives in jobs/division-watch.sh, shared with the Mac Mini.
        self.assertIn("jobs/division-watch.sh", src)
        job = open(os.path.join(ROOT, "jobs", "division-watch.sh"), encoding="utf-8").read()
        self.assertIn("tools/division_brief.py", job)
        for text in (src, job):
            self.assertNotIn("db_state.py", text)   # touches no store, so no pull/push to get wrong
        self.assertIn("# mini_run: no-store", job)  # and the Mini does not pull one either

    def test_a_failure_is_reported(self):
        """By the Mac Mini's runner (alert.yml went on 22 October 2026)."""
        self.assertTrue(os.path.exists(os.path.join(
            ROOT, "ops", "launchd", "net.citizengo.parlmonitor.division-watch.plist")))
        runner = open(os.path.join(ROOT, "tools", "mini_run.sh"), encoding="utf-8").read()
        self.assertIn("tools/alert_failure.py", runner)


class DeployTrackerTests(unittest.TestCase):
    """Sign-off to site on the day (Christopher, 2026-09-07). On the Mac Mini
    since 22 October 2026 (jobs/deploy-tracker.sh, tools/mini_run.sh
    deploy-tracker); the workflow runs the same script as a manual fallback."""

    def _src(self):
        return open(os.path.join(ROOT, ".github", "workflows", "deploy-tracker.yml"), encoding="utf-8").read()

    def _job(self):
        return open(os.path.join(ROOT, "jobs", "deploy-tracker.sh"), encoding="utf-8").read()

    def test_manual_only_reads_the_store_and_never_writes_it(self):
        src = self._src()
        self.assertIn("workflow_dispatch:", src)
        self.assertNotIn("schedule:", src)
        self.assertIn("db_state.py --pull", src)
        self.assertIn("bash jobs/deploy-tracker.sh", src)
        for text in (src, self._job()):
            self.assertNotIn("db_state.py --push", text)
            self.assertNotIn("parl-monitor.db.json", text)
        self.assertIn("group: parl-monitor-state", src)   # never pulls mid-publish
        self.assertNotIn("mini_run: no-store", self._job())  # the Mini pulls it first

    def test_the_header_says_the_mini_is_primary(self):
        head = self._src().split("\non:", 1)[0]
        self.assertIn("THE MAC MINI IS PRIMARY", head)
        self.assertIn("tools/mini_run.sh deploy-tracker", head)

    def test_the_suite_gates_the_deploy(self):
        """The suite runs AFTER the build and BEFORE the deploy (ff3fd38a,
        29 Sept 2026): it must test the page about to ship. Run first, it
        tested the committed page, and a stale page blocked its own rebuild."""
        src = self._job()
        gate = "python3 -m pytest -q -n auto -p no:cacheprovider"   # in parallel since 20 October 2026
        # The build is make_country_votes.py since the MP tracker went (23 October 2026: Chris, "Remove the partner vote trackers").
        self.assertLess(src.index("make_country_votes.py"), src.index(gate))
        self.assertLess(src.index(gate), src.index('deploy "$DEPLOY_DIR" --prod'))
        # The runner has neither by default: the workflow installs both.
        self.assertIn("pytest-xdist==", self._src())

    def test_the_code_tests_run_alongside_the_pull_and_gate_the_deploy(self):
        """27 November 2026 (Chris: "also run code tests during the pull"):
        the code-only test files start before the raw pull, the site and data
        files run after the build, and the deploy waits for both."""
        src = self._job()
        early = src.index('python3 -m pytest -q -n "${EARLY_TEST_WORKERS:-5}"')
        self.assertLess(early, src.index("tools/raw_state.py --pull"))
        self.assertIn("$CODE_TESTS", src[early:early + 200])
        self.assertLess(src.index("make_country_votes.py"), src.index('t wait "$EARLY_PID"'))
        self.assertLess(src.index('t wait "$EARLY_PID"'), src.index('deploy "$DEPLOY_DIR" --prod'))
        self.assertIn('[ "$rc" -eq 0 ] && rc=$code_rc', src)
        self.assertIn('EARLY_CODE_TESTS:-1', src)
        # An early stop takes the running code tests with it.
        restore = src[src.index("restore() {"):src.index("trap restore EXIT")]
        self.assertIn('kill "$EARLY_PID"', restore)

    def test_the_code_and_site_test_files_together_are_every_test_file(self):
        import glob
        import subprocess
        src = self._job()
        site_line = next(l for l in src.splitlines() if l.startswith("SITE_TESTS=$(grep -lE"))
        code_line = next(l for l in src.splitlines() if l.startswith("CODE_TESTS=$("))
        out = subprocess.run(["bash", "-c", site_line + "\n" + code_line +
                              '\necho "$SITE_TESTS" | wc -w; echo "$CODE_TESTS" | wc -w'],
                             cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
        self.assertEqual(int(out[0]) + int(out[1]), len(glob.glob(os.path.join(ROOT, "tests", "test_*.py"))))
        self.assertGreater(int(out[1]), 0)

    def test_skip_suite_is_a_hand_input_off_by_default(self):
        import yaml
        doc = yaml.safe_load(self._src())
        inputs = (doc.get("on", doc.get(True)) or {})["workflow_dispatch"]["inputs"]
        self.assertIs(inputs["skip_suite"]["default"], False)
        self.assertIn("SKIP_SUITE: ${{ inputs.skip_suite }}", self._src())
        self.assertIn('if [ "${SKIP_SUITE:-}" = "true" ]; then', self._job())

    def _sandbox(self):
        """A HOME with no ~/runner/env and a PATH where python3 always fails,
        so the job can never reach a real step (no pull, no deploy) whatever
        machine runs the suite."""
        home = tempfile.mkdtemp()
        stub = os.path.join(home, "bin")
        os.makedirs(stub)
        with open(os.path.join(stub, "python3"), "w", encoding="utf-8") as fh:
            fh.write("#!/bin/sh\nexit 1\n")
        os.chmod(os.path.join(stub, "python3"), 0o755)
        os.symlink("/usr/bin/dirname", os.path.join(stub, "dirname"))
        runner = os.path.join(home, "runner")
        return home, runner, {"PATH": stub + ":/bin", "HOME": home, "RUNNER_HOME": runner}

    def test_a_missing_deploy_token_fails_loudly(self):
        """The Monday publish may skip the deploy; this job exists to deploy.
        Run for real: no token anywhere, and it stops before building."""
        import subprocess
        _home, _runner, env = self._sandbox()
        out = subprocess.run(["bash", os.path.join(ROOT, "jobs", "deploy-tracker.sh")],
                             env=env, capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 1)
        self.assertIn("VERCEL_TOKEN is not set", out.stderr)
        self.assertIn("runner/env", out.stderr)
        self.assertNotIn("raw_state", out.stdout + out.stderr)

    def test_the_token_is_read_from_the_runner_env_and_never_printed(self):
        """~/runner/env holds plain assignments; the job reads the token from
        it (mini_run.sh does not export it). Here the token is found, so the
        job gets past that check and stops at the next missing tool (npx)."""
        import subprocess
        _home, runner, env = self._sandbox()
        os.makedirs(runner)
        with open(os.path.join(runner, "env"), "w", encoding="utf-8") as fh:
            fh.write("VERCEL_TOKEN=tok-not-a-real-one-123\n")
        out = subprocess.run(["bash", os.path.join(ROOT, "jobs", "deploy-tracker.sh")],
                             env=env, capture_output=True, text=True, timeout=60)
        self.assertNotEqual(out.returncode, 0)
        self.assertNotIn("VERCEL_TOKEN is not set", out.stderr)
        self.assertIn("npx is not on PATH", out.stderr)
        self.assertNotIn("tok-not-a-real-one-123", out.stdout + out.stderr)

    def test_it_is_in_the_runbook(self):
        runbook = open(os.path.join(ROOT, "docs", "runbook-2026-09-11.md"), encoding="utf-8").read()
        self.assertIn("mini_run.sh deploy-tracker", runbook)
        self.assertIn("gh workflow run division-watch.yml", runbook)


if __name__ == "__main__":
    unittest.main()
