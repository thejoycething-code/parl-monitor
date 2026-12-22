"""Find which UK councils publish meetings we can read, and how.

    python3 tools/uk_councils_survey.py            # writes config/uk_councils.yaml
    python3 tools/uk_councils_survey.py --only manchester,kent

Chris, 22 December 2026: "Build cities and councils for the UK only for now"
(the UK only; other countries' councils stay out). The list of councils is
mySociety's UK local authorities register (current authorities, England,
Scotland, Wales and Northern Ireland, combined authorities included); each
council's homepage comes from GOV.UK's local-authority API. For each council
the survey then asks:

  * Modern.gov: does a likely democracy host answer the public web service
    (mgWebService.asmx/GetCommittees, XML with <committees>)? That one API
    gives committees, meetings, agenda items and the minutes of each item as
    HTML, the same on every council that runs it.
  * Otherwise: which committee system the homepage links to (CMIS, Jadu,
    Civica, a Modern.gov page we could not reach) and whether it links to a
    Public-i webcast site or a YouTube channel.

Everything goes through src/http.py (honest UA, throttled, archived). Nothing
is written to the store: the output is config/uk_councils.yaml, which
tools/uk_councils_pull.py reads. Re-run it when a council moves platform.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import csv
import io
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import yaml  # noqa: E402

from src.http import FetchError, HttpClient, refusal_status  # noqa: E402

FEED = "uk-councils-survey"
REGISTER = ("https://pages.mysociety.org/uk_local_authority_names_and_codes/data/"
            "uk_la_future/latest/uk_local_authorities_future.csv")
GOVUK = "https://www.gov.uk/api/local-authority/{0}"
OUT = os.path.join(ROOT, "config", "uk_councils.yaml")

# Host prefixes councils use for Modern.gov, most common first.
MG_PREFIXES = ("democracy", "moderngov", "committees", "democratic", "councillors",
               "meetings", "modgov", "mg", "democraticservices", "council", "www",
               "mycouncil", "minutes", "committee", "decisionmaking", "governance",
               "councilmeetings", "cmttpublic", "modgov2", "mgov", "public")

_PLATFORM_HINTS = (
    ("moderngov", re.compile(r"mgCommitteeDetails|ieListMeetings|mgCalendar|moderngov", re.I)),
    ("cmis", re.compile(r"/cmis|cmis5|cmis\.", re.I)),
    ("jadu", re.compile(r"meetings?/committee|/meetings/meeting/", re.I)),
)
_WEBCAST = re.compile(r"https?://[a-z0-9.-]*public-i\.tv[^\"'\s<>]*", re.I)
_YOUTUBE = re.compile(r"https?://(?:www\.)?youtube\.com/(?:@[\w.-]+|channel/[\w-]+|c/[\w.-]+|user/[\w.-]+)", re.I)


def domain_of(url):
    host = re.sub(r"^https?://", "", url or "").split("/")[0].lower()
    return host[4:] if host.startswith("www.") else host


def registrable(domain):
    """manchester.gov.uk from new.devon.gov.uk's kind: the council's own name
    under gov.uk / gov.wales / gov.scot / llyw.cymru, else the last two labels."""
    labels = domain.split(".")
    if len(labels) >= 3 and ".".join(labels[-2:]) in ("gov.uk", "org.uk", "co.uk"):
        return ".".join(labels[-3:])
    return ".".join(labels[-2:])


def candidates(domain, slug):
    out = []
    for dom in dict.fromkeys([domain, registrable(domain)]):
        out += ["https://{0}.{1}/mgWebService.asmx/GetCommittees".format(p, dom) for p in MG_PREFIXES]
    first = registrable(domain).split(".")[0]
    for name in dict.fromkeys([first, slug.replace("-", "")]):
        out.append("https://{0}.moderngov.co.uk/mgWebService.asmx/GetCommittees".format(name))
    return out


def is_moderngov(text):
    return bool(text) and "<committees>" in text[:400] and "<committeeid>" in text


def councils(client):
    text = client.get_text(REGISTER, FEED, "register")
    rows = []
    for r in csv.DictReader(io.StringIO(text)):
        if r.get("current-authority") != "True" or r.get("end-date"):
            continue
        rows.append(r)
    return rows


def slug_of(row):
    """GOV.UK's slug; the new unitaries and combined authorities have none in
    the register, so their name, hyphenated, is asked instead."""
    if row.get("gov-uk-slug"):
        return row["gov-uk-slug"]
    name = re.sub(r"[^a-z0-9]+", "-", (row.get("nice-name") or row["official-name"]).lower()).strip("-")
    return name


def survey_one(client, row):
    slug = slug_of(row)
    entry = {
        "slug": slug, "name": row["official-name"], "code": row["local-authority-code"],
        "nation": row["nation"], "type": row["local-authority-type"],
        "population": int(float(row["pop-2020"])) if row.get("pop-2020") else None,
        "platform": "unknown",
    }
    try:
        home = client.get_json(GOVUK.format(slug), FEED, "govuk-" + slug)["local_authority"]["homepage_url"]
    except (FetchError, KeyError, ValueError, TypeError):
        home = None
    entry["homepage"] = home
    if not home:
        return entry
    domain = domain_of(home)
    for url in candidates(domain, slug):
        try:
            text = client.get_text(url, FEED, "mg-" + slug, archive=False)
        except FetchError as exc:
            # a democracy host that refuses this network (403 from the cloud,
            # e.g. Leeds) is still worth trying from the Mini
            if refusal_status(exc) and "refused" not in entry and "//www." not in url \
                    and "//public." not in url:
                entry["refused"] = url.split("/mgWebService")[0]
            continue
        if is_moderngov(text):
            entry["platform"] = "moderngov"
            entry["base"] = url.rsplit("/mgWebService.asmx", 1)[0] + "/"
            entry.pop("refused", None)
            break
    try:
        page = client.get_text(home, FEED, "home-" + slug, archive=False)
    except FetchError:
        page = ""
    if entry["platform"] == "unknown":
        for name, rx in _PLATFORM_HINTS:
            if rx.search(page):
                entry["platform"] = name + "?"
                break
    cast = _WEBCAST.search(page)
    tube = _YOUTUBE.search(page)
    if cast:
        entry["webcast"] = cast.group(0)
    if tube:
        entry["youtube"] = tube.group(0)
    return entry


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--only", help="comma list of GOV.UK slugs")
    ap.add_argument("--workers", type=int, default=24)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--redo-unfound", action="store_true",
                    help="keep the councils already found on Modern.gov; ask the rest again")
    args = ap.parse_args(argv)
    client = HttpClient(os.path.join(ROOT, "data", "raw"), max_retries=0, default_timeout=15.0)
    rows = councils(client)
    kept = []
    if args.redo_unfound and os.path.exists(args.out):
        with open(args.out, encoding="utf-8") as fh:
            old = (yaml.safe_load(fh) or {}).get("councils") or []
        kept = [e for e in old if e.get("platform") == "moderngov"]
        have = {e["code"] for e in kept}
        rows = [r for r in rows if r["local-authority-code"] not in have]
    if args.only:
        want = set(args.only.split(","))
        rows = [r for r in rows if r["gov-uk-slug"] in want]
    with concurrent.futures.ThreadPoolExecutor(args.workers) as pool:
        found = list(pool.map(lambda r: survey_one(client, r), rows)) + kept
    found.sort(key=lambda e: (e["nation"], e["name"]))
    counts = {}
    for e in found:
        counts[e["platform"]] = counts.get(e["platform"], 0) + 1
    print("councils: {0}  {1}".format(len(found), counts))
    if args.only:
        print(yaml.safe_dump(found, sort_keys=False, allow_unicode=True))
        return 0
    with open(args.out, "w", encoding="utf-8") as fh:
        fh.write("# Generated by tools/uk_councils_survey.py; edit the survey, not this file,\n"
                 "# Overrides go in config/uk_councils_overrides.yaml.\n")
        yaml.safe_dump({"councils": found}, fh, sort_keys=False, allow_unicode=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
