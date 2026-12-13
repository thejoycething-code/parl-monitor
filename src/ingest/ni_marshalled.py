"""Northern Ireland Assembly Marshalled Lists of Amendments (13 December 2026).

208 Assembly divisions carried no text the classifier could read (evidence
'no-text'): the Hansard of the day records "Amendment No 9 proposed" without
its wording when the amendment was printed in the day's Marshalled List
instead. The Assembly publishes every Marshalled List as a plain HTML page
under each Bill's page (www.niassembly.gov.uk/assembly-business/legislation/),
"Welfare Reform Bill Marshalled List of Amendments Further Consideration Stage
Tuesday 24 February 2015", each amendment headed "Amendment N" and followed by
its clause, page and line, its wording and its tablers. This module finds
those pages and reads them; tools/ni_marshalled.py stores them (ni_marshalled)
and tools/ni_classify.py reads that table, offline, for a division whose
Hansard gave no wording.
"""

from __future__ import annotations

import datetime
import html as htmllib
import re
from dataclasses import dataclass

BASE = "https://www.niassembly.gov.uk"
ROOTS = ("/assembly-business/legislation/1999---2002-and-2007---2011-mandates/",
         "/assembly-business/legislation/2011-2016-mandate/",
         "/assembly-business/legislation/2016-2017-mandate/",
         "/assembly-business/legislation/2017-2022-mandate/",
         "/assembly-business/legislation/2022-2027-mandate/")

_MONTHS = {m: i for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july", "august",
     "september", "october", "november", "december"], 1)}


def links(page, prefix):
    """Every same-site link under `prefix` on a page, as paths, in order."""
    out, seen = [], set()
    for m in re.finditer(r'href="((?:https?://www\.niassembly\.gov\.uk)?(/assembly-business/legislation/[^"#?]*))"',
                         page):
        p = m.group(2)
        if not p.endswith("/"):
            p += "/"
        if p.startswith(prefix) and p not in seen:
            seen.add(p)
            out.append(p)
    return out


def is_list(path):
    return "marshalled-list" in path.lower() or "marshalled_list" in path.lower()


def bill_key(name):
    """A Bill's name as matched across the Record and the list pages:
    lower case, words only, up to and including 'bill', with the NIA number
    and any stage dropped. 'Amendement' (sic) survives on both sides."""
    n = (name or "").lower()
    n = re.sub(r"\(nia bill[^)]*\)?", " ", n)
    n = n.split(":")[0]
    m = re.search(r"^(.*?\bbill\b)", n)
    if m:
        n = m.group(1)
    n = re.sub(r"^\s*the\s+", "", n)
    return " ".join(re.findall(r"[a-z0-9]+", n))


def bill_in(text):
    """The Bill named in a division's subject or Hansard header, as bill_key: 'Amendment 13 - Further
    Consideration Stage: Domestic Abuse and Family Proceedings Bill (NIA Bill 03/17-22) [...]',
    'CS - Inquiry into Historical Institutional Abuse Bill - Amendment 9 [Mr C Eastwood]',
    'Welfare Reform Bill: Consideration Stage' -> None when none is named."""
    t = re.sub(r"\(NIA Bill[^)]*\)?|\[[^\]]*\]?", " ", text or "", flags=re.I)
    for seg in re.split(r"\s+-\s+|:\s*", t):
        if re.search(r"\bbill\b", seg, re.I):
            return bill_key(seg)
    return None


def stage_of(text):
    t = (text or "").lower()
    if "further consideration" in t or re.search(r"\bfcs\b", t):
        return "further consideration"
    if "consideration" in t or re.search(r"\bcs\b", t):
        return "consideration"
    return None


def _date(text):
    for m in re.finditer(r"(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]+)\s+(\d{4})", text or ""):
        mon = _MONTHS.get(m.group(2).lower())
        if mon:
            try:
                return datetime.date(int(m.group(3)), mon, int(m.group(1)))
            except ValueError:
                continue
    return None


def _text(page):
    t = re.sub(r"<(script|style)\b.*?</\1>", " ", page, flags=re.S | re.I)
    # Every tag ends a line: the 2014 lists put "Amendment 1", its status and
    # its clause in sibling spans, not paragraphs.
    t = htmllib.unescape(re.sub(r"<[^>]+>", "\n", t))
    lines = [re.sub(r"[ \t ]+", " ", x).strip() for x in t.split("\n")]
    return [x for x in lines if x]


@dataclass
class MarshalledList:
    bill: str             # bill_key
    stage: str            # consideration | further consideration
    sitting: datetime.date | None
    amendments: dict      # {number: wording}


_HEAD = re.compile(r"^(.*?\bBill)\b.*?Marshalled List of Amendments\s*(.*)$", re.I)
_AMD = re.compile(r"^Amendment\s+(\d+)\b\s*(?:\[[^\]]*\])?\s*$", re.I)
_TABLER = re.compile(r"^(Mr|Mrs|Ms|Miss|Dr|Lord|Sir|Dame|The Minister|Minister)\b")


def parse_amendments(lines):
    """{number: wording} from a list's lines, from its first "Amendment N" on."""
    out, cur, buf = {}, None, []

    def close():
        if cur is not None:
            words = [b for b in buf if not _TABLER.match(b) and not re.match(r"^\[.*\]$", b)]
            out[cur] = " ".join(words).strip()

    started = False
    for ln in lines:
        a = _AMD.match(ln)
        if a:
            close()
            cur, buf, started = int(a.group(1)), [], True
            continue
        if not started and re.match(r"^Amendment\s*$", ln, re.I):
            # A stage with one amendment prints it unnumbered (the Criminal Justice Bill's new clause
            # 11A, 5 March 2013); the Record calls it "the amendment", the division "Amendment 1".
            cur, buf, started = 1, [], True
            continue
        if not started:
            continue
        if re.search(r"\[Question that|^The Members? listed below give", ln, re.I):
            close()                  # a clause stand part notice, not an amendment
            cur, buf = None, []
            continue
        if re.search(r"\bML\d*\s+Bill \d+/\d+-\d+\s*$|^Bill \d+/\d+-\d+\s*$", ln):
            continue                 # the PDF's running foot
        if re.match(r"^(Back to top|Related Links|Contact us|Accessibility|Privacy|Find MLAs|Locate MLAs|"
                    r"News and Media Centre)", ln, re.I):
            break
        buf.append(ln)
    close()
    return out


def parse_list(page):
    """A Marshalled List page (HTML, to 2016) -> MarshalledList, or None when it is not one."""
    lines = _text(page)
    head = next((ln for ln in lines if _HEAD.match(ln)), None)
    if head is None:
        return None
    m = _HEAD.match(head)
    bill, rest = m.group(1), m.group(2)
    stage = stage_of(rest) or stage_of(head)
    k = lines.index(head)
    sitting = _date(rest) or _date(head) or _date(" ".join(lines[k + 1:k + 3]))
    return MarshalledList(bill_key(bill), stage, sitting, parse_amendments(lines))


def parse_pdf_text(text):
    """A Marshalled List printed as PDF (2017 on): {number: wording}. Page furniture ('Page 3', the
    running head) falls between amendments and is dropped with the tablers' names."""
    lines = [re.sub(r"\s+", " ", x).strip() for x in (text or "").split("\n")]
    lines = [x for x in lines if x and not re.match(r"^(Page \d+( of \d+)?|\d+)$", x)]
    return parse_amendments(lines)


_PDF_LIST = re.compile(r"Marshalled List of Amendments\s*-?\s*(?:<[^>]+>\s*|\|\s*)*?.{0,400}?"
                       r"<a[^>]+href=\"([^\"]+\.pdf)\"[^>]*>\s*([^<]{6,40}?)\s*</a>", re.S | re.I)


def bill_name(page):
    m = re.search(r"<h1[^>]*>(.*?)</h1>", page, re.S | re.I) or re.search(r"<title>(.*?)</title>", page, re.S | re.I)
    return bill_key(htmllib.unescape(re.sub(r"<[^>]+>", " ", m.group(1)))) if m else None


def pdf_lists(page):
    """The Marshalled Lists a Bill page (2017 on) links as PDFs -> [(url, stage, sitting)]. The stage is
    the section the link sits in: the last "Further Consideration Stage" or "Consideration Stage" heading
    above it."""
    low = page.lower()
    out = []
    for m in _PDF_LIST.finditer(page):
        before = low[:m.start()]
        f = before.rfind("further consideration stage")
        c = max((i for i in [mm.start() for mm in re.finditer(r"(?<!further )consideration stage", before)]),
                default=-1)
        stage = "further consideration" if f > c else ("consideration" if c >= 0 else None)
        name = m.group(1).rsplit("/", 1)[-1].lower()
        if "fcs" in name or "further" in name:
            stage = "further consideration"
        url = m.group(1) if m.group(1).startswith("http") else BASE + m.group(1)
        out.append((url, stage, _date(m.group(2))))
    return out


def pick(lists, bill, stage, day, slack=21):
    """The list for a division: same Bill and stage, printed for that day, else the latest within `slack`
    days before it. lists: [(bill, stage, sitting ISO, url)] -> url or None."""
    best = None
    for b, s, sitting, url in lists:
        if b != bill or s != stage or not sitting:
            continue
        gap = (day - datetime.date.fromisoformat(sitting)).days
        if 0 <= gap <= slack and (best is None or gap < best[0]
                                  or (gap == best[0] and "annotated" not in url.lower())):
            best = (gap, url)
    return best[1] if best else None
