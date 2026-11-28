#!/usr/bin/env python3
"""Build the staff Vote forecast page and keep the forecast ledger (src/vote_forecast_live.py).

    python3 tools/make_vote_forecast.py [partner_site] [--db path] [--today YYYY-MM-DD]

Writes partner_site/vote-forecast.html and data/vote-forecast-ledger.json (the
deploy job commits data/). Read-only on the store; no network; no AI call.
"""

from __future__ import annotations

import argparse
import datetime
import html
import json
import os
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import vote_forecast_live as vfl  # noqa: E402

e = html.escape

CSS = """
.vf-card{border:1px solid #dfe3e8;border-radius:10px;padding:1rem 1.2rem;margin:1rem 0;background:#fff}
.vf-big{display:flex;gap:2rem;flex-wrap:wrap;margin:.6rem 0}
.vf-big div{min-width:8rem}.vf-big b{display:block;font-size:1.8rem;font-weight:900}
.vf-note{color:#5b6470;font-size:.9rem}
.vf-t{border-collapse:collapse;width:100%;font-size:.92rem}
.vf-t th,.vf-t td{text-align:left;padding:.35rem .5rem;border-bottom:1px solid #eef0f3}
.vf-t td.n{text-align:right;font-variant-numeric:tabular-nums}
.vf-bar{height:.6rem;border-radius:3px;background:#e4e7eb;overflow:hidden;min-width:5rem}
.vf-bar i{display:block;height:100%;background:#c8102e}
.vf-lean{display:flex;gap:.6rem;flex-wrap:wrap}.vf-lean span{background:#f3f5f7;border-radius:6px;padding:.25rem .55rem}
"""


def _pct(x):
    return "n/a" if x is None else "{0:.0f}%".format(100 * x)


def _head(title):
    return ("<!doctype html><html lang=\"en-GB\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
            "<title>" + title + "</title><link href=\"https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&display=swap\" rel=\"stylesheet\">"
            "<style>body{font-family:Roboto,-apple-system,'Segoe UI',sans-serif;color:#20242a;margin:0}/*__BRAND_CSS__*/" + CSS + "</style></head><body>")


def member_link(r):
    return '<a href="/politicians/mps/{0}.html">{1}</a>'.format(r["id"], e(r["name"]))


def seat_link(r):
    from src import constituencies
    return '<a href="/constituencies/{0}.html">{1}</a>'.format(constituencies.slug(r["seat"]), e(r["seat"]))


def target_card(t, has_seats, top=vfl.TOP):
    fc, entry = t["forecast"], t["entry"]
    rows = fc["rows"]
    groups = {}
    for r in rows:
        groups[vfl.lean(r["p"])] = groups.get(vfl.lean(r["p"]), 0) + 1
    out = ['<section class="vf-card"><h2>{0}</h2>'.format(e(t["title"])),
           '<p class="vf-note">Our side: {0}. {1}{2}</p>'.format(
               ("Aye" if t["our_side"] == "A" else "No") + (" (soft: not carried into the stance scores or a brief's RF4)" if t.get("soft") else ""),
               e(fc["note"]),
               " Expected {0}.".format(e(t["expected"])) if t.get("expected") else " No date yet.")]
    sc = entry.get("scored")
    if sc and "with_us" in sc:
        out.append('<p><b>Scored.</b> Division {0} on {1}: {2} with us, {3} against ({4}). The forecast of {5} said {6:.0f} with us, '
                   '{7:.0f} against, a {8} chance we win; members called right: {9}.</p>'.format(
                       sc["division"], e(sc["date"]), sc["with_us"], sc["against"], "won" if sc["won"] else "lost",
                       e(sc["forecast_on"] or "?"), sc["forecast_with_us"] or 0, sc["forecast_against"] or 0,
                       _pct(sc["p_win"]), _pct(sc["accuracy"])))
    elif sc:
        out.append('<p><b>Voted.</b> Division {0} on {1}: {2}.</p>'.format(sc["division"], e(sc["date"]), e(sc.get("note", ""))))
    out.append('<div class="vf-big"><div><b>{0:.0f}</b>expected with us</div><div><b>{1:.0f}</b>expected against</div>'
               '<div><b>{2}</b>chance we win</div></div>'.format(fc["with_us"], fc["against"], _pct(fc["p_win"])))
    out.append('<div class="vf-lean">' + "".join("<span>{0}: {1}</span>".format(k, groups.get(k, 0)) for k in
               ("likely with us", "leans with us", "leans against", "likely against")) + "</div>")
    if has_seats:
        lev = sorted((r for r in rows if r["leverage"] > 0), key=lambda r: -r["leverage"])[:top]
        out.append("<h3>Where supporters can move it</h3><p class=\"vf-note\">Members whose vote is least settled, weighted by "
                   "their chance of voting and the marketable supporters in their seat: 4p(1-p) times turnout times "
                   "supporters, where p is their chance of voting with us. "
                   "A ranking for where to ask, not a forecast of what asking does.</p>")
        out.append('<table class="vf-t"><tr><th>Member</th><th>Party</th><th>Seat</th><th>With us</th><th></th>'
                   '<th class="n">Marketable supporters</th><th class="n">Leverage</th></tr>')
        for r in lev:
            out.append('<tr><td>{0}</td><td>{1}</td><td>{2}</td><td class="n">{3}</td><td><div class="vf-bar"><i style="width:{4:.0f}%"></i></div></td>'
                       '<td class="n">{5:,}</td><td class="n">{6:,.0f}</td></tr>'.format(
                           member_link(r), e(r["party"]), seat_link(r), _pct(r["p"]), 100 * r["p"], r["marketable"] or 0, r["leverage"]))
        out.append("</table>")
    else:
        out.append('<p class="vf-note">No supporter counts (data/seat-supporters.csv), so no leverage ranking.</p>')
    out.append(sends_block(t))
    hist = entry.get("forecasts") or []
    if len(hist) > 1:
        out.append("<h3>The forecast over time</h3><table class=\"vf-t\"><tr><th>On</th><th class=\"n\">With us</th>"
                   "<th class=\"n\">Against</th><th class=\"n\">Chance we win</th></tr>" +
                   "".join('<tr><td>{0}</td><td class="n">{1:.0f}</td><td class="n">{2:.0f}</td><td class="n">{3}</td></tr>'.format(
                       e(h["on"]), h["with_us"], h["against"], _pct(h["p_win"])) for h in hist[-12:]) + "</table>")
    out.append("</section>")
    return "".join(out)


def sends_block(t):
    """The target's sends, and once scored whether reached seats beat their forecasts."""
    entry, got = t["entry"], t.get("sends")
    sent = entry.get("pushes") or []
    if not sent:
        return ""
    rows = "".join("<li>{0}: {1}{2}</li>".format(
        e(p["date"]), "every seat" if p["all"] else "{0} seats".format(len(p["seats"])),
        " (" + e(p["note"]) + ")" if p["note"] else "") for p in sent)
    out = '<h3>Sends</h3><ul class="vf-note">' + rows + "</ul>"
    if got:
        how = ("seats with more supporters than the median against the rest" if any(p["all"] for p in sent)
               else "the seats reached against the rest")
        out += ('<p><b>Did they move?</b> Comparing {0}, members of like forecast side by side: {1}</p>'.format(how, e(got["verdict"])))
        if entry.get("reconstructed"):
            out += ('<p class="vf-note">The forecast here was rebuilt after the vote from the divisions before it, '
                    "not kept beforehand, and the supporter counts are those of the day the send was logged.</p>")
    else:
        out += '<p class="vf-note">Scored against the vote once it is held.</p>'
    return out


def page(out):
    from src import brand
    body = [brand.header("Vote forecast", "Upcoming Commons votes, member by member"),
            '<p class="vf-note">Staff only. Each member\'s chance of voting with us comes from their own record on our signed '
            'divisions ({0} so far), the model scored in docs/vote-forecast-backtest.md: on free votes on our ground it called about '
            '19 votes in 20 right, against two in three from the party\'s record. Whipped votes need the parties\' stated '
            'positions in config/vote_forecast.yaml. The chance we win allows for the backtest\'s misses (about 30 votes on the margin of a Second or Third Reading), so read it as a guide, not odds. '
            'Each forecast is kept in a ledger until the vote and scored after it. Built {1}.</p>'.format(out["signed"], e(out["as_of"]))]
    if out.get("sends"):
        g = out["sends"]
        body.append('<section class="vf-card"><h2>Did the sends move them?</h2><p>Across {0} vote{1}: {2}</p>'
                    '<p class="vf-note">Each member\'s vote less the forecast made before the send, compared between '
                    'reached seats and the rest within bands of forecast (so the unsettled are compared with the '
                    'unsettled), and tested by shuffling which seats were reached. Only seat names and dates of sends '
                    'are kept.</p></section>'.format(out["sends_votes"], "" if out["sends_votes"] == 1 else "s", e(g["verdict"])))
    body += [target_card(t, out["seats"]) for t in out["targets"]] or ['<p>No targets in config/vote_forecast.yaml.</p>']
    if out["candidates"]:
        body.append('<section class="vf-card"><h2>Coming up on our ground, no forecast yet</h2><p class="vf-note">Commons business in '
                    'the next eight weeks that the monitor tagged to our issues. Add a target with our side to forecast it.</p>'
                    '<table class="vf-t"><tr><th>Date</th><th>Business</th></tr>' +
                    "".join("<tr><td>{0}</td><td>{1}</td></tr>".format(e(c["date"]), e(c["title"])) for c in out["candidates"]) +
                    "</table></section>")
    return _head("Vote forecast · CitizenGO staff") + "".join(body) + "</body></html>"


def load_ledger(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("site", nargs="?", default=os.path.join(ROOT, "partner_site"))
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--ledger", default=vfl.LEDGER)
    ap.add_argument("--today", default=datetime.date.today().isoformat())
    args = ap.parse_args(argv)
    from src import brand, home_page
    conn = sqlite3.connect("file:{0}?mode=ro".format(args.db), uri=True)
    out = vfl.build(conn, args.today, load_ledger(args.ledger))
    os.makedirs(args.site, exist_ok=True)
    path = os.path.join(args.site, "vote-forecast.html")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(home_page.wrap(brand.inject(page(out)), "vote-forecast.html"))
    with open(args.ledger, "w", encoding="utf-8") as fh:
        json.dump(out["ledger"], fh, indent=1, sort_keys=True)
        fh.write("\n")
    print("vote forecast: {0} targets, {1} candidates -> {2}".format(len(out["targets"]), len(out["candidates"]), path))
    return 0


if __name__ == "__main__":
    sys.exit(main())
