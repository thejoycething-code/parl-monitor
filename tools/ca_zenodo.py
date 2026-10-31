#!/usr/bin/env python3
"""Canada: the House of Commons history before our feeds, from the
InsightToast corpus on Zenodo (31 October 2026: Chris, "use Zenodo to
backfill Canada"). Step one, the survey.

    python3 tools/ca_zenodo.py --survey            # download once, list, sample
    python3 tools/ca_zenodo.py --survey --samples 5 --cache ~/runner/cache/zenodo

WHY. Our House divisions (tools/ca_rollcalls.py) start on 9 March 2010, the
first session ourcommons.ca's vote pages serve, and written questions come
only from the sessions the weekly reads. ourcommons.ca and parl.ca refuse
the Mini (the Speaker's office was asked on 31 October to restore access);
they are never read from another network to get round that.

THE DATASET. "InsightToast source corpus", Abolnejadian and Brehmer, Zenodo
record 21502545: 43,878 House of Commons records of the 35th to 45th
Parliaments (debates 17 January 1994 to 10 October 2025), collected from
ourcommons.ca, LEGISinfo, the Library of Parliament and openparliament.ca.
Parliamentary documents under the Open Government Licence - Canada; the
curation CC BY 4.0. The record says Hansard reproduction is governed by the
House of Commons' own terms and that it is redistributed for non-commercial
research: our use is internal analysis, crediting the source, never a
re-publication of the texts. parliament_data.tar.gz (8.7 GB, 57,124 files)
holds per folder plain text beside the original PDF, named
<parliament>-<session>-<number>: votes/ (4,521), order-papers/ (4,228),
journals/ (7,038) are the ones a backfill wants.

THE SURVEY. Nobody here has seen a file of it yet (the cloud session cannot
reach zenodo.org), so nothing is parsed or stored until the formats are
known. --survey downloads the archive ONCE to the cache (resumable, md5
checked against Zenodo's files listing, never into the repo), reads it as a
stream, and writes to data/raw/ca-zenodo/ (published with the raw archive):

  manifest.json   per folder of interest: every member's name and size, and
                  the counts per parliament-session
  samples/<folder>/<name>.txt   the first --samples text files of each folder
                  and parliament, cut to SAMPLE_BYTES

The parsers and the store backfill come next, from those samples.

ROBOTS. zenodo.org asks for a 10 s Crawl-delay and keeps programs off /api
except /api/records/*/files: the record's export page, the files listing and
the file's /content are all it reads (src/zenodo.py), through the guard.
Reads nothing from Parliament. Writes no store table.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import tarfile
import urllib.request
from urllib.parse import quote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import zenodo  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.robots_guard import guard  # noqa: E402

FEED = "ca-zenodo"
RECORD = "21502545"
ARCHIVE = "parliament_data.tar.gz"
FOLDERS = ("votes", "order-papers", "journals")
# The record's rights: OGL-Canada for the documents, CC BY 4.0 for the
# curation. Read on every run; a record that drops both is not read.
LICENCES = ("cc-by-4.0", "ogl-canada-2.0", "ogl-canada")
SAMPLE_BYTES = 40_000
CHUNK = 1 << 20
OUT = os.path.join(ROOT, "data", "raw", "ca-zenodo")
CACHE = os.path.expanduser(os.environ.get("CA_ZENODO_CACHE", "~/runner/cache/zenodo"))
# 37-1-C-10, 38-1-123, 35-2-045.txt: parliament and session lead every name.
SESSION = re.compile(r"^(\d{2})-(\d)-")


def licence_ok(rec):
    return any(l in LICENCES or l.startswith("ogl") for l in rec.licences)


def download(client, url, path, size, md5, log=print):
    """Stream one file to `path`, resuming a .part; md5 checked at the end.
    A copy already there with the listing's md5 costs nothing."""
    if os.path.exists(path) and _md5(path) == md5:
        log("  {0}: cached, md5 {1}".format(os.path.basename(path), md5))
        return path
    client.check(url, FEED, "zenodo-{0}".format(ARCHIVE))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    part = path + ".part"
    have = os.path.getsize(part) if os.path.exists(part) else 0
    if size and have >= size:
        have = 0
        os.remove(part)
    headers = {"User-Agent": client._ua_for(url)}
    if have:
        headers["Range"] = "bytes={0}-".format(have)
    resp = client._opener.open(urllib.request.Request(url, headers=headers),
                               timeout=zenodo.DOWNLOAD_TIMEOUT)
    if have and getattr(resp, "status", 200) != 206:
        have = 0                                   # the server ignored the Range: start over
    done, step = have, 0
    with open(part, "ab" if have else "wb") as fh:
        for chunk in iter(lambda: resp.read(CHUNK), b""):
            fh.write(chunk)
            done += len(chunk)
            if done // (500 * CHUNK) > step:
                step = done // (500 * CHUNK)
                log("  {0}: {1:,} of {2:,} bytes".format(ARCHIVE, done, size or 0))
    resp.close()
    got = _md5(part)
    if md5 and got != md5:
        os.remove(part)
        raise FetchError(url, FEED, ARCHIVE, 1, "md5 {0} != the listing's {1}".format(got, md5))
    os.replace(part, path)
    log("  {0}: {1:,} bytes downloaded, md5 {2}".format(ARCHIVE, done, got))
    return path


def _md5(path):
    h = hashlib.md5()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(CHUNK), b""):
            h.update(chunk)
    return h.hexdigest()


def folder_of(name):
    """('votes', '38-1-123.txt') for 'parliament_data/votes/38-1-123.txt'
    (any leading folders), else (None, None). Only a plain file name comes
    back: a member's path is never used as a path here."""
    parts = [p for p in name.replace("\\", "/").split("/") if p not in ("", ".")]
    for i, p in enumerate(parts[:-1]):
        if p in FOLDERS:
            base = parts[-1]
            if ".." in parts or not re.fullmatch(r"[\w.\-]+", base):
                return None, None
            return p, base
    return None, None


def survey(tar_path, out=OUT, samples=3, log=print):
    """Read the archive as a stream: the manifest and the samples. Returns
    the manifest."""
    manifest = {f: {"files": [], "sessions": {}} for f in FOLDERS}
    taken = {}
    with tarfile.open(tar_path, "r|gz") as tar:
        for m in tar:
            if not m.isfile():
                continue
            folder, base = folder_of(m.name)
            if folder is None:
                continue
            entry = manifest[folder]
            entry["files"].append([base, m.size])
            s = SESSION.match(base)
            key = "{0}-{1}".format(s.group(1), s.group(2)) if s else "other"
            entry["sessions"][key] = entry["sessions"].get(key, 0) + 1
            parl = s.group(1) if s else "other"
            if base.endswith(".txt") and taken.get((folder, parl), 0) < samples:
                fh = tar.extractfile(m)
                if fh is None:
                    continue
                blob = fh.read(SAMPLE_BYTES)
                dest = os.path.join(out, "samples", folder, base)
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                with open(dest, "wb") as w:
                    w.write(blob)
                taken[(folder, parl)] = taken.get((folder, parl), 0) + 1
    for f in FOLDERS:
        manifest[f]["files"].sort()
        manifest[f]["count"] = len(manifest[f]["files"])
        log("  {0}: {1:,} file(s); sessions {2}".format(
            f, manifest[f]["count"], ", ".join("{0} {1}".format(k, v) for k, v in
                                              sorted(manifest[f]["sessions"].items()))))
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=1, sort_keys=True)
    return manifest


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--survey", action="store_true", help="download, list and sample")
    ap.add_argument("--samples", type=int, default=3, help="text files per folder and parliament")
    ap.add_argument("--cache", default=CACHE, help="where the 8.7 GB archive is kept")
    args = ap.parse_args()
    if not args.survey:
        ap.error("only --survey is built so far (the parsers follow its samples)")
    http = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    http.set_host_throttle(zenodo.HOST, zenodo.PACE_S)
    client = guard(http, FEED)
    try:
        rec = zenodo.record(client, RECORD, FEED)
        if not licence_ok(rec):
            print("ca-zenodo: record {0} no longer carries OGL-Canada or CC BY 4.0 ({1}); "
                  "not read".format(RECORD, ", ".join(rec.licences) or "none"))
            return 1
        listing = zenodo.files(client, rec.record_id, FEED)
        meta = listing.get(ARCHIVE)
        if not meta:
            print("ca-zenodo: {0} is not in record {1}'s files".format(ARCHIVE, rec.record_id))
            return 1
        path = download(client, zenodo.CONTENT.format(rec.record_id, quote(ARCHIVE)),
                        os.path.join(args.cache, "{0}-{1}".format(rec.record_id, ARCHIVE)),
                        meta["size"], meta["md5"])
    except (FetchError, OSError) as exc:
        print("ca-zenodo: {0}".format(exc))
        return 1
    manifest = survey(path, samples=args.samples)
    print("ca-zenodo: surveyed {0}; {1}".format(ARCHIVE, ", ".join(
        "{0} {1:,}".format(f, manifest[f]["count"]) for f in FOLDERS)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
