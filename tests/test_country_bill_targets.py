"""src/country_bill_targets.py: target lists for live bills in Canada, Australia, Ireland, Italy, Brazil and Chile
(25 November 2026)."""
import datetime
import os
import re
import sqlite3
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import country_bill_targets as cbt, db  # noqa: E402

TODAY = datetime.date(2026, 11, 25)


def store():
    conn = sqlite3.connect(":memory:")
    conn.executescript(db.SCHEMA)
    db.init_db(conn)
    ca = [  # key, parliament, session, number, short title, status, areas, assent, sponsor
        ("45-1/C-41", 45, 1, "C-41", "MAID Safeguards Act", "At second reading in the House of Commons", "[2]", None, "111"),
        ("45-1/S-252", 45, 1, "S-252", "Protect Act", "At second reading in the Senate", "[7]", None, None),
        ("45-1/C-290", 45, 1, "C-290", "Outside", "Outside the Order of Precedence", "[8]", None, None),
        ("45-1/C-218", 45, 1, "C-218", "Defeated", "Bill defeated", "[2]", None, None),
        ("45-1/C-9", 45, 1, "C-9", "A law", "Royal assent received", "[2]", "2026-06-01", None),
        ("45-1/C-212", 45, 1, "C-212", "Migration only", "At second reading in the House of Commons", "[11]", None, None),
        ("44-1/C-314", 44, 1, "C-314", "Last parliament", "At second reading in the House of Commons", "[2]", None, None),
    ]
    for key, parl, sess, num, short, status, areas, assent, sponsor in ca:
        conn.execute("INSERT INTO ca_bills (bill_key, parliament, session, number, short_title, status, areas, "
                     "royal_assent_at, sponsor_person_id, last_stage_at, introduced_at, first_seen, last_seen) "
                     "VALUES (?,?,?,?,?,?,?,?,?,'2026-10-27','2026-02-01','x','x')",
                     (key, parl, sess, num, short, status, areas, assent, sponsor))
    au = [("r7553", 48, "Online Safety Amendment (Digital Duty of Care) Bill 2026", "Second Reading", "senate", "[7]", None),
          ("r7511", 48, "Human Rights (Children Born Alive Protection) Bill 2026", "Second Reading", "house", "[1]", None),
          ("r7000", 48, "Passed", "Third Reading", "senate", "[1]", "2026-03-01"),
          ("r6000", 47, "Old parliament", "Second Reading", "house", "[1]", None)]
    for bid, parl, title, stage, chamber, areas, assent in au:
        conn.execute("INSERT INTO au_bills (bill_id, parliament, title, last_stage, last_stage_chamber, last_stage_date, "
                     "areas, assent_date, first_date, first_seen, last_seen) VALUES (?,?,?,?,?,'2026-11-16',?,?,"
                     "'2026-01-01','x','x')", (bid, parl, title, stage, chamber, areas, assent))
    ie = [("2026/19", "Media Regulation Bill 2026", "Current", "dail/34", "[7]"),
          ("2026/77", "Protection of Children (Online Age Verification) Bill 2026", "Current", "seanad/27", "[6, 7]"),
          ("2018/34", "Provision of Objective Sex Education Bill 2018", "Current", "dail/32", "[6]"),
          ("2026/5", "Enacted", "Enacted", "dail/34", "[1]")]
    for key, title, status, house, areas in ie:
        year, num = key.split("/")
        conn.execute("INSERT INTO ie_bills (bill_key, year, number, title, status, last_stage, last_stage_house, "
                     "last_stage_at, areas, introduced, first_seen, last_seen) VALUES (?,?,?,?,?,'Second Stage',?,"
                     "'2026-11-18',?,'2026-01-20','x','x')", (key, int(year), int(num), title, status, house, areas))
    it = [("19/C.1385", "C", "1385", "Disposizioni in materia di confessioni religiose", "esame in comm.", "[8]", None),
          ("19/S.1090", "S", "1090", "Istituzione dell'Agenzia sulla disinformazione", "assegnato (no esame)", "[7]", None),
          ("19/C.2830", "C", "2830", "Disposizioni per il contrasto all'antisemitismo", "approvato", "[8]", None),
          ("19/C.9", "C", "9", "Legge", "esame in comm.", "[8]", "L. 1/2026")]
    for key, ch, num, title, status, areas, law in it:
        conn.execute("INSERT INTO it_bills (bill_key, legislature, chamber, number, title, status, status_date, presented, "
                     "law, areas, first_seen, last_seen) VALUES (?,19,?,?,?,?,'2026-11-18','2024-01-01',?,?,'x','x')",
                     (key, ch, num, title, status, law, areas))
    conn.execute("INSERT INTO it_bills (bill_key, legislature, chamber, number, title, status, areas, first_seen, "
                 "last_seen) VALUES ('18/C.1', 18, 'C', '1', 'Old', 'esame in comm.', '[8]', 'x', 'x')")
    br = [("PL 896/2023", "Pronta para Pauta", 2612930, "[3]"),
          ("PL 4709/2025", "Aguardando Apreciação pelo Senado Federal", 2500000, "[1]"),
          ("PL 1/2020", "Transformado em Norma Jurídica", 2400000, "[1]"),
          ("PL 2/2020", "Arquivada", 2400001, "[1]")]
    for key, status, cid, areas in br:
        sig, rest = key.split(" ")
        num, year = rest.split("/")
        conn.execute("INSERT INTO br_bills (bill_key, sigla, numero, ano, camara_id, ementa, presented, status, areas, "
                     "first_seen, last_seen) VALUES (?,?,?,?,?,'Altera a Lei','2026-03-30',?,?,'x','x')",
                     (key, sig, int(num), int(year), cid, status, areas))
    cl = [("18890-18", "En tramitación", "Primer trámite constitucional (C.Diputados)", "[6]"),
          ("11577-11", "En tramitación", "Segundo trámite constitucional (Senado)", "[2]"),
          ("10000-07", "Publicado", "Tramitación terminada", "[2]")]
    for bol, status, stage, areas in cl:
        conn.execute("INSERT INTO cl_bills (boletin, number, title, introduced, stage, substage, status, areas, "
                     "first_seen, last_seen) VALUES (?,?,'Un proyecto','2026-11-16',?,'Discusión general',?,?,'x','x')",
                     (bol, int(bol.split("-")[0]), stage, status, areas))
    return conn


def person(key, name, votes, words=None):
    return {"key": key, "name": name, "party": "P", "seat": "S", "sitting": True, "votes": votes, "words": words or {}}


class BillsTests(unittest.TestCase):
    def test_canada_live_bills_in_the_current_session_by_chamber(self):
        got = {b["bill_id"]: b for b in cbt.bills(store(), "ca")}
        self.assertEqual(sorted(got), ["45-1/C-41", "45-1/S-252"])
        self.assertEqual(got["45-1/C-41"]["houses"], ["mps"])
        self.assertEqual(got["45-1/S-252"]["houses"], ["senators"])
        self.assertEqual(got["45-1/C-41"]["url"], "https://www.parl.ca/legisinfo/en/bill/45-1/c-41")
        self.assertEqual(got["45-1/C-41"]["sponsor"], "111")

    def test_australia_unassented_bills_of_the_current_parliament(self):
        got = {b["bill_id"]: b["houses"] for b in cbt.bills(store(), "au")}
        self.assertEqual(got, {"r7553": ["senators"], "r7511": ["mps"]})

    def test_ireland_current_bills_in_the_sitting_houses(self):
        got = {b["bill_id"]: b["houses"] for b in cbt.bills(store(), "ie")}
        self.assertEqual(got, {"2026/19": ["tds"], "2026/77": ["senators"]})

    def test_italy_brazil_and_chile_live_bills_by_chamber(self):
        conn = store()
        self.assertEqual({b["bill_id"]: b["houses"] for b in cbt.bills(conn, "it")},
                         {"19/C.1385": ["deputies"], "19/S.1090": ["senators"]})
        self.assertEqual({b["bill_id"]: b["houses"] for b in cbt.bills(conn, "br")},
                         {"PL 896/2023": ["deputies"], "PL 4709/2025": ["senators"]})
        chile = {b["bill_id"]: b for b in cbt.bills(conn, "cl")}
        self.assertEqual({k: b["houses"] for k, b in chile.items()}, {"18890-18": ["deputies"], "11577-11": ["senators"]})
        self.assertEqual(chile["18890-18"]["at"], "")                 # no date of the last move recorded
        self.assertTrue(any(re.search(n, "Boletín N° 18890-18 Votación general") for n in chile["18890-18"]["needles"]))
        brazil = {b["bill_id"]: b for b in cbt.bills(conn, "br")}
        self.assertTrue(re.search(brazil["PL 896/2023"]["needles"][0], "PL 896/2023: Altera a Lei"))
        self.assertFalse(re.search(brazil["PL 896/2023"]["needles"][0], "PL 896/20234: x"))
        camera = [b for b in cbt.bills(conn, "it") if b["bill_id"] == "19/C.1385"][0]
        self.assertTrue(any(re.search(n, "PDL 1385 - EM 1.2") for n in camera["needles"]))

    def test_gathered_chamber_slugs_map_to_houses(self):
        self.assertEqual(cbt.house_of("br", "federal-senado"), "senators")
        self.assertEqual(cbt.house_of("br", "camara-deputados-dos"), "deputies")
        self.assertEqual(cbt.house_of("it", "senato"), "senators")
        self.assertEqual(cbt.house_of("ie", "tds"), "tds")

    def test_votes_on_the_bill_since_it_was_introduced(self):
        p = person("1", "A", [{"d": "2022-07-11", "bill": "Online Safety and Media Regulation Bill 2022", "word": "Níl", "v": "bad"},
                              {"d": "2026-11-18", "bill": "Media Regulation Bill 2026: Second Stage", "word": "Tá", "v": "good"}])
        self.assertEqual(cbt.votes_on(p, [r"Media Regulation Bill"], "2026-01-20"), ["Tá (2026-11-18, with us)"])
        self.assertEqual(len(cbt.votes_on(p, [r"Media Regulation Bill"])), 2)


class ListTests(unittest.TestCase):
    def test_canada_list_ranks_the_chamber_the_bill_is_in(self):
        conn = store()
        votes = [{"d": "2021-03-11", "bill": "Bill C-7", "v": "bad", "a": [2], "word": "Yea"},
                 {"d": "2016-06-17", "bill": "Bill C-14", "v": "good", "a": [2], "word": "Nay"},
                 {"d": "2026-11-01", "bill": "Bill C-41, An Act", "v": "good", "a": [2], "word": "Nay"}]
        ally_votes = [{"d": "2021-03-11", "bill": "Bill C-7", "v": "good", "a": [2], "word": "Nay"},
                      {"d": "2016-06-17", "bill": "Bill C-14", "v": "good", "a": [2], "word": "Nay"}]
        chambers = [{"slug": "mps", "people": [person("111", "Mixed MP", votes), person("222", "Ally MP", ally_votes)]},
                    {"slug": "senators", "people": [person("333", "A senator", votes)]}]
        with mock.patch.object(cbt, "words", return_value={}):
            out = cbt.lists(conn, "ca", chambers, TODAY)
        self.assertEqual(sorted(out), ["bill-45-1-c-41.md", "bill-45-1-s-252.md", "list.md"])
        page = out["bill-45-1-c-41.md"]
        self.assertIn("# Targets: Bill C-41 MAID Safeguards Act", page)
        self.assertIn("## Persuadable in the House of Commons (1)", page)
        self.assertIn("| 1 | Mixed MP | P | S | 2 / 1 | sponsor; Nay (2026-11-01, with us) |", page)
        self.assertIn("## Allies to mobilise in the House of Commons (1)", page)
        self.assertNotIn("A senator", page)                  # the bill is in the Commons
        self.assertIn("| 45-1/S-252 | Bill S-252: Protect Act | Senate | 2026-10-27 |", out["list.md"])

    def test_words_attached_and_zero_readings_ignored(self):
        out = {}
        cbt._add(out, "7", 7, "2026-01-01", 0, "a neutral question")
        cbt._add(out, "7", 7, "2026-01-02", 2, "a speech with us")
        self.assertEqual(out, {"7": {7: [("2026-01-02", 2, {"kind": "speech", "line": "a speech with us"})]}})


if __name__ == "__main__":
    unittest.main()
