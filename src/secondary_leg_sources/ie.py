"""Ireland: statutory instruments (19 October 2026).

THE PROCEDURE. Most Irish SIs are made by a Minister, notified in Iris
Oifigiúil and, where the parent Act says so, laid before each House of the
Oireachtas; either House may annul one by resolution within 21 sitting days
of laying (the common form in parent Acts). A few need a
positive resolution before they are made (affirmative SIs, approved by
motion in each House).

WHAT IS READ. Mirrored from gov_docs (src/gov_doc_sources/ie.py 'isb'):
each SI on our ground from the electronic Irish Statute Book, its number,
maker and the date its making was notified in Iris Oifigiúil (else the
date it was signed, in one column: the step 'registered' says so rather
than choose). Nothing is fetched here.

MOTIONS (source 'motions'). The Oireachtas's recorded divisions
(ie_divisions, tools/ie_rollcalls.py, the documented Oireachtas API) on a
motion about an instrument: a debate titled "<instrument title>: Motion"
whose title names Regulations, an Order or Rules of a year (EU regulations
motions are not instruments made in Ireland and are left out). The motion's
own result (the division on "That the motion be agreed to", else the day's
last division that is not on an amendment) is 'approved' (Carried) or
'motion_failed' (Lost), by House; a day on which only an amendment was
divided is a 'motion' step (moved; its own result not recorded); an
instrument the gov docs read holds with the identical title gets the step,
any other becomes an instrument of its own, keyed on its title. These are
the motions that went to a division only; one agreed without a vote leaves
no record we read.

WHAT IS NOT, and why (a gap, named in the coverage line):
  * LAYING AND ANNULMENT. The Oireachtas lists documents laid before each
    House on www.oireachtas.ie/en/publications/, which robots.txt disallows
    for our agent (checked 19 October 2026 through src/robots_guard); the
    Oireachtas open-data API (api.oireachtas.ie) has no laid-documents or
    SI endpoint. Iris Oifigiúil itself is Disallow: / (docs/ireland-scope.md).
    So no laid date, no 21-sitting-day annulment deadline and no annulment
    motion is recorded; none is computed (sitting days are not counted here).
  * Coming into force: in each SI's own text ("comes into operation on"),
    which the gov docs reader keeps only as its summary; not parsed.
"""

from __future__ import annotations

import re

from src import secondary_leg as SL

CC = "ie"
PROCEDURE = ("Laid before each House; annulment by resolution within 21 sitting days under most "
             "parent Acts (not tracked: the laid-documents list is refused by robots.txt)")


def read(conn, client, today, log):
    try:
        rows = [dict(zip(("doc_id", "title", "published", "status", "url", "areas", "matched_terms",
                          "tier", "body", "watch_keys", "summary"), r)) for r in conn.execute(
            "SELECT doc_id, title, published, status, url, areas, matched_terms, tier, body, watch_keys, "
            "summary FROM gov_docs WHERE cc='ie' AND source='isb'")]
    except Exception as exc:                                # noqa: BLE001
        return SL.got([], gaps=["gov_docs unreadable: {0}".format(str(exc)[:160])])
    out = []
    for r in rows:
        key = r["doc_id"].split(":", 1)[-1]
        # gov docs keeps the Iris Oifigiúil notice date, else the signing
        # date, in one column: the step says so rather than choose.
        steps = [SL.step("registered", r["published"],
                         detail="{0}: making notified in Iris Oifigiúil (or signed, where no notice "
                                "is printed)".format(r["status"] or key), url=r["url"])] if r["published"] else []
        out.append(SL.instrument("isb", key, r["title"], "Statutory instrument", steps, body=r["body"],
                                 url=r["url"], areas=r["areas"], terms=r["matched_terms"], tier=r["tier"],
                                 watch_keys=SL.loads(r["watch_keys"]), refs=[r["status"] or key],
                                 procedure=PROCEDURE))
    return SL.got(out, note="mirrored from gov_docs isb: {0} SI(s) on our ground".format(len(rows)),
                  gaps=[])


MOTION = re.compile(r"^(?P<title>.+?\b(?:Regulations|Order|Rules)\b[^:]*?\b(?:19|20)\d\d\b[^:]*?):\s*Motions?\b")
HOUSE = {"dail": "Dáil", "seanad": "Seanad"}
DEBATES = "https://www.oireachtas.ie/en/debates/vote/"


def fold(title):
    return " ".join(re.sub(r"[^a-z0-9]+", " ", (title or "").lower()).split())


def build_motions(rows, known):
    """{inst_id: instrument}: one per instrument title; `known` maps folded
    SI titles to the isb instruments (from read) that the steps join."""
    days = {}
    for r in rows:
        m = MOTION.match(r["debate_title"] or "")
        if not m or re.match(r"^(EU|European Union)\b", m.group("title")):
            continue
        days.setdefault((m.group("title").strip(), r["chamber"], r["date"]), []).append(r)
    out = {}
    for (title, chamber, date), divs in sorted(days.items(), key=lambda kv: kv[0][2]):
        divs.sort(key=lambda r: r["vote_id"] or 0)
        on_motion = [d for d in divs if "amendment" not in (d["subject"] or "").lower()]
        final = next((d for d in on_motion if "motion be agreed" in (d["subject"] or "")),
                     on_motion[-1] if on_motion else divs[-1])
        carried = (final["outcome"] or "").lower().startswith("carried")
        # Only an amendment went to a division: the motion itself was decided
        # without one, so its result is not recorded, only that it was moved.
        kind = ("approved" if carried else "motion_failed") if on_motion else "motion"
        what = "{0} {1} ({2} Tá, {3} Níl)".format(
            (final["subject"] or "Question put").rstrip(": "), final["outcome"], final["ta"], final["nil"])
        if not on_motion:
            what = "Motion moved; amendment divided: " + what + "; the motion itself was not divided"
        step = SL.step(kind, date, house=HOUSE.get(chamber, chamber), detail=what,
                       url=final["debate_uri"] and "https://www.oireachtas.ie" + final["debate_uri"]
                       if (final["debate_uri"] or "").startswith("/") else final["debate_uri"])
        target = known.get(fold(title))
        if target is not None:
            target["steps"].append(step)
            target["areas"] = sorted(set(target["areas"]) | {int(a) for a in SL.loads(final["areas"])})
            continue
        inst = out.get("motion:" + fold(title))
        if inst is None:
            inst = SL.instrument("motion", fold(title), title, "Statutory instrument", [], url=None,
                                 areas=final["areas"], terms=final["matched_terms"], tier=final["tier"],
                                 procedure=PROCEDURE)
            out[inst["inst_id"]] = inst
        inst["steps"].append(step)
        inst["areas"] = sorted(set(inst["areas"]) | {int(a) for a in SL.loads(final["areas"])})
    return out


def read_motions(conn, client, today, log):
    try:
        cur = conn.execute("SELECT * FROM ie_divisions WHERE debate_title LIKE '%Motion%'")
        cols = [c[0] for c in cur.description]
        rows = [dict(zip(cols, r)) for r in cur.fetchall()]
    except Exception as exc:                                # noqa: BLE001
        return SL.got([], gaps=["ie_divisions unreadable: {0}".format(str(exc)[:160])])
    known = {fold(i["title"]): i for i in read(conn, client, today, log).instruments}
    insts = build_motions(rows, known)
    joined = [i for i in known.values()
              if any(s["step"] in ("approved", "motion_failed", "motion") for s in i["steps"])]
    return SL.got(list(insts.values()) + joined, note="mirrored from ie_divisions: {0} instrument motion(s) "
                  "went to a division".format(len(insts) + len(joined)))


SOURCES = (
    SL.Source(code="isb", name="Irish Statute Book SIs (mirrored from gov docs)",
              url="https://www.irishstatutebook.ie/eli/", read=read, procedure=PROCEDURE),
    SL.Source(code="motions", name="Oireachtas divisions on motions about instruments (mirrored)",
              url="https://api.oireachtas.ie/", read=read_motions, procedure=PROCEDURE),
)
