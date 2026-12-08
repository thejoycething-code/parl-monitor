"""A re-render never overwrites a published brief sheet.

Christopher, 7 December 2026: re-rendering a brief into a sheet that already
exists duplicates each tab it fills as "v2 <tab> (<D Mon>)" (v3 when a v2
exists) and writes only there; tabs named v2, v3... are never touched.
"""

import datetime
import os
import sys
import unittest
import urllib.parse
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import publish_briefs_to_drive as pb

DAY = datetime.date(2026, 12, 7)


class VersionTitleTest(unittest.TestCase):

    def test_first_copy_is_v2_with_the_day(self):
        self.assertEqual(pb.version_tab_title("Campaign Narrative", ["Campaign Narrative"], DAY),
                         "v2 Campaign Narrative (7 Dec)")

    def test_next_version_counts_earlier_copies_of_any_date(self):
        existing = ["Campaign Narrative", "v2 Campaign Narrative (1 Dec)",
                    "v3 Campaign Narrative (4 Dec)", "v9 Other (1 Dec)"]
        self.assertEqual(pb.version_tab_title("Campaign Narrative", existing, DAY),
                         "v4 Campaign Narrative (7 Dec)")

    def test_long_tab_names_stay_inside_the_limit(self):
        title = pb.version_tab_title("x" * 99, [], DAY)
        self.assertLessEqual(len(title), 100)

    def test_versioned_tabs_are_recognised(self):
        self.assertTrue(pb.is_versioned("v2 AA Classical Series (7 Dec)"))
        self.assertTrue(pb.is_versioned("V3 Five Column Analysis (8 Dec)"))
        self.assertFalse(pb.is_versioned("Values"))
        self.assertFalse(pb.is_versioned("AA Classical Series"))


class FakeSheet:
    """Just enough of the Sheets and Drive APIs for publish_one(into=...)."""

    def __init__(self, titles):
        self.sheets = [{"title": t, "sheetId": i + 1} for i, t in enumerate(titles)]
        self.value_writes = []
        self.requests = []

    def api(self, token, url, payload=None, method=None):
        if "?fields=sheets.properties" in url:
            return {"sheets": [{"properties": dict(s)} for s in self.sheets]}
        if url.endswith("/values:batchUpdate"):
            self.value_writes.extend(payload["data"])
            return {}
        if url.endswith(":batchUpdate"):
            replies = []
            for req in payload["requests"]:
                self.requests.append(req)
                if "duplicateSheet" in req:
                    new = {"title": req["duplicateSheet"]["newSheetName"],
                           "sheetId": 100 + len(self.sheets)}
                    self.sheets.append(new)
                    replies.append({"duplicateSheet": {"properties": dict(new)}})
                else:
                    replies.append({})
            return {"replies": replies}
        if "/values/" in url:
            return {"values": []}
        if "/permissions" in url:
            return {}
        raise AssertionError("unexpected call " + url)


def rows_for(path):
    name = os.path.basename(path)
    if name == "s-narrative.csv":
        return [["CAMPAIGN NARRATIVE"], ["Hook", "new prose"]]
    if name == "s-5ca.csv":
        return [["Decision-Maker"], ["A Member", "for", "evidence"]]
    return []


class ReRenderTest(unittest.TestCase):

    def run_publish(self, titles, into="F1"):
        fake = FakeSheet(titles)
        with mock.patch.object(pb, "api", fake.api), \
                mock.patch.object(pb, "read_csv_rows", rows_for), \
                mock.patch.object(pb, "polish_5ca") as polish:
            file_id, detail = pb.publish_one("tok", "s", "Subject", into=into)
        return fake, file_id, detail, polish

    def written_tabs(self, fake):
        return {w["range"].split("'!")[0].lstrip("'") for w in fake.value_writes}

    def test_rerender_writes_only_new_v2_tabs(self):
        titles = ["AA Classical Series", "Five Column Analysis", "Campaign Narrative", "Values"]
        fake, file_id, detail, polish = self.run_publish(titles)
        self.assertEqual(file_id, "F1")
        today = datetime.date.today()
        stamp = "({0} {1})".format(today.day, today.strftime("%b"))
        self.assertEqual(self.written_tabs(fake),
                         {"v2 Five Column Analysis " + stamp, "v2 Campaign Narrative " + stamp})
        self.assertFalse(any("deleteSheet" in r for r in fake.requests))
        # Formatting goes to the copies too, never to an original tab's id.
        self.assertEqual(polish.call_args[0][2], "v2 Five Column Analysis " + stamp)
        originals = {s["sheetId"] for s in fake.sheets[:len(titles)]}
        self.assertNotIn(polish.call_args[0][3], originals)

    def test_existing_versions_are_left_alone_and_the_next_number_used(self):
        titles = ["AA Classical Series", "Five Column Analysis", "Campaign Narrative",
                  "v2 Campaign Narrative (1 Dec)", "v2 Five Column Analysis (1 Dec)"]
        fake, _, _, _ = self.run_publish(titles)
        tabs = self.written_tabs(fake)
        self.assertTrue(all(t.startswith("v3 ") for t in tabs), tabs)
        dupes = [r["duplicateSheet"]["sourceSheetId"] for r in fake.requests if "duplicateSheet" in r]
        self.assertEqual(sorted(dupes), [2, 3])  # copied from the originals, not from the v2s

    def test_a_new_sheet_is_still_filled_in_place(self):
        titles = ["AA Classical Series", "Five Column Analysis", "Campaign Narrative", "Values"]
        fake = FakeSheet(titles)
        copied = {"id": "NEW"}
        def api(token, url, payload=None, method=None):
            if "/copy?" in url:
                return copied
            return fake.api(token, url, payload, method)
        with mock.patch.object(pb, "api", api), \
                mock.patch.object(pb, "read_csv_rows", rows_for), \
                mock.patch.object(pb, "polish_5ca"):
            file_id, _ = pb.publish_one("tok", "s", "Subject")
        self.assertEqual(file_id, "NEW")
        self.assertEqual(self.written_tabs(fake), {"Five Column Analysis", "Campaign Narrative"})
        self.assertFalse(any("duplicateSheet" in r for r in fake.requests))


if __name__ == "__main__":
    unittest.main()
