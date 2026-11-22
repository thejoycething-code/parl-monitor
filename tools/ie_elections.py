#!/usr/bin/env python3
"""Ireland's Dáil elections -> ie_elections (29 October 2026: the Ireland
Elections page, src/ie_elections_page.py).

    python3 tools/ie_elections.py                 # the weekly step (jobs/ie-weekly.sh)
    python3 tools/ie_elections.py --db PATH       # another store (default data/parl-monitor.db)

Three requests a run, each through src/robots_guard with the project's
User-Agent, at least PACE_S seconds apart on each host:

  * the Oireachtas members API for the 34th Dáil (api.oireachtas.ie, a
    documented API): every membership with its dates, constituency and
    party. A membership that ended inside the Dáil is a VACANCY (on 29
    October 2026: Catherine Connolly, Galway West, 25 October 2025, elected
    President; Paschal Donohoe, Dublin Central, 21 November 2025); one that
    began after the general election is a BY-ELECTION WINNER in that
    constituency (Seán Kyne and Daniel Ennis, 25 May 2026). A winner in the
    vacancy's constituency, starting after it, fills it; a vacancy nobody
    has filled is shown waiting, with the six months its writ must issue in.
  * the Electoral Commission's general elections page and its bye-election
    page (www.electoralcommission.ie; robots.txt allows both): the last
    general election's date and the latest by-elections' polling day and
    constituencies, each looked for in the page's own sentence
    (config/ie_elections.yaml `check_phrase`). The API carries no polling
    day, only the day a member's membership begins: a by-election whose
    constituency the Commission's sentence does not name keeps no polling
    day, never a guess.

The general election's latest possible dissolution and polling day are the
rules in config/ie_elections.yaml applied by hand (Electoral Act 1992 s. 33,
Bunreacht na hÉireann Art. 16.3.2 and 16.5), shown "at the latest": Ireland
has no fixed date.

A REFUSAL IS A GAP, NEVER A WORKAROUND: a source refused or unreadable is
one [gap] line and a gaps row (feed ie-elections), and the rows stored
stand. Exit 3 = stored what it could, with gaps; 0 = all read. No AI, no
paid API, nothing posted.
"""

from __future__ import annotations

import argparse
import datetime
import html
import os
import re
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, robots_guard  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

FEED = "ie-elections"
CONFIG = os.path.join(ROOT, "config", "ie_elections.yaml")
MEMBERS_URL = "https://api.oireachtas.ie/v1/members?chamber=dail&house_no={0}&limit=500"
DAIL = 34
PACE_S = 2.5
MONTHS = ("january february march april may june july august september october november december").split()


def load_config(path=CONFIG):
    import yaml
    with open(path, encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def fold(text):
    s = unicodedata.normalize("NFKD", text or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s).split())


def plain(markup):
    t = re.sub(r"(?s)<script.*?</script>|<style.*?</style>", " ", markup or "")
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", t)).split())


def _iso(day, month, year):
    if month.lower() not in MONTHS:
        return None
    return "{0}-{1:02d}-{2:02d}".format(year, MONTHS.index(month.lower()) + 1, int(day))


def date_after(text, phrase):
    """The first 'Friday 29 November 2024' after `phrase` in the page's text,
    and the sentence it is in; (None, None) when the phrase is not there."""
    i = text.find(phrase)
    if i < 0:
        return None, None
    sentence = text[i:i + 400].split(". ")[0]
    m = re.search(r"(\d{1,2})(?:st|nd|rd|th)?\s+([A-Z][a-z]+)\s+(\d{4})", sentence)
    return (_iso(*m.groups()) if m else None), sentence


def add_months(iso, n):
    d = datetime.date.fromisoformat(iso)
    y, m = divmod(d.month - 1 + n, 12)
    y, m = d.year + y, m + 1
    last = (datetime.date(y + (m // 12), m % 12 + 1, 1) - datetime.timedelta(days=1)).day
    return datetime.date(y, m, min(d.day, last)).isoformat()


def parse_members(reply, dail=DAIL, since="2024-11-29"):
    """(vacancies, winners) from the Dáil's /v1/members reply: each
    {code, name, constituency, party, date}; a vacancy's date is the
    membership's end, a winner's its start."""
    results = (reply or {}).get("results")
    if not isinstance(results, list) or not results:
        raise ValueError("no members in the answer")
    vacancies, winners = [], []
    for r in results:
        m = r.get("member") or {}
        for ms in m.get("memberships") or []:
            x = ms.get("membership") or {}
            house = x.get("house") or {}
            if house.get("houseCode") != "dail" or str(house.get("houseNo")) != str(dail):
                continue
            rng = x.get("dateRange") or {}
            seat = ", ".join((p.get("represent") or {}).get("showAs") or "" for p in x.get("represents") or [])
            parties = sorted((p.get("party") or {} for p in x.get("parties") or []),
                             key=lambda p: ((p.get("dateRange") or {}).get("start") or ""))
            row = {"code": m.get("memberCode"), "name": m.get("fullName"), "constituency": seat or None,
                   "party": parties[-1].get("showAs") if parties else None}
            if rng.get("end"):
                vacancies.append(dict(row, date=rng["end"][:10]))
            if (rng.get("start") or "")[:10] > since:
                winners.append(dict(row, date=rng["start"][:10]))
    return vacancies, winners


def by_elections(vacancies, winners, bye_date=None, bye_sentence=None):
    """[row] for ie_elections: each vacancy, filled by the first winner in its
    constituency who began after it (status 'held'), else 'vacant'."""
    out, used = [], set()
    named = fold(bye_sentence or "")
    for v in sorted(vacancies, key=lambda v: v["date"]):
        w = next((w for w in sorted(winners, key=lambda w: w["date"]) if w["code"] not in used
                  and fold(w["constituency"]) == fold(v["constituency"]) and w["date"] > v["date"]), None)
        key = "dail-by-{0}-{1}".format(fold(v["constituency"]).replace(" ", "-"), v["date"])
        row = {"election_key": key, "kind": "dail-by", "constituency": v["constituency"], "vacancy_date": v["date"],
               "call_by": add_months(v["date"], 6), "vacated_by": v["name"], "vacated_code": v["code"],
               "vacated_party": v["party"], "status": "vacant", "poll_date": None, "winner": None,
               "winner_code": None, "winner_party": None, "sworn": None}
        if w:
            used.add(w["code"])
            poll = bye_date if (bye_date and fold(v["constituency"]) in named and v["date"] < bye_date <= w["date"]) else None
            row.update(status="held", poll_date=poll, winner=w["name"], winner_code=w["code"],
                       winner_party=w["party"], sworn=w["date"])
        out.append(row)
    return out


COLS = ("election_key", "kind", "constituency", "status", "poll_date", "poll_rule", "last_date", "first_meeting",
        "latest_dissolution", "vacancy_date", "call_by", "vacated_by", "vacated_code", "vacated_party", "winner",
        "winner_code", "winner_party", "sworn", "statute", "verified", "source", "url", "last_seen")


def store(conn, row, stamp):
    row = dict({c: None for c in COLS}, **row, last_seen=stamp)
    conn.execute("INSERT OR REPLACE INTO ie_elections ({0}) VALUES ({1})".format(
        ", ".join(COLS), ", ".join("?" for _ in COLS)), tuple(row[c] for c in COLS))


def make_client():
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    for host in ("api.oireachtas.ie", "www.electoralcommission.ie"):
        client.set_host_throttle(host, PACE_S)
    return robots_guard.guard(client, FEED)


def run(conn, client, stamp, config=None, log=print):
    cfg = config or load_config()
    g, b = cfg["general"], cfg["by_elections"]
    today = stamp[:10]
    gaps = []

    def page(url, slug):
        try:
            return plain(client.get_text(url, FEED, slug))
        except FetchError as exc:
            gaps.append("{0} unreadable: {1}".format(url, str(exc)[:160]))
            return None

    text = page(g["check"], "ec-general")
    found, _s = date_after(text or "", g["check_phrase"])
    if text is None:
        verified = "the Electoral Commission's page could not be read on {0}".format(today)
    elif found == str(g["last"]):
        verified = "the Electoral Commission's page gives {0} (read {1})".format(found, today)
    else:
        verified = "check by hand: the Electoral Commission's page {0} (read {1})".format(
            "gives {0}".format(found) if found else "no longer says when the last general election was", today)
        gaps.append("the last general election: config says {0}, the Electoral Commission's page {1}".format(
            g["last"], found or "says nothing"))
    store(conn, {"election_key": "dail-ge", "kind": "dail-ge", "constituency": "Dáil Éireann, {0} seats".format(g["seats"]),
                 "status": "scheduled", "poll_date": str(g["latest_poll"]), "poll_rule": "at the latest",
                 "last_date": str(g["last"]), "first_meeting": str(g["first_meeting"]),
                 "latest_dissolution": str(g["latest_dissolution"]), "statute": g["statute"], "verified": verified,
                 "source": g["agency"], "url": g["statute_url"]}, stamp)
    log("ie-elections: general election: last {0}, at the latest {1} ({2})".format(g["last"], g["latest_poll"], verified))

    try:
        reply = client.get_json(MEMBERS_URL.format(DAIL), FEED, "members-dail-{0}".format(DAIL))
        vacancies, winners = parse_members(reply, DAIL, str(g["last"]))
    except (FetchError, ValueError) as exc:
        gaps.append("the Dáil members list unreadable: {0}; the by-elections stored stand".format(str(exc)[:160]))
    else:
        text = page(b["check"], "ec-bye")
        bye_date, sentence = date_after(text or "", b["check_phrase"])
        rows = by_elections(vacancies, winners, bye_date, sentence)
        for r in rows:
            store(conn, dict(r, statute=b["rule"], source="Oireachtas members API",
                             url="https://www.oireachtas.ie/en/members/",
                             verified=("polling day from the Electoral Commission's page (read {0})".format(today)
                                       if r["poll_date"] else None)), stamp)
            log("ie-elections: {0}: {1} ({2}) left {3}; {4}".format(
                r["constituency"], r["vacated_by"], r["vacated_party"], r["vacancy_date"],
                "{0} ({1}) sworn in {2}, polling day {3}".format(r["winner"], r["winner_party"], r["sworn"],
                                                                r["poll_date"] or "not recorded")
                if r["status"] == "held" else "vacant, writ due by {0}".format(r["call_by"])))
            if r["status"] == "held" and not r["poll_date"]:
                gaps.append("the {0} by-election: no polling day on the Electoral Commission's page; shown "
                            "without one".format(r["constituency"]))
        extra = [w for w in winners if w["code"] not in {r["winner_code"] for r in rows}]
        for w in extra:
            gaps.append("{0} ({1}) began after the general election with no vacancy in that constituency to "
                        "fill; not shown".format(w["name"], w["constituency"]))
    if gaps:
        db.record_gaps(conn, FEED, gaps, edition=today)
        for x in gaps:
            log("  [gap] {0}: {1}".format(FEED, x))
    conn.commit()
    return gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    stamp = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()
    gaps = run(conn, make_client(), stamp)
    print("  store: {0} election row(s), {1} seat(s) vacant".format(
        conn.execute("SELECT COUNT(*) FROM ie_elections").fetchone()[0],
        conn.execute("SELECT COUNT(*) FROM ie_elections WHERE status = 'vacant'").fetchone()[0]))
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
