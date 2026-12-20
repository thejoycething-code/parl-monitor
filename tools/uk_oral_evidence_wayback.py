#!/usr/bin/env python3
"""Commons, joint and Lords select committee questioning on our ground, 2010 to autumn 2013,
from Internet Archive copies of the published oral evidence (18 December
2026, thread "Fill all remaining UK gaps").

    python3 tools/uk_oral_evidence_wayback.py --budget-seconds 3600
    python3 tools/uk_oral_evidence_wayback.py --dry-run --limit 5 --db /tmp/x.db

tools/uk_oral_evidence.py reads every transcript the Committees API holds, but
the API holds almost none before late 2013. The evidence of 2010-13 was
published as web pages on publications.parliament.uk, which now sits behind a
Cloudflare check that we never get round. Chris approved reading the Internet
Archive's copies instead (18 December 2026: "use Internet archive for now on
the old committee evidence"): web.archive.org only, never the host itself.

Corrected oral evidence sits at /pa/cm<session>/cmselect/cm<committee>/<HC
number>/<yymmdd>.htm, one page per session: "Members present:" (the Chair
marked "(Chair)"), then the questioning, each turn opening "Q123 Chair:" or
"Name:". A label is matched to the Members present (by name, or by surname
when one Member has it); "Chair" is the Member marked as chair. Witnesses are
never stored. Members are matched to their MNIS id through the store's
members table, then the Members API's name search (a name it cannot place is
counted and left out).

Turns are classified passage by passage (src/filter.match_passages) and
stored only with an area, in the ledger (mp_events kind 'debate', ref
'oew:<page key>-<turn>', line "Committee: <committee> -- <HC number>").
uk_oral_evidence_reads records each page read ('web:<path>'), so a re-run
reads only new pages. Sessions on a day the API already gave a transcript
for are skipped (no double counting). Exit 0, 3 (stored with gaps), 1
(nothing read).
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import html as _html
import os
import re
import sys
import time
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, filter as filt, intel, members  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from tools.uk_oral_evidence import _LABEL, norm, paragraphs, turns  # noqa: E402

FEED = "uk-oral-evidence"
CDX = "https://web.archive.org/cdx/search/cdx"
RAW = "https://web.archive.org/web/{ts}id_/{url}"
SESSIONS = tuple(h + y for h in ("cm", "jt", "ld") for y in ("200910", "201011", "201012", "201213", "201314"))
THROTTLE_S = 3
FLOOR, CEILING = "2010-01-01", "2013-12-31"
# 2012-13 on: one page a session (yymmdd.htm); before that a session runs over
# numbered pages (yymmdd01.htm, yymmdd02.htm ...), read and joined in order.
# Joint committees (/pa/jt.../jtselect/) and Lords committees (/pa/ld.../ldselect/)
# publish their evidence the same way (20 December 2026).
_PAGE = re.compile(r"/pa/((?:cm|jt|ld)20\d{4})/((?:cm|jt|ld)select)/((?:cm|jt|ld)[a-z]+)/(\d+[ivx]*)/(\d{6})(\d{2})?\.htm$",
                   re.I)
_PAPER = {"cm": "HC", "jt": "HL/HC", "ld": "HL"}
_DATE = re.compile(r"\bon\s+(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\s+"
                   r"(\d{1,2})\s+([A-Z][a-z]+)\s+(20\d\d)")
_PEER = re.compile(r"^(?:The\s+)?(?:Lord|Baroness|Lady|Earl|Countess|Viscount|Viscountess|Marquess|Duke|"
                   r"(?:Lord\s+)?Bishop)\b(?!\s*Chair)")
_MONTHS = {m: i + 1 for i, m in enumerate(
    ("january", "february", "march", "april", "may", "june", "july",
     "august", "september", "october", "november", "december"))}


def parse_cdx(text):
    """{path: (yymmdd date guess, [(timestamp, url)] newest first)} for evidence-shaped pages."""
    out = {}
    for line in (text or "").splitlines():
        parts = line.split()
        if len(parts) < 2 or not parts[0].isdigit():
            continue
        ts, url = parts[0], parts[1]
        m = _PAGE.search(urllib.parse.urlsplit(url).path)
        if not m:
            continue
        ymd = m.group(5)
        try:
            guess = datetime.date(2000 + int(ymd[:2]), int(ymd[2:4]), int(ymd[4:])).isoformat()
        except ValueError:
            continue        # a report page such as /1110/111002.htm, not a dated session
        if not (FLOOR <= guess <= CEILING):
            continue
        folder = re.sub(r"[ivx]+$", "", m.group(4).lower())
        if len(ymd) == len(folder) + 2 and ymd.startswith(folder):
            continue        # the report's own page numbering (/1110/111002.htm)
        path = "/pa/{0}/{1}/{2}/{3}/{4}.htm".format(*[g.lower() for g in m.groups()[:5]])
        out.setdefault(path, (guess, []))[1].append((ts, url))
    return {k: (d, sorted(set(c), reverse=True)) for k, (d, c) in out.items()}


def parts_of(caps):
    """{page number ('' for a one-page session, '01', '02' ...): captures newest first}."""
    out = {}
    for ts, url in caps:
        m = re.search(r"/\d{6}(\d{2})?\.htm$", url)
        out.setdefault((m.group(1) or "") if m else "", []).append((ts, url))
    return {k: sorted(set(v), reverse=True) for k, v in out.items()}


def parse_page(page):
    """(committee, iso date, [(name, is_chair)], paragraphs) or None when not oral evidence."""
    # Lords committee pages list no Members present: the questioners are the
    # peers named in the turn labels ("Lord Norton of Louth:"); the chair's
    # turns ("The Chairman:") can't be placed and are left out.
    lords = "Members present" not in page
    if lords and not ("Examination of Witness" in page and "House of Lords" in page):
        return None
    title = re.search(r"<title>(.*?)</title>", page, re.S)
    committee = ""
    if title:
        bits = [b.strip() for b in _html.unescape(title.group(1)).split(" - ")]
        committee = next((b for b in bits if "Committee" in b), "")
    paras = paragraphs(page)
    if len(re.findall(r"<P\b", page)) > 2 * len(re.findall(r"</p>", page, re.I)):
        paras = old_paragraphs(page)   # before 2012-13: unclosed upper-case <P> tags
    if not committee:
        m = re.search(r"Taken before the\s+(.*?Committee)", _html.unescape(re.sub(r"<[^>]+>", " ", page)))
        committee = re.sub(r"\s+", " ", m.group(1)).strip() if m else ""
    dated = None
    # the date sits in a heading ("on Tuesday 24 January 2012"), not a paragraph
    plain = _html.unescape(re.sub(r"<[^>]+>", " ", page[:page.find("Members present")]))
    for m in _DATE.finditer(re.sub(r"\s+", " ", plain)):
        if _MONTHS.get(m.group(2).lower()):
            try:
                dated = datetime.date(int(m.group(3)), _MONTHS[m.group(2).lower()], int(m.group(1))).isoformat()
            except ValueError:
                continue
            break
    present, on = [], False
    marked = re.findall(r'<p[^>]*class="memberName"[^>]*>(.*?)</p>', page, re.S)
    if marked:
        present = [re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", "", x))).strip() for x in marked]
    if not marked:
        i = page.find("Members present")
        end = page.lower().find("</table>", i)
        if i >= 0 and 0 < end - i < 4000 and "<td" in page[i:end].lower():   # the old two-column table
            marked = re.findall(r"<td[^>]*>(.*?)</td>", page[i:end], re.S | re.I)
            present = [re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", "", x))).strip() for x in marked]
            # joint committees print the chair above the table ("Dr Hywel Francis (Chairman)")
            lead = page[i + len("Members present"):i + page[i:end].lower().find("<t", len("Members present"))]
            lead = re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", lead))).strip()
            present = ([lead] if re.search(r"[A-Za-z]{2}", lead) and len(lead.split()) <= 8 else []) + [x for x in present if x]
    for p in ([] if marked else paras):
        if p.startswith("Members present"):
            on = True
            rest = p.split(":", 1)[1].strip() if ":" in p else ""
            if rest:
                present.extend(x.strip() for x in re.split(r"\s{2,}|;|\n", rest) if x.strip())
            continue
        if on:
            if p.startswith("_") or p.startswith("Examination") or p.startswith("Witness") or \
                    re.match(r"^(?:Q\d+\s)", p) or len(p) > 80:
                break
            present.append(p)
    if lords:
        seen = []
        for p in paras:
            m = _LABEL.match(p)
            if m and _PEER.match(m.group(1).strip()) and m.group(1).strip() not in seen:
                seen.append(m.group(1).strip())
        present = seen
    named = []
    for p in present:
        chair = bool(re.search(r"\((?:in the )?Chair(?:man|woman)?\)", p)) or p.endswith(", in the Chair")
        name = re.sub(r"\s*\([^()]*\)\s*$|,\s*in the Chair$", "", p).strip()
        if name and len(name.split()) <= 6:
            named.append((name, chair))
    return committee, dated, named, paras


def old_paragraphs(page):
    """Paragraph texts of an old-style page whose <P> tags are never closed."""
    body = page[page.lower().find("<body"):] if "<body" in page.lower() else page
    out = []
    for block in re.split(r"<p\b[^>]*>", body, flags=re.I):
        text = _html.unescape(re.sub(r"<[^>]+>", "", block)).replace("\xa0", " ")
        text = re.sub(r"\s+", " ", text).strip()
        if text:
            out.append(text)
    return out


def keys_for(named):
    """{label key: name} for the Members present: full names, and surnames one Member alone has."""
    keys, sur = {}, {}
    for name, _chair in named:
        keys[norm(name)] = name
        s = norm(name).split()[-1] if norm(name) else ""
        sur.setdefault(s, []).append(name)
    for s, names in sur.items():
        if s and len(names) == 1:
            keys.setdefault(s, names[0])
    return keys


class Mnis(object):
    """Name to MNIS id: the store's members table, then the Members API's search."""

    def __init__(self, conn, client):
        self.client = client
        self.known = {}
        for mid, name in conn.execute("SELECT id, name FROM members"):
            if name:
                self.known.setdefault(norm(name), mid)

    def __call__(self, name):
        key = norm(name)
        if key in self.known:
            return self.known[key]
        try:
            found = members.search_members(self.client, re.sub(r"^(?:Mr|Mrs|Ms|Miss|Dr|Sir|Dame)\s+", "", name),
                                           take=10)
        except FetchError:
            return None
        hits = {m.id for m in found if norm(m.name or "") == key} if found else set()
        mid = hits.pop() if len(hits) == 1 else None
        self.known[key] = mid
        return mid


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--budget-seconds", type=float, default=3600)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--dry-run", action="store_true", help="read and count, store nothing")
    ap.add_argument("--gaps-ok", action="store_true")
    ap.add_argument("--redo-empty", action="store_true", help="read again sessions read with no Member turns")
    ap.add_argument("--cdx-file", action="append", default=[], help="read saved CDX listings instead")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    client = HttpClient(raw_dir=args.raw_dir)
    client.set_host_throttle("web.archive.org", THROTTLE_S)
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    today = datetime.date.today().isoformat()
    gaps, listings = [], [open(p, encoding="utf-8").read() for p in args.cdx_file]
    if not listings:
        for s in SESSIONS:
            for host in ("publications.parliament.uk", "www.publications.parliament.uk"):
                q = urllib.parse.urlencode([("url", "{0}/pa/{1}/{2}select/".format(host, s, s[:2])),
                                            ("matchType", "prefix"), ("filter", "statuscode:200"),
                                            ("filter", r"original:.*/[0-9]{6}([0-9]{2})?\.htm$"),
                                            ("collapse", "urlkey"), ("fl", "timestamp,original")])
                try:
                    listings.append(client.get_text(CDX + "?" + q, FEED, "wayback-cdx-{0}-{1}".format(s, host[:3]),
                                                    timeout=900, archive=False))
                except FetchError as exc:
                    gaps.append("index {0} {1}: {2}".format(host, s, str(exc)[:120]))
    pages = {}
    for text in listings:
        for k, (d, caps) in parse_cdx(text).items():
            pages.setdefault(k, (d, []))[1].extend(caps)
    done = {r[0][4:] for r in conn.execute(
        "SELECT oral_evidence_id FROM uk_oral_evidence_reads WHERE oral_evidence_id LIKE 'web:%'"
        + (" AND turns > 0" if args.redo_empty else ""))}
    api_days = {r[0] for r in conn.execute(
        "SELECT dated FROM uk_oral_evidence_reads WHERE oral_evidence_id NOT LIKE 'web:%'")}
    todo = sorted((p for p in pages if p not in done), key=lambda p: pages[p][0], reverse=True)
    if args.limit:
        todo = todo[:args.limit]
    print("uk-oral-evidence-wayback: {0} archived session page(s), {1} to read".format(len(pages), len(todo)))
    mnis_of, resolved = Mnis(conn, client), {}
    started, read, sessions, nturns, ours, unplaced, skipped = time.monotonic(), 0, 0, 0, 0, 0, 0
    for path in todo:
        if time.monotonic() - started > args.budget_seconds:
            gaps.append("budget")
            print("  time budget reached after {0} page(s)".format(read))
            break
        guess, caps = pages[path]
        page, err = "", None
        for part, pcaps in sorted(parts_of(caps).items()):
            got = None
            for ts, url in pcaps[:3]:
                try:
                    got = client.get_text(RAW.format(ts=ts, url=url), FEED,
                                          "wb-" + path.strip("/").replace("/", "-") + part, timeout=180, archive=False)
                    break
                except FetchError as exc:
                    err = exc
            if got is None:
                page = None
                break
            page += got
        if page is None:
            gaps.append("page {0}: {1}".format(path, str(err)[:120]))
            continue
        read += 1
        parsed = parse_page(page)
        if parsed is None:
            if not args.dry_run:
                conn.execute("INSERT OR REPLACE INTO uk_oral_evidence_reads VALUES (?,?,?,?,?)",
                             ("web:" + path, guess, 0, 0, today))
            continue
        committee, day, named, paras = parsed
        day = day or guess
        if day in api_days:
            skipped += 1
            continue
        sessions += 1
        keys = keys_for(named)
        chair = next((n for n, c in named if c), None)
        hc = path.split("/")[-2]
        label = "Committee: {0} -- {1} {2}".format(committee or path.split("/")[4], _PAPER[path.split("/")[2][:2]], hc)
        key = hashlib.sha1(path.encode()).hexdigest()[:10]
        n = t = 0
        for k, (who, words) in enumerate(turns(paras, set(keys)), 1):
            name = chair if who == "chair" else keys.get(who)
            if not name:
                continue
            nturns += 1
            t += 1
            matches = filt.match_passages(tax, wl, words, title="")
            if not matches:
                continue
            areas, terms, excerpt = filt.aggregate_passages(matches)
            if not areas:
                continue
            mid = mnis_of(name)
            if not mid:
                unplaced += 1
                continue
            n += 1
            if args.dry_run:
                continue
            if mid not in resolved:
                try:
                    resolved[mid] = members.resolve(conn, client, mid) is not None
                except FetchError:
                    resolved[mid] = False
            if not resolved[mid]:
                gaps.append("page {0}: member {1} not resolved".format(path, mid))
                continue
            intel.record_event(conn, mid, day, "debate", "oew:{0}-{1}".format(key, k),
                               intel.annotated_line(label, terms), areas=areas, excerpt=excerpt, commit=False)
        ours += n
        if not args.dry_run:
            conn.execute("INSERT OR REPLACE INTO uk_oral_evidence_reads VALUES (?,?,?,?,?)",
                         ("web:" + path, day, t, n, today))
            conn.commit()
        if read % 50 == 0:
            print("  ...{0} page(s), {1} session(s), {2} on our ground (at {3})".format(read, sessions, ours, day),
                  flush=True)
    for g in gaps[:100]:
        print("  [gap] " + g)
    if gaps and not args.dry_run:
        db.record_gaps(conn, FEED, gaps)
    print("done: {0} page(s) read, {1} session(s), {2} Members' turn(s), {3} on our ground, {4} unplaced, "
          "{5} skipped (API holds the day){6}; {7} gap(s)".format(
              read, sessions, nturns, ours, unplaced, skipped, " (dry run, nothing stored)" if args.dry_run else "",
              len(gaps)))
    conn.close()
    if not read and todo:
        return 1
    return 3 if gaps and not args.gaps_ok else 0


if __name__ == "__main__":
    sys.exit(main())
