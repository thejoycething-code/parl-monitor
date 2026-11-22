"""The US Elections page (29 October 2026): tools/us_elections.py (the House
Clerk's vacancies, congress-legislators' seats, config/us_elections.yaml)
and src/us_elections_page.py, on the Clerk's page and congress-legislators'
file as read from the Mac Mini on 29 October 2026
(tests/fixtures/us_elections/; the legislators file keeps each member's id,
name and current term only). No network."""

import datetime
import gzip
import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import country_elections_page as cep, country_site, db, us_store  # noqa: E402
from src import us_elections_page as uep  # noqa: E402
from src.http import FetchError  # noqa: E402
import us_elections as ue  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "us_elections")
TODAY = datetime.date(2026, 10, 29)


def fixture(name):
    with gzip.open(os.path.join(FIX, name + ".gz"), "rt", encoding="utf-8") as fh:
        return fh.read()


class Client:
    def __init__(self, refuse=()):
        self.refuse = set(refuse)

    def get_text(self, url, feed, slug, **_kw):
        if url in self.refuse:
            raise FetchError(url, feed, slug, 1, "HTTP Error 403: Forbidden")
        return fixture({ue.VACANCIES_URL: "vacancies.html", ue.LEGISLATORS_URL: "legislators-current.json"}[url])


def filled(today=TODAY, refuse=()):
    conn = us_store.ensure_schema(db.init_db(sqlite3.connect(":memory:")))
    # The members the vacancies name, as the store's roll has them.
    for bio, party in (("C001127", "D"), ("S001157", "D"), ("B001328", "D"), ("G000596", "R"), ("F000485", "R"),
                       ("S001207", "D"), ("M001246", "D"), ("G000590", "R"), ("V000139", "R"), ("L000578", "R")):
        conn.execute("INSERT INTO us_members (bioguide, party) VALUES (?, ?)", (bio, party))
    run = ue.Run(conn, Client(refuse), today, log=lambda *a, **k: None)
    cfg = ue.load_config()
    run.config(cfg)
    run.vacancies()
    run.seats(cfg)
    conn.commit()
    return conn, run


class Parse(unittest.TestCase):
    def test_vacancies(self):
        congress, rows = ue.parse_vacancies(fixture("vacancies.html"))
        self.assertEqual(congress, 119)
        self.assertEqual(len(rows), 13)
        fl20 = next(r for r in rows if (r["state"], r["district"]) == ("FL", "20"))
        self.assertEqual((fl20["reason"], fl20["vacancy_date"], fl20["predecessor"], fl20["predecessor_id"], fl20["status"],
                          fl20["poll_note"]), ("Resigned", "2026-04-21", "Sheila Cherfilus-McCormick", "C001127", "vacant", "Date TBD"))
        ga13 = next(r for r in rows if (r["state"], r["district"]) == ("GA", "13"))
        self.assertEqual((ga13["reason"], ga13["vacancy_date"], ga13["successor"], ga13["successor_id"], ga13["poll_date"],
                          ga13["sworn_date"], ga13["status"], ga13["session"]),
                         ("Passed Away", "2026-04-22", "Everton Blair Jr.", "B001328", "2026-08-25", "2026-09-01", "filled", 2))
        fl1 = next(r for r in rows if (r["state"], r["district"]) == ("FL", "1"))
        self.assertEqual((fl1["predecessor"], fl1["session"], fl1["successor"]), ("Matt Gaetz", 1, "Jimmy Patronis"))
        self.assertEqual(sum(r["status"] == "vacant" for r in rows), 2)

    def test_challenge_is_unreadable(self):
        with self.assertRaises(ue.Unreadable):
            ue.parse_vacancies("<title>Just a moment...</title>")

    def test_seats_and_who_is_up(self):
        import json
        members = ue.seats(json.loads(fixture("legislators-current.json")))
        sen = [m for m in members if m["chamber"] == "senate"]
        self.assertEqual(len(sen), 100)
        cfg = ue.load_config()
        up = [m for m in sen if ue.up_in(m, cfg) == 2026]
        self.assertEqual(len(up), 35)                       # class 2 and the Ohio and Florida specials
        self.assertEqual({m["state"] for m in up if m["special"]}, {"OH", "FL"})


class Store(unittest.TestCase):
    def test_counts_and_the_general(self):
        conn, run = filled()
        self.assertEqual(run.gaps, [])
        kinds = dict(conn.execute("SELECT kind, COUNT(*) FROM us_elections GROUP BY kind").fetchall())
        self.assertEqual(kinds["general"], 3)
        self.assertEqual(kinds["house-vacancy"], 13)
        self.assertEqual(kinds["senate-seat"], 100)
        g = conn.execute("SELECT congress, senate_class, convenes FROM us_elections WHERE election_key = 'general-2026-11-03'").fetchone()
        self.assertEqual(g, (120, 2, "2027-01-03"))

    def test_a_refusal_is_a_gap_and_keeps_rows(self):
        conn, _run = filled()
        run = ue.Run(conn, Client({ue.VACANCIES_URL, ue.LEGISLATORS_URL}), TODAY, log=lambda *a, **k: None)
        run.vacancies()
        run.seats(ue.load_config())
        self.assertEqual(len(run.gaps), 2)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM us_elections WHERE kind = 'house-vacancy'").fetchone()[0], 13)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM us_elections WHERE kind = 'senate-seat'").fetchone()[0], 100)


class Page(unittest.TestCase):
    def page(self, today=TODAY):
        conn, _run = filled(today)
        site = tempfile.mkdtemp()
        paths = cep.write(site, "us", "United States", conn, today)
        self.assertEqual(len(paths), 1)
        with open(paths[0], encoding="utf-8") as fh:
            return fh.read(), site

    def test_before_polling_day(self):
        html, _site = self.page()
        up = html.split('id="coming-up"')[1].split('id="senate"')[0]
        self.assertIn("The 120th Congress: all 435 House seats and 35 Senate seats", up)
        self.assertIn('data-cd="2026-11-03"', up)
        self.assertIn("The new Congress meets on 3 Jan 2027", up)
        self.assertIn("Florida&#x27;s 20th district", up)
        self.assertIn("Date TBD", up)
        self.assertIn("Last held by: <span class=\"el-chip\"><i style=\"background:#1A5FB4\"></i>Democrat</span>", up)
        senate = html.split('id="senate"')[1].split('id="results"')[0]
        self.assertIn("35 seats", senate)
        self.assertIn("special election for the rest of the term", senate)
        res = html.split('id="results"')[1].split('id="glance"')[0]
        self.assertIn("Everton Blair Jr.", res)
        self.assertIn("sworn in 1 Sep 2026", res)
        self.assertIn('<span class="el-tag hold">hold</span>', res)
        self.assertNotIn("General election held", html)
        glance = html.split('id="glance"')[1]
        self.assertIn("Senate class 2", glance)
        self.assertIn("vacant", glance)

    def test_after_polling_day_no_winner_is_named(self):
        html, _site = self.page(datetime.date(2026, 11, 5))
        res = html.split('id="results"')[1].split('id="glance"')[0]
        self.assertIn("General election held", res)
        self.assertIn("Results are not yet certified", res)
        self.assertIn("reports no winner", res)
        up = html.split('id="coming-up"')[1]
        # The next general is 2028's now, the class 3 one.
        self.assertIn('data-cd="2028-11-07"', up)
        self.assertNotIn('data-cd="2026-11-03"', up)

    def test_after_the_new_congress_meets_the_held_card_goes(self):
        html, _site = self.page(datetime.date(2027, 1, 4))
        self.assertNotIn("General election held", html)

    def test_sidebar(self):
        _html, site = self.page()
        old = country_site.SITE_DIR
        try:
            country_site.use_site(site)
            ed = country_site.edition("us")
        finally:
            country_site.use_site(old)
        self.assertEqual(country_site.country_active(ed, "elections.html"), "/us/elections.html")

    def test_no_rows_no_page(self):
        conn = us_store.ensure_schema(db.init_db(sqlite3.connect(":memory:")))
        self.assertEqual(cep.write(tempfile.mkdtemp(), "us", "United States", conn, TODAY), [])

    def test_seat_names(self):
        self.assertEqual(uep.seat_name("TX", "23"), "Texas's 23rd district")
        self.assertEqual(uep.seat_name("AK", "AL"), "Alaska, at large")
        self.assertEqual(uep.seat_name("NY", "11"), "New York's 11th district")


if __name__ == "__main__":
    unittest.main()
