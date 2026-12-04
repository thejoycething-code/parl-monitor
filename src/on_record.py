"""On the record: what a member SAID on an issue set against how they VOTED.

    from src import on_record
    found = on_record.contradictions(conn)          # {member_id: [record, ...]}

Chris, 22 November 2026 ("Do A and B"). src/livedebate.py names a WOBBLE or
SLIP only for today's debate against the member's last vote. This does the
same comparison across the whole record: every scored word on our ground (a
speech, a written question, an EDM tabled or signed, and the posts in
member_posts: tools/member_posts.py, tools/bluesky_posts.py) is paired with
the member's nearest scored vote on the same issue within WINDOW_DAYS, and a
pair whose directions disagree is a contradiction:

    said_with_voted_against   the words read with us, the vote went against us
    said_against_voted_with   the words read against us, the vote went with us

DIRECTION, NOT ACTIVITY. Only stance-scored evidence counts (the stance table;
member_posts.stance for posts), and a 0 (neutral or unclear) never pairs: a
contradiction needs two readings that point opposite ways. These readings are
drafts while the scoring is reworked, the same caveat the profiles carry, so
a record is a lead to check, never a published charge.

Posts never feed the 5CA. They live in member_posts, not mp_events, so a
placement is built from the parliamentary record alone, as before.

Read-only on the store. No fetch, no AI call.
"""

from __future__ import annotations

import datetime
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

WINDOW_DAYS = 365
PER_MEMBER = 5

# Shown wherever these records are (22 November 2026, Chris: "Free, partial").
COVERAGE_NOTE = ("Posts on X and Facebook are found through web archives and members' own websites and read "
                 "one at a time, so many are missed; Facebook's are the opening of the post, dated when archived.")

KINDS = {"said_with_voted_against": "Said with us, voted against",
         "said_against_voted_with": "Said against us, voted with us"}
WORD_LABELS = {"debate": "Speech", "pq": "Written question", "edm": "EDM tabled",
               "edm-signed": "EDM signed", "post": "Post"}


def _areas(raw):
    try:
        return [int(a) for a in json.loads(raw or "[]")]
    except (TypeError, ValueError):
        return []


def _date(text):
    try:
        return datetime.date.fromisoformat((text or "")[:10])
    except ValueError:
        return None


def _has(conn, table):
    return bool(conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


def evidence(conn, member_ids=None, posts_path=None):
    """(words, votes): {(member_id, area): [(date, stance, item dict)]}, nonzero stances only."""
    words, votes = {}, {}
    where, args = "", []
    if member_ids:
        ids = sorted({int(m) for m in member_ids})
        where = " AND e.member_id IN ({0})".format(",".join("?" * len(ids)))
        args = ids
    rows = conn.execute(
        "SELECT e.member_id, e.date, e.kind, e.ref, e.areas, e.line, s.stance FROM mp_events e "
        "JOIN stance s ON s.ref = e.ref WHERE s.stance IS NOT NULL AND s.stance != 0" + where, args).fetchall()
    for mid, day, kind, ref, areas, line, st in rows:
        d = _date(day)
        if d is None:
            continue
        item = {"date": d.isoformat(), "kind": kind, "ref": ref, "line": line or "", "stance": st}
        bucket = votes if kind == "vote" else words
        for a in _areas(areas):
            bucket.setdefault((mid, a), []).append((d, st, item))
    # Posts added by hand (tools/member_posts.py): the committed file, read
    # here so a campaigner's addition needs no store write.
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "member_posts", os.path.join(ROOT, "tools", "member_posts.py"))
        mp = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mp)
        hand = mp.load(posts_path or mp.PATH)
    except Exception:                                       # noqa: BLE001
        hand = []
    for p in hand:
        st = {"with": 2, "against": -2}.get(p.get("reading"))
        d = _date(str(p.get("posted") or ""))
        mid = p.get("member_id")
        if not st or d is None or mid is None or (args and int(mid) not in args):
            continue
        t = " ".join((p.get("text") or "").split())
        item = {"date": d.isoformat(), "kind": "post", "platform": p.get("platform"), "ref": p.get("url"),
                "line": t if len(t) <= 200 else t[:199].rsplit(" ", 1)[0] + "...", "stance": st}
        for a in p.get("areas") or []:
            words.setdefault((int(mid), int(a)), []).append((d, st, item))
    if _has(conn, "member_posts"):
        rows = conn.execute(
            "SELECT member_id, posted, platform, url, areas, text, stance FROM member_posts "
            "WHERE stance IS NOT NULL AND stance != 0 AND member_id IS NOT NULL" +
            (" AND member_id IN ({0})".format(",".join("?" * len(args))) if args else ""), args).fetchall()
        for mid, day, platform, url, areas, text, st in rows:
            d = _date(day)
            if d is None:
                continue
            t = " ".join((text or "").split())
            item = {"date": d.isoformat(), "kind": "post", "platform": platform, "ref": url,
                    "line": t if len(t) <= 200 else t[:199].rsplit(" ", 1)[0] + "...", "stance": st}
            for a in _areas(areas):
                words.setdefault((mid, a), []).append((d, st, item))
    return words, votes


_STOP = {"spoke", "voted", "question", "written", "department", "about", "which", "their", "there", "would",
         "should", "these", "those", "second", "third", "reading", "amendment", "clause", "motion", "debate",
         "house", "lords", "commons", "member", "members", "bill", "be", "now", "read", "time", "that"}


def subject_words(line):
    import re
    return {w for w in re.findall(r"[a-z]{5,}", (line or "").lower()) if w not in _STOP}


def same_subject(word_line, vote_line):
    """Two lines share a subject when they share at least two significant
    words (a bill's title, the issue named in a question). The first build
    paired a 2013 blasphemy speech with a lobbying bill vote because both sat
    in area 7: same area is not the same question."""
    return len(subject_words(word_line) & subject_words(vote_line)) >= 2


STRONG_GAP_DAYS = 90


def pair(word_list, vote_list, window=WINDOW_DAYS):
    """[record] for every word whose nearest vote on the SAME SUBJECT (within
    the window, the later one on a tie) points the other way. Without a shared
    subject, only two strong readings (+/-2 both) within STRONG_GAP_DAYS pair."""
    out = []
    for wd, ws, witem in word_list:
        near = None
        for vd, vs, vitem in vote_list:
            gap = abs((vd - wd).days)
            if gap > window:
                continue
            if not same_subject(witem["line"], vitem["line"]) and not (
                    abs(ws) == 2 and abs(vs) == 2 and gap <= STRONG_GAP_DAYS):
                continue
            if near is None or gap < near[0] or (gap == near[0] and vd > near[1]):
                near = (gap, vd, vs, vitem)
        if near is None or (ws > 0) == (near[2] > 0):
            continue
        out.append({"kind": "said_with_voted_against" if ws > 0 else "said_against_voted_with",
                    "word": witem, "vote": near[3], "days_apart": near[0]})
    return out


def contradictions(conn, member_ids=None, per_member=PER_MEMBER, area_names=None, posts_path=None):
    """{member_id: [record]}, newest first, at most per_member each. A record:
    {area, area_name, kind, label, word, vote, days_apart}."""
    from src import stance
    skip = set(getattr(stance, "HIDDEN_AREAS", ())) | set(getattr(stance, "NO_POSITION_AREAS", ()))
    words, votes = evidence(conn, member_ids, posts_path)
    checks = checked(conn)
    found = {}
    for (mid, area), wl in words.items():
        if area in skip:          # migration: collated, never campaigned
            continue
        vl = votes.get((mid, area))
        if not vl:
            continue
        for r in pair(wl, vl):
            verdict = checks.get((r["word"]["ref"], r["vote"]["ref"]))
            if verdict == "not":         # a second reading found no contradiction
                continue
            r.update(area=area, area_name=(area_names or {}).get(area, str(area)), label=KINDS[r["kind"]],
                     checked=verdict == "real")
            found.setdefault(mid, []).append(r)
    for mid, recs in found.items():
        recs.sort(key=lambda r: max(r["word"]["date"], r["vote"]["date"]), reverse=True)
        seen, kept = set(), []
        for r in recs:               # one record per vote: the vote is the fact that matters
            k = (r["area"], r["vote"]["ref"])
            if k in seen:
                continue
            seen.add(k)
            kept.append(r)
        found[mid] = kept[:per_member]
    return found


def checked(conn):
    """{(word ref, vote ref): 'real' | 'not'} from tools/on_record_check.py's second readings."""
    if not _has(conn, "on_record_checks"):
        return {}
    return {(w, v): verdict for w, v, verdict in conn.execute(
        "SELECT word_ref, vote_ref, verdict FROM on_record_checks")}


def ads_summary(conn, member_id, cc="uk"):
    """A member's own paid political ads (tools/mp_ads.py), for a profile:
    {'ads': n, 'ours': n, 'since': date, 'latest': [(started, body, url)]} or None.
    `member_id` is the profile's key; outside the UK give `cc` (4 December 2026)."""
    if not _has(conn, "mp_ads"):
        return None
    if cc == "uk":
        rows = conn.execute("SELECT started, body, snapshot_url, areas FROM mp_ads WHERE member_id = ? "
                            "ORDER BY started DESC", (member_id,)).fetchall()
    else:
        try:
            rows = conn.execute("SELECT started, body, snapshot_url, areas FROM mp_ads WHERE cc = ? AND "
                                "member_key = ? ORDER BY started DESC", (cc, str(member_id))).fetchall()
        except Exception:                                   # noqa: BLE001 (a store before 4 December 2026)
            return None
    if not rows:
        return None
    ours = [r[:3] for r in rows if _areas(r[3])]
    return {"ads": len(rows), "ours": len(ours), "since": rows[-1][0], "latest": ours[:3]}


def ad_lines(summary):
    if not summary:
        return []
    out = ["- {0} paid political ad(s) on Facebook and Instagram since {1}, {2} on our issues.".format(
        summary["ads"], summary["since"], summary["ours"])]
    for started, body, url in summary["latest"]:
        t = " ".join((body or "").split())
        out.append("- {0}: \"{1}\" ({2})".format(started, t if len(t) <= 200 else t[:199].rsplit(" ", 1)[0] + "...",
                                                url))
    return out


def word_label(item):
    if item["kind"] == "post":
        return "Post on {0}".format(item.get("platform") or "social media")
    return WORD_LABELS.get(item["kind"], item["kind"])


def lines(records):
    """Plain lines for a profile (Markdown), no em dashes."""
    out = []
    for r in records:
        w, v = r["word"], r["vote"]
        out.append("- **{0}** on {1}: {2}, {3}: \"{4}\" ({5}). Then the vote, {6}: {7} ({8}).{9}".format(
            r["label"], r["area_name"], word_label(w), w["date"], w["line"], w["ref"],
            v["date"], v["line"], v["ref"], " Checked on a second reading." if r.get("checked") else ""))
    return out
