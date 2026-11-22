"""Zenodo records: a published dataset's licence, credit and files, each file
downloaded ONCE (27 October 2026: Chris, "build the Zenodo readers").

Zenodo (zenodo.org, CERN's open research repository, InvenioRDM) is where
two Slovak datasets the history backfill reads are published, both CC BY
4.0: Müller's NR SR voting dataset (record 18818472, tools/sk_zenodo_votes.py)
and Mochtak's SVKCorp debates corpus (record 7020474, its latest version
18543598, tools/sk_svkcorp.py).

ROBOTS. zenodo.org/robots.txt (read 27 October 2026, through the guard) asks
every agent to keep off /api, /search and /records/*/preview, with
"Allow: /api/records/*/files" (and "Disallow: /api/records/*/files-archive")
and "Crawl-delay: 10". So the REST API's record endpoint
(/api/records/<id>) is NOT read, though Zenodo documents it for programs:
nothing here lists zenodo.org under robots_guard.DOCUMENTED_APIS, and every
request asks robots.txt and waits out the Crawl-delay. What robots.txt
allows is enough:

  * the record's JSON export, https://zenodo.org/records/<id>/export/json
    (title, version, creators, DOI, licence; for a concept record it answers
    with the latest version's HTML page, whose `data-record` attribute
    carries the same JSON): the licence is checked on every run, and the
    file is not read if it is no longer CC BY 4.0 (as tools/sk_slopal.py
    checks SloPal's card);
  * the files listing, /api/records/<id>/files (key, size, md5);
  * each file, /api/records/<id>/files/<key>/content.

A concept record's export page (7020474) answers with its latest version
(18543598 on 27 October 2026); the version read is the one it names
(Record.record_id), and its files are listed under that id.

DOWNLOADED ONCE. A file is archived gzipped under data/raw/zenodo/ as
<feed>_<record>-<key>.json.gz (the raw archive's naming; an undated folder,
so tools/raw_state.py publishes it as one tar, not inside a day's). Before a
download, the archived copy's md5 is computed and compared with the md5 the
files listing gives now: equal, the copy is read and nothing is requested;
different or missing, the file is downloaded, its md5 checked against the
listing (a mismatch is a FetchError, nothing is archived), and archived.
"""

from __future__ import annotations

import gzip
import hashlib
import html
import json
import os
import re
from urllib.parse import quote

from src.http import FetchError, slugify

HOST = "zenodo.org"
PACE_S = 10.0                      # robots.txt Crawl-delay (the guard honours it too)
PAGE = "https://zenodo.org/records/{0}"
EXPORT = "https://zenodo.org/records/{0}/export/json"
FILES = "https://zenodo.org/api/records/{0}/files"
CONTENT = "https://zenodo.org/api/records/{0}/files/{1}/content"
ARCHIVE_FOLDER = "zenodo"
LICENCE = "cc-by-4.0"
LICENCE_NAME = "CC BY 4.0"
DOWNLOAD_TIMEOUT = 900

# data-record='{...}' (single quotes on 27 October 2026; double accepted too),
# beside data-record-pids=, data-record-files= ...: the whole record only.
_DATA_RECORD = re.compile(r'\sdata-record=(?:\'([^\']*)\'|"([^"]*)")')


class Record:
    """What a record's page says: the version read and how to credit it."""

    def __init__(self, record_id, title, version, published, doi, creators, licences):
        self.record_id = str(record_id)
        self.title = title
        self.version = version
        self.published = published
        self.doi = doi
        self.creators = list(creators)
        self.licences = list(licences)

    @property
    def cc_by(self):
        return LICENCE in self.licences

    def credit(self, short=False):
        """'Mochtak, Michal: SVKCorp ... (Zenodo, v2.0.1, doi:10.5281/zenodo.18543598),
        CC BY 4.0'. short: 'Mochtak, SVKCorp, Zenodo doi:..., CC BY 4.0'."""
        names = "; ".join(self.creators) or "unknown author"
        if short:
            surnames = ", ".join(c.split(",")[0].strip() for c in self.creators) or names
            return "{0}, {1}, Zenodo doi:{2}, {3}".format(
                surnames, self.title.split(":")[0].strip(), self.doi, LICENCE_NAME)
        return "{0}: {1} (Zenodo{2}, doi:{3}), {4}".format(
            names, self.title, ", v" + self.version if self.version else "", self.doi,
            LICENCE_NAME)


def parse_record_page(text):
    """A Record from the export page: the record's JSON itself (a version's
    export), or an HTML page whose data-record attribute carries it (a
    concept record's export answers with its latest version's landing
    page). None when neither."""
    try:
        rec = json.loads(text or "")
    except ValueError:
        m = _DATA_RECORD.search(text or "")
        if not m:
            return None
        try:
            rec = json.loads(html.unescape(m.group(1) if m.group(1) is not None
                                           else m.group(2)))
        except ValueError:
            return None
    if not isinstance(rec, dict):
        return None
    md = rec.get("metadata") or {}
    doi = ((rec.get("pids") or {}).get("doi") or {}).get("identifier") or rec.get("doi")
    creators = [((c.get("person_or_org") or {}).get("name") or "").strip()
                for c in md.get("creators") or []]
    licences = [(r.get("id") or "").lower() for r in md.get("rights") or []]
    return Record(rec.get("id"), (md.get("title") or "").strip(), md.get("version"),
                  md.get("publication_date"), doi, [c for c in creators if c], licences)


def record(client, record_id, feed):
    """The record's page, read through the guarded client. Raises FetchError
    when it cannot be read or understood."""
    url = EXPORT.format(record_id)
    text = client.get_text(url, feed, "zenodo-record-{0}".format(record_id), archive=False)
    rec = parse_record_page(text)
    if rec is None or not rec.record_id:
        raise FetchError(url, feed, "zenodo-record-{0}".format(record_id), 1,
                         "the export page carries no record JSON")
    return rec


def parse_files(payload):
    """{key: {'size': int, 'md5': hex}} from the files listing."""
    out = {}
    for e in (payload or {}).get("entries") or []:
        key, checksum = e.get("key"), e.get("checksum") or ""
        if key and checksum.startswith("md5:"):
            out[key] = {"size": e.get("size"), "md5": checksum[4:].lower()}
    return out


def files(client, record_id, feed):
    return parse_files(client.get_json(FILES.format(record_id), feed,
                                       "zenodo-files-{0}".format(record_id), archive=False))


def archive_path(raw_dir, feed, record_id, key):
    return os.path.join(raw_dir, ARCHIVE_FOLDER, "{0}_{1}.json.gz".format(
        feed, slugify("{0}-{1}".format(record_id, key), max_length=120)))


def archived_md5(path):
    """The md5 of an archived file's content (decompressed), or None."""
    if not os.path.exists(path):
        return None
    h = hashlib.md5()
    try:
        with gzip.open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
    except (OSError, EOFError):
        return None
    return h.hexdigest()


def fetch(client, raw_dir, feed, record_id, key, md5, log=print):
    """The archived copy of one file, downloading it only when no copy with
    the listing's md5 is archived. Returns (path, downloaded)."""
    path = archive_path(raw_dir, feed, record_id, key)
    if md5 and archived_md5(path) == md5:
        return path, False
    url = CONTENT.format(record_id, quote(key))
    slug = "zenodo-{0}-{1}".format(record_id, key)
    blob = client.get_bytes(url, feed, slug, timeout=DOWNLOAD_TIMEOUT, archive=False)
    got = hashlib.md5(blob).hexdigest()
    if md5 and got != md5:
        raise FetchError(url, feed, slug, 1, "md5 {0} != the listing's {1}".format(got, md5))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".part"
    with gzip.open(tmp, "wb") as fh:
        fh.write(blob)
    os.replace(tmp, path)
    log("  zenodo {0}/{1}: {2:,} bytes downloaded (md5 {3}), archived".format(
        record_id, key, len(blob), got))
    return path, True


def open_text(path):
    """An archived file as text, for csv (newline='' keeps quoted newlines)."""
    return gzip.open(path, "rt", encoding="utf-8", newline="")
