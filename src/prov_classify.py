"""Classification for the provincial legislatures: TEXT, PER PASSAGE.

Measured before the build (docs/canada-provinces-scope.md, finding 2): the
English taxonomy matched 2 of 18 provincial test-case TITLES. Provincial
titles name a statute, not a subject ("Education Amendment Act, 2024" is the
pronoun and parental-notification bill). So a bill is classified on its
TEXT, passage by passage, and a division on its question, its debate heading
and the passages of the debate under that heading -- never on the title
alone. The same lesson as the Canada Gazette: match per passage, never on
the whole document, or one passing citation tags the lot.

QUEBEC IS CLASSIFIED IN FRENCH (2 October 2026). Its bills, Journal des
débats and procès-verbaux are French only, and the English taxonomy cannot
read them. config/taxonomy-qc.yaml (master docs/keyword-taxonomy-qc.md,
same area keys) is the French layer: classify(..., fr_tax=, fr_title=,
fr_texts=) runs it over FRENCH text only, and the English taxonomy over the
English title only. Neither is ever run over the other language's text: the
German lesson is that substring matching across languages collides.

Three layers, all needed:
  * config/taxonomy.yaml, unchanged (Christopher's to version);
  * config/watchlist-prov.yaml `terms:` -- provincial policy vocabulary the
    taxonomy measurably lacks (Policy 713, SOGI 123, "Parents' Bill of
    Rights", preferred names and pronouns), matched like taxonomy terms;
  * config/watchlist-prov.yaml `provinces.<prov>.bills:` -- watched bill
    KEYS. Matched by key only: titles recur ("Education Amendment Act,
    2025"), so a title would tag the wrong year's bill.

STATUTE NAMES ARE MASKED IN BILL TEXT. An omnibus bill names every Act it
amends: Alberta Bill 26 (puberty blockers) amends the "Human Tissue and
Organ Donation Act" for a corporate rename, and matched area 13 on that name
alone. Area 13 feeds the 5CA, so a vote on Bill 26 would have been scored as
a position on organ donation. Capitalised "... Act" names are replaced
before body passages are matched; the bill's own title is still matched
unmasked, as a passage of its own.
"""

from __future__ import annotations

import os
import re
import unicodedata

import yaml

from src import filter as filt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAXONOMY = os.path.join(ROOT, "config", "taxonomy.yaml")
TAXONOMY_QC = os.path.join(ROOT, "config", "taxonomy-qc.yaml")
# Which provinces read French, and with which layer. New Brunswick's French
# column is DROPPED, not classified (its English column says the same).
FRENCH_LAYERS = {"qc": TAXONOMY_QC}
WATCHLIST = os.path.join(ROOT, "config", "watchlist-prov.yaml")
# Migration is collated, never campaigned (src/partner.py HIDDEN_AREAS).
HIDDEN_AREAS = (11,)

_ACT_NAME = re.compile(
    r"\b(?:[A-Z][\w'’\-]*\.?,?\s+(?:(?:and|of|the|for|on|in|to|des|de|la|du|et|sur)\s+)*)+"
    r"(?:Act|Code|Loi)\b(?:,?\s+\d{4})?")

_RAW = {}


def _raw(path=None):
    path = path or WATCHLIST
    if path not in _RAW:
        with open(path, encoding="utf-8") as fh:
            _RAW[path] = yaml.safe_load(fh) or {}
    return _RAW[path]


def load_taxonomy(path=None):
    return filt.load_taxonomy(path or TAXONOMY)


def load_french_taxonomy(prov):
    """The French layer for a province, or None where there is none."""
    path = FRENCH_LAYERS.get(prov)
    return filt.load_taxonomy(path) if path else None


def load_watchlist(prov, path=None):
    """A filter.Watchlist whose entities are the shared and the province's
    `terms:`. Bills are NOT compiled into entities (key-only, see above)."""
    raw = _raw(path)
    entities = []
    specs = list(raw.get("terms") or []) + list(
        ((raw.get("provinces") or {}).get(prov) or {}).get("terms") or [])
    for spec in specs:
        term = spec["term"] if isinstance(spec, dict) else spec
        areas = list((spec.get("areas") if isinstance(spec, dict) else None) or [])
        pattern, cs = filt._compile_term(term)
        guards = [filt._compile_term(g) for g in ((spec.get("with") if isinstance(spec, dict) else None) or [])]
        not_before = spec.get("not_before") if isinstance(spec, dict) else None
        entities.append((term, _Guarded(pattern, cs, guards, not_before), cs, areas, False))
    return filt.Watchlist(entities=entities, bill_titles=[], act_shorts=[])


class _Guarded:
    """A compiled term that matches only with one of its guards in the same
    passage -- the taxonomy's {term, with: [...]} form, for watchlist terms.

    not_before: a regex; a hit the text right after it matches is not a hit.
    "notwithstanding clause (a), the rights of the members" (Saskatchewan's
    Co-operatives Act, 2025, Bill 44) is a cross-reference to the clause above,
    not the Charter's s.33; read in full texts since #511, it tagged the bill."""

    def __init__(self, pattern, cs, guards, not_before=None):
        self.pattern, self.cs, self.guards = pattern, cs, guards
        self.not_before = re.compile(not_before) if not_before else None

    def search(self, text):
        hit = None
        for m in self.pattern.finditer(text):
            if self.not_before and self.not_before.match(text, m.end()):
                continue
            hit = m
            break
        if not hit or not self.guards:
            return hit
        low = text.lower()
        return hit if any(g.search(text if gcs else low) for g, gcs in self.guards) else None


def watched_bill(prov, key, path=None):
    """The watchlist entry for a bill KEY, or None."""
    if not key:
        return None
    return (((_raw(path).get("provinces") or {}).get(prov) or {}).get("bills") or {}).get(key)


def mask_statute_names(text):
    return _ACT_NAME.sub(" [statute] ", text or "")


# A Quebec statute cited in a bill carries its chapter number: "Loi
# concernant les soins de fin de vie (chapitre S-32.0001)", "Charte des
# droits et libertés de la personne (chapitre C-12)". The citation is what is
# masked, so a bill that amends the end-of-life care Act for one cross-
# reference is not filed under area 2 on the Act's name alone. The bill's own
# title is matched unmasked, and an Act named without its chapter is left.
# pypdf splits the capital from its word in the "LOIS MODIFIÉES PAR CE
# PROJET DE LOI" list ("– L oi favorisant le respect de la neutralité
# religieuse ... (chapitre R-26.2.01)"): Bills 23 and 37 of 42-1 were filed
# under area 8 on that list alone until the split form was allowed.
_LOI_CITED = re.compile(
    r"\b(?:L\s?oi|C\s?ode|C\s?harte|R\s?èglement)\b[^()]{0,220}?\(\s*(?:\d{4}\s*,\s*)?chapitre\s+[^)]{1,24}\)",
    re.S)
# An omnibus bill heads each amended Act's section with the Act's name in
# capitals and no chapter number: "LOI FAVORISANT LE RESPECT DE LA
# NEUTRALITÉ RELIGIEUSE DE L'ÉTAT ET VISANT NOTAMMENT À ENCADRER LES
# DEMANDES D'ACCOMMODEMENTS POUR UN MOTIF RELIGIEUX" filed Bill 37 of 2020
# (government procurement) under freedom of religion. The heading and its
# capitalised continuation lines are masked, before the lines are reflowed.
_LOI_HEADING = re.compile(r"^[ \t]*(?:LOI|CODE|CHARTE|RÈGLEMENT)\b[^\na-zà-ÿ]*$(?:\n[^\na-zà-ÿ]*[A-ZÀ-Ý][^\na-zà-ÿ]*$)*",
                          re.M)


def mask_statute_names_fr(text):
    return _LOI_CITED.sub(" [loi citée] ", text or "")


def mask_statute_headings_fr(text):
    return _LOI_HEADING.sub(" [loi citée] ", text or "")


def nfc(text):
    """Composed characters: pypdf can hand back 'i' + combining diaeresis,
    which 'laïcité' would never match."""
    return unicodedata.normalize("NFC", text or "")


class Result:
    __slots__ = ("areas", "terms", "tier", "excerpt")

    def __init__(self, areas=None, terms=None, tier=None, excerpt=None):
        self.areas, self.terms, self.tier, self.excerpt = (
            sorted(set(areas or [])), list(terms or []), tier, excerpt)

    def merge(self, other):
        if other is None:
            return self
        terms = self.terms + [t for t in other.terms if t not in self.terms]
        tiers = [t for t in (self.tier, other.tier) if t]
        return Result(set(self.areas) | set(other.areas), terms,
                      min(tiers) if tiers else None, self.excerpt or other.excerpt)

    def on_our_ground(self):
        return on_our_ground(self.areas)

    def __repr__(self):
        return "Result(areas={0}, tier={1}, terms={2})".format(self.areas, self.tier, self.terms)


def on_our_ground(areas):
    return any(a not in HIDDEN_AREAS for a in (areas or []))


def reflow(text):
    """Join a PDF's hard line breaks; keep blank-line paragraph breaks.

    pypdf gives one line per printed line, and filter.split_passages makes
    each line a passage -- so a phrase that wraps ("shall operate
    notwithstanding / ... Canadian Charter", "gender / dysphoria") was split
    across two passages and never matched. Reflowed, a long paragraph is cut
    on sentence boundaries (1,200 characters at most) instead."""
    return re.sub(r"[ \t]*(?<!\n)\n(?!\n)[ \t]*", " ", text or "")


def classify_text(tax, wl, title=None, body=None, mask=True, french=False):
    """Per-passage classification of one text. The title, when given, is a
    passage of its own and is never masked. french=True normalises to NFC
    and masks Quebec-style statute citations instead of English Act names."""
    if french:
        title, body = (nfc(title) or None), nfc(body)
        if mask and body:
            body = mask_statute_headings_fr(body)
    body = reflow(body)
    if mask and body:
        text = mask_statute_names_fr(body) if french else mask_statute_names(body)
    else:
        text = body or ""
    matches = filt.match_passages(tax, wl, text, title=title or None)
    areas, terms, excerpt = filt.aggregate_passages(matches)
    tiers = [m.result.tier for m in matches if m.result.tier]
    return Result(areas, terms, min(tiers) if tiers else None, excerpt)


def classify(tax, wl, prov, title=None, texts=(), bill_key=None, mask=True,
             inherit=None, fr_tax=None, fr_title=None, fr_texts=()):
    """Title + any number of body texts + a watched bill key + the areas a
    division INHERITS from its bill's stored text classification.

    `title`/`texts` are ENGLISH and go to `tax`; `fr_title`/`fr_texts` are
    FRENCH and go to `fr_tax` (Quebec). French text without a French layer
    is refused: the English taxonomy would read it and find nothing,
    silently."""
    res = classify_text(tax, wl, title=title, body=None)
    for body in texts:
        if body:
            res = res.merge(classify_text(tax, wl, body=body, mask=mask))
    if (fr_title or any(fr_texts or ())) and fr_tax is None:
        raise ValueError("French text for {0} without a French taxonomy layer".format(prov))
    if fr_title:
        res = res.merge(classify_text(fr_tax, wl, title=fr_title, body=None, french=True))
    for body in fr_texts or ():
        if body:
            res = res.merge(classify_text(fr_tax, wl, body=body, mask=mask, french=True))
    if inherit is not None:
        res = res.merge(inherit)
    entry = watched_bill(prov, bill_key)
    if entry:
        res = res.merge(Result(entry.get("areas") or [], [bill_key], 1))
    return res
