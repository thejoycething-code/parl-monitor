"""Said versus voted (src/on_record.py; Chris, 22 November 2026: "Do A and B")."""

import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, on_record  # noqa: E402


def store():
    conn = sqlite3.connect(":memory:")
    conn.executescript("""
    CREATE TABLE mp_events (member_id INTEGER, date TEXT, kind TEXT, ref TEXT, line TEXT, areas TEXT, excerpt TEXT);
    CREATE TABLE stance (ref TEXT PRIMARY KEY, stance INTEGER, why TEXT, model TEXT, scored_at TEXT);
    """)
    conn.execute(db.MEMBER_POSTS_SQL)
    rows = [
        # member 1 speaks with us on the hospice bill, then votes against it
        (1, "2026-09-01", "debate", "h:1", "Spoke: Hospice Funding Bill", "[2]", 2),
        (1, "2026-09-11", "vote", "div:1:no", "Voted No: Hospice Funding Bill: Second Reading", "[2]", -2),
        # member 1 also asks about blasphemy (area 7) and votes on an unrelated area-7 bill: no shared subject
        (1, "2026-03-01", "pq", "pq:9", "Religion: Blasphemy (re: blasphemy laws)", "[7]", 1),
        (1, "2026-03-20", "vote", "div:2:aye", "Voted Aye: Lobbying Transparency Bill: Second Reading", "[7]", -1),
        # member 2 is consistent
        (2, "2026-09-01", "debate", "h:2", "Spoke: Hospice Funding Bill", "[2]", 1),
        (2, "2026-09-11", "vote", "div:1:aye", "Voted Aye: Hospice Funding Bill: Second Reading", "[2]", 1),
        # member 3: migration is never campaigned, so never paired
        (3, "2026-07-01", "debate", "h:3", "Spoke: Immigration and Asylum Bill", "[11]", 2),
        (3, "2026-07-01", "vote", "div:3:no", "Voted No: Immigration and Asylum Bill: Second Reading", "[11]", -2),
        # member 4: a neutral reading never pairs; a vote out of the window never pairs
        (4, "2026-09-01", "debate", "h:4", "Spoke: Hospice Funding Bill", "[2]", 0),
        (4, "2024-01-01", "vote", "div:9:no", "Voted No: Hospice Funding Bill: Second Reading", "[2]", -2),
    ]
    for mid, d, kind, ref, line, areas, st in rows:
        conn.execute("INSERT INTO mp_events VALUES (?, ?, ?, ?, ?, ?, NULL)", (mid, d, kind, ref, line, areas))
        conn.execute("INSERT OR REPLACE INTO stance VALUES (?, ?, '', 'test', '')", (ref, st))
    conn.execute("INSERT INTO mp_events VALUES (4, '2026-09-02', 'debate', 'h:5', 'Spoke: Hospice Funding Bill', "
                 "'[2]', NULL)")
    conn.execute("INSERT INTO stance VALUES ('h:5', 2, '', 'test', '')")
    # a post from member 2 against us on the hospice bill, a week after voting with us
    conn.execute("INSERT INTO member_posts (url, member_id, platform, posted, text, areas, stance, source, first_seen) "
                 "VALUES ('https://bsky.app/profile/x/post/1', 2, 'Bluesky', '2026-09-18', "
                 "'The Hospice Funding Bill is a mistake and I regret backing it', '[2]', -2, 'bluesky', '2026-09-18')")
    return conn


class OnRecordTests(unittest.TestCase):
    def setUp(self):
        self.found = on_record.contradictions(store())

    def test_said_with_voted_against_on_the_same_subject(self):
        recs = self.found[1]
        self.assertEqual(len(recs), 1)
        self.assertEqual(recs[0]["kind"], "said_with_voted_against")
        self.assertEqual(recs[0]["vote"]["ref"], "div:1:no")

    def test_same_area_is_not_the_same_subject(self):
        self.assertNotIn("pq:9", [r["word"]["ref"] for r in self.found[1]])

    def test_a_post_pairs_and_names_its_platform(self):
        recs = self.found[2]
        self.assertEqual([r["kind"] for r in recs], ["said_against_voted_with"])
        self.assertEqual(on_record.word_label(recs[0]["word"]), "Post on Bluesky")

    def test_migration_never_and_window_respected(self):
        self.assertNotIn(3, self.found)
        self.assertNotIn(4, self.found)

    def test_lines_house_style(self):
        text = "\n".join(on_record.lines(self.found[1]))
        self.assertIn("Said with us, voted against", text)
        self.assertNotIn("—", text)


if __name__ == "__main__":
    unittest.main()


class HandPostTests(unittest.TestCase):
    """tools/member_posts.py: a campaigner's post, from the committed file."""

    def setUp(self):
        import importlib.util
        import tempfile
        spec = importlib.util.spec_from_file_location("member_posts", os.path.join(ROOT, "tools", "member_posts.py"))
        self.mp = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.mp)
        from src import filter as filt
        self.tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
        self.wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
        self.path = os.path.join(tempfile.mkdtemp(), "posts.yaml")

    def test_entry_takes_area_from_the_text_and_platform_from_the_link(self):
        e = self.mp.make_entry(1, "https://x.com/someone/status/1", "2026-09-05", "against",
                               "I back the assisted dying bill all the way", tax=self.tax, wl=self.wl)
        self.assertEqual(e["platform"], "X")
        self.assertIn(2, e["areas"])

    def test_refusals(self):
        with self.assertRaises(ValueError):
            self.mp.make_entry(1, "https://example.com/x", "2026-09-05", "with", "assisted dying", tax=self.tax, wl=self.wl)
        with self.assertRaises(ValueError):
            self.mp.make_entry(1, "https://x.com/a/status/1", "2026-09-05", "with", "Lovely weather", tax=self.tax, wl=self.wl)

    def test_a_hand_post_pairs_with_a_vote(self):
        conn = store()
        e = self.mp.make_entry(1, "https://www.facebook.com/mp/posts/9", "2026-09-20", "with",
                               "Proud to support the Hospice Funding Bill and our local hospices", areas=[2],
                               tax=self.tax, wl=self.wl)
        self.mp.save([e], self.path)
        conn.execute("DELETE FROM mp_events WHERE ref = 'h:1'")
        found = on_record.contradictions(conn, posts_path=self.path)
        self.assertEqual(found[1][0]["vote"]["ref"], "div:1:no")
        self.assertEqual(on_record.word_label(found[1][0]["word"]), "Post on Facebook")
        self.assertEqual(on_record.contradictions(conn, posts_path=self.path + ".none").get(1), None)
