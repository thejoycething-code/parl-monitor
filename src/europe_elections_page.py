"""Elections for the EU and 13 European editions: /<cc>/elections.html, in the UK page's layout.

29 October 2026 (Chris: "fill all gaps we can"). One page writer for eu, de,
fr, es, it, pt, nl, be, at, ch, pl, sk, hr and hu, driven by one hand-kept
file, config/europe_elections.yaml. Each page has three sections:

  1. Coming up: the next national election. A polling day a decree has set
     (Spain's Real Decreto 806/2026) or the law fixes (Switzerland's
     second-last Sunday in October) gets a date and a countdown; a window the
     law fixes from checked dates (Germany's 46-48 months, Poland's 30 days)
     shows both ends; anything else shows the latest the law allows, to the
     month or season, never a day.
  2. Last election: polling day(s) and the official results page.
  3. The rules: term, polling day, early elections, by-elections, each with
     its article and where and when it was read.

Nothing is guessed: a fact the config marks `tbc` (its official text could
not be read from the Mac Mini, or was not read yet) carries a "to be
confirmed" badge with the reason. No store table: results data are not
collected here (the constituency work does that later).

    write(site_dir, code, name, conn, today) -> [paths]
"""

from __future__ import annotations

import datetime
import os

import yaml

from src import elections_page as ep

e = ep.e
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(ROOT, "config", "europe_elections.yaml")
KINDS = ("called", "fixed", "window", "due")
LABEL = {"called": "Called", "fixed": "Fixed by law", "window": "Window set by law", "due": "Due by law"}

CSS = """
.eu-tbc { font:700 .64rem/1 Roboto, sans-serif; letter-spacing:.04em; text-transform:uppercase; padding:.28rem .45rem;
  border-radius:999px; background:#FFF3CD; color:#7A5B00; white-space:nowrap; cursor:help; }
.eu-ok { font-size:.76rem; color:#1B5E31; } .eu-why { display:block; font-size:.76rem; color:#7A5B00; margin-top:.2rem; }
.el-c.eu-next { grid-template-columns:4.4rem minmax(0,1fr); max-width:52rem; }
.el-d.eu-win { font-size:.66rem; }
"""


def load(path=CONFIG):
    with open(path, encoding="utf-8") as handle:
        return (yaml.safe_load(handle) or {}).get("editions") or {}


def _iso(v):
    if isinstance(v, datetime.date):
        return v.isoformat()
    return str(v)[:10] if v else None


def _check(item):
    """'checked' or 'to be confirmed' for one fact, with the reason."""
    if item.get("tbc"):
        return ('<span class="eu-tbc" title="{0}">to be confirmed</span><span class="eu-why">{0}</span>'.format(e(item["tbc"])))
    if item.get("checked"):
        return '<span class="eu-ok">✓ {0}</span>'.format(e(item["checked"]))
    return '<span class="eu-tbc">to be confirmed</span>'


def when(item):
    """'23 Feb 2025', '6 Jun 2024 – 9 Jun 2024', 'April 2026' or ''."""
    if item.get("date"):
        return ep._day(_iso(item["date"]))
    if item.get("from") and item.get("to"):
        return "{0} – {1}".format(ep._day(_iso(item["from"])), ep._day(_iso(item["to"])))
    return item.get("month") or item.get("by") or ""


def tbc_count(ed):
    facts = list(ed.get("last") or []) + [ed.get("next") or {}] + list(ed.get("rules") or [])
    return sum(1 for f in facts if f.get("tbc") or not f.get("checked"))


def next_card(nx, today):
    kind = nx.get("kind")
    d = _iso(nx.get("date"))
    if kind in ("called", "fixed") and d:
        box = '<div class="el-d">{0}<b>{1}</b>{2}</div>'.format(e(ep._day(d)[-8:-5]), e(d[8:10].lstrip("0")), e(d[:4]))
        cd = '<span class="el-cd" data-cd="{0}">{1}</span>'.format(e(d), e(ep._day(d)))
    elif kind == "window" and nx.get("from") and nx.get("to"):
        f, t = _iso(nx["from"]), _iso(nx["to"])
        box = '<div class="el-d eu-win">from<b>{0}</b>{1}</div>'.format(e(ep._day(f, False)), e(f[:4]))
        cd = ('<span class="el-mu">between</span> {0} <span class="el-mu">and</span> {1} · <span class="el-mu">window opens</span> '
              '<span class="el-cd" data-cd="{2}">{0}</span>').format(e(ep._day(f)), e(ep._day(t)), e(f))
    else:
        box = '<div class="el-d eu-win">due by<b>{0}</b></div>'.format(e((nx.get("by") or "?").split(" ")[-1]))
        cd = '<span class="el-mu">due by</span> <b>{0}</b>'.format(e(nx.get("by") or "a date not yet confirmed"))
    link = ' · <a href="{0}" target="_blank" rel="noopener">decree ↗</a>'.format(e(nx["url"])) if nx.get("url") else ""
    return ('<div class="el-c eu-next" data-k="{0}" style="border-left-color:#4285f4">{1}<div><div class="k">{2}</div>'
            '<div class="t">{3}</div><div class="w">{4}</div><div class="m">{5}{6}</div><div class="m">{7}</div></div></div>').format(
        e(kind or ""), box, e(LABEL.get(kind, "Next")), e(nx.get("name") or "Next election"), e(nx.get("text") or ""), cd, link,
        _check(nx))


def page_html(code, ed, name, today):
    from src import brand
    t = today.isoformat()
    nx = ed.get("next") or {}
    last = ed.get("last") or []
    rules = ed.get("rules") or []
    polls = [x for x in last if x.get("results_url") or x.get("month")] or last
    latest = polls[0] if polls else {}
    kind = nx.get("kind")
    if kind in ("called", "fixed") and nx.get("date"):
        k1 = '<b>{0}</b><span>{1}: <span class="el-cd" data-cd="{2}"></span></span>'.format(
            e(ep._day(_iso(nx["date"]))), e(LABEL[kind]), e(_iso(nx["date"])))
    elif kind == "window" and nx.get("from"):
        k1 = '<b>{0} – {1}</b><span>window set by law for the next election</span>'.format(
            e(ep._day(_iso(nx["from"]), False)), e(ep._day(_iso(nx["to"]))))
    else:
        k1 = '<b>{0}</b><span>next election due by</span>'.format(e(nx.get("by") or "not confirmed"))
    n_tbc = tbc_count(ed)
    kpis = ('<div class="el-kpis"><div>{0}</div><div><b>{1}</b><span>last election: {2}</span></div>'
            '<div><b>{3}</b><span>rules read in the official text</span></div><div><b>{4}</b><span>facts still to be confirmed</span></div></div>').format(
        k1, e(when(latest) or "?"), e(latest.get("name") or ""), sum(1 for r in rules if r.get("checked") and not r.get("tbc")), n_tbc)

    sec1 = ('<section class="el-sec" id="coming-up"><h2>Coming up</h2><p class="el-lede">The next election to the {0}. A polling day '
            'is shown only where a decree has set it or the law fixes it; a window only where the law fixes one from dates we have '
            'read; otherwise the latest the law allows. The countdown is worked out in your browser.</p>'
            '<div class="el-list" id="el-up" style="grid-template-columns:1fr">{1}</div></section>').format(
        e(ed.get("chamber") or name), next_card(nx, today))

    rows = "".join(
        '<tr><td><b>{0}</b></td><td>{1}</td><td>{2}</td><td>{3}</td></tr>'.format(
            e(x.get("name") or ""), e(when(x)),
            '<a href="{0}" target="_blank" rel="noopener">{1} ↗</a>'.format(e(x["results_url"]), e(x.get("results_label") or "results"))
            if x.get("results_url") else '<span class="el-mu">–</span>', _check(x)) for x in last)
    sec2 = ('<section class="el-sec" id="results"><h2>Last election</h2><p class="el-lede">The last national election and the '
            'official results page. Results are linked, not collected here.</p><div class="el-wrap"><table class="el">'
            '<tr><th>Election</th><th>Polling day</th><th>Official results</th><th>Checked</th></tr>' + rows + '</table></div></section>')

    rrows = "".join(
        '<tr><td><b>{0}</b></td><td>{1}</td><td>{2}</td><td>{3}</td></tr>'.format(
            e(r.get("topic") or ""), e(r.get("text") or ""),
            '<a href="{0}" target="_blank" rel="noopener">{1} ↗</a>'.format(e(r["url"]), e(r.get("basis") or "text")) if r.get("url")
            else e(r.get("basis") or ""), _check(r)) for r in rules)
    sec3 = ('<section class="el-sec" id="rules"><h2>The rules</h2><p class="el-lede">The term, how polling day is set, early '
            'elections and by-elections, each with its article and where we read it. "To be confirmed" marks a rule whose '
            'official text we could not read yet, and why.</p><div class="el-wrap"><table class="el">'
            '<tr><th>Topic</th><th>Rule</th><th>Basis</th><th>Checked</th></tr>' + rrows + '</table></div></section>') if rules else ""

    return ("<!doctype html><html lang=\"en-GB\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>Elections · CitizenGO staff</title>"
            "<link href=\"https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&display=swap\" rel=\"stylesheet\">"
            "<style>body{font-family:Roboto,-apple-system,'Segoe UI',sans-serif;color:#20242a;margin:0}/*__BRAND_CSS__*/" + ep.CSS + CSS +
            "</style></head><body>" +
            brand.header("Elections · " + e(name) + " · as of " + e(ep._day(t)), "Elections") + kpis +
            '<nav class="el-nav"><a href="#coming-up">Coming up</a><a href="#results">Last election</a>'
            + ('<a href="#rules">The rules</a>' if rules else "") + '</nav>' + sec1 + sec2 + sec3 +
            '<p class="el-foot">Kept by hand in config/europe_elections.yaml from the official legal texts and election '
            'authorities\' pages named beside each fact, read on the dates shown. Nothing is guessed: a date or rule we could '
            'not read in an official source is marked "to be confirmed". An early election can change any "due by" date.</p>'
            "<script>" + ep.JS + "</script></body></html>")


def write(site_dir, code, name, conn, today, config=None):
    """Write /<code>/elections.html for a configured edition; [] for any other."""
    from src import brand, home_page
    eds = load() if config is None else config
    ed = eds.get(code)
    if not ed or (ed.get("next") or {}).get("kind") not in KINDS:
        return []
    today = today if isinstance(today, datetime.date) else datetime.date.fromisoformat(str(today)[:10])
    path = os.path.join(site_dir, code, "elections.html")
    page = page_html(code, ed, name, today)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(brand.inject(page), "{0}/elections.html".format(code)))
    return [path]
