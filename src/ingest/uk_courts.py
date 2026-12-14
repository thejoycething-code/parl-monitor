"""Court rulings in Scotland and Northern Ireland (13-14 December 2026, thread
"Fill all remaining UK gaps": Chris, "what about rulings ... across UK").

England and Wales come from Find Case Law (src/ingest/caselaw.py, the weekly
judgments sweep) and the Supreme Court from its own site
(tools/pull_judgments.py). Neither covers the Scottish or Northern Irish
courts, so the monitor saw no ruling from either.

SCOTLAND. The Scottish Courts and Tribunals Service publishes every opinion
it releases (13,338 on 14 December 2026: Court of Session, High Court of
Justiciary, sheriff courts, Sheriff Appeal Court, Upper Tribunal) through the
judgments search on www.scotcourts.gov.uk. The page is a small app over a
public JSON service, api.pa.web.scotcourts.gov.uk/web: POST /search with
{"query": "", "indexType": "Judgments", "page": n, "limit": 50} lists them
newest first, each with title, court, judges, dates and the PDF's path. No
key, no sign-in, no challenge.

NORTHERN IRELAND. The Judiciary NI site lists every judicial decision by year
(/judicial-decisions/date/<year>?page=n) and gives each its own page with the
neutral citation, the date delivered and the PDF. Its material is Crown
copyright under the Open Government Licence (www.judiciaryni.uk/crown-copyright).

The PDFs are read for passage matching and never archived (the URL is the
provenance, as for Find Case Law). The gate is the weekly judgments sweep's:
two qualifying passages, or a tier-1 or watchlist match in the case name.
"""

from __future__ import annotations

import html
import json
import re
from dataclasses import dataclass, field

SC_SITE = "https://www.scotcourts.gov.uk"
SC_API = "https://api.pa.web.scotcourts.gov.uk/web/search"
SC_PAGE = 50
NI_SITE = "https://www.judiciaryni.uk"
NI_YEAR = NI_SITE + "/judicial-decisions/date/{year}"

_NI_ITEM = re.compile(
    r'<a href="(/judicial-decisions/([a-z0-9][a-z0-9-]*))"[^>]*>\s*([^<]+?)\s*</a>', re.S)
_NI_DATE = re.compile(r'datetime="(\d{4}-\d{2}-\d{2})T')
_NI_PDF = re.compile(r'href="(/files/judiciaryni/[^"]+?\.pdf)"', re.I)
_NI_NCN = re.compile(r"Neutral Citation No\.?\s*(\[\d{4}\]\s*NI[A-Za-z]+\s*\d+)")
_NI_DELIVERED = re.compile(r"Delivered.{0,200}?datetime=\"(\d{4}-\d{2}-\d{2})T", re.S)
_NCN_FROM_SLUG = re.compile(r"^(\d{4})-([a-z]+)-(\d+[a-z]?)$")
_SC_NCN = re.compile(r"/(\d{4})(cs(?:ih|oh)|hcjac?|hcj|sac|sacciv|scedin|scgla|sc[a-z]+|ut[a-z]*)(\d+)-", re.I)


@dataclass
class Ruling:
    key: str                 # 'sc:/media/abc/2026csih55-....pdf', 'ni:2026-nica-54'
    jurisdiction: str        # 'scotland' | 'northern-ireland'
    court: str
    title: str
    decided: str             # ISO date of the opinion
    url: str                 # the public page (NI) or the PDF (Scotland)
    pdf_url: str = None
    ncn: str = None
    judges: list = field(default_factory=list)


def _clean(text):
    return " ".join(html.unescape(text or "").split())


# --- Scotland --------------------------------------------------------------

def sc_body(page, limit=SC_PAGE):
    return json.dumps({"query": "", "filters": [], "page": page, "indexType": "Judgments",
                       "category": "", "limit": limit})


def sc_ncn(path):
    """'[2026] CSIH 55' from '/media/x/2026csih55-....pdf', when the file name carries it."""
    m = _SC_NCN.search(path or "")
    return "[{0}] {1} {2}".format(m.group(1), m.group(2).upper(), m.group(3)) if m else None


def parse_sc(reply):
    """A search reply -> ([Ruling], total pages)."""
    data = json.loads(reply) if isinstance(reply, (str, bytes)) else (reply or {})
    out = []
    for r in data.get("results") or []:
        path = r.get("documentLink") or ""
        if not path:
            continue
        decided = (r.get("additionalDate") or r.get("date") or "")[:10]
        courts = r.get("court") or []
        out.append(Ruling(
            key="sc:" + path, jurisdiction="scotland", court=", ".join(courts) or "Scottish court",
            title=_clean(r.get("title")), decided=decided, url=SC_SITE + path, pdf_url=SC_SITE + path,
            ncn=sc_ncn(path), judges=list(r.get("judges") or [])))
    pages = ((data.get("pagination") or {}).get("page") or {}).get("total") or 0
    return out, pages


# --- Northern Ireland -------------------------------------------------------

NI_COURTS = {"nica": "Court of Appeal", "niqb": "High Court (Queen's Bench)",
             "nikb": "High Court (King's Bench)", "nich": "High Court (Chancery)",
             "nifam": "High Court (Family)", "nicc": "Crown Court", "nimaster": "High Court (Master)",
             "nicoroner": "Coroner's Court", "nimag": "Magistrates' Court", "nicty": "County Court",
             "nifet": "Fair Employment Tribunal", "niit": "Industrial Tribunal", "nilands": "Lands Tribunal", "nivt": "Valuation Tribunal"}


def ni_ncn(slug):
    m = _NCN_FROM_SLUG.match(slug or "")
    return "[{0}] {1} {2}".format(m.group(1), m.group(2).upper(), m.group(3)) if m else None


def parse_ni_list(page):
    """A year's listing page -> [Ruling] (no PDF yet), in page order.

    Each entry is an <article class="search-result decisions"> holding the
    date (<time datetime=...>), the link to /judicial-decisions/<slug> and
    the neutral citation."""
    out, seen = [], set()
    for block in re.split(r'<article\b', page or "")[1:]:
        m = _NI_ITEM.search(block)
        if not m:
            continue
        path, slug, title = m.group(1), m.group(2), _clean(m.group(3))
        if slug in seen or not title:
            continue
        seen.add(slug)
        d = _NI_DATE.search(block)
        m2 = _NCN_FROM_SLUG.match(slug) or re.match(r"^([a-z]+)-", slug)
        code = m2.group(2) if m2 and m2.re is _NCN_FROM_SLUG else (m2.group(1) if m2 else "")
        out.append(Ruling(key="ni:" + slug, jurisdiction="northern-ireland",
                          court=NI_COURTS.get(code, code.upper() or "NI court"), title=title,
                          decided=d.group(1) if d else "", url=NI_SITE + path, ncn=ni_ncn(slug)))
    return out


def ni_last_page(page):
    """The last page index (Drupal counts from 0: ?page=16 is the 17th page)."""
    nums = [int(n) for n in re.findall(r'href="\?page=(\d+)"', page or "")]
    return max(nums) if nums else 0


def parse_ni_decision(page):
    """(pdf_url, ncn, decided) from a decision's own page."""
    pdf = _NI_PDF.search(page or "")
    ncn = _NI_NCN.search(page or "")
    delivered = _NI_DELIVERED.search(page or "")
    decided = delivered.group(1) if delivered else None
    return (NI_SITE + pdf.group(1) if pdf else None,
            " ".join(ncn.group(1).split()) if ncn else None, decided)


# --- matching --------------------------------------------------------------

def classify(filt, tax, wl, title, text):
    """(result, terms, excerpt) when the ruling is on our ground, else None.

    The weekly judgments sweep's gate (run_weekly.sweep_judgments): a judgment
    runs to a hundred pages, and one tier-1 phrase somewhere in it is not a
    judgment on our ground. Two qualifying passages, or a match in the case
    name itself."""
    head = filt.filter_item(tax, wl, title)
    matches = filt.match_passages(tax, wl, text, title=title) if text else []
    if len(matches) < 2 and not (head.matched() and (head.tier == 1 or head.watchlist_hits)):
        return None
    if matches:
        _areas, terms, excerpt = filt.aggregate_passages(matches)
        r = filt.filter_item(tax, wl, " ".join(m.passage for m in matches[:6]))
    else:
        terms, excerpt, r = head.matched_terms + head.watchlist_hits, None, head
    if not r.matched():
        return None
    return r, terms, excerpt
