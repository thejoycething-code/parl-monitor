"""Quebec, Nova Scotia and Prince Edward Island by name from each Assembly's own YouTube channel (src/es_youtube.py),
cleared by Chris under fair dealing on 9 December 2026. The caption lines are those read from each channel that
day: Quebec's President in French, PEI's Speaker's "member from", and Nova Scotia's "recognize the honourable
member for"."""

import datetime
import unittest

from src import es_youtube as yt
from src import file_clips as fc


def words(text, step=1.0):
    return [(i * step, w) for i, w in enumerate(text.split())]


class Channels(unittest.TestCase):
    def test_each_by_riding(self):
        for cc in ("ca-qc", "ca-ns", "ca-pe"):
            self.assertIn(cc, yt.RIDING_CHANNELS)
            self.assertIn(cc, yt.SITTING)
        self.assertNotIn("ca-bc", yt.CHANNELS)      # BC: its own archive, heard (src/isilive_video.py)

    def test_quebec_french_date(self):
        listed = [("a", "Période de questions et réponses orales | 18 février 2026"),
                  ("b", "Période de questions et réponses orales | 1er décembre 2026"),
                  ("c", "Période de questions et réponses orales | 19 février 2026")]
        self.assertEqual(["a"], [i for i, _t in yt.on_day(listed, datetime.date(2026, 2, 18), "ca-qc")])
        self.assertEqual(["b"], [i for i, _t in yt.on_day(listed, datetime.date(2026, 12, 1), "ca-qc")])

    def test_pei_titles(self):
        self.assertTrue(yt.on_day([("x", "December 4th, 2026")], datetime.date(2026, 12, 4), "ca-pe"))

    def test_sources_cleared(self):
        src = fc.sources()
        for cc in ("ca-qc", "ca-bc", "ca-ns", "ca-pe"):
            self.assertEqual("manual", src[cc]["status"], cc)
            self.assertEqual("fair-dealing", src[cc]["basis"], cc)
            self.assertIn("9 December 2026", src[cc]["override"], cc)
        self.assertEqual("isilive", src["ca-bc"]["fetch"])


class Calls(unittest.TestCase):
    def test_pei_member_from_hyphenated(self):
        w = words(">> Minister. Next, the member from Morell-Donagh. >> Thank you, Mr. Speaker. Mr. Speaker, it's a "
                  "pleasure to rise today on behalf of the people of my district and the farmers there. "
                  ">> Minister of Agriculture.")
        got = yt.turns_riding(w, "Morell-Donagh", ["Morell-Donagh", "Georgetown-Pownal"], member_from=True)
        self.assertEqual(1, len(got))
        self.assertTrue(got[0][0] > 7)

    def test_nova_scotia_recognised(self):
        w = words("The Chair recognizes the honourable member for Halifax Citadel-Sable Island. >> Thank you, "
                  "Speaker. I rise today to speak to this bill and what it means for families in my community. "
                  ">> The honourable member for Halifax Needham.")
        got = yt.turns_riding(w, "Halifax Citadel-Sable Island",
                              ["Halifax Citadel-Sable Island", "Halifax Needham", "Halifax Atlantic"])
        self.assertEqual(1, len(got))

    def test_quebec_president_calls(self):
        w = words("En question principale, le député de Nelligan. Monsieur le Président, le système de santé est "
                  "en crise et les patients attendent toujours des réponses du ministre. Je remercie le député de "
                  "Marquette pour cette question. Mme la ministre de la Santé. Merci, Monsieur le Président. "
                  "Nous avons investi.")
        got = yt.turns_qc(w, "Nelligan", ["Nelligan", "Jean-Lesage", "Marquette"])
        self.assertEqual(1, len(got))
        self.assertTrue(got[0][1] > got[0][0] + 10)


if __name__ == "__main__":
    unittest.main()


class NewSouthWales(unittest.TestCase):
    """The Parliament of New South Wales posts a member's own speech alone, undated, days after the sitting
    (its channel, read 9 December 2026); no sitting whole."""
    LISTED = [("Uw03xkV6MoE", "Valedictory Speech - Mark Hodges, Member for Castle Hill"),
              ("oD9ipZWiHps", "Petition Debate - A new Western Riverina Local Health District"),
              ("6Q9xwQ0q_9I", "Valedictory Speech - James Griffin, Member for Manly")]
    UPLOADED = {"Uw03xkV6MoE": datetime.date(2026, 11, 20), "6Q9xwQ0q_9I": datetime.date(2026, 11, 18)}

    def speeches(self, day, name):
        return yt.speeches("au-nsw", day, name, list_fn=lambda _c: self.LISTED,
                           facts_fn=lambda v, _l: (self.UPLOADED.get(v), 1912.0))

    def test_own_speech_by_name(self):
        got = self.speeches(datetime.date(2026, 11, 19), "Mark Hodges")
        self.assertEqual([("Uw03xkV6MoE", 0.0, 1912.0, True)],
                         [(g["video"], g["at"], g["end"], g["whole_video"]) for g in got])

    def test_not_before_the_day_nor_long_after(self):
        self.assertEqual([], self.speeches(datetime.date(2026, 11, 21), "Mark Hodges"))
        self.assertEqual([], self.speeches(datetime.date(2026, 10, 1), "Mark Hodges"))
        self.assertEqual([], self.speeches(datetime.date(2026, 11, 19), "Chris Minns"))

    def test_named(self):
        self.assertEqual("au-nsw", fc.named_country("clip Mark Hodges in the NSW Parliament on 19 November"))
        self.assertEqual("au-states", fc.named_country("clip Brad Battin in the Parliament of Victoria on 1 May"))


class FirstSpeeches(unittest.TestCase):
    def test_wa_and_sa_by_own_video(self):
        self.assertEqual({"au-nsw", "au-wa", "au-sa"}, set(yt.OWN_ONLY))
        self.assertEqual("au-sa", fc.named_country("clip Chantelle Thomas in the South Australian Parliament on 20 May"))
        self.assertEqual("au-wa", fc.named_country("clip Luke Herdegen in the Parliament of Western Australia on 22 October"))
        got = yt.speeches("au-sa", datetime.date(2026, 5, 20), "Chantelle Thomas",
                          list_fn=lambda _c: [("oJF4gyWAReE", "Chantelle Thomas MP – First Speech on 20 May 2026")],
                          facts_fn=lambda v, _l: (datetime.date(2026, 6, 2), 1506.0))
        self.assertEqual("oJF4gyWAReE", got[0]["video"])
