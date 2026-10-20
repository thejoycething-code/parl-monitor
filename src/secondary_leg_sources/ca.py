"""Canada: regulations through the Canada Gazette (19 October 2026).

Nothing is fetched here: tools/ca_gazette.py (jobs/ca-weekly.sh) already
reads every Part I and Part II issue into ca_gazette_items, classifying each
item on its own text, not only its title.

  * a Part I PROPOSED REGULATION is a 'proposed' step on its issue date;
    its comment period ("within N days after the date of publication", read
    by the collector into comment_until) a 'comment_closes' DEADLINE;
  * a Part II item (a regulation registered as SOR/YYYY-N, or a statutory
    instrument SI/YYYY-N) is 'registered' on its issue date, the
    registration number in the detail. Part II prints the registration
    date as its own heading on each regulation's page; the issue date is
    what the collector keeps (an issue follows registration by about two
    weeks), so the step says "published in Part II" in its detail;
  * a proposal and a registered regulation whose titles match EXACTLY after
    folding (src/secondary_leg.norm_title; "Regulations Amending the ...
    Regulations" are printed identically in both Parts) are one instrument,
    keyed on the proposal, with a 'final' step naming the SOR. Two
    proposals with the same title in the window are not linked to either:
    a link is made only when it is unambiguous.

PARLIAMENTARY SCRUTINY. Every regulation stands permanently referred to the
Standing Joint Committee for the Scrutiny of Regulations (Statutory
Instruments Act, s. 19), which may report to both Houses recommending
revocation (s. 19.1, the disallowance procedure of the Standing Orders).
The committee's work is not published per instrument in any source we
read: the House committee collector (tools/ca_committees.py,
ca_committee_meetings) holds no REGS meetings (19 October 2026: none of
4,793 stored), and the files the committee reviews are named only in its
minutes and reports on www.parl.ca, not in an index by SOR number. Not
tracked: a gap named in the coverage line, never guessed. Coming-into-force
dates are in each regulation's own text, which the collector does not keep
for Part II; not tracked either.
"""

from __future__ import annotations

import collections

from src import secondary_leg as SL

CC = "ca"
PROCEDURE = ("Canada Gazette Part I comment period; permanent referral to the Standing Joint "
             "Committee for the Scrutiny of Regulations (not tracked: no per-instrument source)")


def build(rows):
    out = {}
    proposals = [r for r in rows if r["part"] == 1 and "proposed" in (r["section"] or "").lower()]
    registered = [r for r in rows if r["part"] == 2]
    counts = collections.Counter(SL.norm_title(r["title"]) for r in proposals)
    by_title = {}
    for r in sorted(proposals, key=lambda r: r["date"] or ""):
        steps = [SL.step("proposed", r["date"], detail="Canada Gazette Part I, {0}".format(
            r["section"] or "Proposed Regulations"), url=r["url"])]
        if r["comment_until"]:
            steps.append(SL.step("comment_closes", r["comment_until"],
                                 detail="{0} days after publication".format(r["comment_days"])
                                 if r["comment_days"] else None, url=r["url"]))
        inst = SL.instrument("p1", r["item_key"], r["title"], "Proposed regulation", steps,
                             body=r["department"], url=r["url"], areas=r["areas"],
                             terms=r["matched_terms"], tier=r["tier"], refs=[r["item_key"]],
                             procedure=PROCEDURE)
        out[inst["inst_id"]] = inst
        key = SL.norm_title(r["title"])
        if key and counts[key] == 1:
            by_title[key] = inst["inst_id"]
    for r in sorted(registered, key=lambda r: r["date"] or ""):
        reg = r["registration"] or ""
        made = SL.step("registered", r["date"], detail="{0} published in Part II".format(reg).strip(),
                       url=r["url"])
        target = by_title.get(SL.norm_title(r["title"]))
        if target:
            inst = out[target]
            inst["steps"] += [made, SL.step("final", r["date"], detail=reg or r["item_key"], url=r["url"])]
            inst["refs"].append(reg or r["item_key"])
            inst["areas"] = sorted(set(inst["areas"]) | {int(a) for a in SL.loads(r["areas"])})
            continue
        kind = "SOR" if reg.startswith("SOR") else "SI" if reg.startswith("SI") else "Regulation"
        inst = SL.instrument("p2", reg or r["item_key"], r["title"], kind, [made], body=r["department"],
                             url=r["url"], areas=r["areas"], terms=r["matched_terms"], tier=r["tier"],
                             refs=[r["item_key"]], procedure=PROCEDURE)
        out[inst["inst_id"]] = inst
    return out


def read(conn, client, today, log):
    try:
        cur = conn.execute(
            "SELECT item_key, part, date, section, department, title, url, registration, comment_days, "
            "comment_until, areas, matched_terms, tier FROM ca_gazette_items WHERE part = 2 OR "
            "(part = 1 AND lower(section) LIKE '%proposed%')")
        cols = [c[0] for c in cur.description]
        rows = [dict(zip(cols, r)) for r in cur.fetchall()]
        last = conn.execute("SELECT MAX(date) FROM ca_gazette_issues").fetchone()[0]
    except Exception as exc:                                # noqa: BLE001
        return SL.got([], gaps=["ca_gazette_items unreadable: {0}".format(str(exc)[:160])])
    if not rows:
        return SL.got([], gaps=["ca_gazette_items holds no proposed or registered regulations "
                                "(has tools/ca_gazette.py run?)"])
    insts = build(rows)
    linked = sum(1 for i in insts.values() if any(s["step"] == "final" for s in i["steps"]))
    return SL.got(insts.values(), note="mirrored from ca_gazette_items (latest issue {0}): {1} "
                                       "proposal(s) linked to their Part II registration".format(last, linked))


SOURCES = (
    SL.Source(code="gazette", name="Canada Gazette Parts I and II (mirrored)",
              url="https://gazette.gc.ca/", read=read, procedure=PROCEDURE),
)
