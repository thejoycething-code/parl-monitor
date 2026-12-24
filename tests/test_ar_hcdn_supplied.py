"""Diputados roll calls from the acta PDFs the Chamber emails us
(tools/ar_hcdn_supplied.py, 10 December 2026). Fixtures: two of the 2019
actas sent on 9 December 2026 (tests/fixtures/ar_hcdn_supplied/)."""

import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

try:
    import pypdf  # noqa: F401
    HAVE_PYPDF = True
except ImportError:  # pragma: no cover
    HAVE_PYPDF = False

import ar_hcdn_supplied as S  # noqa: E402
from src import ar_store, db  # noqa: E402

FX = os.path.join(ROOT, "tests", "fixtures", "ar_hcdn_supplied")


def acta(stem):
    with open(os.path.join(FX, stem + ".pdf"), "rb") as f:
        return S.parse_acta(S.pdf_lines(f.read()), stem)


@unittest.skipUnless(HAVE_PYPDF, "pypdf")
class ParseTests(unittest.TestCase):
    def test_header_and_every_seat(self):
        h, rows = acta("137OE08_14_R08")
        self.assertEqual((h["date"], h["time"], h["result"], h["meeting"]),
                         ("2019-11-20", "22:22", "AFIRMATIVO", "acta/14"))
        self.assertTrue(h["title"].startswith("Exp. 20-S-2019"))
        votes = {}
        for r in rows:
            votes[r["tipoVoto"]] = votes.get(r["tipoVoto"], 0) + 1
        # The acta's own totals: 137 ayes, 5 noes, 14 abstentions, 100 absent; the chair.
        self.assertEqual(votes, {"AFIRMATIVO": 137, "NEGATIVO": 5, "ABSTENCION": 14, "AUSENTE": 100,
                                 "PRESIDENTE": 1})

    def test_bloc_name_and_province_are_split(self):
        _, rows = acta("137OE08_14_R08")
        self.assertEqual(rows[0], {"diputado": "ABDALA DE MATARAZZO, Norma Amanda",
                                   "bloque": "Frente Cívico por Santiago", "distrito": "Santiago del Estero",
                                   "tipoVoto": "AFIRMATIVO"})
        horne = [r for r in rows if r["diputado"].startswith("HORNE")][0]
        self.assertEqual(horne["distrito"], "Río Negro")   # printed 'Rio Negro'
        self.assertTrue(all(r["distrito"] for r in rows if r["tipoVoto"] != "PRESIDENTE"))

    def test_the_audit_of_changed_votes_is_not_read_as_votes(self):
        _, rows = acta("137OE08_14_R08")
        # The audit lists MENNA as 'ABSTENCION' (original) then 'AFIRMATIVO'
        # (current); the roll call itself already prints the current vote.
        menna = [r for r in rows if r["diputado"].startswith("MENNA")]
        self.assertEqual([r["tipoVoto"] for r in menna], ["AFIRMATIVO"])


@unittest.skipUnless(HAVE_PYPDF, "pypdf")
class RunTests(unittest.TestCase):
    def setUp(self):
        self.conn = ar_store.ensure_schema(db.init_db(db.connect(":memory:")))
        _, rows = acta("137OE08_14_R08")
        for i, r in enumerate(rows):
            self.conn.execute("INSERT INTO ar_members (member_key, chamber, name) VALUES (?,?,?)",
                              ("dip/T{0}".format(i), "diputados", r["diputado"].upper()))
        self.dir = tempfile.mkdtemp()
        for stem in ("137OE08_14_R08", "137OE08_15_R08"):
            shutil.copy(os.path.join(FX, stem + ".pdf"), self.dir)

    def tearDown(self):
        shutil.rmtree(self.dir)

    def test_new_actas_are_stored_once(self):
        st = S.run(self.conn, self.dir, "2026-12-10", log=lambda *a: None)
        self.assertEqual((st["stored"], st["gaps"]), (2, 0))
        keys = {k for (k,) in self.conn.execute("SELECT division_key FROM ar_divisions")}
        self.assertEqual(keys, {"dip-acta-137OE08_14_R08", "dip-acta-137OE08_15_R08"})
        url, n = self.conn.execute("SELECT source_url, acta_number FROM ar_divisions "
                                   "WHERE division_key='dip-acta-137OE08_14_R08'").fetchone()
        self.assertEqual((url, n), ("https://votaciones.hcdn.gob.ar/137OE08_14_R08.pdf", 14))
        self.assertGreaterEqual(self.conn.execute("SELECT COUNT(*) FROM ar_votes WHERE "
                                                  "division_key='dip-acta-137OE08_14_R08'").fetchone()[0], 255)
        again = S.run(self.conn, self.dir, "2026-12-10", log=lambda *a: None)
        self.assertEqual((again["read"], again["stored"], again["held"]), (0, 0, 2))

    def test_an_acta_another_route_holds_is_skipped_by_number_not_by_a_near_time(self):
        # Another route stored acta 15 at 22:25 (three hours out is the same rule);
        # acta 14 at 22:22 sits 3 minutes from it and must still be stored.
        self.conn.execute("INSERT INTO ar_divisions (division_key, chamber, date, time, acta_number) "
                          "VALUES ('dip-vot-3921', 'diputados', '2019-11-21', '01:25', 15)")
        st = S.run(self.conn, self.dir, "2026-12-10", log=lambda *a: None)
        self.assertEqual((st["stored"], st["held"]), (1, 1))
        self.assertIsNotNone(self.conn.execute("SELECT 1 FROM ar_divisions WHERE "
                                               "division_key='dip-acta-137OE08_14_R08'").fetchone())


class LooseMatchTests(unittest.TestCase):
    ROSTER = {"SAND, NANCY": ["dip/1"], "BARBARO, HECTOR CACHO": ["dip/2"], "GUEVARA, FRANCISCO": ["dip/3"],
              "GUTIERREZ, CARLOS": ["dip/4"], "GUTIERREZ, RAMIRO": ["dip/5"], "GUEVARA, CRISTINA ROSALIA": ["dip/6"],
              "DEL CAO, NICOLAS": ["dip/7"], "IBAEZ, MARIA CECILIA": ["dip/8"], "CANO, JOSE MANUEL": ["dip/9"]}
    PROV = {"dip/4": "CORDOBA", "dip/5": "BUENOS AIRES"}

    def test_both_surnames_and_extra_given_names(self):
        self.assertEqual(S.loose_match("SAND GIORASI, Nancy Aracely", self.ROSTER), "SAND, NANCY")
        self.assertEqual(S.loose_match("BÁRBARO, Hector Orlando", self.ROSTER), "BARBARO, HECTOR CACHO")
        self.assertEqual(S.loose_match("GUEVARA OLIVERA, Alejandro Francisco", self.ROSTER), "GUEVARA, FRANCISCO")

    def test_two_fits_need_the_province_or_stay_unmatched(self):
        name = "GUTIÉRREZ, Carlos Ramiro"
        self.assertIsNone(S.loose_match(name, self.ROSTER))
        self.assertEqual(S.loose_match(name, self.ROSTER, province="Buenos Aires", provinces=self.PROV),
                         "GUTIERREZ, RAMIRO")

    def test_a_roster_name_that_lost_its_enye(self):
        # Data CP writes Ñ as N; the roster dropped it (24 December 2026).
        self.assertEqual(S.loose_match("DEL CANO, Nicolas", self.ROSTER), "DEL CAO, NICOLAS")
        self.assertEqual(S.loose_match("IBANEZ, Maria Cecilia", self.ROSTER), "IBAEZ, MARIA CECILIA")
        # Only an N comes out, the given name must still fit, and a surname
        # that fits as printed wins.
        self.assertIsNone(S.loose_match("DEL CANO, Hector", self.ROSTER))
        self.assertIsNone(S.loose_match("CAO, Nicolas", self.ROSTER))
        self.assertEqual(S.loose_match("CANO, Jose", self.ROSTER), "CANO, JOSE MANUEL")

    def test_no_shared_given_name_is_no_match(self):
        self.assertIsNone(S.loose_match("SAND GIORASI, Aracely", self.ROSTER))


class WeeklyStep(unittest.TestCase):
    def test_weekly_reads_the_emailed_actas_on_the_mini(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        job = open(os.path.join(root, "jobs", "ar-weekly.sh"), encoding="utf-8").read()
        self.assertIn("python3 tools/ar_hcdn_supplied.py ||", job)
        self.assertLess(job.index("ar_votaciones_ds.py"), job.index("ar_hcdn_supplied.py"))


if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(HAVE_PYPDF, "pypdf")
class OnlineLayoutTest(unittest.TestCase):
    """The 'acta_online_<id>.pdf' layout of the 2020 batch (15 Dec 2026)."""

    def test_header_and_rows(self):
        header, rows = acta("acta_online_3999")
        self.assertEqual(header["date"], "2020-07-31")
        self.assertEqual(header["time"], "23:43")
        self.assertEqual(header["meeting"], "acta/4")
        self.assertEqual(header["result"], "AFIRMATIVO")
        self.assertTrue(header["title"].startswith("Modificación sobre la ampliación de la moratoria"))
        votes = [r["tipoVoto"] for r in rows]
        self.assertEqual(votes.count("AFIRMATIVO"), 130)
        self.assertEqual(votes.count("NEGATIVO"), 121)
        self.assertEqual(votes.count("PRESIDENTE"), 1)
        self.assertEqual(rows[0]["distrito"], "Santiago del Estero")

    def test_url(self):
        self.assertEqual(S.acta_url("acta_online_3999.pdf"), "https://votaciones.hcdn.gob.ar/votacion/3999")
        self.assertEqual(S.acta_url("137OE08_12_R08.pdf"), S.ACTA_URL.format("137OE08_12_R08.pdf"))
