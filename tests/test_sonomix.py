"""Vaud's, Fribourg's and Neuchâtel's Grands Conseils on Sonomix's archive (src/sonomix.py), in the words heard of Vaud's
sitting of 24 November 2026."""

import datetime
import unittest

from src import file_clips as fc
from src import heard
from src import sonomix as sx

DAY = datetime.date(2026, 11, 24)
FILM = "https://play.vod2.infomaniak.com/single/1jijk03uqxfyx/1jhvl2uqemvp2/1jijk03uqxg54"


def get(url, data=None):
    if "chaine=4&date=2026-11" in url:
        return ('<a href="/fr/seance/gcvd/gcvd_2026-11-24_14-00.html"></a><a href="/fr/seance/gcvd/gcvd_2026-11-17_14-00.html"></a>')
    if url.endswith("gcvd_2026-11-24_14-00.html"):
        return ('<video><source src="%s" type="video/mp4"></video><div data-time="3022"></div><div data-time="3198"></div>' % FILM)
    raise OSError(url)


def said(text, at, step=0.35):
    return [(at + i * step, w) for i, w in enumerate(text.split())]


WORDS = (said("Comme convenu, je passe maintenant la parole à notre collègue Mathilde Maranda pour une prise de parole personnelle d'une "
              "durée de trois minutes, s'il vous plaît. " + "Merci madame la présidente chers collègues " * 60, 3024)
         + said("sur ce rapport, mais au préalable, je cède la parole au rapporteur de cette commission, Monsieur le député David Vogel, "
                "pour " + "le rapport de la commission " * 40, 3212))


class Vaud(unittest.TestCase):
    def ask(self, name, words=WORDS, **kw):
        return fc.us_heard_floor({"text": "clip %s in the Grand Conseil de Vaud on 24 November 2026" % name}, None,
                                 today=datetime.date(2026, 12, 16), src={}, get=get, heard_words=lambda _k: words, **kw)

    def test_a_name_spelt_by_ear_ends_at_the_next_chapter(self):
        req = self.ask("Mathilde Marendaz")
        self.assertEqual(("ch-vd", "isilive", FILM), (req["country"], req["kind"], req["source"]["mp4"]))
        self.assertTrue(3027 < req["from_s"] < 3032, req["from_s"])
        self.assertEqual(3198.0, req["to_s"])
        self.assertIn('heard as "Maranda"', req["found"])

    def test_another_member_of_the_surname_is_not_them(self):
        self.assertEqual("David Vogel", self.ask("David Vogel")["name"])
        with self.assertRaisesRegex(ValueError, "couldn't hear"):
            self.ask("Pierre Vogel")

    def test_a_compound_surname_heard_as_one_word(self):          # Fribourg, 18 December 2026: "Pythoud-Gaillard"
        words = said("Je donne la parole à la rapporteure de la commission spéciale de validation, Chantal Pitougaillard, "
                     "vous avez la parole. " + "Merci Monsieur le Président chers collègues " * 40, 3024)
        req = self.ask("Chantal Pythoud-Gaillard", words=words)
        self.assertIn('heard as "Pitougaillard"', req["found"])
        with self.assertRaisesRegex(ValueError, "couldn't hear"):
            self.ask("Chantal Pythoud-Rossier", words=words)

    def test_unheard_is_queued(self):
        asked = []

        def ask(key, source, label, tag=None, seconds=None):
            asked.append((key, source))
            raise heard.Queued("queued")
        with self.assertRaises(heard.Queued):
            self.ask("Mathilde Marendaz", words=None, ask=ask)
        self.assertEqual([("ch-vd-2026-11-24-0", {"url": FILM, "lang": "fr"})], asked)

    def test_named(self):
        for text, cc in (("clip X in the Grand Conseil de Fribourg", "ch-fr"), ("clip X in the Grand Conseil de Neuchâtel", "ch-ne"),
                         ("clip X in the Grand Conseil vaudois", "ch-vd"), ("clip X in the Grand Conseil du Valais", "ch-vs")):
            self.assertEqual(cc, fc.named_country(text))
