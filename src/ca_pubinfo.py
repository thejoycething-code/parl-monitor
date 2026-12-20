"""California bill versions from the Legislature's own bulk download (20 December 2026).

leginfo.legislature.ca.gov, where Open States links every California bill version, answers the Mac Mini with
HTTP 403 and the cloud with a Cloudflare challenge (never answered). The Legislative Counsel publishes the same
versions at downloads.leginfo.legislature.ca.gov: one zip a session (pubinfo_2025.zip, 1.2 GB), plain files and
no challenge, and the server honours Range. So the zip is read where it lies: its central directory, the
BILL_VERSION_TBL.dat index (version id -> BILL_VERSION_TBL_<n>.lob), then only the versions a held vote needs,
each a few tens of KB of CAML XML with the Legislative Counsel's Digest in it. Nothing else of the 1.2 GB moves.

    reader = CaPubinfo(client)
    reader.version_id(url)          -> "20190AB131696AMD" for a leginfo link, else None
    reader.text(version_id)         -> plain text: the digest, then the bill's words
"""

import html
import io
import re
import zipfile
from urllib.parse import parse_qs, urlsplit

HOST = "leginfo.legislature.ca.gov"
BASE = "https://downloads.leginfo.legislature.ca.gov/pubinfo_{0}.zip"
FEED = "ca-pubinfo"
VERSION_ID = re.compile(r"^(\d{4})\d[A-Z]+\d+[A-Z]{3}$")
CHUNK = 1 << 18              # 256 KB a Range request: the central directory takes a few


class RangeFile(io.RawIOBase):
    """A remote file read by Range requests through the project's client (throttled, not archived)."""

    def __init__(self, client, url, slug):
        self.client, self.url, self.slug = client, url, slug
        self.pos = 0
        tail = client.get_bytes(url, FEED, slug + "-tail", last_bytes=CHUNK, archive=False)
        heads = {k.lower(): v for k, v in (getattr(client, "last_headers", None) or {}).items()}
        m = re.search(r"/(\d+)\s*$", heads.get("content-range", ""))
        if not m:
            raise OSError("{0}: no Content-Range on a ranged request".format(url))
        self.size = int(m.group(1))
        self._tail = (self.size - len(tail), tail)

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, offset, whence=0):
        self.pos = offset if whence == 0 else self.pos + offset if whence == 1 else self.size + offset
        return self.pos

    def read(self, n=-1):
        if n is None or n < 0:
            n = self.size - self.pos
        n = min(n, self.size - self.pos)
        if n <= 0:
            return b""
        start, tail = self._tail
        if self.pos >= start:
            out = tail[self.pos - start:self.pos - start + n]
        else:
            out = self.client.get_bytes(self.url, FEED, self.slug, archive=False,
                                        headers={"Range": "bytes={0}-{1}".format(self.pos, self.pos + n - 1)})
            out = bytes(out[:n])
        self.pos += len(out)
        return out

    def readinto(self, buf):
        data = self.read(len(buf))
        buf[:len(data)] = data
        return len(data)


def version_id(url):
    """The bill version a leginfo link names (`version=`), or None."""
    p = urlsplit(url or "")
    if (p.hostname or "").lower() != HOST:
        return None
    v = (parse_qs(p.query).get("version") or [None])[0]
    return v if v and VERSION_ID.match(v) else None


def session_year(vid):
    """pubinfo_<year>.zip holds a version: the two-year session's first (odd) year."""
    y = int(VERSION_ID.match(vid).group(1))
    return y if y % 2 else y - 1


def parse_index(raw):
    """{version id: lob file name} from BILL_VERSION_TBL.dat (tab-separated, backquoted)."""
    out = {}
    for line in raw.decode("utf-8", "replace").splitlines():
        cols = line.split("\t")
        if len(cols) > 14:
            vid = cols[0].strip("`")
            lob = next((c for c in cols if c.endswith(".lob")), None)
            if vid and lob:
                out[vid] = lob
    return out


TAG = re.compile(r"<[^>]+>")


def _plain(xml_part):
    t = re.sub(r"(?i)</p>|<br\s*/?>", "\n", xml_part)
    lines = (" ".join(line.split()) for line in html.unescape(TAG.sub(" ", t)).splitlines())
    return "\n".join(line for line in lines if line)


def caml_text(xml):
    """A CAML MeasureDoc as text a reader of bill texts knows: the digest under
    its printed heading, then the bill's own words."""
    xml = xml.decode("utf-8", "replace") if isinstance(xml, bytes) else xml
    title = re.search(r"<caml:Title>(.*?)</caml:Title>", xml, re.S)
    digest = re.search(r"<caml:DigestText>(.*?)</caml:DigestText>", xml, re.S)
    body = re.search(r"<caml:Bill\b[^>]*>(.*?)</caml:Bill>", xml, re.S)
    parts = []
    if title:
        parts.append(_plain(title.group(1)).strip())
    if digest:
        parts.append("LEGISLATIVE COUNSEL'S DIGEST\n" + _plain(digest.group(1)).strip())
    parts.append("The people of the State of California do enact as follows:")
    if body:
        parts.append(_plain(body.group(1)).strip())
    return "\n\n".join(parts)


class CaPubinfo:
    def __init__(self, client):
        self.client = client
        self._zips = {}         # year -> (ZipFile, index) or the error that stopped it

    def _open(self, year):
        if year not in self._zips:
            try:
                f = RangeFile(self.client, BASE.format(year), "pubinfo-{0}".format(year))
                z = zipfile.ZipFile(io.BufferedReader(f, buffer_size=CHUNK))
                with z.open("BILL_VERSION_TBL.dat") as fh:
                    self._zips[year] = (z, parse_index(fh.read()))
            except Exception as exc:                    # noqa: BLE001 - a gap for that session, said once
                self._zips[year] = OSError("pubinfo_{0}.zip: {1}: {2}".format(year, type(exc).__name__, exc))
        got = self._zips[year]
        if isinstance(got, Exception):
            raise got
        return got

    def text(self, vid):
        z, index = self._open(session_year(vid))
        lob = index.get(vid)
        if not lob:
            raise LookupError("{0} not in pubinfo_{1}.zip".format(vid, session_year(vid)))
        with z.open(lob) as fh:
            return caml_text(fh.read())
