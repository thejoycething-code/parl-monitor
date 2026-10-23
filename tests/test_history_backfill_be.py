"""Belgium's speeches and questions from earlier legislatures (23 October
2026: Chris, "backfill everyone back to 2010"). No network."""

import os
import sqlite3
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import be_chamber  # noqa: E402


class BelgiumTests(unittest.TestCase):
    def test_questions_search_the_legislature_up_to_until(self):
        client = mock.Mock()
        client.get_bytes.return_value = b""
        run = mock.Mock(term="53", since="2014-04-01", until="2014-05-25", today="2026-10-23",
                        client=client)
        be_chamber.questions(run)
        urls = [c[0][0] for c in client.get_bytes.call_args_list]
        self.assertTrue(urls)
        self.assertTrue(all("53" in u for u in urls))
        self.assertIn("DEPOTDAT%3C%3D20140525", urls[0].replace("<=", "%3C%3D"))
        self.assertTrue(client.get_bytes.call_args_list[0][0][2].startswith("qrva-fr-53-"))

    def test_speeches_list_the_legislature(self):
        client = mock.Mock()
        client.get_bytes.side_effect = [b'<a href="/doc/PCRI/html/53/ip001x.html">1</a>',
                                        be_chamber.FetchError("u", "f", "s", 1, "stop")]
        run = mock.Mock(term="53", since="2010-07-05", until="2014-05-25", today="2026-10-23",
                        client=client, conn=sqlite3.connect(":memory:"), dry_run=True)
        with mock.patch.object(be_chamber.cs, "read_state", return_value=(None, None)):
            run.out_of_time.return_value = False
            be_chamber.speeches(run)
        self.assertTrue(client.get_bytes.call_args_list[0][0][0].endswith("&legislat=53"))
        self.assertIn("/53/ip001x.html", client.get_bytes.call_args_list[1][0][0])


if __name__ == "__main__":
    unittest.main()
