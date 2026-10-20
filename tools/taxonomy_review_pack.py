"""Review packs: one short document per country for a campaigner to check our words.

    python3 tools/taxonomy_review_pack.py                  # every country, from the store
    python3 tools/taxonomy_review_pack.py --cc pl --cc hu  # some countries
    python3 tools/taxonomy_review_pack.py --db /tmp/copy.db --out /tmp/packs

Chris, 20 October 2026. Most of the non-English vocabularies
(docs/keyword-taxonomy-<lang>.md: de, es, fr, it, nl, pl, pt, hr, hu, sk, qc,
atch, ca) carry a status line that says the same thing: "approved as drafted
... not yet read by a native reader". The English list that Ireland,
Australia and the United States use was written for Westminster. Nobody who
campaigns in those countries has read the words that decide what their
edition shows. A taxonomy master is not a document a campaigner can read:
it is a semicolon list of stems, brackets and dated measurement notes.

So this writes, per country, docs/taxonomy-review/<cc>.md: plain language,
for a country lead who is not technical.

  * each issue area's words in the country's language(s), sure signs
    (tier 1) and maybe signs (tier 2) apart, each with an English meaning;
  * what each word actually found in that country's parliament: how many
    stored items it tagged, and the five most recent (title, date, link);
  * the words that found most, and those that found nothing;
  * specific questions: the busy words that may be pulling in noise, the
    sure-sign words that never fired, the areas where we found nothing at all.

WHAT IT READS. Only the store and the masters; no network, no model.

  * The words: the masters through tools/generate_taxonomy.py's own parser,
    with addenda merged as the generator merges them (atch = German plus
    Austria and Switzerland, fr = Quebec French plus France, Belgium and
    Switzerland), and a term tagged [only: ...] shown only to its countries,
    as the loader keeps it (src/filter.load_taxonomy). Guards and vetoes are
    explained in words ("only when the text also says ...").
  * The meanings: docs/taxonomy-review/glosses/<lang>.tsv, `term<TAB>meaning`,
    keyed by the term as the master writes it. Drafted by Claude on
    20 October 2026 for this purpose, unchecked: the pack says so, and the
    reviewer is asked to correct them too. A term without one shows "?".
  * The examples: every store table that carries `matched_terms`, assigned
    to a country by its prefix (TABLE_COUNTRY; a table with a `cc` column by
    the row's own), Quebec from the provincial tables' rows with prov 'qc'.
    A row counts for a word when the word is in its matched_terms; the title,
    date and link are the first of the columns TITLE_COLS, DATE_COLS and
    URL_COLS the table has. Area 11 (migration) is left out, as it is hidden
    in every edition.

WHAT IT DOES NOT DO. It changes no taxonomy. A reviewer's answers come back
to Chris, and a change goes into the master the usual way: an edit, a
measurement against the store, a dated note, a version bump.

Regenerate after a taxonomy change or a few weeks of collection; each pack
names the store it was made from.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import generate_taxonomy as gen  # noqa: E402

OUT = os.path.join(ROOT, "docs", "taxonomy-review")
GLOSSES = os.path.join(OUT, "glosses")
DB = os.path.join(ROOT, "data", "parl-monitor.db")
SIDECAR = os.path.join(ROOT, "data", "parl-monitor.db.json")
EXAMPLES = 5
HIDDEN_AREAS = {"11_migration"}

# cc -> (name, [taxonomy languages]); the order is the order of the index.
PACKS = {
    "de": ("Germany", ["de"]),
    "at": ("Austria", ["atch"]),
    "ch": ("Switzerland", ["atch", "fr", "it"]),
    "fr": ("France", ["fr"]),
    "be": ("Belgium", ["nl", "fr"]),
    "qc": ("Quebec", ["qc"]),
    "it": ("Italy", ["it"]),
    "nl": ("Netherlands", ["nl"]),
    "pl": ("Poland", ["pl"]),
    "pt": ("Portugal", ["pt"]),
    "br": ("Brazil", ["pt"]),
    "hr": ("Croatia", ["hr"]),
    "hu": ("Hungary", ["hu"]),
    "sk": ("Slovakia", ["sk"]),
    "es": ("Spain", ["es", "ca"]),
    "mx": ("Mexico", ["es"]),
    "ar": ("Argentina", ["es"]),
    "cl": ("Chile", ["es"]),
    "co": ("Colombia", ["es"]),
    "pe": ("Peru", ["es"]),
    "bo": ("Bolivia", ["es"]),
    "ec": ("Ecuador", ["es"]),
    "gt": ("Guatemala", ["es"]),
    "hn": ("Honduras", ["es"]),
    "sv": ("El Salvador", ["es"]),
    "do": ("Dominican Republic", ["es"]),
    "pa": ("Panama", ["es"]),
    "uy": ("Uruguay", ["es"]),
    "ve": ("Venezuela", ["es"]),
    "ie": ("Ireland", ["en"]),
    "au": ("Australia", ["en"]),
    "us": ("United States", ["en"]),
}

LANG_NAMES = {"de": "German", "atch": "German (with Austrian and Swiss additions)",
              "fr": "French (with France, Belgium and Swiss additions)", "qc": "Quebec French",
              "it": "Italian", "nl": "Dutch", "pl": "Polish", "pt": "Portuguese", "hr": "Croatian",
              "hu": "Hungarian", "sk": "Slovak", "es": "Spanish", "ca": "Catalan and Valencian",
              "en": "English"}

# A table prefix that is not the country code itself.
TABLE_COUNTRY = {"arp": "ar", "atl": "at", "aus": "au", "ber": "be", "brs": "br", "esr": "es",
                 "mxs": "mx", "plr": "pl", "uss": "us"}
# Tables whose rows name their own country (a `cc` column).
CC_TABLES = ("country_agenda", "country_petitions", "gov_docs", "regional_agenda", "pq_answers",
             "sec_leg")
TITLE_COLS = ("title", "titel", "titulo", "title_en", "title_fr", "title_nl", "title_de", "title_it",
              "ementa", "objeto", "onderwerp", "subject", "heading", "heading_nl", "heading_fr",
              "debate_title", "label", "name", "question", "description", "theme", "proposal",
              "resumen", "extracto", "leyenda", "prayer", "descriptor_fr", "excerpt", "text", "body")
DATE_COLS = ("date", "datum", "voted_at", "presented", "presentada", "deposited", "submission_date",
             "gestart", "fecha", "event_date", "date_tabled", "introduced", "dated",
             "last_stage_date", "latest_stage_date", "latest_event_at", "latest_action_at", "last_act_at",
             "latest_phase_at", "change_date", "introduced_at", "first_date", "filed_at",
             "publication_date", "opened", "created_at", "public_updated_at",
             "first_seen")           # last: when the monitor first stored it, said so in the pack
URL_COLS = ("url", "page_url", "source_url", "text_url", "dip_link", "link", "pdf_url")


# -- the words --------------------------------------------------------------------

def _bare(term):
    return term[1:-1] if len(term) > 1 and term.startswith('"') and term.endswith('"') else term


def master_areas(lang):
    """{area key: {'name', 'tier1': [raw terms], 'tier2': [...]}} as the generator builds it."""
    path = gen.MASTERS[lang][0]
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    parsed = gen.parse_master(text)
    base = gen._base_of(text)
    if base:
        with open(gen.MASTERS[base][0], encoding="utf-8") as fh:
            parsed = gen._merge_addendum(gen.parse_master(fh.read()), parsed)
    return parsed[1]


def master_status(lang):
    """The master's own header line: version, date and review status."""
    with open(gen.MASTERS[lang][0], encoding="utf-8") as fh:
        for line in fh.read().splitlines()[:6]:
            if line.startswith("**Version"):
                return line.strip("* ").replace("**", "")
    return ""


def load_glosses(lang, gloss_dir=None):
    path = os.path.join(gloss_dir or GLOSSES, lang + ".tsv")
    out = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                parts = line.rstrip("\n").split("\t")
                if len(parts) == 2 and parts[1].strip():
                    out[parts[0]] = parts[1].strip()
    return out


def gloss_for(term, langs, glosses):
    for lang in langs:
        for key in (term, '"{0}"'.format(term)):
            g = glosses.get(lang, {}).get(key)
            if g:
                return g
    return None


def country_words(cc, langs, gloss_dir=None):
    """[(area key, area name, [word dicts])] for one country, area 11 left out.
    A word: {term (as stored), shown, tier, lang, with, without, gloss}."""
    glosses = {}
    for lang in langs:
        glosses[lang] = load_glosses(lang, gloss_dir)
        base = gen._base_of(open(gen.MASTERS[lang][0], encoding="utf-8").read()) if lang != "en" else None
        if base:
            glosses[lang].update({k: v for k, v in load_glosses(base, gloss_dir).items()
                                  if k not in glosses[lang]})
    areas = {}
    names = {}
    for lang in langs:
        for key, spec in master_areas(lang).items():
            if key in HIDDEN_AREAS:
                continue
            names.setdefault(key, spec.get("name") or _area_label(key))
            seen = {w["term"] for w in areas.get(key, [])}
            for tier in (1, 2):
                for raw in spec["tier%d" % tier]:
                    bare, with_, without, only = gen._split_tagged(raw)
                    if only and cc not in only:
                        continue
                    term = _bare(bare)
                    if term in seen:
                        continue
                    seen.add(term)
                    areas.setdefault(key, []).append({
                        "term": term, "shown": bare, "tier": tier, "lang": lang,
                        "with": [_bare(g) for g in with_], "without": [_bare(v) for v in without],
                        "gloss": None if lang == "en" else gloss_for(bare, [lang], glosses)})
    order = sorted(areas, key=lambda k: int(k.split("_")[0]))
    return [(k, names[k], areas[k]) for k in order]


def _area_label(key):
    return key.split("_", 1)[1].replace("_", " ").capitalize()


# -- the examples -----------------------------------------------------------------

def table_country(table):
    prefix = table.split("_", 1)[0]
    return TABLE_COUNTRY.get(prefix, prefix)


def _first(cols, wanted):
    return next((c for c in wanted if c in cols), None)


def store_rows(conn, ccs):
    """{cc: [(table, title, date, url, [terms])]} for every stored row with
    matched_terms in the countries asked for."""
    want = set(ccs)
    out = {cc: [] for cc in ccs}
    tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")]
    for table in tables:
        cols = [r[1] for r in conn.execute('PRAGMA table_info("{0}")'.format(table))]
        if "matched_terms" not in cols:
            continue
        if table in CC_TABLES and "cc" in cols:
            cc_expr = "cc"
        elif table.startswith("prov_") and "prov" in cols:
            if "qc" not in want:
                continue
            cc_expr = "CASE WHEN prov='qc' THEN 'qc' END"
        elif table_country(table) in want and table not in CC_TABLES and not table.startswith("prov_"):
            cc_expr = "'{0}'".format(table_country(table))
        else:
            continue
        title_c, date_c, url_c = _first(cols, TITLE_COLS), _first(cols, DATE_COLS), _first(cols, URL_COLS)
        if not url_c:
            url_c = next((c for c in cols if c.endswith("url") or c.endswith("link")), None)
        sel = ", ".join([cc_expr, "matched_terms"] + [
            "substr({0}, 1, 300)".format(c) if c else "NULL" for c in (title_c, date_c, url_c)])
        for cc, terms, title, date, url in conn.execute(
                'SELECT {0} FROM "{1}" WHERE matched_terms IS NOT NULL AND matched_terms NOT IN '
                "('', '[]')".format(sel, table)):
            if cc not in want:
                continue
            try:
                terms = json.loads(terms)
            except (TypeError, ValueError):
                continue
            if not isinstance(terms, list) or not terms:
                continue
            out[cc].append((table, _clean_title(title), (date or "")[:10], url or "", terms,
                            date_c == "first_seen"))
    return out


def _clean_title(title):
    t = " ".join(str(title or "").split())
    return t if len(t) <= 140 else t[:137].rstrip() + "..."


def word_hits(words, rows):
    """{term: [row, ...]} newest first, over the country's rows."""
    terms = {w["term"] for _k, _n, ws in words for w in ws}
    hits = {t: [] for t in terms}
    for row in rows:
        for t in row[4]:
            if t in hits:
                hits[t].append(row)
    for t in hits:
        hits[t].sort(key=lambda r: r[2] or "", reverse=True)
    return hits


# -- the document -----------------------------------------------------------------

def _md(text):
    return str(text).replace("|", "/").replace("\n", " ")


def _when(date):
    try:
        d = datetime.date.fromisoformat(date[:10])
    except (TypeError, ValueError):
        return "date not stored"
    return "{0} {1}".format(d.day, d.strftime("%B %Y"))


def _how(w):
    bits = []
    if w["with"]:
        bits.append("only when the text also says " + " or ".join('"{0}"'.format(g) for g in w["with"][:6])
                    + (" (and others)" if len(w["with"]) > 6 else ""))
    if w["without"]:
        bits.append("not when the text says " + " or ".join('"{0}"'.format(v) for v in w["without"][:6])
                    + (" (and others)" if len(w["without"]) > 6 else ""))
    if "*" in w["shown"]:
        bits.insert(0, "* = any ending")
    return "; ".join(bits)


def render(cc, name, langs, words, hits, store_sha, today, nrows):
    total = sum(len(ws) for _k, _n, ws in words)
    found = sorted(((len(hits[w["term"]]), w, area) for _k, area, ws in words for w in ws
                    if hits[w["term"]]), key=lambda x: (-x[0], x[1]["term"]))
    english = langs == ["en"]
    out = []
    a = out.append
    a("# Our words for {0}: a review pack".format(name))
    a("")
    a("*Made {0} from the monitor's store (sha {1}) by tools/taxonomy_review_pack.py. "
      "It changes nothing by itself.*".format(_when(today), store_sha[:12]))
    a("")
    a("## What this is, and what we would like from you")
    a("")
    a("The parliamentary monitor reads what {0}'s parliament publishes (bills, votes, questions, "
      "debates) and keeps only the items that use certain words. Those words decide what you see "
      "in the weekly edition. They were drafted {1}, and nobody who campaigns in {0} has checked "
      "them yet. You know how these subjects are talked about there; we do not.".format(
          name, "for Westminster and reused here" if english else "from documents, not by a native speaker"))
    a("")
    a("For each issue below you will find our words, what each one found in {0}'s parliament, "
      "and a few questions. Please answer whatever you can, in your own words, in a reply or a "
      "comment on this document. Three things help most:".format(name))
    a("")
    a("1. **Words we are missing**: how would a bill, a vote or a speech on this subject be "
      "worded in {0}? Names of laws, court rulings, campaigns, organisations.".format(name))
    a("2. **Words that pull in the wrong things**: look at the examples. If an item is not "
      "really about the issue, tell us which word brought it in and what gives it away.")
    a("3. **Words that are wrong or old-fashioned**: spellings, legal terms nobody uses, "
      "{0}.".format("terms that mean something else in {0}".format(name) if english
                    else "meanings we got wrong (the English meanings were drafted by machine, "
                         "unchecked)"))
    a("")
    a("**How to read the tables.** A *sure sign* word puts an item in the edition on its own. "
      "A *maybe* word sends it to a second check that decides whether it is really ours. A word "
      "ending in * catches every word that starts that way (abort* finds abortion and abortive). "
      "Some words only count in certain company, or are switched off by it; the table says so.")
    a("")
    a("## In numbers")
    a("")
    t1 = sum(1 for _k, _n, ws in words for w in ws if w["tier"] == 1)
    a("- Words: {0} ({1} sure sign, {2} maybe), in {3}.".format(
        total, t1, total - t1, " and ".join(LANG_NAMES.get(lang, lang) for lang in langs)))
    a("- Items in the store tagged with at least one of them: {0}.".format(nrows))
    a("- Words that found anything: {0} of {1}. The rest have found nothing yet.".format(len(found), total))
    for lang in langs:
        status = master_status(lang)
        if status:
            a("- The {0} list: {1}".format(LANG_NAMES.get(lang, lang), status))
    a("")
    if found:
        a("**The busiest words** (the ones most likely to bring in noise):")
        a("")
        for n, w, key in found[:10]:
            a("- {0}{1}: {2} item(s), {3}".format(_word(w), _gloss(w), n, key.lower()))
        a("")
        least = [x for x in found if x[0] <= 2]
        if least:
            a("**Words that found only one or two items**: {0}.".format(
                "; ".join("{0} ({1})".format(_word(w), n) for n, w, _k in sorted(least, key=lambda x: x[1]["term"])[:40])
                + ("; and {0} more".format(len(least) - 40) if len(least) > 40 else "")))
            a("")
    a("## Issue by issue")
    a("")
    for key, area_name, ws in words:
        a("### {0}".format(area_name))
        a("")
        n_area = len({id(r) for w in ws for r in hits[w["term"]]})
        a("{0} item(s) found by these words.".format(n_area))
        a("")
        live = [w for w in ws if hits[w["term"]]]
        if live:
            cols = ["Word", "Meaning", "Kind", "Found", "How it matches"] if not english else \
                ["Word", "Kind", "Found", "How it matches"]
            a("| " + " | ".join(cols) + " |")
            a("|" + "---|" * len(cols))
            for w in sorted(live, key=lambda w: (w["tier"], -len(hits[w["term"]]), w["term"].lower())):
                cells = [_md(w["shown"])] + ([] if english else [_md(w["gloss"] or "?")]) + [
                    "sure sign" if w["tier"] == 1 else "maybe", str(len(hits[w["term"]])), _md(_how(w))]
                a("| " + " | ".join(cells) + " |")
            a("")
        for tier, label in ((1, "Sure-sign words"), (2, "Maybe words")):
            quiet = sorted((w for w in ws if w["tier"] == tier and not hits[w["term"]]),
                           key=lambda w: w["term"].lower())
            if quiet:
                a("**{0} that have found nothing yet** ({1}): {2}.".format(
                    label, len(quiet), "; ".join(_md(_word(w) + _gloss(w)) for w in quiet)))
                a("")
        busy = [w for w in sorted(ws, key=lambda w: -len(hits[w["term"]])) if hits[w["term"]]]
        if busy:
            a("**What the words found** (the {0} most recent for each):".format(EXAMPLES))
            a("")
            for w in busy:
                a("- {0}{1}, {2} item(s):".format(_word(w), _gloss(w), len(hits[w["term"]])))
                for row in examples(hits[w["term"]]):
                    title = row[1] or "(no title stored)"
                    link = "[{0}]({1})".format(_md(title), row[3]) if row[3].startswith("http") else _md(title)
                    when = _when(row[2])
                    a("  - {0}, {1}{2}".format(link, "first seen by the monitor " if row[5] and row[2] else "",
                                               when))
            a("")
        a("**Questions for you**")
        a("")
        for q in questions(name, area_name, ws, hits):
            a("- " + q)
        a("")
    a("## Anything else")
    a("")
    a("- Is there a subject {0} campaigns on that none of these issues covers?".format(name))
    a("- Are there bills or votes from the last year that you expected to see in the edition "
      "and did not? Their names or links are the best evidence we can get.")
    a("")
    return "\n".join(out)


def examples(rows, n=EXAMPLES):
    """The n most recent rows with distinct titles: a bill's five divisions
    on one day are one example, not five."""
    out, seen = [], set()
    for row in rows:
        key = (row[1] or "").casefold()
        if key in seen:
            continue
        seen.add(key)
        out.append(row)
        if len(out) == n:
            break
    return out


def _word(w):
    return '"{0}"'.format(w["shown"].strip('"'))


def _gloss(w):
    return " ({0})".format(w["gloss"]) if w.get("gloss") else ""


def questions(name, area_name, ws, hits):
    qs = []
    found = [w for w in ws if hits[w["term"]]]
    if not found:
        qs.append("None of these words found anything in {0}'s parliament. Was there really "
                  "nothing on {1}, or is it said differently there? What words would a bill or "
                  "debate on it use?".format(name, area_name.lower()))
    else:
        qs.append("What words for {0} are missing here? Think of how the press, a bill title "
                  "or a minister would put it in {1}.".format(area_name.lower(), name))
    busy = sorted(found, key=lambda w: -len(hits[w["term"]]))[:3]
    busy = [w for w in busy if len(hits[w["term"]]) >= 5]
    if busy:
        qs.append("These words found the most: {0}. Looking at their examples above, are they "
                  "really about {1}? If some are not, what word or context gives them away?".format(
                      ", ".join("{0} ({1})".format(_word(w), len(hits[w["term"]])) for w in busy),
                      area_name.lower()))
    silent = [w for w in ws if w["tier"] == 1 and not hits[w["term"]]]
    if silent:
        qs.append("The {0} sure-sign word(s) listed above as finding nothing yet: are they the words "
                  "people in {1} actually use, and spelt the way parliament spells them?{2}".format(
                      len(silent), name, " Many name British laws and bodies: what are {0}'s own?".format(name)
                      if all(w["lang"] == "en" for w in ws) else ""))
    maybes = [w for w in found if w["tier"] == 2 and len(hits[w["term"]]) >= 3]
    if maybes:
        qs.append("Should any of these maybe words be a sure sign (always ours) in {0}: {1}?".format(
            name, ", ".join(_word(w) for w in maybes[:8])))
    return qs


# -- the run ----------------------------------------------------------------------

def store_sha(sidecar=SIDECAR, db_path=None):
    pulled = os.path.join(os.path.dirname(db_path or DB), "parl-monitor.db.pulled")
    if os.path.exists(pulled):
        lines = [x.strip() for x in open(pulled, encoding="utf-8") if x.strip()]
        if lines:
            return lines[-1]
    try:
        with open(sidecar, encoding="utf-8") as fh:
            return json.load(fh).get("sha256") or "unknown"
    except (OSError, ValueError):
        return "unknown"


def index(packs, made, sha):
    out = ["# Taxonomy review packs", "",
           "One document per country for its campaign lead to check the words the monitor "
           "uses (tools/taxonomy_review_pack.py; made {0} from store sha {1}). Send each lead "
           "their own; their answers come back to Chris, and any change goes into the master "
           "list (docs/keyword-taxonomy*.md) the usual way, measured.".format(made, sha[:12]), "",
           "| Country | Words | Found anything | Items tagged |", "|---|---|---|---|"]
    for cc, name, total, found, nrows in packs:
        out.append("| [{0}]({1}.md) | {2} | {3} | {4} |".format(name, cc, total, found, nrows))
    out += ["", "The English meanings in glosses/ were drafted by Claude on 20 October 2026 "
            "and are unchecked; reviewers are asked to correct them.", ""]
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=DB)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--cc", action="append", help="only this country (repeatable)")
    ap.add_argument("--date", default=datetime.date.today().isoformat())
    args = ap.parse_args(argv)
    ccs = [c.lower() for c in (args.cc or PACKS)]
    bad = [c for c in ccs if c not in PACKS]
    if bad:
        ap.error("no pack for {0}; known: {1}".format(", ".join(bad), ", ".join(PACKS)))
    if not os.path.exists(args.db):
        print("no store at {0}: run python3 tools/db_state.py --pull first".format(args.db))
        return 1
    conn = sqlite3.connect("file:{0}?mode=ro".format(args.db), uri=True)
    rows = store_rows(conn, ccs)
    conn.close()
    sha = store_sha(db_path=args.db)
    os.makedirs(args.out, exist_ok=True)
    made = []
    for cc in ccs:
        name, langs = PACKS[cc]
        words = country_words(cc, langs)
        hits = word_hits(words, rows[cc])
        ours = [r for r in rows[cc] if any(t in hits for t in r[4])]
        text = render(cc, name, langs, words, hits, sha, args.date, len(ours))
        with open(os.path.join(args.out, cc + ".md"), "w", encoding="utf-8") as fh:
            fh.write(text)
        total = sum(len(ws) for _k, _n, ws in words)
        found = sum(1 for _k, _n, ws in words for w in ws if hits[w["term"]])
        made.append((cc, name, total, found, len(ours)))
        print("{0}: {1} words, {2} found something, {3} items tagged -> {4}.md".format(
            name, total, found, len(ours), cc))
    if not args.cc:
        with open(os.path.join(args.out, "index.md"), "w", encoding="utf-8") as fh:
            fh.write(index(made, _when(args.date), sha))
    return 0


if __name__ == "__main__":
    sys.exit(main())
