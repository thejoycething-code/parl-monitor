"""Quebec's vote register (src/ingest/qc_register.py, tools/qc_register.py) checking the divisions the PV annex
could not be trusted for, on pages read 8 December 2026."""

import os
import sqlite3
import unittest

from src import prov_store
from src.ingest import qc_register as qr
from tools import qc_register as tool

FX = os.path.join(os.path.dirname(__file__), "fixtures", "qc_register")


def read(name):
    with open(os.path.join(FX, name), encoding="utf-8") as fh:
        return fh.read()


def get(url):
    for v in ("42-1-820", "42-2-139"):
        if url == qr.VOTE.format(*v.split("-")):
            return read("vote-%s.html" % v)
    raise OSError("404 " + url)


def store():
    conn = sqlite3.connect(":memory:")
    prov_store.ensure_schema(conn)
    rec = qr.parse(read("vote-42-1-820.html"))
    conn.execute("INSERT INTO prov_divisions (division_key, prov, legislature, session, date, seq, kind, yeas, nays, "
                 "abstentions, positions_ok, tally_note) VALUES ('qc-42-1-2021-03-11-820', 'qc', 42, 1, '2021-03-11', "
                 "'820', 'recorded', 46, 72, 0, 0, 'annex says Nay - 73, body says 72')")
    n = 0
    for pos in ("Yea", "Nay"):
        for k, (mid, surname, _r, party) in enumerate(rec["members"][pos], 1):
            conn.execute("INSERT INTO prov_votes (division_key, position, ordinal, raw_label, member_key, how) "
                         "VALUES ('qc-42-1-2021-03-11-820', ?, ?, ?, ?, 'surname')",
                         (pos, k, "%s (%s)" % (surname, party), mid))
            n += 1
    conn.execute("INSERT INTO prov_divisions (division_key, prov, legislature, session, date, seq, kind, yeas, nays, "
                 "abstentions, positions_ok) VALUES ('qc-39-1-2010-05-12-87', 'qc', 39, 1, '2010-05-12', '87', "
                 "'recorded', 42, 60, 0, 0)")
    conn.commit()
    return conn, n


class Parsing(unittest.TestCase):
    def test_vote_page(self):
        rec = qr.parse(read("vote-42-1-820.html"))
        self.assertEqual((820, "2021-03-11"), (rec["number"], rec["date"]))
        self.assertEqual({"Yea": 46, "Nay": 73, "Abstain": 0}, rec["totals"])
        self.assertEqual({"Yea": 46, "Nay": 73, "Abstain": 0}, {p: len(m) for p, m in rec["members"].items()})
        self.assertEqual(("17941", "Allaire", None, "CAQ"), rec["members"]["Nay"][0])
        self.assertTrue(rec["motion"].startswith("Premier amendement"))

    def test_riding_where_surnames_are_shared(self):
        rec = qr.parse(read("vote-42-2-139.html"))
        self.assertEqual(115, len(rec["members"]["Yea"]))
        self.assertTrue(any(r for _i, _s, r, _p in rec["members"]["Yea"]))

    def test_no_vote(self):
        self.assertIsNone(qr.parse("<html>Page introuvable</html>"))


class Checking(unittest.TestCase):
    def test_register_agrees_with_the_annex_not_the_body(self):
        conn, n = store()
        (verdict, url) = qr.check(conn, "qc-42-1-2021-03-11-820", get)
        self.assertEqual((1, 0, 1), verdict[:3])
        self.assertIn("the PV body's", verdict[3])
        self.assertEqual(119, conn.execute("SELECT count(*) FROM prov_register_votes").fetchone()[0])
        # nothing read from the PV is changed or deleted
        self.assertEqual(n, conn.execute("SELECT count(*) FROM prov_votes").fetchone()[0])
        self.assertEqual(0, conn.execute("SELECT positions_ok FROM prov_divisions WHERE division_key = "
                                         "'qc-42-1-2021-03-11-820'").fetchone()[0])

    def test_before_the_register(self):
        conn, _n = store()
        self.assertIsNone(qr.check(conn, "qc-39-1-2010-05-12-87", get))

    def test_tool_lists_the_untrusted_from_the_42nd(self):
        conn, _n = store()
        self.assertEqual(["qc-42-1-2021-03-11-820"], tool.untrusted(conn))


if __name__ == "__main__":
    unittest.main()
