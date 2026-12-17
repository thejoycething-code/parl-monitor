"""Packs beyond the chamber and permanent clip links (Chris's Asana task, 17 December 2026).

src/evidencepack.py (committee evidence sessions), src/packwatch.py (a pack for every flagged sitting),
src/debatewatch.py (statements and urgent questions flagged), src/livewatch.py (the clips catalogue) and the
Clips page (src/debate_packs.py)."""

import datetime
import json
import re
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src import debate_packs, debatewatch, evidencepack as ep, livewatch as lw, packwatch as pw  # noqa: E402

SESSION = {"id": 18497, "start": "2026-12-14T16:15:00", "day": "2026-12-14",
           "committees": [{"name": "Draft Conversion Practices Bill (Joint Committee)", "house": "Joint"}], "witnesses": []}

PARENTS = ("Our concern is that parents who talk to their children about sex and gender would face the risk of "
           "prosecution under the conversion practices offence as drafted, and that the Bill needs a clear safeguard "
           "so that ordinary conversations in the family home are never treated as a criminal act.")


def transcript():
    return {"present": "Mr Alex Barros-Curtis (Chair); Danny Beales; Lord Hope of Craighead; Baroness Browning",
            "chair": "Mr Alex Barros-Curtis",
            "said": [("Chair", "Today we are holding our final oral evidence session on the draft Bill. " * 3, 0),
                     ("Stephenson", "Thank you. The Commission has looked closely at the draft Bill and its safeguards. " * 3, 40),
                     ("Lord Hope", "May I ask about the offence and how it is framed in clause one of the Bill? " * 2, 80),
                     ("Dr Mary-Ann Stephenson", "We think the drafting can be tightened in several places. " * 3, 120),
                     ("Lord Hope of Craighead", "And on the question of parents, what is your view of the risk? " * 2, 160),
                     ("Baroness Browning", PARENTS, 200),
                     ("Bridget Phillipson", "I will start by thanking the Committee and the Clerks for all your work. " * 4, 260)]}


class Speakers(unittest.TestCase):
    def test_one_speaker_under_two_labels_is_one(self):
        sps = ep.speakers(transcript())
        names = [s["name"] for s in sps]
        self.assertEqual(names, ["Alex Barros-Curtis", "Mary-Ann Stephenson", "Lord Hope of Craighead", "Baroness Browning",
                                 "Bridget Phillipson"])
        hope = sps[2]
        self.assertEqual(len(hope["turns"]), 2)
        self.assertTrue(hope["member"])
        self.assertFalse(sps[1]["member"])          # a witness
        self.assertTrue(sps[0]["chair"])

    def test_title_names_the_witnesses_who_said_most(self):
        sps = ep.speakers(transcript())
        title = ep.title_of(SESSION["committees"][0]["name"], [s for s in sps if not s["member"]])
        self.assertEqual(title, "Draft Conversion Practices Bill (Joint Committee): oral evidence from Mary-Ann Stephenson "
                                "and Bridget Phillipson")
        many = [{"name": n, "words": w} for n, w in (("A", 9), ("B", 8), ("C", 7), ("D", 6))]
        self.assertTrue(ep.title_of("X Committee", many).endswith("from A, B, C and others"))

    def test_house_of_a_committee(self):
        self.assertEqual(ep.house_of({"name": "Draft Conversion Practices Bill (Joint Committee)", "house": ""}), "Joint")
        self.assertEqual(ep.house_of({"name": "Constitution Committee", "house": "Lords"}), "Lords")
        self.assertEqual(ep.house_of({"name": "Women and Equalities Committee", "house": "Commons"}), "Commons")

    def test_matching_reads_the_committee_name(self):
        other = dict(SESSION, id=1, committees=[{"name": "Public Accounts Committee", "house": "Commons"}])
        got = ep.matching([SESSION, other], "Draft Conversion Practices Bill (Joint Committee)")
        self.assertEqual([s["id"] for s in got], [18497])


class Write(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def build(self):
        folder = os.path.join(self.tmp.name, "2026-12-14-draft-conversion-practices-bill")
        people = {"bridget phillipson": ("4061", "Lab", "Houghton and Sunderland South"),
                  "baroness browning": ("3536", "Con", "Life peer")}
        state = ep.write(folder, SESSION, transcript(), people, [4], [re.compile(r"\bparents?\b", re.I), re.compile(r"\bconversion\b", re.I)],
                         guid="b0d93b02-e244-4625-957f-0f7b88cb1c07",
                         log=[(1797265101.0, "Subject: Draft Conversion Practices Bill"),
                              (1797265102.0, "Witness(es): Dr Mary-Ann Stephenson, Chair, EHRC"),
                              (1797268766.0, "Witness(es): Rt Hon Bridget Phillipson MP, Minister for Women and Equalities")])
        return folder, state

    def test_pack_files_and_meta(self):
        folder, state = self.build()
        for f in ("pack.json", "roundup.md", "quotes.md", "checklist.md", "speeches.md", "shotlist.csv", "README.md"):
            self.assertTrue(os.path.exists(os.path.join(folder, f)), f)
        self.assertEqual(state["kind"], "evidence")
        self.assertEqual(state["house"], "Joint")
        self.assertEqual(state["record_url"], "https://committees.parliament.uk/oralevidence/18497/html/")
        roles = {s["name"]: s["role"] for s in state["speakers"]}
        self.assertEqual(roles["Bridget Phillipson"], "witness")
        self.assertEqual(roles["Alex Barros-Curtis"], "chair")
        keys = {s["name"]: s["key"] for s in state["speakers"]}
        self.assertEqual(keys["Bridget Phillipson"], "4061")       # a minister's record shows on the page
        checklist = open(os.path.join(folder, "checklist.md")).read()
        self.assertIn("### speaker: 4061", checklist)
        self.assertIn("### speaker: 3536", checklist)
        self.assertNotIn("Stephenson,", checklist)                  # witnesses outside Parliament are not scored
        self.assertIn("prosecution", open(os.path.join(folder, "quotes.md")).read())

    def test_library_and_page_read_it(self):
        folder, _state = self.build()
        row = debate_packs.pack(folder, names={4: "Conversion practices"})
        self.assertEqual(row["speakers"], 5)
        self.assertEqual(row["place"], "Joint · Draft Conversion Practices Bill (Joint Committee)")
        self.assertIn("Quotes", row["parts"])
        page = debate_packs.page(folder, names={4: "Conversion practices"})
        self.assertIn("Transcript ↗", page)
        self.assertIn("committees.parliament.uk/oralevidence/18497", page)
        bar = page.split('<div class="pk-meta">', 1)[1].split("</div>", 1)[0]
        self.assertNotIn("Hansard", bar)

    def test_a_rebuild_keeps_answers(self):
        folder, _ = self.build()
        path = os.path.join(folder, "checklist.md")
        text = open(path).read().replace("### speaker: 4061\n", "### speaker: 4061\n", 1)
        text = text.replace("ONSIDE: ", "ONSIDE: no", 1)
        open(path, "w").write(text)
        self.build()
        self.assertIn("ONSIDE: no", open(path).read())


class PackWatch(unittest.TestCase):
    def test_kind_and_floor(self):
        self.assertEqual(pw.kind({"house": "Joint", "term": "x", "note": ""}), "evidence")
        self.assertEqual(pw.kind({"house": "Commons", "term": "x", "note": "auto: Oral evidence; y"}), "evidence")
        self.assertEqual(pw.kind({"house": "Commons", "term": "x", "note": "auto: Westminster Hall debate"}), "hansard")
        self.assertEqual(pw.floor({"note": "auto: Westminster Hall debate; z"}), 4)
        self.assertEqual(pw.floor({"note": "auto: Urgent question; z"}), 4)
        self.assertEqual(pw.floor({"note": "x", "min_speakers": 8}), 8)
        self.assertEqual(pw.floor({"note": "auto: Legislation"}), pw.DEFAULT_FLOOR)

    def test_names(self):
        self.assertTrue(pw.names("Health Bill - committee stage (day 9)", "Health Bill"))
        self.assertTrue(pw.names("Courts and Tribunals Bill – report stage", "Courts and Tribunals Bill"))
        self.assertTrue(pw.names("Hospice Funding Bill: Second Reading", "Hospice Funding Bill"))
        self.assertTrue(pw.names("Immigration and Asylum Bill", "Immigration and Asylum Bill (Third sitting)"))
        self.assertFalse(pw.names("Health Bill", "Courts and Tribunals Bill"))

    def test_run_builds_what_is_due(self):
        watches = [{"date": "2026-12-14", "house": "Joint", "term": "Draft Conversion Practices Bill (Joint Committee)",
                    "note": "auto: Oral evidence", "area": 4},
                   {"date": "2026-12-15", "house": "Commons", "term": "Freedom of religion or belief for children",
                    "note": "auto: Westminster Hall debate", "area": 8},
                   {"date": "2026-12-15", "house": "Lords", "term": "Health Bill", "note": "bill", "min_speakers": 8},
                   {"date": "2026-12-15", "house": "Lords", "term": "Health Bill - committee stage (day 9)", "note": "auto"},
                   {"date": "2026-10-01", "house": "Commons", "term": "Too old", "note": ""}]
        sections = {("2026-12-15", "Commons"): [("Freedom of religion or belief for children and young people", "WH", "FORB")],
                    ("2026-12-15", "Lords"): [("Health Bill", "Lords", "HB"), ("Courts Bill", "Lords", "CB")]}
        sizes = {"FORB": 5, "HB": 20}
        built, asked = [], []
        with tempfile.TemporaryDirectory() as root, \
                mock.patch.object(pw.dp, "_find_debate_once", lambda c, d, t, h: sections.get((d, h), [])), \
                mock.patch.object(pw.dp, "fetch_debate", lambda c, e: e), \
                mock.patch.object(pw.dp, "contributions", lambda p, d: p), \
                mock.patch.object(pw.dp, "speakers", lambda rows: list(range(sizes[rows]))):
            done = pw.run(watches, None, today=datetime.date(2026, 12, 17), root=root, log=lambda *a: None,
                          build=lambda d, e, h, log=None: built.append((d, e, h)) or "data/packs/x",
                          evidence=lambda w: asked.append(w["term"]) or ["f"])
        self.assertEqual(asked, ["Draft Conversion Practices Bill (Joint Committee)"])
        self.assertEqual(built, [("2026-12-15", "FORB", "Commons"), ("2026-12-15", "HB", "Lords")])   # once, not twice
        self.assertEqual(len(done), 3)

    def test_a_small_debate_waits(self):
        w = [{"date": "2026-12-16", "house": "Commons", "term": "Surrogacy", "note": "auto: Debate"}]
        with tempfile.TemporaryDirectory() as root, \
                mock.patch.object(pw.dp, "_find_debate_once", lambda c, d, t, h: [("Surrogacy", "s", "S")]), \
                mock.patch.object(pw.dp, "fetch_debate", lambda c, e: e), \
                mock.patch.object(pw.dp, "contributions", lambda p, d: p), \
                mock.patch.object(pw.dp, "speakers", lambda rows: [1, 2]):
            done = pw.run(w, None, today=datetime.date(2026, 12, 17), root=root, log=lambda *a: None,
                          build=lambda *a, **k: self.fail("built"))
        self.assertIn("under 6", done[0][1])

    def test_has_pack(self):
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(os.path.join(root, "2026-12-14-draft"))
            json.dump({"kind": "evidence", "committee": "Draft Conversion Practices Bill (Joint Committee)", "title": "t"},
                      open(os.path.join(root, "2026-12-14-draft", "pack.json"), "w"))
            self.assertTrue(pw.has_pack(root, {"date": "2026-12-14", "house": "Joint",
                                               "term": "Draft Conversion Practices Bill (Joint Committee)", "note": ""}))
            self.assertFalse(pw.has_pack(root, {"date": "2026-12-15", "house": "Joint", "term": "Draft Conversion", "note": ""}))


class Flagging(unittest.TestCase):
    def test_statements_and_urgent_questions_are_flagged(self):
        rows = [("2026-12-20", "Commons", "Urgent question: Puberty blockers trial", [3], ["puberty blockers"], "Urgent question"),
                ("2026-12-20", "Commons", "Statement: Conversion practices", [4], ["conversion"], "Ministerial statement"),
                ("2026-12-20", "Commons", "Oral questions: Health", [3], ["health"], "Oral questions")]
        watches, written = debatewatch.auto_flag([], rows, today="2026-12-17")
        self.assertEqual([w[2] for w in written], ["Urgent question: Puberty blockers trial", "Statement: Conversion practices"])


class Catalogue(unittest.TestCase):
    def test_entry_keeps_only_the_kept_shapes(self):
        clip = {"id": "c1", "start": 1797268000.0, "seconds": 65, "member": {"name": "Bridget Phillipson", "party": "Labour"},
                "passage": "parents would face the risk of prosecution", "quote": "q", "link": "https://parliamentlive.tv/x",
                "site": {k: lw.site_path("2026-12-16", "arc-b0d93b02", "c1", k) for k in lw.FORMAT_KEYS + ("srt",)}}
        e = lw.catalogue_entry("2026-12-16", "arc-b0d93b02", clip, "Joint committee", "Joint")
        self.assertEqual(sorted(e["files"]), ["landscape", "portrait", "srt"])
        self.assertEqual(e["page"], "/debate-packs/clips.html?date=2026-12-16#c1")
        self.assertEqual(e["name"], "Bridget Phillipson")
        self.assertIsNone(lw.catalogue_entry("2026-12-16", "s", {"id": "x", "files": {"seconds": 3}}))

    def test_add_replaces_and_orders(self):
        a = {"id": "a", "date": "2026-12-14", "at": "1"}
        b = {"id": "b", "date": "2026-12-16", "at": "1"}
        out = lw.catalogue_add(lw.catalogue_add([], a), b)
        self.assertEqual([x["id"] for x in out], ["b", "a"])
        out = lw.catalogue_add(out, dict(a, title="new"))
        self.assertEqual(len(out), 2)
        self.assertEqual(out[1]["title"], "new")

    def test_clip_page_is_never_today(self):
        url = lw.clip_page("https://site/", "2026-12-16", "c1")
        self.assertEqual(url, "https://site/debate-packs/clips.html?date=2026-12-16#c1")
        self.assertNotIn("today.html", url)

    def test_clips_page(self):
        page = debate_packs.clips_page()
        self.assertIn("/api/live?clips=1", page)
        self.assertIn('id="cl"', page)
        with tempfile.TemporaryDirectory() as site:
            rel = debate_packs.write_clips_page(site)
            self.assertTrue(os.path.exists(os.path.join(site, rel)))


class ComingUp(unittest.TestCase):
    def test_committee_sessions_without_private_meetings(self):
        with tempfile.TemporaryDirectory() as site:
            os.makedirs(os.path.join(site, "tracker"))
            items = [{"type": "event", "date": "2026-12-14", "title": "4.00pm, Joint Oral evidence. Draft Conversion Practices Bill (Joint Committee)",
                      "where": "Joint, Select & Joint Committees", "areas": ["Conversion practices"], "facts": [], "id": "a"},
                     {"type": "event", "date": "2026-12-15", "title": "4.00pm, Joint Private Meeting. Draft Conversion Practices Bill (Joint Committee)",
                      "where": "Joint, Select & Joint Committees", "areas": ["Conversion practices"], "facts": [], "id": "b"}]
            with open(os.path.join(site, "tracker", "index.html"), "w") as handle:
                handle.write("<script>const DATA = " + json.dumps({"items": items}) + ";\n</script>")
            up = debate_packs.upcoming(site, datetime.date(2026, 12, 10))
        self.assertEqual([(g["title"], g["dates"], g["house"]) for g in up],
                         [("Draft Conversion Practices Bill (Joint Committee)", ["2026-12-14"], "Joint")])


if __name__ == "__main__":
    unittest.main()
