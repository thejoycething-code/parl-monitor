"""The live Commons vote forecast: each upcoming division in config/vote_forecast.yaml,
forecast member by member, ranked by where CitizenGO's supporters can move it, and
scored after the vote (Chris, 27 November 2026: "Build in all of these").

    from src import vote_forecast_live as vfl
    out = vfl.build(conn, today, ledger)       # {"targets": [...], "candidates": [...], "ledger": {...}}

THE MODEL is src/vote_forecast.py's, fed every signed division in
config/vote_tracker.yaml, the same code the backtest scores
(docs/vote-forecast-backtest.md). A free vote uses the member's record with no
line; a whipped vote needs the parties' stated positions (`lines` in the
target), and without them falls back to the member's record alone, which the
backtest found much weaker on whipped votes, and the page says so.

LEVERAGE. A member's chance of voting with us, p, is least settled at 0.5:
4p(1-p) runs from 0 (certain either way) to 1 (a coin toss). Times their chance
of voting at all and the marketable supporters in their seat
(data/seat-supporters.csv, projected), it ranks the members an email push could
most plausibly move. It is a ranking,
not a prediction of what a push would do.

THE LEDGER (data/vote-forecast-ledger.json, committed by the deploy job with
data/) keeps each target's forecast, refreshed on every build until its
expected day and never on or after it, so what is scored is always a forecast
made before the vote. When the division is in the store (the target's
`division`, or a division on or after `expected` whose title contains
`match`), the last forecast is scored against it and frozen.

Staff only, like the rest of the site. Read-only on the store; no AI call.
"""

from __future__ import annotations

import datetime
import math
import os

import yaml

from src import vote_forecast as vf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(ROOT, "config", "vote_forecast.yaml")
TRACKER = os.path.join(ROOT, "config", "vote_tracker.yaml")
OVERRIDES = os.path.join(ROOT, "config", "stance_overrides.yaml")
LEDGER = os.path.join(ROOT, "data", "vote-forecast-ledger.json")
SIDES = {"aye": vf.AYE, "no": vf.NO}
TOP = 25
NO_SEAT = ("Sinn Féin", "Speaker")          # abstentionist, or in the Chair: never in a lobby
# How far a forecast margin (with us less against) has missed in the backtest, on
# the assisted suicide free votes, turnout forecast too (27 November 2026): 12 and
# 33 votes on the two landmark divisions (2071, 2428), 23 to 89 on amendments.
# Members do not decide independently, so the chance we win adds this spread.
MARGIN_SD = {"landmark": 30.0, "amendment": 55.0}


def party_key(party):
    """The member list's party as the votes name it ('Labour (Co-op)' votes as Labour)."""
    p = (party or "").strip()
    return "Labour" if p == "Labour (Co-op)" else p


def _yaml(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return yaml.safe_load(fh) or {}
    except OSError:
        return {}


def targets(cfg=None):
    """[target dict] from config/vote_forecast.yaml, each with our_side as AYE/NO and
    lines as {party: AYE/NO}; an entry without a key, title or our side is left out."""
    out = []
    for t in (cfg if cfg is not None else _yaml(CONFIG)).get("targets") or []:
        side = SIDES.get(str(t.get("our_side", "")).lower())
        if not (t.get("key") and t.get("title") and side and t.get("issue")):
            continue
        lines = {party_key(p): SIDES[str(v).lower()] for p, v in (t.get("lines") or {}).items()
                 if str(v).lower() in SIDES}
        exp = t.get("expected")
        out.append(dict(t, our_side=side, lines=lines,
                        expected=exp.isoformat() if hasattr(exp, "isoformat") else (str(exp) if exp else None)))
    return out


def roll(conn):
    """{member id: {"name", "party", "seat"}} for the sitting MPs."""
    return {r[0]: {"name": r[1], "party": party_key(r[2]), "seat": r[3] or ""}
            for r in conn.execute("SELECT id, name, party, seat FROM members WHERE current_mp = 1")}


def supporters(path=None):
    """{normalised seat: (all, marketable, projected?)} from the pressure map; {} without it."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("pressure_map", os.path.join(ROOT, "tools", "pressure_map.py"))
    pm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pm)
    got = pm.split(path) if path else pm.split()
    return pm, {k: (v[0], v[1], bool(v[3]) if len(v) > 3 else False) for k, v in got.items()}


def win_chance(rows, margin_sd=0.0):
    """Chance our side outvotes the other: each member votes with chance pv and with us
    with chance p (a normal approximation), plus the spread the backtest's margins
    missed by, since members move together. A guide, not odds."""
    mean, var = 0.0, margin_sd ** 2
    for r in rows:
        e = r["pv"] * (2 * r["p"] - 1)
        mean += e
        var += r["pv"] - e * e
    if var <= 0:
        return 1.0 if mean > 0 else 0.0
    return 0.5 * (1 + math.erf(mean / math.sqrt(2 * var)))


def lean(p):
    return ("likely with us" if p >= 0.7 else "leans with us" if p >= 0.5 else
            "leans against" if p >= 0.3 else "likely against")


def forecast(fc, target, members, seats=None, norm=None):
    """One target: {"rows": [per member], with_us, against, voters, p_win, model, note}."""
    free = bool(target.get("free")) if "free" in target else fc.is_free(target["title"])
    if free:
        model, line, note = "member+line", {}, "Free vote: each member's own record, no party line."
    elif target["lines"]:
        model, line, note = "member+line", target["lines"], "Whipped: each member's record and their party's stated position."
    else:
        model, line, note = "member", {}, ("Whipped, but no party positions are set (lines in config/vote_forecast.yaml): "
                                           "member records alone, much weaker on whipped votes in the backtest.")
    landmark = target.get("stage", "landmark") == "landmark"
    rows = []
    for m, info in members.items():
        party = info["party"]
        lw = fc.line_with_us(line, party, target["our_side"], free)
        p = fc.chance(model, fc.features(m, party, target["issue"], lw)[model], free)
        pv = 0.0 if party in NO_SEAT else fc.turnout(m, target["issue"], landmark)
        sup = (seats or {}).get(norm(info["seat"])) if norm else None
        mk = sup[1] if sup and sup[1] is not None else None
        rows.append({"id": m, "name": info["name"], "party": party, "seat": info["seat"], "p": p, "pv": pv,
                     "marketable": mk, "leverage": pv * 4 * p * (1 - p) * (mk or 0)})
    with_us = sum(r["pv"] * r["p"] for r in rows)
    voters = sum(r["pv"] for r in rows)
    return {"rows": rows, "with_us": with_us, "against": voters - with_us, "voters": voters,
            "p_win": win_chance(rows, MARGIN_SD["landmark" if landmark else "amendment"]), "model": model, "free": free, "note": note}


def find_division(data, target):
    """The division a target became: its `division` id, or the first division on or
    after `expected` whose title contains `match` (case folded)."""
    if target.get("division"):
        return next((d for d in data["divisions"] if d["id"] == int(target["division"])), None)
    match, exp = (target.get("match") or "").lower(), target.get("expected")
    if not match or not exp:
        return None
    return next((d for d in data["divisions"] if d["date"] >= exp and match in d["title"].lower()), None)


def score(entry, data, division, our_side):
    """Score the ledger entry's last forecast against the division's votes."""
    rows = data["votes"][division["id"]]
    members = entry.get("members") or {}
    p, y = [], []
    for m, (side, _) in rows.items():
        got = members.get(str(m))
        if got:
            p.append(got[0])
            y.append(int(side == our_side))
    with_us = sum(1 for side, _ in rows.values() if side == our_side)
    s = vf.scores(p, y)
    last = (entry.get("forecasts") or [{}])[-1]
    return {"division": division["id"], "date": division["date"], "title": division["title"],
            "with_us": with_us, "against": len(rows) - with_us,
            "forecast_with_us": last.get("with_us"), "forecast_against": last.get("against"),
            "forecast_on": last.get("on"), "p_win": last.get("p_win"),
            "won": with_us > len(rows) - with_us,
            "called": (last.get("p_win", 0.5) >= 0.5) == (with_us > len(rows) - with_us) if last else None,
            "accuracy": s["accuracy"], "brier": s["brier"], "members_scored": s["n"]}


def update_ledger(ledger, target, fc_out, today, data, rebuild=None):
    """Refresh the target's entry (before its expected day only) or score it once
    its division is in the store. Returns the entry. A vote already in the store
    with no forecast before it but with sends recorded (a send logged after the
    fact) gets a forecast rebuilt from the divisions before its day, `rebuild`
    (entry, division) -> entry, marked as reconstructed."""
    entries = ledger.setdefault("targets", {})
    e = entries.setdefault(target["key"], {"title": target["title"], "issue": target["issue"],
                                           "our_side": target["our_side"], "forecasts": []})
    if e.get("scored"):
        return e
    division = find_division(data, target)
    if division and e.get("forecasts") and e["forecasts"][-1]["on"] < division["date"]:
        e["scored"] = score(e, data, division, target["our_side"])
        return e
    if division and rebuild and pushes(target) and not e.get("forecasts"):
        rebuild(e, division)
        rows = [{"p": v[0], "pv": v[1]} for v in e["members"].values()]
        w = sum(r["p"] * r["pv"] for r in rows)
        e["forecasts"] = [{"on": "reconstructed", "model": "reconstructed", "with_us": round(w, 1),
                           "against": round(sum(r["pv"] for r in rows) - w, 1),
                           "p_win": round(win_chance(rows, MARGIN_SD["landmark"]), 3)}]
        e["scored"] = score(e, data, division, target["our_side"])
        return e
    if division:
        e["scored"] = {"division": division["id"], "date": division["date"], "title": division["title"],
                       "note": "no forecast was made before the vote"}
        return e
    if target.get("expected") and today >= target["expected"]:
        return e                                      # the day has come: keep the forecast made before it
    snap = {"on": today, "model": fc_out["model"], "with_us": round(fc_out["with_us"], 1),
            "against": round(fc_out["against"], 1), "p_win": round(fc_out["p_win"], 3)}
    if e["forecasts"] and e["forecasts"][-1]["on"] == today:
        e["forecasts"][-1] = snap
    else:
        e["forecasts"].append(snap)
    e["members"] = {str(r["id"]): [round(r["p"], 4), round(r["pv"], 4)] for r in fc_out["rows"]}
    e["title"] = target["title"]
    return e


def candidates(conn, today, configured, horizon_days=56):
    """Upcoming Commons business on our ground with no target yet: [{date, title}]."""
    until = (datetime.date.fromisoformat(today) + datetime.timedelta(days=horizon_days)).isoformat()
    seen = {(t.get("match") or t["title"]).lower() for t in configured}
    out = []
    for date, title, areas in conn.execute(
            "SELECT event_date, title, issue_areas FROM items WHERE source_feed = 'whatson' AND event_date >= ? "
            "AND event_date <= ? AND title LIKE '%Commons%' AND issue_areas IS NOT NULL AND issue_areas != '[]' "
            "ORDER BY event_date", (today, until)):
        if not any(s and s in (title or "").lower() for s in seen):
            out.append({"date": date, "title": title})
    return out


def build(conn, today, ledger, cfg=None, tracker=None, free_titles=None, seat_path=None):
    """{"targets": [target + forecast], "candidates": [...], "ledger": ledger, "as_of": ...}."""
    tracker = tracker if tracker is not None else _yaml(TRACKER)
    if free_titles is None:
        free_titles = _yaml(OVERRIDES).get("free_vote_titles") or []
    data = vf.load(conn)
    signed = vf.signed_divisions(tracker, data)
    areas = {i["id"]: i.get("area") for i in tracker.get("issues") or []}
    tg = targets(cfg)
    for t in tg:
        if t.get("area") is not None:
            areas.setdefault(t["issue"], t["area"])
    words = vf.load_speeches(conn)          # free votes: an MP with no record starts from their speeches
    fc = vf.history(data, signed, free_titles, areas, speeches=words)
    members = roll(conn)
    try:
        pm, seats = supporters(seat_path)
        norm = pm.norm_seat
    except Exception:                                     # noqa: BLE001  (no pressure map: no leverage)
        seats, norm = {}, None
    out, pooled = [], []
    seat_of = seats_of(conn)
    for t in tg:
        got = forecast(fc, t, members, seats, norm)
        rebuild = (lambda e, d, t=t: reconstruct(e, data, d, free_titles, areas, signed, t["our_side"], t["issue"], t["title"],
                                                      speeches=words))
        entry = update_ledger(ledger, t, got, today, data, rebuild)
        record_pushes(entry, t, seats, norm)
        sends = None
        sc = entry.get("scored")
        if sc and "with_us" in sc and norm:
            division = next((d for d in data["divisions"] if d["id"] == sc["division"]), None)
            rows = residuals(entry, data, division, seat_of, norm) if division else None
            if rows:
                sends = effect(rows)
                pooled += [((t["key"], b), r, x, m) for b, r, x, m in rows]
        out.append(dict(t, forecast=got, entry=entry, sends=sends))
    return {"targets": out, "candidates": candidates(conn, today, tg), "ledger": ledger,
            "as_of": today, "signed": len(signed), "seats": bool(seats),
            "sends": effect(pooled) if pooled else None,
            "sends_votes": sum(1 for t in out if t["sends"])}


# --- Did the sends move them? (Chris, 27 November 2026: "Build the send-tracking loop")
#
# A target's `pushes` record the sends that asked supporters to contact their MP
# before the vote: a date, the seats reached ("all", or a list of seat names) and
# a note. Only seat names and dates are kept, never anything about a supporter.
# On first sight each send is copied into the ledger with the marketable
# supporters it reached in each seat (data/seat-supporters.csv, that day), so a
# later supporter count never rewrites it.
#
# After the vote, each member's RESIDUAL is what they did less what the forecast
# made before the send said (voted with us: 1 - p; against: 0 - p). With no
# effect, members in reached seats and the rest beat their forecasts by the same
# amount. The comparison is within bands of p (the leverage list sends to the
# unsettled, whose residuals swing most), and its significance is a permutation
# test: the reached label shuffled within the bands, 2,000 times, fixed seed. When
# every seat was reached, "reached" means the seats with more supporters than the
# median, a dose comparison. Few members, or a range that spans nothing, says so.

BANDS = 5
PERMUTATIONS = 2000
MIN_GROUP_N = 30


def pushes(target):
    """[{date, seats ("all" or [names]), note}] from the target, dates as text."""
    out = []
    for p in target.get("pushes") or []:
        d = p.get("date")
        d = d.isoformat() if hasattr(d, "isoformat") else (str(d) if d else None)
        seats = p.get("seats", "all")
        if d and (seats == "all" or isinstance(seats, list)):
            out.append({"date": d, "seats": seats, "note": p.get("note") or ""})
    return out


def record_pushes(entry, target, seats, norm):
    """Copy any new send into the ledger entry, with the supporters it reached per seat."""
    have = {(p["date"], p["note"]) for p in entry.get("pushes") or []}
    for p in pushes(target):
        if (p["date"], p["note"]) in have or not norm:
            continue
        if p["seats"] == "all":
            dose = {k: v[1] or 0 for k, v in seats.items()}
        else:
            dose = {norm(s): (seats.get(norm(s)) or (0, 0))[1] or 0 for s in p["seats"]}
        entry.setdefault("pushes", []).append({"date": p["date"], "note": p["note"], "all": p["seats"] == "all",
                                               "seats": {k: v for k, v in dose.items()}})
    return entry


def _reached(entry, before):
    """{normalised seat: supporters reached} by the sends dated before `before`, and
    whether every seat was reached."""
    dose, every = {}, False
    for p in entry.get("pushes") or []:
        if p["date"] >= before:
            continue
        every = every or p["all"]
        for k, v in p["seats"].items():
            dose[k] = dose.get(k, 0) + v
    return dose, every


def residuals(entry, data, division, seat_of, norm):
    """[(band, reached?, residual, member)] for the members who voted, from the
    ledger's last forecast before the vote. None when no send came before it."""
    dose, every = _reached(entry, division["date"])
    if not dose:
        return None
    members = entry.get("members") or {}
    rows = []
    for m, (side, _) in data["votes"][division["id"]].items():
        got = members.get(str(m))
        if not got:
            continue
        p = got[0]
        rows.append((min(int(p * BANDS), BANDS - 1), dose.get(norm(seat_of.get(m, "")), 0), int(side == entry["our_side"]) - p, m))
    if every:
        cut = sorted(d for _, d, _, _ in rows)[len(rows) // 2] if rows else 0
        return [(b, d > cut, r, m) for b, d, r, m in rows]
    return [(b, d > 0, r, m) for b, d, r, m in rows]


def _diff(rows):
    """Reached less not reached, mean residual, within bands, weighted by the reached."""
    by = {}
    for b, t, r, _ in rows:
        by.setdefault(b, ([], []))[0 if t else 1].append(r)
    num = den = 0.0
    for t, c in by.values():
        if t and c:
            num += len(t) * (sum(t) / len(t) - sum(c) / len(c))
            den += len(t)
    return num / den if den else None


def effect(rows, permutations=PERMUTATIONS, seed=0):
    """{"estimate", "low", "high", "p", "reached", "not_reached", "verdict"} for the rows
    of one or more votes (each row's band should already name its vote when pooled)."""
    import random
    n_t = sum(1 for _, t, _, _ in rows if t)
    n_c = len(rows) - n_t
    est = _diff(rows)
    out = {"estimate": est, "reached": n_t, "not_reached": n_c, "low": None, "high": None, "p": None}
    if est is None:
        out["verdict"] = "Nothing to compare: every member who voted was on one side of the line."
        return out
    rnd = random.Random(seed)
    strata = {}
    for i, (b, t, _, _) in enumerate(rows):
        strata.setdefault(b, []).append(i)
    labels = [t for _, t, _, _ in rows]
    null = []
    for _ in range(permutations):
        shuffled = labels[:]
        for idx in strata.values():
            got = [labels[i] for i in idx]
            rnd.shuffle(got)
            for i, v in zip(idx, got):
                shuffled[i] = v
        d = _diff([(b, shuffled[i], r, m) for i, (b, _, r, m) in enumerate(rows)])
        if d is not None:
            null.append(d)
    if null:
        mean = sum(null) / len(null)
        sd = math.sqrt(sum((x - mean) ** 2 for x in null) / len(null))
        out["low"], out["high"] = est - 1.96 * sd, est + 1.96 * sd
        out["p"] = (1 + sum(1 for x in null if abs(x) >= abs(est))) / (1 + len(null))
    pts = lambda x: "{0:+.1f} points".format(100 * x)
    if min(n_t, n_c) < MIN_GROUP_N:
        out["verdict"] = ("Too few members to say yet ({0} reached, {1} not; {2} each needed). "
                          "The estimate so far is {3}.".format(n_t, n_c, MIN_GROUP_N, pts(est)))
    elif out["p"] is not None and out["p"] < 0.05:
        out["verdict"] = ("Members in reached seats beat their forecasts by {0} more than the rest (range {1} to {2}; "
                          "a gap this size by chance about {3:.0%} of the time).".format(
                              pts(est), pts(out["low"]), pts(out["high"]), out["p"]))
    else:
        out["verdict"] = ("No clear effect yet: {0} (range {1} to {2}), well within what chance gives.".format(
            pts(est), pts(out["low"]), pts(out["high"])) if out["low"] is not None else
            "No clear effect yet: {0}.".format(pts(est)))
    return out


def seats_of(conn):
    """{member id: seat} for every member the store knows, sitting or not."""
    return {r[0]: r[1] or "" for r in conn.execute("SELECT id, seat FROM members")}


def reconstruct(entry, data, division, free_titles, areas, signed, our_side, issue, title, speeches=None):
    """A forecast for a vote already in the store, made from the divisions before its
    day only (as the backtest does), for a send recorded after the fact."""
    fc = vf.history(data, signed, free_titles, areas, before=division["date"], speeches=speeches)
    roll = data["present"][division["id"]]
    free = fc.is_free(title)
    model = "member+line" if free else "member"
    entry["members"] = {str(m): [round(fc.chance(model, fc.features(m, party, issue, fc.line_with_us({}, party, our_side, free), division["date"])[model], free), 4),
                                 round(fc.turnout(m, issue, True), 4)] for m, party in roll.items()}
    entry["reconstructed"] = True
    return entry
