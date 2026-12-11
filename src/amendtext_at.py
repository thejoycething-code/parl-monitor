"""Austria (Nationalrat, Bundesrat): the motion or amendment a Klub vote is
on (19 October 2026).

src/amendtext.py is the design; this is the Parliament's source and
identifiers.

THE GAP. at_divisions stores each vote as a stage of an item's history, and
a stage names a motion or amendment only by its kind, its movers and its
citation: "Unselbständiger Entschließungsantrag der Abgeordneten ...
betreffend ... (128/UEA) abgelehnt", "Abänderungsantrag der Abgeordneten ...
(AA-84) angenommen", "Ausschuss für Familie und Jugend: Entschließungsantrag
... (17/EAA) angenommen (22/AEA)", "75. Sitzung des Nationalrates:
Entschließungsantrag angenommen (82/E)". The vote takes its item's areas: a
motion on the parent bill's page inherits the bill's, and an Abänderungsantrag
is titled only by the law it amends. Measured on the store (sha 6875186d5594,
19 October 2026): 167 of the 307 stored votes are on such a motion or
amendment (86 on the motion's own page, 77 on a parent's citing it, 4 naming
nothing).

THE SOURCE. Each motion and amendment is an item (Verhandlungsgegenstand) of
its own on www.parlament.gv.at (the Parliament's Open Data, CC BY 4.0; the
/gegenstand/ and /dokument/ pages are web pages, so robots.txt is asked for
every URL, and a path it disallows is a gap):

    https://www.parlament.gv.at/gegenstand/XXVIII/UEA/128?json=TRUE

gives its heading (content.description: "Unselbständiger Entschließungsantrag
... betreffend Maßnahmenpaket zur Erhöhung des Mädchenanteils an HTL") and its
documents: the motion as filed, a scan of the signed original with an OCR
text layer (PDF), or for an adopted Entschließung (E) clean HTML.

THE LINK, by the Parliament's own identifiers: a vote on the motion's own
page is that item (its key); a vote on a parent's page reads the first
citation its stage names ("(128/UEA)", "(AA-84)", "(51/AAA)", "(17/EAA)",
"(82/E)"), resolved to the ONE item of the same Gesetzgebungsperiode (the
Bundesrat for -BR) with that citation in at_items. A committee's
"Abänderungsantrag angenommen" naming no citation is never guessed: it is
not a candidate.

THE PURPOSE is the House's own heading and the operative words: after the
LAST "Der Nationalrat (Bundesrat, ... Ausschuss) wolle [in zweiter Lesung]
beschließen:" (an Entschließungsantrag's Begründung comes FIRST; an EAA
prints the committee's formula and then the House's), to "Begründung" or the
document's footer. An adopted Entschließung (E) is all operative. The
Begründung stays in the body: a term there is review only. OCR noise
("ENTSCHL/ESSUNGSANTRAG", "beschließen :") is tolerated by the cut, never
corrected.
"""

from __future__ import annotations

import html
import os
import re

from src import amendtext, filter as filt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://www.parlament.gv.at"
DETAIL = BASE + "/gegenstand/{0}?json=TRUE"
FEED = "at-amendment-text"
PURPOSE_CHARS = amendtext.OPERATIVE_CHARS
KINDS = ("UEA", "UEA-BR", "AA", "AAA", "EAA", "AEA", "E", "E-BR")

_CITE = re.compile(r"\((\d+/UEA(?:-BR/\d{4})?|AA-\d+|\d+/(?:AAA|EAA|AEA)|\d+/E(?:-BR(?:/\d{4})?)?)\)")
_FORMULA = re.compile(r"(?:Der|Die)\s+(?:Nationalrat|Bundesrat|[\wÄÖÜäöüß\-]*[Aa]usschuss[^:\n]{0,80}?)\s+"
                      r"wolle\s+(?:[\wäöü ]{0,30}?\s)?beschl[^\s:]*(?:\s*en)?\s*:?", re.I)
_BEGR = re.compile(r"\bB\s*e\s*g\s*r\s*ü\s*n\s*d\s*u\s*n\s*g\b", re.I)
_FOOTER = re.compile(r"\d+/[A-Z\-]+(?:/\d{4})?\s+[XVI]+\.\s*GP\s*-|gescanntes\s+Original|www\.parlament\.gv\.at", re.I)


def citation(text):
    m = _CITE.search(text or "")
    return m.group(1) if m else None


def operative(text):
    """The operative words of a motion or amendment as filed: after the last
    "... wolle beschließen:" up to its Begründung or the footer; "" when the
    text has no formula."""
    text = text or ""
    ms = list(_FORMULA.finditer(text))
    if not ms:
        return ""
    op = text[ms[-1].start():]
    ends = [m.start() for m in (_BEGR.search(op, ms[-1].end() - ms[-1].start()), _FOOTER.search(op)) if m]
    return op[:min(ends)].strip() if ends else op.strip()


def html_text(raw):
    t = raw.decode("utf-8", "replace") if isinstance(raw, bytes) else raw
    t = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", t)
    t = re.sub(r"(?i)<\s*(?:br|/p|/div|/h\d)\s*/?>", "\n", t)
    t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    return "\n".join(" ".join(l.split()) for l in t.splitlines() if l.strip())


class AustriaReader(amendtext.Reader):
    cc, table, key_col = "at", "at_divisions", "division_key"
    version = "1"

    def __init__(self, client):
        self.client = client
        self._tax = None
        self._cites = {}
        self._items = {}
        self._ocr = set()       # items read by OCR: a scan with no text layer

    def taxonomy(self):
        if self._tax is None:
            import importlib.util
            spec = importlib.util.spec_from_file_location(
                "at_rollcalls_for_amendtext", os.path.join(ROOT, "tools", "at_rollcalls.py"))
            at = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(at)
            self._tax = (filt.load_taxonomy(at.TAXONOMY, country=at.TAXONOMY_COUNTRY), at.empty_watchlist(), None)
        return self._tax

    def candidates(self, conn):
        self._cites = {}
        for key, gp, cit in conn.execute(
                "SELECT item_key, gp, citation FROM at_items WHERE ityp IN ({0})".format(
                    ",".join("?" * len(KINDS))), KINDS):
            self._cites.setdefault((gp, cit), []).append(key)
        rows = conn.execute(
            "SELECT d.division_key, d.date, d.text, d.areas, i.ityp, d.item_key FROM at_divisions d "
            "JOIN at_items i USING (item_key) WHERE i.ityp IN ({0}) OR d.text LIKE '%ntschließungsantrag%' "
            "OR d.text LIKE '%nderungsantrag%' OR d.text LIKE '%Zusatzantrag%' "
            "ORDER BY d.date DESC, d.division_key".format(",".join("?" * len(KINDS))), KINDS)
        return [{"key": k, "date": d, "title": (t or "")[:300], "text": t, "areas": a, "ityp": ity, "item_key": ik}
                for k, d, t, a, ity, ik in rows]

    def refs(self, row):
        cit = citation(row.get("text"))
        # an AEA (a committee's own motion) has no document of its own; the
        # Entschließung it became, cited in its stage ("(93/E)"), is its text
        if row.get("ityp") in KINDS and not (row.get("ityp") == "AEA" and cit and cit.endswith("/E")):
            return [row["item_key"]]
        if not cit:
            return []
        gp = row["item_key"].split("/", 1)[0]
        keys = self._cites.get((gp, cit), [])
        return [keys[0]] if len(keys) == 1 else ["?{0} ({1} items cited {2})".format(cit, len(keys), gp)]

    def _item(self, key):
        if key not in self._items:
            try:
                detail = self.client.get_json(DETAIL.format(key), FEED, "item-" + key.replace("/", "-"),
                                              archive=False) or {}
                content = detail.get("content") or {}
                docs = [d for g in content.get("documents") or [] for d in (g.get("documents") or [])]
                htm = [d for d in docs if (d.get("type") or "").upper() == "HTML"]
                pdf = [d for d in docs if (d.get("type") or "").upper() == "PDF"]
                doc = (htm or pdf or [None])[0]
                if doc is None:
                    raise ValueError("no document listed")
                url = BASE + doc["link"]
                raw = self.client.get_bytes(url, FEED, "doc-" + key.replace("/", "-"), archive=False)
                if raw[:5] == b"%PDF-":
                    from src.prov_fetch import pdf_text
                    text = pdf_text(raw)
                    if len(text.replace("=====PAGE", "").strip()) < 200:
                        from src import ocr
                        text = ocr.scan_text(raw, "deu")
                        if len(text) < 200:
                            raise ValueError("scanned, no text layer")
                        self._ocr.add(key)
                else:
                    text = html_text(raw)
                self._items[key] = (content.get("description") or content.get("title") or "", url, text,
                                    key.split("/")[1])
            except Exception as exc:                    # noqa: BLE001 - fail loud, once per item
                self._items[key] = exc
        return self._items[key]

    def fetch(self, row, refs):
        if refs[0].startswith("?"):
            return amendtext.unreadable(refs, "citation " + refs[0][1:])
        got = self._item(refs[0])
        if isinstance(got, Exception):
            return amendtext.unreadable(refs, "{0}: {1}".format(refs[0], str(got)[:140]))
        heading, url, text, ityp = got
        if ityp in ("E", "E-BR"):
            # an adopted Entschließung: the heading, then the House's resolution itself
            op = text.split(heading[-40:], 1)[-1] if heading and heading[-40:] in text else text
        else:
            op = operative(text)
        purpose = "\n".join(x for x in (heading, op) if x)
        return amendtext.Lookup("ok", refs=list(refs) + (["ocr:tesseract"] if refs[0] in self._ocr else []), texts=[amendtext.entry(
            "{0} {1}".format(ityp, refs[0]), ityp, refs[0], url, purpose, text, purpose_chars=PURPOSE_CHARS)])

    def apply(self, conn, row, result):
        # at_divisions has areas only (no matched_terms or tier columns)
        return amendtext.apply_columns(conn, self.table, self.key_col, row["key"], result,
                                       terms_col=None, tier_col=None)


def make_reader(client):
    return AustriaReader(client)
