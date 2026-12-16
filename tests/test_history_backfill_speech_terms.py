"""Speech steps that read an earlier term for the history backfill (23
October 2026: Chris, "backfill everyone back to 2010"). No network."""

import os
import sqlite3
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import at_chamber  # noqa: E402
import it_chamber  # noqa: E402
import pl_chamber  # noqa: E402


class PolandTests(unittest.TestCase):
    def test_sitting_days_of_an_earlier_term_inside_the_period(self):
        client = mock.Mock()
        client.get_json.return_value = [{"number": 3, "dates": ["2016-01-12", "2019-12-01"]},
                                        {"number": 1, "dates": ["2015-11-12"]}]
        run = mock.Mock(term="8", since="2015-11-12", until="2019-11-11", today="2026-10-23",
                        client=client)
        self.assertEqual(pl_chamber.sitting_days(run), [(3, "2016-01-12"), (1, "2015-11-12")])
        self.assertIn("/term8/proceedings", client.get_json.call_args[0][0])
        self.assertEqual(client.get_json.call_args[0][2], "proceedings-t8")


class AustriaTests(unittest.TestCase):
    def test_an_earlier_gp_is_asked(self):
        client = mock.Mock()
        client.post_json.return_value = {"rows": [
            [0, "/gegenstand/XXV/NRSITZ/5", 0, "NRSITZ", 0, "5. Sitzung", 0, 0, 0, "2014-01-15"],
            [0, "/gegenstand/XXV/NRSITZ/200", 0, "NRSITZ", 0, "200. Sitzung", 0, 0, 0, "2017-12-01"]]}
        run = mock.Mock(term="xxv", since="2013-10-28", until="2017-11-08", client=client)
        got = at_chamber.sittings(run)
        self.assertIn('"XXV"', client.post_json.call_args[0][1])
        self.assertEqual([g[1] for g in got], ["/gegenstand/XXV/NRSITZ/5"])


    def test_an_old_protocols_speeches_are_each_their_own_stretch(self):
        # 14 December 2026: the anchor was cut, and the whole protocol was one speech.
        html = ('<p>Head</p><p><a name="RU_1"><span></span></a></p><p>14.23<span style="display:none">.40'
                '</span></p><p><b>Abgeordneter Georg Strasser</b> (&Ouml;VP): Herr Pr&auml;sident! Abtrei&shy; '
                'bung ist ein Thema.</p><p>14.29</p><p><b>Pr&auml;sident Kopf:</b> N&auml;chster.</p>'
                '<p><a name="RU_2"></a></p><p><b>Abgeordnete X</b> (S): Zweite Rede.</p>')
        parts = at_chamber.protocol_parts(html)
        self.assertEqual(sorted(parts), ["RU_1", "RU_2"])
        text = at_chamber.speech_text(at_chamber.HIDDEN.sub(" ", parts["RU_1"]))
        self.assertTrue(text.startswith("Herr Präsident!"), text)
        self.assertIn("Abtreibung", text)
        self.assertNotIn("Zweite", text)
        self.assertEqual(at_chamber._keep_ru("/dokument/XXV/NRSITZ/57/fnameorig_1.html#RU_131132"),
                         "/dokument/XXV/NRSITZ/57/fnameorig_1.html#RU_131132")
        self.assertEqual(at_chamber._keep_ru("/x/rede.html#top"), "/x/rede.html")

    def test_the_xxviii_protocols_split_by_margin_number(self):
        # 16 December 2026: 'fnameorig_1721503.html#6' names <p class="randnummer" id="6">.
        html = ('<p class="randnummer" id="6" title="Susanne F\u00fcrst (FP\u00d6)">6</p>'
                '<p>11.28 <b>Abgeordnete Dr. Susanne F\u00fcrst</b> (FP\u00d6): Vielen Dank, Herr Pr\u00e4sident! '
                'Erste Rede.</p><p class="randnummer" id="7" title="X">7</p><p>11.41 <b>Abgeordneter X</b> '
                '(NEOS): Zweite Rede.</p>')
        parts = at_chamber.protocol_parts(html)
        self.assertEqual(sorted(parts), ["6", "7"])
        text = at_chamber.speech_text(parts["6"])
        self.assertIn("Erste Rede", text)
        self.assertNotIn("Zweite", text)
        self.assertEqual(at_chamber._keep_ru("/dokument/XXVIII/NRSITZ/21/fnameorig_1721503.html#6"),
                         "/dokument/XXVIII/NRSITZ/21/fnameorig_1721503.html#6")

class ItalyTests(unittest.TestCase):
    def test_sitting_numbers_and_reads_by_legislature(self):
        self.assertEqual(it_chamber.sitting_number("http://dati.camera.it/ocd/seduta.rdf/s17_250",
                                                   17), 250)
        self.assertIsNone(it_chamber.sitting_number("http://dati.camera.it/ocd/seduta.rdf/s17_250"))
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE it_record_reads (doc_id TEXT, feed TEXT, date TEXT, status TEXT)")
        conn.execute("INSERT INTO it_record_reads VALUES ('17/0250', 'speeches', '2015-01-01', 'read')")
        conn.execute("INSERT INTO it_record_reads VALUES ('19/0010', 'speeches', '2023-01-01', 'read')")
        self.assertEqual(list(it_chamber.known_sittings(conn, 17)), [250])
        self.assertEqual(list(it_chamber.known_sittings(conn)), [10])


    def test_the_16ths_records_are_read_from_their_own_host_and_layout(self):
        self.assertTrue(it_chamber.steno_url(16, 100).startswith(
            "https://documenti.camera.it/leg16/resoconti/assemblea/html/sed0100/"))
        self.assertIn("www.camera.it/leg17/410?idSeduta=0100", it_chamber.steno_url(17, 100))
        page = ('<p id="sed0100.stenografico.tit00010" class="titolo"><strong>Missioni.</strong></p>'
                '<p id="sed0100.stenografico.tit00010.int00010" class="intervento"><a href="x?idPersona=7">'
                'MATTEO ROSSI</a>. Signor Presidente, la vita.</p>')
        turns = it_chamber.turns_of(page)
        self.assertEqual([(t["name"], t["person_id"], t["debate"]) for t in turns],
                         [("MATTEO ROSSI", "7", "Missioni")])

    def test_a_history_period_is_not_capped_at_the_weeklys_sixty_and_a_cap_leaves_it_partial(self):
        # 14 December 2026: each legislature's period read 60 sittings and was marked done.
        def run_walk(until, sittings):
            asked = []
            client = mock.Mock()
            client.get_text.side_effect = lambda url, feed, slug, **kw: asked.append(slug) or slug
            run = mock.Mock(term="17", since="2013-03-15", until=until, today="2026-12-14",
                            client=client, dry_run=True, stopped=False)
            run.out_of_time.return_value = False
            with mock.patch.object(it_chamber, "known_sittings", return_value={}), \
                    mock.patch.object(it_chamber, "walk_start",
                                      return_value=(1, list(range(1, sittings + 1)))), \
                    mock.patch.object(it_chamber, "turns_of",
                                      side_effect=lambda page: [{"x": 1}]
                                      if int(page.rsplit("-", 1)[1]) <= sittings else []), \
                    mock.patch.object(it_chamber, "page_date", return_value="2014-01-01"), \
                    mock.patch.object(it_chamber, "process"):
                it_chamber.speeches(run)
            return len(asked), run.stopped
        self.assertEqual(run_walk("2018-03-22", 90)[0], 90 + it_chamber.EMPTY_STOP)
        with mock.patch.object(it_chamber, "MAX_WALK_HISTORY", 30):
            self.assertEqual(run_walk("2018-03-22", 90), (30, True))
        self.assertEqual(run_walk(None, 90), (60, True))

if __name__ == "__main__":
    unittest.main()
