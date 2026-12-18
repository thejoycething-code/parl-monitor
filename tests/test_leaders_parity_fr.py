"""Parity for the leaders, France (23 October 2026: Chris, parity for the
leaders): the Assemblée's questions of the whole legislature every week, the
Sénat's questions from data.senat.fr's one-year CSV (tools/fr_chamber.py),
and their answers from each question's page on www.senat.fr
(src/pq_answers_fr.py)."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import chamber_store as cs, db, drain, pq_answers_fr as F  # noqa: E402
import fr_chamber  # noqa: E402

HEAD = ("Sort;Nature;Numéro;Référence;Titre;Nom;Prénom;Civilité;Circonscription;Groupe;Type Appartenance;"
        "Date de publication JO;Ministère de dépôt;Date de transmission;Ministère de transmission;"
        "Ministère de réponse;Date de réponse JO;Référence de la question rappelée;Thème(s);Thème QC;URL Question")
ROWS = [
    "Réponse reçue;QE;06470;SEQ251006470;Éducation à la vie affective et sexuelle dans les écoles;Martin;Anne;"
    "Mme;Var;Les Républicains;;2025-10-30;Éducation nationale;;;Éducation nationale;2025-12-18;;Éducation;;"
    "http://www.senat.fr/questions/base/2025/qSEQ251006470.html",
    "En cours;QE;06471;SEQ251006471;Crise de la filière des tomates cerises;Petit;Paul;M.;Ain;SER;;2025-10-30;"
    "Agriculture;;;;;;Agriculture et pêche;;http://www.senat.fr/questions/base/2025/qSEQ251006471.html",
    "Retirée (fin de mandat);QG;0538;SEQ25110538G;Euthanasie et soins palliatifs;Durand;Luc;M.;Nord;RDPI;;"
    "2025-11-13;Santé;;;Santé;2025-11-13;;Questions sociales et santé;;"
    "http://www.senat.fr/questions/base/2025/qSEQ25110538G.html",
]
CSV = ("\n".join([HEAD] + ROWS) + "\n").encode("cp1252")

PAGE = """<html><body><aside><h3>Ministre interrogé(e)</h3><p>M. le ministre</p></aside>
<section id="question" class="section">
    <h2>
        Question de Mme MARTIN Anne (Var - Les Républicains) publi&eacute;e le 30/10/2025    </h2>
<p>Mme Anne Martin attire l'attention de M. le ministre sur l'éducation à la vie affective.<br/><br/>Elle lui demande ce qu'il entend faire.</p>
            <p class="text-muted"><time>Publiée dans le JO Sénat du 30/10/2025</time> - page 1</p>
</section>
<section id="answer" class="section">
        <h2>
                Réponse du Ministère de l'éducation nationale
                        publi&eacute;e le 18/12/2025
        </h2>
<p>Le programme est entré en vigueur à la rentrée 2025. Il est appliqué dans toutes les écoles.</p>
                    <p class="text-muted"><time>Publiée dans le JO Sénat du 18/12/2025</time> - page 2</p>
</section>
<h2>À voir aussi</h2></body></html>"""
WITHDRAWN = PAGE.split('<section id="answer"')[0] + """<section id="answer" class="section">
                        La question a été retirée pour cause de fin de mandat.
</section></body></html>"""
WAITING = PAGE.split('<section id="answer"')[0] + "</body></html>"


class Run:
    """Just enough of chamber_store.Run for the questions step."""

    def __init__(self, client, since="2026-10-02"):
        self.client, self.since, self.today = client, since, "2026-10-23"
        self.taxes = cs.load_taxonomies("fr")
        self.got, self.gaps, self.reads = [], [], []
        self.questions = 0
        self.budget = drain.Budget(600)

    def question(self, q, m):
        self.got.append(q)

    def read(self, doc_id, *a):
        self.reads.append(doc_id)

    def gap(self, text):
        self.gaps.append(text)

    def log(self, *a):
        pass

    def out_of_time(self, *a):
        return False


class Client:
    def __init__(self, routes):
        self.routes, self.urls = routes, []

    def get_bytes(self, url, *a, **k):
        self.urls.append(url)
        for frag, body in self.routes.items():
            if frag in url:
                return body
        raise AssertionError("unexpected fetch: " + url)

    def get_text(self, url, *a, **k):
        return self.get_bytes(url).decode("utf-8") if isinstance(self.get_bytes(url), bytes) else self.get_bytes(url)


def empty_zip():
    import io
    import zipfile
    buf = io.BytesIO()
    zipfile.ZipFile(buf, "w").close()
    return buf.getvalue()


class SenateQuestionsTests(unittest.TestCase):
    def test_the_csv_row_is_a_question_with_the_senates_reference(self):
        rows = fr_chamber.senate_rows(CSV)
        q = fr_chamber.parse_senate_row(rows[0])
        self.assertEqual(q["question_id"], "SEQ251006470")
        self.assertEqual(q["kind"], "senate written")
        self.assertEqual((q["date"], q["answered"]), ("2025-10-30", "2025-12-18"))
        self.assertEqual((q["asker"], q["party"], q["addressee"]), ("Mme Anne Martin", "Les Républicains",
                                                                    "Éducation nationale"))
        self.assertTrue(q["url"].startswith("https://www.senat.fr/questions/base/2025/"))
        self.assertIsNone(fr_chamber.parse_senate_row(rows[1])["answered"])
        withdrawn = fr_chamber.parse_senate_row(rows[2])
        self.assertEqual(withdrawn["kind"], "senate government")
        self.assertIsNone(withdrawn["answered"])                   # withdrawn: no answer date kept

    def test_the_step_reads_the_whole_legislature_and_the_senate(self):
        client = Client({"questions_ecrites": empty_zip(), "questions_gouvernement": empty_zip(),
                         "questions-depuis-un-an.csv": CSV})
        run = Run(client)
        fr_chamber.questions(run)
        self.assertFalse(run.gaps)
        self.assertIn("written:2024-07-18:2026-10-23", run.reads)     # not the run's own window
        self.assertIn("senat:2026-10-23", run.reads)
        ids = [q["question_id"] for q in run.got]
        self.assertIn("SEQ251006470", ids)                            # sex education: ours
        self.assertNotIn("SEQ251006471", ids)                          # tomatoes: not ours
        self.assertEqual(cs.QUESTION_KINDS["senate written"], "Written question (Sénat)")

    def test_a_changed_csv_is_a_gap(self):
        run = Run(Client({"questions_ecrites": empty_zip(), "questions_gouvernement": empty_zip(),
                          "questions-depuis-un-an.csv": b"A;B\n1;2\n"}))
        fr_chamber.questions(run)
        self.assertTrue(any("Référence" in g for g in run.gaps))


class SenateAnswersTests(unittest.TestCase):
    URL = "https://www.senat.fr/questions/base/2025/qSEQ251006470.html"

    def test_an_answered_page(self):
        a = F.parse_senate_page(PAGE, self.URL)
        self.assertEqual(a.status, "answered")
        self.assertEqual((a.answered, a.ministry, a.asker), ("2025-12-18", "Ministère de l'éducation nationale",
                                                             "Mme MARTIN Anne"))
        self.assertTrue(a.question_text.startswith("Mme Anne Martin attire"))
        self.assertIn("Elle lui demande", a.question_text)
        self.assertEqual(a.answer_text, "Le programme est entré en vigueur à la rentrée 2025. Il est appliqué "
                                        "dans toutes les écoles.")
        self.assertEqual(a.refs, ["SEQ251006470"])
        self.assertNotIn("voir aussi", (a.answer_text + a.question_text).lower())

    def test_withdrawn_and_waiting(self):
        self.assertEqual(F.parse_senate_page(WITHDRAWN, self.URL).status, "withdrawn")
        self.assertEqual(F.parse_senate_page(WAITING, self.URL).status, "unanswered")
        self.assertEqual(F.parse_senate_page("<html></html>", self.URL).status, "unreadable")

    def test_the_reader_routes_a_senate_key_to_its_page(self):
        class Text:
            def __init__(self):
                self.urls = []

            def get_text(self, url, *a, **k):
                self.urls.append(url)
                return PAGE
        client = Text()
        reader = F.FranceReader(client)
        got = reader.fetch({"key": "SEQ251006470", "url": "https://www.senat.fr/questions/base/2025/"
                                                         "qSEQ251006470.html"})
        self.assertEqual(got.status, "answered")
        reader.fetch({"key": "SEQ25110538G", "url": None})
        self.assertEqual(client.urls[-1], "https://www.senat.fr/questions/base/2025/qSEQ25110538G.html")


if __name__ == "__main__":
    unittest.main()
