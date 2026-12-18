"""EU verbatim reports of 2019-21 from archived copies (18 December 2026)."""

import json
import os
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db  # noqa: E402
import eu_cre_wayback as w  # noqa: E402

PAGE = '''<a name="3-010-0000"></a>
<table><tr><td><p class="contents"><img src="/doceo/data/img/arrow_summary.gif" />  <span class="doc_subtitle_level1_bis"><span class="bold">Presidente. &#8211;</span></span>   L'ordine del giorno reca la discussione.</p></td></tr></table>
<a name="3-011-0000"></a>
<table><tr><td><p class="contents"><img src="/doceo/data/img/arrow_summary.gif" align="absmiddle" alt="" />  <span class="doc_subtitle_level1_bis"><span class="bold">Nikolina Brnjac,</span></span>   <span class="italic">President-in-Office of the Council</span><span class="bold">.</span> \u2013 Mr President, thank you for this opportunity to discuss abortion.</p>
<p class="contents">As Prime Minister Plenkovi&#263; told you yesterday.</p></td></tr></table>
<a name="3-012-0000"></a>
<p class="contents"><span class="bold">Anna Smith, on behalf of the ECR Group.</span> \u2013 The next item is nothing.</p>
'''


class FakeClient:
    def __init__(self, pages):
        self.pages = pages

    def get_bytes(self, url, feed, slug, timeout=None, archive=True):
        from src.http import FetchError
        if "/cdx/" in url:
            items = [k for k in self.pages if "-ITM-" in k and k.split("-ITM-")[0] in url]
            return json.dumps([["original"]] + [["http://x/doceo/document/" + k + "_EN.html"]
                                                for k in items]).encode()
        for date, page in self.pages.items():
            if date in url:
                return page.encode("utf-8")
        raise FetchError(url, feed, slug, 1, "HTTP 404")


def test_contributions_strip_the_speaker_and_join_paragraphs():
    c = w.contributions(PAGE)
    assert c["3-011-0000"] == ("Mr President, thank you for this opportunity to discuss abortion. "
                               "As Prime Minister Plenković told you yesterday.")
    assert c["3-010-0000"] == "L'ordine del giorno reca la discussione."


def _turn(conn, ref, pid, date, debate, url=None):
    conn.execute("INSERT INTO eu_debate_turns (reference, person_id, date, debate, url, areas, "
                 "matched_terms, tier, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?)",
                 (ref, pid, date, debate, url, "[1]", "[]", 1, "2026-12-17", "2026-12-17"))


def test_run_stores_words_under_the_turns_person_and_logs_missing_days():
    conn = db.init_db(sqlite3.connect(":memory:"))
    _turn(conn, "P9_CRE-REV(2020)01-15(3-011-0000)", "197", "2020-01-15", "Abortion in Europe")
    _turn(conn, "P9_CRE-REV(2020)01-15(3-099-0000)", "198", "2020-01-15", "Abortion in Europe")
    _turn(conn, "P9_CRE(2020)02-12(2-001-0000)", "199", "2020-02-12", "Abortion in Europe")
    _turn(conn, "P8_CRE-REV(2017)11-16(3-012-0000)", "200", "2017-11-16", "Abortion in Europe")
    _turn(conn, "P7_CRE-REV(2014)03-12(9.9)", "201", "2014-03-12", "Abortion in Europe")
    turns, stored, gaps = w.run(conn, FakeClient({"CRE-9-2020-01-15": PAGE, "CRE-8-2017-11-16": PAGE}), "2026-12-18",
                                log=lambda *a: None)
    assert (turns, stored) == (4, 1)          # the 7th term's reference has no anchor
    # 8th term: 'The next item...' is the chair's procedural line, skipped
    row = conn.execute("SELECT speech_id, person_id, excerpt FROM eu_speeches").fetchone()
    assert row[0] == "CRE-9-2020-01-15-3-011-0000" and row[1] == "197"
    assert row[2].startswith("Mr President")
    assert any("2020-02-12" in g for g in gaps) and any("1 contribution" in g for g in gaps)


def test_a_report_cut_short_is_completed_from_its_items():
    conn = db.init_db(sqlite3.connect(":memory:"))
    _turn(conn, "P8_CRE-REV(2016)03-08(2-381-0000)", "300", "2016-03-08", "Abortion in Europe")
    cut = PAGE[:PAGE.index('<a name="3-011-0000">')]          # the Archive kept the first part
    item = ('<a name="2-381-0000"></a><p class="contents"><span class="bold">Anna Maria '
            'Corazza Bildt (PPE).</span> \u2013 Fru talman! Abort.</p>')
    client = FakeClient({"CRE-8-2016-03-08-ITM-012": item, "CRE-8-2016-03-08": cut})
    turns, stored, gaps = w.run(conn, client, "2026-12-18", log=lambda *a: None)
    assert (turns, stored, gaps) == (1, 1, [])
    assert conn.execute("SELECT excerpt FROM eu_speeches").fetchone()[0] == "Fru talman! Abort."


def test_seventh_term_reads_the_sides_page_by_the_links_anchor():
    conn = db.init_db(sqlite3.connect(":memory:"))
    _turn(conn, "P7_CRE-REV(2014)03-12(9.9)", "400", "2014-03-12", "Abortion in Europe",
          "http://www.europarl.europa.eu/sides/getDoc.do?pubRef=-//EP//TEXT+CRE+20140312+ITEM-"
          "009-09+DOC+XML+V0//EN&language=EN&query=INTERV&detail=3-303-000")
    page = ('<a name="3-303-000"></a><p class="contents"><span class="bold">Anna Z\u00e1borsk\u00e1 '
            '(PPE).</span> \u2013 Pani predsedaj\u00faca, potraty.</p>')
    turns, stored, gaps = w.run(conn, FakeClient({"20140312": page}), "2026-12-18",
                                log=lambda *a: None)
    assert (turns, stored, gaps) == (1, 1, [])
    assert conn.execute("SELECT speech_id FROM eu_speeches").fetchone()[0] == \
        "CRE-7-2014-03-12-3-303-000"


def test_short_anchors_of_2010_and_early_eighth_term_are_read():
    conn = db.init_db(sqlite3.connect(":memory:"))
    _turn(conn, "P7_CRE(2010)12-14(7)", "401", "2010-12-14", "Abortion in Europe",
          "http://www.europarl.europa.eu/sides/getDoc.do?pubRef=-//EP//TEXT+CRE+20101214+ITEM-007"
          "+DOC+XML+V0//EN&language=EN&query=INTERV&detail=2-097")
    _turn(conn, "P8_CRE-REV(2015)05-27(1-234-000)", "402", "2015-05-27", "Surrogacy",
          "http://www.europarl.europa.eu/doceo/document/CRE-8-2015-05-27-INT-1-234-000_IT.html")
    old = ('<a name="2-097"></a><p class="contents"><span class="bold">Anna Z\u00e1borsk\u00e1 '
           '(PPE).</span> \u2013 Madam President, abortion is not a human right.</p>')
    eighth = ('<a name="1-234-000"></a><p class="contents"><span class="bold">Jan Novak '
              '(ECR).</span> \u2013 Surrogacy exploits women.</p>')
    turns, stored, gaps = w.run(conn, FakeClient({"20101214": old, "2015-05-27": eighth}),
                                "2026-12-18", log=lambda *a: None)
    assert stored == 2, (turns, stored, gaps)
    assert {r[0] for r in conn.execute("SELECT speech_id FROM eu_speeches")} == {
        "CRE-7-2010-12-14-2-097", "CRE-8-2015-05-27-1-234-000"}
