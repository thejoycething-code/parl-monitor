import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, ROOT)

import pull_seat_results as psr  # noqa: E402

BOXES = """
{{Infobox UK constituency main|name=Blackburn}}
{{Election box begin | title=[[October 1974 United Kingdom general election|General election October 1974]]: Blackburn<ref>x</ref>}}
{{Election box winning candidate with party link|party=Labour Party (UK)|candidate=[[Barbara Castle]]|votes=20,247|percentage=51.5|change=+3.1}}
{{Election box candidate with party link|party=Conservative Party (UK)|candidate=John Smith|votes=12,595|percentage=32.1|change={{steady}}}}
{{Election box majority|votes=7,652|percentage=19.4|change=}}
{{Election box turnout|votes=39,312|percentage=74.2|change=}}
{{Election box end}}
{{Election box begin | title=[[1906 United Kingdom general election|General election 1906]]: Blackburn (2 seats)}}
{{Election box winning candidate with party link|party=Conservative Party (UK)|candidate=Harry Hornby|votes=10,291|percentage=25.1}}
{{Election box winning candidate with party link|party=Labour Party (UK)|candidate=Philip Snowden|votes=10,282|percentage=25.0}}
{{Election box candidate with party link|party=Liberal Party (UK)|candidate=A. Liberal|votes=8,000|percentage=19.5}}
{{Election box end}}
{{Election box begin | title=[[2024 United Kingdom general election|General election 2024]]: Blackburn}}
{{Election box winning candidate with party link|party=Independent politician|candidate=Adnan Hussain|votes=10,518}}
{{Election box end}}
"""

CSV = (
    "Constituency name,Constituency geographic code,Election polling date,Election is by-election,"
    "Candidate given name,Candidate family name,Main party name,Candidate is standing as independent,"
    "Candidate is standing as Commons Speaker,Candidate vote count,Candidate vote share,Candidate vote change,"
    "Candidate result position,Electorate,Election valid vote count,Majority,Election URL\n"
    "Mid Buckinghamshire,E14001360,2024-07-04,false,Greg,Smith,Conservative,false,false,20000,0.4,-0.1,1,80000,50000,5000,u\n"
    "Mid Buckinghamshire,E14001360,2024-07-04,false,Greg,Smith,Independent,true,false,300,0.006,,5,80000,50000,,u\n"
)


class SeatResults(unittest.TestCase):
    def test_wikipedia_boxes(self):
        res = psr.wiki_results(BOXES)
        self.assertEqual(sorted(res), ["1906", "2024", "Oct 1974"])
        oct74 = res["Oct 1974"]
        self.assertEqual(oct74["majority"], 7652)
        self.assertEqual(oct74["turnout"], 39312)
        top = oct74["rows"][0]
        self.assertEqual((top["candidate"], top["party"], top["votes"], top["elected"]), ("Barbara Castle", "Labour Party", 20247, 1))
        self.assertEqual(oct74["rows"][1]["elected"], 0)
        # a two-member borough elected two
        self.assertEqual(sum(r["elected"] for r in res["1906"]["rows"]), 2)

    def test_election_labels(self):
        self.assertEqual(psr.election_label("[[x|General election February 1974]]: Y"), "Feb 1974")
        self.assertEqual(psr.election_label("General election December 1910: Y"), "Dec 1910")
        self.assertIsNone(psr.election_label("By-election 1962: Y"))

    def test_parliament_rows_keep_namesakes(self):
        rows = psr.parliament_rows("﻿" + CSV, "2024")
        self.assertEqual([(r["candidate"], r["party"], r["position"], r["elected"]) for r in rows],
                         [("Greg Smith", "Conservative", 1, 1), ("Greg Smith", "Independent", 5, 0)])
        self.assertEqual(rows[0]["share"], 40.0)

    def test_article_must_show_the_winner(self):
        text = "{{Infobox UK constituency main}} {{Election box begin}} Emma Lewell won"
        self.assertTrue(psr._usable(text, "Emma Lewell-Buck"))
        self.assertFalse(psr._usable(text, "Someone Else"))
        self.assertFalse(psr._usable("{{Election box begin}} Lewell", "Emma Lewell"))


if __name__ == "__main__":
    unittest.main()
