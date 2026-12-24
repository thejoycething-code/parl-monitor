#!/usr/bin/env python3
"""Wisconsin roll calls held as totals only, named from the Legislature's journals (24 December 2026).

Open States lists about 270 Wisconsin roll calls on our ground (2017-2026) with a tally and no names. Most
are committee votes reported in the chamber's journal, and link the journal entry itself:

    https://docs.legis.wisconsin.gov/document/journals/2025/hist218613
      -> 302 /2025/related/journals/assembly/20260115/_120   (the day's journal, as HTML)

where the entry reads "hist218613 Passage: Ayes: 5 - Representatives Tusler, B. Jacobson, Donovan, Gustafson,
and Sortwell. Noes: 3 - Representatives Ortiz-Velez, Hysell, and Spaude." docs.legis.wisconsin.gov times out
from the UK and from Tor's US exits, but answers GitHub's US runners, so the pages are read through the
GitHub relay (src/us_relay.py; the host is under `github:` in config/geo_routes.yaml): one link a day and
chamber, since the day's page holds every entry of it, at most 15 pages a run.

An entry gives the vote only when its Ayes and Noes lists name exactly the tally Open States holds. Names are
stored as Open States stores Wisconsin's ("JACOBSON, B", "TUSLER"), and each gets the person Open States gives
that name in the same session and chamber, or the chamber's one legislator of that surname; otherwise it is
kept unlinked. A roll call linking an amendment or a committee record (most are floor votes on the budget) is
found in its bill's history (/2025/proposals/ab50), whose action of the same day and chamber reading exactly as
Open States' motion links the journal entry (24 December 2026); a long day's journal comes in parts, so an entry
not on its day's first page is asked for by its own link. Nothing is deleted: a held vote has no names to
replace.

    python3 tools/us_states_wi_votes.py [--dry-run]       # exit 3: some not matched (gaps, not failures)
"""

from __future__ import annotations

import argparse
import html
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, us_states_store as uss  # noqa: E402
from src.http import HttpClient  # noqa: E402
import us_states  # noqa: E402

FEED = "us-states-wi-votes"
HOST = "docs.legis.wisconsin.gov"
HIST = re.compile(r"/document/journals/(\d{4})/hist(\d+)$")
ANCHOR = re.compile(r'<a\b[^>]*href="/document/journals/\d{4}/hist(\d+)"[^>]*>\s*hist\d+\s*</a>', re.I)
LIST = re.compile(r"\b(Ayes|Noes|Absent or not voting|Paired)\s*:\s*(\d+)\b")
FLOOR = re.compile(r"\b(Ayes|Noes|Absent or not voting|Paired)\s*[-\u2013\u2014]\s*(.*?)\s*[-\u2013\u2014]\s*(\d+)\s*\.")
CHAMBER = {"representative": "lower", "representatives": "lower", "senator": "upper", "senators": "upper"}
BILL_ONLY = re.compile(r"^(?:Assembly|Senate) (?:Joint |Concurrent )?(?:Bill|Resolution) \d+\s*$")
OPTION = {"Ayes": "yes", "Noes": "no", "Absent or not voting": "not voting", "Paired": "paired"}
# The site answers slowly, and one page that fails fails its whole run: small runs (src/us_relay.MOST is 15).
BATCH = int(os.environ.get("WI_RELAY_BATCH") or 6)
# Seconds of relay reading before the rest is left for the next run, so a job always stores what it read
# (24 December 2026: a slow site ran one into its timeout with nothing stored). Read runs are kept six hours.
BUDGET_S = int(os.environ.get("WI_BUDGET_S") or 2400)
HOUSE = {"asm.": "lower", "sen.": "upper"}
ROW = re.compile(r"<tr\b.*?</tr>", re.S | re.I)
ROW_HIST = re.compile(r'href="(?:https?://docs\.legis\.wisconsin\.gov)?/document/journals/\d{4}/hist(\d+)"', re.I)


def page_text(page_html):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", page_html or "")).split())


def entries(page_html):
    """{hist id: entry text} of a journal page: the text after each entry's hist link, up to the next."""
    page_html = re.sub(r"<(script|style)\b.*?</\1>", " ", page_html or "", flags=re.S | re.I)
    # The journal sets a word across two spans at times ("Sen</span><span>ators", "No</span><span>es").
    page_html = re.sub(r"(?<=[A-Za-z])(?:</?(?:span|b|i|em|strong|font|u)\b[^>]*>)+(?=[a-z])", "", page_html)
    marks = list(ANCHOR.finditer(page_html))
    out, order = {}, []
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(page_html)
        if m.group(1) not in out:
            out[m.group(1)] = page_text(page_html[m.end():end])
            order.append(m.group(1))
    # A Senate committee report lists several bills, each its own entry ("hist224689 Assembly Bill 674"), then
    # the one vote they share: an entry that is only a bill's name takes the lists of the entry after it.
    shared = None
    for hist in reversed(order):
        text = out[hist]
        if LIST.search(text):
            shared = text[LIST.search(text).start():]
        elif shared and BILL_ONLY.match(text):
            out[hist] = text + " " + shared
        else:
            shared = None
    return out


def label(name):
    """A journal name as Open States prints Wisconsin's: "B. Jacobson" -> "JACOBSON, B"; "O'Connor" ->
    "O'CONNOR"; "Habush Sinykin" -> "HABUSH SINYKIN"."""
    name = " ".join(name.split())
    m = re.match(r"^([A-Z])\.\s*(.+)$", name)
    if m:
        return "{0}, {1}".format(m.group(2).upper(), m.group(1))
    return name.upper()


def split_names(text):
    """ "Representatives Tusler, B. Jacobson, and Sortwell" -> ["Tusler", "B. Jacobson", "Sortwell"]; a joint
    committee's "Senator Marklein and Representative Born; Senators Testin and Quinn" -> four, each with the
    chamber its title gives (split_names_chambers)."""
    return [n for n, _ in split_names_chambers(text)]


def split_names_chambers(text):
    out = []
    if (text or "").strip().lower() in ("", "none"):
        return out
    chamber = None
    for group in re.split(r";", text or ""):
        for piece in re.split(r",", group):
            piece = re.sub(r"^\s*and\s+", "", piece.strip())
            for part in re.split(r"\s+and\s+", piece):
                part = part.strip()
                m = re.match(r"^(Representatives?|Senators?)\s+", part)
                if m:
                    chamber = CHAMBER[m.group(1).lower()]
                    part = part[m.end():].strip()
                if part:
                    out.append((part, chamber))
    return out


def names_segment(text):
    """The names after a list's count: "- Representatives Tusler, B. Jacobson, and Sortwell. ..." up to the full
    stop that ends them (an initial's stop, "B.", does not)."""
    m = re.match(r"\s*[-\u2013\u2014]\s*", text)
    if not m:
        return ""
    text = text[m.end():]
    for stop in re.finditer(r"\.", text):
        if not re.search(r"(?:^|[\s,])[A-Z]$", text[:stop.start()]):
            return text[:stop.start()]
    return text


def lists(text):
    """{option: [(journal name, chamber)]} and {option: count} from one entry, in the committee form ("Ayes: 5 -
    Representatives ...") or the floor form ("Ayes - Senators ... - 12."). Only the first of each list counts
    (an entry holds one vote)."""
    names, counts = {}, {}
    marks = list(LIST.finditer(text or ""))
    for i, m in enumerate(marks):
        o = OPTION[m.group(1)]
        if o in counts:
            continue
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        counts[o] = int(m.group(2))
        names[o] = split_names_chambers(names_segment(text[m.end():end])) if counts[o] else []
    if not counts:
        for m in FLOOR.finditer(text or ""):
            o = OPTION[m.group(1)]
            if o not in counts:
                counts[o] = int(m.group(3))
                names[o] = split_names_chambers(m.group(2))
    return names, counts


def rows_for(text, vote):
    """[(label, option)] for the vote, or None unless the lists name exactly its tally."""
    names, counts = lists(text)
    if (counts.get("yes"), counts.get("no")) != (vote["yes"], vote["no"]):
        return None
    if any(len(names.get(o, [])) != counts[o] for o in counts):
        return None
    return [(label(n), o, c) for o in ("yes", "no", "not voting", "paired") for n, c in names.get(o, [])]


def hist_url(url):
    """The vote's journal entry over HTTPS, and its hist id; (None, None) for any other link."""
    m = HIST.search((url or "").strip())
    if not m or HOST not in (url or ""):
        return None, None
    return "https://{0}/document/journals/{1}/hist{2}".format(HOST, m.group(1), m.group(2)), m.group(2)


def held(conn):
    for vid, session, date, chamber, yes, no, other, url, motion, ident in conn.execute(
            "SELECT v.vote_id, v.session, v.date, v.chamber, v.yes, v.no, v.other, v.url, v.motion, b.identifier "
            "FROM uss_votes v LEFT JOIN uss_bills b ON b.bill_id = v.bill_id "
            "WHERE v.state = 'wi' AND COALESCE(v.positions, 0) = 0 AND COALESCE(v.yes, 0) + COALESCE(v.no, 0) > 0 "
            "ORDER BY v.date").fetchall():
        yield {"vote_id": vid, "session": str(session or ""), "date": date or "", "chamber": chamber,
               "yes": yes or 0, "no": no or 0, "other": other or 0, "url": url, "motion": motion or "",
               "bill": ident or ""}


def fold(s):
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", (s or "").lower()).split())


def bill_page(vote):
    """The bill's history page: session "2025" (or "2017 Regular Session") and "SB 45" -> /2025/proposals/sb45."""
    year = re.match(r"^(\d{4})", vote["session"])
    ident = re.sub(r"\s+", "", vote["bill"]).lower()
    if not year or not re.match(r"^[a-z]+\d+$", ident):
        return None
    return "https://{0}/{1}/proposals/{2}".format(HOST, year.group(1), ident)


def history_rows(page_html):
    """[(ISO date, chamber, folded text, hist id)] of a bill's history: "7/2/2025 | Asm. | Assembly Amendment 24
    to Assembly Substitute Amendment 2 laid on table, Ayes 53, Noes 45 | 212", the action linked to its entry."""
    out = []
    for row in ROW.findall(page_html or ""):
        hist = ROW_HIST.search(row)
        text = page_text(row)
        m = re.match(r"^(\d{1,2})/(\d{1,2})/(\d{4})\s+(Asm\.|Sen\.)\s+(.*)$", text)
        if not hist or not m:
            continue
        day = "{0}-{1:02d}-{2:02d}".format(m.group(3), int(m.group(1)), int(m.group(2)))
        out.append((day, HOUSE[m.group(4).lower()], fold(m.group(5)), hist.group(1)))
    return out


def entry_for(vote, rows):
    """The hist id of the one history action of the vote's day and chamber whose text is its motion."""
    want = fold(vote["motion"])
    if not want:
        return None
    hits = {r[3] for r in rows if r[0] == vote["date"] and (not vote["chamber"] or r[1] == vote["chamber"])
            and re.fullmatch(re.escape(want) + r"(?: \d+)?", r[2])}     # the journal's page number may follow
    return hits.pop() if len(hits) == 1 else None


def people_index(conn):
    seen, family = {}, {}
    for session, chamber, name, pid in conn.execute(
            "SELECT v.session, v.chamber, p.voter_name, p.person_id FROM uss_vote_people p "
            "JOIN uss_votes v ON v.vote_id = p.vote_id WHERE v.state = 'wi' AND p.person_id IS NOT NULL"):
        seen.setdefault((str(session), chamber, name.strip().upper()), set()).add(pid)
    for pid, fam, chamber in conn.execute("SELECT person_id, family_name, chamber FROM uss_people WHERE state = 'wi'"):
        if fam:
            family.setdefault((chamber, fam.strip().upper()), set()).add(pid)
    return seen, family


def person_for(index, vote, name, chamber=None):
    """The person for a printed name: the vote's chamber, unless the name's own title gives the other one (a
    joint committee's Senators and Representatives)."""
    seen, family = index
    chamber = chamber or vote["chamber"]
    for hits in (seen.get((vote["session"], chamber, name)),
                 family.get((chamber, name)) if "," not in name else None):
        if hits and len(hits) == 1:
            return next(iter(hits))
        if hits:
            return None
    return None


def plan(votes):
    """(one hist link per day and chamber, [(vote, link, hist id)], [votes with no journal entry])."""
    seeds, readable, other = {}, [], []
    for v in votes:
        link, hist = hist_url(v["url"])
        if not link:
            other.append(v)
            continue
        seeds.setdefault((v["date"], v["chamber"], link.split("/journals/")[1][:4]), link)
        readable.append((v, link, hist))
    return seeds, readable, other


def read_pages(urls, fetch, client=None, log=print, slug="wi-journal-", deadline=None, clock=time.monotonic):
    """{url: page html} through the relay, BATCH at a time; a batch that fails is left out (a gap), and so is
    every batch once the deadline has passed."""
    got = {}
    urls = sorted(set(urls))
    for i in range(0, len(urls), BATCH):
        part = urls[i:i + BATCH]
        if deadline is not None and clock() > deadline:
            log("  [gap] WI: {0} page(s) left for the next run (reading budget spent)".format(len(urls) - i))
            break
        try:
            pages = fetch(part)
        except (OSError, ValueError, RuntimeError) as exc:
            log("  [gap] WI: {0} page(s) not read through GitHub ({1})".format(len(part), exc))
            continue
        for url, text in pages.items():
            got[url] = text
            if client is not None:
                client.archive(text.encode("utf-8"), FEED, slug + url.rsplit("/", 1)[-1])
    return got


def run(conn, client=None, fetch=None, dry_run=False, log=print, budget_s=None, clock=time.monotonic):
    stats = {"held": 0, "matched": 0, "stored": 0, "trusted": 0, "gaps": 0}
    votes = list(held(conn))
    stats["held"] = len(votes)
    seeds, readable, other = plan(votes)
    if fetch is None:
        from src import us_relay
        fetch = us_relay.fetch
    # A roll call that links an amendment or a record: its bill's history names the journal entry.
    bills = {}
    for v in other:
        bills.setdefault(bill_page(v), []).append(v)
    deadline = clock() + (BUDGET_S if budget_s is None else budget_s)
    histories = read_pages([u for u in bills if u], fetch, client, log, "wi-bill-", deadline, clock) if other else {}
    unplaced = 0
    for url, vs in bills.items():
        rows = history_rows(histories.get(url)) if url in histories else []
        for v in vs:
            hist = entry_for(v, rows) if rows else None
            if not hist:
                unplaced += 1
                continue
            link = "https://{0}/document/journals/{1}/hist{2}".format(HOST, v["session"][:4], hist)
            seeds.setdefault((v["date"], v["chamber"], v["session"][:4]), link)
            readable.append((v, link, hist))
    stats["gaps"] += unplaced
    if unplaced:
        log("  [gap] WI: {0} roll call(s) link no journal entry, and their bill's history gave none".format(unplaced))
    pages = read_pages(seeds.values(), fetch, client, log, deadline=deadline, clock=clock) if readable else {}
    # A page is the day's journal of one chamber, or a long day's part of it: index its entries once.
    by_hist = {}
    for text in pages.values():
        for hist, entry in entries(text).items():
            by_hist.setdefault(hist, entry)
    # A long day's journal comes in parts: an entry not on its day's first page is asked for by its own link.
    again = sorted({link for v, link, hist in readable if hist not in by_hist and link not in pages})
    if again:
        for text in read_pages(again, fetch, client, log, deadline=deadline, clock=clock).values():
            for hist, entry in entries(text).items():
                by_hist.setdefault(hist, entry)
    index = people_index(conn)
    for v, link, hist in readable:
        entry = by_hist.get(hist)
        rows = rows_for(entry, v) if entry else None
        counts = {"yes": v["yes"], "no": v["no"], "other": v["other"]}
        if not rows or not uss.positions_state(counts, [r[1] for r in rows]):
            log("  [gap] WI {0} {1}: {2}".format(
                v["date"], hist, "lists don't give the tally {0}-{1}".format(v["yes"], v["no"])
                if entry else "entry not read"))
            stats["gaps"] += 1
            continue
        stats["matched"] += 1
        if dry_run:
            continue
        ok = uss.positions_state(counts, [r[1] for r in rows])
        conn.execute("UPDATE uss_votes SET positions = ?, positions_ok = ? WHERE vote_id = ?",
                     (len(rows), ok, v["vote_id"]))
        conn.execute("DELETE FROM uss_vote_people WHERE vote_id = ?", (v["vote_id"],))
        for i, (name, option, chamber) in enumerate(rows):
            conn.execute("INSERT INTO uss_vote_people (vote_id, seq, voter_name, person_id, option) "
                         "VALUES (?,?,?,?,?)", (v["vote_id"], i, name, person_for(index, v, name, chamber), option))
        conn.commit()
        stats["stored"] += 1
        stats["trusted"] += 1 if ok else 0
    if not dry_run:
        stats["linked"] = us_states.link_named_voters(conn)
        conn.commit()
    return stats


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    stats = run(conn, HttpClient(raw_dir=args.raw_dir), dry_run=args.dry_run)
    print("us-states WI votes: {0}".format(stats))
    if stats["gaps"]:
        db.record_gap(conn, FEED, "{0} Wisconsin roll call(s) not named from the journals".format(stats["gaps"]))
        conn.commit()
    conn.close()
    return 3 if stats["gaps"] else 0


if __name__ == "__main__":
    sys.exit(main())
