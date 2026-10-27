"""The Austrian RIS open-data interfaces (OGD RIS API, JSON, and OGD RIS
SERVICE, XML), under the conditions the Bundeskanzleramt set us in writing
(23 October 2026: RIS-IT Support / Cámara Unidad de Informática replies).

THE PERMISSION. RIS-IT Support (ris.it@bka.gv.at), replying on 23 October
2026 to our request of 16 October: both interfaces are public and need no
registration (docs in the OGD catalogue,
https://www.data.gv.at/datasets/0fb9ae1a-92cb-4ab8-a589-470c16d4fe21, and
the FAQ at https://www.ris.bka.gv.at/UI/Ogd.aspx), robots.txt has been
revised so that our application may read them, on these conditions (verbatim):

    "Höchstens 0,5 Requests pro Sekunde (d.h. eine Pause von mindestens
    zwei Sekunden zwischen den Abfragen); keine parallelen Verbindungen;
    Durchführung der Abfragen nur außerhalb der Bürozeiten (d.h. zwischen
    20:00 und 05:00 Uhr; Sommerzeit: UTC+2, Winterzeit: UTC+1) oder an
    Wochenenden bzw. österreichischen Feiertagen"

plus: no bulk downloads; the History query for changes; documents only
through the ContentUrl addresses the API returns (ogd.ris.bka.gv.at/Dokumente/...).
On 23 October 2026, with Chris's approval, we sent RIS-IT Support the
address our requests come from (the Mac Mini, 31.51.160.254) and our
User-Agent, and confirmed that we follow every one of these rules, for a
weekly read of the Bundesgesetzblatt and the Begutachtungsentwürfe, with
attribution (CC BY 4.0). Recorded in src/robots_guard.PERMISSIONS,
docs/robots-runtime.md and docs/austria-scope.md.

WHAT THIS MODULE ENFORCES, for every RIS request any collector makes
(RisClient wraps the run's guarded client; nothing asks RIS around it):

  * THE WINDOW: Vienna local time (Europe/Vienna, so summer and winter time
    follow on their own) 20:00 to 05:00, or a Saturday or Sunday, or an
    Austrian public holiday (HOLIDAYS: the 13 statutory days of the
    Feiertagsruhegesetz, Easter computed). Outside it a request is never
    sent: RisClosed is raised. A reader asks the window first
    (RisClient.closed) and, outside it, skips cleanly: a [skip] line, no gap,
    no failed run (src/secondary_leg_sources/at.py; gov docs 'bgbl' and
    'begut' since 27 October 2026, Chris approved). The window is asked
    again before EVERY request, so a run that crosses 05:00 on a weekday
    stops there, with a gap for what was left unread.
  * THE ADDRESS: only the Mac Mini's address was given to RIS-IT Support, so
    a run on GitHub's runners (GITHUB_ACTIONS=true) never asks RIS.
  * THE PACE: at least GAP_S (2.0 s) between the end of one RIS request and
    the start of the next, in this process, across every host of RIS, and
    one request at a time (a process-wide lock: no parallel connections).
    The underlying client's retries back off 2, 8 and 20 s, never less.
  * NO BULK: at most MAX_REQUESTS a process; a reader that would need more
    stops with a gap and the next run goes on (History from where it got).
  * DOCUMENTS: a URL under ogd.ris.bka.gv.at/Dokumente/ is fetched only if
    an API reply of this process returned it as a ContentUrl; www.ris.bka.gv.at
    (the website) is never fetched at all.
  * ONLY THE INTERFACES: anything else on data.bka.gv.at is refused.

The readers use the History query for their weekly changes
(src/gov_doc_sources/at.py): a search over a date range only on a reader's
first run, or in the history backfill (one year a period).
"""

from __future__ import annotations

import datetime
import os
import threading
import time

API = "https://data.bka.gv.at/ris/api/v2.6/"
SERVICE = "https://data.bka.gv.at/ris/ogd/v2.6/ogdrisservice.asmx"
DOCS = "https://ogd.ris.bka.gv.at/Dokumente/"
# The API controllers we read (Bundesrecht: BgblAuth and Begut; History; the
# courts reader's Judikatur; the Landtage's Landesrecht).
CONTROLLERS = ("Bundesrecht", "History", "Judikatur", "Landesrecht")
# robots.txt too: a reader that asks it (tools/at_landtage.py's Context)
# asks it inside the window and at the pace, like any RIS request.
API_PREFIXES = tuple(API + c for c in CONTROLLERS) + (SERVICE, "https://data.bka.gv.at/robots.txt",
                                                       "https://ogd.ris.bka.gv.at/robots.txt")
HOSTS = ("data.bka.gv.at", "ogd.ris.bka.gv.at", "www.ris.bka.gv.at", "ris.bka.gv.at")

GAP_S = 2.0
MAX_REQUESTS = 60
OPEN_FROM, OPEN_UNTIL = 20, 5          # Vienna hours: 20:00 to 05:00
TZ = "Europe/Vienna"
ATTRIBUTION = ("Quelle: RIS (Rechtsinformationssystem des Bundes, Bundeskanzleramt), "
               "data.bka.gv.at, CC BY 4.0")
CONDITIONS = ("Höchstens 0,5 Requests pro Sekunde (d.h. eine Pause von mindestens zwei Sekunden "
              "zwischen den Abfragen); keine parallelen Verbindungen; Durchführung der Abfragen nur "
              "außerhalb der Bürozeiten (d.h. zwischen 20:00 und 05:00 Uhr; Sommerzeit: UTC+2, "
              "Winterzeit: UTC+1) oder an Wochenenden bzw. österreichischen Feiertagen")


class RisClosed(Exception):
    """A RIS request refused before it was sent: outside the window, on the
    wrong network, over the cap, or not an interface URL."""


# --- Austrian public holidays ----------------------------------------------------

def easter(year):
    """Easter Sunday (Gregorian; the anonymous algorithm)."""
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month, day = divmod(h + l - 7 * m + 114, 31)
    return datetime.date(year, month, day + 1)


FIXED = ((1, 1, "Neujahr"), (1, 6, "Heilige Drei Könige"), (5, 1, "Staatsfeiertag"),
         (8, 15, "Mariä Himmelfahrt"), (10, 26, "Nationalfeiertag"), (11, 1, "Allerheiligen"),
         (12, 8, "Mariä Empfängnis"), (12, 25, "Christtag"), (12, 26, "Stefanitag"))
MOVABLE = ((1, "Ostermontag"), (39, "Christi Himmelfahrt"), (50, "Pfingstmontag"),
           (60, "Fronleichnam"))


def holidays(year):
    """{date: name}: Austria's statutory public holidays (Feiertagsruhegesetz
    1957 § 1; Karfreitag has not been one since 2019)."""
    out = {datetime.date(year, m, d): n for m, d, n in FIXED}
    e = easter(year)
    for offset, name in MOVABLE:
        out[e + datetime.timedelta(days=offset)] = name
    return out


def vienna(now=None):
    """`now` (an aware datetime, default the clock) in Vienna local time."""
    from zoneinfo import ZoneInfo
    tz = ZoneInfo(TZ)
    if now is None:
        return datetime.datetime.now(tz)
    if now.tzinfo is None:
        now = now.replace(tzinfo=datetime.timezone.utc)
    return now.astimezone(tz)


def window_reason(now=None):
    """Why RIS may be asked at `now` ('night', 'weekend', 'holiday: <name>'),
    or None when it may not (office hours on a working day)."""
    t = vienna(now)
    if t.hour >= OPEN_FROM or t.hour < OPEN_UNTIL:
        return "night"
    if t.weekday() >= 5:
        return "weekend"
    name = holidays(t.year).get(t.date())
    return "holiday: " + name if name else None


def is_open(now=None):
    return window_reason(now) is not None


def next_open(now=None):
    """The next moment the window opens (Vienna time), for the gap line."""
    t = vienna(now).replace(second=0, microsecond=0)
    if is_open(t):
        return t
    t = t.replace(minute=0) + datetime.timedelta(hours=1)      # the window opens on the hour
    for _ in range(14 * 24):
        if is_open(t):
            return t
        t += datetime.timedelta(hours=1)
    return t


def refusal(now=None, env=None):
    """None when a RIS request may be sent now, else why not (a gap line)."""
    env = os.environ if env is None else env
    if env.get("GITHUB_ACTIONS") == "true":
        return ("RIS is read from the Mac Mini only (the address given to RIS-IT Support on 23 "
                "October 2026); not asked from GitHub's runners")
    if not is_open(now):
        t = vienna(now)
        return ("outside the RIS window (Vienna {0} {1}; RIS may be asked 20:00 to 05:00, at "
                "weekends and on Austrian public holidays): skipped, next window {2}".format(
                    t.strftime("%a"), t.strftime("%H:%M"), next_open(now).strftime("%a %d %b %H:%M")))
    return None


# --- the paced, gated client ------------------------------------------------------

_LOCK = threading.Lock()
_STATE = {"last_end": None, "requests": 0, "content_urls": set()}


def reset(state=None):
    """Forget the pace, the count and the returned ContentUrls (tests)."""
    _STATE.update(last_end=None, requests=0, content_urls=set())


def is_ris(url):
    from urllib.parse import urlsplit
    return (urlsplit(url or "").hostname or "").lower() in HOSTS


def content_urls(doc):
    """Every ContentUrl Url in an API reply (any depth)."""
    out = []

    def walk(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if k == "ContentUrl":
                    for cu in (v if isinstance(v, list) else [v]):
                        if isinstance(cu, dict) and cu.get("Url"):
                            out.append(cu["Url"])
                else:
                    walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(doc)
    return out


class RisClient:
    """Wraps the run's (guarded) client for RIS. Every get_* call asks the
    window, the network, the cap and the URL first, then waits out the 2 s
    gap holding the process-wide lock, so no two RIS requests overlap."""

    def __init__(self, client, clock=None, sleep=None, now=None, env=None, max_requests=None):
        self._client = client
        self._clock = clock or time.monotonic
        self._sleep = sleep or time.sleep
        self._now = now            # callable -> aware datetime (tests)
        self._env = env
        self.max_requests = MAX_REQUESTS if max_requests is None else max_requests
        # The underlying HttpClient spaces RIS hosts 2 s too (belt and braces).
        setter = getattr(client, "set_host_throttle", None)
        if callable(setter):
            for host in ("data.bka.gv.at", "ogd.ris.bka.gv.at"):
                try:
                    setter(host, GAP_S)
                except Exception:                       # noqa: BLE001
                    pass

    def __getattr__(self, name):
        return getattr(self._client, name)

    def closed(self):
        """Why RIS may not be asked at all now (outside the window, or on
        GitHub's runners), or None: a reason to skip, not a gap. The cap and
        the URL checks are refusal()'s."""
        return refusal(self._now() if self._now else None, self._env)

    def refusal(self, url=None):
        why = self.closed()
        if why:
            return why
        if url is not None:
            if url.startswith(DOCS):
                if url not in _STATE["content_urls"]:
                    return ("{0}: a RIS document is fetched only through a ContentUrl an API reply "
                            "returned".format(url))
            elif not url.startswith(API_PREFIXES):
                return "{0}: not a RIS OGD interface we read; not fetched".format(url)
        if _STATE["requests"] >= self.max_requests:
            return ("{0} RIS requests already made in this run (no bulk downloads); the rest wait "
                    "for the next run".format(self.max_requests))
        return None

    def _call(self, method, url, *args, **kwargs):
        why = self.refusal(url)
        if why:
            raise RisClosed(why)
        with _LOCK:
            last = _STATE["last_end"]
            if last is not None:
                wait = GAP_S - (self._clock() - last)
                if wait > 0:
                    self._sleep(wait)
            _STATE["requests"] += 1
            try:
                got = getattr(self._client, method)(url, *args, **kwargs)
            finally:
                _STATE["last_end"] = self._clock()
        if method == "get_json":
            _STATE["content_urls"].update(content_urls(got))
        return got

    def get_json(self, url, *args, **kwargs):
        return self._call("get_json", url, *args, **kwargs)

    def get_text(self, url, *args, **kwargs):
        return self._call("get_text", url, *args, **kwargs)

    def get_bytes(self, url, *args, **kwargs):
        return self._call("get_bytes", url, *args, **kwargs)


def wrap(client, **kwargs):
    return client if isinstance(client, RisClient) else RisClient(client, **kwargs)


def requests_made():
    return _STATE["requests"]


# --- the replies --------------------------------------------------------------------

def as_list(x):
    if x is None:
        return []
    if isinstance(x, dict) and "item" in x and len(x) == 1:
        x = x["item"]
    return x if isinstance(x, list) else [x]


def results(doc):
    """(hits, [OgdDocumentReference]) from an API reply; raises ValueError on
    the API's own Error object."""
    res = (doc or {}).get("OgdSearchResult") or {}
    if res.get("Error"):
        err = res["Error"]
        raise ValueError("RIS answered an error: {0}".format(
            (err.get("Message") if isinstance(err, dict) else err) or err))
    docs = res.get("OgdDocumentResults") or {}
    hits = docs.get("Hits") or {}
    try:
        total = int(hits.get("#text") if isinstance(hits, dict) else hits or 0)
    except (TypeError, ValueError):
        total = 0
    return total, as_list(docs.get("OgdDocumentReference"))


def search_url(controller, params, page=1):
    """An API GET URL: <API><controller>?<params>&DokumenteProSeite=OneHundred&Seitennummer=<page>."""
    from urllib.parse import urlencode
    q = list(params) + [("DokumenteProSeite", "OneHundred"), ("Seitennummer", str(page))]
    return API + controller + "?" + urlencode(q)


def history_url(application, since, until, page=1):
    """The History query: what changed in `application` between two dates."""
    return search_url("History", [("Anwendung", application), ("AenderungenVon", since),
                                  ("AenderungenBis", until)], page)
