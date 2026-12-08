"""Mexico's Senado by name and day (file_clips.mx_sen_floor): the Canal del Congreso's video of the session,
heard on the Mini on request, and the chair's "tiene el uso de la palabra" read for the senator."""

import datetime
import json
import unittest

from src import file_clips as fc
from src import heard

VIDEOS = [
    {"id": 901, "title": "02-12-2026 Sesión Ordinaria del Senado de la República.", "duration": "03:59:37:37",
     "customCreatedAt": "2026-12-02", "allowDownload": True},
    {"id": 902, "title": "02/12/2026 Sesión Ordinaria de la H. Cámara de Diputados.", "duration": "05:00:00:00",
     "customCreatedAt": "2026-12-02", "allowDownload": True},
]


def get(url):
    assert url.endswith("/api/videos"), url
    return json.dumps(VIDEOS).encode()


def said(text, at=0.0, step=0.5):
    return [(at + n * step, w) for n, w in enumerate(text.split())]


WORDS = said("gracias se concede el uso de la palabra a la senadora lilly téllez "
             + "muchas gracias presidenta esta reforma ataca a la familia " * 20
             + "gracias senadora tiene el uso de la palabra el senador ricardo monreal adelante")


class MexicanSenateTests(unittest.TestCase):
    TEXT = "clip Lilly Téllez in the Mexican Senate on 2 December"

    def test_queued_from_the_senate_video(self):
        asked = []

        def ask(key, source, label, tag=None, seconds=None):
            asked.append((key, source["url"], seconds))
            raise heard.Queued("Queued: %s" % label)
        with self.assertRaises(heard.Queued):
            fc.mx_sen_floor({"text": self.TEXT}, None, today=datetime.date(2026, 12, 7), get=get,
                            heard_words=lambda k: None, ask=ask)
        self.assertEqual([("mx-sen-2026-12-02", "https://vod.canaldelcongreso.gob.mx/api/videos/901/stream?resolution=720p",
                           14377.0)], asked)

    def test_found_once_heard(self):
        req = fc.mx_sen_floor({"text": self.TEXT}, None, today=datetime.date(2026, 12, 7), get=get,
                              heard_words=lambda k: WORDS)
        self.assertEqual(("isilive", "mx"), (req["kind"], req["country"]))
        self.assertTrue(5 < req["from_s"] < 8 and req["to_s"] > req["from_s"] + 60)
        self.assertIn("Senado de la República", req["found"])

    def test_deputies_left_to_mx_floor(self):
        self.assertIsNone(fc.mx_sen_floor({"text": "clip Laura Hernández García on 19 November, Mexico"}, None))


if __name__ == "__main__":
    unittest.main()
