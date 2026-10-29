"""Australia's petitions as the Hansard records them (29 October 2026: Chris,
"fill all gaps we can including exploring alternative methods").

WHY THE HANSARD. The House's e-petitions site (open petitions, signature
counts while open, closing dates) and the Senate's petitions pages are on
www.aph.gov.au, which answers every request of ours with an Azure WAF block
page (403; docs/australia-scope.md). They are not worked around. What the
Parliament itself prints in the Hansard is open: the OpenAustralia
Foundation mirrors the official Hansard XML at
data.openaustralia.org.au/origxml/<chamber>_debates/<date>.xml, next to the
scrapedxml parse the divisions and debates read. The parse (scrapedxml)
keeps only the chair's opening sentence of the House's PETITIONS section;
the official XML keeps every petition. So this module reads origxml, only
for sitting days the scrapedxml listing names (origxml answers 200 with an
empty body for a day that did not sit: that is a gap, never "no petitions").

WHAT EACH SITTING DAY GIVES (measured on 12 October and 14 September 2026 in
the House, 15 October 2026 in the Senate):

  * HOUSE, PETITIONS / Presentation (usually a Monday): the Petitions
    Committee's chair presents every petition received, one subdebate each,
    titled with its number ('EN10389': an e-petition; 'PN' a paper one) or,
    on other days (17 August 2026, 191 petitions), with its subject
    ('Nuclear Energy'), the number then in the signature line,
    its own words (HPS-Small paragraphs: what it draws attention to and
    "We therefore ask the House to ...") and "from 1,064 citizens (Petition
    No. EN10389)". 69 on 12 October, 82 on 14 September. The principal
    petitioner's name is not printed and nothing here would keep it.
  * HOUSE, PETITIONS / Responses: "Ministerial responses to petitions
    previously presented ... have been received as follows", one subdebate
    per response with its subject ('Migration') and the minister it came
    from. The response itself is not in the Hansard (it is on aph.gov.au),
    nor the petition number it answers: so a response is stored by subject
    and minister only (au_petition_responses) and never joined to a
    petition by guess.
  * SENATE, PETITIONS: "The Clerk: Petitions have been lodged for
    presentation as follows", one subdebate per petition with its words and
    "by Senator McKenzie (from 1,969 citizens)." Then any petition a senator
    tables by leave as non-conforming, as a short speech ("by leave - I
    table a non-conforming petition with more than 10,500 signatures
    demanding ..."): the senator, the count when said, and the sentence.
    The two can share a title on one day (the Rubicon battery petition on 15
    October 2026 was both lodged and tabled): they are two petitions.

INTO THE SHARED SHAPE. Every petition becomes a country_petitions row
(src/petitions.py), cc 'au', source 'hr' (House) or 'sen' (Senate), kind
'petition', so the shared petitions page (src/country_pages.petition_rows)
and classification (src/petitions.classify, the AU edition's taxonomies)
treat it as any country's. `opened` is the day it was presented, `closes`
is NULL (a petition presented is no longer open), `status` says it was
presented and where, `body` is the chamber, `author` who presented it (the
Petitions Committee, or the senator), `signatures` the count the Hansard
prints. A House e-petition links to its page on aph.gov.au (for the
reader's browser: we never fetch it); a Senate petition to the day on
OpenAustralia.

WHAT IS NOT HERE, said on the page and in the edition: petitions still open
for signature, their running counts and closing dates, and the responses'
text, all on aph.gov.au.

Pure functions over the raw bytes; the collector is tools/au_petitions.py.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET

from src import petitions as P

CC = "au"
ORIGXML = "https://data.openaustralia.org.au/origxml/{0}_debates/{1}.xml"
EPETITION = "https://www.aph.gov.au/e-petitions/petition/{0}"
OA_DAY = {"house": "https://www.openaustralia.org.au/debates/?d={0}",
          "senate": "https://www.openaustralia.org.au/senate/?d={0}"}
SOURCE = {"house": "hr", "senate": "sen"}
CHAMBER_NAME = {"house": "House of Representatives", "senate": "Senate"}
TITLE_CAP = 240
WINDOW_DAYS = 183         # the page's six months (src/country_pages.WINDOW_DAYS)

NOT_COLLECTED = (
    "Australia's petitions come from the Hansard: every petition the House's Petitions Committee "
    "presents (with its number, its own words and the count of citizens the Hansard prints) and "
    "every petition lodged or tabled in the Senate, from the official Hansard XML the OpenAustralia "
    "Foundation mirrors. Not collected: petitions still open for signature on the House's "
    "e-petitions site, their running counts and closing dates, and the text of ministerial "
    "responses. They are published only on aph.gov.au, which refuses our collectors (an Azure WAF "
    "block page); they are not worked around. A petition therefore appears here once it is "
    "presented to the House or tabled in the Senate, not while it is open.")

_NUM = re.compile(r"^(EN|PN)\d+$")
_PETNO = re.compile(r"\(Petition No\.?\s*((?:EN|PN)\d+)\)")
_FROM = re.compile(r"\bfrom\s+(?:more than\s+)?([\d,]+|[a-z-]+(?:\s[a-z-]+)?)\s+"
                   r"(?:citizens?|petitioners?|signator(?:y|ies)|people|residents?|electors?)", re.I)
_MORE = re.compile(r"\b(?:more than|over|almost|nearly)?\s*([\d,]{3,})\s+(?:signatures|signatories|"
                   r"citizens|petitioners|people)", re.I)
_BY = re.compile(r"^by\s+(Senator\s+[^()]+?)\s*\(", re.I)
_SKIP = re.compile(r"^(?:Principal Petitioner Information|To the Honourable|The petition of the "
                   r"undersigned shows:?|This petition of|Petitions? received\.?)\s*$", re.I)
_ASK = re.compile(r"(?:We therefore ask the House|Your petitioners (?:therefore )?(?:respectfully )?"
                  r"(?:request|ask)|We(?:,| the undersigned,)? (?:therefore )?(?:call on|ask|request))", re.I)
_MINISTER = re.compile(r"^from the\s+(.+)$", re.I)

WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
         "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13,
         "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
         "nineteen": 19, "twenty": 20}


def _text(el):
    return " ".join("".join(el.itertext()).replace("\xa0", " ").split())


def _paras(el):
    """(class, text) for every <p> under el, in order, empty ones dropped."""
    out = []
    for p in el.iter("p"):
        t = _text(p)
        if t:
            out.append(((p.get("class") or "").strip(), t))
    return out


def count(text):
    """Signatures from 'from 1,064 citizens', 'from four citizens', 'from 454
    petitioners', 'more than 10,500 signatures'; else None."""
    m = _FROM.search(text or "")
    if m:
        raw = m.group(1).lower()
        if raw[0].isdigit():
            return P.number(raw)
        return WORDS.get(raw)
    m = _MORE.search(text or "")
    return P.number(m.group(1)) if m else None


def _ask(paras):
    """The petition's request, verbatim: the paragraph that asks, else the
    first; a stub ("We therefore ask the House to:") runs on into the next."""
    if not paras:
        return ""
    i = next((n for n, t in enumerate(paras) if _ASK.search(t)), 0)
    text = paras[i]
    while len(text) < 80 and i + 1 < len(paras) and text.rstrip().endswith((":", " to")):
        i += 1
        text = text.rstrip() + " " + paras[i]
    return text


_CITES = re.compile(r"\b((?:EN|PN)\d{3,6})\b")
_DEAR = re.compile(r"^Dear\b", re.I)
RESPONSE_EXCERPT = 600


def _response(title, paras, date):
    """One ministerial response: its subject, the minister, the petition
    numbers its letter cites, and an excerpt of the letter (the government's
    own words, capped), or None when no minister is named."""
    normal = [t for c, t in paras if c != "HPS-SubDebate"]
    minister = next((_MINISTER.match(t).group(1) for t in normal if _MINISTER.match(t)), None)
    if not minister:
        return None
    body = [t for t in normal if not _DEAR.match(t) and not _MINISTER.match(t)
            and not t.lower().startswith(("yours sincerely", "kind regards", "yours faithfully"))]
    letter = " ".join(body)
    cites = sorted(set(_CITES.findall(title + " " + letter)))
    excerpt = P.one_line(letter)
    if len(excerpt) > RESPONSE_EXCERPT:
        excerpt = excerpt[:RESPONSE_EXCERPT - 1].rsplit(" ", 1)[0] + "…"
    return {"subject": title, "minister": P.one_line(minister), "cites": cites,
            "excerpt": excerpt or None, "date": date}


def _title(text):
    t = P.one_line(text)
    return t if len(t) <= TITLE_CAP else t[:TITLE_CAP - 1].rsplit(" ", 1)[0] + "…"


def _petitions_debate(root):
    for d in root.iter("debate"):
        if (d.findtext("debateinfo/title") or "").strip().upper() == "PETITIONS":
            yield d


def _sub_title(sub):
    return " ".join((sub.findtext("subdebateinfo/title") or "").split())


def _talker(sub):
    t = sub.find("speech/talk.start/talker")
    if t is None:
        return None, None
    name = " ".join((t.findtext("name") or "").split())     # 'McKenzie, Sen Bridget'
    return name, (t.findtext("name.id") or "").strip() or None


def _senator(meta):
    """'McKenzie, Sen Bridget' -> 'Senator Bridget McKenzie'."""
    m = re.match(r"^([^,]+),\s*(?:Sen(?:ator)?\.?\s+)?(?:the Hon\.?\s+)?(.+)$", meta or "")
    return "Senator {0} {1}".format(m.group(2).strip(), m.group(1).strip()) if m else meta


def parse(raw, chamber, date):
    """One day's official Hansard XML -> {"petitions": [entry], "responses":
    [{subject, minister}], "sitting": bool}. An empty or unreadable body is
    the caller's gap (origxml's non-sitting-day trap): this raises
    ValueError for it, never returns "no petitions"."""
    if not raw or not raw.strip():
        raise ValueError("empty origxml body (a day that did not sit, or not published yet)")
    root = ET.fromstring(raw)
    out = {"petitions": [], "responses": [], "sitting": True}
    seen = {}
    for d in _petitions_debate(root):
        # The House prints two PETITIONS debates on a Monday: "Presentation"
        # then the petitions, and "Responses" then the ministers' letters.
        mode = None
        for sub in d:
            if not sub.tag.startswith("subdebate"):
                continue
            title = _sub_title(sub)
            paras = _paras(sub)
            normal = [t for c, t in paras if c == "HPS-Normal"]
            small = [t for c, t in paras if c == "HPS-Small" and not _SKIP.match(t)]
            if chamber == "house":
                low = title.lower()
                if low in ("presentation", "responses", "statements"):
                    mode = low if low != "statements" else mode
                    continue
                if mode == "responses":
                    response = _response(title, paras, date)
                    if response:
                        out["responses"].append(response)
                    continue
                line = next((t for t in normal if "Petition No" in t or count(t)), "")
                cited = _PETNO.search(line)
                if _NUM.match(title) or (mode == "presentation" and cited):
                    # Titled with its number (12 October 2026) or with its
                    # subject (17 August 2026: "Nuclear Energy", the number
                    # in the "from ... (Petition No. EN7946)" line).
                    number = title if _NUM.match(title) else cited.group(1)
                    ask = _title(_ask(small)) or title
                    if not _NUM.match(title):
                        ask = _title("{0}: {1}".format(title, ask))
                    title = number
                    out["petitions"].append(P.entry(
                        SOURCE[chamber], title, ask, kind="petition",
                        summary=small[0] if small else None, text="\n".join(small) or None,
                        status="presented to the House {0}".format(date), opened=date,
                        signatures=count(line), body=CHAMBER_NAME[chamber],
                        author="Standing Committee on Petitions",
                        url=EPETITION.format(title) if title.startswith("EN") else OA_DAY[chamber].format(date)))
                continue
            # The Senate.
            if not title:
                continue
            spoken = sub.find("speech") is not None
            if spoken:
                said = " ".join(normal)
                said = re.sub(r"^.*?\(\d{1,2}:\d{2}\):\s*", "", said)
                if not re.search(r"\bpetition", said, re.I):
                    continue
                meta, phid = _talker(sub)
                author = _senator(meta)
                status = "tabled in the Senate {0}{1}".format(
                    date, ", by leave, as a non-conforming petition" if "non-conforming" in said.lower() else "")
                key = "{0}-{1}-tabled".format(date, _slug(title))
            else:
                if not small:
                    continue
                by = next((t for t in normal if t.lower().startswith("by ")), "")
                m = _BY.match(by)
                author = " ".join(m.group(1).split()) if m else None
                said = by
                status = "lodged with the Clerk and presented to the Senate {0}".format(date)
                key = "{0}-{1}".format(date, _slug(title))
            n = seen.get(key, 0)
            seen[key] = n + 1
            if n:
                key = "{0}-{1}".format(key, n + 1)
            text = "\n".join(small) if small else said
            out["petitions"].append(P.entry(
                SOURCE[chamber], key, title, kind="petition",
                summary=(_ask(small) if small else said) or None, text=text or None,
                status=status, opened=date, signatures=count(said), body=CHAMBER_NAME[chamber],
                author=author, url=OA_DAY[chamber].format(date)))
    return out


def _slug(text):
    return re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")[:60] or "petition"


def has_petitions(scraped_raw):
    """Whether a scrapedxml day file (the parse the divisions read) has a
    PETITIONS heading: the House's lists only the chair's opening line, but
    the heading is there, so the official XML is fetched only for those days."""
    if not scraped_raw:
        return True
    try:
        root = ET.fromstring(scraped_raw)
    except ET.ParseError:
        return True
    return any(el.tag == "major-heading" and _text(el).upper() == "PETITIONS" for el in root)
