"""Belgium: the Chamber's written questions (tools/be_chamber.py, questions)
and the minister's answer (src/pq_answers_be.py).

Inline samples abridged from www.lachambre.be pages read live on 19 October
2026: a search result row (question 0743 to the asylum minister, answer
published in B055; question 0196, sent to the department, due 6 November),
and the question pages of 0166 (answered directly, published in B054, in
French and in Dutch) and 0196 (unanswered). No network.
"""

import json
import os
import sys
import unittest
import unittest.mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, pq_answers_be as be  # noqa: E402
import be_chamber  # noqa: E402

LIST_FR = """<table width="100%">
<tr valign="top">
<td class="td1" width="40"> 1.
<A HREF="/kvvcr/showpage.cfm?section=qrva&language=fr&cfm=qrvaXml.cfm?legislat=56&dossierID=56-B055-1452-0743-2025202611025.xml" target="_new">0743</A>
</td><td class="td1"><table>
<tr><td class="txt" width="170"><i>Auteur</i></td><td class="txt">Francesca
      Van Belleghem,
      VB (07887)</td></tr>
<tr><td class="txt"><i>D&eacute;partement</i></td><td class="txt">Ministre de l'Asile, de la Migration et de l'Intégration sociale, chargée de la Politique des Grandes Villes</td></tr>
<tr><td class="txt"><i>Titre</i></td><td class="txt">Les astreintes payées à des demandeurs d'asile. - Communication.</td></tr>
<tr>
<td class="txt"><i>Date de d&eacute;p&ocirc;t </i></td>
<td class="txt">02/06/2026&nbsp;&nbsp;&nbsp;
<i>
R&eacute;ponse publi&eacute;e :&nbsp;
	B055
</i>
</td></tr>
</table></td></tr>
<tr valign="top">
<td class="td0" width="40"> 2.
<A HREF="/kvvcr/showpage.cfm?section=qrva&language=fr&cfm=qrvaXml.cfm?legislat=56&dossierID=56-Bxxx-1454-0196-2025202613065.xml" target="_new">0196</A>
</td><td class="td0"><table>
<tr><td class="txt" width="170"><i>Auteur</i></td><td class="txt">Anthony
      Dufrane,
      MR (06327)</td></tr>
<tr><td class="txt"><i>D&eacute;partement</i></td><td class="txt">Ministre des Classes moyennes, des Indépendants et des PME</td></tr>
<tr><td class="txt"><i>Titre</i></td><td class="txt">Bilan des couveuses d'entreprises.</td></tr>
<tr><td class="txt"><i>Date de d&eacute;p&ocirc;t </i></td>
<td class="txt">06/10/2026&nbsp;&nbsp;<i>Question pas encore publiée</i></td></tr>
<tr><td  class="txt"><i>Date de délai </i></td><td  class="txt">06/11/2026&nbsp;&nbsp;<i>Transmis au d&eacute;partement</i></td></tr>
</table></td></tr>
</table>""".encode("utf-8")

PAGE_ANSWERED_FR = """<h1>Question et réponse écrite n° : 0166 - Législature : 56</h1>
<table width="100%" border="0" cellpadding="0" cellspacing="0" class="txt">
<tr><td width="150" align="left" valign="top" >Auteur</td><td> Kurt
      Moons,
      VB (07963)</td></tr>
<tr><td valign="top" ><i>Département</i></td><td> Ministre des Classes moyennes, des Indépendants et des PME</td></tr>
<tr><td valign="top" ><i>Titre</i></td><td> Répartition des revenus chez les travailleurs indépendants.</td></tr>
<tr><td><i>Date de dépôt</i></td><td>29/05/2026</td></tr>
<tr><td><i>Langue</i></td><td> N</td></tr>
<tr><td><i>Statut question</i></td><td>Réponses reçues </td></tr>
<tr><td><i>Date de délai</i></td><td>03/07/2026 </td></tr>
<tr><td valign="top" ><i>Question</i></td><td>
<p> Le 19 mai 2026, l'INASTI a publié ses statistiques annuelles.</p>
</td></tr>
<tr><td valign="top" ><i>Statut</i></td><td> 4 réponse directe (dépôt greffe) - Nouvelle réponse</td></tr>
<tr>
<td><i>Publication réponse</i></td>
<td><a href="/QRVA/pdf/56/56K0054.pdf" target="_blank">B054</a></td>
</tr>
<tr><td><i>Date publication</i></td><td>
      26/06/2026,
      20252026</td></tr>
<tr><td valign="top"><i>Réponse</i></td>
<td>
<p> La réponse à cette question a été transmise directement à l'honorable membre.</p>
<font face="Verdana" size="+0" ></font>
</td></tr>
</table>""".encode("cp1252")

PAGE_ANSWERED_NL = PAGE_ANSWERED_FR.decode("cp1252").replace(
    "Département</i></td><td> Ministre des Classes moyennes, des Indépendants et des PME",
    "Departement</i></td><td> Minister van Middenstand, Zelfstandigen en Kmo's").replace(
    "<i>Langue</i>", "<i>Taal</i>").replace("<i>Question</i>", "<i>Vraag</i>").replace(
    "Le 19 mai 2026, l'INASTI a publié ses statistiques annuelles.",
    "Op 19 mei 2026 publiceerde het RSVZ zijn jaarstatistieken.").replace(
    "<i>Date publication</i>", "<i>Publicatiedatum</i>").replace(
    "<i>Réponse</i>", "<i>Antwoord</i>").replace(
    "La réponse à cette question a été transmise directement à l'honorable membre.",
    "Het antwoord op deze vraag werd rechtstreeks naar het geachte Kamerlid gestuurd.").encode("utf-8")

PAGE_UNANSWERED = """<table class="txt">
<tr><td width="150" align="left" valign="top" >Auteur</td><td> Anthony
      Dufrane,
      MR (06327)</td></tr>
<tr><td valign="top" ><i>Département</i></td><td> Ministre des Classes moyennes, des Indépendants et des PME</td></tr>
<tr><td valign="top" ><i>Titre</i></td><td> Bilan des couveuses d'entreprises.</td></tr>
<tr><td><i>Date de dépôt</i></td><td>06/10/2026</td></tr>
<tr><td><i>Langue</i></td><td> F</td></tr>
<tr><td><i>Statut question</i></td><td>Transmis au département </td></tr>
<tr><td><i>Date de délai</i></td><td>06/11/2026 </td></tr>
<tr><td valign="top" ><i>Question</i></td><td><p> Le dispositif des couveuses d'entreprises vise à tester un concept.</p>
<p>1. Combien de porteurs de projets se sont lancés?</p></td></tr>
</table>""".encode("cp1252")

URL = ("https://www.lachambre.be/kvvcr/showpage.cfm?section=qrva&language=fr&cfm=qrvaXml.cfm?"
       "legislat=56&dossierID=56-b054-1454-0166-2025202610979.xml")


class ListTests(unittest.TestCase):
    def test_parse_question_list(self):
        got = be_chamber.parse_question_list(LIST_FR)
        self.assertEqual(sorted(got), ["56-1452-0743", "56-1454-0196"])
        a = got["56-1452-0743"]
        self.assertEqual((a["asker"], a["party"], a["member_key"]), ("Francesca Van Belleghem", "VB", "07887"))
        self.assertEqual(a["date"], "2026-06-02")
        self.assertEqual(a["dossier_id"], "56-B055-1452-0743-2025202611025")
        self.assertTrue(a["title"].startswith("Les astreintes"))
        self.assertTrue(any(be_chamber.ANSWERED.search(s) for s in a["status"]))
        b = got["56-1454-0196"]
        self.assertEqual((b["date"], b["due"]), ("2026-10-06", "2026-11-06"))
        self.assertFalse(any(be_chamber.ANSWERED.search(s) for s in b["status"]))

    def test_question_key_drops_bulletin_and_serial(self):
        self.assertEqual(be_chamber.question_key("56-Bxxx-1454-0196-2025202613065"), "56-1454-0196")
        self.assertEqual(be_chamber.question_key("56-b054-1454-0196-2025202613065"), "56-1454-0196")

    def test_search_url(self):
        u = be_chamber.search_url("nl", "2026-09-28")
        self.assertIn("language=nl", u)
        self.assertIn("DEPOTDAT%3E%3D20260928", u)
        self.assertNotIn("DEPOTDAT%3C", u)
        u = be_chamber.search_url("fr", "2026-03-01", until="2026-04-14")
        self.assertIn("DEPOTDAT%3C%3D20260414", u)

    def test_windows_newest_first_under_the_cap(self):
        """22 October 2026: since 1 March the search stopped at 2,000 (13 May)."""
        self.assertEqual(be_chamber.windows("2026-10-01", "2026-10-22"), [("2026-10-01", None)])
        w = be_chamber.windows("2026-03-01", "2026-10-22")
        self.assertEqual(w[0], ("2026-09-08", None))
        self.assertEqual(w[1], ("2026-07-25", "2026-09-07"))
        self.assertEqual(w[-1][0], "2026-03-01")
        self.assertEqual(len(w), 6)


class PageTests(unittest.TestCase):
    def test_answered_direct(self):
        a = be.answer_from(be.parse_page(PAGE_ANSWERED_FR), "56-1454-0166", URL, "fr")
        self.assertEqual(a.status, "answered")
        self.assertEqual(a.answered, "2026-06-26")
        self.assertEqual((a.asker, a.asker_id), ("Kurt Moons", "07963"))
        self.assertEqual(a.ministry, "Ministre des Classes moyennes, des Indépendants et des PME")
        self.assertTrue(a.answer_text.startswith("La réponse à cette question"))
        self.assertEqual(a.refs, ["56-1454-0166", "56-b054-1454-0166-2025202610979", "B054"])
        self.assertIsNone(a.due)

    def test_unanswered_has_due(self):
        a = be.answer_from(be.parse_page(PAGE_UNANSWERED), "56-1454-0196", URL, "fr")
        self.assertEqual(a.status, "unanswered")
        self.assertEqual(a.due, "2026-11-06")
        self.assertEqual(a.question_text.split("\n")[1], "1. Combien de porteurs de projets se sont lancés?")

    def test_no_table_is_unreadable(self):
        a = be.answer_from(be.parse_page(b"<html>Site under maintenance!</html>"), "56-1-1", URL, "fr")
        self.assertEqual(a.status, "unreadable")


class FakeClient:
    def __init__(self, pages):
        self.pages, self.asked = pages, []

    def get_bytes(self, url, feed, slug, archive=True, headers=None):
        self.asked.append(url)
        return self.pages["nl" if "language=nl" in url else "fr"]


class FetchTests(unittest.TestCase):
    def test_reads_the_members_own_language(self):
        client = FakeClient({"fr": PAGE_ANSWERED_FR, "nl": PAGE_ANSWERED_NL})
        a = be.BelgiumReader(client).fetch({"key": "56-1454-0166", "url": URL})
        self.assertEqual(len(client.asked), 2)                 # Langue N: the Dutch page too
        self.assertEqual(a.language, "nl")
        self.assertTrue(a.url.startswith(be.HOST) and "language=nl" in a.url)
        self.assertEqual(a.ministry, "Minister van Middenstand, Zelfstandigen en Kmo's")
        self.assertTrue(a.question_text.startswith("Op 19 mei 2026"))

    def test_one_request_when_the_language_matches(self):
        client = FakeClient({"fr": PAGE_UNANSWERED})
        a = be.BelgiumReader(client).fetch({"key": "56-1454-0196", "url": URL})
        self.assertEqual(len(client.asked), 1)
        self.assertEqual((a.status, a.language), ("unanswered", "fr"))

    def test_an_empty_open_data_record_falls_back_to_the_page(self):
        class Empty(FakeClient):
            def get_bytes(self, url, feed, slug, archive=True, headers=None):
                if be.OD_HOST in url:
                    self.asked.append(url)
                    return b""                                  # 204, no content
                return FakeClient.get_bytes(self, url, feed, slug, archive, headers)
        refs = json.dumps(["56-1454-0196", "od:56-B185-4-0196-2018201926883"])
        client = Empty({"fr": PAGE_UNANSWERED})
        row = {"key": "56-1454-0196", "url": URL, "pq_refs": refs}
        reader = be.BelgiumReader(client)
        with unittest.mock.patch.object(be, "od_id_of", return_value="56-B185-4-0196-2018201926883"):
            a = reader.fetch(row)
            self.assertEqual((a.status, len(client.asked)), ("unanswered", 2))
            self.assertEqual(reader.fetch(dict(row, url=None)).status, "unreadable")

    def test_no_url_is_unreadable(self):
        a = be.BelgiumReader(FakeClient({})).fetch({"key": "56-1-1", "url": None})
        self.assertEqual(a.status, "unreadable")


class MovedDepartmentTests(unittest.TestCase):
    """23 December 2026: a re-check of a question whose record now carries
    another department number was refused as another question."""

    def _read(self, key, date):
        path = os.path.join(os.path.dirname(__file__), "fixtures", "be", "qrva_od_55--12-2338.xml")
        raw = open(path, "rb").read()

        class C:
            def get_bytes(self, url, feed, slug, archive=True, headers=None):
                return raw
        row = {"key": key, "date": date, "url": None,
               "pq_refs": json.dumps([key, "od:55--12-2338-2023202422771"])}
        return be.BelgiumReader(C()).fetch(row)

    def test_the_same_record_under_its_old_department_is_read(self):
        a = self._read("55-1180-2338", "2024-03-29")
        self.assertNotEqual(a.status, "unreadable")
        self.assertEqual(a.refs[0], "55-1180-2338")
        self.assertIn("55-1192-2338", a.refs)

    def test_another_date_or_number_is_still_refused(self):
        self.assertEqual(self._read("55-1180-2338", "2024-04-01").status, "unreadable")
        self.assertEqual(self._read("55-1180-2339", "2024-03-29").status, "unreadable")


class CandidateTests(unittest.TestCase):
    def test_on_ground_only(self):
        conn = db.init_db(db.connect(":memory:"))
        for qid, areas in (("56-1454-0166", json.dumps([1])), ("56-1454-0167", "[]")):
            conn.execute("INSERT INTO be_questions (question_id, kind, date, title, url, areas) "
                         "VALUES (?,?,?,?,?,?)", (qid, "written", "2026-06-01", "Euthanasie", URL, areas))
        got = be.BelgiumReader(FakeClient({})).candidates(conn)
        self.assertEqual([r["key"] for r in got], ["56-1454-0166"])
        self.assertEqual(got[0]["url"], URL)


if __name__ == "__main__":
    unittest.main()
