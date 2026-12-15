"""Saskatchewan (src/ingest/prov_sk.py). No network: fixtures in tests/fixtures/prov/.

THE PROOF (docs/canada-provinces-scope.md): Bill 137, The Education
(Parents' Bill of Rights) Amendment Act, 2023, third reading on 20 October
2023, carried 40-12 -- Moe for, Beck against -- resolved against the
member list printed on that day's own Hansard cover.
"""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, prov_classify as pc, prov_names as pn, prov_store as ps  # noqa: E402
from src.http import FetchError  # noqa: E402
from src.ingest import prov_sk as sk  # noqa: E402
from src.prov_fetch import Context  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "prov")
DATE = "2023-10-20"


def fx(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as fh:
        return fh.read()


def conn_from_cover(cover, date, leg, drop=()):
    conn = db.init_db(db.connect(":memory:"))
    members, _ = sk.parse_cover(fx(cover))
    for m in members:
        if m["key"] in drop:
            continue
        ps.upsert_member(conn, "sk", m["key"], name=m["given"] + " " + m["surname"],
                         surname=m["surname"], given=m["given"])
        ps.extend_term(conn, "sk", m["key"], leg, m["party"], m["riding"], date, "hansard-cover")
    conn.commit()
    return conn


class ListingTests(unittest.TestCase):
    def test_minutes_are_paired_with_the_same_sessions_hansard(self):
        recs = sk.list_records(fx("sk_archive_2023_10.html"))
        oct25 = [r for r in recs if r["date"] == "2023-10-25"]
        self.assertEqual(sorted((r["legislature"], r["session"], r["label"]) for r in oct25),
                         [(29, 3, "Minutes - AM"), (29, 4, "Minutes")])
        am = [r for r in oct25 if r["session"] == 3][0]
        self.assertTrue(am["debates"].endswith("/29L3S/20231025Debates-AM.pdf"))
        self.assertTrue(am["minutes_pdf"].endswith("/29L3S/231025MinutesRevised.pdf"))
        oct20 = [r for r in recs if r["date"] == DATE][0]
        self.assertTrue(oct20["minutes_pdf"].endswith("/29L3S/231020Minutes.pdf"))
        self.assertIsNone(oct20["minutes_html"])        # the 29th Legislature is PDF only
        self.assertTrue(oct20["debates"].endswith("/29L3S/20231020Debates.pdf"))


    def test_the_pre_2023_bare_links_are_listed(self):
        """2 October 2026: a November 2015 archive card carries a bare
        <a>Minutes</a>, no <span> wrapper, and the listing returned NOTHING
        for it -- a backfill before 2023 would have read no day, silently."""
        recs = sk.list_records(fx("sk_archive_2015_11_trim.html"))
        self.assertEqual([r["date"] for r in recs], ["2015-11-26", "2015-11-25"])
        r = recs[0]
        self.assertEqual((r["legislature"], r["session"], r["label"]), (27, 4, "Minutes"))
        self.assertTrue(r["minutes_pdf"].endswith("/Minutes/27L4S/151126Minutes.pdf"))
        self.assertTrue(r["debates"].endswith("/Debates/27L4S/151126Debates.pdf"))
        self.assertNotIn("Orders", r["minutes_pdf"])

class CoverTests(unittest.TestCase):
    def test_the_hansard_cover_is_the_dated_roster(self):
        members, total = sk.parse_cover(fx("sk_cover_231020.txt"))
        self.assertEqual((len(members), total), (61, 61))
        by = {m["key"]: m for m in members}
        self.assertEqual((by["scott-moe"]["party"], by["scott-moe"]["riding"]), ("SP", "Rosthern-Shellbrook"))
        self.assertEqual(by["carla-beck"]["party"], "NDP")
        self.assertEqual(by["nadine-wilson"]["party"], "Ind.")    # Saskatchewan United, sitting as Ind.
        self.assertEqual(by["lori-carr"]["given"], "Lori")          # 'Hon.' stripped
        members, total = sk.parse_cover(fx("sk_cover_251023.txt"))
        self.assertEqual((len(members), total), (61, 61))


class OldCoverTests(unittest.TestCase):
    """The 26th and 27th Legislature cover (2010 to spring 2016): a table,
    party code before riding, no standings. Fixtures are the real second
    pages of the 9 December 2010 and 19 November 2015 Hansards."""

    def test_the_2015_table_cover_is_the_dated_roster(self):
        members, total = sk.parse_cover(fx("sk_cover_151119.txt"))
        self.assertEqual((len(members), total), (57, 57))          # 58 seats, one vacant
        by = {m["key"]: m for m in members}
        self.assertEqual((by["scott-moe"]["party"], by["scott-moe"]["riding"]), ("SP", "Rosthern-Shellbrook"))
        self.assertEqual((by["cam-broten"]["party"], by["cam-broten"]["riding"]), ("NDP", "Saskatoon Massey Place"))
        # Party is the day's: SP here, 'Ind.' on the 2023 cover.
        self.assertEqual((by["nadine-wilson"]["given"], by["nadine-wilson"]["party"]), ("Nadine", "SP"))
        self.assertEqual(by["d-f-yogi-huyghebaert"]["surname"], "Huyghebaert")
        self.assertEqual(by["laura-ross"]["riding"], "Regina Qu’Appelle Valley")
        self.assertFalse([m for m in members if "Vacant" in m["surname"] or "Albert Carlton" in m["riding"]])
        self.assertFalse([m for m in members if m["surname"] in ("Speaker", "Premier")])
        # the same member keys as the newer layout gives
        new = {m["key"] for m in sk.parse_cover(fx("sk_cover_231020.txt"))[0]}
        self.assertIn("scott-moe", new & set(by))

    def test_the_2010_table_cover(self):
        members, total = sk.parse_cover(fx("sk_cover_101209.txt"))
        self.assertEqual((len(members), total), (58, 58))
        by = {m["key"]: m for m in members}
        self.assertEqual((by["tim-mcmillan"]["party"], by["tim-mcmillan"]["riding"]), ("SP", "Lloydminster"))
        self.assertEqual(by["dwain-lingenfelter"]["party"], "NDP")

    def test_a_line_the_table_pattern_misses_is_counted_not_dropped(self):
        text = fx("sk_cover_151119.txt").replace("Young, Colleen SP Lloydminster",
                                                 "Young, Colleen Lloydminster")
        members, total = sk.parse_cover(text)
        self.assertEqual((len(members), total), (56, 57))          # roster_for_day records the gap

    def test_drop_capitals_rejoin(self):
        self.assertEqual(sk.join_drop_caps(["Y", "EAS – 9", "B", "ill No. 127", "T", "he question",
                                            "A", "Bill No. 5"]),
                         ["YEAS – 9", "Bill No. 127", "The question", "A", "Bill No. 5"])

    def test_bill_609_second_reading_negatived_9_36(self):
        """19 November 2015: drop-capital headers ('Y' / 'EAS – 9') and a
        NAYS list that runs over a page break."""
        conn = conn_from_cover("sk_cover_151119.txt", "2015-11-19", 27)
        r = pn.Resolver.from_conn(conn, "sk")
        divisions, voices, titles = sk.parse_minutes(
            sk.blocks_from_pdf(fx("sk_minutes_151119_trim.txt"), sk._vocab(r)))
        self.assertEqual(len(divisions), 1)
        d = divisions[0]
        self.assertEqual((d["yeas"], d["nays"], d["bill_number"], d["stage"], d["result"]),
                         (9, 36, "609", "Second Reading", "it was negatived"))
        self.assertEqual(titles["609"], "The Residents-in-Care Bill of Rights Act")
        votes, ok, note = sk.resolve_division(d, r, "2015-11-19", 27)
        self.assertTrue(ok, note)
        by = {v["member_key"]: v for v in votes}
        self.assertEqual((by["cam-broten"]["position"], by["cam-broten"]["party_at_vote"]), ("Yea", "NDP"))
        self.assertEqual((by["scott-moe"]["position"], by["scott-moe"]["party_at_vote"]), ("Nay", "SP"))
        self.assertEqual(by["kevin-phillips"]["position"], "Nay")          # after the page break

    def test_a_heading_in_capitals_ends_a_name_run(self):
        """12 March 2014: 'ADJOURNED DEBATES' follows the NAYS with no blank
        line, and was read as three more Nays (6 read, 3 printed)."""
        vocab = set()
        for cover in ("sk_cover_101209.txt", "sk_cover_151119.txt"):
            vocab |= {tuple(pn.fold(m["surname"]).split()) for m in sk.parse_cover(fx(cover))[0]}
        divisions, voices, _ = sk.parse_minutes(sk.blocks_from_pdf(fx("sk_minutes_140312_trim.txt"), vocab))
        self.assertEqual(len(divisions), 1)
        d = divisions[0]
        self.assertEqual((d["yeas"], d["nays"], len(d["yea_labels"])), (38, 3, 38))
        self.assertEqual(d["nay_labels"], ["Forbes", "Chartier", "Nilson"])
        # "was, accordingly, read a second time": a voice decision
        self.assertEqual([(v["bill_number"], v["stage"]) for v in voices], [("127", "Second Reading")])

    def test_which_was_agreed_to_is_the_result(self):
        """2 April 2015: the Speaker puts the question under a rule, 'which
        was agreed to on the following Recorded Division'; the NAYS header
        opens the next page."""
        vocab = {tuple(pn.fold(m["surname"]).split()) for m in sk.parse_cover(fx("sk_cover_151119.txt"))[0]}
        divisions, _, _ = sk.parse_minutes(sk.blocks_from_pdf(fx("sk_minutes_150402_trim.txt"), vocab))
        self.assertEqual([(d["yeas"], d["nays"], len(d["yea_labels"]), len(d["nay_labels"]), d["result"])
                          for d in divisions], [(39, 5, 39, 5, "it was agreed to")])

    def test_a_wrapped_recorded_division_still_reads_the_roster(self):
        """24 November 2016 (28th Legislature): '... on the following
        Recorded' / 'Division:' -- the day's roster was never read and none
        of the 56 Yeas resolved."""
        text = fx("sk_minutes_161124_trim.txt")
        self.assertNotIn("recorded division", text.lower())
        self.assertTrue(sk.has_division(text))
        self.assertTrue(sk.has_division("Y\nEAS – 9\n"))
        self.assertFalse(sk.has_division("it was read the third time and passed"))
        d = sk.parse_minutes(sk.blocks_from_pdf(text, set()))[0][0]
        self.assertEqual(d["result"], "it was agreed to")              # "it was a greed to"

    def test_nays_nil_spaced(self):
        """28 May 2018: 'NAYS—N IL'."""
        d = sk.parse_minutes(sk.blocks_from_pdf(fx("sk_minutes_180528_trim.txt"), set()))[0][0]
        self.assertEqual((d["yeas"], d["nays"], len(d["yea_labels"]), d["nay_labels"], d["problem"]),
                         (55, 0, 55, [], None))

    def test_proxy_votes_are_the_members_own(self):
        """15 June 2020: 'Beck*' and '*proxy vote by Vermette' between the
        YEAS and the NAYS split one division into two."""
        conn = conn_from_cover("sk_cover_210412.txt", "2021-04-12", 29)
        r = pn.Resolver.from_conn(conn, "sk")
        divisions, _, _ = sk.parse_minutes(sk.blocks_from_pdf(fx("sk_minutes_200615_trim.txt"), sk._vocab(r)))
        self.assertEqual([(d["yeas"], d["nays"], len(d["yea_labels"]), len(d["nay_labels"]), d["result"])
                          for d in divisions], [(13, 41, 13, 41, "it was negatived")])
        self.assertIn("Beck", divisions[0]["yea_labels"])
        self.assertNotIn("Beck*", divisions[0]["yea_labels"])

    def test_proxies_and_wrapped_ridings_resolve_on_the_day(self):
        """12 April 2021: 'Young (Regina' / 'University)*', both Rosses,
        both Harrisons, both Youngs, against that day's own cover."""
        conn = conn_from_cover("sk_cover_210412.txt", "2021-04-12", 29)
        r = pn.Resolver.from_conn(conn, "sk")
        divisions, _, _ = sk.parse_minutes(sk.blocks_from_pdf(fx("sk_minutes_210412_trim.txt"), sk._vocab(r)))
        self.assertEqual([(d["yeas"], d["nays"]) for d in divisions], [(12, 47)])
        votes, ok, note = sk.resolve_division(divisions[0], r, "2021-04-12", 29)
        self.assertTrue(ok, note)
        by = {v["member_key"]: v["position"] for v in votes}
        self.assertEqual((by["aleana-young"], by["colleen-young"]), ("Yea", "Nay"))
        self.assertEqual((by["carla-beck"], by["scott-moe"]), ("Yea", "Nay"))

    def test_a_reread_drops_the_divisions_it_no_longer_makes(self):
        conn = db.init_db(db.connect(":memory:"))
        url = "https://docs.legassembly.sk.ca/legdocs/Assembly/Minutes/28L4S/200615Minutes.pdf"
        for seq in (1, 2):
            ps.store_division(conn, {"division_key": "sk-28-4-2020-06-15-{0}".format(seq), "prov": "sk",
                                     "date": "2020-06-15", "seq": seq, "kind": "recorded",
                                     "source_url": url, "positions_ok": 0, "votes": []})
        self.assertEqual(sk.drop_stale(conn, url, {"sk-28-4-2020-06-15-1"}), 1)
        self.assertEqual([k for (k,) in conn.execute("SELECT division_key FROM prov_divisions")],
                         ["sk-28-4-2020-06-15-1"])

    def test_a_term_spanning_the_day_does_not_skip_its_cover(self):
        """Covers read out of order (2015, then 2012) widen a term across
        2012-04-23 without that day's cover being read; the day must still
        read its own."""
        conn = db.init_db(db.connect(":memory:"))
        for day in ("2012-03-29", "2015-11-19"):
            ps.upsert_member(conn, "sk", "scott-moe", name="Scott Moe", surname="Moe", given="Scott")
            ps.extend_term(conn, "sk", "scott-moe", 27, "SP", "Rosthern-Shellbrook", day, "hansard-cover")
        url = "https://docs.legassembly.sk.ca/legdocs/Assembly/Debates/27L1S/120423Debates.pdf"
        client = _Client({url: "%PDF-cover"})
        ctx = Context(conn, client, "sk", log=lambda *a: None)
        ctx.allowed = lambda u: True
        saved = sk.pdf_text
        sk.pdf_text = lambda raw, pages=None: fx("sk_cover_151119.txt")
        try:
            n = sk.roster_for_day(ctx, {"date": "2012-04-23", "legislature": 27, "debates": url})
            self.assertEqual(n, 57)
            self.assertEqual(client.asked, [url])
            # read once, the day is now an end of every term: not read again
            self.assertTrue(sk.roster_for_day(ctx, {"date": "2012-04-23", "legislature": 27, "debates": url}))
            self.assertEqual(client.asked, [url])
        finally:
            sk.pdf_text = saved


class OldHansardTests(unittest.TestCase):
    def test_a_spaced_honorific_stop_still_resolves(self):
        """25 November 2015: 'Hon. Mr . Duncan : —' was the one unresolved
        speaker of 69."""
        from src import prov_speeches as sp
        from src.ingest import prov_sk_hansard as skh
        turns = skh.parse_pdf(fx("sk_debates_151125_trim.txt"))
        labels = [t["label"] for t in turns]
        self.assertIn("Hon. Mr. Duncan", labels)
        conn = conn_from_cover("sk_cover_151119.txt", "2015-11-25", 27)
        r = pn.Resolver.from_conn(conn, "sk")
        keys = sp.resolve_turns(conn, "sk", r, turns, "2015-11-25", 27)
        by = {t["label"]: k[0] for t, k in zip(turns, keys)}
        self.assertEqual(by["Hon. Mr. Duncan"], "dustin-duncan")
        self.assertEqual(by["Hon. Mr. Wall"], "brad-wall")


class ProofTests(unittest.TestCase):
    def setUp(self):
        self.conn = conn_from_cover("sk_cover_231020.txt", DATE, 29)
        self.r = pn.Resolver.from_conn(self.conn, "sk")

    def parse(self):
        blocks = sk.blocks_from_pdf(fx("sk_minutes_231020.txt"), sk._vocab(self.r))
        return sk.parse_minutes(blocks)

    def test_bill_137_third_reading_40_12(self):
        divisions, voices, titles = self.parse()
        self.assertEqual(titles["137"], "The Education (Parents’ Bill of Rights) Amendment Act, 2023")
        self.assertEqual(len(divisions), 1)
        d = divisions[0]
        self.assertEqual((d["yeas"], d["nays"], d["stage"], d["bill_number"], d["result"]),
                         (40, 12, "Third Reading", "137", "it was agreed to"))
        votes, ok, note = sk.resolve_division(d, self.r, DATE, 29)
        self.assertTrue(ok, note)
        by = {v["member_key"]: v for v in votes}
        self.assertEqual((by["scott-moe"]["position"], by["scott-moe"]["party_at_vote"]), ("Yea", "SP"))
        self.assertEqual((by["carla-beck"]["position"], by["carla-beck"]["party_at_vote"]), ("Nay", "NDP"))
        self.assertEqual(by["jeremy-cockrill"]["position"], "Yea")
        self.assertEqual(by["trent-wotherspoon"]["position"], "Nay")
        # ridings that wrap across lines pick the right one of two
        self.assertEqual(by["laura-ross"]["raw_label"], "Ross (Regina Rochdale)")
        self.assertEqual(by["jeremy-harrison"]["raw_label"], "Harrison (Meadow Lake)")
        self.assertEqual(by["daryl-harrison"]["raw_label"], "Harrison (Cannington)")
        self.assertEqual(by["tim-mcleod"]["raw_label"], "McLeod (Moose Jaw North)")
        self.assertEqual(by["aleana-young"]["position"], "Nay")
        self.assertEqual(by["colleen-young"]["position"], "Yea")
        self.assertNotIn("alana-ross", by)            # did not vote

    def test_bill_137_is_on_our_ground_by_title_term_and_key(self):
        tax, wl = pc.load_taxonomy(), pc.load_watchlist("sk")
        title = "The Education (Parents’ Bill of Rights) Amendment Act, 2023"
        self.assertEqual(pc.classify(tax, wl, "sk", title=title).areas, [6])
        self.assertEqual(pc.classify(tax, wl, "sk", title=title, bill_key="sk-29-3/137").tier, 1)

    def test_a_member_missing_from_the_roster_is_a_gap_with_a_null(self):
        conn = conn_from_cover("sk_cover_231020.txt", DATE, 29, drop=("carla-beck",))
        r = pn.Resolver.from_conn(conn, "sk")
        blocks = sk.blocks_from_pdf(fx("sk_minutes_231020.txt"), sk._vocab(r) | {("beck",)})
        d = sk.parse_minutes(blocks)[0][0]
        votes, ok, note = sk.resolve_division(d, r, DATE, 29)
        self.assertFalse(ok)
        beck = [v for v in votes if v["raw_label"] == "Beck"][0]
        self.assertIsNone(beck["member_key"])

    def test_a_term_seen_on_another_day_does_not_cover_this_one(self):
        conn = conn_from_cover("sk_cover_231020.txt", "2023-10-12", 29)
        r = pn.Resolver.from_conn(conn, "sk")
        self.assertIsNone(r.resolve("Moe", DATE, 29)[0])


class HtmlMinutesTests(unittest.TestCase):
    """The 30th Legislature: an HTML edition, one full name per paragraph."""

    def test_two_divisions_on_the_tariff_motion(self):
        conn = conn_from_cover("sk_cover_251023.txt", "2025-10-23", 30)
        r = pn.Resolver.from_conn(conn, "sk")
        divisions, voices, _ = sk.parse_minutes(sk.blocks_from_html(fx("sk_minutes_20251023.htm")))
        self.assertEqual([(d["vote_on"], d["yeas"], d["nays"]) for d in divisions],
                         [("amendment", 33, 24), ("motion", 33, 24)])
        for d in divisions:
            votes, ok, note = sk.resolve_division(d, r, "2025-10-23", 30)
            self.assertTrue(ok, note)
            by = {v["member_key"]: v for v in votes}
            self.assertEqual((by["scott-moe"]["position"], by["carla-beck"]["position"]), ("Yea", "Nay"))
            self.assertEqual(by["betty-nippi-albright"]["how"], "full-name")   # 'Nippi -Albright'

    def test_a_reading_without_a_division_is_a_voice_decision(self):
        divisions, voices, titles = sk.parse_minutes(sk.blocks_from_html(fx("sk_minutes_voice.htm")))
        self.assertEqual(divisions, [])
        self.assertTrue(voices)
        for v in voices:
            self.assertEqual(v["stage"], "Second Reading")
            self.assertIn(v["bill_number"], titles)
            self.assertIn("accordingly read a second time", v["result"])


class _Client:
    user_agent = "CitizenGO-ParlMonitor/1.0 (contact: test)"
    throttle = 1.1

    def __init__(self, pages):
        self.pages = pages
        self.asked = []

    def get_text(self, url, feed, slug, archive=True, fallback_encoding=None):
        self.asked.append(url)
        if url not in self.pages:
            raise FetchError(url, feed, slug, 1, "HTTP Error 404: Not Found")
        return self.pages[url]

    def get_bytes(self, url, feed, slug, archive=True):
        return self.get_text(url, feed, slug).encode()


class CollectTests(unittest.TestCase):
    MIN = "https://docs.legassembly.sk.ca/legdocs/Assembly/Minutes/29L3S/231020Minutes.pdf"
    DEB = "https://docs.legassembly.sk.ca/legdocs/Assembly/Debates/29L3S/20231020Debates.pdf"

    def setUp(self):
        self._pdf = sk.pdf_text
        texts = {b"%PDF-min": fx("sk_minutes_231020.txt"), b"%PDF-deb": fx("sk_cover_231020.txt")}
        sk.pdf_text = lambda raw, pages=None: texts[raw]

    def tearDown(self):
        sk.pdf_text = self._pdf

    def test_the_proof_lands_in_the_store_with_its_day_roster(self):
        conn = db.init_db(db.connect(":memory:"))
        client = _Client({sk.ARCHIVE.format(DATE, DATE): fx("sk_archive_2023_10.html"),
                          self.MIN: "%PDF-min", self.DEB: "%PDF-deb"})
        ctx = Context(conn, client, "sk", since=DATE, until=DATE, log=lambda *a: None)
        stats = sk.collect(ctx, session="29-3")
        self.assertEqual((stats["records_read"], stats["divisions"], stats["tally_gaps"]), (1, 1, 0))
        row = conn.execute("SELECT division_key, bill_key, stage, yeas, nays, positions_ok, areas "
                           "FROM prov_divisions").fetchone()
        self.assertEqual(tuple(row), ("sk-29-3-2023-10-20-1", "sk-29-3/137", "Third Reading", 40, 12, 1, "[6]"))
        terms = conn.execute("SELECT start, end, party FROM prov_member_terms WHERE member_key='scott-moe'").fetchall()
        self.assertEqual([tuple(t) for t in terms], [(DATE, DATE, "SP")])
        # the newest cover read is the sitting list, which the 5CA counts
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM prov_members WHERE sitting=1").fetchone()[0], 61)
        self.assertEqual(ctx.gaps, [])


class LayoutTests(unittest.TestCase):
    """28 March 2024: pypdf's default text prints the top of page 3, sixteen
    of the 41 Nays, after the Speaker's signature."""

    def setUp(self):
        self.resolver = sk.resolver_for(conn_from_cover("sk_cover_231020.txt", "2024-03-28", 29))
        self.vocab = sk._vocab(self.resolver.base)

    def parse(self, text):
        return sk.parse_minutes(sk.blocks_from_pdf(text, self.vocab))

    def tallies(self, ds):
        return [sk.resolve_division(d, self.resolver, "2024-03-28", 29)[1] for d in ds]

    def test_the_layout_text_reads_the_nays_the_default_loses(self):
        plain = self.parse(fx("sk_minutes_240328_plain.txt"))
        layout = self.parse(sk.unwrap_layout(fx("sk_minutes_240328_layout.txt")))
        self.assertTrue(sk.names_short(plain[0]))
        self.assertEqual(self.tallies(plain[0]), [False, True])
        self.assertEqual(self.tallies(layout[0]), [True, True])
        self.assertIs(sk.better_parse(plain, layout, self.tallies), layout)
        nays = layout[0][0]["nay_labels"]
        for label in ("Ross (Regina Rochdale)", "Ross (Prince Albert Northcote)", "Harrison (Meadow Lake)",
                      "Harrison (Cannington)", "Domotor"):
            self.assertIn(label, nays)

    def test_the_first_parse_stands_unless_the_layout_is_better(self):
        one, two = [[{"n": 1}, {"n": 2}]], [[{"n": 3}, {"n": 4}]]
        ok = lambda good: lambda ds: [d["n"] in good for d in ds]  # noqa: E731
        self.assertIs(sk.better_parse(one, two, ok({1, 4})), one)      # one gained, one lost
        self.assertIs(sk.better_parse(one, two, ok({1, 3})), one)      # no more than before
        self.assertIs(sk.better_parse(one, two, ok({1, 3, 4})), two)
        self.assertIs(sk.better_parse(one, [[{"n": 3}]], ok({3})), one)


class LabelAliasTests(unittest.TestCase):
    """Saskatchewan reads the reviewed label aliases (config/prov_record.yaml)
    like every other province. Until 9 October 2026 it did not, so the
    'Barrett Kropf' alias did nothing and 5 May 2025's division failed its tally."""

    MINUTES = "https://docs.legassembly.sk.ca/legdocs/Assembly/Minutes/30L1S/20250505Minutes-HTML.htm"

    class Base:
        def resolve(self, raw, date, legislature=None, document=None):
            return (("barret-kropf", "surname") if raw == "Barret Kropf"
                    else (None, "unknown label {0!r}".format(raw)))

        def term_for(self, key, date, legislature=None):
            return {"party": "SP"} if key == "barret-kropf" and date >= "2024-11-01" else None

        def party_at(self, key, date, legislature=None):
            return "SP"

    def setUp(self):
        self.r = sk.resolver_for(None, base=self.Base())

    def test_the_committed_alias_is_loaded(self):
        self.assertIn(("Barrett Kropf", "barret-kropf", "2025-05-05"),
                      [(a["printed"], a["member"], a["date"]) for a in pn.load_aliases("sk")])

    def test_the_misprint_resolves_on_its_day_in_its_minutes(self):
        key, how = self.r.resolve("Barrett Kropf", "2025-05-05", 30, document=self.MINUTES)
        self.assertEqual(key, "barret-kropf")
        self.assertIn("alias (reviewed", how)

    def test_and_nowhere_else(self):
        self.assertIsNone(self.r.resolve("Barrett Kropf", "2025-05-06", 30, document=self.MINUTES)[0])
        self.assertIsNone(self.r.resolve("Barrett Kropf", "2025-05-05", 30, document="https://x/other.htm")[0])

    def test_the_division_tallies_with_it(self):
        raw = {"yea_labels": ["Barrett Kropf"], "nay_labels": [], "yeas": 1, "nays": 0}
        votes, ok, note = sk.resolve_division(raw, self.r, "2025-05-05", 30, document=self.MINUTES)
        self.assertTrue(ok, note)
        self.assertEqual([v["member_key"] for v in votes], ["barret-kropf"])
        # another day, the same Minutes: still a gap
        _v, ok, note = sk.resolve_division(raw, self.r, "2025-05-06", 30, document=self.MINUTES)
        self.assertFalse(ok)
        self.assertIn("unresolved 'Barrett Kropf'", note)


# -- bills: the Progress of Bills PDF and the texts (28 October 2026) ---------

def fxjson(name):
    import json
    return json.loads(fx(name))


def progress_rows():
    """prov_fetch.pdf_rows of the 30-2 Progress of Bills (5 October 2026),
    kept as JSON: [[(y, [(x0, x1, text)])]] per page."""
    return [[(y, [tuple(f) for f in frags]) for y, frags in page]
            for page in fxjson("sk_progress_of_bills_30_2_rows.json")]


class ProgressLinkTests(unittest.TestCase):
    def test_the_current_chart_is_taken_from_its_label(self):
        """The /media/<id>/ path changes with each upload; the older
        sessions' charts on the same page are labelled by session."""
        self.assertEqual(sk.progress_link(fx("sk_bills_page_trim.html")),
                         "https://www.legassembly.sk.ca/media/obro0uvn/progress-of-bills.pdf")

    def test_no_link_no_guess(self):
        self.assertIsNone(sk.progress_link("<a href='/media/x/progress-of-bills.pdf'>Bills</a>"))


class ProgressParseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.code, cls.items, cls.problems = sk.parse_progress(progress_rows())
        cls.by = {it["number"]: sk.bill_record(it, 30, 2, "https://pob")
                  for it in cls.items}

    def test_session_and_every_bill(self):
        self.assertEqual(self.code, "30-2")
        self.assertEqual(self.problems, [])
        self.assertEqual(len(self.items), 61)
        kinds = [it["kind"] for it in self.items]
        self.assertEqual(kinds.count("Government Bill"), 37)
        self.assertEqual(kinds.count("Private Members' Public Bill"), 24)
        self.assertEqual(self.items[0]["number"], "24")         # 30-2 numbering runs on from 30-1

    def stages(self, n):
        rec, problems = self.by[n]
        return [(s["stage"], s["date"]) for s in rec["stages"]], rec, problems

    def test_a_whole_row(self):
        stages, rec, problems = self.stages("24")
        self.assertEqual(stages, [("First Reading", "2025-10-28"), ("Second Reading", "2026-03-30"),
                                  ("Committee Report", "2026-04-22"), ("Third Reading", "2026-04-23"),
                                  ("Royal Assent", "2026-05-14")])
        self.assertEqual((rec["bill_key"], rec["title_en"], rec["sponsor"], rec["is_government"],
                          rec["royal_assent"], rec["latest_stage"], rec["page_url"]),
                         ("sk-30-2/24", "The Saskatchewan Internal Trade Promotion Act", "Warren Kaeding",
                          1, "2026-05-14", "Royal Assent", "https://pob"))
        self.assertEqual(rec["stages"][2]["committee"], "ECO")
        self.assertEqual(problems, [])

    def test_one_fragment_across_three_columns_is_cut_at_each_date(self):
        """Bill 42: 'Mar 10, 2026 Mar 11, 2026 Mar 12, ' is ONE fragment from
        x=548 to 694: the amendment date, third reading and assent."""
        stages, rec, problems = self.stages("42")
        self.assertIn(("Amended in Committee", "2026-03-10"), stages)
        self.assertEqual([d for s, d in stages if s == "Third Reading"], ["2026-03-11"])
        self.assertEqual(rec["royal_assent"], "2026-03-12")
        self.assertEqual(problems, [])

    def test_a_recommitted_bill_keeps_both_reports(self):
        stages, rec, _p = self.stages("43")
        self.assertEqual([d for s, d in stages if s == "Committee Report"], ["2026-04-28", "2026-05-11"])
        self.assertEqual([d for s, d in stages if s == "Third Reading"], ["2026-05-11"])
        self.assertEqual(rec["royal_assent"], "2026-05-14")

    def test_bilingual_title_and_wrapped_apostrophe(self):
        _s, rec, _p = self.stages("29")
        self.assertEqual(rec["title_en"], "The Tailgating Act")
        self.assertEqual(rec["title_fr"], "Loi sur les rassemblements d’avant-match")

    def test_a_private_members_bill_read_once(self):
        stages, rec, problems = self.stages("605")
        self.assertEqual(stages, [("First Reading", "2025-10-29")])
        self.assertEqual((rec["is_government"], rec["royal_assent"], rec["sponsor"]),
                         (0, None, "Kim Breckner"))
        self.assertEqual(problems, [])

    def test_split_dates(self):
        pieces = sk.split_dates((548.0, 694.0, "Mar 10, 2026 Mar 11, 2026 Mar 12, "))
        self.assertEqual([p[2].strip() for p in pieces], ["Mar 10, 2026", "Mar 11, 2026", "Mar 12,"])
        self.assertEqual(sk.split_dates((1.0, 2.0, "Mar 10, 2026")), [(1.0, 2.0, "Mar 10, 2026")])


class PublicationsTests(unittest.TestCase):
    def test_year_nodes_are_walked_not_typed(self):
        bills = sk.year_nodes(fxjson("sk_pub_category_1560_trim.json"), "2026")
        self.assertEqual([c["categoryId"] for c in bills], [6768, 6769])
        acts = sk.year_nodes(fxjson("sk_pub_category_1595_trim.json"), 2026)
        self.assertEqual([c["categoryId"] for c in acts], [6825, 6826])

    def test_products(self):
        got = {p["number"]: p for p in sk.parse_products(fxjson("sk_pub_products_6768.json"))}
        self.assertEqual((got["49"]["product_id"], got["49"]["title_en"]),
                         (128925, "The Income Tax Amendment Act, 2026"))
        self.assertEqual(got["56"]["title_en"], "The King’s Bench Amendment Act, 2026")
        self.assertTrue(got["56"]["title_fr"].startswith("Loi modificative"))
        ch = {p["number"]: p for p in sk.parse_products(fxjson("sk_pub_products_6825.json"))}
        self.assertEqual((ch["15"]["kind"], ch["15"]["title_en"]), ("Chapter", "The Defamation Act"))

    def test_an_en_dash_after_the_number(self):
        """The private members' bills of 2026 are listed 'Bill 612 \u2013 The
        Lower Power Bills and Car Insurance Act' (measured 28 October 2026)."""
        got = sk.parse_products([{"productId": 128948, "name": "Bill 612 \u2013 The Lower Power Bills "
                                                               "and Car Insurance Act"}])
        self.assertEqual([(p["number"], p["title_en"]) for p in got],
                         [("612", "The Lower Power Bills and Car Insurance Act")])

    def test_an_older_product_prints_its_type_with_a_space(self):
        """Product 30189 (Bill 612 of 2010) as the API answers: "PDF ", not
        "PDF"; 434 bills' texts were passed over for it (15 December 2026)."""
        product = {"productId": 30189, "productFormats": [
            {"productFormatId": 37165, "productFormatType": "PDF ", "isPrimary": True, "language": "English"}]}
        self.assertTrue(sk.pdf_format_url(product).endswith("/products/30189/formats/37165/download"))
        product["productFormats"][0]["productFormatType"] = "EPUB "
        self.assertIsNone(sk.pdf_format_url(product))

    def test_the_pdf_format(self):
        self.assertEqual(sk.pdf_format_url(fxjson("sk_pub_product_128925.json")),
                         "https://publications.saskatchewan.ca/api/v1/products/128925/formats/154709/download")


class _PubClient(_Client):
    """The bills page, the chart, the Publications API; every product's
    detail is the Bill 49 fixture with its own id, every PDF the Bill 49
    excerpt."""

    def __init__(self, pages):
        super().__init__(pages)
        self.downloads = []

    def get_text(self, url, feed, slug, archive=True, fallback_encoding=None):
        import json
        import re
        m = re.match(re.escape(sk.PUB_API) + r"/products/(\d+)$", url)
        if m:
            self.asked.append(url)
            d = fxjson("sk_pub_product_128925.json")
            d["productId"] = int(m.group(1))
            return json.dumps(d)
        return super().get_text(url, feed, slug, archive, fallback_encoding)

    def get_bytes(self, url, feed, slug, archive=True):
        if url.endswith("/download"):
            self.asked.append(url)
            self.downloads.append(url)
            return b"%PDF-text"
        return super().get_bytes(url, feed, slug, archive)


class BillCollectTests(unittest.TestCase):
    POB = "https://www.legassembly.sk.ca/media/obro0uvn/progress-of-bills.pdf"
    DAY = "2026-10-01"

    def setUp(self):
        self._rows, self._pdf = sk.pdf_rows, sk.pdf_text
        sk.pdf_rows = lambda raw, pages=None: progress_rows()
        text = fx("sk_pub_bill49_excerpt.txt")
        sk.pdf_text = lambda raw, pages=None: text
        api = sk.PUB_API
        lists = {c: "[]" for c in (6769, 6465, 6826, 6403, 6404)}
        lists.update({6768: fx("sk_pub_products_6768.json"), 6464: fx("sk_pub_products_6464.json"),
                      6825: fx("sk_pub_products_6825.json")})
        pages = {sk.BILLS_PAGE: fx("sk_bills_page_trim.html"), self.POB: "%PDF-pob",
                 api + "/categories/1560": fx("sk_pub_category_1560_trim.json"),
                 api + "/categories/1595": fx("sk_pub_category_1595_trim.json"),
                 sk.ARCHIVE.format(self.DAY, self.DAY): "<html></html>"}
        for cid, body in lists.items():
            pages[api + "/products?active=true&categoryId={0}".format(cid)] = body
        self.client = _PubClient(pages)
        self.conn = db.init_db(db.connect(":memory:"))
        # The fixtures are the 30-2 Progress of Bills (5 October 2026); the
        # current session moved on to 30-3 (7 November 2026).
        self._session, sk.CURRENT_SESSION = sk.CURRENT_SESSION, "30-2"

    def tearDown(self):
        sk.pdf_rows, sk.pdf_text = self._rows, self._pdf
        sk.CURRENT_SESSION = self._session

    def run_once(self):
        ctx = Context(self.conn, self.client, "sk", since=self.DAY, until=self.DAY, log=lambda *a: None)
        return sk.collect(ctx), ctx

    def bill(self, n):
        import json
        row = self.conn.execute("SELECT title_en, stages, royal_assent, page_url, text_url, text_read, "
                                "is_government FROM prov_bills WHERE bill_key=?",
                                ("sk-30-2/" + n,)).fetchone()
        return row and dict(zip(("title", "stages", "assent", "page", "text_url", "text_read", "gov"),
                                row[:1] + (json.loads(row[1]),) + tuple(row[2:])))

    def test_stages_texts_and_chapters(self):
        stats, ctx = self.run_once()
        self.assertEqual((stats["bills"], stats["bill_texts"], stats["bill_chapters"],
                          stats["bills_no_text_yet"]), (61, 37, 8, 24))
        # the final text: the chapter of the year of assent, by exact title
        b = self.bill("31")
        self.assertEqual(b["text_url"], sk.PUB_API + "/products/129803/formats/154709/download")
        self.assertEqual((b["text_read"], b["assent"], b["page"]), (1, "2026-05-14", self.POB))
        # no chapter titled exactly "The Co-operatives Act, 2025": the first-reading bill of 2025
        self.assertEqual(self.bill("44")["text_url"],
                         sk.PUB_API + "/products/127971/formats/154709/download")
        # an amending Act whose chapter list is empty: the bill, by number AND year
        self.assertIn("/products/128925/", self.bill("49")["text_url"])
        # a private member's bill with no text yet is stored, read on title, and is NOT a gap
        b = self.bill("605")
        self.assertEqual((b["text_read"], b["text_url"], b["gov"]), (0, None, 0))
        self.assertFalse([g for g in ctx.gaps if "/605" in g])
        self.assertFalse([g for g in ctx.gaps if "product(s) listed" not in g], ctx.gaps)

    def test_a_text_read_is_not_fetched_again(self):
        self.run_once()
        n = len(self.client.downloads)
        stats, _ctx = self.run_once()
        self.assertEqual(len(self.client.downloads), n)
        self.assertEqual(self.bill("31")["text_read"], 1)

    def test_a_reading_the_minutes_date_otherwise_is_a_gap(self):
        for date, n in (("2026-04-23", "24"), ("2026-03-10", "42")):
            ps.store_division(self.conn, {
                "division_key": ps.division_key("sk", 30, 2, date, "v{0}-third".format(n)), "prov": "sk",
                "legislature": 30, "session": 2, "date": date, "seq": "v", "kind": "voice",
                "bill_key": "sk-30-2/" + n, "stage": "Third Reading", "result": "agreed to",
                "source_url": "https://minutes"})
        self.conn.commit()
        stats, ctx = self.run_once()
        self.assertEqual(stats["bill_stage_disagreements"], 1)
        gaps = [g for g in ctx.gaps if "Minutes" in g]
        self.assertEqual(len(gaps), 1)
        self.assertIn("sk-30-2/42: the Progress of Bills dates Third Reading 2026-03-11, the Minutes 2026-03-10",
                      gaps[0])
        third = [s for s in self.bill("42")["stages"] if s["stage"] == "Third Reading"][0]
        self.assertEqual((third["status"], third["minutes_dates"]),
                         ("disagrees with the Minutes", ["2026-03-10"]))

    def test_every_host_is_spaced_two_seconds(self):
        set_to = {}
        self.client.set_host_throttle = lambda host, s: set_to.__setitem__(host, s)
        self.run_once()
        self.assertEqual(set_to, {h: 2.0 for h in ("www.legassembly.sk.ca", "docs.legassembly.sk.ca",
                                                   "publications.saskatchewan.ca")})

    def test_a_backfill_session_reads_no_chart(self):
        ctx = Context(self.conn, self.client, "sk", since=self.DAY, until=self.DAY, log=lambda *a: None)
        sk.collect(ctx, session="29-3")
        self.assertNotIn(sk.BILLS_PAGE, self.client.asked)


if __name__ == "__main__":
    unittest.main()


class StruckLabelTests(unittest.TestCase):
    """31 October 2019: the Minutes print Vermette among ten NDP yeas; the
    Hansard roll reads ten without him (struck_labels)."""

    class Stub:
        def resolve(self, label, date, legislature, document=None):
            return "k" + label, "stub"

        def party_at(self, key, date, legislature):
            return None

    YEAS = ["Meili", "Chartier", "Vermette", "Wotherspoon", "Sarauer", "McCall", "Forbes", "Beck", "Sproule",
            "Pedersen", "Rancourt"]

    def raw(self, yeas):
        return {"yeas": 10, "nays": 1, "yea_labels": yeas, "nay_labels": ["Moe"], "problem": None}

    def test_the_extra_name_is_struck(self):
        votes, ok, note = sk.resolve_division(self.raw(self.YEAS), self.Stub(), "2019-10-31", 28,
                                              reviewed=pn.ReviewedDivisions.load("sk"),
                                              division_key="sk-28-4-2019-10-31-1")
        self.assertTrue(ok, note)
        self.assertNotIn("Vermette", [v["raw_label"] for v in votes])

    def test_a_list_that_matches_its_count_is_left_alone(self):
        ten = [y for y in self.YEAS if y != "Pedersen"]
        votes, ok, note = sk.resolve_division(self.raw(ten), self.Stub(), "2019-10-31", 28,
                                              reviewed=pn.ReviewedDivisions.load("sk"),
                                              division_key="sk-28-4-2019-10-31-1")
        self.assertIn("Vermette", [v["raw_label"] for v in votes])
        self.assertIn("not used", note)
