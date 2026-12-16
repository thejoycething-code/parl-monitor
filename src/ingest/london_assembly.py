"""London Assembly: members, motions and their votes, and questions to the Mayor.

Read from the Assembly's Modern.gov site (13 December 2026: the UK gaps
thread, Chris "work on all of them"). Everything here answers our honest
User-Agent; the question database at /who-we-are/.../find-an-answer sits behind
a Cloudflare challenge and is NOT used (never bypassed). Instead:

  * Members: mgMemberIndex.aspx by party (name, seat, party, role).
  * Motions and votes: each Plenary meeting's printed minutes. Every vote
    gives its totals ("was carried, with 20 votes being cast in favour and 1
    vote being cast against"); a recorded vote (Standing Order 2.7) also
    names every Member ("For the motion: ... AM, ... Against the motion: ...").
  * Questions: the Written Answer reports published with the minutes of
    Mayor's Question Time (and some Plenaries), "Question No: 2026/3547" then
    the asking Member, the question and the Mayor's answer.

The minutes come as PDF and as Word (.doc, "View minutes as DOC"). PDFs before
about 2013 lose their word spaces in extraction ("JennyJonesAMmoved"), so the
Word copy is read first where the machine can (macOS textutil, on the Mini),
and a PDF whose text has lost its spaces is a gap, never classified.
"""

from __future__ import annotations

import html as htmllib
import re
from dataclasses import dataclass, field

BASE = "https://www.london.gov.uk/about-us/londonassembly/meetings/"
PLENARY = 179
MQT = 183
COMMITTEES = (PLENARY, MQT)


def meetings_url(cid, year):
    return "{0}ieListMeetings.aspx?CommitteeId={1}&Year={2}".format(BASE, cid, year)


def documents_url(cid, mid):
    return "{0}ieListDocuments.aspx?CId={1}&MId={2}".format(BASE, cid, mid)


MEMBERS_URL = BASE + "mgMemberIndex.aspx?VW=LIST&PIC=0&FN=PARTY"

_MONTHS = {m: i for i, m in enumerate(
    "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1)}


def _iso(day, mon, year):
    return "{0:04d}-{1:02d}-{2:02d}".format(int(year), _MONTHS[mon[:3].title()], int(day))


def parse_meetings(html, cid):
    """[(meeting id, ISO date)] from a committee's meetings list for a year."""
    out, seen = [], set()
    pat = r"ieListDocuments\.aspx\?CId={0}&(?:amp;)?MId=(\d+)[^>]*>\s*(\d{{1,2}}) (\w{{3}})\w* (\d{{4}})".format(cid)
    for m in re.finditer(pat, html):
        mid = int(m.group(1))
        if mid in seen:
            continue
        seen.add(mid)
        out.append((mid, _iso(m.group(2), m.group(3), m.group(4))))
    return out


@dataclass
class Doc:
    label: str
    url: str


def parse_documents(html):
    """Every document link on a meeting's page, absolute, in page order."""
    out, seen = [], set()
    for m in re.finditer(r'href="(documents/[^"]+)"[^>]*>([^<]*)<', html):
        href = htmllib.unescape(m.group(1))
        if href in seen:
            continue
        seen.add(href)
        out.append(Doc(htmllib.unescape(m.group(2)).strip(), BASE + href.replace(" ", "%20")))
    return out


def _path(doc):
    return doc.url.split("?")[0].replace("%20", " ")


def minutes_docs(docs, mid):
    """The meeting's own printed minutes: (word, pdf), either may be None."""
    word = pdf = None
    for d in docs:
        p = _path(d)
        if "/g{0}/".format(mid) not in p or "minutes" not in p.lower():
            continue
        if p.lower().endswith((".doc", ".docx")) and word is None:
            word = d
        elif p.lower().endswith(".pdf") and pdf is None:
            pdf = d
    return word, pdf


_ANSWERS = re.compile(r"written\s*(answer|response)", re.I)
_ATTACH = re.compile(r"appendic|appendix\s+[A-Z]\b|appendices", re.I)


def answer_docs(docs):
    """Written-answer reports (PDF first, Word where only Word exists), not
    their attachments ("Written Answers - Appendices A B D")."""
    out, stems = [], {}
    for d in docs:
        p = _path(d)
        name = p.rsplit("/", 1)[-1]
        if not _ANSWERS.search(name) or _ATTACH.search(name.replace("Appendix 3 - Written", "")):
            continue
        stem = p.rsplit(".", 1)[0]
        if stem in stems:
            if p.lower().endswith(".pdf"):
                out[stems[stem]] = d
            continue
        stems[stem] = len(out)
        out.append(d)
    return out


def word_sibling(docs, doc):
    """The Word copy of a document, where the page lists one (same path)."""
    stem = _path(doc).rsplit(".", 1)[0]
    for d in docs:
        p = _path(d)
        if d is not doc and p.rsplit(".", 1)[0] == stem and p.lower().endswith((".doc", ".docx")):
            return d
    return None


_TRANSCRIPT = re.compile(r"transcript", re.I)


def transcript_docs(docs):
    """Transcripts of the meeting's debates and Mayor's answers (16 December 2026),
    one per document, PDF first: "Appendix 1 - Transcript", "Draft Transcript - 7
    Dec 2023". They are published with a later meeting's papers."""
    out, stems = [], {}
    for d in docs:
        p = _path(d)
        name = p.rsplit("/", 1)[-1]
        if not _TRANSCRIPT.search(name) or not p.lower().endswith((".pdf", ".doc", ".docx")):
            continue
        stem = p.rsplit(".", 1)[0]
        if stem in stems:
            if p.lower().endswith(".pdf"):
                out[stems[stem]] = d
            continue
        stems[stem] = len(out)
        out.append(d)
    return out


# A speaker label opens a line: "Andrew Boff AM (Chair):", "Caroline Russell AM:",
# "Sadiq Khan (Mayor of London):". Only Assembly Members ("AM") are kept.
_SPEAKER = re.compile(r"(?m)^[ \t]*([A-Z][A-Za-z'’\-\. ]{1,60}?)( AM)?( \([^()\n]{1,80}\))?:[ \t]")
_TDATE = re.compile(r"(\d{1,2})(?:st|nd|rd|th)? (January|February|March|April|May|June|July|August|"
                    r"September|October|November|December),? (\d{4})")


_CHAIRS = {"chair", "chairman", "deputy chair", "deputy chairman", "chairwoman", "deputy chairwoman"}


def parse_transcript(text):
    """(iso date or None, [(member name, words)]) of a transcript. Words run on
    across wrapped lines until the next speaker label. A Member is labelled
    "Name AM" since about 2015, and by name alone before ("Jenny Jones:",
    "Darren Johnson (Chair):"); guests carry a role in brackets ("Boris
    Johnson (Mayor of London):"), and a name that appears with such a role
    anywhere in the transcript is never taken for a Member."""
    text = (text or "").replace("\r", "\n")
    dm = _TDATE.search(" ".join(text[:500].split()))
    dated = _iso(dm.group(1), dm.group(2)[:3], dm.group(3)) if dm else None
    marks = list(_SPEAKER.finditer(text))
    guests = set()
    for m in marks:
        role = (m.group(3) or "").strip(" ()").lower()
        if role and role not in _CHAIRS and not m.group(2):
            guests.add(norm_name(m.group(1)).lower())
    out = []
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        name = norm_name(m.group(1))
        role = (m.group(3) or "").strip(" ()").lower()
        if not m.group(2):
            if (role and role not in _CHAIRS) or name.lower() in guests or len(name.split()) < 2 \
                    or len(name.split()) > 4 or name.lower().startswith(("the ", "question", "answer")) \
                    or any(w[0].islower() and w not in ("de", "van", "von", "of", "la", "le")
                           for w in name.split()):
                continue
        words = " ".join(text[m.end():end].split())
        if words:
            out.append((name, words))
    return dated, out


# --- members ---------------------------------------------------------------------

@dataclass
class Member:
    name: str
    seat: str | None
    party: str | None
    role: str | None = None


_HONOURS = re.compile(r",?\s+\b(OBE|MBE|CBE|KBE|DBE|QC|KC|JP|AM)\b\.?", re.I)


def norm_name(name):
    """A Member's name as matched across sources: honours, 'AM', '(Chair)',
    'Dr' and the like dropped, spaces collapsed."""
    n = re.sub(r"\((?:Chair|Deputy Chair|Chairman)\)", "", name or "")
    n = re.sub(r"^(Dr|Mr|Mrs|Ms|Miss|Sir|Dame|Cllr)\.?\s+", "", n.strip())
    n = _HONOURS.sub("", " " + n)
    n = n.replace("’", "'")
    return re.sub(r"\s+", " ", n).strip(" ,.")


def parse_members(html):
    """The sitting Members from the index by party. The Mayor and 'Alternative'
    stand-ins are left out."""
    out = []
    for li in re.findall(r"<li>(.*?)</li>", html, re.S):
        ps = [htmllib.unescape(re.sub(r"<[^>]+>", "", p)).strip()
              for p in re.findall(r"<p>(.*?)</p>", re.sub(r"<!--.*?-->", "", li, flags=re.S), re.S)]
        ps = [p for p in ps if p]
        if len(ps) < 2 or ps[0].endswith("Alternative"):
            continue
        role = ps[3] if len(ps) > 3 else None
        if len(ps) == 2:
            name, seat, party = ps[0], None, ps[1]
        else:
            name, seat, party = ps[0], ps[1], ps[2]
        if (role or "").startswith("Mayor") or party.startswith("Mayor"):
            continue
        if seat and seat == party:
            seat = None
        out.append(Member(norm_name(name), seat, party, role))
    return out


# --- text ------------------------------------------------------------------------

def squashed(text):
    """True when a PDF's text lost its word spaces (pre-2013 minutes)."""
    letters = sum(c.isalpha() for c in text)
    return letters > 500 and text.count(" ") < letters / 9


_HEADER = re.compile(
    r"^(Greater London Authority|London Assembly \((?:Plenary|Mayor'?s Question Time)\)|"
    r"(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday) \d{1,2} \w+ \d{4}|\d{1,3})$")


def lines_of(text):
    out = []
    for ln in text.replace("\r", "\n").replace(" ", "\n").replace("\f", "\n").split("\n"):
        ln = re.sub(r"[ \t ]+", " ", ln).strip()
        if ln and not _HEADER.match(ln):
            out.append(ln)
    return out


# --- motions and votes -----------------------------------------------------------

@dataclass
class Division:
    para: str                 # minute number, '7.21'
    on_amendment: bool
    result: str               # carried | not carried | unanimous
    for_n: int | None
    against_n: int | None
    abstain_n: int | None
    motion: str               # the quoted text voted on (or the nearest before)
    proposer: str | None
    names: dict = field(default_factory=dict)   # vote -> [names]
    names_status: str = "none"                  # none|exact|yesno|mismatch


_PARA = re.compile(r"^(\d{1,2}\.\d{1,2})(?:\s+(.*))?$")
_N = r"(\d+)\s*(?:votes?\s*)?(?:being\s*)?(?:cast\s*|voted\s*,?\s*)?(?:votes?\s*)?"
_RESULT = re.compile(
    r"was\s*(not\s*)?(carried|agreed|lost|defeated|approved|passed)"
    r"(?:\s*,?\s*\(?\s*(?:with\s*)?" + _N + r"in\s*favour(?:\s*(?:,|and)?\s*" + _N + r"against)?"
    r"(?:\s*(?:,|and)\s*(?:with\s*)?(\d+)\s*(?:abstentions?|votes?\s*(?:being\s*)?(?:cast\s*)?abstaining))?)?",
    re.I)
_UNANIMOUS = re.compile(r"was\s*(?:carried|agreed)\s*unanimously", re.I)
_QUOTE = re.compile(r"[“\"](.{40,}?)[”\"](?=\s*(?:was\b|$|\n|\.|,|\(|[0-9]))", re.S)
_PROPOSER = re.compile(r"([A-Z][\w'’\-]+(?: [A-Za-z][\w'’\-]+){0,5}?) AM\s*(?:moved|proposed)")
_IN_NAME = re.compile(r"in the name of ([A-Z][\w'\u2019\-]+(?: [A-Za-z][\w'\u2019\-]+){0,5}?) AM")
_LIST = re.compile(
    r"(For(?: the (?:motion|amendment))?|Against(?: the (?:motion|amendment))?|Abstentions?|Abstained)\s*:\s*",
    re.I)


def paragraphs(text):
    """[(minute number, its text)] from the minutes' lines."""
    out, cur, buf = [], None, []
    for ln in lines_of(text):
        m = _PARA.match(ln)
        if m:
            if cur is not None:
                out.append((cur, "\n".join(buf)))
            cur, buf = m.group(1), ([m.group(2)] if m.group(2) else [])
        elif cur is not None:
            buf.append(ln)
    if cur is not None:
        out.append((cur, "\n".join(buf)))
    return out


def split_names(chunk):
    chunk = re.sub(r"\s+", " ", chunk).strip().rstrip(".")
    parts = re.split(r",\s*(?:and\s+)?|\s+and\s+(?=[A-Z])", chunk)
    return [norm_name(p) for p in parts if norm_name(p)]


def named_votes(text):
    """{'for': [...], 'against': [...], 'abstain': [...]} from a recorded vote."""
    marks = list(_LIST.finditer(text))
    out = {}
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        chunk = text[m.end():end]
        # A list ends at its full stop before the next minute's prose.
        stop = re.search(r"\.\s*(?:\n|$)", chunk)
        if stop:
            chunk = chunk[:stop.start()]
        head = m.group(1).lower()
        key = "for" if head.startswith("for") else "against" if head.startswith("against") else "abstain"
        out[key] = split_names(chunk)
    return out


def _names_status(names, for_n, against_n, abstain_n):
    if not names:
        return "none"
    f, a = len(names.get("for", [])), len(names.get("against", []))
    ab = len(names.get("abstain", []))
    if for_n is None or against_n is None:
        return "mismatch"
    if f == for_n and a == against_n:
        return "exact" if abstain_n in (None, ab) else "yesno"
    return "mismatch"


def parse_minutes(text):
    """Every vote in a meeting's minutes, in order."""
    out = []
    last_quote, last_proposer = "", None
    for para, body in paragraphs(text):
        flat = re.sub(r"\s+", " ", body)
        q = _QUOTE.findall(body)
        quote = re.sub(r"\s+", " ", max(q, key=len)) if q else ""
        prop = _IN_NAME.search(flat) or _PROPOSER.search(flat)
        m = _RESULT.search(flat)
        u = _UNANIMOUS.search(flat)
        if m and (not u or m.start() < u.start()):
            head = flat[:m.start()]
            on_amend = bool(re.search(r"amendment[^.]{0,120}$", head, re.I)) and not re.search(
                r"(?:substantive )?motion,?\s*as\s*amended[^.]{0,80}$", head, re.I)
            neg = bool(m.group(1)) or m.group(2).lower() in ("lost", "defeated")
            nums = [int(x) if x else None for x in (m.group(3), m.group(4), m.group(5))]
            if nums[0] is not None and nums[1] is None:
                nums[1] = 0          # '18 votes being cast in favour and 3 abstentions'

            d = Division(para, on_amend, "not carried" if neg else "carried", nums[0], nums[1],
                         nums[2], quote or last_quote,
                         norm_name(prop.group(1)) if prop else last_proposer)
            d.names = named_votes(flat[m.end():])
            d.names_status = _names_status(d.names, d.for_n, d.against_n, d.abstain_n)
            out.append(d)
        elif u:
            out.append(Division(para, False, "unanimous", None, None, None, quote or last_quote,
                                norm_name(prop.group(1)) if prop else last_proposer))
        if quote:
            last_quote = quote
        if prop:
            last_proposer = norm_name(prop.group(1))
    return out


# --- questions to the Mayor --------------------------------------------------------

@dataclass
class Question:
    number: str               # '2026/3547'
    title: str
    asker: str
    body: str
    answer: str | None


_QNO = re.compile(r"^Question No\s*:?\s*(?:(\d{4})\s*/\s*(\d{1,5})|(\d{1,5})\s*/\s*(\d{4}))\s*$", re.I)
_ORAL = re.compile(r"^(Oral (Answer|response)|The Mayor|Answer|Answered by.*|Last updated:.*)$", re.I)


def parse_answers(text):
    """Every question in a written-answer report (or a list of questions for
    written answer), with its answer where the report gives one."""
    ls = lines_of(text)
    idx = []
    for i, ln in enumerate(ls):
        m = _QNO.match(ln)
        if m:
            a, b = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
            if not (1999 <= int(a) <= 2099) and 1999 <= int(b) <= 2099:
                a, b = b, a          # '3131 / 2010': number first (to 2013)
            num = "{0}/{1}".format(a, b.zfill(4))
            idx.append((i, num))
    titles = []
    for k, (i, num) in enumerate(idx):
        nxt = idx[k + 1][0] if k + 1 < len(idx) else len(ls)
        block = ls[i + 2:nxt]
        title, tl = (ls[i - 1], 1) if i >= 1 else ("", 0)
        # A title wrapped over two lines is printed again whole above the answer.
        both = ls[i - 2] + " " + title if i >= 2 else None
        if both and (both in block or both in [" ".join(block[j:j + 2]) for j in range(len(block))]):
            title, tl = ls[i - 2] + " " + title, 2
        titles.append((title, tl))
    out = []
    for k, (i, num) in enumerate(idx):
        nxt = idx[k + 1][0] if k + 1 < len(idx) else len(ls)
        if i + 1 >= nxt:
            continue
        title = titles[k][0]
        block = ls[i + 2:nxt - (titles[k + 1][1] if k + 1 < len(idx) else 0)]
        cut = len(block)
        for j, ln in enumerate(block):
            if ln == title or (title and " ".join(block[j:j + 2]) == title) or _ORAL.match(ln):
                cut = j
                break
        body = " ".join(block[:cut]).strip()
        rest = block[cut:]
        ans_start = 0
        for j, ln in enumerate(rest[:6]):
            if re.match(r"^(Last updated:.*|The Mayor|Answered by.*)$", ln, re.I):
                ans_start = j + 1
        answer = " ".join(rest[ans_start:]).strip() if rest else None
        if answer and re.match(r"^Oral (Answer|response)$", rest[0], re.I):
            answer = "Oral answer"
        out.append(Question(num, title.strip(), norm_name(ls[i + 1]), body, answer or None))
    return out
