"""Clips to approve in the content engine, from every parliament the clip lane cuts by name.

Chris, 6 December 2026 (06:55, then "BUILD IT"): suggest videos for the content engine and have them requested
once approved. Each recent speech on our issues, in a chamber whose video the Mini fetches itself, becomes one
suggestion for that country's team: who spoke, where, the line that matched, and the request in words the clip
lane already understands ("clip Ivo Zelić in the Sabor on 1 December, all shapes"), the same words a person would
send James Bot. They are ranked by how strongly the speaker is placed on that issue in the chamber's 5CA sheet
(both sides: allies to amplify, opponents to answer), then by how squarely the speech is on the issue. Approving
one in the engine's desk queues the cut on the Mini (tools/live_clip.py engine_requests), in the country's house
style; the engine never cuts video itself.

A chamber is offered only while the lane can cut it: its reader (`fetcher`, a name in src/file_clips.FETCHERS, or
"describe" for Westminster and the Oireachtas) must exist. So a chamber the clipping thread adds later starts being
suggested on its own, and one it drops stops.

Nothing here fetches anything: it reads the store and data/5ca only.
"""

import csv
import datetime
import glob
import json
import os
import re
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIVE_CA = os.path.join(ROOT, "data", "5ca")
DAYS = 10                    # speeches this recent are suggested
PER_TEAM = 6                 # at most this many suggestions per chamber a run

# The usual speech table (src/ingest/*_speeches): these columns, where the table has them.
COMMON = {"id": "speech_id", "date": "date", "speaker": "speaker", "party": "party", "excerpt": "excerpt",
          "areas": "areas", "tier": "tier", "title_areas": "title_areas", "debate": "debate", "url": "url",
          "role": "role", "chamber": "chamber"}

# One entry a chamber: its table (and how its columns are named, where not COMMON), the chamber's 5CA sheet
# prefix in data/5ca, the words that route the request in the lane, how the engine names the place, the team,
# and the reader that cuts it. `where` narrows the table to that chamber's floor.
ROUTES = {
    "be": {"table": "be_speeches", "sheet": "be-5ca-kamer", "ask": "in the Belgian Chamber",
           "place": "De Kamer", "team": "be", "fetcher": "be_floor"},
    "it": {"table": "it_speeches", "sheet": "it-5ca-camera", "ask": "in the Italian Chamber",
           "place": "Camera dei deputati", "team": "it", "fetcher": "it_floor",
           "where": "coalesce(url, '') NOT LIKE '%senato%'"},
    "hu": {"table": "hu_speeches", "sheet": "hu-5ca-ogy", "ask": "in the Hungarian Parliament",
           "place": "Országgyűlés", "team": "hu", "fetcher": "hu_floor"},
    "mx": {"table": "mx_speeches", "sheet": "mx-5ca-diputados", "ask": "in Mexico's Chamber of Deputies",
           "place": "Cámara de Diputados", "team": "mx", "fetcher": "mx_floor"},
    "pl": {"table": "pl_speeches", "sheet": "pl-5ca-sejm", "ask": "in the Sejm, Poland", "place": "Sejm",
           "team": "pl", "fetcher": "pl_floor"},
    "ca": {"table": "ca_speeches", "sheet": "ca-5ca-commons", "ask": "in the House of Commons of Canada",
           "place": "House of Commons", "team": "ca", "fetcher": "ca_floor",
           "cols": {"debate": "subject", "role": None, "tier": None, "title_areas": None, "url": None},
           "where": "coalesce(chamber, 'commons') = 'commons' AND coalesce(forum, 'floor') <> 'committee'"},
    "ca-sen": {"table": "ca_speeches", "sheet": "ca-5ca-senate", "ask": "in the Senate of Canada",
               "place": "Senate of Canada", "team": "ca", "fetcher": "ca_floor",
               "cols": {"debate": "subject", "role": None, "tier": None, "title_areas": None, "url": None},
               "where": "chamber = 'senate' AND coalesce(forum, 'floor') <> 'committee'"},
    "us": {"table": "us_record_speeches", "sheet": "us-5ca-house", "ask": "in the U.S. House",
           "place": "U.S. House", "team": "us", "fetcher": "us_floor",
           "cols": {"id": "speech_key", "speaker": "name", "debate": "title", "role": None, "title_areas": None,
                    "chamber": None},
           # the House floor only: Extensions of Remarks are printed, never spoken, and tributes aren't our ground
           "where": "chamber = 'house' AND section = 'house' AND coalesce(sub_class, '') NOT IN "
                    "('HONORING', 'RECOGNIZING', 'CELEBRATING', 'TRIBUTE')"},
    "ie": {"table": "ie_speeches", "sheet": "ie-5ca-dail", "ask": "in the Dáil", "place": "Dáil Éireann",
           "team": "ie", "fetcher": "describe",
           "cols": {"id": "speech_key", "debate": "section_title", "title_areas": None},
           "where": "chamber = 'dail'"},
    "ie-sen": {"table": "ie_speeches", "sheet": "ie-5ca-seanad", "ask": "in the Seanad", "place": "Seanad Éireann",
               "team": "ie", "fetcher": "describe",
               "cols": {"id": "speech_key", "debate": "section_title", "title_areas": None},
               "where": "chamber = 'seanad'"},
    # Holyrood: the Official Report's contributions (sp_events), chamber only (committees have " -- " headings)
    "sct": {"table": "sp_events", "sheet": "sp-5ca", "ask": "in the Scottish Parliament", "place": "Holyrood",
            "team": "uk", "fetcher": "sct_floor",
            "sql": "SELECT e.key, e.dated, m.name, m.party, e.excerpt, e.areas, NULL, NULL, "
                   "e.heading, NULL, NULL, NULL FROM sp_events e JOIN sp_members m ON m.person_id = e.person_id "
                   "WHERE e.dated >= ? AND e.heading NOT LIKE '% -- %' ORDER BY e.dated DESC"},
    # Chambers whose readers the clipping work is adding: offered as soon as the reader exists.
    "hr": {"table": "hr_speeches", "sheet": "hr-5ca-sabor", "ask": "in the Sabor, Croatia", "place": "Hrvatski sabor",
           "team": "hr", "fetcher": "hr_floor", "days": 7},
    "sk": {"table": "sk_speeches", "sheet": "sk-5ca-nrsr", "ask": "in the Slovak National Council",
           "place": "Národná rada", "team": "sk", "fetcher": "sk_floor"},
    "de": {"table": "de_speeches", "sheet": "de-5ca-bundestag", "ask": "in the Bundestag", "place": "Bundestag",
           "team": "de", "fetcher": "de_floor", "cols": {"title_areas": None, "chamber": None, "debate": None}},
    "nl": {"table": "nl_speeches", "sheet": "nl-5ca-tk", "ask": "in the Tweede Kamer", "place": "Tweede Kamer",
           "team": "nl", "fetcher": "nl_floor"},
    "fr": {"table": "fr_speeches", "sheet": "fr-5ca-an", "ask": "in the Assemblée nationale, France",
           "place": "Assemblée nationale", "team": "fr", "fetcher": "fr_floor",
           "where": "coalesce(url, '') NOT LIKE '%senat%'"},
    "pt": {"table": "pt_speeches", "sheet": "pt-5ca-ar", "ask": "in the Assembleia da República, Portugal",
           "place": "Assembleia da República", "team": "es", "fetcher": "pt_floor"},
    "br": {"table": "br_speeches", "sheet": "br-5ca-camara", "ask": "in the Câmara dos Deputados, Brazil",
           "place": "Câmara dos Deputados", "team": "br", "fetcher": "br_floor"},
    "at": {"table": "at_speeches", "sheet": "at-5ca-nr", "ask": "in the Nationalrat, Austria", "place": "Nationalrat",
           "team": "at", "fetcher": "at_floor"},
    "ch": {"table": "ch_speeches", "sheet": "ch-5ca-nr", "ask": "in the Nationalrat, Switzerland",
           "place": "Nationalrat", "team": "ch", "fetcher": "ch_floor"},
}

FIELDS = ("id", "date", "speaker", "party", "excerpt", "areas", "tier", "title_areas", "debate", "url", "role",
          "chamber")
TIER_POINTS = {1: 2, 2: 1}
csv.field_size_limit(16 * 1024 * 1024)      # a sheet's Comments cell carries the member's whole record


def fold(text):
    t = unicodedata.normalize("NFKD", text or "")
    return "".join(c for c in t if not unicodedata.combining(c)).lower()


NOT_NAMES = {"jr", "sr", "ii", "iii", "iv", "dr", "mr", "mrs", "ms", "hon"}


def name_key(name):
    """'Zelić, Ivo (HDZ) [AUTOMATIC]', 'Ivo Zelić', 'IVO ZELIĆ' -> the same key (order and case free); a 5CA
    sheet's seat after ' - ' ('Ken O'Flynn (Independent Ireland) - Cork North-Central'), titles, suffixes and
    initials are left out."""
    bare = re.sub(r"\(.*?\)|\[.*?\]", " ", name or "")
    bare = re.split(r"\s[-\u2013]\s", bare)[0]
    return " ".join(sorted(w for w in re.findall(r"[a-z]+", fold(bare)) if len(w) > 1 and w not in NOT_NAMES))


def display_name(speaker):
    """The name as the lane and our posts use it: 'Zelić, Ivo' -> 'Ivo Zelić'; 'DEVIS DORI' -> 'Devis Dori';
    'Adam Chambers (Simcoe North, CPC)' -> 'Adam Chambers'."""
    s = re.sub(r"\s*\(.*?\)\s*", " ", speaker or "").strip()
    if "," in s:
        last, first = [p.strip() for p in s.split(",", 1)]
        s = "%s, %s" % (last, first) if fold(first).rstrip(".") in NOT_NAMES else "%s %s" % (first, last)
    if s.isupper():
        s = " ".join(w.capitalize() for w in s.split())
    return " ".join(s.split())


def _stems(text):
    return {w[:5] for w in re.findall(r"[a-z]+", fold(text)) if len(w) > 3}


def placements(sheet, folder=None):
    """{name key: {area slug: -2..2}} from a chamber's 5CA sheets (data/5ca/<sheet>-<area>.csv)."""
    out = {}
    for path in sorted(glob.glob(os.path.join(folder or FIVE_CA, "%s-*.csv" % sheet))):
        slug = os.path.basename(path)[len(sheet) + 1:-4]
        with open(path, encoding="utf-8", newline="") as fh:
            for row in csv.DictReader(fh):
                value = next((v for col, v in (("++", 2), ("+", 1), ("0", 0), ("-", -1), ("--", -2))
                              if (row.get(col) or "").strip()), None)
                if value is not None and row.get("Decision-Maker"):
                    out.setdefault(name_key(row["Decision-Maker"]), {})[slug] = value
    return out


def placement(placed, speaker, areas, area_names):
    """(value, area name) of the speaker on the speech's own issue; (None, '') when not placed on it."""
    mine = placed.get(name_key(speaker)) or {}
    for n in areas:
        want = _stems(area_names.get(n, ""))
        for slug, v in mine.items():
            if want and want & _stems(slug.replace("-", " ")):
                return v, area_names.get(n, "")
    return None, ""


def available(fetchers=None):
    """The readers the clip lane has now: src/file_clips.FETCHERS, and 'describe' (Westminster, Oireachtas)."""
    if fetchers is None:
        from src import file_clips as fc
        fetchers = fc.FETCHERS
    return set(fetchers) | {"describe"}


def _rows(conn, route, since):
    if route.get("sql"):
        rows = conn.execute(route["sql"], (since,)).fetchall()
        return [dict(zip(FIELDS, r)) for r in rows]
    t = route["table"]
    have = {r[1] for r in conn.execute("PRAGMA table_info(%s)" % t)}
    if not have:
        return []
    names = dict(COMMON, **(route.get("cols") or {}))
    sel = ["%s" % names[f] if names.get(f) and names[f] in have else "NULL" for f in FIELDS]
    where = "%s >= ?" % names["date"] + (" AND (%s)" % route["where"] if route.get("where") else "")
    rows = conn.execute("SELECT %s FROM %s WHERE %s ORDER BY %s DESC" % (", ".join(sel), t, where, names["date"]),
                        (since,)).fetchall()
    return [dict(zip(FIELDS, r)) for r in rows]


def _areas(value):
    try:
        return [int(a) for a in json.loads(value or "[]")]
    except (ValueError, TypeError):
        return []


def ask_text(who, route, day):
    return "clip %s %s on %d %s %d, all shapes" % (who, route["ask"], day.day, day.strftime("%B"), day.year)


def suggestions(conn, today=None, folder=None, routes=None, area_names=None, fetchers=None, log=None):
    """[suggestion] for the engine (collector/clip-queue.js suggest), strongest first per chamber, allies and
    opponents interleaved, one speech a member a day."""
    if area_names is None:
        from src.digest import AREA_NAMES as area_names
    today = today or datetime.date.today()
    can = available(fetchers)
    out = []
    for key, route in sorted((routes or ROUTES).items()):
        if route.get("fetcher") not in can:
            continue
        since = (today - datetime.timedelta(days=route.get("days") or DAYS)).isoformat()
        try:
            rows = _rows(conn, route, since)
            placed = placements(route["sheet"], folder)
        except Exception as exc:            # noqa: BLE001 - a table this store lacks: nothing from it
            if log:
                log("  clip suggestions %s: %s" % (key, exc))
            continue
        ranked = []
        for d in rows:
            if d.get("role") and str(d["role"]).lower() not in ("member", ""):
                continue                    # ministers and chairs speak for the government or the chair
            areas = _areas(d.get("areas"))
            value, issue = placement(placed, d.get("speaker") or "", areas, area_names)
            if not value:
                continue                    # both sides, but only members placed for or against on this issue
            if d.get("tier") not in (None, 1) and abs(value) < 2:
                continue                    # a passing mention only from a champion or a firm opponent
            who = display_name(d["speaker"])
            try:
                day = datetime.date.fromisoformat(str(d["date"])[:10])
            except ValueError:
                continue
            title_on = bool(_areas(d.get("title_areas")))
            score = 3 * abs(value) + TIER_POINTS.get(d.get("tier") or 2, 0) + (1 if title_on else 0)
            quote = re.sub(r"^\.\.\.|\.\.\.$", "", " ".join((d.get("excerpt") or "").split())).strip()
            sid = re.sub(r"[^a-z0-9-]+", "-", ("%s-%s" % (key, d["id"])).lower()).strip("-")[:100]
            ranked.append({
                "id": sid, "team": route["team"], "country": key.split("-")[0],
                "ask": ask_text(who, route, day), "who": who, "party": d.get("party") or "",
                "place": route["place"], "dated": day.isoformat(), "title": d.get("debate") or "",
                "quote": quote[:600], "side": "ally" if value > 0 else "opponent", "issue": issue, "score": score,
                "why": "%s, placed %s%d on %s in our 5CA" % (who, "+" if value > 0 else "", value, issue),
            })
        seen, mine = set(), []
        for s in sorted(ranked, key=lambda s: (-s["score"], s["dated"]), reverse=False):
            if (s["who"], s["dated"]) not in seen:
                seen.add((s["who"], s["dated"]))
                mine.append(s)
        allies = [s for s in mine if s["side"] == "ally"]
        foes = [s for s in mine if s["side"] == "opponent"]
        both = [s for pair in zip(allies, foes) for s in pair] + allies[len(foes):] + foes[len(allies):]
        out.extend(both[:PER_TEAM])
    return out


def said_where(suggestion):
    """'clip X in the Sejm, Poland on 2 December 2026' -> 'the Sejm' (the place as a sentence names it)."""
    m = re.search(r"\bin (.+?) on \d{1,2} [A-Z][a-z]+", suggestion.get("ask") or "")
    if not m:
        return suggestion.get("place") or ""
    return re.sub(r",\s*[A-Z][\w ]+$", "", m.group(1))


def draft_text(clip, suggestion):
    """The draft post a delivered clip goes on (the engine's Review): Facebook's longer text and X's one post,
    from the cut's own words. No hashtags, no donation asks, no dashes; opponents 'claim'."""
    from src import livewatch as lw
    side = suggestion.get("side") if suggestion.get("side") in ("ally", "opponent") else "open"
    member = clip.get("member") or {}
    who = lw.who_of(member) if member.get("name") else (suggestion.get("who") or "")
    link = clip.get("link") or suggestion.get("url") or ""
    # The record's own line on the issue first (the official text, the reason it was suggested), not the
    # cut's opening words heard by machine: the Sejm demo of 6 December 2026 quoted a jab at a heckler instead.
    words = suggestion.get("quote") or clip.get("quote") or clip.get("passage") or ""
    where = said_where(suggestion)
    head = "%s%s in %s" % (who or "A member", " claimed" if side == "opponent" else "", where) if where else who
    quote = " ".join(words.split())
    if len(quote) > 600:
        quote = quote[:600].rsplit(" ", 1)[0].rstrip(",;:") + "..."
    title = suggestion.get("title") or ""
    if title.startswith("(") or len(title) > 120:
        title = ""                          # "(agenda point not printed)", or a bill's whole long title
    lines = ["%s%s:" % (head, ", " + title if title else ""), "", "“%s”" % quote]
    if link:
        lines += ["", "Watch: %s" % link]
    credit = clip.get("post_credit") or ""
    if credit:
        lines += ["", credit]
    facebook = re.sub(r"\s*[—–]\s*", ", ", "\n".join(lines))
    x = lw.x_text(who, words, link, side=side) if link else ""
    place = suggestion.get("place") or where
    return {"title": "%s, %s" % (suggestion.get("who") or who, place) if place else (suggestion.get("who") or who),
            "facebook": facebook, "x": x, "link": link, "credit": credit, "found": clip.get("found") or "",
            "warning": clip.get("warning") or ""}
