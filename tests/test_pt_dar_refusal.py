"""Portugal's Diario full text behind a browser check (8 December 2026).
No network."""

import os
import sqlite3
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import pt_chamber  # noqa: E402
from src import db, http  # noqa: E402


class DarRefusalTests(unittest.TestCase):
    def test_a_closed_host_ends_the_run_instead_of_reading_nothing_400_times(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        listed = [("/catalogo/r3/dar/01/13/01/{0:03d}/2015-11-09".format(n), "13", "01",
                   "{0:03d}".format(n), "2015-11-09") for n in range(1, 30)]
        asked = []

        def get_text(url, feed, slug, timeout=None):
            asked.append(slug)
            if len(asked) <= 3:
                raise http.FetchError(url, feed, slug, 1, "HTTP 403: the host answered a "
                                      "browser check")
            raise http.HostClosed(url, feed, slug, "debates.parlamento.pt", "closed")

        run = mock.Mock(conn=conn, since="2015-10-23", until="2019-10-24", today="2026-12-08",
                        dry_run=False)
        run.client.get_text.side_effect = get_text
        run.out_of_time.return_value = False
        with mock.patch.object(pt_chamber, "issues", return_value=listed), \
                mock.patch.object(pt_chamber, "leg_of", return_value="XIII"), \
                mock.patch.object(pt_chamber, "dar_issue") as parsed:
            pt_chamber.speeches(run)
        self.assertEqual(len(asked), 4)
        parsed.assert_not_called()
        self.assertEqual(run.gap.call_count, 4)


if __name__ == "__main__":
    unittest.main()
