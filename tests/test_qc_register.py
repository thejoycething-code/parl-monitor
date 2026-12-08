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
        # the annex agrees with the register, so its positions stand and the division is trusted
        self.assertEqual(n, conn.execute("SELECT count(*) FROM prov_votes WHERE how = 'surname'").fetchone()[0])
        self.assertEqual(0, conn.execute("SELECT count(*) FROM prov_annex_votes").fetchone()[0])
        ok, note = conn.execute("SELECT positions_ok, tally_note FROM prov_divisions WHERE division_key = "
                                "'qc-42-1-2021-03-11-820'").fetchone()
        self.assertEqual(1, ok)
        self.assertTrue(note.startswith("the Assembly's vote register agrees with the annex"))
        self.assertIn("the PV read: annex says Nay - 73, body says 72", note)

    def test_register_outranks_an_annex_that_differs(self):
        conn, n = store()
        # the annex put two Nay members on the Yea side (as votes 438 and 439 did)
        moved = conn.execute("SELECT ordinal, member_key FROM prov_votes WHERE position = 'Nay' ORDER BY ordinal "
                             "LIMIT 2").fetchall()
        for k, (ordinal, _m) in enumerate(moved, 100):
            conn.execute("UPDATE prov_votes SET position = 'Yea', ordinal = ? WHERE position = 'Nay' AND ordinal = ?",
                         (k, ordinal))
        (verdict, _url) = qr.check(conn, "qc-42-1-2021-03-11-820", get)
        self.assertEqual(0, verdict[2])
        sides = dict(conn.execute("SELECT member_key, position FROM prov_votes"))
        self.assertEqual({"Nay"}, {sides[m] for _o, m in moved})
        self.assertEqual({qr.REGISTER_HOW}, {h for (h,) in conn.execute("SELECT DISTINCT how FROM prov_votes")})
        self.assertEqual(119, len(sides))
        # the annex's own record is kept, nothing lost
        kept = dict(conn.execute("SELECT member_key, position FROM prov_annex_votes"))
        self.assertEqual(n, len(kept))
        self.assertEqual({"Yea"}, {kept[m] for _o, m in moved})
        ok, note = conn.execute("SELECT positions_ok, tally_note FROM prov_divisions WHERE division_key = "
                                "'qc-42-1-2021-03-11-820'").fetchone()
        self.assertEqual(1, ok)
        self.assertTrue(note.startswith("positions from the Assembly's vote register"))

    def test_a_re_read_of_the_pv_cannot_put_the_annex_back(self):
        conn, _n = store()
        qr.check(conn, "qc-42-1-2021-03-11-820", get)
        annex = [{"position": "Yea", "ordinal": 1, "raw_label": "Allaire (CAQ)", "member_key": "17941",
                  "how": "surname"}]
        prov_store.store_division(conn, {
            "division_key": "qc-42-1-2021-03-11-820", "prov": "qc", "legislature": 42, "session": 1,
            "date": "2021-03-11", "seq": "820", "kind": "recorded", "yeas": 46, "nays": 72, "abstentions": 0,
            "positions_ok": 0, "tally_note": "annex says Nay - 73, body says 72", "votes": annex})
        self.assertEqual(119, conn.execute("SELECT count(*) FROM prov_votes").fetchone()[0])
        self.assertEqual("Nay", conn.execute("SELECT position FROM prov_votes WHERE member_key = '17941'"
                                             ).fetchone()[0])
        self.assertEqual(1, conn.execute("SELECT count(*) FROM prov_annex_votes").fetchone()[0])
        ok, note = conn.execute("SELECT positions_ok, tally_note FROM prov_divisions WHERE division_key = "
                                "'qc-42-1-2021-03-11-820'").fetchone()
        self.assertEqual(1, ok)
        self.assertIn("the PV read: annex says Nay - 73", note)

    def test_unchecked_divisions_are_untouched(self):
        conn, _n = store()
        self.assertIsNone(qr.apply(conn, "qc-42-1-2021-03-11-820"))
        self.assertEqual(0, conn.execute("SELECT positions_ok FROM prov_divisions WHERE division_key = "
                                         "'qc-42-1-2021-03-11-820'").fetchone()[0])

    def test_before_the_register(self):
        conn, _n = store()
        self.assertIsNone(qr.check(conn, "qc-39-1-2010-05-12-87", get))

    def test_tool_lists_the_untrusted_from_the_42nd(self):
        conn, _n = store()
        self.assertEqual(["qc-42-1-2021-03-11-820"], tool.untrusted(conn))
        qr.check(conn, "qc-42-1-2021-03-11-820", get)
        self.assertEqual([], tool.untrusted(conn))

    def test_tool_applies_stored_checks(self):
        conn, _n = store()
        qr.check(conn, "qc-42-1-2021-03-11-820", get)
        conn.execute("UPDATE prov_divisions SET positions_ok = 0")
        self.assertEqual({"confirmed": 1}, tool.apply_stored(conn))
        self.assertEqual(1, conn.execute("SELECT positions_ok FROM prov_divisions WHERE division_key = "
                                         "'qc-42-1-2021-03-11-820'").fetchone()[0])


if __name__ == "__main__":
    unittest.main()
