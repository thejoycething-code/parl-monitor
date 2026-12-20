"""A named clip request that finds no turn never answers a flat "they didn't speak" (17 December 2026).

James Bot told a campaigner that Cecilia Moreau wasn't given the floor in Argentina's Diputados on 16 December. She was,
with "Sí, diputada Moroa." (src/latam_turns.py now reads that). The words below are the YouTube captions of that
sitting, as served; no network."""

import datetime
import sqlite3
import unittest

from src import ar_store
from src import es_youtube as yt
from src import file_clips as fc
from src import latam_turns as lt

ASK = ("<@U0CLE85KQEQ> clip of Cecilia Moreau, Agentina’s MP’s speech during the Ley de Defensa de la "
       "Soberanía Nacional debate at the Congress. Yesterday Wednesday 15 preaching against the law")
TODAY = datetime.date(2026, 12, 17)
PART1 = "\U0001f1e6\U0001f1f7 SESIÓN ESPECIAL: 16 de diciembre de 2026 - Diputados Argentina - 1ra. Parte"


def said(text, t0=0.0, step=0.4):
    return [(t0 + k * step, w) for k, w in enumerate(text.split())]


HER_TURN = said("Queda rechazada la moción. Sí, diputada Moroa. Sí, comenzamos. Sí. Muy breve, presidente. Mire, yo hay "
                "cosas que tienen que ver con la condición humana. Hoy la Cámara de Diputados está dando un espectáculo "
                "dantesco. Le pido al Bloque de la Libertad Avanza que no encubra. Investigar qué está pasando en el PAMI. "
                "Gracias. En consideración los dictámenes. Tiene la palabra la diputada Giselle Castelnuevo. Muchas "
                "gracias, señor presidente.", 2880.0)
ROLL_CALL = said("Afirmativo, diputado Carlos García. Afirmativo. Afirmativo, diputada Cecilia Moró. Negativo, diputada "
                 "Dorotea Salzman. Negativo. Diputada Tolosa Paz. Negativo.", 18260.0)
SOBERANIA = said("Tiene la palabra el diputado Nicolás Mayoraz. Gracias, presidente. La ley de defensa de la soberanía "
                 "nacional protege Malvinas.", 30000.0)


def conn():
    c = sqlite3.connect(":memory:")
    ar_store.ensure_schema(c)
    c.execute("INSERT INTO ar_members (member_key, chamber, name, bloc, current) VALUES ('dip/1','diputados',"
              "'MOREAU, CECILIA','UNIN POR LA PATRIA',1)")
    return c


def sitting(words, days=(datetime.date(2026, 12, 16),)):
    """A fake `speeches` over one sitting's words, the latam way, filling `notes` as the real one does."""
    asked = []

    def speeches(cc, day, name, notes=None, **_kw):
        asked.append(day)
        if day not in days:
            if notes is not None:
                notes.setdefault("sittings", [])
            return []
        if notes is not None:
            notes["sittings"] = [PART1]
        yt._note(notes, "7OvVQxCbTyM", PART1, words, name)
        return yt.latam_found("7OvVQxCbTyM", PART1, words, name, [])
    speeches.asked = asked
    return speeches


class Found(unittest.TestCase):
    def test_her_short_handover_is_found_and_the_reply_says_what_to_check(self):
        req = fc.es_yt_floor({"text": ASK}, conn(), today=TODAY, src={}, speeches=sitting(HER_TURN + ROLL_CALL + SOBERANIA))
        self.assertEqual(("ar-dip", "7OvVQxCbTyM"), (req["country"], req["video"]))
        self.assertAlmostEqual(2883, req["from_s"], delta=2)
        self.assertIn("Your message says Wednesday 15, but I found the turn on Wednesday 16 December", req["found"])
        self.assertIn("doesn't mention", req["found"])                 # PAMI, not the Soberanía bill
        self.assertIn("soberania", req["found"])

    def test_a_speech_on_the_subject_asked_carries_no_topic_warning(self):
        words = said("Sí, diputada Moroa. Sí, comenzamos. Muy breve, presidente. Esta ley de defensa de la soberanía "
                     "nacional es un error. Gracias. Tiene la palabra el diputado Ferraro. Gracias, presidente.", 100.0)
        req = fc.es_yt_floor({"text": ASK}, conn(), today=TODAY, src={}, speeches=sitting(words + SOBERANIA))
        self.assertNotIn("doesn't mention", req["found"])


class NotFound(unittest.TestCase):
    def test_only_a_vote_says_so_and_never_flatly_that_she_did_not_speak(self):
        with self.assertRaises(ValueError) as e:
            fc.es_yt_floor({"text": ASK}, conn(), today=TODAY, src={}, speeches=sitting(ROLL_CALL + SOBERANIA))
        msg = str(e.exception)
        self.assertIn("came up only in a vote", msg)
        self.assertIn("5:04:2", msg)
        self.assertIn(PART1, msg)
        self.assertIn("send the video link and times", msg)
        self.assertIn("16 December or 15 December", msg)               # the day she wrote was tried too

    def test_a_name_heard_outside_a_handover_is_offered_with_its_link(self):
        words = said("Bueno, ahora la diputada Moroa quiere decir algo sobre esto sin que nadie le diera la palabra hoy", 600.0)
        with self.assertRaises(ValueError) as e:
            fc.es_yt_floor({"text": ASK}, conn(), today=TODAY, src={}, speeches=sitting(words + SOBERANIA))
        self.assertIn('Closest: "Moroa" heard 10:0', str(e.exception))
        self.assertIn("https://www.youtube.com/watch?v=7OvVQxCbTyM", str(e.exception))

    def test_no_sitting_that_day_tries_the_nearest_days_and_says_which(self):
        found = sitting(HER_TURN, days=(datetime.date(2026, 12, 16),))
        req = fc.es_yt_floor({"text": "clip Cecilia Moreau on 14 December, Argentina"}, conn(), today=TODAY, src={},
                             speeches=found)
        self.assertEqual("2026-12-16", req["date"])
        self.assertIn("I used the nearest sitting, Wednesday 16 December", req["found"])
        self.assertEqual(datetime.date(2026, 12, 14), found.asked[0])

    def test_no_sitting_anywhere_asks_for_the_day(self):
        with self.assertRaises(ValueError) as e:
            fc.es_yt_floor({"text": "clip Cecilia Moreau on 10 December, Argentina"}, conn(), today=TODAY, src={},
                           speeches=sitting(HER_TURN))
        self.assertIn("I couldn't find a sitting", str(e.exception))


class HeardAt(unittest.TestCase):
    """Where a name is heard outside a handover, from three members of that sitting."""

    def test_a_roll_call_is_marked_as_a_vote(self):
        got = lt.heard_at(ROLL_CALL, "Cecilia Moreau")
        self.assertEqual([("Moró", True)], [(h["heard"], h["vote"]) for h in got])

    def test_common_words_near_the_name_are_not_heard_as_it(self):
        words = said("las operaciones con el oro del Banco Central. Lo digo de este modo porque", 10.0)
        self.assertEqual([], lt.heard_at(words, "Cecilia Moreau"))

    def test_other_members_given_the_floor_shortly(self):        # same sitting, 16 December 2026
        for text, name in (("Resulta afirmativo. Sí, diputado Ferraro. Presidente, a ver, los call un poquito", "Maximiliano Ferraro"),
                           ("capítulo dos. Sí, diputado Martínez. Sí, presidente. Tengo la obligación de volver", "Germán Martínez"),
                           ("Sí, claro. Adelante, diputado Ritondo. Sí, presidente. Por fin, por favor, silencio.", "Cristian Ritondo")):
            got, _alike = lt.turns(said(text), name)
            self.assertEqual(1, len(got), name)


if __name__ == "__main__":
    unittest.main()


class TitlesInOtherLanguages(unittest.TestCase):      # 20 December 2026: "clip deputada X ..." asked nobody
    def test_a_title_before_the_name_is_dropped(self):
        for text, name in (("clip deputada Fátima Canuto na Assembleia Legislativa de Alagoas on 18 December 2026", "Fátima Canuto"),
                           ("clip diputado Germán Martínez on 16 December, Argentina", "Germán Martínez"),
                           ("clip députée Sophie Michaud Gigon au Grand Conseil", "Sophie Michaud Gigon"),
                           ("clip of Cecilia Moreau, Argentina", "Cecilia Moreau")):
            self.assertEqual(name, fc._asked_name(text))
