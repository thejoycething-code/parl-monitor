"""Clips to approve in the content engine, from every parliament the clip lane can cut by name.

Chris, 6 December 2026 (06:55, then "BUILD IT"): suggest videos for the content engine and have them requested
once approved. Each recent speech on our issues, in a chamber whose sittings the Mini fetches itself, becomes one
suggestion for that country's team: who spoke, where, the line that matched, and the request in words the clip
lane already understands ("clip Ivo Zelić in the Sabor on 1 December"). They are ranked by how strongly the
speaker is placed on that issue in the country's 5CA sheet (both sides: allies to amplify, opponents to answer),
then by how squarely the speech is on the issue. Approving one in the desk queues the cut on the Mini
(tools/live_clip.py engine_requests), in the country's house style; the engine never cuts video itself.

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
PER_TEAM = 6                 # at most this many new suggestions per country a run

# cc -> table, the chamber's 5CA sheet prefix, the words the lane routes by, how the engine names it, team.
# Only chambers src/file_clips.fetched cuts by name, with a team in the engine.
ROUTES = {
    "hr": {"table": "hr_speeches", "sheet": "hr-5ca-sabor", "ask": "in the Sabor", "place": "Hrvatski sabor",
           "team": "hr", "days": 7},            # transcripts are heard for the last week only (src/hr_sabor.py)
    "sk": {"table": "sk_speeches", "sheet": "sk-5ca-nrsr", "ask": "in the Slovak National Council",
           "place": "Národná rada", "team": "sk"},
    "mx": {"table": "mx_speeches", "sheet": "mx-5ca-diputados", "ask": "in Mexico's Chamber of Deputies",
           "place": "Cámara de Diputados", "team": "mx"},
    "it": {"table": "it_speeches", "sheet": "it-5ca-camera", "ask": "in the Camera dei deputati",
           "place": "Camera dei deputati", "team": "it", "not_url": "senato"},
    "be": {"table": "be_speeches", "sheet": "be-5ca-kamer", "ask": "in the Belgian Chamber",
           "place": "De Kamer", "team": "be"},
    "de": {"table": "de_speeches", "sheet": "de-5ca-bundestag", "ask": "in the Bundestag",
           "place": "Bundestag", "team": "de"},
    "ca": {"table": "ca_speeches", "sheet": "ca-5ca-commons", "ask": "in the House of Commons of Canada",
           "place": "House of Commons", "team": "ca", "chamber": "commons"},
}

TIER_POINTS = {1: 2, 2: 1}


def fold(text):
    t = unicodedata.normalize("NFKD", text or "")
    return "".join(c for c in t if not unicodedata.combining(c)).lower()


def name_key(name):
    """'Zelić, Ivo (HDZ) [AUTOMATIC]', 'Ivo Zelić', 'IVO ZELIĆ' -> the same key (order and case free)."""
    bare = re.sub(r"\(.*?\)|\[.*?\]", " ", name or "")
    return " ".join(sorted(re.findall(r"[a-z]+", fold(bare))))


def display_name(speaker):
    """The name as the lane and our posts use it: 'Zelić, Ivo' -> 'Ivo Zelić'; 'DEVIS DORI' -> 'Devis Dori';
    'Adam Chambers (Simcoe North, CPC)' -> 'Adam Chambers'."""
    s = re.sub(r"\s*\(.*?\)\s*", " ", speaker or "").strip()
    if "," in s:
        last, first = [p.strip() for p in s.split(",", 1)]
        s = "%s %s" % (first, last)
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
    """(value, area name) of the speaker on the speech's issue; else their strongest placement; (None, '')."""
    mine = placed.get(name_key(speaker)) or {}
    if not mine:
        return None, ""
    for n in areas:
        want = _stems(area_names.get(n, ""))
        for slug, v in mine.items():
            if want and want & _stems(slug.replace("-", " ")):
                return v, area_names.get(n, "")
    slug, v = max(mine.items(), key=lambda kv: abs(kv[1]))
    return v, slug.replace("-", " ").capitalize()


def _rows(conn, cc, route, since):
    t = route["table"]
    cols = {r[1] for r in conn.execute("PRAGMA table_info(%s)" % t)}
    if not cols:
        return []
    want = ["speech_id", "date", "speaker", "party", "excerpt", "areas"]
    extra = [c for c in ("role", "tier", "title_areas", "url", "chamber", "debate", "subject") if c in cols]
    rows = conn.execute("SELECT %s FROM %s WHERE date >= ? ORDER BY date DESC" % (", ".join(want + extra), t),
                        (since,)).fetchall()
    out = []
    for r in rows:
        d = dict(zip(want + extra, r))
        if d.get("role") and d["role"] not in ("member", ""):
            continue                        # ministers and chairs speak for the government, not themselves
        if route.get("chamber") and route["chamber"] not in fold(d.get("chamber") or ""):
            continue
        if route.get("not_url") and route["not_url"] in (d.get("url") or ""):
            continue
        out.append(d)
    return out


def suggestions(conn, today=None, folder=None, routes=None, area_names=None):
    """[suggestion] for the engine (collector/clip-queue.js suggest), the strongest first per team, both
    sides interleaved, one per speech."""
    from src.digest import AREA_NAMES
    area_names = area_names or AREA_NAMES
    today = today or datetime.date.today()
    out = []
    for cc, route in sorted((routes or ROUTES).items()):
        since = (today - datetime.timedelta(days=route.get("days") or DAYS)).isoformat()
        try:
            rows = _rows(conn, cc, route, since)
        except Exception:                   # noqa: BLE001 - a table this store lacks: no suggestions from it
            continue
        placed = placements(route["sheet"], folder)
        ranked = []
        for d in rows:
            try:
                areas = [int(a) for a in json.loads(d.get("areas") or "[]")]
            except (ValueError, TypeError):
                areas = []
            value, issue = placement(placed, d["speaker"], areas, area_names)
            if value is None or value == 0 or not areas:
                continue                    # both sides, but only members we have placed on the issue
            who = display_name(d["speaker"])
            day = datetime.date.fromisoformat(d["date"][:10])
            title_on = bool(json.loads(d.get("title_areas") or "[]")) if d.get("title_areas") else False
            score = 3 * abs(value) + TIER_POINTS.get(d.get("tier") or 2, 0) + (1 if title_on else 0)
            quote = re.sub(r"^\.\.\.|\.\.\.$", "", " ".join((d.get("excerpt") or "").split())).strip()
            ranked.append({
                "id": "%s-%s" % (cc, re.sub(r"[^a-z0-9-]", "-", str(d["speech_id"]).lower()))[:100],
                "team": route["team"], "country": cc,
                "ask": "clip %s %s on %d %s" % (who, route["ask"], day.day, day.strftime("%B")),
                "who": who, "party": d.get("party") or "", "place": route["place"], "dated": day.isoformat(),
                "title": d.get("debate") or d.get("subject") or "", "quote": quote[:600],
                "side": "ally" if value > 0 else "opponent", "issue": issue or area_names.get(areas[0], ""),
                "score": score,
                "why": "%s, placed %s%d on %s in our 5CA" % (who, "+" if value > 0 else "", value, issue),
            })
        seen, mine = set(), []
        for s in sorted(ranked, key=lambda s: (-s["score"], s["dated"]), reverse=False):
            key = (s["who"], s["dated"])          # one speech a member a day
            if key not in seen:
                seen.add(key)
                mine.append(s)
        allies = [s for s in mine if s["side"] == "ally"]
        foes = [s for s in mine if s["side"] == "opponent"]
        both = [s for pair in zip(allies, foes) for s in pair] + allies[len(foes):] + foes[len(allies):]
        out.extend(both[:PER_TEAM])
    return out
