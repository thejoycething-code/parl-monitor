"""Quebec's National Assembly committees by name and day, from the Assembly's own video archive (22 December 2026)."""

import datetime
import os
import unittest

from src import file_clips as fc
from src import heard
from src import qc_committees as qc

HERE = os.path.join(os.path.dirname(__file__), "fixtures", "qc")
RIDINGS = [("André Albert Morin", "Acadie"), ("Michelle Setlakwe", "Mont-Royal–Outremont"),
           ("Julie White", "Jean-Talon"), ("Madeleine Féquière", "Chomedey")]


def read(name):
    with open(os.path.join(HERE, name), "rb") as fh:
        return fh.read()


class FakeSite:
    def __init__(self):
        self.asked = []

    def search(self, day):
        self.asked.append(day)
        return read("search-2026-06-02.json")

    def get(self, url):
        return read("sitting-113605.html")


WORDS_TEXT = ("Est-ce qu'il y a d'autres interventions concernant des motions préliminaires? M. le député d'Acadie, "
              "s'il vous plaît. Merci, M. le Président. Alors, je voudrais déposer une motion préliminaire "
              + "sur la constitution du Québec " * 40 + "Merci. Mme la députée de Mont-Royal–Outremont. "
              "Merci, M. le Président. " + "les droits des Québécois " * 30)


def words():
    return [(600 + i * 0.5, w) for i, w in enumerate(WORDS_TEXT.split())]


class Archive(unittest.TestCase):
    def test_meetings_and_media(self):
        got = qc.meetings(read("search-2026-06-02.json"))
        self.assertEqual(["113547", "113569", "113605"], [m["id"] for m in got])
        self.assertEqual("Institutions", got[2]["committee"])
        self.assertTrue(got[2]["url"].endswith("AudioVideo-113605.html"))
        self.assertEqual("https://www.assnat.qc.ca/video/43_3/CI/20260602_CI_193037.mp4", qc.media(read("sitting-113605.html")))

    def test_the_committee_named(self):
        got = qc.meetings(read("search-2026-06-02.json"))
        self.assertEqual(["113605"], [m["id"] for m in qc.chosen(got, "clip X at the Commission des institutions on 2 June")])
        self.assertEqual(["113569"], [m["id"] for m in qc.chosen(got, "clip X at Quebec's health committee on 2 June")])
        self.assertEqual(3, len(qc.chosen(got, "clip X at a Quebec committee on 2 June")))


class Floor(unittest.TestCase):
    TEXT = "clip André Albert Morin at the Quebec Commission des institutions on 2 June"

    def test_not_ours(self):
        self.assertIsNone(fc.qc_com_floor({"text": "clip André Albert Morin in Quebec's National Assembly on 2 June"},
                                          None, today=datetime.date(2026, 12, 22), ridings=RIDINGS, site=FakeSite()))
        self.assertIsNone(fc.qc_com_floor({"text": "clip Jane Doe at the Senate health committee on 2 June"},
                                          None, today=datetime.date(2026, 12, 22), ridings=RIDINGS, site=FakeSite()))

    def test_queued_first(self):
        asked = []

        def ask(key, source, label, tag=None, seconds=None):
            asked.append((key, source, label))
            raise heard.Queued("Queued")
        with self.assertRaises(heard.Queued):
            fc.qc_com_floor({"text": self.TEXT}, None, today=datetime.date(2026, 12, 22), ridings=RIDINGS,
                            site=FakeSite(), heard_words=lambda k: None, ask=ask)
        self.assertEqual([("ca-qc-com-113605", {"url": "https://www.assnat.qc.ca/video/43_3/CI/20260602_CI_193037.mp4",
                                                "lang": "fr"}, "Quebec's Institutions committee sitting of 2 June")], asked)

    def test_found(self):
        req = fc.qc_com_floor({"text": self.TEXT}, None, today=datetime.date(2026, 12, 22), ridings=RIDINGS,
                              site=FakeSite(), heard_words=lambda k: words(), src={})
        self.assertEqual("ca-qc", req["country"])
        self.assertEqual("https://www.assnat.qc.ca/video/43_3/CI/20260602_CI_193037.mp4", req["source"]["mp4"])
        self.assertLess(req["from_s"], 615)
        self.assertGreater(req["to_s"], 620)
        self.assertIn("Quebec's Institutions committee, 2 June 2026", req["found"])
        self.assertIn("the member for Acadie", req["found"])
        self.assertIn("before the present legislature", req["found"])      # 2 June: the 43rd's

    def test_whisper_hears_the_riding_loosely(self):
        text = ("Il lui reste donc 18 minutes, 8 secondes. M. le député de Lacazie, s 'il vous plaît. à la Commission, "
                + "en fait dans le cadre des travaux " * 30 + "Merci. M. le député, Jean -Talon, la parole est à vous. "
                "Je comprends ce que vous dites, M. le Président, " + "mais la constitution " * 30
                + "Merci. Mme la députée de Mont -Royal -Outremont. Merci. " + "mon intervention " * 20)
        w = [(i * 0.5, x) for i, x in enumerate(text.split())]
        ridings = [r for _n, r in RIDINGS]
        self.assertEqual(1, len(qc.turns(w, "Acadie", ridings)))
        self.assertEqual(1, len(qc.turns(w, "Jean-Talon", ridings)))
        self.assertEqual(1, len(qc.turns(w, "Mont-Royal–Outremont", ridings)))
        self.assertEqual([], qc.turns(w, "Chomedey", ridings))
        self.assertGreater(qc.near(["lacazie"], "Acadie"), qc.NEAR)
        self.assertLess(qc.near(["lacazie"], "Chomedey"), qc.NEAR)

    def test_not_called(self):
        with self.assertRaises(ValueError) as e:
            fc.qc_com_floor({"text": "clip Julie White at the Quebec Commission des institutions on 2 June"}, None,
                            today=datetime.date(2026, 12, 22), ridings=RIDINGS, site=FakeSite(),
                            heard_words=lambda k: words(), src={})
        self.assertIn("Julie White (the member for Jean-Talon)", str(e.exception))


if __name__ == "__main__":
    unittest.main()
