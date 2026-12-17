"""The Senate of Canada's published sitting calendar (17 December 2026;
Chris's Canada "Known problems" list: "There is no forward Senate calendar,
which is why the page says no sitting within 200 days").

The Senate publishes each year's calendar as a one-page PDF linked from
sencanada.ca/en/calendar/ ("2027-senate-sitting-calendar.pdf"): twelve month
grids whose day cells are shaded DARK for a fixed sitting day and LIGHT for a
possible one ("Dark coloured: fixed sitting day. Light coloured: possible
sitting day."). The shading is the only mark, so a day is read from the page
rendered as an image (pdftoppm), at the position pdftotext -bbox gives its
number: the colour just inside the left edge of the number's box is the
cell's.

Read with tools/pull_ca_senate_calendar.py into ca_senate_calendar; drawn by
src/country_sittings_page.py with the House's rule (src/ca_calendar.periods):
fixed days are the calendar's sittings, and the weekday runs between them
its adjournments. Possible days are stored and named in the page's footnote,
never drawn as expected. Like the House's, the calendar is a plan: "Subject
to change", and only the agenda confirms a sitting.
"""

from __future__ import annotations

import datetime
import os
import re
import subprocess
import tempfile

FEED = "ca-senate-calendar"
LISTING = "https://sencanada.ca/en/calendar/"
PDF_LINK = re.compile(r'href="(/media/[^"]*?(\d{4})[^"/]*?senate[^"/]*?calendar[^"/]*?\.pdf)"'
                      r'|href="(/media/[^"]*?senate[^"/]*?calendar[^"/]*?(\d{4})[^"/]*?\.pdf)"', re.I)
MONTHS = {"JAN.": 1, "FEB.": 2, "MARCH": 3, "APRIL": 4, "MAY": 5, "JUNE": 6, "JULY": 7,
          "AUG.": 8, "SEPT.": 9, "OCT.": 10, "NOV.": 11, "DEC.": 12}
DPI = 144


class Unreadable(ValueError):
    """The PDF answered but its calendar could not be read."""


def pdf_links(html):
    """{year: absolute PDF url} from the calendar page's Annual calendars tab."""
    out = {}
    for m in PDF_LINK.finditer(html or ""):
        path, year = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
        out.setdefault(int(year), "https://sencanada.ca" + path)
    return out


_WORD = re.compile(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">([^<]*)</word>')


def _words(pdf_path):
    out = subprocess.run(["pdftotext", "-bbox", "-f", "1", "-l", "1", pdf_path, "-"],
                         capture_output=True, text=True, check=True).stdout
    return [(float(a), float(b), float(c), float(d), w) for a, b, c, d, w in _WORD.findall(out)]


class _Ppm:
    """A binary PPM (P6) page, read without an imaging library."""

    def __init__(self, path):
        with open(path, "rb") as fh:
            data = fh.read()
        fields, pos = [], 0
        while len(fields) < 4:
            while data[pos:pos + 1].isspace():
                pos += 1
            if data[pos:pos + 1] == b"#":
                pos = data.index(b"\n", pos) + 1
                continue
            end = pos
            while not data[end:end + 1].isspace():
                end += 1
            fields.append(data[pos:end])
            pos = end
        if fields[0] != b"P6" or int(fields[3]) > 255:
            raise Unreadable("the rendered page is not an 8-bit PPM")
        self.w, self.h = int(fields[1]), int(fields[2])
        self.px = data[pos + 1:]

    def getpixel(self, xy):
        x, y = min(max(xy[0], 0), self.w - 1), min(max(xy[1], 0), self.h - 1)
        i = 3 * (y * self.w + x)
        return tuple(self.px[i:i + 3])


def _image(pdf_path, tmp):
    stem = os.path.join(tmp, "page")
    subprocess.run(["pdftoppm", "-r", str(DPI), "-f", "1", "-l", "1", "-singlefile", pdf_path, stem],
                   check=True, capture_output=True)
    return _Ppm(stem + ".ppm")


def shade(rgb):
    """'fixed' (dark), 'possible' (light) or None (white) for a cell colour."""
    r, g, b = rgb[:3]
    if min(r, g, b) > 225:
        return None
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    return "fixed" if lum < 110 else "possible"


def parse_pdf(pdf_path, year):
    """{iso day: 'fixed' | 'possible'} for the calendar of `year`."""
    words = _words(pdf_path)
    # Each grid's heading names its month twice, English then French; where
    # the two spell alike ("SEPT.", "OCT.", "NOV.") the leftmost is the one.
    first = {}
    for x0, y0, _x1, _y1, w in words:
        if w in MONTHS and (MONTHS[w] not in first or x0 < first[MONTHS[w]][0]):
            first[MONTHS[w]] = (x0, y0, MONTHS[w])
    heads = list(first.values())
    if not words:
        raise Unreadable("the {0} calendar PDF carries no text (an image only)".format(year))
    if len(heads) != 12:
        raise Unreadable("{0} month headings found, not 12".format(len(heads)))
    cols = sorted({round(h[0]) for h in heads})
    with tempfile.TemporaryDirectory() as tmp:
        img = _image(pdf_path, tmp)
        k = DPI / 72.0
        out = {}
        for x0, y0, x1, y1, w in words:
            if not w.isdigit() or not 1 <= int(w) <= 31:
                continue
            col = max([c for c in cols if c <= x0 + 2] or [None], key=lambda c: c if c is not None else -1)
            if col is None:
                continue
            above = [h for h in heads if round(h[0]) == col and h[1] < y0]
            if not above:
                continue
            month = max(above, key=lambda h: h[1])[2]
            try:
                day = datetime.date(year, month, int(w))
            except ValueError:
                continue
            # The cell's colour just inside its left edge, at mid height:
            # clear of the number's own glyphs.
            px = img.getpixel((int((x0 - 1.5) * k), int((y0 + y1) / 2 * k)))
            kind = shade(px)
            if kind:
                out[day.isoformat()] = kind
    if not any(v == "fixed" for v in out.values()):
        raise Unreadable("no fixed sitting day shaded for {0}".format(year))
    return out


def store(conn, year, days, stamp):
    conn.execute("DELETE FROM ca_senate_calendar WHERE year = ?", (year,))
    conn.executemany("INSERT OR REPLACE INTO ca_senate_calendar (date, year, kind, last_seen) VALUES (?, ?, ?, ?)",
                     [(d, year, kind, stamp) for d, kind in sorted(days.items())])
    return len(days)


def load(conn):
    """(sorted fixed days, sorted possible days, latest read); ([], [], '') where none."""
    try:
        rows = conn.execute("SELECT date, kind, last_seen FROM ca_senate_calendar ORDER BY date").fetchall()
    except Exception:                                       # noqa: BLE001 - a store from before the table
        return [], [], ""
    return ([r[0] for r in rows if r[1] == "fixed"], [r[0] for r in rows if r[1] == "possible"],
            max((r[2] or "" for r in rows), default=""))
