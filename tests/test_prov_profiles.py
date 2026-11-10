"""Provincial member profiles (tools/prov_profiles.py), over a small store."""
import importlib.util
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, prov_store as ps  # noqa: E402

spec = importlib.util.spec_from_file_location("prov_profiles", os.path.join(ROOT, "tools", "prov_profiles.py"))
pp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pp)

NAMES = {1: "Abortion", 2: "Assisted dying", 8: "Freedom of religion"}


def store():
    conn = db.init_db(db.connect(":memory:"))
    for key, name, surname, party, sitting in (("kate-white", "Kate White", "White", "New Democratic Party", 1),
                                               ("brad-cathers", "Brad Cathers", "Cathers", "Yukon Party", 1),
                                               ("quiet-one", "Quiet One", "One", "Yukon Party", 1),
                                               ("liz-hanson", "Liz Hanson", "Hanson", "New Democratic Party", 0)):
        ps.upsert_member(conn, "yt", key, name=name, surname=surname, given=name.split()[0],
                         riding="Somewhere", party=party, sitting=sitting,
                         page_url="https://yukonassembly.ca/member/" + key)
        ps.replace_terms(conn, "yt", key, [{"legislature": 35, "party": party, "riding": "Somewhere"}],
                         "past-members", legislature=35)
    for dk, ok, areas in (("yt-35-1-2023-05-01-1", 1, [2]), ("yt-35-1-2023-05-02-1", 0, [2]),
                          ("yt-35-1-2023-05-03-1", 1, [])):
        conn.execute("INSERT INTO prov_divisions (division_key, prov, legislature, session, date, kind, "
                     "question, stage, result, yeas, nays, source_url, areas, positions_ok) VALUES "
                     "(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                     (dk, "yt", 35, 1, dk[8:18], "recorded", "Motion No. 7 - Medical assistance in dying",
                      None, "agreed to", 1, 1, "https://yukonassembly.ca/x.pdf#No.1", json.dumps(areas), ok))
        conn.execute("INSERT INTO prov_votes VALUES (?,?,?,?,?,?,?)", (dk, "Yea", 1, "White", "kate-white",
                                                                      "surname", None))
        conn.execute("INSERT INTO prov_votes VALUES (?,?,?,?,?,?,?)", (dk, "Nay", 1, "Cathers", "brad-cathers",
                                                                      "surname", None))
    conn.execute("INSERT INTO prov_speeches (speech_id, prov, sitting_key, date, subject, member_key, "
                 "speaker_label, language, text, areas, excerpt, seq, source_url) VALUES "
                 "(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                 ("yt-35-1-2025-03-06-4", "yt", "yt-35-1-2025-03-06", "2025-03-06", "Question re: Faith schools",
                  "liz-hanson", "Ms. Hanson", "en", "text", json.dumps([8]), "Religious schools matter.", 4,
                  "https://yukonassembly.ca/h.pdf"))
    conn.commit()
    return conn


class Build(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        self.files, self.index, self.counts = pp.build(self.conn, "yt", NAMES, set())

    def test_one_profile_per_member_with_a_record(self):
        self.assertEqual(self.counts["profiles"], 3)
        self.assertFalse([f for f in self.files if f.startswith("quiet-one")])
        self.assertIn("kate-white-kate-white.md", self.index)

    def test_only_trusted_divisions_on_our_ground_are_shown(self):
        white = self.files["kate-white-kate-white.md"]
        self.assertIn("## Votes on our ground (1)", white)
        self.assertIn("1 May 2023", white)
        self.assertNotIn("2 May 2023", white)            # tally failed
        self.assertNotIn("3 May 2023", white)            # not on our ground
        self.assertIn("assisted dying", white)
        self.assertIn("https://yukonassembly.ca/member/kate-white", white)

    def test_a_taxonomy_false_positive_is_not_a_vote_on_our_ground(self):
        """As on the 5CA sheets: a reading that found the division is not
        on our ground leaves it off the profile too."""
        import types
        real = pp._prov_5ca()
        tool = types.SimpleNamespace(**{k: getattr(real, k) for k in dir(real) if not k.startswith("__")})
        fp = {"yt-35-1-2023-05-01-1": {"placeable": False, "reason": "TAXONOMY FALSE POSITIVE: a road bill"}}
        tool.load_stance = lambda path, kind: dict(fp) if kind == "divisions" else {}
        self.assertEqual(pp.votes(self.conn, "yt", tool), {})
        self.assertIn("kate-white", pp.votes(self.conn, "yt", types.SimpleNamespace(
            STANCE_PATH=None, load_stance=lambda path, kind: {}, false_positive=real.false_positive)))

    def test_a_former_members_speech_is_a_debate_line(self):
        hanson = self.files["liz-hanson-liz-hanson.md"]
        self.assertIn("former member", hanson)
        self.assertIn("## Debates on our ground they spoke in (1)", hanson)
        self.assertIn("Religious schools matter.", hanson)
        self.assertIn("35th Legislature", hanson)

    def test_written_with_an_index_over_every_legislature(self):
        with tempfile.TemporaryDirectory() as d:
            pp.write(d, "yt", self.files, self.index)
            pp.write_top(d, {"yt": 3})
            self.assertEqual(len(os.listdir(os.path.join(d, "yt"))), 4)
            with open(os.path.join(d, "index.md"), encoding="utf-8") as h:
                top = h.read()
            self.assertIn("[Yukon](yt/index.md) | 3", top)


class OnTheSite(unittest.TestCase):
    def test_pages_under_ca_members_and_the_5ca_link(self):
        from src import ca_5ca_issues as issues, country_pages as cp
        conn = store()
        files, index, _c = pp.build(conn, "yt", NAMES, set())
        with tempfile.TemporaryDirectory() as d:
            pp.write(os.path.join(d, "ca-prov"), "yt", files, index)
            pp.write_top(os.path.join(d, "ca-prov"), {"yt": 3})
            pages, search = cp.provincial_profile_pages("ca", d)
            self.assertIn("ca/members/provinces.html", pages)
            self.assertIn('href="/ca/members/yt/index.html"', pages["ca/members/provinces.html"])
            self.assertIn("ca/members/yt/kate-white-kate-white.html", pages)
            self.assertEqual(len(search), 3)
            links = issues._prov_pages(conn, d)
        self.assertEqual(links[("yt", issues.fold("Kate White"))], "/ca/members/yt/kate-white-kate-white.html")
        # No profile (no record): the legislature's own page.
        self.assertEqual(links[("yt", issues.fold("Quiet One"))], "https://yukonassembly.ca/member/quiet-one")


if __name__ == "__main__":
    unittest.main()
