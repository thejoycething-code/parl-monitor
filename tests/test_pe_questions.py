"""Peru's written requests for information (tools/pe_questions.py) and the
sector's answers (src/pq_answers_pe.py), 20 October 2026. Fixtures captured
live from the Congreso's pedidos service (tests/fixtures/pe_questions/): the
Diputados' first listing page (cut to four requests), the detail and the
documents of 00058/2026 (answered by MIDAGRI on 24 September 2026) and the
documents of 00398/2026 (unanswered, due 2 November). No network."""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, latam, pe_store  # noqa: E402
from src import pq_answers as pa  # noqa: E402
from src import pq_answers_pe as pe  # noqa: E402
import pe_questions as tool  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "pe_questions")


def fx(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as fh:
        return json.load(fh)


class ListingTests(unittest.TestCase):
    def test_parse_list(self):
        pages, rows = tool.parse_list(fx("pedidos-diputado-p0.json"), "diputado")
        self.assertEqual(pages, 1)
        r = rows[0]
        self.assertEqual(r["question_key"], "diputados/PI 00398/2026")
        self.assertEqual((r["number"], r["year"], r["source_id"]), (398, 2026, 13409))
        self.assertEqual(r["askers"], ["Marcelo Salazar, José Miguel"])
        self.assertTrue(r["summary"].startswith("Requiere opinión técnico-legal"))

    def test_parse_detail(self):
        d = tool.parse_detail(fx("detail-12954.json"))
        self.assertEqual((d["date"], d["due"], d["origin"]), ("2026-08-21", "2026-09-14", "Despacho"))
        self.assertEqual(d["oficio"], "0023-2026-2027/MEIC-CR")

    def test_fold_matches_the_member_list_form(self):
        self.assertEqual(tool.fold("Infantes Castañeda, Mery Eliana"), "infantes castaneda mery eliana")


class FakeClient:
    def __init__(self):
        self.asked = []

    def post_json(self, url, body, feed, slug, **kw):
        self.asked.append(url)
        if url.endswith("pedidos-diputado"):
            return fx("pedidos-diputado-p0.json")
        return {"data": {"totalPages": 0, "content": []}}

    def get_json(self, url, feed, slug, **kw):
        self.asked.append(url)
        if "web-documentos/12954" in url:
            return fx("documentos-12954.json")
        if "web-documentos/13409" in url:
            return fx("documentos-13409.json")
        if "web-detail/" in url:
            return fx("detail-12954.json")
        raise AssertionError(url)

    def get_bytes(self, url, feed, slug, **kw):
        self.asked.append(url)
        return b"%PDF-1.7 " + url.encode()


class ReaderTests(unittest.TestCase):
    def setUp(self):
        self._pdf = pe.pdf_text
        pe.pdf_text = lambda data: ("Lima, 24 de septiembre de 2026. Me dirijo a usted en atención al "
                                    "pedido, para informar que el proyecto de riego Naranjos-Canal El Tigre "
                                    "se encuentra en ejecución." if b"98848a4c" in data else
                                    "Oficio 0023-2026-2027/MEIC-CR. Solicito informe sobre el estado del "
                                    "proyecto de inversión.")

    def tearDown(self):
        pe.pdf_text = self._pdf

    def row(self, **kw):
        r = {"key": "diputados/PI 00058/2026", "chamber": "diputados", "source_id": 12954,
             "summary": "Solicitando informe sobre el estado situacional del proyecto ...",
             "addressee": "Ministerio de Desarrollo Agrario y Riego",
             "askers": '["Infantes Castañeda, Mery Eliana"]', "asker_keys": '["diputados/infantes"]'}
        r.update(kw)
        return r

    def test_answered(self):
        c = FakeClient()
        a = pe.PeruReader(c).fetch(self.row())
        self.assertEqual(a.status, "answered")
        self.assertEqual(a.answered, "2026-09-24")
        self.assertIn("se encuentra en ejecución", a.answer_text)
        self.assertIn("Solicito informe", a.question_text)
        self.assertIn("D001565-2026-MIDAGRI-SG", a.refs)
        self.assertEqual(a.asker_id, "diputados/infantes")
        self.assertTrue(a.url.endswith("98848a4ca1505fd3ddabb1b40ce5be0e7c5e77979bb357a7ca48eed431bf8170/download"))

    def test_unanswered_with_its_due_date(self):
        a = pe.PeruReader(FakeClient()).fetch(self.row(key="diputados/PI 00398/2026", source_id=13409))
        self.assertEqual(a.status, "unanswered")
        self.assertEqual(a.due, "2026-11-02")

    def test_migrated_answer_is_unreadable(self):
        docs = pe.documents({"result": [{"tipoDocumento": "Oficio de Respuesta del Sector",
                                         "origen": "migracion", "archivos": "R123.pdf"}]})
        self.assertEqual(docs["answers"][0]["urls"], ["migracion:R123.pdf"])


class CollectTests(unittest.TestCase):
    def test_pull_and_the_latam_edition(self):
        conn = db.init_db(db.connect(":memory:"))
        pe_store.ensure_schema(conn)
        from src import courts
        tax = courts.load_taxonomy("pe")
        got, gaps = tool.pull(conn, FakeClient(), "2026-10-20", tax, log=lambda *a: None)
        self.assertEqual(got["diputados"][0], 4)
        self.assertEqual(gaps, 1)                       # the Senado's empty answer is a gap
        n = conn.execute("SELECT COUNT(*) FROM pe_questions").fetchone()[0]
        self.assertEqual(n, 4)
        # A request on our ground shows in the Latam edition with the answer's line.
        conn.execute("INSERT INTO pe_questions (question_key, chamber, date, addressee, summary, askers, "
                     "areas, tier) VALUES (?,?,?,?,?,?,?,?)",
                     ("diputados/PI 00131/2026", "diputados", "2026-09-10", "Ministerio de Salud",
                      "Estadísticas de aborto terapéutico", '["X, Y"]', "[1]", 1))
        pa.store(conn, "pe", "diputados/PI 00131/2026", pa.Answer("unanswered", due="2026-10-30"),
                 today="2026-10-20")
        conn.commit()
        items = [i for i in latam.country_items(conn, "pe", "2026-09-01", "2026-09-30")
                 if i["kind"] == "question"]
        self.assertEqual(len(items), 1)
        self.assertIn("No answer yet", " ".join(items[0]["lines"]))


class Congress2021Tests(unittest.TestCase):
    """--period 2021: the single chamber's register (`/pedidos`), captured live
    on 9 December 2026 (cut to three requests)."""

    class Client:
        def __init__(self):
            self.asked, self.bodies = [], []

        def post_json(self, url, body, feed, slug, **kw):
            self.asked.append(url)
            self.bodies.append(json.loads(body))
            return fx("pedidos-2021-p0.json")

        def get_json(self, url, feed, slug, **kw):
            self.asked.append(url)
            if url.endswith("/pedidos-web-detail/12896"):
                return fx("detail-congreso-12896.json")
            if url.endswith("/pedidos-web-documentos/12896"):
                return fx("documentos-congreso-12896.json")
            raise AssertionError(url)

    def test_parse_list_keys_the_congress(self):
        pages, rows = tool.parse_list(fx("pedidos-2021-p0.json"), "", "congreso")
        self.assertEqual(pages, 1)
        self.assertEqual(rows[0]["question_key"], "congreso/PI 02924/2025")
        self.assertEqual((rows[0]["number"], rows[0]["year"], rows[0]["source_id"]), (2924, 2025, 12896))
        self.assertEqual(rows[0]["askers"], ["Salhuana Cavides, Eduardo"])
        self.assertTrue(rows[0]["url"].endswith("/publico/consulta/pedidos"))

    def test_detail(self):
        d = tool.parse_detail(fx("detail-congreso-12896.json"))
        self.assertEqual((d["date"], d["due"], d["oficio"]), ("2025-03-11", "2025-04-01", "208-2024-2025-ESC/CR"))

    def test_pull_reads_the_one_register_past_the_weekly_cap(self):
        conn = db.init_db(db.connect(":memory:"))
        pe_store.ensure_schema(conn)
        from src import courts
        c = self.Client()
        got, gaps = tool.pull(conn, c, "2026-12-09", courts.load_taxonomy("pe"), log=lambda *a: None,
                              period=2021, max_pages=10 ** 6)
        self.assertEqual(list(got), ["congreso"])
        self.assertEqual((got["congreso"][0], got["congreso"][1], gaps), (3, 3, 0))
        self.assertTrue(c.asked[0].endswith("/reporte-web/pedidos"))
        self.assertEqual(c.bodies[0]["periodoParlamentarioId"], 2021)
        keys = [r[0] for r in conn.execute("SELECT question_key FROM pe_questions WHERE chamber='congreso' "
                                           "ORDER BY 1")]
        self.assertEqual(keys, ["congreso/PI 02922/2025", "congreso/PI 02923/2025", "congreso/PI 02924/2025"])

    def test_answer_documents_of_the_congress(self):
        c = self.Client()
        c.get_bytes = lambda url, feed, slug, **kw: b"%PDF-1.7 " + url.encode()
        self._pdf, pe.pdf_text = pe.pdf_text, lambda data: "Me dirijo a usted en atencion al pedido."
        try:
            a = pe.PeruReader(c).fetch({"key": "congreso/PI 02924/2025", "chamber": "congreso",
                                        "source_id": 12896, "summary": "Solicita informacion",
                                        "askers": '["Salhuana Cavides, Eduardo"]', "asker_keys": "[null]"})
        finally:
            pe.pdf_text = self._pdf
        self.assertTrue(any(u.endswith("/pedidos-web-documentos/12896") for u in c.asked))
        self.assertEqual(a.status, "answered")


if __name__ == "__main__":
    unittest.main()
