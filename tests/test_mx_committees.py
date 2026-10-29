"""Mexico's committees from the Chamber's GraphQL API (tools/mx_committees.py,
29 October 2026: Chris approved its use). No network. The replies below are
HAND-WRITTEN in the shape the site's bundle selects (field for field); the real
shapes come from the sample fetch's graphql-* replies, until then unverified."""

import json
import os
import sqlite3
import sys
import unittest
import urllib.error
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import mx_committees as mxc  # noqa: E402
from src import agenda, db, mx_store  # noqa: E402
from src.agendas import mx as mxa  # noqa: E402
from src.http import FetchError  # noqa: E402

OID = "d570e13a-5ea3-42fc-9be6-bf82acc0b638"
COMMITTEES = {"data": {"getAllComisiones": [
    {"Oid": OID, "Nombre": "Comisión de Salud", "NombreCorto": "Salud", "AcronimoComision": "CS",
     "IdComision": "45"},
    {"Oid": "aaaa-bbbb", "Nombre": "Comisión de Igualdad de Género", "NombreCorto": "Igualdad",
     "AcronimoComision": "CIG", "IdComision": "21"}]}}
MEMBERS = {"data": {"getIntComision": [
    {"Oid": "m1", "OidDiputado": "d-1", "DiputadoNombre": "María Teresa Ealy Díaz", "Partido": "MORENA",
     "OidComision": OID, "NombreComision": "Salud", "Estado": "Ciudad de México", "OrdenRol": 1,
     "Rol": "Presidenta", "Licencia": False, "OcultarNombre": False},
    {"Oid": "m2", "OidDiputado": "d-2", "DiputadoNombre": "Nombre Oculto", "Partido": "PAN",
     "OrdenRol": "3", "Rol": "Integrante", "OcultarNombre": True}]}}
MEETINGS = {"data": {"getReunionComision": [
    {"Oid": "r1", "NombreReunion": "Décima Reunión Ordinaria", "Comision": OID,
     "NombreComision": "Comisión de Salud", "Fecha": "2026-11-04T10:00:00",
     "UrlConvocatoria": "https://web.diputados.gob.mx/x/conv.pdf", "UrlOrdenDia": None},
    {"Oid": "r0", "NombreReunion": "Novena Reunión Ordinaria", "Fecha": "15/10/2026",
     "UrlActa": "https://web.diputados.gob.mx/x/acta.pdf"}]}}


class Client:
    def __init__(self, replies, allowed=True):
        self.replies, self._allowed, self.posted = replies, allowed, []

    def allowed(self, url):
        return self._allowed

    def post_json(self, url, body, feed, slug, **_):
        q = json.loads(body)["query"]
        self.posted.append(q)
        for key, reply in self.replies.items():
            if key in q:
                if isinstance(reply, Exception):
                    raise reply
                return reply
        return {"data": {}}


def store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    mx_store.ensure_schema(conn)
    conn.execute("INSERT INTO mx_members (member_key, legislature, dipt, name, party) VALUES "
                 "('66/101', 66, 101, 'Ealy Díaz María Teresa', 'MORENA')")
    conn.commit()
    return conn


def go(conn, client, state=None, today="2026-10-29"):
    run = mxc.Run(conn, client, today, mock.Mock(exhausted=lambda: False), log=lambda *a: None)
    with mock.patch.object(mxc.db, "record_gap", lambda c, f, d, *a, **k: None):
        mxc.collect(run, state if state is not None else {})
    return run


class Queries(unittest.TestCase):
    def test_the_bundles_queries_without_location_or_extension(self):
        for q in (mxc.Q_COMMITTEES, mxc.Q_MEMBERS, mxc.Q_MEETINGS):
            self.assertNotIn("Ubicacion", q)
            self.assertNotIn("Extencion", q)
        self.assertIn("getAllComisiones(Legislacion:", mxc.Q_COMMITTEES)
        self.assertEqual(json.loads(mxc.body("{ x }")), {"operationName": None, "variables": {},
                                                         "query": "{ x }"})

    def test_ids_cannot_break_out_of_the_literal(self):
        self.assertEqual(mxc._safe('a"){ evil }'), "aevil")

    def test_dates_in_every_shape(self):
        self.assertEqual(mxc.when("2026-11-04T10:00:00"), ("2026-11-04", "10:00"))
        self.assertEqual(mxc.when("2026-11-04T00:00:00"), ("2026-11-04", None))
        self.assertEqual(mxc.when("15/10/2026"), ("2026-10-15", None))
        self.assertEqual(mxc.when("4 de noviembre de 2026"), ("2026-11-04", None))
        self.assertEqual(mxc.when(1793815200000)[0], "2026-11-04")
        self.assertEqual(mxc.when(None), (None, None))

    def test_errors_reply_is_an_exception(self):
        c = Client({"getAllComisiones": {"errors": [{"message": "Cannot query field"}]}})
        with self.assertRaises(mxc.GraphQLError):
            mxc.ask(c, mxc.Q_COMMITTEES % "LXVI", "x")


class Collect(unittest.TestCase):
    def test_committees_members_and_meetings_stored(self):
        conn = store()
        state = {}
        run = go(conn, Client({"getAllComisiones": COMMITTEES, "getIntComision": MEMBERS,
                               "getReunionComision": MEETINGS}), state)
        self.assertEqual(run.gaps, [])
        self.assertEqual(state["legislature"], "LXVI")
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM mx_committees").fetchone()[0], 2)
        rows = conn.execute("SELECT member_key, name, party, role, role_order FROM mx_committee_members "
                            "WHERE committee_oid = ? ORDER BY role_order", (OID,)).fetchall()
        self.assertEqual(rows[0], ("66/101", "María Teresa Ealy Díaz", "MORENA", "Presidenta", 1))
        self.assertEqual(rows[1][:2], (None, None))          # OcultarNombre: no name kept
        meet = dict((r[0], r[1:]) for r in conn.execute(
            "SELECT oid, date, time, convocatoria, acta FROM mx_committee_meetings"))
        self.assertEqual(meet["r1"][:3], ("2026-11-04", "10:00", "https://web.diputados.gob.mx/x/conv.pdf"))
        self.assertEqual(meet["r0"][0], "2026-10-15")

    def test_members_only_every_28_days(self):
        conn = store()
        replies = {"getAllComisiones": COMMITTEES, "getIntComision": MEMBERS, "getReunionComision": MEETINGS}
        go(conn, Client(replies))
        c2 = Client(replies)
        go(conn, c2, {"legislature": "LXVI"}, today="2026-11-12")
        self.assertFalse(any("getIntComision" in q for q in c2.posted))
        self.assertEqual(sum("getReunionComision" in q for q in c2.posted), 2)

    def test_legislature_tried_in_turn(self):
        conn = store()
        c = Client({'Legislacion: "66"': COMMITTEES, "getReunionComision": MEETINGS,
                    "getIntComision": MEMBERS})
        state = {}
        go(conn, c, state)
        self.assertEqual(state["legislature"], "66")
        self.assertIn('Legislacion: "LXVI"', c.posted[0])

    def test_robots_refusal_asks_nothing(self):
        conn = store()
        c = Client({"getAllComisiones": COMMITTEES}, allowed=False)
        run = go(conn, c)
        self.assertEqual(c.posted, [])
        self.assertEqual(len(run.gaps), 1)

    def test_transport_failures_stop_after_three(self):
        conn = store()
        err = FetchError(mxc.ENDPOINT, mxc.FEED, "x", 1, urllib.error.HTTPError(mxc.ENDPOINT, 500, "e", {}, None))
        many = {"data": {"getAllComisiones": [{"Oid": "c%d" % i, "Nombre": "C%d" % i} for i in range(6)]}}
        c = Client({"getAllComisiones": many, "getReunionComision": err})
        run = go(conn, c)
        self.assertEqual(sum("getReunionComision" in q for q in c.posted), 3)
        self.assertEqual(len(run.gaps), 3)


class AgendaFill(unittest.TestCase):
    def test_meetings_ahead_join_the_gaceta_points_without_duplicates(self):
        conn = store()
        go(conn, Client({"getAllComisiones": COMMITTEES, "getIntComision": MEMBERS,
                         "getReunionComision": MEETINGS}))
        conn.execute("INSERT INTO mx_committee_meetings (oid, committee, name, date) VALUES "
                     "('r9', 'Comisión de Igualdad de Género', 'Reunión', '2026-11-05')")
        gaceta = agenda.point("conv-x", "2026-11-05", "De la Comisión de Igualdad de Género, a la reunión",
                              body="Comisión de Igualdad de Género", kind="committee")
        got = mxa.fill_from_store(conn, "2026-10-29", 14, agenda.fetched([gaceta]), log=lambda *a: None)
        ids = [p["item_id"] for p in got.points]
        self.assertEqual(ids, ["conv-x", "gql-r1"])          # r9 is the Gaceta's; r0 is past
        p = got.points[1]
        self.assertEqual((p["date"], p["time"], p["kind"]), ("2026-11-04", "10:00", "committee"))
        self.assertEqual(p["url"], "https://web.diputados.gob.mx/x/conv.pdf")

    def test_no_table_leaves_the_gaceta_alone(self):
        conn = sqlite3.connect(":memory:")
        f = agenda.fetched([])
        self.assertIs(mxa.fill_from_store(conn, "2026-10-29", 14, f), f)


if __name__ == "__main__":
    unittest.main()
