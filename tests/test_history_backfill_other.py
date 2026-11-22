"""Part (d) of the history backfill (23 October 2026: Chris, "backfill
everyone back to 2010"): bills, committees, secondary legislation,
petitions and registers."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import history_backfill as hb, history_plans  # noqa: E402


class OtherPlanTests(unittest.TestCase):
    plans = history_plans.all_plans()

    def test_every_part_d_kind_has_plans(self):
        kinds = {k for _, k in self.plans}
        part_d = {"bills", "committees", "secondary", "petitions", "registers"}
        self.assertTrue(part_d <= kinds, part_d - kinds)
        self.assertTrue(set(hb.KINDS) - {"speeches"} <= kinds)

    def test_registers_are_never_backfilled(self):
        regs = [p for (cc, k), p in self.plans.items() if k == "registers"]
        self.assertTrue(regs)
        self.assertTrue(all(p.status == "na" for p in regs))

    def test_the_bundestag_closes_at_its_first_refusal_everywhere(self):
        for (cc, kind), p in self.plans.items():
            if any(h.endswith("bundestag.de") for h in p.hosts):
                self.assertEqual(p.refusals_to_close, 1, (cc, kind))
                self.assertGreaterEqual(p.interval(), 5.0, (cc, kind))

    def test_country_secondary_leg_runs_only_as_an_offline_mirror_back_to_2010(self):
        # 23 October 2026: once its run table is left alone under the backfill
        # (#407), the adapters that mirror a table a history plan fills run
        # once with a window back to 2010.
        ran = [p for p in self.plans.values() for period in p.periods
               if period.argv[0] == "tools/country_secondary_leg.py"]
        self.assertEqual(sorted(p.cc for p in ran), ["de", "es", "ie", "pt"])
        for p in ran:
            argv = p.periods[0].argv
            self.assertEqual(argv[1], p.cc)
            self.assertGreaterEqual(int(argv[argv.index("--window-days") + 1]), 6000)


if __name__ == "__main__":
    unittest.main()
