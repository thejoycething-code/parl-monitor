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
        run.out_of_time.return_value = False
        br_chamber.camara_speeches(run)
        urls = [c[0][0] for c in client.get_text.call_args_list]
        self.assertIn(br_chamber._br("2012-12-31"), urls[0])
        self.assertFalse(any(br_chamber._br("2026-10-23") in u for u in urls))

    def test_brazil_speech_list_is_asked_a_month_at_a_time(self):
        # 13 November 2026: all of 2026 in one request failed twice on 23
        # October and no speech before 13 October was stored. A failed
        # window is a gap; the other windows are still asked.
        import br_chamber
        client = mock.Mock()
        client.get_text.side_effect = br_chamber.FetchError("u", "f", "s", 1, "timed out")
        run = mock.Mock(since="2026-01-01", today="2026-11-13", until="2026-12-31", client=client)
        run.out_of_time.return_value = False
        br_chamber.camara_speeches(run)
        urls = [c[0][0] for c in client.get_text.call_args_list]
        self.assertEqual(len(urls), 12)
        self.assertIn("dataIni=" + br_chamber._br("2026-01-01"), urls[-1])
        self.assertEqual(run.gap.call_count, 12)

    def test_brazil_speech_lists_stop_for_a_waiting_job(self):
        # 14 November 2026: a year's twelve lists are asked before the first
        # speech; a waiting scheduled job now stops them between lists.
        import br_chamber
        client = mock.Mock()
        client.get_text.return_value = "<x/>"
        run = mock.Mock(since="2015-01-01", today="2026-11-14", until="2015-12-31", client=client)
        run.out_of_time.side_effect = [False, False, True] + [True] * 50
        with mock.patch.object(br_chamber, "listed_speeches", return_value=[]), \
                mock.patch.object(br_chamber, "deputies", return_value={}):
            br_chamber.camara_speeches(run)
        self.assertEqual(client.get_text.call_count, 2)

    def test_slovak_speeches_read_the_corpora_never_the_nrsr_record(self):
        # 23 October 2026: Chris, 'Try everything here now'. The NR SR's own
        # record stays unasked (OWNER_SCOPES); SloPal is read from Hugging Face.
        # 27 October 2026 ("build the Zenodo readers"): SVKCorp from Zenodo
        # first, a term a period; www.nrsr.sk only for the term's roster in
        # its open data (tests/test_sk_svkcorp.py checks the URLs).
        plans = history_plans.all_plans()
        plan = plans[("sk", "speeches")]
        self.assertEqual(plan.status, "ready")
        self.assertEqual([h for h in plan.hosts if "nrsr" in h], ["www.nrsr.sk"])
        self.assertEqual([p.argv[0] for p in plan.periods],
                         ["tools/sk_svkcorp.py"] * 5 + ["tools/sk_slopal.py"])
        self.assertEqual(plans[("ar", "speeches")].blocked, (".hcdn.gob.ar",))

    def test_australia_debates_take_a_parliament(self):
        src = open(os.path.join(ROOT, "tools", "au_debates.py"), encoding="utf-8").read()
        self.assertIn("parliament=args.parliament", src)


if __name__ == "__main__":
    unittest.main()
