"""Spanish chambers fetched from their own YouTube channels (src/es_youtube.py), 4 December 2026. Caption
shapes as YouTube served them for the Asamblea Regional de Murcia's sitting of 11 November 2026; no network."""

import datetime
import unittest

from src import es_youtube as yt
from src import file_clips as fc


def captions(text_at):
    """[(seconds, text)] -> json3 with one word per segment."""
    events = []
    for t, text in text_at:
        events.append({"tStartMs": int(t * 1000),
                       "segs": [{"utf8": w + " ", "tOffsetMs": k * 300} for k, w in enumerate(text.split())]})
    return {"events": events}


SITTING = yt.words_of(captions([
    (1000, "que por el grupo parlamentario Vox formulará don Rubén Martínez Alpañez, que tiene la palabra."),
    (1020, "Hola, señor López Miras, la huelga de hoy"),
    (1120, "Muchas gracias. Señor presidente, tiene la palabra para contestar."),
    (1220, "Gracias, señor Martínez Alpañez. tiene la palabra para repreguntar o replicar."),
    (1400, "Gracias, señor presidente. Tiene la palabra para dúplica."),
    (3600, "Ruo silencio, señorías. Señor Martínez Nieto tiene la palabra. Quiero comenzar"),
    (4050, "La palabra escena despista, pero pretende desarrollar."),
    (4100, "Gracias, señor Antelo. El señor presidente tiene la palabra."),
]))


class Turns(unittest.TestCase):
    def test_the_floor_given_to_the_member(self):
        got = yt.turns(SITTING, "Rubén Martínez Alpañez")
        self.assertEqual([(round(a), round(b)) for a, b in got], [(1005, 1122), (1223, 1401)])

    def test_another_member_of_the_same_first_surname_is_not_them(self):
        self.assertNotIn(3604, [round(a) for a, _b in yt.turns(SITTING, "Rubén Martínez Alpañez")])

    def test_thanks_before_the_president_is_given_the_floor(self):
        self.assertEqual(yt.turns(SITTING, "José Ángel Antelo"), [])

    def test_the_sitting_by_its_day_in_the_title(self):
        listing = [("a", "20261111 SESIÓN PLENARIA"), ("b", "20261111 Comisión de Economía"),
                   ("c", "PLE DEL PARLAMENT de dia 17/11/2026 a les 10:00 hores"), ("d", "Plens 03/12/26 09:00"),
                   ("e", "Sesión Plenaria - 3/12/2026"), ("f", "Sesión Plenaria - 13/12/2026")]
        self.assertEqual([i for i, _t in yt.on_day(listing, datetime.date(2026, 11, 11))], ["a", "b"])
        self.assertEqual([i for i, _t in yt.on_day(listing, datetime.date(2026, 11, 17))], ["c"])
        self.assertEqual([i for i, _t in yt.on_day(listing, datetime.date(2026, 12, 3))], ["d", "e"])

    def test_a_link_with_times(self):
        self.assertEqual(yt.linked("clip <https://www.youtube.com/watch?v=TbilEaNcwTk> from 17:00 to 18:40"),
                         ("TbilEaNcwTk", 1020.0, 1120.0))
        self.assertEqual(yt.linked("clip https://youtu.be/TbilEaNcwTk?t=1020 to 18:40"), ("TbilEaNcwTk", 1020.0, 1120.0))
        self.assertIsNone(yt.linked("clip Rubén Martínez Alpañez on 11 November, Murcia"))


class Requests(unittest.TestCase):
    def test_by_name_and_day(self):
        def speeches(cc, day, name):
            self.assertEqual((cc, day), ("es-mu", datetime.date(2026, 11, 11)))
            return [{"video": "TbilEaNcwTk", "title": "20261111 SESIÓN PLENARIA", "at": 1005.0, "end": 1121.0}]
        req = fc.es_yt_floor({"text": "clip Rubén Martínez Alpañez on 11 November, Murcia"}, None,
                             today=datetime.date(2026, 12, 4), src={}, speeches=speeches)
        self.assertEqual((req["kind"], req["country"], req["video"]), ("es-youtube", "es-mu", "TbilEaNcwTk"))
        self.assertEqual((req["from_s"], req["to_s"]), (1005.0, 1123.0))   # from after the handover
        self.assertEqual(req["date"], "2026-11-11")                        # the sitting, not today
        self.assertEqual(req["member"]["house"], "Asamblea Regional de Murcia")

    def test_a_link_from_a_chambers_own_channel_only(self):
        req = fc.es_yt_floor({"text": "clip https://www.youtube.com/watch?v=SdJiBzSiQI8 from 1:00:00 to 1:02:00"},
                             None, src={}, channel_of=lambda v: "UCeaOTM-Usz7hp4t43t6Kt2A")
        self.assertEqual((req["country"], req["from_s"], req["to_s"]), ("es-ct", 3600.0, 3720.0))
        self.assertIsNone(fc.es_yt_floor({"text": "clip https://www.youtube.com/watch?v=abcdefghijk from 1:00 to 2:00"},
                                         None, src={}, channel_of=lambda v: "UCsomeoneelse"))

    def test_the_chambers_are_named(self):
        self.assertEqual(fc.named_country("clip X on 17 November, Baleares"), "es-ib")
        self.assertEqual(fc.named_country("clip X on 3 December, Catalunya"), "es-ct")
        self.assertEqual(fc.named_country("clip X on 3 December, Castilla-La Mancha"), "es-cm")


if __name__ == "__main__":
    unittest.main()
