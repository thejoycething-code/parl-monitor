"""Slovakia (Národná rada SR): the committee amendments a vote names
(19 October 2026).

src/amendtext.py is the design; this is the National Council's source and
identifiers.

THE GAP. At second reading the Council votes on the committees' amendments
point by point or in groups: "(tlač 1326) - druhé čítanie. Hlasovanie o
pozmeňujúcich návrhoch zo spoločnej správy výborov - body 1 až 4." The vote
takes the print's areas; what the points change is in the joint report.
Measured on the store (sha 6875186d5594, 19 October 2026): 370 such votes on
276 prints, 311 of them with no area.

THE SOURCE. The bill's process page on www.nrsr.sk (robots.txt answers 404:
no rules; the collector already reads this host's print pages, SK6),

    https://www.nrsr.sk/web/Default.aspx?sid=zakony/zakon&ZakZborID=13&CisObdobia=9&CPT=<print>

lists every document of the bill with its category in the icon's alt text
("Spoločná správa VHZ tlač 1326 (Spoločná správa)"), and the joint report
(spoločná správa) is a Word file at Dynamic/Download.aspx?DocID=<id>. (The
print page sid=zakony/cpt the collector reads does not list it.)

THE LINK, by the Council's own identifiers: the vote's print (bill_key, from
"(tlač N)") -> the ONE document of category "Spoločná správa" on that print's
page -> the point numbers the vote's label names ("bod 5", "body 1 až 11, 14
až 25", "body 6 a 7"). A label with no number ("o pozmeňujúcom návrhu zo
spoločnej správy výborov") is read only when the report has exactly one
point. No report, two reports, or a number the report does not have, is a
gap.

THE POINTS. Section IV of the report lists the amendments; each ends with the
committee's recommendation, "Gestorský výbor odporúča schváliť" (or
"neschváliť"), so point k is the k-th block ending in that line (recent
reports number their points with Word's auto-numbering, which is not text,
so the blocks are counted, never read from a number). Section V, where the
committee says how to vote ("o bodoch 1 až 15 spoločne"), ends the list.

THE PURPOSE is the point's amending instruction ("V čl. I bod 3 znie: ...",
"V čl. I sa za bod 18 vkladá nový bod 19, ktorý znie: „...“"), with the
paragraphs that belong to it (quoted new wording, footnotes, "Nasledujúce
body sa primerane prečíslujú"), up to its justification (the next paragraph,
"Odôvodnenie ..." or unlabelled: "Legislatívno-technická úprava; ...", "Ide
o ...", "Navrhuje sa ...") and the committees' names. The justification is
kept in the body: a term there is review only.

Individual MPs' floor amendments ("z rozpravy - posl. X, 2. návrh") are NOT
read: they are published as scans of the signed sheets with no text layer
(10 of 11 sampled on 19 October 2026; the eleventh's OCR is garbled), and
the ordinal in the vote's label is the order in debate, not a document's
identifier. They are counted in the run log as unreadable by source, not
guessed.
"""

from __future__ import annotations

import html
import os
import re

from src import amendtext
from src.amendtext_sk_floor import FloorMixin

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROCESS_PAGE = ("https://www.nrsr.sk/web/Default.aspx?sid=zakony/zakon&ZakZborID=13"
                "&CisObdobia={term}&CPT={tlac}")
DOCUMENT = "https://www.nrsr.sk/web/Dynamic/Download.aspx?DocID={0}"
FEED = "sk-amendment-text"
HOST_THROTTLE_S = 1.0
PURPOSE_CHARS = amendtext.OPERATIVE_CHARS

_DOC_LINK = re.compile(r"<a href='[^']*Download\.aspx\?DocID=(\d+)'[^>]*>\s*"
                       r'<img src="[^"]*/img/(\w+)\.gif"\s*alt="([^"]*)"')
_REPORT_VOTE = re.compile(r"spoločnej\s+správ", re.I)
# matched with the spaces taken out: "gestorský výbor odporúča s c h v á l i ť" is common
_RECOMMENDS = re.compile(r"^gestorskývýbor(?:ne)?odporúča(?:ne)?schváliť", re.I)
_SECTION = re.compile(r"^\s*(I|II|III|IV|V|VI|VII)\.\s*$")
_COMMITTEE = re.compile(r"^\s*(?:Výbor\s+(?:NR\s*SR|Národnej\s+rady)|[\wÁ-ž]+\s+výbor\s+(?:NR\s*SR|Národnej))", re.I)
_CONTINUES = re.compile(
    r"^\s*(?:[„\"“‚]|\d+[a-z]?\.\s|\d+[a-z]?\)\s|\([0-9a-z]+\)\s|[a-z]\)\s|Poznámk\w*\s+pod\s+čiarou|Nasledujúc\w*\s+bod|"
    r"Doterajš\w*|V\s+súvislosti\s+s\s+tým|Za\s+(?:bod|čl|§)|V\s+čl\.|V\s+§|Čl\.\s|Príloh\w*\s|V\s+prílohe)", re.I)


def points_named(label):
    """The point numbers a vote's label names: [5], [1, 2, ..., 11, 14, ...];
    [0] for "the" point with no number; [] when the label is not a report
    vote or cannot be read."""
    t = " ".join((label or "").split())
    if not _REPORT_VOTE.search(t):
        return []
    tail = t[_REPORT_VOTE.search(t).end():]
    m = (re.search(r"\bbo\w*\s+(?P<nums>\d[\d\s,až\-–]*)", tail, re.I)
         or re.search(r"^[^\d]*?[-–]\s*(?P<nums>\d+\s*(?:až|-|–)\s*\d+[\d\s,až\-–]*)\.?\s*$", tail, re.I))
    if not m:
        return [0] if re.search(r"pozmeňujúcom\s+(?:a\s+doplňujúcom\s+)?návrhu", t, re.I) else []
    out = []
    for part in re.split(r"\s*(?:,|\ba\b)\s*", m.group("nums").strip(" ,.")):
        part = part.strip()
        if not part:
            continue
        r = re.match(r"^(\d+)\s*(?:až|-|–)\s*(\d+)$", part)
        if r:
            a, b = int(r.group(1)), int(r.group(2))
            if not a < b <= 400:
                return []
            out.extend(range(a, b + 1))
        elif part.isdigit():
            out.append(int(part))
        else:
            return []
    return sorted(set(out))


def report_documents(page):
    """[(DocID, name)] of the documents of category 'Spoločná správa' on a
    bill's process page."""
    out = []
    for doc_id, fmt, alt in _DOC_LINK.findall(page or ""):
        alt = html.unescape(alt).strip()
        m = re.match(r"^(.*?)\s*\(([^()]*)\)\s*$", alt)
        if m and m.group(2).strip().lower() == "spoločná správa":
            out.append((int(doc_id), m.group(1).strip()))
    return list(dict.fromkeys(out))


def _norm(p):
    return " ".join((p or "").replace("\xa0", " ").split())


def report_points(paras):
    """{k: [paragraphs]} of a joint report's section IV, point k being the
    k-th block that ends in the committee's recommendation."""
    paras = [_norm(p) for p in paras]
    # The list starts after its own introduction ("Z uznesení výborov ...
    # vyplývajú tieto pozmeňujúce a doplňujúce návrhy:"), which opens section
    # IV; the section's number is not used, being Word's auto-numbering in
    # some reports (then the next section prints as "IV.").
    start = None
    for i, p in enumerate(paras):
        if re.search(r"vyplýva\w*\s+(?:\w+\s+){0,2}pozmeňujúc", p, re.I):
            start = i + 1
            break
    if start is None:
        for i, p in enumerate(paras):
            if _SECTION.match(p) and p.startswith("IV"):
                start = i + 1
        if start is not None and start < len(paras) and re.search(r"návrh\w*\s*:?\s*$", paras[start], re.I):
            start += 1
    if start is None:
        return {}
    out, buf = {}, []
    for p in paras[start:]:
        if _SECTION.match(p):
            break
        if not p:
            continue
        if _RECOMMENDS.match(re.sub(r"\s", "", p)):
            out[len(out) + 1] = buf
            buf = []
            continue
        buf.append(p)
    return out


def operative(block):
    """A point's amending instruction: its first paragraph and those that
    continue it (quoted wording, footnotes, renumbering), up to the
    justification or the committees' names."""
    if not block:
        return ""
    out = [block[0]]
    for p in block[1:]:
        if _COMMITTEE.match(p) or re.match(r"^\s*Odôvodnenie", p, re.I):
            break
        if out[-1].rstrip().endswith(":") or _CONTINUES.match(p):
            out.append(p)
            continue
        break
    return "\n".join(out)


class SlovakiaReader(FloorMixin, amendtext.Reader):
    cc, table, key_col = "sk", "sk_divisions", "voting_id"
    version = "1"

    def __init__(self, client):
        self.client = client
        self._tax = None
        self._reports = {}
        self._floor = {}
        self._steno_rows = None

    def taxonomy(self):
        if self._tax is None:
            import importlib.util
            spec = importlib.util.spec_from_file_location(
                "sk_rollcalls_for_amendtext", os.path.join(ROOT, "tools", "sk_rollcalls.py"))
            sk = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(sk)
            self._tax = (sk.load_taxonomy(), sk.empty_watchlist(), None)
        return self._tax

    def candidates(self, conn):
        rows = conn.execute(
            "SELECT voting_id, substr(date, 1, 10), name, bill_key, areas FROM sk_divisions "
            "WHERE name LIKE '%spoločnej správ%' AND bill_key IS NOT NULL ORDER BY date DESC, voting_id DESC")
        out = [dict(zip(("key", "date", "title", "bill_key", "areas"), r)) for r in rows]
        # The MPs' own amendments from the debate, as read out (20 December 2026,
        # src/amendtext_sk_floor.py).
        return out + self.floor_candidates(conn)

    def refs(self, row):
        if row.get("floor"):
            return self.floor_refs(row)
        pts = points_named(row.get("title"))
        if not pts or not row.get("bill_key"):
            return []
        return ["tlač {0}".format(row["bill_key"]), "body {0}".format(",".join(str(p) for p in pts))]

    def _report(self, bill_key):
        if bill_key not in self._reports:
            term, tlac = bill_key.split("/", 1)
            url = PROCESS_PAGE.format(term=int(term), tlac=tlac)
            try:
                page = self.client.get_text(url, FEED, "zakon-{0}-{1}".format(term, tlac), archive=False)
                docs = report_documents(page)
                if len(docs) != 1:
                    raise ValueError("{0} joint reports listed on the bill's page".format(len(docs)))
                doc_url = DOCUMENT.format(docs[0][0])
                raw = self.client.get_bytes(doc_url, FEED, "doc-{0}".format(docs[0][0]), archive=False)
                if raw[:2] != b"PK":
                    raise ValueError("joint report {0} is not a Word file".format(docs[0][0]))
                from src import eudoc
                pts = report_points(eudoc.paragraphs(raw))
                if not pts:
                    raise ValueError("joint report {0}: no points found in section IV".format(docs[0][0]))
                self._reports[bill_key] = (pts, doc_url, docs[0])
            except Exception as exc:                    # noqa: BLE001 - fail loud, once per print
                self._reports[bill_key] = exc
        return self._reports[bill_key]

    def fetch(self, row, refs):
        if row.get("floor"):
            return self.floor_fetch(row, refs)
        rep = self._report(row["bill_key"])
        if isinstance(rep, Exception):
            return amendtext.unreadable(refs, "print {0}: {1}".format(row["bill_key"], str(rep)[:140]))
        pts, url, (doc_id, name) = rep
        nums = points_named(row.get("title"))
        if nums == [0]:
            if len(pts) != 1:
                return amendtext.unreadable(refs, "the vote names no point and the report has {0}".format(len(pts)))
            nums = [1]
        missing = [n for n in nums if n not in pts]
        if missing:
            return amendtext.unreadable(refs, "point(s) {0} not in joint report {1} ({2} points)".format(
                ", ".join(str(n) for n in missing[:8]), doc_id, len(pts)))
        texts = []
        for n in nums:
            block = pts[n]
            own = re.match(r"^(\d+)\.\s+(?:V|Za|Čl)", block[0] if block else "")
            if own and int(own.group(1)) != n:
                return amendtext.unreadable(refs, "joint report {0}: block {1} is numbered {2}".format(
                    doc_id, n, own.group(1)))
            texts.append(amendtext.entry("bod {0} spoločnej správy (tlač {1})".format(n, row["bill_key"].split("/")[1]),
                                         "committee amendment", "{0}#{1}".format(doc_id, n), url,
                                         operative(block), "\n".join(block), purpose_chars=PURPOSE_CHARS))
        return amendtext.Lookup("ok", refs=refs + [str(doc_id)], texts=texts)


def make_reader(client):
    if hasattr(client, "set_host_throttle"):
        client.set_host_throttle("www.nrsr.sk", HOST_THROTTLE_S)
    return SlovakiaReader(client)
