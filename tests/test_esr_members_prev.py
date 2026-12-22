"""tools/esr_members_prev.py: earlier legislatures' regional deputies (current=0) and speeches linked to one
deputy. No network: an in-memory store."""
import os
import sqlite3
import sys
import unittest
import unittest.mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import esr_members_prev as P  # noqa: E402
from src import db, es_regions_store, esr_members as esm  # noqa: E402


def store():
    return es_regions_store.ensure_schema(db.init_db(sqlite3.connect(":memory:")))


class Match(unittest.TestCase):
    M = [("Fernando Ledesma Gelas", "own:1", 1, "own"),
         ("María Belén González Moreno", "prev-own:7", 0, "prev-own"),
         ("Pablo García Pérez", "wikidata:Q1", 0, "prev-wikidata"),
         ("Ana López Ruiz", "own:2", 1, "own"), ("Juan López Ruiz", "own:3", 1, "own")]

    def test_surnames_fit_one_full_list_row(self):
        self.assertEqual(P.person_of(self.M, "LEDESMA GELAS"), "own:1")
        self.assertEqual(P.person_of(self.M, "GONZÁLEZ MORENO"), "prev-own:7")

    def test_surnames_alone_never_take_a_wikidata_row(self):
        self.assertIsNone(P.person_of(self.M, "GARCÍA PÉREZ"))
        self.assertEqual(P.person_of(self.M, "Pablo García Pérez"), "wikidata:Q1")

    def test_two_people_fit_none(self):
        self.assertIsNone(P.person_of(self.M, "LÓPEZ RUIZ"))
        self.assertEqual(P.person_of(self.M, "Ana López Ruiz"), "own:2")

    def test_one_person_written_more_or_less_fully(self):
        m = [("Ana Isabel González Cachero", "eswiki:A", 1, "eswiki"), ("Ana González Cachero", "w:B", 0, "prev-wiki")]
        self.assertEqual(P.person_of(m, "GONZÁLEZ CACHERO"), "eswiki:A")

    def test_a_list_with_one_surname(self):
        m = [("Covadonga Tomé", "eswiki:C", 1, "eswiki"), ("Xabel Vegas", "wd:X", 0, "wikidata"),
             ("Rafael Palacios", "w:R", 0, "prev-wiki"), ("Luis Palacios", "w:L", 0, "prev-wiki")]
        self.assertEqual(P.person_of(m, "TOMÉ NESTAL"), "eswiki:C")
        self.assertIsNone(P.person_of(m, "VEGAS GONZÁLEZ"))       # Wikidata's thin list: never
        self.assertIsNone(P.person_of(m, "PALACIOS GARCÍA"))      # two deputies named Palacios
        self.assertIsNone(P.person_of(m, "NESTAL TOMÉ"))          # the first surname must be the list's
        m2 = [("Pablo González", "w:P", 0, "prev-wiki"), ("Pablo González Menéndez", "eswiki:P", 1, "eswiki")]
        self.assertIsNone(P.person_of(m2, "GONZÁLEZ VEGAS"))      # his fuller name is known, and not this
        self.assertEqual(P.person_of(m2, "GONZÁLEZ MENÉNDEZ"), "eswiki:P")

    def test_other_forms_of_a_given_name(self):
        m = [("Xosé Ramón Gómez Besteiro", "eswiki:B", 1, "eswiki"),
             ("María Monserrat Prado Cores", "w:M", 0, "prev-wiki"), ("Montse Prado Cores", "eswiki:M", 1, "eswiki"),
             ("Paula Prado del Río", "eswiki:P", 1, "eswiki")]
        self.assertEqual(P.person_of(m, "JOSÉ RAMÓN GÓMEZ BESTEIRO"), "eswiki:B")
        self.assertEqual(P.person_of(m, "PRADO CORES"), "eswiki:M")
        self.assertIsNone(P.person_of(m, "PRADO GÓMEZ"))          # a surname is never another form

    def test_a_short_list_name_whose_fuller_form_is_the_speaker_s(self):
        m = [("Ana Pontón", "eswiki:A", 1, "eswiki"), ("Ana Belén Pontón Mondelo", "wd:A", 0, "prev-wikidata")]
        self.assertEqual(P.person_of(m, "PONTÓN MONDELO"), "eswiki:A")
        self.assertIsNone(P.person_of(m, "PONTÓN VÁZQUEZ"))       # the fuller form says Mondelo

    def test_an_initial_is_left_out(self):
        m = [("Óscar Arturo Fernández Calle", "own:O", 1, "own"), ("Ana Fernández Calle", "own:A", 1, "own")]
        self.assertEqual(P.person_of(m, "Oscar A. Fernandez Calle"), "own:O")
        self.assertIsNone(P.person_of(m, "FERNÁNDEZ CALLE"))      # two of them

    def test_a_question_s_asker_split_inside_a_word(self):
        conn = store()
        conn.execute("INSERT INTO esr_members (region, member_key, name, source, current) "
                     "VALUES ('es-md','own:B','Carla Borrás Vergel','own',1)")
        conn.execute("INSERT INTO esr_questions (question_id, asker) VALUES ('md:PE-1/2024','Borrás Ver gel')")
        P.link_questions(conn, log=lambda *a: None)
        self.assertEqual(conn.execute("SELECT person_id FROM esr_questions").fetchone()[0], "own:B")

    def test_galicia_s_xii_annex_keeps_names_only(self):
        w = ("{| class=\"wikitable\"\n! Nombre\n|-\n|[[Nicole Grueira Fernández|Grueira Fernández, Nicole]]\n"
             "| bgcolor=\"#0056a3\" |\n|Grupo Parlamentario Popular de Galicia\n|}\n")
        rows = P.WIKI["es-ga"][1][1](w)
        self.assertEqual([(r["name"], r["party"], r["grupo"]) for r in rows], [("Nicole Grueira Fernández", None, None)])

    def test_a_name_split_inside_a_word(self):
        m = [("Isabel Olave Ballarena", "w:O", 0, "prev-wiki"), ("Blanca Isabel Regúlez Álvarez", "w:R", 0, "prev-wiki"),
             ("Ainhoa Unzu Gárate", "w:U", 0, "prev-wiki"), ("Ana Ola Vega", "w:V", 0, "prev-wiki")]
        self.assertEqual(P.person_of_mended(m, "OLA VE BALLARENA"), "w:O")
        self.assertEqual(P.person_of_mended(m, "REGÚLEZ ÁLV AREZ"), "w:R")
        self.assertEqual(P.person_of_mended(m, "UNZU GARA TE"), "w:U")
        self.assertIsNone(P.person_of_mended(m, "GARCÍA LÓPEZ"))

    def test_the_same_surname_twice(self):
        m = [("Pedro Gómez Gómez", "own:G", 1, "own"), ("Ana Gómez Ruiz", "own:A", 1, "own"),
             ("Luis Curbelo Curbelo", "wd:C", 0, "prev-wikidata"),
             ("Rosa Iglesias Iglesias", "own:R", 1, "own"), ("Juan Iglesias Iglesias", "own:J", 1, "own")]
        self.assertEqual(P.person_of(m, "GÓMEZ GÓMEZ"), "own:G")
        self.assertIsNone(P.person_of(m, "CURBELO CURBELO"))       # only Wikidata's thin list has him
        self.assertIsNone(P.person_of(m, "IGLESIAS IGLESIAS"))     # two of them
        self.assertIsNone(P.person_of(m, "GÓMEZ"))

    def test_the_surnames_order_settles_two_people_with_the_same_words(self):
        m = [("María Rocío Díaz Jiménez", "own:1", 1, "own"), ("Mario Jesús Jiménez Díaz", "own:2", 1, "own")]
        self.assertEqual(P.person_of(m, "JIMÉNEZ DÍAZ"), "own:2")
        self.assertEqual(P.person_of(m, "DÍAZ JIMÉNEZ"), "own:1")
        m = [("Irene de Miguel Pérez", "own:3", 1, "own"), ("Luis Miguel Pérez Escanilla", "own:4", 0, "prev-own")]
        self.assertEqual(P.person_of(m, "DE MIGUEL PÉREZ"), "own:3")
        m = [("Ana Pérez Gil", "own:5", 1, "own"), ("Luis Pérez Gil", "own:6", 1, "own")]
        self.assertIsNone(P.person_of(m, "PÉREZ GIL"))      # the same order: still two people

    def test_castilla_y_leon_s_annex_heads_its_table_procuradores(self):
        w = ("== Procuradores ==\n{| class=\"wikitable\"\n|-\n| [[Javier Teira|Teira Lafuente, Javier Bernardo]] "
             "|| || [[Partido Popular|PP]] || 2022 || 2026\n|}\n== Referencias ==\n")
        self.assertEqual(P.WIKI["es-cl"][1](w)[0]["name"], "Javier Bernardo Teira Lafuente")

    def test_a_region_reads_each_of_its_wikipedia_articles(self):
        asked = []

        class Client:
            def get_json(self, url, feed, slug, **kw):
                asked.append(slug)
                return {"parse": {"wikitext": ""}}
        with unittest.mock.patch.dict(P.OWN, {}, clear=True), unittest.mock.patch.dict(P.WIKIDATA, {}, clear=True):
            got = P.read_region(Client(), "es-md", log=lambda *a: None)
        self.assertEqual(asked, ["es-md-prev-wiki", "es-md-prev-wiki-1", "es-md-prev-wiki-2"])
        self.assertEqual(len(got), 3)

    def test_catalonia_s_group_history_lists_who_left_too(self):
        page = ('<h2>Historial de la composició:  Grup Parlamentari de la Candidatura d&#39;Unitat Popular</h2>'
                '<a href="/web/composicio/diputats-fitxa/index.html?p_codi=2263&amp;p_legislatura=13" title="Vegeu la '
                'fitxa completa de: Sra. Basha Changue Canalejo">Sra. Basha Changue Canalejo</a>'
                '<p><span>Baixa: 19/03/2024</span></p>'
                '<a href="/web/composicio/diputats-fitxa/index.html?p_codi=1603&amp;p_legislatura=13" title="x">'
                'H. Sra. Alícia Romero Llano</a>'
                '<a href="/web/composicio/diputats-fitxa/index.html?p_codi=2263&amp;p_legislatura=13">again</a>')
        rows = P.OWN["es-ct"][1](page)
        self.assertEqual([(r["key"], r["name"]) for r in rows],
                         [("parlament:2263", "Basha Changue Canalejo"), ("parlament:1603", "Alícia Romero Llano")])
        self.assertTrue(rows[0]["grupo"].startswith("Grup Parlamentari de la Candidatura"))

    def test_one_word_is_no_one(self):
        self.assertIsNone(P.person_of(self.M, "LEDESMA"))

    def test_the_same_person_in_two_sources_prefers_the_current_row(self):
        m = [("Fernando Ledesma Gelas", "prev-own:9", 0, "prev-own"), ("Fernando Ledesma Gelas", "own:1", 1, "own")]
        self.assertEqual(P.person_of(m, "LEDESMA GELAS"), "own:1")


class Store(unittest.TestCase):
    def test_prev_rows_are_not_current_and_never_overwrite(self):
        conn = store()
        conn.execute("INSERT INTO esr_members (region, member_key, name, source, current) "
                     "VALUES ('es-ar','own:1','Fernando Ledesma Gelas','own',1)")
        added = P.store_prev(conn, "es-ar", [{"key": "own:1", "name": "X Y Z"},
                                             {"key": "own:5", "name": "Tomás Guitarte Gimeno", "party": "Teruel Existe"}],
                             "prev-own", "u", "2026-12-22")
        self.assertEqual(added, 1)
        self.assertEqual(conn.execute("SELECT name, current FROM esr_members WHERE member_key='own:1'").fetchone(),
                         ("Fernando Ledesma Gelas", 1))
        self.assertEqual(conn.execute("SELECT current FROM esr_members WHERE member_key='own:5'").fetchone()[0], 0)
        # the same source again: its row is refreshed (a garbled name corrected), never made current
        P.store_prev(conn, "es-ar", [{"key": "own:5", "name": "Tomás Guitarte Gimeno (fixed)"}], "prev-own", "u", "2026-12-23")
        self.assertEqual(conn.execute("SELECT name, current FROM esr_members WHERE member_key='own:5'").fetchone(),
                         ("Tomás Guitarte Gimeno (fixed)", 0))

    def test_extremadura_s_askers_stored_turned_about(self):
        self.assertEqual(P.ex_first_asker("Soraya ; Vega Prieto"), "Soraya Vega Prieto")
        self.assertEqual(P.ex_first_asker("Jose Antonio; Gonzalez Frutos, Jose Antonio Gonzalez Frutos"),
                         "Jose Antonio Gonzalez Frutos")
        self.assertEqual(P.ex_first_asker("Soraya Vega Prieto; Manuel Mejias Tapia"), "Soraya Vega Prieto")
        self.assertEqual(P.ex_first_asker("David Araujo Gomez"), P.first_asker("David Araujo Gomez"))

    def test_galicia_s_own_list_from_common_crawl(self):
        page = open(os.path.join(ROOT, "tests", "fixtures", "es_regions_q2", "ga-deputados-cc-2023.html"),
                    encoding="utf-8").read()
        rows = esm.parse_galicia(page)
        self.assertEqual(len(rows), 75)
        self.assertIn({"key": "parlamentodegalicia:478", "name": "Noelia Otero Lago"}, rows)
        self.assertEqual(rows[0], {"key": "parlamentodegalicia:406", "name": "María Encarnación Amigo Díaz"})

    def test_common_crawl_copies_are_read_by_byte_range(self):
        import gzip
        page = b'<a href="/Composicion/Deputados/478/otero-lago-noelia" alt="Ver informaci&#xF3;n de &#x27;Otero Lago, Noelia&#x27;">'
        url = "https://www.parlamentodegalicia.gal/Composicion/Deputados"
        http = b"HTTP/1.1 200 OK\r\nContent-Type: text/html\r\n\r\n" + page
        record = gzip.compress(b"WARC/1.0\r\nWARC-Type: response\r\nWARC-Target-URI: " + url.encode()
                               + b"\r\nContent-Length: %d\r\n\r\n" % len(http) + http)
        client = unittest.mock.Mock()
        client._ranged.return_value = record
        out = P.read_cc_own(client, "es-ga", log=lambda m: None)
        self.assertEqual(out[0][1], "prev-own-cc")
        self.assertEqual(out[0][0], [{"key": "parlamentodegalicia:478", "name": "Noelia Otero Lago"}])
        self.assertTrue(client._ranged.call_args_list[0][0][3].startswith("bytes=1014110965-"))
        self.assertEqual(client._ranged.call_count, 5)

    def test_a_crawled_full_list_lets_surnames_alone_link_but_wikipedia_keeps_its_deputies(self):
        members = [("Noelia Otero Lago", "wikidata:Q1", 0, "prev-wikidata"),
                   ("Noelia Otero Lago", "parlamentodegalicia:478", 0, "prev-own-cc"),
                   ("Marina Ortega Otero", "glwiki:Marina", 0, "prev-wiki"),
                   ("Marina Ortega Otero", "parlamentodegalicia:468", 0, "prev-own-cc")]
        self.assertEqual(P.person_of(members, "OTERO LAGO"), "parlamentodegalicia:478")
        self.assertEqual(P.person_of(members, "Marina Ortega Otero"), "glwiki:Marina")

    def test_amaia_is_amaya(self):
        members = [("María Amaya Martínez Grisaleña", "eswiki:A", 1, "eswiki"),
                   ("Amaia Martínez Grisaleña", "eswiki:B", 0, "prev-wiki")]
        self.assertEqual(P.person_of(members, "Amaia Martínez Grisaleña"), "eswiki:A")

    def test_first_asker(self):
        self.assertEqual(P.first_asker("Díaz Varela, Noa Susana e Álvarez Martínez, Luis Manuel"),
                         "Noa Susana Díaz Varela")
        self.assertEqual(P.first_asker("Ortega Otero, Marina e 2 máis"), "Marina Ortega Otero")
        self.assertEqual(P.first_asker("Manuela Cañadas i Pinilla"), "Manuela Cañadas i Pinilla")
        self.assertEqual(P.first_asker("Ana Pérez Gil; Luis Sanz Mora"), "Ana Pérez Gil")
        self.assertEqual(P.first_asker(None), "")

    def test_questions_take_their_first_asker_s_deputy(self):
        conn = store()
        for key, name in (("own:1", "Noa Susana Díaz Varela"), ("own:2", "Marina Ortega Otero"),
                          ("own:3", "Luis Pérez Gil"), ("own:4", "Ana Pérez Gil")):
            conn.execute("INSERT INTO esr_members (region, member_key, name, source, current) VALUES (?,?,?,?,1)",
                         ("es-ga", key, name, "own"))
        for qid, asker, pid in (("ga:1", "Díaz Varela, Noa Susana e Álvarez Martínez, Luis Manuel", None),
                                ("ga:2", "Ortega Otero, Marina e 2 máis", None),
                                ("ga:3", "Pérez Gil", None),                   # two deputies fit: no one
                                ("ga:4", "Ortega Otero, Marina", "kept:9")):
            conn.execute("INSERT INTO esr_questions (question_id, asker, person_id) VALUES (?,?,?)", (qid, asker, pid))
        out = P.link_questions(conn, log=lambda *a: None)
        got = dict(conn.execute("SELECT question_id, person_id FROM esr_questions"))
        self.assertEqual(got, {"ga:1": "own:1", "ga:2": "own:2", "ga:3": None, "ga:4": "kept:9"})
        self.assertEqual(out["es-ga"], (3, 2))

    def test_link_fills_only_empty_person_ids_and_skips_the_government(self):
        conn = store()
        conn.execute("INSERT INTO esr_members (region, member_key, name, source, current) "
                     "VALUES ('es-ar','prev-own:5','Tomás Guitarte Gimeno','prev-own',0)")
        for sid, speaker, role, pid in (("a#1", "GUITARTE GIMENO", "member", None),
                                        ("a#2", "GUITARTE GIMENO", "government", None),
                                        ("a#3", "GUITARTE GIMENO", "member", "kept:9"),
                                        ("a#4", "NADIE NINGUNO", "member", None)):
            conn.execute("INSERT INTO esr_speeches (speech_id, doc_id, speaker, role, person_id) VALUES (?,?,?,?,?)",
                         (sid, "ar:doc-1", speaker, role, pid))
        out = P.link_speeches(conn, log=lambda *a: None)
        got = dict(conn.execute("SELECT speech_id, person_id FROM esr_speeches"))
        self.assertEqual(got, {"a#1": "prev-own:5", "a#2": None, "a#3": "kept:9", "a#4": None})
        self.assertEqual(out["es-ar"], (2, 1))

    def test_a_one_surname_fit_taken_by_two_speakers_links_neither(self):
        conn = store()
        for key, name in (("w:S", "Sergio García"), ("w:C", "Covadonga Tomé")):
            conn.execute("INSERT INTO esr_members (region, member_key, name, source, current) "
                         "VALUES ('es-as',?,?,'eswiki',1)", (key, name))
        for sid, speaker in (("s#1", "GARCÍA GONZÁLEZ"), ("s#2", "GARCÍA RODRÍGUEZ"), ("s#3", "TOMÉ NESTAL")):
            conn.execute("INSERT INTO esr_speeches (speech_id, doc_id, speaker, role) VALUES (?,?,?,?)",
                         (sid, "as:doc-1", speaker, "member"))
        P.link_speeches(conn, log=lambda *a: None)
        got = dict(conn.execute("SELECT speech_id, person_id FROM esr_speeches"))
        self.assertEqual(got, {"s#1": None, "s#2": None, "s#3": "w:C"})

    def test_a_one_surname_fit_beside_the_fuller_form_of_the_same_speaker(self):
        conn = store()
        conn.execute("INSERT INTO esr_members (region, member_key, name, source, current) "
                     "VALUES ('es-as','w:C','Covadonga Tomé','eswiki',1)")
        for sid, speaker, pid in (("t#1", "COVADONGA TOMÉ NESTAL", "w:C"), ("t#2", "TOMÉ NESTAL", None),
                                  ("t#3", "TOMÉ ARIAS", None)):
            conn.execute("INSERT INTO esr_speeches (speech_id, doc_id, speaker, role, person_id) VALUES (?,?,?,?,?)",
                         (sid, "as:doc-1", speaker, "member", pid))
        P.link_speeches(conn, log=lambda *a: None)
        got = dict(conn.execute("SELECT speech_id, person_id FROM esr_speeches"))
        self.assertEqual(got, {"t#1": "w:C", "t#2": None, "t#3": None})    # two speakers would take her: neither
        conn.execute("DELETE FROM esr_speeches WHERE speech_id='t#3'")
        P.link_speeches(conn, log=lambda *a: None)
        self.assertEqual(conn.execute("SELECT person_id FROM esr_speeches WHERE speech_id='t#2'").fetchone()[0], "w:C")

    def test_basque_ergative(self):
        conn = store()
        conn.execute("INSERT INTO esr_members (region, member_key, name, source, current) "
                     "VALUES ('es-pv','own:A','Amaia Martínez Grisaleña','own',1)")
        conn.execute("INSERT INTO esr_speeches (speech_id, doc_id, speaker, role) VALUES "
                     "('b#1','pv:doc-1','AMAIA MARTÍNEZ GRISALEÑAK','member')")
        P.link_speeches(conn, log=lambda *a: None)
        self.assertEqual(conn.execute("SELECT person_id FROM esr_speeches").fetchone()[0], "own:A")

    def test_basque_ergative_before_a_shorter_row(self):
        conn = store()
        conn.execute("INSERT INTO esr_members (region, member_key, name, source, current) VALUES "
                     "('es-pv','eswiki:C','Carmelo Barrio Baroja','eswiki',1), ('es-pv','wd:C','Carmelo Barrio','wikidata',1)")
        conn.execute("INSERT INTO esr_speeches (speech_id, doc_id, speaker, role) VALUES "
                     "('b#1','pv:doc-1','CARMELO BARRIO BAROJAK','member'), ('b#2','pv:doc-2','Carmelo Barrio Baroja','member')")
        P.link_speeches(conn, log=lambda *a: None)
        self.assertEqual({p for (p,) in conn.execute("SELECT person_id FROM esr_speeches")}, {"eswiki:C"})

    def test_the_wikidata_query_bounds_the_earlier_legislature(self):
        q = P.wikidata_prev_query("Q42407451", "2022-01-01", "2026-02-08")
        self.assertIn("wd:Q42407451", q)
        self.assertIn('"2026-02-08T00:00:00Z"', q)
        self.assertIn('"2022-01-01T00:00:00Z"', q)


if __name__ == "__main__":
    unittest.main()


class ElectedTable(unittest.TestCase):
    def test_navarra_2019_elected_table(self):
        wt = ('== Diputados electos ==\nRelación:\n{| class = "wikitable sortable\n'
              '! N.º !! Nombre !! colspan = 2 | Lista\n|-\n'
              '| align = "center" | 1 || [[José Javier Esparza Abaurrea]] || bgcolor = "#2A52BE" | || '
              'align = "center" |  {{co|1}}NA+\n|-\n'
              '| align = "center" | 7 || [[Ramón Alzórriz|Ramón Alzórriz Goñi]] || bgcolor = "#e30512" | || '
              'align = "center" |  {{co|2}}PSN\n|}\n== Notas ==\n')
        rows = esm.parse_wiki_elected_table(wt)
        self.assertEqual([(r["name"], r["party"]) for r in rows],
                         [("José Javier Esparza Abaurrea", "NA+"), ("Ramón Alzórriz Goñi", "PSN")])
        self.assertEqual(esm.parse_wiki_elected_table("no section"), [])


class Annex(unittest.TestCase):
    def test_cantabria_deputies_annex(self):
        wt = ('== Diputados ==\n{| class="wikitable sortable"\n! Diputado\n! colspan="2" | Candidatura\n! Alta\n! Baja\n|-\n'
              '| data-sort-value="Aguirre Perales Alvaro" | [[Álvaro Aguirre Perales|Aguirre Perales, Álvaro]]\n'
              '| bgcolor="#1D84CE" data-sort-value="PP" | || data-sort-value="PP" | [[Partido Popular|PP]]\n'
              '| align="center" | 20 de junio de 2019\n| align="center" | 21 de junio de 2023\n|}\n== Referencias ==\n')
        self.assertEqual([(r["name"], r["party"]) for r in esm.parse_wiki_deputies_annex(wt)],
                         [("Álvaro Aguirre Perales", "PP")])

    def test_la_rioja_2019_party_is_a_link(self):
        wt = ('== Diputados electos ==\n{| class = "wikitable sortable"\n! N.º\n|-\n'
              '| align = "center" | 1 || [[Concha Andreu|Concepción Andreu Rodríguez]] || bgcolor = "#FF0000" | || '
              'align = "center " | {{co|1}}[[Partido Socialista Obrero Español|PSOE]]\n|}\n')
        self.assertEqual([(r["name"], r["party"]) for r in esm.parse_wiki_elected_table(wt)],
                         [("Concepción Andreu Rodríguez", "PSOE")])
