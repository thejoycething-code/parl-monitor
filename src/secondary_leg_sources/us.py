"""United States: federal rules through notice and comment, and Congress's
review of them under the Congressional Review Act (19 October 2026).

Nothing is fetched here: both halves are what the US weekly already stores.

THE FEDERAL REGISTER (code 'fr'), from us_fr_documents
(tools/us_federal_register.py, the documented Federal Register API):

  * a PROPOSED RULE is a step 'proposed' on its publication date, and its
    comments_close_on (the comment deadline as printed) a 'comment_closes'
    DEADLINE;
  * a RULE (final or interim final) is 'registered' on its publication date
    and 'in_force' on its effective_on, where printed;
  * documents that share a docket id (docket_ids, the agency's own key;
    "Docket No." dropped, and CMS's stage suffixes -P, -F, -CN, -IFC folded,
    so CMS-1851-P and CMS-1851-F are one rulemaking) are ONE instrument,
    keyed on the earliest proposal: a later proposal (a reopened or
    extended comment period) adds its own comment deadline, a rule adds a
    'final' step naming its document number, a correction joins too. A
    document whose docket matches nothing earlier is linked only on an
    IDENTICAL title from the same agencies (seen 19 October 2026: the
    Children and Families Administration's "Reducing Bureaucracy and Burden
    for Family Assistance Programs", proposed in May, final in September, no
    docket on either; the VA's "Reproductive Health Services", proposed in
    August 2025 with no docket, final in December under VA-2025-VHA-0073).

Presidential documents (executive orders, proclamations) are not secondary
legislation under a scrutiny procedure; they stay with gov_docs
(src/gov_doc_sources/us.py).

CONGRESSIONAL REVIEW (code 'cra'), from us_bills (tools/us_rollcalls.py's
bill records, congress.gov API). Under the Congressional Review Act (5 U.S.C.
801-808) Congress may overturn a rule by a joint resolution of disapproval.
A House or Senate joint resolution whose title says "providing for
congressional disapproval under chapter 8 of title 5" is a 'motion' step on
its introduction date, on the rule it names: the title quotes the rule's
title, which is matched EXACTLY (case and punctuation folded) against the
Federal Register rows; a resolution whose rule is not in the store becomes
an instrument of its own, keyed on the resolution. Enacted ("Public Law")
is 'disallowed'. The CRA's own clock (60 days of continuous session, the
Senate's 60 session days for fast-track) is counted in session days that no
source we read prints, so NO scrutiny_deadline is invented for it.

RECEIVED BY EACH HOUSE (23 October 2026: Chris, parity for the leaders).
The day a rule reached Congress opens its review window, as an SI's laying
does in the UK. src/us_cra.py stores every rule each House's Record prints
among its executive communications (us_cra_receipts: the EC number, the
title, the date received, the committee). A receipt whose title matches a
stored rule's EXACTLY (folded, as a resolution's) adds a 'laid' step for that
House on the date received as printed (else the Record's day), with the EC
number and the committee; a receipt dated before the rule's first step is
not about it (the same guard as the resolutions'). Still no window's end.
"""

from __future__ import annotations

import json
import re

from src import secondary_leg as SL

CC = "us"
FR = "https://www.federalregister.gov/documents/"
BILL = "https://www.congress.gov/bill/{congress}th-congress/{chamber}-joint-resolution/{number}"
CRA = re.compile(r"congressional disapproval under chapter 8 of title 5", re.I)
QUOTED = re.compile(r"[\"“](.+?)[\"”]")
PROCEDURE = ("Notice and comment (5 U.S.C. 553); Congressional Review Act disapproval "
             "(5 U.S.C. 801-808)")


def _agencies(raw):
    try:
        got = json.loads(raw) if raw else []
    except (TypeError, ValueError):
        return None
    return "; ".join(str(a) for a in got if a) or None


def fold(title):
    return " ".join(re.sub(r"[^a-z0-9]+", " ", (title or "").lower()).split())


_DOCKET_PREFIX = re.compile(r"^(?:docket(?:\s+(?:no\.?|number|id))?\s*:?\s*)", re.I)
# CMS suffixes its docket by stage: CMS-1851-P (proposed), -F (final), -CN
# (correction notice), -IFC (interim final), -FC (final with comment).
_STAGE_SUFFIX = re.compile(r"-(?:P|F|CN|IFC|FC|PN|NC)\d?$", re.I)


def docket_key(raw):
    """'Docket No. FDA-2026-N-2886' -> 'FDA-2026-N-2886'; 'CMS-1851-F' -> 'CMS-1851'."""
    d = _DOCKET_PREFIX.sub("", (raw or "").strip()).strip().upper()
    if d.startswith("CMS-"):
        d = _STAGE_SUFFIX.sub("", d)
    return d or None


def build_fr(rows):
    """{inst_id: instrument} from us_fr_documents rows (dicts), proposals
    and final rules joined on a shared docket id."""
    out, by_docket, by_title = {}, {}, {}
    rows = sorted(rows, key=lambda r: (r["doc_type"] != "Proposed Rule", r["publication_date"] or ""))
    for r in rows:
        if r["doc_type"] not in ("Proposed Rule", "Rule"):
            continue
        url = r["html_url"] or FR + r["document_number"]
        dockets = list(dict.fromkeys(k for k in (docket_key(d) for d in SL.loads(r["docket_ids"])) if k))
        # No shared docket: the identical title from the same agencies.
        tkey = (fold(r["title"]), r["agencies"] or "")
        linked = next((by_docket[d] for d in dockets if d in by_docket), None) or by_title.get(tkey)
        if r["doc_type"] == "Proposed Rule":
            steps = [SL.step("proposed", r["publication_date"], detail=r["action"], url=url)]
            if r["comments_close_on"]:
                steps.append(SL.step("comment_closes", r["comments_close_on"],
                                     url=r["comment_url"] or url))
            if linked:
                # A reopened or extended comment period, a supplemental
                # proposal: the same rulemaking, one more comment deadline.
                out[linked]["steps"] += steps
                out[linked]["refs"].append(r["document_number"])
                continue
            inst = SL.instrument("fr", r["document_number"], r["title"], "Proposed Rule", steps,
                                 body=_agencies(r["agencies"]), url=url, areas=r["areas"],
                                 terms=r["matched_terms"], tier=r["tier"],
                                 refs=[r["document_number"]] + dockets, procedure=PROCEDURE)
            out[inst["inst_id"]] = inst
            for d in dockets:
                by_docket.setdefault(d, inst["inst_id"])
            by_title.setdefault(tkey, inst["inst_id"])
            continue
        steps = [SL.step("registered", r["publication_date"], detail=r["action"], url=url)]
        if r["effective_on"]:
            steps.append(SL.step("in_force", r["effective_on"], url=url))
        proposed_on = min((x["date"] for x in out[linked]["steps"] if x["step"] == "proposed"),
                          default=None) if linked else None
        if linked and proposed_on and (r["publication_date"] or "") <= proposed_on:
            # A rule published with (or before) its proposal is not its final
            # instrument: the IRS publishes temporary regulations and the
            # proposal that cross-references them on one day (19 October
            # 2026: "Federal Scholarship Tax Credit", 2026-20264 and -20277).
            linked = None
        if linked:
            inst = out[linked]
            # The first rule on a proposal is its final instrument; a later
            # one (a correction, a delay) adds its own steps only.
            first = not any(x["step"] in ("final", "registered") for x in inst["steps"])
            final = [SL.step("final", r["publication_date"], detail=r["document_number"], url=url)] \
                if first and inst["kind"] == "Proposed Rule" else []
            if first:
                inst["kind"] = "Rule"
            inst["steps"] += final + steps
            for d in dockets:
                by_docket.setdefault(d, linked)
            inst["refs"].append(r["document_number"])
            inst["areas"] = sorted(set(inst["areas"]) | {int(a) for a in SL.loads(r["areas"])})
            inst["fold_titles"] = inst.get("fold_titles", []) + [fold(r["title"])]
            continue
        inst = SL.instrument("fr", r["document_number"], r["title"], r["subtype"] or "Rule", steps,
                             body=_agencies(r["agencies"]), url=url, areas=r["areas"],
                             terms=r["matched_terms"], tier=r["tier"],
                             refs=[r["document_number"]] + dockets, procedure=PROCEDURE)
        out[inst["inst_id"]] = inst
        for d in dockets:
            by_docket.setdefault(d, inst["inst_id"])
        by_title.setdefault(tkey, inst["inst_id"])
    for inst in out.values():
        inst.setdefault("fold_titles", []).append(fold(inst["title"]))
    return out


def cra_resolutions(rows):
    """[(bill row, quoted rule title)] for the disapproval resolutions."""
    out = []
    for r in rows:
        if r["bill_type"] not in ("hjres", "sjres") or not CRA.search(r["title"] or ""):
            continue
        q = QUOTED.findall(r["title"] or "")
        out.append((r, q[-1] if q else None))
    return out


def attach_cra(insts, bills):
    """Add each disapproval resolution to the rule it names; unmatched ones
    on our ground become instruments of their own. Returns (matched, own)."""
    by_title = {}
    for inst in insts.values():
        for t in inst.get("fold_titles") or []:
            by_title.setdefault(t, inst["inst_id"])
    matched = own = 0
    for r, quoted in cra_resolutions(bills):
        chamber = "house" if r["bill_type"] == "hjres" else "senate"
        url = BILL.format(congress=r["congress"], chamber=chamber, number=r["number"])
        label = "{0} {1}".format("H.J.Res." if chamber == "house" else "S.J.Res.", r["number"])
        steps = [SL.step("motion", r["introduced"], house=chamber.title(),
                         detail="{0} introduced ({1})".format(label, r["sponsor_name"] or "sponsor not recorded"),
                         url=url)]
        if r["law"]:
            steps.append(SL.step("disallowed", r["latest_action_at"], detail=r["law"], url=url))
        target = by_title.get(fold(quoted)) if quoted else None
        # A resolution can only be about a rule already published: the VA's
        # 2022 "Reproductive Health Services" rule drew resolutions in 2023
        # (118th Congress) that are not about its 2025 namesake.
        if target and min((x["date"] for x in insts[target]["steps"] if x["date"]), default="9999") \
                > (r["introduced"] or ""):
            target = None
        if target:
            insts[target]["steps"] += steps
            insts[target]["refs"].append(r["bill_key"])
            insts[target]["areas"] = sorted(set(insts[target]["areas"])
                                            | {int(a) for a in SL.loads(r["areas"])})
            matched += 1
            continue
        inst = SL.instrument("cra", r["bill_key"], quoted or r["title"], "Rule under CRA review", steps,
                             url=url, areas=r["areas"], terms=r["matched_terms"], tier=r["tier"],
                             refs=[r["bill_key"]], procedure=PROCEDURE)
        insts[inst["inst_id"]] = inst
        own += 1
    return matched, own


RECORD_PAGE = "https://www.govinfo.gov/content/pkg/{0}/html/{1}.htm"


def attach_receipts(insts, receipts):
    """Add a 'laid' step to each stored rule a House received (us_cra_receipts
    rows as dicts), matched on its exact folded title. Returns the count."""
    by_title = {}
    for inst in insts.values():
        for t in inst.get("fold_titles") or []:
            by_title.setdefault(t, inst["inst_id"])
    n = 0
    for r in receipts:
        target = by_title.get(fold(r["title"])) if r.get("title") else None
        when = r.get("received") or r.get("record_date")
        if not target or not when:
            continue
        if min((x["date"] for x in insts[target]["steps"] if x["date"]), default="9999") > when:
            continue
        detail = "{0} received{1}{2} (5 U.S.C. 801(a)(1)(A))".format(
            r["ec_number"], " from the {0}".format(r["agency"]) if r.get("agency") else "",
            "; referred to the Committee on {0}".format(r["committee"]) if r.get("committee") else "")
        insts[target]["steps"].append(SL.step("laid", when, house=r["chamber"], detail=detail,
                                              url=RECORD_PAGE.format(r["package_id"], r["granule_id"])
                                              if r.get("package_id") and r.get("granule_id") else None))
        n += 1
    return n


def read(conn, client, today, log):
    try:
        cur = conn.execute("SELECT * FROM us_fr_documents WHERE doc_type IN ('Proposed Rule', 'Rule')")
        cols = [c[0] for c in cur.description]
        rows = [dict(zip(cols, r)) for r in cur.fetchall()]
    except Exception as exc:                                # noqa: BLE001
        return SL.got([], gaps=["us_fr_documents unreadable: {0}".format(str(exc)[:160])])
    insts = build_fr(rows)
    gaps, note = [], "{0} proposed and final rules mirrored".format(len(rows))
    try:
        cur = conn.execute("SELECT * FROM us_bills WHERE bill_type IN ('hjres', 'sjres')")
        cols = [c[0] for c in cur.description]
        bills = [dict(zip(cols, r)) for r in cur.fetchall()]
        matched, own = attach_cra(insts, bills)
        note += "; {0} CRA resolution(s): {1} on a stored rule, {2} on their own".format(
            matched + own, matched, own)
    except Exception as exc:                                # noqa: BLE001
        gaps.append("us_bills unreadable (CRA resolutions not read): {0}".format(str(exc)[:160]))
    try:
        cur = conn.execute("SELECT * FROM us_cra_receipts WHERE title IS NOT NULL")
        cols = [c[0] for c in cur.description]
        laid = attach_receipts(insts, [dict(zip(cols, r)) for r in cur.fetchall()])
        held = conn.execute("SELECT COUNT(*), MIN(date) FROM us_cra_days WHERE status='read'").fetchone()
        note += "; {0} receipt(s) by a House under the CRA joined to a rule (the Record's communications, " \
                "{1} day(s) read since {2})".format(laid, held[0] or 0, held[1] or "none")
    except Exception as exc:                                # noqa: BLE001 - an old store: no receipts yet
        note += "; CRA receipts not read ({0})".format(str(exc)[:80])
    for inst in insts.values():
        inst.pop("fold_titles", None)
    if not rows:
        gaps.append("us_fr_documents is empty (has tools/us_federal_register.py run?)")
    return SL.got(insts.values(), note=note, gaps=gaps)


SOURCES = (
    SL.Source(code="fr", name="Federal Register rules and Congressional Review Act resolutions "
                             "(mirrored)",
              url="https://www.federalregister.gov/api/v1/documents.json", read=read,
              procedure=PROCEDURE),
)
