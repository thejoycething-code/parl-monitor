#!/usr/bin/env python3
"""Mexico, Cámara de Diputados: speeches in the plenary, from the Crónica
Parlamentaria's versiones estenográficas and Diario de los Debates on
cronica.diputados.gob.mx (29 October 2026: Chris, "Extend Mexico ..."). RUNS
ON GITHUB'S RUNNERS ONLY, as a step of jobs/mx-collect.sh in the fortnightly
mx-weekly.yml run: the Chamber's hosts refuse UK addresses, the Mac Mini's too
(X9, docs/mexico-scope.md).

    python3 tools/mx_chamber.py                          # the weekly step
    python3 tools/mx_chamber.py --dry-run --db /tmp/mx.db
    python3 tools/mx_chamber.py --samples DIR            # the one-off sample fetch
    python3 tools/mx_chamber.py --reclassify             # offline, after taxonomy-es changes

WHAT A RUN DOES (every request through src/http.HttpClient wrapped by
src/robots_guard, the project UA, robots.txt asked ON THE RUNNER for every
host and redirect hop; an unreachable robots.txt or a 5xx is Disallow for the
host, the house rule):

  1. FINDS THE RECORD. The Crónica's home page and at most INDEX_PAGES index
     pages it links whose words name the versión estenográfica or the Diario de
     los Debates (remembered in data/mx-chamber-state.json, so a later run asks
     only the index pages, not the home page). Every link on them that carries
     a sitting date (yyyymmdd in its path, or '3 de noviembre de 2026' in its
     text) is a sitting document. No URL pattern is assumed: the Crónica could
     not be read from anywhere we run until a runner reads it.
  2. READS EACH SITTING ONCE. Documents dated from the window's start (the
     first run: chamber_store.FIRST_RUN_FROM; then 21 days back), not read yet
     (mx_record_reads, doc 'cronica/<path>'), oldest first, at most MAX_DOCS a
     run and within the time budget: incremental after the first run, and the
     raw archive keeps every page (data/raw/<date>/mx-chamber_*).
  3. SPLITS SPEECHES. A speech is a turn that opens with its speaker as the
     record prints it ('La diputada María Pérez López (Morena): ...',
     'El diputado Juan Ruiz (desde la curul): ...'); the chair and the
     secretaries ('La presidenta diputada ...', 'La secretaria diputada ...')
     are never stored. The debate is the nearest heading above (a line in
     capitals or a bold title). Each speech is classified on its own words,
     passage by passage (src/chamber_store.classify_speech: tier 1 in a
     passage, or tier 2 when its debate's title is tier 1), and stored in
     mx_speeches when on our ground. The speaker is matched to mx_members on
     the words of the name in any order (tools/mx_gaceta.name_key), never
     guessed; party AT THE SPEECH is what the record prints in brackets, else
     the deputy's stored party.

THE SAMPLE FETCH (--samples DIR). Nothing here could be read from the laptop
or the Mini, and archive copies and mirrors are out. The first sample (run
40945804392, 29 October 2026) showed the Crónica's home page is a shell of two
iframes (/indice.html, the index; /hoy.html, the day's record), which discovery
now follows, and that every web.diputados.gob.mx path is one Angular shell whose
data comes from a JSON API named in its main bundle. --samples asks robots.txt
and then at most SAMPLE_MAX pages (one a second per host, five minutes): the
Crónica's home, its frames and the index pages they link (six at most), the
three newest sitting documents they list; the web shell, the main.<hash>.js it
names, the API URLs found in it (api-candidates.json) and one response each for
committees, a committee's members, its agenda, the grupos de amistad and the
declaraciones, each only where robots.txt allows that host and path. Written
with an index.json to DIR: the mx-weekly.yml job `samples` (input
samples_only), a three-day artifact; it touches no store and commits nothing.
Declarations are kept as their links, headings and JSON field names only
(never values: a declaration may list relatives, which are never stored).

ONE WRITER AT A TIME on data/parl-monitor.db. Exit 3: stored what it could and
recorded gaps; 1: nothing usable.
"""

from __future__ import annotations

import argparse
import datetime
import html as htmllib
import importlib.util
import json
import os
import re
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import chamber_store as cs, db, drain, mx_store  # noqa: E402
from src.http import FetchError  # noqa: E402

CC = "mx"
FEED = "mx-chamber"
CRONICA = "https://cronica.diputados.gob.mx/"
STATE = os.path.join(ROOT, "data", "mx-chamber-state.json")
LOOKBACK_DAYS = 21
INDEX_PAGES = 6         # frame and index pages asked a run (besides the home page)
MAX_DOCS = 8            # sitting documents read a run, oldest unread first
HOST_DELAY = 1.0        # one a second per host, as the Chamber's other readers (no 429 met)
SAMPLE_MAX = 20
SAMPLE_BUDGET_S = 300.0

MONTHS = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7,
          "agosto": 8, "septiembre": 9, "setiembre": 9, "octubre": 10, "noviembre": 11,
          "diciembre": 12}
MON3 = {"ene": 1, "feb": 2, "mar": 3, "abr": 4, "may": 5, "jun": 6, "jul": 7, "ago": 8,
        "sep": 9, "oct": 10, "nov": 11, "dic": 12}
INDEX_WORDS = ("estenogr", "diario de los debates", "ddebates", "versiones", "sesiones")

# 'La diputada María Pérez López (Morena):', 'El diputado Juan Ruiz (desde la curul):',
# 'La presidenta diputada Kenia López Rabadán:', 'La secretaria diputada ...:'.
SPEAKER = re.compile(
    r"^(?P<art>El|La)\s+(?P<role>(?:vice)?president[ea]\s+|secretari[oa]\s+)?"
    r"(?P<title>diputad[oa]|senador[a]?|ciudadan[oa]|licenciad[oa]|maestr[oa]|doctor[a]?)\s+"
    r"(?P<name>[A-ZÁÉÍÓÚÑÜ][\wÁÉÍÓÚÑÜáéíóúñü.'-]*(?:\s+(?:de\s+la\s+|de\s+los\s+|del\s+|de\s+|y\s+)?"
    r"[A-ZÁÉÍÓÚÑÜ][\wÁÉÍÓÚÑÜáéíóúñü.'-]*){1,6})\s*(?:\((?P<paren>[^)]{1,60})\))?\s*:\s*(?P<rest>.*)$",
    re.S)
# The chair's call: 'Tiene la palabra la diputada María Pérez López, del Grupo
# Parlamentario de Morena' -- the party the record gives a speaker who has none
# in brackets.
CALL = re.compile(r"(?i)(?:tiene|tendr[aá]|se concede|se le concede|ha pedido)\s+(?:el uso de\s+)?la\s+palabra"
                  r"[^.;:]{0,60}?\b(?:el|la)\s+diputad[oa]\s+([^,.;]{5,80}),\s+del\s+Grupo\s+"
                  r"Parlamentario\s+(?:de\s+|del\s+)?(?:la\s+|el\s+)?([^,.;]{2,60})")
NOT_PARTY = re.compile(r"(?i)desde (?:la )?curul|desde su curul|en tribuna|continúa|continua|"
                       r"interviene")


def _mx_gaceta():
    """tools/mx_gaceta.py, for its client (the TLS chain the Chamber's hosts
    leave out) and its name matching: one module owns both."""
    name = "mx_gaceta"
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tools", "mx_gaceta.py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def make_client(raw_dir=None):
    mg = _mx_gaceta()
    client = mg.make_client(raw_dir)
    for host in ("cronica.diputados.gob.mx", "web.diputados.gob.mx", "www.diputados.gob.mx"):
        client.set_host_throttle(host, HOST_DELAY)
    return client


# --- text ----------------------------------------------------------------------------

def decode(data):
    """The Chamber mixes UTF-8 and Latin-1 pages; a line-by-line fallback,
    as the vote lists need (docs/mexico-scope.md)."""
    if isinstance(data, str):
        return data
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        out = []
        for ln in data.split(b"\n"):
            try:
                out.append(ln.decode("utf-8"))
            except UnicodeDecodeError:
                out.append(ln.decode("latin-1"))
        return "\n".join(out)


def links(page, base):
    """[(absolute url, text)] for every <a href> in page order."""
    out = []
    for attrs, inner in re.findall(r"(?is)<a\b([^>]*)>(.*?)</a>", page or ""):
        m = re.search(r"""(?i)href\s*=\s*["']([^"']+)["']""", attrs)
        if not m:
            continue
        href = htmllib.unescape(m.group(1)).strip()
        if not href or href.startswith(("#", "mailto:", "javascript:")):
            continue
        out.append((urllib.parse.urljoin(base, href), " ".join(
            htmllib.unescape(re.sub(r"<[^>]+>", " ", inner)).split())))
    return out


def _fold(text):
    return _mx_gaceta().fold(text)


def date_of(url, text=""):
    """The sitting date a document link carries: yyyymmdd in its path
    (…/2026/oct/20261028.html, …-20261028-I.html), '28 de octubre de 2026' in
    its text, or …/2026/oct/28… pieces. None if none."""
    path = urllib.parse.unquote(urllib.parse.urlsplit(url).path)
    for m in re.finditer(r"(?<!\d)(20\d{2})(\d{2})(\d{2})(?!\d)", path):
        try:
            return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3))).isoformat()
        except ValueError:
            continue
    t = _fold(text)
    m = re.search(r"\b(\d{1,2})\s+de\s+([a-z]+)\s+(?:de|del)\s+(\d{4})\b", t)
    if m and m.group(2) in MONTHS:
        try:
            return datetime.date(int(m.group(3)), MONTHS[m.group(2)], int(m.group(1))).isoformat()
        except ValueError:
            return None
    return None


def _on_cronica(url):
    return urllib.parse.urlsplit(url).netloc.lower() == "cronica.diputados.gob.mx"


def index_links(page, base=CRONICA):
    """The home page's links to the record's indexes (estenográfica, Diario de
    los Debates), best first; Crónica host only, never a dated document."""
    scored = {}
    for url, text in links(page, base):
        if not _on_cronica(url) or date_of(url, text):
            continue
        words = _fold(text + " " + urllib.parse.unquote(urllib.parse.urlsplit(url).path))
        score = sum(2 if w in _fold(text) else 1 for w in INDEX_WORDS if w in words)
        if score:
            scored[url] = max(score, scored.get(url, 0))
    return [u for u, _s in sorted(scored.items(), key=lambda kv: -kv[1])]


def document_links(page, base):
    """{url: date} for every dated sitting document an index page links
    (HTML only; a PDF of the Diario is left for a later reader)."""
    out = {}
    for url, text in links(page, base):
        if not _on_cronica(url):
            continue
        path = urllib.parse.urlsplit(url).path.lower()
        if os.path.splitext(path)[1] in (".pdf", ".doc", ".docx", ".zip", ".jpg", ".png"):
            continue
        d = date_of(url, text)
        if d:
            out[url.split("#")[0]] = d
    return out


def doc_id(url):
    return "cronica" + urllib.parse.urlsplit(url).path.lower()


# --- speeches ------------------------------------------------------------------------

def paragraphs(page):
    """[(text, is_heading)] of a record page: each <p>, heading or line, in
    order; a heading is an <h1-6>, a centred or bold-only paragraph, or a
    short line in capitals."""
    body = re.sub(r"(?is)<(script|style|head)\b.*?</\1>", " ", page or "")
    out = []
    for m in re.finditer(r"(?is)<(h[1-6]|p|div|li|td)\b([^>]*)>(.*?)</\1>", body):
        tag, attrs, inner = m.group(1).lower(), m.group(2), m.group(3)
        if tag in ("div", "td") and re.search(r"(?i)<(p|div|h\d|table)\b", inner):
            continue
        text = " ".join(htmllib.unescape(re.sub(r"<[^>]+>", " ", inner)).replace("\xa0", " ").split())
        if not text:
            continue
        bold_only = bool(re.fullmatch(r"(?is)\s*<(b|strong)\b[^>]*>.*</\1>\s*", inner)) and len(text) < 200
        centred = "center" in attrs.lower()
        letters = [c for c in text if c.isalpha()]
        caps = len(letters) >= 8 and sum(c.isupper() for c in letters) / len(letters) > 0.85
        heading = tag.startswith("h") or ((bold_only or centred or caps) and len(text) <= 240
                                          and not SPEAKER.match(text))
        out.append((text, heading))
    return out


def speeches(page):
    """[{n, speaker, role, paren, debate, text}] of one sitting's record."""
    mg = _mx_gaceta()
    out, debate, cur, called = [], None, None, {}
    for text, heading in paragraphs(page):
        m = SPEAKER.match(text)
        if m:
            role = "chair" if m.group("role") else "member"
            name = " ".join(m.group("name").split())
            cur = {"n": len(out) + 1, "speaker": name, "role": role,
                   "paren": (m.group("paren") or "").strip() or None, "debate": debate,
                   "called_party": called.get(mg.name_key(name)) if role == "member" else None,
                   "parts": [m.group("rest").strip()]}
            out.append(cur)
            if role == "chair":
                for who, party in CALL.findall(m.group("rest")):
                    called[mg.name_key(who)] = " ".join(party.split())
            continue
        if heading:
            debate = text[:240]
            cur = None
            continue
        if cur is not None:
            cur["parts"].append(text)
    for s in out:
        s["text"] = "\n".join(p for p in s.pop("parts") if p)
    return out


def party_of(paren):
    """The party the record prints in brackets ('Morena', 'PAN'), never a stage
    direction ('desde la curul')."""
    if not paren or NOT_PARTY.search(paren):
        return None
    return paren if len(paren) <= 30 else None


def member_parties(conn):
    try:
        return {k: p for k, p in conn.execute(
            "SELECT member_key, party FROM mx_members WHERE legislature = ?",
            (_mx_gaceta().LEGISLATURE,)).fetchall()}
    except Exception:                               # noqa: BLE001
        return {}


# --- state ---------------------------------------------------------------------------

def load_state(path=None):
    try:
        with open(path or STATE, encoding="utf-8") as fh:
            got = json.load(fh)
        return got if isinstance(got, dict) else {}
    except (OSError, ValueError):
        return {}


def save_state(state, path=None):
    path = path or STATE
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(state, fh, ensure_ascii=False, indent=1, sort_keys=True)
        fh.write("\n")


# --- the run -------------------------------------------------------------------------

def _get(run, url, slug, what):
    try:
        return decode(run.client.get_bytes(url, FEED, slug))
    except FetchError as exc:
        if cs.not_found(exc):
            run.log("  mx-chamber: {0} answered 404 ({1})".format(what, url))
        else:
            run.gap("{0} not read: {1}".format(what, str(exc)[:160]))
        return None


def frames(page, base):
    """The <iframe>/<frame> pages a page embeds, on the Crónica's host. The
    Crónica's home page is a shell (sample of 29 October 2026): its index is
    the frame /indice.html and the day's record the frame /hoy.html."""
    out = []
    for m in re.finditer(r"(?is)<i?frame\b[^>]*?\bsrc\s*=\s*[\"']([^\"']+)[\"']", page or ""):
        u = urllib.parse.urljoin(base, htmllib.unescape(m.group(1)).strip())
        if _on_cronica(u) and u not in out:
            out.append(u)
    return out


def discover(get, home, home_url=CRONICA, limit=INDEX_PAGES):
    """Walk from the home page through its frames and the index links they
    carry, at most `limit` pages besides the home page, breadth first.
    `get(url, slug)` returns a page or None. Returns (indexes asked, {url: date})."""
    queue = frames(home, home_url) + index_links(home, home_url)
    docs = document_links(home, home_url)
    asked = []
    while queue and len(asked) < limit:
        url = queue.pop(0)
        if url in asked or url.rstrip("/") == home_url.rstrip("/"):
            continue
        asked.append(url)
        page = get(url, "index-{0}".format(len(asked)))
        if page is None:
            continue
        docs.update(document_links(page, url))
        for u in frames(page, url) + index_links(page, url):
            if u not in asked and u not in queue:
                queue.append(u)
    return asked, docs


def find_documents(run, state):
    """{url: date} of the sitting documents the indexes list now. The first
    run (or after a layout miss) walks from the home page through its frames;
    later runs ask the remembered index pages only."""
    indexes = list(state.get("indexes") or [])

    def get(url, slug):
        return _get(run, url, slug, "a Crónica index page")

    if not indexes:
        home = _get(run, CRONICA, "home", "the Crónica's home page")
        if home is None:
            return {}
        asked, docs = discover(get, home)
        state["home_read"] = run.today
        # Remember the pages that listed documents (the walk's frame and index
        # pages), so later runs ask them only.
        state["indexes"] = [u for u in asked] if docs else []
        if not docs:
            run.gap("the Crónica's home page, its frames and index pages ({0} asked) list no dated "
                    "sitting document; layout not recognised (the pages are in the raw archive)"
                    .format(len(asked)))
            state.pop("indexes", None)
        return docs
    docs = {}
    for i, url in enumerate(indexes[:INDEX_PAGES]):
        page = get(url, "index-{0}".format(i))
        if page is not None:
            docs.update(document_links(page, url))
    if not docs:
        run.gap("the Crónica's index pages list no dated sitting document; layout not "
                "recognised, the indexes are asked afresh next run")
        state.pop("indexes", None)
    return docs


def read_sitting(run, url, date, members, parties):
    mg = _mx_gaceta()
    page = _get(run, url, "doc-" + date, "the record of " + date)
    if page is None:
        return False
    got = speeches(page)
    members_said = [s for s in got if s["role"] == "member"]
    matched = 0
    for s in members_said:
        title_match = cs.classify_title(run.taxes, s["debate"] or "")
        match = cs.classify_speech(run.taxes, s["text"], title_match)
        if not match:
            continue
        matched += 1
        key = members.get(mg.name_key(s["speaker"]))
        run.speech({"speech_id": "{0}#{1}".format(doc_id(url), s["n"]), "doc_id": doc_id(url),
                    "date": date, "chamber": "Cámara de Diputados",
                    "debate_id": cs.short_id(date, s["debate"] or ""),
                    "debate": s["debate"] or "Sesión del {0}".format(date),
                    "speaker": s["speaker"],
                    "party": party_of(s["paren"]) or s.get("called_party") or parties.get(key),
                    "role": "member", "person_id": key, "text": s["text"], "url": url,
                    "title_areas": title_match.areas}, match)
    if not got and len(page) > 20000:
        run.gap("{0}: {1} characters but no speaker turn recognised; layout not recognised "
                "(the page is in the raw archive)".format(url, len(page)), permanent=False)
    run.read(doc_id(url), "speeches", date, None, len(members_said), matched,
             len(page), "read" if got or len(page) <= 20000 else "partial")
    return True


def collect(run, state):
    docs = find_documents(run, state)
    todo = sorted((d, u) for u, d in docs.items()
                  if d >= run.since and cs.read_state(run.conn, CC, doc_id(u))[1] != "read")
    for u, d in docs.items():
        if cs.read_state(run.conn, CC, doc_id(u))[1] == "read":
            cs.seen(run.conn, CC, doc_id(u), run.today)
    mg = _mx_gaceta()
    members = mg.members_by_name(run.conn)
    parties = member_parties(run.conn)
    done = 0
    for date, url in todo[:MAX_DOCS]:
        if run.out_of_time("Crónica sittings", done):
            break
        if read_sitting(run, url, date, members, parties):
            done += 1
    print("mx-chamber: {0} sitting document(s) listed, {1} to read since {2}, {3} read this run"
          "{4}".format(len(docs), len(todo), run.since, done,
                       "; the rest next run" if len(todo) > done else ""))
    state["last_run"] = run.today
    state["listed"] = len(docs)
    return done


# --- the sample fetch ------------------------------------------------------------------

SAMPLE_START = (
    ("cronica-home", CRONICA),
    # web.diputados.gob.mx is an Angular shell on every path (sample of 29
    # October 2026): one copy, then the main bundle it names.
    ("web-home", "https://web.diputados.gob.mx/"),
)
WEB = "https://web.diputados.gob.mx/"
# What the bundle's API calls are looked for, one sample response each.
API_TOPICS = (("api-committees", re.compile(r"(?i)comisi")),
              ("api-committee-members", re.compile(r"(?i)integrante|miembro|diputadosxcomision|"
                                                   r"comision\w*/\w*diput")),
              ("api-committee-agenda", re.compile(r"(?i)reuni|convocatori|agenda|evento")),
              ("api-amistad", re.compile(r"(?i)amistad")),
              ("declaraciones-api", re.compile(r"(?i)declaraci|patrimon|declaranet")))
PRIVATE = ("declaraciones",)


def bundle_url(shell, base=WEB):
    """The Angular shell's main bundle (main.<hash>.js), as it names it."""
    m = re.search(r"""(?i)<script[^>]+src\s*=\s*["']([^"']*\bmain(?:-es\d+)?\.[0-9a-f]{8,}\.js)["']""",
                  shell or "")
    return urllib.parse.urljoin(base, m.group(1)) if m else None


def api_candidates(bundle):
    """URLs and API paths the bundle names: {'bases': [...], 'urls': [...],
    'paths': [...]}. Full URLs on a diputados.gob.mx host; paths that look like
    endpoints ('/api/...', 'api/Comisiones/...')."""
    text = bundle or ""
    urls = sorted(set(u.rstrip("/\\") for u in re.findall(
        r"https?://[a-z0-9.-]*diputados\.gob\.mx(?::\d+)?/[^\s\"'`<>()\\]*", text, re.I)))
    bases = [u for u in urls if re.search(r"(?i)api|service|ws|backend", u)]
    paths = sorted(set(p for p in re.findall(r"[\"'`](/?api/[A-Za-z0-9_/.-]{2,80})[\"'`]", text)))
    return {"bases": bases[:40], "urls": urls[:200], "paths": paths[:200]}


def api_samples(cands):
    """[(slug, url)]: one complete URL per topic, taken from the bundle's full
    URLs, else a path joined to the first API base. Never a URL with a
    template piece left in it."""
    out, used = [], set()
    full = [u for u in cands["urls"] if re.search(r"(?i)api", u)]
    joined = []
    if cands["bases"]:
        base = cands["bases"][0].rstrip("/") + "/"
        joined = [urllib.parse.urljoin(base, p.lstrip("/").split("api/", 1)[-1]) for p in cands["paths"]]
    for slug, pat in API_TOPICS:
        for u in full + joined:
            if u in used or re.search(r"[{}$]|[+=?&/]$", u) or not pat.search(u):
                continue
            used.add(u)
            out.append((slug, u))
            break
    return out


def fetch_samples(out_dir, client, budget, log=print):
    """Robots.txt and at most SAMPLE_MAX pages into out_dir with index.json."""
    os.makedirs(out_dir, exist_ok=True)
    index, asked = [], set()

    def get(slug, url, keep=True):
        if url in asked or len(asked) >= SAMPLE_MAX or budget.exhausted():
            return None
        asked.add(url)
        rec = {"slug": slug, "url": url, "allowed": bool(client.allowed(url))}
        index.append(rec)
        if not rec["allowed"]:
            rec["status"] = "robots.txt refuses"
            log("mx-samples: robots.txt refuses {0}".format(url))
            return None
        try:
            page = decode(client.get_bytes(url, "mx-samples", slug))
        except FetchError as exc:
            rec["status"] = "not read: " + str(exc)[:160]
            log("mx-samples: {0} not read ({1})".format(url, str(exc)[:120]))
            return None
        rec["status"], rec["chars"] = "ok", len(page)
        if keep:
            ext = ".js" if url.split("?")[0].endswith(".js") else (
                ".json" if page.lstrip()[:1] in ("{", "[") else ".html")
            name = "{0:02d}-{1}{2}".format(len(index), slug, ext)
            body = page
            if slug.startswith(PRIVATE):
                # Links and headings only: a declaration may list relatives.
                body = "\n".join(["<!-- links and headings only (mx_chamber.py --samples) -->"] +
                                  ["<h>{0}</h>".format(htmllib.escape(t)) for t, h in paragraphs(page) if h][:80] +
                                  ['<a href="{0}">{1}</a>'.format(htmllib.escape(u), htmllib.escape(t))
                                   for u, t in links(page, url)][:400] +
                                  ["<!-- json keys: {0} -->".format(", ".join(sorted(set(
                                      re.findall(r'"([A-Za-z_][\w]{1,40})"\s*:', page)))[:120]))])
            with open(os.path.join(out_dir, name), "w", encoding="utf-8") as fh:
                fh.write(body)
            rec["file"] = name
        log("mx-samples: {0} {1} ({2} characters)".format(slug, url, rec["chars"]))
        return page

    pages = {slug: get(slug, url) for slug, url in SAMPLE_START}
    # The Crónica: its frames, then the index pages they link, then two of the
    # most recent sittings they list (Diario de los Debates / estenográfica).
    home = pages.get("cronica-home")
    if home:
        _asked, docs = discover(lambda u, slug: get("cronica-" + slug, u), home, limit=6)
        for i, (u, _d) in enumerate(sorted(docs.items(), key=lambda kv: kv[1], reverse=True)[:3]):
            get("cronica-doc-{0}".format(i), u)
    # web.diputados.gob.mx: the bundle the shell names, the API it calls, and
    # one response per topic (robots.txt asked for each API host and path).
    shell = pages.get("web-home")
    main_js = bundle_url(shell) if shell else None
    if main_js:
        bundle = get("web-main-bundle", main_js)
        if bundle:
            cands = api_candidates(bundle)
            with open(os.path.join(out_dir, "api-candidates.json"), "w", encoding="utf-8") as fh:
                json.dump(cands, fh, ensure_ascii=False, indent=1)
            for slug, u in api_samples(cands):
                get(slug, u)
    elif shell:
        log("mx-samples: the web shell names no main.<hash>.js bundle")
    with open(os.path.join(out_dir, "index.json"), "w", encoding="utf-8") as fh:
        json.dump(index, fh, ensure_ascii=False, indent=1)
    log("mx-samples: {0} page(s) asked, {1} read, written to {2}".format(
        len(index), sum(1 for r in index if r.get("status") == "ok"), out_dir))
    return index


# --- main ----------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--state", help="the indexes remembered (default data/mx-chamber-state.json)")
    ap.add_argument("--since", help="ISO date; default {0} days back".format(LOOKBACK_DAYS))
    ap.add_argument("--budget-seconds", type=float, default=300.0)
    ap.add_argument("--dry-run", action="store_true", help="fetch and count; store nothing")
    ap.add_argument("--reclassify", action="store_true", help="re-derive areas, offline")
    ap.add_argument("--samples", metavar="DIR", help="the one-off sample fetch into DIR; no store")
    args = ap.parse_args(argv)
    if args.samples:
        import tempfile
        client = make_client(tempfile.mkdtemp(prefix="mx-samples-raw-"))
        fetch_samples(args.samples, client, drain.Budget(min(args.budget_seconds, SAMPLE_BUDGET_S)))
        return 0
    today = datetime.date.today().isoformat()
    conn = db.init_db(db.connect(args.db))
    mx_store.ensure_schema(conn)
    cs.ensure_schema(conn, (CC,))
    taxes = cs.load_taxonomies(CC)
    if args.reclassify:
        cs.reclassify(conn, CC, taxes)
        conn.close()
        return 0
    since = args.since or (datetime.date.today() - datetime.timedelta(days=LOOKBACK_DAYS)).isoformat()
    if not args.since and not conn.execute(
            "SELECT 1 FROM mx_record_reads WHERE doc_id LIKE 'cronica/%' LIMIT 1").fetchone():
        since = min(since, cs.FIRST_RUN_FROM)
        print("mx-chamber: first run, reading from {0}".format(since))
    run = cs.Run(CC, conn, make_client(args.raw_dir), today, since,
                 drain.Budget(args.budget_seconds), taxes, dry_run=args.dry_run)
    state = load_state(args.state)
    try:
        collect(run, state)
    except Exception as exc:                        # noqa: BLE001
        run.gap("speeches failed: {0}: {1}".format(type(exc).__name__, str(exc)[:160]))
    if not args.dry_run:
        save_state(state, args.state)
        conn.commit()
    print("mx-chamber: {0} document(s) read, {1} speech turn(s) by deputies, {2} speech(es) on our "
          "ground{3}; {4} gap(s){5}.".format(
              run.docs, run.segments, run.speeches, " (dry run, nothing stored)" if args.dry_run else "",
              run.gaps, "; stopped by the time budget, the rest next run" if run.stopped else ""))
    conn.close()
    if run.gaps:
        return 3 if (run.docs or run.speeches) else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
