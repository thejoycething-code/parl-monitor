"""Legislative Assembly of Saskatchewan: dated roster and recorded divisions.

Driven by tools/prov_collect.py --prov sk. Scope: docs/canada-provinces-scope.md
(Saskatchewan: value 5, difficulty 2, 3 for the PDF backfill). www returns
404 for robots.txt and docs.legassembly.sk.ca is an Azure blob with none:
no rules. No WAF.

  * LISTING. The Legislative Meeting Archive, filtered to the Assembly and a
    date range (?Start=&End=&Committee=280140000), lists each sitting day's
    Minutes, Debates and Orders with their real file names. The names are
    taken from it, never constructed: two path roots, YYMMDD in the 29th
    Legislature and YYYYMMDD in the 30th, "Revised" and "-HTML" suffixes,
    and a prorogation day (25 Oct 2023) that carries Minutes for TWO sessions.
  * ROSTER, DATED TO THE DAY. The Assembly's MLA page lists only current
    members, by caucus ("Government Caucus"), not party. Every Hansard PDF
    instead prints, on its second page, the full member list AS AT THAT
    SITTING with constituency and party ("Wilson, Nadine -- Saskatchewan
    Rivers (Ind.)") and the standings. So for every day that has a recorded
    division, that day's Hansard cover is read and each member's term is
    widened to cover exactly that day (prov_store.extend_term). Party at the
    vote is then a fact of the day. The standings are the roster's own
    tally check. The 26th and 27th Legislatures (to spring 2016) print a
    table instead ("Boyd, Hon. Bill SP Kindersley"), with no standings:
    parse_table_cover.
  * DIVISIONS. Minutes ("Votes and Proceedings"). From the 30th Legislature
    an HTML edition (Word export, windows-1252) prints each recorded division
    as a table with one full name per paragraph ("Scott Moe"). Before it, the
    PDF is bilingual and two-column in its prose, but the name lists run
    across the page as surnames, with ridings that wrap ("Ross (Regina /
    Rochdale)"): the shared column-run splitter handles them.
  * VOICE. "it was agreed to and the said bill was accordingly read a second
    time" is a decision without a recorded division; stored as kind='voice'.

Bills (28 October 2026). No per-bill page exists. Three sources, in order:

  * THE MINUTES' OWN LINES ("Bill No. 137 -- <title>") make a bill row
    wherever a sitting is read, classified on its title, the watchlist key
    and the division's text (read_sitting).
  * THE PROGRESS OF BILLS PDF of the current session: the link labelled
    "Progress of Bills" on /legislative-business/bills/. Its /media/<id>/
    path changes with every upload, so it is read from the page, never
    built. The PDF names its own session ("30th Legislature", "2nd
    Session"). Read with prov_fetch.pdf_rows (plain position reading
    dropped fragments on page 2): the columns come from each page's header
    row (the row holding "Member" and "Force On"), every fragment goes to
    the header whose centre is nearest, the title is everything left of
    Member, and a row starts at a bill number. One fragment can run across
    three columns ("Mar 10, 2026 Mar 11, 2026 Mar 12, ": amendment date,
    third reading, assent; Bills 42 and 43 of 30-2), so a fragment holding
    several dates is cut at each date first. It gives stages, sponsor,
    government or private member, and royal assent; each bill's page_url
    is the PDF. After the sittings are read, every reading's date is
    checked against the Minutes' own readings already in the store, and a
    disagreement is a gap (check_stages).
  * THE TEXT, from Publications Saskatchewan (publications.saskatchewan.ca,
    the King's Printer), through the public JSON API its own site's script
    uses, no key. The "First Reading Bills" tree (category 1560) has a node
    per year ("2026") holding "Government Bills 2026", "Private Members'
    Public Bills 2026"...; each lists "Bill 49 - The Income Tax Amendment
    Act, 2026" with a productId; a product names its PDF format, fetched at
    /api/v1/products/<id>/formats/<formatId>/download. The year nodes are
    found by walking the tree, never typed in. Bill numbers run on across a
    Legislature (30-2 starts at 24), so a bill is matched by number AND the
    year of its first reading. No amended reprints are published: the final
    text is the chapter in "Acts (Separate Chapters)" (category 1595) for
    the year of assent ("Chapter 15 - The Defamation Act"), joined to the
    bill by its exact English title. Where a chapter is found it is the
    text read, otherwise the first-reading bill. A text appears weeks to
    months after first reading: a bill with none yet is not a gap, it is
    looked for again next run. robots.txt there answers 404 (no rules).
"""

from __future__ import annotations

import datetime
import io
import html as _html
import json
import re
from urllib.parse import urljoin

from src import prov_classify as pc, prov_names as pn, prov_store as ps
from src.prov_fetch import Unreadable, html_text, pdf_rows, pdf_text, slug

PROV = "sk"
CURRENT_SESSION = "30-3"
BASE = "https://www.legassembly.sk.ca"
ARCHIVE = BASE + "/legislative-business/archive/?Start={0}&End={1}&Committee=280140000"
DEFAULT_WINDOW_DAYS = 60
LISTING_PAGE_CAP = 60          # per calendar-year window of the archive listing
# The archive lists records by DATE across every session, so a window needs
# no session list: tools/prov_collect.py --all-sessions passes the window on.
DATE_DRIVEN = True

BILLS_PAGE = BASE + "/legislative-business/bills/"
PUB_API = "https://publications.saskatchewan.ca/api/v1"
FIRST_READING_ROOT = (1560, "First Reading Bills")      # the tree roots; their
ACTS_ROOT = (1595, "Acts (Separate Chapters)")          # year nodes are walked
# Every host the module reads, spaced at least 2 s apart (none asks for a
# Crawl-delay; robots.txt answers 404 on all three: no rules).
HOSTS = ("www.legassembly.sk.ca", "docs.legassembly.sk.ca", "publications.saskatchewan.ca")
HOST_INTERVAL = 2.0


def year_windows(since, until):
    """[(since, until)] cut at each 31 December: '2010-03-01'..'2011-06-30'
    is two windows."""
    out, lo = [], since
    while lo <= until:
        hi = min(until, "{0}-12-31".format(lo[:4]))
        out.append((lo, hi))
        lo = "{0}-01-01".format(int(lo[:4]) + 1)
    return out

_SESSION_IN_PATH = re.compile(r"/(\d{2})L(\d)S/")


def parse_session(code):
    m = re.match(r"^(\d{1,2})-(\d)$", (code or "").strip())
    if not m:
        raise ValueError("Saskatchewan session must look like 30-2, not {0!r}".format(code))
    return int(m.group(1)), int(m.group(2))


# -- listing ----------------------------------------------------------------

_CARD = re.compile(r'<a data-bs-toggle="collapse" href="#(\d{8})">')
_DOC = re.compile(r'<span>([^(<]+?)\s*\((.*?)</span>', re.S)


def list_records(html):
    """[{date, legislature, session, kind, minutes_pdf, minutes_html, debates}]
    one per Minutes entry; `debates` is that day's Hansard PDF in the SAME
    session, for the cover roster."""
    out = []
    marks = [(m.start(), m.group(1)) for m in _CARD.finditer(html or "")]
    for idx, (pos, ymd) in enumerate(marks):
        body = html[pos:marks[idx + 1][0] if idx + 1 < len(marks) else len(html)]
        date = "{0}-{1}-{2}".format(ymd[:4], ymd[4:6], ymd[6:])
        docs = []
        for label, links in _DOC.findall(body):
            hrefs = [_html.unescape(h) for h in re.findall(r'href="([^"]+)"', links)]
            docs.append((label.strip(), hrefs))
        # THE PRE-2023 LAYOUT (measured 2 October 2026 on a November 2015
        # page): a bare <a href=".../Minutes/27L4S/151126Minutes.pdf">Minutes</a>
        # with no "<span>Minutes (" wrapper, which _DOC never matched -- so a
        # backfill read NOTHING before 2023 and logged no gap. Such links are
        # taken by their path, as prov_sk_hansard.list_debates does.
        if not any(label.startswith("Minutes") for label, _ in docs):
            bare = [_html.unescape(h) for h in re.findall(r'href="([^"]+)"', body)]
            for label, part in (("Minutes", "/Minutes/"), ("Debates", "/Debates/")):
                hs = [h for h in bare if part in h and _SESSION_IN_PATH.search(h)]
                if hs:
                    docs.append((label, hs))
        debates = [h for label, hs in docs if label.startswith("Debates") for h in hs
                   if h.lower().endswith(".pdf")]
        for label, hrefs in docs:
            if not label.startswith("Minutes"):
                continue
            pdf = next((h for h in hrefs if h.lower().endswith(".pdf")), None)
            htm = next((h for h in hrefs if h.lower().endswith(".htm")), None)
            m = _SESSION_IN_PATH.search(pdf or htm or "")
            if not m:
                continue
            leg, sess = int(m.group(1)), int(m.group(2))
            same = [d for d in debates if "/{0}L{1}S/".format(leg, sess) in d]
            out.append({"date": date, "legislature": leg, "session": sess, "label": label,
                        "minutes_pdf": pdf, "minutes_html": htm,
                        "debates": same[0] if same else None})
    return out


def next_page(html):
    m = re.search(r'<a class="[^"]*page-link[^"]*" href="([^"]+)" rel="next">', html or "")
    return urljoin(BASE, _html.unescape(m.group(1))) if m else None


# -- the Hansard cover roster ----------------------------------------------

_COVER = re.compile(r"^\s*(?P<sur>[^,—]+?),\s*(?P<given>[^—]+?)\s+[—–]\s+"
                    r"(?P<riding>.+?)\s+\((?P<party>[^()]+)\)\s*$")


# THE 26th AND 27th LEGISLATURE COVER (measured 2 October 2026 on nine covers,
# March 2010 to November 2015; every cover from the 28th Legislature, June
# 2016 on, is the layout above). A three-column table, party BEFORE riding,
# party as a bare code, and no "Party Standings" line:
#
#   Name of Member Political Affiliation Constituency
#   Belanger, Buckley NDP Athabasca
#   Boyd, Hon. Bill SP Kindersley
#   Huyghebaert, D.F. (Yogi) SP Wood River
#   Vacant  Prince Albert Carlton
#
# The codes are the ones the newer covers print in brackets ("(SP)", "(NDP)"),
# so a member's party reads the same across the change.
_TABLE_HEAD = re.compile(r"^\s*Name of Member\s+Political Affiliation\s+Constituency\s*$", re.M)
_TABLE_ROW = re.compile(r"^(?P<sur>[^,]+?),\s*(?P<given>.+?)\s+(?P<party>[A-Z]{2,4}|Ind\.?)\s+"
                        r"(?P<riding>[A-Z].*?)\s*$")
_VACANT = re.compile(r"^Vacant\b")


def _member(surname, given, riding, party):
    given = " ".join(t for t in given.split() if pn.fold(t).rstrip(".") not in pn.HONORIFICS)
    surname = surname.strip()
    return {"surname": surname, "given": given, "riding": riding.strip(),
            "party": party.strip(), "key": slug(given + " " + surname)}


def parse_table_cover(text):
    """(members, listed) from the 26th-27th Legislature's table cover, or
    None when the text has no such table. There are no standings to check
    against, so `listed` is the number of member lines the table prints
    (every non-blank line under the header that is not "Vacant"): a line the
    pattern misses makes listed != len(members), and roster_for_day records
    that as a gap, exactly as a standings mismatch is recorded."""
    m = _TABLE_HEAD.search(text or "")
    if not m:
        return None
    body = text[m.end():].split("=====PAGE")[0]
    members, listed = [], 0
    for line in body.splitlines():
        s = line.strip()
        if not s or _VACANT.match(s):
            continue
        listed += 1
        row = _TABLE_ROW.match(s)
        if row:
            members.append(_member(row.group("sur"), row.group("given"), row.group("riding"),
                                   row.group("party")))
    return members, listed


def parse_cover(text):
    """(members, standings_total) from a Hansard PDF's second page.
    members: [{surname, given, riding, party, key}]. Either layout: the
    26th-27th Legislature table (parse_table_cover, whose total is the count
    of member lines it prints) or the "Surname, Given — Riding (Party)" list
    with its Party Standings from the 28th on."""
    table = parse_table_cover(text)
    if table is not None:
        return table
    lines = (text or "").splitlines()
    joined, buf = [], ""
    for l in lines:
        s = l.strip()
        if buf:
            s = buf + " " + s
            buf = ""
        if "—" in s and "," in s.split("—")[0] and not s.endswith(")"):
            buf = s          # wrapped riding: join the next line
            continue
        joined.append(s)
    members = []
    for s in joined:
        m = _COVER.match(s)
        if not m or s.startswith(("Speaker", "Premier", "Leader", "Lieutenant", "Clerk")):
            continue
        members.append(_member(m.group("sur"), m.group("given"), m.group("riding"), m.group("party")))
    stand = re.search(r"Standings(.*?)(?:Clerks|$)", text or "", re.S)
    total = sum(int(n) for n in re.findall(r"\)\s*[—–-]\s*(\d+)", stand.group(1))) if stand else None
    return members, total


def roster_for_day(ctx, rec):
    """Read the day's Hansard cover and widen every member's term to it."""
    url = rec["debates"]
    if not url:
        ctx.gap("sk {0}: no Hansard PDF listed for the day, so no roster as at the day".format(rec["date"]))
        return 0
    # Was THIS day's cover read already? A term starts and ends only on a day
    # whose cover was read, so a term that starts or ends on the day says so.
    # A term that merely spans the day does not: read 2012-03-29 after
    # 2015-11-26 and every member on both is "covered" on 2012-04-23 -- but
    # McMillan and Hickie, on the 2012 cover but not the 2015 one, are not,
    # and five 2012 divisions failed the tally (measured 2 October 2026 on a
    # scratch store).
    have = ctx.conn.execute(
        "SELECT COUNT(*) FROM prov_member_terms WHERE prov=? AND source='hansard-cover' "
        "AND (start=? OR end=?)", (PROV, rec["date"], rec["date"])).fetchone()[0]
    if have and not ctx.refresh:
        return have
    raw = ctx.bytes(url, "debates-{0}".format(rec["date"]))
    if not raw:
        return 0
    try:
        text = pdf_text(raw, pages=[1, 2])
    except Unreadable as exc:
        ctx.gap("sk {0}: Hansard cover {1}: {2}".format(rec["date"], url, exc))
        return 0
    members, total = parse_cover(text)
    if not members:
        ctx.gap("sk {0}: no members parsed from the Hansard cover {1}".format(rec["date"], url))
        return 0
    if total is not None and total != len(members):
        ctx.gap("sk {0}: Hansard cover lists {1} member(s), standings say {2}".format(
            rec["date"], len(members), total))
    # The newest cover read is the sitting list: members on it are sitting,
    # everyone else held only on older covers is former. An older cover
    # (a backfill) never changes that.
    newest = ctx.conn.execute("SELECT MAX(end) FROM prov_member_terms WHERE prov=? AND "
                              "source='hansard-cover'", (PROV,)).fetchone()[0]
    is_newest = newest is None or rec["date"] >= newest
    if is_newest:
        ctx.conn.execute("UPDATE prov_members SET sitting=0 WHERE prov=?", (PROV,))
    for m in members:
        ps.upsert_member(ctx.conn, PROV, m["key"], name=m["given"] + " " + m["surname"],
                         surname=m["surname"], given=m["given"],
                         riding=m["riding"] if is_newest else None,
                         party=m["party"] if is_newest else None,
                         sitting=1 if is_newest else None)
        ps.extend_term(ctx.conn, PROV, m["key"], rec["legislature"], m["party"], m["riding"],
                       rec["date"], "hansard-cover")
    ctx.conn.commit()
    return len(members)


# -- Minutes ------------------------------------------------------------------

# "NAYS—N IL" (a spaced word, 28th Legislature) is Nil.
HEADER = re.compile(r"^\s*(YEAS|NAYS)(?:\s*/\s*(?:POUR|CONTRE))?\s*[—–-]+\s*(\d+|N\s?il)\s*$", re.I)
_BILL = re.compile(r"Bill No\.\s*(\d+)\s*[—–-]\s*(.+?)"
                   r"(?=\s+(?:be now read|Projet de loi|/|Moved|The Hon|The Assembly|\[)|\s*$)")
_STAGE = re.compile(r"read (?:a|the)\s+(first|second|third)\s+time", re.I)
# "which was agreed to on the following Recorded Division" (26th-27th
# Legislature, when the Speaker puts the question under a rule) and "it was
# a greed to" (a spaced PDF word, 24 November 2016) are the same results.
_RESULT = re.compile(r"(?:it|which) was (a\s?greed to|negatived)", re.I)
_VOICE = re.compile(r"it was (agreed to|negatived) and the said bill was,? accordingly,? read (?:a|the)\s+"
                    r"(first|second|third)\s+time", re.I)
_PUT_ON = re.compile(r"question being put on the (motion as amended|motion|amendment|subamendment|sub-amendment)",
                     re.I)


def _n(v):
    return 0 if re.sub(r"\s", "", v).lower() == "nil" else int(v)


def blocks_from_html(text):
    """[('h'|'p', text) | ('div', [(header, [names])])] in document order."""
    out = []
    pos = 0
    for m in re.finditer(r"<table.*?</table>", text, re.S | re.I):
        out.extend(_paras(text[pos:m.start()]))
        cols = []
        for td in re.findall(r"<td.*?</td>", m.group(0), re.S | re.I):
            ps_ = [html_text(p) for p in re.findall(r"<p.*?</p>", td, re.S | re.I)]
            ps_ = [p for p in ps_ if p]
            if ps_ and HEADER.match(ps_[0]):
                cols.append((ps_[0], ps_[1:]))
        if cols:
            out.append(("div", cols))
        else:
            out.extend(_paras(m.group(0)))
        pos = m.end()
    out.extend(_paras(text[pos:]))
    return out


def _paras(fragment):
    out = []
    for tag, body in re.findall(r"<(h\d|p)\b[^>]*>(.*?)</\1>", fragment, re.S | re.I):
        t = html_text(body)
        if t:
            out.append(("h" if tag.lower().startswith("h") else "p", t))
    return out


_DROP_CAP = re.compile(r"^\s*[A-Z]\s*$")
_DROP_TAIL = re.compile(r"^\s*(?:[A-Z]{2}|[a-z])")


def join_drop_caps(lines):
    """The 27th Legislature's Minutes open headings and paragraphs with a drop
    capital, which the PDF text gives as a line of its own: "Y" then
    "EAS – 9", "A" then "DJOURNED DEBATES", "B" then "ill No. 127", "T" then
    "he question being put" (measured 2 October 2026 on 12 March 2014 and 19
    November 2015). A lone capital followed by a line that goes on in
    capitals, or in lower case, is one line; "A" before "Bill No." is not."""
    out, i = [], 0
    while i < len(lines):
        if (_DROP_CAP.match(lines[i]) and i + 1 < len(lines) and _DROP_TAIL.match(lines[i + 1])):
            out.append(lines[i].strip() + lines[i + 1].strip())
            i += 2
            continue
        out.append(lines[i])
        i += 1
    return out


def _is_heading(line):
    return len(line) > 3 and re.sub(r"[^A-Za-z]", "", line).isupper()


# The 2020-21 sittings under the sessional order on proxies mark a member
# whose vote a whip cast with an asterisk ("Beck*", "University)*") and
# footnote it under the list ("*proxy vote by Vermette"). The vote is the
# member's own: the mark is dropped and the footnote is furniture, so the
# NAYS that follow it stay in the same division.
_PROXY_NOTE = re.compile(r"^\s*\*\s*proxy vote", re.I)
_PROXY_MARK = re.compile(r"\*(?=\s|$)")


def _furniture(line):
    return pn.is_furniture(line) or bool(_PROXY_NOTE.match(line or ""))


def blocks_from_pdf(text, vocab):
    """The 29th-Legislature PDF as blocks: an all-caps line is a heading, a
    YEAS/NAYS header opens a name run, everything else is prose."""
    lines = join_drop_caps((text or "").splitlines())
    tokens = pn.vocab_tokens(vocab)
    out, i, n = [], 0, len(lines)
    while i < n:
        line = lines[i].strip()
        h = HEADER.match(line)
        if h:
            cols = []
            while i < n and HEADER.match(lines[i].strip()):
                head = lines[i].strip()
                i += 1
                got = []
                while i < n:
                    l = lines[i]
                    if _furniture(l):
                        i += 1
                        continue
                    l = _PROXY_MARK.sub("", l)
                    # A heading in capitals ends the run even with no blank
                    # line before it ("ADJOURNED DEBATES", 12 March 2014):
                    # the members' names are never printed in capitals.
                    if (HEADER.match(l.strip()) or _is_heading(l.strip())
                            or not pn.is_name_line(l, tokens)):
                        break
                    got.append(l)
                    i += 1
                cols.append((head, pn.split_name_run(got, vocab)))
                while i < n and _furniture(lines[i]):
                    i += 1
            out.append(("div", cols))
            continue
        if pn.is_furniture(line):
            pass
        elif _is_heading(line):
            out.append(("h", line))
        else:
            out.append(("p", line))
        i += 1
    return out


def _layout_cells(line):
    """[[offset, text]] of one layout-mode line: two spaces or more part cells."""
    return [[m.start(), m.group(0)] for m in re.finditer(r"\S+(?: \S+)*", line)]


def unwrap_layout(text):
    """pypdf's layout-mode text with each riding wrapped onto the next line
    put back beside its name. The default text keeps a column's wrap next to
    it; layout mode prints a whole row and then its wraps ("Kaeding  Ross
    (Regina  Harrison (Meadow" over "Rochdale)  Lake)"), which read across
    would give Ross both. A line is a row's wrap when every cell on it stands
    under a cell of that row whose bracket is open, or opens one itself."""
    out, row = [], None          # row: the cells of the last line written
    for line in (text or "").splitlines():
        cells = _layout_cells(line)
        if not cells:
            out.append("")
            row = None
            continue
        pairs = []
        for off, words in cells:
            above = next((c for c in row or [] if abs(c[0] - off) <= 3), None)
            is_open = above is not None and above[1].count("(") > above[1].count(")")
            if (is_open and ")" in words) or (above is not None and words.startswith("(")):
                pairs.append((above, words))
        if len(pairs) == len(cells):
            for above, words in pairs:
                above[1] += " " + words
            out[-1] = "  ".join(c[1] for c in row)
            continue
        row = cells
        out.append("  ".join(c[1] for c in cells))
    return "\n".join(out)


def pdf_layout_text(raw):
    """A PDF's text in pypdf's layout mode, wraps put back, or None."""
    try:
        import pypdf
        pages = pypdf.PdfReader(io.BytesIO(raw)).pages
        return "\n=====PAGE\n".join(unwrap_layout(p.extract_text(extraction_mode="layout") or "") for p in pages)
    except Exception:  # the default text stands
        return None


def names_short(divisions):
    """Does a division read fewer names than its header prints?"""
    return any(len(d[names]) < (d[total] or 0) for d in divisions
               for names, total in (("yea_labels", "yeas"), ("nay_labels", "nays")))


def better_parse(parsed, layout, tallies):
    """`layout` (a parse_minutes result) only when it makes the same number of
    divisions, MORE of them tally, and none that tallied stops; else `parsed`.
    tallies(divisions) -> [bool]. On 28 March 2024 pypdf's default text puts
    the 16 names at the top of page 3 after the Speaker's signature, and the
    first NAYS list read 25 of 41."""
    if len(layout[0]) != len(parsed[0]):
        return parsed
    before, after = tallies(parsed[0]), tallies(layout[0])
    if sum(after) > sum(before) and all(a for a, b in zip(after, before) if b):
        return layout
    return parsed


def parse_minutes(blocks):
    """(divisions, voices) from blocks. Names unresolved."""
    divisions, voices = [], []
    stage = bill = None
    bill_titles = {}
    context = []
    previous = None
    seen_voice = set()
    for kind, item in blocks:
        if kind == "h":
            low = item.lower()
            b = _BILL.search(item)
            if b:
                # a bill's own heading inside a stage section: keep the stage
                bill = b.group(1)
                bill_titles.setdefault(bill, b.group(2).strip(" .—"))
            else:
                found = ("First Reading" if "first reading" in low else
                         "Second Reading" if "second reading" in low else
                         "Third Reading" if "third reading" in low else
                         "Committee of the Whole" if "committee of the whole" in low else
                         "Motion" if "motion" in low else None)
                # The 29L PDF prints the French heading on the next line
                # ("COMITÉ PLÉNIER SUR LES PROJETS DE LOI"): a heading that
                # follows a heading and names no stage continues it.
                if found or previous != "h":
                    stage, bill = found, None
            context = [item] if previous != "h" else context + [item]
            previous = kind
            continue
        previous = kind
        if kind == "p":
            for b in _BILL.finditer(item):
                bill = b.group(1)
                bill_titles.setdefault(bill, b.group(2).strip(" .—"))
            # PDF lines wrap mid-phrase ("be now read a / second time"), so
            # the stage and voice patterns are read over the last few lines.
            tail = " ".join(context[-3:] + [item])
            st = _STAGE.findall(tail)
            if st:
                stage = st[-1].title() + " Reading"
            v = _VOICE.search(tail)
            if v and bill and (bill, v.group(2)) not in seen_voice:
                seen_voice.add((bill, v.group(2)))
                voices.append({"bill_number": bill, "stage": v.group(2).title() + " Reading",
                               "result": re.sub(r"\s+", " ", v.group(0))})
            context.append(item)
            continue
        # a division
        printed, labels = {}, {}
        for head, names in item:
            h = HEADER.match(head)
            pos = "Yea" if h.group(1).upper() == "YEAS" else "Nay"
            printed[pos] = _n(h.group(2))
            labels[pos] = names
        text = re.sub(r"\s+", " ", " ".join(context)).strip()
        res = _RESULT.findall(text)
        put = _PUT_ON.findall(text)
        divisions.append({
            "seq": len(divisions) + 1, "yeas": printed.get("Yea"), "nays": printed.get("Nay"),
            "yea_labels": labels.get("Yea", []), "nay_labels": labels.get("Nay", []),
            "question": text[-700:] or None,
            "result": ("it was " + ("negatived" if res[-1].lower() == "negatived" else "agreed to"))
                      if res else None,
            "vote_on": ("amendment" if put and "amend" in put[-1].lower() and "as amended" not in put[-1].lower()
                        else "motion"),
            "stage": stage, "bill_number": bill,
            "problem": None if ("Yea" in printed and "Nay" in printed) else "a YEAS or NAYS list is missing"})
        context = []
    return divisions, voices, bill_titles


def resolver_for(conn, base=None, aliases=None):
    """The roster resolver, wrapped in the reviewed label aliases
    (config/prov_record.yaml), which apply only after it finds nobody, on
    their own day and in their own Minutes. Saskatchewan alone never read
    them: the 'Barrett Kropf' alias of 9 October 2026 changed nothing until
    this wrapper, and the 5 May 2025 division kept failing its tally."""
    base = base or pn.Resolver.from_conn(conn, PROV)
    return pn.Aliased(base, pn.load_aliases(PROV) if aliases is None else aliases, base=base)


def resolve_division(raw, resolver, date, legislature, document=None, reviewed=None, division_key=None):
    """Votes resolved and the tally verdict. With `reviewed` and the
    division's key, a name the Minutes print over their own count that the
    Hansard roll does not read is struck (struck_labels,
    config/prov_record.yaml) before the tally runs."""
    lists, notes = {"Yea": raw["yea_labels"], "Nay": raw["nay_labels"]}, []
    if reviewed is not None and division_key:
        lists, notes = reviewed.strike(division_key, lists, {"Yea": raw["yeas"], "Nay": raw["nays"]})
    votes = []
    for position, labels in (("Yea", lists["Yea"]), ("Nay", lists["Nay"])):
        for k, label in enumerate(labels, 1):
            key, how = resolver.resolve(label, date, legislature, document=document)
            votes.append({"position": position, "ordinal": k, "raw_label": label, "member_key": key,
                          "how": how,
                          "party_at_vote": resolver.party_at(key, date, legislature) if key else None})
    ok, note = ps.tally({"Yea": raw["yeas"], "Nay": raw["nays"]}, votes)
    if raw.get("problem"):
        ok, note = False, "; ".join(x for x in (raw["problem"], note) if x)
    note = "; ".join(x for x in [note] + notes if x) or None
    return votes, ok, note


def _vocab(resolver):
    """Surnames for the 29L column runs, and full names ("Scott Moe") so a
    run of full names splits on members too."""
    vocab = resolver.surname_vocab()
    for m in resolver.members.values():
        if m.get("given") and m.get("surname"):
            vocab.add(tuple(pn.fold(m["given"] + " " + m["surname"]).split()))
    return vocab


def has_division(text):
    """Does the day's Minutes record a division, so that the day's roster is
    needed? The phrase wraps in the 28th Legislature's PDF ("... on the
    following Recorded" / "Division:", 2 June and 24 November 2016, where
    the roster was never read and nobody resolved), so it is matched across
    the line break, and a YEAS or NAYS header line counts on its own."""
    if re.search(r"recorded\s+division", text or "", re.I):
        return True
    return any(HEADER.match(l) for l in join_drop_caps((text or "").splitlines()))


def drop_stale(conn, url, kept):
    """A re-read replaces the record's divisions WHOLE. An earlier parse that
    split one division in two (a proxy footnote between the YEAS and the
    NAYS, June 2020) stored keys a corrected parse no longer makes; left in
    place they stay in the store as gap rows beside the right ones."""
    stale = [k for (k,) in conn.execute(
        "SELECT division_key FROM prov_divisions WHERE prov=? AND source_url=?", (PROV, url))
        if k not in kept]
    for k in stale:
        conn.execute("DELETE FROM prov_votes WHERE division_key=?", (k,))
        conn.execute("DELETE FROM prov_divisions WHERE division_key=?", (k,))
    return len(stale)


def read_sitting(ctx, rec, wl):
    url = rec["minutes_html"] or rec["minutes_pdf"]
    leg, sess, date = rec["legislature"], rec["session"], rec["date"]
    part = None if rec["label"] == "Minutes" else slug(rec["label"].replace("Minutes", ""))
    skey = ps.sitting_key(PROV, leg, sess, date, part)
    if rec["minutes_html"]:
        raw = ctx.text(url, "minutes-{0}".format(date), encoding="cp1252")
        if raw is None:
            return 0, 1
        quick = html_text(raw)
    else:
        data = ctx.bytes(url, "minutes-{0}".format(date))
        if data is None:
            return 0, 1
        try:
            raw = pdf_text(data)
        except Unreadable as exc:
            ctx.gap("{0}: {1}: {2}".format(skey, url, exc))
            ps.store_sitting(ctx.conn, PROV, skey, date, url, status="unreadable")
            return 0, 1
        quick = raw
    if has_division(quick):
        roster_for_day(ctx, rec)
    resolver = resolver_for(ctx.conn)
    vocab = _vocab(resolver.base)
    blocks = blocks_from_html(raw) if rec["minutes_html"] else blocks_from_pdf(raw, vocab)
    reviewed = getattr(ctx, "sk_reviewed", None)
    if reviewed is None:
        reviewed = ctx.sk_reviewed = pn.ReviewedDivisions.load(PROV)

    def division_seq(d):
        return "{0}.{1}".format(part, d["seq"]) if part else d["seq"]

    def read_division(d):
        dkey = ps.division_key(PROV, leg, sess, date, division_seq(d))
        return (dkey,) + resolve_division(d, resolver, date, leg, document=url, reviewed=reviewed, division_key=dkey)

    parsed = parse_minutes(blocks)
    if not rec["minutes_html"] and names_short(parsed[0]):
        layout = pdf_layout_text(data)
        if layout:
            parsed = better_parse(parsed, parse_minutes(blocks_from_pdf(layout, vocab)),
                                  lambda ds: [read_division(d)[2] for d in ds])
    divisions, voices, titles = parsed
    for number, title in titles.items():
        key = ps.bill_key(PROV, leg, sess, number)
        res = pc.classify(ctx.tax, wl, PROV, title=title, bill_key=key)
        ps.store_bill(ctx.conn, {"bill_key": key, "prov": PROV, "legislature": leg, "session": sess,
                                 "number": number, "title_en": title, "areas": res.areas,
                                 "matched_terms": res.terms, "tier": res.tier, "excerpt": res.excerpt})
    gaps = 0
    kept = set()
    for d in divisions:
        seq = division_seq(d)
        dkey, votes, ok, note = read_division(d)
        bkey = ps.bill_key(PROV, leg, sess, d["bill_number"]) if d["bill_number"] else None
        b_areas, b_terms, b_tier = ps.bill_areas(ctx.conn, bkey)
        res = pc.classify(ctx.tax, wl, PROV, texts=[d["question"]], bill_key=bkey,
                          inherit=pc.Result(b_areas, b_terms, b_tier) if b_areas else None)
        kept.add(dkey)
        if not ok:
            gaps += 1
            ctx.gap("{0}: tally check failed ({1}); positions not trusted".format(dkey, note))
        ps.store_division(ctx.conn, {
            "division_key": dkey, "prov": PROV, "legislature": leg, "session": sess, "date": date,
            "seq": seq, "kind": "recorded", "question": d["question"], "vote_on": d["vote_on"],
            "bill_key": bkey, "stage": d["stage"], "result": d["result"], "yeas": d["yeas"],
            "nays": d["nays"], "source_url": url, "areas": res.areas, "matched_terms": res.terms,
            "tier": res.tier, "excerpt": res.excerpt, "positions_ok": 1 if ok else 0,
            "tally_note": note, "votes": votes})
    for k, v in enumerate(voices, 1):
        bkey = ps.bill_key(PROV, leg, sess, v["bill_number"])
        areas, terms, tier = ps.bill_areas(ctx.conn, bkey)
        vkey = ps.division_key(PROV, leg, sess, date, "v{0}-{1}".format(
            v["bill_number"], v["stage"].split()[0].lower()))
        kept.add(vkey)
        ps.store_division(ctx.conn, {
            "division_key": vkey,
            "prov": PROV, "legislature": leg, "session": sess, "date": date, "seq": "v",
            "kind": "voice", "bill_key": bkey, "stage": v["stage"], "result": v["result"],
            "source_url": url, "areas": areas, "matched_terms": terms, "tier": tier})
    drop_stale(ctx.conn, url, kept)
    ps.store_sitting(ctx.conn, PROV, skey, date, url, divisions=len(divisions), voice=len(voices),
                     status="gap" if gaps else "ok")
    ctx.conn.commit()
    return len(divisions), gaps


# -- bills: the Progress of Bills PDF -----------------------------------------

_PROGRESS_LINK = re.compile(r'<a\s[^>]*href="([^"]+)"[^>]*>\s*Progress of Bills\s*</a>', re.I)


def progress_link(html):
    """The current session's Progress of Bills PDF, from the link the bills
    page labels exactly "Progress of Bills" (the older sessions' charts are
    labelled by session). None when the page has no such link."""
    m = _PROGRESS_LINK.search(html or "")
    return urljoin(BASE, _html.unescape(m.group(1))) if m else None


# The header row's cells, left to right (the "Title" cell is left out: the
# title is everything between "*" and "Member"). Measured on 30-2 (5 October
# 2026): No., EN, *, Member, 1st Reading, Royal Rec., Comm. (a referral
# before second reading), 2nd Reading, Comm. (the committee and the date it
# reported), Amend Date, 3rd Reading, Royal Assent, Comes Into Force On.
COLUMNS = ("no", "en", "spec", "member", "first", "royal_rec", "comm_pre", "second",
           "committee", "amend", "third", "assent", "force")
_DATE = re.compile(r"\b([A-Z][a-z]{2}) (\d{1,2}), ?(\d{4})\b")
_DATE_START = re.compile(r"[A-Z][a-z]{2} \d{1,2},")
_MONTHS = {m: i for i, m in enumerate(
    "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1)}
_HEADINGS = {"government bills": "Government Bill",
             "private members' public bills": "Private Members' Public Bill",
             "private bills": "Private Bill"}
_FOOTER = re.compile(r"Page \d+ of \d+|Please visit Publications")
_ORDINAL = r"(\d+)(?:st|nd|rd|th)"
_COMMITTEE = re.compile(r"\b[A-Z]{2,3}(?:/[A-Z]{2,3})*\b")


def iso_dates(text):
    """['2026-03-10', ...] from 'Mar 10, 2026 Mar 11, 2026'."""
    out = []
    for mon, day, year in _DATE.findall(re.sub(r",\s+", ", ", text or "")):
        if mon in _MONTHS:
            out.append("{0}-{1:02d}-{2:02d}".format(year, _MONTHS[mon], int(day)))
    return out


def split_dates(frag):
    """A fragment holding several dates, cut at each date, each piece placed
    in proportion along the fragment: 'Mar 10, 2026 Mar 11, 2026 Mar 12, '
    drawn from x=548 to 694 is three pieces centred near 575, 629 and 675,
    the Amend Date, 3rd Reading and Assent columns."""
    x0, x1, text = frag
    starts = [m.start() for m in _DATE_START.finditer(text)]
    if len(starts) < 2:
        return [frag]
    n = float(len(text))
    if text[:starts[0]].strip():
        starts = [0] + starts
    out = []
    for i, s in enumerate(starts):
        e = starts[i + 1] if i + 1 < len(starts) else len(text)
        out.append((x0 + (x1 - x0) * s / n, x0 + (x1 - x0) * e / n, text[s:e]))
    return out


def _header(frags):
    texts = [t.strip() for _a, _b, t in frags]
    if "Member" in texts and any("Force" in t for t in texts):
        cells = sorted((a, b, t.strip()) for a, b, t in frags if t.strip() != "Title")
        if len(cells) != len(COLUMNS):
            return None
        return {"centres": [(a + b) / 2 for a, b, _t in cells],
                "spec_right": cells[COLUMNS.index("spec")][1],
                "member_left": cells[COLUMNS.index("member")][0]}
    return False


def parse_progress(pages):
    """(session_code, bills, problems) from prov_fetch.pdf_rows output.
    bills: [{number, kind, en_notes, specified, title, member, cells}] with
    `cells` {column: text}. problems: what could not be read, for the gaps."""
    session, problems, bills = None, [], []
    first_lines = " ".join(" ".join(t for _a, _b, t in fr) for y, fr in (pages[0] if pages else [])[:6])
    leg = re.search(_ORDINAL + r" Legislature", first_lines)
    sess = re.search(_ORDINAL + r" Session", first_lines)
    if leg and sess:
        session = "{0}-{1}".format(leg.group(1), sess.group(1))
    kind = None
    for pno, page in enumerate(pages, 1):
        hdr, cur = None, None
        for _y, frags in page:
            line = " ".join(t.strip() for _a, _b, t in frags).strip()
            h = _header(frags)
            if h is None:
                problems.append("page {0}: a header row whose cells are not the {1} expected: "
                                "{2}".format(pno, len(COLUMNS), line[:120]))
                hdr, cur = None, None
                continue
            if h:
                hdr, cur = h, None
                continue
            low = line.lower().replace("’", "'")
            if low in _HEADINGS:
                kind, cur = _HEADINGS[low], None
                continue
            if _FOOTER.search(line):
                cur = None
                continue
            if not hdr:
                continue
            centres = hdr["centres"]
            first = frags[0]
            if re.fullmatch(r"\d{1,4}", first[2].strip()) and (first[0] + first[1]) / 2 < centres[1]:
                cur = {"number": first[2].strip(), "kind": kind, "cells": {}}
                bills.append(cur)
                frags = frags[1:]
            if cur is None:
                continue
            for frag in frags:
                for a, b, t in split_dates(frag):
                    c = (a + b) / 2
                    if a >= hdr["spec_right"] - 2 and c < hdr["member_left"] - 4:
                        col = "title"
                    else:
                        col = COLUMNS[min(range(len(centres)), key=lambda i: abs(centres[i] - c))]
                    cur["cells"].setdefault(col, []).append(t.strip())
    out = []
    for b in bills:
        cells = {k: re.sub(r"\s+", " ", " ".join(v)).strip() for k, v in b["cells"].items()}
        title = re.sub(r"\s*’\s*", "’", cells.get("title", ""))
        out.append({"number": b["number"], "kind": b["kind"], "cells": cells,
                    "en_notes": "EN" in cells.get("en", ""), "specified": "*" in cells.get("spec", ""),
                    "title": title, "member": cells.get("member", "")})
    if pages and not out:
        problems.append("no bills parsed")
    return session, out, problems


# The charts before 2014-2015 (26-3 to 27-3) are another report: no session
# printed, ISO dates, the sponsor's surname alone, and every cell drawn from a
# fixed x. Title cells are overprinted, so no title is read from them.
_OLD_DATES = ((6351, "First Reading"), (9231, "Second Reading"), (12231, "Third Reading"),
              (13191, "Royal Assent"))
_OLD_MEMBER_X, _OLD_FIRST_X = 4800, 6351
_ISO = re.compile(r"\d{4}-\d{2}-\d{2}")


def parse_old_progress(pages):
    """[{number, member, stages: {stage: date}}] from a 2009-2014 chart. A
    date the cell wraps ("2013-" over "11-07") is joined; a cell that is not
    one whole date is left out. The committee's column is not read: its date
    is drawn on the line above its bill."""
    bills = []
    for page in pages:
        cur = None
        for _y, frags in page:
            number = next((t.strip() for a, b, t in frags if 60 <= a <= 180 and b < 700
                           and re.fullmatch(r"\d{1,4}", t.strip())), None)
            if number is None:
                continue
            cur = {"number": number, "member": "", "stages": {}}
            bills.append(cur)
            year = tail = None
            for a, b, t in frags:
                chunks = [c.strip() for c in re.split(r"\s{3,}", t.strip()) if c.strip()]
                if not chunks:
                    continue
                if 1100 <= a <= _OLD_MEMBER_X + 20 and b > _OLD_MEMBER_X + 100 and not _ISO.fullmatch(chunks[0]):
                    if re.fullmatch(r"\d{4}-", chunks[-1]):
                        year = chunks.pop()
                    name = chunks[0] if abs(a - _OLD_MEMBER_X) <= 20 else chunks[-1] if len(chunks) > 1 else ""
                    if re.fullmatch(r"[^\W\d_a-z][^\d]{1,40}", name):
                        cur["member"] = name
                elif abs(a - _OLD_FIRST_X) <= 60 and re.fullmatch(r"\d{4}-", chunks[0]):
                    year = chunks[0]
                elif abs(a - _OLD_FIRST_X) <= 60 and re.fullmatch(r"\d{2}-\d{2}", chunks[0]):
                    tail = chunks[0]
                elif _ISO.fullmatch(chunks[0]):
                    stage = next((n for x, n in _OLD_DATES if abs(a - x) <= 40), None)
                    if stage:
                        cur["stages"][stage] = chunks[0]
            if year and tail and "First Reading" not in cur["stages"]:
                cur["stages"]["First Reading"] = year + tail
    return bills


_SESSION_LINK = re.compile(r'<a\s[^>]*href="(/media/[^"]+\.pdf)"[^>]*>\s*(\d+)(?:st|nd|rd|th) Session '
                           r'(\d+)(?:st|nd|rd|th) Legislature', re.I)


def older_charts(html):
    """{'29-4': url} from the bills page's list of earlier sessions' charts."""
    return {"{0}-{1}".format(leg, sess): urljoin(BASE, _html.unescape(href))
            for href, sess, leg in _SESSION_LINK.findall(html or "")}


def english_title(title):
    """'The Tailgating Act / Loi sur les rassemblements...' -> 'The
    Tailgating Act'; the bilingual titles on Publications Saskatchewan have
    no spaces round the slash ('...Act, 2026/Loi modificative...')."""
    parts = re.split(r"\s*/\s*(?=Loi\b)", title or "", maxsplit=1)
    return parts[0].strip(), (parts[1].strip() if len(parts) > 1 else None)


def title_match_key(title):
    """Exact title, with only the typography folded: curly quotes and runs
    of white space."""
    t = (title or "").replace("’", "'").replace("‘", "'")
    return re.sub(r"\s+", " ", t).strip()


_STAGE_COLUMNS = (("first", "First Reading"), ("second", "Second Reading"),
                  ("committee", "Committee Report"), ("amend", "Amended in Committee"),
                  ("third", "Third Reading"), ("assent", "Royal Assent"))
READINGS = ("First Reading", "Second Reading", "Third Reading")


def bill_record(item, legislature, session, page_url):
    """(record, problems) for prov_store.store_bill from one parsed row."""
    problems = []
    stages = []
    committee = _COMMITTEE.findall(item["cells"].get("committee", ""))
    for col, name in _STAGE_COLUMNS:
        dates = iso_dates(item["cells"].get(col, ""))
        if name in READINGS + ("Royal Assent",) and len(dates) > 1:
            problems.append("{0} {1} dates printed ({2})".format(len(dates), name, ", ".join(dates)))
        for d in dates:
            s = {"stage": name, "date": d, "status": "passed", "division": None}
            if name == "Committee Report" and committee:
                s["committee"] = committee[0]
            stages.append(s)
    if not any(s["stage"] == "First Reading" for s in stages):
        problems.append("no first reading date")
    title_en, title_fr = english_title(item["title"])
    member = item["member"]
    sponsor = None
    if "," in member:
        sur, given = [p.strip() for p in member.split(",", 1)]
        sponsor = (given + " " + sur).strip()
    elif member:
        sponsor = member
    dated = sorted((s for s in stages), key=lambda s: s["date"])
    key = ps.bill_key(PROV, legislature, session, item["number"])
    record = {"bill_key": key, "prov": PROV, "legislature": legislature, "session": session,
              "number": item["number"], "title_en": title_en or None, "title_fr": title_fr,
              "sponsor": sponsor, "is_government": 1 if item["kind"] == "Government Bill" else 0
              if item["kind"] else None, "bill_type": item["kind"], "stages": stages,
              "latest_stage": dated[-1]["stage"] if dated else None,
              "royal_assent": next((s["date"] for s in stages if s["stage"] == "Royal Assent"), None),
              "page_url": page_url}
    return record, problems


# -- bills: the texts on Publications Saskatchewan ----------------------------

def _pub_json(ctx, path, slug_):
    raw = ctx.text(PUB_API + path, slug_)
    if raw is None:
        return None
    try:
        return json.loads(raw)
    except ValueError as exc:
        ctx.gap("sk publications {0}: not JSON ({1})".format(path, exc))
        return None


def year_nodes(tree, year):
    """The child categories of a tree for one year: under First Reading
    Bills the year node ("2026") and its children; under Acts (Separate
    Chapters) the nodes named "2026 New Public Acts", "2026 Amending...". """
    out = []
    for c in (tree or {}).get("childCategories") or []:
        name = (c.get("nameEnglish") or "").strip()
        if name == str(year):
            out.extend(c.get("childCategories") or [])
        elif name.startswith("{0} ".format(year)):
            out.append(c)
    return [c for c in out if c.get("active", True)]


# "Bill 49 - The Income Tax..." (government bills) but "Bill 612 \u2013 The
# Lower Power Bills..." with an en dash (private members' bills, 2026):
# measured 28 October 2026, when the hyphen alone missed all 24 30-2 PMBs.
_PRODUCT = re.compile(r"^\s*(Bill|Chapter)\s+(\d+)\s*[-\u2013\u2014]\s*(.+?)\s*$")


def parse_products(items):
    """[{product_id, kind, number, title_en, title_fr}] from a product list."""
    out = []
    for p in items or []:
        m = _PRODUCT.match(p.get("name") or "")
        if not m or not p.get("productId"):
            continue
        en, fr = english_title(m.group(3))
        out.append({"product_id": p["productId"], "kind": m.group(1), "number": m.group(2),
                    "title_en": en, "title_fr": fr})
    return out


def pdf_format_url(product):
    """The download URL of a product's PDF (the primary English one first).
    Products of 2018 and before print the type as "PDF " (15 December 2026)."""
    formats = [f for f in (product or {}).get("productFormats") or []
               if (f.get("productFormatType") or "").strip().upper() == "PDF" and f.get("productFormatId")]
    if not formats:
        return None
    formats.sort(key=lambda f: (not f.get("isPrimary"), (f.get("language") or "English") != "English"))
    return "{0}/products/{1}/formats/{2}/download".format(
        PUB_API, product.get("productId"), formats[0]["productFormatId"])


class Publications:
    """The two trees and the per-year product lists, each fetched once a run."""

    def __init__(self, ctx):
        self.ctx = ctx
        self.trees = {}
        self.lists = {}

    def tree(self, root):
        cid, name = root
        if cid not in self.trees:
            got = _pub_json(self.ctx, "/categories/{0}".format(cid), "pubsk-category-{0}".format(cid))
            if got is not None and (got.get("nameEnglish") or "").strip() != name:
                self.ctx.gap("sk publications: category {0} is now {1!r}, not {2!r}; its texts were "
                             "not read".format(cid, got.get("nameEnglish"), name))
                got = None
            self.trees[cid] = got
        return self.trees[cid]

    def products(self, root, year, kind):
        """{number: [product]} for one year of one tree."""
        key = (root[0], year)
        if key not in self.lists:
            found = {}
            nodes = year_nodes(self.tree(root), year)
            for node in nodes:
                cid = node.get("categoryId")
                items = _pub_json(self.ctx, "/products?active=true&categoryId={0}".format(cid),
                                  "pubsk-products-{0}".format(cid))
                if items is None:
                    continue
                want = node.get("productCount")
                if isinstance(want, int) and len(items) < want:
                    self.ctx.gap("sk publications category {0} ({1}): {2} product(s) listed, the tree "
                                 "says {3}".format(cid, node.get("nameEnglish"), len(items), want))
                for p in parse_products(items):
                    if p["kind"] == kind:
                        found.setdefault(p["number"], []).append(p)
            self.lists[key] = (found, bool(nodes))
        return self.lists[key][0]

    def bill(self, number, year):
        got = self.products(FIRST_READING_ROOT, year, "Bill").get(str(number)) or []
        return got

    def chapter(self, title_en, year):
        want = title_match_key(title_en)
        out = []
        for ps_ in self.products(ACTS_ROOT, year, "Chapter").values():
            out.extend(p for p in ps_ if title_match_key(p["title_en"]) == want)
        return out


def text_source(ctx, pubs, record):
    """(product_id, kind, label) of the text to read for a bill, or None when
    none is published yet: the chapter of the year of assent when its title
    matches, else the first-reading bill of the year of first reading."""
    first = next((s["date"] for s in record["stages"] if s["stage"] == "First Reading"), None)
    if record.get("royal_assent") and record.get("title_en"):
        ch = pubs.chapter(record["title_en"], record["royal_assent"][:4])
        if len(ch) > 1:
            ctx.gap("{0}: {1} chapters titled {2!r} in {3}; none chosen".format(
                record["bill_key"], len(ch), record["title_en"], record["royal_assent"][:4]))
        elif ch:
            return ch[0]["product_id"], "chapter", "Chapter {0}".format(ch[0]["number"])
    if not first:
        return None
    bills = pubs.bill(record["number"], first[:4])
    if len(bills) > 1:
        same = [b for b in bills if title_match_key(b["title_en"]) == title_match_key(record["title_en"])]
        bills = same if len(same) == 1 else bills
    if len(bills) > 1:
        ctx.gap("{0}: {1} first-reading bills numbered {2} in {3}; none chosen".format(
            record["bill_key"], len(bills), record["number"], first[:4]))
        return None
    if bills:
        return bills[0]["product_id"], "bill", "Bill {0} ({1})".format(record["number"], first[:4])
    return None


def read_text(ctx, product_id, label):
    """(text_url, text) of a product's PDF, or (url_or_None, None)."""
    product = _pub_json(ctx, "/products/{0}".format(product_id), "pubsk-product-{0}".format(product_id))
    if product is None:
        return None, None
    url = pdf_format_url(product)
    if not url:
        ctx.gap("sk publications product {0} ({1}): no PDF format listed".format(product_id, label))
        return None, None
    raw = ctx.bytes(url, "pubsk-pdf-{0}".format(product_id))
    if raw is None:
        return url, None
    try:
        body = pdf_text(raw)
    except Unreadable as exc:
        ctx.gap("sk publications {0} ({1}): {2}".format(url, label, exc))
        return url, None
    return url, (body or "").strip() or None


ASSEMBLY_BILL = "https://docs.legassembly.sk.ca/legdocs/Bills/{0}L{1}S/Bill{0}-{2}.pdf"


def assembly_text(ctx, legislature, session, number):
    """(url, text) of a bill as introduced, from the Assembly's own document
    server, or (None, None). Its address is the session and the number, so no
    title is needed; the bill must print that number. It holds a bill within
    days of first reading, months before the Publications Centre (15 December
    2026: 30-3's Bills 61 to 87 were there and in no catalogue)."""
    url = ASSEMBLY_BILL.format(legislature, session, number)
    raw = ctx.bytes_if_there(url, "assembly-bill-{0}-{1}-{2}".format(legislature, session, number))
    if raw is None:
        return None, None
    try:
        body = (pdf_text(raw) or "").strip()
    except Unreadable as exc:
        ctx.gap("sk bill {0}: {1}".format(url, exc))
        return None, None
    if not re.search(r"\bN\s*o\s*\.?\s*{0}\b".format(re.escape(str(number))), body[:3000], re.I):
        ctx.gap("sk bill {0}: the text does not print No. {1}; not read".format(url, number))
        return None, None
    return url, body


def fetch_bills(ctx, wl):
    """The Progress of Bills, then each bill's text. Returns (stats, records)."""
    page = ctx.text(BILLS_PAGE, "bills-page")
    if page is None:
        return {"bills": 0}, []
    url = progress_link(page)
    if not url:
        ctx.gap("sk bills page {0}: no link labelled 'Progress of Bills'".format(BILLS_PAGE))
        return {"bills": 0}, []
    raw = ctx.bytes(url, "progress-of-bills")
    if raw is None:
        return {"bills": 0}, []
    try:
        pages = pdf_rows(raw)
    except Unreadable as exc:
        ctx.gap("sk Progress of Bills {0}: {1}".format(url, exc))
        return {"bills": 0}, []
    code, items, problems = parse_progress(pages)
    for p in problems:
        ctx.gap("sk Progress of Bills {0}: {1}".format(url, p))
    if not code:
        ctx.gap("sk Progress of Bills {0}: its session is not printed on page 1; nothing "
                "stored".format(url))
        return {"bills": len(items)}, []
    if code != CURRENT_SESSION:
        ctx.gap("sk Progress of Bills {0} is for session {1}, newer than CURRENT_SESSION {2}: "
                "set CURRENT_SESSION in src/ingest/prov_sk.py".format(url, code, CURRENT_SESSION)
                if parse_session(code) > parse_session(CURRENT_SESSION) else
                "sk Progress of Bills {0} is for session {1}, not CURRENT_SESSION {2}".format(
                    url, code, CURRENT_SESSION))
    leg, sess = parse_session(code)
    ctx.log("  sk Progress of Bills ({0}, {1}): {2} bill(s)".format(code, url, len(items)))
    if ctx.dry_run:
        return {"bills": len(items)}, []
    pubs = Publications(ctx)
    records, texts, pending, chapters = [], 0, 0, 0
    out_of_time = False
    for it in items:
        record, issues = bill_record(it, leg, sess, url)
        for p in issues:
            ctx.gap("{0} (Progress of Bills {1}): {2}".format(record["bill_key"], url, p))
        if record["sponsor"]:
            sk_key = slug(record["sponsor"])
            if ctx.conn.execute("SELECT 1 FROM prov_members WHERE prov=? AND member_key=?",
                                (PROV, sk_key)).fetchone():
                record["sponsor_key"] = sk_key
        records.append(record)
        if not out_of_time and ctx.budget is not None and ctx.budget.exhausted():
            ctx.log(ctx.budget.disclose("bill texts", texts))
            out_of_time = True
        source = None if out_of_time else text_source(ctx, pubs, record)
        have = ctx.conn.execute("SELECT text_read, text_url FROM prov_bills WHERE bill_key=?",
                                (record["bill_key"],)).fetchone()
        done = bool(source and have and have[0] and have[1]
                    and "/products/{0}/formats/".format(source[0]) in have[1])
        early = (None, None)
        if source is None and not out_of_time and not (have and have[0]):
            early = assembly_text(ctx, leg, sess, record["number"])
            pending += 0 if early[1] else 1
        if (source is None and not early[1]) or (done and not ctx.refresh):
            if have and have[0]:
                ps.store_bill(ctx.conn, dict(record, text_read=0, areas=None))
            else:
                res = pc.classify(ctx.tax, wl, PROV, title=record["title_en"], bill_key=record["bill_key"])
                ps.store_bill(ctx.conn, dict(record, text_read=0, areas=res.areas, matched_terms=res.terms,
                                             tier=res.tier, excerpt=res.excerpt))
            continue
        text_url, body = early if source is None else read_text(ctx, source[0], source[2])
        texts += 1 if body else 0
        chapters += 1 if body and source and source[1] == "chapter" else 0
        res = pc.classify(ctx.tax, wl, PROV, title=record["title_en"], texts=[body] if body else [],
                          bill_key=record["bill_key"])
        ps.store_bill(ctx.conn, dict(record, text_url=text_url if body else None,
                                     text_read=1 if body else 0, areas=res.areas,
                                     matched_terms=res.terms, tier=res.tier, excerpt=res.excerpt))
    ctx.conn.commit()
    ctx.log("  sk bills {0}: {1} on the Progress of Bills, {2} text(s) read ({3} final chapter(s)), "
            "{4} with no text published yet".format(code, len(items), texts, chapters, pending))
    return {"bills": len(items), "bill_texts": texts, "bill_chapters": chapters,
            "bills_no_text_yet": pending}, records


def minutes_readings(conn, bill_key):
    """{stage: {dates}} of the readings the Minutes record for a bill: a
    voice decision ("accordingly read a second time"), or a recorded
    division on the main motion that was agreed to."""
    out = {}
    for stage, date in conn.execute(
            "SELECT stage, date FROM prov_divisions WHERE prov=? AND bill_key=? AND stage IN (?,?,?) "
            "AND (kind='voice' OR (kind='recorded' AND vote_on='motion' AND result LIKE '%agreed%'))",
            (PROV, bill_key) + READINGS):
        out.setdefault(stage, set()).add(date)
    return out


def check_stages(ctx, records):
    """Each reading the Progress of Bills dates, against the Minutes' own
    readings in the store. A reading the Minutes date otherwise is a gap,
    and the stage is stored marked so ("status": "disagrees with the
    Minutes", with the Minutes' dates). A reading the Minutes have not
    recorded (not read yet, or outside every window read) is not checked."""
    disagree = 0
    for record in records:
        minutes = minutes_readings(ctx.conn, record["bill_key"])
        changed = False
        for s in record["stages"]:
            have = minutes.get(s["stage"])
            if not have or s["date"] in have:
                continue
            disagree += 1
            changed = True
            s["status"] = "disagrees with the Minutes"
            s["minutes_dates"] = sorted(have)
            ctx.gap("{0}: the Progress of Bills dates {1} {2}, the Minutes {3} ({4})".format(
                record["bill_key"], s["stage"], s["date"], ", ".join(sorted(have)), record["page_url"]))
        if changed:
            ctx.conn.execute("UPDATE prov_bills SET stages=? WHERE bill_key=?",
                             (json.dumps(record["stages"]), record["bill_key"]))
    ctx.conn.commit()
    return disagree


def collect(ctx, session=None, roster=True, bills=True):
    """--session narrows the records to one legislature-session; the window
    is --since/--until (default: the last 60 days, said out loud)."""
    want = parse_session(session) if session and session != CURRENT_SESSION else None
    ctx.tax = pc.load_taxonomy()
    wl = pc.load_watchlist(PROV)
    until = ctx.until or datetime.date.today().isoformat()
    since = ctx.since or (datetime.date.fromisoformat(until)
                          - datetime.timedelta(days=DEFAULT_WINDOW_DAYS)).isoformat()
    if not ctx.since:
        ctx.log("  sk: no --since; reading the {0} days to {1}".format(DEFAULT_WINDOW_DAYS, until))
    if hasattr(ctx.client, "set_host_throttle"):
        for host in HOSTS:
            ctx.client.set_host_throttle(host, HOST_INTERVAL)
    # The bills first (their text classification is what the divisions read
    # later inherit), for the current session only: the Progress of Bills
    # on the bills page is always the current session's.
    bill_stats, bill_records = {}, []
    if bills and session in (None, CURRENT_SESSION):
        bill_stats, bill_records = fetch_bills(ctx, wl)
    records, pages = [], 0
    # The archive is asked one calendar year at a time, each with its own
    # page cap, so a backfill to 2010 (some 115 listing pages) is never cut
    # off in silence by a cap sized for a week; a year that still has a next
    # page at the cap is a gap.
    for lo, hi in year_windows(since, until):
        url, n = ARCHIVE.format(lo, hi), 0
        while url and n < LISTING_PAGE_CAP:
            page = ctx.text(url, "archive-{0}-{1}-{2}".format(lo, hi, n))
            if page is None:
                break
            records.extend(list_records(page))
            n += 1
            url = next_page(page)
        if url and n >= LISTING_PAGE_CAP:
            ctx.gap("sk archive {0}..{1}: still a next page after {2} listing pages; the rest of "
                    "that window was not listed".format(lo, hi, LISTING_PAGE_CAP))
        pages += n
    listed = {r["minutes_pdf"] for r in records}
    for r in pn.load_unlisted_records(PROV):
        if r["record"] not in listed:
            leg, sess = (int(x) for x in r["session"].split("-"))
            records.append({"date": r["date"], "legislature": leg, "session": sess, "label": "Minutes",
                            "minutes_pdf": r["record"], "minutes_html": None, "debates": r.get("debates")})
    records = [r for r in records if since <= r["date"] <= until]
    if want:
        records = [r for r in records if (r["legislature"], r["session"]) == want]
    records.sort(key=lambda r: (r["date"], r["label"]))
    stats = dict(bill_stats, records_listed=len(records), listing_pages=pages)
    if ctx.dry_run:
        return stats
    read = divs = gaps = 0
    for rec in records:
        url = rec["minutes_html"] or rec["minutes_pdf"]
        if not ctx.refresh and ps.sitting_done(ctx.conn, url):
            continue
        if ctx.stop():
            break
        ctx.records_read += 1
        n, g = read_sitting(ctx, rec, wl)
        read += 1
        divs += n
        gaps += g
    stats.update({"records_read": read, "divisions": divs, "tally_gaps": gaps})
    if bill_records:
        stats["bill_stage_disagreements"] = check_stages(ctx, bill_records)
    return stats
