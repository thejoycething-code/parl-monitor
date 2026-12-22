"""The store is a build ARTIFACT, not source: fetch and publish it.

    python3 tools/db_state.py --pull     # before work
    python3 tools/db_state.py --push     # after work (refuses if a table emptied; --accept-loss overrides)
    python3 tools/db_state.py --check    # compare table counts with the last publish, publish nothing

Why. data/parl-monitor.db was tracked in git so workflow state was durable
and versioned. It worked until the file reached 88MB against GitHub's 100MB
HARD push limit, growing ~15MB per build sprint (73 -> 88MB over three days
in August 2026) -- one more sprint would have stopped all six workflows at
once. The db is derived state that can be rebuilt, so it now lives as a
GitHub Release asset: no LFS bandwidth, a 2GB ceiling, and zero git history
growth (Christopher's decision, 2026-08-24).

Provenance is NOT lost. Every push writes data/parl-monitor.db.json -- size,
sha256, timestamp, and the run that produced it -- and THAT is committed. The
repo still records exactly which store produced which edition; it just does
not carry the bytes. A pull verifies the sha256 and refuses a mismatch, so a
truncated download can never be mistaken for the store.

Compressed since 11 October 2026. The store passed 1.7GB (from 1.0GB two
days earlier) against GitHub's 2 GiB limit PER RELEASE ASSET, so a push now
publishes it gzipped as parl-monitor.db.gz (stdlib gzip, level 4: a
quarter of the size, about 15 seconds at 1.76GB on Apple silicon). The sidecar still records
the UNCOMPRESSED sha256 and size, which is what a pull verifies after
decompressing, plus gz_sha256 and gz_bytes for the asset itself. A pull
takes the form the sidecar names and falls back to the other: the legacy
raw parl-monitor.db asset is read while it exists, and a compressed push
deletes it only once its own upload is verified against GitHub's digest.
Size warnings follow the real limit, the COMPRESSED asset (12 October 2026,
docs/store-split-plan.md, approved by Chris): past 0.75 GB every push (and
the daily health summary) warns "plan the split", past 1.0 GiB "split now",
and past 2 GiB a push refuses.

Vacuumed before every publish since 12 October 2026 (vacuum_store): a
VACUUM INTO a temporary file beside the store, checked and swapped in, so the
published bytes carry no empty space inside pages (12% of the store on that
day). It is bounded (VACUUM_MAX_S; aborted, the store publishes as it was)
and skipped with a warning when the disk lacks room for the copy, so it can
never be the reason a run fails. DB_STATE_NO_VACUUM=1 skips it.

Published as shards since the switch (11 November 2026, built switched off;
docs/store-split-plan.md): see "The shard form" below. With DB_STATE_SHARDS=1,
or once the sidecar is in that form, a push uploads only the country shards
whose bytes changed, and a pull rebuilds the store from them.

Auth. On Actions, `gh` is present and GITHUB_TOKEN authenticates it. Locally
`gh` is usually absent, so the REST API is used with `github_token` from
config/secrets.yaml -- a PAT with contents:write on this repo. Without one a
pull cannot reach a private repo's assets, and the tool says so plainly
rather than leaving a stale store in place.
"""

from __future__ import annotations

import datetime
import gzip
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data", "parl-monitor.db")
SIDECAR = DB + ".json"
REPO = "thejoycething-code/parl-monitor"
TAG = "db-state"          # one rolling release, not one per run
ASSET = "parl-monitor.db"   # the legacy, uncompressed asset (read during the switch)
PREV = ASSET + ".prev"    # the copy kept aside while a new one uploads
GZ_ASSET = ASSET + ".gz"  # what a push publishes since 11 October 2026
GZ_PREV = GZ_ASSET + ".prev"
# The shard form (tools/store_shards.py; docs/store-split-plan.md): one
# manifest asset names the shard assets that make up the current store.
MANIFEST_ASSET = "parl-monitor.manifest.json"
MANIFEST_PREV = MANIFEST_ASSET + ".prev"
SHARD_PREFIX = "store-"           # store-<shard>-<gz sha>.db.gz, named by content
STORE_ASSETS = (MANIFEST_ASSET, GZ_ASSET, ASSET)
API = "https://api.github.com"

# Level 4, measured on the laptop (11 October 2026). The real store of 9
# October (963MB): level 1 gives 3.6x in 6s, level 4 4.0x in 8s, level 6
# 4.3x in 17s. A generated 1.9GB store of high-entropy text (the worst
# case): level 1 2.5x in 14s, level 4 2.85x in 24s, level 6 2.9x in 103s.
# Level 4 keeps nearly all of level 6's saving at a quarter of its worst
# case; decompressing is about 2s a GB at any level.
GZ_LEVEL = 4
ASSET_LIMIT = 2 * 1024 ** 3          # GitHub's ceiling for one release asset
# Both on the COMPRESSED asset, the thing GitHub limits (12 October 2026,
# docs/store-split-plan.md section 2, approved by Chris; until then a 1.6 GB
# UNCOMPRESSED warning fired on every push and so warned about nothing).
GZ_PLAN_BYTES = 750_000_000          # build the split code (Stage 2)
GZ_WARN_BYTES = 1024 ** 3            # 1.0 GiB, the trigger: split now (Stage 3)
CHUNK = 1 << 20
# Pulling (18 October 2026). GitHub serves a release asset at about 160 KB/s
# PER CONNECTION to the Mini (measured: a second connection got 120 KB/s
# while the first held 166), so the 440 MB store took 45 minutes as one
# stream. A pull now (1) downloads nothing when the working store already is
# the published one -- the Mini's usual case, since it publishes most stores
# itself -- and (2) otherwise fetches the asset in PULL_PARTS byte ranges at
# once, each resumed where it stopped, and falls back to the single stream.
# DB_STATE_FORCE_PULL=1 downloads regardless; DB_STATE_PARTS sets the count.
PULL_PARTS = 8
PART_ATTEMPTS = 4
PART_TIMEOUT = 120
# The laptop's pull from the Mini (18 October 2026, Christopher: "let's do
# this where possible and simple to do"). The Mini publishes most stores and
# keeps the working copy, so on the home network the laptop takes it from
# there with rsync over SSH: only the changed parts move, against a clone of
# the laptop's own copy, and nothing goes through GitHub. Used when
# DB_STATE_MIRROR names an rsync source (host:path), or by default when
# ~/.ssh/config defines `Host mini` and this is neither GitHub Actions nor
# the Mini itself. The copy must hash to the sidecar's sha -- the Mini's
# store mid-job does not -- or the pull goes to GitHub as before.
MIRROR_HOST = "mini"
MIRROR_PATH = "runner/parl-monitor/data/parl-monitor.db"     # relative to the Mini's home
MIRROR_TIMEOUT = 15 * 60


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(CHUNK), b""):
            h.update(chunk)
    return h.hexdigest()


class _CountingWriter:
    """A file wrapper that hashes and counts what passes through it, so the
    compressed asset's sha and size come out of the same single pass."""

    def __init__(self, handle):
        self.handle, self.hash, self.bytes = handle, hashlib.sha256(), 0

    def write(self, data):
        self.hash.update(data)
        self.bytes += len(data)
        return self.handle.write(data)

    def flush(self):
        self.handle.flush()


def compress(src, dest, level=GZ_LEVEL):
    """gzip src into dest, streaming. -> (sha256, bytes) of the UNCOMPRESSED
    input and (gz_sha256, gz_bytes) of the output, all from one read."""
    raw, size = hashlib.sha256(), 0
    with open(src, "rb") as fin, open(dest, "wb") as fout:
        out = _CountingWriter(fout)
        # filename="" and mtime=0: the same store always compresses to the
        # same bytes, so its gz_sha256 means one thing.
        with gzip.GzipFile(filename="", mode="wb", fileobj=out,
                           compresslevel=level, mtime=0) as gz:
            for chunk in iter(lambda: fin.read(CHUNK), b""):
                raw.update(chunk)
                size += len(chunk)
                gz.write(chunk)
    return raw.hexdigest(), size, out.hash.hexdigest(), out.bytes


def decompress(src, dest):
    """gunzip src into dest, streaming. -> sha256 of what was written.
    Raises OSError/EOFError on a corrupt or truncated file."""
    h = hashlib.sha256()
    with gzip.open(src, "rb") as gz, open(dest, "wb") as fout:
        for chunk in iter(lambda: gz.read(CHUNK), b""):
            h.update(chunk)
            fout.write(chunk)
    return h.hexdigest()


def gunzip_sha(src):
    """sha256 of src's decompressed bytes, written nowhere."""
    h = hashlib.sha256()
    with gzip.open(src, "rb") as gz:
        for chunk in iter(lambda: gz.read(CHUNK), b""):
            h.update(chunk)
    return h.hexdigest()


def size_warnings(size, gz_size=None):
    """Lines to print when the COMPRESSED asset nears the per-asset limit. The
    split (several assets, docs/store-split-plan.md) is the next step; these
    raise it while there is time. `size` (uncompressed) is only reported."""
    out = []
    if gz_size and gz_size >= GZ_WARN_BYTES:
        out.append("STORE SIZE: the compressed asset is {0:.2f} GB (the trigger is {1:.2f} GB, "
                   "1.0 GiB; GitHub's limit is {2:.2f} GB). Split the store now "
                   "(docs/store-split-plan.md, Stage 3).".format(
                       gz_size / 1e9, GZ_WARN_BYTES / 1e9, ASSET_LIMIT / 1e9))
    elif gz_size and gz_size >= GZ_PLAN_BYTES:
        out.append("STORE SIZE: the compressed asset is {0:.2f} GB (warning at {1:.2f} GB; "
                   "the split trigger is {2:.2f} GB). Plan the split: build Stage 2 of "
                   "docs/store-split-plan.md.".format(
                       gz_size / 1e9, GZ_PLAN_BYTES / 1e9, GZ_WARN_BYTES / 1e9))
    return out


def warn(line, log=print):
    """A warning that also shows as an annotation on a GitHub run's summary."""
    log(("::warning::" if os.environ.get("GITHUB_ACTIONS") == "true" else "  [warn] ") + line)


def token():
    for var in ("GH_TOKEN", "GITHUB_TOKEN"):
        if os.environ.get(var):
            return os.environ[var]
    path = os.path.join(ROOT, "config", "secrets.yaml")
    if os.path.exists(path):
        import yaml
        with open(path, encoding="utf-8") as handle:
            return (yaml.safe_load(handle) or {}).get("github_token")
    return None


def have_gh():
    return shutil.which("gh") is not None


_GH_TOKEN = []


def gh_token():
    """The gh CLI's own token, for a download where no token was configured
    (20 December 2026). The repository is private, so its assets' public
    download URLs answer 404 without one; the Mini, signed in to gh but with
    no GH_TOKEN, tried that for every shard and fell back to one stream. The
    token goes only to api.github.com (asset_location). Asked once a run."""
    if not _GH_TOKEN:
        tok = None
        if have_gh():
            try:
                out = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True,
                                     timeout=20)
                tok = out.stdout.strip() if out.returncode == 0 else None
            except (OSError, subprocess.SubprocessError):
                tok = None
        _GH_TOKEN.append(tok or None)
    return _GH_TOKEN[0]


def _request(path, tok, data=None, headers=None, method=None):
    req = urllib.request.Request(
        path if path.startswith("http") else API + path, data=data,
        method=method)
    req.add_header("Authorization", "Bearer " + tok)
    req.add_header("Accept", "application/vnd.github+json")
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    return req


def _api(path, tok, data=None, headers=None, method=None):
    # `data` may be an open file: with a Content-Length header urllib sends
    # it in blocks, so a store never has to fit in memory to be uploaded.
    with urllib.request.urlopen(_request(path, tok, data, headers, method),
                                timeout=600) as resp:
        return resp.read()


def _api_download(url, tok, dest):
    """Stream a release asset to dest (the token path; gh streams its own)."""
    req = _request(url, tok, headers={"Accept": "application/octet-stream"})
    with urllib.request.urlopen(req, timeout=600) as resp, open(dest, "wb") as out:
        shutil.copyfileobj(resp, out, CHUNK)


def release(tok):
    """The rolling release, created on first use."""
    try:
        return json.loads(_api("/repos/{0}/releases/tags/{1}".format(REPO, TAG),
                               tok))
    except urllib.error.HTTPError as exc:
        if exc.code != 404:
            raise
    body = json.dumps({
        "tag_name": TAG, "name": "Store state",
        "body": ("The parl-monitor SQLite store, published by the weekly "
                 "workflows. Derived state, not source: see "
                 "tools/db_state.py."),
        "prerelease": True}).encode()
    return json.loads(_api("/repos/{0}/releases".format(REPO), tok, data=body,
                           method="POST"))


def _no_asset_yet():
    """No release asset. Fine on the FIRST run, fatal afterwards.

    A working copy means we are bootstrapping: the run proceeds and its
    push publishes the first asset. NO working copy means the store was
    untracked before an asset existed, and continuing would build an empty
    store and publish it over nothing -- so fail loudly instead.
    """
    if os.path.exists(DB):
        print("no published store yet -- bootstrapping from the working copy "
              "({0:.1f} MB); this run's push publishes the first asset."
              .format(os.path.getsize(DB) / 1e6))
        return 0
    print("FATAL: no release asset AND no working copy at {0}.\n"
          "  The store was untracked before an asset was published. Do NOT "
          "let a run continue from here: it would build an empty store and "
          "publish it. Restore the store from git history "
          "(git show <commit>:data/parl-monitor.db > data/parl-monitor.db) "
          "and push it once.".format(DB))
    return 1


# Where a pull records WHICH published store it took. Untracked and
# local: it describes this working copy, not the repo.
PULLED = os.path.join(os.path.dirname(SIDECAR), ".store-pulled")


def published_sha():
    """The sha the REPO currently says is published, from origin/main.

    The committed sidecar is the pointer of record, so origin's copy of
    it answers "has anyone published since I pulled?" for the cost of a
    fetch -- no 131MB download. Returns None if git cannot answer, and
    the caller then warns rather than blocks: a guard that fails closed
    on a network blip would stop every workflow.
    """
    try:
        subprocess.run(["git", "fetch", "--quiet", "origin", "main"],
                       cwd=ROOT, capture_output=True, timeout=120)
        out = subprocess.run(
            ["git", "show", "origin/main:data/parl-monitor.db.json"],
            cwd=ROOT, capture_output=True, text=True, timeout=60)
        if out.returncode:
            return None
        return (json.loads(out.stdout) or {}).get("sha256")
    except Exception:
        return None


def install_merge_driver():
    """Bind tools/merge_sidecar.py to the sidecar in THIS clone.

    .gitattributes (versioned) says the sidecar uses the db-sidecar merge
    driver; git only honours that if the driver is defined in local
    config, which is not versioned. Every workflow and every laptop runs
    --pull before touching the store, so this is where the definition
    lands -- idempotently, and never as a reason to fail a pull.
    """
    try:
        subprocess.run(["git", "config", "--local", "merge.db-sidecar.name",
                        "release-asset decides which sidecar is current"],
                       cwd=ROOT, capture_output=True, timeout=30)
        subprocess.run(["git", "config", "--local", "merge.db-sidecar.driver",
                        "python3 tools/merge_sidecar.py %O %A %B"],
                       cwd=ROOT, capture_output=True, timeout=30)
    except Exception as exc:
        print("  [warn] could not install the sidecar merge driver: {0}".format(exc))


def prefers_gz(sidecar=None):
    """Which form the last publish wrote, from the pointer of record.

    A sidecar with gz_sha256 was written by a compressed push; one without
    was written by a raw push (before 11 October 2026, or by a run still on
    the old code during the switch), so its raw asset is the one it names.
    No sidecar at all: the current form.
    """
    try:
        with open(sidecar or SIDECAR, encoding="utf-8") as handle:
            side = json.load(handle) or {}
    except (OSError, ValueError):
        return True
    return bool(side.get("gz_sha256")) or not side.get("sha256")


def plan_pull(names, prefer_gz=True):
    """-> (asset to download, name to restore it to) from the release's asset
    names. The preferred form first, the other as the fallback; failing both,
    a .prev copy a push left aside part-way (2026-09-09), which the caller
    renames back. (None, None) when the release holds no store at all."""
    order = (GZ_ASSET, ASSET) if prefer_gz else (ASSET, GZ_ASSET)
    for name in order:
        if name in names:
            return name, None
    for name in order:
        if name + ".prev" in names:
            return name + ".prev", name
    return None, None


# A .prev younger than this may belong to a push still uploading (the 1.8 GB
# raw store took up to 15 minutes from the Mini), so a pull leaves it alone.
PREV_FRESH_SECONDS = 30 * 60


def asset_age(asset, now=None):
    """Seconds since the asset was last changed (GitHub's updated_at, which a
    rename moves on), or None if it says nothing."""
    stamp = asset.get("updated_at") or asset.get("created_at")
    if not stamp:
        return None
    try:
        when = datetime.datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ").replace(
            tzinfo=datetime.timezone.utc)
    except ValueError:
        return None
    now = now or datetime.datetime.now(datetime.timezone.utc)
    return (now - when).total_seconds()


def already_current(db=None, sidecar=None, pulled=None, log=print):
    """True when the working store IS the store the sidecar names, so a pull
    has nothing to fetch. The record of what this copy holds (the last line
    of .store-pulled) must name it AND the bytes must hash to it: a job that
    changed the store and failed to publish leaves a store that hashes to
    something else, and that one is replaced as before."""
    db, sidecar, pulled = db or DB, sidecar or SIDECAR, pulled or PULLED
    if os.environ.get("DB_STATE_FORCE_PULL") or not os.path.exists(db):
        return False
    try:
        with open(sidecar, encoding="utf-8") as handle:
            side = json.load(handle) or {}
        with open(pulled, encoding="utf-8") as handle:
            held = [ln.strip() for ln in handle if ln.strip()]
    except (OSError, ValueError):
        return False
    want = side.get("sha256")
    if not want or not held or held[-1] != want:
        return False
    started = time.time()
    # The shard form names the store by its manifest id, which no file
    # hashes to: what this copy's bytes hash to is in .store-local.json.
    local = read_local(db).get(want) or want
    if sha256(db) != local:
        log("  the working store does not hash to its record: pulling the published one")
        return False
    # A publish of unchanged shards has the same store id but a new manifest
    # (its own time), which is the live asset's digest: record it, store id
    # last, or this copy's next push reads it as someone else's publish.
    manifest = side.get("manifest_sha256")
    if manifest and manifest not in held:
        with open(pulled, "a", encoding="utf-8") as handle:
            handle.write(manifest + "\n" + want + "\n")
    log("store already current (sha {0}, checked in {1:.0f}s): nothing to download."
        .format(want[:12], time.time() - started))
    return True


def split_ranges(size, parts):
    """[(first, last)] inclusive byte ranges covering size bytes in `parts`
    near-equal pieces (fewer when the file is small)."""
    if size <= 0:
        return []
    parts = max(1, min(parts, size // CHUNK or 1))
    step = -(-size // parts)
    return [(start, min(start + step, size) - 1) for start in range(0, size, step)]


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def asset_location(asset, tok=None):
    """Where the asset's bytes are served now. With a token the API URL is
    asked for its redirect and the signed location returned, so the token
    never travels to the storage host (it refuses a second credential);
    without one, the public download URL. Asked afresh for every attempt:
    the signed location expires."""
    if not tok:
        return asset["browser_download_url"]
    opener = urllib.request.build_opener(_NoRedirect)
    req = _request(asset["url"], tok, headers={"Accept": "application/octet-stream"})
    try:
        with opener.open(req, timeout=60) as resp:     # served directly: no redirect
            return resp.geturl()
    except urllib.error.HTTPError as exc:
        if exc.code in (301, 302, 303, 307, 308) and exc.headers.get("Location"):
            return exc.headers["Location"]
        raise


def _fetch_range(locate, dest, first, last, done, attempts=PART_ATTEMPTS, timeout=PART_TIMEOUT):
    """Write bytes first..last of the asset into dest at the same offsets,
    resuming from where a dropped attempt stopped. done[0] counts bytes."""
    pos = first
    error = None
    for attempt in range(attempts):
        if pos > last:
            return
        try:
            req = urllib.request.Request(locate())
            req.add_header("Range", "bytes={0}-{1}".format(pos, last))
            with urllib.request.urlopen(req, timeout=timeout) as resp, \
                    open(dest, "r+b") as out:
                if resp.status != 206:
                    raise IOError("range not honoured (HTTP {0})".format(resp.status))
                out.seek(pos)
                while pos <= last:
                    block = resp.read(min(CHUNK, last - pos + 1))
                    if not block:
                        break
                    out.write(block)
                    pos += len(block)
                    done[0] += len(block)
        except Exception as exc:                      # noqa: BLE001 -- retried, then raised
            error = exc
            time.sleep(min(2 ** attempt, 10))
    if pos <= last:
        raise IOError("bytes {0}-{1}: {2}".format(pos, last, error))


def parallel_download(locate, size, dest, parts=None, log=print, every=60):
    """Fetch an asset of `size` bytes into dest in parallel byte ranges.
    Returns True when every byte arrived; the caller verifies the sha."""
    import concurrent.futures
    parts = parts or int(os.environ.get("DB_STATE_PARTS") or PULL_PARTS)
    ranges = split_ranges(size, parts)
    with open(dest, "wb") as out:
        out.truncate(size)
    counters = [[0] for _ in ranges]
    started = time.time()
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(ranges)) as pool:
        futures = [pool.submit(_fetch_range, locate, dest, a, b, c)
                   for (a, b), c in zip(ranges, counters)]
        while True:
            _finished, pending = concurrent.futures.wait(futures, timeout=every)
            if not pending:
                break
            log("  {0:.0f} of {1:.0f} MB in {2:.0f}s".format(
                sum(c[0] for c in counters) / 1e6, size / 1e6, time.time() - started))
        for f in futures:
            f.result()                                # raise the first part that failed
    took = max(time.time() - started, 0.001)
    if os.path.getsize(dest) != size:
        raise IOError("downloaded {0} bytes, expected {1}".format(os.path.getsize(dest), size))
    log("  downloaded {0:.0f} MB in {1:.0f}s over {2} connections ({3:.1f} MB/s)".format(
        size / 1e6, took, len(ranges), size / 1e6 / took))
    return True


def mirror_source(environ=None, ssh_config=None, runner_home=None):
    """The rsync source to try before GitHub, or None."""
    environ = os.environ if environ is None else environ
    if environ.get("DB_STATE_MIRROR"):
        return None if environ["DB_STATE_MIRROR"] == "off" else environ["DB_STATE_MIRROR"]
    if environ.get("GITHUB_ACTIONS"):
        return None
    runner_home = runner_home or os.path.expanduser("~")
    if os.path.exists(os.path.join(runner_home, MIRROR_PATH)):
        return None                                   # this is the Mini: it IS the mirror
    ssh_config = ssh_config or os.path.expanduser("~/.ssh/config")
    try:
        with open(ssh_config, encoding="utf-8") as handle:
            hosts = {w for ln in handle if ln.strip().lower().startswith("host ")
                     for w in ln.split()[1:]}
    except OSError:
        return None
    return "{0}:{1}".format(MIRROR_HOST, MIRROR_PATH) if MIRROR_HOST in hosts else None


def pull_from_mirror(source, db=None, sidecar=None, pulled=None, log=print, run=None):
    """Copy the store from `source` (host:path) over SSH, sending only what
    changed, then install it only if it hashes to the sidecar's sha.
    True when installed; False sends the pull on to GitHub."""
    db, sidecar, pulled = db or DB, sidecar or SIDECAR, pulled or PULLED
    run = run or subprocess.run
    try:
        with open(sidecar, encoding="utf-8") as handle:
            side = json.load(handle) or {}
    except (OSError, ValueError):
        side = {}
    # Shard form: the sidecar's sha256 is the manifest id; the bytes the
    # publisher held hash to store_sha, and the Mini, which publishes, holds them.
    want = side.get("store_sha") if side.get("shards") else side.get("sha256")
    if not want:
        return False
    got_path = db + ".download"
    started = time.time()
    try:
        if os.path.exists(db):                        # the base rsync compares against
            run(["cp", "-c", db, got_path], check=True, capture_output=True, timeout=600)
        out = run(["rsync", "-t", "-e", "ssh -o BatchMode=yes -o ConnectTimeout=5",
                   source, got_path], capture_output=True, text=True, timeout=MIRROR_TIMEOUT)
    except Exception as exc:                          # noqa: BLE001 -- GitHub remains
        log("  mirror {0} not used: {1}".format(source, str(exc)[:200]))
        return False
    if out.returncode:
        log("  mirror {0} not reachable ({1}); pulling from GitHub".format(
            source, (out.stderr or "").strip().splitlines()[-1:] or out.returncode))
        return False
    got = sha256(got_path)
    if got != want:
        log("  mirror {0} holds {1}, not the published {2} (a job may be running there); "
            "pulling from GitHub".format(source, got[:12], want[:12]))
        os.remove(got_path)
        return False
    log("  copied from {0} in {1:.0f}s".format(source, time.time() - started))
    if side.get("shards"):
        # The manifest's sha too: it is the live asset's digest, which the
        # next push's live-asset check must find among the held shas.
        return install_rebuilt(got_path, side["sha256"], got, db=db, pulled=pulled, log=log,
                               also_held=tuple(x for x in (side.get("manifest_sha256"),) if x)) == 0
    return install_download(got_path, db=db, sidecar=sidecar, pulled=pulled, log=log,
                            got_sha=got) == 0


def pull():
    install_merge_driver()
    if already_current():
        return 0
    source = mirror_source()
    if source and pull_from_mirror(source):
        return 0
    tok = token()
    side = read_sidecar()
    if side.get("shards"):
        return pull_shards(side, tok)
    # The download lands BESIDE the working store and replaces it only once
    # verified. 14 Sept 2026: a refused download had already overwritten the
    # working copy, and with it a live re-score that then had to be paid for
    # again. "Nothing was overwritten except the download itself" was the
    # working store.
    got_path = DB + ".download"
    if have_gh():
        # The REST tag endpoint lists the assets, so the form to fetch is
        # chosen before anything downloads.
        out = subprocess.run(["gh", "api", "/repos/{0}/releases/tags/{1}".format(REPO, TAG)],
                             capture_output=True, text=True)
        if out.returncode:
            err = (out.stderr or "").strip()
            if "not found" in err.lower() or "404" in err:
                return _no_asset_yet()
            print("gh could not read the release: {0}".format(err))
            return 1
        try:
            assets = {a["name"]: a for a in json.loads(out.stdout).get("assets") or []}
        except ValueError:
            print("gh could not read the release: not JSON")
            return 1
    elif tok:
        assets = {a["name"]: a for a in release(tok).get("assets") or []}
    else:
        print("CANNOT PULL: no gh and no github_token in config/secrets.yaml.\n"
              "  A private repo's release assets need auth. Add a PAT with\n"
              "  contents:write as `github_token:` in config/secrets.yaml, or\n"
              "  install gh. The working copy is left untouched -- it may be "
              "STALE.")
        return 1

    name, restore = plan_pull(assets, prefers_gz())
    if name is None:
        if have_gh():
            print("gh download failed: no store asset ({0} or {1}) on the release".format(
                GZ_ASSET, ASSET))
            return 1
        return _no_asset_yet()
    if restore:
        # A push that failed between renaming the old asset aside and
        # uploading the new one leaves only PREV. Recover from it rather
        # than failing every workflow: this is exactly the state that
        # broke the day-sweep run on 2026-09-09.
        #
        # But a push IN PROGRESS looks the same. On 9, 10 and 11 October 2026
        # a GitHub run's pull renamed .prev back while the Mini was uploading
        # (Member profiles 14:21Z on 10 Oct, Dominican Republic weekly 17:33Z
        # on 11 Oct): the Mini's upload failed with a 404 and read the store
        # the pull had put back as "ANOTHER PUBLISH LANDED". So a fresh .prev
        # is downloaded READ-ONLY and left where it is; only an old one is
        # taken for a failed push and renamed back.
        age = asset_age(assets.get(name) or {})
        if age is None or age < PREV_FRESH_SECONDS:
            print("  [warn] no {0} on the release, but {1} is there and was set aside {2}: "
                  "a push may be uploading now. Taking it read-only, NOT renaming it back."
                  .format(restore, name, "{0:.0f} min ago".format(age / 60) if age is not None
                          else "at an unknown time"))
            restore = None
        else:
            print("  [warn] no {0} on the release, but {1} is there ({2:.0f} min old): a push "
                  "failed part-way. Recovering from it.".format(restore, name, age / 60))
    elif name == ASSET and GZ_ASSET not in assets:
        print("  no {0} on the release yet: taking the uncompressed {1}".format(GZ_ASSET, ASSET))

    compressed = name.startswith(GZ_ASSET)
    dest = got_path + ".gz" if compressed else got_path
    asset = assets.get(name) or {}
    fetched = False
    if asset.get("size") and (asset.get("url") or asset.get("browser_download_url")):
        try:
            fetched = parallel_download(lambda: asset_location(asset, tok), asset["size"], dest)
        except Exception as exc:                      # noqa: BLE001 -- the single stream remains
            print("  parallel download failed ({0}); falling back to one stream".format(
                str(exc)[:200]))
    if fetched:
        if restore and not _rename_asset(name, restore):
            print("  could not rename {0} back to {1}".format(name, restore))
            return 1
        if restore:
            print("  recovered: {0} is published again. The sidecar in the repo "
                  "may name a store that was never uploaded -- check it.".format(restore))
    elif have_gh():
        out = subprocess.run(
            ["gh", "release", "download", TAG, "--repo", REPO,
             "--pattern", name, "--output", dest, "--clobber"],
            capture_output=True, text=True)
        if out.returncode:
            print("gh download of {0} failed: {1}".format(name, out.stderr.strip()))
            return 1
        if restore:
            if _rename_asset(name, restore):
                print("  recovered: {0} is published again. The sidecar in the repo "
                      "may name a store that was never uploaded -- check it.".format(restore))
            else:
                print("  could not rename {0} back to {1}".format(name, restore))
                return 1
    else:
        _api_download(assets[name]["url"], tok, dest)

    if compressed:
        return install_compressed(dest, got_path)
    return install_download(got_path)


def disk_free_line(path):
    """What is left beside the store once it is in, for the run's log
    (24 October 2026: mx-weekly GitHub half ran out of disk, and the log
    did not say how close the store pull had come)."""
    try:
        usage = shutil.disk_usage(os.path.dirname(os.path.abspath(path)))
    except OSError:
        return "disk: unknown"
    return "disk: {0:.1f} GB free of {1:.1f} GB".format(usage.free / 1e9, usage.total / 1e9)


def install_compressed(gz_path, got_path, db=None, sidecar=None, pulled=None, log=print):
    """Decompress a downloaded .gz beside the working store, then verify and
    install it as install_download does. A corrupt or truncated file leaves
    the working store untouched."""
    gz_sha = sha256(gz_path)
    try:
        got = decompress(gz_path, got_path)
    except (OSError, EOFError, gzip.BadGzipFile) as exc:
        log("CORRUPT DOWNLOAD: {0} does not decompress ({1}).\n"
            "  The working copy is UNTOUCHED. Re-run; if it persists the release "
            "asset itself is damaged.".format(os.path.basename(gz_path), exc))
        return 1
    os.remove(gz_path)
    return install_download(got_path, db=db, sidecar=sidecar, pulled=pulled, log=log,
                            got_sha=got, also_held=(gz_sha,))


def install_download(got_path, db=None, sidecar=None, pulled=None, log=print,
                     got_sha=None, also_held=()):
    """Verify a downloaded store against the sidecar and, only then, make it the
    working store. A mismatch leaves the working store untouched and the
    download beside it for inspection. `also_held`: other shas this pull
    took (the compressed asset's), recorded first so the live-asset check
    knows the published bytes as ours."""
    db, sidecar, pulled = db or DB, sidecar or SIDECAR, pulled or PULLED
    if os.path.exists(sidecar):
        with open(sidecar, encoding="utf-8") as handle:
            want = json.load(handle)
        got = got_sha or sha256(got_path)
        if want.get("sha256") and want["sha256"] != got:
            log("SHA MISMATCH: sidecar says {0}, downloaded {1}.\n"
                "  Refusing to trust this store. The working copy is UNTOUCHED; the "
                "download is beside it as {2}. Re-run, and if it persists the release "
                "asset and the committed sidecar have diverged.".format(
                    want["sha256"][:12], got[:12], os.path.basename(got_path)))
            return 1
        os.replace(got_path, db)
        with open(pulled, "a", encoding="utf-8") as handle:
            # The store's own sha LAST: check_lineage reads the last line as
            # "this copy".
            for extra in also_held:
                handle.write(extra + "\n")
            handle.write(got + "\n")
        log("store pulled and verified ({0:.1f} MB, sha {1}).".format(
            os.path.getsize(db) / 1e6, got[:12]))
        log("  " + disk_free_line(db))
    else:
        os.replace(got_path, db)
        log("store pulled ({0:.1f} MB); no sidecar to verify against yet."
            .format(os.path.getsize(db) / 1e6))
    return 0


def table_counts(path=None):
    """{table: rows} for every table in the store, not only db.TABLES: the
    campaign-alignment and Looker tables live here too and are as easy to lose.
    Views count too: an interned vote table (src/vote_intern.py) is a view
    under its old name, and its rows must not look lost."""
    import sqlite3
    conn = sqlite3.connect("file:{0}?mode=ro".format(path or DB), uri=True)
    try:
        names = [r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type IN ('table', 'view') "
            "AND name NOT LIKE 'sqlite_%'")]
        import store_shards
        return {n: store_shards._count(conn, n) for n in names}
    finally:
        conn.close()


SHRINK_FLOOR = 20          # below this many rows a halving is noise, not a signal


def compare_counts(before, now):
    """(lost, shrunk) between two {table: rows} maps.

    lost: a table that had rows and now has none, or is gone. shrunk: a table
    of SHRINK_FLOOR rows or more that lost over half. New tables are nobody's
    business here. WHY: the store rebuilt on 2026-09-09 after a corruption came
    back with pq_link at 0 rows against 5,117 written questions, and the only
    thing that noticed was a display test, a day later, after the page shipped.
    A table at zero is the tell of a rebuild that missed something.
    """
    lost, shrunk = [], []
    for table, was in sorted((before or {}).items()):
        if not was:
            continue
        got = (now or {}).get(table, 0)
        if got == 0:
            lost.append((table, was))
        elif was >= SHRINK_FLOOR and got < was * 0.5:
            shrunk.append((table, was, got))
    return lost, shrunk


def check_counts(accept_loss=False, log=print):
    """Refuse to publish a store that emptied a table the last publish had rows
    in, unless the caller says --accept-loss and so takes responsibility."""
    try:
        with open(SIDECAR, encoding="utf-8") as handle:
            before = json.load(handle).get("tables")
    except (OSError, ValueError):
        before = None
    now = table_counts()
    if not before:
        log("  no table counts in the sidecar yet; recording {0} tables".format(len(now)))
        return True, now
    lost, shrunk = compare_counts(before, now)
    for table, was, got in shrunk:
        log("  [warn] {0}: {1} rows at the last publish, {2} now".format(table, was, got))
    if lost:
        log("TABLES EMPTIED SINCE THE LAST PUBLISH:")
        for table, was in lost:
            log("  {0}: had {1} rows, now none".format(table, was))
        if not accept_loss:
            log("Refusing to publish. If this is deliberate (a table retired or "
                "rebuilt from scratch), run again with --accept-loss.")
            return False, now
        log("  --accept-loss given: publishing anyway.")
    else:
        log("  table counts: {0} tables, none emptied since the last publish".format(len(now)))
    return True, now


def held_shas():
    """Every sha this working copy has held, pulled or published."""
    if not os.path.exists(PULLED):
        return []
    return [ln.strip() for ln in open(PULLED, encoding="utf-8") if ln.strip()]


def _release_assets():
    """[{name, digest}] on the release, or None if it cannot be read."""
    out = subprocess.run(["gh", "api", "/repos/{0}/releases/tags/{1}".format(REPO, TAG)],
                         capture_output=True, text=True)
    if out.returncode:
        return None
    try:
        return [{"name": a.get("name"), "digest": (a.get("digest") or "").replace("sha256:", ""),
                 "created_at": a.get("created_at")}
                for a in (json.loads(out.stdout).get("assets") or [])]
    except ValueError:
        return None


def live_store(assets):
    """The store asset a reader would call current: the NEWER of the
    compressed and the raw asset when both are there (by GitHub's created_at,
    which a rename keeps), else whichever exists, the compressed one first.
    Both exist only during the switch: a compressed push deletes the raw
    asset once its upload is verified, and a run still on the old code
    could upload a raw one after it."""
    found = [a for a in assets if a.get("name") in STORE_ASSETS]
    if not found:
        return None
    if len(found) > 1 and all(a.get("created_at") for a in found):
        return max(found, key=lambda a: a["created_at"])
    return sorted(found, key=lambda a: STORE_ASSETS.index(a["name"]))[0]


def live_asset_is_ours(held, assets=None):
    """The release itself, not just the pointer on main, must hold a store we have seen.

    TWO MACHINES, NO SHARED LOCK. The Mac Mini runner (tools/mini_run.sh)
    publishes the store while GitHub's writers still do, and they do not share
    the parl-monitor-state concurrency group. A push uploads the asset FIRST
    and commits the sidecar seconds later, so in that window origin/main's
    pointer still names the old store and check_lineage alone would let a
    second writer overwrite the first one's work. The asset's own digest has
    no such window. A PREV asset means a push is part-way through.
    """
    assets = _release_assets() if assets is None else assets
    if assets is None:
        print("  [warn] could not read the release, so the live asset is "
              "unchecked.")
        return True
    names = {a["name"]: a["digest"] for a in assets}
    for prev in (PREV, GZ_PREV, MANIFEST_PREV):
        if prev in names:
            print("REFUSING TO PUBLISH: {0} is on the release, so another push "
                  "is part-way through (or failed part-way).\n  Fix: python3 "
                  "tools/db_state.py --pull, redo this run's work, push.".format(prev))
            return False
    # The compressed asset's digest is the gz sha, which a pull or push of
    # it records in .store-pulled beside the store's own sha.
    live = (live_store(assets) or {}).get("digest")
    if live and held and live not in held:
        print("THE STORE MOVED UNDER YOU. Refusing to publish.\n"
              "  the release holds {0}, never seen here: another run has "
              "uploaded it and has not committed its sidecar yet.\n"
              "  Fix: python3 tools/db_state.py --pull, redo this run's work "
              "on the current store, then push.".format(live[:12]))
        return False
    return True


def check_lineage():
    """Refuse to publish a store that did not come from the current one.

    ONE WRITER AT A TIME was a rule with nothing enforcing it. On
    2026-09-03 the UPR monthly harvested 1,218 new recommendations,
    published them, and committed its sidecar -- and three hours later a
    hand push from a laptop whose store predated that run overwrote the
    asset and the pointer. Both runs were green. The loss surfaced 24
    hours later only because someone measured how stale each source was.

    The check is cheap: the sidecar on origin/main is the pointer of
    record, so if it has moved since our pull, our store is missing
    whatever moved it. Pull, redo the work on the current store, push.
    """
    if "--force" in sys.argv:
        print("  [--force] publishing over whatever is there. This DISCARDS "
              "any run that published since this store was pulled.")
        return True
    theirs = published_sha()
    if theirs is None:
        print("  [warn] could not read origin/main's sidecar, so this push "
              "is unguarded: if another run published since this store was "
              "pulled, its work is about to be discarded.")
        return live_asset_is_ours(held_shas())
    # EVERY sha this working copy has held, pulled or published -- not
    # just the last one. A push writes the new sha locally but the
    # sidecar reaches origin only when the commit lands, so comparing
    # against the single latest sha refused a perfectly ordinary
    # push-then-push-again. What matters is not whether origin differs,
    # but whether origin holds something WE HAVE NEVER SEEN: that is
    # someone else's work.
    held = held_shas()
    ours = held[-1] if held else None
    if theirs in held:
        return live_asset_is_ours(held)
    if ours is None:
        print("REFUSING TO PUBLISH: this working copy has no record of "
              "pulling a store, so there is no way to tell what it would "
              "overwrite.\n  Run --pull first (or --force if you truly mean "
              "to replace the published store).")
        return False
    print("THE STORE MOVED UNDER YOU. Refusing to publish.\n"
          "  this copy:  {0}\n  published:  {1}  (never seen here)\n"
          "  Another run has published since this copy was pulled, and "
          "publishing now would discard its work -- which is how 1,218 UPR "
          "recommendations were lost on 2026-09-03.\n"
          "  Fix: python3 tools/db_state.py --pull, redo this run's work on "
          "the current store, then push. --force overrides.".format(
              (ours or "?")[:12], (theirs or "?")[:12]))
    return False


def stamp_heartbeat():
    """Record WHICH pipeline is publishing, inside the store itself.

    Westminster's tables carry no captured_at, so no amount of reading
    the store could tell whether the Sunday pull had run in a month.
    Every workflow ends in --push, so stamping here covers all of them
    at once and needs no change to twenty collectors. Written BEFORE the
    sha is taken, so it travels with the bytes it describes.
    """
    source = os.environ.get("GITHUB_WORKFLOW") or "local"
    try:
        # src/db.py is the ONLY place that creates tables (tests pin it),
        # and init_db is idempotent, so this also brings an older store
        # up to the current schema before stamping.
        sys.path.insert(0, ROOT)
        from src import db as _db
        conn = _db.init_db(_db.connect(DB))
        conn.execute("INSERT OR REPLACE INTO source_runs (source, last_run, "
                     "run_id) VALUES (?,?,?)",
                     (source, datetime.date.today().isoformat(),
                      os.environ.get("GITHUB_RUN_ID")))
        conn.commit()
        conn.close()
    except Exception as exc:
        # A heartbeat must never be the reason a run cannot publish.
        print("  [warn] could not stamp the heartbeat: {0}".format(exc))


# VACUUM before every publish (12 October 2026, docs/store-split-plan.md
# Stage 1). Measured on a copy of the 1.48 GB compacted store: 12 to 17 s on
# the laptop. The bound is generous against that and small against the
# job's PUBLISH_S reserve (tools/collector_budget.sh, 1200 s).
VACUUM_MAX_S = 240
VACUUM_SPACE_FACTOR = 1.2            # the copy, plus room to spare
VACUUM_SPACE_MARGIN = 500_000_000    # never fill the disk to the last bytes
VACUUM_CHECK_EVERY = 20000           # SQLite VM steps between looks at the clock
# ONLY WHEN THERE IS SPACE TO WIN BACK (27 November 2026, Chris: "Look for
# efficiency improvements across the entire stack"). The store is 6 GB now,
# and each VACUUM took 40 to 60 s under the writers' lock: 1,112 of them in the
# logs, 6.8 hours, and 1,066 freed under 50 MB (6132.4 MB to 6132.0 MB, every
# social-backfill batch). The pages it would free are counted first; below this
# the store publishes as it is, which changes nothing the shards read.
VACUUM_MIN_FREE = 64_000_000


def _schema(path):
    import sqlite3
    conn = sqlite3.connect("file:{0}?mode=ro".format(path), uri=True)
    try:
        return sorted(conn.execute("SELECT type, name, tbl_name, sql FROM sqlite_master"))
    finally:
        conn.close()


def _free_pages_bytes(path):
    """Bytes a VACUUM could give back (free pages x page size), or None when
    the file cannot be read as a store (the VACUUM then says why)."""
    import sqlite3
    try:
        conn = sqlite3.connect("file:{0}?mode=ro".format(path), uri=True)
        try:
            free = conn.execute("PRAGMA freelist_count").fetchone()[0]
            page = conn.execute("PRAGMA page_size").fetchone()[0]
        finally:
            conn.close()
        return int(free) * int(page)
    except sqlite3.Error:
        return None


def vacuum_store(path=None, log=print, max_s=None, free_bytes=None):
    """Compact the store before it is hashed and published. -> True if the
    store was replaced by its vacuumed copy, False if it was left as it was.

    VACUUM INTO a temporary file beside the store, then os.replace: the store
    is never half-written (a crash leaves only the temporary file, removed by
    the next run), it needs room for ONE copy where an in-place VACUUM wants
    two (a copy and a journal), and nothing about the release (the .prev
    keep-aside, the collision checks) is touched: this runs before the sha is
    taken, so the published sha is the vacuumed store's.

    Bounded: a progress handler aborts it after `max_s` seconds; skipped with
    a warning when the disk is short. Neither ever fails the publish."""
    import sqlite3
    path = path or DB
    max_s = VACUUM_MAX_S if max_s is None else max_s
    if os.environ.get("DB_STATE_NO_VACUUM") == "1":
        log("  vacuum skipped (DB_STATE_NO_VACUUM=1)")
        return False
    tmp = path + ".vacuum"
    if os.path.exists(tmp):
        os.remove(tmp)                       # a crashed run's leftover
    size = os.path.getsize(path)
    reclaim = _free_pages_bytes(path)
    if reclaim is not None and reclaim < VACUUM_MIN_FREE:
        log("  vacuum skipped: {0:.1f} MB to win back of {1:.1f} MB (under {2:.0f} MB)".format(
            reclaim / 1e6, size / 1e6, VACUUM_MIN_FREE / 1e6))
        return False
    free = shutil.disk_usage(os.path.dirname(os.path.abspath(path))).free \
        if free_bytes is None else free_bytes
    want = int(size * VACUUM_SPACE_FACTOR) + VACUUM_SPACE_MARGIN
    if free < want:
        warn("VACUUM skipped: {0:.0f} MB free beside the store, {1:.0f} MB wanted. "
             "Publishing the store unvacuumed.".format(free / 1e6, want / 1e6), log=log)
        return False
    started = time.time()
    deadline = started + max_s
    conn = sqlite3.connect(path)
    conn.set_progress_handler(lambda: 1 if time.time() > deadline else 0, VACUUM_CHECK_EVERY)
    try:
        conn.execute("VACUUM INTO ?", (tmp,))
    except sqlite3.Error as exc:
        conn.close()
        if os.path.exists(tmp):
            os.remove(tmp)
        over = time.time() > deadline
        warn("VACUUM {0} after {1:.0f}s; publishing the store unvacuumed.".format(
            "stopped at the {0}s bound".format(max_s) if over else "failed ({0})".format(exc),
            time.time() - started), log=log)
        return False
    conn.close()
    # The copy must be the same store: same tables, indexes and definitions.
    if _schema(tmp) != _schema(path):
        os.remove(tmp)
        warn("VACUUM copy's schema differs from the store's; publishing the store unvacuumed.",
             log=log)
        return False
    after = os.path.getsize(tmp)
    os.replace(tmp, path)
    log("  vacuumed {0:.1f} MB to {1:.1f} MB in {2:.0f}s".format(
        size / 1e6, after / 1e6, time.time() - started))
    return True


def _assets(tok=None):
    """[(name, id)] on the release, via gh or the API."""
    if tok:
        return [(a["name"], a["id"]) for a in (release(tok).get("assets") or [])]
    # The REST tag endpoint, NOT `gh release view --json assets`: that reports a
    # GraphQL node id ("RA_kwDO...") and PATCHing with it is a 404. The numeric
    # REST id is what the asset endpoints want (measured 2026-09-09).
    out = subprocess.run(["gh", "api", "/repos/{0}/releases/tags/{1}".format(REPO, TAG)],
                         capture_output=True, text=True)
    if out.returncode:
        return []
    try:
        payload = json.loads(out.stdout)
    except ValueError:
        return []
    return [(a["name"], a["id"]) for a in (payload.get("assets") or [])]


def _asset_records(tok=None):
    """[{name, id, state, size}] on the release. `state` is GitHub's: "uploaded"
    for a finished asset, anything else for one still being written."""
    if tok:
        payload = release(tok)
    else:
        out = subprocess.run(["gh", "api", "/repos/{0}/releases/tags/{1}".format(REPO, TAG)],
                             capture_output=True, text=True)
        if out.returncode:
            return []
        try:
            payload = json.loads(out.stdout)
        except ValueError:
            return []
    return [{"name": a.get("name"), "id": a.get("id"), "state": a.get("state"), "size": a.get("size"),
             "digest": (a.get("digest") or "").replace("sha256:", "")}
            for a in (payload.get("assets") or [])]


def check_upload(name, gz_sha, gz_size, api_tok=None, log=print):
    """Is what the release now holds under `name` exactly what we uploaded?
    True: GitHub's own sha256 digest (or, where it gives none, the size)
    matches. False: it definitely does not. None: the release could not be
    read, so nothing is known either way."""
    rec = next((r for r in _asset_records(api_tok) if r["name"] == name), None)
    if rec is None:
        log("  [warn] could not read {0} back from the release to verify it".format(name))
        return None
    if rec.get("state") != "uploaded" or rec.get("size") != gz_size:
        log("UPLOAD DOES NOT MATCH: {0} is {1} bytes ({2}); we sent {3}.".format(
            name, rec.get("size"), rec.get("state"), gz_size))
        return False
    if rec.get("digest") and rec["digest"] != gz_sha:
        log("UPLOAD DOES NOT MATCH: GitHub's digest for {0} is {1}, ours {2}.".format(
            name, rec["digest"][:12], gz_sha[:12]))
        return False
    return True


def _rename_asset(name_from, name_to, tok=None):
    """Rename a release asset in place. No bytes move, so this is instant even at 141MB."""
    ident = next((i for n, i in _assets(tok) if n == name_from), None)
    if ident is None:
        return False
    if tok:
        _api("/repos/{0}/releases/assets/{1}".format(REPO, ident), tok,
             data=json.dumps({"name": name_to}).encode("utf-8"), method="PATCH",
             headers={"Content-Type": "application/json"})
        return True
    out = subprocess.run(["gh", "api", "--method", "PATCH",
                          "/repos/{0}/releases/assets/{1}".format(REPO, ident),
                          "-f", "name=" + name_to], capture_output=True, text=True)
    if out.returncode:
        print("  [warn] could not rename {0} -> {1}: {2}".format(name_from, name_to, out.stderr.strip()[:120]))
        return False
    return True


def _delete_asset(name, tok=None):
    ident = next((i for n, i in _assets(tok) if n == name), None)
    if ident is None:
        return
    if tok:
        _api("/repos/{0}/releases/assets/{1}".format(REPO, ident), tok, method="DELETE")
    else:
        subprocess.run(["gh", "api", "--method", "DELETE",
                        "/repos/{0}/releases/assets/{1}".format(REPO, ident)],
                       capture_output=True, text=True)



# A failed upload is retried while nothing says another publish landed:
# three attempts over about two minutes (11 October 2026). Twice on the Mini
# (pt-weekly 10 Oct, nl-weekly 11 Oct) a transient 404 from uploads.github.com
# was followed by "ANOTHER PUBLISH LANDED" with no other writer anywhere: the
# release listing read just after the keep-aside rename still showed our own
# old store under the published name, so the rename back found no .prev and
# the name's "holder" was taken for a rival. A rerun a minute later published.
UPLOAD_RETRY_DELAYS = (30, 90)       # seconds slept before attempts 2 and 3
RESTORE_RETRY_DELAYS = (10, 30)      # the rename back, if the listing lags
_sleep = time.sleep                  # tests replace it


# THE HOURLY API LIMIT (22 November 2026). On 15 November hand-started
# backfills spent the account's 5,000 API calls an hour; from 17:19 to 18:15
# UTC every call was refused, and editions-session-judge's three retries
# (two minutes) all fell inside it. gh reports a spent limit on `release
# upload` as "release not found". A failure that looks like that now asks
# GitHub's rate_limit endpoint (which costs no call) and, when the limit is
# spent, waits for it to reset before the next attempt, at most
# RATE_LIMIT_MAX_WAIT in all for one process.
RATE_LIMIT_MAX_WAIT = 1800           # seconds one push may spend waiting for a reset
RATE_LIMIT_LOW = 50                  # calls left below which a push waits
RATE_LIMIT_MARGIN = 15               # seconds past the reset time
_RATE_LIMIT_HINT = re.compile(r"rate limit|HTTP 403|403 Forbidden|release not found", re.I)
_rate_waited = [0]
_now = time.time                     # tests replace it


def rate_limit_status(api_tok=None):
    """(calls left, reset as epoch seconds) for the core API, or None."""
    try:
        if have_gh():
            out = subprocess.run(["gh", "api", "rate_limit", "--jq",
                                  '.resources.core | "\\(.remaining) \\(.reset)"'],
                                 capture_output=True, text=True, timeout=60)
            if out.returncode:
                return None
            left, reset = out.stdout.split()
        elif api_tok:
            core = json.loads(_api("/rate_limit", api_tok))["resources"]["core"]
            left, reset = core["remaining"], core["reset"]
        else:
            return None
        return int(left), int(reset)
    except Exception:                                     # noqa: BLE001 -- unknown is "don't wait"
        return None


_rate_limit_status = rate_limit_status     # tests replace it


def wait_out_rate_limit(error, api_tok=None, log=print):
    """After a failed call: if `error` may be a spent API limit and GitHub says
    it is, sleep until it resets (within RATE_LIMIT_MAX_WAIT). True if it slept."""
    if not _RATE_LIMIT_HINT.search(str(error or "")):
        return False
    got = _rate_limit_status(api_tok)
    if not got:
        return False
    left, reset = got
    if left >= RATE_LIMIT_LOW:
        return False
    wait = max(0, int(reset - _now())) + RATE_LIMIT_MARGIN
    at = datetime.datetime.fromtimestamp(reset, datetime.timezone.utc).strftime("%H:%M")
    budget = RATE_LIMIT_MAX_WAIT - _rate_waited[0]
    if wait > budget:
        log("  GitHub's API limit is spent ({0} call(s) left; gh may call this \"release not "
            "found\"). It resets at {1} UTC, {2} min away, beyond this run's {3} min of "
            "waiting.".format(left, at, wait // 60, max(budget, 0) // 60))
        return False
    log("  GitHub's API limit is spent ({0} call(s) left; gh may call this \"release not "
        "found\"). Waiting {1} min for it to reset at {2} UTC.".format(left, (wait + 59) // 60, at))
    _sleep(wait)
    _rate_waited[0] += wait
    return True


def _failed_upload_state(asset, prev, kept, held, ours, api_tok=None):
    """After a failed upload, what does the release say? -> (state, detail).

    landed  the asset under our name has OUR digest: the upload finished
            although the call reported an error.
    rival   another publish landed: the name holds a finished asset whose
            digest this copy has never seen (or no digest at all), or
            origin/main's sidecar now names a store never seen here.
    debris  the name holds an unfinished asset: our own partial upload.
    ours    the name holds a store this copy has seen: our own kept-aside
            copy, listed under its old name because the listing lags the
            rename (or the rename never took).
    unclear the release could not be read, or shows neither name.
    clear   the name is free and our copy is aside as `prev`.

    `held` None (a caller without lineage) keeps the old rule: any
    finished asset under the name is a rival.
    """
    seen = set(held or ())
    if held is not None:
        theirs = published_sha()
        if theirs and theirs not in seen:
            return "rival", ("origin/main's sidecar now names {0}, never seen here"
                             .format(theirs[:12]))
    try:
        recs = _asset_records(api_tok)
    except Exception as exc:                                # noqa: BLE001
        return "unclear", "could not read the release ({0})".format(exc)
    by = {r.get("name"): r for r in recs}
    holder = by.get(asset)
    if holder is not None:
        digest = holder.get("digest") or ""
        if holder.get("state") != "uploaded":
            return "debris", "{0} is an unfinished upload".format(asset)
        if ours and digest == ours:
            return "landed", "{0} holds our upload ({1})".format(asset, digest[:12])
        if digest and digest in seen:
            return "ours", "{0} still lists our own previous store ({1})".format(asset, digest[:12])
        return "rival", "{0} now holds {1}, never seen here".format(
            asset, digest[:12] or "an asset with no digest")
    if kept and prev not in by:
        return "unclear", "the release shows neither {0} nor {1}".format(asset, prev)
    return "clear", "{0} is free and the previous store is aside as {1}".format(asset, prev) \
        if kept else "{0} is free".format(asset)


def _refuse_rival(detail, kept, prev, log):
    log("  ANOTHER PUBLISH LANDED while this one was uploading ({0}): its store stands. "
        "Ours is not published{1}. Pull, redo this run's work, push again.".format(
            detail, "; the previous copy stays aside as {0}".format(prev) if kept else ""))
    return False


def _restore(asset, prev, api_tok, log):
    """Put the kept-aside copy back under its name, waiting out a lagging listing."""
    for delay in (0,) + tuple(RESTORE_RETRY_DELAYS):
        if delay:
            _sleep(delay)
        if _rename_asset(prev, asset, api_tok):
            log("  RESTORED the previously published store; the release is intact.")
            return True
    return False


def swap_in_asset(upload, api_tok=None, log=print, asset=ASSET, prev=PREV, verify=None,
                  held=None, ours=None):
    """Publish a new store without ever leaving the release without one.

    `gh release upload --clobber` DELETES the published asset and then uploads.
    On 2026-09-09 the upload failed ("http2: request body larger than specified
    content length") and the release was left with NO asset, so every workflow
    died at "Fetch the store: no assets to download" and the only copies left
    were a corrupt local file and a two-week-old store in git history.

    So: rename the published copy aside (instant -- no bytes move), upload, and
    drop the old one only once the new one is there. A failed upload puts the
    name back, and the store is still published.

    `asset`/`prev`: the names to swap (the compressed pair since 11 October
    2026). `verify`: called after a good upload; False (a definite mismatch
    with what we sent) takes the upload down and restores the old copy, as a
    failed upload does. Nobody else can hold the name between our upload and
    this check: GitHub refuses a second asset of the same name.

    `held`: every sha this copy has held (held_shas()); `ours`: the digest of
    what we upload. With them a failed upload is retried (UPLOAD_RETRY_DELAYS)
    unless the release or origin/main shows a store never seen here, which is
    a genuine race and refuses at once (_failed_upload_state).
    """
    kept = _rename_asset(asset, prev, api_tok)
    if kept:
        log("  kept the published store aside as {0} while this one uploads".format(prev))
    attempts = 1 + len(UPLOAD_RETRY_DELAYS)
    landed = False
    for attempt in range(1, attempts + 1):
        if attempt > 1:
            delay = UPLOAD_RETRY_DELAYS[attempt - 2]
            log("  upload failed, no other publish seen; retrying in {0}s (attempt {1} of {2})"
                .format(delay, attempt, attempts))
            _sleep(delay)
            # The race check again, just before the retry.
            state, detail = _failed_upload_state(asset, prev, kept, held, ours, api_tok)
            if state == "rival":
                return _refuse_rival(detail, kept, prev, log)
            if state == "landed":
                log("  {0}: the earlier upload finished after all".format(detail))
                landed = True
                break
            if state == "debris":
                _delete_asset(asset, api_tok)
            elif state == "ours" and not _rename_asset(asset, prev, api_tok):
                log("  [warn] {0}, and it could not be put aside again".format(detail))
            kept = kept or state == "ours"
        try:
            upload()
            landed = True
            break
        except Exception as exc:                            # noqa: BLE001
            log(str(exc))
            # A spent API limit: wait for its reset first, or the race check
            # below and every retry are refused too (15 November 2026).
            wait_out_rate_limit(exc, api_tok, log=log)
            # 14 Sept 2026: a laptop push raced the Monday publish. The publish
            # uploaded its store while ours was in flight, ours got a 404, and
            # the failure path then DELETED the publish's fresh asset as "a
            # partial upload" and put the old copy back -- forty minutes of CI
            # work gone and the sidecar pointing at bytes that no longer
            # existed. A failed upload leaves no finished asset behind (GitHub
            # creates it on completion), so a finished asset under the name is
            # somebody else's publish UNLESS its digest is one we know: our
            # own upload (it landed) or our own kept-aside store (the listing
            # lags the rename: the false alarms of 10 and 11 October 2026).
            state, detail = _failed_upload_state(asset, prev, kept, held, ours, api_tok)
            if state == "rival":
                return _refuse_rival(detail, kept, prev, log)
            if state == "landed":
                log("  {0} although the upload reported an error; verifying it".format(detail))
                landed = True
                break
            if state == "debris":
                _delete_asset(asset, api_tok)               # our partial upload
    if not landed:
        log("  UPLOAD FAILED, no other publish seen: {0} attempts did not publish this store."
            .format(attempts))
        if kept and not _restore(asset, prev, api_tok, log):
            state, detail = _failed_upload_state(asset, prev, kept, held, ours, api_tok)
            if state == "rival":
                return _refuse_rival(detail, kept, prev, log)
            if state == "ours":
                log("  {0}: the release is intact.".format(detail))
            else:
                log("  COULD NOT RESTORE: the store is present as {0}. Rename it back to "
                    "{1} in the release before any workflow runs.".format(prev, asset))
        return False
    if verify is not None and verify() is False:
        log("  taking the bad upload down")
        _delete_asset(asset, api_tok)
        if kept and not _rename_asset(prev, asset, api_tok):
            log("  COULD NOT RESTORE: the store is present as {0}. Rename it back to "
                "{1} in the release before any workflow runs.".format(prev, asset))
        elif kept:
            log("  RESTORED the previously published store; the release is intact.")
        return False
    if kept:
        _delete_asset(prev, api_tok)
    return True


class publish_guard:
    """While a publish runs, a file named by PUBLISH_GUARD (tools/mini_run.sh
    sets it) holds this process's pid, and tools/timelimit.pl waits for it to
    clear (up to PUBLISH_GRACE seconds) before stopping a job that ran out of
    time (13 November 2026: sp-weekly hit its limit mid-publish, its manifest
    went live without its sidecar, and every later publish refused)."""

    def __enter__(self):
        self.path = os.environ.get("PUBLISH_GUARD")
        if self.path:
            try:
                with open(self.path, "w", encoding="utf-8") as handle:
                    handle.write(str(os.getpid()))
            except OSError:
                self.path = None
        return self

    def __exit__(self, *exc):
        if self.path:
            try:
                os.remove(self.path)
            except OSError:
                pass
        return False


def chain_deferred():
    """True inside a chained Mini job (jobs/*-chain.sh, MINI_CHAIN_DEFER=1):
    each member's publish waits for the chain's one publish at its end."""
    return os.environ.get("MINI_CHAIN_DEFER") == "1"


def collect_phase():
    """True in a collect lane (tools/mini_run.sh step 0c, COLLECT_PHASE=collect):
    the job's store is a copy with change capture on, never published; the
    save phase merges its change into the latest store and publishes that."""
    return os.environ.get("COLLECT_PHASE") == "collect"


def has_capture(path=None):
    """True when the store carries change capture (src/store_delta.begin): a
    collect lane's copy, which must never be published."""
    import sqlite3
    try:
        conn = sqlite3.connect("file:{0}?mode=ro".format(path or DB), uri=True)
        try:
            return bool(conn.execute("SELECT 1 FROM sqlite_master WHERE name='_delta_meta'")
                        .fetchone())
        finally:
            conn.close()
    except sqlite3.Error:
        return False


def push():
    if not os.path.exists(DB):
        print("no store to publish at {0}".format(DB))
        return 1
    if collect_phase():
        stamp_heartbeat()
        print("store publish deferred: collect phase; the save phase merges this run's "
              "change into the latest store and publishes it ({0} stamped)".format(
                  os.environ.get("GITHUB_WORKFLOW") or "local"))
        return 0
    if has_capture():
        print("REFUSING TO PUBLISH: this store is a collect lane's copy (change capture "
              "is on). Its change goes through tools/collect_stage.py save.")
        return 1
    if chain_deferred():
        # The member's heartbeat goes in now, under its own pipeline name;
        # the chain's own --push at its end publishes the bytes once.
        stamp_heartbeat()
        print("store publish deferred to the end of the chain ({0} stamped)".format(
            os.environ.get("GITHUB_WORKFLOW") or "local"))
        return 0
    if not check_lineage():
        return 1
    ok, counts = check_counts(accept_loss="--accept-loss" in sys.argv)
    if not ok:
        return 1
    stamp_heartbeat()          # inside the bytes, before the sha is taken
    vacuum_store()             # compact, also before the sha (bounded, never fatal)
    tok = token()
    digest, size = sha256(DB), os.path.getsize(DB)
    if not have_gh() and not tok:
        print("CANNOT PUSH: no gh and no github_token in config/secrets.yaml.")
        return 1
    if shards_wanted():
        return _publish_shards(tok, counts, digest, size)
    gz_path = DB + ".gz"
    try:
        return _publish(tok, counts, digest, size, gz_path)
    finally:
        if os.path.exists(gz_path):
            os.remove(gz_path)


def _publish(tok, counts, digest, size, gz_path):
    """Compress, check, upload, verify, retire the raw asset, write the sidecar."""
    started = time.time()
    raw_sha, raw_size, gz_digest, gz_size = compress(DB, gz_path)
    if (raw_sha, raw_size) != (digest, size):
        print("REFUSING TO PUBLISH: the store changed while it was being compressed "
              "(sha {0}, then {1}). Is another process writing it?".format(digest[:12], raw_sha[:12]))
        return 1
    # A gzip that does not give the store back would fail every pull, so it
    # is proved before it goes anywhere (about 4s at 1.7GB).
    if gunzip_sha(gz_path) != digest:
        print("REFUSING TO PUBLISH: the compressed copy does not decompress to the store.")
        return 1
    print("  compressed {0:.1f} MB to {1:.1f} MB ({2:.0f}%) in {3:.0f}s".format(
        size / 1e6, gz_size / 1e6, 100.0 * gz_size / size if size else 0, time.time() - started))
    for line in size_warnings(size, gz_size):
        warn(line)
    if gz_size >= ASSET_LIMIT:
        print("REFUSING TO PUBLISH: the compressed store is {0:.2f} GB, over GitHub's {1:.2f} GB "
              "per-asset limit; the upload would fail. The store must be split.".format(
                  gz_size / 1e9, ASSET_LIMIT / 1e9))
        return 1

    if have_gh():
        out = subprocess.run(
            ["gh", "release", "create", TAG, "--repo", REPO, "--prerelease",
             "--title", "Store state", "--notes",
             "Published by the weekly workflows. Derived state, not source."],
            capture_output=True, text=True)
        if out.returncode and "already exists" not in (out.stderr or ""):
            print("gh release create: {0}".format(out.stderr.strip()))

    api_tok = tok if not have_gh() else None

    def _upload():
        if have_gh():
            out = subprocess.run(
                ["gh", "release", "upload", TAG, gz_path + "#" + GZ_ASSET, "--repo", REPO],
                capture_output=True, text=True)
            if out.returncode:
                raise RuntimeError("gh upload failed: " + out.stderr.strip())
        else:
            rel = release(tok)
            with open(gz_path, "rb") as handle:
                _api(rel["upload_url"].split("{")[0] + "?name=" + GZ_ASSET, tok,
                     data=handle, method="POST",
                     headers={"Content-Type": "application/octet-stream",
                              "Content-Length": str(gz_size)})

    verified = []

    def _verify():
        verified.append(check_upload(GZ_ASSET, gz_digest, gz_size, api_tok))
        return verified[-1]

    if not swap_in_asset(_upload, api_tok, asset=GZ_ASSET, prev=GZ_PREV, verify=_verify,
                         held=held_shas(), ours=gz_digest):
        return 1

    # The switch: the raw asset now holds an older store. Delete it only once
    # the compressed one is verified as what we sent; unverified, it stays,
    # and the next verified push retires it.
    if any(n == ASSET for n, _i in _assets(api_tok)):
        if verified and verified[-1] is True:
            _delete_asset(ASSET, api_tok)
            print("  retired the uncompressed {0} asset: {1} is verified and current".format(
                ASSET, GZ_ASSET))
        else:
            print("  [warn] {0} not verified, so the old uncompressed {1} stays on the "
                  "release for now".format(GZ_ASSET, ASSET))

    with open(SIDECAR, "w", encoding="utf-8") as handle:
        json.dump({"asset": "{0} release {1}".format(REPO, TAG),
                   # The UNCOMPRESSED store: what a pull verifies after
                   # decompressing, and what check_lineage compares.
                   "bytes": size, "sha256": digest,
                   # The published asset itself (since 11 October 2026). Its
                   # presence also tells a pull the last publish was gzipped.
                   "asset_name": GZ_ASSET, "gz_bytes": gz_size, "gz_sha256": gz_digest,
                   # Per-table row counts, so the next push can tell a rebuild
                   # that came back missing a table (compare_counts).
                   "tables": counts,
                   "published_at": os.environ.get("GITHUB_RUN_ID")
                   and "run " + os.environ["GITHUB_RUN_ID"] or "local",
                   # When, in UTC, so tools/merge_sidecar.py can resolve a
                   # conflicting pointer when the release digest cannot be
                   # reached: a later publish is by construction the
                   # current asset, because check_lineage refuses any other.
                   "published_utc": datetime.datetime.utcnow().strftime(
                       "%Y-%m-%dT%H:%M:%SZ"),
                   "note": ("Derived state; the bytes live as a gzipped release "
                            "asset. See tools/db_state.py.")},
                  handle, indent=2, sort_keys=True)
        handle.write("\n")
    with open(PULLED, "a", encoding="utf-8") as handle:
        # What we just published is now ours: the asset's sha (the live-asset
        # check reads GitHub's digest of it), then the store's, last.
        handle.write(gz_digest + "\n" + digest + "\n")
    print("store published ({0:.1f} MB, {1:.1f} MB compressed, sha {2}); sidecar written -- "
          "COMMIT IT so the repo records this state.".format(size / 1e6, gz_size / 1e6,
                                                            digest[:12]))
    return 0


# ---------------------------------------------------------------------------
# The shard form (11 November 2026; tools/store_shards.py and
# docs/store-split-plan.md). The working store stays one file; a push
# publishes it as country shards and uploads only those whose bytes changed,
# so a job that touched one country uploads that country, the shared core
# (about 21 MB compressed) and the heartbeat, not the whole 650 MB.
#
# The form is chosen at push: DB_STATE_SHARDS=1 publishes shards, =0 one
# .gz; unset, a push keeps the form the last publish used (the sidecar has
# "shards" or not), so one push switches every writer over and one push
# switches it back. A pull follows whatever the sidecar names.
#
# Identity. In shard form the sidecar's sha256 is the MANIFEST ID (a hash of
# the shard shas, tools/store_shards.manifest_id), not a file's sha: a store
# rebuilt from shards is the same content but not the same bytes as the one
# exported. So the lineage guard, which compares sha256 values, works
# unchanged, and data/.store-local.json records, per id, the sha this copy's
# file hashes to, which already_current checks. store_sha is the publisher's
# own file, which a mirror copy from the Mini is checked against.
# ---------------------------------------------------------------------------

def read_sidecar(path=None):
    try:
        with open(path or SIDECAR, encoding="utf-8") as handle:
            return json.load(handle) or {}
    except (OSError, ValueError):
        return {}


def local_path(db=None):
    return os.path.join(os.path.dirname(db or DB), ".store-local.json")


def read_local(db=None):
    """{store id: sha256 of this copy's file}, or {}."""
    try:
        with open(local_path(db), encoding="utf-8") as handle:
            data = json.load(handle)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def write_local(store_id, file_sha, db=None, keep=20):
    data = read_local(db)
    data.pop(store_id, None)
    data[store_id] = file_sha
    data = dict(list(data.items())[-keep:])
    with open(local_path(db), "w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2)
        handle.write("\n")


def shards_wanted(side=None, environ=None):
    """Publish in shard form? DB_STATE_SHARDS decides when set; else the
    form of the last publish."""
    environ = os.environ if environ is None else environ
    flag = (environ.get("DB_STATE_SHARDS") or "").strip()
    if flag in ("0", "1"):
        return flag == "1"
    side = read_sidecar() if side is None else side
    return bool(side.get("shards"))


def install_rebuilt(got_path, store_id, file_sha, db=None, pulled=None, log=print, also_held=()):
    """Make a verified store (rebuilt from shards, or mirrored) the working
    store and record it: the ids in .store-pulled (the store id LAST, which
    check_lineage reads as this copy) and its file sha in .store-local.json."""
    db, pulled = db or DB, pulled or PULLED
    os.replace(got_path, db)
    write_local(store_id, file_sha, db)
    with open(pulled, "a", encoding="utf-8") as handle:
        for extra in also_held:
            handle.write(extra + "\n")
        handle.write(store_id + "\n")
    log("store pulled and verified ({0:.1f} MB, store id {1}).".format(
        os.path.getsize(db) / 1e6, store_id[:12]))
    log("  " + disk_free_line(db))
    return 0


def _release_by_name(tok):
    """{name: asset} on the release, or None if it cannot be read."""
    if tok:
        try:
            return {a["name"]: a for a in release(tok).get("assets") or []}
        except Exception as exc:                          # noqa: BLE001
            print("could not read the release: {0}".format(str(exc)[:200]))
            return None
    out = subprocess.run(["gh", "api", "/repos/{0}/releases/tags/{1}".format(REPO, TAG)],
                         capture_output=True, text=True)
    if out.returncode:
        print("gh could not read the release: {0}".format((out.stderr or "").strip()[:200]))
        return None
    try:
        return {a["name"]: a for a in json.loads(out.stdout).get("assets") or []}
    except ValueError:
        return None


def _fetch_asset(asset, dest, tok):
    """Download one release asset to dest."""
    size = asset.get("size") or 0
    tok = tok or gh_token()
    if size and (asset.get("url") or asset.get("browser_download_url")):
        try:
            return parallel_download(lambda: asset_location(asset, tok), size, dest,
                                     parts=4 if size > 100_000_000 else 1,
                                     log=lambda *_a: None)
        except Exception as exc:                          # noqa: BLE001 -- one stream remains
            print("  parallel download of {0} failed ({1}); one stream".format(
                asset["name"], str(exc)[:160]))
    if have_gh():
        out = subprocess.run(["gh", "release", "download", TAG, "--repo", REPO, "--pattern",
                              asset["name"], "--output", dest, "--clobber"],
                             capture_output=True, text=True)
        if out.returncode:
            raise IOError("gh download of {0} failed: {1}".format(asset["name"], out.stderr.strip()))
        return True
    _api_download(asset["url"], tok, dest)
    return True


SHARD_PULL_WORKERS = 6


def shard_cache_dir(db=None):
    """Where a pull keeps the compressed shards it used (beside the store)."""
    return os.path.join(os.path.dirname(db or DB), ".shard-cache")


def _same_device(a, b):
    try:
        return os.stat(a).st_dev == os.stat(b).st_dev
    except OSError:
        return False


def prune_shard_cache(cache, keep):
    """Remove cached shards the current manifest no longer names."""
    try:
        names = os.listdir(cache)
    except OSError:
        return
    for name in names:
        if name not in keep:
            try:
                os.remove(os.path.join(cache, name))
            except OSError:
                pass


def pull_shards(side, tok, db=None, pulled=None, log=print, assets=None):
    """Download the shards the sidecar names, verify each, rebuild the store
    beside the working one and install it only once its row counts match the
    sidecar's. Anything wrong leaves the working store untouched."""
    import concurrent.futures
    import store_shards
    db, pulled = db or DB, pulled or PULLED
    if not have_gh() and not tok and assets is None:
        log("CANNOT PULL: no gh and no github_token in config/secrets.yaml. The working "
            "copy is left untouched -- it may be STALE.")
        return 1
    assets = _release_by_name(tok) if assets is None else assets
    if assets is None:
        return 1
    shards = side["shards"]
    missing = sorted(a for m in shards.values() for a in shard_assets(m) if a not in assets)
    if missing:
        log("CANNOT PULL: the release no longer holds {0} shard(s) this sidecar names "
            "({1}). A newer store was published: git pull, then pull again. The working "
            "copy is UNTOUCHED.".format(len(missing), ", ".join(missing[:3])))
        return 1
    work = db + ".shards-in"
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)
    got_path = db + ".download"
    # THE SHARD CACHE (13 November 2026, Chris: "Build all"): the compressed
    # shards of the last pull stay beside the store, named by their content,
    # so the next pull downloads only the shards that changed (usually 3 of
    # 48) instead of all 579 MB. A cached shard is used only if it still
    # hashes to the manifest's sha; the cache keeps only the current shards.
    cache = shard_cache_dir(db)
    os.makedirs(cache, exist_ok=True)
    started = time.time()
    fetched = []
    try:
        def fetch_one(shard, name, gz_sha, dest):
            kept = os.path.join(cache, name)
            if os.path.exists(kept) and sha256(kept) == gz_sha:
                os.link(kept, dest) if _same_device(kept, work) else shutil.copyfile(kept, dest)
                return False
            _fetch_asset(assets[name], dest, tok)
            if sha256(dest) != gz_sha:
                raise IOError("shard {0}: the download does not match its sha".format(shard))
            return True

        def fetch(shard):
            meta = shards[shard]
            got = fetch_one(shard, meta["asset"], meta["gz_sha256"],
                            os.path.join(work, shard + ".db.gz"))
            if meta.get("delta"):
                d = meta["delta"]
                got = fetch_one(shard, d["asset"], d["gz_sha256"],
                                os.path.join(work, shard + ".delta.db.gz")) or got
            if got:
                fetched.append(shard)
            return shard

        with concurrent.futures.ThreadPoolExecutor(max_workers=SHARD_PULL_WORKERS) as pool:
            for future in [pool.submit(fetch, s) for s in sorted(shards)]:
                future.result()
        total = sum(shards[s]["gz_bytes"] for s in fetched)
        log("  downloaded {0} of {1} shards ({2} unchanged, from the cache), {3:.0f} MB, "
            "in {4:.0f}s".format(len(fetched), len(shards), len(shards) - len(fetched),
                                 total / 1e6, time.time() - started))

        def prepare(shard):
            gz = os.path.join(work, shard + ".db.gz")
            path = os.path.join(work, shard + ".db")
            meta = shards[shard]
            got = store_shards.decompress(gz, path)
            keep = os.path.join(cache, meta["asset"])
            try:
                os.replace(gz, keep)
            except OSError:
                os.remove(gz)
            want = meta.get("base_sha256") or meta["sha256"]
            if got != want:
                raise IOError("shard {0}: decompressed to {1}, the manifest says {2}".format(
                    shard, got[:12], want[:12]))
            if meta.get("delta"):
                dgz = os.path.join(work, shard + ".delta.db.gz")
                dpath = os.path.join(work, shard + ".delta.db")
                store_shards.decompress(dgz, dpath)
                try:
                    os.replace(dgz, os.path.join(cache, meta["delta"]["asset"]))
                except OSError:
                    os.remove(dgz)
                store_shards.apply_delta(path, dpath)
                os.remove(dpath)
            return path

        store_shards.rebuild({s: None for s in shards}, got_path, prepare=prepare,
                             done=lambda _s, path: os.remove(path))
        want = side.get("tables") or {}
        have = store_shards.table_rows(got_path)
        wrong = sorted(t for t in set(want) | set(have) if want.get(t) != have.get(t))
        if want and wrong:
            log("REBUILT STORE DOES NOT MATCH: {0} table(s) differ from the sidecar's counts "
                "({1}). The working copy is UNTOUCHED.".format(len(wrong), ", ".join(wrong[:5])))
            return 1
        log("  rebuilt the store from its shards in {0:.0f}s".format(time.time() - started))
        prune_shard_cache(cache, {a for m in shards.values() for a in shard_assets(m)})
        manifest = side.get("manifest_sha256")
        return install_rebuilt(got_path, side["sha256"], sha256(got_path), db=db,
                               pulled=pulled, log=log,
                               also_held=(manifest,) if manifest else ())
    except Exception as exc:                              # noqa: BLE001 -- reported, store untouched
        log("SHARD PULL FAILED: {0}\n  The working copy is UNTOUCHED.".format(str(exc)[:300]))
        return 1
    finally:
        shutil.rmtree(work, ignore_errors=True)
        if os.path.exists(got_path):
            os.remove(got_path)


def _ensure_release(tok):
    if have_gh():
        out = subprocess.run(
            ["gh", "release", "create", TAG, "--repo", REPO, "--prerelease",
             "--title", "Store state", "--notes",
             "Published by the weekly workflows. Derived state, not source."],
            capture_output=True, text=True)
        if out.returncode and "already exists" not in (out.stderr or ""):
            print("gh release create: {0}".format(out.stderr.strip()))


def _upload_file(path, name, tok, content_type="application/octet-stream"):
    """Upload one file as a release asset (gh on Actions, the API elsewhere)."""
    if have_gh():
        # gh names an asset after the FILE ("path#text" sets only its label),
        # so the file is linked under the asset's name first.
        staged = path
        if os.path.basename(path) != name:
            staged = os.path.join(os.path.dirname(path), "upload", name)
            os.makedirs(os.path.dirname(staged), exist_ok=True)
            if os.path.exists(staged):
                os.remove(staged)
            try:
                os.link(path, staged)
            except OSError:
                shutil.copyfile(path, staged)
        try:
            out = subprocess.run(["gh", "release", "upload", TAG, staged, "--repo", REPO],
                                 capture_output=True, text=True)
        finally:
            if staged != path and os.path.exists(staged):
                os.remove(staged)
        if out.returncode:
            raise RuntimeError("gh upload of {0} failed: {1}".format(name, out.stderr.strip()))
        return
    rel = release(tok)
    with open(path, "rb") as handle:
        _api(rel["upload_url"].split("{")[0] + "?name=" + name, tok, data=handle, method="POST",
             headers={"Content-Type": content_type, "Content-Length": str(os.path.getsize(path))})


def _upload_shard(path, name, gz_sha, gz_size, tok, api_tok, log=print):
    """Upload one shard under its content name and verify it. Retried like a
    store upload; a half-written asset under the name is ours (the name is
    our bytes' sha), so it is deleted and sent again."""
    for attempt in range(1 + len(UPLOAD_RETRY_DELAYS)):
        if attempt:
            _sleep(UPLOAD_RETRY_DELAYS[attempt - 1])
            _delete_asset(name, api_tok)
        try:
            _upload_file(path, name, tok)
        except Exception as exc:                          # noqa: BLE001 -- retried
            log("  upload of {0} failed: {1}".format(name, str(exc)[:200]))
            wait_out_rate_limit(exc, api_tok, log=log)
            continue
        if check_upload(name, gz_sha, gz_size, api_tok, log=log) is not False:
            return True
    return False


def prune_shard_assets(keep, api_tok=None, log=print):
    """Delete shard assets no manifest in `keep` names. The previous
    publish's stay, for a reader part-way through pulling it."""
    gone = []
    for name, _ident in _assets(api_tok):
        if name.startswith(SHARD_PREFIX) and name.endswith(".db.gz") and name not in keep:
            _delete_asset(name, api_tok)
            gone.append(name)
    if gone:
        log("  removed {0} shard asset(s) no current or previous store names".format(len(gone)))
    return gone


# A SAVE EXPORTS ONLY WHAT IT TOUCHED (14 November 2026). A save
# (tools/collect_save.sh) starts from the store just pulled, which is the
# published one, and changes it only by merging stages and stamping the
# heartbeat. tools/collect_stage.py save lists the tables the merge wrote
# (SAVE_TABLES, a JSON list); only the shards holding them, and "runs", are
# exported; every other shard is the published one as it stands. Checked
# after the export: a table in an untouched shard whose row count differs
# from the published record, or that the record lacks, means something else
# wrote the store, and every shard is exported after all.
_layout_cache = {"layout": {}, "narrow": set()}


def save_shards(store_shards, side, log=print):
    """The shards to export for a save, or None (all)."""
    _layout_cache["layout"], _layout_cache["narrow"] = {}, set()
    path = os.environ.get("SAVE_TABLES")
    if not path or side.get("form") != "shards" or not side.get("shards"):
        return None
    try:
        with open(path, encoding="utf-8") as handle:
            names = json.load(handle)
    except (OSError, ValueError):
        return None
    if not isinstance(names, list):
        return None
    try:
        with open(PULLED, encoding="utf-8") as handle:
            pulled = handle.read().split()
    except OSError:
        pulled = []
    if not pulled or pulled[-1] != side.get("sha256"):
        log("  save: the store was not pulled as the published one; exporting every shard")
        return None
    layout = store_shards.shard_tables(DB)
    _layout_cache["layout"] = layout
    _layout_cache["narrow"] = {n.split("#", 1)[0] for n in names if "#" in n}
    only = store_shards.touched_shards(layout, names)
    only |= {s for s in layout if s not in side["shards"]}   # a shard new since the publish
    log("  save: exporting {0} of {1} shards ({2}); the rest stand as published".format(
        len(only & set(layout)), len(layout), ", ".join(sorted(only & set(layout)))))
    return only


def skipped_moved(store_shards, only, side, counts):
    """Tables in shards the save did not export whose rows differ from the
    published record (or are not in it). Empty when all is as published."""
    published = side.get("tables") or {}
    out = []
    for shard, tables in _layout_cache["layout"].items():
        if shard in only:
            continue
        for t in sorted(tables):
            # One country's rows changed (src/store_delta.touched): its count
            # differs on purpose, and this is another country's shard.
            if t in _layout_cache["narrow"]:
                continue
            if t not in published or published[t] != counts.get(t):
                out.append(t)
    return out


# DELTA SHARDS (19 December 2026; tools/store_shards.py "DELTA SHARDS"). A
# changed shard whose base is on the release goes up as one small delta
# against that base, proved before it is sent; SHARD_DELTAS=0 turns it off
# (every changed shard whole, as before).
DELTA_WORKERS = int(os.environ.get("SHARD_DELTA_WORKERS", "3") or 3)


def _deltas_on():
    return os.environ.get("SHARD_DELTAS", "1").strip() != "0"


def _cache_put(src, name, db=None):
    """Keep an uploaded asset in the shard cache, so the next publish finds
    its base without a download."""
    cache = shard_cache_dir(db)
    try:
        os.makedirs(cache, exist_ok=True)
        dest = os.path.join(cache, name)
        if not os.path.exists(dest):
            tmp = dest + ".tmp"
            shutil.copyfile(src, tmp)
            os.replace(tmp, dest)
    except OSError:
        pass


def _local_asset(name, gz_sha, dest, assets, tok):
    """The asset `name` at dest, from the shard cache or the release; its gz
    sha checked. -> True, or False if it cannot be had."""
    kept = os.path.join(shard_cache_dir(), name)
    if os.path.exists(kept) and sha256(kept) == gz_sha:
        shutil.copyfile(kept, dest)
        return True
    if not assets or name not in assets:
        return False
    try:
        _fetch_asset(assets[name], dest, tok)
    except Exception:                                     # noqa: BLE001 -- a full upload instead
        return False
    if sha256(dest) != gz_sha:
        return False
    _cache_put(dest, name)
    return True


def try_delta(store_shards, shard, meta, prev, new_path, work, assets, tok, log=print):
    """`meta` for `shard` published as its base (prev's) plus one delta, or
    None (upload it whole). On success the delta's gz is at work/<shard>.delta.db.gz."""
    if not prev or not prev.get("asset") or prev.get("asset") not in (assets or {}):
        return None
    base_sha = prev.get("base_sha256") or prev.get("sha256")
    if prev.get("gz_bytes", 0) < store_shards.DELTA_MIN_BASE or not base_sha:
        return None
    started = time.time()
    base_gz = os.path.join(work, shard + ".base.db.gz")
    base_db = os.path.join(work, shard + ".base.db")
    delta_db = os.path.join(work, shard + ".delta.db")
    try:
        if not _local_asset(prev["asset"], prev["gz_sha256"], base_gz, assets, tok):
            return None
        if store_shards.decompress(base_gz, base_db) != base_sha:
            return None
        os.remove(base_gz)
        if not store_shards.make_delta(base_db, new_path, delta_db):
            log("  shard {0}: schema moved since its base; uploading it whole".format(shard))
            return None
        if not store_shards.prove_delta(shard, base_db, delta_db, meta["sha256"], work):
            log("  shard {0}: its delta did not rebuild the shard exactly; uploading it "
                "whole".format(shard))
            return None
        gz_sha, gz_size = store_shards.compress(delta_db, delta_db + ".gz")
        if gz_size > store_shards.DELTA_MAX_RATIO * prev["gz_bytes"]:
            log("  shard {0}: delta {1:.1f} MB is over {2:.0%} of its base; uploading it whole "
                "(a new base)".format(shard, gz_size / 1e6, store_shards.DELTA_MAX_RATIO))
            return None
        out = {"sha256": meta["sha256"], "bytes": meta["bytes"],
               "asset": prev["asset"], "gz_sha256": prev["gz_sha256"],
               "gz_bytes": prev["gz_bytes"], "base_sha256": base_sha,
               "delta": {"asset": store_shards.delta_asset_name(shard, gz_sha),
                         "gz_sha256": gz_sha, "gz_bytes": gz_size}}
        log("  shard {0}: delta {1:.2f} MB against its {2:.1f} MB base, proved in "
            "{3:.0f}s".format(shard, gz_size / 1e6, prev["gz_bytes"] / 1e6,
                              time.time() - started))
        return out
    except Exception as exc:                              # noqa: BLE001 -- a full upload instead
        log("  shard {0}: no delta ({1}); uploading it whole".format(shard, str(exc)[:160]))
        return None
    finally:
        for path in (base_gz, base_db, delta_db):
            if os.path.exists(path):
                os.remove(path)


def shard_assets(meta):
    """Every release asset a shard's meta needs: its base, and its delta."""
    out = {meta.get("asset")}
    if meta.get("delta"):
        out.add(meta["delta"]["asset"])
    return out - {None}


# What stamp_heartbeat can change after check_counts took the counts: its
# source_runs row, and any table init_db creates. Everything else stands.
STAMPED_TABLES = ("source_runs",)


def _store_stat():
    """(size, mtime_ns, inode) of the store and its WAL and journal files."""
    out = []
    for path in (DB, DB + "-wal", DB + "-journal"):
        try:
            st = os.stat(path)
            out.append((st.st_size, st.st_mtime_ns, st.st_ino))
        except OSError:
            out.append(None)
    return tuple(out)


def _counts_after_stamp(store_shards, counts):
    """{table: rows} for the store as published: push()'s counts (taken before
    the heartbeat was stamped), with the stamped tables and any table that is
    new since counted again. None or empty counts: every table is counted."""
    if not counts:
        return store_shards.table_rows(DB)
    import sqlite3
    conn = sqlite3.connect(store_shards.uri(DB, "ro"), uri=True)
    try:
        names = [t for t, _sql in store_shards._tables(conn)]
        names += [n for kind, n, _on, _sql in store_shards._others(conn) if kind == "view"]
        return {t: (counts[t] if t in counts and t not in STAMPED_TABLES
                    else store_shards._count(conn, t)) for t in sorted(names)}
    finally:
        conn.close()


def _publish_shards(tok, counts, digest, size, log=print):
    """Export the store as shards, upload the changed ones, then the manifest
    (swapped in like the single store, so the release always has one), then
    write the sidecar."""
    import store_shards
    side = read_sidecar()
    old = side.get("shards") or {}
    work = DB + ".shards"
    shutil.rmtree(work, ignore_errors=True)
    started = time.time()
    try:
        before = _store_stat()
        only = save_shards(store_shards, side, log=log)
        paths = store_shards.export(DB, work, only=only)
        # Hash again only when the file was touched (22 December 2026: each
        # whole-store hash is 19 s under the writers' lock, every save). Any
        # write moves the store's or its journal's size or mtime.
        if _store_stat() != before or sha256(DB) != digest:
            log("REFUSING TO PUBLISH: the store changed while it was being exported. "
                "Is another process writing it?")
            return 1
        # The counts a pull checks its rebuild against, taken from the bytes
        # being published: push()'s were read before stamp_heartbeat, which
        # may add a source_runs row or (init_db) a table. Only those are
        # counted again (22 December 2026: a full count is 29 s per save).
        counts = _counts_after_stamp(store_shards, counts)
        if only is not None:
            moved = skipped_moved(store_shards, only, side, counts)
            if moved:
                log("  a shard the save did not touch changed ({0}); exporting all".format(
                    ", ".join(moved[:5])))
                only = None
                paths = store_shards.export(DB, work)
        shards = store_shards.describe(paths, old, compress_changed=False)
        if only is not None:
            # Untouched: the published shard stands as it is.
            for shard in old:
                if shard not in shards and shard in _layout_cache["layout"]:
                    shards[shard] = dict(old[shard])
        fresh = store_shards.changed(shards, old)
        _ensure_release(tok)
        # Deltas first, side by side (each shard has files of its own in
        # work/; SQLite and gzip run outside the GIL), then the shards that
        # go up whole are compressed, also side by side (19 December 2026).
        import concurrent.futures
        if fresh and _deltas_on():
            by_name = _release_by_name(tok) or {}
            delta_started = time.time()
            todo = [s for s in fresh if s in paths]
            with concurrent.futures.ThreadPoolExecutor(max_workers=DELTA_WORKERS) as pool:
                made = dict(zip(todo, pool.map(
                    lambda shard: try_delta(store_shards, shard, shards[shard], old.get(shard),
                                            paths[shard], work, by_name, tok, log=log), todo)))
            for shard, got in made.items():
                if got:
                    shards[shard] = got
            if any(made.values()):
                log("  deltas made in {0:.0f}s".format(time.time() - delta_started))
        whole = [s for s in sorted(shards) if "gz_sha256" not in shards[s]]
        if whole:
            def _whole(shard):
                gz_sha, gz_size = store_shards.compress(paths[shard], paths[shard] + ".gz")
                shards[shard].update(gz_sha256=gz_sha, gz_bytes=gz_size,
                                     asset=store_shards.asset_name(shard, gz_sha))
                log("  shard {0} changed: {1:.1f} MB, {2:.1f} MB compressed".format(
                    shard, shards[shard]["bytes"] / 1e6, gz_size / 1e6))
            with concurrent.futures.ThreadPoolExecutor(max_workers=DELTA_WORKERS) as pool:
                list(pool.map(_whole, whole))
        gz_total = sum(m["gz_bytes"] for m in shards.values())
        sending = sum((shards[s]["delta"]["gz_bytes"] if shards[s].get("delta")
                       and shards[s]["asset"] == (old.get(s) or {}).get("asset")
                       else shards[s]["gz_bytes"]) for s in fresh)
        log("  exported {0} shards in {1:.0f}s; {2} changed: {3:.1f} MB to upload of "
            "{4:.1f} MB".format(len(shards), time.time() - started, len(fresh),
                                sending / 1e6, gz_total / 1e6))
        biggest = max(shards.values(), key=lambda m: m["gz_bytes"])
        for line in size_warnings(size, biggest["gz_bytes"]):
            warn(line)
        if biggest["gz_bytes"] >= ASSET_LIMIT:
            log("REFUSING TO PUBLISH: shard {0} is {1:.2f} GB compressed, over GitHub's "
                "per-asset limit.".format(biggest["asset"], biggest["gz_bytes"] / 1e9))
            return 1
        api_tok = tok if not have_gh() else None
        present = {r["name"]: r for r in _asset_records(api_tok)}
        for shard in sorted(shards):
            meta = shards[shard]
            delta = meta.get("delta")
            if delta:
                if meta["asset"] not in present:
                    # The base went missing: the shard goes up whole.
                    if shard not in paths:
                        paths.update(store_shards.export(DB, work, only={shard}))
                    for k in ("delta", "base_sha256"):
                        meta.pop(k, None)
                    meta.update(sha256=sha256(paths[shard]), bytes=os.path.getsize(paths[shard]))
                    delta = None
                else:
                    rec = present.get(delta["asset"])
                    if (rec and rec.get("state") == "uploaded"
                            and rec.get("size") == delta["gz_bytes"]):
                        continue
                    dgz = os.path.join(work, shard + ".delta.db.gz")
                    if not os.path.exists(dgz) or not _upload_shard(
                            dgz, delta["asset"], delta["gz_sha256"], delta["gz_bytes"],
                            tok, api_tok, log=log):
                        log("REFUSING TO PUBLISH: the delta of shard {0} did not upload. The "
                            "release still names the previous store; nothing was "
                            "swapped.".format(shard))
                        return 1
                    _cache_put(dgz, delta["asset"])
                    continue
            rec = present.get(meta["asset"])
            if (rec and rec.get("state") == "uploaded" and rec.get("size") == meta["gz_bytes"]
                    and (not rec.get("digest") or rec["digest"] == meta["gz_sha256"])):
                continue                                  # already there: nothing to send
            if shard not in paths:                        # untouched by a save, asset missing
                paths.update(store_shards.export(DB, work, only={shard}))
            gz = paths[shard] + ".gz"
            if not os.path.exists(gz):                    # unchanged, but its asset went missing
                gz_sha, gz_size = store_shards.compress(paths[shard], gz)
                meta.update(gz_sha256=gz_sha, gz_bytes=gz_size,
                            asset=store_shards.asset_name(shard, gz_sha))
                if meta["asset"] in present:
                    continue
            if not _upload_shard(gz, meta["asset"], meta["gz_sha256"], meta["gz_bytes"],
                                 tok, api_tok, log=log):
                log("REFUSING TO PUBLISH: shard {0} did not upload. The release still "
                    "names the previous store; nothing was swapped.".format(shard))
                return 1
            if _deltas_on() and meta["gz_bytes"] >= store_shards.DELTA_MIN_BASE:
                _cache_put(gz, meta["asset"])     # the next publish's base, without a download
        store_id = store_shards.manifest_id(shards)
        utc = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        manifest_path = os.path.join(work, "manifest.json")
        store_shards.write_json(manifest_path, {
            "id": store_id, "store_sha": digest, "bytes": size, "shards": shards,
            "published_utc": utc})
        msha, msize = sha256(manifest_path), os.path.getsize(manifest_path)

        def _upload():
            _upload_file(manifest_path, MANIFEST_ASSET, tok, "application/json")

        if not swap_in_asset(_upload, api_tok, log=log, asset=MANIFEST_ASSET, prev=MANIFEST_PREV,
                             verify=lambda: check_upload(MANIFEST_ASSET, msha, msize, api_tok),
                             held=held_shas(), ours=msha):
            return 1
        prune_shard_assets({a for m in shards.values() for a in shard_assets(m)}
                           | {a for m in old.values() for a in shard_assets(m)}, api_tok, log=log)
        with open(SIDECAR, "w", encoding="utf-8") as handle:
            json.dump({"asset": "{0} release {1}".format(REPO, TAG),
                       "form": "shards",
                       # The store's id in shard form (store_shards.manifest_id):
                       # what lineage compares and a pull records.
                       "sha256": store_id,
                       # The publisher's own file, which the Mini mirror holds.
                       "store_sha": digest, "bytes": size,
                       "asset_name": MANIFEST_ASSET, "manifest_sha256": msha,
                       # The largest single asset (what GitHub's limit applies
                       # to), and all of them together.
                       "gz_bytes": biggest["gz_bytes"], "gz_total_bytes": gz_total,
                       "shards": shards, "tables": counts,
                       "published_at": os.environ.get("GITHUB_RUN_ID")
                       and "run " + os.environ["GITHUB_RUN_ID"] or "local",
                       "published_utc": utc,
                       "note": ("Derived state, published as shards on the release; "
                                "see tools/db_state.py and tools/store_shards.py.")},
                      handle, indent=2, sort_keys=True)
            handle.write("\n")
        write_local(store_id, digest)
        with open(PULLED, "a", encoding="utf-8") as handle:
            handle.write(msha + "\n" + store_id + "\n")
        log("store published as shards ({0:.1f} MB; {1} of {2} shards uploaded, {3:.1f} MB; "
            "store id {4}) in {5:.0f}s; sidecar written -- COMMIT IT.".format(
                size / 1e6, len(fresh), len(shards), sending / 1e6, store_id[:12],
                time.time() - started))
        return 0
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main():
    if "--pull" in sys.argv:
        return pull()
    if "--push" in sys.argv:
        with publish_guard():
            return push()
    if "--check" in sys.argv:
        ok, _counts = check_counts(accept_loss=False)
        try:
            with open(SIDECAR, encoding="utf-8") as handle:
                gz = (json.load(handle) or {}).get("gz_bytes")
        except (OSError, ValueError):
            gz = None
        for line in size_warnings(os.path.getsize(DB) if os.path.exists(DB) else None, gz):
            warn(line)
        return 0 if ok else 1
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main())
