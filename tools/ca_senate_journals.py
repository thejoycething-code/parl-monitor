#!/usr/bin/env python3
"""Senate of Canada recorded votes before 2016, from the Journals of the Senate.

    python3 tools/ca_senate_journals.py --session 41-2
    python3 tools/ca_senate_journals.py --session 40-3 --budget-seconds 2400

WHY (15 November 2026). sencanada.ca's vote pages start with the 42nd
Parliament (tools/ca_senate.py FIRST_PUBLISHED): /votes/41-2, /41-1 and /40-3
render the same 42-1-onward menu and no votes. The store therefore held no
Senate recorded vote from March 2010 to December 2015. The Journals print every
standing vote with the senators' names:

    The motion in amendment was negatived on the following vote:
    YEAS
    The Honourable Senators
    Callbeck, Campbell, Chaput, ... Watt—28
    NAYS
    The Honourable Senators
    Andreychuk, ... Smith (Saurel), ... White—63
    ABSTENTIONS
    The Honourable Senators
    Nil

THE SOURCE. One HTML page a sitting day,
/en/content/sen/chamber/<PS>/journals/<NNN>jr_<YYYY-MM-DD>-e (PS = 403, 411,
412), each linking the day after it. The session index is drawn by script and
links nothing, so the walk starts at day 001 (the session's first sitting,
FIRST_DAY) and follows the "next" links. Every day read is archived.

NAMES. The Journals print surnames ("Smith (Saurel)" where two share one).
A name is matched to ca_senators (every senator who has voted since December
2015, keyed by the Senate's own id). A senator who left before then has no
Senate id in the store: the vote is kept under "senator-j-<surname>" so the
record is complete and checkable, and the note names who was not matched. A
name that matches two senators is treated the same way. The printed total
after each list ("—28") is the tally check: a list whose count differs from
it leaves the division's positions unread (a gap), never guessed.

THE BILL. Often named only where the item opens ("Third reading of Bill
C-304 ..."), far above the vote on an amendment to it; until 15 December 2026
71 of the 156 divisions had none, and votes on C-304, C-36 and S-7 were kept
without positions. item_bill reads the item the vote closes.

PARTY. The Journals print none. The Debates of the Senate print the list of
senators with their political affiliation in the month's first sitting, as an
appendix to the PDF: a vote on our ground takes each senator's party from the
list of its own month, or of the month before (PartyLists). A name the list
does not settle keeps no party; today's affiliation is never used.

THE SAME RULES AS tools/ca_senate.py: every vote stored, positions stored on
our ground only (area 11 hidden), keys never reused: senate-<P>-<S>-j<NNN>-<n>.

Separation guarantee: writes ca_divisions (chamber='senate'), ca_votes and
gaps only. ONE WRITER AT A TIME on the store.
"""

from __future__ import annotations

import argparse
import datetime
import html as htmlmod
import json
import os
import re
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import ca_store, db, drain, filter as filt  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.prov_fetch import Unreadable, pdf_text  # noqa: E402

FEED = "ca-senate-journals"
BASE = "https://sencanada.ca"
DAY = BASE + "/en/content/sen/chamber/{ps}/journals/{name}-e"
# The first sitting of each session sencanada.ca publishes no vote pages for
# (Journals of the Senate, issue 1). 41-2 measured on 15 November 2026.
FIRST_DAY = {"40-3": "2010-03-03", "41-1": "2011-06-02", "41-2": "2013-10-16"}
# Tried forward from FIRST_DAY when issue 1 is not at that date.
SEARCH_DAYS = 7
HIDDEN_AREAS = (11,)
TAXONOMY = os.path.join(ROOT, "config", "taxonomy.yaml")
WATCHLIST = os.path.join(ROOT, "config", "watchlist-ca.yaml")

_NEXT = re.compile(r'href="/en/content/sen/chamber/(\d{3})/journals/(\d{3}jr_\d{4}-\d{2}-\d{2})-e"')
_LIST = r"(Nil|.+?\s*[—–-]\s*\d{1,3})"
_VOTE = re.compile(
    r"(?P<lead>[^.:]{0,400}?\bon the following vote:)\s*"
    r"YEAS\s+The Honourable Senators\s+(?P<y>" + _LIST + r")\s*"
    r"NAYS\s+The Honourable Senators\s+(?P<n>" + _LIST + r")\s*"
    r"ABSTENTIONS\s+The Honourable Senators\s+(?P<a>" + _LIST + r")(?=\s|$)", re.S)
_TOTAL = re.compile(r"\s*[—–-]\s*(\d{1,3})$")
_RESULT = re.compile(r"\bwas\s+(adopted|negatived|agreed to|defeated|carried|lost)\b", re.I)
_BILL = re.compile(r"\bBill\s+([CS])-(\d{1,4})\b")

# Where one item of business ends and the next begins, in the Journals' words.
_ITEM = re.compile(r"o\s+o\s+o|Resuming debate on|\bOrders? No|\bwith leave of the Senate\b|presented the following|"
                   r"\bwas called\b|\bOrdered, That|\bGovernment Notice|\bMotion No|\bthe adoption of the\b|"
                   r"\bNOTICES? OF\b|\bINQUIRIES\b")
DEBATES_PDF = BASE + "/content/sen/chamber/{ps}/debates/pdf/{number:03d}db_{date}-e.pdf"
PARTIES = {"Conservative": "C", "Liberal": "Lib."}      # as the Senate's own vote pages print them
MIN_LISTED = 80                                         # of 105 seats: a shorter list was misread


def page_text(page):
    """The Journal day as one line of text: tags out, whitespace collapsed,
    a word broken over a line ("Fortin-\\nDuplessis") joined."""
    s = re.sub(r"<script.*?</script>|<style.*?</style>", " ", page or "", flags=re.S | re.I)
    s = htmlmod.unescape(re.sub(r"<[^>]+>", " ", s))
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"(\w)- (\w)", r"\1-\2", s)
    return re.sub(r"\(\s+", "(", re.sub(r"\s+\)", ")", s)).strip()


def next_day(page, ps):
    """The next sitting's page name, or None at the session's end."""
    names = [n for p, n in _NEXT.findall(page or "") if p == ps]
    return max(names) if names else None


def _names(block):
    """(labels, printed total) of one list ('Nil' is an empty list)."""
    block = block.strip()
    if block == "Nil":
        return [], 0
    m = _TOTAL.search(block)
    total = int(m.group(1))
    body = block[:m.start()]
    labels = [re.sub(r"\s+", " ", x).strip() for x in body.split(",")]
    return [x for x in labels if x], total


def item_bill(before):
    """The bill of the item a vote closes: the one named last since the item
    opened, or None. `before` is the day's text up to the vote."""
    last = None
    for last in _ITEM.finditer(before):
        pass
    bills = _BILL.findall(before[last.start():]) if last else []
    return "-".join(bills[-1]) if bills else None


_PARTY_END = re.compile(r"[.\s]((?:Independent|Progressive Conservative|Conservative|Liberal)(?: [A-Za-z ().]*)?)$")


def parse_senators_list(text):
    """[(surname, the entry's whole text, affiliation)] from a Debates PDF's
    alphabetical list; [] when the issue prints none or it reads short."""
    out = []
    for page in (text or "").split("=====PAGE"):
        head = re.search(r"Political\s+Affiliation", page)
        if not head:
            continue
        entry = ""
        for line in page[head.end():].splitlines():
            line = line.strip()
            if not line or line == "The Honourable":
                continue
            entry = (entry + " " + line).strip()
            m = _PARTY_END.search(entry)
            if m:
                name = re.split(r",|\s?\. ?\.", entry, maxsplit=1)[0].strip()
                out.append((name, entry, m.group(1).strip()))
                entry = ""
    return out if len(out) >= MIN_LISTED else []


def party_of(label, listed):
    """The affiliation a senators' list prints for a Journal label, or None."""
    base, _p, seat = label.partition("(")
    want, seat = fold(base), fold(seat)
    hits = [e for e in listed if fold(e[0]) == want]
    if len(hits) > 1 and seat:
        hits = [e for e in hits if seat in fold(e[1])]
    found = {e[2] for e in hits}
    return PARTIES.get(next(iter(found)), next(iter(found))) if len(found) == 1 else None


class PartyLists:
    """The senators' list in force on a date, read once a month."""

    def __init__(self, conn, client, parl, sess, log=print):
        self.conn, self.client, self.log = conn, client, log
        self.parl, self.sess, self.read = parl, sess, {}

    def _sitting(self, number, date):
        key = (number, date)
        if key not in self.read:
            url = DEBATES_PDF.format(ps="{0}{1}".format(self.parl, self.sess), number=number, date=date)
            try:
                raw = self.client.get_bytes(url, FEED, "senators-{0}{1}-{2:03d}".format(self.parl, self.sess, number))
                self.read[key] = parse_senators_list(pdf_text(raw))
            except (FetchError, Unreadable) as exc:
                self.log("  senators' list {0}: {1}".format(url, str(exc)[:100]))
                self.read[key] = []
        return self.read[key]

    def on(self, date):
        """The list printed at the first or second sitting of the date's own
        month, else of the month before; [] when neither prints one."""
        month = date[:7]
        before = (datetime.date.fromisoformat(month + "-01") - datetime.timedelta(days=1)).isoformat()[:7]
        for m in (month, before):
            for number, day in self.conn.execute(
                    "SELECT number, date FROM ca_senate_sittings WHERE parliament=? AND session=? AND date LIKE ? "
                    "AND date<=? ORDER BY date LIMIT 2", (self.parl, self.sess, m + "%", date)).fetchall():
                listed = self._sitting(number, day)
                if listed:
                    return listed
        return []


def parse_votes(text):
    """[{lead, result, bill_number, yea, nay, abstain, yeas, nays, abstentions, problem}]"""
    out = []
    for m in _VOTE.finditer(text or ""):
        lists = {}
        problem = []
        for side, key in (("yea", "y"), ("nay", "n"), ("abstain", "a")):
            labels, total = _names(m.group(key))
            lists[side] = (labels, total)
            if len(labels) != total:
                problem.append("{0}: {1} name(s) read, {2} printed".format(side.capitalize(), len(labels), total))
        # The motion's own words: the preceding 1,200 characters, from the
        # last "The question was put" or "motion" sentence on.
        before = text[max(0, m.start() - 1200):m.start()]
        cut = max(before.rfind("The question was put"), before.rfind("The question being put"))
        lead = (before[cut:] if cut >= 0 else before[-500:]) + " " + m.group("lead")
        res = _RESULT.search(m.group("lead"))
        bill = _BILL.search(lead)
        out.append({
            "lead": re.sub(r"\s+", " ", lead).strip(),
            "result": res.group(1).capitalize() if res else None,
            "bill_number": ("{0}-{1}".format(bill.group(1), bill.group(2)) if bill
                            else item_bill(text[:m.end("lead")])),
            "yea": lists["yea"][0], "nay": lists["nay"][0], "abstain": lists["abstain"][0],
            "yeas": lists["yea"][1], "nays": lists["nay"][1], "abstentions": lists["abstain"][1],
            "problem": "; ".join(problem) or None,
        })
    return out


def fold(text):
    t = unicodedata.normalize("NFKD", text or "")
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


class Roster:
    """Journal surname labels -> ca_senators person_id."""

    # A senator whose first stored Senate vote is after this was appointed
    # after December 2015 and cannot be a name in these Journals: "Wells" in
    # 2013 is David Wells, not Kristopher Wells (appointed 2023).
    LATEST_FIRST_VOTE = "2017-01-01"

    def __init__(self, rows, first_vote=None):
        # rows: (person_id, "Surname, Given") as the Senate's vote pages give them.
        self.by_surname = {}
        self.by_full = {}
        first_vote = first_vote or {}
        for pid, name in rows:
            if (first_vote.get(pid) or "") > self.LATEST_FIRST_VOTE:
                continue
            sur, _c, given = (name or "").partition(",")
            sur, given = sur.strip(), given.strip()
            self.by_surname.setdefault(fold(sur), set()).add(pid)
            for full in (given + " " + sur, given.split(" ")[0] + " " + sur if given else sur):
                self.by_full.setdefault(fold(full), set()).add(pid)

    @classmethod
    def from_conn(cls, conn):
        first = dict(conn.execute(
            "SELECT v.person_id, MIN(d.date) FROM ca_votes v JOIN ca_divisions d "
            "ON d.division_key=v.division_key WHERE d.chamber='senate' "
            "AND v.person_id NOT LIKE 'senator-j-%' GROUP BY v.person_id").fetchall())
        rows = [r for r in conn.execute("SELECT person_id, name FROM ca_senators").fetchall()
                if not str(r[0]).startswith("senator-j-")]
        return cls(rows, first)

    def resolve(self, label):
        """(person_id or None, how)."""
        base = re.sub(r"\s*\([^)]*\)", "", label).strip()
        hits = self.by_surname.get(fold(base)) or self.by_full.get(fold(base)) or set()
        if len(hits) == 1:
            return next(iter(hits)), "surname"
        return None, ("ambiguous" if hits else "not on the Senate's vote pages (left before 2016)")


def journal_key(label):
    return "senator-j-" + re.sub(r"\s+", "-", fold(label))


def positions(vote, roster):
    """([(person_id, position, label)], note) for one division."""
    rows, unmatched = [], []
    for side, labels in (("Yea", vote["yea"]), ("Nay", vote["nay"]), ("Abstention", vote["abstain"])):
        for label in labels:
            pid, how = roster.resolve(label)
            if pid is None:
                pid = journal_key(label)
                unmatched.append("{0} ({1})".format(label, how))
            rows.append((pid, side, label))
    note = ("kept by Journal name: " + ", ".join(unmatched)) if unmatched else None
    return rows, note


def on_our_ground(areas):
    return any(a not in HIDDEN_AREAS for a in (areas or []))


def long_titles(conn, parl, sess):
    return {r[0]: r[1] for r in conn.execute(
        "SELECT number, long_title FROM ca_bills WHERE parliament=? AND session=?", (parl, sess))}


def _gap(conn, today, detail):
    conn.execute("INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?,?,?)",
                 (today, FEED, detail))


def store_day(conn, parl, sess, issue, date, votes, roster, tax, wl, titles, today, log=print, lists=None):
    """Store one day's divisions. Returns (stored, ours, gaps)."""
    stored = ours = gaps = 0
    for n, v in enumerate(votes, 1):
        key = "senate-{0}-{1}-j{2:03d}-{3}".format(parl, sess, issue, n)
        subject = v["lead"][-600:]
        res = filt.filter_item(tax, wl, subject, titles.get(v["bill_number"]) or "")
        ca_store.add_bill_key_areas(res, parl, sess, v["bill_number"])
        conn.execute(
            "INSERT INTO ca_divisions (division_key, chamber, parliament, session, number, "
            "date, subject, result, yeas, nays, abstentions, bill_number, areas, "
            "matched_terms, tier, first_seen, last_seen, source) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(division_key) DO UPDATE SET subject=excluded.subject, "
            "result=excluded.result, yeas=excluded.yeas, nays=excluded.nays, "
            "abstentions=excluded.abstentions, bill_number=excluded.bill_number, "
            "areas=excluded.areas, matched_terms=excluded.matched_terms, "
            "tier=excluded.tier, last_seen=excluded.last_seen, source=excluded.source",
            (key, "senate", parl, sess, issue * 100 + n, date, subject, v["result"],
             v["yeas"], v["nays"], v["abstentions"], v["bill_number"],
             json.dumps(res.issue_areas or []),
             json.dumps((res.matched_terms or []) + (res.watchlist_hits or [])),
             res.tier, today, today, "senate-journals"))
        stored += 1
        if not on_our_ground(res.issue_areas):
            continue
        ours += 1
        if v["problem"]:
            _gap(conn, today, "{0}: {1}".format(key, v["problem"]))
            log("  [gap] {0}: {1}".format(key, v["problem"]))
            gaps += 1
            continue
        rows, note = positions(v, roster)
        conn.execute("DELETE FROM ca_votes WHERE division_key=?", (key,))
        listed = lists.on(date) if lists is not None else []
        unknown = []
        for pid, side, label in rows:
            party = party_of(label, listed)
            if party is None:
                unknown.append(label)
            conn.execute("INSERT OR REPLACE INTO ca_votes (division_key, person_id, position, party) "
                         "VALUES (?,?,?,?)", (key, pid, side, party))
        if unknown and lists is not None:
            log("  {0}: no party for {1} of {2}: {3}".format(key, len(unknown), len(rows), ", ".join(unknown)[:120]))
        conn.execute("UPDATE ca_divisions SET positions_fetched=1 WHERE division_key=?", (key,))
        if note:
            log("  {0}: {1}".format(key, note[:160]))
    return stored, ours, gaps


def pull(conn, client, today, session, tax=None, wl=None, log=print, budget=None):
    """Walk the session's Journals from day 001. Returns (days, divisions, ours, gaps)."""
    tax = tax if tax is not None else filt.load_taxonomy(TAXONOMY)
    wl = wl if wl is not None else filt.load_watchlist(WATCHLIST)
    if session not in FIRST_DAY:
        raise ValueError("no Journals start known for {0} (have {1})".format(session, ", ".join(FIRST_DAY)))
    parl, sess = (int(x) for x in session.split("-"))
    ps = "{0}{1}".format(parl, sess)
    roster = Roster.from_conn(conn)
    titles = long_titles(conn, parl, sess)
    lists = PartyLists(conn, client, parl, sess, log=log)
    page, name = None, None
    first = datetime.date.fromisoformat(FIRST_DAY[session])
    for k in range(SEARCH_DAYS + 1):
        name = "001jr_{0}".format((first + datetime.timedelta(days=k)).isoformat())
        try:
            page = client.get_text(DAY.format(ps=ps, name=name), FEED, "{0}-{1}".format(ps, name))
            break
        except FetchError:
            page = None
    if page is None:
        _gap(conn, today, "{0}: Journal issue 1 not found from {1}".format(session, FIRST_DAY[session]))
        conn.commit()
        return 0, 0, 0, 1
    days = divs = ours = gaps = 0
    while page is not None:
        issue, date = int(name[:3]), name[6:]
        votes = parse_votes(page_text(page))
        s, o, g = store_day(conn, parl, sess, issue, date, votes, roster, tax, wl, titles, today, log=log, lists=lists)
        conn.commit()
        days, divs, ours, gaps = days + 1, divs + s, ours + o, gaps + g
        nxt = next_day(page, ps)
        if not nxt or nxt <= name:
            break
        if budget is not None and budget.exhausted():
            log(budget.disclose("Senate Journal days", days) + " (next: {0})".format(nxt))
            break
        name = nxt
        try:
            page = client.get_text(DAY.format(ps=ps, name=name), FEED, "{0}-{1}".format(ps, name))
        except FetchError as exc:
            _gap(conn, today, "{0} {1}: {2}".format(session, name, exc))
            conn.commit()
            log("  [gap] {0} {1}: {2}".format(session, name, str(exc)[:80]))
            gaps += 1
            break
    return days, divs, ours, gaps


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--session", required=True, choices=sorted(FIRST_DAY))
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--budget-seconds", type=float, default=drain.DEFAULT_S)
    args = ap.parse_args()
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    today = datetime.date.today().isoformat()
    conn = ca_store.ensure_schema(db.init_db(db.connect(args.db)))
    days, divs, ours, gaps = pull(conn, client, today, args.session,
                                  budget=drain.Budget(args.budget_seconds))
    print("ca-senate-journals: {0}: {1} day(s) read, {2} division(s), {3} on our ground, "
          "{4} gap(s).".format(args.session, days, divs, ours, gaps))
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
