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
    sheets with no text layer. Read by OCR on the Mini since 20 December
    2026, taking only items that open as a change to a text does (items(scan=
    True)); with no OCR it is a gap ("scanned, no text layer"), never a guess.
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
import shutil
import subprocess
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
# A stray dash before it is OCR's ("- – poseł K. Wnuk", 10/1410).
# OCR's dot for the dash before "posłowie" (". posłowie: B. Piecha", 6/3665).
_MOVER = re.compile(r"^\s*(?:[–_-](?:\s*[–-](?=\s))?|\.(?=\s*pos[łl]))\s*(?:pos(?:e[łl]|[łl]\w*)\b|KK?P\w*|KK\b|klub\w*|ko[łl]o\b|ko[łl]a\b|"
                    r"przyj[ąa][ćc]|odrzuci[ćc]|Komisj\w*|senator\w*|Prezydium|wnioskodaw\w*|Rz[ąa]d\w*|"
                    # the movers by initial ("– M. Suchoń, W. Wilk", druk 8/1896)
                    r"(?-i:[A-ZĄĆĘŁŃÓŚŹŻ]\.\s?[A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]+(?:-[A-ZĄĆĘŁŃÓŚŹŻ]\w+)?\s*(?:,|$)))", re.I)
# a mover with no dash, alone on a line ("Poseł Adrian Zandberg", the 2025
# budget's report, druk 10/857)
_SIGNED = re.compile(r"^\s*Pos[łl](?:owie|anki)\s*:?\s*$|"     # their names on the dashed lines below
                     r"^\s*Pos(?:e[łl]|[łl]anka|[łl]anki|[łl]owie)\s+[A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]+"
                     r"(?:[ -][A-ZĄĆĘŁŃÓŚŹŻ][\w-]+){1,3}(?:\s*,\s*[A-ZĄĆĘŁŃÓŚŹŻ][\w .-]+)*\s*$|"
                     # a club with no dash ("KP Konfederacja", "KP PSL- Kukiz15", 9/302-002)
                     r"^\s*KK?P\s+[A-ZĄĆĘŁŃÓŚŹŻ][\w\- ]{0,40}$")
_UWAGA = re.compile(r"^\s*Uwaga\s*:?\s*$|^\s*Uwaga\s*:", re.I)
# a mover and recommendation on one line, with no leading dash: "KP Razem – odrzucić"
_MOVER_LINE = re.compile(r"[–-]\s*(?:przyj[ąa][ćc]|odrzuci[ćc])\s*$", re.I)
_ITEM = re.compile(r"^\s*(?:[.,·]\s+)?(\d{1,3})\s?\)\s*")
# Case matters: "sprawozdawczym" inside a quoted article is not the signature
# (druk 3403-A ended at poprawka 12 of 17, 20 December 2026).
_SECTION_END = re.compile(r"^\s*(?:Warszawa,\s+dnia|Sprawozdawc[ay]\b|Przewodnicz\w*\s+Komisji)")
_ACT_COMMON = {w[:5] for w in ("niektórych", "innych", "oraz", "ustawy", "ustaw", "zmianie", "kodeks", "prawo",
                               "przepisy")}
# Or the list's own heading on a page of its own ("Wnioski mniejszości", 8/3461).
_MINORITY_START = re.compile(r"wnio\s?s\w*\s+mniej\s?szo\s?\w*\s*:|^\s*Wnioski\s+mniejszo\w*\s*$|"
                             # no colon ("następujące wnioski mniejszości", 7/3767)
                             r"następując\w*\s+wnios\w*\s+mniejszo\w*\s*$", re.I | re.M)
_POPR_START = re.compile(r"(?:r[aą]czy|wnosi|wnoszą)\b[^\n]{0,80}?(?:następujące\s+)?poprawk\w*\s*:?|wnos(?:[i1l]|zą)\s*:", re.I)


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


# THE PAST TERMS' WORDING (6th-8th terms, 2007-2019; 20 December 2026). The
# vote record says it in a sentence: "głosowanie nad przyjęciem 112. poprawki",
# "... poprawki 9. wraz z konsekwencją", "... poprawek 19. i 20.", "... 1.
# wniosku mniejszości", "... wniosków mniejszości od 3. do 5.", and the Senate's
# "głosowanie nad odrzuceniem 22. poprawki Senatu". A vote on a lettered part
# ("1. lit. c") or on a minority motion together with a poprawka names two
# lists, so it is never read (a gap, no refs).
_OLD_LEAD = re.compile(r"^\s*głosowanie\s+nad\s+(?P<how>przyjęciem|odrzuceniem)\s+(?:tożsam\w*\s+)?", re.I)
_OLD_TAIL = re.compile(r",?\s*(?:wraz\s+z\s+konsekwencj\w*|łącznie\s+z\s+konsekwencj\w*)\s*\.?\s*$", re.I)
_OLD_SAME = re.compile(r"(?<=mniejszości)(.*?)\s*,?\s*(?:oraz|i)\s+tożsam\w*\s+(?:\d{1,3}\.\s+)?poprawk\w*"
                       r"(?:\s+(?:nr\.?\s*)?\d{1,3}\.?)?\s*\.?\s*$", re.I)
_OLD_NUM = r"\d{1,3}\.?"
_OLD_ONE = r"(?:od\s+\d{1,3}\.?\s+do\s+\d{1,3}\.?|" + _OLD_NUM + r")"
_OLD_LIST = _OLD_ONE + r"(?:\s*(?:,|i|oraz)\s*" + _OLD_ONE + r")*"
_OLD = re.compile(
    r"^(?:(?P<pre>" + _OLD_LIST + r")\s+)?(?P<what>poprawk[aiey]|poprawek|wniosku\s+mniejszości|wniosków\s+mniejszości)"
    r"(?P<senat0>\s+Senatu)?(?:\s*:)?(?:\s+(?:nr\.?\s*)?(?P<post>" + _OLD_LIST + r"))?(?P<senat>\s+Senatu)?\s*\.?\s*$", re.I)


def old_form(topic):
    """(kind word, [numbers], 'Senatu' named, przyjęciem/odrzuceniem) of a past
    term's vote topic, or None when it is not one plain list. A topic with no
    number ("głosowanie nad przyjęciem poprawki") gives []."""
    t = " ".join((topic or "").split())
    m = _OLD_LEAD.match(t)
    if not m:
        return None
    # "1. wniosku mniejszości oraz tożsamej poprawki 1.": the poprawka is the
    # motion's own words again (tożsama, identical), so the motion is read.
    rest = _OLD_SAME.sub("", t[m.end():])
    rest = _OLD_TAIL.sub("", _OLD_TAIL.sub("", rest))
    o = _OLD.match(rest)
    if not o or (o.group("pre") and o.group("post")):
        return None
    what = "mniejszosc" if "mniejszo" in o.group("what").lower() else "poprawka"
    nums = _old_numbers(o.group("pre") or o.group("post") or "")
    if nums is None:
        return None
    return what, nums, bool(o.group("senat") or o.group("senat0")), m.group("how").lower()


def _old_numbers(text):
    text = text.strip()
    if not text:
        return []
    out = []
    for r in re.finditer(r"od\s+(\d+)\.?\s+do\s+(\d+)\.?", text):
        a, b = int(r.group(1)), int(r.group(2))
        if not a < b <= a + 200:
            return None
        out.extend(range(a, b + 1))
    out += [int(x) for x in re.findall(r"\d+", re.sub(r"od\s+\d+\.?\s+do\s+\d+\.?", " ", text))]
    return sorted(set(out)) or None


_SENAT_TITLE = re.compile(r"(?:stanowisk\w*|uchwa\w*|poprawk\w*)\s+Senatu", re.I)


def kind_of(row):
    """'senat' / 'poprawka' / 'mniejszosc' / None."""
    topic = row.get("topic") or ""
    if _MNIEJ.match(topic):
        return "mniejszosc"
    if _POPR.match(topic):
        return "senat" if _SENAT_VOTE.search(row.get("title") or "") else "poprawka"
    old = old_form(topic)
    if old:
        what, _, senat, how = old
        if what == "mniejszosc":
            return "mniejszosc"
        # The Sejm votes to REJECT a Senate poprawka; the title names the Senate.
        if senat or (how == "odrzuceniem" and _SENAT_TITLE.search(row.get("title") or "")):
            return "senat"
        if how == "odrzuceniem":
            return None                     # a rejection with no Senate named: not said which list
        return "poprawka"
    return None


def vote_numbers(row):
    """The item numbers a vote names, either wording; [] = none or not plain."""
    nums = numbers(row.get("topic"))
    if nums:
        return nums
    old = old_form(row.get("topic"))
    return old[1] if old else []


def sole(row):
    """A vote on "poprawka"/"głosowanie nad przyjęciem poprawki" with no number:
    the list's only item, read only when the print has exactly one."""
    t = " ".join((row.get("topic") or "").split()).rstrip(". ")
    if re.match(r"^poprawka$", t, re.I):
        return True
    old = old_form(row.get("topic"))
    return bool(old and old[1] == [])


# A number the print's own OCR read as letters: "l)" for 1), "ll)" for 11).
_ITEM_OCR = re.compile(r"^\s*(?:[.,·]\s+)?([\dlIO](?: ?[\dlIO]){0,2})\s?\)\s*(?=\S)")    # "l O)" is 10) (7/2292-A)
# In such a print the margin's marks fall out of place among the lines, so a
# number inside the quoted wording can look like the next item ("7) zawiera w
# imieniu gminy umowę"): there an item must open as a change to the text does.
# "1) a) w art. 16 ..." (the 2025 budget's Senate resolution, 10/919) opens
# with its first letter.
_INSTRUCTS = re.compile(r"(?:a\)\s*)?(?:wa\s?rt|(?:w\s?|po\s?|przed\s+)?(?:art|ust|pkt|rozdz|dzia[łl]|tyt|za[łl])|doda[ćj]|skre[śs]l|"
                        r"u[żz]yt|w\s+ca[łl]|nada[ćj]|w\s+projek|w\s+tytule|w\s+uzasadnien|w\s+ustawie|projekt\w*\s|"
                        r"(?:w\s+)?preambu|(?:w\s+)?akapi|(?:w\s+)?odno[śs]nik|"
                        # a budget's changes ("W części 16 – ... zmniejszyć wydatki", 9/1616-A)
                        r"w\s+cz[ęe][śs]ci\s+\d|w\s+za[łl][ąa]czniku|"
                        r"w\s*:\s*$|"                  # "2) w:" over its lettered changes (9/1036-A)
                        r"(?:w|po|przed)\s+(?:\w+\s+)?akapi|"       # "przed pierwszym akapitem" (10/1169-001)
                        r"odrzuci[ćc]\s+projekt|"                    # a motion to reject on a sheet (8/20-001)
                        r"(?:po|w)\s+dodawan\w*\s|"                 # "po dodawanym art. 31a" (9/2698-001)
                        r"na\s+(?:pocz[ąa]tku|ko[ńn]cu)\s|"
                        r"tre[śs][ćc]i?\s+(?:projektu|uchwa[łl])|w\s+zmianie\s+\d|dotychczasow\w*\s+(?:art|ust|pkt)|og[óo]ln\w*\s+okre[śs]len|uchwa[łl]\w*\s+nada[ćj]\s)", re.I)     # "Treść projektu uchwały otrzymuje brzmienie:" (10/2830-001)   # "na początku trzeciego akapitu" (7/210-A)
# "uchwale nadać brzmienie:" (8/923-942-001, Family Rights Day 2016)
OCR_PAGES = 120              # pages of a scanned print read by OCR
FORCED_OCR_PAGES = 30        # longest typed print read again by OCR when its numbers are lost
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
    if m and m.group(1).replace(" ", "").translate(str.maketrans("lIO", "110")) == str(expect):
        return m
    return None


_PAGE_NUMBER = re.compile(r"^[–-]?\s*\d{1,3}\s*[–-]?$")     # a scan's page number, alone on its line


def _renumber_between(lines, i0):
    """OCR's misread item number between two read ones ("7) ...", "6) w art.
    1 skreślić pkt 107;", "9) ...", 9/2907-A): an item opening a change,
    whose number is neither of its neighbours' successor, between n) and
    n+2), is n+1)."""
    at = [(j, int(m.group(1)), m) for j in range(i0, len(lines))
          for m in [_ITEM.match(lines[j])]
          if m and _INSTRUCTS.match(lines[j][m.end():].lstrip("*«»©\u2022 –"))]
    for (j0, n0, _), (j, n, m), (j2, n2, _) in zip(at, at[1:], at[2:]):
        if n2 == n0 + 2 and n != n0 + 1 and j2 - j0 < 80:
            lines[j] = lines[j][:m.start(1)] + str(n0 + 1) + lines[j][m.end(1):]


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
    # A number alone on its line ("1)" over "a) w tytule ...", 9/1036-A; the
    # budget's motions, 10/857) opens the item its next line starts.
    joined_lines = []
    for x in lines:
        if joined_lines and re.match(r"^\s*[\dlIO]{1,3}\s?\)\s*$", joined_lines[-1]) and x.strip() \
                and not x.startswith("=====PAGE"):
            joined_lines[-1] = joined_lines[-1].rstrip() + " " + x.strip()
        else:
            joined_lines.append(x)
    lines = joined_lines
    # (An item whose changes are tiret-led, "4)" over "– w art. 6 ...", 9/1390-A:
    # the opening's dash is stripped before it is matched as a change.)
    # A mover's dash alone on its line, the mover on the next ("–" then
    # "poseł A. Dziambor", 9/1895 with the Mini's pypdf 6.14): one line.
    joined_lines = []
    for x in lines:
        if joined_lines and joined_lines[-1].strip() in ("–", "-") and x.strip() \
                and _MOVER.match("– " + x.strip()):
            joined_lines[-1] = joined_lines[-1].strip() + " " + x.strip()
        else:
            joined_lines.append(x)
    lines = joined_lines
    dotted = _dot_items(lines) if start is None else {}      # a sheet's list only, never a report's bill text
    if dotted:
        return dotted
    i0 = 0
    if start is not None:
        joined, pos = "", None
        for i, l in enumerate(lines):
            if start.search(l):
                pos = i
                break
        if pos is None:
            # The opening broken over two lines ("następujące wnioski\nmniejszości:",
            # druk 2093): the list starts after the second.
            for i in range(len(lines) - 1):
                if start.search(lines[i] + " " + lines[i + 1]):
                    pos = i + 1
                    break
        if pos is None:
            # With an empty line between ("następujące wnioski", "", "mniejszości:",
            # OCR, 9/1593): the line after the next one with text.
            for i in range(len(lines) - 2):
                if lines[i].strip() and not lines[i + 1].strip() and start.search(lines[i] + " " + lines[i + 2]):
                    pos = i + 2
                    break
        if pos is None:
            return {}
        i0 = pos + 1
        while i0 < len(lines):
            if start.search(lines[i0]) and re.search(r"poprawkę", lines[i0]):
                i0 += 1     # "wnosi:" over "Wysoki Sejm raczy następującą poprawkę:" (OCR, 6/490-A)
                continue
            here = next((j for j in range(i0, min(i0 + 4, len(lines))) if lines[j].strip()), None)
            nxt = None if here is None else next(
                (j for j in range(here + 1, min(here + 3, len(lines))) if lines[j].strip()), None)
            if nxt is None or not re.search(r"\braczy\b", lines[here]) \
                    or not re.match(r"\s*poprawk\w*\s*:\s*$", lines[nxt]):
                break
            # The same broken over two lines ("W y s o k i  S e j m  raczy
            # następującą" then "poprawkę:", 10/67-A with the Mini's pypdf)
            i0 = nxt + 1
            break
        # The first number misread in a bad text layer ("I ) tytułowi ustawy
        # nadać brzmienie:" over "2) w art. 1 ...", 6/2184-A): the list's
        # first item is 1.
        for j in range(i0, min(i0 + 4, len(lines))):
            if lines[j].strip() and not re.match(r"^\s*[\dlI|]{1,3}\s?\)", lines[j]) \
                    and re.match(r"\s*wa\s?rt\.\s*\d+\w*\s*:\s*$", lines[j]) and any(
                    re.match(r"^\s*2\)\s", x) for x in lines[j + 1:j + 30]) and not any(
                    re.match(r"^\s*1\)\s", x) for x in lines[j + 1:j + 30]):
                # The first number lost altogether ("w art. 1:" over its
                # lettered changes, then "2) w art. 1 ...", 9/2580-A)
                lines[j] = "1) " + lines[j].strip()
                break
            if re.match(r"^\s*1[5S]\s+w\s?art", lines[j]) and any(
                    re.match(r"^\s*2\)\s", x) for x in lines[j + 1:j + 30]):
                # "1)" read as "15" ("15 wart. I w pkt 22", 10/2761-A)
                lines[j] = re.sub(r"^(\s*)1[5S]\s+", r"\g<1>1) ", lines[j])
                break
            if re.match(r"^\s*[\dlI|]{1,3}\s?\)", lines[j]):
                # Only "I )" and "|)": an "l)" stays a letter-read one, its
                # list then taking only changes as items.
                lines[j] = re.sub(r"^(\s*)(?:I\s+|\|\s?)\)", r"\g<1>1)", lines[j])
                break
        headed = _headed(lines[i0:])
        if headed:
            return headed
        if _unnumbered(lines[i0:]):
            # ONE motion, unnumbered ("następujący wniosek mniejszości" then
            # "art. 6-9 nadać brzmienie:", 6/1003): the points of its quoted
            # article are not motions.
            return _single(lines[i0:])
    if scan:
        _renumber_between(lines, i0)
    out, cur, buf, closed, expect, ocr = {}, None, [], True, 1, scan
    for l in lines[i0:]:
        s = l.strip()
        if scan:
            s = re.sub(r"^[iIl|]\s+(?=\d{1,3}\s?\))", "", s)     # OCR's speck before a number ("i 4) w art.", 9/2445-A)
        if not s or s.startswith("=====PAGE") or (scan and _PAGE_NUMBER.match(s)):
            continue
        if cur is not None and s.startswith("Sporządzono w Biurze Legislacyjnym"):
            break                       # the sheet's foot (10/762-002)
        if _SECTION_END.match(s) and cur is not None and closed:
            # A sheet's own date heads it (druk 376-001); never a line of a
            # quoted article ("Przewodniczący Komisji może ...", 10/2563-A).
            break
        m = item_number(s, expect) if closed else None
        last = next((x for x in reversed(buf) if not _PAGE_NUMBER.match(x.strip())), "") if buf else ""
        if not closed and cur is not None and buf and (
                # or "”." closing a whole change, in a club's sheet with no
                # movers ("1) Tytuł uchwały otrzymuje brzmienie: „...”." then
                # "2) Treść uchwały ...", 10/473-001)
                (last.rstrip().endswith(";") or last.rstrip().endswith(("”.", "\".")))
                and (scan or sum(quote_depth(x) for x in buf) == 0)
                # or "," in a typed text, every quotation closed ("1) w art. 3
                # dodać wyrazy „Bankowego Funduszu Gwarancyjnego”," then "2)
                # w art. 4 ...", the motions signed once, 6/1141)
                or (not scan and last.rstrip().endswith(",") and sum(quote_depth(x) for x in buf) == 0)):
            # (In a scan OCR's quotation marks are no guide: "w art. 180” w
            # § 7" for 180^4, "„§ 1 albo § 1*;" for "§ 1”;", 10/762-002. The
            # number expected, opening a change, after a ";" serves.)
            # Motions signed once for all ("– poseł J. Kowalski" after the
            # third, druk 10/3227): the next number opens one once every
            # quotation has closed and the item before ends its change (";").
            m = item_number(s, expect)
            if m and not _INSTRUCTS.match(s[m.end():].lstrip("*«»©\u2022 –")):
                m = None
        if scan and closed and not m and cur is not None:
            for n in range(expect + 1, expect + 1 + SKIP):
                m = item_number(s, n)
                if m and _INSTRUCTS.match(s[m.end():].lstrip("*«»©\u2022 –")):
                    expect = n
                    break
                m = None
        elif closed and not m and cur is not None:
            # A number the print itself leaves out (the 2020 budget's report
            # goes 187) to 189), druk 9/204, 22 December 2026): after a closed
            # item, the next printed number goes on.
            for n in range(expect + 1, expect + 1 + SKIP):
                m = _ITEM.match(s)
                if m and int(m.group(1)) == n and (not ocr or _INSTRUCTS.match(s[m.end():].lstrip("*«»©\u2022 –"))):
                    expect = n
                    break
                m = None
        if m:
            ocr = ocr or not m.group(1).isdigit()
        if m and (not ocr or _INSTRUCTS.match(s[m.end():].lstrip("*«»©\u2022 –"))):
            if cur is not None:
                out[cur] = " ".join(buf).strip()
            cur, buf, closed, expect = expect, [s[m.end():]], False, expect + 1
            continue
        if _MOVER.match(s) or _UWAGA.match(s) or (_MOVER_LINE.search(s) and len(s) < 80) or _SIGNED.match(s):
            if cur is not None and not closed:
                out[cur] = " ".join(buf).strip()
            closed = True
            continue
        if cur is not None and not closed:
            buf.append(s)
    if cur is not None and cur not in out:
        out[cur] = " ".join(buf).strip()
    if not out and start is not None:
        out = _single(lines[i0:])
    elif not out:
        # A second-reading sheet with ONE poprawka ("Poprawka zgłoszona w
        # czasie drugiego czytania ... (druki nr 1431 i 1571)", 10/1571-001):
        # its text, after the heading's prints, unnumbered.
        # The last such line: a club's covering letter names the print too
        # before its poprawka (10/2830-001).
        at = [i for i, l in enumerate(lines) if re.match(r"\s*\(druk(?:i|u)?\s+nr\b", l)]
        for i in reversed(at):
            out = _single(lines[i + 1:])
            if out:
                break
        if not out:
            # No prints named under the heading ("Poprawka zgłoszona w
            # czasie drugiego czytania ... do projektu uchwały ... w sprawie
            # Sprawozdania Krajowej Rady Radiofonii i Telewizji z działalności
            # w 2012 r." then "Treści uchwały nadać brzmienie:", 7/1461-001):
            # from the first change within the heading's next lines.
            # The heading may break after "Poprawka" (10/1195-001).
            head = next((i for i, l in enumerate(lines) if re.search(r"Poprawk\w*\s+zg[łl]oszon|^\s*Poprawk[ai]\s*$", l)), None)
            if head is not None:
                first = next((i for i in range(head + 1, min(head + 12, len(lines)))
                              if _INSTRUCTS.match(lines[i].strip()) and not re.match(r"\s*ustaw", lines[i])
                              and re.search(r"brzmieni|skre[śs]l|doda|zast[ąę]p", lines[i])), None)
                if first is not None:
                    out = _single(lines[first:])
    return out


# A second-reading poprawki sheet's title: "poprawki zgłoszone w czasie
# drugiego czytania", "zestawienie poprawek zgłoszonych w drugim czytaniu"
# (8/693), "zgłoszone poprawki i wnioski" (8/20-001).
# "poprawki do projektu ustawy zgłoszone w czasie drugiego czytania" (9/1424),
# "poprawki po drugim czytaniu ustawy" (9/625).
_SHEET_TITLE = re.compile(r"popraw\w*\s+(?:do\s+projektu\s+\w+\s+)?zgłoszon\w*\s+w\s+(?:czasie\s+)?drugi\w*\s+czytani|"
                          r"zgłoszone\s+poprawki|popraw\w*\s+po\s+drugim\s+czytaniu", re.I)
# Titled only by what it holds, after the prints it belongs to: "Do druku nr
# 3013 - poprawki", "Do druków 3622 i 3701 - poprawki do projektu ustawy.",
# "Do druku nr 2731 - 2781 - Wnioski i poprawki" (term 8, 2017-19). Read
# only when no print has the full title.
# Also "- poprawka", "- poprawki do uchwały", "- poprawka do projektu uchwały",
# "- poprawki do ustawy o Krajowym Zasobie Nieruchomości" (8/1774) and
# "- wnioski i poprawki do Regulaminu Sejmu" (8/2755).
_SHEET_TITLE_SHORT = re.compile(r"zestawienie\s+poprawek(?!\s+Senat)|"     # 9/107, 8/161
                                # "poprawki w drugim czytaniu" (7/3351), "poprawka
                                # zgłoszona podczas II czytania" (8/2205)
                                r"popraw\w*\s+(?:zg[łl]oszon\w*\s+)?(?:w|podczas)\s+(?:czasie\s+)?(?:II|drugi\w*)\s+czytani|"
                                r"[-–]\s*(?:wnioski\s+i\s+)?poprawk[ia](?:\s+i\s+wnioski)?"
                                r"(?:\s+do\s+(?:projektu\s+)?(?:ustawy|uchwały)(?:\s+o\s[^;]*)?|\s+do\s+projektu|"
                                r"\s+do\s+Regulaminu\s+Sejmu)?\s*\.?\s*$", re.I)
_HEADED = re.compile(r"^\s*Wniosek\s+nr\s+(\d{1,3})\s*$", re.I)


def _headed(lines):
    """{n: motion text} of a list headed "Wniosek nr N" over each motion, its
    own changes numbered 1), 2) ... inside (a whole alternative bill, druk
    7/370): each runs from its heading to its mover; {} when the list is not
    laid out so (the first heading is not "Wniosek nr 1", or only one)."""
    heads = [(i, int(m.group(1))) for i, l in enumerate(lines) for m in [_HEADED.match(l)] if m]
    if len(heads) < 2 or heads[0][1] != 1 or [n for _, n in heads] != list(range(1, len(heads) + 1)):
        return {}
    first = next((i for i, l in enumerate(lines) if l.strip() and not l.startswith("=====PAGE")), None)
    if first != heads[0][0]:
        return {}                       # numbered motions before the first heading: not this layout
    out = {}
    for k, (i, n) in enumerate(heads):
        end = heads[k + 1][0] if k + 1 < len(heads) else len(lines)
        buf = []
        for l in lines[i + 1:end]:
            t = l.strip()
            if not t or t.startswith("=====PAGE"):
                continue
            if _MOVER.match(t) or _SIGNED.match(t) or _SECTION_END.match(t):
                break
            buf.append(t)
        if buf:
            out[n] = " ".join(buf)
    return out


_DOT_ITEM = re.compile(r"^(\s*)(\d{1,3}|Il|I|l)\.\s+(?=\S)")


def _dot_items(lines):
    """{n: text} of a list numbered "1. W art. 1 ...", "2. ..." (the 2025
    sheets, 10/1973-001, their changes' own points "1)", "2)" inside; a
    club's 2017 list, 8/1726-1774-001): when at least three lines open so as
    changes, numbered on from 1 in order (OCR's "Il." is 11). Each runs to
    the next, or to its mover or the signature. {} for any other list."""
    def num(tok):
        return {"I": 1, "l": 1, "Il": 11}.get(tok) or int(tok)
    hits = []
    for i, l in enumerate(lines):
        m = _DOT_ITEM.match(l)
        if m and _INSTRUCTS.match(l[m.end():]):
            hits.append((i, num(m.group(2)), m.end()))
    nums = [n for _, n, _ in hits]
    if len(hits) < 3 or nums[:2] != [1, 2] or nums != sorted(set(nums)):
        return {}
    out = {}
    for k, (i, n, at) in enumerate(hits):
        end = hits[k + 1][0] if k + 1 < len(hits) else len(lines)
        buf = [lines[i][at:].strip()]
        for l in lines[i + 1:end]:
            t = l.strip()
            if not t or t.startswith("=====PAGE"):
                continue
            if _MOVER.match(t) or _SIGNED.match(t) or _SECTION_END.match(t) or re.match(
                    r"(?:PRZEWODNICZ|UZASADNIENIE)", t):
                break
            buf.append(t)
        out[n] = " ".join(buf).strip()
    return out


def _unnumbered(lines):
    """True when the list's first line is a change with no number and the
    list closes (its mover) before any "1)" outside a quotation."""
    body = [l.strip() for l in lines if l.strip() and not l.startswith("=====PAGE")]
    if body:
        body[0] = body[0].lstrip(",.|;«»©® ")    # OCR's specks before the change ("; w art. ]", 6/490-A)
    if not body or item_number(body[0], 1) or not _INSTRUCTS.match(body[0]) or _SECTION_END.match(body[0]):
        return False
    depth = 0
    for t in body:
        if depth <= 0 and item_number(t, 1):
            return False
        if _MOVER.match(t) or _SIGNED.match(t) or _UWAGA.match(t) or (depth <= 0 and _SECTION_END.match(t)):
            # A motion to reject the bill heads a numbered list ("odrzucić
            # projekt ustawy" then "1 ) w art. 1 ..." and "2) ...", 8/197-A):
            # the list's, not one unnumbered change.
            if re.match(r"odrzuci[ćc]\s+projekt", body[0], re.I) and any(
                    item_number(x, 1) for x in body) and any(item_number(x, 2) for x in body):
                return False
            return True
        depth += quote_depth(t)
    return False


def _single(lines):
    """A report with ONE change ("raczy następującą poprawkę:", druk 67-A;
    "raczy poprawkę:", 3490-A) prints it with no number: its text, from the
    opening to the mover or recommendation, is item 1 when it opens as a
    change to a text does."""
    buf = []
    for l in lines:
        s = l.strip()
        if not s or s.startswith("=====PAGE"):
            continue
        if _SECTION_END.match(s) or _MOVER.match(s) or _UWAGA.match(s) or (_MOVER_LINE.search(s) and len(s) < 80) \
                or re.match(r"(?:UZASADNIENIE|Uzasadnienie)\s*$", s):
            break
        if not buf and (_POPR_START.search(s) or _MINORITY_START.search(s) or re.search(r"S\s?e\s?j\s?m", s)):
            continue                    # "wnosi:" then "Wysoki Sejm raczy poprawkę:"
        if not buf:
            s = s.lstrip(",.|;«»©® ")
            if re.match(r"[-–]\s+\S", s) and _INSTRUCTS.match(s[1:].lstrip()):
                s = s[1:].lstrip()      # "- art. 4 nadać brzmienie:" (6/2397-A)
        if not buf and not _INSTRUCTS.match(s) and not _INSTRUCTS.match(re.sub(r"^[„\"]?\d{1,3}\)\s*", "", s)):
            # (A poprawka quoting the bill's own points: "„2) w art. 32 po
            # ust. 6 dodaje się ust. 6a ...", 10/1372-A.)
            return {}
        buf.append(s)
    return {1: " ".join(buf).strip()} if buf else {}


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
_SENAT_START = re.compile(r"następujące\s+poprawk\w*\s*:?|wprowadza\s+(?:do\s+jej\s+tekstu\s+)?(?:następujące\s+)?poprawk", re.I)
_SENAT_START_LOOSE = re.compile(r"wprowadza\s+(?:do\s*jej\s+tekstu\s+)?nast\s?ę\s?p\s?u\s?j\s?ą\s?c\w*\s+poprawk", re.I)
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
    if not out:
        # ONE poprawka, unmarked ("wprowadza do jej tekstu następującą
        # poprawkę:" then "–" and "w art. 1 skreśla się pkt 1.", 7/771): the
        # paragraphs after the preamble, to the signature.
        opened = False
        for sty, text in paras:
            t = (text or "").strip()
            if _SENAT_END.match(text or ""):
                break
            if opened and t and t not in ("–", "-"):
                buf.append(t)
            elif re.search(r"następującą\s+poprawkę\s*:\s*$", t):
                opened, buf = True, []
        if opened and buf:
            out[1] = " ".join(buf).strip()
    return out


# -- past terms ------------------------------------------------------------------
#
# PAST TERMS (6th-8th, 2007-2019; 20 December 2026). Their vote records name no
# print: the title is the agenda item alone ("Pkt 7. porz. dzien. Sprawozdanie
# Komisji o rządowym projekcie ustawy o zmianie ustawy - Prawo oświatowe ...").
# The bill's own process record in the Sejm API (/sejm/term8/processes/2861)
# names its prints by stage (the committee's report 2951, the additional
# report 2951-A, the Senate's resolution 3031) and lists the sitting and title
# of the votes taken on it at second and third reading. The 4,150 bills' records
# of the three terms are closed and do not change, so they are read once
# (tools/pl_past_processes.py) into data/pl-past-processes.json.
#
# THE LINK. A vote on poprawki or minority motions takes the prints of the
# process whose recorded vote has its sitting and its title, word for word (the
# votes on one agenda item share its title). A vote on a Senate poprawka
# (these records rarely list one) takes the process whose Senate resolution was
# considered at its sitting AND whose resolution's title (or the bill's own,
# "Rządowy projekt ustawy ...") names the same act as the vote's title, word
# for word after "w sprawie ustawy" (never "the only one
# at the sitting": the file may not hold every bill yet). Anything else, or
# two, is no print (a gap). A bill missing from the file links no vote.

INDEX = os.path.join(ROOT, "data", "pl-past-processes.json")
# CHAIR (9th term, 2019-2023; 22 December 2026): 2,685 of its amendment votes
# say only "głosowanie nad przyjęciem poprawki" and name no print. The chair
# named both before each vote ("za odrzuceniem poprawek 1., 5. i 8.", "(druki
# nr 1108 i 1110)"); tools/pl_chair_votes.py matched each to its vote by the
# counts read out and wrote data/pl-chair-votes.json: {key: {q, prints}}.
CHAIR = os.path.join(ROOT, "data", "pl-chair-votes.json")


def load_index(path=INDEX):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def _norm(text):
    t = (text or "").replace("\u2013", "-").replace("\u2014", "-").replace("\u00a0", " ")
    t = re.sub(r"\s+-|-\s+", " - ", t)       # "ustawy -Kodeks" is "ustawy - Kodeks" (8/932)
    return " ".join(t.split()).strip(" .").lower()


def act_name(title):
    """The act a title names after "w sprawie ustawy"/"do ustawy", normalised."""
    # "o stanowisku Senatu w ustawy o ..." (sic, 6/32)
    m = re.search(r"(?:w\s+sprawie|\bdo|projekt\w*|Senatu\s+w)\s+ustaw[yi]\s+(.*)$", title or "", re.I | re.S)
    return _norm(m.group(1)) if m else None


def same_act(vote_title, print_title):
    """A vote's agenda title and a print's title are about the same bill (the
    chair's prints for a 9th-term vote are checked against it): at least half
    the vote title's own words (their first five letters, past the words
    every report has) are in the print's title. Joined bills ("o poselskich
    projektach ustaw: ...") and a shortened agenda title still agree."""
    def words(t):
        t = re.sub(r"^\s*Pkt\.?\s*\d+\.?\s*porz\.\s*dzien\.\s*", "", t or "")
        return {w[:5] for w in re.findall(r"\w+", _norm(t)) if len(w) >= 5 and w[:5] not in _COMMON}
    a, b = words(vote_title), words(print_title)
    return bool(a and b) and len(a & b) >= max(1, len(a) / 2)


_COMMON = {w[:5] for w in ("sprawozdanie", "komisji", "projekcie", "projektach", "projektu", "ustawy", "ustaw",
                           "zmianie", "niektórych", "innych", "poselskim", "poselskich", "rządowym", "obywatelskim",
                           "senatu", "uchwale", "sprawie", "przedstawionym", "prezydenta", "rzeczypospolitej",
                           "polskiej", "dotyczących", "oraz", "dodatkowe",
                           # the reading the agenda names ("- trzecie czytanie", 9/204)
                           "pierwsze", "drugie", "trzecie", "czytanie")}


def index_prints(index, term, sitting, title, kind):
    """The prints a past term's vote links to, [] when none or not unique.
    The titles _choose reads go with them ((number, title) pairs)."""
    procs = (index.get(str(term)) or {}).get("processes") or []
    if sitting is None or not procs:
        return []
    sitting = int(sitting)
    if kind == "senat":
        name = act_name(title)
        hit = [p for p in procs if sitting in (p.get("senate_sittings") or [])
               and name and name in (act_name(p.get("senate_title")), act_name(p.get("title")))]
        if not hit and name:
            hit = _renamed(procs, sitting, name)
        if len({tuple(p.get("senate") or []) for p in hit}) != 1:
            # Two acts of one name at the sitting (two "Prawo o ruchu
            # drogowym" amendments, 6/29, Pkt 22 and 23): the bill whose own
            # record lists this vote, agenda item and all, is the one.
            want = _norm(title)
            own = [p for p in procs if p.get("senate") and any(
                v[0] == sitting and _norm(v[1]) == want for v in p.get("votes") or [])]
            if own:
                hit = own
        # Several bills joined into one act share its resolution: one print.
        if len({tuple(p.get("senate") or []) for p in hit}) != 1:
            return []
        return [[n, "Uchwała Senatu"] for n in hit[0].get("senate") or []]
    want = _norm(title)
    hit = [p for p in procs if any(v[0] == sitting and _norm(v[1]) == want for v in p.get("votes") or [])]
    m = re.match(r"\s*Wyniki\s+głosowania\s+nad\s+popraw\w*.*?\bdo\s+(?:pilnego\s+)?projektu\s+ustawy\s+(.*)$",
                 title or "", re.I | re.S)
    if not hit and m:
        # 2008's records name the bill, not the agenda item: "Wyniki
        # głosowania nad poprawką nr 4. do pilnego projektu ustawy o zmianie
        # ustawy o Służbie Celnej." (6/9) is the bill whose own record holds
        # "Wyniki głosowania nad całością ... projektu ustawy" with that name.
        def words(t):
            return {w for w in re.findall(r"\w+", _norm(t)) if w != "o"}
        name = words(m.group(1))
        hit = [p for p in procs if any(v[0] == sitting and words((re.match(
            r"\s*Wyniki\s+głosowania\s+nad\s+całością\s+(?:pilnego\s+)?projektu\s+ustawy\s+(.*)$", v[1] or "",
            re.I | re.S) or re.match(r"()", "")).group(1)) == name for v in p.get("votes") or [])]
        if len(hit) != 1:
            return []
    if not hit:
        # The poprawki voted at a sitting before the bill's record lists it
        # (second reading at 44, third at 57 "- kontynuacja": the animal
        # protection act, 8/1509): the one bill with that agenda title,
        # stage and "kontynuacja" aside, at any sitting.
        def bare(t):
            t = re.sub(r"^\s*pkt\.?\s*\d+\.?\s*(?:porz\.\s*dzien\.\s*)?", "", _norm(t))
            return re.sub(r"(?:\s+-\s+(?:drugie|trzecie)\s+czytanie|\s+-\s+kontynuacja|\s+-\s+g[łl]osowanie)+$", "", t)
        want_bare = bare(title)
        if want_bare.startswith("sprawozdanie komisji o ") and "senatu" not in want_bare and len(want_bare) > 60:
            hit = [p for p in procs if any(bare(v[1]) == want_bare for v in p.get("votes") or [])]
            if len(hit) != 1:
                hit = []
    out = []
    for p in hit:
        for n in p.get("reports") or []:
            pair = [n, "Dodatkowe sprawozdanie Komisji" if n.endswith("-A") else "Sprawozdanie Komisji"]
            if pair not in out:
                out.append(pair)
    if not out and len(hit) == 1:
        # A bill passed with no committee report (all three readings at one
        # sitting, the COVID-19 acts of 27-28 March 2020, 9/8): its
        # poprawki sheet hangs on the bill's own print.
        out = [[hit[0]["n"], hit[0].get("title") or "projekt ustawy"]]
    return out


def _renamed(procs, sitting, name):
    """The bill at the sitting whose act the Sejm renamed on the way ("o
    udostępnianiu informacji o środowisku ..." began as "o udziale
    społeczeństwa w ochronie środowiska ...", 6/23; 711 of 899 Senate votes
    linked no print, 22 December 2026): at least 60% of the act's own words
    in the bill's title, and a clear lead (a quarter) over the next bill,
    unless both share one resolution."""
    def words(t):
        return {w[:5] for w in re.findall(r"\w+", _norm(t or "")) if len(w) >= 4 and w[:5] not in _ACT_COMMON}
    a = words(name)
    if not a:
        return []
    scored = []
    for p in procs:
        if sitting in (p.get("senate_sittings") or []) and p.get("senate"):
            b = words(act_name(p.get("senate_title"))) | words(act_name(p.get("title")))
            scored.append((len(a & b) / len(a), p))
    for rank in (lambda x, y: len(x & y) / len(x),                # most of the act's words in the bill's title
                 lambda x, y: len(x & y) / len(x | y)):           # the two titles alike (Jaccard)
        tier = sorted(((rank(a, words(act_name(p.get("senate_title"))) | words(act_name(p.get("title")))), p)
                       for _, p in scored), key=lambda x: -x[0])
        if tier and tier[0][0] >= 0.6 and (len(tier) == 1 or tier[0][0] - tier[1][0] >= 0.25 or
                                           tuple(tier[0][1]["senate"]) == tuple(tier[1][1]["senate"])):
            return [tier[0][1]]
    # An act that added a second law to the bill ("Prawo o ruchu drogowym
    # oraz ustawy o ubezpieczeniach ...", 6/41): the one resolution whose
    # bills' titles lie wholly within the act's, two words or more.
    whole = {tuple(p["senate"]) for _, p in scored
             if len(b := words(act_name(p.get("senate_title"))) | words(act_name(p.get("title")))) >= 2 and b <= a}
    if len(whole) == 1:
        return [next(p for _, p in scored if tuple(p["senate"]) in whole)]
    return []


_PAGE_MARK = re.compile(r"^\s*[–-]\s*\d{1,3}\s*[–-]\s*$")


_SPECKS = re.compile(r"^(?:[.|_\-–—;«»©®]\s*|[A-ZĄĆĘŁŃÓŚŹŻ]\s+){1,2}(?=\d{1,3}\s*[)\]}])")


def senate_doc_blocks(text):
    """{n: poprawka} of an old Word resolution read with its list numbers
    lost (macOS textutil, 6/2716): after "wprowadza do jej tekstu następujące
    poprawki:", each block after two or more blank lines is the next
    poprawka, when every block opens as a change does. {} otherwise."""
    lines = (text or "").replace("\r", "").split("\n")
    pos = next((i for i, l in enumerate(lines) if _SENAT_START.search(l)), None)
    if pos is None:
        return {}
    blocks, cur, blank = [], [], 0
    for l in lines[pos + 1:]:
        s = l.strip()
        if _SENAT_END.match(s):
            break
        if not s:
            blank += 1
            continue
        if blank >= 2 and cur:
            blocks.append(cur)
            cur = []
        blank = 0
        cur.append(s)
    if cur:
        blocks.append(cur)
    if not blocks or not all(_INSTRUCTS.match(b[0]) for b in blocks):
        return {}
    return {n: " ".join(b) for n, b in enumerate(blocks, 1)}


def senate_pdf_items(text, scan=False):
    found = _senate_pdf_items(text, scan)
    if not scan:
        # A quotation left unclosed (straight '"11a) wyrażanie ...;', 6/1384;
        # or a „ inside one closed once, 7/3504) holds the list at the item
        # that opened it: read as a scan is (an item opens as a change does)
        # when that finds more, 1..N.
        alt = _senate_pdf_items(text, True)
        if len(alt) > len(found) and sorted(alt) == list(range(1, len(alt) + 1)):
            return alt
    return found


def _senate_pdf_items(text, scan=False):
    """{n: poprawka text} of a Senate resolution's PDF (no Word file in the
    template): after "wprowadza do jej tekstu następujące poprawki:", item n+1
    opens with "n+1)" at a line's start once every quotation the items before
    opened („) has closed (”), so the numbered points inside a quoted article
    are never taken for poprawki. Ends at the signature or the uzasadnienie."""
    lines = (text or "").replace("\r", "").split("\n")
    pos = next((i for i, l in enumerate(lines) if _SENAT_START.search(l)), None)
    if pos is None:
        # 2008-era text layers split words ("nast ępujące") and the opening
        # over two lines (druk 1161, 21 December 2026).
        m = _SENAT_START_LOOSE.search("\n".join(lines))
        if m is not None:
            pos = "\n".join(lines)[:m.end()].count("\n")
        else:
            # The opening sentence left out of the text layer (7/1910: the
            # heading "U C H W A Ł A  S E N A T U", the act, then "1) w art.
            # 1 ..."): the list starts at the first change after the heading.
            head = next((i for i, l in enumerate(lines) if re.match(r"^\s*U\s?C\s?H\s?W\s?A\s?[ŁL]\s?A\s*$", l)), None)
            first = None if head is None else next(
                (i for i in range(head + 1, min(head + 12, len(lines)))
                 if item_number(lines[i].strip(), 1) and _INSTRUCTS.match(lines[i].strip()[item_number(lines[i].strip(), 1).end():])),
                None)
            if first is None:
                return {}
            pos = first - 1
    out, cur, buf, depth, expect, lone = {}, None, [], 0, 1, []
    single = re.search(r"następującą\s+poprawkę|ępującą\s+poprawk", " ".join(lines[max(0, pos - 1):pos + 1]))
    for l in lines[pos + 1:]:
        s = l.strip()
        if not s or s.startswith("=====PAGE") or _PAGE_MARK.match(s):
            continue
        if single and cur is None and not re.match(r"\d+\)", s):
            if _SENAT_END.match(s) or re.match(r"^\s*(?:wz\.\s*)?(?:Wice)?[Mm]arsza[łl]e?k\s+Senatu\s*$", s):
                break
            lone.append(s)
            continue
        if _SENAT_END.match(s) or re.match(r"^\s*(?:wz\.\s*)?(?:Wice)?[Mm]arsza[łl]e?k\s+Senatu\s*$", s):
            break
        # OCR's quotation marks are unreliable („„2." opens twice, druk 7/313):
        # in a scan an item opens as a change does, up to SKIP misread on.
        m, at = None, expect
        if scan:
            # OCR's specks before a number (". 49)", "Ż 50) _ w art.", "| 51)",
            # druk 7/1982).
            bare = _SPECKS.sub("", s)
            for at in range(expect, expect + SKIP + 1):
                m = item_number(bare, at)
                if m and _INSTRUCTS.match(bare[m.end():].lstrip(",.|;«»©®-–—_ ")):
                    s = bare[:m.end()] + bare[m.end():].lstrip("_ ")
                    m = item_number(s, at)
                    break
                m = None
            if m is None and cur is not None:
                # OCR lost the number and kept its bracket (") w załączniku
                # nr 1 ...", the 2025 budget's 7, druk 10/919): item `expect`.
                # Or its bracket and kept the number ("4 w art. 37 ...", druk
                # 10/377), when it is the very one expected.
                bare = re.match(r"[)\]}]\s*", s) or re.match(r"(\d{1,3})\s+(?=w\s)", s)
                if bare and (not bare.groups() or int(bare.group(1)) == expect) \
                        and _INSTRUCTS.match(s[bare.end():]):
                    m, at = bare, expect
        elif depth <= 0:
            m = item_number(s, expect)
        if m:
            # The item before a misread number holds the missed item's text
            # too: left out rather than stored wrong.
            if cur is not None and at == expect:
                out[cur] = " ".join(buf).strip()
            cur, buf, expect, depth = at, [], at + 1, 0
            s = s[m.end():]
        if cur is not None:
            buf.append(s)
            depth += quote_depth(s)
    if cur is not None:
        out[cur] = " ".join(buf).strip()
    elif lone:
        # One unnumbered poprawka ("następującą poprawkę: - w art. 2 ...",
        # druk 6/2531): the list's only item.
        out[1] = " ".join(lone).strip().lstrip("-\u2013\u2212 ").strip()
    return out


def quote_depth(s):
    """Quotations a line opens less those it closes: „ and ”, or a straight
    " that opens after a space or at the line's start and closes otherwise
    (the 2008 prints type them straight, druk 1161)."""
    n = s.count("\u201e") - s.count("\u201d")
    opened = False
    for m in re.finditer(r'"', s):
        i = m.start()
        before = s[i - 1] if i else " "
        after = s[i + 1] if i + 1 < len(s) else " "
        if opened:
            # The one this line opened: a space typed inside the quotation
            # ('"wspierającej " zastępuje', 6/4264) still closes it.
            n, opened = n - 1, False
        elif before in " \t(" and not after.isspace() and (
                after not in ",.;:)" or s[:i].strip() or '"' in s[i + 1:]):
            # Opens before a word ('wyrazy "art. 4'), or mid-line before a
            # comma the quotation starts with ('wyrazami ", albo na okres',
            # 7/2649); '";' at a line's start closes.
            n, opened = n + 1, True
        else:
            n -= 1
    return n


def old_word_text(raw):
    """An old binary Word .doc's text: macOS textutil (the Mini), else
    LibreOffice; "" when this machine has neither."""
    import shutil
    import subprocess
    import tempfile
    mac = shutil.which("textutil")
    if mac:
        # Its lines as they come, blank ones kept: textutil drops Word's own
        # list numbers ("1)" ...), and the blank lines are then all that
        # part one poprawka from the next (6/2716, senate_doc_blocks).
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, "in.doc")
            with open(src, "wb") as fh:
                fh.write(raw)
            try:
                out = subprocess.run([mac, "-convert", "txt", "-stdout", src], capture_output=True,
                                     timeout=120, check=True).stdout.decode("utf-8", "replace")
            except (OSError, subprocess.SubprocessError):
                return ""
        return out.replace("\r", "\n").replace("\u2028", "\n").replace("\f", "\n")
    tool = shutil.which("soffice") or shutil.which("libreoffice")
    if not tool:
        return ""
    with tempfile.TemporaryDirectory() as d:
        src = os.path.join(d, "in.doc")
        with open(src, "wb") as fh:
            fh.write(raw)
        try:
            subprocess.run([tool, "--headless", "--convert-to", "txt:Text (encoded):UTF8", "--outdir", d, src],
                           capture_output=True, timeout=180, check=True)
            with open(os.path.join(d, "in.txt"), encoding="utf-8", errors="replace") as fh:
                return fh.read()
        except (OSError, subprocess.SubprocessError):
            return ""


class Scanned(ValueError):
    """A print whose PDF is pictures of its pages."""


REREAD = os.path.join(ROOT, "data", "pl-reread-prints.json")


def load_reread(path=REREAD):
    """(tag, {"term/print"}) of prints read wrong before a fix: their stored
    reads are done again once (data/pl-reread-prints.json)."""
    try:
        with open(path, encoding="utf-8") as fh:
            d = json.load(fh)
        return str(d.get("tag") or ""), set(d.get("prints") or [])
    except FileNotFoundError:
        return "", set()


def read_print(lookup):
    """"term/print" a stored read came from, by its texts' URLs."""
    for t in lookup.texts or []:
        m = re.search(r"/term(\d+)/prints/([^/]+)/", t.get("url") or "")
        if m:
            return "{0}/{1}".format(m.group(1), m.group(2))
    return None


class PolandReader(amendtext.Reader):
    cc, table, key_col = "pl", "pl_divisions", "division_key"
    version = "1"
    _reread = None

    def _again(self, lookup):
        if self._reread is None:
            self._reread = load_reread()
        tag, prints = self._reread
        return bool(tag) and read_print(lookup) in prints, tag

    def stale(self, lookup):
        """A read of a print read wrong before a fix (the "Wniosek nr N"
        layout, PR 2046), not yet done again since."""
        again, tag = self._again(lookup)
        return again and lookup.version != "{0}.{1}".format(self.version, tag)

    def version_for(self, lookup):
        again, tag = self._again(lookup)
        return "{0}.{1}".format(self.version, tag) if again else self.version

    def __init__(self, client):
        self.client = client
        self._tax = None
        self._prints = {}
        self._items = {}
        self._titles = {}
        self._past = {}
        self._ocr = set()
        self._forced = set()        # (term, print, how) read again by OCR
        self._poppler_read = set()  # (term, print, how) read again by pdftotext
        self._poppler = False
        self._force_ocr = False
        self._index = None
        self._chair = None
        self._said = set()
        self._siblings = {}         # (term, sitting, vote title, kind) -> each vote's numbers
        self._by_n = {}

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
        # "wnios%": the plural "wnioski mniejszości nr 2-15" was never asked
        # for under 'wniose%' (20 December 2026). The past terms' sentences
        # ("głosowanie nad przyjęciem 4. poprawki") hold the word inside.
        # The votes on our ground first: a backlog of thousands is read for
        # what the judge waits on before the rest.
        rows = conn.execute(
            "SELECT division_key, substr(voted_at, 1, 10), title, topic, print_numbers, areas, term, sitting "
            "FROM pl_divisions WHERE topic LIKE 'poprawk%' OR topic LIKE 'wnios%mniejszo%' "
            "OR (term < 10 AND topic LIKE 'głosowanie nad %' AND (topic LIKE '%poprawk%' OR topic LIKE '%poprawek%' OR topic LIKE '%mniejszo%')) "
            "ORDER BY (areas IS NULL OR areas IN ('', '[]')), voted_at DESC, division_key DESC")
        out = []
        if self._chair is None:
            self._chair = load_index(CHAIR)
        for k, d, t, tp, pn, a, term, sitting in rows:
            prints = json.loads(pn or "[]")
            said = self._chair.get(k) if not prints else None
            if said:
                prints = list(said.get("prints") or [])
                if prints:
                    self._said.add(k)       # the chair's prints are checked against the act (fetch)
                if not vote_numbers({"topic": tp}):     # the record's own numbers first
                    tp = "głosowanie nad " + said.get("q", "")
            if not prints and term is not None and int(term) < 10:
                # Terms 6-8 (and 2019-23 votes the chair's words do not place)
                # link through the bill's own record (data/pl-past-processes.json).
                pairs = self.past_prints(int(term), sitting, t, kind_of({"topic": tp, "title": t}))
                self._past.update({(int(term), n): title for n, title in pairs})
                prints = [n for n, _ in pairs]
            out.append({"key": k, "date": d, "title": "{0} | {1}".format(tp or "", t or ""), "vote_title": t,
                        "topic": tp, "prints": prints, "areas": a, "term": term, "sitting": sitting})
            self._siblings.setdefault((term, sitting, t, kind_of({"topic": tp, "title": t})), []).append(
                vote_numbers({"topic": tp}))
        return out

    def _left_over(self, row, kind, found):
        """The one item that a point's other votes leave unnamed ("odrzuceniem
        1. poprawki" then "odrzuceniem poprawki", 8/2258; "poprawek 1., 2.,
        3., 4., 6. i 7." then "poprawki", 8/1175): [n], else []."""
        votes = self._siblings.get((row.get("term"), row.get("sitting"), row.get("vote_title"), kind), [])
        if sum(1 for v in votes if not v) != 1:
            return []                   # this vote must be the point's only unnumbered one
        named = {n for v in votes for n in v}
        rest = set(found) - named
        return sorted(rest) if named and named <= set(found) and len(rest) == 1 else []

    def _bill_reports(self, term, sitting, prints):
        """The committee reports of the bills the chair named, when he named
        only the bill ("druk nr 822", the 2020 Istanbul Convention act, its
        report 837, 9/23): from the bill's own record, if it lists a vote at
        this sitting."""
        if self._index is None:
            self._index = load_index()
        if self._by_n.get(term) is None:
            self._by_n[term] = {p["n"]: p for p in (self._index.get(str(term)) or {}).get("processes") or []}
        out = []
        if not all(n in self._by_n[term] or n.endswith("-A") for n in prints):   # a bill's -A: its autopoprawka
            return out                      # the chair named a report too: his prints stand
        for n in prints:
            p = self._by_n[term].get(n)
            if not p or sitting is None or not any(v[0] == int(sitting) for v in p.get("votes") or []):
                continue
            for r in p.get("reports") or []:
                if r not in prints and r not in out:
                    out.append(r)
        return out

    def past_prints(self, term, sitting, title, kind):
        """The prints of a past term's vote, from the bill's own process record
        (data/pl-past-processes.json, tools/pl_past_processes.py), [] when
        none links. See PAST TERMS."""
        if self._index is None:
            self._index = load_index()
        return index_prints(self._index, term, sitting, title, kind)

    def _exists(self, term, num):
        """False only when the API answers that the print is not there (404)."""
        try:
            self._record(term, num)
        except Exception as exc:                        # noqa: BLE001 - only a 404 says "not there"
            return "404" not in str(exc)
        return True

    def _latest_by(self, term, prints, day):
        """The one print of `prints` delivered last on or before `day`, when
        every other was delivered strictly earlier; else None."""
        if not day:
            return None
        try:
            dated = [((self._record(term, p) or {}).get("deliveryDate") or "", p) for p in prints]
        except Exception:                               # noqa: BLE001 - no dates, no choice
            return None
        dated = sorted(x for x in dated if x[0] and x[0][:10] <= day[:10])
        if len(dated) != len(prints) or (len(dated) > 1 and dated[-1][0][:10] == dated[-2][0][:10]):
            return None
        return dated[-1][1]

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
        # "Poprawione sprawozdanie Komisji" (a corrected report, 9/1424)
        reports = [p for p in prints if re.match(r"\s*(?:Poprawione\s+)?Sprawozdanie\s+Komisji", titles[p], re.I)
                   and not p.endswith("-A")]
        if kind == "poprawka":
            # A bill's own autopoprawka is no list of poprawki: the additional
            # report is then the -A of the committee's report (druki 2697,
            # 2697-A i 2698: 2698-A, read below as "second-reading").
            extra = [p for p in prints if p.endswith("-A") and not re.match(r"\s*Autopoprawk", titles[p], re.I)]
            # An additional report printed under a number of its own
            # ("Sprawozdanie Komisji do Spraw Unii Europejskiej o zgłoszonych
            # poprawkach do komisyjnego projektu uchwały", druk 7/1336, 7/1737)
            extra = extra or [p for p in reports if re.search(r"\bo\s+zg[łl]oszon\w*\s+popraw[kc]", titles[p], re.I)]
            if len(extra) > 1:
                # A government bill's own -A is its autopoprawka; the poprawki
                # are the additional report, the -A of the committee's report
                # (druki 2865, 2865-A, 3119 i 3119-A: 3119-A).
                extra = [p for p in extra if p[:-2] in reports] or extra
            if len(extra) == 1:
                if extra[0].endswith("-A") and extra[0][:-2] in reports and not self._exists(term, extra[0]):
                    # A -A the vote names but the API never had ("druki nr
                    # 1758, 1759, 1774 i 1774-A", 9/42, 2021 border crisis
                    # resolution; 1774-A is 404): the poprawki are the
                    # report's second-reading sheet (1774-001).
                    return extra[0][:-2], "second-reading"
                return extra[0], "list"
            if len(extra) > 1:
                # A bill sent back to committee twice (Prawo budowlane, druki
                # 1330-A of December 2008 and 1553-A of 12 February 2009, voted
                # that night, 6/35): the latest report printed by the vote's day.
                latest = self._latest_by(term, extra, row.get("date") or "")
                if latest:
                    return latest, "list"
                return None, "two additional reports ({0})".format(", ".join(extra))
            if len(reports) == 1:
                return reports[0], "second-reading"
            bills = [p for p in prints if not p.endswith("-A")]
            if not reports and len(bills) == 1 and titles[bills[0]]:
                # A bill read straight to its second reading with no report
                # (druk 9/368, 9/551): its poprawki sheet hangs on the bill.
                return bills[0], "second-reading"
            drafts = [p for p in bills if re.match(r"\s*\w+\s+projekt\s+(?:ustawy|uchwały)", titles[p] or "", re.I)]
            if not reports and len(drafts) == 1:
                # A committee's draft resolution on a body's annual report
                # ("druki nr 2725 i 2829", the KRRiT's 2025 report, 10/65):
                # the poprawka sheet hangs on the draft.
                return drafts[0], "second-reading"
            return None, "no additional report and {0} report prints among {1}".format(
                len(reports), ", ".join(prints) or "none")
        if len(reports) == 1:
            return reports[0], "minority"
        return None, "{0} report prints among {1}".format(len(reports), ", ".join(prints) or "none")

    def refs(self, row):
        kind = kind_of(row)
        nums = vote_numbers(row)
        if not kind or not (nums or sole(row)):
            return []
        p, how = self._choose(row, kind)
        return ["{0} {1}".format(kind, ",".join(str(n) for n in nums) or "sole"),
                "druk {0}".format(p) if p else "?" + how]

    def _record(self, term, num):
        key = (term, num)
        if key not in self._prints and self.offline:
            # refs() for a vote not fetched now (amendtext.run): no request.
            # _exists then says "there" and _latest_by makes no choice.
            raise LookupError("print {0}/{1}: not asked (offline)".format(term, num))
        if key not in self._prints:
            self._prints[key] = self.client.get_json(API.format(term=term, num=num), FEED, "print-{0}".format(num),
                                                     archive=False) or {}
        return self._prints[key]

    def _attachment(self, term, num, rec, ext, prefer=None):
        names = [a for a in rec.get("attachments") or [] if a.lower().endswith(ext)]
        if not names:
            return None, None
        # The print's own file before its annexes ("3021-zał.pdf" is listed
        # first beside "3021.pdf": the 2019 budget's tables, 8/3021).
        # A Senate resolution's grounds ("2343-uzas.docx") come after the
        # resolution itself ("2343-uchwała.docx", 9/2343). `prefer`: a name
        # holding it first ("416-uchwała.doc" beside the letter "416.doc", 10/416).
        names.sort(key=lambda a: (bool(prefer) and prefer not in a.lower(),
                                  a.lower() != (str(num) + ext).lower(), "uzas" in a.lower()))
        url = API.format(term=term, num=quote(str(num))) + "/" + quote(names[0])   # "558, 693" (8/693)
        return url, self.client.get_bytes(url, FEED, "print-{0}-{1}".format(num, ext.strip(".")), archive=False)

    def _pdf_text(self, raw):
        from src.prov_fetch import pdf_text
        text = poppler_text(raw) if self._poppler else pdf_text(raw)
        pages = text.split("=====PAGE")
        body = sum(len(p.strip()) for p in pages)
        if body < MIN_TEXT_PER_PAGE * max(1, len(pages)) // 3:
            raise Scanned("scanned, no text layer ({0} characters in {1} pages)".format(body, len(pages)))
        return text

    def fetch(self, row, refs):
        got = self._fetch(row, refs)
        if got.status == "ok" or int(row.get("term") or 10) != 10 or kind_of(row) != "poprawka":
            return got
        if not re.search(r"(?:\bi|,)\s*\)\s*$", row.get("vote_title") or "") or any(
                p.endswith("-A") for p in row.get("prints") or []):
            return got
        # The vote was recorded before its additional report was printed:
        # "(druki nr 2697, 3440 i )", the December 2026 act protecting
        # minors from pornography, whose poprawki are 3440-A's. The report's
        # -A, when the Sejm has printed one since.
        more = []
        for q in row.get("prints") or []:
            if not re.match(r"\s*(?:Poprawione\s+)?Sprawozdanie\s+Komisji", self._titles.get(q) or "", re.I):
                continue
            try:
                title = self._record(10, q + "-A").get("title") or ""
            except Exception:                           # noqa: BLE001 - none printed: the first gap stands
                continue
            if re.match(r"\s*Dodatkowe\s+sprawozdanie", title, re.I):
                self._titles[q + "-A"] = title
                more.append(q + "-A")
        if len(more) != 1:
            return got
        row = dict(row, prints=list(row.get("prints") or []) + more)
        again = self._fetch(row, self.refs(row))
        return again if again.status == "ok" else got

    def _fetch(self, row, refs):
        kind = kind_of(row)
        nums = vote_numbers(row)
        term = row.get("term") or 10
        if int(term) < 10:
            # A past term's prints are titled by their own records; the vote
            # record's own prints ("druki nr 16, 53 i 53-A", 6/5) were not
            # until 22 December 2026.
            try:
                for q in row.get("prints") or []:
                    # The index's stand-in title ("Sprawozdanie Komisji") is
                    # no act's: the chair's prints are checked against the
                    # print's own (9/107, the 2019 courts act).
                    if (int(term), q) not in self._past or (row.get("key") in self._said and self._past[(
                            int(term), q)] in ("Sprawozdanie Komisji", "Dodatkowe sprawozdanie Komisji")):
                        if not self._exists(term, q):
                            self._past[(int(term), q)] = ""     # named by the vote, never printed (9/1774-A)
                            continue
                        self._past[(int(term), q)] = self._record(term, q).get("title") or ""
            except Exception as exc:                    # noqa: BLE001 - a gap, never fatal
                return amendtext.unreadable(refs, "print {0}: {1}".format(q, str(exc)[:140]))
            if row.get("key") in self._said and not any(
                    same_act(row.get("vote_title"), self._past.get((int(term), q)))
                    for q in row.get("prints") or [] if not q.endswith("-A")):
                # The chair's prints are another act's: never read them.
                return amendtext.unreadable(refs, "the chair's prints ({0}) are not this vote's act".format(
                    ", ".join(row.get("prints") or [])))
            q, how = self._choose(row, kind)
            if q is None and row.get("key") in self._said:
                # The chair named only the bill (2019-23): its committee
                # reports from the bill's own record (_bill_reports).
                more = self._bill_reports(int(term), row.get("sitting"), row.get("prints") or [])
                if more:
                    row = dict(row, prints=list(row.get("prints") or []) + more)
                    try:
                        for r in more:
                            self._past[(int(term), r)] = self._record(term, r).get("title") or ""
                    except Exception as exc:            # noqa: BLE001 - a gap, never fatal
                        return amendtext.unreadable(refs, "print {0}: {1}".format(r, str(exc)[:140]))
                    q, how = self._choose(row, kind)
            refs = [refs[0], "druk {0}".format(q) if q else "?" + how]
        if refs[1].startswith("?") and kind == "mniejszosc" and nums:
            # Two or three reports (a joint item, or a bill sent back to
            # committee): the one that holds every motion the vote names,
            # when only one does (20 December 2026).
            q = self._minority_among(row, nums)
            if q:
                refs = [refs[0], "druk {0}".format(q)]

        if refs[1].startswith("?"):
            return amendtext.unreadable(refs, refs[1][1:])
        num = refs[1].split(" ", 1)[1]
        p, how = self._choose(row, kind)
        if p is None and kind == "mniejszosc":
            how = "minority"
        try:
            if (term, num, how) not in self._items:
                self._items[(term, num, how)] = self._read(term, num, how)
            found, src_print, url = self._items[(term, num, how)]
        except Exception as exc:                        # noqa: BLE001 - fail loud
            return amendtext.unreadable(refs, "print {0}: {1}".format(num, str(exc)[:140]))
        if not nums and (len(found) != 1 or 1 not in found) and (term, num, how) not in self._poppler_read \
                and (term, src_print) not in self._ocr and shutil.which("pdftotext"):
            # The same run-together text layer hides a lone poprawka's
            # layout (7/1696-A with pypdf 6.14.2): Poppler's reading, if it
            # finds the one item.
            self._poppler_read.add((term, num, how))
            self._poppler = True
            try:
                again = self._read(term, num, how)
            except Exception:                           # noqa: BLE001 - keep the first reading
                again = None
            finally:
                self._poppler = False
            if again is not None and len(again[0]) == 1 and 1 in again[0]:
                found = again[0]
                self._items[(term, num, how)] = (found, src_print, url)
        if not nums:
            # "poprawka" with no number: the list's only item, or a gap.
            if len(found) != 1 or 1 not in found:
                nums = self._left_over(row, kind, found)
                if not nums:
                    return amendtext.unreadable(refs, "no number, and print {0} has {1} items".format(src_print, len(found)))
            else:
                nums = [1]
        missing = [n for n in nums if not found.get(n)]
        if missing and (term, src_print) not in self._ocr \
                and (term, num, how) not in self._poppler_read and shutil.which("pdftotext"):
            # A text layer pypdf ran together: the Mini's pinned 6.14.2 gives
            # whole pages of a 2017 report as one line (druk 8/2113, 46
            # minority motions read 1). Poppler's pdftotext reads it again,
            # once, and its items fill the gaps.
            self._poppler_read.add((term, num, how))
            self._poppler = True
            try:
                again = self._read(term, num, how)
            except Exception:                           # noqa: BLE001 - keep the first reading
                again = None
            finally:
                self._poppler = False
            if again is not None:
                merged = dict(again[0])
                merged.update({n: t for n, t in found.items() if t})
                if len(merged) > len(found):
                    found = merged
                    self._items[(term, num, how)] = (found, src_print, url)
                    missing = [n for n in nums if not found.get(n)]
        if missing and (term, src_print) not in self._ocr \
                and (term, num, how) not in self._forced:
            # A text layer that lost the item numbers ("1) w art. 1 ..." then
            # bare "w art. 1 ..." lines with "3)" "4)" stranded below, the
            # Senate resolution 7/768: 3 of 30 read), or one that garbled
            # some ("poprawki 3, 4, 8, 9" lost in 6/3321-A): the print is
            # read again by OCR, once, and kept if it reads more.
            self._forced.add((term, num, how))
            self._force_ocr = True
            try:
                again = self._read(term, num, how)
            except Exception:                           # noqa: BLE001 - keep the first reading
                again = None
            finally:
                self._force_ocr = False
            if again is not None:
                # The text layer's items stand; OCR's fill the gaps.
                merged = dict(again[0])
                merged.update({n: t for n, t in found.items() if t})
                if len(merged) > len(found):
                    found = merged
                    self._items[(term, num, how)] = (found, src_print, url)
                    self._ocr.add((term, src_print))
                    missing = [n for n in nums if not found.get(n)]
        if missing:
            return amendtext.unreadable(refs, "{0} {1} not found in print {2} ({3} items read)".format(
                "item" if len(missing) == 1 else "items", ", ".join(str(n) for n in missing), src_print, len(found)))
        label_kind = {"senat": "Senate poprawka", "poprawka": "poprawka", "mniejszosc": "wniosek mniejszości"}[kind]
        texts = [amendtext.entry("{0} {1} (druk {2})".format(label_kind, n, src_print), kind, "{0}#{1}".format(src_print, n),
                                 url, found[n], found[n], purpose_chars=PURPOSE_CHARS) for n in nums]
        return amendtext.Lookup("ok", refs=refs + [src_print] + (
            ["ocr:tesseract"] if {(term, num), (term, src_print)} & self._ocr else []), texts=texts)

    def _minority_among(self, row, nums):
        term = int(row.get("term") or 10)
        reports = [p for p in row.get("prints") or [] if not p.endswith("-A") and re.match(
            r"\s*(?:Poprawione\s+)?Sprawozdanie\s+Komisji", (self._titles.get(p) if term == 10 else self._past.get((term, p))) or "", re.I)]
        if not 2 <= len(reports) <= 3:
            return None
        holds = []
        for p in reports:
            try:
                if (term, p, "minority") not in self._items:
                    self._items[(term, p, "minority")] = self._read(term, p, "minority")
            except Exception:                           # noqa: BLE001 - that print holds none
                continue
            found = self._items[(term, p, "minority")][0]
            if all(found.get(n) for n in nums):
                holds.append(p)
        return holds[0] if len(holds) == 1 else None

    def _read(self, term, num, how):
        """({n: item}, the print they are in, its URL) for one print; raises
        on a source failure (the caller makes it a gap). Read once a run."""
        rec = self._record(term, num)
        if how == "senat":
            url, raw = self._attachment(term, num, rec, ".docx")
            found = senate_items(docx_styled(raw)) if raw is not None else {}
            if not found:
                # No Word file, or one not in the Senate's template (the past
                # terms'): the resolution's PDF, "wprowadza do jej tekstu
                # następujące poprawki: 1) ...", its text layer or OCR.
                url, raw = self._attachment(term, num, rec, ".pdf")
                if raw is None:
                    raise ValueError("Senate resolution {0} has no Word file and no PDF".format(num))
                text, scan = self._text(raw, term, num, _SENAT_START)
                found = senate_pdf_items(text, scan=scan)
                if not found:
                    # The PDF only the covering letter, the resolution an old
                    # Word .doc beside it ("2716-uchwała.doc", 6/2716).
                    d_url, d_raw = self._attachment(term, num, rec, ".doc", prefer="uchwa")
                    if d_raw is not None:
                        d_text = old_word_text(d_raw)
                        found = senate_pdf_items(d_text) or senate_doc_blocks(d_text)
                        if found:
                            url = d_url
            src_print = num
        elif how == "second-reading":
            # An erratum to the sheet quotes its title ("Errata do dokumentu
            # „Poprawki zgłoszone w czasie drugiego czytania ...", 8/2643): never the sheet.
            extra = [a for a in rec.get("additionalPrints") or []
                     if _SHEET_TITLE.search(a.get("title") or "") and not re.match(r"\s*Errat", a.get("title") or "", re.I)]
            if not extra:
                extra = [a for a in rec.get("additionalPrints") or []
                         if _SHEET_TITLE_SHORT.search(a.get("title") or "")]
            if not extra:
                # One sheet titled by its print alone ("Do druku nr 2530.",
                # 7/2530-001, a motion to reject the broadcasting council's
                # 2013 report): the print's only additional one. Or "Do druku nr
                # 2829 - poprawka do projektu" (10/2829-001, the 2025 report).
                lone = rec.get("additionalPrints") or []
                if len(lone) == 1 and re.match(r"\s*Do\s+druk\w*\s+nr\s+[\d\s,i-]+(?:\.|\s*[-–]\s*poprawk\w*(?:\s+do\s+projektu\w*)?)?\s*$",
                                                   lone[0].get("title") or ""):
                    extra = lone
            if not extra:
                # The additional report the vote's title does not name (druk
                # 2587-A beside "druki nr 2429 i 2587", 20 December 2026): its
                # own record, when it says it is that report.
                try:
                    a = self._record(term, num + "-A")
                except Exception:                       # noqa: BLE001 - none: the gap below
                    a = {}
                if re.match(r"\s*Dodatkowe\s+sprawozdanie", a.get("title") or "", re.I):
                    url, raw = self._attachment(term, num + "-A", a, ".pdf")
                    if raw is None:
                        raise ValueError("print {0}-A has no PDF".format(num))
                    text, scan = self._text(raw, term, num + "-A", _POPR_START)
                    return items(text, _POPR_START, scan=scan), num + "-A", url
            if len(extra) != 1:
                raise ValueError("report {0}: {1} print(s) of second-reading poprawki".format(num, len(extra)))
            src_print = (extra[0]["number"] or "").splitlines()[-1].strip()   # "368\r\n368-A-002" (9/368)
            url, raw = self._attachment(term, src_print, extra[0], ".pdf")
            if raw is None:
                raise ValueError("print {0} has no PDF".format(src_print))
            text, scan = self._text(raw, term, src_print, None)
            found = items(text, None, scan=scan)
            if scan:
                self._ocr.add((term, num))
        else:
            url, raw = self._attachment(term, num, rec, ".pdf")
            if raw is None:
                raise ValueError("print {0} has no PDF".format(num))
            start = _MINORITY_START if how == "minority" else _POPR_START
            text, scan = self._text(raw, term, num, start)
            found = items(text, start, scan=scan)
            src_print = num
        return found, src_print, url

    def _text(self, raw, term, num, start):
        """(text, scan) of a print's PDF: its text layer, else OCR (Tesseract,
        the Mini's), and only items that open as a change to a text are then
        taken (items(scan=True)). Rendered whole: a page's own images (stamp,
        letters) read one by one come out of order.

        A typed print whose COVER is a scan (druk 2175, 20 December 2026: the
        report's two signed pages with the minority motions are pictures, the
        bill after them is text): when the list's opening is not in the text
        layer, its leading pages with no text are read by OCR and put in front
        of the rest."""
        from src import ocr
        try:
            text = self._pdf_text(raw)
            if self._force_ocr and ocr.available("pol"):
                if text.count("=====PAGE") >= FORCED_OCR_PAGES:
                    raise ValueError("its text layer lost item numbers; too long to read again by OCR")
                raise Scanned("its text layer lost the item numbers")
        except Scanned as exc:
            if not ocr.available("pol"):
                raise ValueError("{0}; {1}".format(exc, ocr.why_not("pol")))
            # Up to OCR_PAGES: a long Senate resolution runs past ocr's
            # default 40 pages (druk 9/789: 74 pages, 400 poprawki, read to 290).
            pages = ocr.rendered_pdf_text(raw, "pol", max_pages=OCR_PAGES)
            if not pages:
                raise ValueError("{0}; OCR read nothing".format(exc))
            self._ocr.add((term, num))
            return "\n".join(t for _, t in pages).replace("\u2014", "\u2013"), True
        if start is None or start.search(text):
            return text, False
        # The pages with no text, wherever they are: a scanned cover (druk
        # 2175) or the resolution scanned behind a typed letter (druk 7/313,
        # 21 December 2026).
        pages = text.split("=====PAGE")
        empty = [i for i, p in enumerate(pages) if len(p.strip()) < MIN_TEXT_PER_PAGE]
        if not empty or not ocr.available("pol"):
            return text, False
        read = dict(ocr.rendered_pdf_text(raw, "pol", max_pages=max(empty) + 1) or [])
        for i in empty:
            pages[i] = "\n" + (read.get(i + 1) or "").replace("\u2014", "\u2013") + "\n"
        if not any(start.search(pages[i]) for i in empty):
            return text, False
        self._ocr.add((term, num))
        return "=====PAGE".join(pages), True


def poppler_text(raw, timeout=120):
    """A PDF's text by Poppler's pdftotext, pages joined as pdf_text joins
    them (its form feeds become "=====PAGE")."""
    proc = subprocess.run(["pdftotext", "-enc", "UTF-8", "-", "-"], input=raw,
                          capture_output=True, timeout=timeout, check=True)
    pages = proc.stdout.decode("utf-8", "replace").split("\f")
    if pages and not pages[-1].strip():
        pages = pages[:-1]
    return "\n=====PAGE\n".join(pages)


def make_reader(client):
    return PolandReader(client)
