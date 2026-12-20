"""State legislators' records on our issues: one page per state.

Chris, 19 November 2026 ("merge, deploy and continue", after the Congress
profiles of PR #766). Congress has a Politician Profile per member; the fifty
state legislatures have about 7,400 members, and a profile page per member
(about 50 kB even when empty) would add some 300 MB to a staff site already
near Vercel's 1 GB. So each state gets ONE page, with every legislator the
store holds and, for each, their record on our issues:

  votes     how they voted on a roll call on a bill on our ground
            (uss_votes, uss_vote_people);
  bills     the bills on our ground they sponsored or cosponsored
            (uss_sponsors).

    write(site_dir, conn, today) -> {"<st>": legislators}

    /us/state-legislators.html          the index: the fifty states
    /us/state-legislators/<st>.html     one page per state with a roster

ON OUR GROUND means the judge scored the bill 2 or 3 (tools/us_triage.py; 1
is "tangential, background only") or a human put it on
config/watchlist-us-states.yaml. Never a raw keyword hit (CLAUDE.md), so the
pages fill in as the free judge reaches the state bills.

VERDICTS (19 November 2026, Chris: "do all four"). A vote is shown as cast
(Yes, No, Abstain) until its side is read: src/vote_verdicts' "uss" source
puts the state roll calls on the judge's queue, and a verdict, signed
(config/uss_stance.yaml) or automatic (marked *), marks each legislator's
vote with us or against us. Nobody is placed on a 5CA sheet yet. Read-only
on the store. No fetch, no AI call.

PLACEMENTS (25 November 2026, Chris: "fill these gaps ... stance scores").
Each legislator is placed per issue from their read votes (`place`): the
draft 5CA mark, shown on the state page and written per state beside
its page (/us/state-legislators/<st>-5ca.csv, `write_csvs`) for targeting.
"""

from __future__ import annotations

import html
import json
import os
import re

MIN_SCORE = 2
HIDDEN = (11,)              # migration: collated, never placed
AS_AREA = 2                 # assisted suicide: one vote against us is the worst vote (Chris, 15 November 2026)
CHAMBER = {"upper": "Senate", "lower": "House", "legislature": "Legislature"}
OPTION = {"yes": "Yes", "no": "No", "abstain": "Abstain", "not voting": "Not voting", "other": "Other"}
SHOWN = 40                  # rows per legislator per list; the rest are counted
FOLDER = "state-legislators"


def e(text):
    return html.escape("" if text is None else str(text), quote=True)


def _clip(text, n=150):
    text = " ".join((text or "").split())
    return text if len(text) <= n else text[:n - 1].rsplit(" ", 1)[0] + "…"


def _day(iso):
    import datetime
    try:
        d = datetime.date.fromisoformat((iso or "")[:10])
    except ValueError:
        return iso or ""
    return "{0} {1}".format(d.day, d.strftime("%b %Y"))


def ours(conn, watch=None):
    """{bill_id: row} for the state bills on our ground (module docstring)."""
    from src import us_states_store as uss
    if watch is None:
        try:
            watch = uss.watchlist()
        except Exception:                                   # noqa: BLE001
            watch = {}
    out = {}
    for bill_id, key, state, ident, title, url, areas, score in conn.execute(
            "SELECT bill_id, bill_key, state, identifier, title, url, areas, triage_score FROM uss_bills"):
        try:
            got = json.loads(areas or "[]")
        except ValueError:
            got = []
        if key in watch or (got and score is not None and score >= MIN_SCORE):
            out[bill_id] = {"id": ident or key, "title": _clip(title), "url": url, "state": state,
                            "areas": [a for a in got if isinstance(a, int) and a not in HIDDEN]}
    return out


LOBBY = {"yes": "yea", "no": "nay"}


def verdicts(conn):
    """{vote_id: verdict} from src/vote_verdicts ("uss", 19 November 2026):
    a signed reading in config/uss_stance.yaml, else the judge's automatic
    verdict; {} on any failure, so the page never fails on it."""
    try:
        from src import vote_verdicts as vv
        return vv.combined(conn, "uss")
    except Exception:                                       # noqa: BLE001
        return {}


def gather(conn, watch=None):
    """{state: [legislator]} with each legislator's votes and bills on our ground."""
    bills = ours(conn, watch)
    read = verdicts(conn)
    people = {}
    for pid, state, name, party, chamber, district in conn.execute(
            "SELECT person_id, state, name, party, chamber, district FROM uss_people"):
        people[pid] = {"id": pid, "state": state, "name": name or pid, "party": party or "",
                       "chamber": CHAMBER.get(chamber, chamber or ""), "district": district or "",
                       "votes": [], "bills": [], "with": 0, "against": 0, "tally": {}}
    for vote_id, bill_id, date, motion, chamber, result in conn.execute(
            "SELECT vote_id, bill_id, date, motion, chamber, result FROM uss_votes"):
        b = bills.get(bill_id)
        if b is None:
            continue
        for pid, option in conn.execute(
                "SELECT person_id, option FROM uss_vote_people WHERE vote_id = ? AND person_id IS NOT NULL", (vote_id,)):
            p = people.get(pid)
            if p is not None:
                v = read.get(vote_id)
                side = None
                if v and LOBBY.get(option):
                    side = "with" if LOBBY[option] == ("yea" if v["side"] == "yes" else "nay") else "against"
                    side += "*" if v.get("automatic") else ""
                    p["with" if side.startswith("with") else "against"] += 1
                    for a in b.get("areas") or []:
                        t = p["tally"].setdefault(a, [0, 0, False])
                        t[0 if side.startswith("with") else 1] += 1
                        t[2] = t[2] or bool(v.get("automatic"))
                p["votes"].append(((date or "")[:10], OPTION.get(option, option or ""), b,
                                   _clip(motion, 80), CHAMBER.get(chamber, chamber or ""), result or "", side))
    for bill_id, pid, primary, kind in conn.execute(
            "SELECT bill_id, person_id, is_primary, classification FROM uss_sponsors WHERE person_id IS NOT NULL"):
        b, p = bills.get(bill_id), people.get(pid)
        if b is not None and p is not None:
            p["bills"].append(("Sponsored" if primary else "Cosponsored", b))
    out = {}
    for p in people.values():
        p["places"] = place(p["tally"])
        p["votes"].sort(key=lambda v: v[0], reverse=True)
        p["bills"].sort(key=lambda x: (x[0] != "Sponsored", x[1]["id"]))
        out.setdefault(p["state"], []).append(p)
    for rows in out.values():
        rows.sort(key=lambda p: (p["chamber"], (p["name"].split() or [""])[-1].lower(), p["name"]))
    return out


def place(tally):
    """{area: (mark, with, against, automatic)} for one legislator from their read votes.

    The 5CA's placement for a voting record, with the rules Chris set for
    every parliament: a majority of votes decides (+ or -), an even split is
    0, and on assisted suicide a single vote against us is - whatever the
    rest. A state placement is never ++ or --: those need a member's own
    words (speeches, questions, motions) as well as consistent votes, and the
    store holds none for the states; and an automatic verdict never scores
    more than 1 (src/country5ca)."""
    out = {}
    for a, (w, b, auto) in tally.items():
        if not w and not b:
            continue
        mark = "-" if (a == AS_AREA and b) or b > w else "+" if w > b else "0"
        out[a] = (mark, w, b, auto)
    return out


def _area_name(a):
    from src import mp_brief
    return mp_brief._area(a)


CSS = """
.sl{max-width:1100px;margin:0 auto;padding:24px 20px 60px;font-family:Roboto,-apple-system,'Segoe UI',sans-serif;color:#20242a}
.sl h1{font-size:28px;margin:0 0 4px}.sl .eb{font:500 12px 'Roboto Mono',monospace;letter-spacing:.08em;color:#2F6FE0;text-transform:uppercase}
.sl p.note{color:#5b6270;font-size:14px;line-height:1.5;max-width:70ch}
.sl input{width:100%;max-width:420px;padding:10px 12px;border:1px solid #cfd5df;border-radius:8px;font-size:15px;margin:12px 0 18px}
.sl h2{font-size:18px;margin:28px 0 8px;border-bottom:1px solid #e3e7ee;padding-bottom:6px}
.sl details{border-bottom:1px solid #eef1f5;padding:8px 0}.sl summary{cursor:pointer;display:flex;gap:12px;flex-wrap:wrap;align-items:baseline}
.sl summary b{min-width:220px}.sl summary span{color:#5b6270;font-size:14px}.sl .n{font:500 12px 'Roboto Mono',monospace;color:#2F6FE0}
.sl .none summary{cursor:default}.sl ul{margin:8px 0 4px 0;padding-left:18px;font-size:14px;line-height:1.55}
.sl li small{color:#5b6270}.sl li .w{color:#1a7f37;font-weight:600}.sl li .a{color:#c62828;font-weight:600}.sl .grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:8px;margin:16px 0}
.sl .grid a{display:block;padding:10px 12px;border:1px solid #e3e7ee;border-radius:8px;text-decoration:none;color:#20242a}
.sl .grid a small{display:block;color:#5b6270}.sl .grid span{display:block;padding:10px 12px;color:#9aa1ad}
"""
FIND_JS = ("<script>document.getElementById('sl-find').addEventListener('input',function(){var q=this.value.toLowerCase();"
           "document.querySelectorAll('.sl details').forEach(function(d){d.style.display=d.textContent.toLowerCase().indexOf(q)<0?'none':''})})</script>")


def _shell(title, body):
    from src import brand
    page = ("<!doctype html><html lang=\"en-GB\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>" + e(title) + "</title>"
            "<style>body{margin:0}/*__BRAND_CSS__*/" + CSS + "</style></head><body><div class=\"sl\">" + body + "</div></body></html>")
    return brand.inject(page)


def _person(p):
    bits = [x for x in (p["party"], p["district"] and "district " + p["district"]) if x]
    counts = []
    if p["votes"]:
        counts.append("{0} vote{1}".format(len(p["votes"]), "" if len(p["votes"]) == 1 else "s"))
    if p["bills"]:
        counts.append("{0} bill{1}".format(len(p["bills"]), "" if len(p["bills"]) == 1 else "s"))
    if p.get("with") or p.get("against"):
        counts.append("{0} with us · {1} against".format(p["with"], p["against"]))
    places = p.get("places") or {}
    if places:
        counts.append("placed: " + ", ".join("{0} {1}{2}".format(_area_name(a), m, "*" if auto else "")
                                             for a, (m, _w, _b, auto) in sorted(places.items())))
    head = "<summary><b>{0}</b><span>{1}</span><span class=\"n\">{2}</span></summary>".format(
        e(p["name"]), e(" · ".join(bits)), e(" · ".join(counts) or "nothing on our issues yet"))
    if not counts:
        return '<details class="none">' + head + "</details>"
    lis = ""
    for date, word, b, motion, chamber, result, side in p["votes"][:SHOWN]:
        mark = ""
        if side:
            mark = ' <span class="{0}">{1}</span>'.format("w" if side.startswith("with") else "a",
                                                         e(("with us" if side.startswith("with") else "against us") + ("*" if side.endswith("*") else "")))
        lis += '<li>{0}: <b>{1}</b>{7} on <a href="{2}" target="_blank" rel="noopener">{3}</a> · {4} <small>({5}{6})</small></li>'.format(
            e(_day(date)), e(word), e(b["url"] or "#"), e(b["id"]), e(b["title"]), e(motion),
            ", " + e(result) if result and result.lower()[:4] not in (motion or "").lower() else "", mark)
    for kind, b in p["bills"][:SHOWN]:
        lis += '<li>{0} <a href="{1}" target="_blank" rel="noopener">{2}</a> · {3}</li>'.format(
            e(kind), e(b["url"] or "#"), e(b["id"]), e(b["title"]))
    more = max(0, len(p["votes"]) - SHOWN) + max(0, len(p["bills"]) - SHOWN)
    if more:
        lis += "<li><small>and {0} more</small></li>".format(more)
    return "<details>" + head + "<ul>" + lis + "</ul></details>"


NOTE = ("Votes and bills on bills our judge scored as squarely on our issues (or that we watch by hand), from Open "
        "States. A vote carries a with-us or against-us mark only once its side has been read: marked * where the "
        "judge read it (automatic, not signed off), plain where a reading is signed; the rest are shown as cast. "
        "\"Placed\" is the draft 5CA placement per issue from the read votes: the majority decides (+ or -), an even "
        "split is 0, and one vote against us on assisted suicide is -. Never ++ or --, which need a member's own "
        "words too; * where it rests on automatic readings.")


def state_page(st, name, people, today):
    body = '<div class="eb">United States · State legislators</div><h1>{0}</h1>'.format(e(name))
    body += '<p class="note">{0} {1} legislators in the store, read {2}. {3}</p>'.format(
        len(people), e(name), e(_day(str(today))), e(NOTE))
    placed = any(p.get("places") for p in people)
    body += '<p class="note"><a href="/us/{0}.html">All states</a> · <a href="/us/politicians.html">Members of Congress</a>{1}</p>'.format(
        FOLDER, ' · <a href="/us/{0}/{1}-5ca.csv" download>Placements (CSV)</a>'.format(FOLDER, st) if placed else "")
    body += '<input id="sl-find" placeholder="Find by name, party or district" aria-label="Find a legislator">'
    for chamber in sorted({p["chamber"] for p in people}, key=lambda c: (c != "Senate", c)):
        rows = [p for p in people if p["chamber"] == chamber]
        body += "<h2>{0} · {1}</h2>".format(e(chamber), len(rows)) + "".join(_person(p) for p in rows)
    return _shell("{0} legislators · CitizenGO staff".format(name), body + FIND_JS)


def index_page(by_state, today):
    from src import us_states_store as uss
    cells = ""
    for st, name in sorted(uss.STATES.items(), key=lambda kv: kv[1]):
        people = by_state.get(st) or []
        if people:
            active = sum(1 for p in people if p["votes"] or p["bills"])
            cells += '<a href="/us/{0}/{1}.html"><b>{2}</b><small>{3} legislators · {4} with a record on our issues</small></a>'.format(
                FOLDER, st, e(name), len(people), active)
        else:
            cells += "<span>{0}<small>not in the store yet</small></span>".format(e(name))
    body = ('<div class="eb">United States · State legislators</div><h1>State legislators</h1>'
            '<p class="note">{0} of 50 legislatures in the store, read {1}. {2}</p>'
            '<p class="note"><a href="/us/politicians.html">Members of Congress</a> · <a href="/us/state-readings.html">State vote readings</a></p><div class="grid">{3}</div>').format(
        sum(1 for st in uss.STATES if by_state.get(st)), e(_day(str(today))), e(NOTE), cells)
    return _shell("State legislators · United States · CitizenGO staff", body)


READINGS = "us/state-readings.html"


def readings_page(conn, today, watch=None):
    """The state roll calls whose side has been read, in plain English, for
    Chris to sign or change (19 November 2026: he signs on a plain page, not
    in YAML). An automatic verdict counts on the state pages, marked *, until
    he signs or amends it; a signed one goes in config/uss_stance.yaml."""
    from src import us_states_store as uss
    bills, read = ours(conn, watch), verdicts(conn)
    rows = []
    for vote_id, bill_id, state, date, motion, chamber, result, yes, no, pok in conn.execute(
            "SELECT vote_id, bill_id, state, date, motion, chamber, result, yes, no, positions_ok FROM uss_votes"):
        v, b = read.get(vote_id), bills.get(bill_id)
        if v and b:
            if pok == uss.POS_ONE_SHORT:      # 20 December 2026: one voter unnamed, trusted
                motion = "{0} *".format(motion or "vote")
            rows.append((uss.STATES.get(state, state.upper()), (date or "")[:10], b, motion, chamber, result, yes, no, v, vote_id))
    rows.sort(key=lambda r: (r[0], r[1]), reverse=False)
    pending = 0
    try:
        from src import vote_verdicts as vv
        pending = len(vv.pending(conn, ["uss"]))
    except Exception:                                       # noqa: BLE001
        pending = 0
    body = ('<div class="eb">United States · State legislators</div><h1>State vote readings</h1>'
            '<p class="note">Each state roll call on our issues whose side has been read, {0} in all, read {1}. '
            '"Ours" is the side CitizenGO was on. A reading marked <b>automatic</b> is the judge\'s, counted on the '
            'state pages with a *, until it is signed or changed; tell Claude in the project which to sign or change '
            '(by the code at the end of the row). {2} more on our ground wait for the judge. A roll call marked * '
            'names every voter but one; the names listed are trusted.</p>'
            '<p class="note"><a href="/us/{3}.html">State legislators</a></p>').format(
        len(rows), e(_day(str(today))), pending, FOLDER)
    last = None
    for state, date, b, motion, chamber, result, yes, no, v, vote_id in rows:
        if state != last:
            body += "<h2>{0}</h2>".format(e(state))
            last = state
        ours_word = "Yes" if v["side"] == "yes" else "No"
        body += ('<details><summary><b>{0} · {1}</b><span>{2} · {3}, {4} ({5}-{6})</span><span class="n">ours: {7} · {8}</span></summary>'
                 '<ul><li>{9}</li><li>Why: {10}</li><li><small>Code {11}</small></li></ul></details>').format(
            e(b["id"]), e(b["title"]), e(_day(date)), e(CHAMBER.get(chamber, chamber or "")), e(motion or "vote"),
            e(yes if yes is not None else "?"), e(no if no is not None else "?"), ours_word,
            "automatic, {0}".format(e(v.get("confidence") or "")) if v.get("automatic") else "signed",
            '<a href="{0}" target="_blank" rel="noopener">The bill</a>'.format(e(b["url"])) if b.get("url") else "No link to the bill",
            e(v.get("reason") or ""), e(vote_id))
    if not rows:
        body += '<p class="note">No state roll call has been read yet.</p>'
    return _shell("State vote readings · United States · CitizenGO staff", body)


CSV_HEAD = ("state", "chamber", "person_id", "name", "party", "district", "area", "issue", "placement",
            "votes_with_us", "votes_against_us", "automatic")


def write_csvs(by_state, out_dir):
    """<out_dir>/<st>-5ca.csv: every placed legislator, one row per issue; [paths].
    Written beside the state pages on the staff site (never into data/: the
    deploy job's runner clone must stay clean)."""
    import csv
    os.makedirs(out_dir, exist_ok=True)
    paths = []
    for st, people in sorted(by_state.items()):
        rows = [(st, p["chamber"], p["id"], p["name"], p["party"], p["district"], a, _area_name(a), m, w, b,
                 "yes" if auto else "no")
                for p in people for a, (m, w, b, auto) in sorted((p.get("places") or {}).items())]
        path = os.path.join(out_dir, st + "-5ca.csv")
        if not rows:
            if os.path.exists(path):
                os.remove(path)
            continue
        with open(path, "w", encoding="utf-8", newline="") as h:
            out = csv.writer(h)
            out.writerow(CSV_HEAD)
            out.writerows(rows)
        paths.append(path)
    return paths


def write(site_dir, conn, today):
    """The index and a page per state with legislators; {"<st>": legislators}."""
    from src import home_page, us_states_store as uss
    by_state = gather(conn)
    folder = os.path.join(site_dir, "us", FOLDER)
    try:
        write_csvs(by_state, folder)
    except OSError as exc:
        print("  [gap] state legislators: 5CA CSVs not written ({0})".format(exc))
    os.makedirs(folder, exist_ok=True)
    done = {}
    for st, people in sorted(by_state.items()):
        if st not in uss.STATES or not re.fullmatch(r"[a-z]{2}", st or ""):
            continue
        rel = "us/{0}/{1}.html".format(FOLDER, st)
        with open(os.path.join(site_dir, rel), "w", encoding="utf-8") as h:
            h.write(home_page.wrap(state_page(st, uss.STATES[st], people, today), rel))
        done[st] = len(people)
    rel = "us/{0}.html".format(FOLDER)
    with open(os.path.join(site_dir, rel), "w", encoding="utf-8") as h:
        h.write(home_page.wrap(index_page(by_state, today), rel))
    with open(os.path.join(site_dir, READINGS), "w", encoding="utf-8") as h:
        h.write(home_page.wrap(readings_page(conn, today), READINGS))
    return done
