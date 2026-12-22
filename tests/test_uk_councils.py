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
