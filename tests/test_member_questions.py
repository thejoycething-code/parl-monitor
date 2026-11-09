"""src/member_questions.py: written questions put to the member who asked
them, by the printed name (9 November 2026: Chris, "Start doing the name
matching"). The names are the store's own formats, one per country."""

import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import member_questions as mq  # noqa: E402


class Names(unittest.TestCase):
    def m(self, members, **kw):
        return mq.Matcher([(str(i), n) for i, n in enumerate(members)], **kw)

    def test_each_countrys_printed_form(self):
        m = self.m(["Nicolas Meizonnet", "Nikola Grmoja", "Stefano Vaccari", "Mirjam Bikker", "Bart Bikkers",
                    "Lisa Westerveld", "Hanneke van der Werf", "Agnieszka Buczyńska"])
        self.assertEqual(m.match("M. Nicolas Meizonnet"), ("0", "name"))         # France
        self.assertEqual(m.match("Grmoja, Nikola"), ("1", "name"))              # Croatia
        self.assertEqual(m.match("VACCARI STEFANO"), ("2", "name"))             # Italy
        self.assertEqual(m.match("M.H. Bikker"), ("3", "initials"))             # the Netherlands
        self.assertEqual(m.match("E.M. Westerveld"), ("5", "surname"))          # a baptismal initial
        self.assertEqual(m.match("J.J. van der Werf"), ("6", "surname"))
        self.assertEqual(m.match("Agnieszka Buczynska"), ("7", "name"))         # accents folded

    def test_never_a_guess(self):
        m = self.m(["Ana Galvão", "Andreia Galvão", "Juan Romero", "Ana Romero"], surname_only=True)
        self.assertIsNone(m.match("Galvão"))                                   # two members hold it
        self.assertIsNone(m.match("Romero"))
        self.assertIsNone(m.match("Mme Ana"))
        self.assertIsNone(m.match("Pedro Romero"))
        self.assertEqual(m.match("Andreia Galvão"), ("1", "name"))

    def test_surname_alone_only_where_allowed(self):
        self.assertIsNone(self.m(["Juan Guastavino"]).match("Guastavino"))
        m = self.m(["Juan Guastavino"], surname_only=True)
        self.assertEqual(m.match("Guastavino"), ("0", "surname"))
        self.assertIsNone(m.match("Guastavino", surname=False))

    def test_askers(self):
        self.assertEqual(mq.askers("S.C. Kröger and 14 other(s)"), ["S.C. Kröger"])
        self.assertEqual(mq.askers("Rodriguez Saa Y Otros", "ar"), ["Rodriguez Saa"])
        self.assertEqual(mq.askers("Basualdo Y Negre De Alonso", "ar"), ["Basualdo", "Negre De Alonso"])
        self.assertEqual(mq.askers("A One; B Two"), ["A One", "B Two"])


def pl_with_questions():
    from tests.test_country_votes import pl_conn
    from src import chamber_store
    conn = pl_conn()
    chamber_store.ensure_schema(conn, ("pl",))
    rows = [("q1", "written", "2026-09-01", "Interpelacja w sprawie aborcji", "Anna Nowak and 2 other(s)",
             "Minister Zdrowia", "https://sejm.gov.pl/q1", "[1]"),
            ("q2", "written", "2026-09-02", "O drogach", "Anna Nowak", None, None, "[]"),     # not our ground
            ("q3", "written", "2026-09-03", "Migracja", "Beata Lis", None, None, "[11]"),     # migration: never shown
            ("q4", "written", "2026-09-04", "Eutanazja", "Zbigniew Nieznany", None, None, "[2]")]
    conn.executemany("INSERT INTO pl_questions (question_id, kind, date, title, asker, addressee, url, areas) "
                     "VALUES (?,?,?,?,?,?,?,?)", rows)
    return conn


class ByMember(unittest.TestCase):
    def test_on_our_ground_by_asker(self):
        conn = pl_with_questions()
        got, stats = mq.by_member(conn, "pl", [("10/1", "Anna Nowak", "Sejm"), ("10/2", "Beata Lis", "Sejm")])
        self.assertEqual(list(got), ["10/1"])
        self.assertEqual(got["10/1"], [("2026-09-01", "Written to Minister Zdrowia: Interpelacja w sprawie aborcji",
                                        "https://sejm.gov.pl/q1")])
        self.assertEqual((stats["matched"], stats["unmatched"]), (1, 1))
        self.assertEqual(stats["names"], ["Zbigniew Nieznany"])

    def test_the_question_shows_on_the_profile(self):
        from src import country_politicians as cpol
        import datetime
        site = tempfile.mkdtemp()
        try:
            cpol.write(site, pl_with_questions(), datetime.date(2026, 10, 9), only=("pl",))
            pages = [os.path.join(dp, f) for dp, _d, fs in os.walk(os.path.join(site, "pl", "politicians"))
                     for f in fs if f == "10-1.html"]
            page = open(pages[0], encoding="utf-8").read()
            self.assertIn('data-tab="pq"', page)
            self.assertIn("Interpelacja w sprawie aborcji", page)
        finally:
            shutil.rmtree(site, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
