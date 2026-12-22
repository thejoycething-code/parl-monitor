"""Employment tribunal and Employment Appeal Tribunal decisions from GOV.UK
(22 December 2026, Chris: "no records ... for employment tribunals, which is
where people sacked for their beliefs usually end up").

HM Courts and Tribunals Service publishes every Employment Tribunal decision
in England, Wales and Scotland since February 2017 (136,397 on 21 December
2026) and the Employment Appeal Tribunal's (2,681) as GOV.UK specialist
documents. The GOV.UK search API lists them, keyless:

    https://www.gov.uk/api/search.json?filter_format=employment_tribunal_decision
        &filter_tribunal_decision_categories=religion-or-belief-discrimination
        &order=-public_timestamp&count=20&start=0&fields=...

and its `indexable_content` field carries the whole judgment's text (the
PDF's words, 30,000 to 400,000 characters), so no PDF is fetched. GOV.UK
content is Crown copyright under the Open Government Licence v3.0, which
allows reuse, analysis included, with attribution.

Not all 136,000 are read. A belief case is listed under the tribunal's own
category (religion or belief discrimination, 2,734; sexual orientation and
transsexualism, 1,312) or, when the claim was argued as sex discrimination or
harassment, found by its words: GOV.UK's full-text search for "gender
critical", Forstater, "philosophical belief", "Christian" and the like.
Each listing is a LANE; a decision found by several is read once.
"""

from __future__ import annotations

import json
import re
import urllib.parse
from dataclasses import dataclass, field

SITE = "https://www.gov.uk"
SEARCH = SITE + "/api/search.json"
PAGE = 20
FIELDS = ("title", "link", "public_timestamp", "tribunal_decision_decision_date",
          "tribunal_decision_categories", "tribunal_decision_country", "indexable_content")

FORMATS = {
    "et": ("employment_tribunal_decision", "Employment Tribunal"),
    "eat": ("employment_appeal_tribunal_decision", "Employment Appeal Tribunal"),
    # The Upper Tribunal's Administrative Appeals Chamber (22 December 2026):
    # special educational needs, schools and information appeals; about 2,100
    # decisions on GOV.UK, full text like the others. It has no categories of
    # these names, so only the phrases list anything.
    "utaac": ("utaac_decision", "Upper Tribunal (Administrative Appeals Chamber)"),
}

# The tribunals' own categories that hold belief and sex cases. The EAT's
# list has more than the ET's (gender reassignment, marriage); a category a
# format lacks just lists nothing.
CATEGORIES = (
    "religion-or-belief-discrimination",
    "sexual-orientation-discrimination-transexualism",
    "gender-reassignment-transgender-discrimination",
    "marriage-and-civil-partnership",
    "human-rights",
)

# Phrases for GOV.UK's full-text search: belief claims argued under another
# head, and our other subjects as they reach an employment tribunal.
QUERIES = (
    '"gender critical"', "Forstater", '"philosophical belief"', '"religion or belief"', '"Christian"',
    '"gender reassignment"', '"gender identity"', "abortion", '"same-sex marriage"', '"pro-life"',
    '"conversion therapy"', '"freedom of religion"', '"single-sex"', '"biological sex"',
    '"assisted dying"', "surrogacy", '"transgender"',
)


@dataclass
class Decision:
    key: str                 # 'et:/employment-tribunal-decisions/<slug>'
    jurisdiction: str        # england-and-wales | scotland
    court: str               # Employment Tribunal | Employment Appeal Tribunal
    title: str               # parties, without the case number
    decided: str             # ISO date of the decision (or of publication, when none is given)
    published: str           # ISO date GOV.UK published or last changed it
    url: str
    case_no: str = None      # '2402779/2024', 'EA-2023-000123-AT'
    categories: list = field(default_factory=list)
    text: str = ""


def lanes(formats=("et", "eat")):
    """[(format code, kind, value)]: every category, then every phrase."""
    out = []
    for code in formats:
        if code != "utaac":
            out += [(code, "category", c) for c in CATEGORIES]
        out += [(code, "q", q) for q in QUERIES]
    return out


def search_url(code, kind, value, start=0, count=PAGE):
    params = [("filter_format", FORMATS[code][0]), ("order", "-public_timestamp"),
              ("count", str(count)), ("start", str(start)), ("fields", ",".join(FIELDS))]
    if kind == "category":
        params.append(("filter_tribunal_decision_categories", value))
    else:
        params.append(("q", value))
    return SEARCH + "?" + urllib.parse.urlencode(params)


_CASE_NO = re.compile(r":\s*([^:]+?)\s*$")
_EAT_NCN = re.compile(r"\s*(\[\d{4}\]\s*EAT\s*\d+)\s*$")
_LEAD = re.compile(r"^(?:\s*Read the full decision in .*?\.(?=\s))+\s*", re.S)


def _split_title(title):
    """'Ms L Young v Manchester City Council: 2402779/2024' -> (parties, case number)."""
    title = " ".join((title or "").split())
    m = _CASE_NO.search(title)
    if m and re.search(r"\d", m.group(1)):
        return title[:m.start()].strip(), m.group(1).strip()
    m = _EAT_NCN.search(title)
    if m:
        return title[:m.start()].strip(), " ".join(m.group(1).split())
    return title, None


def parse(reply, code):
    """A search reply -> ([Decision], total)."""
    data = json.loads(reply) if isinstance(reply, (str, bytes)) else (reply or {})
    court = FORMATS[code][1]
    out = []
    for r in data.get("results") or []:
        link = r.get("link") or ""
        if not link:
            continue
        title, case_no = _split_title(r.get("title"))
        published = (r.get("public_timestamp") or "")[:10]
        decided = (r.get("tribunal_decision_decision_date") or "")[:10] or published
        country = r.get("tribunal_decision_country") or "england-and-wales"
        if isinstance(country, list):
            country = country[0] if country else "england-and-wales"
        if isinstance(country, dict):
            country = country.get("value") or "england-and-wales"
        cats = r.get("tribunal_decision_categories") or []
        if isinstance(cats, str):
            cats = [cats]
        text = r.get("indexable_content") or ""
        # GOV.UK prefixes the body's link text ("Read the full decision in ...").
        text = _LEAD.sub("", text)
        out.append(Decision(key="{0}:{1}".format(code, link), jurisdiction=country, court=court, title=title,
                            decided=decided, published=published, url=SITE + link, case_no=case_no,
                            categories=[c.get("value") if isinstance(c, dict) else c for c in cats],
                            text=text))
    return out, int(data.get("total") or 0)
