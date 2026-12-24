"""Constitutional courts for the new country editions (X8, approved 10 October
2026; docs/country-decisions-2026-10-10.md). Shared by tools/co_courts.py,
tools/ec_courts.py, tools/pe_courts.py and tools/pt_courts.py.

WHY. On our ground several of these courts move first and the chamber
follows: Colombia's Corte Constitucional decriminalised abortion to 24 weeks
(C-055 of 2022) and then exhorted Congress to legislate; Ecuador's widened
abortion for rape (34-19-IN/21) and opened civil marriage (11-18-CN/19);
Portugal's Tribunal Constitucional struck the euthanasia decree twice before
it became law. The parliamentary monitors watched only the chamber.

ONE TABLE PER COUNTRY, ONE SHAPE. `<cc>_rulings` (co, ec, pe, pt), created
by each country's store module (src/<cc>_store.py calls schema() below), so
the separation guarantee holds: only tools/<cc>_courts.py writes it. The
shape is shared so the Latam monitor and the Portuguese edition read all of
them one way:

    ruling_key   the court's own number, never a title: 'C-055/22',
                 'ec:92-22-IN/26', 'pe:<press-note slug>', '2023/5'
    court        the court's name, as it calls itself
    kind         'ruling'       a decision (judgment, acórdão, sentencia)
                 'exhortation'  a judgment's order to the legislature
                 'hearing'      a case heard or listed, not yet decided
                 'challenge'    a constitutional challenge filed, not yet decided (Colombia, 13 Dec 2026)
                 'press'        a court press note that reports none of these
    case_no      the case number as printed ('34-19-IN', 'Proc. 1030/26')
    date         ISO date of the decision (or of the note, for press/hearing)
    title        the court's own words: headline, ruling's name, or the
                 exhortation's opening; verbatim, Spanish or Portuguese
    summary      the text that was CLASSIFIED (see below), first 4,000 chars
    decision     the operative words, short, verbatim, where the source has them
    url          the ruling or note
    areas, matched_terms, tier   from src/filter.py over title + summary,
                 with the country's taxonomy (taxonomy-es for co/ec/pe,
                 taxonomy-pt for pt)

WHAT IS CLASSIFIED: THE COURT'S SUMMARY, NOT THE JUDGMENT. A judgment cites
every precedent it leans on, so its full text drags in areas it does not
decide (the Canadian lesson, tools/ca_courts.py). Each tool classifies the
narrowest text that says what was decided: Colombia's exhortation order,
Ecuador's plain-language "Novedad jurisprudencial", Peru's press note,
Portugal's opening report and its dispositivo.

CONTEXT ONLY. A ruling never places a member and never enters a 5CA. No
verdict is drawn here; the edition prints the court's own words.

THE OTHER EDITIONS (parity package 6, 21 October 2026). The UK-parity audit
found courts in Canada, the US, Germany and the EU (their own tables) and in
Portugal and the Latam monitor (this shape), and nothing for sixteen other
editions. Those are now collected by ONE tool, tools/country_courts.py <cc>,
with one reader per country in src/court_sources/<cc>.py (the
src/gov_doc_sources pattern): each reader turns its court's official open
data or listing into rows of this shape, and the tool classifies, stores
and records gaps. Same table shape, `<cc>_rulings`, still created by the
country's store module and written only by that tool for that country. What
each reader reads, and which courts had no legitimate source, is in
src/court_sources/__init__.py.

TAXONOMIES. co, ec, pe and pt keep the single list they always had
(load_taxonomy returns one compiled taxonomy). Every other country is
classified with its edition adapter's list (src/petitions.taxonomies: two
for Belgium and Switzerland, the English list for Ireland and Australia),
and classify() takes the union over the list, as the petitions and gov docs
layers do.

Read and write helpers only; no network here.
"""

from __future__ import annotations

import datetime
import html as htmllib
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(ROOT, "config")
SUMMARY_CHARS = 4000
KINDS = ("ruling", "exhortation", "hearing", "press")
# Kinds an edition shows. A press note that reports no decision or hearing
# (a magistrate's lecture, a book fair) is stored for the record and never
# shown, whatever its words match.
SHOWN = ("ruling", "exhortation", "hearing", "challenge")
# How long after a decision a late-published ruling still counts as news:
# Colombia's exhortations file and Portugal's site list rulings weeks after
# the date they carry.
LATE_DAYS = 120


def schema(cc):
    """The CREATE statements for `<cc>_rulings`, for a store's SCHEMA."""
    t = "{0}_rulings".format(cc)
    return (
        """CREATE TABLE IF NOT EXISTS {0} (
            ruling_key    TEXT PRIMARY KEY,
            court         TEXT NOT NULL,
            kind          TEXT NOT NULL,      -- ruling / exhortation / hearing / press
            case_no       TEXT,
            date          TEXT,               -- ISO date of the decision or note
            title         TEXT,               -- the court's own words, verbatim
            summary       TEXT,               -- the text classified, first 4,000 characters
            decision      TEXT,               -- the operative words, short, verbatim
            formation     TEXT,               -- Plenário, Sala, Secção, as printed
            url           TEXT,
            source        TEXT,               -- which feed wrote the row
            areas         TEXT,               -- JSON list
            matched_terms TEXT,               -- JSON list
            tier          INTEGER,
            first_seen    TEXT,
            last_seen     TEXT
        )""".format(t),
        "CREATE INDEX IF NOT EXISTS {0}_date ON {0} (date)".format(t),
    )


def table(cc):
    return "{0}_rulings".format(cc)


# --- text helpers ------------------------------------------------------------------

def flat(fragment):
    """HTML (or a WordPress Divi body) to one line of plain text."""
    text = re.sub(r"\[/?et_pb[^\]]*\]", " ", fragment or "")
    text = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", text, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = htmllib.unescape(text).replace("\xa0", " ")
    return re.sub(r"\s+", " ", text).strip()


def clip(text, n=SUMMARY_CHARS):
    text = (text or "").strip()
    return text if len(text) <= n else text[:n].rstrip()


# --- classification -----------------------------------------------------------------

# The four countries built first (X8) classify with one list each.
SINGLE = ("co", "ec", "pe", "pt")


def load_taxonomy(cc, path=None):
    """The country's taxonomy: taxonomy-pt for Portugal, taxonomy-es for
    Colombia, Ecuador and Peru, with the country's own [only:] terms kept;
    None when the file is missing (the row is stored unclassified, never
    dropped). Any other country with an edition adapter (parity package 6):
    the LIST of the adapter's taxonomies, which classify() unions; an empty
    list stores the row unclassified. A country with no adapter (the Latam
    monitor's others) keeps taxonomy-es."""
    from src import filter as filt
    if path is None and cc not in SINGLE:
        from src import agenda, petitions
        country = petitions._adapter(cc)
        if country is not None:
            return list(agenda.taxonomies(country))
        # A Latam country with no edition of its own (Bolivia, Uruguay ...):
        # taxonomy-es, as before.
    path = path or os.path.join(CONFIG, "taxonomy-pt.yaml" if cc == "pt" else "taxonomy-es.yaml")
    if not os.path.exists(path):
        return None
    return filt.load_taxonomy(path, country=cc)


def empty_watchlist():
    from src import filter as filt
    return filt.Watchlist(entities=[], bill_titles=[], act_shorts=[])


# Court prose uses some of our terms in a legal sense. Measured on Ecuador's
# 555 summaries of 2024-2026 (10 October 2026): "causales" (meant for the
# abortion "causales") matched fourteen rulings on grounds for annulling an
# arbitral award, for a cassation appeal or for dismissal, and none on
# abortion. That guard lived here as a court-side mask until the taxonomy
# carried it: since taxonomy-es v0.2 (10 October 2026) "causales" needs
# abortion, pregnancy, gestation or unborn company in the term list itself,
# for every Spanish-language collector, so no court-side mask is needed.


# Venezuela's Sala Constitucional hears claims that a right was violated, and
# its courts are named for children: "violación" (meant for rape) and the
# Tribunal de Protección de Niños, Niñas y Adolescentes say nothing of the
# case, nor does a party's own nationality ("de nacionalidad argentina"). Hidden from the classifier only; the stored text keeps them.
MASKS = {"ve": re.compile(
    r"(?:de\s+)?nacionalidad\s+(?!venezolana\s+por)\w+[ao]s?\b|"
    r"violaci[oó]n(?!\s+(?:sexual|agravada|a\s+(?:una?\s+)?(?:ni[ñn]|menor|mujer)))|"
    r"(?:(?:Tribunal|Juzgado|Juez|Jueza|Corte|Circuito|Sala|Fiscal[ií]a?|Circunscripci[oó]n|Defensor[ií]?a?)\b[^.;:]{0,90}?)"
    r"Protecci[oó]n (?:de(?:l)?|al?) Ni[ñn]o?s?,? ?(?:Ni[ñn]as)?,? ?(?:y|e)? ?(?:del )?Adolescentes?", re.I)}
# Guatemala's Corte de Constitucionalidad (tools/gt_cc_gacetas.py, 22 December
# 2026): most of its amparos are against criminal judgments, and the courts
# below are named for violence against women ("Sala ... de Delitos de
# Femicidio y Otras Formas de Violencia contra la Mujer y Violencia Sexual"),
# which says nothing of the case; nor does a rape conviction under review.
# Measured on Gaceta 160 (797 decisions): 27 of 43 matches were court names.
MASKS["gt"] = re.compile(
    r"(?:(?:Juzgado|Tribunal|Sala|Fiscal[ií]a|Juez|Jueza|Cámara)\b[^.;:]{0,160}?)?"
    r"(?:Delitos?\s+de\s+)?Femicidio\s+y\s+(?:otras\s+)?Formas\s+de\s+Violencia\s+contra\s+la\s+Mujer"
    r"(?:\s*,?\s*(?:y\s+)?Violencia\s+Sexual)?(?:\s*,?\s*(?:Explotaci[oó]n\s+y\s+)?Trata\s+de\s+Personas)?|"
    r"delitos?\s+de\s+violaci[oó]n", re.I)


def _masked(cc, text):
    return MASKS[cc].sub(" ", text) if text and cc in MASKS else text


# Terms a court ruling cannot rest on, per country (24 December 2026, Ireland:
# the 81 Irish Legal News and BAILII rulings held on our ground after the
# archive backfill, read by hand). Ireland's courts write in English, so the
# UK courts' list (src/court_gate.WEAK) applies, plus what the Irish matches
# showed: a will's or a ward's mental capacity, a cohabitant's civil
# partnership claim, child abuse image prosecutions and extraditions, a
# sentencing appeal's social media or sex education, a smack, an IVF
# negligence claim, a hospice's CCTV, the media regulator as a party, and the
# immigration words of asylum and deportation cases. A ruling with any other
# matched term keeps its areas from those terms.
IE_WEAK = (
    "mental capacity", "civil partnership*", "pornograph*", "anorexia", "hospice", "sex education",
    "changing room*", "social media", "contracepti*", "Down syndrome", "chaplain*", "ePrivacy",
    "Coimisiún na Meán", "sex work*", "smacking", "IVF", "fertility treatment", "asylum",
    "asylum seeker*", "refugee*", "deportation*", "immigration", "citizenship", "migration",
)


def _weak_terms(cc):
    if cc != "ie":
        return None
    from src import court_gate
    return court_gate.WEAK | {t.lower() for t in IE_WEAK}


def narrow(cc, tax, areas, terms, tier):
    """(areas, terms, tier) without the terms a ruling of `cc` cannot rest on;
    unchanged for a country with no list."""
    weak = _weak_terms(cc)
    if weak is None or not areas:
        return areas, terms, tier
    from src import court_gate
    by_term = {}
    for one in (tax if isinstance(tax, (list, tuple)) else [tax]):
        for term, got in court_gate._term_areas(one, empty_watchlist()).items():
            by_term.setdefault(term, set()).update(got)
    kept = [t for t in terms if str(t).lower() not in weak]
    left = set()
    for t in kept:
        left |= by_term.get(str(t).lower(), set())
    left &= set(areas)
    if not left:
        return [], [], None
    return sorted(left), kept, tier


def classify(tax, title, *texts):
    """(areas, matched_terms, tier) for a ruling: the taxonomy over its title
    and the classified text. Accents fold in src/filter.py (X3)."""
    if tax is None:
        return [], [], None
    from src import filter as filt
    fields = [title or ""] + [t for t in texts if t]
    if not isinstance(tax, (list, tuple)):
        res = filt.filter_item(tax, empty_watchlist(), *fields)
        return sorted(set(res.issue_areas or [])), list(res.matched_terms or []), res.tier
    # Several lists (Belgium's Dutch and French, Switzerland's German and
    # French): the union of what each finds, the strongest tier.
    areas, terms, tiers = set(), [], set()
    for one in tax:
        res = filt.filter_item(one, empty_watchlist(), *fields)
        if res.issue_areas:
            areas.update(res.issue_areas)
            terms += [t for t in res.matched_terms or [] if t not in terms]
            if res.tier:
                tiers.add(res.tier)
    return sorted(areas), terms, (min(tiers) if tiers and areas else None)


# --- store -----------------------------------------------------------------------------

def upsert(conn, cc, row, tax, today):
    """Insert or refresh one ruling. Returns (new, areas). `row` carries the
    table's columns (ruling_key, court, kind, case_no, date, title, summary,
    decision, formation, url, source); classification happens here."""
    areas, terms, tier = narrow(cc, tax, *classify(tax, row.get("title"), _masked(cc, row.get("summary")),
                                                   _masked(cc, row.get("decision"))))
    t = table(cc)
    before = conn.execute("SELECT 1 FROM {0} WHERE ruling_key=?".format(t),
                          (row["ruling_key"],)).fetchone()
    conn.execute(
        "INSERT INTO {0} (ruling_key, court, kind, case_no, date, title, summary, decision, "
        "formation, url, source, areas, matched_terms, tier, first_seen, last_seen) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(ruling_key) DO UPDATE SET "
        "court=excluded.court, kind=excluded.kind, case_no=excluded.case_no, date=excluded.date, "
        "title=excluded.title, summary=COALESCE(excluded.summary, {0}.summary), "
        "decision=COALESCE(excluded.decision, {0}.decision), "
        "formation=COALESCE(excluded.formation, {0}.formation), url=excluded.url, "
        "source=excluded.source, areas=excluded.areas, matched_terms=excluded.matched_terms, "
        "tier=excluded.tier, last_seen=excluded.last_seen".format(t),
        (row["ruling_key"], row["court"], row["kind"], row.get("case_no"), row.get("date"),
         row.get("title"), clip(row.get("summary")) or None, clip(row.get("decision"), 600) or None,
         row.get("formation"), row.get("url"), row.get("source"), json.dumps(areas),
         json.dumps(terms, ensure_ascii=False), tier, today, today))
    return (not before), areas


def reclassify(conn, cc, tax):
    """Re-derive every stored ruling's areas offline (after a taxonomy change)."""
    t = table(cc)
    n = 0
    # A tribunal row (Ireland's employment decisions, tools/ie_wrc.py) is gated
    # by its own reader on the whole decision, which is not stored: kept.
    for key, title, summary, decision in conn.execute(
            "SELECT ruling_key, title, summary, decision FROM {0} WHERE kind <> 'tribunal'".format(t)).fetchall():
        areas, terms, tier = narrow(cc, tax, *classify(tax, title, _masked(cc, summary), _masked(cc, decision)))
        conn.execute("UPDATE {0} SET areas=?, matched_terms=?, tier=? WHERE ruling_key=?".format(t),
                     (json.dumps(areas), json.dumps(terms, ensure_ascii=False), tier, key))
        n += 1
    conn.commit()
    return n


def on_ground(areas_raw, hidden=(11,)):
    try:
        got = json.loads(areas_raw) if isinstance(areas_raw, str) else (areas_raw or [])
    except (TypeError, ValueError):
        return False
    return any(int(a) not in hidden for a in got if str(a).isdigit())


# --- reading, for the editions -------------------------------------------------------

def news_rows(conn, cc, since, until, late_days=LATE_DAYS):
    """Rulings on our ground that are news in the window (since exclusive,
    until inclusive): decided in it, or first seen in it when decided at most
    `late_days` before it (a ruling the court published late). The first run
    of a collector seeds years of rulings with first_seen = that day: rows
    first seen on their SOURCE's first day count only by their own date, so
    switching a court on, or a second source for it (Colombia's list of every
    ruling, 13 December 2026), never floods an edition or the alerts. Shown
    kinds only."""
    import sqlite3
    conn.row_factory = sqlite3.Row
    try:
        floor = (datetime.date.fromisoformat(since) - datetime.timedelta(days=late_days)).isoformat()
    except ValueError:
        floor = since
    try:
        seeds = {r[0]: r[1] or "" for r in conn.execute(
            "SELECT source, MIN(substr(first_seen,1,10)) FROM {0} GROUP BY source".format(table(cc)))}
        got = conn.execute(
            "SELECT * FROM {0} WHERE kind IN ({1}) AND ("
            "(substr(date,1,10) > ? AND substr(date,1,10) <= ?) OR "
            "(substr(first_seen,1,10) > ? AND substr(first_seen,1,10) <= ? "
            " AND substr(date,1,10) > ?)) "
            "ORDER BY date DESC".format(table(cc), ",".join("?" * len(SHOWN))),
            SHOWN + (since, until, since, until, floor)).fetchall()
    except sqlite3.OperationalError:
        return []
    return [r for r in got if on_ground(r["areas"]) and (
        since < (r["date"] or "")[:10] <= until or (r["first_seen"] or "")[:10] != seeds.get(r["source"]))]


def items(conn, cc, since, until):
    """The rulings on our ground in an edition's window as country-edition
    items of kind "ruling" (src/country_edition.SECTIONS: "Constitutional
    court"), in the court's own words: the shape src/editions/pt.py has drawn
    since X8, for every edition that collects its court (parity package 6)."""
    from src import country_edition as ce
    out = []
    for r in news_rows(conn, cc, since, until):
        out.append(ce.item(cc, "ruling", r["ruling_key"], r["date"], r["title"],
                           ce.areas_of(r["areas"]), r["tier"], False, url=r["url"],
                           lines=lines(r), terms=r["matched_terms"],
                           body=r["summary"], takeaway=takeaway(r)))
    return out


def with_rulings(cc, items_fn):
    """An edition adapter's items() with the country's rulings added (parity
    package 6): `items=courts.with_rulings("fr", items)` in its Country."""
    def both(conn, since, until, wl):
        return items_fn(conn, since, until, wl) + items(conn, cc, since, until)
    both.__name__ = getattr(items_fn, "__name__", "items")
    both.__doc__ = items_fn.__doc__
    return both


def section_lines(conn, cc, since, until, heading="Court rulings", limit=15):
    """A markdown section of the rulings on our ground in the window, for an
    edition that renders its own document (Ireland's tools/ie_monitor.py):
    the heading carries the count and the word "court", which
    src/country_home.courts looks for. Area 11 stays hidden (on_ground)."""
    got = news_rows(conn, cc, since, until)
    out = ["## {0} ({1})".format(heading, len(got)), ""]
    if not got:
        return out + ["*No ruling on our ground was published this week.*", ""]
    for r in got[:limit]:
        title = clip(re.sub(r"\s+", " ", r["title"] or r["ruling_key"]), 300)
        link = "[{0}]({1})".format(title, r["url"]) if r["url"] else title
        out.append("- {0} · {1}".format(r["date"] or "undated", link))
        out.append("  {0}".format(takeaway(r)))
        for line in lines(r):
            out.append("  {0}".format(line))
    if len(got) > limit:
        out.append("- *and {0} more in the store ({1}).*".format(len(got) - limit, table(cc)))
    return out + [""]


KIND_WORDS = {"ruling": "Ruling", "exhortation": "Exhortation to the legislature",
              "hearing": "Hearing", "challenge": "Challenge filed with", "press": "Press note"}


def takeaway(r):
    """The English line under a ruling: what it is, where it came from."""
    bits = ["{0} of the {1}".format(KIND_WORDS.get(r["kind"], "Item"), r["court"])]
    if r["case_no"]:
        bits.append("case {0}".format(r["case_no"]))
    if r["formation"]:
        bits.append(r["formation"])
    return ", ".join(bits) + "."


def lines(r):
    """The decision in the court's words, where the source gives it."""
    out = []
    if r["decision"]:
        out.append("Decision as the court words it: \u201c{0}\u201d".format(
            clip(re.sub(r"\s+", " ", r["decision"]), 400)))
    return out
