"""Belgium (federal Chamber): the amendments a vote names (19 October 2026).

src/amendtext.py is the design; this is the Chamber's source and identifiers.

THE GAP. The Chamber votes amendments one by one or several on one
electronic vote, and its record names each only by number, mover and the
document that prints it: "Vote sur l'amendement n° 20 de Caroline Désir à
l'article 2. (1338/9)", "... tendant à insérer une demande 14.22(n).
(859/5)". The vote took its dossier's areas. Measured on the store (sha
6875186d5594, 19 October 2026): 676 of the 1,290 recorded votes decided at
least one amendment question (1,254 questions, 102 documents); 662 of them
carried no area.

THE SOURCE. The Chamber's parliamentary documents on www.lachambre.be (the
host the collector reads; robots.txt allows /FLWB/ and asks Crawl-delay: 5,
kept by make_reader), one PDF per document number:

    https://www.lachambre.be/FLWB/PDF/56/1338/56K1338009.pdf    (doc 1338/9)

bilingual, with a text layer: each amendment opens on a line of its own in
French, "N° 20 de Mme Désir", and in Dutch, "Nr. 20 van mevrouw Désir",
followed by the article it amends, the change, and "JUSTIFICATION" /
"VERANTWOORDING" (or, with none, the movers' signatures, "Frédéric Daerden
(PS)").

THE LINK, by the Chamber's own identifiers: each French question of the
vote (be_divisions.subjects) gives the amendment number(s) and the document
"(dossier/n)"; the amendment is the block that opens with "N° <n>" in that
document. Where the record cites the TEXT the amendment is to rather than the
paper printing it (a programme law's "Articles adoptés", 1378/37 and 909/29:
188 questions on 19 October 2026), the amendment is the block with that
number in the ONE amendment paper of the dossier that prints it: the papers
the cited document's own cover lists as "Amendements" and the FOLLOWING
papers after it (a dossier numbers its amendments once, across committee and
plenary). A number found nowhere, in two papers, or opening more than one
block in a language, is a gap. The movers' names are not used to link (the
record names one "cs", the document all of them).

THE FIREWALL. On 19 October 2026, after about a hundred document requests
five seconds apart, www.lachambre.be answered "Request Rejected" (an F5
page, HTML, 247 bytes) to every request for some minutes. It is never worked
around: the reader stops asking the host for the rest of the run (every vote
left is a gap, read next week), and the weekly reads at most 40 new votes.

THE PURPOSE is the amendment's own change, in each language: from its
heading to the justification (or signatures, or the next amendment). Both
halves are one text, matched with the Dutch and the French taxonomy together
(each list's terms are its own language's words; config/taxonomy-nl.yaml and
taxonomy-fr.yaml, loaded for 'be' as tools/be_rollcalls.py loads them). The
justification is kept in the body: a term there is review only.

NOT READ: the votes on a "motion pure et simple" after an interpellation (101
of the 108 motion votes): that motion has no text, only "La Chambre ...
passe à l'ordre du jour". The few motions of recommendation are printed in
the committee's record, found only by date and committee: left for later.
"""

from __future__ import annotations

import json
import os
import re

from src import amendtext, filter as filt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOC_URL = "https://www.lachambre.be/FLWB/PDF/{leg}/{dossier:04d}/{leg}K{dossier:04d}{n:03d}.pdf"
FEED = "be-amendment-text"
CRAWL_DELAY_S = 5.0
FOLLOWING = 2            # papers after the cited one searched for an amendment it does not print
PURPOSE_CHARS = amendtext.OPERATIVE_CHARS

_QUESTION = re.compile(r"\bamendements?\s+n[°o]s?\s*(?P<nums>\d+(?:\s*(?:,|et|à)\s*\d+)*)\b.*?"
                       r"\(\s*(?P<dossier>\d[\d\s]*?)\s*/\s*(?P<n>\d+)\s*\)", re.I | re.S)
_FR_HEAD = re.compile(r"^\s*N[°o]\s*(\d+)\s+(?:de|du|des|d['’])", re.I)
_NL_HEAD = re.compile(r"^\s*Nr\.?\s*(\d+)\s+van\b", re.I)
_END = re.compile(r"^\s*(?:JUSTIFICATION|VERANTWOORDING)\s*$|^\s*(?!Art\b|Intitul|Opschrift|Chapitre|Hoofdstuk|Titre|Titel|Annexe|Bijlage)[A-ZÀ-Ý][\w'’\-\. ]{2,60}\s"
                  r"\((?!nouveau|nieuw)[A-Za-z!\-&é ]{2,20}\)\s*$")
_FURNITURE = re.compile(r"^\s*(?:=====PAGE|\d{1,3}\s*$|\d{2,4}/\d{3}DOC\s+\d+|KAMER\s+•|CHAMBRE\s+•|\d{4,6}$)")


def questions(subjects_json):
    """[(amendment numbers, dossier, doc n)] of a vote's French questions."""
    try:
        subjects = json.loads(subjects_json or "[]")
    except ValueError:
        return []
    out = []
    for pair in subjects:
        fr = pair[1] if isinstance(pair, (list, tuple)) and len(pair) > 1 else ""
        m = _QUESTION.search(" ".join((fr or "").split()))
        if not m:
            continue
        nums = []
        for part in re.split(r"\s*(?:,|\bet\b)\s*", m.group("nums")):
            r = re.match(r"^(\d+)\s*à\s*(\d+)$", part.strip())
            if r and int(r.group(1)) < int(r.group(2)) <= int(r.group(1)) + 100:
                nums.extend(range(int(r.group(1)), int(r.group(2)) + 1))
            elif part.strip().isdigit():
                nums.append(int(part))
        dossier = int(re.sub(r"\s", "", m.group("dossier")))
        for n in nums:
            out.append((n, dossier, int(m.group("n"))))
    return list(dict.fromkeys(out))


def amendment_blocks(text):
    """{('fr'|'nl', n): [lines]} of a document's amendments; a number heading
    two blocks in one language maps to None (ambiguous)."""
    lines = [l.strip() for l in (text or "").replace("\r", "").split("\n")]
    out, cur = {}, None
    for l in lines:
        if not l or _FURNITURE.match(l):
            continue
        m, lang = _FR_HEAD.match(l), "fr"
        if not m:
            m, lang = _NL_HEAD.match(l), "nl"
        if m:
            key = (lang, int(m.group(1)))
            if key in out:
                out[key] = None
                cur = None
                continue
            out[key] = [l]
            cur = key
            continue
        if cur is not None and out.get(cur) is not None:
            out[cur].append(l)
    return out


_COVER_LINE = re.compile(r"^\s*(\d{3})(?:\s*(?:à|et|en|tot)\s*(\d{3}))?\s*:\s*Amendement", re.I | re.M)


def amendment_documents(text):
    """The document numbers a document's own cover lists as amendments
    ("029: Amendements.", "017 à 019: Amendements.")."""
    out = []
    for m in _COVER_LINE.finditer(text or ""):
        a, b = int(m.group(1)), int(m.group(2) or m.group(1))
        if a <= b <= a + 20:
            out.extend(range(a, b + 1))
    return sorted(set(out))


def operative(block):
    """The change: the heading's lines up to the justification or signatures."""
    out = []
    for l in block or []:
        if out and _END.match(l):
            break
        out.append(l)
    return "\n".join(out)


def merged_taxonomy(*taxes):
    """One taxonomy holding every list's terms (each list's terms are its own
    language's words, so the union reads either half of a bilingual text)."""
    taxes = [t for t in taxes if t is not None]
    terms, excl = {}, set()
    for t in taxes:
        for area, tiers in t.terms.items():
            for tier, lst in tiers.items():
                terms.setdefault(area, {}).setdefault(tier, []).extend(lst)
        excl |= set(t.exclusions or ())
    return filt.Taxonomy(version="+".join(t.version for t in taxes), terms=terms, exclusions=excl)


class BelgiumReader(amendtext.Reader):
    cc, table, key_col = "be", "be_divisions", "division_key"
    version = "1"

    def __init__(self, client):
        self.client = client
        self._tax = None
        self._docs = {}
        self._rejected = None

    def taxonomy(self):
        if self._tax is None:
            import importlib.util
            spec = importlib.util.spec_from_file_location(
                "be_rollcalls_for_amendtext", os.path.join(ROOT, "tools", "be_rollcalls.py"))
            be = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(be)
            nl, fr = be._taxonomies()
            self._tax = (merged_taxonomy(nl, fr), filt.Watchlist(entities=[], bill_titles=[], act_shorts=[]), None)
        return self._tax

    def candidates(self, conn):
        rows = conn.execute(
            "SELECT division_key, date, heading_fr, subjects, areas, legislature FROM be_divisions "
            "WHERE subjects LIKE '%amendement%' ORDER BY date DESC, sitting DESC, vote_no DESC")
        return [{"key": k, "date": d, "title": h, "subjects": s, "areas": a, "leg": leg}
                for k, d, h, s, a, leg in rows]

    def refs(self, row):
        return ["amendement {0} ({1}/{2})".format(n, d, doc) for n, d, doc in questions(row.get("subjects"))]

    def _doc(self, leg, dossier, n):
        key = (leg, dossier, n)
        if key not in self._docs:
            url = DOC_URL.format(leg=leg, dossier=dossier, n=n)
            if self._rejected:
                self._docs[key] = ValueError(self._rejected)
                return self._docs[key]
            try:
                raw = self.client.get_bytes(url, FEED, "doc-{0}-{1}".format(dossier, n), archive=False)
                if raw[:5] != b"%PDF-" and b"Request Rejected" in raw[:400]:
                    # the site's firewall refused us: never worked around; the
                    # host is not asked again this run (a gap for every vote left)
                    self._rejected = "the Chamber's web firewall rejected the request ('Request Rejected')"
                    raise ValueError(self._rejected)
                from src.prov_fetch import pdf_text
                text = pdf_text(raw)
                self._docs[key] = (url, amendment_blocks(text), amendment_documents(text))
            except Exception as exc:                    # noqa: BLE001 - fail loud, once per document
                self._docs[key] = exc
        return self._docs[key]

    def fetch(self, row, refs):
        leg = int(row.get("leg") or str(row["key"]).split("/")[0])
        texts, problems = [], []
        for n, dossier, doc in questions(row.get("subjects")):
            doc_found = None
            got = self._doc(leg, dossier, doc)
            if isinstance(got, Exception):
                problems.append("document {0}/{1}: {2}".format(dossier, doc, str(got)[:100]))
                continue
            url, blocks, listed = got
            fr, nl = blocks.get(("fr", n), False), blocks.get(("nl", n), False)
            if fr is False and nl is False:
                # The record cites the text the amendment is to (a programme
                # law's "articles adopted", 1378/37), not the paper printing
                # it: the dossier's amendments are numbered once for the whole
                # dossier, so the ONE amendment paper of the dossier (those the
                # cited document's cover lists, and the next papers after it)
                # that prints the number is the amendment.
                found = []
                for other in sorted(set(listed) | set(range(doc + 1, doc + 1 + FOLLOWING))):
                    if other == doc:
                        continue
                    g = self._doc(leg, dossier, other)
                    if isinstance(g, Exception):
                        if self._rejected:
                            break
                        continue
                    ofr, onl = g[1].get(("fr", n), False), g[1].get(("nl", n), False)
                    if ofr is not False or onl is not False:
                        found.append((other, g[0], ofr, onl))
                if len(found) == 1:
                    doc_found, url, fr, nl = found[0]
                elif found:
                    problems.append("amendment {0} printed in {1} papers of dossier {2}".format(n, len(found), dossier))
                    continue
            if fr is None or nl is None:
                problems.append("amendment {0} heads two blocks in {1}/{2}".format(n, dossier, doc))
                continue
            if not fr and not nl:
                problems.append("amendment {0} not in {1}/{2}".format(n, dossier, doc))
                continue
            purpose = "\n".join(x for x in (operative(fr or []), operative(nl or [])) if x)
            body = "\n".join(x for x in ("\n".join(fr or []), "\n".join(nl or [])) if x)
            where = doc_found if doc_found is not None else doc
            texts.append(amendtext.entry("amendement n° {0} ({1}/{2})".format(n, dossier, where), "amendment",
                                         "{0}/{1}#{2}".format(dossier, where, n), url, purpose, body,
                                         purpose_chars=PURPOSE_CHARS))
        if problems:
            # a vote read only in part is a gap: its other amendments may be what it was about
            return amendtext.unreadable(refs, "; ".join(problems)[:240])
        return amendtext.Lookup("ok", refs=list(refs), texts=texts)

    def apply(self, conn, row, result):
        # be_divisions has no tier column: areas and terms only
        return amendtext.apply_columns(conn, self.table, self.key_col, row["key"], result, tier_col=None)


def make_reader(client):
    if hasattr(client, "set_host_throttle"):
        client.set_host_throttle("www.lachambre.be", CRAWL_DELAY_S)
    return BelgiumReader(client)
