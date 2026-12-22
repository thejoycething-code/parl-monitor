"""New Brunswick's and Nunavut's sittings by name (src/isilive_video.py, file_clips.isilive_floor): the day's
MP4 found from each Legislature's webcast pages, heard on request (src/heard.py), and the Speaker's call read
by riding. The words are those Whisper heard in New Brunswick's sitting of 4 December 2026 (6 December)."""

import datetime
import json
import os
import unittest

from src import file_clips as fc
from src import heard
from src import isilive_video as iv

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "isilive")
DAY = datetime.date(2026, 12, 4)
RIDINGS = [("Megan Mitton", "Tantramar"), ("Kris Austin", "Fredericton-Grand Lake"),
           ("David Coon", "Fredericton South-Silverwood"), ("Mike Dawson", "Miramichi West"),
           ("Michelle Conroy", "Miramichi East"), ("Ross Wetmore", "Oromocto-Sunbury"),
           ("Tammy Scott-Wallace", "Albert-Riverview"), ("Bill Hogan", "Woodstock-Hartland")]


def page(name):
    with open(os.path.join(HERE, name), "rb") as fh:
        return fh.read()


def get(url):
    return {iv.NB_LIST: page("legnb-webcasts.html"), iv.NB_PAGE % "1289": page("legnb-webcast-1289.html"),
            iv.NB_PAGE % "1287": page("legnb-webcast-1287.html"),
            iv.NU_LIST: page("nunavut-webcasts.html")}[url]


def heard_words(_key):
    with open(os.path.join(HERE, "nb-2026-12-04-heard.json"), encoding="utf-8") as fh:
        return [tuple(w) for w in json.load(fh)]


class Pages(unittest.TestCase):
    def setUp(self):
        iv._last[0] = 0.0
        self.sleep, iv.NB_DELAY = iv.NB_DELAY, 0.0

    def tearDown(self):
        iv.NB_DELAY = self.sleep

    def test_new_brunswick_sitting_file(self):
        days = iv.nb_sittings(page("legnb-webcasts.html").decode())
        self.assertIn(("1289", DAY), days)
        self.assertNotIn("1287", [w for w, _d in days])           # a committee
        self.assertEqual("https://video.isilive.ca/download/gnb/sessions/61-3/2026-12-04_flr.mp4",
                         iv.sitting("ca-nb", DAY, get=get))
        self.assertIsNone(iv.sitting("ca-nb", datetime.date(2026, 12, 6), get=get))

    def test_nunavut_english_file(self):
        self.assertEqual("https://video.isilive.ca/download/nunavut/2026/2026-11-05-eng.mp4",
                         iv.sitting("ca-nu", datetime.date(2026, 11, 5), get=get))

    def test_the_crawl_delay_is_kept(self):
        iv.NB_DELAY, slept = 10.0, []
        ticks = iter([100.0, 100.0, 103.0, 103.0])
        iv._last[0] = 0.0
        iv._polite(iv.NB_LIST, get, sleep=slept.append, clock=lambda: next(ticks))
        iv._polite(iv.NB_LIST, get, sleep=slept.append, clock=lambda: next(ticks))
        self.assertEqual([7.0], slept)


class Request(unittest.TestCase):
    def setUp(self):
        iv._last[0] = 0.0
        self.sleep, iv.NB_DELAY = iv.NB_DELAY, 0.0

    def tearDown(self):
        iv.NB_DELAY = self.sleep

    def test_queued_when_not_yet_heard(self):
        asked = []

        def ask(key, source, label, tag=None, seconds=None):
            asked.append((key, source["url"]))
            raise heard.Queued("Queued: %s" % label)
        with self.assertRaises(heard.Queued):
            fc.isilive_floor({"text": "clip Megan Mitton in the New Brunswick Legislature on 4 December"}, None,
                             today=datetime.date(2026, 12, 6), get=get, heard_words=lambda k: None, ask=ask,
                             ridings=RIDINGS)
        self.assertEqual([("ca-nb-2026-12-04", "https://video.isilive.ca/download/gnb/sessions/61-3/2026-12-04_flr.mp4")],
                         asked)

    def test_found_by_riding_once_heard(self):
        req = fc.isilive_floor({"text": "clip Megan Mitton in the New Brunswick Legislature on 4 December"}, None,
                               today=datetime.date(2026, 12, 6), get=get, heard_words=heard_words, ridings=RIDINGS)
        self.assertEqual(("isilive", "ca-nb"), (req["kind"], req["country"]))
        self.assertTrue(585 < req["from_s"] < 600 and req["to_s"] > req["from_s"] + 30)
        self.assertIn("Megan Mitton (the member for Tantramar)", req["found"])
        self.assertIn("video.isilive.ca", fc.sources()["ca-nb"]["terms"])

    def test_not_about_them(self):
        self.assertIsNone(fc.isilive_floor({"text": "clip Doug Ford in the Ontario Legislature on 4 December"}, None))


SK_RIDINGS = [("Aleana Young", "Regina South Albert"), ("Alana Ross", "Prince Albert Northcote"),
              ("Betty Nippi-Albright", "Saskatoon Centre")]


def sk_get(url):
    if url == iv.SK_DAY % "20261202":
        return page("sk-20261202.json")
    if url == iv.SK_STREAM % 19698:
        return page("sk-stream-19698.json")
    raise OSError("404 " + url)


class Saskatchewan(unittest.TestCase):
    """legassembly.sk.ca's Sliq Harmony site 00298, read 8 December 2026: the chamber's sitting only, not the
    committee room's."""

    def test_chamber_sitting(self):
        hls = iv.sitting("ca-sk", datetime.date(2026, 12, 2), get=sk_get)
        self.assertTrue(hls.startswith("https://csg002-harmony.sliq.net/00298-vod/") and "_19698_" in hls, hls)

    def test_queued_by_riding(self):
        from src import heard
        asked = []

        def ask(key, source, label, tag=None, seconds=None):
            asked.append(key)
            raise heard.Queued("Queued: %s" % label)
        self.assertEqual("ca-sk", fc.named_country("clip Aleana Young in the Saskatchewan Legislature on 2 December"))
        with self.assertRaises(heard.Queued):
            fc.isilive_floor({"text": "clip Aleana Young in the Saskatchewan Legislature on 2 December"}, None,
                             today=datetime.date(2026, 12, 8), get=sk_get, heard_words=lambda k: None, ask=ask,
                             ridings=SK_RIDINGS)
        self.assertEqual(["ca-sk-2026-12-02"], asked)



class SaskatchewanCommittees(unittest.TestCase):
    """The chair's words as Whisper heard them on 2 December 2026, "MLA" as "Emily" and McPhail as McVeigh."""
    DAY = datetime.date(2026, 12, 2)
    ROSTER = [("Jordan McPhail", "Cumberland"), ("Blaine McLeod", "Lumsden-Morse"), ("Jamie Martens", "Martensville-Blairmore"),
              ("Leroy Laliberte", "Athabasca"), ("Brad Crassweller", "White City-Qu'Appelle")]
    SAID = ("My name is Blaine McLeod. I'll be the chair. On my right is Emily Jamie Martins, Emily Brad Crasweller and sitting in "
            "for Leroy Laliberti is Emily Jordan McPhail. " + "we look forward to a good discussion " * 12
            + "and we'll begin with MLA McVeigh. Thank you. " + "I have a question about the aircraft " * 30
            + "I recognize MLA Jamie Martins. " + "So moved by me today " * 12)

    def words(self):
        return [(float(n), w) for n, w in enumerate(self.SAID.split())]

    def get(self, url):
        if "GetContentEntityByYMD" in url:
            return json.dumps({"ContentEntityDatas": [
                {"Id": 1, "Title": "20261202Debates", "Location": "Chamber"},
                {"Id": 2, "Title": "20261202Debates-IAJ", "Location": "Room8"}]}).encode()
        return b"{}"

    def test_a_garbled_call_is_read_against_those_present(self):
        got, there = iv.turns_sk(self.words(), "Jordan McPhail", [n for n, _r in self.ROSTER])
        self.assertEqual(there, ["Jamie Martens", "Brad Crassweller", "Jordan McPhail"])    # not the chair, nor the member replaced
        self.assertEqual([h for _a, _b, h in got], ["McVeigh"])
        self.assertLessEqual(got[0][1] - got[0][0], iv.SK_LONGEST)

    def test_the_committee_is_cut_and_the_floor_is_not_asked(self):
        from unittest import mock
        from src import us_floor_video as uv
        with mock.patch.object(uv, "hls", lambda _d: ("https://x.test/iaj.m3u8", None)):
            req = fc.isilive_floor({"text": "clip Jordan McPhail in the Saskatchewan Intergovernmental Affairs and Justice committee on "
                                            "2 December 2026"}, None, today=datetime.date(2026, 12, 15), src={}, get=self.get,
                                   heard_words=lambda _k: self.words(), ridings=self.ROSTER)
            self.assertEqual((req["source"]["mp4"], req["member"]["seat"]), ("https://x.test/iaj.m3u8", "Cumberland"))
            self.assertIn('heard as "McVeigh"', req["found"])
            with self.assertRaisesRegex(ValueError, "Which committee"):
                iv.sk_committee(self.DAY, "in the Saskatchewan Health committee", self.get)

if __name__ == "__main__":
    unittest.main()


NU_ROSTER = [("Brian Koonoo", "Tununiq"), ("Hannah Angootealuk", "Aivilik"), ("Fred Pedersen", "Cambridge Bay"),
             ("Johnny Mike", "Pangnirtung"), ("David Akeeagok", "Iqaluit-Niaqqunnguu"), ("Craig Simailak", "Baker Lake"),
             ("Gwen Healey Akearok", "Iqaluit Manirajak"), ("George Hickes", "Iqaluit-Tasiluk"),
             ("Janet Brewster", "Iqaluit-Sinaa"), ("Gordon Kautuk", "Uqqummiut"), ("Steven Taqtu", "Quttiktuq")]


class Nunavut(unittest.TestCase):
    """The Speaker's calls in Nunavut's member statements of 5 November 2026, as Whisper heard them: "Member for
    Tonunuk, Mr. Kunuk." (Tununiq, Brian Koonoo), "Member for Ivy League, Ms. Anguteluk." (Aivilik)."""

    def setUp(self):
        with open(os.path.join(HERE, "nu-2026-11-05-heard.json"), encoding="utf-8") as fh:
            self.words = [tuple(w) for w in json.load(fh)["words"]]
        self.ridings = [r for _n, r in NU_ROSTER]

    def test_every_member_called(self):
        got = {n: iv.turns_nu(self.words, n, r, self.ridings) for n, r in NU_ROSTER}
        called = {n for n, t in got.items() if t}
        self.assertEqual({"Brian Koonoo", "Hannah Angootealuk", "Fred Pedersen", "Johnny Mike", "David Akeeagok",
                          "Craig Simailak"}, called)
        (a, b), = got["Brian Koonoo"]
        self.assertTrue(1025 < a < 1040 and 1100 < b < 1115)

    def test_a_minister_called_by_title_and_surname(self):
        ws = [(float(k), w) for k, w in enumerate(
            "Thank you, Mr. Speaker. Minister of Justice, Mr. Hicks. Thank you, Mr. Speaker. We will review it. "
            "Member for Tununiq, Mr. Kunuk. Thank you, Mr. Speaker. Will he act? Minister Hicks. Thank you, "
            "Mr. Speaker. Yes. Thank you, Minister of Statements. Minister responsible for the Nunavut Housing "
            "Corporation, Ms. Lyle. Mr. Speaker, I rise".split())]
        self.assertEqual(["hicks", "hicks", "lyle"], [c[2] for c in iv.nu_minister_calls(ws)])
        hickes = iv.turns_nu(ws, "George Hickes", "Iqaluit-Tasiluk", ["Iqaluit-Tasiluk", "Tununiq"])
        self.assertEqual(2, len(hickes))
        self.assertLess(hickes[0][1], next(t for t, w in ws if w == "Tununiq,"))   # to the member's call

    def test_the_chairs_call_by_surname(self):
        ws = [(float(k), w) for k, w in enumerate(
            "Can the board be established? Thank you. Minister Brewster. Thank you, Mr. Chair. The answer is yes. "
            "Thank you, Chair. Mr. Mike? I'm glad to hear that.".split())]
        (a, b), = iv.turns_nu(ws, "Janet Brewster", "Iqaluit-Sinaa", ["Iqaluit-Sinaa", "Pangnirtung"])
        self.assertLess(b, next(t for t, w in ws if w == "Mike?"))
        self.assertEqual(1, len(iv.turns_nu(ws, "Johnny Mike", "Pangnirtung", ["Iqaluit-Sinaa", "Pangnirtung"])))

    def test_a_member_named_in_a_speech_is_not_called(self):
        ws = [(float(k), w) for k, w in enumerate("Congratulations to Ms. Hana Angutialuk, member for Ivy League, "
                                                   "on this tremendous success".split())]
        self.assertEqual([], iv.nu_calls(ws))


class Closing(unittest.TestCase):
    def test_a_heard_turn_ends_at_the_members_own_thanks(self):
        from src import es_youtube as yt
        text = ("I recognize the member for Tantramar. Thank you, Madam Speaker. I'm rising to speak "      # as Whisper
                + "words " * 200 + "not voting on it today. Thank you, Madam Speaker. Any other speakers on the "
                "amendment? If not, it has been moved by the member for Fredericton-Grand Lake " + "vote " * 300)
        ws = [(k * 0.5, w) for k, w in enumerate(text.split())]
        (a, b), = yt.turns_riding(ws, "Tantramar", ["Tantramar", "Fredericton-Grand Lake"], called_only=True)
        said = " ".join(w for t, w in ws if a <= t <= b)
        self.assertIn("not voting on it today", said)
        self.assertNotIn("Any other speakers", said)


BC_RIDINGS = [("Anna Kindy", "North Island"), ("David Eby", "Vancouver-Point Grey"),
              ("Kristina Loewen", "Kelowna Centre")]


def bc_get(url):
    for path, name in ((iv.BC_LIST % ("2026-05-05", 1), "bc-va-2026-05-05.html"),
                       (iv.BC_WATCH % 1922, "bc-va-watch-1922.html"), (iv.BC_WATCH % 1923, "bc-va-watch-1923.html")):
        if url == path:
            return page(name)
    raise OSError("404 " + url)


class BritishColumbia(unittest.TestCase):
    """The Hansard Video Archive (hansard.leg.bc.ca/VideoArchive), read 22 December 2026, where videoarchive.leg.bc.ca
    moved: each House sitting that day, the morning's and the afternoon's apart, every one asked to be heard before
    the request waits."""

    def test_both_sittings(self):
        got = iv.sittings("ca-bc", datetime.date(2026, 5, 5), get=bc_get)
        self.assertEqual(["ca-bc-va-2026-05-05-1922", "ca-bc-va-2026-05-05-1923"], [k for k, _u in got])
        self.assertTrue(all(u.startswith("https://hansard.leg.bc.ca/VideoArchive/Media/MeetingStream/19") and u.endswith(".m3u8") for _k, u in got), got)

    def test_every_sitting_queued(self):
        asked = []

        def ask(key, source, label, tag=None, seconds=None):
            asked.append(key)
            raise heard.Queued("Queued: %s" % label)
        self.assertEqual("ca-bc", fc.named_country("clip Anna Kindy in the British Columbia Legislature on 5 May"))
        with self.assertRaises(heard.Queued):
            fc.isilive_floor({"text": "clip Anna Kindy in the British Columbia Legislature on 5 May"}, None,
                             today=datetime.date(2026, 12, 9), get=bc_get, heard_words=lambda k: None, ask=ask,
                             ridings=BC_RIDINGS)
        self.assertEqual(["ca-bc-va-2026-05-05-1922", "ca-bc-va-2026-05-05-1923"], asked)

    def test_found_in_the_afternoon(self):
        said = ("Thank you, Speaker. The member for North Island. Thank you, Speaker. My question is for the "
                "minister of health about the clinic in Port Hardy and the families waiting there. Thank you. "
                "The member for Kelowna Centre.").split()
        words = [(10.0 + 2 * i, w) for i, w in enumerate(said)]
        req = fc.isilive_floor({"text": "clip Anna Kindy in the British Columbia Legislature on 5 May"}, None,
                               today=datetime.date(2026, 12, 9), get=bc_get,
                               heard_words=lambda k: words if k.endswith("1923") else [], ridings=BC_RIDINGS)
        self.assertEqual("ca-bc", req["country"])
        self.assertIn("/1923/", req["source"]["mp4"])
        self.assertIn("Anna Kindy (the member for North Island)", req["found"])


class Certificates(unittest.TestCase):
    """vod.leg.bc.ca leaves Sectigo's OV R36 intermediate out of its handshake (9 December 2026): ffmpeg is given
    a bundle of the trusted roots plus config/tls's intermediates, and verification stays on."""

    def test_bundle_holds_the_intermediate(self):
        from src.http import ffmpeg_env
        env = ffmpeg_env({"PATH": "/usr/bin"})
        self.assertEqual("/usr/bin", env["PATH"])
        with open(env["SSL_CERT_FILE"], encoding="utf-8") as fh:
            bundle = fh.read()
        with open(os.path.join(os.path.dirname(HERE), "..", "..", "config", "tls", "sectigo-ov-r36.pem"),
                  encoding="utf-8") as fh:
            self.assertIn(fh.read().strip(), bundle)
        self.assertGreater(bundle.count("BEGIN CERTIFICATE"), 50)      # the roots too, not the intermediates alone

    def test_the_next_day_is_not_this_one(self):
        self.assertEqual([1922, 1923], [m for m, _t in iv.bc_meetings(page("bc-va-2026-05-05.html"), datetime.date(2026, 5, 5))])
        self.assertEqual([1924], [m for m, _t in iv.bc_meetings(page("bc-va-2026-05-05.html"), datetime.date(2026, 5, 6))])

    def test_a_day_the_archive_does_not_hold(self):
        with self.assertRaises(ValueError) as e:
            fc.isilive_floor({"text": "clip Anna Kindy in the British Columbia Legislature on 5 May"}, None,
                             today=datetime.date(2026, 12, 9), get=lambda u: b"<html>Displaying 0 out of 0</html>",
                             heard_words=lambda k: None, ridings=BC_RIDINGS)
        self.assertIn("moved to hansard.leg.bc.ca", str(e.exception))

    def test_the_committee_of_supply(self):
        asked = []

        def get(url):
            if url == iv.BC_LIST % ("2026-05-05", 2):
                return page("bc-va-2026-05-05.html").replace(b"House \xe2\x80\x94 Tuesday", b"Committee A \xe2\x80\x94 Tuesday")
            if url.startswith(iv.BC_ARCHIVE + "/Meetings?"):
                return b"<html></html>"
            return bc_get(url)

        def ask(key, source, label, tag=None, seconds=None):
            asked.append(key)
            raise heard.Queued("Queued: %s" % label)
        with self.assertRaises(heard.Queued):
            fc.isilive_floor({"text": "clip Anna Kindy at the British Columbia Committee of Supply on 5 May"}, None,
                             today=datetime.date(2026, 12, 9), get=get, heard_words=lambda k: None, ask=ask,
                             ridings=BC_RIDINGS)
        self.assertEqual(["ca-bc-va-2026-05-05-1922", "ca-bc-va-2026-05-05-1923"], asked)


class HearWhole(unittest.TestCase):
    """22 December 2026: ffmpeg's TLS stalls 390 KB into BC's archive files, so the hearer fetches the lowest
    rendition's single MP4 whole first."""

    def test_the_lowest_rendition_is_heard(self):
        self.assertEqual("https://hansard.leg.bc.ca/VideoArchive/Media/MeetingStream/1924/BCLEG_HOUSE_2605061329_0033-240p.mp4",
                         iv.hear_url("https://hansard.leg.bc.ca/VideoArchive/Media/MeetingStream/1924/BCLEG_HOUSE_2605061329_0033.m3u8"))
        self.assertEqual("https://example.org/a.mp4", iv.hear_url("https://example.org/a.mp4"))

    def test_fetched_whole_then_read_locally(self):
        import os
        import tempfile
        from unittest import mock
        from src import heard
        got = {}

        def whole(url, path):
            got["url"], got["path"] = url, path
            return path

        def run(cmd, **kw):
            got["input"] = cmd[cmd.index("-i") + 1]
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(heard, "_whole", whole), \
                mock.patch.object(heard.subprocess, "run", run):
            heard._audio({"url": "https://hansard.leg.bc.ca/VideoArchive/Media/MeetingStream/1/x-240p.mp4"},
                         os.path.join(tmp, "sitting.wav"), "ffmpeg")
        self.assertEqual(got["input"], got["path"])
        self.assertTrue(got["path"].endswith("source.mp4"))


class NewBrunswickCommittees(unittest.TestCase):
    """22 December 2026: legnb.ca's webcasts list carries the committees too, each page's player naming its MP4."""

    def setUp(self):
        iv._last[0] = 0.0
        self.sleep, iv.NB_DELAY = iv.NB_DELAY, 0.0

    def tearDown(self):
        iv.NB_DELAY = self.sleep

    def test_the_committee_that_met(self):
        name, key, url = iv.nb_committee(datetime.date(2026, 12, 2), "clip X at the economic policy committee", get)
        self.assertEqual(("Standing Committee on Economic Policy", "ca-nb-com-1287"), (name, key))
        self.assertEqual("https://video.isilive.ca/download/gnb/committees/standing%20committee%20on%20economic%20policy/"
                         "2026-12-02_flr.mp4", url)
        self.assertEqual(key, iv.nb_committee(datetime.date(2026, 12, 2), "a committee", get)[1])   # the only one

    def test_a_day_with_none(self):
        with self.assertRaises(ValueError):
            iv.nb_committee(datetime.date(2026, 12, 3), "the economic policy committee", get)

    def test_the_sittings_are_unchanged(self):
        self.assertTrue(all(isinstance(d, datetime.date) for _w, d in iv.nb_sittings(page("legnb-webcasts.html").decode())))

    ROSTER = ["Ian Lee", "Rob Weir", "Megan Mitton", "Jacques LeBlanc", "Marco LeBlanc", "Sam Johnston"]
    WORDS = [(t * 10.0, x) for t, x in enumerate(
        "So Mr. Weir? Oh, Mr. Lee. Day two. Good morning, Mr. Martin. Questions here. Thank you. Mr. Kuhn. Thank you, "
        "Madam Chair. More questions. Thank you very much Mr. Johnston. Thank you sir. If we could move to Ms. Mitten "
        "please. Thank you, Madam Chair. Thank you, Mr. Weir. Mr. LeBlanc. Thank you, Madam Chair. Done.".split())]

    def test_called_by_title_and_surname(self):
        lee = iv.turns_nb_com(self.WORDS, "Ian Lee", self.ROSTER)
        self.assertEqual([(60.0, 180.0, "Lee")], lee)              # to "Mr. Kuhn.", whom the roster doesn't hold
        self.assertEqual(1, len(iv.turns_nb_com(self.WORDS, "Megan Mitton", self.ROSTER)))    # heard "Mitten"

    def test_thanked_or_named_before_another_is_not_called(self):
        self.assertEqual([], iv.turns_nb_com(self.WORDS, "Rob Weir", self.ROSTER))
        self.assertEqual([], iv.turns_nb_com(self.WORDS, "Sam Johnston", self.ROSTER))
        self.assertEqual([], iv.turns_nb_com(self.WORDS, "Marco LeBlanc", self.ROSTER))      # a shared surname

