"""Divisions beyond New South Wales: parsers for the official records that
list each division with every member's vote, on hosts that answer our
honest user agent (13 October 2026, branch au-divisions-alt;
docs/australia-states-scope.md, "Divisions: the alternative routes").

Pure functions, no network, no store: tools/au_states.py fetches and stores.

  * Victoria: the Legislative Assembly's Votes and Proceedings and the
    Legislative Council's Minutes of the Proceedings, as Word files from
    www.parliament.vic.gov.au (the House documents database's own listing,
    /api/search/house-papers/<id>, the JSON the page itself loads). Each
    division names every member: "Ayes 31" then "Brad Battin; Jade
    Benham; ...".
  * South Australia: the House of Assembly's Votes and Proceedings and the
    Legislative Council's Minutes, PDFs in the Parliament's document library
    (dynamic-content-api.parliament.sa.gov.au, the backend of the library
    the Parliament's own pages embed). The Assembly prints Ayes and Noes in
    two columns side by side; the Council one name per line.
  * Tasmania: the daily Hansard of each House as a Word file, from the
    Parliament's own search engine (search.parliament.tas.gov.au); each
    division is a table, Ayes in the left column and Noes in the right.
  * The ACT: the daily Hansard PDF from www.hansard.act.gov.au (the
    Assembly's Hansard site, which answers us although
    www.parliament.act.gov.au challenges). Names are laid out in columns,
    so the pages with a division are read with their x positions.
  * Queensland (13 October 2026, branch access-routes): the weekly Record
    of Proceedings (Hansard) PDF from documents.parliament.qld.gov.au, the
    Parliament's document host, which serves its files to our user agent
    (robots.txt 404: no rules) although www.parliament.qld.gov.au answers
    an Azure WAF 403. "Division: Question put—That ..." then "AYES, 51:"
    and the names by party ("LNP, 51—Baillie, Barounis, ..."), "NOES",
    "Pair: Marr, Whiting." and "Resolved in the affirmative.".

Every parser returns a list of divisions:

    {"heading", "question", "result", "ayes", "noes", "pairs",
     "votes": [(name, 'aye' | 'no' | 'pair', teller)]}

Names are kept as printed (the records carry no member IDs); the store
keys a member '<state>:name:<the name folded>'.
"""

from __future__ import annotations

import html
import io
import os
import itertools
import re
import shutil
import subprocess
import tempfile
import zipfile

# --- shared helpers ---------------------------------------------------------

TELLER = re.compile(r"\s*\(\s*Teller\s*\)\s*", re.I)
MONTHS = {m: i + 1 for i, m in enumerate(
    ("january", "february", "march", "april", "may", "june", "july", "august", "september",
     "october", "november", "december"))}


def clean_name(name):
    """('Mr Telfer', True) from 'Mr Telfer (Teller)'; None for a non-name."""
    name = (name or "").replace("\xa0", " ").replace("‑", "-")
    teller = bool(TELLER.search(name))
    name = TELLER.sub(" ", name)
    name = re.sub(r"\s+", " ", name).strip(" .;,*")
    name = re.sub(r"^The\s+(?=Hon\b)", "", name)
    if not name or len(name) > 60 or not re.search(r"[A-Za-z]{2}", name):
        return None
    return name, teller


def name_key(name):
    """The folded name a member is keyed by: lower case, initials' dots and
    honorific dots dropped ('Hon. D.G.E. Hood' -> 'hon-d-g-e-hood')."""
    return re.sub(r"[^a-z0-9]+", "-", (name or "").lower()).strip("-")[:80]


def iso_dmy_words(text):
    """'Thursday 17 September 2026' or '27.11.2025' -> ISO date, else None."""
    m = re.search(r"(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})", text or "")
    if m and m.group(2).lower() in MONTHS:
        return "{0}-{1:02d}-{2:02d}".format(int(m.group(3)), MONTHS[m.group(2).lower()],
                                            int(m.group(1)))
    m = re.search(r"(\d{1,2})\.(\d{1,2})\.(\d{4})", text or "")
    if m:
        return "{0}-{1:02d}-{2:02d}".format(int(m.group(3)), int(m.group(2)), int(m.group(1)))
    return None


def tidy_caps(text):
    """A heading printed in capitals, in title case ('HEALTH (ABORTION) BILL
    2026' -> 'Health (Abortion) Bill 2026'); anything else as it is."""
    text = re.sub(r"\s+", " ", (text or "")).strip(" —–-")
    letters = re.findall(r"[A-Za-z]", text)
    if letters and sum(c.isupper() for c in letters) >= 0.8 * len(letters) and re.search(r"[A-Z]{3}", text):
        small = {"and", "of", "the", "for", "in", "on", "to", "or", "a", "an", "by", "with"}
        words = []
        for i, w in enumerate(text.lower().split(" ")):
            words.append(w if (i and w in small) else w[:1].upper() + w[1:])
        text = " ".join(words)
        text = re.sub(r"(\(|-|’|')([a-z])", lambda m: m.group(1) + (
            m.group(2) if m.group(1) in "’'" else m.group(2).upper()), text)
        text = re.sub(r"\bNo\.", "No.", text)
    return text


def outcome_from_result(result):
    low = (result or "").lower()
    if "negatived" in low or "defeated" in low or "negative" in low:
        return "negatived"
    if "agreed" in low or "affirmative" in low or "passed" in low:
        return "agreed"
    return None


# --- Word files -------------------------------------------------------------

_RUN_TOKEN = re.compile(r"<w:t(?:\s[^>]*)?>([^<]*)</w:t>|<w:(tab|br|cr|noBreakHyphen|softHyphen)\b[^>]*/>")
# A self-closing '<w:p .../>' must not open a match that runs to the next
# paragraph's end (it would swallow a table between them).
_PARA = r"<w:p(?:\s[^>]*)?/>|<w:p(?:\s[^>]*)?>.*?</w:p>"
_BODY_ITEM = re.compile(r"<w:tbl>.*?</w:tbl>|" + _PARA, re.S)


def _para_text(xml):
    out = []
    for m in _RUN_TOKEN.finditer(xml):
        if m.group(1) is not None:
            out.append(m.group(1))
        elif m.group(2) == "noBreakHyphen":
            out.append("-")
        elif m.group(2) in ("tab", "br", "cr"):
            out.append(" ")
    return re.sub(r"[ \t]+", " ", html.unescape("".join(out))).strip()


def docx_body(raw):
    """The document's body in order: [('p', text) | ('tbl', [[cell text]])]."""
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        xml = z.read("word/document.xml").decode("utf-8", "replace")
    out = []
    for m in _BODY_ITEM.finditer(xml):
        chunk = m.group(0)
        if chunk.startswith("<w:tbl>"):
            rows = []
            for tr in re.findall(r"<w:tr[ >].*?</w:tr>", chunk, re.S):
                rows.append([" ".join(_para_text(p) for p in re.findall(_PARA, tc, re.S)).strip()
                             for tc in re.findall(r"<w:tc>.*?</w:tc>", tr, re.S)])
            out.append(("tbl", rows))
        else:
            out.append(("p", _para_text(chunk)))
    return out


def docx_paragraphs(raw):
    """Every paragraph's text, tables flattened cell by cell."""
    out = []
    for kind, val in docx_body(raw):
        if kind == "p":
            out.append(val)
        else:
            for row in val:
                out.extend(row)
    return out


OLE_MAGIC = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"


class NoReader(Exception):
    """The file's format needs a converter this machine lacks."""


def doc_paragraphs(raw, textutil=None):
    """An old binary Word .doc as paragraphs, through macOS textutil (the
    Mini has it; Linux does not, which raises NoReader). Table cells come
    out tab-separated, so each cell is its own paragraph, as in .docx."""
    tool = textutil or shutil.which("textutil")
    if not tool:
        raise NoReader("an old Word .doc needs textutil (macOS)")
    with tempfile.TemporaryDirectory() as d:
        src = os.path.join(d, "in.doc")
        with open(src, "wb") as f:
            f.write(raw)
        out = subprocess.run([tool, "-convert", "txt", "-stdout", src], capture_output=True,
                             timeout=120, check=True).stdout.decode("utf-8", "replace")
    # U+2028 joins two table cells on one line ('Mrs Peulich<LS>Ms Pulford');
    # a tab only indents or follows an item number ('13<TAB>CASINO ... BILL').
    lines = out.replace("\r", "\n").replace("\u2028", "\n").replace("\f", "\n").split("\n")
    return [re.sub(r"[ \t]+", " ", x).strip() for x in lines if x.strip()]


def vic_paragraphs(raw, textutil=None):
    """Victoria's records: .docx since 2016, binary .doc before."""
    if raw[:8] == OLE_MAGIC:
        return doc_paragraphs(raw, textutil)
    return docx_paragraphs(raw)


# --- Victoria: Votes and Proceedings, Minutes of the Proceedings ------------

VIC_DIVIDED = re.compile(r"^The (House|Council|Committee|Assembly) divided\b")
VIC_TALLY = re.compile(r"^(AYES|Ayes|NOES|Noes|PAIRS|Pairs),?\s*(\d+)?\s*$")
# The 2010-2014 Minutes print both counts on one line over a two-column table
# that reads as one list: 'AYES, 36 NOES, 3', the ayes' names, then the noes'.
VIC_BOTH = re.compile(r"^AYES,?\s*(\d+)\s+NOES,?\s*(\d+)\s*$", re.I)
VIC_ITEM = re.compile(r"^(\d{1,3})\s*([A-Z0-9‘’'(][A-Z0-9 ,’'‘()\-–&:/.]{3,250}?)\s+[—–]\s")
VIC_RESULT = re.compile(r"^(Question|Motion|Amendments?|Bill|Clause|Original question)\b[^.]{0,80}?"
                        r"\b(agreed to|defeated|negatived|resolved in the (?:affirmative|negative))", re.I)
VIC_QUESTION = re.compile(r"[Qq]uestion\s*[—–-]?\s*(That\b.+?)\s*[—–]\s*(?:after debate,\s*)?put\b")
# A result line that names no member ('Reasoned amendment agreed to.', the
# 2017 Council) ends a list too, as does a teller mark broken onto its own
# line ('Mr Young. (' then 'Teller)').
VIC_RESULT_ANY = re.compile(r"\b(agreed to|defeated|negatived|resolved in the (?:affirmative|negative))\.?\s*$", re.I)
# The 2016 Council runs the result on after the noes' tellers in one
# paragraph: '... Mr Young. (Tellers: Mr Melhem and Mr Ramsay) Question
# negatived.' The names before it are still the list.
VIC_RESULT_TAIL = re.compile(r"(?:(?<=[.)])|^)\s*((?:Question|Motion|(?:Reasoned )?[Aa]mendments?|Bill|Clause|Original question)"
                             r"\b[^.]{0,80}?\b(?:agreed to|defeated|negatived|resolved in the (?:affirmative|negative))\.?)\s*$")
VIC_TELLER_BIT = re.compile(r"^\(?\s*Tellers?\s*\)?\.?$", re.I)
VIC_MOVED = re.compile(r"\bmoved,?\s*(?:by leave,\s*)?(That\b.+)")
VIC_RESUMED = re.compile(r"\bon (?:the )?question,?\s*(?:—\s*)?(That\b.+?)(?:;|$)")


VIC_ELECTORATE = re.compile(r"^[A-Z][A-Za-z\u2019'-]+(?: [A-Z][A-Za-z\u2019'-]+){0,3}$")


VIC_TITLE_INSIDE = re.compile(r"(?<=[a-z\u2019'])\s+(?=(?:Mrs|Mr|Ms|Miss|Dr)\s+[A-Z])")
# 'Tellers: Dr Ratnam and the Clerk' (a one-member side, Council 2019).
VIC_NOT_NAME = re.compile(r"\bClerk\b")


def _vic_names(text):
    out = []
    # '(Recorded by Clerks-at-the-Table, ...)' trails the Council's lists; an
    # electorate tells two members of one name apart ('Mr Smith (Kew)',
    # 'Mr Smith (Warrandyte)') and stays with the name.
    text = re.sub(r"\((?!\s*Teller)([^)]*)\)",
                  lambda m: ("(" + re.sub(r"\s+", " ", m.group(1)).strip() + ")")
                  if VIC_ELECTORATE.match(re.sub(r"\s+", " ", m.group(1)).strip()) else " ",
                  (text or "").replace("\xa0", " "))
    # A free vote names its tellers after the list: '... Jess Wilson.
    # Tellers: Bronwyn Halfpenny; Michaela Settle.'
    parts = re.split(r"\.?\s*Tellers?\s*:\s*", text, maxsplit=1)
    for k, chunk in enumerate(parts):
        # '(Tellers: Mr Ramsay and Ms Springle)' in the 2015 Minutes.
        chunk = chunk.strip(" ()") if k == 1 else chunk.lstrip(" (")
        for part in re.split(r"[;,]|\s+and\s+" if k == 1 else r"[;,]", chunk):
            # A semicolon left out: 'Mr Bourman Ms Crozier' (Council, 19 June 2018).
            for bit in VIC_TITLE_INSIDE.split(part):
                if VIC_NOT_NAME.search(bit):
                    continue
                got = clean_name(bit.strip().rstrip("( ."))
                if got:
                    out.append((got[0], got[1] or k == 1))
    return out


def parse_vic(paragraphs):
    """Divisions from a Victorian Votes and Proceedings or Minutes."""
    paras = [p for p in paragraphs]
    out = []
    last_end = 0
    for i, p in enumerate(paras):
        if not VIC_DIVIDED.match(p):
            continue
        d = {"heading": None, "question": None, "result": None, "ayes": None, "noes": None,
             "pairs": 0, "votes": []}
        side, j, both = None, i + 1, None
        while j < len(paras) and j < i + 200:
            q = paras[j].strip()
            j += 1
            # '(Recorded by ...)', and '[There being one member on the side of
            # the Ayes, ... the Clerk act as a second teller ...]' (2019).
            if not q or (q.startswith("(") and q.endswith(")") and "Teller" not in q) or q.startswith("["):
                continue
            b = VIC_BOTH.match(q)
            if b and not d["votes"]:
                both, side = (int(b.group(1)), int(b.group(2))), "both"
                d["ayes"], d["noes"] = both
                continue
            t = VIC_TALLY.match(q)
            if t:
                side = {"a": "aye", "n": "no", "p": "pair"}[t.group(1)[0].lower()]
                if t.group(2) and side in ("aye", "no"):
                    d["ayes" if side == "aye" else "noes"] = int(t.group(2))
                continue
            if VIC_TELLER_BIT.match(q):
                continue
            tail = VIC_RESULT_TAIL.search(q) if side and not VIC_RESULT.match(q) else None
            if tail and tail.start(1) > 0:
                d["result"] = tail.group(1)
                q = q[:tail.start(1)].strip()
                tail = True
            else:
                tail = None
            if not tail and (VIC_RESULT.match(q) or VIC_ITEM.match(q) or VIC_DIVIDED.match(q)
                    or (side and VIC_RESULT_ANY.search(q))
                    # 'The Speaker announced that, as ... she casts her vote
                    # with the ayes.' (2014, a tied House): no name starts so.
                    or (side and re.match(r"The (?:Speaker|Deputy Speaker|Chair|Acting Speaker|President)\b", q))):
                if VIC_RESULT.match(q) or VIC_RESULT_ANY.search(q):
                    d["result"] = q
                break
            if side:
                for name, teller in _vic_names(q):
                    same = [k for k, v in enumerate(d["votes"]) if v[0] == name and v[1] == side]
                    if teller and same:  # a teller also printed in the list
                        d["votes"][same[0]] = (name, side, True)
                    else:
                        d["votes"].append((name, side, teller))
            if tail:
                break
        if both:
            if len(d["votes"]) == sum(both):
                d["votes"] = [(n, "aye" if k < both[0] else "no", t)
                              for k, (n, _, t) in enumerate(d["votes"])]
            else:  # the list does not split by the counts: keep the counts only
                d["votes"] = []
        # A list printed with members on both sides (the Council of 16 August
        # 2016 names 15 members as both ayes and noes): keep the counts only.
        sides = {}
        for n, v, _t in d["votes"]:
            if v in ("aye", "no"):
                sides.setdefault(n, set()).add(v)
        if sum(1 for x in sides.values() if len(x) == 2) >= 3:
            d["votes"] = []
        n_pair = sum(1 for v in d["votes"] if v[1] == "pair")
        d["pairs"] = n_pair // 2
        if d["ayes"] is None:
            d["ayes"] = sum(1 for v in d["votes"] if v[1] == "aye")
        if d["noes"] is None:
            d["noes"] = sum(1 for v in d["votes"] if v[1] == "no")
        # The question and the item heading, looking back.
        back = paras[last_end:i]
        for b in reversed(back):
            m = VIC_QUESTION.search(b)
            if m:
                d["question"] = m.group(1).strip()
                break
            if VIC_ITEM.match(b):
                break
        if not d["question"]:
            for b in reversed(back):
                m = VIC_MOVED.search(b) or VIC_RESUMED.search(b)
                if m:
                    d["question"] = m.group(1).strip()[:400]
                    break
                if VIC_ITEM.match(b):
                    break
        for b in reversed(paras[:i]):
            m = VIC_ITEM.match(b)
            if m:
                d["heading"] = tidy_caps(m.group(2))
                break
        last_end = j
        out.append(d)
    return out


# --- South Australia: Votes and Proceedings, Minutes (PDF text) ------------

SA_DIVIDED = re.compile(r"\b(House|Council|Committee) divided\b")
SA_BOTH = re.compile(r"Ayes,?\s*(\d+)\s+Noes,?\s*(\d+)")
SA_AYES = re.compile(r"^Ayes,?\s*(\d+)\s*$")
SA_NOES = re.compile(r"^Noes,?\s*(\d+)\s*$")
SA_PAIRS = re.compile(r"^Pairs?,?\s*(\d+)?\s*$")
SA_RESULT = re.compile(r"So it (?:was resolved in the (?:affirmative|negative)|passed in the "
                       r"(?:affirmative|negative))|resolved in the (?:affirmative|negative)", re.I)
# 'Hon.' (from about 2014) or 'Hon' with no full stop (before: 'Hon I F Evans').
# 'Mr. Brown' with a full stop (2022).
SA_HONORIFIC = r"(?:The Hon\.?|Hon\.?|Mr\.?|Mrs\.?|Ms\.?|Dr\.?|Miss|Mx|Prof\.?)"
SA_NAME_START = re.compile(r"^" + SA_HONORIFIC + r"\s|^[A-Z]\s[A-Z][a-z’']")
# Two names on one line: split before an honorific, or before 'S Andrews'
# (a member printed with an initial and no title) after a surname.
# 'Hon. Dr S E Close' (2022) is one name: no split between 'Hon.' and a title,
# nor 'Mr G Brock' (2010) between a title and an initial.
SA_SPLIT = re.compile(r"(?<!Hon\.)(?<!Hon)\s+(?=(?:The Hon\.?|Hon\.?|Mr\.?|Mrs\.?|Ms\.?|Dr\.?|Miss|Mx|Prof\.?)\s)"
                      r"|(?<=[a-z’'\)])(?<!Hon)(?<!\bMr)(?<!\bMrs)(?<!\bMs)(?<!\bDr)(?<!\bMiss)"
                      r"\s+(?=[A-Z]\s[A-Z][a-z’'])")
SA_ITEM = re.compile(r"^(\d{1,3})\s+([A-Z][^\n]{3,170})$")      # the Assembly's '3 Births ... Bill'
SA_LC_ITEM = re.compile(r"^(\d{1,3})\.\s")                       # the Council's ' 27.  On the Order ...'
# A bill's name in running text: capitalised words, small words and
# parentheses, ending in 'Bill' ('the Termination of Pregnancy (Restrictions
# on Terminations after 24 Weeks and 6 Days) Amendment Bill being ...').
SA_BILL = re.compile(r"([A-Z][A-Za-z’'\-]+,?(?:\s+(?:[A-Z][A-Za-z’'\-]*,?|of|and|the|for|on|to|in|after|"
                     r"with|\d+|\([^)]{1,120}\)))*\s+Bill)\b")
SA_BILL_LEAD = re.compile(r"^(?:(?:That|The|This|Order|Resolved)\s+(?:the\s+)?)+")
SA_BILL_NOT = re.compile(r"^(?:Private Members|Government|Members|Message|Bill\b)")


def sa_bill_names(text):
    """The bill names in running text, leading 'That the' dropped, 'Private
    Members' Bill' and the like left out."""
    out = []
    for b in SA_BILL.findall(text or ""):
        b = SA_BILL_LEAD.sub("", b).strip()
        if len(b.split()) >= 3 and not SA_BILL_NOT.match(b):
            out.append(b)
    return out
SA_QUESTION = re.compile(r"Question\s*[–-]\s*(That\b(?:(?!\bQuestion\b).){0,400}?)\s*[–-]\s*put\b", re.S)
SA_MOVED = re.compile(r"moved\s*[–-]\s*(That\b[^.]*\.)", re.S)
# The Council's 'the adjourned debate on the question - That the ... Bill be
# now read a second time - be now resumed'.
SA_RESUMED = re.compile(r"on the question\s*[–-]\s*(That\b(?:(?!\bThat\b).){0,300}?)\s*[–-]\s*be now resumed",
                        re.S)


def _sa_lines(text):
    out = []
    for line in (text or "").split("\n"):
        s = re.sub(r"\s+", " ", line.replace("\xa0", " ")).strip()
        s = re.sub(r"\b(Mr|Mrs|Ms|Dr)\.(?=\s)", r"\1", s)   # 'Mr. Brown' (2022) is 'Mr Brown'
        s = re.sub(r"\bHon,(?=\s)", "Hon.", s)              # 'Hon, M J Atkinson' (2016) is 'Hon. M J Atkinson'
        s = re.sub(r"\b(MR|MRS|MS|DR)(?= [A-Z][a-z])", lambda m: m.group(1).title(), s)  # 'MS Duluk' (2015)
        s = re.sub(r"\bHo\.n(?=\s)", "Hon.", s)            # 'Ho.n A Koutsantonis' (2012)
        s = re.sub(r"\bJon(?= [A-Z] [A-Z] [A-Z][a-z])", "Hon", s)  # 'Jon J R Rau' (2016)
        if not s or s == "=====PAGE" or re.fullmatch(r"\d{1,4}", s):
            continue
        out.append(s)
    return out


def _sa_split(line):
    return [p for p in SA_SPLIT.split(line) if p and p.strip()]


def parse_sa(text):
    """Divisions from a South Australian Votes and Proceedings (two columns)
    or Legislative Council Minutes (one name a line), as pdf_text gives it."""
    lines = _sa_lines(text)
    out = []
    last_end = 0
    for i, line in enumerate(lines):
        if not SA_DIVIDED.search(line):
            continue
        d = {"heading": None, "question": None, "result": None, "ayes": 0, "noes": 0,
             "pairs": 0, "votes": []}
        j = i + 1
        # From about 2018 the Assembly prints the result first: 'House divided
        # (No. 1):', 'So it was resolved in the affirmative.', 'Ayes, 23 Noes, 21'.
        for k in range(i + 1, min(i + 4, len(lines))):
            if SA_BOTH.search(lines[k]):
                if k > i + 1:
                    first = next((x for x in lines[i + 1:k] if SA_RESULT.search(x)), None)
                    if first:
                        d["result"] = first
                    j = k
                break
            if SA_DIVIDED.search(lines[k]) or not (SA_RESULT.search(lines[k]) or lines[k].startswith("Casting")):
                break
        both = SA_BOTH.search(lines[j]) if j < len(lines) else None
        if both:
            d["ayes"], d["noes"] = int(both.group(1)), int(both.group(2))
            j += 1
            ayes, noes = [], []
            while j < len(lines):
                s = lines[j]
                if SA_RESULT.search(s) or SA_PAIRS.match(s) or not SA_NAME_START.search(s):
                    break
                parts = [clean_name(p) for p in _sa_split(s)]
                parts = [p for p in parts if p]
                if len(parts) >= 2:
                    ayes.append(parts[0])
                    noes.extend(parts[1:])
                elif parts:
                    (ayes if len(ayes) < d["ayes"] else noes).append(parts[0])
                j += 1
            d["votes"] = [(n, "aye", t) for n, t in ayes] + [(n, "no", t) for n, t in noes]
        else:
            side = None
            while j < len(lines) and j < i + 200:
                s = lines[j]
                a, n = SA_AYES.match(s), SA_NOES.match(s)
                if a:
                    side, d["ayes"] = "aye", int(a.group(1))
                elif n:
                    side, d["noes"] = "no", int(n.group(1))
                elif SA_PAIRS.match(s):
                    side = "pair"
                elif SA_RESULT.search(s):
                    d["result"] = d["result"] or s
                    if side == "no" or side == "pair":
                        j += 1
                        break
                elif side and SA_NAME_START.search(s):
                    got = clean_name(s)
                    if got:
                        d["votes"].append((got[0], side, got[1]))
                elif side == "no" or side == "pair":
                    break
                elif side is None and j > i + 3:
                    break
                j += 1
            d["pairs"] = sum(1 for v in d["votes"] if v[1] == "pair") // 2
        if not d["result"]:
            for s in lines[j:j + 4]:
                if SA_RESULT.search(s):
                    d["result"] = SA_RESULT.search(s).group(0)
                    break
        else:
            d["result"] = SA_RESULT.search(d["result"]).group(0)
        block = " ".join(lines[max(last_end, i - 40):i])
        for pattern in (SA_QUESTION, SA_RESUMED, SA_MOVED):
            found = pattern.findall(block)
            if found:
                d["question"] = re.sub(r"\s+", " ", found[-1]).replace("Bill. be", "Bill be").strip()
                break
        start, title = 0, None
        for k in range(i - 1, -1, -1):
            m = SA_ITEM.match(lines[k])
            if m or SA_LC_ITEM.match(lines[k]):
                start, title = k, (m.group(2).strip() if m else None)
                break
        names = sa_bill_names(" ".join(lines[start:i]))
        d["heading"] = names[-1] if names else title
        last_end = j
        out.append(d)
    return out


# --- Tasmania: the daily Hansard (Word) --------------------------------------

TAS_TALLY = re.compile(r"AYES\s*(\d+)", re.I)
TAS_NOES = re.compile(r"NOES\s*(\d+)", re.I)
TAS_RESULT = re.compile(r"^(?:Question|Motion|Amendment|Amendments|Bill|Clause|Clauses|New clause|"
                        r"Third reading|Second reading)[^.]{0,80}?\b(agreed to|negatived)\b", re.I)
TAS_QUESTION = re.compile(r"((?:The )?question is (?:that|whether)\b.*)", re.I)
TAS_HEADING = re.compile(r"\bBill\s+\d{4}\b", re.I)


# Some 2014 Hansards hold a whole side's list in one cell, its names run
# together ("Mr Booth (Teller) Mr McKim Mr Morris"): split before each title.
TAS_CELL_SPLIT = re.compile(r"\s+(?=(?:Mr|Mrs|Ms|Miss|Dr|Prof)\.?\s)")


def parse_tas(body):
    """Divisions from a Tasmanian Hansard's body (docx_body)."""
    out = []
    for k, (kind, val) in enumerate(body):
        if kind != "tbl":
            continue
        head = None
        for r, row in enumerate(val[:4]):
            joined = " ".join(row)
            if TAS_TALLY.search(joined) and TAS_NOES.search(joined):
                head = r
                break
        if head is None:
            continue
        joined = " ".join(val[head])
        d = {"heading": None, "question": None, "result": None,
             "ayes": int(TAS_TALLY.search(joined).group(1)),
             "noes": int(TAS_NOES.search(joined).group(1)), "pairs": 0, "votes": []}
        pairs = False
        for row in val[head + 1:]:
            if any(c.strip().upper().startswith("PAIRS") for c in row):
                pairs = True
                continue
            for c, cell in enumerate(row[:2]):
                # 'Pair: Ms Armitage' | 'Pair: Ms Rattray' (2024 Council).
                paired = bool(re.match(r"^\s*Pairs?\s*:", cell or "", re.I))
                cell = re.sub(r"^\s*Pairs?\s*:\s*", "", cell or "", flags=re.I)
                for part in TAS_CELL_SPLIT.split(cell):
                    got = clean_name(part)
                    if got:
                        side = "pair" if (pairs or paired) else ("aye" if c == 0 else "no")
                        d["votes"].append((got[0], side, got[1]))
        # After the table: PAIRS given as paragraphs, then the result.
        in_pairs = False
        for kind2, val2 in body[k + 1:k + 16]:
            if kind2 != "p":
                if kind2 == "tbl" and any(re.search(r"\bPAIRS?\b", " ".join(r).upper()) for r in val2[:2]):
                    for row in val2:
                        for cell in row[:2]:
                            got = clean_name(re.sub(r"^\s*Pairs?\s*:\s*", "", cell or "", flags=re.I))
                            if got and "PAIRS" not in cell.upper():
                                d["votes"].append((got[0], "pair", got[1]))
                continue
            s = val2.strip()
            if not s:
                continue
            if s.upper() == "PAIRS":
                in_pairs = True
                continue
            if TAS_RESULT.match(s):
                d["result"] = s
                break
            if in_pairs and len(s) < 40 and re.match(r"^(Mr|Mrs|Ms|Dr|Miss|Prof)\b", s):
                got = clean_name(s)
                if got:
                    d["votes"].append((got[0], "pair", got[1]))
                continue
            break
        # A draft whose lists are placeholders prints every member on both
        # sides ('Mr Abetz' | 'Mr Abetz', '[TBC votes and proceedings]',
        # 2024): keep the counts only.
        ayes = {n for n, v, _t in d["votes"] if v == "aye"}
        if ayes & {n for n, v, _t in d["votes"] if v == "no"}:
            d["votes"] = []
        d["pairs"] = sum(1 for v in d["votes"] if v[1] == "pair") // 2
        for kind2, val2 in reversed(body[max(0, k - 30):k]):
            if kind2 == "p" and TAS_QUESTION.search(val2):
                d["question"] = TAS_QUESTION.search(val2).group(1).strip()[:400]
                break
        for kind2, val2 in reversed(body[:k]):
            if kind2 == "p" and TAS_HEADING.search(val2) and len(val2) < 160 and not re.search(
                    r"\s[-–]\s|^(Mr|Mrs|Ms|Dr|Miss|Prof)\b", val2):
                d["heading"] = tidy_caps(val2.strip())
                break
        out.append(d)
    return out


# --- Tasmania: the Votes and Proceedings PDF (archived copies) ---------------
# Christopher, 2 December 2026 ("Do 1 through 5": Tasmania from the Wayback
# Machine while the Parliament's own hosts are closed to us). A division in
# `pdftotext -layout` text: "The House divided." (or Council, Committee),
# a header "AYES 12   NOES 12", then two columns of names, the Noes column
# starting under its header; "(Teller)" marks the tellers; PAIRS, when
# printed, follow as two more columns. The result follows ("So it passed in
# the Negative.", "It was resolved in the Affirmative."); a tied House
# prints the Speaker's casting vote first.

TASV_DIVIDED = re.compile(r"\b(?:House|Council|Committee|Assembly) divided\b", re.I)
TASV_HEAD = re.compile(r"\bAYES\s*(\d+)\b.*?\bNOES\s*(\d+)\b")
TASV_PAIRS = re.compile(r"^\s*PAIRS?\s*$", re.I)
TASV_NAME = re.compile(r"^(?:Mr|Mrs|Ms|Miss|Mx|Dr|Prof|Hon|The Hon)\.?\s+\S")
TASV_RESULT = re.compile(r"(?:resolved|passed) in the (Affirmative|Negative)", re.I)
TASV_ITEM = re.compile(r"^\s{0,10}\d{1,3}\s{2,}\S")
TASV_DATE = re.compile(r"^\s*(?:MONDAY|TUESDAY|WEDNESDAY|THURSDAY|FRIDAY|SATURDAY|SUNDAY),?\s+(\d{1,2}\s+[A-Z]+\s+\d{4})\s*$")
TASV_BILL = re.compile(r"\bBill\s+\d{4}\b")
_TASV_JOIN = {"of", "and", "for", "to", "the", "on", "in", "a", "an"}


def tas_votes_date(text):
    """The sitting day a Votes and Proceedings record is for (ISO), from its
    head ('WEDNESDAY, 31 JULY 2019'); None when it has none."""
    for line in (text or "").splitlines()[:40]:
        m = TASV_DATE.match(line)
        if m:
            return iso_dmy_words(m.group(1).title())
    return None


def _tasv_cells(line, col):
    """[(side, text)] of one name line: a cell starting at or after the Noes
    header's column (less a little slack) is the right-hand column."""
    out = []
    for m in re.finditer(r"\S(?:.*?\S)?(?=\s{2,}|\s*$)", line):
        out.append(("right" if m.start() >= col - 6 else "left", m.group(0).strip()))
    return out


def _tasv_lists(lines, head, col):
    """The names under a division's head: ([(name, side, teller)], the
    line after them). A cell starting at or after `col` (less 6) is a No."""
    votes, pairs, k = [], False, head + 1
    while k < len(lines):
        line = lines[k]
        if not line.strip():
            k += 1
            continue
        if TASV_PAIRS.match(line):
            pairs, k = True, k + 1
            continue
        cells = _tasv_cells(line, col)
        names = [(side, c) for side, c in cells if TASV_NAME.match(c)]
        if not names or len(names) != len(cells):
            break
        for side, c in names:
            got = clean_name(c)
            if got:
                votes.append((got[0], "pair" if pairs else ("aye" if side == "left" else "no"), got[1]))
        k += 1
    return votes, k


def _tasv_heading(lines, i):
    for k in range(i - 1, max(-1, i - 400), -1):
        if TASV_ITEM.match(lines[k]):
            text = " ".join(x.strip() for x in lines[k:min(i, k + 4)])
            text = re.sub(r"(\w)-\s+(\w)", r"\1-\2", text)
            m = None
            for m in TASV_BILL.finditer(text):
                pass
            if not m:
                return None
            words = text[:m.start()].split()
            take = []
            for w in reversed(words):
                if w[:1].isupper() or w[:1] in "(" or (w.lower() in _TASV_JOIN and take and w != "the"):
                    take.insert(0, w)
                    continue
                break
            while take and take[0].lower() in _TASV_JOIN:
                take.pop(0)
            return (" ".join(take) + " " + m.group(0)).strip() if take else None
    return None


def _tasv_question(lines, i):
    for k in range(i - 1, max(-1, i - 10), -1):
        if re.search(r"\bQuestion\b", lines[k]):
            text = " ".join(x.strip() for x in lines[k:i])
            m = re.search(r"(That\b.+)", text)
            return m.group(1).strip(" ;.")[:400] if m else None
    return None


def parse_tas_votes(text):
    """Divisions from a Tasmanian Votes and Proceedings record
    (`pdftotext -layout` text), in the order printed."""
    lines = (text or "").splitlines()
    out, i = [], 0
    while i < len(lines):
        if not TASV_DIVIDED.search(lines[i]):
            i += 1
            continue
        head = next((k for k in range(i + 1, min(len(lines), i + 6)) if TASV_HEAD.search(lines[k])), None)
        if head is None:
            i += 1
            continue
        hm = TASV_HEAD.search(lines[head])
        col = lines[head].index("NOES", hm.start())
        d = {"heading": _tasv_heading(lines, i), "question": _tasv_question(lines, i), "result": None,
             "ayes": int(hm.group(1)), "noes": int(hm.group(2)), "pairs": 0, "votes": []}
        d["votes"], k = _tasv_lists(lines, head, col)
        if sum(v[1] == "aye" for v in d["votes"]) > d["ayes"] or sum(v[1] == "no" for v in d["votes"]) > d["noes"]:
            # The Noes' column starts left of its head (Council 2018-19:
            # 'AYES 6' at 13, 'NOES 8' at 48, its names at 41): cut midway
            # between the heads instead.
            mid = (hm.start() + col) // 2 + 6
            other, k2 = _tasv_lists(lines, head, mid)
            if sum(v[1] == "aye" for v in other) <= d["ayes"] and sum(v[1] == "no" for v in other) <= d["noes"]:
                d["votes"], k = other, k2
        for j in range(k, min(len(lines), k + 60)):
            m = TASV_RESULT.search(lines[j])
            if m:
                d["result"] = lines[j].strip()
                break
            if TASV_DIVIDED.search(lines[j]):
                break
        d["pairs"] = sum(1 for v in d["votes"] if v[1] == "pair") // 2
        out.append(d)
        i = k
    return out


# --- The ACT: the daily Hansard PDF -------------------------------------------

ACT_SKIP = re.compile(r"^PROOF\b|Legislative Assembly for the ACT|^P?\d{1,5}$")
# A member as the ACT prints one in a division list: 'Mr Barr', 'Ms Stephen-Smith',
# 'Mrs Kikkert' (before 2024) or 'Andrew Barr' (from 2024). Anything else
# under the lists ('I table the following paper', 'Ms Lee: Yes') is not a name.
# 'Miss C Burch' / 'Ms J Burch': an initial tells two same-surname members apart.
ACT_NAME = re.compile(r"^(?:(?:Mr|Mrs|Ms|Miss|Dr)\s(?:[A-Z]\.?\s)?)?[A-Z][A-Za-z'\u2019]+(?:[- ](?:[A-Z][A-Za-z'\u2019]+|van|de|le|la|di))*$")


def act_is_name(name):
    # Some pdftotext builds space a name's letters out ('Mi chael Pet t er sson').
    joined = re.sub(r"(?<=[a-z]) (?=[a-z])", "", name or "")
    # A title alone ('Mr', its surname lost from the text: 2016) is no name.
    if re.fullmatch(r"(?:Mrs|Mr|Ms|Miss|Dr)", joined.strip()):
        return False
    return bool(ACT_NAME.match(joined)) and len(joined.split()) <= 4


ACT_RESULT = re.compile(r"^(?:Question resolved in the (affirmative|negative)"
                        r"|(?:Original question|Question|Amendments?|Motion)\b[^.]{0,60}?"
                        r"(?:resolved in the (?:affirmative|negative)|agreed to|negatived)\.?\s*$)", re.I)


ACT_TITLE_INSIDE = re.compile(r"(?<=[a-z'\u2019])\s*(?=(?:Mrs|Mr|Ms|Miss|Dr)\s?[A-Z])")


def _act_names(frags):
    """[(x0, name)] from one printed row's fragments: fragments drawn within
    3 pt of each other are one name."""
    names = []
    for x0, x1, text in sorted(frags):
        # A title drawn on its own ('Mr', then 'Coe' 3 pt on: 2016) joins the
        # name after it.
        if names and (x0 - names[-1][2] < 3 or (re.fullmatch(r"(?:Mrs|Mr|Ms|Miss|Dr)\s*", names[-1][1])
                                                and 0 <= x0 - names[-1][2] < 8)):
            sep = "" if (x0 - names[-1][2] < 1 or text.strip() == "-" or names[-1][1].endswith("-")) else " "
            names[-1] = (names[-1][0], names[-1][1] + sep + text.strip(), x1)
        else:
            names.append((x0, text.strip(), x1))
    # Two columns' names drawn as one fragment ('Mr CorbellMr Rattenbury',
    # 2010): split before each title after the first, each part placed in
    # proportion along the fragment so its side is still told by x.
    out = []
    for x0, t, x1 in names:
        if not t.strip():
            continue
        cuts = [0] + [m.start() for m in ACT_TITLE_INSIDE.finditer(t)] + [len(t)]
        for a, b in zip(cuts, cuts[1:]):
            part = t[a:b].strip()
            if part:
                out.append((x0 + (x1 - x0) * a / max(len(t), 1), part))
    # A title drawn as its own fragment ("Ms " then "Stephen") keeps its space.
    return [(x0, _act_unspace(re.sub(r"^(Mrs|Mr|Ms|Miss|Dr)(?=[A-Z])", r"\1 ", re.sub(r"\s*-\s*", "-", t).strip())))
            for x0, t in out]


def _act_unspace(name):
    """'Mr S m  yt h' -> 'Mr Smyth' (11 February 2016): a surname drawn as
    letters and pairs of letters is joined. Only when every piece after the
    title is three letters or fewer, the first a capital and the rest lower."""
    m = re.match(r"^((?:Mrs|Mr|Ms|Miss|Dr)\s+)?(.+)$", name)
    title, rest = m.group(1) or "", m.group(2)
    parts = rest.split()
    if len(parts) >= 3 and all(len(p) <= 3 for p in parts) and parts[0][:1].isupper() \
            and all(p.islower() for p in parts[1:]):
        return title + "".join(parts)
    return name


def act_vote_pages(page_texts):
    """The pages (by index) worth reading with positions: each page with a
    division, and its neighbours (the question and heading may be on the
    page before, the names may run onto the page after)."""
    hits = [i for i, t in enumerate(page_texts) if "Assembly voted" in t]
    return sorted({j for i in hits for j in (i - 1, i, i + 1) if 0 <= j < len(page_texts)})


def _act_cut(placed, threshold, ayes):
    """Where the Ayes' columns end. The headings' midpoint, unless that does
    not give the Ayes' count and a gap between printed columns does (2010:
    four columns, the Noes' first left of the midpoint)."""
    if ayes is None or sum(x < threshold for x, _n, _t in placed) == ayes:
        return threshold
    starts = sorted({round(x) for x, _n, _t in placed})
    cols = []
    for x in starts:
        if cols and x - cols[-1][-1] < 8:
            cols[-1].append(x)
        else:
            cols.append([x])
    for k in range(1, len(cols)):
        cut = (cols[k - 1][-1] + cols[k][0]) / 2.0
        if sum(x < cut for x, _n, _t in placed) == ayes:
            return cut
    return threshold


def _act_surname(name):
    """'Ms Le Couteur' -> 'le couteur' (a title and a surname, before 2024);
    'Andrew Barr' -> 'barr'."""
    m = re.match(r"^(?:Mrs|Mr|Ms|Miss|Dr)\s+(.+)$", name)
    if m:
        return m.group(1).lower().replace("’", "'")
    return name.split()[-1].lower() if name.split() else ""


def _act_rank_split(ranks, ayes, noes=None, names=None):
    """Where the columns are drawn as one fragment ('Mr Coe Mr Barr Ms
    Hunter', 2010) x says nothing. Columns are top-aligned, each side's
    columns in alphabetical order, ayes before noes: try each order of the
    column lengths the rows allow, and keep the one reading (a side per name)
    that fits the counts and the alphabet. None unless exactly one fits."""
    if ayes is None or not ranks:
        return None
    rows, cur = [], []
    for k, r in enumerate(ranks):
        if r == 0 and cur:
            rows.append(cur)
            cur = []
        cur.append(k)
    rows.append(cur)
    ncol = max(len(r) for r in rows)
    if ncol > 5:
        return None
    lengths = [sum(len(r) > c for r in rows) for c in range(ncol)]
    found = set()
    for perm in set(itertools.permutations(lengths)):
        cols = [[] for _ in perm]
        ok = True
        for i, row in enumerate(rows):
            have = [c for c in range(ncol) if perm[c] > i]
            if len(have) != len(row):
                ok = False
                break
            for c, k in zip(have, row):
                cols[c].append(k)
        if not ok:
            continue
        for split in range(1, ncol):
            if sum(perm[:split]) != ayes or (noes is not None and sum(perm[split:]) != noes):
                continue
            if names:
                good = True
                for side in (cols[:split], cols[split:]):
                    order = [_act_surname(names[k]) for col in side for k in col]
                    if order != sorted(order):
                        good = False
                if not good:
                    continue
            side_of = [None] * len(ranks)
            for c, col in enumerate(cols):
                for k in col:
                    side_of[k] = "aye" if c < split else "no"
            found.add(tuple(side_of))
    return list(found)[0] if len(found) == 1 else None


def _act_join(frags):
    """Fragments that touch mid-word joined: 'Noe' + 's ' (8 May 2014) is
    'Noes ', so the head is found and placed."""
    out = []
    for x0, x1, t in frags:
        if out and x0 - out[-1][1] < 0.5 and out[-1][2] and not out[-1][2][-1].isspace():
            out[-1] = (out[-1][0], x1, out[-1][2] + t)
        else:
            out.append((x0, x1, t))
    return out


def parse_act(rows, pages=None):
    """Divisions from the ACT Hansard pages read with positions
    (src/prov_fetch.pdf_rows on act_vote_pages; `pages` their numbers, so a
    heading is looked for on the division's page and the one before only)."""
    lines, page_of = [], []
    for n, page in enumerate(rows):
        number = pages[n] if pages and n < len(pages) else n
        for _y, frags in page:
            frags = _act_join(frags)
            text = re.sub(r"\s+", " ", " ".join(t for _a, _b, t in frags)).strip()
            if not text or ACT_SKIP.search(text):
                continue
            lines.append((text, frags))
            page_of.append(number)
    out = []
    for i, (text, _f) in enumerate(lines):
        if "Assembly voted" not in text:
            continue
        d = {"heading": None, "question": None, "result": None, "ayes": None, "noes": None,
             "pairs": 0, "votes": []}
        j = i + 1
        threshold = None
        while j < len(lines) and j < i + 4:
            t, frags = lines[j]
            # "Ayes, 6  Noes, 15" (2024 on); "Ayes 16   Noes 9" (the older layout)
            # 'A yes 8' (11 February 2016): the head's letters drawn apart.
            a = re.search(r"A\s?yes[,:]?\s*(\d+)", t)
            n = re.search(r"N\s?oes[,:]?\s*(\d+)", t)
            if a:
                d["ayes"] = int(a.group(1))
            if n:
                d["noes"] = int(n.group(1))
            if a and n:
                xa = next((x0 for x0, _x1, s in frags if re.search(r"A\s?yes", s)), None)
                xn = next((x0 for x0, _x1, s in frags if re.search(r"N\s?oes", s)), None)
                if xa is not None and xn is not None and xn > xa:
                    threshold = (xa + xn) / 2.0
                else:
                    # 'Ayes 11 Noes 6' drawn as one fragment (2010): no x to
                    # cut by; the names' places in their rows decide.
                    threshold = float("inf")
                j += 1
                break
            j += 1
            if d["ayes"] is not None and d["noes"] is not None:
                break
        if threshold is not None:
            placed, ranks = [], []
            while j < len(lines) and j < i + 60:
                t, frags = lines[j]
                if ACT_RESULT.match(t) or t.startswith("Question") or "Assembly voted" in t:
                    break
                rank = 0
                for x0, name in _act_names(frags):
                    got = clean_name(name)
                    if got and act_is_name(got[0]):
                        placed.append((x0, got[0], got[1]))
                        ranks.append(rank)
                        rank += 1
                j += 1
                # The lists end once both sides are full; what follows is debate.
                if d["ayes"] is not None and d["noes"] is not None and len(placed) >= d["ayes"] + d["noes"] \
                        and sum(x < threshold for x, _n, _t in placed) >= d["ayes"]:
                    break
            cut = _act_cut(placed, threshold, d["ayes"])
            sides = ["aye" if x < cut else "no" for x, _n, _t in placed]
            if sides.count("aye") != d["ayes"]:
                by_rows = _act_rank_split(ranks, d["ayes"], d["noes"], [n for _x, n, _t in placed])
                if by_rows:
                    sides = list(by_rows)
                elif threshold == float("inf"):
                    sides = []   # no way to tell the sides: keep the counts only
            # More names on a side than its count (24 June 2010: 16 ayes for
            # 6, the columns' fragments overlapping): the sides are wrong, so
            # keep the counts only.
            if d["ayes"] is not None and d["noes"] is not None and \
                    (sides.count("aye") > d["ayes"] or sides.count("no") > d["noes"]):
                sides = []
            d["votes"] = [(n, side, tl) for (x, n, tl), side in zip(placed, sides)]
        for t, _f in lines[j:j + 4]:
            if ACT_RESULT.match(t):
                d["result"] = t.strip()
                break
        # The question: what follows the last 'Question put' before the vote.
        q = []
        for k in range(i - 1, max(-1, i - 12), -1):
            t = lines[k][0]
            if page_of[k] < page_of[i] - 1:
                break
            if t.startswith("Question put"):
                rest = t.split(":", 1)[1].strip() if ":" in t else ""
                if rest:
                    q.insert(0, rest)
                break
            q.insert(0, t)
        if q and q[0].startswith("That"):
            d["question"] = " ".join(q)[:400]
        for k in range(i - 1, max(-1, i - 400), -1):
            if page_of[k] < page_of[i] - 1:
                break
            t = lines[k][0]
            if re.search(r"\bBill\b", t) and len(t) < 120 and not t.endswith((".", ":", ",")) \
                    and t[:1].isupper() and not re.match(r"^(MR|MS|MRS|DR|MISS)\s", t) \
                    and not t.startswith(("That", "Question", "Debate")):
                nxt = lines[k + 1][0] if k + 1 < len(lines) else ""
                d["heading"] = t + (" " + nxt if re.fullmatch(r"\d{4}(?:-\d{4})?", nxt) else "")
                break
        if d["ayes"] is None and d["noes"] is None:
            continue
        d["ayes"] = d["ayes"] if d["ayes"] is not None else sum(v[1] == "aye" for v in d["votes"])
        d["noes"] = d["noes"] if d["noes"] is not None else sum(v[1] == "no" for v in d["votes"])
        out.append(d)
    return out


def parse_act_layout(text):
    """Divisions' lists from `pdftotext -layout` of an ACT Hansard day, in
    order: [{"ayes", "noes", "votes"}]. In 2010 the PDF draws a row's names
    as overlapping fragments, so positions read from the PDF put names on
    the wrong side; the laid-out text keeps the columns (24 June 2010: the
    Noes printed first, on the left). A name's side is the head nearer the
    left of its column: left of the midpoint between the heads."""
    lines = text.splitlines()
    out = []
    for i, line in enumerate(lines):
        if "Assembly voted" not in line:
            continue
        head = None
        for j in range(i + 1, min(len(lines), i + 5)):
            a = re.search(r"A\s?yes[,:]?\s*(\d+)", lines[j])
            n = re.search(r"N\s?oes[,:]?\s*(\d+)", lines[j])
            if a and n:
                head = j, a, n
                break
        if not head:
            continue
        j, a, n = head
        left_side = "aye" if a.start() < n.start() else "no"
        right_side = "no" if left_side == "aye" else "aye"
        mid = (a.start() + n.start()) / 2.0
        d = {"ayes": int(a.group(1)), "noes": int(n.group(1)), "votes": []}
        blanks = 0
        for k in range(j + 1, min(len(lines), j + 40)):
            row = lines[k]
            if not row.strip() or ACT_SKIP.search(row.strip()):
                blanks += 1
                if blanks > 3 and d["votes"]:
                    break
                continue
            if ACT_RESULT.match(row.strip()) or row.strip().startswith(("Question", "The Assembly")):
                break
            cells = [(m.start(), m.group(0)) for m in re.finditer(r"\S+(?: \S+)*", row)]
            got = [(x, clean_name(c)) for x, c in cells]
            if not all(g and act_is_name(g[0]) for _x, g in got):
                break
            blanks = 0
            for x, g in got:
                d["votes"].append((g[0], left_side if x < mid else right_side, g[1]))
        out.append(d)
    return out


# --- Queensland: the weekly Record of Proceedings PDF ---------------------------

QLD_MON = {m: i + 1 for i, m in enumerate(
    ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"))}
# A page's running head: '25 Aug 2026 Petitions 2361' or '2362 Petitions 25 Aug 2026'.
QLD_HEAD = re.compile(r"^\s*(?:\d{3,5}\s+.{0,90}?\s+)?(\d{1,2})\s+([A-Z][a-z]{2})\s+(\d{4})(?:\s+.{0,90}?\s+\d{3,5})?\s*$")
# "Division: Question put—That ..." (the table of contents repeats it with
# dot leaders, skipped); "In division—" and interjections may come before AYES.
QLD_DIVISION = re.compile(r"Division:\s*Question put\s*[—–-]\s*([^\n]*)(\n[^\n]*)?")
QLD_PARTY = re.compile(r"(?:^|\n|\.\s)\s*([A-Z][A-Za-z]{1,14}),\s*\d+\s*[—–]\s*")
QLD_RESULT = re.compile(r"Resolved in the (affirmative|negative)\.?", re.I)
QLD_PAIR = re.compile(r"Pairs?:\s*([^\n]*)")


def qld_pages(page_texts):
    """[(iso date or None, page text without its running head)]."""
    out, last = [], None
    for text in page_texts:
        lines = (text or "").split("\n")
        date = None
        for i, line in enumerate(lines[:4]):
            m = QLD_HEAD.match(line)
            if m and m.group(2).lower() in QLD_MON:
                date = "{0}-{1:02d}-{2:02d}".format(int(m.group(3)), QLD_MON[m.group(2).lower()],
                                                    int(m.group(1)))
                lines = lines[:i] + lines[i + 1:]
                break
        if date:
            last = date
        out.append((date or last, "\n".join(lines)))
    return out


def qld_name(raw):
    """A printed name with the PDF's stray spaces mended ('B ates' -> 'Bates',
    'O ’Shea' -> 'O’Shea'; 'B.  James' and 'de Brenni' kept)."""
    name = re.sub(r"\s+", " ", (raw or "").replace("\xa0", " ")).strip(" .;,")
    name = re.sub(r"(?<=[A-Za-z’']) (?=[a-z’'])", "", name)
    name = re.sub(r"(?<=\b[A-Z]) (?=[a-z]{2,})", "", name)
    name = re.sub(r"\b(de|van|von|di|da)(?=[A-Z])", r"\1 ", name)
    return name if re.search(r"[A-Za-z]{2}", name) and len(name) < 40 else None


def _qld_side(block):
    """Names of one side ('LNP, 51—Baillie, ...  Grn, 1—Berkman.')."""
    names = []
    parts = QLD_PARTY.split("\n" + block)
    # parts: [before, party, names, party, names, ...]
    for k in range(1, len(parts) - 1, 2):
        # A party's list ends with a full stop; a page's running head may
        # follow it before the next party.
        listed = re.split(r"(?<![A-Z])\.\s*(?:\n|$)", parts[k + 1])[0]
        for raw in re.split(r",", listed):
            got = qld_name(raw)
            if got:
                names.append(got)
    return names


def _qld_caps(line):
    s = re.sub(r"\s+", " ", line or "").strip()
    letters = re.findall(r"[A-Za-z]", s)
    toks = s.split(" ")
    return (len(letters) >= 3 and sum(c.isupper() for c in letters) >= 0.9 * len(letters)
            and sum(1 for t in toks if len(t.strip("(),;")) <= 2) <= 0.25 * len(toks)
            and not s.startswith(("AYES", "NOES")))


def qld_heading(before):
    """The debate a division belongs to: the last heading in capitals
    before it (a bill's name, or MOTIONS ...) with, when it names no bill,
    the subheading under it ('Motions: Business Program'); the PDF's
    letter-spaced running heads are skipped."""
    lines = before.split("\n")
    for i in range(len(lines) - 1, -1, -1):
        s = re.sub(r"\s+", " ", lines[i]).strip()
        letters = re.findall(r"[A-Za-z]", s)
        if len(letters) < 6 or len(s) > 160:
            continue
        if sum(c.isupper() for c in letters) < 0.9 * len(letters):
            continue
        toks = s.split(" ")
        if sum(1 for t in toks if len(t.strip("(),;")) <= 2) > 0.25 * len(toks):
            continue
        if s.startswith(("AYES", "NOES")):
            continue
        j = i
        while j > 0 and _qld_caps(lines[j - 1]):   # a heading printed over two lines
            j -= 1
            s = re.sub(r"\s+", " ", lines[j]).strip() + " " + s
        heading = tidy_caps(s)
        if "BILL" not in s:
            sub = next((re.sub(r"\s+", " ", x).strip() for x in lines[i + 1:i + 4] if x.strip()), "")
            if sub and len(sub) < 100 and not re.search(r"\(|:\s|—", sub):
                heading += ": " + sub
        return heading
    return None


QLD_FLAT_SIDE = re.compile(r"\b(AYES|NOES),\s*(\d+)\s*[—–-]")


def _qld_flat_names(block):
    """One side of the older layout (2012 to 2014): every member by surname,
    no party groups, then 'Tellers: X, Y.' (the tellers count in the total)."""
    names = []
    for part in re.split(r"Tellers?\s*:", block):
        part = re.split(r"(?<![A-Z])\.\s*(?:\n|$)", part.strip())[0]
        for raw in part.split(","):
            got = qld_name(raw)
            if got:
                names.append(got)
    return names


def _qld_flat_division(rest):
    """A division in the older Record layout, 'AYES, 59— Bennett, ...
    Tellers: Johnson, Menkens. NOES, 7— Byrne, ... Tellers: Miller, Scott
    Resolved in the affirmative.' (16 December 2026: the 2010 to 2013
    Records gave no divisions); None when it is not one."""
    ayes_m = QLD_FLAT_SIDE.search(rest)
    if not ayes_m or ayes_m.group(1) != "AYES" or ayes_m.start() > 4000:
        return None
    res = QLD_RESULT.search(rest, ayes_m.end())
    if not res:
        return None
    body = rest[:res.start()]
    noes_m = QLD_FLAT_SIDE.search(body, ayes_m.end())
    if not noes_m or noes_m.group(1) != "NOES":
        return None
    pair_m = QLD_PAIR.search(body, noes_m.end())
    votes = [(n, "aye", False) for n in _qld_flat_names(body[ayes_m.end():noes_m.start()])]
    votes += [(n, "no", False) for n in _qld_flat_names(body[noes_m.end():pair_m.start() if pair_m else len(body)])]
    pairs = []
    if pair_m:
        pairs = [x for x in (qld_name(y) for y in re.split(r",|;", pair_m.group(1).strip().rstrip("."))) if x]
        votes += [(n, "pair", False) for n in pairs]
    return {"result": "Resolved in the {0}".format(res.group(1).lower()),
            "ayes": int(ayes_m.group(2)), "noes": int(noes_m.group(2)), "pairs": len(pairs) // 2,
            "votes": votes}


def parse_qld(page_texts):
    """[(iso date, division)] from a weekly Record of Proceedings (the
    page texts of src/prov_fetch.pdf_text split on its page marker). The
    date is the sitting day of the page the division starts on."""
    pages = qld_pages(page_texts)
    text, marks = "", []
    for date, body in pages:
        marks.append((len(text), date))
        text += body + "\n"
    out = []
    for m in QLD_DIVISION.finditer(text):
        if "...." in m.group(0):
            continue
        start = m.start()
        date = None
        for pos, d in marks:
            if pos <= start:
                date = d
            else:
                break
        question = m.group(1).strip()
        nxt = (m.group(2) or "").strip()
        if nxt and not question.endswith(".") and not nxt.startswith(("AYES", "In division")):
            question += " " + nxt
        rest = text[m.end(1):m.end(1) + 9000]
        ayes_m = re.search(r"\bAYES,\s*(\d+)\s*:", rest)
        if not ayes_m or ayes_m.start() > 4000:
            flat = _qld_flat_division(rest)
            if flat:
                flat.update(heading=qld_heading(text[max(0, start - 80000):start]),
                            question=re.sub(r"\s+", " ", question).strip()[:400])
                out.append((date, flat))
            continue
        res = QLD_RESULT.search(rest, ayes_m.end())
        if not res:
            continue
        body = rest[:res.start()]
        noes_m = re.search(r"\bNOES,\s*(\d+)\s*:", body[ayes_m.end():])
        if not noes_m:
            continue
        noes_m = re.search(r"\bNOES,\s*(\d+)\s*:", body)
        pair_m = QLD_PAIR.search(body, noes_m.end())
        ayes_txt = body[ayes_m.end():noes_m.start()]
        noes_txt = body[noes_m.end():pair_m.start() if pair_m else len(body)]
        votes = [(n, "aye", False) for n in _qld_side(ayes_txt)]
        votes += [(n, "no", False) for n in _qld_side(noes_txt)]
        pairs = []
        if pair_m:
            pairs = [qld_name(x) for x in re.split(r",|;", pair_m.group(1).strip().rstrip("."))]
            pairs = [x for x in pairs if x]
            votes += [(n, "pair", False) for n in pairs]
        question = re.sub(r"\s+", " ", question).strip()
        out.append((date, {
            "heading": qld_heading(text[max(0, start - 80000):start]),
            "question": question[:400], "result": "Resolved in the {0}".format(res.group(1).lower()),
            "ayes": int(ayes_m.group(1)), "noes": int(noes_m.group(1)),
            "pairs": len(pairs) // 2, "votes": votes}))
    return out


# --- The Northern Territory: the Minutes of Proceedings ----------------------
#
# 15 November 2026 (Chris: "Build and run it now"): parliament.nt.gov.au puts
# every request behind a Cloudflare challenge, robots.txt included. The NT
# Library's Territory Stories (territorystories.nt.gov.au, robots allows
# /api/full_record) holds each sitting day's Minutes of Proceedings, CC BY
# 4.0, as one PDF per page on ntdl-territorystories.s3.amazonaws.com. The
# pages are rotated; `pdftotext -layout` keeps the name grid. A division:
#
#     On the question that the Bill be agreed to, the Assembly divided:
#       Ayes 15
#       Ms Boothby       Ms Cahill    Mrs Carlson     Mr Charls
#       MrEdgington      ...
#       Noes 6
#       Mr Brown         J Davis      MrGuyula        Mr Paech
#
#     Question agreed to.

NT_DIVIDED = re.compile(r"(?:Assembly|Committee) divided\s*:?", re.I)
# 'Ayes 4   Noes 16' (2018); 'Ayes - 9   Noes - 15' (the 12th Assembly, 2013-16).
NT_TWO_SIDES = re.compile(r"^\s*(Ayes|Noes),?\s*(?:[-\u2013]\s*)?(\d+)\s{2,}(Ayes|Noes),?\s*(?:[-\u2013]\s*)?(\d+)\s*$",
                          re.I)
NT_SIDE = re.compile(r"^\s*(Ayes|Noes|Pairs?)\s*(?:[-\u2013]\s*)?(\d+)?\s*$", re.I)
NT_RESULT = re.compile(r"^\s*((?:Question|Motion|Amendment)s?\s+(?:agreed to|passed|negatived|"
                       r"not agreed to|defeated|lost)[^\n]*)", re.I)
NT_ITEM = re.compile(r"^\s{0,8}(\d{1,3})\.\s+(\S.*)$")
# 'MINUTES OF PROCEEDINGS: ...' (now); 'MINUTES OF PROCEEDINGS – Wednesday 25 May 2016' (2013-16).
# The running head, the page number, and (the 1990s scans) the rule under the
# head as the OCR reads it: '- - - - ~ - - - · - - ----------·', and the head
# spaced out ('M IN U T E S O F P R O C E E D IN G S - T u esd ay 5 O ctob er').
NT_RUNNING = re.compile(r"^\s*(MINUTES OF PROCEEDINGS\s*[:\u2013\u2014-].*|" + r"\s*".join("MINUTESOFPROCEEDINGS") + r"\s*-.*|\d{1,4}|[-~\u00b7._=\u2013\u2014 ]{12,})\s*$")
NT_HONORIFIC = re.compile(r"^(Mrs|Miss|Mr|Ms|Mx|Dr|Prof)(?=[A-Z])")


def nt_name(raw):
    """'MrEdgington' -> 'Mr Edgington'; 'J Davis' kept; None for a non-name."""
    s = re.sub(r"\s+", " ", (raw or "").replace("\xa0", " ")).strip(" .;,")
    s = NT_HONORIFIC.sub(r"\1 ", s)
    got = clean_name(s)
    if not got or not re.match(r"^(?:Mrs|Miss|Mr|Ms|Mx|Dr|Prof|[A-Z])\b", got[0]):
        return None
    return got


NT_BARE_SURNAME = re.compile(r"^(?!(?:Ayes|Noes|Pairs|Question|Motion|Amendment|The|And)\b)"
                             r"[A-Z][a-z][A-Za-z\u2019'-]+$")
NT_CELL_SPLIT = re.compile(r"(?<=\S)\s*(?=(?:Mrs|Miss|Mr|Ms|Mx|Dr|Prof)(?:\s|[A-Z]))|\s+(?=[A-Z]\s[A-Z][a-z])")


def nt_cells(line):
    """A line of the name grid as names: columns split on wide gaps, then a
    cell where two names ran together ('Mr Charls Mr Edgington',
    'Dr Rahman MrYan', 'Mr Brown J Davis') split before each honorific or
    bare initial."""
    out = []
    for cell in re.split(r"\s{2,}", line.strip()):
        out += [c for c in NT_CELL_SPLIT.split(cell) if c.strip()]
    return out


# A line opening on a word the OCR split ('A nd so', 'M o tion negatived').
NT_OCR_LEAD = re.compile(r"^(\s*)(A ?nd|T ?h ?e|T ?h ?at|M ?o ?t ?i ?o ?n|Q ?u ?e ?s ?t ?i ?o ?n)\b(?<! )")


def _nt_name_ocr(m):
    """Join a name the OCR split round a lone letter ('P a dgham-Purich')."""
    out, prev_single, joined = [], False, False
    for tok in m.group(2).split(" "):
        single = len(tok) == 1
        joined = bool(out and tok and tok[0].islower()
                      and ((len(out[-1]) <= 2 and out[-1][0].isupper()) or (prev_single and joined)))
        if joined:
            out[-1] += tok
        else:
            out.append(tok)
        prev_single = single
    return m.group(1) + " " + " ".join(out)


def _nt_ocr(line):
    """The scanned Minutes (1990s) as their OCR spaces them: 'M r Hatton',
    'Mrs P a dgham-Purich', 'Mr T i p iloura', 'A nd so it was resolved',
    and a title set apart from its name in a column ('Mr   Collins')."""
    # A speck read as a stray mark between the columns ("Mr Elferink   '   Mr Kiely").
    line = re.sub(r"(?<=\s)['`\u2018\u2019,.;:\u2022\u00b7]{1,2}(?=\s)", lambda m: " " * len(m.group(0)), line)
    line = re.sub(r"\b(M) (rs?|s)\b", r"\1\2", line)
    line = NT_OCR_LEAD.sub(lambda m: m.group(1) + m.group(2).replace(" ", ""), line)
    # The spaces taken out go after the name, so the columns keep their place.
    line = re.sub(r"\b(Mrs|Miss|Mr|Ms|Dr)( {2,})([A-Z][A-Za-z\u2019'-]*)",
                  lambda m: m.group(1) + " " + m.group(3) + " " * (len(m.group(2)) - 1), line)
    return re.sub(r"\b(Mrs|Miss|Mr|Ms|Dr) ((?:[A-Za-z\u2019'-]+ )*[A-Za-z\u2019'-]+)", _nt_name_ocr, line)


def _nt_lines(text):
    """The day's lines without the running heads and page numbers."""
    return [_nt_ocr(ln) for ln in (text or "").replace("\f", "\n").split("\n") if not NT_RUNNING.match(ln)]


def _nt_heading(lines, i):
    """The order-of-business item the division sits under ('15. ATTORNEY-
    GENERAL ... BILL 2026 (SERIAL 65)', its title over two lines)."""
    for j in range(i, -1, -1):
        m = NT_ITEM.match(lines[j])
        if not m:
            continue
        title = m.group(2).strip()
        letters = re.findall(r"[A-Za-z]", title)
        if not letters or sum(c.isupper() for c in letters) < 0.8 * len(letters):
            continue   # a numbered paper or question in a list, not an item of business
        for nxt in lines[j + 1:j + 3]:
            s = nxt.strip()
            letters = re.findall(r"[A-Za-z]", s)
            if s and letters and sum(c.isupper() for c in letters) >= 0.9 * len(letters):
                title += " " + s
            else:
                break
        return tidy_caps(re.sub(r"\s*\(SERIAL \d+\)\s*$", "", title, flags=re.I))
    return None


def _nt_question(lines, i):
    """'that the Bill be agreed to' from the division's own line, or from the
    motion just before 'Question put and the Assembly divided'."""
    m = re.search(r"question that (.+?),?\s+the (?:Assembly|Committee) divided", lines[i], re.I)
    if m:
        return "that " + m.group(1).strip()
    back = " ".join(x.strip() for x in lines[max(0, i - 8):i] if x.strip())
    found = re.findall(r"moved (?:that|an amendment[^.]*?to)\s?(.+?)(?:\.\s|\.$|$)", back)
    if found:
        return ("that " + found[-1].strip()) if not found[-1].lower().startswith("that") else found[-1]
    return None


def parse_nt_minutes(text):
    """Divisions from a sitting day's Minutes of Proceedings (the pages'
    `pdftotext -layout` text joined in order)."""
    lines = _nt_lines(text)
    out = []
    for i, line in enumerate(lines):
        if not NT_DIVIDED.search(line):
            continue
        d = {"heading": _nt_heading(lines, i), "question": _nt_question(lines, i), "result": None,
             "ayes": None, "noes": None, "pairs": 0, "votes": []}
        side, carry, cols = None, None, None
        for ln in lines[i + 1:i + 80]:
            two = NT_TWO_SIDES.match(ln)
            if two:
                # The 13th Assembly's layout (2018): 'Noes 16      Ayes 4', the
                # two lists side by side under their heads.
                first = "aye" if two.group(1).lower() == "ayes" else "no"
                second = "aye" if two.group(3).lower() == "ayes" else "no"
                d["ayes" if first == "aye" else "noes"] = int(two.group(2))
                d["ayes" if second == "aye" else "noes"] = int(two.group(4))
                cols, side = ((two.end(2) + two.start(3)) // 2, first, second), first
                continue
            if cols and NT_DIVIDED.search(ln):
                break
            if cols == "ended" and not NT_RESULT.match(ln):
                continue               # pairs and notes after the lists, before the result
            if cols and cols != "ended" and ln.strip() and not NT_RESULT.match(ln) and not NT_SIDE.match(ln):
                split, left, right = cols
                got = []
                # A name is on the side its first letter is: a long name in
                # the left column runs past the middle ('Mr Westra van Holthe').
                runs = list(re.finditer(r"\S+(?: \S+)*", ln))
                for m in runs:
                    # After a page break the two columns can close up to one
                    # space ('Mr Kirby Mrs Hersey', 17 May 2023): a run that
                    # splits into names is read as those names.
                    parts = [c.strip() for c in NT_CELL_SPLIT.split(m.group(0)) if c.strip()]
                    names = [nt_name(c) for c in parts]
                    if len(parts) >= 2 and all(names):
                        if len(runs) == 1 and len(parts) == 2:
                            got += [(names[0][0], left, names[0][1]), (names[1][0], right, names[1][1])]
                        else:
                            at = m.start()
                            for c, n in zip(parts, names):
                                at = ln.index(c, at)
                                got.append((n[0], left if at < split else right, n[1]))
                        continue
                    n = nt_name(m.group(0))
                    if not n:
                        got = None
                        break
                    got.append((n[0], left if m.start() < split else right, n[1]))
                if got:
                    d["votes"] += got
                    continue
                if len(ln.strip()) <= 3:
                    continue           # a page's stray mark ('T\\') between the lists
                if d["votes"]:
                    cols = "ended"
                continue
            m = NT_SIDE.match(ln)
            if m:
                carry = None   # 'Ms Uibo  Mr' with the name lost, then 'Noes 16'
                word = m.group(1).lower()
                side = "aye" if word == "ayes" else "no" if word == "noes" else "pair"
                if m.group(2) and side in ("aye", "no"):
                    d["ayes" if side == "aye" else "noes"] = int(m.group(2))
                continue
            r = NT_RESULT.match(ln)
            if r:
                d["result"] = r.group(1).strip().rstrip(".")
                break
            if not ln.strip():
                continue
            if side is None or NT_DIVIDED.search(ln):
                break
            cells = nt_cells(ln)
            if carry:
                cells[0] = carry + " " + cells[0]
                carry = None
            if cells and re.fullmatch(r"(?:Mrs|Miss|Mr|Ms|Mx|Dr|Prof)", cells[-1].strip()):
                carry = cells.pop().strip()   # 'Mr' at a line's end, the name on the next
            names = [nt_name(c) for c in cells]
            if not all(names) and sum(1 for n in names if n) >= 2:
                # A title lost from the text layer ('Brown   J Davis   MrGuyula',
                # 19 March 2025): a lone surname among names is a name.
                names = [n or (clean_name(c.strip()) if NT_BARE_SURNAME.match(c.strip()) else None)
                         for n, c in zip(names, cells)]
            if not all(names) and sum(1 for n in names if n) >= 2 and all(
                    n or not re.search(r"[a-z]{3}", c) for n, c in zip(names, cells)):
                # A mark over one name ("Mr0'(", the 2026 scans): keep the
                # rest of the row, the lost name stays a gap.
                names = [n for n in names if n]
            if not all(names):
                if d["votes"]:
                    break      # prose after the lists with no result line
                continue
            d["votes"] += [(n, side, t) for n, t in names]
        if d["ayes"] is None or not d["votes"]:
            continue
        d["pairs"] = sum(1 for v in d["votes"] if v[1] == "pair") // 2
        out.append(d)
    return out
