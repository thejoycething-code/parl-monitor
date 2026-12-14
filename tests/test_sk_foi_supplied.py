"""Slovakia: positions the Kancelária NR SR sent under the FOI Act
(tools/sk_foi_supplied.py, 14 December 2026). No network.

Fixture: the Kancelária's own PDF for vote 58544 (meeting 61, vote 304,
18 November 2026, tlač 1349), as committed under
data/sk/foi-supplied/KNR-REINF-5875-2026/.
"""

import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, sk_store  # noqa: E402
import sk_foi_supplied as foi  # noqa: E402

REQ = "KNR-REINF-5875-2026"
PDF = os.path.join(ROOT, "data", "sk", "foi-supplied", REQ, "58544.pdf")
TODAY = "2026-12-14"
quiet = lambda *a, **k: None  # noqa: E731


def division(conn, **over):
    row = dict(voting_id=58544, term=9, meeting=61, number=304, date="2026-11-18T11:16:28",
               agreed=32, disagreed=44, abstained=67, not_voting=0, absent=7, is_secret=0)
    row.update(over)
    cols = ", ".join(row)
    conn.execute("INSERT INTO sk_divisions ({0}) VALUES ({1})".format(cols, ",".join("?" * len(row))),
                 tuple(row.values()))


class FoiSuppliedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = foi.pdf_text(PDF)
        cls.head, cls.rows = foi.parse(cls.text)

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.tmp, REQ))
        shutil.copy(PDF, os.path.join(self.tmp, REQ, "58544_tlac 1349_18112026.pdf"))
        self.conn = sk_store.ensure_schema(db.init_db(db.connect(":memory:")))
        for i, r in enumerate(self.rows, start=1000):
            self.conn.execute("INSERT INTO sk_members (mp_id, name, club, term) VALUES (?,?,?,9)",
                              (i, r["name"], r["club"]))

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def run_it(self, **kw):
        return foi.run(self.conn, self.tmp, TODAY, log=quiet, **kw)

    def stored(self):
        return self.conn.execute("SELECT COUNT(*) FROM sk_votes WHERE voting_id=58544").fetchone()[0]

    def test_parse_reads_header_and_every_member(self):
        self.assertEqual((self.head["meeting"], self.head["number"]), (61, 304))
        self.assertEqual((self.head["date"], self.head["minute"]), ("2026-11-18", "11:16"))
        self.assertEqual(self.head["counts"], {"Z": 32, "P": 44, "?": 67, "N": 0, "0": 7})
        self.assertEqual(len(self.rows), 150)
        by = {r["name"]: r for r in self.rows}
        self.assertEqual(by["Bihariová, Irena"], {"name": "Bihariová, Irena", "position": "Z", "club": "PS"})
        self.assertEqual(by["Bajo Holečková, Martina"]["club"], "SaS")
        self.assertIsNone(by["Taraba, Tomáš"]["club"])
        self.assertEqual(by["Taraba, Tomáš"]["position"], "0")

    def test_stores_all_positions_with_the_foi_credit(self):
        division(self.conn)
        stats = self.run_it()
        self.assertEqual((stats["stored"], stats["positions"], stats["gaps"]), (1, 150, 0))
        self.assertEqual(self.stored(), 150)
        at, src = self.conn.execute(
            "SELECT positions_at, positions_src FROM sk_divisions WHERE voting_id=58544").fetchone()
        self.assertEqual((at, src), (TODAY, "foi:KNR-REINF-5875/2026"))
        self.assertEqual(self.run_it()["held"], 1)   # a second run leaves it

    def test_totals_that_disagree_store_nothing(self):
        division(self.conn, abstained=66)
        stats = self.run_it()
        self.assertEqual((stats["stored"], stats["gaps"]), (0, 1))
        self.assertEqual(self.stored(), 0)
        gap = self.conn.execute("SELECT detail FROM gaps WHERE feed=?", (foi.FEED,)).fetchone()[0]
        self.assertIn("disagree with the open data", gap)

    def test_wrong_vote_number_or_time_stores_nothing(self):
        division(self.conn, number=305)
        self.assertEqual(self.run_it()["gaps"], 1)
        self.conn.execute("UPDATE sk_divisions SET number=304, date='2026-11-18T11:17:00'")
        self.assertEqual(self.run_it()["gaps"], 1)
        self.assertEqual(self.stored(), 0)

    def test_unknown_member_stores_nothing(self):
        division(self.conn)
        self.conn.execute("DELETE FROM sk_members WHERE name='Matovič, Igor'")
        stats = self.run_it()
        self.assertEqual((stats["stored"], stats["gaps"]), (0, 1))
        self.assertEqual(self.stored(), 0)

    def test_shared_name_is_settled_by_club_only(self):
        division(self.conn)
        self.conn.execute("INSERT INTO sk_members (mp_id, name, club, term) "
                          "VALUES (9, 'Matovič, Igor', 'KDH', 9)")
        self.assertEqual(self.run_it()["stored"], 1)
        self.assertEqual(self.conn.execute(
            "SELECT COUNT(*) FROM sk_votes WHERE mp_id=9").fetchone()[0], 0)

    def test_dry_run_writes_nothing(self):
        division(self.conn)
        self.assertEqual(self.run_it(dry_run=True)["stored"], 1)
        self.assertEqual(self.stored(), 0)

    def test_source_tag(self):
        self.assertEqual(foi.source_tag("KNR-REINF-5875-2026"), "foi:KNR-REINF-5875/2026")


if __name__ == "__main__":
    unittest.main()
