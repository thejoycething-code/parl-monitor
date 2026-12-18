"""Attendance for the new country editions: who attended the committee and
plenary sittings, from each parliament's own open data, and how often each
member cast a vote in the recorded plenary votes.

    from src import attendance as att
    att.ensure(conn)
    att.collect(conn, client, "fr", today)            # fetch, parse, upsert
    att.summaries(conn, "fr")                         # what the profiles read
    att.participation(conn, "pl", today)              # derived from stored votes

    python3 tools/country_attendance.py br fr cl nl co pt   # the weekly step

The parity layer "attendance" (docs/country-parity-handover.md), generalising
the UK's tools/pull_pbc_attendance.py (who attended each Public Bill
Committee sitting, from the dagger in the Hansard roster) to the countries
built on 9-10 October 2026. The UK table (committee_attendance) is keyed on
Westminster member ids and is left as it is; the new countries share four
tables of their own:

  att_sittings   one row per sitting: its body (a committee, or the
                 plenary), date, the source's kind of roll, and the bills
                 the sitting's own agenda names (where the source links them);
  att_marks      one row per member per sitting, the status VERBATIM;
  att_referrals  which committee handled which bill, from the source's own
                 links (France's meeting agendas, the Tweede Kamer's
                 activities, the Câmara's tramitações);
  att_runs       when each source was last read, and what it gave.

WHAT EACH COUNTRY READS (probed 11 October 2026; every source is the
parliament's own open data, no key, no login, nothing behind a bot check):

  br  Câmara dos Deputados, dadosabertos.camara.leg.br: the year's bulk
      files eventosPresencaDeputados (who registered presence at each event;
      read as gzipped JSON since 21 October 2026, see BR_HOST), eventosOrgaos (which organ held the event) and eventos
      (type and date). Committee meetings, and the plenary's deliberative
      sessions (solemn and non-deliberative sessions left out). The file
      lists only who was PRESENT: a member's sittings are those their
      committee held while they sat on it (src/member_intel.py's br-orgaos
      rows, with their start dates). Referrals: the tramitações of each bill
      on our ground (one request a bill).
  fr  Assemblée nationale, the Agenda open data (Licence Ouverte,
      Agenda.json.zip, 8 MB, the 17th legislature): each committee meeting's
      présences ("présent", "absent", "excusé" per member, as printed at the
      foot of the compte rendu) and the dossiers on its agenda (which give
      the referrals). The plenary (séances) carries no presence list.
  cl  Cámara de Diputados, opendata.camara.cl: the plenary sessions of the
      year and each one's attendance (WSSala retornarSesionAsistencia, one
      request per new session), and every current committee's sessions with
      their attendance (WSComision retornarSesionesXComisionYAnno, one
      request per committee). "Asiste" / "No Asiste" with the justification
      verbatim. No referral link (the sessions name no bill).
  nl  Tweede Kamer, gegevensmagazijn OData v4 (CC0): every committee debate,
      legislative and nota consultation held this term (Activiteit) with its
      participants (ActiviteitActor "Deelnemer") and its zaken (the
      referral). NOT A ROLL CALL: the Kamer lists who took part, and usually
      one spokesperson per party takes part, so the count is "took part in",
      never "attended", and is labelled so.
  pt  Assembleia da República, parlamento.pt "Presenças às Reuniões
      Plenárias" (added 11 October 2026): the XVII legislature's index of
      plenary sittings (reunioesplenarias.aspx, twenty a page, further pages
      by the page's own ASP.NET postback) and each sitting's roll
      (DetalheReuniaoPlenaria.aspx?BID=..., HTML, not the PDF the first
      round expected: the PDF beside each sitting is its agenda). Every
      seated deputy, with their group and "Presença (P)", "Falta", "Falta
      Justificada (FJ)" with its motive verbatim, "Ausência em Missão
      Parlamentar (AMP)", "Presença Noutro Órgão (PNO)", "Falta Injustificada
      (FI)" or "Falta ao Quórum de Votação". Deputies by their Biografia id,
      which is pt_members.cad_id (27,370 marks of 119 sittings, every one
      matched to pt_members and to an Efetivo period and group in the member
      service on the day). At most PT_MAX_SITTINGS rolls a run: the first
      runs backfill the legislature, then the new sittings and those of the
      last three weeks (re-read: a Falta is justified later).
  ca  Senate of Canada, sencanada.ca (added 22 October 2026; robots.txt is
      empty, asked on every run): the Senators' Attendance register, each
      senator's day-by-day month tables ("Present and Attending to Senate
      Business", "Other Public Business", "Absent Due to Illness", "Leave"),
      a roll of every sitting day the senator held their seat, a month or two
      behind; and the minutes of the SOCI, LCJC, RIDR and SECD meetings
      ("Members of the committee present", "Other senators present", by
      surname: a register of who was present, no absence printed, no
      membership dates stored, so only the meetings attended are counted).
      Referrals: the committee's studies titled "Bill X-N". THE HOUSE OF
      COMMONS' COMMITTEES (9 November 2026, once ourcommons.ca answered the
      Mini again): each key committee meeting's Minutes of Proceedings
      ("Members of the Committee present", "Acting Members present, for X",
      "Other Members present"), a register of who was present, MPs resolved
      by a unique name against ca_members; and the joint committees AMAD and
      BILI from www.parl.ca in the same layout, senators by full name against
      ca_senators (10 November 2026). The House's own sittings publish
      no attendance; a Commons division is a vote, never read as attendance.
      Details above fetch_ca and fetch_ca_house.
  co  Colombia: nothing fetched here; the Cámara's plenary attendance is
      already in the store (co_attendance, tools/co_rollcalls.py, datos.gov.co
      48i3-vuny) and is copied across so that every country renders alike.

PLENARY VOTE PARTICIPATION (derived, no fetch): where a country's stored vote
records list the members who did not vote (IT absent / in missione / present,
CH "Nicht teilgenommen" / "Entschuldigt", PL ABSENT / PRESENT, ES "No vota",
AR AUSENTE, PE AUS and the licences, DO AU / SV, HU the four non-voting
codes), `participation` counts per member the votes cast against the votes
recorded for them, over the twelve months to the newest stored vote. Its
basis is stated with every figure: "from the vote records, which list
absences". Countries whose records list only those who voted (FR, BE, HR,
EC, BR's Câmara) get no participation figure: an absence there is not
recorded, and is never inferred.

NOT BUILT, and why (docs/country-parity-handover.md has the table):
  * Canada's House of Commons: the hosts refuse us (403, #354); no other
    official route publishes MPs' attendance. Its divisions (ca_votes) are
    not attendance and give no participation figure here.
  * Poland: the Sejm API's committee sittings carry no attendance (the lists
    are scanned PDFs); plenary participation is derived from the votes.
  * Switzerland, Austria, Italy: committee meetings are closed (CH, AT) or
    publish no presence (the Camera); plenary participation from the votes
    for CH and IT; Austria votes by group only.
  * Portugal: committees publish no attendance; the plenary roll is read
    (above, from 11 October 2026). Its votes are by group.
  * Spain: Cortes dissolved; the Congreso publishes no attendance file.
    Participation from the stored votes ("No vota").
  * Peru, Panama, the Dominican Senate: attendance as PDFs only.
  * Argentina, Ecuador, Mexico, Belgium, Croatia, Slovakia, Hungary: no
    attendance file found; participation from the votes where they list
    absences (AR, HU, DO, PE).

NO VERDICTS. Attendance is a count of what the parliament recorded. A member
can be absent on leave, on mission, or paired; the status is shown verbatim
and excused absences are counted apart. Nothing here posts or DMs.
"""

from __future__ import annotations

import csv
import datetime
import io
import json
import re
import sqlite3
import xml.etree.ElementTree as ET
import zipfile
from urllib.parse import quote

FEED = "attendance"

SCHEMA = (
    """CREATE TABLE IF NOT EXISTS att_sittings (
        cc          TEXT NOT NULL,
        sitting_key TEXT NOT NULL,      -- the source's own id: 'br-83009-2007', 'RUANR5L17S2025IDC453462'
        source      TEXT NOT NULL,      -- 'br-presenca', 'fr-agenda', 'cl-sala', ...
        body_kind   TEXT NOT NULL,      -- committee | plenary
        body_key    TEXT NOT NULL,      -- the source's id of the committee ('2007', 'PO420120', ...)
        body_name   TEXT,               -- verbatim
        date        TEXT,
        kind        TEXT,               -- the source's word for the sitting ('Reunião Deliberativa')
        roll        TEXT NOT NULL,      -- roll | present | participants (what the list is)
        bill_keys   TEXT,               -- JSON: the bills the sitting's own agenda names
        last_seen   TEXT NOT NULL,
        PRIMARY KEY (cc, sitting_key)
    )""",
    "CREATE INDEX IF NOT EXISTS att_sittings_body ON att_sittings (cc, body_key, date)",
    """CREATE TABLE IF NOT EXISTS att_marks (
        cc          TEXT NOT NULL,
        sitting_key TEXT NOT NULL,
        member_key  TEXT,               -- the store's member key, where the source gives its id
        member_ref  TEXT NOT NULL,      -- the source's own person id
        name        TEXT,
        status      TEXT,               -- verbatim: 'présent', 'Asiste', 'EXCUSA', ...
        present     INTEGER,            -- 1 present / took part, 0 absent
        excused     INTEGER,            -- 1 when the record gives a reason or says excused
        substitute  INTEGER,            -- 1 when sitting in for a full member
        PRIMARY KEY (cc, sitting_key, member_ref)
    )""",
    "CREATE INDEX IF NOT EXISTS att_marks_member ON att_marks (cc, member_key)",
    """CREATE TABLE IF NOT EXISTS att_referrals (
        cc          TEXT NOT NULL,
        bill_key    TEXT NOT NULL,      -- the store's own bill key (dossier, zaak, proposição)
        body_key    TEXT NOT NULL,
        body_name   TEXT,
        source      TEXT NOT NULL,
        first_date  TEXT,
        last_date   TEXT,
        sittings    INTEGER,            -- sittings of the body whose agenda named the bill
        PRIMARY KEY (cc, bill_key, body_key, source)
    )""",
    """CREATE TABLE IF NOT EXISTS att_runs (
        cc          TEXT NOT NULL,
        source      TEXT NOT NULL,
        last_seen   TEXT NOT NULL,
        sittings    INTEGER,
        marks       INTEGER,
        note        TEXT,
        PRIMARY KEY (cc, source)
    )""",
)

TABLES = ("att_sittings", "att_marks", "att_referrals", "att_runs")

ROLL_WORDS = {
    "roll": "the parliament's roll for each sitting (present, absent, excused)",
    "present": "the parliament's register of who was present; a sitting counts from the "
               "day the member joined the body",
    "participants": "the parliament's list of who took part; not a roll call (usually one "
                    "member per party takes part in a committee debate)",
}


def ensure(conn):
    for stmt in SCHEMA:
        conn.execute(stmt)
    conn.commit()
    return conn


def has_tables(conn):
    try:
        got = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND "
                           "name='att_sittings'").fetchone()
    except sqlite3.Error:
        return False
    return bool(got)


def clean(text):
    return re.sub(r"\s+", " ", str(text or "")).strip()


def sitting(sitting_key, body_kind, body_key, body_name=None, date=None, kind=None,
            roll="roll", bill_keys=()):
    return {"sitting_key": str(sitting_key), "body_kind": body_kind, "body_key": str(body_key),
            "body_name": clean(body_name) or None, "date": (date or "")[:10] or None,
            "kind": clean(kind) or None, "roll": roll,
            "bill_keys": sorted({str(b) for b in bill_keys if b})}


def mark(sitting_key, member_ref, member_key=None, name=None, status=None, present=1,
         excused=0, substitute=0):
    return {"sitting_key": str(sitting_key), "member_ref": str(member_ref),
            "member_key": None if member_key is None else str(member_key),
            "name": clean(name) or None, "status": clean(status) or None,
            "present": None if present is None else int(bool(present)),
            "excused": int(bool(excused)), "substitute": int(bool(substitute))}


def referral(bill_key, body_key, body_name=None, first_date=None, last_date=None, sittings=None):
    return {"bill_key": str(bill_key), "body_key": str(body_key),
            "body_name": clean(body_name) or None, "first_date": first_date,
            "last_date": last_date, "sittings": sittings}


# --- the store -------------------------------------------------------------------------

def store(conn, cc, source, today, sittings=(), marks=(), referrals=None, note=None):
    """Upsert sittings; each sitting read this run has its marks replaced.
    `referrals`, when given, replaces this source's referral rows (a run that
    did not read them passes None and leaves them standing)."""
    sittings = list(sittings)
    marks = [m for m in marks if m["member_ref"]]
    with conn:
        for s in sittings:
            conn.execute(
                "INSERT INTO att_sittings (cc, sitting_key, source, body_kind, body_key, body_name, "
                "date, kind, roll, bill_keys, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?) "
                "ON CONFLICT (cc, sitting_key) DO UPDATE SET source=excluded.source, "
                "body_kind=excluded.body_kind, body_key=excluded.body_key, "
                "body_name=COALESCE(excluded.body_name, att_sittings.body_name), "
                "date=excluded.date, kind=excluded.kind, roll=excluded.roll, "
                "bill_keys=excluded.bill_keys, last_seen=excluded.last_seen",
                (cc, s["sitting_key"], source, s["body_kind"], s["body_key"], s["body_name"],
                 s["date"], s["kind"], s["roll"], json.dumps(s["bill_keys"]), today))
            conn.execute("DELETE FROM att_marks WHERE cc=? AND sitting_key=?",
                         (cc, s["sitting_key"]))
        conn.executemany(
            "INSERT OR REPLACE INTO att_marks (cc, sitting_key, member_key, member_ref, name, "
            "status, present, excused, substitute) VALUES (?,?,?,?,?,?,?,?,?)",
            [(cc, m["sitting_key"], m["member_key"], m["member_ref"], m["name"], m["status"],
              m["present"], m["excused"], m["substitute"]) for m in marks])
        if referrals is not None:
            conn.execute("DELETE FROM att_referrals WHERE cc=? AND source=?", (cc, source))
            conn.executemany(
                "INSERT OR REPLACE INTO att_referrals (cc, bill_key, body_key, body_name, source, "
                "first_date, last_date, sittings) VALUES (?,?,?,?,?,?,?,?)",
                [(cc, r["bill_key"], r["body_key"], r["body_name"], source, r["first_date"],
                  r["last_date"], r["sittings"]) for r in referrals])
        conn.execute(
            "INSERT OR REPLACE INTO att_runs (cc, source, last_seen, sittings, marks, note) "
            "VALUES (?,?,?,?,?,?)", (cc, source, today, len(sittings), len(marks), note))
    return len(sittings), len(marks)


def referrals_from_sittings(sittings):
    """[referral] from the bills named on sittings' agendas, per (bill, body)."""
    acc = {}
    for s in sittings:
        if s["body_kind"] != "committee":
            continue
        for b in s["bill_keys"]:
            r = acc.setdefault((b, s["body_key"]), referral(b, s["body_key"], s["body_name"],
                                                            s["date"], s["date"], 0))
            r["sittings"] += 1
            if s["date"]:
                r["first_date"] = min(x for x in (r["first_date"], s["date"]) if x)
                r["last_date"] = max(x for x in (r["last_date"], s["date"]) if x)
    return list(acc.values())


def stored_keys(conn, cc, source):
    return {r[0] for r in conn.execute("SELECT sitting_key FROM att_sittings WHERE cc=? AND "
                                       "source=?", (cc, source))}


def member_keys(conn, sql):
    try:
        got = {str(r[0]) for r in conn.execute(sql)}
    except sqlite3.Error:
        return None
    return got or None


def body_names(conn, cc):
    """{group_key: group_name} from member intelligence (committee names the
    attendance sources do not print)."""
    try:
        return {str(k): n for k, n in conn.execute(
            "SELECT group_key, group_name FROM mi_groups WHERE cc=?", (cc,))}
    except sqlite3.Error:
        return {}


# --- the parsers (pure; fixtures in tests/fixtures/attendance/) --------------------------

# Brazil ------------------------------------------------------------------------------------

def parse_br_presence(text):
    """{event id: set(deputy id)} from eventosPresencaDeputados-<year>.csv."""
    out = {}
    rows = csv.DictReader(io.StringIO(text.lstrip("﻿")), delimiter=";")
    for r in rows:
        ev, dep = (r.get("idEvento") or "").strip(), (r.get("idDeputado") or "").strip()
        if ev and dep:
            out.setdefault(ev, set()).add(dep)
    return out


def parse_br_presence_json(reply):
    """{event id: set(deputy id)} from eventosPresencaDeputados-<year>.json, the
    same rows as the CSV (21 October 2026: the JSON is served gzipped, a
    twentieth of the CSV's bytes on the wire; see fetch_br)."""
    out = {}
    for r in (reply or {}).get("dados") or []:
        ev, dep = str(r.get("idEvento") or "").strip(), str(r.get("idDeputado") or "").strip()
        if ev and dep:
            out.setdefault(ev, set()).add(dep)
    return out


def parse_br_organ_names(reply):
    """{organ id: published name} from the bulk file orgaos.json."""
    out = {}
    for d in (reply or {}).get("dados") or []:
        m = re.search(r"/orgaos/(\d+)", d.get("uri") or "")
        if m:
            out[m.group(1)] = clean(d.get("nomePublicacao") or d.get("nome") or d.get("sigla"))
    return out


def parse_br_event_organs(reply):
    out = {}
    for d in (reply or {}).get("dados") or []:
        if d.get("idEvento") and d.get("idOrgao"):
            out.setdefault(str(d["idEvento"]), []).append((str(d["idOrgao"]),
                                                           d.get("siglaOrgao") or ""))
    return out


def parse_br_events(reply):
    return {str(d["id"]): {"date": (d.get("dataHoraInicio") or "")[:10],
                           "kind": clean(d.get("descricaoTipo")), "state": d.get("situacao")}
            for d in (reply or {}).get("dados") or [] if d.get("id")}


def br_plenary_kind(kind):
    """The plenary's deliberative sessions only: a solemn or non-deliberative
    session is not one a member is expected at."""
    k = (kind or "").lower()
    return "deliberativa" in k and "não deliberativa" not in k and "nao deliberativa" not in k


def build_br(presence, organs, events, names=None):
    """(sittings, marks) for the events with presence registered."""
    names = names or {}
    sittings, marks = [], []
    for ev, deps in sorted(presence.items()):
        info = events.get(ev) or {}
        for organ, sigla in organs.get(ev) or []:
            plenary = sigla == "PLEN"
            if plenary and not br_plenary_kind(info.get("kind")):
                continue
            key = "br-{0}-{1}".format(ev, organ)
            sittings.append(sitting(key, "plenary" if plenary else "committee", organ,
                                    "Plenário da Câmara" if plenary else
                                    names.get(organ) or sigla, info.get("date"),
                                    info.get("kind"), roll="present"))
            marks += [mark(key, d, member_key="camara-{0}".format(d), status="presente")
                      for d in sorted(deps)]
    return sittings, marks


BR_SKIP_ORGANS = {"PLEN", "MESA", "CCP", "SGM", "SECAP", "COPER", "GAB", "CORREG"}


def parse_br_tramitacoes(bill_key, reply):
    """[referral] for the organs a bill passed through (the plenary and the
    clerk's desks left out)."""
    acc = {}
    for t in (reply or {}).get("dados") or []:
        m = re.search(r"/orgaos/(\d+)", t.get("uriOrgao") or "")
        sigla = (t.get("siglaOrgao") or "").strip()
        if not m or sigla.upper() in BR_SKIP_ORGANS:
            continue
        date = (t.get("dataHora") or "")[:10] or None
        r = acc.setdefault(m.group(1), referral(bill_key, m.group(1), sigla, date, date, None))
        if date:
            r["first_date"] = min(x for x in (r["first_date"], date) if x)
            r["last_date"] = max(x for x in (r["last_date"], date) if x)
    return list(acc.values())


# France ------------------------------------------------------------------------------------

FR_PRESENT = {"présent": (1, 0), "absent": (0, 0), "excusé": (0, 1)}


def _as_list(x):
    return x if isinstance(x, list) else ([] if x is None else [x])


def parse_fr_agenda(raw, today, names=None):
    """(sittings, marks) from Agenda.json.zip's bytes: the committee meetings
    held by `today` with a presence list."""
    names = names or {}
    z = zipfile.ZipFile(io.BytesIO(raw))
    sittings, marks = [], []
    for n in sorted(z.namelist()):
        if not n.endswith(".json"):
            continue
        r = json.loads(z.read(n)).get("reunion") or {}
        pi = ((r.get("participants") or {}).get("participantsInternes") or {}) \
            if isinstance(r.get("participants"), dict) else {}
        people = _as_list(pi.get("participantInterne"))
        date = (r.get("timeStampDebut") or "")[:10]
        if not people or not r.get("organeReuniRef") or not date or date > today:
            continue
        if ((r.get("cycleDeVie") or {}).get("etat") or "") in ("Annulé", "Supprimé"):
            continue
        dossiers = []
        for p in _as_list(((r.get("ODJ") or {}).get("pointsODJ") or {}).get("pointODJ")):
            refs = (p or {}).get("dossiersLegislatifsRefs") or {}
            dossiers += [x for x in _as_list(refs.get("dossierRef")) if isinstance(x, str)]
        organ = r["organeReuniRef"]
        key = r.get("uid")
        sittings.append(sitting(key, "committee", organ, names.get(organ), date,
                                (r.get("@xsi:type") or "").replace("_type", ""), "roll", dossiers))
        for p in people:
            ref = p.get("acteurRef")
            status = p.get("presence") or ""
            present, excused = FR_PRESENT.get(status, (None, 0))
            if ref:
                marks.append(mark(key, ref, member_key=ref, status=status, present=present,
                                  excused=excused))
    return sittings, marks


# Chile -------------------------------------------------------------------------------------

CL_NS = "{http://opendata.camara.cl/camaradiputados/v1}"


def _t(el, path):
    got = el.find("/".join(CL_NS + p for p in path.split("/")))
    return clean(got.text) if got is not None and got.text else None


def _cl_name(dip):
    return " ".join(x for x in (_t(dip, "Nombre"), _t(dip, "ApellidoPaterno"),
                                _t(dip, "ApellidoMaterno")) if x)


def _cl_marks(key, parent):
    out = []
    for a in parent.iter(CL_NS + "Asistencia"):
        dip = a.find(CL_NS + "Diputado")
        tipo = a.find(CL_NS + "TipoAsistencia")
        if dip is None or tipo is None:
            continue
        ref = _t(dip, "Id")
        just = a.find(CL_NS + "Justificacion")
        why = _t(just, "Nombre") if just is not None else None
        titular = a.find(CL_NS + "TipoTitularAsistencia")
        status = clean(tipo.text) + (" ({0})".format(why) if why else "")
        out.append(mark(key, ref, member_key="D-{0}".format(ref), name=_cl_name(dip),
                        status=status, present=tipo.get("Valor") == "1", excused=bool(why),
                        substitute=titular is not None and titular.get("Valor") not in (None, "1")))
    return out


def parse_cl_sessions(text):
    """[(id, date, held)] from WSSala retornarSesionesXAnno."""
    root = ET.fromstring(text.encode("utf-8"))
    out = []
    for s in root.iter(CL_NS + "Sesion"):
        estado = s.find(CL_NS + "Estado")
        out.append((_t(s, "Id"), (_t(s, "FechaInicio") or "")[:10],
                    estado is not None and estado.get("Valor") == "1"))
    return out


def parse_cl_session(text):
    """(sitting, marks) from WSSala retornarSesionAsistencia."""
    root = ET.fromstring(text.encode("utf-8"))
    sid = _t(root, "Id")
    key = "cl-sala-{0}".format(sid)
    tipo = root.find(CL_NS + "Tipo")
    s = sitting(key, "plenary", "sala", "Sala de la Cámara", _t(root, "FechaInicio"),
                "Sesión {0} {1}".format(_t(root, "Numero") or "", clean(tipo.text) if tipo is not None
                                        else ""), "roll")
    return s, _cl_marks(key, root)


def parse_cl_committees(text):
    """[(id, name)] from WSComision retornarComisionesVigentes."""
    root = ET.fromstring(text.encode("utf-8"))
    return [(_t(c, "Id"), _t(c, "Nombre")) for c in root.iter(CL_NS + "Comision")
            if _t(c, "Id")]


def parse_cl_committee_sessions(text, today):
    """(sittings, marks) from WSComision retornarSesionesXComisionYAnno: the
    sessions held (Estado 'Celebrada') by `today`."""
    root = ET.fromstring(text.encode("utf-8"))
    cid, cname = _t(root, "Id"), _t(root, "Nombre")
    sittings, marks = [], []
    for s in root.iter(CL_NS + "SesionComision"):
        date = (_t(s, "FechaInicio") or "")[:10]
        estado = s.find(CL_NS + "Estado")
        if not date or date > today or (estado is not None and "Celebrada" not in (estado.text or "")):
            continue
        key = "cl-com-{0}".format(_t(s, "Id"))
        tipo = s.find(CL_NS + "Tipo")
        sittings.append(sitting(key, "committee", cid, cname, date,
                                "Sesión {0} {1}".format(_t(s, "Numero") or "",
                                                         clean(tipo.text) if tipo is not None else ""),
                                "roll"))
        holder = s.find(CL_NS + "Asistencia")
        if holder is not None:
            marks += _cl_marks(key, holder)
    return sittings, marks


# Netherlands -------------------------------------------------------------------------------

NL_KINDS = ("Commissiedebat", "Wetgevingsoverleg", "Notaoverleg")


def parse_nl_activities(rows):
    """(sittings, marks) from Activiteit rows with ActiviteitActor and Zaak
    expanded: the lead committee (Voortouwcommissie_Id, Voortouwnaam) is the
    body; the members marked 'Deelnemer' took part ('Afgemeld', withdrawn,
    is not counted)."""
    sittings, marks = [], []
    for a in rows:
        actors = a.get("ActiviteitActor") or []
        if not a.get("Voortouwcommissie_Id"):
            continue
        zaken = []
        for z in a.get("Zaak") or []:
            if z.get("Nummer"):
                zaken.append(z["Nummer"])
            for d in _as_list(z.get("Kamerstukdossier")):
                if d and d.get("Nummer"):
                    zaken.append(str(d["Nummer"]))
        key = a.get("Id")
        sittings.append(sitting(key, "committee", a["Voortouwcommissie_Id"], a.get("Voortouwnaam"),
                                a.get("Datum"), "{0}: {1}".format(a.get("Soort") or "",
                                                                  clean(a.get("Onderwerp"))[:120]),
                                "participants", zaken))
        for x in actors:
            if x.get("Relatie") == "Deelnemer" and x.get("Persoon_Id") and \
                    "bewindspersoon" not in (x.get("Functie") or "").lower():
                marks.append(mark(key, x["Persoon_Id"], member_key=x["Persoon_Id"],
                                  name=x.get("ActorNaam"), status="Deelnemer"))
    return sittings, marks


# Colombia (from the store) -------------------------------------------------------------------

def co_rows(conn):
    """(sittings, marks) from co_attendance (Cámara plenary, datos.gov.co)."""
    try:
        got = conn.execute("SELECT member_key, session, date, joint, status FROM co_attendance "
                           "ORDER BY date, session").fetchall()
    except sqlite3.Error:
        return [], []
    sittings, marks, seen = [], [], set()
    for member, session, date, joint, status in got:
        key = "co-{0}".format(session)
        if key not in seen:
            seen.add(key)
            sittings.append(sitting(key, "plenary", "congreso-pleno" if joint else "camara-plenaria",
                                    "Congreso pleno" if joint else "Plenaria de la Cámara", date,
                                    session, "roll"))
        s = fold_status(status)
        marks.append(mark(key, member, member_key=member, status=status,
                          present=s.startswith("asist"), excused=s.startswith("excus")))
    return sittings, marks


# Portugal -----------------------------------------------------------------------------------
#
# The Assembleia's "Presenças às Reuniões Plenárias" (parlamento.pt, probed 11
# October 2026; no robots.txt on www.parlamento.pt, a 404). The handover said
# a PDF per sitting: the PDF beside each sitting is its AGENDA; the roll itself
# is an HTML page per sitting (DetalheReuniaoPlenaria.aspx?BID=<id>), every
# seated deputy with their group and one of "Presença (P)", "Falta",
# "Falta Justificada (FJ)" (with its "Motivo": "Casamento", "Trabalho
# Político", "Trabalho Parlamentar", "Dificuldades de transportes", ...) or
# "Ausência em Missão Parlamentar (AMP)". Each deputy links to their
# Biografia.aspx?BID=<DepCadId>, the same person id as pt_members.cad_id.
# The index (reunioesplenarias.aspx) lists the XVII legislature's sittings,
# newest first, twenty a page; further pages only by the page's own ASP.NET
# postback (client.post_form, as the Québec sittings index).

def _pt_attrs(tag):
    import html as _html
    return {k.lower(): _html.unescape(v) for k, v in re.findall(r'([\w:$.-]+)="([^"]*)"', tag)}


def _pt_text(fragment):
    import html as _html
    return clean(_html.unescape(re.sub(r"<[^>]+>", " ", fragment or "")))


_PT_ROW = re.compile(r'lvResults_ctrl(\d+)_hplData"[^>]*?href="[^"]*?DetalheReuniaoPlenaria\.aspx\?BID=(\d+)"'
                     r'[^>]*>([^<]*)</a>', re.S)
_PT_PAGER = re.compile(r"__doPostBack\(&#39;([^&]*dpgResults[^&]*)&#39;,&#39;&#39;\)\">(\d+)</a>")
_PT_CELL = re.compile(r'rptDetalhe_(ctl\d+)_(hplDeputado|lblGP|lblPresenca|lblMotivo)"([^>]*)>([^<]*)<')


def parse_pt_index(page):
    """([{bid, date, number, kind, session}], {page number: postback target},
    the listed total) from one page of reunioesplenarias.aspx."""
    rows = []
    marks_ = list(_PT_ROW.finditer(page or ""))
    for i, m in enumerate(marks_):
        block = page[m.end():marks_[i + 1].start() if i + 1 < len(marks_) else len(page)]
        block = block.split('class="pager"')[0]
        num = re.search(r'_hplNumero"[^>]*>([^<]*)</a>', block)
        fich = re.search(r"Fich=([A-Z]+)_(\d+)_(\d+)_", block)
        kind = re.search(r'Tipo</div>\s*<div class="TextoRegular">([^<]*)<', block)
        rows.append({"bid": m.group(2), "date": clean(m.group(3))[:10],
                     "number": clean(num.group(1)) if num else None,
                     "kind": clean(kind.group(1)) if kind else None,
                     "legislature": fich.group(1) if fich else None,
                     "session": fich.group(2) if fich else None})
    pages = {int(n): t for t, n in _PT_PAGER.findall(page or "")}
    total = re.search(r"(\d+)\s+registos", page or "")
    return rows, pages, int(total.group(1)) if total else None


def pt_form(page, target):
    """The index page's own form, as the browser posts it to change page."""
    fields = [("__EVENTTARGET", target), ("__EVENTARGUMENT", "")]
    for tag in re.findall(r"<input\b[^>]*>", page or "", re.I):
        a = _pt_attrs(tag)
        if a.get("name") and a.get("type", "text").lower() == "hidden" and \
                a["name"] not in ("__EVENTTARGET", "__EVENTARGUMENT"):
            fields.append((a["name"], a.get("value", "")))
    return fields


def pt_status(word):
    """(present, excused) for the roll's word: "Presença (P)" present; a
    justified absence (FJ), an absence on parliamentary mission (AMP) and a
    presence at another organ of the Assembleia (PNO, not in the plenary)
    excused; "Falta", "Falta Injustificada (FI)" and "Falta ao Quórum de
    Votação" absent; anything else (None, 0), kept verbatim and never counted
    as present. Measured over the 119 sittings of the XVII to 7 October 2026."""
    f = fold_status(word)
    if f.startswith("presenca noutro orgao"):
        return 0, 1                       # PNO: present at another organ, not the plenary
    if f.startswith("presenc"):
        return 1, 0
    if f.startswith("falta justificada") or f.startswith("ausencia"):
        return 0, 1
    if f.startswith("falta"):
        return 0, 0
    return None, 0


def parse_pt_sitting(text, bid, row=None):
    """(sitting, marks) from one DetalheReuniaoPlenaria page. The status is
    verbatim; a justified absence carries its motive after a colon
    ("Falta Justificada (FJ): Casamento"). `row` is the index's line for the
    sitting (number, kind, session), when read from it."""
    row = row or {}
    head = re.search(r'_lblHeader"[^>]*>([^<]*)<', text or "")
    header = _pt_text(head.group(1)) if head else ""
    d = re.search(r"(\d{4}-\d{2}-\d{2})", header)
    date = row.get("date") or (d.group(1) if d else None)
    k = re.search(r"Plenária (\S+) de", header)
    kind = row.get("kind") or (k.group(1) if k else None)
    bits = ["Reunião Plenária"]
    if row.get("number"):
        bits[0] += " n.º {0}".format(row["number"])
    if kind:
        bits.append(kind)
    if row.get("session"):
        bits.append("{0}.ª sessão legislativa".format(row["session"]))
    key = "pt-rp-{0}".format(bid)
    s = sitting(key, "plenary", "plenario", "Plenário da Assembleia da República", date,
                ", ".join(bits), "roll")
    cells = {}
    for ctl, what, attrs, val in _PT_CELL.findall(text or ""):
        c = cells.setdefault(ctl, {})
        c[what] = _pt_text(val)
        if what == "hplDeputado":
            ref = re.search(r"Biografia\.aspx\?BID=(\d+)", attrs)
            c["ref"] = ref.group(1) if ref else None
    marks = []
    for ctl in sorted(cells, key=lambda k: int(k[3:])):
        c = cells[ctl]
        name, word = c.get("hplDeputado"), c.get("lblPresenca")
        if not name or not word:
            continue
        present, excused = pt_status(word)
        why = c.get("lblMotivo")
        status = word + (": " + why if why else "")
        ref = c.get("ref")
        m = mark(key, ref or "name:" + name, member_key=ref, name=name, status=status,
                 present=present, excused=excused or bool(why))
        m["group"] = c.get("lblGP") or None
        marks.append(m)
    return s, marks


def pt_verify(conn, sittings, marks):
    """How the roll's deputies match the store: {marks, in_roster (the id is a
    pt_members cad_id), name_match (and the printed name is that member's),
    seated (member service: an Efetivo period covers the day), not_seated,
    group_match (member service: the group on the day is the one printed),
    group_differs, no_service}. Read only."""
    out = dict.fromkeys(("marks", "in_roster", "name_match", "seated", "not_seated",
                         "group_match", "group_differs", "no_service"), 0)
    out["examples"] = []
    roster = {}
    if _has(conn, "pt_members"):
        roster = {str(k): n for k, n in conn.execute("SELECT cad_id, name FROM pt_members")}
    periods, groups = {}, {}
    if _has(conn, "ms_periods"):
        for k, start, end in conn.execute("SELECT member_key, start, end FROM ms_periods WHERE "
                                          "cc='pt' AND precision='day'"):
            periods.setdefault(str(k), []).append((start or "", end))
        for k, party, start, end in conn.execute("SELECT member_key, party, start, end FROM "
                                                 "ms_party WHERE cc='pt' AND kind='group'"):
            groups.setdefault(str(k), []).append((start or "", end, party))
    dates = {s["sitting_key"]: s["date"] for s in sittings}
    for m in marks:
        out["marks"] += 1
        k, d = m["member_key"], dates.get(m["sitting_key"]) or ""
        if k and k in roster:
            out["in_roster"] += 1
            if fold_status(roster[k]) == fold_status(m["name"]):
                out["name_match"] += 1
        if not k or k not in periods:
            out["no_service"] += 1
            continue
        if any(a <= d and (not b or d <= b) for a, b in periods[k]):
            out["seated"] += 1
        else:
            out["not_seated"] += 1
            if len(out["examples"]) < 5:
                out["examples"].append("{0} not seated on {1}".format(m["name"], d))
        on = sorted((a, p) for a, b, p in groups.get(k, []) if a <= d and (not b or d <= b))
        if on and m.get("group"):
            if fold_status(on[-1][1]) == fold_status(m["group"]):
                out["group_match"] += 1
            else:
                out["group_differs"] += 1
                if len(out["examples"]) < 5:
                    out["examples"].append("{0} printed {1}, member service {2} on {3}".format(
                        m["name"], m["group"], on[-1][1], d))
    return out


# Canada (22 October 2026) ------------------------------------------------------------------
#
# THE SENATE, AND (since 9 November 2026) THE HOUSE'S COMMITTEES. The House of
# Commons' hosts refused us with a 403 from 21 October 2026 (#354), never
# worked around; ourcommons.ca answers again, so its committee minutes are
# read (fetch_ca_house, below). The House's sittings publish no roll (its
# Journals record none). A Commons division is a vote, not attendance, and
# is never read as one.
#
# The Senate (sencanada.ca, robots.txt empty on 22 October 2026, asked on
# every run through src/robots_guard) publishes two attendance records:
#
#   * the Senators' Attendance register (/en/attendance/<session>), kept
#     under the Senators Attendance Policy: one row per senator with their
#     sitting days to the month named "Information as of <Month YYYY>", and
#     per senator per month a day-by-day table
#     (/en/attendance/month/<id>/<y>/<m>/<session>) marking each sitting day
#     "Present and Attending to Senate Business", "Other Public Business",
#     "Absent Due to Illness" or "Leave". A ROLL: every sitting day the
#     senator held their seat carries exactly one of the four (the session
#     row's four totals add up to its sitting days). It runs a month or two
#     behind (June's tables were last updated 27 July). Senators by their
#     sencanada id, which is ca_senators.person_id 'senator-<id>';
#   * each committee meeting's minutes (/en/content/sen/committee/<PS>/<acr>/
#     <NN>mn-<id>-e, linked from the committee's Studies table): "Members of
#     the committee present: The Honourable Senators A, B and C (12)." and
#     "Other senators present: ...". A REGISTER OF WHO WAS PRESENT, by
#     surname: no absence is printed, and the store holds no Senate committee
#     membership over time, so a senator's committee line is the meetings
#     they attended, never a share of the committee's meetings.

CA_PROVINCES = ("Alberta", "British Columbia", "Manitoba", "New Brunswick",
                "Newfoundland and Labrador", "Nova Scotia", "Ontario", "Prince Edward Island",
                "Quebec", "Saskatchewan", "Northwest Territories", "Nunavut", "Yukon")

_CA_AS_OF = re.compile(r"Information as of\s+([A-Z][a-z]+)\s+(\d{4})")
_CA_SENATOR_ROW = re.compile(
    r'<tr class="sc-attendance-table-row-senator">\s*<td class="attendance-senator">\s*'
    r'<a href="/en/attendance/senator/(\d+)/([\d-]+)">([^<]*)</a>\s*</td>(.*?)</tr>', re.S)
_CA_CELL = re.compile(r'<td class="attendance-([a-z-]+)">([^<]*)</td>')
_CA_MONTH_LINK = re.compile(r'href="/en/attendance/month/(\d+)/(\d{4})/(\d{1,2})/([\d-]+)"')
_CA_DAY_ROW = re.compile(r'<tr class="sc-attendance-table-row-month sc-attendance-table-row-month-default">'
                         r'(.*?)</tr>', re.S)
_CA_TD = re.compile(r"<td([^>]*)>(.*?)</td>", re.S)
# The register's four marks on a sitting day, in the table's column order:
# (status as printed in the column heading, present, excused).
CA_REGISTER_COLUMNS = (("Present and Attending to Senate Business", 1, 0),
                       ("Other Public Business", 0, 1),
                       ("Absent Due to Illness", 0, 1),
                       ("Leave", 0, 0))
CA_MONTHS = {m: i for i, m in enumerate(("january", "february", "march", "april", "may", "june",
                                         "july", "august", "september", "october", "november",
                                         "december"), 1)}


def parse_ca_register(text):
    """(as_of 'YYYY-MM' or None, [senator]) from the session's register page:
    {ref, name, affiliation, sitting_days, present, public, illness, leave}."""
    import html as _html
    hit = _CA_AS_OF.search(text or "")
    as_of = None
    if hit and hit.group(1).lower() in CA_MONTHS:
        as_of = "{0}-{1:02d}".format(hit.group(2), CA_MONTHS[hit.group(1).lower()])
    out = []
    for ref, _sess, name, cells in _CA_SENATOR_ROW.findall(text or ""):
        got = {k: clean(_html.unescape(v)) for k, v in _CA_CELL.findall(cells)}

        def num(k):
            v = got.get(k) or ""
            return int(v) if v.isdigit() else None
        out.append({"ref": ref, "name": clean(_html.unescape(name)),
                    "affiliation": got.get("affiliation") or None,
                    "sitting_days": num("sitting-days"), "present": num("present"),
                    "public": num("public"), "illness": num("absent"), "leave": num("leave")})
    return as_of, out


def parse_ca_senator_months(text, ref):
    """[(year, month)] the senator's register page lists for them, oldest first."""
    return sorted({(int(y), int(m)) for r, y, m, _s in _CA_MONTH_LINK.findall(text or "")
                   if r == str(ref)})


def ca_plenary_key(date):
    return "ca-senate-" + date


def parse_ca_month(text, ref, year, month, name=None):
    """(sittings, marks) from one senator's month of the register: a sitting
    for every day marked a sitting day, the senator's mark with the column's
    heading as the status. A sitting day with no mark at all (never seen: the
    totals add up) is stored with present unknown, never as an absence."""
    sittings, marks = [], []
    for row in _CA_DAY_ROW.findall(text or ""):
        tds = _CA_TD.findall(row)
        if len(tds) < 2 or not clean(re.sub(r"<[^>]+>", "", tds[0][1])).isdigit():
            continue
        day = int(clean(re.sub(r"<[^>]+>", "", tds[0][1])))
        ticked = ["attendance-true" in attrs for attrs, _v in tds[1:]]
        if not ticked or not ticked[0]:
            continue                       # not a sitting day
        try:
            date = datetime.date(int(year), int(month), day).isoformat()
        except ValueError:
            continue
        key = ca_plenary_key(date)
        sittings.append(sitting(key, "plenary", "senate", "Senate of Canada", date,
                                "Sitting day", roll="roll"))
        status, present, excused = "Sitting day, no attendance mark", None, 0
        for (word, p, e), on in zip(CA_REGISTER_COLUMNS, ticked[1:]):
            if on:
                status, present, excused = word, p, e
                break
        marks.append(mark(key, ref, "senator-{0}".format(ref), name, status, present, excused))
    return sittings, marks


# Committees: the Studies table (one HTML partial per committee and session)
# and each meeting's minutes.
_CA_STUDY_ITEM = re.compile(r'<div class="cmt-site_v2-studybills-table-study-item[\s"]')
_CA_STUDY_NAME = re.compile(r'study-item-name[^>]*>(.*?)</h3>', re.S)
_CA_ROW = re.compile(r"<tr>(.*?)</tr>", re.S)
_CA_NOTICE = re.compile(r'href="/en/committees/[A-Za-z]{4}/noticeofmeeting/(\d+)/[^"]*">\s*'
                        r'([A-Z][a-z]{2,4})\.?\s+(\d{1,2}),\s+(\d{4})', re.S)
_CA_MINUTES = re.compile(r'href="(/en/content/sen/committee/(\d{2,3})/([a-z]{4})/(\d+)mn-(\d+)-e)"',
                         re.I)
_CA_BILL = re.compile(r"^Bill ([CS]-\d+[A-Z]?)\b")
_CA_PRESENT = re.compile(r"<p>\s*<em>\s*([^<]*?present)\s*:?\s*</em>\s*:?\s*(.*?)</p>", re.S | re.I)
_CA_MET = re.compile(r"<p>\s*(The [^<]*?)\s+met this day", re.S)


def ca_meeting_key(session, acr, number):
    """'45-1-SOCI-3': ca_committee_meetings.meeting_key, so the two join."""
    return "{0}-{1}-{2}".format(session, acr.upper(), int(number))


def _ca_date(mon, day, year):
    m = next((i for k, i in CA_MONTHS.items() if k.startswith(mon[:3].lower())), None)
    try:
        return datetime.date(int(year), m, int(day)).isoformat() if m else None
    except ValueError:
        return None


def parse_ca_studies(text, acr, session):
    """{number: {date, studies, bills, minutes}} from one page of a Senate
    committee's Studies table, plus the number of study items on the page
    (0 = past the last page). A meeting held for two studies is listed under
    both and merged. `bills` are store keys ('45-1/S-201') of studies titled
    'Bill X-N, ...' (an order of reference on the bill itself; a study of a
    bill's subject matter is not a referral of the bill)."""
    import html as _html
    ps = session.replace("-", "")
    out = {}
    starts = [m.start() for m in _CA_STUDY_ITEM.finditer(text or "")]
    for i, s in enumerate(starts):
        chunk = text[s: starts[i + 1] if i + 1 < len(starts) else len(text)]
        nm = _CA_STUDY_NAME.search(chunk)
        study = clean(_html.unescape(re.sub(r"<[^>]+>", " ", nm.group(1)))) if nm else None
        study = re.sub(r"\s+,", ",", study) if study else None
        bill = _CA_BILL.match(study or "")
        for row in _CA_ROW.findall(chunk):
            notice = _CA_NOTICE.search(row)
            if not notice:
                continue
            mins = [(path, int(nn)) for path, p, a, nn, _id in _CA_MINUTES.findall(row)
                    if p == ps and a.lower() == acr.lower()]
            if not mins:
                continue                   # no minutes linked yet: read on a later run
            path, number = mins[0]
            m = out.setdefault(number, {"date": _ca_date(*notice.group(2, 3, 4)), "studies": [],
                                        "bills": [], "minutes": path})
            if study and study not in m["studies"]:
                m["studies"].append(study)
            if bill:
                key = "{0}/{1}".format(session, bill.group(1))
                if key not in m["bills"]:
                    m["bills"].append(key)
    return out, len(starts)


def _ca_names(listing):
    """['Arnold', 'Deacon (Nova Scotia)', ...] from 'The Honourable Senators
    Arnold, Bernard and Surette (3).' The printed count is returned too."""
    import html as _html
    t = clean(_html.unescape(re.sub(r"<[^>]+>", " ", listing or "")))
    count = None
    hit = re.search(r"\((\d+)\)\s*\.?\s*$", t)
    if hit:
        count = int(hit.group(1))
        t = t[:hit.start()]
    t = re.sub(r"^\s*The Honourable Senators?\s+", "", t).strip(" .")
    t = t.replace("\u2011", "-").replace("\u2010", "-")
    # Brackets hold a province ('Wells (Newfoundland and Labrador)'): never
    # split inside them; ', P.C.' is an honorific, not a senator.
    held = []

    def hold(m):
        held.append("(" + clean(m.group(1)) + ")")
        return "\x00{0}\x00".format(len(held) - 1)
    t = re.sub(r"\s*\(([^)]*)\)", lambda m: " " + hold(m), t)
    t = re.sub(r",\s*P\.\s*C\.(?=,|\s|$)", "", t)
    parts = re.split(r",\s*|\s+and\s+", t)
    out = []
    for p in parts:
        p = re.sub(r"\x00(\d+)\x00", lambda m: held[int(m.group(1))], p).strip()
        if p:
            out.append(p)
    return out, count


def parse_ca_minutes(text):
    """(committee name as printed, [(label, [name], printed count)]) from a
    meeting's minutes: every '<em>... present:</em>' paragraph."""
    import html as _html
    met = _CA_MET.search(text or "")
    body = clean(_html.unescape(met.group(1))) if met else None
    lists = []
    for label, listing in _CA_PRESENT.findall(text or ""):
        names, count = _ca_names(listing)
        lists.append((clean(_html.unescape(label)), names, count))
    return body, lists


CA_MEMBER_LABELS = ("members of the committee present", "ex officio members present",
                    "members of the committee present representing the senate",
                    "members of the committee present representing the house of commons")


class CaSenators:
    """ca_senators by folded surname. Minutes print the surname, with the
    province in brackets ('Deacon (Nova Scotia)') or an initial ('M. Deacon')
    where two senators share it: only a UNIQUE match resolves; anything else
    stays a printed name, never guessed."""

    def __init__(self, conn):
        self.by = {}
        try:
            rows = conn.execute("SELECT person_id, name, province FROM ca_senators").fetchall()
        except sqlite3.Error:
            rows = []
        for pid, name, prov in rows:
            last, _, first = (name or "").partition(",")
            if last.strip():
                self.by.setdefault(fold_status(last), []).append(
                    (fold_status(first), pid, fold_status(prov)))

    def resolve_full(self, printed):
        """A senator printed by full name ('Hon. Pierre J. Dalphond'), as a
        joint committee's minutes give them: the surname must be unique, or
        the given names must settle it."""
        t = _hoc_fold_name(printed)
        if not t:
            return None
        words = t.split()
        for cut in range(1, len(words)):
            last, first = " ".join(words[cut:]), words[:cut]
            cands = self.by.get(last, [])
            if len(cands) > 1:
                cands = [c for c in cands if c[0].split()[:1] == first[:1]]
            if len(cands) == 1:
                return cands[0][1]
        return None

    def resolve(self, printed):
        t = clean(printed)
        prov = None
        hit = re.match(r"^(.*?)\s*\(([^)]+)\)$", t)
        if hit:
            t, prov = hit.group(1), fold_status(hit.group(2))
        initial = None
        hit = re.match(r"^([A-Z])\.\s+(.*)$", t)
        if hit:
            initial, t = hit.group(1).lower(), hit.group(2)
        cands = self.by.get(fold_status(t), [])
        if prov:
            cands = [c for c in cands if c[2] == prov]
        if initial:
            cands = [c for c in cands if c[0].startswith(initial)]
        return cands[0][1] if len(cands) == 1 else None


def build_ca_meeting(key, acr, meeting, body, lists, senators):
    """(sitting, [mark]) for one committee meeting's minutes."""
    s = sitting(key, "committee", acr.upper(), body or acr.upper(), meeting.get("date"),
                "Committee meeting", roll="present",
                bill_keys=meeting.get("bills") or ())
    marks, seen = [], set()
    for label, names, _count in lists:
        for printed in names:
            pid = senators.resolve(printed) if senators else None
            ref = pid or "name:" + printed
            if ref in seen:
                continue
            seen.add(ref)
            marks.append(mark(key, ref, pid, printed, label, 1, 0))
    return s, marks


# The House of Commons' committees (9 November 2026). www.ourcommons.ca
# answers the Mac Mini again (the 403 of 21 October, #354, lifted by 8
# November), so each key committee meeting's Minutes of Proceedings
# (/DocumentViewer/en/<P-S>/<ACR>/meeting-<N>/minutes) is read for who was
# there. The minutes print, in accordion sections:
#   * "Members of the Committee present": by party, each MP linked by the
#     House's affiliationId (a seat on a committee, NOT the PersonId);
#   * "Acting Members present": "A for B (Party)", A sitting in B's seat;
#   * "Other Members present" / "Associate Members present": MPs who came;
#   * "In attendance": staff, never members; "Witnesses": never members.
# A REGISTER OF WHO WAS PRESENT, as the Senate's minutes: no absence is
# printed. An MP resolves against ca_members by a UNIQUE full name (honorific
# dropped; sitting MPs first), never guessed: an unresolved MP keeps the
# printed name under 'aff:<affiliationId>'. Which meetings: the key
# committees' rows in ca_committee_meetings (tools/ca_committees.py reads the
# meeting lists, in-camera meetings included: their minutes still list who
# was there). Joint committees AMAD and BILI are read from www.parl.ca in the
# same layout (CA_JOINT_COMMITTEES, above); REGS's prose minutes are not.
# A minutes page with no attendance section (not published yet) is read
# again next run.

CA_HOUSE = "https://www.ourcommons.ca"
CA_HOUSE_MINUTES = CA_HOUSE + "/DocumentViewer/en/{0}/{1}/meeting-{2}/minutes"
CA_HOUSE_COMMITTEES = ("JUST", "HESA", "FEWO", "ETHI", "SECU", "HUMA", "CHPC", "SDIR")
CA_HOUSE_MAX_PAGES = 150   # minutes pages a run; the first runs backfill the session
CA_HOUSE_THROTTLE = 1.0    # seconds between requests, as tools/ca_committees.py keeps
CA_HOUSE_MEMBER_LABELS = ("members of the committee present",)
# Joint committees (10 November 2026): www.parl.ca serves their minutes in the
# House's layout, with a section per House ("Members of the Committee present
# representing the Senate", "... representing the House of Commons", "Acting
# Members from the House of Commons present"). AMAD (medical assistance in
# dying) is on our ground; BILI is read when ca_committee_meetings lists it.
# REGS prints its minutes as prose ("Representing the House of Commons: Sima
# Acan, Fares Al Soud, the Honourable Kody Blois, ... (8)"): read by
# parse_regs_minutes (10 November 2026), the House's members only. Its Senate
# lines name senators by surname alone ("The Honourable Senators Ross and
# Woo"), which never resolve by full name, so they are left out.
CA_JOINT = "https://www.parl.ca"
CA_JOINT_MINUTES = CA_JOINT + "/DocumentViewer/en/{0}/{1}/meeting-{2}/minutes"
CA_JOINT_COMMITTEES = ("AMAD", "BILI", "REGS")

_HOC_HEADING = re.compile(r'<div class="accordion-bar[^"]*"[^>]*>\s*([^<]+?)\s*</div>')
_HOC_MP = re.compile(r'profileredirect\?affiliationId=(\d+)"[^>]*>([^<]*)</a>')
_HOC_ITEM = re.compile(r'<li>(.*?)</li>|<div class="WitnessListItem">(.*?)</div>', re.S)
_HOC_PARTY = re.compile(r'<h4[^>]*>([^<]*)</h4>')
_HOC_TAIL_PARTY = re.compile(r"\(([^()<]+)\)\s*</span>\s*$")
_HOC_COMMITTEE = re.compile(r'<div class="CommitteeName">(?:<a[^>]*>)?([^<]*)<')
_HOC_DATE = re.compile(r'class="MeetingNumber">.*?Meeting\s+(\d+).*?'
                       r'(?:Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day,\s+([A-Z][a-z]+)\s+(\d{1,2}),\s+'
                       r'(\d{4})', re.S)


def parse_hoc_minutes(text):
    """{committee, number, date, lists: [(label, [{aff, name, party, for_aff,
    for_name}])]} from a House committee meeting's Minutes of Proceedings.
    Only the sections that list MPs (a profile link) are kept: staff and
    witnesses are never members."""
    import html as _html
    t = text or ""
    out = {"committee": None, "number": None, "date": None, "lists": []}
    hit = _HOC_COMMITTEE.search(t)
    if hit:
        out["committee"] = clean(_html.unescape(hit.group(1)))
    hit = _HOC_DATE.search(t)
    if hit:
        out["number"] = int(hit.group(1))
        out["date"] = _ca_date(hit.group(2), hit.group(3), hit.group(4))
    heads = list(_HOC_HEADING.finditer(t))
    for i, h in enumerate(heads):
        chunk = t[h.end(): heads[i + 1].start() if i + 1 < len(heads) else len(t)]
        label = clean(_html.unescape(h.group(1)))
        people = []
        # The party heading (h4) holds for the <li> items under it.
        marks = sorted([(m.start(), "party", m) for m in _HOC_PARTY.finditer(chunk)] +
                       [(m.start(), "item", m) for m in _HOC_ITEM.finditer(chunk)],
                       key=lambda x: x[0])
        party = None
        for _pos, kind, m in marks:
            if kind == "party":
                party = clean(_html.unescape(m.group(1))) or None
                continue
            body = m.group(1) or m.group(2) or ""
            mps = _HOC_MP.findall(body)
            if not mps:
                continue
            tail = _HOC_TAIL_PARTY.search(body)
            p = clean(_html.unescape(tail.group(1))) if tail else party
            who = {"aff": mps[0][0], "name": clean(_html.unescape(mps[0][1])), "party": p,
                   "for_aff": None, "for_name": None}
            if len(mps) > 1 and re.search(r"</a>\s*for\s*<a", body):
                who["for_aff"], who["for_name"] = mps[1][0], clean(_html.unescape(mps[1][1]))
            people.append(who)
        if people:
            out["lists"].append((label, people))
    return out


_REGS_DATE = re.compile(r"OTTAWA,\s+(?:Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day,\s+([A-Z][a-z]+)\s+(\d{1,2}),\s+"
                        r"(\d{4})\s*\((\d+)\)")
_REGS_HOUSE = re.compile(r"(Representing the House of Commons(?: by videoconference)?|"
                         r"Acting Members? (?:representing|from) the House of Commons(?: present)?"
                         r"(?: by videoconference)?)\s*:\s*(.+?)\s*\(\d+\)\.")


def parse_regs_minutes(text):
    """parse_hoc_minutes' shape from the Standing Joint Committee for the
    Scrutiny of Regulations' prose minutes: "OTTAWA, Monday, May 25, 2026
    (6)", then "Representing the House of Commons: Sima Acan, Fares Al Soud,
    the Honourable Kody Blois, ... and Giovanna Mingarelli (8)." (and "... by
    videoconference"). A name has no profile link: `aff` is the printed name
    ('name:Sima Acan'), kept as the reference when it does not resolve."""
    import html as _html
    t = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", text or "")
    t = clean(_html.unescape(re.sub(r"<[^>]+>", " ", t)))
    out = {"committee": "Standing Joint Committee for the Scrutiny of Regulations", "number": None,
           "date": None, "lists": []}
    hit = _REGS_DATE.search(t)
    if hit:
        out["date"] = _ca_date(hit.group(1), hit.group(2), hit.group(3))
        out["number"] = int(hit.group(4))
    for m in _REGS_HOUSE.finditer(t):
        names = [n.strip() for part in re.split(r",\s*", m.group(2))
                 for n in re.split(r"\s+and\s+", part) if n.strip()]
        names = [re.sub(r"^(?:the\s+)?(?:Right\s+)?Honourable\s+", "", n, flags=re.I) for n in names]
        people = [{"aff": "name:" + n, "name": n, "party": None, "for_aff": None, "for_name": None}
                  for n in names]
        if people:
            out["lists"].append((m.group(1), people))
    return out


def _hoc_fold_name(name):
    t = re.sub(r"^(?:The\s+)?(?:Right\s+)?(?:Hon\.|Honourable)\s+", "", clean(name or ""), flags=re.I)
    return re.sub(r"[\s\-\u2011\u2010]+", " ", fold_status(t)).strip()


class CaMPs:
    """ca_members by folded full name. Sitting MPs (seen this session) first;
    only a UNIQUE match resolves (a shared name is settled by party, if that
    leaves one), else None: never guessed."""

    def __init__(self, conn, since=None):
        self.now, self.ever = {}, {}
        try:
            rows = conn.execute("SELECT person_id, name, party, last_seen FROM ca_members").fetchall()
        except sqlite3.Error:
            rows = []
        for pid, name, party, last in rows:
            k = _hoc_fold_name(name)
            if not k:
                continue
            self.ever.setdefault(k, []).append((str(pid), fold_status(party)))
            if since and (last or "") >= since:
                self.now.setdefault(k, []).append((str(pid), fold_status(party)))

    def resolve(self, name, party=None):
        k = _hoc_fold_name(name)
        for pool in (self.now, self.ever):
            cands = pool.get(k, [])
            if len(cands) > 1 and party:
                cands = [c for c in cands if c[1] == fold_status(party)] or cands
            if len(cands) == 1:
                return cands[0][0]
            if cands:
                return None
        return None


def build_hoc_meeting(key, acr, parsed, mps, bills=(), senators=None):
    """(sitting, [mark]) for one House (or joint) committee meeting's minutes.
    An acting member's status names whose seat they took ('Acting Members
    present, for Anju Dhillon'). A joint committee's Senate section resolves
    against ca_senators by full name (`senators`), never against the MPs."""
    s = sitting(key, "committee", acr.upper(), parsed.get("committee") or acr.upper(),
                parsed.get("date"), "Committee meeting", roll="present", bill_keys=bills)
    marks, seen = [], set()
    for label, people in parsed.get("lists") or ():
        for p in people:
            if "senate" in fold_status(label):
                pid = senators.resolve_full(p["name"]) if senators else None
            else:
                pid = mps.resolve(p["name"], p["party"]) if mps else None
            ref = pid or "aff:" + p["aff"]
            if ref in seen:
                continue
            seen.add(ref)
            status = label + (", for " + p["for_name"] if p.get("for_name") else "")
            marks.append(mark(key, ref, pid, p["name"], status, 1, 0))
    return s, marks


def _hoc_meetings(conn, session, today, committees=CA_HOUSE_COMMITTEES):
    """[(acr, number, date)] of the key committees' meetings listed in
    ca_committee_meetings for `session` ('45-1'), newest first."""
    parl, sess = (int(x) for x in session.split("-"))
    try:
        rows = conn.execute(
            "SELECT committee, number, date FROM ca_committee_meetings WHERE parliament=? AND "
            "session=? AND committee IN ({0}) ORDER BY date DESC, number DESC".format(
                ",".join("?" * len(committees))),
            (parl, sess) + tuple(committees)).fetchall()
    except sqlite3.Error:
        return []
    return [(a, int(n), d) for a, n, d in rows if n is not None and (not d or d <= today)]


def fold_status(text):
    import unicodedata
    t = unicodedata.normalize("NFD", text or "")
    return "".join(c for c in t if not unicodedata.combining(c)).lower().strip()


# --- the fetchers ---------------------------------------------------------------------------

BR_FILES = "https://dadosabertos.camara.leg.br/arquivos/{0}/{1}/{0}-{2}.{1}"
BR_API = "https://dadosabertos.camara.leg.br/api/v2"
BR_ORGANS = "https://dadosabertos.camara.leg.br/arquivos/orgaos/json/orgaos.json"
FR_AGENDA = ("https://data.assemblee-nationale.fr/static/openData/repository/{0}/vp/reunions/"
             "Agenda.json.zip")
FR_LEGISLATURE = 17
FR_AMO30 = ("https://data.assemblee-nationale.fr/static/openData/repository/{0}/amo/"
            "tous_acteurs_mandats_organes_xi_legislature/"
            "AMO30_tous_acteurs_tous_mandats_tous_organes_historique.json.zip")
CL_WS = "https://opendata.camara.cl/camaradiputados/WServices/"
NL_API = "https://gegevensmagazijn.tweedekamer.nl/OData/v4/2.0/"
NL_TERM_START = "2025-11-12"      # the Tweede Kamer elected 29 October 2025 was sworn in
MAX_REFERRAL_FETCHES = 60         # BR bills on our ground read per run (one request each)


# THE BULK FILES ARE ASKED GZIPPED (21 October 2026, UK-parity package 7).
# Brazil's attendance never reached the store from the Mac Mini: on 17
# October the presence CSV (9.5 MB) and member_intel's organs file (7.8 MB)
# both broke off mid-download four times (IncompleteRead after about 7 MB),
# so neither att_runs nor mi_runs had a row for br. The Câmara's file server
# compresses JSON when asked (Accept-Encoding: gzip; measured: the organs
# file 7.8 MB -> 305 KB, the year's presence JSON 16.5 MB -> 432 KB) but not
# CSV, so presence is read from the JSON form of the same file, with the CSV
# as the fallback.
BR_HOST = "dadosabertos.camara.leg.br"


def gzip_br(client):
    if hasattr(client, "enable_gzip"):
        client.enable_gzip(BR_HOST)


def br_presence(client, year):
    """{event id: set(deputy id)} for one year: the JSON (gzipped), else the CSV."""
    from src.http import FetchError
    try:
        return parse_br_presence_json(client.get_json(
            BR_FILES.format("eventosPresencaDeputados", "json", year), FEED,
            "br-presenca-json-{0}".format(year), archive=False))
    except (FetchError, ValueError) as exc:
        print("  br: the presence JSON for {0} failed ({1}); reading the CSV".format(
            year, str(exc)[:120]))
    return parse_br_presence(client.get_bytes(
        BR_FILES.format("eventosPresencaDeputados", "csv", year), FEED,
        "br-presenca-{0}".format(year), archive=False).decode("utf-8-sig"))


def fetch_br(conn, client, today, log=print, years=None, **_):
    years = years or [today[:4]]
    gzip_br(client)
    names = body_names(conn, "br")
    names.update(parse_br_organ_names(client.get_json(BR_ORGANS, FEED, "br-orgaos")))
    sittings, marks = [], []
    for y in years:
        # The presence file is re-published whole each night: not archived
        # (its URL, by year, is the provenance, as for Holyrood's dumps).
        presence = br_presence(client, y)
        organs = parse_br_event_organs(client.get_json(
            BR_FILES.format("eventosOrgaos", "json", y), FEED, "br-eventos-orgaos-{0}".format(y)))
        events = parse_br_events(client.get_json(
            BR_FILES.format("eventos", "json", y), FEED, "br-eventos-{0}".format(y)))
        s, m = build_br(presence, organs, events, names)
        sittings += s
        marks += m
    log("  br: {0} sitting(s) with presence registered ({1} plenary), {2} mark(s)".format(
        len(sittings), sum(1 for s in sittings if s["body_kind"] == "plenary"), len(marks)))
    # Referrals: the tramitações of the bills on our ground.
    bills = conn.execute(
        "SELECT bill_key, camara_id FROM br_bills WHERE camara_id IS NOT NULL AND "
        "(tier IS NOT NULL OR (areas IS NOT NULL AND areas NOT IN ('', '[]'))) "
        "ORDER BY bill_key").fetchall() if _has(conn, "br_bills") else []
    refs = []
    for bill_key, cid in bills[:MAX_REFERRAL_FETCHES]:
        refs += parse_br_tramitacoes(bill_key, client.get_json(
            "{0}/proposicoes/{1}/tramitacoes".format(BR_API, cid), FEED,
            "br-tramitacoes-{0}".format(cid)))
    log("  br: {0} referral(s) from {1} bill(s) on our ground".format(
        len(refs), min(len(bills), MAX_REFERRAL_FETCHES)))
    return {"br-presenca": (sittings, marks, refs, "years {0}".format(", ".join(years)))}


def _has(conn, table):
    return bool(conn.execute("SELECT 1 FROM sqlite_master WHERE type IN ('table', 'view') AND name=?",
                             (table,)).fetchone())


def parse_fr_organ_names(raw):
    """({organe uid: libelle}, {organe uid: codeType}) from an AMO zip's
    organe files."""
    z = zipfile.ZipFile(io.BytesIO(raw))
    names, types = {}, {}
    for n in z.namelist():
        if "/organe/" in n and n.endswith(".json"):
            o = json.loads(z.read(n)).get("organe") or {}
            uid = o.get("uid")
            uid = uid.get("#text") if isinstance(uid, dict) else uid
            if uid and o.get("libelle"):
                names[uid] = clean(o["libelle"])
            if uid and o.get("codeType"):
                types[uid] = o["codeType"]
    return names, types


# Sittings stored but never counted: France's friendship groups (GA), whose
# meetings carry a presence list like any committee's but are not committee
# work (member intelligence leaves them out too).
UNCOUNTED_KINDS = ("GA",)


def stored_names(conn, cc):
    return {k: n for k, n in conn.execute("SELECT DISTINCT body_key, body_name FROM att_sittings "
                                          "WHERE cc=? AND body_name IS NOT NULL", (cc,))}


def fetch_fr(conn, client, today, log=print, **_):
    raw = client.get_bytes(FR_AGENDA.format(FR_LEGISLATURE), FEED, "fr-agenda")
    names = stored_names(conn, "fr")
    names.update(body_names(conn, "fr"))
    known = {r[0]: r[1] for r in conn.execute("SELECT body_key, MAX(kind) FROM att_sittings "
                                              "WHERE cc='fr' GROUP BY body_key")}
    types = {k: "GA" for k, kind in known.items() if kind in UNCOUNTED_KINDS}
    sittings, marks = parse_fr_agenda(raw, today, names)
    unnamed = {s["body_key"] for s in sittings if not s["body_name"]} - set(known)
    if unnamed:
        # Organs no sitting deputy belongs to any more (special committees,
        # missions that have ended, friendship groups) are named only in the
        # historical AMO30 file (13.7 MB): read once, and again only when a
        # new one appears.
        more, kinds = parse_fr_organ_names(client.get_bytes(
            FR_AMO30.format(FR_LEGISLATURE), FEED, "fr-amo30", archive=False))
        names.update(more)
        types.update({k: v for k, v in kinds.items() if v in UNCOUNTED_KINDS})
        for s in sittings:
            s["body_name"] = s["body_name"] or names.get(s["body_key"])
        log("  fr: {0} organ(s) named from AMO30".format(len(unnamed)))
    for s in sittings:
        if s["body_key"] in types:
            s["kind"] = types[s["body_key"]]
    refs = referrals_from_sittings(sittings)
    log("  fr: {0} committee meeting(s) with présences, {1} mark(s), {2} referral(s)".format(
        len(sittings), len(marks), len(refs)))
    return {"fr-agenda": (sittings, marks, refs, "Agenda.json.zip, legislature {0}".format(
        FR_LEGISLATURE))}


def fetch_cl(conn, client, today, log=print, years=None, **_):
    years = years or [today[:4]]
    have = stored_keys(conn, "cl", "cl-sala")
    sala_s, sala_m = [], []
    for y in years:
        listed = parse_cl_sessions(client.get_text(
            "{0}WSSala.asmx/retornarSesionesXAnno?prmAnno={1}".format(CL_WS, y), FEED,
            "cl-sesiones-{0}".format(y)))
        for sid, date, held in listed:
            if not held or not date or date > today or "cl-sala-{0}".format(sid) in have:
                continue
            s, m = parse_cl_session(client.get_text(
                "{0}WSSala.asmx/retornarSesionAsistencia?prmSesionId={1}".format(CL_WS, sid), FEED,
                "cl-asistencia-{0}".format(sid)))
            sala_s.append(s)
            sala_m += m
    # THE COMMITTEE HALF FAILS ALONE (29 November 2026). A 500 from the
    # committees list used to raise out of the whole fetch, throwing away the
    # plenary rolls already read (26 November: "cl not fully read; last week's
    # rows kept") and, because every plenary session was then asked again the
    # next week, wasting the time twice. Now the plenary half is kept, the
    # committee source is left out of the result (so its stored rows stand) and
    # the gap is a line in the log; one committee that fails does not stop the
    # rest, and three failures in a row stop the walk (the service is down).
    from src.http import FetchError
    com_s, com_m = [], []
    committees, com_ok = [], True
    try:
        committees = parse_cl_committees(client.get_text(
            "{0}WSComision.asmx/retornarComisionesVigentes".format(CL_WS), FEED, "cl-comisiones"))
    except FetchError as exc:
        com_ok = False
        log("  [gap] attendance cl: the committee list failed ({0}); plenary rolls kept, "
            "committee rows stand".format(str(exc)[:120]))
    failed_in_a_row = 0
    for cid, _name in committees:
        if failed_in_a_row >= 3:
            com_ok = False
            log("  [gap] attendance cl: committee service failed three times running; "
                "committee rows stand")
            break
        for y in years:
            try:
                s, m = parse_cl_committee_sessions(client.get_text(
                    "{0}WSComision.asmx/retornarSesionesXComisionYAnno?prmComisionId={1}&prmAnno={2}"
                    .format(CL_WS, cid, y), FEED, "cl-comision-{0}-{1}".format(cid, y)), today)
            except FetchError as exc:
                com_ok = False
                failed_in_a_row += 1
                log("  [gap] attendance cl: committee {0} {1} failed ({2})".format(
                    cid, y, str(exc)[:100]))
                continue
            failed_in_a_row = 0
            com_s += s
            com_m += m
    log("  cl: {0} new plenary session(s), {1} committee session(s) of {2} committee(s)".format(
        len(sala_s), len(com_s), len(committees)))
    out = {"cl-sala": (sala_s, sala_m, None, None)}
    if com_ok:
        out["cl-comisiones"] = (com_s, com_m, None, "{0} committee(s)".format(len(committees)))
    return out


def fetch_nl(conn, client, today, log=print, **_):
    keep = member_keys(conn, "SELECT persoon_id FROM nl_members")
    soorts = " or ".join("Soort eq '{0}'".format(k) for k in NL_KINDS)
    flt = ("Verwijderd eq false and Status eq 'Uitgevoerd' and Datum ge {0}T00:00:00Z and "
           "({1})".format(NL_TERM_START, soorts))
    expand = ("ActiviteitActor($filter=Verwijderd eq false;$select=ActorNaam,Relatie,Functie,"
              "Persoon_Id),Zaak($select=Nummer;$expand=Kamerstukdossier("
              "$select=Nummer))")
    url = "{0}Activiteit?$filter={1}&$select=Id,Soort,Onderwerp,Datum,Voortouwcommissie_Id,Voortouwnaam&$expand={2}".format(
        NL_API, quote(flt, safe="'()"), quote(expand, safe="(),;=$"))
    rows, n = [], 0
    while url:
        got = client.get_json(url, FEED, "nl-activiteiten-{0}".format(n))
        rows += got.get("value") or []
        url = got.get("@odata.nextLink")
        n += 1
    sittings, marks = parse_nl_activities(rows)
    if keep is not None:
        marks = [m for m in marks if m["member_ref"] in keep]
    refs = referrals_from_sittings(sittings)
    log("  nl: {0} committee debate(s) this term, {1} participation(s), {2} referral(s)".format(
        len(sittings), len(marks), len(refs)))
    return {"nl-activiteiten": (sittings, marks, refs, "since {0}".format(NL_TERM_START))}


def fetch_co(conn, client, today, log=print, **_):
    sittings, marks = co_rows(conn)
    log("  co: {0} plenary sitting(s), {1} mark(s) from co_attendance".format(len(sittings),
                                                                              len(marks)))
    return {"co-asistencia": (sittings, marks, None, "from co_attendance (datos.gov.co 48i3-vuny)")}


PT_SITE = "https://www.parlamento.pt"
PT_INDEX = PT_SITE + "/DeputadoGP/Paginas/reunioesplenarias.aspx"
PT_DETAIL = PT_SITE + "/DeputadoGP/Paginas/DetalheReuniaoPlenaria.aspx?BID={0}"
PT_MAX_SITTINGS = 40      # roll pages read per run (about 800 KB of HTML each, 1-3 s)
PT_REREAD_DAYS = 21       # a sitting this recent is read again: a Falta is justified later
PT_MAX_PAGES = 12         # index pages walked (20 sittings each; the XVII had 6 on 11 October)


def fetch_pt(conn, client, today, log=print, budget=None, max_sittings=None, **_):
    """The XVII legislature's plenary rolls: the index's newest page every run,
    further pages (by postback) while sittings listed there are not stored,
    then each unstored sitting's roll, newest first, and the sittings of the
    last three weeks again; at most `max_sittings` rolls (PT_MAX_SITTINGS) and
    `budget` seconds. The first run backfills part of the legislature; each
    run after takes the next block until every listed sitting is stored."""
    import time
    deadline = time.monotonic() + budget if budget else None
    cap = PT_MAX_SITTINGS if max_sittings is None else int(max_sittings)
    have = dict(conn.execute("SELECT sitting_key, date FROM att_sittings WHERE cc='pt' AND "
                             "source='pt-plenario'").fetchall())
    recent = (datetime.date.fromisoformat(today) -
              datetime.timedelta(days=PT_REREAD_DAYS)).isoformat()
    page = client.get_text(PT_INDEX, FEED, "pt-reunioes-1", archive=False)
    rows, pages, total = parse_pt_index(page)
    if not rows:
        raise ValueError("the plenary sittings index lists no sitting")
    n = 1
    while n < PT_MAX_PAGES and (n + 1) in pages:
        new = [r for r in rows if "pt-rp-" + r["bid"] not in have]
        if len(new) >= cap or (deadline and time.monotonic() > deadline):
            break                         # enough for this run
        if total is not None and len(have) + len(new) >= total:
            break                         # every listed sitting is stored or in hand
        page = client.post_form(PT_INDEX, pt_form(page, pages[n + 1]), FEED,
                                "pt-reunioes-{0}".format(n + 1))
        got, pages, _t = parse_pt_index(page)
        if not got:
            break
        rows += [r for r in got if r["bid"] not in {x["bid"] for x in rows}]
        n += 1
    listed = [r for r in rows if r["date"] and r["date"] <= today]
    todo = [r for r in listed if "pt-rp-" + r["bid"] not in have]
    todo += [r for r in listed if "pt-rp-" + r["bid"] in have and r["date"] >= recent]
    sittings, marks, empty, read = [], [], [], 0
    for r in todo:
        if read >= cap or (deadline and time.monotonic() > deadline):
            break
        text = client.get_text(PT_DETAIL.format(r["bid"]), FEED, "pt-reuniao-" + r["bid"])
        read += 1
        s, m = parse_pt_sitting(text, r["bid"], r)
        if not m:
            empty.append(r["bid"])        # no roll published yet: read again next run
            continue
        sittings.append(s)
        marks += m
    stored = len(set(have) | {s["sitting_key"] for s in sittings})
    left = max(0, (total or len(listed)) - stored)
    check = pt_verify(conn, sittings, marks)
    log("  pt: {0} index page(s), {1} sitting(s) listed; {2} roll(s) read, {3} mark(s); "
        "{4} of the legislature's sittings stored, {5} left for later runs{6}".format(
            n, total if total is not None else len(listed), len(sittings), len(marks), stored,
            left, "; no roll yet: " + ", ".join(empty) if empty else ""))
    if check["marks"]:
        log("  pt: deputies matched to pt_members {in_roster}/{marks} (names {name_match}); "
            "member service: seated on the day {seated}, not seated {not_seated}, "
            "group as printed {group_match}, differs {group_differs}, no service rows "
            "{no_service}".format(**check))
        for e in check["examples"]:
            log("    " + e)
    note = "XVII legislature, {0} of {1} listed sittings stored{2}".format(
        stored, total if total is not None else len(listed),
        "; {0} left for later runs".format(left) if left else "")
    return {"pt-plenario": (sittings, marks, None, note)}


CA_SITE = "https://sencanada.ca"
CA_SESSION = "45-1"                 # the 45th Parliament's first session
CA_SESSION_START = "2025-05-26"
CA_REGISTER = CA_SITE + "/en/attendance/{0}"
CA_SENATOR = CA_SITE + "/en/attendance/senator/{0}/{1}"
CA_MONTH = CA_SITE + "/en/attendance/month/{0}/{1}/{2}/{3}"
CA_STUDIES = (CA_SITE + "/umbraco/surface/CommitteesAjax/GetTablePartialView?tableName=Studies"
              "&committeeId={0}&selectedSession={1}&isCommitteeSpecific=true&Lang=en&p={2}"
              "&PageSize=250")
# The Senate committees on our ground, as tools/ca_senate_committees.py reads
# them (Social Affairs, Legal and Constitutional Affairs, Human Rights, and
# National Security), with the Senate's own committee ids (SECD's read off
# its page on 22 October 2026).
CA_COMMITTEES = {"SOCI": 1047, "LCJC": 1011, "RIDR": 1077, "SECD": 1076}
CA_MAX_STUDY_PAGES = 5
CA_MAX_PAGES = 300        # register and minutes pages read per run (one a second)
CA_THROTTLE = 1.0         # seconds between requests to sencanada.ca, as its collectors keep


def _ca_month_marks(conn, ref):
    """{'YYYY-MM': marks} stored for one senator from the register."""
    out = {}
    for d, n in conn.execute(
            "SELECT substr(s.date, 1, 7), COUNT(*) FROM att_marks m JOIN att_sittings s "
            "ON s.cc = m.cc AND s.sitting_key = m.sitting_key WHERE m.cc='ca' AND "
            "s.source='ca-senate-register' AND m.member_ref=? AND s.date >= ? GROUP BY 1",
            (str(ref), CA_SESSION_START)):
        out[d] = n
    return out


def fetch_ca(conn, client, today, log=print, budget=None, max_sittings=None, **_):
    """The Senate of Canada: committee minutes on our ground, then the
    Senators' Attendance register. Each source is bounded by `max_sittings`
    pages (CA_MAX_PAGES, shared) and `budget` seconds; what is not reached is
    read next run.

    Committees: every Studies page of each committee in CA_COMMITTEES (a few
    requests), then the minutes of each meeting not stored yet (one request
    each). Register: the session page (one request), and for each senator
    whose stored sitting days fall short of the page's count, their page
    (the months they sat) and each month to the "as of" month not stored yet.
    A senator whose count is complete is not asked again until the next
    month's tables appear. The register is per senator, so a sitting already
    stored is never passed to store() again (that would replace the other
    senators' marks on it): only new sittings are, with every new mark."""
    import time
    deadline = time.monotonic() + budget if budget else None
    cap = CA_MAX_PAGES if max_sittings is None else int(max_sittings)
    if hasattr(client, "set_host_throttle"):
        client.set_host_throttle("sencanada.ca", CA_THROTTLE)
    pages = [0]

    def room():
        return pages[0] < cap and not (deadline and time.monotonic() > deadline)

    def get(url, slug):
        pages[0] += 1
        return client.get_text(url, FEED, slug, archive=False)

    # Committees ---------------------------------------------------------------------
    senators = CaSenators(conn)
    have = stored_keys(conn, "ca", "ca-senate-committees")
    com_s, com_m, refs, listed, unresolved, miscounts = [], [], {}, 0, set(), []
    for acr, cid in CA_COMMITTEES.items():
        meetings = {}
        for p in range(1, CA_MAX_STUDY_PAGES + 1):
            got, items = parse_ca_studies(client.get_text(
                CA_STUDIES.format(cid, CA_SESSION, p), FEED,
                "ca-studies-{0}-{1}-p{2}".format(acr, CA_SESSION, p), archive=False), acr,
                CA_SESSION)
            for n, m in got.items():
                old = meetings.setdefault(n, m)
                if old is not m:
                    old["studies"] += [x for x in m["studies"] if x not in old["studies"]]
                    old["bills"] += [x for x in m["bills"] if x not in old["bills"]]
            if not items:
                break
        listed += len(meetings)
        for n, m in meetings.items():
            for b in m["bills"]:
                r = refs.setdefault((b, acr), referral(b, acr, None, m["date"], m["date"], 0))
                r["sittings"] += 1
                if m["date"]:
                    r["first_date"] = min(x for x in (r["first_date"], m["date"]) if x)
                    r["last_date"] = max(x for x in (r["last_date"], m["date"]) if x)
        for n in sorted(meetings, reverse=True):
            m = meetings[n]
            key = ca_meeting_key(CA_SESSION, acr, n)
            if key in have or not m["date"] or m["date"] > today or not room():
                continue
            body, lists = parse_ca_minutes(get(CA_SITE + m["minutes"], "ca-minutes-" + key))
            if not lists:
                continue                   # no attendance paragraph: read again next run
            s, marks = build_ca_meeting(key, acr, m, body, lists, senators)
            for label, names, count in lists:
                if count is not None and count != len(names):
                    miscounts.append("{0} {1}: {2} names, printed ({3})".format(
                        key, label, len(names), count))
            unresolved.update(x["name"] for x in marks if not x["member_key"])
            com_s.append(s)
            com_m += marks
    log("  ca: {0} Senate committee meeting(s) listed with minutes, {1} new read, {2} "
        "mark(s), {3} referral(s){4}".format(
            listed, len(com_s), len(com_m), len(refs),
            "; not resolved to a senator: " + ", ".join(sorted(unresolved)) if unresolved else ""))
    for x in miscounts[:5]:
        log("  ca: count differs: " + x)

    # The register -------------------------------------------------------------------
    as_of, rows = parse_ca_register(get(CA_REGISTER.format(CA_SESSION),
                                        "ca-register-" + CA_SESSION))
    if not rows:
        raise ValueError("the Senators' Attendance page lists no senator (markup changed?)")
    known = stored_keys(conn, "ca", "ca-senate-register")
    reg_s, reg_m, done, short = {}, [], 0, 0
    for r in rows:
        stored = _ca_month_marks(conn, r["ref"])
        if r["sitting_days"] is not None and sum(stored.values()) >= r["sitting_days"]:
            done += 1
            continue
        short += 1
        if not room():
            continue
        months = parse_ca_senator_months(get(CA_SENATOR.format(r["ref"], CA_SESSION),
                                             "ca-senator-" + r["ref"]), r["ref"])
        for y, mo in months:
            ym = "{0}-{1:02d}".format(y, mo)
            if (as_of and ym > as_of) or ym in stored or not room():
                continue
            s, marks = parse_ca_month(get(CA_MONTH.format(r["ref"], y, mo, CA_SESSION),
                                          "ca-month-{0}-{1}".format(r["ref"], ym)),
                                      r["ref"], y, mo, r["name"])
            for x in s:
                if x["sitting_key"] not in known:
                    reg_s[x["sitting_key"]] = x
            reg_m += marks
    log("  ca: Senators' Attendance {0} (as of {1}): {2} senator(s), {3} complete, {4} to "
        "read; {5} new sitting day(s), {6} mark(s); {7} page(s) read this run".format(
            CA_SESSION, as_of, len(rows), done, short, len(reg_s), len(reg_m), pages[0]))
    note_reg = "{0}, as of {1}; {2} of {3} senators complete".format(
        CA_SESSION, as_of, done, len(rows))
    out = {"ca-senate-committees": (com_s, com_m, list(refs.values()),
                                    "{0}: {1}".format(CA_SESSION, ", ".join(CA_COMMITTEES))),
           "ca-senate-register": (list(reg_s.values()), reg_m, None, note_reg)}
    house = fetch_ca_house(conn, client, today, log=log, deadline=deadline)
    if house is not None:
        out["ca-house-committees"] = house
    return out


def fetch_ca_house(conn, client, today, log=print, deadline=None, cap=CA_HOUSE_MAX_PAGES):
    """The House of Commons' key committees (www.ourcommons.ca) and the joint
    committees on our ground (www.parl.ca): the minutes of each meeting in
    ca_committee_meetings not stored yet, newest first, at most `cap` pages
    between them. A refused or failing host stops that host's read with a
    [gap] line: the meetings read before it are kept, the rest wait for the
    next run, and the other host and the Senate's sources stand. None when no
    meeting is listed at all."""
    import time
    from src.http import FetchError
    if hasattr(client, "set_host_throttle"):
        client.set_host_throttle("www.ourcommons.ca", CA_HOUSE_THROTTLE)
        client.set_host_throttle("www.parl.ca", CA_HOUSE_THROTTLE)
    hosts = [("House", CA_HOUSE_MINUTES, _hoc_meetings(conn, CA_SESSION, today)),
             ("joint", CA_JOINT_MINUTES, _hoc_meetings(conn, CA_SESSION, today, CA_JOINT_COMMITTEES))]
    if not any(listed for _w, _u, listed in hosts):
        log("  ca: no House committee meeting listed in ca_committee_meetings for {0}; "
            "the House's minutes wait for tools/ca_committees.py".format(CA_SESSION))
        return None
    have = stored_keys(conn, "ca", "ca-house-committees")
    mps = CaMPs(conn, since=CA_SESSION_START)
    senators = CaSenators(conn)
    sittings, marks, unresolved, pages, waiting = [], [], set(), 0, 0
    for which, url, listed in hosts:
        before = len(sittings)
        for acr, number, _date in listed:
            key = ca_meeting_key(CA_SESSION, acr, number)
            if key in have:
                continue
            if pages >= cap or (deadline and time.monotonic() > deadline):
                waiting += 1
                continue
            pages += 1
            try:
                page = client.get_text(url.format(CA_SESSION, acr, number), FEED,
                                       "ca-hoc-minutes-" + key, archive=False)
            except FetchError as exc:
                log("  [gap] attendance: the {0} committee minutes failed at {1} ({2}); "
                    "{3} read before it are kept".format(which, key, str(exc)[:120],
                                                         len(sittings) - before))
                break
            parsed = parse_regs_minutes(page) if acr == "REGS" else parse_hoc_minutes(page)
            if not parsed["lists"] or (parsed["number"] and parsed["number"] != number):
                waiting += 1
                continue                       # not published yet, or another meeting: next run
            s, m = build_hoc_meeting(key, acr, parsed, mps, senators=senators)
            unresolved.update(x["name"] for x in m if not x["member_key"])
            sittings.append(s)
            marks += m
    listed_n = sum(len(listed) for _w, _u, listed in hosts)
    log("  ca: House and joint committees {0}: {1} meeting(s) listed, {2} stored before, {3} new "
        "read, {4} mark(s), {5} left for later runs{6}".format(
            CA_SESSION, listed_n, len(have), len(sittings), len(marks), waiting,
            "; not resolved: " + ", ".join(sorted(unresolved)) if unresolved else ""))
    return (sittings, marks, None, "{0}: {1}".format(
        CA_SESSION, ", ".join(CA_HOUSE_COMMITTEES + CA_JOINT_COMMITTEES)))


FETCHERS = {"br": fetch_br, "fr": fetch_fr, "cl": fetch_cl, "nl": fetch_nl, "co": fetch_co,
            "pt": fetch_pt, "ca": fetch_ca}
COUNTRIES = tuple(FETCHERS)


def collect(conn, client, cc, today, log=print, years=None, budget=None, max_sittings=None):
    """Fetch one country's sources and store them. Returns {source: (sittings,
    marks)}. A fetch error propagates: nothing of this country is written.
    `budget` (seconds) and `max_sittings` (additive, 11 October 2026) bound a
    source read a page per sitting (PT); the others ignore them."""
    ensure(conn)
    got = FETCHERS[cc](conn, client, today, log=log, years=years, budget=budget,
                       max_sittings=max_sittings)
    done = {}
    for source, (sittings, marks, refs, note) in got.items():
        done[source] = store(conn, cc, source, today, sittings, marks, refs, note)
    return done


# --- what the profiles and packs read ---------------------------------------------------------

# member_intel.DERIVED_SOURCES: presences read from evidence, not seats.
DERIVED_SEATS = ("ca-committees-derived",)


def _memberships(conn, cc):
    """{(member_key, body_key): (start, end, role, substitute)} from member
    intelligence. Seats DERIVED from one meeting's evidence (Canada's
    'ca-committees-derived': "present at meeting 24 (5 October 2026)", no
    dates) are a presence, not a seat: read as one, every meeting the member
    is not listed in would count as an absence. They are left out."""
    out = {}
    try:
        rows = conn.execute("SELECT member_key, group_key, start, end, role FROM mi_groups WHERE cc=? "
                            "AND kind IN ('committee', 'inquiry') AND member_key IS NOT NULL "
                            "AND COALESCE(source, '') NOT IN ({0})".format(
                                ",".join("?" * len(DERIVED_SEATS))),
                            (cc,) + DERIVED_SEATS).fetchall()
    except sqlite3.Error:
        return out
    for mk, gk, start, end, role in rows:
        k = (str(mk), str(gk))
        old = out.get(k)
        sub = is_substitute(role)
        # A full seat wins over a substitute's; then the earliest start.
        if old is None or (old[3] and not sub) or (old[3] == sub and
                                                    (start or "") < (old[0] or "9999")):
            out[k] = (start, end, clean(role) or None, sub)
    return out


def is_substitute(role):
    r = fold_status(role)
    return any(w in r for w in ("suplente", "plv.", "plaatsvervangend", "supplean", "reemplazo"))


def summaries(conn, cc, since=None):
    """{member key: [row]}, one row per body the member has a record in:
    {body_kind, body_key, body_name, roll, attended, of, excused, absent,
    first, last, since, basis, name}. `since` (ISO) limits the sittings."""
    if not has_tables(conn):
        return {}
    sit = {}
    for key, kind, bkey, bname, date, roll in conn.execute(
            "SELECT sitting_key, body_kind, body_key, body_name, date, roll FROM att_sittings "
            "WHERE cc=? AND (? IS NULL OR date >= ?) AND COALESCE(kind, '') NOT IN ({0})".format(
                ",".join("?" * len(UNCOUNTED_KINDS))), (cc, since, since) + UNCOUNTED_KINDS):
        sit[key] = (kind, bkey, bname, date, roll)
    if not sit:
        return {}
    by_body = {}
    for key, (kind, bkey, bname, date, roll) in sit.items():
        by_body.setdefault(bkey, []).append((date or "", key))
    names = {}
    for bkey in by_body:
        by_body[bkey].sort()
    marks, listed = {}, set()
    for key, mk, ref, name, present, excused, status in conn.execute(
            "SELECT sitting_key, member_key, member_ref, name, present, excused, status "
            "FROM att_marks WHERE cc=?", (cc,)):
        if key not in sit:
            continue
        who = str(mk or ref)
        names.setdefault(who, name)
        marks.setdefault(who, {})[key] = (present, excused)
        if fold_status(status) in CA_MEMBER_LABELS:
            listed.add((who, sit[key][1]))
    member_of = _memberships(conn, cc)
    first_seen = {who: min((sit[k][3] or "9999") for k in ks) for who, ks in marks.items()}
    out = {}
    bodies = {bkey: (sit[ks[0][1]][0], sit[ks[0][1]][2], sit[ks[0][1]][4])
              for bkey, ks in by_body.items()}
    # Bodies whose roll lists only those present (or who took part): the
    # sittings counted are the body's sittings while the member sat on it.
    # A member has a row for every body they have a mark in; for a register of
    # who was present, also for every body they sit on (member intelligence)
    # and for the plenary once they have any recorded presence.
    open_plenaries = [b for b, (kind, _n, roll) in bodies.items()
                      if kind == "plenary" and roll != "roll"]
    wanted = set()
    for who, ks in marks.items():
        wanted.update((who, sit[k][1]) for k in ks)
        wanted.update((who, b) for b in open_plenaries)
    wanted.update(k for k in member_of if k[1] in bodies and bodies[k[1]][2] != "roll")
    for who, bkey in wanted:
        kind, bname, roll = bodies[bkey]
        mine = marks.get(who) or {}
        start = end = role = None
        sub = False
        basis_since = None
        if roll == "roll":
            counted = [k for _d, k in by_body[bkey] if k in mine]
        else:
            if kind == "plenary":
                start = first_seen.get(who)
                basis_since = "first_presence"
            elif (who, bkey) in member_of:
                start, end, role, sub = member_of[(who, bkey)]
                basis_since = "joined"
            elif (who, bkey) in listed:
                # Printed among the committee's members present (Canada's
                # Senate minutes), with no membership dates stored: a
                # member, but only the meetings attended are known.
                basis_since = "listed_member"
            else:
                basis_since = "not_member"
            counted = [k for d, k in by_body[bkey]
                       if (not start or d >= start) and (not end or d <= end)]
            if basis_since in ("not_member", "listed_member"):
                counted = [k for _d, k in by_body[bkey] if k in mine]
        if not counted:
            continue
        attended = sum(1 for k in counted if (mine.get(k) or (None,))[0] == 1)
        excused = sum(1 for k in counted if k in mine and mine[k][0] == 0 and mine[k][1])
        absent = sum(1 for k in counted if (k not in mine) or (mine[k][0] == 0 and not mine[k][1]))
        dates = [sit[k][3] for k in counted if sit[k][3]]
        out.setdefault(who, []).append({
            "body_kind": kind, "body_key": bkey, "body_name": bname or bkey, "roll": roll,
            "attended": attended, "of": len(counted), "excused": excused, "absent": absent,
            "first": min(dates) if dates else None, "last": max(dates) if dates else None,
            "since": start, "since_basis": basis_since, "name": names.get(who),
            "member": basis_since != "not_member", "role": role, "substitute": sub})
    for rows in out.values():
        rows.sort(key=lambda r: (r["body_kind"] != "plenary", -(r["of"]), r["body_name"]))
    return out


def bill_sittings(conn, cc, bill_keys):
    """{body_key: [sitting_key]} of the sittings whose agenda names one of the
    bill keys."""
    if not has_tables(conn):
        return {}
    keys = {str(k) for k in bill_keys if k}
    out = {}
    for skey, bkey, raw in conn.execute("SELECT sitting_key, body_key, bill_keys FROM att_sittings "
                                        "WHERE cc=? AND bill_keys NOT IN ('', '[]')", (cc,)):
        try:
            got = set(json.loads(raw or "[]"))
        except ValueError:
            continue
        if got & keys:
            out.setdefault(bkey, []).append(skey)
    return out


def referrals_for(conn, cc, bill_keys):
    """[{body_key, body_name, first_date, last_date, sittings}] for the
    committees that handled a bill, only those with attendance stored."""
    if not has_tables(conn):
        return []
    keys = [str(k) for k in bill_keys if k]
    if not keys:
        return []
    rows = conn.execute(
        "SELECT r.body_key, COALESCE(MAX(s.body_name), r.body_name), MIN(r.first_date), "
        "MAX(r.last_date), MAX(r.sittings) FROM att_referrals r JOIN att_sittings s "
        "ON s.cc = r.cc AND s.body_key = r.body_key WHERE r.cc=? AND r.bill_key IN ({0}) "
        "GROUP BY r.body_key ORDER BY MIN(r.first_date)".format(",".join("?" * len(keys))),
        [cc] + keys).fetchall()
    return [{"body_key": r[0], "body_name": r[1] or r[0], "first_date": r[2],
             "last_date": r[3], "sittings": r[4]} for r in rows]


def on_bill(conn, cc, sitting_keys):
    """{member key: (attended, of)} over the given sittings (roll sources:
    the members listed; present / participant sources: those who were)."""
    if not sitting_keys or not has_tables(conn):
        return {}
    out = {}
    q = ",".join("?" * len(sitting_keys))
    for mk, ref, present in conn.execute(
            "SELECT member_key, member_ref, present FROM att_marks WHERE cc=? AND sitting_key IN "
            "({0})".format(q), [cc] + list(sitting_keys)):
        who = str(mk or ref)
        a, n = out.get(who, (0, 0))
        out[who] = (a + (1 if present == 1 else 0), n + 1)
    return out


def sources_line(conn, cc):
    if not has_tables(conn):
        return None
    got = conn.execute("SELECT source, last_seen, sittings, marks, note FROM att_runs WHERE cc=? "
                       "ORDER BY source", (cc,)).fetchall()
    return "; ".join("{0} read {1}".format(s, r) + (" ({0})".format(n) if n else "")
                     for s, r, _si, _m, n in got) or None


def basis(row):
    """The plain words for how a row was counted."""
    words = ROLL_WORDS.get(row["roll"], row["roll"])
    if row.get("since_basis") == "first_presence":
        words += "; counted from their first recorded presence"
    elif row.get("since_basis") == "not_member":
        words += "; not listed as a member, so only the sittings attended are known"
    elif row.get("since_basis") == "listed_member":
        words += ("; listed among the committee's members present, with no membership dates "
                  "on record, so only the sittings attended are known")
    return words


def row_text(row):
    """'attended 12 of 15 sitting(s) (2 excused or with a reason given), 2026-03-03 to
    2026-10-08'. A reason is the record's own (France's 'excusé', Chile's
    justification, verbatim in att_marks.status)."""
    verb = "took part in" if row["roll"] == "participants" else (
        "present at" if row["body_kind"] == "plenary" else "attended")
    what = "debate(s)" if row["roll"] == "participants" else "sitting(s)"
    if row.get("since_basis") == "not_member":
        text = "{0} {1} {2} (not a member)".format(verb, row["attended"], what)
    elif row.get("since_basis") == "listed_member":
        text = "{0} {1} {2} as a member (absences not recorded)".format(verb, row["attended"],
                                                                         what)
    else:
        text = "{0} {1} of {2} {3}".format(verb, row["attended"], row["of"], what)
        if row.get("excused"):
            text += " ({0} excused or with a reason given)".format(row["excused"])
        if row.get("substitute"):
            text += " as a substitute ({0})".format(row.get("role") or "substitute")
    if row.get("first"):
        text += ", {0} to {1}".format(row["first"], row["last"])
    return text


# --- plenary vote participation, derived from the stored votes ---------------------------------

# For each country whose vote records list the members who did not vote:
# the SQL (member key, member name, position, date) and what each non-voting
# position is. Anything else recorded is a vote cast; OTHER (presiding) is
# left out of the count.
ABSENT, EXCUSED, PRESENT, OTHER = "absent", "excused", "present", "other"

VOTE_RECORDS = {
    "it": ("SELECT COALESCE(m.person_key, v.member_key), COALESCE(p.name, m.name), v.position, d.date "
           "FROM it_votes v JOIN it_divisions d USING (division_key) LEFT JOIN it_members m "
           "USING (member_key) LEFT JOIN it_members p ON p.member_key = m.person_key",
           {"absent": ABSENT, "mission": EXCUSED, "present": PRESENT},
           "the Camera's and the Senate's records list 'assente', 'in missione' and 'presente "
           "non votante'"),
    "ch": ("SELECT v.person_number, TRIM(COALESCE(m.first_name,'') || ' ' || "
           "COALESCE(m.last_name,'')), v.position, d.date FROM ch_votes v JOIN ch_divisions d "
           "USING (division_key) LEFT JOIN ch_members m USING (person_number)",
           {"nicht teilgenommen": ABSENT, "entschuldigt": EXCUSED, "prasident": OTHER,
            "anwesend": PRESENT},
           "the Federal Assembly's records list 'Nicht teilgenommen' and 'Entschuldigt'"),
    "pl": ("SELECT v.mp_key, m.name, v.position, substr(d.voted_at, 1, 10) FROM pl_votes v "
           "JOIN pl_divisions d USING (division_key) LEFT JOIN pl_members m USING (mp_key)",
           {"absent": ABSENT, "present": PRESENT},
           "the Sejm's records list ABSENT and PRESENT (present, not voting)"),
    "es": ("SELECT v.name, v.name, v.position, d.date FROM es_votes v JOIN es_divisions d "
           "USING (division_key)",
           {"no vota": ABSENT},
           "the Congreso's records list 'No vota' (did not vote, present or not)"),
    "ar": ("SELECT v.member_key, m.name, v.position, d.date FROM ar_votes v JOIN ar_divisions d "
           "USING (division_key) LEFT JOIN ar_members m USING (member_key)",
           {"ausente": ABSENT},
           "the Senate's records list AUSENTE"),
    "pe": ("SELECT COALESCE(v.member_key, v.name_raw), COALESCE(m.name, v.name_raw), v.position, "
           "d.date FROM pe_votes v JOIN pe_divisions d USING (division_key) LEFT JOIN pe_members m "
           "USING (member_key)",
           {"aus": ABSENT, "le": EXCUSED, "lo": EXCUSED, "lp": EXCUSED, "lv": EXCUSED, "l25a": EXCUSED,
            "com": EXCUSED, "pres": OTHER, "sr": PRESENT},
           "the Congress's records list AUS (absent), the licences (LE, LO, LP, LV, L25A), COM "
           "(away on committee business) and SR (no answer)"),
    "do": ("SELECT COALESCE(v.member_key, v.name), COALESCE(m.name, v.name), v.position, d.date "
           "FROM do_votes v JOIN do_divisions d USING (division_key) LEFT JOIN do_members m "
           "USING (member_key)",
           {"au": ABSENT, "sv": PRESENT, "sin_confirmar": OTHER},
           "the Chamber's records list AU (absent for this vote) and SV (present, no vote)"),
    "hu": ("SELECT v.member_id, v.name, v.position, d.date FROM hu_votes v JOIN hu_divisions d "
           "USING (vote_ts)",
           {"nem_szavazott": ABSENT, "bejelentett_hianyzo": EXCUSED, "igazoltan_tavol": EXCUSED,
            "jelen_nem_szavazott": PRESENT},
           "the vote records (the W-API's, karzat's before it) list 'nem szavazott', announced "
           "and excused absences, and 'jelen, nem szavazott'"),
}

PARTICIPATION_DAYS = 365


def participation(conn, cc, today=None, days=PARTICIPATION_DAYS):
    """{member key: {name, cast, absent, excused, present, of, first, last}}
    over the `days` to the newest stored vote, and the basis line; ({}, None)
    for a country whose records do not list absences."""
    spec = VOTE_RECORDS.get(cc)
    if spec is None:
        return {}, None
    sql, codes, words = spec
    table = {"pl": "pl_divisions"}.get(cc, "{0}_divisions".format(cc))
    col = "substr(voted_at, 1, 10)" if cc == "pl" else "date"
    try:
        newest = conn.execute("SELECT MAX({0}) FROM {1}".format(col, table)).fetchone()[0]
        rows = conn.execute(sql)
    except sqlite3.Error:
        return {}, None
    if not newest:
        return {}, None
    newest = str(newest)[:10]
    if today:
        newest = min(newest, today)
    since = (datetime.date.fromisoformat(newest) - datetime.timedelta(days=days)).isoformat()
    out = {}
    folded = {fold_status(k): v for k, v in codes.items()}
    for key, name, position, date in rows:
        d = str(date or "")[:10]
        if not key or not d or d < since or d > newest:
            continue
        what = folded.get(fold_status(position))
        if what == OTHER:
            continue
        r = out.setdefault(str(key), {"name": name, "cast": 0, ABSENT: 0, EXCUSED: 0, PRESENT: 0,
                                      "of": 0, "first": d, "last": d})
        r["of"] += 1
        r[what or "cast"] += 1
        r["first"], r["last"] = min(r["first"], d), max(r["last"], d)
    basis_line = ("from the stored vote records, which list the members who did not vote "
                  "({0}); the {1} days to {2}".format(words, days, newest))
    return out, basis_line


def participation_text(r):
    """'cast a vote in 412 of 450 recorded votes (30 absent, 8 excused)'."""
    bits = []
    for k, w in ((ABSENT, "absent"), (EXCUSED, "excused or on leave"),
                 (PRESENT, "present, not voting")):
        if r.get(k):
            bits.append("{0} {1}".format(r[k], w))
    return "cast a vote in {0} of {1} recorded vote(s){2}".format(
        r["cast"], r["of"], " ({0})".format(", ".join(bits)) if bits else "")
