"""France's 14th-legislature amendments in the later archives' shape
(tools/fr_amendments_xiv.py)."""

import json
import os
import shutil
import sys
import tempfile
import unittest
import zipfile
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import amendtext_fr  # noqa: E402
from tools import fr_amendments_xiv as x  # noqa: E402


def amdt(num, text="PRJLANR5L14B1856", organe="PO644420", uid=None, sort="2014-06-16T17:00:00"):
    """As the Assemblee's document holds one (read 11 December 2026)."""
    return {"uid": uid or "AMANR5L14{0}{1}P0D1N{2}".format(
                organe.replace("PO644420", "SEA644420"), text[-5:], num),
            "identifiant": {"legislature": "14", "numero": str(num), "numRect": "1",
                            "saisine": {"refTexteLegislatif": text, "organeExamen": organe}},
            "numeroLong": "{0} (Rect)".format(num),
            "signataires": {"texteAffichable": "M.&#160;Door, rapporteur"},
            "pointeurFragmentTexte": {"division": {"titre": "Article 11"}},
            "corps": {"dispositif": "<p>Supprimer l&#8217;alin&#233;a&#160;3.</p>",
                      "exposeSommaire": "<p>Autorit&#233; parentale.</p>"},
            "seanceDiscussion": "RUANR5L14S2014IDS18290",
            "sort": {"dateSaisie": sort, "sortEnSeance": "Adopté"} if sort else None,
            "dateDepot": "2014-05-14"}


DOC = {"textesEtAmendements": {"texteleg": [
    {"refTexteLegislatif": "PRJLANR5L14B1856", "amendements": {"amendement": [
        amdt(123), amdt(123), amdt(124, sort=None), amdt(4, organe="PO59051")]}},
    {"refTexteLegislatif": "PIONANR5L14B0013", "amendements": {"amendement": amdt(7, "PIONANR5L14B0013")}},
    {"refTexteLegislatif": "PIONANR5L14B0014", "amendements": None}]}}
BILLS = {"export": {"textesLegislatifs": {"document": [
    {"uid": "PRJLANR5L14B1856", "dossierRef": "DLR5L14N33056"},
    {"uid": "PIONANR5L14B0099", "dossierRef": None}]}}}


class XivTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.out = os.path.join(self.tmp, "an14.zip")

    def test_the_seances_amendments_are_written_under_their_dossier(self):
        self.assertEqual(x.convert(DOC, BILLS, self.out), (3, 2))
        with zipfile.ZipFile(self.out) as z:
            self.assertEqual(sorted(z.namelist()), [
                "json/DLR5L14N33056/PRJLANR5L14B1856/AMANR5L14PO644420B1856P0D1N123.json",
                "json/DLR5L14N33056/PRJLANR5L14B1856/AMANR5L14PO644420B1856P0D1N124.json",
                "json/none/PIONANR5L14B0013/AMANR5L14PO644420B0013P0D1N7.json"])

    def test_the_reader_finds_a_votes_text_in_it(self):
        x.convert(DOC, BILLS, self.out)
        with mock.patch.object(amendtext_fr, "PAST_DIR", self.tmp):
            got = amendtext_fr.FranceReader(None).fetch(
                {"key": "an-14-819", "date": "2014-06-16", "dossier_ref": "DLR5L14N33056",
                 "title": "l'amendement n° 123 et les amendements identiques, à l'article 11 de la "
                          "proposition de loi relative à l'autorité parentale"}, ["amendement 123"])
        self.assertEqual(got.status, "ok")
        self.assertIn("Supprimer l’alinéa 3.", json.dumps(got.texts, ensure_ascii=False))
        self.assertIn("/dyn/14/amendements/1856/AN/123", json.dumps(got.texts))

    def test_anothers_amendment_is_not_the_votes(self):
        x.convert(DOC, BILLS, self.out)
        with mock.patch.object(amendtext_fr, "PAST_DIR", self.tmp):
            got = amendtext_fr.FranceReader(None).fetch(
                {"key": "an-14-819", "date": "2014-06-16", "dossier_ref": "DLR5L14N33056",
                 "title": "l'amendement n° 123 de M. Sermier à l'article 11 de la loi"}, ["amendement 123"])
        self.assertEqual(got.status, "unreadable")

    def test_whether_the_named_author_is_the_amendments(self):
        for title, authors, want in (
                ("l'amendement n° 78 de M. Fromentin  et les amendements identiques à l'article 12",
                 "M. Fromantin, M. Vercamer", True),
                ("l'amendement n° 372 de Mme Laure de la Raudière à l'article 19 ter", "Mme de La Raudière", True),
                ("l'amendement n°1 du Gouvernement à l'article 8", "M. Guaino", False),
                ("l'amendement n° 239 du Gouvernement à l'article 22", "le Gouvernement", True),
                ("l'amendement n° 9 rectifié de M. Sermier et les amendements", "Mme Berthelot, M. Lurel", False),
                ("les amendements de suppression n° 39 de M. Goujon, n° 218 de M. Accoyer", "M. Goujon, M. Door", True),
                ("l'amendement n° 927 de la commission du développement durable et l'amendement identique",
                 "Mme Gaillard, rapporteure au nom de la commission du développement durable", True),
                ("les amendements de suppression à l'article 2 de la loi", "M. Door", None),
                ("l'amendement n° 123 et les amendements identiques158, 419, à l'article 11", "M. Door", None)):
            self.assertEqual(amendtext_fr.author_agrees(title, authors), want, title)

    def test_the_command(self):
        a, b = os.path.join(self.tmp, "a.zip"), os.path.join(self.tmp, "b.zip")
        for path, doc in ((a, DOC), (b, BILLS)):
            with zipfile.ZipFile(path, "w") as z:
                z.writestr("d.json", json.dumps(doc))
        self.assertEqual(x.main([a, b, self.out]), 0)
        self.assertTrue(os.path.exists(self.out))


if __name__ == "__main__":
    unittest.main()
