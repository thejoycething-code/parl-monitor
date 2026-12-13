"""A chamber's speeches from its own broadcast captions, where its written record can't be read.

13 December 2026 (Chris: "look for routes that don't require a go ahead"). Two chambers whose written record we
can't reach post every sitting whole on their own YouTube channels (src/es_youtube.CHANNELS), with captions:

  * Yukon (`ca-yt`): yukonassembly.ca answers its Cloudflare challenge whenever the Mac Mini's address is not the
    one the Assembly allowlisted; "Yukon Legislative Assembly Coverage of Proceedings - November 25, 2026", the
    Speaker calling members by riding ("Member for Kluane. >>").
  * Portugal (`pt`): the Diário's full text answers a browser check (docs/api-notes.md, 8 December 2026); the
    open data's Intervencoes file gives each speech's speaker and a summary only. "2026 12 10 - Reunião Plenária",
    the President naming the member ("dou a palavra ao senhor deputado André Ventura do Chega. Faça favor").

For each sitting day with no written record stored, the day's captions are fetched once and every roster member's
turns found with the same finder the clip lane uses (es_youtube.turns_riding / turns_en with the chamber's
marker); each turn's words are classified with the country's list. They go to their own table, caption_record,
PROVISIONAL: never written into the speeches tables, so the written record, once read, is never merged with them
and nothing is deleted when it arrives. A turn names a member only when the finder placed them; never guessed.
Hungary has its own reader (src/hu_captions.py) for its own formulas and its announced vote totals.
"""

from __future__ import annotations

import json

SCHEMA = (
    """CREATE TABLE IF NOT EXISTS caption_record (
        cc           TEXT NOT NULL,      -- the channel key in src/es_youtube.CHANNELS ('ca-yt', 'pt')
        video        TEXT NOT NULL,
        seq          INTEGER NOT NULL,   -- order within the video
        date         TEXT,
        kind         TEXT,               -- 'speech'
        at_s         REAL,
        end_s        REAL,
        member_key   TEXT,               -- the roster's key (prov_members.member_key, pt_members.cad_id)
        speaker      TEXT,
        text         TEXT,
        areas        TEXT,
        matched_terms TEXT,
        tier         INTEGER,
        excerpt      TEXT,
        first_seen   TEXT,
        PRIMARY KEY (cc, video, seq)
    )""",
    "CREATE INDEX IF NOT EXISTS caption_record_day ON caption_record (cc, date)",
)

MIN_WORDS = 40                  # shorter turns are a point of order, a thank-you or a misplaced call


def ensure_schema(conn):
    for stmt in SCHEMA:
        conn.execute(stmt)
    conn.commit()


def roster(conn, cc):
    """[(member_key, name, riding)] of the chamber's sitting members."""
    if cc == "ca-yt":
        sql = ("SELECT member_key, name, riding FROM prov_members WHERE prov = 'yt' AND COALESCE(sitting, 1) = 1 "
               "AND riding IS NOT NULL")
    elif cc == "pt":
        sql = ("SELECT cad_id, name, NULL FROM pt_members WHERE legislature = (SELECT MAX(legislature) FROM "
               "pt_members) AND COALESCE(situation, '') NOT LIKE 'Renunc%'")
    else:
        raise ValueError("no roster for %s" % cc)
    try:
        return [(str(k), n, r) for k, n, r in conn.execute(sql) if n]
    except Exception:                                       # noqa: BLE001  (a store without that table)
        return []


def written_days(conn, cc, since):
    """Days whose written record (full text) is stored: not read from captions."""
    sql = {"ca-yt": "SELECT DISTINCT date FROM prov_speeches WHERE prov = 'yt' AND date >= ?",
           "pt": "SELECT DISTINCT date FROM pt_speeches WHERE speech_id NOT LIKE 'int:%' AND date >= ?"}.get(cc)
    if sql is None:
        return set()
    try:
        return {r[0] for r in conn.execute(sql, (since,)) if r[0]}
    except Exception:                                       # noqa: BLE001
        return set()


def member_turns(cc, words, members):
    """[(at, end, member_key, name)] in time order; a stretch two members' searches both claim goes to neither."""
    from src import es_youtube as yt
    ridings = [r for _k, _n, r in members if r]
    got = []
    for key, name, riding in members:
        if cc in yt.RIDING_CHANNELS:
            spans = yt.turns_riding(words, riding, ridings) if riding else []
        elif cc in yt.MARKERS:
            spans = yt.turns_en(words, name, marker=yt.MARKERS[cc])
        else:
            spans = yt.turns(words, name, after=yt.name_after(cc))
        got += [(a, b, key, name) for a, b in spans]
    got.sort()
    out = []
    for i, t in enumerate(got):
        clash = any(o is not t and o[0] == t[0] and o[2] != t[2] for o in got)
        if not clash and not (out and out[-1][0] == t[0]):
            out.append(t)
    return out


def text_between(words, at, end):
    return " ".join(w for t, w in words if at <= t < end and w != ">>").strip()


def store(conn, cc, video, day, turns, words, classify, today):
    """One video's turns -> caption_record; returns (stored, on our ground)."""
    n = ours = 0
    for at, end, key, name in turns:
        text = text_between(words, at, end)
        if len(text.split()) < MIN_WORDS:
            continue
        m = classify(text)
        hit = bool(m and m.areas)
        ours += hit
        conn.execute(
            "INSERT OR REPLACE INTO caption_record (cc, video, seq, date, kind, at_s, end_s, member_key, speaker, text,"
            " areas, matched_terms, tier, excerpt, first_seen) VALUES (?,?,?,?,'speech',?,?,?,?,?,?,?,?,?,"
            " COALESCE((SELECT first_seen FROM caption_record WHERE cc=? AND video=? AND seq=?), ?))",
            (cc, video, n, day, at, end, key, name, text,
             json.dumps(sorted(m.areas)) if hit else None, json.dumps(list(m.terms)) if hit else None,
             m.tier if hit else None, m.excerpt if hit else None, cc, video, n, today))
        n += 1
    conn.commit()
    return n, ours


def edition_items(conn, cc, since, until):
    """One item per sitting day: the caption speeches on our ground, for days the written record does not cover.
    [] for a country with none (or no table)."""
    from src import country_edition as ce
    try:
        rows = ce.rows(conn, "SELECT * FROM caption_record WHERE cc = ? AND areas IS NOT NULL AND "
                             + ce.window_sql("date") + " ORDER BY date, video, seq", (cc, since, until))
    except Exception:                                       # noqa: BLE001
        return []
    written = written_days(conn, cc, since)
    days = {}
    for r in rows:
        if r["date"] not in written:
            days.setdefault(r["date"], []).append(r)
    out = []
    for day, rs in sorted(days.items()):
        areas = sorted({a for r in rs for a in ce.areas_of(r["areas"])})
        lines = ["{0}: \u201c{1}\u201d".format(r["speaker"] or "A member", ce.clip(ce.clean(r["excerpt"] or ""), 220))
                 for r in rs[:8]]
        if len(rs) > 8:
            lines.append("And {0} more on our ground, in the store.".format(len(rs) - 8))
        lines.append("Provisional: heard on the sitting's broadcast captions; the written record could not be "
                     "read. Wording follows from the official record.")
        tiers = [r["tier"] for r in rs if r["tier"]]
        first = rs[0]
        out.append(ce.item(cc, "speech", "captions-" + day, day, "Speeches at the sitting of " + day, areas,
                           min(tiers) if tiers else None, False, lines=lines,
                           url="https://www.youtube.com/watch?v={0}&t={1}s".format(first["video"],
                                                                                 int(first["at_s"] or 0)),
                           takeaway="{0} speech{1} on our ground at the sitting, from its broadcast".format(
                               len(rs), "" if len(rs) == 1 else "es")))
    return out
