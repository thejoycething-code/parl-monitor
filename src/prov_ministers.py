"""Provincial cabinets, for finding a minister by the Speaker's call (22 December 2026).

Ontario's, Alberta's and Manitoba's Speakers give a minister the floor by portfolio, not by name or riding
(">> Minister of Health. >> Thank you, Speaker."), so a minister's answers in question period were not found by
name. Each cabinet maps a minister to their titles, and src/es_youtube.turns_portfolio reads the calls.

THE SOURCES.

  * Alberta: www.alberta.ca/premier-cabinet, the Government's own page. Each card: "<role> Name" in its heading
    and "Name was sworn in as <titles> on <date>."
  * Manitoba: www.gov.mb.ca/minister/index.html, the Government's own page, the same sentence ("Hon. Name was
    sworn in as <titles> on <date>.").
  * Prince Edward Island, Yukon, Nova Scotia, Newfoundland and Labrador: Wikipedia's "Executive Council of ..."
    articles, their Portfolio | Minister table (the Governments' pages answer a bot check or list no titles).
  * Ontario: ontario.ca has no cabinet list we can read and ola.org refuses us (Akamai), so Wikipedia's "Ford
    ministry" article, its "Current composition" table (Minister || Portfolio, a row per portfolio, rowspans
    for the minister), through the MediaWiki API. CC BY-SA; only names and titles are kept.

A page that doesn't answer or doesn't parse leaves the cabinet cached before (if any) in place; no cabinet means
the minister is found as before, by riding only. Kept a week in data/live (not committed).
"""

import datetime
import html
import json
import os
import re
import time
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOLDER = os.path.join(ROOT, "data", "live")
KEEP = 7 * 86400
SOURCES = {
    "ca-ab": "https://www.alberta.ca/premier-cabinet",
    "ca-mb": "https://www.gov.mb.ca/minister/index.html",
    "ca-on": "https://en.wikipedia.org/w/api.php?action=parse&page=Ford_ministry&prop=wikitext&format=json",
}
WIKI_COUNCIL = "https://en.wikipedia.org/w/api.php?action=parse&page=%s&prop=wikitext&format=json&redirects=1"
for _cc, _page in (("ca-pe", "Executive_Council_of_Prince_Edward_Island"), ("ca-yt", "Executive_Council_of_Yukon"),
                   ("ca-ns", "Executive_Council_of_Nova_Scotia"),
                   ("ca-nl", "Executive_Council_of_Newfoundland_and_Labrador"),
                   ("au-nt", "Finocchiaro_ministry"), ("ca-nb", "Executive_Council_of_New_Brunswick"),
                   ("ca-sk", "Executive_Council_of_Saskatchewan"),
                   ("ca-nt", "20th_Northwest_Territories_Legislative_Assembly")):   # the Assembly's page names no portfolios        # nt.gov.au answers a bot check
    SOURCES[_cc] = WIKI_COUNCIL % _page
# Quebec: the French Wikipedia's "Conseil exécutif du Québec", its Nom | Fonction table (quebec.ca's page moved)
SOURCES["ca-qc"] = WIKI_COUNCIL.replace("en.wikipedia", "fr.wikipedia") % "Conseil_ex%C3%A9cutif_du_Qu%C3%A9bec"        # their Governments' pages refuse us (a bot check) or list no titles
TITLE_START = r"(?:Premier ministre|Première ministre|Vice-premier ministre|Vice-première ministre|Ministre|Président du Conseil"\
              r"|Présidente du Conseil|Leader parlementaire|Deputy Chief Minister|Chief Minister|Treasurer|Attorney-General|Deputy Premier|Premier|Minister|Associate Minister|Attorney General|Solicitor General|President of"\
              r"|Government House Leader|Deputy (?:Government )?House Leader|House Leader|Chair of Cabinet)"
_SPLIT = re.compile(r",\s*(?:and\s+)?(?=%s)|\s+(?:and|&)\s+(?=%s)" % (TITLE_START, TITLE_START))
SMALL = {"of", "and", "the", "for", "minister", "responsible", "s",
         "de", "des", "du", "la", "le", "l", "d", "et", "aux", "au", "ministre", "responsable"}     # Quebec's titles


def fold(text):
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(c for c in text if not unicodedata.combining(c)).lower().replace("’", "'")
    return " ".join(re.sub(r"[^a-z0-9' ]+", " ", text).split())


def split_titles(text):
    """'Deputy Premier, Minister of Health, Seniors and Long-Term Care' -> ['Deputy Premier', 'Minister of Health,
    Seniors and Long-Term Care']; 'Minister of Justice and Attorney General' -> two."""
    text = " ".join(html.unescape(text).replace("\xa0", " ").split()).strip(" .,;")
    return [t.strip(" .,;") for t in _SPLIT.split(text) if t.strip(" .,;")]


def parse_sworn(page):
    """Alberta's and Manitoba's pages -> {name: [titles]}, from "Name was sworn in as <titles> on <date>"."""
    text = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", page)).replace("\xa0", " ").split())
    out = {}
    for m in re.finditer(r"(?:Hon\.\s+|Honourable\s+)?([A-Z][\w'’.-]+(?:\s+[A-Z][\w'’.-]+){1,3}) was sworn in as "
                         r"(.+?) on [A-Z][a-z]+ \d{1,2}, \d{4}", text):
        words = [w for w in m.group(1).split() if w not in ("Premier", "Minister", "Deputy", "Associate", "Hon.", "More", "Learn")]
        half = len(words) // 2
        if len(words) % 2 == 0 and words[:half] == words[half:]:
            words = words[:half]        # Alberta's card: "Premier Danielle Smith" heads "Danielle Smith was sworn in"
        name, titles = " ".join(words), m.group(2)
        titles = re.sub(r"^(?:the\s+)?", "", titles)
        titles = re.sub(r"\s+of Alberta(?=\s+and|$|,)", "", titles)        # "Premier of Alberta and Minister of ..."
        out.setdefault(name, [])
        out[name] += [t for t in split_titles(titles) if t not in out[name]]
    return out


def _wiki_plain(cell):
    cell = re.sub(r"\{\{\s*[Ss]ort\s*\|[^|{}]*\|(.*?)\}\}", r"\1", cell)
    cell = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", cell)
    cell = re.sub(r"\{\{[^{}]*\}\}", "", cell)
    cell = re.sub(r"<[^>]+>", " ", cell)
    cell = re.sub(r"^\s*(?:rowspan|colspan|style|class)\s*=\s*\"?[^|\"]*\"?\s*\|", "", cell)
    return " ".join(html.unescape(cell).replace("'''", "").replace("''", "").split())


def parse_wiki_ministry(wikitext):
    """The "Current composition" table of a Wikipedia ministry article -> {name: [titles]}."""
    start = wikitext.find("Current composition")
    if start < 0:
        return {}
    body = wikitext[start:]
    end = body.find("\n==", 5)
    body = body[:end if end > 0 else len(body)]
    out, who = {}, None
    for table in re.findall(r"\{\|(.*?)\n\|\}", body, re.S):
        if "sortname" not in table:
            continue
        for row in table.split("\n|-")[1:]:
            cells = [c for line in row.strip().split("\n") if line.startswith("|") and not line.startswith("|+")
                     for c in line[1:].split("||")]
            for raw in cells:
                m = re.search(r"\{\{\s*sortname\s*\|([^|}]+)\|([^|}]+)", raw)
                if m:
                    who = "%s %s" % (m.group(1).strip(), m.group(2).strip())
                    out.setdefault(who, [])
                    continue
                plain = _wiki_plain(raw)
                if who and re.match(TITLE_START, plain) and not re.fullmatch(r"[\d\s]+", plain):
                    for t in split_titles(plain):
                        if t not in out[who]:
                            out[who].append(t)
    return {k: v for k, v in out.items() if v}


def parse_portfolio_table(wikitext):
    """A Wikipedia "Executive Council of ..." table of Portfolio | Minister rows (PEI, Yukon, Nova Scotia,
    Newfoundland and Labrador): the titles in the row's first cell (one a line, "<br>", "* " or "& " apart), the
    minister the cell that is only a link -> {name: [titles]}."""
    out = {}
    for table in re.findall(r"\{\|(.*?)\n\|\}", wikitext, re.S):
        if not re.search(r"!\s*(?:(?:colspan|scope)=\S+\s*\|\s*)?(?:Portfolio|Office|Fonction)", table):
            continue
        out = _portfolio_rows(table, out)
    return out


def _portfolio_rows(table, before):
    """One table's rows; a minister it lists replaces what an earlier table gave them (the Northern Territory's
    article: the interim arrangement, then the full one)."""
    out, kept = {}, dict(before)
    carry, left = None, 0           # New Brunswick's "rowspan=3 | [[Susan Holt]]": her next rows hold a title only
    for row in table.split("\n|-")[1:]:
        cells, cur = [], None
        for line in row.strip("\n").split("\n"):
            if line.startswith("!"):
                cells, cur = [], None
                break
            if line.startswith("|"):
                for part in line[1:].split("||"):
                    cur = [part.lstrip("| ")]       # the Northern Territory's rows open "|| Hon [[...]]"
                    cells.append(cur)
            elif cur is not None:
                cur.append(line)
        cells = [re.sub(r"^\s*(?:(?:rowspan|colspan|style|align)=\S+\s*)+\|\s*", "", "\n".join(c)) for c in cells]
        spans = re.findall(r"rowspan=\"?(\d+)", row.split("\n|", 2)[1] if "\n|" in row else row)
        # the minister: the cell that is only a link (PEI: "[[Rob Lantz]]"; the Northern Territory, before its
        # titles: "Hon [[Lia Finocchiaro]], MLA")
        who = next((k for k, c in enumerate(cells) if re.fullmatch(r"\s*(?:Hon\.?\s+)?\[\[(?!File:)[^\]]+\]\]"
                                                                    r"(?:,\s*MLA)?\s*", c)
                    and not re.search(r"Minister|Premier|Attorney", c)), None)
        if who is None and left > 0 and cells:
            left -= 1
            name, cells, who = carry, [""] + cells, 0
        elif who is None or not [c for k, c in enumerate(cells) if k != who and c.strip()]:
            left = 0
            continue
        else:
            name = re.sub(r"^Hon\.?\s+|,\s*MLA$", "", _wiki_plain(cells[who]))
            name = re.sub(r"\s*\(.*?\)$", "", name)
            carry, left = name, (int(spans[0]) - 1 if spans else 0)
        text = re.sub(r"<br\s*/?\s*>|\n\s*[*:]+\s*|\n|&nbsp;", "\n",       # Saskatchewan's "<br /\n>"
                      "\n".join(c for k, c in enumerate(cells) if k != who))
        titles = []
        for line in text.split("\n"):
            line = _wiki_plain(re.sub(r"^\s*[&*:]\s*", "", line))
            held = re.search(r"\s*\(\d{4}\s*[–-]\s*(present|\d{4})?\s*\)\s*$", line)
            if held:            # Newfoundland and Labrador's "Minister of Housing (2025–2026)": held no longer
                if held.group(1) and held.group(1) != "present":
                    continue
                line = line[:held.start()]
            line = re.sub(r"^(Deputy Premier|Premier) of [A-Z][\w ]+$", r"\1", line)
            for t in split_titles(line):
                if re.match(TITLE_START, t) and t not in titles:
                    titles.append(t)
        if titles and name.lower() != "vacant":
            out.setdefault(name, [])
            out[name] += [t for t in titles if t not in out[name]]
    kept.update(out)
    return kept


def parse(cc, raw):
    if cc == "ca-on":
        return parse_wiki_ministry(json.loads(raw).get("parse", {}).get("wikitext", {}).get("*", ""))
    if "wikipedia.org/w/api.php" in SOURCES.get(cc, ""):
        return parse_portfolio_table(json.loads(raw).get("parse", {}).get("wikitext", {}).get("*", ""))
    return parse_sworn(raw)


def cabinet(cc, get=None, folder=None, now=time.time):
    """{name: [titles]} for the province, from the week's cache or its source; {} when neither answers."""
    if cc not in SOURCES:
        return {}
    folder = folder or FOLDER
    path = os.path.join(folder, "prov-ministers-%s.json" % cc)
    kept = {}
    try:
        with open(path, encoding="utf-8") as fh:
            kept = json.load(fh)
        if now() - kept.get("at", 0) < KEEP and kept.get("cabinet"):
            return kept["cabinet"]
    except (OSError, ValueError):
        pass
    try:
        if get is None:
            from src import es_video
            get = es_video._get
        got = parse(cc, get(SOURCES[cc]).decode("utf-8", "replace"))
    except Exception:
        got = {}
    if len(got) < 5:        # a page that didn't parse: keep what was there
        return kept.get("cabinet") or {}
    since = kept.get("since")
    if kept.get("cabinet") and kept["cabinet"] != got:     # a shuffle seen: older sittings had other holders
        since = time.strftime("%Y-%m-%d", time.gmtime(now()))
    os.makedirs(folder, exist_ok=True)
    with open(path + ".part", "w", encoding="utf-8") as fh:
        json.dump({"at": now(), "source": SOURCES[cc], "cabinet": got, "since": since}, fh, ensure_ascii=False)
    os.replace(path + ".part", path)
    return got


RECENT = 120     # days back a sitting's titles are read against today's cabinet (22 December 2026)


def holds(cc, day, today=None, folder=None):
    """May the cabinet as it stands name who held a title on `day`? Only for a sitting in the last RECENT days, and
    none before a shuffle this cache saw (its "since"): a title called months ago may have been someone else's."""
    today = today or datetime.date.today()
    if day < today - datetime.timedelta(days=RECENT):
        return False
    try:
        with open(os.path.join(folder or FOLDER, "prov-ministers-%s.json" % cc), encoding="utf-8") as fh:
            since = json.load(fh).get("since")
    except (OSError, ValueError):
        since = None
    return not since or day.isoformat() >= since


def whose(cab, name):
    """The cabinet's key for the member asked for (every word of the shorter name in the longer), or None."""
    norm = lambda n: [{"saint": "st", "sainte": "ste"}.get(w, w) for w in fold(n.replace("-", " ")).split()]
    want = norm(name)        # "Paul St-Pierre Plamondon", Wikipedia's "Paul Saint-Pierre Plamondon"
    hits = [k for k in cab if want and (set(want) <= set(norm(k)) or set(norm(k)) <= set(want))
            and want[-1] == norm(k)[-1]]
    if not hits and len(want) > 1:     # "Robert McKee" on the roster, "Rob McKee" in the cabinet
        hits = [k for k in cab if norm(k)[-1] == want[-1] and len(norm(k)) > 1 and len(min(norm(k)[0], want[0])) >= 3
                and (norm(k)[0].startswith(want[0]) or want[0].startswith(norm(k)[0]))]
    return hits[0] if len(hits) == 1 else None


def _content(text):
    """The title's own words, plural or not ("Hospitals" heard for "Hospital", "Addictions" for "Addiction")."""
    return {w[:-1] if len(w) > 4 and w.endswith("s") else w
            for w in fold(text).replace("-", " ").replace("'", " ").split()} - SMALL - {"associate", "deputy"}


def _kind(text):
    """The title's rank: an associate minister's call is never the minister's, nor the Deputy Premier's the
    Premier's."""
    f = fold(text).split()[:2]
    return ("associate" if "associate" in f else "deputy" if "deputy" in f else "",
            f[-1] if f and f[-1] in ("premier", "minister", "attorney", "solicitor", "president") else f[0] if f else "")


def called(cab, phrase):
    """As _called, also for a call giving two titles ("Minister of Finance and the President of Treasury Board",
    both one minister's) and for one by name ("Minister LaGrange.")."""
    who = _called(cab, phrase)
    if who:
        return who
    parts = [t for t in re.split(r"\s+and\s+(?:the\s+)?(?=%s)" % TITLE_START, " ".join((phrase or "").split())) if t]
    if len(parts) > 1:
        got = {_called(cab, t) for t in parts}
        return got.pop() if len(got) == 1 and None not in got else None
    f = fold(phrase).split()
    if len(f) == 2 and f[0] == "minister":
        hits = [n for n in cab if fold(n).split()[-1] == f[1]]
        return hits[0] if len(hits) == 1 else None
    return None


def _called(cab, phrase):
    """The minister the Speaker's call names ("Minister of Health", "Premier"), or None when it fits none or more
    than one equally. A title the call gives whole beats one the call begins ("Minister of Health" for "Minister
    of Health, Seniors and Long-Term Care"); and last, a title holding every word the call gives ("Minister of
    Colleges and Universities" for "Minister of Colleges, Universities, Research Excellence and Security")."""
    p = fold(phrase)
    p = "premier" if p == "first minister" else p       # Manitoba's Speaker: "The honourable First Minister."
    if not p:
        return None
    best, who = 0, []
    for name, titles in cab.items():
        score = max((3 if fold(t) == p else 2 if fold(t).startswith(p + " ") and len(p.split()) >= 3
                     else 1 if _content(p) and _content(p) <= _content(t) and _kind(p) == _kind(t) else 0)
                    for t in titles) if titles else 0
        if score > best:
            best, who = score, [name]
        elif score == best and score:
            who.append(name)
    return who[0] if best and len(who) == 1 else None
