"""Speeches that named nobody, asked again (tools/prov_reattribute.py), and the
reviewed titles that tell two members of one surname apart."""

import importlib.util
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, prov_names as pn  # noqa: E402

_spec = importlib.util.spec_from_file_location("prov_reattribute", os.path.join(ROOT, "tools", "prov_reattribute.py"))
tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool)


class Reattribute(unittest.TestCase):
    def setUp(self):
        self.conn = db.init_db(db.connect(":memory:"))
        for key, given, sur, riding in (("0875", "Lori", "Sigurdson", "Edmonton-Riverview"),
                                        ("0945", "R.J.", "Sigurdson", "Highwood"),
                                        ("0918", "Michaela", "Frey", "Brooks-Medicine Hat"),
                                        ("0814", "Danielle", "Smith", "Brooks-Medicine Hat"),
                                        ("0896", "Mark", "Smith", "Drayton Valley-Devon")):
            self.conn.execute("INSERT INTO prov_members (prov, member_key, name, surname, given) VALUES ('ab',?,?,?,?)",
                              (key, given + " " + sur, sur, given))
            self.conn.execute("INSERT INTO prov_member_terms (prov, member_key, legislature, riding, start, source) "
                              "VALUES ('ab',?,30,?,'2019-04-16','roster')", (key, riding))
        self.conn.execute("INSERT INTO prov_speech_sittings (sitting_key, prov, legislature, date, members, resolved, "
                          "stored, unresolved, status, read_at) VALUES ('d','ab',30,'2019-11-28',9,4,5,4,'ok','x')")
        for n, (label, key) in enumerate((("Ms Sigurdson", None), ("Mr. Sigurdson", None), ("Ms Glasgo", None),
                                          ("Mr. Smith", None), ("Mr. Sigurdson", "kept"))):
            self.conn.execute("INSERT INTO prov_speeches (speech_id, prov, sitting_key, date, legislature, member_key, "
                              "speaker_label, text) VALUES (?,'ab','d','2019-11-28',30,?,?,'t')", (str(n), key, label))

    def test_titles_and_former_surnames_name_them_and_the_rest_stays(self):
        named, asked = tool.run(self.conn, "ab", log=lambda *_: None)
        self.assertEqual((named, asked), (3, 4))
        self.assertEqual([r[0] for r in self.conn.execute("SELECT member_key FROM prov_speeches ORDER BY speech_id")],
                         ["0875", "0945", "0918", None, "kept"])      # neither Smith has a reviewed title
        self.assertEqual(self.conn.execute("SELECT resolved, unresolved FROM prov_speech_sittings").fetchone()[:],
                         (7, 1))

    def test_a_reviewed_label_names_its_member_on_its_own_day_and_document_only(self):
        from unittest import mock
        alias = [{"printed": "Ms Smith", "member": "0814", "date": "2019-11-28", "document": "h.pdf"}]
        with mock.patch.object(tool.sp.pn, "load_aliases", return_value=alias):
            ask = lambda label, day, leg, doc: tool.sp.reviewed_label(self.conn, "ab", label, day, leg, doc)[0]
            self.assertEqual(ask("Ms  Smith", "2019-11-28", 30, "h.pdf"), "0814")
            self.assertIsNone(ask("Ms Smith", "2019-11-29", 30, "h.pdf"))
            self.assertIsNone(ask("Ms Smith", "2019-11-28", 30, "other.pdf"))
            self.assertIsNone(ask("Mr. Smith", "2019-11-28", 30, "h.pdf"))
            self.assertIsNone(ask("Ms Smith", "2019-11-28", 31, "h.pdf"))       # holds no term of the 31st
            self.conn.execute("UPDATE prov_speeches SET speaker_label='Ms Smith', source_url='h.pdf' WHERE speech_id='3'")
            self.assertEqual(tool.run(self.conn, "ab", log=lambda *_: None), (4, 4))

    def test_a_name_cut_at_its_own_colon_is_made_whole_in_place(self):
        c = self.conn
        c.execute("INSERT INTO prov_members (prov, member_key, name, surname, given) "
                  "VALUES ('bc','363','\u00c1''a:l\u00edya Warbus','Warbus','\u00c1''a:l\u00edya')")
        c.execute("INSERT INTO prov_member_terms (prov, member_key, legislature, start, source) "
                  "VALUES ('bc','363',43,'2024-10-19','api')")
        c.execute("INSERT INTO prov_speech_sittings (sitting_key, prov, legislature, date, members, resolved, stored, "
                  "unresolved, status, read_at) VALUES ('b','bc',43,'2025-04-30',3,1,2,2,'ok','x')")
        for n, label, text in (("b1", "\u00c1\u2019a", "l\u00edya Warbus: April is Awareness Month."),
                               ("b2", "Nobody", "I say this: April is a month.")):
            c.execute("INSERT INTO prov_speeches (speech_id, prov, sitting_key, date, legislature, speaker_label, text, "
                      "excerpt) VALUES (?,'bc','b','2025-04-30',43,?,?,?)", (n, label, text, text[:20]))
        self.assertEqual(tool.run(c, "bc", log=lambda *_: None), (1, 2))
        self.assertEqual([tuple(r) for r in c.execute("SELECT speaker_label, member_key, text, excerpt FROM prov_speeches "
                                                      "WHERE prov='bc' ORDER BY speech_id")],
                         [("\u00c1\u2019a:l\u00edya Warbus", "363", "April is Awareness Month.", "April i"),
                          ("Nobody", None, "I say this: April is a month.", "I say this: April is")])

    def test_a_dry_run_stores_nothing(self):
        tool.run(self.conn, "ab", dry_run=True, log=lambda *_: None)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM prov_speeches WHERE member_key IS NULL").fetchone()[0], 4)


class Names(unittest.TestCase):
    def resolver(self, *people):
        return pn.Resolver({k: {"name": g + " " + s, "surname": s, "given": g} for k, g, s in people},
                           [dict(member_key=k, legislature=1, party=None, riding=None, start=None, end=None,
                                 party_dated=0, source="roster") for k, _g, _s in people])

    def test_quebec_titles(self):
        r = pn.Titled(self.resolver(("959", "Maryse", "Gaudreault"), ("1001", "Sylvain", "Gaudreault")),
                      pn.load_titles("qc"))
        self.assertEqual(r.resolve("Mme Gaudreault", "2012-03-01", 1)[0], "959")
        self.assertEqual(r.resolve("M. Gaudreault", "2012-03-01", 1)[0], "1001")
        self.assertIsNone(r.resolve("Gaudreault", "2012-03-01", 1)[0])

    def test_a_member_without_a_reviewed_title_is_never_ruled_out(self):
        r = pn.Titled(self.resolver(("959", "Maryse", "Gaudreault"), ("x", "Jean", "Gaudreault")), pn.load_titles("qc"))
        self.assertIsNone(r.resolve("Mme Gaudreault", "2012-03-01", 1)[0])

    def test_a_hyphen_left_out(self):                           # New Brunswick, 5 June 2019
        r = pn.Hyphened(pn.Aliased(self.resolver(("a", "Andrea", "Anderson-Mason"), ("b", "Sherry", "Wilson")), []))
        self.assertEqual(r.resolve("Hon. Mrs. Anderson Mason", "2019-06-05", 1)[0], "a")
        self.assertIsNone(r.resolve("Mrs. Anderson Wilson", "2019-06-05", 1)[0])


if __name__ == "__main__":
    unittest.main()
