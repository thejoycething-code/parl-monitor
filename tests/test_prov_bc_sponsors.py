"""British Columbia: the sponsor a bill's own first page prints, and pages
served in UTF-16."""

import argparse
import os
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import prov_classify as pc, prov_store as ps  # noqa: E402
from src.http import HttpClient  # noqa: E402
from src.ingest import prov_bc as bc  # noqa: E402
from tools import prov_bill_facts as facts  # noqa: E402

PAGE = """<style>p {{}}</style><p>FIRST READING</p><p>The following electronic version is for informational purposes
only.</p><p>The printed version remains the official version.</p><div>{0}<p>BILL {1} &#8212; 2009</p></div>"""


def test_who_presents_the_bill():
    minister = PAGE.format("<p>HONOURABLE MICHAEL DE JONG<br>ATTORNEY GENERAL<br>AND DEPUTY PREMIER</p>", "1")
    assert bc.first_page_sponsor(minister) == "MICHAEL DE JONG"
    assert bc.first_page_sponsor(PAGE.format("<p>MR. JORDAN STURDY</p>", "M 202")) == "JORDAN STURDY"
    assert bc.first_page_sponsor(PAGE.format("<p>MS. TERESA WAT</p>", "Pr 401")) == "TERESA WAT"


def test_nobody_or_two_is_nobody():
    assert bc.first_page_sponsor(PAGE.format("", "1")) is None
    assert bc.first_page_sponsor(PAGE.format("<p>MR. A BROWN</p><p>MS. C DOE</p>", "1")) is None
    assert bc.first_page_sponsor("<p>no such page</p>") is None


def test_a_utf16_page_is_read_as_words():
    class C(HttpClient):
        def __init__(self, raw):
            self.raw = raw

        def _fetch(self, *a, **k):
            return self.raw
    assert C("Tobacco é".encode("utf-16")).get_text("u", "f", "s") == "Tobacco é"
    assert C("Tobacco é".encode("utf-8")).get_text("u", "f", "s") == "Tobacco é"


def test_the_member_of_that_parliament_is_linked_and_a_utf16_text_tagged():
    conn = sqlite3.connect(":memory:")
    ps.ensure_schema(conn)
    conn.execute("INSERT INTO prov_members (prov, member_key, name) VALUES ('bc', '7', 'David Eby'), ('bc', '8', 'Mike de Jong')")
    conn.execute("INSERT INTO prov_member_terms (prov, member_key, legislature) VALUES ('bc', '7', 41), ('bc', '8', 39)")
    pages = {"u3": PAGE.format("<p>HONOURABLE DAVID R. P. EBY</p>", "3").encode("utf-16"),
             "u1": PAGE.format("<p>HONOURABLE MICHAEL DE JONG</p>", "1").encode("utf-8")}
    for leg, number, url, sponsor in ((41, "3", "u3", None), (39, "1", "u1", None), (41, "4", "u4", "Kept")):
        ps.store_bill(conn, {"bill_key": "bc-{0}-2/{1}".format(leg, number), "prov": "bc", "legislature": leg, "session": 2,
                             "number": number, "title_en": "Some Act", "text_url": url, "sponsor": sponsor})
    ctx = argparse.Namespace(conn=conn, dry_run=False, tax=pc.load_taxonomy(), log=lambda *_: None, stop=lambda: False,
                             bytes=lambda url, _slug: pages[url])
    assert facts.bc_sponsors(ctx) == 2
    assert conn.execute("SELECT number, sponsor, sponsor_key FROM prov_bills ORDER BY number").fetchall() == [
        ("1", "Michael De Jong", None), ("3", "David Eby", "7"), ("4", "Kept", None)]
