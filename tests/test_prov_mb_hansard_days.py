"""Which transcripts Manitoba's Hansard calendar gives
(src/ingest/prov_mb_hansard.py list_days): a dead whole-volume link beside its
parts, and two volumes of one date and part letter."""

import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.ingest import prov_mb as base  # noqa: E402
from src.ingest import prov_mb_hansard as mh  # noqa: E402

H = "https://www.gov.mb.ca/legislature/hansard/"


def days(session, links):
    """list_days over a calendar of [(date, path)]."""
    leg, sess = base.parse_session(session)
    ctx = mock.Mock()
    ctx.text.return_value = "<html>"
    with mock.patch.object(base, "session_pages", lambda *a: {(leg, sess): H + "s.html"}), \
            mock.patch.object(base, "list_hansard", lambda *a: []), \
            mock.patch.object(base, "parse_calendar", lambda *a: [(d, H + p + "#html", "HTML") for d, p in links]):
        return {d["key"]: d["summary"][len(H):] for d in mh.list_days(ctx, session)}


class Days(unittest.TestCase):
    def test_a_whole_volume_link_beside_its_parts_is_dropped(self):                     # 13 May 2024
        self.assertEqual(days("43-1", [("2024-05-13", "43rd_1st/vol_55/summary.html"),
                                       ("2024-05-13", "43rd_1st/vol_56/summary.html"),
                                       ("2024-05-14", "43rd_1st/vol_56a/summary_a.html"),
                                       ("2024-05-14", "43rd_1st/vol_56b/summary_b.html")]),
                         {"mb-43-1-2024-05-13": "43rd_1st/vol_55/summary.html",
                          "mb-43-1-2024-05-14-a": "43rd_1st/vol_56a/summary_a.html",
                          "mb-43-1-2024-05-14-b": "43rd_1st/vol_56b/summary_b.html"})

    def test_two_volumes_of_one_date_and_part_are_two_records(self):                    # 17 May 2011
        self.assertEqual(days("39-5", [("2011-05-17", "39th_5th/vol_46b/summary_b.html"),
                                       ("2011-05-17", "39th_5th/vol_47a/summary_a.html"),
                                       ("2011-05-17", "39th_5th/vol_47b/summary_b.html")]),
                         {"mb-39-5-2011-05-17-b": "39th_5th/vol_46b/summary_b.html",
                          "mb-39-5-2011-05-17-a": "39th_5th/vol_47a/summary_a.html",
                          "mb-39-5-2011-05-17-47b": "39th_5th/vol_47b/summary_b.html"})


if __name__ == "__main__":
    unittest.main()
