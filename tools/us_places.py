#!/usr/bin/env python3
"""Builds config/us_places.json: who answers to each place a chair calls (src/us_places.py).

  python3 tools/us_places.py OPENSTATES_PEOPLE_CLONE      (github.com/openstates/people, public domain)

The Open States record gives each member's seat, its dates and their gender; house.mo.gov each Missouri member's
counties; wvlegislature.gov's roster each West Virginia senator's home county. Run it when a legislature turns over
(January of odd years) or a seat changes hands: a member who left keeps their dates, so an older sitting still
matches."""

import datetime
import glob
import html
import json
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from src import es_video as ev                                                      # noqa: E402

OUT = os.path.join(ROOT, "config", "us_places.json")
CHAMBERS = {"us-mo-house": ("mo", "lower"), "us-wv-sen": ("wv", "upper"),
            "us-wi-sen": ("wi", "upper"), "us-wi-asm": ("wi", "lower"),
            "us-id-house": ("id", "lower"), "us-id-sen": ("id", "upper"),
            "us-nc-house": ("nc", "lower")}
NC_MEMBERS = "https://www.ncleg.gov/Members/MemberTable/H"     # through the GitHub relay (src/us_relay.py)
MO_MEMBER = "https://house.mo.gov/MemberDetails.aspx?year=%d&code=R&district=%03d"
WV_ROSTER = "https://www.wvlegislature.gov/Senate1/roster.cfm"
TITLE = {"Male": "m", "Female": "f"}


def get(url):
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": ev.user_agent()})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace")


def seats(clone, state, chamber, since):
    """[{name, title, seat, from, until}] of everyone in the chamber since a date."""
    import yaml
    out = []
    for path in sorted(glob.glob(os.path.join(clone, "data", state, "legislature", "*.yml"))
                       + glob.glob(os.path.join(clone, "data", state, "retired", "*.yml"))):
        with open(path, encoding="utf-8") as fh:
            p = yaml.safe_load(fh)
        for r in p.get("roles") or []:
            until = str(r.get("end_date") or "")
            if r.get("type") != chamber or until and until < since:
                continue
            other = max([str(x["end_date"]) for x in p["roles"] if x.get("type") != chamber and x.get("end_date")] or [""])
            first = min([str(x["start_date"]) for x in p["roles"] if x.get("type") == chamber and x.get("start_date")
                         and str(x["start_date"]) >= other] or [""])      # years in the other house don't count
            out.append({"name": p["name"], "title": TITLE.get(p.get("gender"), ""), "seat": str(r["district"]),
                        "from": str(r.get("start_date") or ""), "until": until, "since": first})
    return out


def text(page):
    page = re.sub(r"(?s)<(script|style).*?</\1>", "", page)
    return re.sub(r"(\| ?)+", "|", re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "|", page))))


def mo_counties(page):
    """["Barry", "McDonald"] from a Missouri member's page."""
    m = re.search(r"Count(?:y|ies):\|? ?([^|]+)\|", text(page))
    return [c.strip() for c in m.group(1).split(",") if c.strip()] if m else []


def wv_counties(page):
    """{(surname folded, district): home county} from the West Virginia Senate's roster."""
    out = {}
    for row in re.findall(r"(?s)<tr.*?</tr>", page):
        cells = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", c))).strip()
                 for c in re.findall(r"(?s)<td.*?</td>", row)]
        m = re.match(r"0?(\d+) (.+)$", cells[2]) if len(cells) > 3 else None
        if m:
            out[ev.fold(cells[0]).split()[-1], m.group(1)] = m.group(2)
    return out


def nc_counties(page):
    """{district: [counties]} from the North Carolina House's table of members."""
    out = {}
    for row in re.findall(r"(?s)<tr.*?</tr>", page):
        seat = re.search(r"/DistrictPlanMap/[^/]+/(\d+)\"", row)
        if seat:
            out[seat.group(1)] = [html.unescape(c).strip() for c in re.findall(r"/CountyRepresentation/[^>]+>([^<]+)<", row)]
    return out


def main():
    clone = sys.argv[1]
    year = datetime.date.today().year
    since = "%d-12-01" % (year - 2)
    doc = {}
    for cc, (state, chamber) in CHAMBERS.items():
        rows = seats(clone, state, chamber, "2009-01-01" if cc == "us-nc-house" else since)
        if cc == "us-nc-house":         # its sound goes back to 2009; the counties are of today's districts
            from src import us_relay
            home = nc_counties(us_relay.fetch([NC_MEMBERS])[NC_MEMBERS])
            for r in rows:
                r["places"] = home.get(r["seat"], []) if not r["until"] or r["until"] >= since else []
        if cc == "us-wv-sen":
            home = wv_counties(get(WV_ROSTER))
            for r in rows:
                got = home.get((ev.fold(re.sub(r",? (jr|sr|ii|iii)\.?$", "", r["name"], flags=re.I)).split()[-1], r["seat"]))
                r["places"] = [got] if got else []
        if cc == "us-mo-house":
            known = {}
            for d in sorted({int(r["seat"]) for r in rows}):
                for y in (year, year + 1):     # a departed member's page drops the counties; the next one's has them
                    known[d] = mo_counties(get(MO_MEMBER % (y, d)))
                    time.sleep(1)
                    if known[d]:
                        break
            for r in rows:
                r["places"] = known[int(r["seat"])]
        doc[cc] = rows
        print(cc, len(rows), sum(1 for r in rows if r.get("places")))
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write("{\n" + ",\n".join('"%s": [\n%s\n]' % (cc, ",\n".join(json.dumps(r, ensure_ascii=False) for r in rows))
                                    for cc, rows in doc.items()) + "\n}\n")


if __name__ == "__main__":
    main()
