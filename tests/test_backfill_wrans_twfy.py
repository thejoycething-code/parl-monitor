"""tools/backfill_wrans_twfy.py: written answers 2010-14 from parlparse."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import backfill_wrans_twfy as w

# Trimmed from answers2012-03-23a.xml (13 December 2026).
DAY = """<publicwhip scrapeversion="a" latest="yes">
<major-heading id="uk.org.publicwhip/wrans/2012-03-23a.97102.mh" nospeaker="true">
	ATTORNEY-GENERAL
</major-heading>
<minor-heading id="uk.org.publicwhip/wrans/2012-03-23a.97102.h" nospeaker="true">
	Serious Organised Crime and Police Act 2005
</minor-heading>
<ques id="uk.org.publicwhip/wrans/2012-03-23a.97102.q0" speakerid="uk.org.publicwhip/member/40069" speakername="Nigel Dodds" url="http://www.publications.parliament.uk/x.htm">
	<p pid="a.889W.2/1" qnum="97102">To ask the Attorney-General how many cases have been prosecuted.</p>
</ques>
<reply id="uk.org.publicwhip/wrans/2012-03-23a.97102.r0" speakerid="uk.org.publicwhip/member/40297" speakername="Edward Garnier">
	<p pid="a.889W.3/1">In the past five years the SFO has dealt with six cases &ndash; nine offenders.</p>
</reply>
</publicwhip>"""


class ParseTests(unittest.TestCase):
    def test_question_pairs_with_its_reply(self):
        qs = w.parse_day(DAY)
        self.assertEqual(len(qs), 1)
        q = qs[0]
        self.assertEqual(q["id"], "wrans/2012-03-23a.97102.q0")
        self.assertEqual(q["asker"], "uk.org.publicwhip/member/40069")
        self.assertEqual(q["heading"], "Attorney-General: Serious Organised Crime and Police Act 2005")
        self.assertIn("prosecuted", q["question"])
        self.assertIn("six cases – nine", q["answer"])

    def test_latest_version_per_day_in_range(self):
        index = ('<a href="answers2012-03-23a.xml">x</a><a href="answers2012-03-23b.xml">x</a>'
                 '<a href="answers2012-03-26a.xml">x</a><a href="answers2014-06-01a.xml">x</a>')
        self.assertEqual(w.latest_files(index, "2012-01-01", "2014-05-11"),
                         {"2012-03-23": "answers2012-03-23b.xml",
                          "2012-03-26": "answers2012-03-26a.xml"})

    def test_people_map_by_membership_and_person(self):
        payload = {"persons": [{"id": "uk.org.publicwhip/person/10857", "identifiers": [
                       {"scheme": "datadotparl_id", "identifier": "1388"}]}],
                   "memberships": [{"id": "uk.org.publicwhip/member/40069",
                                    "person_id": "uk.org.publicwhip/person/10857"}]}
        m = w.people_map(payload)
        self.assertEqual(m["uk.org.publicwhip/member/40069"], 1388)
        self.assertEqual(m["uk.org.publicwhip/person/10857"], 1388)

    def test_people_map_follows_redirects(self):
        payload = {"persons": [{"id": "uk.org.publicwhip/person/10679", "identifiers": [
                       {"scheme": "datadotparl_id", "identifier": "655"}]},
                       {"id": "uk.org.publicwhip/person/25730", "redirect": "uk.org.publicwhip/person/10679"}],
                   "memberships": []}
        self.assertEqual(w.people_map(payload)["uk.org.publicwhip/person/25730"], 655)

    def test_api_years_are_never_read(self):
        self.assertEqual(w.main(["2014-06-01", "2014-12-31"]), 0)



class LordsPairingTests(unittest.TestCase):
    def test_two_questions_in_one_column_get_their_own_replies(self):
        day = ('<ques id="uk.org.publicwhip/wrans/2012-03-20a.153.1" speakerid="uk.org.publicwhip/lord/100956">'
               '<p>To ask HMG about ships.</p></ques>'
               '<reply id="uk.org.publicwhip/wrans/2012-03-20a.153.2" speakerid="x"><p>Ships answer.</p></reply>'
               '<ques id="uk.org.publicwhip/wrans/2012-03-20a.153.4" speakerid="uk.org.publicwhip/lord/100956">'
               '<p>To ask HMG about planes.</p></ques>'
               '<reply id="uk.org.publicwhip/wrans/2012-03-20a.153.5" speakerid="x"><p>Planes answer.</p></reply>')
        qs = w.parse_day(day)
        self.assertEqual([q["answer"] for q in qs], ["Ships answer.", "Planes answer."])


class ApiEraTests(unittest.TestCase):
    """14 December 2026: from 2014 parlparse names the asker by person_id."""

    DAY = ('<minor-heading id="uk.org.publicwhip/wrans/2016-01-04.20795.h" nospeaker="true">'
           'Eurostar: Internet</minor-heading>'
           '<ques id="uk.org.publicwhip/wrans/2016-01-04.20795.q0" person_id="uk.org.publicwhip/person/11946" '
           'speakername="Mark Pritchard" url="http://www.parliament.uk/business/publications/'
           'written-questions-answers-statements/written-question/Commons/2016-01-04/20795/">'
           '<p qnum="20795">To ask the Secretary of State for Transport, about wi-fi.</p></ques>'
           '<reply id="uk.org.publicwhip/wrans/2016-01-04.20795.r0" person_id="uk.org.publicwhip/person/24915">'
           '<p>No.</p></reply>')

    def test_person_id_is_the_asker(self):
        q = w.parse_day(self.DAY)[0]
        self.assertEqual(q["asker"], "uk.org.publicwhip/person/11946")
        self.assertEqual(q["answer"], "No.")

    def test_question_key_matches_the_ledgers_pq_link(self):
        q = w.parse_day(self.DAY)[0]
        self.assertEqual(w.question_key(q), ("2016-01-04", "20795"))
        lords = {"url": ".../written-question/Lords/2016-01-04/HL4901/"}
        self.assertEqual(w.question_key(lords), ("2016-01-04", "HL4901"))
        self.assertIsNone(w.question_key({"url": ""}))


if __name__ == "__main__":
    unittest.main()
