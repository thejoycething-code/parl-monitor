"""Poland (Sejm): the amendment (poprawka) or minority motion (wniosek
mniejszości) a vote names (19 October 2026).

src/amendtext.py is the design; this is the Sejm's source and identifiers.

THE GAP. A Sejm vote on a change to a bill is titled by the bill's agenda
item, with the change named only by its number in the topic: "Pkt. 46
Sprawozdanie Komisji o rządowym projekcie ustawy ... (druki nr 1685 i 1697)"
/ "poprawka 2", "wnioski mniejszości nr 5-6", "poprawki nr 1, 30, 40, 50, 53
oraz 63-65". The vote takes the bill's areas, so a poprawka writing abortion
or gender into an unrelated bill was invisible. Measured on the store (sha
6875186d5594, 19 October 2026): 2,813 of the 4,941 votes of the 10th term put
poprawki or minority motions (1,688 second-reading poprawki, 688 Senate
poprawki, 437 minority motions); 2,445 of them carried no area.

THE SOURCE. The Sejm's own documented API, api.sejm.gov.pl (keyless, in
robots_guard.DOCUMENTED_APIS like the collector's reads): a print's record
/sejm/term10/prints/<number> lists its attachments, fetched from
/sejm/term10/prints/<number>/<attachment>. Three kinds of print hold the
texts, each numbering its items as the votes do:

  * the committee's report ("Sprawozdanie Komisji ...", druk 1697): the
    minority motions, "następujące wnioski mniejszości: 1) art. 1 nadać
    brzmienie: ...; – poseł W. Skalik", before the signature (the bill as
    reported follows it and is not read). PDF with a text layer.
  * the committee's additional report ("Dodatkowe sprawozdanie ...", druk
    3080-A): the poprawki tabled at second reading, "1) w art. 1 ... ; – KP
    KO – przyjąć". PDF with a text layer. When the bill went to third reading
    without returning to committee there is no -A print, and the poprawki are
    the report's additional print "Do druku nr 1697 - poprawki zgłoszone w
    czasie drugiego czytania" (1697-001): measured, a scan of the signed
    sheets with no text layer, so a gap ("scanned, no text layer"), never a
    guess.
  * the Senate's resolution ("Uchwała Senatu w sprawie ustawy ...", druk
    2990): the Senate poprawki the Sejm votes on, as a Word file
    ("2990-uchwała.docx"; the PDF beside it is a scan). The Senate's
    legislative template marks each poprawka with a paragraph of style
    OZNACZENIEPUNKTUWUCHWALESENACKIEJ (the number itself is Word's
    auto-numbering, not text), so the n-th marker is poprawka n. The
    uzasadnienie after "MARSZAŁEK SENATU" is the Senate's reasoning and is
    not read.

THE LINK, by the Sejm's own identifiers: the vote's prints
(pl_divisions.print_numbers, from its own title) and the numbers in its
topic. A Senate vote (title "... o uchwale Senatu ...") reads the one print
of its list titled "Uchwała Senatu"; a poprawka vote reads the one -A print
of its list, else the report's "poprawki zgłoszone w czasie drugiego
czytania" print; a minority-motion vote reads the one report print of its
list. None, or two, is a gap. Every number the topic names must be found as
an item of that print, or the vote is a gap: a vote on poprawki 1 and 4 is
never read as 1 alone.

THE PURPOSE is each voted item's own words, the change it makes ("art. 1
nadać brzmienie: ...", "w art. 2 skreślić ..."), without the mover ("–
poseł ...", "– KP KO"), the committee's recommendation ("– przyjąć") and the
"Uwaga:" notes on joint voting. A Polish amendment carries no statement of
purpose: the change is the whole of it, so the whole item is the purpose
(OPERATIVE_CHARS), one text per item.
"""

from __future__ import annotations

import html
import io
import json
import os
import re
import zipfile
from urllib.parse import quote

from src import amendtext

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "https://api.sejm.gov.pl/sejm/term{term}/prints/{num}"
FEED = "pl-amendment-text"
PURPOSE_CHARS = amendtext.OPERATIVE_CHARS
MIN_TEXT_PER_PAGE = 120      # fewer characters a page than this: a scan with no text layer

_POPR = re.compile(r"^\s*poprawk[aiy]\b", re.I)
_MNIEJ = re.compile(r"^\s*wniose?k[ai]?\s+mniejszo", re.I)
_NUMS = re.compile(r"^\s*(?:poprawk[aiy]|wniose?k[ai]?\s+mniejszości)\s*(?:nr\.?\s*)?(?P<nums>\d+(?:\s*[-–]\s*\d+)?"
                   r"(?:\s*(?:,|i|oraz)\s*\d+(?:\s*[-–]\s*\d+)?)*)\s*\.?\s*$", re.I)
_SENAT_VOTE = re.compile(r"uchwa\w*\s+Senatu", re.I)

# The end of a voted item: its mover, or the committee's recommendation.
_MOVER = re.compile(r"^\s*[–-]\s*(?:pos(?:e[łl]|[łl]\w*)\b|KK?P\w*|KK\b|klub\w*|ko[łl]o\b|ko[łl]a\b|"
                    r"przyj[ąa][ćc]|odrzuci[ćc]|Komisj\w*|senator\w*|Prezydium|wnioskodaw\w*|Rz[ąa]d\w*)", re.I)
_UWAGA = re.compile(r"^\s*Uwaga\s*:?\s*$|^\s*Uwaga\s*:", re.I)
# a mover and recommendation on one line, with no leading dash: "KP Razem – odrzucić"
_MOVER_LINE = re.compile(r"[–-]\s*(?:przyj[ąa][ćc]|odrzuci[ćc])\s*$", re.I)
_ITEM = re.compile(r"^\s*(\d{1,3})\s?\)\s*")
_SECTION_END = re.compile(r"^\s*(?:Warszawa,\s+dnia|Sprawozdawc|Przewodnicz\w*\s+Komisji)", re.I)
_MINORITY_START = re.compile(r"wnios\w*\s+mniejszo\w*\s*:", re.I)
_POPR_START = re.compile(r"(?:raczy|wnosi|wnoszą)\b[^\n]{0,80}?(?:następujące\s+)?poprawk\w*\s*:?|wnos(?:i|zą)\s*:", re.I)


def numbers(topic):
    """The item numbers a vote's topic names: 'poprawki nr 1, 30 oraz 63-65'
    -> [1, 30, 63, 64, 65]; [] when the topic is not a plain list."""
    m = _NUMS.match(" ".join((topic or "").split()))
    if not m:
        return []
    out = []
    for part in re.split(r"\s*(?:,|\bi\b|\boraz\b)\s*", m.group("nums")):
        r = re.match(r"^(\d+)\s*[-–]\s*(\d+)$", part.strip())
        if r:
            a, b = int(r.group(1)), int(r.group(2))
            if not a < b <= a + 200:
                return []
            out.extend(range(a, b + 1))
        elif part.strip().isdigit():
            out.append(int(part))
    return sorted(set(out))


def kind_of(row):
    """'senat' / 'poprawka' / 'mniejszosc' / None."""
    topic = row.get("topic") or ""
    if _MNIEJ.match(topic):
        return "mniejszosc"
    if _POPR.match(topic):
        return "senat" if _SENAT_VOTE.search(row.get("title") or "") else "poprawka"
    return None


# A number the print's own OCR read as letters: "l)" for 1), "ll)" for 11).
_ITEM_OCR = re.compile(r"^\s*([\dlIO]{1,3})\s?\)\s*(?=\S)")
# In such a print the margin's marks fall out of place among the lines, so a
# number inside the quoted wording can look like the next item ("7) zawiera w
# imieniu gminy umowę"): there an item must open as a change to the text does.
_INSTRUCTS = re.compile(r"(?:w\s?|po\s+|przed\s+)?(?:art|ust|pkt|rozdz|dzia[łl]|tyt|za[łl])|doda[ćj]|skre[śs]l|"
                        r"u[żz]yt|w\s+ca[łl]|nada[ćj]", re.I)
SKIP = 2                     # items misread in a row before a scan's list ends
_LONG_LINE = 400             # longer: the page's lines ran together in the text layer


def unrun(line):
    """The lines of a page the text layer gives as one: its old line ends are
    runs of spaces, and an item follows a recommendation or a joint-vote note
    ("– KP Konfederacja – odrzucić 2) w art. 3 ...")."""
    if len(line) <= _LONG_LINE:
        return [line]
    line = re.sub(r"((?:przyj[ąa][ćc]|odrzuci[ćc]))\s+(?=\d{1,3}\)\s)", r"\1\n", line)
    line = re.sub(r"\s+(?=[–-]\s*(?:KP|KKP|KK|pos\.|pose[łl]|senator\w*)\s)", "\n", line)
    return [x for x in re.split(r"\n|\s{2,}", line) if x.strip()]


def item_number(line, expect):
    """The match when a line opens item `expect`, else None."""
    m = _ITEM.match(line)
    if m:
        return m if int(m.group(1)) == expect else None
    m = _ITEM_OCR.match(line)
    if m and m.group(1).translate(str.maketrans("lIO", "110")) == str(expect):
        return m
    return None


def items(text, start=None, scan=False):
    """{n: item text} of a report's numbered list: an item opens with "n)" at
    a line's start, n the next number, when the previous item has closed
    (its mover or recommendation line, an "Uwaga:" note, or the list's
    start); its text runs to that closing line. Numbers inside the quoted
    wording ("5) numer telefonu ...") are never taken for an item, because
    the item before has not closed. Stops at the signature.

    scan: the text is OCR's. An item must open as a change to the text does,
    and one whose number was misread is left out, the list going on at the
    next (up to SKIP on), rather than ending there."""
    lines = [x for l in (text or "").replace("\r", "").split("\n") for x in unrun(l)]
    i0 = 0
    if start is not None:
        joined, pos = "", None
        for i, l in enumerate(lines):
            if start.search(l):
                pos = i
                break
        if pos is None:
            return {}
        i0 = pos + 1
    out, cur, buf, closed, expect, ocr = {}, None, [], True, 1, scan
    for l in lines[i0:]:
        s = l.strip()
        if not s or s.startswith("=====PAGE"):
            continue
        if _SECTION_END.match(s):
            break
        m = item_number(s, expect) if closed else None
        if scan and closed and not m and cur is not None:
            for n in range(expect + 1, expect + 1 + SKIP):
                m = item_number(s, n)
                if m and _INSTRUCTS.match(s[m.end():]):
                    expect = n
                    break
                m = None
        if m:
            ocr = ocr or not m.group(1).isdigit()
        if m and (not ocr or _INSTRUCTS.match(s[m.end():])):
            if cur is not None:
                out[cur] = " ".join(buf).strip()
            cur, buf, closed, expect = expect, [s[m.end():]], False, expect + 1
            continue
        if _MOVER.match(s) or _UWAGA.match(s) or (_MOVER_LINE.search(s) and len(s) < 80):
            if cur is not None and not closed:
                out[cur] = " ".join(buf).strip()
            closed = True
            continue
        if cur is not None and not closed:
            buf.append(s)
    if cur is not None and cur not in out:
        out[cur] = " ".join(buf).strip()
    return out


def docx_styled(raw):
    """[(style, text)] of a Word file's body paragraphs, stdlib only."""
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        xml = z.read("word/document.xml").decode("utf-8", "replace")
    out = []
    for p in re.findall(r"<w:p[ >].*?</w:p>|<w:p/>", xml, re.S):
        sty = re.search(r'<w:pStyle w:val="([^"]+)"', p)
        text = "".join(re.findall(r"<w:t(?:\s[^>]*)?>([^<]*)</w:t>", p))
        if re.search(r"<w:tab/>", p) and not text:
            text = " "
        out.append(((sty.group(1) if sty else ""), html.unescape(text)))
    return out


_MARK = "OZNACZENIEPUNKTUWUCHWALESENACKIEJ"
_SENAT_END = re.compile(r"^\s*MARSZA[ŁL]EK\s+SENATU\b|^\s*uzasadnienie\s*$", re.I)


def senate_items(paras):
    """{n: poprawka text} of a Senate resolution: the n-th marker paragraph
    opens poprawka n; its text runs to the next marker or the signature."""
    out, cur, buf = {}, 0, []
    for sty, text in paras:
        if _SENAT_END.match(text or ""):
            break
        if sty.upper() == _MARK:
            if cur:
                out[cur] = " ".join(buf).strip()
            cur, buf = cur + 1, []
            if text.strip() and text.strip() not in ("–", "-"):
                buf.append(text.strip())
            continue
        if cur and text.strip():
            buf.append(text.strip())
    if cur:
        out[cur] = " ".join(buf).strip()
    return out


class Scanned(ValueError):
    """A print whose PDF is pictures of its pages."""


class PolandReader(amendtext.Reader):
    cc, table, key_col = "pl", "pl_divisions", "division_key"
    version = "1"

    def __init__(self, client):
        self.client = client
        self._tax = None
        self._prints = {}
        self._items = {}
        self._titles = {}
        self._past = {}
        self._ocr = set()

    def taxonomy(self):
        if self._tax is None:
            import importlib.util
            spec = importlib.util.spec_from_file_location(
                "pl_rollcalls_for_amendtext", os.path.join(ROOT, "tools", "pl_rollcalls.py"))
            pl = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(pl)
            self._tax = (pl.load_taxonomy(), pl.empty_watchlist(), None)
        return self._tax

    def candidates(self, conn):
        self._titles = {n: t for n, t in conn.execute("SELECT number, title FROM pl_prints WHERE term=10")}
        rows = conn.execute(
            "SELECT division_key, substr(voted_at, 1, 10), title, topic, print_numbers, areas, term "
            "FROM pl_divisions WHERE topic LIKE 'poprawk%' OR topic LIKE 'wniose%mniejszo%' "
            "ORDER BY voted_at DESC, division_key DESC")
        out = []
        for k, d, t, tp, pn, a, term in rows:
            out.append({"key": k, "date": d, "title": "{0} | {1}".format(tp or "", t or ""), "vote_title": t,
                        "topic": tp, "prints": json.loads(pn or "[]"), "areas": a, "term": term})
        return out

    def _choose(self, row, kind):
        """(print number, how) the vote's items are printed in, or (None, reason)."""
        prints = row.get("prints") or []
        term = int(row.get("term") or 10)
        # The stored titles are the 10th term's; prints are numbered afresh
        # each term, so an earlier one's come from its own record (fetch).
        titles = {p: ((self._titles.get(p) if term == 10 else self._past.get((term, p))) or "")
                  for p in prints}
        if kind == "senat":
            hit = [p for p in prints if re.match(r"\s*Uchwała\s+Senatu", titles[p], re.I)]
            return (hit[0], "senat") if len(hit) == 1 else (None, "{0} Senate resolution prints among {1}".format(
                len(hit), ", ".join(prints) or "none"))
        reports = [p for p in prints if re.match(r"\s*Sprawozdanie\s+Komisji", titles[p], re.I)
                   and not p.endswith("-A")]
        if kind == "poprawka":
            extra = [p for p in prints if p.endswith("-A")]
            if len(extra) > 1:
                # A government bill's own -A is its autopoprawka; the poprawki
                # are the additional report, the -A of the committee's report
                # (druki 2865, 2865-A, 3119 i 3119-A: 3119-A).
                extra = [p for p in extra if p[:-2] in reports] or extra
            if len(extra) == 1:
                return extra[0], "list"
            if len(extra) > 1:
                return None, "two additional reports ({0})".format(", ".join(extra))
            if len(reports) == 1:
                return reports[0], "second-reading"
            return None, "no additional report and {0} report prints among {1}".format(
                len(reports), ", ".join(prints) or "none")
        if len(reports) == 1:
            return reports[0], "minority"
        return None, "{0} report prints among {1}".format(len(reports), ", ".join(prints) or "none")

    def refs(self, row):
        kind = kind_of(row)
        nums = numbers(row.get("topic"))
        if not kind or not nums:
            return []
        p, how = self._choose(row, kind)
        return ["{0} {1}".format(kind, ",".join(str(n) for n in nums)), "druk {0}".format(p) if p else "?" + how]

    def _record(self, term, num):
        key = (term, num)
        if key not in self._prints:
            self._prints[key] = self.client.get_json(API.format(term=term, num=num), FEED, "print-{0}".format(num),
                                                     archive=False) or {}
        return self._prints[key]

    def _attachment(self, term, num, rec, ext):
        names = [a for a in rec.get("attachments") or [] if a.lower().endswith(ext)]
        if not names:
            return None, None
        url = API.format(term=term, num=num) + "/" + quote(names[0])
        return url, self.client.get_bytes(url, FEED, "print-{0}-{1}".format(num, ext.strip(".")), archive=False)

    def _pdf_text(self, raw):
        from src.prov_fetch import pdf_text
        text = pdf_text(raw)
        pages = text.split("=====PAGE")
        body = sum(len(p.strip()) for p in pages)
        if body < MIN_TEXT_PER_PAGE * max(1, len(pages)) // 3:
            raise Scanned("scanned, no text layer ({0} characters in {1} pages)".format(body, len(pages)))
        return text

    def fetch(self, row, refs):
        kind = kind_of(row)
        nums = numbers(row.get("topic"))
        term = row.get("term") or 10
        if int(term) != 10:
            try:
                for q in row.get("prints") or []:
                    if not q.endswith("-A") and (int(term), q) not in self._past:
                        self._past[(int(term), q)] = self._record(term, q).get("title") or ""
            except Exception as exc:                    # noqa: BLE001 - a gap, never fatal
                return amendtext.unreadable(refs, "print {0}: {1}".format(q, str(exc)[:140]))
            q, how = self._choose(row, kind)
            refs = [refs[0], "druk {0}".format(q) if q else "?" + how]
        if refs[1].startswith("?"):
            return amendtext.unreadable(refs, refs[1][1:])
        num = refs[1].split(" ", 1)[1]
        p, how = self._choose(row, kind)
        try:
            if (term, num, how) not in self._items:
                self._items[(term, num, how)] = self._read(term, num, how)
            found, src_print, url = self._items[(term, num, how)]
        except Exception as exc:                        # noqa: BLE001 - fail loud
            return amendtext.unreadable(refs, "print {0}: {1}".format(num, str(exc)[:140]))
        missing = [n for n in nums if not found.get(n)]
        if missing:
            return amendtext.unreadable(refs, "{0} {1} not found in print {2} ({3} items read)".format(
                "item" if len(missing) == 1 else "items", ", ".join(str(n) for n in missing), src_print, len(found)))
        label_kind = {"senat": "Senate poprawka", "poprawka": "poprawka", "mniejszosc": "wniosek mniejszości"}[kind]
        texts = [amendtext.entry("{0} {1} (druk {2})".format(label_kind, n, src_print), kind, "{0}#{1}".format(src_print, n),
                                 url, found[n], found[n], purpose_chars=PURPOSE_CHARS) for n in nums]
        return amendtext.Lookup("ok", refs=refs + [src_print] + (
            ["ocr:tesseract"] if (term, num) in self._ocr else []), texts=texts)

    def _read(self, term, num, how):
        """({n: item}, the print they are in, its URL) for one print; raises
        on a source failure (the caller makes it a gap). Read once a run."""
        rec = self._record(term, num)
        if how == "senat":
            url, raw = self._attachment(term, num, rec, ".docx")
            if raw is None:
                raise ValueError("Senate resolution {0} has no Word file".format(num))
            found = senate_items(docx_styled(raw))
            src_print = num
        elif how == "second-reading":
            extra = [a for a in rec.get("additionalPrints") or []
                     if re.search(r"poprawki\s+zgłoszone\s+w\s+czasie\s+drugiego\s+czytania", a.get("title") or "", re.I)]
            if len(extra) != 1:
                raise ValueError("report {0}: {1} print(s) of second-reading poprawki".format(num, len(extra)))
            src_print = extra[0]["number"]
            url, raw = self._attachment(term, src_print, extra[0], ".pdf")
            if raw is None:
                raise ValueError("print {0} has no PDF".format(src_print))
            found = items(self._pdf_text(raw))
        else:
            url, raw = self._attachment(term, num, rec, ".pdf")
            if raw is None:
                raise ValueError("print {0} has no PDF".format(num))
            start = _MINORITY_START if how == "minority" else _POPR_START
            try:
                found = items(self._pdf_text(raw), start)
            except Scanned as exc:
                # A typed report that was scanned: OCR (Tesseract, the Mini's),
                # and only items that open as a change to a text does.
                # Rendered whole: a page's own images (stamp, letters) read one by
                # one come out of order.
                from src import ocr
                if not ocr.available("pol"):
                    raise ValueError("{0}; {1}".format(exc, ocr.why_not("pol")))
                pages = ocr.rendered_pdf_text(raw, "pol")
                if not pages:
                    raise ValueError("{0}; OCR read nothing".format(exc))
                text = "\n".join(t for _, t in pages).replace("\u2014", "\u2013")
                found = items(text, start, scan=True)
                self._ocr.add((term, num))
            src_print = num
        return found, src_print, url


def make_reader(client):
    return PolandReader(client)
