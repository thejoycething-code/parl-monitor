"""What a held state roll call was on (src/us_states_texts.py,
src/amendtext_uss.py, tools/us_states_texts.py; 20 December 2026). No network."""

import io
import os
import sqlite3
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import amendtext, db, us_states_texts as ust  # noqa: E402
from src import amendtext_uss  # noqa: E402
import us_states  # noqa: E402
import us_states_texts as tool  # noqa: E402


def doc(doc_id, note, kind="version", date=None, ord_=0, url=None):
    return {"doc_id": doc_id, "kind": kind, "note": note, "date": date, "ord": ord_,
            "url": url or "https://x.test/{0}.pdf".format(doc_id), "media_type": "application/pdf"}


# --- the amendment the motion names -----------------------------------------------------

def test_iowa_amendment_by_its_number():
    docs = [doc("a", "Amendment H-1027"), doc("b", "Amendment H-1028"), doc("c", "Introduced")]
    linked, missing = ust.link_amendments("ia", "Shall amendment H-1027 be adopted?", "lower", "2025-02-27", docs)
    assert [(k, d["doc_id"]) for k, d in linked] == [("H-1027", "a")] and missing == []


def test_an_amendment_to_an_amendment_names_both():
    docs = [doc("a", "Amendment S-3069"), doc("b", "Amendment S-3070")]
    linked, _ = ust.link_amendments("ia", "Shall amendment S-3070 to amendment S-3069 be adopted?", "upper",
                                    "2023-03-01", docs)
    assert [k for k, _ in linked] == ["S-3070", "S-3069"]


def test_colorado_numbers_repeat_and_the_date_settles():
    docs = [doc("a", "Amendment L.001", "document", "2026-03-10"),
            doc("b", "Amendment L.001", "document", "2026-04-15")]
    linked, _ = ust.link_amendments("co", "Adopt amendment L.001 (Attachment D).", "lower", "2026-04-15", docs)
    assert [d["doc_id"] for _, d in linked] == ["b"]
    linked, missing = ust.link_amendments("co", "Adopt amendment L.001", "lower", "2026-05-01", docs)
    assert linked == [] and missing == ["L.001"]           # not unique: a gap, never a guess


def test_wyoming_divided_parts_are_their_own_amendments():
    docs = [doc("a", "Amendment SF0097H3001 (3rd reading) - Representative Barlow (Divided)"),
            doc("b", "Amendment SF0097H3001.01 (3rd reading) - Representative Barlow (Corrected, Failed)")]
    linked, _ = ust.link_amendments("wy", "SF0097H3001.01: Amendment failed 17-43-0-0-0", "lower", None, docs)
    assert [d["doc_id"] for _, d in linked] == ["b"]


def test_illinois_concurrence_is_the_other_chambers_amendment():
    docs = [doc("h", "House Amendment 001"), doc("s", "Senate Amendment 001")]
    linked, _ = ust.link_amendments("il", "Concurrence, Amendment 1", "lower", None, docs)
    assert [d["doc_id"] for _, d in linked] == ["s"]
    linked, _ = ust.link_amendments("il", "Do Pass, Amendment 1", "lower", None, docs)
    assert [d["doc_id"] for _, d in linked] == ["h"]


def test_louisiana_and_states_with_no_rule():
    docs = [doc("a", "House Floor Amendment, #2260, Morrell, Adopted")]
    linked, _ = ust.link_amendments("la", "AMENDMENT # 2260 BY MORRELL, HB 484 BY CREWS (#619)", "lower", None, docs)
    assert [d["doc_id"] for _, d in linked] == ["a"]
    assert ust.amendment_keys("tn", "MOTION TO ADOPT AMENDMENT # 2 BY MITCHELL") == []


# --- the bill's own words --------------------------------------------------------------------

def test_digest_on_or_before_the_vote_else_the_version_of_the_day():
    docs = [doc("i", "Introduced", date="2025-01-10", ord_=0), doc("e", "Engrossed", date="2025-03-01", ord_=1),
            doc("am", "Amendment H-1", ord_=2), doc("fn", "Fiscal Note", "document", "2025-01-20"),
            doc("d1", "Digest of HB1 Original", "document", "2025-01-11"),
            doc("d2", "Digest of HB1 Engrossed", "document", "2025-03-02")]
    assert ust.choose_digest(docs, "2025-02-01")["doc_id"] == "d1"
    assert ust.choose_version(docs, "2025-02-01")["doc_id"] == "i"
    assert ust.choose_version(docs, "2025-03-05")["doc_id"] == "e"
    assert ust.choose_digest([d for d in docs if d["doc_id"] != "d1"], "2025-02-01") is None


def test_summaries():
    ca = ("AB 5 LEGISLATIVE COUNSEL'S DIGEST AB 5, as amended, Smith. Abortion: telehealth. Existing law ... "
          "This bill would require ... Digest Key Vote: majority The people of the State of California do enact")
    got, ok = ust.find_summary(ca)
    assert ok and got.startswith("AB 5, as amended, Smith.") and "Digest Key" not in got
    ia = ("Section 1. Text. EXPLANATION The inclusion of this explanation does not constitute agreement with "
          "the explanation's substance by the members of the general assembly. This bill establishes a parent's "
          "right to make decisions affecting the parent's child.")
    assert ust.find_summary(ia)[0].startswith("This bill establishes")
    numbered = "1 BE IT ENACTED BY THE GENERAL ASSEMBLY:\n2 SECTION 1. A school shall not require any pupil to\n3 do anything."
    got, ok = ust.find_summary(numbered)
    assert not ok and got.startswith("SECTION 1. A school shall not") and " 3 " not in got
    statute = "BE IT ENACTED: " + "x " * 5000 + "SUMMARY of the statute quoted in the bill " + "y " * 50
    assert ust.find_summary(statute)[1] is False             # a SUMMARY deep in the text is not the bill's


def test_document_text_reads_html_and_refuses_word():
    assert "Hello there" in ust.document_text(b"<html><body><p>Hello&nbsp;there</p></body></html>")
    try:
        ust.document_text(b"PK\x03\x04 word")
        raise AssertionError("a Word file was read")
    except ValueError:
        pass


# --- the bulk file's links -----------------------------------------------------------------

def _zip():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("IA/2025/IA_2025_bill_versions.csv",
                   "id,bill_id,note,date,classification,extras\nv1,ocd-bill/1,Introduced,,,{}\n"
                   "v2,ocd-bill/1,Amendment H-1027,,,{}\nv3,ocd-bill/2,Introduced,,,{}\n")
        z.writestr("IA/2025/IA_2025_bill_version_links.csv",
                   "id,media_type,url,version_id\nl1,application/pdf,https://x.test/HF1.pdf,v1\n"
                   "l2,text/html,https://x.test/HF1.html,v1\nl3,application/pdf,https://x.test/H1027.pdf,v2\n")
        z.writestr("IA/2025/IA_2025_bill_documents.csv",
                   "id,bill_id,note,date,classification,extras\nd1,ocd-bill/1,Fiscal note,2025-02-01,,{}\n")
        z.writestr("IA/2025/IA_2025_bill_document_links.csv",
                   "id,media_type,url,document_id\nk1,application/pdf,https://x.test/FN.pdf,d1\n")
    return zipfile.ZipFile(io.BytesIO(buf.getvalue()))


def test_documents_from_zip_keeps_asked_bills_html_first():
    got = us_states.documents_from_zip(_zip(), {"ocd-bill/1"})
    assert list(got) == ["ocd-bill/1"]
    by = {d["doc_id"]: d for d in got["ocd-bill/1"]}
    assert by["v1"]["url"] == "https://x.test/HF1.html" and by["v2"]["note"] == "Amendment H-1027"
    assert by["d1"]["kind"] == "document" and by["d1"]["date"] == "2025-02-01"


# --- the reader --------------------------------------------------------------------------

def _store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    conn.execute("INSERT INTO uss_bills (bill_id, bill_key, state, session, identifier, title, triage_score) "
                 "VALUES ('ocd-bill/1', 'IA/2025/HF1', 'ia', '2025', 'HF 1', 'Parental rights', 3)")
    for vid, motion, ok in (("v-am", "Shall amendment H-1027 be adopted?", 1), ("v-pass", "Shall the bill pass?", 2),
                            ("v-judged", "Shall the bill pass?", 1), ("v-untrusted", "Shall the bill pass?", 0)):
        conn.execute("INSERT INTO uss_votes (vote_id, bill_id, state, date, motion, chamber, positions_ok) "
                     "VALUES (?, 'ocd-bill/1', 'ia', '2025-03-01', ?, 'lower', ?)", (vid, motion, ok))
    conn.execute("INSERT INTO vote_verdicts (cc, division_key, with_us_side, basis, positions_version) "
                 "VALUES ('uss', 'v-judged', 'no', 'judge', '1')")
    us_states.store_documents(conn, "ocd-bill/1", [doc("v1", "Introduced", ord_=0), doc("v2", "Amendment H-1027", ord_=1)])
    return conn


class FakeClient:
    def __init__(self):
        self.asked = []

    def get_bytes(self, url, feed, slug, **kw):
        self.asked.append(url)
        if url.endswith("v2.pdf"):
            return b"<pre>House File 1 H-1027 Amend House File 1 by striking section 2.</pre>"
        return (b"<html><body>BE IT ENACTED: Section 1. Text. EXPLANATION This bill gives parents the "
                b"right to see their child's curriculum and to withdraw the child from sex education.</body></html>")


def test_reader_stores_the_amendment_and_the_bill_for_held_votes_only():
    conn = _store()
    client = FakeClient()
    out = amendtext.run(conn, amendtext_uss.UsStatesReader(client), log=lambda *a: None)
    assert sorted(o.key for o in out) == ["v-am", "v-pass"]     # judged and untrusted votes left alone
    texts = dict(conn.execute("SELECT division_key, texts FROM amendment_text WHERE cc='uss'"))
    assert '"Amendment H-1027"' in texts["v-am"] and "striking section 2" in texts["v-am"]
    assert "HF 1 text (Introduced)" in texts["v-pass"] and "Amendment H-1027" not in texts["v-pass"]
    assert "This bill gives parents the right" in texts["v-pass"]
    assert len(client.asked) == 2                                # each document read once
    from src import vote_verdicts as vv
    got = vv.amendment_texts(conn, "uss", {"key": "v-am"})
    assert got.startswith("Amendment H-1027: ") and "This bill gives parents" in got


def test_tool_fills_only_sessions_with_held_votes():
    conn = _store()
    conn.execute("DELETE FROM uss_documents")
    conn.execute("INSERT INTO uss_sessions (state, session, zip_url) VALUES ('ia', '2025', 'https://x.test/IA.zip')")
    assert [(s[0], s[1], s[3]) for s in tool.sessions_to_fill(conn)] == [("ia", "2025", 3)]

    class ZipClient:
        def get_bytes(self, url, feed, slug, **kw):
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w") as z:
                for n in _zip().namelist():
                    z.writestr(n, _zip().read(n))
            return buf.getvalue()
    done, bills, links = tool.fill(conn, ZipClient(), log=lambda *a: None)
    assert (done, bills, links) == (1, 1, 3)
    assert tool.sessions_to_fill(conn) == []


# --- Tennessee: linked by the printed header ----------------------------------------------

TN_COMMITTEE = "House Health 1\nAmendment No. 1 to HB0533\n\nTerry\nSignature of Sponsor\nAMEND Senate Bill No. 449*\n\nby deleting all language and substituting: SECTION 1. Committee text.\n"
TN_FLOOR = "Amendment No. 2 to HB0533\n\nBulso\nSignature of Sponsor\nAMEND Senate Bill No. 449*\n\nHouse Bill No. 533\n\nby deleting all language after the enacting clause and substituting: SECTION 1. Floor text.\n"
TN_FLOOR_SENATE = "Amendment No. 2 to SB0449\n\nBulso\nSignature of Sponsor\nby adding a section.\n"


def test_tennessee_motion_keys_and_headers():
    assert ust.tn_motion_keys("MOTION TO ADOPT  AMENDMENT # 2 BY BULSO PASSAGE ON THIRD CONSIDERATION") == [(2, "BULSO")]
    assert ust.tn_motion_keys("MOTION TO ADOPT AMENDMENT # 5 BY HILL M. PASSAGE") == [(5, "HILL")]
    assert ust.tn_motion_keys("Recommended for passage with amendment/s") == []
    assert ust.tn_header(TN_COMMITTEE) == (1, "TERRY", "House Health 1")
    assert ust.tn_header(TN_FLOOR) == (2, "BULSO", None)
    assert ust.tn_header("SECTION 1. No header here.\n") is None
    assert ust.tn_body(TN_FLOOR).startswith("by deleting all language")


def test_tennessee_links_only_one_floor_amendment_of_that_number_and_sponsor():
    docs = [doc("HA0183", "Amendment HA0183"), doc("HA0312", "Amendment HA0312"), doc("SA0107", "Amendment SA0107"),
            doc("cur", "Current Version")]
    assert [d["doc_id"] for d in ust.tn_candidates(docs, "lower")] == ["HA0183", "HA0312"]
    assert len(ust.tn_candidates(docs, None)) == 3
    headers = [(docs[0], ust.tn_header(TN_COMMITTEE)), (docs[1], ust.tn_header(TN_FLOOR))]
    assert ust.tn_match((2, "BULSO"), headers)["doc_id"] == "HA0312"
    assert ust.tn_match((1, "TERRY"), headers) is None            # a committee's amendment, not the floor's
    assert ust.tn_match((2, "BULSO"), headers + [(docs[2], ust.tn_header(TN_FLOOR_SENATE))]) is None   # two: none


def test_tennessee_reader_reads_headers_and_stores_the_floor_amendment():
    conn = db.init_db(sqlite3.connect(":memory:"))
    conn.execute("INSERT INTO uss_bills (bill_id, bill_key, state, session, identifier, title, triage_score) "
                 "VALUES ('ocd-bill/tn', 'TN/114/SB449', 'tn', '114', 'SB 449', 'Contraceptive protection', 3)")
    conn.execute("INSERT INTO uss_votes (vote_id, bill_id, state, date, motion, chamber, positions_ok) VALUES "
                 "('v-tn', 'ocd-bill/tn', 'tn', '2025-04-10', 'FLOOR VOTE: LAY ON THE TABLE MOTION TO ADOPT "
                 "AMENDMENT # 2 BY BULSO PASSAGE ON THIRD CONSIDERATION', 'lower', 1)")
    us_states.store_documents(conn, "ocd-bill/tn", [doc("HA0183", "Amendment HA0183", ord_=0),
                                                    doc("HA0312", "Amendment HA0312", ord_=1)])

    class TnClient:
        def get_bytes(self, url, feed, slug, **kw):
            return (TN_FLOOR if "HA0312" in url else TN_COMMITTEE).encode()

    amendtext_uss.ust.pdf_text, saved = (lambda raw, run=None: raw.decode()), amendtext_uss.ust.pdf_text
    try:
        out = amendtext.run(conn, amendtext_uss.UsStatesReader(TnClient()), log=lambda *a: None)
    finally:
        amendtext_uss.ust.pdf_text = saved
    assert [o.key for o in out] == ["v-tn"]
    texts = conn.execute("SELECT texts FROM amendment_text WHERE division_key='v-tn'").fetchone()[0]
    assert "Amendment No. 2 by Bulso" in texts and "Floor text" in texts and "Committee text" not in texts


def test_a_host_failing_three_reads_in_a_row_is_skipped_for_the_run():
    class Down:
        asked = []

        def get_bytes(self, url, feed, slug, **kw):
            self.asked.append(url)
            raise TimeoutError("timed out")

    client = Down()
    r = amendtext_uss.UsStatesReader(client)
    for i in range(5):
        body, why = r._text(doc("d{0}".format(i), "Introduced", url="https://slow.test/{0}.pdf".format(i)))
        assert body is None
    assert len(client.asked) == 3 and "skipped this run" in why
    r._text(doc("o", "Introduced", url="https://other.test/o.pdf"))
    assert len(client.asked) == 4                  # other hosts still asked


# --- South Carolina: the House Journal of the day ------------------------------------------

SC_JOURNAL = ("<html><body><p>Rep. HARRIS proposed the following Amendment No. 5 to H. 4760 (<a>Word version</a>) "
              "(LC-4760.VR0025H), which was tabled:</p><p>Amend the bill, as and if amended, SECTION 1, by striking "
              "Section 44-41-820(C) and inserting: (C) None of the following &amp; more.</p><p>Renumber sections to "
              "conform.</p><p>Amend title to conform.</p><p>Rep. HARRIS explained the amendment.</p>"
              "<p>Rep. JONES proposed the following Amendment No. 6 to H. 4760, which was adopted:</p>"
              "<p>Amend the bill by adding a section.</p><p>Amend title to conform.</p></body></html>")


def test_south_carolina_house_amendment_from_the_journal_of_the_day():
    assert ust.sc_motion_amendment("Table Amendment 5") == 5
    assert ust.sc_motion_amendment("Passage of Bill") is None
    assert ust.sc_journal_url("lower", "2026-02-04") == "https://www.scstatehouse.gov/sess126_2025-2026/hj26/20260204.htm"
    assert ust.sc_journal_url("lower", "2023-05-17") == "https://www.scstatehouse.gov/sess125_2023-2024/hj23/20230517.htm"
    got = ust.sc_amendment_text(SC_JOURNAL, "H 4760", 5)
    assert got.startswith("Amend the bill, as and if amended") and got.endswith("Amend title to conform.")
    assert "& more" in got and "explained" not in got and "adding a section" not in got
    assert ust.sc_amendment_text(SC_JOURNAL, "H 4760", 7) is None
    assert ust.sc_amendment_text(SC_JOURNAL, "S 4760", 5) is None


def test_plain_http_links_are_asked_over_https():
    class Rec:
        asked = []

        def get_bytes(self, url, feed, slug, **kw):
            self.asked.append(url)
            return b"<html>SECTION 1. Text.</html>"

    client = Rec()
    r = amendtext_uss.UsStatesReader(client)
    body, why = r._text(doc("d", "Introduced", url="http://www.capitol.tn.gov/Bills/111/Bill/HB1.pdf"))
    assert client.asked == ["https://www.capitol.tn.gov/Bills/111/Bill/HB1.pdf"] and "SECTION 1" in body


def test_hawaii_documents_come_from_the_data_host_and_read_as_windows_1252():
    class Rec:
        asked = []

        def get_bytes(self, url, feed, slug, **kw):
            self.asked.append(url)
            return "<html><body>SECTION 1. The purpose of this Act is to protect women\u2019s health.</body></html>".encode("cp1252")

    client = Rec()
    r = amendtext_uss.UsStatesReader(client)
    body, _ = r._text(doc("d", "SB1", url="https://www.capitol.hawaii.gov/session2017/bills/SB501_.HTM"))
    assert client.asked == ["https://data.capitol.hawaii.gov/session2017/bills/SB501_.HTM"]
    assert "women\u2019s health" in body
