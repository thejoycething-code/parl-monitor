"""Partner edition redaction: names out, tags kept, internal machinery dropped."""

import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import partner

EDITION = """# Parliamentary Monitor
### Week commencing Monday 2026-08-10 | Edition 2

## 1. Top lines

- **[NOTE]** Recess: neither House sits this week. Deadlines still apply.

## 2. Active bills board

| Bill | Why we track it | House and stage | Next key date | What happens next | Areas | Movement |
|---|---|---|---|---|---|---|
| [A Bill](https://bills.parliament.uk/bills/1) | Our priority | Commons, 2nd reading | 2026-09-11 | Awaiting 2nd reading | Assisted dying | NEW |

## 6. Committee corner

- **[ACT]** [OSA inquiry, evidence closes 2026-09-07.](https://committees.parliament.uk/work/9955/) (Deadline: 2026-09-07; Owner: Christopher)

## 5. Consultations and calls for evidence

| Consultation / call for evidence | Closes |
|---|---|
| **Evidence** [Immigration scrutiny](https://example.gov.uk/j). JCHR. | Tue 1 Sep · 29 days |
| **Evidence** [Mid-band thing](https://example.gov.uk/m). Soonish. | Tue 18 Aug · 15 days |
| **Consultation** [Weddings reform](https://example.gov.uk/x). Campaign live under Zuzana; response push through recess. | Thu 24 Sep · 52 days |
| **Consultation** [Urgent thing](https://example.gov.uk/u). Closing fast. | Fri 7 Aug · 4 days |

- **Secondary legislation:** CWSA regs approved 369 to 102 on 8 July.

## 7. Consultations extra

- **[ACT]** [OSA push.](https://example.gov.uk/z) (Deadline: 2026-09-07; Owner: Zuzana)

## 11. MP intelligence notes

- **[NOTE]** Somebody (Party, Seat) said something. Profile updated; 5CA input flagged.

---
**Coverage gaps this edition:**
- pq: a term failed after retries.
"""


class RedactTests(unittest.TestCase):
    def setUp(self):
        self.out = partner.redact(EDITION)

    def test_owner_fields_stripped_but_tags_and_deadlines_kept(self):
        self.assertNotIn("Owner:", self.out)
        self.assertIn("**[ACT]**", self.out)
        self.assertIn("(Deadline: 2026-09-07)", self.out)
        self.assertIn("Thu 24 Sep", self.out)

    def test_owner_names_scrubbed_from_prose(self):
        self.assertNotIn("Zuzana", self.out)
        self.assertNotIn("Christopher", self.out)
        self.assertIn("Campaign live under the team", self.out)

    def test_prose_names_scrub_without_owner_fields(self):
        # The deadline table prints no Owner fields, so names must come from
        # the store scrub list, not from parsing the page.
        md = "# T\n### W\n\n| A | Closes |\n|---|---|\n| **Consultation** [X](https://x). Campaign live under Zuzana. | Fri 4 Sep \u00b7 32 days |\n"
        out = partner.redact(md, extra_names=["Zuzana"])
        self.assertNotIn("Zuzana", out)
        self.assertIn("under the team", out)

    def test_mp_intelligence_section_kept(self):
        """Christopher, 2026-08-05, reversing the 3 August scoping: allies see
        the parliamentary activity, which is public record. What stays inside
        is who owns a campaign."""
        self.assertIn("MP intelligence", self.out)
        self.assertIn("Somebody (Party, Seat)", self.out)

    def test_owner_names_scrubbed_everywhere_including_the_mp_section(self):
        md = ("# T\n### W\n\n## MP intelligence notes\n\n"
              "- **[NOTE]** A member spoke. Campaign run by Zuzana; profile updated.\n")
        out = partner.redact(md, extra_names=["Zuzana"])
        self.assertIn("MP intelligence", out)
        self.assertNotIn("Zuzana", out)

    def test_banner_and_gaps_footer_present(self):
        self.assertIn("Coalition partner edition", self.out)
        self.assertIn("Coverage gaps this edition", self.out)


class SiteTests(unittest.TestCase):
    def test_html_renders_table_links_and_auth_scaffold(self):
        html = partner.to_html(partner.redact(EDITION), "Test title")
        self.assertIn("<table>", html)
        self.assertIn('<a href="https://bills.parliament.uk/bills/1">A Bill</a>', html)
        s = html
        self.assertIn('<span class="tag act">ACT</span>', html)
        self.assertIn("Roboto", html)
        self.assertIn("#4285f4", html)
        self.assertIn("noindex", html)

    def test_link_text_containing_brackets_parses(self):
        # "Complications from Abortions (Annual Report) Bill [HL]" broke the
        # first regex: nested ] in link text rendered as raw markdown.
        md = "| [A Bill [HL]](https://bills.parliament.uk/bills/4144) | x |\n|---|---|\n| y | z |"
        html = partner.to_html(md, "t")
        self.assertIn('<a href="https://bills.parliament.uk/bills/4144">A Bill [HL]</a>', html)
        self.assertNotIn("](https", html)

    def test_deadline_table_chips_and_urgency_bands(self):
        html = partner.to_html(partner.redact(EDITION), "t")
        self.assertIn('<span class="kind evidence">EVIDENCE</span>', html)
        self.assertIn('<span class="kind consult">CONSULTATION</span>', html)
        # bands: red <=8, amber <=21, grey beyond
        self.assertIn('<span class="due soon">Fri 7 Aug', html)      # 4 days
        self.assertIn('<span class="due mid">Tue 18 Aug', html)      # 15 days
        self.assertIn('<span class="due far">Tue 1 Sep', html)       # 29 days: grey at the &le;21 band
        self.assertIn('<span class="due far">Thu 24 Sep', html)

    def test_procedure_chip_carries_hover_explanation(self):
        md = ("| Instrument | Procedure | Status |\n|---|---|---|\n"
              "| [X](https://x) | Draft affirmative | Laid 2026-05-20 |")
        html = partner.to_html(md, "t")
        self.assertIn('class="proc" title="Laid as a draft: it cannot become law', html)
        self.assertIn(">Draft affirmative</span>", html)

    def test_build_site_writes_index_archive_and_middleware(self):
        tmp = tempfile.mkdtemp()
        partner.build_site(tmp, "2026-08-10", partner.redact(EDITION), ["2026-08-10", "2026-08-03"])
        self.assertTrue(os.path.exists(os.path.join(tmp, "edition.html")))
        self.assertTrue(os.path.exists(os.path.join(tmp, "archive", "2026-08-10.html")))
        with open(os.path.join(tmp, "middleware.js")) as handle:
            middleware = handle.read()
        self.assertIn("PARTNER_PASSPHRASE", middleware)
        self.assertIn("401", middleware)
        # Password-only gate (Christopher, 2026-08-05): one box, no username,
        # and it fails closed when the passphrase is not configured.
        self.assertNotIn("WWW-Authenticate", middleware)
        self.assertIn('type="password"', middleware)
        self.assertIn("503", middleware)
        with open(os.path.join(tmp, "edition.html")) as handle:
            edition = handle.read()
        self.assertIn('href="/archive/2026-08-03.html"', edition)
        # No tracker built: the edition is the home page, so / never 404s.
        with open(os.path.join(tmp, "index.html")) as handle:
            self.assertEqual(handle.read(), edition)

    def test_the_tracker_is_the_home_page(self):
        # Christopher, 19 October 2026: "It should be the home of the
        # parliamentary monitor". The edition moves to /edition.html.
        tmp = tempfile.mkdtemp()
        os.makedirs(os.path.join(tmp, "tracker"))
        with open(os.path.join(tmp, "tracker", "index.html"), "w") as handle:
            handle.write("<title>tracker</title>")
        partner.build_site(tmp, "2026-08-10", partner.redact(EDITION), ["2026-08-10"])
        with open(os.path.join(tmp, "index.html")) as handle:
            self.assertEqual(handle.read(), "<title>tracker</title>")
        with open(os.path.join(tmp, "edition.html")) as handle:
            self.assertIn('<a href="/"><strong>Tracker', handle.read())


if __name__ == "__main__":
    unittest.main()


class VotePagesNavTests(unittest.TestCase):
    """The index links the other parliaments' vote pages, but only those the
    site holds (9 October 2026)."""

    def test_links_only_the_pages_present(self):
        import tempfile
        from src import partner
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(partner.vote_pages_nav(d), "")
            for f in ("us-votes.html", "eu-votes.html"):
                open(os.path.join(d, f), "w").close()
            nav = partner.vote_pages_nav(d)
            self.assertIn('<a href="/us-votes.html">United States</a>', nav)
            self.assertIn('<a href="/eu-votes.html">European Parliament</a>', nav)
            self.assertNotIn("au-votes.html", nav)
            self.assertLess(nav.index("eu-votes"), nav.index("us-votes"))

    def test_the_index_carries_the_line(self):
        import tempfile
        from src import partner
        with tempfile.TemporaryDirectory() as d:
            open(os.path.join(d, "ie-votes.html"), "w").close()
            path = partner.build_site(d, "2026-10-12", "# Edition\n\nBody", ["2026-10-12"])
            html = open(path, encoding="utf-8").read()
            self.assertIn('<a href="/ie-votes.html">Ireland</a>', html)
            self.assertIn("Archive:", html)
