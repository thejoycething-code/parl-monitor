"""Northern Ireland Industrial Tribunals and Fair Employment Tribunal decisions.

The Office of the Industrial Tribunals and the Fair Employment Tribunal
(OITFET) publishes its main decisions from 2007 at
https://oitfet.employmenttribunalsni.co.uk/DecisionSearch.aspx, an ASP.NET
form with no login, no bot check and no other listing (22 December 2026). The
Fair Employment Tribunal hears religious belief and political opinion claims,
so Northern Ireland's belief-discrimination cases are here rather than on
GOV.UK (src/ingest/uk_tribunals.py, England, Wales and Scotland).

How the form works (observed 22 December 2026):
- A GET gives the form and the session cookies; a POST without them answers an
  error page.
- A "type of claim" is applied only through "Add to search" (btnAddToSearch);
  picking it and pressing Search alone returns the whole year.
- Results come ten to a page; the pager is a DataPager whose "Next" link is
  a postback. Each decision's PDF is another postback (lbViewDoc of its row),
  answered with the PDF itself, so a decision has no address of its own.

Nothing here fetches: pure helpers over the pages, for tools/ni_tribunals.py.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass

SITE = "https://oitfet.employmenttribunalsni.co.uk"
SEARCH = SITE + "/DecisionSearch.aspx"
FIRST_YEAR = 2007
P = "ctl00$ContentPlaceHolder1$"

# The types of claim read. Religious belief or political opinion is the
# Fair Employment Tribunal's ground (two spellings on the list); sexual
# orientation catches the cases on marriage and sexual ethics. Sex
# discrimination (about 250 decisions a year, nearly all pregnancy, pay and
# harassment) is left out: a gender-critical claim in Northern Ireland is
# brought as religious belief or political opinion as well.
CLAIMS = (
    "Religious Belief/Political Opinion",
    "FET - Religious Belief / Political Opinion",
    "Discrimination - Religious Belief/ Political opinion",
    "Discrimination - Sexual Orientation",
)

_TEXT_FIELDS = ("txtCaseID", "txtClaimant", "txtRespondent", "txtEmpJudgeForename", "txtEmpJudgeSurname")


@dataclass
class Decision:
    case_id: str
    claimant: str
    respondents: str
    claims: str
    decided: str
    target: str               # the postback that answers the PDF

    @property
    def key(self):
        # One case can have two decisions (liability, then remedy) under one
        # reference, so the date issued is part of the key.
        return "nit:{0}:{1}".format(self.case_id, self.decided or "undated")

    @property
    def court(self):
        return "Fair Employment Tribunal" if "FET" in self.case_id.upper() else "Industrial Tribunal"

    @property
    def title(self):
        return "{0} v {1}".format(self.claimant or "Claimant", self.respondents or "Respondent")


def hidden_fields(page):
    """The form's hidden inputs (view state, validation, forgery token)."""
    out = {}
    for m in re.finditer(r"<input[^>]*>", page or ""):
        tag = m.group(0)
        if 'type="hidden"' not in tag:
            continue
        name = re.search(r'name="([^"]+)"', tag)
        if name:
            value = re.search(r'value="([^"]*)"', tag)
            out[name.group(1)] = html.unescape(value.group(1)) if value else ""
    return out


def form(page, year, claim="", **extra):
    """The fields for a POST from `page`: its hidden inputs, the year and the
    type of claim, every text box empty, plus `extra` (a button or a
    postback's __EVENTTARGET)."""
    f = hidden_fields(page)
    f.update({P + "ddlTribunalName": "", P + "txtDecisionIssuedYr": str(year), P + "ddlJurisdiction": claim})
    for name in _TEXT_FIELDS:
        f[P + name] = ""
    f.update(extra)
    return f


def add_claim(page, year, claim):
    return form(page, year, claim, **{P + "btnAddToSearch": "Add to search"})


def search(page, year):
    return form(page, year, **{P + "btnSearch": "Search"})


def postback(page, year, target):
    return form(page, year, __EVENTTARGET=target, __EVENTARGUMENT="")


def is_error(page):
    return "An error has occurred with the page" in (page or "")


def total(page):
    m = re.search(r"Search returned (\d+) records?", page or "")
    return int(m.group(1)) if m else None


def _field(block, label):
    m = re.search(r'<span class="font-weight-bold">\s*' + re.escape(label) + r"\s*</span>(.*?)</div>", block, re.S)
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", m.group(1))).split()) if m else ""


def _target(href):
    m = re.search(r"__doPostBack\('([^']+)'", html.unescape(href or ""))
    return m.group(1) if m else None


def parse(page):
    """The decisions listed on one results page, in order."""
    out = []
    for block in re.split(r'<div class="alert alert-secondary', page or "")[1:]:
        case_id = _field(block, "Case ID")
        link = re.search(r'<a id="[^"]*lbViewDoc[^"]*"[^>]*href="([^"]+)"', block)
        if not case_id or not link:
            continue
        decided = _field(block, "Date decision issued")
        out.append(Decision(case_id=case_id, claimant=_field(block, "Claimant name"),
                            respondents=_field(block, "Respondents"), claims=_field(block, "Type of claim"),
                            decided=decided[:10] if re.match(r"\d{4}-\d\d-\d\d", decided) else "",
                            target=_target(link.group(1))))
    return out


def next_page(page):
    """The pager's "Next" postback target, or None on the last page."""
    pager = re.search(r'id="ContentPlaceHolder1_lvResults_dpResults"(.*?)</span>\s*</div>', page or "", re.S)
    if not pager:
        return None
    m = re.search(r'<a href="([^"]+)">Next</a>', pager.group(1))
    return _target(m.group(1)) if m else None
