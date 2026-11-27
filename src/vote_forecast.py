"""Forecast Commons votes before they happen, and score the forecast against
what happened (Chris, 27 November 2026: "Start the backtest").

    from src import vote_forecast as vf
    data = vf.load(conn)                                 # cv_divisions, cv_votes
    whip = vf.backtest_whipped(data, split="2025-07-01")
    ours = vf.backtest_our_ground(data, vf.signed_divisions(conn))

THE QUESTION. Before a division: how will each member vote, and will the
motion pass? Two cases, scored separately because they are different jobs.

  WHIPPED VOTES. The party's line is known before a whipped vote (the whips
  send it), so the forecast is who breaks from it. The Commons votes API
  publishes no whip, so the line here is the party's majority in the
  division itself (src/party_line's rule): a stand-in for the whip, which
  is known in advance. Baseline: every member of a party breaks at the
  party's past rate. Model: each member's own past rate, pulled towards the
  party's by PRIOR votes' weight. Fitted on divisions before `split`,
  scored on those from `split` on.

  OUR GROUND. Signed divisions in config/vote_tracker.yaml say which side was
  CitizenGO's (our_side). The forecast is who votes with us. On a free vote
  (assisted suicide, abortion) there is no line to lean on, so this is the
  case that matters most. Features, from divisions on EARLIER DAYS only:
  the member's record with us on the same issue and on all our ground, each
  pulled towards their party's, and their party's record. Models:
    party        the party's record only
    member       the member's own record, pulled towards the party's
    member+line  the member's record plus the party's line in the division
                 (an ORACLE: it reads the division's own result)
    line         the party's line alone (ORACLE)
  Each is a logistic regression refitted before every scored division on
  the divisions before it (walk forward), so no forecast sees its own
  answer. The predicted tally is the sum of the chances, over the members
  who voted ("turnout known") and over every member weighted by their past
  turnout on the issue ("turnout forecast").

Read-only on the store; no network; no AI call (16 October 2026: no paid AI).
Pure Python: a few features, so Newton's method needs no numpy.
"""

from __future__ import annotations

import math
import re

AYE, NO = "A", "N"
SIDE = {"A": AYE, "TA": AYE, "N": NO, "TN": NO}        # tellers counted with their lobby
MIN_GROUP = 3                     # a party with fewer Yes/No votes has no line (src/party_line.py, the #80 rule)
NO_LINE = ("Independent", "Speaker", "", None)
PRIOR = 20.0                      # whipped: a member's record weighs as much as this many votes of the party's
SHRINK = 2.0                      # our ground: the same, per issue (few votes each)
EPS = 1e-6


# -- data ---------------------------------------------------------------------------

def load(conn):
    """{"divisions": [{id, date, title}] by date then id, "votes": {id: {member: (side, party)}},
    "present": {id: {member on the roll: party}}}. Side is AYE or NO; others are not votes."""
    divs = [{"id": r[0], "date": r[1], "title": r[2] or ""}
            for r in conn.execute("SELECT division_id, date, title FROM cv_divisions ORDER BY date, division_id")]
    votes, present = {d["id"]: {} for d in divs}, {d["id"]: {} for d in divs}
    for did, mid, side, party in conn.execute("SELECT division_id, member_id, side, party FROM cv_votes"):
        if did not in votes:
            continue
        present[did][mid] = party
        s = SIDE.get(side)
        if s:
            votes[did][mid] = (s, party)
    return {"divisions": divs, "votes": votes, "present": present}


def lines(rows):
    """{party: AYE | NO} for the parties with a line in one division's votes."""
    count = {}
    for side, party in rows.values():
        if party in NO_LINE:
            continue
        a, n = count.get(party, (0, 0))
        count[party] = (a + (side == AYE), n + (side == NO))
    return {p: (AYE if a > n else NO) for p, (a, n) in count.items() if a + n >= MIN_GROUP and a != n}


def is_free(title, free_titles):
    low = (title or "").lower()
    return any(t.lower() in low for t in free_titles)


# -- logistic regression --------------------------------------------------------------

def fit(X, y, ridge=1e-3, iters=25):
    """Weights (intercept first) for P(y=1) = sigmoid(w . [1, x]), by Newton's method."""
    k = len(X[0]) + 1 if X else 1
    w = [0.0] * k
    for _ in range(iters):
        g = [0.0] * k
        H = [[0.0] * k for _ in range(k)]
        for x, t in zip(X, y):
            z = [1.0] + list(x)
            p = sigmoid(sum(a * b for a, b in zip(w, z)))
            r = p * (1 - p)
            for i in range(k):
                g[i] += (p - t) * z[i]
                zi = r * z[i]
                for j in range(k):
                    H[i][j] += zi * z[j]
        for i in range(k):
            g[i] += ridge * w[i]
            H[i][i] += ridge
        step = _solve(H, g)
        w = [a - b for a, b in zip(w, step)]
        if max(abs(s) for s in step) < 1e-8:
            break
    return w


def predict(w, x):
    return sigmoid(w[0] + sum(a * b for a, b in zip(w[1:], x)))


def sigmoid(z):
    if z >= 0:
        return 1 / (1 + math.exp(-z))
    e = math.exp(z)
    return e / (1 + e)


def logit(p):
    p = min(max(p, EPS), 1 - EPS)
    return math.log(p / (1 - p))


def _solve(A, b):
    """A x = b by Gaussian elimination with partial pivoting (A is small and square)."""
    n = len(b)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for c in range(n):
        piv = max(range(c, n), key=lambda r: abs(M[r][c]))
        M[c], M[piv] = M[piv], M[c]
        if abs(M[c][c]) < 1e-12:
            continue
        for r in range(n):
            if r != c:
                f = M[r][c] / M[c][c]
                for j in range(c, n + 1):
                    M[r][j] -= f * M[c][j]
    return [M[i][n] / M[i][i] if abs(M[i][i]) > 1e-12 else 0.0 for i in range(n)]


# -- scoring --------------------------------------------------------------------------

def scores(p, y):
    """{n, accuracy, log_loss, brier} for chances p of outcomes y (0/1)."""
    n = len(y)
    if not n:
        return {"n": 0, "accuracy": None, "log_loss": None, "brier": None}
    acc = sum((q >= 0.5) == bool(t) for q, t in zip(p, y)) / n
    ll = -sum(math.log(min(max(q if t else 1 - q, EPS), 1)) for q, t in zip(p, y)) / n
    br = sum((q - t) ** 2 for q, t in zip(p, y)) / n
    return {"n": n, "accuracy": acc, "log_loss": ll, "brier": br}


def auc(p, y):
    """Chance a random positive is ranked above a random negative (ties half)."""
    pos = sum(y)
    neg = len(y) - pos
    if not pos or not neg:
        return None
    ranked = sorted(zip(p, y))
    rank_sum, i = 0.0, 0
    while i < len(ranked):
        j = i
        while j < len(ranked) and ranked[j][0] == ranked[i][0]:
            j += 1
        mid = (i + j + 1) / 2                       # average 1-based rank of the tie group
        rank_sum += mid * sum(t for _, t in ranked[i:j])
        i = j
    return (rank_sum - pos * (pos + 1) / 2) / (pos * neg)


# -- whipped votes: who breaks from the line --------------------------------------------

def backtest_whipped(data, split, free_titles=(), top=20):
    """Walk the divisions in order; each member's and each party's break rate so far
    feeds the chance they break this time. Fit on divisions before split, score after."""
    mem, par = {}, {}                     # key -> [breaks, votes]
    train_X, train_y, test = [], [], []   # test: (division id, party rate, member x, broke)
    for d in data["divisions"]:
        if is_free(d["title"], free_titles):
            continue
        rows = data["votes"][d["id"]]
        line = lines(rows)
        here = []
        for m, (side, party) in rows.items():
            if party not in line:
                continue
            broke = int(side != line[party])
            pb, pv = par.get(party, (0, 0))
            prate = (pb + 1) / (pv + 2)
            mb, mv = mem.get(m, (0, 0))
            mrate = (mb + PRIOR * prate) / (mv + PRIOR)
            here.append((m, party, prate, mrate, broke))
        for m, party, prate, mrate, broke in here:
            if d["date"] < split:
                train_X.append((logit(mrate),))
                train_y.append(broke)
            else:
                test.append((d["id"], prate, mrate, broke))
        for m, party, _, _, broke in here:           # update after the division is scored
            mb, mv = mem.get(m, (0, 0))
            mem[m] = (mb + broke, mv + 1)
            pb, pv = par.get(party, (0, 0))
            par[party] = (pb + broke, pv + 1)
    w = fit(train_X, train_y)
    y = [t[3] for t in test]
    base = [t[1] for t in test]
    model = [predict(w, (logit(t[2]),)) for t in test]
    by_div = {}
    for (did, _, _, broke), q in zip(test, model):
        by_div.setdefault(did, []).append((q, broke))
    hit = total = 0
    for rows in by_div.values():
        total += sum(b for _, b in rows)
        hit += sum(b for _, b in sorted(rows, reverse=True)[:top])
    return {"split": split, "train": len(train_y), "divisions": len(by_div),
            "breaks": sum(y), "weights": w,
            "baseline": dict(scores(base, y), auc=auc(base, y)),
            "model": dict(scores(model, y), auc=auc(model, y)),
            "top": top, "top_caught": hit, "top_of": total}


# -- our ground: who votes with us --------------------------------------------------------

def signed_divisions(tracker, data, since="2024-07-04"):
    """[{id, date, title, issue, our_side (AYE|NO)}] for signed Commons divisions this Parliament.

    Only an entry with no `house` (or house commons) and no `source` is a Commons
    division id. A Lords division (house: lords) or an older vote read from Hansard
    (source: hansard) carries another numbering, and its number can belong to an
    unrelated Commons division: 1885 is a 2015 Lords amendment to the Assisted Dying
    Bill and also a Finance Bill clause in cv_divisions."""
    have = {d["id"]: d for d in data["divisions"]}
    out = []
    for item in (tracker or {}).get("divisions", []):
        if item.get("house", "commons") != "commons" or item.get("source"):
            continue
        side = {"aye": AYE, "no": NO}.get(item.get("our_side"))
        d = have.get(item.get("id"))
        if not side or not item.get("signed_off") or not d or d["date"] < since:
            continue
        out.append(dict(d, issue=item["issue"], our_side=side))
    return sorted(out, key=lambda x: (x["date"], x["id"]))


def cluster(issue):
    """assisted-suicide and assisted-suicide-2026 are one question asked twice."""
    return re.sub(r"-\d{4}$", "", issue or "")


MODELS = ("party", "member", "member+line", "line")


def _shrunk(record, party_record, m, party, key):
    """(member's lean, party's lean) with us on key, each in -1..1."""
    w, n = record.get((m, key), (0, 0))
    pw, pn = party_record.get((party, key), (0, 0))
    prior = (pw + 1) / (pn + 2)                        # the party's share with us, smoothed
    return 2 * (w + SHRINK * prior) / (n + SHRINK) - 1, 2 * prior - 1


def features(record, party_record, m, party, iss, line_with_us):
    """{model: x} for one member before one division. line_with_us: +1 the party's
    line is our side, -1 it is not, 0 no line (a free vote, or no party)."""
    m_iss, p_iss = _shrunk(record, party_record, m, party, iss)
    m_all, p_all = _shrunk(record, party_record, m, party, "*")
    return {"party": (p_iss, p_all), "member": (m_iss, m_all, p_iss, p_all),
            "member+line": (m_iss, m_all, p_iss, p_all, line_with_us), "line": (line_with_us,)}


def backtest_our_ground(data, signed, free_titles=(), min_train_days=2):
    """[result per scored division]: walk the signed divisions by day and forecast each
    day's from the days before it. A day's votes join the record only after the day
    is forecast, so divisions on the same day never inform each other."""
    record, party_record, turn = {}, {}, {}
    train = {name: ([], []) for name in MODELS}
    days, results = [], []
    for d in signed:
        if not days or days[-1][0] != d["date"]:
            days.append((d["date"], []))
        days[-1][1].append(d)
    for n_day, (date, todays) in enumerate(days):
        weights = ({name: fit(*train[name]) for name in MODELS}
                   if n_day >= min_train_days else None)
        staged = []
        for d in todays:
            rows, roll = data["votes"][d["id"]], data["present"][d["id"]]
            line = lines(rows)
            free = is_free(d["title"], free_titles)
            iss = cluster(d["issue"])

            def lw(party):
                if free or party not in line:
                    return 0.0
                return 1.0 if line[party] == d["our_side"] else -1.0

            voters = [(m, features(record, party_record, m, party, iss, lw(party)), int(side == d["our_side"]))
                      for m, (side, party) in rows.items()]
            staged.append((d, voters))
            if weights is None:
                continue
            ayes = sum(1 for s_, _ in rows.values() if s_ == AYE)
            res = {"id": d["id"], "date": d["date"], "title": d["title"], "issue": d["issue"], "free": free,
                   "our_side": d["our_side"], "voters": len(voters), "with_us": sum(t for _, _, t in voters),
                   "passed": ayes > len(rows) - ayes, "models": {}}
            for name in MODELS:
                p = [predict(weights[name], f[name]) for _, f, _ in voters]
                ex = 0.0
                for m, party in roll.items():
                    v, r = turn.get((m, iss), (0, 0))
                    x = features(record, party_record, m, party, iss, lw(party))[name]
                    ex += (v + 1) / (r + 2) * predict(weights[name], x)
                res["models"][name] = {"p": p, "y": [t for _, _, t in voters], "tally": sum(p),
                                       "turnout": sum((turn.get((m, iss), (0, 0))[0] + 1) /
                                                      (turn.get((m, iss), (0, 0))[1] + 2) for m in roll),
                                       "tally_ex_ante": ex}
            results.append(res)
        for d, voters in staged:                   # the day joins the training set and the record
            for _, f, t in voters:
                for name in MODELS:
                    train[name][0].append(f[name])
                    train[name][1].append(t)
            iss = cluster(d["issue"])
            rows = data["votes"][d["id"]]
            for m, (side, party) in rows.items():
                t = int(side == d["our_side"])
                for key in (iss, "*"):
                    w, n = record.get((m, key), (0, 0))
                    record[(m, key)] = (w + t, n + 1)
                    pw, pn = party_record.get((party, key), (0, 0))
                    party_record[(party, key)] = (pw + t, pn + 1)
            for m in data["present"][d["id"]]:
                v, r = turn.get((m, iss), (0, 0))
                turn[(m, iss)] = (v + (m in rows), r + 1)
    return results


def summary(results, model, subset=None):
    """Scores over the scored divisions (subset: a predicate on a result)."""
    p, y = [], []
    right = 0
    rs = [r for r in results if subset is None or subset(r)]
    for r in rs:
        p += r["models"][model]["p"]
        y += r["models"][model]["y"]
        tally = r["models"][model]["tally"]
        right += (tally > r["voters"] - tally) == (r["with_us"] > r["voters"] - r["with_us"])
    return dict(scores(p, y), divisions=len(rs), outcomes_right=right)
