"""Panama's speeches, from Legispan's actas (tools/pa_chamber.py)."""

import json
import os
import sys
import unittest
from types import SimpleNamespace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import pa_chamber as pc  # noqa: E402
from src import chamber_store as cs, db, pa_store  # noqa: E402

# Cut from the actas of 18 February 2021 and 28 August 2024, the words on our
# ground added.
ACTA = """
 1. Segundo Debate al Proyecto de Ley 95, Que crea el patronato.
\u2014TITO RODR\u00cdGUEZ MENA, PRESIDENTE
Tiene la palabra el diputado Manolo Ruiz, que hablar\u00e1 del aborto.

\u2014H.D. MANOLO RUIZ CASTILLO
Gracias,  Presidente,  colegas. Estamos en contra del aborto

13

Acta de la sesi\u00f3n ordinaria
Correspondiente al 18 de febrero de 2021

y de la eutanasia.

\u2014 esto es un inciso, no un orador
Muchas gracias.
\u2014S.E. FELIPE CHAPMAN, MINISTRO DE ECONOM\u00cdA Y
FINANZAS DE LA REP\u00daBLICA
El aborto no est\u00e1 en el presupuesto.
\u2014SECRET ARIO GENERAL
Treinta y siete (37) votos a favor del aborto.
"""


class TextTests(unittest.TestCase):
    def test_contributions(self):
        said = pc.contributions(ACTA)
        self.assertEqual([t["role"] for t in said], ["chair", "member", "minister", "chair"])
        self.assertEqual(said[1]["name"], "Manolo Ruiz Castillo")
        self.assertEqual(said[1]["text"], "Gracias, Presidente, colegas. Estamos en contra del aborto y de la "
                                          "eutanasia.\n\u2014 esto es un inciso, no un orador Muchas gracias.")
        self.assertEqual((said[2]["name"], said[2]["office"]),
                         ("Felipe Chapman", "ministro de econom\u00eda y finanzas de la rep\u00fablica"))
        self.assertEqual(said[2]["text"], "El aborto no est\u00e1 en el presupuesto.")

    def test_speakers(self):
        for who, want in (
                ("H.D. JHONATHAN VEGA, COMISIONADO", ("Jhonathan Vega", "", "member")),
                ("H. D JUAN DIEGO VASQUEZ", ("Juan Diego Vasquez", "", "member")),
                ("HD. SHIRLEY DE LA ROSA", ("Shirley de la Rosa", "", "member")),
                ("DR. RICAURTE V\u00c1SQUEZ, ADMINISTRADOR", ("Ricaurte V\u00e1squez", "administrador", "guest")),
                ("LUIS F\u00c1BREGA, MAGISTRADO PRESIDENTE DE LA CORTE",
                 ("Luis F\u00e1brega", "magistrado presidente de la corte", "guest")),
                ("H.D. ARIEL VALLARINO, PRESIDENTE", (None, None, "chair")),
                ("PRESDIENTE", (None, None, "chair")),
                ("DANACASTA\u00d1EDAPRESIDENTA", (None, None, "chair")),
                ("LICDA. LILIBETH OSPINO, RELATORA", (None, None, "chair")),
                ("LIC. JOSE E, SUBSECRETARIO GENERAL", (None, None, "chair"))):
            self.assertEqual(pc.speaker(who), want, who)


class RunTests(unittest.TestCase):
    def setUp(self):
        self.conn = db.init_db(db.connect(":memory:"))
        pa_store.ensure_schema(self.conn)
        for i, name, party in ((1, "MANOLO RUIZ CASTILLO", "MOLIRENA"), (2, "ANA RUIZ DE LE\u00d3N", "PRD"),
                               (3, "ANA MAR\u00cdA RUIZ", "PAN")):
            self.conn.execute("INSERT INTO pa_members (member_id, name, party) VALUES (?,?,?)", (i, name, party))

    def test_who_spoke_is_never_guessed(self):
        roll = pc.roll(self.conn)
        self.assertEqual(pc.resolve("Manolo Ruiz", "2024-08-28", roll)[:2], (1, "MOLIRENA"))
        self.assertIsNone(pc.resolve("Ana Ruiz", "2024-08-28", roll))           # two fit
        self.assertIsNone(pc.resolve("Ruiz", "2024-08-28", roll))
        self.assertIsNone(pc.resolve("Manolo Ruiz", "2021-02-18", roll))        # no roster for that term

    def test_a_roster_name_shorter_than_the_actas(self):
        roll = [(i, "P", pc.words(n)) for i, n in enumerate(("LUIS EDUARDO CAMACHO", "JORGE ISSAC BLOISE IGLESIAS",
                                                             "BENICIO ROBINSON"))]
        for said, who in (("Luis Eduardo Camacho Castro", 0), ("Jorge Isaac Bloise Iglesias", 1),
                          ("Benicio Robinson Grajales", 2)):
            self.assertEqual(pc.resolve(said, "2025-01-10", roll)[0], who)
        self.assertIsNone(pc.resolve("Benicio Enisio Robinson González", "2025-01-10", roll))   # somebody else
        self.assertIsNone(pc.resolve("Luis Ernesto Camacho Castro", "2025-01-10", roll))

    def run_window(self, since, until=None):
        """Sixty plenary actas a month apart from December 2026 down, one committee acta."""
        dates = ["{0}-{1:02d}-18".format(2026 - i // 12, 12 - i % 12) for i in range(60)]
        pages = []

        def row(kind, i, date):
            return {"original": {"id": kind[:1] + str(i), "type": kind, "title": "t", "publishedAt": date + "T00",
                                 "recordUrl": "http://x/%d.pdf" % i, "content": ACTA + " " * 1000,
                                 "Commission": {"commission": "SALUD"} if kind == "COMMISSION" else None}}

        class Client:
            def get_json(self, url, *a, **k):
                page, limit = (int(url.split(p)[1].split("&")[0]) for p in ("page=", "limit="))
                kind = url.split("type=")[1]
                rows = [row(kind, i, d) for i, d in enumerate(dates if kind == "PLENARY" else dates[:1])]
                if limit > 1:
                    pages.append((kind, page))
                return {"data": rows[(page - 1) * limit:page * limit], "count": len(rows)}
        run = cs.Run("pa", self.conn, Client(), "2026-12-13", since,
                     SimpleNamespace(exhausted=lambda: False), cs.load_taxonomies("pa"), log=lambda *_: None)
        run.until = until
        pc.speeches(run)
        return pages, run

    def test_the_party_of_a_deputy_of_2009_to_2024(self):
        former = pc.former_deputies()
        self.assertEqual(pc.former_party("Zulay Rodríguez Lu", "2021-02-18", former), "Partido Revolucionario Democrático")
        self.assertEqual(pc.former_party("Hernán Delgado", "2010-02-18", former), "Partido Vanguardia Moral de la Patria")
        self.assertEqual(pc.former_party("Gabriel Silva", "2021-02-18", former), "Libre Postulación")
        self.assertIsNone(pc.former_party("Gabriel Silva", "2025-02-18", former))
        for scanned, party in (("Rogello Paredes", "Partido Revolucionario Democrático"), ("Leandroávila", "Partido Revolucionario Democrático"),
                               ("Adolfo V Al Derrama", "Partido Panameñista")):
            self.assertEqual(pc.former_party(scanned, "2010-08-18", former), party)
        self.assertIsNone(pc.former_party("Rogelio Pineda", "2010-08-18", former))
        self.assertIsNone(pc.former_party("Dan", "2010-08-18", former))
        self.assertEqual(pc.former_party("Marylín E. Vallarino B", "2020-10-13", former), "Partido Cambio Democrático")
        self.assertEqual(pc.former_party("Arquimirio Chocho", "2021-10-13", former), "Partido Revolucionario Democrático")
        self.assertEqual(pc.former_party("Melchor Herrera", "2021-02-18", former), "Partido Revolucionario Democrático/Molirena")
        self.assertIsNone(pc.former_party("Rodríguez", "2021-02-18", former))

    def test_a_substitute_of_this_term_has_their_deputys_party(self):
        self.conn.execute("UPDATE pa_members SET substitutes='Ortega De León, Ariel Augusto' WHERE member_id=1")
        subs = pc.substitutes(self.conn)
        self.assertEqual(pc.former_party("Ariel Ortega de León", "2025-09-17", subs), "MOLIRENA")
        self.assertIsNone(pc.former_party("Ariel Ortega de León", "2021-09-17", subs))
        self.assertIsNone(pc.former_party("Luis Ortega", "2025-09-17", subs))
        self.assertEqual(pc.former_party("Miguel Campos Lima", "2025-03-11", subs), "Libre Postulación")     # the roster's Miguel Ángel Campos
        self.assertEqual(pc.former_party("Jorge Iván Arrocha", "2015-01-22", pc.former_deputies()), "Partido Panameñista")

    def test_a_slip_in_this_terms_name_is_put_right(self):
        people = [(1, "A", pc.words("ISAAC MOSQUERA RIVAS")), (2, "B", pc.words("BENICIO ROBINSON")),
                  (3, "C", pc.words("MARTA ROJAS")), (4, "D", pc.words("MARIA ROJAS"))]
        self.assertEqual(pc.resolve(pc.respell("Isaac Mosauera", people), "2025-02-18", people)[0], 1)
        self.assertEqual(pc.respell("Benicio Robinson", people), "Benicio Robinson")
        self.assertEqual(pc.respell("Marya Rojas", people), "Marya Rojas")      # two are as like

    def test_a_past_period_starts_on_its_own_page(self):
        pages, run = self.run_window("2022-06-01", "2024-06-30")
        self.assertEqual([p for k, p in pages if k == "PLENARY"], [2, 3])
        dates = [r[0] for r in self.conn.execute("SELECT date FROM pa_record_reads ORDER BY date")]
        self.assertEqual((dates[0], dates[-1], len(dates)), ("2022-06-18", "2024-06-18", 25))
        self.assertEqual(run.gaps, 0)

    def test_a_weekly_run_and_what_it_stores(self):
        self.run_window("2026-11-22")
        rows = self.conn.execute("SELECT speaker, party, debate, role, areas FROM pa_speeches ORDER BY debate, speaker"
                                 ).fetchall()
        self.assertEqual([tuple(r[:4]) for r in rows[:2]], [
            ("Felipe Chapman, ministro de econom\u00eda y finanzas de la rep\u00fablica", None,
             "Comisi\u00f3n de Salud", "minister"),
            ("Manolo Ruiz Castillo", "MOLIRENA", "Comisi\u00f3n de Salud", "member")])
        self.assertIn(1, json.loads(rows[1][4]))
        self.assertEqual(len(rows), 4)
        before = self.conn.execute("SELECT COUNT(*) FROM pa_record_reads").fetchone()[0]
        self.run_window("2026-11-22")                               # looks 45 days under the newest it holds
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM pa_record_reads").fetchone()[0], before + 1)


if __name__ == "__main__":
    unittest.main()
