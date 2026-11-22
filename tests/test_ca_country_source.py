"""Canada through the shared country tools (22 October 2026): src/ca_country_source.py,
campaign targets and outcomes (src/country_campaign.py) and words since the last
vote (src/country_since_vote.py) for "ca". No network."""

import os
import sqlite3
import sys
import tempfile
import unittest

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

from src import ca_country_source as cas  # noqa: E402
from src import country5ca  # noqa: E402
from src import country_campaign as camp  # noqa: E402
from src import country_since_vote as sv  # noqa: E402
from test_ca_5ca import DIVISIONS, ENTRIES, store  # noqa: E402


def config_with(entries=ENTRIES):
    d = tempfile.mkdtemp()
    with open(os.path.join(d, "ca_stance.yaml"), "w", encoding="utf-8") as h:
        yaml.safe_dump({"divisions": list(entries.values()),
                        "bills": []}, h)
    return d


class SourceTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        self.cfg = config_with()

    def test_canada_is_not_in_the_drafting_registry(self):
        # country5ca drafts and rewrites <cc>_stance.yaml every Sunday; Canada's is signed by hand.
        self.assertNotIn("ca", country5ca.SPECS)

    def test_load_gives_each_entry_its_chamber_and_the_stores_areas(self):
        divs, bills, _ = cas.load(self.cfg, self.conn)
        e = divs["commons-44-1-423"]
        self.assertEqual(e["chamber"], "commons")
        self.assertEqual(e["areas"], [2])
        self.assertEqual(bills, {})

    def test_positions_and_sides(self):
        ps = {p["member_id"]: p for p in cas.positions(self.conn, "commons-44-1-900")}
        self.assertEqual(ps["1"]["name"], "Ally Member")
        self.assertEqual((cas.side("Yea"), cas.side("Nay"), cas.side("Abstention"), cas.side("Paired")),
                         ("yea", "nay", "abstain", None))

    def test_roster_has_both_chambers_shape(self):
        rows = {r["member_id"]: r for r in cas.roster_rows(self.conn)}
        self.assertEqual(rows["2"]["chamber"], "commons")


class CampaignTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        self.cfg = config_with()
        self.base = tempfile.mkdtemp()

    def test_canada_is_a_campaign_country(self):
        self.assertIn("ca", camp.COUNTRIES)
        self.assertEqual(camp.spec_of("ca").name, "Canada")

    def test_open_targets_outcome_and_score(self):
        c = camp.open_campaign(self.conn, "ca", 2, "ca-maid-test", config_dir=self.cfg,
                               base=self.base, today="2026-10-22")
        self.assertEqual((c["chamber"], c["state"]), ("commons", "placed"))
        self.assertEqual(c["readings"]["unconfirmed"], 0)
        cols = {r["member_id"]: r["column"] for r in c["snapshot"]}
        self.assertEqual(cols["1"], "++")
        self.assertEqual(cols["2"], "--")
        out = camp.record_outcome(c, self.conn, "commons-44-1-900", "yes", by="Test",
                                  config_dir=self.cfg, today="2026-10-22", base=self.base)
        self.assertEqual(out["basis"], "matches the confirmed reading")
        self.assertEqual(out["reading"], "CONFIRMED (signed in the stance file)")
        with self.assertRaises(ValueError):          # the signed reading says Yea is our side
            camp.record_outcome(c, self.conn, "commons-44-1-900", "no", by="Test",
                                config_dir=self.cfg, base=self.base)
        result = camp.score(c, self.conn)
        by_id = {r["member_id"]: r for r in result["rows"]}
        self.assertIn("1", by_id)
        self.assertIn("2", by_id)

    def test_a_signed_procedural_entry_is_not_waiting(self):
        entries = dict(ENTRIES)
        entries["commons-44-1-646"] = {"key": "commons-44-1-646", "placeable": False,
                                       "reason": "Procedure, not substance."}
        cfg = config_with(entries)
        ready = camp.readiness(camp.area_entries("ca", "commons", 2, cfg, self.conn))
        self.assertEqual(ready["unconfirmed"], 0)
        self.assertEqual(camp.reading_status(entries["commons-44-1-646"]), "procedural (confirmed)")


SPEECHES = [
    # speech_id, date, speaker as printed, person_id, areas, excerpt, sitting_key
    ("s1", "2024-01-10", "Ally Member (Riding One, CPC)", "1", "[2]", "before the vote", "44-1-250"),
    ("s2", "2025-03-01", "Ally Member (Riding One, CPC)", "1", "[2]", "MAID must expand", "44-1-300"),
    ("s3", "2025-04-01", "Hon. Opponent Member (Minister of Health, Lib.)", "2", "[2]",
     "protect the vulnerable", "44-1-310"),
    ("s4", "2025-05-01", "Missed Member", None, "[2, 11]", "words on two areas", "44-1-320"),
    ("s5", "2025-05-02", "Silent Member", "5", "[2]", "no vote of mine", "44-1-321"),
    ("s6", "2025-05-03", "Some hon. members", None, "[2]", "Hear, hear!", "44-1-322"),
    ("s7", "2025-05-04", "Ally Member", "1", "[]", "off our ground", "44-1-323"),
]


def speech_store(divisions=None):
    conn = store() if divisions is None else store(divisions)
    for sid, date, speaker, pid, areas, text, sitting in SPEECHES:
        conn.execute("INSERT INTO ca_speeches (speech_id, sitting_key, date, speaker, person_id, "
                     "areas, excerpt, subject) VALUES (?,?,?,?,?,?,?,?)",
                     (sid, sitting, date, speaker, pid, areas, text, "Medical Assistance in Dying"))
    conn.commit()
    return conn


class SinceVoteTests(unittest.TestCase):
    def setUp(self):
        self.conn = speech_store()
        self.cfg = config_with()

    def rows(self, **kw):
        got = sv.gather(self.conn, "ca", config_dir=self.cfg, **kw)
        return got, {r["member_id"]: r for r in got["areas"].get(2, [])}

    def test_canada_is_a_since_vote_country_outside_the_registry(self):
        self.assertIn("ca", sv.COUNTRIES)
        self.assertNotIn("ca", country5ca.SPECS)

    def test_vote_kinds_from_the_subject(self):
        cases = {
            "2nd reading of Bill C-218, An Act (medical assistance in dying)": "final",
            "3rd reading and adoption of Bill C-16, An Act": "final",
            "Concurrence at report stage of Bill C-9, An Act": "final",
            "Opposition Motion (Freedom of Conscience)": "final",
            "Motion respecting Senate amendments to Bill C-7, An Act": "final",
            "Motion respecting Senate amendments to Bill C-7, An Act (amendment)": "amendment",
            "Bill C-14, An Act (medical assistance in dying) (report stage amendment)": "amendment",
            "Combatting Hate Act \u2013 C-9 \u2013 Third Reading \u2013 Amendment (Sen. Martin)": "amendment",
            "Combatting Hate Act \u2013 C-9 \u2013 Third Reading": "final",
            "Bill C-11, An Act (hoist amendment)": "reject",
            "2nd reading of Bill C-62, No. 2 (reasoned amendment)": "reject",
            "Time allocation for Bill C-9, An Act": "procedural",
            "Motion for closure": "procedural",
            "Government Business No. 34 (Proceedings on Bill C-62) (amendment)": "procedural",
            "C-16 \u2013 Third Reading \u2013 Amendment (Sen. Plett) \u2013 Adjournment of Debate": "procedural",
            "3rd reading and adoption of Bill, (previous question)": "procedural",
        }
        for subject, kind in cases.items():
            self.assertEqual(cas.subject_kind(subject)[0], kind, subject)

    def test_qualifying_leaves_out_unplaceable_unfetched_and_off_ground(self):
        divs = list(DIVISIONS) + [
            ("commons-44-1-950", "2024-07-01T18:00:00", "Time allocation for Bill C-1", "[2]"),
            ("commons-44-1-951", "2024-07-02T18:00:00", "2nd reading of Bill C-2", "[]")]
        conn = store(divs)
        conn.execute("UPDATE ca_divisions SET positions_fetched=0 WHERE division_key='commons-44-1-423'")
        entries = dict(ENTRIES)
        entries["commons-44-1-646"] = {"key": "commons-44-1-646", "placeable": False,
                                       "reason": "Procedure, not substance."}
        keys = [r["key"] for r in cas.qualifying(conn, entries)]
        self.assertEqual(keys, ["commons-44-1-900", "commons-44-1-950"])
        self.assertEqual([r["key"] for r in sv.area_divisions(conn, "ca", config_dir=config_with(entries))],
                         ["commons-44-1-900"], "procedure is never a last vote")

    def test_words_since_a_confirmed_vote_await_a_read(self):
        got, rows = self.rows()
        ally = rows["1"]
        self.assertEqual(ally["vote"]["key"], "commons-44-1-900")
        self.assertEqual([s["speech_id"] for s in ally["speeches"]], ["s2"], "s1 predates the vote")
        self.assertEqual(ally["state"], sv.NOT_READ)
        self.assertEqual(ally["reading"]["by"], sv.CA_SIGNED)
        self.assertIn("3", rows, "matched by name without a person id")
        self.assertEqual(rows["3"]["vote"]["key"], "commons-44-1-646")
        self.assertNotIn("5", rows)
        self.assertEqual(got["no_vote"], {2: 1})
        self.assertEqual(got["unmatched"], 1)
        self.assertEqual(got["government"], 0, "a Canadian minister is an MP who votes")
        self.assertIn("2", rows)

    def test_drift_only_after_a_named_read(self):
        reads = {sv.read_key(2, "1", "2025-03-01"): "against",
                 sv.read_key(2, "2", "2025-04-01"): "with"}
        _, rows = self.rows(reads=reads, read_by="Test reader")
        self.assertEqual(rows["1"]["state"], sv.AWAY)
        self.assertEqual(rows["2"]["state"], sv.OUR_WAY)

    def test_a_draft_reading_names_no_drift(self):
        cfg = config_with({k: dict(v, draft=True) for k, v in ENTRIES.items()})
        got = sv.gather(self.conn, "ca", config_dir=cfg,
                        reads={sv.read_key(2, "1", "2025-03-01"): "against"}, read_by="Test")
        states = {r["state"] for r in got["areas"][2]}
        self.assertEqual(states, {sv.AWAITING})

    def test_render_queue_and_cli(self):
        got = sv.gather(self.conn, "ca", config_dir=self.cfg)
        text = sv.render(got, "2026-10-22")
        self.assertIn("# Words since the last vote: Canada (ca), 2026-10-22", text)
        self.assertIn("confirmed by the signed stance file", text)
        self.assertIn("https://www.ourcommons.ca/DocumentViewer/en/44-1/house/sitting-300/hansard", text)
        q, n = sv.queue_text(got)
        self.assertEqual(n, 3)
        self.assertIn(sv.read_key(2, "1", "2025-03-01"), q)
        path = os.path.join(tempfile.mkdtemp(), "store.db")
        disk = sqlite3.connect(path)
        self.conn.backup(disk)
        disk.close()
        out = os.path.join(tempfile.mkdtemp(), "ca.md")
        from tools import country_since_vote as cli
        self.assertEqual(cli.main(["--cc", "ca", "--area", "2", "--db", path, "--config-dir", self.cfg,
                                   "--out", out, "--date", "2026-10-22"], log=lambda *a: None), 0)
        with open(out, encoding="utf-8") as h:
            self.assertIn("## Area 2", h.read())


if __name__ == "__main__":
    unittest.main()


class ClipLinkTests(unittest.TestCase):
    """Speech clips for Canada (22 October 2026): a manual source. The tool
    writes where a person watches and downloads each speech, never fetches."""

    def test_watch_links(self):
        floor = {"speech_id": "13623997", "sitting_key": "45-1-147", "chamber": None, "forum": None}
        self.assertEqual(cas.watch_url(floor),
                         "https://www.ourcommons.ca/DocumentViewer/en/45-1/house/sitting-147/hansard#Int-13623997")
        cmte = {"speech_id": "cmte-451-JUST-36-1", "sitting_key": "45-1-JUST-36", "chamber": "commons",
                "forum": "committee"}
        self.assertEqual(cas.watch_url(cmte, site_meeting_id="13594685"),
                         "https://www.ourcommons.ca/embed/en/m/13594685?ml=en&vt=watch")
        self.assertIsNone(cas.watch_url(cmte))
        sen = {"speech_id": "sen-451-092-93", "sitting_key": "451/092db", "chamber": "senate", "forum": "floor"}
        self.assertEqual(cas.watch_url(sen, senate_url="https://sencanada.ca/x"), "https://sencanada.ca/x")

    def test_canada_is_a_manual_clip_source_that_never_fetches(self):
        from src import country_clips as cc
        sources = cc.load_sources()
        self.assertEqual(sources["ca"]["status"], "manual")
        with self.assertRaises(cc.ClipRefused):
            cc.gate(sources, "ca")                       # no --video: nothing is fetched
        self.assertIsNone(cc.gate(sources, "ca", video="/tmp/speech.mp4"))

    def test_the_sequence_carries_the_watch_line_and_still_parses(self):
        from src import country_clips as cc
        c = {"speaker": "Cheryl Gallant", "speech_id": "13623997", "party": "Conservative",
             "passage": "The petitioners are raising the alarm.", "watch": "https://example/h#Int-1",
             "time": "16:10"}
        md = cc.sequence_md("ca", [c], 4, "MAID petitions", "2026-10-07")
        self.assertIn("watch: https://example/h#Int-1  (about 16:10", md)
        parsed = cc.parse_sequence(md)
        self.assertEqual((parsed[0]["speech"], parsed[0]["passage"]),
                         ("13623997", "The petitioners are raising the alarm."))
