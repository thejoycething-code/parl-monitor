"""Argentina: Boletín Oficial decretos, decisiones administrativas and
resoluciones; and the decrees Congress reviews under Ley 26.122 (19 and 20
October 2026).

DECREES (source 'gd'). Mirrored from gov_docs (src/secondary_leg.from_gov_docs):
nothing is fetched, and the gov docs step runs first in the weekly job.
Decretos, decisiones administrativas, resoluciones and disposiciones of the
Boletín Oficial's first section (gov_docs 'bo') are 'registered' on their
issue date; a resolution that opens an Elaboración Participativa de Normas
is 'proposed' (gov_docs files it as a draft; its period runs in working
days, so no closing date is printed and none is computed). A draft and its
made regulation are one instrument only when their titles match exactly
(src/secondary_leg.norm_title).

LEY 26.122 (source 'dnu', 20 October 2026). A decreto de necesidad y
urgencia, a delegated decree and a decree promulgating a law in part are
sent by the Jefatura de Gabinete to the Comisión Bicameral Permanente de
Trámite Legislativo within ten working days; the committee reports
(dictamen) on its validity, and each House then votes on it. A decree
stands until BOTH Houses reject it, with no time limit: so this source's
window is three years (WINDOW_DAYS, Source.window_days), the current
presidency's decrees. What is read:

  * THE COMMITTEE'S DICTAMENES, from the Diputados' open data
    (datos.hcdn.gob.ar, a documented CKAN API; dataset "Dictamenes",
    resource 59595a93-...): every dictamen whose committee (GIRO) is the
    Bicameral Permanente de Trámite Legislativo, with its Orden del Día
    number and date and the committee's words ("DICTAMEN DE MAYORIA: LA
    COMISION ACONSEJA APROBAR UN PROYECTO DE RESOLUCION DECLARANDO LA
    VALIDEZ DEL DECRETO; DICTAMEN DE MINORIA: ..."). ONE request a run,
    a plain filter with no ORDER BY or OFFSET: datos.hcdn.gob.ar turns away
    a client after a few requests (tools/ar_rollcalls.py's docstring; it
    refused the laptop for an hour after two requests on 20 October 2026),
    and a refusal is a gap, never retried in the run. Measured 20 October
    2026: 486 Bicameral dictámenes in the dataset, 113 since June 2024, the
    newest of 17 June 2025 (the dataset itself was updated on 7 October
    2026: the committee of the new Congress has reported nothing it holds).
    A dictamen names the expediente by HCDN's internal PROYECTO_ID only,
    never the decree.
  * THE DECREE AND ITS EXPEDIENTE, offline, from ar_bills
    (tools/ar_rollcalls.py: the Diputados' register of expedientes, and the
    Senate's expedientes its actas name): an expediente of the Jefatura de
    Gabinete or the Executive (origin JGM or PE, not a request for consent)
    whose title communicates a decree ("COMUNICA EL DICTADO DEL DECRETO DE
    NECESIDAD Y URGENCIA N° 70/23") is the decree's instrument, keyed on
    the decree's number ('dnu:70/2023'), laid in that House on the
    register's date; a dictamen joins it by PROYECTO_ID. A dictamen whose
    expediente the register does not hold yet (its backfill walks back to
    March 2024 a month at a time) is kept under 'dnu:HCDN<id>' with no
    title words and so no areas: listed, never on our ground, until the
    register catches up and the next run joins it. Since 23 October 2026
    (Chris, "Do whatever else is possible for parity"; 125 of 127 were
    unjoined) the unjoined ids are left in ar_reads ('secleg/dnu-unjoined')
    and the AR weekly's next datos.hcdn.gob.ar turn asks the register for
    those expedientes by id (tools/ar_rollcalls.pull_dnu_expedientes): the
    Senate's open data has no expedientes dataset and no PROYECTO_ID, so the
    join can only come from HCDN, and only the scheduled monitor asks it.
  * MEMBERS' RESOLUTIONS to reject a decree "en los términos de la Ley
    26.122" (ar_bills, tipo RESOLUCION): a 'motion' step in that House on
    the register's date.
  * THE VOTES, from ar_divisions (the Senate's actas; tools/ar_rollcalls.py):
    an acta whose title names the decree's number ("DNU 70/23", "Decreto
    70/2023"). A resolution declaring the decree INVALID (rechazo,
    invalidez) that carried is a 'motion' step, House 'Senado', with the
    tally: ONE House's rejection does not repeal a decree (both must reject),
    so it is never 'disallowed' from one House; one that failed is
    'motion_failed'; a validity resolution that carried is 'approved'. The
    Diputados' roll calls are NOT stored (votaciones.hcdn.gob.ar has never
    completed a TLS handshake from the laptop or a GitHub runner,
    docs/argentina-scope.md), so the Diputados' votes on decrees are a gap,
    named in the run note.
  * THE DECREE IN THE BOLETÍN OFICIAL, offline: a gov_docs 'bo' row titled
    'Decreto <n>/<year>' (the Boletín reader stores only the decrees on our
    ground) joins the refs, and its areas and its publication date ('made')
    join the instrument.

ON OUR GROUND: the expediente's own classification in ar_bills (the shared
Spanish taxonomy for 'ar', accents folded) and the Boletín row's, when
joined; area 11 alone never counts (src/secondary_leg.on_ground).
"""

from __future__ import annotations

import re
import urllib.parse

from src import secondary_leg as SL

CC = "ar"
PROCEDURE = None
PROCEDURE_DNU = ("Ley 26.122: the Comisión Bicameral Permanente reports on the decree's validity; it "
                 "stands until both Houses reject it")
DATOS = "https://datos.hcdn.gob.ar/api/3/action/datastore_search_sql"
DICTAMENES_RES = "59595a93-5a5e-4ba6-a3db-c1044e2f949e"
BICAMERAL = "BICAMERAL PERMANENTE DE TRAMITE LEGISLATIVO"
FEED = "ar-secleg"
WINDOW_DAYS = 3 * 365
DATOS_THROTTLE_S = 20.0

DECREE = re.compile(r"\b(?:DECRETOS?|DNU)\b(?:\s+DE\s+NECESIDAD\s+Y\s+URGENCIA)?(?:\s+DELEGADO)?\s*"
                    r"(?:N(?:RO|°|º|O)?\.?\s*)?(\d{1,4})\s*/\s*(\d{2,4})", re.I)
COMMUNICATES = re.compile(r"COMUNICA\w*\s+(?:EL\s+)?(?:DICTADO|DICTADO\s+DEL)|NECESIDAD\s+Y\s+URGENCIA|"
                          r"\bDNU\b|FACULTADES\s+DELEGADAS|PROMULGACI[OÓ]N\s+PARCIAL", re.I)
REJECT = re.compile(r"RECHAZ|INVALIDEZ|DEROGA", re.I)


def decree_numbers(text):
    """['70/2023', ...] named in a title ('DNU 70/23' -> '70/2023')."""
    out = []
    for n, y in DECREE.findall(text or ""):
        year = int(y)
        if year < 100:
            year += 2000
        key = "{0}/{1}".format(int(n), year)
        if key not in out:
            out.append(key)
    return out


def decree_kind(text):
    t = (text or "").upper()
    if "NECESIDAD Y URGENCIA" in t or re.search(r"\bDNU\b", t):
        return "Decreto de necesidad y urgencia"
    if "DELEGAD" in t:
        return "Decreto delegado"
    if "PROMULGACI" in t and "PARCIAL" in t:
        return "Decreto de promulgación parcial"
    return "Decreto (Ley 26.122)"


def dictamenes_sql(since):
    """One plain filter on the dictámenes resource: no ORDER BY, no OFFSET."""
    return ('SELECT "EXPEDIENTE","GIRO","TIPO","NUMERO","FECHA","OBSERVACIONES" FROM "{0}" WHERE '
            "\"GIRO\" LIKE '{1}%' AND \"FECHA\" >= '{2}' LIMIT 2000".format(DICTAMENES_RES, BICAMERAL, since))


def parse_dictamenes(payload):
    """[{proyecto_id, od, date, words}] from the CKAN reply."""
    out = []
    for r in ((payload or {}).get("result") or {}).get("records") or []:
        pid = str(r.get("EXPEDIENTE") or "").strip()
        if not pid:
            continue
        od = str(r.get("NUMERO") or "").strip()
        out.append({"proyecto_id": pid, "od": od or None, "date": SL.iso(r.get("FECHA")),
                    "words": SL.one_line(r.get("OBSERVACIONES"))})
    return out


def dictamen_step(d):
    w = d["words"].upper()
    first = w.split(";")[0]
    verdict = ("invalid" if "INVALIDEZ" in first else "valid" if "VALIDEZ" in first else None)
    head = "Orden del Día {0}".format(d["od"]) if d["od"] else "Dictamen"
    if verdict:
        head += ": the majority advises declaring the decree {0}".format(verdict)
    return SL.step("committee", d["date"], house="Bicameral", detail="{0} ({1})".format(head, d["words"][:200]))


def _rows(conn, sql, params=()):
    try:
        cur = conn.execute(sql, params)
    except Exception:                                       # noqa: BLE001 - a table absent in an old store
        return []
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def house_of(exp_key):
    return "Senado" if (exp_key or "").startswith("sen/") else "Diputados"


def build(bills, dictamenes, divisions, bo_rows):
    """{inst_id: instrument} from ar_bills rows, dictámenes, ar_divisions rows
    and gov_docs 'bo' rows (all dicts)."""
    out, by_pid = {}, {}
    comms = [b for b in bills if (b.get("origin") or "") in ("JGM", "PE") and (b.get("tipo") or "") != "AC"
             and COMMUNICATES.search(b.get("title") or "") and decree_numbers(b.get("title"))]
    for b in sorted(comms, key=lambda b: (b.get("published") or "", b["exp_key"])):
        number = decree_numbers(b["title"])[0]
        iid = "dnu:" + number
        inst = out.get(iid)
        step = SL.step("laid", b.get("published"), house=house_of(b["exp_key"]),
                       detail="Communicated by the Jefatura de Gabinete ({0})".format(b["exp_key"].split("/", 1)[-1]))
        if inst is None:
            inst = SL.instrument("dnu", number, b["title"], decree_kind(b["title"]), [step], body="Poder Ejecutivo",
                                 areas=b.get("areas"), terms=b.get("matched_terms"), tier=b.get("tier"),
                                 refs=["Decreto " + number, b["exp_key"]], procedure=PROCEDURE_DNU)
            out[iid] = inst
        else:
            inst["steps"].append(step)
            inst["refs"].append(b["exp_key"])
            inst["areas"] = sorted(set(inst["areas"]) | {int(a) for a in SL.loads(b.get("areas"))})
        if b.get("proyecto_id"):
            by_pid[b["proyecto_id"]] = iid
    for d in dictamenes:
        iid = by_pid.get(d["proyecto_id"])
        if iid is None:
            iid = "dnu:" + d["proyecto_id"]
            if iid not in out:
                out[iid] = SL.instrument("dnu", d["proyecto_id"], "Decree before the Comisión Bicameral "
                                         "(expediente {0}; not yet in the register)".format(d["proyecto_id"]),
                                         "Decreto (Ley 26.122)", [], body="Poder Ejecutivo",
                                         refs=[d["proyecto_id"]], procedure=PROCEDURE_DNU)
        out[iid]["steps"].append(dictamen_step(d))
    by_number = {k[len("dnu:"):]: k for k in out if "/" in k}
    for b in bills:
        if (b.get("tipo") or "").upper().startswith("RESOLUC") and "26122" in re.sub(r"[.\s]", "", b.get("title") or "") \
                and REJECT.search(b.get("title") or ""):
            for number in decree_numbers(b["title"]):
                iid = by_number.get(number)
                if iid:
                    out[iid]["steps"].append(SL.step("motion", b.get("published"), house=house_of(b["exp_key"]),
                                                     detail="Resolution to reject the decree filed ({0})".format(
                                                         b["exp_key"].split("/", 1)[-1])))
    for v in divisions:
        for number in decree_numbers(v.get("title")):
            iid = by_number.get(number)
            if not iid:
                continue
            carried = (v.get("result") or "").upper().startswith("AFIRMATIV")
            tally = "{0} yes, {1} no, {2} abstaining".format(v.get("ayes"), v.get("noes"), v.get("abstentions"))
            if REJECT.search(v.get("title") or ""):
                kind = "motion" if carried else "motion_failed"
                detail = ("Rejection agreed by the Senate; the decree stands unless the Diputados reject it too"
                          if carried else "Rejection not agreed") + " ({0})".format(tally)
            else:
                kind = "approved" if carried else "motion_failed"
                detail = "{0} ({1})".format("Validity declared" if carried else "Validity not declared", tally)
            out[iid]["steps"].append(SL.step(kind, v.get("date"), house="Senado", detail=detail,
                                             url=v.get("source_url")))
    for r in bo_rows:
        m = re.match(r"\s*Decreto\s+(\d+)/(\d{4})\b", r.get("title") or "", re.I)
        if not m:
            continue
        iid = by_number.get("{0}/{1}".format(int(m.group(1)), m.group(2)))
        if not iid:
            continue
        inst = out[iid]
        inst["steps"].append(SL.step("made", r.get("published"), detail="Boletín Oficial", url=r.get("url")))
        inst["refs"].append(r["doc_id"])
        inst["url"] = inst["url"] or r.get("url")
        inst["areas"] = sorted(set(inst["areas"]) | {int(a) for a in SL.loads(r.get("areas"))})
        inst["matched_terms"] += [t for t in SL.loads(r.get("matched_terms")) if t not in inst["matched_terms"]]
        if r.get("tier") and (inst["tier"] is None or r["tier"] < inst["tier"]):
            inst["tier"] = r["tier"]
    return out


UNJOINED_KEY = "secleg/dnu-unjoined"     # tools/ar_rollcalls.DNU_UNJOINED_KEY


def unjoined_ids(dictamenes, bills):
    """The dictámenes' PROYECTO_IDs no expediente in the register carries."""
    have = {b.get("proyecto_id") for b in bills if b.get("proyecto_id")}
    return sorted({d["proyecto_id"] for d in dictamenes if d["proyecto_id"] not in have})


def record_unjoined(conn, dictamenes, bills, today):
    """Leave the unjoined ids for the AR weekly's next datos.hcdn.gob.ar turn
    (tools/ar_rollcalls.pull_dnu_expedientes), which asks the register for
    those expedientes by id (23 October 2026: Chris, 'Do whatever else is
    possible for parity'). The Senate's open data has no expedientes dataset
    and no PROYECTO_ID, so the join cannot come from it; HCDN is asked only by
    the scheduled monitor (AR4), never here."""
    import json
    have = {r[0] for r in _rows_plain(conn, "SELECT proyecto_id FROM ar_bills WHERE proyecto_id IS NOT NULL")}
    ids = [i for i in unjoined_ids(dictamenes, bills) if i not in have]
    try:
        conn.execute("INSERT OR REPLACE INTO ar_reads (read_key, kind, payload, read_on) VALUES (?,?,?,?)",
                     (UNJOINED_KEY, "secleg", json.dumps({"ids": ids, "dictamenes": len(dictamenes)}), today))
    except Exception:                                       # noqa: BLE001 - a store without ar_reads
        pass


def _rows_plain(conn, sql):
    try:
        return conn.execute(sql).fetchall()
    except Exception:                                       # noqa: BLE001
        return []


def read_dnu(conn, client, today, log):
    import datetime
    gaps = []
    since = (datetime.date.fromisoformat(today) - datetime.timedelta(days=WINDOW_DAYS)).isoformat()
    dictamenes = []
    if client is not None:
        client.set_host_throttle("datos.hcdn.gob.ar", DATOS_THROTTLE_S)
        url = DATOS + "?" + urllib.parse.urlencode({"sql": dictamenes_sql(since)})
        # ONE request, never retried (the docstring): the client's own ladder made
        # it four on 7 November 2026 ("fetch failed after 4 attempt(s)"), on a
        # host that turns a client away after a few.
        held = getattr(client, "max_retries", None)
        try:
            if held is not None:
                client.max_retries = 0
            dictamenes = parse_dictamenes(client.get_json(url, FEED, "hcdn-dictamenes-bicameral"))
        except Exception as exc:                            # noqa: BLE001
            gaps.append("HCDN dictámenes of the Comisión Bicameral unreadable: {0}".format(str(exc)[:140]))
        finally:
            if held is not None:
                client.max_retries = held
    bills = _rows(conn, "SELECT exp_key, origin, tipo, title, published, proyecto_id, areas, matched_terms, tier "
                        "FROM ar_bills WHERE (origin IN ('JGM', 'PE') OR tipo LIKE 'RESOLUC%') AND "
                        "(title LIKE '%DECRETO%' OR title LIKE '%DNU%' OR title LIKE '%decreto%')")
    divisions = _rows(conn, "SELECT title, date, result, ayes, noes, abstentions, source_url FROM ar_divisions "
                            "WHERE title LIKE '%ecreto%' OR title LIKE '%DNU%' OR title LIKE '%ECRETO%'")
    bo_rows = _rows(conn, "SELECT doc_id, title, published, url, areas, matched_terms, tier FROM gov_docs "
                          "WHERE cc='ar' AND source='bo' AND title LIKE 'Decreto %'")
    insts = build(bills, dictamenes, divisions, bo_rows)
    joined = sum(1 for k in insts if "/" in k)
    if dictamenes:
        record_unjoined(conn, dictamenes, bills, today)
    note = ("{0} Bicameral dictamen(es) since {1}; {2} decree(s) from the register, {3} dictamen(es) not yet "
            "joined to one (their expedientes are asked of the register by id on the AR weekly's next "
            "datos.hcdn.gob.ar turn); Senate actas on decrees: {4}; the Diputados' votes are not "
            "collected").format(len(dictamenes), since, joined, len(insts) - joined, len(divisions))
    return SL.got(insts.values(), note=note, gaps=gaps)


SOURCES = (
    SL.gov_docs_source(CC, "Boletín Oficial decretos, decisiones administrativas and "
                           "resoluciones (mirrored from gov docs)",
                       procedure=PROCEDURE),
    SL.Source(code="dnu", name="Decrees under Ley 26.122: the Comisión Bicameral's dictámenes (HCDN open "
                               "data) and the Houses' record", url=DATOS, read=read_dnu,
              procedure=PROCEDURE_DNU, window_days=WINDOW_DAYS),
)
