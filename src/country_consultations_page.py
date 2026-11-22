"""Consultations and calls for evidence for the country editions: /<code>/consultations.html.

Christopher, 28 October 2026 ("Start A2"): the UK parity tracker's package
A2. The UK page (src/consultations_page.py) lists what is open for comment on
our issues, closing soonest first, with the closed of the last 60 days
behind a fold. Each country edition already stores the same kind of thing;
this module reads it, in the UK's entry shape, and draws it with the UK's
own page_html:

  * gov_docs drafts and consultations (doc_type consultation,
    regulation_draft or bill_draft): a government text put out for comment;
  * sec_leg instruments with a comment period (deadline_kind
    comment_closes), unless the same text is already a gov_docs row
    (its refs carry the gov_docs id);
  * country_petitions rows of kind "consultation" (Switzerland's
    Vernehmlassungen, Austria's Begutachtungen, Poland's and Colombia's
    public consultations, ...);
  * the EU's own eu_consultations (Have your say).

On our issues only, as the UK: a row with no area is left out (a watched
country_petitions row stays), and so is a migration-only one. Nothing is
summarised: the text shown is the source's own summary, clipped.

    write(site_dir, code, conn, labels, today) -> [paths]
"""

from __future__ import annotations

import datetime
import json
import os

from src import consultations_page as cp

DRAFT_TYPES = ("consultation", "regulation_draft", "bill_draft")
GROUPS = (("government", "Drafts out for comment"), ("regulations", "Draft regulations"), ("public", "Public consultations"),
          ("eu", "European Commission"))


def _members(code):
    from src import country_site
    return country_site.members(code)


def _rows(conn, sql, args=()):
    try:
        cur = conn.execute(sql, args)
    except Exception:                                       # noqa: BLE001 (a table not in this store)
        return []
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def _kind(doc_type, title):
    if doc_type == "bill_draft":
        return "Draft bill"
    if doc_type == "regulation_draft":
        return "Draft regulation"
    return cp._kind(title)


def _named(areas, labels):
    return [str(labels.get(a, labels.get(str(a), a))) for a in areas]


def entries(conn, code, labels):
    """Every entry for the edition, one per link, in consultations_page's shape."""
    out, seen = [], set()

    def add(row):
        if row["key"] and row["key"] in seen:
            return
        seen.add(row["key"])
        row["a"] = _named(row["a"], labels)
        del row["key"]
        out.append(row)
    for cc in _members(code):
        gov_ids = set()
        for r in _rows(conn, "SELECT * FROM gov_docs WHERE cc = ? AND doc_type IN ({0})".format(",".join("?" * len(DRAFT_TYPES))),
                       (cc,) + DRAFT_TYPES):
            gov_ids.add(str(r["doc_id"]))
            areas = cp._areas(r["areas"])
            if not areas:
                continue
            add(cp._entry(cp._key(r["url"]) or "gov:" + str(r["doc_id"]), r["title"], r["url"], r["body"] or "Government",
                          "government", _kind(r["doc_type"], r["title"]), areas, r["published"], r["closing_date"],
                          cp._plain(r["excerpt"] or r["summary"]), r["tier"], r["source"] or "gov_docs", seen=r["last_seen"]))
        for r in _rows(conn, "SELECT * FROM sec_leg WHERE cc = ? AND deadline_kind = 'comment_closes'", (cc,)):
            refs = {str(x).split(":", 1)[-1] for x in _loads(r["refs"])} | {str(x) for x in _loads(r["refs"])}
            areas = cp._areas(r["areas"])
            if not areas or refs & gov_ids:
                continue
            add(cp._entry(cp._key(r["url"]) or "sec:" + r["inst_id"], r["title"], r["url"], r["body"] or "Government",
                          "regulations", r["kind"] or "Draft regulation", areas, r["stage_date"], r["deadline"],
                          cp._plain(r["status"]), r["tier"], r["source"] or "sec_leg", seen=r["last_seen"]))
        for r in _rows(conn, "SELECT * FROM country_petitions WHERE cc = ? AND kind = 'consultation'", (cc,)):
            areas = cp._areas(r["areas"])
            if not areas and not _loads(r.get("watch_keys")):
                continue
            add(cp._entry(cp._key(r["url"]) or "cp:" + str(r["item_id"]), r["title"], r["url"], r.get("body") or "Public consultation",
                          "public", "Consultation", areas, r.get("opened"), r.get("closes"), cp._plain(r.get("status")),
                          None, r.get("source") or "country_petitions", seen=r.get("last_seen")))
        if cc == "eu":
            for r in _rows(conn, "SELECT * FROM eu_consultations"):
                areas = cp._areas(r["areas"])
                if not areas:
                    continue
                add(cp._entry(cp._key(r["url"]) or "eu:" + str(r["key"]), r["title"], r["url"], "European Commission", "eu",
                              "Call for evidence" if "evidence" in (r["stage"] or "").lower() else "Consultation", areas,
                              r["opened"], r["closes"], cp._plain(r["summary"]), r["tier"], "Have your say", seen=r["last_seen"]))
    return out


def _loads(raw):
    if isinstance(raw, list):
        return raw
    try:
        got = json.loads(raw or "[]")
    except (TypeError, ValueError):
        return []
    return got if isinstance(got, list) else []


def clear(site_dir, code):
    path = os.path.join(site_dir, code, "consultations.html")
    if os.path.exists(path):
        os.remove(path)


def write(site_dir, code, name, conn, labels, today):
    """Write /<code>/consultations.html; [] (and no page, so no sidebar link)
    when the edition has no consultation on our issues, open or closed in the
    last 60 days."""
    from src import brand, home_page
    clear(site_dir, code)
    if conn is None:
        return []
    today = today if isinstance(today, datetime.date) else datetime.date.fromisoformat(str(today)[:10])
    cut = (today - datetime.timedelta(days=cp.RECENT_DAYS)).isoformat()
    rows = [r for r in entries(conn, code, labels) if not r["cl"] or r["cl"] >= cut]
    if not rows:
        return []
    asof = max([r["ls"] for r in rows if r["ls"]] or [today.isoformat()])
    foot = ("Open government drafts, draft regulations and public consultations on our issues in this edition's store, "
            "closing soonest first: government texts put out for comment, secondary legislation with a comment period, "
            "consultations the parliament or government lists, and for the EU the Commission's Have your say. Countdowns "
            "are worked out from today's date; under 7 days is red. Where a source gives no closing date the card says so. "
            "Closed recently covers the last {0} days. Titles and summaries are the source's own, in its language; "
            "migration-only entries are left out, as across the site.").format(cp.RECENT_DAYS)
    page = cp.page_html(rows, asof, GROUPS, "", cp.e(foot), "Consultations · " + name)
    path = os.path.join(site_dir, code, "consultations.html")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(brand.inject(page), "{0}/consultations.html".format(code)))
    return [path]
