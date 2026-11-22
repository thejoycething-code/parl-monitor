"""Austria: the ministers' answers to the Nationalrat's Anfragen (src/pq_answers_at.py).

Samples abridged from the Parliament's history pages (?json=TRUE) and
documents read on 19 October 2026: 1234/J (answered by 1147/AB, Frist
25.06.2025), 7312/J (unanswered, Frist 16.12.2026) and 100/M (answered
orally in the 103rd sitting). Served by a fake client keyed on the URL. No
network.
"""

import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, pq_answers, pq_answers_at as at  # noqa: E402

SITE = "https://www.parlament.gv.at"


def page(**content):
    return json.dumps({"pagetype": "geschichtsseite", "content": content}, ensure_ascii=False)


def name(funktext, who, pad, ltext=None):
    d = {"funktext": funktext, "name": who, "url": "/person/{0}".format(pad)}
    if ltext:
        d["ltext"] = ltext
    return d


J1234 = page(
    zitation="1234/J", einlangen="2025-04-25T00:00:00",
    stages=[{"date": "25.04.2025", "text": "Einlangen im Nationalrat (Frist: 25.06.2025)"},
            {"date": "25.04.2025", "text": "Übermittlung an das Bundesministerium für Wirtschaft"},
            {"date": "25.06.2025", "text": "Schriftliche Beantwortung (<a href=\"/gegenstand/XXVIII/AB/1147\">"
                                           "1147/AB</a>)"}],
    documents=[{"title": "Anfrage (gescanntes Original)",
                "documents": [{"link": "/dokument/XXVIII/J/1234/imfname_1679925.pdf", "type": "PDF"}]},
               {"title": "Anfrage (elektr. übermittelte Version)",
                "documents": [{"link": "/dokument/XXVIII/J/1234/fname_1691360.pdf", "type": "PDF"},
                              {"link": "/dokument/XXVIII/J/1234/fnameorig_1691360.html", "type": "HTML"}]}],
    names=[name("Eingebracht von", "Michael Schnedlitz", "64022"),
           name("Eingebracht an", "Mag. Dr. Wolfgang Hattmannsdorfer", "30720",
                "Bundesministerium für Wirtschaft, Energie und Tourismus")])

AB1147 = page(
    zitation="1147/AB", einlangen="2025-06-25T00:00:00",
    stages=[{"date": "25.06.2025", "text": "Einlangen im Nationalrat"}],
    documents=[{"title": "Anfragebeantwortung",
                "documents": [{"link": "/dokument/XXVIII/AB/1147/fnameorig_1695298.html", "type": "HTML"}]}],
    names=[name("Beantwortet durch", "Mag. Dr. Wolfgang Hattmannsdorfer", "30720",
                "Bundesministerium für Wirtschaft, Energie und Tourismus")],
    reference=[{"text": "Beantwortet", "zitation": "1234/J", "url": "/gegenstand/XXVIII/J/1234"}])

J_HTML = ("<html><head><style>p {font-family:Calibri}</style></head><body>"
          "<p>1234/J XXVIII. GP</p><p>ANFRAGE</p><p>des Abgeordneten Michael Schnedlitz</p>"
          "<p>betreffend Aufwendungen für Friseure, Visagisten, Stilberater</p>"
          "<p>1. Wie oft haben Sie seit Ihrem Amtsantritt Mode-, Farb-, Stil- und Typberatungen "
          "persönlich in Anspruch genommen?</p></body></html>")
AB_HTML = ("<html><body><p>Sehr geehrter Herr Präsident,</p><p>Zur Frage 1</p>"
           "<p>Nie.</p><p>Zur Frage 2</p><p>Im Bedarfsfall nehme ich die Leistungen einer Friseurin "
           "in Anspruch, welche ich ausnahmslos aus privaten Mitteln bezahle.</p></body></html>")

J7312 = page(
    zitation="7312/J",
    stages=[{"date": "16.10.2026", "text": "Einlangen im Nationalrat (Frist: 16.12.2026)"}],
    documents=[{"title": "Anfrage (elektr. übermittelte Version)",
                "documents": [{"link": "/dokument/XXVIII/J/7312/fnameorig_1.html", "type": "HTML"}]}],
    names=[name("Eingebracht von", "Mag. Harald Stefan", "51571"),
           name("Eingebracht an", "Mag. Gerhard Karner", "20445", "Bundesministerium für Inneres")])
J7312_HTML = ("<html><body><p>ANFRAGE betreffend Inkonsequente Vollziehung des "
              "Anti-Gesichtsverhüllungsgesetzes</p><p>1. Wie viele Anzeigen gab es 2025?</p></body></html>")

M100 = page(
    zitation="100/M",
    description="Mündliche Anfrage der Abgeordneten Mag. Sophie Marie Wotschke (NEOS) an den Bundesminister "
                "für Inneres Mag. Gerhard Karner \n<br><br>Welche konkreten Ergebnisse liegen in der "
                "Neuverhandlung der Grundversorgungsvereinbarung zurzeit vor?",
    stages=[{"date": "12.10.2026", "text": "Einbringung im Nationalrat"},
            {"date": "15.10.2026", "text": "<a href=\"/gegenstand/XXVIII/NRSITZ/103\">103. Sitzung des "
                                           "Nationalrates</a>: Beantwortung der mündlichen Anfrage"}],
    documents=None,
    names=[name("Eingebracht von", "Mag. Sophie Marie Wotschke", "30685"),
           name("Eingebracht an", "Mag. Gerhard Karner", "20445", "Bundesministerium für Inneres")])

# An answer whose page names a different Anfrage: never taken.
J5 = page(zitation="5/J", stages=[{"date": "01.01.2026", "text": "Schriftliche Beantwortung "
                                   "(<a href=\"/gegenstand/XXVIII/AB/9\">9/AB</a>)"}],
          documents=[{"title": "Anfrage (elektr. übermittelte Version)",
                      "documents": [{"link": "/dokument/XXVIII/J/7312/fnameorig_1.html", "type": "HTML"}]}],
          names=[])
AB9 = page(zitation="9/AB", reference=[{"url": "/gegenstand/XXVIII/J/6"}], documents=[], names=[])

PAGES = {
    "/gegenstand/XXVIII/J/1234?json=TRUE": J1234,
    "/gegenstand/XXVIII/AB/1147?json=TRUE": AB1147,
    "/dokument/XXVIII/J/1234/fnameorig_1691360.html": J_HTML,
    "/dokument/XXVIII/AB/1147/fnameorig_1695298.html": AB_HTML,
    "/gegenstand/XXVIII/J/7312?json=TRUE": J7312,
    "/dokument/XXVIII/J/7312/fnameorig_1.html": J7312_HTML,
    "/gegenstand/XXVIII/M/100?json=TRUE": M100,
    "/gegenstand/XXVIII/J/5?json=TRUE": J5,
    "/gegenstand/XXVIII/AB/9?json=TRUE": AB9,
}


class FakeClient:
    def __init__(self):
        self.urls = []

    def get_text(self, url, feed, slug, archive=True):
        self.urls.append(url)
        path = url[len(SITE):]
        if path not in PAGES:
            raise OSError("404 {0}".format(url))
        return PAGES[path]

    def get_bytes(self, url, feed, slug, archive=True):
        raise OSError("no PDFs in these tests")


def store():
    conn = db.connect(":memory:")
    db.init_db(conn)
    rows = (("XXVIII/J/1234", "J", "[9]"), ("XXVIII/J/7312", "J", "[8]"), ("XXVIII/M/100", "M", "[5]"),
            ("XXVIII/J/1", "J", "[11]"), ("XXVIII/I/2", "RV", "[1]"), ("XXVIII/J/3", "J", "[]"))
    for key, art, areas in rows:
        conn.execute("INSERT INTO at_items (item_key, gp, chamber, art, title, introduced, areas) "
                     "VALUES (?,?,?,?,?,?,?)", (key, "XXVIII", "NR", art, "Titel", "2026-10-01", areas))
    conn.execute("INSERT INTO at_members (pad, name, chamber, klub) VALUES ('64022', 'Schnedlitz Michael', "
                 "'NR', 'FPÖ')")
    conn.commit()
    return conn


class HelperTests(unittest.TestCase):
    def test_due_is_the_printed_frist(self):
        self.assertEqual(at.due_of(at.page_content(J1234)), "2025-06-25")
        self.assertIsNone(at.due_of(at.page_content(M100)))

    def test_answer_link_from_the_stage(self):
        self.assertEqual(at.answer_paths(at.page_content(J1234)), ["/gegenstand/XXVIII/AB/1147"])
        self.assertEqual(at.answer_paths(at.page_content(J7312)), [])

    def test_back_reference(self):
        c = at.page_content(AB1147)
        self.assertTrue(at.back_refers(c, "/gegenstand/XXVIII/J/1234"))
        self.assertFalse(at.back_refers(c, "/gegenstand/XXVIII/J/1235"))

    def test_html_text_drops_style(self):
        t = at.html_text(J_HTML)
        self.assertNotIn("Calibri", t)
        self.assertTrue(t.startswith("1234/J XXVIII. GP\nANFRAGE"))

    def test_document_choice_prefers_electronic_html(self):
        docs = at.pick(at.documents(at.page_content(J1234)), "Anfrage")
        self.assertEqual(docs[0][2], "HTML")
        self.assertIn("/fname_", docs[1][1])
        self.assertIn("/imfname_", docs[-1][1])

    def test_ministers_text_drops_letter_head_and_page_furniture(self):
        raw = ("Sehr geehrter Herr Präsident,\ndie Abgeordneten haben am 25.04.2025 unter der Nr. 1234/J "
               "an mich eine schriftliche parlamentarische Anfrage betreffend Friseure gerichtet.\n"
               "Diese Anfrage beantworte ich nach den mir vorliegenden Informationen wie folgt:\n"
               "Zur Frage 1\n• Wie oft?\nNie.\n1147/AB\n1 von 3\nvom 25.06.2025 zu 1234/J (XXVIII. GP)\n"
               "www.parlament.gv.at\n2025-0.330.744 2 von 3\nIm Bedarfsfall zahle ich privat.")
        self.assertEqual(at.ministers_text(raw), "Zur Frage 1\n• Wie oft?\nNie.\nIm Bedarfsfall zahle ich privat.")

    def test_oral_answer(self):
        self.assertEqual(at.oral_answer(at.page_content(M100)),
                         ("2026-10-15", "/gegenstand/XXVIII/NRSITZ/103"))


class ReaderTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        self.reader = at.AustriaPQReader(FakeClient())

    def row(self, key, art):
        return {"key": key, "art": art, "date": "2026-10-01", "title": "t", "areas": "[9]"}

    def test_candidates(self):
        keys = sorted(r["key"] for r in self.reader.candidates(self.conn))
        self.assertEqual(keys, ["XXVIII/J/1234", "XXVIII/J/7312", "XXVIII/M/100"])

    def test_answered_written_question(self):
        a = self.reader.fetch(self.row("XXVIII/J/1234", "J"))
        self.assertEqual(a.status, "answered")
        self.assertEqual(a.answered, "2025-06-25")
        self.assertEqual(a.ministry, "Bundesministerium für Wirtschaft, Energie und Tourismus")
        self.assertEqual(a.answered_by, "Mag. Dr. Wolfgang Hattmannsdorfer")
        self.assertEqual((a.asker, a.asker_id), ("Michael Schnedlitz", "64022"))
        self.assertIn("Typberatungen", a.question_text)
        self.assertIn("aus privaten Mitteln", a.answer_text)
        self.assertEqual(a.refs, ["XXVIII/J/1234", "XXVIII/AB/1147"])
        self.assertEqual(a.url, SITE + "/gegenstand/XXVIII/AB/1147")
        self.assertEqual(a.due, "2025-06-25")

    def test_unanswered_with_the_printed_due_date(self):
        a = self.reader.fetch(self.row("XXVIII/J/7312", "J"))
        self.assertEqual(a.status, "unanswered")
        self.assertEqual(a.due, "2026-12-16")
        self.assertEqual(a.ministry, "Bundesministerium für Inneres")
        self.assertIn("Anzeigen", a.question_text)

    def test_oral_question_answer_not_isolated(self):
        a = self.reader.fetch(self.row("XXVIII/M/100", "M"))
        self.assertEqual(a.status, "answered")
        self.assertIsNone(a.answer_text)
        self.assertEqual(a.answered, "2026-10-15")
        self.assertTrue(a.question_text.startswith("Mündliche Anfrage"))
        self.assertIn("Grundversorgungsvereinbarung", a.question_text)
        self.assertTrue(any("not isolated" in r for r in a.refs))

    def test_answer_naming_another_anfrage_is_refused(self):
        a = self.reader.fetch(self.row("XXVIII/J/5", "J"))
        self.assertEqual(a.status, "unreadable")
        self.assertIn("does not name", a.gap)

    def test_page_failure_is_unreadable(self):
        a = self.reader.fetch(self.row("XXVIII/J/404", "J"))
        self.assertEqual(a.status, "unreadable")

    def test_run_links_the_asker(self):
        out = pq_answers.run(self.conn, self.reader, log=lambda *a: None, today="2026-10-19")
        got = {o.key: (o.status, o.asker_linked) for o in out}
        self.assertEqual(got["XXVIII/J/1234"], ("answered", 1))
        self.assertEqual(got["XXVIII/J/7312"], ("unanswered", 0))
        items = [{"kind": "question", "key": "XXVIII/J/7312", "lines": []}]
        pq_answers.annotate(self.conn, "at", items)
        self.assertIn("No answer yet (due", items[0]["lines"][0])


if __name__ == "__main__":
    unittest.main()
