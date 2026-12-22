#!/usr/bin/env python3
"""Spain's regional parliaments: plenary speeches on our ground, from each parliament's own Diario de
Sesiones (11 December 2026; Chris, 10 December: "Do all local legislatures too"). Scoped from the Air the
same night (docs/spain-regions-scope.md, "Members, votes, speeches and questions"):

    cn  Canarias       www.parcan.es/api/pub/<leg>/ds/texto/?format=json: every plenary Diario of the
                       legislature in one JSON reply (about 50 MB), each with its paragraphs
    an  Andalucía      plenos.do lists the plenary Diarios; each is pdf.do?tipodoc=diario&id=N
    ar  Aragón         Diario-de-Sesiones.2244.0.html lists the plenary PDFs (bases.cortesaragon.es)
    cm  Castilla-La M. the plenary list links /web2/paginas/publicaciones/diario/pleno/pleno<leg>/pdf/NNN.pdf
    ga  Galicia        the parliament refuses us (Akamai 403 on every host); the Wayback Machine's copies of
                       its Diarios (BibliotecaDiarioSesions/D12NNNN.pdf) are read instead, never a Galician host
    cl, ri, cb, ex     Castilla y León, La Rioja, Cantabria, Extremadura (PR 1066)
    as  Asturias       agoranet.jgpa.es/documentos/Diarios/PDF/12JNNN.pdf, numbered, on the Junta General's open
                       document host (www.jgpa.es shows a browser check, which is never answered)
    ib  Illes Balears  the parliament does not answer; the Wayback Machine's copies of
                       repositori/PUBLICACIONS/11/ple/PL-11-NNN.pdf (Catalan forms read by src/esr_diario.py)
    ct  Catalonia      the plenary Diaris (DSPC-P) by document id: the XV's from config/esr-ct-diaris.json, newer
                       ones from transcripcions-ple; the speaker's name stands alone on a line, so heads are
                       recognised by the roster (esr_members) and the chair's and government's offices
    md, nc             Madrid and Navarra put a browser check in front of every host: the Wayback Machine's
                       copies only (WAYBACK_ONLY), thin (25 and 9 files)
    pv  País Vasco     the plenary sittings' list (an APEX report) and each one's verbatim transcript, through
                       the free Spanish route; in Spanish and Basque as spoken, the Basque turns not classified
    vc                 the Corts Valencianes time out to us: the 5 Diaris of the XI the archive holds

Each transcript is cut into speaker turns (src/esr_diario.py); a turn of the chair is never stored. A turn
is classified on its own words, passage by passage (src/chamber_store.classify_speech, the Spanish list),
and kept in esr_speeches only when on our ground; every transcript read is noted in esr_record_reads,
matched or not, so it is never read twice.

    python3 tools/esr_chamber.py [--only cn,an] [--max-docs N] [--budget-seconds S] [--dry-run]

Exit 0 all read, 3 stored what it could with gaps or documents left, 1 nothing read. The Mac Mini only:
the cloud proxy reaches none of these hosts.
"""

from __future__ import annotations

import argparse
import datetime
import html as htmlmod
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import chamber_store as cs, db, drain, es_regions_store, esr_diario  # noqa: E402
from src import filter as filt  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.pq_answers_es import pdf_text  # noqa: E402

CC = "esr"
FEED = "esr-chamber"
TAXONOMY_ES = os.path.join(ROOT, "config", "taxonomy-es.yaml")
MAX_DOCS = 40
CDX = "https://web.archive.org/cdx/search/cdx"
RAW = "https://web.archive.org/web/{ts}id_/{url}"

CN_API = "https://www.parcan.es/api/pub/{leg}/ds/texto/?format=json"
CN_LEG = 11
CN_PDF = "https://www.parcan.es/files/pub/diarios/{leg}l/{n:03d}/ds{n:03d}.pdf"
AN_BASE = "https://www.parlamentodeandalucia.es/webdinamica/portal-web-parlamento/recursosdeinformacion/diariosdesesiones/"
# The page on its own shows only the last four Diarios (14 December 2026: 5 of 16 had been read); its search
# by legislature and number range, unpaged, gives them all
AN_LIST = AN_BASE + ("plenos.do?accion=Ver+Diarios&seleccion=publicadosen&legislatura={0}&desderango=1"
                     "&hastarango=999&terminos=&sinpaginacion=1")
# The committees' Diarios: the same search on comisiones.do, comision=0 being all of them (18 December 2026)
AN_COM_LIST = AN_BASE + ("comisiones.do?accion=Ver+Diarios&seleccion=rango&legislatura={0}&comision=0&desderango=1"
                         "&hastarango=999&terminos=&sinpaginacion=1")
AN_LEG = 13
CL_PDF = "https://sirdoc.ccyl.es/sirdoc/PDF/PUBLOFI/DS/PLN/{0}L/DSPLN{0}{1:05d}A.pdf"
# the list's own pdf.do links sit at the portal's root, not under AN_BASE (11 December 2026: AN_BASE gave the
# site's error page for every Diario)
AN_PDF = "https://www.parlamentodeandalucia.es/webdinamica/portal-web-parlamento/pdf.do?tipodoc=diario&id="
AR_LIST = "https://www.cortesaragon.es/Diario-de-Sesiones.2244.0.html?&no_cache=1"
CM_BASE = "https://www.cortesclm.es/web2/paginas/"
CM_LEG = 11
# Committee sittings (18 December 2026): the same page lists them as DS(C), numbered on their own, DSCOM12xxxxx.
CL_COM_PDF = "https://sirdoc.ccyl.es/sirdoc/PDF/PUBLOFI/DS/COM/{0}L/DSCOM{0}{1:05d}A.pdf"
CL_LIST = "https://www.ccyl.es/RecursosInformacion/DiarioDeSesiones?SeriePublicacion=DS(P)"
RI_BASE = "https://www.parlamento-larioja.org/recursos-de-informacion/publicaciones-oficiales/diarios-de-sesiones/"
RI_LEG = 11
CB_HOST = "https://parlamento-cantabria.es"
CB_LIST = CB_HOST + "/actividad/publicaciones/diarios-de-sesiones?page={0}"
CB_PAGES = 30      # the XI legislature began on page 22 on 14 December 2026; the X's first page stops the reading
CB_COMMITTEE = re.compile(r"-b(?:-?fasc-?\d*)?-?\d+(?:-\d+)?$")
CB_OLD = re.compile(r"(?:a|b|c|supl|extra|fasc)-?\d?10$")
EX_BASE = "https://www.asambleaex.es/publicacionesxii/"
EX_LIST = EX_BASE + "?cat={cat}&paged={0}"      # cat=21 the plenary Diarios, cat=22 the committees' (18 December 2026)
EX_PAGES = 5
EX_PDF = "https://www.asambleaex.es/apps/publicaciones/imagen2pub.php?pub={0}DSAE{1}.PDF"
AS_BASE = "https://agoranet.jgpa.es/documentos/Diarios/PDF/"
AS_LEG = 12
IB_PREFIX = "web.parlamentib.es/repositori/PUBLICACIONS/{leg}/ple/PL-{leg:02d}-"
IB_LEG = 11
CT_HOST = "https://www.parlament.cat"
CT_DOC = CT_HOST + "/api/siapcerca/v1/document?id_document={id}"
CT_RECENT = CT_HOST + "/web/actualitat/transcripcions-ple/index.html"
CT_SEED = os.path.join(ROOT, "config", "esr-ct-diaris.json")
# The committees' transcripts before they are edited into the DSPC-C, newest first, about 20 a page; each
# sitting's own page links its PDF (19 December 2026). The edited DSPC-C are only in siap-cerca.
CT_COM_LIST = CT_HOST + "/web/documentacio/transcripcions/transcripcions-comissions/index.html?p_pagina={0}"
CT_COM_PAGES = 40
# The edited committee Diaris (DSPC-C) of the XV and XIV from 2022, with their document ids: from siap-cerca, which
# timed out or dropped the connection most of 18 and 19 December 2026, so they are kept in a file.
CT_COM_SEED = os.path.join(ROOT, "config", "esr-ct-committee-diaris.json")
CT_SEED_14 = os.path.join(ROOT, "config", "esr-ct-diaris-14.json")
GA_PREFIX = "parlamentodegalicia.es/sitios/web/BibliotecaDiarioSesions/D12"
GA_HOSTS = ("www.parlamentodegalicia.es", "parlamentodegalicia.es", "www.parlamentodegalicia.gal",
            "www.es.parlamentodegalicia.es")


def taxonomies():
    return [filt.load_taxonomy(TAXONOMY_ES, country="es")]


# Regions whose transcripts and questions are in Catalan or Valencian (11 December 2026): their text is also
# classified with config/taxonomy-ca.yaml (Chris's approved list of 12 October 2026, as tools/es_regions.py
# uses it), since the Spanish list misses "avortament", "gestació subrogada" and the like.
CATALAN_REGIONS = ("ct", "ib", "vc")
CA_VERSION = "ca-2026-12-11"      # esr_record_reads.version of a read that used the Catalan list
# region -> the esr_record_reads.version its reads must carry; an older read is read once more. 11 December
# 2026: the Catalan list (ct, ib, vc); Cantabria's sidebar PDFs (dated 2013) were read into every Diario;
# Galicia's "O señor"/"A señora" heads and Galician months were not recognised.
# 14 December 2026 (Chris: "switch on"): Galicia is also classified with the Galician list, and the Basque
# Country and Navarre with the Basque list (docs/keyword-taxonomy-gl.md, -eu.md, unmeasured drafts mirroring
# the Catalan list); every transcript of theirs read before is read once more.
GALICIAN_REGIONS = ("ga",)
BASQUE_REGIONS = ("pv", "nc")
GL_VERSION = "gl-2026-12-14"
EU_VERSION = "eu-2026-12-14"
OFFICERS = "officers-2026-12-14"      # the acting chair's words no longer follow the deputy's
# 15 December 2026: ministers' heads broken over two lines were missed, and their words went to the speaker before.
# In the current legislature's 234 Diarios of three of them: 388 turns (ib), 253 (as), 145 (md); cm, 26 in 19.
HEADS = "heads-2026-12-15"
JOINED = {"ib", "as", "md", "cm"}
REREAD = {"as": HEADS, "md": HEADS, "cm": HEADS, "ct": "ct-2026-12-15", "ib": HEADS, "vc": "vc-2026-12-13", "cb": "cb-2026-12-11", "ga": GL_VERSION,
          "pv": EU_VERSION, "nc": OFFICERS, "ri": OFFICERS, "ar": "ar-2026-12-15", "cl": "cl-2026-12-14"}
# Dated by a paper on the agenda, or not at all, until 15 December 2026: of 377 checked against their covers, these 13.
REDATED = {"ct:14-DSPC-P-061", "ct:14-DSPC-P-069", "ct:DSPC-P-049", "ct:DSPC-P-116", "ga:D110097", "ga:D110103",
           "ga:D110112", "ga:D110114", "ga:D110116", "ga:D110120", "ga:D110128", "ga:D110132", "ga:D120035"}
TAXONOMY_CA = os.path.join(ROOT, "config", "taxonomy-ca.yaml")
TAXONOMY_GL = os.path.join(ROOT, "config", "taxonomy-gl.yaml")
TAXONOMY_EU = os.path.join(ROOT, "config", "taxonomy-eu.yaml")
_LISTS = {}


def wanted(doc_id, region):
    """The reader's version a transcript must have been read by, or None when any will do."""
    version = REREAD.get(region)
    return version + "+cover" if version and doc_id in REDATED else version


def _extra(path):
    if path not in _LISTS:
        _LISTS[path] = filt.load_taxonomy(path, country="es") if os.path.exists(path) else None
    return _LISTS[path]


def regional_list(region):
    """The regional-language list a region's text is also classified with, or None."""
    if region in CATALAN_REGIONS:
        return TAXONOMY_CA
    if region in GALICIAN_REGIONS:
        return TAXONOMY_GL
    if region in BASQUE_REGIONS:
        return TAXONOMY_EU
    return None


def taxes_for(taxes, region):
    path = regional_list((region or "").split("-")[0])
    extra = _extra(path) if path else None
    return list(taxes) + [extra] if extra else taxes


class Ctx:
    def __init__(self, conn, client, taxes, today, budget, max_docs, dry_run=False, log=print):
        self.conn, self.client, self.taxes, self.today = conn, client, taxes, today
        self.budget, self.max_docs, self.dry_run, self.log = budget, max_docs, dry_run, log
        self.docs = self.turns = self.speeches = self.gaps = self.left = 0
        self.past = False          # a legislature never read before: broken heads are put back together

    def lines(self, raw):
        lines = _pdf_lines(raw)
        return esr_diario.join_heads(lines) if self.past else lines

    def gap(self, detail):
        self.gaps += 1
        self.log("  [gap] esr-chamber: " + detail)
        if not self.dry_run:
            self.conn.execute("INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?,?,?)",
                              (self.today, FEED, detail[:300]))

    def done(self, doc_id):
        row = self.conn.execute("SELECT version FROM esr_record_reads WHERE doc_id=? AND status='read'",
                                (doc_id,)).fetchone()
        if row is None:
            return False
        # a transcript read before its region's reader was fixed is read once more (REREAD)
        want = wanted(doc_id, doc_id.split(":", 1)[0])
        return want is None or row[0] == want


def store_doc(ctx, region, doc_id, date, url, lines, version=None, turns=None):
    """Cut one transcript into turns, keep the turns on our ground, note the read. Returns speeches kept."""
    if turns is None:
        turns = (esr_diario.joined_turns if region in JOINED and not ctx.past else esr_diario.turns)(lines)
    kept, title_cache = 0, {}
    taxes = taxes_for(ctx.taxes, region)
    if version is None:
        version = wanted(doc_id, region)
    chars = sum(len(t["text"]) for t in turns)
    for n, t in enumerate(turns, 1):
        if t["role"] == "chair":
            continue
        debate = t["debate"]
        if debate not in title_cache:
            title_cache[debate] = cs.classify_title(taxes, debate or "")
        match = cs.classify_speech(taxes, t["text"], title_cache[debate])
        speech_id = "{0}#{1}".format(doc_id, t.get("id") or n)
        if match.areas:
            kept += 1
        elif not (t.get("id") and ctx.conn.execute("SELECT 1 FROM esr_speeches WHERE speech_id=?",
                                                   (speech_id,)).fetchone()):
            continue                # else: stored before with someone else's words in it; corrected, never deleted
        if ctx.dry_run:
            continue
        cs.store_speech(ctx.conn, CC, {
            "speech_id": speech_id, "doc_id": doc_id, "date": date, "chamber": region,
            "debate_id": cs.short_id(doc_id, debate), "debate": debate, "speaker": t["speaker"], "party": None,
            "role": t["role"], "person_id": None, "text": t["text"], "url": url,
            "title_areas": sorted(title_cache[debate].areas or [])}, match, ctx.today)
    if not ctx.dry_run:
        if date:      # a re-read corrects the date of every speech stored from this transcript before
            ctx.conn.execute("UPDATE esr_speeches SET date=? WHERE doc_id=? AND (date IS NULL OR date<>?)",
                             (date, doc_id, date))
        cs.mark_read(ctx.conn, CC, doc_id, "speeches", date, version, len(turns), kept, chars, ctx.today)
        if date:      # and of the read itself (mark_read keeps a row's first date)
            ctx.conn.execute("UPDATE esr_record_reads SET date=? WHERE doc_id=? AND (date IS NULL OR date<>?)",
                             (date, doc_id, date))
        ctx.conn.commit()
    ctx.docs += 1
    ctx.turns += len(turns)
    ctx.speeches += kept
    return kept


def _pdf_lines(raw):
    return pdf_text(raw).splitlines()


def ar_date(doc_id):
    """The first day in an Aragón file name (DSCA_33_Pleno_2024-11-27y28.pdf), or None: the text's first date can
    be another sitting's."""
    m = re.search(r"_(20\d\d)-(\d{1,2})-(\d{1,2})", doc_id)
    return "{0}-{1:02d}-{2:02d}".format(m.group(1), int(m.group(2)), int(m.group(3))) if m else None


def read_pdfs(ctx, region, items, cut=None, date_of=lambda doc_id: None):
    """items: [(doc_id, url)], newest first. Each unread one fetched, read, noted. `cut`: the region's own
    way of cutting lines into turns."""
    todo = [(d, u) for d, u in items if not ctx.done(d)]
    for doc_id, url in todo[:ctx.max_docs]:
        if ctx.budget.exhausted():
            break
        try:
            raw = ctx.client.get_bytes(url, FEED, re.sub(r"[^A-Za-z0-9.-]+", "-", doc_id)[:80])
        except FetchError as e:
            ctx.gap("{0} {1}: {2}".format(region, doc_id, str(e)[:120]))
            continue
        lines = ctx.lines(raw)
        if not lines:
            ctx.gap("{0} {1}: no text in the PDF".format(region, doc_id))
            continue
        store_doc(ctx, region, doc_id, date_of(doc_id) or esr_diario.first_date("\n".join(lines[:200])), url, lines,
                  turns=cut(lines) if cut else None)
    ctx.left += max(0, len([d for d, _ in todo if not ctx.done(d)]))


# --- the parliaments ---------------------------------------------------------------------------------

def canarias(ctx, leg=CN_LEG, since=""):
    url = CN_API.format(leg=leg)
    try:
        data = ctx.client.get_json(url, FEED, "cn-ds-{0}".format(leg), timeout=600)
    except (FetchError, ValueError) as e:
        ctx.gap("cn: the Diarios' API did not answer ({0})".format(str(e)[:120]))
        return
    docs = data if isinstance(data, list) else (data or {}).get("results") or []
    for d in sorted(docs, key=lambda x: x.get("f_publicacion") or "", reverse=True):
        doc_id = "cn:ds-{0}-{1}".format(d.get("legislatura") or leg, d.get("n_ds") or d.get("id_ds"))
        if ctx.done(doc_id) or (d.get("f_publicacion") or "") < since:
            continue
        if ctx.budget.exhausted():
            ctx.left += 1
            continue
        paras = [p.get("texto") or "" for p in sorted(d.get("parrafos") or [],
                                                      key=lambda p: (p.get("n_linea") or 0))]
        store_doc(ctx, "cn", doc_id, d.get("f_publicacion"), url, paras)
    numbers = [int(n) for n in (str(d.get("n_ds") or "") for d in docs) if n.isdigit()]
    if leg == CN_LEG and numbers:
        canarias_unlisted(ctx, leg, max(numbers) + 1)


CN_OFFICE = r"(?:vice)?(?:president|consejer|secretari)[^\W\d_]+"
CN_NAME = r"[A-Z\u00c1\u00c9\u00cd\u00d3\u00da\u00d1][^\W\d_]+(?:[ -](?:de|del|la|las|los|y|e|[A-Z\u00c1\u00c9\u00cd\u00d3\u00da\u00d1][^\W\d_]+))*"
CN_HEAD = re.compile(r"^\s*(El|La) (se\u00f1ora?) (" + CN_OFFICE + r"[^:.;()]{0,150}?|" + CN_NAME + r")\.?\s*(\([^)]{3,80}\))?(?:\s*\(desde [^)]*\))?\s*: ?(.*)$")
CN_BROKEN = re.compile(r"^\s*(?:El|La) se\u00f1ora? " + CN_OFFICE + r"[^:;]*$")
CN_PAGE = re.compile(r"^\s*(?:Diario de Sesiones del Parlamento de Canarias|\d{1,2} de [a-z]+ de 20\d\d|N\u00fam\. \d+ ?/ ?\d+|\d+ ?/ ?N\u00fam\. \d+)\s*$")


def cn_lines(lines):
    """The PDF prints a speaker's name in ordinary case ('El se\u00f1or Barrag\u00e1n Cabrera: Gracias'), the API in capitals,
    which the shared splitter reads. A minister's long title runs over two or three lines; pages' running heads go."""
    lines = [re.sub(r"^\s*[\u00b7\u2022\u02d9]\s*(?=\d{1,2}L/)", "", " ".join(x.split())) for x in lines if not CN_PAGE.match(x)]
    out, k = [], 0
    while k < len(lines):
        line, used = lines[k], 1
        if CN_BROKEN.match(line):
            for more in (2, 3):
                joined = " ".join(lines[k:k + more])
                if CN_HEAD.match(joined):
                    line, used = joined, more
                    break
        elif re.match(r"\d{1,2}L/\S+ ", line):      # an item's title: up to the next speaker, blank line or full stop
            while (not line.endswith(".") and used < 8 and k + used < len(lines) and lines[k + used]
                   and not re.match(r"(?:El|La) se\u00f1ora? |\(|\d{1,2}L/\S+ ", lines[k + used])):
                line, used = line + " " + lines[k + used], used + 1
        m = CN_HEAD.match(line)
        out.append("{0} {1} {2}{3}: {4}".format(m.group(1), m.group(2), m.group(3).upper(),
                                                 " " + m.group(4) if m.group(4) else "", m.group(5)) if m else line)
        k += used
    return out


def canarias_unlisted(ctx, leg, first):
    """The Diarios after the last one the API gives, as PDFs at their usual address: number 119 (13 May 2026) was put
    there on 30 September 2026 and is on no list of the site's (15 December 2026). The first one missing ends it."""
    for n in range(first, first + 60):
        doc_id, url = "cn:ds-{0}-{1}".format(leg, n), CN_PDF.format(leg=leg, n=n)
        if ctx.done(doc_id):
            continue
        if ctx.budget.exhausted():
            ctx.left += 1
            return
        try:
            raw = ctx.client.get_bytes(url, FEED, doc_id.replace(":", "-") + "-pdf")
        except FetchError as e:
            if not cs.not_found(e):
                ctx.gap("cn {0}: {1}".format(doc_id, str(e)[:120]))
            return
        lines = cn_lines(_pdftotext(raw))          # pypdf breaks the words ('Gusta vo')
        if not lines:
            ctx.gap("cn {0}: no text in the PDF".format(doc_id))
            continue
        store_doc(ctx, "cn", doc_id, esr_diario.cover_date("\n".join(_pdftotext(raw)[:400]))
                  or esr_diario.first_date("\n".join(lines[:200])), url, lines)


def parse_an_list(page):
    """[(doc_id, url)] from plenos.do: each Diario's pdf.do?tipodoc=diario&id=N, newest first."""
    out, seen = [], set()
    for m in re.finditer(r"pdf\.do\?tipodoc=diario&(?:amp;)?id=(\d+)", page or ""):
        if m.group(1) not in seen:
            seen.add(m.group(1))
            out.append(("an:diario-" + m.group(1), AN_PDF + m.group(1)))
    return out


def andalucia(ctx, leg=AN_LEG, committees=False):
    kind = "committee" if committees else "plenary"
    try:
        page = ctx.client.get_text((AN_COM_LIST if committees else AN_LIST).format(leg), FEED,
                                   "an-{0}-{1}".format("comisiones" if committees else "plenos", leg), timeout=120)
    except FetchError as e:
        ctx.gap("an: the {0} Diarios list did not answer ({1})".format(kind, str(e)[:120]))
        return
    items = parse_an_list(page)
    if not items:
        ctx.gap("an: the list of {0} Diarios of legislature {1} came back empty".format(kind, leg))
    read_pdfs(ctx, "an", items)


def parse_ar_list(page):
    """[(doc_id, url)] of the plenary Diarios (DSCA_<n>_Pleno_<date>.pdf) on Diario-de-Sesiones.2244."""
    out, seen = [], set()
    for m in re.finditer(r'href="(https://bases\.cortesaragon\.es/[^"]+?/\$File/([^"]+?\.pdf))"', page or ""):
        url, name = htmlmod.unescape(m.group(1)).replace("\\", "/"), htmlmod.unescape(m.group(2))
        # a plenary is DSCA_<n>, with or without "Pleno"; a committee is DSCA_A-<n>
        if not re.search(r"pleno|plenaria|^DSCA[_ ]+\d+(?!\d)", name, re.I) or name in seen:
            continue
        seen.add(name)
        out.append(("ar:" + name, urllib.parse.quote(url, safe=":/$()?&=%")))
    return out


AR_PAST = "https://www.cortesaragon.es/{0}-Legislatura.{1}.0.html?&no_cache=1"


def aragon(ctx, url=AR_LIST, slug="ar-diarios", since="", until="2999"):
    """`since`, `until`: the years wanted, read from the file name's date (the page of the XI shows the XII's too)."""
    try:
        page = ctx.client.get_text(url, FEED, slug)
    except FetchError as e:
        ctx.gap("ar: the Diarios list did not answer ({0})".format(str(e)[:120]))
        return
    items = [(d, u) for d, u in parse_ar_list(page)
             if not since or since <= (ar_date(d) or since)[:4] <= until]
    if since and not items:
        ctx.gap("ar: the list of an earlier legislature came back empty ({0})".format(url))
    read_pdfs(ctx, "ar", items, cut=esr_diario.officer_turns, date_of=ar_date)


def parse_cl_list(page, series="DS(P)"):
    """[(doc_id, url)] of the plenary Diarios (DS(P)), or of the committees' (DS(C)), in the JSON the Cortes de Castilla y León's
    Diario page carries; the PDFs are on sirdoc.ccyl.es. Newest first."""
    out, seen = [], set()
    for m in re.finditer(r'\{"PublicacionId":.*?"Sumario":"[^"]*"\}', page or ""):
        try:
            item = json.loads(m.group(0))
        except ValueError:
            continue
        ref, link = item.get("Referencia") or "", item.get("EnlacePDF") or ""
        if item.get("SeriePublicacion") != series or not ref or not link or ref in seen:
            continue
        seen.add(ref)
        url = link.split("#")[0].replace("\\", "/")
        out.append(("cl:" + ref, url, int(item.get("NumeroPublicacion") or 0),
                    int(item.get("Legislatura") or 0)))
    out.sort(key=lambda x: (x[3], x[2]), reverse=True)
    return [(d, u) for d, u, _, _ in out]


def castilla_leon(ctx):
    try:
        page = ctx.client.get_text(CL_LIST, FEED, "cl-diarios")
    except FetchError as e:
        ctx.gap("cl: the Diarios list did not answer ({0})".format(str(e)[:120]))
        return
    read_pdfs(ctx, "cl", parse_cl_list(page), cut=esr_diario.castilla_leon_turns)
    read_pdfs(ctx, "cl", parse_cl_list(page, "DS(C)"), cut=esr_diario.castilla_leon_turns)


def castilla_leon_committees(ctx, leg):
    """Every committee sitting of a legislature, by number: the list page carries only the newest."""
    numbered(ctx, "cl", lambda n: "cl:DSCOM{0}{1:05d}".format(leg, n), lambda n: CL_COM_PDF.format(leg, n),
             last=2000, misses_end=30, cut=esr_diario.castilla_leon_turns)     # numbers are skipped in runs of 20 or more


def castilla_leon_past(ctx, leg=11):
    """A legislature before this one: its list is no longer on the Diario page, but the PDFs keep their
    numbered addresses."""
    numbered(ctx, "cl", lambda n: "cl:DSPLN{0}{1:05d}".format(leg, n), lambda n: CL_PDF.format(leg, n),
             cut=esr_diario.castilla_leon_turns)


def numbered(ctx, region, doc_id_of, url_of, first=1, last=400, misses_end=3, cut=None):
    """Diarios numbered from `first`, with no list page: each unread number is asked in turn, and
    `misses_end` missing in a row end the legislature."""
    misses, fetched = 0, 0
    for n in range(first, last + 1):
        doc_id, url = doc_id_of(n), url_of(n)
        if ctx.done(doc_id):
            misses = 0
            continue
        if fetched >= ctx.max_docs or ctx.budget.exhausted():
            ctx.left += 1
            return
        try:
            raw = ctx.client.get_bytes(url, FEED, doc_id.replace(":", "-"))
        except FetchError as e:
            if cs.not_found(e):
                misses += 1
                if misses >= misses_end:
                    return
                continue
            ctx.gap("{0} {1}: {2}".format(region, doc_id, str(e)[:120]))
            continue
        if not raw.lstrip()[:5].startswith(b"%PDF"):
            # past the last Diario Castilla-La Mancha answers 200 with its home page (11 December 2026):
            # a reply that isn't a PDF is a missing number, not a gap
            misses += 1
            if misses >= misses_end:
                return
            continue
        misses, fetched = 0, fetched + 1
        lines = ctx.lines(raw)
        if not lines:
            ctx.gap("{0} {1}: no text in the PDF".format(region, doc_id))
            continue
        store_doc(ctx, region, doc_id, esr_diario.first_date("\n".join(lines[:200])), url, lines,
                  turns=cut(lines) if cut else None)


def castilla_la_mancha(ctx, leg=CM_LEG, first=1, last=400):
    """The plenary Diarios are numbered from 001 (the list page's own address was not found by the
    scoping): each unread number is asked in turn, and three missing in a row end the legislature."""
    numbered(ctx, "cm", lambda n: "cm:{0}-{1:03d}".format(leg, n),
             lambda n: CM_BASE + "publicaciones/diario/pleno/pleno{0}/pdf/{1:03d}.pdf".format(leg, n), first, last)


CM_COM_LIST = CM_BASE + "cdiario.php?crono=1&tipo=comisiones"


def parse_cm_committees(page):
    """[(doc_id, url, date)] of the Cortes de Castilla-La Mancha's committee Diarios, newest first, from the
    chronological list (22 December 2026: 95 of the XI). Rows the page has commented out are left out."""
    page = re.sub(r"<!--.*?-->", "", page or "", flags=re.S)
    out = {}
    for m in re.finditer(r'<div align="center">(\d\d)-(\d\d)-(\d{4})</div></td>\s*<td>\s*<a href="'
                         r'(publicaciones/diario/comision/comision(\d+)/pdf/([^"/]+)\.pdf)"', page):
        doc_id = "cm:{0}C{1}".format(m.group(5), m.group(6))
        out[doc_id] = (doc_id, CM_BASE + m.group(4), "{0}-{1}-{2}".format(m.group(3), m.group(2), m.group(1)))
    return sorted(out.values(), key=lambda r: (r[2], r[0]), reverse=True)


def castilla_la_mancha_committees(ctx):
    """The committee Diarios, from their chronological list: each read with the date the list gives it."""
    try:
        page = ctx.client.get_text(CM_COM_LIST, FEED, "cm-committees")
    except FetchError as e:
        ctx.gap("cm: the committee list: {0}".format(str(e)[:120]))
        return
    rows = parse_cm_committees(page)
    if not rows:
        ctx.gap("cm: the committee list has no Diarios")
        return
    dates = {d: date for d, _, date in rows}
    read_pdfs(ctx, "cm", [(d, u) for d, u, _ in rows], date_of=dates.get)


def asturias_committees(ctx, leg=AS_LEG, first=1, last=1500):
    """The Junta General's committee Diarios, a series of their own on the same host: 12C001.pdf upwards
    (18 December 2026)."""
    numbered(ctx, "as", lambda n: "as:{0}C{1:03d}".format(leg, n),
             lambda n: AS_BASE + "{0}C{1:03d}.pdf".format(leg, n), first, last, misses_end=10)


def asturias(ctx, leg=AS_LEG, first=1, last=400):
    """The Junta General's plenary Diarios on its document host (agoranet.jgpa.es, open; www.jgpa.es
    puts a browser check in front of its pages, which we never answer): 12J001.pdf upwards."""
    numbered(ctx, "as", lambda n: "as:{0}J{1:03d}".format(leg, n),
             lambda n: AS_BASE + "{0}J{1:03d}.pdf".format(leg, n), first, last)


def pdf_link(page, base):
    """The PDF a landing page offers: a link ending .pdf, or a Plone @@download/file link."""
    m = re.search(r'href="([^"]+?(?:\.pdf|@@download/file[^"]*|@@display-file/file[^"]*))"', page or "", re.I)
    return urllib.parse.urljoin(base, htmlmod.unescape(m.group(1))) if m else None


def la_rioja(ctx, leg=RI_LEG, first=1, last=300):
    """The plenary Diarios are pages dspr-<leg>-<n> numbered from 1 (scoped 11 December 2026): each
    answers with the PDF itself or a page that links it. Three missing in a row end the legislature."""
    misses, fetched = 0, 0
    for n in range(first, last + 1):
        doc_id = "ri:dspr-{0}-{1}".format(leg, n)
        url = RI_BASE + "dspr-{0}-{1}".format(leg, n)
        if ctx.done(doc_id):
            misses = 0
            continue
        if fetched >= ctx.max_docs or ctx.budget.exhausted():
            ctx.left += 1
            return
        try:
            raw = ctx.client.get_bytes(url, FEED, "ri-dspr-{0}-{1}".format(leg, n))
            if not raw[:5].startswith(b"%PDF"):
                link = pdf_link(raw.decode("utf-8", "replace"), url)
                if not link:
                    ctx.gap("ri {0}: no PDF on the page".format(doc_id))
                    continue
                url = link
                raw = ctx.client.get_bytes(url, FEED, "ri-dspr-{0}-{1}-pdf".format(leg, n))
        except FetchError as e:
            if cs.not_found(e):
                misses += 1
                if misses >= 3:
                    return
                continue
            ctx.gap("ri {0}: {1}".format(doc_id, str(e)[:120]))
            continue
        if not raw.lstrip()[:5].startswith(b"%PDF"):
            # past the last Diario Castilla-La Mancha answers 200 with its home page (11 December 2026):
            # a reply that isn't a PDF is a missing number, not a gap
            misses += 1
            if misses >= 3:
                return
            continue
        misses, fetched = 0, fetched + 1
        lines = ctx.lines(raw)
        if not lines:
            ctx.gap("ri {0}: no text in the PDF".format(doc_id))
            continue
        store_doc(ctx, "ri", doc_id, esr_diario.first_date("\n".join(lines[:200])), url, lines,
                  turns=esr_diario.officer_turns(lines))


def parse_cb_list(page, committees=False):
    """[(doc_id, url)] of the plenary Diarios (Serie A) on the Parlamento de Cantabria's list, or with
    `committees` of the committee series (Serie B, "-b11", "-b-fasc211"); the legislature before this one
    ("-a10") is left out. Newest first, as listed."""
    out, seen = [], set()
    for m in re.finditer(r'href="(/publicaciones/diariodesesion/(diario-de-sesion-n(?:o|º|%C2%BA)-[^"/?#]+))"',
                         page or "", re.I):
        slug = re.sub(r"-n(?:º|%C2%BA)-", "-no-", m.group(2), flags=re.I)
        if bool(CB_COMMITTEE.search(slug)) != committees or CB_OLD.search(slug) or slug in seen:
            continue
        seen.add(slug)
        out.append(("cb:" + slug, CB_HOST + m.group(1)))
    return out


# Files linked from the sidebar of every Cantabria Diario page, not part of the Diario (11 December 2026)
CB_SIDEBAR = re.compile(r"/(?:Subsidiariedad|Gu[ií]a(?:%20|[ _+])*SBAD)[^/]*\.pdf$", re.I)


def pdf_links(page, base):
    out = []
    for m in re.finditer(r'href="([^"]+?\.pdf)(?:[?#][^"]*)?"', page or "", re.I):
        u = urllib.parse.urljoin(base, htmlmod.unescape(m.group(1)))
        if u not in out and not CB_SIDEBAR.search(u):
            out.append(u)
    return out


def stale_dates(ctx, region):
    """Doc ids of the region stored with no date or one before 2019: read again, their speeches' date is
    corrected (store_doc)."""
    if not ctx.dry_run:       # a doc whose speeches are dated needs no reading again: their date, offline
        ctx.conn.execute("UPDATE esr_record_reads SET date=(SELECT MAX(s.date) FROM esr_speeches s WHERE "
                         "s.doc_id=esr_record_reads.doc_id AND s.date >= '2019') WHERE doc_id LIKE ? AND "
                         "(date IS NULL OR date < '2019') AND EXISTS (SELECT 1 FROM esr_speeches s WHERE "
                         "s.doc_id=esr_record_reads.doc_id AND s.date >= '2019')", (region + ":%",))
    return {r[0] for r in ctx.conn.execute("SELECT doc_id FROM esr_record_reads WHERE doc_id LIKE ? "
                                           "AND (date IS NULL OR date < '2019')", (region + ":%",))}


def cantabria(ctx, pages=CB_PAGES, committees=False):
    """Each Diario's page links one PDF per item of business: all are read as one document."""
    items = []
    for n in range(pages):
        try:
            page = ctx.client.get_text(CB_LIST.format(n), FEED, "cb-diarios-{0}".format(n))
        except FetchError as e:
            ctx.gap("cb: the Diarios list page {0} did not answer ({1})".format(n, str(e)[:120]))
            break
        got = parse_cb_list(page, committees)
        if not got and not (parse_cb_list(page, not committees) if committees else
                            re.search(r'/diario-de-sesion-[^"]*-b(?:-?fasc-?\d*)?11\b', page)):
            break       # a page of the other series only is passed over; one of the legislature before ends it
        items += [i for i in got if i not in items]
    # 22 December 2026: 65 Diarios read on 11 December were stored under a law's date (29 April 2013); a
    # Diario stored before 2019 is read again, which corrects its speeches' date
    stale = stale_dates(ctx, "cb")
    todo = [(d, u) for d, u in items if not ctx.done(d) or d in stale]
    for doc_id, url in todo[:ctx.max_docs]:
        if ctx.budget.exhausted():
            break
        try:
            links = pdf_links(ctx.client.get_text(url, FEED, doc_id.replace(":", "-")[:80]), url)
            lines = []
            for i, link in enumerate(links):
                lines += _pdf_lines(ctx.client.get_bytes(link, FEED, "{0}-{1}".format(doc_id.replace(":", "-")[:70], i)))
        except FetchError as e:
            ctx.gap("cb {0}: {1}".format(doc_id, str(e)[:120]))
            continue
        if not lines:
            ctx.gap("cb {0}: no text in its PDFs".format(doc_id))
            continue
        store_doc(ctx, "cb", doc_id, esr_diario.first_date("\n".join(lines[:200])), url, lines)
    ctx.left += len([d for d, _ in todo if not ctx.done(d)])


def cantabria_past(ctx, since="2022-01-01", first_page=20, pages=25):
    """The X legislature's plenary Diarios (2019-2023: "-a10", "-fasc110"), listed after the XI's, newest
    first, read back to `since` (22 December 2026: nothing of Cantabria before June 2023 had been read)."""
    items, found = [], False
    for n in range(first_page, first_page + pages):
        try:
            page = ctx.client.get_text(CB_LIST.format(n), FEED, "cb-diarios-{0}".format(n))
        except FetchError as e:
            ctx.gap("cb: the Diarios list page {0} did not answer ({1})".format(n, str(e)[:120]))
            break
        got = []
        for m in re.finditer(r'href="(/publicaciones/diariodesesion/(diario-de-sesion-n(?:o|º|%C2%BA)-[^"/?#]+))"',
                             page or "", re.I):
            slug = re.sub(r"-n(?:º|%C2%BA)-", "-no-", m.group(2), flags=re.I)
            if CB_OLD.search(slug) and not CB_COMMITTEE.search(slug) and ("cb:" + slug) not in [i[0] for i in items]:
                got.append(("cb:" + slug, CB_HOST + m.group(1)))
        if found and not got and not re.search(r'/diario-de-sesion-[^"]*10\b', page or ""):
            break       # past the X: the IX's pages
        found = found or bool(got)
        items += got
    todo = [(d, u) for d, u in items if not ctx.done(d)]
    for doc_id, url in todo[:ctx.max_docs]:
        if ctx.budget.exhausted():
            break
        try:
            links = pdf_links(ctx.client.get_text(url, FEED, doc_id.replace(":", "-")[:80]), url)
            lines = []
            for i, link in enumerate(links):
                lines += _pdf_lines(ctx.client.get_bytes(link, FEED, "{0}-{1}".format(doc_id.replace(":", "-")[:70], i)))
        except FetchError as e:
            ctx.gap("cb {0}: {1}".format(doc_id, str(e)[:120]))
            continue
        if not lines:
            ctx.gap("cb {0}: no text in its PDFs".format(doc_id))
            continue
        date = esr_diario.first_date("\n".join(lines[:200]))
        if date and date < since:
            todo = todo[:todo.index((doc_id, url))]      # older ones are before `since` too: not left
            break
        store_doc(ctx, "cb", doc_id, date, url, lines)
    ctx.left += len([d for d, _ in todo if not ctx.done(d)])


def html_lines(page):
    """A page's text, one line per block, scripts and styles dropped."""
    body = re.sub(r"(?is)<(script|style)\b.*?</\1>", "", page or "")
    body = re.sub(r"(?i)<br\s*/?>|</(p|div|h\d|li|tr)>", "\n", body)
    text = htmlmod.unescape(re.sub(r"<[^>]+>", "\n", body))
    return [ln.strip() for ln in text.split("\n") if ln.strip()]


def parse_ex_list(page):
    """[(doc_id, url)] of the posts (?p=N) on the Asamblea de Extremadura's plenary Diario list."""
    out = []
    for m in re.finditer(r'href="(?:https://www\.asambleaex\.es)?/publicacionesxii/\?p=(\d+)"', page or ""):
        item = ("ex:p-" + m.group(1), EX_BASE + "?p=" + m.group(1))
        if item not in out:
            out.append(item)
    return out


def extremadura(ctx, pages=EX_PAGES, cat=21):
    """The XII's plenary Diarios (cat=21), or with cat=22 its committee Diarios, are posts whose body is the
    whole Diario as HTML."""
    items = []
    for n in range(1, pages + 1):
        try:
            got = parse_ex_list(ctx.client.get_text(EX_LIST.format(n, cat=cat), FEED,
                                                    "ex-{0}-{1}".format("diarios" if cat == 21 else "cat{0}".format(cat), n)))
        except FetchError as e:
            if n == 1 or not cs.not_found(e):
                ctx.gap("ex: the Diarios list page {0} did not answer ({1})".format(n, str(e)[:120]))
            break
        new = [i for i in got if i not in items]
        if not new:
            break
        items += new
    todo = [(d, u) for d, u in items if not ctx.done(d)]
    for doc_id, url in todo[:ctx.max_docs]:
        if ctx.budget.exhausted():
            break
        try:
            lines = html_lines(ctx.client.get_text(url, FEED, doc_id.replace(":", "-")))
        except FetchError as e:
            ctx.gap("ex {0}: {1}".format(doc_id, str(e)[:120]))
            continue
        if not lines:
            ctx.gap("ex {0}: no text".format(doc_id))
            continue
        head = next((i for i, ln in enumerate(lines) if re.match(r"DSAE\b|Sesi[oó]n plenaria|Comisi[oó]n\b", ln, re.I)), 0)
        lines = lines[head:]
        store_doc(ctx, "ex", doc_id, esr_diario.first_date("\n".join(lines[:300])), url, lines)
    ctx.left += len([d for d, _ in todo if not ctx.done(d)])


def extremadura_past(ctx, leg, first=1):
    """The legislatures before the XII are PDFs on the publications application, by number."""
    numbered(ctx, "ex", lambda n: "ex:{0}DSAE{1}".format(leg, n), lambda n: EX_PDF.format(leg, n), first, misses_end=5)


def parse_cdx(text):
    out = []
    for line in (text or "").splitlines():
        parts = line.split()
        if len(parts) >= 2 and re.match(r"^\d{14}$", parts[0]):
            out.append((parts[0], parts[1]))
    return out


# Galicia's Diarios since about September 2025 write a head without señor/señora ("O PRESIDENTE:",
# "JOSÉ RAMÓN GÓMEZ BESTEIRO:", "A CONSELLEIRA DO MEDIO RURAL (María José Gómez Rodríguez):"). Galicia only:
# such a line is rewritten to the older form the shared splitter reads.
_GA_CAPS = "A-ZÁÉÍÓÚÑÜÇ"
GA_NEW_HEAD = re.compile(r"^\s*(?:(?:O|A)\s+)?(?P<name>[" + _GA_CAPS + r"][" + _GA_CAPS + r" .'’\-]{2,78}[" + _GA_CAPS
                         + r".])\s*(?P<paren>\([^)]{2,80}\))?\s*:\s*(?P<rest>.*)$")


def ga_lines(lines):
    out = []
    for line in lines:
        m = GA_NEW_HEAD.match(line or "")
        if m and not re.search(r"\d", m.group("name")) and not esr_diario.HEAD.match(line):
            line = "O señor {0} {1}: {2}".format(m.group("name"), m.group("paren") or "", m.group("rest")).replace("  ", " ")
        out.append(line)
    return out


def ga_captures(rows, leg=12):
    """{doc_id: [wayback raw url, newest capture first]} of Galicia's Diarios D12NNNN.pdf."""
    caps = {}
    for ts, url in rows:
        m = re.search(r"/BibliotecaDiarioSesions/(D%d\d{3,5})\.pdf$" % leg, url, re.I)
        if m:
            caps.setdefault("ga:" + m.group(1).upper(), set()).add((ts, url))
    return {k: [RAW.format(ts=t, url=u) for t, u in sorted(v, reverse=True)] for k, v in caps.items()}


def _pdftotext(raw):
    if not shutil.which("pdftotext"):
        return []
    out = subprocess.run(["pdftotext", "-", "-"], input=raw, capture_output=True, timeout=120)
    return out.stdout.decode("utf-8", "replace").split("\n")


def cover_date(raw, lines):
    """pypdf may give a cover's lines after the agenda's, and then a paper's date came first: pdftotext keeps the order."""
    return esr_diario.cover_date("\n".join(_pdftotext(raw)[:400])) or esr_diario.first_date("\n".join(lines[:200]))


def spaced_out(turns):
    """Some 2022 Diarios give 'PR ESID EN T E': no word of such a text can be trusted."""
    names = [t["speaker"] for t in turns]
    return bool(names) and sum(len(n.split()) >= 4 and sum(len(w) < 3 for w in n.split()) * 2 >= len(n.split())
                               for n in names) * 2 > len(names)


def ga_items(rows):
    """[(doc_id, wayback raw url)] of Galicia's Diarios D12NNNN.pdf, the newest capture of each, newest issue first."""
    caps = ga_captures(rows)
    return [(k, caps[k][0]) for k in sorted(caps, reverse=True)]


def galicia(ctx, leg=12, first=0):
    rows = []
    for host in GA_HOSTS:
        q = urllib.parse.urlencode([("url", host + "/sitios/web/BibliotecaDiarioSesions/D{0}".format(leg)), ("matchType", "prefix"),
                                    ("filter", "statuscode:200"), ("fl", "timestamp,original")])
        try:
            rows += parse_cdx(ctx.client.get_text(CDX + "?" + q, FEED, "ga-wayback-cdx-" + ("" if leg == 12 else "{0}-".format(leg)) + host,
                                                  timeout=180))
        except FetchError as e:
            ctx.gap("ga: Wayback index for {0}: {1}".format(host, str(e)[:120]))
    caps = ga_captures(rows, leg)
    # 22 December 2026: 58 Diarios read on 14 December were stored with no date (365 speeches); today's
    # reader finds it on the cover, so they are read again
    stale = stale_dates(ctx, "ga")
    todo = [k for k in sorted(caps, reverse=True) if int(k[-4:]) >= first and (not ctx.done(k) or k in stale)]
    for doc_id in todo[:ctx.max_docs]:
        if ctx.budget.exhausted():
            break
        lines, url, err = [], None, None
        for url in caps[doc_id][:3]:          # a capture cut short has no text: the next older one
            try:
                raw = ctx.client.get_bytes(url, FEED, re.sub(r"[^A-Za-z0-9.-]+", "-", doc_id)[:80])
            except FetchError as e:
                err = e
                continue
            lines = ctx.lines(raw)
            if lines:
                break
        if not lines:
            ctx.gap("ga {0}: {1}".format(doc_id, str(err)[:120] if err else "no text in any capture"))
            continue
        turns = esr_diario.turns(ga_lines(lines))
        if spaced_out(turns):                 # pdftotext reads what pypdf gives as 'PR ESID EN T E'
            lines = esr_diario.join_heads(_pdftotext(raw))
            turns = esr_diario.turns(ga_lines(lines))
        if not turns or spaced_out(turns):
            ctx.gap("ga {0}: the PDF's letters come out spaced apart".format(doc_id))
            continue
        store_doc(ctx, "ga", doc_id, cover_date(raw, lines), url, [], turns=turns)
    ctx.left += len([d for d in todo if not ctx.done(d)])


def ib_items(rows):
    """[(doc_id, wayback raw url)] of the Illes Balears' plenary Diarios PL-11-NNN.pdf, the newest capture
    of each, newest issue first. A sitting of several days is a file a day: PL-11-002-01.pdf, -02 ..."""
    best = {}
    for ts, url in rows:
        m = re.search(r"/ple/(PL-\d{2}-\d{3,4}(?:-\d{2})?)\.pdf$", url, re.I)
        if not m:
            continue
        key = m.group(1).upper()
        if key not in best or ts > best[key][0]:
            best[key] = (ts, url)
    return [("ib:" + k, RAW.format(ts=best[k][0], url=best[k][1])) for k in sorted(best, reverse=True)]


def balears(ctx, leg=IB_LEG, first=0):
    """The Parlament de les Illes Balears does not answer us (timeouts on every host, 11 December 2026):
    its plenary Diarios are read from the Wayback Machine's copies. Mostly in Catalan."""
    q = urllib.parse.urlencode([("url", IB_PREFIX.format(leg=leg)), ("matchType", "prefix"),
                                ("filter", "statuscode:200"), ("fl", "timestamp,original")])
    try:
        rows = parse_cdx(ctx.client.get_text(CDX + "?" + q, FEED, "ib-wayback-cdx-{0}".format(leg), timeout=180))
    except FetchError as e:
        ctx.gap("ib: Wayback index: {0}".format(str(e)[:120]))
        return
    read_pdfs(ctx, "ib", [i for i in ib_items(rows) if int(i[0].split("-")[2]) >= first])


IB_DIPER = os.path.join(ROOT, "config", "esr-ib-diper.json")


def balears_diper(ctx, path=IB_DIPER):
    """The Diarios of the Balearic Diputació Permanent (the standing committee between sessions), DP-11-001 to
    007: in no Wayback copy, but kept by Common Crawl (config/esr-ib-diper.json, 22 December 2026). Each is
    its WARC record, fetched by byte range; the record must be that file's 200 response and a PDF."""
    from src.ingest.prov_pe import Unreadable, warc_body
    with open(path, encoding="utf-8") as f:
        items = json.load(f)["diaris"]
    todo = [d for d in items if not ctx.done(d["doc"])]
    for d in todo[:ctx.max_docs]:
        if ctx.budget.exhausted():
            break
        slug = re.sub(r"[^A-Za-z0-9.-]+", "-", d["doc"])
        end = int(d["offset"]) + int(d["length"]) - 1
        try:
            record = ctx.client._ranged(d["warc"], FEED, slug + "-cc", "bytes={0}-{1}".format(d["offset"], end))
            raw = warc_body(record, d["url"])
        except FetchError as e:
            ctx.gap("ib {0} (Common Crawl): {1}".format(d["doc"], str(e)[:120]))
            continue
        except (Unreadable, OSError, ValueError) as e:
            ctx.gap("ib {0} (Common Crawl): {1}".format(d["doc"], str(e)[:120]))
            continue
        if not raw.startswith(b"%PDF"):
            ctx.gap("ib {0} (Common Crawl): not a PDF".format(d["doc"]))
            continue
        ctx.client.archive(raw, FEED, slug)
        lines = ctx.lines(raw)
        if not lines:
            ctx.gap("ib {0}: no text in the PDF".format(d["doc"]))
            continue
        store_doc(ctx, "ib", d["doc"], esr_diario.first_date("\n".join(lines[:200])), d["url"], lines)
    ctx.left += len([d for d in todo if not ctx.done(d["doc"])])


# Parliaments that refuse us (a browser check, which is never answered) but whose Diarios the Wayback
# Machine holds (counted 11 December 2026): (CDX url, matchType, file-name pattern, CDX original filter).
WAYBACK_ONLY = {
    # 13 December 2026: a search of the whole domain never came back (504, every run), so none had been read. The
    # folder's own list does: 25 Diarios of the XIII, plenary and committee.
    "md": ("asambleamadrid.es/static/doc/publicaciones/XIII-DS-", "prefix", r"/(XIII-DS-\d{1,4})\.pdf$", None),
    "nc": ("parlamentodenavarra.es/sites/default/files/diarios-sesiones/", "prefix",
           r"/(Plen11\d{3,4})\.pdf$", None),                                       # 9 plenary files of the 11th
    # 11 December 2026: the Corts Valencianes time out to us; the archive holds 5 Diaris of the XI (020, 460,
    # 510, 720, 780), in Valencian or Spanish (one kept per number). obtenerPdfDSC (committees) is left out.
    "vc": ("www.cortsvalencianes.es/publicaciones-CV/obtenerPdfDS?", "prefix",
           r"f_clave_dscv=XI(?:%20|\+|\s)+0*(\d{1,4})(?:&|$)", None),
}


WAYBACK_CUT = {"nc": esr_diario.officer_turns, "vc": esr_diario.valencian_turns}     # heads in ordinary case, alone on their line


def past_number(doc_id):
    """The Diario's own number: md:XII-DS-142 is 142, nc:Plen10111 is 111."""
    return int(re.sub(r"(?i)^.*Plen10", "", doc_id).rsplit("-", 1)[-1])


def wayback_items(rows, pattern, region):
    best = {}
    for ts, url in rows:
        m = re.search(pattern, url, re.I)
        if not m:
            continue
        key = m.group(1)
        if key not in best or ts > best[key][0]:
            best[key] = (ts, url)
    return [("{0}:{1}".format(region, k), RAW.format(ts=best[k][0], url=best[k][1])) for k in sorted(best, reverse=True)]


# The legislature before: the same folders, from the first Diario of about 2022.
WAYBACK_PAST = {
    "md": ("asambleamadrid.es/static/doc/publicaciones/XII-DS-", "prefix", r"/(XII-DS-\d{1,4})\.pdf$", None, 120),
    "nc": ("parlamentodenavarra.es/sites/default/files/diarios-sesiones/Plen10", "prefix",
           r"/(Plen10\d{3,4})\.pdf$", None, 96),
}


# Committee sittings from the archive (18 December 2026): Navarra's committee Diarios sit in the same folder as its
# plenary ones, named by committee and legislature (PRES11003, SALU11012, UNIV10021).
WAYBACK_COMMITTEES = {
    "nc": ("parlamentodenavarra.es/sites/default/files/diarios-sesiones/", "prefix",
           r"/((?!Plen|plen)[A-Za-z]{3,5}11\d{3,4})\.pdf$", None),
}


# 22 December 2026: the Corts Valencianes' X (2019-2023) in the archive from 2022: Diaris 121 and 122 (numbered 1210
# and 1220 in the url), from 27 September 2022. Their ids carry the legislature (vc:10-1210), as the XI's numbers
# will reach them.
VC_PAST = (r"f_clave_dscv=X(?:%20|\+|\s)+0*(\d{1,4})(?:&|$)", 1200)


def valencia_past(ctx):
    pattern, first = VC_PAST
    q = [("url", WAYBACK_ONLY["vc"][0]), ("matchType", "prefix"), ("filter", "statuscode:200"),
         ("fl", "timestamp,original")]
    try:
        rows = parse_cdx(ctx.client.get_text(CDX + "?" + urllib.parse.urlencode(q), FEED, "vc-wayback-cdx-past",
                                             timeout=180))
    except FetchError as e:
        ctx.gap("vc: Wayback index: {0}".format(str(e)[:120]))
        return
    items = [("vc:10-" + d.split(":", 1)[1], u) for d, u in wayback_items(rows, pattern, "vc")
             if int(d.split(":", 1)[1]) >= first]
    read_pdfs(ctx, "vc", items, WAYBACK_CUT["vc"])


def wayback_only(ctx, region, past=False, spec=None):
    url, match, pattern, original = (spec or (WAYBACK_PAST if past else WAYBACK_ONLY)[region])[:4]
    first = WAYBACK_PAST[region][4] if past else 0
    q = [("url", url), ("matchType", match), ("filter", "statuscode:200"), ("fl", "timestamp,original")]
    if original:
        q.append(("filter", "original:" + original))
    try:
        rows = parse_cdx(ctx.client.get_text(CDX + "?" + urllib.parse.urlencode(q), FEED,
                                             "{0}-wayback-cdx{1}".format(region, "-com" if spec else "-past" if past else ""),
                                             timeout=180))
    except FetchError as e:
        ctx.gap("{0}: Wayback index: {1}".format(region, str(e)[:120]))
        return
    items = [i for i in wayback_items(rows, pattern, region) if not past or past_number(i[0]) >= first]
    read_pdfs(ctx, region, items, WAYBACK_CUT.get(region))


# --- Catalonia: the Diari prints each speaker's name alone on a line ---------------------------------

CT_CHAIR = re.compile(r"^(?:El|La) (?:president|presidenta|vicepresident|vicepresidenta|secretari|secretària)"
                      r"(?: (?:primer|primera|segon|segona|tercer|tercera|quart|quarta))?$", re.I)
CT_GOV = re.compile(r"^(?:El|La) (?:president de la Generalitat|presidenta de la Generalitat|"
                    r"(?:conseller|consellera) (?:de la |de l['’]|de |d['’]|del |dels )[A-ZÀÁÈÉÍÏÒÓÚÜÇ][^.:;]{0,80})$")


def _ct_key(name):
    return " ".join(w for w in esr_diario.fold(name).replace("’", "'").split() if w not in ("I",))


# A person's name alone on its line: three capitalised words or more. In 27 Diaris of the XIV every such line was a speaker but
# for the names of bodies ("Esquerra Republicana de Catalunya").
CT_PERSON = re.compile(r"^(?!El |La |Els |Les )(?:[A-ZÀ-Ú][\wà-ÿ'’·-]+(?: (?:i|de|del|la|el))*(?: |$)){3,6}$")
CT_BODY = re.compile(r"Catalunya|Parlament|Generalitat|Govern|Departament|Comissió|Consell|Grup|Llei|Pla |Partit|Barcelona|Europe|"
                     r"Justícia|Social|Transició|Permanent|Greuges|Alimentació|Salou|^Report|^Informe|Nacional|Finances", re.I)


def catalan_turns(lines, names, anyone=False, more=()):
    """Turns of a Parlament de Catalunya Diari: a head is a line that is a deputy's name (the roster's,
    'i' between surnames ignored), or the chair's or a government member's office on its own. `anyone`: a
    person's name that is not on the roster too, for a legislature whose roster may be short. `more`: names the
    roster lacks; with it each turn carries an `id`, the number the roster alone gave it or 'g1', 'g2', ... for the
    new ones, so that a Diari read again corrects its stored speeches in place."""
    known = {_ct_key(n): n for n in names}
    also = {_ct_key(n): n for n in more if _ct_key(n) not in known}
    out, cur, n, g = [], None, 0, 0
    for raw in lines:
        line = raw.strip()
        if not line or re.match(r"^(DSPC-P \d+|Sessió [\d.]+\s+\d+|\d{1,2} d['’e].* de \d{4})$", line):
            continue
        role, speaker = None, None
        if len(line) < 120 and CT_CHAIR.match(line):
            role, speaker = "chair", line
        elif len(line) < 120 and CT_GOV.match(line) and not line.endswith((".", ",")):
            role, speaker = "government", line
        elif len(line) < 70 and _ct_key(line) in known:
            role, speaker = "member", known[_ct_key(line)]
        elif len(line) < 70 and _ct_key(line) in also:
            role, speaker = "member", also[_ct_key(line)]
        elif anyone and len(line) < 60 and line != line.upper() and CT_PERSON.match(line) and not CT_BODY.search(line):
            role, speaker = "member", line
        if role:
            cur = {"speaker": speaker, "role": role, "debate": None, "text": ""}
            if more:
                g, n = (g + 1, n) if _ct_key(line) in also else (g, n + 1)
                cur["id"] = "g{0}".format(g) if _ct_key(line) in also else str(n)
            out.append(cur)
        elif cur is not None:
            cur["text"] = (cur["text"] + " " + line).strip() if not cur["text"].endswith("-") else cur["text"][:-1] + line
    return out


def ct_recent(page):
    return ["{0}/document/trancripcio/{1}.pdf".format(CT_HOST, m)
            for m in dict.fromkeys(re.findall(r'href="/document/trancripcio/(\d+)\.pdf"', page or ""))]


def catalonia(ctx):
    names = [r[0] for r in ctx.conn.execute("SELECT name FROM esr_members WHERE region='es-ct' AND current=1")]
    if not names:
        ctx.gap("ct: no Catalan deputies in esr_members to recognise the speakers by")
        return
    items = []
    try:
        items += [("ct:trancripcio-" + re.search(r"(\d+)\.pdf$", u).group(1), u)
                  for u in ct_recent(ctx.client.get_text(CT_RECENT, FEED, "ct-transcripcions"))]
    except FetchError as e:
        ctx.gap("ct: transcripcions-ple did not answer ({0})".format(str(e)[:120]))
    with open(CT_SEED, encoding="utf-8") as fh:
        seed = json.load(fh)
    items += [("ct:" + d["number"].replace(" ", "-"), CT_DOC.format(id=d["id"])) for d in seed["diaris"]]
    ct_read(ctx, items, names, more=seed["names"])


def parse_ct_committees(page):
    """[(p_id, title)] of one page of committee transcripts."""
    return [(i, htmlmod.unescape(t).strip()) for i, t in re.findall(
        r'href="[^"]*transcripcions-comissions/index\.html\?p_format=D&(?:amp;)?p_id=(\d+)"[^>]*>([^<]+)</a>', page or "")]


def ct_transcript_pdf(page):
    m = re.search(r'href="(/document/trancripcio/\d+\.pdf)"', page or "")
    return CT_HOST + m.group(1) if m else None


def catalonia_committees(ctx, pages=CT_COM_PAGES):
    """The committees' transcripts. Their guests are on no list, so unknown speakers are not said as gaps:
    the deputies' and ministers' words are what is kept."""
    names = [r[0] for r in ctx.conn.execute("SELECT name FROM esr_members WHERE region='es-ct' AND current=1")]
    if not names:
        ctx.gap("ct: no Catalan deputies in esr_members to recognise the speakers by")
        return
    with open(CT_SEED, encoding="utf-8") as fh:
        more = json.load(fh)["names"]
    seen, wanted = set(), 0
    for n in range(1, pages + 1):
        if ctx.budget.exhausted():
            ctx.left += 1
            break
        try:
            found = parse_ct_committees(ctx.client.get_text(CT_COM_LIST.format(n), FEED, "ct-comissions-{0}".format(n)))
        except FetchError as e:
            ctx.gap("ct: committee transcripts page {0} did not answer ({1})".format(n, str(e)[:120]))
            continue
        if not found:
            break
        for p_id, _ in found:
            doc_id = "ct:com-" + p_id
            if ctx.done(doc_id) or doc_id in seen:
                continue
            seen.add(doc_id)
            if wanted >= ctx.max_docs or ctx.budget.exhausted():
                ctx.left += 1
                continue
            wanted += 1
            try:
                pdf = ct_transcript_pdf(ctx.client.get_text(CT_COM_LIST.format(1) + "&p_format=D&p_id=" + p_id,
                                                            FEED, "ct-comissio-" + p_id))
            except FetchError as e:
                ctx.gap("ct {0}: {1}".format(doc_id, str(e)[:120]))
                continue
            if pdf:     # read at once: the site is slow, and a budget spent on the sittings' pages read nothing
                ct_read(ctx, [(doc_id, pdf)], names, more=more, unknown=False)
                ctx.conn.commit()      # before the next request
            else:
                ctx.gap("ct {0}: its page links no transcript".format(doc_id))


def catalonia_committee_diaris(ctx, leg):
    """The edited committee Diaris from the file. The XV's speakers are recognised by the roster and the plenary
    file's names; the XIV's roster is gone, so anyone named is kept, as for its plenaries (catalonia_past)."""
    with open(CT_COM_SEED, encoding="utf-8") as fh:
        diaris = json.load(fh)[str(leg)]
    prefix = "ct:" if leg == 15 else "ct:{0}-".format(leg)
    # an entry with a url is a Wayback copy of a Diari the search no longer lists (22 December 2026)
    items = [(prefix + d["number"].replace(" ", "-"), d.get("url") or CT_DOC.format(id=d["id"])) for d in diaris
             if d["date"][-4:] >= "2022"]
    # The file's date is the sitting's: a cover's first date can be a law's ('30 d'abril de 1990', 22 December
    # 2026: 13 Diaris), so it is used, and speeches stored before under another date are corrected.
    dates = {prefix + d["number"].replace(" ", "-"): "{2}-{1}-{0}".format(*d["date"].split("/")) for d in diaris}
    if not ctx.dry_run:
        for doc_id, day in dates.items():
            for table in ("esr_speeches", "esr_record_reads"):
                ctx.conn.execute("UPDATE {0} SET date=? WHERE doc_id=? AND (date IS NULL OR date<>?)".format(table),
                                 (day, doc_id, day))
        ctx.conn.commit()
    if leg != 15:          # the XV is the current legislature
        ct_read(ctx, items, [], anyone=True, dates=dates)
        return
    names = [r[0] for r in ctx.conn.execute("SELECT name FROM esr_members WHERE region='es-ct' AND current=1")]
    if not names:
        ctx.gap("ct: no Catalan deputies in esr_members to recognise the speakers by")
        return
    with open(CT_SEED, encoding="utf-8") as fh:
        more = json.load(fh)["names"]
    ct_read(ctx, items, names, more=more, unknown=False, dates=dates)


def catalonia_past(ctx):
    """The XIV from January 2022: its Diaris' ids and deputies are in a file, as neither changes."""
    with open(CT_SEED_14, encoding="utf-8") as fh:
        seed = json.load(fh)
    ct_read(ctx, [("ct:14-" + d["number"].replace(" ", "-"), CT_DOC.format(id=d["id"])) for d in seed["diaris"]],
            seed["names"], anyone=True)


def ct_unknown(lines, names):
    """Persons' names alone on a line, twice or more, that nobody on the list has: their words go to the speaker
    before, so they are said as a gap (Silvia Orriols was missed in 99 Diaris until 15 December 2026)."""
    known = {_ct_key(n) for n in names}
    seen = {}
    for line in (x.strip() for x in lines):
        if (len(line) < 60 and line != line.upper() and CT_PERSON.match(line) and not CT_BODY.search(line)
                and _ct_key(line) not in known):
            seen[line] = seen.get(line, 0) + 1
    return sorted(n for n, k in seen.items() if k > 1)


def ct_read(ctx, items, names, anyone=False, more=(), unknown=True, dates=None):
    todo = [(d, u) for d, u in items if not ctx.done(d)]
    for doc_id, url in todo[:ctx.max_docs]:
        if ctx.budget.exhausted():
            break
        try:
            raw = ctx.client.get_bytes(url, FEED, doc_id.replace(":", "-"))
        except FetchError as e:
            ctx.gap("ct {0}: {1}".format(doc_id, str(e)[:120]))
            continue
        lines = _pdf_lines(raw)
        if not lines:
            ctx.gap("ct {0}: no text in the PDF".format(doc_id))
            continue
        store_doc(ctx, "ct", doc_id, (dates or {}).get(doc_id) or cover_date(raw, lines), url, lines,
                  turns=catalan_turns(lines, names, anyone, more))
        for name in [] if anyone or not unknown else ct_unknown(lines, list(names) + list(more)):
            ctx.gap("ct {0}: {1} speaks but is on no list (config/esr-ct-diaris.json, names)".format(doc_id, name))
    ctx.left += len([d for d, _ in todo if not ctx.done(d)])


# --- País Vasco: the plenary sittings' list, through the free Spanish route (config/geo_routes.yaml) ----

PV_HOST = "https://www.legebiltzarra.eus"
PV_LEG = 13
PV_FIRST = 2024
PV_LIST = (PV_HOST + "/ords/f?p=120:7:::NO:RP,RIR:P7_LEGISLATURA,P7_NUM_SESION,P7_FECHA_DESDE,P7_FECHA_HASTA:"
           "{leg},,{start},{end}&p_lang=es")
# The committees' sittings: the same report on page 13 (19 December 2026); most have no transcript yet
PV_COM_LIST = (PV_HOST + "/ords/f?p=120:13:::NO:RP,RIR:P13_LEGISLATURA,P13_FECHA_DESDE,P13_FECHA_HASTA:"
               "{leg},{start},{end}&p_lang=es")
PV_WAITS = (5, 15, 40)          # an exit drops a long file about every other time


def parse_pv_list(page, leg=PV_LEG, committees=False):
    """([(doc_id, date, url)], complete): the sittings of one page that have a transcript (the last column; the
    one before it is the minutes or a dash). `complete` is False when the list runs past its 50 rows."""
    out = []
    for row in re.findall(r"(?s)<tr[^>]*>(.*?)</tr>", page or ""):
        cells = re.findall(r"(?s)<td[^>]*>(.*?)</td>", row)
        if len(cells) < 6 or "P15_SESION_ID" not in htmlmod.unescape(row):
            continue
        n, date = re.sub(r"<[^>]+>", "", cells[2]).strip(), re.search(r"(\d{2})\.(\d{2})\.(\d{4})", cells[3])
        if committees:     # a committee's name in place of a number: the sitting's own id
            m = re.search(r"P15_SESION_ID:(\d+)", htmlmod.unescape(row))
            n = "com-" + m.group(1) if m else ""
        link = re.search(r"/dok/restAPI/pvgune_descargar/default/[0-9a-f-]{36}", cells[-1])
        if not link and not committees:   # most 2022-23 sittings: the official Diario only, no transcript (22 Dec 2026)
            link = re.search(r"/dok/restAPI/pvgune_descargar/default/[0-9a-f-]{36}", cells[-2])
        if (n.startswith("com-") if committees else n.isdigit()) and date and link:
            out.append(("pv:{0}-{1}".format(leg, n), "-".join(reversed(date.groups())), PV_HOST + link.group(0)))
    m = re.search(r"\b\d+ - (\d+) de (\d+)\b", page or "")
    return out, bool(m) and m.group(1) == m.group(2)


def _letters(name):
    return re.sub(r"[^A-Z]", "", esr_diario.fold(name))


def pais_vasco(ctx, sleep=time.sleep, leg=PV_LEG, first=PV_FIRST, last=None, committees=False):
    """Every plenary sitting of the legislature, half a year a page. What is said in Basque is kept as spoken
    but has no word list, so only turns in Spanish can be found to be on our ground."""
    def ask(fn, ok):
        for wait in PV_WAITS + (None,):
            try:
                got = fn()
                if ok(got):
                    return got
                err = "the reply was cut short"
            except FetchError as e:
                err = str(e)[:120]
            if wait is None or ctx.budget.exhausted():
                raise ValueError(err)
            sleep(wait)
    items = []
    slug = ("pv-comisiones-" if committees else "pv-plenos-") + ("" if leg == PV_LEG else "{0}-".format(leg))
    for y in range(last or int(ctx.today[:4]), first - 1, -1):
        halves = (("01.07", "31.12"), ("01.01", "30.06"))
        quarters = (("01.10", "31.12"), ("01.07", "30.09"), ("01.04", "30.06"), ("01.01", "31.03"))
        for start, end in quarters if committees else halves:      # committees: over 50 sittings a half-year
            if "{0}-{1}".format(y, start[3:]) > ctx.today[:7] or ctx.budget.exhausted():
                continue
            url = (PV_COM_LIST if committees else PV_LIST).format(leg=leg, start="{0}.{1}".format(start, y),
                                                                  end="{0}.{1}".format(end, y))
            try:
                page = ask(lambda: ctx.client.get_text(url, FEED, slug + "{0}-{1}".format(y, start[3:]), timeout=120),
                           lambda p: "P7_LEGISLATURA" in p or "P13_LEGISLATURA" in p or "P15_SESION_ID" in htmlmod.unescape(p))
            except ValueError as e:
                ctx.gap("pv: the sittings of {0} from {1}: {2}".format(y, start, e))
                continue
            rows, complete = parse_pv_list(page, leg, committees)
            if not complete and rows:
                ctx.gap("pv: the list of {0} from {1} runs past its first page".format(y, start))
            items += rows
    roster = {_letters(n): n for (n,) in ctx.conn.execute("SELECT name FROM esr_members WHERE region='es-pv'")}
    todo = [i for i in items if not ctx.done(i[0])]
    for doc_id, date, url in todo[:ctx.max_docs]:
        if ctx.budget.exhausted():
            break
        try:
            raw = ask(lambda: ctx.client.get_bytes(url, FEED, doc_id.replace(":", "-"), timeout=180),
                      lambda b: b[:5] == b"%PDF-" and b"%%EOF" in b[-2048:])
        except ValueError as e:
            ctx.gap("pv {0}: {1}".format(doc_id, e))
            continue
        turns = esr_diario.basque_turns(_pdf_lines(raw))
        if not turns:
            ctx.gap("pv {0}: no turns in the transcript".format(doc_id))
            continue
        for t in turns:               # the PDF breaks some names ("FERN ANDEZ"): the roster's spelling
            t["speaker"] = roster.get(_letters(t["speaker"]), t["speaker"])
        store_doc(ctx, "pv", doc_id, date, url, [], turns=turns)
    ctx.left += len([i for i in todo if not ctx.done(i[0])])


READERS = {"cn": canarias, "an": andalucia, "ar": aragon, "cl": castilla_leon, "cm": castilla_la_mancha, "ri": la_rioja, "cb": cantabria, "ex": extremadura, "ga": galicia, "as": asturias, "ib": balears,
           "md": lambda ctx: wayback_only(ctx, "md"), "nc": lambda ctx: wayback_only(ctx, "nc"),
           "vc": lambda ctx: wayback_only(ctx, "vc"),
           "ct": catalonia, "pv": pais_vasco,
           # the committees' newest sittings each week, after every plenary reader (18 December 2026); the
           # backfills are the --only keys in PAST. Castilla y León's weekly reader reads both lists already.
           "an-com": lambda ctx: andalucia(ctx, AN_LEG, True), "ex-com": lambda ctx: extremadura(ctx, 2, 22),
           "as-com": asturias_committees, "cm-com": castilla_la_mancha_committees, "cb-com": lambda ctx: cantabria(ctx, 3, committees=True),
           "ct-com": lambda ctx: catalonia_committees(ctx, 1),
           "pv-com": lambda ctx: pais_vasco(ctx, first=int(ctx.today[:4]), committees=True)}

# The legislature before this one, back to about January 2022 (the number is the first Diario of then): read only
# when asked for by --only. Madrid, Navarra, Galicia and the Balears from the Wayback Machine's copies.
PAST = {"an-12": lambda ctx: andalucia(ctx, 12), "cl-11": castilla_leon_past,
        "an-com-13": lambda ctx: andalucia(ctx, 13, True), "an-com-12": lambda ctx: andalucia(ctx, 12, True),
        "ct-com-15": catalonia_committees, "ct-dspcc-15": lambda ctx: catalonia_committee_diaris(ctx, 15),
        "ct-dspcc-14": lambda ctx: catalonia_committee_diaris(ctx, 14), "pv-com-13": lambda ctx: pais_vasco(ctx, committees=True),
        "pv-com-12": lambda ctx: pais_vasco(ctx, leg=12, first=2022, last=2024, committees=True), "ex-com-12": lambda ctx: extremadura(ctx, 200, 22),
        "as-com-12": asturias_committees, "cm-com-11": castilla_la_mancha_committees,
        "nc-com-11": lambda ctx: wayback_only(ctx, "nc", spec=WAYBACK_COMMITTEES["nc"]),
        "cb-com-11": lambda ctx: cantabria(ctx, committees=True), "cb-10": cantabria_past,
        "cl-com-12": lambda ctx: castilla_leon_committees(ctx, 12), "cl-com-11": lambda ctx: castilla_leon_committees(ctx, 11),
        "cm-10": lambda ctx: castilla_la_mancha(ctx, 10, 64), "as-11": lambda ctx: asturias(ctx, 11, 91),
        "ri-10": lambda ctx: la_rioja(ctx, 10, 59), "cn-10": lambda ctx: canarias(ctx, 10, "2022"),
        "ib-10": lambda ctx: balears(ctx, 10, 104), "ib-diper-11": balears_diper, "ga-11": lambda ctx: galicia(ctx, 11, 68),
        "md-12": lambda ctx: wayback_only(ctx, "md", past=True), "nc-10": lambda ctx: wayback_only(ctx, "nc", past=True),
        "vc-10": valencia_past,
        "ar-10": lambda ctx: aragon(ctx, AR_PAST.format("X", 2824), "ar-diarios-10", "2022", "2023"),
        "ar-11": lambda ctx: aragon(ctx, AR_PAST.format("XI", 3151), "ar-diarios-11", "2023", "2025"),
        "ex-10": lambda ctx: extremadura_past(ctx, 10, 66), "ex-11": lambda ctx: extremadura_past(ctx, 11),
        "ct-14": catalonia_past,
        "pv-12": lambda ctx: pais_vasco(ctx, leg=12, first=2022, last=2024)}


def make_client(raw_dir=None):
    client = HttpClient(raw_dir=raw_dir or os.path.join(ROOT, "data", "raw"), throttle=2.0)
    client.set_host_throttle("www.parcan.es", 3.0)            # its robots.txt asks Crawl-delay 3
    client.set_host_throttle("web.archive.org", 5.0)
    return client


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir")
    ap.add_argument("--only", help="comma-separated regions: " + ",".join(list(READERS) + list(PAST)))
    ap.add_argument("--max-docs", type=int, default=MAX_DOCS, help="transcripts per region per run")
    ap.add_argument("--budget-seconds", type=float, default=drain.DEFAULT_S)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    conn = es_regions_store.ensure_schema(db.init_db(db.connect(args.db)))
    ctx = Ctx(conn, make_client(args.raw_dir), taxonomies(), datetime.date.today().isoformat(),
              drain.Budget(args.budget_seconds), args.max_docs, dry_run=args.dry_run)
    for region, fn in list(READERS.items()) + list(PAST.items()):
        if region not in (args.only.split(",") if args.only else READERS):
            continue
        if ctx.budget.exhausted():
            ctx.left += 1
            ctx.log("  esr-chamber: no time left for {0}; next run".format(region))
            continue
        ctx.past = region in PAST and region not in ("an-12", "cl-11")      # those two were read before join_heads
        try:
            fn(ctx)
        except Exception as e:                       # noqa: BLE001
            ctx.gap("{0} failed: {1}: {2}".format(region, type(e).__name__, str(e)[:160]))
        conn.commit()
    conn.close()
    print("esr-chamber: {docs} transcript(s) read, {turns} turns, {speeches} speech(es) on our ground; "
          "{gaps} gap(s); {left} left{dry}".format(dry=" (dry run)" if args.dry_run else "", **vars(ctx)))
    if ctx.gaps or ctx.left:
        return 3 if ctx.docs else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
