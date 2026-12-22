"""The Senedd by name: the Record's exact second on Senedd.tv, answered as a link and times (src/senedd_tv.py)."""

import datetime
import unittest

from src import file_clips as fc
from src import senedd_tv as st


def block(order, name, mid, at, lang, text, item="2. Questions to the Minister", spoken=True):
    link = "http://www.senedd.tv/en/16473?startPos=%d&amp;l=en" % at if at is not None else ""
    return ("<XML_Plenary_English><Contribution_Order_ID>%d</Contribution_Order_ID><contribution_language>%s"
            "</contribution_language><contribution_spoken_seneddTv>%s</contribution_spoken_seneddTv>"
            "<contribution_translated_seneddTv>%s</contribution_translated_seneddTv><Agenda_item_english>%s"
            "</Agenda_item_english><Member_Id>%s</Member_Id><Member_name_English>%s</Member_name_English>"
            "<Contribution_English>&lt;p&gt;%s&lt;/p&gt;</Contribution_English></XML_Plenary_English>"
            % (order, lang, link if spoken else "", "" if spoken else link, item, mid, name, text))


XML = "<root>" + "".join([
    block(1, "Kerry Ferguson", "12177", 8, "Cy", "Croeso.", spoken=False),
    block(2, "Zaynub Akbar", "9001", 664, "En", "Thank you, Llywydd. " * 20),
    block(3, "Sioned Williams", "9002", 729, "Cy", "Diolch. " * 50, spoken=False),
    block(4, "Aelod o'r Senedd / Member of the Senedd", "", 865, "Cy", "Some Members are speaking."),
    block(5, "Zaynub Akbar", "9001", 872, "En", "Briefly."),
    block(6, "", "", None, "Cy", ""),
]) + "</root>"

INDEX = ("<table><tr><td>02/12/2026 13:30</td><td><a href=\"?meetingID=16473&amp;xmlDownloadType=Votes\">v</a>"
         "</td></tr><tr><td>26/11/2026 13:30</td><td><a href=\"?meetingID=16470\">x</a></td></tr></table>")


def fake_get(url, timeout=60):
    if "committee=908" in url:
        return INDEX.encode()
    if "meetingID=16473" in url:
        return XML.encode()
    raise AssertionError(url)


class RecordTest(unittest.TestCase):
    def test_contributions_carry_their_second(self):
        rows = st.contributions(XML)
        self.assertEqual([r["at"] for r in rows], [8, 664, 729, 865, 872, None])
        self.assertEqual(rows[1]["text"][:19], "Thank you, Llywydd.")

    def test_longest_turn_ends_where_the_next_begins(self):
        got = st.speech(st.contributions(XML), "Zaynub Akbar")
        self.assertEqual((got["at"], got["end"], got["turns"]), (664, 729, 2))
        self.assertIsNone(st.speech(st.contributions(XML), "Nobody"))

    def test_sittings_of_the_day(self):
        self.assertEqual(st.sittings(datetime.date(2026, 12, 2), get=fake_get), [16473])
        self.assertEqual(st.sittings(datetime.date(2026, 12, 1), get=fake_get), [])

    def test_clock(self):
        self.assertEqual(st.clock(664), "11:04")
        self.assertEqual(st.clock(8664), "2:24:24")


class FloorTest(unittest.TestCase):
    def ask(self, text):
        with self.assertRaises(ValueError) as e:
            fc.wls_floor({"text": text}, None, today=datetime.date(2026, 12, 5), get=fake_get,
                         youtube=lambda day, rows: None)
        return str(e.exception)

    def test_not_about_the_senedd(self):
        self.assertIsNone(fc.wls_floor({"text": "clip Zaynub Akbar on 2 December, Holyrood"}, None,
                                       today=datetime.date(2026, 12, 5), get=fake_get,
                                       youtube=lambda day, rows: None))

    def test_answered_with_the_link_and_times(self):
        got = self.ask("<@U1> clip Zaynub Akbar on 2 December, Senedd")
        self.assertIn("11:04 to 12:09", got)
        self.assertIn("https://www.senedd.tv/en/16473?startPos=664", got)
        self.assertIn("longest of 2 turns", got)
        self.assertIn("attach the video", got)

    def test_the_records_furniture_is_nobody(self):
        self.assertIn("Whose speech?", self.ask("clip a Member of the Senedd on 2 December, Senedd"))

    def test_no_sitting_that_day(self):
        self.assertIn("no plenary on 1 December", self.ask("clip Zaynub Akbar on 1 December, Senedd"))


if __name__ == "__main__":
    unittest.main()


class YouTubeTest(unittest.TestCase):
    """13 December 2026: the Senedd's own YouTube stream, the Record's second moved by a measured offset."""

    def captions(self, shift):
        words = []
        for c in st.contributions(XML):
            if c["at"] is None:
                continue
            for k, w in enumerate(c["text"].split()):
                words.append((c["at"] + shift + k * 0.4, w))
        return words

    def test_offset_is_the_median_of_matched_phrases(self):
        rows = [dict(r, lang="En") for r in st.contributions(XML)]
        rows = [r for r in rows if r["at"] is not None and len(r["text"].split()) > 20]
        long = []
        for i, r in enumerate(rows * 3):
            long.append(dict(r, at=r["at"] + i * 1000, text=" ".join("w%d_%d" % (i, k) for k in range(60))))
        words = [(c["at"] + 700 + k * 0.4, w) for c in long for k, w in enumerate(c["text"].split())]
        got = st.offset(long, words)
        self.assertAlmostEqual(got, 704, delta=1)
        self.assertIsNone(st.offset(long[:2], words))

    def test_the_days_english_stream(self):
        listed = [("a", "Cyfarfod Llawn | Senedd"), ("b", "Plenary | Senedd"), ("c", "Plenary | Senedd")]
        facts = {"b": (datetime.date(2026, 12, 9), 1.0), "c": (datetime.date(2026, 12, 2), 1.0)}
        got = st.yt_stream(datetime.date(2026, 12, 2), list_fn=lambda ch: listed, facts_fn=lambda v: facts[v])
        self.assertEqual(got, ("c", "Plenary | Senedd"))
        self.assertIsNone(st.yt_stream(datetime.date(2026, 12, 3), list_fn=lambda ch: listed,
                                       facts_fn=lambda v: facts[v]))

    def test_floor_cuts_from_the_stream(self):
        req = fc.wls_floor({"text": "clip Zaynub Akbar on 2 December, Senedd"}, None,
                           today=datetime.date(2026, 12, 5), get=fake_get,
                           youtube=lambda day, rows: ("vid", "Plenary | Senedd", 700.0))
        self.assertEqual((req["kind"], req["country"], req["video"]), ("es-youtube", "gb-wls", "vid"))
        self.assertEqual((req["from_s"], req["to_s"]), (1364, 1431))
        self.assertIn("youtube.com/watch?v=vid&t=1364s", req["link"])
        self.assertIn("Video: Senedd Cymru", req["settings"]["credit"])


ALL_INDEX = ("<table><tr><th>Meeting Date</th><th>Committee</th></tr>"
             "<tr><td>17/12/2026 09:30</td><td>Finance Committee</td><td><a href=\"?meetingID=16460\">x</a></td></tr>"
             "<tr><td>16/12/2026 13:30</td><td>Plenary</td><td><a href=\"?meetingID=16477\">x</a></td></tr>"
             "<tr><td>16/12/2026 09:46</td><td>Economy, Energy and Connectivity Committee</td>"
             "<td><a href=\"?meetingID=16454\">x</a></td></tr>"
             "<tr><td>16/12/2026 09:30</td><td>Health and Social Care Committee</td>"
             "<td><a href=\"?meetingID=16473\">x</a></td></tr>"
             "<tr><td>15/12/2026 13:30</td><td>Plenary</td><td><a href=\"?meetingID=16476\">x</a></td></tr></table>")


def committee_get(url, timeout=60):
    if "committee=0" in url:
        return ALL_INDEX.encode()
    if "meetingID=16473" in url:
        return XML.encode()
    if "meetingID=16454" in url:
        return ("<root>" + block(1, "Luke Fletcher", "9003", 30, "En", "Thank you, Chair. " * 30) + "</root>").encode()
    raise AssertionError(url)


class CommitteeTest(unittest.TestCase):
    """Senedd committees by name (22 December 2026): the Record's "All" index names each meeting's committee."""

    def test_the_days_meetings(self):
        self.assertEqual([(16477, "Plenary"), (16454, "Economy, Energy and Connectivity Committee"),
                          (16473, "Health and Social Care Committee")],
                         st.meetings(datetime.date(2026, 12, 16), get=committee_get))

    def test_the_committee_named(self):
        names = ["Plenary", "Economy, Energy and Connectivity Committee", "Health and Social Care Committee"]
        self.assertEqual("Health and Social Care Committee", st.committee_named("at the health committee", names))
        self.assertIsNone(st.committee_named("at a Senedd committee", names))

    def test_answered_with_the_link_and_times(self):
        with self.assertRaises(ValueError) as e:
            fc.wls_floor({"text": "clip Zaynub Akbar at the Senedd health committee on 16 December"}, None,
                         today=datetime.date(2026, 12, 22), get=committee_get)
        msg = str(e.exception)
        self.assertIn("Zaynub Akbar, Health and Social Care Committee, 11:04 to 12:09", msg)
        self.assertIn("https://www.senedd.tv/en/16473?startPos=664", msg)

    def test_any_committee_that_day(self):
        with self.assertRaises(ValueError) as e:
            fc.wls_floor({"text": "clip Luke Fletcher at a Senedd committee on 16 December"}, None,
                         today=datetime.date(2026, 12, 22), get=committee_get)
        self.assertIn("Economy, Energy and Connectivity Committee", str(e.exception))
        self.assertIn("16454?startPos=30", str(e.exception))

    def test_not_there(self):
        with self.assertRaises(ValueError) as e:
            fc.wls_floor({"text": "clip Luke Fletcher at the Senedd health committee on 16 December"}, None,
                         today=datetime.date(2026, 12, 22), get=committee_get)
        self.assertIn("I couldn't find Luke Fletcher speaking in the Record of Health and Social Care Committee",
                      str(e.exception))
