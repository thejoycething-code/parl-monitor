"""A 5CA sheet for Holyrood: 129 MSPs, one issue area, paste-in CSV.

    python3 tools/sp_5ca.py --area 2              # sheet for one area
    python3 tools/sp_5ca.py --area 2 out.csv      # explicit path

Mirrors tools/ni_5ca.py, one legislature over, with the same contract: the
Westminster 5CA places members from the Claude-scored `stance` table; the
watching briefs forbid that. Placement comes ONLY from acts whose meaning a
human confirmed in config/sp_stance.yaml -- a recorded vote on a division, or
proposing a motion -- and an entry carrying `draft: true` places NOBODY.
Questions appear as evidence in Comments and never place anyone: activity is
not direction. Sign conflicts are flagged, never averaged. Target is blank.

Holyrood gives this sheet two things NI could not:

  * The API stamps each vote row with the voter's party AT THE VOTE and
    MSPSharesParty -- whether they voted with their party's MAJORITY. That is
    NOT a whip flag: on a conscience free vote half a party can carry it. The
    evidence line says "diverged from own party's majority" and leaves the
    whipped-or-free judgement to the campaigner, who knows which was which.
  * 'Not Voted' and 'Abstain' are first-class values, so absence is data:
    both render as evidence lines, neither places.

NEVER POSTED. No Slack, no publish import, no `items`, no `mp_events`. The
CSV lands in data/5ca/ next to the Westminster and NI sheets and stays there.
"""

from __future__ import annotations

import csv
import datetime
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, intel, stance
from src import readings5ca as r5

STANCE_PATH = os.path.join(ROOT, "config", "sp_stance.yaml")

HEADER = ["Decision-Maker", "++", "+", "0", "-", "--", "Target (Y/N)",
          "Based on", "Confidence", "Evidence items", "Profile", "Comments"]

SP_KIND_WEIGHT = {"vote": 5, "motion": 3, "motion-signed": 2, "question": 1,
                  r5.AUTO_KIND: r5.AUTO_WEIGHT}


def load_stance(path=STANCE_PATH, section="divisions"):
    """{reference: entry}, drafts included. Normalises the YAML 1.1 trap: an
    unquoted `no:` key parses as boolean False (the ni_5ca lesson)."""
    import yaml
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as handle:
        cfg = yaml.safe_load(handle) or {}
    out = {}
    for entry in (cfg.get(section) or []):
        ref = str(entry.get("reference") or "")
        if not ref:
            continue
        if "no" not in entry and False in entry:
            entry["no"] = entry.pop(False)
        out[ref] = entry
    return out


def vote_stance(entry, vote):
    """(stance, why) for one vote against one CONFIRMED entry. Drafts,
    abstentions and 'Not Voted' return (None, None): a draft is not a
    judgement yet, and absence is not a direction."""
    if not entry or entry.get("draft"):
        return None, None
    if vote == "Yes":
        return entry.get("aye"), entry.get("why_aye")
    if vote == "No":
        return entry.get("no"), entry.get("why_no")
    return None, None


# AUTOMATIC VERDICTS (23 October 2026: Chris, 'Just go for the Mac Mini
# suggestions'): "I can't score hundreds, even thousands, of votes. We can
# always amend logic in the future." A recorded vote on a division with NO
# signed placing entry (none, or `draft: true`) takes the Mac Mini judge's
# automatic verdict (src/vote_verdicts.py, via src/readings5ca), scored +1 / -1
# only, weighted under every signed act, every line saying AUTOMATIC and a row
# it decides marked [AUTOMATIC]. A confirmed entry, including a values-less NOT
# PLACEABLE one, always wins: it still places nobody.
def _unsigned_status(entry):
    if not entry:
        return "none"
    return "draft" if entry.get("draft") else "confirmed"


def auto_stance(entry, verdict, lobby):
    """(+/-1, why) for one lobby ('yea' | 'nay') from an automatic verdict,
    or (None, None) when a signed entry decides the division or none exists."""
    return r5.automatic_value(entry, verdict, lobby, _unsigned_status)


def sponsor_stance(entry):
    if not entry or entry.get("draft"):
        return None, None
    if entry.get("sponsored") is None:
        return None, None
    return entry.get("sponsored"), entry.get("why_sponsored")


def place(scored):
    """Most-directional wins, then evidence weight, then recency; a sign
    conflict is flagged and never averaged (the stance.py discipline)."""
    real = [s for s in scored if s[0] is not None]
    if not real:
        return "0", False, None
    best = max(real, key=lambda s: (abs(s[0] or 0),
                                    SP_KIND_WEIGHT.get(s[3], 0), s[1] or ""))
    signs = {(1 if s[0] > 0 else -1) for s in real if s[0]}
    # A mixed voting record is + or -, or 0 when evenly split (stance.place_mixed).
    column, best, _note = stance.place_mixed(stance.stance_to_column(best[0]), best, real)
    return column, len(signs) > 1, best


def build_rows(conn, area, entries, motion_entries=None, automatic=None):
    motion_entries = motion_entries or {}
    automatic = automatic or {}
    members = {r["person_id"]: r for r in conn.execute(
        "SELECT person_id, name, preferred_name, party, constituency "
        "FROM sp_members WHERE is_current = 1")}
    per = {pid: {"scored": [], "lines": []} for pid in members}

    votes = conn.execute(
        "SELECT v.person_id, v.vote, v.party, v.shares_party, d.key, d.reference, "
        "d.title, d.dated, d.areas FROM sp_votes v "
        "JOIN sp_divisions d ON d.key = v.division_key "
        "WHERE d.areas IS NOT NULL AND d.areas != '[]'").fetchall()
    for v in votes:
        if area not in json.loads(v["areas"] or "[]"):
            continue
        rec = per.get(v["person_id"])
        if rec is None:
            continue                     # not a current member
        entry = entries.get(v["reference"])
        s, why = vote_stance(entry, v["vote"])
        # MSPSharesParty measures divergence from the party MAJORITY, not
        # defiance of a whip -- on a conscience free vote (assisted dying was
        # one) 64 of 129 MSPs carried the flag, and calling that "rebelled"
        # would overstate every conscience vote in the sheet. Say what the
        # flag measures; the campaigner knows which votes were whipped.
        rebel = " [diverged from own party's majority]" \
            if v["shares_party"] == "No" else ""
        label = "{0} VOTE {1}: {2} ({3}){4}".format(
            v["dated"] or "?", (v["vote"] or "?").upper(),
            v["reference"], (v["title"] or "")[:48], rebel)
        kind = "vote"
        if s is None:
            s, why = auto_stance(entry, automatic.get(str(v["key"])),
                                 {"Yes": "yea", "No": "nay"}.get(v["vote"]))
            kind = r5.AUTO_KIND
        if s is not None:
            rec["scored"].append((s, v["dated"] or "", label, kind))
            rec["lines"].append("{0} [{1:+d}: {2}]".format(
                label, s, " ".join((why or "").split())[:110 if kind == "vote" else 240]))
        elif v["vote"] in ("Abstain", "Not Voted"):
            rec["lines"].append(label + " [absence/abstention -- not placed]")
        elif entry and entry.get("draft"):
            rec["lines"].append(label + " [meaning line DRAFT -- not placed]")
        else:
            rec["lines"].append(label + " [no meaning line -- not placed]")

    # Sponsorship: the proposer from the motion's own msp_id, co-signers from
    # sp_supports (fetched per-id; the full dump cannot be served). The role
    # changes the evidence WEIGHT, never the direction -- the NI rule.
    motions = conn.execute(
        "SELECT id, reference, title, dated, msp_id, areas FROM sp_items "
        "WHERE kind='motion' AND msp_id IS NOT NULL "
        "AND areas IS NOT NULL AND areas != '[]'").fetchall()
    for m in motions:
        if area not in json.loads(m["areas"] or "[]"):
            continue
        entry = motion_entries.get(m["reference"])
        signers = [(m["msp_id"], "PROPOSED", "motion")]
        uid = m["id"].split(":")[1]
        for srow in conn.execute(
                "SELECT person_id FROM sp_supports WHERE motion_uid=?", (uid,)):
            signers.append((srow["person_id"], "CO-SIGNED", "motion-signed"))
        for pid, role, kind in signers:
            rec = per.get(pid)
            if rec is None:
                continue
            label = "{0} MOTION {1} {2}: {3}".format(
                m["dated"] or "?", role, m["reference"] or "?",
                (m["title"] or "")[:52])
            s, why = sponsor_stance(entry)
            if s is not None:
                rec["scored"].append((s, m["dated"] or "", label, kind))
                rec["lines"].append("{0} [{1:+d}: {2}]".format(
                    label, s, " ".join((why or "").split())[:110]))
            elif entry and entry.get("draft"):
                rec["lines"].append(label + " [meaning line DRAFT -- not placed]")
            else:
                rec["lines"].append(label + " [no meaning line -- not placed]")

    # OR speeches: engagement evidence with a quotable excerpt. Activity,
    # not direction -- a watching brief has no stance scoring, so a speech
    # never places anyone (same rule as questions).
    speeches = conn.execute(
        "SELECT person_id, dated, heading, areas, excerpt FROM sp_events "
        "WHERE areas IS NOT NULL AND areas != '[]'").fetchall()
    for sp in speeches:
        if area not in json.loads(sp["areas"] or "[]"):
            continue
        rec = per.get(sp["person_id"])
        if rec is None:
            continue
        rec["lines"].append(
            "{0} SPOKE: {1} \"{2}\" [activity, not direction]".format(
                sp["dated"] or "?", (sp["heading"] or "?")[:44],
                " ".join((sp["excerpt"] or "").split())[:90]))

    questions = conn.execute(
        "SELECT msp_id, reference, dated, body, areas FROM sp_items "
        "WHERE kind='question' AND msp_id IS NOT NULL "
        "AND areas IS NOT NULL AND areas != '[]'").fetchall()
    for q in questions:
        if area not in json.loads(q["areas"] or "[]"):
            continue
        rec = per.get(q["msp_id"])
        if rec is None:
            continue
        rec["lines"].append(
            "{0} QUESTION {1}: \"{2}\" [activity, not direction]".format(
                q["dated"] or "?", q["reference"] or "?",
                " ".join((q["body"] or "").split())[:90]))

    today = datetime.date.today().isoformat()
    rows = []
    for pid, m in members.items():
        rec = per[pid]
        column, conflict, decided = place(rec["scored"])
        comments = list(reversed(sorted(rec["lines"])))
        # ++ is a champion (Chris, 14 November 2026; stance.champion_cap).
        column, champ = stance.champion_cap(column, rec["scored"])
        champ = champ or stance.opponent_tag(column, rec["scored"])
        # A conflict is information, not an anomaly: members under a whip
        # WILL show mixed records, and the interesting split is a CHOSEN act
        # (proposing or signing a motion, nobody makes you) against the
        # voting record. Christopher, 2026-08-21: those are the people open
        # to targeting -- Colin Beattie signed the judgment-day For Women
        # Scotland welcome and voted the government whip on the wrecker.
        target_shaped = False
        if conflict and decided:
            vote_sign = 1 if decided[0] > 0 else -1
            for sc in rec["scored"]:
                if sc[0] and sc[3] in ("motion", "motion-signed")                         and (1 if sc[0] > 0 else -1) != vote_sign:
                    target_shaped = True
        if target_shaped:
            comments.insert(0, "TARGET-SHAPED: chosen acts (motions signed or "
                               "proposed) diverge from the whipped voting "
                               "record -- the persuadable pattern")
        elif conflict:
            comments.insert(0, "MIXED RECORD: directional evidence on both "
                               "sides -- read the acts, not the column")
        if champ:
            comments.insert(0, champ)
        shift = stance.shift_note(stance._votes_of(rec["scored"]))
        if shift:
            comments.insert(0, shift)
        if decided:
            based = stance.based_on(
                {"vote": "vote", "motion": "edm",
                 "motion-signed": "edm-signed"}.get(decided[3], decided[3]),
                decided[1] or today)
            confidence = ("strong (recorded vote, human-confirmed meaning line)"
                          if decided[3] == "vote" else
                          "moderate (motion sponsorship, human-confirmed "
                          "meaning line)")
        elif rec["lines"]:
            based = "no confirmed meaning line"
            confidence = "n/a (activity only)"
        else:
            based = "no evidence"
            confidence = ""
            comments = ["No recorded activity on this area"]
        rows.append({
            "person_id": pid,
            "decision_maker": "{0} ({1}) - {2}".format(
                m["preferred_name"] and "{0} {1}".format(
                    m["preferred_name"], m["name"].split(",")[0])
                or m["name"], m["party"] or "?", m["constituency"] or "?"),
            "column": column, "conflict": conflict,
            "n_events": len(rec["lines"]),
            "based_on": based, "confidence": confidence,
            "target_shaped": target_shaped,
            "comments": comments})
        r5.mark_automatic(rows[-1], decided, today)
    order = {c: i for i, c in enumerate(stance.COLUMNS)}
    rows.sort(key=lambda r: (order[r["column"]], -r["n_events"],
                             r["decision_maker"]))
    return rows


def main():
    if "--area" not in sys.argv:
        print("usage: python3 tools/sp_5ca.py --area N [out.csv]")
        return 1
    area = int(sys.argv[sys.argv.index("--area") + 1])
    import yaml
    with open(os.path.join(ROOT, "config", "stance_overrides.yaml"),
              encoding="utf-8") as handle:
        excluded = {int(a) for a in
                    (yaml.safe_load(handle) or {}).get("excluded_from_5ca") or []}
    if area in excluded:
        print("area {0} is collated only, not a 5CA area".format(area))
        return 1

    conn = db.init_db(db.connect(os.path.join(ROOT, "data", "parl-monitor.db")))
    names = intel.area_names(os.path.join(ROOT, "config", "taxonomy.yaml"))
    entries = load_stance(section="divisions")
    motion_entries = load_stance(section="motions")
    drafts = sum(1 for e in list(entries.values()) + list(motion_entries.values())
                 if e.get("draft"))
    automatic = r5.automatic_verdicts(conn, "sp")   # 23 October 2026: Chris, 'Just go for the Mac Mini suggestions'
    rows = build_rows(conn, area, entries, motion_entries, automatic)

    label = names.get(area, "area-{0}".format(area))
    import re
    slug = re.sub(r"[^a-z0-9]+", "-", label.lower()).strip("-")
    positional = [a for a in sys.argv[sys.argv.index("--area") + 2:]
                  if not a.startswith("--")]
    path = positional[0] if positional else os.path.join(
        ROOT, "data", "5ca", "sp-5ca-{0}-{1}.csv".format(
            slug, datetime.date.today().isoformat()))
    os.makedirs(os.path.dirname(path), exist_ok=True)

    with open(path, "w", newline="", encoding="utf-8") as handle:
        w = csv.writer(handle)
        w.writerow(HEADER)
        tally = {c: 0 for c in stance.COLUMNS}
        placed = with_evidence = 0
        for r in rows:
            tally[r["column"]] += 1
            if r["column"] != "0":
                placed += 1
            if r["based_on"] != "no evidence":
                with_evidence += 1
            marks = {c: ("x" if c == r["column"] else "") for c in stance.COLUMNS}
            w.writerow([r["decision_maker"], marks["++"], marks["+"],
                        marks["0"], marks["-"], marks["--"], "",
                        r["based_on"], r["confidence"], r["n_events"], "",
                        " | ".join(r["comments"])[:1800]])
    print("SP 5CA ({0}): {1} MSPs ({2} with evidence, {3} placed) -> {4}".format(
        label, len(rows), with_evidence, placed, path))
    print("  " + "  ".join("{0} x{1}".format(c, tally[c]) for c in stance.COLUMNS))
    print("  {0} automatic verdict(s) from our settled positions (src/vote_verdicts.py) "
          "place at + or - only, never ++ or --; {1} row(s) [AUTOMATIC].".format(
              len(automatic), sum(1 for r in rows if r.get("automatic"))))
    targets = [r for r in rows if r.get("target_shaped")]
    if targets:
        print("\n  TARGET-SHAPED ({0}): chosen acts diverge from the whipped "
              "voting record --".format(len(targets)))
        for r in targets:
            print("     {0}".format(r["decision_maker"][:70]))
        print("  The Target column stays blank: naming them is the tool's "
              "job, choosing\n  them is the campaigner's.")
    total = len(entries) + len(motion_entries)
    if drafts:
        print("\n  {0} of {1} meaning line(s) are still DRAFT; a draft places "
              "nobody\n  until Christopher removes the flag.".format(drafts, total))
    elif total:
        print("\n  All {0} meaning line(s) are human-confirmed: the sheet "
              "places MSPs.".format(total))
    print("  Placement comes only from acts whose meaning a human confirmed.")
    print("  Never posted anywhere.")
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
