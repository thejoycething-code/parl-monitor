"""src/mcp_profiles.py: the MCP's Markdown profile from a Politician Profiles person."""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import mcp_profiles  # noqa: E402

PERSON = {
    "key": "5131", "name": "Jack Abbott", "party": "Labour (Co-op)", "seat": "Ipswich",
    "votes": [
        {"d": "2025-06-13", "bill": "Terminally Ill Adults (End of Life) Bill", "stage": "New Clause 2",
         "word": "Aye", "party": "Labour", "v": "good", "auto": False, "reb": True, "u": "https://x/2053", "a": [3]},
        {"d": "2013-07-08", "bill": "Marriage | Bill", "stage": "Division", "word": "No", "party": "Labour",
         "v": "bad", "auto": True, "reb": False, "u": None, "a": [6]},
    ],
    "good": 1, "bad": 1, "rebels": 1, "auto": True,
    "facts": {"since": "4 Jul 2024", "com": ["Sporting Events Bill"], "int": [6, "https://reg"],
              "served": [["2024-07-04", None, "Ipswich"]], "ct": {"email": "private@x"}},
    "chips": [["Abortion", "--"]],
    "events": {"debate": [["2026-04-29", "Spoke: Conversion Practices", "https://h"]], "pq": [], "edm": []},
    "said": [], "bio": {"summary": {"text": "A politician."}, "wiki": "https://w"}, "whip": {"defied": []},
}
CHAMBER = {"slug": "mps", "label": "MPs", "title": "Member of Parliament"}


class RenderTests(unittest.TestCase):
    def test_profile_holds_the_record_and_labels_drafts(self):
        md = mcp_profiles.render(PERSON, CHAMBER, "2026-11-13")
        self.assertTrue(md.startswith("# Jack Abbott\n"))
        self.assertIn("Member of Parliament, Labour (Co-op), Ipswich.", md)
        self.assertIn("- Abortion: --", md)
        self.assertIn("with us; against their party's majority", md)
        self.assertIn("against us (AUTOMATIC)", md)
        self.assertIn("Marriage / Bill", md)            # a pipe never breaks the table
        self.assertIn("Spoke: Conversion Practices", md)
        self.assertIn("drafts while the scoring is reworked", md)
        self.assertNotIn("private@x", md)               # no contact details

    def test_file_names_are_safe(self):
        self.assertEqual(mcp_profiles.file_name("tds", "Tom-Brabazon.D.2024-11-29"),
                         "tds-Tom-Brabazon.D.2024-11-29.md")
        self.assertEqual(mcp_profiles.file_name("x", "a/b c"), "x-a-b-c.md")

    def test_write_replaces_a_country_folder_whole(self):
        out = tempfile.mkdtemp()
        os.makedirs(os.path.join(out, "uk"))
        open(os.path.join(out, "uk", "stale.md"), "w").close()
        orig = mcp_profiles.gather
        mcp_profiles.gather = lambda conn, today, site: {"uk": [(CHAMBER, [PERSON])]}
        try:
            done = mcp_profiles.write(out, None, "2026-11-13", None, log=lambda *_: None)
        finally:
            mcp_profiles.gather = orig
        self.assertEqual(done, {"uk": 1})
        self.assertEqual(sorted(os.listdir(os.path.join(out, "uk"))), ["index.md", "mps-5131.md"])


if __name__ == "__main__":
    unittest.main()
