#!/usr/bin/env python3
"""The articles of the bills Italian votes name, from the Senate's prints
(25 December 2026; src/it_article_texts.py says what and why).

    python3 tools/it_article_texts.py                 # every vote with a verdict or on our ground
    python3 tools/it_article_texts.py --unclear-only  # only the votes judged unclear
    python3 tools/it_article_texts.py --db /tmp/scratch.db --max-api 5

HOW, within GitHub's anonymous limits (60 API requests an hour):
  1. the bills' stages from dati.senato.it SPARQL (osr:idDdl -> each
     stage's osr:fase, osr:idFase, osr:ramo, osr:dataPresentazione), one
     query per 150 bills;
  2. ONE git trees API request per Senate stage folder needed;
  3. the newest file of each print needed, from raw.githubusercontent.com,
     parsed into articles and kept in it_bill_articles, so a print is
     fetched once.
At most --max-api API requests (default 40), never below 5 left on GitHub's
counter, at most --budget-seconds (default 1800); what is left is read on
the next run. The client is src/robots_guard.guard(): dati.senato.it,
api.github.com and raw.githubusercontent.com are documented machine
endpoints. GITHUB_TOKEN is used for api.github.com only if it is already in
the environment, in a header, never in a URL.

Exit 0, or 3 when some votes stay without a print (said in the log).
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import sqlite3
import sys
import time
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, it_store                                  # noqa: E402
from src import it_amendments as ia                           # noqa: E402
from src import it_article_texts as iat                       # noqa: E402
from src.http import FetchError, HttpClient                   # noqa: E402
from src.robots_guard import guard                            # noqa: E402
import it_senato_amendments as isa                            # noqa: E402

FEED = "it-article-texts"
MAX_API = 40
BUDGET_S = 1800


def divisions(conn, unclear_only=False):
    """The Italian votes whose title names an article: every vote with a
    verdict (or only the unclear ones) plus the 5CA's qualifying set."""
    keys = []
    try:
        sql = "SELECT division_key FROM vote_verdicts WHERE cc='it'"
        if unclear_only:
            sql += " AND with_us_side IS NULL"
        keys = [r[0] for r in conn.execute(sql)]
    except sqlite3.OperationalError:
        pass
    if not unclear_only:
        from src import country5ca as c5
        seen = set(keys)
        for r in c5.qualifying(conn, "it"):
            if r["key"] not in seen:
                seen.add(r["key"])
                keys.append(r["key"])
    out = []
    for i in range(0, len(keys), 400):
        part = keys[i:i + 400]
        out += ia._rows(conn, "SELECT division_key, legislature, title, bill_key, date FROM it_divisions "
                              "WHERE division_key IN ({0})".format(",".join("?" * len(part))), part)
    for r in out:
        r["named"] = iat.article_named(r.get("title"))
    return [r for r in out if r["named"] and r.get("bill_key")]


def q_stages(ids):
    return ("PREFIX osr: <http://dati.senato.it/osr/>\n"
            "SELECT ?id ?fase ?f ?leg ?pres ?ramo WHERE {{ ?d a osr:Ddl ; osr:idDdl ?id ; osr:fase ?fase ; "
            "osr:idFase ?f ; osr:legislatura ?leg . OPTIONAL {{ ?d osr:dataPresentazione ?pres }} "
            "OPTIONAL {{ ?d osr:ramo ?ramo }} FILTER(?id IN ({0})) }}").format(", ".join(str(int(i)) for i in ids))


def parse_stages(data):
    """{id_ddl: [{'act': '18/S.1200', 'id_fase': 51600, 'presented': '2019-04-08', 'ramo': 'S'}]}"""
    out = {}
    for b in (data.get("results") or {}).get("bindings") or []:
        try:
            v = {k: x["value"] for k, x in b.items()}
            out.setdefault(int(v["id"]), []).append({
                "act": "{0}/{1}".format(int(v["leg"]), v["fase"].strip()), "id_fase": int(v["f"]),
                "presented": (v.get("pres") or "")[:10] or None,
                "ramo": (v.get("ramo") or v["fase"].strip()[:1]).upper()[:1]})
        except (KeyError, TypeError, ValueError):
            continue
    return out


def fetch_stages(client, ids):
    out = {}
    ids = sorted(ids)
    for i in range(0, len(ids), 150):
        url = isa.SENATO_SPARQL + "?" + urllib.parse.urlencode(
            {"query": q_stages(ids[i:i + 150]), "format": "application/sparql-results+json"})
        raw = client.get_bytes(url, FEED, "stages", archive=False)
        out.update(parse_stages(json.loads(raw.decode("utf-8"), strict=False)))
    return out


def fetch_id_fase(client, acts):
    """{'18/S.1200': 51600} for Senate acts named by number (the lead bill of a
    joint committee text)."""
    out = {}
    for act in acts:
        leg, fase = act.split("/", 1)
        q = ("PREFIX osr: <http://dati.senato.it/osr/>\n"
             "SELECT ?fase ?f WHERE {{ ?d a osr:Ddl ; osr:fase ?fase ; osr:idFase ?f ; osr:legislatura {0} . "
             "FILTER(CONTAINS(STR(?fase), \"{1}\")) }}").format(int(leg), fase.replace('"', ""))
        url = isa.SENATO_SPARQL + "?" + urllib.parse.urlencode(
            {"query": q, "format": "application/sparql-results+json"})
        raw = client.get_bytes(url, FEED, "stages", archive=False)
        for b in (json.loads(raw.decode("utf-8"), strict=False).get("results") or {}).get("bindings") or []:
            try:
                if b["fase"]["value"].strip() == fase:
                    out[act] = int(b["f"]["value"])
            except (KeyError, TypeError, ValueError):
                continue
    return out


def stage_for(vote, stages, bills):
    """(senate stage, senate_after_camera or None) for a vote, or (None, None)."""
    act = vote["bill_key"]
    leg = act.split("/", 1)[0]
    mine = [s for s in stages if s["act"] == act]
    senate = [s for s in stages if s["ramo"] == "S" and s["act"].split("/", 1)[0] == leg]
    if iat.chamber_of(vote["division_key"]) == "senato":
        return (mine[0] if mine and mine[0]["ramo"] == "S" else None), None
    cam = (mine[0]["presented"] if mine else None) or (bills.get(act) or {}).get("presented")
    if not senate or not cam:
        return None, None
    after = sorted((s for s in senate if (s["presented"] or "") > cam), key=lambda s: s["presented"])
    if after:
        return after[0], True
    before = sorted((s for s in senate if s["presented"] and s["presented"] <= cam), key=lambda s: s["presented"])
    return (before[-1], False) if before else (None, None)


class Prints:
    """The articles of each Senate stage's prints, read once and kept."""

    def __init__(self, conn, client, api, today, log=print):
        self.conn, self.client, self.api, self.today, self.log = conn, client, api, today, log
        self.trees = {}
        self.fetched = 0
        self.lead = {}          # act -> the lead act of its joint committee text (iat.lead_act)

    def stored(self, act, kind):
        return {r[0]: (r[1], r[2]) for r in self.conn.execute(
            "SELECT article, heading, text FROM it_bill_articles WHERE act=? AND print_kind=?", (act, kind))}

    def tree(self, stage):
        act = stage["act"]
        if act not in self.trees:
            if self.api.spent():
                return None
            folder = ia.act_folder(act.split("/", 1)[0], stage["id_fase"])
            try:
                data = self.api.get_json(ia.TREE_URL.format(folder=folder), "tree")
                self.trees[act] = iat.prints_in_tree(data, folder)
            except FetchError as exc:
                if isa._not_found(exc):
                    self.trees[act] = {}
                else:
                    raise
        return self.trees[act]

    def available(self, stage):
        """{kind: True/False} for the stage's prints (False: printed, no articles), or None (not read)."""
        tree = self.tree(stage)
        if tree is None:
            return None
        out = {}
        for kind in iat.PRINTS:
            if kind not in tree:
                continue
            have = self.stored(stage["act"], kind)
            want_decree = (kind == "ddlpres" and have and not self.stored(stage["act"], "decree")
                           and iat.converts_decree((have.get("1") or (None, ""))[1]))
            if have and not want_decree:
                out[kind] = True
                if kind == "ddlpres" and self.stored(stage["act"], "decree"):
                    out["decree"] = True
                continue
            path = tree[kind][-1]
            raw = self.client.get_bytes(ia.RAW_URL.format(path=path), FEED, "print", archive=False)
            self.fetched += 1
            arts = iat.parse_articles(raw)
            if kind == "ddlpres" and arts and iat.converts_decree(arts[0][2]):
                dec = iat.parse_decree(raw)
                for num, heading, text in dec:
                    self.conn.execute(
                        "INSERT INTO it_bill_articles (act, print_kind, file_path, article, heading, text, url, "
                        "first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT(act, print_kind, article) "
                        "DO UPDATE SET file_path=excluded.file_path, heading=excluded.heading, text=excluded.text, "
                        "url=excluded.url, last_seen=excluded.last_seen",
                        (stage["act"], "decree", path, num, heading, text, ia.BLOB_URL.format(path=path),
                         self.today, self.today))
                if dec:
                    out["decree"] = True
            if kind == "ddlcomm" and not arts:
                self.lead[stage["act"]] = iat.lead_act(raw, stage["act"].split("/", 1)[0])
            for num, heading, text in arts:
                self.conn.execute(
                    "INSERT INTO it_bill_articles (act, print_kind, file_path, article, heading, text, url, "
                    "first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT(act, print_kind, article) "
                    "DO UPDATE SET file_path=excluded.file_path, heading=excluded.heading, text=excluded.text, "
                    "url=excluded.url, last_seen=excluded.last_seen",
                    (stage["act"], kind, path, num, heading, text, ia.BLOB_URL.format(path=path),
                     self.today, self.today))
            self.conn.commit()
            out[kind] = bool(arts)
        return out


def link(conn, vote, status, today, stage=None, kind=None, how=None, joint_of=None):
    article = vote["named"][0]
    lab = None
    if status == "linked":
        h = conn.execute("SELECT heading FROM it_bill_articles WHERE act=? AND print_kind=? AND article=?",
                         (stage["act"], kind, article)).fetchone()
        lab = iat.label(iat.chamber_of(vote["division_key"]), kind, stage["act"], article, h[0] if h else None,
                        how, joint_of)
    conn.execute(
        "INSERT INTO it_article_votes (division_key, article, status, act, print_kind, label, linked_on) "
        "VALUES (?,?,?,?,?,?,?) ON CONFLICT(division_key) DO UPDATE SET article=excluded.article, "
        "status=excluded.status, act=excluded.act, print_kind=excluded.print_kind, label=excluded.label, "
        "linked_on=excluded.linked_on",
        (vote["division_key"], article, status, stage["act"] if stage else None, kind, lab, today))


def main(argv=None, client=None, today=None, clock=time.monotonic):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--unclear-only", action="store_true")
    ap.add_argument("--max-api", type=int, default=MAX_API)
    ap.add_argument("--budget-seconds", type=float, default=BUDGET_S)
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    it_store.ensure_schema(conn)
    today = today or datetime.date.today().isoformat()
    votes = divisions(conn, args.unclear_only)
    done = {r[0] for r in conn.execute("SELECT division_key FROM it_article_votes WHERE status='linked'")}
    todo = [v for v in votes if v["division_key"] not in done]
    bills = {r["bill_key"]: r for r in ia._rows(conn, "SELECT bill_key, id_ddl, presented FROM it_bills")}
    ids = {int(bills[v["bill_key"]]["id_ddl"]) for v in todo
           if (bills.get(v["bill_key"]) or {}).get("id_ddl") not in (None, "")}
    print("it-article-texts: {0} vote(s) name an article ({1} linked already, {2} to link; {3} bill(s))".format(
        len(votes), len(votes) - len(todo), len(todo), len(ids)))
    if not todo:
        return 0
    client = client or guard(HttpClient(raw_dir=os.path.join(ROOT, "data", "raw")), FEED)
    try:
        stages = fetch_stages(client, ids) if ids else {}
    except (FetchError, ValueError) as e:
        print("[gap] it-article-texts: dati.senato.it did not answer for the bills' stages ({0}); "
              "nothing linked this run".format(str(e)[:160]))
        return 3
    api = isa.Api(client, args.max_api, os.environ.get("GITHUB_TOKEN") or None)
    prints = Prints(conn, client, api, today)
    start = clock()
    leads = {}
    counts = {"linked": 0, "no_senate_print": 0, "not_in_print": 0, "not_read": 0}
    # newest votes first: the current term's are the most asked
    for v in sorted(todo, key=lambda v: str(v.get("date") or ""), reverse=True):
        b = bills.get(v["bill_key"]) or {}
        st = stages.get(int(b["id_ddl"])) if b.get("id_ddl") not in (None, "") else None
        stage, after = stage_for(v, st or [], bills)
        if stage is None:
            link(conn, v, "no_senate_print", today)
            counts["no_senate_print"] += 1
            continue
        if clock() - start > args.budget_seconds:
            counts["not_read"] += 1
            continue
        try:
            avail = prints.available(stage)
        except FetchError as e:
            print("[gap] it-article-texts: {0}: {1}".format(stage["act"], str(e)[:160]))
            avail = None
        if avail is None:
            counts["not_read"] += 1
            continue
        kind = iat.choose_print(iat.chamber_of(v["division_key"]), avail, after)
        article = v["named"][0]
        joint_of = None
        lead = prints.lead.get(stage["act"])
        if (kind is None and iat.chamber_of(v["division_key"]) == "senato" and lead and lead != stage["act"]):
            # the joint text of several bills: the lead bill's text as approved
            lead_stage = leads.get(lead)
            if lead not in leads:
                try:
                    got = fetch_id_fase(client, [lead])
                except (FetchError, ValueError):
                    got = {}
                lead_stage = leads[lead] = ({"act": lead, "id_fase": got[lead], "ramo": "S"}
                                            if got.get(lead) else None)
            if lead_stage:
                try:
                    avail2 = prints.available(lead_stage)
                except FetchError:
                    avail2 = None
                if avail2 and avail2.get("ddlmess"):
                    joint_of, stage, kind = stage["act"], lead_stage, "ddlmess"
        has = lambda k: k and conn.execute(                              # noqa: E731
            "SELECT 1 FROM it_bill_articles WHERE act=? AND print_kind=? AND article=?",
            (stage["act"], k, article)).fetchone()
        if not has(kind) and has("decree"):
            kind = "decree"          # a conversion bill: the vote names the decree's article
        if kind and has(kind):
            link(conn, v, "linked", today, stage, kind, v["named"][1], joint_of)
            counts["linked"] += 1
        else:
            link(conn, v, "not_in_print", today, stage, kind)
            counts["not_in_print"] += 1
        conn.commit()
    conn.commit()
    print("it-article-texts: {linked} linked, {no_senate_print} with no Senate print, {not_in_print} not in "
          "the print, {not_read} left for the next run; {f} print(s) read, {a} API request(s)".format(
              f=prints.fetched, a=api.used, **counts))
    conn.close()
    return 3 if counts["not_read"] or counts["not_in_print"] else 0


if __name__ == "__main__":
    sys.exit(main())
