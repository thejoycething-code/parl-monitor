"""Government publications for the country editions: /<code>/statements.html.

Christopher, 28 October 2026 ("Start A6"): the UK parity tracker's package
A6. The UK's Statements and publications page (src/statements_page.py) is an
archive, month by month, of what government and Parliament said or published
on our issues. The country editions collect no statements to parliament,
but they do keep their governments' publications on our ground, and this
module draws those with the UK's page_html:

  * gov_docs: laws, regulations, drafts, consultations, press releases and
    publications the editions' government readers keep (every edition);
  * the US Federal Register (us_fr_documents);
  * the Canada Gazette (ca_gazette_items);
  * Hungary's Magyar Közlöny (hu_gazette_entries).

On our issues only (a row with an area; migration-only left out). The text
shown is the source's own (its abstract, excerpt or description), clipped.

    write(site_dir, code, name, conn, labels, today) -> [paths]
"""

from __future__ import annotations

import datetime
import json
import os
import re

from src import statements_page as sp

GROUP = "Government publications"
KINDS = tuple((k, label, GROUP) for k, label in (
    ("law", "Law"), ("regulation", "Regulation"), ("regulation_draft", "Draft regulation"), ("bill_draft", "Draft bill"),
    ("consultation", "Consultation"), ("press_release", "Press release"), ("publication", "Publication"),
    ("notice", "Notice"), ("other", "Other publication")))
KNOWN = {k for k, _l, _g in KINDS}
FR_KINDS = {"rule": "regulation", "proposed rule": "regulation_draft", "notice": "notice", "presidential document": "other"}
HIDDEN = (11,)
CLIP = 500


def _rows(conn, sql, args=()):
    try:
        cur = conn.execute(sql, args)
    except Exception:                                       # noqa: BLE001 - a table this store lacks
        return []
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def _areas(raw):
    try:
        got = json.loads(raw or "[]")
    except (TypeError, ValueError):
        got = [int(x) for x in re.findall(r"\d+", str(raw or ""))]
    got = got if isinstance(got, list) else [got]
    return [a for a in got if a not in HIDDEN] if got and not all(a in HIDDEN for a in got) else []


def _clip(text):
    text = " ".join(re.sub(r"<[^>]+>", " ", text or "").split())
    return text if len(text) <= CLIP else text[:CLIP].rsplit(" ", 1)[0] + "…"


def _entry(day, kind, own_type, title, url, body, areas, text, tier, src, labels):
    day = str(day or "")[:10]
    if not re.match(r"\d{4}-\d{2}-\d{2}$", day):
        return None                                         # never placed in a month it was not published in
    return {"d": day, "k": kind if kind in KNOWN else "other", "t": " ".join((title or "").split()), "u": url or "",
            "dp": " ".join((body or "").split()), "w": "", "h": [], "a": [str(labels.get(a, labels.get(str(a), a))) for a in areas],
            "y": "", "x": _clip(text), "s": 1 if tier == 1 else 0, "src": src, "dt": (own_type or "").replace("_", " ")}


def entries(conn, code, labels):
    from src import country_site
    ccs = country_site.members(code)
    many = len(ccs) > 1
    out = []
    for cc in ccs:
        tag = country_site._cc_name(cc) + " · " if many else ""
        for r in _rows(conn, "SELECT * FROM gov_docs WHERE cc = ?", (cc,)):
            areas = _areas(r["areas"])
            if areas:
                out.append(_entry(r["published"], r["doc_type"], r["doc_type"], r["title"], r["url"], tag + (r["body"] or ""),
                                  areas, r["excerpt"] or r["summary"], r["tier"], "Government", labels))
        if cc == "us":
            for r in _rows(conn, "SELECT * FROM us_fr_documents"):
                areas = _areas(r["areas"])
                if areas:
                    agencies = r["agencies"] or ""
                    try:
                        agencies = "; ".join(a.get("name", "") if isinstance(a, dict) else str(a) for a in json.loads(agencies))
                    except (TypeError, ValueError):
                        pass
                    out.append(_entry(r["publication_date"], FR_KINDS.get((r["doc_type"] or "").lower(), "other"), r["doc_type"],
                                      r["title"], r["html_url"], agencies, areas, r["abstract"] or r["action"], r["tier"],
                                      "Federal Register", labels))
        if cc == "ca":
            for r in _rows(conn, "SELECT * FROM ca_gazette_items"):
                areas = _areas(r["areas"])
                if areas:
                    kind = "regulation_draft" if (r["part"] or "") in ("I", "1") and r.get("comment_until") else "regulation"
                    out.append(_entry(r["date"], kind, r["kind"] or "Gazette item", r["title"], r["url"], r["department"],
                                      areas, r["excerpt"], r["tier"], "Canada Gazette", labels))
        if cc == "hu":
            for r in _rows(conn, "SELECT * FROM hu_gazette_entries"):
                areas = _areas(r["areas"])
                if areas:
                    kind = "law" if "törvény" in (r["type"] or "").lower() else "regulation"
                    out.append(_entry(r["date"], kind, r["type"], r["title"], "", r["issuer"], areas, "",
                                      r["tier"], "Magyar Közlöny", labels))
    # One entry per publication: a gov_docs row that repeats a Federal Register,
    # Gazette or Közlöny entry (same title, same day) gives way to it.
    out = [r for r in out if r]
    kept, seen = [], set()
    for r in sorted(out, key=lambda r: r["src"] == "Government"):
        key = (re.sub(r"[^a-z0-9]+", " ", r["t"].lower()).strip(), r["d"])
        if key in seen:
            continue
        seen.add(key)
        kept.append(r)
    out = kept
    out.sort(key=lambda r: (r["d"], r["t"]), reverse=True)
    return out


def write(site_dir, code, name, conn, labels, today):
    from src import brand, home_page
    path = os.path.join(site_dir, code, "statements.html")
    if os.path.exists(path):
        os.remove(path)
    if conn is None:
        return []
    today = today if isinstance(today, datetime.date) else datetime.date.fromisoformat(str(today)[:10])
    data = entries(conn, code, labels)
    if not data:
        return []
    srcs = sorted({r["src"] for r in data})
    foot = sp.e(("Government publications on our issues this edition's readers have kept ({0}): {1}. No statements to the "
                 "parliament are collected for this edition yet. Every entry is kept because it matched the monitor's issue "
                 "taxonomy; \"broader match\" marks one that matched only a broader term or a watched name. The text shown is the "
                 "source's own, in its language. Migration-only entries are left out, as everywhere on the site.").format(
                     "{0:,}".format(len(data)), ", ".join(srcs)))
    page = sp.page_html(data, today, "Statements and publications · " + sp.e(name), "What government has published on our issues",
                        foot, KINDS, "", labels)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(brand.inject(page), "{0}/statements.html".format(code)))
    return [path]
