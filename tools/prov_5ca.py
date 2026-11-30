#!/usr/bin/env python3
"""A 5CA sheet for one Canadian provincial legislature and one issue area, CSV.

    python3 tools/prov_5ca.py --prov ab --area 3
    python3 tools/prov_5ca.py --prov sk --all
    python3 tools/prov_5ca.py --prov bc --area 6 --db /tmp/prov.db --out-dir /tmp/5ca

Reads the store only; fetches nothing and posts nothing. The provincial
mirror of tools/ca_5ca.py, with the same rule: config/prov_stance.yaml is
where a HUMAN writes what a Yea on a division meant, and this tool applies
it. An entry carrying `draft: true` places nobody; so does one marked
`placeable: false`, and so does one with only `read_first:`. The file is
EMPTY today, so every sheet is an evidence list: that is the design.

What can place a member, once a reading is confirmed:
  * a recorded VOTE on a division whose TALLY CHECK passed
    (prov_divisions.positions_ok = 1) -- weight 5;
  * SPONSORING a private member's bill -- weight 3 (a government bill's
    sponsor is a minister acting in office, never placed).
What never places anyone:
  * a SPEECH (prov_speeches, tools/prov_speeches.py): activity, not
    direction, as on the federal sheets (tools/ca_5ca.py). A speech's
    direction is exactly what a person must read; the tool never guesses it.
    A member's speeches on the area in one debate on one day are one line
    ("SPEECH x12"), quoting the first, so a day-long Committee of the Whole
    does not bury the votes. A former member with only speeches is not
    listed (everyone who VOTED is);
  * (an exception, marked "*" on the vote line and footnoted: a division
    exactly ONE member short of its totals places the members printed;
    prov_store.PARTIAL);
  * a division with positions_ok = 0: its names did not account for the
    printed totals, so its positions are not trusted. Counted in the log,
    never shown against a member;
  * a VOICE decision: there is no member record. The sheet's last row says
    how many decisions on the area passed on voice, so an empty column is
    never read as one.

THE ABSENCE RULE (Westminster, 21 September 2026): a member at ++ with no
Yea/Nay on the area's latest decisive confirmed division, while holding a
term valid that day, is capped at + with the reason in Comments.

Party: the column is the member's latest; each vote line carries the party
AT THE VOTE where the source dates it (Alberta, Saskatchewan) and "?"
where it does not (BC). Everyone who cast a vote on the area is listed;
those not on the latest roster are labelled FORMER and not counted.

AUTOMATIC VERDICTS (21 October 2026, src/readings5ca.py). A trusted division
with no confirmed reading (no entry, a draft or an unread one) and an
automatic verdict from our settled positions (src/vote_verdicts.py, country
code "prov") scores its Yea and Nay at +1 / -1, never +/-2, weighs under
every confirmed act, is never decisive for the absence rule, and is
labelled AUTOMATIC; the sheet then ends with a row saying so. A reviewer's
member amendment or party cap still has the last word.

Consensus legislatures (nt, nu) are refused: no parties, cabinet abstains
as a bloc, evidence lists only (docs/canada-provinces-scope.md).

Output: <out-dir>/prov-5ca-<prov>-<area-slug>.csv, a stable name per sheet.
"""

from __future__ import annotations

import argparse
import csv
import datetime
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, intel, prov_names as pn, prov_store as ps, stance  # noqa: E402
from src import core_votes as cv  # noqa: E402
from src import readings5ca as r5  # noqa: E402

STANCE_PATH = os.path.join(ROOT, "config", "prov_stance.yaml")
MEMBER_AMEND_PATH = os.path.join(ROOT, "config", "prov_member_amendments.yaml")
OUT_DIR = os.path.join(ROOT, "data", "5ca")
HEADER = ["Decision-Maker", "++", "+", "0", "-", "--", "Target (Y/N)",
          "Based on", "Confidence", "Evidence items", "Profile", "Comments", "Party", "Riding"]
KIND_WEIGHT = {"vote": 5, "bill": 3, r5.AUTO_KIND: r5.AUTO_WEIGHT}
DIRECTIONAL = ("Yea", "Nay")
CONSENSUS = ("nt", "nu")


def load_stance(path=STANCE_PATH, section="divisions"):
    import yaml
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as handle:
        cfg = yaml.safe_load(handle) or {}
    return {str(e["key"]): e for e in (cfg.get(section) or []) if e.get("key")}


def load_member_amendments(path=MEMBER_AMEND_PATH):
    """{(prov, member_key, area): entry}: a reviewer's column for one member on
    one area, where the reason is the member, not a vote (config/
    prov_member_amendments.yaml). A reason that is a vote amends the reading
    in prov_stance.yaml instead, so every member who cast it moves together."""
    import yaml
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as handle:
        cfg = yaml.safe_load(handle) or {}
    out = {}
    for e in cfg.get("amendments") or []:
        if e.get("column") not in stance.COLUMNS:
            raise ValueError("member amendment {0}/{1}: column must be one of {2}".format(
                e.get("prov"), e.get("member"), stance.COLUMNS))
        out[(str(e["prov"]), str(e["member"]), int(e["area"]))] = e
    return out


def load_party_caps(path=MEMBER_AMEND_PATH):
    """{(prov, party): entry}: the strongest column a reviewer allows any
    member of that party, on every area (party_caps in the same file)."""
    import yaml
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as handle:
        cfg = yaml.safe_load(handle) or {}
    out = {}
    for e in cfg.get("party_caps") or []:
        if e.get("max") not in ("+", "0"):
            raise ValueError("party cap {0}/{1}: max must be + or 0".format(e.get("prov"), e.get("party")))
        out[(str(e["prov"]), str(e["party"]))] = e
    return out


def status(entry):
    """'confirmed', 'draft', 'unplaceable', 'unread' or 'none' (as tools/ca_5ca.py)."""
    if not entry:
        return "none"
    if entry.get("placeable") is False:
        return "unplaceable"
    if entry.get("yea") is None and entry.get("nay") is None and entry.get("sponsored") is None:
        return "unread"
    if entry.get("draft"):
        return "draft"
    return "confirmed"


NOT_PLACED = {"draft": "reading DRAFT -- not placed",
              "confirmed": "this side carries no value -- its lobby tells no member apart",
              "unplaceable": "never places: {reason}",
              "unread": "not read yet -- not placed",
              "none": "no reading -- not placed"}



def false_positive(entry):
    """A reading that found the division is not on our ground at all: the
    taxonomy matched its title, the text says otherwise (`placeable: false`,
    reason "TAXONOMY FALSE POSITIVE ..."). Such a division is left off the
    sheet entirely, not listed as evidence (23 October 2026: C-16's divisions
    showed in members' evidence trails)."""
    return bool(entry) and entry.get("placeable") is False and \
        "TAXONOMY FALSE POSITIVE" in str(entry.get("reason") or "").upper()

def not_placed(entry):
    return NOT_PLACED[status(entry)].format(reason=(entry or {}).get("reason") or "")


def place(scored):
    real = [s for s in scored if s[0] is not None]
    if not real:
        return "0", False, None
    best = max(real, key=lambda s: (abs(s[0] or 0), KIND_WEIGHT.get(s[3], 0), s[1] or ""))
    signs = {(1 if s[0] > 0 else -1) for s in real if s[0]}
    # A mixed voting record is + or -, or 0 when evenly split (stance.place_mixed).
    column, best, _note = stance.place_mixed(stance.stance_to_column(best[0]), best, real)
    return column, len(signs) > 1, best


def _in_area(areas, area):
    return area in json.loads(areas or "[]")


def build_rows(conn, prov, area, entries, bill_entries, amendments=None, party_caps=None,
               automatic=None):
    """(rows, trusted, untrusted, voice). `automatic`: {division key: verdict}
    from src/readings5ca.automatic_verdicts(conn, "prov") (None: confirmed
    readings only, as before 21 October 2026)."""
    automatic = automatic or {}
    if amendments is None:
        amendments = load_member_amendments()
    if party_caps is None:
        party_caps = load_party_caps()
    members ={r["member_key"]: dict(r) for r in conn.execute(
        "SELECT * FROM prov_members WHERE prov=?", (prov,))}
    resolver = pn.Resolver.from_conn(conn, prov)
    # A reading may state the areas it belongs to (3 October 2026): the
    # amendment writing "comprehensive reproductive healthcare" into Alberta's
    # Bill of Rights is an abortion vote, but its bill (Bill 24) is tagged
    # free speech, so the division's own areas put it on the wrong sheet.
    def division_areas(r):
        stated = (entries.get(r["division_key"]) or {}).get("areas")
        return json.dumps(stated) if stated else r["areas"]
    all_divs = [dict(r) for r in conn.execute(
        "SELECT * FROM prov_divisions WHERE prov=? ORDER BY date, division_key", (prov,))
        if _in_area(division_areas(r), area) and not false_positive(entries.get(r["division_key"]))]
    trusted = [d for d in all_divs if d["kind"] == "recorded" and d["positions_ok"] == 1]
    untrusted = [d for d in all_divs if d["kind"] == "recorded" and d["positions_ok"] != 1]
    voice = [d for d in all_divs if d["kind"] == "voice"]
    votes = {d["division_key"]: {r["member_key"]: (r["position"], r["party_at_vote"]) for r in conn.execute(
        "SELECT member_key, position, party_at_vote FROM prov_votes WHERE division_key=? "
        "AND member_key IS NOT NULL", (d["division_key"],))} for d in trusted}
    per = {}

    def rec(key):
        return per.setdefault(key, {"scored": [], "lines": [], "voted": False})

    for d in trusted:
        entry = entries.get(d["division_key"])
        # Every bill the division decided (prov_division_bills): one question
        # on two bills names both, so the line reads true under either.
        bills = " + ".join(ps.linked_bills(conn, d["division_key"]))
        base = "{0} {1}{2} ({3} {4}-{5}){6}".format(
            d["date"], (bills + " " if bills else ""), d["stage"] or d["vote_on"] or "",
            d["result"] or "?", d["yeas"], d["nays"],
            ps.PARTIAL if ps.is_partial(d["tally_note"]) else "")
        for key, (position, party) in votes[d["division_key"]].items():
            r = rec(key)
            r["voted"] = True
            label = "VOTE {0} as {1}: {2}".format(position.upper(), party or "?", base)
            if position not in DIRECTIONAL:
                r["lines"].append(label + " [no direction recorded]")
                continue
            s = why = None
            if status(entry) == "confirmed":
                s = entry.get("yea") if position == "Yea" else entry.get("nay")
                why = entry.get("why_yea") if position == "Yea" else entry.get("why_nay")
            kind = "vote"
            if s is None:
                s, why = r5.automatic_value(entry, automatic.get(d["division_key"]),
                                            "yea" if position == "Yea" else "nay", status)
                kind = r5.AUTO_KIND
            if s is not None:
                r["scored"].append((s, d["date"], label, kind))
                r["lines"].append("{0} [{1:+d}: {2}]".format(label, s, " ".join((why or "").split())[:120]))
                rule = cv.match(cv.load(), "prov", area, key=d["division_key"]) if s else None
                if rule and (s < 0 or cv.wants_both_sides(rule)):
                    cv.hit(r.setdefault("core", {}), rule, label, date=d["date"], against=s < 0)
            else:
                r["lines"].append("{0} [{1}]".format(label, not_placed(entry)))
        for key in members:
            if key not in votes[d["division_key"]] and resolver.term_for(key, d["date"], d["legislature"]):
                rec(key)["lines"].append("{0} NO RECORDED VOTE: {1}".format(d["date"], base))

    for b in conn.execute("SELECT * FROM prov_bills WHERE prov=? AND sponsor_key IS NOT NULL "
                          "AND COALESCE(is_government, 0) = 0", (prov,)):
        if not _in_area(b["areas"], area):
            continue
        entry = bill_entries.get(b["bill_key"])
        label = "SPONSORED {0} {1}".format(b["bill_key"], (b["title_en"] or "")[:70])
        st = entry.get("sponsored") if status(entry) == "confirmed" else None
        r = rec(b["sponsor_key"])
        if st is not None:
            r["scored"].append((st, b["latest_stage"] or "", label, "bill"))
            r["lines"].append("{0} [{1:+d}: {2}]".format(
                label, st, " ".join((entry.get("why_sponsored") or "").split())[:120]))
        else:
            r["lines"].append("{0} [{1}]".format(label, not_placed(entry)))

    for key, line in speech_lines(conn, prov, area):
        rec(key)["lines"].append(line)

    decisive = [d for d in trusted if status(entries.get(d["division_key"])) == "confirmed"
                and max(entries[d["division_key"]].get("yea") or 0,
                        entries[d["division_key"]].get("nay") or 0) >= 2]
    latest = decisive[-1] if decisive else None
    rows = []
    for key, m in members.items():
        r = per.get(key, {"scored": [], "lines": [], "voted": False})
        sitting = bool(m["sitting"]) if m["sitting"] is not None else False
        if not sitting and not r["voted"] and not r["scored"]:
            continue
        column, conflict, decided = place(r["scored"])
        comments = sorted(r["lines"], reverse=True)
        capped = False
        # ++ is a champion (Chris, 14 November 2026; stance.champion_cap).
        column, champ = stance.champion_cap(column, r["scored"])
        champ = champ or stance.opponent_tag(column, r["scored"])
        if champ:
            comments.insert(0, champ)
        shift = stance.shift_note(stance._votes_of(r["scored"]))
        if shift:
            comments.insert(0, shift)
        if column == "++" and latest is not None:
            got = votes[latest["division_key"]].get(key, (None,))[0]
            if got not in DIRECTIONAL and resolver.term_for(key, latest["date"], latest["legislature"]):
                column, capped = "+", True
                comments.insert(0, "CAPPED at +: no Yea/Nay on the latest signed recorded division ({0}). ++ "
                                   "means 'will vote with us'; a member who missed it is the contact "
                                   "list.".format(latest["division_key"]))
        # Chris's disqualifying votes (src/core_votes.py, 27 October 2026): a
        # vote for Quebec's Bill 52 (medical aid in dying) caps at +.
        column, note = cv.apply(column, r.get("core"))
        if note:
            capped = True
            comments.insert(0, note)
        if conflict:
            comments.insert(0, "MIXED RECORD: directional evidence on both sides -- read the acts")
        auto = bool(decided) and decided[3] == r5.AUTO_KIND
        if auto:
            based = "AUTOMATIC verdict from our settled positions, {0}".format(decided[1][:10])
            confidence = "weak (automatic verdict, not signed off)"
        elif decided:
            based = stance.based_on({"vote": "vote", "bill": "edm"}[decided[3]], decided[1][:10])
            confidence = "strong (recorded vote, human-confirmed reading)" if decided[3] == "vote" \
                else "moderate (bill sponsorship, human-confirmed reading)"
        elif r["lines"]:
            based, confidence = "no confirmed reading", "n/a (evidence only)"
        else:
            based, confidence, comments = "no evidence", "", ["No recorded activity on this area"]
        cap = party_caps.get((prov, m["party"] or ""))
        if cap and column == "++":
            comments = [c for c in comments if not c.startswith("CAPPED at +:")]
            comments.insert(0, "CAPPED at {0} by party rule ({1}, {2}): {3}".format(
                cap["max"], cap["by"], cap["dated"], " ".join(str(cap.get("why") or "").split())))
            column, capped = cap["max"], True
        amended = amendments.get((prov, str(key), area))
        if amended:
            comments.insert(0, "AMENDED to {0} by {1}, {2} (the record gave {3}): {4}".format(
                amended["column"], amended["by"], amended["dated"], column,
                " ".join(str(amended.get("why") or "").split())))
            column, capped, auto = amended["column"], False, False
            based, confidence = "reviewer amendment", "human judgment ({0})".format(amended["by"])
        rows.append({"key": key, "column": column, "capped": capped, "sitting": sitting,
                     "decision_maker": "{0} ({1}){2}{3}{4}".format(
                         m["name"] or key, m["party"] or "?", " - " + m["riding"] if m["riding"] else "",
                         "" if sitting else " [FORMER]", " [AUTOMATIC]" if auto else ""),
                     "n_events": len(r["lines"]), "based_on": based, "confidence": confidence,
                     "comments": comments, "party": m["party"] or "", "riding": m["riding"] or ""})
    order = {c: i for i, c in enumerate(stance.COLUMNS)}
    rows.sort(key=lambda x: (order[x["column"]], not x["sitting"], -x["n_events"], x["decision_maker"]))
    return rows, trusted, untrusted, voice


def speech_lines(conn, prov, area):
    """[(member_key, line)]: a member's speeches on the area, one line per
    member per day per debate. Speeches with no member key are counted on
    the run's log by prov_speeches.py, never shown against anyone."""
    groups = {}
    for s in conn.execute("SELECT member_key, date, subject, rubric, excerpt, areas, seq FROM prov_speeches "
                          "WHERE prov=? AND member_key IS NOT NULL ORDER BY date, sitting_key, seq", (prov,)):
        if not _in_area(s["areas"], area):
            continue
        k = (s["member_key"], s["date"], s["subject"] or s["rubric"] or "")
        groups.setdefault(k, []).append(s)
    out = []
    for (key, date, subject), rows in groups.items():
        first = next((r for r in rows if r["excerpt"]), rows[0])
        out.append((key, "{0} SPEECH{1} {2}: \"{3}\" [activity, not direction]".format(
            date or "?", " x{0}".format(len(rows)) if len(rows) > 1 else "", subject[:60],
            " ".join((first["excerpt"] or "").split())[:100])))
    return out


def write_sheet(path, rows, voice, untrusted, footer=None, partial=False):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tally = {c: 0 for c in stance.COLUMNS}
    sitting = sum(1 for r in rows if r["sitting"])
    with open(path, "w", newline="", encoding="utf-8") as handle:
        w = csv.writer(handle)
        w.writerow(HEADER)
        for r in rows:
            if r["sitting"]:
                tally[r["column"]] += 1
            w.writerow([r["decision_maker"], *("1" if r["column"] == c else "" for c in stance.COLUMNS),
                        "", r["based_on"], r["confidence"], r["n_events"], "",
                        " | ".join(r["comments"]), r["party"], r["riding"]])
        w.writerow(["Totals - {0} sitting decision-makers ({1} former listed, not counted)".format(
            sitting, len(rows) - sitting), *(tally[c] for c in stance.COLUMNS),
            "", "", "", "", "", "", "", ""])
        if voice:
            w.writerow(["Passed on voice, no member record: " + "; ".join(
                "{0} {1} {2}".format(d["date"], d["bill_key"] or "", d["stage"] or "") for d in voice)]
                + [""] * (len(HEADER) - 1))
        if untrusted:
            w.writerow(["Not trusted (tally check failed), not shown: " + "; ".join(
                d["division_key"] for d in untrusted)] + [""] * (len(HEADER) - 1))
        if footer:
            w.writerow([footer] + [""] * (len(HEADER) - 1))
        if partial:
            w.writerow([ps.PARTIAL_FOOTNOTE] + [""] * (len(HEADER) - 1))
    return tally


def run(conn, prov, area, entries, bill_entries, names, out_dir, log=print, automatic=None):
    rows, trusted, untrusted, voice = build_rows(conn, prov, area, entries, bill_entries,
                                                 automatic=automatic)
    if not any(r["n_events"] for r in rows) and not voice:
        return None
    slug = names.get(area, "area-{0}".format(area)).lower().replace(" ", "-").replace(",", "")
    path = os.path.join(out_dir, "prov-5ca-{0}-{1}.csv".format(prov, slug))
    auto = r5.automatic_count([d["division_key"] for d in trusted], entries, automatic, status)
    tally = write_sheet(path, rows, voice, untrusted, "{0} recorded division(s) here carry an AUTOMATIC "
                        "verdict. {1}".format(auto, r5.AUTO_NOTE) if auto else None,
                        partial=any(ps.is_partial(d["tally_note"]) for d in trusted))
    log("{0} {1}: {2} trusted division(s){7}, {3} voice, {4} untrusted; {5} sitting placed -> {6}".format(
        prov, names.get(area, area), len(trusted), len(voice), len(untrusted),
        sum(1 for r in rows if r["column"] != "0" and r["sitting"]), path,
        " ({0} with an automatic verdict)".format(auto) if auto else ""))
    log("    " + "  ".join("{0} x{1}".format(c, tally[c]) for c in stance.COLUMNS))
    return path


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--prov", required=True)
    ap.add_argument("--area", type=int)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--out-dir", default=OUT_DIR)
    ap.add_argument("--stance", default=STANCE_PATH)
    args = ap.parse_args(argv)
    if args.prov in CONSENSUS:
        print("{0} is a consensus legislature: evidence lists only, no 5CA".format(args.prov))
        # --all is the weekly job's call, made for every province: nothing to build
        # is not a failure. Exit 1 there made prov-weekly report FAILED after it had
        # published (nt and nu, every week; found 30 November 2026). A single --area
        # asked for by hand is still refused with 1.
        return 0 if args.all else 1
    if not args.all and args.area is None:
        ap.error("--area N or --all")
    import yaml
    with open(os.path.join(ROOT, "config", "stance_overrides.yaml"), encoding="utf-8") as h:
        excluded = {int(a) for a in (yaml.safe_load(h) or {}).get("excluded_from_5ca") or []}
    if args.area in excluded:
        print("area {0} is collated only, not a 5CA area".format(args.area))
        return 1
    names = intel.area_names(os.path.join(ROOT, "config", "taxonomy.yaml"))
    conn = db.init_db(db.connect(args.db))
    entries = load_stance(args.stance, "divisions")
    bill_entries = load_stance(args.stance, "bills")
    areas = sorted(a for a in names if a not in excluded) if args.all else [args.area]
    automatic = r5.automatic_verdicts(conn, "prov")
    written = sum(run(conn, args.prov, a, entries, bill_entries, names, args.out_dir,
                      automatic=automatic) is not None for a in areas)
    every = list(entries.values()) + list(bill_entries.values())
    counts = {k: sum(1 for e in every if status(e) == k) for k in ("confirmed", "draft", "unread", "unplaceable")}
    print("\n{0} sheet(s). config/prov_stance.yaml: {confirmed} confirmed, {draft} draft, {unread} "
          "unread, {unplaceable} never-placeable. A draft or unread entry places NOBODY.".format(
              written, **counts))
    print("  Target is blank: the campaigner's call. Never posted anywhere. Generated {0}.".format(
        datetime.date.today().isoformat()))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
