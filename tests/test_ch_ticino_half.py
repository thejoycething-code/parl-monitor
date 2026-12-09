"""Ticino from GitHub (22 November 2026, Chris: "Yes, all three").

www4.ti.ch has not answered the Mini since at least 31 October and does
answer GitHub's runners (probe run 45042699593). While it does not answer
the Mini, jobs/ch-weekly.sh asks GitHub's half for Ticino and leaves it out
of its own cantonal and regional-agenda reads.
"""
import os
import re
import subprocess
import sys
import unittest

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JOB = open(os.path.join(ROOT, "jobs", "ch-weekly.sh"), encoding="utf-8").read()
WF = open(os.path.join(ROOT, ".github", "workflows", "ch-weekly.yml"), encoding="utf-8").read()


class JobTests(unittest.TestCase):
    def test_the_half_reads_ticino_only_and_exits_before_the_collectors(self):
        half = JOB.index('if [ "${CH_TI_GITHUB:-}" = "true" ]; then')
        self.assertLess(half, JOB.index("tools/ch_rollcalls.py --budget-seconds"))
        block = JOB[half:JOB.index("\nfi\n", half)]
        self.assertIn("tools/ch_cantons.py --canton ti", block)
        self.assertIn("tools/regional_agenda.py ch --regions ti", block)
        self.assertIn("exit 0", block)

    def test_the_mini_asks_only_when_ticino_is_silent_and_then_leaves_it_out(self):
        self.assertIn('https://www4.ti.ch/robots.txt', JOB)
        self.assertIn('HALF_ARGS+=(-f ti_github=true)', JOB)
        self.assertIn('github_half ch-weekly.yml "${HALF_ARGS[@]}"', JOB)
        self.assertIn('CH_CANTONS_ARGS=(--exclude ti)', JOB)
        self.assertIn('export REGIONAL_AGENDA_EXCLUDE=ti', JOB)
        self.assertIn('tools/ch_cantons.py "${CH_CANTONS_ARGS[@]}"', JOB)
        # Before anything that writes the store.
        self.assertLess(JOB.index("github_half ch-weekly.yml"),
                        JOB.index("tools/ch_rollcalls.py --budget-seconds"))


class CourtsHalfTests(unittest.TestCase):
    """5 December 2026: search.bger.ch answers the Mini 403."""

    def test_the_mini_asks_github_for_the_court_and_skips_its_own_read(self):
        self.assertIn("search.bger.ch/ext/eurospider", JOB)
        self.assertIn('HALF_ARGS+=(-f courts_github=true)', JOB)
        self.assertIn('if [ -n "$CH_COURTS_HERE" ]; then', JOB)
        half = JOB.index('if [ "${CH_COURTS_GITHUB:-}" = "true" ]; then')
        self.assertLess(half, JOB.index("tools/ch_rollcalls.py --budget-seconds"))
        self.assertIn("tools/country_courts.py ch", JOB[half:JOB.index("\n  fi\n", half)])

    def test_an_imperva_challenge_counts_as_a_refusal(self):
        """9 December 2026: curl got 200 with the challenge page, so the Mini
        read the court itself and was refused 403."""
        self.assertIn('grep -q "_Incapsula_Resource"', JOB)
        self.assertIn('[[ "$bger_code" == *challenge ]]', JOB)

    def test_the_workflow_takes_the_input(self):
        wf = yaml.safe_load(WF)
        self.assertIn("courts_github", wf[True]["workflow_dispatch"]["inputs"])
        self.assertIn("CH_COURTS_GITHUB: ${{ inputs.courts_github }}", WF)


class WorkflowTests(unittest.TestCase):
    def test_inputs_and_the_half_stage(self):
        wf = yaml.safe_load(WF)
        inputs = wf[True]["workflow_dispatch"]["inputs"]
        self.assertIn("stage_only", inputs)
        self.assertIn("ti_github", inputs)
        self.assertIn("CH_TI_GITHUB: ${{ inputs.ti_github }}", WF)
        self.assertIn("collect_stage.py stage --job ch-weekly", WF)
        self.assertIn("name: half-stage", WF)
        self.assertIn("from-mini: ${{ (inputs.ti_github == true || inputs.courts_github == true)", WF)

    def test_a_staging_run_publishes_and_commits_nothing(self):
        for step in ("Publish the raw archive", "Publish the store", "Commit state"):
            m = re.search(r"- name: " + step + r"\n(?:\s+#.*\n)*\s+if: (.*)\n", WF)
            self.assertIn("inputs.stage_only != true", m.group(1), step)


class ExcludeTests(unittest.TestCase):
    def test_ch_cantons_takes_exclude(self):
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        src = open(os.path.join(ROOT, "tools", "ch_cantons.py"), encoding="utf-8").read()
        self.assertIn('ap.add_argument("--exclude"', src)
        self.assertIn("if c not in args.exclude", src)

    def test_the_step_passes_the_exclusion_on(self):
        step = open(os.path.join(ROOT, "tools", "regional_agenda_step.sh"), encoding="utf-8").read()
        self.assertIn("${REGIONAL_AGENDA_EXCLUDE:+--exclude $REGIONAL_AGENDA_EXCLUDE}", step)
        p = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "regional_agenda.py"),
                            "--help"], capture_output=True, text=True)
        self.assertIn("--exclude", p.stdout)


class ValenciaTests(unittest.TestCase):
    def test_valencia_is_no_route_with_a_dated_note(self):
        sys.path.insert(0, ROOT)
        from src.regional_agendas import es
        vc = es.REGIONS["vc"]
        self.assertIsNone(vc.reader)
        self.assertEqual(vc.status, "no-route")
        self.assertIn("22 November", vc.note)
        self.assertTrue(callable(es.read_vc))         # kept for when it answers again


if __name__ == "__main__":
    unittest.main()
