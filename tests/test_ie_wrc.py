"""Ireland's employment and equality decisions (tools/ie_wrc.py, 23 December
2026), on real pages trimmed into tests/fixtures/ie_wrc/ (no network)."""

import importlib.util
import json
import os
import sys
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "ie_wrc")


def tool():
    spec = importlib.util.spec_from_file_location("ie_wrc", os.path.join(ROOT, "tools", "ie_wrc.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def text(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as fh:
        return fh.read()


class Parsers(unittest.TestCase):
    def test_list(self):
        t = tool()
        rows = t.parse_list(text("list_religion.html"))
        self.assertEqual(len(rows), 10)
        first = rows[0]
        self.assertEqual(first["ref"], "ADJ-00066052")
        self.assertEqual(first["date"], "2026-11-12")
        self.assertEqual(first["url"], "https://www.workplacerelations.ie/en/cases/2026/november/adj-00066052/")
        self.assertIn("St Flannan's College", first["parties"])
        self.assertEqual([r["date"] for r in rows], sorted((r["date"] for r in rows), reverse=True))

    def test_case_text(self):
        body = tool().parse_case(text("adj-00066052.html"))
        self.assertIn("Equal Status Act", body)
        self.assertNotIn("<", body)

    def test_bodies(self):
        t = tool()
        self.assertEqual(t.body_of("ADJ-00066052"), "Workplace Relations Commission")
        self.assertEqual(t.body_of("IR - SC - 00005784"), "Workplace Relations Commission")
        self.assertEqual(t.body_of("EDA2651"), "Labour Court")
        self.assertEqual(t.body_of("LCR22990"), "Labour Court")
        self.assertEqual(t.body_of("DEC-E2019-012"), "Equality Tribunal")
        self.assertEqual(t.key_of("IR - SC - 00005784"), "ie:wrc:IR-SC-00005784")

    def test_list_url(self):
        t = tool()
        self.assertEqual(t.list_url("gender identity"),
                         "https://www.workplacerelations.ie/en/search/?decisions=1&SearchButton=&"
                         "Search.Query=%22gender+identity%22")
        self.assertTrue(t.list_url("religion").endswith("Search.Query=religion"))
        self.assertTrue(t.list_url("x", 3).endswith("&pageNumber=3"))


class Lanes(unittest.TestCase):
    def test_walk_stops_at_since_and_skips_held(self):
        t = tool()

        class Client:
            asked = []

            def get_text(self, url, *a, **kw):
                self.asked.append(url)
                return text("list_religion.html")

        client = Client()
        read = []
        have = {"ie:wrc:ADJ-00066052"}
        gaps = []
        listed, got = t.pull_lane(client, "religion", "2026-10-01", "2026-12-31", have,
                                  lambda r: read.append(r["ref"]) or True, gaps,
                                  time.monotonic() + 60)
        self.assertEqual(len(client.asked), 1)                    # the page is older than since: stop
        self.assertNotIn("ADJ-00066052", read)                   # already held
        self.assertTrue(read)
        self.assertEqual(got, len(read))
        self.assertEqual(gaps, [])

    def test_store_gates_and_keeps_tribunal_rows(self):
        t = tool()
        from src import filter as filt
        conn = db.init_db(db.connect(":memory:"))
        tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
        wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
        row = t.parse_list(text("list_religion.html"))[0]
        t.store(conn, row, t.parse_case(text("adj-00066052.html")), tax, wl, "2026-12-23")
        r = conn.execute("SELECT ruling_key, kind, court, date, source, areas FROM ie_rulings").fetchone()
        self.assertEqual(r[:5], ("ie:wrc:ADJ-00066052", "tribunal", "Workplace Relations Commission",
                                 "2026-11-12", t.SOURCE))
        self.assertIsInstance(json.loads(r[5]), list)

    def test_regate_takes_off_drop_only_rows(self):
        t = tool()
        conn = db.init_db(db.connect(":memory:"))
        for key, terms in (("ie:wrc:A", ["14-day rule"]), ("ie:wrc:B", ["organ donor*", "organ transplant*"]),
                           ("ie:wrc:C", ["Christian belief", "14-day rule"])):
            conn.execute("INSERT INTO ie_rulings (ruling_key, court, kind, areas, matched_terms, tier) "
                         "VALUES (?, 'Workplace Relations Commission', 'tribunal', '[3]', ?, 2)",
                         (key, json.dumps(terms)))
        self.assertEqual(t.regate(conn), 2)
        got = dict(conn.execute("SELECT ruling_key, areas FROM ie_rulings").fetchall())
        self.assertEqual(got, {"ie:wrc:A": "[]", "ie:wrc:B": "[]", "ie:wrc:C": "[3]"})


class IrishCourtsNarrowing(unittest.TestCase):
    def test_weak_terms_lend_nothing(self):
        from src import courts
        tax = courts.load_taxonomy("ie")
        # Abuse-image extradition: nothing left.
        self.assertEqual(courts.narrow("ie", tax, [7], ["pornograph*"], 2), ([], [], None))
        # A minor's termination: abortion stays, mental capacity goes.
        areas, terms, _tier = courts.narrow("ie", tax, [1, 2], ["abortion", "termination of pregnancy",
                                                                 "mental capacity"], 1)
        self.assertEqual((areas, terms), ([1], ["abortion", "termination of pregnancy"]))
        # Another country is untouched.
        self.assertEqual(courts.narrow("fr", tax, [7], ["pornograph*"], 2), ([7], ["pornograph*"], 2))

    def test_reclassify_keeps_tribunal_rows(self):
        from src import courts
        conn = db.init_db(db.connect(":memory:"))
        conn.execute("INSERT INTO ie_rulings (ruling_key, court, kind, title, areas, matched_terms, tier) "
                     "VALUES ('ie:wrc:X', 'Workplace Relations Commission', 'tribunal', 'A v B', '[8]', "
                     "'[\"Christian belief\"]', 2)")
        courts.reclassify(conn, "ie", courts.load_taxonomy("ie"))
        self.assertEqual(conn.execute("SELECT areas FROM ie_rulings").fetchone()[0], "[8]")


if __name__ == "__main__":
    unittest.main()
