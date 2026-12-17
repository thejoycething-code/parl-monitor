"""Sitting calendar for the country editions: /<code>/sittings.html.

Christopher, 28 October 2026 ("Start A4"): the UK parity tracker's package
A4. The UK's Sitting calendar (src/sittings_page.py) draws each legislature's
sitting days four months ahead, confirmed where a published list says so.
The country editions keep no recess calendars, but they do keep their
chambers' published plenary days, and this module draws those with the UK's
own page and rule, every chamber a "listed" one with no usual pattern:

  * a plenary day on a published agenda is confirmed (country_agenda kind
    "plenary", the run a plenary point says it spans, e.g. Poland's
    "(4 days, to 23 Oct)"; the agenda run's announced next sitting;
    Australia's au_sitting_days; Hungary's hu_sittings);
  * up to the last day the chamber's published agenda reaches, any other
    weekday is not a sitting;
  * beyond it, "no list published yet". Nothing is expected, because nothing
    here knows a chamber's usual week or its recesses.

Future days come from the agenda's latest run only (a sitting cancelled since
must not linger); days before that run stay as they were read.

THE CANADIAN HOUSE HAS A CALENDAR (29 October 2026): the House publishes its
sitting calendar a year ahead (src/ca_calendar.py, ca_house_calendar). For
the Canada edition the House is drawn as the UK draws Westminster: a day on
the published agenda is confirmed; beyond the agenda, a weekday outside the
calendar's recesses and non-sitting days is expected; past the last
calendar day read, no list is published yet. Every other chamber, the
Senate included, is as above.

    write(site_dir, code, name, conn, today) -> [paths]
"""

from __future__ import annotations

import datetime
import os

from src import sittings_page as sp

PALETTE = ("#0b6e4f", "#9c1c2b", "#5b3fa0", "#b4471a", "#2f6fe0", "#7a5b00", "#00796b", "#6a1b9a", "#455a64")
KEY = tuple(k for k in sp.KEY if k[1] not in ("Expected to sit", "Recess", "Non-sitting day"))


def _rows(conn, sql, args=()):
    try:
        cur = conn.execute(sql, args)
    except Exception:                                       # noqa: BLE001 - table absent
        return []
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def sittings(conn, code, today):
    """{chamber: {"days": {iso: label}, "upto": iso, "read": iso, "src": text}}."""
    from src import agenda, country_countdown as cdn, country_site
    ccs = country_site.members(code)
    since = (today - datetime.timedelta(days=14)).isoformat()
    out = {}

    def leg(cc, tag):
        name = cdn._title(tag) if tag else cc.upper()
        return "{0} · {1}".format(country_site._cc_name(cc), name) if len(ccs) > 1 else name

    def note(name, day, label, upto=None, read=None, src=""):
        x = out.setdefault(name, {"days": {}, "upto": None, "read": "", "src": src})
        if day:
            x["days"].setdefault(day, label)
        if upto and (not x["upto"] or upto > x["upto"]):
            x["upto"] = upto
        if read and read > x["read"]:
            x["read"] = read
        x["src"] = x["src"] or src
    for cc in ccs:
        run = agenda.latest_run(conn, cc)
        run_date = run[0] if run else None
        for p in _rows(conn, "SELECT date, body, kind, last_seen FROM country_agenda WHERE cc = ? AND kind = 'plenary' "
                             "AND date >= ?", (cc, since)):
            if not p["date"] or (run_date and p["date"] >= run_date and p["last_seen"] != run_date):
                continue
            name = leg(cc, cdn.chamber_tag(cc, p["body"]))
            for d in cdn._sitting_days(p):
                if d.isoformat() >= since:
                    note(name, d.isoformat(), "", read=run_date, src="the chamber's published agenda")
        if run:
            horizon, next_sitting = run[3], run[4]
            tags = {cdn.chamber_tag(cc, r["body"]) for r in _rows(
                conn, "SELECT DISTINCT body FROM country_agenda WHERE cc = ? AND kind = 'plenary' AND last_seen = ?", (cc, run_date))}
            for tag in tags:
                name = leg(cc, tag)
                mine = [d for d in out.get(name, {}).get("days", {})]
                note(name, None, "", upto=horizon or (max(mine) if mine else None), read=run_date)
            if next_sitting and next_sitting >= since and len(tags) == 1:
                note(leg(cc, next(iter(tags))), next_sitting, "", read=run_date, src="the chamber's published agenda")
    if "au" in ccs:
        for r in _rows(conn, "SELECT chamber, date, last_seen FROM au_sitting_days WHERE date >= ?", (since,)):
            name = leg("au", cdn.chamber_tag("au", {"house": "House of Representatives", "senate": "Senate"}.get(
                r["chamber"], r["chamber"])))
            note(name, r["date"], "", upto=r["date"], read=r["last_seen"], src="the Parliament's sitting calendar")
    if "hu" in ccs:
        for r in _rows(conn, "SELECT date, kind, last_seen FROM hu_sittings WHERE date >= ?", (since,)):
            note("Országgyűlés", r["date"], "rendkívüli ülés" if r["kind"] == "Rendkívüli" else "", upto=r["date"],
                 read=r["last_seen"], src="the Országgyűlés W-API")
    return {k: v for k, v in out.items() if v["days"]}


HOUSE_CALENDAR = "the House's sitting calendar (www.ourcommons.ca/en/sitting-calendar)"


def house_calendar(conn, code, today):
    """(chamber name, calendar days, recess and non-sitting rows, read) for the
    Canada edition's House; None elsewhere or before the first read."""
    from src import ca_calendar, country_countdown as cdn
    if code != "ca":
        return None
    days, read = ca_calendar.load(conn)
    if not days:
        return None
    name = cdn._title(cdn.chamber_tag("ca", "House"))
    since = (today - datetime.timedelta(days=14)).isoformat()
    rows = [[name, kind, start, end, "Recess" if kind == "recess" else "Not sitting", "", "", ""]
            for kind, start, end in ca_calendar.periods(days) if end >= since]
    return name, days, rows, read


SENATE_CALENDAR = "the Senate's sitting calendar (sencanada.ca/en/calendar, its annual PDF)"


def senate_calendar(conn, code, today):
    """As house_calendar, for the Senate's fixed sitting days (17 December
    2026, src/ca_senate_calendar.py); possible days are only counted."""
    from src import ca_calendar, ca_senate_calendar, country_countdown as cdn
    if code != "ca":
        return None
    fixed, possible, read = ca_senate_calendar.load(conn)
    if not fixed:
        return None
    name = cdn._title(cdn.chamber_tag("ca", "Senate"))
    since = (today - datetime.timedelta(days=14)).isoformat()
    rows = [[name, kind, start, end, "Recess" if kind == "recess" else "Not sitting", "", "", ""]
            for kind, start, end in ca_calendar.periods(fixed) if end >= since]
    return name, fixed, rows, read, SENATE_CALENDAR, len([d for d in possible if d >= today.isoformat()])


def calendar_data(conn, code, today):
    got = sittings(conn, code, today)
    cals = {}
    house = house_calendar(conn, code, today)
    if house:
        cals[house[0]] = house + (HOUSE_CALENDAR, 0)
    senate = senate_calendar(conn, code, today)
    if senate:
        cals[senate[0]] = senate
    for name in cals:
        if name not in got:
            got[name] = {"days": {}, "upto": None, "read": "", "src": ""}
    legs, rows = [], []
    for i, (name, x) in enumerate(sorted(got.items())):
        upto = max([x["upto"] or ""] + list(x["days"]))
        leg = {"k": name, "col": PALETTE[i % len(PALETTE)], "pattern": [], "listed": True, "word": "plenary",
               "upto": upto, "read": (x["read"] or "")[:10], "src": x["src"]}
        cal = cals.get(name)
        if cal:
            leg.update(pattern=[1, 2, 3, 4, 5], until=cal[1][-1], read=max(leg["read"], cal[3][:10]),
                       src="; ".join(t for t in (x["src"], cal[4]) if t), possible=cal[5],
                       senate=cal[4] == SENATE_CALENDAR)
            rows += cal[2]
        legs.append(leg)
        rows += [[name, "plenary", d, d, "", "", label, ""] for d, label in sorted(x["days"].items())]
    rows.sort(key=lambda r: (r[2], r[0]))
    return {"built": today.isoformat(), "legs": legs, "rows": rows}


def _foot_house(data):
    """The House's paragraph, where its calendar is drawn, and the Senate's."""
    house = next((x for x in data["legs"] if x.get("until") and not x.get("senate")), None)
    senate = next((x for x in data["legs"] if x.get("senate")), None)
    out = ""
    if senate:
        out = ('<p class="sc-foot"><b>The Senate\'s calendar.</b> The Senate publishes each year\'s calendar, "subject to '
               'change", shading its fixed sitting days dark and its possible ones light. Beyond its published agenda, a fixed '
               'day is drawn as expected; the weekdays between are drawn as the House\'s are (three or more a recess, one or '
               'two a non-sitting day), so a possible day shows as not sitting' +
               (' ({0} possible day{1} still ahead)'.format(senate["possible"], "" if senate["possible"] == 1 else "s")
                if senate.get("possible") else '') + '. Read to ' +
               sp.e(datetime.date.fromisoformat(senate["until"]).strftime("%-d %b %Y")) +
               '; after that, no list is published yet.</p>')
    if not house:
        return out
    return out + ('<p class="sc-foot"><b>The House of Commons\' calendar.</b> The House adopts its sitting calendar a year ahead '
            '(Standing Order 28). Beyond its published agenda, a weekday the calendar marks as a sitting is drawn as expected; '
            'three or more weekdays in a row without one are a recess, one or two a non-sitting day. The calendar is a plan: a '
            'dissolution or a recall changes it, and only the agenda confirms a sitting. Read to ' +
            sp.e(datetime.date.fromisoformat(house["until"]).strftime("%-d %b %Y")) + '; after that, no list is published yet.</p>')


def _foot(data):
    def src(x):
        when = datetime.date.fromisoformat(x["read"]).strftime("%-d %b %Y") if x["read"] else ""
        return "<b>{0}</b>: {1}{2}".format(sp.e(x["k"]), sp.e(x["src"] or "not read yet"), " (read {0})".format(sp.e(when)) if when else "")
    house = any(x.get("until") for x in data["legs"])
    both = sum(1 for x in data["legs"] if x.get("until")) > 1
    return ('<p class="sc-foot"><b>' + ("Confirmed, and expected for the House and the Senate" if both else
                                        "Confirmed, and expected for the House" if house else "Confirmed only") +
            '.</b> A plenary day on a chamber\'s published agenda is confirmed. Up to the last '
            'day that agenda reaches, a day without a listed plenary is not a sitting; beyond it, the day is shown as no list '
            'published yet' + ((", except in the House of Commons and the Senate, below" if both else
                                ", except in the House of Commons, below") + ". For the other chambers nothing is drawn as expected and "
                               "no recess is shown: they publish no recess calendar we read" if house else
                               ". Nothing is drawn as expected and no recess is shown: this edition keeps no recess calendar or usual "
                               "sitting week for its chambers") + ', and nothing is guessed. Everything is worked out from today\'s date in your browser; '
            'the agendas are re-read with each weekly run.</p><p class="sc-foot"><b>Sources.</b> ' +
            "; ".join(src(x) for x in data["legs"]) + ".</p>" + _foot_house(data))


def write(site_dir, code, name, conn, today):
    from src import brand, home_page
    path = os.path.join(site_dir, code, "sittings.html")
    if os.path.exists(path):
        os.remove(path)
    if conn is None:
        return []
    today = today if isinstance(today, datetime.date) else datetime.date.fromisoformat(str(today)[:10])
    data = calendar_data(conn, code, today)
    if not data["legs"]:
        return []
    key = sp.KEY if any(x.get("until") for x in data["legs"]) else KEY
    page = sp.page_html(data, "Sitting calendar · " + sp.e(name), _foot(data), key)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(brand.inject(page), "{0}/sittings.html".format(code)))
    return [path]
