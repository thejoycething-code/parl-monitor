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
TURN_SHRINK = 2.0                 # turnout: a member's record weighs as much as this many divisions at the House's rate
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
        out.append(dict(d, issue=item["issue"], our_side=side, landmark=bool(item.get("landmark"))))
    return sorted(out, key=lambda x: (x["date"], x["id"]))


def cluster(issue):
    """assisted-suicide and assisted-suicide-2026 are one question asked twice."""
    return re.sub(r"-\d{4}$", "", issue or "")


MODELS = ("party", "member", "member+line", "line")
# Tried and dropped (27 November 2026): an "expected line" from the party's own past
# lean on the issue, for whipped votes where the whip is not yet known. 75.6% against
# 74.8% without it: a party's past lean does not tell its next whip (the government
# turned on children's social media). A whipped forecast takes the parties' stated
# positions from config/vote_forecast.yaml instead.


class Forecaster:
    """Each member's record with us, built from signed divisions in date order, and
    the fitted models: the one thing the backtest and the live forecast share.

        f = Forecaster(free_titles, areas={"assisted-suicide": 2, ...})
        f.add(division, rows, roll)           # after its day is forecast
        f.refit()                             # once per day
        chances = f.forecast(target, roll, line)

    A member's lean on the issue falls back to the issue's AREA (config
    vote_tracker issues: area) when they have no vote on the issue itself, so a
    new bill on end of life starts from the assisted suicide votes."""

    def __init__(self, free_titles=(), areas=None):
        self.free_titles = tuple(free_titles)
        self.areas = dict(areas or {})
        self.record, self.party_record, self.turn, self.turn_all = {}, {}, {}, {}
        self.train = {name: ([], []) for name in MODELS}
        self.free_train = []              # (features by model, y) of free votes, for recalibration
        self.weights, self.calib = None, {}

    # keys a division counts under
    def keys(self, issue):
        iss = cluster(issue)
        area = self.areas.get(issue, self.areas.get(iss))
        return iss, ("area:{0}".format(area) if area is not None else None)

    def _shrunk(self, m, party, key):
        w, n = self.record.get((m, key), (0, 0))
        pw, pn = self.party_record.get((party, key), (0, 0))
        prior = (pw + 1) / (pn + 2)
        return 2 * (w + SHRINK * prior) / (n + SHRINK) - 1, 2 * prior - 1, n

    def features(self, m, party, issue, line_with_us):
        """{model: x}. line_with_us: +1 the party's line is our side, -1 not, 0 none known,
        None a free vote."""
        iss, area = self.keys(issue)
        m_iss, p_iss, n = self._shrunk(m, party, iss)
        if not n and area:
            m_a, p_a, n_a = self._shrunk(m, party, area)
            if n_a:
                m_iss, p_iss = m_a, p_a
        m_all, p_all, _ = self._shrunk(m, party, "*")
        # A free vote has no line (None): the model then learns the member's record
        # apart from the whipped votes' line term, which is what made it the best on
        # free votes (95.0%, tallies within about a dozen votes; 27 November 2026).
        line_with_us = line_with_us or 0.0
        return {"party": (p_iss, p_all), "member": (m_iss, m_all, p_iss, p_all),
                "member+line": (m_iss, m_all, p_iss, p_all, line_with_us), "line": (line_with_us,)}

    def turnout(self, m, issue, landmark=False):
        """The member's chance of voting at all: their turnout on the issue's divisions
        (its landmark ones, Second and Third Readings, for a landmark vote), shrunk
        towards the whole House's turnout on them. A flat (v+1)/(r+2) capped a
        member who had voted in both landmark divisions at 75% and forecast 466
        voters for Division 2428, which had 558; shrunk to the House, 607
        (27 November 2026)."""
        iss, _ = self.keys(issue)
        for key in ((("L", iss), iss, "*") if landmark else (iss, "*")):
            V, R = self.turn_all.get(key, (0, 0))
            if R:
                v, r = self.turn.get((m, key), (0, 0))
                return (v + TURN_SHRINK * V / R) / (r + TURN_SHRINK)
        return 0.5

    def is_free(self, title):
        return is_free(title, self.free_titles)

    def refit(self):
        self.weights = {name: fit(*self.train[name]) for name in MODELS if self.train[name][1]}
        # Free votes ran several points against us when the models learn mostly from
        # whipped votes (backtest, 27 November 2026). Recalibrate: refit intercept and
        # slope on the logit of each model's chance, over past free votes only.
        self.calib = {}
        if len(self.free_train) >= CALIB_MIN:
            for name in self.weights:
                X = [(logit(predict(self.weights[name], f[name])),) for f, _ in self.free_train]
                self.calib[name] = fit(X, [y for _, y in self.free_train])

    def chance(self, name, x, free):
        p = predict(self.weights[name], x)
        if free and name in self.calib:
            p = predict(self.calib[name], (logit(p),))
        return p

    def line_with_us(self, line, party, our_side, free):
        """+1 / -1 / 0, or None on a free vote (no line, and no expected line either)."""
        if free:
            return None
        if party not in line:
            return 0.0
        return 1.0 if line[party] == our_side else -1.0

    def forecast(self, issue, our_side, title, roll, line=None, model="member"):
        """{member: chance they vote our side} for every member on the roll {member: party}."""
        free = self.is_free(title)
        line = line or {}
        return {m: self.chance(model, self.features(m, party, issue, self.line_with_us(line, party, our_side, free))[model], free)
                for m, party in roll.items()}

    def add(self, d, rows, roll, line):
        """One signed division's votes: the training examples (from the record BEFORE
        it), then the record itself."""
        free = self.is_free(d["title"])
        staged = []
        for m, (side, party) in rows.items():
            f = self.features(m, party, d["issue"], self.line_with_us(line, party, d["our_side"], free))
            t = int(side == d["our_side"])
            staged.append((m, party, f, t))
        return staged

    def commit(self, d, staged, roll):
        free = self.is_free(d["title"])
        iss, area = self.keys(d["issue"])
        for m, party, f, t in staged:
            for name in MODELS:
                self.train[name][0].append(f[name])
                self.train[name][1].append(t)
            if free:
                self.free_train.append((f, t))
            for key in (iss, area, "*"):
                if key is None:
                    continue
                w, n = self.record.get((m, key), (0, 0))
                self.record[(m, key)] = (w + t, n + 1)
                pw, pn = self.party_record.get((party, key), (0, 0))
                self.party_record[(party, key)] = (pw + t, pn + 1)
        voted = {m for m, _, _, _ in staged}
        for key in ((iss, "*", ("L", iss)) if d.get("landmark") else (iss, "*")):
            for m in roll:
                v, r = self.turn.get((m, key), (0, 0))
                self.turn[(m, key)] = (v + (m in voted), r + 1)
            V, R = self.turn_all.get(key, (0, 0))
            self.turn_all[key] = (V + sum(1 for m in roll if m in voted), R + len(roll))


CALIB_MIN = 300


def by_day(signed):
    days = []
    for d in signed:
        if not days or days[-1][0] != d["date"]:
            days.append((d["date"], []))
        days[-1][1].append(d)
    return days


def history(data, signed, free_titles=(), areas=None, before=None):
    """A Forecaster fed every signed division dated before `before` (all if None)."""
    f = Forecaster(free_titles, areas)
    for date, todays in by_day(signed):
        if before and date >= before:
            break
        staged = [(d, f.add(d, data["votes"][d["id"]], data["present"][d["id"]], lines(data["votes"][d["id"]])))
                  for d in todays]
        for d, st in staged:
            f.commit(d, st, data["present"][d["id"]])
    f.refit()
    return f


def backtest_our_ground(data, signed, free_titles=(), min_train_days=2, areas=None):
    """[result per scored division]: walk the signed divisions by day and forecast each
    day's from the days before it. A day's votes join the record only after the day
    is forecast, so divisions on the same day never inform each other."""
    f = Forecaster(free_titles, areas)
    results = []
    for n_day, (date, todays) in enumerate(by_day(signed)):
        if n_day >= min_train_days:
            f.refit()
        staged = []
        for d in todays:
            rows, roll = data["votes"][d["id"]], data["present"][d["id"]]
            line = lines(rows)
            st = f.add(d, rows, roll, line)
            staged.append((d, st))
            if n_day < min_train_days:
                continue
            free = f.is_free(d["title"])
            ayes = sum(1 for s_, _ in rows.values() if s_ == AYE)
            res = {"id": d["id"], "date": d["date"], "title": d["title"], "issue": d["issue"], "free": free,
                   "our_side": d["our_side"], "voters": len(st), "with_us": sum(t for _, _, _, t in st),
                   "passed": ayes > len(rows) - ayes, "models": {}}
            for name in MODELS:
                p = [f.chance(name, x[name], free) for _, _, x, _ in st]
                ex = turnout = 0.0
                for m, party in roll.items():
                    pv = f.turnout(m, d["issue"])
                    x = f.features(m, party, d["issue"], f.line_with_us(line, party, d["our_side"], free))[name]
                    ex += pv * f.chance(name, x, free)
                    turnout += pv
                res["models"][name] = {"p": p, "y": [t for _, _, _, t in st], "tally": sum(p),
                                       "turnout": turnout, "tally_ex_ante": ex}
            results.append(res)
        for d, st in staged:
            f.commit(d, st, data["present"][d["id"]])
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
