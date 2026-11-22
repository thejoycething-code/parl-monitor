"""Vote-day sheets and after-the-vote kits (D2, D3; Chris, 22 November 2026).

    from src import vote_kits as vk
    vk.upcoming(conn, today)                  # votable sittings on live board bills, next DAYS_AHEAD days
    vk.sheet(bill, people, when, today)       # D2: one vote-day sheet, as HTML for the staff site
    vk.after_vote(conn, division, voters)     # D3: the after-the-vote kit for one division, as Markdown

D2 "Vote-day sheet": before a sitting on a live board bill at a stage that
usually divides (second and third reading, report, consideration of
amendments), one page for the day the pressure counts: the persuadable
members (the target list's ranking, src/mp_brief.rank), their own words on
the bill, our supporters in their seat and any drafted ask; and the allies to
call. The weekday deploy builds it into /vote-day/ from DAYS_AHEAD days out,
so a Tuesday sitting has its sheet from the Friday before, and puts one line
on the Today page the first time.

D3 "After-the-vote kit": the division watch (tools/division_brief.py) writes
it beside the brief within the hour of a division on a board bill: how each
member on the bill's last target list voted against what the list foretold, a
thank-you line and a disappointed line for supporters, and the links.

READINGS, NOT VERDICTS. The Commons API carries no motion text, so which lobby
was "ours" is read from the allies on the list: when at least ALLY_SHARE of
the allies who voted went one way, that lobby is taken as ours and the kit
says so; otherwise the kit gives lobbies only. The supporter lines are drafts
for the campaign team to check against the question before any use. Nothing
here sends anything to supporters.
"""

from __future__ import annotations

import datetime
import html
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DAYS_AHEAD = 4
MAX_PERSUADABLE = 15
MAX_ALLIES = 15
ALLY_SHARE = 0.75
KITS_DIR = os.path.join(ROOT, "data", "vote-kits")
SITE = "https://parliamentary-monitor.vercel.app"
# Stages at which the House usually divides on the bill itself.
VOTABLE = re.compile(r"second reading|third reading|report|consideration of (lords |commons )?amendments|"
                     r"ping|ping-pong", re.I)


def e(text):
    return html.escape("" if text is None else str(text), quote=True)


def _has(conn, table):
    return bool(conn.execute("SELECT 1 FROM sqlite_master WHERE type IN ('table', 'view') AND name = ?",
                             (table,)).fetchone())


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")[:80]


# ---------------------------------------------------------------- D2

def upcoming(conn, today, days=DAYS_AHEAD):
    """[(bill, date, house, stage)] for sittings of live board bills at a votable
    stage from today to `days` days ahead, soonest first."""
    from src import mp_brief
    if not (_has(conn, "uk_bill_stages") and _has(conn, "bills_board")):
        return []
    today = today if hasattr(today, "isoformat") else datetime.date.fromisoformat(str(today))
    last = (today + datetime.timedelta(days=days)).isoformat()
    bills = {b["bill_id"]: b for b in mp_brief.live_bills(conn)}
    out = []
    for bid, desc, house, sittings in conn.execute(
            "SELECT bill_id, description, house, sittings FROM uk_bill_stages ORDER BY bill_id, sort_order"):
        b = bills.get(bid)
        if not b or not VOTABLE.search(desc or "") or (house or "") not in ("Commons", "Lords"):
            continue
        try:
            days_ = json.loads(sittings or "[]")
        except ValueError:
            days_ = []
        for d in days_:
            d = str(d)[:10]
            if today.isoformat() <= d <= last:
                out.append((dict(b, house=house), d, house, desc))
    out.sort(key=lambda x: (x[1], x[0]["title"]))
    merged = {}                       # one sheet per bill, day and House: report and third reading together
    for b, d, h, st in out:
        k = (b["bill_id"], d, h)
        if k in merged:
            merged[k] = (b, d, h, merged[k][3] + " and " + st.lower())
        else:
            merged[k] = (b, d, h, st)
    return list(merged.values())


def their_words(person, title, n=2):
    """The member's own words on the bill: [(quote, date, url)], newest first."""
    from src import mp_brief
    want = mp_brief._norm_title(title)[:30]
    got = [(q, d, u) for q, d, bill, _slug, u in (person.get("said") or [])
           if want and mp_brief._norm_title(bill).startswith(want)]
    got.sort(key=lambda x: x[1] or "", reverse=True)
    return got[:n]


def _sup(p):
    n = p.get("supporters")
    return "not loaded" if n is None else "{0:,}".format(n) if n else "under 5"


def _plink(p, house):
    key = str(p.get("key") or "")
    if key.isdigit():
        return '<a href="/politicians/{0}/{1}.html">{2}</a>'.format("mps" if house == "Commons" else "peers", key,
                                                                    e(p.get("name")))
    return e(p.get("name"))


CSS = """
.vd { max-width:64rem; }
.vd h2 { font:900 1.1rem Roboto, sans-serif; margin:1.2rem 0 .5rem; }
.vd .lead { color:#3A4048; font-size:.92rem; margin:.2rem 0 1rem; }
.vd-c { background:#fff; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; padding:.75rem .95rem; margin-bottom:.55rem; }
.vd-c b.n { font:700 .98rem Roboto, sans-serif; }
.vd-c .m { font-size:.82rem; color:#5F6670; margin:.15rem 0 0; }
.vd-c blockquote { margin:.45rem 0 0; padding:.1rem 0 .1rem .7rem; border-left:3px solid #D6E4FD; font-size:.88rem; color:#20242a; }
.vd-c .ask { display:inline-block; font-size:.75rem; font-weight:700; color:#1B7F3B; background:#E6F4EA; border-radius:999px; padding:.1rem .5rem; margin-left:.3rem; }
.vd-a { border-collapse:collapse; font-size:.86rem; width:100%; background:#fff; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; }
.vd-a td, .vd-a th { padding:.4rem .7rem; border-bottom:1px solid #E4E8EE; text-align:left; }
.vd-foot { color:#8A9097; font-size:.78rem; margin-top:1.2rem; }
@media (max-width: 600px) { .vd-a th:nth-child(3), .vd-a td:nth-child(3) { display:none; } }
"""


def sheet(bill, people, when, stage, today, asks=None, weights=None):
    """D2: the vote-day sheet for one sitting, as a full HTML page."""
    from src import brand, mp_brief
    asks = asks or {}
    persuadable, allies = mp_brief.rank(bill, people, today, weights)
    day = datetime.date.fromisoformat(when).strftime("%A %-d %B %Y")
    house = bill["house"]
    cards = []
    for score, p, ops, w, b in persuadable[:MAX_PERSUADABLE]:
        words = their_words(p, bill["title"])
        ask = asks.get(int(p["key"]) if str(p.get("key", "")).isdigit() else None)
        cards.append(
            '<div class="vd-c"><b class="n">{name}</b>{ask}<p class="m">{party}{seat} · our supporters in the seat: {sup} · '
            'record on these issues {w} with us, {b} against</p><p class="m">Why: {why}</p>{votes}{words}</div>'.format(
                name=_plink(p, house), ask='<span class="ask">{0}</span>'.format(e(ask)) if ask else "",
                party=e(p.get("party") or ""), seat=", " + e(p["seat"]) if p.get("seat") else "", sup=e(_sup(p)), w=w, b=b,
                why=e(" ".join(s for _w, _k, s in ops[:2])),
                votes='<p class="m">On this bill: {0}</p>'.format(e("; ".join(mp_brief.on_this_bill(p, bill["title"])[:3])))
                if mp_brief.on_this_bill(p, bill["title"]) else "",
                words="".join('<blockquote>“{0}” <span class="m">{1}{2}</span></blockquote>'.format(
                    e(mp_brief._clip(q, 280)), e(d or ""),
                    ' · <a href="{0}" target="_blank" rel="noopener">Hansard ↗</a>'.format(e(u)) if u else "")
                    for q, d, u in words)))
    rows = "".join('<tr><td>{0}</td><td>{1}</td><td>{2}</td><td>{3}</td></tr>'.format(
        _plink(p, house), e(p.get("party") or ""), e(p.get("seat") or ""), e(_sup(p)))
        for _k, p, _w, _b in allies[:MAX_ALLIES])
    body = (brand.header("Vote day · " + e(day), e(bill["title"])) + '<div class="vd">' +
            '<p class="lead">{0}, {1}. Our issues on it: {2}. {3} persuadable on the record and {4} allies; the strongest '
            'cases first.</p>'.format(e(house), e(stage), e(", ".join(mp_brief._area(a) for a in bill["areas"])),
                                      len(persuadable), len(allies)) +
            '<h2>Persuadable, still open</h2>' + ("".join(cards) or '<p class="lead">None on the record.</p>') +
            ('<p class="lead">And {0} more with a weaker case: the full list is the bill\'s target list.</p>'.format(
                len(persuadable) - MAX_PERSUADABLE) if len(persuadable) > MAX_PERSUADABLE else "") +
            '<h2>Allies to call</h2>' +
            ('<table class="vd-a"><tr><th>Member</th><th>Party</th><th>Seat</th><th>Our supporters</th></tr>' + rows +
             '</table>' if rows else '<p class="lead">None on the record.</p>') +
            '<p class="vd-foot">Built {0} from the target list\'s readings (src/mp_brief): leads to check, never a charge. '
            'Their words are from Hansard as the store holds it. Nothing on this page is sent to anyone.</p></div>'.format(
                e(today.isoformat())))
    page = ("<!doctype html><html lang=\"en-GB\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>Vote day: " + e(bill["title"]) +
            " · CitizenGO staff</title><link href=\"https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&display=swap\" "
            "rel=\"stylesheet\"><style>body{font-family:Roboto,-apple-system,'Segoe UI',sans-serif;color:#20242a;margin:0}"
            "/*__BRAND_CSS__*/" + CSS + "</style></head><body>" + body + "</body></html>")
    return brand.inject(page)


def build(site_dir, conn, chambers, today=None, announce=True, marker_dir=None):
    """Write /vote-day/<date>-<bill>.html for every upcoming votable sitting; returns the paths."""
    from src import home_page, mp_brief, target_outcomes, today_feed
    today = today or datetime.date.today()
    out_dir = os.path.join(site_dir, "vote-day")
    os.makedirs(out_dir, exist_ok=True)
    marker_dir = marker_dir or KITS_DIR
    by_slug = {ch["slug"]: ch["people"] for ch in chambers}
    weights = target_outcomes.learned_weights(conn)
    asks = target_outcomes.ask_status(conn)
    paths = []
    for bill, when, house, stage in upcoming(conn, today):
        people = by_slug.get(mp_brief.HOUSE_SLUG[house.lower()])
        if not people:
            continue
        name = "{0}-{1}.html".format(when, slug(bill["title"]))
        rel = "vote-day/" + name
        with open(os.path.join(out_dir, name), "w", encoding="utf-8") as handle:
            handle.write(home_page.wrap(sheet(bill, people, when, stage, today, asks.get(bill["bill_id"]), weights), rel))
        paths.append(rel)
        marker = os.path.join(marker_dir, "vote-day-{0}.announced".format(name[:-5]))
        if announce and not os.path.exists(marker):
            os.makedirs(marker_dir, exist_ok=True)
            today_feed.add("*Vote-day sheet*: {0}, {1} {2} on {3}. {4}/{5}".format(
                bill["title"], house, stage.lower(), when, SITE, rel), source="vote_day")
            with open(marker, "w", encoding="utf-8") as handle:
                handle.write(today.isoformat() + "\n")
    return paths


# ---------------------------------------------------------------- D3

def board_bill_for(conn, title):
    """The live board bill a division's title is on, or None."""
    from src import mp_brief
    t = mp_brief._norm_title(title)
    best = None
    for b in mp_brief.live_bills(conn):
        n = mp_brief._norm_title(b["title"])
        if n and t.startswith(n) and (best is None or len(n) > len(mp_brief._norm_title(best["title"]))):
            best = b
    return best


def _names(conn, ids):
    if not ids or not _has(conn, "members"):
        return {}
    ids = list(ids)
    out = {}
    for i in range(0, len(ids), 400):
        chunk = ids[i:i + 400]
        for mid, name, party, seat in conn.execute("SELECT id, name, party, seat FROM members WHERE id IN ({0})".format(
                ",".join("?" * len(chunk))), chunk):
            out[mid] = (name, party, seat)
    return out


def our_lobby(allies_votes):
    """'aye' or 'no' when at least ALLY_SHARE of the allies who voted went that way, else None."""
    got = [v for v in allies_votes if v in ("aye", "no")]
    if len(got) < 3:
        return None
    for side in ("aye", "no"):
        if got.count(side) / len(got) >= ALLY_SHARE:
            return side
    return None


def open_store(path=None):
    """The store read-only, or None when this clone has none (a no-store job may run before any fetch)."""
    import sqlite3
    path = path or os.path.join(ROOT, "data", "parl-monitor.db")
    if not os.path.exists(path):
        return None
    try:
        return sqlite3.connect("file:{0}?mode=ro".format(path), uri=True)
    except sqlite3.Error:
        return None


def write_kit(division, voters, prefix, brief_url=None, conn=None, out_dir=KITS_DIR, force=False, log=print):
    """Write data/vote-kits/division-<prefix><id>.md; returns its path, or None (not a board bill,
    no target list, no store, or written before)."""
    path = os.path.join(out_dir, "division-{0}{1}.md".format(prefix, division.id))
    if os.path.exists(path) and not force:
        return None
    own = conn is None
    conn = conn or open_store()
    if conn is None:
        return None
    try:
        text = after_vote(conn, division, voters, brief_url=brief_url)
    except Exception as exc:                                # noqa: BLE001
        log("  [gap] after-the-vote kit not made: {0}".format(exc))
        text = None
    finally:
        if own:
            conn.close()
    if not text:
        return None
    os.makedirs(out_dir, exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)
    return path


def after_vote(conn, division, voters, brief_url=None, vote_brief=None):
    """D3: the after-the-vote kit for one division as Markdown, or None when the
    division is not on a live board bill with a target list."""
    if not (_has(conn, "target_snapshots") and _has(conn, "bills_board")):
        return None
    bill = board_bill_for(conn, division.title)
    if not bill:
        return None
    date = str(division.date or "")[:10] or datetime.date.today().isoformat()
    snap = conn.execute("SELECT MAX(snapped_on) FROM target_snapshots WHERE bill_id = ? AND snapped_on <= ?",
                        (bill["bill_id"], date)).fetchone()[0]
    if not snap:
        return None
    rows = conn.execute("SELECT member_id, kind, score FROM target_snapshots WHERE bill_id = ? AND snapped_on = ? "
                        "ORDER BY kind DESC, score DESC", (bill["bill_id"], snap)).fetchall()
    house_ids = set()
    lobby = {}
    for v in voters:
        if v.member_id:
            house_ids.add(v.member_id)
            lobby[v.member_id] = "both" if lobby.get(v.member_id) not in (None, v.vote) else v.vote
    known = {v.member_id: (v.name, v.party, v.seat) for v in voters if v.member_id}
    names = _names(conn, [r[0] for r in rows if r[0] not in known])
    names.update(known)
    ours = our_lobby([lobby.get(mid) for mid, kind, _s in rows if kind == "ally"])
    word = {"aye": "Aye", "no": "No", "both": "both lobbies (abstained)", None: "did not vote"}
    house = "Lords" if getattr(division, "house", "") == "Lords" else "Commons"
    if house == "Lords":
        word.update({"aye": "Content", "no": "Not content"})
    ayes, noes = division.aye_count or 0, division.no_count or 0
    out = ["# After the vote: {0}".format(" ".join((division.title or "").split())), "",
           "{0}, {1}. Ayes {2}, Noes {3}. Bill: {4}. Target list of {5}.".format(house, date, ayes, noes, bill["title"], snap), ""]
    if ours:
        out += ["Our lobby, read from the allies: **{0}** (at least {1:.0%} of the allies on the list who voted went "
                "that way). Check the question before using any line below.".format(word[ours], ALLY_SHARE), ""]
    else:
        out += ["Our lobby could not be read from the allies (too few voted, or they split): lobbies only. "
                "Read the question in Hansard before using any line below.", ""]
    tally = {"persuadable": {}, "ally": {}}
    for kind in ("persuadable", "ally"):
        group = [(mid, s) for mid, k, s in rows if k == kind]
        out += ["## {0} ({1})".format("Persuadable on the list" if kind == "persuadable" else "Allies on the list", len(group)), ""]
        if not group:
            out += ["None.", ""]
            continue
        out += ["| Member | Party | Voted | Against the forecast |", "|---|---|---|---|"]
        for mid, _s in group:
            v = lobby.get(mid)
            n, party, _seat = names.get(mid, ("member {0}".format(mid), "", ""))
            if ours and v in ("aye", "no"):
                res = "with us" if v == ours else "against us"
                note = ("came our way" if res == "with us" else "not this time") if kind == "persuadable" else \
                    ("held" if res == "with us" else "broke away")
            else:
                res = v or "absent"
                note = "no vote recorded" if v is None else ""
            tally[kind][res] = tally[kind].get(res, 0) + 1
            out.append("| {0} | {1} | {2} | {3} |".format((n or "").replace("|", "/"), (party or "").replace("|", "/"),
                                                         word.get(v, v), note))
        out.append("")
    p = tally["persuadable"]
    if ours:
        out += ["Of the persuadable: {0} voted with us, {1} against, {2} did not vote. Of the allies: {3} with us, "
                "{4} against.".format(p.get("with us", 0), p.get("against us", 0), p.get("absent", 0),
                                      tally["ally"].get("with us", 0), tally["ally"].get("against us", 0)), ""]
    link = division.url or vote_brief or brief_url        # public: supporters can open it
    won = ours and ((ours == "aye") == (ayes > noes))
    out += ["## Lines for supporters (drafts to check)", ""]
    if ours:
        thanks = ("Thank you. MPs voted {0} by {1} on the {2} today, and every message you sent counted. See how your "
                  "MP voted: {3}").format("our way" if won else "today", abs(ayes - noes), bill["title"], link) if house == "Commons" else \
                 ("Thank you. Peers voted {0} on the {1} today, and every message you sent counted. See how they voted: "
                  "{2}").format("our way" if won else "today", bill["title"], link)
        sorry = ("Disappointing news: the vote on the {0} went against us today, by {1}. It is not over: the bill "
                 "goes on, and so do we. See how your {2} voted: {3}").format(
            bill["title"], abs(ayes - noes), "MP" if house == "Commons" else "Lords", link)
        out += ["- Thank-you{0}: {1}".format(" (use this one)" if won else "", thanks),
                "- Disappointed{0}: {1}".format("" if won else " (use this one)", sorry), ""]
    else:
        out += ["- Thank-you: Thank you to everyone who wrote ahead of today's vote on the {0}. See how your {1} "
                "voted: {2}".format(bill["title"], "MP" if house == "Commons" else "Lords", link),
                "- Disappointed: [CHECK which lobby was ours first] Today's vote on the {0} did not go the way we hoped. "
                "See how your {1} voted: {2}".format(bill["title"], "MP" if house == "Commons" else "Lords", link), ""]
    out += ["## Links", ""]
    if vote_brief:
        out.append("- Vote brief: " + vote_brief)
    if brief_url:
        out.append("- Division brief (full lists by party): " + brief_url)
    if division.url:
        out.append("- The record: " + division.url)
    out += ["", "_Drafts for the campaign team. Nothing here is sent to supporters._"]
    return "\n".join(out) + "\n"
