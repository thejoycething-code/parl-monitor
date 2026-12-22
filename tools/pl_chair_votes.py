#!/usr/bin/env python3
"""Build data/pl-chair-votes.json: what each 9th-term (2019-2023) amendment
vote was on, from the chair's words in the Sejm transcript (22 December 2026;
src/amendtext_pl.py, CHAIR).

2,685 of the 9th term's votes on poprawki and minority motions say only
"głosowanie nad przyjęciem poprawki" and name no print. The chair names both
before each vote: "Przystępujemy do rozpatrzenia punktu 30. porządku dziennego:
Sprawozdanie Komisji ... (druki nr 1108 i 1110)", then "Kto z pań i panów
posłów jest za odrzuceniem poprawek 1., 5. i 8., zechce nacisnąć przycisk.
... Głosowało 449 posłów. Za - 3, 438 - przeciw, 8 się wstrzymało." The vote
is the one of that day with the same counts (the earliest not yet taken when
two have the same).

    python3 tools/pl_chair_votes.py --db data/parl-monitor.db
    python3 tools/pl_chair_votes.py --db data/parl-monitor.db --cache /tmp/plchair

The term is closed, so this runs once and the file is committed.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

API = "https://api.sejm.gov.pl/sejm/term{term}/proceedings/{sitting}/{date}/transcripts"
FEED = "pl-chair-votes"
OUT = os.path.join(ROOT, "data", "pl-chair-votes.json")

# The votes the reader cannot place: amendment and minority-motion votes with
# no print.
SQL = ("SELECT division_key, sitting, date(voted_at, '-5 hours'), number, yes, no, abstain, total_voted "
       "FROM pl_divisions WHERE term = ? AND print_numbers IN ('[]', '') "
       "AND (topic LIKE 'poprawk%' OR topic LIKE 'wnios%mniejszo%' OR (topic LIKE 'głosowanie nad %' "
       "AND (topic LIKE '%poprawk%' OR topic LIKE '%poprawek%' OR topic LIKE '%mniejszo%')))")
# Every vote of the sitting: the chair's other questions take their own votes,
# so one with the same counts is never taken for an amendment vote. A day's
# proceeding runs past midnight: its date is the vote's less five hours.
ALL = ("SELECT division_key, date(voted_at, '-5 hours'), number, yes, no, abstain, total_voted, topic, title "
       "FROM pl_divisions WHERE term = ? AND sitting = ?")

_QUESTION = re.compile(r"Kto\s+z\s+pa[ńn]\s+i\s+pan[óo]w\s+pos[łl][óo]w\s+(?:jest\s+)?za\s+(.{5,400}?),?\s+"
                       r"(?:zechce|proszę|niech)\b", re.S)
_RESULT = re.compile(r"G[łl]osowa[łl]o\s+(\d+)\b|(\d+)\s+g[łl]osowa[łl]o\b", re.S)
# The budget's hundreds of votes are put shortly (2020-02-14): "Przechodzimy do
# rozpatrzenia 3. poprawki. ... Kto jest za?"; and "za przyjęciem poprawki"
# names the number only in the sentence before.
# 2011-15 puts it "W 1. wniosku mniejszości wnioskodawcy proponują ..." (7/95).
_TAKEN_UP = re.compile(r"(?:(?:rozpatrzenia|głosowania\s+nad|[Rr]ozpatrujemy|[Gg]łosujemy\s+nad|[Pp]rzechodzimy\s+do|(?<=[.?!)] )W)\s+|"
                       r"(?<=[.?!)] ))(\d{1,3})\.\s+(poprawk\w*|wnios\w*\s+mniejszości)")
_PRINTS = re.compile(r"\(\s*druk(?:i|u|ów)?\s+nr\s+([^)]{1,80})\)")
_LOOSE = re.compile(r"druk\w*\s+nr\s+(\d+(?:-[A-Za-z])?(?:\s*(?:,|i|oraz)\s*\d+(?:-[A-Za-z])?)*)")
_POINT = re.compile(r"punktu\s+(\d+)\.?\s+porządku\s+dziennego")
_NOBODY = re.compile(r"\b[Nn]ikt\b|przy\s+braku\s+g[łl]os[óo]w")     # "przy braku głosów wstrzymujących się" (2012)


def plain(text):
    """A transcript statement's HTML as one line of text."""
    text = re.sub(r"<[^>]+>", " ", text or "")
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def print_numbers(spec):
    """["1108", "1110"] of "1108 i 1110", "1108, 1110 i 1110-A"."""
    return [n.upper() for n in re.findall(r"\d+(?:-[A-Za-z])?", spec or "")]


def events(text):
    """[(question, total, [the three counts], prints)] of a chair's text, in
    order: each vote's question, its counts as read out (the order varies:
    "Za - 3, 438 - przeciw"; "Nikt nie był za" is 0), and the last prints
    named before it."""
    out, last = [], 0
    for m in _RESULT.finditer(text):
        seg = text[last:m.start()]
        qs = list(_QUESTION.finditer(seg))
        tail = text[m.end():m.end() + 160]
        cut = re.search(r"Wynik|Sejm\s|Przystępujemy|Kto\s", tail)
        tail = tail[:cut.start()] if cut else tail
        # "Większość bezwzględna - 224." (a Senate poprawka's bar), "Kworum - 230."
        tail = re.sub(r"(?:[Ww]iększość\s+\w+|[Kk]worum|3/5\s+\w+)\s*[-–]\s*\d+", "", tail)
        counts = [int(x) for x in re.findall(r"\d+", tail)][:3]
        counts += [0] * len(_NOBODY.findall(tail))
        # The prints of the point the vote is under: named after the chair
        # took that point up ("rozpatrzenia punktu 30. porządku dziennego:
        # ... (druki nr 1108 i 1110)"), never an earlier point's (22 December
        # 2026: a point taken up with no prints named had the last point's).
        points = list(_POINT.finditer(text[:m.start()]))
        point = int(points[-1].group(1)) if points else None
        here = text[points[-1].start() if points else 0:m.start()]
        before = list(_PRINTS.finditer(here))
        if not before and points:
            # "Dodatkowe sprawozdanie komisji to druk nr 390-A. ... projektu
            # ustawy z druku nr 390": every print named under the point.
            loose = [n for x in _LOOSE.finditer(here) for n in print_numbers(x.group(1))]
            if loose:
                return_prints = list(dict.fromkeys(loose))
                before = [re.match(r"(.*)", ", ".join(return_prints))]
        if not before and point is not None:
            # "Powracamy do rozpatrzenia punktu 15." names none: those named
            # when the point was first taken up.
            for i in range(len(points) - 2, -1, -1):
                if int(points[i].group(1)) == point:
                    before = list(_PRINTS.finditer(text[points[i].start():points[i + 1].start()]))
                    if before:
                        break
        q = re.sub(r"\s+", " ", qs[-1].group(1)).strip().rstrip(",") if qs else ""
        up = list(_TAKEN_UP.finditer(seg))
        if up and not re.search(r"\d", q) and (not q or re.match(r"(?:przyjęciem|odrzuceniem)\s+(?:poprawki|wniosku\s+mniejszości)$", q)):
            how = q.split()[0] if q else "przyjęciem"
            what = "poprawki" if up[-1].group(2).startswith("poprawk") else "wniosku mniejszości"
            q = "{0} {1}. {2}".format(how, up[-1].group(1), what)
        if q and len(counts) == 3:
            out.append((q, int(m.group(1) or m.group(2)), sorted(counts),
                        print_numbers(before[-1].group(1)) if before else [], point))
        last = m.end()
    return out


def match_day(votes, evs):
    """{division_key: (question, prints)}: each event to the day's vote with
    its counts. When several have them (a budget's run of 209-229 votes), the
    one whose own topic names the same numbers, else the first after the
    vote last placed. votes: [(key, number, yes, no, abstain, total[, topic])]."""
    from src.amendtext_pl import vote_numbers
    taken, out, last = set(), {}, 0
    for q, total, counts, prints, *point in evs:
        said = vote_numbers({"topic": "głosowanie nad " + q})
        same = [v for v in sorted(votes, key=lambda v: v[1])
                if v[0] not in taken and v[5] == total and sorted(v[2:5]) == counts]
        if len(same) > 1 and said:
            named = [v for v in same if len(v) > 6 and vote_numbers({"topic": v[6]}) == said]
            same = named or same
        if len(same) > 1:
            same = [v for v in same if v[1] > last] or same
        if same:
            taken.add(same[0][0])
            # The vote's own record names its point ("Pkt 24. porz. dzien."):
            # another point's prints are none of its.
            pkt = re.match(r"\s*Pkt\.?\s*(\d+)", same[0][7] if len(same[0]) > 7 else "")
            if pkt and point and point[0] is not None and int(pkt.group(1)) != point[0]:
                prints = []
            out[same[0][0]] = (q, prints)
            last = same[0][1]
    return out


def chair_texts(client, term, sitting, date, cache=None):
    """The texts of the day's chairs (Marszałek, Wicemarszałek), each whole."""
    def get(url, slug, kind):
        path = os.path.join(cache, slug) if cache else None
        if path and os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                return fh.read()
        body = client.get_text(url, FEED, slug, archive=False)
        if path:
            os.makedirs(cache, exist_ok=True)
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(body)
        return body
    base = API.format(term=term, sitting=sitting, date=date)
    listing = json.loads(get(base, "{0}-{1}-{2}.json".format(term, sitting, date), "json") or "{}")
    nums = [s.get("num") for s in listing.get("statements") or []
            if (re.search(r"arsza[łl]ek", s.get("name") or "") or (s.get("num") == 0 and not s.get("name")))
            and s.get("num") is not None]          # 2011-15: the chair is statement 0, unnamed (7/9)
    return [plain(get("{0}/{1}".format(base, n), "{0}-{1}-{2}-{3}.html".format(term, sitting, date, n), "html"))
            for n in nums]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--term", type=int, default=9)
    ap.add_argument("--cache", help="directory of transcripts already fetched")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--unread", action="store_true",
                    help="only votes the reader tried and could not read whose record names no number "
                         "(terms 6-8: \"głosowanie nad przyjęciem wniosku mniejszości\", 7/95, the 2015 IVF act)")
    args = ap.parse_args(argv)
    from src.http import HttpClient
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    conn = sqlite3.connect("file:{0}?mode=ro".format(args.db), uri=True)
    want, days = set(), {}
    sql = SQL + (" AND topic NOT GLOB '*[0-9]*' AND division_key IN "
                 "(SELECT division_key FROM amendment_text_tries WHERE cc = 'pl')" if args.unread else "")
    for key, sitting, date, num, y, n, a, t in conn.execute(sql, (args.term,)):
        want.add(key)
        days[(int(sitting), date)] = []
    for sitting, date in days:
        days[(sitting, date)] = [(k, int(num), y or 0, n or 0, a or 0, t or 0, tp, ti or "")
                                 for k, d, num, y, n, a, t, tp, ti in conn.execute(ALL, (args.term, sitting)) if d == date]
    out = {}
    if os.path.exists(args.out):
        with open(args.out, encoding="utf-8") as fh:
            out = json.load(fh)
    found = 0
    for (sitting, date), votes in sorted(days.items()):
        try:
            texts = chair_texts(client, args.term, sitting, date, args.cache)
        except Exception as exc:                        # noqa: BLE001 - that day stays unlinked
            print("  {0} {1}: {2}".format(sitting, date, str(exc)[:120]), file=sys.stderr)
            continue
        got = {}
        for text in texts:
            got.update({k: v for k, v in match_day([v for v in votes if v[0] not in got], events(text)).items()})
        mine = {k: v for k, v in got.items() if k in want}
        for key, (q, prints) in mine.items():
            out[key] = {"q": q, "prints": prints}
        found += len(mine)
        print("  sitting {0} {1}: {2} of {3}".format(sitting, date, len(mine), sum(1 for v in votes if v[0] in want)),
              file=sys.stderr, flush=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(dict(sorted(out.items())), fh, ensure_ascii=False, indent=0, sort_keys=True)
        fh.write("\n")
    print("{0} of {1} votes placed".format(found, len(want)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
