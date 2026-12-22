"""Every division on the vote tracker has its voters in the ledger. Always.

Why this exists. The 5CA placements and the stance scorer read a division's voters
FROM THE LEDGER (mp_events WHERE kind='vote'). The only two paths that put voters
into the ledger are the title-based division sweeps -- and a division the sweep
cannot see, because its title reads "Health Bill: Report Stage: New Clause 142" and
names no issue, never arrives. So a division could be signed off on the tracker and
contribute NOTHING to any member's placement. The first run (2026-09-10) found 13 of
23 signed-off divisions in that state. The review doc had promised "the next Score
stance run ledgers the voters"; nothing did.

Be precise about what was and was not broken. The tracker PAGE renders voters from
the raw archive payloads (make_vote_tracker's docstring: "from the archive, not a
refetch"), so the eleven older divisions always displayed correctly there; a diff of
the regenerated page showed them unchanged. The ledger -- and so every 5CA sheet --
was where they were missing. A brand-new division needs the fetch for both, because
until it runs there is no payload in data/raw for the page to render either.

The rule now: config/vote_tracker.yaml is the list of divisions we care about, and
the ledger follows it. Before the tracker builds, any tracker division with no
ledger rows has its breakdown fetched and its voters recorded under the issue's
area. Idempotent -- record_votes upserts on (member, kind, ref) -- and it never
touches a division that already has rows, so a sweep-found division is left alone.
"""

import os

from src import intel
from src.ingest import divisions as dv

LEDGER_KIND = "vote"
CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                      "config", "vote_tracker.yaml")


def load_config(path=CONFIG):
    """config/vote_tracker.yaml: the divisions we care about, their issues and
    meaning lines. Moved here from tools/make_vote_tracker.py when the MP vote
    tracker page was removed (23 October 2026: Chris, "Remove the partner vote
    trackers"); the ledger, the debate watch and Westminster's page on the
    shared template (src/uk_vote_pages.py) still read it."""
    import yaml
    with open(path, encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def prefix_for(house):
    """Ledger ref prefix: div:c (Commons Votes API), div:l (Lords), div:h
    (Commons before 9 March 2016, from Hansard, in Hansard's own id space --
    src/ingest/hansard_divisions.py). "hansard" is the key a tracker entry
    with `source: hansard` resolves to (division_key)."""
    key = (house or "").strip().lower()
    return {"lords": "l", "hansard": "h"}.get(key, "c")


def division_key(d):
    """The house key for a tracker entry: "hansard" for a pre-2016 Commons
    division sourced from Hansard, else its house (default commons)."""
    if str(d.get("source") or "").strip().lower() == "hansard":
        return "hansard"
    return (d.get("house") or "commons").lower()


def ledger_count(conn, division_id, house=None):
    """How many voter rows the ledger holds for this division, either lobby."""
    ref = "div:%s%s:%%" % (prefix_for(house), division_id)
    return conn.execute("SELECT count(*) FROM mp_events WHERE kind=? AND ref LIKE ?",
                        (LEDGER_KIND, ref)).fetchone()[0]


def issue_areas(cfg):
    """issue id -> [area] from the tracker config."""
    return {i["id"]: [i["area"]] if i.get("area") is not None else []
            for i in (cfg.get("issues") or []) if i.get("id")}


def division_ref(d):
    """The ledger ref base of a tracker entry: div:c2338, div:l981, div:h1144."""
    return "div:%s%s" % (prefix_for(division_key(d)), d["id"])


def not_areas(cfg):
    """{ref base: {area, ...}} for tracker divisions taken OFF an area.

    `not_areas: [N]` on a division entry: the vote stays on every member's record,
    with its sign-off, but is no evidence on area N -- no 5CA placement, party line
    or issue record there. The title sweep stamps areas by the bill's name (the
    Children's Wellbeing and Schools Bill is area 6 whatever the clause), so the
    entry's issue area alone cannot say this. First use: Chris, 22 November 2026,
    on the children's social media votes: "an online safety vote, not parental
    rights", and CitizenGO UK has no agreed online safety position yet, so they sit
    on no topic rather than being moved to another.
    """
    out = {}
    for d in cfg.get("divisions") or []:
        drop = {int(a) for a in (d.get("not_areas") or [])}
        if d.get("id") and drop:
            out.setdefault(division_ref(d), set()).update(drop)
    return out


def missing_divisions(conn, cfg):
    """[(division_id, house, areas, issue)] on the tracker with no voters in the ledger.
    A division's `not_areas` are left out of the areas it is ledgered under."""
    areas = issue_areas(cfg)
    off = not_areas(cfg)
    out = []
    for d in cfg.get("divisions") or []:
        if not d.get("id"):
            continue
        house = division_key(d)
        if ledger_count(conn, d["id"], house) == 0:
            drop = off.get(division_ref(d), set())
            got = [a for a in areas.get(d.get("issue"), []) if a not in drop]
            out.append((int(d["id"]), house, got, d.get("issue")))
    return out


def apply_not_areas(conn, cfg, log=print):
    """Take each division's `not_areas` off its ledger rows (both lobbies, a
    recorded abstention and the absences). Returns the number of rows changed.

    Runs every Monday before the 5CA sheets build (tools/ledger_tracker_divisions.py),
    because any re-capture of the division (a sweep or backfill upserts the row's
    areas from the bill's title) would put the area back. Idempotent; it only ever
    removes the named areas, and a row left on no area gets NULL, as record_event
    writes it.
    """
    import json
    n = 0
    for base, drop in sorted(not_areas(cfg).items()):
        rows = conn.execute("SELECT rowid, areas FROM mp_events WHERE ref LIKE ?",
                            (base + ":%",)).fetchall()
        changed = 0
        for rowid, areas in rows:
            try:
                have = [int(a) for a in json.loads(areas or "[]")]
            except (TypeError, ValueError):
                continue
            keep = sorted(a for a in have if a not in drop)
            if keep == sorted(have):
                continue
            conn.execute("UPDATE mp_events SET areas = ? WHERE rowid = ?",
                         (json.dumps(keep) if keep else None, rowid))
            changed += 1
        if changed:
            log("  %s: area(s) %s taken off %d ledger row(s) (not_areas)"
                % (base, ", ".join(str(a) for a in sorted(drop)), changed))
        n += changed
    conn.commit()
    return n


def ensure(conn, client, cfg, log=print, dry_run=False):
    """Ledger the voters of every tracker division that has none. Returns a report list."""
    report = []
    hansard_ext = {int(d["id"]): str(d.get("hansard_ext") or "")
                   for d in cfg.get("divisions") or []
                   if d.get("id") and division_key(d) == "hansard"}
    for division_id, house, areas, issue in missing_divisions(conn, cfg):
        prefix = prefix_for(house)
        if dry_run:
            log("  would ledger %s division %s (%s, areas %s)" % (house, division_id, issue, areas))
            report.append((division_id, house, issue, None))
            continue
        try:
            if prefix == "h":
                from src.ingest import hansard_divisions as hd
                ext = hansard_ext.get(division_id)
                if not ext:
                    raise ValueError("a `source: hansard` entry needs its hansard_ext "
                                     "(the review queue gives it)")
                payload = hd.fetch(client, ext)
                ctx = hd.context(client, payload.get("DebateSectionExtId"), ext)
                division, voters = hd.parse(payload, ctx.get("question"),
                                           ctx.get("proposed"), ctx.get("mover"))
            elif prefix == "l":
                division, voters = dv.fetch_lords_breakdown(client, division_id)
            else:
                division, voters = dv.fetch_commons_breakdown(client, division_id)
        except Exception as exc:                                # noqa: BLE001
            log("  [gap] division %s (%s): breakdown unavailable: %s" % (division_id, house, exc))
            report.append((division_id, house, issue, "gap: %s" % exc))
            continue
        division.house = "Lords" if prefix == "l" else "Commons"
        n = intel.record_votes(conn, division, voters, prefix, areas)
        log("  ledgered %s division %s (%s): %d voters under areas %s"
            % (house, division_id, issue, n, areas))
        if prefix == "c":
            raw_dir = getattr(client, "archive_dir", None) or getattr(client, "raw_dir", None) or "data/raw"
            archive_same_day_divisions(client, division.date.isoformat(), exclude_id=division_id, log=log)
            present = present_that_day(raw_dir, division.date.isoformat(), exclude_id=division_id)
            record_absences(conn, division_id, division.date.isoformat(), " ".join((division.title or "").split()), areas, present,
                            log=log, voted=voted_in(raw_dir, division_id))
        report.append((division_id, house, issue, n))
    if not report:
        log("  every tracker division already has its voters in the ledger")
    return report


SIGNED_MODEL = "tracker:signed"
# `our_side: unscored` on a signed-off division: a vote we follow but never
# score (Chris, 28 October 2026, on the school phone votes: "we are interested
# but we won't score the vote"). Both lobbies are held at 0 under the sign-off,
# so no model verdict can score them either.
UNSCORED = "unscored"
# `our_side: none` on a signed-off division: recorded with no side ("Neutralised",
# Christopher, 7 August and 29 September 2026). Held at 0 like UNSCORED. Before
# 22 December 2026 it was skipped, so the model's own +2/-2 stood: h1495 (Ann
# Coffey's review clause, 2015) read as a vote to BAN sex-selective abortion.
NO_SIDE = "none"
ABSENT_MODEL = "rule:absent"


def present_that_day(raw_dir, date, exclude_id=None):
    """Member ids who voted in ANY Commons division archived for `date`, other than
    `exclude_id`: presence proven by the record. Empty when the day holds no other
    division (then nothing can be said, and nothing is)."""
    import glob
    import gzip
    import json
    import os
    present = set()
    for path in glob.glob(os.path.join(raw_dir, "*", "division_cdetail-*.json.gz")):
        try:
            with gzip.open(path, "rb") as fh:
                d = json.loads(fh.read().decode("utf-8"))
        except Exception:                                   # noqa: BLE001
            continue
        if (d.get("Date") or "")[:10] != date or d.get("DivisionId") == exclude_id:
            continue
        for k in ("Ayes", "Noes", "AyeTellers", "NoTellers"):
            present.update(m.get("MemberId") for m in d.get(k) or [] if m.get("MemberId"))
    return present


def archive_same_day_divisions(client, date, exclude_id=None, log=print):
    """Fetch (and so archive, under the tracker's own file naming) every other Commons
    division of `date`, so presence can be read from the record. The Votes API's list
    endpoint is the only way to learn the day's ids; when it is down (it was, on
    11-12 Sept 2026) this returns 0 and presence is read from whatever the archive
    already holds."""
    from src.ingest import divisions as dv
    try:
        rows = client.get_json("https://commonsvotes-api.parliament.uk/data/divisions.json?queryParameters.startDate=%s&queryParameters.endDate=%s" % (date, date),
                               "division", "list-%s" % date)
    except Exception as exc:                                    # noqa: BLE001
        log("  [gap] the day's division list is unavailable (%s); presence read from the archive only" % str(exc)[:80])
        return 0
    n = 0
    for d in rows or []:
        did = d.get("DivisionId")
        if not did or did == exclude_id:
            continue
        try:
            dv.fetch_commons_breakdown(client, did)
            n += 1
        except Exception as exc:                                # noqa: BLE001
            log("  [gap] division %s: %s" % (did, str(exc)[:80]))
    return n


def voted_in(raw_dir, division_id):
    """Member ids in either lobby OR telling, from the archived payload. Tellers are
    not ledgered as votes (a teller's lobby is the side they count for, not a vote),
    so reading mp_events alone marked all four tellers of 11 September absent."""
    import glob
    import gzip
    import json
    import os
    for path in glob.glob(os.path.join(raw_dir, "*", "division_cdetail-%d.json.gz" % division_id)):
        try:
            with gzip.open(path, "rb") as fh:
                d = json.loads(fh.read().decode("utf-8"))
        except Exception:                                   # noqa: BLE001
            continue
        return {m.get("MemberId") for k in ("Ayes", "Noes", "AyeTellers", "NoTellers") for m in d.get(k) or [] if m.get("MemberId")}
    return None


def record_absences(conn, division_id, date, title, areas, present, log=print, voted=None):
    """One 'div:cN:absent' event per sitting MP who was present that day and voted in
    neither lobby of this division; stance 0 by rule. Returns the count.

    Christopher, 12 Sept 2026: "watch absence, not just votes" -- 45 supporters of
    the Bill stayed away on 11 September against 17 opponents, on a margin of 16.
    The closure division an hour earlier proves 48 of the day's members present.
    The comment on the 5CA then distinguishes a member who stayed away from one who
    was ill or abroad, which the bare roll never could.
    """
    from src import intel
    if not present:
        return 0
    if voted is None:
        voted = {r[0] for r in conn.execute("SELECT member_id FROM mp_events WHERE ref IN (?,?,?)",
                                            ("div:c%d:aye" % division_id, "div:c%d:no" % division_id, "div:c%d:both" % division_id))}
    sitting = {r[0] for r in conn.execute("SELECT id FROM members WHERE current_mp = 1")}
    ref = "div:c%d:absent" % division_id
    n = 0
    for mid in sorted(present & sitting - voted):
        intel.record_event(conn, mid, date, "vote", ref,
                           "Did not vote, though present that day: %s" % title, areas=areas, commit=False)
        n += 1
    conn.execute("CREATE TABLE IF NOT EXISTS stance (ref TEXT PRIMARY KEY, stance INTEGER, why TEXT, model TEXT, scored_at TEXT)")
    conn.execute("INSERT OR IGNORE INTO stance (ref, stance, why, model, scored_at) VALUES (?, 0, ?, ?, date('now'))",
                 (ref, "Present that day but voted in neither lobby.", ABSENT_MODEL))
    conn.commit()
    if n:
        log("  absences: %d sitting member(s) present on %s did not vote in division %d" % (n, date, division_id))
    return n


def apply_signed_stances(conn, cfg, log=print):
    """A signed-off division's two lobby refs take their stance from the tracker,
    never from a model: +2 for our side, -2 for the other, in the meaning lines'
    own words. Returns the number of stance rows written or corrected.

    Why: the nine June 2025 report-stage divisions on the assisted suicide Bill
    were signed off with our side named, and the model scored all eighteen lobby
    refs 0 ("direction unclear"). The 5CA therefore read every supporter who had
    backed our safeguards as a plain supporter, and the five who moved to No on
    11 September 2026 sat at -- in the August plan (found 12 Sept 2026). A human
    sign-off outranks the model; an existing model row is overwritten, and a row
    already written here is left alone.
    """
    conn.execute("CREATE TABLE IF NOT EXISTS stance (ref TEXT PRIMARY KEY, stance INTEGER, why TEXT, model TEXT, scored_at TEXT)")
    n = 0
    for d in cfg.get("divisions") or []:
        side = str(d.get("our_side") or "").lower()
        if not d.get("signed_off") or side not in ("aye", "no", UNSCORED, NO_SIDE) or not d.get("id"):
            continue
        held = side in (UNSCORED, NO_SIDE)
        prefix = prefix_for(division_key(d))
        for lobby in ("aye", "no"):
            ref = "div:%s%s:%s" % (prefix, d["id"], lobby)
            score = 0 if held else (2 if lobby == side else -2)
            why = (d.get("meaning_aye") if lobby == "aye" else d.get("meaning_no")) or ""
            why = " ".join(str(why).split())
            if side == UNSCORED:
                why = "not scored, by sign-off: " + why
            elif side == NO_SIDE:
                why = "no side, by sign-off: " + why
            have = conn.execute("SELECT stance, model FROM stance WHERE ref=?", (ref,)).fetchone()
            if have and have[1] == SIGNED_MODEL and have[0] == score:
                continue
            conn.execute("INSERT OR REPLACE INTO stance (ref, stance, why, model, scored_at) VALUES (?,?,?,?,date('now'))",
                         (ref, score, "Tracker sign-off (%s side %s): %s" % (d.get("issue"), side, why)[:400], SIGNED_MODEL))
            n += 1
            if have and have[1] != SIGNED_MODEL and have[0] != score:
                log("  stance corrected %s: model said %+d, tracker says %+d" % (ref, have[0] or 0, score))
    conn.commit()
    return n
