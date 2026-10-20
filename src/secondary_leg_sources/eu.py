"""The European Union: the Commission's delegated acts (Art. 290 TFEU) and
regulatory-procedure-with-scrutiny measures, with the Parliament's and the
Council's objection periods (20 October 2026, branch gaps-europe).

THE GAP. src/secondary_leg.GAPS['eu'] said delegated and implementing acts
were not collected. A delegated act is law the Commission makes under a
power the co-legislators gave it; the Parliament (by an absolute majority)
or the Council may OBJECT within a period the basic act sets, usually two
or three months from transmission, extendable once by the same again. That
period is the EU's analogue of the UK's praying time.

THE SOURCES (every request through src/robots_guard):

  1. The EP's Open Data API (documented, DOCUMENTED_APIS): the procedures of
     type DEA (delegated acts) and RPS (regulatory procedure with scrutiny)
     of this year and last (/api/v2/procedures?process-type=DEA&year=Y),
     the most recent RECENT_DEA and RECENT_RPS by number, and each NEW one's
     record (/api/v2/procedures/<id>): its English title (what the taxonomy
     reads), its referral to a committee, its lead committee. The API answers
     in about three seconds a record, so each procedure is read once and
     kept with its classification in eu_dea_seen (src/db.py); the first run
     reads them over two or three weeks within the budget. 167 DEA and 61
     RPS in 2025; 143 and 40 in 2026 to 20 October.
  2. The Legislative Observatory's procedure file (oeil.secure.europarl.
     europa.eu/oeil/en/procedure-file?reference=2026/2680(DEA); robots.txt
     404, no rules; a web page, so robots.txt is asked every run), read ONLY
     for the procedures on our ground: the Commission's document (C(2026)
     02306), the TRANSMISSION date and the PERIOD as printed ("Initial
     period for examining delegated act 2 month(s)"), extensions ("...
     extended at Parliament's request by 2 month(s)"), early non-objections
     ("Delegated act not objected by Council"), the plenary decision
     (T10-0252/2026) and the stage ("Procedure completed - delegated act
     rejected"). 29 of the 29 most recent DEA files carried a transmission
     date and a period (measured 20 October 2026).

THE DEADLINE IS COUNTED, AND SAYS SO. No source prints the end of the
objection period as a date: the Observatory and the Commission's Register of
delegated acts give the transmission date and the period in MONTHS (the
Register's /deadlines answers {"deadlineRaw": 2.0}). The end is therefore
counted by Regulation 1182/71 (art. 3(2)(c): a period in months ends on the
same date of the last month, or its last day; art. 3(4): a period ending on
a Saturday or Sunday runs to the next working day; the institutions' own
holidays are NOT applied, so the date can be a day early around them),
from the printed transmission date and the printed period plus any printed
extension. This departs from the module's rule that a deadline is a date a
source printed, so every such step's detail says "counted from ... (OEIL);
not printed", and the decision to show it is Chris's (the PR says so).
Spain's and Portugal's decree clocks, which have no published rule at all,
stay uncounted (src/secondary_leg_sources/es.py, pt.py).

STEPS. 'laid' on transmission (House 'European Parliament'; the Council
receives it the same day); 'scrutiny_deadline' for each House that has not
already said it will not object; 'committee' for the referral; 'approved'
for an early non-objection (the House renounces its objection); 'motion'
for a plenary decision on an objection; 'disallowed' only when the
Observatory's stage says the act was rejected (one RPS record, 2026/2838,
prints both a decision and "not objected": the stage decides).

IMPLEMENTING ACTS (comitology, Regulation 182/2011) have no objection period:
the co-legislators' right of scrutiny there is a non-binding resolution at
any time, so there is no deadline to count, and they are not collected (the
comitology register's backend is undocumented and holds no scrutiny dates).
The Register of delegated acts (webgate.ec.europa.eu/regdel) is not read:
its search answers 403 to programs, and what its export adds (a status) the
Observatory already prints. CELLAR (the Publications Office's SPARQL) gives
the Commission's adoption date and OJ publication; not read yet.
"""

from __future__ import annotations

import calendar
import datetime
import html as _html
import json
import os
import re
import time

from src import secondary_leg as SL

CC = "eu"
EP_API = "https://data.europarl.europa.eu/api/v2/procedures"
LIST = EP_API + "?process-type={0}&year={1}&format=application%2Fld%2Bjson&limit=500"
DETAIL = EP_API + "/{0}?format=application%2Fld%2Bjson"
OEIL = "https://oeil.secure.europarl.europa.eu/oeil/en/procedure-file?reference={0}"
FEED = "eu-secleg"
RECENT_DEA = 90          # the newest DEA procedures read each run (an objection period runs at most ~6 months)
RECENT_RPS = 30
EP_HOUSE = "European Parliament"
COUNCIL = "Council"
PROCEDURE = {
    "DEA": "Art. 290 TFEU: the Parliament or the Council may object within the period the basic act "
           "sets (usually 2 or 3 months from transmission, extendable once)",
    "RPS": "Regulatory procedure with scrutiny (Decision 1999/468/EC art. 5a): the Parliament or the "
           "Council may oppose within the period set (3 months unless the basic act says otherwise)",
}


# --- the EP API ---------------------------------------------------------------------

def listed(reply):
    """[(process_id, label, type)] of a /procedures listing."""
    return [(d["process_id"], d.get("label"), d.get("process_type")) for d in (reply or {}).get("data") or []
            if d.get("process_id")]


def newest(rows, n):
    def key(r):
        y, _, num = r[0].partition("-")
        return (int(y) if y.isdigit() else 0, int(num) if num.isdigit() else 0)
    return sorted(rows, key=key, reverse=True)[:n]


def procedure(reply):
    d = ((reply or {}).get("data") or [{}])[0]
    titles = d.get("process_title") or {}
    title = titles.get("en") if isinstance(titles, dict) else None
    events = []
    for e in d.get("consists_of") or []:
        if isinstance(e, dict):
            events.append({"date": e.get("activity_date"),
                           "type": (e.get("had_activity_type") or "").rsplit("/", 1)[-1]})
    lead = [str((p.get("had_participant_organization") or [""])[0]).rsplit("/", 1)[-1]
            for p in d.get("had_participation") or []
            if isinstance(p, dict) and str(p.get("participation_role") or "").endswith("COMMITTEE_LEAD")]
    return {"process_id": d.get("process_id"), "label": d.get("label"),
            "type": (d.get("process_type") or "").rsplit("/", 1)[-1],
            "title": " ".join((title or "").split()), "lead": lead[0] if lead else None,
            "referral": min((e["date"][:10] for e in events if e["type"] == "REFERRAL" and e["date"]),
                            default=None)}


# --- the Observatory ------------------------------------------------------------------

_EVENT = re.compile(r"(\d{2}/\d{2}/\d{4}) (.+?)(?= \d{2}/\d{2}/\d{4} |$)")


def _flat(page):
    t = re.sub(r"<script.*?</script>|<style.*?</style>", " ", page or "", flags=re.S)
    return re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", t)))


def _dmy(s):
    dd, mm, yy = s.split("/")
    return "{0}-{1}-{2}".format(yy, mm, dd)


def oeil(page):
    """The procedure file's key events and stage."""
    t = _flat(page)
    a, b = t.find("Key events Date Event"), t.find("Technical information")
    ke = t[a:b if b > a else len(t)].replace("Key events Date Event Reference Summary", "").strip() if a >= 0 else ""
    tech = t[b:] if b >= 0 else ""
    out = {"doc": None, "transmitted": None, "period": None, "extensions": [], "not_objected": [],
           "decision": None, "stage": None}
    for date, what in _EVENT.findall(ke):
        date, what = _dmy(date), re.sub(r"\s*Summary$", "", what.strip())
        m = re.match(r"Non-legislative basic document published (\S+)", what)
        if m:
            out["doc"] = out["doc"] or m.group(1)
            out["transmitted"] = out["transmitted"] or date
        m = re.match(r"Initial period for examining delegated act (\d+) month", what)
        if m:
            out["period"], out["transmitted"] = int(m.group(1)), date
        m = re.match(r"Initial period for examining delegated act extended at (\w+)'s request by (\d+) month", what)
        if m:
            out["extensions"].append({"date": date, "by": m.group(1), "months": int(m.group(2))})
        m = re.match(r"Delegated act not objected by (Council|Parliament)", what)
        if m:
            out["not_objected"].append({"date": date, "by": m.group(1)})
        m = re.match(r"Decision by Parliament (T\d+-\d+/\d{4})", what)
        if m:
            out["decision"] = {"date": date, "ta": m.group(1)}
    m = re.search(r"Stage reached in procedure (.+?) (?:Committee dossier|Legal basis|$)", tech)
    out["stage"] = m.group(1).strip() if m else None
    return out


def c_number(doc):
    m = re.match(r"C\((\d{4})\)0*(\d+)", doc or "")
    return "C({0}){1}".format(m.group(1), m.group(2)) if m else doc


# --- the count ------------------------------------------------------------------------

def add_months(iso, months):
    d = datetime.date.fromisoformat(iso)
    y, m = divmod(d.month - 1 + months, 12)
    y, m = y + d.year, m + 1
    return datetime.date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def objection_end(o):
    """(ISO date, words) counted from the printed transmission and period, or (None, None)."""
    if not (o.get("transmitted") and o.get("period")):
        return None, None
    ext = sum(e["months"] for e in o["extensions"])
    end = add_months(o["transmitted"], o["period"] + ext)
    while end.weekday() >= 5:                   # Reg. 1182/71 art. 3(4): to the next working day
        end += datetime.timedelta(days=1)
    words = "{0} month(s) from transmission on {1}".format(o["period"], o["transmitted"])
    if ext:
        words += ", extended by {0} month(s) at the {1}'s request".format(
            ext, " and ".join(e["by"] for e in o["extensions"]))
    return end.isoformat(), words + " (OEIL); the end date is counted from that, no source prints it"


def build(ep, o, classified):
    """One instrument (src/secondary_leg.instrument) from the EP record, the
    Observatory's file and the taxonomy's (areas, terms, tier)."""
    ref = ep["label"] or ep["process_id"]
    url = OEIL.format(ref)
    doc = c_number(o.get("doc"))
    st = []
    if o.get("transmitted"):
        st.append(SL.step("laid", o["transmitted"], house=EP_HOUSE,
                          detail="Transmitted to the Parliament and the Council{0}".format(
                              " ({0})".format(doc) if doc else ""), url=url))
    end, words = objection_end(o)
    if end:
        closed = {n["by"] for n in o["not_objected"]}
        for house, who in ((EP_HOUSE, "Parliament"), (COUNCIL, "Council")):
            if who not in closed:
                st.append(SL.step("scrutiny_deadline", end, house=house, detail=words, url=url))
    if ep.get("referral"):
        st.append(SL.step("committee", ep["referral"], house=EP_HOUSE,
                          detail="Referred to {0}".format(ep["lead"] or "committee")))
    for n in o["not_objected"]:
        st.append(SL.step("approved", n["date"], house=EP_HOUSE if n["by"] == "Parliament" else COUNCIL,
                          detail="Delegated act not objected by {0} (early non-objection)".format(n["by"]),
                          url=url))
    if o.get("decision"):
        st.append(SL.step("motion", o["decision"]["date"], house=EP_HOUSE,
                          detail="Objection put to the plenary, {0}".format(o["decision"]["ta"]), url=url))
        if "rejected" in (o.get("stage") or "").lower():
            st.append(SL.step("disallowed", o["decision"]["date"], house=EP_HOUSE,
                              detail="{0}; {1}".format(o["decision"]["ta"], o["stage"]), url=url))
    t = (ep["title"] or "").lower()
    kind = next((v for k, v in (("delegated regulation", "Delegated regulation"),
                                ("delegated directive", "Delegated directive"),
                                ("delegated decision", "Delegated decision")) if k in t),
                "RPS measure" if ep["type"] == "RPS" else "Delegated act")
    areas, terms, tier = classified
    return SL.instrument("ep", ref, ep["title"], kind, st, body="Commission", url=url, areas=areas, terms=terms,
                         tier=tier, refs=[r for r in (doc, ref) if r], procedure=PROCEDURE.get(ep["type"]))


def _classifier():
    from src import filter as filt
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    tax = filt.load_taxonomy(os.path.join(root, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(root, "config", "watchlist.yaml"))

    def classify(text):
        res = filt.filter_item(tax, wl, text)
        return res.issue_areas or [], res.matched_terms or [], res.tier
    return classify


def read_delegated(conn, client, today, log):
    started = time.monotonic()
    year = int(today[:4])
    rows, gaps = [], []
    for ptype, n in (("DEA", RECENT_DEA), ("RPS", RECENT_RPS)):
        got = []
        for y in (year, year - 1):
            try:
                got += listed(client.get_json(LIST.format(ptype, y), FEED, "list-{0}-{1}".format(ptype, y),
                                              archive=False))
            except Exception as exc:                    # noqa: BLE001 - a 204 for an empty year is ValueError
                if y == year:
                    gaps.append("EP API {0} list {1}: {2}".format(ptype, y, str(exc)[:120]))
        rows += newest(got, n)
    try:
        stored = {r[0] for r in conn.execute("SELECT inst_id FROM sec_leg WHERE cc='eu'")}
    except Exception:                                   # noqa: BLE001
        stored = set()
    classify = _classifier()
    try:
        seen = {r[0]: dict(zip(("process_id", "label", "type", "title", "referral", "lead", "areas",
                                "matched_terms", "tier"), r))
                for r in conn.execute("SELECT process_id, label, process_type, title, referral, lead, areas, "
                                      "matched_terms, tier FROM eu_dea_seen")}
    except Exception:                                   # noqa: BLE001 - table absent in an old store
        seen = {}
    out, read_ep, read_oeil, ours = [], 0, 0, 0
    for pid, label, ptype in rows:
        ep = seen.get(pid)
        if ep is None:
            if time.monotonic() - started > SL.SOURCE_SECONDS:
                gaps.append("time budget spent after {0} new procedure(s); the rest next week".format(read_ep))
                break
            try:
                ep = procedure(client.get_json(DETAIL.format(pid), FEED, "proc-" + pid, archive=False))
                read_ep += 1
            except Exception as exc:                    # noqa: BLE001
                gaps.append("EP API procedure {0}: {1}".format(pid, str(exc)[:100]))
                continue
            ep["label"] = ep["label"] or label
            ep["type"] = ep["type"] or ptype
            areas, terms, tier = classify(ep["title"] or "")
            if ep["title"]:                             # a procedure with no title yet is read again next week
                conn.execute(
                    "INSERT OR REPLACE INTO eu_dea_seen (process_id, label, process_type, title, referral, lead, "
                    "areas, matched_terms, tier, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    (pid, ep["label"], ep["type"], ep["title"], ep["referral"], ep["lead"], json.dumps(areas),
                     json.dumps(terms, ensure_ascii=False), tier, today, today))
                conn.commit()
            classified = (areas, terms, tier)
        else:
            classified = (json.loads(ep["areas"] or "[]"), json.loads(ep["matched_terms"] or "[]"), ep["tier"])
        if not (classified[0] or "ep:" + (ep["label"] or "") in stored):
            continue
        ours += 1
        if time.monotonic() - started > SL.SOURCE_SECONDS:
            gaps.append("time budget spent before the Observatory file of {0}".format(ep["label"]))
            break
        try:
            o = oeil(client.get_text(OEIL.format(ep["label"]), FEED, "oeil-" + pid, archive=False))
            read_oeil += 1
        except Exception as exc:                        # noqa: BLE001
            if "404" in str(exc):                       # too new for the Observatory: the EP record alone
                o = oeil("")
            else:
                gaps.append("Legislative Observatory {0}: {1}".format(ep["label"], str(exc)[:100]))
                continue
        out.append(build(ep, o, classified))
    return SL.got(out, gaps=gaps, note="{0} recent DEA/RPS procedure(s), {1} new read from the EP API, {2} on our "
                                       "ground, {3} Observatory file(s) read".format(len(rows), read_ep, ours, read_oeil))


SOURCES = (
    SL.Source(code="dea", name="Delegated acts and RPS measures: the EP's procedures and the Legislative "
                               "Observatory's transmission dates and objection periods",
              url=EP_API, read=read_delegated, procedure=PROCEDURE["DEA"]),
)
