"""The French Senat's amendment texts (src/amendtext_fr_senat.py)."""

import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import amendtext_fr, amendtext_fr_senat as senat  # noqa: E402

SCRUTIN = """<a href="/dossier-legislatif/pjlf2026.html">x</a>
<a href="https://www.senat.fr/amendements/2025-2026/138/Amdt_II-559.html">II-559</a>
<a href="https://www.senat.fr/amendements/2025-2026/138/Amdt_II-559.html">again</a>
<a href="/amendements/2025-2026/138/Amdt_59.html">59</a>"""
AMDT = """<p><strong>N° II-559</strong></p>
<p><!-- debut_signataires -->M. MELLOULI, Mme GUHL<!-- fin_signataires --></p>
<u><!-- debut_subdivision -->Article 49<!-- fin_subdivision --></u>
<!-- debut_dispositif --><div><p>Modifier ainsi les cr&#233;dits&#160;:</p></div><!-- fin_dispositif -->
<!-- debut_objet --><div><p>Cet amendement vise &#224; soutenir les collectivit&#233;s.</p></div><!-- fin_objet -->"""
ROW = {"key": "senat-2025-96", "date": "2025-12-04",
       "title": "sur l'amendement n° II-559, présenté par M. Akli Mellouli, sur les crédits"}


class Client:
    def __init__(self, scrutin=SCRUTIN, amdt=AMDT):
        self.pages = {"https://www.senat.fr/scrutin-public/2025/scr2025-96.html": scrutin,
                      "https://www.senat.fr/amendements/2025-2026/138/Amdt_II-559.html": amdt}

    def get_text(self, url, feed, slug, **kw):
        return self.pages[url]


def fetch(client, row=ROW):
    reader = amendtext_fr.FranceReader(client)
    return reader.fetch(row, reader.refs(row))


class SenateTests(unittest.TestCase):
    def test_the_number_the_title_names_first(self):
        for title, want in (
                (ROW["title"], ["amendement II-559"]),
                ("sur l'amendement n° 44 rectifié bis, présenté par M. Sautarel", ["amendement 44"]),
                ("sur l'amendement n° A-4, présenté en seconde délibération", ["amendement A-4"]),
                ("sur les amendements identiques n° 571 rectifié bis, présenté par X, n° 928", ["amendement 571"]),
                ("les amendements identiques n° 399 rectifié, présenté par", ["amendement 399"]),
                ("sur le sous-amendement n° I-2300, présenté par", ["sous-amendement I-2300"]),
                ("sur l'article 3 modifié par l'amendement n° 4", []),
                ("sur la motion n° 1, présentée par", []),
                ("sur l'ensemble du projet de loi", [])):
            self.assertEqual(senat.refs_of(title), want, title)

    def test_a_votes_text(self):
        got = fetch(Client())
        self.assertEqual(got.status, "ok")
        text = got.texts[0]
        self.assertEqual(text["source_id"], "2025-2026/138/Amdt_II-559")
        self.assertEqual(text["url"], "https://www.senat.fr/amendements/2025-2026/138/Amdt_II-559.html")
        self.assertTrue(text["purpose"].startswith("Cet amendement vise à soutenir les collectivités."))
        self.assertIn("Modifier ainsi les crédits :", text["text"])

    def test_no_link_two_texts_or_another_number_is_unread(self):
        two = SCRUTIN + '<a href="/amendements/2025-2026/139/Amdt_II-559.html">other text</a>'
        for client in (Client(scrutin="<p>nothing</p>"), Client(scrutin=two),
                       Client(amdt=AMDT.replace("II-559", "II-560")),
                       Client(amdt="<strong>N° II-559</strong>")):
            self.assertEqual(fetch(client).status, "unreadable")

    def test_the_senates_amendment_votes_are_candidates(self):
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE fr_divisions (division_key, chamber, number, date, title, areas, dossier_ref)")
        conn.executemany("INSERT INTO fr_divisions VALUES (?,?,?,?,?,'[]','D')", [
            ("senat-2025-96", "senat", 96, "2025-12-04", ROW["title"]),
            ("senat-2025-97", "senat", 97, "2025-12-04", "sur l'article 3, modifié par l'amendement n° 4"),
            ("an-17-5", "an", 5, "2025-12-04", "l'amendement n° 5 de M. X à l'article 2")])
        keys = [r["key"] for r in amendtext_fr.FranceReader(None).candidates(conn)]
        self.assertEqual(sorted(keys), ["an-17-5", "senat-2025-96"])


if __name__ == "__main__":
    unittest.main()
