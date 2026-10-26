"""The Elections page (src/elections_page.py) and its collector's parsers
(tools/pull_elections.py), 26 October 2026: canned fixtures, an in-memory store."""

import datetime
import importlib.util
import json
import os
import sqlite3
import tempfile
import unittest

from src import db, elections_page

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = datetime.date(2026, 10, 26)


def _tool():
    spec = importlib.util.spec_from_file_location("pull_elections", os.path.join(ROOT, "tools", "pull_elections.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


EE = [
    {"election_id": "local.2026-11-26", "identifier_type": "election", "poll_open_date": "2026-11-26",
     "election_type": {"election_type": "local"}, "organisation": None, "division": None},
    {"election_id": "local.reading.caversham-heights.by.2026-11-26", "identifier_type": "ballot", "poll_open_date": "2026-11-26",
     "election_title": "Reading local election Caversham Heights by-election", "election_type": {"election_type": "local"},
     "organisation": {"common_name": "Reading", "slug": "reading", "organisation_subtype": "UA"},
     "division": {"name": "Caversham Heights", "official_identifier": "gss:E05013867", "seats_total": 3},
     "seats_contested": 1, "cancelled": False, "by_election_reason": ""},
    {"election_id": "parl.runcorn-and-helsby.by.2026-12-10", "identifier_type": "ballot", "poll_open_date": "2026-12-10",
     "election_title": "Runcorn and Helsby by-election", "election_type": {"election_type": "parl"},
     "organisation": {"common_name": "House of Commons", "slug": "parl"},
     "division": {"name": "Runcorn and Helsby", "official_identifier": "gss:E14001455"}, "seats_contested": 1},
    {"election_id": "local.reading.abbey.2027-05-06", "identifier_type": "ballot", "poll_open_date": "2027-05-06",
     "election_title": "Reading local election Abbey", "election_type": {"election_type": "local"},
     "organisation": {"common_name": "Reading", "slug": "reading"}, "division": {"name": "Abbey"}, "seats_contested": 1},
    {"election_id": "local.reading.battle.2027-05-06", "identifier_type": "ballot", "poll_open_date": "2027-05-06",
     "election_title": "Reading local election Battle", "election_type": {"election_type": "local"},
     "organisation": {"common_name": "Reading", "slug": "reading"}, "division": {"name": "Battle"}, "seats_contested": 2},
]

UPCOMING_HTML = """<html><table><thead><tr><th>Date</th><th>Council</th><th>Ward</th><th>Control</th><th>Defending</th></tr></thead>
<tbody><tr><td class="x">26 Nov 26</td><td><a href="council.php?c=1">Reading</a></td><td>Caversham Heights</td><td class="labour-main">LAB</td>
<td class="labour-main" title="Labour Party">LAB</td><td style="display:none">3</td></tr><td></td><td><a href="council.php?c=2">Woking</a></td>
<td>Hoe Valley</td><td>LD</td><td title="Liberal Democrats">LD</td></tr></tbody></table></html>"""

ARCHIVE_HTML = """<table><thead><tr><th>Date</th><th>Council</th><th>Ward</th><th>From</th><th>To</th></tr></thead><tbody><tr><td>23 Oct 26</td>
<td>Leeds</b></td><td>Calverley &amp; Farsley</td><td class="labour-main">Labour Party</td><td class="conservative-main">Conservative and Unionist</td></tr>
<tr><td>16 Oct 26</td><td>Reading</b></td><td>Abbey</td><td>Labour Party</td><td>Labour Party</td></tr>
<tr><td>01 Jun 24</td><td>Reading</b></td><td>Battle</td><td>Labour Party</td><td>Green Party (E&amp;W)</td></tr></tbody></table>"""

DUE_HTML = """<style>p{}</style><p>Elections Scheduled for 6th May 2027</p><p>Dacorum was also due for 2027 but has been paused.</p>
<p>Single authority Mayors will be elected in: Bedford, Leicester and Mansfield</p>
<table><thead><tr><th>Council</th><th>Model</th><th>Cycle</th><th>Seats Ending 2027</th><th>Total Seats</th><th>Control</th></tr></thead><tbody>
<tr><td><a href="council.php?c=1">Reading</a></td><td>Unitary</td><td>Thirds</td><td>16</td><td>48</td><td class="x">LAB</td>
<td>New authority elections 2027.<br>To be abolished 2028.</td></tr></tbody></table>"""


def store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    seats = json.dumps({"con": 2, "lab": 30, "ld": 4, "green": 10, "ukip": 0, "ref": 2, "pc": 0, "snp": 0, "other": 0})
    before = json.dumps({"con": 6, "lab": 32, "ld": 4, "green": 6, "ukip": 0, "ref": 0, "pc": 0, "snp": 0, "other": 0})
    conn.executemany("INSERT INTO council (code, name, year, total, seats, control, next_election, last_election, wiki_url) VALUES (?,?,?,?,?,?,?,?,?)",
                     [("E06000038", "Reading", 2026, 48, seats, "LAB", "2027-05-06", "2026", None),
                      ("E07000217", "Woking", 2026, 30, "{}", "LD", "2028-05-04", "2026", None),
                      ("E08000035", "Leeds", 2026, 99, "{}", "LAB min", "2027-05-06", "2026", None)])
    conn.executemany("INSERT INTO council_history (code, name, year, total, seats, control) VALUES (?,?,?,?,?,?)",
                     [("E06000038", "Reading", 2026, 48, seats, "LAB"), ("E06000038", "Reading", 2025, 48, before, "LAB")])
    conn.executemany("INSERT INTO councillors (council_code, ward, ward_code, name, party, next_election) VALUES (?,?,?,?,?,?)",
                     [("E06000038", "Abbey", None, "A One", "Labour Party", "2027-05-06"),
                      ("E06000038", "Battle", None, "B Two", "Green Party", "2027-05-06"),
                      ("E06000038", "Battle", None, "C Three", "Labour Party", "2029-05-03"),
                      ("E08000035", "Headingley", None, "D Four", "Liberal Democrat", "2027-05-06"),
                      ("E07000217", "Hoe Valley", None, "E Five", "Liberal Democrat", "2028-05-04")])
    wiki = "https://en.wikipedia.org/wiki/2026_Reading_Borough_Council_election"
    conn.executemany("INSERT INTO local_results (council_code, election, ward, position, candidate, party, votes, share, elected, url) VALUES (?,?,?,?,?,?,?,?,?,?)",
                     [("E06000038", "2026", "Abbey", 1, "A One", "Labour Party", 900, 50.0, 1, wiki),
                      ("E06000038", "2026", "Battle", 1, "B Two", "Green Party of England and Wales", 800, 45.0, 1, wiki),
                      ("E06000038", "2026", "Battle", 2, "X", "Reform UK", 500, 30.0, 0, wiki),
                      ("E07000217", "2026", "Hoe Valley", 1, "Q", "Democratic Party (United States)", 5, 1.0, 1,
                       "https://en.wikipedia.org/wiki/2026_New_York_City_Council_election")])
    sr = "INSERT INTO seat_results (current, election, poll_date, seat, candidate, party, votes, share, position, elected, majority, source, url) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)"
    conn.executemany(sr, [("E14001455", "2024", "2024-07-04", "Runcorn and Helsby", "Mike Amesbury", "Labour", 22358, 52.9, 1, 1, 14696, "parliament", "u"),
                          ("E14001455", "May 2025 by-election", "2025-05-01", "Runcorn and Helsby", "Sarah Pochin", "Reform UK", 12645, 38.7, 1, 1, 6, "parliament", "https://r/1"),
                          ("E14001455", "May 2025 by-election", "2025-05-01", "Runcorn and Helsby", "Karen Shore", "Labour", 12639, 38.7, 2, 0, None, "parliament", "https://r/1"),
                          ("E14000530", "2024", "2024-07-04", "Ashfield", "Lee Anderson", "Reform UK", 17062, 42.8, 1, 1, 5509, "parliament", "u"),
                          ("E14000530", "1977 by-election", None, "Ashfield", "Tim Smith", "Conservative", 1, 1.0, 1, 1, None, "wikipedia", "w")])
    tool = _tool()
    seen = "2026-10-26T12:00Z"
    rows = tool.ee_rows(EE, seen)
    conn.executemany("INSERT INTO upcoming_elections (election_id, poll_date, kind, level, title, organisation, org_slug, org_type, division, "
                     "division_code, seats, seats_total, by_election, cancelled, reason, url, seen) VALUES (:election_id, :poll_date, :kind, :level, "
                     ":title, :organisation, :org_slug, :org_type, :division, :division_code, :seats, :seats_total, :by_election, :cancelled, "
                     ":reason, :url, :seen)", rows)
    by = tool.upcoming_rows(UPCOMING_HTML, seen) + tool.archive_rows(ARCHIVE_HTML, "https://www.opencouncildata.co.uk/changesC.php?y=2026", seen)
    tool._insert_byelections(conn, by)
    _year, due = tool.due_rows(DUE_HTML, seen)
    conn.executemany("INSERT INTO council_elections_due (year, council, model, cycle, seats_up, total, control, note, url, seen) VALUES "
                     "(:year, :council, :model, :cycle, :seats_up, :total, :control, :note, :url, :seen)", due)
    return conn


class Parsers(unittest.TestCase):
    def setUp(self):
        self.tool = _tool()

    def test_dates(self):
        self.assertEqual(self.tool.ocd_date("24 Oct 26"), "2026-10-24")
        self.assertIsNone(self.tool.ocd_date(""))
        self.assertIsNone(self.tool.ocd_date("31 Feb 26"))

    def test_every_election_keeps_ballots_not_the_all_uk_group(self):
        rows = self.tool.ee_rows(EE, "s")
        ids = [r["election_id"] for r in rows]
        self.assertNotIn("local.2026-11-26", ids)
        r = rows[0]
        self.assertEqual((r["by_election"], r["division_code"], r["organisation"], r["seats_total"]), (1, "E05013867", "Reading", 3))
        self.assertEqual(rows[1]["kind"], "parl")

    def test_upcoming_byelections_with_and_without_a_date(self):
        rows = self.tool.upcoming_rows(UPCOMING_HTML, "s")
        self.assertEqual([(r["poll_date"], r["council"], r["ward"], r["defending"]) for r in rows],
                         [("2026-11-26", "Reading", "Caversham Heights", "Labour Party"), (None, "Woking", "Hoe Valley", "Liberal Democrats")])

    def test_archive_gain_only_where_parties_differ(self):
        rows = self.tool.archive_rows(ARCHIVE_HTML, "u", "s")
        self.assertEqual([(r["ward"], r["result"]) for r in rows], [("Calverley & Farsley", "gain"), ("Abbey", "hold"), ("Battle", "gain")])

    def test_due_page_rows_note_and_mayors(self):
        year, rows = self.tool.due_rows(DUE_HTML, "s")
        self.assertEqual(year, 2027)
        council = [r for r in rows if r["model"] == "Unitary"][0]
        self.assertEqual((council["council"], council["seats_up"], council["total"], council["cycle"]), ("Reading", 16, 48, "Thirds"))
        self.assertIn("To be abolished 2028", council["note"])
        self.assertEqual([r["council"] for r in rows if r["model"] == "Mayor"], ["Bedford", "Leicester", "Mansfield"])
        self.assertIn("paused", [r for r in rows if r["model"] == "Note"][0]["note"])


class Data(unittest.TestCase):
    def setUp(self):
        self.conn = store()

    def test_coming_up(self):
        items = elections_page.coming_up(self.conn, TODAY)
        by = {(i["kind"], i["area"]): i for i in items}
        cav = by[("Council by-election", "Reading")]
        self.assertEqual((cav["href"], cav["ward"], cav["defending"]), ("/councils/reading.html", "Caversham Heights", "Labour"))
        parl = by[("Westminster by-election", "Runcorn and Helsby")]
        self.assertEqual(parl["href"], "/constituencies/runcorn-and-helsby.html")
        self.assertEqual(parl["defending"], "Reform UK")          # the seat's last result: the 2025 by-election
        sched = by[("Council election", "Reading")]
        self.assertEqual((sched["d"], sched["seats"]), ("2027-05-06", 3))
        woking = by[("Council by-election", "Woking")]               # Open Council Data only, no date yet: last
        self.assertIsNone(woking["d"])
        self.assertIs(items[-1], woking)

    def test_westminster_byelections_since_the_general_election(self):
        rows = elections_page.westminster_byelections(self.conn)
        self.assertEqual(len(rows), 1)                            # not the 1977 one
        r = rows[0]
        self.assertEqual((r["seat"], r["party"], r["prev"], r["result"], r["majority"]), ("Runcorn and Helsby", "Reform UK", "Labour", "gain", 6))
        self.assertEqual(r["second"]["party"], "Labour")

    def test_council_elections_winners_and_change(self):
        rows = elections_page.council_elections(self.conn)
        self.assertEqual([r["council"] for r in rows], ["Reading"])    # the New York article is dropped
        r = rows[0]
        self.assertEqual(r["seats"], 2)
        self.assertEqual({f: n for f, _c, n in r["fam"]}, {"Labour": 1, "Green": 1})
        self.assertEqual(dict(r["change"]), {"Con": -4, "Lab": -2, "Green": 4, "Reform": 2})

    def test_council_byelections_since_july_2024_and_tally(self):
        rows = elections_page.council_byelections(self.conn)
        self.assertEqual([r["ward"] for r in rows], ["Calverley & Farsley", "Abbey"])     # 1 June 2024 is before the general election
        self.assertEqual(rows[0]["href"], "/councils/leeds.html")
        tally = elections_page.byelection_tally(rows)
        self.assertEqual(tally["Conservative"], [1, 0, 0])
        self.assertEqual(tally["Labour"], [0, 1, 1])

    def test_next_may(self):
        self.assertEqual(elections_page.next_may(TODAY), 2027)
        self.assertEqual(elections_page.next_may(datetime.date(2027, 4, 30)), 2027)
        rows = elections_page.next_may_councils(self.conn, 2027)
        by = {r["council"]: r for r in rows}
        self.assertEqual(set(by), {"Reading", "Leeds"})
        self.assertEqual((by["Reading"]["up"], by["Reading"]["total"], by["Reading"]["ocd_up"], by["Reading"]["control"]), (2, 3, 16, "Labour majority"))
        counts = dict((lab, n) for lab, _c, n in elections_page.control_counts(rows))
        self.assertEqual(counts, {"Labour majority": 1, "No overall control": 1})
        self.assertEqual(elections_page.mayors_due(self.conn, 2027), ["Bedford", "Leicester", "Mansfield"])


class Page(unittest.TestCase):
    def test_build(self):
        with tempfile.TemporaryDirectory() as site:
            path = elections_page.build(site, store(), today=TODAY)
            page = open(path, encoding="utf-8").read()
        for want in ('id="coming-up"', 'id="results"', 'id="next-may"', 'data-cd="2026-11-26"', 'href="/councils/reading.html"',
                     'href="/constituencies/runcorn-and-helsby.html"', "Open Council Data UK", "CC BY-SA 4.0", "Democracy Club",
                     "May 2027 at a glance", "Bedford, Leicester, Mansfield", "date not yet set"):
            self.assertIn(want, page)
        self.assertNotIn("New_York", page)
        self.assertNotIn("candidates.democracyclub", page)

    def test_empty_store_builds(self):
        with tempfile.TemporaryDirectory() as site:
            page = open(elections_page.build(site, db.init_db(sqlite3.connect(":memory:")), today=TODAY), encoding="utf-8").read()
        self.assertIn("No election with a date to come", page)
        self.assertIn("No Westminster by-election", page)


if __name__ == "__main__":
    unittest.main()
