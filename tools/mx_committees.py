#!/usr/bin/env python3
"""Mexico, Cámara de Diputados: its committees, their members and their
meetings, from the GraphQL API behind web.diputados.gob.mx (29 October 2026).
RUNS ON GITHUB'S RUNNERS ONLY, as a step of jobs/mx-collect.sh in the
fortnightly mx-weekly.yml run (X9: the Chamber's hosts refuse UK addresses;
port 4001 is unreachable from the laptop and the Mac Mini).

    python3 tools/mx_committees.py                   # the weekly step
    python3 tools/mx_committees.py --dry-run --db /tmp/mx.db

THE SOURCE. web.diputados.gob.mx is one Angular page; its main bundle
(main.88fd5562960cf0e75e83.js, read by the sample fetch of 29 October 2026,
run 40957297719) sends every query to Apollo at ENDPOINT, by POST, with no
key, token or authorization header. robots.txt on micrositios.diputados.gob.mx
allows /graphql (third sample, run 40971710008). CHRIS APPROVED its use on 29
October 2026 ("Yes"), since robots allows it. The queries below are the
bundle's own, field for field, with the fields we do not keep left out (the
office location 'Ubicacion' and telephone extension 'Extencion' of a member,
a meeting's files, photos and videos):

    { getAllComisiones(Legislacion: "<leg>") { Oid Nombre NombreCorto AcronimoComision IdComision } }
    { getIntComision(Oid: "<committee Oid>") { Oid OidDiputado DiputadoNombre Partido
        OidComision NombreComision Estado OrdenRol Rol Licencia OcultarNombre } }
    { getReunionComision(Oid: "<committee Oid>") { Oid NombreReunion Comision NombreComision
        Fecha UrlConvocatoria UrlOrdenDia UrlListaAsistencia UrlActa UrlVersionEstenografica } }

The value the site passes as Legislacion lives in a lazily loaded chunk the
sample did not read: LEGISLATURES are tried in order and the one that answers
is remembered (data/mx-committees-state.json). RESPONSE SHAPES ARE UNVERIFIED
until the sample fetch's three graphql-* replies are read: the reader takes
{"data": {<query>: [ ... ]}} and is tolerant of missing fields, a single
object for a list, and dates as ISO, ISO with time, epoch milliseconds,
'dd/mm/yyyy' or '29 de octubre de 2026'.

WHAT A RUN DOES. robots.txt asked (src/robots_guard; refused or unreachable is
Disallow and the step stops). The committee list (one query). Then, oldest
read first and within the time budget, each committee's meetings (every run)
and members (every MEMBERS_DAYS). One query every HOST_DELAY seconds. Members
are matched to mx_members by the words of the name (tools/mx_gaceta.name_key),
never guessed; a member whose name the API hides (OcultarNombre) is stored
without one. Meetings go to mx_committee_meetings; src/agendas/mx.py
fill_from_store adds those ahead to the Gaceta's agenda (country_agenda, cc
'mx') -- this step runs BEFORE tools/mx_gaceta.py for that -- leaving out a
meeting the Gaceta's convocatorias already carry for the same committee and
day.

ONE WRITER AT A TIME on data/parl-monitor.db. Exit 3: stored what it could and
recorded gaps; 1: nothing usable.
"""

from __future__ import annotations

import argparse
import datetime
import importlib.util
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, drain, mx_store  # noqa: E402
from src.http import FetchError  # noqa: E402

FEED = "mx-committees"
ENDPOINT = "https://micrositios.diputados.gob.mx:4001/graphql"
STATE = os.path.join(ROOT, "data", "mx-committees-state.json")
LEGISLATURES = ("LXVI", "66")
MEMBERS_DAYS = 28
HOST_DELAY = 2.0
BUDGET_S = 300.0

Q_COMMITTEES = ('{ getAllComisiones(Legislacion: "%s") { Oid Nombre NombreCorto AcronimoComision '
                'IdComision } }')
Q_MEMBERS = ('{ getIntComision(Oid: "%s") { Oid OidDiputado DiputadoNombre Partido OidComision '
             'NombreComision Estado OrdenRol Rol Licencia OcultarNombre } }')
Q_MEETINGS = ('{ getReunionComision(Oid: "%s") { Oid NombreReunion Comision NombreComision Fecha '
              'UrlConvocatoria UrlOrdenDia UrlListaAsistencia UrlActa UrlVersionEstenografica } }')

MONTHS = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7,
          "agosto": 8, "septiembre": 9, "setiembre": 9, "octubre": 10, "noviembre": 11,
          "diciembre": 12}


def _mx_gaceta():
    name = "mx_gaceta"
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tools", "mx_gaceta.py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def make_client(raw_dir=None):
    client = _mx_gaceta().make_client(raw_dir)
    client.set_host_throttle("micrositios.diputados.gob.mx:4001", HOST_DELAY)
    client.set_host_throttle("micrositios.diputados.gob.mx", HOST_DELAY)
    return client


def body(query):
    """The request Apollo sends for an inline query."""
    return json.dumps({"operationName": None, "variables": {}, "query": query})


def _safe(value):
    """An Oid or legislature as a GraphQL string literal's contents: only the
    characters an id carries."""
    return re.sub(r"[^A-Za-z0-9_-]", "", str(value or ""))


class GraphQLError(Exception):
    pass


def ask(client, query, slug):
    """data[<the query's field>] as a list ([] when null). Raises GraphQLError
    on an 'errors' reply, FetchError on a transport failure."""
    got = client.post_json(ENDPOINT, body(query), FEED, slug)
    if isinstance(got, (bytes, str)):
        got = json.loads(got)
    if not isinstance(got, dict):
        raise GraphQLError("reply is not a JSON object")
    if got.get("errors"):
        msgs = "; ".join(str((e or {}).get("message", e))[:120] for e in got["errors"][:3])
        raise GraphQLError(msgs)
    field = re.search(r"\{\s*(\w+)\s*\(", query).group(1)
    data = (got.get("data") or {}).get(field)
    if data is None:
        return []
    return data if isinstance(data, list) else [data]


def when(value):
    """(ISO date, 'HH:MM' or None) from the API's Fecha, whatever its shape."""
    if value in (None, ""):
        return None, None
    if isinstance(value, (int, float)) or (isinstance(value, str) and re.fullmatch(r"\d{12,14}", value)):
        d = datetime.datetime.fromtimestamp(int(value) / 1000, datetime.timezone.utc)
        d = d - datetime.timedelta(hours=6)          # Mexico City, UTC-6 (no DST since 2022)
        return d.date().isoformat(), (d.strftime("%H:%M") if (d.hour, d.minute) != (0, 0) else None)
    t = str(value).strip()
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2}):(\d{2}))?", t)
    if m:
        hm = "{0}:{1}".format(m.group(4), m.group(5)) if m.group(4) and m.group(4) + m.group(5) != "0000" else None
        try:
            return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3))).isoformat(), hm
        except ValueError:
            return None, None
    m = re.match(r"(\d{1,2})/(\d{1,2})/(\d{4})(?:\s+(\d{1,2}):(\d{2}))?", t)
    if m:
        try:
            iso = datetime.date(int(m.group(3)), int(m.group(2)), int(m.group(1))).isoformat()
        except ValueError:
            return None, None
        return iso, ("{0:02d}:{1}".format(int(m.group(4)), m.group(5)) if m.group(4) else None)
    m = re.search(r"(\d{1,2})\s+de\s+([a-záéíóú]+)\s+(?:de|del)\s+(\d{4})", t.lower())
    if m and _mx_gaceta().fold(m.group(2)) in MONTHS:
        try:
            return datetime.date(int(m.group(3)), MONTHS[_mx_gaceta().fold(m.group(2))],
                                 int(m.group(1))).isoformat(), None
        except ValueError:
            return None, None
    return None, None


def _s(v):
    return " ".join(str(v).split()) if v not in (None, "") else None


def _truthy(v):
    return v is True or str(v).strip().lower() in ("true", "1", "si", "sí", "yes")


# --- the store ---------------------------------------------------------------------

def store_committees(conn, rows, leg, today):
    n = 0
    for r in rows:
        oid = _s(r.get("Oid"))
        if not oid:
            continue
        n += 1
        conn.execute(
            "INSERT INTO mx_committees (oid, legislature, name, short_name, acronym, id_comision, "
            "first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(oid) DO UPDATE SET "
            "legislature=excluded.legislature, name=excluded.name, short_name=excluded.short_name, "
            "acronym=excluded.acronym, id_comision=excluded.id_comision, last_seen=excluded.last_seen",
            (oid, leg, _s(r.get("Nombre")), _s(r.get("NombreCorto")), _s(r.get("AcronimoComision")),
             _s(r.get("IdComision")), today, today))
    return n


def store_members(conn, committee_oid, rows, members, today):
    mg = _mx_gaceta()
    conn.execute("DELETE FROM mx_committee_members WHERE committee_oid = ?", (committee_oid,))
    n = 0
    for r in rows:
        moid = _s(r.get("OidDiputado")) or _s(r.get("Oid"))
        if not moid:
            continue
        hidden = _truthy(r.get("OcultarNombre"))
        name = None if hidden else _s(r.get("DiputadoNombre"))
        key = members.get(mg.name_key(name)) if name else None
        try:
            order = int(r.get("OrdenRol")) if r.get("OrdenRol") not in (None, "") else None
        except (TypeError, ValueError):
            order = None
        conn.execute(
            "INSERT OR REPLACE INTO mx_committee_members (committee_oid, member_oid, member_key, name, "
            "party, role, role_order, state, on_leave, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (committee_oid, moid, key, name, _s(r.get("Partido")), _s(r.get("Rol")), order,
             _s(r.get("Estado")), _s(r.get("Licencia")), today))
        n += 1
    return n


def store_meetings(conn, committee_oid, committee_name, rows, today):
    n = 0
    for r in rows:
        oid = _s(r.get("Oid"))
        if not oid:
            continue
        date, hm = when(r.get("Fecha"))
        n += 1
        conn.execute(
            "INSERT INTO mx_committee_meetings (oid, committee_oid, committee, name, date, time, "
            "convocatoria, orden_dia, asistencia, acta, estenografica, first_seen, last_seen) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(oid) DO UPDATE SET "
            "committee=excluded.committee, name=excluded.name, date=excluded.date, time=excluded.time, "
            "convocatoria=excluded.convocatoria, orden_dia=excluded.orden_dia, "
            "asistencia=excluded.asistencia, acta=excluded.acta, estenografica=excluded.estenografica, "
            "last_seen=excluded.last_seen",
            (oid, committee_oid, _s(r.get("NombreComision")) or committee_name, _s(r.get("NombreReunion")),
             date, hm, _s(r.get("UrlConvocatoria")), _s(r.get("UrlOrdenDia")),
             _s(r.get("UrlListaAsistencia")), _s(r.get("UrlActa")), _s(r.get("UrlVersionEstenografica")),
             today, today))
    return n


def load_state(path=None):
    try:
        with open(path or STATE, encoding="utf-8") as fh:
            got = json.load(fh)
        return got if isinstance(got, dict) else {}
    except (OSError, ValueError):
        return {}


def save_state(state, path=None):
    path = path or STATE
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(state, fh, ensure_ascii=False, indent=1, sort_keys=True)
        fh.write("\n")


# --- the run -------------------------------------------------------------------------

class Run:
    def __init__(self, conn, client, today, budget, log=print, dry_run=False):
        self.conn, self.client, self.today, self.budget = conn, client, today, budget
        self.log, self.dry_run = log, dry_run
        self.gaps, self.queries = [], 0
        self.counts = {"committees": 0, "members": 0, "meetings": 0, "committees_read": 0}

    def gap(self, detail):
        self.gaps.append(detail)
        if self.dry_run:
            self.log("  [gap] {0}: {1}".format(FEED, detail))
        else:
            db.record_gap(self.conn, FEED, detail)

    def query(self, q, slug, what):
        self.queries += 1
        try:
            return ask(self.client, q, slug)
        except (FetchError, GraphQLError, ValueError) as exc:
            self.gap("{0}: {1}".format(what, str(exc)[:200]))
            return None


def collect(run, state):
    if not run.client.allowed(ENDPOINT):
        run.gap("robots.txt refuses (or could not be read for) {0}; nothing asked".format(ENDPOINT))
        return False
    legs = [state["legislature"]] if state.get("legislature") else list(LEGISLATURES)
    committees, leg = [], None
    for cand in legs:
        got = run.query(Q_COMMITTEES % _safe(cand), "committees-" + _safe(cand),
                        "committee list ({0})".format(cand))
        if got:
            committees, leg = got, cand
            break
    if not committees:
        if state.get("legislature"):
            state.pop("legislature", None)            # ask every candidate next run
        run.gap("the committee list came back empty for {0}".format(", ".join(legs)))
        return False
    state["legislature"] = leg
    if not run.dry_run:
        run.counts["committees"] = store_committees(run.conn, committees, leg, run.today)
        run.conn.commit()
    else:
        run.counts["committees"] = len(committees)
    members = _mx_gaceta().members_by_name(run.conn)
    rows = run.conn.execute(
        "SELECT oid, name, members_read, meetings_read FROM mx_committees WHERE legislature = ? "
        "AND last_seen = ? ORDER BY COALESCE(meetings_read, ''), oid", (leg, run.today)).fetchall() \
        if not run.dry_run else [(c.get("Oid"), c.get("Nombre"), None, None) for c in committees]
    due_members = (datetime.date.fromisoformat(run.today) - datetime.timedelta(days=MEMBERS_DAYS)).isoformat()
    for oid, name, mread, _meet in rows:
        if run.budget.exhausted():
            run.log("{0}: time budget spent; {1} committee(s) wait for the next run".format(
                FEED, len(rows) - run.counts["committees_read"]))
            break
        safe = _safe(oid)
        got = run.query(Q_MEETINGS % safe, "meetings-" + safe[:12], "meetings of {0}".format(name))
        if got is None:
            if len(run.gaps) >= 3:
                run.log("{0}: three failures; the step stops for this run".format(FEED))
                break
            continue
        if not run.dry_run:
            run.counts["meetings"] += store_meetings(run.conn, oid, name, got, run.today)
            run.conn.execute("UPDATE mx_committees SET meetings_read = ? WHERE oid = ?", (run.today, oid))
        else:
            run.counts["meetings"] += len(got)
        if (mread or "") <= due_members and not run.budget.exhausted():
            mem = run.query(Q_MEMBERS % safe, "members-" + safe[:12], "members of {0}".format(name))
            if mem is not None and not run.dry_run:
                run.counts["members"] += store_members(run.conn, oid, mem, members, run.today)
                run.conn.execute("UPDATE mx_committees SET members_read = ? WHERE oid = ?", (run.today, oid))
            elif mem is not None:
                run.counts["members"] += len(mem)
        run.counts["committees_read"] += 1
        if not run.dry_run:
            run.conn.commit()
    return True


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--state", help="the legislature remembered (default data/mx-committees-state.json)")
    ap.add_argument("--budget-seconds", type=float, default=BUDGET_S)
    ap.add_argument("--dry-run", action="store_true", help="ask and count; store nothing")
    args = ap.parse_args(argv)
    today = datetime.date.today().isoformat()
    conn = db.init_db(db.connect(args.db))
    mx_store.ensure_schema(conn)
    state = load_state(args.state)
    run = Run(conn, make_client(args.raw_dir), today, drain.Budget(args.budget_seconds),
              dry_run=args.dry_run)
    try:
        collect(run, state)
    except Exception as exc:                        # noqa: BLE001
        run.gap("failed: {0}: {1}".format(type(exc).__name__, str(exc)[:160]))
    if not args.dry_run:
        save_state(state, args.state)
        conn.commit()
    c = run.counts
    print("mx-committees: {0} committee(s) listed ({1}), {2} read: {3} meeting(s), {4} member seat(s); "
          "{5} quer(ies), {6} gap(s){7}.".format(
              c["committees"], state.get("legislature") or "-", c["committees_read"], c["meetings"],
              c["members"], run.queries, len(run.gaps), " (dry run)" if args.dry_run else ""))
    conn.close()
    if run.gaps:
        return 3 if c["committees"] else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
