"""Partner edition redaction: names out, tags kept, internal machinery dropped."""

import os
import re
import shutil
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

    def test_staff_note_and_gaps_footer_present(self):
        self.assertIn("CitizenGO staff edition", self.out)
        self.assertNotIn("Coalition partner edition", self.out)
        self.assertNotIn("beyond your organisation", self.out)
        self.assertIn("Coverage gaps this edition", self.out)


EDITION_10 = """# Parliamentary Monitor
### Edition 10 · Monday 19 October 2026 · Westminster, Holyrood, the Senedd and Northern Ireland

*Sitting this week:* Commons and Lords sitting · Holyrood in recess until Sun 25 Oct

## Big dates

> **BIG DATE** · **Monday 19 October** · NI ASSEMBLY · Conversion practices
>
> **Extension of Committee Stage: Conversion Practices Bill**, plenary.
>
> *Context:* the last Assembly vote on this bill was at Second Stage on 28 September.

> **BIG DATE** · **Thursday 22 October** · LORDS · Gender medicine (children)
>
> **[Age of consent to puberty blockers](https://whatson.parliament.uk/event/cal56747)**, short debate.

## This week

| When | Where | What | Issue |
|---|---|---|---|
| Mon 19 Oct | LORDS | [Citizenship teaching](https://whatson.parliament.uk/event/cal56542). *Touches curriculum content.* | Migration |

*Senedd: forward business not collected yet.*
"""


class Edition10Tests(unittest.TestCase):
    """The Edition 10+ markdown: Big dates blockquotes and single-star italics."""

    def setUp(self):
        self.html = partner.to_html(partner.redact(EDITION_10), "t")

    def test_no_stray_quote_markers(self):
        body = self.html.split("<body>", 1)[1]
        self.assertNotIn("<p>&gt;", body)
        self.assertNotIn("<p>></p>", body)
        self.assertNotIn("&gt; ", body)

    def test_each_big_date_is_one_box_with_its_paragraphs(self):
        boxes = re.findall(r'<blockquote class="banner">(.*?)</blockquote>', self.html, re.S)
        # The staff note, then the two Big dates.
        self.assertEqual(len(boxes), 3)
        self.assertIn("CitizenGO staff edition", boxes[0])
        self.assertEqual(boxes[1].count("<p>"), 3)
        self.assertIn("<strong>BIG DATE</strong>", boxes[1])
        self.assertIn("<em>Context:</em> the last Assembly vote", boxes[1])
        self.assertEqual(boxes[2].count("<p>"), 2)
        self.assertIn('<a href="https://whatson.parliament.uk/event/cal56747">', boxes[2])

    def test_sitting_line_italic_not_literal(self):
        self.assertIn("<p><em>Sitting this week:</em> Commons and Lords sitting", self.html)
        self.assertNotIn("*Sitting", self.html)

    def test_italics_in_table_cells(self):
        self.assertIn("<em>Touches curriculum content.</em>", self.html)

    def test_whole_line_italic_stays_a_key_line(self):
        self.assertIn('<p class="key">Senedd: forward business not collected yet.</p>', self.html)

    def test_bold_is_not_read_as_italic(self):
        self.assertNotIn("<em>*", self.html)
        self.assertNotIn("*</em>", self.html)

    def test_the_real_19_october_edition(self):
        path = os.path.join(ROOT, "editions", "parliamentary-monitor-2026-10-19.md")
        if not os.path.exists(path):
            self.skipTest("edition not in this checkout")
        with open(path, encoding="utf-8") as handle:
            html = partner.to_html(partner.redact(handle.read()), "t")
        body = html.split("<body>", 1)[1]
        self.assertNotIn("<p>&gt;", body)
        self.assertNotIn("*Sitting this week:*", body)
        self.assertIn("<em>Sitting this week:</em>", body)
        boxes = re.findall(r'<blockquote class="banner">(.*?)</blockquote>', body, re.S)
        self.assertEqual(sum("<strong>BIG DATE</strong>" in b for b in boxes), 3)
        self.assertTrue(all("<em>Context:</em>" in b for b in boxes if "BIG DATE" in b))


class TopicOrderTests(unittest.TestCase):
    """Question topics in the Breakfast Briefing's order, Migration last."""

    def test_briefing_order_migration_last(self):
        labels = ["Migration", "Abortion", "Freedom of religion", "Sex based rights",
                  "Free speech, privacy and civil liberties", "Marriage family", "Prostitution, trafficking and sexual exploitation",
                  "Parental rights education", "Gender medicine (children)", "Assisted dying"]
        self.assertEqual(sorted(labels, key=partner.topic_rank), [
            "Freedom of religion", "Free speech, privacy and civil liberties", "Marriage family",
            "Parental rights education", "Gender medicine (children)", "Sex based rights", "Abortion",
            "Assisted dying", "Prostitution, trafficking and sexual exploitation", "Migration"])

    def test_unknown_topic_sits_above_migration(self):
        self.assertLess(partner.topic_rank("Something new"), partner.topic_rank("Migration"))
        self.assertGreater(partner.topic_rank("Something new"), partner.topic_rank("Organ donation and transplant ethics"))

    def test_questions_page_groups_in_that_order(self):
        rows = [{"area": 11, "area_label": "Migration"}] * 5 + [{"area": 1, "area_label": "Abortion"}] + \
               [{"area": 8, "area_label": "Freedom of religion"}] * 2
        orig = partner._question_row
        partner._question_row = lambda r: "| row |"
        try:
            with tempfile.TemporaryDirectory() as tmp:
                path = partner.build_questions_page(tmp, "2026-10-19", rows)
                with open(path, encoding="utf-8") as handle:
                    page = handle.read()
        finally:
            partner._question_row = orig
        heads = re.findall(r"<h2>([^<(]+) \(", page)
        self.assertEqual(heads, ["Freedom of religion", "Abortion", "Migration"])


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
        # The staff sign-in gate (15 December 2026): Google sign-in through the
        # connector replaces the shared passphrase, which is gone entirely.
        self.assertNotIn("PARTNER_PASSPHRASE", middleware)
        self.assertNotIn('type="password"', middleware)
        self.assertIn("OAUTH_SIGNING_SECRET", middleware)
        self.assertIn('claims.typ !== "staff-site"', middleware)
        # The old address forwards to the new one, before anything else (19 October 2026).
        self.assertIn('const HOME = "parliamentary-monitor.vercel.app";', middleware)
        self.assertIn('const OLD = ["parl-monitor-partner.vercel.app"];', middleware)
        self.assertLess(middleware.index("Response.redirect(url.toString(), 308)"), middleware.index("CONNECTOR_PATHS.some"))
        # The calendar feed passes the gate only with the CALENDAR_KEY (22 November 2026).
        self.assertIn('if (p === "/calendar.ics" || trackerFeed)', middleware)
        self.assertIn("ckey.length >= 16", middleware)
        self.assertIn("await sameKey(", middleware)
        self.assertNotIn('url.searchParams.get("key") === ckey', middleware)
        with open(os.path.join(tmp, "edition.html")) as handle:
            edition = handle.read()
        self.assertIn('href="/archive/2026-08-03.html"', edition)
        # No tracker built: the edition is the home page, so / never 404s.
        with open(os.path.join(tmp, "index.html")) as handle:
            self.assertEqual(handle.read(), edition)

    @unittest.skipUnless(shutil.which("node"), "node is not installed")
    def test_staff_gate_behaviour(self):
        # Runs the generated middleware in Node against real requests.
        import base64, hashlib, hmac, json as _json, subprocess, time
        tmp = tempfile.mkdtemp()
        partner._write_scaffold(tmp)
        secret = "test-secret"

        def token(claims):
            b = lambda d: base64.urlsafe_b64encode(d).rstrip(b"=").decode()
            data = b(b'{"alg":"HS256","typ":"JWT"}') + "." + b(_json.dumps(claims).encode())
            return data + "." + b(hmac.new(secret.encode(), data.encode(), hashlib.sha256).digest())

        now = int(time.time())
        good = token({"typ": "staff-site", "who": "a@citizengo.net", "exp": now + 600})
        expired = token({"typ": "staff-site", "who": "a@citizengo.net", "exp": now - 1})
        mcp_tok = token({"typ": "access", "who": "a@citizengo.net", "exp": now + 600})
        home, conn = "https://parliamentary-monitor.vercel.app", "https://parl-monitor-mcp.vercel.app"
        key = "k" * 20
        cases = [
            {"url": home + "/debate-packs/x.html"},                                           # 0 signed out
            {"url": home + "/debate-packs/x.html", "headers": {"cookie": "pm_staff=" + good}},  # 1 signed in
            {"url": home + "/", "headers": {"cookie": "pm_staff=" + expired}},                # 2 expired
            {"url": home + "/", "headers": {"cookie": "pm_staff=" + mcp_tok}},                # 3 wrong typ
            {"url": home + "/", "headers": {"cookie": "pm_staff=" + good[:-2] + "xx"}},       # 4 forged
            {"url": home + "/calendar.ics?key=" + key},                                       # 5 feed key
            {"url": home + "/calendar.ics?key=wrong"},                                        # 6 feed wrong key
            {"url": home + "/api/packs", "method": "POST"},                                   # 7 POST signed out
            {"url": "https://parl-monitor-partner.vercel.app/a?b=1"},                         # 8 old address
            {"url": conn + "/"},                                                              # 9 connector page
            {"url": conn + "/api/mcp", "method": "POST"},                                     # 10 connector API
            {"url": conn + "/.well-known/oauth-authorization-server"},                        # 11 discovery
            {"url": conn + "/debate-packs/x.html", "headers": {"cookie": "pm_staff=" + good}},  # 12 site page on connector
            {"url": home + "/api/staff/session?t=x"},                                         # 13 session endpoint
            {"url": "https://parl-monitor-abc123-citizen-go-teammates.vercel.app/x.html"},    # 14 preview, signed out
        ]
        cfile = os.path.join(tmp, "cases.json")
        with open(cfile, "w") as handle:
            _json.dump({"env": {"OAUTH_SIGNING_SECRET": secret, "CALENDAR_KEY": key}, "cases": cases}, handle)
        out = subprocess.run(["node", os.path.join(ROOT, "tests", "middleware_harness.mjs"),
                              os.path.join(tmp, "middleware.js"), cfile],
                             capture_output=True, text=True, check=True).stdout
        r = _json.loads(out)
        login = conn + "/api/staff/login?next="
        self.assertEqual(r[0]["status"], 302)
        self.assertTrue(r[0]["location"].startswith(login))
        self.assertIn("debate-packs%2Fx.html", r[0]["location"])
        self.assertEqual(r[1], {"pass": True})
        for i in (2, 3, 4):
            self.assertEqual(r[i]["status"], 302, i)
        self.assertEqual(r[5], {"pass": True})
        self.assertEqual(r[6]["status"], 401)
        self.assertEqual(r[7]["status"], 401)
        self.assertEqual((r[8]["status"], r[8]["location"]), (308, home + "/a?b=1"))
        self.assertEqual(r[9]["rewrite"], conn + "/connector.html")
        self.assertEqual(r[10], {"pass": True})
        self.assertEqual(r[11], {"pass": True})
        self.assertEqual((r[12]["status"], r[12]["location"]), (308, home + "/debate-packs/x.html"))
        self.assertEqual(r[13], {"pass": True})
        self.assertTrue(r[14]["location"].startswith(login))

    def test_favicon_is_committed_and_outside_the_password_gate(self):
        # Chris, 3 November 2026: the "Chamber" icon. Browsers fetch
        # /favicon.ico on their own, so no page needs a <link>; the gate must
        # let it through or the tab shows the password page's blank icon.
        ico = os.path.join(ROOT, "partner_site", "favicon.ico")
        with open(ico, "rb") as handle:
            head = handle.read(6)
        self.assertEqual(head[:4], b"\x00\x00\x01\x00")  # ICO magic
        self.assertGreaterEqual(int.from_bytes(head[4:6], "little"), 2)  # 16 and 32 px at least
        self.assertTrue(os.path.exists(os.path.join(ROOT, "partner_site", "brand", "favicon.svg")))
        tmp = tempfile.mkdtemp()
        partner._write_scaffold(tmp)
        with open(os.path.join(tmp, "middleware.js")) as handle:
            self.assertIn('matcher: ["/((?!favicon.ico).*)"]', handle.read())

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


class LinkAttributeTests(unittest.TestCase):
    def test_a_quote_in_a_link_destination_cannot_open_an_attribute(self):
        """Source text (a Hansard excerpt in a profile) printing
        '[x](/a"onmouseover="alert(1))' stays inside href."""
        out = partner._inline('[x](/a"onmouseover="alert(1)) [y](/b\'onclick=\'z)')
        self.assertNotIn('"onmouseover', out)
        self.assertNotIn("'onclick", out)
        self.assertIn('<a href="/a&quot;onmouseover=&quot;alert(1">x</a>', out)
