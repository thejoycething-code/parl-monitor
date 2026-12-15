#!/usr/bin/env python3
"""Honduras: how each deputy voted in 2012 and 2013, from the Congreso's own
voting-board reports.

    python3 tools/hn_votes.py --only votes --since 2012-01-01 --until 2013-12-31

Built 15 December 2026. The Congreso publishes no vote by name today. The one
of 2010 to 2014 did: its former site held a PDF for every vote taken on the
board, mostly one per article of a bill. The files are gone from the site; the
Internet Archive kept them, and config/hn_vote_files.txt lists them (fixed, so
no index is asked).

THE FILE ('Votaciones', with its own text): the sitting, the moment the vote
was taken, the TEMA put, the totals, then every deputy who voted under their
party's heading, with a 1 in the column SI, Abstención or NO. Those who did
not vote are a number without names. The columns stand at the same place in
every file, so a 1 is read by where it stands (pdftotext -bbox). A vote is
stored only when the names counted in each column equal the board's total;
otherwise the file is a gap.

Some 100 files of early 2012 ('Subject Vote Report') are drawn, not written:
they have no text and are left for an OCR reader, as 'partial'.

The party is the heading's. A deputy has no key of the Congreso's, and
hn_members is the chamber of today, so the key is the name's words.

Exit codes as every chamber collector: 0, 3 (stored with gaps), 1.
"""

from __future__ import annotations

import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import chamber_store as cs  # noqa: E402
from src.http import FetchError  # noqa: E402

CC = "hn"
FEED = "hn-votes"
READER = "hnv-1"
HOST = "web.archive.org"
COPY = "https://web.archive.org/web/{0}id_/https://congresonacional.hn/wp-content/uploads/{1}"
FILES = os.path.join(ROOT, "config", "hn_vote_files.txt")
COLUMNS = (("Sí", 434), ("Abstención", 488), ("No", 540))        # where a 1 stands, in points
_WORD = re.compile(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>')
_WHEN = re.compile(r"(\d{2})/(\d{2})/(\d{4}) (\d{2}):(\d{2}) ([ap])\.m\.")


def configure(client):
    if hasattr(client, "set_host_throttle"):
        client.set_host_throttle(HOST, 2.0)


def files(path=FILES):
    """[(capture, path)]"""
    with open(path, encoding="utf-8") as fh:
        return [tuple(line.split()) for line in fh if line.strip() and not line.startswith("#")]


def pdf_boxes(raw):
    exe = shutil.which("pdftotext") or "/opt/homebrew/bin/pdftotext"
    with tempfile.NamedTemporaryFile(suffix=".pdf") as fh:
        fh.write(raw)
        fh.flush()
        return subprocess.run([exe, "-bbox", "-enc", "UTF-8", fh.name, "-"], check=True, capture_output=True,
                              timeout=300).stdout.decode("utf-8", "replace")


def rows(boxes):
    """Every printed line, in order, as [(middle of the word, word)]."""
    out = []
    for page in boxes.split("<page ")[1:]:
        words = sorted((float(y0) + float(y1), float(x0), float(x1), html.unescape(w))
                       for x0, y0, x1, y1, w in _WORD.findall(page))
        line, at = [], None
        for y, x0, x1, word in words:
            if at is not None and y - at > 8:             # twice the middles' distance: lines stand 17 apart or more
                out.append([w[1:] for w in sorted(line)])
                line = []
            if not line:
                at = y
            line.append((x0, (x0 + x1) / 2, word))
        if line:
            out.append([w[1:] for w in sorted(line)])
    return out


def report(boxes):
    """The vote of a report, or None when the file is not one:
    {'sitting', 'date', 'time', 'title', 'result', 'totals', 'votes': [(name, party, position)]}"""
    lines = rows(boxes)
    texts = [" ".join(w for _x, w in line) for line in lines]
    if "Votaciones" not in texts or not any(t.startswith("Resultados Individuales") for t in texts):
        return None
    start = next(i for i, t in enumerate(texts) if t.startswith("Resultados Individuales"))
    head = texts[:start]
    when = next((m for m in map(_WHEN.search, head) if m), None)
    tema = head.index("TEMA") if "TEMA" in head else None
    totals = {}
    for i, t in enumerate(head):
        m = re.match(r"^(SI|ABSTENCION|NO|NO VOTARON|DIPUTADOS AUTORIZADOS) (\d+)$", t)
        if m:
            totals.setdefault(m.group(1), (int(m.group(2)), i))
    if not when or tema is None or len(totals) < 4:
        return None
    d, mo, y, hh, mi, half = when.groups()
    hour = int(hh) % 12 + (12 if half == "p" else 0)
    out = {"sitting": head[head.index("Votaciones") + 1], "date": "{0}-{1}-{2}".format(y, mo, d),
           "time": "{0:02d}:{1}".format(hour, mi), "title": " ".join(head[tema + 1:totals["SI"][1]]),
           "result": head[-1] if not re.search(r"\d$", head[-1]) else None,
           "totals": {k: v[0] for k, v in totals.items()}, "votes": []}
    party = None
    for line, text in zip(lines[start + 1:], texts[start + 1:]):
        if text.startswith(("Nombre del Representante", "CONGRESO NACIONAL")) or re.match(r"^\d+ de \d+$", text):
            continue
        name = " ".join(w for x, w in line if x < 400)
        marks = [(x, w) for x, w in line if x >= 400]
        if name and not marks:
            party = name
        elif name:
            if len(marks) != 1 or marks[0][1] != "1":
                return dict(out, votes=[])
            column = min(COLUMNS, key=lambda c: abs(c[1] - marks[0][0]))
            if abs(column[1] - marks[0][0]) > 15:
                return dict(out, votes=[])
            out["votes"].append((name, party, column[0]))
    return out


def lacks(vote):
    """None, or how the names and the board's totals disagree."""
    said = {"Sí": vote["totals"]["SI"], "Abstención": vote["totals"]["ABSTENCION"], "No": vote["totals"]["NO"]}
    read = {p: sum(v[2] == p for v in vote["votes"]) for p in said}
    if read != said:
        return "the board gives {0}, the names {1}".format(list(said.values()), list(read.values()))
    if len({member_key(v[0]) for v in vote["votes"]}) != len(vote["votes"]):
        return "a name is printed twice"
    return None


def fold(text):
    norm = unicodedata.normalize("NFKD", text or "")
    return "".join(c for c in norm if not unicodedata.combining(c)).lower()


def member_key(name):
    return "name/" + "-".join(re.findall(r"[a-z]+", fold(name)))


def votes(run):
    until = run.until or run.today
    todo = [f for f in files() if cs.read_state(run.conn, CC, "board/" + f[1])[1] not in ("read", "partial")]
    run.log("  [board] {0} report(s) to read".format(len(todo)))
    for i, (capture, path) in enumerate(todo):
        if run.out_of_time("voting-board reports", len(todo) - i):
            return
        url, doc = COPY.format(capture, path), "board/" + path
        try:
            raw = run.client.get_bytes(url, FEED, "board-" + cs.short_id(path), archive=False, timeout=120)
            boxes = pdf_boxes(raw)
        except (FetchError, subprocess.CalledProcessError) as exc:
            run.gap("{0}: {1}".format(path, str(exc)[:100]))
            continue
        vote = report(boxes)
        if vote is None:
            written = bool(_WORD.search(boxes))
            run.read(doc, "votes", run.today, READER, 0, 0, 0, "read" if written else "partial")
            continue
        wrong = lacks(vote)
        if wrong or not run.since <= vote["date"] <= until:
            run.gap("{0}: {1}".format(path, wrong or "dated " + vote["date"]), permanent=True)
            continue
        store(run, vote, url)
        run.read(doc, "votes", vote["date"], READER, len(vote["votes"]), 1, 0)


def store(run, vote, url):
    key = "hn-{0}-{1}-{2}".format(vote["date"], vote["time"].replace(":", ""), cs.short_id(vote["title"])[:6])
    m = cs.classify_title(run.taxes, vote["title"])
    run.log("  [board] {0} {1} {2}: {3}".format(vote["date"], vote["time"], vote["title"][:80], len(vote["votes"])))
    if run.dry_run:
        return
    n = vote["totals"]
    run.conn.execute(
        "INSERT INTO hn_divisions (division_key, date, time, sitting, title, result, yes, no, abstain, not_voting, url, "
        "areas, matched_terms, tier, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
        "ON CONFLICT(division_key) DO UPDATE SET areas=excluded.areas, matched_terms=excluded.matched_terms, "
        "tier=excluded.tier, last_seen=excluded.last_seen",
        (key, vote["date"], vote["time"], vote["sitting"], vote["title"], vote["result"], n["SI"], n["NO"],
         n["ABSTENCION"], n.get("NO VOTARON"), url, cs.dumps(m.areas), json.dumps(m.terms, ensure_ascii=False), m.tier,
         run.today, run.today))
    run.conn.executemany("INSERT INTO hn_votes (division_key, member_key, name, party, position) VALUES (?,?,?,?,?) "
                         "ON CONFLICT(division_key, member_key) DO NOTHING",
                         [(key, member_key(name), name, party, position) for name, party, position in vote["votes"]])


if __name__ == "__main__":
    sys.exit(cs.main(CC, {"votes": votes}, doc=__doc__, configure=configure))
