"""Members named as lobbied in lobbying registers (24 November 2026).

    from src import lobbying
    rows = lobbying.read_csv(text)                          # the register's export
    hits = lobbying.ie_matches(rows, lobbying.ie_members(conn))
    lobbying.store(conn, "ie", hits, today)
    lobbying.summary(conn, "ie", "Barry-Heneghan.D.2024-11-29", today)

    python3 tools/pull_ie_lobbying.py          # the weekly step (jobs/ie-weekly.sh)

Chris, 24 November 2026: "financial disclosures and lobbying meetings". Of
the registers probed that day only Ireland's names the parliamentarians
lobbied in a keyless, machine-readable export: the Register of Lobbying
(lobbying.ie, the Standards in Public Office Commission), whose search page
runs on api.lobbying.ie. ExportReturns/Csv gives every return in a period,
one row each, with "DPOs Lobbied" as "Name|Title|Body" joined by "::". A
return covers a four-month period (January to April, May to August,
September to December), so there is no meeting date: the period, the
activities ("Meeting|1", "Email|2-5") and the publication date. (The US
Lobbying Disclosure Act system names no member; the EP's meetings pages
refuse our requests; Germany's register lists lobbyists, not meetings.)

WHO IS THE MEMBER. A designated public official whose title is TD, Senator,
Minister, Minister of State, Tánaiste or Taoiseach, matched to a sitting
member of the Oireachtas by exact name (accents, case and spacing folded).
A name two sitting members share is left out, never guessed. When the exact
name finds no one, the first and last names alone may ("Gerard Craughwell"
for "Gerard P. Craughwell"), again only when one sitting member has them; a
misspelt or shortened name ("Frank" for "Frankie") is left out. Councillors,
MEPs and civil servants are left out.

Stored in lobbying, one row per member and return, upserted, never deleted.
Read-only on the network; no AI, no key.
"""

from __future__ import annotations

import csv
import datetime
import io
import json
import re
import unicodedata

SOURCE = "lobbying.ie"
EXPORT = "https://api.lobbying.ie/api/ExportReturns/Csv"
PERIODS = "https://api.lobbying.ie/api/SubmitPeriod/Get"
# The query string the register's own search page sends: every parameter, even empty ones
# (a bare ?period=47 answers 404; probed 24 November 2026).
PARAMS = ("currentPage", "pageSize", "queryText", "subjectMatters", "subjectMatterAreas", "publicBodys",
          "jobTitles", "returnDateFrom", "returnDateTo", "period", "dpo", "client", "responsible", "lobbyist",
          "lobbyistId")
PAGE_SIZE = 10000
MEMBER_TITLES = re.compile(r"^(TD|Senator|Minister|Minister of State|T[aá]naiste|Taoiseach)\b", re.I)
RECENT_DAYS = 365


def export_url(period, page_size=PAGE_SIZE):
    from urllib.parse import urlencode
    q = {k: "" for k in PARAMS}
    q.update({"currentPage": 0, "pageSize": page_size, "period": period})
    return EXPORT + "?" + urlencode([(k, q[k]) for k in PARAMS])


def ensure(conn):
    from src import db
    conn.execute(db.LOBBYING_SQL)


def fold(name):
    s = unicodedata.normalize("NFKD", name or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return " ".join(re.sub(r"[^a-z' -]", " ", s).replace("-", " ").split())


def read_csv(text):
    if isinstance(text, bytes):
        text = text.decode("utf-8-sig", "replace")
    return list(csv.DictReader(io.StringIO(text.lstrip("﻿"))))


def dpos(field):
    """[(name, title, body)] from a "DPOs Lobbied" cell."""
    out = []
    for part in (field or "").split("::"):
        bits = [b.strip() for b in part.split("|")]
        if bits and bits[0]:
            out.append((bits[0], bits[1] if len(bits) > 1 else "", bits[2] if len(bits) > 2 else ""))
    return out


def activities(field):
    """[[description, kind, count]] from a "Lobbying Activities" cell (entries joined by "::")."""
    out = []
    for part in (field or "").split("::"):
        bits = [b.strip() for b in part.split("|")]
        if any(bits):
            out.append((bits + ["", "", ""])[:3])
    return out


def _ends(folded):
    t = folded.split()
    return "~" + t[0] + " " + t[-1] if len(t) >= 2 else None


def ie_members(conn):
    """{folded name: [member code]} of sitting TDs and senators, plus {"~first last": [member code]}."""
    out = {}
    for code, name in conn.execute("SELECT member_code, name FROM ie_members WHERE end_date IS NULL OR end_date = ''"):
        f = fold(name)
        out.setdefault(f, []).append(code)
        if _ends(f):
            out.setdefault(_ends(f), []).append(code)
    return out


def ie_matches(rows, members):
    """[(member code, row, title)] for each return naming a sitting member, once per member and return."""
    out = []
    for row in rows:
        seen = set()
        for name, title, _body in dpos(row.get("DPOs Lobbied")):
            if not MEMBER_TITLES.match(title or ""):
                continue
            codes = members.get(fold(name)) or members.get(_ends(fold(name)) or "") or []
            if len(codes) != 1 or codes[0] in seen:
                continue
            seen.add(codes[0])
            out.append((codes[0], row, title))
    return out


def _published(text):
    m = re.match(r"(\d{2})/(\d{2})/(\d{4})", text or "")
    return "{0}-{1}-{2}".format(m.group(3), m.group(2), m.group(1)) if m else None


def _url(row):
    u = (row.get("Url") or "").strip()
    return u if u.startswith("http") or not u else "https://www." + u.lstrip("/")


def store(conn, cc, hits, today, source=SOURCE):
    ensure(conn)
    t = today.isoformat() if hasattr(today, "isoformat") else str(today)
    for key, row, title in hits:
        conn.execute(
            "INSERT INTO lobbying (cc, member_key, source, return_id, lobbyist, client, period, published, matter, "
            "area, details, intended, activities, lobbied_as, url, first_seen, last_seen) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(cc, member_key, source, return_id) DO UPDATE SET "
            "lobbyist=excluded.lobbyist, client=excluded.client, period=excluded.period, published=excluded.published, "
            "matter=excluded.matter, area=excluded.area, details=excluded.details, intended=excluded.intended, "
            "activities=excluded.activities, lobbied_as=excluded.lobbied_as, url=excluded.url, "
            "last_seen=excluded.last_seen",
            (cc, key, source, str(row.get("Id") or "").strip(), row.get("Lobbyist Name"), (row.get("Client(s)") or None),
             row.get("Period"), _published(row.get("Date Published")), row.get("Relevant Matter"),
             row.get("Public Policy Area"), row.get("Specific Details"), row.get("Intended Results"),
             json.dumps(activities(row.get("Lobbying Activities"))), title, _url(row), t, t))
    return len(hits)


def summary(conn, cc, key, today, days=RECENT_DAYS):
    """{"total": n, "recent": n, "lobbyists": n, "meetings": n, "latest": [(published, lobbyist, area, details, url)]}
    or None. Recent: returns published in the last `days`."""
    try:
        rows = conn.execute("SELECT published, lobbyist, area, details, url, activities FROM lobbying WHERE cc = ? "
                            "AND member_key = ? ORDER BY published DESC, return_id DESC", (cc, str(key))).fetchall()
    except Exception:                                       # noqa: BLE001 (no table yet)
        return None
    if not rows:
        return None
    t = today if hasattr(today, "isoformat") else datetime.date.fromisoformat(str(today))
    since = (t - datetime.timedelta(days=days)).isoformat()
    meetings = sum(1 for r in rows if any((a[1] or "").lower().startswith("meeting")
                                           for a in json.loads(r[5] or "[]")))
    return {"total": len(rows), "recent": sum(1 for r in rows if (r[0] or "") >= since),
            "lobbyists": len({r[1] for r in rows}), "meetings": meetings,
            "latest": [r[:5] for r in rows[:5]]}


def lines(s, days=RECENT_DAYS):
    """Markdown lines for a profile."""
    if not s:
        return []
    out = ["- Named in {0} lobbying return(s) on the Register of Lobbying ({1} in the last {2} days), from {3} "
           "lobbyist(s); {4} report a meeting. A return says who was lobbied, not what the member said.".format(
               s["total"], s["recent"], days, s["lobbyists"], s["meetings"])]
    for pub, who, area, details, url in s["latest"]:
        out.append("- {0}, {1}{2}: {3} ({4})".format(pub or "undated", who, ", " + area if area else "",
                                                     " ".join((details or "").split())[:160], url))
    return out
