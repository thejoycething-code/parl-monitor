#!/usr/bin/env python3
"""Provincial and territorial member profiles (10 November 2026).

    python3 tools/prov_profiles.py                 # every built province
    python3 tools/prov_profiles.py --prov on yt    # some
    python3 tools/prov_profiles.py --db /tmp/x.db --out /tmp/profiles

Chris, 10 November 2026: "Fix the blocked or held and smaller gaps", among
them the provincial profiles held until the federal launch. One Markdown
profile per provincial member WITH A RECORD ON OUR GROUND, from the store
alone (nothing fetched), written to profiles/ca-prov/<prov>/, with an index
per legislature and one over them all. The staff site serves them under
/ca/members/<prov>/ (src/country_pages.py) and the Canada 5CA issues page
links a provincial member's name to their profile where one exists.

WHAT A PROFILE HOLDS, as the federal ones do (src/member_profiles.py):
  * identity: the name, party and riding the legislature's roster gives,
    sitting or former, and the member's page on the legislature's own site;
  * terms: each Legislature the store holds them in, with the party and
    riding of that term (prov_member_terms), the source named;
  * 5CA placement per area, exactly as the provincial sheets place them
    (tools/prov_5ca.build_rows: the same readings, caps and amendments), with
    what it rests on; an area with no placement is left out;
  * every recorded position on a division on our ground that passed the
    tally check, verbatim ("Yea", "Nay"), with the party at the vote where
    a dated term gives it. A division whose tally failed is never shown
    against anyone (the sheets' rule);
  * the debates on our ground they spoke in (prov_speeches): date, debate,
    how many of their speeches, the areas, a short excerpt and the link.
    Activity, not a stance.
Nothing personal is stored or shown: no birth, family, address or photo.

Consensus legislatures (none built) and PEI (not collected) have none.
"""

from __future__ import annotations

import argparse
import datetime
import importlib.util
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import ca_5ca_issues as issues, db, intel  # noqa: E402
from src import member_profiles as mp  # noqa: E402
from src import prov_store as ps  # noqa: E402

OUT_DIR = os.path.join(ROOT, "profiles", "ca-prov")
PROVS = tuple(sorted(issues.LEGISLATURES))
EXCERPT = 160


def _prov_5ca():
    spec = importlib.util.spec_from_file_location("prov_5ca_tool", os.path.join(ROOT, "tools", "prov_5ca.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _areas(raw):
    try:
        return [int(a) for a in json.loads(raw or "[]")]
    except (TypeError, ValueError):
        return []


def _area_words(areas, names):
    return ", ".join(names.get(a, str(a)).lower() for a in areas) or ""


def placements(conn, prov, names, excluded, tool=None):
    """{member_key: [(area, column, based_on, confidence)]} as the sheets place them."""
    tool = tool or _prov_5ca()
    entries = tool.load_stance(tool.STANCE_PATH, "divisions")
    bill_entries = tool.load_stance(tool.STANCE_PATH, "bills")
    from src import readings5ca as r5
    automatic = r5.automatic_verdicts(conn, "prov")
    out = {}
    for area in sorted(a for a in names if a not in excluded):
        rows, _t, _u, _v = tool.build_rows(conn, prov, area, entries, bill_entries, automatic=automatic)
        for r in rows:
            if r["column"] != "0":
                out.setdefault(r["key"], []).append((area, r["column"], r["based_on"], r["confidence"]))
    return out


def votes(conn, prov, tool=None):
    """{member_key: [vote row]} on trusted recorded divisions with areas,
    less those a reading found are a TAXONOMY FALSE POSITIVE (left off the
    5CA sheets too, prov_5ca.false_positive)."""
    tool = tool or _prov_5ca()
    entries = tool.load_stance(tool.STANCE_PATH, "divisions")
    out = {}
    for r in conn.execute(
            "SELECT v.member_key, v.position, v.party_at_vote, d.division_key, d.date, d.question, "
            "d.stage, d.vote_on, d.result, d.yeas, d.nays, d.bill_key, d.source_url, d.areas, d.tally_note, "
            "b.number, b.title_en FROM prov_votes v JOIN prov_divisions d ON d.division_key = v.division_key "
            "LEFT JOIN prov_bills b ON b.bill_key = d.bill_key "
            "WHERE d.prov=? AND d.kind='recorded' AND d.positions_ok=1 AND v.member_key IS NOT NULL "
            "ORDER BY d.date DESC, d.division_key DESC", (prov,)):
        if _areas(r["areas"]) and not tool.false_positive(entries.get(r["division_key"])):
            mine = out.setdefault(r["member_key"], [])
            if any(v["division_key"] == r["division_key"] for v in mine):
                continue                 # printed twice on one side (one member unknown)
            mine.append(dict(r))
    return out


def speeches(conn, prov):
    """{member_key: [debate group]}: one row per member per day per debate."""
    groups = {}
    for s in conn.execute("SELECT member_key, date, subject, rubric, excerpt, areas, source_url, seq "
                          "FROM prov_speeches WHERE prov=? AND member_key IS NOT NULL "
                          "ORDER BY date DESC, sitting_key, seq", (prov,)):
        k = (s["member_key"], s["date"], s["subject"] or s["rubric"] or "")
        g = groups.setdefault(k, {"date": s["date"], "debate": k[2], "n": 0, "areas": [],
                                  "excerpt": None, "url": s["source_url"]})
        g["n"] += 1
        for a in _areas(s["areas"]):
            if a not in g["areas"]:
                g["areas"].append(a)
        if not g["excerpt"] and s["excerpt"]:
            g["excerpt"] = s["excerpt"]
    out = {}
    for (key, _d, _s), g in groups.items():
        out.setdefault(key, []).append(g)
    return out


def terms(conn, prov):
    out = {}
    for t in conn.execute("SELECT member_key, legislature, party, riding, start, end, source "
                          "FROM prov_member_terms WHERE prov=? ORDER BY legislature, start", (prov,)):
        out.setdefault(t["member_key"], []).append(dict(t))
    return out


def _vote_line(v):
    bill = "Bill {0}".format(v["number"]) if v.get("number") else ""
    what = " ".join(x for x in (bill, (v["title_en"] or "")[:70] if bill else "",
                                v["stage"] or v["vote_on"] or "") if x)
    what = what or " ".join((v["question"] or "").split())[:110]
    label = "{0} ({1}, {2}-{3})".format(mp.md(what), mp.md(v["result"] or "result not recorded"),
                                        v["yeas"], v["nays"])
    return "[{0}]({1})".format(label, v["source_url"]) if v["source_url"] else label


def profile(prov, m, fname, member_terms, places, member_votes, member_speeches, names):
    leg, _plural, title, seat_word = issues.LEGISLATURES[prov]
    province = issues.PROVINCE[prov]
    lines = ["# {0}".format(mp.md(m["name"] or m["member_key"])), "",
             "{0}, {1}. From the parliamentary monitor's store; positions are as the record gives "
             "them. Index: [{2} members](index.md).".format(province, leg, province), "",
             "- **Party:** {0}; latest seen in the member list".format(mp.md(m["party"] or "not recorded")),
             "- **{0}:** {1}".format(seat_word[:1].upper() + seat_word[1:], mp.md(m["riding"] or "not recorded")),
             "- **Status:** {0}".format({1: "sitting, on the legislature's current list",
                                          0: "former member"}.get(m["sitting"], "not recorded")),
             "- **Role:** {0}".format(title)]
    if m["page_url"] and str(m["page_url"]).startswith("http"):
        lines.append("- **Legislature's page:** [{0}]({1})".format(mp.md(m["name"] or ""), m["page_url"]))
    lines.append("- **Source id:** `{0}`".format(m["member_key"]))
    if member_terms:
        lines += ["", "## Terms", "",
                  "Each Legislature the store holds them in, as its source gives the party and seat "
                  "(a roster or member page; an undated party is the list's, not dated at any vote).", ""]
        seen = set()
        for t in member_terms:
            row = (t["legislature"], t["party"], t["riding"], t["start"], t["end"])
            if row in seen:
                continue
            seen.add(row)
            span = ""
            if t["start"] or t["end"]:
                span = "; {0} to {1}".format(mp.date_long(t["start"]) if t["start"] else "?",
                                             mp.date_long(t["end"]) if t["end"] else "now")
            lines.append("- {0}: {1}, {2}{3} ({4})".format(
                "{0}th Legislature".format(t["legislature"]) if t["legislature"] else "Legislature not recorded",
                mp.md(t["party"] or "party not recorded"), mp.md(t["riding"] or "seat not recorded"),
                span, t["source"] or "source not recorded"))
    if places:
        lines += ["", "## 5CA placement", ""]
        for area, column, based, conf in places:
            lines.append("- {0} ({1}): **{2}**: {3}{4}.".format(
                names.get(area, area), province, column, based, "; " + conf if conf else ""))
        lines.append("- From the provincial sheets (data/5ca/prov-5ca-{0}-*.csv, tools/prov_5ca.py).".format(prov))
    if member_votes:
        counts = {}
        for v in member_votes:
            counts[v["position"]] = counts.get(v["position"], 0) + 1
        lines += ["", "## Votes on our ground ({0})".format(len(member_votes)), "",
                  "Recorded positions ({0}): {1}. Only divisions whose printed totals match the names "
                  "read (or, marked \\*, fall one member short) are shown.".format(len(member_votes), ", ".join(
                      "“{0}” {1}".format(k, n) for k, n in sorted(counts.items(), key=lambda x: -x[1]))), "",
                  "| Date | Position | Party at the vote | Vote | Areas |", "|---|---|---|---|---|"]
        for v in member_votes:
            party = "{0} (at the vote)".format(mp.md(v["party_at_vote"])) if v["party_at_vote"] \
                else "not dated at the vote"
            lines.append("| {0} | {1} | {2} | {3} | {4} |".format(
                mp.date_long(v["date"]), v["position"], party,
                _vote_line(v) + (" \\" + ps.PARTIAL if ps.is_partial(v.get("tally_note")) else ""),
                _area_words(_areas(v["areas"]), names)))
        if any(ps.is_partial(v.get("tally_note")) for v in member_votes):
            lines += ["", ps.PARTIAL_FOOTNOTE.replace("*", "\\*", 1)]
    if member_speeches:
        lines += ["", "## Debates on our ground they spoke in ({0})".format(len(member_speeches)), "",
                  "Each day's debate on our ground where the Hansard names them as a speaker, with how "
                  "many of the speeches stored were theirs. Activity, not a stance; the words are at the link.",
                  "", "| Date | Debate | Their speeches | Areas | Excerpt |", "|---|---|---|---|---|"]
        for g in member_speeches:
            debate = mp.md(g["debate"] or "debate not named")[:100]
            if g["url"]:
                debate = "[{0}]({1})".format(debate, g["url"])
            lines.append("| {0} | {1} | {2} | {3} | {4} |".format(
                mp.date_long(g["date"]), debate, g["n"], _area_words(g["areas"], names),
                mp.md(" ".join((g["excerpt"] or "").split())[:EXCERPT])))
    return "\n".join(lines) + "\n"


def build(conn, prov, names, excluded, tool=None):
    """({file name: markdown}, index markdown, counts)."""
    leg, plural, _title, seat_word = issues.LEGISLATURES[prov]
    province = issues.PROVINCE[prov]
    members = [dict(r) for r in conn.execute("SELECT * FROM prov_members WHERE prov=? ORDER BY surname, name",
                                             (prov,))]
    pl = placements(conn, prov, names, excluded, tool)
    vs, sp, tm = votes(conn, prov, tool), speeches(conn, prov), terms(conn, prov)
    files, rows, used = {}, [], set()
    for m in members:
        key = m["member_key"]
        if not (pl.get(key) or vs.get(key) or sp.get(key)):
            continue
        fname = "{0}-{1}.md".format(mp.slug(m["name"] or key, 50), mp.slug(str(key), 30))
        while fname in used:
            fname = fname[:-3] + "-x.md"
        used.add(fname)
        files[fname] = profile(prov, m, fname, tm.get(key), pl.get(key), vs.get(key), sp.get(key), names)
        rows.append((m, fname, len(vs.get(key) or []), len(sp.get(key) or []), len(pl.get(key) or [])))
    rows.sort(key=lambda x: (not x[0]["sitting"], (x[0]["surname"] or x[0]["name"] or "").lower()))
    index = ["# {0}: member profiles".format(province), "",
             "{0}. One profile per member with a record on our ground: a placement on a 5CA sheet, a "
             "recorded vote on a division on our ground, or a speech in a debate on our ground. Sitting "
             "members first. [Every legislature](../index.md).".format(leg), "",
             "| Member | Party | {0} | Status | Placements | Votes | Debates |".format(
                 seat_word[:1].upper() + seat_word[1:]), "|---|---|---|---|---|---|---|"]
    for m, fname, nv, ns, npl in rows:
        index.append("| [{0}]({1}) | {2} | {3} | {4} | {5} | {6} | {7} |".format(
            mp.md(m["name"] or m["member_key"]), fname, mp.md(m["party"] or ""), mp.md(m["riding"] or ""),
            "sitting" if m["sitting"] else "former", npl, nv, ns))
    if not rows:
        index.append("| No member has a record on our ground yet. | | | | | | |")
    return files, "\n".join(index) + "\n", {"profiles": len(files), "plural": plural}


def write(out_dir, prov, files, index):
    d = os.path.join(out_dir, prov)
    os.makedirs(d, exist_ok=True)
    for old in os.listdir(d):
        if old.endswith(".md") and old not in files and old != "index.md":
            os.remove(os.path.join(d, old))
    for name, text in files.items():
        with open(os.path.join(d, name), "w", encoding="utf-8") as h:
            h.write(text)
    with open(os.path.join(d, "index.md"), "w", encoding="utf-8") as h:
        h.write(index)


def write_top(out_dir, counts):
    lines = ["# Canada's provinces and territories: member profiles", "",
             "The provincial and territorial legislatures the monitor collects, one profile per member "
             "with a record on our ground. Prince Edward Island is not collected (its site answers with a "
             "CAPTCHA, which we never get round); the Northwest Territories and Nunavut are consensus "
             "legislatures, skipped by decision.", "",
             "| Legislature | Profiles |", "|---|---|"]
    for prov in sorted(counts, key=lambda p: issues.PROVINCE[p]):
        lines.append("| [{0}]({1}/index.md) | {2} |".format(issues.PROVINCE[prov], prov, counts[prov]))
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "index.md"), "w", encoding="utf-8") as h:
        h.write("\n".join(lines) + "\n")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--prov", nargs="*", default=list(PROVS))
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--out", default=OUT_DIR)
    args = ap.parse_args(argv)
    import yaml
    with open(os.path.join(ROOT, "config", "stance_overrides.yaml"), encoding="utf-8") as h:
        excluded = {int(a) for a in (yaml.safe_load(h) or {}).get("excluded_from_5ca") or []}
    names = intel.area_names(os.path.join(ROOT, "config", "taxonomy.yaml"))
    conn = db.init_db(db.connect(args.db))
    tool = _prov_5ca()
    counts = {}
    for prov in args.prov:
        if prov not in issues.LEGISLATURES:
            print("{0}: not a built legislature".format(prov))
            continue
        files, index, c = build(conn, prov, names, excluded, tool)
        write(args.out, prov, files, index)
        counts[prov] = c["profiles"]
        print("{0}: {1} profile(s)".format(prov, c["profiles"]))
    done = {p: len([f for f in os.listdir(os.path.join(args.out, p)) if f != "index.md"])
            for p in PROVS if os.path.isdir(os.path.join(args.out, p))}
    write_top(args.out, done)
    print("Generated {0}.".format(datetime.date.today().isoformat()))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
