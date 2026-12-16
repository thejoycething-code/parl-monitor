"""What was said and asked in the chamber (parity layer 5, 10 October 2026):
src/chamber_store.py and the per-country collectors tools/<cc>_chamber.py.

Fixtures (trimmed from the live sources, 10 October 2026):
  tests/fixtures/nl/verslag-2026-10-06-vragenuur.xml.gz  the Tweede Kamer's
      Handelingen of 6 October 2026, two agenda items kept (Vragenuur and
      Regeling van werkzaamheden)
  tests/fixtures/ch/transcripts-sample.json.gz  eight Amtliches Bulletin rows:
      the 26.029 inclusion bill (21 September 2026, where 'IVG' is the
      disability-insurance law) and the abortion constitutional initiative
      25.455 (29 September 2026), each with the chair
"""

import gzip
import json
import os
import sqlite3
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import chamber_store as cs  # noqa: E402
from src import country_edition as ce  # noqa: E402
from src import db, drain  # noqa: E402
from src import filter as filt  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures")
TODAY = "2026-10-10"


def fixture(*parts):
    with gzip.open(os.path.join(FIX, *parts)) as fh:
        return fh.read()


def mini_taxonomy():
    """Area 1 with one tier-1 and one tier-2 term, for the guard tests."""
    fd, path = tempfile.mkstemp(suffix=".yaml")
    with os.fdopen(fd, "w") as fh:
        fh.write("version: test\nareas:\n  1_abortion:\n    tier1: [\"abortus*\"]\n"
                 "    tier2: [\"anticonceptie*\"]\n")
    try:
        return filt.load_taxonomy(path)
    finally:
        os.remove(path)


def cs_conn():
    from src import db
    return db.init_db(db.connect(":memory:"))


class FakeClient:
    """Answers by URL fragment; counts the documents fetched."""

    def __init__(self, routes):
        self.routes = routes
        self.fetched = []

    def _find(self, url):
        for frag, body in self.routes.items():
            if frag in url:
                self.fetched.append(frag)
                return body
        raise AssertionError("unexpected fetch: " + url)

    def get_json(self, url, feed, slug, **kw):
        body = self._find(url)
        return json.loads(body) if isinstance(body, (str, bytes)) else body

    def get_bytes(self, url, feed, slug, **kw):
        return self._find(url)


def store():
    return db.init_db(db.connect(":memory:"))


class SchemaTests(unittest.TestCase):

    def test_tables_follow_the_feeds_and_are_declared(self):
        self.assertIn("nl_questions", cs.tables("nl"))
        self.assertNotIn("ch_questions", cs.tables("ch"))   # the Swiss edition has Vorstösse
        self.assertTrue(set(cs.TABLES) <= set(db.TABLES))
        conn = store()
        names = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        self.assertTrue(set(cs.TABLES) <= names)
        self.assertNotIn("ch_questions", names)


class GuardTests(unittest.TestCase):
    """The long-transcript guard: a speech is matched in its own passages."""

    def setUp(self):
        self.taxes = [mini_taxonomy()]

    def test_tier_one_passage_matches(self):
        m = cs.classify_speech(self.taxes, "Wij spreken vandaag over abortus en de kliniek.")
        self.assertEqual(m.areas, [1])
        self.assertEqual(m.tier, 1)
        self.assertIn("abortus", m.excerpt)

    def test_tier_two_alone_needs_a_tier_one_debate_title(self):
        body = "De minister moet de anticonceptie vergoeden."
        self.assertFalse(cs.classify_speech(self.taxes, body,
                                            cs.classify_title(self.taxes, "Begroting VWS")))
        m = cs.classify_speech(self.taxes, body,
                               cs.classify_title(self.taxes, "Wet afbreking abortus"))
        self.assertEqual((m.areas, m.tier), ([1], 2))

    def test_a_debate_title_never_lends_its_areas(self):
        m = cs.classify_speech(self.taxes, "Voorzitter, ik heb een vraag over de begroting.",
                               cs.classify_title(self.taxes, "Wet afbreking abortus"))
        self.assertFalse(m)

    def test_the_excerpt_shows_the_term(self):
        body = ("Voorzitter, " + "de begroting en de lasten en de rente " * 30 +
                "en daarom spreek ik over abortus vandaag. " + "Meer over de begroting. " * 20)
        m = cs.classify_speech(self.taxes, body)
        self.assertIn("abortus", m.excerpt)
        self.assertLessEqual(len(m.excerpt), cs.EXCERPT)

    def test_questions_take_tier_two(self):
        m = cs.classify_question(self.taxes, "Vragen over anticonceptie voor jongeren")
        self.assertEqual((m.areas, m.tier), ([1], 2))


class NetherlandsTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        import nl_chamber
        cls.nl = nl_chamber
        cls.xml = fixture("nl", "verslag-2026-10-06-vragenuur.xml.gz")
        cls.turns = nl_chamber.parse_verslag(cls.xml)

    def test_turns_carry_debate_speaker_and_party(self):
        debates = {t[1] for t in self.turns}
        self.assertEqual(debates, {"Vragenuur", "Regeling van werkzaamheden"})
        ergin = [t for t in self.turns if t[3] == "Ergin"]
        self.assertTrue(ergin)
        self.assertEqual(ergin[0][4], "DENK")

    def test_the_chair_is_marked_and_the_label_is_not_the_speech(self):
        self.assertTrue(any(t[6] for t in self.turns))          # the voorzitter
        import re
        label = re.compile(r"^(De heer|Mevrouw|Minister|Staatssecretaris) [^.]{0,60}:")
        for t in self.turns:
            self.assertIsNone(label.match(t[7]), t[7][:60])

    def test_collect_store_and_skip_an_unchanged_report(self):
        listing = {"value": [
            {"Id": "a8685b4b-0000", "Soort": "Tussenpublicatie", "Status": "Ongecorrigeerd",
             "GewijzigdOp": "2026-10-07T01:00:00", "Vergadering_Id": "vg-10",
             "Vergadering": {"Id": "vg-10", "Titel": "10e vergadering", "Datum":
                             "2026-10-06T00:00:00+02:00"}}]}
        client = FakeClient({"OData/v4/2.0/Verslag?": listing,
                             "Verslag(a8685b4b-0000)/resource": self.xml})
        conn = store()
        taxes = cs.load_taxonomies("nl")
        run = cs.Run("nl", conn, client, TODAY, "2026-10-01", drain.Budget(600), taxes,
                     log=lambda *_: None)
        self.nl.speeches(run)
        rows = conn.execute("SELECT speaker, party, areas, debate FROM nl_speeches").fetchall()
        self.assertTrue(rows)
        self.assertIn(("Ergin", "DENK"), {(r[0], r[1]) for r in rows})
        self.assertTrue(all(r[2] != "[]" for r in rows))
        reads = conn.execute("SELECT segments, matched, status FROM nl_record_reads").fetchone()
        self.assertEqual(reads[1], len(rows))
        self.assertGreater(reads[0], reads[1])
        # The same version again: listed and re-stamped, not fetched again.
        client.fetched.clear()
        run2 = cs.Run("nl", conn, client, "2026-10-11", "2026-10-01", drain.Budget(600), taxes,
                      log=lambda *_: None)
        self.nl.speeches(run2)
        self.assertNotIn("Verslag(a8685b4b-0000)/resource", client.fetched)
        self.assertEqual(conn.execute("SELECT last_seen FROM nl_record_reads").fetchone()[0],
                         "2026-10-11")

    def test_history_listing_pages_past_250_without_top(self):
        # With "$top" the portal sends no nextLink: history saw only 250 Verslagen.
        def verslag(n):
            return {"Id": "v-%d" % n, "Soort": "Eindpublicatie", "Status": "Gecorrigeerd",
                    "GewijzigdOp": "2015-01-01T00:00:00", "Vergadering_Id": "vg-%d" % n,
                    "Vergadering": {"Id": "vg-%d" % n, "Titel": "x", "Datum":
                                    "2015-01-%02dT00:00:00+01:00" % (n + 1)}}
        nxt = "https://gegevensmagazijn.tweedekamer.nl/OData/v4/2.0/Verslag?$skip=1"
        urls = []

        class Pager(FakeClient):
            def get_json(self, url, feed, slug, **kw):
                if "Verslag?" not in url:
                    return FakeClient.get_json(self, url, feed, slug, **kw)
                urls.append(url)
                if "$skip=1" in url:
                    return {"value": [verslag(1)]}
                return {"value": [verslag(0)], "@odata.nextLink": nxt}

        client = Pager({"/resource": self.xml})
        conn = store()
        run = cs.Run("nl", conn, client, TODAY, "2010-01-01", drain.Budget(600),
                     cs.load_taxonomies("nl"), log=lambda *_: None)
        self.nl.speeches(run)
        self.assertEqual(len(urls), 2)
        self.assertNotIn("top", urls[0])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM nl_record_reads").fetchone()[0], 2)

    def test_questions_parse_asker_party_and_minister(self):
        z = {"Nummer": "2026Z21771", "Soort": "Schriftelijke vragen",
             "Onderwerp": "Deepfake pornografie van vrouwelijke politici",
             "GestartOp": "2026-10-09T00:00:00+02:00", "Afgedaan": False, "ZaakActor": [
                 {"ActorNaam": "Q.M. Rajkowski", "ActorFractie": "VVD", "Relatie": "Medeindiener"},
                 {"ActorNaam": "S.C. Kröger", "ActorFractie": "PRO", "Relatie": "Indiener"},
                 {"ActorNaam": "D.M. van Weel", "Functie": "minister van Justitie en Veiligheid",
                  "Relatie": "Gericht aan"}]}
        q = self.nl.parse_question(z)
        self.assertEqual(q["asker"], "S.C. Kröger and 1 other(s)")
        self.assertEqual(q["party"], "PRO")
        self.assertEqual(q["addressee"], "minister van Justitie en Veiligheid")
        self.assertIsNone(q["answered"])
        self.assertEqual(q["date"], "2026-10-09")

    def test_best_version_prefers_the_corrected_record(self):
        vs = [{"Vergadering_Id": "x", "Soort": "Tussenpublicatie", "GewijzigdOp": "2026-10-09"},
              {"Vergadering_Id": "x", "Soort": "Eindpublicatie", "GewijzigdOp": "2026-10-08"}]
        self.assertEqual(self.nl.best_versions(vs)["x"]["Soort"], "Eindpublicatie")


class SwitzerlandTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        import ch_chamber
        cls.ch = ch_chamber
        cls.rows = json.loads(fixture("ch", "transcripts-sample.json.gz"))["d"]
        cls.by_file = cs.load_taxonomies("ch", by_file=True)

    def areas(self, row):
        text = self.ch.speech_text(row["Text"])
        lang = self.ch.language(row.get("LanguageOfText"), text)
        return cs.classify_speech(self.ch.taxes_for(self.by_file, lang), self.ch.mask(text)).areas

    def run_for(self, until=None):
        import ch_chamber
        asked = []

        class Client:
            def get_json(self, url, feed, slug, **kw):
                asked.append(url)
                return {"d": {"results": [{"MeetingDate": "20150601", "Modified": None,
                                           "MeetingCouncilAbbreviation": "N"}]}}
        conn = store()
        cs.mark_read(conn, "ch", "N-20150601", "speeches", "2015-06-01", "0", 1, 0, 1, TODAY)
        run = cs.Run("ch", conn, Client(), TODAY, "2015-01-01", drain.Budget(600), {},
                     log=lambda *_: None)
        run.until = until
        return ch_chamber, run, asked

    def test_a_past_year_ends_at_until(self):
        ch_chamber, run, asked = self.run_for("2015-12-31")
        ch_chamber.speeches(run)
        self.assertIn("MeetingDate%20le%20'20151231'", asked[0])
        ch_chamber, run, asked = self.run_for()
        ch_chamber.speeches(run)
        self.assertNotIn("MeetingDate%20le", asked[0])

    def test_a_listing_cut_short_is_a_gap(self):
        ch_chamber, run, asked = self.run_for()
        with mock.patch.object(ch_chamber, "PAGE", 1), mock.patch.object(ch_chamber, "MAX_PAGES", 3):
            ch_chamber.speeches(run)
        self.assertEqual((len(asked), run.gaps), (3, 1))

    def test_ivg_the_disability_law_is_not_abortion(self):
        inclusion = [r for r in self.rows if r["MeetingDate"] == "20260921"
                     and not self.ch.is_chair(r["SpeakerFunction"])]
        self.assertTrue(inclusion)
        for r in inclusion:
            self.assertNotIn(1, self.areas(r), r["SpeakerFullName"])

    def test_the_abortion_debate_is_abortion_in_both_languages(self):
        debate = [r for r in self.rows if r["MeetingDate"] == "20260929"
                  and not self.ch.is_chair(r["SpeakerFunction"])]
        langs = set()
        for r in debate:
            text = self.ch.speech_text(r["Text"])
            langs.add(self.ch.language(r.get("LanguageOfText"), text))
            self.assertIn(1, self.areas(r), r["SpeakerFullName"])
        self.assertEqual(langs, {"DE", "FR"})

    def test_chair_label_and_layout_marks(self):
        self.assertTrue(self.ch.is_chair("P-M"))
        self.assertTrue(self.ch.is_chair("1VP-F"))
        self.assertFalse(self.ch.is_chair("BR-F"))
        self.assertEqual(self.ch.role_of("BR-F"), "Federal Councillor")
        text = self.ch.speech_text("<pd_text><p><b>Bühler Manfred</b> (V, BE): Frau Kollegin, "
                                   "Sie argumentieren[GZ]</p></pd_text>")
        self.assertEqual(text, "Frau Kollegin, Sie argumentieren")


class AustriaTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        import at_chamber
        cls.at = at_chamber
        cls.page = json.loads(fixture("at", "sitzung-xxviii-96-kinderschutz.json.gz"))
        cls.html = fixture("at", "rede-a-16-19-18-01017985.html.gz").decode("utf-8")

    def test_contributions_carry_the_debate_and_the_speech_file(self):
        got = self.at.contributions(self.page)
        self.assertEqual(len(got), 18)
        debate_id, debate, who, party, kind, url = got[0]
        self.assertEqual((who, party), ("Ricarda Berger", "FPÖ"))
        self.assertEqual(debate, "Dringlicher Antrag zum Kinderschutz")
        self.assertTrue(url.startswith("https://www.parlament.gv.at/dokument/XXVIII/NRSITZ/96/"))
        self.assertNotIn("#", url)
        minister = [g for g in got if "Regierungsbank" in g[4]][0]
        self.assertEqual(self.at.role_of(minister[4], minister[3]), "Federal Government")

    def test_a_club_letter_after_the_name_is_the_party(self):
        for who, want in (("Rudolf Silvan (S)", ("Rudolf Silvan", "SPÖ", "member")),
                          ("Marco Schreuder (G/W)", ("Marco Schreuder", "Grüne/W", "member")),
                          ("Elisabeth Grossmann (S/St)", ("Elisabeth Grossmann", "SPÖ/Stmk.", "member")),
                          ("Dipl.-Ing. (FH) Martha Bißmann (A)", ("Dipl.-Ing. (FH) Martha Bißmann", "ohne Klub", "member")),
                          ("BM Dr. Karin Kneissl (A)", ("BM Dr. Karin Kneissl", None, "Federal Government")),
                          ("MEP Thomas Waitz (G)", ("MEP Thomas Waitz", "Grüne", "MEP")),
                          ("VA Mag. Bernhard Achitz (A)", ("VA Mag. Bernhard Achitz", None, "Ombudsman Board"))):
            self.assertEqual(self.at.labels(who, "", None), want)
        self.assertEqual(self.at.labels("Ricarda Berger", "Contra", "FPÖ"), ("Ricarda Berger", "FPÖ", "member"))
        self.assertEqual(self.at.labels("Mag. X (V)", "Stellungnahme Regierungsbank", None),
                         ("Mag. X", None, "Federal Government"))

    def test_stored_speakers_are_relabelled_once(self):
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE at_speeches (speech_id, speaker, party, role)")
        conn.executemany("INSERT INTO at_speeches VALUES (?,?,?,?)", [
            ("a", "Rudolf Silvan (S)", None, "Federal Government"), ("b", "BM X (V)", None, "Federal Government"),
            ("c", "Ricarda Berger", "FPÖ", "member")])
        self.assertEqual(self.at.relabel(conn), 2)
        self.assertEqual(conn.execute("SELECT * FROM at_speeches ORDER BY 1").fetchall(), [
            ("a", "Rudolf Silvan", "SPÖ", "member"), ("b", "BM X", None, "Federal Government"),
            ("c", "Ricarda Berger", "FPÖ", "member")])
        self.assertEqual(self.at.relabel(conn), 0)

    def test_speech_text_is_the_speech_alone(self):
        text = self.at.speech_text(self.html)
        self.assertIn("Abtreibung", text)
        self.assertNotIn("Die angezeigte Rede", text)
        self.assertNotIn("Sitzung, XXVIII. GP", text)
        self.assertNotIn("Beifall", text)                       # the benches, not the speaker
        m = cs.classify_speech(cs.load_taxonomies("at"), text)
        self.assertIn(1, m.areas)

    def test_interjections_never_lend_an_area(self):
        text = self.at.speech_text("<main><p>Name (FPÖ), 96. Sitzung, XXVIII. GP des NR, 19:13 "
                                   "RN/149 19.13 Abgeordnete Name (FPÖ): Wir reden über das "
                                   "Budget. (Ruf bei der FPÖ: Abtreibung ist Mord!) Danke.</p>"
                                   "</main>")
        self.assertEqual(text.split(), "Wir reden über das Budget. Danke.".split())


class BrazilTests(unittest.TestCase):

    def test_addressee_from_the_ementa(self):
        import br_chamber
        self.assertEqual(br_chamber.addressee(
            "Requer informações ao Ministro de Estado da Saúde, Sr. Alexandre Padilha, acerca "
            "de eventuais reuniões"), "Ministro de Estado da Saúde")
        self.assertEqual(br_chamber.addressee(
            "Requer informações ao Ministério das Relações Exteriores acerca das providências"),
            "Ministério das Relações Exteriores")

    def test_ric_list_asked_in_slices_of_ninety_days(self):
        """22 October 2026: the API answers 400 for 1 March to 22 October."""
        import br_chamber
        self.assertEqual(br_chamber.windows("2026-10-01", "2026-10-22"),
                         [("2026-10-01", "2026-10-22")])
        w = br_chamber.windows("2026-03-01", "2026-10-22")
        self.assertEqual(w[0], ("2026-07-25", "2026-10-22"))
        self.assertEqual(w[1], ("2026-04-26", "2026-07-24"))
        self.assertEqual(w[-1], ("2026-03-01", "2026-04-25"))

    def test_untracked_answers_are_not_called_unanswered(self):
        conn = store()
        cs.store_question(conn, "br", {
            "question_id": "RIC 1/2026", "kind": "request", "date": "2026-10-08",
            "title": "Requer informações sobre o aborto legal", "asker": "Deputada X",
            "party": "PL", "addressee": "Ministro da Saúde", "answered": "untracked"},
            cs.Match([1], ["aborto"], 1), TODAY)
        got = cs.edition_items(conn, "br", "2026-10-01", "2026-10-09", {})
        self.assertEqual(got[0]["takeaway"],
                         "Request for information from Deputada X (PL) to Ministro da Saúde")


class FranceTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        import fr_chamber
        cls.fr = fr_chamber
        cls.date, cls.items = fr_chamber.parse_sitting(fixture("fr", "compte-rendu-2027o1n011.xml.gz"))

    def test_debates_are_the_level_one_points_and_each_question(self):
        debates = {i[0] for i in self.items}
        self.assertIn("Questions au gouvernement: Mobilisation lycéenne", debates)
        self.assertTrue(any(d and d.startswith("Réponse intégrale aux violences") for d in debates))
        self.assertEqual(self.date, "2026-10-07")

    def test_the_chair_is_left_out_and_turns_are_joined(self):
        self.assertFalse([i for i in self.items if self.fr.CHAIR.match(i[2])])
        pairs = [(i[0], i[1]) for i in self.items]
        for a, b in zip(pairs, pairs[1:]):
            self.assertNotEqual(a, b)                           # consecutive turns merged
        self.assertEqual(self.fr.split_name("Mme Sandrine Josso (Dem)"),
                         ("Mme Sandrine Josso", "Dem"))

    def test_sessions_and_uids(self):
        self.assertEqual(self.fr.sessions_for("2026-09-01", "2026-10-10"),
                         ["S2026E1", "S2026E2", "S2027O1"])
        self.assertEqual(self.fr.uid("S2027O1", 12), "CRSANR5L17S2027O1N012")

    def test_questions_classified_on_the_index_not_the_text(self):
        import zipfile
        with open(os.path.join(FIX, "fr", "questions-ecrites-sample.json.zip"), "rb") as fh:
            zf = zipfile.ZipFile(fh)
            qs = {n: self.fr.parse_question(json.loads(zf.read(n))["question"], "written")
                  for n in zf.namelist()}
        taxes = cs.load_taxonomies("fr")
        condoms = qs["json/QANR5L17QE18270.json"]
        self.assertEqual(condoms["question_id"], "QE 18270")
        self.assertEqual(condoms["party"], "GDR")
        self.assertTrue(condoms["asker"].startswith("M. Stéphane Peu"))
        self.assertIn(1, cs.classify_question(taxes, condoms["title"], condoms["text"]).areas)
        music = qs["json/QANR5L17QE18826.json"]          # its text names 'soins palliatifs'
        self.assertFalse(cs.classify_question(taxes, music["title"], music["text"]))


class PolandTests(unittest.TestCase):

    def test_interpellations(self):
        import pl_chamber
        recs = json.loads(fixture("pl", "interpellations-sample.json.gz"))
        conn = store()
        conn.execute("INSERT INTO pl_members (mp_key, term, mp_id, name, club) VALUES "
                     "('10/36', 10, 36, 'Posłanka X', 'KO')")
        roster = pl_chamber.members(conn)
        taxes = cs.load_taxonomies("pl")
        got = {r["num"]: pl_chamber.parse(r, "interpellation", roster) for r in recs}
        child = got[20130]
        self.assertEqual(child["question_id"], "I 10/20130")
        self.assertEqual((child["asker"], child["party"]), ("Posłanka X and 7 other(s)", "KO"))
        self.assertIn(6, cs.classify_question(taxes, child["title"]).areas)
        self.assertFalse(cs.classify_question(taxes, got[20311]["title"]))
        self.assertTrue(got[20311]["url"].startswith("https://sejm.gov.pl/"))


class PortugalTests(unittest.TestCase):

    def test_questions_and_requests(self):
        import pt_chamber
        rec = {"Assunto": "Acesso ao planeamento familiar e a métodos contracetivos",
               "Autores": [{"GP": "PCP", "idCadastro": "1", "nome": "Paula Santos"}],
               "DataEnvio": "2026-10-02", "Destinatarios": [
                   {"nomeEntidade": "Ministra da Saúde", "respostas": [
                       {"dataResposta": "2026-11-02"}]}],
               "Id": "231000", "Legislatura": "XVII", "Nr": "102", "Sessao": "2",
               "Tipo": "Pergunta"}
        q = pt_chamber.parse(rec)
        self.assertEqual(q["question_id"], "XVII/2/P/102")
        self.assertEqual((q["asker"], q["party"], q["addressee"], q["answered"]),
                         ("Paula Santos", "PCP", "Ministra da Saúde", "2026-11-02"))
        self.assertIn(1, cs.classify_question(cs.load_taxonomies("pt"), q["title"]).areas)
        self.assertEqual(pt_chamber.parse(dict(rec, Tipo="Requerimento"))["kind"], "request")


    def test_the_assembleias_summaries_are_kept_and_marked(self):
        import pt_chamber
        rec = {"Id": "335869", "DataReuniaoPlenaria": "2023-02-16",
               "Deputados": {"GP": "PS", "idCadastro": "1594", "nome": "Ana Exemplo"},
               "MembrosGoverno": {"nome": None}, "ActividadesRelacionadas": [],
               "Sumario": "Declaração política", "Resumo":
               "Refere-se ao incumprimento da lei da interrupção voluntária da gravidez " * 6,
               "Publicacao": [{"URLDiario": "https://debates.parlamento.pt/x"}]}
        motion = dict(rec, Id="2", Resumo="Apreciação da Moção de Censura n.º 1")
        many = dict(rec, Id="3", Resumo=None, Sumario="A; B; C; Interrupção voluntária da gravidez")
        late = dict(rec, Id="4", DataReuniaoPlenaria="2025-02-16")
        conn = store()
        run = cs.Run("pt", conn, None, TODAY, "2022-03-29", drain.Budget(600),
                     cs.load_taxonomies("pt"), log=lambda *_: None)
        run.term, run.until = "XV", "2024-03-25"
        with mock.patch.object(pt_chamber.pt, "fetch_dataset",
                               lambda *a: [rec, motion, many, late]):
            pt_chamber.interventions(run)
        rows = conn.execute("SELECT * FROM pt_speeches").fetchall()
        self.assertEqual([r["speech_id"] for r in rows], ["int:335869"])
        self.assertEqual((rows[0]["speaker"], rows[0]["party"], rows[0]["person_id"]),
                         ("Ana Exemplo", "PS", "1594"))
        self.assertTrue(rows[0]["excerpt"].startswith(pt_chamber.SUMMARY_MARK))
        for line in rows[0]["text"].splitlines():
            self.assertTrue(line.startswith(pt_chamber.SUMMARY_MARK))
        cs.reclassify(conn, "pt", cs.load_taxonomies("pt"), log=lambda *_: None)
        self.assertTrue(conn.execute("SELECT excerpt FROM pt_speeches").fetchone()[0]
                        .startswith(pt_chamber.SUMMARY_MARK))


    def test_the_sitting_legislatures_summaries_fill_days_the_diario_never_gave(self):
        import pt_chamber
        rec = {"Id": "400001", "DataReuniaoPlenaria": "2026-10-15",
               "Deputados": {"GP": "CH", "idCadastro": "9", "nome": "Rui Exemplo"},
               "MembrosGoverno": {"nome": None}, "ActividadesRelacionadas": [],
               "Sumario": "Declaração política", "Resumo":
               "Refere-se à interrupção voluntária da gravidez e à eutanásia",
               "Publicacao": [{"URLDiario": "https://debates.parlamento.pt/y"}]}
        read_day = dict(rec, Id="400002", DataReuniaoPlenaria="2026-10-14")
        conn = store()
        conn.execute("INSERT INTO pt_speeches (speech_id, doc_id, date, speaker, text) "
                     "VALUES ('XVII/2/9#4', 'XVII/2/9', '2026-10-14', 'X', 'y')")
        run = cs.Run("pt", conn, None, "2026-12-14", "2026-11-23", drain.Budget(600),
                     cs.load_taxonomies("pt"), log=lambda *_: None)
        with mock.patch.object(pt_chamber.pt, "fetch_dataset", lambda *a: [rec, read_day]):
            pt_chamber.interventions(run)
        got = [r[0] for r in conn.execute(
            "SELECT speech_id FROM pt_speeches WHERE speech_id LIKE 'int:%'")]
        self.assertEqual(got, ["int:400001"])


class BelgiumTests(unittest.TestCase):

    def test_record_speakers_parties_and_items(self):
        import be_chamber
        raw = ("<html><body><h2>01 Agenda</h2><h2>02 Vraag van Els Van Hoof aan Frank "
               "Vandenbroucke over \"Euthanasie\"</h2><p>Plenumvergadering du jeudi 8 octobre "
               "2026</p><p class=NormalNL><span class=oraspr>02.01</span><span class=oraspr> "
               "Els Van Hoof </span>(cd&amp;v): Mijnheer de minister, de euthanasiewet.</p>"
               "<p>Tweede alinea.</p><p class=NormalNL><span class=oraspr>De voorzitter</span>: "
               "Dank u.</p><p>Niet van de spreker.</p><p><span class=oraspr>02.02</span> "
               "<span class=oraspr>Frank Vandenbroucke</span>, ministre: Antwoord.</p>"
               "</body></html>").encode("cp1252")
        date, items = be_chamber.parse_record(raw)
        self.assertEqual(date, "2026-10-08")
        self.assertEqual(len(items), 2)
        item_no, debate, who, party, text, office = items[0]
        self.assertEqual((item_no, who, party), ("02", "Els Van Hoof", "cd&v"))
        self.assertTrue(debate.startswith("Vraag van Els Van Hoof"))
        self.assertEqual(text, "Mijnheer de minister, de euthanasiewet.\nTweede alinea.")
        self.assertNotIn("Niet van de spreker", items[1][4])
        self.assertEqual((items[1][2], items[1][5]), ("Frank Vandenbroucke", "ministre"))

    def test_a_record_whose_word_preamble_is_long_still_has_its_date(self):
        """13 November 2026: the 55th's last records open with a Word style
        sheet longer than 200,000 characters; the date was looked for only
        before it, so legislature 55's history stopped at sitting 295."""
        import be_chamber
        raw = ("<html><head><style>" + "p.x{margin:0}" * 20000 + "</style></head><body>"
               "<p>Séance plénière Plenumvergadering du Jeudi 21 mars 2024 Après-midi</p>"
               "</body></html>").encode("cp1252")
        self.assertEqual(be_chamber.parse_record(raw)[0], "2024-03-21")

    def test_an_earlier_legislatures_questions_never_ask_the_main_site(self):
        # 13 November 2026: the main site's firewall refused our crawl of the
        # 55th; an earlier legislature is read from data.lachambre.be only
        # (tests/test_history_backfill_be.py has the whole route).
        import be_chamber
        from types import SimpleNamespace
        asked = []

        class Client:
            def get_bytes(self, url, feed, name, headers=None):
                asked.append(url)
                return b"<result><start>0</start><total>0</total><items></items></result>"

        run = SimpleNamespace(client=Client(), since="2024-05-01", until="2024-06-09",
                              today="2026-11-13", term=55, taxes=cs.load_taxonomies("be"),
                              gaps=[], log=lambda *_: None, conn=cs_conn(), dry_run=True)
        run.gap = lambda *a, **k: run.gaps.append(a)
        run.out_of_time = lambda *a: False
        run.question = lambda rec, m: None
        run.read = lambda *a: None
        be_chamber.questions(run)
        self.assertEqual(asked, ["https://data.lachambre.be/v0/qrva?leg=55&start=0"])
        self.assertEqual(run.gaps, [])

    def test_the_current_legislatures_empty_slice_is_asked_again_without_the_status(self):
        import be_chamber
        from types import SimpleNamespace
        asked = []

        class Client:
            def get_bytes(self, url, feed, name):
                asked.append("STATUS_SL" in url)
                return b"<br />\tPas de r&eacute;sultat"

        run = SimpleNamespace(client=Client(), since="2026-11-01", until=None,
                              today="2026-11-13", term=None, taxes=cs.load_taxonomies("be"),
                              gaps=[], log=lambda *_: None)
        run.gap = run.gaps.append
        run.question = lambda rec, m: None
        run.read = lambda *a: None
        be_chamber.questions(run)
        self.assertEqual(asked, [True, False, True, False])

    def test_an_earlier_legislatures_archived_records_are_read_without_a_request(self):
        import be_chamber
        raw = ("<html><body><p>Séance plénière du Jeudi 21 mars 2024</p><h2>02 Euthanasie</h2>"
               "<p class=NormalNL><span class=oraspr>02.01</span><span class=oraspr> Els Van Hoof"
               " </span>(cd&amp;v): Over euthanasie bij minderjarigen.</p></body></html>").encode("cp1252")

        class Client:
            def __init__(self, raw_dir):
                self.raw_dir = raw_dir

            def get_bytes(self, *a, **k):
                raise AssertionError("no request may be made")

        with tempfile.TemporaryDirectory() as raw_dir, mock.patch.dict(
                os.environ, {"BE_CRIV_CACHE": ""}), mock.patch.object(
                be_chamber, "record_cache", lambda: None):
            os.makedirs(os.path.join(raw_dir, "2026-10-23"))
            with gzip.open(os.path.join(raw_dir, "2026-10-23",
                                        "be-rollcalls_criv-55-295.json.gz"), "wb") as fh:
                fh.write(raw)
            conn = store()
            run = cs.Run("be", conn, Client(raw_dir), "2026-11-13", "2019-06-20",
                         drain.Budget(600), cs.load_taxonomies("be"), log=lambda *_: None)
            run.term, run.until = "55", "2024-06-09"
            be_chamber.speeches(run)
        self.assertEqual(run.gaps, 0)
        self.assertEqual(cs.read_state(conn, "be", "55/295")[0], "2024-03-21")

    def test_the_cap_counts_the_sittings_read_not_those_already_held(self):
        import be_chamber
        page = ("<html><body><p>Séance plénière du Jeudi {0} mars 2024</p></body></html>")
        with tempfile.TemporaryDirectory() as raw_dir, mock.patch.object(
                be_chamber, "record_cache", lambda: None), mock.patch.object(
                be_chamber, "MAX_SITTINGS_TERM", 1):
            os.makedirs(os.path.join(raw_dir, "2026-10-23"))
            for n, day in ((294, 14), (295, 21)):
                with gzip.open(os.path.join(raw_dir, "2026-10-23",
                                            "be-rollcalls_criv-55-{0}.json.gz".format(n)), "wb") as fh:
                    fh.write(page.format(day).encode("cp1252"))
            conn, said = store(), []
            for _ in range(3):
                run = cs.Run("be", conn, mock.Mock(raw_dir=raw_dir), "2026-11-13", "2019-06-20",
                             drain.Budget(600), cs.load_taxonomies("be"), log=said.append)
                run.term, run.until = "55", "2024-06-09"
                said.append("--")
                be_chamber.speeches(run)
        self.assertEqual([cs.read_state(conn, "be", "55/{0}".format(n))[1] for n in (294, 295)],
                         ["read", "read"])
        runs = "\n".join(said).split("--")[1:]
        self.assertEqual(["the rest next run" in r for r in runs], [True, False, False])

    def test_a_maintenance_page_is_not_a_record(self):
        import be_chamber
        date, items = be_chamber.parse_record(b"<html><p>Site under maintenance!</p></html>")
        self.assertIsNone(date)
        self.assertEqual(items, [])


class EditionTests(unittest.TestCase):
    """Speeches grouped by debate, questions one each, in the framework."""

    def setUp(self):
        self.conn = store()
        m = cs.Match([1], ["abortus*"], 1, "Over abortus: een uitspraak.")
        for i, who in enumerate(("Flach", "Van der Plas", "Flach")):
            cs.store_speech(self.conn, "nl", {
                "speech_id": "vg#{0}".format(i), "doc_id": "vg", "date": "2026-10-07",
                "debate_id": "act-1", "debate": "Demonstratierecht", "speaker": who,
                "party": "SGP" if who == "Flach" else "BBB", "role": "member",
                "text": "abortus", "url": "https://example.org/v"}, m, TODAY)
        cs.store_speech(self.conn, "nl", {
            "speech_id": "vg#9", "doc_id": "vg", "date": "2026-10-07", "debate_id": "act-2",
            "debate": "Asiel", "speaker": "X", "text": "asiel"}, cs.Match([11], ["asiel*"], 1, "asiel"),
            TODAY)
        cs.store_question(self.conn, "nl", {
            "question_id": "2026Z1", "kind": "written", "date": "2026-10-08",
            "title": "Vragen over abortus", "asker": "A. Lid", "party": "SGP",
            "addressee": "minister van VWS", "answered": None, "url": "https://example.org/q"},
            cs.Match([1], ["abortus*"], 1), TODAY)
        cs.mark_read(self.conn, "nl", "vg", "speeches", "2026-10-07", "v1", 900, 4, 10, TODAY)
        self.conn.commit()

    def test_items(self):
        got = cs.edition_items(self.conn, "nl", "2026-10-03", "2026-10-09", {})
        speeches = [i for i in got if i["kind"] == "speech"]
        self.assertEqual(len(speeches), 1)                      # migration hidden; one debate
        self.assertEqual(speeches[0]["title"], "Demonstratierecht")
        self.assertIn("3 speeches", speeches[0]["takeaway"])
        self.assertIn("Flach, Van der Plas", speeches[0]["takeaway"])
        q = [i for i in got if i["kind"] == "question"][0]
        self.assertIn("Written question from A. Lid (SGP) to minister van VWS", q["takeaway"])
        self.assertIn("no answer recorded yet", q["takeaway"])

    def test_rendered_in_the_netherlands_edition_not_its_dm(self):
        with tempfile.TemporaryDirectory() as d:
            text = ce.render(self.conn, ce.adapter("nl"), "2026-10-09", since="2026-10-02",
                             directory=d)
            dm = ce.dm_summary(self.conn, ce.adapter("nl"), "2026-10-09", since="2026-10-02",
                               directory=d)
        self.assertIn("## Said in the chamber", text)
        self.assertIn("## Questions", text)
        self.assertIn("*Demonstratierecht*", text)
        self.assertIn("Said in the chamber: 1 report(s) read in the window, 900 speeches", text)
        self.assertNotIn("—", text)
        self.assertNotIn("Demonstratierecht", dm)                # NL3: the DM is votes only

    def test_a_speech_table_of_its_own_shape_is_left_to_its_reader(self):
        """20 October 2026: the EU's eu_speeches (no chamber, debate_id or
        speaker) raised IndexError in every country_edition.gather for the
        EU, so the EU tracker read none of its own items."""
        self.assertTrue(cs.shared_speeches(self.conn, "nl"))
        self.assertTrue(cs.shared_speeches(self.conn, "zz"))           # no table: no rows
        self.assertFalse(cs.shared_speeches(self.conn, "eu"))          # the store's own eu_speeches
        self.conn.execute("INSERT INTO eu_speeches (speech_id, person_id, date, debate, excerpt, "
                          "areas, tier, first_seen, last_seen) VALUES ('s1', 1, '2026-10-07', 'Debate', 'x', '[1]', 1, "
                          "'2026-10-08', '2026-10-08')")
        self.assertEqual(cs.edition_items(self.conn, "eu", "2026-10-03", "2026-10-09", {}), [])
        self.assertTrue(ce.gather(self.conn, ce.adapter("eu"), "2026-10-03", "2026-10-09") is not None)

    def test_an_older_question_answered_in_the_window_is_an_item(self):
        """21 October 2026 (QUESTIONS_FROM): answers take months, so the
        edition lists a question asked before its window when the answer came
        in it, with the answer's line."""
        from src import pq_answers
        cs.store_question(self.conn, "nl", {
            "question_id": "2026Z0", "kind": "written", "date": "2026-06-10",
            "title": "Vragen over euthanasie", "asker": "B. Lid", "party": "CU",
            "addressee": "minister van VWS", "answered": None, "url": "https://example.org/q0"},
            cs.Match([1], ["euthanas*"], 1), TODAY)
        cs.store_question(self.conn, "nl", {
            "question_id": "2026Z00", "kind": "written", "date": "2026-06-11",
            "title": "Vragen over abortus", "asker": "C. Lid", "party": "CU",
            "addressee": "minister van VWS", "answered": None, "url": "https://example.org/q00"},
            cs.Match([1], ["abortus*"], 1), TODAY)
        pq_answers.store(self.conn, "nl", "2026Z0", pq_answers.Answer(
            "answered", answer_text="Nee.", answered="2026-10-06", ministry="minister van VWS"),
            TODAY, "1")
        pq_answers.store(self.conn, "nl", "2026Z00", pq_answers.Answer(
            "answered", answer_text="Ja.", answered="2026-09-01"), TODAY, "1")
        self.conn.commit()
        got = cs.edition_items(self.conn, "nl", "2026-10-03", "2026-10-09", {})
        keys = sorted(i["key"] for i in got if i["kind"] == "question")
        self.assertEqual(keys, ["2026Z0", "2026Z1"])            # not 2026Z00: answered before
        pq_answers.annotate(self.conn, "nl", got)
        old = [i for i in got if i["key"] == "2026Z0"][0]
        self.assertEqual(old["date"], "2026-06-10")
        self.assertIn("Answered on", old["lines"][-1])
        self.assertNotIn("no answer recorded yet", old["takeaway"])

    def test_reclassify_a_country_without_questions(self):
        cs.reclassify(self.conn, "ch", log=lambda *_: None)    # no ch_questions table

    def test_reclassify_keeps_rows(self):
        self.conn.execute("UPDATE nl_speeches SET text='niets ter zake' WHERE speech_id='vg#0'")
        cs.reclassify(self.conn, "nl", log=lambda *_: None)
        self.assertEqual(self.conn.execute("SELECT areas FROM nl_speeches WHERE speech_id='vg#0'")
                         .fetchone()[0], "[]")
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM nl_speeches").fetchone()[0], 4)


if __name__ == "__main__":
    unittest.main()


class PastPeriodExitTests(unittest.TestCase):
    """14 December 2026: a past year whose last documents are all broken at
    the source is gaps (3), so the history backfill goes on to older years."""

    def rc(self, fn, *extra):
        import contextlib
        import io
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
            return cs.main("hn", {"speeches": fn}, ["--db", os.path.join(d, "s.db"), "--raw-dir", d, *extra])

    def test_exit_codes(self):
        from src import history_backfill as hb

        def broken_files(run):
            run.gap("acta E-19-2019: HTTP 404")

        def no_list(run):
            raise ValueError("the list did not load")
        past = ("--since", "2017-01-01", "--until", "2021-12-31")
        self.assertEqual(self.rc(broken_files, *past), 3)
        self.assertEqual(self.rc(no_list, *past), 1)
        self.assertEqual(self.rc(broken_files), 1)              # the weekly still says nothing was read
        self.assertEqual(hb.outcome(3, "1 gap(s)"), ("partial", False))
        self.assertTrue(hb.outcome(3, "[breaker] x: refused")[1])     # a refusal still stops it


class QuestionsBackfillTests(unittest.TestCase):
    """21 October 2026: once per country with an answer reader, the
    questions step reads back to QUESTIONS_FROM, first, and is marked done
    only when it finished inside its budget."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.db = os.path.join(self.dir.name, "s.db")
        conn = db.init_db(db.connect(self.db))
        # Not a first run: a speech report was read before.
        cs.mark_read(conn, "nl", "vg", "speeches", "2026-10-01", None, 1, 0, 1, "2026-10-01")
        conn.commit()
        conn.close()
        self.calls = []

    def tearDown(self):
        self.dir.cleanup()

    def steps(self, stop=False):
        def speeches(run):
            self.calls.append(("speeches", run.since))

        def questions(run):
            self.calls.append(("questions", run.since))
            run.stopped = stop
        return {"speeches": speeches, "questions": questions}

    def main(self, *extra, stop=False):
        out = []
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()) as buf:
            rc = cs.main("nl", self.steps(stop), ["--db", self.db, "--raw-dir", self.dir.name] +
                         list(extra))
        out.append(buf.getvalue())
        return rc, out[0]

    def test_once_first_and_back_to_questions_from(self):
        _, log = self.main()
        self.assertEqual(self.calls[0], ("questions", cs.questions_from("nl")))
        self.assertEqual(self.calls[1][0], "speeches")
        self.assertGreater(self.calls[1][1], cs.questions_from("nl"))   # speeches keep their window
        self.assertIn("read back to", log)
        self.calls.clear()
        self.main()
        self.assertEqual([c[0] for c in self.calls], ["speeches", "questions"])
        self.assertGreater(self.calls[1][1], cs.questions_from("nl"))

    def test_a_backfill_the_budget_stopped_is_tried_again(self):
        self.main(stop=True)
        self.calls.clear()
        self.main()
        self.assertEqual(self.calls[0], ("questions", cs.questions_from("nl")))

    def test_a_backfill_with_a_gap_is_tried_again(self):
        steps = self.steps()

        def failing(run):
            self.calls.append(("questions", run.since))
            run.gap("requests for information page 1: HTTP Error 400")
        steps["questions"] = failing
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()):
            cs.main("nl", steps, ["--db", self.db, "--raw-dir", self.dir.name])
        self.assertTrue(cs.questions_backfill_due(db.connect(self.db), "nl"))

    def test_the_leaders_read_back_to_the_terms_start(self):
        """23 October 2026: Chris, parity for the leaders."""
        self.assertEqual(cs.questions_from("nl"), "2025-11-12")
        self.assertEqual(cs.questions_from("pl"), "2023-11-13")
        self.assertEqual(cs.questions_from("pt"), cs.QUESTIONS_FROM)
        conn = db.connect(self.db)
        # a country whose March backfill was done reads back to the term once more
        cs.mark_read(conn, "nl", cs.QUESTIONS_BACKFILL_DOC, "questions", "2026-10-21", None, 0, 0, 0,
                     "2026-10-21")
        conn.commit()
        self.assertTrue(cs.questions_backfill_due(conn, "nl"))
        self.main()
        self.assertEqual(self.calls[0], ("questions", "2025-11-12"))
        self.assertFalse(cs.questions_backfill_due(db.connect(self.db), "nl"))

    def test_never_with_an_explicit_since_or_outside_the_list(self):
        self.main("--since", "2026-10-01")
        self.assertEqual([c for c in self.calls if c[0] == "questions"],
                         [("questions", "2026-10-01")])
        self.assertTrue(cs.questions_backfill_due(db.connect(self.db), "nl"))
        self.assertFalse(cs.questions_backfill_due(db.connect(self.db), "ca"))   # token-gated answers
        self.assertFalse(cs.questions_backfill_due(db.connect(self.db), "ch"))   # no questions feed
