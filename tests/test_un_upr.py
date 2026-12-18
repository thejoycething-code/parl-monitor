"""Universal Periodic Review recommendations (src/ingest/un_upr.py, tools/un_upr.py)."""

import os
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db  # noqa: E402
from src.ingest import un_upr  # noqa: E402
import un_upr as tool  # noqa: E402

REPORT = """Human Rights Council
Twenty-fifth session
Report of the Working Group on the Universal
Periodic Review*
  Monaco

United Nations A/HRC/25/12
General Assembly Distr.: General
3 January 2014
5. The delegation said the following (Monaco):
89. The recommendations formulated during the interactive dialogue/listed below have been examined by
Monaco and enjoy the support of Monaco:
89.1 Ratify the Convention on the Rights of Persons with Disabilities (Togo);
89.2 Ensure access to safe and legal abortion
in all circumstances (Iceland) (Sweden);
90. The following recommendations will be examined by Monaco which will provide responses in due time:
90.1 Protect the family as the natural and fundamental unit of society (Egypt);
91. The recommendations below did not enjoy the support of Monaco:
91.1 Legalize same-sex marriage (Iceland);
92. All conclusions and/or recommendations contained in the present report reflect the position of the
submitting State(s).
Annex
"""


def test_recommendations_with_states_and_status():
    assert un_upr.reviewed_state(REPORT) == "Monaco"
    assert un_upr.report_date(REPORT) == "2014-01-03"
    got = un_upr.recommendations(REPORT)
    assert [(n, s, st) for n, w, s, st in got] == [
        ("89.1", ["Togo"], "supported"), ("89.2", ["Iceland", "Sweden"], "supported"),
        ("90.1", ["Egypt"], "examined"), ("91.1", ["Iceland"], "noted")]
    assert got[1][1] == "Ensure access to safe and legal abortion in all circumstances"


def test_only_reviews_and_our_ground_are_stored():
    conn = db.init_db(sqlite3.connect(":memory:"))
    reviews, kept, gaps = tool.run(conn, None, [25], "2026-12-18", log=lambda *a: None,
                                   text_of=lambda s: REPORT if s == "A/HRC/25/2" else
                                   ("Annual report of the High Commissioner" if s == "A/HRC/25/1" else ""))
    assert (reviews, gaps) == (1, [])
    rows = dict(conn.execute("SELECT number, by_states FROM un_upr_recs").fetchall())
    assert "89.1" not in rows                              # disabilities: not our ground
    assert rows["89.2"] == '["Iceland", "Sweden"]'


ADDENDUM = """Views on conclusions and/or recommendations
Recommendations Position of Monaco
 90.1 Noted
91.1 Supported
A/HRC/25/12/Add.1
"""


def test_addendum_answers_fill_examined_ones():
    assert un_upr.answers(ADDENDUM) == {"90.1": "noted", "91.1": "supported"}
    conn = db.init_db(sqlite3.connect(":memory:"))
    report = REPORT.replace("Protect the family as the natural and fundamental unit of society",
                            "Decriminalize abortion")
    tool.run(conn, None, [25], "2026-12-18", log=lambda *a: None,
             text_of=lambda s: {"A/HRC/25/2": report, "A/HRC/25/2/Add.1": ADDENDUM}.get(s, ""))
    rows = dict(conn.execute("SELECT number, status FROM un_upr_recs").fetchall())
    assert rows["90.1"] == "noted"                 # was 'examined'; the addendum answers it
    assert rows["91.1"] == "noted"                 # printed in the report already: kept


def test_a_damaged_pdf_is_a_gap_and_the_run_goes_on():
    from pypdf.errors import PdfReadError
    conn = db.init_db(sqlite3.connect(":memory:"))

    def text_of(s):
        if s == "A/HRC/25/1":
            raise PdfReadError("startxref not found")
        return REPORT if s == "A/HRC/25/2" else ""
    reviews, kept, gaps = tool.run(conn, None, [25], "2026-12-18", log=lambda *a: None,
                                   text_of=text_of)
    assert reviews == 1
    assert gaps == ["A/HRC/25/1: startxref not found"]
