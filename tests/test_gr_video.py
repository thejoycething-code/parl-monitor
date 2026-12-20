"""Graubünden's Grosser Rat by its minute-takers' marks (src/gr_video.py), 20 December 2026."""

import datetime
import json
import unittest

from src import gr_video as gr
from src import us_committees as uc

DAY = datetime.date(2026, 12, 8)
STREAM = "medialive/o-ton/20261208T064609/de.m3u8"


def mark(at, kind, who=None, printed="", title=None):
    sp = {"forename": who.split()[0], "name": who.split()[-1], "toPrint": printed or who} if who else None
    return {"timestamp": "2026-12-08T%sZ" % at, "type": kind, "deleted": False, "speaker": sp,
            "affair": {"titleDe": title} if title else None, "title": None}


PAGES = {
    "sessions": [{"id": 1, "name": "WP_08.12.2026_Vormittag"}, {"id": 2, "name": "WP_08.12.2026_Nachmittag"}],
    "livestreams/1": [{"channel": "de-dolmetscher", "s3Key": "medialive/de-dolmetscher/x/de.m3u8",
                       "startTime": "2026-12-08T06:50:48.601Z", "duration": 44129},
                      {"channel": "o-ton", "s3Key": STREAM, "startTime": "2026-12-08T06:50:48.601Z", "duration": 44129}],
    "livestreams/2": [],
    "marks/1": [mark("07:15:18.874", "speaker", "Kevin Brunold", "Standesvizepräsident Brunold"),
                mark("07:17:00.000", "affair", title="Geschäftsbericht der Kantonalbank"),
                mark("07:17:45.159", "speaker", "Sandra Maissen", "Maissen; GPK-Präsidentin"),
                mark("07:24:55.865", "speaker", "Kevin Brunold", "Standesvizepräsident Brunold"),
                dict(mark("07:30:00.000", "speaker", "Sandra Maissen"), deleted=True)],
    "marks/2": [mark("13:00:00.000", "speaker", "Carmelia Maissen"),
                mark("13:04:00.000", "speaker", "Fabio Luzio", "Standespräsident Luzio")],
}


def get(url, data=None):
    if "/sessions?" in url:
        return json.dumps(PAGES["sessions"])
    if "/livestreams?" in url:
        return json.dumps(PAGES["livestreams/" + url.rsplit("=", 1)[1]])
    if url.endswith("/marks"):
        return json.dumps(PAGES["marks/" + url.rsplit("/", 2)[1]])
    raise AssertionError(url)


class Graubunden(unittest.TestCase):
    def setUp(self):
        gr.MARKS.clear()
        self.parts = gr.sitting("ch-gr", DAY, get)
        self.url = self.parts[0][0]

    def tearDown(self):
        uc.CAPTIONED.pop(self.url, None)

    def test_the_room_not_the_interpreters(self):
        self.assertEqual([(gr.CDN + STREAM, 44129.0, "Vormittag")], self.parts)

    def test_a_turn_runs_from_her_mark_to_the_next(self):
        self.assertEqual([(1616.558, 2047.264, "")], gr.turns([], "Sandra Maissen", self.url))

    def test_the_afternoon_rides_on_the_mornings_recording(self):
        lo, hi, _ = gr.turns([], "Carmelia Maissen", self.url)[0]
        self.assertAlmostEqual(22151.399, lo, places=2)
        self.assertAlmostEqual(240.0, hi - lo, places=2)

    def test_a_surname_shared_says_whose(self):
        self.assertEqual({"Sandra Maissen", "Carmelia Maissen"}, {t[2] for t in gr.turns([], "Maissen", self.url)})

    def test_deleted_marks_and_others_left_out(self):
        self.assertEqual([], gr.turns([], "Andri Perl", self.url))
        self.assertEqual(1, len(gr.turns([], "Sandra Maissen", self.url)))

    def test_words_carry_names_and_items(self):
        said = " ".join(w for _t, w in uc.CAPTIONED[self.url])
        self.assertIn("Kantonalbank", said)
        self.assertIn("GPK-Präsidentin", said)


class Asked(unittest.TestCase):
    def ask(self, name):
        from src import file_clips as fc
        return fc.us_heard_floor({"text": "clip %s in the Grosser Rat Graubünden on 8 December 2026" % name}, None,
                                 today=datetime.date(2026, 12, 20), src={}, get=get)

    def tearDown(self):
        uc.CAPTIONED.pop(gr.CDN + STREAM, None)

    def test_a_request_by_name_and_day(self):
        req = self.ask("Sandra Maissen")
        self.assertEqual(("ch-gr", gr.CDN + STREAM), (req["country"], req["source"]["mp4"]))
        self.assertAlmostEqual(1616.558, req["from_s"], places=2)
        self.assertNotIn("check it's the right member", req["found"])

    def test_a_shared_surname_is_told(self):
        self.assertIn("check it's the right member", self.ask("Maissen")["found"])


class Named(unittest.TestCase):
    def test_the_house_is_read(self):
        from src import file_clips as fc
        for text in ("clip Sandra Maissen in the Grosser Rat Graubünden on 8 December 2026",
                     "clip Maissen, Bündner Grosser Rat, 8 Dec", "clip Luzio in the Gran Consiglio dei Grigioni"):
            self.assertEqual("ch-gr", fc.named_country(text))


if __name__ == "__main__":
    unittest.main()
