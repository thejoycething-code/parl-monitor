"""Source the data where we are short (23 October 2026: Chris, "Try and
source the data where we are short"): the UK's written questions with the
government's answers, the questions page, and secondary legislation with its
scrutiny stages, for the countries not yet at the UK's level.

  * Scotland, Wales, Northern Ireland: SSIs, WSIs and NI Statutory Rules from
    legislation.gov.uk (src/secondary_leg_sources/_lgu.py, sp.py, sd.py,
    ni.py), shown in the UK edition's devolved section.
  * Ireland, Australia, the EU: the UK-style block in their own editions.
  * Hungary, Slovakia, the EU, Spain: questions kept in their own tables now
    reach the questions page (src/country_home.own_questions); Hungary's
    answers (src/pq_answers_hu.py); Spain's weekly questions step
    (tools/es_history.py --recent).
  * Uruguay: the pedidos de informes' answers (src/pq_answers_uy.py); the
    source's own answered marks for Uruguay, Peru and Bolivia.
"""

import datetime
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import country_home, db, digest, pq_answers, pq_answers_hu, pq_answers_uy  # noqa: E402
from src import secondary_leg as SL  # noqa: E402
from src.secondary_leg_sources import _lgu, ni as sl_ni, sd as sl_sd, sp as sl_sp  # noqa: E402

TODAY = "2026-10-23"
QUIET = lambda *a, **k: None  # noqa: E731


def store():
    return db.init_db(db.connect(":memory:"))


FEED = """<?xml version="1.0" encoding="utf-8"?><feed xmlns="http://www.w3.org/2005/Atom"
 xmlns:ukm="http://www.legislation.gov.uk/namespaces/metadata">
<entry><id>http://www.legislation.gov.uk/id/ssi/2026/150</id>
<title>The Hate Crime and Public Order (Scotland) Act 2021 (Characteristic of Sex) (Amendment and Transitional Provisions) Regulations 2026</title>
<published>2026-03-19T10:00:00+00:00</published>
<ukm:DocumentMainType Value="ScottishStatutoryInstrument"/><ukm:Year Value="2026"/><ukm:Number Value="150"/>
<ukm:CreationDate Date="2026-03-17"/><ukm:Subject Value="CRIMINAL LAW"/>
<summary>These Regulations add the characteristic of sex to the 2021 Act.</summary></entry>
<entry><id>http://www.legislation.gov.uk/id/ssi/2026/286</id>
<title>The Housing (Scotland) Act 2025 (Commencement No. 4) Regulations 2026</title>
<published>2026-10-09T08:52:29+01:00</published>
<ukm:Year Value="2026"/><ukm:Number Value="286"/><ukm:CreationDate Date="2026-10-07"/><ukm:Subject Value="HOUSING"/>
<summary>These Regulations bring into force provisions of the Housing (Scotland) Act 2025.</summary></entry>
<entry><id>http://www.legislation.gov.uk/id/ssi/2026/129</id>
<title>The Human Trafficking and Exploitation (Scotland) Act 2015 (Commencement No. 6) Regulations 2026</title>
<published>2026-03-09T10:00:00+00:00</published>
<ukm:Year Value="2026"/><ukm:Number Value="129"/><ukm:CreationDate Date="2026-03-05"/><ukm:Subject Value="CRIMINAL LAW"/>
<summary>Commencement.</summary></entry>
</feed>"""

AFFIRMATIVE = """<Legislation><ukm:Metadata><ukm:SecondaryMetadata><ukm:Year Value="2026"/><ukm:Number Value="150"/>
<ukm:Made Date="2026-03-17"/><ukm:ComingIntoForce> <ukm:DateTime Date="2027-04-05"/> </ukm:ComingIntoForce>
</ukm:SecondaryMetadata></ukm:Metadata><SecondaryPrelims><Para><Text>In accordance with section 15 a draft of
these Regulations has been laid before and approved by resolution of the Scottish Parliament.</Text></Para>
</SecondaryPrelims></Legislation>"""

NEGATIVE = """<Legislation><ukm:Metadata><ukm:Made Date="2026-03-05"/>
<ukm:Laid Date="2026-03-09" Time="00:00:00" Class="ScottishParliament"/>
<ukm:ComingIntoForce> <ukm:DateTime Date="2027-02-01" Time="00:00:00"/> </ukm:ComingIntoForce></ukm:Metadata>
<MadeDate><Text>Made</Text></MadeDate><LaidDate> <Text>Laid before the Scottish Parliament</Text>
<DateText>9th March 2026</DateText> </LaidDate></Legislation>"""

NI_DRAFT = """<Legislation><ukm:Made Date="2026-05-27"/><ukm:ComingIntoForce> <ukm:DateTime Date="2026-06-15"/>
</ukm:ComingIntoForce><LaidDraft> <Text>Laid before the Assembly in draft</Text> </LaidDraft></Legislation>"""


class Lgu:
    """legislation.gov.uk as recorded: the 2026 list, the 2025 list (empty),
    and each instrument's XML."""

    def __init__(self, items):
        self.items, self.asked = items, []

    def get_text(self, url, feed, slug, **k):
        self.asked.append(url)
        if url.endswith("data.feed?results-count=500"):
            return FEED if "/2026/" in url else "<feed></feed>"
        for key, xml in self.items.items():
            if "/{0}/made/data.xml".format(key) in url:
                return xml
        raise AssertionError("asked for " + url)


class DevolvedSecondaryLegislationTests(unittest.TestCase):
    def test_the_list_parses_title_heading_note_and_dates(self):
        got = _lgu.parse_feed(FEED)
        self.assertEqual([e["number"] for e in got], ["150", "286", "129"])
        self.assertEqual(got[0]["published"], "2026-03-19")
        self.assertEqual(got[0]["subject"], "CRIMINAL LAW")

    def test_procedure_is_the_instruments_own_words(self):
        aff = _lgu.parse_item(AFFIRMATIVE)
        self.assertTrue(aff["affirmative"])
        self.assertIn("approved by resolution of the Scottish Parliament", aff["procedure"])
        self.assertEqual((aff["made"], aff["in_force"], aff["laid"]), ("2026-03-17", "2027-04-05", []))
        neg = _lgu.parse_item(NEGATIVE)
        self.assertFalse(neg["affirmative"])
        self.assertEqual(neg["laid"], [("2026-03-09", "Scottish Parliament")])
        self.assertIn("Laid before the Scottish Parliament", neg["procedure"])
        self.assertTrue(_lgu.parse_item(NI_DRAFT)["affirmative"])

    def test_a_title_match_at_tier_2_is_ours_a_housing_order_is_not(self):
        tax = _lgu.taxonomy()
        hate, housing, _traff = _lgu.parse_feed(FEED)
        self.assertTrue(_lgu.classify(tax, hate)[0])
        self.assertEqual(_lgu.classify(tax, housing), ([], [], None))

    def test_collect_stores_steps_and_never_dates_an_annulment_deadline(self):
        conn = store()
        client = Lgu({"ssi/2026/150": AFFIRMATIVE, "ssi/2026/129": NEGATIVE})
        listed, kept, gaps = SL.collect(conn, "sp", client, TODAY, log=QUIET, mod=sl_sp)
        self.assertEqual((listed, gaps), (3, 0))
        self.assertGreaterEqual(kept, 1)
        steps = {(r[0], r[1]) for r in conn.execute(
            "SELECT step, date FROM sec_leg_steps WHERE cc='sp' AND inst_id='ssi:ssi/2026/150'")}
        self.assertIn(("made", "2026-03-17"), steps)
        self.assertIn(("in_force", "2027-04-05"), steps)
        self.assertIn(("approved", ""), steps)          # undated: the Parliament's record, not printed
        self.assertFalse(conn.execute("SELECT 1 FROM sec_leg_steps WHERE cc='sp' AND step IN "
                                      "('scrutiny_deadline', 'comment_closes')").fetchone())
        self.assertFalse(any("286" in u for u in client.asked if u.endswith("data.xml")))

    def test_the_three_legislatures_have_adapters_and_types(self):
        self.assertEqual([s.code for s in sl_sp.SOURCES + sl_sd.SOURCES + sl_ni.SOURCES], ["ssi", "wsi", "nisr"])
        self.assertTrue({"sp", "sd", "ni"} <= set(SL.countries()))
        self.assertNotIn("_lgu", SL.countries())

    def test_the_uk_editions_devolved_section_lists_them(self):
        conn = store()
        SL.collect(conn, "sp", Lgu({"ssi/2026/150": AFFIRMATIVE, "ssi/2026/129": NEGATIVE}), TODAY,
                   log=QUIET, mod=sl_sp)
        import run_weekly
        conn.row_factory = __import__("sqlite3").Row
        d = run_weekly.devolved_from_store(conn, "2026-10-26")
        self.assertTrue(d["secleg"])
        self.assertEqual(d["secleg"][0]["where"], "Holyrood")
        ed = type("E", (), {})()
        ed.devolved = d
        text = digest.render_devolved(ed)
        self.assertIn("**Secondary legislation on our ground**", text)
        self.assertIn("| Instrument | Where | Procedure | Status |", text)
        self.assertNotIn("—", text)

    def test_each_devolved_weekly_runs_the_step_on_both_runners(self):
        for cc in ("sp", "sd", "ni"):
            job = open(os.path.join(ROOT, "jobs", "{0}-weekly.sh".format(cc)), encoding="utf-8").read()
            flow = open(os.path.join(ROOT, ".github", "workflows", "{0}-weekly.yml".format(cc)),
                        encoding="utf-8").read()
            self.assertIn("bash tools/secondary_leg_step.sh {0}".format(cc), job)
            self.assertIn("bash tools/secondary_leg_step.sh {0}".format(cc), flow)


class EditionBlockTests(unittest.TestCase):
    def test_ie_au_eu_print_the_uk_style_block(self):
        import au_monitor
        import eu_monitor
        import ie_monitor
        for cc, mod in (("ie", ie_monitor), ("au", au_monitor), ("eu", eu_monitor)):
            conn = store()
            self.assertEqual(mod.secondary_leg_blocks(conn, TODAY), (), cc)
            inst = SL.instrument("x", "1", "Regulations on abortion services", "SI",
                                 [SL.step("registered", "2026-10-21")], areas=[1], procedure="negative")
            SL.store(conn, cc, [inst], TODAY)
            (block,) = mod.secondary_leg_blocks(conn, TODAY)
            self.assertIn("## Secondary legislation", block, cc)
            self.assertIn("**Moved since the last edition.** Registered 2026-10-21", block, cc)


def paper_tables(conn):
    conn.execute("INSERT INTO hu_papers (paper_key, izon, kind, type, title, status, submitted_on, submitters, "
                 "addressee, url, areas, source) VALUES ('K/389','389','K','kérdés','A családok támogatásáról',"
                 "'tárgyalása lezárva','2026-07-19','[\"Novák Előd (Mi Hazánk)\"]','miniszter',"
                 "'https://www.parlament.hu/irom43/00389/00389.pdf','[9]','wapi')")
    conn.execute("INSERT INTO hu_papers (paper_key, izon, kind, type, title, status, submitted_on, submitters, "
                 "addressee, url, areas, source) VALUES ('I/133','133','I','interpelláció','Az azonos nemű "
                 "párokról','tárgyalása lezárva','2026-06-01','[\"X Y (DK)\"]','miniszterelnök',"
                 "'https://www.parlament.hu/irom43/00133/00133.pdf','[5]','wapi')")
    conn.execute("INSERT INTO hu_papers (paper_key, izon, kind, type, title, status, submitted_on, submitters, "
                 "addressee, url, areas, source) VALUES ('K/900','900','K','kérdés','Az abortuszról',"
                 "'írásos válaszra vár','2026-10-10','[\"Z (Fidesz)\"]','miniszter',"
                 "'https://www.parlament.hu/irom43/00900/00900.pdf','[1]','wapi')")
    conn.execute("INSERT INTO hu_papers (paper_key, izon, kind, type, title, status, submitted_on, submitters, "
                 "addressee, url, areas, source) VALUES ('T/1','1','T','törvényjavaslat','Egy törvény',"
                 "'benyújtva','2026-10-10','[]','','','[1]','wapi')")
    for key, seq, date, desc, rel, speech in (
            ("K/389", 1, "2026-08-03", "kérdés írásban megválaszolva", "miniszter", None),
            ("I/133", 1, "2026-06-08", "interpelláció szóban megválaszolva", "miniszterelnök", "6/46")):
        conn.execute("INSERT INTO hu_paper_events (paper_key, seq, date, description, related, speech, source) "
                     "VALUES (?,?,?,?,?,?,'wapi')", (key, seq, date, desc, rel, speech))


class Captcha:
    def __init__(self):
        self.asked = []

    def get_bytes(self, url, *a, **k):
        self.asked.append(url)
        return b"<html><title>CAPTCHA Ellenorzes</title></html>"


class HungaryTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        paper_tables(self.conn)

    def test_the_papers_reach_the_questions_page(self):
        today = datetime.date(2026, 10, 23)
        rows = country_home.question_rows(self.conn, "hu", today, days=183)
        self.assertEqual({r["title"].split(":")[0] for r in rows},
                         {"Question K/389", "Interpellation I/133", "Question K/900"})
        by = {r["title"].split(":")[0]: r for r in rows}
        self.assertTrue(by["Question K/389"]["answered"])            # a closed paper
        self.assertFalse(by["Question K/900"]["answered"])
        self.assertEqual(by["Question K/389"]["who"], "Novák Előd (Mi Hazánk)")

    def test_how_each_was_answered_comes_from_the_record(self):
        self.assertEqual(pq_answers_hu.how_answered(pq_answers_hu.events_of(self.conn, "I/133"))[:2],
                         ("oral", "2026-06-08"))
        self.assertEqual(pq_answers_hu.answer_pdf_url("K/389"),
                         "https://www.parlament.hu/irom43/00389/00389-0001.pdf")
        self.assertEqual(pq_answers_hu.own_number("Iromány száma: K/389/1.\nBudapest"), ("K", "389", "1"))

    def test_the_reader_offline_paths_and_a_captcha_is_a_gap(self):
        client = Captcha()
        r = pq_answers_hu.HungaryPQReader(client, self.conn)
        rows = {row["key"]: row for row in r.candidates(self.conn)}
        self.assertEqual(set(rows), {"K/389", "I/133", "K/900"})
        oral = r.fetch(rows["I/133"])
        self.assertEqual((oral.status, oral.answered, oral.answer_text), ("answered", "2026-06-08", None))
        self.assertEqual(r.fetch(rows["K/900"]).status, "unanswered")
        written = r.fetch(rows["K/389"])
        self.assertEqual(written.status, "unreadable")
        self.assertIn("a CAPTCHA page", written.reason)
        self.assertEqual(client.asked, ["https://www.parlament.hu/irom43/00389/00389-0001.pdf"])

    def test_the_answer_body_drops_the_header(self):
        body = pq_answers_hu.answer_body("Iromány száma: K/389/1.\nBenyújtás dátuma: 2026-08-03\n"
                                         "Tisztelt Képviselő Úr!\nA kérdésére a következőket válaszolom.")
        self.assertTrue(body.startswith("Tisztelt Képviselő Úr!"))


class OwnTablesTests(unittest.TestCase):
    def test_sk_eu_es_rows(self):
        conn = store()
        conn.execute("INSERT INTO sk_interpellations (int_id, term, subject, questioner, addressee, state, "
                     "submitted, answered, areas) VALUES (4016, 9, 'vo veci párov rovnakého pohlavia', "
                     "'Plaváková, Lucia', 'minister spravodlivosti SR', 'Uzavretá', '2026-08-13', "
                     "'2026-09-17', '[5]')")
        conn.execute("INSERT INTO eu_pqs (identifier, date, title, asker, areas, first_seen, last_seen) VALUES "
                     "('E-10-2026-004169', '2026-10-14', 'Surrogacy abroad', '256945', '[13]', ?, ?)",
                     (TODAY, TODAY))
        conn.execute("INSERT INTO eu_meps (person_id, name, first_seen, last_seen) VALUES "
                     "('256945', 'A Member', ?, ?)", (TODAY, TODAY))
        conn.execute("INSERT INTO es_hist_questions (question_key, legislature, expediente, date, title, asker, "
                     "status, areas) VALUES ('XV/184/044850', 'XV', '184/044850', '2026-10-03', "
                     "'Previsiones acerca de derogar la ley mordaza', 'A (GP)<br />B (GP)', NULL, '[7]')")
        today = datetime.date(2026, 10, 23)
        sk = country_home.question_rows(conn, "sk", today, days=183)
        self.assertEqual((len(sk), sk[0]["answered"]), (1, True))
        eu = country_home.question_rows(conn, "eu", today, days=183)
        self.assertEqual((eu[0]["who"], eu[0]["answered"]), ("A Member", False))
        self.assertIn("E-10-2026-004169_EN.html", eu[0]["url"])
        es = country_home.question_rows(conn, "es", today, days=183)
        self.assertEqual((es[0]["who"], es[0]["answered"]), ("A (GP); B (GP)", False))


class SpainRecentTests(unittest.TestCase):
    def test_reads_newest_pages_until_a_whole_page_is_before_the_cut(self):
        import es_history

        def page(n, days):
            return {"iniciativas_encontradas": "44849", "lista_iniciativas": {
                str(i): {"id_iniciativa": "184/0{0}{1:04d}".format(n, i), "titulo": "Sobre el aborto" if i == 1
                         else "Sobre carreteras", "autor": "X (GP)", "fecha_presentado": d}
                for i, d in enumerate(days, 1)}}

        pages = [page(1, ["05/10/2026", "01/09/2026"]), page(2, ["20/09/2026", "02/10/2026"]),
                 page(3, ["01/08/2026", "02/08/2026"]), page(4, ["01/07/2026"])]

        class Search:
            asked = []

            def post(self, url, fields, slug):
                Search.asked.append(int(fields["_iniciativas_paginaActual"]))
                return pages[Search.asked[-1] - 1]

        conn = store()
        tax = __import__("src.filter", fromlist=["x"]).load_taxonomy(es_history.TAXONOMY_ES, country="es")
        n, kept, gaps, done = es_history.recent_questions(conn, Search(), tax, 15, "2026-09-15", TODAY, 60,
                                                          log=QUIET)
        # page 3 is wholly before the cut: read, nothing kept from it, and the
        # walk stops there; the two questions on abortion after the cut are kept
        self.assertEqual((Search.asked, kept, gaps, done), ([1, 2, 3], 2, 0, True))
        self.assertFalse(conn.execute("SELECT 1 FROM es_hist_reads").fetchone())   # no page marks
        job = open(os.path.join(ROOT, "jobs", "es-weekly.sh"), encoding="utf-8").read()
        self.assertIn("tools/es_history.py --questions --legislature 15 --recent 35", job)


class NoNet:
    def get_bytes(self, url, *a, **k):
        raise AssertionError("asked for " + url)


class UruguayTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        for key, estado, resp in (("L50/06701", "CONTESTADO", None), ("L50/07246", "SIN CONTESTAR", None),
                                  ("L50/05677", "CONTESTADO", "https://elsewhere.example/x.pdf")):
            self.conn.execute(
                "INSERT INTO uy_questions (question_key, chamber, legislature, date, organismo, autores, tema, "
                "estado, url_oficio, url_respuesta, areas) VALUES (?, 'representantes', '50', '2026-08-12', "
                "'MINISTERIO DE SALUD PÚBLICA', 'Nicolle Salle', 'ABORTO', ?, 'https://o/1.pdf', ?, '[1]')",
                (key, estado, resp))

    def test_status_from_the_open_data_and_the_host_check(self):
        r = pq_answers_uy.UruguayReader(NoNet())
        rows = {row["key"]: row for row in r.candidates(self.conn)}
        self.assertEqual(r.fetch(rows["L50/07246"]).status, "unanswered")
        no_pdf = r.fetch(rows["L50/06701"])
        self.assertEqual((no_pdf.status, no_pdf.answer_text), ("answered", None))
        self.assertEqual(r.fetch(rows["L50/05677"]).status, "unreadable")

    def test_the_reply_date_and_the_page_mark(self):
        self.assertEqual(pq_answers_uy.reply_date("Montevideo, 18 de agosto de 2026\nDe mi"), "2026-08-18")
        self.assertEqual(pq_answers_uy.reply_date("Montevideo, 3 de setiembre de 2026"), "2026-09-03")
        rows = country_home.latam_questions(self.conn, "uy", "2026-04-23", TODAY)
        self.assertEqual(sorted(r["recorded"] for r in rows), [False, True, True])
        qs = country_home.question_rows(self.conn, "latam", datetime.date(2026, 10, 23), days=183)
        self.assertEqual(sum(1 for q in qs if q["answered"]), 2)

    def test_wired_into_the_weekly(self):
        job = open(os.path.join(ROOT, "jobs", "uy-weekly.sh"), encoding="utf-8").read()
        self.assertIn("tools/pq_answers.py --cc uy", job)


if __name__ == "__main__":
    unittest.main()
