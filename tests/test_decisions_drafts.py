"""The draft decisions logs of 23 October 2026 (config/decisions-<cc>.yaml).

Chris, 23 October 2026: "Draft the decisions logs for me." Claude drafted a
log for every edition other than the UK (config/decisions.yaml) and Canada
(config/decisions-ca.yaml, confirmed 22 October), on Canada's schema plus the
review keys (options, recommended, reason, source), and appended Germany's
new questions to its live log as `draft: true` entries. Each file loads
through src/decisions.py, every entry has the required fields, a draft is
never labelled confirmed, the country home shows the card with a draft
label, and an edition's block never presents a draft as a decision needed.
No network.
"""

import datetime
import os
import re
import sys
import tempfile
import unittest

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import country_home as ch  # noqa: E402
from src import decisions, home_page  # noqa: E402

DRAFTS = ("eu", "ie", "us", "au", "fr", "es", "it", "pt", "nl", "be", "at", "ch",
          "pl", "sk", "hr", "hu", "br", "ar", "mx", "latam")
HEADER = "# DRAFT for Chris's review, 23 October 2026 — nothing here is confirmed"
BASE = {"id", "decision", "about", "owner", "decide_by", "opened", "status"}
KEYS = BASE | {"decided_on", "outcome"} | set(decisions.DRAFT_KEYS)
TODAY = datetime.date(2026, 10, 26)
REVIEW = os.path.join(ROOT, "docs", "decisions-review-2026-10-23.md")
ANSWERED = datetime.date(2026, 10, 28)


def _path(cc):
    return os.path.join(ROOT, "config", "decisions-{0}.yaml".format(cc))


def _date(v):
    return v if isinstance(v, datetime.date) else datetime.date.fromisoformat(str(v))


def _later(d):
    """A decision recorded after the 23 October draft and its 28 October answers."""
    return d.get("draft") is False and _date(d["opened"]) > ANSWERED


def _check_entry(test, cc, d):
    test.assertTrue(set(d) <= KEYS, (cc, d["id"], set(d) - KEYS))
    for k in BASE | {"source"}:
        test.assertIn(k, d, (cc, d["id"], k))
    test.assertRegex(d["id"], r"^[a-z0-9][a-z0-9-]*$", cc)
    test.assertTrue(d["decision"].strip().endswith("?"), (cc, d["id"]))
    test.assertGreaterEqual(len(d["about"]), 4, (cc, d["id"]))
    test.assertTrue(d["source"].strip(), (cc, d["id"]))
    test.assertIn(d["owner"], ("Christopher", None), (cc, d["id"]))
    test.assertIsNone(d["decide_by"], (cc, d["id"]))          # the record sets none
    opened = _date(d["opened"])
    if not _later(d):
        test.assertLessEqual(opened, datetime.date(2026, 10, 23), (cc, d["id"]))
    test.assertIn(d["status"], ("open", "decided"), (cc, d["id"]))
    if d["status"] == "open":
        test.assertNotIn("decided_on", d, (cc, d["id"]))
        test.assertNotIn("outcome", d, (cc, d["id"]))
        test.assertIsInstance(d.get("options"), list, (cc, d["id"]))
        test.assertGreaterEqual(len(d["options"]), 2, (cc, d["id"]))
        test.assertTrue(d.get("recommended"), (cc, d["id"]))
        test.assertTrue(d.get("reason"), (cc, d["id"]))
    else:
        test.assertEqual(d["owner"], "Christopher", (cc, d["id"]))
        test.assertTrue(d.get("outcome"), (cc, d["id"]))
        test.assertGreaterEqual(_date(d["decided_on"]), opened, (cc, d["id"]))
        # Drafted from the record by 23 October; answered by Chris on the
        # decisions page on 28 October (those carry draft: false).
        # A question opened after the draft (from 23 October) is Chris's own
        # answer as it was given: draft: false, decided that day, his words.
        if _later(d):
            test.assertEqual(_date(d["decided_on"]), opened, (cc, d["id"]))
            test.assertTrue(d["outcome"].startswith("Chris, "), (cc, d["id"]))
            return
        last = ANSWERED if d.get("draft") is False else datetime.date(2026, 10, 23)
        test.assertLessEqual(_date(d["decided_on"]), last, (cc, d["id"]))


class DraftLogTests(unittest.TestCase):

    def test_every_draft_loads_and_every_entry_has_the_fields(self):
        for cc in DRAFTS:
            with self.subTest(cc=cc):
                log = decisions.load(_path(cc))
                self.assertGreater(len(log), 0)
                # Chris answered every open question on 28 October 2026.
                self.assertFalse(any(d["status"] == "open" for d in log))
                with open(_path(cc), encoding="utf-8") as h:
                    raw = yaml.safe_load(h)
                for d in raw["decisions"]:
                    _check_entry(self, cc, d)
                ids = [d["id"] for d in log]
                self.assertEqual(len(ids), len(set(ids)))
                abouts = [d["about"].lower() for d in log]
                self.assertEqual(len(abouts), len(set(abouts)))

    def test_drafts_are_never_labelled_confirmed(self):
        for cc in DRAFTS:
            with self.subTest(cc=cc):
                with open(_path(cc), encoding="utf-8") as h:
                    text = h.read()
                self.assertTrue(text.startswith(HEADER + "\n"))
                self.assertNotIn("CONFIRMED", text)
                self.assertNotRegex(text, r"(?im)^\s*confirmed\s*:")
                cfg = yaml.safe_load(text)
                self.assertIs(cfg["draft"], True)
                self.assertTrue(decisions.meta(_path(cc))["draft"])
                for d in decisions.load(_path(cc)):
                    if _later(d):                     # recorded as Chris gave it, later
                        self.assertTrue(d["outcome"].startswith("Chris, "), d["id"])
                    elif d.get("draft") is False:      # answered by Chris, 28 October
                        self.assertEqual(_date(d["decided_on"]), ANSWERED, d["id"])
                        self.assertIn("decisions page, 28 October 2026", d["outcome"], d["id"])
                    else:
                        self.assertIs(d.get("draft"), True, d["id"])

    def test_a_draft_that_claims_to_be_confirmed_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "decisions-xx.yaml")
            with open(p, "w", encoding="utf-8") as h:
                h.write("draft: true\nconfirmed: true\ndecisions:\n  - id: a\n    decision: Who?\n")
            with self.assertRaises(ValueError):
                decisions.load(p)

    def test_every_edition_has_a_readers_question_defaulting_to_dm_only(self):
        for cc in DRAFTS + ("de",):
            with self.subTest(cc=cc):
                d = next(x for x in decisions.load(_path(cc)) if x["id"] == "edition-readers")
                self.assertIn("DM to Chris alone", d["recommended"])
                self.assertEqual(d["status"], "decided")            # Chris, 28 October 2026
                self.assertIn("DM to me alone", d["outcome"])

    def test_live_logs_are_untouched_in_kind(self):
        """Canada stays confirmed; the UK keeps its own log; Germany's
        existing entries are not drafts, its appended ones are."""
        with open(_path("ca"), encoding="utf-8") as h:
            self.assertTrue(h.read().startswith("# CONFIRMED by Chris 22 October 2026"))
        self.assertFalse(decisions.meta(_path("ca"))["draft"])
        self.assertFalse(os.path.exists(_path("uk")))
        self.assertTrue(os.path.exists(decisions.PATH))
        de = decisions.load(_path("de"))
        self.assertFalse(decisions.meta(_path("de"))["draft"])
        old = {"verify-german-taxonomy", "schedule-document-window-mode", "apply-for-dip-key"}
        self.assertTrue(old <= {d["id"] for d in de})
        for d in de:
            answered = _date(d["decided_on"]) == ANSWERED if d.get("decided_on") else False
            self.assertEqual(bool(d.get("draft")), d["id"] not in old and not answered, d["id"])
        with open(_path("de"), encoding="utf-8") as h:
            raw = yaml.safe_load(h)
        for d in raw["decisions"]:
            if d.get("draft"):
                _check_entry(self, "de", d)


class RenderTests(unittest.TestCase):

    def test_country_home_card_is_labelled_draft(self):
        for cc in DRAFTS:
            with self.subTest(cc=cc):
                sec, note = ch.decisions_section(cc, TODAY, [])
                self.assertIsNone(note)
                page = home_page._decisions(sec)
                self.assertIn("DRAFT for Chris&#x27;s review", page.replace("'", "&#x27;"))
                self.assertIn("nothing here is confirmed", page)
                self.assertIn("Decided 28 Oct", page)    # every open question answered, 28 October
                self.assertIn("Decided ", page)        # a draft shows its decided entries at any age

    def test_germanys_draft_entries_are_marked_on_its_home(self):
        sec, _ = ch.decisions_section("de", TODAY, [])
        page = home_page._decisions(sec)
        self.assertNotIn("Draft: Is DE_RECLASSIFY run once", page)      # answered 28 October
        self.assertIn("Is DE_RECLASSIFY run once", page)
        self.assertNotIn("Draft: Who on the German team verifies", page)
        self.assertNotIn("DRAFT for Chris", page)

    def test_an_edition_block_never_shows_a_draft_as_needed(self):
        rows = decisions.collect(decisions.load(_path("de")), [], TODAY.isoformat())
        text = decisions.render(rows)
        self.assertIn("## Decisions needed", text)
        self.assertIn("DE_RECLASSIFY", text)          # answered 28 October, no longer a draft
        self.assertIn("the German weekly also run", text)                 # a live entry stays
        self.assertRegex(text, r"\d+ draft entries await Chris's review")
        whole = decisions.render(decisions.collect(decisions.load(_path("it")), [], TODAY.isoformat()))
        self.assertNotIn("|", whole)
        self.assertRegex(whole, r"\d+ draft entries await Chris's review")


class ReviewDocTests(unittest.TestCase):

    def test_every_open_question_is_on_the_checklist(self):
        with open(REVIEW, encoding="utf-8") as h:
            text = h.read()
        self.assertIn("DRAFT for Chris's review. Nothing here is confirmed.", text)
        self.assertNotIn("CONFIRMED", text)
        for cc in DRAFTS + ("de",):
            opens = [d for d in decisions.load(_path(cc)) if d["status"] == "open" and d.get("draft")]
            for n, d in enumerate(opens, 1):
                label = "{0}-{1}".format(cc.upper(), n)
                self.assertRegex(text, r"\*\*{0}\*\* `{1}`".format(re.escape(label), re.escape(d["id"])))
        self.assertEqual(len(re.findall(r"(?m)^\d+\. \*\*[A-Z]+-\d+\*\*", text)), 10)


if __name__ == "__main__":
    unittest.main()
