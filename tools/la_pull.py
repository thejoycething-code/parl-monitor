"""London Assembly pull: members, Plenary votes and questions to the Mayor.

    python3 tools/la_pull.py                  # this year and last (the weekly)
    python3 tools/la_pull.py --year 2014      # one year (the history backfill)
    python3 tools/la_pull.py --members-only
    python3 tools/la_pull.py --reclassify     # re-test stored text, offline

Sources and rules: src/ingest/london_assembly.py. la_* tables only, never
items/mp_events, so nothing here can reach the Slack digest. Every motion
voted on and every question is kept and classified; answers are kept only for
questions on our ground. A recorded vote is stored name by name only when its
lists add up to the printed totals (names_status exact or yesno); otherwise
the totals stand and the minute is a gap (feed 'la').

Exit 0, or 3 when a document could not be read (gaps rows say which).
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, filter as filt  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.ingest import london_assembly as la  # noqa: E402

FEED = "la"


def gap(conn, detail):
    conn.execute("INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?,?,?)",
                 (datetime.date.today().isoformat(), FEED, detail[:500]))
    print("  [gap] " + detail)


def read_doc(raw):
    """Text of a minutes or answers file: Word through textutil or the .docx
    reader, PDF through pypdf. Raises ValueError when unreadable here."""
    from src import au_states_votes as words, prov_fetch
    if raw[:8] == words.OLE_MAGIC:
        try:
            return "\n".join(words.doc_paragraphs(raw))
        except words.NoReader as exc:
            raise ValueError(str(exc))
    if raw[:2] == b"PK":
        return "\n".join(words.docx_paragraphs(raw))
    try:
        return prov_fetch.pdf_text(raw, joiner="\n")
    except prov_fetch.Unreadable as exc:
        raise ValueError(str(exc))


def poppler_text(raw):
    """The PDF's text through poppler's pdftotext, which keeps the word
    spaces pypdf loses on some transcripts; None where it is not installed."""
    import shutil
    import subprocess
    exe = shutil.which("pdftotext") or (
        "/opt/homebrew/bin/pdftotext" if os.path.exists("/opt/homebrew/bin/pdftotext") else None)
    if not exe or raw[:5] != b"%PDF-":
        return None
    try:
        out = subprocess.run([exe, "-q", "-enc", "UTF-8", "-", "-"], input=raw,
                             capture_output=True, timeout=120, check=True)
    except (OSError, subprocess.SubprocessError):
        return None
    return out.stdout.decode("utf-8", "replace")


# Some 2014-15 transcripts draw their word spaces with a symbol font: pypdf
# reads them as U+2423 (open box), pdftotext as control characters 1-8.
_ODD_SPACES = re.compile("[\u2423\x01-\x08\x0b\x0e-\x1f]")


def unbox(text):
    """Text with symbol-font word spaces turned back into spaces."""
    return _ODD_SPACES.sub(" ", text or "")


def fetch_text(client, doc, slug):
    raw = client.get_bytes(doc.url, FEED, slug)
    text = unbox(read_doc(raw))
    if la.squashed(text):
        alt = unbox(poppler_text(raw))
        if alt and not la.squashed(alt):
            return alt
        raise ValueError("text lost its word spaces")
    return text


def classify(tax, wl, text):
    res = filt.filter_item(tax, wl, text or "")
    return res.issue_areas or [], res.matched_terms or [], res.tier


def store_members(conn, client, now):
    html = client.get_text(la.MEMBERS_URL, FEED, "members")
    ms = la.parse_members(html)
    if len(ms) < 20:
        gap(conn, "member index gave {0} Members (expected 25)".format(len(ms)))
        return 0
    conn.execute("UPDATE la_members SET sitting=0")
    for m in ms:
        conn.execute(
            "INSERT INTO la_members (name, party, seat, role, sitting, first_seen, last_seen) "
            "VALUES (?,?,?,?,1,?,?) ON CONFLICT(name) DO UPDATE SET party=excluded.party, "
            "seat=excluded.seat, role=excluded.role, sitting=1, last_seen=excluded.last_seen",
            (m.name, m.party, m.seat, m.role, now, now))
    conn.commit()
    return len(ms)


def store_division(conn, mid, dated, d, url, tax, wl, now):
    did = "la-div:{0}:{1}".format(mid, d.para)
    areas, terms, tier = classify(tax, wl, d.motion)
    conn.execute(
        "INSERT INTO la_divisions (id, meeting_id, dated, para, on_amendment, result, for_n, "
        "against_n, abstain_n, recorded, names_status, proposer, motion, areas, matched_terms, "
        "tier, url, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
        "ON CONFLICT(id) DO UPDATE SET result=excluded.result, for_n=excluded.for_n, "
        "against_n=excluded.against_n, abstain_n=excluded.abstain_n, recorded=excluded.recorded, "
        "names_status=excluded.names_status, proposer=excluded.proposer, motion=excluded.motion, "
        "areas=excluded.areas, matched_terms=excluded.matched_terms, tier=excluded.tier, "
        "url=excluded.url, last_seen=excluded.last_seen",
        (did, mid, dated, d.para, int(d.on_amendment), d.result, d.for_n, d.against_n,
         d.abstain_n, int(bool(d.names)), d.names_status, d.proposer, d.motion,
         json.dumps(areas), json.dumps(terms), tier, url, now, now))
    if d.names_status in ("exact", "yesno"):
        for vote, names in d.names.items():
            for n in names:
                conn.execute("INSERT OR REPLACE INTO la_votes (division_id, member_name, vote, "
                             "captured_at) VALUES (?,?,?,?)", (did, n, vote, now))
    elif d.names_status == "mismatch":
        gap(conn, "{0} ({1}): named lists {2} do not add up to {3}-{4}".format(
            did, dated, {k: len(v) for k, v in d.names.items()}, d.for_n, d.against_n))
    return bool(areas)


def store_question(conn, mid, dated, q, url, tax, wl, now):
    areas, terms, tier = classify(tax, wl, q.title + "\n" + q.body)
    conn.execute(
        "INSERT INTO la_items (id, kind, reference, title, member_name, dated, meeting_id, body, "
        "answer, areas, matched_terms, tier, url, first_seen, last_seen) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET "
        "title=excluded.title, body=COALESCE(NULLIF(excluded.body,''), la_items.body), "
        "answer=COALESCE(excluded.answer, la_items.answer), areas=excluded.areas, "
        "matched_terms=excluded.matched_terms, tier=excluded.tier, last_seen=excluded.last_seen",
        ("la-question:" + q.number, "question", q.number, q.title, q.asker, dated, mid, q.body,
         (q.answer if areas else None), json.dumps(areas), json.dumps(terms), tier, url, now, now))
    return bool(areas)


def store_transcript(conn, client, mid, dated, docs, doc, tax, wl, now):
    """Members' turns on our ground in one transcript. Returns (turns, ours) or raises."""
    did = re.search(r"/(s\d+)/", la._path(doc))
    did = did.group(1) if did else "m{0}".format(mid)
    try:
        text = fetch_text(client, doc, "transcript-{0}".format(did))
    except ValueError:
        alt = la.word_sibling(docs, doc)
        if alt is None:
            raise
        text = fetch_text(client, alt, "transcript-{0}w".format(did))
    when, turns = la.parse_transcript(text)
    heading = doc.label.strip()
    for ln in text.replace("\r", "\n").split("\n")[:12]:
        if "Transcript of" in ln:
            heading = " ".join(ln.split("Transcript of", 1)[1].split()).strip(" -–:") or heading
            break
    ours = 0
    for n, (name, words) in enumerate(turns, 1):
        matches = filt.match_passages(tax, wl, words, title="")
        if not matches:
            continue
        areas, terms, excerpt = filt.aggregate_passages(matches)
        if not areas:
            continue
        ours += 1
        conn.execute(
            "INSERT INTO la_speeches (id, meeting_id, dated, member_name, heading, areas, matched_terms, "
            "excerpt, url, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET "
            "areas=excluded.areas, matched_terms=excluded.matched_terms, excerpt=excluded.excerpt, "
            "heading=excluded.heading, dated=excluded.dated, last_seen=excluded.last_seen",
            ("la-speech:{0}-{1}".format(did, n), mid, when or dated, name, heading,
             json.dumps(sorted(areas)), json.dumps(terms), excerpt, doc.url, now, now))
    return len(turns), ours


def pull_year(conn, client, year, tax, wl, now, transcripts_only=False):
    stats = dict(meetings=0, votes=0, named=0, questions=0, ours=0, unread=0, turns=0, spoken=0)
    for cid in la.COMMITTEES:
        try:
            meetings = la.parse_meetings(
                client.get_text(la.meetings_url(cid, year), FEED, "meetings-{0}-{1}".format(cid, year)), cid)
        except FetchError as exc:
            gap(conn, "meetings list {0} {1}: {2}".format(cid, year, exc.cause))
            conn.commit()
            stats["unread"] += 1
            continue
        for mid, dated in meetings:
            if dated > now[:10]:
                continue
            stats["meetings"] += 1
            try:
                docs = la.parse_documents(client.get_text(la.documents_url(cid, mid), FEED,
                                                          "docs-{0}".format(mid)))
            except FetchError as exc:
                gap(conn, "meeting {0} ({1}): {2}".format(mid, dated, exc.cause))
                conn.commit()
                stats["unread"] += 1
                continue
            for doc in la.transcript_docs(docs):
                try:
                    turns, ours = store_transcript(conn, client, mid, dated, docs, doc, tax, wl, now)
                except (FetchError, ValueError) as exc:
                    gap(conn, "transcript {0} ({1}) {2}: {3}".format(
                        mid, dated, doc.label[:60], getattr(exc, "cause", None) or exc))
                    stats["unread"] += 1
                    turns = ours = 0
                stats["turns"] += turns
                stats["spoken"] += ours
                conn.commit()
            if transcripts_only:
                continue
            if cid == la.PLENARY:
                word, pdf = la.minutes_docs(docs, mid)
                text = None
                for doc in (word, pdf):
                    if doc is None:
                        continue
                    try:
                        text = fetch_text(client, doc, "minutes-{0}".format(mid))
                        src = doc
                        break
                    except (FetchError, ValueError) as exc:
                        last = getattr(exc, "cause", None) or str(exc)
                if text is None and (word or pdf):
                    gap(conn, "minutes {0} ({1}): {2}".format(mid, dated, last))
                    stats["unread"] += 1
                elif text is not None:
                    for d in la.parse_minutes(text):
                        store_division(conn, mid, dated, d, src.url, tax, wl, now)
                        stats["votes"] += 1
                        stats["named"] += d.names_status in ("exact", "yesno")
                conn.commit()          # no write is held across the next request
            for k, doc in enumerate(la.answer_docs(docs)):
                try:
                    try:
                        text = fetch_text(client, doc, "answers-{0}-{1}".format(mid, k))
                    except ValueError:
                        alt = la.word_sibling(docs, doc)
                        if alt is None:
                            raise
                        text = fetch_text(client, alt, "answers-{0}-{1}w".format(mid, k))
                except (FetchError, ValueError) as exc:
                    gap(conn, "answers {0} ({1}) {2}: {3}".format(
                        mid, dated, doc.label[:60], getattr(exc, "cause", None) or exc))
                    conn.commit()
                    stats["unread"] += 1
                    continue
                # The report is published with the NEXT meeting's papers;
                # its questions were put at the meeting it names.
                put = _put_date(text) or dated
                for q in la.parse_answers(text):
                    stats["questions"] += 1
                    stats["ours"] += store_question(conn, mid, put, q, doc.url, tax, wl, now)
                conn.commit()
    return stats


def _put_date(text):
    head = " ".join(text[:600].split())
    m = re.search(r"(?:Question Time|MQT)\s*(?:on|held on)?\s*(\d{1,2})(?:st|nd|rd|th)?\s+"
                  r"(January|February|March|April|May|June|July|August|September|October|"
                  r"November|December),?\s+(\d{4})", head, re.I) or re.search(
        r"(\d{1,2}) (JANUARY|FEBRUARY|MARCH|APRIL|MAY|JUNE|JULY|AUGUST|SEPTEMBER|OCTOBER|"
        r"NOVEMBER|DECEMBER) (\d{4})", head)
    if not m:
        return None
    return la._iso(m.group(1), m.group(2), m.group(3))


def reclassify(conn, tax, wl):
    n = 0
    for r in conn.execute("SELECT id, motion FROM la_divisions").fetchall():
        a, t, tier = classify(tax, wl, r[1])
        conn.execute("UPDATE la_divisions SET areas=?, matched_terms=?, tier=? WHERE id=?",
                     (json.dumps(a), json.dumps(t), tier, r[0]))
        n += 1
    for r in conn.execute("SELECT id, title, body FROM la_items").fetchall():
        a, t, tier = classify(tax, wl, (r[1] or "") + "\n" + (r[2] or ""))
        conn.execute("UPDATE la_items SET areas=?, matched_terms=?, tier=? WHERE id=?",
                     (json.dumps(a), json.dumps(t), tier, r[0]))
        n += 1
    conn.commit()
    print("{0} London Assembly rows re-tested offline.".format(n))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--year", type=int, action="append")
    ap.add_argument("--members-only", action="store_true")
    ap.add_argument("--reclassify", action="store_true")
    ap.add_argument("--transcripts-only", action="store_true",
                    help="read only the meetings' transcripts (the speeches backfill, 16 December 2026)")
    ap.add_argument("--gaps-ok", action="store_true",
                    help="exit 0 with unread documents (recorded as gaps): the Sunday pull's step")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    now = datetime.datetime.now().isoformat(timespec="seconds")
    conn = db.init_db(db.connect(args.db))
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    if args.reclassify:
        reclassify(conn, tax, wl)
        return 0
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    unread = 0
    try:
        print("London Assembly: {0} sitting Members".format(store_members(conn, client, now)))
    except FetchError as exc:
        gap(conn, "member index: {0}".format(exc.cause))
        unread += 1
    conn.commit()
    if args.members_only:
        return 3 if unread else 0
    this = int(now[:4])
    for year in args.year or [this - 1, this]:
        s = pull_year(conn, client, year, tax, wl, now, args.transcripts_only)
        unread += s["unread"]
        print("  {0}: {1} meetings, {2} votes ({3} named), {4} questions ({5} on our ground), "
              "{6} Members' turns in transcripts ({7} on our ground), {8} unread".format(
                  year, s["meetings"], s["votes"], s["named"], s["questions"], s["ours"],
                  s["turns"], s["spoken"], s["unread"]))
    conn.commit()
    return 3 if unread and not args.gaps_ok else 0


if __name__ == "__main__":
    sys.exit(main())
