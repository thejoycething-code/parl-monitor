"""EU roll calls of the 9th term (and the 10th to December 2024), from the plenary minutes' roll-call annexes.

    python3 tools/eu_rcv.py --year 2022
    python3 tools/eu_rcv.py --since 2019-07-02 --until 2019-12-31

Why (Chris, 10 December 2026: "Build it"). The EP open data API's
vote-results carry no tallies and no per-MEP positions before 2024
(docs/api-notes.md, 8 December 2026), so tools/eu_rollcalls.py --year 2019
to 2023 stored nothing. The roll calls are in the minutes' annex "Result of
roll-call votes" (PV-9-<date>-RCV), which the open data host publishes as
XML: data.europarl.europa.eu/distribution/reds_iPlPv_Rcv/... The doceo copy
on www.europarl.europa.eu answers a bot challenge to programs and is never
asked.

Per sitting (the API's meetings list for the year): the annex's record
(api/v2/plenary-session-documents/PV-9-<date>-RCV, to find the English XML),
then the XML. A sitting with no annex (404) had no roll call. Each
<RollCallVote.Result> is one roll call: its description (the vote label),
and the members under Result.For / Result.Against / Result.Abstention by
PersId, the API's person id (eu_meps).

Stored as tools/eu_rollcalls.py stores: only roll calls on our ground (the
label through the taxonomy, or the adopted text's areas by
inherit_from_text), eu_divisions plus eu_votes. vote_id
'RCV-9-<date>-<Identifier>', sitting_id 'MTG-PL-<date>'. The outcome is left
NULL: the annex gives tallies, not the Parliament's outcome, and an outcome
is never derived from tallies (src/db.py eu_divisions). A sitting that
already holds the API's divisions (from 2024) is skipped; one read here
before is read again and its rows updated.

THREE SHAPES OF ANNEX (11 December 2026; the first pass stored 3 roll calls
and no position for 2020).
  * To spring 2021 the English XML names members <Member.Name> by MepId, with
    no PersId. MepId is one member's for the whole term: config/eu-mep-ids.json
    holds 812 MepId -> PersId pairs, read from annexes that print both (no
    clash). An id not in it is learned from the sitting's French XML, which
    prints both; one still unknown is a gap, never a guess by name.
  * Labels of that time are a reference and an amendment ('RC-B9-0193/2019 -
    Am 1'), and later ones drop the title after a text's first vote. The
    title is then asked of the API's documents, once a text, and goes in
    front. The Commission's proposals (C9-) have no record there (404): their
    votes stay unmatched, counted in the log.
  * Some sittings have no English XML: French, else any other, is read.

RAW ARCHIVE. The annex records are archived; the XML (about 2 MB a sitting,
500 MB for the term, every byte re-fetchable from the same URL) is not, as
for tools/ie_debates.py.

Separation guarantee: writes eu_meps, eu_divisions, eu_votes and gaps only.
ONE WRITER AT A TIME on data/parl-monitor.db.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, drain, filter as filt  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

import eu_rollcalls as eur  # noqa: E402

FEED = "eu-rcv"
HOST = "https://data.europarl.europa.eu/"
RECORD = HOST + ("api/v2/plenary-session-documents/PV-{term}-{date}-RCV"
                 "?format=application%2Fld%2Bjson")
TERM = 9
TERM_START, TERM_END = "2019-07-02", "2024-07-15"
# THE 10TH TERM'S FIRST MONTHS TOO (16 December 2026). The API's vote-results
# list only a handful of votes a sitting from July to mid-December 2024 (5 on
# 17 July, 7 on 19 September), so eu_divisions held nothing from May to
# November 2024. The 10th term's annexes (PV-10-<date>-RCV) have the same
# XML. A sitting that already holds the API's divisions is still skipped.
TERM10_START, TERM10_END = "2024-07-16", "2024-12-31"
# AND 2025 ON WHERE THE API HOLDS NOTHING (17 December 2026). eu_divisions held
# no roll call of January or February 2026 and 3 of March: the API's
# vote-results are thin again, while the annexes are complete (21 January
# 2026: 112 roll calls, every member resolved). Sittings that already hold the
# API's divisions are still skipped, so no vote is stored twice.
LAST_END = "2026-12-31"


def term_of(date):
    """The term whose annex numbering a sitting date uses."""
    return 10 if date >= TERM10_START else TERM
DOCUMENT = HOST + "api/v2/documents/{0}?format=application%2Fld%2Bjson"
MEP_IDS = os.path.join(ROOT, "config", "eu-mep-ids.json")
# A label that opens with its document's reference has no title.
REFERENCE = re.compile(r"^(RC-)?([ABC])(\d+)-(\d{4})/(\d{4})\b")
# A label with its title: 'Foreign interference ... – A9-0022/2022 – Sandra Kalniete – § 3'.
TITLED = re.compile(r"^(.+?)\s+[-\u2013]\s+((?:RC-)?[ABC]\d+-\d{4}/\d{4})\b")
DOC_KIND = re.compile(r"^(?:joint\s+)?(?:motion for a resolution|report|recommendation"
                      r"(?: for second reading)?)\s+on\s+(?:the\s+)?", re.I)
STAMP = re.compile(r"\s*\d{2}/\d{2}/\d{4} \d{2}:\d{2}:\d{2}(?:\.\d+)?\s*$")
POSITIONS = (("Result.For", "favor"), ("Result.Against", "against"),
             ("Result.Abstention", "abstention"))


def _local(tag):
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


def _text(el):
    return " ".join("".join(el.itertext()).split()) if el is not None else ""


def xml_urls(record):
    """{language: XML url} from the annex's record."""
    out = {}
    for work in record.get("data") or []:
        for expr in work.get("is_realized_by") or []:
            lang = str(expr.get("id", "")).rsplit("/", 1)[-1]
            for man in expr.get("is_embodied_by") or []:
                paths = man.get("is_exemplified_by") or ""
                # One path, or a list of them (2025 annexes, 20 December 2026).
                for path in ([paths] if isinstance(paths, str) else paths):
                    if isinstance(path, str) and path.endswith(".xml"):
                        out.setdefault(lang, HOST + path.lstrip("/"))
    return out


def best_xml(record):
    """The XML to read: English, else French, else any; None if there is none."""
    urls = xml_urls(record)
    for lang in ["en", "fr"] + sorted(urls):
        if lang in urls:
            return urls[lang]
    return None


def load_mep_ids(path=MEP_IDS):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def learn_mep_ids(raw, ids):
    """Add the MepId -> PersId pairs an annex prints."""
    for m in ET.fromstring(raw).iter():
        if m.get("MepId") and m.get("PersId"):
            ids.setdefault(m.get("MepId"), m.get("PersId"))


def document_id(label):
    """'RC-B9-0193/2019 - Am 1' -> 'RC-9-2019-0193'; None if the label does
    not open with a reference (it has a title)."""
    m = REFERENCE.match(label)
    if not m:
        return None
    rc, letter, term, number, year = m.groups()
    return "{0}-{1}-{2}-{3}".format("RC" if rc else letter, term, year, number)


class Titles:
    """English titles of the texts voted on: asked of the API once a text
    (its full title, 'REPORT on ...', names more of the subject, so the
    taxonomy matches more: the annex's short title first cost 14 of 2022's
    roll calls on our ground, 13 December 2026), else the title the annex
    itself printed on the text's first vote (later votes drop it; 409 roll
    calls of 2020-24 were left untitled before, mostly C9- proposals the
    documents API does not hold)."""

    def __init__(self, client):
        self.client, self.cache, self.learned, self.untitled = client, {}, {}, 0

    def learn(self, label):
        """Note the title a titled label prints for its reference."""
        m = TITLED.match(label)
        if m and not REFERENCE.match(label):
            doc = document_id(m.group(2))
            title = " ".join(m.group(1).split())
            if doc and title:
                self.learned.setdefault(doc, title)

    def get(self, doc):
        if doc not in self.cache:
            title = None
            try:
                reply = self.client.get_json(DOCUMENT.format(doc), FEED, "doc-" + doc, archive=False)
                for r in (reply or {}).get("data") or []:
                    title = title or (r.get("title_dcterms") or {}).get("en")
            except FetchError as exc:
                if "404" not in str(getattr(exc, "cause", exc)):
                    raise
            self.cache[doc] = " ".join(title.split()) if title else None
        return self.cache[doc] or self.learned.get(doc)

    def label(self, label):
        doc = document_id(label)
        if not doc:
            return label
        title = self.get(doc)
        if not title:
            self.untitled += 1
            return label
        return "{0} - {1}".format(title, label)


def parse_rcv(raw, ids=None):
    """[{identifier, time, label, counts{pos: n}, members{pos: [person ids]},
    unknown: {MepIds with no person id}}]. ids: MepId -> PersId."""
    ids = ids or {}
    root = ET.fromstring(raw)
    out = []
    for res in root.iter():
        if _local(res.tag) != "RollCallVote.Result":
            continue
        label, counts, members, unknown = "", {}, {}, set()
        for part in res:
            name = _local(part.tag)
            if name == "RollCallVote.Description.Text":
                label = STAMP.sub("", _text(part))
            for tag, pos in POSITIONS:
                if name == tag:
                    try:
                        counts[pos] = int(part.get("Number"))
                    except (TypeError, ValueError):
                        counts[pos] = None
                    members[pos] = []
                    for m in part.iter():
                        if _local(m.tag) not in ("PoliticalGroup.Member.Name", "Member.Name"):
                            continue
                        person = m.get("PersId") or ids.get(m.get("MepId"))
                        if person:
                            members[pos].append(person)
                        else:
                            unknown.add(m.get("MepId") or _text(m))
        out.append({"identifier": res.get("Identifier"), "time": res.get("Date"),
                    "label": label, "counts": counts, "members": members,
                    "unknown": unknown})
    return out


def classify(conn, tax, wl, label, date):
    """(areas, terms, tier, inherited_from) or None when off our ground."""
    res = filt.filter_item(tax, wl, label)
    areas = res.issue_areas or []
    if areas:
        return areas, res.matched_terms or [], res.tier, None
    text = eur.inherit_from_text(conn, label, date)
    if text is None:
        # An annex label carries the text's title AND its reference, rapporteur
        # and paragraph ('ICPD25 ... - B9-0360/2021 - § 5'), so it never equals
        # the adopted text's title: the title part alone is asked (16 December
        # 2026: 2019-23 roll calls inherited from no text).
        m = TITLED.match(label or "")
        if m:
            text = eur.inherit_from_text(conn, m.group(1), date)
            # The 10th term's annexes give the document's own title, 'REPORT
            # on ...' or 'JOINT MOTION FOR A RESOLUTION on the ...', while the
            # adopted text is titled without it (17 December 2026: no roll
            # call of January to April 2026 found its text).
            bare = DOC_KIND.sub("", m.group(1))
            if text is None and bare != m.group(1):
                text = eur.inherit_from_text(conn, bare, date)
    if text is None:
        return None
    return json.loads(text[2] or "[]"), json.loads(text[3] or "[]"), text[4], text[0]


def store(conn, date, vote, cls, today):
    areas, terms, tier, inherited = cls
    vid = "RCV-{0}-{1}-{2}".format(term_of(date), date, vote["identifier"])
    c = vote["counts"]
    conn.execute(
        "INSERT INTO eu_divisions (vote_id, sitting_id, date, label, favor, against, "
        "abstention, outcome, areas, matched_terms, tier, inherited_from, first_seen, "
        "last_seen) VALUES (?,?,?,?,?,?,?,NULL,?,?,?,?,?,?) ON CONFLICT(vote_id) DO UPDATE SET "
        "label=excluded.label, favor=excluded.favor, against=excluded.against, "
        "abstention=excluded.abstention, areas=excluded.areas, "
        "matched_terms=excluded.matched_terms, tier=excluded.tier, "
        "inherited_from=COALESCE(excluded.inherited_from, eu_divisions.inherited_from), "
        "last_seen=excluded.last_seen",
        (vid, "MTG-PL-" + date, date, vote["label"], c.get("favor"), c.get("against"),
         c.get("abstention"), json.dumps(areas), json.dumps(terms), tier, inherited,
         today, today))
    n = 0
    for pos, ids in vote["members"].items():
        for p in ids:
            conn.execute("INSERT OR REPLACE INTO eu_votes (vote_id, person_id, position) "
                         "VALUES (?,?,?)", (vid, p, pos))
            n += 1
    return n


def pull(conn, client, sittings, today, tax=None, wl=None, budget=None, log=print):
    """Returns (sittings read, roll calls seen, stored, positions, gaps, finished)."""
    tax = tax if tax is not None else filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = wl if wl is not None else filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    ids, titles = load_mep_ids(), Titles(client)
    read = seen = stored = positions = gaps = 0
    for n, date in enumerate(sittings):
        if budget is not None and budget.exhausted():
            log("  " + budget.disclose("sittings ({0} still due, rest next run)".format(
                len(sittings) - n), n))
            return read, seen, stored, positions, gaps, False
        if conn.execute("SELECT 1 FROM eu_divisions WHERE sitting_id=? "
                        "AND vote_id NOT LIKE 'RCV-%' LIMIT 1",
                        ("MTG-PL-" + date,)).fetchone():
            continue
        failure = None
        try:
            record = client.get_json(RECORD.format(term=term_of(date), date=date), FEED,
                                     "rcv-record-" + date)
            url = best_xml(record)
            if not url:
                raise ValueError("no XML in the annex record")
            raw = client.get_bytes(url, FEED, "rcv-" + date, archive=False)
            votes = parse_rcv(raw, ids)
            french = xml_urls(record).get("fr")
            if any(v["unknown"] for v in votes) and french and french != url:
                learn_mep_ids(client.get_bytes(french, FEED, "rcv-fr-" + date, archive=False), ids)
                votes = parse_rcv(raw, ids)
            for v in votes:
                titles.learn(v["label"])
            for v in votes:
                v["label"] = titles.label(v["label"])
        except FetchError as exc:
            if "404" in str(getattr(exc, "cause", exc)):
                continue                      # no roll call that day
            failure = exc
        except (ValueError, ET.ParseError) as exc:
            failure = exc
        if failure is not None:
            gaps += 1
            detail = "RCV {0}: {1}".format(date, str(failure)[:200])
            conn.execute("INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?,?,?)",
                         (today, FEED, detail))
            conn.commit()
            log("  [gap] " + detail)
            if getattr(failure, "host_skipped", False):
                return read, seen, stored, positions, gaps, False
            continue
        read += 1
        mine, unknown = 0, set()
        for v in votes:
            seen += 1
            cls = classify(conn, tax, wl, v["label"], date)
            if cls is None:
                continue
            positions += store(conn, date, v, cls, today)
            stored += 1
            mine += 1
            unknown |= v["unknown"]
        if unknown:
            gaps += 1
            detail = "RCV {0}: {1} member id(s) with no person id: {2}".format(
                date, len(unknown), ", ".join(sorted(map(str, unknown)))[:120])
            conn.execute("INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?,?,?)",
                         (today, FEED, detail))
            log("  [gap] " + detail)
        conn.commit()
        log("  {0}: {1} roll call(s), {2} on our ground".format(date, len(votes), mine))
    if titles.untitled:
        log("  {0} roll call(s) on a text whose title the API does not hold (a C9- proposal, "
            "usually): matched on the reference alone".format(titles.untitled))
    return read, seen, stored, positions, gaps, True


def sittings_between(client, since, until, today):
    out = []
    for y in range(int(since[:4]), int(until[:4]) + 1):
        out += [d for _sid, d in eur.year_sittings(client, y, today) if since <= d <= until]
    return sorted(set(out))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--year", type=int)
    ap.add_argument("--since", default=TERM_START)
    ap.add_argument("--until", default=LAST_END)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--budget-seconds", type=float, default=drain.DEFAULT_S)
    args = ap.parse_args(argv)
    since, until = args.since, args.until
    if args.year:
        since = max(TERM_START, "{0}-01-01".format(args.year))
        until = min(LAST_END, "{0}-12-31".format(args.year))
    today = datetime.date.today().isoformat()
    conn = db.init_db(db.connect(args.db))
    client = HttpClient(raw_dir=args.raw_dir)
    roster = 0
    if since <= TERM_END:
        roster += eur.refresh_roster(conn, client, today, term=TERM)
    if until >= TERM10_START:
        roster += eur.refresh_roster(conn, client, today, term=10)
    try:
        sittings = sittings_between(client, since, until, today)
    except (FetchError, ValueError) as exc:
        print("  [gap] eu-rcv meetings {0} to {1}: {2}".format(since, until, exc))
        conn.close()
        return 3
    read, seen, stored, positions, gaps, finished = pull(
        conn, client, sittings, today, budget=drain.Budget(args.budget_seconds))
    print("eu-rcv: {0} MEPs on the term roster(s); {1} of {2} sitting(s) read {3} to {4}; "
          "{5} roll call(s), {6} on our ground, {7} position(s); {8} gap(s).".format(
              roster, read, len(sittings), since, until, seen, stored, positions, gaps))
    conn.close()
    return 3 if gaps or not finished else 0


if __name__ == "__main__":
    sys.exit(main())
