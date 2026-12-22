"""Italy (Camera): the amendment, order of the day or motion a vote names
(src/amendtext_it.py).

Fixtures: the Allegato A pages of sittings 9, 16, 72 and 251 of the 19th
legislature, captured live from documenti.camera.it on 16 October 2026 and
trimmed to the items the tests read (tests/fixtures/amendtext/it; each file
names its page). Votes of the store (sha 12dfcd342515):
  camera-vs19_072_012  "Emendamento 1.4 QUARTINI ..." to A.C. 977: civil unions
                       in its text -> area 9, through the gate
  camera-vs19_009_071  ODG 9/5/33: "cittadinanza" in its "impegna il Governo" is
                       "reddito di cittadinanza" (the basic income), a false
                       friend masked since 17 October 2026 -> no match
  camera-vs19_251_099  motion 1-00245 "sul capoverso settimo della parte
                       dispositiva": only commitment 7 is the purpose; the
                       press-freedom words elsewhere are gated
  camera-vs19_016_017  motion 1-00031 "limitatamente alla premessa": a vote on
                       the premises has no purpose -> gated

THE OPERATIVE PART (17 October 2026): sittings 179, 582 and 626, captured live
on 17 October 2026 and trimmed the same way, carry the law 194 motions whose
commitments sat past the old 3,000-character purpose clip:
  camera-vs19_626_001  motion 1-00545 (whole): commitment 13 "la relazione
                       sull'attuazione della legge n. 194 del 1978", 5,000+
                       characters into the operative part -> area 1 now
  camera-vs19_582_009  motion 1-00526, all but commitment 12: commitment 15
                       "legge n. 194 del 1978" -> area 1
  camera-vs19_582_010  the same motion, commitment 12 only (mental health) ->
                       no area 1
  camera-vs19_582_011  "CPV 6 E 16 PREMESSA": premise paragraphs only. Read as
                       the whole motion before (the "E" was not split), so
                       the wider purpose would have placed it -> no purpose
  camera-vs19_179_008  motion 1-00191, all but capoversi 1, 7, 9, 12:
                       commitment 8 (law 194, conscientious objection) -> area 1
  camera-vs19_179_029  motion 1-00197, all but capoversi 4, 7, 8, 15:
                       commitment 10 (law 194, obiezione di coscienza) -> area 1
  camera-vs19_179_033  1-00197 "sulla premessa della parte dispositiva": only
                       the opening "impegna il Governo:" -> no area
  camera-vs19_414_032  resolution 6-00159 (sitting 414): "suicidio" (area 2,
                       tier 1) only in its premises (prison suicides) -> review
                       only

GAPS CLOSED ON 13 NOVEMBER 2026: sittings 499, 503, 527, 625 and 668,
captured live that day and trimmed to the amendments the tests read: an
Allegato A with no eme.* ids (527), a title that drops a trailing zero
("EM 1.100" for 1.1000), an amendment printed under the other act of the
sitting (625), and added articles read whole (499, 503).
"""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

from src import amendtext, amendtext_it as it  # noqa: E402
from amendtext_fake import FixtureClient  # noqa: E402


class ItalyReaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = FixtureClient("it")
        cls.reader = it.ItalyReader(cls.client)
        cls.tax, cls.wl, mask = cls.reader.taxonomy()
        cls.mask = staticmethod(mask)
        cls.rows = cls.client.rows()

    def read(self, key):
        row = self.rows[key]
        lk = self.reader.fetch(row, self.reader.refs(row))
        res, labels = amendtext.match(lk, self.tax, self.wl, self.mask)
        return lk, res, (amendtext.ledger_ok(lk, labels, self.tax, self.wl, self.mask) if labels else False)

    def test_refs(self):
        self.assertEqual(it.refs_of("Emendamento 7-bis.1 ORRICO ANNA LAURA (M5S) - Votazione Emendamento 7-bis.1 "
                                    "DDL n. 2662", "camera-vs19_554_061"), ["seduta 554", "eme 7-bis.1 ac 2662"])
        self.assertEqual(it.refs_of("Ordine del giorno n. 9/1866/11 BONETTI ELENA (APERRE) - Votazione",
                                    "camera-vs19_551_078"), ["seduta 551", "odg 9/1866/11"])
        self.assertEqual(it.refs_of("RIS 6-285, PREMESSA - Votazione Risoluzione 6_00285", "camera-vs19_600_001"),
                         ["seduta 600", "risoluzione 6-00285"])
        self.assertEqual(it.refs_of("Articolo 1 - Votazione Articolo 1 DDL n. 2345", "camera-vs19_600_002"), [])

    def test_refs_the_reader_used_to_skip(self):
        """Titles the store holds that linked to nothing before 13 November 2026."""
        cases = [
            # the short order of the day numbered on its own, the act before it
            (("DDL 2809-A - ODG 9/2 - Votazione Ordine del giorno 9/2", "camera-vs19_637_001"), "odg 9/2809/2"),
            (("DDL 2420 - ODG N 2 - Votazione Ordine del giorno", "camera-vs19_489_001"), "odg 9/2420/2"),
            (("DDL 2128 - ODG N. 1 - Votazione Ordine del giorno", "camera-vs19_381_025"), "odg 9/2128/1"),
            (("DDL 2384-A - ODG 2 - Votazione Ordine del giorno", "camera-vs19_512_012"), "odg 9/2384/2"),
            (("ODG /2225-A E ABB/1 - Votazione Ordine del giorno", "camera-vs19_714_007"), "odg 9/2225/1"),
            (("ODG 9/1928 E ABB-A/R/11 - Votazione Ordine del giorno 9/1928 E ABB-A-R/11", "camera-vs19_621_027"),
             "odg 9/1928/11"),
            (("ODG 9/DOC VIII, N 6/19 - Votazione Ordine del giorno 9/DOC VIII, N 6/19", "camera-vs19_516_009"),
             "odgdoc 8/6/19"),
            # a bill sent back ("R") and a consolidated text ("T.U.")
            (("Ordine del giorno n. 9/1060/R/46 APPENDINO CHIARA (M5S) - Votazione Ordine del giorno 9/1060/R/46 "
              "DDL n. 1060", "camera-vs19_105_013"), "odg 9/1060/46"),
            (("Ordine del giorno n. 9/T.U.384/1 QUARTINI ANDREA (M5S) - Votazione Ordine del giorno 9/T.U.384/1 "
              "PDL n. 0384", "camera-vs19_134_068"), "odg 9/384/1"),
            # added articles numbered with a dash, preliminary amendments, "E AB"
            (("Articolo aggiuntivo 1-ter-01 PAVANELLI EMMA (M5S) - Votazione Emendamento 1-ter-01 DDL n. 2285",
              "camera-vs19_449_049"), "eme 1-ter.01 ac 2285"),
            (("Emendamento premissivo 01.01 PAGANO UBALDO (PD-IDP) - Votazione Emendamento premissivo DDL n. 2285",
              "camera-vs19_449_001"), "eme 01.01 ac 2285"),
            (("DDL 2423-A E AB - EM 1.134 - Votazione", "camera-vs19_564_001"), "eme 1.134 ac 2423"),
            # the long title without its act: the recorded bill gives it
            (("Emendamento 1.1 CASO ANTONIO (M5S)", "camera-vs19_336_002", "19/C.1415"), "eme 1.1 ac 1415"),
        ]
        for args, want in cases:
            self.assertEqual(it.refs_of(*args), ["seduta {0}".format(int(args[1].split("_")[1])), want], args[0])
        # never guessed: an order numbered on its own with no act anywhere, an amendment to a document
        self.assertEqual(it.refs_of("ODG 9/2 - Votazione", "camera-vs19_600_001"), [])
        self.assertEqual(it.refs_of("Emendamento 1.10 QUARTINI ANDREA (M5S) (Doc. XXII, n. 23)",
                                    "camera-vs19_337_080", None, "23"), [])

    def test_the_sittings_bill_beats_the_recorded_one(self):
        # Sitting 714 (23 September 2026): EM 1.7 is recorded under 2628 but put on
        # 2225, whose own amendment and orders of the day surround it.
        rows = [("camera-vs19_714_001", "PDL 2225-A E ABB - EM 1.6 - Votazione"),
                ("camera-vs19_714_002", "EM 1.7 - Votazione"),
                ("camera-vs19_714_007", "ODG /2225-A E ABB/1 - Votazione Ordine del giorno"),
                ("camera-vs19_714_008", "Istituzione del Museo per la memoria del disastro ferroviario di Viareggio"),
                ("camera-vs19_714_009", "DDL 2628-A E ABB - ARTICOLO 1 - Votazione Articolo 1"),
                ("camera-vs19_714_010", "ART AGG 1.01 - Votazione"),
                ("camera-vs19_714_020", "Final vote on a bill"),
                ("camera-vs19_714_021", "EM 3.1 - Votazione")]
        ctx = it.context_acts(reversed(rows))
        self.assertEqual(ctx, {"camera-vs19_714_001": "2225", "camera-vs19_714_002": "2225",
                               "camera-vs19_714_007": "2225", "camera-vs19_714_009": "2628",
                               "camera-vs19_714_010": "2628"})
        self.assertEqual(it.refs_of("EM 1.7 - Votazione", "camera-vs19_714_002", "19/C.2628", ctx["camera-vs19_714_002"]),
                         ["seduta 714", "eme 1.7 ac 2225"])
        # after a final vote the sitting names no bill: the recorded one is used
        self.assertEqual(it.refs_of("EM 3.1 - Votazione", "camera-vs19_714_021", "19/C.3000",
                                    ctx.get("camera-vs19_714_021")), ["seduta 714", "eme 3.1 ac 3000"])

    def test_vote_parts(self):
        self.assertEqual(it.vote_part("Mozione n. 1-00245, sul capoverso settimo della parte dispositiva X"),
                         ("items", [7]))
        self.assertEqual(it.vote_part("RIS 6-254 NO IMP 3, 4 E PREMESSE - Votazione"), ("except", [3, 4]))
        self.assertEqual(it.vote_part("Mozione n. 1-00244, sul capoverso trentesimo delle premesse X"),
                         ("premise", []))
        self.assertEqual(it.vote_part("Mozione n. 1-00517 BOSCHI MARIA ELENA (IVICRE) ed altri"), ("whole", []))

    def test_outcomes_match_the_live_measurement(self):
        for key, want in self.client.expected().items():
            lk, res, gate = self.read(key)
            self.assertEqual(lk.status, want["status"], key)
            self.assertEqual(res.issue_areas if res else None, want["areas"], key)
            self.assertEqual(gate, want["ledger"], key)

    def test_premise_vote_has_no_purpose(self):
        lk, res, gate = self.read("camera-vs19_016_017")
        self.assertEqual(lk.texts[0]["purpose"], "")
        self.assertIn("vote on the premises", lk.texts[0]["label"])

    def test_not_printed_fails_loud(self):
        row = dict(self.rows["camera-vs19_072_012"], title="Emendamento 9.999 X - Votazione Emendamento 9.999 DDL n. 977")
        lk = self.reader.fetch(row, self.reader.refs(row))
        self.assertEqual(lk.status, "unreadable")
        self.assertIn("eme 9.999 ac 977 not printed in the Allegato A", lk.gap)


class StoreTests(unittest.TestCase):
    def test_candidates_carry_the_sittings_bill(self):
        from src import db
        conn = db.init_db(db.connect(":memory:"))
        ins = ("INSERT INTO it_divisions (division_key, chamber, legislature, sitting, number, date, title, bill_key) "
               "VALUES (?,?,19,714,?,?,?,?)")
        for key, title, bill in [
                ("camera-vs19_714_001", "PDL 2225-A E ABB - EM 1.6 - Votazione", "19/C.2225"),
                ("camera-vs19_714_002", "EM 1.7 - Votazione", "19/C.2628"),
                ("camera-vs19_714_008", "Istituzione del Museo per la memoria del disastro ferroviario di Viareggio",
                 "19/C.2225"),
                ("camera-vs19_714_010", "EM 2.1 - Votazione", None)]:
            conn.execute(ins, (key, "camera", int(key[-3:]), "2026-09-23", title, bill))
        reader = it.ItalyReader(None)
        got = {r["key"]: reader.refs(r) for r in reader.candidates(conn)}
        self.assertEqual(got, {"camera-vs19_714_001": ["seduta 714", "eme 1.6 ac 2225"],
                               "camera-vs19_714_002": ["seduta 714", "eme 1.7 ac 2225"],
                               "camera-vs19_714_010": []})


class DroppedZeroTests(unittest.TestCase):
    """"EM 1.100" is the Commission's 1.1000 (sitting 625, probed 13 November 2026)."""

    def reader(self):
        r = it.ItalyReader(None)
        text = "Al comma 1, sostituire le parole: X con le seguenti: Y.\n1. 1000. La Commissione."
        r._pages = {s: {} for s in range(600, 626)}
        r._pages[625] = {"eme 1.1000 ac 2713": text}
        return r

    def test_the_longer_number_on_the_votes_own_sitting(self):
        r = self.reader()
        row = {"key": "camera-vs19_625_003", "title": "EM 1.100 - Votazione", "bill_key": "19/C.2713"}
        lk = r.fetch(row, r.refs(row))
        self.assertEqual(lk.status, "ok", lk.gap)
        self.assertIn("printed as 1.1000", lk.texts[0]["label"])

    def test_only_numbers_ending_in_00(self):
        r = self.reader()
        r._pages[625] = {"eme 1.10 ac 2713": "x"}
        row = {"key": "camera-vs19_625_003", "title": "EM 1.1 - Votazione", "bill_key": "19/C.2713"}
        self.assertEqual(r.fetch(row, r.refs(row)).status, "unreadable")


class EighteenthLegislatureTests(unittest.TestCase):
    """The XVIII (2018-2022) is read too (20 December 2026); the XIX's refs are unchanged."""

    def test_refs_carry_the_legislature(self):
        self.assertEqual(it.refs_of("Ordine del giorno n. 9/2727/282 X (PD) - Votazione Ordine del giorno",
                                    "camera-vs18_439_167"), ["seduta 18/439", "odg 9/2727/282"])
        self.assertEqual(it.refs_of("Ordine del giorno n. 9/1866/11 BONETTI ELENA (APERRE) - Votazione",
                                    "camera-vs19_551_078"), ["seduta 551", "odg 9/1866/11"])
        self.assertEqual(it.refs_of("Ordine del giorno n. 9/1/1 X - Votazione", "camera-vs15_100_001"), [])

    def test_the_xviii_page_is_its_own(self):
        r = it.ItalyReader(None)
        r._pages = {s: {} for s in range(400, 440)}             # the XIX's sittings: never read for the XVIII
        r._pages.update({(18, s): {} for s in range(400, 440)})
        r._pages[(18, 439)] = {"eme 1.1 ac 2727": "Sopprimere l'articolo 1.\n1. 1. Rossi."}
        row = {"key": "camera-vs18_439_001", "title": "Emendamento 1.1 ROSSI (PD) - Votazione Emendamento 1.1 "
               "DDL n. 2727", "bill_key": "18/C.2727"}
        lk = r.fetch(row, r.refs(row))
        self.assertEqual(lk.status, "ok", lk.gap)
        self.assertIn("leg18", lk.texts[0]["url"])


class SeventeenthLegislatureTests(unittest.TestCase):
    """The XVII (2013-2018) is read from its own title forms (22 December 2026)."""

    def test_its_titles_give_the_same_refs(self):
        cases = {
            "Pdl 3558-A - subem. 0.5.201.1": "eme 0.5.201.1 ac 3558",
            "Ddl 1540-A \u2013 em. 2.100": "eme 2.100 ac 1540",
            "T.U. pdl 3466-A - em. 1.20": "eme 1.20 ac 3466",
            "TU PdL 1142 e a.-A - em. pr. 01.06": "eme 01.06 ac 1142",
            "Pdl 2350 abb.-A - articolo prem. 01.0266": "eme 01.0266 ac 2350",
            "Ddl 2232-A - articolo agg. 6.0501": "eme 6.0501 ac 2232",
            "Pdl 3558-A - art. agg. 7.050": "eme 7.050 ac 3558",
            "odg 9/624-A/4": "odg 9/624/4",
        }
        for title, ref in cases.items():
            self.assertEqual(it.refs_of(title, "camera-vs17_836_001"), ["seduta 17/836", ref], title)

    def test_a_bill_vote_is_not_an_item(self):
        self.assertEqual(it.refs_of("Ddl 2232-A - voto finale", "camera-vs17_836_001"), [])
        self.assertEqual(it.refs_of("Pdl 3297 e abb. - articolo 1", "camera-vs17_836_001"), [])

    def test_the_xvii_page_is_read(self):
        r = it.ItalyReader(None)
        r._pages = {(17, s): {} for s in range(812, 837)}
        r._pages[(17, 836)] = {"eme 0.5.201.1 ac 3558": "Sopprimere il comma 1.\n0. 5. 201. 1. Rossi."}
        row = {"key": "camera-vs17_836_001", "title": "Pdl 3558-A - subem. 0.5.201.1", "bill_key": None}
        lk = r.fetch(row, r.refs(row))
        self.assertEqual(lk.status, "ok", lk.gap)
        self.assertIn("leg17", lk.texts[0]["url"])


XVI_PAGE = """<div id="AC235000" class="sezione">
<p class="tipologia">PROPOSTE EMENDATIVE RIFERITE  ALL'ARTICOLO 3 DELLA PROPOSTA DI LEGGE</p>
<p>ART. 3.<br /><em>(Contenuti).</em></p>
<p><em>Sostituire il comma 5, con il seguente:</em><br />5. Nella dichiarazione.<br /><strong>3. 2040.</strong> Mura, Palagiano.</p>
<p><em>Al comma 5, aggiungere:</em> in fase terminale.<br /><strong>*3. 2022.</strong> Castellani.<br /><strong><em>(Approvato)</em></strong></p>
<p><em>Al comma 6, sopprimere.</em><br /><strong>3. 7.</strong> Rossi.</p>
<p><em>Al comma 7, sopprimere.</em><br /><strong>3. 7.</strong> Bianchi.</p>
<p class="tipologia">ORDINI DEL GIORNO</p>
<p id="si9-2350-4" class="documento" title="9-2350-4">La Camera,<br />premesso che:</p>
<p>impegna il Governo<br />9/2350/<strong>4</strong>. Verdi.</p>
</div>
<div id="ac.3466-A" class="sezione">
<p id="ac.3466-A.eme_art_2" class="tipologia" title="x">PROPOSTE EMENDATIVE RIFERITE ALL'ARTICOLO 2 DEL TESTO UNIFICATO</p>
<p>  <em>Al comma 1, sostituire</em> le parole.
<br /><strong>2. 26.</strong> Mura, Di Giuseppe.
</p>
</div>"""


class SixteenthLegislatureTests(unittest.TestCase):
    """The XVI (2008-2013) Allegato A carries no ids (22 December 2026)."""

    def test_the_page_is_read_without_ids(self):
        page = it.parse_allegato_xvi(XVI_PAGE)
        self.assertIn("3. 2040. Mura", page["eme 3.2040 ac 2350"])
        self.assertNotIn("Approvato", page["eme 3.2022 ac 2350"])
        self.assertIn("Al comma 1, sostituire", page["eme 2.26 ac 3466"])
        self.assertIn("impegna il Governo", page["si.9_ac.2350_4"])
        self.assertNotIn("eme 3.7 ac 2350", page)          # one number, two texts: never guessed

    def test_its_titles_and_its_sitting(self):
        self.assertEqual(it.refs_of("Pdl 2350 e abb.-A - em. 3.2040", "camera-vs16_499_001"),
                         ["seduta 16/499", "eme 3.2040 ac 2350"])
        r = it.ItalyReader(None)
        r._pages = {(16, s): {} for s in range(475, 499)}
        r._pages[(16, 499)] = it.parse_allegato_xvi(XVI_PAGE)
        row = {"key": "camera-vs16_499_001", "title": "Pdl 2350 e abb.-A - em. 3.2040", "bill_key": None}
        lk = r.fetch(row, r.refs(row))
        self.assertEqual(lk.status, "ok", lk.gap)
        self.assertIn("leg16", lk.texts[0]["url"])


class OperativePartTests(unittest.TestCase):
    """The purpose is the operative part, whole (17 October 2026)."""

    PREMISES_ONLY = ("La Camera,\npremesso che:\nla legge n. 194 del 1978 tutela la maternità;\n"
                     "fu accolto un ordine del giorno che impegna il Governo a garantire "
                     "l'interruzione volontaria di gravidanza;\n"
                     "impegna il Governo:\n1) a potenziare i servizi di prevenzione oncologica;\n"
                     "2) a ridurre le liste d'attesa.\n(1-00999) «Rossi, Bianchi».")

    @classmethod
    def setUpClass(cls):
        cls.client = FixtureClient("it")
        cls.reader = it.ItalyReader(cls.client)
        cls.tax, cls.wl, mask = cls.reader.taxonomy()
        cls.mask = staticmethod(mask)
        cls.rows = cls.client.rows()

    def gate(self, key, title=None):
        row = dict(self.rows[key], **({"title": title} if title else {}))
        lk = self.reader.fetch(row, self.reader.refs(row))
        self.assertEqual(lk.status, "ok", lk.gap)
        res, labels = amendtext.match(lk, self.tax, self.wl, self.mask)
        g = amendtext.gated(lk, labels, self.tax, self.wl, self.mask, res) if labels else None
        return lk, res, g

    def test_law_194_motion_gains_area_1_from_its_operative_part(self):
        lk, res, g = self.gate("camera-vs19_626_001")
        self.assertIn(1, g.issue_areas)
        self.assertIn("legge n. 194", g.matched_terms)
        purpose = lk.texts[0]["purpose"]
        self.assertTrue(purpose.startswith("impegna il Governo:"))
        self.assertGreater(len(purpose), amendtext.OPERATIVE_CHARS)     # the old clip would have lost it
        self.assertNotIn("(1-00545)", purpose)                          # the signature is not the purpose
        self.assertNotIn("premesso che", purpose)

    def test_conscientious_objection_commitment_of_a_part_vote(self):
        for key in ("camera-vs19_179_008", "camera-vs19_179_029", "camera-vs19_582_009"):
            lk, res, g = self.gate(key)
            self.assertIsNotNone(g, key)
            self.assertIn(1, g.issue_areas, key)
        lk, _, _ = self.gate("camera-vs19_179_029")
        self.assertIn("obiezione di coscienza", lk.texts[0]["purpose"])

    def test_votes_on_other_commitments_or_the_premises_stay_out(self):
        for key in ("camera-vs19_582_010", "camera-vs19_582_011", "camera-vs19_179_033"):
            lk, res, g = self.gate(key)
            self.assertTrue(g is None or 1 not in g.issue_areas, key)
        lk, _, _ = self.gate("camera-vs19_582_011")
        self.assertEqual(lk.texts[0]["purpose"], "")
        lk, _, _ = self.gate("camera-vs19_179_033")
        self.assertEqual(lk.texts[0]["purpose"], "impegna il Governo:")

    def test_tier_1_term_only_in_the_premises_is_review_only(self):
        lk = amendtext.Lookup("ok", texts=[amendtext.entry(
            "mozione 1-00999", "mozione", "si.1-00999", "", it.operative(self.PREMISES_ONLY), self.PREMISES_ONLY,
            purpose_chars=it.PURPOSE_CHARS)])
        res, labels = amendtext.match(lk, self.tax, self.wl, self.mask)
        self.assertIn(1, res.issue_areas)                                # matched in the body ...
        self.assertIsNone(amendtext.gated(lk, labels, self.tax, self.wl, self.mask, res))   # ... review only

    def test_live_motion_with_tier_1_only_in_its_premises(self):
        # resolution 6-00159: "suicidio" (area 2, tier 1) in premise 35, on
        # suicides in the prison police; nothing of area 2 in what it commits to
        lk, res, g = self.gate("camera-vs19_414_032")
        self.assertIn(2, res.issue_areas)
        self.assertTrue(g is None or 2 not in g.issue_areas)
        self.assertNotIn("suicidio", lk.texts[0]["purpose"])      # its commitment 16 says "suicidi", no term

    def test_operative_openings(self):
        self.assertEqual(it.operative(self.PREMISES_ONLY).split("\n")[0], "impegna il Governo:")
        cases = [
            ("La Camera,\npremesso che:\nx;\nimpegna il Governo a:\n1) fare X.\n9/12/3. Rossi.",
             "impegna il Governo a:\n1) fare X."),
            ("La Camera,\npremesso che:\nx,\nimpegna il Governo\na valutare l'opportunità di fare X.\n9/12/3. Rossi.",
             "impegna il Governo\na valutare l'opportunità di fare X."),
            ("La Camera,\npremesso che:\nx,\nimpegnano il Governo e il Ministro della salute:\nfare X.",
             "impegnano il Governo e il Ministro della salute:\nfare X."),
            ("La Camera,\nimpegna, altresì, il Governo\na fare X.", "impegna, altresì, il Governo\na fare X."),
            ("La Camera\nautorizza\nla missione A;\nnon autorizza:\nla missione B.\n(6-00281) «Braga».",
             "autorizza\nla missione A;\nnon autorizza:\nla missione B."),
            ("La Camera,\nudita la relazione,\ndelibera\ndi approvare X.", "delibera\ndi approvare X."),
            ("La Camera, premesso che x, impegna il Governo a fare X.", "impegna il Governo a fare X."),
            ("La Camera,\npremesso che:\nx;", ""),
        ]
        for text, want in cases:
            self.assertEqual(it.operative(text), want, text)

    def test_amendment_operative_text(self):
        text = ("Dopo il comma 2, aggiungere il seguente:\n2-bis. Il Fondo è incrementato di 5 milioni. "
                "Agli oneri derivanti dal presente comma si provvede mediante corrispondente riduzione del "
                "Fondo per le politiche della famiglia.\n*1.23. Ferrari.\n*1.24. Colucci, Penza.")
        self.assertEqual(it.amendment_operative(text),
                         "Dopo il comma 2, aggiungere il seguente:\n2-bis. Il Fondo è incrementato di 5 milioni.")
        self.assertEqual(it.amendment_operative("Sopprimere l'articolo 5.\n5.1. Rossi."), "Sopprimere l'articolo 5.")
        self.assertEqual(it.amendment_operative(
            "Al comma 1, sostituire le parole: X con le seguenti: Y.\n1. 4. Quartini."),
            "Al comma 1, sostituire le parole: X con le seguenti: Y.")

    def test_vote_parts_of_the_camera_shorthand(self):
        cases = {
            "MOZ 1-526 RIF CPV 6 E 16 PREMESSA - Votazione": ("premise", []),
            "MOZ 1-525 RIF CPV 4,7-10,17,18 PREM - Votazione": ("premise", []),
            "MOZ 1-593 PREM NO CPV 4, 5, 16 E 18 - Votazione": ("premise", []),
            "MOZ 1-526 RIF NO CPV 12 DIS, 6,16 P - Votazione": ("except", [12]),
            "RIS 6-217 NO CPV 2-4, 7 E 8-16 DISP - Votazione": ("except", [2, 3, 4, 7] + list(range(8, 17))),
            "RIS 6-258 NO PREM NO CPV2,3,7,10DIS - Votazione": ("except", [2, 3, 7, 10]),
            "RIS 6-282, IMP AGG SCHEDA 3 - Votazione": ("part", []),
            "RIS 6-262 PARTE NON PRECLUSA - Votazione": ("part", []),
            "Mozione n. 1-00197, sulla premessa della parte dispositiva, ZANELLA LUANA (AVS)": ("alinea", []),
            "Risoluzione n. 6-00008, limitamente al ventunesimo capoverso della parte dispositiva": ("items", [21]),
            "Risoluzione n. 6-00158, limitatamente ai capoversi trentaquattresimo e trentacinquesimo della "
            "parte dispositiva": ("items", [34, 35]),
            "Risoluzione n. 6-00158, limitatamente alla premessa e alla restante parte della parte dispositiva":
                ("part", []),
            "Risoluzione n. 6-00071, limitatamente agli impegni nn. 14, 20 e 27, della parte dispositiva":
                ("items", [14, 20, 27]),
            "Risoluzione n. 6-00070, ad eccezione dell'impegno n. 20, BRUNO RAFFAELE": ("except", [20]),
            "Mozione n. 1-00244, sul primo capoverso delle premesse X": ("premise", []),
            # premise paragraphs by number (13 November 2026: the last 8 Italian gaps)
            "Risoluzione n. 6-00012, limitatemente alla premessa, ad eccezione del capoverso tredicesimo, "
            "SERRACCHIANI DEBORA (PD-IDP) ed altri - Votazione Risoluzione 6_00012": ("premise", []),
            "Mozione n. 1-00122, congiuntemente, sui capoversi diciottesimo, ventiaquattresimo, ventisettesimo e "
            "trentatreesimo della premessa, DI SANZO CHRISTIAN DIEGO (PD-IDP) ed altri": ("premise", []),
            "Mozione n. 1-00144, sulla premessa, ad eccezione dei capoversi 20) e 21) e sul capoverso 2) della "
            "parte dispositiva, DE MARIA ANDREA (PD-IDP) ed altri": ("items", [2]),
            "Mozione n. 1-00144, sui capoversi 20) e 21) della premessa e sul capoverso 1) della parte "
            "dispositiva, DE MARIA ANDREA (PD-IDP) ed altri": ("items", [1]),
            "Mozione n. 1-00226 (Nuova formulazione), sulla premessa, ad eccezione dei capoversi diciassettesimo, "
            "ventesimo e ventitreesimo, RICCIARDI MARIANNA (M5S) ed altri": ("premise", []),
            "Mozione n. 1-00226 (Nuova formulazione), sulla premessa, sui capoversi diciassettesimo, ventesimo e "
            "ventitreesimo, RICCIARDI MARIANNA (M5S) ed altri": ("premise", []),
            "Risoluzione n. 6-00091 BRAGA CHIARA (PD-IDP) ed altri, sulle premesse, ad eccezione del capoverso "
            "diciottesimo relativo all'Agenzia delle Nazioni Unite (Doc. XVI, n. 2)": ("premise", []),
            "MOZ 1-344 PREMESSA RIF, NO CPV 13 - Votazione": ("premise", []),
        }
        for title, want in cases.items():
            self.assertEqual(it.vote_part(title), want, title)

    def fetch_title(self, key, title, context_act=None):
        row = {"key": key, "date": "", "title": title, "areas": "[]", "context_act": context_act}
        return self.reader.fetch(row, self.reader.refs(row))

    def test_amendments_printed_without_an_id(self):
        """Sitting 527 prints no eme.* id: the art. 86 c.4-bis amendments are cut
        at their bold numbers in their article's PROPOSTE EMENDATIVE section."""
        for key, title, ident, words in (
                ("camera-vs19_527_009", "Emendamento 3.201 da votare ai sensi dell'articolo 86, comma 4-bis, "
                 "del Regolamento - Votazione Emendamento 3.201 DDL n. 1451", "eme 3.201 ac 1451",
                 "Sopprimere il comma 2."),
                ("camera-vs19_527_008", "Emendamento 3.200 da votare ai sensi dell'articolo 86, comma 4-bis, "
                 "del Regolamento - Votazione Emendamento 3.200 DDL n. 1451", "eme 3.200 ac 1451",
                 "Sostituire il comma 1 con il seguente:"),
                ("camera-vs19_527_025", "Emendamento 4.201, da votare ai sensi dell'articolo 86, comma 4-bis, "
                 "del Regolamento - Votazione Emendamento 4.201 DDL n. 1502", "eme 4.201 ac 1502",
                 "Sopprimere il comma 4.")):
            lk = self.fetch_title(key, title)
            self.assertEqual(lk.status, "ok", key)
            self.assertEqual(lk.texts[0]["label"], ident)
            self.assertTrue(lk.texts[0]["text"].startswith(words), lk.texts[0]["text"][:80])
            self.assertNotIn("Approvato", lk.texts[0]["text"])
        page = self.client.get_bytes(it.ALLEGATO.format(leg=19, sed=527)).decode()
        self.assertNotIn("Agli oneri", it.parse_allegato(page)["eme 3.201 ac 1451"])   # 3.200's text stays 3.200's

    def test_title_drops_a_trailing_zero(self):
        for key, title, act, printed in (("camera-vs19_625_003", "EM 1.100 - Votazione", "2713", "1.1000"),
                                         ("camera-vs19_668_091", "EM 5.100 - Votazione", "2669", "5.1000")):
            lk = self.fetch_title(key, title, act)
            self.assertEqual(lk.status, "ok", key)
            self.assertIn("(printed as {0}: the vote's title drops its last zero)".format(printed), lk.texts[0]["label"])
            self.assertIn("eme {0} ac {1}".format(printed, act), lk.refs)

    def test_amendment_printed_under_the_other_act(self):
        """Sitting 625: EM 2.1 to 2.5 and ART AGG 2.01 are recorded under A.C.
        2067 and printed under A.C. 2304, the only act on the page with them."""
        for key, title in (("camera-vs19_625_016", "EM 2.1 - Votazione"),
                           ("camera-vs19_625_022", "ART AGG 2.01 - Votazione")):
            lk = self.fetch_title(key, title, "2067")
            self.assertEqual(lk.status, "ok", key)
            self.assertIn("(printed under A.C. 2304)", lk.texts[0]["label"])
        # 1.1 is printed under two other acts (2713 and 2304): never guessed
        lk = self.fetch_title("camera-vs19_625_099", "EM 1.1 - Votazione", "2067")
        self.assertEqual(lk.status, "unreadable")
        self.assertIn("eme 1.1 ac 2067 not printed", lk.gap)
        # never another sitting's page, nor another act when the exact one is there
        self.assertIsNone(it.near_miss("eme 2.1 ac 2304", {"eme 2.1 ac 2304": "x", "eme 2.1 ac 2067": "y"}))

    def test_added_article_title_drops_the_leading_zero(self):
        lk = self.fetch_title("camera-vs19_503_110", "Articolo aggiuntivo 13-bis.1 SIMIANI MARCO (PD-IDP) - "
                                                     "Votazione Emendamento 13-bis.1 DDL n. 2482")
        self.assertEqual(lk.status, "ok")
        self.assertIn("(printed as 13-bis.01: the added article's title drops its leading zero)", lk.texts[0]["label"])
        self.assertIn("Simiani", lk.texts[0]["text"])
        # an ordinary amendment's number is never read as an added article's
        self.assertIsNone(it.near_miss("eme 13-bis.1 ac 2482", {"eme 13-bis.01 ac 2482": "x"}))
        self.assertEqual(it.near_miss("eme 13-bis.1 ac 2482", {"eme 13-bis.01 ac 2482": "x"}, added=True)[0],
                         "eme 13-bis.01 ac 2482")

    def test_added_article_is_read_whole(self):
        """An added article is printed under a centred heading of its own inside
        the amendment; its text runs to the bold number, not to the heading."""
        lk = self.fetch_title("camera-vs19_503_110", "Articolo aggiuntivo 13-bis.01 SIMIANI MARCO (PD-IDP) - "
                                                     "Votazione Emendamento 13-bis.01 DDL n. 2482")
        self.assertEqual(lk.status, "ok")
        text = lk.texts[0]["text"]
        self.assertIn("Art. 13-bis.1.", text)
        self.assertIn("rischio bradisismico", text)
        self.assertIn("13-bis.01. Simiani", text)
        page = self.client.get_bytes(it.ALLEGATO.format(leg=19, sed=499)).decode()
        body = it.parse_allegato(page)["eme 17.09 ac 2126"]            # "**17.06." ... "**17.09.": identicals
        self.assertIn("Art. 17-bis.", body)
        self.assertIn("**17.09. Faraone", body)
        page = self.client.get_bytes(it.ALLEGATO.format(leg=19, sed=503)).decode()
        body = it.parse_allegato(page)["eme 3.2 ac 2482"]              # the next article's heading stays out
        self.assertTrue(body.rstrip().endswith("*3.3. Simiani, Curti."), body[-80:])

    def test_false_friends(self):
        self.assertNotIn("cittadinanza", it.mask("favorire il pieno sviluppo della persona, la cittadinanza, "
                                                 "attraverso l'inclusione sociale"))
        self.assertIn("cittadinanza", it.mask("le domande di cittadinanza degli stranieri residenti"))
        self.assertNotIn("silenzio-assenso", it.mask("si applica il meccanismo del silenzio-assenso per gli organi"))
        self.assertIn("silenzio-assenso", it.mask("il silenzio-assenso alla donazione di organi"))


if __name__ == "__main__":
    unittest.main()
