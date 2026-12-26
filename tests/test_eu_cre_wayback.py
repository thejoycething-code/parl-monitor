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


# --from-report (26 December 2026): turns listed from the report itself.
REPORT = ('<td class="doc_title"><img src="/x.gif" /> 1. Opening of the sitting</td>'
          '<a name="2-004-0000"></a><p class="contents"><span class="italic">(The sitting opened)</span></p>'
          '<td align="left" class="doc_title"><img src="/x.gif" /> 2. Abortion in Europe (debate)</td>'
          '<a name="2-005-0000"></a><p class="contents"><span class="doc_subtitle_level1_bis">'
          '<span class="bold">President. \u2013</span></span> The next item is the debate.</p>'
          '<a name="2-006-0000"></a><p class="contents"><span class="doc_subtitle_level1_bis">'
          '<span class="bold">Gunnar H\u00f6kmark, </span></span>  <span class="italic">on behalf of '
          'the PPE Group</span><span class="bold">.</span> \u2013 Mr President, abortion is not a '
          'human right.</p>'
          '<a name="2-007-0000"></a><p class="contents"><span class="bold">Anna Smith (ECR).</span>'
          ' \u2013 Abortion again.</p>'
          '<td class="doc_title"><img src="/x.gif" /> 3. Fisheries (debate)</td>'
          '<a name="2-008-0000"></a><p class="contents"><span class="bold">Gunnar H\u00f6kmark '
          '(PPE).</span> \u2013 Fish quotas matter.</p></body></html>')


def test_report_turns_carry_their_item_title_and_speaker():
    rows = w.report_turns(REPORT)
    by = {a: (t, s) for a, t, s, _w in rows}
    assert by["2-006-0000"] == ("Abortion in Europe (debate)", "Gunnar H\u00f6kmark")
    assert by["2-007-0000"] == ("Abortion in Europe (debate)", "Anna Smith")
    assert by["2-008-0000"] == ("Fisheries (debate)", "Gunnar H\u00f6kmark")


def test_from_report_stores_meps_on_our_ground_under_the_same_key():
    conn = db.init_db(sqlite3.connect(":memory:"))
    conn.execute("INSERT INTO eu_meps (person_id, name, first_seen, last_seen) VALUES "
                 "('28124', 'Gunnar H\u00d6KMARK', 'x', 'x')")
    conn.execute("INSERT INTO eu_speeches (speech_id, person_id, date, debate, excerpt, areas, "
                 "matched_terms, tier, first_seen, last_seen) VALUES ('CRE-8-2018-01-16-2-006-0000',"
                 "'28124','2018-01-16','Abortion in Europe','old','[1]','[]',1,'2026-12-18','2026-12-18')")

    class Days(FakeClient):
        def get_bytes(self, url, feed, slug, timeout=None, archive=True):
            if "/cdx/" in url and "-ITM" not in url:
                return json.dumps([["original"], ["https://www.europarl.europa.eu/doceo/document/"
                                                  "CRE-8-2018-01-16_EN.html"],
                                   ["https://www.europarl.europa.eu/doceo/document/"
                                    "CRE-8-2018-01-16-ITM-002_EN.html"]]).encode()
            return super().get_bytes(url, feed, slug, timeout, archive)

    turns, stored, gaps = w.run_from_report(conn, Days({"CRE-8-2018-01-16": REPORT}), "2026-12-26",
                                            log=lambda *a: None)
    assert gaps == [] and turns == 2 and stored == 1      # Fisheries is off our ground
    rows = conn.execute("SELECT speech_id, person_id, debate, excerpt FROM eu_speeches").fetchall()
    assert len(rows) == 1                                  # updated, not duplicated
    # the stored row keeps its debate title; its words are refreshed
    assert rows[0][:3] == ("CRE-8-2018-01-16-2-006-0000", "28124", "Abortion in Europe")
    assert rows[0][3].startswith("Mr President, abortion")


def test_fold_ignores_accents_and_case():
    assert w.fold("Gunnar H\u00d6KMARK") == w.fold("Gunnar H\u00f6kmark") == "gunnar hokmark"


def test_the_day_index_asks_for_whole_day_files_only():
    url = w.DAYS.format(8, 2018)
    assert "filter=original:.*CRE-8-2018-[0-9][0-9]-[0-9][0-9]_EN%5C.html$" in url


def test_from_report_takes_the_term_of_its_range():
    assert (w.term_of("2012-03-12"), w.term_of("2018-01-15"), w.term_of("2020-01-15")) == ("7", "8", "9")


def test_the_day_index_is_asked_again_after_a_bad_gateway(monkeypatch):
    from src.http import FetchError
    monkeypatch.setattr(w, "INDEX_RETRY_WAIT", 0)
    calls = []

    class Flaky:
        def get_bytes(self, url, feed, slug, timeout=None, archive=True):
            calls.append(url)
            if len(calls) < 3:
                raise FetchError(url, feed, slug, 1, "HTTP 502")
            return json.dumps([["original"], ["https://www.europarl.europa.eu/doceo/document/"
                                              "CRE-8-2018-07-02_EN.html"]]).encode()

    assert w.sitting_days(Flaky(), "8", 2018, log=lambda *a: None) == ["2018-07-02"]
    assert len(calls) == 3


# The gate (26 December 2026): generic titles need two terms; a weak term alone needs its title.
def _tax():
    from src import filter as filt
    return (filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml")),
            filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml")))


def test_gate_asks_more_of_a_generic_title():
    tax, wl = _tax()
    assert not w.on_our_ground(tax, wl, "Explanations of vote", ["migration"])
    assert w.on_our_ground(tax, wl, "Explanations of vote", ["asylum", "refugee*"])
    assert not w.on_our_ground(tax, wl, "One-minute speeches (Rule 150)", ["abortion"])
    assert w.on_our_ground(tax, wl, "Abortion in Europe (debate)", ["abortion"])
    # a weak term alone, under a title that does not match: out
    assert not w.on_our_ground(tax, wl, "Situation in Belarus (debate)", ["freedom of expression"])
    assert not w.on_our_ground(tax, wl, "Explanations of vote", [])


def test_regate_clears_areas_and_keeps_every_row():
    conn = db.init_db(sqlite3.connect(":memory:"))
    rows = [("CRE-7-2011-03-24-4-278-500", "Explanations of vote", '["migration"]'),
            ("CRE-7-2011-02-15-2-455-000", "Asylum seekers in the EU (debate)", '["asylum"]'),
            ("CRE-7-2011-01-20-4-224-000", "Explanations of vote", '["religious freedom", "freedom of religion"]')]
    for sid, debate, terms in rows:
        conn.execute("INSERT INTO eu_speeches (speech_id, person_id, date, debate, excerpt, areas, "
                     "matched_terms, tier, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?)",
                     (sid, "1", sid[6:16], debate, "words", "[3]", terms, 2, "2026-12-26", "2026-12-26"))
    counts = w.regate(conn, "2026-12-26", years=("2011",), log=lambda *a: None)
    assert counts == {"2011": (3, 2)}
    got = dict(conn.execute("SELECT speech_id, areas || '/' || tier || '/' || matched_terms FROM eu_speeches"))
    assert len(got) == 3                                   # nothing deleted
    assert got["CRE-7-2011-03-24-4-278-500"] == '[]/0/["migration"]'
    assert got["CRE-7-2011-02-15-2-455-000"].startswith("[3]/2")
    assert w.regate(conn, "2026-12-26", years=("2011",), log=lambda *a: None) == {"2011": (2, 2)}


def test_a_written_explanations_minus_sign_is_stripped_with_its_author():
    page = ('<a name="4-278-500"></a><p class="contents"><span class="bold">Vilija '
            'Blinkevi\u010di\u016bt\u0117 (S&amp;D), </span><span class="italic">in writing</span>. '
            '\u2212 (LT) I voted in favour.</p>')
    assert w.contributions(page)["4-278-500"] == "(LT) I voted in favour."
