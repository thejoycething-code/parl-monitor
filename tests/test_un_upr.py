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


GROUPED = """ II. Recommendations accepted: 3
125.5, 125.8, 125.9.
 III. Recommendations not accepted: 2
125.1, 125. 2.
 V. Rationale for accepting recommendations
3. The Government will continue. (125.5, 125.1)
"""

PROSE = """1. Kazakhstan noted the following recommendations:
 I. Recommendations Nos. 140.1\u2013140.3 relating to international obligations
4. However, acceptance of these recommendations would provoke a negative public response.
 X. Recommendations Nos. 140.14 and 140.15 relating to cooperation
"""

SECTIONS = """4. Fifty recommendations were noted.
 III. International cooperation (140.17, 140.18 and 140.19)
21. All recommendations in this section were accepted.
 X. Violence against women (140.69, 140.92 and 140.227)
36. All recommendations in this section were accepted with the exception of
recommendation No. 140.227.
38. Recommendations 140.71 and 140.89 were accepted.
39. Recommendations 140.72 and 140.73 were noted.
\u2022 Rec. 140.110: the State accepts the segment of the recommendation on health.
40.1: Noted.
"""


def test_addendum_shapes_beyond_the_table():
    from src.ingest import un_upr
    g = un_upr.answers(GROUPED)
    assert g == {"125.5": "supported", "125.8": "supported", "125.9": "supported",
                 "125.1": "noted", "125.2": "noted"}
    p = un_upr.answers(PROSE, prefix="140")
    assert set(p.values()) == {"noted"} and set(p) == {"140.1", "140.2", "140.3", "140.14", "140.15"}
    s = un_upr.answers(SECTIONS, prefix="140")
    assert s["140.17"] == s["140.69"] == s["140.71"] == "supported"
    assert s["140.72"] == "noted" and s["140.110"] == "partly supported"
    assert "140.227" not in s                     # excepted, its answer not given


def test_words_broken_by_the_pdf_are_mended():
    from src.ingest import un_upr
    got = un_upr.answers("4. Recommendations 115.1 and 115.2 do not enjoy our sup port.\n"
                         "5. Bahrain accep ts recommendation 115.3.\n"
                         "* The present document was not edited.\n", prefix="115")
    assert got == {"115.1": "noted", "115.2": "noted", "115.3": "supported"}


def test_short_numbers_and_bare_lists():
    from src.ingest import un_upr
    table = "\n".join("{0}. {1}".format(k, "Accepted" if k % 3 else "Not accepted") for k in range(1, 13))
    t = un_upr.answers(table + "\n6. Accepted in part\n", prefix="152")
    assert t["152.1"] == "supported" and t["152.3"] == "noted"
    bare = ("Recommendations that enjoy the support of the Government\n"
            "Recommendations 8, 32, 38, 39, 40 and 41.\n"
            "Recommendations that have been noted by the Government\n"
            "Recommendations 1, 2, 3, 4, 5 and 6.\n")
    b = un_upr.answers(bare, prefix="152")
    assert b["152.32"] == "supported" and b["152.41"] == "supported" and b["152.6"] == "noted"
    assert un_upr.answers("Recommendation 44.1 was taken under advisement.", prefix="44") == {"44.1": "noted"}


def test_row_numbers_clauses_approved_and_status_lines():
    guinea = "No. Recommendation No. Position of Guinea\n89. 125.90 Accepted\n90. 125.91 Not accepted\n"
    got = un_upr.answers(guinea, prefix="125")
    assert got["125.90"] == "supported" and got["125.91"] == "noted"
    russia = ("8. The Russian Federation accepted 2 recommendations (35.4, 35.7) and did not "
              "accept 2 (35.1, 35.2). Russia intends to continue.")
    got = un_upr.answers(russia, prefix="35")
    assert got == {"35.4": "supported", "35.7": "supported", "35.1": "noted", "35.2": "noted"}
    uae = ("5. The following recommendations have been approved: 141.19, 141.41.\n"
           "6. The United Arab Emirates have taken note of the following recommendations: 141.1, 141.2.\n")
    got = un_upr.answers(uae, prefix="141")
    assert got["141.19"] == "supported" and got["141.1"] == "noted"
    table = ("119.12  See to it that changes uphold freedoms (Australia)\nApproved\n"
             "119.13  Refrain from adopting the bill (Canada)\nNoted\n")
    got = un_upr.answers(table, prefix="119")
    assert got["119.12"] == "supported" and got["119.13"] == "noted"


def test_lists_over_lines_headings_and_lists_under_headings():
    singapore = ("30.95; 30.96 \nSupported  \n30.109; 30.110; \n30.187; 30.255 \nSupported  \n"
                 "30.111; 30.112 Noted Freedom of religion is guaranteed.\n135.8 x\n")
    got = un_upr.answers(singapore, prefix="30")
    assert {k: got[k] for k in ("30.95", "30.187", "30.255", "30.111")} == {
        "30.95": "supported", "30.187": "supported", "30.255": "supported", "30.111": "noted"}
    burkina = ("  Recommendations \n  Accepted \n 133.1, 133.2, \n133.3, 133.7. \n  Noted \n 133.8, 133.9. \n")
    got = un_upr.answers(burkina, prefix="133")
    assert got["133.1"] == got["133.7"] == "supported" and got["133.8"] == "noted"
    china = ("14. 22.309: China will place emphasis on control.\n III. Noted \n"
             "15. 22.1-22.3, 22.6: The date depends on conditions.\n17. 22.51: Decisions are made by countries.\n")
    got = un_upr.answers(china, prefix="22")
    assert got["22.2"] == got["22.6"] == got["22.51"] == "noted"
    latvia = "135.8 Supported/noted Noted: Ratify the protocol. \nSupported: Maintain efforts.\n"
    assert "135.8" not in un_upr.answers(latvia, prefix="135")


def test_position_before_number_and_response_lines():
    oman = "Comments Position of Oman Recommendation\n" + "".join(
        " {0} 131.{1} \n".format("Noted" if k % 3 == 0 else "Accepted", k) for k in range(1, 13))
    got = un_upr.answers(oman, prefix="131")
    assert got["131.3"] == "noted" and got["131.4"] == "supported"
    gambia = ("12. Recommendation 109.51\u2013109.53: That The Gambia repeals all provisions.\nResponse \nRejected. \n"
              "13. Recommendation 109.57 and 109.58: Review the amendments.\nResponse \nNoted. \n")
    got = un_upr.answers(gambia, prefix="109")
    assert got["109.52"] == got["109.57"] == got["109.58"] == "noted"


def test_unlisted_recommendations_supported_by_the_addendums_own_count():
    text = ("1. Kazakhstan noted 3 recommendations because they contradict the laws in force.\n"
            "3. Kazakhstan noted the following recommendations:\n I. Recommendations Nos. 140.1\u2013140.2 relating to treaties\n"
            " IX. Recommendations Nos. 168 relating to education\n")
    found = un_upr.answers(text, prefix="140")
    assert found == {"140.1": "noted", "140.2": "noted", "140.168": "noted"}
    assert un_upr.unlisted_status(text, found, "140") == "supported (by count)"
    assert un_upr.unlisted_status(text, {"140.1": "noted"}, "140") is None
