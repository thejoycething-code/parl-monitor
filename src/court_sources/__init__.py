"""One reader per country for tools/country_courts.py (parity package 6, 21
October 2026): the constitutional or supreme court's decisions, from the
court's official open data or its own published listing, into the shared
`<cc>_rulings` shape (src/courts.py).

WHAT A READER SUPPLIES

    COURT      the court's name, as it calls itself
    SOURCE     where the rows come from, short (stored in `source`)
    THROTTLE   optional {host: seconds}, a court's own pace or Crawl-delay
    read(client, since, today, log, out_of_time) -> (rows, gaps)
               rows: dicts with ruling_key (prefixed '<cc>:' unless the
               court's number is already unique), kind, case_no, date (ISO),
               title (the court's own words), summary (the NARROWEST text
               that says what was decided: a headnote, keywords, the
               inhoudsindicatie, the BOE's summary title), decision (the
               operative words, where the source has them), formation, url.
               gaps: plain-English lines, each recorded as a gaps row under
               '<cc>-courts'. A reader never raises for one bad page: it
               says so as a gap and returns what it has.

`client` is robots-guarded (src/robots_guard.guard): every request and
every redirect hop asks robots.txt unless the URL is a documented open-data
API (DOCUMENTED_APIS). A reader must not try another way round a refusal.

COVERAGE, country by country, is in COUNTRIES below and in each reader's
docstring; the courts that have no legitimate machine-readable source are
in NOT_COLLECTED, with the reason, so the editions and the parity audit can
say why rather than leave a blank.
"""

from __future__ import annotations

import importlib

# cc -> the reader module's name under src/court_sources/.
COUNTRIES = {
    "fr": "fr",     # Conseil constitutionnel: DILA open data (CONSTIT)
    "es": "es",     # Tribunal Constitucional: the BOE's open-data API, section T
    "nl": "nl",     # Hoge Raad: Rechtspraak Open Data
    "at": "at",     # Verfassungsgerichtshof: RIS OGD API (robots.txt asked every run)
    "it": "it",     # Corte costituzionale: Gazzetta Ufficiale, 1a Serie Speciale
    "pl": "pl",     # Trybunał Konstytucyjny: its judgments list
    "hu": "hu",     # Alkotmánybíróság: its latest-decisions page (Next.js payload)
    "sk": "sk",     # Ústavný súd: plenary rulings in the Zbierka zákonov (Slov-Lex)
    "hr": "hr",     # Ustavni sud: decisions in the Narodne novine (official part)
    "be": "be",     # Cour constitutionnelle: its judgments page (Nuxt payload)
    "ch": "ch",     # Bundesgericht: its daily lists of new judgments
    "ie": "ie",     # Supreme Court, Court of Appeal: BAILII list + Irish Legal News (interim)
    "br": "br",     # Supremo Tribunal Federal: the weekly Informativo STF
    "ar": "ar",     # Corte Suprema: the Secretaría de Jurisprudencia's Novedades
    "mx": "mx",     # Suprema Corte: its comunicados (headlines only)
    "de": "de",     # Bundesverfassungsgericht: BMJ open data, Rechtsprechung im Internet
}

# cc -> why the court is not collected (tools/country_courts.py --list).
NOT_COLLECTED = {
    "au": ("High Court of Australia: www.hcourt.gov.au (and eresources.hcourt.gov.au, which "
           "redirects there) never answered robots.txt from the laptop on 20 and 21 October "
           "2026 (the TLS handshake completes, then the stream is reset), which the guard "
           "reads as Disallow: /; AustLII's judgment lists answer 403 and JADE's outlines are "
           "disallowed by its robots.txt. To retry from the Mac Mini, or to ask the Court."),
}


def countries():
    return sorted(COUNTRIES)


def module(cc):
    return importlib.import_module("src.court_sources." + COUNTRIES[cc])


def feed(cc):
    return "{0}-courts".format(cc)
