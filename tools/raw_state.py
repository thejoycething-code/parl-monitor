"""The raw archive is a build ARTIFACT, not source: fetch and publish it.

    python3 tools/raw_state.py --pull     # before work
    python3 tools/raw_state.py --pull --since-days 1   # today's and yesterday's folders only
    python3 tools/raw_state.py --pull --since-days 1 --include member-photos \
        --feeds pq_,hansard_              # ... plus one whole undated folder, and
                                          # those payloads from every older folder
    python3 tools/raw_state.py --push     # after work

--since-days is for a GitHub-hosted job (every workflow; the Mac Mini keeps
the whole archive and pulls it all): its collectors read only today's
folder, and a push touches only the folders held here, merging a published
copy in before it uploads one, so the folders not pulled stay published as
they are.

--include NAME[,NAME] adds whole folders outside the window: the undated
ones a job reads (member-photos: every page with a member card embeds its
thumbnail; eu-probe-2026-09-01 and the 2026-08-01 fixtures the suite reads).

--feeds PREFIX[,PREFIX] adds, from every OTHER published folder, only the
files whose name starts with one ('division_cdetail-'; with a '*' it is an
fnmatch pattern): the history a reader globs across day folders
(data/raw/*/<feed>_*.json.gz) -- the UK's Hansard, questions and divisions,
Canada's committee evidence, Slovakia's bill documents. Such a folder is held PARTIALLY: data/.raw-partial.json
records what was unpacked, and a push leaves the published copy alone
unless the run added a file to it (then it merges the published copy in
first, as for any folder, and publishes the union). Each published folder's
sidecar entry lists its feeds (`feeds`), so a --feeds pull downloads only the
folders that hold one of them; an entry from before the index is downloaded
and filtered, and the next push from a checkout that holds that folder whole
(the Mini) writes its index. (24 October 2026: Chris, "Apply all these
fixes".)

Why. data/raw -- every API payload the collectors ever fetched, gzipped,
one folder per day -- was tracked in git so provenance was durable. By
2026-09-07 it was 287MB in 11,936 files across 31 folders and growing
every week, the same shape that forced the store out of the repo at 88MB
against GitHub's 100MB hard push limit. It is derived state, re-fetchable
in principle and reproducible from our own copy in practice, so it now
lives as GitHub Release assets (Christopher, 2026-09-07: "do 3").

Shape. One rolling release, `raw-archive`, holding one uncompressed tar per
day folder (`raw-2026-09-06.tar`; the files inside are already gzipped).
A day folder is the unit because it is what a run touches: a Sunday pull
adds a few MB to today's folder and nothing else, so a push uploads that
one tar rather than 287MB, and a pull downloads only the folders whose
content has changed since the working copy last matched.
A folder whose tar would pass PART_BYTES (1.5 GB) goes up in parts,
raw-<folder>.tar then raw-<folder>.part2.tar ..., with "parts" in its
sidecar entry (11 November 2026); a pull fetches every part and verifies
the folder's digest over them all.

Provenance is NOT lost. Every push writes data/raw.json -- per folder: the
sha256 of its content, file count, bytes, and the run and time that
published it -- and THAT is committed. A pull verifies each folder against
the sidecar and refuses a mismatch.

Two runs, one day. The weeklies serialise behind one concurrency group,
but a laptop can push while a workflow is queued, and both archive into
today's folder. So a push checks the sidecar on origin/main per folder:
if origin holds a digest this copy has never seen, the folder MOVED under
us, and instead of refusing (the store's rule) the push MERGES -- it
downloads origin's tar, unpacks it beneath the local files (never
overwriting one), and publishes the union. Raw payloads are write-once by
slug, so the union is always the right answer; nothing here needs a
--force.

ADD-ONS (12 November 2026, Chris's efficiency list). Today's folder went up
whole 7 to 18 times a day from the Mini (5.9 GB a week on a ~2.2 MB/s line).
A push now records, in data/.raw-index.json (local, untracked), the exact
files behind each digest it published. When the folder's published digest is
one this copy published itself and every one of those files is still here
unchanged, only the new files go up, as the next part
(raw-<folder>.part<n>.tar); the parts already there stay. Since 14 November
2026 a file whose bytes changed goes up again in the add-on too, and a pull
unpacks the parts in order with the later copy winning, so the digest over
every part (later wins) is still the folder's. Anything else
(a published file gone from here, more than MAX_PARTS parts)
sends the folder whole, as before, which also drops the add-on parts.
Since 13 November 2026 a folder another writer moved is merged first (as
above) and then, when every published file is here unchanged, only the files
this copy alone holds go up as the add-on: the downloaded parts name the
published file set.

LOCAL RETENTION (12 November 2026, Chris: "Do 1 and 2"). The Mini held every
day folder since August (12 GB, 95 folders) on top of the published copy.
With RAW_KEEP_DAYS=N in the environment (the Mini's ~/runner/env), a push
then trims each day folder older than N days, once it is fully published
(its local digest is the sidecar's), down to the files of KEEP_FEEDS: the
history readers glob across day folders (data/raw/*/<feed>_*). The rest stays
on the release only. A trimmed folder is recorded in data/.raw-partial.json
("pruned"), so a push leaves its published copy alone and a pull does not
fetch it back. Unset RAW_KEEP_DAYS and the next pull restores every folder
whole. Undated folders (member-photos) and the test fixtures (KEEP_FOLDERS)
are never trimmed. Nothing is deleted from the release.

Auth. As tools/db_state.py: `gh` on Actions and wherever it is installed,
else the REST API with `github_token` from config/secrets.yaml.
"""

from __future__ import annotations

import datetime
import fnmatch
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
# Where archives are downloaded and packed: beside data/raw, not in /tmp. On
# the Mini /tmp is the small internal disk; on 15 December 2026 it filled up
# and eight jobs stopped with "no space left on device" while the SSD that
# holds data/raw had 661 GB free.
SCRATCH = os.path.join(ROOT, "data", ".raw-scratch")
SCRATCH_KEEP_S = 24 * 3600
SIDECAR = os.path.join(ROOT, "data", "raw.json")
PULLED = os.path.join(ROOT, "data", ".raw-pulled")      # local: {folder: [digests held]}
# local: {folder: {"sha256": published digest, "files": {rel: bytes}}} for the
# folders a --feeds pull unpacked only in part (24 October 2026: Chris, "Apply
# all these fixes").
PARTIAL = os.path.join(ROOT, "data", ".raw-partial.json")
# local: {folder: {"sha256": digest this copy published, "files": {rel: file sha}}},
# the exact file set behind that digest. With it a push sends only the files
# added since (an "add-on" part), not the whole folder again (12 November
# 2026, Chris's efficiency list: today's folder went up whole 7 to 18 times a
# day, 5.9 GB a week from the Mini's home line).
INDEX = os.path.join(ROOT, "data", ".raw-index.json")
# local: {abs file path: [size, mtime_ns, sha256]}, so a push hashes only the
# files that changed (file_shas). Losing it costs one full re-hash, no more.
STAT_CACHE = os.path.join(ROOT, "data", ".raw-stat.json")
# A folder gathers at most this many parts; past it, the next push republishes
# it whole (in as few parts as fit), which also drops the add-ons.
MAX_PARTS = 32
# MORE PARTS WHILE THE RELEASE HAS ROOM (22 December 2026): with collect lanes
# a busy day takes a part per save, so today's folder reached 32 by 15:46 and
# the next save re-sent it whole (3.8 GB, about half an hour under the
# writers' lock, every other save waiting). GitHub holds at most 1,000 assets
# in a release (540 on 22 December), so the higher cap applies only while the
# release is below RELEASE_ASSET_ROOM; past it, MAX_PARTS again.
RELEASE_ASSET_ROOM = 850


def roomy_parts():
    """RAW_MAX_PARTS (default 96); 0 keeps MAX_PARTS (the tests set it)."""
    try:
        return int(os.environ.get("RAW_MAX_PARTS", "96"))
    except ValueError:
        return 96
# Local retention (see LOCAL RETENTION above). The feeds a reader globs across
# every day folder: src/stance.py (pq_, hansard_, edm_), src/uk_vote_pages.py
# and src/trackerledger.py (division_, hansard-division_), src/ingest/pqs.py,
# src/quotes.py, src/ingest/ni_hansard.py (niassembly_hansard-),
# src/ca_member_derived.py (ca-committees_, ca-secleg-regs_), tools/retag_items.py
# (eu-texts_), tools/backfill_whatson.py (whatson_), Slovakia's bill documents
# (sk-rollcalls_doc-), Belgium's plenary records (be-rollcalls_criv-,
# tools/be_rollcalls.py --reparse-archived), and the GitHub runners' --feeds lists (committee_,
# holyrood_, senedd_).
KEEP_FEEDS = ("hansard_", "hansard-division_", "pq_", "edm_", "division_", "committee_",
              "holyrood_", "senedd_", "whatson_", "eu-texts_", "niassembly_hansard-",
              "ca-committees_", "ca-secleg-regs_", "sk-rollcalls_doc-", "be-rollcalls_criv-")
# Never trimmed: the frozen fixtures the suite and the deploy read.
KEEP_FOLDERS = ("2026-08-01", "2026-09-03")
REPO = "thejoycething-code/parl-monitor"
TAG = "raw-archive"
# GitHub's release-asset limit is 2 GiB; keep a margin for the tar headers.
ASSET_LIMIT = int(1.9e9)
# A folder whose tar would pass PART_BYTES is published IN PARTS (11 November
# 2026: the Yukon, NWT and Nunavut backfills made 2026-11-10 a 2.45 GB tar and
# the push refused it; Chris, "Can you do it for me"). Part 1 keeps the old
# asset name, so a one-part folder is published exactly as before; parts 2..n
# are raw-<folder>.part<n>.tar, and the sidecar entry says how many ("parts",
# absent = 1). The digest is still the folder's content over every part.
PART_BYTES = int(1.5e9)
API = "https://api.github.com"


def scratch_dir(prefix, now=None):
    """A new folder under SCRATCH. One a killed run left behind goes after a
    day: these hold only copies of published archives, or of data/raw."""
    os.makedirs(SCRATCH, exist_ok=True)
    for name in os.listdir(SCRATCH):
        old = os.path.join(SCRATCH, name)
        try:
            if name.startswith("raw-") and (now or time.time()) - os.path.getmtime(old) > SCRATCH_KEEP_S:
                shutil.rmtree(old, ignore_errors=True)
        except OSError:
            pass
    return tempfile.mkdtemp(prefix=prefix, dir=SCRATCH)


def asset_name(folder, part=1):
    if part == 1:
        return "raw-{0}.tar".format(folder)
    return "raw-{0}.part{1}.tar".format(folder, part)


def parts_of(meta):
    try:
        return max(1, int((meta or {}).get("parts") or 1))
    except (TypeError, ValueError):
        return 1


def file_shas(path, cache=None):
    """{relative path: sha256} for every file in the folder. With `cache`
    ({abs path: [size, mtime_ns, sha]}, load_stat_cache), a file whose size
    and modification time are unchanged keeps its recorded sha instead of
    being read again (13 November 2026, Chris: "Build all": every push
    re-hashed all 30 kept days, gigabytes, to find the one that changed;
    since #627 an unchanged re-read leaves the file and its mtime alone)."""
    out = {}
    # Keys are real paths (29 November 2026, Chris: "Do all five"): the deploy
    # passed the writers' copy as ~/runner/parl-monitor, a link to the SSD, and
    # that copy's cache is keyed /Volumes/...; every lookup missed, so each
    # seeded day folder (80,000 files) was hashed again from scratch.
    base = os.path.realpath(path)
    for rel in _files(path):
        full = os.path.join(base, rel)
        st = os.stat(full)
        hit = cache.get(full) if cache is not None else None
        if hit and hit[0] == st.st_size and hit[1] == st.st_mtime_ns:
            out[rel] = hit[2]
            continue
        fh = hashlib.sha256()
        with open(full, "rb") as handle:
            for chunk in iter(lambda: handle.read(1 << 20), b""):
                fh.update(chunk)
        out[rel] = fh.hexdigest()
        if cache is not None:
            cache[full] = [st.st_size, st.st_mtime_ns, out[rel]]
    return out


def stat_cache_path():
    """Beside the add-on index, so a copy (or a test) that moves one moves both."""
    return os.path.join(os.path.dirname(INDEX), os.path.basename(STAT_CACHE))


def load_stat_cache(path=None):
    try:
        with open(path or stat_cache_path(), encoding="utf-8") as handle:
            data = json.load(handle)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_stat_cache(cache, path=None):
    """Keep only the entries for files still on disk, written atomically."""
    path = path or stat_cache_path()
    # One listing per directory, not one stat per file (29 November 2026):
    # checking each of the Mini's ~960,000 entries took 23 s warm, longer
    # beside the deploy's tests.
    by_dir = {}
    for k in cache:
        by_dir.setdefault(os.path.dirname(k), []).append(k)
    live = {}
    for d, keys in by_dir.items():
        try:
            here = set(os.listdir(d))
        except OSError:
            continue
        for k in keys:
            if os.path.basename(k) in here:
                live[k] = cache[k]
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(live, handle)
    os.replace(tmp, path)


def digest_of(files, path):
    """(digest, files, bytes) for a {rel: sha} map of the folder at path."""
    h = hashlib.sha256()
    size = 0
    for rel in sorted(files):
        h.update(rel.encode("utf-8") + b"\0" + files[rel].encode() + b"\n")
        size += os.path.getsize(os.path.join(path, rel))
    return h.hexdigest(), len(files), size


def folder_digest(path):
    """sha256 over (relative path, file sha256) pairs, sorted: the content,
    not the tar bytes, so two tars of the same folder agree."""
    return digest_of(file_shas(path), path)


def _files(path):
    for root, _dirs, files in os.walk(path):
        for f in files:
            if f == ".DS_Store":
                continue
            yield os.path.relpath(os.path.join(root, f), path)


def feed_of(rel):
    """A file's feed: 'hansard_search-12.json.gz' -> 'hansard' (the archiver
    writes <feed>_<slug>), a file in a subfolder ('de/123.jpg', member-photos)
    -> 'de/'."""
    rel = rel.replace(os.sep, "/")
    if "/" in rel:
        return rel.split("/", 1)[0] + "/"
    return rel.split("_", 1)[0]


def folder_feeds(path):
    """The sorted feeds a folder holds: the sidecar's per-folder index."""
    return sorted({feed_of(rel) for rel in _files(path)})


def pattern_feed(pattern):
    """The one feed a --feeds pattern can match ('pq_*' -> 'pq'), or None when
    the pattern does not pin it ('*_doc-*'): then every folder may hold it."""
    if "_" not in pattern:
        return None
    head = pattern.split("_", 1)[0]
    if not head or any(c in head for c in "*?["):
        return None
    return head


def feed_patterns(items):
    """--feeds items as fnmatch patterns: a plain prefix ('pq_', 'division_')
    matches every file it starts, so a workflow line or a job script's
    $RAW_PULL_ARGS needs no shell quoting; a '*', '?' or '[' is kept as given."""
    return [i if any(c in i for c in "*?[") else i + "*" for i in items or []]


def matches(rel, patterns):
    name = rel.replace(os.sep, "/")
    return any(fnmatch.fnmatchcase(name, p) for p in patterns)


def local_folders(raw=RAW):
    if not os.path.isdir(raw):
        return []
    return sorted(d for d in os.listdir(raw)
                  if os.path.isdir(os.path.join(raw, d)) and not d.startswith("."))


def make_tar(folder_path, out_path, rels=None):
    """Deterministic, uncompressed: sorted members, fixed mtime/owner. `rels`
    (sorted relative paths) writes only those: one part of a big folder."""
    with tarfile.open(out_path, "w") as tar:
        for rel in (rels if rels is not None else sorted(_files(folder_path))):
            full = os.path.join(folder_path, rel)
            info = tar.gettarinfo(full, arcname=rel)
            info.mtime = 0
            info.uid = info.gid = 0
            info.uname = info.gname = ""
            with open(full, "rb") as handle:
                tar.addfile(info, handle)


def plan_parts(folder_path, part_bytes=None, rels=None):
    """The folder's sorted files cut into runs whose tar stays under
    `part_bytes` (a 512-byte header and 512-byte blocks per member): one run
    for any folder that fits, as before. A single file over the limit is a run
    of its own, and the push refuses it."""
    limit = part_bytes or PART_BYTES
    parts, cur, used = [], [], 1024
    for rel in sorted(_files(folder_path) if rels is None else rels):
        size = os.path.getsize(os.path.join(folder_path, rel))
        cost = 512 + -(-size // 512) * 512
        if cur and used + cost > limit:
            parts.append(cur)
            cur, used = [], 1024
        cur.append(rel)
        used += cost
    if cur or not parts:
        parts.append(cur)
    return parts


def make_tars(folder_path, folder, tmp, part_bytes=None, rels=None, first=1):
    """-> [tar path per part], part `first` first, named as their assets.
    `rels`: only these files (an add-on to a published folder)."""
    out = []
    for i, rels in enumerate(plan_parts(folder_path, part_bytes, rels), first):
        path = os.path.join(tmp, asset_name(folder, i))
        make_tar(folder_path, path, rels)
        out.append(path)
    return out


def extract_union(tar_path, folder_path, written=None):
    """Unpack beneath the folder WITHOUT overwriting any local file: the
    merge for two runs that archived into the same day. Rejects members
    that would escape the folder.

    `written`: a set shared across the parts of ONE folder, unpacked in part
    order. A file an earlier part wrote in this same unpack is replaced by a
    later part's copy (an add-on may carry a newer version of a published
    file, 14 November 2026); a file that was here before is still never
    touched."""
    folder_path = os.path.abspath(folder_path)    # a relative path failed the escape check
    os.makedirs(folder_path, exist_ok=True)
    added = 0
    with tarfile.open(tar_path, "r") as tar:
        for m in tar.getmembers():
            if not m.isfile():
                continue
            dest = os.path.normpath(os.path.join(folder_path, m.name))
            if not dest.startswith(os.path.abspath(folder_path) + os.sep) and dest != os.path.abspath(folder_path):
                raise ValueError("tar member escapes the folder: {0}".format(m.name))
            replace = written is not None and m.name in written
            if os.path.exists(dest) and not replace:
                continue
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            src = tar.extractfile(m)
            with open(dest, "wb") as handle:
                shutil.copyfileobj(src, handle)
            if written is not None:
                written.add(m.name)
            if not replace:
                added += 1
    return added


def extract_matching(tar_path, folder_path, patterns, written=None):
    """extract_union for the members whose name matches one of `patterns`,
    and only those. -> {rel: bytes} of every matching member (unpacked now or
    already here). The folder is made only when something matches.
    `written` as extract_union's."""
    folder_path = os.path.abspath(folder_path)
    got = {}
    with tarfile.open(tar_path, "r") as tar:
        for m in tar.getmembers():
            if not m.isfile() or not matches(m.name, patterns):
                continue
            dest = os.path.normpath(os.path.join(folder_path, m.name))
            if not dest.startswith(folder_path + os.sep):
                raise ValueError("tar member escapes the folder: {0}".format(m.name))
            got[m.name] = m.size
            if os.path.exists(dest) and not (written is not None and m.name in written):
                continue
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with open(dest, "wb") as handle:
                shutil.copyfileobj(tar.extractfile(m), handle)
            if written is not None:
                written.add(m.name)
    return got


def local_sizes(path):
    return {rel.replace(os.sep, "/"): os.path.getsize(os.path.join(path, rel))
            for rel in _files(path)}


# -- sidecar and lineage -------------------------------------------------------

def load_sidecar(path=SIDECAR):
    if not os.path.exists(path):
        return {"folders": {}}
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle) or {}
    data.setdefault("folders", {})
    return data


def write_sidecar(data, path=SIDECAR):
    data["note"] = ("Derived state; the bytes live as release assets, one tar per "
                    "day folder. See tools/raw_state.py.")
    data["release"] = "{0} release {1}".format(REPO, TAG)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, sort_keys=True)
        handle.write("\n")


def _held():
    if not os.path.exists(PULLED):
        return {}
    try:
        with open(PULLED, encoding="utf-8") as handle:
            return json.load(handle) or {}
    except ValueError:
        return {}


def _hold(folder, digest):
    held = _held()
    held.setdefault(folder, [])
    if digest not in held[folder]:
        held[folder].append(digest)
    with open(PULLED, "w", encoding="utf-8") as handle:
        json.dump(held, handle)


def load_index():
    try:
        with open(INDEX, encoding="utf-8") as handle:
            data = json.load(handle)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_index(data):
    with open(INDEX, "w", encoding="utf-8") as handle:
        json.dump(data, handle)


def added_files(files, record, published_sha, held):
    """The files to send as an add-on, or None when the folder must go up
    whole. An add-on is safe only when this copy published the current
    digest itself (`record` names it and it is held), every file behind that
    digest is still here, and something is new or changed. A changed file
    goes up again in the add-on and the later part's copy wins (pull,
    tar_files): since 14 November 2026, when Brazil's two member lists,
    re-read with new bytes by every history-backfill step, sent the day
    folder whole six times in a night (360 MB)."""
    if not record or not published_sha or record.get("sha256") != published_sha:
        return None
    if published_sha not in (held or []):
        return None
    old = record.get("files") or {}
    if any(rel not in files for rel in old):
        return None
    new = sorted(rel for rel in files if old.get(rel) != files[rel])
    return new or None


def load_partial():
    if not os.path.exists(PARTIAL):
        return {}
    try:
        with open(PARTIAL, encoding="utf-8") as handle:
            return json.load(handle) or {}
    except ValueError:
        return {}


def save_partial(data):
    with open(PARTIAL, "w", encoding="utf-8") as handle:
        json.dump(data, handle, sort_keys=True)


def origin_sidecar():
    """data/raw.json as origin/main has it, or None if git cannot say."""
    try:
        subprocess.run(["git", "fetch", "--quiet", "origin", "main"], cwd=ROOT,
                       capture_output=True, timeout=120)
        out = subprocess.run(["git", "show", "origin/main:data/raw.json"], cwd=ROOT,
                             capture_output=True, text=True, timeout=60)
        if out.returncode:
            return None
        return (json.loads(out.stdout) or {}).get("folders") or {}
    except Exception:
        return None


def install_merge_driver():
    try:
        subprocess.run(["git", "config", "--local", "merge.raw-sidecar.name",
                        "per-folder union of the raw archive pointer"], cwd=ROOT,
                       capture_output=True, timeout=30)
        subprocess.run(["git", "config", "--local", "merge.raw-sidecar.driver",
                        "python3 tools/merge_raw_sidecar.py %O %A %B"], cwd=ROOT,
                       capture_output=True, timeout=30)
    except Exception as exc:
        print("  [warn] could not install the raw sidecar merge driver: {0}".format(exc))


# -- transport ------------------------------------------------------------------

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


def _api(path, tok, data=None, headers=None, method=None):
    req = urllib.request.Request(path if path.startswith("http") else API + path,
                                 data=data, method=method)
    req.add_header("Authorization", "Bearer " + tok)
    req.add_header("Accept", "application/vnd.github+json")
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    with urllib.request.urlopen(req, timeout=900) as resp:
        return resp.read()


def _release(tok):
    try:
        return json.loads(_api("/repos/{0}/releases/tags/{1}".format(REPO, TAG), tok))
    except urllib.error.HTTPError as exc:
        if exc.code != 404:
            raise
    body = json.dumps({"tag_name": TAG, "name": "Raw archive",
                       "body": "The collectors' raw payloads, one tar per day folder. "
                               "Derived state, not source: see tools/raw_state.py.",
                       "prerelease": True}).encode()
    return json.loads(_api("/repos/{0}/releases".format(REPO), tok, data=body, method="POST"))


def ensure_release():
    if have_gh():
        out = subprocess.run(["gh", "release", "create", TAG, "--repo", REPO, "--prerelease",
                              "--title", "Raw archive", "--notes",
                              "The collectors' raw payloads, one tar per day folder. Derived state."],
                             capture_output=True, text=True)
        if out.returncode and "already exists" not in (out.stderr or ""):
            print("gh release create: {0}".format(out.stderr.strip()))
        return True
    tok = token()
    if tok:
        _release(tok)
        return True
    return False


def release_asset_count():
    """How many assets the raw release holds, or None when it cannot be read."""
    try:
        if have_gh():
            out = subprocess.run(["gh", "api", "repos/{0}/releases/tags/{1}".format(REPO, TAG),
                                  "--jq", ".assets | length"],
                                 capture_output=True, text=True, timeout=120)
            return int(out.stdout.strip()) if out.returncode == 0 else None
        tok = token()
        return len(_release(tok).get("assets") or []) if tok else None
    except (OSError, ValueError, subprocess.SubprocessError, urllib.error.URLError):
        return None


def part_cap(assets):
    """The most parts a folder may gather: roomy_parts() while the release
    is known to have room, else MAX_PARTS."""
    if assets is not None and assets < RELEASE_ASSET_ROOM:
        return max(MAX_PARTS, roomy_parts())
    return MAX_PARTS


DOWNLOAD_STALL_S = 180      # no byte for this long: the connection is dead, try again
DOWNLOAD_MAX_S = 3600       # and no single try runs longer than this


def _gh_download_guarded(cmd, dest, stall_s=None, max_s=None, poll_s=5):
    """Run a `gh release download` and kill it when the file stops growing.

    A STALL, NOT A TOTAL (29 November 2026). A stalled download held sd-weekly
    for its whole 45-minute limit on 26 November, so each try got a flat 300 s;
    but the archive's tars run to 1.65 GB (raw-2026-10-23.tar), and on 30 November
    three 300 s tries each killed a download that was still moving, failing
    prov-weekly. gh writes the output as it receives it, so the file's size is
    the progress: no growth for `stall_s` is a dead connection, and only then
    is the try cut. Returns the CompletedProcess; raises TimeoutExpired."""
    stall_s = DOWNLOAD_STALL_S if stall_s is None else stall_s
    max_s = DOWNLOAD_MAX_S if max_s is None else max_s
    started = time.monotonic()
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    last_size, last_move = -1, started
    while True:
        try:
            stdout, stderr = proc.communicate(timeout=poll_s)
            return subprocess.CompletedProcess(cmd, proc.returncode, stdout, stderr)
        except subprocess.TimeoutExpired:
            pass
        now = time.monotonic()
        try:
            size = os.path.getsize(dest)
        except OSError:
            size = 0
        if size != last_size:
            last_size, last_move = size, now
        why = None
        if now - last_move > stall_s:
            why = "no progress for {0} s at {1} MB".format(stall_s, size // 1000000)
        elif now - started > max_s:
            why = "over {0} s".format(max_s)
        if why:
            proc.kill()
            proc.communicate()
            raise subprocess.TimeoutExpired(cmd, now - started, output=why)


def download_asset(folder, dest, part=1):
    """-> True if the tar landed at dest, False if there is no such asset."""
    name = asset_name(folder, part)
    if have_gh():
        # A GitHub 5xx on one asset failed the whole Senedd weekly on 8 Oct
        # 2026 (HTTP 500 on raw-2026-09-29.tar): retry server errors, never
        # a missing asset.
        for attempt in range(3):
            try:
                out = _gh_download_guarded(["gh", "release", "download", TAG, "--repo", REPO,
                                            "--pattern", name, "--output", dest, "--clobber"], dest)
            except subprocess.TimeoutExpired as exc:
                if attempt == 2:
                    raise RuntimeError("gh download of {0} stalled or overran three times ({1})".format(
                        name, exc.output or exc))
                time.sleep(10 * (attempt + 1))
                continue
            if not out.returncode:
                return True
            err = (out.stderr or "").lower()
            if "no assets match" in err or "release not found" in err or "not found" in err:
                return False
            if not any("http {0}".format(c) in err for c in (500, 502, 503, 504)) or attempt == 2:
                break
            time.sleep(10 * (attempt + 1))
        raise RuntimeError("gh download failed for {0}: {1}".format(name, out.stderr.strip()))
    tok = token()
    if not tok:
        raise RuntimeError("no gh and no github_token in config/secrets.yaml")
    rel = _release(tok)
    asset = next((a for a in rel.get("assets") or [] if a["name"] == name), None)
    if not asset:
        return False
    blob = _api(asset["url"], tok, headers={"Accept": "application/octet-stream"})
    with open(dest, "wb") as handle:
        handle.write(blob)
    return True


def upload_asset(folder, tar_path, part=1):
    name = asset_name(folder, part)
    if have_gh():
        out = subprocess.run(["gh", "release", "upload", TAG, tar_path + "#" + name, "--repo", REPO,
                              "--clobber"], capture_output=True, text=True)
        if out.returncode:
            raise RuntimeError("gh upload failed for {0}: {1}".format(name, out.stderr.strip()))
        return
    tok = token()
    rel = _release(tok)
    for a in rel.get("assets") or []:
        if a["name"] == name:
            _api("/repos/{0}/releases/assets/{1}".format(REPO, a["id"]), tok, method="DELETE")
    with open(tar_path, "rb") as handle:
        _api(rel["upload_url"].split("{")[0] + "?name=" + name, tok, data=handle.read(),
             method="POST", headers={"Content-Type": "application/octet-stream"})


def delete_asset(name):
    """Best effort: a part a smaller re-publish no longer needs. A pull reads
    only the parts its sidecar entry names, so one left behind is harmless."""
    try:
        if have_gh():
            subprocess.run(["gh", "release", "delete-asset", TAG, name, "--repo", REPO, "--yes"],
                           capture_output=True, text=True)
            return
        tok = token()
        if not tok:
            return
        for a in _release(tok).get("assets") or []:
            if a["name"] == name:
                _api("/repos/{0}/releases/assets/{1}".format(REPO, a["id"]), tok, method="DELETE")
    except Exception:                                   # noqa: BLE001 - housekeeping only
        pass


def download_parts(folder, parts, tmp):
    """-> [tar path per part], or None when part 1 is not published. A later
    part missing is an error: the folder would come down incomplete."""
    out = []
    for part in range(1, parts + 1):
        dest = os.path.join(tmp, asset_name(folder, part))
        got = download_asset(folder, dest) if part == 1 else download_asset(folder, dest, part=part)
        if not got:
            for p in out:
                if os.path.exists(p):
                    os.remove(p)
            if part == 1:
                return None
            raise ValueError("{0}: part {1} of {2} is not published; the folder is left as it "
                             "was.".format(folder, part, parts))
        out.append(dest)
    return out


# -- pull / push ------------------------------------------------------------------

def recent_folders(names, since_days, today=None):
    """-> (kept, skipped): the day folders dated today or in the `since_days`
    UTC days before it (a later date is kept too: a clock ahead of ours).
    Folders not named as a date (member-photos, probes) are skipped: a
    collector's cache is today's folder (src/http.py _from_todays_archive);
    a job that reads an undated folder or older payloads names them with
    --include and --feeds (select()).

    (24 October 2026: mx-weekly GitHub half ran out of disk.) Run
    40116859340 died in this pull with Errno 28: the archive is 7.7 GB in 78
    folders and the half needs one of them."""
    today = today or datetime.datetime.utcnow().date()
    first = today - datetime.timedelta(days=since_days)
    kept, skipped = [], []
    for name in names:
        try:
            day = datetime.date.fromisoformat(name)
        except ValueError:
            day = None
        (kept if day is not None and day >= first else skipped).append(name)
    return kept, skipped


def select(side, since_days=None, include=None, feeds=None, today=None):
    """-> (whole, filtered, skipped) over the sidecar's folders.

    whole: every folder without --since-days; with it, the recent day folders
    plus the --include ones. filtered: with --feeds, each other folder that
    may hold one of the feeds (its index says so, or it has no index yet).
    skipped: the rest, left published as they are.
    (24 October 2026: Chris, "Apply all these fixes".)"""
    names = sorted(side)
    if since_days is None:
        return names, [], []
    whole, rest = recent_folders(names, since_days, today=today)
    include = set(include or [])
    whole += [n for n in rest if n in include]
    rest = [n for n in rest if n not in include]
    filtered, skipped = [], []
    wanted = [pattern_feed(p) for p in feeds or []]
    for name in rest:
        if not feeds:
            skipped.append(name)
            continue
        index = (side.get(name) or {}).get("feeds")
        if index is None or None in wanted or set(wanted) & set(index):
            filtered.append(name)
        else:
            skipped.append(name)
    return sorted(whole), filtered, skipped


def disk_free_line(path=ROOT):
    try:
        usage = shutil.disk_usage(path)
    except OSError:
        return "disk: unknown"
    return "disk: {0:.1f} GB free of {1:.1f} GB".format(usage.free / 1e9, usage.total / 1e9)


def print_df(log=print):
    """`df -h` on a GitHub-hosted runner after a pull, so every job's log says
    how much room the archive left (24 October 2026: Chris, "Apply all these
    fixes"). Elsewhere the one-line disk_free_line() is enough."""
    if not os.environ.get("GITHUB_ACTIONS") or not shutil.which("df"):
        return
    try:
        out = subprocess.run(["df", "-h", ROOT], capture_output=True, text=True, timeout=30)
        for line in (out.stdout or "").splitlines():
            log("  " + line)
    except Exception:
        pass


def _fetch_verified(folder, meta, tmp, log):
    """-> the downloaded tars' paths (one per part), verified together against
    the sidecar; None when the release has no asset; raises ValueError on a
    digest mismatch (the tars are removed first)."""
    dest = download_parts(folder, parts_of(meta), tmp)
    if dest is None:
        log("  {0}: sidecar names it but the release has no asset -- left as is".format(folder))
        return None
    # Verify the ASSET against the pointer, never the union: a laptop
    # may hold a same-named payload fetched at another time whose
    # gzip header differs while the JSON inside is identical, and on
    # 2026-09-07 that read as a "mismatch" on a perfectly good asset.
    got = tar_digest(dest)
    if got != meta["sha256"]:
        for p in dest:
            os.remove(p)
        raise ValueError("SHA MISMATCH on {0}: sidecar {1}, asset {2}. Refusing to trust it; the "
                         "folder is left as it was.".format(folder, meta["sha256"][:12], got[:12]))
    return dest


def seed_holds(seed, folder, sha, files):
    """True when the seed copy of the archive holds the published digest of
    `folder` and at least its published file count: it unpacked or published
    that content and has only added files since (16 December 2026: today's
    folder moves with every save, so the writers' copy was never EXACTLY the
    published digest, and each collect lane downloaded the whole 2.7 GB day
    from GitHub, up to 40 minutes for a Canada job, while the writers' clone
    beside it held all of it). A folder the seed holds only in part (a --feeds
    pull, or trimmed by RAW_KEEP_DAYS) never counts."""
    base = os.path.dirname(seed)
    try:
        with open(os.path.join(base, os.path.basename(PULLED)), encoding="utf-8") as handle:
            seed_held = json.load(handle) or {}
    except (OSError, ValueError):
        return False
    if sha not in (seed_held.get(folder) or []):
        return False
    try:
        with open(os.path.join(base, os.path.basename(PARTIAL)), encoding="utf-8") as handle:
            if folder in (json.load(handle) or {}):
                return False
    except (OSError, ValueError):
        pass
    src = os.path.join(seed, folder)
    return sum(len(f) for _r, _d, f in os.walk(src)) >= int(files or 0)


def _seed_superset(src, path):
    """Clone every seed file this copy lacks (never overwriting one); True
    when each seed file is now here at the seed's size, or was here already."""
    os.makedirs(path, exist_ok=True)
    # APFS clones on the Mini; elsewhere (or for a file the writers added
    # mid-copy) each missing file is copied by hand.
    subprocess.run(["cp", "-c", "-R", "-n", src + "/.", path + "/"],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for rel in _files(src):
        dst = os.path.join(path, rel)
        if os.path.exists(dst):
            continue
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        try:
            shutil.copy2(os.path.join(src, rel), dst)
        except OSError:
            return False
    return True


def _seed_folder(seed, folder, sha, path, seed_cache, cache, files=0):
    """Copy a folder from another local copy of the archive instead of
    downloading it (27 November 2026, Chris: "Find efficiencies so it can
    deploy below the current 60 minute limit"). The Mini's deploy lane pulled
    its 9 changed day folders from GitHub every morning, 11 to 53 minutes,
    while the writers' clone on the same SSD already held them. Only a seed
    folder whose content is exactly the published digest is used; its files
    are APFS clones (no extra disk) where the volume allows, and a local file
    is never overwritten, as with a downloaded tar. True when every published
    file is now here: as published, or as this copy already had it (28
    November 2026: two files the deploy lane wrote itself differed from the
    published bytes, so the seed gave up and the 570 MB folder came down from
    GitHub, 20 minutes, only for the download to leave those two as they were
    too)."""
    src = os.path.join(seed, folder)
    if not os.path.isdir(src):
        return False
    if seed_holds(seed, folder, sha, files):
        return _seed_superset(src, path)
    want = file_shas(src, seed_cache)
    if digest_of(want, src)[0] != sha:
        return False
    before = set(_files(path)) if os.path.isdir(path) else set()
    os.makedirs(path, exist_ok=True)
    ok = subprocess.run(["cp", "-c", "-R", "-n", src + "/.", path + "/"],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
    if not ok:
        for rel in want:
            dst = os.path.join(path, rel)
            if not os.path.exists(dst):
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(os.path.join(src, rel), dst)
    # A clone or a copy of a seed file is that file's bytes: its sha is the
    # seed's, recorded in this copy's stat cache instead of hashing the folder
    # again (28 November 2026, Chris: "Do all 5": re-hashing each freshly
    # copied 80,000-file day folder was about half the seed's time). A size
    # that differs from the seed's means the copy did not happen: not current.
    for rel, digest in want.items():
        dst = os.path.join(path, rel)
        if rel in before:
            if not os.path.exists(dst):
                return False
            continue
        try:
            st, src_st = os.stat(dst), os.stat(os.path.join(src, rel))
            dst = os.path.join(os.path.realpath(path), rel)   # the cache's key (file_shas)
        except OSError:
            return False
        if st.st_size != src_st.st_size:
            return False
        if cache is not None:
            cache[dst] = [st.st_size, st.st_mtime_ns, digest]
    return True


def pull(log=print, since_days=None, today=None, include=None, feeds=None, seed=None):
    install_merge_driver()
    side = load_sidecar()["folders"]
    if not side:
        log("no published raw archive yet ({0} local folder(s)); this run's push publishes "
            "the first assets.".format(len(local_folders())))
        return 0
    if not have_gh() and not token():
        log("CANNOT PULL: no gh and no github_token in config/secrets.yaml. The working copy "
            "of data/raw is left as it is -- it may be STALE.")
        return 1
    os.makedirs(RAW, exist_ok=True)
    fetched = kept = 0
    feeds = feed_patterns(feeds)
    whole, filtered, skipped = select(side, since_days, include, feeds, today=today)
    if since_days is not None:
        missing = sorted(set(include or []) - set(side))
        if missing:
            log("  --include: {0} not published; nothing to pull for it".format(", ".join(missing)))
        log("  --since-days {0}: {1} folder(s) whole, {2} filtered to {3}, {4} not pulled; a "
            "push leaves their published copies as they are".format(
                since_days, len(whole), len(filtered), ",".join(feeds or []) or "no feeds",
                len(skipped)))
    partial = load_partial()
    keep_days = keep_days_env()
    partial_files = 0
    # THE STAT CACHE ON A PULL TOO (27 November 2026). Deciding a folder was
    # current re-read and hashed every file of every folder, 20 GB on the
    # Mini, about 5 minutes even when nothing had changed; a push already
    # trusted size and mtime (file_shas). Losing it costs one full hash.
    cache = load_stat_cache()
    seed = seed or os.environ.get("RAW_PULL_SEED") or None
    if seed:
        seed = os.path.realpath(seed)
    if seed and seed == os.path.realpath(RAW):
        seed = None
    # Loaded only when a folder needs the seed (29 November 2026): it is the
    # writers' 1.2 million entries, read on every pull for one folder or none.
    seed_cache = None
    clock = {"seed": 0.0, "download": 0.0}
    t_pull = time.time()
    seeded = 0
    held = _held()
    mismatched = []
    tmp = scratch_dir("raw-pull-")
    try:
        for folder in whole + filtered:
            meta = side[folder]
            path = os.path.join(RAW, folder)
            if os.path.islink(path):
                kept += 1       # a collect lane's link to the writers' copy (tools/mini_run.sh)
                continue
            if keep_days is not None and is_pruned(partial.get(folder), meta["sha256"], path):
                kept += 1                               # trimmed here on purpose: stays so
                continue
            # HELD IS CURRENT (27 November 2026). A folder unpacked at this
            # published digest, still holding at least its published file count,
            # is current even when its own digest differs: the difference is
            # files only this copy has (the deploy's own payloads, one file in
            # 2026-11-24's 134,168), which a download never removes. Each pull
            # fetched such folders again, whole.
            if (os.path.isdir(path) and meta["sha256"] in (held.get(folder) or [])
                    and folder not in partial
                    and sum(len(f) for _r, _d, f in os.walk(path)) >= int(meta.get("files") or 0)):
                kept += 1
                continue
            if os.path.isdir(path) and digest_of(file_shas(path, cache), path)[0] == meta["sha256"]:
                kept += 1
                _hold(folder, meta["sha256"])
                partial.pop(folder, None)
                continue
            if seed and folder not in filtered:
                t0 = time.time()
                if seed_cache is None:
                    seed_cache = load_stat_cache(os.path.join(os.path.dirname(seed),
                                                              os.path.basename(STAT_CACHE)))
                ok = _seed_folder(seed, folder, meta["sha256"], path, seed_cache, cache,
                                  files=meta.get("files") or 0)
                clock["seed"] += time.time() - t0
            else:
                ok = False
            if ok:
                seeded += 1
                fetched += 1
                _hold(folder, meta["sha256"])
                partial.pop(folder, None)
                continue
            t_dl = time.time()
            try:
                dest = _fetch_verified(folder, meta, tmp, log)
            except ValueError as exc:
                # ONE BAD FOLDER IS A GAP, NOT THE RUN'S (13 November 2026). On
                # 8 November the Germany weekly stopped 45 seconds in because
                # member-photos' asset and sidecar disagreed (an upload read
                # between its asset and its pointer commit), and with no GitHub
                # schedule behind it Germany went a fortnight without a run. The
                # folder is left as it was and not held, so a push merges the
                # published copy in before it uploads anything (never a clobber).
                log("  [gap] {0}; the rest of the archive is pulled".format(exc))
                mismatched.append(folder)
                continue
            if dest is None:
                continue
            try:
                if folder in filtered:
                    got, written = {}, set()
                    for part in dest:
                        got.update(extract_matching(part, path, feeds, written))
                    if got:
                        rec = partial.get(folder)
                        if rec and rec.get("sha256") == meta["sha256"]:
                            got = dict(rec.get("files") or {}, **got)
                        partial[folder] = {"sha256": meta["sha256"], "files": got}
                        partial_files += len(got)
                else:
                    # The published tar is the union of everything anyone archived;
                    # local files that are not in it (this run's own new payloads,
                    # or a laptop's) stay, because nothing here deletes or overwrites.
                    written = set()
                    for part in dest:
                        extract_union(part, path, written)
                    partial.pop(folder, None)
            finally:
                # Each tar goes as soon as it is unpacked (24 October 2026:
                # mx-weekly GitHub half ran out of disk): every tar used to
                # wait in tmp until the end, so a full pull held the archive
                # twice, 15 GB of a runner's ~14 GB free.
                for part in dest:
                    if os.path.exists(part):
                        os.remove(part)
                clock["download"] += time.time() - t_dl
            if folder not in filtered:
                # Never for a folder held in part: a push trusts a held digest
                # and would publish the part over the whole.
                _hold(folder, meta["sha256"])
            fetched += 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        t_loop = time.time() - t_pull
        t_save = time.time()
        if partial or os.path.exists(PARTIAL):
            save_partial(partial)
        try:
            save_stat_cache(cache)
        except OSError:
            pass
        # Where a pull's time goes (29 November 2026: 379 s for one changed
        # folder, which a hand timing of the parts could not account for).
        log("  pull time: {0:.0f}s checking folders, {1:.0f}s copying from the local archive, "
            "{2:.0f}s downloading, {3:.0f}s saving the file list".format(
                t_loop - clock["seed"] - clock["download"], clock["seed"], clock["download"],
                time.time() - t_save))
    if seed:
        log("  {0} folder(s) copied from the local archive at {1} instead of "
            "downloaded".format(seeded, seed))
    log("raw archive pulled: {0} folder(s) fetched, {1} already current, {2} local folder(s)"
        "{3}; {4}.".format(fetched, kept, len(local_folders()),
                            ", {0} file(s) held from older folders by feed".format(partial_files)
                            if filtered else "", disk_free_line()))
    if mismatched:
        log("  [gap] {0} folder(s) not pulled (asset and sidecar disagree): {1}; the next "
            "pull tries again".format(len(mismatched), ", ".join(mismatched)))
    print_df(log)
    return 0


def _tar_names_of(blob):
    """Member names of a tar held in memory (tests)."""
    with tarfile.open(fileobj=io.BytesIO(blob), mode="r") as tar:
        return [m.name for m in tar.getmembers() if m.isfile()]


def _tar_names(tar_path):
    with tarfile.open(tar_path, "r") as tar:
        return [m.name for m in tar.getmembers() if m.isfile()]


def tar_files(tar_paths):
    """{member name: sha256} over a tar's files (or every part's): the file
    set an asset holds, independent of any local file."""
    if isinstance(tar_paths, str):
        tar_paths = [tar_paths]
    out = {}
    for tar_path in tar_paths:
        with tarfile.open(tar_path, "r") as tar:
            for m in tar.getmembers():
                if not m.isfile():
                    continue
                fh = hashlib.sha256()
                src = tar.extractfile(m)
                for chunk in iter(lambda: src.read(1 << 20), b""):
                    fh.update(chunk)
                out[m.name] = fh.hexdigest()
    return out


def map_digest(files):
    """digest_of's digest for a {rel: sha} map, without reading any file."""
    h = hashlib.sha256()
    for rel in sorted(files):
        h.update(rel.encode("utf-8") + b"\0" + files[rel].encode() + b"\n")
    return h.hexdigest()


def tar_digest(tar_paths):
    """The same content digest folder_digest() gives, computed from a tar's
    members (or every part's, for a folder published in parts; a later part's
    copy of a file wins, as on a pull): what the ASSET holds, independent of
    any local file."""
    return map_digest(tar_files(tar_paths))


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


def push(log=print, only=None):
    """only: day folder names to consider; None publishes every changed one."""
    if os.environ.get("MINI_CHAIN_DEFER") == "1":
        log("raw archive publish deferred to the end of the chain")
        return 0
    if os.environ.get("COLLECT_PHASE") == "collect":
        # tools/collect_stage.py stages the files; the save phase publishes them.
        log("raw archive publish deferred: collect phase; the save phase publishes it")
        return 0
    # Never a collect lane's link to the writers' copy (tools/mini_run.sh).
    folders = [f for f in local_folders() if not os.path.islink(os.path.join(RAW, f))]
    if only is not None:
        # The deploy names the folders its build wrote into (20 November
        # 2026): the rest may differ from the published copies in ways this
        # job did not cause, and re-sending them whole cost ~1.3 GB a run.
        folders = [f for f in folders if f in set(only)]
    if not folders:
        log("no raw folders to publish under {0}".format(RAW))
        return 0
    if not ensure_release():
        log("CANNOT PUSH: no gh and no github_token in config/secrets.yaml.")
        return 1
    side = load_sidecar()
    theirs = origin_sidecar()
    if theirs is None:
        log("  [warn] could not read origin/main's raw sidecar; publishing without the "
            "moved-under-you check.")
        theirs = {}
    held = _held()
    cap = part_cap(release_asset_count()) if roomy_parts() > MAX_PARTS else MAX_PARTS
    partial = load_partial()
    index = load_index()
    stats = load_stat_cache()
    published = unchanged = merged = oversized = indexed = part_kept = addons = 0
    moved_record = {}     # {folder: the published file set}, for a folder merged this run
    now = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    run = os.environ.get("GITHUB_RUN_ID") and "run " + os.environ["GITHUB_RUN_ID"] or "local"
    tmp = scratch_dir("raw-push-")
    try:
        for folder in folders:
            path = os.path.join(RAW, folder)
            current = (side["folders"].get(folder) or {}).get("sha256")
            remote = (theirs.get(folder) or {}).get("sha256")
            published_sha = remote or current
            # A FOLDER HELD IN PART (a --feeds pull, 24 October 2026: Chris,
            # "Apply all these fixes") is exactly what was unpacked from the
            # published copy: nothing to publish, and uploading it would
            # replace the whole with the part. A file this run added (or one
            # that differs) sends it down the ordinary path below, which
            # merges the published copy in first.
            rec = partial.get(folder)
            if (rec and published_sha and rec.get("sha256") == published_sha
                    and local_sizes(path) == rec.get("files")):
                part_kept += 1
                continue
            files = file_shas(path, stats)
            digest, n, size = digest_of(files, path)
            if n == 0:
                continue
            # MERGE BEFORE EVERY UPLOAD OF A FOLDER THAT IS ALREADY PUBLISHED
            # (3 October 2026), not only when it moved since our pull. A pull
            # fetches only changed folders, so a folder this checkout created
            # under the same date never received the published files -- and
            # uploading it REPLACED them: 577 CI files of 2026-09-29 were
            # clobbered by a laptop folder of 3,121 before this was caught.
            # The only safe skip is a copy this checkout itself published.
            # A TRIMMED folder (LOCAL RETENTION) is never a superset of what
            # this checkout published, so it always merges first: uploading
            # it as it stands would replace the whole with the history feeds.
            if (published_sha and digest != published_sha
                    and (published_sha not in held.get(folder, [])
                         or (rec and rec.get("pruned")))):
                meta = theirs.get(folder) if remote else side["folders"].get(folder)
                try:
                    dest = download_parts(folder, parts_of(meta), tmp)
                except ValueError as exc:
                    log("  [gap] {0}; NOT uploading, so it is not replaced".format(exc))
                    continue
                if dest is not None:
                    # The exact file set behind the published digest, read
                    # from the parts just downloaded: with it the files only
                    # this copy holds go up as an add-on, not the folder
                    # whole (13 November 2026, Chris: "I do still want that
                    # fix": after GitHub's US-weekly half republished the
                    # day's folder, every Mini push sent it whole, 7 runs
                    # and 453 MB in an afternoon).
                    theirs_files = tar_files(dest)
                    if map_digest(theirs_files) == published_sha:
                        moved_record[folder] = {"sha256": published_sha, "files": theirs_files}
                    added, written = 0, set()
                    for part in dest:
                        added += extract_union(part, path, written)
                        os.remove(part)
                    if added or remote != current:
                        log("  {0}: merged {1} published file(s) in before uploading".format(
                            folder, added))
                    merged += 1
                    files = file_shas(path, stats)
                    digest, n, size = digest_of(files, path)
                else:
                    log("  [gap] {0}: could not download the published copy to merge; "
                        "NOT uploading, so it is not replaced".format(folder))
                    continue
            if remote and digest == remote and remote != current:
                # Nothing here beyond what another writer published: adopt its
                # entry rather than upload the same content again.
                side["folders"][folder] = dict(theirs[folder])
                index[folder] = {"sha256": digest, "files": files}
                _hold(folder, digest)
                unchanged += 1
                continue
            if digest == current and digest == (remote or current):
                unchanged += 1
                # This copy IS the published content, so its files are the
                # set behind the digest: the next push can send add-ons.
                if (index.get(folder) or {}).get("sha256") != digest:
                    index[folder] = {"sha256": digest, "files": files}
                # The per-folder feed index (--feeds pulls read it) for an
                # entry published before it existed: this copy IS the
                # published content, so its feeds are the asset's.
                if "feeds" not in side["folders"][folder]:
                    side["folders"][folder]["feeds"] = folder_feeds(path)
                    indexed += 1
                continue
            # AN ADD-ON when only new files arrived since this copy's own
            # publish: they go up as the next part, and the parts already
            # there stay. Otherwise the folder goes up whole, as before.
            # The part count of the entry that names the PUBLISHED digest
            # (origin's when it has one), never a larger stale count: an
            # add-on numbered past the real last part would leave a gap no
            # pull can fill.
            have = parts_of(theirs.get(folder) if remote else side["folders"].get(folder))
            if folder in moved_record:
                # Merged from another writer's copy: every published file is
                # here (the merge never overwrites, so a local file that
                # differs keeps its own content and goes up in the add-on).
                new = added_files(files, moved_record[folder], published_sha, [published_sha])
            else:
                new = added_files(files, index.get(folder), published_sha, held.get(folder))
            addon = new is not None and have + len(plan_parts(path, None, new)) <= cap
            if addon:
                tars = make_tars(path, folder, tmp, rels=new, first=have + 1)
            else:
                tars = make_tars(path, folder, tmp)
            # GITHUB REFUSES A RELEASE ASSET OF 2 GiB OR MORE (2 October 2026,
            # before the provincial speeches backfill: Alberta alone archives
            # ~1.2 GB of PDFs, and every run of one UTC day shares a folder).
            # An upload with --clobber replaces the published copy, so an
            # oversized tar is never sent: the published copy stays, the
            # sidecar keeps its entry, and the push fails loudly. Pace the
            # backfills (one big province a UTC day) rather than raise this.
            # Since 11 November 2026 a big folder goes up in parts
            # (PART_BYTES), so only a single FILE over the ceiling stops it.
            big = max(os.path.getsize(t) for t in tars)
            if big > ASSET_LIMIT:
                log("  [gap] {0}: one part is {1:.2f} GB (a single file over the {2:.1f} GB "
                    "release-asset ceiling); NOT uploading, so the published copy is not "
                    "replaced.".format(folder, big / 1e9, ASSET_LIMIT / 1e9))
                for t in tars:
                    os.remove(t)
                oversized += 1
                continue
            # LOOK AGAIN BEFORE REPLACING ANYTHING (11 December 2026). Packing
            # and the uploads before this one can take many minutes, and jobs
            # with lanes of their own publish meanwhile. A whole upload then
            # deleted the parts a concurrent add-on had counted on: 10 parts
            # each of 2026-11-26 and 2026-12-07 went missing that way.
            latest = origin_sidecar()
            if latest is not None and theirs and \
                    (latest.get(folder) or {}).get("sha256") != remote:
                log("  [gap] {0}: another job published it while this one was packing; left "
                    "for the next push".format(folder))
                for t in tars:
                    os.remove(t)
                continue
            first = have + 1 if addon else 1
            for i, t in enumerate(tars, first):
                if i == 1:
                    upload_asset(folder, t)
                else:
                    upload_asset(folder, t, part=i)
                os.remove(t)
            total = first - 1 + len(tars)
            if not addon:
                before = max(parts_of(side["folders"].get(folder)), parts_of(theirs.get(folder)))
                for extra in range(len(tars) + 1, before + 1):
                    delete_asset(asset_name(folder, extra))
            side["folders"][folder] = {"sha256": digest, "files": n, "bytes": size,
                                       "published_utc": now, "published_by": run,
                                       "feeds": folder_feeds(path)}
            if total > 1:
                side["folders"][folder]["parts"] = total
            if addon:
                sent = sum(os.path.getsize(os.path.join(path, r)) for r in new)
                log("  {0}: added {1} new file(s), {2:.1f} MB, as part {3}".format(
                    folder, len(new), sent / 1e6, total))
                addons += 1
            elif len(tars) > 1:
                log("  {0}: published in {1} parts".format(folder, len(tars)))
            index[folder] = {"sha256": digest, "files": files}
            partial.pop(folder, None)
            _hold(folder, digest)
            published += 1
            log("  {0}: published ({1} files, {2:.1f} MB)".format(folder, n, size / 1e6))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        try:
            save_stat_cache(stats)
        except OSError as exc:
            log("  [warn] could not save the raw file cache: {0}".format(exc))
    write_sidecar(side)
    save_index({k: v for k, v in index.items() if k in side["folders"]})
    keep_days = keep_days_env()
    if keep_days is not None:
        prune_local(side["folders"], partial, keep_days, log=log)
    if partial or os.path.exists(PARTIAL):
        save_partial(partial)
    log("raw archive published: {0} folder(s) uploaded ({5} as add-ons), {1} unchanged, "
        "{2} merged{3}{4}; sidecar written -- COMMIT IT so the repo records this state.".format(
            published, unchanged, merged,
            ", {0} held in part left as published".format(part_kept) if part_kept else "",
            ", {0} indexed".format(indexed) if indexed else "", addons))
    if oversized:
        log("RAW ARCHIVE INCOMPLETE: {0} folder(s) over the asset ceiling were not "
            "published.".format(oversized))
        return 1
    return 0


def fill_parts(folder, log=print):
    """Publish the parts a folder's sidecar entry counts and the release lost,
    from this copy, which must hold exactly the published content. Nothing
    published is replaced or deleted: the files no surviving part holds go
    into the missing numbers (a file already there stands in where there are
    more numbers than files). A file only the release holds is unpacked here
    first, and the sidecar's entry is rewritten to the whole. Returns 0 when
    the folder is whole again."""
    meta = (origin_sidecar() or {}).get(folder)
    path = os.path.join(RAW, folder)
    if not meta or not os.path.isdir(path):
        log("  {0}: not published, or not here".format(folder))
        return 1
    files = file_shas(path)
    if digest_of(files, path)[0] != meta["sha256"]:
        log("  {0}: this copy is not the published content; nothing sent".format(folder))
        return 1
    tmp = scratch_dir("raw-fill-")
    try:
        have, lost = {}, []
        for part in range(1, parts_of(meta) + 1):
            dest = os.path.join(tmp, asset_name(folder, part))
            got = download_asset(folder, dest) if part == 1 else download_asset(folder, dest, part=part)
            if got:
                have[part] = tar_files(dest)
                if any(rel not in files for rel in have[part]):
                    extract_union(dest, path)
                os.remove(dest)
            else:
                lost.append(part)
        if not lost:
            log("  {0}: every part is published".format(folder))
            return 0
        if 1 in lost:
            log("  {0}: part 1 is missing; nothing sent".format(folder))
            return 1
        union = {}
        for part in sorted(have):
            union.update(have[part])
        added = set(union) - set(files)
        files = file_shas(path)
        need = sorted(rel for rel in files if union.get(rel) != files[rel])
        # A missing part comes before the surviving ones, which win on a pull.
        late = [rel for rel in need if any(rel in have[p] for p in have if p > lost[0])]
        if late or len(plan_parts(path, None, need)) > 1:
            log("  {0}: {1} file(s) a later part would hide; nothing sent".format(folder, len(late)))
            return 1
        for i, part in enumerate(lost):
            rels = need if i == 0 and need else [sorted(files)[0]]
            dest = os.path.join(tmp, asset_name(folder, part))
            make_tar(path, dest, rels)
            upload_asset(folder, dest, part=part)
            os.remove(dest)
        if added:
            side = load_sidecar()
            digest, n, size = digest_of(files, path)
            side["folders"][folder] = dict(meta, sha256=digest, files=n, bytes=size,
                                           feeds=folder_feeds(path))
            write_sidecar(side)
            _hold(folder, digest)
        log("  {0}: {1} lost part(s) published again, holding {2} file(s); {3} file(s) only the "
            "release had unpacked here".format(folder, len(lost), len(need), len(added)))
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def keep_days_env(environ=None):
    """RAW_KEEP_DAYS as a whole number of days, or None (retention off)."""
    value = ((os.environ if environ is None else environ).get("RAW_KEEP_DAYS") or "").strip()
    if not value:
        return None
    try:
        n = int(value)
    except ValueError:
        return None
    return n if n >= 1 else None


def is_pruned(rec, published_sha, path):
    """A folder this copy trimmed, still exactly as trimmed, of the digest
    still published."""
    return bool(rec and rec.get("pruned") and rec.get("sha256") == published_sha
                and os.path.isdir(path) and local_sizes(path) == rec.get("files"))


def prune_local(published, partial, keep_days, today=None, log=print, raw=None):
    """Trim each fully published day folder older than keep_days to the
    KEEP_FEEDS files (LOCAL RETENTION in the docstring). Records each in
    `partial` (the caller saves it). Returns (folders trimmed, bytes freed)."""
    raw = raw or RAW
    today = today or datetime.date.today()
    cutoff = today - datetime.timedelta(days=keep_days)
    keep = feed_patterns(KEEP_FEEDS)
    trimmed = freed = 0
    for folder in local_folders(raw):
        try:
            day = datetime.date.fromisoformat(folder)
        except ValueError:
            continue                                    # undated: member-photos and the like
        if day >= cutoff or folder in KEEP_FOLDERS:
            continue
        sha = (published.get(folder) or {}).get("sha256")
        path = os.path.join(raw, folder)
        rec = partial.get(folder)
        if not sha or (rec and rec.get("sha256") == sha):
            continue                                    # unpublished, or already held in part
        if folder_digest(path)[0] != sha:
            log("  [retention] {0}: not as published; kept whole until a push sends it".format(folder))
            continue
        for rel in list(_files(path)):
            if matches(rel, keep):
                continue
            full = os.path.join(path, rel)
            freed += os.path.getsize(full)
            os.remove(full)
        partial[folder] = {"sha256": sha, "files": local_sizes(path), "pruned": today.isoformat()}
        trimmed += 1
    if trimmed:
        log("  retention: {0} day folder(s) older than {1} days trimmed to the history feeds, "
            "{2:.2f} GB freed here (the release keeps them whole)".format(
                trimmed, keep_days, freed / 1e9))
    return trimmed, freed


def since_days_arg(argv):
    """`--since-days N` -> N (an int >= 0), absent -> None."""
    if "--since-days" not in argv:
        return None
    i = argv.index("--since-days")
    try:
        n = int(argv[i + 1])
    except (IndexError, ValueError):
        raise SystemExit("--since-days needs a whole number of days")
    if n < 0:
        raise SystemExit("--since-days needs a whole number of days")
    return n


def list_arg(argv, flag):
    """`--include a,b` -> ['a', 'b'] (repeatable), absent -> None."""
    out = None
    for i, arg in enumerate(argv):
        if arg != flag:
            continue
        if i + 1 >= len(argv) or argv[i + 1].startswith("--"):
            raise SystemExit("{0} needs a comma-separated list".format(flag))
        out = (out or []) + [x.strip() for x in argv[i + 1].split(",") if x.strip()]
    return out


def pull_args(argv):
    """-> (since_days, include, feeds). --include and --feeds narrow a
    --since-days pull; without it every folder is pulled whole anyway."""
    since_days = since_days_arg(argv)
    include, feeds = list_arg(argv, "--include"), list_arg(argv, "--feeds")
    if (include or feeds) and since_days is None:
        raise SystemExit("--include and --feeds go with --since-days")
    return since_days, include, feeds


def main():
    if "--pull" in sys.argv:
        since_days, include, feeds = pull_args(sys.argv)
        seed = list_arg(sys.argv, "--seed")
        return pull(since_days=since_days, include=include, feeds=feeds,
                    seed=seed[0] if seed else None)
    if "--fill-parts" in sys.argv:
        with publish_guard():
            return max([fill_parts(f) for f in list_arg(sys.argv, "--fill-parts")])
    if "--push" in sys.argv:
        with publish_guard():
            return push(only=list_arg(sys.argv, "--only"))
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main())
