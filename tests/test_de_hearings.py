"""The Bundestag's committee hearings (src/de_hearings.py), from the captions of the rail hearing of 8 December 2026."""

import datetime
import unittest

from src import de_hearings as dh
from src import es_youtube as yt
from src import file_clips as fc

FILL = " ".join("die Strecke wird nach der Planung der Bahn in zehn Jahren gebaut".split() * 6)


def words(text, step=0.5):
    return [(i * step, w) for i, w in enumerate(text.split())]


class Turns(unittest.TestCase):
    def test_the_chair_names_the_group_and_the_member(self):
        w = words("Vielen Dank. Dann ist als nächste die AfD Fraktion dran und der Abgeordnete Lars Heise. Bitte sehr. Vielen "
                  "Dank, Herr Vorsitzender. " + FILL + " Dann wäre die Fraktion Die Linke dran und der Abgeordnete Vincent "
                  "Glaser. Vielen Dank für das Wort. " + FILL)
        (lo, hi, heard), = dh.turns(w, "Lars Haise")
        self.assertEqual((heard, lo), ("lars heise", 8.5))
        self.assertTrue(40 < hi < 55, hi)
        self.assertEqual(len(dh.turns(w, "Vincent Glaser")), 1)

    def test_one_spoken_about_or_asked_is_not_given_the_floor(self):
        for said in ("Herr Donth hat ja gerade nach Maßnahmen gefragt. ", "Meine Frage geht an Herrn Donth. Vielen Dank. ",
                     "Vielen Dank, Herr Donth. Bitte sehr. "):
            self.assertEqual(dh.turns(words(said + FILL * 2), "Michael Donth"), [], said)

    def test_a_turn_is_held_to_three_minutes(self):
        (lo, hi, _h), = dh.turns(words("Herr Glaser, bitte sehr. " + FILL * 8), "Vincent Glaser")
        self.assertEqual(hi - lo, dh.LONGEST)

    def test_another_groups_member_of_nearly_the_name_is_not_theirs(self):
        w = words("Die AfD als Oppositionsfraktion startet mit dem Kollegen Gläser. Bitteschön. Vielen Dank. " + FILL)
        self.assertEqual(dh.turns(w, "Vinzenz Glaser", "Die Linke"), [])
        self.assertEqual(dh.turns(w, "Vinzenz Glaser", "", ["Ronald Gläser", "Vinzenz Glaser"]), [])
        self.assertEqual(len(dh.turns(w, "Ronald Gläser", "AfD", ["Ronald Gläser", "Vinzenz Glaser"])), 1)

    def test_the_committee_asked_for(self):
        self.assertEqual(dh.about("clip Lars Haise im Verkehrsausschuss on 8 December 2026, Bundestag", "Lars Haise"), {"verkehr"})
        self.assertEqual(dh.about("clip X im Ausschuss für Kultur und Medien am 8. Dezember"), {"kultur", "medien"})
        self.assertEqual(dh.about("clip X in der Anhörung zur BAföG-Novelle on 8 December"), {"bafog", "novelle"})
        opening = words("Ich begrüße Sie zur 45. Sitzung des Verkehrsausschusses")
        self.assertTrue(dh.fits({"verkehr"}, "Anhörung zur Bahn-Neubaustrecke", opening))
        self.assertFalse(dh.fits({"verkehr"}, "32. Sitzung des Ausschusses für Kultur und Medien", []))

    def test_the_named_committees_video_wins_over_an_earlier_one(self):
        said = "Herr Haise, bitte sehr. Vielen Dank, Herr Vorsitzender. " + FILL
        heard = {"k": words(said), "v": words("Willkommen zur Sitzung des Verkehrsausschusses. " + said)}
        real = yt.streamed_on
        yt.streamed_on = lambda *_a, **_k: [("k", "32. Sitzung des Ausschusses für Kultur"), ("v", "Anhörung zur Bahn")]
        listing, yt.listing = yt.listing, lambda *_a, **_k: []
        try:
            got = yt.speeches(yt.HEARINGS, datetime.date(2026, 12, 8), "Lars Haise", list_fn=yt.listing, hearing={"about": {"verkehr"}},
                              captions_fn=lambda v, *_a: heard[v])
        finally:
            yt.streamed_on, yt.listing = real, listing
        self.assertEqual([k["video"] for k in got], ["v"])


class Asked(unittest.TestCase):
    def test_a_hearing_is_asked_for_and_the_floor_is_not(self):
        asked = []

        def speeches(cc, day, name, **_):
            asked.append(cc)
            return [{"video": "iOYuLUAue28", "title": "Anhörung zur Bahn-Neubaustrecke Frankfurt – Mannheim", "at": 2213.0,
                     "end": 2393.0, "heard": "lars heise"}]
        for text in ("clip Lars Haise in der Anhörung im Verkehrsausschuss on 8 December 2026, Bundestag",
                     "clip Lars Haise on 8 December 2026, Bundestag"):
            req = fc.es_yt_floor({"text": text}, None, today=datetime.date(2026, 12, 15), src={}, speeches=speeches)
            self.assertEqual(req["country"], "de")
        self.assertEqual(asked, [yt.HEARINGS, "de"])

    def test_a_hearing_put_up_days_later_is_found(self):
        dates = {"a": 11, "b": 9, "c": 9, "d": 4}
        listed = lambda *_a: [(k, "Anhörung zur BAföG-Novelle") for k in "abcd"]
        got = yt.streamed_on(yt.HEARINGS, datetime.date(2026, 12, 8), "x", "de",
                             lambda v, _l=None: (datetime.date(2026, 12, dates[v]), 60.0), listed, within=yt.PUT_UP_WITHIN)
        self.assertEqual([v for v, _t in got], ["a", "b", "c"])


if __name__ == "__main__":
    unittest.main()
