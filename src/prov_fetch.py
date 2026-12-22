"""The fetch context every provincial collector runs inside.

One object carries what each src/ingest/prov_<code>.py needs, so the
modules stay parsers plus a short `collect()`:

  * the shared HttpClient (honest CitizenGO User-Agent with contact, retries,
    a per-host throttle of at least 1.1 s -- docs/canada-provinces-scope.md);
  * robots.txt, read once per host and HONOURED: a disallowed URL is never
    requested and is recorded as a gap; a Crawl-delay larger than the
    throttle raises that HOST's interval (HttpClient.set_host_throttle; New
    Brunswick asks for 10 s, and the run waits 10 s between its requests). A robots.txt
    that answers 404 -- or, as lims.leg.bc.ca does, an HTML error page with
    status 404 -- means no rules;
  * the run's budget (src/drain), its record --limit and --dry-run;
  * the gaps collected on the way, written once at the end through
    db.record_gaps so a run log is never the only record.

The vote collectors archive nothing to data/raw: provincial PDFs run to a
megabyte each and the URL stored on every row is the provenance (as for the
Canada Gazette). The Hansard readers (src/prov_speeches.py) DO archive each
day's transcript, by passing archive=True: a speech is stored only when it
is on our ground, so the raw day is the only record of everything else said.
"""

from __future__ import annotations

import html as _html
import io
import json
import os
import re
import socket
import time
import urllib.error
from urllib.parse import urlsplit

from src.http import REFUSAL_STATUS, ROBOTS_MAX_REDIRECTS, FetchError, slugify

MIN_THROTTLE = 1.1


# -- reading robots.txt: patient, bounded, cached ------------------------------
#
# 12 October 2026 (Chris, "patient robots.txt reads"): www.congreso.es answered
# its robots.txt once after 13 s and timed out twice; sitl/gaceta.diputados.
# gob.mx time out. One slow read made the whole host Disallow: / for the run,
# a week of Spain's agenda, roll calls, member service and day sweep. So:
ROBOTS_TIMEOUT = 45.0          # per attempt
ROBOTS_ATTEMPTS = 3            # timeouts and connection errors: 1 + 2 retries
ROBOTS_BACKOFF = (5.0, 15.0)   # wait before retry 1, retry 2
ROBOTS_5XX_ATTEMPTS = 2        # a prompt 5xx: one retry, after a short wait
ROBOTS_5XX_WAIT = 5.0
ROBOTS_HOST_BUDGET = 150.0     # at most 2.5 minutes per host, all attempts
ROBOTS_MIN_ATTEMPT = 5.0       # no attempt with less time left than this
ROBOTS_CACHE_MAX_AGE = 24 * 3600.0   # RFC 9309 2.4: never older than 24 h
# RFC 9309 2.3.1.4: a robots.txt unreachable "for a reasonably long period of
# time (for example, 30 days)" MAY be read as unavailable (2.3.1.3: no rules).
# 13 November 2026 (Chris): segLegis's robots.txt (sistemas.asamblea.gob.pa)
# answered HTTP 500 from 12 October; the file had no rules before it broke.
# The first day each host was found unreachable is kept in a small ledger
# committed with data/ (UNREACHABLE_LEDGER beside data/robots-cache), and a
# good read removes the host from it.
ROBOTS_LONG_UNREACHABLE_DAYS = 30
UNREACHABLE_LEDGER = "robots-unreachable.json"
AUTO = object()                # cache_dir: data/robots-cache beside data/raw

DISALLOW_ALL = "User-agent: *\nDisallow: /\n"


def _bad_certificate(exc):
    """True for a TLS certificate fault (expired, self-signed, unknown issuer),
    however deep it sits under URLError reasons and causes."""
    import ssl
    seen = 0
    while exc is not None and seen < 5:
        if isinstance(exc, ssl.SSLCertVerificationError) or "CERTIFICATE_VERIFY_FAILED" in str(exc):
            return True
        if not isinstance(exc, BaseException):
            return False
        exc = getattr(exc, "reason", None) or getattr(exc, "cause", None) or exc.__cause__
        seen += 1
    return False

def _status(exc):
    """The HTTP status a FetchError carries, or None (timeout, no answer)."""
    cause = getattr(exc, "cause", None)
    code = getattr(cause, "code", None)
    if isinstance(code, int):
        return code
    if isinstance(cause, (socket.timeout, TimeoutError, OSError)) and not isinstance(
            cause, urllib.error.HTTPError):
        return None
    m = re.search(r"\bHTTP Error ([1-5]\d\d)\b|\b([45]\d\d)\b", str(cause or ""))
    if m:
        return int(m.group(1) or m.group(2))
    return None


def _takes_timeout(fn):
    """True when get_text accepts timeout= (HttpClient does; some test
    doubles take only archive=)."""
    import inspect
    try:
        params = inspect.signature(fn).parameters.values()
    except (TypeError, ValueError):
        return False
    return any(p.name == "timeout" or p.kind is p.VAR_KEYWORD for p in params)


_HTML_START = re.compile(r"^\s*(?:<!--.*?-->\s*)*<(?:!doctype\s+html|html|head|body)\b", re.I | re.S)
_ROBOTS_LINE = re.compile(r"^\s*(?:user-agent|disallow|allow)\s*:", re.I | re.M)


def looks_like_html(text):
    """True for an HTML document where a robots.txt was asked for: it opens
    with <!DOCTYPE html>, <html>, <head> or <body> (after a BOM, blank lines
    or comments) and carries no line-initial robots field. A real robots.txt
    served as text/html still parses: the test is the body, never the
    Content-Type."""
    if not text:
        return False
    body = text.lstrip("\ufeff")
    return bool(_HTML_START.match(body[:4096])) and not _ROBOTS_LINE.search(body)


def robots_cache_path(cache_dir, scheme, host):
    return os.path.join(cache_dir, slugify("{0}_{1}".format(scheme, host)) + ".json")


def _cache_dir_for(client, cache_dir):
    if cache_dir is not AUTO:
        return cache_dir
    raw = getattr(client, "raw_dir", None)
    if isinstance(raw, str) and os.path.basename(os.path.normpath(raw)) == "raw":
        return os.path.join(os.path.dirname(os.path.normpath(raw)), "robots-cache")
    return None     # a test double, or a raw dir not called raw: no disk copy


def _save_cache(cache_dir, scheme, host, text, status, now):
    try:
        os.makedirs(cache_dir, exist_ok=True)
        path = robots_cache_path(cache_dir, scheme, host)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump({"host": host, "scheme": scheme, "status": status,
                       "fetched_at": now, "text": text}, fh)
        os.replace(tmp, path)
    except OSError:
        pass        # the cache is a convenience; never fail a run on it
    # A host that answered (2xx, or a 4xx: no rules) is no longer unreachable.
    _ledger_clear(cache_dir, scheme, host)


def unreachable_ledger_path(cache_dir):
    """data/robots-unreachable.json beside data/robots-cache (committed with
    data/, unlike the cache, so the first day a host failed survives a fresh
    clone)."""
    return os.path.join(os.path.dirname(os.path.normpath(cache_dir)), UNREACHABLE_LEDGER)


def _ledger_load(cache_dir):
    try:
        with open(unreachable_ledger_path(cache_dir), encoding="utf-8") as fh:
            got = json.load(fh)
        return got if isinstance(got, dict) else {}
    except (OSError, ValueError):
        return {}


def _ledger_save(cache_dir, ledger):
    path = unreachable_ledger_path(cache_dir)
    try:
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(ledger, fh, indent=1, sort_keys=True)
            fh.write("\n")
        os.replace(tmp, path)
    except OSError:
        pass


def _ledger_clear(cache_dir, scheme, host):
    ledger = _ledger_load(cache_dir)
    if ledger.pop("{0}://{1}".format(scheme, host), None) is not None:
        _ledger_save(cache_dir, ledger)


def _ledger_note(cache_dir, scheme, host, reason, now):
    """Record today's failure; return the days since the first one."""
    key = "{0}://{1}".format(scheme, host)
    ledger = _ledger_load(cache_dir)
    today = time.strftime("%Y-%m-%d", time.gmtime(now))
    entry = ledger.get(key) if isinstance(ledger.get(key), dict) else {}
    first = entry.get("first") or today
    ledger[key] = {"first": first, "last": today, "reason": str(reason)[:120]}
    _ledger_save(cache_dir, ledger)
    try:
        t0 = time.mktime(time.strptime(first, "%Y-%m-%d"))
        t1 = time.mktime(time.strptime(today, "%Y-%m-%d"))
    except ValueError:
        return 0
    return int(round((t1 - t0) / 86400.0))


def _load_cache(cache_dir, scheme, host, now):
    """(text, age_seconds) of the last good read if under 24 h old, else None."""
    try:
        with open(robots_cache_path(cache_dir, scheme, host), encoding="utf-8") as fh:
            got = json.load(fh)
        age = now - float(got["fetched_at"])
        text = got["text"]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    if not isinstance(text, str) or age < 0 or age > ROBOTS_CACHE_MAX_AGE:
        return None
    if got.get("status") in REFUSAL_STATUS:
        return None     # a 401/403/429 answer is never a stand-in for an unreachable host
    return text, age


def read_robots(client, scheme, host, feed, log=print, budget=None, cache_dir=AUTO,
                sleep=None, clock=None, now=None):
    """Read {scheme}://{host}/robots.txt for one run: (text, unreachable).

    The one place robots.txt is fetched, for src/prov_fetch.Context and
    src/robots_guard (which is a Context). `unreachable` is None when the
    host answered (or a recent copy stood in), else the reason the host is
    read as Disallow: / for this run.

      * each attempt waits up to ROBOTS_TIMEOUT (45 s), with the client's own
        retries off (we retry here, so the attempts are counted and logged);
      * a timeout or connection error is retried: ROBOTS_ATTEMPTS (3) in all,
        ROBOTS_BACKOFF (5 s, 15 s) between them;
      * a 4xx means no rules (RFC 9309 2.3.1.2: 'unavailable'), at once, no
        retry, 401 and 403 included (business.senedd.wales's API answers 200
        behind a 403 robots.txt); a 429 means back off: Disallow: / for this
        run, at once, no retry, no cached copy (22 October 2026). A host that
        refuses real requests is closed by src/http's breaker, and a host the
        run already closed is not asked for robots.txt at all;
      * redirects are followed, at most ROBOTS_MAX_REDIRECTS (5) of them, to
        any host (src/http); more than five is "unavailable": no rules. A
        read that ends on an HTML page (a redirect to a home page, an app
        shell) has no robots groups: no rules (16 October 2026, Chris). A
        real robots file reached by redirect is honoured like any other;
      * a 5xx answered promptly is retried ONCE after ROBOTS_5XX_WAIT (RFC
        9309 allows treating it as temporary) and is then Disallow: /;
      * the whole read is bounded: ROBOTS_HOST_BUDGET (150 s) per host, and
        never past the collector's budget (src/drain.Budget) when one is
        passed; a later attempt's timeout shrinks to the time left;
      * a good read (2xx, or a 4xx: no rules) is saved under data/robots-cache/
        (gitignored) with its fetch time. When the host is unreachable now
        and the saved copy is under 24 hours old (RFC 9309 2.4), that copy is
        used and logged; an older copy is ignored (Disallow: / as before).
    The caller caches the result per host for the run.
    """
    url = "{0}://{1}/robots.txt".format(scheme, host)
    slug = "robots-" + host
    sleep = sleep or getattr(client, "_sleep", None) or time.sleep
    clock = clock or getattr(client, "_clock", None) or time.monotonic
    wall = now or time.time
    cache_dir = _cache_dir_for(client, cache_dir)

    takes_timeout = _takes_timeout(client.get_text)
    start = clock()

    def left():
        rest = ROBOTS_HOST_BUDGET - (clock() - start)
        if budget is not None and getattr(budget, "seconds", None) is not None:
            rest = min(rest, budget.seconds - budget.spent())
        return rest

    attempts = 0
    fivexx = 0
    last = None
    while True:
        remaining = left()
        if attempts and remaining < ROBOTS_MIN_ATTEMPT:
            log("  {0}: robots.txt read out of time after {1} attempt(s)".format(host, attempts))
            break
        timeout = max(1.0, min(ROBOTS_TIMEOUT, remaining))
        attempts += 1
        saved = getattr(client, "max_retries", None) if hasattr(client, "max_retries") else None
        try:
            if saved is not None:
                client.max_retries = 0
            if takes_timeout:
                text = client.get_text(url, feed, slug, timeout=timeout, archive=False)
            else:
                text = client.get_text(url, feed, slug, archive=False)
        except FetchError as exc:
            if getattr(exc, "host_closed", False):
                # The host refused us earlier in this run (src/http's
                # breaker): not asked again, robots.txt included, and no
                # cached copy stands in for a host that is refusing us.
                return DISALLOW_ALL, ("robots.txt for {0} not asked: {1}; host skipped this "
                                      "run".format(host, exc.reason))
            code = _status(exc)
            if code == 429:
                # 22 October 2026 (Chris): a robots.txt answering 429 asks us
                # to back off: Disallow: / for this run, at once, no retry and
                # no cached copy standing in. The host is not closed here:
                # src/http's breaker closes a host that refuses real requests.
                return DISALLOW_ALL, ("robots.txt for {0} answered HTTP 429 (too many requests); "
                                      "host skipped this run".format(host))
            if isinstance(code, int) and 300 <= code < 400:
                # More than ROBOTS_MAX_REDIRECTS (5) redirects: RFC 9309
                # 2.3.1.2 lets a crawler take the file as unavailable, which
                # 2.3.1.3 reads as no rules (16 October 2026, Chris).
                log("  {0}: robots.txt redirected more than {1} times; read as "
                    "unavailable (no rules, RFC 9309 2.3.1.2)".format(host, ROBOTS_MAX_REDIRECTS))
                if cache_dir:
                    _save_cache(cache_dir, scheme, host, "", code, wall())
                return "", None
            if isinstance(code, int) and 400 <= code < 500:
                if cache_dir:
                    _save_cache(cache_dir, scheme, host, "", code, wall())
                return "", None          # RFC 9309 2.3.1.2: no rules
            last = code or getattr(exc, "cause", exc)
            if isinstance(code, int):
                fivexx += 1
                if fivexx >= ROBOTS_5XX_ATTEMPTS:
                    log("  {0}: robots.txt attempt {1} answered {2}; no more "
                        "retries".format(host, attempts, code))
                    break
                wait = ROBOTS_5XX_WAIT
            elif _bad_certificate(last):
                # An expired or unverifiable certificate does not mend in 20
                # seconds (21 December 2026: Panama's and Rio's hosts cost every
                # sweep two waits each): no retry.
                log("  {0}: robots.txt attempt {1} failed ({2}); a certificate "
                    "fault, no retry".format(host, attempts, last))
                break
            else:
                if attempts - fivexx >= ROBOTS_ATTEMPTS:
                    log("  {0}: robots.txt attempt {1} failed ({2}); no more "
                        "retries".format(host, attempts, last))
                    break
                wait = ROBOTS_BACKOFF[min(attempts - fivexx - 1, len(ROBOTS_BACKOFF) - 1)]
            if left() - wait < ROBOTS_MIN_ATTEMPT:
                log("  {0}: robots.txt attempt {1} failed ({2}); no time left to "
                    "retry".format(host, attempts, last))
                break
            log("  {0}: robots.txt attempt {1} failed ({2}); retrying in {3:.0f}s".format(
                host, attempts, last, wait))
            sleep(wait)
            continue
        finally:
            if saved is not None:
                client.max_retries = saved
        if attempts > 1:
            log("  {0}: robots.txt read on attempt {1}".format(host, attempts))
        if looks_like_html(text):
            # A robots.txt request that ends on a web page -- a redirect to
            # the home page (dokumente.landtag.rlp.de), a portal's app shell
            # answering every path -- has no robots groups: no rules (RFC
            # 9309 2.2: a body without valid groups restricts nothing; 16
            # October 2026, Chris). Said once, so the log shows why.
            log("  {0}: robots.txt answered a web page, not a robots file; no rules".format(host))
            text = ""
        if cache_dir:
            _save_cache(cache_dir, scheme, host, text, 200, wall())
        return text, None

    if cache_dir:
        cached = _load_cache(cache_dir, scheme, host, wall())
        if cached is not None:
            text, age = cached
            log("  {0}: robots.txt unreachable ({1}); using the copy read {2:.1f} h ago "
                "(RFC 9309 2.4: under 24 h)".format(host, last, age / 3600.0))
            return text, None
        days = _ledger_note(cache_dir, scheme, host, last, wall())
        if days >= ROBOTS_LONG_UNREACHABLE_DAYS:
            # RFC 9309 2.3.1.4: unreachable for 30 days or more, so read as
            # unavailable (2.3.1.3): no rules. Logged every run, so the log
            # says why the host is being read again.
            log("  {0}: robots.txt unreachable ({1}) for {2} days; read as unavailable, "
                "no rules (RFC 9309 2.3.1.4: 30 days)".format(host, last, days))
            return "", None
    return DISALLOW_ALL, ("robots.txt for {0} unreachable ({1}); host skipped until "
                          "it answers".format(host, last))


ROBOTS_CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config", "robots.yaml")


def obey_robots(path=None):
    """Whether robots.txt is obeyed (config/robots.yaml `obey`; PARL_OBEY_ROBOTS=1 or 0 overrides it).
    Chris, 7 December 2026 (10:14): "Ignore all robots.txt for this project", so the default is False."""
    env = os.environ.get("PARL_OBEY_ROBOTS")
    if env is not None and env.strip() != "":
        return env.strip().lower() in ("1", "true", "yes")
    try:
        import yaml
        with open(path or ROBOTS_CONFIG, encoding="utf-8") as fh:
            return bool((yaml.safe_load(fh) or {}).get("obey", False))
    except OSError:
        return False


class Context:
    def __init__(self, conn, client, prov, feed=None, since=None, until=None,
                 limit=None, budget=None, dry_run=False, refresh=False, log=print,
                 robots=True, robots_cache_dir=AUTO, robots_sleep=None, robots_clock=None,
                 robots_now=None, raw_feed=None):
        self.conn = conn
        self.client = client
        self.prov = prov
        self.feed = feed or "prov-" + prov
        # The raw archive's feed, when it is not the gap feed (12 November
        # 2026): the speeches reader (feed prov-<code>-speeches, for its gaps)
        # fetches the same Hansard days as the vote collector, and archiving
        # them under its own feed kept every transcript twice (about 1 GB a
        # copy). It passes raw_feed="prov-<code>", so the second fetch of a day
        # rewrites the same file. Every other caller archives under its feed.
        self._raw_feed = raw_feed
        self.since = since
        self.until = until
        self.limit = limit
        self.budget = budget
        self.dry_run = dry_run
        self.refresh = refresh
        self.log = log
        self.robots = robots
        self.gaps = []
        self.records_read = 0
        self._robots = {}
        # read_robots() knobs (additive, 12 October 2026): the on-disk copy's
        # directory (AUTO: data/robots-cache beside the client's data/raw;
        # None: no disk copy) and the clocks, injectable for tests.
        self.robots_cache_dir = robots_cache_dir
        self.robots_sleep = robots_sleep
        self.robots_clock = robots_clock
        self.robots_now = robots_now
        self._stopped = False
        if getattr(client, "throttle", None) is not None and client.throttle < MIN_THROTTLE:
            client.throttle = MIN_THROTTLE
        # 13 October 2026: robots.txt is asked about every redirect hop too,
        # not only the first URL (src/http._RedirectHandler). A hop it
        # disallows raises RobotsRefused, which text()/bytes() record as a
        # gap like any other FetchError.
        add_guard = getattr(client, "add_redirect_guard", None)
        if robots and callable(add_guard):
            add_guard(self.redirect_refusal)

    # -- bookkeeping ----------------------------------------------------------

    def gap(self, detail):
        self.gaps.append(detail)
        self.log("  [gap] {0}".format(str(detail)[:160]))

    def in_window(self, date):
        if not date:
            return True
        if self.since and date < self.since:
            return False
        if self.until and date > self.until:
            return False
        return True

    def stop(self):
        """True once the record limit or the clock is spent; says so once."""
        if self._stopped:
            return True
        if self.limit is not None and self.records_read >= self.limit:
            self.log("  record cap ({0}) reached; the rest lands on the next run "
                     "-- disclosed, not silent".format(self.limit))
            self._stopped = True
        elif self.budget is not None and self.budget.exhausted():
            self.log(self.budget.disclose("records", self.records_read))
            self._stopped = True
        return self._stopped

    # -- robots ---------------------------------------------------------------

    def _parser(self, url):
        parts = urlsplit(url)
        host = parts.netloc
        if host not in self._robots:
            # One reader for Context and src/robots_guard (12 October 2026,
            # "patient robots.txt reads"): read_robots() waits longer, retries
            # timeouts and dropped connections, and falls back to a copy read
            # in the last 24 hours. See its docstring and docs/robots-runtime.md.
            text, unreachable = read_robots(
                self.client, parts.scheme, host, self.raw_feed, log=self.log,
                budget=getattr(self, "budget", None),
                cache_dir=getattr(self, "robots_cache_dir", AUTO),
                sleep=getattr(self, "robots_sleep", None),
                clock=getattr(self, "robots_clock", None),
                now=getattr(self, "robots_now", None))
            if unreachable:
                self.gap(unreachable)
            rp = Robots(text)
            # 12 October 2026 (additive): the reason a host is refused as a
            # whole, so src/robots_guard can say "host skipped" once rather
            # than "path disallowed" for every URL on it. None when the host
            # answered.
            rp.unreachable = unreachable
            # Two independent readers, and a URL is fetched only if BOTH allow
            # it: the Robots class (built for Ontario's '/*?' wildcard) and
            # star_rules (built for Quebec's rules split across many '*'
            # groups and its literal query paths). They were written the same
            # day by two builds; neither is allowed to be the weaker one.
            rp.star_rules = star_rules(text, self.client.user_agent)
            delay = rp.crawl_delay(self.client.user_agent)
            if delay and float(delay) > (self.client.throttle or 0):
                self.log("  {0}: robots.txt Crawl-delay {1}s honoured".format(host, delay))
                if hasattr(self.client, "set_host_throttle"):
                    # Per host: legnb.ca's 10 s must not slow every other host.
                    self.client.set_host_throttle(host, float(delay))
                else:
                    self.client.throttle = float(delay)
            self._robots[host] = rp
        return self._robots[host]

    def refusal(self, url):
        """None when robots.txt allows `url`, else (reason, host_skipped):
        host_skipped is True when robots.txt could not be read at all.
        None always while the project ignores robots.txt (obey_robots()):
        robots.txt is still read once per host, for its Crawl-delay."""
        if not self.robots:
            return None
        if not obey_robots():
            self._parser(url)                 # its Crawl-delay is still honoured
            return None
        rp = self._parser(url)
        unreachable = getattr(rp, "unreachable", None)
        if unreachable:
            return unreachable, True
        if self.allowed(url):
            return None
        return "robots.txt disallows {0}; not fetched".format(url), False

    def redirect_exempt(self, url):
        """True for a hop fetched with no robots.txt read (GuardedClient
        sets this for documented APIs and written permissions)."""
        return False

    def redirect_refusal(self, url, origin):
        """The redirect guard (src/http.HttpClient.add_redirect_guard): None
        when robots.txt allows the hop to `url`, else (reason, False). The
        reason names the hop and the URL first asked for."""
        if not self.robots or self.redirect_exempt(url):
            return None
        refused = self.refusal(url)
        if not refused:
            return None
        reason, unreachable = refused
        if unreachable:
            return ("{0}; {1} (redirected from {2}) not fetched".format(reason, url, origin), False)
        return ("robots.txt disallows {0} (redirected from {1}); not fetched".format(url, origin),
                False)

    def allowed(self, url):
        if not self.robots:
            return True
        if not obey_robots():
            self._parser(url)                 # its Crawl-delay is still honoured
            return True
        rp = self._parser(url)
        if not (rp.can_fetch(self.client.user_agent, url) and rp.can_fetch("*", url)):
            return False
        return rule_allows(getattr(rp, "star_rules", []), url)

    # -- fetches: None on failure, with the gap recorded ------------------------

    def _guard(self, url):
        if not self.allowed(url):
            self.gap("robots.txt disallows {0}; not fetched".format(url))
            return False
        return True

    @property
    def raw_feed(self):
        return self.__dict__.get("_raw_feed") or self.feed

    def text(self, url, slug, encoding=None, archive=False):
        if not self._guard(url):
            return None
        try:
            return self.client.get_text(url, self.raw_feed, slug, archive=archive,
                                        fallback_encoding=encoding)
        except FetchError as exc:
            self.gap("{0}: {1}".format(url, exc.cause))
            return None

    def bytes(self, url, slug, archive=False):
        if not self._guard(url):
            return None
        try:
            return self.client.get_bytes(url, self.raw_feed, slug, archive=archive)
        except FetchError as exc:
            self.gap("{0}: {1}".format(url, exc.cause))
            return None

    def bytes_if_there(self, url, slug):
        """bytes(), for an address that may not exist yet: a 404 is None and
        no gap; every other failure is still one."""
        if not self._guard(url):
            return None
        try:
            return self.client.get_bytes(url, self.raw_feed, slug, archive=False)
        except FetchError as exc:
            if getattr(exc.cause, "code", None) != 404 and "404" not in str(exc.cause)[:20]:
                self.gap("{0}: {1}".format(url, exc.cause))
            return None

    def post_form(self, url, fields, slug):
        """An HTML form POST (Quebec's month-by-month sitting index)."""
        if not self._guard(url):
            return None
        try:
            return self.client.post_form(url, fields, self.raw_feed, slug)
        except FetchError as exc:
            self.gap("{0} (form post): {1}".format(url, exc.cause))
            return None

    def post_json(self, url, body, slug):
        if not self._guard(url):
            return None
        try:
            return self.client.post_json(url, body, self.raw_feed, slug)
        except (FetchError, ValueError) as exc:
            self.gap("{0}: {1}".format(url, getattr(exc, "cause", exc)))
            return None


# -- robots.txt -------------------------------------------------------------

class Robots:
    """robots.txt as the major crawlers read it (RFC 9309).

    Written because urllib.robotparser cannot honour Ontario's: ola.org
    ends its file with a SECOND `User-agent: *` group holding `Disallow: /*?`
    (no query strings), and the standard library both ignores every `*`
    group after the first and treats `*` and `$` in a path literally -- so
    it would have let us fetch every query-string URL ola.org forbids.

      * groups naming the same agent are merged;
      * our agent uses the groups whose name is a token of its product name
        ('citizengo-parlmonitor'), else the `*` groups. Manitoba's groups for
        GPTBot, ClaudeBot and the rest do not name us; if Manitoba ever names
        us, this obeys it (docs/canada-provinces-scope.md, "Decisions");
      * `*` matches any run of characters, a trailing `$` anchors the end;
      * the longest matching rule wins, and Allow wins a tie.
    """

    def __init__(self, text):
        self.groups = []           # [(agents, [(allow, pattern)], crawl_delay)]
        agents, rules, delay, in_rules = [], [], None, False
        for raw in (text or "").splitlines():
            line = raw.split("#", 1)[0].strip()
            if ":" not in line:
                continue
            field, _, value = line.partition(":")
            field, value = field.strip().lower(), value.strip()
            if field == "user-agent":
                if in_rules:
                    self.groups.append((agents, rules, delay))
                    agents, rules, delay, in_rules = [], [], None, False
                agents.append(value.lower())
            elif field in ("allow", "disallow"):
                in_rules = True
                if agents and value:
                    rules.append((field == "allow", value))
            elif field == "crawl-delay":
                in_rules = True
                try:
                    delay = float(value)
                except ValueError:
                    pass
        if agents:
            self.groups.append((agents, rules, delay))

    def _groups_for(self, user_agent):
        product = (user_agent or "*").split("/")[0].strip().lower()
        named = [g for g in self.groups
                 if any(a != "*" and a and a in product for a in g[0])] if product != "*" else []
        return named or [g for g in self.groups if "*" in g[0]]

    @staticmethod
    def _matches(pattern, path):
        anchored = pattern.endswith("$")
        body = pattern[:-1] if anchored else pattern
        rx = "^" + ".*".join(re.escape(p) for p in body.split("*")) + ("$" if anchored else "")
        return re.match(rx, path) is not None

    def can_fetch(self, user_agent, url):
        parts = urlsplit(url)
        path = (parts.path or "/") + ("?" + parts.query if parts.query else "")
        best = None                  # (length, allow)
        for _agents, rules, _delay in self._groups_for(user_agent):
            for allow, pattern in rules:
                if self._matches(pattern, path):
                    key = (len(pattern), allow)
                    if best is None or key > best:
                        best = key
        return True if best is None else best[1]

    def crawl_delay(self, user_agent):
        delays = [g[2] for g in self._groups_for(user_agent) if g[2]]
        if not delays and (user_agent or "*") != "*":
            delays = [g[2] for g in self._groups_for("*") if g[2]]
        return max(delays) if delays else None

# -- robots.txt: every group that names us or '*' -----------------------------

def star_rules(text, user_agent):
    """[(allow, path)] from EVERY group of robots.txt that names '*' or us.

    urllib.robotparser keeps only the FIRST 'User-agent: *' group and drops
    the rest. assnat.qc.ca writes one group per rule (2 October 2026): its
    'Disallow: /json/' -- the vote register's data feed -- sits in the
    seventh '*' group, so the standard parser reported the feed ALLOWED. It
    also failed to match the six disallowed /Media/Process.aspx?MediaId=...
    documents literally, because it re-quotes the query. This reads every
    matching group and compares paths literally (and unquoted), longest rule
    first, as the robots standard says."""
    rules, agents, in_rules = [], [], False
    ua = (user_agent or "").lower()
    for raw in (text or "").splitlines():
        line = raw.split("#", 1)[0].strip().lstrip("\ufeff")
        if not line or ":" not in line:
            continue
        field, _, value = line.partition(":")
        field, value = field.strip().lower(), value.strip()
        if field == "user-agent":
            if in_rules:
                agents, in_rules = [], False
            agents.append(value.lower())
            continue
        if field not in ("allow", "disallow"):
            continue
        in_rules = True
        ours = any(a == "*" or (a and a in ua) for a in agents)
        if ours and value:
            rules.append((field == "allow", value))
    return rules


def rule_allows(rules, url):
    from urllib.parse import unquote
    parts = urlsplit(url)
    target = parts.path + ("?" + parts.query if parts.query else "")
    forms = {target, unquote(target)}
    best = None

    def matches(pattern, target):
        # RFC 9309: '*' is any run of characters, a trailing '$' anchors the
        # end; everything else is literal and matches from the start.
        anchored = pattern.endswith("$")
        body = pattern[:-1] if anchored else pattern
        rx = ".*".join(re.escape(part) for part in body.split("*"))
        return re.match(rx + ("$" if anchored else ""), target) is not None

    for allow, path in rules:
        if any(matches(path, f) or matches(unquote(path), f) for f in forms):
            if best is None or len(path) > len(best[1]) or (len(path) == len(best[1]) and allow):
                best = (allow, path)
    return True if best is None else best[0]


# -- document helpers -------------------------------------------------------

class Unreadable(Exception):
    """A record that is truncated or not the document it claims to be. It is
    a GAP, never an empty sitting (the NB Hansard of 20 November 2025)."""


def rebuild_cut_xref(raw):
    """A PDF cut off INSIDE its closing cross-reference table, with every
    object before it intact -> the same bytes with that table rebuilt from
    the objects themselves and a trailer appended; None when the file is cut
    anywhere else. legnb.ca serves dozens of Hansard PDFs that way (measured
    9 October 2026: the 3 June 2026 sitting stops at byte 1,999,872 inside a
    7,000-entry table of free objects, and the rebuilt file reads all 182
    pages to "The House adjourned at 6 p.m."). The caller must still prove
    the text complete; rebuilding the index adds no text that was not there."""
    import re
    if not raw or raw[:5] != b"%PDF-" or b"%%EOF" in raw[-2048:]:
        return None
    cut = raw.rfind(b"\nxref")
    if cut < 0 or raw.rfind(b"endobj") > cut:
        return None                       # cut inside the body, not the table
    root = re.findall(rb"(\d+) 0 obj\s*<<[^>]*?/Type\s*/Catalog", raw[:cut])
    if len(root) != 1:
        return None
    body = raw[:cut + 1]
    offsets = {}
    for m in re.finditer(rb"(?<![0-9])(\d+) 0 obj", body):
        offsets[int(m.group(1))] = m.start()
    if not offsets:
        return None
    size = max(offsets) + 1
    rows = [b"xref\n0 %d\n" % size, b"0000000000 65535 f \n"]
    for i in range(1, size):
        rows.append(b"%010d 00000 n \n" % offsets[i] if i in offsets else b"0000000000 65535 f \n")
    return (body + b"".join(rows)
            + b"trailer\n<< /Size %d /Root %s 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (size, root[0], len(body)))


def pdf_text(raw, pages=None, joiner="\n=====PAGE\n", limit_mb=None):
    """Text of a PDF's pages (all, or the given indexes). `limit_mb` raises
    pypdf's 75 MB cap on one decompressed stream for this read only, for a
    caller that reads a known official publisher's very large files (the
    Spanish budget bills' BOCG, 22 December 2026); the cap is restored after."""
    if not raw or not raw[:5] == b"%PDF-":
        raise Unreadable("not a PDF ({0} bytes)".format(len(raw or b"")))
    if b"%%EOF" not in raw[-2048:]:
        raise Unreadable("truncated PDF: no %%EOF marker in {0} bytes".format(len(raw)))
    import pypdf
    from pypdf import filters
    saved = filters.ZLIB_MAX_OUTPUT_LENGTH
    if limit_mb:
        filters.ZLIB_MAX_OUTPUT_LENGTH = max(saved, int(limit_mb) * 1_000_000)
    try:
        reader = pypdf.PdfReader(io.BytesIO(raw))
        idx = range(len(reader.pages)) if pages is None else [
            i for i in pages if i < len(reader.pages)]
        return joiner.join(reader.pages[i].extract_text() or "" for i in idx)
    except Exception as exc:  # pypdf raises a zoo of errors on a damaged file
        raise Unreadable("PDF could not be read: {0}".format(exc))
    finally:
        filters.ZLIB_MAX_OUTPUT_LENGTH = saved


def glyph_width(text, font_dict, font_size):
    """Advance width of `text` in text-space units, from the font's own
    /Widths (500/1000 em for a glyph it does not list); a font we cannot
    measure falls back to a mean advance of 0.43 em."""
    try:
        widths, first = font_dict.get("/Widths"), int(font_dict.get("/FirstChar", 0))
        if widths is not None:
            ws = [float(w) for w in widths]
            total = 0.0
            for c in text:
                k = ord(c) - first
                total += ws[k] if 0 <= k < len(ws) and ws[k] else 500.0
            return total / 1000.0 * float(font_size or 10.0)
    except Exception:  # noqa: BLE001
        pass
    return len(text) * 0.43 * float(font_size or 10.0)


def pdf_fragments(raw, pages=None, want=None, extents=False):
    """Positioned text of a PDF: [(page, x, y, text)] in drawing order, for
    pages laid out in columns (Ontario's Hansard member list), where plain
    extraction runs the columns together. `pages` may index from the end
    (-1 is the last page); `want`, if given, keeps only pages whose plain
    text contains it. With `extents`, each fragment also carries where it
    ENDS, from its font's glyph widths: (page, x, y, text, x_end), so a
    reader can tell two words drawn apart from one word drawn in pieces."""
    if not raw or not raw[:5] == b"%PDF-":
        raise Unreadable("not a PDF ({0} bytes)".format(len(raw or b"")))
    if b"%%EOF" not in raw[-2048:]:
        raise Unreadable("truncated PDF: no %%EOF marker in {0} bytes".format(len(raw)))
    try:
        import pypdf
        reader = pypdf.PdfReader(io.BytesIO(raw))
        n = len(reader.pages)
        idx = range(n) if pages is None else sorted({i % n for i in pages if -n <= i < n})
        out = []
        for i in idx:
            got = []

            def visit(text, cm, tm, fd, fs, got=got):
                if text and text.strip():
                    x = round(tm[4] * cm[0] + cm[4], 1)
                    end = x + glyph_width(text, fd or {}, fs) * (tm[0] or 1.0) * (cm[0] or 1.0)
                    got.append((x, round(tm[5] * cm[3] + cm[5], 1), text, round(end, 1)))
            plain = reader.pages[i].extract_text(visitor_text=visit) or ""
            if want and want not in plain:
                continue
            if extents:
                out.extend((i, x, y, t, e) for x, y, t, e in got)
            else:
                out.extend((i, x, y, t) for x, y, t, _e in got)
        return out
    except Exception as exc:
        raise Unreadable("PDF could not be read: {0}".format(exc))


def pdf_rows(raw, pages=None, turned=False):
    """The text fragments of a PDF's pages WITH their x positions: for the
    tables whose columns plain extraction runs together (New Brunswick's
    members list, Newfoundland's attendance summary, where a name column
    and a district column are both free text).

    [[(y, [(x0, x1, text), ...]), ...] per page], lines top to bottom,
    fragments left to right. Built on pypdf's layout engine, the private
    interface src/ca_gazette_pdf.py already uses; if it moves, the parse
    comes back empty and the caller records a gap.

    turned=True also reads a page stored sideways (/Rotate 90, its text
    drawn at 90 degrees), in the coordinates a reader sees; without it such
    text is left out, as always."""
    if not raw or not raw[:5] == b"%PDF-":
        raise Unreadable("not a PDF ({0} bytes)".format(len(raw or b"")))
    if b"%%EOF" not in raw[-2048:]:
        raise Unreadable("truncated PDF: no %%EOF marker in {0} bytes".format(len(raw)))
    import logging

    try:
        import pypdf
        from pypdf._text_extraction._layout_mode import _fixed_width_page as fw
        logging.getLogger("pypdf").setLevel(logging.ERROR)
        reader = pypdf.PdfReader(io.BytesIO(raw))
        idx = range(len(reader.pages)) if pages is None else [
            i for i in pages if i < len(reader.pages)]
        out = []
        for i in idx:
            page = reader.pages[i]
            contents = page.get_contents()
            if contents is None:
                out.append([])
                continue
            ops = iter(pypdf.generic.ContentStream(contents, reader, "bytes").operations)
            side = turned and page.get("/Rotate") == 90
            frags = fw.text_show_operations(ops, page._layout_mode_fonts(), not side, None)
            if side:
                frags = [{"text": f["text"], "ty": -float(f["tx"]), "tx": float(f["ty"]),
                          "displaced_tx": float(f["ty"]) + 0.5 * f["font_size"] * len(f["text"])} for f in frags or []]
            lines = {}
            for f in frags or []:
                if f["text"].strip():
                    lines.setdefault(round(f["ty"]), []).append(
                        (float(f["tx"]), float(f["displaced_tx"]), f["text"]))
            # Fragments of one printed row can sit a point apart (the 2025
            # NL attendance summary set 'Parsons, Jim' 1 pt above his
            # district): rows within 2 pt are one line.
            merged = []
            for y in sorted(lines, reverse=True):
                if merged and merged[-1][0] - y <= 2:
                    merged[-1][1].extend(lines[y])
                else:
                    merged.append((y, list(lines[y])))
            out.append([(y, sorted(fr)) for y, fr in merged])
        return out
    except Unreadable:
        raise
    except Exception as exc:  # pypdf raises a zoo of errors on a damaged file
        raise Unreadable("PDF could not be read: {0}".format(exc))


def join_fragments(frags):
    """One string from left-to-right fragments: a fragment that starts where
    the last one ended (within 1 pt) is the same word."""
    out, end = "", None
    for x0, x1, text in frags:
        if end is not None and x0 - end < 1.0:
            out += text
        else:
            out += (" " if out else "") + text.lstrip()
        end = x1
    return re.sub(r"\s+", " ", out).strip()


def split_columns(frags, edges):
    """Cut one line's fragments into columns at the given left edges (the x
    of each column heading). A fragment belongs to the last column whose
    edge is at or left of its start (2 pt of slack)."""
    cols = [[] for _ in edges]
    for f in frags:
        k = 0
        for j, e in enumerate(edges):
            if f[0] >= e - 2:
                k = j
        cols[k].append(f)
    return [join_fragments(c) for c in cols]


_TAG = re.compile(r"<[^>]+>")
_COMMENT = re.compile(r"<!--.*?-->|<!\[if[^>]*>|<!\[endif\]>|<script.*?</script>|<style.*?</style>",
                      re.S | re.I)


def html_text(fragment):
    """Visible text of an HTML fragment, whitespace collapsed. Tags are
    removed WITHOUT a space, so Word's '<span>Nippi</span>-Albright' stays
    one word; line breaks inside the source become spaces."""
    s = _COMMENT.sub("", fragment or "")
    s = re.sub(r"<br[^>]*>", " ", s, flags=re.I)
    s = _TAG.sub("", s)
    return re.sub(r"\s+", " ", _html.unescape(s)).strip()


def slug(text, max_length=60):
    from src.prov_names import fold
    s = re.sub(r"[^a-z0-9]+", "-", fold(text)).strip("-")
    return s[:max_length].rstrip("-") or "x"


# -- sessions, as each legislature's own index lists them ----------------------
#
# The backfill (tools/prov_collect.py --all-sessions) and the weekly's
# new-session check take the list of sessions from the legislature's OWN
# index page -- a page each collector already reads -- never from a list typed
# into the repo: a session left off a typed list would be skipped in silence,
# while a session the index lists and the parser cannot read is a gap. Each
# module's list_sessions(ctx) returns
#     [{"code": "31-2", "start": "2025-01-01", "end": "2026-12-31" or None}]
# oldest first. Where the index prints years only, a span runs from 1 January
# of the first year to 31 December of the last; an open session ends None.

def session_order(code):
    """(31, 2) for '31-2': sessions compare by legislature, then session."""
    leg, _, sess = str(code).partition("-")
    return int(leg), int(sess or 0)


def year_span(code, first, last=None, open_ended=False):
    """A session spanning whole years ('2010-2011', '2019', '2025-')."""
    first = int(first)
    last = int(last) if last else (None if open_ended else first)
    return {"code": code, "start": "{0}-01-01".format(first),
            "end": "{0}-12-31".format(last) if last else None}


def sessions_sorted(items):
    """De-duplicated by code (the first listing wins), oldest first."""
    seen = {}
    for s in items:
        seen.setdefault(s["code"], s)
    return sorted(seen.values(), key=lambda s: session_order(s["code"]))


def overlaps(session, since=None, until=None):
    """True when the session's span touches [since, until]. A session with
    no known end is open, and overlaps any window that starts after it."""
    if since and session.get("end") and session["end"] < since:
        return False
    if until and session.get("start") and session["start"] > until:
        return False
    return True
