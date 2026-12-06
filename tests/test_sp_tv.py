"""Holyrood by name: the Official Report places the speech, Scottish Parliament TV holds the video (src/sp_tv.py)."""

import datetime
import json
import sqlite3
import unittest

from src import file_clips as fc
from src import sp_tv


def row(cid, pid, heading, text, order, start="2026-11-26T13:30:00", party="Scottish National Party"):
    return {"ID": "x%d" % cid, "Meeting": {"ID": 20366}, "Time": {"Start": start},
            "ItemOfBusiness": {"Heading": heading},
            "Person": {"ID": pid, "PartyName": party, "ConstituencyRegion": "Dundee City West"},
            "Detail": {"ContributionID": cid, "ContributionDisplayOrder": order, "EditedText": text}}


ROWS = [
    row(1, 1, "General Question Time", "To ask the Scottish Government about Gaelic teachers.", 1),
    row(2, 2, "General Question Time", "The Government is recruiting " * 20, 2),
    row(3, 20948, "General Question Time", "Earlier this month I joined colleagues at the University of Dundee " * 5, 3),
    row(4, 20948, "General Question Time", "Short supplementary.", 4),
    row(5, 3, "St Andrew’s Day 2026", "Saint Andrew " * 50, 9),
    row(6, 20948, "Decision Time", "Yes.", 1, start="2026-11-25T13:30:00"),
]

def crow(cid, pid, heading, text, order, meeting=20385):
    r = row(cid, pid, heading, text, order, start="2026-12-02T09:30:00")
    r.update(Meeting={"ID": meeting, "Title": "Health, Care and Sport Committee 02 December 2026 [Draft]"},
             Committee={"Name": "Health, Care and Sport Committee", "ID": 333})
    return r


COMMITTEE_ROWS = [
    crow(11, 4, "Decision on Taking Business in Private", "Good morning and welcome. " * 10, 1),
    crow(12, 4, "NHS Grampian", "We turn to NHS Grampian. " * 30, 2),
    crow(13, 20948, "NHS Grampian", "My question is about waiting times in the north-east " * 12, 3),
    crow(14, 5, "NHS Grampian", "The board has a plan. " * 30, 4),
]

COMMITTEE_ARCHIVE = ('<a href="/meeting/health-care-and-sport-committee-debate-preparing-for-future-challenges-december-2-2026">'
                     '<a href="/meeting/rural-affairs-committee-december-2-2026">'
                     '<a href="/meeting/health-care-and-sport-committee-december-2-2026">')

ARCHIVE = ('<a href="/meeting/general-questions-part-1-november-26-2026">'
           '<a href="/meeting/first-ministers-questions-party-leaders-bsl-november-26-2026">'
           '<a href="/meeting/general-questions-part-2-november-26-2026">'
           '<a href="/meeting/scottish-government-debate-celebrating-st-andrews-day-november-26-2026">')


def fake_get(url, timeout=60):
    if "/archive?" in url:
        if "Page=1" not in url:
            return b""
        return (COMMITTEE_ARCHIVE if "02%2F12%2F2026" in url else ARCHIVE).encode()
    if "/meeting/" in url:
        slug = url.rsplit("/", 1)[1]
        return ('Player.init({"eventId":"%s"})' % ("c7d85fe8-01b8-4dbe-867b-6f87405de6e" + ("2" if "part-2" in slug else "1"))).encode()
    if "/Player/PlaybackModel/" in url:
        part2 = url.endswith("6e2")
        return json.dumps({"eventTitle": "General Questions", "eventDescription":
                           "<b>5. Heather Anderson</b>" if part2 else "<b>1. Kate Campbell</b>",
                           "hlsStreamUrl": url + "/v.m3u8", "audioOnlyHlsStreamUrl": url + "/a.m3u8"}).encode()
    raise AssertionError(url)


class OfficialReportTest(unittest.TestCase):
    def test_longest_contribution_and_its_place_in_the_item(self):
        rows = sp_tv.day_rows(ROWS, datetime.date(2026, 11, 26))
        self.assertEqual(len(rows), 5)
        got, frac = sp_tv.contribution(rows, "20948")
        self.assertEqual(got["Detail"]["ContributionID"], 3)
        before = len(sp_tv.text_of(ROWS[0])) + len(sp_tv.text_of(ROWS[1]))
        total = before + len(sp_tv.text_of(ROWS[2])) + len(sp_tv.text_of(ROWS[3]))
        self.assertAlmostEqual(frac, before / total)
        self.assertIsNone(sp_tv.contribution(rows, "999"))

    def test_html_is_stripped(self):
        self.assertEqual(sp_tv.text_of({"Detail": {"EditedText": "<p>Thank <i>you</i>,</p>  Presiding Officer."}}),
                         "Thank you , Presiding Officer.")

    def test_headings_match_the_days_videos(self):
        slugs = sp_tv.items(datetime.date(2026, 11, 26), get=fake_get)
        self.assertNotIn("first-ministers-questions-party-leaders-bsl-november-26-2026", slugs)
        self.assertEqual(sp_tv.ranked("General Question Time", slugs)[:2],
                         ["general-questions-part-1-november-26-2026", "general-questions-part-2-november-26-2026"])
        self.assertEqual(sp_tv.ranked("St Andrew’s Day 2026", slugs),
                         ["scottish-government-debate-celebrating-st-andrews-day-november-26-2026"])
        self.assertEqual(sp_tv.ranked("Highland Hospice (Investment)", slugs), [])

    def test_stretches_heard_outward_from_the_estimate(self):
        got = sp_tv.order(2500, 5000, stretch=1200)
        self.assertEqual([lo for lo, _hi in got], [2400, 3600, 1200, 4800, 0])
        self.assertEqual(got[0], (2400, 3630))
        self.assertEqual(got[3], (4800, 5000))
        self.assertEqual(sp_tv.order(0, 300, stretch=1200), [(0, 300)])

    def test_locate_hears_until_the_opening_is_found(self):
        heard = []

        def cut(url, lo, hi, out, ff, audio_only=False):
            heard.append(lo)

        def transcribe(wav, *_a, **_k):
            if "locate-sp-0." in wav:
                return [("earlier", 40.0, 40.4), ("this", 40.4, 40.6), ("month", 40.6, 41.0), ("i", 41.0, 41.1),
                        ("joined", 41.1, 41.5), ("colleagues", 41.5, 42.0)]
            return [("presiding", 1.0, 1.5), ("officer", 1.5, 2.0)]

        import tempfile
        with tempfile.TemporaryDirectory() as d:
            at = sp_tv.locate("a.m3u8", 2000, 1300, "Earlier this month I joined colleagues", "ffmpeg", d,
                              transcribe=transcribe, cut=cut)
        self.assertEqual(heard, [1200, 0])
        self.assertAlmostEqual(at, 40.0)


class FloorTest(unittest.TestCase):
    def conn(self):
        c = sqlite3.connect(":memory:")
        c.execute("CREATE TABLE sp_members (person_id TEXT, name TEXT, preferred_name TEXT, is_current INTEGER, "
                  "party TEXT, constituency TEXT)")
        c.execute("INSERT INTO sp_members VALUES ('20948', 'Anderson, Heather', 'Heather', 1, "
                  "'Scottish National Party', 'Dundee City West')")
        return c

    def test_not_about_holyrood(self):
        self.assertIsNone(fc.sct_floor({"text": "clip Heather Anderson on 26 November, Senedd"}, self.conn()))

    def test_request_by_name_and_day(self):
        req = fc.sct_floor({"text": "<@U1> clip Heather Anderson on 26 November, Holyrood"}, self.conn(),
                           today=datetime.date(2026, 12, 5), get=fake_get, report=lambda y, get=None: ROWS,
                           src={"gb-sct": {"edits": "trim-only", "logo": False, "end_card": None}})
        self.assertEqual(req["kind"], "sp-tv")
        self.assertEqual(req["member"]["party"], "Scottish National Party")
        self.assertEqual(req["member"]["name"], "Heather Anderson")
        # the part whose listed questions name her comes first
        self.assertTrue(req["videos"][0]["hls"].startswith("https://www.scottishparliament.tv/Player/"))
        self.assertIn("Heather Anderson", req["found"])
        self.assertEqual(req["settings"]["edits"], "trim-only")
        self.assertTrue(req["must_find"])

    def test_the_part_naming_the_member_first(self):
        req = fc.sct_floor({"text": "clip Heather Anderson on 26 November, Holyrood"}, self.conn(),
                           today=datetime.date(2026, 12, 5), get=fake_get, report=lambda y, get=None: ROWS, src={})
        self.assertEqual(len(req["videos"]), 2)
        self.assertIn("general-questions-part-2", req["link"])

    def test_no_report_yet(self):
        with self.assertRaises(ValueError) as e:
            fc.sct_floor({"text": "clip Heather Anderson on 4 December, Holyrood"}, self.conn(),
                         today=datetime.date(2026, 12, 5), get=fake_get, report=lambda y, get=None: ROWS, src={})
        self.assertIn("isn't out yet", str(e.exception))

    def test_needs_a_day(self):
        with self.assertRaises(ValueError):
            fc.sct_floor({"text": "clip Heather Anderson, Holyrood"}, self.conn(), today=datetime.date(2026, 12, 5),
                         get=fake_get, report=lambda y, get=None: ROWS, src={})

    def test_a_committee_meeting_when_not_in_the_chamber(self):
        req = fc.sct_floor({"text": "clip Heather Anderson on 2 December, Holyrood"}, self.conn(),
                           today=datetime.date(2026, 12, 5), get=fake_get, report=lambda y, get=None: ROWS,
                           committees=lambda y, get=None: COMMITTEE_ROWS, src={})
        self.assertEqual("https://www.scottishparliament.tv/meeting/health-care-and-sport-committee-december-2-2026",
                         req["link"])
        self.assertEqual(1, len(req["videos"]))
        self.assertIn("Health, Care and Sport Committee", req["found"])
        self.assertIn("NHS Grampian", req["found"])
        # placed in the whole meeting, past the opening business
        self.assertTrue(0.2 < req["fraction"] < 0.8)

    def test_neither_chamber_nor_committee(self):
        with self.assertRaises(ValueError) as e:
            fc.sct_floor({"text": "clip Heather Anderson on 2 December, Holyrood"}, self.conn(),
                         today=datetime.date(2026, 12, 5), get=fake_get, report=lambda y, get=None: ROWS,
                         committees=lambda y, get=None: [], src={})
        self.assertIn("isn't out yet", str(e.exception))


if __name__ == "__main__":
    unittest.main()
