"""California bill versions read out of the Legislature's bulk zip by Range (src/ca_pubinfo.py). No network."""

import io
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import ca_pubinfo  # noqa: E402

CAML = (b'<?xml version="1.0"?><caml:MeasureDoc><caml:Title> An act to add Section 1 to the Health Code.'
        b'</caml:Title><caml:DigestText><p>Existing law provides for X.</p><p>This bill would &amp; Y.</p>'
        b'</caml:DigestText><caml:Bill id="bill"><p>SECTION 1. Text of the bill.</p></caml:Bill></caml:MeasureDoc>')
INDEX = ("`20250AB26095AMD`\t`202520260AB260`\t95\t2025-06-18 00:00:00\t`Amended Senate`\tNULL\t`Health.`\tNULL\t"
         "NULL\tNULL\tNULL\tNULL\tNULL\tNULL\tBILL_VERSION_TBL_7.lob\t`Y`\t`LEG_ESI`\t2025-06-18 10:00:00\n").encode()


def _zip():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("BILL_VERSION_TBL.dat", INDEX)
        z.writestr("BILL_VERSION_TBL_7.lob", CAML)
        z.writestr("LAW_SECTION_TBL_1.lob", os.urandom(900000), compress_type=zipfile.ZIP_STORED)
        z.writestr("LAW_SECTION_TBL_2.lob", os.urandom(900000), compress_type=zipfile.ZIP_STORED)
    return buf.getvalue()


class RangeClient:
    def __init__(self, data):
        self.data, self.asked, self.last_headers = data, [], {}

    def get_bytes(self, url, feed, slug, last_bytes=None, headers=None, archive=True, **kw):
        n = len(self.data)
        if last_bytes:
            a, b = max(0, n - last_bytes), n - 1
        else:
            a, b = map(int, re.match(r"bytes=(\d+)-(\d+)", headers["Range"]).groups())
        self.asked.append((url, a, b))
        self.last_headers = {"Content-Range": "bytes {0}-{1}/{2}".format(a, b, n)}
        return self.data[a:b + 1]


def test_version_ids_from_leginfo_links_only():
    url = "https://leginfo.legislature.ca.gov/faces/billPdf.xhtml?bill_id=202520260AB260&version=20250AB26095AMD"
    assert ca_pubinfo.version_id(url) == "20250AB26095AMD"
    assert ca_pubinfo.version_id("https://example.test/x?version=20250AB26095AMD") is None
    assert ca_pubinfo.session_year("20250AB26095AMD") == 2025
    assert ca_pubinfo.session_year("20260SB199INT") == 2025


def test_a_version_is_read_by_range_without_the_whole_zip():
    data = _zip()
    client = RangeClient(data)
    reader = ca_pubinfo.CaPubinfo(client)
    text = reader.text("20250AB26095AMD")
    assert text.startswith("An act to add Section 1")
    assert "LEGISLATIVE COUNSEL'S DIGEST\nExisting law provides for X.\nThis bill would & Y." in text
    assert "SECTION 1. Text of the bill." in text
    assert all(u.endswith("pubinfo_2025.zip") for u, _, _ in client.asked)
    assert sum(b - a + 1 for _, a, b in client.asked) < len(data)          # the big member was never read
    try:
        reader.text("20250AB99999INT")
        assert False
    except LookupError:
        pass
