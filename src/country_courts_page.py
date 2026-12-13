"""Courts for the country editions: /<code>/courts.html.

Christopher, 28 October 2026 ("Start A5"): the UK parity tracker's package
A5. The UK's Courts page (src/courts_page.py) lists judgments, pending cases
and permission to appeal on our issues, month by month, with a court filter.
Every country edition already stores its top court's decisions on our ground;
this module reads them into the UK page's row shape and draws them with the
UK's page_html:

  * <cc>_rulings (src/courts.py's shared shape): a ruling or an exhortation
    to the legislature is a judgment, a hearing is pending; press notes are
    left out, as in the editions (courts.SHOWN);
  * Canada: ca_judgments (the Supreme Court of Canada), judgments;
  * the US: us_court_cases, an opinion a judgment, a grant of certiorari
    pending;
  * the EU: eu_judgments, the Court of Justice and General Court's
    judgments, the Advocates General's opinions (pending), and the European
    Court of Human Rights' judgments and communicated cases;
  * Germany: de_judgments, the Constitutional Court's pending cases with
    their stage. The Court publishes a stage, never a date, so a German case
    is dated by the day the monitor first listed it, and the page says so.

On our issues only (a row with an area; migration-only left out). The text
shown is the court's own, clipped; nothing is summarised.

    write(site_dir, code, name, conn, labels, today) -> [paths]
"""

from __future__ import annotations

import datetime
import os
import re

from src import courts_page as cp

SHOWN = {"ruling": ("judgment", "Ruling"), "exhortation": ("judgment", "Exhortation to the legislature"),
         "hearing": ("pending", "Hearing"), "challenge": ("pending", "Challenge filed")}
CLIP = 420


def _rows(conn, sql, args=()):
    try:
        cur = conn.execute(sql, args)
    except Exception:                                       # noqa: BLE001 - a table this store lacks
        return []
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def _clip(text):
    text = " ".join((text or "").split())
    return text if len(text) <= CLIP else text[:CLIP].rsplit(" ", 1)[0] + "…"


def _slug(text):
    return re.sub(r"[^a-z0-9]+", "-", (text or "court").lower()).strip("-")[:40] or "court"


def _row(k, court, ncn, day, title, summary, label, url, link, areas, st, case_id="", note="", seen=None):
    if not day and seen:
        day, note = seen, note or "The source gives no date: listed by the monitor " + cp._day(seen)
    return {"k": k, "c": _slug(court), "cn": court, "n": ncn or "", "d": str(day or "")[:10], "t": " ".join((title or "").split()),
            "s": _clip(summary), "sl": label if summary else "", "u": url or "", "ul": link, "a": areas, "st": st,
            "id": case_id or "", "w": note}


def rows(conn, code):
    from src import country_site
    ccs = country_site.members(code)
    many = len(ccs) > 1
    out = []
    for cc in ccs:
        prefix = country_site._cc_name(cc) + " · " if many else ""
        for r in _rows(conn, "SELECT * FROM {0}_rulings".format(cc)):
            if r.get("kind") not in SHOWN:
                continue
            areas = cp._areas(r.get("areas"))
            if not areas:
                continue
            k, st = SHOWN[r["kind"]]
            day = r.get("date") or r.get("first_seen")
            note = "" if r.get("date") else "The source gives no date: listed by the monitor " + cp._day(r.get("first_seen"))
            out.append(_row(k, prefix + (r.get("court") or "Court"), r.get("case_no"), day, r.get("title"),
                            r.get("decision") or r.get("summary"), "The court's own words", r.get("url"), "The ruling", areas, st,
                            note=note))
        if cc == "ca":
            for r in _rows(conn, "SELECT * FROM ca_judgments"):
                areas = cp._areas(r.get("areas"))
                if areas:
                    out.append(_row("judgment", "Supreme Court of Canada", r.get("citation"), r.get("date"), r.get("title"),
                                    r.get("headnote") or r.get("excerpt"), "Headnote" if r.get("headnote") else "Passage from the judgment",
                                    r.get("url"), "Read the judgment", areas, "Judgment", seen=r.get("first_seen")))
        if cc == "us":
            for r in _rows(conn, "SELECT * FROM us_court_cases"):
                areas = cp._areas(r.get("areas"))
                if not areas:
                    continue
                grant = r.get("kind") == "grant"
                out.append(_row("pending" if grant else "judgment", "Supreme Court of the United States",
                                r.get("citation") or r.get("docket"), r.get("decided"), r.get("case_name") or r.get("title"),
                                r.get("summary"), "The Court's summary", r.get("url") or r.get("order_url"),
                                "The order" if grant else "The opinion", areas, "Certiorari granted" if grant else "Opinion",
                                seen=r.get("first_seen")))
        if cc == "eu":
            for r in _rows(conn, "SELECT * FROM eu_judgments"):
                areas = cp._areas(r.get("areas"))
                kind = r.get("doc_type") or ""
                if not areas or kind == "PR":
                    continue
                echr = "hudoc.echr" in (r.get("url") or "") or kind in ("HEJUD", "HECOM", "CLIN") or \
                    kind.startswith(("Resolution", "Committee"))
                court = "European Court of Human Rights" if echr else ("General Court" if kind.startswith("General") else "Court of Justice of the EU")
                pending = kind in ("AG opinion", "CLIN", "HECOM")
                advisory = (r.get("case_name") or "").lower().startswith("advisory opinion")
                st = {"AG opinion": "Advocate General's opinion", "CLIN": "Communicated case", "HECOM": "Communicated case",
                      "HEJUD": "Judgment", "Resolution - Execution": "Execution resolution", "CJEU judgment": "Judgment",
                      "CJEU": "Judgment", "General Court judgment": "Judgment"}.get(
                          kind, kind or ("Advisory opinion" if advisory else "Decision"))
                said = r.get("conclusion") or ""
                if said.lower().startswith("found by search term"):
                    said = ""                               # the collector's own note, not the court's words
                out.append(_row("pending" if pending else "judgment", court, r.get("app_no"), r.get("date"), r.get("case_name"),
                                said, "The conclusion", r.get("url"), "The document", areas, st, seen=r.get("first_seen")))
        if cc == "de":
            for r in _rows(conn, "SELECT * FROM de_judgments"):
                areas = cp._areas(r.get("areas"))
                if areas:
                    out.append(_row("pending", "Bundesverfassungsgericht", r.get("case_no"), r.get("first_seen"), r.get("subject"),
                                    "", "", r.get("url"), "The case", areas, (r.get("stage") or "Pending").strip(),
                                    note="Stage: " + (r.get("stage") or "not published") + " (listed by the monitor " +
                                    cp._day(r.get("first_seen")) + "; the Court publishes no date)"))
    # A row no source dates at all cannot be placed in a month: left out, never given a guessed date.
    return sorted((r for r in out if re.match(r"\d{4}-\d{2}-\d{2}$", r["d"])),
                  key=lambda r: (str(r["d"]), r.get("n") or ""), reverse=True)


def write(site_dir, code, name, conn, labels, today):
    from src import brand, home_page
    path = os.path.join(site_dir, code, "courts.html")
    if os.path.exists(path):
        os.remove(path)
    if conn is None:
        return []
    data = rows(conn, code)
    if not data:
        return []
    for r in data:
        r["ar"] = ", ".join(str(labels.get(a, labels.get(str(a), a))) for a in r.pop("a"))
    groups, seen = [], set()
    for r in sorted(data, key=lambda r: r["cn"]):
        if r["c"] not in seen:
            seen.add(r["c"])
            groups.append((r["c"], r["cn"]))
    counts = [("", len(data), "cases on our issues"), ("judgment", sum(r["k"] == "judgment" for r in data), "decisions"),
              ("pending", sum(r["k"] == "pending" for r in data), "pending")]
    side = ('<div class="ct-panel"><h3>What is here</h3><p class="ct-s" style="margin:0"><b>Decisions</b>: rulings, judgments and '
            'opinions on our issues this edition\'s court collectors stored, with any exhortation a court addressed to the legislature. '
            '<b>Pending</b>: cases heard, listed, granted review or awaiting judgment. Each court is a filter above. ' +
            ('The German Constitutional Court publishes a stage, never a date: its cases are dated by when the monitor first listed them. '
             if any(r["cn"] == "Bundesverfassungsgericht" for r in data) else "") +
            '</p></div></div></div>'
            '<p class="ct-foot">Every summary is the court\'s own words, in its own language, clipped: the decision\'s operative words, '
            'the court\'s summary or headnote, or the passage the monitor classified. Nothing is summarised by AI. Migration-only cases '
            'are left out, as everywhere on the site.</p>')
    page = cp.page_html(data, "Courts · " + cp.e(name), side, groups, counts, "No court case on our issues is stored yet.")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(brand.inject(page), "{0}/courts.html".format(code)))
    return [path]
