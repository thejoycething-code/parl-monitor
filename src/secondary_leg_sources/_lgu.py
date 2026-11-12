"""The devolved legislatures' statutory instruments from legislation.gov.uk
(23 October 2026: Chris, "source the data where we are short"): the shared
reader behind src/secondary_leg_sources/sp.py (Scottish SSIs), sd.py (Welsh
WSIs) and ni.py (Northern Ireland Statutory Rules).

THE GAP. Westminster's statutory instruments are followed through
Parliament's own procedure record (src/ingest/sis.py, the UK edition's
"Secondary legislation" block). Holyrood, the Senedd and the Assembly each
scrutinise their own instruments, and the monitor read none of them: the
UK edition's "Scotland, Wales and Northern Ireland" section carried
consultations, bills and votes, never an instrument.

THE SOURCE. legislation.gov.uk, The National Archives' documented open data
(the API's Atom feeds and each item's XML; robots.txt allows both, with
Crawl-delay: 5, honoured as the host's throttle). Two reads:

  * THE LIST: /<type>/<year>/data.feed?results-count=500, every instrument
    of the type registered in the year in one request (285 SSIs in 2026 on
    23 October 2026), newest first, each with its title, the SI heading
    (ukm:Subject: "HOUSING"), the explanatory note's opening (summary), its
    number and the date legislation.gov.uk published it. The current year
    and, while the window reaches it, the year before: two requests a type.
  * THE INSTRUMENT, for each one on our ground only: /<type>/<year>/<n>/
    made/data.xml, whose metadata prints ukm:Made, ukm:Laid (with the body
    it was laid before, Class="ScottishParliament", "WelshParliament",
    "NorthernIrelandAssembly", "UKParliament") and ukm:ComingIntoForce, and
    whose front page prints the laying words verbatim ("Laid before the
    Scottish Parliament") or the affirmative words ("approved by resolution
    of ..."), which name the procedure.

ON OUR GROUND: the UK taxonomy (config/taxonomy.yaml, the one Westminster's
SIs are filtered with) over the title, the SI heading and the explanatory
note's opening, gated: a match in the TITLE at either tier (an instrument
titled "The Hate Crime and Public Order (Scotland) Act 2021 (Characteristic
of Sex) (Amendment) Regulations" is ours, though "hate crime" is tier 2),
else a tier 1 term in the heading or the note, so a tier 2 word in a long
explanatory note does not carry an instrument in (the made-regulation gate
of src/gov_docs.on_ground, widened to titles as Westminster's SIs are found
by their titles). Area 11 is never shown.

STEPS: made, laid (the body named), registered (published on
legislation.gov.uk), in force. NO SCRUTINY DEADLINE is dated: each
legislature's annulment period (Holyrood's 40 days, the Senedd's and the
Assembly's 40 days) excludes recess periods of more than four days, which
no source here prints, so it is not computed (as Ireland's 21 sitting days
are not). The procedure is the instrument's own words.
"""

from __future__ import annotations

import datetime
import html
import os
import re

from src import secondary_leg as SL

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HOST = "https://www.legislation.gov.uk"
FEED_URL = HOST + "/{type}/{year}/data.feed?results-count=500"
XML_URL = HOST + "/{type}/{year}/{number}/made/data.xml"
CRAWL_DELAY_S = 5.0
MAX_ITEMS = 40                   # instruments on our ground whose XML is read in one run
TAXONOMY = os.path.join(ROOT, "config", "taxonomy.yaml")
BODIES = {"ScottishParliament": "Scottish Parliament", "WelshParliament": "Senedd",
          "WelshAssembly": "Senedd", "NationalAssemblyForWales": "Senedd",
          "NorthernIrelandAssembly": "NI Assembly", "UKParliament": "UK Parliament",
          "UnitedKingdomParliament": "UK Parliament"}

_ENTRY = re.compile(r"(?s)<entry>(.*?)</entry>")


def _tag(block, name):
    m = re.search(r"(?s)<{0}(?:\s[^>]*)?>(.*?)</{0}>".format(re.escape(name)), block)
    return html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip() if m else None


def _attr(block, name, attr="Value"):
    m = re.search(r'<{0}\b[^>]*\b{1}="([^"]*)"'.format(re.escape(name), attr), block)
    return html.unescape(m.group(1)) if m else None


def parse_feed(text):
    """[{number, year, title, subject, summary, published, url}] from a data.feed."""
    out = []
    for block in _ENTRY.findall(text or ""):
        number, year = _attr(block, "ukm:Number"), _attr(block, "ukm:Year")
        if not (number and year):
            continue
        out.append({"number": number, "year": year, "title": _tag(block, "title"),
                    "subject": _attr(block, "ukm:Subject"), "summary": _tag(block, "summary"),
                    "published": (_tag(block, "published") or "")[:10] or None,
                    "made_hint": _attr(block, "ukm:CreationDate", "Date")})
    return out


def parse_item(text):
    """{made, laid: [(date, body)], in_force, procedure} from a made/data.xml."""
    t = text or ""
    laid = []
    for m in re.finditer(r'<ukm:Laid\b([^>]*)/?>', t):
        d = re.search(r'Date="(\d{4}-\d{2}-\d{2})"', m.group(1))
        c = re.search(r'Class="([^"]*)"', m.group(1))
        if d:
            laid.append((d.group(1), BODIES.get(c.group(1) if c else "", c.group(1) if c else None)))
    force = re.search(r'(?s)<ukm:ComingIntoForce>.*?Date="(\d{4}-\d{2}-\d{2})"', t)
    made = re.search(r'<ukm:Made\b[^>]*Date="(\d{4}-\d{2}-\d{2})"', t)
    words = None
    m = re.search(r"(?s)<LaidDate>\s*<Text>(.*?)</Text>", t)
    if m:
        words = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", m.group(1))).split())
    plain = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", t[:60000])).split())
    affirmative = re.search(r"(?i)(?:laid before,? and approved by,? (?:a )?resolution of,?\s+[^.;]{3,80}|"
                            r"approved by (?:a )?resolution of,?\s+[^.;]{3,80})", plain)
    draft = re.search(r"(?s)<LaidDraft>\s*<Text>(.*?)</Text>", t)
    if affirmative:
        procedure = "Affirmative: \"{0}\"".format(affirmative.group(0).strip())
    elif draft:
        procedure = "Affirmative: \"{0}\" (approved by resolution before it was made)".format(
            " ".join(html.unescape(re.sub(r"<[^>]+>", " ", draft.group(1))).split()))
    elif words:
        procedure = "Laid: \"{0}\" (subject to annulment where the parent Act says so)".format(words)
    elif laid:
        procedure = "Laid before {0}".format(" and ".join(b or "a legislature" for _d, b in laid))
    else:
        procedure = "Not laid (no procedure printed)"
    return {"made": made.group(1) if made else None, "laid": laid,
            "in_force": force.group(1) if force else None, "procedure": procedure,
            "affirmative": procedure.startswith("Affirmative")}


def taxonomy():
    from src import filter as filt
    return filt.load_taxonomy(TAXONOMY)


def classify(tax, e):
    """(areas, terms, tier): a title match at any tier, else tier 1 (module docstring)."""
    from src import filter as filt, latam
    empty = filt.Watchlist(entities=[], bill_titles=[], act_shorts=[])
    head = filt.filter_item(tax, empty, e["title"] or "", title=e["title"] or "")
    areas = latam.areas_of(sorted(head.issue_areas or ()))
    if areas:
        return sorted(int(a) for a in areas), list(head.matched_terms), head.tier
    res = filt.filter_item(tax, empty, e["title"] or "", e.get("subject") or "", e.get("summary") or "",
                           title=e["title"] or "")
    areas = latam.areas_of(sorted(res.issue_areas or ()))
    if not areas or res.tier != 1:
        return [], [], None
    return sorted(int(a) for a in areas), list(res.matched_terms), 1


def years(today, window_days):
    start = datetime.date.fromisoformat(today) - datetime.timedelta(days=window_days)
    return list(range(int(today[:4]), start.year - 1, -1))


def source(code, kind_code, kind_words, body_name, window_days=SL.WINDOW_DAYS):
    """The Source for one legislature's instrument type ('ssi', 'wsi', 'nisr')."""

    def read(conn, client, today, log):
        if hasattr(client, "set_host_throttle"):
            client.set_host_throttle("www.legislation.gov.uk", CRAWL_DELAY_S)
        tax = taxonomy()
        start = (datetime.date.fromisoformat(today) - datetime.timedelta(days=window_days)).isoformat()
        listed, gaps, entries = 0, [], []
        for year in years(today, window_days):
            url = FEED_URL.format(type=kind_code, year=year)
            try:
                text = client.get_text(url, "legislation-gov-uk", "{0}-{1}".format(kind_code, year))
            except Exception as exc:                    # noqa: BLE001 - a gap, never fatal
                gaps.append("{0}: {1}".format(url, str(getattr(exc, "cause", exc))[:160]))
                continue
            got = [e for e in parse_feed(text) if (e["published"] or e["made_hint"] or "") >= start]
            listed += len(got)
            entries += got
        ours = []
        for e in entries:
            areas, terms, tier = classify(tax, e)
            if areas:
                ours.append((e, areas, terms, tier))
        out = []
        for i, (e, areas, terms, tier) in enumerate(sorted(ours, key=lambda x: x[0]["published"] or "",
                                                           reverse=True)):
            ref = "{0}/{1}/{2}".format(kind_code, e["year"], e["number"])
            page = "{0}/{1}/made".format(HOST, ref)
            item = None
            if i < MAX_ITEMS:
                try:
                    item = parse_item(client.get_text(XML_URL.format(type=kind_code, year=e["year"],
                                                                     number=e["number"]),
                                                      "legislation-gov-uk", ref.replace("/", "-")))
                except Exception as exc:                # noqa: BLE001
                    gaps.append("{0}: {1}".format(ref, str(getattr(exc, "cause", exc))[:160]))
            else:
                gaps.append("{0}: its laying record is read next run (at most {1} a run)".format(
                    ref, MAX_ITEMS))
            steps = [SL.step("registered", e["published"], detail="published on legislation.gov.uk",
                             url=page)]
            if item:
                steps.append(SL.step("made", item["made"]))
                steps += [SL.step("laid", d, house=b or body_name) for d, b in item["laid"]]
                if item["affirmative"]:
                    # approved before it was made; the resolution's date is
                    # the legislature's record, not printed here: undated
                    steps.append(SL.step("approved", None, house=body_name,
                                         detail="approved in draft by resolution (the instrument's words)"))
                steps.append(SL.step("in_force", item["in_force"]))
            elif e["made_hint"]:
                steps.append(SL.step("made", e["made_hint"]))
            steps = [s for s in steps if s["date"] or s["step"] == "approved"]
            out.append(SL.instrument(code, ref, e["title"], kind_words, steps, body=e["subject"],
                                     url=page, areas=areas, terms=terms, tier=tier, refs=[ref],
                                     procedure=(item or {}).get("procedure")))
        return SL.got(out, note="{0} {1} published since {2} read, {3} on our ground".format(
            listed, kind_words, start, len(out)), gaps=gaps, listed=listed)

    return SL.Source(code=code, name="{0} on legislation.gov.uk".format(kind_words), read=read,
                     url=HOST + "/" + kind_code)
