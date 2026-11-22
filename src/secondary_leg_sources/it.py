"""Italy: the Gazzetta Ufficiale's decrees and ministerial acts, and the
government's draft decrees before the committees of both Houses (19 and 20
October 2026).

DECREES (source 'gd'). Mirrored from gov_docs (src/secondary_leg.from_gov_docs):
nothing is fetched, and the gov docs step runs first in the weekly job.
Government and ministerial decrees, DPCM and deliberations from the
Gazzetta Ufficiale's Serie Generale (gov_docs 'gu') are 'registered' on
their Gazzetta date. A decreto legislativo or decreto-legge is filed as a
'law' by gov_docs (it has the force of law) and is not here. A draft and its
made regulation are one instrument only when their titles match exactly
(src/secondary_leg.norm_title).

ATTI DEL GOVERNO (source 'ag', 20 October 2026). Draft decreti legislativi,
government regolamenti and many ministerial decrees (funding allocations,
transfers of military equipment) go to the competent committees of both
Houses for an opinion before they are made: "atti del Governo sottoposti a
parere parlamentare", numbered in one series for both Houses ('Atto del
Governo n. 440'). The opinion is not binding, but the government may not
adopt the decree before the deadline passes, and the deadline is the
scrutiny date that matters. Read:

  * THE CAMERA'S LIST, www.camera.it/leg19/142 (robots.txt: 'User-agent: *'
    with no Disallow; asked through src/robots_guard every run). ONE page
    (1.3 MB; on 20 October 2026, 449 atti and 146 proposte di nomina of the
    19th legislature) carries, for every atto, its title, its natura
    (decreto_legislativo, regolamento, altro), the iter phase, and each
    assignment: the committee, the date assigned, the deadline ("con
    termine al 8 novembre 2026"), the Rule it was assigned under, and the
    opinion given with its date ("favorevole con osservazioni - 23
    settembre 2026"). Proposte di nomina (appointments) are not
    instruments and are left out.
  * EACH ATTO'S SCHEDA on the Camera's site
    (documenti.camera.it/apps/commonServices/getDocumento.ashx?...&atto=N,
    redirected to www.camera.it/leg19/682; both hosts' robots.txt allow it,
    every hop asked), read only for atti on our ground in the window, at
    most READ_CAP a run and never again once the final decree is recorded:
    the date the government transmitted it ("Data trasmissione") and, once
    made, the final decree with its Gazzetta ("Decreto Legislativo n.
    169/2025 pubblicato nella Gazzetta Ufficiale n. 268 del 18 novembre
    2025").
  * THE SENATO'S OPEN DATA, dati.senato.it/sparql (a documented SPARQL
    endpoint, exempt from the robots.txt read: src/robots_guard
    DOCUMENTED_APIS): every "Atto del Governo sottoposto a parere
    parlamentare" presented in the window, with its number, its date of
    presentation to the Senate and its state ('da assegnare', 'assegnato').
    The Senate's open data does NOT carry an atto's committees, deadline or
    opinion (osr:Assegnazione hangs off bills only; probed 20 October
    2026), so the Senate contributes a 'laid' step only. When the endpoint
    refuses us (it answered 403 to every query from the laptop on the
    afternoon of 20 October 2026, after answering all morning) that is a
    gap and the Camera's record stands. 21 October 2026: the refusal is
    CloudFront refusing our address on every path of dati.senato.it and
    www.senato.it (tools/it_rollcalls.py says how it was measured); the
    query stays ONE request a run, never retried on a 403, and its gap line
    is one short line (senato_gap). Openpolis, the alternative the votes
    use, carries decreti-legge and implementing decrees but not the atti
    del Governo, so there is no second source for this step.
    22 October 2026 (Chris, 'Action 1'): the Senate's webmaster replied
    that our address was never blocked (their bot control had refused many
    connections from Google's subnets in that window; keep the rate low).
    The query is asked again every run as before, and not at all once
    another step of the job has met a refusal (src/http's breaker, closed
    by tools/it_rollcalls.SenatoGate at the first refusal).

The Camera's own SPARQL endpoint (dati.camera.it) was probed first: its
ocd:richiestaParere records are committee opinions on BILLS in sede
consultiva (4,964 in the 19th legislature), and its atti del Governo stop
with the 15th legislature, so it is not used.

STEPS of an atto, keyed 'ag:<number>' ('ag:137-bis' for a stralcio):

    laid               House 'Camera': the transmission date from the scheda,
                       else the earliest assignment date; House 'Senato':
                       the Senate's date of presentation
    scrutiny_deadline  House 'Camera': each primary assignment's deadline,
                       the committee (or joint committees) and the Rule in
                       the detail. The Bilancio committee's 'rilievi' and the
                       EU committee's check have their own, earlier or equal,
                       deadlines: not countdown rows; their opinions are
                       committee steps
    committee          House 'Camera': the opinions given on one day, each
                       committee's in the source's words ('VII Cultura:
                       favorevole con osservazioni'); "Parere non espresso"
                       (the deadline passed with none) is recorded the same way
    final, registered  the final decree on its Gazzetta date, its number in
                       the detail; a gov_docs 'gu' row with that number, when
                       the Gazzetta reader holds one, joins the refs

The countdown words for an Italian scrutiny deadline are "opinion period
closes" (src/secondary_leg.SCRUTINY_WORDS). A withdrawn atto ('Ritirato')
keeps its steps; the phase is in its kind.

ON OUR GROUND is gov_docs's own classification (the country's taxonomies
over the title, src/gov_docs.classify) and src/secondary_leg.on_ground, as
for every other instrument; area 11 alone never counts.
"""

from __future__ import annotations

import datetime
import html as htmlmod
import json
import re
import time
import urllib.parse

from src import secondary_leg as SL

CC = "it"
PROCEDURE = ("Opinion of the competent committees of both Houses on draft decreti legislativi, "
             "regolamenti and ministerial decrees (atti del Governo), by a deadline set on assignment")
PROCEDURE_GD = None
LEGISLATURE = 19
CAMERA_LIST = "https://www.camera.it/leg19/142"
SCHEDA = ("https://documenti.camera.it/apps/commonServices/getDocumento.ashx?idLegislatura={0}"
          "&sezione=lavori&tipoDoc=attoGoverno&tipoAtto=atto&atto={1}")
SENATO_SPARQL = "https://dati.senato.it/sparql"
FEED = "it-secleg"
# camera.it answers "format json not implemented yet" to the client's default
# Accept, which puts JSON first (src/http.HttpClient.get_text).
HTML = {"Accept": "text/html"}
READ_CAP = 15            # schede a run (the Camera asks no crawl delay; the client's throttle holds)

SENATO_QUERY = (
    "SELECT ?doc ?numero ?titolo ?data ?stato ?testo WHERE {{ "
    "?doc <http://dati.senato.it/osr/tipoDoc> ?t ; <http://dati.senato.it/osr/legislatura> {0} ; "
    "<http://dati.senato.it/osr/numeroDoc> ?numero ; <http://dati.senato.it/osr/titolo> ?titolo ; "
    "<http://dati.senato.it/osr/dataPresentazione> ?data ; <http://dati.senato.it/osr/statoDoc> ?stato . "
    "OPTIONAL {{ ?doc <http://dati.senato.it/osr/URLTesto> ?testo }} "
    "FILTER(STR(?t) = \"Atto del Governo sottoposto a parere parlamentare\" && STR(?data) >= \"{1}\") }}")

NATURA = {"decreto_legislativo": "Schema di decreto legislativo (atto del Governo)",
          "regolamento": "Schema di regolamento (atto del Governo)",
          "altro": "Atto del Governo"}
ASSIGNMENT_KINDS = {"Primaria": "primary", "DeliberazioneRilievi": "rilievi", "UE": "EU",
                    "altro": "other"}
KIND_WORDS = {"rilievi": "budget rilievi", "EU": "EU compatibility", "other": "other"}


def _text(fragment):
    return SL.one_line(htmlmod.unescape(re.sub(r"<[^>]+>", " ", fragment or "")))


def _date(words):
    from src import gov_docs as G
    return G.long_date(words)


_ITEM = re.compile(r'<li tipo="(atto|nomina)" id="(?:atto|nomina)_([^"]+)"')
_ASSIGN = re.compile(r'<li class="assegnazione_([A-Za-z]+)">(.*?)(?=<li class="assegnazione_|</ul></div>)', re.S)
_COMM = re.compile(r'<div class="commissione">(.*?)</div>\s*(?:<div class="pareriEspressi">(.*?)</div>)?', re.S)


def parse_list(page):
    """[atto dict] from the Camera's list page (proposte di nomina left out).
    Each: number, title, natura, phase, assignments [{kind, committee,
    assigned, deadline, rule, opinion, opinion_date}]."""
    out = []
    page = page or ""
    marks = list(_ITEM.finditer(page))
    for k, m in enumerate(marks):
        if m.group(1) != "atto":
            continue
        end = marks[k + 1].start() if k + 1 < len(marks) else len(page)
        block = page[m.start():end]
        title = re.search(r'<div class="titolo">(.*?)</div>', block, re.S)
        phase = re.search(r'Fase Iter:</span><span>(.*?)</span>', block, re.S)
        natura = re.search(r'natura:\s*"([a-z_]+)"', block)
        assignments = []
        for kind, chunk in _ASSIGN.findall(block):
            for comm, parere in _COMM.findall(chunk):
                name = re.search(r'<span class="nomeCommissione">(.*?)</span>', comm, re.S)
                assigned = re.search(r'<span class="dataAssegnazione">(.*?)</span>', comm, re.S)
                deadline = re.search(r'<span class="dataTermine">(.*?)</span>', comm, re.S)
                rule = re.search(r'<span class="articolo">(.*?)</span>', comm, re.S)
                opinion, opinion_date = None, None
                if parere:
                    o = re.search(r'<span class="(?:favorevole|parere|contrario)[^"]*">(.*?)</span>', parere, re.S)
                    d = re.search(r'<span class="dataParere">(.*?)</span>', parere, re.S)
                    opinion = _text(o.group(1)) if o else (_text(parere).split(" - ")[0] or None)
                    opinion_date = _date(_text(d.group(1))) if d else None
                assignments.append({
                    "kind": ASSIGNMENT_KINDS.get(kind, kind), "committee": _text(name.group(1)) if name else "",
                    "assigned": _date(_text(assigned.group(1))) if assigned else None,
                    "deadline": _date(_text(deadline.group(1))) if deadline else None,
                    "rule": _text(rule.group(1)) if rule else None,
                    "opinion": opinion, "opinion_date": opinion_date})
        out.append({"number": m.group(2),
                    "title": re.sub(r"\s*\(\d+(?:-[a-z]+)?\)\s*$", "", _text(title.group(1)) if title else ""),
                    "natura": natura.group(1) if natura else None,
                    "phase": _text(phase.group(1)) if phase else None, "assignments": assignments})
    return out


def parse_scheda(page):
    """{'transmitted', 'announced', 'final', 'final_number', 'final_date',
    'final_url'} from an atto's scheda (None where not printed)."""
    page = page or ""
    out = {"transmitted": None, "announced": None, "final": None, "final_number": None,
           "final_date": None, "final_url": None}
    t = re.search(r'Data trasmissione:</span>\s*([^<]+)', page)
    if t:
        out["transmitted"] = _date(t.group(1))
    a = re.search(r"Annunciato all'Assemblea in data:</span>\s*([^<]+)", page)
    if a:
        out["announced"] = _date(a.group(1))
    f = re.search(r'<div class="decretoLegislativo[^"]*">(.*?)</div>', page, re.S)
    if f:
        link = re.search(r'href="([^"]+)"', f.group(1))
        words = _text(f.group(1))
        name = re.match(r"(.*?n\.\s*(\d+)/(\d{4}))", words)
        gu = re.search(r"Gazzetta Ufficiale n\.\s*(\d+) del (\d{1,2} \w+ \d{4})", words)
        out["final"] = (name.group(1) if name else words)[:120] + (
            ", Gazzetta Ufficiale n. {0}".format(gu.group(1)) if gu else "")
        out["final_number"] = (int(name.group(2)), int(name.group(3))) if name else None
        out["final_date"] = _date(gu.group(2)) if gu else None
        out["final_url"] = htmlmod.unescape(link.group(1)) if link else None
    return out


def parse_senato(rows):
    """{number: {'date', 'state', 'url'}} from the Senate's SPARQL rows."""
    out = {}
    for r in rows:
        n = str(r.get("numero") or "").strip().lower().replace(" ", "-")
        if n:
            out[n] = {"date": SL.iso(r.get("data")), "state": r.get("stato"), "url": r.get("testo")}
    return out


def scheda_url(number):
    return SCHEDA.format(LEGISLATURE, number)


def gu_ref(conn, scheda):
    """The gov_docs 'gu' id of the final decree, when the Gazzetta reader
    holds it: a title naming the same number in the same year."""
    if conn is None or not scheda or not scheda.get("final_number"):
        return None
    n, year = scheda["final_number"]
    try:
        rows = conn.execute("SELECT doc_id, title, published FROM gov_docs WHERE cc='it' AND source='gu' "
                            "AND published LIKE ?", ("{0}-%".format(year),)).fetchall()
    except Exception:                                       # noqa: BLE001
        return None
    for doc_id, title, _published in rows:
        if re.search(r"\b{0}\b.*\bn\.\s*{1}\b".format(year, n), title or "", re.I):
            return doc_id
    return None


def build(atto, scheda=None, senato=None, classified=None, gu=None):
    """One instrument from the list's atto, its scheda (or None) and the
    Senate's row (or None). `classified` is (areas, terms, tier, watch_keys)."""
    url = scheda_url(atto["number"])
    steps = []
    primary = [a for a in atto["assignments"] if a["kind"] == "primary"]
    laid = (scheda or {}).get("transmitted") or min(
        (a["assigned"] for a in atto["assignments"] if a["assigned"]), default=None)
    if laid:
        names = "; ".join(a["committee"] for a in primary)
        steps.append(SL.step("laid", laid, house="Camera", url=url, detail=(
            "Transmitted to Parliament" if (scheda or {}).get("transmitted") else "Assigned")
            + (" (assigned to {0})".format(names) if names else "")))
    by_deadline = {}
    for a in primary:
        if a["deadline"]:
            by_deadline.setdefault(a["deadline"], []).append(a)
    for date, group in sorted(by_deadline.items()):
        steps.append(SL.step("scrutiny_deadline", date, house="Camera", url=url, detail="Opinion due from "
                             + "; ".join(a["committee"] + (" ({0})".format(a["rule"]) if a["rule"] else "")
                                         for a in group)))
    by_opinion = {}
    for a in atto["assignments"]:
        if a["opinion"] and a["opinion_date"]:
            by_opinion.setdefault(a["opinion_date"], []).append(a)
    for date, group in sorted(by_opinion.items()):
        steps.append(SL.step("committee", date, house="Camera", url=url, detail="; ".join(
            "{0}{1}: {2}".format(a["committee"], "" if a["kind"] == "primary" else
                                 " ({0})".format(KIND_WORDS.get(a["kind"], a["kind"])), a["opinion"])
            for a in group)))
    if senato and senato.get("date"):
        steps.append(SL.step("laid", senato["date"], house="Senato", url=senato.get("url"),
                             detail="Presented to the Senate ({0})".format(senato.get("state") or "state not given")))
    if scheda and scheda.get("final") and scheda.get("final_date"):
        for kind in ("final", "registered"):
            steps.append(SL.step(kind, scheda["final_date"], detail=scheda["final"],
                                 url=scheda.get("final_url") or url))
    areas, terms, tier, watch = classified or ((), (), None, ())
    kind = NATURA.get(atto["natura"] or "", "Atto del Governo")
    if atto.get("phase"):
        kind += ", " + atto["phase"].lower()
    refs = ["AG {0}".format(atto["number"])]
    if scheda and scheda.get("final"):
        refs.append(scheda["final"].split(",")[0])
    if gu:
        refs.append(gu)
    return SL.instrument("ag", atto["number"], atto["title"], kind, steps, body="Governo", url=url,
                         areas=areas, terms=terms, tier=tier, watch_keys=watch, refs=refs,
                         procedure=PROCEDURE)


def classify(atto, taxes, wl):
    from src import gov_docs as G
    e = G.classify({"title": atto["title"], "summary": "", "doc_id": "ag:" + atto["number"],
                    "refs": ["AG " + atto["number"]]}, taxes, wl)
    return e["areas"], e["matched_terms"], e["tier"], e["watch_keys"]


def _sparql_rows(client, query):
    url = SENATO_SPARQL + "?" + urllib.parse.urlencode(
        {"query": query, "format": "application/sparql-results+json"})
    raw = client.get_bytes(url, FEED, "senato-atti-governo")
    data = json.loads(raw.decode("utf-8"), strict=False)
    return [{k: v.get("value") for k, v in b.items()} for b in (data.get("results") or {}).get("bindings") or []]


def senato_gap(exc):
    """ONE short gap line for the Senate's query (21 October 2026). The query
    is a single request a run and a refusal (403) is never retried
    (src/http.py), so a refusing Senate costs one request; the line now says
    the status instead of 140 characters of the query string."""
    hit = re.search(r"HTTP Error (\d{3})[^)]*", str(exc))
    why = hit.group(0) if hit else str(exc)[-140:]
    return ("Senato open data (atti del Governo) unreadable: dati.senato.it answered {0}; "
            "the Camera's record stands, no Senate 'laid' step this run".format(why))


def _final_known(conn, inst_id):
    """The refs already stored for an atto whose final decree is recorded
    (its scheda is not read again), else None."""
    try:
        if conn.execute("SELECT 1 FROM sec_leg_steps WHERE cc=? AND inst_id=? AND step='final'",
                        (CC, inst_id)).fetchone() is None:
            return None
        row = conn.execute("SELECT refs FROM sec_leg WHERE cc=? AND inst_id=?", (CC, inst_id)).fetchone()
        return SL.loads(row[0]) if row else []
    except Exception:                                       # noqa: BLE001
        return None


def read_atti(conn, client, today, log, taxes=None, wl=None):
    from src import gov_docs as G
    gaps = []
    try:
        page = client.get_text(CAMERA_LIST, FEED, "camera-atti-governo", headers=HTML)
    except Exception as exc:                                # noqa: BLE001
        return SL.got([], gaps=["Camera list of atti del Governo unreadable: {0}".format(str(exc)[:160])])
    atti = parse_list(page)
    if not atti:
        return SL.got([], gaps=["Camera list of atti del Governo: no atto parsed (has the page changed?)"])
    taxes = taxes if taxes is not None else G.taxonomies(CC)
    wl = wl if wl is not None else G.watchlist(CC)
    start = (datetime.date.fromisoformat(today) - datetime.timedelta(days=SL.WINDOW_DAYS)).isoformat()
    senato = {}
    try:
        senato = parse_senato(_sparql_rows(client, SENATO_QUERY.format(LEGISLATURE, start)))
    except Exception as exc:                                # noqa: BLE001
        gaps.append(senato_gap(exc))
    out, wanted, read_n, started = [], 0, 0, time.monotonic()
    for atto in atti:
        classified = classify(atto, taxes, wl)
        inst = build(atto, senato=senato.get(atto["number"]), classified=classified)
        known = _final_known(conn, inst["inst_id"])
        if known is not None:
            inst["refs"] += [r for r in known if r not in inst["refs"]]
        if known is not None or not (SL.on_ground(inst) and SL.in_window(inst, today)):
            out.append(inst)
            continue
        wanted += 1
        if read_n < READ_CAP and time.monotonic() - started < SL.SOURCE_SECONDS:
            try:
                scheda = parse_scheda(client.get_text(scheda_url(atto["number"]), FEED,
                                                      "camera-ag-{0}".format(atto["number"]),
                                                      archive=False, headers=HTML))
                read_n += 1
                inst = build(atto, scheda=scheda, senato=senato.get(atto["number"]), classified=classified,
                             gu=gu_ref(conn, scheda))
            except Exception as exc:                        # noqa: BLE001
                gaps.append("scheda of atto {0}: {1}".format(atto["number"], str(exc)[:120]))
        out.append(inst)
    note = "Camera list: {0} atti; Senato: {1} atti presented since {2}; {3} of {4} schede on our ground " \
           "read".format(len(atti), len(senato), start, read_n, wanted)
    if wanted > read_n and not gaps:
        note += " (the rest wait for the next run: cap {0}, budget {1} s)".format(READ_CAP, SL.SOURCE_SECONDS)
    return SL.got(out, note=note, gaps=gaps)


SOURCES = (
    SL.gov_docs_source(CC, "The Gazzetta Ufficiale's decrees and ministerial acts (mirrored from "
                           "gov docs)", procedure=PROCEDURE_GD),
    SL.Source(code="ag", name="Atti del Governo before the committees (Camera list and schede; Senato "
                              "open data)", url=CAMERA_LIST, read=read_atti, procedure=PROCEDURE),
)
