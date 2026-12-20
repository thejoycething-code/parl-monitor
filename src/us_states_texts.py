"""What a state roll call was ON: the bill's own words, its digest, and the
amendment the motion names (20 December 2026).

WHY. On 20 December 2026 the free session judge had answered UNCLEAR for
5,657 state roll calls on our ground (src/vote_verdicts.py, cc 'uss'). It
was shown the bill's title and the motion and nothing else, so "Shall
amendment H-1027 be adopted?", "Adopt amendment L.003", "Do pass as
amended" and "Shall the bill pass?" on a bill titled "The parent and child
relationship" could not be read. Open States' bulk files list every printed
version of a bill, each amendment some states print as a document of its
own, and the digests, analyses and summaries the legislatures write; the
store kept none of them. tools/us_states.py now keeps their links
(uss_documents); this module chooses, for one vote, which of them the judge
needs, and pulls the plain-English part out of each.

THE AMENDMENT is linked ONLY by the identifier the motion prints and the
state prints on the document (AMEND_RULES): never from a title, never from
a sponsor's name alone. A key that names more than one document is settled
by the document's date when exactly one carries the vote's date; otherwise
it is not linked (src/amendtext.py: a link that is not unique is a gap).
States whose floor amendments are numbered by order on the day (Tennessee's
"AMENDMENT # 2 BY MITCHELL") or printed only in the Journal (South
Carolina's "Amendment 38") have no rule here yet: their votes get the bill's
own words only.

THE BILL. The state's own digest, analysis or summary dated on or before the
vote when the bulk file lists one (DIGEST_NOTES), else the printed version
current on the vote's date (the latest dated on or before it; undated
versions in the file's order). From its text, the plain-English part:
California's Legislative Counsel's Digest, Iowa's Explanation, a synopsis,
statement of purpose or summary, Hawaii's "The purpose of this Act is", in
that order (summary_of); failing all, the text from the enacting clause.
"""

from __future__ import annotations

import datetime
import html as htmlmod
import io
import re
import subprocess

# Link preference for one document: a page we can read, then a PDF.
MEDIA_RANK = {"text/html": 0, "application/pdf": 1}

# Which documents are the state's own explanation of a bill (by note).
# Fiscal notes are left out (they say what it costs, not what it does),
# except Maryland's "Fiscal and Policy Note", which opens with a summary.
DIGEST_NOTES = re.compile(
    r"(?i)\bdigest\b|\bsummary\b|floor analys|fact sheet|supplemental note|bill analysis"
    r"|fiscal and policy note|\banalysis\b")
NOT_DIGEST = re.compile(r"(?i)^(?:fiscal note|fiscal memo|acts chapter|governor)|transmittal|vote")

# A version that is not the bill's text (an amendment, a fiscal note, a letter).
NOT_TEXT = re.compile(r"(?i)\bamend(?:ment|ments)?\b(?! *(?:engrossed|reprint))|fiscal|letter|governor|veto|"
                      r"comparison|transmittal|\.docx?$")


# --- the amendment the motion names -----------------------------------------------------
#
# Per state: (motion pattern, note pattern, key). Both patterns' groups make
# the same key; `chamber` rules say whose amendment a motion is about.

def _ia(m):
    return "{0}-{1}".format(m.group(1).upper(), m.group(2))


def _co(m):
    return "{0}.{1}".format(m.group(1).upper(), m.group(2))


def _one(m):
    return m.group(1).upper()


def _la(m):
    return "#" + m.group(1)


AMEND_RULES = {
    # Iowa: "Shall amendment H-1027 be adopted?" / "Amendment H-1027".
    "ia": (re.compile(r"\b([HS])-(\d{4,5})\b"), re.compile(r"^\s*amendment\s+([HS])-(\d{4,5})\b", re.I), _ia),
    # Colorado: "Adopt amendment L.003 (Attachment F)" / "Amendment L.003",
    # numbered afresh in each committee: the date settles which.
    "co": (re.compile(r"\b([LJ])\.(\d{3})\b"), re.compile(r"^\s*amendment\s+([LJ])\.(\d{3})\b", re.I), _co),
    # Wyoming: "SF0099H3001: Amendment failed" / "Amendment SF0099H3001 (3rd reading) ...".
    # A divided amendment's parts carry a suffix (SF0097H3001.01), a part of its own.
    "wy": (re.compile(r"\b([HS][BFJ]\d{4}[A-Z]{1,3}\d{3,4}(?:\.\d{2})?)(?![\d.])"),
           re.compile(r"^\s*amendment\s+([HS][BFJ]\d{4}[A-Z]{1,3}\d{3,4}(?:\.\d{2})?)(?![\d.])", re.I), _one),
    # Louisiana: "AMENDMENT # 2260 BY MORRELL" / "House Floor Amendment, #2260, Morrell".
    "la": (re.compile(r"\bAMENDMENT\s*#\s*(\d{3,5})\b", re.I), re.compile(r"\bamendment,\s*#(\d{3,5})\b", re.I), _la),
}

# Illinois: "Do Pass, Amendment 1" in a House committee is House Amendment
# 001; "Concurrence, Amendment 2" in the House is the SENATE's amendment 2.
IL_MOTION = re.compile(r"\bamendments?\s+(?:no\.?\s*)?(\d{1,3})\b", re.I)
IL_NOTE = re.compile(r"^\s*(house|senate)\s+(?:floor\s+|committee\s+)?amendment\s+(?:no\.?\s*)?(\d{1,3})\b", re.I)
CHAMBER_WORD = {"lower": "HOUSE", "upper": "SENATE"}
OTHER_WORD = {"lower": "SENATE", "upper": "HOUSE"}


def amendment_keys(state, motion, chamber=None):
    """The amendment identifiers a motion prints, as keys ([] = none read)."""
    motion = motion or ""
    if state == "il":
        out = []
        for m in IL_MOTION.finditer(motion):
            whose = OTHER_WORD if re.search(r"(?i)\bconcur", motion) else CHAMBER_WORD
            if chamber in whose:
                out.append("{0} {1}".format(whose[chamber], int(m.group(1))))
        return list(dict.fromkeys(out))
    rule = AMEND_RULES.get(state)
    if not rule:
        return []
    return list(dict.fromkeys(rule[2](m) for m in rule[0].finditer(motion)))


def note_key(state, note):
    """The amendment identifier a document's note prints, or None."""
    note = note or ""
    if state == "il":
        m = IL_NOTE.search(note)
        return "{0} {1}".format(m.group(1).upper(), int(m.group(2))) if m else None
    rule = AMEND_RULES.get(state)
    if not rule:
        return None
    m = rule[1].search(note)
    return rule[2](m) if m else None


def link_amendments(state, motion, chamber, vote_date, docs):
    """([(key, doc)], [keys not linked]) for the amendments a motion names,
    by the state's own identifiers only. A key naming several documents is
    settled by the one dated on the vote's day, else left unlinked."""
    keys = amendment_keys(state, motion, chamber)
    linked, missing = [], []
    for k in keys:
        hits = [d for d in docs if note_key(state, d.get("note")) == k]
        if len(hits) > 1:
            same_day = [d for d in hits if (d.get("date") or "")[:10] == (vote_date or "")[:10]]
            hits = same_day if len(same_day) == 1 else []
        if len(hits) == 1:
            linked.append((k, hits[0]))
        else:
            missing.append(k)
    return linked, missing


# Tennessee: floor motions name an amendment by its order on the bill and its
# sponsor ("MOTION TO ADOPT AMENDMENT # 2 BY BULSO"); the bulk file lists the
# printed amendments only by their filing number (HA0312). The printed page's
# own header says which it is ("Amendment No. 2 to HB0533 / Bulso"), and a
# committee's amendment carries the committee's name above it. So: read the
# headers, and link only one floor amendment of that number and sponsor.
TN_MOTION = re.compile(r"\bAMENDMENT\s*#\s*(\d{1,3})\s+BY\s+([A-Z][A-Za-z'\-]+)", re.I)
TN_NOTE = re.compile(r"^\s*amendment\s+([HS])A\d{3,5}\b", re.I)
TN_HEADER = re.compile(r"^(?:(.+?)\n)?\s*Amendment No\.\s*(\d{1,3})\s+to\s+([HS])B0*(\d+)\s*\n\s*([^\n]+?)\s*\n",
                       re.I)
TN_PREFIX = {"lower": "H", "upper": "S"}


def tn_motion_keys(motion):
    """[(number, surname)] for the floor amendments a Tennessee motion names."""
    return list(dict.fromkeys((int(m.group(1)), m.group(2).upper()) for m in TN_MOTION.finditer(motion or "")))


def tn_candidates(docs, chamber=None):
    """The bill's printed amendments of the vote's chamber (both when unknown)."""
    want = TN_PREFIX.get(chamber)
    out = []
    for d in docs:
        m = TN_NOTE.search(d.get("note") or "")
        if m and (want is None or m.group(1).upper() == want):
            out.append(d)
    return out


def tn_header(text):
    """(number, sponsor surname, committee or None) from a printed amendment's
    first lines, or None when it doesn't read as one."""
    m = TN_HEADER.search((text or "").lstrip()[:400])
    if not m:
        return None
    committee = (m.group(1) or "").strip() or None
    sponsor = m.group(5).split()[0].upper() if m.group(5).split() else ""
    return int(m.group(2)), sponsor, committee


def tn_body(text):
    """A printed amendment from its instructions on ("by deleting ..."), the
    header and signature block dropped; the whole text when none is found."""
    m = re.search(r"(?im)^\s*by\s", text or "")
    return text[m.start():].lstrip() if m and m.start() < 600 else (text or "")


def tn_match(key, headers):
    """The one floor amendment (doc) matching key=(number, surname) among
    [(doc, header)], or None when none or several do."""
    num, surname = key
    hits = [d for d, h in headers if h and h[0] == num and h[1] == surname and not h[2]]
    return hits[0] if len(hits) == 1 else None


# South Carolina: the House prints a roll call's motion as "Table Amendment 5";
# the amendment's words are only in that day's House Journal ("Rep. X proposed
# the following Amendment No. 5 to H. 4760 (...), which was tabled: Amend the
# bill, ..."). Linked by the bill and the number on the vote's own day only.
SC_MOTION = re.compile(r"\bamendment\s+(\d{1,4})\b", re.I)


def sc_motion_amendment(motion):
    """The amendment number a South Carolina House motion names, or None."""
    m = SC_MOTION.search(motion or "")
    return int(m.group(1)) if m else None


def sc_journal_url(chamber, vote_date):
    """That day's House (or Senate) Journal page."""
    y = int(vote_date[:4])
    start = y if y % 2 else y - 1
    return "https://www.scstatehouse.gov/sess{0}_{1}-{2}/{3}j{4:02d}/{5}.htm".format(
        (start - 1999) // 2 + 113, start, start + 1, "h" if chamber == "lower" else "s", y % 100,
        vote_date[:10].replace("-", ""))


def sc_amendment_text(journal_html, bill_identifier, number):
    """The words of Amendment No. `number` to the bill as that day's Journal
    prints them, or None when it prints none or two different ones."""
    t = " ".join(htmlmod.unescape(re.sub(r"<[^>]+>", " ", journal_html or "")).split())
    m = re.match(r"([HS])\s*\.?\s*(\d+)", (bill_identifier or "").strip(), re.I)
    if not m:
        return None
    head = re.compile(r"following Amendment No\.\s*{0}\s+to\s+{1}\.\s*{2}\b".format(
        int(number), m.group(1).upper(), int(m.group(2))), re.I)
    found = []
    for h in head.finditer(t):
        rest = t[h.end():h.end() + 20000]
        start = rest.find("Amend the ")
        if start < 0 or start > 400:
            continue
        body = rest[start:]
        end = re.search(r"Amend title to conform\.|Renumber sections to conform\.(?! Amend title)", body)
        body = body[:end.end()] if end else body[:3000]
        found.append(body.strip())
    found = list(dict.fromkeys(found))
    return found[0] if len(found) == 1 else None


# --- the bill's own words ------------------------------------------------------------------

def _dated_on_or_before(docs, vote_date):
    """The documents usable for a vote on `vote_date`: dated on or before it,
    or undated; [] when every dated one is later and none is undated."""
    day = (vote_date or "")[:10]
    return [d for d in docs if not d.get("date") or not day or d["date"][:10] <= day]


def _latest(docs):
    """The latest of `docs`: by date where dated, else the bulk file's order."""
    return max(docs, key=lambda d: ((d.get("date") or "")[:10], d.get("ord") or 0)) if docs else None


def choose_digest(docs, vote_date):
    """The state's own digest, analysis or summary for the vote, or None."""
    cands = [d for d in docs if d.get("kind") == "document" and d.get("url")
             and DIGEST_NOTES.search(d.get("note") or "") and not NOT_DIGEST.search(d.get("note") or "")]
    return _latest(_dated_on_or_before(cands, vote_date))


def choose_version(docs, vote_date):
    """The printed text of the bill current on the vote's date, or None."""
    cands = [d for d in docs if d.get("kind") == "version" and d.get("url")
             and not NOT_TEXT.search(d.get("note") or "") and not NOT_TEXT.search(d.get("url") or "")]
    usable = _dated_on_or_before(cands, vote_date)
    return _latest(usable or cands)


# --- the plain-English part of a text ---------------------------------------------------------

# Each marker: (start, end or None, where). "front": only in the text's
# opening (FRONT_CHARS), where a summary is printed, so a statute's own
# "PURPOSE" or "SUMMARY" heading quoted in the bill does not count; "last":
# the last one (Iowa's Explanation closes the bill); "any": anywhere.
FRONT_CHARS = 8000
MARKERS = (
    # California: the Legislative Counsel's Digest, up to the bill's own words.
    (re.compile(r"LEGISLATIVE COUNSEL[’'`]?S\s+DIGEST", re.I),
     re.compile(r"Digest Key|The people of the State of California do enact", re.I), "any"),
    # Iowa: the Explanation at the end of the bill.
    (re.compile(r"\bEXPLANATION\b(?:\s*The inclusion of this explanation does not constitute agreement with\s*"
                r"the explanation[’'`]?s substance by the members of the general assembly\.?)?"), None, "last"),
    # Colorado's "Bill Summary", New Jersey's synopsis and statement, the rest.
    (re.compile(r"\bBill Summary\b", re.I), re.compile(r"\bBe it enacted\b", re.I), "front"),
    (re.compile(r"\bSYNOPSIS\b", re.I), None, "front"),
    (re.compile(r"\bSTATEMENT OF (?:PURPOSE|INTENT)\b", re.I), None, "any"),
    (re.compile(r"\bSUMMARY\b"), None, "front"),
    (re.compile(r"\bDIGEST\b"), None, "front"),
    # Hawaii and many others: "The purpose of this Act is ..."
    (re.compile(r"(?=\bThe purpose of this (?:Act|part|bill|chapter|measure) is\b)", re.I), None, "any"),
)
ENACT = re.compile(r"(?i)\bbe it enacted\b[^.:]*[.:]?")
LINE_NUMBER = re.compile(r"(?m)^[ \t]*\d{1,2}(?:[ \t]+|$)")


def find_summary(text, chars=1500):
    """(excerpt, True) for the plain-English part of a bill text, digest or
    amendment (the first marker found, MARKERS); (the text from the enacting
    clause, else from the start, False) when there is none. Printed line
    numbers are dropped and whitespace collapsed."""
    t = " ".join(LINE_NUMBER.sub(" ", text or "").split())
    for start, end, where in MARKERS:
        if where == "last":
            ms = list(start.finditer(t))
            m = ms[-1] if ms else None
        else:
            m = start.search(t, 0, FRONT_CHARS) if where == "front" else start.search(t)
        if m is None:
            continue
        body = t[m.end():]
        if end is not None:
            e = end.search(body)
            body = body[:e.start()] if e else body
        body = body.strip(" :.-–—")
        if len(body) >= 60:
            return body[:chars], True
    m = ENACT.search(t)
    if m and len(t) - m.end() > 60:
        return t[m.end():].strip()[:chars], False
    return t[:chars], False


def summary_of(text, chars=1500):
    return find_summary(text, chars)[0]


def other_versions(docs, chosen, n=2):
    """Up to n more printed versions to look in for a summary when the one
    current on the vote's date prints none: the first printing (summaries are
    written for it), then the latest."""
    cands = [d for d in docs if d.get("kind") == "version" and d.get("url") and d is not chosen
             and d.get("url") != (chosen or {}).get("url")
             and not NOT_TEXT.search(d.get("note") or "") and not NOT_TEXT.search(d.get("url") or "")]
    cands.sort(key=lambda d: d.get("ord") or 0)
    out = cands[:1] + list(reversed(cands[1:]))
    return out[:n]


def page_text(markup):
    s = re.sub(r"(?is)<(script|style|head)\b.*?</\1>", " ", markup or "")
    s = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</tr>|</h\d>", "\n", s)
    return htmlmod.unescape(re.sub(r"<[^>]+>", " ", s)).replace("\xa0", " ")


def pdf_text(raw, run=subprocess.run):
    """A PDF's text: pdftotext where installed (fast, keeps reading order),
    else pypdf."""
    try:
        got = run(["pdftotext", "-q", "-enc", "UTF-8", "-", "-"], input=raw, capture_output=True, timeout=120)
        if got.returncode == 0 and got.stdout.strip():
            return got.stdout.decode("utf-8", "replace")
    except (OSError, subprocess.SubprocessError):
        pass
    import logging
    import pypdf
    logging.getLogger("pypdf").setLevel(logging.CRITICAL)
    reader = pypdf.PdfReader(io.BytesIO(raw))
    return "\n".join(p.extract_text() or "" for p in reader.pages)


def document_text(raw, url="", media_type=""):
    """The text of a fetched document: a PDF, an HTML page, or plain text.
    Raises ValueError for a format it cannot read (a Word file)."""
    raw = raw or b""
    if raw[:5] == b"%PDF-":
        return pdf_text(raw)
    if raw[:2] == b"PK":
        raise ValueError("a Word or zip file, not read")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        # Word's "Save as HTML" (Hawaii's bills) is windows-1252.
        text = raw.decode("cp1252", "replace")
    if re.search(r"(?i)<html|<body|<p\b|<div\b|<pre\b", text[:5000]):
        return page_text(text)
    return text


def today():
    return datetime.date.today().isoformat()
