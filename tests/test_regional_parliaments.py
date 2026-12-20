"""The regional parliaments by name (6 December 2026): each one's own channel, the chair's handover in its
language (src/es_youtube.py REGIONAL_CHANNELS, the mark_* functions), routed by name (src/file_clips.NAMED)."""

import datetime
import unittest

from src import es_youtube as yt
from src import file_clips as fc


def said(text, t0=0.0, step=0.5):
    return [(t0 + k * step, w) for k, w in enumerate(text.split())]


class Handovers(unittest.TestCase):
    def one(self, cc, text, name):
        got = yt.turns_en(said(text), name, marker=yt.MARKERS[cc])
        self.assertEqual(1, len(got), (cc, got))
        return got[0]

    def test_german(self):   # Rheinland-Pfalz, 26 November 2026
        self.one("de-rp", "Vielen Dank. Für die CDU-Fraktion erteile ich Raymond Höppner das Wort. Sehr geehrter Herr "
                 + "Präsident, liebe Kolleginnen " * 8 + "Vielen Dank. Für die SPD hat jetzt Frau Anna Weber das Wort. Danke",
                 "Raymond Höppner")

    def test_flemish(self):   # Vlaams Parlement, 18 November 2026
        self.one("be-vl", "Collega Blankart heeft het woord. Ja, dank u wel mevrouw de voorzitter "
                 + "wonen is duur " * 20 + "Het woord is aan de heer Peeters. Dank u", "Ann Blankart")

    def test_french(self):
        a, _b = self.one("be-wal", "Merci. La parole est à M. Dupont. Monsieur le Président, chers collègues "
                         + "la Wallonie " * 20 + "Merci. Madame Durant, vous avez la parole. Merci", "Jean Dupont")
        self.assertGreater(a, 3)

    def test_italian(self):   # Campania, 18 November 2026
        self.one("it-cm", "Concedo la parola al consigliere Petracca per l'illustrazione. Grazie presidente "
                 + "la sanità campana " * 20 + "Ha la parola la consigliera Bianchi. Grazie", "Maurizio Petracca")

    def test_italian_floor_request_is_no_handover(self):
        self.assertIsNone(yt.mark_parola(said("Presidente chiedo la parola"), 3))

    def test_italian_prego(self):   # Abruzzo, 30 November 2026: the chair's "prego", then the change of speaker
        self.one("it-ab", "grazie. collega Paolucci, prego. >> grazie presidente, buon pomeriggio "
                 + "le imprese abruzzesi " * 20 + ">> grazie. prego, collega Taglieri. >> grazie. io vorrei", "Antonio Paolucci")
        self.one("it-mh", "grazie assessore, la parola al consigliere Nobili, prego. >> grazie vicepresidente "
                 + "lo studentato " * 20 + ">> consigliere Catena, prego. >> grazie presidente", "Andrea Nobili")
        self.assertIsNone(yt.mark_prego(said("e prego il consigliere Taglieri di girarmele"), 1))

    def test_brazilian_call_to_the_tribune(self):   # Ceará, 3 December 2026
        ws = said("convido já a deputada Lia Gomes para fazer uso da palavra. >> bom dia, senhoras e senhores "
                  + "o tema que me traz " * 20 + "muito obrigada. parabéns, deputado Thomaz Holanda. >> obrigado "
                  + "e o tempo " * 5 + "próximo orador, deputado Agenor Neto. >> senhor presidente")
        got = yt.turns_en(ws, "Lia Gomes", marker=yt.MARKERS["br-ce"])
        self.assertEqual(1, len(got))
        self.assertEqual([], yt.turns_en(ws, "Thomaz Holanda", marker=yt.MARKERS["br-ce"]))

    def test_mexican_tribune(self):   # Tamaulipas, 30 November 2026; Sinaloa, 3 December 2026
        self.one("mx-tam", "dictamen correspondiente. Tiene el uso de la tribuna la diputada Ana Laura Huerta Valdovinos. "
                 + "Muy buenas tardes a todos " * 20 + "en el uso de la tribuna el diputado Sergio Ojeda. Gracias",
                 "Ana Laura Huerta Valdovinos")
        self.one("mx-sin", "Gracias, diputado. Está solicitando el uso de la voz la diputada Rosario Sarabia Soto. Con qué "
                 + "objeto, diputada? Adelante, diputada. Con su permiso " * 10 + "Tiene la palabra el diputado Ruiz.",
                 "Rosario Guadalupe Sarabia Soto")
        self.assertIsNone(yt.mark_voz(said("hoy en esta tribuna atendiendo"), 2))

    def test_brazilian(self):   # Espírito Santo, 30 November 2026
        self.one("br-es", "Com a palavra o deputado João Coser. Senhor Presidente, peço " + "a saúde " * 20
                 + "Com a palavra o deputado Pazolini. Obrigado", "João Coser")

    def test_mexican(self):   # Veracruz, 3 December 2026
        self.one("mx-ver", "se le concede el uso de la voz al diputado Carlos Marcelo Ruiz Sánchez, hasta por cinco "
                 "minutos " + "la seguridad " * 20 + "Se concede la palabra a la diputada Ana López. Gracias",
                 "Carlos Marcelo Ruiz Sánchez")
        self.assertIsNone(yt.mark_voz(said("si desean hacer uso de la voz sírvanse indicarlo"), 6))


class AndroidClient(unittest.TestCase):
    def test_a_refusal_is_asked_again_as_android(self):
        from unittest import mock
        calls = []

        def run(cmd, **_kw):
            calls.append(cmd)
            if len(calls) == 1:
                return mock.Mock(returncode=1, stdout="", stderr="ERROR: [youtube] x: This video is not available")
            return mock.Mock(returncode=0, stdout="ok", stderr="")
        with mock.patch.object(yt.subprocess, "run", run), mock.patch.object(yt, "_base", lambda: ["yt-dlp"]):
            self.assertEqual("ok", yt._run(["--skip-download", "-j", "u"], lang="en"))
        self.assertIn("youtube:lang=en;player_client=android", calls[1])
        self.assertIn("--ignore-no-formats-error", calls[1])


class Routing(unittest.TestCase):
    def test_named_ahead_of_their_countries(self):
        for text, cc in (("clip Raymond Höppner on 26 November, Landtag Rheinland-Pfalz", "de-rp"),
                         ("clip Ann Blankart on 18 November, Vlaams Parlement", "be-vl"),
                         ("clip Maurizio Petracca on 18 November, Campania regional council", "it-cm"),
                         ("clip João Coser on 30 November, Espírito Santo assembly", "br-es"),
                         ("clip Ana López on 3 December, Congreso de la Ciudad de México", "mx-cmx"),
                         ("clip Ana López on 3 December, Mexico's Chamber of Deputies", "mx"),
                         ("clip Ana López on 3 December, the Bundestag", "de")):
            self.assertEqual(cc, fc.named_country(text), text)
        self.assertNotEqual("mx-hid", fc.named_country("clip Anne Hidalgo on 3 December, Paris"))

    def test_each_has_its_source_and_style(self):
        src = fc.sources()
        for cc, (channel, _house, lang) in yt.REGIONAL_CHANNELS.items():
            self.assertEqual(("youtube", channel, lang), (src[cc]["fetch"], src[cc]["channel"], src[cc]["language"]))
            self.assertIn(cc, yt.MARKERS)
            self.assertIn(cc, yt.SITTING)
            self.assertIn(cc, fc.NAMES)

    def test_their_titles_dated(self):
        d = datetime.date(2026, 11, 26)
        for cc, title in (("de-rp", "11. Plenarsitzung der 19. Wahlperiode am Donnerstag, 26. November 2026, 09:30 Uhr"),
                          ("de-bb", "41. Sitzung des Landtags Brandenburg vom 26.11.26"),
                          ("it-cm", "Seduta Consiliare del 26 novembre 2026"),
                          ("mx-gua", "Sesión Ordinaria  26/11/26")):
            self.assertTrue(yt.on_day([("a", title)], d, cc), cc)
        self.assertTrue(yt.on_day([("a", "18-11-2026 - middagvergadering")], datetime.date(2026, 11, 18), "be-vl"))
        self.assertFalse([t for t in ["10-12-2026 - ochtendvergadering (ECO)"] if __import__("re").search(yt.SITTING["be-vl"], t, 2)])
        self.assertFalse(__import__("re").search(yt.SITTING["mx-cmx"], "Sesión Ordinaria de la Comisión de Salud", 2))


class AddedEighthDecember(unittest.TestCase):
    """Extremadura, Calabria, Veneto, Lazio and Molise on their own channels (8 December 2026)."""

    def test_extremadura_tiene_usted_la_palabra(self):
        ws = said("Señora Pérez, del grupo Unidas por Extremadura. Tiene usted la palabra. Muchísimas gracias "
                  + "señor presidente " * 20 + "Señor García. Tiene usted la palabra. Gracias")
        self.assertEqual(1, len(yt.turns(ws, "Ana Pérez")))

    def test_titles_dated(self):
        for cc, title, day in (("es-ex", "2026_12_03 Sesión Plenaria nº 22", datetime.date(2026, 12, 3)),
                               ("it-cl", "Consiglio regionale del 30/11/2026", datetime.date(2026, 11, 30)),
                               ("it-ve", "Consiglio Regionale 03/11/26", datetime.date(2026, 11, 3)),
                               ("it-lz", "CONSIGLIO REGIONALE - SEDUTA DEL 24 NOVEMBRE 2026", datetime.date(2026, 11, 24)),
                               ("it-ml", "SEDUTA  N° 27 DEL  30.11.2026 DEL CONSIGLIO REGIONALE", datetime.date(2026, 11, 30))):
            self.assertTrue(yt.on_day([("a", title)], day, cc), cc)
            self.assertTrue(__import__("re").search(yt.SITTING[cc], title, 2), cc)

    def test_madrid_on_its_own_channel(self):   # 3 December 2026, captioned; the chair names the member after
        self.assertEqual("es-md", fc.named_country("clip Fernández Lara in the Asamblea de Madrid on 3 December"))
        title = "Sesión Plenaria,  jueves 3 de diciembre de 2026"
        self.assertTrue(yt.on_day([("a", title)], datetime.date(2026, 12, 3), "es-md"))
        self.assertTrue(__import__("re").search(yt.SITTING["es-md"], title, 2))
        self.assertFalse(__import__("re").search(yt.SITTING["es-md"], "Press conference following the Board of Spokespersons", 2))
        ws = said("Tiene la palabra ahora el señor Fernández Lara en representación del Grupo Parlamentario Popular. "
                  + "Gracias señora presidenta " * 20 + "Tiene la palabra la señora Bergerot Uncal. Gracias")
        self.assertTrue(yt.name_after("es-md"))
        self.assertEqual(1, len(yt.turns(ws, "Fernández Lara", after=True)))

    def test_brazil_and_mexico_15_december(self):
        import re
        d = datetime.date
        for text, cc, title, day, other in (
                ("clip Ana Lima in the Assembleia de Goiás on 15 December", "br-go", "Sessão ordinária - 15/12/2026", d(2026, 12, 15),
                 "Sessão solene de entrega do Certificado do Mérito Legislativo."),
                ("clip Evásio Bezerra in the Paraíba assembly on 9 December", "br-pb", "09/12/2026 – SESSÃO ORDINÁRIA", d(2026, 12, 9),
                 "09/12/2026 – SESSÃO SOLENE | ENTREGA DE MEDALHAS"),
                ("clip Pedro Fernandes in the Rondônia assembly on 1 December", "br-ro",
                 "SESSÃO ORDINÁRIA | Deliberações de matérias e projetos 1/12/2026", d(2026, 12, 1), "ATO SOLENE | Título Honorífico"),
                ("clip Simone Santana in the Pernambuco assembly on 9 December", "br-pe", "REUNIÃO PLENÁRIA | 09/12/2026", d(2026, 12, 9),
                 "REUNIÃO SOLENE: PRÊMIO PAÍS AMIGO | 10/12/2026"),
                ("clip Itzel Falla Uribe in the Congreso de Yucatán on 10 December", "mx-yuc", "10/12/2026 Sesión del Pleno", d(2026, 12, 10),
                 "27/11/2026 Comisión de Puntos Constitucionales y Gobernación."),
                ("clip Claudia Sierra in the Congreso de Guerrero on 9 December", "mx-gro", "Sesión 09 diciembre 2026.", d(2026, 12, 9),
                 "Comparecencia de la titular de la Secretaría de Turismo 2026"),
                ("clip Michel Tejeda in the Baja California congress on 30 November", "mx-bc", "Reanudación de Sesión Ordinaria Nov 30 2026",
                 d(2026, 11, 30), "Sesión de la Comisión de Hacienda y Presupuesto Dic 18 2026")):
            self.assertEqual(cc, fc.named_country(text), text)
            self.assertTrue(yt.on_day([("a", title)], day, cc), cc)
            self.assertTrue(re.search(yt.SITTING[cc], title, re.I), cc)
            self.assertFalse(re.search(yt.SITTING[cc], other, re.I), cc)
        self.assertTrue(yt.on_day([("a", "Sesión Ordinaria 2da Parte Nov 06 26")], d(2026, 11, 6), "mx-bc"))
        self.assertNotEqual("mx-gro", fc.named_country("clip Xavier Guerrero on 9 December, Mexico's Chamber of Deputies"))
        self.assertIn("br-go", yt.HEAR_ON_REQUEST)

    STATES_20_DECEMBER = (            # heard on the Mini: YouTube's captions miss their chairs' handovers
            ('br-rr', 'the Assembleia Legislativa de Roraima', 'AO VIVO - SESSÃO EXTRAORDINÁRIA - 17/12/2026', (12, 17), 'AO VIVO - SOLENIDADE DE DIPLOMAÇÃO 2026 - 15/12/2026'),
            ('mx-dur', 'the Congreso del Estado de Durango', '🔴EnVivo Cuarta #SesiónOrdinaria del 14 de diciembre del 2026.', (12, 14), 'Comisión de Hacienda, 14 de diciembre del 2026'),
            ('mx-mor', 'the Congreso del Estado de Morelos', 'Sesión Ordinaria | Salon de Plenos | 15/12/26', (12, 15), 'Comisión de Hacienda | 15/12/26'),
            ('mx-nay', 'the Congreso del Estado de Nayarit', '🌐 SEGUNDA SESIÓN PÚBLICA - Jueves, 17 de diciembre de 2026', (12, 17), '🌐 COMISIÓN DE EDUCACIÓN Y CULTURA - Jueves, 17 de diciembre de 2026'),
            ('mx-tab', 'the Congreso del Estado de Tabasco', '#EnVivo | Sesión Ordinaria | 12 de Diciembre de 2026 | LXV Legislatura Congreso de Tabasco', (12, 12), '#EnVivo | Sesión Solmne | 15 de Diciembre de 2026 | LXV Legislatura Congreso de Tabasco'),
            ('mx-zac', 'the Legislatura del Estado de Zacatecas', 'Sesión Ordinaria', None, 'Conferencia'),
    )

    def test_five_more_heard_on_the_mini(self):
        import datetime as dt
        import re
        for cc, house, title, md, other in self.STATES_20_DECEMBER:
            self.assertEqual(cc, fc.named_country("clip Ana Ruiz in %s on 1 December" % house), cc)
            self.assertIn(cc, yt.HEAR_ON_REQUEST)
            self.assertIn(cc, yt.READ_AS_LATAM)
            self.assertTrue(re.search(yt.SITTING[cc], title, re.I), cc)
            self.assertFalse(re.search(yt.SITTING[cc], other, re.I), cc)
            if md:
                self.assertTrue(yt.on_day([("a", title)], dt.date(2026, *md), cc), cc)
            else:                                   # undated (Zacatecas): the video's own date
                self.assertIn(cc, yt.UNDATED)

    STATES_16_DECEMBER = (
            ('br-ma', 'the Assembleia Legislativa do Maranhão', 'Sessão Plenária - 15/12/2026', (12, 15), 'Sessão Solene 10/12/2026'),
            ('br-al', 'the Assembleia Legislativa de Alagoas', 'SESSÃO ORDINÁRIA 15/12/2026', (12, 15), 'SESSÃO ESPECIAL 07/12/2026'),
            ('br-ac', 'the Assembleia Legislativa do Acre', '15.12.2026 - SESSÃO ORDINÁRIA', (12, 15), '15.12.2026 - SESSÃO SOLENE'),
            ('br-ap', 'the Assembleia Legislativa do Amapá', '53ª SESSÃO ORDINÁRIA - 4ª SESSÃO LEGISLATIVA DA IX LEGISLATURA', None, 'Agora na ALAP'),
            ('br-rn', 'the Assembleia Legislativa do Rio Grande do Norte', 'TV AL RN - SESSÃO ORDINÁRIA - 08 12 26', (12, 8), 'AL NOTÍCIAS Nº 346- Última Sessão do ano marca despedida'),
            ('br-sc', 'the Assembleia Legislativa de Santa Catarina', 'Sessão Ordinária - Parte 1 -  15/12/26', (12, 15), 'Sessão Especial - Comitê Integra - 09/12/26'),
            ('br-se', 'the Assembleia Legislativa de Sergipe', 'Sessão Plenária (15/12/2026)', (12, 15), 'Sessão Especial | Título de Cidadania Sergipana (11/12/2026)'),
            ('mx-agu', 'the Congreso del Estado de Aguascalientes', 'DÉCIMA SEGUNDA SESIÓN ORDINARIA  10 DE DICIEMBRE  DEL 2026', (12, 10), 'Sesión Solemne ordinaria del 10 de diciembre de 2026'),
            ('mx-bcs', 'the Congreso del Estado de Baja California Sur', 'Sesión Pública Extraordinaria del lunes 14 de diciembre de 2026', (12, 14), 'Sesión Solemne ordinaria del 10 de diciembre de 2026'),
            ('mx-cam', 'the Congreso del Estado de Campeche', 'Vigésima segunda sesión ordinaria del primer período ordinario del tercer año de ejercicio legislativo', None, 'Sesión Solemne ordinaria del 10 de diciembre de 2026'),
            ('mx-chp', 'the Congreso del Estado de Chiapas', 'Transmisión en Vivo:  SESIÓN ORDINARIA.  09 de Diciembre de 2026', (12, 9), 'Sesión Solemne ordinaria del 10 de diciembre de 2026'),
            ('mx-coa', 'the Congreso del Estado de Coahuila de Zaragoza', '15/Diciembre/2026 Décima Sexta Sesión del Segundo Período Ordinario', (12, 15), '24/Noviembre/2026 Sesión Solemne Tercer Informe de Gobierno'),
            ('mx-col', 'the Congreso del Estado de Colima', 'Sesión Permanente1 Primer Periodo Ordinario de Sesiones del Tercer Año de Ejercicio Constitucional.', None, 'Sesión Solemne ordinaria del 10 de diciembre de 2026'),
            ('mx-mex', 'the Congreso del Estado de México', '9/12/2026: Sesión Deliberante', (12, 9), '#Resumen | Sesión deliberante | 9 de diciembre 2026'),
            ('mx-pue', 'the Congreso del Estado de Puebla', 'Sesión Pública Ordinaria 11 de Diciembre 2026', (12, 11), 'Sesión Solemne ordinaria del 10 de diciembre de 2026'),
            ('mx-roo', 'the Congreso del Estado de Quintana Roo', 'Sesión número 31 del Primer Periodo de Sesiones Ordinarias del Tercer Año de ... (15/Diciembre/2026)', (12, 15), 'Lengua Maya  de la Sesión numero 31 Ordinaria del Tercer Año de ...   (15/Diciembre /2026)'),
            ('mx-slp', 'the Congreso del Estado de San Luis Potosí', '20261208 Sesión Ordinaria 093', (12, 8), '20261214 Comisión de Justicia'),
            ('mx-son', 'the Congreso del Estado de Sonora', '10 de Diciembre 2026 - Sesión Ordinaria', (12, 10), 'Sesión Solemne ordinaria del 10 de diciembre de 2026'),
            ('mx-tla', 'the Congreso del Estado de Tlaxcala', 'Trigésima Sesión Ordinaria, LXV Legislatura, 10 de diciembre de 2026', (12, 10), 'Sesión Solemne ordinaria del 10 de diciembre de 2026'),
    )

    def test_brazil_and_mexico_16_december(self):
        import re
        for cc, house, title, day, other in self.STATES_16_DECEMBER:
            self.assertEqual(cc, fc.named_country("clip Ana Lima in %s on 10 December" % house))
            self.assertTrue(re.search(yt.SITTING[cc], " ".join(title.split()), re.I), cc)
            self.assertFalse(re.search(yt.SITTING[cc], " ".join(other.split()), re.I), cc)
            self.assertIn(cc, yt.READ_AS_LATAM)
            self.assertEqual(day is None, cc in yt.UNDATED, cc)
            if day:
                self.assertTrue(yt.on_day([("a", title)], datetime.date(2026, *day), cc), cc)
                self.assertFalse(yt.on_day([("a", title)], datetime.date(2026, 11, 30), cc), cc)
        self.assertEqual("mx-bc", fc.named_country("clip Ana Lima in the Baja California congress on 10 December"))
        self.assertEqual("br-rs", fc.named_country("clip Ana Lima in the Rio Grande do Sul assembly on 10 December"))

    def test_a_thanks_to_the_chair_does_not_end_a_turn(self):    # Guerrero, 9 December 2026
        from src import latam_turns as lt
        ws = said("concede el uso de la palabra al diputado Vladimir Barrera Fuerte, quien expondrá los dictámenes de " +
                  "varios municipios " * 80 + ". Gracias, diputada presidenta. Con el permiso del pueblo " + "de Guerrero " * 60 +
                  ". Gracias, diputado. Se concede el uso de la palabra al diputado Pánfilo Sánchez. Gracias")
        (lo, hi, _heard), = lt.turns(ws, "Vladimir Barrera Fuerte")[0]
        self.assertGreater(hi, next(t for t, w in ws if w == "pueblo") + 20)

    def test_the_colleague_who_greets_her_is_not_her(self):    # Pernambuco, 9 December 2026
        ws = said("Grande expediente com a palavra a deputada Simone Santana. >> Senhor Presidente, " + "a saúde " * 30 +
                  ". Com a palavra, o meu amigo deputado Diogo Moraes. >> Deputada Simone Santana, primeiro, lhe parabenizar " +
                  "a vida " * 30 + ". Com a palavra a deputada Rosa Amorim. >> Obrigada. " + "boa tarde " * 30)
        from src import latam_turns as lt
        self.assertEqual(1, len(lt.turns(ws, "Simone Santana")[0]))
        self.assertEqual(1, len(yt.turns_en(ws, "Simone Santana", marker=yt.mark_palavra)))
        self.assertEqual(1, len(yt.turns_en(ws, "Diogo Moraes", marker=yt.mark_palavra)))
        self.assertTrue({"br-pe", "br-pb", "mx-bc"} <= yt.READ_AS_LATAM)

    def test_uncaptioned_ones_heard_on_request(self):
        self.assertTrue({"it-lz", "it-ml"} <= yt.HEAR_ON_REQUEST)
        self.assertEqual("es-ex", fc.named_country("clip Ana Pérez in the Asamblea de Extremadura on 3 December"))
        self.assertEqual("it-ml", fc.named_country("clip Mario Rossi in the Molise regional council on 30 November"))

    def test_territories_by_riding(self):   # Yukon, 25 November 2026: ">> Member for Riverdale South. >>"
        self.assertEqual("ca-yt", fc.named_country("clip Linda Moen in the Yukon legislature on 25 November"))
        self.assertEqual("ca-nt", fc.named_country("clip Kate Reid in the Northwest Territories assembly on 4 December"))
        self.assertEqual("ca-nu", fc.named_country("clip Joe Bloggs in the Nunavut assembly on 5 November"))
        self.assertTrue({"ca-yt", "ca-nt"} <= set(yt.RIDING_CHANNELS))
        self.assertTrue(yt.on_day([("a", "Yukon Legislative Assembly Coverage of Proceedings - November 25, 2026")],
                                  datetime.date(2026, 11, 25), "ca-yt"))
        self.assertIn("ca-nt", yt.UNDATED)
        self.assertTrue(__import__("re").search(yt.SITTING["ca-nt"], "20th Assembly, 1st Session, Day 109", 2))
        ws = said(">> [applause] >> Member for Riverdale South. >> Thank you, Madam Speaker. "
                  + "I rise today " * 20 + ">> Member for Kluane. >> Madam Speaker")
        got = yt.turns_riding(ws, "Riverdale South", ["Riverdale South", "Kluane"])
        self.assertEqual(1, len(got))



class StateChambersEighthDecember(unittest.TestCase):
    """The remaining US state chambers found on YouTube (8 December 2026)."""

    def test_titles_and_sittings(self):
        import re
        for cc, title, day in (
                ("us-tn-house", "House Floor Session- 3rd Legislative Day- 2nd Extraordinary Session- May 7, 2026",
                 datetime.date(2026, 5, 7)),
                ("us-sd-house", "SD House of Representatives | 2026-03-12", datetime.date(2026, 3, 12))):
            self.assertTrue(yt.on_day([("a", title)], day, cc), cc)
            self.assertTrue(re.search(yt.SITTING[cc], title, re.I), cc)
        self.assertTrue(re.search(yt.SITTING["us-al-sen"], "Alabama Senate Special Session 2026", re.I))
        self.assertFalse(re.search(yt.SITTING["us-al-sen"], "Alabama Senate County and Municipal Government Committee", re.I))
        self.assertTrue(re.search(yt.SITTING["us-nc-sen"], "Senate: Session"))
        self.assertFalse(re.search(yt.SITTING["us-nc-sen"], "Senate: Elections"))
        self.assertTrue({"us-nc-house", "us-nc-sen", "us-al-sen"} <= yt.UNDATED)

    def test_routed_to_the_channel(self):
        src = fc.sources()
        for cc in ("us-nc-sen", "us-tn-house", "us-al-sen", "us-al-house", "us-sd-house", "us-sd-sen"):
            self.assertEqual(("youtube", yt.CHANNELS[cc][0]), (src[cc]["fetch"], src[cc]["channel"]), cc)
            self.assertNotIn("route", src[cc])
        self.assertEqual("us-tn-house", fc.named_country("clip Jo Doe in the Tennessee House on 7 May"))


if __name__ == "__main__":
    unittest.main()


class ArgentinaMisspelt(unittest.TestCase):          # Rocío's tag, 17 December 2026
    def test_a_slip_in_argentina_is_still_argentina(self):
        text = ("clip of Cecilia Moreau, Agentina’s MP’s speech during the Ley de Defensa de la Soberanía Nacional debate at "
                "the Congress. Yesterday Wednesday 15 preaching against the law")
        self.assertEqual("ar", fc.named_country(text))
        self.assertEqual("ar", fc.named_country("clip Cecilia Moreau, Argentinian congress, 16 December"))
        self.assertEqual("us", fc.named_country("clip Nancy Pelosi in the US Congress yesterday"))
        self.assertEqual("us-ar-house", fc.named_country("clip Jane Doe in the Arkansas House on 3 May"))


class HeardInsteadOfCaptions(unittest.TestCase):      # 20 December 2026: captions that miss the chair's handovers
    def test_the_captions_are_not_read(self):
        from src import heard as hd
        asked = []

        def captions(video, lang, folder=None):
            raise AssertionError("captions read for %s" % video)

        def hear(video, title, **kw):
            asked.append(video)
            raise hd.Queued("Queued: hearing it")
        with self.assertRaises(hd.Queued):
            yt.speeches("mx-dur", datetime.date(2026, 12, 15), "Sughey Torres",
                        list_fn=lambda _c: [("2nX9wM9z5dQ", "🔴EnVivo #SesiónOrdinaria del 15 de diciembre del 2026,")],
                        captions_fn=captions, facts_fn=lambda v, lang: ("", 3600.0), hear=hear)
        self.assertEqual(["2nX9wM9z5dQ"], asked)
        self.assertTrue({"br-rr", "mx-dur", "mx-mor", "mx-nay", "mx-tab", "mx-zac"} <= yt.HEAR_INSTEAD)
