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
kept unlinked. A roll call linking an amendment or a committee record (most are floor votes on the budget) has
no entry to read: a gap. Nothing is deleted: a held vote has no names to replace.

    python3 tools/us_states_wi_votes.py [--dry-run]       # exit 3: some not matched (gaps, not failures)
"""

from __future__ import annotations

import argparse
import html
import os
import re
import sys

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
BATCH = 15     # src/us_relay.MOST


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
    for vid, session, date, chamber, yes, no, other, url in conn.execute(
            "SELECT vote_id, session, date, chamber, yes, no, other, url FROM uss_votes "
            "WHERE state = 'wi' AND COALESCE(positions, 0) = 0 AND COALESCE(yes, 0) + COALESCE(no, 0) > 0 "
            "ORDER BY date").fetchall():
        yield {"vote_id": vid, "session": str(session or ""), "date": date or "", "chamber": chamber,
               "yes": yes or 0, "no": no or 0, "other": other or 0, "url": url}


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


def read_pages(urls, fetch, client=None, log=print):
    """{url: page html} through the relay, BATCH at a time; a batch that fails is left out (a gap)."""
    got = {}
    urls = sorted(set(urls))
    for i in range(0, len(urls), BATCH):
        part = urls[i:i + BATCH]
        try:
            pages = fetch(part)
        except (OSError, ValueError, RuntimeError) as exc:
            log("  [gap] WI: {0} journal page(s) not read through GitHub ({1})".format(len(part), exc))
            continue
        for url, text in pages.items():
            got[url] = text
            if client is not None:
                client.archive(text.encode("utf-8"), FEED, "wi-journal-" + url.rsplit("/", 1)[-1])
    return got


def run(conn, client=None, fetch=None, dry_run=False, log=print):
    stats = {"held": 0, "matched": 0, "stored": 0, "trusted": 0, "gaps": 0}
    votes = list(held(conn))
    stats["held"] = len(votes)
    seeds, readable, other = plan(votes)
    stats["gaps"] += len(other)
    if other:
        log("  [gap] WI: {0} roll call(s) link no journal entry (an amendment or a record)".format(len(other)))
    if fetch is None:
        from src import us_relay
        fetch = us_relay.fetch
    pages = read_pages(seeds.values(), fetch, client, log) if readable else {}
    # Each page is the whole day's journal of one chamber: index its entries once.
    by_hist = {}
    for text in pages.values():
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
