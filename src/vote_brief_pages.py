"""Vote briefs on the staff site: one "Vote briefs" page per edition.

    from src import vote_brief_pages as vbp
    rows = vbp.briefs("nl")                       # the edition's briefs, newest first
    pages, search = vbp.pages("nl", conn)         # {relative path: html}, search rows
    python3 tools/make_vote_briefs.py partner_site   # the UK's, in every deploy

WHY. Christopher, 22 October 2026: "build the briefs page". Every recorded
vote on our ground that the watchers brief is written to data/briefs/ and
committed by the job that wrote it, but the only way in was the DM to Chris:
no staff-site page showed them. Now each edition with briefs has
/<code>/vote-briefs.html (the UK's is /vote-briefs.html), linked from its
sidebar ("Vote briefs") only where it has briefs, with one page per brief.

WHICH FILES ARE VOTE BRIEFS (data/briefs/, by name; nothing else there is):

  division-<c|l><id>.md            the UK's Commons and Lords division watch
                                   (tools/division_brief.py)            -> UK
  scotland-|wales-|ni-division-*   the devolved briefs
                                   (tools/devolved_brief.py)            -> UK
  us-|ie-|au-division-*            src/vote_brief.py's three parliaments -> us, ie, au
  <cc>-votes-<date>-<key>.md       the country vote briefs
                                   (src/country_vote_brief.py)          -> <cc>, or the
                                   Latin America edition for its countries
                                   (country_site.LATAM)

Not briefs of a vote, so not here: the daily sweep of new items
(day-sweep-*.md), "since the last vote" (since-vote-*.md) and the campaign
briefs in briefs/ (the RF4 brief builder's). A brief headed "SAMPLE" (made
from a test store, never sent) is left out.

WHAT A ROW SAYS, read from the brief itself (the brief is the record; this
module adds nothing to it but the verdict):

  * date        the vote's date (the file name's, else the header's);
  * vote        the decisive vote's title (the brief's first "## ... vote"
                heading), else the brief's own title;
  * where       the chamber, as the brief's header names it;
  * outcome     the brief's "Result:" line (UK, US, Ireland, Australia), else
                the decisive vote's tally through country_pages.vote_outcome
                ("adopted, 150 for, 0 against");
  * areas       the campaign areas the brief names (its "Areas:" line), as
                the edition's area names; migration (area 11) hidden;
  * marker      "Briefed after the weekly review" where the brief carries
                country_vote_brief.REVIEWED (the EU's post-review briefs,
                PR #345, 22 October 2026);
  * verdict     WITH US, where one exists, and never inferred here. The briefs
                themselves carry no verdict (their rule: facts of the record
                only). For the UK it is config/vote_tracker.yaml's entry for
                the Commons division (signed_off and our_side); for every
                other edition country_pages.verdicts (a signed reading, else
                src/vote_verdicts.py's AUTOMATIC verdict, always worded
                "automatic, not signed off"). A US, Irish or Australian brief
                names its division key in its header; a country vote brief
                does not, so its votes are matched to the store's divisions
                (vote_verdicts.source(cc).divisions) on the date and the
                vote's title as the brief prints it. No match, no verdict:
                the row says "none yet".

THE PAGES. The index is a table, newest first, with filters by month and by
area and a switch for the post-review briefs (a few lines of script over the
rows; without script every row shows). Each brief's page is its Markdown
through partner.to_html, the site's renderer, under a short panel with the
row's facts and a link back. The search index gains one row per brief.

THE COUNT. 52 briefs on 22 October 2026, growing by a few a day across
every edition: far from the deploy's 15,000-file limit (tools/wrap_site.py
prints the count), so the pages are ordinary wrapped pages, not the lean
pattern the member profiles need (country_pages.lean_page, PR #338). Should
the count ever pass a few thousand, they can move to it unchanged.

Read only, on the store and on data/briefs/; writes only under the site
directory (through the callers: country_pages.build for the editions,
tools/make_vote_briefs.py and run_monday.py for the UK).
"""

from __future__ import annotations

import datetime
import html
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BRIEFS_DIR = os.path.join(ROOT, "data", "briefs")
VOTE_TRACKER = os.path.join(ROOT, "config", "vote_tracker.yaml")
HIDDEN = (11,)
UK = "uk"
PAGE = "vote-briefs.html"
FOLDER = "vote-briefs"
REVIEWED = "Briefed after the weekly review"     # country_vote_brief.REVIEWED
SEARCH_KIND = "Vote brief"

_DEVOLVED = ("scotland", "wales", "ni")
_OWN = ("us", "ie", "au")                        # src/vote_brief.py's parliaments
_DEVOLVED_NAMES = {"scotland": "Scottish Parliament", "wales": "Senedd", "ni": "Northern Ireland Assembly"}
_ISO = re.compile(r"(\d{4}-\d{2}-\d{2})")
_LONG = re.compile(r"\b(\d{1,2}) (January|February|March|April|May|June|July|August|September|October|"
                   r"November|December) (\d{4})\b")
_VOTE_HEAD = re.compile(r"^## (Decisive vote|Vote(?: \d+)?): (.+)$", re.M)
_RESULT_LINE = re.compile(r"^\*\*Result:\s*(.+?)\*\*\s*$", re.M)
_TALLY_LINE = re.compile(r"^- Tally: (.+)$", re.M)
_AREAS = re.compile(r"Areas: ([^\n]+?)\.(?: Terms:|\s*$)", re.M)
_SAID = re.compile(r"[Rr]esult as recorded: “([^”]*)”")
_KEY = re.compile(r"\. Division ([^\s]+?)\. Generated")
_NAMES_CACHE = {}
_MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September",
           "October", "November", "December")


# ---------------------------------------------------------------- which files

def edition_of(name):
    """(edition code, country code) of a brief's file name, or None for a
    file that is not a vote brief. The UK's edition code is UK."""
    from src import country_site
    if not name.endswith(".md"):
        return None
    if re.match(r"^division-[a-z]?\d+\.md$", name):
        return UK, "gb"
    m = re.match(r"^([a-z]+)-division-", name)
    if m:
        cc = m.group(1)
        if cc in _DEVOLVED:
            return UK, cc
        if cc in _OWN:
            return cc, cc
        return None
    m = re.match(r"^([a-z]{2})-votes-\d{4}-\d{2}-\d{2}-", name)
    if m:
        cc = m.group(1)
        return ("latam" if cc in country_site.LATAM else cc), cc
    return None


def _labels():
    """{area: name} for the area filter: the editions' names (src/latam.py's,
    which every country edition uses); migration hidden."""
    from src import latam
    return {a: n for a, n in latam.AREA_LABELS.items() if a not in HIDDEN}


def _names():
    """{area: [names]} a brief may call an area by: the editions' and the UK
    taxonomy's ("Free speech, privacy and civil liberties", as the Irish,
    US and Australian briefs print it)."""
    from src import latam
    out = {a: [n] for a, n in latam.AREA_LABELS.items()}
    try:
        from src import intel
        for a, n in intel.area_names(os.path.join(ROOT, "config", "taxonomy.yaml")).items():
            out.setdefault(a, []).append(n)
    except Exception:                                       # noqa: BLE001
        pass
    return {a: ns for a, ns in out.items() if a not in HIDDEN}


def _area_numbers(text, names=None):
    """The visible areas a brief's 'Areas:' text names (names hold commas, so
    they are matched whole, longest first)."""
    low = (text or "").lower()
    found = set()
    pairs = [(a, n.lower()) for a, ns in (names or _names()).items() for n in ns]
    for a, n in sorted(pairs, key=lambda p: -len(p[1])):
        if n in low:
            found.add(a)
            low = low.replace(n, " ")
    return sorted(found)


def _date(name, header):
    m = _ISO.search(name)
    if m:
        return m.group(1)
    m = _ISO.search(header or "")
    if m:
        return m.group(1)
    m = _LONG.search(header or "")
    if m:
        return datetime.date(int(m.group(3)), _MONTHS.index(m.group(2)) + 1, int(m.group(1))).isoformat()
    return ""


def _strip_md(text):
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text or "")
    return " ".join(text.replace("**", "").replace("*", "").replace("_", " ").split()).strip()


def parse(path, labels=None):
    """One brief's row, or None for a sample or an empty file."""
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    name = os.path.basename(path)
    got = edition_of(name)
    if not got or not text.strip():
        return None
    code, cc = got
    lines = text.splitlines()
    title_line = next((ln[2:].strip() for ln in lines if ln.startswith("# ")), "")
    if title_line.upper().startswith("SAMPLE"):
        return None
    title = title_line.split(": ", 1)[1] if ": " in title_line else title_line
    header = next((ln for ln in lines if ln.startswith("*") and not ln.startswith("**")), "")
    where = _strip_md(header).split(",", 1)[0].strip() if header else ""
    if cc in _DEVOLVED and not where:
        where = _DEVOLVED_NAMES[cc]
    heads = _VOTE_HEAD.findall(text)
    vote = _strip_md(heads[0][1]) if heads else title
    m = _RESULT_LINE.search(text)
    outcome = _strip_md(m.group(1)).rstrip(".") if m else _country_outcome(text)
    a = _AREAS.search(text)
    reviewed = next((_strip_md(ln) for ln in lines if ln.startswith("**" + REVIEWED)), "")
    key = _KEY.search(header)
    uk_id = re.match(r"^division-c(\d+)\.md$", name)
    return {"file": path, "name": name, "slug": name[:-3], "code": code, "cc": cc,
            "date": _date(name, header), "title": title, "vote": vote,
            "votes": [_strip_md(h[1]) for h in heads] or [vote], "where": where, "outcome": outcome,
            "areas": _area_numbers(a.group(1), _NAMES_CACHE.get("n")) if a else [],
            "reviewed": reviewed, "key": key.group(1) if key else None,
            "uk_id": uk_id.group(1) if uk_id else None, "verdict": None, "text": text}


def _country_outcome(text):
    """A country vote brief's decisive vote (its first vote section): the
    record's own word for the result and the tally, e.g. 'Adopted
    (“Aangenomen”), 150 for, 0 against'."""
    from src import country_pages
    heads = list(_VOTE_HEAD.finditer(text))
    part = text[heads[0].end():heads[1].start() if len(heads) > 1 else len(text)] if heads else text
    said = _SAID.search(part)
    t = country_pages._TALLY.search(part)
    probe = "result as recorded: “{0}”".format(said.group(1)) if said else ""
    word = country_pages.vote_outcome(probe) or country_pages.vote_outcome(t.group(0) if t else "")
    out = (word or "").capitalize()
    if said:
        out = "{0} (“{1}”)".format(out, said.group(1)) if out else "“{0}”".format(said.group(1))
    if t:
        out = "{0}{1}{2} for, {3} against".format(out, ", " if out else "", *t.groups())
    return out or "no result in the brief"


def _same(text):
    """A brief's text without its build stamp, to tell a rewrite of the same
    brief (the job ran twice) from a second brief of the day."""
    return re.sub(r"Generated \d{4}-\d{2}-\d{2}T\d{2}:\d{2}\.?", "", text)


def briefs(code, directory=None, labels=None):
    """The edition's vote briefs, newest first (date, then the file name, so a
    second brief of a day follows its first)."""
    directory = directory or BRIEFS_DIR
    labels = _labels() if labels is None else labels
    _NAMES_CACHE.setdefault("n", _names())
    out, seen = [], set()
    try:
        listed = set(os.listdir(directory))
        names = sorted(listed, key=lambda n: _seq(n, listed))      # a brief before its rewrite (-2)
    except OSError:
        return []
    for name in names:
        got = edition_of(name)
        if not got or got[0] != code:
            continue
        row = parse(os.path.join(directory, name), labels)
        if not row:
            continue
        same = _same(row["text"])
        if same in seen:                  # the same brief written twice: shown once
            continue
        seen.add(same)
        out.append(row)
    out.sort(key=lambda r: (r["date"], _seq(r["name"], listed)), reverse=True)
    return out


def _seq(name, names=()):
    """(stem, n) of a brief's file name: country_vote_brief.brief_path writes a
    second brief of the same stem as '<stem>-2.md', so '-2' counts only when
    '<stem>.md' is there too (a key can end in digits itself)."""
    m = re.match(r"^(.*)-(\d+)\.md$", name)
    if m and m.group(1) + ".md" in names:
        return (m.group(1), int(m.group(2)))
    return (name[:-3], 1)


def editions(directory=None):
    """{edition code: number of briefs} over data/briefs/."""
    out = {}
    try:
        names = os.listdir(directory or BRIEFS_DIR)
    except OSError:
        return out
    for name in names:
        got = edition_of(name)
        if got:
            out[got[0]] = out.get(got[0], 0) + 1
    return out


# ---------------------------------------------------------------- verdicts

def _norm(text):
    text = (text or "").replace("…", " ").lower()
    return " ".join(re.sub(r"[^\w]+", " ", text).split())


def uk_verdicts(path=None):
    """{Commons division id: words} from config/vote_tracker.yaml: a signed-off
    entry's side, else a draft's, said to be a draft."""
    try:
        import yaml
        with open(path or VOTE_TRACKER, encoding="utf-8") as handle:
            cfg = yaml.safe_load(handle) or {}
    except Exception:                                       # noqa: BLE001
        return {}
    out = {}
    for d in cfg.get("divisions") or []:
        side = str(d.get("our_side") or "").lower()
        if side not in ("aye", "no") or d.get("source") == "hansard":
            continue
        word = "Aye" if side == "aye" else "No"
        out[str(d.get("id"))] = ("with us: {0} (signed off)".format(word) if d.get("signed_off")
                                 else "with us: {0} (draft, not signed off)".format(word))
    return out


def uk_automatic_words(conn):
    """{Commons division id: words} of Westminster's AUTOMATIC verdicts
    (src/vote_verdicts.uk_automatic), said to be automatic; {} on failure."""
    try:
        from src import vote_verdicts as vv
        got = vv.automatic(conn, "uk")
    except Exception:                                       # noqa: BLE001
        got = {}
    return {k[1:]: "with us: {0} (automatic, not signed off)".format(
        "Aye" if v["side"] == "yes" else "No") for k, v in got.items() if k.startswith("c")}


def _division_index(conn, cc):
    """{date: [(normalised texts, (yes, no), key)]} of the store's divisions
    for a country, for matching a country vote brief to its division keys."""
    from src import vote_verdicts as vv
    out = {}
    try:
        rows = vv.source(cc).divisions(conn)
    except Exception:                                       # noqa: BLE001
        return out
    for r in rows:
        r = dict(r)
        date = str(r.get("date") or "")[:10]
        texts = [_norm(t) for t in (r.get("question"), r.get("title"), r.get("subject")) if t]
        tally = (_int(r.get("yes")), _int(r.get("no")))
        out.setdefault(date, []).append((texts, tally, str(r.get("key"))))
    return out


def _int(x):
    try:
        return int(str(x).replace(",", ""))
    except (TypeError, ValueError):
        return None


def _match(index, date, title, tally=None, topic=None):
    """The one division key a brief's vote is, or None: its date, its title as
    the brief prints it (whole, or the start of a clipped one) inside one of
    the division's texts, then, among several, the same tally, then the
    brief's own title (the bill) among the division's texts."""
    want = _norm(title)
    if (title or "").rstrip().endswith("…"):
        want = want.rsplit(" ", 1)[0]           # a clipped title ends in part of a word
    if not want:
        return None
    hits = [(texts, t, k) for texts, t, k in index.get(date, ()) if any(want in x for x in texts)]
    if len({k for _x, _t, k in hits}) > 1 and tally:
        hits = [h for h in hits if h[1] == tally]
    if len({k for _x, _t, k in hits}) > 1 and topic:
        top = _norm(topic)[:60]
        hits = [h for h in hits if top and any(x.startswith(top) or top in x for x in h[0])]
    keys = {k for _x, _t, k in hits}
    return keys.pop() if len(keys) == 1 else None


def _vote_tallies(text):
    """(yes, no) per '## ... vote' section of a country vote brief, or None."""
    from src import country_pages
    heads = list(_VOTE_HEAD.finditer(text))
    out = []
    for i, m in enumerate(heads):
        part = text[m.end():heads[i + 1].start() if i + 1 < len(heads) else len(text)]
        t = country_pages._TALLY.search(part)
        out.append(tuple(int(x.replace(",", "")) for x in t.groups()) if t else None)
    return out


def attach_verdicts(rows, conn=None, uk_path=None):
    """Fill each row's `verdict` (the decisive vote's) and `vote_verdicts`
    (one per vote in the brief, None where there is none). Never inferred:
    a vote with no reading and no automatic verdict, or one this cannot tie
    to a division key, stays None."""
    if not rows:
        return rows
    uk = uk_verdicts(uk_path) if any(r["code"] == UK for r in rows) else {}
    uk_auto = None
    vmap, index = {}, {}
    if conn is not None:
        from src import country_pages
        ccs = sorted({r["cc"] for r in rows if r["code"] != UK})
        try:
            vmap = country_pages.verdicts(conn, ccs) if ccs else {}
        except Exception:                                   # noqa: BLE001
            vmap = {}
    for r in rows:
        r["vote_verdicts"] = [None] * len(r["votes"])
        if r["code"] == UK:
            r["verdict"] = uk.get(r["uk_id"]) if r["uk_id"] else None
            if r["verdict"] is None and r["uk_id"] and conn is not None:
                # No tracker entry: the 5CA stance judge's AUTOMATIC reading
                # of the division's lobbies (23 October 2026: Chris, "Just go
                # for the Mac Mini suggestions").
                if uk_auto is None:
                    uk_auto = uk_automatic_words(conn)
                r["verdict"] = uk_auto.get(str(r["uk_id"]))
            continue
        if not vmap:
            continue
        if r["key"]:
            r["verdict"] = vmap.get((r["cc"], r["key"]))
            continue
        if r["cc"] not in index:
            index[r["cc"]] = _division_index(conn, r["cc"])
        tallies = _vote_tallies(r["text"])
        for i, title in enumerate(r["votes"]):
            k = _match(index[r["cc"]], r["date"], title, tallies[i] if i < len(tallies) else None,
                       r["title"])
            r["vote_verdicts"][i] = vmap.get((r["cc"], k)) if k else None
        r["verdict"] = r["vote_verdicts"][0] if r["vote_verdicts"] else None
    return rows


# ---------------------------------------------------------------- pages

def base_of(code):
    """Where the edition's briefs live on the site: '/' for the UK, '/nl/'."""
    return "/" if code == UK else "/{0}/".format(code)


def country(code):
    if code == UK:
        return "the UK"
    from src import country_site
    return country_site.name_of(code)


def _month(date):
    try:
        d = datetime.date.fromisoformat(date)
    except ValueError:
        return ""
    return "{0} {1}".format(_MONTHS[d.month - 1], d.year)


INDEX_CSS = (
    "<style>.vb-bar{display:flex;flex-wrap:wrap;gap:.6rem 1rem;align-items:center;margin:.8rem 0 1rem;"
    "font-size:.95em}.vb-bar select{font:inherit;padding:.25rem .4rem}"
    ".vb-bar .vb-n{color:#5f6b7a}.vb-mark{display:inline-block;font-size:.78em;font-weight:700;"
    "background:#FFF4D6;color:#7A5200;border:1px solid #F0D58A;border-radius:3px;padding:0 .35rem;"
    "margin-left:.35rem;white-space:nowrap}.vb-v{white-space:nowrap}.vb-none{color:#8a94a3}"
    ".vb-panel{background:#F6F8FB;border:1px solid #DDE3EC;border-radius:6px;padding:.7rem 1rem;"
    "margin:.6rem 0 1.2rem}.vb-panel dl{display:grid;grid-template-columns:max-content 1fr;"
    "gap:.25rem 1rem;margin:0}.vb-panel dt{font-weight:700}.vb-panel dd{margin:0}"
    "@media (max-width:640px){.vb-panel dl{grid-template-columns:1fr}}</style>")

FILTER_JS = """<script>
(function(){
  var rows = [].slice.call(document.querySelectorAll('tr[data-month]'));
  var m = document.getElementById('vb-month'), a = document.getElementById('vb-area'),
      r = document.getElementById('vb-rev'), n = document.getElementById('vb-n');
  function go(){
    var k = 0;
    rows.forEach(function(tr){
      var ok = (!m.value || tr.getAttribute('data-month') === m.value) &&
               (!a.value || (' ' + tr.getAttribute('data-areas') + ' ').indexOf(' ' + a.value + ' ') >= 0) &&
               (!r.checked || tr.getAttribute('data-reviewed') === '1');
      tr.style.display = ok ? '' : 'none';
      if (ok) k++;
    });
    n.textContent = k + ' of ' + rows.length + ' brief' + (rows.length === 1 ? '' : 's');
  }
  [m, a, r].forEach(function(x){ x.addEventListener('change', go); });
  go();
})();
</script>"""

_TOKEN = "@@VOTE-BRIEFS@@"


def index_html(code, rows, labels=None):
    """The edition's Vote briefs page: a short lede, the filters and one row
    per brief, newest first."""
    from src import partner
    e = html.escape
    labels = _labels() if labels is None else labels
    base = base_of(code)
    name = country(code)
    n_rev = sum(1 for r in rows if r["reviewed"])
    md = ["# Vote briefs: {0}".format(name), "",
          "Every recorded vote on our ground that the monitor briefed the same day (or, marked so, after "
          "the weekly review), newest first: {0} brief{1}. Each brief is the record's facts only; the "
          "\"With us\" column is a signed reading where one exists, else an automatic verdict from our "
          "settled positions, always said to be so, and \"none yet\" where neither exists.".format(
              len(rows), "" if len(rows) == 1 else "s"), "", _TOKEN, ""]
    page = partner.to_html("\n".join(md), "Vote briefs - {0}".format(name if code != UK else "UK"))
    months = list(dict.fromkeys(_month(r["date"]) for r in rows if r["date"]))
    areas = sorted({a for r in rows for a in r["areas"]})
    bar = ['<div class="vb-bar"><label>Month <select id="vb-month"><option value="">All months</option>']
    bar += ['<option value="{0}">{0}</option>'.format(e(mo)) for mo in months]
    bar.append('</select></label><label>Area <select id="vb-area"><option value="">All areas</option>')
    bar += ['<option value="{0}">{1}</option>'.format(a, e(labels.get(a, str(a)).capitalize())) for a in areas]
    bar.append('</select></label>')
    bar.append('<label><input type="checkbox" id="vb-rev"{0}> Briefed after the weekly review only ({1})'
               '</label>'.format("" if n_rev else " disabled", n_rev))
    bar.append('<span class="vb-n" id="vb-n">{0} brief{1}</span></div>'.format(len(rows), "" if len(rows) == 1 else "s"))
    table = ['<div class="tablewrap"><table><tr><th>Date</th><th>Vote</th><th>Where</th><th>Outcome</th>'
             '<th>With us</th><th>Areas</th></tr>']
    for r in rows:
        href = "{0}{1}/{2}.html".format(base, FOLDER, r["slug"])
        mark = '<span class="vb-mark" title="{0}">After the weekly review</span>'.format(e(r["reviewed"], quote=True)) \
            if r["reviewed"] else ""
        more = len(r["votes"]) - 1
        table.append(
            '<tr data-month="{0}" data-areas="{1}" data-reviewed="{2}"><td class="vb-v">{3}</td>'
            '<td><a href="{4}">{5}</a>{6}{7}</td><td>{8}</td><td>{9}</td><td>{10}</td><td>{11}</td></tr>'.format(
                e(_month(r["date"]), quote=True), " ".join(str(a) for a in r["areas"]),
                1 if r["reviewed"] else 0, e(r["date"] or "-"), e(href, quote=True), e(_clip(r["title"], 200)),
                ("<br><small>{0}{1}</small>".format(
                    "Vote: " + e(_clip(r["vote"], 160)) if _norm(r["vote"]) != _norm(r["title"]) else "",
                    " (and {0} more vote{1})".format(more, "" if more == 1 else "s") if more > 0 else "")
                 if more > 0 or _norm(r["vote"]) != _norm(r["title"]) else ""),
                mark, e(r["where"] or "-"), e(r["outcome"] or "-"),
                e(r["verdict"]) if r["verdict"] else '<span class="vb-none">none yet</span>',
                e(", ".join(labels.get(a, str(a)) for a in r["areas"])) or "-"))
    table.append("</table></div>")
    block = INDEX_CSS + "".join(bar) + "".join(table) + FILTER_JS
    return page.replace("<p>{0}</p>".format(_TOKEN), block, 1)


def _clip(text, n):
    text = " ".join((text or "").split())
    return text if len(text) <= n else text[:n - 1].rsplit(" ", 1)[0] + "…"


def brief_html(code, r, labels=None):
    """One brief's page: the facts panel, then the brief as written."""
    from src import partner
    e = html.escape
    labels = _labels() if labels is None else labels
    base = base_of(code)
    text = r["text"]
    if r.get("vote_verdicts") and any(r["vote_verdicts"][1:]):
        # A brief of several votes: each vote's verdict under its heading.
        heads = list(_VOTE_HEAD.finditer(text))
        for m, v in reversed(list(zip(heads, r["vote_verdicts"]))):
            if v:
                text = text[:m.end()] + "\n\n*With us (added on the staff site): {0}.*".format(v) + text[m.end():]
    page = partner.to_html(text, "{0} - vote brief, {1}".format(_clip(r["title"], 120), r["date"]))
    facts = [("Date", r["date"] or "-"), ("Vote", r["vote"]), ("Where", r["where"] or "-"),
             ("Outcome", r["outcome"] or "-"),
             ("With us", r["verdict"] or "none yet: no signed reading and no automatic verdict")]
    if r["areas"]:
        facts.append(("Areas", ", ".join(labels.get(a, str(a)) for a in r["areas"])))
    if r["reviewed"]:
        facts.append(("Briefed", r["reviewed"]))
    panel = ('{0}<p><a href="{1}{2}">All {3} vote briefs</a></p><div class="vb-panel"><dl>{4}</dl></div>'.format(
        INDEX_CSS, base, PAGE, e(country(code)),
        "".join("<dt>{0}</dt><dd>{1}</dd>".format(e(k), e(v)) for k, v in facts)))
    # after the title, before the brief's own body
    at = page.find("</h1>")
    return page[:at + 5] + panel + page[at + 5:] if at >= 0 else page.replace("<body>", "<body>" + panel, 1)


def pages(code, conn=None, directory=None, labels=None, uk_path=None):
    """({path relative to the site root: html}, search rows, rows) for one
    edition; nothing when it has no briefs."""
    labels = _labels() if labels is None else labels
    rows = attach_verdicts(briefs(code, directory, labels), conn, uk_path)
    if not rows:
        return {}, [], []
    base = base_of(code).lstrip("/")
    out = {base + PAGE: index_html(code, rows, labels)}
    search = []
    for r in rows:
        rel = "{0}{1}/{2}.html".format(base, FOLDER, r["slug"])
        out[rel] = brief_html(code, r, labels)
        search.append({"k": SEARCH_KIND, "t": _clip(r["title"], 160), "s": " · ".join(
            x for x in (r["date"], r["where"], r["outcome"], "after the weekly review" if r["reviewed"] else None)
            if x), "u": "/" + rel})
    return out, search, rows


def clear(site_dir, code):
    """Remove an earlier build's briefs pages (a brief can be withdrawn)."""
    import shutil
    base = site_dir if code == UK else os.path.join(site_dir, code)
    try:
        os.remove(os.path.join(base, PAGE))
    except OSError:
        pass
    shutil.rmtree(os.path.join(base, FOLDER), ignore_errors=True)


def merge_search(site_dir, rows, base="/"):
    """Put the briefs' rows into an existing search.json (the UK's is written
    by the Monday publish; a deploy adds briefs since), replacing earlier
    brief rows. Nothing when there is no search.json."""
    path = os.path.join(site_dir, "search.json")
    try:
        with open(path, encoding="utf-8") as handle:
            have = json.load(handle)
    except (OSError, ValueError):
        return None
    keep = [r for r in have if r.get("k") != SEARCH_KIND]
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(keep + list(rows), handle, ensure_ascii=False, separators=(",", ":"))
    return path


def write_uk(site_dir, conn=None, directory=None):
    """Write the UK's /vote-briefs.html and /vote-briefs/*.html (wrapped in the
    sidebar) and merge their search rows. Returns the number of briefs."""
    from src import home_page
    clear(site_dir, UK)
    got, search, rows = pages(UK, conn, directory)
    for rel, page in got.items():
        path = os.path.join(site_dir, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(home_page.wrap(page, rel))
    merge_search(site_dir, search)
    return len(rows)
