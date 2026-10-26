"""The staff site's Elections page (26 October 2026): what is coming up, what
has just happened, and next May at a glance.

    build(site_dir, conn, today=None) -> path of site_dir/elections.html

Three sections:

  1. Coming up: every election with a date to come that the store holds.
     Democracy Club's Every Election ballots (upcoming_elections: Westminster
     and devolved by-elections, mayors, PCCs, council by-elections and
     scheduled council polls), Open Council Data's vacancies to come
     (council_byelections, status 'upcoming': the party defending, and
     vacancies with no date yet), and next May's scheduled council elections
     (councillors.next_election). Each with its date, area (linked to the
     council or seat page where the site has one), the party defending where
     a source gives it, and a countdown worked out in the browser.
  2. Recent results: Westminster by-elections since the 2024 general
     election (seat_results), the latest council elections (local_results,
     with the year-on-year change in seats from council_history) and council
     by-elections since the general election (council_byelections).
  3. Next May at a glance: the councils whose councillors' terms end in May,
     with seats up, current control (src/councils.control) and counts by
     control, plus Open Council Data's cycle and notes.

Sources, credited in the footer: Democracy Club (Every Election), Open
Council Data UK (CC BY-SA 4.0), Parliament's election results site, each
council election's Wikipedia article (CC BY-SA). Nothing is guessed: a
defending party is shown only where Open Council Data gives one (council
by-elections) or the seat's last result does (Westminster); otherwise the
card says it is not recorded.
"""

from __future__ import annotations

import datetime
import html
import json
import os
import re

GENERAL_ELECTION = "2024-07-04"
KINDS = {"parl": "Westminster by-election", "sp": "Holyrood", "senedd": "Senedd", "nia": "Stormont",
         "mayor": "Mayor", "pcc": "Police and Crime Commissioner", "gla": "London Assembly",
         "local": "Council election", "ref": "Referendum"}
HISTORY_KEYS = (("con", "Con"), ("lab", "Lab"), ("ld", "LD"), ("green", "Green"), ("ref", "Reform"),
                ("pc", "Plaid"), ("snp", "SNP"), ("other", "Ind/other"))


def e(text):
    return html.escape(str(text if text is not None else ""), quote=True)


def _day(iso, year=True):
    try:
        d = datetime.date.fromisoformat(str(iso)[:10])
    except (TypeError, ValueError):
        return ""
    return d.strftime("%-d %b %Y" if year else "%-d %b")


def key(name):
    """Council and ward names as the sources spell them: 'Brighton & Hove' =
    'Brighton and Hove', 'St. James's' = 'St James's'."""
    s = (name or "").lower().replace("&", " and ").replace("st.", "st ")
    s = re.sub(r"\b(council|borough|city of|county|district|metropolitan|royal borough of|london borough of)\b", " ", s)
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s).split())


def _rows(conn, sql, args=()):
    try:
        return conn.execute(sql, args).fetchall()
    except Exception:                                       # noqa: BLE001  (a store without the table)
        return []


def next_may(today):
    return today.year if today < datetime.date(today.year, 5, 1) else today.year + 1


# -- lookups ---------------------------------------------------------------------

def council_index(conn):
    """{key(name): {code, name, slug, control}} for every council with a page."""
    from src import councils as cl
    out = {}
    for code, name, ctl in _rows(conn, "SELECT code, name, control FROM council"):
        out[key(name)] = {"code": code, "name": name, "slug": cl.slug(name), "control": ctl}
    return out


def seat_index(conn):
    """{2024 seat code: {name, slug}} and {key(name): code}."""
    from src import constituencies as cs
    seats = {}
    for code, seat in _rows(conn, "SELECT current, seat FROM seat_results WHERE election = '2024' AND elected = 1"):
        seats[code] = {"name": seat, "slug": cs.slug(seat)}
    return seats, {key(s["name"]): c for c, s in seats.items()}


def _council_link(idx, *names):
    for n in names:
        c = idx.get(key(n))
        if c:
            return c
    return None


def _party_chip(party, colour):
    if not party:
        return '<span class="el-mu">not recorded</span>'
    return '<span class="el-chip"><i style="background:{0}"></i>{1}</span>'.format(e(colour), e(party))


# -- 1. coming up ------------------------------------------------------------------

def coming_up(conn, today):
    """[{d, kind, title, area, href, ward, defending, colour, seats, url, src}] by date
    (undated vacancies last)."""
    from src import councils as cl
    from src import constituencies as cs
    t = today.isoformat()
    cidx = council_index(conn)
    seats, seat_by_name = seat_index(conn)
    ocd = {}
    for d, council, ward, defending, ctl, url in _rows(conn, "SELECT poll_date, council, ward, defending, control, url FROM council_byelections "
                                                             "WHERE status = 'upcoming'"):
        ocd[(key(council), key(ward))] = {"d": d, "council": council, "ward": ward, "defending": defending, "control": ctl,
                                          "url": url, "used": False}
    out, scheduled = [], {}
    for (eid, d, kind, title, org, oslug, division, dcode, nseats, total, byel, cancelled, reason, url) in _rows(
            conn, "SELECT election_id, poll_date, kind, title, organisation, org_slug, division, division_code, seats, seats_total, "
                  "by_election, cancelled, reason, url FROM upcoming_elections WHERE level = 'ballot' AND poll_date >= ? "
                  "ORDER BY poll_date, election_id", (t,)):
        if kind == "local" and not byel:            # a scheduled council poll: one line per council and date
            g = scheduled.setdefault((org, d), {"seats": 0, "wards": 0, "url": url, "oslug": oslug, "cancelled": 0})
            g["seats"] += nseats or 0
            g["wards"] += 1
            continue
        item = {"d": d, "kind": KINDS.get(kind, kind or "Election"), "title": title, "area": org or "", "href": None,
                "ward": division, "defending": None, "colour": None, "seats": nseats, "url": url, "src": "Democracy Club",
                "cancelled": bool(cancelled), "reason": reason}
        if kind == "local":
            item["kind"] = "Council by-election"
            c = _council_link(cidx, org or "", (oslug or "").replace("-", " "))
            if c:
                item["area"], item["href"] = c["name"], "/councils/{0}.html".format(c["slug"])
            hit = ocd.get((key(org), key(division))) or (ocd.get((key(c["name"]), key(division))) if c else None)
            if hit:
                hit["used"] = True
                item["defending"] = cl.party(hit["defending"]) if hit["defending"] else None
                item["colour"] = cl.colour(item["defending"]) if item["defending"] else None
                item["src"] = "Democracy Club; defending: Open Council Data"
        elif kind == "parl":
            code = seat_by_name.get(key(division or org))
            if code:
                item["area"], item["href"], item["ward"] = seats[code]["name"], "/constituencies/{0}.html".format(seats[code]["slug"]), None
                last = _rows(conn, "SELECT party FROM seat_results WHERE current = ? AND elected = 1 AND poll_date IS NOT NULL "
                                   "AND poll_date < ? ORDER BY poll_date DESC LIMIT 1", (code, d))
                if last:
                    item["defending"], item["colour"] = last[0][0], cs.colour(last[0][0])
        else:
            if kind in ("sp", "senedd", "nia") and byel:
                item["kind"] += " by-election"
            c = _council_link(cidx, org or "")
            if c and kind == "mayor":
                item["href"] = "/councils/{0}.html".format(c["slug"])
        out.append(item)
    for (org, d), g in scheduled.items():
        c = _council_link(cidx, org or "", (g["oslug"] or "").replace("-", " "))
        out.append({"d": d, "kind": "Council election", "title": "{0} council election".format(org), "area": c["name"] if c else org,
                    "href": "/councils/{0}.html".format(c["slug"]) if c else None,
                    "ward": "{0} seat{1} in {2} ward{3}".format(g["seats"], "" if g["seats"] == 1 else "s", g["wards"], "" if g["wards"] == 1 else "s"),
                    "defending": None, "colour": None, "seats": g["seats"], "url": g["url"], "src": "Democracy Club", "cancelled": False})
    for hit in ocd.values():                       # vacancies Democracy Club does not list yet
        if hit["used"] or (hit["d"] and hit["d"] < t):
            continue
        c = _council_link(cidx, hit["council"])
        party = cl.party(hit["defending"]) if hit["defending"] else None
        out.append({"d": hit["d"], "kind": "Council by-election", "title": "{0}: {1}".format(hit["council"], hit["ward"]),
                    "area": c["name"] if c else hit["council"], "href": "/councils/{0}.html".format(c["slug"]) if c else None,
                    "ward": hit["ward"], "defending": party, "colour": cl.colour(party) if party else None, "seats": 1,
                    "url": hit["url"], "src": "Open Council Data", "cancelled": False})
    return sorted(out, key=lambda i: (i["d"] is None, i["d"] or "", i["kind"] != "Westminster by-election", i["area"], i["ward"] or ""))


# -- 2. recent results ---------------------------------------------------------------

def westminster_byelections(conn, since=GENERAL_ELECTION):
    """[{d, seat, href, winner, party, colour, share, majority, second, prev, result, url}] newest first."""
    from src import constituencies as cs
    seats, _ = seat_index(conn)
    groups = {}
    for code, label, d, seat, cand, party, share, pos, elected, majority, url in _rows(
            conn, "SELECT current, election, poll_date, seat, candidate, party, share, position, elected, majority, url FROM seat_results "
                  "WHERE election LIKE '%by-election' AND poll_date > ? ORDER BY poll_date, current, position", (since,)):
        groups.setdefault((code, label), {"d": d, "code": code, "seat": seat, "rows": [], "url": url})["rows"].append(
            {"cand": cand, "party": party, "share": share, "pos": pos, "elected": elected, "maj": majority})
    out = []
    for (code, _label), g in groups.items():
        win = next((r for r in g["rows"] if r["elected"]), None)
        if not win:
            continue
        second = next((r for r in g["rows"] if r["pos"] == 2), None)
        prev = _rows(conn, "SELECT party FROM seat_results WHERE current = ? AND elected = 1 AND poll_date IS NOT NULL AND poll_date < ? "
                           "ORDER BY poll_date DESC LIMIT 1", (code, g["d"]))
        prev = prev[0][0] if prev else None
        result = None
        if prev:
            result = "hold" if cs.family(prev) == cs.family(win["party"]) and (cs.family(prev) != "Others" or prev == win["party"]) else "gain"
        s = seats.get(code)
        out.append({"d": g["d"], "seat": s["name"] if s else g["seat"], "href": "/constituencies/{0}.html".format(s["slug"]) if s else None,
                    "winner": win["cand"], "party": win["party"], "colour": cs.colour(win["party"]), "share": win["share"],
                    "majority": win["maj"], "second": second, "prev": prev, "result": result, "url": g["url"]})
    return sorted(out, key=lambda r: r["d"], reverse=True)


def _plausible(url, name):
    """local_results rows came from a Wikipedia search; keep those whose
    article names the council (one York search found New York's)."""
    first = re.sub(r"[^A-Za-z]", "_", name or "").split("_")[0]
    return bool(first) and first in (url or "") and "New_York" not in (url or "")


def council_elections(conn, years=2):
    """The latest `years` years of local_results, per council: {council, href, year,
    seats, by party [(family, colour, n)], change [(label, n)], control}."""
    from src import councils as cl
    from src import constituencies as cs
    fc = cs.family_colours()
    names = {code: (name, cl.slug(name)) for code, name in _rows(conn, "SELECT code, name FROM council")}
    hist = {}
    for code, year, seats, ctl in _rows(conn, "SELECT code, year, seats, control FROM council_history"):
        hist[(code, year)] = (json.loads(seats or "{}"), ctl)
    got = [str(y) for (y,) in _rows(conn, "SELECT DISTINCT election FROM local_results ORDER BY election DESC")]
    got = [y for y in got if re.fullmatch(r"\d{4}", y)][:years]
    out = []
    for year in got:
        per = {}
        for code, party, url in _rows(conn, "SELECT council_code, party, url FROM local_results WHERE election = ? AND elected = 1", (year,)):
            if code not in names or not _plausible(url, names[code][0]) or "(United States)" in (party or ""):
                continue
            p = per.setdefault(code, {"url": url, "fam": {}})
            f = cs.family(party)
            p["fam"][f] = p["fam"].get(f, 0) + 1
        for code, p in per.items():
            now, before = hist.get((code, int(year))), hist.get((code, int(year) - 1))
            change = []
            if now and before:
                for k, label in HISTORY_KEYS:
                    a = (now[0].get(k) or 0) + ((now[0].get("ukip") or 0) if k == "ref" else 0)
                    b = (before[0].get(k) or 0) + ((before[0].get("ukip") or 0) if k == "ref" else 0)
                    if a != b:
                        change.append((label, a - b))
            ctl = cl.control(now[1]) if now else cl.control((_rows(conn, "SELECT control FROM council WHERE code = ?", (code,)) or [("",)])[0][0])
            out.append({"code": code, "council": names[code][0], "href": "/councils/{0}.html".format(names[code][1]), "year": year,
                        "seats": sum(p["fam"].values()), "fam": sorted(((f, fc.get(f, "#BFC4CA"), n) for f, n in p["fam"].items()), key=lambda x: -x[2]),
                        "change": change, "control": ctl["label"], "ccol": ctl["colour"], "url": p["url"]})
    return sorted(out, key=lambda r: (-int(r["year"]), r["council"]))


def council_byelections(conn, since=GENERAL_ELECTION):
    """[{d, council, href, ward, frm, to, fcol, tcol, result}] newest first, from Open Council Data."""
    from src import councils as cl
    cidx = council_index(conn)
    out = []
    for d, council, ward, frm, to, result, url in _rows(
            conn, "SELECT poll_date, council, ward, defending, winner, result, url FROM council_byelections "
                  "WHERE status = 'result' AND poll_date > ? ORDER BY poll_date DESC, council, ward", (since,)):
        c = _council_link(cidx, council)
        out.append({"d": d, "council": council, "href": "/councils/{0}.html".format(c["slug"]) if c else None, "ward": ward,
                    "frm": frm, "to": to, "fcol": cl.colour(cl.party(frm)), "tcol": cl.colour(cl.party(to)), "result": result, "url": url})
    return out


def byelection_tally(rows):
    """{party: [gains, losses, holds]} over council by-election results, by our party names."""
    from src import councils as cl
    out = {}
    for r in rows:
        if not r["result"]:
            continue
        frm, to = cl.party(r["frm"]), cl.party(r["to"])
        if r["result"] == "hold":
            out.setdefault(to, [0, 0, 0])[2] += 1
        else:
            out.setdefault(to, [0, 0, 0])[0] += 1
            out.setdefault(frm, [0, 0, 0])[1] += 1
    return out


# -- 3. next May ----------------------------------------------------------------------

def next_may_councils(conn, year):
    """[{code, council, href, type, up, total, control, ccol, firm, lead, cycle, ocd_up, note}] for every
    council whose councillors' terms end in May `year`, plus any Open Council Data lists that we do not."""
    from src import councils as cl
    cidx = council_index(conn)
    due = {}
    for council, model, cycle, up, total, ctl, note in _rows(
            conn, "SELECT council, model, cycle, seats_up, total, control, note FROM council_elections_due WHERE year = ? "
                  "AND model NOT IN ('Mayor', 'Note')", (year,)):
        due[key(council)] = {"council": council, "model": model, "cycle": cycle, "up": up, "total": total, "control": ctl, "note": note}
    out, seen = [], set()
    like = "{0}-05-%".format(year)
    for code, name, ctl, up, total in _rows(
            conn, "SELECT c.code, c.name, c.control, SUM(CASE WHEN m.next_election LIKE ? THEN 1 ELSE 0 END), COUNT(*) "
                  "FROM council c JOIN councillors m ON m.council_code = c.code GROUP BY c.code HAVING SUM(CASE WHEN m.next_election LIKE ? THEN 1 ELSE 0 END) > 0",
            (like, like)):
        k = key(name)
        seen.add(k)
        info, d = cl.control(ctl), due.get(k, {})
        out.append({"code": code, "council": name, "href": "/councils/{0}.html".format(cl.slug(name)), "type": cl.type_of(code),
                    "up": up, "total": total, "control": info["label"], "ccol": info["colour"], "firm": info["firm"], "lead": info["lead"],
                    "cycle": d.get("cycle"), "ocd_up": d.get("up"), "note": d.get("note")})
    for k, d in due.items():
        if k in seen:
            continue
        c = cidx.get(k)
        info = cl.control(d["control"])
        out.append({"code": c["code"] if c else None, "council": d["council"], "href": "/councils/{0}.html".format(c["slug"]) if c else None,
                    "type": cl.type_of(c["code"]) if c else (d["model"] or "Council"), "up": None, "total": d["total"],
                    "control": info["label"], "ccol": info["colour"], "firm": info["firm"], "lead": info["lead"],
                    "cycle": d["cycle"], "ocd_up": d["up"], "note": d["note"]})
    return sorted(out, key=lambda r: r["council"])


def control_counts(rows):
    """[(label, colour, n)]: one-party majorities (and mayors) by party, everything else as no overall control."""
    from src import councils as cl
    out = {}
    for r in rows:
        if r["firm"] and r["lead"]:
            label, col = "{0} majority".format(cl.SHORT.get(r["lead"], r["lead"])), r["ccol"]
        else:
            label, col = "No overall control", "#C9CED6"
        out.setdefault(label, [col, 0])[1] += 1
    return sorted(((k, v[0], v[1]) for k, v in out.items()), key=lambda x: (x[0] == "No overall control", -x[2], x[0]))


def mayors_due(conn, year):
    return [c for (c,) in _rows(conn, "SELECT council FROM council_elections_due WHERE year = ? AND model = 'Mayor' ORDER BY council", (year,))]


def due_note(conn, year):
    got = _rows(conn, "SELECT note FROM council_elections_due WHERE year = ? AND model = 'Note'", (year,))
    if not got or not got[0][0]:
        return []
    return [p.strip() for p in got[0][0].split(";") if p.strip() and not p.strip().startswith(("Elections Scheduled", "Single authority Mayors"))]


# -- page --------------------------------------------------------------------------------

CSS = """
.el-kpis { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:.6rem; margin-bottom:1rem; }
.el-kpis div { background:#fff; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; padding:.7rem .9rem; }
.el-kpis b { display:block; font:900 1.6rem/1.1 Roboto, sans-serif; color:#20242a; }
.el-kpis span { font-size:.8rem; color:#5F6670; }
.el-nav { display:flex; flex-wrap:wrap; gap:.4rem; margin:0 0 1rem; } .el-nav a { font:700 .8rem Roboto, sans-serif; color:#2F6FE0; background:#fff; border-radius:999px; padding:.42rem .8rem; box-shadow:0 1px 3px #2B2F3314; text-decoration:none; }
.el-sec { margin:0 0 1.6rem; } .el-sec > h2 { font:900 1.25rem/1.2 Roboto, sans-serif; margin:0 0 .25rem; color:#20242a; }
.el-sec > p.el-lede { margin:0 0 .8rem; color:#5F6670; font-size:.88rem; max-width:52rem; }
.el-sec h3 { font:900 1rem/1.2 Roboto, sans-serif; margin:1.1rem 0 .5rem; color:#20242a; }
.el-bar { display:flex; flex-wrap:wrap; gap:.5rem; align-items:center; background:#fff; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; padding:.55rem .7rem; margin-bottom:.75rem; }
.el-seg { display:inline-flex; background:#EEF1F6; border-radius:999px; padding:3px; gap:2px; flex-wrap:wrap; }
.el-seg button { border:0; background:none; font:700 .8rem Roboto, sans-serif; color:#5F6670; padding:.42rem .75rem; border-radius:999px; cursor:pointer; }
.el-seg button.on { background:#fff; color:#4285f4; box-shadow:0 1px 2px #0002; }
.el-bar input { flex:1; min-width:12rem; font:500 .84rem Roboto, sans-serif; border:1.5px solid #D6E4FD; border-radius:999px; padding:.42rem .85rem; background:#fff; }
.el-list { display:grid; grid-template-columns:repeat(auto-fill,minmax(19rem,1fr)); gap:.7rem; }
.el-c { background:#fff; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; padding:.8rem .9rem; display:grid; grid-template-columns:3.6rem minmax(0,1fr); gap:.7rem; align-items:start; border-left:5px solid transparent; }
.el-c.cx { opacity:.6; }
.el-d { background:#F4F7FC; border-radius:10px; text-align:center; padding:.4rem .2rem; font:900 .72rem/1.15 Roboto, sans-serif; color:#2F6FE0; text-transform:uppercase; }
.el-d b { display:block; font-size:1.35rem; color:#20242a; }
.el-c .k { font:700 .66rem Roboto, sans-serif; letter-spacing:.06em; text-transform:uppercase; color:#8A9097; }
.el-c .t { font:700 .95rem/1.3 Roboto, sans-serif; color:#20242a; } .el-c .t a { color:#20242a; text-decoration:none; } .el-c .t a:hover { color:#2F6FE0; }
.el-c .w { font-size:.84rem; color:#3c4148; }
.el-c .m { display:flex; flex-wrap:wrap; gap:.4rem .7rem; align-items:center; margin-top:.35rem; font-size:.78rem; color:#5F6670; }
.el-cd { font:700 .72rem/1 Roboto, sans-serif; padding:.3rem .5rem; border-radius:999px; background:#E8F0FE; color:#2F6FE0; white-space:nowrap; }
.el-cd.soon { background:#FFF3CD; color:#7A5B00; } .el-cd.past { background:#EEF1F6; color:#5F6670; }
.el-chip { display:inline-flex; gap:.35rem; align-items:center; } .el-chip i { width:.62rem; height:.62rem; border-radius:2px; display:inline-block; }
.el-mu { color:#8A9097; }
.el-wrap { background:#fff; border-radius:16px; box-shadow:0 1px 3px #2B2F3314; overflow-x:auto; }
table.el { border-collapse:collapse; width:100%; font-size:.86rem; min-width:42rem; }
.el th { font:700 .66rem Roboto, sans-serif; letter-spacing:.08em; text-transform:uppercase; color:#8A9097; text-align:left; padding:.6rem .75rem; border-bottom:1px solid #E3E8F0; white-space:nowrap; }
.el td { padding:.55rem .75rem; border-bottom:1px solid #EEF1F6; vertical-align:top; }
.el td a { color:#20242a; font-weight:700; text-decoration:none; } .el td a:hover { color:#2F6FE0; } .el td:last-child a { white-space:nowrap; font-weight:500; color:#2F6FE0; }
.el td.n, .el th.n { font-variant-numeric:tabular-nums; text-align:right; }
.el-tag { font:700 .66rem/1 Roboto, sans-serif; letter-spacing:.04em; padding:.3rem .45rem; border-radius:999px; background:#EEF1F6; color:#5F6670; white-space:nowrap; text-transform:uppercase; }
.el-tag.gain { background:#FFE3E0; color:#9A1B10; } .el-tag.hold { background:#E3F4E8; color:#1B5E31; }
.el-stack { display:flex; height:.7rem; border-radius:4px; overflow:hidden; gap:1px; min-width:8rem; } .el-stack i { display:block; height:100%; }
.el-fams { display:flex; flex-wrap:wrap; gap:.2rem .6rem; font-size:.76rem; color:#5F6670; margin-top:.3rem; }
.el-ch { font-size:.78rem; } .el-ch .up { color:#1B7F3B; font-weight:700; } .el-ch .dn { color:#B80000; font-weight:700; }
.el-grid2 { display:grid; grid-template-columns:minmax(0,1.6fr) minmax(0,1fr); gap:1rem; align-items:start; }
.el-panel { background:#fff; border-radius:16px; box-shadow:0 1px 3px #2B2F3314; padding:.9rem 1rem; }
.el-panel h3 { margin-top:0; }
.el-hb { display:grid; gap:.45rem; } .el-hb div { display:grid; grid-template-columns:9.5rem minmax(0,1fr) 2.6rem; gap:.5rem; align-items:center; font-size:.8rem; }
.el-hb i { display:block; height:12px; border-radius:4px; } .el-hb b { text-align:right; font-variant-numeric:tabular-nums; }
.el-tally td.n { width:4rem; }
.el-more { margin:.6rem 0 0; } .el-more button { font:700 .8rem Roboto, sans-serif; color:#2F6FE0; background:#fff; border:1.5px solid #D6E4FD; border-radius:999px; padding:.42rem .9rem; cursor:pointer; }
.el-empty { color:#5F6670; font-size:.9rem; }
.el-notes { margin:.6rem 0 0; padding-left:1.1rem; color:#5F6670; font-size:.8rem; }
.el-foot { color:#8A9097; font-size:.78rem; margin-top:1rem; max-width:56rem; } .el-foot a { color:#2F6FE0; }
@media (max-width: 980px) { .el-grid2 { grid-template-columns:1fr; } .el-kpis { grid-template-columns:repeat(2,minmax(0,1fr)); } }
"""

JS = r"""
(function(){
  var MS = 864e5, now = new Date(); now.setHours(0, 0, 0, 0);
  [].forEach.call(document.querySelectorAll('[data-cd]'), function(el){
    var p = el.getAttribute('data-cd').split('-'), d = new Date(+p[0], +p[1] - 1, +p[2]), n = Math.round((d - now) / MS);
    el.textContent = n < 0 ? 'polls closed' : n === 0 ? 'polling day' : n === 1 ? 'tomorrow' : n < 14 ? 'in ' + n + ' days' :
      n < 70 ? 'in ' + Math.round(n / 7) + ' weeks' : 'in ' + Math.round(n / 30.4) + ' months';
    el.className = 'el-cd' + (n < 0 ? ' past' : n <= 14 ? ' soon' : '');
  });
  function filt(seg, list, attr){ var s = document.getElementById(seg), l = document.getElementById(list); if (!s || !l) return;
    s.addEventListener('click', function(ev){ var b = ev.target.closest('button'); if (!b) return;
      [].forEach.call(s.querySelectorAll('button'), function(x){ x.classList.toggle('on', x === b); });
      [].forEach.call(l.querySelectorAll('[' + attr + ']'), function(c){ c.hidden = !!b.dataset.v && c.getAttribute(attr).indexOf(b.dataset.v) < 0; }); }); }
  filt('el-upseg', 'el-up', 'data-k');
  // a long table: a filter row of buttons on one attribute, a search box, the first 40 rows until "Show all"
  function pager(bodyId, segId, attr, qId, moreId){
    var body = document.getElementById(bodyId), seg = document.getElementById(segId), q = document.getElementById(qId),
        more = document.getElementById(moreId), want = '', all = false;
    if (!body) return;
    function draw(){ var shown = 0, v = (q && q.value || '').toLowerCase();
      [].forEach.call(body.querySelectorAll('tr'), function(tr){ var ok = (!want || tr.getAttribute(attr) === want) && (!v || tr.textContent.toLowerCase().indexOf(v) >= 0);
        if (ok) shown++; tr.hidden = !ok || (!all && !v && shown > 40); });
      if (more) more.hidden = all || !!v || shown <= 40; }
    if (q) q.addEventListener('input', draw);
    if (seg) seg.addEventListener('click', function(ev){ var b = ev.target.closest('button'); if (!b) return;
      [].forEach.call(seg.querySelectorAll('button'), function(x){ x.classList.toggle('on', x === b); }); want = b.dataset.v; draw(); });
    if (more) more.querySelector('button').addEventListener('click', function(){ all = true; draw(); });
    draw();
  }
  pager('el-ce', 'el-ceseg', 'data-y', 'el-cq', 'el-cmore');
  pager('el-by', 'el-bseg', 'data-r', 'el-bq', 'el-bmore');
})();
"""


def _area(name, href):
    return '<a href="{0}">{1}</a>'.format(e(href), e(name)) if href else e(name)


def _card(i):
    d = i["d"]
    when = ('<div class="el-d">{0}<b>{1}</b>{2}</div>'.format(e(_day(d)[-8:-5] if d else ""), e(d[8:10].lstrip("0") if d else "?"), e(d[:4] if d else ""))
            if d else '<div class="el-d">Date<b>?</b>to set</div>')
    kslug = "westminster" if i["kind"].startswith("Westminster") else "byelection" if i["kind"] == "Council by-election" else \
        "council" if i["kind"] == "Council election" else "other"
    meta = '<span>Defending: {0}</span>'.format(_party_chip(i["defending"], i["colour"])) if i["kind"] != "Council election" else ""
    cd = '<span class="el-cd" data-cd="{0}">{1}</span>'.format(e(d), e(_day(d))) if d else '<span class="el-cd past">date not yet set</span>'
    if i.get("cancelled"):
        cd = '<span class="el-tag">cancelled</span>' + (' <span class="el-mu">{0}</span>'.format(e(i.get("reason"))) if i.get("reason") else "")
    link = ' · <a href="{0}" target="_blank" rel="noopener">source ↗</a>'.format(e(i["url"])) if i.get("url") else ""
    return ('<div class="el-c{0}" data-k="{1}" style="border-left-color:{2}">{3}<div><div class="k">{4}</div><div class="t">{5}</div>'
            '{6}<div class="m">{7}{8}<span class="el-mu">{9}{10}</span></div></div></div>').format(
        " cx" if i.get("cancelled") else "", kslug, e(i["colour"] or "transparent"), when, e(i["kind"]), _area(i["area"], i["href"]),
        '<div class="w">{0}</div>'.format(e(i["ward"])) if i.get("ward") else "", cd, meta, e(i["src"]), link)


def _stack(fam):
    total = sum(n for _f, _c, n in fam) or 1
    return '<div class="el-stack">' + "".join('<i style="width:{0:.1f}%;background:{1}" title="{2}: {3}"></i>'.format(
        100.0 * n / total, e(c), e(f), n) for f, c, n in fam) + '</div>'


def build(site_dir, conn, today=None):
    from src import brand, home_page
    from src import constituencies as cs
    today = today or datetime.date.today()
    may = next_may(today)
    up = coming_up(conn, today)
    wb = westminster_byelections(conn)
    ce = council_elections(conn)
    cb = council_byelections(conn)
    nm = next_may_councils(conn, may)
    counts = control_counts(nm)
    mayors = mayors_due(conn, may)
    notes = due_note(conn, may)
    tally = byelection_tally(cb)
    seen = (_rows(conn, "SELECT MAX(seen) FROM upcoming_elections") or [(None,)])[0][0]

    # Next May's scheduled councils, as one card in Coming up (the table is section 3)
    may_day = None
    got = _rows(conn, "SELECT next_election, COUNT(*) FROM councillors WHERE next_election LIKE ? GROUP BY 1 ORDER BY 2 DESC LIMIT 1", ("{0}-05-%".format(may),))
    if got:
        may_day = got[0][0]
    cards = list(up)
    # When Democracy Club lists next May's polls council by council, they become one card here (the table is section 3).
    per_day = {}
    for i in cards:
        if i["kind"] == "Council election":
            per_day.setdefault(i["d"], []).append(i)
    for d, group in per_day.items():
        if len(group) > 10:
            cards = [i for i in cards if not (i["kind"] == "Council election" and i["d"] == d)]
            cards.append({"d": d, "kind": "Council election", "title": "", "area": "Scheduled council elections: {0} councils".format(len(group)),
                          "href": "#next-may", "ward": "{0:,} seats up, as Democracy Club lists the ballots".format(sum(i["seats"] or 0 for i in group)),
                          "defending": None, "colour": None, "url": None, "src": "Democracy Club", "cancelled": False})
    if nm and may_day and not any(i["kind"] == "Council election" and i["d"] == may_day for i in cards):
        cards.append({"d": may_day, "kind": "Council election", "title": "", "area": "Scheduled council elections: {0} councils".format(len(nm)),
                      "href": "#next-may", "ward": "{0:,} seats up, by our councillor records".format(sum(r["up"] or 0 for r in nm)),
                      "defending": None, "colour": None, "url": None, "src": "Open Council Data", "cancelled": False})
    cards.sort(key=lambda i: (i["d"] is None, i["d"] or ""))
    dated = [i for i in cards if i["d"] and not i.get("cancelled")]
    soon = sum(1 for i in dated if i["d"] <= (today + datetime.timedelta(days=30)).isoformat())
    kinds = [("", "All"), ("westminster", "Westminster"), ("byelection", "Council by-elections"), ("council", "Council elections"), ("other", "Devolved, mayors, PCCs")]
    present = {("westminster" if i["kind"].startswith("Westminster") else "byelection" if i["kind"] == "Council by-election" else
                "council" if i["kind"] == "Council election" else "other") for i in cards}
    nxt = dated[0] if dated else None
    gains = sum(1 for r in cb if r["result"] == "gain")

    kpis = ('<div class="el-kpis">'
            '<div><b>{0}</b><span>{1}</span></div><div><b>{2}</b><span>polls in the next 30 days</span></div>'
            '<div><b>{3}</b><span>council by-elections since July 2024 · {4} changed hands</span></div>'
            '<div><b>{5}</b><span>councils voting in May {6}</span></div></div>').format(
        e(_day(nxt["d"], False)) if nxt else "None", ("next poll: " + e(nxt["area"])) if nxt else "no poll in the store", soon, len(cb), gains, len(nm), may)

    sec1 = ('<section class="el-sec" id="coming-up"><h2>Coming up</h2><p class="el-lede">Every election with a date to come that the monitor holds, '
            'soonest first. The countdown is worked out in your browser. A council by-election\'s defending party is Open Council Data\'s; '
            'a Westminster seat\'s is its last result.</p>'
            '<div class="el-bar"><div class="el-seg" id="el-upseg">' + "".join(
                '<button data-v="{0}" class="{1}">{2}</button>'.format(k, "on" if not k else "", e(lab)) for k, lab in kinds if not k or k in present) +
            '</div><span class="el-mu" style="font-size:.8rem">{0} listed</span></div>'.format(len(cards)) +
            ('<div class="el-list" id="el-up">' + "".join(_card(i) for i in cards) + '</div>' if cards else
             '<p class="el-empty">No election with a date to come is in the store yet: tools/pull_elections.py fills it.</p>') + '</section>')

    # 2. recent results
    if wb:
        rows = "".join(
            '<tr><td>{0}</td><td>{1}</td><td><span class="el-chip"><i style="background:{2}"></i>{3}</span><br><span class="el-mu">{4}</span></td>'
            '<td class="n">{5}</td><td class="n">{6}</td><td>{7}</td><td>{8}</td><td><a href="{9}" target="_blank" rel="noopener">results ↗</a></td></tr>'.format(
                e(_day(r["d"])), _area(r["seat"], r["href"]), e(r["colour"]), e(r["party"]), e(r["winner"]),
                "{0:.1f}%".format(r["share"]) if r["share"] is not None else "", "{0:,}".format(r["majority"]) if r["majority"] else "",
                ('<span class="el-tag {0}">{0}</span>'.format(r["result"]) + (' <span class="el-mu">from {0}</span>'.format(e(r["prev"])) if r["result"] == "gain" else "")) if r["result"] else "",
                '{0} <span class="el-mu">{1}</span>'.format(e(r["second"]["party"]), "{0:.1f}%".format(r["second"]["share"]) if r["second"]["share"] is not None else "") if r["second"] else "",
                e(r["url"])) for r in wb)
        westminster = ('<div class="el-wrap"><table class="el"><tr><th>Polling day</th><th>Seat</th><th>Winner</th><th class="n">Share</th><th class="n">Majority</th>'
                       '<th>Result</th><th>Runner-up</th><th></th></tr>' + rows + '</table></div>')
    else:
        westminster = '<p class="el-empty">No Westminster by-election since the 2024 general election is in the store.</p>'

    years = sorted({r["year"] for r in ce}, reverse=True)
    if ce:
        rows = "".join(
            '<tr data-y="{0}"><td>{1}</td><td>{2}</td><td class="n">{3}</td><td>{4}<div class="el-fams">{5}</div></td><td class="el-ch">{6}</td>'
            '<td><span class="el-chip"><i style="background:{7}"></i>{8}</span></td><td><a href="{9}" target="_blank" rel="noopener">results ↗</a></td></tr>'.format(
                e(r["year"]), _area(r["council"], r["href"]), e(r["year"]), r["seats"], _stack(r["fam"]),
                " ".join('<span><span class="el-chip"><i style="background:{0}"></i>{1}</span> {2}</span>'.format(e(c), e(cs.SHORT.get(f, f)), n) for f, c, n in r["fam"]),
                " ".join('<span class="{0}">{1} {2:+d}</span>'.format("up" if n > 0 else "dn", e(lab), n) for lab, n in r["change"]) or '<span class="el-mu">no change recorded</span>',
                e(r["ccol"]), e(r["control"]), e(r["url"])) for r in ce)
        local = ('<div class="el-bar"><div class="el-seg" id="el-ceseg"><button data-v="" class="on">All</button>' + "".join(
            '<button data-v="{0}">May {0}</button>'.format(e(y)) for y in years) + '</div>'
            '<input id="el-cq" type="search" placeholder="Find a council or party" aria-label="Find a council or party">'
            '<span class="el-mu" style="font-size:.8rem">{0} councils</span></div>'.format(len(ce)) +
            '<div class="el-wrap"><table class="el"><thead><tr><th>Council</th><th>Year</th><th class="n">Seats won</th><th>Winners by party</th>'
            '<th>Change in seats held on the year</th><th>Control after</th><th></th></tr></thead><tbody id="el-ce">' + rows + '</tbody></table></div>'
            '<div class="el-more" id="el-cmore"><button>Show all {0}</button></div>'.format(len(ce)))
    else:
        local = '<p class="el-empty">No council election results are in the store.</p>'

    if cb:
        rows = "".join(
            '<tr data-r="{0}"><td>{1}</td><td>{2}</td><td>{3}</td><td><span class="el-chip"><i style="background:{4}"></i>{5}</span></td>'
            '<td><span class="el-chip"><i style="background:{6}"></i>{7}</span></td><td>{8}</td></tr>'.format(
                e(r["result"] or ""), e(_day(r["d"])), _area(r["council"], r["href"]), e(r["ward"]), e(r["fcol"]), e(r["frm"] or ""),
                e(r["tcol"]), e(r["to"] or ""), '<span class="el-tag {0}">{0}</span>'.format(r["result"]) if r["result"] else "") for r in cb)
        tl = sorted(tally.items(), key=lambda kv: (-(kv[1][0] - kv[1][1]), -kv[1][2], kv[0]))
        trows = "".join('<tr><td><span class="el-chip"><i style="background:{0}"></i>{1}</span></td><td class="n">{2}</td><td class="n">{3}</td>'
                        '<td class="n">{4}</td><td class="n"><b>{5:+d}</b></td></tr>'.format(
                            e(_colour_of(p)), e(p), g, l, h, g - l) for p, (g, l, h) in tl)
        byel = ('<div class="el-grid2"><div><div class="el-bar"><div class="el-seg" id="el-bseg"><button data-v="" class="on">All</button>'
                '<button data-v="gain">Changed hands</button><button data-v="hold">Held</button></div>'
                '<input id="el-bq" type="search" placeholder="Find a council, ward or party" aria-label="Find a council, ward or party"></div>'
                '<div class="el-wrap"><table class="el"><thead><tr><th>Date</th><th>Council</th><th>Ward</th><th>Held by</th><th>Won by</th><th></th></tr></thead>'
                '<tbody id="el-by">' + rows + '</tbody></table></div><div class="el-more" id="el-bmore"><button>Show all {0}</button></div></div>'.format(len(cb)) +
                '<div class="el-panel"><h3>Gains and losses since July 2024</h3><table class="el el-tally" style="min-width:0"><tr><th>Party</th>'
                '<th class="n">Gains</th><th class="n">Losses</th><th class="n">Holds</th><th class="n">Net</th></tr>' + trows + '</table>'
                '<p class="el-mu" style="font-size:.76rem;margin:.6rem 0 0">From Open Council Data\'s from and to parties. Independents and '
                'local parties are counted as Open Council Data names them.</p></div></div>')
    else:
        byel = '<p class="el-empty">No council by-election results are in the store yet: tools/pull_elections.py fills them.</p>'

    sec2 = ('<section class="el-sec" id="results"><h2>Recent results</h2><p class="el-lede">Westminster by-elections since the 2024 general election, '
            'the latest council elections and every council by-election since July 2024.</p>'
            '<h3>Westminster by-elections</h3>' + westminster +
            '<h3>Council elections</h3><p class="el-mu" style="font-size:.8rem;margin:0 0 .5rem">Seats won are the winners in each council\'s '
            'election results; the change is the council\'s make-up against a year earlier (Open Council Data), so it counts defections too.</p>' + local +
            '<h3>Council by-elections</h3>' + byel + '</section>')

    # 3. next May
    if nm:
        mx = max(n for _l, _c, n in counts) or 1
        bars = "".join('<div><span>{0}</span><span><i style="width:{1:.0f}%;background:{2}"></i></span><b>{3}</b></div>'.format(
            e(lab), 100.0 * n / mx, e(c), n) for lab, c, n in counts)
        rows = "".join(
            '<tr><td>{0}</td><td>{1}</td><td class="n">{2}</td><td class="n">{3}</td><td><span class="el-chip"><i style="background:{4}"></i>{5}</span></td>'
            '<td>{6}</td><td class="el-mu">{7}</td></tr>'.format(
                _area(r["council"], r["href"]), e(r["type"]), "" if r["up"] is None else r["up"],
                "{0}{1}".format(r["ocd_up"] if r["ocd_up"] is not None else "", " of {0}".format(r["total"]) if r["total"] and r["ocd_up"] is not None else ""),
                e(r["ccol"]), e(r["control"]), e(r["cycle"] or ""), e((r["note"] or "").replace(";", ""))) for r in nm)
        sec3 = ('<section class="el-sec" id="next-may"><h2>May {0} at a glance</h2><p class="el-lede">{1} councils with councillors whose terms end in May {0}: '
                '{2:,} seats by our councillor records. Control is the council\'s today.</p>'.format(may, len(nm), sum(r["up"] or 0 for r in nm)) +
                '<div class="el-grid2" style="margin-bottom:1rem"><div class="el-panel"><h3>Councils voting, by control</h3><div class="el-hb">' + bars + '</div>' +
                ('<p style="font-size:.84rem;margin:.9rem 0 0"><b>Mayors also elected:</b> {0}.</p>'.format(e(", ".join(mayors))) if mayors else "") +
                '</div>' + ('<div class="el-panel"><h3>Notes</h3><ul class="el-notes">' + "".join('<li>{0}</li>'.format(e(n)) for n in notes) +
                            '</ul><p class="el-mu" style="font-size:.74rem;margin:.5rem 0 0">As Open Council Data UK gives them.</p></div>' if notes else "<div></div>") +
                '</div><div class="el-wrap"><table class="el"><tr><th>Council</th><th>Type</th><th class="n">Seats up</th>'
                '<th class="n">Open Council Data</th><th>Control now</th><th>Cycle</th><th>Note</th></tr>' + rows + '</table></div></section>')
    else:
        sec3 = ('<section class="el-sec" id="next-may"><h2>May {0} at a glance</h2><p class="el-empty">No council in the store has councillors whose '
                'terms end in May {0}.</p></section>').format(may)

    page = ("<!doctype html><html lang=\"en-GB\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>Elections · CitizenGO staff</title>"
            "<link href=\"https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&display=swap\" rel=\"stylesheet\">"
            "<style>body{font-family:Roboto,-apple-system,'Segoe UI',sans-serif;color:#20242a;margin:0}/*__BRAND_CSS__*/" + CSS + "</style></head><body>" +
            brand.header("Elections · as of " + e(_day(today.isoformat())), "Elections") + kpis +
            '<nav class="el-nav"><a href="#coming-up">Coming up</a><a href="#results">Recent results</a><a href="#next-may">May {0} at a glance</a></nav>'.format(may) +
            sec1 + sec2 + sec3 +
            '<p class="el-foot">Sources: elections to come from <a href="https://elections.democracyclub.org.uk/" target="_blank" rel="noopener">Democracy Club\'s '
            'Every Election</a>{0}; council by-elections (to come and results), defending parties, next May\'s cycles and notes from '
            '<a href="https://www.opencouncildata.co.uk/" target="_blank" rel="noopener">Open Council Data UK</a> (CC BY-SA 4.0); councillors and council '
            'make-up also from Open Council Data UK; Westminster by-elections from Parliament\'s '
            '<a href="https://electionresults.parliament.uk/" target="_blank" rel="noopener">election results site</a>; council election results from '
            'each election\'s Wikipedia article (CC BY-SA). Party colours are the site\'s own.</p>'.format(
                ", read " + e(_day(seen[:10])) if seen else "") +
            "<script>" + JS + "</script></body></html>")
    path = os.path.join(site_dir, "elections.html")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(brand.inject(page), "elections.html"))
    return path


def _colour_of(party):
    from src import councils as cl
    return cl.colour(party)
