"""Ecuador: the Registro Oficial (decrees, acuerdos, resoluciones, ordinances
and laws as published).

Probed 20 October 2026 (branch gaps-latam). www.registroficial.gob.ec is a
WordPress site; robots.txt disallows only /wp-admin/ (admin-ajax allowed).
Each issue (the Registro Oficial, its numbered suplementos, the Ediciones
Especiales, the Ediciones Constitucionales) is one post, and the post's body
IS the issue's printed sumario: function, kind of norm, issuing body, then one
line per norm with its number and its summary:

    FUNCIÓN EJECUTIVA
    DECRETOS:
    PRESIDENCIA DE LA REPÚBLICA:
    520 Se establece el cuarto período del mecanismo ... "Jóvenes en Acción"
    521 Se crea el Programa "Emprende Violeta Micro"

The reader takes the WordPress RSS of the three issue categories
(/category/productos/<cat>/feed/?paged=N, 20 posts a page), page by page
until a page's oldest post is before the window, and splits each post's
content:encoded into one entry per norm. The PDFs are not read.

Measured on 20 October 2026: the Registro Oficial category's 20 latest posts
span 24 September to 19 October (one issue a working day), the suplementos'
about a week (nine suplementos of issue 392 alone), the Ediciones Especiales'
about a fortnight (mostly municipal ordinances). A 14-day read is two to five
feed pages a category, about ten requests.

doc_type: a law (LEY ..., CÓDIGO ...) is 'law'; decrees, acuerdos,
resoluciones, reglamentos, ordinances and instructivos are 'regulation'
(made: Ecuador's executive norms are not published as drafts here); a
Constitutional Court judgment or opinion, a notice or anything else is
'publication'. The title names the kind and the number as printed, then the
summary: "Decreto 520: Se crea el Programa ...". The issuing body is `body`.

Secondary legislation (src/secondary_leg_sources/ec.py) mirrors the
'regulation' rows on our ground.

Alternative routes tried: the Presidency's decree list (www.presidencia.gob.ec)
duplicates the Registro's DECRETOS block and is not read.
"""

from __future__ import annotations

import datetime
import email.utils
import html as htmlmod
import re

from src import gov_docs as G

CC = "ec"
TAXONOMIES = (("taxonomy-es.yaml", "ec"),)
BASE = "https://www.registroficial.gob.ec"
FEED = BASE + "/category/productos/{0}/feed/"
CATEGORIES = (("registro-oficial", "Registro Oficial"), ("suplemento", "Suplementos"),
              ("edicion-especial", "Ediciones Especiales"),
              ("ediciones-constitucionales", "Ediciones Constitucionales"))
DAYS = 14
MAX_PAGES = 6

_ITEM = re.compile(r"<item>(.*?)</item>", re.S)
_TAG = lambda name: re.compile(r"<{0}>(.*?)</{0}>".format(name), re.S)  # noqa: E731
_TITLE, _LINK, _DATE = _TAG("title"), _TAG("link"), _TAG("pubDate")
_CONTENT = re.compile(r"<content:encoded><!\[CDATA\[(.*?)\]\]>", re.S)
_BREAK = re.compile(r"(?i)<br\s*/?>|</p>|<p[^>]*>")
_NUMBERED = re.compile(r"^((?=[\w./-]*\d)[\w./-]+)\s+(\S.*)$")
LAW = re.compile(r"^(LEY|LEYES|C[ÓO]DIGO)\b")
KINDS = (
    (re.compile(r"^DECRETO"), "Decreto", "regulation"),
    (re.compile(r"^ACUERDO"), "Acuerdo", "regulation"),
    (re.compile(r"^RESOLUCI"), "Resolución", "regulation"),
    (re.compile(r"^REGLAMENTO"), "Reglamento", "regulation"),
    (re.compile(r"^ORDENANZA"), "Ordenanza", "regulation"),
    (re.compile(r"^INSTRUCTIVO"), "Instructivo", "regulation"),
    (re.compile(r"^(LEY|LEYES|C[ÓO]DIGO)"), "Ley", "law"),
    (re.compile(r"^(SENTENCIA|DICTAMEN|AUTO)"), "Corte Constitucional", "publication"),
)
SMALL = {"de", "la", "del", "los", "las", "y", "e", "en", "para", "por", "el", "a"}


def nice(name):
    words = (name or "").lower().split()
    return " ".join(w if (i and w in SMALL) else w[:1].upper() + w[1:] for i, w in enumerate(words))


def upper(line):
    letters = [c for c in line if c.isalpha()]
    return bool(letters) and all(c.isupper() for c in letters)


def kind_of(header):
    for pat, word, dtype in KINDS:
        if pat.search(header):
            return word, dtype
    return None


def lines_of(content):
    out = []
    for frag in _BREAK.split(content or ""):
        t = G.one_line(htmlmod.unescape(re.sub(r"<[^>]+>", " ", frag)))
        if t:
            out.append(t)
    return out


def parse_issue(content, issue, slug, published, url):
    """One entry per norm in an issue's sumario."""
    out, seen = [], {}
    branch, kind, body, buf = "", None, "", []
    fresh = [True]                      # no entry yet under the current header

    def add(number, summary, word, dtype):
        base = number or str(len(out) + 1)
        n = seen.get(base, 0)
        seen[base] = n + 1
        doc = "{0}:{1}{2}".format(slug, base, "-{0}".format(n + 1) if n else "")
        title = "{0} {1}: {2}".format(word, number, summary) if number else (
            "{0}: {1}".format(word, summary) if word and word not in summary else summary)
        out.append(G.entry("ro", doc, title[:300], dtype, body=nice(body) if body else nice(branch) or None,
                           published=published, url=url, summary=summary if len(title) > 300 else None,
                           status="Registro Oficial, {0}".format(issue) + (", " + nice(branch) if branch else ""),
                           refs=[number] if number else ()))
        fresh[0] = False

    def cont(line):
        e = out[-1]
        e["title"] = G.one_line(e["title"] + " " + line)[:300]

    for line in lines_of(content):
        if upper(line):
            if line.startswith(("FUNCIÓN", "FUNCION", "GOBIERNOS AUT")):
                branch, kind, body, buf = line, None, "", []
                fresh[0] = True
                continue
            if line.endswith(":"):
                head = G.one_line(" ".join(buf + [line[:-1]]))
                buf = []
                k = kind_of(head)
                fresh[0] = True
                if k:
                    kind, body = k, ""
                else:
                    body = head
                continue
            buf.append(line)
            continue
        if buf:                         # an upper-case fragment not closed by ':' (a law's name)
            text = G.one_line(" ".join(buf))
            buf = []
            if LAW.search(text):
                add(None, text, "Ley", "law")
        word, dtype = kind or ("", "publication")
        m = _NUMBERED.match(line)
        if m:
            add(m.group(1), m.group(2), word, dtype)
        elif out and not fresh[0] and ":" not in line[:80]:
            cont(line)                  # the summary's next printed line
        else:
            add(None, line, word, dtype)
    if buf:
        text = G.one_line(" ".join(buf))
        if LAW.search(text):
            add(None, text, "Ley", "law")
    return out


def parse_feed(page):
    """[(issue title, slug, ISO date, url, content)] from one feed page."""
    out = []
    for it in _ITEM.findall(page or ""):
        title = G.one_line(htmlmod.unescape((_TITLE.search(it) or [None, ""])[1] if _TITLE.search(it) else ""))
        link = (_LINK.search(it).group(1).strip() if _LINK.search(it) else "")
        d = _DATE.search(it)
        try:
            day = email.utils.parsedate_to_datetime(d.group(1)).date().isoformat() if d else None
        except (TypeError, ValueError):
            day = None
        c = _CONTENT.search(it)
        slug = link.rstrip("/").rsplit("/", 1)[-1] if link else None
        if title and slug and day:
            out.append((title, slug, day, link, c.group(1) if c else ""))
    return out


def fetch(client, today, log=print):
    entries, gaps, notes = [], [], []
    stop = (datetime.date.fromisoformat(today) - datetime.timedelta(days=DAYS)).isoformat()
    for cat, label in CATEGORIES:
        issues = 0
        for n in range(1, MAX_PAGES + 1):
            url = FEED.format(cat) + ("?paged={0}".format(n) if n > 1 else "")
            try:
                page = client.get_text(url, "ec-govdocs", "ro-{0}-{1}".format(cat, n))
            except Exception as exc:                    # noqa: BLE001
                if n == 1 or "404" not in str(exc):
                    gaps.append("{0} page {1} unreadable: {2}".format(label, n, str(exc)[:120]))
                break
            posts = parse_feed(page)
            if not posts:
                if n == 1:
                    gaps.append("{0}: the feed answered with no issue".format(label))
                break
            for title, slug, day, link, content in posts:
                if day < stop:
                    continue
                issues += 1
                entries += parse_issue(content, title, slug, day, link)
            if min(p[2] for p in posts) < stop:
                break
        notes.append("{0} {1}".format(issues, label))
    return G.fetched(entries, gaps=gaps, note="issues of the last {0} days: {1}".format(
        DAYS, ", ".join(notes)))


SOURCES = (
    G.Source(code="ro", name="Registro Oficial (issue sumarios)", url=BASE + "/", fetch=fetch),
)
