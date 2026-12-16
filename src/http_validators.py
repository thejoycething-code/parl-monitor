"""What each URL answered last time, for conditional requests (16 December
2026, Chris: "Skip re-downloading pages that haven't changed, but only on the
sites where the data shows it's worth it").

With PM_HTTP_VALIDATORS naming a SQLite file (tools/mini_run.sh: the Mini's
~/runner/cache/http-validators.db, shared by every lane), src/http.py records
for every archived GET its URL, the body's SHA-1, and any ETag or
Last-Modified the host sent. That alone measures, per host, how often a page
comes back byte-identical ("repeats") and whether the host offers
validators; tools/fetch_stats.py --conditional ranks the hosts where skipping
would pay. Only for the hosts in config/conditional-hosts.txt is the body
kept too, and the next request for the URL sent with If-None-Match /
If-Modified-Since: a 304 is answered from the kept body, which is archived
and parsed exactly as a 200 would be. Never fails a request.
"""

import hashlib
import os
import sqlite3
import threading
import time
import zlib

ENV = "PM_HTTP_VALIDATORS"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOSTS_FILE = os.path.join(ROOT, "config", "conditional-hosts.txt")
MAX_BODY = 20 * 1024 * 1024       # bodies kept for a 304 up to this size
KEEP_DAYS = 60

_lock = threading.Lock()
_open = {}


def enabled_hosts(path=HOSTS_FILE):
    out = set()
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.split("#", 1)[0].strip().lower()
                if line:
                    out.add(line)
    except OSError:
        pass
    return out


class Validators:
    def __init__(self, path, hosts=None):
        self.path = path
        self.hosts = enabled_hosts() if hosts is None else set(hosts)
        folder = os.path.dirname(path)
        if folder:
            os.makedirs(folder, exist_ok=True)
        self.conn = sqlite3.connect(path, timeout=30, check_same_thread=False)
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute(
            "CREATE TABLE IF NOT EXISTS v (url TEXT PRIMARY KEY, host TEXT, etag TEXT, "
            "last_modified TEXT, sha1 TEXT, size INTEGER, body BLOB, at REAL)")
        self.conn.commit()
        self.guard = threading.Lock()

    def conditional(self, host):
        return host.lower() in self.hosts

    def lookup(self, url):
        with self.guard:
            return self.conn.execute(
                "SELECT etag, last_modified, sha1, body FROM v WHERE url=?", (url,)).fetchone()

    def request_headers(self, url, host):
        """({header: value}, kept body) for a conditional request, or (None, None)."""
        if not self.conditional(host):
            return None, None
        row = self.lookup(url)
        if not row or row[3] is None or not (row[0] or row[1]):
            return None, None
        headers = {}
        if row[0]:
            headers["If-None-Match"] = row[0]
        if row[1]:
            headers["If-Modified-Since"] = row[1]
        try:
            return headers, zlib.decompress(row[3])
        except zlib.error:
            return None, None

    def record(self, url, host, headers, body):
        """Store what came back; True when it is byte-identical to last time."""
        if body is None:
            return False
        data = body if isinstance(body, bytes) else str(body).encode("utf-8", "replace")
        digest = hashlib.sha1(data).hexdigest()
        h = {k.lower(): v for k, v in (headers or {}).items()}
        keep = (zlib.compress(data, 6) if self.conditional(host) and len(data) <= MAX_BODY
                and (h.get("etag") or h.get("last-modified")) else None)
        with self.guard:
            prev = self.conn.execute("SELECT sha1 FROM v WHERE url=?", (url,)).fetchone()
            self.conn.execute(
                "INSERT OR REPLACE INTO v VALUES (?,?,?,?,?,?,?,?)",
                (url, host, h.get("etag"), h.get("last-modified"), digest, len(data), keep,
                 time.time()))
            self.conn.commit()
        return bool(prev and prev[0] == digest)

    def prune(self, days=KEEP_DAYS):
        with self.guard:
            self.conn.execute("DELETE FROM v WHERE at < ?", (time.time() - days * 86400,))
            self.conn.commit()


def get(env=None):
    """The process's Validators, or None when PM_HTTP_VALIDATORS is unset or
    the file cannot be opened."""
    path = (os.environ if env is None else env).get(ENV)
    if not path:
        return None
    with _lock:
        if path in _open:
            return _open[path]
        try:
            v = Validators(path)
            if hash(path) % 50 == int(time.time()) % 50:      # now and then
                v.prune()
        except (sqlite3.Error, OSError):
            v = None
        _open[path] = v
        return v
