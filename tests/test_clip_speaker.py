"""Whose words a clip cut by its times holds, and which to quote (src/clip_speaker.py), 16 December 2026."""

import datetime
import tempfile
import unittest
from unittest import mock

from src import clip_speaker as cs
from src import livewatch as lw
from tests.test_slack_clips import live_clip

# The Draft Conversion Practices Bill joint committee, 14 December 2026: the transcript, and what Whisper heard.
GOT = {"chair": "Mr Alex Barros-Curtis", "present": "Mr Alex Barros-Curtis (Chair); Baroness Prentis of Banbury; Naz Shah.",
       "said": [
           ("Bridget Phillipson", "We will look into that in more detail and provide you with more information if that is "
            "helpful.", 0),
           ("Chair", "I will turn to Baroness Prentis.", 18),
           ("Baroness Prentis of Banbury", "Do you accept that some parents will be criminalised by the Bill and will be "
            "prosecuted under it if it becomes law?", 24),
           ("Bridget Phillipson", "First, my hope is that very few prosecutions will result from the Bill when it becomes "
            "an Act in the fullness of time, because the numbers will be small. The numbers of LGBT people in our society "
            "are smaller than the general population, and then of those a smaller number again are exposed to conversion "
            "practices. But, yes, should parents or anyone else commit a criminal offence then they face the risk of "
            "prosecution. I do not see how you could have legislation that seeks to protect children, young people and "
            "adults and exclude parents from that.", 46),
           ("Kay Withers", "The department has published its assessment of the costs, and we will update it before the "
            "Bill is introduced next year.", 150)]}
HEARD = ("Do you accept that some parents will be criminalised by this bill and will be prosecuted under it if it becomes "
         "law? Firstly, my hope is that we see very few prosecutions resulting from this bill when it becomes an act in "
         "the fullness of time because the numbers will be small. The numbers of LGBT people in our society are smaller "
         "number than of the general population and then of those exposed to conversion practices, again a smaller number. "
         "But yes, should parents or anyone else commit a criminal offence then they face the risk of prosecution and I "
         "don't see how you could have legislation that seeks to protect children, young people and adults and exclude "
         "parents from that.")
YES = "But, yes, should parents or anyone else commit a criminal offence then they face the risk of prosecution."


class Speaker(unittest.TestCase):
    def test_the_answerer_is_named_and_her_yes_is_quoted(self):
        who = cs.speaker(HEARD, GOT)
        self.assertEqual((who["name"], who["alone"], who["answering"]), ("Bridget Phillipson", False, True))
        self.assertEqual(cs.key_line(who), YES)
        self.assertFalse([s for s in who["sentences"] if "Do you accept" in s or "helpful" in s])

    def test_a_named_speaker_is_the_one_quoted(self):
        who = cs.speaker(HEARD, GOT, "Baroness Prentis of Banbury")
        self.assertFalse(who["answering"])
        self.assertIn("Do you accept", who["sentences"][0])
        self.assertIsNone(cs.speaker(HEARD, GOT, "Naz Shah"))            # not heard in the clip

    def test_one_voice_is_alone_and_words_from_elsewhere_name_no_one(self):
        self.assertTrue(cs.speaker(GOT["said"][3][1], GOT)["alone"])
        self.assertIsNone(cs.speaker("The House will now consider the fisheries regulations laid before it on Monday", GOT))
        self.assertIsNone(cs.speaker("", GOT))

    def test_a_witness_is_named_only_by_a_name_in_the_transcript(self):
        self.assertEqual(cs.witness_named("Live Kay Withers", GOT), "Kay Withers")
        self.assertEqual(cs.witness_named("Live You", GOT), "")

    def test_a_witness_who_shares_a_peers_surname_stays_a_witness(self):
        self.assertIsNone(cs.as_member("Kay Withers", [{"id": 9, "name": "Lord Withers"}])["id"])
        self.assertEqual(cs.as_member("Bridget Phillipson", [{"id": 1, "name": "Bridget Phillipson"}])["id"], 1)

    def test_a_determiner_no_is_not_an_answer_and_a_long_yes_is_shortened(self):
        self.assertFalse(cs.YES_NO.match("No parent will be prosecuted."))
        line = cs.key_line({"answering": True, "sentences": ["Yes, " + "we will do that " * 20 + "now."]})
        self.assertLessEqual(len(line), lw.QUOTE_ROOM)
        self.assertTrue(line.endswith("..."))


class Cut(unittest.TestCase):
    def test_a_missing_transcript_never_stops_the_cut(self):
        lc, logged = live_clip(), []

        def down(guid):
            raise OSError("timed out")
        self.assertIsNone(lc.who_speaks(HEARD, "g", "", "", transcripts=down, log=logged.append))
        self.assertIn("timed out", logged[0])
        self.assertIsNone(lc.who_speaks(HEARD, "g", "", "", transcripts=lambda g: []))
        self.assertEqual(lc.who_speaks(HEARD, "g", "", "Live", transcripts=lambda g: [GOT])["name"], "Bridget Phillipson")

    def test_the_cut_names_and_quotes_her_with_no_plate_over_the_questioner(self):
        from src import alignclip, debatepack as dp
        lc, plates = live_clip(), []
        start = datetime.datetime(2026, 12, 14, 15, 30, tzinfo=datetime.timezone.utc)
        people = {"Commons": [{"id": 1, "name": "Bridget Phillipson", "party": "Labour", "house": "Commons"}], "Lords": []}
        heard = [(w, 8 + i * 0.4, 8.3 + i * 0.4) for i, w in enumerate(HEARD.split())]

        def render(folder, clip, member, *a, **k):
            plates.append(member)
            return {"seconds": 65}
        lc.render, lc.members, lc.publish = render, lambda conn, house: people[house], lambda *a: False
        lc.fetch_span, lc.session_transcripts = lambda *a, **k: None, lambda guid: [GOT]
        req = {"id": "slack-1797447216393869", "link": "https://parliamentlive.tv/Event/Index/b0d93b02-e244-4625-957f-0f7b88cb1c07",
               "start_in": "1:55:02", "end_in": "1:56:07", "name": "", "said_name": "Live"}
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(dp, "manifest_for", lambda *a: ("m", start)), \
                mock.patch.object(alignclip, "transcribe", lambda *a, **k: heard):
            lc.LIVE = tmp
            clip = lc.cut_request(dict(req), {}, None, "ffmpeg", None, log=lambda *a: None)
            named = lc.cut_request(dict(req, name="Bridget Phillipson"), {}, None, "ffmpeg", None, log=lambda *a: None)
        self.assertIsNone(clip["member"])
        self.assertTrue(clip["x_text"].startswith("Labour MP Bridget Phillipson:\n\n\u201c" + YES), clip["x_text"])
        self.assertIn(YES, named["x_text"])
        self.assertEqual([p and p["id"] for p in plates], [None, 1])

    def test_the_chairs_call_names_the_speaker_only_when_it_is_the_only_one(self):
        lc = live_clip()
        people = [{"id": 2, "name": "Danny Kruger", "seat": "East Wiltshire"}, {"id": 3, "name": "Naz Shah", "seat": "Bradford West"}]
        timed = lambda text: [(w, float(i), i + 0.9) for i, w in enumerate(text.split())]
        one = timed("I call Danny Kruger. Thank you Madam Deputy Speaker this Bill is wrong in principle")
        self.assertEqual((lc.called(one, people, 4.0, 15.0) or {}).get("id"), 2)
        two = timed("I call Danny Kruger. Thank you this is wrong. I call Naz Shah. I disagree with him entirely")
        self.assertIsNone(lc.called(two, people, 4.0, 18.0))
        self.assertIsNone(lc.called(timed("the Bill is wrong in principle"), people, 0.0, 5.0))


if __name__ == "__main__":
    unittest.main()
