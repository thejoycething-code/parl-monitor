"""The Mac Mini's AUTOMATIC verdicts as the fallback in the live read
(src/country_live.py), words since the last vote (src/country_since_vote.py)
and the new countries' debate report (src/country_debatereport.py).

23 October 2026: Chris, "Just go for the Mac Mini suggestions for now. I
can't score hundreds, even thousands, of votes. We can always amend logic in
the future." A signed reading still wins, one signed as evidence only still
blocks, and an automatic verdict is always labelled. No store, no network."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import country5ca as c5  # noqa: E402
from src import country_debatereport as dr  # noqa: E402
from src import country_live as cl  # noqa: E402
from src import country_since_vote as sv  # noqa: E402
from src import vote_verdicts as vv  # noqa: E402

SPEC = c5.SPECS["fr"]                      # pour = yea, contre = nay
D = {"key": "an-17-1", "date": "2026-05-27", "question": "Ensemble de la proposition de loi"}
SIGNED = {"key": "an-17-1", "yea": -2, "nay": 2, "why_yea": "for the bill", "why_nay": "against it",
          "status": "confirmed", "confirmed_by": "Chris", "confirmed_on": "2026-10-01"}
EVIDENCE = {"key": "an-17-1", "placeable": False, "reason": "procedure"}
DRAFT = {"key": "an-17-1", "yea": 2, "nay": -2, "draft": True}
# The automatic verdict: the No lobby (contre) was with us.
AUTO = {"an-17-1": {"side": "no", "automatic": True, "basis": "judge", "confidence": "high",
                    "reason": "Passing the bill extends assisted dying."}}


def reading(entry, position, auto=AUTO):
    entries = {"an-17-1": entry} if entry else {}
    return cl.vote_reading(entries, SPEC, D, {"position": position}, auto)


class LiveRead(unittest.TestCase):
    def test_automatic_when_unsigned(self):
        for entry in (None, DRAFT):
            r = reading(entry, "contre")
            self.assertEqual((r["stance"], r["state"], r["automatic"]), (1, cl.AUTO_STATE, True))
            self.assertEqual(reading(entry, "pour")["stance"], -1)
            self.assertIn("with us* (automatic verdict, not signed off)",
                          cl._vote_line((D, {"position": "contre"}, r)))

    def test_signed_wins(self):
        r = reading(SIGNED, "contre")
        self.assertEqual((r["stance"], r["automatic"]), (2, False))
        self.assertIn("confirmed by Chris", cl._vote_line((D, {}, r)))

    def test_evidence_only_blocks(self):
        r = reading(EVIDENCE, "contre")
        self.assertIsNone(r["stance"])
        self.assertFalse(r["automatic"])

    def test_no_verdict_no_fallback(self):
        r = reading(None, "contre", auto={})
        self.assertIsNone(r["stance"])
        self.assertIn(cl.AWAITING, cl._vote_line((D, {}, r)))

    def test_automatic_for_never_fails(self):
        orig = vv.automatic
        try:
            vv.automatic = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom"))
            self.assertEqual(cl.automatic_for(None, "fr"), {})
            vv.automatic = lambda conn, cc, config_dir=None: AUTO
            self.assertEqual(cl.automatic_for(None, "fr"), AUTO)
        finally:
            vv.automatic = orig


class SinceVote(unittest.TestCase):
    def row(self, rd, read):
        return {"reading": rd, "read": read, "vote": D, "state": sv.state_of(rd, read)}

    def test_automatic_names_drift_labelled(self):
        rd = sv.vote_reading("fr", {}, SPEC, D, {"position": "contre"}, AUTO)
        r = self.row(rd, "against")
        self.assertEqual(r["state"], sv.AWAY)
        self.assertIn("AUTOMATIC verdict", sv.state_line(r, "the judge"))
        self.assertIn("with us*", sv.vote_text(r))

    def test_signed_wins(self):
        rd = sv.vote_reading("fr", {"an-17-1": SIGNED}, SPEC, D, {"position": "contre"}, AUTO)
        r = self.row(rd, "against")
        self.assertEqual(r["state"], sv.AWAY)
        self.assertIn("against the confirmed vote", sv.state_line(r))
        self.assertIn("confirmed by Chris", sv.vote_text(r))

    def test_evidence_only_blocks(self):
        rd = sv.vote_reading("fr", {"an-17-1": EVIDENCE}, SPEC, D, {"position": "contre"}, AUTO)
        self.assertEqual(sv.state_of(rd, "against"), sv.AWAITING)


class DebateReport(unittest.TestCase):
    def inp(self, auto=AUTO):
        return {"cc": "fr", "divisions": [dict(D, in_scope=True, on_bill=True)], "automatic": auto}

    def test_automatic_reading(self):
        got, signed = dr.readings(self.inp(), {})
        r = got["an-17-1"]
        self.assertTrue(signed)
        self.assertEqual((r["state"], r["yea"], r["nay"], r["automatic"]), (dr.AUTO_STATE, -1, 1, True))
        self.assertTrue(r["by"].startswith(dr.AUTO_BY))
        kind, _d, v = dr.contradiction("fr", [(D, "pour", False)], got, "with")
        self.assertEqual((kind, v), ("WOBBLE", -1))

    def test_signed_wins(self):
        got, signed = dr.readings(self.inp(), {"an-17-1": SIGNED})
        self.assertTrue(signed)
        self.assertEqual((got["an-17-1"]["state"], got["an-17-1"]["yea"]), ("confirmed", -2))
        self.assertFalse(got["an-17-1"]["automatic"])

    def test_evidence_only_blocks(self):
        got, signed = dr.readings(self.inp(), {"an-17-1": EVIDENCE})
        self.assertFalse(signed)
        self.assertEqual(got["an-17-1"]["state"], "unplaceable")

    def test_without_automatic_awaits(self):
        got, signed = dr.readings(self.inp(auto={}), {})
        self.assertFalse(signed)

    def test_automatic_of(self):
        orig = vv.automatic
        try:
            vv.automatic = lambda conn, cc, config_dir=None: dict(AUTO, other={"side": "yes"})
            got = dr.automatic_of(object(), "fr", [D])
            self.assertEqual(list(got), ["an-17-1"])
            self.assertEqual(got["an-17-1"]["side"], "no")
            self.assertEqual(dr.automatic_of(None, "fr", [D]), {})
            vv.automatic = lambda *a, **k: 1 / 0
            self.assertEqual(dr.automatic_of(object(), "fr", [D]), {})
        finally:
            vv.automatic = orig


if __name__ == "__main__":
    unittest.main()
