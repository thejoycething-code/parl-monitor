"""Supporter guides to consultations (D4; src/supporter_guides.py, 22 November 2026)."""
import datetime
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools"), os.path.join(ROOT, "tests")]

import response_drafts as tool  # noqa: E402
from src import supporter_guides as sg  # noqa: E402
from test_response_drafts import TODAY, store  # noqa: E402

DRAFT = """Response to the Children not in school guidance

## Who is responding
CitizenGO UK, part of CitizenGO.

## Parents are the first educators
The law already puts the duty on parents. More text here.

## Question 1
Some answer.

## Registers must be proportionate
[CHECK] add the figure.
A register should collect only what it needs. It should not.

## Safeguarding works through existing duties
Local authorities already have powers.

## A fourth point
Not used.
"""


class GuideTests(unittest.TestCase):
    def test_points_from_a_draft(self):
        self.assertEqual(sg.draft_points(DRAFT), [
            "Parents are the first educators: The law already puts the duty on parents.",
            "Registers must be proportionate: A register should collect only what it needs.",
            "Safeguarding works through existing duties: Local authorities already have powers."])

    def test_the_judges_guide_wins(self):
        self.assertEqual(sg.points(DRAFT, "- One.\n- Two.\n- Three.\n- Four."), ["One.", "Two.", "Three."])

    def test_queue_round_trip_keeps_the_guide_and_builds_the_page(self):
        conn = store()
        tmp = tempfile.mkdtemp()
        try:
            path = os.path.join(tmp, "q.md")
            tool.queue_out(conn, path, "2026-11-22", 3, log=lambda *_: None)
            text = open(path).read()
            self.assertEqual(text.count(tool.GUIDE_PLACEHOLDER), 2)
            parts = text.split(tool.PLACEHOLDER)
            text = parts[0] + DRAFT + parts[1] + "SKIP" + parts[2]
            text = text.replace(tool.GUIDE_PLACEHOLDER, "- Parents come first.\n- Keep it proportionate.\n- Use the duties we have.", 1)
            with open(path, "w") as fh:
                fh.write(text)
            tool.queue_in(conn, path, "2026-11-22", log=lambda *_: None)
            self.assertEqual(conn.execute("SELECT guide FROM response_guides").fetchall(),
                             [("- Parents come first.\n- Keep it proportionate.\n- Use the duties we have.",)])
            site = os.path.join(tmp, "site")
            made = sg.build(site, conn, TODAY, announce=False)
            self.assertEqual([rel for _c, rel in made], ["consultations/guide/govuk-c-school.html"])
            page = open(os.path.join(site, made[0][1])).read()
            self.assertIn("<li>Keep it proportionate.</li>", page)
            self.assertIn("open until 3 February 2027", page)
            self.assertIn('href="https://www.gov.uk/c/school"', page)
            self.assertIn("DRAFT FOR THE CAMPAIGN TEAM", page)
            self.assertNotIn("—", page)
            self.assertIn("Supporter guides (drafts)", sg.list_html(made))
        finally:
            shutil.rmtree(tmp)


if __name__ == "__main__":
    unittest.main()
