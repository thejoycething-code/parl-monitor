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
        self.assertEqual("au-vic", fc.named_country("clip Brad Battin in the Parliament of Victoria on 1 May"))
        self.assertEqual("au-tas", fc.named_country("clip Jeremy Rockliff in the Tasmanian Parliament on 1 May"))
        self.assertEqual("au-act", fc.named_country("clip Andrew Barr in the ACT Legislative Assembly on 1 May"))
        self.assertEqual("au-sa", fc.named_country("clip Peter Malinauskas in the South Australian House of Assembly on 1 May"))


class FirstSpeeches(unittest.TestCase):
    def test_wa_and_sa_by_own_video(self):
        self.assertEqual({"au-nsw", "au-wa", "au-sa"}, set(yt.OWN_ONLY))
        self.assertEqual("au-sa", fc.named_country("clip Chantelle Thomas in the South Australian Parliament on 20 May"))
        self.assertEqual("au-wa", fc.named_country("clip Luke Herdegen in the Parliament of Western Australia on 22 October"))
        got = yt.speeches("au-sa", datetime.date(2026, 5, 20), "Chantelle Thomas",
                          list_fn=lambda _c: [("oJF4gyWAReE", "Chantelle Thomas MP – First Speech on 20 May 2026")],
                          facts_fn=lambda v, _l: (datetime.date(2026, 6, 2), 1506.0))
        self.assertEqual("oJF4gyWAReE", got[0]["video"])


class NorthernTerritory(unittest.TestCase):
    """Question Time re-posted whole by a third party, Ulimaroa (Chris, 9 December 2026: "Yes use it"); the
    caption lines are those of 26 November 2026."""

    def test_only_the_question_call(self):
        w = words(">> Member for Nightcliff, what is your question? >> Thank you, Madam Speaker. My question is to "
                  "the Minister for Essential Services about the community battery pilot program in Darwin. >> "
                  "Minister for Essential Services. >> Thank you, Madam Speaker, and I thank the member for "
                  "Nightcliff for his question. Last year we said >> What's your point of order, member for "
                  "Nightcliff? >> Relevance. >> Minister. >> We will not commit without due diligence.")
        got = yt.turns_riding(w, "Nightcliff", ["Nightcliff", "Fannie Bay", "Johnston"], change_only=True,
                              asked_only=True)
        self.assertEqual(1, len(got))
        self.assertTrue(got[0][1] <= 31, got)        # ends at the Speaker's "Minister for Essential Services"

    def test_wired(self):
        self.assertIn("au-nt", yt.RIDING_CHANNELS)
        self.assertTrue(yt.on_day([("4U1yaXav9wI", "Question Time 26/11/2026 - NT Legislative Assembly")],
                                  datetime.date(2026, 11, 26), "au-nt"))
        self.assertEqual("au-nt", fc.named_country("clip Ed Smelt in the Northern Territory Legislative Assembly on "
                                                   "26 November"))
        self.assertIn("third party", fc.sources()["au-nt"]["warning"])

    def test_roster(self):
        from src import au_qld
        page = ('<table class="wikitable sortable"><tr><th>Name</th><th>Party</th><th>Electorate</th><th>Term in '
                'office</th></tr><tr><td>Ed Smelt</td><td style="background:red"></td><td>Labor</td>'
                '<td>Nightcliff</td><td>2024–present</td></tr><tr><td>Old Member</td><td>CLP</td><td>Daly</td>'
                '<td>2016–2020</td></tr></table>')
        self.assertEqual([("Ed Smelt", "Nightcliff", "Labor")], au_qld.parse_nt(page))


class Victoria(unittest.TestCase):
    """Question Time heard (no captions); the words are those heard on the Mini from 24 September 2026's."""
    RIDINGS = ["Ringwood", "Brighton", "Eildon", "Footscray", "Hastings"]

    def test_the_question_not_the_thanks_nor_a_point_of_order(self):
        w = words("On a question, the member for Ringwood. Well, thank you, Speaker. My question is to the Premier. "
                  "What steps is the Government taking to end rough sleeping in Victoria? Thank you, Speaker. I thank "
                  "the member for Ringwood for his question. One of the things we have done is build homes. "
                  "On a point of order, Member for Ringwood. Speaker, on relevance, this question was simple.")
        got = yt.turns_riding(w, "Ringwood", self.RIDINGS, asked_only=True)
        self.assertEqual(1, len(got), got)
        self.assertTrue(got[0][0] < 8, got)

    def test_wired(self):
        self.assertIn("au-vic", yt.HEAR_ON_REQUEST)
        self.assertTrue(yt.on_day([("Y11DArVbCpo", "Question Time: Legislative Assembly - 24 September 2026")],
                                  datetime.date(2026, 9, 24), "au-vic"))
        import re
        self.assertIsNone(re.search(yt.SITTING["au-vic"], "Question Time: Legislative Council - 24 September 2026",
                                    re.I))
        self.assertTrue(yt.on_day([("2oQUZy7huX0", "Legislative Assembly Question Time: 22 December 2026")],
                                  datetime.date(2026, 12, 22), "au-vic"))       # the 61st Parliament's titles
        self.assertIsNone(re.search(yt.SITTING["au-vic"], "Legislative Council Question Time: 22 December 2026",
                                    re.I))

    def test_the_new_parliaments_members_for_its_sittings(self):
        from src import au_qld
        page = ('<table class="wikitable sortable"><tr><th>Portrait</th><th>Member</th><th>Party</th><th>Electorate'
                '</th><th>Years in office</th><th>Ref</th></tr><tr><td></td><td>Bree Ambry (born ?)</td>'
                '<td style="background:blue"></td><td>Liberal</td><td>Frankston</td><td>2026–current</td><td></td>'
                '</tr><tr><td></td><td>Matthew Guy (born 1974)</td><td></td><td>Liberal</td><td>Bulleen</td>'
                '<td>2014–present {{cite web|title=The Hon. Matthew Guy}}</td><td>[ 14 ]</td></tr></table>')
        self.assertEqual([("Bree Ambry", "Frankston", "Liberal"), ("Matthew Guy", "Bulleen", "Liberal")],
                         au_qld.parse_vic(page))
        got = []
        import tempfile, os
        with tempfile.TemporaryDirectory() as folder:
            old, au_qld.VIC_RAW = au_qld.VIC_RAW, folder
            try:
                for day in (datetime.date(2026, 9, 24), datetime.date(2026, 12, 22)):
                    au_qld.roster(get=lambda url: got.append(url) or page.encode(), today=datetime.date(2026, 12, 22),
                                  cc="au-vic", day=day)
            finally:
                au_qld.VIC_RAW = old
        self.assertEqual([au_qld.VIC_URL, au_qld.VIC_URL_NEW], got)
