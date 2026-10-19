"""Austria (Nationalrat, Bundesrat): the minister's answer to an Anfrage (19 October 2026).

src/pq_answers.py is the design; this is the Austrian Parliament's source and
identifiers.

THE GAP. at_items keeps every schriftliche Anfrage (art 'J', 'J-BR') and
mündliche Anfrage ('M', 'M-BR') of the Gesetzgebungsperiode by its Betreff
only (tools/at_rollcalls.py); the Anfragebeantwortung ('AB') is a separate
item, and nothing joined the two or read either text.

THE SOURCE. The Parliament's own Gegenstand pages, as JSON
(www.parlament.gv.at/gegenstand/<gp>/<ityp>/<inr>?json=TRUE, the history
page tools/at_rollcalls.py already reads), and the documents they list under
/dokument/ (an HTML or PDF of the Anfrage, a PDF of the Beantwortung). These
are web pages, not the documented Filter API: every URL asks robots.txt
through the guarded client, and the few hundred history pages the Parliament
disallows (privacy takedowns) are an `unreadable` with robots' reason, never
fetched.

THE LINK, by the Parliament's own references only:
  * the Anfrage's history page carries a stage "Schriftliche Beantwortung
    (<a href="/gegenstand/XXVIII/AB/1147">1147/AB</a>)": that path is the
    answer; the AB's own page names the Anfrage back in `reference`
    ("Beantwortet", zitation "1234/J"), and that back-reference must match,
    or the answer is not taken.
  * the DUE DATE is the Parliament's own: the first stage prints "Einlangen
    im Nationalrat (Frist: 25.06.2025)" (two months, GOG-NR § 91 Abs. 4, but
    the date stored is the one printed, never computed here).
  * a mündliche Anfrage is answered in the Fragestunde: the stage "<n>.
    Sitzung des Nationalrates: Beantwortung der mündlichen Anfrage" says when.
    The answer is spoken, with Zusatzfragen, in the Stenographisches
    Protokoll, and is not isolated: the question (its text is the page's
    description) is stored, answered, with the sitting and no answer text.

THE TEXTS. The Anfrage: its "elektr. übermittelte Version" HTML (tags out),
else its PDF; the Beantwortung: its PDF (pypdf through src/prov_fetch.pdf_text,
already used here), else any HTML version. A PDF with no text layer (a scan)
is `unreadable`: there is no OCR on this machine (src/ocr.py is the Mini's,
and only for the scans it names).

The Beantwortung is kept from the minister's own answer on
(ministers_text): the letter's head restates the Anfrage, and pypdf's page
furniture is not the answer.

THE ASKER: "Eingebracht von" on the page, whose /person/<PAD> joins
at_members.pad, the Parliament's own person id. Several are joined by '; ';
asker_id is the first. THE MINISTRY: the Beantwortung's "Beantwortet durch"
(name, and ltext: the ministry), else the Anfrage's "Eingebracht an".
"""

from __future__ import annotations

import html as _html
import json
import re

from src import pq_answers

FEED = "at-pq-answers"
SITE = "https://www.parlament.gv.at"
QUESTION_ARTS = ("J", "M", "J-BR", "M-BR")
_AB_LINK = re.compile(r'href="(/gegenstand/[^"]+/AB(?:-BR)?/\d+)"')
_FRIST = re.compile(r"Frist:\s*(\d{1,2})\.(\d{1,2})\.(\d{4})")
_PAD = re.compile(r"/person/(\d+)")


def iso(text):
    m = re.search(r"(\d{1,2})\.(\d{1,2})\.(\d{4})", text or "")
    if m:
        return "{0}-{1:02d}-{2:02d}".format(int(m.group(3)), int(m.group(2)), int(m.group(1)))
    m = re.match(r"(\d{4}-\d{2}-\d{2})", text or "")
    return m.group(1) if m else None


def html_text(raw):
    """The visible text of a Word-made HTML document, paragraphs kept as lines."""
    s = re.sub(r"(?is)<(style|script)\b.*?</\1>", " ", raw or "")
    s = re.sub(r"(?s)<!--.*?-->", " ", s)
    m = re.search(r"(?is)<body[^>]*>(.*)</body>", s)
    s = m.group(1) if m else s
    s = re.sub(r"(?i)<br\s*/?>|</(p|div|h\d|li|tr|table)>", "\n", s)
    s = _html.unescape(re.sub(r"<[^>]+>", "", s))
    s = re.sub(r"[ \t\r\f\v ]+", " ", s)
    return "\n".join(line.strip() for line in s.split("\n") if line.strip())


_FURNITURE = re.compile(r"(?m)^[ \t]*(?:\d+/AB(?:-BR)?|\d+ von \d+|vom \d{1,2}\.\d{1,2}\.\d{4} zu \d+/J.*|"
                        r"www\.parlament\.gv\.at|(?:Geschäftszahl:?\s*)?[\d.-]{6,}\s+\d+ von \d+)[ \t]*$")
_LETTER_END = re.compile(r"wie\s+folgt\s*:", re.I)
_FIRST_ITEM = re.compile(r"\n\s*Zu(?:r)?\s+(?:den\s+)?Frage(?:n)?\b")
LETTER_HEAD_CHARS = 4000


def ministers_text(text):
    """The Beantwortung from the minister's own answer on.

    Left out: the page furniture pypdf reads on every page ('1147/AB',
    '1 von 3', 'vom 25.06.2025 zu 1234/J (XXVIII. GP)', 'www.parlament.gv.at')
    and the letter's head (letterhead, address, 'die Abgeordneten ... haben
    am ... unter der Nr. ... an mich eine schriftliche parlamentarische
    Anfrage ... gerichtet'), which restates the Anfrage: the answer starts
    after "wie folgt:", or at the first "Zur Frage", when either is in the
    opening LETTER_HEAD_CHARS. Kept: everything after, the questions as the
    minister reprints them included."""
    t = _FURNITURE.sub("", text or "")
    t = re.sub(r"\n{2,}", "\n", t)
    m = _LETTER_END.search(t, 0, LETTER_HEAD_CHARS)
    if m:
        return t[m.end():].strip()
    m = _FIRST_ITEM.search(t, 0, LETTER_HEAD_CHARS)
    return (t[m.start():] if m else t).strip()


def page_content(raw):
    """The `content` of a ?json=TRUE history page, or None."""
    try:
        got = json.loads(raw) if isinstance(raw, str) else raw
    except (TypeError, ValueError):
        return None
    return (got or {}).get("content") if isinstance(got, dict) else None


def names(content, funktext):
    """[(name, pad, ltext)] of the page's names with that role."""
    out = []
    for n in (content or {}).get("names") or []:
        if (n.get("funktext") or "").strip().lower() == funktext.lower():
            m = _PAD.search(n.get("url") or "")
            out.append((n.get("name"), m.group(1) if m else None, n.get("ltext")))
    return out


def stages(content):
    return [(iso(s.get("date")), s.get("text") or "") for s in (content or {}).get("stages") or []]


def due_of(content):
    for _d, text in stages(content):
        m = _FRIST.search(text)
        if m:
            return "{0}-{1:02d}-{2:02d}".format(int(m.group(3)), int(m.group(2)), int(m.group(1)))
    return None


def answer_paths(content):
    """The Beantwortung items the Anfrage's own stages link, in order."""
    out = []
    for _d, text in stages(content):
        for p in _AB_LINK.findall(text):
            if p not in out:
                out.append(p)
    return out


def oral_answer(content):
    """(date, sitting path) of 'Beantwortung der mündlichen Anfrage', or (None, None)."""
    for d, text in stages(content):
        if "beantwortung der mündlichen anfrage" in text.lower():
            m = re.search(r'href="(/gegenstand/[^"]+)"', text)
            return d, (m.group(1) if m else None)
    return None, None


def withdrawn(content):
    return any("zurückgezogen" in text.lower() or "zurückziehung" in text.lower()
               for _d, text in stages(content))


def documents(content):
    """[(group title, link, type)] of the page's documents."""
    out = []
    for g in (content or {}).get("documents") or []:
        for d in g.get("documents") or []:
            out.append((g.get("title") or "", d.get("link") or "", (d.get("type") or "").upper()))
    return out


def pick(docs, word):
    """The best document of a group whose title has `word`: the electronic
    HTML, then a PDF that is not the scanned original, then any PDF."""
    mine = [d for d in docs if word.lower() in d[0].lower()]
    order = ([d for d in mine if d[2] == "HTML"] +
             [d for d in mine if d[2] == "PDF" and "gescannt" not in d[0].lower() and "/imfname_" not in d[1]] +
             [d for d in mine if d[2] == "PDF"])
    return [d for i, d in enumerate(order) if d not in order[:i]]


def back_refers(ab_content, j_path):
    """The AB names the Anfrage it answers ('reference', or its description)."""
    for r in (ab_content or {}).get("reference") or []:
        if (r.get("url") or "").rstrip("/") == j_path.rstrip("/"):
            return True
    return False


class AustriaPQReader(pq_answers.Reader):
    cc = "at"
    version = "2"
    table, key_col = "at_items", "item_key"
    member_table, member_key = "at_members", "pad"
    language = "de"

    def __init__(self, client):
        self.client = client

    def candidates(self, conn):
        marks = ",".join("?" * len(QUESTION_ARTS))
        return pq_answers.on_ground_rows(
            conn, "SELECT item_key AS key, introduced AS date, title, areas, art, persons "
                  "FROM at_items WHERE art IN ({0})".format(marks), QUESTION_ARTS)

    def _page(self, path):
        raw = self.client.get_text("{0}{1}?json=TRUE".format(SITE, path), FEED,
                                   "page-" + path.strip("/").replace("/", "-"), archive=False)
        c = page_content(raw)
        if c is None:
            raise ValueError("no JSON content at {0}".format(path))
        return c

    def _doc_text(self, choices):
        """(text, url) of the first document that yields text, else (None, why)."""
        from src import prov_fetch
        why = "no document listed"
        for _title, link, typ in choices:
            url = SITE + link
            slug = "doc-" + link.strip("/").replace("/", "-")[-80:]
            if typ == "HTML":
                text = html_text(self.client.get_text(url, FEED, slug, archive=False))
            elif typ == "PDF":
                raw = self.client.get_bytes(url, FEED, slug, archive=False)
                try:
                    text = prov_fetch.pdf_text(raw)
                except Exception as exc:                # noqa: BLE001 - prov_fetch.Unreadable
                    why = "PDF {0}: {1}".format(link, str(exc)[:100])
                    continue
                text = text.replace("\n=====PAGE\n", "\n")
            else:
                continue
            if len(re.sub(r"\s+", "", text or "")) >= 80:
                return text.strip(), url
            why = "{0} {1} has no text layer (a scan; no OCR here)".format(typ, link)
        return None, why

    def fetch(self, row):
        key = str(row["key"])
        path = "/gegenstand/" + key
        refs = [key]
        try:
            j = self._page(path)
        except Exception as exc:                        # noqa: BLE001 - robots refusal, 404, ...
            return pq_answers.unreadable("{0}: {1}".format(type(exc).__name__, str(exc)[:160]), refs)
        askers = names(j, "Eingebracht von")
        to = names(j, "Eingebracht an")
        asker = "; ".join(n for n, _p, _l in askers if n) or None
        asker_id = next((p for _n, p, _l in askers if p), None)
        due = due_of(j)
        common = dict(asker=asker, asker_id=asker_id, due=due, language="de")
        art = (row.get("art") or "").replace("-BR", "")
        if art == "M":
            q = html_text(re.sub(r"(?i)<br\s*/?>", "\n", j.get("description") or ""))
            when, sitting = oral_answer(j)
            ministry = to[0][2] if to else None
            if when:
                return pq_answers.Answer("answered", question_text=q, answered=when, ministry=ministry,
                                         answered_by=to[0][0] if to else None,
                                         url=SITE + (sitting or path), refs=refs + [
                                             sitting or "", "answer not isolated: answered orally in "
                                             "the Fragestunde (Stenographisches Protokoll)"], **common)
            if withdrawn(j):
                return pq_answers.Answer("withdrawn", question_text=q, url=SITE + path, refs=refs, **common)
            return pq_answers.Answer("unanswered", question_text=q, ministry=ministry, url=SITE + path,
                                     refs=refs, **common)
        q, why = self._doc_text(pick(documents(j), "Anfrage"))
        if not q:
            return pq_answers.unreadable("the Anfrage's text: " + why, refs)
        abs_ = answer_paths(j)
        if not abs_:
            status = "withdrawn" if withdrawn(j) else "unanswered"
            return pq_answers.Answer(status, question_text=q, ministry=to[0][2] if to else None,
                                     url=SITE + path, refs=refs, **common)
        texts, ministry, by, answered, url = [], None, None, None, None
        for ab in abs_:
            try:
                c = self._page(ab)
            except Exception as exc:                    # noqa: BLE001
                return pq_answers.unreadable("{0} {1}: {2}".format(ab, type(exc).__name__, str(exc)[:140]),
                                             refs + [ab])
            if not back_refers(c, path):
                return pq_answers.unreadable("{0} does not name {1} as the Anfrage it answers".format(ab, key),
                                             refs + [ab])
            text, why = self._doc_text(pick(documents(c), "beantwortung"))
            if not text:
                return pq_answers.unreadable("the Beantwortung {0}: {1}".format(c.get("zitation") or ab, why),
                                             refs + [ab])
            texts.append(ministers_text(text))
            refs.append(ab.replace("/gegenstand/", ""))
            who = names(c, "Beantwortet durch")
            if who:
                by, ministry = who[0][0], who[0][2] or ministry
            answered = iso(c.get("einlangen")) or answered
            url = SITE + ab
        return pq_answers.Answer("answered", question_text=q, answer_text="\n\n".join(texts),
                                 answered=answered, ministry=ministry or (to[0][2] if to else None),
                                 answered_by=by, url=url, refs=refs, **common)


def make_reader(client):
    return AustriaPQReader(client)
