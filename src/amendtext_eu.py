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
# The 9th term's references have one digit ('A9-0377/2023'): 20 December 2026,
# none of that term's amendments was ever read (the pattern wanted two). An
# amendment to delete ('Am 6D') or replace ('Am 42S') is the same number.
# The annex's own labels (RCV-...) join title and reference with " - ", not
# "—" ("JOINT MOTION FOR A RESOLUTION on ... - RC-B10-0579/2026 - § 4 - Am 20"),
# and a compromise amendment's part is "Am 60cp2=" or "Am 26 CP1=": the
# reference is matched wherever it stands (20 December 2026).
LABEL = re.compile(r"(?:^|[—\s])((?:RC-)?[AB]\d{1,2}-\d{4}/\d{4})(?:/REV\d*)?\b.*?[-–]\s*Am\s+(\d+)"
                   r"(?:[DS]|\s?cp\d+=?)?(?:/(\d+))?(?=\W|$)", re.I)
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def doc_id(ref):
    """'A10-0136/2025' -> 'A-10-2025-0136'; 'RC-B10-0345/2026' -> 'RC-10-2026-0345'."""
    m = re.match(r"^(RC-)?([AB])(\d{1,2})-(\d{4})/(\d{4})$", ref)
    if not m:
        return None
    rc, kind, term, num, year = m.groups()
    return "{0}-{1}-{2}-{3}".format("RC" if rc else kind, term, year, num)


_DASHED_REF = re.compile(r"\b(?:(RC)[–‑])?([AB]\d{1,2})[–‑](\d{4}/\d{4})")


def ref_dashes(label):
    """'RC–B10–0157/2025' -> 'RC-B10-0157/2025': since December 2024 the
    Parliament's labels print references with en dashes (25 December 2026:
    172 votes, 166 of them unclear for want of their text). Only the dashes
    inside a reference change; '– Am 14' stays as it is."""
    return _DASHED_REF.sub(lambda m: ("RC-" if m.group(1) else "") + m.group(2) + "-" + m.group(3), label or "")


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
        url = docx_urls(a).get("en")
        out.append((int(m.group(1)), int(m.group(2)), url, a["id"].rsplit("/", 1)[-1]))
    return out


def docx_urls(work):
    """{language: DOCX url} of one document (a work in the API's reply)."""
    out = {}
    for e in (work or {}).get("is_realized_by") or []:
        lang = (e.get("id") or "").rsplit("/", 1)[-1]
        for f in e.get("is_embodied_by") or []:
            if (f.get("id") or "").endswith("/docx") and f.get("is_exemplified_by"):
                out[lang] = DATA + f["is_exemplified_by"].lstrip("/")
    return out


# NO ENGLISH VERSION YET (20 December 2026). An amendment bundle appears first
# in the languages it was tabled in, and some never get an English copy before
# the vote (61 of the judge's textless EP amendments, October-November 2026:
# B10-0424/2026's 103-110 in French only, B10-0423/2026's 5-8 in ten other
# languages). The tabled text is the amendment itself, so it is read in the
# first language held, in this order: the judge reads any of them.
LANGS = ("en", "fr", "de", "es", "it", "nl", "pt", "pl")


def best_docx(urls):
    """(language, url) to read: English first, then LANGS, then any; (None, None)."""
    for lang in LANGS + tuple(sorted(urls)):
        if urls.get(lang):
            return lang, urls[lang]
    return None, None


def amendment_docs(reply):
    """{amendment document id: {language: DOCX url}}."""
    data = ((reply or {}).get("data") or [{}])[0]
    return {(a.get("id") or "").rsplit("/", 1)[-1]: docx_urls(a)
            for a in data.get("inverse_foresees_change_of") or []}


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


# "Amendment 8", "Amendment 8 /rev" (a revised amendment: 20 December 2026,
# A10-0278/2026's 8-15 and RC-B10-0579/2026's were all "/rev" and none was
# read), and the same head in the other languages a bundle may only exist in.
AM_WORDS = ("Amendment", "Amendement", "Änderungsantrag", "Enmienda", "Emendamento", "Alteração",
            "Poprawka", "Pozměňovací návrh", "Pozmeňujúci návrh", "Predlog spremembe", "Amandman",
            "Módosítás", "Amendamentul", "Amendament", "Изменение", "Τροπολογία", "Ændringsforslag",
            "Ändringsförslag", "Tarkistus", "Muudatusettepanek", "Grozījums", "Pakeitimas", "Emenda",
            "Leasú")
HEAD = re.compile(r"^(?:{0})\s*(\d+)(?:\s*/\s*rev\.?\s*\d*)?$".format(
    "|".join(re.escape(w) for w in AM_WORDS)), re.I)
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
                if right and right not in HEADERS and right not in AM_WORDS:
                    cur["words"].append(right)
            elif len(cells) == 1 and cells[0] and cells[0] not in HEADERS and cells[0] not in AM_WORDS:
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
                start = max(i for i, p in enumerate(paras) if p in AM_WORDS) + 1
            except ValueError:
                start = 0
            a["words"] = [p for p in paras[start:] if p not in HEADERS and p not in AM_WORDS
                          and p != a["article"]]
        a["words"] = " ".join(a["words"]).strip()
    return out


# --- THE MOTION'S OWN PARAGRAPHS (20 December 2026) ---------------------------
#
# Chris, 20 December 2026: "work on scoring them and all of the other issues"
# (the held-votes audit: 536 EP votes the judge left unclear for want of a
# text). Most were not amendments at all: a separate or split vote on the
# report's or motion's own paragraph ("Gender Equality Strategy 2025 — § 46",
# "... — A9-0025/2024 - Sophia in 't Veld - § 67/3: 'believes that ...'"), a
# recital or citation, or the text as a whole. Their words are in the document
# the label names, which the API serves like the amendment bundles: the
# report's (A), motion's (B) or joint motion's (RC) English DOCX, read between
# its "MOTION FOR A ... RESOLUTION" head and the next section (EXPLANATORY
# STATEMENT, an opinion, ...).
#
# THE LINK, again by the EP's own identifiers only: the document reference and
# the paragraph number, recital letter or citation number the label prints.
# A label with no reference ("Gender Equality Strategy 2025 — § 46", the API's
# own labels) takes the one reference that the same sitting's labels on the
# same title print (the roll calls and amendments of that debate); with none,
# or two, the vote is left unread. "After § 4" / "Après le § 4" with no amendment number is a
# new text the label does not identify: not read. Only votes already on our
# ground are read (a paragraph vote is every EP vote's commonest kind).
#
# A vote on the text AS A WHOLE gets the paragraphs, recitals and citations
# the taxonomy finds on our ground (the judge reads 1,500 characters: the
# whole of a 40-page report would be its first recitals), else its first ones.

SEG = re.compile(r"\s+[-–]\s*|\s*[-–]\s+")
TARGET = re.compile(r"^(§|Recital|Considérant|Citation|Visa|Paragraph)\s*(\d{1,3}|[A-Z]{1,3})\b"
                    r"(?:\s*,\s*point\s+([a-z]{1,3})\b)?", re.I)
WHOLE = re.compile(r"^(?:joint\s+)?(?:motion for a resolution|proposition de résolution(?: commune)?)"
                   r"(?:\s*\((?:text\s+)?as a whole\)|\s*\(ensemble du texte\))?\s*$", re.I)
ANY_REF = re.compile(r"(?:RC-)?[AB]\d{1,2}-\d{4}/\d{4}")
KIND = {"§": "§", "paragraph": "§", "recital": "Recital", "considérant": "Recital",
        "citation": "Citation", "visa": "Citation"}


def target(label):
    """What a label votes on, from the part after the title: ('§', '46', point
    or None), ('Recital', 'E', None), ('Citation', '4', None), ('whole', None,
    None), or None (an amendment, an insertion, a legislative article)."""
    label = label or ""
    if "—" in label:
        tail = label.split("—", 1)[1]
    else:                                         # an annex label: after its reference
        m = ANY_REF.search(label)
        tail = label[m.start():] if m else ""
    if not tail or re.search(r"\bAm\s+\d", tail):
        return None
    tail = tail.split(":", 1)[0]
    for seg in reversed([x.strip() for x in SEG.split(tail) if x.strip()]):
        if WHOLE.match(seg):
            return ("whole", None, None)
        m = TARGET.match(seg)
        if m:
            kind = KIND[m.group(1).lower()]
            num = m.group(2)
            if (kind == "Recital") != num.isalpha():
                return None
            return (kind, num.upper() if kind == "Recital" else num, m.group(3))
    return None


MOTION_HEAD = re.compile(r"^(?:joint\s+)?motion for an?\s+(?:european parliament\s+)?(?:resolution|"
                         r"recommendation)", re.I)
CIT = re.compile(r"^[–—-]\s*(?=\S)")
CIT_SPLIT = re.compile(r"(?<=[,;.])\s*(?=[–—]\s*having regard)")
REC = re.compile(r"^([A-Z]{1,3})\s?\.\s*(?=\S)")
PAR = re.compile(r"^(\d{1,3})\s?\.\s*(?=\S)")
POINT = re.compile(r"^\(([a-z]{1,3})\)\s*")


def motion(docx):
    """{'citations': [text], 'recitals': {letter: text}, 'paragraphs': {n: text},
    'points': {(n, letter): text}} of the motion in a report's or motion's DOCX."""
    rows = [(k, v) for k, v in items(docx)]
    start = 0
    for i, (k, v) in enumerate(rows):
        if k == "p" and MOTION_HEAD.match(v) and not re.search(r"\d$", v):
            start = i + 1
            break
    out = {"citations": [], "recitals": {}, "paragraphs": {}, "points": {}}
    cur = None                                    # (kind, key) being read
    for k, v in rows[start:]:
        if k != "p":
            cells = [c for c in v if c]
            if out["paragraphs"] and any(c in HEADERS or c in AM_WORDS for c in cells):
                break                             # an opinion's amendment tables: the motion is over
            if cur and cur[0] == "§" and cells:
                # A boxed quotation inside a paragraph (B9-0205/2024's § 3
                # quotes the Charter article it proposes): part of it.
                out["paragraphs"][cur[1]] += " " + " ".join(cells)
            continue
        if not v:
            continue
        if out["paragraphs"] and v.isupper() and len(v) > 8:
            break                                 # EXPLANATORY STATEMENT, OPINION OF ...
        m = PAR.match(v)
        if m and (out["recitals"] or out["citations"] or out["paragraphs"]):
            n = int(m.group(1))
            if n not in out["paragraphs"]:
                out["paragraphs"][n] = v
                cur = ("§", n)
                continue
        m = REC.match(v)
        if m and not out["paragraphs"]:
            out["recitals"][m.group(1)] = v
            cur = ("Recital", m.group(1))
            continue
        if CIT.match(v) and not out["recitals"] and not out["paragraphs"]:
            # Two citations can share one Word paragraph, split by a line break
            # the text runs drop ("... thereof,–having regard to ...").
            out["citations"] += [c for c in CIT_SPLIT.split(v) if c.strip()]
            cur = ("Citation", len(out["citations"]))
            continue
        if cur is None:
            continue
        # A point of a paragraph, or a paragraph's run-on line; a short line
        # with no closing stop is a sub-heading ("Gender-based violence").
        pm = POINT.match(v)
        if cur[0] == "§" and pm:
            out["points"][(cur[1], pm.group(1))] = v
            out["paragraphs"][cur[1]] += " " + v
        elif v[-1:] in ".;:," or v[:1].islower():
            if cur[0] == "§":
                out["paragraphs"][cur[1]] += " " + v
            elif cur[0] == "Recital":
                out["recitals"][cur[1]] += " " + v
            else:
                out["citations"][-1] += " " + v
    return out


def passage(mo, kind, num, point=None):
    """The motion's words for one target, or None."""
    if kind == "§":
        if point and (int(num), point) in mo["points"]:
            return mo["points"][(int(num), point)]
        return mo["paragraphs"].get(int(num))
    if kind == "Recital":
        return mo["recitals"].get(num)
    if kind == "Citation":
        n = int(num)
        return mo["citations"][n - 1] if 0 < n <= len(mo["citations"]) else None
    return None


def on_ground(mo, tax, wl):
    """[(label, text)] of the motion's parts the taxonomy puts on our ground:
    what the motion DOES first (its paragraphs, a tier-1 term first), then its
    recitals, then its citations, which mostly list instruments (a citation of
    the Charter matched in every report)."""
    from src import filter as filt
    parts = ([("§ {0}".format(k), t, 0) for k, t in sorted(mo["paragraphs"].items())]
             + [("Recital " + k, t, 1) for k, t in mo["recitals"].items()]
             + [("Citation {0}".format(i + 1), t, 2) for i, t in enumerate(mo["citations"])])
    hits = []
    for n, (lab, t, rank) in enumerate(parts):
        res = filt.filter_item(tax, wl, t)
        if res.issue_areas:
            hits.append((rank, 0 if res.tier == 1 else 1, n, lab, t))
    return [(lab, t) for _r, _t, _n, lab, t in sorted(hits)]


class EPReader(amendtext.Reader):
    cc, table, key_col = "eu", "eu_divisions", "vote_id"
    version = "eu-1"     # unchanged 20 December 2026: the amendments read before stand

    def __init__(self, client):
        self.client = client
        self._tax = None
        self._docs = {}
        self._replies = {}
        self._files = {}
        self._motions = {}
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
        out, titled, motions = [], {}, []
        for key, date, label, areas in conn.execute(
                "SELECT vote_id, date, label, areas FROM eu_divisions "
                "ORDER BY date DESC, vote_id DESC"):
            label = ref_dashes(label or "")
            head = label.split("—", 1)[0].strip()
            for ref in ANY_REF.findall(label):
                titled.setdefault((date, head), set()).add(ref)
            got = parse_label(label) if re.search(r"\bAm\s", label) else None
            if got:
                out.append({"key": key, "date": date, "title": label[:200], "areas": areas,
                            "kind": "am", "ref": got[0], "number": got[1], "part": got[2]})
                continue
            if not areas or areas in ("[]", ""):
                continue
            tg = target(label)
            if tg:
                motions.append({"key": key, "date": date, "title": label[:200], "areas": areas,
                                "kind": "whole" if tg[0] == "whole" else "para", "target": tg,
                                "head": head, "ref": (ANY_REF.findall(label.split("—", 1)[-1]) or [None])[0]})
        for m in motions:
            if not m["ref"]:
                refs = titled.get((m["date"], m.pop("head")), set())
                m["ref"] = next(iter(refs)) if len(refs) == 1 else None
                m["ref_from"] = "sitting" if m["ref"] else "{0} reference(s) on the sitting's labels".format(len(refs))
            else:
                m.pop("head")
            out.append(m)
        return out

    def refs(self, row):
        if not row.get("ref") or not doc_id(row["ref"]):
            return []
        if row.get("kind") == "whole":
            return [row["ref"], "whole text"]
        if row.get("kind") == "para":
            kind, num, point = row["target"]
            return [row["ref"], "{0} {1}".format(kind, num) + (", point " + point if point else "")]
        return [row["ref"], "Am {0}".format(row["number"])]

    def _motion(self, ident):
        if ident not in self._motions:
            work = ((self._reply(ident) or {}).get("data") or [{}])[0]
            url = docx_urls(work).get("en")
            if not url:
                raise ValueError("{0}: no English DOCX".format(ident))
            data = self.client.get_bytes(url, FEED, "{0}-en".format(ident), archive=False)
            if not data or data[:2] != b"PK":
                raise ValueError("{0} is not a DOCX".format(ident))
            self._motions[ident] = (motion(data), url)
        return self._motions[ident]

    def fetch_motion(self, row, refs):
        """A paragraph, recital or citation vote, or the text as a whole."""
        ident = doc_id(row["ref"])
        try:
            mo, url = self._motion(ident)
        except Exception as exc:                        # noqa: BLE001
            self._refused(exc)
            return amendtext.unreadable(refs, "{0}: {1}".format(type(exc).__name__, str(exc)[:160]))
        if not mo["paragraphs"]:
            return amendtext.unreadable(refs, "{0}: no numbered paragraphs found".format(ident))
        if row["kind"] == "whole":
            tax, wl, _mask = self.taxonomy()
            parts = on_ground(mo, tax, wl) or [("§ {0}".format(k), t) for k, t in
                                                sorted(mo["paragraphs"].items())[:3]]
            words = " | ".join("{0}: {1}".format(lab, t) for lab, t in parts)
            label = "{0}, the text as a whole ({1} of its parts on our ground)".format(
                row["ref"], len(parts))
            return amendtext.Lookup("ok", refs=refs, texts=[amendtext.entry(
                label, "resolution", "{0}#whole".format(ident), url, words, words,
                purpose_chars=amendtext.OPERATIVE_CHARS)])
        kind, num, point = row["target"]
        words = passage(mo, kind, num, point)
        if not words:
            return amendtext.unreadable(refs, "{0}: no {1} {2} in the motion".format(ident, kind, num))
        label = "{0} {1}{2} of {3}".format(kind, num, ", point " + point if point else "", row["ref"])
        return amendtext.Lookup("ok", refs=refs, texts=[amendtext.entry(
            label, "paragraph", "{0}#{1}-{2}".format(ident, kind, num), url, words, words,
            purpose_chars=amendtext.OPERATIVE_CHARS)])

    def _reply(self, ident):
        if ident not in self._replies:
            self._replies[ident] = self.client.get_json(API.format(ident), FEED, "ep-doc-{0}".format(ident))
        return self._replies[ident]

    def _ranges(self, ident):
        if ident not in self._docs:
            self._docs[ident] = ranges(self._reply(ident))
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
        if row.get("kind") in ("para", "whole"):
            return self.fetch_motion(row, refs)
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
        lang = "en"
        if not url:
            lang, url = best_docx(amendment_docs(self._reply(ident)).get(am_id) or {})
        if not url:
            return amendtext.unreadable(refs, "{0}: no DOCX in any language yet".format(am_id))
        if lang != "en":
            refs = refs + ["lang:" + lang]
        try:
            ams = self._file(url, am_id if lang == "en" else "{0}-{1}".format(am_id, lang))
        except Exception as exc:                        # noqa: BLE001
            self._refused(exc)
            return amendtext.unreadable(refs, "{0}: {1}".format(type(exc).__name__, str(exc)[:160]))
        a = ams.get(row["number"])
        if not a or not a["words"]:
            return amendtext.unreadable(refs, "{0}: no 'Amendment {1}' block with words".format(am_id, row["number"]))
        label = "Amendment {0} to {1}".format(row["number"], row["ref"]) + (
            " ({0})".format(a["article"]) if a["article"] else "") + (
            " [{0} text; no English version yet]".format(lang) if lang != "en" else "")
        text = " ".join(x for x in (a["article"], a["words"]) if x)
        texts = [amendtext.entry(label, "amendment", "{0}#{1}".format(am_id, row["number"]), url, a["words"], text)]
        gone = self._deleted_passage(row, a)
        if gone:
            texts.append(gone)
        return amendtext.Lookup("ok", refs=refs, texts=texts)

    @staticmethod
    def _lone_deletion(lookup):
        texts = lookup.texts or []
        return (len(texts) == 1 and texts[0].get("kind") == "amendment"
                and fold_words(texts[0].get("purpose")) == "deleted")

    def stale(self, lookup):
        """A stored deletion ("Paragraph N deleted") read before the passage it
        deletes was attached (25 December 2026): read once more."""
        return lookup.version == self.version and self._lone_deletion(lookup)

    def version_for(self, lookup):
        """A deletion whose passage could not be read is stored as "eu-1.del",
        so it is not read again every run."""
        return self.version + ".del" if self._lone_deletion(lookup) else self.version

    def _deleted_passage(self, row, a):
        """An amendment that deletes a paragraph, recital or citation says only
        "deleted": the passage it deletes, from the motion, is what the vote is
        about (25 December 2026: 75 unclear votes had a text of under 100
        characters, most of them "Paragraph N deleted"). None when the
        amendment is not a deletion or the passage cannot be read."""
        if fold_words(a.get("words")) != "deleted":
            return None
        m = DELETES.match(a.get("article") or "")
        if not m:
            return None
        kind = KIND[m.group(1).lower()]
        num = m.group(2).upper() if kind == "Recital" else m.group(2)
        point = m.group(3)
        try:
            mo, url = self._motion(doc_id(row["ref"]))
        except Exception as exc:                        # noqa: BLE001
            self._refused(exc)
            return None
        words = passage(mo, kind, num, point)
        if not words:
            return None
        label = "the text it deletes: {0} {1}{2} of {3}".format(kind, num, ", point " + point if point else "",
                                                               row["ref"])
        return amendtext.entry(label, "paragraph", "{0}#{1}-{2}".format(doc_id(row["ref"]), kind, num), url,
                               words, words, purpose_chars=amendtext.OPERATIVE_CHARS)


DELETES = re.compile(r"^\s*(Paragraph|Recital|Citation)\s+(\d{1,3}|[A-Z]{1,3})\b"
                     r"(?:\s*[-–]\s*(?:point|indent)\s*\(?([a-z]{1,3})\)?)?\s*$", re.I)


def fold_words(text):
    return " ".join(re.sub(r"[^\w\s]", " ", str(text or "")).lower().split())


def make_reader(client):
    return EPReader(client)
