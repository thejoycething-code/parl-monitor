"""Bolivia question dates typed with impossible years (8 December 2026)."""
import os
import sqlite3
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools import bo_questions as bq  # noqa: E402


class DateTests(unittest.TestCase):
    def test_a_real_date_is_kept(self):
        self.assertEqual(bq.iso("2025-11-04", "2026-12-08"), "2025-11-04")
        self.assertEqual(bq.iso("20251104", "2026-12-08"), "2025-11-04")

    def test_typed_years_are_no_date(self):
        for raw in ("0202-11-04", "5202-02-15", "1900-01-14", "2105-05-01"):
            self.assertIsNone(bq.iso(raw, "2026-12-08"), raw)

    def test_a_diputados_typo_falls_back_to_the_post_date(self):
        got = bq.parse_diputados([{"id": 1, "date": "2026-03-02T10:00:00",
                                   "acf": {"fecha_de_ingreso": "0202-11-04"}}], {})
        self.assertEqual(got[0]["date"], "2026-03-02")

    def test_stored_bad_dates_are_cleared(self):
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE bo_questions (question_key TEXT, date TEXT)")
        conn.executemany("INSERT INTO bo_questions VALUES (?,?)",
                         [("a", "0202-11-04"), ("b", "2025-11-04"), ("c", "5202-02-15")])
        self.assertEqual(bq.clear_bad_dates(conn, "2026-12-08"), 2)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM bo_questions WHERE date IS NULL")
                         .fetchone()[0], 2)


class SenadoPagingTests(unittest.TestCase):
    def test_the_weekly_reads_every_senado_page(self):
        # 15 December 2026: the Senado's API is not in date order, so the
        # weekly's newest-pages read missed October's questions on page 25.
        from unittest import mock
        asked = []

        class Client:
            def get_json(self, url, feed, slug):
                asked.append(slug)
                if slug.startswith("sen"):
                    return {"data": {"data": [{}] * bq.PER_PAGE, "last_page": 5}}
                return []

        with mock.patch.object(bq, "members", return_value=({}, {})), \
                mock.patch.object(bq, "parse_senado", return_value=[]), \
                mock.patch.object(bq, "parse_diputados", return_value=[]):
            bq.pull(sqlite3.connect(":memory:"), Client(), "2026-12-15", None)
        self.assertEqual([s for s in asked if s.startswith("sen")],
                         ["sen-p{0}".format(n) for n in range(1, 6)])


if __name__ == "__main__":
    unittest.main()
