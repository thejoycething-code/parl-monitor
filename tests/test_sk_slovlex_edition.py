"""Slovakia's bills' stage from Slov-Lex in the edition and on the staff pages
(21 October 2026, parity package 17): sk_slovlex (tools/sk_slovlex.py, #324)
read by src/editions/sk.py (stage moves, laws, the standing notice while
nrsr.sk is closed to us) and src/country_votes.py (bill timelines, which feed
the tracker). The source is always named. No network: a small store built
here, the repo's own config."""
import os
import shutil
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import country_edition as ce, country_votes as cv, sk_store  # noqa: E402
from src.editions import sk  # noqa: E402

TODAY = "2026-10-21"
SINCE = "2026-10-14"
FAMILY = ("Návrh poslankyne Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ na vydanie zákona, "
          "ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine")


def store():
    conn = sqlite3.connect(":memory:")
    sk_store.ensure_schema(conn)
    conn.execute("INSERT INTO sk_bills (bill_key, term, tlac, type_name, title, delivered, areas, "
                 "matched_terms, tier) VALUES ('9/1254', 9, '1254', 'Návrh zákona', ?, '2026-09-14', "
                 "'[9]', '[\"36/2005 Z. z.\"]', 1)", (FAMILY,))
    rows = [
        # lp, type, title, stage, stage name, since, tlac, result, promulgated, areas
        # An MP's bill: its row is the government's opinion, whose round is over.
        ("LP/2026/500", "Poslanecký návrh zákona", FAMILY + " (tlač 1254)", "PROCES_UKONCENY",
         "Proces ukončený", "2026-10-16", "1254", None, None, "[]"),
        # A government bill whose process ended: the bill's end.
        ("LP/2026/100", "Zákon", "Návrh zákona o ochrane rodiny", "PROCES_UKONCENY",
         "Proces ukončený", "2026-09-30", None, "neschválený", None, "[9]"),
        ("LP/2026/326", "Zákon", "Návrh zákona o rodičovskom príspevku, ktorým sa mení zákon "
         "č. 36/2005 Z. z. o rodine", "VYHLASENE_V_ZBIERKE", "Vyhlásené v Zbierke zákonov",
         "2026-10-18", None, "schválený", '["301/2026 Z. z."]', "[9]"),
        ("LP/2026/400", "Zákon", "Návrh zákona o cestnej doprave", "ROKOVANIE_NRSR",
         "Rokovanie Národnej rady SR", "2026-10-17", None, None, None, "[]"),
        ("LP/2026/200", "Zákon", "Návrh zákona, ktorým sa mení zákon č. 36/2005 Z. z. o rodine "
         "(manželstvo)", "ROKOVANIE_NRSR", "Rokovanie Národnej rady SR", "2026-08-01", None, None,
         None, "[9]"),
    ]
    for lp, typ, title, stage, name, since, tlac, res, prom, areas in rows:
        conn.execute(
            "INSERT INTO sk_slovlex (lp, type_name, title, stage, stage_name, stage_since, tlac, "
            "bill_key, nrsr_result, promulgated, ministry, url, areas, matched_terms, tier, first_seen, "
            "last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,'[]',?,?,?)",
            (lp, typ, title, stage, name, since, tlac, "9/" + tlac if tlac else None, res, prom,
             "MPSVR SR" if typ == "Zákon" else None,
             "https://www.slov-lex.sk/elegislativa/legislativne-procesy/SK/" + lp, areas,
             1 if areas != "[]" else None, TODAY, TODAY))
    conn.commit()
    return conn


class SlovLexInTheEdition(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        self.conn.row_factory = sqlite3.Row
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def items(self):
        return sk.slovlex_items(self.conn, SINCE, TODAY, {})

    def test_a_print_on_our_ground_by_its_sk_bills_row_moves(self):
        got = {it["key"]: it for it in self.items()}
        it = got["9/1254"]
        self.assertEqual(it["kind"], "moved")
        self.assertEqual(it["areas"], [9])                  # from sk_bills: Slov-Lex's own title gave none
        self.assertEqual(it["title"], FAMILY)               # the print's own title
        self.assertEqual(it["status"], "Government's opinion: Proces ukončený")
        self.assertIn("The government's opinion on print (tlač) 1254 (§ 70(2) of the Rules of "
                      "Procedure): this step began on 16 October 2026 (the opinion round is over), "
                      "as Slov-Lex records it; the bill's own stage at the Národná rada is not read.",
                      it["takeaway"])
        self.assertTrue(any("Stage from Slov-Lex, the Ministry of Justice's legislative portal (LP/2026/500)"
                            in ln for ln in it["lines"]))
        self.assertEqual(it["refs"], ["LP/2026/500"])

    def test_a_promulgated_bill_is_a_law_with_its_collection_number(self):
        it = {i["key"]: i for i in self.items()}["LP/2026/326"]
        self.assertEqual(it["kind"], "law")
        self.assertIn("Collection of Laws: 301/2026 Z. z.", it["lines"])
        self.assertIn("The Národná rada's result, as Slov-Lex records it: “schválený”", it["lines"])

    def test_off_ground_and_out_of_window_rows_never_appear(self):
        keys = {it["key"] for it in self.items()}
        self.assertNotIn("LP/2026/400", keys)               # road transport: no area
        self.assertNotIn("LP/2026/200", keys)               # on our ground, but moved in August

    def test_the_notice_names_the_source_and_the_bills_at_the_narodna_rada(self):
        text = sk.notice(self.conn, TODAY)
        self.assertIn("www.nrsr.sk has refused automated reading since 20 October 2026", text)
        self.assertIn("as Slov-Lex (the Ministry of Justice's legislative portal) records them", text)
        self.assertIn("for an MP's bill, the government's opinion on it): 2.", text)
        self.assertIn("- Tlač 1254: " + FAMILY + ". The government's opinion (§ 70(2)): Proces "
                      "ukončený (the opinion round is over), since 16 October 2026 (marriage and "
                      "family)", text)
        self.assertIn("- LP/2026/200:", text)                # still before the Národná rada since August
        self.assertNotIn("LP/2026/100", text)                # a government bill whose process ended
        self.assertNotIn("LP/2026/326", text)                # promulgated: not at the Národná rada
        self.assertNotIn("LP/2026/400", text)
        self.assertIn("2 bill(s) on our ground followed on Slov-Lex", sk.notice(self.conn, TODAY, dm=True))

    def test_no_notice_on_a_store_without_slovlex_rows(self):
        self.conn.execute("DELETE FROM sk_slovlex")
        self.assertEqual(sk.notice(self.conn, TODAY), "")

    def test_a_store_without_the_table_reads_nothing(self):
        conn = sqlite3.connect(":memory:")
        self.assertEqual(sk_store.slovlex_rows(conn), [])
        self.assertEqual(sk.notice(conn, TODAY), "")

    def test_the_edition_renders_the_move_and_the_notice(self):
        text = ce.render(self.conn, sk.COUNTRY, TODAY, SINCE, directory=self.tmp)
        self.assertIn("www.nrsr.sk has refused automated reading since 20 October 2026", text)
        self.assertIn("as Slov-Lex records it", text)
        self.assertIn("Bills' stages come from Slov-Lex", text)


class SlovLexInTheTimelines(unittest.TestCase):
    def setUp(self):
        self.conn = store()

    def test_stage_and_end_from_slovlex_with_the_source_named(self):
        got = {t["key"]: t for t in cv.timelines(self.conn, "sk", TODAY)}
        fam = got["9/1254"]
        self.assertEqual(fam["stage"], "The government's opinion (§ 70(2)): Proces ukončený (the "
                                       "opinion round is over), per Slov-Lex")
        self.assertEqual(fam["stage_date"], "2026-10-16")
        self.assertFalse([e for e in fam["events"] if e[1] == "end"])   # an MP's bill never ends here
        ended = got["LP/2026/100"]
        self.assertIn(("2026-09-30", "end", "Process ended (neschválený), per Slov-Lex", None),
                      ended["events"])
        law = got["LP/2026/326"]
        self.assertIn((("2026-10-18", "end", "Promulgated: 301/2026 Z. z., per Slov-Lex", None)),
                      law["events"])
        self.assertEqual(law["url"], "https://www.slov-lex.sk/elegislativa/legislativne-procesy/SK/LP/2026/326")
        self.assertIn("LP/2026/200", got)
        self.assertNotIn("LP/2026/400", got)                 # not on our ground

    def test_rows_off_our_ground_never_join(self):
        keys = {t["key"] for t in cv.timelines(self.conn, "sk", TODAY)}
        self.assertEqual(keys, {"9/1254", "LP/2026/326", "LP/2026/200", "LP/2026/100"})


if __name__ == "__main__":
    unittest.main()
