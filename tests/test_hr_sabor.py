"""The Croatian Sabor heard overnight (src/hr_sabor.py, tools/hr_sabor.py, jobs/hr-sabor-transcribe.sh) and
searched by the chair's "Izvolite" (src/es_youtube.py, cc "hr"). The words are those Whisper "small" heard in
the sitting of 1 December 2026 (measured on the Mini, 5 December 2026), timed afresh."""

import datetime
import json
import os
import re
import shutil
import tempfile
import unittest

from src import es_youtube as yt
from src import file_clips as fc
from src import hr_sabor as hs

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DAY = datetime.date(2026, 12, 1)
LISTED = [("YKkFr_bchMk", "4 12 2026 - 13. sjednica Hrvatskoga sabora, 11. saziv"),
          ("6O4DMBV8XT0", "1 12 2026 - 13. sjednica Hrvatskoga sabora, 11. saziv"),
          ("t34c_7JS-HE", "24 11 2026 - 2. dio, 13. sjednica Hrvatskoga sabora, 11. saziv"),
          ("yKMc7F9Ft0c", "Govor predsjednika Hrvatskoga sabora Gordana Jandrokovića u povodu Dana Hrvatskoga sabora")]


def said(text, t0=0.0, step=0.5):
    return [(t0 + k * step, w) for k, w in enumerate(text.split())]


SITTING = (said("Hvala kolegice Puljak. Za povredu poslovnika se javio kolega Stjepan Šašlin, izvolite.", 100.0)
           + said("Hvala gospodine predsjedavajući, članak 238, kolegica Puljak obmanjuje javnost " * 6, 106.0)
           + said("Za povredu poslovnika se javio kolega Ivo Zelić. Izvolite.", 320.0)
           + said("Gospođo Puljak, tri puta su građani izabrali HDZ i to treba poštovati " * 8, 325.0)
           + said("Riječ ima zastupnica Marijana Puljak. Zahvaljujem lijepo.", 500.0)
           + said("Ponavljam da svi trebamo poštovati poslovnik " * 4, 505.0))


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp)


class Nightly(Base):
    def test_a_title_gives_its_day(self):
        self.assertEqual(datetime.date(2026, 11, 24), hs.day_of(LISTED[2][1]))
        self.assertIsNone(hs.day_of(LISTED[3][1]))

    def test_the_last_weeks_sittings_not_yet_heard_newest_first(self):
        today = datetime.date(2026, 12, 5)
        self.assertEqual(["YKkFr_bchMk", "6O4DMBV8XT0"], [v for v, _t, _d in hs.due(LISTED, today, self.tmp)])
        hs.hear("YKkFr_bchMk", LISTED[0][1], datetime.date(2026, 12, 4), "ffmpeg", self.tmp,
                hear_fn=lambda v, ff: SITTING)
        self.assertEqual(["6O4DMBV8XT0"], [v for v, _t, _d in hs.due(LISTED, today, self.tmp)])

    def test_heard_and_kept(self):
        logged = []
        heard, left = hs.nightly(today=datetime.date(2026, 12, 5), folder=self.tmp, ffmpeg="ffmpeg",
                                 list_fn=lambda: LISTED, hear_fn=lambda v, ff: SITTING, log=logged.append)
        self.assertEqual((2, 0), (heard, left))
        got = hs.words("6O4DMBV8XT0", self.tmp)
        self.assertEqual(SITTING[0], got[0])
        with open(hs.path_of("6O4DMBV8XT0", self.tmp), encoding="utf-8") as fh:
            record = json.load(fh)
        self.assertEqual(("2026-12-01", "small"), (record["day"], record["model"]))
        self.assertIsNone(hs.words("never", self.tmp))

    def test_out_of_time_leaves_the_rest_for_tomorrow(self):
        ticks = iter([0, 0, 0, 10, 99999, 99999, 99999])
        logged = []
        heard, left = hs.nightly(today=datetime.date(2026, 12, 5), folder=self.tmp, ffmpeg="ffmpeg",
                                 list_fn=lambda: LISTED, hear_fn=lambda v, ff: SITTING, budget=600,
                                 log=logged.append, clock=lambda: next(ticks))
        self.assertEqual((1, 1), (heard, left))
        self.assertTrue(any("[gap]" in line for line in logged))

    def test_a_sitting_not_heard_is_a_gap_not_a_crash(self):
        def refuse(v, ff):
            raise OSError("refused")
        logged = []
        heard, _left = hs.nightly(today=datetime.date(2026, 12, 5), folder=self.tmp, ffmpeg="ffmpeg",
                                  list_fn=lambda: LISTED, hear_fn=refuse, log=logged.append)
        self.assertEqual(0, heard)
        self.assertEqual(2, sum("[gap]" in line for line in logged))

    def test_transcripts_kept_thirty_days(self):
        hs.hear("6O4DMBV8XT0", LISTED[1][1], DAY, "ffmpeg", self.tmp, hear_fn=lambda v, ff: SITTING)
        p = hs.path_of("6O4DMBV8XT0", self.tmp)
        old = os.path.getmtime(p) - 31 * 86400
        os.utime(p, (old, old))
        self.assertEqual(1, hs.prune(self.tmp))
        self.assertFalse(os.path.exists(p))


class Search(Base):
    def test_the_name_before_izvolite_or_after_rijec_ima(self):
        zelic = yt.turns_en(SITTING, "Ivo Zelić", marker=yt.MARKERS["hr"])
        self.assertEqual(1, len(zelic))
        self.assertTrue(320 < zelic[0][0] < 330 and zelic[0][1] >= 490)
        self.assertEqual(1, len(yt.turns_en(SITTING, "Marijana Puljak", marker=yt.MARKERS["hr"])))

    def test_found_in_the_nights_words(self):
        hs.hear("6O4DMBV8XT0", LISTED[1][1], DAY, "ffmpeg", self.tmp, hear_fn=lambda v, ff: SITTING)
        folder, hs.FOLDER = hs.FOLDER, self.tmp
        try:
            got = yt.speeches("hr", DAY, "Ivo Zelić", list_fn=lambda _c: LISTED, facts_fn=lambda *_a: (None, None))
            self.assertEqual("6O4DMBV8XT0", got[0]["video"])
            with self.assertRaises(ValueError) as e:
                yt.speeches("hr", datetime.date(2026, 12, 4), "Ivo Zelić", list_fn=lambda _c: LISTED,
                            facts_fn=lambda *_a: (None, None))
            self.assertIn("transcribed overnight", str(e.exception))
        finally:
            hs.FOLDER = folder

    def test_the_request(self):
        self.assertEqual("hr", fc.named_country("clip Ivo Zelić in the Sabor on 1 December"))
        req = fc.es_yt_floor({"text": "clip Ivo Zelić in the Sabor on 1 December"}, None,
                             today=datetime.date(2026, 12, 5),
                             speeches=lambda cc, d, n, **kw: [{"video": "6O4DMBV8XT0", "title": LISTED[1][1],
                                                               "at": 326.0, "end": 500.0}])
        self.assertEqual(("es-youtube", "hr", "6O4DMBV8XT0"), (req["kind"], req["country"], req["video"]))
        self.assertEqual(fc.sources()["hr"]["channel"], yt.CHANNELS["hr"][0])


class Job(unittest.TestCase):
    """jobs/hr-sabor-transcribe.sh and its plist: a pair, in a lane of its own, never touching the store."""

    def test_the_job_and_its_slot(self):
        job = open(os.path.join(ROOT, "jobs", "hr-sabor-transcribe.sh"), encoding="utf-8").read()
        plist = open(os.path.join(ROOT, "ops", "launchd", "net.citizengo.parlmonitor.hr-sabor-transcribe.plist"),
                     encoding="utf-8").read()
        self.assertIn("# mini_run: own-lane hr-sabor", job.splitlines())
        self.assertIn("python3 tools/hr_sabor.py nightly", job)
        for writer in ("--push", "db_state.py", "raw_state.py"):
            self.assertNotIn(writer, job)
        self.assertIn("<string>hr-sabor-transcribe</string>", plist)
        hour = re.search(r"<key>Hour</key><integer>(\d+)</integer><key>Minute</key><integer>(\d+)", plist)
        self.assertEqual(("0", "45"), hour.groups())
        self.assertNotIn("<key>Weekday</key>", plist)


if __name__ == "__main__":
    unittest.main()
