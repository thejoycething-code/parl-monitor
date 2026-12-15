"""tools/prov_bill_facts.py: stages and sponsors for bills that had none."""

import json
import os
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import prov_bill_facts as pbf  # noqa: E402
from src import db, prov_names as pn, prov_store as ps  # noqa: E402
from src.ingest import prov_bc, prov_mb, prov_qc, prov_nl, prov_sk  # noqa: E402

PAD = " " * 70
# Rows as pdf_rows gives them for the 27-3 and 26-3 charts (read 15 December 2026).
OLD = [[
    (11579, [(0, 14997, "October 08, 2014" + PAD + "Page 1 of 6")]),
    (11082, [(10298, 11126, "2014-03-12")]),
    (10842, [(120, 390, "105"), (840, 10879, "*" + PAD + "IAJ"), (1200, 1821, " Appeals"),
             (1236, 5257, " Act" + PAD + "Wyant"), (6351, 7179, "2013-10-31"), (9231, 10059, "2014-03-04"),
             (12231, 13059, "2014-03-12"), (13191, 14019, "2014-03-12"), (14548, 14656, "P")]),
    (10782, [(120, 378, "115"), (840, 10879, "*" + PAD + "IAJ"), (4800, 6771, "Wyant" + PAD[:24] + "2013-"),
             (6357, 6759, "11-07"), (9231, 10059, "2014-03-05")]),
    (7914, [(120, 390, "100"), (840, 903, "*"), (1200, 3919, "The Doukhobors of Canada C.C.U.B. "),
            (4800, 5358, "Duncan"), (6351, 7179, "2009-10-27"), (7311, 8139, "2009-10-27")]),
    (5529, [(120, 300, "97"), (1200, 5502, "The Agri-Food Amendment Act, 2009" + PAD[:20] + "Bjornerud"),
            (6351, 7179, "2009-10-27")]),
    (5000, [(120, 300, "96"), (4800, 5000, "ff"), (6351, 7179, "2009-10-27")]),
    (4354, [(120, 399, "No."), (4800, 5456, "Member")]),
]]


class OldChart(unittest.TestCase):
    def test_dates_and_sponsor_are_read_from_their_own_columns(self):
        b = {x["number"]: x for x in prov_sk.parse_old_progress(OLD)}
        self.assertEqual(sorted(b), ["100", "105", "115", "96", "97"])
        self.assertEqual(b["105"]["member"], "Wyant")
        self.assertEqual(b["105"]["stages"], {"First Reading": "2013-10-31", "Second Reading": "2014-03-04",
                                              "Third Reading": "2014-03-12", "Royal Assent": "2014-03-12"})
        self.assertEqual((b["115"]["member"], b["115"]["stages"]["First Reading"]), ("Wyant", "2013-11-07"))
        self.assertEqual(b["100"]["stages"], {"First Reading": "2009-10-27"})   # the Crown column is not a reading
        self.assertEqual(b["97"]["member"], "Bjornerud")
        self.assertEqual(b["96"]["member"], "")

    def test_the_charts_are_found_by_their_session(self):
        html = ('<a href="/media/obro0uvn/progress-of-bills.pdf">Progress of Bills</a>'
                '<a href="/media/1115/progress-of-bills-2013-2014.pdf">3rd Session 27th Legislature</a>')
        self.assertEqual(list(prov_sk.older_charts(html)), ["27-3"])


class Fill(unittest.TestCase):
    def setUp(self):
        self.conn = db.init_db(db.connect(":memory:"))

    def test_only_empty_fields_are_filled_and_no_bill_is_added(self):
        key = ps.bill_key("sk", 27, 3, "105")
        ps.store_bill(self.conn, {"bill_key": key, "prov": "sk", "legislature": 27, "session": 3, "number": "105",
                                  "title_en": "The Informal Public Appeals Act", "sponsor": "Gordon Wyant",
                                  "areas": ["1"]})
        rec = {"sponsor": "Wyant", "stages": [{"stage": "First Reading", "date": "2013-10-31"}],
               "page_url": "https://x/105.pdf"}
        self.assertTrue(pbf.fill(self.conn, key, rec))
        row = self.conn.execute("SELECT sponsor, stages, page_url, areas FROM prov_bills").fetchone()
        self.assertEqual((row[0], row[2], json.loads(row[3])), ("Gordon Wyant", "https://x/105.pdf", ["1"]))
        self.assertEqual(json.loads(row[1])[0]["date"], "2013-10-31")
        self.assertFalse(pbf.fill(self.conn, key, dict(rec, stages=[{"stage": "First Reading", "date": "2000-01-01"}])))
        self.assertFalse(pbf.fill(self.conn, ps.bill_key("sk", 27, 3, "999"), rec))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM prov_bills").fetchone()[0], 1)

    def test_first_readings_are_checked_against_the_sessions_own_sitting_days(self):
        ps.store_sitting(self.conn, "sk", "sk-27-3-2013-10-31", "2013-10-31", "u")
        ps.store_sitting(self.conn, "sk", "sk-27-2-2012-10-25", "2012-10-25", "u")
        recs = [{"stages": [{"stage": "First Reading", "date": d}]} for d in ("2013-10-31", "2013-11-02", "2012-10-25")]
        self.assertEqual(pbf.on_sitting_days(self.conn, "27-3", recs), (1, 2))   # none before the first stored day


class Texts(unittest.TestCase):
    def test_a_title_cut_short_is_the_same_bill_and_another_bill_is_not(self):
        self.assertTrue(pbf.same_title("The Automobile Accident Insurance",
                                       "The Automobile Accident Insurance (Benefits) Amendment Act, 2016"))
        self.assertTrue(pbf.same_title("The Appropriation Act, 2024 (No. 2) be introduced and read the first time",
                                       "The Appropriation Act, 2024 (No. 2)"))
        self.assertFalse(pbf.same_title("The Tobacco Tax Amendment Act, 2017", "The Income Tax Amendment Act, 2017"))
        self.assertFalse(pbf.same_title("", "The Legislation Act"))

    def test_a_published_text_of_another_bill_is_not_read(self):
        conn = db.init_db(db.connect(":memory:"))
        ctx = mock.Mock(conn=conn, dry_run=False)
        ctx.stop.return_value = False
        key = ps.bill_key("sk", 28, 1, "57")
        ps.store_bill(conn, {"bill_key": key, "prov": "sk", "legislature": 28, "session": 1, "number": "57",
                             "title_en": "The Tobacco Tax Amendment Act, 2017",
                             "stages": [{"stage": "First Reading", "date": "2017-03-22"}]})
        pubs = mock.Mock()
        with mock.patch.object(prov_sk, "Publications", return_value=pubs), \
                mock.patch.object(prov_sk, "text_source", return_value=(9, "bill", "Bill 57 (2017)")), \
                mock.patch.object(prov_sk, "assembly_text", return_value=(None, None)), \
                mock.patch.object(prov_sk, "read_text", return_value=("https://x/9.pdf", "An abortion clinic")):
            pubs.bill.return_value = [{"product_id": 9, "title_en": "The Income Tax Amendment Act, 2017"}]
            self.assertEqual(pbf.run_texts(ctx, "sk"), 0)
            pubs.bill.return_value = [{"product_id": 9, "title_en": "The Tobacco Tax Amendment Act, 2017"}]
            self.assertEqual(pbf.run_texts(ctx, "sk"), 1)
        row = conn.execute("SELECT text_read, text_url, title_en, stages FROM prov_bills").fetchone()
        self.assertEqual((row[0], row[1], row[2]), (1, "https://x/9.pdf", "The Tobacco Tax Amendment Act, 2017"))
        self.assertIn("2017-03-22", row[3])

    def test_a_bill_the_catalogue_lacks_is_read_from_the_assemblys_server(self):
        conn = db.init_db(db.connect(":memory:"))
        ctx = mock.Mock(conn=conn, dry_run=False)
        ctx.stop.return_value = False
        ps.store_bill(conn, {"bill_key": ps.bill_key("sk", 30, 3, "73"), "prov": "sk", "legislature": 30, "session": 3,
                             "number": "73", "title_en": "The Medical Assistance in Dying Additional Safeguards Act"})
        ctx.bytes_if_there.return_value = b"%PDF-"
        with mock.patch.object(prov_sk, "Publications"), mock.patch.object(prov_sk, "pdf_text") as text:
            text.return_value = "BILL No. 731 An Act about something else"
            self.assertEqual(pbf.run_texts(ctx, "sk"), 0)
            text.return_value = "BILL  No. 73 An Act respecting medical assistance in dying"
            self.assertEqual(pbf.run_texts(ctx, "sk"), 1)
        self.assertEqual(conn.execute("SELECT text_read, text_url FROM prov_bills").fetchone()[:],
                         (1, "https://docs.legassembly.sk.ca/legdocs/Bills/30L3S/Bill30-73.pdf"))


class Covers(unittest.TestCase):
    def test_the_member_a_newfoundland_bill_names(self):
        dots = "Royal Assent" + "." * 40
        for body, want in (
                ("\nHONOURABLE\nTHOMAS W. MARSHALL, Q.C.\nMinister\nof Finance\nOrdered\nto be printed", "THOMAS W. MARSHALL"),
                ("\nHONOURABLE KATHY DUNDERDALE\nDeputy Premier\nOrdered\nto be printed", "KATHY DUNDERDALE"),
                (" June 2, 2009\nHONOURABLE SHERRY GAMBIN-WALSH\nMinister\nof Service NL\nOrdered to be printed",
                 "SHERRY GAMBIN-WALSH"),
                ("\nMR. JAMES DINN\nMember for St. John's Centre\nOrdered to be printed", "JAMES DINN"),
                ("\nHONOURABLE A. ONE, Minister\nHONOURABLE B. TWO, Minister\nOrdered to be printed", None),
                ("\nMinister of Finance\nOrdered to be printed", None)):
            self.assertEqual(prov_nl.cover_sponsor(dots + body), want)
        self.assertIsNone(prov_nl.cover_sponsor("HONOURABLE KATHY DUNDERDALE"))


class ReviewedSponsors(unittest.TestCase):
    def test_a_reviewed_name_links_only_in_its_legislatures(self):
        conn = db.init_db(db.connect(":memory:"))
        for key, name, sur, given in (("norm-miller", "Norm Miller", "Miller", "Norm"),
                                      ("paul-miller", "Paul Miller", "Miller", "Paul")):
            conn.execute("INSERT INTO prov_members (prov, member_key, name, surname, given) VALUES ('on',?,?,?,?)",
                         (key, name, sur, given))
            for leg in (41, 42):
                conn.execute("INSERT INTO prov_member_terms (prov, member_key, legislature, source) "
                             "VALUES ('on',?,?,'hansard-cover')", (key, leg))
        for leg in (41, 42):
            ps.store_bill(conn, {"bill_key": ps.bill_key("on", leg, 1, "58"), "prov": "on", "legislature": leg,
                                 "session": 1, "number": "58", "title_en": "x", "sponsor": "Miller, Norman"})
        pn.link_sponsors(conn, "on", log=lambda *_: None)
        self.assertEqual([r[0] for r in conn.execute("SELECT sponsor_key FROM prov_bills ORDER BY legislature")],
                         ["norm-miller", None])

    def test_a_footnote_mark_is_not_part_of_the_name(self):
        self.assertEqual(pn.sponsor_label("McPhee 2"), "McPhee")


HEAD = [(493, [(26, 41, "Bill "), (206, 240, "Sponsor"), (314, 320, "2"), (269, 274, "1"), (359, 400, "Committee/"),
               (431, 470, "Amended"), (530, 580, "Concurrence "), (593, 640, "Royal Assent"), (656, 660, "In")]),
        (484, [(26, 42, "No."), (269, 300, "Reading"), (314, 345, "Reading"), (359, 395, "Reported"),
               (481, 505, "Stage "), (530, 551, "and 3"), (656, 680, "Effect")])]
# Rows as pdf_rows gives them for the 42-4 and 40-4 charts (read 15 December 2026), moved to one set of columns.
CHART = [HEAD + [
    (424, [(26, 30, "1"), (58, 188, "An Act respecting the Administration of "), (269, 291, "Nov. 2"), (291, 295, "5"),
           (295, 315, ", 2021"), (359, 415, "FORMAL BILL ")]),
    (387, [(26, 30, "2"), (58, 195, "The Public Services Sustainability Repeal "), (206, 238, "Hon. Mr. "),
           (269, 310, "Nov. 25, 2021"), (314, 342, "Apr. 26, "), (359, 381, "Justice"), (431, 440, "No"), (481, 490, "No"),
           (530, 570, "June 1, 2022"), (593, 633, "June 1, 2022"), (662, 673, "RA")]),
    (378, [(58, 198, "Act/Loi abrogeant"), (206, 236, "HELWER "), (314, 330, "2022"), (359, 405, "May 17, 2022")]),
    (300, [(26, 206, "26" + " " * 22 + "The Child and Family Services Amendment"), (269, 310, "May 19, 2022"),
           (314, 350, "NOT PROCEEDED WITH")]),
    (200, [(26, 30, "27"), (269, 310, "May 20, 2022"), (314, 350, "May 2, 2022")]),
    (150, [(26, 34, "201"), (269, 290, "Nov. 30, ")])],
    [(484, [(269, 285, "2021")]), (410, [(28, 40, "KEY:"), (59, 65, "RA")]), (400, [(26, 30, "9"), (269, 300, "May 1, 2022")])]]


class ManitobaChart(unittest.TestCase):
    def test_the_dates_are_read_from_their_own_columns(self):
        got, problems = prov_mb.parse_status_chart(CHART)
        self.assertEqual(sorted(got), ["1", "2", "201", "26"])
        self.assertEqual(got["1"], {"First Reading": "2021-11-25"})
        self.assertEqual(got["2"], {"First Reading": "2021-11-25", "Second Reading": "2022-04-26",
                                    "Committee Report": "2022-05-17", "Third Reading": "2022-06-01",
                                    "Royal Assent": "2022-06-01"})
        self.assertEqual(got["26"], {"First Reading": "2022-05-19"})     # its cells drawn as one fragment
        self.assertEqual(got["201"], {"First Reading": "2021-11-30"})    # its date's year is over the page
        self.assertEqual(len(problems), 1)                                 # 27 runs backwards: left out, and said
        self.assertIn("bill 27", problems[0])

    def test_a_chart_without_its_heads_is_a_problem_and_nothing_is_read(self):
        self.assertEqual(prov_mb.parse_status_chart([CHART[0][2:]]), ({}, ["page 1: the column heads were not found"]))

    def test_the_english_chart_is_the_one_linked(self):
        html = '<a href="/x/billstatus.fr.pdf">F</a> <a href="//manitoba.ca/legislature/business/billstatus.pdf">E</a>'
        self.assertEqual(prov_mb.status_link(html, "https://web2.gov.mb.ca/bills/43-4/index.php"),
                         "https://manitoba.ca/legislature/business/billstatus.pdf")

    def test_only_the_sessions_own_stored_bills_are_dated(self):
        conn = db.init_db(db.connect(":memory:"))
        ctx = mock.Mock(conn=conn)
        for sess, number in ((4, "2"), (5, "2")):
            ps.store_bill(conn, {"bill_key": ps.bill_key("mb", 42, sess, number), "prov": "mb", "legislature": 42,
                                 "session": sess, "number": number, "title_en": "x", "areas": ["1"]})
        with mock.patch.object(prov_mb, "pdf_rows", return_value=CHART):
            n = prov_mb.store_status(ctx, 42, 4, '<a href="billstatus.en.pdf">', "https://web2.gov.mb.ca/bills/42-4/index.php")
        self.assertEqual(n, 1)
        rows = conn.execute("SELECT stages, latest_stage, royal_assent, areas FROM prov_bills ORDER BY session").fetchall()
        self.assertEqual((rows[0][1], rows[0][2], json.loads(rows[0][3])), ("Royal Assent", "2022-06-01", ["1"]))
        self.assertIn(rows[1][0], (None, "[]"))


class BritishColumbiaFirstReadings(unittest.TestCase):
    BILL = {"billNumber": 209, "title": "Greenwashing Act", "billTypeId": 2, "firstReading": None, "secondReading": None,
            "files": {"nodes": [{"readingTypeId": 1, "readingDate": "2024-04-09", "path": "/ldp/42nd5th/1st_read/m209-1.htm"}]}}

    def test_the_date_beside_the_first_reading_text_is_the_first_reading(self):
        self.assertEqual(prov_bc.bill_stages(self.BILL), [{"stage": "First Reading", "date": "2024-04-09"}])
        self.assertEqual(prov_bc.bill_stages(dict(self.BILL, firstReading="2024-04-08")),
                         [{"stage": "First Reading", "date": "2024-04-08"}])
        self.assertEqual(prov_bc.bill_stages({}), [])

    def test_a_bill_is_matched_on_its_number_and_its_title(self):
        conn = db.init_db(db.connect(":memory:"))
        for number, title in (("M209", "Greenwashing Act"), ("M210", "Another Act")):
            ps.store_bill(conn, {"bill_key": ps.bill_key("bc", 42, 5, number), "prov": "bc", "legislature": 42, "session": 5,
                                 "number": number, "title_en": title, "page_url": "https://x/172"})
        other = dict(self.BILL, billNumber=210)      # M210 under another session's title
        ctx = mock.Mock(conn=conn, dry_run=False, stop=lambda: False, text=lambda *a: json.dumps([self.BILL, other]))
        self.assertEqual(pbf.run_bc(ctx), 1)
        self.assertEqual([r[0] for r in conn.execute("SELECT latest_stage FROM prov_bills ORDER BY number")],
                         ["First Reading", None])


QC_PAGE = """<h2>Étapes de cheminement</h2><h3>Présentation</h3><ul>
<li><a href='https://www.assnat.qc.ca/Media/Process.aspx?MediaId=ANQ.Vigie.Bll.DocumentGenerique_219695&amp;process=Default'>
 Le rapport de la directrice de la législation sur le projet de loi d’intérêt privé n° 204 (PDF, 358 Ko)</a></li>
<li><a href='https://www.assnat.qc.ca/Media/Process.aspx?MediaId=ANQ.Vigie.Bll.DocumentGenerique_219327&amp;process=Default'>
 Loi concernant la Ville de Gatineau (PDF, 245 Ko)</a></li></ul>En complément"""
QC_COVER = ("Projet de loi n o 204 (Privé) Loi concernant la Ville de Gatineau Présentation Présenté par M. Mathieu Lévesque\n"
            "Député de Chapleau Éditeur officiel du Québec 2026")


class QuebecPrivateBills(unittest.TestCase):
    def test_the_bill_is_read_not_the_directors_report(self):
        page = prov_qc.parse_bill_page(QC_PAGE)
        self.assertIn("219327", page["text_url"])
        self.assertEqual(len(page["stages"][0]["docs"]), 2)
        self.assertIsNone(prov_qc.parse_bill_page(QC_PAGE.split("<li><a")[0] + "<li><a" + QC_PAGE.split("<li><a")[1]
                                                  + "En complément")["text_url"])

    def test_the_cover_names_the_sponsor(self):
        self.assertEqual(prov_qc.cover_sponsor(QC_COVER), "Mathieu Lévesque")
        self.assertEqual(prov_qc.cover_sponsor("Présenté par Madame Méganne Perry Mélançon Députée de Gaspé"),
                         "Méganne Perry Mélançon")
        self.assertIsNone(prov_qc.cover_sponsor("Présenté par M. A B Député de C Présenté par M. D E Député de F"))
        self.assertIsNone(prov_qc.cover_sponsor("Monsieur le Président, Conformément aux Règles"))

    def test_the_stored_letter_is_replaced(self):
        conn = db.init_db(db.connect(":memory:"))
        ps.store_bill(conn, {"bill_key": "qc-43-2/204", "prov": "qc", "legislature": 43, "session": 2, "number": "204",
                             "title_fr": "Loi concernant la Ville de Gatineau", "page_url": "https://x/204", "text_read": 1,
                             "text_url": "https://x/Process.aspx?MediaId=ANQ.Vigie.Bll.DocumentGenerique_219695"})
        ctx = mock.Mock(conn=conn, dry_run=False, stop=lambda: False, text=lambda *a: QC_PAGE, bytes=lambda *a: b"pdf")
        with mock.patch.object(pbf, "pdf_text", return_value=QC_COVER):
            self.assertEqual(pbf.run_qc(ctx), 1)
        row = conn.execute("SELECT sponsor, text_url, text_read FROM prov_bills").fetchone()
        self.assertEqual((row[0], row[2]), ("Mathieu Lévesque", 1))
        self.assertIn("219327", row[1])


if __name__ == "__main__":
    unittest.main()
