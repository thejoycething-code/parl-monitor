"""Who is given the floor in Latin American sittings, in the words real captions gave (14 and 15 December 2026)."""

import datetime
import sqlite3
import unittest

from src import es_youtube as yt
from src import latam_turns as lt


def said(text, at=0.0, step=0.4):
    """Words half a second apart; a number in braces, {120}, moves the clock on to it."""
    out, t = [], at
    for w in text.split():
        if w.startswith("{"):
            t = float(w.strip("{}"))
            continue
        out.append((t, w))
        t += step
    return out


class Handovers(unittest.TestCase):
    def names(self, text, roster=()):
        return [" ".join(n) for _b, _s, n, _t in lt.handovers(said(text), roster)]

    def test_the_name_after(self):
        for text, name in (("Muchas gracias, senador. Tiene la palabra el senador Iván Flores. Muchas gracias, presidenta.", "ivan flores"),
                           ("Diputada, ofrecemos la palabra al honorable diputado Raúl Pineda, 1 minuto 41 segundos. Gracias,", "raul pineda"),
                           ("Gracias, diputado. Dejo en el derecho de palabra al diputado Orlando Camacho. Buenas tardes,", "orlando camacho"),
                           ("Gracias. Se otorga el uso de la palabra a la asambleísta Yanina Rizo. Señor presidente", "yanina rizo"),
                           ("Obrigado. Com a palavra, o senador Confúcio. Muito obrigado, senadora presidente,", "confucio"),
                           ("eu passo a palavra para senadora Leila Barros, PSB, Distrito Federal. Senhor Presidente", "leila barros"),
                           ("tiene la palabra el diputado Jiménez Cordero Wilson Alfredo. 15 minutos. Muy buenas", "jimenez cordero wilson alfredo")):
            self.assertEqual(self.names(text), [name], text)

    def test_the_name_before_and_not_the_member_just_thanked(self):
        for text, name in (("Muchas gracias, presidente. Senador Juan Carlos Galaverna tiene la palabra. Gracias, presidente.", "juan carlos galaverna"),
                           ("Gracias, diputada. Diputado nacional Emilio Pavón tiene uso la palabra. Sí, gracias, presidente.", "emilio pavon"),
                           ("Gracias, ministro. Edgar Segarra tiene la palabra. Gracias, presidente.", "edgar segarra"),
                           ("Deputado Hildo, com a palavra Vossa Excelência. Deputado Sílvio,", "hildo"),
                           ("Muchas gracias, senador. Senadora Pascual, tiene usted la palabra. Gracias,", "pascual")):
            self.assertEqual(self.names(text), [name], text)

    def test_the_title_and_name_alone(self):
        self.assertEqual(self.names("de la nación. Gracias, senadora. Diputado Sotelo. Gracias, señora presidenta. Gracias también"),
                         ["sotelo"])
        self.assertEqual(self.names("nos coja confesados. Eugenio Cedeño Areche. Gracias, mi presidente. El día de hoy",
                                    ["Eugenio Cedeño Areché"]), ["eugenio cedeno areche"])
        self.assertEqual(self.names("nos coja confesados. Eugenio Cedeño Areche. Gracias, mi presidente. El día de hoy"), [])

    def test_nobody_is_given_it(self):
        for text in ("vamos a dar la palabra a todos los que quieran hablar", "es una palabra gravísima y nos hacen actuar",
                     "cumplieron palabra y a otros compañeros"):
            self.assertEqual(self.names(text), [], text)


class PointOfOrder(unittest.TestCase):                   # Santa Catarina, 15 December 2026
    def test_the_floor_given_pela_ordem_names_the_member(self):
        words = said("Concedo a palavra, pela ordem, deputado Sargento Lima. Senhor presidente, quero agradecer "
                     + "a todos " * 80 + "Obrigado. Concedo a palavra ao deputado Mário Mota. Obrigado presidente.")
        self.assertEqual([["lima"], ["mario", "mota"]], [n for _a, _b, n, _t in lt.handovers(words)])
        got, _alike = lt.turns(words, "Sargento Lima")
        self.assertTrue(got and got[0][0] < 5, got)


class Turns(unittest.TestCase):
    ROSTER = ["Yamashiro Oré, Rafael Gustavo", "Morales Mansilla, Edison", "Flores Suárez, Juver Nilson"]

    def test_a_misheard_name_is_the_nearest_member_and_said_so(self):
        words = said("Gracias, senador. Tiene la palabra el senador Rafael Yamalliro por 3 minutos. Gracias, presidente. "
                     "{100} Nada más. Gracias, senador. {110} Tiene la palabra el senador Edison Morales. {130} Gracias.")
        got, alike = lt.turns(words, "Rafael Yamashiro", self.ROSTER)
        self.assertEqual([(round(a), round(b), h) for a, b, h in got], [(4, 101, "rafael yamalliro")])
        self.assertEqual(alike, [])
        self.assertTrue(lt.misheard("rafael yamalliro", "Rafael Yamashiro", self.ROSTER))
        self.assertFalse(lt.misheard("edison morales", "Edison Morales", self.ROSTER))
        self.assertEqual(lt.turns(words, "Juver Flores", self.ROSTER)[0], [])

    def test_a_turn_nearer_to_another_member_is_theirs(self):
        words = said("Gracias. Tiene la palabra el senador Wilson Solís. Gracias, presidente. {200} Fin.")
        self.assertEqual(lt.turns(words, "Wilmer Solíz", ["Wilson Solís Pérez", "Wilmer Solíz Rojas"])[0], [])

    def test_a_shared_surname_is_told(self):
        words = said("Gracias. Tiene la palabra la senadora Contreras. Gracias, presidente. {200} Fin.")
        got, alike = lt.turns(words, "Paula Contreras", ["Paula Contreras Olmos", "Flor Contreras Weiss"])
        self.assertEqual((len(got), alike), (1, ["Flor Contreras Weiss"]))

    def test_a_given_name_alone_only_when_one_member_has_it(self):
        words = said("Bem. Com a palavra, o senador Confúcio. Muito obrigado, presidente. {200} Fim.")
        self.assertEqual(len(lt.turns(words, "Confúcio Moura", ["Confúcio Moura", "Leila Barros"])[0]), 1)
        self.assertEqual(lt.turns(words, "Confúcio Moura", ["Confúcio Moura", "Confúcio Alves"])[0], [])
        self.assertEqual(lt.turns(words, "Confúcio Moura")[0], [])

    def test_the_end_is_the_chairs_thanks_but_not_more_time(self):
        start = "Gracias. Tiene la palabra la diputada Natalia Díaz. Gracias, presidenta. "
        after = " {1300} Tiene la palabra el diputado Preve. {1400} Fin."
        end = lambda middle: round(lt.turns(said(start + middle + after), "Natalia Díaz")[0][0][1])
        self.assertEqual(end("{300} Muchas gracias. Gracias, diputada. Diputado Tal, {303} otra cosa"), 301)
        self.assertEqual(end("{300} Gracias, diputada. Un minuto más para redondear."), 903)
        self.assertEqual(end("{300} Gracias, senadora, por la interrupción."), 903)
        self.assertEqual(end("{10} Gracias, diputada. Es un honor"), 903)
        self.assertEqual(end("{300} Gracias. No habiendo más solicitudes, se vota."), 300)

    def test_peru_and_bolivia_roster_by_day(self):
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE pe_members (name TEXT, bancada TEXT, period TEXT)")
        conn.executemany("INSERT INTO pe_members VALUES (?,?,?)", [("Yamashiro Oré, Rafael Gustavo", "fuerza-popular", "2026-2031"),
                                                                    ("Acuña Peralta, María", "x", "2021-2026")])
        new = lt.roster(conn, "pe", datetime.date(2026, 12, 12))
        self.assertEqual(new, [("Rafael Gustavo Yamashiro Oré", "Fuerza Popular")])
        self.assertEqual(lt.party_of(new, "Rafael Yamashiro"), "Fuerza Popular")
        self.assertEqual([n for n, _p in lt.roster(conn, "pe", datetime.date(2025, 5, 1))], ["María Acuña Peralta"])
        self.assertEqual(lt.roster(conn, "cr", datetime.date(2026, 12, 1)), [])


class Finding(unittest.TestCase):
    DAY = datetime.date(2026, 12, 9)

    def test_paraguay_named_before(self):
        words = said("Gracias, presidente. Senador Dionisio Amarilla, tiene la palabra. Sí, presidente. {90} Muchas gracias, "
                     "senador. {95} Senador Sergio Rojas tiene la palabra. {200} Fin.")
        got = yt.speeches("py-sen", self.DAY, "Dionisio Amarilla", list_fn=lambda c: [("v", "SESIÓN ORDINARIA DE LA CÁMARA DE SENADORES- 09-12-2026")],
                          captions_fn=lambda v, lang, f: words, facts_fn=lambda v, lang=None: (self.DAY, 100.0))
        self.assertEqual([(round(g["at"]), round(g["end"])) for g in got], [(3, 90)])

    def test_an_uncaptioned_sitting_is_heard_only_when_the_others_lack_them(self):
        listed = [("a", "SESIÓN ORDINARIA DE LA CÁMARA DE SENADORES- 09-12-2026"),
                  ("b", "SESIÓN EXTRAORDINARIA DE LA CÁMARA DE SENADORES- 09-12-2026")]
        words = said("Gracias. Senador Dionisio Amarilla, tiene la palabra. Sí. {90} Senador Rojas tiene la palabra. {99} Fin.")
        asked = []
        kw = dict(list_fn=lambda c: listed, facts_fn=lambda v, lang=None: (self.DAY, 100.0),
                  hear=lambda v, t, seconds=None: asked.append((v, seconds)) or words)
        yt.speeches("py-sen", self.DAY, "Dionisio Amarilla", captions_fn=lambda v, lang, f: words if v == "b" else [], **kw)
        self.assertEqual(asked, [])
        got = yt.speeches("py-sen", self.DAY, "Dionisio Amarilla", captions_fn=lambda v, lang, f: [], **kw)
        self.assertEqual((asked, got[0]["video"]), ([("a", 100.0)], "a"))

    def test_a_sitting_already_heard_is_read_before_another_is_queued(self):
        # Durango, 9 December 2026: three sittings that day, the second heard, the first queued and the second unread
        import os, tempfile
        from src import heard as hd
        listed = [("a", "SESIÓN ORDINARIA DE LA CÁMARA DE SENADORES- 09-12-2026"),
                  ("b", "SESIÓN EXTRAORDINARIA DE LA CÁMARA DE SENADORES- 09-12-2026")]
        words = said("Gracias. Senador Dionisio Amarilla, tiene la palabra. Sí. {90} Senador Rojas tiene la palabra. {99} Fin.")
        asked = []

        def hear(v, t, seconds=None):
            asked.append(v)
            if v == "a":
                raise hd.Queued("queued")
            return words
        with tempfile.TemporaryDirectory() as folder:
            old, hd.FOLDER = hd.FOLDER, folder
            try:
                with open(os.path.join(folder, "yt-b.words.json"), "w") as fh:
                    fh.write('{"words": []}')
                got = yt.speeches("py-sen", self.DAY, "Dionisio Amarilla", list_fn=lambda c: listed,
                                  captions_fn=lambda v, lang, f: [], facts_fn=lambda v, lang=None: (self.DAY, 100.0),
                                  hear=hear)
            finally:
                hd.FOLDER = old
        self.assertEqual((asked, got[0]["video"]), (["b"], "b"))

    def test_a_chamber_heard_instead_reads_its_heard_sitting_first(self):
        import os, tempfile
        from src import heard as hd
        listed = [("a", "🔴EnVivo #SesiónOrdinaria del 9 de diciembre del 2026."),
                  ("b", "🔴EnVivo #SegundaSesiónOrdianria del 9 de diciembre del 2026.")]
        words = said("Gracias. Se concede el uso de la palabra al diputado Alejandro Mojica Narváez. Gracias, "
                     "presidente. {90} Gracias, diputado. Se concede la palabra a la diputada Cintia Hernández. {99} Fin.")
        asked = []

        def hear(v, t, seconds=None):
            asked.append(v)
            if v == "a":
                raise hd.Queued("queued")
            return words
        with tempfile.TemporaryDirectory() as folder:
            old, hd.FOLDER = hd.FOLDER, folder
            try:
                with open(os.path.join(folder, "yt-b.words.json"), "w") as fh:
                    fh.write('{"words": []}')
                got = yt.speeches("mx-dur", self.DAY, "Alejandro Mojica Narváez", list_fn=lambda c: listed,
                                  captions_fn=lambda v, lang, f: [], facts_fn=lambda v, lang=None: (self.DAY, 100.0),
                                  hear=hear)
            finally:
                hd.FOLDER = old
        self.assertEqual(asked[:1], ["b"])
        self.assertEqual(got[0]["video"], "b")

    def test_a_day_far_back_on_an_undated_channel(self):
        days = [datetime.date(2026, 12, 14) - datetime.timedelta(days=k // 2) for k in range(100)]
        looked = []

        def facts(video, lang=None):
            looked.append(video)
            return days[int(video)], 100.0
        got = yt.streamed_on("hn", days[61], "c", "es", facts, lambda *a: [(str(k), "Transmisión Congreso Nacional") for k in range(100)])
        self.assertEqual([v for v, _t in got], ["60", "61"])
        self.assertLess(len(looked), 14)

    def test_a_refusal_is_not_a_day_without_a_sitting(self):
        def refused(video, lang=None):
            raise OSError("Sign in to confirm you're not a bot")
        with self.assertRaises(OSError):
            yt.speeches("ec", self.DAY, "Lorena Rosado", list_fn=lambda c: [("v", "Sesión No. 141 del pleno de la Asamblea Nacional")],
                        facts_fn=refused)

    def test_unavailable_in_spanish_is_asked_as_android(self):
        import re
        for text in ("This video is not available", "Este vídeo no está disponible", "El evento en directo ha terminado."):
            self.assertTrue(re.search(yt.REFUSED_WEB, text), text)
        self.assertFalse(re.search(yt.SITTING["br"], "A Voz do Brasil - 14/12/26: Câmara aprova perda de cargo", re.I))
        self.assertTrue(re.search(yt.SITTING["br"], "Plenário aprova acordos internacionais - 14/12/2026", re.I))


class TheChairRules(unittest.TestCase):
    """Baja California Sur, 14 December 2026: a ten-second motion ran on for 15 minutes."""

    def test_a_motion_ends_where_the_chair_takes_it_up(self):
        ws = [(4064 + i * 0.35, w) for i, w in enumerate((
            "Se le concede el uso de la voz a la compañera Guadalupe Vázquez Jacinto. Solicito, presidente, de acuerdo al artículo "
            "126, 127 y 128 de la ley orgánica, la dispensa de la segunda lectura para someterlo directamente a votación y, en su "
            "caso, aprobación. Muy bien, en virtud de la solicitud de dispensa de la segunda lectura del presente dictamen, esta "
            "presidencia pondrá a consideración de la asamblea si es de aprobarse. " + "el presupuesto de salud " * 400).split())]
        (lo, hi, _heard), = lt.turns(ws, "Guadalupe Vázquez Jacinto")[0]
        muy = next(t for t, w in ws if w == "Muy")
        self.assertAlmostEqual(muy, hi, delta=0.5)

    def test_a_member_asking_the_chair_goes_on(self):
        ws = [(i * 0.35, w) for i, w in enumerate((
            "Se le concede el uso de la voz a la compañera Guadalupe Vázquez Jacinto. " + "Gracias a todos. " * 12 +
            "Solicito a esta presidencia que se guarde un minuto de silencio. " + "el presupuesto de salud " * 100).split())]
        (lo, hi, _heard), = lt.turns(ws, "Guadalupe Vázquez Jacinto")[0]
        self.assertGreater(hi - lo, 120)


class FloorGivenTwice(unittest.TestCase):               # Brazil's Câmara, 3 December 2026: the chair's words were the clip
    def test_the_second_handover_is_where_they_start(self):
        w = said("concedo a palavra à eminente deputada Soraia Santos. Antes da deputada Soraia Santos proferir seu parecer solicito às "
                 "lideranças que convoquem os líderes ao plenário. Teremos uma pauta extensa no dia de hoje. Deputada Soraia com a palavra. "
                 ">> Gente, se me permite, eu vou fazer um resumo " + "dessa matéria importante do esporte " * 40 + "o nosso voto é sim. Não ficou "
                 "perfeito. >> Passa-se à discussão. Para discutir a favor do projeto, deputado Ildo Rocha.")
        (a, b, _heard), = lt.turns(w, "Soraia Santos")[0]
        self.assertEqual("Gente,", next(x for t, x in w if t >= a and x != ">>"))
        self.assertIn("perfeito.", [x for t, x in w if b - 1.5 <= t < b])


class Departments(unittest.TestCase):
    """Honduras, 14 October 2026: the chair says the deputy's department, then the name."""

    def heard(self, text):
        said = [(i * 0.5, w) for i, w in enumerate(("Muchas gracias. " + text).split())]
        return [" ".join(n) for _b, _s, n, _t in lt.handovers(said)]

    def test_the_department_is_not_the_name(self):
        for text, name in (
                ("Tiene la palabra el compañero diputado por el Paraíso Walter Chávez. Muchas gracias.", "walter chavez"),
                ("Tiene la palabra el diputado por el departamento del Paraíso, Jorge Morazán. Gracias.", "jorge morazan"),
                ("Tiene la palabra la diputada por Islas de la Bahía Ana Cruz. Gracias.", "ana cruz"),
                ("El diputado por El Paraíso Gustavo González tiene la palabra. Muy buenos días.", "gustavo gonzalez")):
            self.assertIn(name, self.heard(text), text)


class Chambers(unittest.TestCase):
    def test_a_congreso_nacional_is_the_country_named_not_argentina(self):
        from src import file_clips as fc
        for said, cc in (("Congreso Nacional de Honduras", "hn"), ("Congreso Nacional de Chile", "cl"),
                         ("Congreso Nacional, Argentina", "ar"), ("Congreso Nacional", "ar"),
                         ("Cámara de Diputados de la Nación", "ar-dip"), ("Legislatura de Córdoba", "ar-x")):
            self.assertEqual(fc.named_country("clip Marco Midence on 21 October 2026, " + said), cc)


if __name__ == "__main__":
    unittest.main()


class ArgentinasShortHandover(unittest.TestCase):     # Cecilia Moreau, Diputados, 16 December 2026 (Rocío's request)
    def words(self, text, at=0.0):
        return [(at + n * 0.4, w) for n, w in enumerate(text.split())]

    def test_si_diputada_name_answered_by_the_member(self):
        w = self.words("Queda rechazada la moción. Sí, diputada Moroa. Sí, comenzamos. Sí. Muy breve, presidente. Mire, "
                       "hoy la Cámara de Diputados está dando un espectáculo dantesco. Gracias. En consideración los "
                       "dictámenes. Tiene la palabra la diputada Giselle Castelnuevo. Muchas gracias, señor presidente.")
        got, _alike = lt.turns(w, "Cecilia Moreau")
        self.assertEqual(1, len(got))
        self.assertEqual("moroa", got[0][2])

    def test_a_roll_call_is_not_a_handover(self):
        w = self.words("Afirmativo, diputado Carlos García. Afirmativo. Afirmativo, diputada Cecilia Moró. Negativo, "
                       "diputada Dorotea Salzman. Negativo. Diputada Tolosa Paz. Negativo.")
        self.assertEqual([], lt.turns(w, "Cecilia Moreau")[0])

    def test_a_french_surname_as_spanish_captions_hear_it(self):
        self.assertGreaterEqual(lt.score(["moroa"], "Cecilia Moreau"), lt.NEAR)
        self.assertGreaterEqual(lt.score(["moro"], "Cecilia Moreau"), lt.NEAR)
        self.assertEqual(0.0, lt.score(["morales"], "Cecilia Moreau"))
