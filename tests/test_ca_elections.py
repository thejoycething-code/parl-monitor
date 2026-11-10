"""tools/ca_elections.py (28 October 2026): Elections Canada's releases,
elections index and official results, and config/ca_elections.yaml. Pages
come from tests/fixtures/ca_elections/, read on the Mac Mini on 28 October
2026 (the 45th general election's table 12 trimmed to the seats used here)."""

import datetime
import importlib.util
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import ca_store, db  # noqa: E402
from src.http import FetchError  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "ca_elections")
TODAY = datetime.date(2026, 10, 28)


def _tool():
    spec = importlib.util.spec_from_file_location("ca_elections", os.path.join(ROOT, "tools", "ca_elections.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ce = _tool()


def fx(name):
    # content.aspx pages are served as iso-8859-1 (entities only); the results pages as UTF-8 with a BOM
    enc = "utf-8-sig" if name.endswith(".csv") or name.startswith("ovr_2026") else "latin-1"
    with open(os.path.join(FIX, name), encoding=enc) as h:
        return h.read()


class FakeClient:
    """URL -> fixture; anything else answers 404."""
    ROUTES = {
        ce.NEWS: "news_index.html",
        ce.ELE_INDEX: "ele_index.html",
        ce.OVR_INDEX: "ovr_index.html",
        ce.GE45_CSV: "ge45_table12_sample.csv",
        ce.EC + "/res/rep/off/ovr_2026/home.html": "ovr_2026_home.html",
        ce.EC + "/res/rep/off/ovr_2026/64/data_donnees/table_tableau12.csv": "ovr_2026_table12.csv",
        ce.EC + "/content.aspx?section=med&dir=pre&document=sep2226&lang=e": "vacant_sep2226.html",
        ce.EC + "/content.aspx?section=med&dir=pre&document=jun2226&lang=e": "vacant_jun2226.html",
        ce.EC + "/content.aspx?section=med&dir=pre&document=jul2626&lang=e": "underway_jul2626.html",
    }

    def __init__(self):
        self.asked = []

    def get_text(self, url, feed, slug, *a, **k):
        self.asked.append(url)
        if url in self.ROUTES:
            return fx(self.ROUTES[url])
        raise FetchError(url, feed, slug, 1, "HTTP 404")


def store():
    return ca_store.ensure_schema(db.init_db(sqlite3.connect(":memory:")))


class Parsers(unittest.TestCase):
    def test_news_index_vacancies_and_underway(self):
        items = ce.parse_news_index(fx("news_index.html"))
        self.assertEqual(items[0]["doc"], "sep2226")
        self.assertEqual(items[0]["date"], "2026-09-22")
        vac = [i["doc"] for i in items if ce.is_vacancy(i["title"])]
        self.assertIn("jun2226", vac)                              # "Federal Seats Are Vacant in A and B"
        self.assertEqual(len(vac), 11)
        self.assertEqual([i["doc"] for i in items if ce.is_underway(i["title"])], ["jul2626", "mar0826"])

    def test_vacancy_release(self):
        v = ce.parse_vacancy(fx("vacant_sep2226.html"))
        self.assertEqual(v["seats"], [{"district": "Brantford–Brant South", "province": "Ontario", "number": "35015"}])
        self.assertEqual((v["vacancy_date"], v["call_from"], v["call_by"], v["earliest_poll"]),
                         ("2026-09-21", "2026-10-02", "2027-03-20", "2026-11-09"))

    def test_an_older_release_drops_the_first_year(self):
        # "must be announced between January 20 and July 8, 2026"
        v = ce.parse_vacancy(fx("vacant_jan0926.html"))
        self.assertEqual((v["vacancy_date"], v["call_from"], v["call_by"], v["earliest_poll"]),
                         ("2026-01-09", "2026-01-20", "2026-07-08", "2026-03-02"))

    def test_two_seats_in_one_release(self):
        v = ce.parse_vacancy(fx("vacant_jun2226.html"))
        self.assertEqual([(s["district"], s["province"]) for s in v["seats"]],
                         [("North Vancouver–Capilano", "British Columbia"), ("Saint-Hyacinthe–Bagot–Acton", "Quebec")])
        self.assertEqual(v["call_by"], "2026-12-19")

    def test_underway_and_elections_index(self):
        u = ce.parse_underway(fx("underway_jul2626.html"))
        self.assertEqual(u["poll_date"], "2026-08-31")
        self.assertEqual(len(u["seats"]), 3)
        idx = ce.parse_ele_index(fx("ele_index.html"))
        self.assertEqual([(r["number"], r["poll_date"], r["province"]) for r in idx],
                         [("24018", "2026-08-31", "Quebec"), ("35007", "2026-08-31", "Ontario"), ("59022", "2026-08-31", "British Columbia")])
        # the commented-out Halifax cancellation is not a by-election
        self.assertFalse(any(r["number"] == "12005" for r in idx))

    def test_underway_in_the_ridings_wording(self):
        # elections.ca, 1 November 2026: "in the ridings (electoral districts) of
        # ... (Saskatchewan) ." with no "to fill"; six seats in one release.
        u = ce.parse_underway(fx("underway_nov0126.html"))
        self.assertEqual(u["poll_date"], "2026-12-07")
        self.assertEqual([(x["district"], x["province"]) for x in u["seats"]],
                         [("Brantford–Brant South", "Ontario"), ("Laurier–Sainte-Marie", "Quebec"),
                          ("Rosemont–La Petite-Patrie", "Quebec"), ("Saint-Hyacinthe–Bagot–Acton", "Quebec"),
                          ("Scarborough North", "Ontario"), ("Yorkton–Melville", "Saskatchewan")])

    def test_results(self):
        self.assertIn(ce.EC + "/res/rep/off/ovr_2026/home.html", ce.parse_ovr_index(fx("ovr_index.html")))
        self.assertEqual(ce.parse_ovr_home(fx("ovr_2026_home.html")), ("2026-04-13", "64/data_donnees/table_tableau12.csv", True))
        rows = ce.parse_results_csv(fx("ovr_2026_table12.csv"), "by-2026-04-13", "2026-04-13", "u", "s")
        won = sorted((r["district"], r["candidate"], r["party"], r["incumbent"]) for r in rows if r["elected"])
        self.assertEqual(won, [("Scarborough Southwest", "Doly Begum", "Liberal", 0),
                               ("Terrebonne", "Tatiana Auguste", "Liberal", 1),
                               ("University–Rosedale", "Danielle Martin", "Liberal", 0)])

    def test_party_split_from_candidate(self):
        self.assertEqual(ce.split_candidate("Larry Brock ** Conservative/Conservateur"), ("Larry Brock", "Conservative", True))
        self.assertEqual(ce.split_candidate("A B NDP-New Democratic Party/NPD-Nouveau Parti démocratique"),
                         ("A B", "NDP-New Democratic Party", False))
        self.assertEqual(ce.split_candidate("X Y New Label/Nouveau"), ("X Y New Label", "Nouveau", False))  # unknown: never guessed

    def test_number_for_a_shortened_name(self):
        lookup = {ce.fold("Brantford--Brant South--Six Nations"): "35015", ce.fold("Brant"): "99999"}
        self.assertEqual(ce.number_for("Brantford–Brant South", lookup), "35015")
        self.assertIsNone(ce.number_for("Nowhere", lookup))


class Config(unittest.TestCase):
    def test_every_jurisdiction_and_its_check(self):
        cfg = ce.load_config()
        self.assertEqual(len(cfg["provinces"]), 13)
        bc = next(p for p in cfg["provinces"] if p["code"] == "bc")
        self.assertIsNone(bc["check"])                         # robots.txt: Disallow /
        qc = next(p for p in cfg["provinces"] if p["code"] == "qc")
        pages = {qc["check"]: "<p>Prochaine élection : 7 octobre 2030</p>",
                 "https://www.elections.on.ca/": "<p>Nothing about it</p>"}
        rows = {r["election_key"]: r for r in ce.config_rows(cfg, "2026-10-28T10:00Z", pages)}
        self.assertEqual(rows["fed-ge"]["poll_date"], "2029-10-15")
        self.assertEqual(rows["fed-ge"]["date_rule"], "on or before")
        self.assertTrue(rows["prov-ge-qc"]["verified"].startswith("confirmed on Élections Québec's page ('7 octobre 2030')"))
        self.assertIn("check by hand", rows["prov-ge-on"]["verified"])
        self.assertIn("robots.txt disallows", rows["prov-ge-bc"]["verified"])
        # a statute read on 28 October 2026 settles the date without the agency
        self.assertEqual(rows["prov-ge-ab"]["verified"], "rule read in the statute; date worked out from it")
        self.assertIn("rule read in the statute", rows["fed-ge"]["verified"])
        self.assertIn("e-Laws", rows["prov-ge-on"]["verified"])
        self.assertIn("last Monday in November", rows["prov-ge-nl"]["shift"])
        self.assertEqual(rows["prov-ge-bc"]["last_date"], "2026-10-24")      # the snap election (leg.bc.ca)
        self.assertEqual(rows["prov-ge-bc"]["poll_date"], "2030-10-19")
        self.assertEqual(rows["prov-ge-nt"]["poll_date"], "2027-10-05")
        by = [r for r in rows.values() if r["kind"] == "prov-by"]
        self.assertEqual([(r["district"], r["poll_date"], r["province"]) for r in by],
                         [("Inuvik Twin Lakes", "2026-11-24", "Northwest Territories")])

    def test_dates_as_agencies_print_them(self):
        # Elections NWT's footer: "Territorial General Election October 5th, 2027"
        self.assertEqual(ce.found_on("<p>Territorial General Election October 5th, 2027</p>", "2027-10-05"), "October 5th, 2027")
        self.assertEqual(ce.found_on("scheduled to be held October 18, 2027.", "2027-10-18"), "October 18, 2027")
        self.assertIsNone(ce.found_on("October 18, 2028", "2027-10-18"))


class RunTests(unittest.TestCase):
    def test_full_run_from_fixtures(self):
        conn = store()
        client = FakeClient()
        self.addCleanup(setattr, ce, "GE45_MIN_ROWS", ce.GE45_MIN_ROWS)
        ce.GE45_MIN_ROWS = 50                                     # the fixture is a sample of the table
        run = ce.Run(conn, client, TODAY, log=lambda *a, **k: None)
        run.results()
        run.byelections()
        got = {r[0]: r[1:] for r in conn.execute(
            "SELECT district_number, status, poll_date, vacancy_date, call_by FROM ca_elections WHERE kind = 'fed-by'")}
        self.assertEqual(got["35015"], ("vacant", None, "2026-09-21", "2027-03-20"))
        self.assertEqual(got["24066"][0], "vacant")             # Saint-Hyacinthe: vacant since 22 June, never called
        self.assertEqual(got["59022"][:2], ("held", "2026-08-31"))   # its partner seat in the same release: held
        self.assertEqual(got["24018"][:2], ("held", "2026-08-31"))   # its vacancy release is not a fixture: the index's row
        # results: the GE sample and the April 2026 by-elections; ovr_2025's page is not a fixture (a gap, not a failure)
        self.assertEqual(conn.execute("SELECT COUNT(DISTINCT poll_date) FROM ca_election_results").fetchone()[0], 2)
        self.assertTrue(any("ovr_2025" in g for g in run.gaps))
        # the second run reads no release again and no results table again
        client.asked = []
        ce.Run(conn, client, TODAY, log=lambda *a, **k: None).byelections()
        self.assertNotIn(ce.EC + "/content.aspx?section=med&dir=pre&document=sep2226&lang=e", client.asked)
        ce.Run(conn, client, TODAY, log=lambda *a, **k: None).results()
        self.assertNotIn(ce.GE45_CSV, client.asked)
        self.assertNotIn(ce.EC + "/res/rep/off/ovr_2026/64/data_donnees/table_tableau12.csv", client.asked)

    def test_a_called_byelection_after_the_vacancy(self):
        vac = [{"number": "35015", "district": "Brantford–Brant South", "province": "Ontario", "vacancy_date": "2026-09-21",
                "call_from": "2026-10-02", "call_by": "2027-03-20", "earliest_poll": "2026-11-09", "url": "r"}]
        called = [{"number": "35015", "poll_date": "2026-12-07", "district": "Brantford–Brant South", "url": "i"},
                  {"number": "35015", "poll_date": "2026-01-05", "district": "Brantford–Brant South", "url": "old"}]
        rows = ce.merge_byelections(vac, called, [], TODAY, "s")
        mine = [r for r in rows if r["vacancy_date"]]
        self.assertEqual((mine[0]["status"], mine[0]["poll_date"]), ("called", "2026-12-07"))
        # a by-election polled before the vacancy is not this seat's, and stands on its own
        self.assertEqual([r["status"] for r in rows if not r["vacancy_date"]], ["held"])


if __name__ == "__main__":
    unittest.main()
