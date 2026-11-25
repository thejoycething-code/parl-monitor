"""Remaining speech coverage (11 October 2026, branch gaps-speeches): Croatia,
Slovakia, Poland and Brazil on the shared chamber layer (src/chamber_store.py).

Fixtures (trimmed from the live sources, 11 October 2026):
  tests/fixtures/hr/fonogram-2017609-branitelji.html.gz  the Sabor's transcript
      of the joint debate on the veterans' bills (P.Z. 336 and 337), 24
      September 2026, cut after 95 contributions; page furniture and scripts
      removed
  tests/fixtures/pl/transcripts-66-2026-10-08-sample.json.gz  seven statements
      of the Sejm's 8 October 2026 list (the chair's day record, a secretary,
      a minister, a state secretary, deputies, one not delivered)
  tests/fixtures/pl/transcript-66-2026-10-08-6.html.gz    Mateusz Morawiecki
      on the 2027 budget, with the House's interjections
  tests/fixtures/pl/transcript-66-2026-10-08-248.html.gz  Grzegorz Lorek's
      statement on the abortion-pill vending machine (Oświadczenia)
  tests/fixtures/pl/transcript-pdf-66-2026-10-08-pages.txt.gz  seven of the
      180 pages of the 8 October 2026 day record (/transcripts/pdf) as pypdf
      reads them (21 October 2026): the morning, the budget debate, the
      members' statements, the day's close, the appendix's first page
  tests/fixtures/sk/rozprava-p1.html.gz  the first page of the NR SR's debate
      record on 11 October 2026, trimmed to six rows, with its pager
  tests/fixtures/br/discursos-2026-08.xml.gz  three plenary speeches of the
      Câmara's ListarDiscursosPlenario for August 2026
  tests/fixtures/br/texto-sample.html.gz  one speech page (TextoHTML.asp)
"""

import gzip
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import chamber_store as cs  # noqa: E402
from src import db, drain  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures")
TODAY = "2026-10-11"


def fixture(*parts):
    with gzip.open(os.path.join(FIX, *parts)) as fh:
        return fh.read().decode("utf-8")


def store():
    return db.init_db(db.connect(":memory:"))


def quiet(*_a, **_k):
    return None


class FakeClient:
    """Answers by URL suffix (else fragment), the longest first; counts fetches."""

    def __init__(self, routes, posts=None):
        self.routes = routes
        self.posts = posts or {}
        self.fetched = []

    def _find(self, url, routes):
        bare = url.split("?")[0]
        for test in (lambda f: bare.endswith(f), lambda f: f in url):
            for frag in sorted(routes, key=len, reverse=True):
                if test(frag):
                    self.fetched.append(frag)
                    return routes[frag]
        raise AssertionError("unexpected fetch: " + url)

    def get_json(self, url, feed, slug, **kw):
        body = self._find(url, self.routes)
        return json.loads(body) if isinstance(body, (str, bytes)) else body

    def get_text(self, url, feed, slug, **kw):
        return self._find(url, self.routes)

    def get_bytes(self, url, feed, slug, **kw):
        body = self._find(url, self.routes)
        if isinstance(body, Exception):
            raise body
        return body

    def post_form(self, url, fields, feed, slug, **kw):
        self.fetched.append("POST " + fields.get("__EVENTARGUMENT", ""))
        return self.posts[fields.get("__EVENTARGUMENT")]

    def enable_gzip(self, host):
        pass


def run_for(cc, conn, client, since, taxes=None):
    return cs.Run(cc, conn, client, TODAY, since, drain.Budget(600),
                  taxes if taxes is not None else cs.load_taxonomies(cc), log=quiet)


class SchemaTests(unittest.TestCase):

    def test_the_four_countries_have_speech_tables(self):
        for cc in ("hr", "sk", "pl", "br"):
            self.assertIn("{0}_speeches".format(cc), cs.tables(cc))
        # Additive: Poland and Brazil keep their questions.
        self.assertIn("pl_questions", cs.tables("pl"))
        self.assertIn("br_questions", cs.tables("br"))
        # Croatia's written questions joined on 19 October 2026 (src/pq_answers.py);
        # Slovakia's stay in sk_interpellations.
        self.assertIn("hr_questions", cs.tables("hr"))
        self.assertNotIn("sk_questions", cs.tables("sk"))
        self.assertTrue(set(cs.TABLES) <= set(db.TABLES))
        names = {r[0] for r in store().execute("SELECT name FROM sqlite_master")}
        self.assertTrue({"hr_speeches", "sk_speeches", "pl_speeches", "br_speeches"} <= names)

    def test_profiles_debate_report_and_live_read_know_them(self):
        from src import country_debatereport as dr, country_live as cl
        from src import country_since_vote as sv
        for cc in ("hr", "sk", "pl", "br"):
            self.assertIn(cc, sv.COUNTRIES)
            self.assertIn(cc, dr.COUNTRIES)
            self.assertIn(cc, dr.LANGUAGES)
            if cc == "br":      # the Senate's shorthand notes since 29 October 2026
                self.assertIn(cc, cl.COUNTRIES)
                continue
            # Collected, but none measured as a same-day source.
            self.assertNotIn(cc, cl.COUNTRIES)
            self.assertIn("collected", cl.NOT_QUALIFYING[cc])

    def test_government_roles_never_count_as_members(self):
        from src import country_since_vote as sv
        for role in ("Government (mandate on hold)", "Government or guest",
                     "Sekretarz Stanu w Ministerstwie Zdrowia", "predseda vlády SR",
                     "minister zdravotníctva SR"):
            self.assertTrue(sv.is_government(role), role)
        self.assertFalse(sv.is_government("member"))


class CroatiaTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        import hr_chamber
        cls.hr = hr_chamber
        cls.page = fixture("hr", "fonogram-2017609-branitelji.html.gz")
        cls.got = hr_chamber.turns_of(cls.page)

    def test_the_joint_debate_titles_days_and_speakers(self):
        got = self.got
        self.assertEqual(got["saziv"], "XI")
        self.assertEqual(len(got["titles"]), 2)
        self.assertTrue(got["titles"][0].startswith("Prijedlog zakona o izmjenama i dopunama "
                                                    "Zakona o hrvatskim braniteljima"))
        first = got["turns"][0]
        self.assertEqual(first["date"], "2026-09-24")
        names = {(t["speaker"], t["party"]) for t in got["turns"]}
        self.assertIn(("Šašlin, Stipan", "HDZ"), names)
        self.assertIn(("Bakić, Damir", "Možemo!"), names)

    def test_interruptions_are_cut(self):
        for t in self.got["turns"]:
            self.assertNotIn("Upadica", t["text"])

    def test_the_chair_is_found_by_the_shape_of_the_record(self):
        turns = self.got["turns"]
        chair = self.hr.chair_turns(turns)
        self.assertTrue(chair)
        self.assertEqual({turns[i]["speaker"] for i in chair} - {
            "Jandroković, Gordan", "Reiner, Željko", "Penava, Ivan"}, set())
        # Members on the floor are never the chair.
        for i, t in enumerate(turns):
            if t["speaker"] in ("Šašlin, Stipan", "Bakić, Damir", "Miletić, Marin"):
                self.assertNotIn(i, chair)

    def test_speeches_stored_once_for_a_joint_debate(self):
        conn = store()
        conn.execute("INSERT INTO hr_members (slug, name, party, mandate, saziv) VALUES "
                     "('saslin-stipan-11-saziv', 'Šašlin, Stipan', 'HDZ', 'Aktivan', 11)")
        conn.execute("INSERT INTO hr_members (slug, name, party, mandate, saziv) VALUES "
                     "('medved-tomo-11-saziv', 'Medved, Tomo', 'HDZ', 'U mirovanju', 11)")
        run = run_for("hr", conn, None, "2026-09-01")
        members = self.hr.roster(conn)
        # The same transcript printed under both items' ids (2017609, 2017610).
        self.hr.process(run, 2017609, self.got, members)
        n = conn.execute("SELECT COUNT(*) FROM hr_speeches").fetchone()[0]
        self.hr.process(run, 2017610, self.got, members)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM hr_speeches").fetchone()[0], n)
        row = conn.execute("SELECT areas, person_id, role, url FROM hr_speeches WHERE speaker = "
                           "'Šašlin, Stipan'").fetchone()
        self.assertIn(5, json.loads(row[0]))
        self.assertEqual((row[1], row[2]), ("saslin-stipan-11-saziv", "member"))
        self.assertIn("tdrid=", row[3])
        chairs = conn.execute("SELECT COUNT(*) FROM hr_speeches WHERE speaker IN "
                              "('Jandroković, Gordan')").fetchone()[0]
        self.assertEqual(chairs, 0)
        reads = conn.execute("SELECT feed, date, status FROM hr_record_reads").fetchall()
        self.assertEqual({r[1] for r in reads}, {"2026-09-24"})

    def test_roles(self):
        self.assertEqual(self.hr.role_of({"party": "HDZ"}, ("x", "U mirovanju")),
                         "Government (mandate on hold)")
        self.assertEqual(self.hr.role_of({"party": None}, None), "Government or guest")
        self.assertEqual(self.hr.role_of({"party": "SDP"}, ("y", "Aktivan")), "member")

    def test_a_settled_transcript_is_not_fetched_again(self):
        conn = store()
        conn.execute("INSERT INTO hr_transcripts (tdrid, saziv, last_date) VALUES "
                     "(2017609, 'XI', '2026-09-24')")
        conn.execute("INSERT INTO hr_transcripts (tdrid, saziv, last_date) VALUES "
                     "(2017500, 'XI', '2026-06-01')")
        cs.mark_read(conn, "hr", "tdrid-2017609", "speeches", "2026-09-24", "2026-09-24|95",
                     90, 3, 1000, "2026-09-26")
        run = run_for("hr", conn, None, "2026-09-01")
        todo = self.hr.candidates(run, 2017609)
        self.assertNotIn(2017609, todo)           # read, and its last day is a week old
        self.assertNotIn(2017500, todo)           # debated before --since
        self.assertIn(2017619, todo)              # just above the newest: not yet known


class PolandTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        import pl_chamber
        cls.pl = pl_chamber

    def test_a_statement_is_the_speaker_alone(self):
        got = self.pl.parse_statement(fixture("pl", "transcript-66-2026-10-08-6.html.gz"))
        self.assertTrue(got["point"].startswith("29. Pierwsze czytanie rządowego projektu "
                                                "ustawy budżetowej na rok 2027"))
        self.assertEqual(got["label"], "Poseł Mateusz Morawiecki")
        for noise in ("Oklaski", "Głos z sali", "Frydrych", "Przebieg posiedzenia"):
            self.assertNotIn(noise, got["text"])
        statement = self.pl.parse_statement(fixture("pl", "transcript-66-2026-10-08-248.html.gz"))
        self.assertEqual(statement["point"], "Oświadczenia")

    def test_the_chair_and_secretaries_are_never_fetched(self):
        listed = json.loads(fixture("pl", "transcripts-66-2026-10-08-sample.json.gz"))
        wanted = [st["num"] for st in listed["statements"] if self.pl.wanted(st)]
        self.assertEqual(wanted, [2, 3, 6, 111, 248])
        roles = {st["num"]: self.pl.role_of(st) for st in listed["statements"]}
        self.assertEqual(roles[6], "member")
        self.assertEqual(roles[2], "Minister Finansów i Gospodarki")
        self.assertIn("not delivered", roles[111])

    def test_collect_store_and_resume(self):
        listed = fixture("pl", "transcripts-66-2026-10-08-sample.json.gz")
        lorek = fixture("pl", "transcript-66-2026-10-08-248.html.gz")
        budget = fixture("pl", "transcript-66-2026-10-08-6.html.gz")
        routes = {
            "/term10/proceedings": [{"number": 66, "dates": ["2026-10-07", "2026-10-08",
                                                             "2026-10-09"]},
                                    {"number": 0, "dates": ["2027-01-01"]}],
            "/proceedings/66/2026-10-08/transcripts": listed,
            "/proceedings/66/2026-10-09/transcripts": {"statements": []},
            "/proceedings/66/2026-10-07/transcripts": {"statements": []},
            "/transcripts/248": lorek,
        }
        for n in (2, 3, 6, 111):
            routes["/2026-10-08/transcripts/{0}".format(n)] = budget
        client = FakeClient(routes)
        conn = store()
        conn.execute("INSERT INTO pl_members (mp_key, term, mp_id, name, club) VALUES "
                     "('10/216', 10, 216, 'Grzegorz Lorek', 'PiS')")
        self.pl.speeches(run_for("pl", conn, client, "2026-10-01"))
        row = conn.execute("SELECT speaker, party, person_id, areas, debate, role FROM pl_speeches "
                           "WHERE speech_id = '66/2026-10-08#248'").fetchone()
        self.assertEqual(row[:3], ("Grzegorz Lorek", "PiS", "10/216"))
        self.assertIn(1, json.loads(row[3]))
        self.assertEqual((row[4], row[5]), ("Oświadczenia", "member"))
        self.assertNotIn("/transcripts/0", " ".join(client.fetched))
        reads = dict(conn.execute("SELECT doc_id, status FROM pl_record_reads WHERE feed = "
                                  "'speeches'").fetchall())
        # A day whose record is not published yet is not marked read.
        self.assertEqual(reads, {"66/2026-10-08": "read"})
        client.fetched.clear()
        self.pl.speeches(run_for("pl", conn, client, "2026-10-01"))
        self.assertFalse([f for f in client.fetched if "/transcripts/" in f])


class PolandDayRecordTests(unittest.TestCase):
    """The day's whole record (the PDF) cut by the statement list (21 October
    2026, branch pl-speeches-fast). The fixture is seven pages of 8 October
    2026's record as pypdf reads them: the morning, the budget debate, the
    members' statements, the day's close and the appendix's first page."""

    @classmethod
    def setUpClass(cls):
        import pl_chamber
        cls.pl = pl_chamber
        cls.text = fixture("pl", "transcript-pdf-66-2026-10-08-pages.txt.gz")
        cls.listed = json.loads(fixture("pl", "transcripts-66-2026-10-08-sample.json.gz"))

    def test_the_record_is_cut_at_each_listed_speaker(self):
        got = self.pl.split_day(self.text, self.listed["statements"])
        self.assertEqual(sorted(got), [1, 2, 3, 6, 111, 248])
        self.assertTrue(got[2]["text"].startswith("Szanowna Pani Marszałek! Wysoka Izbo! Mam "
                                                  "zaszczyt przedstawić"))
        self.assertTrue(got[248]["text"].startswith("Szanowny Panie Marszałku! Wysoka Izbo! "
                                                    "Aborcjoniści"))
        for n, seg in got.items():
            # the chair's words, the page furniture and the House's noise are cut
            for noise in ("Wicemarszałek", "posiedzenie Sejmu w dniu", "(Oklaski)",
                          "Głos z sali"):
                self.assertNotIn(noise, seg["text"], (n, noise))
        self.assertIn("przedsiębiorców", got[2]["text"])       # a line-end hyphen joined
        self.assertEqual(got[6]["head"], "Projekty ustaw dotyczące ustawy budżetowej na rok 2027")
        self.assertIn("porządku dziennego", got[2]["before"])  # the chair opened the point
        self.assertEqual(got[248]["head"], "Oświadczenia poselskie")
        self.assertEqual(got[1]["head"], None)                 # the day's first page
        # The unspoken statement, from the appendix: its club line cut, its group's point.
        self.assertEqual(got[111]["points"], (29, 30))
        self.assertTrue(got[111]["text"].startswith("Panie Marszałku! Wysoka Izbo! Panie Ministrze!"))
        # (the sample list names nobody after him, so his cut runs on here)
        self.assertNotIn("Koalicja Obywatelska", got[111]["text"][:300])

    def test_the_point_is_read_where_it_may_change(self):
        seg = {"head": "A", "before": "Dziękuję bardzo."}
        self.assertFalse(self.pl.point_changes(seg, "A"))
        self.assertTrue(self.pl.point_changes(seg, "B"))
        self.assertTrue(self.pl.point_changes(dict(seg, before="Przystępujemy do rozpatrzenia "
                                                   "punktu 31. porządku dziennego"), "A"))

    def _routes(self, pdf):
        lorek = fixture("pl", "transcript-66-2026-10-08-248.html.gz")
        budget = fixture("pl", "transcript-66-2026-10-08-6.html.gz")
        routes = {
            "/term10/proceedings": [{"number": 66, "dates": ["2026-10-08"]}],
            "/proceedings/66/2026-10-08/transcripts": self.listed,
            "/proceedings/66/2026-10-08/transcripts/pdf": pdf,
            "/transcripts/248": lorek,
        }
        for n in (2, 3, 6, 111):
            routes["/2026-10-08/transcripts/{0}".format(n)] = budget
        return routes

    def test_collect_from_the_day_record(self):
        client = FakeClient(self._routes(b"%PDF-1.7 the day"))
        conn = store()
        conn.execute("INSERT INTO pl_members (mp_key, term, mp_id, name, club) VALUES "
                     "('10/216', 10, 216, 'Grzegorz Lorek', 'PiS')")
        old = (self.pl.PDF_MIN, self.pl.day_text)
        self.pl.PDF_MIN, self.pl.day_text = 1, lambda raw: self.text
        try:
            self.pl.speeches(run_for("pl", conn, client, "2026-10-01"))
        finally:
            self.pl.PDF_MIN, self.pl.day_text = old
        pages = sorted(f for f in client.fetched if "/transcripts/" in f and "pdf" not in f)
        # The first statement's page for its point, and 3's and Lorek's, where
        # the running head changed (the day's first page prints none); 6 and
        # the unspoken 111 come from the PDF alone.
        self.assertEqual(pages, ["/2026-10-08/transcripts/2", "/2026-10-08/transcripts/3",
                                 "/transcripts/248"])
        rows = dict(conn.execute("SELECT speech_id, debate FROM pl_speeches").fetchall())
        self.assertEqual(rows["66/2026-10-08#248"], "Oświadczenia")
        sources = dict(conn.execute("SELECT doc_id, version FROM pl_record_reads WHERE feed = "
                                    "'speech-file'").fetchall())
        self.assertEqual(sources["66/2026-10-08#6"], "day-pdf")
        self.assertEqual(sources["66/2026-10-08#111"], "day-pdf")
        self.assertIsNone(sources["66/2026-10-08#2"])
        reads = dict(conn.execute("SELECT doc_id, status FROM pl_record_reads WHERE feed = "
                                  "'speeches'").fetchall())
        self.assertEqual(reads, {"66/2026-10-08": "read"})
        row = conn.execute("SELECT speaker, party, person_id FROM pl_speeches WHERE speech_id = "
                           "'66/2026-10-08#248'").fetchone()
        self.assertEqual(tuple(row), ("Grzegorz Lorek", "PiS", "10/216"))

    def test_a_day_record_that_is_not_a_pdf_falls_back(self):
        client = FakeClient(self._routes(b"<html>busy</html>"))
        conn = store()
        old = self.pl.PDF_MIN
        self.pl.PDF_MIN = 1
        try:
            self.pl.speeches(run_for("pl", conn, client, "2026-10-01"))
        finally:
            self.pl.PDF_MIN = old
        pages = sorted(f for f in client.fetched if "/transcripts/" in f and "pdf" not in f)
        self.assertEqual(len(pages), 5)                    # every statement, one at a time
        self.assertEqual(conn.execute("SELECT status FROM pl_record_reads WHERE doc_id = "
                                      "'66/2026-10-08'").fetchone()[0], "read")


class SlovakiaTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        import sk_chamber
        cls.sk = sk_chamber
        cls.page = fixture("sk", "rozprava-p1.html.gz")

    def test_rows_and_the_chair(self):
        rows = self.sk.parse_page(self.page)
        self.assertEqual(len(rows), 6)
        first = rows[0]
        self.assertEqual((first["speaker"], first["date"], first["meeting"], first["vid"]),
                         ("Matejičková, Zuzana", "2026-10-01", "61", "376258"))
        self.assertEqual(first["office"], "poslankyňa NR SR")
        self.assertTrue(first["print"])
        chairs = [r["speaker"] for r in rows if self.sk.is_chair(r)]
        self.assertEqual(chairs, ["Raši, Richard", "Žiga, Peter"])
        fields = self.sk.postback_fields(self.page, "Page$2")
        self.assertEqual((fields["__VIEWSTATE"], fields["__EVENTARGUMENT"]), ("abc&1", "Page$2"))

    def test_collect_once_per_speech_with_the_club(self):
        older = self.page.replace("1. 10. 2026", "1. 9. 2026")
        client = FakeClient({"schodze/rozprava/vyhladavanie": self.page}, {"Page$2": older})
        conn = store()
        conn.execute("INSERT INTO sk_members (mp_id, name, club, term) VALUES "
                     "(1159, 'Matejičková, Zuzana', 'SMER - SD', 9)")
        self.sk.speeches(run_for("sk", conn, client, "2026-09-20"))
        rows = conn.execute("SELECT speech_id, speaker, party, person_id, areas, url FROM "
                            "sk_speeches").fetchall()
        self.assertEqual(len(rows), 1)                     # the duplicate row stored once
        sid, who, club, pid, areas, url = rows[0]
        self.assertEqual((sid, who, club, pid), ("61/376258", "Matejičková, Zuzana", "SMER - SD",
                                                 "1159"))
        self.assertIn(5, json.loads(areas))
        self.assertTrue(url.startswith("https://tv.nrsr.sk/archiv/schodza/9/61?id=376258"))
        self.assertIn("POST Page$2", client.fetched)       # walked until past --since
        read = conn.execute("SELECT doc_id, segments, matched, status FROM sk_record_reads"
                            ).fetchall()
        self.assertEqual([tuple(r) for r in read], [("9/2026-10-01", 2, 1, "read")])

    def test_a_week_old_day_read_whole_stops_the_walk(self):
        state = {"2026-10-01": "read", "2026-10-08": "read"}
        self.assertTrue(self.sk.settled(state, "2026-10-01", "2026-10-07"))
        self.assertFalse(self.sk.settled(state, "2026-10-08", "2026-10-07"))   # text may lag
        state["2026-09-24"] = "partial"                    # an older day cut short
        self.assertFalse(self.sk.settled(state, "2026-10-01", "2026-10-07"))


class BrazilTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        import br_chamber
        cls.br = br_chamber
        cls.xml = fixture("br", "discursos-2026-08.xml.gz")
        cls.page = fixture("br", "texto-sample.html.gz")

    def test_list_and_bill(self):
        got = self.br.listed_speeches(self.xml)
        self.assertEqual(len(got), 3)
        self.assertEqual((got[0]["nome"], got[0]["partido"], got[0]["data"], got[0]["fase"]),
                         ("Cabo Gilberto Silva", "PL", "2026-08-12", "BC"))
        self.assertEqual(self.br.bill_of("O Deputado discutiu o Projeto de Lei nº 956, de 2015, "
                                         "que dispõe"), "PL 956/2015")
        self.assertEqual(self.br.bill_of("a Proposta de Emenda à Constituição nº 3, de 2021"),
                         "PEC 3/2021")

    def test_words_are_the_speakers_own(self):
        words = self.br.speech_words(self.page)
        self.assertTrue(words.startswith("Sr. Presidente"))
        self.assertNotIn("O SR. CABO GILBERTO SILVA", words)
        mixed = ("<p>O SR. FULANO (PL - SP. Sem revisão do orador.) - Falo do aborto. (Palmas.)</p>"
                 "<p>O SR. PRESIDENTE (Hugo Motta. Bloco/REPUBLICANOS - PB) - Censura não!</p>"
                 "<p>O SR. FULANO (PL - SP) - E concluo.</p>")
        self.assertEqual(self.br.speech_words(mixed).split(), "Falo do aborto. E concluo.".split())

    def test_labels_split_across_source_lines_before_2022(self):
        # 15 November 2026: pages before 2022 break the label inside its bold
        # tag, so every one read as empty (samples from the Mini's archive).
        old = self.br.speech_words(fixture("br", "texto-15-2019-n-187360-4.html.gz"))
        self.assertTrue(old.startswith("Sr. Presidente, apesar de ser Deputado por Minas"))
        cpi = self.br.speech_words(fixture("br", "texto-126-2021-497441-3.html.gz"))
        self.assertGreater(len(cpi), 2000)
        self.assertNotIn("ALICE PORTUGAL", cpi)
        new = self.br.speech_words(fixture("br", "texto-216-2023-3335585-1.html.gz"))
        self.assertEqual(len(new), 2227)                 # unchanged from 2022 on

    def test_senate_speeches_by_date_and_their_own_words(self):
        # 13 November 2026: the Senate's speeches were never collected. The
        # list by date (fixture: 3 of October 2026's 244, captured from the
        # Mini) gives the Senate's summary and index; 524318 and 524315 are
        # on our ground by them and read whole, 524604 is not.
        import json as _json
        listed = self.br.listed_senado_speeches(
            _json.loads(fixture("br", "senado-discursos-2026-10.json.gz")))
        self.assertEqual(sorted(sp["id"] for sp in listed), ["524315", "524318", "524604"])
        own = ("A SRA. DAMARES ALVES (Bloco Parlamentar Aliança/REPUBLICANOS - DF. Para discursar.) "
               "– Sr. Presidente, defendo a vida desde a concepção e sou contra o aborto e a "
               "legalização do aborto no Brasil.\n"
               "O SR. PRESIDENTE (Davi Alcolumbre. Bloco Parlamentar Democracia/UNIÃO - AP) – "
               "Obrigado, Senadora.")
        off = "O SR. PAULO PAIM (Bloco Parlamentar/PT - RS) – Falo da escala 6x1 e do descanso."
        client = FakeClient({"ListarDiscursosPlenario": "<sessoesDiscursos/>",
                             "plenario/lista/discursos": fixture("br", "senado-discursos-2026-10.json.gz"),
                             "texto-integral/524318": own, "texto-integral/524315": off,
                             "texto-integral/524604": fixture("br", "senado-texto-524604.txt.gz")})
        conn = store()
        conn.execute("INSERT INTO br_members (member_key, chamber, source_id, name, uf) VALUES "
                     "('senado-6335', 'senado', '6335', 'Damares Alves', 'DF')")
        self.br.speeches(run_for("br", conn, client, "2026-10-01"))
        self.assertNotIn("texto-integral/524604", client.fetched)
        rows = conn.execute("SELECT speech_id, speaker, person_id, role, chamber, text FROM "
                            "br_speeches").fetchall()
        self.assertEqual([r[:5] for r in rows],
                         [("sf-524318", "Damares Alves", "senado-6335", "member", "Senado Federal")])
        self.assertNotIn("Obrigado, Senadora", rows[0][5])
        client.fetched.clear()
        self.br.speeches(run_for("br", conn, client, "2026-10-01"))
        self.assertNotIn("texto-integral/524318", client.fetched)   # remembered

    def test_only_summaries_on_our_ground_are_read_whole(self):
        client = FakeClient({"ListarDiscursosPlenario": self.xml, "TextoHTML.asp": self.page,
                             "plenario/lista/discursos": {"DiscursosSessao": {}}})
        conn = store()
        conn.execute("INSERT INTO br_members (member_key, chamber, source_id, name, uf) VALUES "
                     "('camara-220574', 'camara', '220574', 'Cabo Gilberto Silva', 'PB')")
        self.br.speeches(run_for("br", conn, client, "2026-08-01"))
        self.assertEqual(client.fetched.count("TextoHTML.asp"), 1)
        row = conn.execute("SELECT speaker, party, person_id, role, areas, chamber FROM "
                           "br_speeches").fetchone()
        self.assertEqual(row[:4], ("Cabo Gilberto Silva", "PL", "camara-220574", "member"))
        self.assertIn(7, json.loads(row[4]))
        self.assertEqual(tuple(conn.execute("SELECT segments, matched, status FROM br_record_reads "
                                            "WHERE feed = 'speeches'").fetchone()), (3, 1, "read"))
        client.fetched.clear()
        self.br.speeches(run_for("br", conn, client, "2026-08-01"))
        self.assertNotIn("TextoHTML.asp", client.fetched)   # remembered, not fetched again

    def test_an_empty_text_is_not_read_and_asked_again_by_a_new_reader(self):
        # 15 November 2026: 3,175 Câmara texts before 2022 came back with no
        # words and were marked read, so never asked again.
        client = FakeClient({"ListarDiscursosPlenario": self.xml,
                             "TextoHTML.asp": "<html><p>Sessão sem rótulo</p></html>",
                             "plenario/lista/discursos": {"DiscursosSessao": {}}})
        conn = store()
        run = run_for("br", conn, client, "2026-08-01")
        self.br.speeches(run)
        self.assertEqual(client.fetched.count("TextoHTML.asp"), 1)
        self.assertEqual([tuple(r) for r in conn.execute(
                             "SELECT status, version, chars FROM br_record_reads "
                             "WHERE feed = 'speech-file'")],
                         [("empty", self.br.EMPTY_READER, 0)])
        self.assertTrue(conn.execute("SELECT 1 FROM gaps WHERE detail LIKE "
                                     "'%came back with no words (Câmara)%'").fetchone())
        self.assertTrue(run.only_permanent_gaps())
        client.fetched.clear()
        self.br.speeches(run_for("br", conn, client, "2026-08-01"))
        self.assertNotIn("TextoHTML.asp", client.fetched)   # same reader: not again
        # A row marked read with no words by the old code, or empty under an
        # older reader, is asked again.
        conn.execute("UPDATE br_record_reads SET status='read', version=NULL "
                     "WHERE feed='speech-file'")
        client.routes["TextoHTML.asp"] = self.page
        self.br.speeches(run_for("br", conn, client, "2026-08-01"))
        self.assertEqual(client.fetched.count("TextoHTML.asp"), 1)
        self.assertEqual(conn.execute("SELECT status FROM br_record_reads WHERE "
                                      "feed = 'speech-file'").fetchone()[0], "read")

    def test_senate_2015_and_2016_are_read_one_senator_at_a_time(self):
        # 25 November 2026: the plenary list answers Sessoes null for 2015 and
        # 2016 (probed from the Mini), but each senator's own list has the
        # speeches. Shapes as probed (DiscursosParlamentar v5, senator 5012,
        # speech 411831 of 10 March 2015); the texts here are made up.
        lista = {"ListaParlamentarLegislatura": {"Parlamentares": {"Parlamentar": [
            {"IdentificacaoParlamentar": {"CodigoParlamentar": "5012"}},
            {"IdentificacaoParlamentar": {"CodigoParlamentar": "4981"}}]}}}
        mine = {"DiscursosParlamentar": {"Parlamentar": {
            "IdentificacaoParlamentar": {"CodigoParlamentar": "5012",
                                         "NomeParlamentar": "Randolfe Rodrigues"},
            "Pronunciamentos": {"Pronunciamento": [
                {"CodigoPronunciamento": "411831", "DataPronunciamento": "2015-03-10",
                 "TipoUsoPalavra": {"Sigla": "DIS", "Descricao": "Discurso"},
                 "SiglaPartidoParlamentarNaData": "PSOL", "UfParlamentarNaData": "AP",
                 "SiglaCasaPronunciamento": "SF",
                 "TextoResumo": "Defesa da vida desde a concepção e críticas ao aborto.",
                 "Indexacao": "ABORTO, VIDA"},
                {"CodigoPronunciamento": "411900", "DataPronunciamento": "2015-03-11",
                 "TipoUsoPalavra": {"Sigla": "DIS"}, "SiglaCasaPronunciamento": "SF",
                 "TextoResumo": "Obras na BR-156.", "Indexacao": "RODOVIA"},
                {"CodigoPronunciamento": "999", "DataPronunciamento": "2015-03-12",
                 "SiglaCasaPronunciamento": "CN", "TextoResumo": "Aborto.",
                 "Indexacao": "ABORTO"}]}}}}
        other = {"DiscursosParlamentar": {"Parlamentar": {
            "IdentificacaoParlamentar": {"CodigoParlamentar": "4981"}}}}
        text = ("O SR. RANDOLFE RODRIGUES (Bloco Socialismo e Democracia/PSOL - AP. Sem "
                "revisão do orador.) - Sr. Presidente, defendo a vida desde a concepção e sou "
                "contra o aborto e a legalização do aborto no Brasil.\n"
                "O SR. PRESIDENTE (Renan Calheiros. PMDB - AL) - Obrigado, Senador.")
        client = FakeClient({"ListarDiscursosPlenario": "<sessoesDiscursos/>",
                             "legislatura/54.json": lista, "legislatura/55.json": lista,
                             "senador/5012/discursos.json": mine,
                             "senador/4981/discursos.json": other,
                             "texto-integral/411831": text})
        conn = store()
        run = run_for("br", conn, client, "2015-01-01")
        run.until = "2015-12-31"
        self.br.senado_speeches(run)
        self.assertNotIn("plenario/lista/discursos", client.fetched)
        self.assertEqual(client.fetched.count("senador/5012/discursos.json"), 1)
        self.assertNotIn("texto-integral/999", client.fetched)      # Congress, not SF
        rows = conn.execute("SELECT speech_id, speaker, chamber, date, doc_id, text FROM "
                            "br_speeches").fetchall()
        self.assertEqual([tuple(r[:5]) for r in rows],
                         [("sf-411831", "Randolfe Rodrigues", "Senado Federal", "2015-03-10",
                           "senado-sessao-d2015-03-10")])
        self.assertNotIn("Obrigado, Senador", rows[0][5])
        self.assertEqual(self.br.legislatures("2011-01-01", "2011-12-31"), [53, 54])

    def test_senate_years_around_the_gap_keep_the_plenary_list(self):
        client = FakeClient({"ListarDiscursosPlenario": "<sessoesDiscursos/>",
                             "plenario/lista/discursos": {"DiscursosSessao": {}}})
        run = run_for("br", store(), client, "2014-01-01")
        run.until = "2014-12-31"
        self.br.senado_speeches(run)
        self.assertFalse([f for f in client.fetched if "legislatura" in f or "senador/" in f])
        self.assertIn("plenario/lista/discursos", client.fetched)

    def test_senate_lists_stay_inside_a_month(self):
        # 15 November 2026: 25 February to 27 March failed in every year.
        import datetime
        for start, end in self.br.windows("2010-01-01", "2026-12-31",
                                          self.br.SENADO_WINDOW_DAYS):
            a, b = datetime.date.fromisoformat(start), datetime.date.fromisoformat(end)
            self.assertLess((b - a).days, 28)
