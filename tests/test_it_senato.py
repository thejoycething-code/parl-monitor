"""The Italian Senate's clip route (src/it_senato.py, file_clips.it_sen_floor), against Radio Radicale's pages
for the sitting of 26 November 2026 (Seduta 481ª) as served on 5 December 2026."""

import datetime
import os
import shutil
import tempfile
import unittest

from src import file_clips as fc
from src import it_senato as its

HERE = os.path.join(os.path.dirname(__file__), "fixtures", "it_senato")
DAY = datetime.date(2026, 11, 26)
M3U8 = "https://video.radioradicale.it/store-47/_definst_/mp4:2026/11/MQ1378339.mp4/playlist.m3u8"


def get(url):
    name = "videoparlamento-senato.html" if url == its.LIST else "scheda-804972.html"
    with open(os.path.join(HERE, name), "rb") as fh:
        return fh.read()


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.raw, its.RAW = its.RAW, os.path.join(self.tmp, "raw")

    def tearDown(self):
        its.RAW = self.raw
        shutil.rmtree(self.tmp)

    def sitting(self):
        return its.sitting(804972, "/scheda/804972/seduta-481a-xix-legislatura", DAY, get)


class Pages(Base):
    def test_the_days_sitting_is_listed(self):
        self.assertEqual([(804972, "/scheda/804972/seduta-481a-xix-legislatura", "Seduta 481ª (XIX legislatura)")],
                         its.sittings(DAY, get))
        self.assertEqual([], its.sittings(datetime.date(2026, 11, 27), get))
        self.assertTrue(os.path.exists(os.path.join(its.RAW, "2026-11-26", "videoparlamento-senato.html")))

    def test_each_speech_has_its_offset_and_length(self):
        s = self.sitting()
        self.assertEqual([M3U8], s["files"])
        self.assertEqual("https://www.radioradicale.it/scheda/804972", s["link"])
        by = {(w, o): (label, secs) for w, label, _f, o, secs in s["speeches"]}
        self.assertEqual(("IV-CR", 175), by[("Matteo Renzi", 18058)])
        self.assertEqual(("ministro per i rapporti con il Parlamento", 123), by[("Luca Ciriani", 315)])
        self.assertIn(("Nicola Irto", 438), by)          # "<a>Sull'ordine dei lavori</a>Nicola Irto (PD-IDP)"

    def test_a_senators_turns(self):
        got = its.turns(self.sitting(), "Matteo Renzi")
        self.assertEqual([(M3U8, 18057.0, 18233, "Matteo Renzi", "IV-CR"), (M3U8, 18508.0, 18646, "Matteo Renzi", "IV-CR")],
                         got)
        self.assertEqual(5, len(its.turns(self.sitting(), "Antonio Tajani")))
        self.assertEqual([], its.turns(self.sitting(), "Nobody Here"))

    def test_find_waits_the_crawl_delay(self):
        waits = []
        got = its.find(DAY, "Alessandra Maiorino", get, sleep=waits.append)
        self.assertEqual([10.0], waits)
        self.assertEqual(2, len(got[0]["turns"]))


class Request(Base):
    def floor(self, text, find=None):
        found = find or (lambda day, name: its.find(day, name, get, sleep=lambda s: None))
        return fc.it_sen_floor({"text": text}, None, today=datetime.date(2026, 12, 5),
                               src={"it-sen": {"credit": "Video: Senato della Repubblica, via Radio Radicale"}},
                               find=found)

    def test_a_senator_by_name_and_day(self):
        req = self.floor("<@U0CLE85KQEQ> clip Matteo Renzi in the Italian Senate on 26 November")
        self.assertEqual(("it-senato", "it-sen", "Matteo Renzi", "IV-CR"),
                         (req["kind"], req["country"], req["name"], req["member"]["party"]))
        self.assertEqual({"mp4": M3U8}, req["source"])
        self.assertEqual((18057.0, 18233), (req["from_s"], req["to_s"]))     # the longer of his two
        self.assertEqual("2026-11-26", req["date"])
        self.assertIn("2 speeches: the longest", req["found"])

    def test_the_chamber_is_left_to_its_own_route(self):
        self.assertIsNone(self.floor("clip Rachele Scarpa in the Italian Chamber on 4 December"))
        self.assertIsNone(fc.it_floor({"text": "clip Matteo Renzi in the Italian Senate on 26 November"}, None,
                                      today=datetime.date(2026, 12, 5), src={}, find=lambda d, n: []))

    def test_nobody_found_says_so(self):
        with self.assertRaises(ValueError) as e:
            self.floor("clip Nobody Here in the Italian Senate on 26 November", find=lambda d, n: [])
        self.assertIn("Send the video file", str(e.exception))

    def test_it_is_credited_to_the_senate_and_radio_radicale(self):
        src = fc.sources()["it-sen"]
        self.assertIn("Radio Radicale", src["credit"])
        self.assertIn("CC BY-NC-SA", src["post_credit"])


if __name__ == "__main__":
    unittest.main()
