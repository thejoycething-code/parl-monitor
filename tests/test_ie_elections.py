"""Ireland's Elections page (29 October 2026): tools/ie_elections.py and
src/ie_elections_page.py, on the Oireachtas members API and the Electoral
Commission's pages as read from the Mac Mini on 29 October 2026
(tests/fixtures/ie_elections/). No network."""

import datetime
import gzip
import json
import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import country_elections_page, db  # noqa: E402
from src.http import FetchError  # noqa: E402
import ie_elections as ie  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "ie_elections")
STAMP = "2026-10-29T11:00:00+00:00"
TODAY = datetime.date(2026, 10, 29)
CFG = ie.load_config()


def fixture(name):
    with gzip.open(os.path.join(FIX, name + ".gz"), "rt", encoding="utf-8") as fh:
        return fh.read()


TEXT = {CFG["general"]["check"]: "ec-general.html", CFG["by_elections"]["check"]: "ec-bye.html"}


class Client:
    def __init__(self, refuse=(), swap=None):
        self.refuse, self.swap = set(refuse), dict(swap or {})

    def _check(self, url, feed, slug):
        if url in self.refuse:
            raise FetchError(url, feed, slug, 1, "HTTP Error 403: Forbidden")

    def get_text(self, url, feed, slug, **_kw):
        self._check(url, feed, slug)
        return self.swap.get(url) or fixture(TEXT[url])

    def get_json(self, url, feed, slug, **_kw):
        self._check(url, feed, slug)
        return self.swap.get(url) or json.loads(fixture("members-dail-34.json"))


def quiet(*_a, **_k):
    pass


def store():
    return db.init_db(sqlite3.connect(":memory:"))


class ParseTests(unittest.TestCase):
    def test_vacancies_and_winners(self):
        vac, win = ie.parse_members(json.loads(fixture("members-dail-34.json")))
        self.assertEqual(sorted((v["name"], v["constituency"], v["date"]) for v in vac),
                         [("Catherine Connolly", "Galway West", "2025-10-25"),
                          ("Paschal Donohoe", "Dublin Central", "2025-11-21")])
        self.assertEqual(sorted((w["name"], w["party"], w["date"]) for w in win),
                         [("Daniel Ennis", "Social Democrats", "2026-05-25"), ("Seán Kyne", "Fine Gael", "2026-05-25")])

    def test_the_commissions_sentences(self):
        text = ie.plain(fixture("ec-general.html"))
        self.assertEqual(ie.date_after(text, CFG["general"]["check_phrase"])[0], "2024-11-29")
        day, sentence = ie.date_after(ie.plain(fixture("ec-bye.html")), CFG["by_elections"]["check_phrase"])
        self.assertEqual(day, "2026-05-22")
        self.assertIn("Galway West", sentence)
        self.assertEqual(ie.date_after("nothing here", "The most recent"), (None, None))

    def test_six_months(self):
        self.assertEqual(ie.add_months("2025-10-25", 6), "2026-04-25")
        self.assertEqual(ie.add_months("2025-08-31", 6), "2026-02-28")

    def test_a_vacancy_nobody_filled_is_vacant(self):
        rows = ie.by_elections([{"code": "a", "name": "A", "constituency": "Kerry", "party": "Fianna Fáil",
                                 "date": "2026-09-01"}], [])
        self.assertEqual((rows[0]["status"], rows[0]["call_by"]), ("vacant", "2027-03-01"))


class RunTests(unittest.TestCase):
    def test_a_full_read(self):
        conn = store()
        self.assertEqual(ie.run(conn, Client(), STAMP, log=quiet), [])
        ge = conn.execute("SELECT poll_date, latest_dissolution, last_date, verified FROM ie_elections "
                          "WHERE kind = 'dail-ge'").fetchone()
        self.assertEqual(ge[:3], ("2030-01-16", "2029-12-17", "2024-11-29"))
        self.assertIn("gives 2024-11-29", ge[3])
        rows = conn.execute("SELECT constituency, status, poll_date, winner, winner_party, vacated_party FROM ie_elections "
                            "WHERE kind = 'dail-by' ORDER BY constituency").fetchall()
        self.assertEqual(rows, [("Dublin Central", "held", "2026-05-22", "Daniel Ennis", "Social Democrats", "Fine Gael"),
                                ("Galway West", "held", "2026-05-22", "Seán Kyne", "Fine Gael", "Independent")])

    def test_a_refused_commission_page_keeps_the_rows_and_no_polling_day_is_guessed(self):
        conn = store()
        gaps = ie.run(conn, Client(refuse=[CFG["by_elections"]["check"]]), STAMP, log=quiet)
        self.assertTrue(any("bye-election" in g for g in gaps))
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM ie_elections WHERE kind = 'dail-by' AND poll_date IS NULL")
                         .fetchone()[0], 2)

    def test_a_refused_members_list_is_a_gap(self):
        conn = store()
        ie.run(conn, Client(), STAMP, log=quiet)
        gaps = ie.run(conn, Client(refuse=[ie.MEMBERS_URL.format(34)]), "2026-11-05T11:00:00+00:00", log=quiet)
        self.assertTrue(any("members list unreadable" in g for g in gaps))
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM ie_elections WHERE kind = 'dail-by'").fetchone()[0], 2)

    def test_a_changed_general_election_date_is_check_by_hand(self):
        conn = store()
        page = fixture("ec-general.html").replace("Friday 29 November 2024", "Friday 7 March 2030")
        gaps = ie.run(conn, Client(swap={CFG["general"]["check"]: page}), STAMP, log=quiet)
        self.assertTrue(any("last general election" in g for g in gaps))
        self.assertIn("check by hand", conn.execute("SELECT verified FROM ie_elections WHERE kind = 'dail-ge'").fetchone()[0])


class PageTests(unittest.TestCase):
    def test_the_page(self):
        conn = store()
        ie.run(conn, Client(), STAMP, log=quiet)
        site = tempfile.mkdtemp()
        paths = country_elections_page.write(site, "ie", "Ireland", conn, TODAY)
        self.assertEqual(paths, [os.path.join(site, "ie", "elections.html")])
        with open(paths[0], encoding="utf-8") as fh:
            page = fh.read()
        for text in ("Dáil general election", "at the latest", "16 Jan 2030", "17 Dec 2029", "Electoral Act 1992, s. 33",
                     "Daniel Ennis", "Seán Kyne", "gain", "22 May 2026", "Art. 16.3.2"):
            self.assertIn(text, page)

    def test_a_vacant_seat_is_coming_up(self):
        conn = store()
        ie.run(conn, Client(), STAMP, log=quiet)
        conn.execute("UPDATE ie_elections SET status = 'vacant', winner = NULL WHERE constituency = 'Galway West'")
        from src import ie_elections_page
        cards = ie_elections_page.coming_up(conn, TODAY)
        by = [c for c in cards if c["slug"] == "by"]
        self.assertEqual(len(by), 1)
        self.assertEqual(by[0]["defending"], "Independent")

    def test_no_page_without_rows_and_canada_untouched(self):
        site = tempfile.mkdtemp()
        self.assertEqual(country_elections_page.write(site, "ie", "Ireland", store(), TODAY), [])
        self.assertEqual(country_elections_page.write(site, "de", "Germany", store(), TODAY), [])


if __name__ == "__main__":
    unittest.main()
