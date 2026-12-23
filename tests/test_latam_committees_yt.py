"""Committees that stream on their chamber's own YouTube channel (src/es_youtube.py COMMITTEE_OF, 20 December
2026): the Argentine Senate and Chamber of Deputies and the Colombian Congress. A request naming a committee reads
the day's committee streams, not the plenary."""

import datetime
import re
import unittest

from src import es_youtube as yt
from src import file_clips as fc

LISTED = [("plen1", "SESIÓN ESPECIAL 10-12-26"), ("com1", "COMISIÓN DE PRESUPUESTO 10-12-26"),
          ("com2", "COMISIÓN: CONJUNTA - 2-12-26 - Reforma Electoral Integral - Diputados Argentina")]


def said(text, at, step=0.4):
    return [(at + i * step, w) for i, w in enumerate(text.split())]


class Routing(unittest.TestCase):
    def test_committee_named(self):
        self.assertEqual("ar-sen-com", yt.committee_of("ar-sen", "clip X at the Senate budget committee on 10 December"))
        self.assertEqual("co-com", yt.committee_of("co", "clip X en la Comisión Tercera, 4 de diciembre"))
        self.assertIsNone(yt.committee_of("ar-sen", "clip X in the Argentine Senate on 10 December"))
        self.assertIsNone(yt.committee_of("cl", "clip X at the Chilean committee"))

    def test_the_days_committee_stream_only(self):
        com = [v for v in LISTED if __import__("re").search(yt.SITTING["ar-sen-com"], v[1], 2)]
        self.assertEqual([("com1", "COMISIÓN DE PRESUPUESTO 10-12-26")], yt.on_day(com, datetime.date(2026, 12, 10), "ar-sen-com"))
        self.assertEqual(["com2"], [i for i, _t in yt.on_day(LISTED, datetime.date(2026, 12, 2), "ar-dip-com")])

    def test_a_turn_from_the_committees_captions(self):
        words = said("Gracias. Tiene la palabra la senadora Carolina Losada. " + "Señor presidente, el presupuesto " * 60, 300)
        got = yt.speeches("ar-sen-com", datetime.date(2026, 12, 10), "Carolina Losada", list_fn=lambda _c: LISTED,
                          captions_fn=lambda v, *a, **k: words if v == "com1" else [],
                          facts_fn=lambda v, lang=None: (datetime.date(2026, 12, 10), 3600.0))
        self.assertEqual("com1", got[0]["video"])
        self.assertTrue(300 < got[0]["at"] < 310, got[0]["at"])

    def test_the_request_goes_to_the_committee_route(self):
        seen = []

        def find(cc, day, name, **kw):
            seen.append(cc)
            return [{"video": "com1", "title": "COMISIÓN DE PRESUPUESTO 10-12-26", "at": 300.0, "end": 420.0}]
        req = fc.es_yt_floor({"text": "clip Carolina Losada at the Argentine Senate budget committee on 10 December"},
                             None, today=datetime.date(2026, 12, 20), speeches=find)
        self.assertEqual(["ar-sen-com"], seen)
        self.assertEqual("com1", req["source"]["youtube"] if "youtube" in req.get("source", {}) else req.get("video"))


class Module(unittest.TestCase):
    def test_the_command_builder_is_still_a_function(self):
        # 20 December 2026: the committee loop's `_base` overwrote it, and every YouTube route failed on the Mini
        self.assertTrue(callable(yt._base))

    def test_the_committee_named_comes_first(self):
        turns = [{"title": "COMISIÓN DE PRESUPUESTO 10-12-26", "at": 0}, {"title": "COMISIÓN DE RELACIONES EXTERIORES 10-12-26", "at": 1}]
        self.assertEqual(1, yt.committee_first(turns, "clip José Mayans at the Argentine Senate foreign affairs committee")[0]["at"])
        self.assertEqual(0, yt.committee_first(turns, "clip José Mayans at the Argentine Senate budget committee")[0]["at"])
        self.assertEqual(0, yt.committee_first(turns, "clip José Mayans at an Argentine Senate committee")[0]["at"])


class Chile(unittest.TestCase):
    def test_the_senates_committees_not_its_reel(self):
        import re
        listed = [("a", "Comisión de Hacienda - 14 de diciembre de 2026"), ("b", "Comisiones en 1 minuto - 14 de diciembre de 2026"),
                  ("c", "Sesión de Sala - 14 de diciembre de 2026")]
        com = [v for v in listed if re.search(yt.SITTING["cl-sen-com"], v[1], re.I)]
        self.assertEqual(["a"], [i for i, _t in yt.on_day(com, datetime.date(2026, 12, 14), "cl-sen-com")])

    def test_colombias_senate_dates(self):
        for t, d in (("COMISIÓN LEGAL PARA LA EQUIDAD DE LA MUJER - DICIEMBRE 10  de 2026", 10),
                     ("AUDIENCIA PÚBLICA COMISIÓN CUARTA DE SENADO -  VIOLENCIA CONTRA LAS MUJERES DICIEMBRE 11 DE 2026", 11)):
            self.assertTrue(yt.on_day([("a", t)], datetime.date(2026, 12, d), "co-sen-com"), t)

    def test_finance_is_hacienda(self):
        turns = [{"title": "Comisión de Economía - 14 de diciembre de 2026", "at": 0}, {"title": "Comisión de Hacienda - 14 de diciembre de 2026", "at": 1}]
        self.assertEqual(1, yt.committee_first(turns, "clip Matías Walker at the Chilean Senate finance committee")[0]["at"])


class SpanishSenate(unittest.TestCase):
    TITLES = [("p", "Sesión Plenaria - 30/09/2026 - 10 h - castellano"),
              ("j", "Comisión de Justicia - 30/09/2026 - al finalizar sesión plenaria"),
              ("s", "Comisión General de las Comunidades Autónomas - 30/09/2026 - 10 h - sonido sala"),
              ("c", "Comisión General de las Comunidades Autónomas - 30/09/2026 - 10 h - sonido castellano")]

    def test_committee_named(self):
        self.assertEqual("es-senado-com", yt.committee_of("es-senado", "clip X at the Spanish Senate justice committee"))
        self.assertIsNone(yt.committee_of("es-senado", "clip X in the Spanish Senate on 30 September"))

    def test_the_days_committees_once(self):
        com = [v for v in self.TITLES if __import__("re").search(yt.SITTING["es-senado-com"], v[1], 2)]
        self.assertEqual(["j", "c"], [i for i, _t in yt.on_day(com, datetime.date(2026, 9, 30), "es-senado-com")])

    def test_read_as_the_plenary(self):
        self.assertNotIn("es-senado-com", yt.READ_AS_LATAM)
        self.assertIn("es-senado-com", yt.BOTH_WAYS)
        self.assertNotIn("es-senado-com", yt.HEAR_ON_REQUEST)     # 21 December 2026: queued the wrong committee

    def test_a_turn(self):
        words = said("Gracias. Tiene la palabra el senador Fernando de Rosa. " + "Señor presidente, la justicia " * 60, 300)
        got = yt.speeches("es-senado-com", datetime.date(2026, 9, 30), "Fernando de Rosa", list_fn=lambda _c: self.TITLES,
                          captions_fn=lambda v, *a, **k: words if v == "j" else [],
                          facts_fn=lambda v, lang=None: (datetime.date(2026, 9, 30), 3600.0))
        self.assertEqual("j", got[0]["video"])
        self.assertTrue(300 < got[0]["at"] < 310, got[0]["at"])


class MoreChambers(unittest.TestCase):
    """22 December 2026: Paraguay's Senate, Costa Rica, Panama, Guatemala, El Salvador and Peru stream committees on
    their plenary's channel."""

    def test_routed(self):
        for cc in ("py-sen", "cr", "pa", "gt", "sv", "pe"):
            self.assertEqual(cc + "-com", yt.committee_of(cc, "clip X at the committee on 16 December"))

    def test_read_as_their_plenary(self):
        for cc in ("py-sen-com", "cr-com", "pa-com", "gt-com", "sv-com", "pe-com"):
            self.assertIn(cc, yt.LATAM_CHANNELS)
            self.assertNotIn(cc, yt.HEAR_ON_REQUEST)

    def test_dated_as_their_plenary(self):
        day = datetime.date(2026, 12, 16)
        self.assertEqual(["x"], [i for i, _t in yt.on_day(
            [("x", "Comisión Permanente Ordinaria de Asuntos Económicos, 16 diciembre 2026")], day, "cr-com")])
        self.assertEqual(["x"], [i for i, _t in yt.on_day([("x", "COMISIÓN DE INDUSTRIA Y COMERCIO- 16/12/2026")], day, "py-sen-com")])

    def test_the_earlier_committees_keep_their_forms(self):
        self.assertEqual(["com1"], [i for i, _t in yt.on_day([("com1", "COMISIÓN DE PRESUPUESTO 10-12-26")],
                                                              datetime.date(2026, 12, 10), "ar-sen-com")])


class Regional(unittest.TestCase):
    """22 December 2026: São Paulo, Minas Gerais, Rio Grande do Sul, Goiás, Mexico City, Jalisco and Guanajuato."""
    DAY = [("cult", "17/12/2026 16:00 - Comissão de Cultura"), ("edu", "17/12/2026 10:00 - Comissão de Educação, Ciência e Tecnologia")]

    def test_routed_and_read_as_their_plenary(self):
        for cc in ("br-sp", "br-mg", "br-rs", "br-go", "mx-cmx", "mx-jal", "mx-gua",
                   "br-sc", "br-pe", "br-es", "br-mt", "mx-mex", "mx-chh", "mx-yuc", "mx-son", "ar-c", "br-ms", "br-df",
                   "es-mu", "es-ib", "es-ct", "es-cm", "es-ex"):
            com = yt.committee_of(cc, "clip X at the committee")
            self.assertEqual(cc + "-com", com)
            self.assertIs(yt.MARKERS.get(cc), yt.MARKERS.get(com))
            for reg in ((yt.CALLED,) if cc in ("es-ib", "es-ct") else (yt.HEAR_ON_REQUEST, yt.CALLED)) + (
                    () if cc.startswith("mx-") else (yt.READ_AS_LATAM,)):
                self.assertEqual(cc in reg, com in reg, (cc, reg is yt.CALLED))

    def test_the_catalan_committees_are_heard(self):
        for com in ("es-ib-com", "es-ct-com"):
            self.assertIn(com, yt.HEAR_ON_REQUEST)
            self.assertEqual("ca", yt.CHANNELS[com][2])
            self.assertTrue(re.search(yt.SITTING[com], "COMISSIÓ D'ASSUMPTES SOCIALS de dia 17/12/2026", re.I))
        self.assertEqual("es-ct-com", yt.committee_of("es-ct", "clip X a la Comissió de Salut del Parlament"))

    def test_the_catalan_committee_asked_for_is_the_one_heard(self):
        days = [("e", "COMISSIÓ D'EDUCACIÓ I UNIVERSITATS de dia 17/12/2026 a les 16:00 hores"),
                ("s", "COMISSIÓ D'ASSUMPTES SOCIALS de dia 17/12/2026 a les 15:00 hores")]
        self.assertEqual(["s"], [i for i, _t in yt.committee_days(
            "es-ib-com", days, "clip Carrió at the Balearic Comissió d'Assumptes Socials on 17 December")])
        days.append(("r", "COMISSIÓ DE CONTROL SOBRE LA RADIOTELEVISIÓ ILLES BALEARS de dia 17/12/2026 a les 12:00 hores"))
        self.assertEqual(["s"], [i for i, _t in yt.committee_days(      # the chamber's name is no committee's
            "es-ib-com", days, "clip Carrió at the Parlament de les Illes Balears Comissió d Assumptes Socials")])

    def test_the_catalan_committees_queue_the_whole_day(self):
        self.assertTrue(yt.CATALAN_COM <= yt.HEAR_ALL)

    def test_a_stream_already_heard_is_read_first_and_the_rest_not_queued(self):
        """22 December 2026: Comissions of 21 December, the second stream heard, the first not."""
        import os
        import tempfile
        from unittest import mock
        from src import heard as hd
        words = [(t * 1.0, x) for t, x in enumerate(
            "grup parlamentari dels comuns i té la paraula el seu portaveu, el senyor Cid. Endavant. Gràcies.".split())]
        asked = []

        def hear(video, title, seconds=None):
            if video == "b":
                return words
            asked.append(video)
            raise hd.Queued("queued")
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "yt-b.words.json"), "w") as fh:
                fh.write('{"words": []}')
            with mock.patch.object(hd, "FOLDER", tmp):
                got = yt.speeches("es-ct-com", datetime.date(2026, 12, 21), "David Cid", list_fn=lambda _c: [
                    ("a", "Comissions 21/12/26 10:00"), ("b", "Comissions 21/12/26 10:00")], hear=hear,
                    captions_fn=lambda *a: None, facts_fn=lambda *a: (None, 600.0))
        self.assertEqual(["b"], [k["video"] for k in got])
        self.assertEqual([], asked)

    def test_the_catalan_committees_name_the_member_after(self):
        """The Balearic Assumptes Socials committee, 17 December 2026, heard on the Mini: the member is named after
        "té la paraula" and the one thanked before it is never the one called."""
        words = [(t * 1.0, x) for t, x in enumerate(
            "Moltes gràcies, senyora Carrió. Per aquest grup parlamentari mixt, té la paraula la senyora Gomila per un "
            "temps màxim de cinc minuts. Gràcies. Moltes gràcies, senyora Gomila. Té a paraula el senyor Agustí Boades "
            "per un temps màxim de cinc minuts.".split())]
        for com in yt.CATALAN_COM:
            self.assertTrue(yt.name_after(com))
            self.assertNotIn(com, yt.BOTH_WAYS)
        after = yt.name_after("es-ib-com")
        self.assertEqual([], yt.turns(words, "Maria Carrió", after=after))
        self.assertEqual([(15.5, 28.0)], yt.turns(words, "Joana Gomila", after=after))
        self.assertEqual(1, len(yt.turns(words, "Agustí Boades", after=after)))     # "té a paraula"

    def test_the_floor_given_again_bare_does_not_end_the_turn(self):
        words = [(t * 1.0, x) for t, x in enumerate(
            "Té sa paraula per contradiccions del grup parlamentari proposant la senyora Carrió quan vulgui, 5 minuts. "
            "Té sa paraula. Moltes gràcies, presidenta. Bla bla. Moltes gràcies. Té la paraula la senyora Gomila.".split())]
        self.assertEqual([(12.5, 27.0)], yt.turns(words, "Maria Carrió", after=True))

    def test_only_the_committee_named_is_read(self):
        self.assertEqual(["cult"], [i for i, _t in yt.committee_days("br-mg-com", self.DAY, "the culture committee on 17 December")])
        self.assertEqual(["cult", "edu"], [i for i, _t in yt.committee_days("br-mg-com", self.DAY, "a committee on 17 December")])
        self.assertEqual(["cult", "edu"], [i for i, _t in yt.committee_days("br-mg-com", self.DAY, "the Minas Gerais committee")])
        self.assertEqual(self.DAY, yt.committee_days("br-mg", self.DAY, "the culture committee"))   # a plenary: unchanged

    def test_a_month_names_no_committee(self):
        self.assertFalse(yt.committee_words("on 17 de dezembro, 17 de diciembre, 17 December") )

    def test_the_search_skips_the_other_committee(self):
        read = []
        yt.speeches("br-mg-com", datetime.date(2026, 12, 17), "Beatriz Cerqueira", list_fn=lambda _c: self.DAY,
                    captions_fn=lambda v, *a, **k: read.append(v) or [], facts_fn=lambda v, lang=None: (datetime.date(2026, 12, 17), 3600.0),
                    committee="the Minas Gerais culture committee on 17 December", hear=lambda *a, **k: [])
        self.assertEqual(["cult"], read)

    def test_a_mexican_state_committees_informal_handover(self):
        from src import latam_turns as lt
        words = said("proyecto, sírvanse indicarlo. ¿Diputado? Presidente. Sí, diputado Millán. Muy buenos días, tardes ya a "
                     "todos. " + "El proyecto de movilidad " * 50 + "Gracias, diputado. ¿Alguien más quisiera hablar?", 650)
        got, _alike = lt.turns(words, "Ernesto Millán")
        self.assertTrue(got and 652 < got[0][0] < 660, got)
        self.assertIn("mx-gua-com", yt.READ_AS_LATAM)

    def test_el_salvadors_bare_call(self):
        from src import latam_turns as lt
        words = said("y garantizando siempre la competencia también. Diputado Soriano. Bueno, sean bienvenidos a la comisión. "
                     + "La reforma portuaria " * 50 + "Muchas gracias, diputado Soriano. ¿Alguna participación adicional?", 1260)
        got, _alike = lt.turns(words, "Ernesto Soriano")
        self.assertTrue(got and 1262 < got[0][0] < 1268, got)

    def test_a_roll_call_is_no_handover(self):
        from src import latam_turns as lt
        words = said("se va a pasar lista. Diputado Espinosa Wilca. Presente. Diputado Cipriani Thorne. Presente, buenas tardes.", 10)
        self.assertEqual([], lt.called(words))

    def test_a_second_given_name_the_request_left_out(self):
        from src import latam_turns as lt
        self.assertGreaterEqual(lt.score(["gabriela", "daniza", "felix"], "Gabriela Félix"), lt.NEAR)
        self.assertLess(lt.score(["gabriela", "daniza", "felix"], "Gabriela Félix"), 0.97)
        self.assertLess(lt.score(["gabriela", "ruiz"], "Gabriela Félix"), lt.NEAR)

    def test_the_chambers_name_is_no_subject(self):
        from src import file_clips as fc
        text = "clip Bia de Lima at the Assembleia Legislativa de Goiás Comissão de Finanças e Orçamento on 21 December"
        turn = {"said": "o projeto da saude publica do estado"}
        vocab = {"assemb", "legisl", "comiss", "financ", "orcame", "projet"}
        self.assertIn("doesn't mention", fc.off_topic(text, "Bia de Lima", turn, vocab))
        self.assertEqual("", fc.off_topic(text, "Bia de Lima", turn, vocab, place=(
            "Assembleia Legislativa de Goiás (comissões) Comissão de Finanças e Orçamento - 21/12/2026")))
        asked = "clip Bia de Lima at the Goiás finance committee on the orçamento of saneamento on 21 December"
        self.assertIn("saneamento", fc.off_topic(asked, "Bia de Lima", turn, vocab | {"saneam"}, place="Goiás"))

    def test_adelante_with_a_title_and_name(self):
        from src import latam_turns as lt
        words = said("puede solicitarlo a esta presidencia. Adelante, diputado Roger. Eh, mira, eh diputado, yo quería "
                     + "preguntar sobre el presupuesto " * 30 + "Gracias, diputado. Tomamos nota de sus preguntas. "
                     "Adelante, diputada Larisa. Gracias, diputado. Eh, solamente para dejar " + "constancia " * 40, 930)
        self.assertEqual([["roger"], ["larisa"]], [n for _i, _k, n, _t in lt.called(words)])
        got, _alike = lt.turns(words, "Roger Torres", roster=["Roger Torres Peniche", "Larisa Acosta Escalante"])
        self.assertTrue(got and 930 < got[0][0] < 945, got)       # the only Roger in the roster
        self.assertEqual([], lt.turns(words, "Roger Torres")[0])  # a given name alone, with no roster: never

    def test_adelante_run_into_the_reply_unstopped(self):
        from src import latam_turns as lt
        words = said("si es de aprobarse el dictamen. Presidente Sí, adelante diputada Pérez Reyes Gracias, solamente "
                     "para efectos de información " + "de las personas " * 30 + "Gracias, diputada. Pasamos al punto.", 500)
        self.assertEqual([["perez", "reyes"]], [n for _i, _k, n, _t in lt.called(words)])
        got, _alike = lt.turns(words, "Ana Georgina Pérez Reyes")
        self.assertTrue(got and 500 < got[0][0] < 510, got)
        # and as the Mini heard it the second time: "Presidenta. Sí, adelante eh diputada Pérez Reyes. Gracias."
        words = said("Presidenta. Sí, adelante eh diputada Pérez Reyes. Gracias. Solamente para efectos " + "de ella " * 30, 0)
        self.assertEqual([["perez", "reyes"]], [n for _i, _k, n, _t in lt.called(words)])
        # but not a title and name in the chair's own sentence: "adelante diputada Pérez Reyes con su propuesta"
        self.assertEqual([], lt.called(said("Sí, adelante diputada Pérez Reyes con su propuesta de hoy.", 0)))


class MurciaGroupCalls(unittest.TestCase):
    """22 December 2026: Murcia's committee chair calls each group's member without "la palabra"."""

    WORDS = [(t * 1.0, x) for t, x in enumerate(
        "Muchas gracias. Por el grupo parlamentario Vox, doña María José Ruiz. Muchas gracias, presidente. Señorías, "
        "hoy hablamos de sanidad. Por el grupo parlamentario Popular, doña María Marín. Gracias, presidente.".split())]

    def test_each_member_from_their_thanks_to_the_next_call(self):
        self.assertEqual([(11.0, 24.0)], yt.turns_group(self.WORDS, "María José Ruiz Díaz"))
        self.assertEqual([(27.0, 27.0 + yt.OPEN_END)], yt.turns_group(self.WORDS, "María Marín Martínez"))

    def test_someone_else_or_no_thanks_is_no_call(self):
        self.assertEqual([], yt.turns_group(self.WORDS, "Juan Pérez"))
        words = [(t * 1.0, x) for t, x in enumerate("el grupo parlamentario Vox, doña María José Ruiz. Y además".split())]
        self.assertEqual([], yt.turns_group(words, "María José Ruiz Díaz"))

    def test_only_murcia_reads_them(self):
        self.assertEqual({"es-mu-com"}, yt.GROUP_CALLED)


class JaliscoDottedDates(unittest.TestCase):
    """22 December 2026: Jalisco's titles end "| 18.12.26.", which no date form read."""

    def test_the_plenary_and_its_committees(self):
        day = datetime.date(2026, 12, 18)
        listed = [("a", "📍EN VIVO: Comisión de Movilidad y Transporte | 18.12.26."),
                  ("b", "📍EN VIVO: Sesión Extraordinaria No. 113 | 18.12.26."), ("c", "Sesión | 8.12.26.")]
        self.assertEqual({"a", "b"}, {v for v, _t in yt.on_day(listed, day, "mx-jal")})
        self.assertEqual({"a", "b"}, {v for v, _t in yt.on_day(listed, day, "mx-jal-com")})

