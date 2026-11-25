"""Members' paid political ads on Facebook and Instagram, from Meta's Ad Library API.

    python3 tools/mp_ads.py                 # every member with a Facebook page
    python3 tools/mp_ads.py --status

Chris, 22 November 2026 ("Add in 5"). Meta's Ad Library API is free and
official, but it needs an access token from a Meta developer account whose
owner has confirmed their identity with Meta. Until config/secrets.yaml
holds meta_ad_library_token (from Proton Pass, like every key), this says
so once and does nothing: it never fails a job.

GETTING THE TOKEN (Chris, once): confirm your identity at
facebook.com/ID (Meta's check for political-ad transparency), create an app
at developers.facebook.com, open the Graph API Explorer, pick the app and
generate a User access token, then exchange it for a long-lived one
(about 60 days). Save it in Proton Pass and add a line to
config/secrets.yaml.tpl:  meta_ad_library_token: "{{ pass://... }}"
Then put its expiry date in the Mini's ~/runner/settings as
META_AD_TOKEN_EXPIRES=YYYY-MM-DD: the 07:30 health DM warns ten days before
(tools/health_summary.meta_token_lines), and says so every morning if the API
refuses the token (TOKEN_REFUSED). Renew it the same way and update the date.

HOW: for each member with a Facebook page (member_contact 'facebook'), the
ads that ran in the UK as political or issue ads and name the member, then
only those whose paying page is the member's own (its name is the member's
name, or its page ID was matched before: mp_ad_pages). Each ad's text goes
through the taxonomy filter; an ad on our ground carries its areas. Stored in
mp_ads; the profiles count them and link each ad's Ad Library page.

The token goes in an Authorization header, never in a URL, a log line or a
gap row. Through src/http.py like every fetch; the Graph API's ads_archive
is listed as a documented API (src/robots_guard.DOCUMENTED_APIS).
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, filter as filt, publish, robots_guard, stance  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

FEED = "mp-ads"
API = "https://graph.facebook.com/v22.0/ads_archive"
FIELDS = ("id,page_id,page_name,ad_delivery_start_time,ad_delivery_stop_time,ad_creative_bodies,"
          "ad_snapshot_url,spend,impressions,bylines")
SINCE = "2024-07-04"
MAX_PAGES = 5
# Said when the API refuses the token; tools/health_summary.py repeats it every
# morning until a run reads ads again (the token lasts about 60 days).
TOKEN_REFUSED = "Meta Ad Library token refused"


def _norm(text):
    return re.sub(r"[^a-z ]", "", re.sub(r"\b(sir|dame|dr|mp|rt|hon|the)\b", " ", (text or "").lower())).split()


def own_page(page_name, member_name, known_ids, page_id):
    """True when the paying page is the member's own."""
    if page_id and page_id in known_ids:
        return True
    want = _norm(member_name)
    have = _norm(page_name)
    return bool(want) and len(want) >= 2 and want[0] in have and want[-1] in have


def members(conn):
    return conn.execute(
        "SELECT DISTINCT c.member_id, m.name FROM member_contact c JOIN members m ON m.id = c.member_id "
        "WHERE c.kind = 'facebook' ORDER BY c.member_id").fetchall()


def _strip_token(url):
    parts = urllib.parse.urlsplit(url)
    q = [(k, v) for k, v in urllib.parse.parse_qsl(parts.query) if k != "access_token"]
    return urllib.parse.urlunsplit(parts._replace(query=urllib.parse.urlencode(q)))


def ads_for(client, token, name, today):
    q = {"search_terms": '"{0}"'.format(name), "search_type": "KEYWORD_EXACT_PHRASE",
         "ad_reached_countries": '["GB"]', "ad_type": "POLITICAL_AND_ISSUE_ADS", "ad_active_status": "ALL",
         "ad_delivery_date_min": SINCE, "fields": FIELDS, "limit": 100}
    url, out = API + "?" + urllib.parse.urlencode(q), []
    for n in range(MAX_PAGES):
        raw = client.get_bytes(url, FEED, "{0}-{1}-{2}".format(re.sub(r"\W+", "-", name.lower()), today, n),
                               headers={"Authorization": "Bearer " + token})
        data = json.loads(raw.decode("utf-8") or "{}")
        out += data.get("data") or []
        nxt = (data.get("paging") or {}).get("next")
        if not nxt:
            break
        url = _strip_token(nxt)
    return out


def store_ad(conn, mid, ad, tax, wl, today):
    body = " ".join(" ".join(ad.get("ad_creative_bodies") or []).split())
    r = filt.filter_item(tax, wl, body, title="") if body else None
    ours = bool(r and (r.tier == 1 or r.watchlist_hits))
    areas = [a for a in (r.issue_areas if ours else []) if a not in stance.HIDDEN_AREAS]
    spend = ad.get("spend") or {}
    cur = conn.execute(
        "INSERT OR REPLACE INTO mp_ads (ad_id, member_id, page_id, page_name, started, stopped, body, "
        "snapshot_url, spend_lower, spend_upper, bylines, areas, first_seen) VALUES "
        "(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, COALESCE((SELECT first_seen FROM mp_ads WHERE ad_id = ?), ?))",
        (ad.get("id"), mid, ad.get("page_id"), ad.get("page_name"), (ad.get("ad_delivery_start_time") or "")[:10],
         (ad.get("ad_delivery_stop_time") or "")[:10] or None, body[:4000],
         "https://www.facebook.com/ads/library/?id={0}".format(ad.get("id")),
         spend.get("lower_bound"), spend.get("upper_bound"), ad.get("bylines"), json.dumps(areas),
         ad.get("id"), today))
    return cur.rowcount


def run(conn, client, token, tax, wl, today, log=print):
    conn.execute(db.MP_ADS_SQL)
    conn.execute(db.MP_AD_PAGES_SQL)
    if not token:
        log("mp ads: no meta_ad_library_token in config/secrets.yaml: Meta's Ad Library is not read "
            "(see tools/mp_ads.py for how to get one)")
        return None
    known = {}
    for mid, pid in conn.execute("SELECT member_id, page_id FROM mp_ad_pages"):
        known.setdefault(mid, set()).add(pid)
    stored, gaps, people = 0, 0, 0
    for mid, name in members(conn):
        try:
            ads = ads_for(client, token, name, today)
        except (FetchError, ValueError) as exc:
            gaps += 1
            log("  [gap] {0}: {1}: {2}".format(FEED, name, getattr(exc, "cause", exc)))
            if gaps >= 3 and not stored:
                code = getattr(getattr(exc, "cause", None), "code", None)
                log("  [gap] {0}: three failures and nothing read: {1}; stopping".format(
                    FEED, TOKEN_REFUSED + " (HTTP {0}): renew it".format(code) if code in (400, 401, 403)
                    else "the API refuses us"))
                break
            continue
        mine = [a for a in ads if own_page(a.get("page_name"), name, known.get(mid, set()), a.get("page_id"))]
        for a in mine:
            if a.get("page_id"):
                conn.execute("INSERT OR IGNORE INTO mp_ad_pages (member_id, page_id, page_name, first_seen) "
                             "VALUES (?, ?, ?, ?)", (mid, a["page_id"], a.get("page_name"), today))
            stored += store_ad(conn, mid, a, tax, wl, today)
        people += bool(mine)
        conn.commit()
    log("mp ads: {0} ad(s) stored for {1} member(s); {2} gap(s)".format(stored, people, gaps))
    return stored


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--status", action="store_true")
    args = ap.parse_args(argv)
    conn = db.connect(os.path.join(ROOT, "data", "parl-monitor.db"))
    conn.execute(db.MP_ADS_SQL)
    if args.status:
        print(conn.execute("SELECT COUNT(*), COUNT(DISTINCT member_id) FROM mp_ads").fetchone())
        return 0
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    token = (publish.load_secrets().get("meta_ad_library_token") or "").strip()
    client = robots_guard.guard(HttpClient(raw_dir=os.path.join(ROOT, "data", "raw")), FEED)
    run(conn, client, token, tax, wl, datetime.date.today().isoformat())
    return 0


if __name__ == "__main__":
    sys.exit(main())
