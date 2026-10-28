#!/usr/bin/env python3
"""Check the adopted-text paragraph numbers the EU split-vote readings quote.

    python3 tools/eu_numbering_check.py                 # report only
    python3 tools/eu_numbering_check.py --apply         # write the result into the readings
    python3 tools/eu_numbering_check.py --report docs/eu-numbering-check-2026-10-28.md

THE QUESTION (config/decisions-eu.yaml, adopted-text-numbering; Chris, 28
October 2026: "check before signing"). A split vote names a paragraph of the
MOTION as tabled ("A10-0142/2026 - § 25"). The drafted reading quotes the
ADOPTED text at the same number, and says so: "adopted-text numbering assumed
equal to the motion (unchecked)". When an amendment inserts or deletes a
paragraph the adopted text renumbers, and the quote is then a different
paragraph from the one voted on. Seventeen readings carry that line.

THE CHECK. For each one: the motion's paragraph at the voted number and the
adopted text's paragraph at the same number are read from the documents
(src/eudoc), and compared on their words.
  same          the two match: the quote stands, and its line says "checked".
  renumbered    they differ, and the motion's words are found in the adopted
                text under another number: the quote is replaced by that
                paragraph, with its number.
  amended       they differ and no adopted paragraph matches closely, but
                the nearest one is the same passage reworded: quoted with a
                note, for the reader to compare.
  not adopted   the motion's paragraph is in no adopted paragraph (deleted by
                the vote, or rejected): the quote is replaced by the motion's
                own words, labelled as such.
  unresolved    a document or the paragraph could not be read: nothing is
                written, and the report says why.

Every fetch goes through src/http.py (UA, throttle, retry) and src/robots_guard;
the europarl data host refuses this cloud container, so it runs on the Mac Mini
or a device (docs/mac-mini.md). Writes only config/eu_divisions.yaml (with
--apply), never the store.
"""

from __future__ import annotations

import argparse
import datetime
import difflib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import eudoc  # noqa: E402

CONFIG = os.path.join(ROOT, "config", "eu_divisions.yaml")
FEED = "eu-numbering-check"
ASSUMED = "(adopted-text numbering assumed equal to the motion (unchecked))"

# The motion each adopted text was voted from, where no roll call label in
# the file names it. Read from the readings' own grounding comments and the
# adopted texts' records (10 October 2026 sign-off guide); a joint motion
# (RC-) has no shelf and is looked up by its record.
MOTIONS = {
    "TA-10-2026-0268": "RC-B10-0345/2026",       # Nigeria: RC-B10-0345/2026/REV1
}

# Only identical words are the same text: an amendment that changes a few words
# can change the meaning, so anything short of that is "amended", for a reader.
SAME = 1.0        # word similarity at which two paragraphs are the same text
NEAR = 0.6        # ... at or above which the nearest adopted paragraph is the passage reworded

_DOC_REF = re.compile(r"\b(A|B|RC-B)(\d{2})-(\d{4})/(\d{4})\b")
_KEY = re.compile(r"(?:§\s*(\d{1,3})(?:\s*,\s*point\s+([a-z]{1,3}))?|"
                  r"(?:Recital|Considérant|Considerando)\s+([A-Z]{1,2}))\s*$")


def doc_id(ref):
    """'A10-0142/2026' -> 'A-10-2026-0142'; 'RC-B10-0345/2026' -> 'RC-B10-0345/2026'
    unchanged (looked up by record); None when not a document reference."""
    m = _DOC_REF.search(ref or "")
    if not m:
        return None
    kind, term, num, year = m.groups()
    if kind == "RC-B":
        return "RC-{0}-{1}-{2}".format(term, year, num)
    return "{0}-{1}-{2}-{3}".format(kind, term, year, num)


def voted_key(label):
    """('25', None) for '... - § 25', ('1', 'aa') for '§ 1, point aa', ('E', None)
    for a recital; (None, None) when the label names no paragraph."""
    m = _KEY.search(label or "")
    if not m:
        return None, None
    if m.group(3):
        return m.group(3), None
    return m.group(1), m.group(2)


def motion_for(entry, entries):
    """The motion's document id for one reading: its own label, else a reading
    of the same adopted text whose label names it, else MOTIONS."""
    got = doc_id(entry.get("label"))
    if got:
        return got
    ta = entry.get("adopted_text")
    for e in entries.values():
        if e.get("adopted_text") == ta and doc_id(e.get("label")):
            return doc_id(e.get("label"))
    return doc_id(MOTIONS.get(ta))


def assumed(entries):
    """{key: entry} of the readings whose quote assumes the numbering."""
    return {k: e for k, e in entries.items() if ASSUMED in (e.get("text_voted") or "")}


def words(text):
    """A paragraph's words for comparison: its number and punctuation dropped."""
    text = re.sub(r"^\(?[A-Za-z0-9]{1,3}[.)]\s+", "", (text or "").strip())
    return re.findall(r"\w+", text.lower())


def similarity(a, b):
    return difflib.SequenceMatcher(None, words(a), words(b), autojunk=False).ratio()


def sub_point(paras, number, point):
    """The paragraph for point `point` of paragraph `number` ('(aa) ...'):
    the first one after '<number>.' that starts with it."""
    start = next((i for i, p in enumerate(paras) if re.match(r"^{0}\.\s".format(number), p)), None)
    if start is None:
        return None
    pat = re.compile(r"^\(?{0}\)\s".format(re.escape(point)))
    for p in paras[start + 1:]:
        if re.match(r"^\d{1,3}\.\s", p):
            return None
        if pat.match(p):
            return p
    return None


def paragraph(paras, number, point=None):
    if point:
        return sub_point(paras, number, point)
    return eudoc.numbered(paras).get(number)


def label_of(number, point=None):
    if point:
        return "§ {0}, point {1}".format(number, point)
    return "§ {0}".format(number) if number.isdigit() else "recital {0}".format(number)


def compare(motion_paras, adopted_paras, number, point=None):
    """The check for one paragraph: {'outcome', 'motion', 'adopted', 'at', 'score'}."""
    mot = paragraph(motion_paras, number, point)
    if not mot:
        return {"outcome": "unresolved", "why": "no {0} in the motion".format(label_of(number, point))}
    here = paragraph(adopted_paras, number, point)
    if here and similarity(mot, here) >= SAME:
        return {"outcome": "same", "motion": mot, "adopted": here, "at": (number, point),
                "score": similarity(mot, here)}
    # Where the motion's words went: the best adopted paragraph of the same kind.
    best, best_at, best_score = None, None, 0.0
    candidates = []
    if point:
        candidates = [((number, m.group(1)), p) for p in adopted_paras
                      for m in [re.match(r"^\(?([a-z]{1,3})\)\s", p)] if m]
    else:
        recital = not number.isdigit()
        candidates = [((k, None), p) for k, p in eudoc.numbered(adopted_paras).items()
                      if k.isdigit() != recital]
    for at, p in candidates:
        s = similarity(mot, p)
        if s > best_score:
            best, best_at, best_score = p, at, s
    if best_score >= SAME:
        return {"outcome": "renumbered", "motion": mot, "adopted": best, "at": best_at,
                "score": best_score, "was": here}
    if here and similarity(mot, here) >= NEAR:
        # The same number, reworded, and the words found unchanged nowhere
        # else: never certified, whatever the share changed.
        return {"outcome": "amended", "motion": mot, "adopted": here, "at": (number, point),
                "score": similarity(mot, here), "was": here}
    if best_score >= NEAR:
        return {"outcome": "amended", "motion": mot, "adopted": best, "at": best_at,
                "score": best_score, "was": here}
    return {"outcome": "not adopted", "motion": mot, "score": best_score, "was": here}


def clip(text, n=600):
    text = " ".join((text or "").split())
    return text if len(text) <= n else text[:n]


def new_text_voted(result, today):
    """The reading's text_voted line after the check; None for unresolved."""
    o = result["outcome"]
    if o == "unresolved":
        return None
    if o == "not adopted":
        return ("Motion {0} as tabled (not in the adopted text: checked {1}): {2}".format(
            label_of(*result.get("voted", (None, None))), today, clip(result["motion"])))
    num, point = result["at"]
    words_ = {"same": "adopted-text numbering checked against the motion, {0}: unchanged",
              "renumbered": "checked against the motion, {0}: the motion's {1} is adopted {2}",
              "amended": "checked against the motion, {0}: the motion's {1} was reworded; "
                         "nearest adopted paragraph {2} quoted, compare the two"}[o]
    note = words_.format(today, label_of(*result["voted"]), label_of(num, point))
    head = "Adopted {0}".format(label_of(num, point))
    return "{0} ({1}): {2}".format(head, note, clip(result["adopted"]))


def rewrite(yaml_text, key, text_voted):
    """yaml_text with one reading's text_voted line replaced (the file is edited
    as text, so its comments and layout stay)."""
    lines = yaml_text.split("\n")
    start = next(i for i, l in enumerate(lines) if l.rstrip() == "  {0}:".format(key))
    for i in range(start + 1, len(lines)):
        if re.match(r"^  \S", lines[i]):
            break
        if lines[i].startswith("    text_voted:"):
            lines[i] = "    text_voted: " + json.dumps(text_voted, ensure_ascii=False)
            return "\n".join(lines)
    raise KeyError("no text_voted for {0}".format(key))


def report(results, today):
    out = ["# EU readings: adopted-text paragraph numbers checked", "",
           "Run {0} by tools/eu_numbering_check.py, on Chris's 28 October 2026 answer "
           "(\"check before signing\"). Each reading voted a paragraph of the motion; its draft "
           "quoted the adopted text at the same number, unchecked.".format(today), "",
           "| Reading | Voted | Motion | Outcome | Adopted |", "|---|---|---|---|---|"]
    for key, r in results:
        at = label_of(*r["at"]) if r.get("at") else ""
        out.append("| `{0}` {1} | {2} | {3} | {4}{5} | {6} |".format(
            key, r.get("short", ""), label_of(*r["voted"]) if r.get("voted", (None,))[0] else "?",
            r.get("motion_id") or "?", r["outcome"],
            " ({0})".format(r["why"]) if r.get("why") else "", at))
    out.append("")
    return "\n".join(out)


def main(argv=None):
    import yaml
    from src.http import HttpClient
    from src.robots_guard import guard
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=CONFIG)
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--apply", action="store_true", help="write the results into the readings")
    ap.add_argument("--report", metavar="PATH", help="also write the report as Markdown")
    ap.add_argument("--today", default=datetime.date.today().isoformat())
    args = ap.parse_args(argv)
    with open(args.config, encoding="utf-8") as h:
        text = h.read()
    entries = (yaml.safe_load(text) or {}).get("divisions") or {}
    todo = assumed(entries)
    client = guard(HttpClient(raw_dir=args.raw_dir, throttle=1.0), FEED)
    docs = {}

    def read(ident):
        if ident not in docs:
            try:
                url = eudoc.resolve_url(ident, lambda u: client.get_json(u, FEED, "rec-" + ident))
                docs[ident] = (eudoc.paragraphs(client.get_bytes(url, FEED, ident)), None) if url \
                    else (None, "no English .docx listed")
            except Exception as exc:                    # noqa: BLE001 - reported, never written
                docs[ident] = (None, "{0}: {1}".format(type(exc).__name__, exc))
        return docs[ident]

    results = []
    for key, e in todo.items():
        number, point = voted_key(e.get("label"))
        mid = motion_for(e, entries)
        ta = (e.get("adopted_text") or "").strip()
        base = {"short": e.get("short"), "voted": (number, point), "motion_id": mid}
        if not (number and mid and ta):
            results.append((key, dict(base, outcome="unresolved",
                                      why="no paragraph, motion or adopted text named")))
            continue
        mot, why = read(mid)
        ado, why2 = read(ta)
        if mot is None or ado is None:
            results.append((key, dict(base, outcome="unresolved", why=why or why2)))
            continue
        results.append((key, dict(base, **compare(mot, ado, number, point))))
    print(report(results, args.today))
    if args.report:
        with open(args.report, "w", encoding="utf-8") as h:
            h.write(report(results, args.today))
    if args.apply:
        n = 0
        for key, r in results:
            line = new_text_voted(r, args.today)
            if line:
                text = rewrite(text, key, line)
                n += 1
        with open(args.config, "w", encoding="utf-8") as h:
            h.write(text)
        print("wrote {0} reading(s) to {1}; regenerate the guide: "
              "python3 tools/make_eu_5ca.py --signoff-doc".format(n, args.config))
    return 0


if __name__ == "__main__":
    sys.exit(main())
