"""Spanish chambers fetched from their own YouTube channels (src/es_youtube.py), 4 December 2026. Caption
shapes as YouTube served them for the Asamblea Regional de Murcia's sitting of 11 November 2026; no network."""

import re
import datetime
import unittest

from src import es_youtube as yt
from src import file_clips as fc


def captions(text_at):
    """[(seconds, text)] -> json3 with one word per segment."""
    events = []
    for t, text in text_at:
        events.append({"tStartMs": int(t * 1000),
                       "segs": [{"utf8": w + " ", "tOffsetMs": k * 300} for k, w in enumerate(text.split())]})
    return {"events": events}


SITTING = yt.words_of(captions([
    (1000, "que por el grupo parlamentario Vox formulará don Rubén Martínez Alpañez, que tiene la palabra."),
    (1020, "Hola, señor López Miras, la huelga de hoy"),
    (1120, "Muchas gracias. Señor presidente, tiene la palabra para contestar."),
    (1220, "Gracias, señor Martínez Alpañez. tiene la palabra para repreguntar o replicar."),
    (1400, "Gracias, señor presidente. Tiene la palabra para dúplica."),
    (3600, "Ruo silencio, señorías. Señor Martínez Nieto tiene la palabra. Quiero comenzar"),
    (4050, "La palabra escena despista, pero pretende desarrollar."),
    (4100, "Gracias, señor Antelo. El señor presidente tiene la palabra."),
]))


class Turns(unittest.TestCase):
    def test_the_floor_given_to_the_member(self):
        got = yt.turns(SITTING, "Rubén Martínez Alpañez")
        self.assertEqual([(round(a), round(b)) for a, b in got], [(1005, 1122), (1223, 1401)])

    def test_another_member_of_the_same_first_surname_is_not_them(self):
        self.assertNotIn(3604, [round(a) for a, _b in yt.turns(SITTING, "Rubén Martínez Alpañez")])

    def test_thanks_before_the_president_is_given_the_floor(self):
        self.assertEqual(yt.turns(SITTING, "José Ángel Antelo"), [])

    def test_the_sitting_by_its_day_in_the_title(self):
        listing = [("a", "20261111 SESIÓN PLENARIA"), ("b", "20261111 Comisión de Economía"),
                   ("c", "PLE DEL PARLAMENT de dia 17/11/2026 a les 10:00 hores"), ("d", "Plens 03/12/26 09:00"),
                   ("e", "Sesión Plenaria - 3/12/2026"), ("f", "Sesión Plenaria - 13/12/2026")]
        self.assertEqual([i for i, _t in yt.on_day(listing, datetime.date(2026, 11, 11))], ["a", "b"])
        self.assertEqual([i for i, _t in yt.on_day(listing, datetime.date(2026, 11, 17))], ["c"])
        self.assertEqual([i for i, _t in yt.on_day(listing, datetime.date(2026, 12, 3))], ["d", "e"])

    def test_a_link_with_times(self):
        self.assertEqual(yt.linked("clip <https://www.youtube.com/watch?v=TbilEaNcwTk> from 17:00 to 18:40"),
                         ("TbilEaNcwTk", 1020.0, 1120.0))
        self.assertEqual(yt.linked("clip https://youtu.be/TbilEaNcwTk?t=1020 to 18:40"), ("TbilEaNcwTk", 1020.0, 1120.0))
        self.assertIsNone(yt.linked("clip Rubén Martínez Alpañez on 11 November, Murcia"))


class Requests(unittest.TestCase):
    def test_by_name_and_day(self):
        def speeches(cc, day, name):
            self.assertEqual((cc, day), ("es-mu", datetime.date(2026, 11, 11)))
            return [{"video": "TbilEaNcwTk", "title": "20261111 SESIÓN PLENARIA", "at": 1005.0, "end": 1121.0}]
        req = fc.es_yt_floor({"text": "clip Rubén Martínez Alpañez on 11 November, Murcia"}, None,
                             today=datetime.date(2026, 12, 4), src={}, speeches=speeches)
        self.assertEqual((req["kind"], req["country"], req["video"]), ("es-youtube", "es-mu", "TbilEaNcwTk"))
        self.assertEqual((req["from_s"], req["to_s"]), (1005.0, 1123.0))   # from after the handover
        self.assertEqual(req["date"], "2026-11-11")                        # the sitting, not today
        self.assertEqual(req["member"]["house"], "Asamblea Regional de Murcia")

    def test_a_link_from_a_chambers_own_channel_only(self):
        req = fc.es_yt_floor({"text": "clip https://www.youtube.com/watch?v=SdJiBzSiQI8 from 1:00:00 to 1:02:00"},
                             None, src={}, channel_of=lambda v: "UCeaOTM-Usz7hp4t43t6Kt2A")
        self.assertEqual((req["country"], req["from_s"], req["to_s"]), ("es-ct", 3600.0, 3720.0))
        self.assertIsNone(fc.es_yt_floor({"text": "clip https://www.youtube.com/watch?v=abcdefghijk from 1:00 to 2:00"},
                                         None, src={}, channel_of=lambda v: "UCsomeoneelse"))

    def test_the_chambers_are_named(self):
        self.assertEqual(fc.named_country("clip X on 17 November, Baleares"), "es-ib")
        self.assertEqual(fc.named_country("clip X on 3 December, Catalunya"), "es-ct")

    def test_catalonias_floor_is_its_plens_not_a_press_conference(self):
        listed = [("p", "Conferències de premsa 18/12/26 12:45"), ("i", "Actes institucionals 18/12/26 06:00"),
                  ("a", "Plens 18/12/26 09:00"), ("c", "Comissions 18/12/26 10:00")]
        read = []
        yt.speeches("es-ct", datetime.date(2026, 12, 18), "Salvador Illa", list_fn=lambda c: listed,
                    captions_fn=lambda v, lang, f: read.append(v) or [], facts_fn=lambda v, lang=None: (None, 100.0))
        self.assertEqual(["a"], read)
        self.assertEqual(fc.named_country("clip X on 3 December, Castilla-La Mancha"), "es-cm")



# Argentina, 5 December 2026: the chair names the member after "tiene la palabra" (the Legislatura del
# Neuquén's sitting of 3 December 2026, as its captions read)
NEUQUEN = yt.words_of(captions([
    (3250, "Dios. Tiene la palabra el diputado Darío Peralta. Gracias, presidenta. Buenos días"),
    (3261, "diputado. Tiene la palabra, diputada Paola Cabeza. Gracias, presidenta."),
    (3438, "primero. Tiene la palabra diputado Dario Peralta. Gracias, presidenta. Permítame"),
    (3491, "diputado. Tiene la palabra, diputada Lorena Parrili. Gracias, presidenta."),
    (3756, "homenaje. Tiene la palabra. La palabra, diputada Moni Huanque. Gracias, presidenta."),
    (4322, "Aprobado. Tiene la palabra el señor presidente del bloque. Gracias."),
    (4372, "diputado. Tiene la palabra el diputado Darío Martínez. Gracias, señora presidenta"),
]))


class Argentina(unittest.TestCase):
    def test_named_after_the_handover(self):
        got = yt.turns(NEUQUEN, "Darío Peralta", after=True)
        self.assertEqual([(round(a), round(b)) for a, b in got], [(3253, 3262), (3441, 3492)])   # accent folded
        self.assertEqual(yt.turns(NEUQUEN, "Darío Peralta"), [])        # Spain's order finds nothing here

    def test_a_repeated_handover_is_one(self):
        got = yt.turns(NEUQUEN, "Moni Huanque", after=True)
        self.assertEqual(len(got), 1)
        self.assertEqual(round(got[0][1]), 4323)

    def test_the_sittings_last_turn_ranks_below_one_with_an_end(self):
        got = yt.speeches("ar-q", datetime.date(2026, 12, 3), "Darío Martínez",
                          list_fn=lambda ch: [("v1", "27a. SESIÓN ORDINARIA, jueves 03 de Diciembre de 2026")],
                          captions_fn=lambda v, lang, f: NEUQUEN + yt.words_of(captions([
                              (5000, "Tiene la palabra el diputado Darío Martínez. Gracias.")])))
        self.assertEqual([round(g["at"]) for g in got], [4375, 5003])     # 4375-5000 ended; 5003 open

    def test_titles_as_the_argentine_channels_write_the_day(self):
        day = datetime.date(2026, 11, 26)
        for title in ("35ª SESIÓN ORDINARIA LEGISLATIVA 26  DE NOVIEMBRE DE 2026", "SESIÓN 26-11-26",
                      "Sesión Legislatura de Río Negro del 26-11-2026", "26/11/2026 - Sesión de la Cámara",
                      "SESIÓN ORDINARIA 26_11_2026", "13ª Sesión Período Ordinario - 26 de Noviembre 2026."):
            self.assertEqual(len(yt.on_day([("v", title)], day)), 1, title)
        self.assertEqual(yt.on_day([("v", "SESIÓN 126-11-26")], day), [])

    def test_the_members_own_video_is_the_whole_speech(self):
        listed = [("a", "Diputada Moreau, Cecilia - UxP - Sesión Preparatoria 02-12-2026"),
                  ("b", "SESIÓN PREPARATORIA: 2 de diciembre de 2026 - Diputados Argentina")]
        got = yt.speeches("ar-dip", datetime.date(2026, 12, 2), "Cecilia Moreau", list_fn=lambda ch: listed,
                          captions_fn=lambda *a: self.fail("no captions needed"), facts_fn=lambda v, lang: (None, 122.0))
        self.assertEqual(got, [{"video": "a", "title": listed[0][1], "at": 0.0, "end": 122.0, "whole_video": True}])

    def test_an_undated_channel_goes_by_the_videos_own_day(self):
        listed = [("a", "19ª Sesión Ordinaria"), ("b", "18ª Sesión Ordinaria"), ("c", "Reconocimiento")]
        days = {"a": datetime.date(2026, 12, 3), "b": datetime.date(2026, 11, 26)}
        got = yt.speeches("ar-w-dip", datetime.date(2026, 11, 26), "Darío Peralta", list_fn=lambda ch: listed,
                          captions_fn=lambda v, lang, f: NEUQUEN if v == "b" else [],
                          facts_fn=lambda v, lang: (days.get(v), 9000.0))
        self.assertEqual({g["video"] for g in got}, {"b"})

    def test_which_chamber_a_message_names(self):
        for text, cc in (("clip Cecilia Moreau on 2 December, Diputados Argentina", "ar-dip"),
                         ("clip X on 3 December, Senado de la Nación", "ar-sen"),
                         ("clip X on 3 December, Legislatura de Córdoba", "ar-x"),
                         ("clip X on 26 November, Senado bonaerense", "ar-b-sen"),
                         ("clip X on 3 December, Neuquén", "ar-q"),
                         ("clip X on 2 December, Argentina", "ar"),
                         ("clip X on 3 December, Legislatura de La Rioja", "ar-f"),
                         ("clip X on 3 December, Parlamento de La Rioja", "es-ri"),
                         ("clip X, Parlamento de Andalucía, diputada por Córdoba", "es-an"),
                         ("clip Rubén Martínez Alpañez on 11 November, Murcia", "es-mu")):
            self.assertEqual(fc.named_country(text), cc, text)

    def test_the_bloc_from_the_national_roster(self):
        import sqlite3
        from src import ar_store
        conn = sqlite3.connect(":memory:")
        ar_store.ensure_schema(conn)
        for key, chamber, name, bloc in (("dip/1", "diputados", "MOREAU, CECILIA", "UNIN POR LA PATRIA"),
                                         ("dip/2", "diputados", "BREGMAN, MYRIAM", "PTS-FRENTE DE IZQUIERDA Y DE TRABAJADORES UNIDAD"),
                                         ("sen/1", "senado", "ABAD, MAXIMILIANO", "UCR - UNIÓN CÍVICA RADICAL"),
                                         ("dip/3", "diputados", "PEREZ, ANA", "UN BLOQUE NUEVO")):
            conn.execute("INSERT INTO ar_members (member_key, chamber, name, bloc, current) VALUES (?,?,?,?,1)",
                         (key, chamber, name, bloc))
        self.assertEqual(fc._ar_party(conn, "ar-dip", "Cecilia Moreau"), "UxP")       # its accents lost, still read
        self.assertEqual(fc._ar_party(conn, "ar-dip", "Myriam Bregman"), "FIT-U")
        self.assertEqual(fc._ar_party(conn, "ar-sen", "Maximiliano Abad"), "UCR")
        self.assertEqual(fc._ar_party(conn, "ar-dip", "Ana Pérez"), "")                # a bloc not known: none
        self.assertEqual(fc._ar_party(conn, "ar-q", "Darío Peralta"), "")              # a province: none
        req = fc.es_yt_floor({"text": "clip Maximiliano Abad on 3 December, Argentina"}, conn,
                             today=datetime.date(2026, 12, 5), src={},
                             speeches=lambda cc, d, n, **_: [{"video": "v", "title": "SESIÓN 03-12-26", "at": 10.0,
                                                         "end": 100.0, "cc": cc}])
        self.assertEqual((req["country"], req["member"]["party"]), ("ar-sen", "UCR"))   # the roster chose the Senate


def said(text, t0=0.0, step=0.5):
    return [(t0 + k * step, w) for k, w in enumerate(text.split())]


class UnitedStates(unittest.TestCase):
    """The state and territorial chambers on their own YouTube channels (5 December 2026)."""

    def test_the_chair_recognises_by_name_either_side(self):
        words = (said("The chair recognizes Senator Smith. Thank you, Mr. President. I rise today " * 1, 0.0)
                 + said("for twelve seconds of speech about the bill before us here today and more", 10.0)
                 + said("Representative Lee, you are recognized. Thank you.", 40.0)
                 + said("words of hers go on and on for a good while longer still", 45.0)
                 + said("The gentleman from Ames is recognized.", 90.0))
        smith = yt.turns_en(words, "John Smith")
        self.assertEqual(len(smith), 1)
        self.assertAlmostEqual(smith[0][0], 3.0)         # half a second into the word after "Smith."
        self.assertAlmostEqual(smith[0][1], 42.0)        # the next recognition
        lee = yt.turns_en(words, "Ann Lee")
        self.assertEqual(len(lee), 1)
        self.assertAlmostEqual(lee[0][0], 43.0)          # after "recognized." (42.0), not after "Lee,"
        self.assertAlmostEqual(lee[0][1], 92.5)
        self.assertEqual(yt.turns_en(words, "Pat Jones"), [])

    def test_month_first_titles_and_shared_channels(self):
        day = datetime.date(2026, 12, 3)
        listed = [("a", "House Session - 12/3/2026"), ("b", "MS Senate Floor - 3 December, 2026"),
                  ("c", "MS House Floor - December 3, 2026"), ("d", "Committee - 3/12/2026")]
        self.assertEqual([i for i, _t in yt.on_day(listed, day, "us-mi-house")], ["a", "b", "c"])
        self.assertEqual([i for i, _t in yt.on_day(listed, day, "us-ms-sen")], ["b"])
        self.assertEqual([i for i, _t in yt.on_day(listed, day, "us-ms-house")], ["a", "c"])
        # a Spanish channel still reads day first
        self.assertEqual([i for i, _t in yt.on_day([("d", "Pleno 3/12/2026")], day, "es-mu")], ["d"])

    def test_naming_a_state_chamber(self):
        for text, cc in (("clip Jane Doe on 3 December, Michigan House", "us-mi-house"),
                         ("clip Sen. Bob Roe on 2 December, Georgia State Senate", "us-ga-sen"),
                         ("clip Ann Lee, Maryland House of Delegates", "us-md-house"),
                         ("clip Ann Lee, West Virginia House of Delegates", "us-wv-house"),
                         ("clip Ann Lee on 4 December, Guam Legislature", "us-gu"),
                         ("clip Ana Ruiz, Senado de Puerto Rico", "us-pr-sen"),
                         ("clip Ann Lee, New Mexico House", "us-nm-house"),
                         ("clip Ann Lee, New York State Assembly", "us-ny-asm"),
                         ("clip Steny Hoyer on 2 December, Congress", "us"),
                         ("clip Laura Hernández on 19 November, Mexico", "mx")):
            self.assertEqual(fc.named_country(text), cc, text)
        self.assertEqual(fc._asked_name("clip Sen. Bob Roe on 2 December, Georgia State Senate"), "Bob Roe")

    def test_a_state_off_youtube_takes_a_file_with_the_warning(self):
        src = {"us-fl-sen": {"name": "Florida Senate", "host": "The Florida Channel", "advocacy": "banned",
                             "advocacy_quote": "not for advocacy"}}
        with self.assertRaises(ValueError) as e:
            fc.us_state_floor({"text": "clip Ann Lee on 3 December, Florida Senate"}, None, src=src)
        self.assertIn("The Florida Channel", str(e.exception))
        self.assertIn("Warning: Florida Senate's video terms ban political or advocacy use", str(e.exception))
        self.assertIsNone(fc.us_state_floor({"text": "clip Ann Lee on 3 December, Michigan House"}, None, src=src))

    def test_a_state_on_youtube_by_name_and_day(self):
        import sqlite3
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE uss_people (state TEXT, name TEXT, party TEXT, chamber TEXT)")
        conn.execute("INSERT INTO uss_people VALUES ('ny', 'Andrea Stewart-Cousins', 'Democratic', 'upper')")
        src = {"us-ny-sen": {"name": "New York State Senate", "advocacy": "banned", "advocacy_quote": "Rule XVI"}}
        req = fc.es_yt_floor({"text": "clip Senator Andrea Stewart-Cousins on 3 December, New York State Senate"},
                             conn, today=datetime.date(2026, 12, 5), src=src,
                             speeches=lambda cc, d, n: [{"video": "v", "title": "Session - 12/03/2026", "at": 10.0,
                                                         "end": 100.0}])
        self.assertEqual(req["country"], "us-ny-sen")
        self.assertEqual(req["member"]["party"], "Democratic")
        self.assertIn("Warning: New York State Senate's video terms", req["found"])


class NorthernIreland(unittest.TestCase):
    """The Northern Ireland Assembly's plenaries on its own channel: the Speaker's "I call" (5 December 2026)."""

    def test_the_speaker_calls_the_member_after_the_call(self):
        words = (said("Thank you, Deborah. I call Connie Egan. Thank you, Principal Deputy Speaker.", 0.0)
                 + said("words of hers go on and on for a good while longer still", 10.0)
                 + said("Thank you, Connie. I call Deborah Erskin. Thank you. Question two.", 40.0))
        egan = yt.turns_en(words, "Connie Egan", called=True)
        self.assertEqual(len(egan), 1)
        self.assertAlmostEqual(egan[0][0], 4.0)          # half a second into the word after "Egan."
        self.assertAlmostEqual(egan[0][1], 42.0)         # the next "I call" ("call" at 42.0)
        # "Thank you, Deborah." before a call is the member just heard, not the one called
        erskin = yt.turns_en(words, "Deborah Erskin", called=True)
        self.assertEqual(len(erskin), 1)
        self.assertGreater(erskin[0][0], 42.0)
        # the American "recognize" is not the Speaker's handover
        self.assertEqual(yt.turns_en(words, "Connie Egan"), [])

    def test_day_first_titles(self):
        day = datetime.date(2026, 12, 1)
        listed = [("c", "Committee for Health - Tuesday 01 December 2026"),
                  ("p", "Plenary Session - Tuesday 01 December 2026"),
                  ("x", "Plenary Session - Monday 30 November 2026"), ("y", "Plenary Session - 11 December 2026")]
        self.assertEqual([i for i, _t in yt.on_day(listed, day, "gb-nir")], ["p", "c"])

    def test_naming_the_assembly(self):
        for text in ("clip Cara Hunter on 1 December, Northern Ireland Assembly", "clip Cara Hunter MLA",
                     "clip Cara Hunter on 1 December, Stormont"):
            self.assertEqual(fc.named_country(text), "gb-nir", text)
        self.assertEqual(fc.named_country("clip Heather Anderson, Holyrood"), "gb-sct")

    def test_every_reply_carries_the_terms_warning(self):
        entry = fc.sources()["gb-nir"]
        self.assertEqual((entry["fetch"], entry["channel"]), ("youtube", yt.CHANNELS["gb-nir"][0]))
        self.assertIn("without formal agreement", fc.terms_warning(entry))
        self.assertTrue(fc.terms_warning(entry).startswith(" Warning: the Assembly's"))
        self.assertEqual(fc.settings("gb-nir", entry)["logo"], False)

    def test_the_plenary_found_first_ends_the_search(self):
        heard = said("Thank you. I call Cara Hunter to move the motion. words of hers go on and on " * 3, 0.0)
        asked = []

        def captions(video, lang, folder):
            asked.append(video)
            return heard

        listed = [("c", "Committee for Health, Tuesday 1 December 2026"),
                  ("p", "Plenary Session - Tuesday 01 December 2026")]
        got = yt.speeches("gb-nir", datetime.date(2026, 12, 1), "Cara Hunter", list_fn=lambda _c: listed,
                          captions_fn=captions, facts_fn=lambda *_a: (None, None))
        self.assertEqual(asked, ["p"])
        self.assertEqual({g["video"] for g in got}, {"p"})



class SecondChambers(unittest.TestCase):
    """The Bundestag, the Bundesrat, the Senat RP and the Senado Federal on their own channels (5 December 2026)."""

    def test_german_chairs_name_either_side_of_das_wort(self):
        words = (said("Vielen Dank, Frau Kollegin Schmidt. Als Nächste erteile ich der Abgeordneten Gerit Huy "
                      "das Wort. Bitte sehr. Frau Präsidentin, meine Damen und Herren", 0.0)
                 + said("Danke. Das Wort hat jetzt Frau Ministerin Christine Streichert-Clivot aus dem Saarland. "
                        "Sehr geehrter Herr Präsident", 30.0))
        huy = yt.turns_en(words, "Gerit Huy", marker=yt.MARKERS["de"])
        self.assertEqual(len(huy), 1)
        self.assertAlmostEqual(huy[0][0], 8.0)           # into the word after "Wort." (7.0), not after "Huy" (6.0)
        self.assertAlmostEqual(huy[0][1], 31.0)          # the next "das Wort" ("Wort" at 31.0)
        sc = yt.turns_en(words, "Christine Streichert-Clivot", marker=yt.MARKERS["de-br"])
        self.assertEqual(len(sc), 1)
        self.assertGreater(sc[0][0], 34.0)
        # the member thanked before the handover is not the one given the floor
        self.assertEqual(yt.turns_en(words, "Anna Schmidt", marker=yt.MARKERS["de"]), [])

    def test_polish_marshal_and_proszę_państwa(self):
        words = (said("Dziękuję bardzo. Bardzo proszę, pan senator Brejza. Panie ministrze, proszę państwa, "
                      "to jest ważne", 0.0)
                 + said("Dziękuję. Senator Tomasz Lenz, bardzo proszę. Dziękuję, pani marszałek.", 20.0))
        brejza = yt.turns_en(words, "Krzysztof Brejza", marker=yt.MARKERS["pl-senat"])
        self.assertEqual(len(brejza), 1)
        self.assertAlmostEqual(brejza[0][1], 22.5)       # not ended by "proszę państwa" in the speech
        self.assertEqual(len(yt.turns_en(words, "Tomasz Lenz", marker=yt.MARKERS["pl-senat"])), 1)

    def test_brazilian_chair_and_titles(self):
        words = (said("Obrigado, Senador Paim. Concedo a palavra ao Senador Eduardo Girão. Senhor Presidente", 0.0)
                 + said("Com a palavra o Senador Paulo Paim.", 30.0))
        girao = yt.turns_en(words, "Eduardo Girão", marker=yt.MARKERS["br-senado"])
        self.assertEqual(len(girao), 1)
        before = said("Parabéns, senador Isalc Lucas. Com a palavra, Vossa Excelência. Obrigado, presidente. "
                      "Como adiantei", 0.0) + said("Concedo a palavra ao senador Rogério Marinho.", 30.0)
        lucas = yt.turns_en(before, "Izalci Lucas", marker=yt.MARKERS["br-senado"])
        self.assertEqual(len(lucas), 1)
        self.assertAlmostEqual(lucas[0][0], 4.0)        # into the word after "palavra," (3.0)
        self.assertEqual(yt.turns_en(words, "Paulo Paim", marker=yt.MARKERS["br-senado"])[0][0] > 30, True)
        day = datetime.date(2026, 12, 7)
        listed = [("a", "Ao vivo: CCS debate concorrência – 7/12/26"), ("b", "Ao vivo: Sessão para discursos de "
                  "senadores – 7/12/26"), ("c", "Ao vivo - TV Senado")]
        got = yt.speeches("br-senado", day, "Eduardo Girão", list_fn=lambda _c: listed,
                          captions_fn=lambda *_a: words, facts_fn=lambda *_a: (None, None))
        self.assertEqual({g["video"] for g in got}, {"b"})

    def test_undated_sittings_by_the_videos_own_date(self):
        listed = [("t", "113. Sitzung vom 27.11.2026. TOP II: Haushaltsgesetz 2027"),
                  ("s", "113. Sitzung des Bundestages – LIVE"), ("r", "112. Sitzung des Bundestages – LIVE")]
        dates = {"s": datetime.date(2026, 11, 27), "r": datetime.date(2026, 11, 26)}
        asked = []

        def captions(video, lang, folder):
            asked.append((video, lang))
            return said("Als Nächste erteile ich der Abgeordneten Gerit Huy das Wort. Bitte sehr. " * 4)

        yt.speeches("de", datetime.date(2026, 11, 27), "Gerit Huy", list_fn=lambda _c: listed,
                    captions_fn=captions, facts_fn=lambda v, _l=None: (dates.get(v), None))
        self.assertEqual(asked, [("s", "de")])      # the whole sitting, not its agenda items

    def test_naming_them(self):
        for text, cc in (("clip Gerit Huy on 27 November, Bundestag", "de"),
                         ("clip Boris Rhein on 20 November, Bundesrat", "de-br"),
                         ("clip Krzysztof Brejza, Senat", "pl-senat"),
                         ("clip Łukasz Mejza on 19 November, Sejm", "pl"),
                         ("clip Paulo Paim, Senado Federal", "br-senado"),
                         ("clip Ana Ruiz, Senado de Puerto Rico", "us-pr-sen")):
            self.assertEqual(fc.named_country(text), cc, text)

    def test_the_bundesrat_is_played_as_broadcast_and_tv_senado_warns(self):
        src = fc.sources()
        self.assertEqual(fc.settings("de-br", src["de-br"])["edits"], "playback")
        self.assertIn("propaganda", fc.terms_warning(src["br-senado"]))
        for cc in ("de", "de-br", "pl-senat", "br-senado"):
            self.assertEqual(src[cc]["channel"], yt.CHANNELS[cc][0], cc)


class DominicanRepublicAndGuatemala(unittest.TestCase):
    """The Cámara de Diputados RD and the Congreso de Guatemala on their own channels (5 December 2026)."""

    def test_titles_and_the_name_after_the_handover(self):
        day = datetime.date(2026, 12, 2)
        listed = [("s", "EN VIVO |Segunda Legislatura Ordinaria 2026 Sesión Ordinaria No.028, miércoles 02 de "
                        "diciembre 2026."), ("x", "Sesión Ordinaria No.026, martes 01 de diciembre 2026.")]
        self.assertEqual([i for i, _t in yt.on_day(listed, day, "do")], ["s"])
        self.assertEqual([i for i, _t in yt.on_day([("g", "#EnVivo: 58ª Sesión Ordinaria. 10/11/2026")],
                                                   datetime.date(2026, 11, 10), "gt")], ["g"])
        self.assertTrue(yt.name_after("do") and yt.name_after("gt"))
        words = (said("Bien, tiene la palabra el diputado Wandy Batista.", 0.0)
                 + said("Gracias, presidente. Buenas tardes, colegas todos. " * 3, 4.0)
                 + said("Ahora tiene la palabra el colega Paulino.", 40.0))
        self.assertEqual(len(yt.turns(words, "Wandy Batista", after=True)), 1)

    def test_naming_them_before_spain(self):
        for text, cc in (("clip Wandy Batista on 2 December, Dominican Republic", "do"),
                         ("clip Ana Pérez on 10 November, Congreso de Guatemala", "gt"),
                         ("clip Blanca Armario on 24 February, Congreso", "es")):
            self.assertEqual(fc.named_country(text), cc, text)
        src = fc.sources()
        self.assertIn("derechos reservados", fc.terms_warning(src["do"]))
        self.assertEqual(fc.terms_warning(src["gt"]), "")


class Replies(unittest.TestCase):
    """What the thread is told (5 December 2026 demos): the warning a sentence of its own, the right title."""

    def test_the_warning_is_its_own_sentence(self):
        got = "Found: Cara Hunter, 2:03:07 into the video" + fc.warned(fc.terms_warning(fc.sources()["gb-nir"])) + "."
        self.assertIn("into the video. Warning: the Assembly's", got)
        self.assertTrue(got.endswith("Check before posting."))
        self.assertEqual(fc.warned(""), "")

    def test_titles_by_chamber(self):
        from src import livewatch as lw
        for house, party, want in (("Northern Ireland Assembly", "Social Democratic and Labour Party",
                                    "SDLP MLA Cara Hunter"),
                                   ("New Hampshire House of Representatives", "Republican",
                                    "Republican Representative Cara Hunter"),
                                   ("Georgia State Senate", "Democratic", "Democratic Senator Cara Hunter"),
                                   ("Maryland House of Delegates", "Democratic", "Democratic Delegate Cara Hunter"),
                                   ("Senado Federal", "PT", "PT Senator Cara Hunter"),
                                   ("Bundestag", "SPD", "SPD MdB Cara Hunter"),
                                   ("Asamblea Regional de Murcia", "PP", "PP MP Cara Hunter")):
            self.assertEqual(lw.who_of({"name": "Cara Hunter", "party": party, "house": house}), want, house)


class LondonAssembly(unittest.TestCase):
    """The London Assembly's plenaries and Mayor's Question Time on its own channel (5 December 2026)."""

    def test_the_chairs_call_not_the_mayors_mention(self):
        words = (said("Back to you, Chair. Assembly Member Russell, please. >> Thank you, Chair, and", 0.0)
                 + said("of the detail of that, Assembly Member Tor, so I'll have to take that away", 20.0)
                 + said("Thank you. >> Assembly member Tor please. >> She can get them", 40.0))
        russell = yt.turns_en(words, "Caroline Russell", marker=yt.MARKERS["gb-lon"])
        self.assertEqual(len(russell), 1)
        self.assertAlmostEqual(russell[0][1], 42.0)      # the Chair's next call, not the Mayor's mention at 24
        tor = yt.turns_en(words, "Lord Tor", marker=yt.MARKERS["gb-lon"])
        self.assertEqual(len(tor), 1)
        self.assertGreater(tor[0][0], 42.0)

    def test_naming_and_title(self):
        from src import livewatch as lw
        self.assertEqual(fc.named_country("clip Susan Hall at Mayor's Question Time on 19 November"), "gb-lon")
        self.assertEqual(fc.named_country("clip Caroline Russell on 3 December, London Assembly"), "gb-lon")
        self.assertEqual(lw.who_of({"name": "Susan Hall", "party": "Conservative", "house": "London Assembly"}),
                         "Conservative AM Susan Hall")
        self.assertEqual(fc.sources()["gb-lon"]["channel"], yt.CHANNELS["gb-lon"][0])

    def test_the_member_not_the_mayors_answer(self):
        words = said("Assembly Member Hall, please. >> Mr Mayor, why did you not listen when your members lobby you?"
                     " Will you now?", 0.0) + said(">> I'm talking about the concessions. So we're very proud", 30.0) \
            + said("Assembly Member Russell, please. >>", 300.0)
        got = yt.turns_en(words, "Susan Hall", marker=yt.MARKERS["gb-lon"], one_voice=True)
        self.assertLessEqual(got[0][1], 30.0)

    def test_a_turn_is_held_to_fifteen_minutes(self):
        words = said("Assembly Member Russell, please. >> Thank you", 0.0) + said("Assembly Member Hall, please. >>",
                                                                              4000.0)
        got = yt.turns_en(words, "Caroline Russell", marker=yt.MARKERS["gb-lon"])
        self.assertAlmostEqual(got[0][1] - got[0][0], yt.LONGEST_TURN)


class EuropeanParliament(unittest.TestCase):
    """The European Parliament's debates streamed whole on its own channel (5 December 2026)."""

    def test_the_name_before_the_change_of_speaker(self):
        words = (said("Thank you, Commissioner. The next speaker is Pascual de la Parte. >> President, Commissioner,", 0.0)
                 + said("of the Union. Thank you very much. >> Thank you. Susanna Ceccardi. >> Thank you, President.", 60.0)
                 + said("all of us. >> Thank you. And I give the floor to Mr. Tonin. >> Colleagues,", 120.0))
        parte = yt.turns_en(words, "Pascual de la Parte", marker=yt.MARKERS["eu"])
        self.assertEqual(len(parte), 1)
        self.assertGreater(parte[0][0], 6.0)                # from the speech, not the chair's handover
        self.assertLess(parte[0][1], 67.0)                  # to the chair's "Thank you"
        self.assertEqual(len(yt.turns_en(words, "Susanna Ceccardi", marker=yt.MARKERS["eu"])), 1)
        self.assertEqual(len(yt.turns_en(words, "Alessandro Tonin", marker=yt.MARKERS["eu"])), 1)

    def test_naming_credit_and_title(self):
        from src import livewatch as lw
        self.assertEqual(fc.named_country("clip David McAllister on 24 November, European Parliament"), "eu")
        self.assertEqual(lw.who_of({"name": "David McAllister", "party": "", "house": "European Parliament"}),
                         "David McAllister")
        self.assertEqual(lw.who_of({"name": "David McAllister", "party": "EPP", "house": "European Parliament"}),
                         "EPP MEP David McAllister")
        self.assertEqual(fc.sources()["eu"]["channel"], yt.CHANNELS["eu"][0])


    def test_the_credit_names_the_sittings_year(self):
        import datetime
        import sqlite3
        req = fc.es_yt_floor({"text": "clip David McAllister on 24 November, European Parliament"},
                             sqlite3.connect(":memory:"), today=datetime.date(2026, 12, 5),
                             speeches=lambda cc, d, n: [{"video": "6Zj_v-xPT1s", "title": "MEPs address",
                                                         "at": 1540.0, "end": 1616.0}])
        self.assertEqual(req["settings"]["credit"], "© European Union, 2026 – Source: European Parliament")
        self.assertNotIn("{year}", req["settings"]["post_credit"])


class CanadianProvinces(unittest.TestCase):
    """Ontario, Alberta and Manitoba on their own channels, the Speaker's call by riding (5 December 2026)."""

    RIDINGS = ["Hamilton Mountain", "Hamilton Centre", "Hamilton West—Ancaster—Dundas", "Milton",
               "Ottawa West—Nepean", "Ottawa Centre", "Brampton West", "Waterloo"]

    def test_the_riding_heard_is_theirs_more_than_any_other(self):
        words = (said("Thank you. >> Recognize the member for Hamilton West, Hester Dundas. Uh last week we", 0.0)
                 + said("voted this down. >> Minister of Health. >> Thank you, Speaker.", 60.0)
                 + said("I recognize the member for Ottawa West Virginia. >> This is a serious issue,", 120.0)
                 + said("Member for Waterl. [applause] >> Thank you very much, Madam Speaker.", 180.0))
        shaw = yt.turns_riding(words, "Hamilton West—Ancaster—Dundas", self.RIDINGS)
        self.assertEqual(len(shaw), 1)
        self.assertLess(shaw[0][1], 62.0)                      # to the Speaker's "Minister of Health."
        self.assertEqual(yt.turns_riding(words, "Milton", self.RIDINGS), [])
        self.assertEqual(len(yt.turns_riding(words, "Ottawa West—Nepean", self.RIDINGS)), 1)
        self.assertEqual(yt.turns_riding(words, "Ottawa Centre", self.RIDINGS), [])
        self.assertEqual(yt.turns_riding(words, "Brampton West", self.RIDINGS), [])
        self.assertEqual(len(yt.turns_riding(words, "Waterloo", self.RIDINGS)), 1)

    def test_titles_dated_three_ways(self):
        import datetime
        listed = [("a", "2026-12-03 Question Period"), ("b", "December 2nd, 2026 - Afternoon Session"),
                  ("c", "House Broadcast - November 23, 2026")]
        self.assertEqual(yt.on_day(listed, datetime.date(2026, 12, 3), "ca-on"), [listed[0]])
        self.assertEqual(yt.on_day(listed, datetime.date(2026, 12, 2), "ca-ab"), [listed[1]])
        self.assertEqual(yt.on_day(listed, datetime.date(2026, 11, 23), "ca-mb"), [listed[2]])

    def test_the_member_is_found_on_the_roster(self):
        import datetime
        import sqlite3
        from src import livewatch as lw
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE prov_members (prov TEXT, member_key TEXT, name TEXT, riding TEXT, party TEXT, "
                     "sitting INTEGER)")
        conn.executemany("INSERT INTO prov_members VALUES ('on', ?, ?, ?, ?, 1)",
                         [("1", "Sandy Shaw", "Hamilton West—Ancaster—Dundas", "NDP"),
                          ("2", "Monica Ciriello", "Hamilton Mountain", "PC")])
        asked = []
        req = fc.es_yt_floor({"text": "clip Sandy Shaw on 3 December, Ontario"}, conn, today=datetime.date(2026, 12, 5),
                             speeches=lambda cc, d, n, **kw: asked.append(kw) or [
                                 {"video": "TdrMcV21pzY", "title": "2026-12-03 Question Period", "at": 2225.0,
                                  "end": 2327.0}])
        self.assertEqual(asked[0]["riding"], "Hamilton West—Ancaster—Dundas")
        self.assertEqual(req["member"]["party"], "NDP")
        self.assertEqual(lw.who_of(req["member"]), "NDP MPP Sandy Shaw")
        with self.assertRaises(ValueError):
            fc.es_yt_floor({"text": "clip Doug Ford on 3 December, Ontario"}, conn, today=datetime.date(2026, 12, 5),
                           speeches=lambda cc, d, n, **kw: [])


class RestOfLatinAmerica(unittest.TestCase):
    """Chile, Colombia, Peru, Ecuador, Honduras, Panama, El Salvador, Uruguay, Bolivia and Paraguay (5 December 2026)."""

    def test_named(self):
        for text, cc in (("clip Diego Schalper on 4 November, Chile", "cl"), ("clip X on 2 December, Senado de Chile", "cl-sen"),
                         ("clip X on 2 December, Colombia", "co"), ("clip X on 1 December, Senado de Colombia", "co-sen"),
                         ("clip X on 3 December, Perú", "pe"), ("clip X on 3 December, Ecuador", "ec"),
                         ("clip X on 3 December, Honduras", "hn"), ("clip X on 3 December, Panamá", "pa"),
                         ("clip X on 3 December, El Salvador", "sv"), ("clip X on 2 December, Uruguay", "uy"),
                         ("clip X on 3 December, Bolivia", "bo"), ("clip X on 7 October, Senado del Paraguay", "py-sen"),
                         ("clip X on 5 November, Paraguay", "py-dip")):
            self.assertEqual(fc.named_country(text), cc, text)
            self.assertIn(cc, yt.CHANNELS)
            self.assertTrue(yt.name_after(cc))

    def test_titles_dated(self):
        import datetime
        cases = (("cl", "Sesión de Sala N°88 - Miércoles 4 noviembre 2026", datetime.date(2026, 11, 4)),
                 ("cl-sen", "Sesión de Sala Ordinaria - 02 de Diciembre 2026", datetime.date(2026, 12, 2)),
                 ("co", "Plenaria Cámara de Representantes: Proyectos de Ley  - 01/12/2026", datetime.date(2026, 12, 1)),
                 ("co-sen", "PLENARIA  DEL SENADO DE LA REPÚBLICA - 1 DE DICIEMBRE 2026", datetime.date(2026, 12, 1)),
                 ("pe", "🔴EN VIVO: Sesión del Pleno de la Cámara de Diputados l 04 DE DICIEMBRE", datetime.date(2026, 12, 4)),
                 ("bo", "13° Sesión Ordinaria Cámara de Diputados 03/12/2026", datetime.date(2026, 12, 3)),
                 ("py-sen", "SESIÓN ORDINARIA DE LA CÁMARA DE SENADORES - 07/10/2026", datetime.date(2026, 10, 7)))
        for cc, title, day in cases:
            listed = [(i, t) for i, t in [("v", title)] if re.search(yt.SITTING[cc], t, re.I)]
            self.assertEqual(yt.on_day(listed, day, cc), [("v", " ".join(title.split()))], cc)


class LatinAmericasLast(unittest.TestCase):
    """Costa Rica, the Uruguayan and Bolivian senates, Nicaragua and Venezuela (5 December 2026)."""

    def test_named(self):
        for text, cc in (("clip X on 3 December, Costa Rica", "cr"), ("clip X on 2 December, Senado del Uruguay", "uy-sen"),
                         ("clip X on 2 December, Uruguay", "uy"), ("clip X, Senado de Bolivia, 1 December", "bo-sen"),
                         ("clip X on 20 May, Nicaragua", "ni"), ("clip X on 3 December, Venezuela", "ve")):
            self.assertEqual(fc.named_country(text), cc, text)
            self.assertIn(cc, yt.CHANNELS)
            self.assertTrue(yt.name_after(cc))
            self.assertIn(cc, fc.sources())

    def test_titles_dated(self):
        import datetime
        cases = (("cr", "Plenario Legislativo, Sesión Ordinaria #104, 03 Diciembre 2026", datetime.date(2026, 12, 3)),
                 ("cr", "Plenario Legislativo, Sesión Ordinaria #67, 17 Setiembre 2026", datetime.date(2026, 9, 17)),
                 ("uy-sen", "Sesión de la Cámara de Senadores | 2/12/2026 | República Oriental del Uruguay",
                  datetime.date(2026, 12, 2)),
                 ("ni", "SESIÓN PLENARIA MIÉRCOLES 20 DE MAYO 2026", datetime.date(2026, 5, 20)),
                 ("ve", "Sesión Ordinaria de la Asamblea Nacional de Venezuela - Jueves 03 de diciembre de 2026",
                  datetime.date(2026, 12, 3)))
        for cc, title, day in cases:
            listed = [(i, t) for i, t in [("v", title)] if re.search(yt.SITTING[cc], t, re.I)]
            self.assertEqual(yt.on_day(listed, day, cc), [("v", " ".join(title.split()))], cc)

    def test_committees_and_news_are_not_sittings(self):
        for cc, title in (("cr", "Comisión Permanente Ordinaria de Asuntos Hacendarios, 02 Diciembre 2026"),
                          ("ni", "Noticias Asamblea TV - Viernes 04 de Diciembre 2026"),
                          ("ve", "ASÍ LO VEMOS PODCAST EP #15")):
            self.assertIsNone(re.search(yt.SITTING[cc], title, re.I), title)
        self.assertIn("bo-sen", yt.UNDATED)          # "16ª sesion ordinaria": the video's own date


class DevolvedRoles(unittest.TestCase):

    def test_msp_and_ms(self):
        from src import livewatch as lw
        self.assertEqual(lw.who_of({"name": "Heather Anderson", "party": "SNP", "house": "Scottish Parliament"}),
                         "SNP MSP Heather Anderson")
        self.assertEqual(lw.who_of({"name": "Rhun ap Iorwerth", "party": "Plaid Cymru", "house": "Senedd"}),
                         "Plaid Cymru MS Rhun ap Iorwerth")


class Slovakia(unittest.TestCase):
    """The National Council of the Slovak Republic, from the whole-day streams of its broadcast on "Skrátená
    politika" (5 December 2026): the sitting of 4 December, captions trimmed to the stretches around each "nech
    sa páči"."""

    def words(self):
        import json
        import os
        path = os.path.join(os.path.dirname(__file__), "fixtures", "sk_youtube", "captions-Urd1OmARnGU.json")
        with open(path, encoding="utf-8") as fh:
            return [tuple(w) for w in json.load(fh)]

    def test_the_name_before_nech_sa_paci(self):
        vanco = yt.turns_en(self.words(), "Jozef Vančo", marker=yt.MARKERS["sk"])
        self.assertEqual([413, 2313, 4418, 6944], [round(a) for a, _b in vanco])
        self.assertEqual(549, round(vanco[-1][1] - vanco[-1][0]))   # the rapporteur's turn, to the next handover

    def test_a_speakers_own_paci_is_no_handover(self):
        words = said("Pán poslanec Pročko, nech sa páči. >> Ďakujem. A bude robiť to, čo sa im páči. Koniec.", 0.0)
        self.assertEqual(1, len([i for i in range(len(words)) if yt.mark_paci(words, i)]))

    def test_the_day_is_the_streams_own(self):
        listed = [("L", "LIVE: Národná rada Slovenskej republiky NRSR"),
                  ("U", "Záznam: Národná rada Slovenskej republiky NRSR"),
                  ("P", "Záznam: Národná rada Slovenskej republiky NRSR"),
                  ("x", "Deň 04 - Nahrávka z Poľovníckej chaty v Čifároch")]
        dates = {"L": datetime.date(2026, 12, 5), "U": datetime.date(2026, 12, 4), "P": datetime.date(2026, 12, 3)}
        got = yt.speeches("sk", datetime.date(2026, 12, 4), "Jozef Vančo", list_fn=lambda _c: listed,
                          captions_fn=lambda v, *_a: self.words() if v == "U" else [],
                          facts_fn=lambda v, _l=None: (dates.get(v), None))
        self.assertEqual({"U"}, {g["video"] for g in got})
        self.assertEqual(6944, round(got[0]["at"]))                     # the longest first

    def test_named_and_credited_as_the_councils(self):
        self.assertEqual("sk", fc.named_country("clip Jozef Vančo in the Slovak Parliament on 4 December"))
        src = fc.sources()["sk"]
        self.assertEqual(src["channel"], yt.CHANNELS["sk"][0])
        self.assertEqual("Video: Národná rada SR", src["credit"])


class ScheduledStreams(unittest.TestCase):
    def test_a_stream_not_yet_started_is_passed_over(self):
        listed = [("L", "LIVE: Národná rada Slovenskej republiky NRSR"),
                  ("U", "Záznam: Národná rada Slovenskej republiky NRSR")]

        def facts(video, _lang=None):
            if video == "L":
                raise OSError("ERROR: [youtube] L: Tento priamy prenos sa začne o 2 dni.")
            return datetime.date(2026, 12, 4), None
        got = yt.speeches("sk", datetime.date(2026, 12, 4), "Jozef Vančo", list_fn=lambda _c: listed,
                          captions_fn=lambda v, *_a: said("Pán poslanec Vančo, nech sa páči. Ďakujem za slovo.", 0.0),
                          facts_fn=facts)
        self.assertEqual({"U"}, {g["video"] for g in got})


class CutRetry(unittest.TestCase):
    """A cut the video host refuses once is tried again with fresh addresses (5 December 2026)."""

    def run_cut(self, failures):
        import subprocess
        asked, cuts, waits = [], [], []

        def run(args):
            asked.append(args)
            return "https://v/%d https://a/%d\n" % (len(asked), len(asked))

        def cut(ff, v, a, lo, hi, out):
            cuts.append(v)
            if len(cuts) <= failures:
                raise subprocess.CalledProcessError(8, [ff])
        try:
            yt.fetch_stretch("Urd1OmARnGU", 6940, 6960, "/tmp/x.mp4", "ffmpeg", run=run, cut=cut, sleep=waits.append)
            return cuts, waits, None
        except subprocess.CalledProcessError as e:
            return cuts, waits, e

    def test_a_refusal_is_tried_again_with_fresh_addresses(self):
        cuts, waits, err = self.run_cut(1)
        self.assertIsNone(err)
        self.assertEqual(["https://v/1", "https://v/2"], cuts)
        self.assertEqual([yt.CUT_BACKOFF], waits)

    def test_two_refusals_give_up(self):
        cuts, waits, err = self.run_cut(2)
        self.assertIsNotNone(err)
        self.assertEqual(2, len(cuts))

    def test_a_good_cut_is_not_repeated(self):
        cuts, waits, err = self.run_cut(0)
        self.assertEqual((1, [], None), (len(cuts), waits, err))


class Portugal(unittest.TestCase):
    """The Assembleia da República, from the whole plenaries "Parlapier Político" posts (5 December 2026): the
    plenary of 4 December, captions trimmed to the stretches around each handover."""

    def words(self):
        import json
        import os
        path = os.path.join(os.path.dirname(__file__), "fixtures", "pt_youtube", "captions-EjMXZWEBuKM.json")
        with open(path, encoding="utf-8") as fh:
            return [tuple(w) for w in json.load(fh)]

    def test_the_name_before_faz_favor(self):
        rocha = yt.turns_en(self.words(), "Rui Rocha", marker=yt.MARKERS["pt"])
        self.assertEqual([2943, 3156], [round(a) for a, _b in rocha])

    def test_the_name_after_a_palavra(self):
        words = said("Para o segundo pedido de esclarecimento, dou a palavra à senhora deputada Ana Isabel "
                     "Ferreira. >> Obrigada, senhor presidente.", 0.0)
        self.assertEqual(1, len(yt.turns_en(words, "Ana Isabel Ferreira", marker=yt.MARKERS["pt"])))

    def test_the_plenary_by_its_dated_title(self):
        listed = [("E", "2026 12 04 - Reunião Plenária"), ("q", "2026 12 03 - Reunião Plenária"),
                  ("h", "12/04/2026 - Petitioners' Hearing «Portuguese Nationality»")]
        got = yt.speeches("pt", datetime.date(2026, 12, 4), "Rui Rocha", list_fn=lambda _c: listed,
                          captions_fn=lambda v, *_a: self.words() if v == "E" else [],
                          facts_fn=lambda *_a: (None, None))
        self.assertEqual({"E"}, {g["video"] for g in got})

    def test_named_and_credited_as_artvs(self):
        self.assertEqual("pt", fc.named_country("clip Rui Rocha in the Portuguese Parliament on 4 December"))
        src = fc.sources()["pt"]
        self.assertEqual(src["channel"], yt.CHANNELS["pt"][0])
        self.assertIn("ARTV", src["credit"])

class Queensland(unittest.TestCase):
    """Queensland's Legislative Assembly, from "Queensland Parliament Live" (5 December 2026): the Speaker's
    "I call the member for Redlands" in the morning sitting of 3 December, captions trimmed to four stretches,
    and the seats from Wikipedia's list of members as read that day."""

    HERE = __import__("os").path.join(__import__("os").path.dirname(__file__), "fixtures", "au_qld")

    def words(self):
        import json
        import os
        with open(os.path.join(self.HERE, "captions-VxT8z-XthO4.json"), encoding="utf-8") as fh:
            return [tuple(w) for w in json.load(fh)]

    def roster(self):
        import os
        from src import au_qld
        with open(os.path.join(self.HERE, "wikipedia-members-2026-12-05.html"), encoding="utf-8") as fh:
            return au_qld.parse(fh.read())

    def test_the_roster(self):
        got = self.roster()
        self.assertEqual(93, len(got))
        self.assertIn(("Rebecca Young", "Redlands", "LNP"), got)
        self.assertIn(("David Crisafulli", "Broadwater", "LNP"), got)

    def test_only_the_speakers_call_gives_the_floor(self):
        seats = [s for _n, s, _p in self.roster()]
        young = yt.turns_riding(self.words(), "Redlands", seats, called_only=True)
        # the condolence (to "I call the member from Rochdale"), a question, her speech on the bill; not the
        # Premier's "his leadership as the member for Redlands"
        self.assertEqual([(514, 742), (4128, 4342), (9644, 10146)], [(round(a), round(b)) for a, b in young])
        self.assertEqual([(6020, 6054)], [(round(a), round(b)) for a, b in
                                          yt.turns_riding(self.words(), "Lockyer", seats, called_only=True)])

    def test_a_days_sittings_by_their_titles(self):
        listed = [("a", "Queensland Parliament - Legislative Assembly Live - Thursday 3rd December 2026 - Afternoon Sitting"),
                  ("m", "Queensland Parliament - Legislative Assembly Live - Thursday 3rd December 2026 - Morning Sitting"),
                  ("n", "Queensland Parliament - Legislative Assembly Live - Thursday 19th Nov 2026 - Morning"),
                  ("x", "Queensland Parliament - Legislative Assembly Live")]
        self.assertEqual({"a", "m"}, {i for i, _t in yt.on_day(listed, datetime.date(2026, 12, 3), "au-qld")})
        self.assertEqual(["n"], [i for i, _t in yt.on_day(listed, datetime.date(2026, 11, 19), "au-qld")])
        seats = [s for _n, s, _p in self.roster()]
        got = yt.speeches("au-qld", datetime.date(2026, 12, 3), "Rebecca Young", list_fn=lambda _c: listed,
                          captions_fn=lambda v, *_a: self.words() if v == "m" else [],
                          facts_fn=lambda *_a: (None, None), riding="Redlands", ridings=seats)
        self.assertEqual(("m", 9644), (got[0]["video"], round(got[0]["at"])))

    def test_the_request_plays_as_broadcast(self):
        self.assertEqual("au-qld", fc.named_country("clip Rebecca Young in the Queensland Parliament on 3 December"))
        asked = []
        req = fc.es_yt_floor({"text": "clip Rebecca Young in the Queensland Parliament on 3 December"}, None,
                             today=datetime.date(2026, 12, 5), roster=self.roster,
                             speeches=lambda cc, d, n, **kw: asked.append((cc, kw["riding"])) or [
                                 {"video": "VxT8z-XthO4", "title": "Morning Sitting", "at": 9644.0, "end": 10146.0}])
        self.assertEqual([("au-qld", "Redlands")], asked)
        self.assertEqual(("es-youtube", "au-qld", "LNP"), (req["kind"], req["country"], req["member"]["party"]))
        self.assertEqual(("playback", False, False), (req["settings"]["edits"], req["settings"]["crop"],
                                                       req["settings"]["logo"]))
        with self.assertRaises(ValueError):
            fc.es_yt_floor({"text": "clip Nobody Here in the Queensland Parliament on 3 December"}, None,
                           today=datetime.date(2026, 12, 5), roster=self.roster, speeches=lambda *a, **k: [])


class ArgentineProvincesFound(unittest.TestCase):
    """The six provincial chambers found on their own channels on 6 December 2026."""

    def test_named_to_their_channels(self):
        from src import file_clips as fc
        for text, cc in (("clip Ana Pérez on 26 November, Legislatura de Jujuy", "ar-y"),
                         ("clip Ana Pérez on 2 December, Diputados de Mendoza", "ar-m-dip"),
                         ("clip Ana Pérez on 3 December, Senado de Catamarca", "ar-k-sen"),
                         ("clip Ana Pérez on 26 November, Diputados de Santa Fe", "ar-s-dip"),
                         ("clip Ana Pérez on 3 December, Diputados de Entre Ríos", "ar-e-dip"),
                         ("clip Ana Pérez on 3 December, Diputados de La Pampa", "ar-l")):
            self.assertEqual(cc, fc.named_country(text))
            self.assertEqual("youtube", fc.sources()[cc]["fetch"])
            self.assertEqual(fc.sources()[cc]["channel"], yt.CHANNELS[cc][0])

    def test_their_titles_dated(self):
        day = datetime.date(2026, 11, 26)
        self.assertTrue(yt.on_day([("a", "🔴EN VIVO | Legislatura de Jujuy | 11ª SESIÓN ORDINARIA   26-11-2026")], day, "ar-y"))
        self.assertTrue(yt.on_day([("a", "26-11-26 - Sesión Ordinaria Nº21 - Período Ordinario 144º.")], day, "ar-s-dip"))
        self.assertTrue(yt.on_day([("a", "Miércoles de Sesión - 25 de Noviembre")], datetime.date(2026, 11, 25), "ar-m-dip"))
        self.assertTrue({"ar-l", "ar-k-sen", "ar-e-dip"} <= yt.UNDATED)


if __name__ == "__main__":
    unittest.main()


class HawaiiSenateCommittees(unittest.TestCase):
    """The PRM briefing of 14 December 2026, as YouTube captioned it: the chair invites, ">>" changes speaker."""

    WORDS = (said("we hope to hear today. So Senator Bass, would you like to uh introduce yourself and say a little bit "
                  "about how this year's storms have affected your community?", 60.0)
             + said(">> Aloha. Thank you all for being here today. My name is uh Senator Danielle Bass. I represent "
                    "Mililani, Waikele and Kunia, so mainly Central Oahu. We can make our island more prepared. Mahalo.", 83.0)
             + said(">> Okay, thank you very much. So with that, welcome Director Sniffen. >> Oh, sorry. Aloha, Chair "
                    "Fukunaga, Vice Chair Bass. Ed Sniffen with the Department of Transportation.", 122.0))

    def test_the_invited_senator_to_the_next_change_of_speaker(self):
        got = yt.turns_en(self.WORDS, "Danielle Bass", marker=yt.mark_invited, one_voice=True)
        self.assertEqual(1, len(got))
        self.assertAlmostEqual(83.5, got[0][0], delta=1)
        self.assertAlmostEqual(122.0, got[0][1], delta=1)

    def test_a_greeting_by_a_witness_is_no_invitation(self):
        self.assertEqual([], yt.turns_en(self.WORDS, "Sniffen", marker=yt.mark_invited, one_voice=True))
        self.assertEqual([], yt.turns_en(self.WORDS[-20:], "Bass", marker=yt.mark_invited, one_voice=True))
