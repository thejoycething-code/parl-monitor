"""Committees for the country editions: /<code>/committees.html.

Christopher, 28 October 2026 ("Start A7"): the UK parity tracker's package
A7, the last of the buildable ones. The UK's Committees page
(src/committees_page.py) has a tab per legislature and a card per inquiry or
agenda subject on our issues; for the devolved legislatures, whose stores
hold agendas only, a card is one subject and each line a slot on a
committee's agenda (committees_page.agenda_cards). That is what the country
editions hold too, and this module draws it with the UK's page_html:

  * country_agenda rows that are not plenary (committee meetings, hearings
    and other slots) on our issues, a tab per chamber the agenda names
    (country_countdown.chamber_tag), or per country for Latin America;
  * the US: us_schedule hearings, markups and meetings on our issues;
  * the committees panel: each committee with a slot on the agenda, with its
    next meeting still ahead.

Each tab says what is not collected: the stores hold agendas, not
inquiries' terms of reference, witness lists, reports or government
responses. Migration-only items are left out, as everywhere.

    write(site_dir, code, name, conn, labels, today) -> [paths]
"""

from __future__ import annotations

import datetime
import os
import re

from src import committees_page as cp


def _rows(conn, sql, args=()):
    try:
        return conn.execute(sql, args).fetchall()
    except Exception:                                       # noqa: BLE001 - a table this store lacks
        return []


def _slug(text):
    return re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")[:30] or "chamber"


def legs(conn, code, labels, today):
    """{slug: leg} in committees_page's shape, and the tab order [(slug, label)]."""
    from src import country_countdown as cdn, country_site
    ccs = country_site.members(code)
    many = len(ccs) > 1
    by_leg, names = {}, {}
    for cc in ccs:
        rows = _rows(conn, "SELECT date || CASE WHEN time IS NOT NULL AND time != '' THEN 'T' || time ELSE '' END, body, title, kind, "
                           "NULL, url, areas FROM country_agenda WHERE cc = ? AND kind != 'plenary' AND date IS NOT NULL "
                           "ORDER BY date, time", (cc,))
        if cc == "us":
            rows += _rows(conn, "SELECT date, CASE chamber WHEN 'house' THEN 'House committee' ELSE 'Senate committee' END, "
                                "text, kind, NULL, doc_url, own_areas FROM us_schedule WHERE kind IN ('hearing','markup','meeting') "
                                "AND date IS NOT NULL ORDER BY date")
        for r in rows:
            if many:
                label = country_site._cc_name(cc)
            else:
                label = cdn._title(cdn.chamber_tag(cc, r[1] or "")) if cc != "us" else ("House" if r[1].startswith("House") else "Senate")
            slug = _slug(label)
            names[slug] = label
            by_leg.setdefault(slug, []).append(tuple(r))
    out = {}
    for slug, rows in by_leg.items():
        cards = cp.agenda_cards(rows, slug[:2], labels, today)
        if not cards:
            continue
        nxt = {}
        for dated, committee, *_rest in rows:
            if committee and dated and dated[:10] >= today.isoformat() and (committee not in nxt or dated < nxt[committee]):
                nxt[committee] = dated[:10]
        span = (min(r[0] for r in rows)[:10], max(r[0] for r in rows)[:10])
        out[slug] = {"label": names[slug], "cards": cards, "committees": sorted([[c, d] for c, d in nxt.items()]), "note": "",
                     "about": ("Committee agenda items on our issues from the published agendas ({0} committee items held, {1} to {2}). "
                               "Each card is one subject; each line a slot on a committee's agenda, as the legislature titles it. "
                               "Not collected: inquiries' terms of reference, witness lists, reports and government responses.").format(
                                   len(rows), cp._day(span[0]), cp._day(span[1]))}
    order = sorted(out, key=lambda s: (-len(out[s]["cards"]), names[s]))
    return out, [(s, names[s]) for s in order]


def write(site_dir, code, name, conn, labels, today):
    from src import brand, home_page
    path = os.path.join(site_dir, code, "committees.html")
    if os.path.exists(path):
        os.remove(path)
    if conn is None:
        return []
    today = today if isinstance(today, datetime.date) else datetime.date.fromisoformat(str(today)[:10])
    labels = {int(k): v for k, v in (labels or {}).items() if str(k).isdigit()}
    got, order = legs(conn, code, labels, today)
    if not got:
        return []
    cards = [c for leg in got.values() for c in leg["cards"]]
    kpis = [("", len(cards), "committee subjects on our issues"),
            ("open", sum(1 for c in cards if c["st"] == "open"), "on an agenda from today")]
    foot = ("Every date and agenda item is the legislature's own, in its own language, as the monitor last collected it. "
            "The editions hold committee agendas only: no inquiry, witness list, report or government response is collected.")
    page = cp.page_html(got, kpis, today, "", cp.e(foot), order, "Committees · " + cp.e(name), order[0][0])
    # The House filter is Westminster's (Commons, Lords, Joint): never shown here.
    page = re.sub(r"document\.getElementById\('cm-house'\)\.style\.display = cur === '[^']*' \? '' : 'none';",
                  "document.getElementById('cm-house').style.display = 'none';", page, count=1)
    assert "style.display = 'none';" in page
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(brand.inject(page), "{0}/committees.html".format(code)))
    return [path]
