#!/usr/bin/env python3
"""Belgium's federal Chamber: members, dossiers, plenary sittings, recorded votes.

    python3 tools/be_rollcalls.py                     # the current (56th) legislature
    python3 tools/be_rollcalls.py --dry-run           # parse the latest sitting, store nothing
    python3 tools/be_rollcalls.py --reclassify        # re-apply taxonomy-nl, taxonomy-fr and watchlist-be, offline
    python3 tools/be_rollcalls.py --legislature 52 --reresolve   # tie stored names no member matched
    python3 tools/be_rollcalls.py --db /tmp/be.db --raw-dir /tmp/be-raw   # a scratch run

PHASE 1 (9 October 2026). See docs/belgium-scope.md. No edition reads these
tables yet. Every source is the Chamber's own website, open and keyless:

  * /doc/PCRI/html/56/ip<NNN>x.html -- the Integraal Verslag / Compte rendu
    intégral of each plenary sitting as HTML (Word export, windows-1252).
    Its annex "DETAIL VAN DE NAAMSTEMMINGEN / DETAIL DES VOTES NOMINATIFS"
    lists every member's position on every recorded vote by name; the body
    gives each vote's agenda heading, the question put and the Chamber's
    own sentence on the result. The index of sittings is the CRIV listing.
  * ListFromTo.cfm -- the dossier index, a hundred dossiers a page, in French
    and in Dutch: number, title, main Eurovoc descriptor.
  * flwbn.cfm -- one dossier page: status, type, deposit date, authors with
    their member keys, and every Eurovoc descriptor (the Chamber's own
    thesaurus: EUTHANASIE, AVORTEMENT). One request each, so it is DRAINED
    under the time budget: voted and watched dossiers first, then the
    week's recent documents, then the backlog, newest first.
  * cvlist54.cfm -- the member lists (sitting members, and every member of
    the legislature), with each member's key and group.

ROBOTS.TXT ASKS FOR "Crawl-delay: 5" on www.lachambre.be, so that host is
spaced five seconds apart (make_client). A first run is therefore long
(about 140 sittings and 38 index pages before any dossier page); later weeks
read only new sittings, the last few again, and the index.

THE RESULT OF THE PREVIOUS VOTE. The Chamber often applies one electronic
vote to several questions ("Mag de uitslag van de vorige stemming ook gelden
voor deze stemming? (Ja)"). The record then repeats "(Stemming/vote 2)". One
division row is stored per electronic vote, and `subjects` lists every
question its result decided.

CLASSIFICATION (10 October 2026, BE1 approved): a dossier's Dutch title is
matched against config/taxonomy-nl.yaml and its French title against
config/taxonomy-fr.yaml, both loaded for country "be", and the areas are
unioned with config/watchlist-be.yaml by dossier key. A division takes its
dossier's areas plus whatever its own Dutch and French headings match.

Separation guarantee: writes be_* tables and the shared gaps table only.
ONE WRITER AT A TIME on the store.
"""

from __future__ import annotations

import argparse
import datetime
import glob
import gzip
import hashlib
import html
import json
import os
import re
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import be_store, db, drain  # noqa: E402
from src import filter as filt  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.robots_guard import guard  # noqa: E402

FEED = "be-rollcalls"
TAXONOMY_NL = os.path.join(ROOT, "config", "taxonomy-nl.yaml")
TAXONOMY_FR = os.path.join(ROOT, "config", "taxonomy-fr.yaml")
TAXONOMY_COUNTRY = "be"
_TAX = {}
_EMPTY_WL = filt.Watchlist(entities=[], bill_titles=[], act_shorts=[])


def _taxonomies():
    """(Dutch, French) taxonomies for Belgium, loaded once; None where absent."""
    if not _TAX:
        for lang, path in (("nl", TAXONOMY_NL), ("fr", TAXONOMY_FR)):
            _TAX[lang] = (filt.load_taxonomy(path, country=TAXONOMY_COUNTRY)
                          if os.path.exists(path) else None)
    return _TAX["nl"], _TAX["fr"]


def text_areas(text_nl, text_fr):
    """(areas, terms) from the Dutch and the French text, each against its own list."""
    areas, terms = set(), []
    for tax, text in zip(_taxonomies(), (text_nl, text_fr)):
        if tax is None or not text:
            continue
        res = filt.filter_item(tax, _EMPTY_WL, text)
        areas.update(res.issue_areas)
        terms += [t for t in res.matched_terms if t not in terms]
    return areas, terms


def classify(key, text_nl, text_fr, wl_path=None):
    """(areas, matched_terms): the watchlist by key unioned with the text."""
    w_areas, w_terms = be_store.watch_areas(key, wl_path)
    t_areas, t_terms = text_areas(text_nl, text_fr)
    return sorted(set(w_areas) | t_areas), list(w_terms) + t_terms
HOST = "https://www.lachambre.be"
CRAWL_DELAY_S = 5.0                 # robots.txt, measured 9 October 2026
CURRENT_LEGISLATURE = 56            # elected 9 June 2024
FIRST_LEGISLATURE = 52              # the earliest the history backfill reads (2007)
CRI_LIST = (HOST + "/kvvcr/showpage.cfm?section=/cricra&language=fr&cfm=dcricra.cfm"
            "?type=plen&cricra=cri&count=all")
# An earlier legislature's plenary list (23 October 2026: Chris, "backfill
# everyone back to 2010"): the same page with legislat=N, asked live that day
# (199 sittings of the 53rd). The record's layout before the 56th is untested:
# a sitting it cannot parse is a gap, as for the current one.
CRI_LIST_LEGISLATURE = CRI_LIST + "&legislat={0}"


def cri_list(legislature):
    return CRI_LIST if legislature == CURRENT_LEGISLATURE else CRI_LIST_LEGISLATURE.format(legislature)


CRIV = HOST + "/doc/PCRI/html/{0}/ip{1:03d}x.html"
MEMBERS_CURRENT = HOST + "/kvvcr/showpage.cfm?section=/depute&language=fr&cfm=/site/wwwcfm/depute/cvlist54.cfm"
MEMBERS_LEGISLATURE = (HOST + "/kvvcr/showpage.cfm?section=/depute&language=fr&cfm=cvlist54.cfm"
                       "?legis={0}&today=n")
LISTDOC = HOST + "/kvvcr/showpage.cfm?section=/flwb&language=fr&cfm=ListDocument.cfm?legislat={0}"
RANGE = (HOST + "/kvvcr/showpage.cfm?section=/flwb&language={lang}&cfm=ListFromTo.cfm"
         "?legislat={leg}&from={a}&to={b}")
DOSSIER = (HOST + "/kvvcr/showpage.cfm?section=/flwb&language=fr&cfm=/site/wwwcfm/flwb/flwbn.cfm"
           "?lang=F&legislat={0}&dossierID={1}")
RECENT = (HOST + "/kvvcr/showpage.cfm?section=/flwb/recent&language=fr&cfm=/site/wwwcfm/flwb/"
          "LastDocument.cfm")
BUDGET_S = 2700.0
REREAD_LAST = 3        # the newest sittings are read again each run: the record is corrected
# A CLOSED legislature (any but CURRENT_LEGISLATURE, read by the history
# backfill) is not corrected any more: its last sittings are not read again,
# the week's recent-documents page (the current legislature's) is not asked,
# and its dossier index, once stored, is not read again (--reindex does).
# 30 October 2026: each backfill run spent about 90 of its 191 requests on
# these, for nothing; the run's requests are capped (src/history_plans.py).
# Dossier pages per run, at five seconds each: about nine minutes. MEASURED
# 9 October 2026: after about 520 requests in 46 minutes (143 sittings, the
# index and 272 dossier pages) the server began resetting connections. A
# weekly run stays far below that; the first run reads the 143 sittings,
# the index and this many pages, about 285 requests.
DOSSIER_CAP = 100
# Consecutive refused dossier pages that end the drain for this run: a
# server that has started resetting connections is asking us to stop.
DOSSIER_BREAKER = 3
GAPS_EXIT = 3          # stored what it could, recorded gaps: jobs/be-weekly.sh publishes

MONTHS_FR = {"janvier": 1, "février": 2, "fevrier": 2, "mars": 3, "avril": 4, "mai": 5,
             "juin": 6, "juillet": 7, "août": 8, "aout": 8, "septembre": 9, "octobre": 10,
             "novembre": 11, "décembre": 12, "decembre": 12}

# Markers in the plenary record, MEASURED across legislature 56 (sittings
# 1-15, 60, 140-143): "(Stemming/vote 4)" and, in 2025, "(Stemming/ vote 4)".
# The annex heads each list "Naamstemming - Vote nominatif: 1" (spaced
# "nominatif : 1" in 2025) and, in the first sittings of 2024, the other way
# round, "Vote nominatif - Naamstemming: 1", with the French label first in
# every count too ("Oui 80 Ja", "Non 0 Nee", "Abstentions 0 Onthoudingen").
# A counted vote shares the numbering: "(Elektronische telling/comptage
# électronique 1)" (sitting 56/96).
# When the chair speaks French the record prints the pair the other way round,
# "(Vote/stemming 5)" (sitting 53/70; 13 November 2026: 172 votes of
# legislatures 52-55 were read from the annex only because of it). The number
# may sit in brackets of its own, "(Stemming/vote (2)" (55/72), or run on into
# a language-group table with no closing bracket, "(Stemming/vote 25 F Tot."
# (54/236).
VOTE_MARK = re.compile(r"\(\s*(?:Stemming\s*/\s*vote|Vote\s*/\s*stemming|"
                       r"Elektronische telling\s*/\s*comptage électronique|"
                       r"Comptage électronique\s*/\s*elektronische telling)\s*\(?(\d+)(?!\d)\)?(?:\s*\))?", re.I)
# The annex starts at its heading; a sitting whose only recorded vote was a
# count heads it "ELEKTRONISCHE TELLING COMPTAGE ELECTRONIQUE" (56/48).
DETAIL_SPLIT = re.compile(r"(?i:DETAIL VAN DE NAAMSTEMMINGEN)|ELEKTRONISCHE TELLING\W+COMPTAGE ELECTRONIQUE")
# "Ce compte rendu n'a pas d'annexe." (56/81, 10 December 2025): the record
# itself says the votes it took have no name list.
NO_ANNEX = re.compile(r"Ce compte rendu n'a pas d'annexe")
# Some votes are counted, not named: "Comptage électronique - Elektronische
# telling: 2 Oui 128 Ja" (sitting 56/12), "Elektronische telling - comptage
# électronique: 1" (56/80). Their annex entry has counts only.
# The 52nd prints a count with its names too: "Telling - Comptage: 034 Ja 081
# Oui Annemans, ..." (52/36, 13 November 2026); before, that head was not
# seen and its names ran into the vote above it ("Vissers Telling - Comptage:
# 034 Ja 081 Oui Annemans" stored as one voter). It is a named list: only the
# electronic counts of the 56th ("Comptage électronique") have no names.
DETAIL_HEAD = re.compile(r"(Naamstemming\s*-\s*Vote nominatif|Vote nominatif\s*-\s*Naamstemming|"
                         r"Comptage électronique\s*[-\u2013]\s*Elektronische telling|"
                         r"Elektronische telling\s*[-\u2013]\s*Comptage électronique|"
                         r"Telling\s*[-\u2013]\s*Comptage|Comptage\s*[-\u2013]\s*Telling)\s*:\s*(\d+)", re.I)
COUNTS = re.compile(r"^\s*Ja\s+(\d+)\s+Oui\s+Nee\s+(\d+)\s+Non\s+Onthoudingen\s+(\d+)\s+Abstentions")
COUNTS_FR = re.compile(r"^\s*Oui\s+(\d+)\s+Ja\s+Non\s+(\d+)\s+Nee\s+Abstentions\s+(\d+)\s+Onthoudingen")
SECTIONS = (("yes", re.compile(r"\b(?:Ja\s+(\d+)\s+Oui|Oui\s+(\d+)\s+Ja)\b")),
            ("no", re.compile(r"\b(?:Nee\s+(\d+)\s+Non|Non\s+(\d+)\s+Nee)\b")),
            ("abstain", re.compile(r"\b(?:Onthoudingen\s+(\d+)\s+Abstentions|"
                                   r"Abstentions\s+(\d+)\s+Onthoudingen)\b")))
# "(Le vote n° 43 est annulé.)": the Chamber cancelled the electronic vote
# (sitting 56/60) and took it again under the next number; the annex still
# lists the cancelled one. A count can be cancelled too: "Le comptage est
# annulé (n° 6)" (52/105).
ANNULLED = re.compile(r"Le vote n°\s*(\d+) est annulé|Le comptage est annulé \(n°\s*(\d+)\)")
# "Pour des raisons techniques, le détail du vote n'est pas disponible."
# (sitting 56/140, vote 4): the counts are printed, the names are not.
NO_DETAIL = re.compile(r"détail du vote n'est pas disponible")
HEADING = re.compile(r"\x01(.*?)\x02", re.S)
# "( 1990/7)" with a space after the bracket is printed too (sitting 54/165),
# and "(1493/1+2)" (sitting 52/76).
DOC_REF = re.compile(r"\(\s*(\d{1,4})/([0-9][0-9 ,+\-]*)\)")
NL_WORDS = {"van", "het", "tot", "een", "over", "betreffende", "wetsontwerp", "wetsvoorstel",
            "voorstel", "geheel", "aangehouden", "moties", "ingediend", "aan", "vraag", "vragen",
            "houdende", "wijziging", "en", "op", "der", "inzake", "teneinde", "met"}
FR_WORDS = {"du", "la", "le", "les", "des", "et", "projet", "proposition", "loi", "ensemble",
            "réservés", "réservé", "motions", "déposées", "relative", "visant", "question",
            "questions", "portant", "modifiant", "sur", "à", "au", "aux", "en", "concernant"}


def _gap(conn, today, detail):
    conn.execute("INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?,?,?)",
                 (today, FEED, detail))


def _squash(text):
    return re.sub(r"\s+", " ", text or "").strip()


def _demojibake(text):
    """'BenoÃ®t' -> 'Benoît': UTF-8 read as windows-1252 (one 55th record)."""
    if "Ã" not in (text or ""):
        return text
    for enc in ("cp1252", "latin-1"):
        try:
            return text.encode(enc).decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            continue
    return text


def fold(text):
    """Accent- and case-free, single-spaced: the key a printed name is matched on.

    Apostrophes go and hyphens are spaces, and a closing full stop is dropped
    (29 October 2026: "DHaese Christoph" is D'Haese, "Dedecker Jean Marie" is
    Jean-Marie, and "Zanchetta Laurence." ends a list)."""
    text = unicodedata.normalize("NFKD", _demojibake(text or ""))
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r"['\u2019`]", "", text).replace("-", " ").replace("\u2010", " ")
    return _squash(text).strip(" .").lower()


def decode(raw):
    """The Chamber's Word exports declare windows-1252; its pages vary."""
    if isinstance(raw, str):
        return raw
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("cp1252", errors="replace")


def plain(markup, keep_headings=False):
    """Text of an HTML page on one line. With keep_headings, every h1-h4 is
    wrapped in \\x01 ... \\x02 so the vote parser can see the agenda.

    Records saved from Word print the agenda as <p class=Titre2FR> (and
    Titre1-4, FR and NL) with no h tag: legislatures 52-54 and part of 55.
    Those paragraphs are headings too; without them ~3,300 of those
    legislatures' divisions had neither a heading nor a dossier (31 October
    2026)."""
    text = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", markup)
    if keep_headings:
        wrap = lambda m: " \x01" + re.sub(r"<[^>]+>", " ", m.group(1)) + "\x02 "
        text = re.sub(r"(?is)<h[1-4]\b[^>]*>(.*?)</h[1-4]>", wrap, text)
        text = re.sub(r"(?is)<p\b[^>]*\bclass=\"?Titre[1-4](?:FR|NL)\b[^>]*>(.*?)</p>", wrap, text)
    text = re.sub(r"<[^>]+>", " ", text)
    return _squash(html.unescape(text).replace("\xa0", " "))


def iso_date_fr(day, month, year):
    month = MONTHS_FR.get(fold(month)) or MONTHS_FR.get((month or "").lower())
    if not month:
        return None
    try:
        return datetime.date(int(year), month, int(day)).isoformat()
    except ValueError:
        return None


MONTHS_NL = {"januari": 1, "februari": 2, "maart": 3, "april": 4, "mei": 5, "juni": 6, "juli": 7,
             "augustus": 8, "september": 9, "oktober": 10, "november": 11, "december": 12}
DATE_FR = re.compile(r"du (?:lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche) (\d{1,2})(?:er)? "
                     r"(\w+) (\d{4})", re.I)
DATE_NL = re.compile(r"van (?:maandag|dinsdag|woensdag|donderdag|vrijdag|zaterdag|zondag) "
                     r"(\d{1,2}) (\w+) (\d{4})", re.I)
# The provisional record's cover: "Donderdag Jeudi 22-10-2026" (56/146).
DATE_DMY = re.compile(r"(?:Maandag|Dinsdag|Woensdag|Donderdag|Vrijdag|Zaterdag|Zondag)\s+"
                      r"(?:Lundi|Mardi|Mercredi|Jeudi|Vendredi|Samedi|Dimanche)\s+"
                      r"(\d{1,2})-(\d{1,2})-(\d{4})", re.I)


def record_date(text):
    """The sitting's ISO date from a record's plain text: the French heading
    ("du Jeudi 21 mars 2024"), else the Dutch one, which a few records of
    the 52nd print whole when the French month is broken ("du jeudi 13 d É
    cembre 2007", sitting 52/10; 13 November 2026: 51 divisions of the
    52nd had no date), else the provisional record's cover."""
    m = DATE_FR.search(text or "")
    if m:
        got = iso_date_fr(*m.groups())
        if got:
            return got
    m = DATE_NL.search(text or "")
    if m:
        month = MONTHS_NL.get(m.group(2).lower())
        if month:
            try:
                return datetime.date(int(m.group(3)), month, int(m.group(1))).isoformat()
            except ValueError:
                pass
    m = DATE_DMY.search(text or "")
    if m:
        try:
            return datetime.date(int(m.group(3)), int(m.group(2)), int(m.group(1))).isoformat()
        except ValueError:
            pass
    return None


def heading_lang(text):
    words = re.findall(r"[a-zà-ÿ]+", (text or "").lower())
    nl = sum(w in NL_WORDS for w in words)
    fr = sum(w in FR_WORDS for w in words)
    return "nl" if nl > fr else "fr"


# --- the plenary record --------------------------------------------------------

def parse_sitting_list(markup, legislature):
    """Sitting numbers that have an HTML record, ascending."""
    return sorted({int(n) for n in re.findall(
        r"/doc/PCRI/html/{0}/ip(\d+)x\.html".format(legislature), markup)})


# Notes the annex prints among the names (13 November 2026; every one was
# stored as a voter): a bracketed remark after a name, "Wiaux (Ingevolge een
# technisch mankement werd de stemming van mevrouw Inge Vervotte, afwezig,
# opgenomen.)" (52/78), "Yalçin (De heer Guido De Padt heeft gestemd vanop
# de bank van ...)" (52/30); footnotes after the last name, "Carcaci Aldo [1]
# E.H.R.M., arrest-Le Compte, ... 23 juin 1981, n°43." (54/222); a stray
# full stop, "Van Bossuyt Anneleen,." (55/35); and a comma inside a name,
# "Verhaert, Marianne" (55/31: the 55th prints "Surname Forename", so the
# two halves were two voters, and "Verhaert" alone was tied to her).
NOTE = re.compile(r"\([^()]*\)")
FOOTNOTE = re.compile(r"\s\[\d+\]\s")


def _names(chunk):
    chunk = FOOTNOTE.split(chunk, maxsplit=1)[0]
    prev = None
    while prev != chunk:
        prev, chunk = chunk, NOTE.sub(" ", chunk)
    chunk = chunk.split("(", 1)[0]                   # a note the record never closes
    parts = [_squash(name).rstrip(".").strip() for name in chunk.split(",")]
    parts = [p for p in parts if re.search(r"[^\W\d_]", p)]
    # In a list of "Surname Forename" names, two one-word parts in a row are
    # one name printed with a comma. The 52nd prints surnames alone: no merge.
    if sum(1 for p in parts if " " in p) * 2 > len(parts):
        merged = []
        for p in parts:
            if merged and " " not in p and " " not in merged[-1]:
                merged[-1] = merged[-1] + " " + p
            else:
                merged.append(p)
        parts = merged
    return parts


def parse_detail(text):
    """{vote_no: {'yes': [...], 'no': [...], 'abstain': [...], 'counts': {...}}}."""
    out = {}
    heads = list(DETAIL_HEAD.finditer(text))
    for i, head in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        block = text[head.end():end]
        found = []
        for pos, pattern in SECTIONS:
            m = pattern.search(block)
            if m:
                found.append((m.start(), m.end(), pos, int(m.group(1) or m.group(2))))
        found.sort()
        counted = bool(re.search(r"(?i)lectronique|elektronische", head.group(1)))
        entry = {"yes": [], "no": [], "abstain": [], "counts": {},
                 "kind": "count" if counted else "nominal",
                 "no_detail": counted or bool(NO_DETAIL.search(block))}
        for j, (_s, e, pos, count) in enumerate(found):
            stop = found[j + 1][0] if j + 1 < len(found) else len(block)
            entry[pos] = _names(block[e:stop]) if count and not entry["no_detail"] else []
            entry["counts"][pos] = count
        out[int(head.group(2))] = entry
    return out


def _subject(segment):
    """The last question put in a stretch of the record: (nl, fr) or None."""
    nl = list(re.finditer(r"Stemming over (.+?)(?= Vote sur | Begin van de stemming| Mag de uitslag|"
                          r" Vraagt iemand|$)", segment))
    fr = list(re.finditer(r"Vote sur (.+?)(?= Begin van de stemming| Mag de uitslag| Vraagt iemand|"
                          r" Stemming over |$)", segment))
    if not nl and not fr:
        return None
    return (_squash("Stemming over " + nl[-1].group(1)) if nl else None,
            _squash("Vote sur " + fr[-1].group(1)) if fr else None)


def _result_sentence(after):
    """The Chamber's French sentence on the result: the first sentence after
    the vote that says adopted or rejected ("En conséquence, la Chambre adopte
    la proposition de loi.", "La motion pure et simple est adoptée.")."""
    stretch = re.split(r"\x01|\(\s*Stemming\s*/", after, maxsplit=1)[0][:900]
    for sentence in re.split(r"(?<=\.)\s+", stretch):
        if re.search(r"\badopt|\brejet", sentence, re.I):
            return _squash(sentence)
    return None


def _outcome(sentence):
    words = re.findall(r"adopt\w*|rejet\w*|rejeté\w*", (sentence or "").lower())
    if not words:
        return None
    return "adopted" if words[0].startswith("adopt") else "rejected"


def _doc_refs(*texts):
    refs = []
    for text in texts:
        for number, docs in DOC_REF.findall(text or ""):
            ref = "{0}/{1}".format(int(number), _squash(docs).replace(" ", ""))
            if ref not in refs:
                refs.append(ref)
    return refs


def _dossier_of(legislature, headings, refs, result=None):
    """The division's dossier key: the one dossier every reference in its
    subject lines names, else the first document reference in a heading,
    else the one the result sentence cites ("(1527/10) En conséquence, la
    Chambre adopte le projet de loi": a heading cut before its reference).

    The subject line first: bills debated together share one heading, and
    "Vote sur l'amendement n° 1 de Joy Donné à l'article 3. (2170/9)" under
    the heading of 2172 is a vote on 2170 (sitting 55/139). Legislatures
    52-54 print their agenda only in Word paragraph styles (see plain());
    before those were read none of their 5,665 divisions had a dossier (31
    October 2026). Subject lines that name two dossiers decide nothing."""
    in_headings = set(_doc_refs(*headings))
    subject = {r.split("/")[0] for r in refs if r not in in_headings}
    if len(subject) == 1:
        return "{0}/{1}".format(legislature, int(subject.pop()))
    for h in headings:
        hit = DOC_REF.search(h or "")
        if hit:
            return "{0}/{1}".format(legislature, int(hit.group(1)))
    if not subject:
        numbers = {r.split("/")[0] for r in _doc_refs(result)}
        if len(numbers) == 1:
            return "{0}/{1}".format(legislature, int(numbers.pop()))
    return None


def split_annex(text):
    """(body, annex or None). The annex starts at the first annex heading
    that no vote mark follows: the provisional record's table of contents
    lists "DETAIL VAN DE NAAMSTEMMINGEN 107" before any business, and
    splitting there left the body empty (sittings 56/145-148: 45 votes read
    from the annex only, 13 November 2026)."""
    marks = [m.start() for m in VOTE_MARK.finditer(text)]
    last = marks[-1] if marks else -1
    for m in DETAIL_SPLIT.finditer(text):
        if m.start() > last:
            return text[:m.start()], text[m.end():]
    return text, None


def parse_sitting(raw, legislature, number):
    """One plenary record -> {'date', 'divisions': [...], 'problems': [...]}.

    A division whose printed counts disagree with the names listed, or whose
    number appears in only one half of the record, is still returned and
    named in `problems`, which the caller records as a gap."""
    text = plain(decode(raw), keep_headings=True)
    date = record_date(text)
    body, annex = split_annex(text)
    detail = parse_detail(annex) if annex is not None else {}
    problems = []

    # Walk the body in order: headings set the agenda item, vote marks close a question.
    events = sorted([(h.start(), "h", h) for h in HEADING.finditer(body)]
                    + [(v.start(), "v", v) for v in VOTE_MARK.finditer(body)], key=lambda e: e[0])
    headings = []            # recent headings, newest last: (number, text)
    votes = {}
    last_cut = 0
    for pos, kind, m in events:
        if kind == "h":
            htext = _squash(m.group(1))
            num = re.match(r"(\d{1,3})\s+(.*)", htext)
            if num:
                headings.append((int(num.group(1)), num.group(2)))
                headings = headings[-4:]
            last_cut = m.end()
            continue
        vote_no = int(m.group(1))
        segment = body[last_cut:pos]
        last_cut = m.end()
        after = body[m.end():m.end() + 1200]
        subject = _subject(segment)
        entry = votes.get(vote_no)
        if entry is None:
            item = headings[-1][0] if headings else None
            pair = [t for n, t in headings if n == item]
            nl = next((t for t in pair if heading_lang(t) == "nl"), None)
            fr = next((t for t in pair if heading_lang(t) == "fr"), None)
            entry = votes[vote_no] = {"vote_no": vote_no, "heading_nl": nl, "heading_fr": fr,
                                      "subjects": [], "counts": None, "result_fr": None}
        if subject:
            entry["subjects"].append(list(subject))
        counts = COUNTS.match(after) or COUNTS_FR.match(after)
        if counts and entry["counts"] is None:
            entry["counts"] = tuple(int(c) for c in counts.groups())
        if entry["result_fr"] is None:
            entry["result_fr"] = _result_sentence(after)

    annulled = {int(a or b) for a, b in ANNULLED.findall(body)}
    divisions = []
    for vote_no in sorted(set(votes) | set(detail)):
        v = votes.get(vote_no) or {"vote_no": vote_no, "heading_nl": None, "heading_fr": None,
                                   "subjects": [], "counts": None, "result_fr": None}
        d = detail.get(vote_no) or {"yes": [], "no": [], "abstain": [], "counts": {}}
        if vote_no not in votes and vote_no not in annulled:
            problems.append("sitting {0}/{1}: vote {2} is in the annex but not the body".format(
                legislature, number, vote_no))
        if vote_no not in detail:
            problems.append("sitting {0}/{1}: vote {2} has no name list {3}".format(
                legislature, number, vote_no,
                "(the record says it has no annex)" if NO_ANNEX.search(text) and not detail
                else "in the annex"))
        if d.get("no_detail") and d.get("kind") != "count":
            problems.append("sitting {0}/{1}: vote {2}: the record says its name list is not "
                            "available for technical reasons".format(legislature, number, vote_no))
        for pos in ("yes", "no", "abstain"):
            if d.get("no_detail"):
                break
            printed = d["counts"].get(pos)
            if printed is not None and printed != len(d[pos]):
                problems.append("sitting {0}/{1}: vote {2}: {3} printed {4}, {5} names".format(
                    legislature, number, vote_no, pos, printed, len(d[pos])))
        counts = v["counts"] or (d["counts"].get("yes"), d["counts"].get("no"),
                                 d["counts"].get("abstain"))
        subj_text = " ".join(s for pair in v["subjects"] for s in pair if s)
        refs = _doc_refs(v["heading_nl"], v["heading_fr"], subj_text)
        dossier = _dossier_of(legislature, (v["heading_nl"], v["heading_fr"]), refs, v["result_fr"])
        divisions.append({
            "division_key": "{0}/{1}/{2}".format(legislature, number, vote_no),
            "vote_no": vote_no, "date": date, "dossier_key": dossier, "doc_refs": refs,
            "heading_nl": v["heading_nl"], "heading_fr": v["heading_fr"],
            "subjects": v["subjects"], "yes": counts[0], "no": counts[1], "abstain": counts[2],
            "kind": d.get("kind") or "nominal",
            "outcome": "annulled" if vote_no in annulled else _outcome(v["result_fr"]),
            "result_fr": v["result_fr"],
            "positions": [(name, pos) for pos in ("yes", "no", "abstain") for name in d[pos]],
        })
    return {"date": date, "divisions": divisions, "problems": problems}


# --- members -------------------------------------------------------------------

def parse_members(markup):
    """[(member_key, 'Surname Forename', group)] from a cvlist page."""
    out = []
    for row in re.findall(r"(?is)<tr>(.*?)</tr>", markup):
        # The key as printed. MEASURED 9 October 2026: three sitting members'
        # keys begin with a capital O, not a zero ("key=O1330", Dominiek
        # Sneppe): kept as the site prints it, since that is what its links use.
        key = re.search(r"cvview54\.cfm\?key=(\w+)", row)
        name = re.search(r"(?is)cvview54\.cfm\?key=\w+[^>]*>\s*<b>(.*?)</b>", row)
        if not key or not name:
            continue
        group = re.search(r"(?is)namegroup=[^>]*>(.*?)</a>", row)
        group = _squash(html.unescape(group.group(1))) if group else ""
        out.append((key.group(1), _squash(html.unescape(re.sub(r"<[^>]+>", " ", name.group(1)))),
                    group or None))
    return out


def pull_members(conn, client, today, legislature=CURRENT_LEGISLATURE):
    current = parse_members(decode(client.get_bytes(MEMBERS_CURRENT, FEED, "members-current")))
    everyone = parse_members(decode(client.get_bytes(
        MEMBERS_LEGISLATURE.format(legislature), FEED, "members-{0}".format(legislature))))
    if not current:
        raise ValueError("the sitting-member list parsed to nothing")
    now = {k for k, _n, _g in current}
    seen = {}
    for key, name, group in everyone + current:      # the sitting list wins for the group
        seen[key] = (name, group or (seen.get(key) or (None, None))[1])
    terms = [(k, legislature) for k, _n, _g in everyone] + \
        [(k, CURRENT_LEGISLATURE) for k, _n, _g in current]
    conn.executemany("INSERT OR IGNORE INTO be_member_terms (member_key, legislature) "
                     "VALUES (?,?)", terms)
    for key, (name, group) in seen.items():
        conn.execute(
            "INSERT INTO be_members (member_key, name, party_group, legislature, current, "
            "first_seen, last_seen) VALUES (?,?,?,?,?,?,?) ON CONFLICT(member_key) DO UPDATE SET "
            "name=excluded.name, party_group=COALESCE(excluded.party_group, be_members.party_group), "
            "legislature=MAX(COALESCE(be_members.legislature, 0), excluded.legislature), "
            "current=excluded.current, last_seen=excluded.last_seen",
            (key, name, group, legislature, int(key in now), today, today))
    # A member who left is no longer current, whether or not this legislature's list has them.
    if now:
        conn.execute("UPDATE be_members SET current=0 WHERE member_key NOT IN ({0})".format(
            ",".join("?" * len(now))), sorted(now))
    conn.commit()
    return len(seen), len(now)


def _rotations(folded):
    """Every word order that keeps the name's sequence: 'van der donckt wim'
    also as 'wim van der donckt'. One record (sitting 56/72, vote 13) prints
    "Forename Surname" for the whole list, and a multi-word surname cannot be
    split, so every rotation is indexed and only a unique one is trusted."""
    words = folded.split()
    return {" ".join(words[i:] + words[:i]) for i in range(1, len(words))}


ALIASES = os.path.join(ROOT, "config", "be_name_aliases.yaml")


def load_aliases(path=ALIASES):
    """{folded printed name: member_key} from config/be_name_aliases.yaml: the
    names the vote lists print that no rule can tie to the member list (a
    formal forename, half of a double surname), each one checked by hand."""
    if not os.path.exists(path):
        return {}
    import yaml
    with open(path, encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    return {fold(a["printed"]): str(a["member_key"]) for a in data.get("aliases") or []}


def member_index(conn, legislature=None, aliases=None):
    """{folded name: (member_key, group)}; a name two members share maps to None.
    Rotated forms are added under ('rot', name) keys, never over a real name.

    With a legislature: [that legislature's members' index, everyone's], for
    `resolve` to try in turn (be_member_terms; 29 October 2026), plus the
    checked aliases under ('alias', name) keys in both."""
    if legislature is None:
        return _index(conn, None, aliases)
    held = conn.execute("SELECT 1 FROM be_member_terms WHERE legislature=? LIMIT 1",
                        (legislature,)).fetchone()
    out = [_index(conn, legislature, aliases)] if held else []
    return out + [_index(conn, None, aliases)]


def _index(conn, legislature, aliases=None):
    aliases = load_aliases() if aliases is None else aliases
    sql = "SELECT member_key, name, party_group, legislature FROM be_members"
    args = ()
    if legislature is not None:
        sql += " WHERE member_key IN (SELECT member_key FROM be_member_terms WHERE legislature=?)"
        args = (legislature,)
    index = {}
    rotated = {}
    groups = {}
    for key, name, group, leg in conn.execute(sql + " ORDER BY legislature", args):
        groups[key] = group
        k = fold(name)
        if k in index and index[k] and index[k][0] != key:
            index[k] = None
        else:
            index[k] = (key, group)
        for r in _rotations(k):
            rotated[r] = None if (r in rotated and rotated[r] and rotated[r][0] != key) else (key, group)
    for r, v in rotated.items():
        index[("rot", r)] = v
    for printed, key in aliases.items():
        if key in groups:
            index[("alias", printed)] = (key, groups[key])
    return index


def resolve(index, name):
    """(member_key, group) for a printed name, or None.

    Exact (accent- and case-free) first. Failing that, the one member whose
    name EXTENDS the printed one: the 2024 records print "Mutyebele Ngoi"
    for Lydia Mutyebele Ngoi (sittings 56/11 onwards). Two candidates, or
    none, is None: never a guess between members.

    A list of indexes (member_index with a legislature) is tried in order:
    the legislature's own members first, then everyone."""
    if isinstance(index, list):
        for one in index:
            hit = resolve(one, name)
            if hit:
                return hit
        return None
    key = fold(name)
    if ("alias", key) in index:
        return index[("alias", key)]
    if key in index:
        return index[key]
    if ("rot", key) in index:
        return index[("rot", key)]
    hits = [v for k, v in index.items() if v and isinstance(k, str) and k.startswith(key + " ")]
    return hits[0] if len(hits) == 1 else None


# --- dossiers ------------------------------------------------------------------

def parse_ranges(markup):
    return [(int(a), int(b)) for a, b in re.findall(
        r"ListFromTo\.cfm\?legislat=\d+&(?:amp;)?from=(\d+)&(?:amp;)?to=(\d+)", markup)]


def parse_range(markup):
    """[(number, title, main descriptor)] from one ListFromTo page."""
    out = []
    for num, cell in re.findall(
            r"(?is)dossierID=(\d+)\">\s*\d+\s*</A>\s*</div>\s*</td>\s*<td>\s*<div[^>]*>(.*?)</div>",
            markup):
        parts = re.split(r"(?i)<br\s*/?>", cell, maxsplit=1)
        title = _squash(html.unescape(re.sub(r"<[^>]+>", " ", parts[0])))
        desc = _squash(html.unescape(re.sub(r"<[^>]+>", " ", parts[1]))) if len(parts) > 1 else None
        out.append((int(num), title or None, desc or None))
    return out


def _field(markup, label):
    m = re.search(r"(?is)<td class=\"td1x\"[^>]*>(?:(?!</td>).)*?" + re.escape(label) +
                  r"(?:(?!</td>).)*</td>\s*<td class=\"td0x\"[^>]*>(.*?)</td>", markup)
    return m.group(1) if m else None


def _text(fragment):
    return _squash(html.unescape(re.sub(r"<[^>]+>", " ", fragment or ""))) or None


def parse_dossier(markup):
    """The fields of one dossier page that the index does not carry."""
    status = re.search(r"(?is)<td class=\"td1x\">\s*</td>\s*<td class=\"td0x\">(.*?)</td>", markup)
    title = re.search(r"(?is)<h4>\s*<center>(.*?)</center>", markup)
    deposited = _text(_field(markup, "Date de dépôt"))
    iso = None
    if deposited and re.match(r"\d{2}/\d{2}/\d{4}$", deposited):
        d, mth, y = deposited.split("/")
        iso = "{0}-{1}-{2}".format(y, mth, d)
    authors = []
    block = _field(markup, "Auteur(s)") or ""
    for key, name, group in re.findall(
            r"(?is)key=(\w+)[^>]*>\s*([^<]+?)\s*</a>\s*([^<]*?)\s*<small>", block):
        authors.append([key, _squash(html.unescape(name)), _squash(group) or None])
    eurovoc = _text(_field(markup, "Descripteurs Eurovoc"))
    return {
        "title_fr": _text(title.group(1)) if title else None,
        "status": _text(status.group(1)) if status else None,
        "deposited": iso,
        "procedure": _text(_field(markup, "Article Constitution")),
        "doc_type": _text(_field(markup, "Type de document")),
        "authors": authors,
        "eurovoc": [e.strip() for e in eurovoc.split("|") if e.strip()] if eurovoc else [],
        "descriptor_fr": _text(_field(markup, "Descripteur Eurovoc principal")),
    }


def parse_recent(markup):
    """Dossier numbers with a new document in the Chamber's recent-documents listing."""
    return sorted({int(n) for n in re.findall(r"flwbn\.cfm\?[^\"']*dossierID=(\d+)", markup)})


def _upsert_dossier(conn, legislature, number, today, **fields):
    key = "{0}/{1}".format(legislature, number)
    areas, terms = be_store.watch_areas(key)
    conn.execute(
        "INSERT INTO be_dossiers (dossier_key, legislature, number, areas, matched_terms, "
        "first_seen, last_seen) VALUES (?,?,?,?,?,?,?) ON CONFLICT(dossier_key) DO UPDATE SET "
        "areas=excluded.areas, matched_terms=excluded.matched_terms, last_seen=excluded.last_seen",
        (key, legislature, number, be_store.dumps(areas), be_store.dumps(terms), today, today))
    cols = {k: v for k, v in fields.items() if v is not None}
    if cols:
        conn.execute("UPDATE be_dossiers SET {0} WHERE dossier_key=?".format(
            ", ".join("{0}=?".format(c) for c in cols)), list(cols.values()) + [key])
    classify_dossier(conn, key)
    return key


def classify_dossier(conn, key, wl_path=None):
    row = conn.execute("SELECT title_nl, title_fr FROM be_dossiers WHERE dossier_key=?",
                       (key,)).fetchone()
    if not row:
        return [], []
    areas, terms = classify(key, row[0], row[1], wl_path)
    conn.execute("UPDATE be_dossiers SET areas=?, matched_terms=? WHERE dossier_key=?",
                 (be_store.dumps(areas), be_store.dumps(terms), key))
    return areas, terms


def division_areas(conn, dossier_key, heading_nl, heading_fr, wl_path=None):
    """A division's areas: its dossier's (stored, text included) plus its own headings."""
    areas, terms = classify(dossier_key, heading_nl, heading_fr, wl_path)
    row = conn.execute("SELECT areas, matched_terms FROM be_dossiers WHERE dossier_key=?",
                       (dossier_key or "",)).fetchone()
    if row:
        areas = sorted(set(areas) | set(json.loads(row[0] or "[]")))
        terms += [t for t in json.loads(row[1] or "[]") if t not in terms]
    return areas, terms


def pull_index(conn, client, today, legislature=CURRENT_LEGISLATURE, log=print):
    """Every dossier's number, titles and main descriptor. Returns (dossiers, gaps)."""
    ranges = parse_ranges(decode(client.get_bytes(LISTDOC.format(legislature), FEED,
                                                  "listdoc-{0}".format(legislature))))
    if not ranges:
        raise ValueError("the dossier index lists no ranges")
    seen, gaps = set(), 0
    for a, b in ranges:
        for lang in ("fr", "nl"):
            try:
                rows = parse_range(decode(client.get_bytes(
                    RANGE.format(lang=lang, leg=legislature, a=a, b=b), FEED,
                    "range-{0}-{1}-{2}".format(legislature, a, lang))))
            except FetchError as exc:
                gaps += 1
                _gap(conn, today, "dossier index {0}-{1} ({2}): {3}".format(a, b, lang, exc))
                # Commit per item: never hold the write lock across a request (24 October 2026: Chris, 'fix the Ecuador lock issue now').
                conn.commit()
                log("  [gap] dossier index {0}-{1} ({2})".format(a, b, lang))
                continue
            for number, title, desc in rows:
                seen.add(number)
                if lang == "fr":
                    _upsert_dossier(conn, legislature, number, today, title_fr=title,
                                    descriptor_fr=desc)
                else:
                    _upsert_dossier(conn, legislature, number, today, title_nl=title,
                                    descriptor_nl=desc)
            conn.commit()
    conn.commit()
    return len(seen), gaps


def index_stored(conn, legislature):
    """Dossiers of `legislature` the index has given titles (only the index
    writes the Dutch title; a sitting's vote stores a bare key)."""
    return conn.execute("SELECT COUNT(*) FROM be_dossiers WHERE legislature=? AND title_nl IS NOT "
                        "NULL", (legislature,)).fetchone()[0]


def dossier_queue(conn, legislature, recent=()):
    """Dossier numbers to read pages for, in order: watched and voted dossiers
    never read, then the week's recent documents, then the backlog's dossiers
    on our ground (the index titles matched an area), then the rest, each
    newest first.

    On our ground before the rest (31 October 2026): of ~11,800 unread pages
    in legislatures 52-55 about 870 had an area, and they waited behind
    ~10,000 off-topic ones at 400 pages a night."""
    watched = {int(k.split("/")[1]) for k in be_store.watchlist() if k.startswith(
        "{0}/".format(legislature))}
    voted = {int(k.split("/")[1]) for (k,) in conn.execute(
        "SELECT DISTINCT dossier_key FROM be_divisions WHERE legislature=? AND dossier_key "
        "IS NOT NULL", (legislature,))}
    unread = {n for (n,) in conn.execute(
        "SELECT number FROM be_dossiers WHERE legislature=? AND detail_read IS NULL", (legislature,))}
    stored = {n for (n,) in conn.execute(
        "SELECT number FROM be_dossiers WHERE legislature=?", (legislature,))}
    ours = {n for (n,) in conn.execute(
        "SELECT number FROM be_dossiers WHERE legislature=? AND detail_read IS NULL AND areas "
        "IS NOT NULL AND areas NOT IN ('', '[]')", (legislature,))}
    # A watched dossier the index has not reached yet is still read first.
    first = sorted((watched | voted) & (unread | (watched - stored)), reverse=True)
    then = [n for n in sorted(set(recent), reverse=True) if n not in first]
    topical = [n for n in sorted(ours, reverse=True) if n not in first and n not in then]
    rest = [n for n in sorted(unread, reverse=True)
            if n not in first and n not in then and n not in ours]
    return first + then + topical + rest


def pull_dossiers(conn, client, today, legislature=CURRENT_LEGISLATURE, budget=None,
                  cap=DOSSIER_CAP, log=print):
    """Read dossier pages, drained. Returns (read, gaps, left)."""
    recent = []
    if legislature == CURRENT_LEGISLATURE:
        try:
            recent = parse_recent(decode(client.get_bytes(RECENT, FEED, "recent")))
        except FetchError as exc:
            _gap(conn, today, "recent documents: {0}".format(exc))
            log("  [gap] recent documents listing")
    queue = dossier_queue(conn, legislature, recent)
    read = gaps = refused = 0
    for number in queue:
        if refused >= DOSSIER_BREAKER:
            log("  {0} dossier pages refused in a row; the drain stops for this run".format(refused))
            break
        if read >= cap or (budget and budget.exhausted()):
            if budget and budget.exhausted():
                log(budget.disclose("dossier page(s)", read))
            break
        try:
            raw = client.get_bytes(DOSSIER.format(legislature, number), FEED,
                                   "dossier-{0}-{1}".format(legislature, number))
        except FetchError as exc:
            if getattr(exc, "host_skipped", False):
                # The run's request cap, or a host the breaker closed: not
                # a gap of this dossier, which the next run reads.
                log("  dossier pages stop: {0}; the rest next run".format(exc))
                break
            gaps += 1
            refused += 1
            _gap(conn, today, "dossier {0}/{1}: {2}".format(legislature, number, exc))
            log("  [gap] dossier {0}/{1}".format(legislature, number))
            continue
        refused = 0
        d = parse_dossier(decode(raw))
        read += 1
        if not d["title_fr"]:
            gaps += 1
            _gap(conn, today, "dossier {0}/{1}: page carried no title".format(legislature, number))
            continue
        _upsert_dossier(conn, legislature, number, today, title_fr=d["title_fr"],
                        status=d["status"], deposited=d["deposited"], procedure=d["procedure"],
                        doc_type=d["doc_type"], authors=be_store.dumps(d["authors"]),
                        eurovoc=be_store.dumps(d["eurovoc"]), descriptor_fr=d["descriptor_fr"],
                        detail_read=today)
        conn.commit()
    return read, gaps, max(0, len(queue) - read)


# --- sittings and divisions ----------------------------------------------------

def store_sitting(conn, legislature, number, raw, parsed, today, index=None):
    """Upsert one sitting's divisions and positions. Returns (divisions, unresolved names)."""
    index = index if index is not None else member_index(conn, legislature)
    unresolved = set()
    for d in parsed["divisions"]:
        unresolved |= store_division(conn, legislature, number, d, today, index)
    conn.execute(
        "INSERT INTO be_sittings (sitting_key, legislature, number, date, url, divisions, sha1, "
        "read_at) VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(sitting_key) DO UPDATE SET "
        "date=excluded.date, divisions=excluded.divisions, sha1=excluded.sha1, "
        "read_at=excluded.read_at",
        ("{0}/{1}".format(legislature, number), legislature, number, parsed["date"],
         CRIV.format(legislature, number), len(parsed["divisions"]),
         hashlib.sha1(raw).hexdigest(), today))
    conn.commit()
    return len(parsed["divisions"]), unresolved


def store_division(conn, legislature, number, d, today, index):
    """Upsert one division and its positions. Returns the names no member matched."""
    unresolved = set()
    areas, terms = division_areas(conn, d["dossier_key"], d.get("heading_nl"), d.get("heading_fr"))
    conn.execute(
        "INSERT INTO be_divisions (division_key, legislature, sitting, vote_no, date, "
        "dossier_key, doc_refs, heading_nl, heading_fr, subjects, kind, yes, no, abstain, outcome, "
        "result_fr, areas, matched_terms, first_seen, last_seen) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(division_key) DO UPDATE SET "
        "date=excluded.date, dossier_key=excluded.dossier_key, doc_refs=excluded.doc_refs, "
        "heading_nl=excluded.heading_nl, heading_fr=excluded.heading_fr, "
        "subjects=excluded.subjects, kind=excluded.kind, yes=excluded.yes, no=excluded.no, "
        "abstain=excluded.abstain, outcome=excluded.outcome, result_fr=excluded.result_fr, "
        "areas=excluded.areas, matched_terms=excluded.matched_terms, "
        "last_seen=excluded.last_seen",
        (d["division_key"], legislature, number, d["vote_no"], d["date"], d["dossier_key"],
         be_store.dumps(d["doc_refs"]), d["heading_nl"], d["heading_fr"],
         be_store.dumps(d["subjects"]), d["kind"], d["yes"], d["no"], d["abstain"], d["outcome"],
         d["result_fr"], be_store.dumps(areas), be_store.dumps(terms), today, today))
    conn.execute("DELETE FROM be_votes WHERE division_key=?", (d["division_key"],))
    for name, pos in d["positions"]:
        hit = resolve(index, name)
        if not hit:
            unresolved.add(name)
        conn.execute("INSERT OR REPLACE INTO be_votes (division_key, member_name, member_key, "
                     "position, group_seen) VALUES (?,?,?,?,?)",
                     (d["division_key"], name, hit[0] if hit else None, pos,
                      hit[1] if hit else None))
    if d["dossier_key"]:
        _upsert_dossier(conn, legislature, int(d["dossier_key"].split("/")[1]), today)
    return unresolved


def pull_sittings(conn, client, today, legislature=CURRENT_LEGISLATURE, budget=None,
                  limit=None, log=print):
    """Read every sitting not yet stored, and the newest REREAD_LAST again."""
    listed = parse_sitting_list(decode(client.get_bytes(
        cri_list(legislature), FEED,
        "cri-list" if legislature == CURRENT_LEGISLATURE else "cri-list-{0}".format(legislature))),
        legislature)
    if not listed:
        raise ValueError("the plenary listing names no sitting of legislature {0}".format(legislature))
    stored = {n for (n,) in conn.execute("SELECT number FROM be_sittings WHERE legislature=?",
                                         (legislature,))}
    reread = listed[-REREAD_LAST:] if legislature == CURRENT_LEGISLATURE else []
    todo = [n for n in listed if n not in stored] + [n for n in reread if n in stored]
    stats = {"listed": len(listed), "read": 0, "divisions": 0, "ours": 0, "gaps": 0,
             "unresolved": set()}
    index = member_index(conn, legislature)
    for number in todo:
        if limit is not None and stats["read"] >= limit:
            break
        if budget and budget.exhausted():
            log(budget.disclose("sitting(s)", stats["read"]))
            break
        try:
            raw = client.get_bytes(CRIV.format(legislature, number), FEED,
                                   "criv-{0}-{1}".format(legislature, number))
        except FetchError as exc:
            if getattr(exc, "host_skipped", False):
                log("  sittings stop: {0}; the rest next run".format(exc))
                break
            stats["gaps"] += 1
            _gap(conn, today, "sitting {0}/{1}: {2}".format(legislature, number, exc))
            log("  [gap] sitting {0}/{1}".format(legislature, number))
            continue
        parsed = parse_sitting(raw, legislature, number)
        for problem in parsed["problems"]:
            stats["gaps"] += 1
            _gap(conn, today, problem)
            log("  [gap] " + problem)
        n, unresolved = store_sitting(conn, legislature, number, raw, parsed, today, index)
        stats["read"] += 1
        stats["divisions"] += n
        stats["ours"] += sum(1 for d in parsed["divisions"]
                             if be_store.watch_areas(d["dossier_key"])[0])
        stats["unresolved"] |= unresolved
    for name in sorted(stats["unresolved"]):
        stats["gaps"] += 1
        _gap(conn, today, "vote list name matched no member: {0}".format(name))
        log("  [gap] vote list name matched no member: {0}".format(name))
    conn.commit()
    return stats


# --- offline -------------------------------------------------------------------

def reresolve(conn, legislature=None, log=print):
    """Offline: tie every stored vote whose printed name matched no member
    to one now, with the legislature's own members first and the checked
    aliases. Returns (resolved, left)."""
    sql = ("SELECT v.division_key, v.member_name, d.legislature FROM be_votes v "
           "JOIN be_divisions d ON d.division_key=v.division_key WHERE v.member_key IS NULL")
    args = ()
    if legislature is not None:
        sql += " AND d.legislature=?"
        args = (legislature,)
    rows = conn.execute(sql, args).fetchall()
    aliases = load_aliases()
    indexes = {}
    fixed = 0
    for dkey, name, leg in rows:
        if leg not in indexes:
            indexes[leg] = member_index(conn, leg, aliases)
        hit = resolve(indexes[leg], name)
        if not hit:
            continue
        # A member already stored on this division (a repeated name) keeps that row.
        conn.execute("UPDATE OR IGNORE be_votes SET member_key=?, group_seen=? "
                     "WHERE division_key=? AND member_name=? AND member_key IS NULL",
                     (hit[0], hit[1], dkey, name))
        fixed += 1
    conn.commit()
    left = len(rows) - fixed
    log("be-rollcalls: {0} stored vote(s) tied to a member now; {1} name(s) still match "
        "none".format(fixed, left))
    return fixed, left


def repair_annex(conn, legislature, raw_dir, apply=True, log=print):
    """Offline: the stored positions of a division whose annex the parser
    used to misread (13 November 2026: a note or footnote stored as a voter,
    a count's names run into the vote above it, "Verhaert, Marianne" split in
    two), written again from the archived record.

    Touched only when ALL hold: the division has a stored position no
    member matched that the record, parsed now, does not print; the record
    prints no name twice; and it gives exactly the yes, no and abstain
    counts the store holds for it (the counts the Chamber printed).
    Anything else is left as stored and said. Every name removed and added
    is logged. Returns (divisions repaired, positions removed, positions
    added)."""
    paths = archived_sittings(raw_dir, legislature)
    index = None
    repaired = removed = added = skipped = 0
    for number, path in sorted(paths.items()):
        with gzip.open(path) as fh:
            raw = fh.read()
        for d in parse_sitting(raw, legislature, number)["divisions"]:
            key = d["division_key"]
            stored = conn.execute("SELECT member_name, position, member_key FROM be_votes "
                                  "WHERE division_key=?", (key,)).fetchall()
            if not stored or all(r[2] is not None for r in stored):
                continue
            old = {(r[0], r[1]) for r in stored}
            new = set(d["positions"])
            unmatched = {(r[0], r[1]) for r in stored if r[2] is None}
            # Only a division the misreading touched: a stored name no member
            # matched that the record, read now, does not print.
            if not new or not (unmatched - new):
                continue
            if len({n for n, _p in new}) != len(new):
                skipped += 1
                log("  {0}: left as stored (the record prints a name twice)".format(key))
                continue
            counts = conn.execute("SELECT yes, no, abstain FROM be_divisions WHERE division_key=?",
                                  (key,)).fetchone()
            got = tuple(sum(1 for _n, p in new if p == pos) for pos in ("yes", "no", "abstain"))
            if counts is None or tuple(counts) != got:
                skipped += 1
                log("  {0}: left as stored (the record now gives {1}, the store holds {2})".format(
                    key, "-".join(map(str, got)), "-".join(map(str, counts or ()))))
                continue
            gone, came = sorted(old - new), sorted(new - old)
            log("  {0}: {1} {2} position(s) for {3}".format(
                key, "replace" if apply else "would replace", len(gone), len(came)))
            for name, pos in gone:
                log("    - {0} [{1}]".format(name, pos))
            for name, pos in came:
                log("    + {0} [{1}]".format(name, pos))
            repaired += 1
            removed += len(gone)
            added += len(came)
            if not apply:
                continue
            if index is None:
                index = member_index(conn, legislature)
            conn.execute("DELETE FROM be_votes WHERE division_key=?", (key,))
            for name, pos in d["positions"]:
                hit = resolve(index, name)
                conn.execute("INSERT OR REPLACE INTO be_votes (division_key, member_name, "
                             "member_key, position, group_seen) VALUES (?,?,?,?,?)",
                             (key, name, hit[0] if hit else None, pos, hit[1] if hit else None))
        if apply:
            conn.commit()
    log("be-rollcalls: legislature {0}: {1} division(s) {2} from the archived record "
        "({3} position(s) out, {4} in); {5} left as stored".format(
            legislature, repaired, "repaired" if apply else "to repair", removed, added, skipped))
    return repaired, removed, added


def relink(conn, today, legislature=None, log=print):
    """Offline: give every stored division without a dossier the one its
    stored headings and subject lines name (_dossier_of), store the bare
    dossier, and re-derive the division's areas with it. Returns the number
    linked."""
    sql = ("SELECT division_key, legislature, heading_nl, heading_fr, subjects, doc_refs, "
           "result_fr FROM be_divisions WHERE dossier_key IS NULL")
    args = ()
    if legislature is not None:
        sql += " AND legislature=?"
        args = (legislature,)
    linked = 0
    for key, leg, h_nl, h_fr, subjects, old_refs, result in conn.execute(sql, args).fetchall():
        subj_text = " ".join(s for pair in json.loads(subjects or "[]") for s in pair if s)
        refs = _doc_refs(h_nl, h_fr, subj_text)
        dossier = _dossier_of(leg, (h_nl, h_fr), refs, result)
        if be_store.dumps(refs) != (old_refs or "[]"):
            conn.execute("UPDATE be_divisions SET doc_refs=? WHERE division_key=?",
                         (be_store.dumps(refs), key))
        if not dossier:
            continue
        _upsert_dossier(conn, leg, int(dossier.split("/")[1]), today)
        areas, terms = division_areas(conn, dossier, h_nl, h_fr)
        conn.execute("UPDATE be_divisions SET dossier_key=?, areas=?, matched_terms=? "
                     "WHERE division_key=?",
                     (dossier, be_store.dumps(areas), be_store.dumps(terms), key))
        linked += 1
    conn.commit()
    if linked:
        log("be-rollcalls: {0} stored division(s) linked to their dossier".format(linked))
    return linked


def archived_sittings(raw_dir, legislature):
    """{sitting number: path} of the newest archived record of each sitting.
    `raw_dir` may be a list of archives (data/raw and a scratch copy of the
    published one): the newest day folder across them wins."""
    out = {}
    paths = []
    for root in ([raw_dir] if isinstance(raw_dir, str) else raw_dir):
        pattern = os.path.join(root, "*", "{0}_criv-{1}-*.json.gz".format(FEED, legislature))
        paths += glob.glob(pattern)
    # Date folders sort oldest first, wherever they are held.
    for path in sorted(paths, key=lambda p: (os.path.basename(os.path.dirname(p)), p)):
        hit = re.search(r"_criv-\d+-(\d+)\.json\.gz$", path)
        if hit:
            out[int(hit.group(1))] = path
    return out


def reparse_archived(conn, today, legislature, raw_dir, log=print):
    """Offline: parse every archived record of the legislature again and
    refresh each stored division's headings, subject lines, document
    references, dossier and areas. Counts and positions are left as stored;
    a date, outcome or result sentence the store lacks is filled. A division
    the store does not hold is added with whatever names its annex lists
    (13 November 2026: votes printed "(Vote/stemming 5)" were read from the
    annex only, and seven that were in the body alone were never stored). A
    dossier a division had keeps it unless the record now names one. Returns
    (sittings, divisions refreshed, newly linked)."""
    paths = archived_sittings(raw_dir, legislature)
    divisions = linked = added = filled = 0
    index = None
    for number, path in sorted(paths.items()):
        with gzip.open(path) as fh:
            raw = fh.read()
        parsed = parse_sitting(raw, legislature, number)
        for d in parsed["divisions"]:
            row = conn.execute("SELECT dossier_key, date, outcome, result_fr FROM be_divisions "
                               "WHERE division_key=?", (d["division_key"],)).fetchone()
            if row is None:
                if index is None:
                    index = member_index(conn, legislature)
                store_division(conn, legislature, number, d, today, index)
                added += 1
                continue
            dossier = d["dossier_key"] or row[0]
            areas, terms = division_areas(conn, dossier, d["heading_nl"], d["heading_fr"])
            filled += sum(1 for old, new in ((row[1], d["date"]), (row[2], d["outcome"]),
                                             (row[3], d["result_fr"])) if old is None and new)
            conn.execute("UPDATE be_divisions SET heading_nl=?, heading_fr=?, subjects=?, "
                         "doc_refs=?, dossier_key=?, areas=?, matched_terms=?, "
                         "date=COALESCE(date, ?), outcome=COALESCE(outcome, ?), "
                         "result_fr=COALESCE(result_fr, ?) "
                         "WHERE division_key=?",
                         (d["heading_nl"], d["heading_fr"], be_store.dumps(d["subjects"]),
                          be_store.dumps(d["doc_refs"]), dossier, be_store.dumps(areas),
                          be_store.dumps(terms), d["date"], d["outcome"], d["result_fr"],
                          d["division_key"]))
            if dossier and not row[0]:
                _upsert_dossier(conn, legislature, int(dossier.split("/")[1]), today)
                linked += 1
            divisions += 1
        conn.commit()
    log("be-rollcalls: {0} archived sitting(s) of legislature {1} parsed again; {2} division(s) "
        "refreshed, {3} newly linked to their dossier, {4} date(s)/outcome(s) filled, {5} "
        "division(s) added".format(len(paths), legislature, divisions, linked, filled, added))
    return len(paths), divisions, linked


def fetch_published_records(dest, log=print):
    """Copy every archived sitting record (be-rollcalls_criv-*) the published
    raw archive holds and data/raw does not, into dest/<day folder>/, one day
    folder's tar at a time (the tar is deleted as soon as it is read). The
    Mini keeps only 30 days of most feeds (tools/raw_state.py, LOCAL
    RETENTION), so the records of the 52nd to 55th, read in October, are on
    the release only. -> the number of records copied."""
    import shutil
    import tempfile
    if os.path.join(ROOT, "tools") not in sys.path:
        sys.path.insert(0, os.path.join(ROOT, "tools"))
    import raw_state
    side = raw_state.load_sidecar()["folders"]
    patterns = raw_state.feed_patterns([FEED + "_criv-"])
    local = os.path.join(ROOT, "data", "raw")
    # A lasting dest (the Mini's record cache) remembers the folders it
    # copied, by their published digest, so a later run downloads nothing.
    done_path = os.path.join(dest, ".copied.json")
    try:
        with open(done_path, encoding="utf-8") as fh:
            done = json.load(fh)
    except (OSError, ValueError):
        done = {}
    copied = 0
    for folder in sorted(side):
        feeds = (side[folder] or {}).get("feeds")
        if feeds is not None and FEED not in feeds:
            continue
        if done.get(folder) == (side[folder] or {}).get("sha256"):
            continue
        if glob.glob(os.path.join(local, folder, FEED + "_criv-*")):
            continue                                    # held here: read in place
        tmp = tempfile.mkdtemp(prefix="be-criv-", dir=dest)
        try:
            tars = raw_state.download_parts(folder, raw_state.parts_of(side[folder]), tmp)
            for tar in tars or []:
                copied += len(raw_state.extract_matching(tar, os.path.join(dest, folder), patterns))
                os.remove(tar)
            done[folder] = (side[folder] or {}).get("sha256")
            with open(done_path, "w", encoding="utf-8") as fh:
                json.dump(done, fh, indent=1, sort_keys=True)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        log("  {0}: {1} record(s) so far".format(folder, copied))
    return copied


def reclassify(conn, log=print, wl_path=None):
    """Re-apply the taxonomies and config/watchlist-be.yaml to every stored
    dossier and division, offline."""
    changed_d = changed_v = 0
    for key, areas in conn.execute("SELECT dossier_key, areas FROM be_dossiers").fetchall():
        new, terms = classify_dossier(conn, key, wl_path)
        changed_d += be_store.dumps(new) != (areas or "[]")
    for key, dossier, areas, h_nl, h_fr in conn.execute(
            "SELECT division_key, dossier_key, areas, heading_nl, heading_fr "
            "FROM be_divisions").fetchall():
        new, terms = division_areas(conn, dossier, h_nl, h_fr, wl_path)
        changed_v += be_store.dumps(new) != (areas or "[]")
        conn.execute("UPDATE be_divisions SET areas=?, matched_terms=? WHERE division_key=?",
                     (be_store.dumps(new), be_store.dumps(terms), key))
    conn.commit()
    log("be-rollcalls: reclassified; {0} dossier(s) and {1} division(s) changed area".format(
        changed_d, changed_v))
    return changed_d, changed_v


def summary(conn, log=print):
    n = lambda sql: conn.execute(sql).fetchone()[0]  # noqa: E731
    log("  store: {0} dossier(s) ({1} with their page read, {2} watched); {3} sitting(s), "
        "{4} division(s) ({5} on a watched dossier); {6} position(s), {7} unresolved; "
        "{8} member(s), {9} sitting".format(
            n("SELECT COUNT(*) FROM be_dossiers"),
            n("SELECT COUNT(*) FROM be_dossiers WHERE detail_read IS NOT NULL"),
            n("SELECT COUNT(*) FROM be_dossiers WHERE areas != '[]'"),
            n("SELECT COUNT(*) FROM be_sittings"), n("SELECT COUNT(*) FROM be_divisions"),
            n("SELECT COUNT(*) FROM be_divisions WHERE areas != '[]'"),
            n("SELECT COUNT(*) FROM be_votes"),
            n("SELECT COUNT(*) FROM be_votes WHERE member_key IS NULL"),
            n("SELECT COUNT(*) FROM be_members"),
            n("SELECT COUNT(*) FROM be_members WHERE current=1")))


def make_client(raw_dir=None):
    client = guard(HttpClient(raw_dir=raw_dir or os.path.join(ROOT, "data", "raw")), FEED)
    client.set_host_throttle("www.lachambre.be", CRAWL_DELAY_S)
    return client


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--legislature", type=int, default=CURRENT_LEGISLATURE)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", help="archive raw payloads here instead of data/raw "
                    "(for a scratch run beside --db)")
    ap.add_argument("--no-members", action="store_true")
    ap.add_argument("--no-sittings", action="store_true")
    ap.add_argument("--no-index", action="store_true", help="skip the dossier index pages")
    ap.add_argument("--no-dossiers", action="store_true", help="skip the dossier pages")
    ap.add_argument("--reindex", action="store_true",
                    help="read a closed legislature's dossier index again although it is stored")
    ap.add_argument("--dossier-cap", type=int, default=DOSSIER_CAP)
    ap.add_argument("--reclassify", action="store_true",
                    help="re-apply config/watchlist-be.yaml to stored rows, offline")
    ap.add_argument("--reresolve", action="store_true",
                    help="pull the legislature's member list (unless --no-members), tie the "
                    "stored votes no member matched, and stop")
    ap.add_argument("--reparse-archived", action="store_true",
                    help="parse the legislature's archived sitting records again, offline, "
                    "refresh the stored divisions' headings and dossiers, and stop")
    ap.add_argument("--from-release", action="store_true",
                    help="with --reparse-archived or --repair-annex: also read the sitting records that are on the "
                    "published raw archive only (a scratch copy, deleted after), and parse every "
                    "legislature from the 52nd, not just --legislature")
    ap.add_argument("--repair-annex", action="store_true",
                    help="offline: write again, from the archived record, the positions of the "
                    "divisions whose annex was misread (a note stored as a voter), only where the "
                    "record now gives the stored counts; with --from-release every legislature")
    ap.add_argument("--report-only", action="store_true",
                    help="with --repair-annex: list what would change, change nothing")
    ap.add_argument("--budget-seconds", type=float, default=BUDGET_S)
    ap.add_argument("--limit", type=int, help="stop after this many sittings")
    ap.add_argument("--dry-run", action="store_true",
                    help="read the listing and the latest sitting, store nothing")
    args = ap.parse_args()
    client = make_client(args.raw_dir)
    today = datetime.date.today().isoformat()
    leg = args.legislature
    if args.dry_run:
        listed = parse_sitting_list(decode(client.get_text(cri_list(leg), FEED, "dry-cri-list",
                                                           archive=False)), leg)
        if not listed:
            print("be-rollcalls: NO SITTINGS LISTED for legislature {0}".format(leg))
            return 1
        raw = client.get_bytes(CRIV.format(leg, listed[-1]), FEED, "dry", archive=False)
        parsed = parse_sitting(raw, leg, listed[-1])
        print("be-rollcalls: {0} sitting(s) listed; sitting {1} ({2}): {3} division(s), "
              "{4} position(s), {5} problem(s)".format(
                  len(listed), listed[-1], parsed["date"], len(parsed["divisions"]),
                  sum(len(d["positions"]) for d in parsed["divisions"]), len(parsed["problems"])))
        for d in parsed["divisions"]:
            print("  {0} {1} {2}-{3}-{4} {5}".format(d["division_key"], d["dossier_key"] or "-",
                                                     d["yes"], d["no"], d["abstain"],
                                                     (d["heading_fr"] or "")[:70]))
        return 0
    conn = db.init_db(db.connect(args.db))
    if args.reclassify:
        reclassify(conn)
        summary(conn)
        conn.close()
        return 0
    if args.reparse_archived or args.repair_annex:
        def step(n, dirs):
            if args.repair_annex:
                repair_annex(conn, n, dirs, apply=not args.report_only)
            else:
                reparse_archived(conn, today, n, dirs)
        raw_dirs = [args.raw_dir or os.path.join(ROOT, "data", "raw")]
        legislatures = [leg]
        scratch = None
        if args.from_release:
            import shutil
            import tempfile
            sys.path.insert(0, os.path.join(ROOT, "tools"))
            scratch = tempfile.mkdtemp(prefix="be-criv-release-")
            try:
                print("be-rollcalls: {0} record(s) copied from the published raw archive".format(
                    fetch_published_records(scratch)))
                raw_dirs.append(scratch)
                legislatures = list(range(FIRST_LEGISLATURE, CURRENT_LEGISLATURE + 1))
                for n in legislatures:
                    step(n, raw_dirs)
            finally:
                shutil.rmtree(scratch, ignore_errors=True)
        else:
            step(leg, raw_dirs)
        conn.close()
        return 0
    budget = drain.Budget(args.budget_seconds)
    gaps = 0
    if not args.no_members:
        try:
            total, sitting = pull_members(conn, client, today, leg)
            print("be-rollcalls: {0} member(s) of legislature {1}, {2} sitting".format(
                total, leg, sitting))
        except (FetchError, ValueError) as exc:
            gaps += 1
            _gap(conn, today, "members: {0}".format(exc))
            conn.commit()
            print("  [gap] members: {0}".format(str(exc)[:70]))
    if args.reresolve:
        reresolve(conn, leg)
        conn.close()
        return GAPS_EXIT if gaps else 0
    if not args.no_sittings:
        try:
            s = pull_sittings(conn, client, today, leg, budget=budget, limit=args.limit)
            gaps += s["gaps"]
            print("be-rollcalls: {0} sitting(s) listed, {1} read; {2} division(s), {3} on a "
                  "watched dossier; {4} unresolved name(s); {5} gap(s)".format(
                      s["listed"], s["read"], s["divisions"], s["ours"], len(s["unresolved"]),
                      s["gaps"]))
        except (FetchError, ValueError) as exc:
            gaps += 1
            _gap(conn, today, "sittings: {0}".format(exc))
            conn.commit()
            print("  [gap] sittings: {0}".format(str(exc)[:70]))
    # Offline and cheap (only divisions still without one); before the
    # dossier queue, which reads voted dossiers first.
    relink(conn, today, leg)
    stored_index = 0 if leg == CURRENT_LEGISLATURE or args.reindex else index_stored(conn, leg)
    if stored_index:
        print("be-rollcalls: legislature {0}'s dossier index already stored ({1} dossier(s)); "
              "a closed legislature's index does not change (--reindex reads it again)".format(
                  leg, stored_index))
    elif not args.no_index:
        try:
            n, g = pull_index(conn, client, today, leg)
            gaps += g
            print("be-rollcalls: {0} dossier(s) in the index, {1} gap(s)".format(n, g))
        except (FetchError, ValueError) as exc:
            gaps += 1
            _gap(conn, today, "dossier index: {0}".format(exc))
            conn.commit()
            print("  [gap] dossier index: {0}".format(str(exc)[:70]))
    if not args.no_dossiers:
        read, g, left = pull_dossiers(conn, client, today, leg, budget=budget,
                                      cap=args.dossier_cap)
        gaps += g
        # "left for later" keeps the history backfill's period partial
        # (src/history_backfill.UNFINISHED), so it is said only when pages
        # are left: with none, the legislature's drain is done.
        print("be-rollcalls: {0} dossier page(s) read, {1}, {2} gap(s)".format(
            read, "{0} left for later runs".format(left) if left else "none left", g))
    summary(conn)
    conn.close()
    return GAPS_EXIT if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
