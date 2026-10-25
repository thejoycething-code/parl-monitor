"""European Parliament: the amendment an EP roll call is on, from the EP's
open data (21 October 2026, branch amendtext-eu-hr-ar, parity package 13).

src/amendtext.py is the design; this is the EP's source and identifiers.

THE GAP. 558 of the 911 EP roll calls in the store of 21 October 2026 (sha
4432bac27535) are on an amendment, and their label only numbers it: "The
upcoming EU anti-corruption strategy — B10-0423/2026 - Après le § 19 - Am 4",
"Ongoing persecution of Christians in Nigeria ... — RC-B10-0345/2026/REV1 –
§ 1 – Am 2/2: the words ...". Their areas came from the debate's title, so
an amendment putting abortion or gender into an unrelated resolution was
invisible (the same blindness as every other parliament, src/amendtext.py).

THE SOURCE, keyless and documented:

  * data.europarl.europa.eu/api/v2/plenary-documents/<ID>, the document the
    vote names (A10 report, B10 motion, RC joint motion: 'A10-0136/2025' is
    'A-10-2025-0136', 'RC-B10-0345/2026' is 'RC-10-2026-0345'). Its
    `inverse_foresees_change_of` lists the amendment documents tabled to it,
    each a numbered range ('...-AM-001-171', '...-AM-172-172') with its
    language versions and their files;
  * the English DOCX of the range holding the vote's number,
    data.europarl.europa.eu/distribution/... (robots.txt: Allow /, Crawl-delay
    2), which redirects to redmapl3.europarl.europa.eu (robots.txt 404, no
    rules); every hop is asked through the guard. www.europarl.europa.eu,
    which answers programs with an AWS WAF challenge, is never asked.

THE LINK, by the EP's own identifiers only: the document reference and the
amendment number printed in the label ('Am 4', 'Am 2/2' is amendment 2,
part 2), the single amendment range that contains the number, and in its
DOCX the block headed "Amendment <n>". No range, two ranges, no English
version yet (bundles in the tabling language only appear first), or no such
block are gaps, retried next run, never a guess.

PURPOSE: the amendment's own words, the right-hand ("Amendment") column of
its table, or for a new recital or paragraph the text it adds; the text is
the article line and those words. For a split vote ('Am 2/2: the words ...')
the whole amendment is read: the label already quotes the part.

Applied to eu_divisions (areas, matched_terms, tier), union only.
"""

from __future__ import annotations

import html
import io
import re
import zipfile
import xml.etree.ElementTree as ET

from src import amendtext

FEED = "eu-amendment-text"
API = "https://data.europarl.europa.eu/api/v2/plenary-documents/{0}?format=application%2Fld%2Bjson"
DATA = "https://data.europarl.europa.eu/"
TAXONOMY = "config/taxonomy.yaml"

# "— A10-0136/2025 - ... - Am 172", "— RC-B10-0345/2026/REV1 – § 1 – Am 2/2: ..."
LABEL = re.compile(r"—\s*((?:RC-)?[AB]\d{2}-\d{4}/\d{4})(?:/REV\d*)?\b.*?[-–]\s*Am\s+(\d+)(?:/(\d+))?\b")
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def doc_id(ref):
    """'A10-0136/2025' -> 'A-10-2025-0136'; 'RC-B10-0345/2026' -> 'RC-10-2026-0345'."""
    m = re.match(r"^(RC-)?([AB])(\d{2})-(\d{4})/(\d{4})$", ref)
    if not m:
        return None
    rc, kind, term, num, year = m.groups()
    return "{0}-{1}-{2}-{3}".format("RC" if rc else kind, term, year, num)


def parse_label(label):
    """(document reference, amendment number, part or None), or None."""
    m = LABEL.search(label or "")
    if not m:
        return None
    return m.group(1), int(m.group(2)), int(m.group(3)) if m.group(3) else None


def ranges(reply):
    """[(first, last, docx url or None)] of a document's amendment documents."""
    out = []
    data = ((reply or {}).get("data") or [{}])[0]
    for a in data.get("inverse_foresees_change_of") or []:
        m = re.search(r"-AM-(\d+)-(\d+)$", a.get("id") or "")
        if not m:
            continue
        url = None
        for e in a.get("is_realized_by") or []:
            if not (e.get("id") or "").endswith("/en"):
                continue
            for f in e.get("is_embodied_by") or []:
                if (f.get("id") or "").endswith("/docx") and f.get("is_exemplified_by"):
                    url = DATA + f["is_exemplified_by"]
        out.append((int(m.group(1)), int(m.group(2)), url, a["id"].rsplit("/", 1)[-1]))
    return out


def _text(el):
    return "".join(t.text or "" for t in el.iter(W + "t"))


def _plain(s):
    """The EP's own markup ("<NumAm>4</NumAm>", escaped in the DOCX) out."""
    return " ".join(re.sub(r"<[^>]+>|\{[^}]*\}", " ", html.unescape(s or "")).split())


def items(docx):
    """The document body in order: ('p', text) and ('row', [cell texts])."""
    root = ET.fromstring(zipfile.ZipFile(io.BytesIO(docx)).read("word/document.xml"))
    body = root.find(W + "body")
    out = []

    def walk(el):
        for child in el:
            if child.tag == W + "p":
                out.append(("p", _plain(_text(child))))
            elif child.tag == W + "tbl":
                for tr in child.iter(W + "tr"):
                    out.append(("row", [_plain(_text(tc)) for tc in tr.findall(W + "tc")]))
            elif child.tag == W + "sdt" or child.tag == W + "sdtContent":
                walk(child)
    walk(body if body is not None else root)
    return out


HEAD = re.compile(r"^Amendment\s*(\d+)$")
HEADERS = {"Amendment", "Motion for a resolution", "Text proposed by the Commission",
           "Council's position", "Draft legislative resolution", "Present text",
           "Proposal for a regulation", "Proposal for a directive", "Proposal for a decision"}


def amendments(docx):
    """{number: {'article', 'words'}} from an EP amendment DOCX."""
    out, cur = {}, None
    for kind, val in items(docx):
        if kind == "p":
            m = HEAD.match(val)
            if m:
                cur = out.setdefault(int(m.group(1)), {"article": None, "words": [], "paras": []})
                continue
            if cur is None or not val:
                continue
            if val.startswith("Or.") or val.startswith("Justification"):
                cur["paras"].append(None)            # the end of the amendment's text
                continue
            cur["paras"].append(val)
        elif cur is not None:
            cells = [c for c in val]
            if len(cells) >= 2:
                right = cells[-1]
                if right and right not in HEADERS:
                    cur["words"].append(right)
            elif len(cells) == 1 and cells[0] and cells[0] not in HEADERS:
                cur["paras"].append(cells[0])
    for n, a in out.items():
        paras = []
        for p in a.pop("paras"):
            if p is None:
                break
            paras.append(p)
        heads = [p for p in paras if p not in HEADERS]
        art = [p for p in heads if re.match(r"^(Recital|Paragraph|Citation|Article|Annex|§|Title|Point|"
                                            r"Subheading|Heading)\b", p)]
        a["article"] = art[0] if art else None
        if not a["words"]:
            # A new recital or paragraph laid out as paragraphs: the words after
            # the column headers, up to "Or.".
            try:
                start = max(i for i, p in enumerate(paras) if p == "Amendment") + 1
            except ValueError:
                start = 0
            a["words"] = [p for p in paras[start:] if p not in HEADERS and p != a["article"]]
        a["words"] = " ".join(a["words"]).strip()
    return out


class EPReader(amendtext.Reader):
    cc, table, key_col = "eu", "eu_divisions", "vote_id"
    version = "eu-1"

    def __init__(self, client):
        self.client = client
        self._tax = None
        self._docs = {}
        self._files = {}
        self._backoff = None

    def taxonomy(self):
        if self._tax is None:
            import os
            from src import courts
            from src import filter as filt
            root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            self._tax = (filt.load_taxonomy(os.path.join(root, TAXONOMY)), courts.empty_watchlist(), None)
        return self._tax

    def candidates(self, conn):
        out = []
        for key, date, label, areas in conn.execute(
                "SELECT vote_id, date, label, areas FROM eu_divisions WHERE label LIKE '%Am %' "
                "ORDER BY date DESC, vote_id DESC"):
            got = parse_label(label)
            if not got:
                continue
            out.append({"key": key, "date": date, "title": (label or "")[:200], "areas": areas,
                        "ref": got[0], "number": got[1], "part": got[2]})
        return out

    def refs(self, row):
        if not row.get("ref") or not doc_id(row["ref"]):
            return []
        return [row["ref"], "Am {0}".format(row["number"])]

    def _ranges(self, ident):
        if ident not in self._docs:
            self._docs[ident] = ranges(self.client.get_json(API.format(ident), FEED, "ep-doc-{0}".format(ident)))
        return self._docs[ident]

    def _file(self, url, slug):
        if url not in self._files:
            data = self.client.get_bytes(url, FEED, slug, archive=False)
            if not data or data[:2] != b"PK":
                raise ValueError("{0} is not a DOCX".format(slug))
            self._files[url] = amendments(data)
        return self._files[url]

    def _refused(self, exc):
        """A host-wide refusal (robots.txt answering 429, a closed host): no
        more requests this run (25 October 2026, below)."""
        if getattr(exc, "host_skipped", False) or getattr(exc, "host_closed", False):
            self._backoff = "{0}: {1}".format(type(exc).__name__, str(exc)[:160])

    def fetch(self, row, refs):
        # 25 October 2026 (Chris: "fix the 13 readers that stored nothing").
        # On 24 October data.europarl.europa.eu's robots.txt answered 429 at
        # the first DOCX, which the guard reads as "back off: Disallow: / for
        # this run" (src/prov_fetch, 22 October); every DOCX was refused, yet
        # the reader went on asking the same host's API for 38 more documents.
        # Once the host is refused as a whole, nothing more is asked of it:
        # every remaining vote is unreadable with the same reason (not stored,
        # so read again next run).
        if self._backoff:
            return amendtext.unreadable(refs, self._backoff)
        ident = doc_id(row["ref"])
        try:
            got = [r for r in self._ranges(ident) if r[0] <= row["number"] <= r[1]]
        except Exception as exc:                        # noqa: BLE001
            self._refused(exc)
            return amendtext.unreadable(refs, "{0}: {1}".format(type(exc).__name__, str(exc)[:160]))
        if len(got) != 1:
            return amendtext.unreadable(refs, "{0}: {1} amendment document(s) hold Am {2}".format(
                ident, len(got), row["number"]))
        first, last, url, am_id = got[0]
        refs = refs + [am_id]
        if not url:
            return amendtext.unreadable(refs, "{0}: no English version published yet".format(am_id))
        try:
            ams = self._file(url, am_id)
        except Exception as exc:                        # noqa: BLE001
            self._refused(exc)
            return amendtext.unreadable(refs, "{0}: {1}".format(type(exc).__name__, str(exc)[:160]))
        a = ams.get(row["number"])
        if not a or not a["words"]:
            return amendtext.unreadable(refs, "{0}: no 'Amendment {1}' block with words".format(am_id, row["number"]))
        label = "Amendment {0} to {1}".format(row["number"], row["ref"]) + (
            " ({0})".format(a["article"]) if a["article"] else "")
        text = " ".join(x for x in (a["article"], a["words"]) if x)
        return amendtext.Lookup("ok", refs=refs, texts=[amendtext.entry(
            label, "amendment", "{0}#{1}".format(am_id, row["number"]), url, a["words"], text)])


def make_reader(client):
    return EPReader(client)
