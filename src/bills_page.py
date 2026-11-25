"""The staff site's Bills section (Christopher, 26 October 2026, picks from the
bills mock-ups, docs scratch "Bills Page Options"):

  * the index, bills.html (option I1): a card per bill with Home's stage
    track (home_page.stage_track and _track_html, the "Bills we track, all
    legislatures" card, and its CSS from templates/home_page.html), the next
    date as a countdown, our issue areas and our amendments with a one-line
    outcome. A toolbar with a tab per legislature (Westminster, Holyrood,
    Senedd, Stormont), a Bills · Acts · SIs switch, an issue filter and a
    search; live and closed counts. Acts are the bills that received Royal
    Assent; SIs lists every tracked statutory instrument with its parent
    Act, procedure, laid date and the end of its objection period;
  * a page per bill, bills/<slug>.html (option P1): a full-width stage track,
    then the bill's journey down the page, each stage holding its own
    amendments, votes and debates, with an At a glance card and a Briefing
    card (its debate packs and prep sheets, its vote briefs) at the side;
  * inside each page, Our amendments (option A2): a tracker table of the
    amendments on our ground (bill_amendments.tier set), their sponsors,
    stage, outcome and the next chance to table them again, filtered by
    stage and outcome, with a switch to every amendment to the bill;
  * an Act keeps its page, titled as the Act, with "Regulations made under
    this Act" (option S1): each SI's procedure, laid date and the end of its
    objection period as a countdown. No sidebar tab for SIs.

    write(site_dir, conn, areas, markdown=None, edition_date=None) -> [paths]

SOURCES, all already in the store or the repo, nothing fetched here:
  the edition's Bills table (the latest editions/parliamentary-monitor-*.md,
  the one Home reads) for the board as staff see it, devolved bills included;
  bills_board for live and closed bills and their areas; uk_bill_details and
  uk_bill_stages (tools/pull_bill_stages.py, the Bills API) for type,
  sponsors and every stage with its sittings; bill_amendments for the
  amendments; items (division rows) for Commons votes; uk_sis
  (tools/pull_sis.py, the Statutory Instruments API) for the SIs; data/packs
  (src/debate_packs.py) and data/briefs (src/vote_brief_pages.py) for the
  briefing links. Where the store has nothing (no votes at a stage, no stage
  history for a devolved bill) the page says nothing or "not recorded".

Anything relative to today (the countdowns, which date is next) is worked out
in the reader's browser, so a page built on Monday is right on Friday.
Migration-only SIs are left out, as everywhere (partner.HIDDEN_AREAS).
"""

from __future__ import annotations

import datetime
import glob
import html
import json
import os
import re
import sqlite3

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE = os.path.join(ROOT, "templates", "home_page.html")
LEGS = (("westminster", "Westminster"), ("holyrood", "Holyrood"), ("senedd", "Senedd"), ("stormont", "Stormont"))
HIDDEN = (11,)                       # partner.HIDDEN_AREAS: migration, never campaigned
PROCEDURAL = ("programme motion", "money resolution", "ways and means resolution", "carry-over motion")
# bill_amendments.decision -> (label, chip class). Anything else keeps the
# Bills API's own word, spaced out ("NotSelected" -> "Not selected").
DECISIONS = {
    "Agreed": ("Agreed", "ag"), "AgreedOnDivision": ("Agreed on division", "ag"),
    "NegativedOnDivision": ("Negatived on division", "neg"), "Negatived": ("Negatived", "neg"),
    "Disagreed": ("Disagreed", "neg"), "NotCalled": ("Not called", "nc"), "NotMoved": ("Not moved", "nc"),
    "NotSelected": ("Not selected", "nc"), "Withdrawn": ("Withdrawn", "wd"),
    "WithdrawnBeforeDebate": ("Withdrawn", "wd"), "NoDecision": ("No decision", "no"),
}
_MONTHS = {m: i for i, m in enumerate(("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"), 1)}


def e(text):
    return html.escape(str(text if text is not None else ""), quote=True)


def norm(title):
    return re.sub(r"\s+", " ", (title or "").replace("’", "'").replace("‘", "'")).strip().lower()


def slug(title):
    """A bill's page name: bills/<slug>.html. Home links its Bills card here."""
    return re.sub(r"[^a-z0-9]+", "-", norm(title).replace("'", "")).strip("-")[:80] or "bill"


def _q(conn, sql, args=()):
    try:
        cur = conn.execute(sql, args)
    except sqlite3.OperationalError:            # a store from before the table existed
        return []
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def _json(text, default=None):
    try:
        return json.loads(text) if text else default
    except (TypeError, ValueError):
        return default


def _day(iso, year=True):
    try:
        d = datetime.date.fromisoformat(str(iso)[:10])
    except (TypeError, ValueError):
        return ""
    return d.strftime("%a %-d %b %Y" if year else "%a %-d %b")


def decision(word):
    if not word:
        return DECISIONS["NoDecision"]
    if word in DECISIONS:
        return DECISIONS[word]
    return (re.sub(r"(?<=[a-z])(?=[A-Z])", " ", word).capitalize(), "no")


# ---------------------------------------------------------------- the edition's table

def edition_rows(markdown):
    """The edition's Bills table (Home's), one dict a row: title, bill_id (from a
    bills.parliament.uk link), where, stage, next, issues, why."""
    if not markdown:
        return []
    from src import home_page
    doc = home_page.parse(markdown)
    sec = next((s for s in doc["sections"] if s["name"].lower().startswith(("bills we track", "active bills board"))
                and s["tables"]), None)
    if not sec:
        return []
    t = sec["tables"][0]
    head = [h.lower() for h in t["head"]]
    col = lambda name: head.index(name) if name in head else None
    out = []
    for r in t["rows"]:
        cell = lambda name: home_page.strip_md(r[col(name)]) if col(name) is not None and col(name) < len(r) else ""
        link = re.search(r"\]\((https?://[^)\s]+)\)", r[0])
        bid = re.search(r"bills\.parliament\.uk/bills/(\d+)", link.group(1)) if link else None
        out.append({"title": home_page.strip_md(r[0]), "url": link.group(1) if link else None,
                    "bill_id": int(bid.group(1)) if bid else None, "where": cell("where"), "stage": cell("stage"),
                    "next": cell("next"), "issues": [x.strip() for x in re.split(r",|·", cell("issue")) if x.strip()],
                    "why": cell("why we track it")})
    return out


def next_iso(text, ref):
    """'Tue 27 Oct' (no year, as the edition prints it) -> ISO, the year that
    puts it no more than a fortnight before the edition; None otherwise."""
    m = re.search(r"\b(\d{1,2}) ([A-Za-z]{3})[a-z]*\b(?: (\d{4}))?", text or "")
    if not m or m.group(2).lower() not in _MONTHS:
        return None
    day, month = int(m.group(1)), _MONTHS[m.group(2).lower()]
    years = [int(m.group(3))] if m.group(3) else [ref.year, ref.year + 1]
    for y in years:
        try:
            d = datetime.date(y, month, day)
        except ValueError:
            return None
        if m.group(3) or d >= ref - datetime.timedelta(days=14):
            return d.isoformat()
    return None


def leg_of(where):
    w = (where or "").lower()
    if "holyrood" in w or "scot" in w:
        return "holyrood"
    if "senedd" in w or "wales" in w:
        return "senedd"
    if "ni assembly" in w or "stormont" in w or "northern ireland" in w:
        return "stormont"
    return "westminster"


# ---------------------------------------------------------------- stages and tracks

def track_pos(house, description, first="Commons"):
    """A Westminster stage's place on Home's ten-step track (five a House, the
    starting House first); ping-pong 10, Royal Assent 11; None for a motion."""
    d = (description or "").lower()
    if "royal assent" in d:
        return 11
    if "consideration of" in d or "message" in d or "ping" in d:
        return 10
    steps = (("1st reading", "first reading"), ("2nd reading", "second reading"), ("committee",), ("report",),
             ("3rd reading", "third reading"))
    k = next((i for i, names in enumerate(steps) if any(n in d for n in names)), None)
    if k is None:
        return None
    second = (house or "").lower() != (first or "Commons").lower()
    return k + (5 if second else 0)


AMENDABLE = (2, 3, 7, 8, 9, 10)          # committee, report (each House), Lords third reading, ping-pong
_POS_NAME = {0: "1st reading", 1: "2nd reading", 2: "committee", 3: "report", 4: "3rd reading"}


def pos_label(pos, first="Commons"):
    if pos == 10:
        return "Consideration of amendments"
    if pos == 11:
        return "Royal Assent"
    houses = (first, "Lords" if first == "Commons" else "Commons")
    return "{0} {1}".format(houses[pos // 5], _POS_NAME[pos % 5])


def done_track(first="Commons"):
    """An Act's track: every step done. home_page.stage_track has none for Royal
    Assent, so the same markup is filled here, through home_page._track_html."""
    houses = ("commons", "lords") if first == "Commons" else ("lords", "commons")
    return [("c" if houses[k // 5] == "commons" else "l", "done") for k in range(10)]


def track_labels(track):
    if not track:
        return ()
    if track[0][0] in ("c", "l"):
        first = "Lords" if track[0][0] == "l" else "Commons"
        return (first, "Lords" if first == "Commons" else "Commons", "Assent")
    return ("Stage 1", "Stage 3") if track[0][0] == "s" else ("Second stage", "Final stage")


def seg_names(track):
    """The short name under each step of the big track on a bill's page."""
    if not track:
        return []
    if track[0][0] in ("c", "l"):
        return [("C " if h == "c" else "L ") + ("1R", "2R", "Cttee", "Report", "3R")[k % 5] for k, (h, _) in enumerate(track)]
    if track[0][0] == "s":
        return ["Stage 1", "Stage 2", "Stage 3"]
    return ["Second stage", "Committee", "Consideration", "Further consideration", "Final stage"][:len(track)]


# ---------------------------------------------------------------- gathering

def _members(conn):
    """{name: (id, 'mps'|'peers')} for sitting members whose name is unique."""
    seen, out = {}, {}
    for r in _q(conn, "SELECT id, name, current_mp, current_peer FROM members WHERE current_mp = 1 OR current_peer = 1"):
        seen[r["name"]] = seen.get(r["name"], 0) + 1
        out[r["name"]] = (r["id"], "mps" if r["current_mp"] else "peers")
    return {k: v for k, v in out.items() if seen[k] == 1}


def member_link(name, people):
    got = people.get(name)
    if not got:
        return e(name)
    return '<a href="/politicians/{0}/{1}.html">{2}</a>'.format(got[1], got[0], e(name))


def _amend_title(a):
    s = re.sub(r"\s+", " ", a.get("summary") or "").strip()
    m = re.search(r"“([^”]{3,160})", s)
    if (a.get("kind") or "").startswith("Add") and m:
        head = m.group(1).strip()
        return ("New clause: " if "clause" in s.lower() else "New schedule: ") + head
    if (a.get("kind") or "").startswith("Delete"):
        return s[:160] or "Leave out"
    loc = re.match(r"^((?:Clause|Schedule|Page|Title)[^,—–]*(?:, page \d+)?(?:, line \d+)?)", s)
    rest = s[len(loc.group(1)):].lstrip(" ,") if loc else s
    return ((loc.group(1) + " · ") if loc else "") + (rest[:140] + ("…" if len(rest) > 140 else ""))


def pack_rows():
    try:
        from src import debate_packs
        return debate_packs.packs()
    except Exception:                                   # noqa: BLE001
        return []


def brief_rows():
    try:
        from src import vote_brief_pages
        return vote_brief_pages.briefs("uk")
    except Exception:                                   # noqa: BLE001
        return []


def prep_pages(site_dir):
    """[(date, file stem)] of the prep sheets the deploy built before this
    (src/debate_packs.write_prep_pages: debate-packs/prep/<date>-<title>.html)."""
    out = []
    for p in sorted(glob.glob(os.path.join(site_dir or "", "debate-packs", "prep", "*.html"))):
        stem = os.path.basename(p)[:-5]
        if re.match(r"^\d{4}-\d{2}-\d{2}-", stem):
            out.append((stem[:10], stem))
    return out


def _is_for(title, bill_title):
    t, b = norm(title), norm(bill_title)
    b = re.sub(r" \[hl\]$", "", b)
    return bool(b) and (t == b or t.startswith(b + " ") or t.startswith(b + ":") or t.startswith(b + " ("))


def watch_whys(path=None):
    """{bill id: why} from config/watchlist.yaml's bills and fallen_bills: the
    note as it stands now, so a correction shows before the next edition
    (27 October 2026: the Health Bill's said "Carried" for clauses voted down)."""
    try:
        import yaml
        with open(path or os.path.join(ROOT, "config", "watchlist.yaml"), encoding="utf-8") as handle:
            wl = yaml.safe_load(handle) or {}
    except (OSError, ValueError, ImportError):
        return {}
    out = {}
    for key in ("bills", "fallen_bills"):
        for bid, v in (wl.get(key) or {}).items():
            if isinstance(v, dict) and v.get("why"):
                out[int(bid)] = v["why"]
    return out


def gather(conn, markdown=None, area_labels=None, edition_date=None, site_dir=None):
    """Every bill the section shows, as dicts (see build_bill); newest board first."""
    labels = area_labels or {}
    ref = edition_date or datetime.date.today()
    board = {r["bill_id"]: r for r in _q(conn, "SELECT * FROM bills_board")}
    details = {r["bill_id"]: r for r in _q(conn, "SELECT * FROM uk_bill_details")}
    stages = {}
    for r in _q(conn, "SELECT * FROM uk_bill_stages ORDER BY bill_id, sort_order"):
        r["sittings"] = _json(r["sittings"], [])
        stages.setdefault(r["bill_id"], []).append(r)
    amends = {}
    for r in _q(conn, "SELECT * FROM bill_amendments ORDER BY bill_id, stage_id, amendment_id"):
        amends.setdefault(r["bill_id"], []).append(r)
    sp = {norm(r["name"]): r for r in _q(conn, "SELECT bill_id, reference, name, latest_stage, latest_stage_date FROM sp_bills")}
    divisions = _q(conn, "SELECT id, title, url, event_date, legislature FROM items WHERE item_type = 'division'")
    # Every Commons division on a board bill (uk_bill_divisions, 27 October 2026),
    # in the items' own shape; a division already in items is not counted twice.
    known = {str(dv["id"]).split(":")[-1] for dv in divisions}
    bill_divs = {}
    for r in _q(conn, "SELECT * FROM uk_bill_divisions ORDER BY date"):
        bill_divs.setdefault(r["bill_id"], []).append(r)
        if str(r["division_id"]) not in known:
            divisions.append({"id": "cv:{0}".format(r["division_id"]), "url": r["url"], "event_date": r["date"],
                              "legislature": "Westminster",
                              "title": "Division #{0} ({1}-{2}): {3}".format(r["division_id"], r["ayes"], r["noes"], r["title"])})
    sis_rows = _q(conn, "SELECT * FROM uk_sis ORDER BY laid DESC")
    people = _members(conn)
    packs, briefs, preps = pack_rows(), brief_rows(), prep_pages(site_dir)
    whys = watch_whys()

    rows, seen = [], set()
    for er in edition_rows(markdown):
        bid = er["bill_id"]
        if bid is None and leg_of(er["where"]) == "holyrood" and norm(er["title"]) in sp:
            bid = -int(sp[norm(er["title"])]["bill_id"])          # the board keeps Holyrood bills as negative ids
        rows.append((bid, er))
        if bid is not None:
            seen.add(bid)
    for bid, b in board.items():
        if bid not in seen:
            rows.append((bid, None))

    out = []
    for bid, er in rows:
        b, d = board.get(bid) or {}, details.get(bid) or {}
        title = (d.get("short_title") or b.get("title") or (er or {}).get("title") or "").strip()
        where = (er or {}).get("where") or ("Holyrood" if bid is not None and bid < 0 else "Westminster")
        leg = leg_of(where)
        is_act = bool(d.get("is_act")) or "royal assent" in (b.get("stage") or "").lower()
        status = b.get("status") or "live"
        if is_act:
            status = "closed"
        first = d.get("originating_house") or ("Lords" if "[hl]" in title.lower() else "Commons")
        if er and er.get("stage"):
            stage_text = er["stage"]
        elif d.get("current_stage") and d.get("current_house") not in (None, "Unassigned"):
            stage_text = "{0}, {1}".format(d["current_house"], d["current_stage"])
        elif b.get("stage"):
            stage_text = ("{0}, {1}".format(b["house"], b["stage"]) if b.get("house") not in (None, "", "Unassigned", "Holyrood")
                          else b["stage"])
        else:
            stage_text = ""
        from src import home_page
        track = done_track(first) if is_act else home_page.stage_track(title, where, stage_text)
        areas_n = [int(x) for x in re.findall(r"\d+", b.get("areas") or "")]
        area_names = list((er or {}).get("issues") or []) or [str(labels.get(a, a)) for a in areas_n]
        now_house = "ACT" if is_act else (stage_text.split(",")[0].strip().upper() if leg == "westminster" and "," in stage_text
                                          else {"holyrood": "HOLYROOD", "senedd": "SENEDD", "stormont": "STORMONT"}.get(leg, ""))
        st = stages.get(bid) or []
        cur_pos = None
        if d.get("current_stage_id"):
            cur = next((s for s in st if s["id"] == d["current_stage_id"]), None)
            if cur:
                cur_pos = track_pos(cur["house"], cur["description"], first)
        if cur_pos is None and track:
            cur_pos = next((k for k, (_, s) in enumerate(track) if s == "now"), None)
        dates = []
        for s in st:
            if (s["description"] or "").lower() in PROCEDURAL:
                continue
            name = "{0} {1}".format(s["house"], (s["description"] or "").lower()) if s["house"] not in (None, "Unassigned") \
                else s["description"]
            for k, dt in enumerate(s["sittings"]):
                dates.append([dt, name + (" (day {0})".format(k + 1) if len(s["sittings"]) > 1 else "")])
        for raw in ((b.get("next_key_date") or ""), ):
            if re.match(r"^\d{4}-\d{2}-\d{2}$", raw):
                dates.append([raw, "next key date on the board"])
        if er and next_iso(er.get("next"), ref):
            dates.append([next_iso(er["next"], ref), "next on the board"])
        seen_d, uniq = set(), []
        for dt, lab in sorted(dates):
            if dt not in seen_d:
                seen_d.add(dt)
                uniq.append([dt, lab])
        url = (er or {}).get("url") or ("https://bills.parliament.uk/bills/{0}".format(bid) if bid and bid > 0 else None)
        spr = sp.get(norm(title)) if leg == "holyrood" else None
        closed_note = b.get("closed_note")
        if status == "live" and bid and bid > 0:
            # A lost second or third reading closes the bill here before the board
            # does (src/board.lost_reading; 27 October 2026, bill 4157).
            from src import board as _board
            first_day = min((d for s in st for d in s["sittings"]), default=None)
            lost = _board.lost_reading(bill_divs.get(bid), first_day)
            if lost:
                status = "closed"
                closed_note = _board.defeat_note(lost)
        out.append({
            "id": bid, "title": title, "slug": slug(title), "leg": leg, "where": where, "stage": stage_text,
            "track": track, "first": first, "is_act": is_act, "status": status, "closed_note": closed_note,
            "areas": area_names, "area_nums": areas_n, "why": whys.get(bid) or (er or {}).get("why") or "", "next_text": (er or {}).get("next") or "",
            "dates": uniq, "url": url, "house_tag": now_house, "type": d.get("bill_type"),
            "sponsors": _json(d.get("sponsors"), []) or ([{"name": b["sponsor"]}] if b.get("sponsor") else []),
            "long_title": d.get("long_title"), "stages": st, "cur_pos": cur_pos, "reference": (spr or {}).get("reference"),
            "amendments": amends.get(bid) or [], "on_board": er is not None,
            "sis": [s for s in sis_rows if s.get("bill_id") == bid and bid is not None],
        })
    # Two bills with one title (a bill brought back next session): the live one,
    # else the newest, keeps the plain name; the other gets its bill id.
    by = {}
    for b in out:
        by.setdefault(b["slug"], []).append(b)
    for group in by.values():
        if len(group) > 1:
            group.sort(key=lambda b: (b["status"] == "live", b["on_board"], b["id"] or 0), reverse=True)
            for b in group[1:]:
                b["slug"] = "{0}-{1}".format(b["slug"], abs(b["id"] or 0))
    for b in out:
        attach(b, divisions, packs, briefs, preps, people)
        b["changes"] = changes(b)
    return out, sis_rows


def _stage_for_date(b, date, house=None):
    for s in b["stages"]:
        if date in s["sittings"] and (house is None or s["house"] == house) \
                and (s["description"] or "").lower() not in PROCEDURAL:
            return s["id"]
    return None


def attach(b, divisions, packs, briefs, preps, people):
    """Hang the votes, debates and amendments on the bill's stages, and work out
    each amendment's next chance."""
    t = b["title"]
    # A title can be two bills (one brought back next session): a record counts
    # for this one only within its own sittings (to the last, once closed).
    days = sorted(d for s in b["stages"] for d in s["sittings"])
    lo, hi = (days[0], "9999" if b["status"] == "live" else days[-1]) if days else ("", "9999")

    def mine(title, when=None):
        return _is_for(title, t) and (not when or lo <= str(when)[:10] <= hi)
    by_div = {r["uk_id"]: r for r in briefs if r.get("uk_id")}
    b["votes"] = []
    for dv in divisions:
        m = re.match(r"^Division #(\d+) \((\d+)-(\d+)\): (.+)$", dv.get("title") or "")
        what = m.group(4) if m else (dv.get("title") or "")
        if not mine(what, dv.get("event_date")):
            continue
        key = str(dv["id"]).split(":")[-1]
        br = by_div.get(key)
        b["votes"].append({"date": dv.get("event_date"), "what": what, "ayes": m.group(2) if m else None,
                           "noes": m.group(3) if m else None, "url": dv.get("url"),
                           "brief": "/vote-briefs/{0}.html".format(br["slug"]) if br else None,
                           "stage": _stage_for_date(b, dv.get("event_date"), "Commons")})
    b["briefs"] = [{"title": r["title"], "date": r["date"], "href": "/vote-briefs/{0}.html".format(r["slug"]),
                    "outcome": r.get("outcome")} for r in briefs if mine(r.get("title"), r.get("date"))]
    b["packs"] = [{"title": p["title"], "date": p["date"], "href": "/debate-packs/{0}.html".format(p["slug"]),
                   "place": p.get("place"), "stage": _stage_for_date(b, p["date"], p.get("house") or None)}
                  for p in packs if mine(p.get("title"), p.get("date"))]
    b["preps"] = [{"date": dt, "href": "/debate-packs/prep/{0}.html".format(stem), "stage": _stage_for_date(b, dt)}
                  for dt, stem in preps if stem[11:] == b["slug"] or stem[11:].startswith(b["slug"] + "-")]
    # Amendments: their stage's place on the track, and the next chance.
    pos_of = {s["id"]: track_pos(s["house"], s["description"], b["first"]) for s in b["stages"]}
    by_pos = {}
    for s in b["stages"]:
        p = pos_of[s["id"]]
        if p is not None:
            by_pos.setdefault(p, s)
    # An amendment the Bills API leaves undecided but the Commons divided on:
    # the division's own result ("Health Bill: Report Stage: New Clause 142").
    voted = {}
    for v in b["votes"]:
        m = re.search(r"(Report Stage|Committee|Consideration of Lords Amendments)[^:]*:\s*(New Clause|Amendment)\s+(\d+)\b",
                      v.get("what") or "", re.I)
        if m and v.get("ayes") is not None:
            stage = "report" if "report" in m.group(1).lower() else "committee" if "committee" in m.group(1).lower() else "lords"
            mark = ("NC" if m.group(2).lower().startswith("new") else "") + m.group(3)
            voted[(stage, mark)] = v
    rows = []
    for a in b["amendments"]:
        if (a.get("decision") or "NoDecision") == "NoDecision" and (a.get("house") or "") == "Commons":
            st = (a.get("stage") or "").lower()
            v = voted.get(("report" if "report" in st else "committee" if "committee" in st else st, a.get("marshalled") or ""))
            if v:
                a = dict(a, decision="AgreedOnDivision" if int(v["ayes"]) > int(v["noes"]) else "NegativedOnDivision",
                         tally="{0}–{1}".format(v["ayes"], v["noes"]))
        pos = pos_of.get(a.get("stage_id"))
        if pos is None:
            pos = track_pos(a.get("house"), a.get("stage"), b["first"])
        label, cls = decision(a.get("decision"))
        nxt, nd = next_chance(b, pos, a.get("decision"), by_pos)
        sponsors = _json(a.get("sponsors"), []) or ([a["lead"]] if a.get("lead") else [])
        lead = a.get("lead") or (sponsors[0] if sponsors else "")
        rows.append({"i": a["amendment_id"], "n": a.get("marshalled") or "", "h": _amend_title(a),
                     "tx": a.get("lines") or a.get("summary") or "", "ex": a.get("explanatory") or "",
                     "ld": member_link(lead, people) if lead else "",
                     "sp": ", ".join(member_link(s, people) for s in sponsors if s != lead),
                     "nsp": len([s for s in sponsors if s != lead]),
                     "sk": str(a.get("stage_id") or ""), "sg": "{0} {1}".format(a.get("house") or "", (a.get("stage") or "").lower()).strip(),
                     "oc": label, "tl": a.get("tally") or "", "ok": cls, "nx": nxt, "nd": nd, "our": a.get("tier") is not None, "pos": pos,
                     "fs": (a.get("first_seen") or "")[:10], "ds": (a.get("decided_seen") or "")[:10]})
    b["arows"] = rows


def next_chance(b, pos, word, by_pos):
    """(text, [future sitting dates]) of the next stage at which an amendment
    could be tabled again, from the bill's own stages; the browser picks the
    first date not yet past."""
    if word in ("Agreed", "AgreedOnDivision"):
        return "In the bill", []
    if b["is_act"]:
        return "None: the bill is now an Act", []
    if b["status"] != "live":
        return "None: the bill is no longer before Parliament", []
    cur = b.get("cur_pos")
    if pos is not None and cur is not None and pos == cur and (word in (None, "", "NoDecision")):
        s = by_pos.get(pos)
        return "This stage, still sitting", (s["sittings"] if s else [])
    later = [p for p in AMENDABLE if (pos is None or p > pos) and (cur is None or p >= cur)]
    if not later:
        return "Not recorded", []
    p = later[0]
    s = by_pos.get(p)
    return pos_label(p, b["first"]), (s["sittings"] if s else [])


SCORE = (("won", "Won", ("Agreed", "Agreed on division")),
         ("lost", "Lost", ("Negatived", "Negatived on division")),
         ("dropped", "Dropped", ("Withdrawn", "Not called", "Not moved", "Not selected")))


def scoreboard(rows):
    """C2: our amendments as won / lost / dropped / waiting, overall and per
    stage. [(key, label, count)] plus {stage label: [(key, n)]}."""
    ours = [r for r in rows if r["our"]]
    kind = {oc: k for k, _l, ocs in SCORE for oc in ocs}
    total = {"won": 0, "lost": 0, "dropped": 0, "waiting": 0}
    for r in ours:
        total[kind.get(r["oc"], "waiting")] += 1
    labels = [(k, l) for k, l, _o in SCORE] + [("waiting", "Waiting")]
    return [(k, l, total[k]) for k, l in labels]


def changes(b, today=None):
    """C7: what happened on the bill, newest first: [{d, k, t}] with d an ISO
    day. Sittings, votes, debate packs, vote briefs, and our amendments as the
    sweep first saw them tabled and decided (other amendments counted per day)."""
    today = (today or datetime.date.today()).isoformat()
    out = []
    for s in b["stages"]:
        desc = s["description"] or ""
        if desc.lower() in PROCEDURAL:
            continue
        name = "{0} {1}".format(s["house"], desc.lower()) if s["house"] not in (None, "Unassigned") else desc
        for d in s["sittings"]:
            if str(d)[:10] <= today:
                out.append({"d": str(d)[:10], "k": "Sitting", "t": name})
    for v in b.get("votes") or []:
        if v.get("date"):
            out.append({"d": str(v["date"])[:10], "k": "Vote", "t": v["what"] + (
                " · Ayes {0}, Noes {1}".format(v["ayes"], v["noes"]) if v.get("ayes") else ""), "u": v.get("url")})
    for p in b.get("packs") or []:
        out.append({"d": str(p["date"])[:10], "k": "Debate pack", "t": p["title"], "u": p["href"]})
    for r in b.get("briefs") or []:
        out.append({"d": str(r["date"])[:10], "k": "Vote brief", "t": r["title"], "u": r["href"]})
    others = {}
    for a in b.get("arows") or []:
        if a.get("fs"):
            if a["our"]:
                out.append({"d": a["fs"], "k": "Tabled", "t": "{0} {1} ({2})".format(a["n"], a["h"], a["sg"]).strip()})
            else:
                others[a["fs"]] = others.get(a["fs"], 0) + 1
        if a.get("ds") and a["our"]:
            out.append({"d": a["ds"], "k": "Decided", "t": "{0} {1}: {2}{3}".format(
                a["n"], a["h"], a["oc"].lower(), ", " + a["tl"] if a.get("tl") else "").strip()})
    for d, n in others.items():
        out.append({"d": d, "k": "Tabled", "t": "{0} other amendment{1} (not on our issues)".format(n, "" if n == 1 else "s")})
    out = [c for c in out if c["d"] and c["d"] <= today]
    order = {"Decided": 0, "Vote": 1, "Sitting": 2, "Tabled": 3, "Vote brief": 4, "Debate pack": 5}
    out.sort(key=lambda c: (c["d"], -order.get(c["k"], 9)), reverse=True)
    return out


def amend_summary(rows):
    """'24 of our amendments · 1 agreed · 5 not called' (ours only), or ''."""
    ours = [r for r in rows if r["our"]]
    if not ours:
        return 0, ""
    counts = {}
    for r in ours:
        counts[r["oc"]] = counts.get(r["oc"], 0) + 1
    order = ["Agreed", "Agreed on division", "Negatived on division", "Negatived", "Withdrawn", "Not called",
             "Not moved", "Not selected", "No decision"]
    parts = ["{0} {1}".format(counts[k], k.lower()) for k in order if counts.get(k)]
    parts += ["{0} {1}".format(v, k.lower()) for k, v in counts.items() if k not in order]
    return len(ours), "{0} of our amendment{1} · {2}".format(len(ours), "" if len(ours) == 1 else "s", " · ".join(parts))


# ---------------------------------------------------------------- CSS and scripts

def track_css():
    """Home's stage-track rules, read from templates/home_page.html (".trk",
    ".trk i", ".trk-l"), so the two can never drift apart."""
    try:
        with open(TEMPLATE, encoding="utf-8") as handle:
            text = handle.read()
    except OSError:
        return ""
    return "\n".join(ln for ln in text.splitlines() if ln.lstrip().startswith(".trk"))


CSS = """
.bl { --blue:#4285f4; --violet:#7B61C9; }
.bl-bar { display:flex; flex-wrap:wrap; gap:.5rem; align-items:center; background:#fff; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; padding:.55rem .7rem; margin-bottom:1rem; }
.bl-seg { display:inline-flex; background:#EEF1F6; border-radius:999px; padding:3px; gap:2px; flex-wrap:wrap; }
.bl-seg button { border:0; background:none; font:700 .8rem Roboto, sans-serif; color:#5F6670; padding:.45rem .75rem; border-radius:999px; cursor:pointer; }
.bl-seg button.on { background:#fff; color:#4285f4; box-shadow:0 1px 2px #0002; }
.bl-bar select, .bl-bar input[type=search] { font:500 .84rem Roboto, sans-serif; border:1.5px solid #D6E4FD; border-radius:999px; padding:.42rem .85rem; background:#fff; }
.bl-bar input[type=search] { flex:1; min-width:12rem; }
.bl-s { font-size:.78rem; color:#5F6670; }
.bl-list { display:grid; grid-template-columns:repeat(auto-fill,minmax(20rem,1fr)); gap:.75rem; }
.bl-c { background:#fff; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; padding:.9rem 1rem; display:grid; gap:.45rem; align-content:start; }
.bl-c.closed { opacity:.8; }
.bl-c h3 { margin:0; font:700 1rem/1.3 Roboto, sans-serif; }
.bl-c h3 a { color:#20242a; text-decoration:none; } .bl-c h3 a:hover { color:#2F6FE0; }
.bl-tag { display:inline-block; font:700 .64rem/1 Roboto, sans-serif; letter-spacing:.06em; border-radius:5px; padding:.25rem .4rem; margin-right:.35rem; vertical-align:middle; background:#EEF1F6; color:#5F6670; }
.bl-tag.COMMONS { background:#E6F4EA; color:#137333; } .bl-tag.LORDS { background:#FCE8E6; color:#a50e0e; }
.bl-tag.HOLYROOD, .bl-tag.SENEDD, .bl-tag.STORMONT { background:#EEE8FA; color:#5B43A8; } .bl-tag.ACT { background:#E8F0FE; color:#1a56c4; }
.bl-ar { color:#2F6FE0; font-size:.8rem; font-weight:500; }
.bl-st { font-size:.8rem; color:#5F6670; }
.bl-nx { display:flex; gap:.5rem; align-items:center; flex-wrap:wrap; font-size:.85rem; }
.bl-cd { font:900 .74rem Roboto, sans-serif; background:#FCEBEA; color:#C5221F; border-radius:999px; padding:.12rem .55rem; white-space:nowrap; }
.bl-cd.none { background:#EEF1F6; color:#5F6670; }
.bl-am { font-size:.8rem; color:#20242a; border-top:1px solid #EEF1F6; padding-top:.45rem; }
.bl-empty { color:#5F6670; font-size:.9rem; }
.bl-foot { color:#8A9097; font-size:.78rem; margin-top:1rem; max-width:52rem; }
.bl-tbl { width:100%; border-collapse:collapse; font-size:.85rem; background:#fff; border-radius:14px; overflow:hidden; box-shadow:0 1px 3px #2B2F3314; }
.bl-tbl th { font:700 .66rem Roboto, sans-serif; letter-spacing:.08em; text-transform:uppercase; color:#8A9097; text-align:left; padding:.55rem .6rem; border-bottom:1px solid #E3E8F0; }
.bl-tbl td { padding:.55rem .6rem; border-bottom:1px solid #EEF1F6; vertical-align:top; }
.bl-tbl a { color:#2F6FE0; text-decoration:none; font-weight:500; }
.dec { font:700 .7rem Roboto, sans-serif; border-radius:999px; padding:.12rem .5rem; white-space:nowrap; background:#EEF1F6; color:#5F6670; }
.dec.ag { background:#E6F4EA; color:#1B7F3B; } .dec.neg { background:#FCEBEA; color:#C5221F; } .dec.wd { background:#FFF3CD; color:#7A5B00; } .dec.nc { background:#EEF1F6; color:#5F6670; }
.bl-hero { background:#fff; border-radius:16px; box-shadow:0 1px 3px #2B2F3314; padding:1rem 1.2rem 1.1rem; margin-bottom:1rem; }
.bl-hero .trk { max-width:none; gap:4px; margin-top:.6rem; }
.bl-hero .trk i { height:.9rem; border-radius:4px; }
.bl-hero .trk-l { max-width:none; font-size:.74rem; }
.bl-segs { display:grid; gap:4px; font-size:.64rem; color:#8A9097; text-align:center; margin-top:.25rem; }
.bl-grid { display:grid; grid-template-columns:minmax(0,1.75fr) minmax(0,1fr); gap:1rem; align-items:start; }
.bl-side { display:grid; gap:1rem; }
.bl-panel { background:#fff; border-radius:16px; box-shadow:0 1px 3px #2B2F3314; padding:.9rem 1rem; }
.bl-panel h2 { font:900 1rem/1.2 Roboto, sans-serif; margin:0 0 .6rem; color:#20242a; }
.bl-panel dl { display:grid; grid-template-columns:7rem minmax(0,1fr); gap:.35rem .6rem; margin:0; font-size:.86rem; }
.bl-panel dt { color:#8A9097; font-size:.74rem; text-transform:uppercase; letter-spacing:.05em; padding-top:.1rem; }
.bl-panel dd { margin:0; }
.bl-panel ul { margin:0; padding-left:1rem; display:grid; gap:.35rem; font-size:.86rem; }
.bl-panel a { color:#2F6FE0; text-decoration:none; font-weight:500; }
.bl-jr { position:relative; margin:0; padding:0 0 0 1.4rem; list-style:none; }
.bl-jr::before { content:""; position:absolute; left:.42rem; top:.4rem; bottom:.4rem; width:2px; background:#E3E8F0; }
.bl-jr > li { position:relative; background:#fff; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; padding:.75rem .95rem; margin-bottom:.7rem; }
.bl-jr > li::before { content:""; position:absolute; left:-1.22rem; top:1rem; width:.75rem; height:.75rem; border-radius:50%; background:#fff; border:2px solid #C9CED6; }
.bl-jr > li.done::before { background:#4285f4; border-color:#4285f4; }
.bl-jr > li.now::before { background:#fff; border-color:#C5221F; box-shadow:0 0 0 3px #FCEBEA; }
.bl-jr > li.future { background:#F7F9FC; box-shadow:none; }
.bl-jr h3 { margin:0; font:700 .95rem Roboto, sans-serif; display:flex; justify-content:space-between; gap:.5rem; flex-wrap:wrap; }
.bl-jr h3 span { font:500 .78rem Roboto, sans-serif; color:#8A9097; }
.bl-jr .ln { font-size:.84rem; margin-top:.4rem; }
.bl-jr .ln b { font-weight:700; }
.bl-jr ul { margin:.35rem 0 0; padding-left:1rem; font-size:.84rem; display:grid; gap:.25rem; }
.bl-jr a { color:#2F6FE0; text-decoration:none; }
.bl-amt { margin-top:1.4rem; }
.am-sc { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:.5rem; margin:0 0 .7rem; max-width:34rem; }
.am-sc div { background:#fff; border-radius:12px; box-shadow:0 1px 3px #2B2F3314; padding:.5rem .7rem; }
.am-sc b { display:block; font:900 1.35rem/1.1 Roboto, sans-serif; }
.am-sc span { font-size:.78rem; color:#5F6670; }
.am-sc .won b { color:#1B7F3B; } .am-sc .lost b { color:#C5221F; } .am-sc .dropped b { color:#5F6670; } .am-sc .waiting b { color:#2F6FE0; }
.bl-ch ul { list-style:none; margin:.4rem 0 0; padding:0; font-size:.88rem; }
.bl-ch li { padding:.3rem 0; border-bottom:1px solid #E4E8EE; overflow-wrap:anywhere; }
.bl-ch input[type=date] { font:inherit; padding:.3rem .5rem; border:1.5px solid #D6E4FD; border-radius:8px; }
.bl-amt h2 { font:900 1.15rem Roboto, sans-serif; margin:0 0 .5rem; }
.bl-amt tr.am { cursor:pointer; } .bl-amt tr.am:hover td { background:#F7F9FC; }
.bl-amt tr.tx td { background:#F7F9FC; font-size:.82rem; white-space:pre-wrap; }
.bl-amt .num { font:700 .76rem Roboto Mono, monospace; color:#5F6670; white-space:nowrap; }
.bl-amt label { font-size:.82rem; display:inline-flex; gap:.35rem; align-items:center; }
.bl-cd[data-d] { cursor:default; }
.bl-panel .bl-cd { white-space:normal; display:inline-block; }
@media (max-width: 980px) { .bl-grid { grid-template-columns:1fr; } .bl-panel dl { grid-template-columns:6rem minmax(0,1fr); } }
@media (max-width: 640px) { .bl-tbl thead { display:none; } .bl-tbl td { display:block; border:0; padding:.2rem .6rem; } .bl-tbl tr { display:block; border-bottom:1px solid #EEF1F6; padding:.4rem 0; } .bl-segs { display:none; } }
"""

# The countdown, shared by both pages: data-d holds JSON [[iso, label], ...];
# the first date not yet past is shown as "Today", "Tomorrow" or "in N days".
COUNTDOWN_JS = r"""
function blToday(){ var t = new Date(); return new Date(t.getFullYear(), t.getMonth(), t.getDate()); }
function blParse(s){ var p = String(s).slice(0, 10).split('-'); return new Date(+p[0], +p[1] - 1, +p[2]); }
function blDay(d){ return d.toLocaleDateString('en-GB', {weekday:'short', day:'numeric', month:'short'}); }
function blNext(list){ var t = blToday(); for (var i = 0; i < (list || []).length; i++) { var d = blParse(list[i][0]); if (d >= t) return [d, list[i][1], Math.round((d - t) / 864e5)]; } return null; }
function blIn(n){ return n === 0 ? 'Today' : n === 1 ? 'Tomorrow' : 'in ' + n + ' days'; }
function blCountdowns(root){ [].forEach.call((root || document).querySelectorAll('[data-d]'), function(el){
  var list; try { list = JSON.parse(el.getAttribute('data-d')); } catch (x) { list = []; }
  var n = blNext(list), mode = el.getAttribute('data-m') || 'next';
  if (mode === 'end') { if (!list.length) { el.textContent = 'none recorded'; el.className = 'bl-cd none'; return; }
    var d = blParse(list[0][0]), k = Math.round((d - blToday()) / 864e5);
    el.textContent = k < 0 ? 'ended ' + blDay(d) + ' ' + d.getFullYear() : (k === 0 ? 'ends today' : 'ends ' + blIn(k).toLowerCase() + ' · ' + blDay(d));
    el.className = 'bl-cd' + (k < 0 ? ' none' : ''); return; }
  if (!n) { el.textContent = el.getAttribute('data-none') || 'No date set'; el.className = 'bl-cd none'; return; }
  el.textContent = blIn(n[2]) + ' · ' + blDay(n[0]) + (mode === 'short' ? '' : (n[1] ? ' · ' + n[1] : ''));
  el.className = 'bl-cd'; }); }
"""

INDEX_JS = r"""
(function(){
  var D = window.BL, leg = '', mode = 'bills', q = '', area = '';
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function card(b){
    return '<div class="bl-c' + (b.live ? '' : ' closed') + '"><h3><span class="bl-tag ' + esc(b.tag) + '">' + esc(b.tag) + '</span><a href="/bills/' + esc(b.s) + '.html">' + esc(b.t) + '</a></h3>' +
      (b.ar.length ? '<span class="bl-ar">' + esc(b.ar.join(' · ')) + '</span>' : '') + b.tr +
      '<span class="bl-st">' + esc(b.st) + (b.live ? '' : (b.cn ? ' · ' + esc(b.cn) : ' · closed')) + '</span>' +
      (b.live ? '<div class="bl-nx"><span class="bl-cd" data-d="' + esc(JSON.stringify(b.d)) + '" data-none="' + esc(b.nx && b.nx !== 'none set' ? b.nx : 'No date set') + '"></span></div>' : '') +
      (b.am ? '<div class="bl-am">' + esc(b.am) + '</div>' : '') + '</div>';
  }
  function siRow(s){
    return '<tr><td><a href="' + esc(s.u) + '" target="_blank" rel="noopener">' + esc(s.t) + '</a>' + (s.p ? '<br><span class="bl-s">' + esc(s.p) + '</span>' : '') + '</td><td>' +
      (s.bs ? '<a href="/bills/' + esc(s.bs) + '.html">' + esc(s.a) + '</a>' : esc(s.a || 'not recorded')) + '</td><td>' + esc(s.pr || 'not recorded') + '</td><td>' + esc(s.ld) +
      '</td><td><span class="bl-cd" data-m="end" data-d="' + esc(JSON.stringify(s.dl ? [[s.dl, '']] : [])) + '"></span>' + (s.dk && s.dk !== 'objection' ? ' <span class="bl-s">' + esc(s.dk) + ' period</span>' : '') + '</td></tr>';
  }
  function match(text){ return !q || text.toLowerCase().indexOf(q) >= 0; }
  function draw(){
    var list = document.getElementById('bl-list'), n = document.getElementById('bl-n');
    if (mode === 'sis') {
      var rows = D.sis.filter(function(s){ return (!leg || leg === 'westminster') && (!area || s.ar.indexOf(area) >= 0) && match(s.t + ' ' + (s.a || '')); });
      list.className = '';
      list.innerHTML = rows.length ? '<table class="bl-tbl"><thead><tr><th>Instrument</th><th>Parent Act</th><th>Procedure</th><th>Laid</th><th>Objection period</th></tr></thead><tbody>' + rows.map(siRow).join('') + '</tbody></table>' :
        '<p class="bl-empty">' + (leg && leg !== 'westminster' ? 'SIs are collected for Westminster only.' : 'No statutory instrument matches.') + '</p>';
      n.textContent = rows.length + ' instrument' + (rows.length === 1 ? '' : 's');
    } else {
      var all = D.bills.filter(function(b){ return (mode === 'acts') === b.act && (!leg || b.l === leg); });
      var rows = all.filter(function(b){ return (!area || b.ar.indexOf(area) >= 0) && match(b.t + ' ' + b.w + ' ' + b.ar.join(' ')); });
      rows.sort(function(a, b){ return (b.live - a.live) || 0; });
      list.className = 'bl-list';
      var note = leg && D.notes[leg] && !all.length ? D.notes[leg] : (mode === 'acts' ? 'No Act on the board here.' : 'No bill matches.');
      list.innerHTML = rows.map(card).join('') || '<p class="bl-empty">' + esc(note) + '</p>';
      var live = all.filter(function(b){ return b.live; }).length;
      n.textContent = mode === 'acts' ? all.length + ' Act' + (all.length === 1 ? '' : 's') : live + ' live · ' + (all.length - live) + ' closed';
    }
    blCountdowns(list);
  }
  function seg(id, set){ var el = document.getElementById(id); el.addEventListener('click', function(ev){ var b = ev.target.closest('button'); if (!b) return;
    [].forEach.call(el.querySelectorAll('button'), function(x){ x.classList.toggle('on', x === b); }); set(b.dataset.v); draw(); }); }
  seg('bl-leg', function(v){ leg = v; });
  seg('bl-mode', function(v){ mode = v; });
  document.getElementById('bl-q').addEventListener('input', function(){ q = this.value.toLowerCase(); draw(); });
  document.getElementById('bl-area').addEventListener('change', function(){ area = this.value; draw(); });
  draw();
})();
"""

BILL_JS = r"""
(function(){
  var A = window.BA || [], all = false, stage = '', oc = '';
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  var body = document.getElementById('am-body'); if (!body) { blCountdowns(document); return; }
  function draw(){
    var rows = A.filter(function(a){ return (all || a.our) && (!stage || a.sk === stage) && (!oc || a.oc === oc); });
    body.innerHTML = rows.map(function(a, i){
      return '<tr class="am" data-i="' + i + '"><td><span class="num">' + esc(a.n) + '</span> ' + esc(a.h) + '</td><td>' + a.ld + (a.nsp ? '<br><span class="bl-s">+ ' + a.nsp + ' supporter' + (a.nsp === 1 ? '' : 's') + '</span>' : '') +
        '</td><td>' + esc(a.sg) + '</td><td><span class="dec ' + esc(a.ok) + '">' + esc(a.oc) + (a.tl ? ', ' + esc(a.tl) : '') + '</span></td><td>' + esc(a.nx) +
        (a.nd && a.nd.length ? '<br><span class="bl-cd" data-m="short" data-d="' + esc(JSON.stringify(a.nd.map(function(d){ return [d, '']; }))) + '" data-none="no date set"></span>' : '') + '</td></tr>' +
        '<tr class="tx" hidden><td colspan="5">' + esc(a.tx) + (a.ex ? '\n\nExplanatory statement: ' + esc(a.ex) : '') + (a.sp ? '<br><br>Supporters: ' + a.sp : '') + '</td></tr>';
    }).join('') || '<tr><td colspan="5" class="bl-empty">' + (A.length ? 'No amendment matches.' : 'No amendment recorded for this bill.') + '</td></tr>';
    document.getElementById('am-n').textContent = rows.length + ' shown of ' + (all ? A.length : A.filter(function(a){ return a.our; }).length) + (all ? ' amendments' : ' of ours');
    blCountdowns(body);
  }
  body.addEventListener('click', function(ev){ if (ev.target.closest('a')) return; var tr = ev.target.closest('tr.am'); if (tr && tr.nextSibling) tr.nextSibling.hidden = !tr.nextSibling.hidden; });
  document.getElementById('am-all').addEventListener('change', function(){ all = this.checked; draw(); });
  document.getElementById('am-stage').addEventListener('change', function(){ stage = this.value; draw(); });
  document.getElementById('am-oc').addEventListener('change', function(){ oc = this.value; draw(); });
  [].forEach.call(document.querySelectorAll('[data-stage]'), function(a){ a.addEventListener('click', function(){ stage = this.getAttribute('data-stage'); document.getElementById('am-stage').value = stage;
    if (this.hasAttribute('data-all')) { all = true; document.getElementById('am-all').checked = true; } draw(); }); });
  draw(); blCountdowns(document);
})();
"""


def _page(title, body, data_js, js):
    return ("<!doctype html><html lang=\"en-GB\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>" + e(title) + " · CitizenGO staff</title>"
            "<link href=\"https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&family=Roboto+Mono:wght@500;700&display=swap\" rel=\"stylesheet\">"
            "<style>body{font-family:Roboto,-apple-system,'Segoe UI',sans-serif;color:#20242a;margin:0}/*__BRAND_CSS__*/" + track_css() + CSS +
            "</style></head><body><div class=\"bl\">" + body + "</div><script>" + data_js + COUNTDOWN_JS + js + "</script></body></html>")


def _data(name, value):
    return "window.{0} = {1};".format(name, json.dumps(value, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))


# ---------------------------------------------------------------- the index

def _track(b):
    from src import home_page
    return home_page._track_html(b["track"], track_labels(b["track"]))


def visible_sis(sis_rows, bills_by_id, labels, found=None, hidden=None):
    """The SIs tab's rows. An SI kept on a term alone (reason "taxonomy") that
    the session judge scored 0 (src/loose.py) goes to `hidden`; one made
    under an Act on the board stays, whatever its title."""
    from src import loose
    out = []
    for s in sis_rows:
        areas = _json(s.get("areas"), []) or []
        if s.get("reason") == "taxonomy" and areas and all(a in HIDDEN for a in areas):
            continue                         # migration only: shown nowhere
        if s.get("reason") == "taxonomy" and loose.set_aside(found or {}, "uk_sis", s.get("id"), hidden, s.get("name"), s.get("url")):
            continue
        acts = _json(s.get("acts"), []) or []
        parent = bills_by_id.get(s.get("bill_id"))
        out.append({"t": s.get("name"), "u": s.get("url"), "p": s.get("paper") or "", "pr": s.get("procedure"),
                    "ld": _day(s.get("laid")), "dl": s.get("deadline"), "dk": s.get("deadline_kind"),
                    "a": parent["title"] if parent else (acts[0] if acts else ""), "bs": parent["slug"] if parent else None,
                    "ar": [str(labels.get(a, a)) for a in areas if a not in HIDDEN], "st": s.get("status")})
    return out


def index_html(bills, sis_rows, labels, built=None, verdicts=None):
    from src import loose
    by_id = {b["id"]: b for b in bills if b["id"] is not None}
    data = []
    for b in bills:
        n, line = amend_summary(b["arows"])
        data.append({"s": b["slug"], "t": b["title"], "l": b["leg"], "tag": b["house_tag"], "ar": b["areas"], "w": b["why"],
                     "tr": _track(b), "st": b["stage"], "d": b["dates"], "nx": b["next_text"], "live": b["status"] == "live",
                     "act": b["is_act"], "cn": b["closed_note"] or "", "am": line})
    hidden = []
    sis = visible_sis(sis_rows, by_id, labels, verdicts, hidden)
    notes = {"senedd": "No Senedd bill on our issues in the store: the Senedd's bills (sd_bills) match none of our terms yet.",
             "stormont": "No Stormont bill on the board.", "holyrood": "No Holyrood bill on the board."}
    issues = sorted({a for b in bills for a in b["areas"]} | {a for s in sis for a in s["ar"]})
    body = (_header("Bills" + (" · built " + e(built) if built else ""), "Bills we track") +
            '<div class="bl-bar"><div class="bl-seg" id="bl-leg"><button data-v="" class="on">All</button>' +
            "".join('<button data-v="{0}">{1}</button>'.format(k, e(v)) for k, v in LEGS) + '</div>'
            '<div class="bl-seg" id="bl-mode"><button data-v="bills" class="on">Bills</button><button data-v="acts">Acts</button>'
            '<button data-v="sis">SIs</button></div>'
            '<select id="bl-area" aria-label="Issue"><option value="">All issues</option>' +
            "".join("<option>{0}</option>".format(e(a)) for a in issues) + '</select>'
            '<input id="bl-q" type="search" placeholder="Find a bill or instrument" aria-label="Find a bill or instrument">'
            '<span class="bl-s" id="bl-n"></span></div><div id="bl-list" class="bl-list">' +
            "".join('<div class="bl-c"><h3><a href="/bills/{0}.html">{1}</a></h3><span class="bl-st">{2}</span></div>'.format(
                e(b["slug"]), e(b["title"]), e(b["stage"])) for b in bills) + '</div>'
            '<p class="bl-foot">The board is the week\'s edition (Home\'s Bills card) with the bills that have closed. Stages, sponsors and '
            'sitting dates are the Bills API\'s; amendments are those the weekly sweep stored, "ours" being the ones on our issues. '
            'Acts are the bills that received Royal Assent. SIs are the statutory instruments laid in this Parliament on our issues, or made '
            'under an Act on the board, with the end of the objection period as Parliament\'s procedure record dates it.</p>' +
            loose.hidden_html(hidden, "SI", "SIs"))
    return _page("Bills", body, _data("BL", {"bills": data, "sis": sis, "notes": notes}), INDEX_JS)


def _header(eyebrow, title):
    from src import brand
    return brand.header(eyebrow, e(title))


# ---------------------------------------------------------------- a bill's page

def _journey(b):
    """The stages, in order, each with its own amendments, votes and debates;
    the steps still to come after them, from the track."""
    items = []
    seen_pos = set()
    cur_pos = b.get("cur_pos")
    for s in b["stages"]:
        desc = s["description"] or ""
        if desc.lower() in PROCEDURAL:
            continue
        pos = track_pos(s["house"], desc, b["first"])
        if pos is not None:
            seen_pos.add(pos)
        if b["is_act"] or (cur_pos is not None and pos is not None and pos < cur_pos):
            state = "done"
        elif pos is not None and pos == cur_pos:
            state = "now"
        else:
            state = "done" if pos is None or cur_pos is None else "future"
        name = "{0}: {1}".format(s["house"], desc) if s["house"] not in (None, "Unassigned") else desc
        sit = s["sittings"]
        when = ""
        if sit:
            when = _day(sit[0]) if len(sit) == 1 else "{0} sittings, {1} to {2}".format(len(sit), _day(sit[0]), _day(sit[-1]))
        lines = []
        mine = [a for a in b["arows"] if a["sk"] == str(s["id"])]
        ours = [a for a in mine if a["our"]]
        if mine:
            n, line = amend_summary(mine)
            lines.append('<div class="ln">{0}{1} · <a href="#amendments" data-stage="{2}">{3}</a></div>'.format(
                e(line) if line else "None of ours", " (of {0} tabled)".format(len(mine)), e(str(s["id"])),
                "see ours" if ours else "see all"))
            if ours:
                lines.append("<ul>" + "".join('<li><span class="num">{0}</span> {1} · {2} <span class="dec {3}">{4}</span></li>'.format(
                    e(a["n"]), e(a["h"]), a["ld"], e(a["ok"]), e(a["oc"] + (", " + a["tl"] if a.get("tl") else ""))) for a in ours[:4]) +
                    ('<li><a href="#amendments" data-stage="{0}">+ {1} more</a></li>'.format(e(str(s["id"])), len(ours) - 4) if len(ours) > 4 else "") + "</ul>")
        for v in [v for v in b["votes"] if v["stage"] == s["id"]]:
            lines.append('<div class="ln"><b>Vote</b> · {0}{1} · <a href="{2}" target="_blank" rel="noopener">division ↗</a>{3}</div>'.format(
                e(v["what"]), " · Ayes {0}, Noes {1}".format(e(v["ayes"]), e(v["noes"])) if v["ayes"] else "", e(v["url"]),
                ' · <a href="{0}">vote brief →</a>'.format(e(v["brief"])) if v["brief"] else ""))
        for p in [p for p in b["packs"] if p["stage"] == s["id"]]:
            lines.append('<div class="ln"><b>Debate</b> · <a href="{0}">{1}</a> · {2}</div>'.format(e(p["href"]), e(p["title"]), e(_day(p["date"]))))
        for p in [p for p in b["preps"] if p["stage"] == s["id"]]:
            lines.append('<div class="ln"><b>Prep sheet</b> · <a href="{0}">{1}</a></div>'.format(e(p["href"]), e(_day(p["date"]))))
        if state == "now" and sit:
            lines.append('<div class="ln"><span class="bl-cd" data-d="{0}" data-none="no sitting still to come"></span></div>'.format(
                e(json.dumps([[d, ""] for d in sit]))))
        items.append('<li class="{0}"><h3>{1}<span>{2}</span></h3>{3}</li>'.format(state, e(name), e(when), "".join(lines)))
    if b["leg"] == "westminster" and not b["is_act"] and b["status"] == "live" and b["stages"]:
        top = max(seen_pos) if seen_pos else -1
        for pos in range(top + 1, 12):
            if pos == 10:
                continue
            items.append('<li class="future"><h3>{0}<span>not yet scheduled</span></h3></li>'.format(e(pos_label(pos, b["first"]))))
    if not items:
        return ('<p class="bl-empty">{0}</p>'.format(
            "Stage history is not collected for {0} bills yet: the stage above is the board's.".format(
                dict(LEGS).get(b["leg"], "these")) if b["leg"] != "westminster" else "Stage history not recorded."))
    return '<ol class="bl-jr">' + "".join(items) + "</ol>"


def _glance(b, ours_line):
    rows = []
    if b["type"]:
        rows.append(("Type", e(b["type"])))
    if b.get("reference"):
        rows.append(("Reference", e(b["reference"])))
    sp = [s for s in b["sponsors"] if s.get("name")]
    if sp:
        def who(s):
            if s.get("member_id") and s.get("house") in ("Commons", "Lords"):
                link = '<a href="/politicians/{0}/{1}.html">{2}</a>'.format("mps" if s["house"] == "Commons" else "peers", s["member_id"], e(s["name"]))
            else:
                link = e(s["name"])
            return link + (' <span class="bl-s">({0}{1})</span>'.format(e(s["house"]) if s.get("house") else "",
                                                                       ", " + e(s["organisation"]) if s.get("organisation") else "")
                           if s.get("house") or s.get("organisation") else "")
        rows.append(("Sponsor" if len(sp) == 1 else "Sponsors", "<br>".join(who(s) for s in sp)))
    if b["status"] == "live":
        rows.append(("Next", '<span class="bl-cd" data-d="{0}" data-none="{1}"></span>'.format(
            e(json.dumps(b["dates"])), e(b["next_text"] if b["next_text"] and b["next_text"] != "none set" else "No date set"))))
    elif b.get("closed_note"):
        rows.append(("Closed", e(b["closed_note"])))
    if b["areas"]:
        rows.append(("Our issues", e(" · ".join(b["areas"]))))
    if ours_line:
        rows.append(("Our amendments", e(ours_line)))
    if b["why"]:
        rows.append(("Why we track it", e(b["why"])))
    if b["url"]:
        rows.append(("Source", '<a href="{0}" target="_blank" rel="noopener">{1} ↗</a>'.format(
            e(b["url"]), "bills.parliament.uk" if "bills.parliament.uk" in b["url"] else "the parliament's page")))
    return '<div class="bl-panel"><h2>At a glance</h2><dl>' + "".join("<dt>{0}</dt><dd>{1}</dd>".format(k, v) for k, v in rows) + "</dl></div>"


def _briefing(b):
    links = []
    for p in sorted(b["preps"], key=lambda p: p["date"]):
        links.append('<li><a href="{0}">Prep sheet: {1} →</a></li>'.format(e(p["href"]), e(_day(p["date"]))))
    for p in sorted(b["packs"], key=lambda p: p["date"], reverse=True):
        links.append('<li><a href="{0}">Debate pack: {1} →</a> <span class="bl-s">{2}</span></li>'.format(
            e(p["href"]), e(p["title"]), e(_day(p["date"]))))
    for r in b["briefs"]:
        links.append('<li><a href="{0}">Vote brief: {1} →</a> <span class="bl-s">{2}</span></li>'.format(
            e(r["href"]), e(r["title"].split(": ", 1)[-1] if ": " in r["title"] else r["title"]), e(r.get("outcome") or "")))
    if not links:
        return ""
    return '<div class="bl-panel"><h2>Briefing</h2><ul>' + "".join(links) + "</ul></div>"


def _regulations(b):
    """S1: the SIs made under this Act."""
    if not b["sis"] and not b["is_act"]:
        return ""
    rows = "".join(
        '<tr><td><a href="{0}" target="_blank" rel="noopener">{1}</a>{2}</td><td>{3}</td><td>{4}</td><td><span class="bl-cd" data-m="end" data-d="{5}"></span>{6}</td></tr>'.format(
            e(s.get("url")), e(s.get("name")), '<br><span class="bl-s">{0}</span>'.format(e(s["paper"])) if s.get("paper") else "",
            e(s.get("procedure") or "not recorded"), e(_day(s.get("laid")) or "not recorded"),
            e(json.dumps([[s["deadline"], ""]] if s.get("deadline") else [])),
            ' <span class="bl-s">{0} period</span>'.format(e(s["deadline_kind"])) if s.get("deadline_kind") not in (None, "objection") else "")
        for s in b["sis"])
    return ('<div class="bl-panel" style="margin-bottom:1rem"><h2>Regulations made under this Act</h2>' +
            ('<table class="bl-tbl" style="box-shadow:none"><thead><tr><th>Instrument</th><th>Procedure</th><th>Laid</th><th>Objection period</th></tr></thead><tbody>' +
             rows + '</tbody></table>' if rows else '<p class="bl-empty">No statutory instrument made under it in the store yet.</p>') +
            '<p class="bl-s" style="margin:.5rem 0 0">From the statutory instruments service; the objection period\'s end is the date '
            'Parliament\'s procedure record gives it. An affirmative instrument has none: it needs approval instead.</p></div>')


def _changed(b):
    """C7: the What changed panel; the browser fills it from window.BC."""
    if not b.get("changes"):
        return ""
    return ('<div class="bl-panel bl-ch" style="margin-bottom:1rem"><h2>What changed</h2><div class="bl-bar">'
            '<div class="bl-seg" id="ch-seg"><button data-v="7" class="on">Past week</button><button data-v="31">Past month</button>'
            '<button data-v="0">Since…</button></div><input type="date" id="ch-d" aria-label="Since" hidden>'
            '<span class="bl-s" id="ch-n"></span></div><ul id="ch-l"></ul></div>')


CHANGED_JS = r"""
(function(){
  var C = window.BC || [], l = document.getElementById('ch-l'); if (!l) return;
  var inp = document.getElementById('ch-d'), seg = document.getElementById('ch-seg');
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function ago(n){ var d = new Date(); d.setDate(d.getDate() - n); return d.toISOString().slice(0, 10); }
  function fmt(d){ var x = new Date(d + 'T12:00:00'); return x.toLocaleDateString('en-GB', {day: 'numeric', month: 'short', year: 'numeric'}); }
  function draw(since){
    var rows = C.filter(function(c){ return c.d >= since; });
    l.innerHTML = rows.slice(0, 60).map(function(c){ var t = c.u ? '<a href="' + esc(c.u) + '">' + esc(c.t) + '</a>' : esc(c.t);
      return '<li><span class="bl-s">' + esc(fmt(c.d)) + '</span> <b>' + esc(c.k) + '</b> · ' + t + '</li>'; }).join('') ||
      '<li class="bl-empty">Nothing recorded since ' + esc(fmt(since)) + '. Last change: ' + (C.length ? esc(fmt(C[0].d)) + ', ' + esc(C[0].k.toLowerCase()) : 'none') + '.</li>';
    document.getElementById('ch-n').textContent = rows.length + ' change' + (rows.length === 1 ? '' : 's') + ' since ' + fmt(since) + (rows.length > 60 ? ' (latest 60 shown)' : '');
  }
  seg.addEventListener('click', function(ev){ var b = ev.target.closest('button'); if (!b) return;
    [].forEach.call(seg.querySelectorAll('button'), function(x){ x.classList.toggle('on', x === b); });
    var n = +b.dataset.v; inp.hidden = n !== 0; if (n) draw(ago(n)); else { if (!inp.value) inp.value = ago(14); draw(inp.value); } });
  inp.addEventListener('change', function(){ if (inp.value) draw(inp.value); });
  draw(ago(7));
})();
"""


def bill_html(b):
    from src import home_page
    n, ours_line = amend_summary(b["arows"])
    big = home_page._track_html(b["track"], track_labels(b["track"]))
    names = seg_names(b["track"])
    segs = ('<div class="bl-segs" style="grid-template-columns:repeat({0},1fr)">{1}</div>'.format(
        len(names), "".join("<span>{0}</span>".format(e(x)) for x in names)) if names else "")
    leg = dict(LEGS).get(b["leg"], "")
    hero = ('<div class="bl-hero"><span class="bl-tag {0}">{0}</span> <b>{1}</b>{2}{3}{4}{5}</div>'.format(
        e(b["house_tag"]), e(b["stage"] or ("Royal Assent" if b["is_act"] else "")),
        ' · <span class="bl-s">{0}</span>'.format(e(b["closed_note"])) if b["status"] != "live" and b.get("closed_note") else "",
        big or '<p class="bl-s">The track has no step for this stage.</p>', segs if big else "",
        '<div class="bl-nx" style="margin-top:.6rem"><span class="bl-cd" data-d="{0}" data-none="{1}"></span></div>'.format(
            e(json.dumps(b["dates"])), e(b["next_text"] if b["next_text"] and b["next_text"] != "none set" else "No date set"))
        if b["status"] == "live" else ""))
    stages = [(str(s["id"]), "{0} {1}".format(s["house"], (s["description"] or "").lower())) for s in b["stages"]
              if any(a["sk"] == str(s["id"]) for a in b["arows"])]
    outcomes = sorted({a["oc"] for a in b["arows"]})
    amt = ""
    if b["leg"] == "westminster" and b["arows"]:
        sc = scoreboard(b["arows"])
        board = ('<div class="am-sc">' + "".join('<div class="{0}"><b>{1}</b><span>{2}</span></div>'.format(k, n, e(l)) for k, l, n in sc) +
                 '</div>') if sum(n for _k, _l, n in sc) else ""
        amt = ('<section class="bl-amt" id="amendments"><h2>Our amendments</h2>' + board.replace("{", "{{").replace("}", "}}") + '<div class="bl-bar">'
               '<select id="am-stage" aria-label="Stage"><option value="">Every stage</option>' +
               "".join('<option value="{0}">{1}</option>'.format(e(k), e(v)) for k, v in stages) + '</select>'
               '<select id="am-oc" aria-label="Outcome"><option value="">Every outcome</option>' +
               "".join("<option>{0}</option>".format(e(o)) for o in outcomes) + '</select>'
               '<label><input type="checkbox" id="am-all"> Show every amendment to the bill ({0})</label>'
               '<span class="bl-s" id="am-n"></span></div>'
               '<table class="bl-tbl"><thead><tr><th>Amendment</th><th>Sponsor</th><th>Stage</th><th>Outcome</th><th>Next chance</th></tr></thead>'
               '<tbody id="am-body"></tbody></table><p class="bl-foot">Ours: the amendments on our issues (the weekly sweep\'s match). '
               'Click a row for its text. The outcome is the Bills API\'s decision; "next chance" is the next stage of the bill at which '
               'it could be tabled again.</p></section>').format(len(b["arows"]))
    eyebrow = "Bills · {0}{1}".format(e(leg), " · " + e(b["type"]) if b["type"] else "")
    body = (_header(eyebrow, b["title"]) + '<p class="bl-s" style="margin:-.4rem 0 .8rem"><a href="/bills.html">← All bills</a>' +
            (" · " + e(b["long_title"]) if b.get("long_title") else "") + "</p>" + hero +
            '<div class="bl-grid"><div>' + _changed(b) + _regulations(b) + '<h2 style="font:900 1.15rem Roboto,sans-serif;margin:.2rem 0 .7rem">Its journey</h2>' +
            _journey(b) + '</div><div class="bl-side">' + _glance(b, ours_line) + _briefing(b) + '</div></div>' + amt)
    rows = [{k: v for k, v in a.items() if k != "pos"} for a in b["arows"]]
    return _page(b["title"], body, _data("BC", b.get("changes") or []) + _data("BA", rows), BILL_JS + CHANGED_JS)


# ---------------------------------------------------------------- writing

def write(site_dir, conn, areas=None, markdown=None, edition_date=None, built=None):
    """Write site_dir/bills.html and site_dir/bills/<slug>.html; returns the paths."""
    from src import brand, home_page, loose
    bills, sis_rows = gather(conn, markdown, areas, edition_date, site_dir)
    out_dir = os.path.join(site_dir, "bills")
    os.makedirs(out_dir, exist_ok=True)
    for old in glob.glob(os.path.join(out_dir, "*.html")):
        os.remove(old)
    paths = []
    path = os.path.join(site_dir, "bills.html")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(brand.inject(index_html(bills, sis_rows, areas or {}, built, loose.verdicts(conn))), "bills.html"))
    paths.append(path)
    for b in bills:
        rel = "bills/{0}.html".format(b["slug"])
        with open(os.path.join(site_dir, rel), "w", encoding="utf-8") as handle:
            handle.write(home_page.wrap(brand.inject(bill_html(b)), rel))
        paths.append(os.path.join(site_dir, rel))
    return paths
