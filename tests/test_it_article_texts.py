"""The articles of the bills Italian votes name (25 December 2026):
src/it_article_texts.py and tools/it_article_texts.py.

The fixture is the Senate's print of S.1200 (legislature 18) as presented,
the text the Camera approved as C.1455, from github.com/SenatoDellaRepubblica/
AkomaNtosoBulkData (Leg18/Atto00051600/ddlpres/01107220-ft.akn.xml, read 25
December 2026), trimmed to its first two articles. The SPARQL and tree
answers are built in the shape the live services gave. No network.
"""
import json
import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, it_store  # noqa: E402
from src import it_article_texts as iat  # noqa: E402
from src import vote_verdicts as vv  # noqa: E402
from src.http import FetchError  # noqa: E402
from tools import it_article_texts as T  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "it_article_texts", "S1200-ddlpres-ft.akn.xml")


def fixture():
    with open(FIX, "rb") as fh:
        return fh.read()


class TitleTests(unittest.TestCase):
    def test_article_votes(self):
        self.assertEqual(iat.article_named("Articolo 5 - Votazione Articolo 5 DDL n. 2657"), ("5", "article"))
        self.assertEqual(iat.article_named("ARTICOLO 12 - Votazione Articolo 12"), ("12", "article"))
        self.assertEqual(iat.article_named("T.U. Pdl 1142-A - mantenimento art. 5"), ("5", "article"))
        self.assertEqual(iat.article_named("Pdl 2213 e abb. – articolo prem. - articolo 2"), ("2", "article"))
        self.assertEqual(iat.article_named("Art. 1-bis"), ("1-bis", "article"))

    def test_amendments_name_the_article_they_change(self):
        self.assertEqual(iat.article_named("Ddl 1540-A – em. 2.100 - em. 4"), ("2", "amendment"))
        self.assertEqual(iat.article_named("Emendamento 7-bis.1 ORRICO ANNA LAURA (M5S)"), ("7-bis", "amendment"))
        self.assertEqual(iat.article_named("Emm. 3.1 e 3.2"), ("3", "amendment"))

    def test_nothing_else(self):
        self.assertIsNone(iat.article_named("T.U. Pdl 1142-A - art. agg. 3.03"))   # adds an article
        self.assertIsNone(iat.article_named("Moz. 1-70: Iniziative per prevenire"))
        self.assertIsNone(iat.article_named(None))


class PrintTests(unittest.TestCase):
    def test_parse_articles(self):
        arts = iat.parse_articles(fixture())
        self.assertEqual([a[0] for a in arts], ["1", "2"])
        self.assertEqual(arts[0][1], "Obbligo di riferire la notizia del reato")
        self.assertIn("articolo 347, comma 3, del codice di procedura penale", arts[0][2])
        self.assertEqual(iat.parse_articles(b"<not xml"), [])

    def test_choose_print(self):
        self.assertEqual(iat.choose_print("senato", {"ddlcomm": True, "ddlpres": True}), "ddlcomm")
        self.assertEqual(iat.choose_print("senato", {"ddlcomm": False, "ddlmess": True}), "ddlmess")
        # a committee text without articles never falls back to the bill as presented
        self.assertIsNone(iat.choose_print("senato", {"ddlcomm": False, "ddlpres": True}))
        self.assertEqual(iat.choose_print("senato", {"ddlpres": True}), "ddlpres")
        self.assertEqual(iat.choose_print("camera", {"ddlpres": True, "ddlmess": True}, True), "ddlpres")
        self.assertEqual(iat.choose_print("camera", {"ddlpres": True, "ddlmess": True}, False), "ddlmess")
        self.assertIsNone(iat.choose_print("camera", {"ddlpres": True}, None))

    def test_stage_for(self):
        stages = [{"act": "18/C.1455", "id_fase": 51081, "presented": "2018-12-17", "ramo": "C"},
                  {"act": "18/S.1200", "id_fase": 51600, "presented": "2019-04-08", "ramo": "S"}]
        st, after = T.stage_for({"division_key": "camera-vs18_154_062", "bill_key": "18/C.1455"}, stages, {})
        self.assertEqual((st["act"], after), ("18/S.1200", True))
        st, after = T.stage_for({"division_key": "senato-18-130-4", "bill_key": "18/S.1200"}, stages, {})
        self.assertEqual((st["act"], after), ("18/S.1200", None))
        st, _ = T.stage_for({"division_key": "camera-vs18_1_1", "bill_key": "18/C.9"}, [], {})
        self.assertIsNone(st)


class FakeClient:
    def __init__(self, answers):
        self.answers, self.asked, self.last_headers = answers, [], {}

    def get_bytes(self, url, feed, slug, **kw):
        self.asked.append(url)
        for part, body in self.answers.items():
            if part in url:
                return body if isinstance(body, bytes) else json.dumps(body).encode()
        raise FetchError(url, feed, slug, 1, "404")


def store():
    path = os.path.join(tempfile.mkdtemp(), "t.db")
    conn = db.init_db(db.connect(path))
    it_store.ensure_schema(conn)
    conn.execute("INSERT INTO it_bills (bill_key, legislature, chamber, number, id_ddl, title, presented) "
                 "VALUES ('18/C.1455', 18, 'C', '1455', '47156', 'Codice rosso', '2018-12-17')")
    conn.executemany(
        "INSERT INTO it_divisions (division_key, chamber, legislature, sitting, number, date, title, bill_key, areas) "
        "VALUES (?,?,?,?,?,?,?,?,?)",
        [("camera-vs18_154_062", "camera", 18, 154, 62, "2019-04-02", "Articolo 2 - Votazione Articolo 2", "18/C.1455", "[5]"),
         ("camera-vs18_154_063", "camera", 18, 154, 63, "2019-04-02", "Articolo 9", "18/C.1455", "[5]")])
    vv.ensure_table(conn)
    conn.executemany("INSERT INTO vote_verdicts (cc, division_key, basis, positions_version) VALUES ('it', ?, 'judge', 'v')",
                     [("camera-vs18_154_062",), ("camera-vs18_154_063",)])
    conn.commit()
    return path, conn


SPARQL = {"results": {"bindings": [
    {"id": {"value": "47156"}, "fase": {"value": "C.1455"}, "f": {"value": "51081"}, "leg": {"value": "18"},
     "pres": {"value": "2018-12-17"}, "ramo": {"value": "C"}},
    {"id": {"value": "47156"}, "fase": {"value": "S.1200"}, "f": {"value": "51600"}, "leg": {"value": "18"},
     "pres": {"value": "2019-04-08"}, "ramo": {"value": "S"}}]}}
TREE = {"sha": "t", "tree": [{"path": "ddlpres/01107220-ft.akn.xml", "type": "blob", "sha": "x"},
                             {"path": "README.MD", "type": "blob", "sha": "y"}]}


class RunTests(unittest.TestCase):
    def test_links_each_vote_to_its_article_and_the_judge_reads_it(self):
        path, conn = store()
        conn.close()
        client = FakeClient({"dati.senato.it/sparql": SPARQL,
                             "git/trees/master:Leg18/Atto00051600": TREE,
                             "ddlpres/01107220-ft.akn.xml": fixture()})
        rc = T.main(["--db", path, "--max-api", "5"], client=client, today="2026-12-25")
        self.assertEqual(rc, 3)                        # article 9 is not in the two-article print
        conn = sqlite3.connect(path)
        got = dict(conn.execute("SELECT division_key, status FROM it_article_votes"))
        self.assertEqual(got, {"camera-vs18_154_062": "linked", "camera-vs18_154_063": "not_in_print"})
        text = iat.texts_for(conn, "camera-vs18_154_062")
        self.assertTrue(text.startswith("Article 2 (Assunzione di informazioni), from the text as the Camera "
                                        "approved it (the Senate's print, 18/S.1200): "), text)
        self.assertIn("articolo 362 del codice di procedura penale", text)
        self.assertIsNone(iat.texts_for(conn, "camera-vs18_154_063"))
        # the print is read once: a second run asks nothing of GitHub for it
        n = len(client.asked)
        T.main(["--db", path], client=client, today="2026-12-26")
        self.assertFalse([u for u in client.asked[n:] if "ddlpres" in u])

    def test_the_judge_is_shown_the_article(self):
        path, conn = store()
        conn.execute("INSERT INTO it_bill_articles (act, print_kind, file_path, article, heading, text) "
                     "VALUES ('18/S.1200', 'ddlpres', 'p', '2', 'Assunzione di informazioni', 'Dopo il comma 1-bis ...')")
        conn.execute("INSERT INTO it_article_votes (division_key, article, status, act, print_kind, label) "
                     "VALUES ('camera-vs18_154_062', '2', 'linked', '18/S.1200', 'ddlpres', 'Article 2 (x)')")
        conn.commit()
        got = vv.amendment_texts(conn, "it", {"key": "camera-vs18_154_062"})
        self.assertEqual(got, "Article 2 (x): Dopo il comma 1-bis ...")

    def test_no_senate_answer_is_a_gap_not_a_failure(self):
        path, conn = store()
        conn.close()
        self.assertEqual(T.main(["--db", path], client=FakeClient({}), today="2026-12-25"), 3)


if __name__ == "__main__":
    unittest.main()


class JointTextTests(unittest.TestCase):
    """25 December 2026: a committee's joint text of several bills names its lead bill."""

    def test_lead_act_of_a_joint_text(self):
        raw = (b'<an:FRBRWork><an:FRBRthis value="/akn/it/bill/senato/Ddl/2019-07-11/1200, 174, 229 e 662-A/'
               b'bis/main"/></an:FRBRWork>')
        self.assertEqual(iat.lead_act(raw, "18"), "18/S.1200")

    def test_a_print_of_one_bill_has_no_lead(self):
        raw = b'<an:FRBRthis value="/akn/it/bill/senato/Ddl/2019-04-08/1200/!main"/>'
        self.assertIsNone(iat.lead_act(raw, "18"))


class RoomForTheArticleTests(unittest.TestCase):
    """25 December 2026: a long amendment text no longer clips the article away."""

    def test_the_article_keeps_room(self):
        from unittest import mock
        from src import country5ca as c5
        long_am = "emendamento " + "parola " * 400
        with mock.patch.object(c5, "amendment_text", return_value=long_am), \
                mock.patch.object(iat, "texts_for", return_value="Article 4 (Tutela): testo dell'articolo."):
            got = vv.amendment_texts(sqlite3.connect(":memory:"), "it", {"key": "k"})
        self.assertIn("Article 4 (Tutela)", got)
        self.assertLessEqual(len(got), vv.TEXT_CHARS + 1)

    def test_a_text_that_fits_is_unchanged(self):
        from unittest import mock
        from src import country5ca as c5
        with mock.patch.object(c5, "amendment_text", return_value="emendamento breve"), \
                mock.patch.object(iat, "texts_for", return_value="Article 4: testo."):
            self.assertEqual(vv.amendment_texts(sqlite3.connect(":memory:"), "it", {"key": "k"}), "emendamento breve | Article 4: testo.")


class DecreeTests(unittest.TestCase):
    """26 December 2026: a conversion bill's votes name the decree's articles, read from its annex."""

    RAW = (b'<an:akomaNtoso xmlns:an="http://docs.oasis-open.org/legaldocml/ns/akn/3.0/CSD03"><an:bill><an:body>'
           b'<an:article><an:num>Art. 1.</an:num><an:paragraph><an:content><an:p>1. Il decreto-legge 14 agosto 2013, '
           b'n. 93, recante disposizioni urgenti in materia di sicurezza, \xc3\xa8 convertito in legge.</an:p>'
           b'</an:content></an:paragraph></an:article></an:body><an:attachments><an:doc name="Allegato"><an:mainBody>'
           b'<an:p>Articolo 4.</an:p><an:p>(Tutela per gli stranieri vittime di violenza domestica)</an:p>'
           b'<an:p>1. Dopo l\'articolo 18 del testo unico sull\'immigrazione \xc3\xa8 inserito il seguente articolo.</an:p>'
           b'<an:p>Articolo 4-bis.</an:p><an:p>(Centri antiviolenza)</an:p><an:p>1. Al fine di dare attuazione '
           b'all\'articolo 5 del presente decreto e all\'articolo 572 del codice penale si provvede.</an:p>'
           b'</an:mainBody></an:doc></an:attachments></an:bill></an:akomaNtoso>')

    def test_converts(self):
        arts = iat.parse_articles(self.RAW)
        self.assertTrue(iat.converts_decree(arts[0][2]))
        self.assertFalse(iat.converts_decree("1. All'articolo 5 della legge 24 febbraio 1992 sono apportate modifiche."))

    def test_decree_articles(self):
        got = iat.parse_decree(self.RAW)
        self.assertEqual([g[0] for g in got], ["4", "4-bis"])
        self.assertEqual(got[0][1], "Tutela per gli stranieri vittime di violenza domestica")
        self.assertIn("testo unico", got[0][2])
        self.assertNotIn("572", [g[0] for g in got])     # a code article named in the text is not a heading

    def test_no_annex(self):
        self.assertEqual(iat.parse_decree(b"<an:akomaNtoso/>"), [])
