"""EU committee watch: meetings ahead, and the documents in the pipeline.

    python3 tools/eu_committees.py

The committee-agenda gap, closed sideways (2026-09-02). Per-item agendas
stay unreachable -- eMeeting's agenda route defeated discovery and the
open-data committee-documents endpoint has no OJ work-type -- but two
sources cover what a campaigner actually needs:

1. MEETINGS: eMeeting's backend answers plain HTTP once you know the
   route (found via the SPA's own network traffic):
   /emeeting/plmrep/meeting/events/eventsByMonth?organ=LIBE&year=&month=
   One call per watched committee per month, three months ahead.
2. PIPELINE: draft reports and opinions are where legislation lives for
   MONTHS before plenary -- the deepest forward look there is. The
   committee-documents listing returns id-only stubs, but the identifier
   encodes the committee (LIBE-PR-..., FEMM-AD-...), so stubs are
   filtered free and only watched committees' NEW documents cost a
   detail fetch for the EN title, which the taxonomy then judges.

Watched: LIBE, FEMM, JURI, EMPL, CULT, DROI -- the committees whose
remits carry our areas.

3. AGENDAS, POINT BY POINT (20 October 2026, branch gaps-europe;
   src/eu_cmte_agenda.py has the whole story). eMeeting's agenda route
   (/emeeting/plmrep/OJ/oj?reference=<meetingReference>) returns each
   meeting's points: title, OEIL procedure, rapporteurs, the vote block,
   amendment deadlines. For agendas the meetings of EVERY committee are
   read (26, from eMeeting's organs list; a point on our ground can sit in
   AFCO, as the Rules change on proxy voting in pregnancy did on 10 November
   2026), then each meeting's agenda once a run, within the time budget;
   points are tagged by the taxonomy, and a point on a watched dossier is
   watched. eMeeting lists a meeting only once its draft agenda exists (one
   to three weeks ahead): an empty month is that horizon, not a failure.
   The meetings table keeps the six watched committees as before.

ROBOTS (20 October 2026): the client is now guarded (src/robots_guard.guard):
the EP's Open Data API is a documented API and passes; eMeeting is not
documented, so its robots.txt is asked every run (404 on 20 October: no
rules). Before this the two were fetched with a plain client.

Separation guarantee: writes eu_cmte_meetings / eu_cmte_docs / eu_cmte_agenda only.
ONE WRITER AT A TIME on data/parl-monitor.db.
"""

from __future__ import annotations

import datetime
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import time

from src import db, drain, eu_cmte_agenda as agenda, eulabel, filter as filt
from src.http import FetchError, HttpClient
from src.robots_guard import guard

COMMITTEES = ("LIBE", "FEMM", "JURI", "EMPL", "CULT", "DROI")
EVENTS = ("https://emeeting.europarl.europa.eu/emeeting/plmrep/meeting/"
          "events/eventsByMonth?language=EN&year={0}&month={1}&organ={2}")
DOCS = ("https://data.europarl.europa.eu/api/v2/committee-documents"
        "?year={0}&limit=1000&offset={1}&format=application%2Fld%2Bjson")
DOC = ("https://data.europarl.europa.eu/api/v2/committee-documents/{0}"
       "?format=application%2Fld%2Bjson")
MONTHS_AHEAD = 3
DOC_FETCH_CAP = 300    # 585 watched-committee docs outstanding on 2026-09-03: two runs, not four. 300 x 0.65s = 3.3 min, inside the 30-min job and under the 500/5min API budget shared with the other steps.
THROTTLE_S = 0.65
BUDGET_S = drain.DEFAULT_S   # the clock that the count cap is not (19 Sept 2026)


AGENDA_BUDGET_S = 240     # the agenda sweep stops starting requests after this


def months_ahead(today, n=MONTHS_AHEAD):
    t = datetime.date.fromisoformat(today)
    out, y, mo = [], t.year, t.month
    for _ in range(n):
        out.append((y, mo))
        mo += 1
        if mo == 13:
            y, mo = y + 1, 1
    return out


def watched_refs():
    import yaml
    try:
        with open(os.path.join(ROOT, "config", "eu_watchlist.yaml"), encoding="utf-8") as fh:
            data = yaml.safe_load(fh) or {}
    except OSError:
        return set()
    return {d.get("label") for d in data.get("dossiers") or [] if d.get("label")}


def pull_agendas(conn, client, today, log=print, budget_s=AGENDA_BUDGET_S):
    """Every committee's meetings in the coming months, then each meeting's
    agenda points (src/eu_cmte_agenda.py). Returns (meetings, points,
    on_ground, gaps)."""
    budget = drain.Budget(budget_s)
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    titles = {r[0]: r[1] for r in conn.execute("SELECT label, title FROM eu_dossiers")}
    watched = watched_refs()

    def classify(r):
        text = r["title"] + (" " + titles[r["procedure_ref"]] if r["procedure_ref"] in titles else "")
        res = filt.filter_item(tax, wl, text)
        return res.issue_areas or [], res.matched_terms or [], res.tier

    gaps = 0
    try:
        organs = agenda.committees(client.get_json(agenda.COMMITTEES_URL, "eu-cmte-agenda",
                                                   "organs", archive=False)) or list(agenda.ALL_COMMITTEES)
    except (FetchError, ValueError) as exc:
        log("  [gap] eu-cmte-agenda: committee list unreadable ({0}); the fixed list is used".format(
            str(exc)[:100]))
        organs, gaps = list(agenda.ALL_COMMITTEES), gaps + 1
    meetings = {}
    for cmte in organs:
        for y, mo in months_ahead(today):
            if budget.exhausted():
                log(budget.disclose("committee months", len(meetings)))
                gaps += 1
                break
            try:
                reply = client.get_json(EVENTS.format(y, mo, cmte), "eu-cmte-agenda",
                                        "{0}-{1}-{2}".format(cmte, y, mo), archive=False)
            except (FetchError, ValueError) as exc:
                log("  [gap] eu-cmte-agenda {0} {1}-{2}: {3}".format(cmte, y, mo, str(exc)[:120]))
                gaps += 1
                continue
            for e in reply if isinstance(reply, list) else []:
                ref = e.get("meetingReference")
                st = agenda.brussels(e.get("start"))
                if not ref or not st or st.date().isoformat() < today:
                    continue
                m = meetings.setdefault(ref, {"date": st.date().isoformat(), "joint": e.get("jointOrgans"),
                                              "place": " - ".join(x for x in (e.get("venue"), e.get("roomName"))
                                                                  if x) or None})
                m["date"] = min(m["date"], st.date().isoformat())
    points = ours = 0
    for ref in sorted(meetings, key=lambda r: meetings[r]["date"]):
        if budget.exhausted():
            log(budget.disclose("committee agendas", points))
            gaps += 1
            break
        m = meetings[ref]
        try:
            reply = client.get_json(agenda.agenda_url(ref), "eu-cmte-agenda",
                                    "oj-{0}".format(ref.replace("(", "-").replace(")", "-")), archive=False)
        except (FetchError, ValueError) as exc:
            log("  [gap] eu-cmte-agenda {0}: agenda unreadable: {1}".format(ref, str(exc)[:120]))
            gaps += 1
            continue
        rows = agenda.parse_agenda(reply, ref, date=m["date"], place=m["place"], joint=m["joint"])
        n, o = agenda.store(conn, ref, rows, today, classify=classify, watched=watched)
        points += sum(1 for r in rows if r["kind"] == "item")
        ours += o
    for r in agenda.upcoming(conn, today, limit=12):
        log("  [agenda] " + agenda.line(r)[2:])
    return len(meetings), points, ours, gaps


def pull_meetings(conn, client, today, log=print):
    t = datetime.date.fromisoformat(today)
    months = []
    y, mo = t.year, t.month
    for _ in range(MONTHS_AHEAD):
        months.append((y, mo))
        mo += 1
        if mo == 13:
            y, mo = y + 1, 1
    n = gaps = 0
    for cmte in COMMITTEES:
        for y, mo in months:
            try:
                reply = client.get_json(EVENTS.format(y, mo, cmte),
                                        "eu-committees",
                                        "{0}-{1}-{2}".format(cmte, y, mo),
                                        archive=False)
            except (FetchError, ValueError) as exc:
                log("  [gap] {0} {1}-{2}: {3}".format(cmte, y, mo, exc))
                gaps += 1
                continue
            for e in reply if isinstance(reply, list) else []:
                start = e.get("start")
                date = (datetime.datetime.utcfromtimestamp(start / 1000)
                        .date().isoformat() if start else None)
                conn.execute(
                    "INSERT INTO eu_cmte_meetings (uid, committee, "
                    "reference, date, title, venue, first_seen, last_seen) "
                    "VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(uid) DO UPDATE "
                    "SET date=excluded.date, title=excluded.title, "
                    "last_seen=excluded.last_seen",
                    (e.get("uid"), cmte, e.get("meetingReference"), date,
                     e.get("title"), e.get("venue"), today, today))
                n += 1
            conn.commit()     # per month: never hold the write lock across a request
    conn.commit()
    return n, gaps


def pull_docs(conn, client, today, log=print, budget_s=BUDGET_S, year=None, cap=DOC_FETCH_CAP):
    """`year` (the history backfill's --docs-year, 23 October 2026: Chris,
    "backfill everyone back to 2010"): that year's committee documents, not
    this year's; `cap` the record fetches of the run."""
    budget = drain.Budget(budget_s)
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    known = {r[0] for r in conn.execute("SELECT identifier FROM eu_cmte_docs")}
    stubs, offset, list_gaps = [], 0, 0
    while True:
        try:
            reply = client.get_json(DOCS.format(year or today[:4], offset),
                                    "eu-committees",
                                    "docs-{0}{1}".format("{0}-".format(year) if year else "", offset),
                                    archive=False)
        except (FetchError, ValueError) as exc:
            if offset and isinstance(exc, ValueError):
                # Past the last page the API answers 200 with an empty body,
                # not an empty list (measured 8 December 2026: offset 4000 of
                # a 3,290-document list). Reached only when the list's length
                # is a multiple of 1000, it lost every history year of 24
                # October 2026 ("0 documents, 1 gap"): the end, not a failure.
                break
            log("  [gap] committee-documents: {0}".format(exc))
            if not stubs:
                return 0, 0, 1
            list_gaps = 1           # the pages read so far are still worked
            break
        batch = (reply or {}).get("data") or []
        stubs.extend(batch)
        if len(batch) < 1000:
            break
        offset += 1000
    ours = new = 0
    for s in stubs:
        ident = s.get("identifier") or ""
        cmte = ident.split("-", 1)[0]
        if cmte not in COMMITTEES or ident in known:
            continue
        if new >= cap:
            log("  fetch cap ({0}) reached; the rest drains on later runs "
                "-- disclosed, not silent".format(cap))
            break
        if budget.exhausted():
            log(budget.disclose("document fetches", new))
            break
        new += 1
        time.sleep(THROTTLE_S)
        try:
            det = client.get_json(DOC.format(ident), "eu-committees", ident,
                                  archive=False)
            d = (det.get("data") or [{}])[0]
        except (FetchError, ValueError) as exc:
            log("  [gap] doc {0}: {1}".format(ident, exc))
            continue
        title = eulabel.english(d.get("title_dcterms"))
        if not title:
            continue
        res = filt.filter_item(tax, wl, title)
        areas = res.issue_areas or []
        if areas:
            ours += 1
        conn.execute(
            "INSERT INTO eu_cmte_docs (identifier, committee, work_type, "
            "date, title, areas, matched_terms, tier, first_seen, "
            "last_seen) VALUES (?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(identifier) DO UPDATE SET title=excluded.title, "
            "areas=excluded.areas, last_seen=excluded.last_seen",
            (ident, cmte,
             (d.get("work_type") or "").rsplit("/", 1)[-1],
             d.get("document_date"), title, json.dumps(areas),
             json.dumps(res.matched_terms or []), res.tier, today, today))
        # Commit per document: the drain is paced and runs to --cap record
        # fetches; committing only after it held the write lock across all
        # of them while other backfill plans waited (24 October 2026: Chris, 'fix the Ecuador lock issue now').
        conn.commit()
    conn.commit()
    return new, ours, list_gaps


def main():
    client = guard(HttpClient(raw_dir=os.path.join(ROOT, "data", "raw")), "eu-committees")
    conn = db.init_db(db.connect(os.path.join(ROOT, "data",
                                              "parl-monitor.db")))
    today = datetime.date.today().isoformat()
    if "--docs-year" in sys.argv:
        # The history backfill: one year's documents of the watched
        # committees, nothing else (no meetings or agendas: those look ahead).
        year = int(sys.argv[sys.argv.index("--docs-year") + 1])
        new, ours, dgaps = pull_docs(conn, client, today, year=year, cap=3000,
                                     budget_s=float(sys.argv[sys.argv.index("--budget-seconds") + 1])
                                     if "--budget-seconds" in sys.argv else BUDGET_S)
        print("eu-committees: {0} document(s) of {1} read, {2} on our ground; {3} gap(s).".format(
            new, year, ours, dgaps))
        conn.close()
        return 3 if dgaps else 0
    meetings, mgaps = pull_meetings(conn, client, today)
    new, ours, dgaps = pull_docs(conn, client, today)
    am, ap, ao, agaps = pull_agendas(conn, client, today)
    if agaps:
        db.record_gap(conn, "eu-cmte-agenda", "{0} committee agenda read(s) failed or ran out of time".format(
            agaps), today)
    print("eu-committees: {0} meeting(s) inside {1} months; {2} new "
          "document(s), {3} on our ground; {4} gap(s).".format(
              meetings, MONTHS_AHEAD, new, ours, mgaps + dgaps))
    print("eu-cmte-agenda: {0} meeting(s) with a published agenda across all committees, {1} point(s), "
          "{2} on our ground or watched; {3} gap(s).".format(am, ap, ao, agaps))
    for r in conn.execute("SELECT * FROM eu_cmte_docs WHERE areas != '[]' "
                          "ORDER BY date DESC LIMIT 8").fetchall():
        print("  [{0}] {1} {2} - {3}".format(
            ",".join(str(a) for a in json.loads(r["areas"])),
            r["committee"], r["date"], (r["title"] or "")[:75]))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
