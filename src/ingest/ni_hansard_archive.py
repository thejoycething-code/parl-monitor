"""Northern Ireland Assembly Official Reports before the open data (14 December 2026).

Chris, 13 December 2026: "Fill all remaining UK gaps". The Official Report's
open data (hansard.asmx, tools/ni_speeches.py) begins on 10 September 2012.
The Assembly still publishes the earlier reports itself:

* archive.niassembly.gov.uk/record/hansard_session{YYYY}.htm lists each
  session's sittings as HTML (reports{YYYY}/{YYMMDD}.htm): session 2009 runs
  September 2009 to June 2010, 2010 to March 2011, 2011 May to December 2011.
  A speech opens with <p class="B1SpeakersName"><strong>Mr Weir</strong>: ...
  and runs through the body paragraphs to the next speaker or heading.
* niassembly.gov.uk/assembly-business/official-report/reports-11-12/
  (?pageNo=N) links each 2011-12 sitting's PDF; a speech opens a line with
  "Mr Poots: ...", and each page's third line is the item heading.

Speakers are named as the chamber heard them ("Mr Weir", "Mr P Maskey",
"The Minister of Health, Social Services and Public Safety (Mr Poots)"), so
each is resolved against the roster on the day (members.asmx
GetAllMembersByGivenDate): a unique surname, or surname and initial, gives the
PersonId; anything else is stored with the name only. The chair is never
stored.
"""

import html as _html
import re

SESSION_URL = "https://archive.niassembly.gov.uk/record/hansard_session{0}.htm"
REPORT_URL = "https://archive.niassembly.gov.uk/record/{0}"
PDF_LIST_URL = "https://www.niassembly.gov.uk/assembly-business/official-report/reports-11-12/?pageNo={0}"
PDF_URL = "https://www.niassembly.gov.uk/globalassets/documents/official-reports/plenary/{0}/{1}.pdf"
SESSIONS = (2009, 2010, 2011)

_REPORT = re.compile(r'href="(reports(\d{4})/(\d{6})\.htm)"', re.I)
_PDF = re.compile(r"plenary/(\d{4})/(\d{8})\.pdf", re.I)
_PARA = re.compile(r'<p\s+class="?([A-Za-z0-9]+)"?[^>]*>(.*?)</p>', re.S | re.I)
_TAGS = re.compile(r"<[^>]+>")
_PDF_SPEAKER = re.compile(
    r"^((?:Mr|Mrs|Ms|Miss|Dr|Lord|Sir|Rev|The)\b[^:\n]{0,140}?):\s+(.*)$")
_CHAIR = re.compile(r"^(?:mr|madam)\s+(?:principal\s+)?(?:deputy\s+)?speaker\b", re.I)
_TITLES = {"mr", "mrs", "ms", "miss", "dr", "lord", "sir", "rev", "the", "obe", "mbe", "cbe", "kc", "qc"}


def _text(fragment):
    return " ".join(_html.unescape(_TAGS.sub(" ", fragment)).split())


def session_reports(page):
    """[(iso date, relative url)] of the sittings a session page lists."""
    out = {}
    for rel, _year, d in _REPORT.findall(page):
        out["20{0}-{1}-{2}".format(d[:2], d[2:4], d[4:])] = rel
    return sorted(out.items())


def pdf_reports(page):
    """[(iso date, year, yyyymmdd)] of the sitting PDFs a list page links."""
    out = {}
    for year, d in _PDF.findall(page):
        out["{0}-{1}-{2}".format(d[:4], d[4:6], d[6:])] = (year, d)
    return [(k, v[0], v[1]) for k, v in sorted(out.items())]


def is_chair(name):
    return bool(_CHAIR.match(name.strip()))


def html_speeches(page):
    """[(speaker, heading, text)] of a sitting's HTML report, in order."""
    out, heading, cur = [], None, None
    for cls, body in _PARA.findall(page):
        c = cls.lower()
        if c.startswith("h3") or c.startswith("h4"):
            heading, cur = _text(body) or heading, None
            continue
        if c.startswith("b1speakersname"):
            m = re.search(r"<strong>(.*?)</strong>\s*:?(.*)", body, re.S | re.I)
            name = _text(m.group(1)).rstrip(":").strip() if m else _text(body).split(":")[0]
            rest = _text(m.group(2)).lstrip(":").strip() if m else ""
            cur = [name, heading, [rest] if rest else []]
            out.append(cur)
            continue
        if c.startswith("b3") and cur is not None:
            t = _text(body)
            if t:
                cur[2].append(t)
    return [(n, h, "\n".join(t)) for n, h, t in out if t]


def pdf_speeches(text):
    """[(speaker, heading, text)] of a sitting PDF's extracted text, in order."""
    out, cur, heading = [], None, None
    for page in text.split("\f") if "\f" in text else [text]:
        lines = page.split("\n")
        # The running head: the date, the page number, then the item.
        if len(lines) > 2 and re.match(r"^(Monday|Tuesday|Wednesday|Thursday|Friday)\b", lines[0]):
            heading = lines[2].strip() or heading
            lines = lines[3:]
        for line in lines:
            m = _PDF_SPEAKER.match(line.strip())
            if m and len(m.group(1).split()) <= 16:
                cur = [m.group(1).strip(), heading, [m.group(2)]]
                out.append(cur)
            elif cur is not None and line.strip():
                cur[2].append(line.strip())
    return [(n, h, " ".join(t)) for n, h, t in out if t]


def _tokens(name):
    return [t for t in re.split(r"[\s.]+", name.lower()) if t and t not in _TITLES]


def resolve(name, roster):
    """The PersonId of a speaker, or None. roster: [(person_id, display_name)]."""
    inner = re.findall(r"\(([^()]*)\)", name)
    who = inner[-1] if inner else name
    toks = _tokens(who)
    if not toks:
        return None
    surname = toks[-1]
    initial = toks[0][0] if len(toks) > 1 else None
    hits = []
    for pid, display in roster:
        dt = _tokens(display)
        if not dt or dt[-1] != surname:
            continue
        if initial and dt[0][0] != initial:
            continue
        hits.append(pid)
    return hits[0] if len(set(hits)) == 1 else None
