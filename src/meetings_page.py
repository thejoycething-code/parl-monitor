"""/meetings.html: ministers' meetings with groups on our issues (G2, 22 November 2026).

    from src import meetings_page
    meetings_page.build(site_dir, conn)

From ministerial_meetings (tools/ministers_meetings.py): newest first, the
other side flagged, each linked to the department's GOV.UK release.
Staff only, like the rest of the site.
"""

from __future__ import annotations

import html
import json
import os

CSS = """
.mt { max-width:62rem; } .mt table { border-collapse:collapse; width:100%; font-size:.9rem; }
.mt th, .mt td { text-align:left; padding:.45rem .5rem; border-bottom:1px solid #E6E8EB; vertical-align:top; }
.mt .tag { display:inline-block; font:700 .68rem Roboto,sans-serif; border-radius:999px; padding:.15rem .45rem; margin-right:.2rem; }
.mt .other { background:#FDE2E1; color:#8A1C14; } .mt .ours { background:#E3F0E6; color:#1E5B2E; }
.mt .s { color:#6B7178; font-size:.82rem; } .mt .tw { overflow-x:auto; }
"""


def e(text):
    return html.escape("" if text is None else str(text), quote=True)


def rows(conn, limit=300):
    try:
        got = conn.execute(
            "SELECT date, department, minister, organisation, purpose, groups, url FROM ministerial_meetings "
            "ORDER BY COALESCE(date, '') DESC, department LIMIT ?", (limit,)).fetchall()
    except Exception:                                       # noqa: BLE001
        return []
    out = []
    for date, dept, minister, org, purpose, groups, url in got:
        try:
            g = json.loads(groups or "[]")
        except ValueError:
            g = []
        out.append({"date": date, "dept": dept, "minister": minister, "org": org, "purpose": purpose,
                    "groups": g, "url": url})
    return out


def render(items):
    from src import brand
    other = sum(1 for r in items if any(s == "other" for _n, s in r["groups"]))
    trs = "".join(
        "<tr><td>{0}</td><td>{1}<br><span class='s'>{2}</span></td><td>{3}{4}</td><td>{5}</td>"
        "<td><a href='{6}' target='_blank' rel='noopener'>Release ↗</a></td></tr>".format(
            e(r["date"] or ""), e(r["minister"]), e(r["dept"]),
            "".join("<span class='tag {0}'>{1}{2}</span>".format(
                "other" if s == "other" else "ours", "Other side: " if s == "other" else "", e(n)) for n, s in r["groups"]),
            ("<br>" if r["groups"] else "") + e(r["org"]), e(r["purpose"]), e(r["url"]))
        for r in items)
    body = ('<div class="mt"><p class="s">{0} meeting{1} on our issues in the departments\' quarterly releases, '
            '{2} with the other side. Departments publish a quarter or more after the meetings.</p>'.format(
                len(items), "" if len(items) == 1 else "s", other) +
            ('<div class="tw"><table><tr><th>Date</th><th>Minister</th><th>Who</th><th>Purpose</th><th></th></tr>' + trs +
             '</table></div>' if items else '<p>No meeting on our issues in the releases read so far.</p>') +
            '<p class="s">From GOV.UK\'s "ministers\' gifts, hospitality, travel and meetings" releases, read each Sunday '
            '(tools/ministers_meetings.py). A meeting is listed when it names a group on our issues or its purpose is on '
            'our ground.</p></div>')
    doc = ("<!doctype html><html lang=\"en-GB\"><head><meta charset=\"utf-8\">"
           "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>Ministers' meetings · CitizenGO staff</title>"
           "<link href=\"https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&display=swap\" rel=\"stylesheet\">"
           "<style>body{font-family:Roboto,-apple-system,'Segoe UI',sans-serif;color:#20242a;margin:0}/*__BRAND_CSS__*/" + CSS +
           "</style></head><body>" + brand.header("Ministers' meetings", "Who has the government's ear on our issues") +
           body + "</body></html>")
    return brand.inject(doc)


def build(site_dir, conn):
    from src import home_page
    items = rows(conn)
    path = os.path.join(site_dir, "meetings.html")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(render(items), "meetings.html"))
    return path, len(items)
