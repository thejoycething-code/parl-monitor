"""The Evaluate stage of a Campaigns Brief, pre-filled (rulebook section 35, update mode).

    python3 tools/brief_evaluate.py --due
        # Monday publish: list the briefs whose campaign has closed, and fill
        # every one that has its petition linked
    python3 tools/brief_evaluate.py --slug bill-hospice-funding-bill --petition 17165 \\
        [--petition 17166] [--asana-project URL] [--evaluate-task URL] [--copy-doc URL]
        # link a brief to its petition(s) and links, then fill it
    python3 tools/brief_evaluate.py --slug SLUG --closed
        # mark a non-bill brief's campaign closed (a bill's closes itself
        # through the board: tools/brief_stage_updates.py)

Chris, 22 November 2026 ("Build 2"). The Evaluate half of the brief is the
half that almost never gets filled in. Section 35 says what a machine may
do once the campaign closes, and this does exactly that and no more:

  * PRE-FILL THE NUMBERS: total emails sent, total signatures, new members,
    reactivated members, acquisition % (new members / signatures), total EUR
    raised, from campaign_performance (Max's figures, tools/
    log_campaign_performance.py) first, else the Looker export
    (looker_campaigns, data/looker/en_gb_campaigns.tsv). Several petitions
    sum. Money from a Looker row started on or after MONEY_COMPLETE_BEFORE
    is left blank with the reason (docs/campaign-benchmarks.md): never a
    figure known to be incomplete.
  * THE LINKS: Asana project, Asana Evaluate task, copy-package Doc, as given
    with --asana-project, --evaluate-task, --copy-doc. The Bluebook link has
    no source in the repo, so it stays for the campaigner.
  * DRAFT THE TIMELINE OF MAJOR ACTIONS, marked DRAFT: for a bill, every stage
    sitting from uk_bill_stages between the brief and the close.
  * NEVER the judgement fields (political impact, won the fight, media,
    politicians, delivery, good decision, practices, improvements,
    conclusions, other comments, moving forward), EUR spent, or the cost of
    offline actions. They are written as [CAMPAIGNER] markers.

Writes briefs/<slug>-evaluate.md and briefs/<slug>-evaluate.csv (the
Evaluate rows in the Brief's order, value and source), never the brief
itself, and comments the summary on the brief's Asana review task once.
A refill after new figures arrive rewrites the two evaluate files only.
"""

from __future__ import annotations

import argparse
import csv
import datetime
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]

from src import db, publish  # noqa: E402

BRIEFS_DIR = os.path.join(ROOT, "briefs")
CAMPAIGNER = "[CAMPAIGNER]"

# Section 35's judgement cells and the two cost cells: never filled.
NEVER_FILLED = {
    "Total € spent", "Cost of the offline actions", "Political impact evaluation",
    "Did you win the political fight?", "Did the media talk about the campaign?",
    "Did any politician talk about the campaign?", "Did you deliver the signatures?",
    "How did you deliver the signatures?", "Was it a good decision to run this campaign?",
    "Other comments", "Moving forward",
}


def _rows():
    import make_briefs
    return list(make_briefs.EVALUATE_ROWS), make_briefs.MONEY_COMPLETE_BEFORE


def ensure(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS brief_evaluate ("
                 "slug TEXT PRIMARY KEY, petitions TEXT, asana_project TEXT, evaluate_task TEXT, "
                 "copy_doc TEXT, closed_at TEXT, filled_at TEXT, commented_at TEXT)")
    conn.commit()


def link(conn, slug, petitions=(), asana_project=None, evaluate_task=None, copy_doc=None, closed=None):
    ensure(conn)
    row = conn.execute("SELECT petitions, asana_project, evaluate_task, copy_doc, closed_at "
                       "FROM brief_evaluate WHERE slug = ?", (slug,)).fetchone()
    have = json.loads(row[0]) if row and row[0] else []
    pids = sorted({int(p) for p in list(have) + list(petitions)})
    conn.execute("INSERT INTO brief_evaluate (slug, petitions, asana_project, evaluate_task, copy_doc, closed_at) "
                 "VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT(slug) DO UPDATE SET petitions = excluded.petitions, "
                 "asana_project = COALESCE(excluded.asana_project, asana_project), "
                 "evaluate_task = COALESCE(excluded.evaluate_task, evaluate_task), "
                 "copy_doc = COALESCE(excluded.copy_doc, copy_doc), "
                 "closed_at = COALESCE(closed_at, excluded.closed_at)",
                 (slug, json.dumps(pids), asana_project, evaluate_task, copy_doc, closed))
    conn.commit()


def closed_briefs(conn):
    """{slug: closed date} for every brief whose campaign has closed: a bill
    brief whose bill closed on the board, or one marked --closed."""
    ensure(conn)
    out = {}
    has_watch = conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'brief_stage_watch'").fetchone()
    if has_watch:
        for slug, when in conn.execute("SELECT slug, updated_at FROM brief_stage_watch WHERE status = 'closed'"):
            out[slug] = when
    for slug, when in conn.execute("SELECT slug, closed_at FROM brief_evaluate WHERE closed_at IS NOT NULL"):
        out.setdefault(slug, when)
    rejected = {r[0] for r in conn.execute("SELECT slug FROM brief_log WHERE status = 'rejected'")}
    return {s: w for s, w in out.items() if s not in rejected}


def figures(conn, pids, money_before):
    """(numbers dict, sources list, notes list), summed over the petitions."""
    nums = {"signatures": 0, "new_members": 0, "reactivated": 0, "raised": 0.0, "emails": 0}
    have = {k: False for k in nums}
    sources, notes = [], []
    for pid in pids:
        cp = conn.execute("SELECT signatures, new_members, reactivated, raised_eur FROM campaign_performance "
                          "WHERE petition_id = ?", (pid,)).fetchone()
        lk = conn.execute("SELECT signatures, new_members, otd_eur, md_eur, sent_emails, start_date, program "
                          "FROM looker_campaigns WHERE program LIKE ?", ("%-{0}-%".format(pid),)).fetchone()
        if not cp and not lk:
            notes.append("petition {0}: in neither campaign_performance nor the Looker export".format(pid))
            continue
        if cp:
            sources.append("petition {0}: campaign_performance".format(pid))
            for k, v in (("signatures", cp[0]), ("new_members", cp[1]), ("reactivated", cp[2]), ("raised", cp[3])):
                if v is not None:
                    nums[k] += v
                    have[k] = True
        if lk:
            sources.append("petition {0}: Looker {1}".format(pid, lk[6]))
            if not cp:
                for k, v in (("signatures", lk[0]), ("new_members", lk[1])):
                    if v is not None:
                        nums[k] += v
                        have[k] = True
                if (lk[5] or "") >= money_before:
                    notes.append("petition {0}: money left blank, Looker donation figures are incomplete "
                                 "for campaigns started on or after {1} (docs/campaign-benchmarks.md)".format(
                                     pid, money_before))
                    nums["_money_withheld"] = True
                else:
                    money = (lk[2] or 0) + (lk[3] or 0)
                    nums["raised"] += money
                    have["raised"] = True
            if lk[4] is not None:
                nums["emails"] += lk[4]
                have["emails"] = True
    if nums.pop("_money_withheld", False):
        have["raised"] = False
    return {k: (nums[k] if have[k] else None) for k in nums}, sources, notes


def timeline(conn, slug):
    """[(date, action, comment)] DRAFT rows: a bill brief's stage sittings
    from when the brief was written to now."""
    watch = conn.execute("SELECT bill_id FROM brief_stage_watch WHERE slug = ?", (slug,)).fetchone() \
        if conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'brief_stage_watch'").fetchone() else None
    since = (conn.execute("SELECT generated_at FROM brief_log WHERE slug = ?", (slug,)).fetchone() or [""])[0] or ""
    if not watch or not watch[0] or not conn.execute(
            "SELECT 1 FROM sqlite_master WHERE name = 'uk_bill_stages'").fetchone():
        return []
    out = []
    for desc, house, sittings in conn.execute(
            "SELECT description, house, sittings FROM uk_bill_stages WHERE bill_id = ?", (watch[0],)):
        for d in json.loads(sittings or "[]"):
            if d[:10] >= since[:10]:
                out.append((d[:10], "{0} ({1})".format(desc, house) if house else desc,
                            "DRAFT from the bill's stages; add our actions"))
    return sorted(set(out))


def values(conn, slug, pids, links, money_before):
    nums, sources, notes = figures(conn, pids, money_before)
    acq = None
    if nums["signatures"] and nums["new_members"] is not None:
        acq = "{0:.1f}%".format(100.0 * nums["new_members"] / nums["signatures"])
    src = "; ".join(sources) or "no figures yet"
    got = {
        "Number of total emails sent for this campaign": (nums["emails"], src),
        "Total Signatures": (nums["signatures"], src),
        "New List Members": (nums["new_members"], src),
        "Reactivated Members": (nums["reactivated"], src),
        "Acquired %": (acq, "new members / signatures"),
        "Total € raised": (None if nums["raised"] is None else round(nums["raised"], 2), src),
        "Asana link related to this campaign": (links.get("asana_project"), "given"),
        "Asana link to the Evaluate task": (links.get("evaluate_task"), "given"),
        "Google Doc link to the wording copy package": (links.get("copy_doc"), "given"),
    }
    return got, notes


def fill(conn, slug, today, secrets=None, transport=None, log=print):
    labels, money_before = _rows()
    row = conn.execute("SELECT petitions, asana_project, evaluate_task, copy_doc, commented_at "
                       "FROM brief_evaluate WHERE slug = ?", (slug,)).fetchone()
    pids = json.loads(row[0]) if row and row[0] else []
    links = {"asana_project": row[1], "evaluate_task": row[2], "copy_doc": row[3]} if row else {}
    got, notes = values(conn, slug, pids, links, money_before)
    tl = timeline(conn, slug)
    subject = (conn.execute("SELECT subject FROM brief_log WHERE slug = ?", (slug,)).fetchone() or [slug])[0]

    os.makedirs(BRIEFS_DIR, exist_ok=True)
    csv_path = os.path.join(BRIEFS_DIR, slug + "-evaluate.csv")
    with open(csv_path, "w", encoding="utf-8", newline="") as handle:
        w = csv.writer(handle)
        w.writerow(["Evaluate", "Value", "Source"])
        for label in labels:
            if label in got and got[label][0] not in (None, ""):
                w.writerow([label, got[label][0], got[label][1]])
            else:
                w.writerow([label, CAMPAIGNER, "never machine-filled (rulebook section 35)"
                            if label in NEVER_FILLED else "not in the monitor's data"])
        w.writerow([])
        w.writerow(["Timeline of Major Actions (DRAFT)", "", ""])
        for d, action, comment in tl:
            w.writerow([d, action, comment])

    md = ["# Evaluate: {0}".format(subject), "",
          "Pre-filled {0} by tools/brief_evaluate.py under rulebook section 35: numbers and links only. "
          "Every judgement cell is yours.".format(today), "",
          "Petitions linked: {0}".format(", ".join(str(p) for p in pids) or "none yet (link with --petition)"), ""]
    md += ["| Evaluate | Value |", "|---|---|"]
    for label in labels:
        v = got.get(label, (None,))[0]
        md.append("| {0} | {1} |".format(label, CAMPAIGNER if v in (None, "") else v))
    if notes:
        md += ["", "Notes:"] + ["- " + n for n in notes]
    md += ["", "## Timeline of Major Actions (DRAFT: edit before use)", ""]
    md += ["- {0}: {1}".format(d, a) for d, a, _c in tl] or ["- [CAMPAIGNER] no stage history for this subject"]
    with open(os.path.join(BRIEFS_DIR, slug + "-evaluate.md"), "w", encoding="utf-8") as handle:
        handle.write("\n".join(md) + "\n")

    conn.execute("UPDATE brief_evaluate SET filled_at = ? WHERE slug = ?", (today, slug))
    filled = [k for k, (v, _s) in got.items() if v not in (None, "")]
    log("  {0}: evaluate pre-filled ({1} cell(s), {2} timeline row(s)){3}".format(
        slug, len(filled), len(tl), "; " + "; ".join(notes) if notes else ""))
    gid = (conn.execute("SELECT asana_gid FROM brief_log WHERE slug = ?", (slug,)).fetchone() or [None])[0]
    if secrets is not None and gid and row and not row[4] and pids:
        text = ("Evaluate stage pre-filled from the monitor: {0} signatures, {1} new members{2}. "
                "Files: briefs/{3}-evaluate.md and .csv. Judgement cells, EUR spent and offline costs "
                "are left for you (rulebook section 35).").format(
                    got["Total Signatures"][0] if got["Total Signatures"][0] is not None else "no",
                    got["New List Members"][0] if got["New List Members"][0] is not None else "no",
                    ", acquisition {0}".format(got["Acquired %"][0]) if got["Acquired %"][0] else "", slug)
        res = publish.asana_comment(secrets, gid, text, transport=transport)
        if res.get("story_gid"):
            conn.execute("UPDATE brief_evaluate SET commented_at = ? WHERE slug = ?", (today, slug))
    conn.commit()
    return filled


def due(conn, today, secrets=None, transport=None, log=print):
    closed = closed_briefs(conn)
    linked = {r[0]: json.loads(r[1] or "[]") for r in conn.execute("SELECT slug, petitions FROM brief_evaluate")}
    waiting = 0
    for slug in sorted(closed):
        if linked.get(slug):
            fill(conn, slug, today, secrets=secrets, transport=transport, log=log)
        else:
            waiting += 1
            log("  {0}: campaign closed {1}; link its petition to evaluate: "
                "python3 tools/brief_evaluate.py --slug {0} --petition ID".format(slug, closed[slug]))
    log("brief evaluate: {0} closed, {1} waiting for a petition id".format(len(closed), waiting))
    return closed


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--due", action="store_true")
    ap.add_argument("--slug")
    ap.add_argument("--petition", action="append", type=int, default=[])
    ap.add_argument("--asana-project")
    ap.add_argument("--evaluate-task")
    ap.add_argument("--copy-doc")
    ap.add_argument("--closed", action="store_true", help="mark this brief's campaign closed today")
    args = ap.parse_args(argv)
    if not args.due and not args.slug:
        ap.error("--due or --slug")
    conn = db.connect(os.path.join(ROOT, "data", "parl-monitor.db"))
    ensure(conn)
    today = datetime.date.today().isoformat()
    secrets = publish.load_secrets()
    if args.slug:
        if not conn.execute("SELECT 1 FROM brief_log WHERE slug = ?", (args.slug,)).fetchone():
            ap.error("{0} is not in brief_log".format(args.slug))
        link(conn, args.slug, args.petition, args.asana_project, args.evaluate_task, args.copy_doc,
             closed=today if args.closed else None)
        fill(conn, args.slug, today, secrets=secrets)
    if args.due:
        due(conn, today, secrets=secrets)
    return 0


if __name__ == "__main__":
    sys.exit(main())
