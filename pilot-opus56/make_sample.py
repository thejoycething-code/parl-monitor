"""Opus 5.6 pilot: write a judge queue of votes Haiku already judged (stratified sample)."""
import sys, os, random, sqlite3, datetime, json
ROOT = "/home/user/parl-monitor"; sys.path.insert(0, ROOT)
from src import vote_verdicts as vv
random.seed(56)
conn = sqlite3.connect(os.path.join(ROOT, "data/parl-monitor.db")); conn.row_factory = sqlite3.Row
rows = conn.execute("select cc, division_key, with_us_side, reason from vote_verdicts where basis='judge'").fetchall()
def kind(r):
    s = r["reason"] or ""
    if r["with_us_side"]: return "decided"
    if "text" in s: return "notext"
    if "position cover" in s or "not covered" in s: return "nopos"
    if "procedur" in s: return "proc"
    return "other"
buckets = {}
for r in rows: buckets.setdefault(kind(r), []).append(r)
want = {"other": 120, "nopos": 60, "decided": 80, "notext": 20}
pick = []
for k, n in want.items():
    pick += [(k, r) for r in random.sample(buckets[k], n)]
keys = {(r["cc"], r["division_key"]): k for k, r in pick}
orig = vv.stored
def stored(c, cc):
    got = orig(c, cc)
    return {k: v for k, v in got.items() if (cc, k) not in keys}
vv.stored = stored
ccs = sorted({cc for cc, _ in keys})
todo = [p for p in vv.pending(conn, ccs) if (p["cc"], p["row"]["key"]) in keys]
conn.rollback()
groups = vv.group_pending(conn, todo, vv.load_positions())
today = datetime.date.today().isoformat()
open("/tmp/pilot/queue.md", "w").write(vv.queue_text(conn, today, groups, vv.load_positions(), None))
old = {"{0}:{1}".format(r["cc"], r["division_key"]): dict(side=r["with_us_side"], reason=r["reason"], kind=k) for k, r in pick}
json.dump(old, open("/tmp/pilot/haiku.json", "w"), indent=0)
print(len(keys), "picked;", len(todo), "found pending;", len(groups), "items")
