"""Chile: the resolution or agreement a Cámara vote puts, from the BCN's
session diaries (src/amendtext_cl.py).

The bindings below are trimmed from datos.bcn.cl's SPARQL answers for the
sittings of 3 June 2025 and 8 July 2026 (captured 20 October 2026): a
resolution's section with its subsections (a speech for, a speech against)
repeating the parent's title, and the reading of its title filed as a
separate annotated resource of the diary.
"""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import amendtext_cl as cl  # noqa: E402

D = "http://datos.bcn.cl/recurso/cl/documento/707588"
TITLE = "REFORMA DEL SISTEMA ELECTORAL SOBRE DIPUTADOS ELECTOS (Solicitud de resolución N° 1.444)"
READING = ("El señor RIVAS (Vicepresidente).- El señor Prosecretario dará lectura al título de la solicitud de "
           "resolución N°1.444. El señor ROJAS (Prosecretario).- La solicitud de resolución N° 1.444, del diputado "
           "señor Enrique Lee , solicita a su excelencia el Presidente de la República que presente un proyecto de "
           "ley para reformar el actual sistema electoral. El señor RIVAS (Vicepresidente).- Para apoyar esta "
           "solicitud de resolución, tiene la palabra el diputado Miguel Ángel Calisto .")


def b(**kw):
    return {k: {"value": v} for k, v in kw.items()}


BINDINGS = [
    b(d=D, sec=D + "/seccion/akn707588-po1-ds104", title=TITLE, child=D + "/seccion/akn707588-po1-ds104-ds106",
      val="El señor CALISTO.- Señor Presidente, lo que plantea el diputado Lee ..."),
    b(d=D, sec=D + "/seccion/akn707588-po1-ds104", title=TITLE, child=D + "/seccion/akn707588-po1-ds104-ds108",
      val="La señora MORALES (doña Javiera).- Señora Presidenta, en contra ..."),
    b(d=D, sec=D + "/seccion/akn707588-po1-ds104-ds105", title=TITLE),
    b(d=D, sec=D + "/seccion/akn707588-po1-ds110", title="SUBSIDIOS HABITACIONALES (solicitud de resolución N° 1.445)",
      child=D + "/seccion/akn707588-po1-ds110-ds114",
      val="El señor KAISER.- Señor Presidente, como persona no gestante, estoy en contra ..."),
    b(d=D, rv=READING),
    b(d=D, rv="El señor ROJAS (Prosecretario).- Solicitud de resolución N° 1.447, de la diputada señora Ana Pérez, "
              "en virtud de la cual se solicita al Presidente de la República un plan contra la trata de personas."),
]


class ChileReaderTests(unittest.TestCase):
    def test_refs(self):
        row = {"chamber": "camara", "kind": "Proyecto de Resolución", "date": "2025-06-03 12:01:00",
               "description": "Proyecto de Resolución N° 1444"}
        self.assertEqual(cl.refs_of(row), ["camara", "2025-06-03", "resolucion", "1444"])
        self.assertEqual(cl.refs_of(dict(row, kind="Proyecto de Acuerdo", description="Proyecto de Acuerdo N° 20"))[2:],
                         ["acuerdo", "20"])
        self.assertEqual(cl.refs_of(dict(row, kind="Otros", description="1-Otros")), [])
        self.assertEqual(cl.refs_of(dict(row, chamber="senado")), [])

    def test_sections_top_level_only_in_document_order(self):
        secs = cl.sections(BINDINGS)
        self.assertEqual(sorted(secs), [("resolucion", 1444), ("resolucion", 1445)])
        s = secs[("resolucion", 1444)]
        self.assertEqual(len(s), 1)
        self.assertTrue(s[0]["uri"].endswith("ds104"))
        self.assertLess(s[0]["text"].index("CALISTO"), s[0]["text"].index("MORALES"))

    def test_purpose_is_the_reading_not_the_speeches(self):
        p = cl.purpose_of(READING, "resolucion", 1444)
        self.assertTrue(p.startswith("solicitud de resolución N° 1.444: solicita a su excelencia"), p)
        self.assertNotIn("Enrique Lee", p)
        self.assertIn("reformar el actual sistema electoral", p)
        self.assertNotIn("Calisto", p)
        self.assertEqual(cl.purpose_of(READING, "resolucion", 1445), "")
        self.assertEqual(cl.purpose_of(READING, "acuerdo", 1444), "")

    def test_mask_takes_out_the_committee_name(self):
        m = cl.mask("aprobado en la Comisión de Gobierno Interior, Nacionalidad, Ciudadanía y Regionalización, que")
        self.assertNotIn("Nacionalidad", m)
        self.assertIn("Comision de Gobierno Interior", m)

    def test_heading(self):
        self.assertEqual(cl.heading(TITLE), "REFORMA DEL SISTEMA ELECTORAL SOBRE DIPUTADOS ELECTOS")

    def test_fetch(self):
        class Client:
            def __init__(self):
                self.asked = []

            def get_json(self, url, feed=None, slug=None, **kw):
                self.asked.append(url)
                if "bcn-diaries" == slug:
                    return {"results": {"bindings": [b(d=D, date="2025-06-03"), b(d=D, date="2026-07-21")]}}
                return {"results": {"bindings": BINDINGS}}

        r = cl.ChileReader(Client())
        row = {"chamber": "camara", "kind": "Proyecto de Resolución", "date": "2025-06-03",
               "description": "Proyecto de Resolución N° 1444"}
        lk = r.fetch(row, r.refs(row))
        self.assertEqual(lk.status, "ok")
        self.assertIn("reformar el actual sistema electoral", lk.texts[0]["purpose"])
        # the heading stands in when no reading of the number is found
        row1445 = dict(row, description="Proyecto de Resolución N° 1445")
        lk = r.fetch(row1445, r.refs(row1445))
        self.assertEqual(lk.texts[0]["purpose"], "SUBSIDIOS HABITACIONALES")
        # one SPARQL query for the day, one for the diaries
        self.assertEqual(len(r.client.asked), 2)
        # a number with no section that day is a gap
        gone = dict(row, description="Proyecto de Resolución N° 1446")
        self.assertIn("0 section(s)", r.fetch(gone, r.refs(gone)).gap)
        # an item with no section of its own: its reading, by number
        alone = dict(row, description="Proyecto de Resolución N° 1447")
        lk = r.fetch(alone, r.refs(alone))
        self.assertEqual(lk.status, "ok")
        self.assertIn("trata de personas", lk.texts[0]["purpose"])
        # after the BCN's latest diary: not yet published, not a gap
        late = dict(row, date="2026-10-07")
        self.assertEqual(r.fetch(late, r.refs(late)).status, "none")
        # a day the BCN has passed with no diary: a gap
        missing = dict(row, date="2025-06-04")
        self.assertIn("no Cámara session diary", r.fetch(missing, r.refs(missing)).gap)


if __name__ == "__main__":
    unittest.main()
