"""Canada's debates on the staff site (22 October 2026, branch ca-debates-link):
the reader adapter's debate items (src/editions/ca.py DEBATES), the issue
pages' Debates table with who spoke (src/country_pages.debates_table), the
profile's "Debates on our ground they spoke in" and the member card's "spoke
in N debates" (src/member_profiles.py, src/member_cards.py). No network: a
store built in memory."""

import datetime
import json
import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import country_edition as ce  # noqa: E402
from src import country_pages as cp  # noqa: E402
from src import db, member_cards as mc, member_profiles as mp  # noqa: E402
from src.editions import ca as ed_ca  # noqa: E402

SINCE, UNTIL = "2026-04-22", "2026-10-22"
MAID = "Medical assistance in dying for mental illness alone must never come into force."


def store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    conn.row_factory = sqlite3.Row
    conn.execute("INSERT INTO ca_members (person_id, name, party) VALUES ('105774', 'Tamara Jansen', 'Conservative')")
    conn.execute("INSERT INTO ca_members (person_id, name, party) VALUES ('30552', 'Kevin Lamoureux', 'Liberal')")
    conn.execute("INSERT INTO ca_senators (person_id, name, affiliation) VALUES ('senator-2813', 'Martin, Yonah', 'C')")
    conn.execute("INSERT INTO ca_senate_sittings (sitting_key, parliament, session, number, date, url) VALUES "
                 "('451/093db_2026-10-20', 45, 1, 93, '2026-10-20', "
                 "'https://sencanada.ca/en/content/sen/chamber/451/debates/093db_2026-10-20-e')")
    conn.execute("INSERT INTO ca_committee_meetings (meeting_key, committee, parliament, session, number, date, "
                 "studies, evidence_url) VALUES ('45-1-AMAD-5', 'AMAD', 45, 1, 5, '2026-04-27', ?, "
                 "'https://www.ourcommons.ca/DocumentViewer/en/45-1/AMAD/meeting-5/evidence')",
                 (json.dumps(["Eligibility of Persons Whose Sole Underlying Medical Condition is a Mental Illness"]),))
    return conn


def speech(conn, sid, sitting, date, speaker, subject, pid, party=None, bill=None, chamber=None, forum=None,
           areas=(2,)):
    conn.execute("INSERT INTO ca_speeches (speech_id, sitting_key, date, time, subject, bill_number, person_id, "
                 "speaker, party, text, areas, matched_terms, excerpt, chamber, forum, committee) "
                 "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                 (sid, sitting, date, "10:00", subject, bill, pid, speaker, party, MAID, json.dumps(list(areas)),
                  json.dumps(["medical assistance in dying"]), MAID, chamber, forum,
                  "AMAD" if forum == "committee" else None))


def fill(conn):
    speech(conn, "h1", "45-1-142", "2026-09-23", "Tamara Jansen (Abbotsford, CPC)", "Criminal Code", "105774",
           "Conservative", bill="C-218")
    speech(conn, "h2", "45-1-142", "2026-09-23", "Kevin Lamoureux", "Criminal Code", "30552", "Liberal",
           bill="C-218")
    speech(conn, "h3", "45-1-142", "2026-09-23", "Tamara Jansen (Abbotsford, CPC)", "Criminal Code", "105774",
           "Conservative", bill="C-218")
    # The same title on another day is another debate.
    speech(conn, "h4", "45-1-143", "2026-09-24", "Tamara Jansen (Abbotsford, CPC)", "Criminal Code", "105774",
           "Conservative", bill="C-218")
    speech(conn, "s1", "451/093db_2026-10-20", "2026-10-20", "Senator Martin", "Criminal Code - Bill to Amend",
           "senator-2813", bill="S-231", chamber="senate", forum="floor")
    speech(conn, "c1", "45-1-AMAD-5", "2026-04-27", "Tamara Jansen", "Committee evidence", "105774",
           "Conservative", chamber="commons", forum="committee")
    speech(conn, "u1", "45-1-142", "2026-09-23", "An unresolved member", "Criminal Code", None, bill="C-218")
    speech(conn, "m1", "45-1-142", "2026-09-23", "Kevin Lamoureux", "Immigration", "30552", areas=(11,))
    conn.execute("INSERT INTO ca_testimony (testimony_id, intervention_id, meeting_key, committee, date, time, "
                 "subject, witness, organisation, text, excerpt, areas, matched_terms) VALUES "
                 "('t1', '1', '45-1-AMAD-5', 'AMAD', '2026-04-27', '11:00', 'MAID MI-SUMC', 'Dr. Ramona Coelho', "
                 "'As an Individual', ?, ?, '[2]', '[\"MAID\"]')", (MAID, MAID))


class AdapterTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        fill(self.conn)
        self.items = ed_ca.items(self.conn, SINCE, UNTIL, {})
        self.debates = {it["key"]: it for it in self.items if it["kind"] == "speech"}

    def test_one_item_per_floor_debate_and_day_and_per_committee_meeting(self):
        self.assertEqual(sorted(self.debates), [
            "committee/45-1-AMAD-5", "commons/2026-09-23/C-218", "commons/2026-09-24/C-218",
            "senate/2026-10-20/S-231"])

    def test_speakers_once_each_with_roster_name_party_key_and_count(self):
        sps = self.debates["commons/2026-09-23/C-218"]["speakers"]
        self.assertEqual([(s["name"], s["party"], s["key"], s["speeches"]) for s in sps],
                         [("Tamara Jansen", "Conservative", "105774", 2), ("Kevin Lamoureux", "Liberal", "30552", 1),
                          ("An unresolved member", None, None, 1)])
        sen = self.debates["senate/2026-10-20/S-231"]["speakers"][0]
        self.assertEqual((sen["name"], sen["roster"], sen["key"]), ("Yonah Martin", "Martin, Yonah", "senator-2813"))

    def test_official_links_house_senate_and_committee(self):
        self.assertEqual(self.debates["commons/2026-09-23/C-218"]["url"],
                         "https://www.ourcommons.ca/DocumentViewer/en/45-1/house/sitting-142/hansard")
        self.assertEqual(self.debates["senate/2026-10-20/S-231"]["url"],
                         "https://sencanada.ca/en/content/sen/chamber/451/debates/093db_2026-10-20-e")
        cm = self.debates["committee/45-1-AMAD-5"]
        self.assertEqual(cm["url"], "https://www.ourcommons.ca/DocumentViewer/en/45-1/AMAD/meeting-5/evidence")
        self.assertEqual(cm["chamber"], "House of Commons committee AMAD")
        self.assertEqual(cm["witnesses"], ["Dr. Ramona Coelho (As an Individual)"])
        self.assertTrue(cm["title"].startswith("Eligibility of Persons"))

    def test_hidden_area_never_a_debate(self):
        self.assertFalse(any("Immigration" in it["title"] for it in self.debates.values()))

    def test_the_judge_reads_floor_debates_only(self):
        keys = {it["key"] for it in ed_ca.judge_items(self.conn, SINCE, UNTIL, {}) if it["kind"] == "speech"}
        self.assertEqual(keys, {"commons/2026-09-23/C-218", "commons/2026-09-24/C-218", "senate/2026-10-20/S-231"})

    def test_debates_with_speakers_are_never_folded_by_title(self):
        got = ce.collapse_titles(list(self.debates.values()))
        self.assertEqual(len(got), 4)
        plain = [dict(it, speakers=None) for it in self.debates.values()]
        for it in plain:
            it.pop("speakers")
        self.assertEqual(len(ce.collapse_titles(plain)), 3)


class IssuePageTests(unittest.TestCase):
    def setUp(self):
        conn = store()
        fill(conn)
        self.items = [it for it in ed_ca.items(conn, SINCE, UNTIL, {}) if it["kind"] == "speech"]
        self.tmp = tempfile.TemporaryDirectory()
        os.makedirs(os.path.join(self.tmp.name, "ca"))
        open(os.path.join(self.tmp.name, "ca", "tamara-jansen-105774.md"), "w").close()
        open(os.path.join(self.tmp.name, "ca", "martin-yonah-senator-2813.md"), "w").close()

    def tearDown(self):
        self.tmp.cleanup()

    def test_speakers_link_their_profiles_where_one_exists(self):
        self.assertEqual(cp.link_speakers(self.items, self.tmp.name), 4)
        sps = {s["name"]: s.get("url") for it in self.items for s in it["speakers"]}
        self.assertEqual(sps["Tamara Jansen"], "/ca/members/tamara-jansen-105774.html")
        self.assertEqual(sps["Yonah Martin"], "/ca/members/martin-yonah-senator-2813.html")
        self.assertIsNone(sps["Kevin Lamoureux"])

    def test_issue_page_debates_table(self):
        cp.link_speakers(self.items, self.tmp.name)
        today = datetime.date(2026, 10, 22)
        data = cp.issue_data(2, "Assisted dying", [], self.items, [], [], [], [], {}, today)
        self.assertEqual(len(data["debates"]), 4)
        md = cp.issue_page(data, "Assisted dying", "Canada", today)
        self.assertIn("## Debates (4)", md)
        self.assertIn("| Date | Debate | Chamber | Who spoke | Why it is here |", md)
        self.assertIn("[Criminal Code (Bill C-218)](https://www.ourcommons.ca/DocumentViewer/en/45-1/house/"
                      "sitting-142/hansard) | House of Commons | [Tamara Jansen](/ca/members/tamara-jansen-105774.html)"
                      " (Conservative), Kevin Lamoureux (Liberal), An unresolved member |", md)
        self.assertIn("witnesses: Dr. Ramona Coelho (As an Individual)", md)
        self.assertIn("https://sencanada.ca/en/content/sen/chamber/451/debates/093db_2026-10-20-e", md)

    def test_items_without_speakers_keep_the_three_column_table(self):
        today = datetime.date(2026, 10, 22)
        it = ce.item("fr", "speech", "d1", "2026-10-01", "Fin de vie", [2], 1, takeaway="2 speeches")
        data = cp.issue_data(2, "Assisted dying", [], [it], [], [], [], [], {}, today)
        self.assertIn("| Date | Debate | What was said |", cp.issue_page(data, "Assisted dying", "France", today))


class ProfileAndCardTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        fill(self.conn)

    def test_debates_of_per_member_newest_first_with_their_own_areas(self):
        got = mp.debates_of(ed_ca.items(self.conn, "0000", UNTIL, {}))
        self.assertEqual(sorted(got), ["105774", "30552", "senator-2813"])
        self.assertEqual(len(got["105774"]), 3)
        m = mp.Member("105774", "Tamara Jansen", debates=sorted(got["105774"], key=lambda r: r["date"], reverse=True))
        self.assertTrue(mp.has_record(m))
        text = "\n".join(mp.render_debates(m))
        self.assertIn("## Debates on our ground they spoke in (3)", text)
        self.assertIn("| 23 Sep 2026 | [Criminal Code (Bill C-218)](https://www.ourcommons.ca/DocumentViewer/en/"
                      "45-1/house/sitting-142/hansard) | House of Commons | 2 | assisted dying |", text)

    def test_card_spoke_in_for_canada_only(self):
        today = "2026-10-22"
        got = mc.spoke(self.conn, "ca", today)
        self.assertEqual(got["105774"], [3, "2026-09-24"])
        self.assertEqual(mc.spoke(self.conn, "fr", today), {})
        cards = mc.fields(self.conn, "ca", [("105774", "Tamara Jansen")], today, photo_fn=False,
                          profiles_dir=os.path.join(ROOT, "no-such-dir"))
        self.assertEqual(cards["105774"]["sp"], [3, "2026-09-24"])

    def test_card_template_draws_spoke_in(self):
        with open(mc.TEMPLATE, encoding="utf-8") as fh:
            self.assertIn("Spoke in <b>${o.spoke[0]} debate", fh.read())
        with open(os.path.join(ROOT, "templates", "country-votes.html"), encoding="utf-8") as fh:
            self.assertIn("spoke: c.sp", fh.read())


if __name__ == "__main__":
    unittest.main()
