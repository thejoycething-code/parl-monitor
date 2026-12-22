"""The gate a court judgment or tribunal decision must pass to be on our ground
(22 December 2026, Chris: "the matching is also loose: most of the last 90
days' 15 matches aren't on our issues").

The weekly judgments sweep's old gate (two qualifying passages, or a tier-1 or
watchlist match in the case name) was the parliamentary filter run over a
hundred pages of judicial prose, and judicial prose quotes the same handful of
phrases whatever the case is about. Of the 15 Scottish and NI rulings it kept
between 23 September and 21 December 2026, about three were ours: Article 10
of the Convention quoted in a defamation claim over a McDonald's leaflet
("freedom of expression"), contact and residence orders in ordinary family
cases ("parental rights"), Article 5 recited in a deprivation-of-liberty order,
the Offences against the Person Act 1861 in every assault appeal, immigration
appeals ("leave to remain", "deportation").

So a judgment now needs STRONG evidence:

  * WEAK terms lend nothing on their own. They are the taxonomy's own terms
    (kept there, because in Parliament they are on our ground) that a court
    recites in cases about something else: the Convention's article headings,
    the family-law vocabulary of every contact case, the assault statute,
    child-protection and trafficking wording in criminal and immigration cases.
  * Migration (area 11) is not a courts subject: the courts page has always
    hidden migration-only cases, and the immigration appeals were a third of
    what the sweep kept.
  * COURT terms add what the taxonomy lacks for belief cases in employment
    tribunals: gender-critical belief, a claimant's Christian beliefs, the
    belief that marriage is between a man and a woman. Not Forstater by name:
    every philosophical-belief case cites it for the test, vegans' included.
  * A ruling qualifies with two passages holding a strong term, or a strong
    tier-1 or watchlist term in the case name itself.

Its areas are the strong terms' areas only, so a gender-critical belief case
that also quotes Article 10 is area 5, not area 5 and 7.
"""

from __future__ import annotations

import re

# Taxonomy and watchlist terms, as written there, that a court recites in
# cases on other subjects. Compared case-insensitively.
WEAK = {t.lower() for t in (
    # The Convention's article headings, recited in any Article 8 or 10 point.
    "free speech", "freedom of speech", "freedom of expression",
    # Every contact, residence and care case.
    "parental rights", "parental consent", "foster care", "kinship care", "child protection",
    "named person", "named persons", "family breakdown", "marriage law", "marriage allowance",
    # Criminal appeals and sentencing.
    "Offences against the Person Act 1861", "Crime and Policing", "child sexual abuse",
    "child sexual exploitation", "CSE", "Istanbul Convention", "violence against women and girls",
    "VAWG", "gender-based violence", "hate crime", "grooming gang*",
    # Trafficking and slavery points in immigration and criminal cases.
    "human trafficking", "modern slavery", "Modern Slavery Act",
    # Recited in every discrimination case, whatever the characteristic.
    "Equality Act 2010", "protected characteristic", "EHRC",
    # The charity's acronym and the regulator, both everywhere in court prose.
    "CARE", "Ofcom",
    # Recited in passing: the US free-speech clause in defamation and privacy
    # claims, coercion in every criminal and family case, a stillbirth in a
    # clinical-negligence history.
    "First Amendment", "coercion", "stillbirth*",
    # A Muslim claimant's complaint of Islamophobic treatment is a
    # discrimination claim, not the Islamophobia-definition debate.
    "Islamophobia",
    # The subject a teacher taught, in every teacher misconduct outcome for an
    # RE teacher (tools/uk_tra.py, 22 December 2026).
    "religious education",
    # Court prose on other subjects (22 December 2026, the held Scottish and
    # NI rulings read by hand): the Law Commission cited on any point of law;
    # Article 7 (no punishment without law) in extradition and sentencing; a
    # landlord's Ground E; IHR forms; a fetal heartbeat in an obstetric
    # negligence claim; an animal's euthanasia; "surrogate" for a substitute;
    # the Tavistock as a party's name; reasonable chastisement recited in
    # historic abuse claims.
    "Law Commission", "Article 7", "Ground E", "IHR", "fetal heartbeat", "euthanasia", "surrogate",
    "Tavistock", "reasonable chastisement",
)}

# Terms that are on our ground beside another strong term but never alone
# (22 December 2026, the held rulings read by hand): a surrogate mother or IVF
# in a discrimination or family history, a smack in a contact case, a brothel
# in a trafficking or medical history, an organ donation at a deathbed.
NOT_ALONE = {t.lower() for t in (
    "surrogacy", "surrogacy arrangement*", "IVF", "smacking", "brothel*", "organ donation*",
)}


def _alone(terms):
    """True when every term is one that cannot carry a ruling on its own."""
    names = [str(t).lower() for t in terms or []]
    return bool(names) and all(n in NOT_ALONE for n in names)


# Areas that are not court subjects (the courts page hides them too).
NOT_COURT_AREAS = {11}

# Court-only vocabulary: (area, label, regex). The taxonomy is the parliaments'
# and is not touched for this; these phrases only make sense in a judgment.
COURT_TERMS = (
    (5, "gender-critical belief", re.compile(r"\bgender[- ]critical\b", re.I)),
    (5, "belief that sex is immutable", re.compile(
        r"\bsex is (?:immutable|binary|real|biological)\b|\bbiological sex is immutable\b", re.I)),
    (5, "lack of belief in gender identity", re.compile(
        r"\b(?:lack of belief|does not believe|did not believe) in gender identity\b", re.I)),
    # The belief itself, held or expressed, never the bare label: a claimant
    # "brown skinned, Iranian and Christian" comparing himself with white
    # partners (a race claim) or a "non practising Christian" is not a belief
    # case; a devout Christian disciplined for her Christian beliefs is.
    (8, "Christian belief", re.compile(
        r"\b(?:devout|committed|evangelical|born-again|Bible-believing|orthodox) Christian\b"
        r"|\bChristian (?:faith|belief|beliefs|values|views|teaching|teachings|ethos|convictions|conscience|perspective)\b"
        r"|\b(?:his|her|their|my) (?:religious )?beliefs as a Christian\b", re.I)),
    (8, "Catholic faith", re.compile(
        r"\b(?:Roman )?Catholic (?:faith|belief|beliefs|teaching|teachings|values|convictions)\b|\bdevout Catholic\b", re.I)),
    (9, "marriage between a man and a woman", re.compile(
        r"\bmarriage (?:is|should be|can only be|could only be|was) (?:only )?(?:between|of) (?:a|one) man and (?:a|one) woman\b",
        re.I)),
    (1, "pro-life", re.compile(r"\bpro-life\b", re.I)),
)


def _term_areas(tax, wl):
    """{term lower: set(areas)} for the taxonomy and watchlist, built once."""
    cached = getattr(tax, "_court_term_areas", None)
    if cached is not None:
        return cached
    out = {}
    for area, tiers in tax.terms.items():
        for compiled in tiers.values():
            for term, *_rest in compiled:
                out.setdefault(str(term).lower(), set()).add(area)
    for term, _p, _cs, areas, _broad in getattr(wl, "entities", []):
        out.setdefault(str(term).lower(), set()).update(areas or [])
    try:
        tax._court_term_areas = out
    except AttributeError:
        pass
    return out


def strong(result, tax, wl, drop=()):
    """(terms, areas) of a FilterResult that a court ruling can rest on;
    `drop` (lower case) are terms a particular source cannot rest on."""
    if result is None or not result.matched():
        return [], set()
    by_term = _term_areas(tax, wl)
    terms, areas = [], set()
    for term in list(result.matched_terms) + list(result.watchlist_hits):
        if str(term).lower() in WEAK or str(term).lower() in drop:
            continue
        known = by_term.get(str(term).lower())
        if known is None:
            continue
        if not known:
            # A watched organisation (Sex Matters, Christian Concern) carries
            # no areas of its own: it makes the passage count, and the areas
            # come from the terms beside it.
            terms.append(term)
            continue
        got = (known & set(result.issue_areas)) - NOT_COURT_AREAS
        if not got:                     # migration only, or guarded out
            continue
        terms.append(term)
        areas |= got
    return terms, areas


def court_terms(passage):
    """[(area, label)] of the court-only vocabulary in a passage."""
    return [(area, label) for area, label, rx in COURT_TERMS if rx.search(passage or "")]


def classify(filt, tax, wl, title, text, min_passages=2, drop=()):
    """(result, terms, excerpt) when the ruling is on our ground, else None.

    result is a FilterResult whose issue_areas are the strong areas only.
    `drop` names terms or court labels (lower case) this source cannot rest
    on: a Northern Ireland Fair Employment case names a claimant's Catholic or
    Protestant community, not a belief on our ground (22 December 2026)."""
    drop = {d.lower() for d in drop}
    head = filt.filter_item(tax, wl, title or "")
    head_terms, head_areas = strong(head, tax, wl, drop)
    head_ok = bool(head_terms) and (head.tier == 1 or bool(head.watchlist_hits))

    passages = []                       # (passage, terms, areas, tier1)
    for passage in filt.split_passages(text or ""):
        res = filt.filter_item(tax, wl, passage, title="")
        terms, areas = strong(res, tax, wl, drop) if (res.tier == 1 or res.watchlist_hits) else ([], set())
        for area, label in court_terms(passage):
            if label.lower() in drop:
                continue
            if label not in terms:
                terms.append(label)
            areas.add(area)
        if terms:
            passages.append((passage, terms, areas, res.tier == 1 or bool(res.watchlist_hits)))

    if len(passages) < min_passages and not head_ok:
        return None
    areas, terms = set(head_areas if head_ok else ()), list(head_terms if head_ok else ())
    for _p, t, a, _t1 in passages:
        areas |= a
        for term in t:
            if term not in terms:
                terms.append(term)
    if not areas or _alone(terms):
        return None
    excerpt = None
    if passages:
        best = max(passages, key=lambda p: (len(p[1]), -len(p[0])))[0]
        excerpt = " ".join(best.split())
        if len(excerpt) > 260:
            excerpt = excerpt[:260].rsplit(" ", 1)[0] + "..."
    result = filt.FilterResult(matched_terms=[t for t in terms if t not in head.watchlist_hits],
                               issue_areas=sorted(areas), tier=1,
                               watchlist_hits=[t for t in terms if t in head.watchlist_hits])
    return result, terms, excerpt


def regate_terms(terms, areas, tax, wl, drop=()):
    """The stored areas a held ruling keeps, from its stored matched terms
    alone (tools/regate_courts.py): weak and migration terms dropped. The
    passage count cannot be checked again without the text, so this only
    ever narrows."""
    by_term = _term_areas(tax, wl)
    court_labels = {label: area for area, label, _rx in COURT_TERMS}
    keep = set()
    org = False
    drop = {d.lower() for d in drop}
    for term in terms or []:
        if str(term).lower() in WEAK or str(term).lower() in drop:
            continue
        if term in court_labels:
            keep.add(court_labels[term])
            continue
        known = by_term.get(str(term).lower())
        if known is not None and not known:
            org = True                  # a watched organisation: no areas of its own
        keep |= (known or set()) - NOT_COURT_AREAS
    if _alone([t for t in terms or [] if str(t).lower() not in WEAK and str(t).lower() not in drop]):
        return []
    if not keep and org:
        # A party such as The Christian Institute (the Named Person case) keeps
        # the ruling on our ground; its areas stay as stored, less the ones
        # that are never a court subject.
        return sorted(set(areas or []) - NOT_COURT_AREAS)
    return sorted(keep & set(areas or [])) if areas else sorted(keep)


def regate_held(conn, prefix, tax, wl, drop=()):
    """Narrow the rows of uk_court_rulings under `prefix` ('nit:', 'tra:') by
    their stored terms (regate_terms with `drop`). Returns (rows on our
    ground before, rows taken off). The row stays; only areas and terms change."""
    import json
    rows = conn.execute("SELECT key, areas, matched_terms FROM uk_court_rulings WHERE key LIKE ? "
                        "AND areas IS NOT NULL AND areas NOT IN ('', '[]')", (prefix + "%",)).fetchall()
    off = 0
    dropped = {d.lower() for d in drop}
    for key, areas_raw, terms_raw in rows:
        areas, terms = json.loads(areas_raw or "[]"), json.loads(terms_raw or "[]")
        new = regate_terms(terms, areas, tax, wl, drop)
        kept = [t for t in terms if str(t).lower() not in WEAK and str(t).lower() not in dropped]
        if new == sorted(areas) and kept == terms:
            continue
        off += 0 if new else 1
        conn.execute("UPDATE uk_court_rulings SET areas=?, matched_terms=?, tier=CASE WHEN ?='[]' THEN NULL ELSE tier END, "
                     "excerpt=CASE WHEN ?='[]' THEN NULL ELSE excerpt END WHERE key=?",
                     (json.dumps(new), json.dumps(kept if new else []), json.dumps(new), json.dumps(new), key))
    return len(rows), off
