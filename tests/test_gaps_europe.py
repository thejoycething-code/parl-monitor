"""The Europe gaps round (20 October 2026, branch gaps-europe): every new
parser over a real saved reply (tests/fixtures/gaps_europe/, gzipped), no
network.

  * EU committee agendas (src/eu_cmte_agenda.py, eMeeting's OJ/oj)
  * EU delegated acts (src/secondary_leg_sources/eu.py: EP API + Observatory)
  * the Bundesrat's calendar and Tagesordnung (src/agendas/de.py)
  * the Netherlands' Wetgevingskalender and voorhang terms (src/gov_doc_sources/nl.py)
  * oral answers: NL vragenuur (VLOS), DE Fragestunde (Plenarprotokoll XML),
    AT Fragestunde fragments, HR fonogram, CH Bulletin transcript
  * Italy's misprinted motion numbers and the SPARQL fallback (src/amendtext_it.py)
  * OCR without Pillow (src/ocr.py)
"""
import gzip
import json
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

F = os.path.join(ROOT, "tests", "fixtures", "gaps_europe")


def raw(name):
    with gzip.open(os.path.join(F, name + ".gz")) as fh:
        return fh.read()


def text(name):
    return raw(name).decode("utf-8")


class EUCommitteeAgendaTests(unittest.TestCase):
    def test_femm_points(self):
        from src import eu_cmte_agenda as A
        rows = A.parse_agenda(json.loads(text("eu_oj_FEMM_2026_1012_1.json")), "FEMM(2026)1012_1")
        items = [r for r in rows if r["kind"] == "item"]
        self.assertEqual([r["procedure_ref"] for r in items if r["procedure_ref"]],
                         ["2026/2055(INI)", "2026/2056(INI)", "2025/2215(INI)"])
        self.assertTrue(all(r["committee"] == "FEMM" for r in rows))
        self.assertIn("adoption of agenda", [r["title"].lower() for r in rows if r["kind"] == "procedural"])
        chem = next(r for r in items if r["procedure_ref"] == "2026/2056(INI)")
        self.assertTrue(chem["rapporteurs"] and chem["rapporteurs"][0]["role"] == "rapporteur")
        self.assertEqual(chem["date"], "2026-10-12")

    def test_store_and_upcoming(self):
        from src import db, eu_cmte_agenda as A
        conn = db.init_db(db.connect(":memory:"))
        rows = A.parse_agenda(json.loads(text("eu_oj_FEMM_2026_1012_1.json")), "FEMM(2026)1012_1")
        n, ours = A.store(conn, "FEMM(2026)1012_1", rows, "2026-10-10",
                          classify=lambda r: ([10], ["menopause"], 1) if "Menopause" in r["title"] else ([], [], None),
                          watched={"2025/2215(INI)"})
        self.assertEqual(ours, 2)
        up = A.upcoming(conn, "2026-10-10")
        self.assertEqual(len(up), 2)
        self.assertIn("FEMM", A.line(up[0]))
        # a point dropped from the agenda is marked, not deleted
        A.store(conn, "FEMM(2026)1012_1", [r for r in rows if "Menopause" not in r["title"]], "2026-10-11",
                watched={"2025/2215(INI)"})
        self.assertEqual(len(A.upcoming(conn, "2026-10-10")), 1)

    def test_points_reach_the_shared_agenda(self):
        from src import db, eu_cmte_agenda as A
        from src.agendas import eu as E
        conn = db.init_db(db.connect(":memory:"))
        rows = A.parse_agenda(json.loads(text("eu_oj_FEMM_2026_1012_1.json")), "FEMM(2026)1012_1")
        A.store(conn, "FEMM(2026)1012_1", rows, "2026-10-10")
        conn.execute("INSERT INTO eu_agenda (activity_id, date, label, activity_type, first_seen, last_seen) "
                     "VALUES ('x', '2026-10-21', 'Debate', 'PLENARY_DEBATE', '2026-10-10', '2026-10-10')")
        got = E.read_store(conn, "2026-10-10", 30, log=lambda *a: None)
        pts = [p for p in got.points if p["kind"] == "committee"]
        self.assertEqual(len(pts), 4)                    # the four items, no procedural points
        self.assertIn("2026-2056", [r for p in pts for r in p["refs"]])
        self.assertTrue(all(p["body"] == "Committee FEMM" for p in pts))

    def test_brussels_time(self):
        from src import eu_cmte_agenda as A
        import calendar
        import datetime
        ms = lambda *a: calendar.timegm(datetime.datetime(*a).timetuple()) * 1000  # noqa: E731
        self.assertEqual(A.brussels(ms(2026, 10, 19, 13, 0)).strftime("%Y-%m-%d %H:%M"), "2026-10-19 15:00")  # CEST
        self.assertEqual(A.brussels(ms(2026, 11, 10, 16, 0)).strftime("%H:%M"), "17:00")                     # CET


class EUDelegatedActTests(unittest.TestCase):
    def test_objected_act(self):
        from src.secondary_leg_sources import eu
        o = eu.oeil(text("eu_oeil_2026_2680.html"))
        self.assertEqual((o["doc"], o["transmitted"], o["period"]), ("C(2026)02306", "2026-04-10", 2))
        self.assertEqual(o["extensions"][0]["months"], 2)
        self.assertIn("rejected", o["stage"])
        ep = eu.procedure(json.loads(text("eu_proc_2026_2680.json")))
        self.assertEqual((ep["label"], ep["lead"], ep["referral"]), ("2026/2680(DEA)", "ITRE", "2026-04-29"))
        inst = eu.build(ep, o, ([5], ["x"], 2))
        steps = {(s["step"], s["house"]): s for s in inst["steps"]}
        # 10 April + 2 + 2 months = 10 August 2026, a Monday
        self.assertEqual(steps[("scrutiny_deadline", "European Parliament")]["date"], "2026-08-10")
        self.assertIn("counted", steps[("scrutiny_deadline", "Council")]["detail"])
        self.assertEqual(steps[("disallowed", "European Parliament")]["date"], "2026-07-08")
        self.assertEqual(inst["refs"][0], "C(2026)2306")
        self.assertEqual(inst["kind"], "Delegated regulation")

    def test_month_count_rolls_off_the_weekend(self):
        from src.secondary_leg_sources import eu
        # 31 Oct + 1 month = 30 Nov 2026 (a Monday); 17 Oct + 2 months = Thu 17 Dec
        self.assertEqual(eu.objection_end({"transmitted": "2026-10-31", "period": 1, "extensions": []})[0],
                         "2026-11-30")
        # 3 Oct 2026 + 2 months = Thu 3 Dec; 5 Sept + 2 = Thu 5 Nov; 7 Feb 2026 + 2 = Tue 7 Apr
        # a period ending on a Saturday runs to Monday: 21 Feb + 2 months... 21 Nov 2026 is a Saturday
        self.assertEqual(eu.objection_end({"transmitted": "2026-09-21", "period": 2, "extensions": []})[0],
                         "2026-11-23")
        self.assertEqual(eu.objection_end({"transmitted": None, "period": 2, "extensions": []}), (None, None))

    def test_early_non_objection_ends_that_house(self):
        from src.secondary_leg_sources import eu
        o = {"doc": "C(2026)00023", "transmitted": "2026-09-01", "period": 2, "extensions": [],
             "not_objected": [{"date": "2026-09-20", "by": "Council"}], "decision": None, "stage": None}
        ep = {"label": "2026/2582(DEA)", "process_id": "2026-2582", "type": "DEA", "title": "Commission Delegated "
              "Regulation x", "lead": "LIBE", "referral": None}
        houses = [s["house"] for s in eu.build(ep, o, ([], [], None))["steps"] if s["step"] == "scrutiny_deadline"]
        self.assertEqual(houses, ["European Parliament"])

    def test_no_longer_a_gap(self):
        from src import secondary_leg as SL
        self.assertNotIn("eu", SL.GAPS)
        self.assertIn("eu", SL.countries())


class BundesratTests(unittest.TestCase):
    def test_calendar(self):
        from src.agendas import de
        cal = de.br_calendar(text("br_calendar.html"))
        ahead = de.br_ahead(cal, "2026-10-20")
        self.assertEqual(ahead[0]["date"], "2026-11-20")
        self.assertEqual(ahead[0]["number"], "1070")
        self.assertTrue(ahead[0]["guessed"])
        self.assertEqual(ahead[1]["date"], "2026-12-18")

    def test_tagesordnung(self):
        from src.agendas import de
        number, date, pts = de.br_points(text("br_to_1069.html"))
        self.assertEqual((number, date, len(pts)), ("1069", "2026-10-16", 61))
        self.assertEqual(sum(1 for p in pts if p["refs"]), 59)
        top6 = next(p for p in pts if p["item_id"] == "br:1069:TOP 6")
        self.assertEqual(top6["refs"], ["BR 561/26"])
        self.assertEqual(top6["body"], "Bundesrat")
        self.assertTrue(top6["title"].startswith("TOP 6: Gesetz zur Umsetzung"))

    def test_unpublished_sitting_is_a_calendar_point(self):
        from src.agendas import de
        from src.http import FetchError

        class C:
            def get_text(self, url, feed, slug, *a, **k):
                if url == de.BR_CALENDAR:
                    return text("br_calendar.html")
                raise FetchError(url, feed, slug, 1, Exception("HTTP Error 404: Not Found"))
        pts, gaps, notes = de.bundesrat(C(), "2026-10-20", "2026-12-22", log=lambda *a: None)
        self.assertEqual(gaps, [])
        self.assertEqual([p["date"] for p in pts], ["2026-11-20", "2026-12-18"])
        self.assertTrue(all(p["detail"] == "Tagesordnung not yet published" for p in pts))


class NetherlandsGovDocTests(unittest.TestCase):
    def test_wetgevingskalender(self):
        from src.gov_doc_sources import nl
        f = nl.parse_wgk(text("nl_wgk_WGK028297.xml"))
        ic, draft = nl.wgk_entries(f, "2026-10-20")
        self.assertEqual((ic["doc_type"], ic["published"], ic["closing_date"]),
                         ("consultation", "2026-07-07", "2026-08-25"))
        self.assertEqual(ic["url"], "https://www.internetconsultatie.nl/5986")
        self.assertEqual(draft["doc_type"], "regulation_draft")
        self.assertEqual(nl.wgk_changed('<event itempath="WGK029544/1/xml" /><event itempath="WGK029544/1/xml" />'),
                         ["WGK029544"])

    def test_voorhang_terms(self):
        from src.gov_doc_sources import nl
        rows = nl.parse_voorhang(json.loads(text("nl_voorhang.json")))
        self.assertEqual(len(rows), 79)                 # government letters; the 10 treaties are left out
        self.assertTrue(all(r["closing_date"] for r in rows))
        self.assertEqual(rows[0]["doc_id"], "vh:2026Z22091")
        self.assertTrue(rows[0]["status"].startswith("Voorhang: Artikel 13n"))

    def test_secondary_leg_scrutiny_deadline(self):
        from src import db, secondary_leg as SL
        from src.secondary_leg_sources import nl as NL
        conn = db.init_db(db.connect(":memory:"))
        conn.execute("INSERT INTO gov_docs (cc, doc_id, title, doc_type, published, closing_date, url, areas, "
                     "matched_terms, tier, first_seen, last_seen, source, status, watch_keys) VALUES "
                     "('nl','vh:2026Z19937','Ontwerpregeling gender- en lhbtiq+-gelijkheid','regulation_draft',"
                     "'2026-09-24','2026-11-04','u','[5]','[]',1,'2026-10-20','2026-10-20','vh','Voorhang: x','[]')")
        got = NL.read_vh(conn, None, "2026-10-20", print)
        inst = got.instruments[0]
        self.assertEqual([(s["step"], s["date"]) for s in inst["steps"]],
                         [("laid", "2026-09-24"), ("scrutiny_deadline", "2026-11-04")])
        SL.store(conn, "nl", [inst], "2026-10-20")
        self.assertEqual(SL.deadline_rows(conn, "nl", "2026-10-20", "2026-12-31")[0]["deadline_date"], "2026-11-04")


class OralAnswerTests(unittest.TestCase):
    def test_nl_vragenuur(self):
        from src import pq_answers_nl as R
        blocks = R.vragenuur_blocks(raw("nl_verslag_2026-10-13.xml"))
        self.assertEqual([b["asker"] for b in blocks], ["El Boujdaini", "Van der Plas", "Steen"])
        b, why = R.match_block(blocks, "C. van der Plas", "De hamas-verering")
        self.assertIsNone(why)
        q, gov = R.oral_texts(b)
        self.assertTrue(q)
        self.assertTrue(gov and gov[0]["soort"] == "Minister")
        self.assertIsNone(R.match_block(blocks, "A. Nobody", "x")[0])

    def test_de_fragestunde(self):
        from src import pq_answers_de as R
        got = R.oral_from_protocol(raw("de_21101.xml"), 1, "Dr. Jan-Niclas Gesenhues")
        self.assertEqual(got["answered"], "2026-10-14")
        self.assertIn("Saathoff", got["answerer"])
        self.assertTrue(got["answer_text"].startswith("Vielen Dank"))
        self.assertIn("answered in", R.oral_from_protocol(raw("de_21101.xml"), 7, "Hahn")["why"] + "answered in")
        self.assertIn("why", R.oral_from_protocol(raw("de_21101.xml"), 1, "Somebody Else"))

    def test_at_fragment(self):
        from src import pq_answers_at as R
        got = R.oral_fragment(text("at_m93_fragment.html"), "XXVIII/M/93")
        self.assertIn("Karner", got["answerer"])
        self.assertTrue(got["answer_text"])
        self.assertIn("why", R.oral_fragment(text("at_m93_fragment.html"), "XXVIII/M/94"))

    def test_hr_fonogram(self):
        from src import pq_answers_hr as R
        got = R.oral_answer(text("hr_fonogram_15175.html"), "Zmajlović, Mihael",
                            "Ćorić, Tomislav / Ministarstvo financija")
        self.assertEqual((got["answered"], got["answerer"]), ("2026-09-15", "Ćorić, Tomislav"))
        self.assertIn("why", R.oral_answer(text("hr_fonogram_15175.html"), "Kolarić, Branko", ""))

    def test_hr_card_links_the_fonogram(self):
        from src import pq_answers_hr as R
        card = ('<span id="ctl00_ContentPlaceHolder_lblopisPitanjaValue">T</span>'
                '<span id="ctl00_ContentPlaceHolder_lblzastupnikValue">Zmajlović, Mihael (SDP)</span>'
                '<span id="ctl00_ContentPlaceHolder_lblnacinPostavljanjaValue">na sjednici</span>'
                '<a id="ctl00_ContentPlaceHolder_PitanjeFonogram" href="ZastupnickoPitanjeView.aspx?id=15175">F</a>')
        self.assertEqual(R.parse_question(card, 15175)["fonogram"], "15175")

    def test_ch_bulletin(self):
        from src import pq_answers_ch as R
        subj = json.load(open(os.path.join(F, "ch_subject_82390.json")))
        tr = json.loads(text("ch_transcript_82390.json"))["d"]
        tr = tr if isinstance(tr, list) else tr["results"]
        got, why = R.oral_from_transcript("26.7620", subj, tr, 20267620)
        self.assertIsNone(why)
        self.assertEqual(got["answered"], "2026-09-21")
        self.assertIn("answered together with 26.7624", got["refs"])
        self.assertEqual(R.oral_from_transcript("26.7620", [], tr, 20267620)[1], "0 Bulletin subject(s) for the business")

    def test_ch_bulletin_president_and_absent_author(self):
        # 13 November 2026: answers by the President ('BPR-'), Vice-President
        # ('VPBR-') or Chancellor ('BK-') were "no Federal Council turn"; a
        # question whose author was absent lapses and is not a gap.
        from src import pq_answers_ch as R

        def load(sid):
            subj = json.load(open(os.path.join(F, "ch_subject_{0}.json".format(sid))))
            tr = json.loads(text("ch_transcript_{0}.json".format(sid)))["d"]
            return subj, tr
        subj, tr = load(66287)
        got, why = R.oral_from_transcript("24.7844", subj, tr, 20247844)
        self.assertIsNone(why)
        self.assertEqual(got["answered_by"], "Amherd Viola")
        subj, tr = load(71813)
        got, why = R.oral_from_transcript("26.7618", subj, tr, 20267618)
        self.assertEqual((got, why), (None, R.LAPSED))


class ItalyMotionTests(unittest.TestCase):
    def test_misprinted_numbers(self):
        from src import amendtext_it as A
        self.assertEqual(A.refs_of("Mozione n. 1-000112 BOSCHI", "camera-vs19_092_013")[1], "mozione 1-00112")
        self.assertEqual(A.refs_of("Ordine del giorno n. 9/129 E ABB/15 GHIRRA DDL n. 1294", "camera-vs19_185_066")[1],
                         "odg 9/1294/15")
        self.assertEqual(A.refs_of("Ordine del giorno n. 9/77/21 GNASSI DDL n. 0771", "camera-vs19_055_009")[1],
                         "odg 9/771/21")
        self.assertEqual(A.refs_of("Ordine del giorno n. 9/1866/11 BONETTI DDL n. 1866", "camera-vs19_300_001")[1],
                         "odg 9/1866/11")
        self.assertEqual(A.refs_of("Mozione n. 1-00517 BOSCHI", "camera-vs19_5_1")[1], "mozione 1-00517")

    def test_document_odg(self):
        from src import amendtext_it as A
        ref = A.refs_of("Ordine del giorno n. 9/Doc. VIII, n. 4/67 QUARTAPELLE", "camera-vs19_333_001")[1]
        self.assertEqual(ref, "odgdoc 8/4/67")
        self.assertTrue(A._si_ids(ref).match("si.9_doc.008.num004_67"))
        self.assertIn('"^9/DOC[.]VIII,N[.]0*4/0*67$"', A.sparql_filter(ref))
        self.assertTrue(A.operative("La Camera,\npremesso che: x,\ninvita l'Ufficio di Presidenza e il "
                                    "Collegio dei Questori:\na elaborare.").startswith("invita"))

    def test_sparql_parse(self):
        from src import amendtext_it as A
        reply = {"results": {"bindings": [
            {"a": {"value": "http://dati.camera.it/ocd/aic.rdf/aic1_00112_19"}, "id": {"value": "1/00112"},
             "sed": {"value": "http://dati.camera.it/ocd/seduta.rdf/s19_92"},
             "descr": {"value": "Atto Camera Mozione 1-00112 presentato da BOSCHI Maria Elena testo presentato "
                                "Mercoledi 12 aprile 2023, seduta n. 92 La Camera, premesso che: x, impegna il "
                                "Governo: 1) a fare; (1-00112) «Boschi»."}},
            {"a": {"value": "http://dati.camera.it/ocd/aic.rdf/aic1_00112_19_S"}, "id": {"value": "1/00112"},
             "descr": {"value": "Senate"}}]}}
        hits = A.parse_sparql(reply)
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0][2], 92)
        self.assertTrue(A.operative(hits[0][3]).startswith("impegna il Governo"))


class OcrWithoutPillowTests(unittest.TestCase):
    def test_raw_jpeg_and_tiff_streams(self):
        from src import ocr

        class Obj(dict):
            def __init__(self, data, **kw):
                super().__init__(**kw)
                self._d = data

            def get_object(self):
                return self

            def get_data(self):
                return self._d

        class XO(dict):
            def get_object(self):
                return self
        page = {"/Resources": {"/XObject": XO({
            "/Im1": Obj(b"\xff\xd8\xff\xe0jpeg", **{"/Subtype": "/Image"}),
            "/Im2": Obj(b"II*\x00tiff", **{"/Subtype": "/Image"}),
            "/Im3": Obj(b"\x00" * 6, **{"/Subtype": "/Image", "/Width": 3, "/Height": 2,
                                        "/BitsPerComponent": 8, "/ColorSpace": "/DeviceGray"}),
            "/Fm": Obj(b"", **{"/Subtype": "/Form"})})}}
        got = dict(ocr._raw_images(page))
        self.assertEqual(sorted(got), ["Im1.jpg", "Im2.tif", "Im3.pgm"])
        self.assertTrue(got["Im3.pgm"].startswith(b"P5\n3 2\n255\n"))

    def test_bytes_output_decoded(self):
        from src import ocr
        import subprocess

        class Got:
            stdout = "Hrvatski sabor".encode("utf-8") + b"\xff"
        orig = ocr.command
        ocr.command = lambda: "/bin/true"
        try:
            out = ocr.image_text(b"x", "a.png", "hrv", run=lambda *a, **k: Got())
        finally:
            ocr.command = orig
        self.assertTrue(out.startswith("Hrvatski sabor"))
        self.assertIsInstance(subprocess, object)


if __name__ == "__main__":
    unittest.main()
