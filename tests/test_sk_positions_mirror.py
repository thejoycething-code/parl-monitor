"""Slovakia: positions owed since the vote pages closed, from the public
mirror github.com/zltastopa/nrsr-dochadzka (tools/sk_positions_mirror.py,
22 October 2026). No network.

Fixtures: the mirror's own rows for votes 56965 (the constitutional
amendment's final vote, 26 September 2025) and 56356 (the abortion bill,
tlač 593, first reading), cut from its `data` branch at commit f881fec9a89a
(tests/fixtures/sk/mirror_term9_*.jsonl), beside the vote pages and open
data already saved under tests/fixtures/sk.
"""

import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "tests"))

from src import robots_guard as rg  # noqa: E402
from src.http import FetchError  # noqa: E402
import sk_positions_mirror as mirror  # noqa: E402
import test_sk_rollcalls as base  # noqa: E402

skr = base.skr
SHA = "f881fec9a89a0123456789abcdef0123456789ab"
quiet = lambda *a, **k: None  # noqa: E731


def mirror_rows(vid):
    name = {56965: "mirror_term9_meeting39_56965.jsonl",
            56356: "mirror_term9_meeting33_56356.jsonl"}[vid]
    return base.fixture(name)


class HTTP404(Exception):
    code = 404


class MirrorClient:
    """GitHub as the mirror serves it: the branch, then one file per meeting.
    `shards` maps a meeting to its text; a meeting not in it answers 404."""

    def __init__(self, shards=None, branch_fails=False):
        self.shards = shards if shards is not None else {
            39: mirror_rows(56965), 33: mirror_rows(56356)}
        self.branch_fails = branch_fails
        self.asked = []

    def get_json(self, url, feed, slug, archive=True):
        self.asked.append(url)
        if self.branch_fails:
            raise FetchError(url, feed, slug, 4, "timed out")
        assert url == mirror.BRANCH_API, url
        return {"name": "data", "commit": {"sha": SHA}}

    def get_text(self, url, feed, slug, archive=True):
        self.asked.append(url)
        meeting = int(url.rsplit("meeting=", 1)[1].split(".")[0])
        if meeting not in self.shards:
            raise FetchError(url, feed, slug, 1, HTTP404("HTTP Error 404: Not Found"))
        return self.shards[meeting]


def store():
    """The open data's votes (fixtures), and every member the vote pages
    name, as the open data's member list would hold them."""
    conn = base.memdb()
    client = base.FakeClient()
    skr.pull_bills(conn, client, base.TODAY, tax=skr.empty_taxonomy(), wl=base.WL)
    skr.pull_votings(conn, client, base.TODAY, tax=skr.empty_taxonomy(), wl=base.WL)
    for vid in (56965, 56356):
        for p in skr.parse_vote_page(base.fixture("vote_{0}.html".format(vid))):
            conn.execute("INSERT OR IGNORE INTO sk_members (mp_id, name) VALUES (?,?)",
                         (p["mp_id"], p["name"]))
    conn.commit()
    return conn


def stored(conn, vid):
    return {r[0]: (r[1], r[2]) for r in conn.execute(
        "SELECT mp_id, position, club FROM sk_votes WHERE voting_id=?", (vid,))}


def gaps(conn):
    return [r[0] for r in conn.execute(
        "SELECT detail FROM gaps WHERE feed='sk-positions-mirror' ORDER BY rowid")]


class FaithfulCopyTests(unittest.TestCase):
    """The mirror's rows are the vote page, member for member."""

    def test_the_mirror_matches_the_parliaments_own_page(self):
        conn = store()
        for vid in (56965, 56356):
            page = {p["mp_id"]: (p["position"], p["club"])
                    for p in skr.parse_vote_page(base.fixture("vote_{0}.html".format(vid)))}
            division = mirror.owed(conn, 9)
            division = next(d for d in division if d["voting_id"] == vid)
            rows, _bad = mirror.parse_shard(mirror_rows(vid))
            members = {r[0] for r in conn.execute("SELECT mp_id FROM sk_members")}
            got, why = mirror.positions_for(rows[vid], division, members, 9)
            self.assertIsNone(why)
            self.assertEqual({p["mp_id"]: (p["position"], p["club"]) for p in got}, page, vid)

    def test_clubs_are_read_exactly(self):
        self.assertEqual(mirror.club_name("Klub SMER - SD"), "SMER - SD")
        self.assertEqual(mirror.club_name("Klub SLOVENSKO - ZA ĽUDÍ"), "SLOVENSKO - ZA ĽUDÍ")
        self.assertIsNone(mirror.club_name("(no_club)"))
        for bad in ("SMER - SD", "Klub ", None, ""):
            with self.assertRaises(ValueError):
                mirror.club_name(bad)


class RunTests(unittest.TestCase):

    def setUp(self):
        self.conn = store()

    def run_mirror(self, client=None, **kw):
        client = client or MirrorClient()
        return client, mirror.run(self.conn, client, "2026-10-22", log=quiet, **kw)

    def test_fills_the_votes_it_has_with_the_commit_named(self):
        _c, (n, g, missing) = self.run_mirror()
        self.assertEqual(n, 2)
        self.assertEqual(len(stored(self.conn, 56965)), 150)
        self.assertEqual(skr.tally([{"position": p} for p, _ in stored(self.conn, 56965).values()]),
                         {"Z": 90, "P": 7, "N": 2, "0": 51})
        rows = dict(self.conn.execute(
            "SELECT voting_id, positions_src FROM sk_divisions WHERE positions_at IS NOT NULL"))
        self.assertEqual(rows, {56965: "github:zltastopa/nrsr-dochadzka@f881fec9a89a",
                                56356: "github:zltastopa/nrsr-dochadzka@f881fec9a89a"})

    def test_votes_the_mirror_lacks_are_one_gap_with_the_count(self):
        _c, (n, g, missing) = self.run_mirror()
        # Six votes in the fixture: one secret ballot (51445, no positions to
        # owe), two in the mirror, three not.
        self.assertEqual((missing, g), (3, 1))
        self.assertEqual(len(gaps(self.conn)), 1)
        self.assertIn("positions of 3 vote(s) not in the mirror", gaps(self.conn)[0])
        self.assertEqual(self.conn.execute(
            "SELECT COUNT(*) FROM sk_divisions WHERE positions_at IS NULL").fetchone()[0], 4)

    def test_every_shard_comes_from_the_pinned_commit_and_nothing_from_nrsr(self):
        client, _ = self.run_mirror()
        self.assertEqual(client.asked[0], mirror.BRANCH_API)
        for url in client.asked[1:]:
            self.assertTrue(url.startswith(
                "https://raw.githubusercontent.com/zltastopa/nrsr-dochadzka/" + SHA + "/"), url)
        self.assertFalse(any("nrsr.sk" in u.split("/")[2] for u in client.asked))

    def test_a_vote_already_read_is_never_touched(self):
        self.conn.execute("UPDATE sk_divisions SET positions_at='2026-10-12' WHERE voting_id=56965")
        self.conn.execute("INSERT INTO sk_votes VALUES (56965, 36, 'P', 'SMER - SD')")
        client, (n, _g, _m) = self.run_mirror()
        self.assertEqual(n, 1)
        self.assertEqual(stored(self.conn, 56965), {36: ("P", "SMER - SD")})
        self.assertFalse(any("meeting=39" in u for u in client.asked))

    def test_a_mirror_that_disagrees_with_the_totals_is_not_stored(self):
        text = mirror_rows(56965).replace('"vote_code": "Z"', '"vote_code": "P"', 1)
        _c, (n, g, _m) = self.run_mirror(MirrorClient({39: text, 33: mirror_rows(56356)}))
        self.assertEqual(n, 1)
        self.assertEqual(stored(self.conn, 56965), {})
        self.assertIn("vote 56965: mirror not stored: positions disagree with totals",
                      "\n".join(gaps(self.conn)))

    def test_an_unknown_member_is_never_matched_by_guess(self):
        self.conn.execute("DELETE FROM sk_members WHERE mp_id=36")
        _c, (n, _g, _m) = self.run_mirror()
        self.assertEqual(stored(self.conn, 56965), {})
        self.assertIn("member 36 is not a stored member", "\n".join(gaps(self.conn)))

    def test_a_vote_number_that_differs_from_the_open_data_is_refused(self):
        text = mirror_rows(56965).replace('"vote_number": 237', '"vote_number": 238')
        self.run_mirror(MirrorClient({39: text, 33: mirror_rows(56356)}))
        self.assertEqual(stored(self.conn, 56965), {})
        self.assertIn("vote number 238 != 237", "\n".join(gaps(self.conn)))

    def test_a_club_not_understood_is_refused(self):
        text = mirror_rows(56965).replace('"club": "Klub KDH"', '"club": "KDH"')
        self.run_mirror(MirrorClient({39: text, 33: mirror_rows(56356)}))
        self.assertEqual(stored(self.conn, 56965), {})
        self.assertIn("club 'KDH' not understood", "\n".join(gaps(self.conn)))

    def test_a_member_listed_twice_is_refused(self):
        first = mirror_rows(56965).splitlines()[0]
        self.run_mirror(MirrorClient({39: mirror_rows(56965) + first + "\n",
                                      33: mirror_rows(56356)}))
        self.assertEqual(stored(self.conn, 56965), {})
        self.assertIn("listed twice", "\n".join(gaps(self.conn)))

    def test_a_dry_run_stores_nothing(self):
        _c, (n, _g, _m) = self.run_mirror(dry_run=True)
        self.assertEqual(n, 2)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM sk_votes").fetchone()[0], 0)
        self.assertEqual(gaps(self.conn), [])

    def test_the_branch_failing_is_one_gap_and_nothing_else_is_asked(self):
        client, (n, g, missing) = self.run_mirror(MirrorClient(branch_fails=True))
        self.assertEqual((n, g, missing), (0, 1, 5))
        self.assertEqual(len(client.asked), 1)
        self.assertIn("branch not read", gaps(self.conn)[0])

    def test_the_budget_stops_between_meetings_and_says_so(self):
        class Spent:
            def exhausted(self):
                return True

            def disclose(self, what, done):
                return "budget reached after {0} {1}".format(done, what)

        client, (n, g, _m) = self.run_mirror(budget=Spent())
        self.assertEqual(n, 0)
        self.assertGreaterEqual(g, 1)
        self.assertEqual(client.asked, [mirror.BRANCH_API])

    def test_nothing_owed_asks_nothing(self):
        self.conn.execute("UPDATE sk_divisions SET positions_at='2026-10-12'")
        client, result = self.run_mirror()
        self.assertEqual(result, (0, 0, 0))
        self.assertEqual(client.asked, [])


class RouteTests(unittest.TestCase):

    def test_both_github_routes_are_documented_apis_the_guard_allows(self):
        self.assertTrue(rg.is_documented_api(mirror.BRANCH_API))
        self.assertTrue(rg.is_documented_api(mirror.SHARD.format(mirror.REPO, SHA, 9, 39)))
        self.assertIsNone(rg.scope_refusal(mirror.SHARD.format(mirror.REPO, SHA, 9, 39)))

    def test_the_backfill_job_uses_the_mirror_only_when_asked(self):
        with open(os.path.join(ROOT, "jobs", "sk-positions-backfill.sh"), encoding="utf-8") as fh:
            job = fh.read()
        self.assertIn('if [ "${SK_POSITIONS_MIRROR:-}" = "true" ]; then', job)
        self.assertIn('python3 tools/sk_positions_mirror.py --budget-seconds "$BUDGET"', job)
        self.assertLess(job.index("sk_positions_mirror.py"), job.index("db_state.py --push"))

    def test_the_weekly_reads_the_mirror_only_if_licensed(self):
        with open(os.path.join(ROOT, "jobs", "sk-weekly.sh"), encoding="utf-8") as fh:
            job = fh.read()
        calls = [l for l in job.splitlines() if "tools/sk_positions_mirror.py" in l
                 and not l.lstrip().startswith("#")]
        self.assertEqual(len(calls), 1)
        self.assertIn("--if-licensed", calls[0])
        self.assertLess(job.index("tools/sk_positions_mirror.py --if"),
                        job.rindex("python3 tools/db_state.py --push"))

    def test_the_licence_route_is_a_documented_api(self):
        self.assertTrue(rg.is_documented_api(mirror.LICENCE_API))


class LicensedClient(MirrorClient):
    """The mirror with a licence answer: an SPDX id, None for GitHub's 404,
    or "fail" for a timeout."""

    def __init__(self, spdx, **kw):
        super().__init__(**kw)
        self.spdx = spdx

    def get_json(self, url, feed, slug, archive=True):
        if url == mirror.LICENCE_API:
            self.asked.append(url)
            if self.spdx is None:
                raise FetchError(url, feed, slug, 1, HTTP404("HTTP Error 404: Not Found"))
            if self.spdx == "fail":
                raise FetchError(url, feed, slug, 4, "timed out")
            return {"license": {"spdx_id": self.spdx}}
        return super().get_json(url, feed, slug, archive)


class LicenceWatchTests(unittest.TestCase):

    def _gaps(self, conn):
        return [r[0] for r in conn.execute(
            "SELECT detail FROM gaps WHERE feed=?", (mirror.FEED,))]

    def test_no_licence_reads_nothing_but_the_licence(self):
        for spdx in (None, "fail", "cc-by-sa-4.0", "NOASSERTION"):
            conn = store()
            client = LicensedClient(spdx)
            got = mirror.run(conn, client, base.TODAY, log=quiet, if_licensed=True)
            self.assertEqual(got[0], 0, spdx)
            self.assertEqual(client.asked, [mirror.LICENCE_API], spdx)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM sk_votes").fetchone()[0], 0)
            gaps = self._gaps(conn)
            self.assertEqual(len(gaps), 1, spdx)
            self.assertIn("not read from the mirror", gaps[0])
            self.assertIn(mirror.LICENCE_ASKED, gaps[0])

    def test_an_open_licence_fills_as_the_backfill_does(self):
        conn = store()
        client = LicensedClient("CC-BY-4.0")
        stored, _, _ = mirror.run(conn, client, base.TODAY, log=quiet, if_licensed=True)
        self.assertEqual(stored, 2)
        self.assertEqual(client.asked[:2], [mirror.LICENCE_API, mirror.BRANCH_API])
        self.assertFalse(any("not read from the mirror" in g for g in self._gaps(conn)))

    def test_without_the_flag_the_licence_is_not_asked(self):
        conn = store()
        client = LicensedClient(None)
        stored, _, _ = mirror.run(conn, client, base.TODAY, log=quiet)
        self.assertEqual(stored, 2)
        self.assertNotIn(mirror.LICENCE_API, client.asked)


if __name__ == "__main__":
    unittest.main()
