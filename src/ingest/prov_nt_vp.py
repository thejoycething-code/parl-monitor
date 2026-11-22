"""Northwest Territories: the Votes and Proceedings as a second record of a
recorded vote (12 November 2026).

Chris, 12 November 2026: "Install a free OCR on the Mini". The Hansard
(src/ingest/prov_nt.py) prints each recorded vote as the Clerk calls the
members by constituency; where it slips (a member printed twice, a
constituency misprinted, a call cut by a page break) the tally check fails
and the division is untrusted. The Assembly's daily Votes and Proceedings
print the same vote again, by constituency, with the counts:

    The results of the recorded vote were:
    Members for: Frame Lake, Great Slave, ... Yellowknife South. (11)
    Members against: Range Lake, Tu Nedhé-Wiilideh, Yellowknife Centre. (3)
    Members abstaining: None. (0)

THE SOURCE. /documents-proceedings/proceedings lists them (97 PDFs, 8
December 2023 to 4 June 2026, when first read, over five pages), each at
/sites/default/files/votes-and-proceedings/<yyyy-mm>/<Month D, YYYY> Votes
and Proceedings.pdf. robots.txt allows both. The PDFs are MIXED-RASTER
SCANS with no text layer, so they are read only where Tesseract and
Poppler are installed (the Mac Mini): src/ocr.rendered_pdf_text. Elsewhere
the second record is simply not asked, and nothing changes.

HOW IT IS USED (prov_nt.read_day; only in a tools/prov_collect.py run,
which sets ctx.second_records, so a test's stand-in client never asks). Only for a division whose own tally
check failed, on a day the listing has: the Votes and Proceedings' votes
that day are matched to the Hansard's by their printed counts (the k-th
Hansard division with counts (11, 3, 0) is the k-th Votes and Proceedings
vote with the same counts, and only when both records have the same number
of votes with those counts). Its constituency lists are resolved against
the day's Hansard cover exactly as the Hansard's are, and they replace the
Hansard's only when they pass the tally check in full; the note says so.
OCR text is never stored as a member's words.
"""

from __future__ import annotations

import re
from urllib.parse import unquote, urljoin

from src import ocr

BASE = "https://www.ntlegislativeassembly.ca"
LISTING = BASE + "/documents-proceedings/proceedings"
MAX_LISTING_PAGES = 20
FIRST = "2023-12-01"            # the listing's first, 8 December 2023

_PDF = re.compile(r'href="([^"]*/votes-and-proceedings/[^"]+\.pdf)"', re.I)
_PAGE_LINE = re.compile(r"(?im)^\s*Page\s+\d+\s+of\s+\d+\s*$")
_COUNT = r"\(\s*(\d{1,2})\s*[)}\]]"
_VOTE = re.compile(r"Members\s+for\s*:(.*?)" + _COUNT + r"\s*\.?\s*"
                   r"Members\s+against\s*:(.*?)" + _COUNT + r"\s*\.?\s*"
                   r"Members\s+abstaining\s*:(.*?)" + _COUNT, re.S | re.I)


def list_pdfs(html, long_date):
    """[{date, url}] from one listing page."""
    out, seen = [], set()
    for href in _PDF.findall(html or ""):
        url = urljoin(BASE, href.replace("&amp;", "&"))
        date = long_date(unquote(url.rsplit("/", 1)[-1]))
        if date and url not in seen:
            seen.add(url)
            out.append({"date": date, "url": url})
    return out


def listed(ctx, long_date):
    """{date: url} for every listed Votes and Proceedings, read once a run."""
    cached = getattr(ctx, "nt_vp_listing", None)
    if cached is not None:
        return cached
    found = {}
    for page in range(MAX_LISTING_PAGES):
        url = LISTING + ("?page={0}".format(page) if page else "")
        html = ctx.text(url, "vp-listing-{0}".format(page))
        if html is None:
            break
        rows = list_pdfs(html, long_date)
        if not rows:
            break
        for r in rows:
            found.setdefault(r["date"], r["url"])
    ctx.nt_vp_listing = found
    return found


def _names(chunk):
    chunk = " ".join((chunk or "").split()).strip().rstrip(".").strip()
    if not chunk or re.fullmatch(r"(?i)none|nil", chunk):
        return []
    return [n.strip().rstrip(".").strip() for n in chunk.split(",") if n.strip().rstrip(".").strip()]


def parse_votes(text):
    """[{yeas, nays, abstentions, yea_labels, nay_labels, abs_labels}] in order."""
    body = _PAGE_LINE.sub(" ", text or "")
    out = []
    for m in _VOTE.finditer(body):
        out.append({"yea_labels": _names(m.group(1)), "yeas": int(m.group(2)),
                    "nay_labels": _names(m.group(3)), "nays": int(m.group(4)),
                    "abs_labels": _names(m.group(5)), "abstentions": int(m.group(6))})
    return out


def counts(d):
    return (d.get("yeas"), d.get("nays"), d.get("abstentions") or 0)


def match(hansard, vp, index):
    """The Votes and Proceedings vote for hansard[index], or None: matched by
    printed counts, in order, only when both records hold the same number of
    votes with those counts."""
    want = counts(hansard[index])
    same_h = [k for k, d in enumerate(hansard) if counts(d) == want]
    same_v = [v for v in vp if counts(v) == want]
    if len(same_h) != len(same_v):
        return None
    return same_v[same_h.index(index)]


def day_votes(ctx, date, long_date):
    """(votes, url) of the day's Votes and Proceedings, or (None, why)."""
    if not getattr(ctx, "second_records", False):
        return None, "second records are asked only by tools/prov_collect.py runs"
    if date < FIRST:
        return None, "no Votes and Proceedings listed before December 2023"
    why = ocr.why_not("eng")
    if why or not ocr.render_command():
        return None, why or "no pdftoppm (brew install poppler)"
    cache = ctx.__dict__.setdefault("nt_vp_days", {})
    if date in cache:
        return cache[date]
    url = listed(ctx, long_date).get(date)
    if not url:
        cache[date] = (None, "no Votes and Proceedings listed for {0}".format(date))
        return cache[date]
    raw = ctx.bytes(url, "vp-nt-{0}".format(date), archive=True)
    pages = ocr.rendered_pdf_text(raw, "eng") if raw else None
    if not pages:
        cache[date] = (None, "the Votes and Proceedings of {0} read nothing".format(date))
        return cache[date]
    cache[date] = (parse_votes("\n".join(t for _n, t in pages)), url)
    return cache[date]
