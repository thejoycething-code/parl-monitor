"""The European Parliament's committee agendas, point by point (20 October 2026).

THE GAP. tools/eu_committees.py has read each watched committee's meetings
from eMeeting since 2 September 2026 (eventsByMonth: a date, a room, a
reference such as 'LIBE(2026)1019_1'), but not what a meeting takes: the
agenda's points were "unreachable" and the EU edition printed "Meetings
ahead: LIBE 19 Oct" and nothing more. After 19 October the meetings list
itself came back empty, which looked like a break.

WHAT WAS FOUND (branch gaps-europe, every request through src/robots_guard):

  * The EP's documented Open Data API (data.europarl.europa.eu/api/v2) still
    carries no committee meetings or agendas: /meetings holds plenary
    sittings only (54 rows for 2026, all PLENARY_SITTING), and neither the
    /events activity types nor the /documents and /committee-documents work
    types name a committee agenda (checked against the API's own OpenAPI
    enums, 20 October 2026).
  * eMeeting, the Parliament's committee meetings service, has an AGENDA
    route beside the meetings route the collector already reads:
        /emeeting/plmrep/OJ/oj?language=en&reference=<meetingReference>&securedContext=false
    plain JSON, one object per meeting with its points: title, number, type
    (SITT a session slot, HEAD a heading such as "*** Electronic vote ***",
    SEPA a separator, CMPR chair's announcements, DTMT next meetings), the
    procedure (OEIL reference, packed with tabs: "\\t2026/0191(NLE)\\t13403/
    2026 - C10-0257/2026\\tCOM(2026)0356"), the document sets with their
    rapporteurs and opinion-givers (MEP ids), amendment deadlines, time and
    room. emeeting.europarl.europa.eu answers 404 for robots.txt (no rules),
    so it is allowed; it is NOT a documented API, so it stays behind the
    guard and robots.txt is asked every run. The route was found in the
    service's own JavaScript (AGENDA="OJ/oj"), so it may move when the
    service is redeployed: a failed read is a [gap] line, never a silent zero.
  * THE HORIZON is the source's, not ours: eMeeting lists a meeting only
    once its draft agenda exists, one to three weeks ahead (the furthest on
    20 October was AFCO's of 10 November). "Nothing after 19 October" was
    that horizon plus a plenary week (19-22 October), not a broken route.
    No source gives a committee's points four to eight weeks ahead.
  * www.europarl.europa.eu (the committee pages, the doceo agenda files, the
    meetdocs PDFs eMeeting links to) answers an AWS WAF bot challenge to
    programs, robots.txt included: off limits, linked for people only.
  * The COUNCIL: consilium.europa.eu and register.consilium.europa.eu answer
    a Cloudflare challenge (403, cf-mitigated) and data.consilium.europa.eu
    is a placeholder with no SPARQL; data.europa.eu's search API is
    disallowed by its robots.txt. No legitimate route to Council agendas:
    a gap, recorded in docs/eu-monitor-spec.md.

THE TABLE, eu_cmte_agenda (src/db.py), one row per agenda point of a
meeting, keyed (meeting_ref, item_key): the committee (the reference's own
prefix, so a joint meeting 'CJ03(2026)1019_1' is CJ03 with its committees
in `joint`), date and time (Brussels), title, the OEIL procedure, its type,
rapporteurs, whether it sits in the vote block, deadlines, and the
taxonomy's areas over the title (and the procedure's dossier title where
the store has it). A point whose procedure is a watched dossier
(config/eu_watchlist.yaml) is watched whatever its words. Procedural points
(adoption of the agenda, chair's announcements, next meetings) are kept
with kind 'procedural' and never shown.

Pure functions here; the fetching is tools/eu_committees.py.
"""

from __future__ import annotations

import datetime
import json
import re
from urllib.parse import quote

BASE = "https://emeeting.europarl.europa.eu/emeeting/plmrep/"
AGENDA = BASE + "OJ/oj?language=en&reference={0}&securedContext=false"
COMMITTEES_URL = BASE + "organs/committees?language=EN"
# The 26 standing and special committees eMeeting listed on 20 October 2026;
# the organs route refreshes it each run, this is the fallback.
ALL_COMMITTEES = ("AFCO", "AFET", "AGRI", "BUDG", "CONT", "CULT", "DEVE", "DROI", "ECON", "EMPL",
                  "ENVI", "EUDS", "FEMM", "FISC", "HOUS", "IMCO", "INTA", "ITRE", "JURI", "LIBE",
                  "PECH", "PETI", "REGI", "SANT", "SEDE", "TRAN")
PROC_RE = re.compile(r"\b(\d{4}/\d{4}[A-Z]?\([A-Z]{3}\))")
ROLES = {"RAP": "rapporteur", "ROP": "rapporteur for the opinion", "OPI": "opinion",
         "DRA": "draftsperson"}
PROCEDURAL = ("adoption of agenda", "adoption of the agenda", "adoption of minutes",
              "approval of minutes", "any other business", "chair's announcements",
              "chairs announcements", "date of next meeting", "next meetings")


def agenda_url(meeting_ref):
    return AGENDA.format(quote(meeting_ref, safe="()_"))


def brussels(ms):
    """Epoch milliseconds -> naive Brussels wall-clock datetime (the EU's
    summer-time rule: last Sunday of March to last Sunday of October, 01:00
    UTC), with no zoneinfo dependency."""
    if ms is None:
        return None
    utc = datetime.datetime.utcfromtimestamp(ms / 1000.0)

    def last_sunday(y, m):
        d = datetime.datetime(y, m, 31)
        return d - datetime.timedelta(days=(d.weekday() + 1) % 7)
    start = last_sunday(utc.year, 3).replace(hour=1)
    end = last_sunday(utc.year, 10).replace(hour=1)
    return utc + datetime.timedelta(hours=2 if start <= utc < end else 1)


def committees(reply):
    """Committee codes from the organs route (list of dicts with a code)."""
    out = []
    for o in reply if isinstance(reply, list) else []:
        code = (o.get("code") or o.get("acronym") or o.get("organCode") or "") if isinstance(o, dict) else ""
        code = str(code).strip().upper()
        if re.fullmatch(r"[A-Z]{4}", code) and code not in out:
            out.append(code)
    return out


def _actors(item):
    names = []
    for ds in item.get("documentSets") or []:
        for a in ds.get("actors") or []:
            n = (a.get("name") or "").strip()
            if ":" in n:
                n = n.split(":", 1)[1]
            n = " ".join(n.split())
            if n:
                names.append({"name": n, "role": ROLES.get(ds.get("type"), ds.get("type")),
                              "mep_id": a.get("codictPersonId")})
    return names


def parse_agenda(reply, meeting_ref, date=None, place=None, joint=None):
    """One meeting's OJ/oj reply (parsed JSON) -> agenda points, in order:
    {item_key, item_no, date, time, committee, joint, title, procedure_ref,
    procedure_type, other_refs, rapporteurs, vote, deadlines, heading, kind,
    url}. Session slots and headings are read for the time and the vote
    block, not returned."""
    if not isinstance(reply, dict):
        return []
    rows = []
    s_time, s_date = None, date
    in_vote, heading = False, None
    body = meeting_ref.split("(", 1)[0]
    for n, it in enumerate(reply.get("items") or []):
        typ = (it.get("type") or {}).get("code")
        st = brussels(it.get("start"))
        title = " ".join((it.get("title") or "").split())
        low = title.lower()
        if typ in ("HEAD", "SEPA") and it.get("number") is None:
            if "end of" in low and "vot" in low:
                in_vote = False
            elif "vote" in low or "voting" in low:
                in_vote = True
            elif typ == "SEPA":
                heading = None
            else:
                heading = title or None
            continue
        if typ == "SITT":
            heading = None
            if st:
                s_time, s_date = st.strftime("%H:%M"), st.date().isoformat()
            continue
        if not title:
            continue
        proc = it.get("procedure") or {}
        raw_ref = proc.get("reference") if isinstance(proc, dict) else str(proc)
        m = PROC_RE.search(raw_ref or "")
        proc_ref = m.group(1) if m else None
        other = [x.strip() for x in (raw_ref or "").split("\t") if x.strip() and x.strip() != proc_ref]
        procedural = (it.get("number") is None or typ in ("CMPR", "DTMT")
                      or low.strip(" .") in PROCEDURAL)
        rows.append({
            "item_key": str(it.get("uid") or "{0}#{1}".format(meeting_ref, n)),
            "item_no": None if it.get("number") is None else str(it.get("number")),
            "date": st.date().isoformat() if st else s_date,
            "time": st.strftime("%H:%M") if st else s_time,
            "committee": body,
            "joint": [j for j in (joint or reply.get("jointOrgans") or []) if j] or None,
            "title": title,
            "procedure_ref": proc_ref,
            "procedure_type": proc.get("subTypeDescription") if isinstance(proc, dict) else None,
            "other_refs": other,
            "rapporteurs": _actors(it),
            "vote": bool(in_vote and not procedural),
            "deadlines": [a.get("description") for a in it.get("activities") or [] if a.get("description")],
            "heading": heading,
            "kind": "procedural" if procedural else "item",
            "place": place,
            "url": agenda_url(meeting_ref),
        })
    return rows


def store(conn, meeting_ref, rows, today, classify=None, watched=()):
    """Upsert one meeting's points; points no longer on the agenda are
    marked dropped (last_seen stays). `classify(text) -> (areas, terms, tier)`;
    `watched`: OEIL references of watched dossiers. Returns (stored, on_ground)."""
    keys, ours = [], 0
    for r in rows:
        areas, terms, tier = ([], [], None)
        if classify and r["kind"] == "item":
            areas, terms, tier = classify(r)
        w = bool(r["procedure_ref"] and r["procedure_ref"] in watched)
        if areas or w:
            ours += 1
        keys.append(r["item_key"])
        conn.execute(
            "INSERT INTO eu_cmte_agenda (meeting_ref, item_key, item_no, committee, joint_organs, date, "
            "time, title, procedure_ref, procedure_type, rapporteurs, vote, deadlines, heading, kind, "
            "areas, matched_terms, tier, watched, url, dropped, first_seen, last_seen) VALUES "
            "(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,0,?,?) ON CONFLICT(meeting_ref, item_key) DO UPDATE "
            "SET item_no=excluded.item_no, date=excluded.date, time=excluded.time, title=excluded.title, "
            "procedure_ref=excluded.procedure_ref, procedure_type=excluded.procedure_type, "
            "rapporteurs=excluded.rapporteurs, vote=excluded.vote, deadlines=excluded.deadlines, "
            "heading=excluded.heading, kind=excluded.kind, areas=excluded.areas, "
            "matched_terms=excluded.matched_terms, tier=excluded.tier, watched=excluded.watched, "
            "url=excluded.url, dropped=0, last_seen=excluded.last_seen",
            (meeting_ref, r["item_key"], r["item_no"], r["committee"], json.dumps(r["joint"] or []),
             r["date"], r["time"], r["title"], r["procedure_ref"], r["procedure_type"],
             json.dumps(r["rapporteurs"], ensure_ascii=False), 1 if r["vote"] else 0,
             json.dumps(r["deadlines"], ensure_ascii=False), r["heading"], r["kind"],
             json.dumps(areas), json.dumps(terms, ensure_ascii=False), tier, 1 if w else 0, r["url"],
             today, today))
    if keys:
        conn.execute("UPDATE eu_cmte_agenda SET dropped=1 WHERE meeting_ref=? AND item_key NOT IN ({0})"
                     .format(",".join("?" * len(keys))), [meeting_ref] + keys)
    conn.commit()
    return len(rows), ours


def upcoming(conn, today, until=None, limit=20):
    """Points on our ground or watched, from `today` (to `until`), soonest first."""
    try:
        rows = conn.execute(
            "SELECT * FROM eu_cmte_agenda WHERE kind='item' AND dropped=0 AND date >= ? AND date <= ? "
            "AND (areas != '[]' OR watched = 1) ORDER BY date, time, committee, item_no LIMIT ?",
            (today, until or "9999-12-31", limit)).fetchall()
    except Exception:                                   # noqa: BLE001 - table absent in an old store
        return []
    return [dict(r) for r in rows]


def line(r, names=None):
    """'- **Tue 10 Nov 17:00** AFCO (vote) - <title> [2026/2105(REG); rapporteur X] - areas'."""
    names = names or {}
    try:
        day = datetime.date.fromisoformat(r["date"]).strftime("%a %d %b").replace(" 0", " ")
    except (TypeError, ValueError):
        day = r["date"] or "?"
    raps = [a.get("name") for a in json.loads(r.get("rapporteurs") or "[]")
            if a.get("role") in ("rapporteur", "rapporteur for the opinion", "draftsperson")]
    bits = [b for b in (r.get("procedure_ref"), "rapporteur " + ", ".join(raps) if raps else None) if b]
    areas = ", ".join(names.get(a, str(a)) for a in json.loads(r.get("areas") or "[]"))
    return "- **{0}{1}** {2}{3} - {4}{5}{6}".format(
        day, " " + r["time"] if r.get("time") else "", r["committee"], " (vote)" if r.get("vote") else "",
        (r["title"] or "").replace("|", "/"), " [{0}]".format("; ".join(bits)) if bits else "",
        " - " + areas if areas else (" - watched dossier" if r.get("watched") else ""))
