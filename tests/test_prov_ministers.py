"""Provincial cabinets and the Speaker's calls by portfolio (22 December 2026)."""

import datetime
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


YUKON = """{|class="wikitable"
! colspan="3" | Commissioner
|-
| colspan="2" | The Honourable [[Adeline Webber]]
| 2023—
|-
!Portfolio
!colspan=2 bgcolor="#CCCCCC"|Minister
|-
| [[Premier of Yukon]]<br />&nbsp;&nbsp;& Minister of the Executive Council Office<br />&nbsp;&nbsp;& Minister of Finance<br />
| [[Currie Dixon]]
| 2025—
|-
| Minister of Health and Social Services
|[[Brad Cathers]]
| 2025—
|}"""

NOVA_SCOTIA = """{| class="wikitable"
|-
! colspan=1 | Portfolio
! colspan=2 | Minister
|-
| [[Premier of Nova Scotia]]
* President of the Executive Council
* Minister of Intergovernmental Affairs
| [[Tim Houston]]
| (2021–)
|-
| Minister of Health and Wellness
* Minister responsible for Healthcare Redevelopment
| [[Michelle Thompson (politician)|Michelle Thompson]]
| (2021–)
|}"""

NEWFOUNDLAND = """{| class="wikitable"
!Portfolio
!Minister
|-
|Minister of Housing (2025–2026)<br>Minister of Health and Community Services (2026–present)
|[[Joedy Wall]]
|-
|Minister of Health and Community Services (2025–2026)<br>Minister of Women and Gender Equality (2026–present)
|[[Lela Evans]]
|-
|[[Deputy Premier of Newfoundland and Labrador|Deputy Premier]] (2025–present)
| Vacant
|}"""


class WikipediaCouncils(unittest.TestCase):
    def test_yukon(self):
        cab = pm.parse_portfolio_table(YUKON)
        self.assertEqual(["Premier", "Minister of the Executive Council Office", "Minister of Finance"], cab["Currie Dixon"])
        self.assertEqual(["Minister of Health and Social Services"], cab["Brad Cathers"])

    def test_nova_scotia(self):
        cab = pm.parse_portfolio_table(NOVA_SCOTIA)
        self.assertEqual("Premier", cab["Tim Houston"][0])
        self.assertIn("Minister of Health and Wellness", cab["Michelle Thompson"])

    def test_a_post_held_no_longer_is_left_out(self):
        cab = pm.parse_portfolio_table(NEWFOUNDLAND)
        self.assertEqual(["Minister of Health and Community Services"], cab["Joedy Wall"])
        self.assertEqual("Joedy Wall", pm.called(cab, "Minister of Health and Community Services"))
        self.assertNotIn("Vacant", cab)


NORTHERN_TERRITORY = """==First (interim) arrangement==
{| class="wikitable"
|-
! Minister
! Office
|-
|| Hon [[Lia Finocchiaro]], MLA
|
* Chief Minister
* Minister for Health
|}
==First (full) arrangement==
{| class="wikitable"
|-
! Minister
! Office
|-
|| Hon [[Lia Finocchiaro]], MLA
|
* Chief Minister
* Minister for Police
|-
|| Hon [[Steve Edgington]], MLA
|
* Minister for Health
* Minister for Essential Services
|}"""


class NorthernTerritory(unittest.TestCase):
    def test_the_later_arrangement_holds(self):
        cab = pm.parse_portfolio_table(NORTHERN_TERRITORY)
        self.assertEqual(["Chief Minister", "Minister for Police"], cab["Lia Finocchiaro"])
        self.assertEqual("Steve Edgington", pm.called(cab, "Minister for Health"))
        self.assertEqual("Lia Finocchiaro", pm.called(cab, "Chief Minister"))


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


class Recognised(unittest.TestCase):
    def test_nova_scotias_i_recognize(self):
        cab = pm.parse_portfolio_table(NOVA_SCOTIA)
        q = words("Thank you. I recognize the honourable Minister of Health and Wellness. >> Thank you, Speaker. We "
                  "have hired more doctors this year than in any year before and we will keep at it for every family. "
                  ">> I recognize the honourable member for Dartmouth South.")
        got = yt.turns_portfolio(q, cab, "Michelle Thompson")
        self.assertEqual(1, len(got))
        said = [w for t, w in q if got[0][0] <= t < got[0][1]]
        self.assertEqual(("Thank", "family."), (said[0], said[-1]))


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
        self.assertEqual({}, pm.cabinet("ca-mx", get=lambda url: b""))

    def test_a_shuffle_is_remembered(self):
        with tempfile.TemporaryDirectory() as tmp:
            page = (ALBERTA + ALBERTA.replace("Smith", "Smyth").replace("Nixon", "Nixen")).encode()
            pm.cabinet("ca-ab", get=lambda url: page, folder=tmp, now=lambda: 1000.0)
            self.assertTrue(pm.holds("ca-ab", datetime.date(2026, 12, 1), today=datetime.date(2026, 12, 22), folder=tmp))
            moved = page.replace(b"Jason Nixon", b"Jason Nixxon")
            pm.cabinet("ca-ab", get=lambda url: moved, folder=tmp, now=lambda: 1798000000.0)   # 23 December 2026
            self.assertFalse(pm.holds("ca-ab", datetime.date(2026, 12, 1), today=datetime.date(2026, 12, 24),
                                      folder=tmp))
            self.assertTrue(pm.holds("ca-ab", datetime.date(2026, 12, 23), today=datetime.date(2026, 12, 24),
                                     folder=tmp))

    def test_a_sitting_months_back_isnt_read_by_todays_cabinet(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertFalse(pm.holds("ca-nb", datetime.date(2026, 5, 28), today=datetime.date(2026, 12, 22),
                                      folder=tmp))
            self.assertTrue(pm.holds("ca-nb", datetime.date(2026, 12, 4), today=datetime.date(2026, 12, 22),
                                     folder=tmp))


QUEBEC = """== Composition actuelle ==
{| class="wikitable sortable"
! scope=col | Nom
! scope=col | Fonction
|-
| [[Paul St-Pierre Plamondon|Paul Saint-Pierre Plamondon]]
|[[Premier ministre du Québec|Premier ministre]]
Ministre responsable de la lutte contre l'itinérance
|-
|[[Nicolas Marceau]]
|[[Ministère des Finances (Québec)|Ministre des Finances]]
Ministre responsable des Infrastructures
|-
|[[Jean Pellerin]]
|[[Ministère de l'Environnement|Ministre de l'Environnement, de la Lutte contre les changements climatiques, de la Faune et des Parcs]]
|-
|[[Alain Therrien]]
|[[Président du Conseil du Trésor]]
Leader parlementaire adjoint du gouvernement
|}"""

QC_QUESTION_PERIOD = (
    "En question principale, le député de Drummondville. Monsieur le Président, le ministre des Finances a refait "
    "surface. Réponse, monsieur le ministre des Finances. Monsieur le Président, notre cadre financier est solide "
    "et prudent et nous allons de l'avant. En première complémentaire. Monsieur le Président, ça sent "
    "l'augmentation pour les Québécois. Monsieur le ministre. Président, notre cadre est prudent et nous "
    "aidons nos entreprises. En question principale, le député de Charlevoix. Monsieur le Président, le ministre "
    "de l'Environnement se trouvait populaire. En réponse, monsieur le ministre de l'Environnement. Merci, "
    "Monsieur le Président, nous avons agi rapidement sur ce dossier. Monsieur le premier ministre. Monsieur le "
    "Président, je remercie le député pour sa question.")


class Quebec(unittest.TestCase):
    """22 December 2026: Quebec's President calls a minister by title in French."""

    def test_the_cabinet(self):
        cab = pm.parse_portfolio_table(QUEBEC)
        self.assertEqual(["Ministre des Finances", "Ministre responsable des Infrastructures"], cab["Nicolas Marceau"])
        self.assertEqual("Nicolas Marceau", pm.called(cab, "ministre des Finances"))
        self.assertEqual("Jean Pellerin", pm.called(cab, "ministre de l'Environnement"))
        self.assertEqual("Paul Saint-Pierre Plamondon", pm.called(cab, "premier ministre"))
        self.assertEqual("Paul Saint-Pierre Plamondon", pm.whose(cab, "Paul St-Pierre Plamondon"))

    def test_turns(self):
        cab = pm.parse_portfolio_table(QUEBEC)
        w = words(QC_QUESTION_PERIOD)
        marceau = yt.turns_qc_minister(w, cab, "Nicolas Marceau")
        self.assertEqual(2, len(marceau))      # the call by title, and the bare "Monsieur le ministre." after
        self.assertTrue(all(w[k][1] != "Charlevoix." or not (a <= w[k][0] < b)
                            for a, b in marceau for k in range(len(w))))   # neither runs into the next question
        self.assertEqual(1, len(yt.turns_qc_minister(w, cab, "Jean Pellerin")))
        self.assertEqual(1, len(yt.turns_qc_minister(w, cab, "Paul Saint-Pierre Plamondon")))
        self.assertEqual([], yt.turns_qc_minister(w, cab, "Alain Therrien"))


NEW_BRUNSWICK = """{| class="wikitable"
|-
! Minister
! Portfolio
! Since
|-
| rowspan=3 | [[Susan Holt]]
| Premier
| rowspan=3 |November 2, 2024
|-
| President of the Executive Council
|-
| Minister responsible for Official Languages
|-
| rowspan=3 | [[Rob McKee]]
| Minister of Justice
| rowspan=3 | November 2, 2024
|-
| Attorney General
|-
| Minister responsible for Addictions and Mental Health Services
|-
| [[Claire Johnson]]
| Minister of Education and Early Childhood Development
| November 2, 2024
|}"""

NB_SITTING = (
    "Can the minister point to concrete evidence that the policy does not work? I recognize the minister of "
    "education. Thank you, Madam Speaker. We are implementing responsible use of technology. I recognize the "
    "member for Riverview. Thank you, Madam Speaker. The minister has no plan. I recognize the Honourable the "
    "Premier. Thank you very much, Madam Speaker. We have a plan. I recognize the Minister of Justice. Would we "
    "have permission to revert to introduction of guests? Agreed. I recognize the, I recognize the, pardon, the "
    "Minister Responsable for the Housing Corporation. Thank you, Madam Speaker. Welcome to our guests today.")


class NewBrunswick(unittest.TestCase):
    """22 December 2026: New Brunswick's Speaker, heard on the Mini: "I recognize the Minister of Justice." """

    def test_rowspans(self):
        cab = pm.parse_portfolio_table(NEW_BRUNSWICK)
        self.assertEqual(["Premier", "President of the Executive Council", "Minister responsible for Official Languages"],
                         cab["Susan Holt"])
        self.assertIn("Attorney General", cab["Rob McKee"])
        self.assertEqual(["Minister of Education and Early Childhood Development"], cab["Claire Johnson"])

    def test_a_first_name_shortened(self):
        cab = pm.parse_portfolio_table(NEW_BRUNSWICK)
        self.assertEqual("Rob McKee", pm.whose(cab, "Robert McKee"))
        self.assertIsNone(pm.whose({"Keith Chiasson": [], "Chuck Chiasson": []}, "Charles Chiasson"))

    def test_turns(self):
        cab = pm.parse_portfolio_table(NEW_BRUNSWICK)
        w = words(NB_SITTING)
        johnson = yt.turns_heard_minister(w, cab, "Claire Johnson")
        self.assertEqual(1, len(johnson))
        self.assertLess(johnson[0][1], next(t for t, x in w if x == "Riverview."))    # ends at the next call
        self.assertEqual(1, len(yt.turns_heard_minister(w, cab, "Susan Holt")))
        mckee = yt.turns_heard_minister(w, cab, "Rob McKee")
        self.assertEqual(1, len(mckee))      # to the garbled call after it, not through the guests' welcome
        self.assertLess(mckee[0][1], next(t for t, x in w if x == "Welcome"))


SASKATCHEWAN = """{| class="wikitable"
! Portfolio !! Minister
|-
| Minister of Justice and Attorney General<br /
>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&Minister of Corrections, Policing and Public Safety
| [[Tim McLeod]]
|}"""


class Saskatchewan(unittest.TestCase):
    def test_a_break_split_over_two_lines(self):
        self.assertEqual(["Minister of Justice", "Attorney General", "Minister of Corrections, Policing and Public Safety"],
                         pm.parse_portfolio_table(SASKATCHEWAN)["Tim McLeod"])


SK_SITTING = (
    "I recognize the Minister of Social Services. Thank you, Mr. Speaker. We fund every child. I recognize "
    "members from Regina Rosemont. If it was so, why is child poverty rising? I recognize the Minister of Social "
    "Services. Mr. Speaker, the proposal is to recognize we are a strong, growing province, Mr. Speaker, and to "
    "fund every family that asks. Thank you. Recognize member from Cumberland. Thank you, Mr. Speaker.")


class SaskatchewanTurns(unittest.TestCase):
    def test_calls(self):
        cab = {"Terry Jenson": ["Minister of Social Services"]}
        w = words(SK_SITTING)
        got = yt.turns_heard_minister(w, cab, "Terry Jenson")
        self.assertEqual(2, len(got))
        self.assertLessEqual(got[0][1], next(t for t, x in w if x == "members"))   # "members from": a call
        self.assertGreater(got[1][1], next(t for t, x in w if x == "growing"))       # "to recognize we are": not one
        self.assertLessEqual(got[1][1], next(t for t, x in w if x == "Cumberland."))


NT_WIKI = """{| class="wikitable"
|+ Cabinet of the 20th Northwest Territories Legislative Assembly
|-
! Portfolio
! Minister
|-
|
*'''[[Premier of the Northwest Territories|Premier]]'''
*'''Government House Leader'''
*Minister of Justice
|[[R.J. Simpson]]
|-
|
*'''Deputy Premier'''
*Minister of Finance
*Minister of Infrastructure
| [[Caroline Wawzonek]]
|-
|
*Minister Responsible for Housing NWT
*Minister Responsible for the Status of Women
|[[Lucy Kuptana]]
|-
|
*Minister of Health and Social Services
|[[Denny Rodgers]]
|}"""

# Day 109 of the 20th Assembly's first session, as YouTube's captions have it (22 December 2026)
NT_SITTING = ("Thank you, member from Tu Nedhe. Minister response for housing NWT. >> Thank you, Mr. Speaker. "
              "We are working with the member on the encampment sites and our partners. Thank you, Mr. Speaker. "
              ">> Minister responsible for housing NWT. Oral questions. Member from Frame Lake. >> Thank you, Mr. "
              "Speaker. I will have questions for the Minister of Health at the appropriate time. Thank you. "
              ">> Minister of Health and Social Services. >> Thank you, Mr. Speaker. Always open to that, and our "
              "staff would take advantage of that. Thank you, Mr. Speaker. >> Thank you. Minister of Health and "
              "Social Services, member from Mackenzie Delta. >> Uh thank you, Mr. Speaker. My question is for the "
              "premier. Thank you. Member from Deh Cho, Mr. Premier. >> Thank you, Mr. Speaker. I'll leave it at "
              "that, the negotiations are ongoing. Thanks. >> Mr. Premier. Oral questions.")


class NorthwestTerritories(unittest.TestCase):
    def test_cabinet_from_the_assembly_article(self):
        cab = pm.parse_portfolio_table(NT_WIKI)
        self.assertEqual(["Premier", "Government House Leader", "Minister of Justice"], cab["R.J. Simpson"])
        self.assertIn("Minister Responsible for Housing NWT", cab["Lucy Kuptana"])
        self.assertIn("ca-nt", pm.SOURCES)

    def test_calls_by_title_garbled_and_by_premier(self):
        cab = pm.parse_portfolio_table(NT_WIKI)
        w = words(NT_SITTING)
        at = lambda word: next(t for t, x in w if x == word)
        housing = yt.turns_nt_minister(w, cab, "Lucy Kuptana")
        self.assertEqual(1, len(housing))                    # the title before "Oral questions." thanks her
        self.assertLess(housing[0][0], at("encampment"))
        self.assertLessEqual(housing[0][1], at("Frame"))
        health = yt.turns_nt_minister(w, cab, "Denny Rodgers")
        self.assertEqual(1, len(health))                     # "for the Minister of Health at the appropriate time"
        self.assertLess(health[0][0], at("Always"))          # and the title before "member from": no calls
        self.assertLessEqual(health[0][1], at("Mackenzie"))
        premier = yt.turns_nt_minister(w, cab, "R.J. Simpson")
        self.assertEqual(1, len(premier))
        self.assertLess(premier[0][0], at("negotiations"))

    def test_a_renamed_portfolio_by_its_words(self):
        cab = {"Caroline Wawzonek": ["Minister of Infrastructure"],
               "Lucy Kuptana": ["Minister Responsible for Housing NWT"]}
        self.assertEqual("Caroline Wawzonek",
                         yt._nt_whom(cab, "minister respons strategic infrastructure energy and supply chain"))
        self.assertEqual("Lucy Kuptana", yt._nt_whom(cab, "minister response for housing nwt"))
        self.assertIsNone(yt._nt_whom(cab, "minister of finance"))


if __name__ == "__main__":
    unittest.main()

