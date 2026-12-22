"""Parity packages 10 and 11 (21 October 2026, branch speeches-questions):
speech and question collectors for Italy, Portugal, Argentina and Hungary on
the shared chamber layer, and the Italian answer reader.

Fixtures in tests/fixtures/speeches_questions/, all real replies, trimmed:
  it-steno-0727.html.gz  the Camera's stenografico of 14 October 2026, cut
                         after its 120th contribution
  it-aic02299.html.gz    the act page of 4/02299 (answered 28 May 2026)
  it-aic09012.html.gz    the act page of 4/09012 (not yet answered)
  pt-dar-007.html.gz     the Diário da Assembleia I Série n.º 7 (30 September
                         2026), Texto Completo, its first 30 pages
  ar-vt-0924.txt.gz      the text layer of the Senate's versión taquigráfica of
                         24 September 2026, its first 120,000 characters
  ar-ae-0924.txt.gz      the text layer of that sitting's Asuntos Entrados
  ar-ae-20111102.txt.gz  the text layers of the Asuntos Entrados of 2 November
  ar-ae-20141022.txt.gz  2011, 22 October 2014 and 17 July 2019 (the older
  ar-ae-20190717.txt.gz  layout: PROYECTOS PRESENTADOS, senators' headers), each
                         its cover and everything from ASUNTOS PARTICULARES on
                         (23 October 2026: Chris, 'Do whatever else is possible
                         for parity')
"""

import gzip
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import chamber_store as cs, db  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "speeches_questions")


def fixture(name):
    with gzip.open(os.path.join(FIX, name), "rt", encoding="utf-8") as fh:
        return fh.read()


def store():
    return db.init_db(sqlite3.connect(":memory:"))


class Recorder(cs.Run):
    """A Run over an in-memory store that remembers what it stored."""

    def __init__(self, cc, conn, taxes=None):
        import datetime
        from src import drain
        super().__init__(cc, conn, None, "2026-10-21", "2026-09-01", drain.Budget(600),
                         taxes if taxes is not None else cs.load_taxonomies(cc),
                         log=lambda *a: None)
        self.stored = []

    def speech(self, rec, match):
        self.stored.append(rec)
        super().speech(rec, match)


class SchemaTests(unittest.TestCase):
    def test_new_countries_have_their_tables(self):
        self.assertEqual(cs.tables("it"), ("it_speeches", "it_questions", "it_record_reads"))
        self.assertEqual(cs.tables("ar"), ("ar_speeches", "ar_questions", "ar_record_reads"))
        self.assertEqual(cs.tables("hu"), ("hu_speeches", "hu_record_reads"))
        # Additive: Portugal keeps its questions and gains speeches.
        self.assertEqual(cs.tables("pt"), ("pt_speeches", "pt_questions", "pt_record_reads"))
        names = {r[0] for r in store().execute("SELECT name FROM sqlite_master")}
        self.assertTrue({"it_speeches", "it_questions", "ar_speeches", "ar_questions",
                         "hu_speeches", "pt_speeches"} <= names)
        self.assertTrue(set(cs.TABLES) <= set(db.TABLES))

    def test_debate_report_live_read_and_since_vote_know_them(self):
        from src import country_debatereport as dr, country_live as cl
        from src import country_since_vote as sv
        for cc in ("it", "pt", "ar", "hu"):
            self.assertIn(cc, dr.COUNTRIES)
            self.assertIn(cc, dr.SOURCES)
            self.assertIn(cc, dr.LANGUAGES)
            self.assertIn(cc, dr.CHAMBERS)
            self.assertIn(cc, sv.COUNTRIES)
        # Italy measured as a same-day source on 21 October 2026 (UK-parity
        # package 10); the others are collected but lag the sitting.
        self.assertIn("it", cl.COUNTRIES)
        for cc in ("pt", "ar", "hu"):
            self.assertNotIn(cc, cl.COUNTRIES)
            self.assertIn("collected", cl.NOT_QUALIFYING[cc])
        self.assertTrue(sv.is_government("Sottosegretario di Stato per l'interno"))
        self.assertTrue(sv.is_government("Ministro de Estado e das Finanças"))

    def test_jobs_run_the_step(self):
        for cc in ("it", "ar", "hu", "pt"):
            with open(os.path.join(ROOT, "jobs", "{0}-weekly.sh".format(cc))) as fh:
                self.assertIn("tools/chamber_step.sh {0}".format(cc), fh.read())


class ItalyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import it_chamber
        cls.it = it_chamber
        cls.page = fixture("it-steno-0727.html.gz")

    def test_date_and_turns(self):
        self.assertEqual(self.it.page_date(self.page), "2026-10-14")
        turns = self.it.turns_of(self.page)
        self.assertTrue(len(turns) >= 100)
        chair = [t for t in turns if self.it.is_chair(t["label"])]
        self.assertTrue(chair)
        members = [t for t in turns if t["party"]]
        self.assertTrue(members)
        t = members[0]
        self.assertTrue(t["person_id"].isdigit())
        self.assertFalse(t["text"].startswith("("))
        # The minister's office is the role, never a party.
        minister = next(t for t in turns if t["name"] == "ALESSANDRA LOCATELLI")
        self.assertEqual(minister["role"], "Ministra per le Disabilità")
        self.assertIsNone(minister["party"])
        # The secretary reading the minutes is not a speech.
        self.assertTrue(self.it.NOT_SPEECH_ROLES.match(
            next(t for t in turns if t["name"] == "ANTONIO D'ALESSIO")["role"]))

    def test_reactions_are_cut(self):
        for t in self.it.turns_of(self.page):
            self.assertNotIn("(Applausi", t["text"])

    def test_split_label(self):
        self.assertEqual(self.it.split_label("MARCO GRIMALDI", " (AVS). Grazie"),
                         ("MARCO GRIMALDI", "AVS", "member"))
        self.assertEqual(self.it.split_label("ADOLFO URSO", ", Ministro delle Imprese . Grazie"),
                         ("ADOLFO URSO", None, "Ministro delle Imprese"))

    def test_only_speeches_on_our_ground_are_stored_and_the_chair_never(self):
        conn = store()
        run = Recorder("it", conn)
        turns = [
            {"pid": "sed0727.stenografico.tit00010.int00010", "debate": "Discussione",
             "label": "PRESIDENTE", "name": "PRESIDENTE", "party": None, "role": "member",
             "person_id": "1", "text": "L'aborto è all'ordine del giorno. Ne ha facoltà."},
            {"pid": "sed0727.stenografico.tit00010.int00020", "debate": "Discussione",
             "label": "MARIO ROSSI", "name": "MARIO ROSSI", "party": "FDI", "role": "member",
             "person_id": "2", "text": "Signor Presidente, la legge sull'aborto e "
                                       "l'interruzione volontaria di gravidanza va difesa."},
            {"pid": "sed0727.stenografico.tit00010.int00030", "debate": "Discussione",
             "label": "LUCA BIANCHI", "name": "LUCA BIANCHI", "party": "PD-IDP",
             "role": "member", "person_id": "3", "text": "Parliamo di bilancio e di porti."},
        ]
        self.it.process(run, 727, "19/0727", "2026-10-14", "https://x", turns)
        ids = [r["speech_id"] for r in run.stored]
        self.assertTrue(all("int00010" not in i for i in ids))
        self.assertTrue(all("int00030" not in i for i in ids))
        reads = conn.execute("SELECT segments, matched FROM it_record_reads").fetchone()
        self.assertEqual(reads[0], 2)                    # the chair is not counted

    def test_question_parse(self):
        a = {"a": "x", "id": "4/09012", "type": "INTERROGAZIONE A RISPOSTA SCRITTA",
             "date": "20260924", "creator": "BENZONI FABRIZIO (AZIONE-POPOLARI EUROPEISTI)",
             "desc": "Atto Camera Interrogazione a risposta scritta 4-09012 presentato da BENZONI "
                     "Fabrizio testo di Giovedì 24 settembre 2026, seduta n. 715 BENZONI . — Al "
                     "Ministro della giustizia . — Per sapere – premesso che: nelle scorse settimane",
             "end": None, "risp": None, "dest": ["MINISTERO DELLA GIUSTIZIA"], "altro": {"y"}}
        q = self.it.parse_act(a)
        self.assertEqual(q["question_id"], "19/4/09012")
        self.assertEqual(q["kind"], "written")
        self.assertEqual(q["date"], "2026-09-24")
        self.assertEqual(q["asker"], "BENZONI FABRIZIO and 1 other(s)")
        self.assertEqual(q["addressee"], "MINISTERO DELLA GIUSTIZIA")
        self.assertIsNone(q["answered"])
        self.assertTrue(q["title"].startswith("Interrogazione a risposta scritta 4-09012: "))
        self.assertTrue(q["text"].startswith("Per sapere"))
        a.update(risp="r", end="20261001")
        self.assertEqual(self.it.parse_act(a)["answered"], "2026-10-01")
        a.update(type="MOZIONE")
        self.assertIsNone(self.it.parse_act(a))

    def test_group_rows(self):
        rows = [{"a": "1", "id": "4/1", "destl": "A", "altro": "p"},
                {"a": "1", "id": "4/1", "destl": "B", "altro": "p"},
                {"a": "1", "id": "4/1", "destl": "A", "altro": "q"}]
        got = self.it.group_rows(rows)
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0]["dest"], ["A", "B"])
        self.assertEqual(len(got[0]["altro"]), 2)


class ItalyAnswerTests(unittest.TestCase):
    def test_answered(self):
        from src import pq_answers_it as p
        got = p.parse_page(fixture("it-aic02299.html.gz"))
        a = p.answer_from(got, {"key": "19/4/02299"}, "4/02299")
        self.assertEqual(a.status, "answered")
        self.assertEqual(a.answered, "2026-05-28")
        self.assertEqual(a.ministry, "MINISTERO DELL'INTERNO")
        self.assertIn("Wanda Ferro", a.answered_by)
        self.assertEqual(a.asker_id, "308855")
        self.assertIn("FRATELLI D'ITALIA", a.asker)
        self.assertTrue(a.answer_text.startswith("Con riferimento all'atto"))
        self.assertNotIn("Sottosegretario di Stato per l'interno", a.answer_text[-80:])
        self.assertIn("(4-02299)", a.question_text)

    def test_unanswered(self):
        from src import pq_answers_it as p
        got = p.parse_page(fixture("it-aic09012.html.gz"))
        a = p.answer_from(got, {"key": "19/4/09012"}, "4/09012")
        self.assertEqual(a.status, "unanswered")
        self.assertIsNone(a.answer_text)
        self.assertEqual(a.ministry, "MINISTERO DELLA GIUSTIZIA")

    def test_key_shape(self):
        from src import pq_answers_it as p
        self.assertEqual(p.number_of("19/4/09012"), "4/09012")
        # Earlier legislatures are read since the history backfill (23 October
        # 2026: Chris, "backfill everyone back to 2010"); the 15th is not.
        self.assertEqual(p.number_of("18/4/09012"), "4/09012")
        self.assertEqual(p.leg_of("18/4/09012"), 18)
        self.assertIsNone(p.number_of("15/4/09012"))
        self.assertIn("it", __import__("pq_answers").countries())


class PortugalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import pt_chamber
        cls.pt = pt_chamber
        cls.text = pt_chamber.dar_text(fixture("pt-dar-007.html.gz"))

    def test_running_heads_dropped(self):
        self.assertNotIn("I SÉRIE — NÚMERO 7", self.text)

    def test_turns(self):
        turns = self.pt.dar_turns(self.text)
        self.assertTrue(len(turns) > 100)
        chair = [t for t in turns if t["chair"]]
        self.assertTrue(chair)
        member = next(t for t in turns if t["name"] == "Almiro Moreira")
        self.assertEqual(member["party"], "PSD")
        minister = [t for t in turns if t["office"] == "Ministro de Estado e das Finanças"]
        # The office named again without its holder keeps the holder's name.
        self.assertTrue(len(minister) > 1)
        self.assertTrue(all(t["name"] == "Joaquim Miranda Sarmento" for t in minister))
        self.assertTrue(all(not t["text"].startswith("(Aplausos") for t in turns))

    def test_dar_lookback_covers_the_publication_lag(self):
        # 13 November 2026: issues appear about three weeks after the sitting,
        # so the weekly reads back DAR_LOOKBACK_DAYS, not only its 21 days.
        run = Recorder("pt", store())
        run.since = "2026-09-30"
        self.assertEqual(self.pt.dar_since(run, self.pt.LEG, "9999"), "2026-06-23")
        # A history backfill (an earlier term, or a bounded window) keeps --since.
        self.assertEqual(self.pt.dar_since(run, "XV", "9999"), "2026-09-30")
        self.assertEqual(self.pt.dar_since(run, self.pt.LEG, "2026-10-01"), "2026-09-30")

    def test_agenda_item(self):
        self.assertTrue(self.pt.agenda_item(
            "Chegados ao fim deste ponto da ordem do dia, despeço-me. Passamos ao ponto seguinte, "
            "que consiste na discussão conjunta, na generalidade, da Proposta de Lei n.º "
            "103/XVII/1.ª (GOV) — Autoriza o Governo. Tem a palavra o Sr. Ministro.")
            .startswith("Passamos ao ponto seguinte"))
        self.assertIsNone(self.pt.agenda_item("Chegámos ao fim deste ponto da ordem do dia."))
        self.assertEqual(self.pt.sitting_title("2026-09-30"),
                         "Reunião plenária de 30 de setembro de 2026")


class ArgentinaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import ar_chamber
        cls.ar = ar_chamber

    def test_export_with_trailing_commas(self):
        raw = (b'{ "table": { "rows": [ { "FECHA DE SESION": "24-09-2026", "NRO DE REUNION": "11", '
               b'"URL VESION TAQUIGRAFICA": "https://www.senado.gov.ar/parlamentario/sesiones/'
               b'24-09-2026/11/downloadTac", }, ] } }')
        rows = self.ar.load_export(raw)
        self.assertEqual(rows[0]["NRO DE REUNION"], "11")
        self.assertEqual(self.ar.local_url(rows[0]["URL VESION TAQUIGRAFICA"]),
                         "https://www.senado.gob.ar/parlamentario/sesiones/24-09-2026/11/downloadTac")
        self.assertEqual(self.ar.dmy("24-09-2026"), "2026-09-24")

    def test_turns_and_items(self):
        turns = self.ar.vt_turns(fixture("ar-vt-0924.txt.gz"))
        self.assertTrue(turns)
        debates = {t["debate"] for t in turns}
        self.assertIn("Carta Orgánica del Banco Central de la República Argentina", debates)
        abad = [t for t in turns if t["label"] == "Sr. Abad"]
        self.assertTrue(abad and abad[0]["text"].startswith("Gracias"))
        self.assertTrue(self.ar.is_chair("Sr. Presidente (Abdala)"))
        self.assertTrue(self.ar.is_chair("Sr. Preside nte (Abdala)"))
        self.assertTrue(self.ar.is_chair("Sr. Secretario (Giustinian)"))
        self.assertFalse(self.ar.is_chair("Sr. Abad"))
        self.assertTrue(all("Dirección General de Taquígrafos" not in t["text"] for t in turns))

    def test_resolve(self):
        roster = [("sen/546", "ABAD, MAXIMILIANO", "UCR"), ("sen/1", "LÓPEZ, MARÍA FLORENCIA", "X"),
                  ("sen/2", "LÓPEZ, CÁNDIDA CRISTINA", "Y")]
        self.assertEqual(self.ar.resolve("Sr. Abad", roster)[0], "sen/546")
        self.assertIsNone(self.ar.resolve("Sra. López", roster))            # two: never guessed
        self.assertEqual(self.ar.resolve("Sra. López, María Florencia", roster)[0], "sen/1")

    def test_pedidos_de_informes(self):
        got = self.ar.requests_in(fixture("ar-ae-0924.txt.gz"))
        nums = {g["number"] for g in got}
        self.assertIn("1618", nums)            # De Comunicación ... solicita informe
        self.assertNotIn("1597", nums)         # a Declaración repudiating: not a request
        g = next(g for g in got if g["number"] == "1618")
        self.assertEqual(g["type"], "PC")
        self.assertEqual(g["senators"], "MORENO")


class ArgentinaSpeechesWindowTests(unittest.TestCase):
    """ar_speeches stayed empty after the weekly of 24 October 2026 (25 October
    2026: Chris, "fix the 13 readers that stored nothing"): the three-week window
    never reached a published record, the older layout parsed as nothing, and the
    history backfill was recorded done after six records."""

    OLD = "\n".join([
        "1° de marzo de 2010 Asamblea Legislativa      Pág. 4", "", "SUMARIO", "",
        "1. Izamiento de la Bandera Nacional", "2. Comisiones de recepción",
        "3. Apéndice: Memoria detallada del estado de la Nación (Año 2009)", "",
        "Sr. Presidente.  – Queda abierta la sesión.", "1", "IZAMIENTO DE LA BANDERA NACIONAL",
        "Sr. Presidente. – Invito al señor presidente a izar la bandera.", "2",
        "COMISIONES DE RECEPCIÓN", "Sr. Senador Pichetto. – Pido la palabra.",
        "Sr. Presidente. – Tiene la palabra el senador Pichetto.",
        "Sr. Senador Pichetto. – Voy a mocionar para que la Asamblea autorice",
        "a la Presidencia a designar las comisiones.", "3", "APÉNDICE", "Sr. Nadie. – fuera."])

    @classmethod
    def setUpClass(cls):
        import ar_chamber
        cls.ar = ar_chamber

    def test_older_layout(self):
        turns = self.ar.vt_turns(self.OLD)
        members = [t for t in turns if not self.ar.is_chair(t["label"])]
        self.assertEqual([t["label"] for t in members], ["Sr. Senador Pichetto"] * 2)
        self.assertEqual(members[1]["debate"], "Comisiones de recepción")
        self.assertTrue(members[1]["text"].endswith("designar las comisiones."))
        self.assertEqual(self.ar.resolve("Sr. Senador Pichetto", [("sen/1", "PICHETTO, MIGUEL", "PJ")])[0],
                         "sen/1")

    def test_window_reaches_the_late_record(self):
        run = Recorder("ar", store())
        run.today, run.since = "2026-10-24", "2026-10-03"
        self.assertEqual(self.ar.speech_since(run), "2025-01-01")    # this year and last
        run.since = "2010-01-01"
        self.assertEqual(self.ar.speech_since(run), "2010-01-01")    # the backfill's stands

    def listing(self, n):
        import json
        rows = [{"FECHA DE SESION": "{0:02d}-09-2026".format(d), "TIPO DE SESION": "ORDINARIA",
                 "NRO DE REUNION": str(d), "URL VESION TAQUIGRAFICA":
                 "https://www.senado.gov.ar/parlamentario/sesiones/{0:02d}-09-2026/{0}/downloadTac".format(d)}
                for d in range(1, n + 1)]
        return json.dumps({"table": {"rows": rows}}).encode()

    def run_with(self, since, n=8):
        conn = store()
        logs, asked = [], []
        listing = self.listing(n)

        class Client:
            def get_bytes(self, url, *a, **k):
                asked.append(url)
                return listing if "DatosAbiertos" in url else b"%PDF-1.4"

        run = Recorder("ar", conn)
        run.client, run.today, run.since, run.log = Client(), "2026-10-24", since, logs.append
        real = self.ar.pdf_text
        self.ar.pdf_text = lambda raw: self.OLD
        try:
            self.ar.speeches(run)
        finally:
            self.ar.pdf_text = real
        return run, asked, logs, conn

    def test_weekly_cap_and_backfill_budget(self):
        run, asked, logs, conn = self.run_with("2026-10-03")
        self.assertEqual(len(asked), 1 + self.ar.MAX_PDFS)
        self.assertTrue(any("next run" in ln for ln in logs))
        # newest first: the latest sittings are read, the oldest wait for the next run
        self.assertEqual(cs.read_state(conn, "ar", "senado/2026-09-08/8"), (self.ar.VT_READER, "read"))
        self.assertEqual(cs.read_state(conn, "ar", "senado/2026-09-01/1")[1], None)
        run, asked, logs, conn = self.run_with("2010-01-01")            # the history backfill
        self.assertEqual(len(asked), 1 + 8)

    def test_a_record_read_by_the_older_reader_is_read_again(self):
        conn = store()
        cs.mark_read(conn, "ar", "senado/2010-02-24/01", "speeches", "2010-02-24", None, 0, 0, 1000,
                     "2026-10-23")
        self.assertTrue(self.ar.due(conn, "senado/2010-02-24/01", "2010-02-24", "2026-10-25"))
        cs.mark_read(conn, "ar", "senado/2010-02-24/01", "speeches", "2010-02-24", self.ar.VT_READER,
                     5, 0, 1000, "2026-10-25")
        self.assertFalse(self.ar.due(conn, "senado/2010-02-24/01", "2010-02-24", "2026-10-25"))

    def test_backfill_period_is_fresh(self):
        from src import history_plans
        plan = history_plans.all_plans()[("ar", "speeches")]
        self.assertEqual([p.label for p in plan.periods], ["since-2010-vt2"])
        self.assertIn("speeches", plan.periods[0].argv)


class ArgentinaOlderAsuntosTests(unittest.TestCase):
    """The history backfill read every sitting before the recent layout as 0
    pedidos (23 October 2026: Chris, 'Do whatever else is possible for parity')."""

    @classmethod
    def setUpClass(cls):
        import ar_chamber
        cls.ar = ar_chamber

    def by_number(self, name):
        return {g["number"]: g for g in self.ar.requests_in(fixture(name))}

    def test_every_project_is_read_in_each_layout(self):
        import re
        for name in ("ar-ae-20111102.txt.gz", "ar-ae-20141022.txt.gz", "ar-ae-20190717.txt.gz",
                     "ar-ae-0924.txt.gz"):
            text = fixture(name)
            section = self.ar.senadores_section(text)
            self.assertTrue(section, name)
            numbers = re.findall(r"(?m)^\s*S\s*\.\s*(\d[\d.]*)\s*/\s*\d{2}\b", section)
            got = self.ar.entries_in(text)
            self.assertEqual(len(got), len(numbers), name)
            self.assertTrue(all(e["senators"] for e in got), name)

    def test_2014_headers_and_participles(self):
        got = self.by_number("ar-ae-20141022.txt.gz")
        self.assertGreater(len(got), 40)
        self.assertEqual(got["2936"]["senators"], "MARINO")       # "Del Senador MARINO:" header
        self.assertTrue(got["2936"]["words"].startswith("solicitando informes"))
        self.assertEqual(got["2940"]["senators"], "ELIAS DE PEREZ")
        self.assertEqual(got["2978"]["senators"], "CIMADEVILLA y MORALES")
        self.assertEqual(got["2978"]["type"], "PC")

    def test_2011_shared_intro_and_broken_words(self):
        got = self.by_number("ar-ae-20111102.txt.gz")
        self.assertGreater(len(got), 30)
        self.assertEqual(got["2323"]["senators"], "PEREZ ALSINA")
        self.assertIn("Ruta Nacional", got["2323"]["words"])       # the intro carried down
        self.assertTrue(got["2323"]["words"].startswith("solicitando informes sobre"))
        everything = {e["number"]: e for e in self.ar.entries_in(fixture("ar-ae-20111102.txt.gz"))}
        self.assertEqual(everything["2099"]["senators"], "CANO")   # "del Se nador CANO"
        self.assertEqual(everything["2229"]["kind"], "ley")

    def test_2019_and_the_recent_grouped_header(self):
        got = self.by_number("ar-ae-20190717.txt.gz")
        self.assertEqual(got["1483"]["senators"], "CATALFAMO")      # "que so licita informes"
        recent = {e["number"]: e for e in self.ar.entries_in(fixture("ar-ae-0924.txt.gz"))}
        self.assertEqual((recent["1603"]["kind"], recent["1603"]["senators"]), ("ley", "CAPITANICH"))

    def test_listing_prefers_the_pdf_and_encodes_names(self):
        rows = [{"URL": "https://www.senado.gov.ar/parlamentario/parlamentaria/sesion02-11-11.pdf/"
                        "downloadEntrados", "FECHA REUNION": "2011-11-02"},
                {"URL": "https://www.senado.gov.ar/parlamentario/parlamentaria/sesion02-11-11.doc/"
                        "downloadEntrados", "FECHA REUNION": "2011-11-02"},
                {"URL": "https://www.senado.gov.ar/parlamentario/parlamentaria/SESION 17-09-14.pdf/"
                        "downloadEntrados", "FECHA REUNION": "2014-09-17"},
                {"URL": "https://www.senado.gov.ar/parlamentario/parlamentaria/miniSesión01-06-2016"
                        ".pdf/downloadEntrados", "FECHA REUNION": "2016-06-01"},
                {"URL": "https://www.senado.gov.ar/parlamentario/parlamentaria/sesiónesp01-06-2016"
                        ".pdf/downloadEntrados", "FECHA REUNION": "2016-06-01"},
                {"URL": "https://www.senado.gov.ar/x/old.pdf/downloadEntrados",
                 "FECHA REUNION": "2009-12-01"}]
        got = dict(self.ar.asuntos(rows, "2010-01-01"))
        self.assertEqual(sorted(got), ["2011-11-02", "2014-09-17", "2016-06-01"])
        self.assertEqual(len(got["2011-11-02"]), 1)
        self.assertIn(".pdf/", got["2011-11-02"][0])
        self.assertIn("SESION%2017-09-14.pdf", got["2014-09-17"][0])
        self.assertTrue(got["2014-09-17"][0].startswith("https://www.senado.gob.ar/"))
        self.assertEqual(len(got["2016-06-01"]), 2)
        self.assertIn("miniSesi%C3%B3n01", got["2016-06-01"][0])

    def test_a_sitting_read_by_the_older_reader_is_read_again(self):
        import json

        conn = store()
        cs.mark_read(conn, "ar", "ae/2014-10-22", "questions", "2014-10-22", None, 0, 0, 1000,
                     "2026-10-22")                                   # the first reader: 0
        cs.mark_read(conn, "ar", "ae/2019-07-17", "questions", "2019-07-17", self.ar.READER, 51,
                     3, 1000, "2026-10-22")                          # already re-read
        asked = []
        texts = {"sesion22-10-14": fixture("ar-ae-20141022.txt.gz")}

        class Client:
            def get_bytes(self, url, *a, **k):
                asked.append(url)
                if "DatosAbiertos" in url:
                    return json.dumps({"table": {"rows": [
                        {"URL": "https://www.senado.gov.ar/parlamentario/parlamentaria/"
                                "sesion22-10-14.pdf/downloadEntrados", "FECHA REUNION": "2014-10-22"},
                        {"URL": "https://www.senado.gov.ar/parlamentario/parlamentaria/"
                                "sesionordinaria17-07-19.pdf/downloadEntrados",
                         "FECHA REUNION": "2019-07-17"}]}}).encode()
                return b"%PDF-1.4 sesion22-10-14"

        run = Recorder("ar", conn)
        run.client = Client()
        run.since = "2010-01-01"
        real = self.ar.pdf_text
        self.ar.pdf_text = lambda raw: texts["sesion22-10-14"]
        try:
            self.ar.questions(run)
        finally:
            self.ar.pdf_text = real
        self.assertEqual(len(asked), 2)                    # the list, then 2014 only
        self.assertIn("sesion22-10-14", asked[1])
        self.assertEqual(cs.read_state(conn, "ar", "ae/2014-10-22"), (self.ar.READER, "read"))
        segments = conn.execute("SELECT segments FROM ar_record_reads WHERE doc_id=?",
                                ("ae/2014-10-22",)).fetchone()[0]
        self.assertGreater(segments, 40)

    def test_backfill_period_is_fresh(self):
        from src import history_plans
        plan = history_plans.all_plans()[("ar", "questions")]
        self.assertEqual([p.label for p in plan.periods], ["since-2010-ae2"])


class HungaryTests(unittest.TestCase):
    def test_parse_day_and_speech(self):
        import xml.etree.ElementTree as ET
        import hu_chamber as hu
        day = ET.fromstring(
            '<felszolalasok ulesnap="12" datum="2026.10.13."><esemeny>A T/123. számú '
            'törvényjavaslat általános vitája<felszolalas><sorszam>4</sorszam><felszolalo>Dr. Árvay '
            'Nikolett (TISZA)</felszolalo><felsztip>felszólalás</felsztip></felszolalas>'
            '<felszolalas><sorszam>5</sorszam><felszolalo>Elnök</felszolalo><felsztip>ülésvezetés'
            '</felsztip></felszolalas></esemeny><esemeny>Más<felszolalas><sorszam>4</sorszam>'
            '<felszolalo>Dr. Árvay Nikolett (TISZA)</felszolalo><felsztip>felszólalás</felsztip>'
            '</felszolalas></esemeny></felszolalasok>')
        date, rows = hu.parse_day(day)
        self.assertEqual(date, "2026-10-13")
        self.assertEqual([r["seq"] for r in rows], [4, 5])                 # the reprint dropped
        self.assertEqual([hu.substantive(r["kind"]) for r in rows], [True, False])
        self.assertEqual(hu.split_label(rows[0]["label"]), ("Dr. Árvay Nikolett", "TISZA"))
        one = ET.fromstring(
            '<felszolalas><felszolalo href="/web/guest/kepviselok_mobil?kepviselo=%7B%22id%22:'
            '%22a011%22%7D">Dr. Árvay Nikolett</felszolalo><beosztas/><felsz_szovege><div><p>'
            '<span>Tisztelt</span> Elnök Úr!</p><p>Második.</p></div></felsz_szovege></felszolalas>')
        got = hu.parse_speech(one)
        self.assertEqual(got["member_id"], "a011")
        self.assertEqual(got["text"], "Tisztelt Elnök Úr!\nMásodik.")

    def test_no_token_asks_the_public_pages_not_the_wapi(self):
        # 15 November 2026: without the token (or refused) the speeches come
        # from the site's public pages (hu_chamber.felicitas_speeches).
        import hu_chamber as hu
        from src.http import FetchError

        class NoClient:
            posts = 0

            def set_host_throttle(self, *a):
                pass

            def get_bytes(self, *a, **k):
                raise AssertionError("asked the W-API without a token")

            def post_json(self, url, body, feed, slug):
                NoClient.posts += 1
                raise FetchError(url, feed, slug, 1, "refused")

        old = os.environ.pop("HU_WAPI_TOKEN", None)
        try:
            run = Recorder("hu", store(), taxes=[])
            run.client = NoClient()
            hu.speeches(run)
            self.assertEqual((run.gaps, NoClient.posts), (2, 1))
        finally:
            if old is not None:
                os.environ["HU_WAPI_TOKEN"] = old

    def test_an_old_speech_with_no_text_is_read_as_empty_not_asked_again(self):
        # 22 December 2026: term 39's days 109-118 list speeches whose text the
        # W-API (and felicitas) never had; each run asked all 1,300 again.
        import xml.etree.ElementTree as ET
        from unittest import mock
        import hu_chamber as hu
        sittings = ET.fromstring('<ulesnapok><ulesnap><datum>2011.09.13.</datum><ulnap>110</ulnap>'
                                 '</ulesnap></ulesnapok>')
        day = ET.fromstring('<felszolalasok ulesnap="110" datum="2011.09.13."><esemeny>Napirend előtti'
                            '<felszolalas><sorszam>10</sorszam><felszolalo>X Y (Jobbik)</felszolalo>'
                            '<felsztip>napirend előtti felszólalás</felsztip></felszolalas></esemeny>'
                            '</felszolalasok>')
        empty = ET.fromstring('<felszolalas><felszolalo>X Y</felszolalo><felsz_szovege/></felszolalas>')
        asked = []

        def get(service, **params):
            asked.append(service)
            return {"ulesnap": sittings, "felszolalasok": day, "felszolalas": empty}[service]
        run = Recorder("hu", store(), taxes=[])
        run.since, run.term = "2011-01-01", 39
        with mock.patch.object(hu.hu_wapi, "Wapi") as wapi:
            wapi.return_value.token = "t"
            wapi.return_value.get.side_effect = get
            hu.speeches(run)
            self.assertEqual(cs.read_state(run.conn, "hu", "39/110")[1], "read")
            self.assertEqual(run.gaps, 1)
            asked.clear()
            hu.speeches(run)
            self.assertNotIn("felszolalas", asked)
        self.assertFalse(hu._settled("2026-10-01", "2026-10-21"))   # recent: asked again next run

    def test_job_exports_the_token_without_echoing_it(self):
        with open(os.path.join(ROOT, "jobs", "hu-weekly.sh")) as fh:
            job = fh.read()
        self.assertIn('set -a', job)
        self.assertNotIn("echo \"$HU_WAPI_TOKEN", job)
        self.assertNotIn("echo $HU_WAPI_TOKEN", job)


if __name__ == "__main__":
    unittest.main()
