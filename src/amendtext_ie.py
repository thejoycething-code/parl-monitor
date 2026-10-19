"""Ireland: the motion or amendment a Dáil or Seanad division is on (19 October 2026).

src/amendtext.py is the design; this is the Oireachtas's source and
identifiers.

THE GAP. A division's subject is the Ceann Comhairle's question and little
else: "Amendment put:", "Question put: \"That the motion, as amended, be
agreed to.\"". tools/ie_rollcalls.py (phase 1b) already reads the amendment
behind an amendment vote from the transcript, but only where its mover
("I move amendment No. 9: ...") stands in the same sitting before the
division; a Private Members' motion is debated one evening and its division
deferred to the next week, so 104 of the Dáil's 177 amendment votes were
read as '' (nothing found), and NO motion vote was read at all: the 101
"Question put" divisions taken in a motion debate carried only their
heading ("Energy Policy: Motion (Resumed) [Private Members]"). Store sha
6875186d5594, 19 October 2026.

THE SOURCE. The Houses of the Oireachtas's documented open data
(data.oireachtas.ie, in robots_guard.DOCUMENTED_APIS like the collector's own
reads): the day's debate record as Akoma Ntoso XML, the same file the
collector reads (tools/ie_rollcalls.transcript_url).

THE LINK, by the Oireachtas's own identifiers: the division record names its
debate record and debate section (ie_divisions.debate_uri, debate_section,
'dbsect_35'); the text is read from THAT section only. Nothing is joined on a
heading. Two shapes, both measured on the live record of 30 September 2026:

  * the section where the motion was moved: the mover's speech opens "I
    move:" and the motion follows as indented paragraphs ("That Dáil
    Éireann: notes ...; calls on the Government to: ..."); an amendment is
    "I move amendment No. 1:" and its indented paragraphs;
  * the "(Resumed)" section where a deferred division is taken: the Clerk
    prints the motion again ("The following motion was moved by Deputy X on
    Wednesday, 17 September 2026: That Dáil Éireann ...") and the amendment
    under debate ("Debate resumed on amendment No. 1: To delete all words
    after ..."), as summaries.

WHICH TEXT IS THE VOTE'S. An "Amendment put" division is on the one
amendment in its section (an "Amendment to amendment put" on the one
amendment to an amendment); two candidates and no number to tell them apart
is a gap. A "That the motion be agreed to" division is on the motion. "That
the motion, as amended, be agreed to" is on the motion as the amendment the
House carried left it: the amendment division in the same section whose
outcome is "Carried" names it; if it deleted every word after "That" (or
"Dáil Éireann") and substituted its own, the vote is on the amendment's words
alone, otherwise on the motion and the amendment both. "As amended" with no
carried amendment division in the section (the amendment was agreed without
one) is a gap: which amendment stood is not recorded.

THE PURPOSE for the ledger gate: the operative part, from the first "calls
on", "urges", "requests", "demands", "resolves", "agrees", "approves",
"condemns", "instructs", "commits", "directs", "endorses", "rejects" or
"declines" to the end. What a motion "notes", "recognises" or "acknowledges"
BEFORE them is its considerans: a motion on energy prices that notes a court
case on abortion is not an abortion motion. A text with no operative verb at
all (a Government amendment that only "notes that the Government ...", an
instruction "To insert after 'calls on the Government to' the following:
...") is its own purpose, from its opening (amendtext.PURPOSE_CHARS; for a
substitution, the opening of the words it substitutes).

Applied to ie_divisions: areas, matched_terms, tier AND own_areas (union),
because src/ie_profiles.listed_areas places an amendment vote's member on an
area only when that area is in the division's own_areas.
"""

from __future__ import annotations

import os
import re
import xml.etree.ElementTree as ET

from src import amendtext, filter as filt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAXONOMY = os.path.join(ROOT, "config", "taxonomy.yaml")
FEED = "ie-amendment-text"

_MOTION_HEADING = re.compile(r"\bMotions?\b", re.I)
_NOT_A_MOTION = re.compile(r"Order of Business|Ord Gnó|Gnó na|Business of", re.I)
_AMENDMENT_VOTE = re.compile(r"^(?:Amendment to amendment|Amendment|Seanad amendment) put", re.I)
_MOTION_VOTE = re.compile(r"^Question (?:again )?put", re.I)
_AS_AMENDED = re.compile(r"\bas amended\b", re.I)

_MOVE_MOTION = re.compile(r"^I move\s*:?\s*$|^I move:\s*(?=That\b)", re.I)
_MOVE_AMENDMENT = re.compile(r"^I move (?:the following )?amendments? No", re.I)
_MOVED_MOTION = re.compile(r"^The following motion was moved\b", re.I)
_MOVED_AMENDMENT = re.compile(r"^(?:Debates? resumed on amendment|The following amendments?\b(?: No\.? ?\d+)?"
                              r"(?: to amendment No\.? ?\d+)? (?:was|were) moved)\b", re.I)
_PROCEDURAL = re.compile(r"^(?:Debates? resumed|Amendment put|Question put|Question again put|The D[áa]il divided|"
                         r"The Seanad divided|Sitting suspended|Debate adjourned|Amendment declared|"
                         r"Question declared|Cuireadh|Rinneadh|Atógadh|[-–—]\s*\((?:Deputy|Senator|Minister)\b)", re.I)
_NUMBER = re.compile(r"amendment\s+No\.?\s*(\d+)", re.I)
_TO_AMENDMENT = re.compile(r"amendment\s+No\.?\s*\d+\s+to\s+amendment", re.I)
_SUBSTITUTE_ALL = re.compile(r"^\W*To delete all words after\b.{0,40}?\band substitute\b", re.I | re.S)
_SUBSTITUTE_HEAD = re.compile(r"^\W*To delete all words (?:after|from)\b.{0,300}?\bsubstitute(?: the following)?\s*:?\s*[\"\u201c]?",
                              re.I | re.S)
_OPERATIVE = re.compile(r"\b(calls? (?:on|upon)|urges|requests|demands|resolves|agrees|approves|condemns|instructs|"
                        r"commits|directs|endorses|rejects|declines)\b", re.I)


def operative(text):
    """The operative words of a motion or amendment, '' when it has none."""
    m = _OPERATIVE.search(text or "")
    return (text or "")[m.start():].strip() if m else ""


def _strip(tag):
    return tag.split("}", 1)[1] if tag.startswith("{") else tag


def _text(el):
    return " ".join(" ".join(el.itertext()).split())


def section_items(raw, section_id):
    """[(kind, cls, text)] for the paragraphs and summaries of one debate
    section, in order: kind 'p' (a speech paragraph, with the speech's
    index), 'summary', 'voting'. [] when the section is not in the record."""
    root = ET.fromstring(raw)
    target = None
    for el in root.iter():
        if _strip(el.tag) == "debateSection" and el.get("eId") == section_id:
            target = el
            break
    if target is None:
        return None
    out, speech_no = [], 0
    for el in target:
        tag = _strip(el.tag)
        if tag == "debateSection":
            continue                      # a child section is its own record
        if tag == "speech":
            speech_no += 1
            for p in el:
                if _strip(p.tag) == "p":
                    out.append(("p", (p.get("class") or "", speech_no), _text(p)))
        elif tag == "summary":
            out.append(("summary", ("", None), _text(el)))
        elif tag in ("voting", "division"):
            out.append(("voting", ("", None), ""))
    return out


def blocks(items):
    """The motions and amendments moved or restated in a section:
    [{kind: 'motion'|'amendment', number, to_amendment, text}]."""
    out, cur = [], None

    def close():
        if cur and cur["lines"]:
            out.append({"kind": cur["kind"], "number": cur["number"], "to_amendment": cur["to_amendment"],
                        "text": " ".join(cur["lines"]).strip(), "head": cur["head"]})

    for kind, (cls, speech), text in items:
        start = None
        if kind == "p" and _MOVE_AMENDMENT.match(text):
            start = "amendment"
        elif kind == "p" and _MOVE_MOTION.match(text):
            start = "motion"
        elif kind == "summary" and _MOVED_AMENDMENT.match(text):
            start = "amendment"
        elif kind == "summary" and _MOVED_MOTION.match(text):
            start = "motion"
        if start:
            close()
            num = _NUMBER.search(text)
            cur = {"kind": start, "number": num.group(1) if num else None,
                   "to_amendment": bool(_TO_AMENDMENT.search(text)), "lines": [], "head": text,
                   "source": kind, "speech": speech}
            rest = re.sub(r"^.*?:\s*", "", text, count=1) if ":" in text else ""
            if rest and kind == "p":
                cur["lines"].append(rest)
            continue
        if cur is None:
            continue
        if cur["source"] == "p":
            if kind == "p" and speech == cur["speech"] and cls.startswith("indent"):
                cur["lines"].append(text)
                continue
        elif kind == "summary" and not _PROCEDURAL.match(text):
            cur["lines"].append(text)
            continue
        close()
        cur = None
    close()
    return out


class IrelandReader(amendtext.Reader):
    cc, table, key_col = "ie", "ie_divisions", "division_key"
    version = "1"

    def __init__(self, client):
        self.client = client
        self._tax = None
        self._records = {}
        self._carried = {}

    def taxonomy(self):
        if self._tax is None:
            import importlib.util
            spec = importlib.util.spec_from_file_location(
                "ie_rollcalls_for_amendtext", os.path.join(ROOT, "tools", "ie_rollcalls.py"))
            ier = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(ier)
            self._ier = ier
            self._tax = (filt.load_taxonomy(TAXONOMY), ier.empty_watchlist(), ier.strip_offices)
        return self._tax

    def candidates(self, conn):
        rows = conn.execute(
            "SELECT division_key, chamber, date, vote_id, debate_title, debate_uri, debate_section, subject, "
            "outcome, amendment_text, areas FROM ie_divisions WHERE chamber IN ('dail', 'seanad') "
            "ORDER BY date DESC, division_key").fetchall()
        self._carried = {}
        for r in rows:
            if _AMENDMENT_VOTE.match(r[7] or "") and (r[8] or "").lower() == "carried":
                self._carried.setdefault((r[5], r[6]), []).append(r[0])
        out = []
        for r in rows:
            row = {"key": r[0], "chamber": r[1], "date": r[2], "vote_id": r[3], "debate_title": r[4],
                   "debate_uri": r[5], "debate_section": r[6], "subject": r[7], "outcome": r[8],
                   "amendment_text": r[9], "areas": r[10],
                   "title": "{0}: {1}".format(r[4] or "", r[7] or "")}
            if self.refs(row):
                out.append(row)
        return out

    def refs(self, row):
        title, subject = row.get("debate_title") or "", (row.get("subject") or "").strip()
        if not row.get("debate_uri") or not row.get("debate_section") or _NOT_A_MOTION.search(title):
            return []
        if _AMENDMENT_VOTE.match(subject):
            # The collector's own read stands where it found the mover.
            if row.get("amendment_text"):
                return []
        elif _MOTION_VOTE.match(subject):
            if not _MOTION_HEADING.search(title) or re.search(r"\b(?:Bill|section|Stage)\b", subject):
                return []
        else:
            return []
        return [row["debate_uri"], row["debate_section"]]

    def _record(self, uri):
        if uri not in self._records:
            url = re.sub(r"/debate/main$", "/debate/mul@/main.xml", uri)
            self._records[uri] = (url, self.client.get_bytes(url, FEED, "record-{0}".format(len(self._records)),
                                                             archive=False))
        return self._records[uri]

    def fetch(self, row, refs):
        try:
            url, raw = self._record(row["debate_uri"])
            items = section_items(raw, row["debate_section"])
        except Exception as exc:                        # noqa: BLE001 - fail loud
            return amendtext.unreadable(refs, "debate record {0}: {1}".format(
                row["debate_uri"].split("debateRecord/")[-1], str(exc)[:120]))
        if items is None:
            return amendtext.unreadable(refs, "{0} is not in the debate record".format(row["debate_section"]))
        found = blocks(items)
        motions = [b for b in found if b["kind"] == "motion"]
        amends = [b for b in found if b["kind"] == "amendment"]
        subject = (row.get("subject") or "").strip()
        public = "{0} ({1})".format(url, row["debate_section"])
        if _AMENDMENT_VOTE.match(subject):
            want_sub = subject.lower().startswith("amendment to amendment")
            pick = [b for b in amends if b["to_amendment"] == want_sub]
            num = _NUMBER.search(subject)
            if num:
                pick = [b for b in pick if b["number"] == num.group(1)]
            pick = _distinct(pick)
            if len(pick) != 1:
                return amendtext.unreadable(refs, "{0}: {1} {2} in {3}; which was put is not said".format(
                    row["key"], len(pick), "amendment to an amendment" if want_sub else "amendment",
                    row["debate_section"]))
            return amendtext.Lookup("ok", refs=refs, texts=[self._entry(pick[0], public)])
        motions = _distinct(motions)
        if len(motions) != 1:
            return amendtext.unreadable(refs, "{0}: {1} motion(s) in {2}".format(
                row["key"], len(motions), row["debate_section"]))
        if not _AS_AMENDED.search(subject):
            return amendtext.Lookup("ok", refs=refs, texts=[self._entry(motions[0], public)])
        carried = self._carried.get((row["debate_uri"], row["debate_section"]), [])
        main = _distinct([b for b in amends if not b["to_amendment"]])
        if not carried or len(main) != 1:
            return amendtext.unreadable(refs, "{0}: the motion as amended, but {1} carried amendment division(s) "
                                              "and {2} amendment(s) in {3}; which amendment stood is not "
                                              "recorded".format(row["key"], len(carried), len(main),
                                                                row["debate_section"]))
        if _SUBSTITUTE_ALL.search(main[0]["text"]):
            return amendtext.Lookup("ok", refs=refs, texts=[self._entry(main[0], public)])
        return amendtext.Lookup("ok", refs=refs, texts=[self._entry(motions[0], public),
                                                        self._entry(main[0], public)])

    def _entry(self, block, url):
        text = block["text"]
        if block["kind"] == "motion":
            label = "motion"
            op = operative(text)
            purpose, limit = (op, amendtext.OPERATIVE_CHARS) if op else (text, amendtext.PURPOSE_CHARS)
        else:
            label = "amendment No. {0}".format(block["number"]) if block["number"] else "amendment"
            if block["to_amendment"]:
                label += " to an amendment"
            # A substitution is read like a motion: its operative words; with
            # none, the opening of the words it substitutes.
            op = operative(text)
            if op:
                purpose, limit = op, amendtext.OPERATIVE_CHARS
            else:
                purpose, limit = _SUBSTITUTE_HEAD.sub("", text), amendtext.PURPOSE_CHARS
        return amendtext.entry(label, block["kind"], block.get("number"), url, purpose, text, purpose_chars=limit)

    def apply(self, conn, row, result):
        changed = amendtext.apply_columns(conn, "ie_divisions", "division_key", row["key"], result)
        return amendtext.apply_columns(conn, "ie_divisions", "division_key", row["key"], result,
                                       areas_col="own_areas", terms_col=None, tier_col=None) or changed


def _distinct(blocks_):
    """One block per text: a motion moved and then reprinted when resumed is one motion."""
    seen, out = set(), []
    for b in blocks_:
        key = " ".join(b["text"].split()).lower()[:400]
        if key not in seen:
            seen.add(key)
            out.append(b)
    return out


def make_reader(client):
    return IrelandReader(client)
