"""Portugal by name from the Assembleia's own archive (src/pt_av.py, src/file_clips.pt_floor), on pages read
7 December 2026 (tests/fixtures/pt_av/)."""

import datetime
import os
import unittest

from src import file_clips as fc
from src import pt_av

FX = os.path.join(os.path.dirname(__file__), "fixtures", "pt_av")


def read(name):
    with open(os.path.join(FX, name), encoding="utf-8") as fh:
        return fh.read()


PAGES = {
    pt_av.BASE + "/": "home.html",
    pt_av.BASE + "/videos/Plenary/17/2": "sl-17-2.html",
    pt_av.BASE + "/api/v1/videos/Plenary/17/2/22/chapters": "chapters-17-2-22.vtt",
    pt_av.BASE + "/videos/Plenary/17/2/22/9": "intervention-17-2-22-9.html",
}


def fake_get(url):
    if url not in PAGES:
        raise OSError("404 " + url)
    return read(PAGES[url])


class Parsing(unittest.TestCase):
    def test_session_and_listing(self):
        self.assertEqual(pt_av.current_session(read("home.html")), (17, 2))
        dated = pt_av.listed(read("sl-17-2.html"))
        self.assertEqual(dated[22], datetime.date(2026, 11, 25))
        self.assertEqual(dated[1], datetime.date(2026, 9, 16))

    def test_chapters(self):
        ch = pt_av.chapters(read("chapters-17-2-22.vtt"))
        self.assertEqual(len(ch), 13)
        self.assertEqual(ch[8][0], 9)
        self.assertEqual(ch[8][3:], ("ANDRÉ VENTURA", "CH"))
        self.assertAlmostEqual(ch[8][1], 3636.508)
        self.assertEqual(ch[11][3:], ("António José Seguro", "Convidados"))

    def test_clip_url_and_its_date(self):
        url = pt_av.clip_url(read("intervention-17-2-22-9.html"))
        self.assertTrue(url.endswith("2026_11_25_022.mp4/ClipFrom/3636508/ClipTo/4445878"), url)
        self.assertEqual(pt_av.date_of(url), datetime.date(2026, 11, 25))

    def test_a_surname_two_members_share_asks_for_the_full_name(self):
        ch = pt_av.chapters(read("chapters-17-2-22.vtt"))
        with self.assertRaises(ValueError):
            pt_av.pick(ch, "Ventura")
        self.assertEqual([c[0] for c in pt_av.pick(ch, "André Ventura")], [9])
        self.assertEqual([c[0] for c in pt_av.pick(ch, "Andre ventura")], [9])


class ByName(unittest.TestCase):
    def tag(self, text):
        return {"text": text}

    def test_the_members_own_intervention(self):
        req = fc.pt_floor(self.tag("clip André Ventura in Portugal on 25 November 2026"), None,
                          today=datetime.date(2026, 12, 7), src={}, get=fake_get)
        self.assertEqual(req["kind"], "isilive")
        self.assertEqual(req["name"], "André Ventura")
        self.assertEqual(req["member"]["party"], "CH")
        # the whole sitting's file, cut on its own clock at the chapter's times
        self.assertTrue(req["source"]["mp4"].endswith("/2026_11_25_022.mp4"), req["source"]["mp4"])
        self.assertAlmostEqual(req["from_s"], 3636.508)
        self.assertAlmostEqual(req["to_s"], 4445.877)
        self.assertIn("Reunião N.º 22", req["found"])
        self.assertIn("ARTV", req["settings"]["post_credit"])
        self.assertNotIn("YouTube", req["settings"]["post_credit"])

    def test_a_day_the_archive_has_not_indexed_is_left_to_the_relay(self):
        self.assertIsNone(fc.pt_floor(self.tag("clip André Ventura in Portugal on 4 December 2026"), None,
                                      today=datetime.date(2026, 12, 7), src={}, get=fake_get))

    def test_not_portugal(self):
        self.assertIsNone(fc.pt_floor(self.tag("clip André Ventura in Spain on 25 November 2026"), None,
                                      today=datetime.date(2026, 12, 7), src={}, get=fake_get))


if __name__ == "__main__":
    unittest.main()
