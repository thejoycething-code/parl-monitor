"""The Senate's endpoint refusing us (tools/it_rollcalls.py, 21 October 2026):
the gate that stops asking after a refusal (three until 22 October 2026, when
the Senate became the primary source again), Openpolis as the source of
Senate votes and positions, the one-gap stop in the positions loop, and the
atti del Governo reader's one short gap line. No network: the Openpolis
answer for 19-232-24 is a real one saved on 21 October 2026 (images,
colours and other display fields trimmed)."""

import json
import os
import sys
import unittest
import urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src.http import FetchError  # noqa: E402
from src.secondary_leg_sources import it as secleg_it  # noqa: E402
from tests.test_it_rollcalls import TAX, WL, bills, fixture, itr, rows, store  # noqa: E402

QUIET = dict(log=lambda *_: None)


def refused(url, feed, slug, code=403):
    return FetchError(url, feed, slug, 1,
                      urllib.error.HTTPError(url, code, "Forbidden", None, None))


def senators():
    return itr.parse_senators(rows("senato_senators"))


class RefusingClient:
    """dati.senato.it refuses everything; Openpolis serves fixtures."""

    def __init__(self, json_by_slug=None, openpolis_fails=False):
        self.json = json_by_slug or {}
        self.openpolis_fails = openpolis_fails
        self.asked = []

    def get_bytes(self, url, feed, slug, **kw):
        self.asked.append(("senato", slug))
        raise refused(url, feed, slug)

    def get_json(self, url, feed, slug, **kw):
        self.asked.append(("openpolis", slug))
        if self.openpolis_fails or slug not in self.json:
            raise FetchError(url, feed, slug, 1, "HTTP Error 502: Bad Gateway")
        return self.json[slug]

    def senato_requests(self):
        return sum(1 for host, _ in self.asked if host == "senato")


class TestOpenpolisSenate(unittest.TestCase):
    def test_positions_equal_the_senates_own(self):
        """19-232-24, the surrogacy bill: Openpolis keyed to the Senate's
        senators gives exactly the Senate's own 190 rows."""
        conn = store()
        members = senators()
        names = itr.SenatorNames(members)
        mine = itr.senate_positions_openpolis(
            conn, None, "2026-10-21", "senato-19-232-24", "2024-10-16", members, names,
            rec=fixture("openpolis_senate_voting_19-232-24"))
        truth = itr.parse_senate_positions(rows("senato_positions_19-232-24"))
        self.assertEqual(sorted((m, p) for m, p, _g in mine), truth)
        self.assertEqual(len(mine), 190)
        self.assertFalse(any(m.startswith("SO:") for m, _p, _g in mine))

    def test_registry_names_match_by_family_name(self):
        names = itr.SenatorNames(senators())
        key, ok = names.resolve(999, "Sebastiano", "Musumeci")
        self.assertTrue(ok)
        self.assertIn("Musumeci", senators()[key]["name"])

    def test_an_unknown_senator_is_never_guessed(self):
        names = itr.SenatorNames(senators())
        self.assertEqual(names.resolve(42, "Nessuno", "Inesistente"), ("SO:42", False))

    def test_detail_shapes_a_division(self):
        d, plist, published = itr.parse_openpolis_senate_detail(
            fixture("openpolis_senate_voting_19-232-24"))
        self.assertEqual(d["key"], "senato-19-232-24")
        self.assertEqual((d["sitting"], d["number"], d["date"]), (232, 24, "2024-10-16"))
        self.assertEqual(d["bill_keys"], ["19/S.163", "19/S.245", "19/S.475", "19/S.824"])
        self.assertEqual(d["title"], "Votazione finale")
        self.assertEqual((d["ayes"], d["noes"]), (84, 58))
        self.assertTrue(published)
        # absent and presiding senators have no row, as in the Senate's data
        self.assertEqual(len(plist), 190)


class TestRefusal(unittest.TestCase):
    def test_status_of_a_refusal(self):
        self.assertEqual(itr._status(refused("u", "f", "s")), 403)
        self.assertEqual(itr._status(FetchError("u", "f", "s", 1, "HTTP Error 429: Too Many")), 429)
        self.assertIsNone(itr._status(FetchError("u", "f", "s", 1, "timed out")))

    def test_gate_closes_after_three_refusals_in_a_row(self):
        gate = itr.SenatoGate(limit=3)                # the 21 October setting
        self.assertFalse(gate.failed(refused("u", "f", "s")))
        gate.ok()                                    # a success resets the count
        self.assertFalse(gate.failed(refused("u", "f", "s")))
        self.assertFalse(gate.failed(refused("u", "f", "s")))
        self.assertTrue(gate.failed(refused("u", "f", "s")))
        with self.assertRaises(itr.SenatoClosed):
            gate.check("u", "s")
        self.assertIn("refused 3 request(s) in a row (HTTP 403)", gate.summary())

    def test_the_first_refusal_closes_the_senate(self):
        """22 October 2026 (Chris, 'Action 1'): the Senate is primary again
        and the first refusal stops it for the run."""
        self.assertEqual(itr.SENATO_REFUSALS_TO_STOP, 1)
        gate = itr.SenatoGate()
        self.assertTrue(gate.failed(refused("u", "f", "s")))
        with self.assertRaises(itr.SenatoClosed):
            gate.check("u", "s")

    def test_a_refusal_closes_the_host_in_the_clients_breaker_too(self):
        """So the job's other Senate readers (and its later steps, through
        PM_HOST_BREAKER) are not sent a request either."""
        from src.http import HostClosed, HttpClient
        import tempfile
        client = HttpClient(raw_dir=tempfile.mkdtemp())
        client._breaker_file = None                  # this test's own breaker
        client._breaker_told = True                  # no exit-time line in a test
        gate = itr.senato_gate(client)
        self.assertTrue(gate.failed(refused("u", "f", "s")))
        gate.close_client_host(client)
        self.assertTrue(client.host_closed(itr.SENATO_HOST))
        with self.assertRaises(HostClosed):
            client._breaker_check("https://dati.senato.it/sparql?query=x", "f", "s")

    def test_sparql_paces_the_senate_whoever_asks(self):
        paced = []

        class Answering(RefusingClient):
            def set_host_throttle(self, host, seconds):
                paced.append((host, seconds))

            def get_bytes(self, url, feed, slug, **kw):
                self.asked.append(("senato", slug))
                return json.dumps({"results": {"bindings": []}}).encode("utf-8")
        self.assertEqual(itr.sparql(Answering(), "SELECT x", "s"), [])
        self.assertEqual(paced, [(itr.SENATO_HOST, itr.SENATO_INTERVAL)])
        self.assertGreaterEqual(itr.SENATO_INTERVAL, 2.5)

    def test_an_answering_senate_is_read_first_and_openpolis_is_not_asked(self):
        """The Senate's own positions when it answers (positions_source
        'senato'); Openpolis only after a refusal."""
        class Answering(RefusingClient):
            def get_bytes(self, url, feed, slug, **kw):
                self.asked.append(("senato", slug))
                path = os.path.join(ROOT, "tests", "fixtures", "it",
                                    "senato_positions_19-232-24.json")
                with open(path, "rb") as fh:
                    return fh.read()
        client = Answering()
        members = senators()
        positions, used = itr.senate_positions(None, client, "2026-10-22", "senato-19-232-24",
                                               "2024-10-16", members, itr.SenatorNames(members))
        self.assertEqual(used, "senato")
        self.assertEqual(len(positions), 190)
        self.assertEqual([h for h, _s in client.asked], ["senato"])

    def test_a_refusing_senate_costs_one_request_and_openpolis_fills_in(self):
        conn = store()
        for b in bills().values():
            itr.store_bill(conn, b, itr.classify_bill(TAX, WL, b), "2026-10-09")
        # last week's senators are in the store; the newest stored sitting is 231
        for m in senators().values():
            itr.upsert_member(conn, m["key"], "senato", m["name"], m["grp"], m["groups"],
                              "2026-10-09")
        conn.execute("INSERT INTO it_divisions (division_key, chamber, legislature, sitting, "
                     "number, date, title, positions_fetched) VALUES "
                     "('senato-19-231-1', 'senato', 19, 231, 1, '2024-10-15', 'x', 1)")
        page = {"next": None, "results": [
            {"identifier": "19-232-24", "sitting": {"number": 232, "branch": "S",
                                                    "date": "2024-10-16"}},
            {"identifier": "19-100-1", "sitting": {"number": 100, "branch": "S",
                                                   "date": "2023-01-01"}}]}
        client = RefusingClient({
            "senate-votings-19-p1": page,
            "senate-voting-19-232-24": fixture("openpolis_senate_voting_19-232-24"),
        })
        members, g = itr.pull_senators(conn, client, "2026-10-21", **QUIET)
        self.assertEqual((len(members), g), (212, 1))
        read, ours, g = itr.pull_senate_votes(conn, client, "2026-10-21", TAX, WL,
                                              members=members, **QUIET)
        # the watchlisted surrogacy bill puts the vote on our ground
        self.assertEqual((read, ours), (1, 1))
        n = conn.execute("SELECT COUNT(*) FROM it_votes WHERE division_key='senato-19-232-24'"
                         ).fetchone()[0]
        self.assertEqual(n, 190)
        row = conn.execute("SELECT positions_fetched, positions_source, bill_keys FROM "
                           "it_divisions WHERE division_key='senato-19-232-24'").fetchone()
        self.assertEqual(row[:2], (1, "openpolis"))
        self.assertIn("19/S.824", json.loads(row[2]))
        # the vote before the window (sitting 100) was not read
        self.assertNotIn(("openpolis", "senate-voting-19-100-1"), client.asked)
        # the first refusal closed the gate (22 October 2026): the rest of the
        # run never asks again
        self.assertEqual(client.senato_requests(), 1)     # the senators
        conn.execute("INSERT INTO it_divisions (division_key, chamber, legislature, sitting, "
                     "number, date, title, positions_fetched) VALUES "
                     "('senato-19-231-2', 'senato', 19, 231, 2, '2024-10-15', 'y', 0)")
        client.json["senate-voting-19-231-2"] = fixture("openpolis_senate_voting_19-232-24")
        fetched, g = itr.pull_positions(conn, client, "2026-10-21", members, **QUIET)
        self.assertEqual((fetched, g), (1, 0))
        self.assertEqual(client.senato_requests(), 1)
        self.assertTrue(itr.senato_gate(client).closed)
        self.assertEqual(conn.execute("SELECT positions_source FROM it_divisions WHERE "
                                      "division_key='senato-19-231-2'").fetchone()[0], "openpolis")

    def test_positions_stop_after_five_failures_with_one_gap(self):
        conn = store()
        for i in range(1, 41):
            conn.execute("INSERT INTO it_divisions (division_key, chamber, legislature, sitting, "
                         "number, date, title, positions_fetched) VALUES "
                         "(?, 'senato', 19, 300, ?, '2026-01-01', 't', 0)",
                         ("senato-19-300-{0}".format(i), i))
        client = RefusingClient(openpolis_fails=True)
        lines = []
        fetched, gaps = itr.pull_positions(conn, client, "2026-10-21", senators(),
                                           log=lines.append)
        self.assertEqual((fetched, gaps), (0, 1))
        self.assertLessEqual(client.senato_requests(), itr.SENATO_REFUSALS_TO_STOP)
        self.assertEqual(len(client.asked), client.senato_requests() + itr.POSITIONS_FAILURES_TO_STOP)
        gap_lines = [x for x in lines if "[gap]" in x]
        self.assertEqual(len(gap_lines), 1)
        self.assertIn("stopped after 5 failures in a row", gap_lines[0])
        self.assertIn("40 division(s) left", gap_lines[0])

    def test_an_isolated_failure_is_still_its_own_gap(self):
        conn = store()
        for i in (1, 2):
            conn.execute("INSERT INTO it_divisions (division_key, chamber, legislature, sitting, "
                         "number, date, title, positions_fetched) VALUES "
                         "(?, 'senato', 19, 232, ?, '2024-10-16', 't', 0)",
                         ("senato-19-232-{0}".format(i), i))
        client = RefusingClient({"senate-voting-19-232-1": fixture(
            "openpolis_senate_voting_19-232-24")})
        lines = []
        fetched, gaps = itr.pull_positions(conn, client, "2026-10-21", senators(),
                                           log=lines.append)
        # newest first: 232-2 fails on both sources, 232-1 is read from Openpolis
        self.assertEqual((fetched, gaps), (1, 1))
        self.assertEqual(len([x for x in lines if "[gap] positions senato-19-232-2" in x]), 1)


    def test_a_vote_openpolis_does_not_carry_is_not_a_gap(self):
        """Openpolis answers 404 for the Senate's annulled votes and
        counter-checks (19-257-5 'ANNULLATA', 21 October 2026)."""
        conn = store()
        conn.execute("INSERT INTO it_divisions (division_key, chamber, legislature, sitting, "
                     "number, date, title, positions_fetched) VALUES "
                     "('senato-19-257-5', 'senato', 19, 257, 5, '2024-12-27', 'ANNULLATA', 0)")

        class NotThere(RefusingClient):
            def get_json(self, url, feed, slug, **kw):
                self.asked.append(("openpolis", slug))
                raise FetchError(url, feed, slug, 1, "HTTP Error 404: Not Found")
        lines = []
        fetched, gaps = itr.pull_positions(conn, NotThere(), "2026-10-21", senators(),
                                           log=lines.append)
        self.assertEqual((fetched, gaps), (0, 0))
        self.assertFalse(any("[gap]" in x for x in lines))
        self.assertEqual(conn.execute("SELECT positions_fetched FROM it_divisions").fetchone()[0], 0)


class TestSecLeg(unittest.TestCase):
    def test_one_short_gap_line(self):
        url = "https://dati.senato.it/sparql?query=" + "SELECT+x" * 40
        line = secleg_it.senato_gap(refused(url, "it-secleg", "senato-atti-governo"))
        self.assertIn("HTTP Error 403", line)
        self.assertNotIn("sparql?query", line)
        self.assertLess(len(line), 200)


if __name__ == "__main__":
    unittest.main()
