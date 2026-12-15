"""Yukon Hansard speeches (tools/prov_speeches.py --prov yt).

Built 10 November 2026 from a sitting the Mac Mini fetched (29 October 2026,
36-1, No. 52). Like the vote collector, this runs from the Mini only: the
Assembly allowlisted its address and everyone else meets a challenge.

THE SOURCE. /house-business/hansard/recent-hansard-date lists every sitting
from the 23rd Legislature on, newest first, one row each: the date (a
<time datetime>) and the sitting's PDF, /sites/default/files/hansard/
<leg>-<sess>-<n>.pdf. The PDF is the printed Hansard, two columns that
prov_fetch.pdf_text reads in order, one line per printed line:

  Thursday, October 29, 2026 - 1:00 p.m.        the masthead (page 1), then
  ... the cabinet, members and staff lists ...  the front matter (page 2),
  Published under the authority of the Speaker  which ends here
  1427                                          a page number, or the running
  1430 HANSARD Thursday, October 29, 2026       header: furniture
  ORAL QUESTION PERIOD                          a rubric (all capitals)
  Question - Yukon First Nation representation  a subject: "Question -",
  in                                            "Statement -", "Bill No. 205,
  public service                                ... -", "Motion No. 2 -",
                                                over several lines
  Hon. Brad Cathers: Again, the approach ...    a turn: a label and a colon at
                                                the start of a line that
                                                follows a finished sentence
  Hon. Currie Dixon: Agree.                     a polled division: not speech

WHO SPOKE: the label is the Member's printed name ("Hon. Brad Cathers",
"Debra-Leigh Reti"), resolved by the vote collector's resolver (unique or
nothing). Speaker, Chair, Deputy Chair, Clerk and "Some Hon. Members" are
the chair or the House: counted, not stored. Until the 36th Legislature
the label is "Hon. Mr. Clarke" or "Ms. White" and a question is headed
"Question re: ..."; a titled label carries the full name the day's front
matter prints (its hint), which settles the 35th's two Clarkes. Paragraph breaks are not in the
text layer, so a turn is one paragraph.
"""

from __future__ import annotations

import email
import os
import re

from src import prov_names as pn, prov_speeches as sp, prov_store as ps
from src.ingest import prov_yt as base
from src.prov_fetch import Unreadable, pdf_text

PROV = "yt"
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LANGUAGE = "en"
CURRENT_SESSION = base.CURRENT_SESSION
LISTING = base.BASE + "/house-business/hansard/recent-hansard-date"

_ROW = re.compile(r'<time datetime="(\d{4}-\d{2}-\d{2})T[^"]*"[^>]*>.*?</time>.*?'
                  r'href="([^"]*/hansard/(\d+)-(\d+)-(\d+)[^"/]*\.pdf)"', re.S | re.I)
_FURNITURE = re.compile(r"^\s*(?:=====PAGE|\d{1,5}|\d{1,5}\s+HANSARD\s+.*\d{4}|.*\d{4}\s+HANSARD\s+\d{1,5})\s*$")
_CHAIRS = r"(?:Speaker|Deputy Speaker|Chair|Deputy Chair|Clerk|Some Hon\. Members?|All Hon\. Members|Hon\. Members)"
_LABEL = re.compile(r"^((?:Hon\.\s+)?[A-Z][A-Za-z'’.\-]+(?:\s+[A-Z][A-Za-z'’.\-]+){1,3}|"
                    + _CHAIRS + r"):\s*(.*)$")
_SUBJECT = re.compile(r"^Question re:\s*\S.*$|^(?:Question|Statement|Tribute|Motion No\.\s*\d+|Bill No\.\s*\d+|"
                      r"Committee of the Whole Motion No\.\s*\d+|Motion|Point of order|Speaker’s ruling)"
                      r"\b.*—\s*.*$|^In (?:recognition|remembrance) of\b.*$")
_PROC = re.compile(r"^(?:Prayers|Bells|Division|Applause|Visitors introduced|Motion agreed to|"
                   r"Motion negatived|Motion (?:No\. \d+ )?(?:agreed to|negatived)( as amended)?|"
                   r"Speaker leaves the Chair|Speaker resumes the Chair|Chair’s report|"
                   r"Recess|Notices? of motions? accepted|Bill No\. \d+ agreed to|"
                   r"Amendment (?:agreed to|negatived)|Amendment negatived|Clause \d+ agreed to)\s*\.?\s*$", re.I)
_POLL = re.compile(r"^(?:Agree|Disagree|Désaccord|D’accord|D'accord)\.?\s*$", re.I)
_TERMINAL = re.compile(r"[.?!:”\"')\]—]\s*$")
_FUNCTION_END = re.compile(r"\b(?:of|the|and|in|on|for|to|a|an|with|re)\s*$", re.I)
_FRONT_END = re.compile(r"^Published under the authority of the Speaker", re.I)
# "The House adjourned 5:29 p.m." (8 December 2011), "The Housed adjourned at"
# (13 December 2012), "The house adjourned at" (27 March 2014): complete PDFs.
_ADJOURNED = re.compile(r"^The Housed? adjourned (?:at\b|\d)", re.I)
_TITLED = re.compile(r"^(Hon\.\s+)?(?:Mr|Ms|Mrs|Miss|Dr)\.\s+(.+)$")
_NAME = r"[A-Z][A-Za-z'’\-]+"


def _hint(label, front):
    """Until the 36th Legislature a Member is printed "Hon. Mr. Clarke" or
    "Ms. Clarke", and the 35th had two Clarkes. The sitting's own front
    matter names the cabinet "Hon. Nils Clarke" and the other Members bare
    ("Yvonne Clarke"), so a titled label takes the one full name the front
    matter prints with the same surname and the same "Hon." or none."""
    m = _TITLED.match(label)
    if not m or not front:
        return None
    hon, surname = bool(m.group(1)), re.escape(m.group(2).strip())
    found = set()
    for g in re.finditer(r"(Hon\.[ \t]+)?\b(" + _NAME + r")[ \t]+" + surname + r"\b", front):
        if bool(g.group(1)) == hon and g.group(2) != "Hon":
            found.add(g.group(2))
    if len(found) != 1:
        return None
    return "{0} {1}".format(found.pop(), m.group(2).strip())


def _is_rubric(line):
    letters = [c for c in line if c.isalpha()]
    return len(letters) >= 4 and all(c.isupper() for c in letters)


def _clean(text):
    return re.sub(r"\s+", " ", text or "").strip()


def parse_day(text):
    """[turn] from one sitting's PDF text."""
    lines = [l.rstrip() for l in (text or "").splitlines()]
    start = next((i + 1 for i, l in enumerate(lines) if _FRONT_END.match(l.strip())), 0)
    blocks, buf, prev, in_subject = [], [], "", False

    def flush():
        if buf:
            blocks.append(("para", _clean(" ".join(buf))))
            buf.clear()

    for raw in lines[start:]:
        line = raw.strip()
        if not line or _FURNITURE.match(line):
            continue
        if _ADJOURNED.match(line):
            flush()
            break
        if in_subject and blocks and blocks[-1][0] == "subject":
            last = blocks[-1][1]
            if not _LABEL.match(line) and (last.endswith("—") or _FUNCTION_END.search(last)
                                           or line[:1].islower()):
                joined = _clean(last + " " + line)
                blocks[-1] = ("subject", joined, sp.bill_number(joined))
                prev = line
                continue
            in_subject = None                      # the heading is complete: a turn may follow
        # A label, heading or procedural line starts after a finished
        # sentence or a heading; anything else continues the text.
        after_sentence = not prev or bool(_TERMINAL.search(prev)) or in_subject is None
        label = _LABEL.match(line)
        if label and after_sentence:
            flush()
            rest = label.group(2).strip()
            if _POLL.match(rest):
                blocks.append(("break",))  # a polled division: the House, not speech
                prev, in_subject = line, None
                continue
            blocks.append(("label", label.group(1).strip(), rest))
            if rest:
                buf.append(rest)
                blocks[-1] = ("label", label.group(1).strip(), "")
            prev, in_subject = line, False
            continue
        if after_sentence and _is_rubric(line):
            flush()
            blocks.append(("rubric", line.title()))
            prev, in_subject = line, None
            continue
        if after_sentence and _SUBJECT.match(line):
            flush()
            blocks.append(("subject", _clean(line), sp.bill_number(line)))
            prev, in_subject = line, True
            continue
        if after_sentence and _PROC.match(line):
            flush()
            blocks.append(("proc", line))
            prev, in_subject = line, None
            continue
        buf.append(line)
        prev, in_subject = line, False
    flush()
    turns = sp.turns_from_blocks(blocks)
    front = "\n".join(lines[:start])
    for t in turns:
        hint = _hint(t["label"], front)
        if hint:
            t["hint"] = hint
    return turns


# -- the party on the day ---------------------------------------------------
#
# From autumn 2013 the front matter (page 2) lists every Member by group:
# the cabinet under CABINET MINISTERS, then each caucus under its party's
# name. It is printed for the day, so it DATES a party, which the roster and
# the past-members page (a caucus list at dissolution) do not. Before it the
# Hansard prints no list: those votes take theirs from
# config/prov_yt_parties.yaml (fill_reviewed_parties).

PARTY_SOURCE = "party-hansard"
PARTIES = {"yukon party": "Yukon Party", "liberal party": "Yukon Liberal Party",
           "yukon liberal party": "Yukon Liberal Party", "new democratic party": "New Democratic Party",
           "yukon new democratic party": "New Democratic Party", "independent": "Independent"}
_SECTION = re.compile(r"^(CABINET MINISTERS|GOVERNMENT PRIVATE MEMBERS?|(?:OFFICIAL )?OPPOSITION(?: MEMBERS?)?|"
                      r"(?:THIRD|FOURTH) PARTY|INDEPENDENT(?: MEMBERS?)?|LEGISLATIVE STAFF)$")


def parse_party_list(text):
    """[(section, party or None, [line])] from the front matter; [] when the
    Hansard prints no list."""
    lines = [_clean(l) for l in (text or "").splitlines()]
    end = next((i for i, l in enumerate(lines) if _FRONT_END.match(l)), None)
    start = next((i for i, l in enumerate(lines[:end or 0]) if l == "CABINET MINISTERS"), None)
    if start is None:
        return []
    out = []
    for line in lines[start:end]:
        m = _SECTION.match(line)
        if m:
            if m.group(1) == "LEGISLATIVE STAFF":
                break
            out.append((m.group(1), "Independent" if m.group(1).startswith("INDEPENDENT") else None, []))
        elif line.lower() in PARTIES:
            out.append((out[-1][0], PARTIES[line.lower()], []))
        elif line:
            out[-1][2].append(line)
    return out


def resolve_party_list(blocks, members, at_dissolution):
    """({member_key: party}, problems). `members`: {key: (given, [surnames])}
    of the Legislature; `at_dissolution`: {key: party} from the rosters.

    A caucus member has the party printed above the name. The cabinet's is
    the one over the government's private members; a day with none of those
    (the 35th's ministers were the whole Liberal caucus but the Speaker)
    takes the party all the ministers share on the rosters, and none when
    they differ. A name in two groups, or that fits two Members, is left."""
    government = {p for s, p, _l in blocks if s.startswith("GOVERNMENT") and p}
    found, problems = {}, []
    for section, party, lines in blocks:
        text, keys = "\n".join(lines), []
        for key, (given, surnames) in members.items():
            for sur in surnames:
                sames = [k for k, (_g, ss) in members.items() if sur in ss]
                for m in re.finditer(r"(?:^|(?<=\s))([A-Z][A-Za-z'’.\-]+)[ \t]+" + re.escape(sur)
                                     + r"(?![A-Za-z'’\-])", text, re.M):
                    if m.group(1) == given or (len(sames) == 1 and m.group(1) != "Hon."):
                        keys.append(key)
                        break
        if section == "CABINET MINISTERS":
            shared = government or {at_dissolution.get(k) for k in keys}
            party = shared.copy().pop() if len(shared) == 1 else None
            if party is None and keys:
                problems.append("the government's party is not printed and its ministers' rosters differ")
        if party is None:
            if keys and section != "CABINET MINISTERS":
                problems.append("{0}: no party printed over {1}".format(section, ", ".join(sorted(keys))))
            continue
        for key in keys:
            if found.setdefault(key, party) != party:
                problems.append("{0} is listed under two parties".format(key))
                found[key] = None
    return {k: p for k, p in found.items() if p}, problems


def store_party_list(conn, text, date, legislature, session, refresh=True):
    """Store the day's parties as dated terms and write them onto the votes.
    Returns (members given a party, problems)."""
    blocks = parse_party_list(text)
    if not blocks:
        return 0, []
    others = {}
    for a in pn.load_other_surnames(PROV):
        others.setdefault(str(a["member"]), []).append(a["surname"])
    members, parties, ridings = {}, {}, {}
    for key, given, surname, party, riding in conn.execute(
            "SELECT m.member_key, m.given, m.surname, t.party, t.riding FROM prov_members m "
            "JOIN prov_member_terms t USING (prov, member_key) WHERE m.prov=? AND t.legislature=? "
            "AND t.source != ?", (PROV, legislature, PARTY_SOURCE)):
        members[key] = (given, [surname] + others.get(key, []))
        ridings[key] = riding
        if party:
            parties[key] = PARTIES.get(party.lower(), party)
    found, problems = resolve_party_list(blocks, members, parties)
    for key, party in sorted(found.items()):
        ps.extend_term(conn, PROV, key, legislature, party, ridings[key], date, PARTY_SOURCE, party_dated=True)
    if found and refresh:
        ps.refresh_party(conn, PROV, pn.Resolver.from_conn(conn, PROV), legislature, session)
    return len(found), problems


REVIEWED_SOURCE = "party-reviewed"


def load_reviewed_parties(path=None):
    import yaml
    with open(path or os.path.join(ROOT, "config", "prov_yt_parties.yaml"), encoding="utf-8") as fh:
        return yaml.safe_load(fh)["legislatures"]


def fill_reviewed_parties(conn, reviewed=None):
    """Date a party for the days before the Hansard listed the members by
    caucus: the party at the dissolution (past-members) and the reviewed
    spells of those who changed. Stored as dated terms of their own source,
    then written onto the votes. Returns the votes that gained a party."""
    count = lambda: conn.execute(  # noqa: E731
        "SELECT COUNT(*) FROM prov_votes v JOIN prov_divisions d USING (division_key) "
        "WHERE d.prov=? AND v.party_at_vote IS NOT NULL", (PROV,)).fetchone()[0]
    before = count()
    for block in load_reviewed_parties() if reviewed is None else reviewed:
        leg, first, last = int(block["legislature"]), str(block["from"]), str(block["to"])
        spells = {}
        for row in block["spells"]:
            spells.setdefault(row["member"], []).append(
                (row["party"], str(row.get("from") or first), str(row.get("to") or last)))
        for key, party in conn.execute(
                "SELECT DISTINCT member_key, party FROM prov_member_terms WHERE prov=? AND legislature=? "
                "AND source='past-members' AND party IS NOT NULL", (PROV, leg)).fetchall():
            spells.setdefault(key, [(PARTIES.get(party.lower(), party), first, last)])
        for key, rows in sorted(spells.items()):
            ps.replace_terms(conn, PROV, key, [
                {"legislature": leg, "party": party, "riding": None, "start": start, "end": end, "party_dated": 1}
                for party, start, end in rows], REVIEWED_SOURCE, legislature=leg)
        ps.refresh_party(conn, PROV, pn.Resolver.from_conn(conn, PROV), leg)
    return count() - before


def index_rows(html):
    """[(date, href, legislature, session)] of the index page. The session is
    read in the file's name, and the site has misnamed some: 3-34-037.pdf for
    34-3, 34-0-045.pdf, 33-3-75.pdf (2020). A name that disagrees with the
    sittings on both sides, which agree with each other, takes theirs."""
    rows = sorted((d, u, int(l), int(s)) for d, u, l, s, _n in _ROW.findall(html or ""))
    out = []
    for n, (date, href, leg, sess) in enumerate(rows):
        if 0 < n < len(rows) - 1:
            before, after = rows[n - 1][2:], rows[n + 1][2:]
            if before == after != (leg, sess):
                leg, sess = before
        out.append((date, href, leg, sess))
    return out


def list_days(ctx, session):
    leg, sess = base.parse_session(session)
    html = ctx.text(LISTING, "hansard-listing")
    if html is None:
        return []
    listed = index_rows(html)
    rows = [(d, u) for d, u, l, s in listed if (l, s) == (leg, sess)]
    if not listed:
        ctx.gap("yt Hansard: no sitting parsed from {0}".format(LISTING))
    out, seen, per_date = [], set(), {}
    for date, href in sorted(rows):
        url = href if href.startswith("http") else base.BASE + href
        if url in seen:
            continue
        seen.add(url)
        per_date[date] = per_date.get(date, 0) + 1
        part = "-{0}".format(per_date[date]) if per_date[date] > 1 else ""
        out.append({"key": "yt-{0}-{1}-{2}{3}".format(leg, sess, date, part), "date": date,
                    "legislature": leg, "session": sess, "url": url, "document": url})
    return out


def mht_text(raw):
    """The text of a sitting's web-archive edition (.mht), a line a
    paragraph, which the site publishes beside the PDF. 18 April 2013's PDF
    has fonts that name no letters, so this is the only readable copy."""
    for part in email.message_from_bytes(raw).walk():
        if part.get_content_type() == "text/html":
            page = part.get_payload(decode=True).decode("cp1252", "replace")
            body = re.sub(r"(?is)^.*?<body[^>]*>|<!--.*?-->", "", page)
            paras = re.findall(r"(?is)<(?:p|h\d)\b[^>]*>(.*?)</(?:p|h\d)>", body)
            return "\n".join(_clean(sp.text_of(p)) for p in paras)
    raise Unreadable("the .mht holds no HTML page")


def read_day(ctx, day):
    raw = ctx.bytes(day["url"], "hansard-yt-{0}".format(day["key"]), archive=True)
    if raw is None:
        return None, ["the sitting's Hansard PDF was not fetched"]
    text = mht_text(raw) if raw[:12] == b"MIME-Version" else pdf_text(raw)      # Unreadable propagates: read again next run
    # "The House adjourned at 5:30 p.m." on a line of its own; in the 2010
    # layout "House adjourned at 5:28 p.m." after the Speaker's words, mid-line
    # (32-1-252, 8 November 2010).
    if not re.search(r"(?mi)^\s*The Housed? adjourned (?:at\b|\d)|\bHouse adjourned at\s+\d", text):
        raise Unreadable("the Hansard PDF ends before the House adjourned")
    if not ctx.dry_run:
        _n, problems = store_party_list(ctx.conn, text, day["date"], day["legislature"], day["session"])
        for problem in problems:
            ctx.log("  yt {0} members' list: {1}".format(day["date"], problem))
    return parse_day(text), []


# -- recorded votes, as Hansard prints them -----------------------------------

_VOTE_POLL = re.compile(r"please poll the (?:House|Committee)\.?(.*?)the results are\s+(\S+)\s+yeas?,?\s+(?:and\s+)?(\S+)\s+nays?",
                   re.S | re.I)
_VOTE_BALLOT = re.compile(r"(?m)^\s*((?:Hon\.\s+)?[A-Z][^:\n]{2,40}):\s*(Agreed?|Disagreed?|Accord|D[\u2019']accord|D[\u00e9e]saccord)\s*\.?\s*$")
_VOTE_OUTCOME = re.compile(r"(?m)^\s*((?:Motion|Amendment|Subamendment|Bill|Committee of the Whole Motion)\b[^:]{0,220}?"
                      r"\b(agreed to|negatived|defeated|carried))\s*$")
_VOTE_COUNT = {w: i for i, w in enumerate("nil one two three four five six seven eight nine ten eleven twelve thirteen "
                                     "fourteen fifteen sixteen seventeen eighteen nineteen twenty".split())}
_VOTE_COUNT.update({"zero": 0, "no": 0})


def _count(word):
    word = word.strip(".,").lower()
    return int(word) if word.isdigit() else _VOTE_COUNT.get(word)


def parse_polls(text):
    """[division] of a sitting's recorded votes, in the shape
    prov_yt.parse_vp gives: the polled members, the Clerk's count, and the
    outcome line Hansard prints after it ("Motion for Third Reading of Bill
    No. 11 agreed to"), with the heading of the motion voted on."""
    text = text or ""
    out = []
    for m in _VOTE_POLL.finditer(text):
        ballots = [(re.sub(r"\s+", " ", a).strip(), b.lower()) for a, b in _VOTE_BALLOT.findall(m.group(1))]
        after = _VOTE_OUTCOME.search(text, m.end(), m.end() + 700)
        line = _clean(after.group(1)) if after else None
        bill = re.search(r"\bBill No\.\s*(\d+)", line or "")
        stage = re.search(r"\b(First|Second|Third) Reading\b", line or "", re.I)
        question = line
        motion = re.search(r"\bMotion No\.\s*(\d+)", line or "")
        if bill or motion:
            # "Motion No. 198 \u2014 Substance Use Health Emergency / Strategy recommendations"
            heads = re.findall(r"(?m)^\s*({0} No\.\s*{1}\s*(?::[^\n\u2014]*)?\u2014[^\n]*(?:\n(?!Clerk:|Speaker:)[^\n:]*){{0,2}})".format(
                "Bill" if bill else "Motion", (bill or motion).group(1)), text[:m.start()])
            if heads:
                head = re.sub(r"\s*\u2014\s*continued\b.*$", "", _clean(heads[-1].replace("\n", " ")))
                question = "{0}. {1}".format(head, line)
        out.append({
            "seq": len(out) + 1, "yeas": _count(m.group(2)), "nays": _count(m.group(3)),
            "yea_labels": [a for a, b in ballots if not b.startswith(("dis", "d\u00e9s", "des"))],
            "nay_labels": [a for a, b in ballots if b.startswith(("dis", "d\u00e9s", "des"))],
            "question": question or "Recorded vote; Hansard prints no outcome line",
            "result": after.group(2) if after else None,
            "stage": stage.group(1).title() + " Reading" if stage else None,
            "bill_number": bill.group(1) if bill else None,
            "vote_on": "amendment" if re.match(r"(?i)\s*(?:sub)?amendment", line or "") else "motion",
            "problem": None if after else "no outcome line after the poll"})
    return out


def resolver(ctx):
    res = base.make_resolver(ctx.conn)
    return pn.Aliased(res, pn.load_aliases(PROV), base=res)
