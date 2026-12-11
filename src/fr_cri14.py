"""The 14th legislature's sitting reports (2012-2017), read from their HTML
pages, for tools/fr_chamber.py --term 14 (10 December 2026).

The Assemblée's open-data address for comptes rendus (/dyn/opendata/CRSANR5L..)
answers 404 for the 14th, but every sitting's compte rendu intégral is a
page of its own: www.assemblee-nationale.fr/14/cri/<session>/<yyyynnnn>.asp,
listed by its session's index (/14/cri/2012-2013/). Two layouts, both parsed
here into what parse_sitting gives for later legislatures, (date,
[(debate, actor, name, quality, text)]):

  * 2012 to about 2016 (iso-8859-1): <h2 class="titre1"> opens a point of the
    agenda; a speech's paragraph opens with <b>, the deputy's name linked to
    /14/tribun/fiches_id/<n>.asp, a minister's followed by <i>quality</i>;
  * 2016-2017 (utf-8, XHTML): the same marks inside <div class="Point">, the
    name linked to /tribun/fiches_id/<n>.asp.

A deputy's fiche number is their acteur number in the open data (PA<n>), so
`actor` is 'PA<n>' as the later XML gives it. Paragraphs that open without a
<b> continue the speech before them; the chair's (M. le président, Mme la
présidente) are left out, as are stage directions (a paragraph that is all
italics: "(Applaudissements ...)"). The debate is the level-1 point's title,
or "Questions au Gouvernement: <question>" under questions, as for the XML.
"""
from __future__ import annotations

import html
import re

CHAIR = re.compile(r"^(?:M\. le président|Mme la présidente)\b", re.I)
MONTHS = {m: i for i, m in enumerate(
    ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre",
     "octobre", "novembre", "décembre"), 1)}
DATE = re.compile(r"(\d{1,2})(?:er)?\s+(" + "|".join(MONTHS) + r")\s+(\d{4})", re.I)
TOKEN = re.compile(r"<h2\b[^>]*class=\"(titre\d)\"[^>]*>(.*?)</h2>|<p\b[^>]*>(.*?)</p>", re.S | re.I)
SPEAKER = re.compile(r"^\s*(?:<a\b[^>]*>\s*(?:<!--.*?-->)?\s*</a>\s*)*<b>(.*?)</b>(.*)$", re.S | re.I)
FICHE = re.compile(r"fiches_id/(\d+)\.asp", re.I)
QUALITY = re.compile(r"^\s*(?:,\s*)?<i>(.*?)</i>\s*", re.S | re.I)


def decode(raw):
    head = raw[:3000].lower()
    enc = "utf-8" if b"charset=utf-8" in head else "iso-8859-1"
    return raw.decode(enc, "replace")


def text_of(fragment):
    t = re.sub(r"<!--.*?-->", " ", fragment or "", flags=re.S)
    t = re.sub(r"<br\s*/?>", "\n", t, flags=re.I)
    t = re.sub(r"<[^>]+>", "", t)
    t = html.unescape(t).replace("\xa0", " ")
    t = "\n".join(re.sub(r"[ \t]+", " ", line).strip() for line in t.split("\n"))
    return re.sub(r"\n{2,}", "\n", t).strip()


def sitting_date(page):
    m = re.search(r"<title>(.*?)</title>", page, re.S | re.I)
    m = DATE.search(text_of(m.group(1))) if m else None
    if not m:
        return None
    return "{0}-{1:02d}-{2:02d}".format(m.group(3), MONTHS[m.group(2).lower()], int(m.group(1)))


def sittings(index_page):
    """The sitting pages an index lists, in order: ['20130001.asp', ...]."""
    seen, out = set(), []
    for name in re.findall(r"href=\"(?:[^\"]*/)?(\d{8}\.asp)(?:#[^\"]*)?\"", index_page):
        if name not in seen:
            seen.add(name)
            out.append(name)
    return sorted(out)


def parse(raw):
    """(date, [(debate, actor, name, quality, text)]) for one sitting page."""
    page = decode(raw)
    date = sitting_date(page)
    start = page.find("DEBUT_SEANCE")                  # 2012-2016; past the summary
    if start < 0:
        start = page.find('<div class="Point"')        # 2016-2017
    body = page[start:] if start >= 0 else page
    stop = body.find("RSPEAK_STOP")
    body = body[:stop] if stop >= 0 else body
    out, current = [], None
    level1 = level2 = None

    def debate_now():
        if level1 and level2 and level1.lower().startswith("questions"):
            return "{0}: {1}".format(level1, level2)
        return level1

    for m in TOKEN.finditer(body):
        if m.group(1):
            title = text_of(m.group(2)) or None
            if m.group(1).lower() == "titre1":
                level1, level2 = title or level1, None
            else:
                level2 = title or level2
            current = None
            continue
        para = m.group(3) or ""
        sp = SPEAKER.match(para)
        if sp:
            bold, rest = sp.group(1), sp.group(2)
            name = text_of(bold).strip().rstrip(".,").strip()
            fiche = FICHE.search(bold)
            actor = "PA" + fiche.group(1) if fiche else ""
            quality = ""
            q = QUALITY.match(rest)
            if q:
                quality = text_of(q.group(1)).rstrip(".").strip()
                rest = rest[q.end():]
            words = text_of(re.sub(r"^\s*[.,]\s*", "", rest))
            if CHAIR.match(name) or not name:
                current = None
                continue
            debate = debate_now()
            if current and current[0] == debate and (
                    (actor and current[1] == actor) or (not actor and not current[1] and current[2] == name)):
                if words:
                    current[4].append(words)
                continue
            current = [debate, actor, name, quality, [words] if words else []]
            out.append(current)
            continue
        words = text_of(para)
        if not words or re.fullmatch(r"\s*<i>.*</i>\s*", para.strip(), re.S | re.I):
            continue                                   # a stage direction, or nothing
        if current is not None:
            current[4].append(words)
    return date, [(d, a, n, q, "\n".join(ws)) for d, a, n, q, ws in out if ws]


CHAIR = re.compile(r"(?:M\.|Mme)\s+(?:le|la)\s+pr(?:é|&eacute;)sidente?\b")


def chair_only(raw):
    """True when a sitting page that gave no member's speech still shows the
    chair speaking: the opening or the close of a session, or a sitting
    adjourned at once (10 December 2026: five of the 14th's 1,351). A page
    with no chair either is unreadable, a gap."""
    return bool(CHAIR.search(decode(raw)))

