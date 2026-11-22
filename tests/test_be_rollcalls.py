"""Belgium's federal Chamber: members, dossiers, sittings, recorded votes
(tools/be_rollcalls.py). No network: real pages saved on 9 October 2026 under
tests/fixtures/be/, plus small synthetic records for the variants they lack."""

import datetime as dt
import gzip
import importlib.util
import json
import os
import re
import sqlite3
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import be_store, db  # noqa: E402
from src.http import FetchError, HostClosed  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "be")
TODAY = "2026-10-09"


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tools", name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ber = _load("be_rollcalls")


def fixture(name):
    with gzip.open(os.path.join(FIX, name)) as fh:
        return fh.read()


def text(name):
    return ber.decode(fixture(name))


# A record in the 2024 layout (sittings 1-15): the annex heads each list
# French first and prints the counts French first; vote 2 is counted, not
# named; vote 3 was annulled and taken again as vote 4.
SYNTHETIC_2024 = """<html><body>
<p>Séance plénière du Jeudi 14 novembre 2024 Après-midi</p>
<h2>05 Wetsontwerp houdende diverse bepalingen inzake gezondheid (216/1-4)</h2>
<h2>05 Projet de loi portant des dispositions diverses en matière de santé (216/1-4)</h2>
<p>Stemming over amendement nr. 3 van Sofie Merckx op artikel 2. (216/4)</p>
<p>Vote sur l'amendement n° 3 de Sofie Merckx à l'article 2. (216/4)</p>
<p>(Stemming/vote 1)</p><p>Ja 2 Oui Nee 1 Non Onthoudingen 0 Abstentions Totaal 3 Total</p>
<p>Bijgevolg is het amendement verworpen.</p><p>En conséquence, l'amendement est rejeté.</p>
<h2>06 Geheel van het wetsontwerp houdende diverse bepalingen inzake gezondheid (216/4)</h2>
<h2>06 Ensemble du projet de loi portant des dispositions diverses en matière de santé (216/4)</h2>
<p>(Stemming/vote 2)</p><p>Ja 3 Oui Nee 0 Non Onthoudingen 0 Abstentions Totaal 3 Total</p>
<p>En conséquence, la Chambre adopte le projet de loi.</p>
<h2>07 Moties ingediend tot besluit van de interpellatie van de heer Kurt Moons</h2>
<h2>07 Motions déposées en conclusion de l'interpellation de M. Kurt Moons</h2>
<p>(Stemming/ vote 3 )</p><p>Ja 1 Oui Nee 1 Non Onthoudingen 1 Abstentions Totaal 3 Total</p>
<p>( Stemming nr. 3 is geannuleerd .) (Le vote n° 3 est annulé.)</p>
<p>(Stemming/vote 4)</p><p>Ja 2 Oui Nee 1 Non Onthoudingen 0 Abstentions Totaal 3 Total</p>
<p>De eenvoudige motie is aangenomen.</p><p>La motion pure et simple est adoptée.</p>
<p>DETAIL VAN DE NAAMSTEMMINGEN DETAIL DES VOTES NOMINATIFS</p>
<p>Vote nominatif - Naamstemming: 1</p><p>Oui 2 Ja</p><p>Aerts Staf, Van der Donckt
Wim</p><p>Non 1 Nee</p><p>Merckx Sofie</p><p>Abstentions 0 Onthoudingen</p>
<p>Comptage électronique &#8211; Elektronische telling: 2</p><p>Oui 3 Ja</p><p>Non 0 Nee</p>
<p>Abstentions 0 Onthoudingen</p>
<p>Vote nominatif - Naamstemming: 3</p><p>Oui 1 Ja</p><p>Aerts Staf</p><p>Non 1 Nee</p>
<p>Merckx Sofie</p><p>Abstentions 1 Onthoudingen</p><p>Van der Donckt Wim</p>
<p>Vote nominatif - Naamstemming: 4</p><p>Oui 2 Ja</p><p>Aerts Staf , Van der Donckt Wim</p>
<p>Non 1 Nee</p><p>Mertens Unknownmember</p><p>Abstentions 0 Onthoudingen</p>
</body></html>""".encode("cp1252")


class SittingTests(unittest.TestCase):
    def test_the_euthanasia_leave_votes_of_8_october_2026(self):
        p = ber.parse_sitting(fixture("criv_56_143.html.gz"), 56, 143)
        self.assertEqual(p["date"], "2026-10-08")
        self.assertEqual(p["problems"], [])
        self.assertEqual([d["division_key"] for d in p["divisions"]],
                         ["56/143/{0}".format(n) for n in range(1, 6)])
        amend, whole = p["divisions"][3], p["divisions"][4]
        # Keyed on the document number in the heading, never the title.
        self.assertEqual((amend["dossier_key"], whole["dossier_key"]), ("56/1338", "56/1338"))
        self.assertEqual((amend["yes"], amend["no"], amend["abstain"]), (55, 75, 5))
        self.assertEqual(amend["outcome"], "rejected")
        self.assertIn("amendement nr. 20 van Caroline Désir", amend["subjects"][0][0])
        self.assertEqual(amend["doc_refs"], ["1338/1-9", "1338/9"])
        self.assertEqual((whole["yes"], whole["no"], whole["abstain"]), (134, 0, 1))
        self.assertEqual(whole["outcome"], "adopted")
        self.assertTrue(whole["heading_nl"].startswith("Geheel van het wetsvoorstel"))
        self.assertTrue(whole["heading_fr"].startswith("Ensemble de la proposition de loi"))
        self.assertEqual(len(amend["positions"]), 135)
        pos = dict(amend["positions"])
        self.assertEqual(pos["Désir Caroline"], "yes")
        self.assertEqual(pos["Van der Donckt Wim"], "no")       # a name the HTML splits across lines
        self.assertEqual([n for n, v in whole["positions"] if v == "abstain"],
                         ["Dermagne Pierre-Yves"])

    def test_a_motion_has_no_dossier_and_its_result_is_read(self):
        motion = ber.parse_sitting(fixture("criv_56_143.html.gz"), 56, 143)["divisions"][0]
        self.assertIsNone(motion["dossier_key"])
        self.assertEqual(motion["result_fr"], "La motion pure et simple est adoptée.")
        self.assertEqual(motion["outcome"], "adopted")

    def test_one_result_applied_to_several_questions_is_one_division(self):
        p = ber.parse_sitting(fixture("criv_56_140.html.gz"), 56, 140)
        self.assertEqual(len(p["divisions"]), 7)
        two = p["divisions"][1]
        self.assertEqual(len(two["subjects"]), 5)
        self.assertEqual(two["dossier_key"], "56/1593")
        self.assertEqual((two["yes"], two["no"], two["abstain"]), (64, 78, 2))

    def test_a_name_list_the_record_withholds_is_a_problem_not_a_mismatch(self):
        p = ber.parse_sitting(fixture("criv_56_140.html.gz"), 56, 140)
        four = p["divisions"][3]
        self.assertEqual(four["positions"], [])
        self.assertEqual((four["yes"], four["no"], four["abstain"]), (49, 78, 17))
        self.assertEqual(len(p["problems"]), 1)
        self.assertIn("vote 4", p["problems"][0])
        self.assertIn("technical", p["problems"][0])

    def test_the_2024_layout_counted_votes_and_annulled_votes(self):
        p = ber.parse_sitting(SYNTHETIC_2024, 56, 12)
        self.assertEqual(p["date"], "2024-11-14")
        self.assertEqual(p["problems"], [])
        one, two, three, four = p["divisions"]
        self.assertEqual(one["positions"], [("Aerts Staf", "yes"), ("Van der Donckt Wim", "yes"),
                                            ("Merckx Sofie", "no")])
        self.assertEqual(one["dossier_key"], "56/216")
        self.assertEqual(one["outcome"], "rejected")
        self.assertEqual((two["kind"], two["positions"], two["yes"]), ("count", [], 3))
        self.assertEqual(three["outcome"], "annulled")
        self.assertEqual(four["outcome"], "adopted")
        self.assertIn(("Aerts Staf", "yes"), four["positions"])  # "Aerts Staf ," trimmed

    # 13 November 2026: the provisional record's table of contents names the
    # annex before any business; a French-speaking chair prints the marker
    # the other way round; a number in brackets of its own; a cancelled count.
    TOC_RECORD = """<html><body>
<p>Voorlopig Verslag Compte Rendu Provisoire Donderdag Jeudi 22-10-2026 22-10-2026</p>
<p>Inhoud Sommaire DETAIL VAN DE NAAMSTEMMINGEN 107 DÉTAIL DES VOTES NOMINATIFS 107</p>
<h2>05 Wetsontwerp betreffende de energienorm (1715/4)</h2>
<h2>05 Projet de loi concernant la norme énergétique (1715/4)</h2>
<p>Résultat du vote / Uitslag van de stemming. (Vote/stemming 1)</p>
<p>Oui 2 Ja Non 1 Nee Abstentions 0 Onthoudingen Total 3 Totaal</p>
<p>En conséquence, la Chambre adopte le projet de loi.</p>
<p>(Stemming/vote (2) Ja 1 Oui Nee 2 Non Onthoudingen 0 Abstentions Totaal 3 Total</p>
<p>En conséquence, l'amendement est rejeté.</p>
<p>Le comptage est annulé (n° 3) De telling wordt geannuleerd (nr. 3)</p>
<p>DETAIL VAN DE NAAMSTEMMINGEN DÉTAIL DES VOTES NOMINATIFS</p>
<p>Naamstemming - Vote nominatif: 1</p><p>Ja 2 Oui</p><p>Aerts Staf, Merckx Sofie</p>
<p>Nee 1 Non</p><p>Van der Donckt Wim</p><p>Onthoudingen 0 Abstentions</p>
<p>Naamstemming - Vote nominatif: 2</p><p>Ja 1 Oui</p><p>Aerts Staf</p>
<p>Nee 2 Non</p><p>Merckx Sofie, Van der Donckt Wim</p><p>Onthoudingen 0 Abstentions</p>
<p>Comptage électronique - Elektronische telling: 3</p><p>Oui 2 Ja</p><p>Non 0 Nee</p>
<p>Abstentions 0 Onthoudingen</p>
</body></html>""".encode("cp1252")

    def test_a_contents_line_naming_the_annex_does_not_end_the_body(self):
        p = ber.parse_sitting(self.TOC_RECORD, 56, 146)
        self.assertEqual(p["date"], "2026-10-22")
        self.assertEqual([x for x in p["problems"] if "not the body" in x], [])
        one, two, three = p["divisions"]
        self.assertEqual((one["yes"], one["no"], one["outcome"], one["dossier_key"]),
                         (2, 1, "adopted", "56/1715"))
        self.assertEqual(len(one["positions"]), 3)
        self.assertEqual((two["yes"], two["no"], two["outcome"]), (1, 2, "rejected"))
        self.assertEqual(three["outcome"], "annulled")

    def test_a_record_with_no_annex_keeps_its_whole_body(self):
        body, annex = ber.split_annex("Sommaire DETAIL VAN DE NAAMSTEMMINGEN 7 (Stemming/vote 1) Ja")
        self.assertIsNone(annex)
        self.assertIn("(Stemming/vote 1)", body)

    def test_the_sittings_date_in_every_layout(self):
        self.assertEqual(ber.record_date("Séance plénière du Jeudi 21 mars 2024 Après-midi"),
                         "2024-03-21")
        self.assertEqual(ber.record_date("van donderdag 13 december 2007 Avond ______ du jeudi "
                                         "13 d É cembre 2007 Soir"), "2007-12-13")
        self.assertEqual(ber.record_date("Donderdag Jeudi 22-10-2026 22-10-2026"), "2026-10-22")
        self.assertIsNone(ber.record_date("Site under maintenance!"))

    def test_a_count_that_disagrees_with_the_names_is_named(self):
        broken = SYNTHETIC_2024.replace(b"<p>Oui 2 Ja</p><p>Aerts Staf, Van der Donckt\nWim</p>",
                                        b"<p>Oui 2 Ja</p><p>Aerts Staf</p>")
        p = ber.parse_sitting(broken, 56, 12)
        self.assertEqual(p["problems"], ["sitting 56/12: vote 1: yes printed 2, 1 names"])

    def test_the_listing_names_every_html_record(self):
        self.assertEqual(ber.parse_sitting_list(text("cri_list.html.gz"), 56), list(range(1, 144)))


# 13 November 2026: what the annexes of the 52nd to 55th print among the
# names, abridged from the archived records 52/36, 52/78, 54/222, 55/31 and
# 55/35 (every one of these was stored as a voter before).
NOTES_RECORD = """<html><body>
<p>Séance plénière du Jeudi 22 janvier 2009 Après-midi</p>
<h2>05 Wetsontwerp houdende diverse bepalingen (1234/4)</h2>
<h2>05 Projet de loi portant des dispositions diverses (1234/4)</h2>
<p>(Stemming/vote 1)</p><p>Ja 1 Oui Nee 2 Non Onthoudingen 0 Abstentions Totaal 3 Total</p>
<p>En conséquence, l'amendement est rejeté.</p>
<p>(Stemming/vote 2)</p><p>Ja 1 Oui Nee 1 Non Onthoudingen 0 Abstentions Totaal 2 Total</p>
<p>En conséquence, l'amendement est rejeté.</p>
<p>DETAIL VAN DE NAAMSTEMMINGEN DETAIL DES VOTES NOMINATIFS</p>
<p>Naamstemming - Vote nominatif: 001 Ja 001 Oui Almaci Nee 002 Non Vervotte, Wiaux
(Ingevolge een technisch mankement werd de stemming van mevrouw Inge Vervotte, afwezig,
opgenomen.) (A la suite d&#8217;une erreur technique, le vote de Mme Inge Vervotte, absente,
a été enregistré.) Onthoudingen 000 Abstentions</p>
<p>Telling - Comptage: 002 Ja 001 Oui Annemans Nee 001 Non Arens Onthoudingen 000 Abstentions</p>
</body></html>""".encode("cp1252")


class AnnexNoteTests(unittest.TestCase):
    def test_a_bracketed_note_is_not_a_voter(self):
        p = ber.parse_sitting(NOTES_RECORD, 52, 78)
        self.assertEqual(p["problems"], [])
        one = p["divisions"][0]
        self.assertEqual(one["positions"], [("Almaci", "yes"), ("Vervotte", "no"), ("Wiaux", "no")])

    def test_the_52nds_named_count_is_its_own_vote(self):
        one, two = ber.parse_sitting(NOTES_RECORD, 52, 78)["divisions"]
        self.assertNotIn(("Annemans", "yes"), one["positions"])
        self.assertEqual((two["kind"], two["positions"]),
                         ("nominal", [("Annemans", "yes"), ("Arens", "no")]))

    def test_footnotes_a_stray_full_stop_and_a_comma_inside_a_name(self):
        self.assertEqual(ber._names(" Wouters Veerle, Carcaci Aldo [1] E.H.R.M., arrest-Le Compte, "
                                    "23 juin 1981, n°43. [2] Cass., 14 avril 1983, Pas., 1983, I"),
                         ["Wouters Veerle", "Carcaci Aldo"])
        self.assertEqual(ber._names("Liekens Goedele, Van Bossuyt Anneleen,. "),
                         ["Liekens Goedele", "Van Bossuyt Anneleen"])
        self.assertEqual(ber._names("Vanrobaeys Anja, Verduyckt Kris, Verhaert, Marianne, "
                                    "Verhelst Kathleen"),
                         ["Vanrobaeys Anja", "Verduyckt Kris", "Verhaert Marianne",
                          "Verhelst Kathleen"])
        # The 52nd prints surnames alone: no two of them are ever joined, even
        # beside the two Ducarmes it prints with their forenames.
        self.assertEqual(ber._names("Ducarme Daniel, Ducarme Denis, Eerdekens, Frédéric"),
                         ["Ducarme Daniel", "Ducarme Denis", "Eerdekens", "Frédéric"])

    def _stored(self):
        conn = store()
        conn.execute("INSERT INTO be_members (member_key, name, legislature) VALUES "
                     "('00001', 'Almaci', 52), ('00002', 'Vervotte', 52), ('00003', 'Wiaux', 52)")
        conn.executemany("INSERT INTO be_member_terms (member_key, legislature) VALUES (?, 52)",
                         [("00001",), ("00002",), ("00003",)])
        conn.execute("INSERT INTO be_divisions (division_key, legislature, sitting, vote_no, yes, "
                     "no, abstain, subjects, doc_refs) VALUES ('52/78/1', 52, 78, 1, 1, 2, 0, '[]', '[]')")
        rows = [("Almaci", "00001", "yes"), ("Vervotte", "00002", "no"),
                ("Wiaux (Ingevolge een technisch mankement werd de stemming van mevrouw Inge Vervotte",
                 None, "no"), ("afwezig", None, "no"), ("a été enregistré.)", None, "no")]
        conn.executemany("INSERT INTO be_votes (division_key, member_name, member_key, position) "
                         "VALUES ('52/78/1', ?, ?, ?)", rows)
        return conn

    def _repair(self, conn, apply, record=NOTES_RECORD):
        import tempfile
        lines = []
        with tempfile.TemporaryDirectory() as raw:
            os.makedirs(os.path.join(raw, "2026-10-23"))
            with gzip.open(os.path.join(raw, "2026-10-23", "be-rollcalls_criv-52-78.json.gz"), "wb") as fh:
                fh.write(record)
            got = ber.repair_annex(conn, 52, raw, apply=apply, log=lines.append)
        return got, lines

    def test_repair_writes_the_division_again_only_where_the_counts_agree(self):
        conn = self._stored()
        got, lines = self._repair(conn, apply=False)
        self.assertEqual(got, (1, 3, 1))
        self.assertIn("    - afwezig [no]", lines)
        self.assertIn("    + Wiaux [no]", lines)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM be_votes").fetchone(), (5,))  # report only
        self.assertEqual(self._repair(conn, apply=True)[0], (1, 3, 1))
        rows = sorted(conn.execute("SELECT member_name, member_key, position FROM be_votes"))
        self.assertEqual(rows, [("Almaci", "00001", "yes"), ("Vervotte", "00002", "no"),
                                ("Wiaux", "00003", "no")])
        # Nothing left to repair: a second run changes nothing.
        self.assertEqual(self._repair(conn, apply=True)[0], (0, 0, 0))

    def test_repair_leaves_a_division_whose_counts_disagree(self):
        conn = self._stored()
        conn.execute("UPDATE be_divisions SET no=3 WHERE division_key='52/78/1'")
        got, lines = self._repair(conn, apply=True)
        self.assertEqual(got, (0, 0, 0))
        self.assertTrue(any("left as stored" in ln for ln in lines))
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM be_votes").fetchone(), (5,))

    def test_repair_never_touches_a_division_with_every_name_matched(self):
        conn = self._stored()
        conn.execute("DELETE FROM be_votes WHERE member_key IS NULL")
        self.assertEqual(self._repair(conn, apply=True)[0], (0, 0, 0))
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM be_votes").fetchone(), (2,))


class IndexTests(unittest.TestCase):
    def test_members_carry_the_site_keys_as_printed(self):
        current = ber.parse_members(text("members_current.html.gz"))
        self.assertEqual(len(current), 150)
        keys = {k: (n, g) for k, n, g in current}
        self.assertEqual(keys["07757"], ("Aerts Staf", "Ecolo-Groen"))
        self.assertEqual(keys["O1330"], ("Sneppe Dominiek", "VB"))   # a capital O, not a zero
        everyone = ber.parse_members(text("members_56.html.gz"))
        self.assertEqual(len(everyone), 176)
        self.assertTrue(all(g is None for _k, _n, g in everyone))   # that list prints no group

    def test_the_dossier_index(self):
        ranges = ber.parse_ranges(text("listdoc_56.html.gz"))
        self.assertEqual(len(ranges), 19)
        self.assertEqual(ranges[0], (1800, 1800))
        self.assertEqual(ranges[-1], (0, 99))
        rows = dict((n, (t, d)) for n, t, d in ber.parse_range(text("range_56_1300_fr.html.gz")))
        self.assertEqual(len(rows), 100)
        self.assertTrue(rows[1338][0].startswith("Proposition de loi visant à flexibiliser"))
        self.assertEqual(rows[1338][1], "TRAVAIL")

    def test_a_dossier_page(self):
        d = ber.parse_dossier(text("dossier_56_1338.html.gz"))
        self.assertEqual(d["status"], "PENDANT CHAMBRE")
        self.assertEqual(d["deposited"], "2026-02-02")
        self.assertEqual(d["doc_type"], "05 PROPOSITION DE LOI")
        self.assertEqual(d["procedure"], "74 procédure monocamérale")
        self.assertIn("EUTHANASIE", d["eurovoc"])
        self.assertEqual(d["descriptor_fr"], "TRAVAIL")
        self.assertEqual(len(d["authors"]), 10)
        self.assertEqual(d["authors"][0], ["01217", "Florence, Reuter", "MR"])

    def test_recent_documents(self):
        recent = ber.parse_recent(text("recent.html.gz"))
        self.assertIn(1665, recent)
        self.assertIn(1751, recent)


class FakeClient:
    """Serves the fixtures by URL; anything unknown is a FetchError."""

    def __init__(self, extra=None, fail=()):
        self.extra = extra or {}
        self.fail = set(fail)
        self.calls = []

    def _route(self, url):
        self.calls.append(url)
        for key, value in self.extra.items():
            if key in url:
                return value
        if any(f in url for f in self.fail):
            raise FetchError(url, "be-rollcalls", "x", 1, "refused")
        if "dcricra.cfm" in url:
            return fixture("cri_list.html.gz")
        m = re.search(r"/ip(\d+)x\.html", url)
        if m:
            n = int(m.group(1))
            if n == 143:
                return fixture("criv_56_143.html.gz")
            if n == 140:
                return fixture("criv_56_140.html.gz")
            return "<html><body>Séance plénière du Jeudi 1 octobre 2026</body></html>".encode("cp1252")
        if "cvlist54.cfm?legis=" in url:
            return fixture("members_56.html.gz")
        if "cvlist54.cfm" in url:
            return fixture("members_current.html.gz")
        if "ListDocument.cfm" in url:
            return fixture("listdoc_56.html.gz")
        if "ListFromTo.cfm" in url and "from=1300" in url:
            return fixture("range_56_1300_fr.html.gz")
        if "ListFromTo.cfm" in url:
            return b"<html></html>"
        if "LastDocument.cfm" in url:
            return fixture("recent.html.gz")
        if "dossierID=1338" in url:
            return fixture("dossier_56_1338.html.gz")
        if "flwbn.cfm" in url:
            return b"<html><h4><center>Projet de loi.</center></h4></html>"
        raise FetchError(url, "be-rollcalls", "x", 1, "no fixture")

    def get_bytes(self, url, feed, slug, **_kw):
        return self._route(url)

    def get_text(self, url, feed, slug, **_kw):
        return ber.decode(self._route(url))


def store():
    return db.init_db(sqlite3.connect(":memory:"))


WATCH = os.path.join(ROOT, "config", "watchlist-be.yaml")


class StoreTests(unittest.TestCase):
    def _run(self, conn, client=None):
        client = client or FakeClient()
        ber.pull_members(conn, client, TODAY)
        return ber.pull_sittings(conn, client, TODAY, limit=None, log=lambda *_: None)

    def test_schema_is_declared(self):
        for table in be_store.TABLES:
            self.assertIn(table, db.TABLES)

    def test_a_full_pull_stores_votes_resolved_to_member_keys(self):
        conn = store()
        stats = self._run(conn)
        self.assertEqual(stats["listed"], 143)
        self.assertEqual(stats["read"], 143)
        self.assertEqual(stats["divisions"], 12)
        self.assertEqual(stats["unresolved"], set())
        row = conn.execute("SELECT member_key, position, group_seen FROM be_votes WHERE "
                           "division_key='56/143/4' AND member_name='Désir Caroline'").fetchone()
        self.assertEqual(row[1], "yes")
        self.assertEqual(row[2], "PS")
        self.assertTrue(row[0])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM be_votes WHERE member_key IS NULL")
                         .fetchone()[0], 0)
        # The watchlist lends the euthanasia dossier's areas to both its votes, by key.
        areas = dict(conn.execute("SELECT division_key, areas FROM be_divisions"))
        self.assertEqual(json.loads(areas["56/143/5"]), be_store.watch_areas("56/1338")[0])
        self.assertEqual(json.loads(areas["56/143/1"]), [])
        self.assertEqual(conn.execute("SELECT date, divisions FROM be_sittings WHERE "
                                      "sitting_key='56/143'").fetchone(), ("2026-10-08", 5))
        # The withheld name list is a gap, recorded once.
        gaps = [g for (g,) in conn.execute("SELECT detail FROM gaps WHERE feed='be-rollcalls'")]
        self.assertEqual(len(gaps), 1)
        self.assertIn("56/140", gaps[0])

    def test_the_next_run_rereads_only_the_newest_sittings(self):
        conn = store()
        self._run(conn)
        client = FakeClient()
        ber.pull_sittings(conn, client, TODAY, log=lambda *_: None)
        read = [u for u in client.calls if "/ip" in u]
        self.assertEqual(len(read), ber.REREAD_LAST)
        self.assertTrue(read[-1].endswith("ip143x.html"))
        # Re-reading upserts: nothing doubles.
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM be_votes WHERE division_key='56/143/4'")
                         .fetchone()[0], 135)

    def test_an_unknown_name_is_kept_unresolved_and_disclosed(self):
        conn = store()
        ber.pull_members(conn, FakeClient(), TODAY)
        client = FakeClient(extra={"ip012x": SYNTHETIC_2024})
        stats = ber.pull_sittings(conn, client, TODAY, log=lambda *_: None)
        self.assertEqual(stats["unresolved"], {"Mertens Unknownmember"})
        row = conn.execute("SELECT member_key FROM be_votes WHERE member_name='Mertens Unknownmember'"
                           ).fetchone()
        self.assertEqual(row, (None,))
        self.assertTrue(any("Mertens Unknownmember" in g for (g,) in conn.execute(
            "SELECT detail FROM gaps")))

    def test_a_refused_sitting_is_a_gap_and_the_rest_is_stored(self):
        conn = store()
        ber.pull_members(conn, FakeClient(), TODAY)
        stats = ber.pull_sittings(conn, FakeClient(fail=("ip142x",)), TODAY, log=lambda *_: None)
        self.assertEqual(stats["read"], 142)
        self.assertTrue(any("56/142" in g for (g,) in conn.execute("SELECT detail FROM gaps")))

    def test_the_index_and_the_dossier_drain(self):
        conn = store()
        self._run(conn)
        n, gaps = ber.pull_index(conn, FakeClient(), TODAY, log=lambda *_: None)
        self.assertEqual((n, gaps), (100, 0))
        title, areas = conn.execute("SELECT title_fr, areas FROM be_dossiers WHERE "
                                    "dossier_key='56/1338'").fetchone()
        self.assertTrue(title.startswith("Proposition de loi visant à flexibiliser"))
        self.assertTrue(json.loads(areas))
        # Voted and watched dossiers are read first.
        queue = ber.dossier_queue(conn, 56, recent=[1751])
        voted = {int(k.split("/")[1]) for (k,) in conn.execute(
            "SELECT DISTINCT dossier_key FROM be_divisions WHERE dossier_key IS NOT NULL")}
        self.assertTrue(voted <= set(queue[:len(voted) + len(be_store.watchlist())]))
        self.assertLess(queue.index(1338), queue.index(1751))
        # Then the backlog on our ground, before the off-topic rest.
        ours = {n for (n,) in conn.execute(
            "SELECT number FROM be_dossiers WHERE detail_read IS NULL AND areas != '[]'")}
        cut = len(queue) - len(set(queue) - ours - voted - {1751} - {
            int(k.split("/")[1]) for k in be_store.watchlist()})
        self.assertTrue(set(queue[cut:]).isdisjoint(ours))
        read, g, _left = ber.pull_dossiers(conn, FakeClient(), TODAY, cap=10, log=lambda *_: None)
        self.assertEqual((read, g), (10, 0))
        eurovoc, status = conn.execute("SELECT eurovoc, status FROM be_dossiers WHERE "
                                       "dossier_key='56/1338'").fetchone()
        self.assertIn("EUTHANASIE", json.loads(eurovoc))
        self.assertEqual(status, "PENDANT CHAMBRE")

    def test_a_division_without_a_heading_takes_its_subject_lines_dossier(self):
        self.assertEqual(ber._dossier_of(54, (None, None), ["672/16"]), "54/672")
        self.assertEqual(ber._dossier_of(54, (None, None), ["672/16", "672/17"]), "54/672")
        self.assertIsNone(ber._dossier_of(54, (None, None), ["672/16", "1478/2"]))
        self.assertIsNone(ber._dossier_of(54, (None, None), []))
        self.assertEqual(ber._dossier_of(55, ("Projet (3870/1-5)", None), ["3870/1-5"]), "55/3870")
        # Bills debated together: the amendment's own dossier, not the shared heading's.
        self.assertEqual(ber._dossier_of(55, ("Projet ... (2172/3)", None), ["2172/3", "2170/9"]),
                         "55/2170")
        self.assertEqual(ber._dossier_of(55, ("Projet (2172/3)", None), ["2172/3", "2170/9", "1/2"]),
                         "55/2172")
        self.assertEqual(ber._doc_refs("aux demandes. ( 1990/7)"), ["1990/7"])

    def test_relink_fills_stored_divisions_offline(self):
        conn = store()
        subjects = json.dumps([["Stemming over amendement nr. 9 op de verzoeken. ( 1990/7)",
                                "Vote sur l'amendement n° 9 aux demandes. ( 1990/7)"]])
        for key, subj in (("54/165/12", subjects), ("54/165/13", "[]")):
            conn.execute("INSERT INTO be_divisions (division_key, legislature, sitting, vote_no, "
                         "subjects, doc_refs) VALUES (?, 54, 165, ?, ?, '[]')",
                         (key, int(key.split("/")[2]), subj))
        self.assertEqual(ber.relink(conn, TODAY, 54, log=lambda *_: None), 1)
        rows = dict(conn.execute("SELECT division_key, dossier_key FROM be_divisions"))
        self.assertEqual(rows, {"54/165/12": "54/1990", "54/165/13": None})
        self.assertEqual(conn.execute("SELECT doc_refs FROM be_divisions WHERE division_key="
                                      "'54/165/12'").fetchone(), ('["1990/7"]',))
        self.assertTrue(conn.execute("SELECT 1 FROM be_dossiers WHERE dossier_key='54/1990'"
                                     ).fetchone())
        self.assertEqual(ber.relink(conn, TODAY, 54, log=lambda *_: None), 0)
        self.assertIn(1990, ber.dossier_queue(conn, 54)[:1])

    WORD_RECORD = (
        "<html><body><p class=NormalFR>Séance plénière du jeudi 8 janvier 2009</p>"
        "<p class=Titre1NL>Naamstemmingen</p><p class=Titre1FR>Votes nominatifs</p>"
        "<p class=Titre2NL><span>10 Wetsontwerp betreffende de herverzekering (1493/1+2)</span></p>"
        "<p class=Titre2FR><span>10 Projet de loi relatif à la réassurance (1493/1+2)</span></p>"
        "<p class=NormalFR>Begin van de stemming / Début du vote. (Stemming/vote 10) Ja 102 Oui "
        "Nee 0 Non Onthoudingen 30 Abstentions Totaal 132 Total En conséquence, la Chambre "
        "adopte le projet de loi.</p>"
        "<p class=Titre2FR>11 Projet de loi contenant le budget des Voies et Moyens</p>"
        "<p class=NormalFR>(Stemming/vote 11) Ja 80 Oui Nee 50 Non Onthoudingen 0 Abstentions "
        "Totaal 130 Total Bijgevolg neemt de Kamer het wetsontwerp aan. (1527/10) En "
        "conséquence, la Chambre adopte le projet de loi.</p>"
        "</body></html>").encode("utf-8")

    def test_a_record_saved_from_word_has_its_agenda_headings(self):
        parsed = ber.parse_sitting(self.WORD_RECORD, 52, 76)
        by_no = {d["vote_no"]: d for d in parsed["divisions"]}
        self.assertEqual(by_no[10]["heading_fr"], "Projet de loi relatif à la réassurance (1493/1+2)")
        self.assertEqual(by_no[10]["dossier_key"], "52/1493")
        self.assertEqual(by_no[10]["doc_refs"], ["1493/1+2"])
        # A heading cut before its reference: the result sentence's.
        self.assertEqual(by_no[11]["dossier_key"], "52/1527")
        self.assertEqual((by_no[10]["yes"], by_no[10]["abstain"]), (102, 30))

    def test_reparse_archived_refreshes_stored_divisions_offline(self):
        import tempfile
        conn = store()
        for vote_no, dossier in ((10, None), (11, "52/9999")):
            conn.execute("INSERT INTO be_divisions (division_key, legislature, sitting, vote_no, "
                         "dossier_key, yes, subjects, doc_refs) VALUES (?, 52, 76, ?, ?, 1, '[]', '[]')",
                         ("52/76/{0}".format(vote_no), vote_no, dossier))
        with tempfile.TemporaryDirectory() as raw:
            for day, body in (("2026-10-01", b"<html>old</html>"), ("2026-10-23", self.WORD_RECORD)):
                os.makedirs(os.path.join(raw, day))
                with gzip.open(os.path.join(raw, day, "be-rollcalls_criv-52-76.json.gz"), "wb") as fh:
                    fh.write(body)
            self.assertEqual(ber.archived_sittings(raw, 52), {76: os.path.join(
                raw, "2026-10-23", "be-rollcalls_criv-52-76.json.gz")})
            self.assertEqual(ber.reparse_archived(conn, TODAY, 52, raw, log=lambda *_: None),
                             (1, 2, 1))
        rows = dict(conn.execute("SELECT vote_no, dossier_key FROM be_divisions"))
        self.assertEqual(rows, {10: "52/1493", 11: "52/1527"})
        # Counts are left as stored.
        self.assertEqual(conn.execute("SELECT yes FROM be_divisions WHERE vote_no=10").fetchone(), (1,))
        self.assertTrue(conn.execute("SELECT 1 FROM be_dossiers WHERE dossier_key='52/1493'").fetchone())

    def test_reparse_archived_adds_body_votes_and_fills_outcomes_never_dropping_names(self):
        import tempfile
        conn = store()
        conn.execute("INSERT INTO be_divisions (division_key, legislature, sitting, vote_no, "
                     "yes, no, subjects, doc_refs) VALUES ('56/146/1', 56, 146, 1, 9, 9, '[]', '[]')")
        conn.execute("INSERT INTO be_votes (division_key, member_name, position) "
                     "VALUES ('56/146/1', 'Stored Name', 'yes')")
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            os.makedirs(os.path.join(b, "2026-10-23"))
            with gzip.open(os.path.join(b, "2026-10-23", "be-rollcalls_criv-56-146.json.gz"), "wb") as fh:
                fh.write(SittingTests.TOC_RECORD)
            got = ber.reparse_archived(conn, TODAY, 56, [a, b], log=lambda *_: None)
        self.assertEqual(got, (1, 1, 1))
        rows = {r[0]: r[1:] for r in conn.execute(
            "SELECT division_key, yes, no, outcome, date FROM be_divisions")}
        # Counts stay as stored; the outcome and date the store lacked are filled.
        self.assertEqual(rows["56/146/1"], (9, 9, "adopted", "2026-10-22"))
        self.assertEqual(rows["56/146/2"], (1, 2, "rejected", "2026-10-22"))
        self.assertEqual(rows["56/146/3"][2], "annulled")
        names = [r[0] for r in conn.execute(
            "SELECT member_name FROM be_votes WHERE division_key='56/146/1'")]
        self.assertEqual(names, ["Stored Name"])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM be_votes WHERE division_key='56/146/2'")
                         .fetchone(), (3,))

    def test_the_backlog_on_our_ground_comes_before_the_rest(self):
        conn = store()
        for n, areas in ((900, "[]"), (901, "[1]"), (902, "[]"), (903, "[2, 7]"), (904, None)):
            conn.execute("INSERT INTO be_dossiers (dossier_key, legislature, number, areas) "
                         "VALUES (?, 52, ?, ?)", ("52/{0}".format(n), n, areas))
        conn.execute("INSERT INTO be_dossiers (dossier_key, legislature, number, areas, "
                     "detail_read) VALUES ('52/905', 52, 905, '[1]', ?)", (TODAY,))
        self.assertEqual(ber.dossier_queue(conn, 52), [903, 901, 904, 902, 900])

    def test_a_server_that_starts_refusing_ends_the_drain(self):
        conn = store()
        self._run(conn)
        client = FakeClient(fail=("flwbn.cfm",))
        read, g, left = ber.pull_dossiers(conn, client, TODAY, cap=50, log=lambda *_: None)
        self.assertEqual((read, g), (0, ber.DOSSIER_BREAKER))
        self.assertEqual(len([u for u in client.calls if "flwbn.cfm" in u]), ber.DOSSIER_BREAKER)

    def test_reclassify_is_stable_and_offline(self):
        conn = store()
        self._run(conn)
        ber.reclassify(conn, log=lambda *_: None)
        self.assertEqual(ber.reclassify(conn, log=lambda *_: None), (0, 0))


class ResolveTests(unittest.TestCase):
    def test_a_name_printed_without_its_forename_resolves_only_when_unique(self):
        index = {"mutyebele ngoi lydia": ("08151", "PS"), "prevot maxime": ("1", "LE"),
                 "prevot patrick": ("2", "PS")}
        self.assertEqual(ber.resolve(index, "Mutyebele Ngoi"), ("08151", "PS"))
        self.assertEqual(ber.resolve(index, "Prévot Patrick"), ("2", "PS"))
        self.assertIsNone(ber.resolve(index, "Prévot"))          # two candidates: no guess
        self.assertIsNone(ber.resolve(index, "Nobody Here"))

    def test_a_list_printed_forename_first_resolves_through_the_store(self):
        conn = store()
        ber.pull_members(conn, FakeClient(), TODAY)
        index = ber.member_index(conn)
        self.assertEqual(ber.resolve(index, "Wim Van der Donckt"),
                         ber.resolve(index, "Van der Donckt Wim"))
        self.assertIsNotNone(ber.resolve(index, "Katrijn van Riet"))

    def test_punctuation_and_a_misread_accent_do_not_hide_a_member(self):
        index = {ber.fold("D'Haese Christoph"): ("06907", "N-VA"),
                 ber.fold("Dedecker Jean-Marie"): ("00954", "N-VA"),
                 ber.fold("Zanchetta Laurence"): ("07170", "PS"),
                 ber.fold("Piedboeuf Benoît"): ("06423", "LE")}
        self.assertEqual(ber.resolve(index, "DHaese Christoph"), ("06907", "N-VA"))
        self.assertEqual(ber.resolve(index, "Dedecker Jean Marie"), ("00954", "N-VA"))
        self.assertEqual(ber.resolve(index, "Zanchetta Laurence."), ("07170", "PS"))
        self.assertEqual(ber.resolve(index, "Piedboeuf BenoÃ®t"), ("06423", "LE"))

    def _members(self, rows, terms):
        conn = store()
        conn.executemany("INSERT INTO be_members (member_key, name, legislature) VALUES (?,?,?)", rows)
        conn.executemany("INSERT INTO be_member_terms (member_key, legislature) VALUES (?,?)", terms)
        return conn

    def test_a_surname_alone_resolves_among_that_legislatures_members(self):
        # The 52nd's lists print "De Croo": Herman sat then, Alexander did not.
        conn = self._members([("00113", "De Croo Herman", 53), ("06447", "De Croo Alexander", 56)],
                             [("00113", 52), ("00113", 53), ("06447", 55), ("06447", 56)])
        self.assertIsNone(ber.resolve(ber.member_index(conn, aliases={}), "De Croo"))
        self.assertEqual(ber.resolve(ber.member_index(conn, 52, aliases={}), "De Croo")[0], "00113")
        # A legislature with no term rows yet falls back to everyone: no guess.
        self.assertIsNone(ber.resolve(ber.member_index(conn, 50, aliases={}), "De Croo"))

    def test_a_checked_alias_resolves_and_stored_votes_are_tied_offline(self):
        conn = self._members([("00866", "Arens Josy", 55)], [("00866", 53)])
        aliases = ber.load_aliases()
        self.assertEqual(aliases[ber.fold("Arens Joseph")], "00866")
        self.assertEqual(ber.resolve(ber.member_index(conn, 53), "Arens Joseph")[0], "00866")
        conn.execute("INSERT INTO be_divisions (division_key, legislature, sitting, vote_no) "
                     "VALUES ('53/10/1', 53, 10, 1)")
        conn.executemany("INSERT INTO be_votes (division_key, member_name, member_key, position) "
                         "VALUES ('53/10/1', ?, NULL, 'yes')", [("Arens Joseph",), ("Nobody Here",)])
        self.assertEqual(ber.reresolve(conn, 53, log=lambda *_: None), (1, 1))
        self.assertEqual(conn.execute("SELECT member_key FROM be_votes WHERE member_name="
                                      "'Arens Joseph'").fetchone()[0], "00866")

    def test_every_alias_names_a_key_and_the_member(self):
        import yaml
        with open(ber.ALIASES, encoding="utf-8") as fh:
            rows = yaml.safe_load(fh)["aliases"]
        self.assertEqual(len({ber.fold(r["printed"]) for r in rows}), len(rows))
        for r in rows:
            self.assertRegex(str(r["member_key"]), r"^[0O]\d+$")
            self.assertTrue(r["member"] and r["seen"])

    def test_a_sitting_whose_only_vote_was_a_count(self):
        raw = ("<p>du jeudi 12 juin 2025</p><p>(Elektronische telling/comptage électronique 1)</p>"
               "<p>En conséquence, le quorum est atteint.</p><p>Ce compte rendu n'a pas d'annexe.</p>"
               "<h1>ELEKTRONISCHE TELLING</h1><h1>COMPTAGE ELECTRONIQUE</h1>"
               "<p>Elektronische telling &#8211; Comptage électronique: 1 Ja 76 Oui</p>").encode("cp1252")
        p = ber.parse_sitting(raw, 56, 48)
        self.assertEqual(p["problems"], [])
        self.assertEqual([(d["kind"], d["yes"]) for d in p["divisions"]], [("count", 76)])


class ClosedLegislatureTests(unittest.TestCase):
    """30 October 2026: the history backfill reads closed legislatures, under
    a cap of requests a run; nothing is asked that a closed one cannot change."""

    def setUp(self):
        self.conn = store()
        ber.pull_members(self.conn, FakeClient(), TODAY)
        ber.pull_sittings(self.conn, FakeClient(), TODAY, log=lambda *_: None)

    def test_a_closed_legislatures_last_sittings_are_not_read_again(self):
        client = FakeClient()
        with mock.patch.object(ber, "CURRENT_LEGISLATURE", 57):
            stats = ber.pull_sittings(self.conn, client, TODAY, legislature=56, log=lambda *_: None)
        self.assertEqual(stats["read"], 0)
        self.assertEqual([u for u in client.calls if "/ip" in u], [])

    def test_a_closed_legislature_does_not_ask_the_weeks_recent_documents(self):
        client = FakeClient()
        with mock.patch.object(ber, "CURRENT_LEGISLATURE", 57):
            ber.pull_dossiers(self.conn, client, TODAY, legislature=56, cap=2, log=lambda *_: None)
        self.assertFalse(any("LastDocument.cfm" in u for u in client.calls))
        client = FakeClient()
        ber.pull_dossiers(self.conn, client, TODAY, legislature=56, cap=2, log=lambda *_: None)
        self.assertTrue(any("LastDocument.cfm" in u for u in client.calls))

    def test_only_the_index_counts_as_the_index_stored(self):
        # The sittings stored bare dossier keys; that is not the index.
        self.assertGreater(self.conn.execute("SELECT COUNT(*) FROM be_dossiers").fetchone()[0], 0)
        self.assertEqual(ber.index_stored(self.conn, 56), 0)
        ber.pull_index(self.conn, FakeClient(), TODAY, log=lambda *_: None)
        self.assertGreater(ber.index_stored(self.conn, 56), 0)
        self.assertEqual(ber.index_stored(self.conn, 55), 0)

    def test_the_runs_request_cap_ends_the_drain_without_a_gap(self):
        class Capped(FakeClient):
            def _route(self, url):
                if "flwbn.cfm" in url:
                    self.calls.append(url)
                    raise HostClosed(url, "be-rollcalls", "x", "www.lachambre.be",
                                     "request cap 450 reached for this run")
                return super()._route(url)
        client = Capped()
        lines = []
        read, g, left = ber.pull_dossiers(self.conn, client, TODAY, cap=50, log=lines.append)
        self.assertEqual((read, g), (0, 0))
        self.assertGreater(left, 0)
        self.assertEqual(len([u for u in client.calls if "flwbn.cfm" in u]), 1)
        self.assertIn("request cap 450 reached", "\n".join(lines))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM gaps WHERE detail LIKE "
                                           "'dossier %'").fetchone()[0], 0)


class WatchlistTests(unittest.TestCase):
    def test_every_entry_is_keyed_by_document_number_with_areas_and_a_reason(self):
        import yaml
        with open(WATCH, encoding="utf-8") as fh:
            raw = yaml.safe_load(fh)
        self.assertTrue(raw["dossiers"])
        for key, spec in raw["dossiers"].items():
            self.assertRegex(str(key), r"^\d{2}/\d{1,4}$")
            self.assertTrue(spec.get("areas"), key)
            self.assertTrue(all(1 <= a <= 13 for a in spec["areas"]), key)
            self.assertGreater(len(spec.get("why") or ""), 20, key)


class ScheduleTests(unittest.TestCase):
    """The weekly runs on the Mini first; GitHub is the backup."""

    def setUp(self):
        self.mc = _load("mini_check")
        with open(os.path.join(ROOT, ".github", "workflows", "be-weekly.yml"), encoding="utf-8") as fh:
            self.yml = fh.read()
        self.crons = re.findall(r'cron:\s*"([^"]+)"', self.yml)

    def _decide(self, cron, now, last):
        return self.mc.decide("schedule", cron, last, now, grace_minutes=200)[0]

    def test_one_mini_run_covers_both_slots_summer_and_winter(self):
        utc = dt.timezone.utc
        for last in ("2026-07-11T01:30:05Z", "2026-11-14T02:30:05Z"):    # 02:30 London, BST / GMT
            day_ = last[:10]
            for hour in (2, 4):
                now = dt.datetime.fromisoformat(day_ + "T{0:02d}:35:00".format(hour)).replace(tzinfo=utc)
                self.assertFalse(self._decide("30 {0} * * 6".format(hour), now, last), (last, hour))

    def test_last_weeks_mini_run_does_not_cover_this_week(self):
        now = dt.datetime(2026, 10, 17, 2, 35, tzinfo=dt.timezone.utc)
        self.assertTrue(self._decide("30 2 * * 6", now, "2026-10-10T01:30:05Z"))

    def test_the_slots_collide_with_no_other_workflow(self):
        import glob
        self.assertEqual(self.crons, [])   # No GitHub cron since 22 October 2026 (Actions minutes): the Mac Mini's plist is the slot.
        others = set()
        for path in glob.glob(os.path.join(ROOT, ".github", "workflows", "*.yml")):
            if path.endswith("be-weekly.yml"):
                continue
            with open(path, encoding="utf-8") as fh:
                others |= set(re.findall(r'^\s*-\s*cron:\s*"([^"]+)"', fh.read(), re.M))
        self.assertFalse(set(self.crons) & others)

    def test_the_gate_and_the_plist_agree(self):
        self.assertIn("job: BE_WEEKLY", self.yml)
        self.assertIn("grace-minutes: 200", self.yml)
        with open(os.path.join(ROOT, "ops", "launchd", "net.citizengo.parlmonitor.be-weekly.plist"),
                  encoding="utf-8") as fh:
            plist = fh.read()
        self.assertIn("<string>be-weekly</string>", plist)
        self.assertIn("<key>Weekday</key><integer>6</integer><key>Hour</key><integer>2</integer><key>Minute</key><integer>30</integer>", plist)
        self.assertTrue(os.path.exists(os.path.join(ROOT, "jobs", "be-weekly.sh")))


class TextClassificationTests(unittest.TestCase):
    """BE1 approved (10 October 2026): Dutch titles against taxonomy-nl,
    French against taxonomy-fr, both for country "be", unioned with the
    watchlist."""

    def test_dutch_and_french_titles_classify(self):
        areas, terms = ber.text_areas("Wetsvoorstel tot wijziging van de wet betreffende de euthanasie",
                                      "Proposition de loi modifiant la loi relative à l'euthanasie")
        self.assertIn(2, areas)

    def test_an_unrelated_title_stays_empty(self):
        areas, _ = ber.text_areas("Wetsvoorstel betreffende de spoorwegen",
                                  "Proposition de loi relative aux chemins de fer")
        self.assertEqual(sorted(areas), [])


if __name__ == "__main__":
    unittest.main()
