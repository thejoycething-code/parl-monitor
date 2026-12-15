"""Portugal's Diário from the Internet Archive's copies (tools/pt_wayback.py). No network."""

import os
import sqlite3
import sys
import unittest
from types import SimpleNamespace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import pt_wayback as pw  # noqa: E402
from src import chamber_store as cs, db  # noqa: E402

SITE = "https://debates.parlamento.pt/catalogo/r3/dar/01/12/01/"


def page(*texts):
    return "".join('<div class="waypointMarker" data-page="{0}"><p>{1}</p></div>'.format(i, t)
                   for i, t in enumerate(texts, 1))


WHOLE = page("O Sr. João Semedo (BE): — A eutanásia e o aborto são direitos.",
             "A Sr.ª Presidente: — Está encerrada a sessão. Eram 20 horas e 30 minutos.")
LISTING = "\n".join((
    "20150101000000 " + SITE + "003/2011-06-30?sft=true 500",
    "20210420192801 " + SITE + "003/2011-06-30?sft=true&pgs=1-2&org=PLC 900",
    "20210420192801 " + SITE + "004/2011-07-01?sft=true 900",
    "20210420192801 " + SITE + "005/2011-07-06?sft=true 900",
    "<html>not a capture</html>"))


class CopyTests(unittest.TestCase):
    def test_the_largest_copy_of_each_issue(self):
        got = pw.copies(LISTING)
        self.assertEqual([(c[0], c[2], c[3]) for c in got],
                         [("2011-06-30", "01", "003"), ("2011-07-01", "01", "004"), ("2011-07-06", "01", "005")])
        self.assertEqual(got[0][4], "https://web.archive.org/web/20210420192801id_/" + SITE
                         + "003/2011-06-30?sft=true&pgs=1-2&org=PLC")
        self.assertEqual(pw.copies("<html>Temporarily Offline</html>"), [])

    def test_a_copy_with_a_hole_is_refused(self):
        text = "Está encerrada a sessão."
        self.assertIsNone(pw.whole(page("a", "b"), text))
        for close in ("Srs. Deputados, estão encerrados os nossos trabalhos. Eram 17 horas e 40 minutos.",
                      "a Conferência de Líderes. Eram 12 horas e 38 minutos. Presenças e faltas dos Deputados",
                      "o Sr. Primeiro-Ministro. Eram 18 horas e 24 minutos. Declarações de voto enviadas à Mesa"):
            self.assertIsNone(pw.whole(page("a", "b"), close))
        self.assertIsNotNone(pw.whole(page("a", "b"), "Está interrompida. Eram 12 horas e 48 minutos. Srs. Deputados"))
        self.assertIn("pages", pw.whole(page("a", "b").replace('"1"', '"3"'), text))
        self.assertIn("closed", pw.whole(page("a", "b"), "Eram 15 horas e 8 minutos."))

    def test_a_run(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        conn.execute("INSERT INTO pt_speeches (speech_id, date) VALUES ('int:1', '2011-07-06')")   # told already
        asked, gaps = [], []

        class Client:
            def get_text(self, url, *a, **k):
                if "/cdx/" in url:
                    return LISTING
                asked.append(url)
                return WHOLE if "/003/" in url else page("O Sr. João Semedo (BE): — O aborto.")
        for _ in range(2):
            run = cs.Run("pt", conn, Client(), "2026-12-15", "2011-06-20", SimpleNamespace(exhausted=lambda: False),
                         cs.load_taxonomies("pt"), log=lambda *_: None)
            run.until, run.term = "2015-10-22", "XII"
            run.gap = lambda text, **k: gaps.append(text)
            pw.speeches(run)
        self.assertEqual([u.split("/12/01/")[1][:3] for u in asked], ["003", "004", "004"])      # whole: read once
        rows = conn.execute("SELECT speaker, party, date, url FROM pt_speeches WHERE speech_id LIKE 'XII/%'").fetchall()
        self.assertEqual([tuple(r) for r in rows], [("João Semedo", "BE", "2011-06-30", SITE + "003/2011-06-30")])
        self.assertIn("not closed", gaps[0])


if __name__ == "__main__":
    unittest.main()
