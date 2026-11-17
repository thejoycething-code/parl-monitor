"""The Dominican Chamber's modificaciones read from the sitting's acta
(src/amendtext_do.py, 20 October 2026). Fixture: an extract of acta 12 of
26 September 2024 (SIL documento 217645, session 133355), pypdf text, from
the Secretaría's reading to vote 005. No network."""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import amendtext  # noqa: E402
from src import amendtext_do as d  # noqa: E402
from src import db  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "amendtext", "do-acta-217645-extract.txt")
ACTA = open(FIX, encoding="utf-8").read()
LISTING = {"results": [
    {"id": 221795, "documento": "Votaciones verificadas sesión 12 del jueves 26 de septiembre de 2024"},
    {"id": 217645, "documento": "Acta 12 del jueves 26 de septiembre de 2024", "tagKey": 133355}]}
MOTION = ("Sometidas a votación las modificaciones, leídas por Secretaría, propuestas por los diputados "
          "Dharuelly Leany D´Aza Caraballo, Pedro Antonio Martínez Moronta y Amado Antonio Díaz Jiménez")


class FakeClient:
    def __init__(self, listing=LISTING):
        self.listing, self.asked = listing, []

    def get_json(self, url, feed, slug, **kw):
        self.asked.append(url)
        return self.listing

    def get_bytes(self, url, feed, slug, **kw):
        self.asked.append(url)
        return b"%PDF-1.6 fake"


def row(**kw):
    r = {"key": "cd/20275", "session_id": 133355, "number": "002", "date": "2024-09-26",
         "motion": MOTION, "yes": 131, "no": 0, "areas": "[]"}
    r.update(kw)
    return r


class ParseTests(unittest.TestCase):
    def test_votes_and_their_modifications(self):
        got = d.votes(ACTA)
        self.assertEqual([v["number"] for v in got], ["002", "003", "004", "005"])
        v = got[0]
        self.assertEqual((v["result"], v["yes"], v["no"]), ("APROBADAS", 131, 0))
        self.assertEqual([a["proposer"] for a in v["amendments"]],
                         ["Dharuelly Leany D´Aza Caraballo", "Pedro Antonio Martínez Moronta",
                          "Amado Antonio Díaz Jiménez"])
        self.assertIn("Fideicomiso RD-Vial", v["amendments"][2]["text"])
        self.assertEqual(got[1]["amendments"], [])          # the reports' vote reads nothing new

    def test_acta_doc(self):
        self.assertEqual(d.acta_doc(LISTING), 217645)
        self.assertIsNone(d.acta_doc({"results": LISTING["results"][:1]}))

    def test_candidates(self):
        self.assertTrue(d.CANDIDATE.search(MOTION))
        self.assertTrue(d.CANDIDATE.search("Sometida a votación la propuesta de modificación presentada por el "
                                           "diputado Manuel de Jesús Núñez Guerrero, que dice:"))
        self.assertFalse(d.CANDIDATE.search("Sometido a votación el cuadragésimo primer grupo de proyectos de "
                                            "resoluciones internas, con sus informes y sus modificaciones."))
        self.assertTrue(d.SENATE.search("el proyecto de ley, con las modificaciones introducidas por el Senado"))


# Abridged from acta 232703 (25 June 2025) and acta 230942 (28 May 2025): the
# readings made earlier in the sitting for two groups of resolutions, a vote
# taken again after a void one, and a single modification quoted in single
# quotes with a word pypdf split ("que di ce").
LATER = """se dio lectura a las modificaciones del trigésimo noveno grupo de resoluciones internas.
ENMIENDAS PRESENTADAS:
• Corregir la puntuación del trigésimo noveno grupo.
Proponente de la enmienda: Diputado José Manuel Caraballo Gómez.
Lectura de las modificaciones del cuadragésimo grupo de resoluciones internas.
ENMIENDAS PRESENTADAS:
• Aplicar el Manual de Técnica Legislativa al cuadragésimo grupo.
Proponente de la enmienda: Diputado José Manuel Caraballo Gómez.
Votación 001
El diputado presidente propuso y sometió a votación el orden del día:
APROBADO. 100 DIPUTADOS A FAVOR DE 100
PRESENTES PARA ESTA VOTACIÓN.
Se leyó más temprano por Secretaría.
Votación 002
Sometidas a votación las modi ficaciones propuestas por el
diputado José Manuel Caraballo Gómez, a los informes y a los proyectos del trigésimo noveno grupo
de proyectos de resoluciones internas, resultó: VOTACIÓN NO
VÁLIDA. 86 VOTOS EMITIDOS.
Votación 003
Sometidas a votación, por segunda vez, las modificaciones propuestas por el
diputado José Manuel Caraballo Gómez, a los informes y a los proyectos del trigésimo noveno grupo,
resultó: APROBADO. 113 DIPUTADOS A FAVOR DE 113 PRESENTES PARA ESTA VOTACIÓN.
Votación 004
Sometidas a votación las modificaciones propuestas por el diputado José Manuel Caraballo Gómez,
a los informes y proyectos del cuadragésimo grupo de proyectos de resoluciones internas, resultó: APROBADO.
114 DIPUTADOS A FAVOR DE 114 PRESENTES PARA ESTA VOTACIÓN.
Votación 005
Sometida a vota ción la mo dificación propuesta por las diputadas Ángela Pérez, que di ce: ‘Modificar
el artículo 3 para agregar in fine “el Hospital Regional Taiwán conserva su mismo nombre”’: VOTACIÓN NO
VÁLIDA. 90 VOTOS EMITIDOS.
"""


class EarlierReadingTests(unittest.TestCase):
    def test_patterns(self):
        v = {x["number"]: x for x in d.votes(LATER)}
        self.assertIn("trigésimo noveno grupo", v["002"]["amendments"][0]["text"])
        self.assertEqual(v["003"]["amendments"], v["002"]["amendments"])      # taken again
        self.assertIn("cuadragésimo grupo", v["004"]["amendments"][0]["text"])
        self.assertEqual(v["004"]["yes"], 114)
        self.assertTrue(v["005"]["quoted"].startswith("Modificar el artículo 3"))
        # The readings sit before vote 001 (the agenda), which is no candidate.
        self.assertFalse(d.CANDIDATE.search(v["001"]["motion"]))

    def test_agenda_modifications_are_not_candidates(self):
        self.assertTrue(d.AGENDA.search("Sometida a votación la propuesta de modificación al orden del día"))


SAMPLES = os.path.join(ROOT, "tests", "fixtures", "do", "amendtext")


def sample(name):
    with open(os.path.join(SAMPLES, name), encoding="utf-8") as handle:
        return handle.read()


class ReadingsByProposerTests(unittest.TestCase):
    """15 November 2026: 24 votes read 'no modification text before it'
    (fixtures from the Mini, tests/fixtures/do/amendtext/README.txt)."""

    def test_a_list_read_together_and_voted_last_first(self):
        # Acta 234209, 18 July 2025: seven modifications read in one go
        # ("Proponentes de la enmienda", plural and over two lines), then
        # voted "al revés", one vote per proposer or pair of proposers.
        v = {x["number"]: x for x in d.votes(sample("acta-133434-234209.txt"))}
        first = lambda n: v[n]["amendments"][0]["text"]                  # noqa: E731
        self.assertIn("Corregir la puntuación", first("008"))            # Pacheco, the last read
        self.assertIn("Abogado general de la administración", first("009"))   # Cedeño and Wessin
        self.assertIn("Artículo 101", first("010"))                      # Genao and Pacheco, second
        self.assertIn("diez días", first("011"))                         # Pacheco, first
        self.assertIn("Sesión de control", first("012"))                 # Genao and Pacheco, first
        self.assertIn("acusación de juicio político", first("014"))      # Genao alone
        self.assertEqual(v["007"]["amendments"], [])                     # Abreu's, quoted in the motion
        self.assertTrue(v["007"]["quoted"].startswith("Agregar en el"))
        self.assertTrue(all(len(v[n]["amendments"]) == 1 for n in ("008", "009", "010", "011", "012", "014")))

    def test_a_tally_with_split_digits(self):
        v = {x["number"]: x for x in d.votes(sample("acta-133434-234209.txt"))}
        self.assertEqual((v["014"]["yes"], v["014"]["no"], v["014"]["present"]), (124, 0, 124))   # "1 24"
        self.assertEqual(v["010"]["yes"], 111)                           # "PRE SENTES"

    def test_names(self):
        self.assertEqual(d.motion_names("Sometida a votación la propuesta de modificación presen tada por el "
                                        "diputado preside nte Alfredo Pacheco Osoria, leída por Secretaría"),
                         ("alfredopachecoosoria",))
        self.assertEqual(d.motion_names(MOTION), ("amadoantoniodiazjimenez", "dharuellyleanydazacaraballo",
                                                  "pedroantoniomartinezmoronta"))
        self.assertEqual(d.names_of("D iputados Rogelio Alfonso Genao  Lanza y\nAlfredo Pacheco Osoria"),
                         ("alfredopachecoosoria", "rogelioalfonsogenaolanza"))

    def test_a_group_vote_takes_its_groups_readings(self):
        v = {x["number"]: x for x in d.votes(sample("acta-133415-231834-extract.txt"))}
        self.assertEqual([a["proposer"] for a in v["005"]["amendments"]],
                         ["Eduviges María Bautista Gomera", "Francisco Rodolfo Villegas Pérez"])
        # The 35th group's readings were made the day before: not in this acta.
        self.assertEqual(v["002"]["amendments"], [])


class QuotedTests(unittest.TestCase):
    """Acta 235211 (Código Penal, 30 July 2025), excerpts."""

    def setUp(self):
        self.v = {}
        for x in d.votes(sample("acta-133445-235211-excerpts.txt")):
            self.v.setdefault(x["number"], x)

    def test_the_words_straight_after_the_name(self):
        self.assertTrue(self.v["009"]["quoted"].startswith("Artículo 251"))

    def test_split_que_dice(self):
        self.assertTrue([x for x in d.votes(sample("acta-133445-235211-excerpts.txt"))
                         if x["number"] == "016" and x["yes"] == 142][0]["quoted"].startswith("Agregar un artículo"))

    def test_read_by_the_president(self):
        self.assertTrue(self.v["010"]["quoted"].endswith("artículos 41 y 42 de este Código"))
        self.assertIn("Kinsberly Taveras", self.v["017"]["quoted"])
        self.assertEqual(self.v["017"]["result"], "VOTACIÓN NO VÁLIDA")


class FetchTests(unittest.TestCase):
    def setUp(self):
        self._pdf = d.pdf_pages_text
        d.pdf_pages_text = lambda data: ACTA

    def tearDown(self):
        d.pdf_pages_text = self._pdf

    def test_fetch(self):
        r = d.DominicanReader(FakeClient())
        got = r.fetch(row(), r.refs(row()))
        self.assertEqual(got.status, "ok")
        self.assertEqual(len(got.texts), 3)
        self.assertEqual(got.texts[0]["source_id"], "do-acta:217645#002/1")
        self.assertTrue(got.texts[0]["url"].endswith("documentoId=217645"))
        self.assertIn("acta 217645", got.refs)
        # One acta per session, read once for its several votes.
        r.fetch(row(key="cd/x", number="003"), r.refs(row()))
        self.assertEqual(len(r.client.asked), 2)

    def test_a_tally_mismatch_is_a_gap(self):
        r = d.DominicanReader(FakeClient())
        got = r.fetch(row(yes=99), r.refs(row()))
        self.assertEqual(got.status, "unreadable")
        self.assertIn("prints 131-0, the SIL 99-0", got.reason)

    def test_a_tally_a_vote_or_two_apart_is_the_same_vote(self):
        r = d.DominicanReader(FakeClient())
        self.assertEqual(r.fetch(row(yes=129), r.refs(row())).status, "ok")          # acta 131-0
        self.assertEqual(r.fetch(row(yes=128), r.refs(row())).status, "unreadable")

    def test_no_acta_yet(self):
        r = d.DominicanReader(FakeClient({"results": []}))
        got = r.fetch(row(), r.refs(row()))
        self.assertEqual(got.status, "unreadable")
        self.assertIn("no acta published yet", got.reason)

    def test_a_vote_with_nothing_read_before_it_is_a_gap(self):
        r = d.DominicanReader(FakeClient())
        got = r.fetch(row(number="003", yes=129), r.refs(row()))
        self.assertEqual(got.status, "unreadable")


    def test_a_past_period_vote_asks_its_own_period(self):
        # 13 November 2026: every request asked periodoId=2761; the
        # 2020-2024 votes need 2760.
        r = d.DominicanReader(FakeClient())
        r.fetch(row(period="2020-2024"), r.refs(row()))
        self.assertTrue(r.client.asked[0].endswith("periodoId=2760"))
        r2 = d.DominicanReader(FakeClient())
        r2.fetch(row(), r2.refs(row()))
        self.assertTrue(r2.client.asked[0].endswith("periodoId=2761"))


class StoreTests(unittest.TestCase):
    def test_candidates_carry_the_session_period(self):
        conn = db.init_db(db.connect(":memory:"))
        conn.execute("INSERT INTO do_divisions (division_key, session_id, number, date, motion, yes, no) "
                     "VALUES (?,?,?,?,?,?,?)", ("cd/1", 99, "002", "2022-03-01", MOTION, 100, 0))
        conn.execute("INSERT INTO do_sessions (session_id, period) VALUES (99, '2020-2024')")
        got = d.DominicanReader(None).candidates(conn)
        self.assertEqual(got[0]["period"], "2020-2024")

    def test_candidates_from_the_store(self):
        conn = db.init_db(db.connect(":memory:"))
        ins = "INSERT INTO do_divisions (division_key, session_id, number, date, motion, yes, no) VALUES (?,?,?,?,?,?,?)"
        conn.execute(ins, ("cd/20275", 133355, "002", "2024-09-26", MOTION, 131, 0))
        conn.execute(ins, ("cd/21191", 133424, "005", "2025-07-02", "Sometido a votación el grupo, con sus "
                           "informes y sus modificaciones.", 120, 0))
        conn.execute(ins, ("cd/21173", 133422, "003", "2025-07-01", "Sometido a votación el proyecto de ley, "
                           "con las modificaciones introducidas por el Senado de la República", 120, 0))
        got = d.DominicanReader(None).candidates(conn)
        self.assertEqual([g["key"] for g in got], ["cd/20275"])

    def test_registered(self):
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import amendment_text
        self.assertIn("do", amendment_text.COUNTRIES)


FIX2 = os.path.join(ROOT, "tests", "fixtures", "do", "amendtext2")


def fix2(name):
    with open(os.path.join(FIX2, name), encoding="utf-8") as f:
        return f.read()


class RoundTwoTests(unittest.TestCase):
    """The unreadable kinds of 17 November 2026 (tests/fixtures/do/amendtext2/README.txt)."""

    def test_a_reading_without_the_enmienda_heading(self):
        got = {v["number"]: v for v in d.votes(fix2("acta-134507-254217.txt"))}
        self.assertEqual([a["proposer"] for a in got["010"]["amendments"]], ["Fanny Selinés Méndez Simonó"])
        self.assertIn("Corregir los dispositivos", got["010"]["amendments"][0]["text"])
        self.assertEqual([a["proposer"] for a in got["015"]["amendments"]], ["Julio Emil Durán Rodríguez"])
        self.assertEqual((got["015"]["yes"], got["015"]["no"]), (117, 0))

    def test_show_of_hands_votes(self):
        got = {v["number"]: v for v in d.votes(fix2("acta-130996-123453.txt"))}
        self.assertEqual(sorted(got), ["033", "034", "035", "036"])     # not the contents page
        v = got["034"]
        self.assertEqual((v["result"], v["yes"], v["no"]), ("APROBADO", None, None))
        self.assertTrue(v["quoted"].startswith("para agregar en la parte in fine"))
        self.assertIn("matrimonio será nulo", v["quoted"])
        self.assertIsNone(got["033"]["quoted"])          # a procedural vote reads nothing

    def test_a_minute_when_no_acta_is_listed(self):
        for sid in (132174, 133354):
            listing = json.loads(fix2("documentos-{0}.json".format(sid)))
            minute = [r["id"] for r in listing["results"] if r["documento"].lower().startswith("minuta")]
            self.assertEqual(d.acta_doc(listing), minute[0])
        self.assertIsNone(d.acta_doc(json.loads(fix2("documentos-133492.json"))))   # only Debates


if __name__ == "__main__":
    unittest.main()
