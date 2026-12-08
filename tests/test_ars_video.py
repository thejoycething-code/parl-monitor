"""The Assemblea Regionale Siciliana's sittings, heard on request (src/ars_video.py, file_clips.us_heard_floor),
on pages read 8 December 2026."""
import datetime
import os
import unittest

from src import ars_video as av
from src import es_youtube as yt
from src import file_clips as fc
from src import heard

D = os.path.join(os.path.dirname(__file__), "fixtures", "ars_video")
HOME = av.HOME
S285 = "https://www.ars.sicilia.it/agenda/sedute-aula/seduta-numero-285-del-25112026"
S284 = "https://www.ars.sicilia.it/agenda/sedute-aula/seduta-numero-284-del-17112026"
HLS = "https://www.ars.sicilia.it/stream/vodsed/__definst__/18/18.285.20261125.153911.mp4/playlist.m3u8"


def read(name):
    with open(os.path.join(D, name), encoding="utf-8") as fh:
        return fh.read()


def get_from(pages):
    def get(url, data=None):
        for key, name in pages.items():
            if url == key or url.startswith(key + "chunklist"):
                return read(name) if name.endswith((".html", ".m3u8")) else name
        raise OSError("not in the fixtures: %s" % url)
    return get


PAGES = {HOME: "home.html", S285: "s285.html", S284: "s284.html",
         "https://www.ars.sicilia.it/agenda/seduta/aula/video/3013346": "v3013346.html",
         HLS: "playlist.m3u8", HLS.rsplit("/", 1)[0] + "/": "chunklist.m3u8",
         av.SCHEDA % (18, 285): "res285.html"}


def words(text):
    return [(float(i), w) for i, w in enumerate(text.split())]


class Pages(unittest.TestCase):
    def test_sittings_on_the_home_page(self):
        got = av.sittings(read("home.html"))
        self.assertEqual([283, 284, 285], [n for n, _d, _u in got])
        self.assertEqual(datetime.date(2026, 11, 25), got[-1][1])

    def test_previous_and_parts(self):
        self.assertEqual((284, datetime.date(2026, 11, 17), S284), av.previous(read("s285.html")))
        self.assertEqual(["https://www.ars.sicilia.it/agenda/seduta/aula/video/3013346"], av.parts(read("s285.html")))
        self.assertEqual(2, len(av.parts(read("s284.html"))))

    def test_hls_and_length(self):
        self.assertEqual(HLS, av.hls(read("v3013346.html")))
        self.assertAlmostEqual(7360.44, av.seconds("", read("chunklist.m3u8")), places=1)

    def test_speakers_with_their_groups(self):
        got = dict(av.speakers(read("res285.html")))
        self.assertEqual("Movimento 5 Stelle", got["Roberta Schillaci"])
        self.assertIn("Ismaele La Vardera", got)

    def test_the_day_found_on_the_home_page_or_walked_back_to(self):
        get = get_from(PAGES)
        self.assertEqual(285, av.find(datetime.date(2026, 11, 25), get)[0])
        small = dict(PAGES)
        small[HOME] = '<a href="/agenda/sedute-aula/seduta-numero-285-del-25112026">'
        get = get_from(small)
        self.assertEqual((284, S284), av.find(datetime.date(2026, 11, 17), get)[:2])
        self.assertIsNone(av.find(datetime.date(2026, 11, 20), get))
        self.assertIsNone(av.find(datetime.date(2026, 12, 20), get))

    def test_the_sitting_parts(self):
        got = av.sitting("it-sic", datetime.date(2026, 11, 25), get=get_from(PAGES))
        self.assertEqual(1, len(got))
        self.assertEqual(HLS, got[0][0])
        self.assertAlmostEqual(7360.44, got[0][1], places=1)


class Chair(unittest.TestCase):
    def test_ne_ha_facolta(self):
        ws = words("È iscritto a parlare l'onorevole Schillaci. Ne ha facoltà. Grazie presidente " + "parla " * 40 +
                   "È iscritto a parlare l'onorevole Catanzaro. Ne ha facoltà.")
        got = yt.turns_en(ws, "Roberta Schillaci", marker=yt.mark_facolta)
        self.assertEqual(1, len(got))
        self.assertGreater(got[0][1] - got[0][0], 40)


class HeardTwentyFifthNovember(unittest.TestCase):
    """The chair's calls as heard on 25 November 2026."""

    def test_calls_and_thanks(self):
        ws = words("Chiesto di intervenire l 'onorevole Venezia. Prego. Grazie Presidente " + "parla " * 60 +
                   "Grazie, onorevole Venezia. Prego, onorevole Giambona. Grazie " + "parla " * 30)
        got = yt.turns_en(ws, "Sebastiano Venezia", marker=yt.mark_facolta)
        self.assertEqual(1, len(got))
        lo, hi = got[0]
        end = av.thanked(ws, "Sebastiano Venezia", lo, hi)
        self.assertLess(end, hi)
        self.assertEqual("Grazie,", ws[int(end) - 1][1])
        self.assertEqual(1, len(yt.turns_en(ws, "Mario Giambona", marker=yt.mark_facolta)))

    def test_thanks_is_no_call(self):
        ws = words("Grazie, onorevole Campo. Grazie Assessore. Onorevole Catanzaro. Grazie Presidente")
        self.assertIsNone(yt.mark_facolta(ws, 1))
        self.assertIsNotNone(yt.mark_facolta(ws, 5))


class Floor(unittest.TestCase):
    TEXT = "clip Roberta Schillaci in the Sicilian Assembly on 25 November"

    def test_queued_first(self):
        asked = []

        def ask(k, source, label, tag=None, seconds=None):
            asked.append((k, source, label, seconds))
            raise heard.Queued("Queued: %s" % label)
        with self.assertRaises(heard.Queued):
            fc.us_heard_floor({"text": self.TEXT}, None, today=datetime.date(2026, 12, 8), get=get_from(PAGES),
                              heard_words=lambda k: None, ask=ask)
        self.assertEqual("it-sic-2026-11-25-0", asked[0][0])
        self.assertEqual({"url": HLS, "lang": "it"}, asked[0][1])
        self.assertIn("Assemblea Regionale Siciliana's sitting of 25 November", asked[0][2])

    def test_heard_request(self):
        ws = words("È iscritto a parlare l'onorevole Schillaci. Ne ha facoltà. Grazie presidente " + "parla " * 40 +
                   "È iscritto a parlare l'onorevole Catanzaro. Ne ha facoltà.")
        req = fc.us_heard_floor({"text": self.TEXT}, None, today=datetime.date(2026, 12, 8), get=get_from(PAGES),
                                src={}, heard_words=lambda k: ws)
        self.assertEqual("it-sic", req["country"])
        self.assertEqual({"mp4": HLS}, req["source"])
        self.assertEqual("Movimento 5 Stelle", req["member"]["party"])
        self.assertIn("Assemblea Regionale Siciliana, 25 November 2026", req["found"])

    def test_no_sitting(self):
        with self.assertRaises(ValueError):
            fc.us_heard_floor({"text": "clip Roberta Schillaci in the Sicilian Assembly on 26 November"}, None,
                              today=datetime.date(2026, 12, 8), get=get_from(PAGES), heard_words=lambda k: None)


if __name__ == "__main__":
    unittest.main()
