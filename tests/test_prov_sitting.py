"""'Sitting' means the current legislature's current members (22 October 2026).

Found building the Canadian 5CA page (#358): British Columbia's store held
227 sitting members for 93 seats (the backfill marked every parliament's
members), Quebec's 127 for 125 (2022 members a later roster read no longer
touched). prov_store.SEATS is the ceiling and tools/prov_collect.py records
a gap above it; the collectors that marked too many are fixed here.
"""

import json
import os
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, prov_store as ps  # noqa: E402
from src.ingest import prov_bc as bc, prov_qc as qc  # noqa: E402

COLLECTED = ("ab", "bc", "mb", "nb", "nl", "ns", "on", "qc", "sk", "yt")


def _conn():
    return db.init_db(db.connect(":memory:"))


def _sit(conn, prov, n, sitting=1, prefix="m"):
    for i in range(n):
        ps.upsert_member(conn, prov, "{0}{1}".format(prefix, i), name="Member {0}".format(i), sitting=sitting)


class SeatsCeiling(unittest.TestCase):
    """One test per province: at its seats the roster is fine, one over is a gap."""

    def check(self, prov):
        seats = ps.SEATS[prov]
        conn = _conn()
        _sit(conn, prov, seats)
        _sit(conn, prov, 40, sitting=0, prefix="former")
        self.assertLessEqual(ps.sitting_count(conn, prov), seats)
        self.assertIsNone(ps.sitting_over_seats(conn, prov))
        ps.upsert_member(conn, prov, "one-too-many", name="Extra", sitting=1)
        gap = ps.sitting_over_seats(conn, prov)
        self.assertIn("{0} members marked sitting for {1} seats".format(seats + 1, seats), gap)

    def test_ab(self):
        self.check("ab")

    def test_bc(self):
        self.check("bc")

    def test_mb(self):
        self.check("mb")

    def test_nb(self):
        self.check("nb")

    def test_nl(self):
        self.check("nl")

    def test_ns(self):
        self.assertEqual(ps.SEATS["ns"], 56)       # Chéticamp-Margarees-Pleasant Bay, 23 June 2026
        self.check("ns")

    def test_on(self):
        self.check("on")

    def test_qc(self):
        self.check("qc")

    def test_sk(self):
        self.check("sk")

    def test_pe(self):
        self.check("pe")

    def test_yt(self):
        self.check("yt")

    def test_every_collected_province_has_a_ceiling(self):
        self.assertTrue(set(COLLECTED) <= set(ps.SEATS))

    def test_the_collector_records_the_gap(self):
        with open(os.path.join(ROOT, "tools", "prov_collect.py"), encoding="utf-8") as fh:
            self.assertIn("prov_store.sitting_over_seats(conn, prov)", fh.read())


class _Ctx:
    def __init__(self, conn, reply):
        self.conn, self.reply, self.dry_run, self.gaps = conn, reply, False, []

    def post_json(self, *_a, **_k):
        return self.reply

    def gap(self, text):
        self.gaps.append(text)

    def log(self, *_a, **_k):
        pass


def _bc_reply(members):
    return {"data": {"allMemberParliaments": {"nodes": [
        {"memberId": mid, "active": active, "partyByPartyId": {"name": party, "abbreviation": None},
         "constituencyByConstituencyId": {"name": riding},
         "memberByMemberId": {"id": mid, "firstName": given, "lastName": surname, "middleName": None,
                              "memberResignationsByMemberId": {"nodes": []},
                              "memberElectionsByMemberId": {"nodes": []}}}
        for mid, given, surname, party, riding, active in members]}}}


def _bc_session(number):
    return {"parliamentByParliamentId": {"id": number, "number": number, "annotation": "th",
                                         "startDate": "{0}-01-01".format(1980 + number), "endDate": None}}


class BritishColumbia(unittest.TestCase):
    def test_an_older_parliaments_read_never_marks_anyone_sitting(self):
        conn = _conn()
        now = [(1, "Ann", "Now", "NDP", "Here", True), (2, "Bob", "Gone", "NDP", "There", False)]
        then = [(3, "Cy", "Old", "Liberal", "Before", True), (1, "Ann", "Now", "Liberal", "Elsewhere", True)]
        bc.fetch_roster(_Ctx(conn, _bc_reply(now)), _bc_session(43))
        bc.fetch_roster(_Ctx(conn, _bc_reply(then)), _bc_session(40))
        rows = {r[0]: (r[1], r[2], r[3]) for r in conn.execute(
            "SELECT member_key, sitting, party, riding FROM prov_members WHERE prov='bc'")}
        self.assertEqual(rows["1"], (1, "NDP", "Here"))          # the 40th's read changes nothing for her
        self.assertEqual(rows["2"][0], 0)
        self.assertEqual(rows["3"], (0, "Liberal", "Before"))    # filled for a member not yet held
        self.assertEqual(ps.sitting_count(conn, "bc"), 1)

    def test_the_newest_parliaments_read_clears_everyone_else(self):
        conn = _conn()
        _sit(conn, "bc", 150, prefix="old")                     # the store as it was: 227 for 93
        ps.replace_terms(conn, "bc", "old0", [{"legislature": 40}], "api", legislature=40)
        bc.fetch_roster(_Ctx(conn, _bc_reply([(1, "Ann", "Now", "NDP", "Here", True)])), _bc_session(43))
        self.assertEqual(ps.sitting_count(conn, "bc"), 1)


class Quebec(unittest.TestCase):
    def test_a_general_election_the_elections_page_does_not_list(self):
        conn = _conn()
        for i in range(qc.GENERAL_MIN_MEMBERS):
            ps.replace_terms(conn, "qc", "n{0}".format(i), [{"legislature": 43, "start": "2026-10-05"}], "depcir")
        ps.replace_terms(conn, "qc", "by", [{"legislature": 43, "start": "2025-03-17"}], "depcir")
        el, lg = qc.add_unlisted_generals(conn, {2022: "2022-10-03"}, {"2022-10-03": 43}, log=lambda *a: None)
        self.assertEqual(el, {2022: "2022-10-03", 2026: "2026-10-05"})
        self.assertEqual(lg["2026-10-05"], 44)

    def test_a_reelected_members_page_spelt_reelue(self):
        page = ("<p>Réelue députée de la circonscription de Terrebonne aux élections générales du "
                "5 octobre 2026</p><p>Réelue députée de la circonscription de Terrebonne aux élections "
                "partielles du 5 octobre 2026</p><p>Élue députée de la circonscription de Terrebonne aux "
                "élections partielles du 17 mars 2025</p>")
        self.assertEqual(qc.parse_mandates(page), [("Terrebonne", "2025-03-17", True),
                                                   ("Terrebonne", "2026-10-05", False)])

    def test_the_current_roster_decides_who_sits_for_everyone(self):
        conn = _conn()
        # a 2022 member the depcir pages no longer print (Verdun), still marked sitting
        ps.upsert_member(conn, "qc", "19263", name="Alejandra Zaga Mendez", riding="Verdun", sitting=1)
        ps.replace_terms(conn, "qc", "19263", [{"legislature": 43, "riding": "Verdun", "start": "2022-10-03"}],
                         "depcir")
        for i in range(qc.GENERAL_MIN_MEMBERS):
            ps.replace_terms(conn, "qc", "n{0}".format(i), [{"legislature": 43, "start": "2026-10-05"}], "depcir")
        conn.commit()
        current = {"20323": ("Dionne Charest", "Antoine", "Verdun", "Parti libéral du Québec", "u")}
        rows = [("20323", {"surname": "Dionne Charest", "given": "Antoine", "name": "Antoine Dionne Charest"},
                 {"legislature": 44, "party": "PLQ", "riding": "Verdun", "start": "2026-10-05", "end": None,
                  "party_dated": 0})]
        ctx = mock.Mock(conn=conn, dry_run=False, refresh=True, refresh_roster=True, gaps=[])
        ctx.text.return_value = ""
        ctx.stop.return_value = False
        with mock.patch.object(qc, "parse_elections", return_value=({2022: "2022-10-03"}, {"2022-10-03": 43})), \
                mock.patch.object(qc, "parse_byelections", return_value={}), \
                mock.patch.object(qc, "parse_depcir", return_value=({}, [])), \
                mock.patch.object(qc, "parse_current_roster", return_value=current), \
                mock.patch.object(qc, "build_terms", return_value=rows), \
                mock.patch.object(qc, "recheck_page_terms", return_value=0):
            qc.fetch_roster(ctx)
        sitting = {r[0]: r[1] for r in conn.execute("SELECT member_key, sitting FROM prov_members WHERE prov='qc'")}
        self.assertEqual((sitting["19263"], sitting["20323"]), (0, 1))
        self.assertEqual(conn.execute("SELECT end FROM prov_member_terms WHERE member_key='19263'").fetchone()[0],
                         "2026-10-04")


if __name__ == "__main__":
    unittest.main()
