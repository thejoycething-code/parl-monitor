"""The Mexican Congress's committees on the Canal del Congreso, by name and day, heard on the Mini
(src/mx_canal_committees.py), against the Canal's list of 14 and 15 December 2026."""

import datetime
import os
import unittest

from src import file_clips as fc
from src import heard
from src import mx_canal as mxc
from src import mx_canal_committees as mk

HERE = os.path.join(os.path.dirname(__file__), "fixtures", "mx_canal_committees")
DAY = datetime.date(2026, 12, 15)


def get(url, timeout=None):
    if url == mxc.API + "/videos":
        with open(os.path.join(HERE, "videos-2026-12-20.json"), "rb") as fh:
            return fh.read()
    raise AssertionError("not fetched in these tests: %s" % url)


def said(text, at, step=0.4):
    return [(at + i * step, w) for i, w in enumerate(text.split())]


WORDS = (said("Gracias. Tiene el uso de la voz la diputada Merilyn Gómez Pozos, hasta por cinco minutos. "
              + "Compañeras y compañeros, el presupuesto " * 40, 900)
         + said("Muchas gracias, diputada. Tiene el uso de la palabra el diputado Ricardo Astudillo. " + "Gracias presidente " * 20, 1060))


class Canal(unittest.TestCase):
    def test_the_days_committee_meetings(self):
        got = mk.sitting("mx-com", DAY, get=get)
        self.assertEqual(3, len(got))
        self.assertTrue(all("Comisi" in t for _u, _s, t in got))
        self.assertTrue(got[0][0].startswith(mxc.API + "/videos/"))
        self.assertEqual([], mk.sitting("mx-com", datetime.date(2026, 12, 14), get=get))     # concerts and a forum

    def test_keyed_by_the_video(self):
        self.assertEqual("mx-com-3927", mk.key_of("mx-com", mxc.stream(3927)))


class Request(unittest.TestCase):
    def ask(self, text, words=WORDS, **kw):
        return fc.us_heard_floor({"text": text}, None, today=datetime.date(2026, 12, 20), src={}, get=get,
                                 heard_words=lambda _k: words, **kw)

    def test_a_turn_by_the_chairs_handover(self):
        req = self.ask("clip Merilyn Gómez Pozos at Mexico's Chamber of Deputies budget committee on 15 December")
        self.assertEqual("mx-com", req["country"])
        self.assertTrue(900 < req["from_s"] < 912, req["from_s"])

    def test_the_plenary_route_leaves_it(self):
        self.assertIsNone(fc.mx_floor({"text": "clip Merilyn Gómez Pozos at Mexico's budget committee on 15 December"}, None))

    def test_unheard_is_queued(self):
        asked = []
        with self.assertRaises(heard.Queued):
            self.ask("clip Merilyn Gómez Pozos at Mexico's Chamber of Deputies budget committee on 15 December",
                     words=None, ask=lambda k, *a, **kw: asked.append(k) or (_ for _ in ()).throw(heard.Queued("q")))
        self.assertEqual(["mx-com-3927"], asked)          # the budget committee, not the Comisión Permanente

    def test_no_committee_named_hears_the_days_meetings(self):
        self.assertEqual(3, len(mk.sitting("mx-com", DAY, get=get, text="at Mexico's committee")))

    def test_the_first_surname_alone(self):
        words = said("Gracias. Se concede el uso de la voz a la diputada Laura Hernández del partido Morena. "
                     + "Compañeras y compañeros " * 40, 500)
        req = self.ask("clip Laura Hernández García at Mexico's Chamber of Deputies budget committee on 15 December", words=words)
        self.assertTrue(500 < req["from_s"] < 510, req["from_s"])


def roster(*names):
    import sqlite3
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE mx_members (member_key TEXT, legislature INTEGER, name TEXT)")
    conn.executemany("INSERT INTO mx_members VALUES (?, 66, ?)", [(str(i), n) for i, n in enumerate(names)])
    return conn


class SecondGivenName(unittest.TestCase):
    WORDS = said("Gracias. Tiene el uso de la voz la diputada Cristina Márquez del PAN. " + "Muy buenos días " * 40, 1664)

    def test_called_by_the_second_given_name(self):
        conn = roster("Márquez Alcalá Laura Cristina", "Hernández García Laura")
        req = fc.us_heard_floor({"text": "clip Laura Cristina Márquez Alcalá at Mexico's Chamber of Deputies budget committee on 15 December"},
                                conn, today=datetime.date(2026, 12, 20), src={}, get=get,
                                heard_words=lambda _k: self.WORDS)
        self.assertTrue(1664 < req["from_s"] < 1675, req["from_s"])
        self.assertIn("Cristina Márquez", req["found"])

    def test_not_when_two_deputies_share_it(self):
        conn = roster("Márquez Alcalá Laura Cristina", "Márquez Pérez Ana Cristina")
        with self.assertRaises(ValueError):
            fc.us_heard_floor({"text": "clip Laura Cristina Márquez Alcalá at Mexico's Chamber of Deputies budget committee on 15 December"},
                              conn, today=datetime.date(2026, 12, 20), src={}, get=get,
                              heard_words=lambda _k: self.WORDS)

    def test_not_without_a_roster(self):
        self.assertFalse(fc._mx_alone(None, "Cristina", "Márquez"))
