"""An earlier Hungarian term's papers from felicitas (15 December 2026)."""
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
from src import db, hu_store  # noqa: E402
import hu_past_papers as hpp  # noqa: E402


def row(n, key, title, date, who="Dr. Bárándy Gergely (MSZP)", mid="b055"):
    return {"iromanyId": str(n), "iromanyNev": key, "iromanyFotipus": "kérdés",
            "iromanyCime": title, "benyujtasDatuma": date + "T23:00:00Z",
            "benyujto": [{"kepviseloId": mid, "benyujto": who}], "allapot": "tárgyalása lezárva"}


class FakeSite:
    def __init__(self, pages, fail_on=None):
        self.pages, self.fail_on, self.asked = pages, fail_on, []

    def papers(self, since, until, term=None):
        self.asked.append((term, since, until))
        if self.fail_on and since.startswith(self.fail_on):
            raise ValueError("answered with a browser check")
        return self.pages.get(since[:7], [])


class PastPapers(unittest.TestCase):
    def setUp(self):
        self.conn = db.init_db(sqlite3.connect(":memory:"))
        hu_store.ensure_schema(self.conn)
        self.tax = hu_store.load_taxonomy()

    def run_(self, site, since="2011-12-10", until="2012-02-05", redo=False):
        return hpp.run(self.conn, site, 39, since, until, "2026-12-15", 1e9, self.tax, {},
                       redo=redo, log=lambda *_: None)

    def test_months_cover_the_window_newest_first(self):
        self.assertEqual(hpp.months("2011-12-10", "2012-02-05"),
                         [("2012-02", "2012-02-01", "2012-02-05"),
                          ("2012-01", "2012-01-01", "2012-01-31"),
                          ("2011-12", "2011-12-10", "2011-12-31")])

    def test_papers_stored_by_term_with_member_ids_and_hu_papers_untouched(self):
        site = FakeSite({"2012-01": [row(1, "K/5737", "Az abortusz szabályozásáról", "2012-01-30"),
                                     row(2, "K/5738", "Az utakról", "2012-01-30")]})
        s = self.run_(site)
        self.assertEqual((s["months"], s["papers"], s["gaps"]), (3, 2, 0))
        self.assertEqual({t for t, _, _ in site.asked}, {39})
        got = self.conn.execute("SELECT term, paper_key, submitted_on, submitter_ids FROM "
                                "hu_past_papers ORDER BY paper_key").fetchall()
        self.assertEqual(got[0][:2], (39, "K/5737"))
        self.assertEqual(got[0][3], '["b055"]')
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM hu_papers").fetchone()[0], 0)

    def test_a_month_read_is_not_asked_again_unless_redo(self):
        site = FakeSite({})
        self.run_(site)
        self.run_(site)
        self.assertEqual(len(site.asked), 3)
        self.run_(site, redo=True)
        self.assertEqual(len(site.asked), 6)

    def test_a_refusal_is_a_gap_and_ends_the_run(self):
        site = FakeSite({}, fail_on="2012-01")
        s = self.run_(site)
        self.assertEqual(s["gaps"], 1)
        self.assertEqual(len(site.asked), 2)      # February, then January refused; December never asked
        months = {m for (m,) in self.conn.execute("SELECT month FROM hu_past_paper_months")}
        self.assertEqual(months, {"2012-02"})


    def test_member_profiles_take_past_and_current_questions(self):
        from src import member_profiles as mp
        site = FakeSite({"2012-01": [row(1, "K/5737", "Az abortusz szabályozásáról", "2012-01-30"),
                                     dict(row(2, "T/10", "A magzati élet védelméről", "2012-01-29"),
                                          iromanyFotipus="törvényjavaslat")]})
        self.run_(site)
        self.conn.execute("INSERT INTO hu_papers (paper_key, izon, kind, title, submitted_on, submitters, "
                          "areas, source) VALUES ('K/12', '12', 'K', 'Az abortuszról', '2026-06-01', "
                          "'[\"Dr. Kiss Anna (Fidesz)\"]', '[1]', 'wapi')")
        qs = mp.SPECS["hu"].questions(self.conn, {})
        got = sorted((q["key"], q["member_id"], q["name"], q["role"]) for q in qs)
        self.assertEqual(got, [("39:K/5737", "b055", None, "written question"),
                               ("K/12", None, "Dr. Kiss Anna", "written question")])
        bills = mp.SPECS["hu"].authored(self.conn, {})
        self.assertEqual([(b["key"], b["member_id"]) for b in bills], [("39:T/10", "b055")])


if __name__ == "__main__":
    unittest.main()
