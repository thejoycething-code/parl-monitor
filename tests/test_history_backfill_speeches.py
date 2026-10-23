"""Speech collectors for the history backfill (23 October 2026: Chris,
"backfill everyone back to 2010"). No network."""

import os
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import history_plans  # noqa: E402


class SpeechPlanTests(unittest.TestCase):
    def test_brazil_speech_list_stops_at_until(self):
        import br_chamber
        client = mock.Mock()
        client.get_text.side_effect = br_chamber.FetchError("u", "f", "s", 1, "stop")
        run = mock.Mock(since="2012-01-01", today="2026-10-23", until="2012-12-31", client=client)
        br_chamber.speeches(run)
        url = client.get_text.call_args[0][0]
        self.assertIn(br_chamber._br("2012-12-31"), url)
        self.assertNotIn(br_chamber._br("2026-10-23"), url)

    def test_slovak_speeches_read_slopal_never_nrsr(self):
        # 23 October 2026: Chris, 'Try everything here now'. The NR SR's own
        # record stays unasked (OWNER_SCOPES); SloPal is read from Hugging Face.
        plans = history_plans.all_plans()
        plan = plans[("sk", "speeches")]
        self.assertEqual(plan.status, "ready")
        self.assertFalse(any("nrsr" in h for h in plan.hosts))
        self.assertEqual(plan.periods[0].argv[0], "tools/sk_slopal.py")
        self.assertEqual(plans[("ar", "speeches")].blocked, (".hcdn.gob.ar",))

    def test_australia_debates_take_a_parliament(self):
        src = open(os.path.join(ROOT, "tools", "au_debates.py"), encoding="utf-8").read()
        self.assertIn("parliament=args.parliament", src)


if __name__ == "__main__":
    unittest.main()
