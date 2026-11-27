"""Member profiles for the MCP from the Politician Profiles data (13 November 2026).

    from src import mcp_profiles
    done = mcp_profiles.write("data/mcp-profiles", conn, today, "partner_site")

    python3 tools/mcp_profiles.py            # before tools/mcp_sync.py (jobs/mcp-sync.sh)

WHY. The MCP's get_member returns a written profile from profiles/<cc>/*.md
(src/member_profiles.py), which covers 27 countries but not the UK, the
devolved chambers, the US, Ireland or Australia: their profiles exist only as
the staff site's HTML pages, built at deploy (src/politicians.py,
src/country_politicians.py) and never kept. Chris, 13 November 2026: "Build
the MCP profiles." This renders the SAME person records those pages are drawn
from as Markdown, so a profile in the MCP and on the staff site cannot
disagree, into data/mcp-profiles/<cc>/ (ignored by git; tools/mcp_sync.py
reads it beside profiles/).

    uk   MPs and peers          src/politicians.gather (slugs mps, peers)
    sp   MSPs                   the same (msps)
    sd   Members of the Senedd  the same (ms)
    ni   MLAs                   the same (mlas)
    us   Representatives, Senators   src/country_politicians.gather("us")
    ie   TDs, Senators               ... ("ie")
    au   MPs, Senators               ... ("au")

WHAT A PROFILE HOLDS: identity (chamber, party, seat), the 5CA placements
the staff pages show, how they voted on our ground per issue, every recorded
vote on our ground (with us / against us, AUTOMATIC where the verdict is not
signed off, against their party's majority), what they said on our ground
(speeches, questions, EDMs, with links, never full answers), committees and
groups, service and the declared-interests link, and the Wikipedia summary
where the bios pull has one. Nothing personal beyond what the pages show; no
contact details.

Read-only on the store. No fetch, no AI call.
"""

from __future__ import annotations

import os
import re
import shutil

from src import politicians as pol

# The chambers each MCP country takes from src/politicians.gather.
UK_CODES = {"uk": "uk", "sp": "sp", "sd": "sd", "ni": "ni"}
COUNTRY_CODES = ("us", "ie", "au")
MAX_VOTES = 200            # newest first; the count of the rest is stated
MAX_EVENTS = 25


def _cell(text):
    return re.sub(r"\s+", " ", str(text or "")).replace("|", "/").strip()


def file_name(slug, key):
    return "{0}-{1}.md".format(slug, re.sub(r"[^A-Za-z0-9._-]+", "-", str(key)).strip("-"))


def render(person, chamber, today):
    """One profile as Markdown."""
    p = person
    out = ["# " + (p.get("name") or "?"), ""]
    who = [chamber.get("title") or chamber.get("label") or ""]
    if p.get("party"):
        who.append(p["party"])
    if p.get("seat"):
        who.append(p["seat"])
    out.append(", ".join(x for x in who if x) + ".")
    if p.get("sitting") is False:
        out.append("Not sitting now.")
    f = p.get("facts") or {}
    if f.get("since"):
        out.append("Serving since {0}.".format(f["since"]))
    out += ["", "_Profile from the Parliamentary Monitor's store, as of {0}. Placements and "
            "AUTOMATIC verdicts are drafts while the scoring is reworked._".format(today), ""]

    chips = p.get("chips") or []
    if chips:
        out += ["## 5CA placement", ""]
        out += ["- {0}: {1}".format(_cell(a), _cell(c)) for a, c in chips]
        out.append("")

    pos = pol.positions(p)
    if pos:
        out += ["## How they voted on our issues", "",
                "| Issue | Record | With us | Against us |", "|---|---|---|---|"]
        out += ["| {0} | {1} | {2} | {3} |".format(_cell(a), _cell(w), g, b) for a, w, g, b, _m in pos]
        out.append("")

    votes = p.get("votes") or []
    out += ["## Votes on our ground", ""]
    if not votes:
        out += ["No recorded vote on our ground in the store.", ""]
    else:
        out.append("{0} vote(s): {1} with us, {2} against us, {3} against their party's majority.{4}".format(
            len(votes), p.get("good", 0), p.get("bad", 0), p.get("rebels", 0),
            " Verdicts marked AUTOMATIC are read from our settled positions, not signed off."
            if p.get("auto") else ""))
        out += ["", "| Date | Bill | Stage | Vote | Party at the vote | Verdict | Link |",
                "|---|---|---|---|---|---|---|"]
        for v in votes[:MAX_VOTES]:
            verdict = {"good": "with us", "bad": "against us"}.get(v.get("v"), "")
            if verdict and v.get("auto"):
                verdict += " (AUTOMATIC)"
            if v.get("reb"):
                verdict = (verdict + "; " if verdict else "") + "against their party's majority"
            out.append("| {0} | {1} | {2} | {3} | {4} | {5} | {6} |".format(
                _cell(v.get("d")), _cell(v.get("bill")), _cell(v.get("stage")), _cell(v.get("word")),
                _cell(v.get("party")), verdict, v.get("u") or ""))
        if len(votes) > MAX_VOTES:
            out.append("")
            out.append("{0} older vote(s) not listed.".format(len(votes) - MAX_VOTES))
        out.append("")
        whip = p.get("whip") or {}
        defied = whip.get("defied") or []
        if defied:
            out += ["Went against their party's line on: " + "; ".join(
                "{0} ({1})".format(_cell(t), _cell(d)) for d, t, _party in defied[:MAX_EVENTS]) + ".", ""]

    events = p.get("events") or {}
    for kind, label in (("debate", "Speeches on our ground"), ("pq", "Written questions on our ground"),
                        ("edm", "Early day motions on our ground")):
        rows = events.get(kind) or []
        if not rows:
            continue
        out += ["## " + label, ""]
        for d, line, u in rows[:MAX_EVENTS]:
            out.append("- {0}: {1}{2}".format(_cell(d), _cell(line), " ({0})".format(u) if u else ""))
        if len(rows) > MAX_EVENTS:
            out.append("- and {0} more".format(len(rows) - MAX_EVENTS))
        out.append("")
    said = p.get("said") or []
    if said:
        out += ["## In their words", ""]
        for q in said[:10]:
            text, d, topic = (list(q) + [None, None, None])[:3]
            out.append('- {0}, {1}: "{2}"'.format(_cell(d), _cell(topic), _cell(text)[:400]))
        out.append("")

    if p.get("on_record"):
        from src import on_record
        out += ["## Said versus voted", "",
                "_Words and the nearest vote on the same subject read as pointing opposite ways "
                "(src/on_record.py). Draft readings: a lead to check, never a charge. "
                + on_record.COVERAGE_NOTE + "_", ""]
        out += on_record.lines(p["on_record"])
        out.append("")
    if p.get("ads"):
        from src import on_record
        out += ["## Paid political ads", ""] + on_record.ad_lines(p["ads"]) + [""]
    if p.get("ad_spend"):
        from src import ad_spend
        out += ["## Election ad spend", ""] + ad_spend.lines(p["ad_spend"]) + [""]
    if p.get("fec_media"):
        from src import ad_spend
        out += ["## Campaign advertising", ""] + ad_spend.fec_lines(p["fec_media"]) + [""]
    if p.get("lobbying"):
        from src import lobbying
        out += ["## Lobbied", ""] + lobbying.lines(p["lobbying"]) + [""]

    com, grp = f.get("com") or [], f.get("grp") or []
    if com or grp:
        out += ["## Committees and groups", ""]
        out += ["- " + _cell(c) for c in com] + ["- " + _cell(g) for g in grp]
        out.append("")
    served, parties = f.get("served") or [], f.get("parties") or []
    if served or parties:
        out += ["## Service", ""]
        for a, b, seat in served:
            out.append("- {0}: {1} to {2}".format(_cell(seat), a or "?", b or "now"))
        for name, a, b in parties:
            out.append("- Party: {0}, {1} to {2}".format(_cell(name), a or "?", b or "now"))
        out.append("")
    if f.get("int"):
        n, url = (list(f["int"]) + [None, None])[:2]
        out += ["## Declared interests", "", "{0} entr{1} in the register: {2}".format(
            n, "y" if n == 1 else "ies", url or ""), ""]
    bio = p.get("bio") or {}
    summary = (bio.get("summary") or {}).get("text") if isinstance(bio, dict) else None
    if summary:
        out += ["## Biography", "", _cell(summary) + (" ({0})".format(bio["wiki"]) if bio.get("wiki") else ""), ""]
    return "\n".join(out).rstrip() + "\n"


def gather(conn, today, site_dir):
    """{cc: [(chamber, [person])]} for the MCP countries."""
    from src import country_politicians as cp
    got = {}
    for ch in pol.gather(conn, today, site_dir):
        got.setdefault(UK_CODES[ch["code"]], []).append((ch, ch["people"]))
    for cc in COUNTRY_CODES:
        try:
            for ch in cp.gather(conn, cc, today, site_dir):
                got.setdefault(cc, []).append((ch, ch["people"]))
        except Exception as exc:                            # noqa: BLE001
            print("  [gap] mcp-profiles {0}: not built ({1})".format(cc, exc))
    return got


def _replace(folder, files):
    """Write {name: text} as folder/, all at once."""
    tmp = folder + ".tmp"
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    for name, text in files.items():
        with open(os.path.join(tmp, name), "w", encoding="utf-8") as fh:
            fh.write(text)
    shutil.rmtree(folder, ignore_errors=True)
    os.replace(tmp, folder)


def write_briefs(out_dir, conn, chambers, today, log=print):
    """The one-page briefings (uk-brief/) and the live bills' target lists
    (uk-targets/) for MPs and peers (src/mp_brief.py; 22 November 2026).
    Same file names as the profiles, so a key finds both."""
    from src import mp_brief
    uk = [ch for ch, _people in chambers if ch.get("slug") in ("mps", "peers")]
    mp_brief.attach(conn, uk)
    briefs = {file_name(ch["slug"], p["key"]): mp_brief.brief(p, ch, today) for ch in uk for p in ch["people"]}
    _replace(os.path.join(out_dir, "uk-brief"), briefs)
    lists = {"bill-{0}.md".format(bid): text for bid, (_t, text) in mp_brief.target_lists(conn, uk, today).items()}
    from src import target_outcomes
    lists["outcomes.md"] = target_outcomes.report(conn)
    _replace(os.path.join(out_dir, "uk-targets"), lists)
    from src import target_asks
    _replace(os.path.join(out_dir, "uk-asks"), {"bill-{0}.md".format(bid): text
                                                for bid, text in target_asks.pages(conn, uk).items()})
    from src import response_drafts
    _replace(os.path.join(out_dir, "uk-responses"), response_drafts.pages(conn, today))
    log("mcp-profiles uk: {0} briefing(s), {1} target list(s)".format(len(briefs), len(lists)))
    return len(briefs), len(lists)


def write_us_targets(out_dir, conn, chambers, today, log=print):
    """The US bills' target lists (us-targets/; src/bill_targets.py, 24 November 2026)."""
    from src import bill_targets
    lists = bill_targets.us_lists(conn, chambers, today)
    _replace(os.path.join(out_dir, "us-targets"), lists)
    log("mcp-profiles us: {0} target list(s)".format(len(lists) - 1))
    return len(lists) - 1


def write_country_targets(out_dir, conn, cc, chambers, today, log=print):
    """Canada's, Australia's and Ireland's live bills' target lists (<cc>-targets/;
    src/country_bill_targets.py, 25 November 2026)."""
    from src import country_bill_targets
    lists = country_bill_targets.lists(conn, cc, chambers, today)
    _replace(os.path.join(out_dir, "{0}-targets".format(cc)), lists)
    log("mcp-profiles {0}: {1} target list(s)".format(cc, len(lists) - 1))
    return len(lists) - 1


def write(out_dir, conn, today, site_dir, log=print):
    """Rewrite out_dir/<cc>/ for every MCP country; {cc: profiles written}."""
    done = {}
    got = gather(conn, today, site_dir)
    if got.get("uk"):
        try:
            write_briefs(out_dir, conn, got["uk"], today, log)
        except Exception as exc:                            # noqa: BLE001
            log("  [gap] mcp-profiles uk: briefings not built ({0}); the MCP keeps the last".format(exc))
    if got.get("us"):
        try:
            write_us_targets(out_dir, conn, [ch for ch, _people in got["us"]], today, log)
        except Exception as exc:                            # noqa: BLE001
            log("  [gap] mcp-profiles us: target lists not built ({0}); the MCP keeps the last".format(exc))
    from src import country_bill_targets, country_politicians
    for cc in country_bill_targets.COUNTRIES:
        try:
            # Canada has no MCP profiles (COUNTRY_CODES), only its target lists.
            chambers = ([ch for ch, _people in got[cc]] if got.get(cc)
                        else country_politicians.gather(conn, cc, today, site_dir))
            if chambers:
                write_country_targets(out_dir, conn, cc, chambers, today, log)
        except Exception as exc:                            # noqa: BLE001
            log("  [gap] mcp-profiles {0}: target lists not built ({1}); the MCP keeps the last".format(cc, exc))
    for cc, chambers in got.items():
        folder = os.path.join(out_dir, cc)
        tmp = folder + ".tmp"
        shutil.rmtree(tmp, ignore_errors=True)
        os.makedirs(tmp)
        index = ["# {0} member profiles".format(cc.upper()), "",
                 "| Name | Chamber | Party | Seat | Votes on our ground | With us | Against us | File |",
                 "|---|---|---|---|---|---|---|---|"]
        n = 0
        for ch, people in chambers:
            for p in people:
                name = file_name(ch["slug"], p["key"])
                with open(os.path.join(tmp, name), "w", encoding="utf-8") as fh:
                    fh.write(render(p, ch, today))
                index.append("| {0} | {1} | {2} | {3} | {4} | {5} | {6} | {7} |".format(
                    _cell(p.get("name")), _cell(ch.get("label")), _cell(p.get("party")), _cell(p.get("seat")),
                    len(p.get("votes") or []), p.get("good", 0), p.get("bad", 0), name))
                n += 1
        with open(os.path.join(tmp, "index.md"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(index) + "\n")
        shutil.rmtree(folder, ignore_errors=True)
        os.replace(tmp, folder)
        done[cc] = n
        log("mcp-profiles {0}: {1} profile(s)".format(cc, n))
    return done
