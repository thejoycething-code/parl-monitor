"""UN meetings from UN Web TV (src/un_webtv.py), on Chris's fair-dealing decision (5 December 2026)."""

import datetime
import sqlite3
import unittest

from src import file_clips as fc
from src import un_webtv as un

SCHEDULE = """
<a href="/en/asset/k1x/k1x3l3tn91"><span>02:59:33</span></a>
<a href="/en/asset/k1x/k1x3l3tn91"><h4>Maritime security: Lives and lifelines at sea - Security Council, 10282nd meeting</h4></a>
<a href="/en/asset/k16/k163a03xl8"><h4>General Assembly: 46th plenary meeting, 81st session</h4></a>
<a href="/en/asset/k1b/k1bt6wm0tv"><h4>President of the Security Council - Press Conference</h4></a>
"""
PAGE = """<title>Maritime security - Security Council, 10282nd meeting | UN Web TV</title>
<div class="field__label">Production Date</div>
        <div class="field__item"><time datetime="2026-12-03T12:00:00Z">03 Dec 2026</time>
function kalturaScript() {
  const kentryID = '1_x3l3tn91';
"""


def said(text, t0=0.0, step=0.5):
    return [(t0 + k * step, w) for k, w in enumerate(text.split())]


class UnWebTv(unittest.TestCase):

    def test_the_bodys_meetings_from_the_schedule(self):
        listed = un.schedule(SCHEDULE)
        self.assertEqual(len(listed), 3)
        sc = un.meetings(listed, "sc")
        self.assertEqual([u for u, _t in sc], ["https://webtv.un.org/en/asset/k1x/k1x3l3tn91"])   # no press conference
        self.assertEqual(len(un.meetings(listed, "ga")), 1)

    def test_page_facts(self):
        self.assertEqual(un.page_facts(PAGE), {"entry": "1_x3l3tn91", "day": "2026-12-03",
                                               "title": "Maritime security - Security Council, 10282nd meeting"})

    def test_the_body_named(self):
        self.assertEqual(un.body_of("clip the United Kingdom at the Security Council on 3 December"), "sc")
        self.assertEqual(un.body_of("clip Spain at the UN General Assembly on 3 December"), "ga")
        self.assertIsNone(un.body_of("clip Tom Smith in the Georgia General Assembly on 3 December"))

    def test_the_chairs_handover_by_country_or_name(self):
        words = (said("for his briefing. I now give the floor to the representative of the United Kingdom. Thank you, "
                      "President. The seafarers", 0.0)
                 + said("Thank you. I give the floor to Ms. Barbara Woodward. Thank you President.", 100.0)
                 + said("I now give the floor to the representative of France.", 200.0))
        uk = un.turns(words, "the United Kingdom")
        self.assertEqual(len(uk), 1)
        self.assertGreater(uk[0][0], 6.0)            # after the chair's sentence
        self.assertLessEqual(uk[0][1], 102.0)        # to the next handover
        self.assertEqual(len(un.turns(words, "Barbara Woodward")), 1)
        self.assertEqual(un.turns(words, "Germany"), [])

    def test_a_link_with_times(self):
        got = un.linked("clip https://webtv.un.org/en/asset/k1x/k1x3l3tn91 from 1:15:30 to 1:18:00")
        self.assertEqual(got, ("https://webtv.un.org/en/asset/k1x/k1x3l3tn91", 4530.0, 4680.0))
        with self.assertRaises(ValueError):
            un.linked("clip https://webtv.un.org/en/asset/k1x/k1x3l3tn91")

    def test_the_request_by_name(self):
        req = fc.un_floor({"text": "clip the United Kingdom at the Security Council on 3 December"},
                          sqlite3.connect(":memory:"), today=datetime.date(2026, 12, 5), ffmpeg="ffmpeg",
                          speeches=lambda b, d, n, f, ff: [{"asset": "https://webtv.un.org/en/asset/k1x/k1x3l3tn91",
                                                            "entry": "1_x3l3tn91", "title": "Maritime security",
                                                            "at": 1500.0, "end": 1800.0}],
                          speaker=lambda *a: None)
        self.assertEqual((req["kind"], req["entry"], req["from_s"], req["to_s"]), ("un-webtv", "1_x3l3tn91", 1500.0, 1800.0))
        self.assertEqual(req["member"]["house"], "the Security Council")
        self.assertEqual(req["settings"]["credit"], "UN Web TV")
        self.assertEqual(req["link"], "https://webtv.un.org/en/asset/k1x/k1x3l3tn91")
        self.assertIsNone(fc.un_floor({"text": "clip Tom Smith in the Georgia General Assembly on 3 December"},
                                      sqlite3.connect(":memory:")))

    def test_no_ffmpeg_given_needs_no_imageio(self):
        import sys
        from unittest import mock
        with mock.patch.dict(sys.modules, {"imageio_ffmpeg": None}):
            req = fc.un_floor({"text": "clip the United Kingdom at the Security Council on 3 December"},
                              sqlite3.connect(":memory:"), today=datetime.date(2026, 12, 5),
                              speeches=lambda b, d, n, f, ff: [{"asset": "https://webtv.un.org/en/asset/k1x/k1x3l3tn91",
                                                                "entry": "1_x3l3tn91", "title": "Maritime security",
                                                                "at": 1500.0, "end": 1800.0}],
                              speaker=lambda *a: None)
        self.assertEqual(req["entry"], "1_x3l3tn91")

    def test_the_uk_speaker_from_govuk(self):
        import json
        search = {"results": [
            {"title": "UK statement to the OSCE Ministerial Council", "link": "/government/speeches/osce"},
            {"title": "Sudan: UK statement at the UN Security Council", "link": "/government/speeches/sudan"},
            {"title": "Attacks on civilian seafarers and shipping are unacceptable: UK statement at the UN "
                      "Security Council", "link": "/government/speeches/seafarers"}]}
        pages = {
            "/government/speeches/sudan": {
                "description": "Statement by Ambassador James Kariuki, UK Deputy Permanent Representative to the UN, "
                               "at the UN Security Council meeting on Sudan.",
                "details": {"delivered_on": "2026-12-03T15:00:00+00:00"},
                "links": {"speaker": [{"title": "James Kariuki CMG"}]}},
            "/government/speeches/seafarers": {
                "description": "Statement by Ambassador Sarah MacIntosh, UK Permanent Representative to the UN, "
                               "at the UN Security Council meeting on Maritime security.",
                "details": {"delivered_on": "2026-12-03T10:00:00+00:00"},
                "links": {"speaker": [{"title": "Dame Sarah MacIntosh DCMG"}],
                          "roles": [{"title": " Ambassador and Permanent Representative, UK Mission to the UN"}]}}}
        asked = []

        def get(url):
            asked.append(url)
            if "/api/search.json" in url:
                return json.dumps(search)
            return json.dumps(pages[url.split("/api/content", 1)[1]])
        got = un.speaker_for("the United Kingdom", "sc", datetime.date(2026, 12, 3),
                             "Maritime security: Lives and lifelines at sea - Security Council, 10282nd meeting", get=get)
        self.assertEqual(got, {"name": "Dame Sarah MacIntosh", "title": "UK Permanent Representative to the UN",
                               "link": "https://www.gov.uk/government/speeches/seafarers"})
        self.assertTrue(all(u.startswith("https://www.gov.uk/api/") for u in asked))
        self.assertIsNone(un.speaker_for("France", "sc", datetime.date(2026, 12, 3), get=get))   # no source yet

    def test_the_plate_and_x_text_name_the_person(self):
        from src import livewatch as lw
        person = {"name": "Dame Sarah MacIntosh", "title": "UK Permanent Representative to the UN",
                  "link": "https://www.gov.uk/government/speeches/seafarers"}
        req = fc.un_floor({"text": "clip the United Kingdom at the Security Council on 3 December"},
                          sqlite3.connect(":memory:"), today=datetime.date(2026, 12, 5), ffmpeg="ffmpeg",
                          speeches=lambda b, d, n, f, ff: [{"asset": "https://webtv.un.org/en/asset/k1x/k1x3l3tn91",
                                                            "entry": "1_x3l3tn91", "title": "Maritime security",
                                                            "at": 1500.0, "end": 1800.0}],
                          speaker=lambda *a: person)
        self.assertEqual(req["member"]["name"], "Dame Sarah MacIntosh")
        self.assertEqual(req["member"]["party"], "UK Permanent Representative to the UN")     # the plate's line 2
        self.assertTrue(req["found"].startswith("Dame Sarah MacIntosh (United Kingdom) at the Security Council"))
        self.assertEqual(lw.who_of(req["member"]),
                         "Dame Sarah MacIntosh, UK Permanent Representative to the UN")

    def test_named_so_a_thread_takes_it_as_a_new_request(self):
        self.assertEqual(fc.named_country("clip the United Kingdom at the Security Council on 3 December"), "un")
        self.assertEqual(fc.named_country("clip Spain at the UN General Assembly on 3 December"), "un")
        self.assertNotEqual(fc.named_country("clip Tom Smith in the Georgia General Assembly on 3 December"), "un")

    def test_the_decision_is_recorded(self):
        entry = fc.sources()["un"]
        self.assertEqual(entry["basis"], "fair-dealing")
        self.assertIn("fair use laws", entry.get("how", "") + open("config/clip-sources.yaml").read())


if __name__ == "__main__":
    unittest.main()
