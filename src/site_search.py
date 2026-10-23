"""The staff site's search index: one small JSON file the home page's search
box reads in the browser.

Christopher, 20 October 2026: "get that search working so we can search
questions, Bills, MPs, etc." The box at the top of the home page only
linked to the tracker. It now searches, as you type:

  * every tracked item -- written questions, Bills, petitions, events,
    statements, amendments, votes, judgments, consultations -- read from the
    tracker the Monday publish has just built (partner_site/tracker/), each
    linking to its page in the tracker;
  * every sitting MP and peer, from the store, linking to How did your MP
    vote?;
  * the issue pages.

    write(site_dir, db_path) -> path of site_dir/search.json

Read only on the store. A missing tracker or store just leaves those rows
out, so the box still finds whatever else is there.
"""

from __future__ import annotations

import glob
import html
import json
import os
import re
import sqlite3
import urllib.parse

KIND = {"pq": "Question", "bill": "Bill", "pet": "Petition", "event": "Event", "statement": "Statement",
        "amend": "Amendment", "vote": "Vote", "judgment": "Judgment", "consult": "Consultation",
        "evidence": "Evidence call", "report": "Report", "si": "SI", "edm": "EDM"}


def _tracker_items(site_dir, base="/"):
    path = os.path.join(site_dir, "tracker", "index.html")
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as handle:
        m = re.search(r"const DATA = (\{.*?\});\n", handle.read(), re.S)
    if not m:
        return []
    rows = []
    for i in json.loads(m.group(1)).get("items", []):
        title = re.sub(r",? (answered|tabled) \d{4}-\d{2}-\d{2}$", "", i.get("title") or "")
        rows.append({"k": KIND.get(i.get("type"), (i.get("type") or "Item").title()), "t": title,
                     "s": " · ".join(x for x in (i.get("where"), i.get("stage")) if x),
                     "u": base + "tracker/#item/" + i["id"],
                     # searched but not shown: the item's issue areas, so
                     # "assisted dying" finds the questions on it too
                     "x": " ".join(a if isinstance(a, str) else str(a.get("name", "")) for a in (i.get("areas") or []))})
    return rows


def _members(db_path):
    if not db_path or not os.path.exists(db_path):
        return []
    try:
        conn = sqlite3.connect("file:{0}?mode=ro".format(db_path), uri=True)
        rows = conn.execute("SELECT id, name, party, seat, current_mp FROM members "
                            "WHERE current_mp = 1 OR current_peer = 1 ORDER BY list_as").fetchall()
        conn.close()
    except sqlite3.Error:
        return []
    return [{"k": "MP" if mp else "Peer", "t": name, "s": " · ".join(x for x in (party, seat) if x),
             # Westminster's vote page, by name (23 October 2026: mp-votes.html
             # removed; Chris, "Remove the partner vote trackers").
             "u": "/uk-votes.html#m={0}".format(urllib.parse.quote(name or ""))}
            for mid, name, party, seat, mp in rows]


def _issue_pages(site_dir, base="/"):
    out = []
    for path in sorted(glob.glob(os.path.join(site_dir, "issue-*.html"))):
        with open(path, encoding="utf-8") as handle:
            m = re.search(r"<title>([^<]+)</title>", handle.read(2000))
        if m:
            # "Abortion - issue page"; a country's "Abortion - Canada issue page"
            name = re.sub(r" - (?:[^-]+ )?issue page$", "", html.unescape(m.group(1))).strip()
            out.append({"k": "Issue", "t": name, "s": "Issue page: everything on our ground",
                        "u": base + os.path.basename(path)})
    return out


def _vote_briefs(site_dir, base="/"):
    """One row per vote brief page (src/vote_brief_pages.py, 22 October 2026),
    so the UK's search, written after them on Mondays, finds them too."""
    out = []
    for path in sorted(glob.glob(os.path.join(site_dir, "vote-briefs", "*.html"))):
        with open(path, encoding="utf-8") as handle:
            m = re.search(r"<title>([^<]+)</title>", handle.read(3000))
        if m:
            t = html.unescape(m.group(1))
            name, _sep, when = t.rpartition(" - vote brief, ")
            out.append({"k": "Vote brief", "t": name or t, "s": "Vote brief · {0}".format(when) if name else "Vote brief",
                        "u": base + "vote-briefs/" + os.path.basename(path)})
    return out


def build(site_dir, db_path, base="/", extra=None):
    """extra: rows a country edition adds (its issue pages are found here;
    its petitions, questions, debate packs and 5CA members come from
    src/country_pages.py, which knows their pages). Issue rows found here
    and in `extra` are kept once."""
    rows = _issue_pages(site_dir, base) + _tracker_items(site_dir, base) + _members(db_path)
    have = {(r["k"], r["u"]) for r in rows}
    rows += [r for r in extra or () if (r["k"], r["u"]) not in have]
    have = {(r["k"], r["u"]) for r in rows}
    return rows + [r for r in _vote_briefs(site_dir, base) if (r["k"], r["u"]) not in have]


def write(site_dir, db_path, base="/", extra=None):
    """base: where site_dir is served ("/" for the UK site, "/ca/" for a
    country edition, whose home page searches its own tracker)."""
    rows = build(site_dir, db_path, base, extra)
    path = os.path.join(site_dir, "search.json")
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(rows, handle, ensure_ascii=False, separators=(",", ":"))
    return path
