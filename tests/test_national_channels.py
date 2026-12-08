"""The Senado, the Câmara dos Deputados and the Sénat by name from their own YouTube channels (6 December 2026).
The caption lines are those heard on the Mini that day in each chamber's sitting."""

import datetime
import re
import unittest

from src import es_youtube as yt
from src import file_clips as fc


def heard(text, start=0.0, step=0.4):
    return [(round(start + k * step, 2), w) for k, w in enumerate(text.split())]


class Routing(unittest.TestCase):
    def test_named(self):
        self.assertEqual("es-senado", fc.named_country("clip Hernando García in the Spanish Senate on 30 September"))
        self.assertEqual("fr-senat", fc.named_country("clip Xavier Iacovelli in the French Senate on 2 December"))
        self.assertEqual("fr-senat", fc.named_country("clip Xavier Iacovelli au Sénat le 2 décembre"))
        self.assertEqual("br", fc.named_country("clip Soraia Santos in Brazil's Câmara dos Deputados on 3 December"))
        self.assertEqual("br-senado", fc.named_country("clip Paulo Paim in the Senado Federal on 3 December"))
        self.assertEqual("es", fc.named_country("clip Pedro Sánchez in the Congreso on 3 December"))
        self.assertEqual("it", fc.named_country("clip Matteo Renzi in the Italian Senate on 3 December"))

    def test_sittings_only(self):
        keep = lambda cc, t: bool(re.search(yt.SITTING[cc], t, re.I))
        self.assertTrue(keep("es-senado", "Sesión Plenaria - 30/09/2026 - 9 h - castellano"))
        self.assertFalse(keep("es-senado", "Sesión Plenaria - 30/09/2026 - 9 h - sonido sala"))
        self.assertTrue(keep("fr-senat", "Projet de loi de finances pour 2027 : discussion générale"))
        self.assertTrue(keep("fr-senat", "Questions au Gouvernement"))
        self.assertFalse(keep("fr-senat", "Budget 2027 : audition de Philippe Baptiste"))
        self.assertFalse(keep("fr-senat", "2027 Budget: Press Conference"))
        self.assertTrue(keep("br", "Plenário - 3/12/26"))
        self.assertTrue(keep("br", "Big Techs: aprovada regulamentação da concorrência em mercados digitais"))

    def test_the_camaras_dates(self):
        got = yt.on_day([("a", "Plenário - 3/12/26"), ("b", "Plenário - 13/12/26")], datetime.date(2026, 12, 3), "br")
        self.assertEqual(["a"], [i for i, _t in got])


class Handovers(unittest.TestCase):
    def test_senado_name_after(self):
        ws = heard("por favor para esta proposición de ley del grupo popular y tiene la palabra para ello el senador "
                   "Hernando García . Señorías , hoy traemos a esta cámara una ley que " + "habla " * 40 +
                   "muchas gracias . tiene la palabra el senador Martínez")
        got = sorted(set(yt.turns(ws, "Hernando García", after=True)) | set(yt.turns(ws, "Hernando García")))
        self.assertEqual(1, len(got))
        self.assertLess(got[0][0], 10.0)

    def test_senado_name_before(self):
        ws = heard("de Izquierda por la Independencia , senador Gaseni Blanch . Tiene la palabra . Gracias , "
                   "president . Buenas tardes , señorías " + "habla " * 40 + "Gracias . senador Pérez tiene la palabra")
        got = sorted(set(yt.turns(ws, "Josep Gaseni Blanch", after=True)) | set(yt.turns(ws, "Josep Gaseni Blanch")))
        self.assertEqual(1, len(got))
        self.assertIn("es-senado", yt.BOTH_WAYS)

    def test_camara(self):
        ws = heard("e constituição e justiça e de cidadania concedo a palavra à eminente deputada Soraia Santos . "
                   "Antes da deputada , obrigado presidente " + "fala " * 40 + "concedo a palavra ao deputado Silva")
        got = yt.turns_en(ws, "Soraia Santos", marker=yt.MARKERS["br"])
        self.assertEqual(1, len(got))

    def test_senat(self):
        ws = heard("et le temps de parole . Je donne immédiatement la parole au président Xavier Iacovelli pour le "
                   "groupe du RDPI . Merci " + "parle " * 40 + "la parole est à monsieur le Premier ministre")
        got = yt.turns_en(ws, "Xavier Iacovelli", marker=yt.MARKERS["fr-senat"])
        self.assertEqual(1, len(got))
        self.assertEqual([], yt.turns_en(ws, "Gérard Larcher", marker=yt.MARKERS["fr-senat"]))


if __name__ == "__main__":
    unittest.main()


class MoreChambers(unittest.TestCase):
    """Newfoundland and Labrador, Kentucky, Galicia and the Tweede Kamer (6 December 2026)."""

    def test_named(self):
        self.assertEqual("ca-nl", fc.named_country("clip Tony Wakeham in the Newfoundland House of Assembly on 17 November"))
        self.assertEqual("us-ky-house", fc.named_country("clip Jason Nemes in the Kentucky House on 26 February"))
        self.assertEqual("us-ky-sen", fc.named_country("clip Robert Stivers in the Kentucky Senate on 26 February"))
        self.assertEqual("es-ga", fc.named_country("clip Luís Bará in the Parlamento de Galicia on 2 December"))
        self.assertEqual("nl", fc.named_country("clip Jesse Klaver in the Tweede Kamer on 24 November"))

    def test_dates(self):
        day = datetime.date(2026, 2, 26)
        got = yt.on_day([("a", "House Legislative Session Day 35 (2-26-26) - Reupload"),
                         ("b", "House Legislative Session Day 33 (2-24-26) - Reupload")], day, "us-ky-house")
        self.assertEqual(["a"], [i for i, _t in got])
        got = yt.on_day([("a", "NL HoA Live Stream - 11/17/2026"), ("b", "NL HoA Live Stream - 11/16/2026")],
                        datetime.date(2026, 11, 17), "ca-nl")
        self.assertEqual(["a"], [i for i, _t in got])
        got = yt.on_day([("a", "2026-11-24 - Begroting Buitenlandse Handel"), ("b", "2026-11-25 - Netcongestie")],
                        datetime.date(2026, 11, 24), "nl")
        self.assertEqual(["a"], [i for i, _t in got])
        self.assertFalse(re.search(yt.SITTING["nl"], "2026-11-26 - Procedurevergadering commissie voor Financiën", re.I))
        got = yt.on_day([("a", "DIRECTO 🔵pleno parlamento de galicia 2-12-2026")], datetime.date(2026, 12, 2), "es-ga")
        self.assertEqual(["a"], [i for i, _t in got])

    def test_galician_handover(self):
        ws = heard("Non se formularon emendas para formular a proposición non de lei ten a palabra o señor Fidalgo . "
                   "Grazas , señor presidente " + "fala " * 40 + "ten a palabra a señora Pontón")
        got = yt.turns(ws, "Alexandre Fidalgo", after=yt.name_after("es-ga"), galician=True)
        self.assertEqual(1, len(got))
        self.assertEqual([], yt.turns(ws, "Alexandre Fidalgo", after=True))       # Castilian only: no handover heard

    def test_tweede_kamer_handover(self):
        ws = heard("ik wil ook meteen beginnen en ik ga met heel veel plezier het woord geven aan mevrouw Kreuger . "
                   "Die spreekt namens de fractie " + "spreekt " * 40 + "het woord is aan de heer Paternotte")
        self.assertEqual(1, len(yt.turns_en(ws, "Isa Kreuger", marker=yt.MARKERS["nl"])))


class Australia(unittest.TestCase):
    """The federal Parliament from its own YouTube channel (6 December 2026), played as broadcast."""

    def test_routes(self):
        import sqlite3
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE au_members (person_id TEXT, name TEXT, party TEXT, house TEXT, electorate TEXT,"
                     " phid TEXT, current INTEGER, first_seen TEXT, last_seen TEXT)")
        conn.executemany("INSERT INTO au_members (name, party, house, electorate, current) VALUES (?, ?, ?, ?, 1)",
                         [("Jane Hume", "Liberal Party", "senate", "Victoria"),
                          ("Monique Ryan", "Independent", "house", "Kooyong"),
                          ("Anthony Albanese", "Australian Labor Party", "house", "Grayndler")])
        self.assertEqual("au", fc.named_country("clip Jane Hume in the Australian Parliament on 25 November"))
        self.assertEqual("au-sen", fc._au_chamber(conn, "Jane Hume", "clip Jane Hume in Australia on 25 November"))
        self.assertEqual("au-hor", fc._au_chamber(conn, "Monique Ryan", "clip Monique Ryan, Australia, 25 November"))
        self.assertEqual("au-sen", fc._au_chamber(conn, "Penny Wong", "clip Penny Wong in the Australian Senate"))
        self.assertEqual("au", fc._au_chamber(conn, "Nobody Known", "clip Nobody Known in Australia"))
        rows, parties = fc._au_fed_ridings(conn)
        self.assertIn(("Monique Ryan", "Kooyong"), rows)
        self.assertEqual("Liberal Party", fc._yt_party(conn, "au-sen", "Jane Hume"))

    def test_each_chambers_sittings(self):
        listed = [("s", "Senate | 25/11/2026"), ("h", "House of Representatives | 25/11/2026"),
                  ("h2", "House of Representatives | 26/11/2026")]
        day = datetime.date(2026, 11, 25)
        self.assertEqual(["s"], [i for i, _t in yt.on_day(listed, day, "au-sen")])
        self.assertEqual(["h"], [i for i, _t in yt.on_day(listed, day, "au-hor")])

    def test_senate_chair(self):
        ws = heard("for taxpayers money bill 2026 resumption of second reading debate . >> Senator Hume. >> Thank you. "
                   "Uh, Deputy President, I rise to speak " + "speaks " * 60 + "I urge the Senate to support it. "
                   ">> Senator Pocock. >> Thank you, Deputy President " + "speaks " * 30)
        got = yt.turns_en(ws, "Jane Hume", marker=yt.MARKERS["au-sen"])
        self.assertEqual(1, len(got))
        said = " ".join(w for t, w in ws if got[0][0] <= t < got[0][1])
        self.assertNotIn("Pocock", said)
        self.assertIn("I rise to speak", said)

    def test_house_call_needs_the_change_of_speaker(self):
        ws = heard("on the amendment moved by the member for Kooyong to the amendment moved by the member for "
                   "Grayndler . >> The member for Kooyong. >> Thank you, Speaker. " + "speaks " * 60 +
                   ">> The member for Grayndler. >> Thank you " + "speaks " * 30)
        ridings = ["Kooyong", "Grayndler"]
        got = yt.turns_riding(ws, "Kooyong", ridings, change_only=True)
        self.assertEqual(1, len(got))
        self.assertEqual("playback", fc.sources()["au-hor"]["edits"])


class HeardOnRequest(unittest.TestCase):
    """A sitting with no captions on a chamber's channel is heard on the Mini first (6 December 2026)."""

    def test_heard_words_are_searched(self):
        listed = [("v1", "Séance Plénière du 02/12/2026 à 09:00")]
        words = heard("Merci. La parole est à Madame Dupont. Merci, Monsieur le Président " + "parle " * 40 +
                      "La parole est à Monsieur Martin.")
        asked = []

        def hear(video, title):
            asked.append((video, title))
            return words
        got = yt.speeches("be-fwb", datetime.date(2026, 12, 2), "Claire Dupont", list_fn=lambda ch: listed,
                          captions_fn=lambda v, lang, folder: [], facts_fn=lambda v, lang=None: (None, None), hear=hear)
        self.assertEqual([("v1", "Séance Plénière du 02/12/2026 à 09:00")], asked)
        self.assertEqual(1, len(got))

    def test_queued_when_not_heard(self):
        from src import heard as hd

        def hear(video, title):
            raise hd.Queued("Queued: ...")
        with self.assertRaises(hd.Queued):
            yt.speeches("mx-nle", datetime.date(2026, 12, 1), "Ana López",
                        list_fn=lambda ch: [("v", "SESIÓN ORDINARIA DEL PLENO. 01 DE DICIEMBRE 2026")],
                        captions_fn=lambda v, lang, folder: [], facts_fn=lambda v, lang=None: (None, None), hear=hear)
        self.assertEqual("mx-nle", fc.named_country("clip Ana López in the Nuevo León congress on 1 December"))

    def test_hessen_queues_every_item_of_the_day(self):
        """The Hessischer Landtag posts one uncaptioned video per agenda item: one request queues them all."""
        from src import heard as hd
        listed = [("a", "Änderung der Hessischen Bauordnung - 12.11.2026 - 81. Plenarsitzung"),
                  ("b", "Lückenhafte Lebensmittelkontrollen in Hessen - 12.11.2026 - 81. Plenarsitzung"),
                  ("c", "Haushaltsgesetz 2027 - EP 15 - 11.11.2026 - 80. Plenarsitzung")]
        asked = []

        def hear(video, title, seconds=None):
            asked.append((video, seconds))
            raise hd.Queued("Queued: %s" % video)
        with self.assertRaises(hd.Queued):
            yt.speeches("de-he", datetime.date(2026, 11, 12), "Anna Schmidt", list_fn=lambda ch: listed,
                        captions_fn=lambda v, lang, folder: [], facts_fn=lambda v, lang=None: (None, 1800.0),
                        hear=hear)
        self.assertEqual([("a", 1800.0), ("b", 1800.0)], asked)

    def test_hessen_heard_items_are_searched(self):
        from src import heard as hd
        listed = [("a", "Änderung der Hessischen Bauordnung - 12.11.2026 - 81. Plenarsitzung"),
                  ("b", "Lückenhafte Lebensmittelkontrollen in Hessen - 12.11.2026 - 81. Plenarsitzung")]
        words = {"b": heard("Vielen Dank. Das Wort hat Frau Abgeordnete Anna Schmidt. Herr Präsident, " +
                            "spricht " * 40 + "Das Wort hat Herr Abgeordneter Max Weber.")}

        def hear(video, title, seconds=None):
            if video in words:
                return words[video]
            raise hd.Queued("Queued: %s" % video)
        got = yt.speeches("de-he", datetime.date(2026, 11, 12), "Anna Schmidt", list_fn=lambda ch: listed,
                          captions_fn=lambda v, lang, folder: [], facts_fn=lambda v, lang=None: (None, 1800.0),
                          hear=hear)
        self.assertEqual(["b"], [g["video"] for g in got])
