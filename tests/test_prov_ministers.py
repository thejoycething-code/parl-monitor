"""Provincial cabinets and the Speaker's calls by portfolio (22 December 2026)."""

import json
import os
import tempfile
import unittest

from src import es_youtube as yt
from src import prov_ministers as pm

ALBERTA = """
<h3> <span class="bio-role">Premier </span> Danielle Smith </h3>
<p>Danielle Smith was sworn in as Premier of Alberta and Minister of Intergovernmental and International Relations on
October 11, 2022.</p>
<h3> <span class="bio-role">Minister </span> Jason Nixon </h3>
<p>Jason Nixon was sworn in as President of Treasury Board and Minister of Finance on May 16, 2025.</p>
<h3> <span class="bio-role">Minister </span> Mickey Amery </h3>
<p>Mickey Amery was sworn in as Minister of Justice and Deputy House Leader on June 9, 2023.</p>
<h3> <span class="bio-role">Minister </span> Adriana LaGrange </h3>
<p>Adriana LaGrange was sworn in as Minister of Hospital and Surgical Health Services on May 16, 2025.</p>
<h3> <span class="bio-role">Minister </span> Justin Wright </h3>
<p>Justin Wright was sworn in as Minister of Primary and Preventative Health Services on May 16, 2025.</p>
<h3> <span class="bio-role">Minister </span> Rick Wilson </h3>
<p>Rick Wilson was sworn in as Minister of Mental Health and Addiction on May 16, 2025.</p>
"""

MANITOBA = """
<td class="minister-text"><p> Hon. Wab Kinew was sworn in as Premier and Minister of Intergovernmental Affairs and
International Relations and Minister responsible for Indigenous Reconciliation on October 18, 2023.</p>
<div class="learn-more-button"><a href="../minister/premier/"><div> Learn More</div></a></div></td>
<td><img alt=" Uzoma Asagwara" /></td><td class="minister-text"><p> Hon. Uzoma Asagwara was sworn in as Deputy
Premier, Minister of Health, Seniors and Long-Term Care on October 18, 2023.</p>
<div class="learn-more-button"><a href="x"><div> Learn More</div></a></div></td>
<td class="minister-text"><p> Hon. Matt Wiebe was sworn in as Minister of Justice and Attorney General, Keeper of the
Great Seal of the Province of Manitoba on October 18, 2023.</p></td>
"""

ONTARIO = """{{Short description|Government of Ontario}}
==Current composition==
{| class="wikitable sortable sticky-header defaultcenter col1left col2left"
|-
! Minister!! Portfolio!! Assumed<br>office!! Entered<br>ministry
|-
| rowspan=2 |{{sortname|Doug|Ford}} || {{Sort|00|[[Premier of Ontario|Premier]] & President of the Council}}|| rowspan=2 | 2018 || rowspan=2 | 2018
|-
|[[Ministry of Intergovernmental Affairs (Ontario)|Minister of Intergovernmental Affairs]]
|-
| rowspan=2| {{sortname|Sylvia|Jones}} || {{Sort|01|[[Deputy Premier of Ontario|Deputy Premier]]}} || rowspan=2|2022 || rowspan=2|2018
|-
| [[Ministry of Health (Ontario)|Minister of Health]]
|-
|{{sortname|Nolan|Quinn}} || Minister of Colleges, Universities, Research Excellence and Security || 2025 || 2024
|-
|{{sortname|Rob|Flack}} || Minister of Municipal Affairs and Housing || 2025 || 2024
|-
|{{sortname|Graydon|Smith}} || Associate Minister of Municipal Affairs and Housing || 2025 || 2025
|}
==History==
"""


def words(text, at=0.0):
    return [(at + k, w) for k, w in enumerate(text.split())]


class Parsing(unittest.TestCase):
    def test_alberta(self):
        cab = pm.parse_sworn(ALBERTA)
        self.assertEqual(["Premier", "Minister of Intergovernmental and International Relations"], cab["Danielle Smith"])
        self.assertEqual(["President of Treasury Board", "Minister of Finance"], cab["Jason Nixon"])
        self.assertEqual(["Minister of Justice", "Deputy House Leader"], cab["Mickey Amery"])

    def test_manitoba(self):
        cab = pm.parse_sworn(MANITOBA)
        self.assertEqual({"Wab Kinew", "Uzoma Asagwara", "Matt Wiebe"}, set(cab))
        self.assertEqual(["Deputy Premier", "Minister of Health, Seniors and Long-Term Care"], cab["Uzoma Asagwara"])

    def test_ontario(self):
        cab = pm.parse("ca-on", json.dumps({"parse": {"wikitext": {"*": ONTARIO}}}))
        self.assertEqual(["Premier", "President of the Council", "Minister of Intergovernmental Affairs"], cab["Doug Ford"])
        self.assertEqual(["Deputy Premier", "Minister of Health"], cab["Sylvia Jones"])
        self.assertEqual(5, len(cab))


class Calls(unittest.TestCase):
    ON = pm.parse("ca-on", json.dumps({"parse": {"wikitext": {"*": ONTARIO}}}))
    AB = pm.parse_sworn(ALBERTA)
    MB = pm.parse_sworn(MANITOBA)

    def test_the_speakers_short_forms(self):
        self.assertEqual("Sylvia Jones", pm.called(self.ON, "Minister of Health"))
        self.assertEqual("Nolan Quinn", pm.called(self.ON, "Minister of Colleges and Universities"))
        self.assertEqual("Doug Ford", pm.called(self.ON, "Premier"))
        self.assertEqual("Uzoma Asagwara", pm.called(self.MB, "Minister of Health"))
        self.assertEqual("Wab Kinew", pm.called(self.MB, "First Minister"))
        self.assertEqual("Adriana LaGrange", pm.called(self.AB, "Minister for Hospitals and Surgical Services"))
        self.assertEqual("Rick Wilson", pm.called(self.AB, "Minister for Mental Health and Addictions"))

    def test_an_associate_minister_is_not_the_minister(self):
        self.assertEqual("Rob Flack", pm.called(self.ON, "Minister of Municipal Affairs and Housing"))
        self.assertEqual("Graydon Smith", pm.called(self.ON, "Associate Minister of Municipal Affairs and Housing"))

    def test_two_titles_and_a_name(self):
        self.assertEqual("Jason Nixon", pm.called(self.AB, "Minister of Finance and the President of Treasury Board"))
        self.assertEqual("Adriana LaGrange", pm.called(self.AB, "Minister LaGrange"))

    def test_a_call_several_titles_fit_is_nobodys(self):
        self.assertIsNone(pm.called(self.AB, "Minister of Health"))      # three Alberta health ministers
        self.assertIsNone(pm.called(self.AB, "Minister"))

    def test_whose(self):
        self.assertEqual("Sylvia Jones", pm.whose(self.ON, "Sylvia Jones"))
        self.assertEqual("Sylvia Jones", pm.whose(self.ON, "Jones"))
        self.assertIsNone(pm.whose(self.ON, "Trevor Jones Smith"))


class Turns(unittest.TestCase):
    ON = Calls.ON
    # Ontario's Question Period, 10 December 2026 (YouTube captions, shortened)
    QP = words("save these lives? [applause] >> Minister of Health. The work that we've been able to do under the fast "
               "program has ensured that cancer patients oncology treatments are available faster in the province. "
               "Thank you, Speaker. >> Back to the Leader of the Opposition. >> If the fast program was the total "
               "answer then they wouldn't have to be in court. >> Minister [applause] of Health. >> Thank you so much "
               "Speaker. Through the fast program we have done a great deal and we will keep doing it for patients "
               "across the province. >> Hear, hear. Back to the Minister of Colleges and Universities. >> Speaker, "
               "the member for University Rosedale.")

    def test_the_ministers_answers(self):
        got = yt.turns_portfolio(self.QP, self.ON, "Sylvia Jones")
        self.assertEqual(2, len(got))
        first = [w for t, w in self.QP if got[0][0] <= t < got[0][1]]
        self.assertEqual("The", first[0])
        self.assertEqual("Speaker.", first[-1])
        second = [w for t, w in self.QP if got[1][0] <= t < got[1][1]]
        self.assertEqual("Thank", second[0])
        self.assertEqual("province.", second[-1])

    def test_nobody_elses(self):
        self.assertEqual([], yt.turns_portfolio(self.QP, self.ON, "Rob Flack"))

    def test_manitobas_call_without_a_change_of_voice(self):
        mb = Calls.MB
        q = words("Tabling of reports. The honourable Minister of Justice. >> I'm pleased to table the annual report "
                  "of the department for the year, a long and useful report for every member. >> The honourable "
                  "Minister of Health.")
        got = yt.turns_portfolio(q, mb, "Matt Wiebe")
        self.assertEqual(1, len(got))
        self.assertEqual("I'm", [w for t, w in q if t >= got[0][0]][0])


class Speeches(unittest.TestCase):
    def test_a_minister_asked_for_by_name_in_question_period(self):
        import datetime
        got = yt.speeches("ca-on", datetime.date(2026, 12, 10), "Sylvia Jones", riding="Dufferin—Caledon",
                          ridings=("Dufferin—Caledon", "University—Rosedale"),
                          list_fn=lambda _c: [("q", "2026-12-10 Question Period")],
                          captions_fn=lambda *a: Turns.QP, facts_fn=lambda *a: (None, 600.0),
                          cabinet_fn=lambda cc: Turns.ON)
        self.assertEqual(2, len(got))

    def test_no_cabinet_fetched_when_the_listing_is_a_tests(self):
        import datetime
        got = yt.speeches("ca-on", datetime.date(2026, 12, 10), "Sylvia Jones", riding="Dufferin—Caledon",
                          ridings=("Dufferin—Caledon",), list_fn=lambda _c: [("q", "2026-12-10 Question Period")],
                          captions_fn=lambda *a: Turns.QP, facts_fn=lambda *a: (None, 600.0))
        self.assertEqual([], got)


class Cache(unittest.TestCase):
    def test_a_page_that_doesnt_parse_keeps_the_last_cabinet(self):
        with tempfile.TemporaryDirectory() as tmp:
            page = (ALBERTA + ALBERTA.replace("Smith", "Smyth").replace("Nixon", "Nixen")).encode()
            got = pm.cabinet("ca-ab", get=lambda url: page, folder=tmp, now=lambda: 1000.0)
            self.assertIn("Jason Nixon", got)
            again = pm.cabinet("ca-ab", get=lambda url: b"<html>maintenance</html>", folder=tmp,
                               now=lambda: 1000.0 + pm.KEEP + 1)
            self.assertEqual(got, again)
            self.assertTrue(os.path.exists(os.path.join(tmp, "prov-ministers-ca-ab.json")))

    def test_no_source_no_cabinet(self):
        self.assertEqual({}, pm.cabinet("ca-qc", get=lambda url: b""))


if __name__ == "__main__":
    unittest.main()
