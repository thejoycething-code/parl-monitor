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

SEVERAL AMENDMENTS IN ONE SECTION (20 October 2026). A Committee or Report
Stage section moves amendment after amendment and the division's subject
says only "Amendment put:", never which. 42 votes were gaps on 19 October,
27 of them sections holding two or more amendments. The record itself says
which, by the Oireachtas's own amendment numbers, when the section holds ONE
division: each amendment is moved ("I move amendment No. 9:", "Tairgim leasú
Uimh. 9:") and then disposed of in a summary ("Amendment put and declared
lost.", "Amendment No. 4 not moved.", "Aontaíodh an leasú.", "Níor tairgeadh
leasú Uimh. 6."); the one the division is on is the LAST amendment moved in
the section that no summary disposed of (measured on the Residential
Tenancies Bill's committee stage, 11 February 2026: No. 2 debated with 7 and
8, 7 and 8 put and lost, No. 9 moved, "Question put.", the division). Its
words are the mover's "I move amendment No. 9:" paragraphs when printed,
else the numbered amendment list for that bill, House and stage (the
section names both: refersTo="#bill.2026.11.dail.3_sub"), listed by the
documented API (api.oireachtas.ie/v1/legislation?bill_no=&bill_year=:
amendmentLists, the latest numbered list of that stage dated on or before
the vote) as a PDF on data.oireachtas.ie, read with pypdf ("9. In page 5,
... —Mover."). A section holding two or more divisions of the store is left
a gap: which division took which amendment is not printed in the section,
and it is not guessed from their order.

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
_MOVE_AMENDMENT = re.compile(r"^(?:I move (?:the following )?amendments? No|Tairgim leasú (?:Uimh|uimhir))", re.I)
_MOVED_MOTION = re.compile(r"^The following motion was moved\b", re.I)
_MOVED_AMENDMENT = re.compile(r"^(?:Debates? resumed on amendment|The following amendments?\b(?: No\.? ?\d+)?"
                              r"(?: to amendment No\.? ?\d+)? (?:was|were) moved)\b", re.I)
_PROCEDURAL = re.compile(r"^(?:Debates? resumed|Amendment put|Question put|Question again put|The D[áa]il divided|"
                         r"The Seanad divided|Sitting suspended|Debate adjourned|Amendment declared|"
                         r"Question declared|Cuireadh|Rinneadh|Atógadh|[-–—]\s*\((?:Deputy|Senator|Minister)\b)", re.I)
_NUMBER = re.compile(r"amendment\s+No\.?\s*(\d+)", re.I)
# The amendment moved, in English or Irish ("Tairgim leasú Uimh. 9:").
_MOVED_NO = re.compile(r"^(?:I move (?:the following )?amendment No\.?|Tairgim leasú (?:Uimh\.?|uimhir))\s*(\d+)", re.I)
# A summary that disposes of an amendment without a division of the store:
# put and declared, agreed, not moved, withdrawn (English and Irish).
_DISPOSED = re.compile(r"^(?:Amendments?\b.{0,80}?\b(?:declared (?:lost|carried)|agreed to|not moved|withdrawn)|"
                       r"Aontaíodh an leasú|Níor tairgeadh leasú|Cuireadh an leasú agus|"
                       r"Faisnéiseadh go rabhthas|Tarraingíodh siar|Leasú,? le cead,? tarraingthe)", re.I)
# The Clerk's reprint of an amendment moved earlier ("Debate resumed on
# amendment No. 15:", "Government amendment No. 45:").
_SUMMARY_MOVED = re.compile(r"^(?:Debates? resumed on|Government) amendment No\.?\s*(\d+)", re.I)
_SECTION_BILL = re.compile(r"#bill\.(\d{4})\.(\d+)\.(dail|seanad)\.(\d+)")
LEGISLATION = "https://api.oireachtas.ie/v1/legislation?bill_no={0}&bill_year={1}&limit=1"
_LIST_HEADER = re.compile(r"^\[No\. \d+ of \d{4}\]\s*\[[^\]]*\]\s*$")
_LIST_ITEM = re.compile(r"^(\d{1,3})\.\s+(\S.*)$")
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
            # A child section is its own record; a division nested in the
            # section is kept as a marker, in its place (20 October 2026).
            if el.get("name") == "division":
                head = next((_text(c) for c in el if _strip(c.tag) == "summary"), "")
                out.append(("division", ("", None), head))
            continue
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


def section_bill(raw, section_id):
    """(year, number, house, stage) the section's refersTo names, or None."""
    root = ET.fromstring(raw)
    for el in root.iter():
        if _strip(el.tag) == "debateSection" and el.get("eId") == section_id:
            m = _SECTION_BILL.search(el.get("refersTo") or "")
            return (m.group(1), m.group(2), m.group(3), m.group(4)) if m else None
    return None


def put_numbers(items):
    """(numbers, end): for each division nested in the section, in order, the
    amendment it was on (the last moved that no summary or earlier division
    disposed of; None when none stood), and the amendment left standing at
    the section's end (module docstring)."""
    last, out = None, []
    for kind, (_cls, _speech), text in items:
        if kind == "p":
            m = _MOVED_NO.match(text)
            if m:
                last = (m.group(1), bool(_TO_AMENDMENT.search(text[:120])))
        elif kind == "summary" and _SUMMARY_MOVED.match(text):
            m = _SUMMARY_MOVED.match(text)
            last = (m.group(1), bool(_TO_AMENDMENT.search(text[:120])))
        elif kind == "summary" and last and _DISPOSED.match(text):
            last = None
        elif kind == "division":
            out.append((last, text))
            last = None
    return out, last


def put_number(items):
    """The amendment number standing at the end of a section with no nested division."""
    end = put_numbers(items)[1]
    return end[0] if end else None


def parse_numbered_list(text):
    """A numbered amendment list's text (pypdf) -> {number: words}. An item
    starts with 'N. ' after the 'Amendments' head or after the previous
    item's mover line ('—Mover.'); the running page header is dropped."""
    out, cur, ready = {}, None, False
    for line in (text or "").splitlines():
        line = " ".join(line.split())
        if not line or _LIST_HEADER.match(line):
            continue
        if line in ("Amendments", "Leasuithe") and not out:
            ready = True
            continue
        m = _LIST_ITEM.match(line)
        if m and ready and (cur is None or int(m.group(1)) > int(cur)):
            cur, ready = m.group(1), False
            out[cur] = [m.group(2)]
            continue
        if cur is not None:
            out[cur].append(line)
            if line.startswith(("—", "-")) and line.endswith("."):
                ready = True
    return {n: " ".join(v).strip() for n, v in out.items()}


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
            num = _NUMBER.search(text) or re.search(r"leasú (?:Uimh\.?|uimhir)\s*(\d+)", text, re.I)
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
        self._per_section = {}
        self._lists = {}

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
        self._per_section = {}
        for r in rows:
            self._per_section.setdefault((r[5], r[6]), []).append((_vote_no(r[3]), r[0], r[7] or ""))
        for v in self._per_section.values():
            v.sort()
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
            if len(pick) != 1 and not num and not want_sub:
                found = self._by_number(row, raw, items, amends, public)
                if found is not None:
                    return Lookup_ok(refs, found) if not isinstance(found, amendtext.Lookup) else found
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

    def _by_number(self, row, raw, items, amends, public):
        """The section's one division, by the amendment number the record
        leaves standing (module docstring). An entry, an unreadable Lookup
        naming why, or None when the record does not settle it."""
        votes = self._per_section.get((row["debate_uri"], row["debate_section"]), [])
        marks, end = put_numbers(items)
        if marks:
            # Each division nested in the section, in order, is a vote of the
            # store pointing at it, in vote order: only when the counts agree
            # and the k-th division is itself an amendment put.
            keys = [k for _n, k, _s in votes]
            if len(marks) != len(votes) or row["key"] not in keys:
                return None
            number, head = marks[keys.index(row["key"])]
            if not _AMENDMENT_VOTE.match(head or ""):
                return None
        elif len(votes) == 1:
            number = end
        else:
            return None
        if number is None:
            return None
        number, to_amendment = number
        if to_amendment:
            # An amendment to an amendment, put as "Amendment put:": its own
            # words only when printed in the section; never from a list.
            moved = [b for b in amends if b["number"] == number and b["to_amendment"] and b["text"]]
            if len(_distinct(moved)) == 1:
                return self._entry(moved[0], public)
            return None
        moved = [b for b in amends if b["number"] == number and not b["to_amendment"] and b["text"]]
        if len(_distinct(moved)) == 1:
            return self._entry(moved[0], public)
        bill = section_bill(raw, row["debate_section"])
        if bill is None:
            return amendtext.unreadable([row["debate_uri"], row["debate_section"]],
                                        "{0}: amendment No. {1} was put, but the section names no bill to read "
                                        "its amendment list".format(row["key"], number))
        words, url = self._listed(bill, number, row.get("date"))
        if not words:
            return amendtext.unreadable([row["debate_uri"], row["debate_section"]],
                                        "{0}: amendment No. {1} was put; its words are neither in the debate nor "
                                        "in a numbered list of bill {2}/{3} ({4} stage {5}) read here".format(
                                            row["key"], number, bill[0], bill[1], bill[2], bill[3]))
        return self._entry({"kind": "amendment", "number": number, "to_amendment": False,
                            "text": re.sub(r"\s*[—-][^—]{2,200}\.$", "", words)}, url)

    def _listed(self, bill, number, date):
        """(words, PDF url) of amendment `number` in the latest numbered list
        of the bill's stage in that House dated on or before `date`."""
        year, no, house, stage = bill
        key = (year, no, house, stage, date)
        if key not in self._lists:
            got = ({}, None)
            try:
                payload = self.client.get_json(LEGISLATION.format(no, year), FEED,
                                               "legislation-{0}-{1}".format(year, no))
                lists = []
                for res in payload.get("results") or []:
                    for a in (res.get("bill") or {}).get("amendmentLists") or []:
                        a = a.get("amendmentList") or {}
                        uri = ((a.get("formats") or {}).get("pdf") or {}).get("uri")
                        if (uri and str(a.get("stageNo")) == stage and "/{0}/".format(house) in uri
                                and "numberedList" in uri and (not date or (a.get("date") or "") <= date)):
                            lists.append((a.get("date") or "", uri))
                if lists:
                    from src.member_registers import pdf_text
                    uri = sorted(lists)[-1][1]
                    got = (parse_numbered_list(pdf_text(self.client.get_bytes(
                        uri, FEED, "amendment-list-{0}-{1}".format(year, no), archive=False))), uri)
            except Exception:                           # noqa: BLE001 - a gap, said by the caller
                got = ({}, None)
            self._lists[key] = got
        found, url = self._lists[key]
        return found.get(str(number)), url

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


def _vote_no(vote_id):
    m = re.search(r"(\d+)$", vote_id or "")
    return int(m.group(1)) if m else 0


def Lookup_ok(refs, entry):
    return amendtext.Lookup("ok", refs=refs, texts=[entry])


def make_reader(client):
    return IrelandReader(client)
