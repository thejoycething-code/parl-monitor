"""Prince Edward Island's archived bill pages (src/ingest/prov_pe_bills.py)."""

import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src import db, prov_classify as pc  # noqa: E402
from src.ingest import prov_pe_bills as pb  # noqa: E402

# The page of Bill 10 of 65-1, as the Wayback Machine kept it, cut to the parts read.
PAGE = """<P>The following is information about <B>Bill No. 10, An Act to Amend the Tobacco Sales and Access Act</B>, promoted during
the <B>First Session</B> of the <B>65th General Assembly</B>  of the Prince Edward Island <A HREF="/index.php">Legislative Assembly</A>.<BR>
<TABLE><TR VALIGN=TOP> <TD class=onebillleft><B>Promoted by:</B></TD> <TD class=onebillright>Hon. Doug Currie<BR> </TD> </TR>
<TR VALIGN=TOP> <TD class=onebillleft><B>First Reading:</B></TD>
 <TD class=onebillright>June  9, 2015 <BR><a href="pdf_first/65/1/bill-10.pdf">Read <B>First Reading</B> Legislation</a><BR></TD> </TR>
<TR VALIGN=TOP> <TD class=onebillleft><B>In Committee:</B></TD> <TD class=onebillright> July  2, 2015<BR> July  3, 2015<BR> </TD> </TR>
<TR VALIGN=TOP> <TD class=onebillleft><B>Third Reading:</B></TD> <TD class=onebillright></TD> </TR>
<TR VALIGN=TOP> <TD class=onebillleft><B>Amended:</B></TD> <TD class=onebillright>No</TD> </TR></TABLE>"""


class ArchivedBills(unittest.TestCase):
    def test_a_page_gives_the_bill_its_promoter_and_the_days_it_moved(self):
        self.assertEqual(pb.parse_bill_page(PAGE), {
            "number": "10", "title": "An Act to Amend the Tobacco Sales and Access Act", "legislature": 65, "session": 1,
            "sponsor": "Hon. Doug Currie", "stages": [
                {"stage": "First Reading", "date": "2015-06-09", "status": "passed"},
                {"stage": "Committee of the Whole", "date": "2015-07-03", "status": "passed"}]})
        self.assertIsNone(pb.parse_bill_page("<html>Please verify you are human</html>"))

    def test_only_a_page_that_names_its_own_bill_is_stored(self):
        conn = db.init_db(db.connect(":memory:"))
        ctx = mock.Mock(conn=conn, tax=pc.load_taxonomy(), gaps=[])
        ctx.gap = ctx.gaps.append
        with tempfile.TemporaryDirectory() as folder:
            with open(os.path.join(folder, "captures.json"), "w") as fh:
                json.dump([[65, 1, n, "20160327191028", "http://x/onebill.php?number={0}".format(n)] for n in (10, 11, 12)], fh)
            for n in (10, 11):      # 11 holds Bill 10's page; 12 is not fetched yet
                with open(os.path.join(folder, "65-1-{0}.html".format(n)), "w") as fh:
                    fh.write(PAGE)
            with open(os.path.join(folder, "65-1-10.pdf"), "wb") as fh:
                fh.write(b"x")
            with mock.patch.object(pb, "pdf_text", return_value="2015 BILL NO. 10 An Act to Amend the Tobacco Sales"):
                self.assertEqual(pb.store_kept(ctx, pc.load_watchlist("pe"), folder), (1, 1))
        self.assertEqual(len(ctx.gaps), 1)
        row = conn.execute("SELECT bill_key, sponsor, latest_stage, text_read, page_url FROM prov_bills").fetchall()
        self.assertEqual([tuple(r) for r in row], [(
            "pe-65-1/10", "Hon. Doug Currie", "Committee of the Whole", 1,
            "https://web.archive.org/web/20160327191028id_/http://x/onebill.php?number=10")])


if __name__ == "__main__":
    unittest.main()
