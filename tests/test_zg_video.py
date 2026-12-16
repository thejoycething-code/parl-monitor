"""Zug's Kantonsrat by name (src/zg_video.py), in the words of its subtitles of 30 April 2026."""

import datetime
import json
import unittest

from src import file_clips as fc
from src import heard
from src import zg_video as zg

MP4 = "https://kantonzug.euvideocdn.com/videos/vid1/1/video/mp4/video-720p.mp4"
PAGE = (r'{\"text\":\"17. Dezember 2026 - Vormittag\",\"href\":\"https://kantonzug.euvideocdn.com/player/index.html?live=aaa\"},'
        r'{\"text\":\"30. April 2026 - Nachmittag\",\"href\":\"https://kantonzug.euvideocdn.com/player/index.html?live=bbb\"},'
        r'{\"text\":\"26. März 2026 – Vormittag\",\"href\":\"https://kantonzug.euvideocdn.com/player/index.html?live=ccc\"}')
LINES = (
    "Ich gebe das Wort dem Motionär, Herr Kantonsrat Alexander Haslemann.", "Herr Präsident, besten Dank.") + (
    "Zuerst besten Dank der Regierung für die Antwort.",) * 12 + (
    "Wir kommen zur SP-Fraktion. Frau Kantonsrätin Barbara Gysel hat das Wort.", "Geschätztes Präsidium, liebe alle.") + (
    "Zu meiner Interessenbindung als Stadträtin.",) * 12 + (
    "Danke. Für die GLP spricht Kantonsrat Reto Vogel.", "Danke, Herr Präsident, geschätzte Damen und Herren.") + (
    "Die Motion ist gut gemeint.",) * 12 + (
    "Kantonsrat Thomas Gander hat das Wort für die FDP. Er verzichtet.",
    "Ich gebe einer Vertretung der Postulierenden das Wort, Herr Kantonsrat Patrick Iten.", "Vielen Dank.") + (
    "Wenn ich Kantonsrat Vogel richtig verstehe, ist genau das das Wort, das hier das Richtige ist.",) * 12


def stamp(s):
    return "%02d:%02d:%06.3f" % (s // 3600, s % 3600 // 60, s % 60)


VTT = "WEBVTT\n\n" + "\n\n".join("%d\n%s --> %s\n%s" % (n + 1, stamp(100 + n * 5), stamp(104 + n * 5), t) for n, t in enumerate(LINES))


def get(url, data=None):
    if url == zg.PAGE:
        return PAGE
    if url.endswith("/live/bbb/data.json"):
        return json.dumps({"archiveVideo": "vid1"})
    if url.endswith("/live/aaa/data.json"):
        return json.dumps({"state": "SCHEDULED"})
    if url.endswith("/videos/vid1/data.json"):
        return json.dumps({"duration": 11002.9, "src": {"mp4": [{"name": "1080p", "url": "x"}, {"name": "720p", "url": MP4}]},
                           "texttracks": [{"language": "de-DE", "url": "https://kantonzug.euvideocdn.com/t.vtt"}]})
    if url.endswith("/t.vtt"):
        return VTT
    raise OSError(url)


class Zug(unittest.TestCase):
    def ask(self, name, day="30 April 2026"):
        return fc.us_heard_floor({"text": "clip %s in the Kantonsrat of Zug on %s" % (name, day)}, None,
                                 today=datetime.date(2026, 12, 16), src={}, get=get)

    def starts(self, line):
        return 100 + 5 * LINES.index(line)

    def test_the_days_players(self):
        got = zg.players(PAGE)
        self.assertEqual([("bbb", "Nachmittag")], got[datetime.date(2026, 4, 30)])
        self.assertEqual([("ccc", "Vormittag")], got[datetime.date(2026, 3, 26)])

    def test_called_before_and_after_the_word(self):
        req = self.ask("Barbara Gysel")
        self.assertEqual(("ch-zg", MP4), (req["country"], req["source"]["mp4"]))
        self.assertAlmostEqual(self.starts("Geschätztes Präsidium, liebe alle."), req["from_s"], delta=1)
        self.assertAlmostEqual(self.starts("Danke. Für die GLP spricht Kantonsrat Reto Vogel."), req["to_s"], delta=4)
        self.assertAlmostEqual(self.starts("Danke, Herr Präsident, geschätzte Damen und Herren."), self.ask("Reto Vogel")["from_s"], delta=1)
        self.assertAlmostEqual(self.starts("Vielen Dank."), self.ask("Patrick Iten")["from_s"], delta=1)

    def test_a_name_spelt_by_ear_is_told(self):
        self.assertIn('heard as "Haslemann"', self.ask("Alexander Haslimann")["found"])

    def test_one_who_passes_or_was_not_called_is_refused(self):
        for name in ("Thomas Gander", "Beat Vogel", "Hans Muster"):
            with self.assertRaisesRegex(ValueError, "couldn't hear"):
                self.ask(name)

    def test_a_day_not_yet_sat(self):
        with self.assertRaisesRegex(ValueError, "no floor session"):
            self.ask("Barbara Gysel", "17 December 2026")


if __name__ == "__main__":
    unittest.main()
