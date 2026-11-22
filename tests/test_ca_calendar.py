import gzip
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import ca_calendar as cal, ca_store, db  # noqa: E402
from src.http import FetchError  # noqa: E402

FIXTURE = os.path.join(ROOT, "tests", "fixtures", "ca_calendar", "sitting-calendar-2026.html.gz")


def page():
    with gzip.open(FIXTURE, "rt", encoding="utf-8") as h:
        return h.read()


def load_tool():
    import importlib.util
    spec = importlib.util.spec_from_file_location("pull_ca_house_calendar", os.path.join(ROOT, "tools", "pull_ca_house_calendar.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Client:
    def __init__(self, pages):
        self.pages, self.asked = pages, []

    def get_text(self, url, feed, slug, **_kw):
        self.asked.append(url)
        got = self.pages.get(url)
        if got is None:
            raise FetchError(url, feed, slug, 1, "HTTP Error 403: Forbidden")
        return got


def store():
    return ca_store.ensure_schema(db.init_db(sqlite3.connect(":memory:")))


class Parse(unittest.TestCase):
    def test_the_2026_calendar(self):
        days = cal.parse(page(), 2026)
        self.assertEqual((len(days), days[0], days[-1]), (112, "2026-01-26", "2026-12-11"))
        self.assertIn("2026-11-02", days)
        self.assertNotIn("2026-11-11", days)                 # Remembrance Day week
        with self.assertRaises(cal.Unreadable):
            cal.parse(page(), 2027)                          # the page holds 2026 only

    def test_recesses_and_non_sitting_days(self):
        got = cal.periods(cal.parse(page(), 2026))
        self.assertIn(("recess", "2026-11-07", "2026-11-15"), got)
        self.assertIn(("recess", "2026-06-19", "2026-09-20"), got)
        self.assertIn(("non-sitting", "2026-01-30", "2026-01-30"), got)
        # Nothing before the first day or after the last.
        self.assertTrue(all("2026-01-26" < start and end < "2026-12-11" for _k, start, end in got))
        self.assertEqual(cal.periods(["2026-11-06", "2026-11-09"]), [])     # a weekend is no gap


class Run(unittest.TestCase):
    def test_reads_this_year_and_next(self):
        tool, conn = load_tool(), store()
        client = Client({cal.URL.format(2026): page(), cal.URL.format(2027): "<html>no calendar yet</html>"})
        gaps = tool.run(conn, client, "2026-10-29T18:00:00+00:00", log=lambda *_a: None)
        self.assertEqual(gaps, [])                           # next year not adopted yet is no gap
        self.assertEqual(client.asked, [cal.URL.format(2026), cal.URL.format(2027)])
        days, read = cal.load(conn)
        self.assertEqual((len(days), read[:10]), (112, "2026-10-29"))

    def test_a_refused_year_keeps_its_days(self):
        tool, conn = load_tool(), store()
        tool.run(conn, Client({cal.URL.format(2026): page(), cal.URL.format(2027): ""}), "2026-10-29T18:00:00+00:00",
                 log=lambda *_a: None)
        gaps = tool.run(conn, Client({}), "2026-11-05T18:00:00+00:00", log=lambda *_a: None)
        self.assertEqual(len(gaps), 2)
        self.assertEqual(len(cal.load(conn)[0]), 112)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM gaps WHERE feed = ?", (cal.FEED,)).fetchone()[0], 2)


if __name__ == "__main__":
    unittest.main()
