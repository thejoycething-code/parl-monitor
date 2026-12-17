"""Pack backfill over past days (src/packwatch.py scan_*; Chris, 17 December 2026)."""

import datetime
import json
import os
import tempfile
import unittest

from src import packwatch

class BackfillTests(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()

    def _pack(self, name, **meta):
        os.makedirs(os.path.join(self.root, name))
        json.dump(meta, open(os.path.join(self.root, name, "pack.json"), "w"))

    def test_floors(self):
        self.assertEqual(packwatch.section_floor("Westminster Hall", "Surrogacy"), 4)
        self.assertEqual(packwatch.section_floor("Commons Chamber", "Abortion: Statement"), 4)
        self.assertEqual(packwatch.section_floor("Lords Chamber", "Health Bill"), 6)

    def test_weekdays_only(self):
        days = list(packwatch.days_between(datetime.date(2026, 9, 11), datetime.date(2026, 9, 14)))
        self.assertEqual([d.isoformat() for d in days], ["2026-09-11", "2026-09-14"])

    def test_ext_ids_of_existing_packs(self):
        self._pack("2026-09-07-surrogacy", ext_id="ABC")
        self._pack("2026-09-08-evidence", kind="evidence")
        self.assertEqual(packwatch.pack_ext_ids(self.root), {"ABC"})

    def test_scan_hansard_builds_only_new_and_big_enough(self):
        from src import debatetoday as dt
        self._pack("2026-09-07-surrogacy", ext_id="OLD")
        self._pack("2026-09-07-iab", ext_id="other-id", title="Immigration and Asylum Bill (First sitting)")
        cands = [("Commons", "Immigration and Asylum Bill (First  sitting)", "General Committees", "NEW-ID", {5}, []),
                 ("Commons", "Surrogacy", "Westminster Hall", "OLD", {4}, []),
                 ("Commons", "Abortion Clinics", "Westminster Hall", "WH", {1}, []),
                 ("Lords", "Assisted Dying", "Lords Chamber", "SMALL", {2}, [])]
        sizes = {"WH": 5, "SMALL": 5}
        orig_c, orig_s = dt.candidates, dt.sized
        dt.candidates = lambda client, date, *a, **k: cands if date == "2026-09-07" else []
        dt.sized = lambda client, date, cs: [{"house": c[0], "title": c[1], "section": c[2], "ext_id": c[3],
                                              "speakers": sizes[c[3]]} for c in cs]
        built = []
        try:
            done = packwatch.scan_hansard(None, datetime.date(2026, 9, 7), datetime.date(2026, 9, 8), None, None, {},
                                          root=self.root, log=lambda *a: None,
                                          build=lambda d, e, h, log=None: built.append(e) or "p/" + e)
        finally:
            dt.candidates, dt.sized = orig_c, orig_s
        self.assertEqual(built, ["WH"])      # OLD has a pack; SMALL is a Lords chamber debate under six
        self.assertEqual(done, [("2026-09-07", "Abortion Clinics", "pack: p/WH")])

    def test_scan_evidence_skips_unrelated_and_packed_committees(self):
        from src import evidencepack as ep
        from src import filter as filt
        self._pack("2026-10-29-draft-conversion", kind="evidence", committee="Draft Conversion Practices Bill (Joint Committee)")
        found = [{"day": "2026-10-29", "committees": [{"name": "Draft Conversion Practices Bill (Joint Committee)", "house": "Joint"}]},
                 {"day": "2026-11-02", "committees": [{"name": "Draft Conversion Practices Bill (Joint Committee)", "house": "Joint"}]},
                 {"day": "2026-11-02", "committees": [{"name": "Transport Committee", "house": "Commons"}]},
                 {"day": "2026-11-03", "committees": [{"name": "Health and Social Care Committee", "house": "Commons"}],
                  "businesses": ["Conversion therapy services"]}]

        class R:
            def __init__(self, areas):
                self.issue_areas = areas
        orig_s, orig_f = ep.sessions, filt.filter_item
        ep.sessions = lambda a, b, g: [s for s in found if a.isoformat() <= s["day"] <= b.isoformat()]
        filt.filter_item = lambda t, w, title, body: R([3] if "Conversion" in title else [])
        asked = []
        try:
            done = packwatch.scan_evidence(object(), datetime.date(2026, 10, 20), datetime.date(2026, 11, 5), None, None,
                                           root=self.root, log=lambda *a: None,
                                           evidence=lambda day, name, area: asked.append((day, area)) or ["f"])
        finally:
            ep.sessions, filt.filter_item = orig_s, orig_f
        self.assertEqual(asked, [("2026-11-02", 3), ("2026-11-03", 3)])     # the inquiry's title earns it too
        self.assertEqual(done[0], ("2026-11-02", "Draft Conversion Practices Bill (Joint Committee)", "evidence pack: 1"))

if __name__ == "__main__":
    unittest.main()
