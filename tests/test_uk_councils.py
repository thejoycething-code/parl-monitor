"""UK council meetings (src/ingest/uk_councils.py, tools/uk_councils_pull.py).

Fixtures are Manchester City Council's Modern.gov web service as it answered on
22 December 2026, trimmed: committees, the Children and Young People Scrutiny
Committee's 2026 meetings, and Full Council of 23 September 2026 (three agenda
items, five attendees)."""

import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, filter as filt  # noqa: E402
from src.ingest import uk_councils as ukc  # noqa: E402
import uk_councils_pull as pull  # noqa: E402
import uk_councils_survey as survey  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "uk_councils")


def fixture(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as fh:
        return fh.read()


SYNTHETIC = """<?xml version="1.0" encoding="utf-8"?>
<meeting>
  <meetingid>9001</meetingid>
  <meetingdate>10/12/2026</meetingdate>
  <iswebcast>True</iswebcast>
  <minutepublished>True</minutepublished>
  <agendaitems>
    <agendaitem>
      <agendaitemid>77</agendaitemid>
      <agendaitemtitle>Notice of Motion - Safe access zones</agendaitemtitle>
      <agendatext></agendatext>
      <fulldisplaynumberformat>12.</fulldisplaynumberformat>
      <minutesnonemptyhtmlbody>&lt;p class="MsoNormal"&gt;Councillor J Smith moved the following
motion, which was seconded by Councillor Brown.&lt;/p&gt;&lt;p&gt;This Council asks officers to
consider a Public Spaces Protection Order creating a safe access zone around the abortion
clinic on Station Road.&lt;/p&gt;&lt;p&gt;The motion was carried.&lt;/p&gt;</minutesnonemptyhtmlbody>
      <linkeddocuments><linkeddoc><title>Abortion clinic report</title></linkeddoc></linkeddocuments>
    </agendaitem>
    <agendaitem>
      <agendaitemid>78</agendaitemid>
      <agendaitemtitle>Bus lanes</agendaitemtitle>
      <minutesnonemptyhtmlbody>&lt;p&gt;Councillor Brown asked about bus lanes.&lt;/p&gt;</minutesnonemptyhtmlbody>
    </agendaitem>
  </agendaitems>
  <attendees>
    <attendee memberid="1" name="Councillor Jane Smith" roledescription="Committee Member" politicalparty="CON" ward="North"><url>u</url></attendee>
    <attendee memberid="2" name="Councillor Ann Brown" roledescription="Chair" politicalparty="LAB" ward="South"><url>u</url></attendee>
  </attendees>
</meeting>
"""


class ParseTests(unittest.TestCase):
    def test_committees_and_which_are_read(self):
        coms = {c.id: c for c in ukc.parse_committees(fixture("manchester-committees.xml"))}
        self.assertEqual(coms[135].title, "Council")
        self.assertTrue(ukc.wanted(coms[135]))            # full council: motions
        self.assertTrue(ukc.wanted(coms[147]))            # Executive
        self.assertTrue(ukc.wanted(coms[145]))            # scrutiny, children
        self.assertTrue(ukc.wanted(coms[142]))            # health scrutiny
        self.assertFalse(ukc.wanted(coms[151]))           # planning
        self.assertFalse(ukc.wanted(coms[144]))           # audit
        self.assertFalse(ukc.wanted(coms[153]))           # licensing hearings
        self.assertFalse(ukc.wanted(coms[260]))           # expired

    def test_committee_system_decision_committees_are_read(self):
        for title in ("Strategy and Resources Committee", "Crime and Disorder Committee",
                      "Strategy & Resources Committee", "Strategy &amp; Resources Committee",
                      "West Surrey Shadow Authority"):
            self.assertTrue(ukc.wanted(ukc.Committee(1, title, "", True)), title)
        self.assertFalse(ukc.wanted(ukc.Committee(1, "West Surrey Shadow Authority Audit and Governance Committee", "", True)))

    def test_meetings_list(self):
        refs = ukc.parse_meetings(fixture("manchester-meetings-c145.xml"))
        self.assertEqual(refs[0].id, 4992)
        self.assertEqual(refs[0].date, "2026-01-07")
        self.assertEqual(len(refs), 10)

    def test_meeting_items_and_attendees(self):
        m = ukc.parse_meeting(fixture("manchester-meeting-5338.xml"))
        self.assertEqual((m.id, m.date), (5338, "2026-09-23"))
        self.assertTrue(m.minutes_published)
        titles = [i.title for i in m.items]
        self.assertIn("Notice of Motion - Protect Children's Services from waste, fraud and abuse", titles)
        motion = [i for i in m.items if i.title.startswith("Notice of Motion")][0]
        self.assertTrue(motion.minute.startswith("Councillor D Evans submitted the following motion"))
        self.assertNotIn("\n\n", motion.minute)
        # Word's wrapped lines are joined: a paragraph is one line
        self.assertIn("which was seconded by Councillor Astley.", motion.minute.split("\n")[0])
        parties = {a.name: a.party for a in m.attendees}
        self.assertEqual(parties["Councillor Dylan Evans"], "REFORM")

    def test_speaker_and_party(self):
        m = ukc.parse_meeting(fixture("manchester-meeting-5338.xml"))
        motion = [i for i in m.items if i.title.startswith("Notice of Motion")][0]
        who = ukc.speaker_in(motion.minute.split("\n")[0], motion.minute)
        self.assertEqual(who, "D Evans")
        # two Councillors Evans sat: the initial picks Dylan, not Glynn
        self.assertEqual(ukc.party_of(who, m.attendees)[0], "REFORM")
        self.assertEqual(ukc.party_of("Evans", m.attendees), ("", ""))   # ambiguous: no guess

    def test_office_holders(self):
        self.assertEqual(ukc.office_in("The Leader of the Council (Councillor Bev Craig) said that"),
                         ("Leader of the Council", "Bev Craig"))
        self.assertEqual(ukc.office_in("The Executive Member for Schools stated that it was")[0],
                         "Executive Member for Schools")
        self.assertEqual(ukc.office_in("Officers advised that"), (None, None))

    def test_quote_is_capped(self):
        long = "This is a sentence about the motion. " * 30
        q = ukc.quote_of(long)
        self.assertLessEqual(len(q), 404)
        self.assertTrue(q.endswith("..."))


class MomentTests(unittest.TestCase):
    def setUp(self):
        self.tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
        self.wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
        self.council = {"slug": "testshire", "name": "Testshire Council",
                        "base": "https://democracy.testshire.gov.uk/"}
        self.com = ukc.Committee(135, "Council")

    def test_a_motion_on_our_ground_is_one_moment_with_speaker_party_and_link(self):
        m = ukc.parse_meeting(SYNTHETIC)
        rows = pull.moments_for(self.council, m, self.com, self.tax, self.wl)
        self.assertEqual(len(rows), 1)          # the bus lanes item is not ours
        r = rows[0]
        self.assertIn("safe access zone", r["quote"])
        self.assertEqual(r["speaker"], "Councillor J Smith")
        self.assertEqual(r["party"], "CON")
        self.assertIn("1", r["areas"])
        self.assertEqual(r["source_kind"], "minutes")
        self.assertEqual(r["source_url"],
                         "https://democracy.testshire.gov.uk/ieListDocuments.aspx?CId=135&MId=9001")
        self.assertEqual(r["video_url"], r["source_url"])   # webcast: the meeting page carries it
        self.assertTrue(r["moment_id"].startswith("ukc:testshire:9001:77:"))

    def test_save_and_already_read(self):
        m = ukc.parse_meeting(SYNTHETIC)
        rows = pull.moments_for(self.council, m, self.com, self.tax, self.wl)
        with tempfile.TemporaryDirectory() as d:
            conn = db.init_db(db.connect(os.path.join(d, "t.db")))
            meeting = dict(council="testshire", meeting_id=9001, committee_id=135, committee="Council",
                           dated="2099-01-01", webcast=1, minutes_published=1, items=2, moments=1, url="u")
            pull.save(conn, [meeting], rows, "2026-12-22T00:00:00Z")
            pull.save(conn, [meeting], rows, "2026-12-23T00:00:00Z")     # re-read: no duplicates
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM uk_council_moments").fetchone()[0], 1)
            self.assertIn(("testshire", 9001), pull.already_read(conn, "2000-01-01"))
            conn.execute("UPDATE uk_council_meetings SET minutes_published=0")
            self.assertNotIn(("testshire", 9001), pull.already_read(conn, "2000-01-01"))
            conn.close()


class SurveyTests(unittest.TestCase):
    def test_registrable_domain(self):
        self.assertEqual(survey.registrable("new.devon.gov.uk"), "devon.gov.uk")
        self.assertEqual(survey.registrable("manchester.gov.uk"), "manchester.gov.uk")

    def test_modern_gov_answer(self):
        self.assertTrue(survey.is_moderngov(fixture("manchester-committees.xml")))
        self.assertFalse(survey.is_moderngov("<html>403 Forbidden</html>"))

    def test_slug_for_councils_gov_uk_does_not_name(self):
        self.assertEqual(survey.slug_of({"gov-uk-slug": "", "nice-name": "North Yorkshire",
                                         "official-name": "North Yorkshire Council"}), "north-yorkshire")


class ConfigTests(unittest.TestCase):
    def test_overrides_turn_a_council_off_and_refused_hosts_are_kept(self):
        with tempfile.TemporaryDirectory() as d:
            cfg, over = os.path.join(d, "c.yaml"), os.path.join(d, "o.yaml")
            with open(cfg, "w") as fh:
                fh.write("councils:\n"
                         "- {slug: a, name: A, platform: moderngov, base: 'https://a/'}\n"
                         "- {slug: b, name: B, platform: moderngov, base: 'https://b/'}\n"
                         "- {slug: c, name: C, platform: unknown, refused: 'https://democracy.c'}\n"
                         "- {slug: d, name: D, platform: unknown}\n")
            with open(over, "w") as fh:
                fh.write("councils:\n  b: {disabled: true, note: moved to another system}\n")
            got = pull.load_councils(cfg, over)
            self.assertEqual([c["slug"] for c in got], ["a", "c"])
            self.assertEqual(got[1]["base"], "https://democracy.c/")

    def test_the_shipped_list_reads(self):
        got = pull.load_councils()
        self.assertGreater(len(got), 150)
        self.assertTrue(all(c["base"].endswith("/") for c in got))


if __name__ == "__main__":
    unittest.main()


PAGE = """<script>var mgMeetingMedia;
mgMeetingMedia = new mgMediaPlayer(mgJQuery, "mgMeetingMedia", [{"Title":"Webcast for G&A 15 October 2026","Url":"https://vimeo.com/1240687077/d3f53b0c97?share=copy","Type":"Link","IsAudioFile":"False","IsYoutube":"False"},{"Title":"Council","Url":"https://www.youtube.com/embed/5araFqmR6pU","IsAudioFile":"False","IsYoutube":"True"}], {MediaSelectFunction: StopAllPlayers});</script>
<a href="http://kent.public-i.tv/site/mg_bounce.php?mg_a_id=69225&amp;mg_m_id=9800&amp;language=en_GB">View the webcast</a>
<a href="https://kent.public-i.tv/site/mg_bounce.php?mg_a_id=69226&amp;mg_m_id=9800&amp;language=en_GB">View the webcast</a>
"""
LANDED = '<meta property="og:url" content="https://kent.public-i.tv/core/portal/webcast_interactive/1038292/start_time/113000?force_language_code=en_GB">'


class VideoTests(unittest.TestCase):
    def test_the_meeting_page_names_its_recordings_and_item_times(self):
        media, bounces = ukc.parse_media(PAGE)
        self.assertEqual([m.kind for m in media], ["vimeo", "youtube", "public-i"])
        self.assertEqual(media[1].video_id, "5araFqmR6pU")
        self.assertEqual(sorted(bounces), [69225, 69226])
        self.assertTrue(bounces[69225].startswith("https://kent.public-i.tv/site/mg_bounce.php?mg_a_id=69225&mg_m_id"))
        self.assertEqual(ukc.public_i_start(LANDED),
                         ("https://kent.public-i.tv/core/portal/webcast_interactive/1038292", 113))
        self.assertEqual(ukc.parse_media("<html>nothing</html>"), ([], {}))

    def test_what_was_said_and_who_said_it(self):
        said = ("thank you chair I call councillor smith please councillor smith thank you chair I want to "
                "talk about the abortion clinic on station road and the safe access zone that officers propose "
                "for the area outside it").split()
        words = [(100.0 + 2 * i, w) for i, w in enumerate(said)]
        people = [ukc.Attendee("Councillor Jane Smith", "CON"), ukc.Attendee("Councillor Ann Brown", "LAB")]
        windows = ukc.spoken_windows(words, seconds=20)
        self.assertGreater(len(windows), 1)
        self.assertEqual(" ".join(t for _a, _b, t in windows), " ".join(said))
        at = ukc.first_heard(words, ["abortion", "safe access zone*"])
        self.assertEqual(at, 100.0 + 2 * said.index("abortion"))
        self.assertEqual(ukc.heard_speaker(words, at, people).name, "Councillor Jane Smith")
        self.assertIsNone(ukc.heard_speaker(words, at, people, look_back=5))     # named too long before
        twins = people + [ukc.Attendee("Councillor Bob Smith", "LAB")]
        self.assertIsNone(ukc.heard_speaker(words, at, twins))                   # two Smiths: no guess

    def test_a_channel_video_is_matched_by_date_and_committee(self):
        import datetime
        import uk_councils_video as video
        day = datetime.date(2026, 9, 23)
        self.assertTrue(video.title_matches("Full Council - Wednesday 23rd September 2026", day, "Council"))
        self.assertTrue(video.title_matches("Council meeting 23.09.26", day, "Council"))
        self.assertFalse(video.title_matches("Cabinet 23/09/2026", day, "Council"))
        self.assertFalse(video.title_matches("Full Council 3 September 2026", day, "Council"))
        self.assertTrue(video.title_matches("Health Scrutiny 23/09/2026", day, "Health Scrutiny Committee"))


class FakeClient:
    def __init__(self, pages):
        self.pages = pages

    def get_text(self, url, feed, slug, archive=True, **kw):
        for key, body in self.pages.items():
            if key in url:
                return body
        from src.http import FetchError
        raise FetchError(url, feed, slug, 1, "HTTP Error 403: Forbidden")


class VideoStepTests(unittest.TestCase):
    def test_a_public_i_council_times_its_moments_by_agenda_item(self):
        import uk_councils_video as video
        tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
        wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
        page = PAGE.replace("new mgMediaPlayer", "old")     # Public-i links only
        council = {"slug": "kent", "name": "Kent County Council", "base": "https://democracy.kent.gov.uk/"}
        with tempfile.TemporaryDirectory() as d:
            conn = db.init_db(db.connect(os.path.join(d, "t.db")))
            url = "https://democracy.kent.gov.uk/ieListDocuments.aspx?CId=144&MId=9800"
            pull.save(conn, [dict(council="kent", meeting_id=9800, committee_id=144, committee="County Council",
                                  dated="2026-12-10", webcast=1, minutes_published=1, items=1, moments=1, url=url)],
                      [dict(moment_id="ukc:kent:9800:69225:abc", council="kent", council_name="Kent", body="County Council",
                            meeting_id=9800, meeting_date="2026-12-10", item_title="Motion", source_kind="minutes",
                            source_url=url, speaker=None, party=None, role=None, quote="q", areas="[1]",
                            matched_terms='["abortion"]', video_url=url, start_seconds=None)], "now")
            rows = video.wanted_meetings(conn, "2026-01-01")
            self.assertEqual(len(rows), 1)
            pull.save(conn, [dict(council="kent", meeting_id=9801, committee_id=144, committee="County Council",
                                  dated="2026-12-11", webcast=1, minutes_published=1, items=1, moments=0, url=url)],
                      [], "now")
            self.assertEqual(len(video.wanted_meetings(conn, "2026-01-01")), 2)
            self.assertEqual([r[1] for r in video.wanted_meetings(conn, "2026-01-01", moments_only=True)], [9800])
            conn.execute("DELETE FROM uk_council_meetings WHERE meeting_id = 9801")
            client = FakeClient({"ieListDocuments": page, "mg_bounce": LANDED})
            media, words, timed = video.do_meeting(conn, client, council, rows[0], tax, wl, False, d, {}, "now")
            self.assertEqual((media.kind, words, timed), ("public-i", 0, 1))
            got = conn.execute("SELECT video_url, start_seconds FROM uk_council_moments").fetchone()
            self.assertEqual(tuple(got), ("https://kent.public-i.tv/core/portal/webcast_interactive/1038292/start_time/113000", 113))
            self.assertEqual(video.wanted_meetings(conn, "2026-01-01"), [])        # looked at once
            video.save_video(conn, "kent", 9802, None, 0, None, "now")             # no recording found
            pull.save(conn, [dict(council="kent", meeting_id=9802, committee_id=144, committee="County Council",
                                  dated="2026-12-12", webcast=1, minutes_published=1, items=1, moments=0, url=url)],
                      [], "now")
            self.assertEqual(video.wanted_meetings(conn, "2026-01-01"), [])
            self.assertEqual([r[1] for r in video.wanted_meetings(conn, "2026-01-01", retry_none=True)], [9802])
            video.save_video(conn, "kent", 9802, media, 0, None, "now")            # found on the second look
            self.assertEqual([r[0] for r in conn.execute(
                "SELECT kind FROM uk_council_videos WHERE meeting_id = 9802")], ["public-i"])
            conn.close()


class SharedHostTests(unittest.TestCase):
    def test_committee_prefix_splits_a_shared_host(self):
        sh = {"committee_prefix": "South Hams"}
        com = lambda t: ukc.Committee(id=1, title=t)
        self.assertTrue(pull.ours(sh, com("South Hams Council")))
        self.assertFalse(pull.ours(sh, com("West Devon Council")))
        self.assertTrue(pull.ours({}, com("West Devon Council")))



class PageLinkedMediaTests(unittest.TestCase):
    def test_a_recording_linked_in_the_page_itself(self):
        found, _ = ukc.parse_media('<p>When the meeting is live the committee can be watched '
                                   '<a href="https://youtube.com/live/PwrPkmWa8-A?feature=share">here</a></p>')
        self.assertEqual([(m.kind, m.video_id) for m in found], [("youtube", "PwrPkmWa8-A")])

    def test_an_embedded_public_i_webcast(self):
        found, _ = ukc.parse_media('<iframe src="https://cardiff.public-i.tv/core/l/en_GB/justwidget/'
                                   'mod_gov_embed/9063/autostart/0"></iframe>')
        self.assertEqual([(m.kind, m.url) for m in found],
                         [("public-i", "https://cardiff.public-i.tv/core/l/en_GB/justwidget/mod_gov_embed/9063")])

    def test_the_media_player_list_wins(self):
        page = PAGE if "new mgMediaPlayer" in PAGE else ""
        if page:
            found, _ = ukc.parse_media(page + '<a href="https://youtu.be/AAAAAAAAAAA">old</a>')
            self.assertNotIn("AAAAAAAAAAA", [m.video_id for m in found])
