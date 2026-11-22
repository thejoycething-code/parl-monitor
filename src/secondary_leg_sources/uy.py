"""Uruguay: the Executive's decrees, from IMPO's decrees base (20 October
2026).

THE SOURCE. IMPO (Dirección Nacional de Impresiones y Publicaciones
Oficiales) publishes the Diario Oficial and the Registro Nacional de Leyes y
Decretos. tools/uy_rollcalls.py already reads its laws base
(/bases/leyes/<n>-<year>?json=true); the decrees base answers the same way:
www.impo.com.uy/bases/decretos/<n>-<year>?json=true is one decree as JSON
(ISO-8859-1, raw line breaks inside strings, so parsed with strict=False):
tipoNorma 'Decreto', nroNorma, anioNorma, nombreNorma (IMPO's own title,
'AJUSTE SALARIAL DE LOS FUNCIONARIOS PUBLICOS. ENERO 2026'),
fechaPromulgacion, fechaPublicacion and the articles. Probed 20 October
2026: 10-2026, 150-2026 and 300-2025 answered JSON; 250-2026 (not yet
issued or not yet loaded) answered the same 'Acceso no válido' HTML page a
number IMPO does not hold gets, with status 200, so a hit is a JSON body,
never a status code. No documented API or open-data dump of the decrees
exists (IMPO's site and catalogodatos.gub.uy were searched); the ?json=true
form is the one tools/uy_rollcalls.py has used for laws since 9 October.

ROBOTS. www.impo.com.uy/robots.txt (read 20 October 2026) disallows
/cgi-bin/, script paths, /descargas and a list of single notices
(/bases/avisos/...) and Diario PDFs; /bases/decretos/ is allowed. It asks
Crawl-delay: 10, which src/robots_guard applies to the host and this
adapter sets again (IMPO_CRAWL_DELAY): one decree every ten seconds.

THE WALK. Decrees are numbered from 1 each year. Every number asked is kept
in uy_decrees ('read' or 'missing'), so each run knows where it stands:

  1. FORWARD, this year (and last year until its numbers stop answering:
     a December decree can reach IMPO in January): from the highest number
     read, until MAX_MISSES numbers in a row answer nothing. With nothing
     read yet for the year, the top is first found by doubling (16, 32,
     64 ...) and halving between the last hit and the first miss, about ten
     requests, then walked forward.
  2. HOLES: up to MAX_HOLES 'missing' numbers below the top, first asked in
     the last HOLE_DAYS days, newest first (a decree loaded late).
  3. BACKFILL, with what the budget leaves: down from the top, newest
     first, every number not asked yet (the doubling leaves gaps), until a
     decree published before the window's start (WINDOW_DAYS) or number 1.

At ten seconds a request a five-minute budget asks about thirty numbers; a
year is about three hundred decrees. The Uruguay weekly gives this step ten
minutes (jobs/uy-weekly.sh), about sixty numbers, so the first year's
backfill takes five or six weeks, newest first, and the weekly then needs a
handful of requests. The run note says how far it got.

ON OUR GROUND. Uruguay's taxonomy (config/taxonomy-es.yaml for 'uy',
accent-folded on both sides, and config/watchlist-uy.yaml by key
'decreto:<n>-<year>'), as tools/uy_rollcalls.classify does for laws, over
IMPO's title and the articles' text (first 6,000 characters). The gov docs
precision gate applies (a made regulation needs tier 1 or a watchlist key,
src/gov_docs.on_ground): tier-2 vocabulary in the body of a salary or tariff
decree is not enough. Every decree read is classified in uy_decrees; only
those through the gate carry their areas into sec_leg.

STEPS: 'made' (fechaPromulgacion) and 'registered' (fechaPublicacion, the
Diario Oficial). SCRUTINY: none. A Uruguayan decree is not laid before the
General Assembly and no House can annul it; the Constitution's checks are
the courts (Tribunal de lo Contencioso Administrativo) and a law. So the
procedure is NULL and no deadline exists, as for a Spanish real decreto.
"""

from __future__ import annotations

import datetime
import importlib
import json
import time

from src import secondary_leg as SL

CC = "uy"
PROCEDURE = None
IMPO = "https://www.impo.com.uy"
DECREE_URL = IMPO + "/bases/decretos/{n}-{y}"
FEED = "uy-secleg"
IMPO_CRAWL_DELAY = 10.0
MAX_MISSES = 3
MAX_HOLES = 5
HOLE_DAYS = 30
PROBE_START = 16
PROBE_MAX = 2048
TEXT_CHARS = 6000


def _uy():
    """tools/uy_rollcalls.py's helpers (taxonomy, folding, dates): one way to
    classify Uruguayan text."""
    return importlib.import_module("tools.uy_rollcalls")


def parse_decree(raw):
    """One IMPO reply (bytes) -> dict, or None when it is not a decree (the
    page a number IMPO does not hold gets)."""
    body = (raw or b"").lstrip()
    if not body.startswith(b"{"):
        return None
    try:
        d = json.loads(raw.decode("latin-1"), strict=False)
    except ValueError:
        return None
    if str(d.get("tipoNorma", "")).strip().lower() != "decreto":
        return None
    uy = _uy()
    arts = d.get("articulos") or []
    text = uy.clean(" ".join(uy.clean(a.get("textoArticulo")) for a in arts if isinstance(a, dict)))
    try:
        number, year = int(str(d["nroNorma"]).strip()), int(d["anioNorma"])
    except (KeyError, TypeError, ValueError):
        return None
    return {"number": number, "year": year, "name": uy.clean(d.get("nombreNorma")) or None,
            "promulgated": uy.iso_date(d.get("fechaPromulgacion")),
            "published": uy.iso_date(d.get("fechaPublicacion")), "text": text[:TEXT_CHARS]}


def decree_key(n, y):
    return "decreto:{0}-{1}".format(n, y)


class Walker:
    """Asks IMPO for decree numbers within the budget, recording each answer
    in uy_decrees."""

    def __init__(self, conn, client, today, tax, budget_s, log=print):
        self.conn, self.client, self.today, self.tax, self.log = conn, client, today, tax, log
        self.deadline = time.monotonic() + budget_s
        self.asked = self.found = 0
        self.gaps = []

    def time_left(self):
        return time.monotonic() < self.deadline and not self.gaps

    def status(self, n, y):
        row = self.conn.execute("SELECT status FROM uy_decrees WHERE year=? AND number=?", (y, n)).fetchone()
        return row[0] if row else None

    def ask(self, n, y):
        """The decree, or None (missing). Records the answer. A fetch error is
        a gap and stops the walk."""
        from src.http import FetchError
        try:
            raw = self.client.get_bytes(DECREE_URL.format(n=n, y=y) + "?json=true", FEED,
                                        "decreto-{0}-{1}".format(n, y))
        except FetchError as exc:
            self.gaps.append("IMPO decree {0}/{1}: {2}".format(n, y, str(exc)[:160]))
            return None
        self.asked += 1
        d = parse_decree(raw)
        if d and (d["number"], d["year"]) != (n, y):
            d = None
        self.record(n, y, d)
        if d:
            self.found += 1
        return d

    def record(self, n, y, d):
        if d is None:
            self.conn.execute(
                "INSERT INTO uy_decrees (number, year, status, first_seen, last_seen) VALUES (?,?,?,?,?) "
                "ON CONFLICT(year, number) DO UPDATE SET last_seen=excluded.last_seen",
                (n, y, "missing", self.today, self.today))
        else:
            uy = _uy()
            areas, terms, tier = uy.classify(self.tax, decree_key(n, y), d["name"], d["text"])
            self.conn.execute(
                "INSERT INTO uy_decrees (number, year, status, name, promulgated, published, url, areas, "
                "matched_terms, tier, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?) "
                "ON CONFLICT(year, number) DO UPDATE SET status=excluded.status, name=excluded.name, "
                "promulgated=excluded.promulgated, published=excluded.published, url=excluded.url, "
                "areas=excluded.areas, matched_terms=excluded.matched_terms, tier=excluded.tier, "
                "last_seen=excluded.last_seen",
                (n, y, "read", d["name"], d["promulgated"], d["published"], DECREE_URL.format(n=n, y=y),
                 None if areas is None else json.dumps(sorted(areas)), json.dumps(terms, ensure_ascii=False),
                 tier, self.today, self.today))
        self.conn.commit()

    def top(self, y):
        row = self.conn.execute("SELECT MAX(number) FROM uy_decrees WHERE year=? AND status='read'",
                                (y,)).fetchone()
        return row[0] or 0

    def probe_top(self, y):
        """The highest number answering, found by doubling then halving."""
        lo, hi, n = 0, None, PROBE_START
        while n <= PROBE_MAX and self.time_left():
            if self.ask(n, y):
                lo, n = n, n * 2
            else:
                hi = n
                break
        if hi is None:
            return lo
        while hi - lo > 1 and self.time_left():
            mid = (lo + hi) // 2
            if self.ask(mid, y):
                lo = mid
            else:
                hi = mid
        return lo

    def forward(self, y):
        n, misses = self.top(y) + 1, 0
        while misses < MAX_MISSES and self.time_left():
            if self.status(n, y) == "read":
                n += 1
                continue
            misses = 0 if self.ask(n, y) else misses + 1
            n += 1

    def holes(self, y):
        since = (datetime.date.fromisoformat(self.today) - datetime.timedelta(days=HOLE_DAYS)).isoformat()
        rows = self.conn.execute(
            "SELECT number FROM uy_decrees WHERE year=? AND status='missing' AND number < ? AND first_seen >= ? "
            "AND last_seen < ? ORDER BY number DESC LIMIT ?", (y, self.top(y), since, self.today, MAX_HOLES)).fetchall()
        for (n,) in rows:
            if not self.time_left():
                break
            self.ask(n, y)

    def backfill(self, y, window_start):
        """Down from the top, newest first, every number not yet asked (the
        probe leaves gaps between its points), until a decree published
        before the window's start or number 1."""
        n = self.top(y) - 1
        while n >= 1 and self.time_left():
            row = self.conn.execute("SELECT status, published FROM uy_decrees WHERE year=? AND number=?",
                                    (y, n)).fetchone()
            if row is None:
                d = self.ask(n, y)
                published = d and (d["published"] or d["promulgated"])
            else:
                published = row[1] if row[0] == "read" else None
            if published and published < window_start:
                return
            n -= 1


def instruments(conn, window_start):
    """Every decree read whose publication falls in the window, as
    instruments; the areas only when the precision gate passes (tier 1, or
    a watchlist key)."""
    out = []
    rows = conn.execute("SELECT number, year, name, promulgated, published, url, areas, matched_terms, tier "
                        "FROM uy_decrees WHERE status='read' AND COALESCE(published, promulgated) >= ?",
                        (window_start,)).fetchall()
    for n, y, name, promulgated, published, url, areas, terms, tier in rows:
        terms_l = SL.loads(terms)
        watched = [t[len("watch:"):] for t in terms_l if str(t).startswith("watch:")]
        gate = tier == 1 or bool(watched)
        steps = [SL.step("made", promulgated, url=url), SL.step("registered", published, detail="Diario Oficial",
                                                                url=url)]
        out.append(SL.instrument("impo", "{0}-{1}".format(n, y), name or "Decreto {0}/{1}".format(n, y),
                                 "Decreto {0}/{1}".format(n, y), [s for s in steps if s["date"]],
                                 body="Poder Ejecutivo", url=url, areas=SL.loads(areas) if gate else (),
                                 terms=terms_l if gate else (), tier=tier if gate else None,
                                 watch_keys=watched, refs=[decree_key(n, y)], procedure=PROCEDURE))
    return out


def read(conn, client, today, log):
    from src import uy_store
    uy_store.ensure_schema(conn)
    uy = _uy()
    tax = uy.load_taxonomy()
    if tax is None:
        return SL.got([], gaps=["config/taxonomy-es.yaml is missing: decrees cannot be classified"])
    t = datetime.date.fromisoformat(today)
    window_start = (t - datetime.timedelta(days=SL.WINDOW_DAYS)).isoformat()
    if client is not None:
        client.set_host_throttle("www.impo.com.uy", IMPO_CRAWL_DELAY)
        w = Walker(conn, client, today, tax, SL.SOURCE_SECONDS, log)
        years = [t.year - 1, t.year] if window_start[:4] < str(t.year) else [t.year]
        for y in reversed(years):
            if w.top(y) == 0 and w.time_left():
                w.probe_top(y)
            w.forward(y)
            w.holes(y)
        for y in reversed(years):
            w.backfill(y, window_start)
        tops = ", ".join("{0}: up to {1}".format(y, w.top(y)) for y in years)
        lows = []
        for y in years:
            low = conn.execute("SELECT MIN(number) FROM uy_decrees WHERE year=? AND status='read'", (y,)).fetchone()[0]
            lows.append("{0} from {1}".format(y, low or "-"))
        note = "IMPO: {0} number(s) asked, {1} decree(s) read this run; read {2}; {3}".format(
            w.asked, w.found, tops, ", ".join(lows))
        gaps = w.gaps
    else:
        note, gaps = "offline: decrees already read", []
    return SL.got(instruments(conn, window_start), note=note, gaps=gaps)


SOURCES = (
    SL.Source(code="impo", name="IMPO's decrees base (Registro Nacional de Leyes y Decretos)",
              url=IMPO + "/bases/decretos", read=read, procedure=PROCEDURE),
)
