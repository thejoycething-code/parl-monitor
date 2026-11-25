"""Past legislators from Open States' people repository
(tools/us_states_past_people.py, 25 November 2026): name forms, the seat on
the vote's date, unique matches only, person_id the only write."""

import io
import os
import sys
import tarfile
import unittest
from contextlib import redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import us_states_past_people as P  # noqa: E402
from src import db, us_states_store as uss  # noqa: E402

J = "ocd-jurisdiction/country:us/state:{0}/government"


def yml(pid, name, given, family, roles, others=()):
    out = ["id: ocd-person/{0}".format(pid), "name: '{0}'".format(name),
           "given_name: '{0}'".format(given), "family_name: {0}".format(family), "roles:"]
    for typ, st, start, end in roles:
        out.append("- type: {0}".format(typ))
        out.append("  jurisdiction: {0}".format(J.format(st)))
        if start:
            out.append("  start_date: '{0}'".format(start))
        if end:
            out.append("  end_date: '{0}'".format(end))
    if others:
        out.append("other_names:")
        out += ["- name: {0}".format(o) for o in others]
    return "\n".join(out) + "\n"


FILES = {
    "people-main/data/va/retired/a.yml": yml("a1", "Mark L. Cole", "Mark", "Cole",
                                             [("lower", "va", "2002-01-09", "2022-01-12")]),
    "people-main/data/va/retired/b.yml": yml("b1", "Ben Cole", "Ben", "Cole",
                                             [("lower", "va", "2024-01-10", "")]),
    "people-main/data/tx/retired/c.yml": yml("c1", 'Chris "Kit" Turner', 'Chris "Kit"', "Turner",
                                             [("lower", "tx", "2013-01-08", "2023-01-10")]),
    "people-main/data/tx/legislature/d.yml": yml("d1", "Sylvester Turner", "Sylvester", "Turner",
                                                 [("upper", "tx", "2019-01-08", "")]),
    "people-main/data/me/retired/e.yml": yml("e1", "Seth Brooks", "Seth", "Brooks",
                                             [("lower", "me", "2018-12-05", "2022-12-07")]),
    "people-main/data/md/retired/f.yml": yml("f1", "Alonzo Washington", "Alonzo", "Washington",
                                             [("upper", "md", "2019-01-09", "")]),
    "people-main/data/md/retired/g.yml": yml("g1", "Mary Washington", "Mary", "Washington",
                                             [("upper", "md", "2019-01-09", "")]),
    "people-main/data/md/executive/h.yml": yml("h1", "Wes Moore", "Wes", "Moore",
                                               [("governor", "md", "2023-01-18", "")]),
    "people-main/data/va/municipalities.yml": "- x\n",
}


def tarball(files=FILES):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        for name, text in files.items():
            data = text.encode()
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    return buf.getvalue()


def people():
    sitting, retired = P.read_tarball(tarball())
    out = {}
    for p in sitting + retired:
        out.setdefault(p["state"], []).append(p)
    return sitting, retired, out


class ParseTests(unittest.TestCase):
    def test_name_forms_of_the_older_files(self):
        self.assertEqual(P.parse_voter("Carter, G."), ("carter", "g"))
        self.assertEqual(P.parse_voter("BROOKS of Lewiston"), ("brooks", None))
        self.assertEqual(P.parse_voter("Luz Rivas"), ("rivas", "luz"))
        self.assertEqual(P.parse_voter("C. Fite"), ("fite", "c"))
        self.assertEqual(P.parse_voter("Edmunds, James E., II"), ("edmunds", "james"))
        self.assertEqual(P.parse_voter("JONES"), ("jones", None))
        self.assertEqual(P.parse_voter("Otten (Herman)"), ("otten", "herman"))
        self.assertEqual(P.parse_voter("BEEBE-CENTER of Rockland"), ("beebe-center", None))

    def test_only_legislative_seats_in_the_state_are_read(self):
        sitting, retired, _ = people()
        self.assertEqual(len(sitting), 1)
        self.assertEqual(sorted(p["person_id"][-2:] for p in retired), ["a1", "b1", "c1", "e1", "f1", "g1"])


class MatchTests(unittest.TestCase):
    def setUp(self):
        self.people = people()[2]

    def m(self, *a):
        return P.match(self.people, *a)

    def test_the_seat_on_the_vote_date_decides(self):
        # Two Coles in Virginia's House, never at once.
        self.assertEqual(self.m("va", "lower", "2020-09-25", "Cole")[0], "ocd-person/a1")
        self.assertEqual(self.m("va", "lower", "2025-02-01", "COLE")[0], "ocd-person/b1")
        self.assertEqual(self.m("va", "lower", "2023-06-01", "Cole"), (None, "no match"))

    def test_first_name_nickname_and_initial(self):
        self.assertEqual(self.m("va", "", "2020-09-25", "Cole, Mark L."), ("ocd-person/a1", "full name"))
        self.assertEqual(self.m("tx", "lower", "2019-05-02", "Turner, C."), ("ocd-person/c1", "initial"))
        self.assertEqual(self.m("tx", "lower", "2019-05-02", "Kit Turner"), ("ocd-person/c1", "full name"))
        self.assertEqual(self.m("va", "", "2020-09-25", "Cole, Ben")[1], "no match")

    def test_ambiguity_stays_unlinked_and_the_chamber_narrows(self):
        self.assertEqual(self.m("md", "upper", "2020-03-02", "Washington"), (None, "ambiguous"))
        self.assertEqual(self.m("md", "upper", "2020-03-02", "Washington, M.")[0], "ocd-person/g1")
        # No chamber on the vote: both Turners sat in 2019, so a surname is not enough.
        self.assertEqual(self.m("tx", "", "2019-05-02", "Turner"), (None, "ambiguous"))
        self.assertEqual(self.m("tx", "upper", "2019-05-02", "Turner")[0], "ocd-person/d1")
        self.assertEqual(self.m("me", "lower", "2021-05-19", "BROOKS of Lewiston")[0], "ocd-person/e1")


class LinkTests(unittest.TestCase):
    def test_only_null_person_ids_are_written_and_nothing_else_changes(self):
        conn = db.init_db(db.connect(":memory:"))
        uss.ensure_schema(conn)
        conn.executemany("INSERT INTO uss_votes (vote_id, bill_id, state, session, date, chamber) "
                         "VALUES (?,?,?,?,?,?)",
                         [("v1", "b", "va", "2020", "2020-09-25T00:00:00", "lower"),
                          ("v2", "b", "md", "2020", "2020-03-02", "upper")])
        conn.executemany("INSERT INTO uss_vote_people (vote_id, seq, voter_name, person_id, option) "
                         "VALUES (?,?,?,?,?)",
                         [("v1", 0, "Cole", None, "yes"), ("v1", 1, "Cole", "ocd-person/kept", "no"),
                          ("v2", 0, "Washington", None, "no")])
        _s, retired, ppl = people()
        P.store_retired(conn, retired, "2026-11-25")
        rows = lambda sql: [tuple(r) for r in conn.execute(sql).fetchall()]  # noqa: E731
        before = rows("SELECT vote_id, seq, voter_name, option FROM uss_vote_people ORDER BY 1, 2")
        linked, left = P.link(conn, ppl)
        self.assertEqual(linked, {"surname": 1})
        self.assertEqual(left, {"ambiguous": 1})
        self.assertEqual(rows("SELECT person_id FROM uss_vote_people ORDER BY vote_id, seq"),
                         [("ocd-person/a1",), ("ocd-person/kept",), (None,)])
        self.assertEqual(rows("SELECT vote_id, seq, voter_name, option FROM uss_vote_people "
                              "ORDER BY 1, 2"), before)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM uss_people_past").fetchone()[0], 6)

    def test_every_link_is_recorded_and_undo_resets_exactly_those(self):
        conn = db.init_db(db.connect(":memory:"))
        uss.ensure_schema(conn)
        conn.executemany("INSERT INTO uss_votes (vote_id, bill_id, state, session, date, chamber) "
                         "VALUES (?,?,?,?,?,?)",
                         [("v1", "b", "va", "2020", "2020-09-25", "lower"),
                          ("v2", "b", "tx", "2019", "2019-05-02", "lower")])
        conn.executemany("INSERT INTO uss_vote_people (vote_id, seq, voter_name, person_id, option) "
                         "VALUES (?,?,?,?,?)",
                         [("v1", 0, "Cole", None, "yes"), ("v1", 1, "Cole", "ocd-person/kept", "no"),
                          ("v2", 0, "Turner, C.", None, "yes")])
        P.link(conn, people()[2], today="2026-11-25")
        rows = lambda sql: [tuple(r) for r in conn.execute(sql).fetchall()]  # noqa: E731
        self.assertEqual(rows("SELECT vote_id, seq, person_id, kind, linked_on FROM uss_vote_links "
                              "ORDER BY 1, 2"),
                         [("v1", 0, "ocd-person/a1", "past-people:surname", "2026-11-25"),
                          ("v2", 0, "ocd-person/c1", "past-people:initial", "2026-11-25")])
        self.assertEqual(P.undo(conn, "surname"), 1)
        self.assertEqual(rows("SELECT vote_id, seq, person_id, option FROM uss_vote_people "
                              "ORDER BY 1, 2"),
                         [("v1", 0, None, "yes"), ("v1", 1, "ocd-person/kept", "no"),
                          ("v2", 0, "ocd-person/c1", "yes")])
        self.assertEqual(rows("SELECT kind FROM uss_vote_links"), [("past-people:initial",)])
        # A person set since by someone else is left alone.
        conn.execute("UPDATE uss_vote_people SET person_id='ocd-person/other' WHERE vote_id='v2'")
        self.assertEqual(P.undo(conn, "all"), 0)
        self.assertEqual(rows("SELECT person_id FROM uss_vote_people WHERE vote_id='v2'"),
                         [("ocd-person/other",)])

    def test_main_archives_the_tarball_and_reports_before_and_after(self):
        import tempfile
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "s.db")
            conn = db.init_db(db.connect(path))
            uss.ensure_schema(conn)
            conn.execute("INSERT INTO uss_votes (vote_id, bill_id, state, session, date, chamber) "
                         "VALUES ('v1','b','va','2020','2020-09-25','lower')")
            conn.execute("INSERT INTO uss_vote_people (vote_id, seq, voter_name, option) "
                         "VALUES ('v1', 0, 'Cole', 'yes')")
            conn.commit()
            conn.close()
            asked = []

            class Client:
                def __init__(self, raw_dir=None):
                    pass

                def get_bytes(self, url, feed, slug, timeout=None, archive=True, **kw):
                    asked.append((url, archive))
                    return tarball()

            out = io.StringIO()
            with mock.patch.object(P, "HttpClient", Client), redirect_stdout(out):
                rc = P.main(["--db", path, "--raw-dir", tmp])
            self.assertEqual(rc, 0)
            self.assertEqual(asked, [(P.TARBALL, True)])        # archived, one request
            self.assertIn("2020: 1 position(s); unlinked 1 (100.0%) before, 0 (0.0%) after",
                          out.getvalue())


if __name__ == "__main__":
    unittest.main()
