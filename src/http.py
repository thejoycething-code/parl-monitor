"""HTTP layer for the Parliamentary Monitor.

Everything else in the pipeline depends on this module (handoff section 3).
It encodes the observed behaviour of Parliament's feeds:

  * a fixed User-Agent identifying CitizenGO on every request;
  * a long default timeout (the Written Questions/Statements API is slow and
    flaky: 7 to 30+ seconds, intermittent multi-minute timeouts);
  * up to 3 retries with exponential backoff and jitter (2s, 8s, 20s);
  * a per-host concurrency cap of 4;
  * a 0.2s throttle between sequential calls to the same host;
  * every raw response archived to data/raw/<date>/<feed>_<slug>.json.gz
    *before* parsing, so provenance is never lost.

A term that still fails after all retries raises FetchError. The caller (an
ingester) is responsible for logging that to the `gaps` table and disclosing
it in the edition footer; the HTTP layer stays decoupled from the database.

stdlib only (urllib), so it runs without third-party packages. The clock,
sleeper, jitter source and URL opener are all injectable, which is what makes
the retry/backoff/throttle behaviour deterministically testable (Checkpoint 1
requires demonstrating retry under a simulated timeout).

A HOST THAT REFUSES US IS CLOSED FOR THE RUN (22 October 2026). The House of
Commons' hosts (www.ourcommons.ca, www.noscommunes.ca, www.parl.ca) began
answering 403 to everything from our address on 21 October, and the next
day's ca-weekly still sent them some 230 requests: one per petition number
(184 "[gap] e-N" lines), every committee's report list, the written
questions, the agenda, each member's roles, the associations, the REGS
meetings. Each refusal was a gap of its own, and each request may have
prolonged the block. The Italian Senate's endpoint had done the same the day
before and was given a gate of its own (tools/it_rollcalls.SenatoGate, #329);
this is that gate for every host and every country, in the one place every
request passes:

  * HttpClient counts REFUSALS in a row per host: a request that ends (after
    its retries) in HTTP 401, 403 or 429. At REFUSALS_TO_CLOSE (3) the host
    is CLOSED for the rest of the run: every later request to it raises
    HostClosed (a FetchError, host_skipped=True, attempts 0) without being
    sent. Any answer from the host (a 2xx, a 404, a 5xx, a timeout) resets
    the count: only refusals in a row close a host, so a single forbidden
    document among good ones never does.
  * A firewall's "Request Rejected" page (REJECTION_PAGE) is a refusal too,
    though it comes with HTTP 200: www.lachambre.be's firewall answered 46
    pages in a row with one on 3 November 2026 and none was counted. It is
    counted as a 403, raised as a FetchError and never archived.
  * A robots.txt read is a request like any other: its 403 counts as one
    refusal (src/prov_fetch.read_robots still reads a 401/403 robots.txt as
    "no rules", RFC 9309, and a 429 as "back off this run"), so a host that
    refuses its robots.txt and two pages is closed. A host whose robots.txt
    answers 403 while its pages or API answer (business.senedd.wales's
    ModernGov service) is never closed: each answer resets the count.
  * When the process ends, ONE line per closed host:
    "[gap] host www.ourcommons.ca closed for this run: refused 3 request(s)
    in a row (HTTP 403); 181 request(s) not sent". The collectors' own
    per-request gap lines stop with it (HostClosed carries host_skipped, so
    a loop over one host's pages can stop asking).
  * ACROSS A JOB'S STEPS. A run is one process; a Mini job is a dozen
    collectors in a row. tools/mini_run.sh points PM_HOST_BREAKER at a file
    of its own for each job, emptied when the job starts: the refusals in a
    row are counted across the job's steps, and a host closed by one step is
    closed for the steps after it, so it is not re-asked three times by
    each. Unset (GitHub, the laptop, the tests), the breaker is per process.
A refused redirect hop (RobotsRefused) is our own refusal, not the host's,
and neither counts nor resets.
"""

from __future__ import annotations

import contextlib
import gzip
import http.client
import json
import os
import re
import socket
import ssl
import sys
import threading
import time
import urllib.error
import urllib.request
import weakref
from urllib.parse import urlsplit, urlunsplit

# Intermediate certificates that some servers leave out of their chain
# (browsers fetch them from the CA; Python does not). Each one is the CA's
# own published file and verifies against a root already trusted, so a
# chain still has to reach a root: nothing here is a trust anchor of its
# own. El Salvador's Asamblea serves its leaf alone (11 October 2026), so
# every request failed CERTIFICATE_VERIFY_FAILED. The Azores assembly's agenda.alra.pt does the
# same with DigiCert's Global G2 TLS RSA SHA256 2020 CA1 (21 October 2026;
# the file is DigiCert's own, cacerts.digicert.com, valid to 2031).
# 22 November 2026, four more, each fetched from the URL in the site's own
# certificate (Authority Information Access) and checked to chain to a root
# Python already trusts: GlobalSign RSA OV SSL CA 2018 (Lazio's
# www.consiglio.regione.lazio.it), Certum OV TLS G2 R39 CA (Warmia-Masuria's
# bip.warmia.mazury.pl), home pl DV TLS G2 R35 CA (Lublin's dzienniki.luw.pl)
# and Certum DV TLS G2 R39 CA (Lodz's dziennik.lodzkie.eu, Lesser Poland's
# edziennik.malopolska.uw.gov.pl).
# 10 December 2026, one more the same way: GlobalSign GCC R46 AlphaSSL CA 2025
# (Sardegna's www.consregsardegna.it; GlobalSign's own file, valid to 2029).
# 15 December 2026, one more: FNMT's new root "SERVIDORES SEGUROS G2R" is on no trust list yet, and Aragon's
# bases.cortesaragon.es took a certificate under it the day before. This is FNMT's own cross-signed copy of it
# (sede.fnmt.gob.es, "CRUZADO"), checked to verify against the AC RAIZ FNMT-RCM already trusted; valid to December 2029.
# 20 December 2026, one more: Go Daddy Secure Certificate Authority - G2 (GoDaddy's own file from the leaf's
# AIA, certificates.godaddy.com/repository/gdig2.crt; under Go Daddy Root G2, valid to 2031). The
# Connecticut General Assembly's www.cga.ct.gov sends its leaf alone, so the US states texts reader failed there.
# 22 December 2026, Let's Encrypt's "Generation Y" chain: intermediates YR1 and YR2 under ISRG Root YR, with
# Let's Encrypt's own copy of Root YR cross-signed by ISRG Root X1 (letsencrypt.org/certs/gen-y/; YR2 matches
# the leaf's AIA file byte for byte). Root YR is on few trust lists yet, and East Lindsey, Boston and South
# Holland's Modern.gov hosts send their leaf alone. Chains still end at ISRG Root X1, already trusted.
# Same day: Thawte TLS RSA CA G1 (DigiCert's file from the leaf's AIA, cacerts.thawte.com; under DigiCert Global
# Root G2, valid to 2027). Torridge's Modern.gov host sends its leaf alone.
# Same day: GlobalSign GCC R3 EV TLS CA 2025 (GlobalSign's file from the leaf's AIA, secure.globalsign.com; under
# GlobalSign Root CA - R3, valid to 2027). Hull City Council's cmis.hullcc.gov.uk sends its leaf alone.
# Same day: GeoTrust TLS RSA CA G1 (DigiCert's published file, cacerts.digicert.com; under DigiCert Global Root G2,
# valid to 2027). Plymouth's democracy.plymouth.gov.uk sends its leaf alone.
TLS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config", "tls")


def tls_context():
    """The default verifying context plus the intermediates in config/tls."""
    ctx = ssl.create_default_context()
    if os.path.isdir(TLS_DIR):
        for name in sorted(os.listdir(TLS_DIR)):
            if name.endswith(".pem"):
                ctx.load_verify_locations(cafile=os.path.join(TLS_DIR, name))
    return ctx


def ffmpeg_env(base=None, url=None):
    """ffmpeg_env_tls, plus the host's in-country proxy when url is routed (src/geo_routes.py)."""
    env = _ffmpeg_env_tls(base)
    if url:
        from src import geo_routes
        env = geo_routes.child_env(url, base=env)
    return env


def _ffmpeg_env_tls(base=None):
    """The environment for an ffmpeg (or other OpenSSL) child: SSL_CERT_FILE names a bundle of the trusted roots
    plus the intermediates in config/tls, so a host that leaves its intermediate out of the handshake still
    verifies. 9 December 2026: vod.leg.bc.ca (British Columbia's video archive) omits Sectigo Public Server
    Authentication CA OV R36; ffmpeg's -ca_file reaches only an HLS stream's first request, the environment
    reaches every one. Verification stays on. Without a root store to start from, the environment is unchanged."""
    import tempfile
    env = dict(os.environ if base is None else base)
    roots = None
    try:
        import certifi
        roots = certifi.where()
    except ImportError:
        paths = ssl.get_default_verify_paths()
        roots = next((p for p in (paths.cafile, paths.openssl_cafile) if p and os.path.exists(p)), None)
    if not roots or not os.path.isdir(TLS_DIR):
        return env
    parts = [open(roots, encoding="utf-8").read()]
    for name in sorted(os.listdir(TLS_DIR)):
        if name.endswith(".pem"):
            with open(os.path.join(TLS_DIR, name), encoding="utf-8") as fh:
                parts.append(fh.read())
    path = os.path.join(tempfile.gettempdir(), "parl-monitor-ca-%d.pem" % os.getuid())
    text = "\n".join(parts)
    try:
        with open(path, encoding="utf-8") as fh:
            same = fh.read() == text
    except OSError:
        same = False
    if not same:
        tmp = path + ".%d" % os.getpid()
        with open(tmp, "w", encoding="utf-8") as fh:
            fh.write(text)
        os.replace(tmp, path)
    env["SSL_CERT_FILE"] = path
    return env


# THE ONE PLACE PLAIN HTTP IS ALLOWED. Every source is fetched over https
# (tests/test_db_state.PlainHttpTests fails on any other http:// URL in src/
# or tools/). Each entry here is a single, dated, named exception decided by
# Chris; the test accepts an http:// URL only if it starts with an entry's
# prefix, and HttpClient refuses anything on an excepted host outside it, and
# any POST over plain HTTP.
#
#   alep (13 October 2026, Chris: "Allow the narrow exception"): the
#     Assembleia Legislativa do Paraná's documented open-data API
#     (transparencia.assembleia.pr.leg.br/servicos/dados-abertos names its
#     base URL as webservices.assembleia.pr.leg.br/api/public, plain HTTP).
#     Its https port presents a self-signed "BLACKHOLE" certificate and
#     answers 403, from the UK and from GitHub's runners, and the same paths
#     on the https bill search demand a reCAPTCHA token (never bypassed). It
#     is the only readable source for Paraná's bills and their stages.
#     Conditions: GET only, the honest User-Agent, no credentials; every
#     item it gives is marked "(via ALEP open data, unencrypted)" in the
#     edition, and a law it names is cross-checked against the Casa Civil's
#     https law list, a mismatch recorded as a gap rather than trusted
#     (tools/br_alep.py). The same host's robots.txt is read over the same
#     scheme on every run.
PLAIN_HTTP_EXCEPTIONS = {
    "alep": {
        "prefix": "http://webservices.assembleia.pr.leg.br/api/public/",
        "robots": "http://webservices.assembleia.pr.leg.br/robots.txt",
        "date": "2026-10-13",
        "decided_by": "Chris Joyce",
        "decision": "Allow the narrow exception",
        "reason": ("ALEP's documented open-data API (Paraná's bills and stages) answers only "
                   "plain HTTP; its https port presents a self-signed certificate and answers 403"),
        "methods": ("GET",),
    },
}


def plain_http_allowed(url, method="GET"):
    """True when `url` may be fetched: any non-http URL, or a plain-HTTP URL
    under an entry of PLAIN_HTTP_EXCEPTIONS (its prefix, or its robots.txt)
    with a method that entry allows. Anything else over http:// is False."""
    if not (url or "").lower().startswith("http://"):
        return True
    for entry in PLAIN_HTTP_EXCEPTIONS.values():
        if method.upper() in entry["methods"] and (
                url.startswith(entry["prefix"]) or url == entry["robots"]):
            return True
    return False


def _refused_plain(url, method):
    """The reason a request must not be sent, or None. Only for a POST over
    plain HTTP, or a request to an excepted host outside its entry: every
    other URL is left exactly as it was (the static test keeps http://
    literals out of the code)."""
    if not (url or "").lower().startswith("http://"):
        return None
    host = urlsplit(url).netloc.lower()
    on_excepted = any(urlsplit(e["prefix"]).netloc == host for e in PLAIN_HTTP_EXCEPTIONS.values())
    if method.upper() != "GET" or on_excepted:
        if not plain_http_allowed(url, method):
            return "plain HTTP {0} refused (not in src/http.PLAIN_HTTP_EXCEPTIONS)".format(method.upper())
    return None


DEFAULT_CONTACT = "cjoyce@citizengo.net"
USER_AGENT_TEMPLATE = "CitizenGO-ParlMonitor/1.0 (contact: {contact})"

# 60s per-request timeout for the slow WQ/statements API (Christopher,
# 2026-08-17). Measured, not guessed: multi-word PQ search terms routinely
# exceed 35s, so five of them failed after four attempts each in the 17 August
# pull. In a timed test "age assurance" succeeded only after 115s of attempts
# and backoff, while single-word terms returned in 14-18s. 35s was cutting off
# queries that were going to answer.
DEFAULT_TIMEOUT = 60.0
# Hosts whose first byte comes later than DEFAULT_TIMEOUT allows on a bad day:
# the per-attempt timeout is raised to this floor for them, whatever the
# caller asked (9 December 2026). nslegislature.ca's Hansard pages took 18 s
# and 39 s to the first byte from the Mini that morning, and on 2 December the
# index timed out at 60 s, so the session's sittings were not listed.
# 22 December 2026: Halton's Modern.gov service (moderngov.halton.gov.uk) took 10 s for one meeting that
# morning and ran past 60 s four times in a row for 13 meetings during the council backfill.
HOST_TIMEOUT_FLOOR = {"nslegislature.ca": 150.0, "moderngov.halton.gov.uk": 150.0}
# handoff section 3: exponential backoff with jitter, 2s/8s/20s between tries.
DEFAULT_BACKOFF = (2.0, 8.0, 20.0)
DEFAULT_MAX_RETRIES = 3
DEFAULT_THROTTLE = 0.2
DEFAULT_HOST_CONCURRENCY = 4
PART_BYTES = 2 * 1024 * 1024    # get_bytes_in_parts: under the 2.9 MB the shortest cut-off measured
MAX_PARTS = 1000
PART_TRIES = 6                  # rounds of the retry ladder per part (4 attempts each)
# Never actually contended today: every sweep in run_weekly.py is a sequential
# `for term in terms` loop and the phases run one after another, so the
# semaphore below always has a free slot. Worth knowing before blaming it for
# anything -- a commit message on 2026-08-17 wrongly attributed the Written
# Questions 500s to our own parallelism. Tuning this number changes nothing
# until a caller genuinely fetches in parallel.

# 4xx errors are the caller's fault (e.g. What's On returns 400 on ranges over
# four weeks); never retry those. 5xx and 429 are transient; retry them.
# 500 gets TWO attempts. It was briefly raised to three on 2026-08-17 and the
# measurement did not support it: across twelve terms, ten answered first
# time and the two that did not failed every attempt, so the third rescued
# nothing while costing ~45s each time it was spent. The second attempt does
# earn its place ("Cass-Review": 500, then 177).
# Retrying harder is the wrong shape of fix anyway. Written Questions
# failures cluster on a term for a WINDOW rather than for good --
# "border-security" failed 4/4 in ten minutes and succeeded 3/3 in the next
# ten -- so what rescues a term is distance in time, not another try ten
# seconds later. That is run_weekly.resweep_pq_gaps, at the end of the pull.
# 429 and the gateway errors stay fully retryable; those were never in doubt.
_RETRYABLE_STATUS = frozenset({429, 500, 502, 503, 504})
_LIMITED_RETRY_STATUS = frozenset({500})
_LIMITED_RETRY_ATTEMPTS = 2


# A 429's Retry-After is honoured up to this many seconds; a longer ask is
# cut to it (the retry then most likely fails and becomes a gap).
RETRY_AFTER_CAP_S = 60.0


def _retry_after_seconds(headers):
    """A 429's Retry-After as seconds (0.0 when absent, unreadable or an
    HTTP date), capped at RETRY_AFTER_CAP_S."""
    try:
        value = float((headers or {}).get("Retry-After") or 0)
    except (TypeError, ValueError):
        return 0.0
    return max(0.0, min(value, RETRY_AFTER_CAP_S))


_TEXTUAL = re.compile(r"text/|json|xml|html")


def _maybe_gunzip(raw, headers):
    """Decompress a gzip-encoded reply (X14).

    Only when the server says it compressed (Content-Encoding: gzip):
    urllib never decompresses for us. A body that claims gzip and is not is
    returned as received rather than lost.
    """
    encoding = ctype = ""
    if headers is not None:
        try:
            encoding = (headers.get("Content-Encoding") or "").lower()
            ctype = (headers.get("Content-Type") or "").lower()
        except AttributeError:
            encoding = ctype = ""
    if "gzip" not in encoding:
        # A text reply whose body is gzip with no Content-Encoding (8 December
        # 2026: edoc.sabor.hr's IIS sends every transcript page so, unasked,
        # labelled text/html): no HTML, JSON or XML starts with the gzip magic,
        # so it is unpacked. A binary type (application/gzip) is left alone.
        if not (raw[:2] == b"\x1f\x8b" and _TEXTUAL.search(ctype)):
            return raw
    try:
        return gzip.decompress(raw)
    except (OSError, EOFError):
        return raw


def _release_store_writes():
    """Commit any store connection of this thread still inside a write
    transaction before a request goes out, when the history backfill asks for
    it (src/db.COMMIT_BEFORE_FETCH_ENV; 24 October 2026: Chris, "fix the
    Ecuador lock issue now"). A collector's paced request must never be sent
    while it holds SQLite's one write lock: the other plans on the store wait
    on it and die "database is locked"."""
    db = sys.modules.get("src.db")
    if db is not None and getattr(db, "_LIVE", None) is not None:
        db.release_write_lock()


class FetchError(Exception):
    """Raised when a request still fails after all retries are exhausted.

    Carries enough context for the caller to record a `gaps` row: the URL,
    the feed/slug it was archiving under, how many attempts were made, and the
    underlying error.
    """

    def __init__(self, url, feed, slug, attempts, cause):
        self.url = url
        self.feed = feed
        self.slug = slug
        self.attempts = attempts
        self.cause = cause
        super().__init__(
            "fetch failed after {n} attempt(s) for {feed}/{slug}: {url} ({cause})".format(
                n=attempts, feed=feed, slug=slug, url=url, cause=cause
            )
        )


class RobotsRefused(FetchError):
    """A request robots.txt does not allow; it was never sent.

    Defined here (13 October 2026) rather than in src/robots_guard, which
    re-exports it, so the redirect check below can raise it: a redirect
    hop that robots.txt disallows is refused by HttpClient itself."""

    def __init__(self, url, feed, slug, reason, host_skipped=False):
        super().__init__(url, feed, slug, 0, reason)
        self.reason = reason
        self.host_skipped = host_skipped

    def __str__(self):
        return self.reason


class HostClosed(FetchError):
    """A request to a host that refused us earlier in this run; never sent
    (22 October 2026, module docstring). host_skipped=True, as a
    RobotsRefused for an unreachable host is, so a collector looping over
    one host's pages can stop asking it."""

    host_skipped = True
    host_closed = True

    def __init__(self, url, feed, slug, host, reason):
        super().__init__(url, feed, slug, 0, reason)
        self.host = host
        self.reason = reason

    def __str__(self):
        return "{0} not asked: {1}".format(self.host, self.reason)


# The circuit breaker (module docstring): refusals in a row that close a
# host, the statuses that are refusals, and the environment variable naming
# a job's shared file of closed hosts.
REFUSALS_TO_CLOSE = 3
REFUSAL_STATUS = frozenset({401, 403, 429})
BREAKER_ENV = "PM_HOST_BREAKER"

# BREAKER SCOPES (13 November 2026). A keyed API that shares its host with
# public pages gets a breaker of its own, so a refused key closes the API and
# nothing else. Hungary's W-API answers HTTP 401 to our access code since 4
# November while the rest of www.parlament.hu (papers' PDFs, member pages)
# answers the Mac Mini normally; the 11 November run closed the whole host
# after three W-API refusals and lost the 29 amendment PDFs with it. A URL
# under a listed prefix counts and is closed under '<host><prefix>'; every
# other URL on the host keeps the host's own breaker.
BREAKER_SCOPES = {
    "www.parlament.hu": ("/cgi-bin/web-api-pub/",),
}


def breaker_key(url):
    """The breaker a URL counts under: its host, or '<host><prefix>' when the
    path is under one of the host's BREAKER_SCOPES."""
    parts = urlsplit(url)
    host = parts.netloc
    for prefix in BREAKER_SCOPES.get(host.lower(), ()):
        if parts.path.startswith(prefix):
            return host + prefix
    return host


# PACING FOR THE HISTORY BACKFILL (23 October 2026: Chris, "backfill everyone
# back to 2010"). tools/history_backfill.py runs the existing collectors as
# subprocesses, years at a time, and every request they send passes here, so
# the backfill's pace is set in ONE place from the environment, without
# touching a collector. Unset (every weekly, every test), nothing changes.
#
#   PM_PACE_FLOOR=2.0              every host at least this many seconds apart
#   PM_PACE_HOSTS=h=5,.d=6         a larger floor for named hosts (a host that
#                                  refused us before; a permission's terms)
#   PM_BLOCKED_HOSTS=h,.d          never sent: refused here as HostClosed
#                                  (.ourcommons.ca, .parl.ca, www.aph.gov.au ...)
#                                  A name starting with '.' is a domain and
#                                  every host under it; else that host only.
#   PM_HOST_CAP=N                  at most N requests to one host in the job;
#   PM_HOST_COUNTS=<file>          counted across the job's steps in this file
#   PM_REFUSALS_TO_CLOSE=N         the breaker's count (default 3) for this run
#
# The floor is kept with its own clock per host, beside (never instead of)
# the client's throttle and a robots.txt Crawl-delay: the larger wins. A 429
# under pacing is retried ONCE, after Retry-After or PACE_429_WAIT_S,
# whichever is longer; a second refusal is a FetchError the breaker counts.
PACE_FLOOR_ENV = "PM_PACE_FLOOR"
PACE_HOSTS_ENV = "PM_PACE_HOSTS"
BLOCKED_HOSTS_ENV = "PM_BLOCKED_HOSTS"
HOST_CAP_ENV = "PM_HOST_CAP"
HOST_COUNTS_ENV = "PM_HOST_COUNTS"
REFUSALS_ENV = "PM_REFUSALS_TO_CLOSE"
PACE_429_WAIT_S = 30.0


def _host_matches(host, names):
    """True when `host` is one of `names`. A name starting with a dot
    ('.parl.ca') is a suffix: the domain and every host under it; any other
    name is that host exactly (aph.gov.au is refused, handbookapi.aph.gov.au,
    a documented API, is not)."""
    host = (host or "").lower().split(":")[0]
    for n in names:
        if n.startswith("."):
            if host == n[1:] or host.endswith(n):
                return True
        elif host == n:
            return True
    return False


@contextlib.contextmanager
def _file_lock(path):
    """An exclusive lock beside a job's shared file, for the read-modify-write
    of its counts (23 October 2026: Chris, 'expedite ... running
    concurrently on the Mini': several backfill plans of one job now update
    PM_HOST_COUNTS and PM_HOST_BREAKER at once). Never fails a request: no
    fcntl, or an unopenable lock file, means no lock."""
    fh = None
    try:
        import fcntl
        fh = open(path + ".lock", "a")
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
    except (ImportError, OSError):
        if fh is not None:
            fh.close()
        fh = None
    try:
        yield
    finally:
        if fh is not None:
            try:
                import fcntl
                fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
            finally:
                fh.close()



class Pacing:
    """The backfill's pace, read from the environment (see above)."""

    def __init__(self, env=None):
        env = os.environ if env is None else env
        self.floor = float(env.get(PACE_FLOOR_ENV) or 0.0)
        self.hosts = {}
        for part in (env.get(PACE_HOSTS_ENV) or "").split(","):
            if "=" in part:
                h, v = part.split("=", 1)
                self.hosts[h.strip().lower()] = float(v)
        self.blocked = tuple(h.strip().lower() for h in (env.get(BLOCKED_HOSTS_ENV) or "")
                             .split(",") if h.strip())
        self.cap = int(env.get(HOST_CAP_ENV) or 0)
        self.counts_file = env.get(HOST_COUNTS_ENV) or None
        self.refusals = int(env.get(REFUSALS_ENV) or 0)
        self.counts = {}
        self.last = {}

    @property
    def active(self):
        return bool(self.floor or self.hosts or self.blocked or self.cap)

    def interval(self, host):
        named = [v for n, v in self.hosts.items() if _host_matches(host, (n,))]
        return max([self.floor] + named)

    def refusal(self, host):
        """Why a request to `host` is not sent, or None."""
        if self.blocked and _host_matches(host, self.blocked):
            return "never requested by the history backfill (blocked host)"
        if self.cap and self.count(host) >= self.cap:
            return "request cap {0} reached for this run".format(self.cap)
        return None

    def count(self, host):
        if self.counts_file:
            try:
                with open(self.counts_file) as fh:
                    return int(json.load(fh).get(host, 0))
            except (OSError, ValueError):
                return 0
        return self.counts.get(host, 0)

    def add(self, host):
        self.counts[host] = self.counts.get(host, 0) + 1
        if not self.counts_file:
            return
        with _file_lock(self.counts_file):
            try:
                with open(self.counts_file) as fh:
                    data = json.load(fh)
            except (OSError, ValueError):
                data = {}
            data[host] = int(data.get(host, 0)) + 1
            tmp = "{0}.{1}.tmp".format(self.counts_file, os.getpid())
            with open(tmp, "w") as fh:
                json.dump(data, fh)
            os.replace(tmp, self.counts_file)


# A web application firewall's refusal page, answered with HTTP 200 (3
# November 2026: www.lachambre.be's F5 firewall answered 46 dossier pages in
# a row with it, 10:12-10:16 UTC, and the breaker never counted one because
# the status was 200). Its fixed wording, on a small page only, so a real
# document quoting the phrase is never mistaken for one.
REJECTION_PAGE = re.compile(
    rb"<title>\s*Request Rejected\s*</title>|The requested URL was rejected\. "
    rb"Please consult with your administrator\.", re.I)
REJECTION_PAGE_MAX_BYTES = 4096


# A browser check sent as a 200 (8 December 2026: debates.parlamento.pt
# answers every Diário full-text page, ?sft=true, with "Verificação do
# navegador", a page of about 8 KB that runs /errors/js-check.js and asks for
# JavaScript and cookies). The project never passes such a check: it is a
# refusal, counted and never parsed as the page asked for.
BROWSER_CHECK_PAGE = re.compile(rb'<script[^>]+src="/errors/js-check\.js"', re.I)
BROWSER_CHECK_MAX_BYTES = 32768


def rejection_page(body):
    """True when `body` is a firewall's 'Request Rejected' page or a
    browser check (BROWSER_CHECK_PAGE)."""
    if not isinstance(body, (bytes, bytearray)):
        return False
    if len(body) <= BROWSER_CHECK_MAX_BYTES and BROWSER_CHECK_PAGE.search(body):
        return True
    if len(body) > REJECTION_PAGE_MAX_BYTES:
        return False
    return bool(REJECTION_PAGE.search(body))


def refusal_status(exc):
    """The HTTP status of a refusal (401, 403, 429) a FetchError or an
    HTTPError carries, else None."""
    cause = getattr(exc, "cause", exc)
    code = getattr(cause, "code", None)
    if not isinstance(code, int):
        hit = re.search(r"HTTP(?: Error)? (\d{3})\b", str(cause))
        code = int(hit.group(1)) if hit else None
    return code if code in REFUSAL_STATUS else None


# UNREACHABLE HOSTS IN A DAILY SWEEP (17 December 2026). In the first Europe
# sweep, edziennik.gdansk.uw.gov.pl and ogd.parl.apps.be.ch never answered:
# each request waited out its timeout on every rung of the retry ladder, about
# 6 and 7 minutes of a 20-minute job. In a daily sweep (SWEEP_MODE=daily) a
# host that leaves DOWN_TO_CLOSE requests in a row unanswered (timeouts and
# connection errors after their retries, no HTTP status) is closed for the run
# like a refusing host; tomorrow's sweep, and the weekly, ask it again. Any
# answer resets the count. PM_DOWN_TO_CLOSE=N sets the count (0: off); a
# weekly (no SWEEP_MODE) keeps waiting as before.
DOWN_TO_CLOSE_DAILY = 2
DOWN_ENV = "PM_DOWN_TO_CLOSE"


def down_to_close(env=None):
    env = os.environ if env is None else env
    raw = (env.get(DOWN_ENV) or "").strip()
    if raw:
        try:
            return max(0, int(raw))
        except ValueError:
            return 0
    return DOWN_TO_CLOSE_DAILY if (env.get("SWEEP_MODE") or "").strip() == "daily" else 0


def unreachable(exc):
    """True when a FetchError ended with no answer from the host at all: a
    timeout or connection error, not an HTTP status."""
    if exc is None or isinstance(exc, (RobotsRefused, HostClosed)):
        return False
    if getattr(exc, "host_skipped", False) or not getattr(exc, "attempts", 0):
        return False
    cause = getattr(exc, "cause", None)
    if isinstance(cause, urllib.error.HTTPError) or getattr(cause, "code", None):
        return False
    if not isinstance(cause, (urllib.error.URLError, socket.timeout, TimeoutError, OSError)):
        return False
    return not re.search(r"HTTP(?: Error)? \d{3}\b", str(cause))


def _read_shared(path):
    """A job's shared breaker file: {host: {"reason": ..., "at": ...}} for a
    closed host, {host: {"in_a_row": n}} for refusals counted so far. {}
    when missing or unreadable."""
    try:
        with open(path, encoding="utf-8") as fh:
            got = json.load(fh)
    except (OSError, ValueError):
        return {}
    return got if isinstance(got, dict) else {}


def _shared_closed(path):
    """{host: reason} for the hosts closed earlier in the job."""
    return {h: str(v.get("reason")) for h, v in _read_shared(path).items()
            if isinstance(v, dict) and v.get("reason")}


def _shared_count(path, host):
    """Refusals in a row of `host` counted by earlier steps of the job."""
    v = _read_shared(path).get(host)
    try:
        return int(v.get("in_a_row") or 0) if isinstance(v, dict) and not v.get("reason") else 0
    except (TypeError, ValueError):
        return 0


def _write_shared(path, host, entry):
    """Set `host`'s entry in a job's shared breaker file (a closed host is
    never reopened). Never fails a request."""
    try:
        with _file_lock(path):
            got = _read_shared(path)
            if isinstance(got.get(host), dict) and got[host].get("reason"):
                return
            got[host] = entry
            tmp = "{0}.{1}.tmp".format(path, os.getpid())
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(got, fh, indent=1, sort_keys=True)
            os.replace(tmp, path)
    except OSError:
        pass


def _share_closed(path, host, reason):
    _write_shared(path, host, {"reason": reason,
                               "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})


class ClosedHosts:
    """For a collector's loop: HostClosed refusals counted per host and given
    back as ONE gap each, instead of a gap per page never asked for.

        closed = ClosedHosts()
        ...
        except FetchError as exc:
            if closed.take(exc):
                continue                  # or break: the host is closed
            gaps.append(...)
        gaps += closed.gaps()
    """

    def __init__(self):
        self.hosts = {}             # host -> [reason, requests not sent]

    def take(self, exc):
        """True (and counted) when `exc` says the whole host is skipped this
        run: a HostClosed, or a RobotsRefused for a host whose robots.txt
        could not be read (host_skipped). Else False: an ordinary gap."""
        if getattr(exc, "host_closed", False):
            host = exc.host
        elif isinstance(exc, RobotsRefused) and exc.host_skipped:
            host = urlsplit(exc.url or "").netloc
        else:
            return False
        held = self.hosts.setdefault(host, [getattr(exc, "reason", str(exc)), 0])
        held[1] += 1
        return True

    def gaps(self, what="page(s)"):
        return ["{0} not asked for {1} {2} this run: {3}".format(host, n, what, reason)
                for host, (reason, n) in sorted(self.hosts.items())]


# A DOOR THAT REFUSES ONE RUNNER IS ASKED AGAIN, TWICE (24 October 2026:
# Chris, "add the retry"). senate.gov refuses some networks and answers
# others; GitHub's runners are usually among the answered, but on 24 October
# at 05:06Z one runner was refused the Senate's session menu and the whole
# US division watch failed on a single request: a 403 is a caller's fault to
# the retry ladder above, so it was asked once. retry_refused asks such a
# "door" (the one request a run cannot do without) at most REFUSAL_ATTEMPTS
# times in all, waiting REFUSAL_RETRY_WAITS between (or the server's
# Retry-After, capped at RETRY_AFTER_CAP_S, when it asks for longer), and only
# when the failure is a network error, a 5xx, or a refusal (403, 408, 429).
# Each attempt is ONE request (the client's own ladder is held at no retries
# meanwhile), so a door is never asked more than three times a run. A request
# never sent (robots.txt says no, the host is closed) is not retried; a 404 or
# 400 is not either. When every attempt fails the last FetchError is raised,
# counting them all, so the caller's gap and failure alert stand as before.
REFUSAL_ATTEMPTS = 3
REFUSAL_RETRY_WAITS = (20.0, 60.0)
RETRY_REFUSED_STATUS = frozenset({403, 408, 429})


def _retryable_failure(exc):
    """True when a FetchError is worth one more try later: a network error,
    a 5xx, or a refusal (RETRY_REFUSED_STATUS). Never a request that was not
    sent (RobotsRefused, HostClosed: attempts 0)."""
    if isinstance(exc, (RobotsRefused, HostClosed)) or getattr(exc, "host_skipped", False):
        return False
    if not getattr(exc, "attempts", 0):
        return False
    cause = getattr(exc, "cause", None)
    if isinstance(cause, urllib.error.HTTPError):
        return cause.code in RETRY_REFUSED_STATUS or cause.code >= 500
    if isinstance(cause, (urllib.error.URLError, socket.timeout, TimeoutError, OSError,
                          http.client.IncompleteRead)):
        hit = re.search(r"HTTP (\d{3})\b", str(cause))      # curl's fallback reports a status
        if hit:
            code = int(hit.group(1))
            return code in RETRY_REFUSED_STATUS or code >= 500
        return True
    return False


@contextlib.contextmanager
def _single_attempts(client):
    """Hold the HttpClient under `client` (a GuardedClient or the client
    itself) at max_retries=0 for the block, so each call is one request."""
    inner = client
    while not isinstance(inner, HttpClient) and getattr(inner, "_client", None) is not None:
        inner = inner._client
    if not isinstance(inner, HttpClient):
        yield
        return
    held = inner.max_retries
    inner.max_retries = 0
    try:
        yield
    finally:
        inner.max_retries = held


def retry_refused(client, call, what, waits=REFUSAL_RETRY_WAITS, sleep=None, log=print):
    """call() (which fetches through `client`), at most len(waits) + 1 times
    (block comment above). Returns what call() returns; raises the last
    FetchError, its attempts counting every try, when all fail."""
    sleep = sleep or time.sleep
    total = len(waits) + 1
    for attempt in range(1, total + 1):
        try:
            with _single_attempts(client):
                return call()
        except FetchError as exc:
            if not _retryable_failure(exc):
                raise
            if attempt >= total:
                raise FetchError(exc.url, exc.feed, exc.slug, attempt, exc.cause)
            wait = waits[attempt - 1]
            cause = exc.cause
            if isinstance(cause, urllib.error.HTTPError):
                wait = max(wait, _retry_after_seconds(cause.headers))
            log("  [retry] {0}: attempt {1} of {2} failed ({3}); asking again in {4:.0f}s".format(
                what, attempt, total, str(cause)[:60], wait))
            sleep(wait)


class _Breaker:
    """One host's refusals in a row, and whether it is closed."""

    def __init__(self):
        self.in_a_row = 0
        self.down_in_a_row = 0      # requests in a row the host never answered
        self.closed = None          # the reason, once closed
        self.skipped = 0            # requests not sent since


class _RedirectBlocked(Exception):
    """Raised inside urllib's redirect handling when a hop is refused.
    Deliberately not an OSError, so the retry ladder never retries it;
    _request_with_retries turns it into RobotsRefused."""

    def __init__(self, reason, host_skipped=False):
        super().__init__(reason)
        self.reason = reason
        self.host_skipped = host_skipped


# REDIRECTS ARE CHECKED HOP BY HOP (13 October 2026). docs.un.org/<symbol>
# ?direct=true began answering 302 to documents.un.org/api/symbol/access, a
# path documents.un.org/robots.txt disallows, and urllib followed it: the
# robots check had been made on the first URL only. Now every robots-checked
# client (src/robots_guard.GuardedClient, src/prov_fetch.Context) registers
# a redirect guard on its HttpClient, and _RedirectHandler asks every guard
# about every hop BEFORE requesting it. A refused hop raises RobotsRefused
# with "robots.txt disallows <hop> (redirected from <first url>)"; nothing is
# sent to the refused URL. A robots.txt file itself is always fetchable.


def _is_robots_txt(url):
    return urlsplit(url).path == "/robots.txt"


# RFC 9309 2.3.1.2: a robots.txt read follows "at least five consecutive
# redirects"; past that the file MAY be taken as unavailable (no rules). We
# follow exactly five (16 October 2026, Chris), in urllib and in the curl
# fallback alike; src/prov_fetch.read_robots reads a sixth as unavailable.
ROBOTS_MAX_REDIRECTS = 5


def _guard_hop(client_ref, req, new):
    """Ask the client's redirect guards about the hop `new` (a Request),
    remembering the first URL of the chain; raise _RedirectBlocked if any
    guard refuses."""
    if new is None:
        return None
    origin = getattr(req, "_pm_origin", None) or req.full_url
    new._pm_origin = origin
    new._pm_hops = getattr(req, "_pm_hops", 0) + 1
    if _is_robots_txt(origin) and new._pm_hops > ROBOTS_MAX_REDIRECTS:
        raise urllib.error.HTTPError(
            new.full_url, 310, "robots.txt redirected more than {0} times".format(
                ROBOTS_MAX_REDIRECTS), None, None)
    client = client_ref()
    # A robots.txt read follows its redirects unasked, wherever they go
    # (RFC 9309 2.3.1.2): asking robots.txt about a hop of a robots.txt read
    # would read robots.txt again, recursively (a robots.txt that redirects
    # to a login page did exactly that, 13 October 2026).
    if client is not None and not _is_robots_txt(origin) and not _is_robots_txt(new.full_url):
        refused = client.redirect_refusal(new.full_url, origin)
        if refused:
            raise _RedirectBlocked(*refused)
    return new


def drop_default_port(url):
    """'https://app.parlamento.pt:443/x' -> 'https://app.parlamento.pt/x'. A
    redirect that names the scheme's own port is the same host: without this the
    client paced it, and asked its robots.txt, as a second host (Portugal's file
    host, 20 December 2026, whose ':443' robots.txt drops the connection)."""
    try:
        parts = urlsplit(url)
    except ValueError:
        return url
    default = {"https": 443, "http": 80}.get(parts.scheme)
    try:
        port = parts.port
    except ValueError:
        return url
    if default is None or port != default:
        return url
    host = parts.netloc.rsplit(":", 1)[0]
    return urlunsplit((parts.scheme, host, parts.path, parts.query, parts.fragment))


class _RedirectHandler(urllib.request.HTTPRedirectHandler):
    """urllib's redirect handler, asking the client's redirect guards first."""

    def __init__(self, client):
        self._client_ref = weakref.ref(client)

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        new = super().redirect_request(req, fp, code, msg, headers, drop_default_port(newurl))
        return _guard_hop(self._client_ref, req, new)


def _install_redirect_check(opener, client):
    """An opener passed in by a collector (its own TLS context, a cookie
    jar) carries urllib's plain redirect handler: wrap that handler's
    redirect_request so its hops are asked too. A test double with no
    handlers is left alone (the final-URL check in _request_once still
    applies)."""
    ref = weakref.ref(client)
    for handler in getattr(opener, "handlers", None) or []:
        if (isinstance(handler, urllib.request.HTTPRedirectHandler)
                and not isinstance(handler, _RedirectHandler)
                and not getattr(handler, "_pm_guarded", False)):
            plain = handler.redirect_request

            def guarded(req, fp, code, msg, headers, newurl, _plain=plain, _ref=ref):
                return _guard_hop(_ref, req, _plain(req, fp, code, msg, headers, drop_default_port(newurl)))

            handler.redirect_request = guarded
            handler._pm_guarded = True


def slugify(value, max_length=80):
    """Filesystem-safe slug for raw-archive filenames."""
    value = (value or "").strip().lower()
    value = re.sub(r"[^a-z0-9]+", "-", value)
    value = value.strip("-")
    if len(value) > max_length:
        value = value[:max_length].rstrip("-")
    return value or "response"


# ONE PACE PER HOST ACROSS JOBS (14 November 2026). Collectors now run side
# by side on the Mac Mini (tools/mini_run.sh step 0c), and each process's
# throttle knows only its own requests: a history backfill and the weekly of
# the same parliament would each keep their own gap and together ask the host
# twice as often. tools/mini_run.sh exports PM_HOST_PACE_DIR; every request
# then also waits out the host's gap since ANY job's last request to it, kept
# in <dir>/<host> (wall-clock seconds) under an flock. Unset (tests, GitHub,
# a laptop): nothing changes. Never fails a request: no fcntl or an
# unwritable folder means no shared wait.
HOST_PACE_ENV = "PM_HOST_PACE_DIR"


def shared_gap(host, gap, sleep=time.sleep, wall=time.time, env=None):
    """Wait until `gap` seconds have passed since any job's last request to
    `host`, then record this one. True when it waited."""
    folder = (os.environ if env is None else env).get(HOST_PACE_ENV)
    if not folder or not host or gap <= 0:
        return False
    try:
        import fcntl
    except ImportError:                                      # pragma: no cover
        return False
    name = re.sub(r"[^A-Za-z0-9._-]", "_", host.lower())[:200]
    path = os.path.join(folder, name)
    waited = False
    try:
        os.makedirs(folder, exist_ok=True)
        with open(path + ".lock", "a") as fh:
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
            try:
                try:
                    with open(path) as last_fh:
                        last = float(last_fh.read().strip() or 0)
                except (OSError, ValueError):
                    last = 0.0
                # Capped, not skipped, past the gap: the stamp is written to
                # the millisecond, so read straight after a write the wait can
                # be a hair over `gap`, and `0 < wait <= gap` then sent two
                # requests back to back (tests/test_host_pace.py failed 2 in 15
                # on the Mini, 22 November 2026). A stamp far in the future (a
                # clock step) still costs at most one gap.
                wait = min(last + gap - wall(), gap)
                if wait > 0:
                    sleep(wait)
                    waited = True
                with open(path, "w") as out:
                    out.write("{0:.3f}".format(wall()))
            finally:
                fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
    except OSError:
        return waited
    return waited


# Fetch timing per host (16 December 2026, daily sweeps of every parliament):
# how long each job spent on the wire against how long it waited on purpose
# (its own throttle, the Mini's shared per-host gap, retry backoff). Printed
# at exit as "[fetch]" lines and, with PM_FETCH_STATS naming a file, one JSON
# line per process appended to it (tools/fetch_stats.py sums them). Off (no
# lines) without PM_FETCH_STATS. Never fails a request.
FETCH_STATS_ENV = "PM_FETCH_STATS"
FETCH_STATS_LINES = 8
_FETCH = {}
_FETCH_GUARD = threading.Lock()
_FETCH_TOLD = []


def fetch_note(host, requests=0, nbytes=0, net=0.0, wait=0.0, retries=0, errors=0,
               not_modified=0, repeats=0, repeat_bytes=0, offers=0):
    """Add to `host`'s totals for this process. repeats: bodies byte-identical
    to the URL's last (src/http_validators.py); offers: replies carrying an
    ETag or Last-Modified."""
    if not host:
        return
    with _FETCH_GUARD:
        row = _FETCH.setdefault(host, [0, 0, 0.0, 0.0, 0, 0, 0, 0, 0, 0])
        row[0] += requests
        row[1] += nbytes
        row[2] += net
        row[3] += wait
        row[4] += retries
        row[5] += errors
        row[6] += not_modified
        row[7] += repeats
        row[8] += repeat_bytes
        row[9] += offers
    if not _FETCH_TOLD:
        _FETCH_TOLD.append(True)
        import atexit
        atexit.register(fetch_report)


def fetch_totals():
    """{host: {requests, bytes, net_s, wait_s, retries, errors, not_modified}}."""
    with _FETCH_GUARD:
        return {h: {"requests": r[0], "bytes": r[1], "net_s": round(r[2], 2),
                    "wait_s": round(r[3], 2), "retries": r[4], "errors": r[5],
                    "not_modified": r[6], "repeats": r[7], "repeat_bytes": r[8],
                    "offers": r[9]} for h, r in _FETCH.items()}


def fetch_lines(totals=None, limit=FETCH_STATS_LINES):
    """The "[fetch]" summary: the whole process, then its busiest hosts."""
    totals = fetch_totals() if totals is None else totals
    if not totals:
        return []
    req = sum(t["requests"] for t in totals.values())
    net = sum(t["net_s"] for t in totals.values())
    wait = sum(t["wait_s"] for t in totals.values())
    mb = sum(t["bytes"] for t in totals.values()) / 1e6
    out = ["[fetch] {0} request(s) to {1} host(s), {2:.1f} MB: {3:.0f}s on the wire, "
           "{4:.0f}s waiting (throttle, shared gap, retries)".format(
               req, len(totals), mb, net, wait)]
    busiest = sorted(totals.items(), key=lambda kv: -(kv[1]["net_s"] + kv[1]["wait_s"]))
    for host, t in busiest[:limit]:
        extra = []
        if t["not_modified"]:
            extra.append("{0} unchanged (304)".format(t["not_modified"]))
        if t.get("repeats"):
            extra.append("{0} same as last time".format(t["repeats"]))
        if t["retries"]:
            extra.append("{0} retr{1}".format(t["retries"], "y" if t["retries"] == 1 else "ies"))
        if t["errors"]:
            extra.append("{0} failed".format(t["errors"]))
        out.append("[fetch]   {0}: {1} req, {2:.1f} MB, {3:.0f}s wire, {4:.0f}s waiting{5}".format(
            host, t["requests"], t["bytes"] / 1e6, t["net_s"], t["wait_s"],
            "; " + ", ".join(extra) if extra else ""))
    return out


def fetch_report(env=None, out=None):
    """At exit: print the summary and append the JSON line (PM_FETCH_STATS)."""
    env = os.environ if env is None else env
    path = env.get(FETCH_STATS_ENV)
    totals = fetch_totals()
    if not totals or not path:
        return                      # off unless asked (the Mini's mini_run.sh asks)
    try:
        for line in fetch_lines(totals):
            print(line, file=out or sys.stdout, flush=True)
    except (OSError, ValueError):
        pass
    record = {"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
              "job": env.get("MINI_JOB") or env.get("GITHUB_WORKFLOW") or "",
              "argv": " ".join(os.path.basename(a) for a in sys.argv[:2]),
              "hosts": totals}
    try:
        folder = os.path.dirname(path)
        if folder:
            os.makedirs(folder, exist_ok=True)
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, sort_keys=True) + "\n")
    except OSError:
        pass


class _HostState:
    """Per-host throttle lock + concurrency semaphore."""

    def __init__(self, concurrency):
        self.lock = threading.Lock()          # serialises throttle bookkeeping
        self.semaphore = threading.Semaphore(concurrency)
        self.last_request_at = None           # monotonic timestamp of last call
        self.min_interval = None              # per-host floor above the client throttle



def host_timeout(url, timeout):
    """`timeout` raised to the host's HOST_TIMEOUT_FLOOR, if it has one."""
    floor = HOST_TIMEOUT_FLOOR.get((urlsplit(url).hostname or "").lower().removeprefix("www."))
    if floor and (timeout is None or timeout < floor):
        return floor
    return timeout

# Request headers that carry no credential and change no reply's meaning:
# a get_bytes call sending only these is archived like any other (14 December
# 2026). Anything else (a key, a token, a cookie, a conditional or a Range
# header) keeps the unarchived keyed path.
PLAIN_HEADERS = frozenset(("accept", "accept-language", "accept-encoding", "user-agent", "referer"))


def plain_headers(headers):
    return all(str(k).lower() in PLAIN_HEADERS for k in (headers or {}))


class HttpClient:
    """Archiving, throttled, retrying JSON/text fetcher.

    Parameters injected for testability:
      sleep:  callable(seconds) -> None       (default time.sleep)
      clock:  callable() -> float seconds     (default time.monotonic)
      rng:    callable() -> float in [0, 1)   (jitter source; default random)
      opener: object with .open(request, timeout) (default urllib global opener)
    """

    def __init__(
        self,
        raw_dir,
        contact=DEFAULT_CONTACT,
        archive_date=None,
        default_timeout=DEFAULT_TIMEOUT,
        throttle=DEFAULT_THROTTLE,
        max_retries=DEFAULT_MAX_RETRIES,
        backoff=DEFAULT_BACKOFF,
        host_concurrency=DEFAULT_HOST_CONCURRENCY,
        sleep=None,
        clock=None,
        rng=None,
        opener=None,
        accept_gzip=False,
        route_context=None,
    ):
        self.raw_dir = str(raw_dir)
        self.contact = contact
        self.user_agent = USER_AGENT_TEMPLATE.format(contact=contact)
        # Per-host User-Agent overrides. The rule remains the honest
        # CitizenGO UA everywhere; each exception is authorised by
        # Christopher BY HOST, never adopted as a default:
        #   * business.senedd.wales (2026-08-21): its WAF rejects tool UAs
        #     generically and it is the only source for Senedd statements of
        #     opinion, bills and committees.
        #   * www.gov.wales (2026-08-22): CloudFront blocks every non-browser
        #     UA (our honest UA and bare curl both 403) and it is the only
        #     source for Welsh Government consultations.
        #   * www.senado.es (2026-10-28): Akamai answers 403 to our honest UA
        #     and bare curl on every URL, from the laptop and GitHub's runners
        #     alike (docs/spain-scope.md), and the open-data office has not
        #     replied since 9 October. Chris chose "a per-host user-agent
        #     exception" on the 28 October decisions page (decisions-es.yaml
        #     senado-access). It is the only source for senators' votes.
        # Data on all three is public with no login; requests stay throttled at
        # the normal per-host rate.
        _browser_ua = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                       "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/127 "
                       "Safari/537.36")
        self.host_user_agents = {
            "business.senedd.wales": _browser_ua,
            "www.gov.wales": _browser_ua,
            "www.senado.es": _browser_ua,
        }
        self.archive_date = archive_date  # e.g. "2026-08-01"; None -> today at write time
        self.default_timeout = default_timeout
        self.throttle = throttle
        self.max_retries = max_retries
        self.backoff = tuple(backoff)
        self.host_concurrency = host_concurrency

        self._sleep = sleep or time.sleep
        self._clock = clock or time.monotonic
        if rng is None:
            import random

            self._rng = random.random
        else:
            self._rng = rng
        self._opener = opener or urllib.request.build_opener(
            urllib.request.HTTPSHandler(context=tls_context()), _RedirectHandler(self))
        # In-country routes (src/geo_routes.py, Chris 10 December 2026): a host
        # behind a country-only block goes through that country's proxy when
        # GEO_PROXY_<CC> is set. Injected openers (tests) are never rerouted,
        # unless the caller passes route_context: the TLS context its own
        # opener uses (10 December 2026: the Mexican collectors inject an
        # opener for the Chamber's missing intermediates, so SITL and the
        # Gaceta were still asked directly on the first routed Mini run).
        self._geo = opener is None or route_context is not None
        self._route_context = route_context
        self._geo_openers = {}
        if opener is not None:
            _install_redirect_check(opener, self)
        # Redirect guards (13 October 2026): callables (hop_url, first_url)
        # -> None or (reason, host_skipped), registered by robots-checked
        # wrappers (add_redirect_guard). Weak references: a wrapper that is
        # gone stops being asked.
        self._redirect_guards = []

        self._hosts = {}
        self._hosts_guard = threading.Lock()
        # The headers of the last reply (or refusal), so a caller can read a
        # rate limit off them (Open States, 9 October 2026). Sequential
        # callers only: a parallel caller would see another request's.
        self.last_headers = {}
        self.last_set_cookies = []

        # Opt-in compression (X14, country decisions of 10 October 2026).
        # Off by default, so every existing feed sends exactly the headers it
        # always has. A collector whose source serves large text (the
        # Austrian, Polish and Brazilian JSON APIs) turns it on for the whole
        # client with accept_gzip=True, or for one host with enable_gzip().
        # The reply is decompressed here, before archiving or parsing, so the
        # raw archive holds the same bytes either way.
        self.accept_gzip = bool(accept_gzip)
        self.gzip_hosts = set()

        # The circuit breaker (22 October 2026, module docstring): per host,
        # refusals in a row; closed hosts are not asked again this run.
        self.refusals_to_close = REFUSALS_TO_CLOSE
        # The history backfill's pace (Pacing above); inert unless its
        # environment is set.
        self.pacing = Pacing()
        if self.pacing.refusals:
            self.refusals_to_close = self.pacing.refusals
        self._breakers = {}
        self._breaker_lock = threading.Lock()
        self._breaker_file = os.environ.get(BREAKER_ENV) or None
        self._breaker_told = False

    # -- public API ---------------------------------------------------------

    def _open(self, request, timeout):
        """self._opener.open, through the host's in-country route if it has one."""
        if self._geo:
            from src import geo_routes
            proxy = geo_routes.proxy_for(request.full_url)
            if proxy:
                op = self._geo_openers.get(proxy)
                if op is None:
                    op = urllib.request.build_opener(
                        *geo_routes.handlers(proxy, context=self._route_context or tls_context()),
                        _RedirectHandler(self))
                    self._geo_openers[proxy] = op
                return op.open(request, timeout=timeout)
        return self._opener.open(request, timeout=timeout)

    def get_json(self, url, feed, slug, timeout=None, archive=True):
        """Fetch, archive, and parse a JSON response.

        archive=False fetches without writing data/raw. For Holyrood's
        whole-year dumps (110MB of motions, 65MB of Official Report) the raw
        tree is committed to git weekly, so mirroring them would grow the repo
        by tens of MB a week to archive what the API itself already serves
        canonically BY YEAR, re-fetchable at will -- unlike a search snapshot,
        which is only reproducible from our own copy. The store keeps the text
        that matters; the provenance is the year-dump URL.
        """
        raw = self._fetch(url, feed, slug, timeout, archive=archive)
        return json.loads(raw.decode("utf-8"))

    def get_text(self, url, feed, slug, timeout=None, archive=True, fallback_encoding=None,
                 headers=None):
        """Fetch and archive a response, returning decoded text.

        Used for the HTML/XML feeds (legislation.gov.uk, Holyrood scrape).
        The archive filename still ends .json.gz for a uniform raw tree; the
        bytes stored are whatever the server returned. archive=False for
        page-per-item scrapes (Senedd questions: ~170KB of site chrome per
        page; the store keeps the parsed text and the id is the provenance).

        fallback_encoding: some sites declare utf-8 and serve Windows-1252
        (the Canada Gazette's pre-2020 pages: the é of Montréal as one byte,
        0xE9). With it set, a reply that is not valid UTF-8 is decoded with it
        instead of mangled.

        headers (10 October 2026, additive): extra request headers. camera.it
        answers "format json not implemented yet" to the default Accept,
        which puts JSON first; the Italian agenda sends Accept: text/html.
        """
        if headers:
            raw = self._fetch(url, feed, slug, timeout, archive=archive, extra_headers=headers)
        else:   # the old call, unchanged: subclasses and test doubles override _fetch
            raw = self._fetch(url, feed, slug, timeout, archive=archive)
        if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
            # a byte order mark says UTF-16 (some British Columbia bill texts): as UTF-8 every letter had a
            # NUL after it, and no word in the page could be found
            return raw.decode("utf-16", errors="replace")
        if fallback_encoding:
            try:
                return raw.decode("utf-8")
            except UnicodeDecodeError:
                return raw.decode(fallback_encoding, errors="replace")
        return raw.decode("utf-8", errors="replace")

    def get_bytes(self, url, feed, slug, timeout=None, first_bytes=None, archive=True,
                  headers=None, last_bytes=None):
        """Fetch and archive a response, returning the raw bytes.

        first_bytes issues a Range request. docs.un.org honours it (206 with
        exactly that many bytes), which turns an existence check from a
        250-400KB PDF download into 64 bytes -- and existence is all the
        caller needs, since %PDF- and <!doct tell a document from a
        not-found page. Ranged replies are NOT archived: a 64-byte fragment
        is not provenance, and writing it under the document's slug would
        overwrite a real copy with a stub. archive=False for large documents
        whose URL is the provenance (a 2010 Canada Gazette issue is 1-2 MB).

        last_bytes (13 November 2026) asks for the file's LAST n bytes
        ("bytes=-n"), throttled and not archived like first_bytes. A PDF keeps
        its page tree and cross-reference table at the end, so the first
        256 KB plus the last 512 KB of a Gaceta del Congreso issue is enough
        for pypdf to read page 1 (tools/co_gaceta.py), whatever the file's
        size (0.3 to 130 MB). A server that ignores Range sends the whole
        file with a 200, which is still a correct answer.
        """
        if headers and not plain_headers(headers):
            # A KEYED request (9 October 2026: Congress.gov's X-Api-Key). The
            # key travels as a header, never in the URL, so it cannot reach a
            # FetchError, a gap row or a log; and the reply is not archived,
            # because the archive is published and the URL is the provenance.
            # Conditional and Range requests stay here too (a 304 or a part
            # is not a document).
            return self._request_with_retries(
                url, feed, slug, timeout or self.default_timeout, extra_headers=headers)
        if headers:
            # Plain content negotiation (14 December 2026): Belgium's open
            # data asks with an Accept header only, and none of its pages
            # reached data/raw, against archive-before-parsing. Archived and
            # throttled like any other request, as get_text already does.
            return self._fetch(url, feed, slug, timeout, archive=archive, extra_headers=headers)
        if first_bytes or last_bytes:
            spec = ("bytes=0-{0}".format(int(first_bytes) - 1) if first_bytes
                    else "bytes=-{0}".format(int(last_bytes)))
            return self._ranged(url, feed, slug, spec, timeout)
        return self._fetch(url, feed, slug, timeout, archive=archive)

    def _ranged(self, url, feed, slug, spec, timeout=None):
        """One Range request, not archived. Throttled like every other request
        (13 October 2026, additive): a ranged check on legnb.ca must wait out
        its 10 s Crawl-delay too."""
        state = self._host_state(urlsplit(url).netloc)
        with state.semaphore:
            self._breaker_check(url, feed, slug)
            self._throttle(state, urlsplit(url).netloc)
            return self._request_with_retries(
                url, feed, slug, timeout or self.default_timeout,
                extra_headers={"Range": spec})

    def get_bytes_in_parts(self, url, feed, slug, part_bytes=PART_BYTES, timeout=None,
                           max_parts=MAX_PARTS, part_tries=PART_TRIES):
        """A large file read in Range parts, not archived (9 December 2026).
        data.assemblee-nationale.fr drops the connection 3 to 12 MB into its
        134 MB Questions_ecrites_XIV.json.zip (HTTP/2 PROTOCOL_ERROR, or a
        partial body over HTTP/1.1) on every try, so one GET never completes
        however long its timeout; it honours Range, but about half of all
        ranged requests also fail (closed at once, or no byte for 30 s), at
        any offset, and the same range then succeeds on another try. So each
        part gets part_tries rounds of the client's own retry ladder; a part
        cut short raises IncompleteRead and is retried whole. The ETag must not change between parts (a file
        replaced mid-read is a FetchError, never a spliced body). A server
        that ignores Range answers 200 with the whole file, returned as is."""
        out = bytearray()
        total = etag = None
        for n in range(max_parts):
            start = len(out)
            spec = "bytes={0}-{1}".format(start, start + part_bytes - 1)
            for tries in range(1, part_tries + 1):
                try:
                    body = self._ranged(url, feed, slug, spec, timeout)
                    break
                except FetchError:
                    if tries == part_tries:
                        raise
                    self._sleep(self._backoff_delay(0))
            heads = {k.lower(): v for k, v in (self.last_headers or {}).items()}
            got = re.match(r"\s*bytes\s+(\d+)-(\d+)/(\d+|\*)", heads.get("content-range", ""))
            if not got:
                if n == 0:
                    return bytes(body)          # Range ignored: the whole file
                raise FetchError(url, feed, slug, 1, ValueError("part {0} came back without a "
                                                                "Content-Range".format(n + 1)))
            if int(got.group(1)) != start or len(body) != int(got.group(2)) - start + 1:
                raise FetchError(url, feed, slug, 1, ValueError(
                    "part {0}: asked from byte {1}, got {2}".format(n + 1, start, got.group(0).strip())))
            tag = heads.get("etag")
            if etag is not None and tag != etag:
                raise FetchError(url, feed, slug, 1, ValueError("the file changed between parts"))
            etag = tag
            if got.group(3) != "*":
                total = int(got.group(3))
            out += body
            if (total is not None and len(out) >= total) or not body:
                return bytes(out)
        raise FetchError(url, feed, slug, max_parts, ValueError(
            "{0} parts read and the file is not finished".format(max_parts)))

    def post_json(self, url, body, feed, slug, headers=None, timeout=None, archive=True):
        """POST a JSON body and parse the JSON response, archiving the reply.

        Added for the UN Journal's GlobalCalendar, which is POST-only. Kept
        deliberately thin: it reuses the throttle, the per-host cap and the
        archive, but NOT the retry ladder, because a POST is not obviously
        safe to repeat and this one answers 400 for a legitimately
        out-of-range request rather than as a transient fault.
        """
        refused = _refused_plain(url, "POST")
        if refused:
            raise FetchError(url, feed, slug, 0, refused)
        timeout = self.default_timeout if timeout is None else timeout
        state = self._host_state(urlsplit(url).netloc)
        payload = body.encode("utf-8") if isinstance(body, str) else body
        request = urllib.request.Request(
            url, data=payload, method="POST",
            headers={"User-Agent": self._ua_for(url),
                     "Content-Type": "application/json",
                     "Accept": "application/json", **(headers or {})})
        def send():
            try:
                return self._open(request, timeout).read()
            except _RedirectBlocked as exc:
                raise RobotsRefused(url, feed, slug, exc.reason, exc.host_skipped)
            # A read that times out or a dropped connection is a failed
            # request like an HTTP error (15 November 2026: one slow reply
            # from parlament.hu's votes service stopped Hungary's whole step).
            except (urllib.error.HTTPError, urllib.error.URLError, socket.timeout,
                    TimeoutError, OSError, http.client.IncompleteRead) as exc:
                raise FetchError(url, feed, slug, 1, exc)

        with state.semaphore:
            self._breaker_check(url, feed, slug)
            self._throttle(state, urlsplit(url).netloc)
            raw = self._guarded(url, feed, slug, send)
        # archive=False (22 November 2026): a reply that holds personal data
        # the caller must not keep (tools/pressure_map.py's postcode lookups).
        if archive:
            self._archive(raw, feed, slug)
        return json.loads(raw.decode("utf-8"))

    def post_form(self, url, fields, feed, slug, timeout=None, archive=False, encoding="utf-8",
                  headers=None):
        """POST an HTML form (application/x-www-form-urlencoded); return text.

        Added for the Assemblee nationale du Quebec (2 October 2026), whose
        sitting index shows one month at a time and changes month only by an
        ASP.NET postback of its own form: the month's procès-verbal links are
        nowhere else, and their ids cannot be guessed. A read-only listing
        request, so the same politeness as a GET: the throttle, the per-host
        cap and the honest UA. Like post_json it does NOT retry -- a POST is
        not obviously safe to repeat -- and it is not archived by default:
        the page is a listing whose links are the provenance.

        encoding (13 October 2026): how the reply is decoded, for a listing
        served in Latin-1 (the Ceará Assembly's proposições search).

        headers (25 November 2026, additive): extra request headers, for a
        Django form that checks the Referer on HTTPS (the Senate's eFD).
        """
        from urllib.parse import urlencode
        refused = _refused_plain(url, "POST")
        if refused:
            raise FetchError(url, feed, slug, 0, refused)
        timeout = self.default_timeout if timeout is None else timeout
        state = self._host_state(urlsplit(url).netloc)
        payload = urlencode(list(fields.items()) if isinstance(fields, dict) else fields).encode("utf-8")
        request = urllib.request.Request(
            url, data=payload, method="POST",
            headers={"User-Agent": self._ua_for(url),
                     "Content-Type": "application/x-www-form-urlencoded",
                     "Accept": "text/html;q=0.9, */*;q=0.8", **(headers or {})})
        def send():
            try:
                return self._open(request, timeout).read()
            except _RedirectBlocked as exc:
                raise RobotsRefused(url, feed, slug, exc.reason, exc.host_skipped)
            except (urllib.error.HTTPError, urllib.error.URLError, socket.timeout,
                    TimeoutError, OSError, http.client.IncompleteRead) as exc:
                raise FetchError(url, feed, slug, 1, exc)

        with state.semaphore:
            self._breaker_check(url, feed, slug)
            self._throttle(state, urlsplit(url).netloc)
            raw = self._guarded(url, feed, slug, send)
        if archive:
            self._archive(raw, feed, slug)
        return raw.decode(encoding or "utf-8", errors="replace")

    # -- redirect guards (13 October 2026) ------------------------------------

    def add_redirect_guard(self, guard):
        """Ask `guard(hop_url, first_url)` before following any redirect hop.
        It returns None to allow, or (reason, host_skipped) to refuse; a
        refusal raises RobotsRefused and the hop is never requested. A bound
        method is held weakly, so a short-lived wrapper drops out."""
        try:
            ref = weakref.WeakMethod(guard)
        except TypeError:
            ref = (lambda g=guard: g)
        for existing in self._guards_alive():
            if existing == guard:
                return
        self.__dict__.setdefault("_redirect_guards", []).append(ref)

    def _guards_alive(self):
        alive, keep = [], []
        for ref in getattr(self, "_redirect_guards", []):
            g = ref()
            if g is not None:
                alive.append(g)
                keep.append(ref)
        self._redirect_guards = keep
        return alive

    def redirect_refusal(self, url, origin):
        """None when every guard allows the hop to `url`, else the first
        refusal as (reason, host_skipped)."""
        if _is_robots_txt(url):
            return None
        for guard in self._guards_alive():
            refused = guard(url, origin)
            if refused:
                return refused
        return None

    def _check_final_url(self, requested, final):
        """Safety net for an opener without _RedirectHandler (an injected
        one): if the reply came from another URL, ask the guards about it
        and discard the body when refused."""
        if final and final != requested and not _is_robots_txt(requested):
            refused = self.redirect_refusal(final, requested)
            if refused:
                raise _RedirectBlocked(*refused)

    # -- the circuit breaker (22 October 2026) ---------------------------------

    def _breaker(self, host):
        lock = self.__dict__.get("_breaker_lock")
        if lock is None:        # a client built without __init__ (a test double)
            self._breaker_lock = lock = threading.Lock()
            self._breakers = {}
            self._breaker_file = os.environ.get(BREAKER_ENV) or None
        with lock:
            b = self._breakers.get(host)
            if b is None:
                b = self._breakers[host] = _Breaker()
                if self.__dict__.get("_breaker_file"):
                    # refusals counted by the job's earlier steps carry on
                    b.in_a_row = _shared_count(self._breaker_file, host)
            return b

    def host_closed(self, host):
        """Why `host` is closed for this run, or None. A host closed by an
        earlier step of the same job (PM_HOST_BREAKER) counts."""
        b = self._breaker(host)
        if b.closed is None and self.__dict__.get("_breaker_file"):
            inherited = _shared_closed(self._breaker_file).get(host)
            if inherited:
                b.closed = "closed earlier in this job ({0})".format(inherited)
        return b.closed

    def close_host(self, host, reason):
        """Close `host` for the rest of the run (and the job, when
        PM_HOST_BREAKER names a file). Said once, then summed up at exit."""
        b = self._breaker(host)
        if b.closed:
            return
        b.closed = reason
        print("  [breaker] {0}: {1}; not asked again this run".format(host, reason))
        if self.__dict__.get("_breaker_file"):
            _share_closed(self._breaker_file, host, reason)
        self._tell_at_exit()

    def reopen_host(self, url_or_host):
        """Open a host the breaker closed, after the caller has waited (28
        November 2026: the social backfill pauses on X's refusals and goes
        on, rather than ending the run). Only ever called after a pause; the
        breaker itself never reopens a host. The job's shared file forgets
        the host too, so a later step is not told it is closed."""
        host = breaker_key(url_or_host) if "://" in url_or_host else url_or_host
        b = self._breaker(host)
        b.closed, b.in_a_row = None, 0
        shared = self.__dict__.get("_breaker_file")
        if shared:
            try:
                with _file_lock(shared):
                    got = _read_shared(shared)
                    if host in got:
                        del got[host]
                        tmp = "{0}.{1}.tmp".format(shared, os.getpid())
                        with open(tmp, "w", encoding="utf-8") as fh:
                            json.dump(got, fh, indent=1, sort_keys=True)
                        os.replace(tmp, shared)
            except OSError:
                pass

    def note_skipped(self, url):
        """Count a request to a closed host that a wrapper refused before it
        reached this client (src/robots_guard: a host whose robots.txt
        refused us), so the run's one line counts it too."""
        host = breaker_key(url)
        if self.host_closed(host):
            self._breaker(host).skipped += 1

    def _breaker_check(self, url, feed, slug):
        host = breaker_key(url)
        why = self.host_closed(host)
        if why:
            self._breaker(host).skipped += 1
            self._tell_at_exit()
            raise HostClosed(url, feed, slug, host, why)

    def _breaker_count(self, url, exc):
        """Count one request's outcome: a refusal adds to the host's run of
        refusals and closes it at refusals_to_close; anything else resets."""
        host = breaker_key(url)
        b = self._breaker(host)
        status = refusal_status(exc) if exc is not None else None
        shared = self.__dict__.get("_breaker_file")
        if status is None:
            if b.in_a_row and shared:
                _write_shared(shared, host, {"in_a_row": 0})
            b.in_a_row = 0
            if exc is not None and unreachable(exc):
                b.down_in_a_row += 1
                limit = down_to_close()
                if limit and b.down_in_a_row >= limit and not b.closed:
                    self.close_host(host, "no answer to {0} request(s) in a row ({1}); "
                                    "daily sweep".format(b.down_in_a_row,
                                                         getattr(exc, "cause", exc)))
            else:
                b.down_in_a_row = 0
            return
        # In a Mini job the count is the job's, not the step's: three
        # refusals across three steps close the host as three in one would.
        b.down_in_a_row = 0
        b.in_a_row = max(b.in_a_row, _shared_count(shared, host) if shared else 0) + 1
        if shared:
            _write_shared(shared, host, {"in_a_row": b.in_a_row})
        limit = self.__dict__.get("refusals_to_close", REFUSALS_TO_CLOSE)
        if limit and b.in_a_row >= limit and not b.closed:
            self.close_host(host, "refused {0} request(s) in a row (HTTP {1})".format(
                b.in_a_row, status))

    def breaker_lines(self):
        """One '[gap]' line per host closed in this run, with the requests
        not sent to it. [] when no host was closed or skipped."""
        out = []
        for host, b in sorted((self.__dict__.get("_breakers") or {}).items()):
            if b.closed:
                out.append("  [gap] host {0} closed for this run: {1}; {2} request(s) not "
                           "sent".format(host, b.closed, b.skipped))
        return out

    def _tell_at_exit(self):
        if self.__dict__.get("_breaker_told"):
            return
        self._breaker_told = True
        import atexit

        def tell(client=self):
            for line in client.breaker_lines():
                print(line, flush=True)

        # A strong reference on purpose: a collector's client is usually a
        # local of main(), gone before the interpreter exits.
        atexit.register(tell)

    def _guarded(self, url, feed, slug, request):
        """Run `request()` (one request with its retries) through the
        breaker: refused before it is sent when the host is closed; its
        outcome counted. A refused redirect hop is ours, not the host's."""
        _release_store_writes()
        self._breaker_check(url, feed, slug)
        self._pace(url, feed, slug)
        try:
            out = request()
        except RobotsRefused:
            raise
        except FetchError as exc:
            fetch_note(urlsplit(url).netloc, errors=1)
            self._breaker_count(url, exc)
            raise
        if rejection_page(out):
            # A firewall's refusal sent as a 200 (module docstring, 3 Nov):
            # counted as a 403 and never archived as the page asked for.
            exc = FetchError(url, feed, slug, 1, "HTTP 403: the host's firewall answered "
                             "its 'Request Rejected' page" if not BROWSER_CHECK_PAGE.search(out)
                             else "HTTP 403: the host answered a browser check (JavaScript "
                             "and cookies), which this project never passes")
            self._breaker_count(url, exc)
            raise exc
        self._breaker_count(url, None)
        return out

    def _pace(self, url, feed, slug):
        """The history backfill's gate (Pacing): a blocked host or a spent
        request cap is refused before sending (HostClosed, so a collector's
        loop stops asking); else the host's floor is waited out and the
        request counted. Nothing when no pacing is set."""
        pacing = self.__dict__.get("pacing")
        if pacing is None or not pacing.active:
            return
        host = urlsplit(url).netloc
        why = pacing.refusal(host)
        if why:
            self._breaker(host).skipped += 1
            raise HostClosed(url, feed, slug, host, why)
        gap = pacing.interval(host)
        if gap:
            last = pacing.last.get(host)
            now = self._clock()
            if last is not None and now - last < gap:
                started = time.monotonic()
                self._sleep(gap - (now - last))
                fetch_note(host, wait=time.monotonic() - started)
            pacing.last[host] = self._clock()
        pacing.add(host)

    # -- internals ----------------------------------------------------------

    def _host_state(self, host):
        with self._hosts_guard:
            state = self._hosts.get(host)
            if state is None:
                state = _HostState(self.host_concurrency)
                self._hosts[host] = state
            return state

    def _ua_for(self, url):
        host = urlsplit(url).netloc
        return self.host_user_agents.get(host, self.user_agent)

    def _fetch(self, url, feed, slug, timeout, archive=True, extra_headers=None):
        timeout = self.default_timeout if timeout is None else timeout
        host = urlsplit(url).netloc
        state = self._host_state(host)

        # Per-host concurrency cap (handoff section 3). Sequential Phase 1
        # callers never contend; the cap is enforced here for when they don't.
        # Conditional requests (src/http_validators.py, 16 December 2026):
        # only for hosts in config/conditional-hosts.txt, never over a
        # caller's own conditional or ranged headers.
        validators = cond_body = None
        try:
            from src import http_validators
            validators = http_validators.get()
            own = {k.lower() for k in (extra_headers or {})}
            if validators is not None and not own & {"if-none-match", "if-modified-since", "range"}:
                cond, cond_body = validators.request_headers(url, host)
                if cond:
                    extra_headers = dict(extra_headers or {}, **cond)
        except Exception:                                    # noqa: BLE001
            validators = cond_body = None
        self._cond_local().body = cond_body
        with state.semaphore:
            try:
                # A closed host is refused before the throttle: a request
                # never sent does not wait out a Crawl-delay either.
                self._breaker_check(url, feed, slug)
                self._throttle(state, urlsplit(url).netloc)
                raw = self._request_with_retries(url, feed, slug, timeout, extra_headers)
            except RobotsRefused:
                # A refused redirect hop: never served from the archive.
                raise
            except FetchError:
                # 14 Sept 2026: parliament.scot answered CI at 09:16 and refused
                # the laptop at 10:40, and the edition could not be re-rendered
                # because one Holyrood bill page would not load. The morning's
                # bytes were already in the archive. A response archived TODAY
                # is the same document this request asked for; serve it and
                # say so, rather than failing a whole render on one host.
                cached = self._from_todays_archive(feed, slug)
                if cached is None:
                    raise
                print("  [archive] {0}/{1}: host refused; served from today's archive".format(feed, slug))
                return cached

            finally:
                self._cond_local().body = None
        if validators is not None:
            try:
                served_304 = self.__dict__.get("_last_304")
                headers = self.__dict__.get("last_headers") or {}
                hk = {k.lower() for k in headers}
                same = validators.record(url, host, headers, raw)
                fetch_note(host, offers=1 if hk & {"etag", "last-modified"} else 0,
                           repeats=1 if same and not served_304 else 0,
                           repeat_bytes=len(raw) if same and not served_304 and raw else 0)
            except Exception:                                # noqa: BLE001
                pass
        if archive:
            self._archive(raw, feed, slug)
        return raw

    def _cond_local(self):
        local = self.__dict__.get("_cond_tls")
        if local is None:
            local = self.__dict__.setdefault("_cond_tls", threading.local())
        return local

    def _from_todays_archive(self, feed, slug):
        date = self.archive_date or time.strftime("%Y-%m-%d")
        path = os.path.join(self.raw_dir, date, "{feed}_{slug}.json.gz".format(feed=feed, slug=slugify(slug)))
        if not os.path.exists(path):
            return None
        with gzip.open(path, "rb") as handle:
            return handle.read()

    def enable_gzip(self, host):
        """Send Accept-Encoding: gzip to ONE host (X14). See __init__."""
        self.gzip_hosts.add(host)

    def _wants_gzip(self, url):
        return self.accept_gzip or urlsplit(url).netloc in self.gzip_hosts

    def set_host_throttle(self, host, seconds):
        """Space requests to ONE host at least `seconds` apart, above the
        client-wide throttle: a robots.txt Crawl-delay (legnb.ca asks for
        10 s) slows that host without slowing every other host the run
        reads. Never lowers an interval already set."""
        state = self._host_state(host)
        state.min_interval = max(float(seconds), state.min_interval or 0.0)

    def host_throttle(self, host):
        """The interval this host's requests are spaced at."""
        state = self._host_state(host)
        return max(self.throttle, state.min_interval or 0.0)

    def _throttle(self, state, host=None):
        """Ensure at least `throttle` seconds (or the host's own floor) since
        this host's last request -- this process's, and since 14 November
        2026 any job's on the Mini (shared_gap)."""
        _release_store_writes()      # before the wait, not only before the send
        started = time.monotonic()
        try:
            self._throttle_wait(state, host)
        finally:
            if host:
                fetch_note(host, wait=time.monotonic() - started)

    def _throttle_wait(self, state, host=None):
        with state.lock:
            now = self._clock()
            gap = max(self.throttle, state.min_interval or 0.0)
            if state.last_request_at is not None:
                elapsed = now - state.last_request_at
                wait = gap - elapsed
                if wait > 0:
                    self._sleep(wait)
                    now = self._clock()
            if host:
                if shared_gap(host, gap, sleep=self._sleep):
                    now = self._clock()
            state.last_request_at = now

    def _request_with_retries(self, url, feed, slug, timeout, extra_headers=None):
        return self._guarded(url, feed, slug, lambda: self._retry_ladder(
            url, feed, slug, timeout, extra_headers))

    def _retry_ladder(self, url, feed, slug, timeout, extra_headers=None):
        attempts = 0
        last_error = None
        # 1 initial attempt + up to max_retries further attempts.
        for attempt in range(self.max_retries + 1):
            attempts = attempt + 1
            wait_at_least = 0.0
            try:
                return self._request_once(url, timeout, extra_headers)
            except _RedirectBlocked as exc:
                raise RobotsRefused(url, feed, slug, exc.reason, exc.host_skipped)
            except urllib.error.HTTPError as exc:
                last_error = exc
                if exc.code == 429:
                    # Too many requests: wait at least what the server asks
                    # (Retry-After in seconds, capped), never less than the
                    # backoff (16 October 2026, abgeordnetenwatch's condition).
                    wait_at_least = _retry_after_seconds(exc.headers)
                    pacing = self.__dict__.get("pacing")
                    if pacing is not None and pacing.active:
                        # The history backfill: once, after a long wait.
                        if attempts >= 2:
                            raise FetchError(url, feed, slug, attempts, exc)
                        wait_at_least = max(wait_at_least, PACE_429_WAIT_S)
                self.last_headers = dict(exc.headers.items()) if exc.headers else {}
                if exc.code not in _RETRYABLE_STATUS:
                    raise FetchError(url, feed, slug, attempts, exc)
                if (exc.code in _LIMITED_RETRY_STATUS
                        and attempts >= _LIMITED_RETRY_ATTEMPTS):
                    raise FetchError(url, feed, slug, attempts, exc)
            # http.client.IncompleteRead (a connection dropped part-way
            # through a large body) is an HTTPException, not an OSError, so
            # it escaped both the retries and FetchError: Holyrood's 20 MB
            # votesmotion dumps for 2019 and 2020 crashed sp_divisions with a
            # traceback on 29 Sept 2026 instead of being retried or gapped.
            except (urllib.error.URLError, socket.timeout, TimeoutError, OSError,
                    http.client.IncompleteRead) as exc:
                last_error = exc

            if attempt < self.max_retries:
                host = urlsplit(url).netloc
                started = time.monotonic()
                self._sleep(max(self._backoff_delay(attempt), wait_at_least))
                fetch_note(host, wait=time.monotonic() - started, retries=1)

        raise FetchError(url, feed, slug, attempts, last_error)

    def _backoff_delay(self, attempt):
        """Backoff for the wait *after* a given attempt index (0-based).

        Base delays are 2/8/20s; jitter adds up to 25% of the base so retries
        from parallel workers don't thunder. rng() is injectable, so tests can
        pin the jitter (rng()==0 -> exactly the base delay).
        """
        base = self.backoff[min(attempt, len(self.backoff) - 1)]
        return base + self._rng() * (base * 0.25)

    def _request_once(self, url, timeout, extra_headers=None):
        timeout = host_timeout(url, timeout)
        refused = _refused_plain(url, "GET")
        if refused:
            # Not a transient fault: _request_with_retries gives up at once.
            raise urllib.error.HTTPError(url, 400, refused, None, None)
        headers = {
            "User-Agent": self._ua_for(url),
            "Accept": "application/json, text/xml, text/html;q=0.9, */*;q=0.8",
        }
        if self._wants_gzip(url):
            headers["Accept-Encoding"] = "gzip"
        headers.update(extra_headers or {})
        request = urllib.request.Request(url, headers=headers)
        started = time.monotonic()
        try:
            body = self._request_open_read(request, url, timeout)
        finally:
            fetch_note(urlsplit(url).netloc, requests=1, net=time.monotonic() - started)
        fetch_note(urlsplit(url).netloc, nbytes=len(body) if body else 0)
        return body

    def _request_open_read(self, request, url, timeout):
        self._last_304 = False
        try:
            response = self._open(request, timeout)
        except urllib.error.HTTPError as exc:
            kept = getattr(self._cond_local(), "body", None)
            if exc.code == 304 and kept is not None:
                # Unchanged since the body we kept (src/http_validators.py):
                # served from it, archived and parsed as a 200 would be.
                self.last_headers = dict(exc.headers.items()) if exc.headers else {}
                self._last_304 = True
                fetch_note(urlsplit(url).netloc, not_modified=1)
                return kept
            raise
        except (ssl.SSLError, urllib.error.URLError) as exc:
            # urllib wraps the SSLError in a URLError, so the handshake
            # failure arrives as a URLError whose reason is the SSL one.
            # Match on the message rather than the class for that reason.
            if "TLSV1_ALERT_PROTOCOL_VERSION" not in str(exc):
                raise
            return self._fetch_via_curl(url, timeout, exc)
        headers = getattr(response, "headers", None)
        self.last_headers = dict(headers.items()) if headers is not None else {}
        # Every Set-Cookie of the last reply (10 December 2026): last_headers
        # keeps one per name, and the House's written-question returns need
        # the page's cookies sent back with its token (src/pq_answers_ca.py).
        get_all = getattr(headers, "get_all", None)
        self.last_set_cookies = list(get_all("Set-Cookie") or []) if get_all else []
        geturl = getattr(response, "geturl", None)
        if geturl is not None and self._guards_alive():
            try:
                self._check_final_url(url, geturl())
            except _RedirectBlocked:
                close = getattr(response, "close", None)
                if close:
                    close()
                raise
        try:
            return _maybe_gunzip(response.read(), getattr(response, "headers", None))
        finally:
            close = getattr(response, "close", None)
            if close:
                close()

    def _fetch_via_curl(self, url, timeout, cause):
        """Last resort for hosts this Python's TLS cannot negotiate.

        www.ohchr.org requires a TLS version that the macOS system Python's
        LibreSSL 2.8.3 will not offer, so every request fails with
        TLSV1_ALERT_PROTOCOL_VERSION while curl on the same machine gets a
        200 (measured 2026-08-17). CI runs a modern OpenSSL and never takes
        this path -- which is exactly the danger: without the fallback the
        OHCHR feeds would work in the scheduled run and be untestable on the
        laptop that maintains them.

        Narrow on purpose: only this one TLS error, never a general shell-out.
        """
        import shutil
        import subprocess
        curl = shutil.which("curl")
        if not curl:
            raise cause
        # A robots.txt read follows its redirects (RFC 9309 2.3.1.2), at most
        # five (16 October 2026): dokumente.landtag.rlp.de answers 302 to the
        # Landtag's home page, and curl without -L reported "HTTP 302", which
        # read_robots took for an unreachable host. Any other URL is still
        # NOT followed here: curl's hops would bypass the redirect guards.
        follow = (["-L", "--max-redirs", str(ROBOTS_MAX_REDIRECTS), "--proto-redir", "=http,https"]
                  if _is_robots_txt(url) else [])
        done = subprocess.run(
            [curl, "-sS", "--max-time", str(int(timeout))] + follow +
            ["-w", "\n%{http_code}", "-A", self.user_agent, url],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL)
        body, _, status = done.stdout.rpartition(b"\n")
        code = status.decode(errors="replace").strip()
        if follow and code.isdigit() and not code.startswith("2"):
            # The status, as urllib would have raised it: read_robots needs a
            # 4xx (no rules), a 5xx (disallow) or a 3xx (redirects exhausted).
            raise urllib.error.HTTPError(url, int(code), "HTTP {0} via curl{1}".format(
                code, " (curl exit {0})".format(done.returncode) if done.returncode else ""),
                None, None)
        if done.returncode != 0 or not code.startswith("2"):
            # Report what curl actually saw. Re-raising the TLS error here
            # would blame the handshake for an HTTP 403 or 404, which is
            # exactly the wrong place to look (it misled me on the OHCHR UPR
            # pages, 2026-08-17).
            raise urllib.error.URLError(
                "TLS fallback via curl failed: HTTP {0}{1} for {2}".format(
                    code or "?",
                    " (curl exit {0})".format(done.returncode) if done.returncode else "",
                    url))
        return body

    def archive(self, raw, feed, slug):
        """Archive bytes fetched with archive=False, once the caller knows
        they are worth keeping: the Congressional Record collector reads
        every speech of a day but keeps the page only of the speeches it
        stores (9 October 2026). Never call it with a keyed request's reply
        unless the reply itself carries no key."""
        return self._archive(raw, feed, slug)

    def _archive(self, raw, feed, slug):
        """Write raw bytes to data/raw/<date>/<feed>_<slug>.json.gz."""
        date = self.archive_date or time.strftime("%Y-%m-%d")
        directory = os.path.join(self.raw_dir, date)
        os.makedirs(directory, exist_ok=True)
        path = os.path.join(directory, "{feed}_{slug}.json.gz".format(feed=feed, slug=slugify(slug)))
        # Same content, same bytes (13 November 2026): gzip.open stamped the
        # write time into every header, so re-reading a page already archived
        # that day changed the file though nothing in it had, and
        # tools/raw_state.py then re-sent the whole day folder (about 185 MB)
        # instead of an add-on part: 39 of 51 pushes, 14 GB in two days. Now
        # the header carries no time or name, and a reply identical to the
        # archived one leaves the file untouched.
        if os.path.exists(path):
            try:
                with gzip.open(path, "rb") as handle:
                    if handle.read() == raw:
                        return path
            except (OSError, EOFError):
                pass                            # a damaged copy: write it again
        tmp = path + ".tmp"
        with open(tmp, "wb") as out, gzip.GzipFile(filename="", mode="wb", fileobj=out, mtime=0) as handle:
            handle.write(raw)
        os.replace(tmp, path)
        return path
