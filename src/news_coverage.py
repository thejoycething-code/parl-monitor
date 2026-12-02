"""News coverage of the bills we track: who wrote about each bill, and when.

Christopher, 2 December 2026: "build 3 but better". Idea 3 was to borrow
clstr.news's event clusters. Its terms forbid storing or mirroring its data,
the free tier holds 7 days and every call needs a key, so this builds the
same signal from sources we own instead:

  1. The Breakfast Briefing's archived sweeps (breakfast-briefing/archive/
     <YYYYMMDD>/sweep.json.gz): every candidate story from the ~190 outlets
     CitizenGO actually reads, kept daily since 18 August 2026. History we
     own, curated to our issues, no key, no terms.
  2. Optionally GDELT's DOC API (keyless) for reach beyond those outlets:
     how many outlets, countries and languages wrote about the bill in the
     last 30 days. Fetched through src/http.py, archived to data/raw first.

What makes it better than a cluster feed is the join: coverage is keyed on
the bill's ID (never its title, handoff section 11) and read against the
bill's own movement on the board. The campaign signals are:

  - MOVING IN SILENCE: a live bill with a stage due in the next 14 days, or
    moved in the last 14, that none of our outlets has written about in 14
    days. Nobody is telling the public; a campaign can be first.
  - BREAKING THROUGH: more outlets wrote about it in the last 7 days than in
    any earlier 7-day window we hold.
  - ONE-DAY STORY: coverage that ran on a single day and never came back.

Matching is strict, because a wrong link is worse than none: an article
counts only when its headline or summary carries one of the bill's aliases
as a whole phrase. Aliases come from the board title (with "Bill", "[HL]"
and the bracketed sub-title stripped, never shorter than two words) plus the
hand-kept ALIASES below. An alias shared by two live bills is dropped: the
two "Terminally Ill Adults (End of Life) Bill"s are the reason IDs exist.

Read-only on the store.

    python3 tools/news_coverage.py [--briefing PATH] [--gdelt] [--out site/coverage.html]
"""

import datetime
import glob
import gzip
import json
import os
import re
import sqlite3
import urllib.parse
from collections import Counter, defaultdict

SILENCE_DAYS = 14
# Feeds in the briefing's sweep that are Parliament or Government publishing
# about itself, not coverage: a bill appearing in Parliament's own bills feed
# is not the press noticing it.
NOT_PRESS = {"bills from current parliamentary session"}
GDELT_PACE = "api.gdeltproject.org=6"     # GDELT answers 429 to faster callers
BREAK_WINDOW = 7
GDELT_URL = "https://api.gdeltproject.org/api/v2/doc/doc"

# Names the press uses that the formal title does not. Keyed on bill ID. Only
# names that can mean this bill alone: "assisted dying bill" also names the
# Holyrood, Jersey and Isle of Man bills, so it is not one.
ALIASES = {
    4157: ["Leadbeater bill"],
}

BRIEFING_CANDIDATES = (
    os.environ.get("BREAKFAST_BRIEFING", ""),
    os.path.expanduser("~/Downloads/breakfast-briefing"),   # the Mac Mini's copy
    os.path.expanduser("~/Projects/breakfast-briefing"),
)


def briefing_root(explicit=None):
    for path in ((explicit,) if explicit else BRIEFING_CANDIDATES):
        if path and os.path.isdir(os.path.join(path, "archive")):
            return path
    return None


# --- aliases ------------------------------------------------------------------

_STRIP = re.compile(r"\s*\[HL\]|\s*\(No\.\s*\d+\)|\s+Bill\b", re.I)


def title_aliases(title):
    """'Terminally Ill Adults (End of Life) Bill [HL]' -> the full title and the
    distinctive part before the bracket ('Terminally Ill Adults').

    The title without "Bill" is NOT an alias on its own: "Immigration and
    Asylum" is a policy area, not a bill, and matched a German asylum story
    on 2 December 2026. Only a bracketed title yields a short form, and only
    one of three words or more."""
    full = re.sub(r"\s*\[HL\]", "", title or "").strip()
    out = {full} if full else set()
    t = _STRIP.sub("", title or "").strip()
    if "(" in t:
        head = t.split("(")[0].strip()
        if len(head.split()) >= 3:
            out.add(head)
    return {a for a in out if len(a.split()) >= 2}


# A short title ("Health Bill") is a phrase other countries use too. Its
# match needs one of these nearby, so an American health bill does not count.
CONTEXT = re.compile(r"\b(MPs?|peers|Commons|Lords|Westminster|Parliament|Starmer|minister|"
                     r"Government|second reading|third reading|report stage|committee stage|"
                     r"Royal Assent|amendment)\b", re.I)


def weak(alias):
    return len(alias.split()) <= 3


def bill_aliases(bills):
    """{bill_id: [alias, ...]} with any alias claimed by two bills removed."""
    owners = defaultdict(set)
    for bid, title in bills.items():
        for a in title_aliases(title) | set(ALIASES.get(bid, ())):
            owners[a.lower()].add(bid)
    out = defaultdict(list)
    for alias, ids in owners.items():
        if len(ids) == 1:
            out[next(iter(ids))].append(alias)
    return {bid: sorted(v, key=len, reverse=True) for bid, v in out.items()}


def _pattern(aliases):
    return re.compile(r"(?<![\w-])(%s)(?![\w-])" % "|".join(
        re.escape(a).replace(r"\ ", r"\s+") for a in aliases), re.I)


# --- sources ------------------------------------------------------------------

def load_sweeps(root, since=None):
    """Every archived sweep item, deduplicated on URL: [{headline, url, outlet,
    published, summary, day}]."""
    seen, out = set(), []
    for path in sorted(glob.glob(os.path.join(root, "archive", "*", "sweep.json.gz"))):
        day = os.path.basename(os.path.dirname(path))
        if since and day < since.strftime("%Y%m%d"):
            continue
        with gzip.open(path, "rt", encoding="utf-8") as fh:
            data = json.load(fh)
        for it in data.get("items", []):
            url = it.get("url") or ""
            if not url or url in seen:
                continue
            seen.add(url)
            if (it.get("outlet") or it.get("feed") or "").strip().lower() in NOT_PRESS:
                continue
            out.append({"headline": it.get("headline") or "", "url": url,
                        "outlet": it.get("outlet") or it.get("feed") or "",
                        "published": (it.get("published") or "")[:10] or
                        "%s-%s-%s" % (day[:4], day[4:6], day[6:]),
                        "summary": it.get("summary") or "", "source": "briefing"})
    return out


def gdelt_query(aliases):
    """Full titles only ("... Bill"), UK outlets only: GDELT searches the whole
    text in 65 languages, so anything looser drifts into other countries'
    policy stories."""
    phrases = ['"%s"' % a for a in aliases if a.lower().endswith(" bill")][:5]
    if not phrases:
        return ""
    body = "(%s)" % " OR ".join(phrases) if len(phrases) > 1 else phrases[0]
    return body + " sourcecountry:UK"


def gdelt_articles(client, bill_id, aliases, days=30):
    """GDELT DOC artlist for one bill. Raises src.http.FetchError on failure:
    the caller records the gap, never a silent zero."""
    q = gdelt_query(aliases)
    if not q:
        return []
    url = GDELT_URL + "?" + urllib.parse.urlencode({
        "query": q, "mode": "artlist", "format": "json", "maxrecords": 250,
        "timespan": "%dd" % days, "sort": "datedesc"})
    data = client.get_json(url, "gdelt", "bill-%s" % bill_id)
    out = []
    for a in (data or {}).get("articles", []):
        seen = a.get("seendate") or ""
        out.append({"headline": a.get("title") or "", "url": a.get("url") or "",
                    "outlet": a.get("domain") or "",
                    "published": "%s-%s-%s" % (seen[:4], seen[4:6], seen[6:8]),
                    "summary": "", "country": a.get("sourcecountry") or "",
                    "language": a.get("language") or "", "source": "gdelt",
                    "bill_id": bill_id})
    return out


# --- matching and signals -------------------------------------------------------

def match(articles, aliases):
    """{bill_id: [article, ...]} on whole-phrase alias matches. A GDELT article
    was fetched for one bill (its full-text phrase search already matched), so
    it is assigned to that bill directly."""
    pats = {bid: _pattern(a) for bid, a in aliases.items() if a}
    out = defaultdict(list)
    for art in articles:
        if art.get("bill_id") is not None:
            out[art["bill_id"]].append(dict(art, matched="gdelt"))
            continue
        text = "%s\n%s" % (art["headline"], art["summary"])
        for bid, pat in pats.items():
            m = pat.search(text)
            if m and (not weak(m.group(1)) or CONTEXT.search(text)):
                out[bid].append(dict(art, matched=m.group(1)))
    return out


def _d(s):
    try:
        return datetime.date.fromisoformat(s[:10])
    except (TypeError, ValueError):
        return None


def archive_through(articles):
    """The newest day any source covers: the silence signal is only true up to here."""
    days = [d for d in (_d(a["published"]) for a in articles) if d]
    return max(days) if days else None


def summarise(bill, arts, today, fresh=True, gapped=False):
    """Coverage numbers and signals for one board bill."""
    days = sorted({d for d in (_d(a["published"]) for a in arts) if d})
    outlets = {a["outlet"] for a in arts if a["outlet"]}
    recent = [a for a in arts if (_d(a["published"]) or datetime.date.min)
              > today - datetime.timedelta(days=SILENCE_DAYS)]
    week = defaultdict(set)                    # 7-day window index -> outlets
    for a in arts:
        d = _d(a["published"])
        if d and d <= today:
            week[(today - d).days // BREAK_WINDOW].add(a["outlet"])
    signals = []
    nxt = _d(bill.get("next_key_date") or "")
    moved = _d(bill.get("last_update") or "")
    due_soon = nxt and today <= nxt <= today + datetime.timedelta(days=SILENCE_DAYS)
    moved_lately = moved and moved >= today - datetime.timedelta(days=SILENCE_DAYS)
    if fresh and bill.get("status") == "live" and (due_soon or moved_lately) and not recent:
        # A source that failed for this bill makes silence unproven: say so instead.
        signals.append("silence unconfirmed (a source failed)" if gapped else "moving in silence")
    if week.get(0) and len(week[0]) > max((len(v) for k, v in week.items() if k), default=0):
        signals.append("breaking through")
    if len(days) == 1:
        signals.append("one-day story")
    return {"bill_id": bill["bill_id"], "title": bill["title"], "stage": bill.get("stage"),
            "next_key_date": bill.get("next_key_date"), "articles": len(arts),
            "outlets": len(outlets), "days_covered": len(days),
            "first": days[0].isoformat() if days else None,
            "last": days[-1].isoformat() if days else None,
            "last_14d": len(recent), "outlets_7d": len(week.get(0, ())),
            "countries": sorted({a.get("country") for a in arts if a.get("country")}),
            "languages": sorted({a.get("language") for a in arts if a.get("language")}),
            "top_outlets": [o for o, _ in Counter(a["outlet"] for a in arts).most_common(5)],
            "latest": sorted(arts, key=lambda a: a["published"], reverse=True)[:3],
            "signals": signals}


def board_bills(conn, include_closed_days=60, today=None):
    today = today or datetime.date.today()
    cut = (today - datetime.timedelta(days=include_closed_days)).isoformat()
    rows = conn.execute(
        "SELECT bill_id, title, stage, next_key_date, status, last_update FROM bills_board "
        "WHERE status = 'live' OR COALESCE(last_update, '') >= ?", (cut,)).fetchall()
    keys = ("bill_id", "title", "stage", "next_key_date", "status", "last_update")
    return [dict(zip(keys, r)) for r in rows]


def run(conn, articles, today=None, gaps=()):
    today = today or datetime.date.today()
    bills = board_bills(conn, today=today)
    aliases = bill_aliases({b["bill_id"]: b["title"] for b in bills})
    hits = match(articles, aliases)
    through = archive_through(articles)
    # Silence is only evidence when the sweeps reach (nearly) today: a stale copy
    # of the archive would make every bill look unreported.
    fresh = bool(through and through >= today - datetime.timedelta(days=3))
    rows = [summarise(b, hits.get(b["bill_id"], []), today, fresh, b["bill_id"] in set(gaps))
            for b in bills]
    rows.sort(key=lambda r: (-len(r["signals"]), -r["outlets"], r["title"]))
    return {"generated": today.isoformat(), "articles_read": len(articles),
            "archive_through": through.isoformat() if through else None, "fresh": fresh,
            "bills": rows, "aliases": aliases, "gaps": sorted(set(gaps))}


def to_markdown(result):
    out = ["# News coverage of the bills we track", "",
           "Read %d stories from the Breakfast Briefing's archived sweeps%s. A story "
           "counts for a bill only when its headline or summary names the bill. "
           "Generated %s." % (result["articles_read"],
                              " and GDELT" if any(r["countries"] for r in result["bills"]) else "",
                              result["generated"]), ""]
    if not result.get("fresh"):
        out += ["> The sweeps read here end on %s, so silence is not measured: a bill "
                "with no recent stories may simply be newer than the archive." % (
                    result.get("archive_through") or "no date"), ""]
    flagged = [r for r in result["bills"] if r["signals"]]
    if flagged:
        out += ["## Signals", ""]
        for r in flagged:
            out.append("- **%s** (%s): %s. %d stories from %d outlets; last covered %s; "
                       "next key date %s." % (r["title"], r["stage"] or "stage unknown",
                                               ", ".join(r["signals"]), r["articles"],
                                               r["outlets"], r["last"] or "never",
                                               r["next_key_date"] or "TBA"))
        out.append("")
    out += ["## Every bill", "", "| Bill | Stories | Outlets | Days covered | Last covered | "
            "Last 14 days | Top outlets |", "|---|---|---|---|---|---|---|"]
    for r in result["bills"]:
        out.append("| [%s](https://bills.parliament.uk/bills/%s) | %d | %d | %d | %s | %d | %s |"
                   % (r["title"], r["bill_id"], r["articles"], r["outlets"], r["days_covered"],
                      r["last"] or "never", r["last_14d"], ", ".join(r["top_outlets"][:3])))
    out.append("")
    return "\n".join(out)


def connect_ro(path):
    return sqlite3.connect("file:%s?mode=ro" % path, uri=True)
