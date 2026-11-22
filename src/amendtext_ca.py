"""Canada: the motion or amendment a House of Commons or Senate vote is on (19 October 2026).

src/amendtext.py is the design; this is Parliament of Canada's sources and
identifiers, for both chambers.

THE GAP. A Commons division is stored with the House's subject line
(tools/ca_rollcalls.py): "Opposition Motion (Economic policies)", "Opposition
Motion (Automotive strategy ) (amendment)", "Bill C-12, An Act respecting ...
(report stage amendment) (Motion No. 22)", "Private Members' Business M-62
(...)". The motion's words, which say what the House was asked to do, are
not in it, and a report stage motion's subject is only its bill's long title:
its areas came from the bill or the parenthesis, if at all. A Senate vote is
stored with sencanada.ca's title, "Combatting Hate Act - C-9 - Third Reading
- Amendment (Sen. Martin)": the amendment's text is nowhere in the store.
(Store sha 6875186d5594, 19 October 2026: 4,527 Commons divisions from 40-3
to 45-1 and 404 Senate votes.)

THE SOURCES, all web pages, robots.txt asked for every URL and every
redirect hop (src/robots_guard.guard; ourcommons.ca disallows only /Embed/,
/ErrorPage/, /ParlDataWidgets/, /PublicationSearch/ and /Search/;
sencanada.ca's robots.txt is empty, 19 October 2026):

  * Commons: the division's own page,
    www.ourcommons.ca/Members/en/votes/<parl>/<session>/<number>, whose
    "Motion Text" block prints the question put ("That the House
    recognize ...", "That the motion be amended by adding ..."). About 700 KB
    a page (every member's position is in it), so it is read once and cached.
    Where the block says "The information is not available at this time"
    (report stage motions, older sessions), the page's own link to "the
    published vote in the Journals" is followed and the motion read there:
    the Journals print each division as "... - That Bill C-12, in Clause 47,
    be amended by ... The question was put on Motion No. 22 and it was agreed
    to on the following division: (Division No. 58 -- Vote no 58)", so the
    text is the "That ..." paragraph(s) before the question line above the
    division's own number. One Journals sitting serves every division of the
    day (cached per run).
  * Senate: the vote's details page (sencanada.ca/en/in-the-chamber/votes/
    details/<id>/<session>), only for its link to that day's Journals of the
    Senate, then the Journals, which print every recorded vote as "... The
    question being put on the motion in amendment, it was negatived on the
    following vote: YEAS ... -21 NAYS ... -40". The Journals do not number
    votes, so the link is the day's recorded votes IN ORDER: the Nth vote of
    the day by sencanada.ca's own vote IDs is the Nth "following vote", and
    its printed YEAS and NAYS must equal the vote's stored tallies. Any other
    count, or a mismatch, is a gap, never a guess.

WHICH VOTES. Commons: an opposition motion and its amendments (Supply), a
report stage motion, a private member's or government motion, an Address in
Reply or budget amendment, a motion respecting Senate amendments, and any
reading vote whose subject ends "(amendment)", "(subamendment)", "(reasoned
amendment)" or "(hoist)". Not the bare readings ("That the bill be now read a
second time": nothing to read), nor concurrence in estimates, time
allocation, closure, adjournments or committee reports (their motion is
"be concurred in": the report itself is not read here). Senate: a vote whose
title names an amendment, a subamendment or a motion, unless it is only the
adjournment of its debate.

THE PURPOSE for the ledger gate: the motion as put, whole (up to
amendtext.OPERATIVE_CHARS). A Canadian motion has no considerans: "That the
House recognize ...; accordingly, the House call on ..." and "That Bill C-12
be amended by ..." are the operative words throughout.

Applied to ca_divisions (areas, matched_terms, tier), the only table the 5CA
and the editions read for a Canadian vote.
"""

from __future__ import annotations

import html as htmlmod
import os
import re

from src import amendtext, ca_store, filter as filt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAXONOMY = os.path.join(ROOT, "config", "taxonomy.yaml")
FEED = "ca-amendment-text"
COMMONS_VOTE = "https://www.ourcommons.ca/Members/en/votes/{0}/{1}/{2}"
SENATE_VOTE = "https://sencanada.ca/en/in-the-chamber/votes/details/{0}/{1}-{2}"


def senate_journal_url(row):
    """The Journal day of a Senate vote read from the Journals (key
    senate-<P>-<S>-j<NNN>-<n>, tools/ca_senate_journals.py), else None."""
    key = row.get("key") or row.get("division_key") or ""
    m = re.match(r"^senate-(\d+)-(\d)-j(\d{3})-\d+$", key)
    if not m or not row.get("date"):
        return None
    return "https://sencanada.ca/en/content/sen/chamber/{0}{1}/journals/{2}jr_{3}-e".format(
        m.group(1), m.group(2), m.group(3), str(row["date"])[:10])
SENATE = "https://sencanada.ca"
LOOKBACK_LINES = 120

# Commons subjects whose question has words worth reading.
_AMENDMENT_SUFFIX = re.compile(r"\((?:[^()]*\b)?(?:amendment|subamendment|sub-amendment|reasoned amendment|hoist)"
                               r"(?: to the amendment)?\)\s*(?:\(Motion Nos?\.[^()]*\))?\s*$", re.I)
_COMMONS_DOC_TYPES = ("Report Stage", "Amendment to Report Stage Amendment", "Private Members' Motions",
                      "Government Business", "Address in Reply")
_COMMONS_SUBJECT = re.compile(r"^(?:Opposition Motion|Motion respecting Senate amendments|Budgetary policy \(|"
                              r"Private Members' Business M-|Government Business No\.)", re.I)
_SENATE_TITLE = re.compile(r"\b(?:amendment|sub-?amendment|motion)\b", re.I)
_SENATE_ADJOURN = re.compile(r"\badjournment of (?:the )?(?:debate|senate)\s*$", re.I)
_NOT_AVAILABLE = re.compile(r"information is not available", re.I)
_MOTION_BLOCK = re.compile(r'id="mip-vote-text-collapsible-text"[^>]*>(.*?)</div>', re.S)
_JOURNALS_LINK = re.compile(r'href="(https://www\.ourcommons\.ca/DocumentViewer/[^"#]+)(?:#[^"]*)?"[^>]*>\s*Journals', re.I)
_SENATE_JOURNALS = re.compile(r'href="(/en/content/sen/chamber/\d+/journals/[^"]+)"')
_THAT = re.compile(r"(?:^|[—–-]\s*|:\s*)(That\b.*)$", re.S)
_COMMONS_QUESTION = re.compile(r"^The question was put\b|^Accordingly,", re.I)
_SENATE_QUESTION = re.compile(r"^The question being put\b", re.I)
_SENATE_STOP = re.compile(r"^(?:After debate|Debate\b|The question being put|The Senate resumed|At \d|"
                          r"Ordered|With leave|In amendment|In subamendment|Pursuant to|The Honourable|"
                          r"And on the (?:motion|subamendment))", re.I)
_TALLY = re.compile(r"[—–-]\s*(\d+)\s*$")


def page_lines(markup):
    """The visible text of an HTML page, one block per line."""
    s = re.sub(r"<(script|style)\b.*?</\1>", "", markup or "", flags=re.S | re.I)
    s = re.sub(r"</(?:p|div|h\d|li|tr|td|blockquote)\s*>|<br\s*/?>", "\n", s, flags=re.I)
    s = htmlmod.unescape(re.sub(r"<[^>]+>", " ", s))
    out = []
    for line in s.split("\n"):
        line = re.sub(r"[ \t\xa0  ]+", " ", line).strip()
        if line:
            out.append(line)
    return out


def _join(lines):
    return re.sub(r"\s+", " ", " ".join(lines)).strip()


def commons_candidate(row):
    sub = (row.get("subject") or "").strip()
    return bool(row.get("doc_type") in _COMMONS_DOC_TYPES or _COMMONS_SUBJECT.match(sub)
                or _AMENDMENT_SUFFIX.search(sub))


def senate_candidate(row):
    title = (row.get("subject") or "").strip()
    return bool(_SENATE_TITLE.search(title)) and not _SENATE_ADJOURN.search(title)


def motion_block(markup):
    """The vote page's "Motion Text", or None when the House prints none."""
    m = _MOTION_BLOCK.search(markup or "")
    if not m:
        return None
    text = _join(page_lines(m.group(1)))
    if not text or _NOT_AVAILABLE.search(text):
        return None
    return text


def commons_journal_motion(lines, number):
    """The motion a Commons division was taken on, from the day's Journals:
    the "That ..." text before the question line above "(Division No. N".
    None when the division is not printed there or no motion precedes it."""
    marker = re.compile(r"^\(Division No\.\s*{0}\b".format(int(number)))
    at = next((i for i, ln in enumerate(lines) if marker.match(ln)), None)
    if at is None:
        return None
    q = None
    for i in range(at - 1, max(-1, at - 6), -1):
        if _COMMONS_QUESTION.match(lines[i]) or "on the following division" in lines[i]:
            q = i
            break
    if q is None:
        return None
    floor = max(0, q - LOOKBACK_LINES)
    for i in range(q - 1, floor - 1, -1):
        if lines[i].startswith("(Division No."):
            return None
        m = _THAT.search(lines[i])
        if m and (lines[i].startswith("That") or re.search(r"[—–]\s*That\b", lines[i])):
            return _join([m.group(1)] + lines[i + 1:q])
    return None


def senate_votes(lines):
    """[(motion text or None, yeas, nays)] for each recorded vote in a day's
    Journals of the Senate, in the order printed."""
    out = []
    for i, ln in enumerate(lines):
        if not re.search(r"on the following vote\s*:?\s*$", ln):
            continue
        yeas = nays = None
        section = None
        for later in lines[i + 1:i + 400]:
            if later.upper().startswith("YEAS"):
                section = "y"
            elif later.upper().startswith("NAYS"):
                section = "n"
            elif later.upper().startswith("ABSTENTIONS") or "on the following vote" in later:
                break
            if section == "n" and nays is None and re.match(r"^\s*Nil\.?\s*$", later, re.I):
                nays = 0                       # "NAYS ... Nil" (17 October 2023, 58-0)
                break
            t = _TALLY.search(later)
            if t and section == "y" and yeas is None:
                yeas = int(t.group(1))
            elif t and section == "n" and nays is None:
                nays = int(t.group(1))
                break
        out.append((_senate_motion(lines, i), yeas, nays))
    return out


def _senate_motion(lines, q):
    """The last "That ..." paragraph before the question line q, to the first
    procedural line after it."""
    floor = max(0, q - LOOKBACK_LINES)
    for i in range(q - 1, floor - 1, -1):
        if "on the following vote" in lines[i]:
            return None
        if lines[i].startswith("That"):
            body = [lines[i]]
            for nxt in lines[i + 1:q]:
                if _SENATE_STOP.match(nxt):
                    break
                body.append(nxt)
            return _join(body)
    return None


class CanadaReader(amendtext.Reader):
    cc, table, key_col = "ca", "ca_divisions", "division_key"
    version = "1"

    def __init__(self, client):
        self.client = client
        self._tax = None
        self._pages = {}
        self.day_ids = {}

    def taxonomy(self):
        if self._tax is None:
            self._tax = (filt.load_taxonomy(TAXONOMY),
                         filt.Watchlist(entities=[], bill_titles=[], act_shorts=[]), None)
        return self._tax

    def candidates(self, conn):
        rows = conn.execute(
            "SELECT division_key, chamber, parliament, session, number, date, subject, doc_type, "
            "yeas, nays, areas, bill_number FROM ca_divisions ORDER BY date DESC, division_key").fetchall()
        self.load_days(conn)
        out = []
        for r in rows:
            row = {"key": r[0], "chamber": r[1], "parliament": r[2], "session": r[3], "number": r[4],
                   "date": (r[5] or "")[:10], "subject": r[6], "doc_type": r[7], "yeas": r[8],
                   "nays": r[9], "areas": r[10], "title": r[6], "bill_number": r[11]}
            if (commons_candidate(row) if r[1] == "commons" else senate_candidate(row)):
                out.append(row)
        return out

    def refs(self, row):
        if row["chamber"] == "commons":
            return ["{0}-{1}".format(row["parliament"], row["session"]), str(row["number"])] \
                if commons_candidate(row) else []
        return ["{0}-{1}".format(row["parliament"], row["session"]), str(row["number"])] \
            if senate_candidate(row) else []

    def _get(self, url, slug):
        if url not in self._pages:
            self._pages[url] = self.client.get_text(url, FEED, slug, archive=False)
        return self._pages[url]

    def fetch(self, row, refs):
        if row["chamber"] == "commons":
            return self._commons(row, refs)
        return self._senate(row, refs)

    def _commons(self, row, refs):
        url = COMMONS_VOTE.format(row["parliament"], row["session"], row["number"])
        try:
            page = self.client.get_text(url, FEED, "vote-{0}".format(row["key"]), archive=False)
        except Exception as exc:                        # noqa: BLE001 - fail loud
            return amendtext.unreadable(refs, "vote page {0}: {1}".format(row["key"], str(exc)[:120]))
        text, source = motion_block(page), url
        if text is None:
            link = _JOURNALS_LINK.search(page)
            if not link:
                return amendtext.unreadable(refs, "{0}: no motion text on the vote page and no link to "
                                                  "the Journals".format(row["key"]))
            source = link.group(1)
            try:
                lines = page_lines(self._get(source, "journals-{0}".format(row["key"])))
            except Exception as exc:                    # noqa: BLE001
                return amendtext.unreadable(refs, "Journals for {0}: {1}".format(row["key"], str(exc)[:120]))
            text = commons_journal_motion(lines, row["number"])
            if not text:
                return amendtext.unreadable(refs, "{0}: Division No. {1} has no motion text in the Journals "
                                                  "({2})".format(row["key"], row["number"], source))
        kind = "amendment" if re.search(r"amend", row.get("subject") or "", re.I) else "motion"
        return amendtext.Lookup("ok", refs=refs, texts=[amendtext.entry(
            "Commons division {0} ({1})".format(row["number"], "{0}-{1}".format(row["parliament"], row["session"])),
            kind, row["key"], source, text, text, purpose_chars=amendtext.OPERATIVE_CHARS)])

    def _senate(self, row, refs):
        if senate_journal_url(row):
            # A vote read from the Journals itself (before 2016, no vote page).
            jurl = senate_journal_url(row)
        else:
            url = SENATE_VOTE.format(row["number"], row["parliament"], row["session"])
            try:
                page = self.client.get_text(url, FEED, "senate-vote-{0}".format(row["number"]), archive=False)
            except Exception as exc:                        # noqa: BLE001
                return amendtext.unreadable(refs, "Senate vote page {0}: {1}".format(row["key"], str(exc)[:120]))
            link = _SENATE_JOURNALS.search(page)
            if not link:
                return amendtext.unreadable(refs, "{0}: the vote page links no Journals".format(row["key"]))
            jurl = SENATE + link.group(1)
        try:
            votes = senate_votes(page_lines(self._get(jurl, "senate-journals-{0}".format(row["date"]))))
        except Exception as exc:                        # noqa: BLE001
            return amendtext.unreadable(refs, "Senate Journals {0}: {1}".format(jurl, str(exc)[:120]))
        day = sorted(self.day_ids.get(row["date"], [row["number"]]))
        ours = (row.get("yeas"), row.get("nays"))
        same = [v for v in votes if (v[1], v[2]) == ours]
        if len(votes) != len(day) or (votes[day.index(row["number"])][1:] != ours and len(same) == 1):
            # The day's votes do not pair in order (a vote the store lacks, or
            # one counted apart): one Journals vote with exactly this
            # division's totals is that division (10 November 2026).
            if len(same) != 1:
                return amendtext.unreadable(refs, "{0}: the Journals of {1} print {2} recorded vote(s), the "
                                                  "store holds {3}; which is which is not said".format(
                                                      row["key"], row["date"], len(votes), len(day)))
            text, yeas, nays = same[0]
        else:
            text, yeas, nays = votes[day.index(row["number"])]
        if (yeas, nays) != ours:
            return amendtext.unreadable(refs, "{0}: the Journals' vote {1} of {2} is {3}-{4}, the vote "
                                              "is {5}-{6}".format(row["key"], day.index(row["number"]) + 1,
                                                                  row["date"], yeas, nays, row.get("yeas"),
                                                                  row.get("nays")))
        if not text:
            return amendtext.unreadable(refs, "{0}: no 'That ...' motion before its vote in the Journals "
                                              "({1})".format(row["key"], jurl))
        kind = "amendment" if re.search(r"amend", row.get("subject") or "", re.I) else "motion"
        return amendtext.Lookup("ok", refs=refs, texts=[amendtext.entry(
            "Senate vote {0}".format(row["number"]), kind, row["key"], jurl, text, text,
            purpose_chars=amendtext.OPERATIVE_CHARS)])

    def apply(self, conn, row, result):
        """The default union, less any area a reviewed correction
        (config/ca_area_corrections.yaml) takes off the vote's bill (20
        October 2026): the retag removes it, so the re-apply after it must not
        put it back. C-299 (41-1), area 6 off its report stage division, is
        the case; taxonomy v1.30's veto already stops that match, and this
        holds whatever a later taxonomy does."""
        drop = ca_store.removed_areas(row.get("parliament"), row.get("session"), row.get("bill_number"))
        if drop & set(result.issue_areas or []):
            keep = [a for a in result.issue_areas if a not in drop]
            if not keep:
                return False
            result = filt.FilterResult(matched_terms=list(result.matched_terms or []),
                                       issue_areas=keep, tier=result.tier)
        return super().apply(conn, row, result)

    def load_days(self, conn):
        """Every stored Senate vote ID by date: the order the Journals print them."""
        days = {}
        for date, number in conn.execute("SELECT substr(date,1,10), number FROM ca_divisions "
                                         "WHERE chamber='senate'").fetchall():
            days.setdefault(date, []).append(number)
        self.day_ids = days


def make_reader(client):
    return CanadaReader(client)
