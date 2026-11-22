"""Hungary's committees from the Országgyűlés's public pages (src/hu_felicitas.py
FelicitasCommittees, tools/hu_felicitas.py committees_step; 15 November 2026),
while the W-API answers 401.

Fixtures: the site's own replies, captured from the Mac Mini on 15 November
2026 (tests/fixtures/hu/felicitas/2026-11-15/, README.md there): the committee
list (the invitations search's committee filter), the Legislative Committee's
record, seats and meetings, Agriculture's sub-committees and one
sub-committee's (empty) seat list. No network: a fake client answers from the
files; the records of bodies not captured are the Legislative Committee's,
re-labelled."""
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import hu_felicitas as tool  # noqa: E402
import hu_rollcalls  # noqa: E402
from src import db, drain, hu_felicitas as hf, hu_store, member_intel as mi  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "hu", "felicitas", "2026-11-15")
TAB = "f80042de-578f-4b7c-8a73-a92574a47414"
AG = "43f0864a-5543-433a-86cf-a2b105756379"
AG_CHECK = "5068e26c-f3d2-4a20-be6a-76853af372d3"     # Ellenőrző Albizottság (W-API 003E)
AG_WINE = "57b2da2b-105d-4550-a0a9-9099db19cc64"      # Szőlő-, Bor Albizottság (new, 10 Nov)


def load(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as f:
        return json.load(f)


def empty():
    return {"metadata": {"fields": []}, "rows": [], "response": {"totalSize": 0}}


def mini(uuid, name, honlap, main, kind):
    reply = load("committee-mini.json")
    fields = [f["name"] for f in reply["metadata"]["fields"]]
    row = dict(zip(fields, reply["rows"][0]))
    row.update({"bizottsagId": uuid, "bizottsagNev": name, "honlapUrl": honlap,
                "nemAlbizottsag": main, "bizottsagTipus": kind, "bizottsagAllandoKod": None})
    reply["rows"] = [[row[f] for f in fields]]
    return reply


MINIS = {
    TAB: lambda: load("committee-mini.json"),
    AG: lambda: mini(AG, "Agrár- és Élelmiszergazdasági Bizottság", "43-002J", True, "állandó"),
    AG_CHECK: lambda: mini(AG_CHECK, "Ellenőrző Albizottság", None, False, "albizottság"),
    AG_WINE: lambda: mini(AG_WINE, "Szőlő-, Bor Albizottság", None, False, "albizottság"),
}


class FakeClient:
    def __init__(self, listed=(TAB, AG, AG_CHECK, AG_WINE), fail=()):
        self.posts = []
        self.listed, self.fail = listed, fail

    def post_json(self, url, body, feed, slug):
        b = json.loads(body)
        self.posts.append((url, b))
        if url == hf.COMMITTEES_URL:
            reply = load("committees-list.json")
            # every earlier term's body, and only the current ones asked for
            reply["rows"] = [r for r in reply["rows"] if not hf.UUID.match(r[0])
                             or r[0] in self.listed]
            return reply
        uuid = b.get("pId")
        if uuid in self.fail:
            return empty()
        if hf.COMMITTEE_QUERY in url:
            return MINIS[uuid]()
        if hf.COMMITTEE_MEMBERS_QUERY in url:
            return load("committee-members.json") if uuid == TAB else \
                load("subcommittee-members-5068.json")
        if hf.COMMITTEE_MEETINGS_QUERY in url:
            return load("committee-meetings.json") if uuid == TAB else empty()
        raise AssertionError("unexpected query " + url)


class Parsing(unittest.TestCase):
    def test_list_keeps_the_current_term(self):
        got = hf.parse_committee_list(load("committees-list.json"))
        self.assertEqual(len(got), 40)
        self.assertEqual(got[0], (TAB, "Törvényalkotási Bizottság"))

    def test_record(self):
        c = hf.parse_committee(load("committee-mini.json"))
        self.assertEqual((c["wapi_id"], c["name"], c["kind"], c["main"], c["code"], c["created"]),
                         ("002E", "Törvényalkotási Bizottság", "törvényalkotási", True, "TAB",
                          "2026-05-09"))
        self.assertIsNone(hf.wapi_committee_id(None))

    def test_seats(self):
        seats = hf.parse_committee_members(load("committee-members.json"))
        self.assertEqual(len(seats), 21)
        self.assertEqual(seats[0], {"member_id": "001J", "name": "Dr. Rák Richárd",
                                    "faction": "TISZA", "role": "elnök"})
        # the footnote star is not part of the name
        self.assertIn({"member_id": "h083", "name": "Héjj Dávid", "faction": "Fidesz",
                       "role": "alelnök"}, seats)
        self.assertEqual(hf.parse_committee_members(load("subcommittee-members-5068.json")), [])

    def test_meetings_in_budapest_time(self):
        m = hf.parse_committee_meetings(load("committee-meetings.json"))
        self.assertEqual(len(m), 20)
        # 18:53 UTC on 2 November is 19:53 in Budapest
        self.assertEqual(m[0], {"date": "2026-11-02", "time": "19:53", "number": "23/2026",
                                "kind": "nyilvános",
                                "url": "https://www.parlament.hu/biz43/bizjkv43/TAB/2611021.pdf"})


class Store(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.conn = db.connect(os.path.join(self.dir, "t.db"))
        db.init_db(self.conn)
        hu_store.ensure_schema(self.conn)
        mi.ensure(self.conn)
        # what the W-API left on 21 October: Agriculture and its control
        # sub-committee, with their seats
        self.conn.executemany(
            "INSERT INTO hu_committees (committee_id, name, kind, parent_id, seats, source, "
            "first_seen, last_seen) VALUES (?,?,?,?,?, 'wapi', '2026-10-21', '2026-10-21')",
            [("002E", "Törvényalkotási Bizottság", "törvényalkotási", None, 21),
             ("002J", "Agrár- és Élelmiszergazdasági Bizottság", "állandó", None, 2),
             ("003E", "Ellenőrző Albizottság", "Albizottság", "002J", 3)])
        groups = [mi.group(member_ref=m, name=n, kind="committee", group_type=t, group_key=k,
                           group_name=g, role=r)
                  for m, n, t, k, g, r in (
                      ("0001", "Egy Képviselő", "állandó", "002J",
                       "Agrár- és Élelmiszergazdasági Bizottság", "elnök"),
                      ("0002", "Két Képviselő", "állandó", "002J",
                       "Agrár- és Élelmiszergazdasági Bizottság", "tag"),
                      ("0003", "Három Képviselő", "Albizottság", "003E", "Ellenőrző Albizottság", "elnök"),
                      ("0004", "Négy Képviselő", "Albizottság", "003E", "Ellenőrző Albizottság", "tag"),
                      ("0005", "Öt Képviselő", "Albizottság", "003E", "Ellenőrző Albizottság", "tag"))]
        mi.replace(self.conn, "hu", hu_rollcalls.COMMITTEE_SOURCE, "2026-10-21", groups, (), full=True)
        self.conn.commit()

    def one(self, sql, *a):
        row = self.conn.execute(sql, a).fetchone()
        return tuple(row) if row is not None else None

    def step(self, client, today="2026-11-15"):
        s = {"left": 0, "gaps": 0, "committees": 0, "committee_seats": 0, "committee_meetings": 0}
        gaps = []

        def gap(detail):
            s["gaps"] += 1
            gaps.append(detail)
        tool.committees_step(self.conn, hf.FelicitasCommittees(client), today, drain.Budget(600),
                             gap, s)
        return s, gaps

    def seats(self, key):
        return self.one("SELECT COUNT(*) FROM mi_groups WHERE cc = 'hu' AND source = ? AND "
                        "group_key = ?", hu_rollcalls.COMMITTEE_SOURCE, key)[0]

    def test_committees_keep_the_wapi_ids(self):
        s, gaps = self.step(FakeClient())
        self.assertEqual(gaps, [])
        self.assertEqual((s["committees"], s["committee_meetings"]), (4, 20))
        self.assertEqual(self.one("SELECT name, kind, parent_id, seats, source, last_seen FROM "
                                  "hu_committees WHERE committee_id = '002E'"),
                         ("Törvényalkotási Bizottság", "törvényalkotási", None, 21, "felicitas",
                          "2026-11-15"))
        # the control sub-committee is the W-API's 003E (same name, same parent)
        self.assertEqual(self.one("SELECT parent_id, source FROM hu_committees WHERE "
                                  "committee_id = '003E'"), ("002J", "felicitas"))
        # the wine sub-committee is new: keyed on its UUID, under Agriculture
        self.assertEqual(self.one("SELECT name, parent_id FROM hu_committees WHERE committee_id = ?",
                                  AG_WINE), ("Szőlő-, Bor Albizottság", "002J"))
        self.assertEqual(self.one("SELECT COUNT(*) FROM hu_committees")[0], 4)
        # the site's seats replace the W-API's; empty lists keep the stored seats
        self.assertEqual((self.seats("002E"), self.seats("002J"), self.seats("003E"),
                          self.seats(AG_WINE)), (21, 2, 3, 0))
        self.assertEqual(self.one("SELECT name, role, group_name FROM mi_groups WHERE "
                                  "group_key = '002E' AND member_ref = '001J'"),
                         ("Dr. Rák Richárd", "elnök", "Törvényalkotási Bizottság"))
        self.assertEqual(self.one("SELECT time, url, source FROM hu_committee_meetings WHERE "
                                  "committee_id = '002E' AND date = '2026-11-02'"),
                         ("19:53", "https://www.parlament.hu/biz43/bizjkv43/TAB/2611021.pdf",
                          "felicitas"))

    def test_read_about_once_a_week(self):
        self.step(FakeClient())
        client = FakeClient()
        self.step(client, today="2026-11-18")
        self.assertEqual(client.posts, [])
        self.step(client, today="2026-11-21")
        self.assertTrue(client.posts)

    def test_a_failed_body_keeps_last_runs_seats(self):
        s, gaps = self.step(FakeClient(fail=(TAB,)))
        self.assertEqual(len(gaps), 2)
        self.assertIn("the reply holds no committee", gaps[0])
        self.assertIn("3 of 4 read", gaps[1])
        # the W-API's rows and seats for the Legislative Committee stand
        self.assertEqual(self.one("SELECT source FROM hu_committees WHERE committee_id = '002E'"),
                         ("wapi",))
        self.assertEqual(self.seats("003E"), 3)

    def test_inquiry_committees_by_their_felicitas_type(self):
        self.assertEqual(hu_rollcalls.committee_kind("vizsgálóbizottság"), "inquiry")
        self.assertEqual(hu_rollcalls.committee_kind("vizsgáló"), "inquiry")
        self.assertEqual(hu_rollcalls.committee_kind("állandó"), "committee")


# --- meeting invitations (fixtures from branch claude/hu-felicitas-fixtures-4) ---------

INV_9 = "f05f509b-6e4c-4b2b-8904-afbbfb569103"
INV_14 = "fcb08dc4-c312-4a9b-b054-24be04ccaec2"
INV_3 = "382adffa-596c-4519-b88d-893dd65e5b56"     # not captured: its page fails here


def page(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as f:
        return f.read()


class InvitationClient:
    def __init__(self, ids=(INV_9, INV_14, INV_3)):
        self.ids, self.posts, self.gets = ids, [], []

    def post_json(self, url, body, feed, slug):
        self.posts.append((url, json.loads(body)))
        assert hf.INVITATIONS_QUERY in url, url
        reply = load("committee-invitations-upcoming.json")
        reply["rows"] = [[i] for i in self.ids]
        reply["response"]["totalSize"] = len(self.ids)
        return reply

    def get_text(self, url, feed, slug):
        self.gets.append(url)
        for iid, name in ((INV_9, "invitation-f05f509b.html"), (INV_14, "invitation-fcb08dc4.html")):
            if url.endswith(iid):
                return page(name)
        return "<html><body>Request rejected</body></html>"


class Invitations(unittest.TestCase):
    def setUp(self):
        self.conn = db.connect(os.path.join(tempfile.mkdtemp(), "t.db"))
        db.init_db(self.conn)
        hu_store.ensure_schema(self.conn)
        self.conn.executemany(
            "INSERT INTO hu_committees (committee_id, name, kind, parent_id, source) VALUES (?,?,?,?,'wapi')",
            [("0034", "A Végrehajtási Visszaéléseket Feltáró Vizsgálóbizottság", "vizsgáló", None),
             ("002J", "Agrár- és Élelmiszergazdasági Bizottság", "állandó", None),
             ("003E", "Ellenőrző Albizottság", "Albizottság", "002J")])
        self.conn.execute("INSERT INTO hu_papers (paper_key, izon, kind, title, source) VALUES "
                          "('T/961', '961', 'T', 'cím', 'felicitas')")
        self.conn.commit()

    def step(self, client, today="2026-11-15"):
        s, gaps = {"left": 0, "invitations": 0}, []
        tool.invitations_step(self.conn, hf.FelicitasInvitations(client), today, drain.Budget(600),
                              gaps.append, s)
        return s, gaps

    def test_parse(self):
        inv = hf.parse_invitation(page("invitation-f05f509b.html"))
        self.assertEqual((inv["committee"], inv["date"], inv["time"], inv["modified"]),
                         ("A Végrehajtási Visszaéléseket Feltáró Vizsgálóbizottság", "2026-11-18",
                          "09:00", "2026-11-12"))
        self.assertEqual(inv["place"], "az Országház Apponyi Albert gróf termében (főemelet 58.)")
        self.assertEqual(len(inv["agenda"]), 1)
        self.assertTrue(inv["agenda"][0].startswith("Dr. Bárándy Péter, volt igazságügyi miniszter"))
        self.assertIn("HHSZ 108. §", inv["note"])
        # the site's cookie script is markup only: never part of what is read
        self.assertNotIn("setCookie", json.dumps(inv, ensure_ascii=False))
        self.assertIsNone(hf.parse_invitation("<html><body>Request rejected</body></html>"))
        self.assertEqual(hf.invitation_when("2026. december 2-án (szerda) 10.30 órakor"),
                         ("2026-12-02", "10:30"))

    def test_invitations_become_meetings_and_agenda_points(self):
        s, gaps = self.step(InvitationClient())
        self.assertEqual(s["invitations"], 2)
        self.assertEqual(len(gaps), 1)
        self.assertIn(INV_3, gaps[0])
        rows = self.conn.execute("SELECT committee_id, date, time, place, invitation_id, url FROM "
                                 "hu_committee_meetings ORDER BY time").fetchall()
        self.assertEqual([tuple(r[:3]) for r in rows], [("0034", "2026-11-18", "09:00"),
                                                         ("0034", "2026-11-18", "14:00")])
        self.assertEqual(rows[0][4], INV_9)
        self.assertTrue(rows[0][5].endswith("/hivatalos-meghivo-html/" + INV_9))
        from src.agendas import hu as hu_agenda
        got = hu_agenda.read_store(self.conn, "2026-11-15", 14, log=lambda *a: None)
        p = [x for x in got.points if x["kind"] == "committee"]
        self.assertEqual(len(p), 2)
        self.assertEqual((p[0]["body"], p[0]["time"]),
                         ("A Végrehajtási Visszaéléseket Feltáró Vizsgálóbizottság", "09:00"))
        self.assertIn("Bárándy Péter", p[0]["detail"])
        self.assertIn("Apponyi", p[0]["detail"])
        self.assertIn("Bárándy Péter", p[0]["text"])

    def test_withdrawn_only_after_a_full_read(self):
        self.step(InvitationClient())
        # the 3rd page still fails: nothing is marked withdrawn
        self.step(InvitationClient(ids=(INV_9, INV_3)))
        self.assertIsNone(self.conn.execute("SELECT withdrawn FROM hu_committee_meetings WHERE "
                                            "invitation_id = ?", (INV_14,)).fetchone()[0])
        self.step(InvitationClient(ids=(INV_9,)))
        self.assertEqual(self.conn.execute("SELECT withdrawn FROM hu_committee_meetings WHERE "
                                           "invitation_id = ?", (INV_14,)).fetchone()[0], "2026-11-15")
        from src.agendas import hu as hu_agenda
        got = hu_agenda.read_store(self.conn, "2026-11-15", 14, log=lambda *a: None)
        self.assertEqual([x["time"] for x in got.points if x["kind"] == "committee"], ["09:00"])

    def test_committee_by_name(self):
        self.assertEqual(tool.invitation_committee(
            self.conn, "Agrár- és Élelmiszergazdasági Bizottság Ellenőrző Albizottsága"), "003E")
        self.assertEqual(tool.invitation_committee(self.conn, "Az Agrár- és Élelmiszergazdasági "
                                                   "Bizottság"), "002J")
        self.assertIsNone(tool.invitation_committee(self.conn, "Valami Bizottság"))
        # an agenda naming a stored paper refs it
        page_ = page("invitation-fcb08dc4.html").replace("meghallgatása</div>",
                                                         "meghallgatása a T/961. számú javaslatról</div>")
        client = InvitationClient(ids=(INV_14,))
        client.get_text = lambda url, feed, slug: page_
        self.step(client)
        from src.agendas import hu as hu_agenda
        got = hu_agenda.read_store(self.conn, "2026-11-15", 14, log=lambda *a: None)
        self.assertEqual([x["refs"] for x in got.points if x["kind"] == "committee"], [["T/961"]])


class SkipWhenWapiAnswers(unittest.TestCase):
    def test_public_pages_not_read_when_the_wapi_read_members_today(self):
        path = os.path.join(tempfile.mkdtemp(), "t.db")
        conn = db.connect(path)
        db.init_db(conn)
        hu_store.ensure_schema(conn)
        import datetime
        today = datetime.date.today().isoformat()
        self.assertFalse(tool.wapi_answered(conn, today))
        conn.execute("INSERT INTO hu_members (member_id, name, current, source, last_seen) VALUES "
                     "('0032', 'Árvay Nikolett', 1, 'wapi', ?)", (today,))
        conn.commit()
        self.assertTrue(tool.wapi_answered(conn, today))
        conn.close()
        # no client is built: nothing is asked
        self.assertEqual(tool.main(["--db", path, "--raw-dir", tempfile.mkdtemp()]), 0)


if __name__ == "__main__":
    unittest.main()
