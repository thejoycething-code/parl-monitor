"""The Debate packs area of the staff site: a library of every key debate's pack.

Christopher, 20 October 2026, picking page A of docs mock-up round 2 ("Just
UK focused for now"): the sidebar's "Debate packs" link opens a library with
one row per pack in data/packs/, newest first, showing what each pack holds
(round-up, report, videos, quotes, social) and where its onside check is up
to. Packs from other countries (de-, it- folders) are left out for now.

    write(site_dir) -> path of site_dir/debate-packs.html

Read only on data/packs/: the pack's .md and .json files are tracked in git,
its clips are not (they live on Drive), so "Videos" is read from the cut
notes a video build leaves behind (social-cut.md, final-cuts.md).
"""

from __future__ import annotations

import datetime
import glob
import html
import json
import os
import re
import shutil

from src import brand

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACKS = os.path.join(ROOT, "data", "packs")
UK_DIR = re.compile(r"^\d{4}-\d{2}-\d{2}-")          # country packs carry a code first (de-2026-…)

# What a pack can hold, in the order the library shows it: (label, files that mean it's there).
PARTS = (
    ("Round-up", ("roundup.md",)),
    ("Report", ("article.md", "report.md")),
    ("Videos", ("social-cut.md", "final-cuts.md", "speeches-cut.md")),
    ("Quotes", ("quotes.md",)),
    ("Social", ("social.md",)),
)
_WHO = re.compile(r"\*\*Who spoke:\*\*\s*(\d+) (?:members?|speakers?), (\d+) contributions?")


def place(house, location):
    """Where a debate sat, as staff say it (debate packs item 9, 20 October
    2026): 'Commons Chamber', 'Commons · Westminster Hall', 'Lords · Grand
    Committee'. Packs made before pack.json kept a location show the House."""
    house = house or ""
    if not location:
        return house
    if location.startswith(house):
        return location
    return "{0} · {1}".format(house, location) if house else location


def _area_names():
    try:
        from src import intel
        return intel.area_names(os.path.join(ROOT, "config", "taxonomy.yaml"))
    except Exception:                                   # noqa: BLE001
        return {}


def short_area(name):
    """'Parental rights education' -> 'Parental rights', as on the 5CA."""
    name = re.split(r",| and ", name or "")[0].strip()
    return {"Parental rights education": "Parental rights", "Marriage family": "Marriage and family",
            "Gender medicine children": "Gender medicine", "Surrogacy embryology": "Surrogacy",
            "Sex based rights": "Sex-based rights", "Free speech": "Free speech"}.get(name, name)


def onside(checklist_text):
    """(yes, no, blank) counts of a checklist's ONSIDE: lines."""
    marks = re.findall(r"^ONSIDE:[ \t]*(\S*)", checklist_text or "", re.M)
    yes = sum(1 for m in marks if m.lower() == "yes")
    no = sum(1 for m in marks if m.lower() == "no")
    return yes, no, len(marks) - yes - no


def _read(path):
    try:
        with open(path, encoding="utf-8") as handle:
            return handle.read()
    except OSError:
        return ""


def pack(folder, names=None):
    """One pack folder -> the row the library shows, or None when it has no pack.json."""
    try:
        with open(os.path.join(folder, "pack.json"), encoding="utf-8") as handle:
            meta = json.load(handle)
    except (OSError, ValueError):
        return None
    names = _area_names() if names is None else names
    roundup = _read(os.path.join(folder, "roundup.md"))
    who = _WHO.search(roundup)
    yes, no, blank = onside(_read(os.path.join(folder, "checklist.md")))
    speakers = meta.get("speakers") or []
    return {
        "slug": os.path.basename(folder.rstrip(os.sep)),
        "title": meta.get("title") or "",
        "house": meta.get("house") or "",
        "place": place(meta.get("house"), meta.get("location")),
        "date": meta.get("date") or "",
        "areas": [short_area(names[a]) for a in (meta.get("areas") or []) if a in names and a != 11],
        "speakers": int(who.group(1)) if who else len(speakers),
        "contributions": int(who.group(2)) if who else None,
        "yes": yes, "no": no, "blank": blank,
        "parts": [label for label, files in PARTS if any(os.path.exists(os.path.join(folder, f)) for f in files)],
    }


def packs(root=PACKS):
    """UK packs, newest first."""
    names = _area_names()
    out = [pack(f, names) for f in sorted(glob.glob(os.path.join(root, "*", "")))
           if UK_DIR.match(os.path.basename(f.rstrip(os.sep)))]
    out = [p for p in out if p]
    return sorted(out, key=lambda p: (p["date"], p["slug"]), reverse=True)


def _day(date):
    try:
        return datetime.date.fromisoformat(date).strftime("%-d %b")
    except ValueError:
        return date


def _check(p):
    """Onside is scored by the tools (vote, else stance pass), never left to a person."""
    if p["yes"] or p["no"]:
        return '<span class="pill ok">{0} onside</span>'.format(p["yes"])
    return '<span class="pill">Not scored yet</span>'


def _areas(areas, shown=3):
    """At most three issues, then "+n more" (a debate like Rejoining the EU
    touches all thirteen)."""
    if not areas:
        return '<span class="mu">None of ours</span>'
    more = len(areas) - shown
    return html.escape(", ".join(areas[:shown])) + (
        ' <span class="mu" title="{0}">+{1} more</span>'.format(html.escape(", ".join(areas[shown:]), quote=True), more) if more > 0 else "")


def _row(p):
    e = html.escape
    parts = "".join('<span class="{0}">{1}</span>'.format("on" if label in p["parts"] else "", label) for label, _ in PARTS)
    where = p["place"] + (" · {0} contributions".format(p["contributions"]) if p["contributions"] else "")
    return ('<tr data-check="{check}" data-areas="{areas}">'
            '<td class="d">{day}</td>'
            '<td class="t"><a href="/debate-packs/{slug}.html"><b>{title}</b></a><span>{where}</span></td>'
            '<td class="ar">{area_list}</td>'
            '<td class="n">{speakers}</td>'
            '<td>{pill}</td>'
            '<td><div class="ic">{parts}</div></td></tr>').format(
        check="todo" if p["blank"] else "done", areas=e("|".join(p["areas"]), quote=True),
        day=e(_day(p["date"])), title=e(p["title"]), where=e(where), slug=e(p["slug"], quote=True),
        area_list=_areas(p["areas"]),
        speakers=p["speakers"], pill=_check(p), parts=parts)


CSS = """
.dp-lede { color:#5F6670; max-width:46rem; margin:-.4rem 0 1rem; font-size:.92rem; }
.dp-latest { display:flex; flex-wrap:wrap; justify-content:space-between; gap:.8rem; align-items:center; background:#fff;
  border:2px solid var(--blue, #4285f4); border-radius:16px; padding:.9rem 1.1rem; margin-bottom:1rem; }
.dp-latest .k { font:700 .7rem Roboto, sans-serif; letter-spacing:.12em; text-transform:uppercase; color:#4285f4; }
.dp-latest b { display:block; font-size:1.05rem; color:#20242a; }
.dp-latest small { color:#5F6670; }
.dp-filters { display:flex; flex-wrap:wrap; gap:.4rem; align-items:center; margin-bottom:.8rem; }
.dp-filters button, .dp-filters select { border:1.5px solid #D6E4FD; border-radius:999px; padding:.35rem .8rem; font:700 .8rem Roboto, sans-serif;
  color:#4285f4; background:#fff; cursor:pointer; }
.dp-filters button.on { background:#4285f4; color:#fff; border-color:#4285f4; }
.dp-wrap { background:#fff; border-radius:16px; box-shadow:0 1px 3px #2B2F3314; overflow-x:auto; }
table.dp { border-collapse:collapse; width:100%; font-size:.88rem; min-width:46rem; }
.dp th { font:700 .66rem Roboto, sans-serif; letter-spacing:.08em; text-transform:uppercase; color:#8A9097; text-align:left; padding:.7rem .8rem; border-bottom:1px solid #E3E8F0; }
.dp td { padding:.75rem .8rem; border-bottom:1px solid #EEF1F6; vertical-align:middle; }
.dp tr:last-child td { border-bottom:0; }
.dp td.d { font:700 .8rem "Roboto Mono", ui-monospace, monospace; color:#5F6670; white-space:nowrap; }
.dp td.t b { display:block; color:#20242a; }
.dp td.t a, .dp-latest a { text-decoration:none; } .dp td.t a:hover b, .dp-latest a:hover b { color:#2F6FE0; text-decoration:underline; }
.dp td.t span, .dp .mu { color:#8A9097; font-size:.78rem; }
.dp td.n { font-variant-numeric:tabular-nums; }
.pill { display:inline-block; font:700 .7rem/1 Roboto, sans-serif; padding:.35rem .55rem; border-radius:999px; background:#EEF1F6; color:#5F6670; white-space:nowrap; }
.pill.ok { background:#DFF3E5; color:#1E6B34; } .pill.todo { background:#FFF3CD; color:#7A5B00; }
.ic { display:flex; flex-wrap:wrap; gap:.25rem; max-width:15rem; }
.dp td.ar { max-width:16rem; }
.ic span { font:700 .66rem/1 Roboto, sans-serif; padding:.3rem .4rem; border-radius:5px; background:#F1F3F6; color:#A3AAB3; }
.ic span.on { background:#E8F0FE; color:#2F6FE0; }
.dp-empty { padding:1.2rem; color:#5F6670; }
.dp-foot { color:#8A9097; font-size:.78rem; margin-top:.8rem; }
"""

SCRIPT = """
(function(){
  var rows = [].slice.call(document.querySelectorAll('table.dp tbody tr')), mode = 'all', area = '';
  function show(){ var n = 0; rows.forEach(function(r){
      var ok = (mode === 'all' || r.dataset.check === mode) && (!area || r.dataset.areas.split('|').indexOf(area) >= 0);
      r.hidden = !ok; if (ok) n++; });
    document.getElementById('dp-n').textContent = n + (n === 1 ? ' pack' : ' packs'); }
  [].forEach.call(document.querySelectorAll('.dp-filters button'), function(b){ b.onclick = function(){
    mode = b.dataset.m; [].forEach.call(document.querySelectorAll('.dp-filters button'), function(x){ x.classList.toggle('on', x === b); }); show(); }; });
  document.getElementById('dp-area').onchange = function(){ area = this.value; show(); };
})();
"""


# Christopher, 24 October 2026 (packs mock-ups, round 3): the library keeps the
# live-today tile, quote search and Coming up as a five-day calendar (a weekend
# column only in a week something sits then), shows the packs as cards with a
# frame of the footage (3A), each with its with-us bar (4A), ticks for what is
# ready that open that part (5A), one main issue with the rest as "also
# mentioned" (6A), and, last, who spoke for us and against across packs (8B).

PART_TAB = {"Round-up": "summary", "Report": "report", "Videos": "video", "Quotes": "quotes", "Social": "social"}


def main_issue(p, names=None):
    """(main issue, [also mentioned]) for a pack row (6A): primary_area's pick,
    the rest after it."""
    names = names or _area_names()
    meta = json.loads(_read(os.path.join(PACKS, p["slug"], "pack.json")) or "{}")
    main = primary_area(meta, names)
    main = short_area(main) if main else (p["areas"][0] if len(p["areas"]) == 1 else None)
    return main, [a for a in p["areas"] if a != main]


def quote_index(root=PACKS):
    """Every key quote in every UK pack, for the library's search (7A)."""
    out = []
    for folder in sorted(glob.glob(os.path.join(root, "*", "")), reverse=True):
        slug = os.path.basename(folder.rstrip(os.sep))
        if not UK_DIR.match(slug):
            continue
        meta = json.loads(_read(os.path.join(folder, "pack.json")) or "{}")
        keys = {sp.get("name"): str(sp.get("key")) for sp in meta.get("speakers") or [] if sp.get("key")}
        times = quote_times(folder, shotlist(folder))
        for name, party, _seat, items in quotes(folder):
            for text, _link in items:
                at = times.get(text)
                out.append({"q": text, "n": name, "p": party, "k": keys.get(name, ""), "s": slug, "t": meta.get("title", ""),
                            "d": meta.get("date", ""), "h": meta.get("house", "Commons"), "a": at})
    return out


def allies_board(root=PACKS, n=8):
    """(for us, against us): [(name, party, key, house, packs)] across packs,
    from each pack's stance reading of its speakers (pack.json directions)."""
    tally = {}
    for folder in glob.glob(os.path.join(root, "*", "")):
        if not UK_DIR.match(os.path.basename(folder.rstrip(os.sep))):
            continue
        meta = json.loads(_read(os.path.join(folder, "pack.json")) or "{}")
        who = {str(sp.get("key")): sp for sp in meta.get("speakers") or [] if sp.get("key")}
        for key, d in (meta.get("directions") or {}).items():
            st = (d or {}).get("stance")
            sp = who.get(str(key))
            if sp is None or not isinstance(st, (int, float)) or st == 0 or not sp.get("party"):
                continue
            t = tally.setdefault(str(key), {"name": sp.get("name"), "party": sp.get("party"), "house": meta.get("house", "Commons"), "for": 0, "against": 0})
            t["for" if st > 0 else "against"] += 1
    ranked = lambda side: sorted((t for t in tally.values() if t[side] and t[side] >= t["against" if side == "for" else "for"]),
                                 key=lambda t: (-t[side], t["name"]))[:n]
    return [(t["name"], t["party"], k, t["house"], t["for"]) for k, t in tally.items() if t in ranked("for")], \
           [(t["name"], t["party"], k, t["house"], t["against"]) for k, t in tally.items() if t in ranked("against")]


def calendar_html(site_dir, today=None, weeks=6):
    """Coming up as a calendar, Monday to Friday; Saturday and Sunday appear
    only in a week where something is announced for them (Christopher: "default
    to a 5-day view"). Each debate opens its prep sheet (P8A)."""
    e = html.escape
    today = today or datetime.date.today()
    by_day = {}
    for g in upcoming(site_dir, today, days=7 * weeks):
        for d in g["dates"]:
            by_day.setdefault(d, []).append(g)
    if not by_day:
        return ('<div class="dp-cal"><p class="dp-empty">No debate on our issues announced in the next six weeks.</p></div>')
    monday = today - datetime.timedelta(days=today.weekday())
    rows = ""
    for w in range(weeks):
        start = monday + datetime.timedelta(days=7 * w)
        days = [start + datetime.timedelta(days=i) for i in range(7)]
        shown = [d for d in days if d.weekday() < 5 or by_day.get(d.isoformat())]
        cells = ""
        for d in shown:
            iso = d.isoformat()
            evs = "".join('<a class="cal-ev" href="/debate-packs/prep/{0}.html" title="{1}"><b>{2}</b><span>{3}</span></a>'.format(
                e(prep_slug(g), quote=True), e(g["title"], quote=True), e(_trim(g["title"], 60)), e(g["house"] or "")) for g in by_day.get(iso, []))
            cells += '<div class="cal-d{0}{1}"><span class="n">{2}</span>{3}</div>'.format(
                " past" if d < today else "", " now" if d == today else "", e(d.strftime("%a %-d %b")), evs)
        rows += '<div class="cal-w" style="grid-template-columns:repeat({0},minmax(0,1fr))">{1}</div>'.format(len(shown), cells)
    return '<div class="dp-cal">' + rows + '</div>'


def prep_slug(g):
    return "{0}-{1}".format(g["dates"][0], re.sub(r"[^a-z0-9]+", "-", (g["title"] or "").lower()).strip("-")[:60])


def _card(p, names):
    e = html.escape
    main, also = main_issue(p, names)
    total = (p["yes"] or 0) + (p["no"] or 0) + (p["blank"] or 0)
    pct = lambda n: 100.0 * n / total if total else 0
    bar = ('<div class="pc-bar" title="{0} onside · {1} not onside · {2} not scored"><i class="y" style="width:{3:.1f}%"></i>'
           '<i class="n" style="width:{4:.1f}%"></i><i class="u" style="width:{5:.1f}%"></i></div>'
           '<span class="pc-sub">{0} onside · {1} not · {2} not scored</span>').format(
        p["yes"], p["no"], p["blank"], pct(p["yes"]), pct(p["no"]), pct(p["blank"])) if total else '<span class="pc-sub">Not scored yet</span>'
    ticks = "".join('<a class="{0}" href="/debate-packs/{1}.html#{2}">{3}{4}</a>'.format(
        "on" if label in p["parts"] else "", e(p["slug"], quote=True), PART_TAB[label], "✓ " if label in p["parts"] else "", label)
        for label, _ in PARTS)
    thumb = os.path.exists(os.path.join(PACKS, p["slug"], "thumb.jpg"))
    issue = ('<span class="pc-main">{0}</span>'.format(e(main)) if main else "") + (
        '<span class="pc-also" title="{0}">also mentioned: {1}</span>'.format(e(", ".join(also), quote=True), e(", ".join(also[:2]) + (" +{0}".format(len(also) - 2) if len(also) > 2 else "")))
        if also else "")
    return ('<article class="pc" data-main="{main}"><a class="pc-th" href="/debate-packs/{slug}.html#video"{img}><span>▶ {place}</span></a>'
            '<div class="pc-bd"><span class="pc-d">{day} · {speakers} speakers</span><a class="pc-t" href="/debate-packs/{slug}.html">{title}</a>'
            '{bar}<div class="pc-iss">{issue}</div><div class="pc-tk">{ticks}</div></div></article>').format(
        main=e(main or "", quote=True), slug=e(p["slug"], quote=True),
        img=' style="background-image:url(/debate-packs/{0}.jpg)"'.format(e(p["slug"], quote=True)) if thumb else "",
        place=e(p["place"]), day=e(_day(p["date"])), speakers=p["speakers"], title=e(p["title"]), bar=bar, issue=issue, ticks=ticks)


LIB_CSS = """
.dp-top { display:grid; grid-template-columns:minmax(0,1fr) minmax(0,1fr); gap:1rem; margin-bottom:1rem; }
.dp-live { background:#fff; border-radius:16px; box-shadow:0 1px 3px #2B2F3314; padding:.9rem 1.1rem; display:grid; gap:.25rem; align-content:start; }
.dp-live .k { font:900 .68rem Roboto, sans-serif; letter-spacing:.12em; color:#B80000; } .dp-live .k::before { content:"● "; }
.dp-live b { font:900 1.05rem/1.25 Roboto, sans-serif; color:#20242a; } .dp-live small { color:#5F6670; font-size:.82rem; }
.dp-live a { font-weight:700; color:#2F6FE0; text-decoration:none; }
#pk-today ~ .dp-top .dp-live { display:none; }
.dp-search { background:#fff; border-radius:16px; box-shadow:0 1px 3px #2B2F3314; padding:.9rem 1.1rem; display:grid; gap:.5rem; align-content:start; }
.dp-search input { font:500 .9rem Roboto, sans-serif; border:1.5px solid #D6E4FD; border-radius:999px; padding:.55rem .95rem; }
.dp-qr { display:grid; gap:.45rem; max-height:22rem; overflow:auto; }
.dp-qr div { border-left:3px solid #4285f4; padding:.2rem 0 .2rem .7rem; font-size:.85rem; }
.dp-qr small { display:block; color:#8A9097; font-size:.74rem; margin-top:.15rem; } .dp-qr a { color:#2F6FE0; font-weight:700; text-decoration:none; }
.dp-qr mark { background:#FFF3CD; }
.dp-cal { display:grid; gap:.4rem; margin-bottom:.5rem; }
.cal-w { display:grid; gap:.4rem; }
.cal-d { background:#fff; border-radius:10px; box-shadow:0 1px 2px #2B2F3314; min-height:4.4rem; padding:.4rem .45rem; display:grid; gap:.3rem; align-content:start; }
.cal-d .n { font:700 .7rem "Roboto Mono", ui-monospace, monospace; color:#8A9097; }
.cal-d.now { outline:2px solid #4285f4; } .cal-d.past { opacity:.45; }
.cal-ev { display:grid; background:#E8F0FE; border-radius:7px; padding:.3rem .4rem; text-decoration:none; }
.cal-ev b { font:700 .74rem/1.25 Roboto, sans-serif; color:#20242a; } .cal-ev span { font-size:.66rem; color:#2F6FE0; }
.cal-ev:hover { background:#D6E4FD; }
.dp-cards { display:grid; grid-template-columns:repeat(auto-fill, minmax(17rem, 1fr)); gap:.9rem; }
.pc { background:#fff; border-radius:16px; box-shadow:0 1px 3px #2B2F3314; overflow:hidden; display:grid; grid-template-rows:auto 1fr; }
.pc-th { display:block; aspect-ratio:16/9; background:#2f3b52 linear-gradient(135deg,#2f3b52,#4a5d80) center/cover no-repeat; position:relative; }
.pc-th span { position:absolute; left:.6rem; bottom:.5rem; color:#fff; font:700 .72rem Roboto, sans-serif; background:#000a; padding:.25rem .5rem; border-radius:6px; }
.pc-bd { padding:.75rem .85rem .85rem; display:grid; gap:.45rem; align-content:start; }
.pc-d { font:700 .72rem "Roboto Mono", ui-monospace, monospace; color:#8A9097; }
.pc-t { font:900 1rem/1.25 Roboto, sans-serif; color:#20242a; text-decoration:none; } .pc-t:hover { color:#2F6FE0; }
.pc-bar { display:flex; height:10px; border-radius:5px; overflow:hidden; background:#EEF1F6; }
.pc-bar i { display:block; height:100%; } .pc-bar .y { background:#1B7F3B; } .pc-bar .n { background:#B80000; } .pc-bar .u { background:#C9CED6; }
.pc-sub { font-size:.74rem; color:#5F6670; }
.pc-iss { display:flex; flex-wrap:wrap; gap:.3rem .5rem; align-items:center; }
.pc-main { font:700 .7rem Roboto, sans-serif; background:#DFF3E5; color:#1E6B34; padding:.28rem .5rem; border-radius:999px; }
.pc-also { font-size:.72rem; color:#8A9097; }
.pc-tk { display:flex; flex-wrap:wrap; gap:.25rem; }
.pc-tk a { font:700 .68rem/1 Roboto, sans-serif; padding:.32rem .45rem; border-radius:6px; background:#F1F3F6; color:#A3AAB3; text-decoration:none; }
.pc-tk a.on { background:#DFF3E5; color:#1E6B34; } .pc-tk a:hover { outline:1.5px solid #4285f4; }
.dp-allies { display:grid; grid-template-columns:1fr 1fr; gap:1rem; }
.dp-allies > div { background:#fff; border-radius:16px; box-shadow:0 1px 3px #2B2F3314; padding:.9rem 1.1rem; }
.dp-allies h3 { font:900 .95rem Roboto, sans-serif; margin:0 0 .5rem; } .dp-allies .f h3 { color:#1B7F3B; } .dp-allies .a h3 { color:#B80000; }
.dp-allies li { display:flex; justify-content:space-between; gap:.5rem; font-size:.86rem; padding:.3rem 0; border-bottom:1px solid #EEF1F6; }
.dp-allies ul { list-style:none; margin:0; padding:0; } .dp-allies em { font-style:normal; color:#8A9097; font-size:.78rem; white-space:nowrap; }
@media (max-width: 900px) { .dp-top, .dp-allies { grid-template-columns:1fr; } .cal-w { grid-template-columns:1fr !important; } .cal-d.past { display:none; } }
"""

LIB_JS = r"""
(function(){
  var Q = window.PK_QUOTES || [], box = document.getElementById('dp-q'), out = document.getElementById('dp-qr');
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function pad(n){ return (n < 10 ? '0' : '') + n; }
  if (box) box.addEventListener('input', function(){
    var q = this.value.trim().toLowerCase();
    if (q.length < 3) { out.innerHTML = ''; return; }
    var hits = Q.filter(function(x){ return (x.q + ' ' + x.n + ' ' + x.t).toLowerCase().indexOf(q) >= 0; }).slice(0, 40);
    var rx = new RegExp(q.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), 'ig');
    out.innerHTML = hits.map(function(x){
      var who = x.k && /^\d+$/.test(x.k) ? '<a href="/politicians/' + (x.h === 'Lords' ? 'peers' : 'mps') + '/' + x.k + '.html">' + esc(x.n) + '</a>' : esc(x.n);
      var play = x.a != null ? ' · <a href="/debate-packs/' + x.s + '.html#video" data-seek="' + x.a + '">▶ ' + pad(Math.floor(x.a / 3600)) + ':' + pad(Math.floor(x.a % 3600 / 60)) + '</a>' : '';
      return '<div>“' + esc(x.q).replace(rx, function(m){ return '<mark>' + m + '</mark>'; }) + '”<small>' + who + (x.p ? ' (' + esc(x.p) + ')' : '') + ' · <a href="/debate-packs/' + x.s + '.html#quotes">' + esc(x.t) + '</a> · ' + esc(x.d) + play + '</small></div>';
    }).join('') || '<p class="dp-empty">No quote matches.</p>';
  });
  var sel = document.getElementById('dp-area'), n = document.getElementById('dp-n');
  if (sel) sel.onchange = function(){ var v = this.value, k = 0;
    [].forEach.call(document.querySelectorAll('.pc'), function(c){ var ok = !v || c.dataset.main === v; c.hidden = !ok; if (ok) k++; });
    n.textContent = k + (k === 1 ? ' pack' : ' packs'); };
})();
"""


def render(rows, built=None, coming="", today=None, site_dir=None, root=PACKS):
    e = html.escape
    names = _area_names()
    mains = sorted({m for m in (main_issue(p, names)[0] for p in rows) if m})
    head = brand.header("Debate packs", "Every key debate, ready to use")
    nxt = upcoming(site_dir) if site_dir else []
    live = ('<div class="dp-live"><span class="k">LIVE TODAY</span><b>No key debate on our issues today</b><small>{0}</small></div>').format(
        'Next: <a href="/debate-packs/prep/{0}.html">{1}</a>, {2}, {3}'.format(e(prep_slug(nxt[0]), quote=True), e(nxt[0]["title"]), e(nxt[0]["where"]), e(_day(nxt[0]["dates"][0])))
        if nxt else "Nothing announced on our issues in the next six weeks.")
    search = "" if root is None else ('<div class="dp-search"><b>Search every quote</b><input id="dp-q" type="search" placeholder="What did anyone say about palliative care, surrogacy…" '
              'aria-label="Search every quote in every pack"><div class="dp-qr" id="dp-qr"></div></div>')
    cards = ('<div class="dp-cards">' + "".join(_card(p, names) for p in rows) + '</div>') if rows else \
        '<p class="dp-empty">No debate packs yet. The evening check makes one when a key debate happens.</p>'
    allies, against = allies_board(root) if root is not None else ([], [])
    from src import parties

    def lst(items):
        return "".join('<li><span>{0}{1}</span><em>{2} pack{3}</em></li>'.format(
            parties.tag(PARTY_NAMES.get(p, p)), profile_link(e(nm), k, h), n, "" if n == 1 else "s") for nm, p, k, h, n in
            sorted(items, key=lambda x: -x[4])) or '<li class="mu">None yet</li>'
    board = "" if root is None else ('<h2 class="dp-h2">Who speaks for us, and against</h2><p class="dp-sub">Across every pack, from the monitor\'s reading of what each '
             'member said. Names open their profile.</p><div class="dp-allies"><div class="f"><h3>For us</h3><ul>{0}</ul></div>'
             '<div class="a"><h3>Against us</h3><ul>{1}</ul></div></div>').format(lst(allies), lst(against))
    return ("<!doctype html><html lang=\"en-GB\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
            "<title>Debate packs · CitizenGO staff</title>"
            "<link href=\"https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&family=Roboto+Mono:wght@500&display=swap\" rel=\"stylesheet\">"
            "<style>body{font-family:Roboto,-apple-system,'Segoe UI',sans-serif;color:#20242a;margin:0}/*__BRAND_CSS__*//*__PARTY_CSS__*/" + CSS + CU_CSS + TODAY_CSS + LIB_CSS + "</style></head>"
            "<script>window.PK_TODAY = " + json.dumps(today or {}, ensure_ascii=False) + ";window.PK_QUOTES = " +
            json.dumps(quote_index(root) if root is not None else [], ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + ";</script>"
            "<body>" + head +
            '<p class="dp-lede">One pack per key debate in Parliament: the round-up, the report, the videos, the key quotes and the social posts.' +
            UK_LEDE + '</p>' +
            '<div class="dp-top">' + live + search + '</div>' +
            '<h2 class="dp-h2" id="coming">Coming up</h2><p class="dp-sub">Announced debates on our issues, six weeks ahead. Open one for its prep sheet.</p>' +
            (calendar_html(site_dir) if site_dir else "") +
            '<h2 class="dp-h2">Packs</h2><div class="dp-filters"><select id="dp-area" aria-label="Main issue"><option value="">All issues</option>' +
            "".join('<option>{0}</option>'.format(e(a)) for a in mains) + '</select><span class="pill" id="dp-n">{0} packs</span></div>'.format(len(rows)) +
            cards + board +
            '<p class="dp-foot">UK packs only for now. Footage and thumbnails are Parliament\'s, licensed by the Parliamentary Recording Unit: '
            'check its terms before a clip goes into anything public.' + (" Built " + e(built) + "." if built else "") + '</p>'
            "<script>" + LIB_JS + TODAY_JS + "pkToday(document.querySelector('.dp-lede'), window.PK_TODAY);</script></body></html>")


# The UK's own line after the lede (17 December 2026): where packs come from now, and the Clips page. A country
# edition's library leaves it out (src/country_pages.py).
UK_LEDE = (' <span class="dp-uk">The chamber, Westminster Hall, Grand Committee and committee evidence sessions. '
           '<a href="/debate-packs/clips.html"><b>Every clip we have cut →</b></a></span>')


def write(site_dir, root=PACKS, built=None):
    from src import home_page
    from src import parties
    page = parties.inject(brand.inject(render(packs(root), built, "", today_data(site_dir, root), site_dir=site_dir, root=root)))
    path = os.path.join(site_dir, "debate-packs.html")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(page, "debate-packs.html"))
    write_prep_pages(site_dir, root)
    return path


# ---------------------------------------------------------------- one pack's page
#
# Christopher, 20 October 2026: "B1 with B[2] as first tab video of B1". The
# pack page of mock-up round 2 (report first, sections as tabs) with the
# video-first layout as its opening tab: Parliament's own player, a bar of
# who spoke when coloured by the onside check, and the key quotes as a
# playlist that jumps the player to the moment. Then Summary, Report, Key
# quotes, Who spoke, Social and Files.
#
# The player is parliamentlive.tv's embed (its pages allow framing:
# frame-ancestors *), cued with ?in=, the offset from the start of the
# sitting that the shot list already carries. The cuts and speech clips are
# linked on Drive (pack.json "drive", src/drivepack.py), never copied here.

import csv  # noqa: E402

PLAYER = "https://videoplayback.parliamentlive.tv/Player/Index/{0}?audioOnly=False&statsEnabled=False&autoStart={2}&in={1}"
_IN = re.compile(r"[?&]in=(\d{2}):(\d{2}):(\d{2})")
_LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")
_BOLD = re.compile(r"\*\*(.+?)\*\*")
_EM = re.compile(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])")
_CODE = re.compile(r"`([^`]+)`")
_HEAD = re.compile(r"^(.+?) \(([^,()]+(?:\([^)]*\))?)(?:, ([^)]+))?\)\s*$")


def _inline(text):
    out = html.escape(text, quote=False)
    out = _LINK.sub(lambda m: '<a href="{0}" target="_blank" rel="noopener">{1}</a>'.format(html.escape(m.group(2), quote=True), m.group(1)), out)
    out = _BOLD.sub(r"<b>\1</b>", out)
    out = _CODE.sub(r"<code>\1</code>", out)
    return _EM.sub(r"<em>\1</em>", out)


def markdown(text, drop_title=False):
    """The packs' markdown (headings, paragraphs, quotes, lists, tables,
    rules, bold, italics, links) to HTML. Small on purpose: the packs are
    written by our own tools, and the site has no markdown library."""
    lines = (text or "").replace("\r", "").split("\n")
    if drop_title and lines and lines[0].startswith("# "):
        lines = lines[1:]
    out, para, quote, items, table = [], [], [], [], []

    def flush():
        if para:
            out.append("<p>" + _inline(" ".join(para)) + "</p>")
            para.clear()
        if quote:
            out.append("<blockquote>" + "".join("<p>" + _inline(q.strip()) + "</p>" for q in " ".join(quote).split("\x00") if q.strip()) + "</blockquote>")
            quote.clear()
        if items:
            out.append("<ul>" + "".join("<li>" + _inline(i) + "</li>" for i in items) + "</ul>")
            items.clear()
        if table:
            rows = [[c.strip() for c in r.strip().strip("|").split("|")] for r in table if not re.match(r"^\|?[\s:|-]+\|?$", r)]
            if rows:
                out.append('<div class="tw"><table><thead><tr>' + "".join("<th>" + _inline(c) + "</th>" for c in rows[0]) + "</tr></thead><tbody>" +
                           "".join("<tr>" + "".join("<td>" + _inline(c) + "</td>" for c in r) + "</tr>" for r in rows[1:]) + "</tbody></table></div>")
            table.clear()

    for line in lines:
        s = line.rstrip()
        if not s.strip():
            if quote:
                quote.append("\x00")
                continue
            flush()
            continue
        if s.startswith(">"):
            if para or items or table:
                flush()
            quote.append(s[1:].strip() or "\x00")
            continue
        if quote:
            flush()
        if s.startswith("|"):
            if para or items:
                flush()
            table.append(s)
            continue
        if table:
            flush()
        m = re.match(r"^(#{1,4}) (.*)", s)
        if m:
            flush()
            level = min(len(m.group(1)) + 2, 6)
            out.append("<h{0}>{1}</h{0}>".format(level, _inline(m.group(2))))
        elif re.match(r"^(-{3,}|\*{3,})$", s.strip()):
            flush()
            out.append("<hr>")
        elif re.match(r"^\s*[-*] ", s):
            if para:
                flush()
            items.append(re.sub(r"^\s*[-*] ", "", s))
        elif items and s.startswith("  "):
            items[-1] += " " + s.strip()
        else:
            para.append(s.strip())
    flush()
    return "\n".join(out)


def _secs(link):
    m = _IN.search(link or "")
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3)) if m else None


def _clock(text):
    m = re.match(r"^(\d{1,2}):(\d{2})(?::(\d{2}))?", text or "")
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3) or 0) if m else None


_SPEECH = re.compile(r"^\*(\d{2}:\d{2}:\d{2}), \d+ words", re.M)


def _squash(text):
    return re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).strip()


def quote_times(folder, shots):
    """{quote text: seconds into the footage}. Hansard gives every
    contribution by one member the same link, so a quote is placed by
    finding its words in speeches.md, whose blocks carry the clock time
    each contribution began; the shot list turns clock into footage time."""
    base = next((s["clock"] - s["at"] for s in shots if s["clock"] is not None and s["at"] is not None), None)
    text = _read(os.path.join(folder, "speeches.md"))
    if base is None or not text:
        return {}
    marks = list(_SPEECH.finditer(text))
    blocks = [(_clock(m.group(1)), _squash(text[m.end():marks[i + 1].start() if i + 1 < len(marks) else len(text)]))
              for i, m in enumerate(marks)]
    found = {}
    for _name, _party, _seat, items in quotes(folder):
        for q, _link in items:
            key = _squash(q)[:80]
            for clock, body in blocks:
                if key and key in body:
                    found[q] = max(0, clock - base)
                    break
    return found


def _hms(secs):
    return "{0:02d}:{1:02d}:{2:02d}".format(secs // 3600, secs % 3600 // 60, secs % 60)


def shotlist(folder):
    """Every contribution, in order: speaker, party, seat, direction, onside
    (yes/no/""), rose (clock), at (seconds into the footage), seconds, hansard."""
    rows = []
    try:
        with open(os.path.join(folder, "shotlist.csv"), encoding="utf-8", newline="") as handle:
            for r in csv.DictReader(handle):
                at = _secs(r.get("footage_link"))
                rows.append({"speaker": r.get("speaker", ""), "party": r.get("party", ""), "seat": r.get("seat", ""),
                             "direction": r.get("direction", ""), "onside": (r.get("onside_confirmed") or "").strip().lower(),
                             "rose": (r.get("rose_at_london") or "")[:5], "clock": _clock(r.get("rose_at_london")), "at": at,
                             "seconds": int(float(r.get("seconds") or 0)), "hansard": r.get("hansard_link", "")})
    except OSError:
        pass
    return rows


def quotes(folder):
    """[(speaker, party, seat, [(text, hansard)])] from quotes.md."""
    out, cur, buf = [], None, []
    for line in _read(os.path.join(folder, "quotes.md")).split("\n"):
        if line.startswith("## "):
            m = _HEAD.match(line[3:].strip())
            name, party, seat = (m.group(1), m.group(2), m.group(3) or "") if m else (line[3:].strip(), "", "")
            cur = (name, party, seat, [])
            out.append(cur)
        elif line.startswith(">") and cur is not None:
            buf.append(line[1:].strip())
        elif line.startswith("—") and cur is not None and buf:
            link = _LINK.search(line)
            cur[3].append((" ".join(buf).strip(), link.group(2) if link else ""))
            buf = []
    return [q for q in out if q[3]]


def _who_kind(row):
    if not row["party"]:
        return "min"
    return {"yes": "yes", "no": "no"}.get(row["onside"], "un")


PARTY_NAMES = {"Lab": "Labour", "Lab/Co-op": "Labour (Co-op)", "Con": "Conservative", "LD": "Liberal Democrat", "DUP": "Democratic Unionist Party",
               "SNP": "Scottish National Party", "Green": "Green Party", "Reform": "Reform UK", "PC": "Plaid Cymru", "Ind": "Independent",
               "SF": "Sinn Féin", "SDLP": "Social Democratic & Labour Party", "UUP": "Ulster Unionist Party", "TUV": "Traditional Unionist Voice",
               "Alliance": "Alliance", "Conservative": "Conservative", "Labour": "Labour", "Liberal Democrat": "Liberal Democrat"}


def _ptag(short):
    from src import parties
    return parties.tag(PARTY_NAMES.get(short, short)) if short else '<span class="ptag" style="background:#5B6770;color:#fff">Govt</span>'


def _drive_files(meta):
    """(folder url, videos, {video name: its captions file}, report Doc url),
    from the pack's own Drive folder in the Parliamentary Monitor Shared Drive."""
    drive = meta.get("drive") or {}
    files = [f for f in drive.get("files") or [] if f.get("id")]
    vids = [f for f in files if f.get("name", "").endswith(".mp4")]
    srt = {f["name"][:-4]: f for f in files if f.get("name", "").endswith(".srt")}
    doc = (drive.get("report_doc") or {}).get("url")
    return drive.get("url"), vids, {v["name"]: srt.get(v["name"][:-4]) for v in vids}, doc


def _video_label(name):
    base = re.sub(r"\.mp4$", "", name)
    if base.startswith("social-cut"):
        return "Social cut" + (" · vertical" if "vertical" in base else "") + (" · captioned" if "captioned" in base else "")
    m = re.match(r"speech-\d+-(.+?)-(\d{2})(\d{2})(\d{2})(-4x5)?(-trim)?$", base)
    if m:
        return "{0} · {1}:{2}{3}".format(m.group(1).replace("-", " ").title().replace("Ms ", "").replace("Dr ", "Dr "),
                                         m.group(2), m.group(3), " · 4:5" if m.group(5) else "")
    return base.replace("-", " ")


PAGE_CSS = """
.pk-meta { display:flex; flex-wrap:wrap; gap:.4rem; align-items:center; margin:-.3rem 0 1rem; }
.pk-meta a.b { font:700 .78rem Roboto, sans-serif; color:#4285f4; border:1.5px solid #D6E4FD; border-radius:999px; padding:.32rem .75rem; background:#fff; text-decoration:none; }
.pk-stats { display:grid; grid-template-columns:repeat(auto-fit, minmax(8rem, 1fr)); gap:.6rem; margin-bottom:1rem; }
.pk-stats div { background:#fff; border-radius:12px; box-shadow:0 1px 3px #2B2F3314; padding:.6rem .8rem; }
.pk-stats b { display:block; font:900 1.35rem/1.1 Roboto, sans-serif; font-variant-numeric:tabular-nums; color:#20242a; }
.pk-stats span { font-size:.76rem; color:#5F6670; }
.pk-tabs { display:flex; flex-wrap:wrap; gap:.15rem; border-bottom:1px solid #E3E8F0; margin-bottom:1rem; position:sticky; top:0; background:#F4F7FC; z-index:30; }
.pk-tabs button { border:0; background:none; font:700 .86rem Roboto, sans-serif; color:#5F6670; padding:.7rem .85rem; border-bottom:3px solid transparent; cursor:pointer; }
.pk-tabs button.on { color:#4285f4; border-color:#4285f4; }
.pk-tabs button em { font-style:normal; font-weight:500; color:#8A9097; margin-left:.25rem; }
.pk-panel { background:#fff; border-radius:16px; box-shadow:0 1px 3px #2B2F3314; padding:1.1rem 1.2rem; }
.pk-panel + .pk-panel { margin-top:1rem; }
.pk-panel h3 { font:900 1.1rem/1.2 Roboto, sans-serif; margin:0 0 .6rem; color:#20242a; }
.pk-player { display:grid; grid-template-columns:minmax(0, 1fr) 19rem; gap:1rem; align-items:start; }
.pk-frame { position:relative; aspect-ratio:16/9; background:#1C2330; border-radius:12px; overflow:hidden; }
.pk-frame iframe { position:absolute; inset:0; width:100%; height:100%; border:0; }
.pk-now { display:flex; flex-wrap:wrap; justify-content:space-between; gap:.5rem; font-size:.8rem; color:#5F6670; margin-top:.4rem; }
.pk-now a { font-weight:700; color:#2F6FE0; text-decoration:none; }
.pk-line { position:relative; height:1.9rem; background:#EEF1F6; border-radius:8px; margin-top:.7rem; overflow:hidden; }
.pk-line button { position:absolute; top:.25rem; bottom:.25rem; border:0; border-radius:3px; padding:0; cursor:pointer; min-width:3px; }
.pk-line button:hover, .pk-line button:focus-visible { outline:2px solid #20242a; outline-offset:1px; z-index:2; }
.k-yes { background:#1B7F3B; } .k-no { background:#B80000; } .k-un { background:#C9CED6; } .k-min { background:#5B6770; }
.pk-key { display:flex; flex-wrap:wrap; gap:.9rem; font-size:.74rem; color:#5F6670; margin-top:.4rem; }
.pk-key i { display:inline-block; width:.65rem; height:.65rem; border-radius:3px; margin-right:.3rem; vertical-align:-.05rem; }
.pk-rail { display:grid; gap:.45rem; max-height:31rem; overflow-y:auto; padding-right:.2rem; }
.pk-rail .lab { font:700 .66rem Roboto, sans-serif; letter-spacing:.1em; text-transform:uppercase; color:#8A9097; }
.pk-q { text-align:left; border:1.5px solid #E3E8F0; border-radius:10px; padding:.55rem .65rem; background:#fff; font:400 .82rem/1.4 Roboto, sans-serif; color:#20242a; cursor:pointer; }
.pk-q:hover { border-color:#AECBFA; } .pk-q.on { border-color:#4285f4; box-shadow:0 0 0 1px #4285f4; }
.pk-q small { display:block; font:700 .7rem "Roboto Mono", ui-monospace, monospace; color:#4285f4; margin-bottom:.2rem; }
.pk-cuts { display:grid; grid-template-columns:repeat(auto-fill, minmax(17rem, 1fr)); gap:.5rem; }
.pk-cut { display:grid; gap:.45rem; border:1px solid #E3E8F0; border-radius:10px; padding:.6rem .7rem; font-size:.84rem; }
.pk-cut b { display:block; color:#20242a; } .pk-cut span { color:#8A9097; font-size:.74rem; }
.pk-cut-a { display:flex; flex-wrap:wrap; gap:.3rem; }
.pk-cut-a button, .pk-cut-a a { font:700 .72rem Roboto, sans-serif; color:#2F6FE0; background:#E8F0FE; border:0; border-radius:999px; padding:.32rem .65rem; cursor:pointer; text-decoration:none; }
.pk-cut-a button { background:#4285f4; color:#fff; }
.pk-cuts a { display:flex; gap:.6rem; align-items:center; border:1px solid #E3E8F0; border-radius:10px; padding:.55rem .65rem; color:#20242a; text-decoration:none; font-size:.84rem; font-weight:700; }
.pk-cuts a::before { content:"\\25B6"; display:grid; place-items:center; width:1.9rem; height:1.9rem; border-radius:50%; background:#E8F0FE; color:#2F6FE0; font-size:.7rem; flex:none; }
.pk-cuts a span { display:block; font-weight:400; font-size:.74rem; color:#8A9097; }
.pk-md { font-size:.93rem; line-height:1.6; color:#20242a; max-width:46rem; }
.pk-md h3, .pk-md h4, .pk-md h5 { font-weight:900; margin:1.2rem 0 .4rem; }
.pk-md blockquote { margin:.7rem 0; padding:.1rem 0 .1rem 1rem; border-left:3px solid #4285f4; color:#3C4248; }
.pk-md .tw { overflow-x:auto; } .pk-md table { border-collapse:collapse; font-size:.82rem; } .pk-md th, .pk-md td { border-bottom:1px solid #EEF1F6; padding:.4rem .5rem; text-align:left; vertical-align:top; }
.pk-md code { font:.8rem "Roboto Mono", ui-monospace, monospace; background:#F1F3F6; padding:.05rem .3rem; border-radius:4px; }
.pk-quotes { display:grid; grid-template-columns:repeat(auto-fill, minmax(18rem, 1fr)); gap:.7rem; }
.pk-quote { border:1px solid #E3E8F0; border-radius:12px; padding:.8rem .9rem; display:grid; gap:.5rem; align-content:space-between; }
.pk-quote q { font-size:.9rem; line-height:1.45; color:#20242a; }
.pk-quote .who { font-size:.78rem; color:#5F6670; }
.pk-quote .acts { display:flex; flex-wrap:wrap; gap:.3rem; }
.pk-quote .acts button, .pk-quote .acts a { font:700 .72rem Roboto, sans-serif; color:#2F6FE0; background:#E8F0FE; border:0; border-radius:999px; padding:.3rem .6rem; cursor:pointer; text-decoration:none; }
table.pk-sp { border-collapse:collapse; width:100%; font-size:.86rem; min-width:40rem; }
.pk-sp th { font:700 .66rem Roboto, sans-serif; letter-spacing:.08em; text-transform:uppercase; color:#8A9097; text-align:left; padding:.55rem .5rem; border-bottom:1px solid #E3E8F0; }
.pk-sp td { padding:.55rem .5rem; border-bottom:1px solid #EEF1F6; vertical-align:top; }
.pk-sp td small { display:block; color:#8A9097; font-size:.74rem; }
.v-yes { color:#1B7F3B; font-weight:700; } .v-no { color:#B80000; font-weight:700; } .v-un { color:#8A9097; }
.pk-sp button { font:700 .72rem Roboto, sans-serif; color:#2F6FE0; background:none; border:0; cursor:pointer; padding:0; }
.pk-files { display:grid; gap:.4rem; font-size:.86rem; }
.pk-files a, .pk-files div { display:flex; justify-content:space-between; gap:.6rem; border:1px solid #E3E8F0; border-radius:8px; padding:.5rem .7rem; color:#20242a; text-decoration:none; }
.pk-files span { color:#8A9097; font:.76rem "Roboto Mono", ui-monospace, monospace; }
.pk-empty { color:#5F6670; font-size:.9rem; }
.pk-ask { display:grid; grid-template-columns:minmax(0,1fr) auto; gap:.6rem 1rem; align-items:center; margin-bottom:1rem; }
.pk-ask p { margin:0; font-size:.86rem; color:#5F6670; max-width:44rem; }
.pk-asks { grid-column:1/-1; margin:0; padding-left:1rem; font-size:.8rem; color:#5F6670; }
.pk-asks:empty { display:none; }
.pk-btn { font:700 .84rem Roboto, sans-serif; background:#4285f4; color:#fff; border:0; border-radius:999px; padding:.6rem 1rem; cursor:pointer; }
.pk-toast { position:fixed; left:50%; bottom:1.2rem; transform:translateX(-50%); background:#20242a; color:#fff; font-size:.84rem; padding:.6rem 1rem; border-radius:10px; z-index:99; }
.pk-doc { background:#E8F0FE; border-radius:10px; padding:.55rem .8rem; font-size:.84rem; color:#3C4248; }
.pk-doc a { font-weight:700; color:#2F6FE0; text-decoration:none; }
.pk-note { font-size:.78rem; color:#8A9097; margin-top:.6rem; }
@media (max-width: 980px) { .pk-player { grid-template-columns:1fr; } .pk-rail { max-height:none; } }
"""

PAGE_SCRIPT = """
(function(){
  var tabs = [].slice.call(document.querySelectorAll('.pk-tabs button')), panes = [].slice.call(document.querySelectorAll('[data-pane]'));
  function show(id){ tabs.forEach(function(t){ t.classList.toggle('on', t.dataset.tab === id); });
    panes.forEach(function(p){ p.hidden = p.dataset.pane !== id; });
    try { history.replaceState(null, '', '#' + id); } catch (e) {} }
  tabs.forEach(function(t){ t.onclick = function(){ show(t.dataset.tab); }; });
  var start = (location.hash || '').slice(1);
  show(tabs.some(function(t){ return t.dataset.tab === start; }) ? start : tabs[0].dataset.tab);
  var frame = document.getElementById('pk-frame'), now = document.getElementById('pk-now');
  function pad(n){ return (n < 10 ? '0' : '') + n; }
  function hms(s){ return pad(Math.floor(s / 3600)) + ':' + pad(Math.floor(s % 3600 / 60)) + ':' + pad(s % 60); }
  window.pkPlay = function(at, label){
    if (!frame || at === '' || at == null) return;
    show('video');
    frame.src = frame.dataset.base + hms(+at);
    if (now) now.textContent = 'Playing from ' + label + '.';
    var out = document.getElementById('pk-out'); if (out) { out.href = out.dataset.base + hms(+at); out.textContent = 'Open on Parliament TV at ' + (label.split(', ').pop() || hms(+at)) + ' ↗'; }
    [].forEach.call(document.querySelectorAll('.pk-q'), function(q){ q.classList.toggle('on', q.dataset.at === String(at)); });
    frame.scrollIntoView({block: 'nearest', behavior: 'smooth'});
  };
  document.addEventListener('click', function(e){
    var b = e.target.closest('[data-at]'); if (b) { e.preventDefault(); pkPlay(b.dataset.at, b.dataset.label || ''); return; }
    var d = e.target.closest('[data-drive]');
    if (d && frame) { e.preventDefault(); show('video'); frame.src = 'https://drive.google.com/file/d/' + d.dataset.drive + '/preview';
      if (now) now.textContent = 'Playing ' + d.dataset.label + ' from Drive.'; frame.scrollIntoView({block: 'nearest', behavior: 'smooth'}); return; }
    var c = e.target.closest('[data-copy]');
    if (c) { var t = c.dataset.copy, done = function(){ c.textContent = 'Copied'; setTimeout(function(){ c.textContent = 'Copy'; }, 1500); };
      if (navigator.clipboard) navigator.clipboard.writeText(t).then(done, function(){}); }
  });
  [].forEach.call(document.querySelectorAll('.pk-filt'), function(bar){
    bar.addEventListener('click', function(ev){ var b = ev.target.closest('button[data-f]'); if (!b) return;
      [].forEach.call(bar.querySelectorAll('button'), function(x){ x.classList.toggle('on', x === b); });
      var f = b.dataset.f, scope = bar.dataset.scope === 'who' ? document.getElementById('pk-who') : bar.parentNode.querySelector('.pk-lob');
      [].forEach.call(scope.querySelectorAll(bar.dataset.scope === 'who' ? 'tbody tr' : 'li'), function(r){
        r.hidden = f !== 'all' && (' ' + r.dataset.g + ' ').indexOf(' ' + f + ' ') < 0; }); }); });
  [].forEach.call(document.querySelectorAll('[data-tab-link]'), function(a){ a.onclick = function(ev){ ev.preventDefault(); show(a.dataset.tabLink);
    document.getElementById('pk-tabs').scrollIntoView({behavior: 'smooth'}); }; });
  function toast(t){ var d = document.createElement('div'); d.className = 'pk-toast'; d.textContent = t; document.body.appendChild(d); setTimeout(function(){ d.remove(); }, 4500); }
})();
"""


# ---------------------------------------------------------------- pack page, round 3
#
# Christopher, 24 October 2026 (pack mock-ups): the result as an info card
# (P1A); the video with its speaker bar (P2A), the cuts as a gallery (P2B) and
# the transcript beside it (P2C); For us / Against columns on Who spoke (P3A);
# quote cards in many templates at 1:1 and 4:5, filterable by side, All by
# default (P4B, P4C); a draft per platform with its length (P5A); Follow-up
# (P6: who to thank, who to lobby, what happens next); Votes (P7: the result,
# a find-a-member box, and speakers whose vote differed from what they said).

SOCIAL_LIMITS = {"x": 280, "twitter": 280, "bluesky": 300, "threads": 500, "instagram": 2200, "facebook": 63206, "linkedin": 3000, "tiktok": 2200}
_SENT = re.compile(r"(?<=[.!?])\s+(?=[A-Z“\"'])")


def transcript(folder, shots):
    """[(seconds into the footage, clock 'HH:MM', speaker, text)] from speeches.md."""
    base = next((s["clock"] - s["at"] for s in shots if s["clock"] is not None and s["at"] is not None), None)
    text = _read(os.path.join(folder, "speeches.md"))
    if base is None or not text:
        return []
    out, name = [], ""
    parts = re.split(r"^(## .+|\*\d{2}:\d{2}:\d{2}, \d+ words.*\*)\s*$", text, flags=re.M)
    clock = None
    for chunk in parts:
        if chunk.startswith("## "):
            m = _HEAD.match(chunk[3:].strip())
            name, clock = (m.group(1) if m else chunk[3:].strip()), None
        elif re.match(r"^\*\d{2}:\d{2}:\d{2},", chunk):
            clock = _clock(chunk[1:9])
        elif clock is not None and name:
            body = re.sub(r"^\*\*Pass read:\*\*.*$", "", chunk, flags=re.M).strip()
            if body:
                out.append((max(0, clock - base), "{0:02d}:{1:02d}".format(clock // 3600, clock % 3600 // 60), name, re.sub(r"\s+", " ", body)))
            clock = None
    return sorted(out)


def against_quotes(folder, speakers, limit=12):
    """One sentence from each speaker read as against us (80-240 characters,
    their longest), so the quote filter's Against has something to show.
    Picked by length, not judgement: labelled so on the page."""
    by = {}
    for at, _clock_, name, body in transcript(folder, shotlist(folder)):
        sp = speakers.get(name)
        if not sp or not (sp.get("direction") or "").lower().startswith("against") or not sp.get("party"):
            continue
        for sent in _SENT.split(body):
            if 80 <= len(sent) <= 240 and len(sent) > len(by.get(name, ("", 0))[0]):
                by[name] = (sent, at)
    return [(n, speakers[n]["party"], speakers[n]["seat"], t, at) for n, (t, at) in list(by.items())[:limit]]


def social_drafts(text):
    """[(platform, body)] from social.md's ### sections; the lead post first."""
    out = []
    for m in re.finditer(r"^#{2,3} (.+?)\n(.*?)(?=^#{2,3} |\Z)", text or "", re.M | re.S):
        body = m.group(2).strip()
        if body:
            out.append((m.group(1).strip(), body))
    return out


_CONTACTS = None


def contacts():
    """{member id: email} from the store's Members API contacts, for Follow-up."""
    global _CONTACTS
    if _CONTACTS is None:
        _CONTACTS = {}
        try:
            import sqlite3
            conn = sqlite3.connect(os.path.join(ROOT, "data", "parl-monitor.db"))
            _CONTACTS = {str(mid): v for mid, v in conn.execute("SELECT member_id, value FROM member_contact WHERE kind = 'email'")}
            conn.close()
        except Exception:                                   # noqa: BLE001
            pass
    return _CONTACTS


def next_step(site_dir, title, date=None):
    """What happens next for the debate's Bill: the tracker's next date and
    stage, else the vote tracker's status line, else None."""
    t = (title or "").lower()
    for i in _page_data(os.path.join(site_dir or "", "tracker", "index.html")).get("items") or []:
        it = (i.get("title") or "").lower()
        if i.get("type") == "bill" and it and (it in t or t.split(":")[0] in it):
            if i.get("next"):
                return "{0}: {1}.".format(i.get("next_label") or "Next", _day(i["next"]))
    try:
        import yaml
        with open(os.path.join(ROOT, "config", "vote_tracker.yaml"), encoding="utf-8") as handle:
            cfg = yaml.safe_load(handle) or {}
        found = [i_ for i_ in cfg.get("issues") or [] if (i_.get("bill") or "").lower() and (i_.get("bill") or "").lower() in t and i_.get("status")]
        try:                                    # one Bill title can be two tracker issues (2025's and 2026's): the debate's own first
            d_ = datetime.date.fromisoformat(date or "")
            mine = [i_ for i_ in found if d_.strftime("%-d %B %Y") in i_["status"] or str(d_.year) in (i_.get("id") or "")]
        except ValueError:
            mine = []
        if mine or found:
            return (mine or found[-1:])[0]["status"]
    except Exception:                                       # noqa: BLE001
        pass
    return None


CARD_TEMPLATES = (("blue", "Blue"), ("ink", "Ink"), ("paper", "Paper"), ("bold", "Bold"), ("split", "Party band"),
                  ("photo", "Portrait"), ("headline", "Headline"), ("minimal", "Minimal"))

R3_CSS = """
.pk-info { border-radius:16px; padding:1rem 1.2rem; margin-bottom:1rem; display:grid; gap:.35rem; background:#E8F0FE; }
.pk-info.win { background:#DFF3E5; } .pk-info.loss { background:#FBE1DF; }
.pk-info h2 { margin:0; font:900 1.2rem/1.25 Roboto, sans-serif; color:#2F6FE0; }
.pk-info.win h2 { color:#1B7F3B; } .pk-info.loss h2 { color:#B80000; }
.pk-info ul { margin:.1rem 0 0; padding-left:1.1rem; font-size:.9rem; display:grid; gap:.2rem; color:#20242a; }
.pk-info a { font-weight:700; color:#2F6FE0; text-decoration:none; }
.pk-gal { display:grid; grid-template-columns:repeat(auto-fill, minmax(13rem, 1fr)); gap:.7rem; }
.pk-gal .pk-cut { padding:0; overflow:hidden; gap:0; }
.pk-gal .pk-cut-th { aspect-ratio:16/9; background:#1C2330 center/cover no-repeat; display:grid; place-items:center; color:#fff; font-size:1.4rem; border:0; cursor:pointer; }
.pk-gal .pk-cut > div:not(.pk-cut-th) { padding:.5rem .6rem; }
.pk-tr { max-height:30rem; overflow-y:auto; display:grid; gap:.2rem; }
.pk-tr button { text-align:left; border:0; background:none; padding:.4rem .5rem; border-radius:8px; font:400 .84rem/1.45 Roboto, sans-serif; color:#20242a; cursor:pointer; }
.pk-tr button:hover { background:#F4F7FC; } .pk-tr button b { color:#2F6FE0; font-weight:700; } .pk-tr button small { font:700 .7rem "Roboto Mono", monospace; color:#8A9097; margin-right:.4rem; }
.pk-trq { font:500 .86rem Roboto, sans-serif; border:1.5px solid #D6E4FD; border-radius:999px; padding:.45rem .85rem; width:100%; box-sizing:border-box; margin-bottom:.5rem; }
.pk-sides { display:grid; grid-template-columns:1fr 1fr; gap:1rem; margin-bottom:1rem; }
.pk-sides > div { background:#fff; border-radius:16px; box-shadow:0 1px 3px #2B2F3314; padding:.9rem 1.1rem; }
.pk-sides h3 { margin:0 0 .5rem; font:900 1rem Roboto, sans-serif; } .pk-sides .f h3 { color:#1B7F3B; } .pk-sides .a h3 { color:#B80000; }
.pk-sides ul { list-style:none; margin:0; padding:0; display:grid; gap:.3rem; font-size:.86rem; max-height:22rem; overflow:auto; }
.pk-sides li small { color:#8A9097; margin-left:.3rem; }
.qs-bar { display:flex; flex-wrap:wrap; gap:.5rem; align-items:center; margin-bottom:1rem; }
.qs-bar .seg { display:inline-flex; background:#EEF1F6; border-radius:999px; padding:3px; gap:2px; }
.qs-bar .seg button { border:0; background:none; font:700 .8rem Roboto, sans-serif; color:#5F6670; padding:.42rem .75rem; border-radius:999px; cursor:pointer; }
.qs-bar .seg button.on { background:#fff; color:#4285f4; box-shadow:0 1px 2px #0002; }
.qs-grid { display:grid; grid-template-columns:repeat(auto-fill, minmax(17rem, 1fr)); gap:1rem; }
.qs-item { display:grid; gap:.45rem; }
.qs-item .acts { display:flex; flex-wrap:wrap; gap:.3rem; }
.qs-item .acts button, .qs-item .acts a { font:700 .72rem Roboto, sans-serif; color:#2F6FE0; background:#E8F0FE; border:0; border-radius:999px; padding:.3rem .6rem; cursor:pointer; text-decoration:none; }
.qs-frame { position:relative; }
.qs-arrow { position:absolute; top:50%; transform:translateY(-50%); width:2rem; height:2rem; border-radius:50%; border:0; background:#fffd; color:#20242a;
  font:900 1.1rem/1 Roboto, sans-serif; cursor:pointer; box-shadow:0 1px 4px #0003; opacity:0; transition:opacity .15s; z-index:2; }
.qs-arrow.l { left:.4rem; } .qs-arrow.r { right:.4rem; }
.qs-frame:hover .qs-arrow, .qs-arrow:focus-visible { opacity:1; }
@media (hover: none) { .qs-arrow { opacity:.85; } }
.qs-strip { display:flex; justify-content:space-between; align-items:center; gap:.4rem; flex-wrap:wrap; }
.qs-sws { display:flex; gap:.3rem; flex-wrap:wrap; }
.qs-sw { width:1.15rem; height:1.15rem; border-radius:50%; border:1.5px solid #D6DCE5; padding:0; cursor:pointer; }
.qs-sw.on { outline:2px solid #4285f4; outline-offset:1px; }
.qs-rt { display:inline-flex; background:#EEF1F6; border-radius:999px; padding:2px; }
.qs-rt button { border:0; background:none; font:700 .72rem Roboto, sans-serif; padding:.28rem .55rem; border-radius:999px; color:#5F6670; cursor:pointer; }
.qs-rt button.on { background:#fff; color:#4285f4; box-shadow:0 1px 2px #0002; }
.qs-item .acts button.p { background:#4285f4; color:#fff; }
.qc { --w:1080px; position:relative; width:100%; overflow:hidden; border-radius:10px; container-type:inline-size; }
.qc.r11 { aspect-ratio:1/1; } .qc.r45 { aspect-ratio:4/5; }
.qc .in { position:absolute; inset:0; display:flex; flex-direction:column; justify-content:space-between; padding:7cqw; box-sizing:border-box; }
.qc .q { font:900 6.4cqw/1.22 Roboto, sans-serif; } .qc.long .q { font-size:5cqw; } .qc.xlong .q { font-size:4cqw; }
.qc .by { font:700 3.4cqw/1.3 Roboto, sans-serif; } .qc .by small { display:block; font-weight:400; opacity:.85; font-size:2.8cqw; }
.qc .mark { font:900 16cqw/0.6 Georgia, serif; opacity:.35; }
.qc .brand { font:900 2.6cqw Roboto, sans-serif; letter-spacing:.12em; opacity:.8; }
.qc.t-blue { background:linear-gradient(140deg,#4285f4,#1f4fb8); color:#fff; }
.qc.t-ink { background:#16202e; color:#fff; } .qc.t-ink .q span { background:linear-gradient(transparent 62%,#E8B400 62%); }
.qc.t-paper { background:#F7F1E3; color:#2a2418; } .qc.t-paper .q { font:italic 500 5.4cqw/1.3 Georgia, serif; }
.qc.t-paper.long .q { font-size:4.5cqw; } .qc.t-paper.xlong .q { font-size:3.7cqw; } .qc.t-paper .in { border:1.2cqw solid #F7F1E3; outline:.4cqw solid #2a2418; outline-offset:-3cqw; }
.qc.t-bold { background:#FBD85D; color:#111; } .qc.t-bold .q { text-transform:uppercase; letter-spacing:-.01em; }
.qc.t-split { background:#fff; color:#20242a; } .qc.t-split::before { content:""; position:absolute; left:0; top:0; bottom:0; width:6cqw; background:var(--pc,#4285f4); }
.qc.t-split .in { padding-left:13cqw; }
.qc.t-photo { background:#fff; color:#20242a; } .qc.t-photo .face { width:22cqw; height:22cqw; border-radius:50%; background:#C9D3E3 center/cover no-repeat; border:1cqw solid var(--pc,#4285f4); }
.qc.t-headline { background:#fff; color:#20242a; } .qc.t-headline .kick { font:900 3cqw Roboto, sans-serif; letter-spacing:.14em; color:#B80000; }
.qc.t-minimal { background:#fff; color:#111; } .qc.t-minimal .q { font-weight:500; }
.so-grid { display:grid; grid-template-columns:repeat(auto-fill, minmax(19rem, 1fr)); gap:.8rem; }
.so { border:1px solid #E3E8F0; border-radius:12px; padding:.75rem .85rem; display:grid; gap:.45rem; align-content:start; }
.so header { display:flex; justify-content:space-between; align-items:baseline; } .so header b { font:900 .95rem Roboto, sans-serif; }
.so .n { font:700 .72rem "Roboto Mono", monospace; color:#1B7F3B; } .so .n.over { color:#B80000; }
.so p { margin:0; font-size:.86rem; line-height:1.5; white-space:pre-wrap; }
.so button { justify-self:start; font:700 .72rem Roboto, sans-serif; color:#2F6FE0; background:#E8F0FE; border:0; border-radius:999px; padding:.3rem .65rem; cursor:pointer; }
.fu { display:grid; grid-template-columns:repeat(auto-fit, minmax(18rem, 1fr)); gap:1rem; }
.fu ul { list-style:none; margin:0; padding:0; display:grid; gap:.35rem; font-size:.86rem; }
.fu li { display:flex; justify-content:space-between; gap:.6rem; border-bottom:1px solid #EEF1F6; padding:.3rem 0; } .fu li a.m { color:#2F6FE0; font-weight:700; text-decoration:none; white-space:nowrap; }
.vt-find { font:500 .88rem Roboto, sans-serif; border:1.5px solid #D6E4FD; border-radius:999px; padding:.5rem .9rem; width:100%; max-width:24rem; margin:.4rem 0 .6rem; }
.vt-mis li { font-size:.86rem; }
@media (max-width: 900px) { .pk-sides { grid-template-columns:1fr; } }
"""

R3_JS = r"""
(function(){
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  // P2C: transcript search
  var tq = document.getElementById('pk-trq');
  if (tq) tq.addEventListener('input', function(){ var q = this.value.toLowerCase();
    [].forEach.call(document.querySelectorAll('#pk-tr button'), function(b){ b.hidden = q.length > 2 && b.textContent.toLowerCase().indexOf(q) < 0; }); });
  // P4B/P4C: the quote card studio. Each card keeps its own template and size
  // (Christopher, 24 October 2026: option B, 4:5 by default, with D's swipe).
  var Q = window.PK_QS || [], TPL = window.PK_TPL || [], side = 'all', grid = document.getElementById('qs-grid'), ST = {};
  var SW = {blue:'#4285f4', ink:'#16202e', paper:'#F7F1E3', bold:'#FBD85D', split:'#ffffff', photo:'#C9D3E3', headline:'#ffffff', minimal:'#f2f2f2'};
  function st(i){ return ST[i] || (ST[i] = {t: 'blue', r: 'r45'}); }
  function drive(id){ return 'https://drive.google.com/uc?export=download&id=' + encodeURIComponent(id); }
  function inner(x, i){
    var s = st(i), tpl = s.t, ratio = s.r, cap = ratio === 'r11' ? 200 : 260, txt = x.q;
    if (txt.length > cap) { var cut = txt.slice(0, cap), end = Math.max(cut.lastIndexOf('. '), cut.lastIndexOf('? '), cut.lastIndexOf('! '));
      txt = end > 80 ? cut.slice(0, end + 1) : cut.replace(/\s+\S*$/, '') + '…'; }
    var len = txt.length, cls = 'qc t-' + tpl + ' ' + ratio + (len > 170 ? ' xlong' : len > 110 ? ' long' : '');
    var q = tpl === 'ink' ? '<span>' + esc(txt) + '</span>' : esc(txt);
    var top = tpl === 'photo' ? '<div class="face" style="background-image:url(' + esc(x.ph || '') + ')"></div>' : tpl === 'headline' ? '<div class="kick">SAID IN PARLIAMENT</div>' :
      (tpl === 'minimal' || tpl === 'bold' ? '' : '<div class="mark">“</div>');
    var dots = TPL.map(function(t){ return '<button class="qs-sw' + (t[0] === tpl ? ' on' : '') + '" data-tpl="' + t[0] + '" title="' + esc(t[1]) + '" aria-label="' + esc(t[1]) + ' template" style="background:' + SW[t[0]] + '"></button>'; }).join('');
    var clip = x.v ? '<a class="qs-clip" href="' + drive(x.v) + '" title="' + esc(x.vl || '') + '">⬇ Clip</a>' + (x.vs ? '<a href="' + drive(x.vs) + '">Subtitles (.srt)</a>' : '')
                   : '<span class="pk-note" style="margin:0">No clip of this speaker yet</span>';
    return '<div class="qs-frame"><div class="' + cls + '" id="qc-' + i + '" style="--pc:' + esc(x.c || '#4285f4') + '"><div class="in">' + top +
      '<div class="q">' + (tpl === 'paper' || tpl === 'minimal' ? '“' + q + '”' : q) + '</div>' +
      '<div class="by">' + esc(x.n) + '<small>' + esc(x.r) + ' · ' + esc(x.d) + '</small></div><div class="brand">CITIZENGO</div></div></div>' +
      '<button class="qs-arrow l" data-step="-1" aria-label="Previous template">‹</button><button class="qs-arrow r" data-step="1" aria-label="Next template">›</button></div>' +
      '<div class="qs-strip"><span class="qs-sws">' + dots + '</span><span class="qs-rt"><button data-ratio="r45" class="' + (ratio === 'r45' ? 'on' : '') + '">4:5</button>' +
      '<button data-ratio="r11" class="' + (ratio === 'r11' ? 'on' : '') + '">1:1</button></span></div>' +
      '<div class="acts"><button data-png="' + i + '" class="p">Download PNG</button>' + clip + '<button data-copy="' + esc('"' + x.q + '" (' + x.n + ')') + '">Copy text</button>' +
      (x.h ? '<a href="' + esc(x.h) + '" target="_blank" rel="noopener">Hansard ↗</a>' : '') +
      (x.s === 'against' ? '<small class="pk-note" style="margin:0">picked by length, not judgement</small>' : '') + '</div>';
  }
  function draw(){ if (!grid) return; var list = Q.map(function(x, i){ return [x, i]; }).filter(function(p){ return side === 'all' || p[0].s === side; });
    grid.innerHTML = list.map(function(p){ return '<div class="qs-item" data-i="' + p[1] + '">' + inner(p[0], p[1]) + '</div>'; }).join('') || '<p class="pk-empty">No quote on this side.</p>'; }
  function redraw(item){ var i = +item.dataset.i; item.innerHTML = inner(Q[i], i); }
  function step(item, d){ var s = st(+item.dataset.i), k = TPL.map(function(t){ return t[0]; }).indexOf(s.t); s.t = TPL[(k + d + TPL.length) % TPL.length][0]; redraw(item); }
  var sideBar = document.getElementById('qs-side');
  if (sideBar) sideBar.addEventListener('click', function(ev){ var b = ev.target.closest('button'); if (!b) return;
    [].forEach.call(sideBar.querySelectorAll('button'), function(x){ x.classList.toggle('on', x === b); }); side = b.dataset.v; draw(); });
  if (grid) {
    grid.addEventListener('click', function(ev){ var item = ev.target.closest('.qs-item'); if (!item) return; var b;
      if ((b = ev.target.closest('[data-tpl]'))) { st(+item.dataset.i).t = b.dataset.tpl; redraw(item); }
      else if ((b = ev.target.closest('[data-ratio]'))) { st(+item.dataset.i).r = b.dataset.ratio; redraw(item); }
      else if ((b = ev.target.closest('[data-step]'))) { step(item, +b.dataset.step); } });
    var x0 = null, y0 = null;
    grid.addEventListener('touchstart', function(ev){ if (!ev.target.closest('.qs-frame')) return; x0 = ev.touches[0].clientX; y0 = ev.touches[0].clientY; }, {passive: true});
    grid.addEventListener('touchend', function(ev){ if (x0 == null) return; var dx = ev.changedTouches[0].clientX - x0, dy = ev.changedTouches[0].clientY - y0;
      var item = ev.target.closest('.qs-item'); x0 = null; if (item && Math.abs(dx) > 40 && Math.abs(dx) > Math.abs(dy)) step(item, dx < 0 ? 1 : -1); });
  }
  draw();
  document.addEventListener('click', function(ev){
    var b = ev.target.closest('[data-png]'); if (!b) return;
    var i = b.dataset.png, el = document.getElementById('qc-' + i), s = st(i);
    function go(){ var w = el.getBoundingClientRect().width;
      window.html2canvas(el, {scale: 1080 / w, useCORS: true, backgroundColor: null}).then(function(c){
        var a = document.createElement('a'); a.download = 'quote-' + i + '-' + s.t + '-' + (s.r === 'r11' ? '1x1' : '4x5') + '.png'; a.href = c.toDataURL('image/png'); a.click(); })
      .catch(function(){ alert('Could not make the image (a portrait from another site can block it): try another template.'); }); }
    if (window.html2canvas) go(); else { var sc = document.createElement('script'); sc.src = 'https://cdnjs.cloudflare.com/ajax/libs/html2canvas/1.4.1/html2canvas.min.js'; sc.onload = go; document.head.appendChild(sc); }
  });
  // P7: find a member in the division lists
  var vf = document.getElementById('vt-find');
  if (vf) vf.addEventListener('input', function(){ var q = this.value.toLowerCase();
    [].forEach.call(document.querySelectorAll('.pk-lob li'), function(li){ li.style.display = q.length > 1 && li.textContent.toLowerCase().indexOf(q) < 0 ? 'none' : ''; });
    if (q.length > 1) [].forEach.call(document.querySelectorAll('details.pk-div'), function(d){ d.open = true; }); });
})();
"""


def page(folder, names=None, site_dir=None):
    """One pack folder -> its page (unwrapped), or None when it has no pack.json."""
    row = pack(folder, names)
    if row is None:
        return None
    e = html.escape
    meta = json.loads(_read(os.path.join(folder, "pack.json")) or "{}")
    shots = shotlist(folder)
    qs = quotes(folder)
    key_by_name = {sp.get("name"): str(sp.get("key")) for sp in meta.get("speakers") or [] if sp.get("key")}
    scores = checklist_scores(folder)
    site_onside = {}
    times = quote_times(folder, shots)
    longest = {}
    for s in shots:                                       # fallback: the member's longest contribution
        if s["at"] is not None and s["seconds"] > longest.get(s["hansard"], {"seconds": -1})["seconds"]:
            longest[s["hansard"]] = s

    def cue(text, link):
        """(seconds into the footage, clock label) for a quote, or (None, "")."""
        at = times.get(text)
        if at is None and link in longest:
            at = longest[link]["at"]
        if at is None:
            return None, ""
        base = next((s["clock"] - s["at"] for s in shots if s["clock"] is not None and s["at"] is not None), 0)
        c = at + base
        return at, "{0:02d}:{1:02d}".format(c // 3600, c % 3600 // 60)
    roundup = _read(os.path.join(folder, "roundup.md"))
    report = _read(os.path.join(folder, "article.md")) or _read(os.path.join(folder, "report.md"))
    social = _read(os.path.join(folder, "social.md"))
    drive_url, vids, captions, doc_url = _drive_files(meta)
    event = meta.get("event")
    # An evidence session (src/evidencepack.py) links its transcript, not Hansard.
    hansard = meta.get("record_url") or "https://hansard.parliament.uk/{0}/{1}/debates/{2}/".format(meta.get("house", "Commons"), meta.get("date", ""), meta.get("ext_id", ""))
    record = meta.get("record_label") or "Hansard"
    footage = "https://parliamentlive.tv/Event/Index/{0}".format(event) if event else ""
    m = re.search(r"Generated ([0-9-]+ [0-9:]+)", roundup)
    nq = sum(len(q[3]) for q in qs)

    # ---- Video tab
    total = max([s["at"] + s["seconds"] for s in shots if s["at"] is not None] or [0])
    first = next((s["at"] for s in shots if s["at"] is not None), 0)
    line = "".join('<button class="k-{k}" style="left:{l:.2f}%;width:{w:.2f}%" data-at="{at}" data-label="{lab}" title="{lab}" aria-label="Play {lab}"></button>'.format(
        k=_who_kind(s), l=100.0 * s["at"] / total, w=max(100.0 * s["seconds"] / total, .3), at=s["at"],
        lab=e("{0}, {1}".format(s["speaker"], s["rose"]), quote=True)) for s in shots if s["at"] is not None and total)
    rail, cued = "", sorted(((cue(text, link), name, text) for name, _p, _s, items in qs for text, link in items),
                            key=lambda c: (c[0][0] is None, c[0][0] or 0))
    for (at, clock), name, text in cued:
        rail += ('<button class="pk-q" data-at="{at}" data-label="{lab}"><small>{rose}{name}</small>{text}</button>').format(
            at="" if at is None else at, lab=e("{0}, {1}".format(name, clock) if clock else name, quote=True),
            rose=e(clock + " · ") if clock else "", name=e(name), text=e(_trim(text)))
    if event:
        video = ('<div class="pk-player"><div><div class="pk-frame"><iframe id="pk-frame" title="Parliament footage of the debate" '
                 'allow="autoplay; fullscreen" data-base="{base}" src="{src}"></iframe></div>'
                 '<div class="pk-now"><span id="pk-now">Click a quote or a block on the bar to jump to that moment. Parliament\'s player sometimes says it\'s unavailable: click again in a moment.</span> '
                 '<a id="pk-out" href="{out}" data-base="{outbase}" target="_blank" rel="noopener">Open on Parliament TV ↗</a></div>'
                 '<div class="pk-line" aria-label="Who spoke when">{line}</div>'
                 '<div class="pk-key"><span><i class="k-yes"></i>Onside</span><span><i class="k-no"></i>Not onside</span>'
                 '<span><i class="k-un"></i>Not checked yet</span><span><i class="k-min"></i>Minister or chair</span></div></div>'
                 '<div class="pk-rail"><div class="lab">Key quotes · click to play</div>{rail}</div></div>').format(
            out=e(footage + "?in=" + _hms(first or 0), quote=True), outbase=e(footage + "?in=", quote=True),
            base=e(PLAYER.format(event, "", "True"), quote=True), src=e(PLAYER.format(event, _hms(first or 0), "False"), quote=True), line=line,
            rail=rail or '<p class="pk-empty">No quotes yet.</p>')
    else:
        video = '<p class="pk-empty">No Parliament footage was found for this debate.</p>'
    # Item 3 (20 October 2026): play a cut on the page, or download it (and
    # its captions) in one click -- for anyone the Shared Drive is shared
    # with, review board or not.
    cuts = "".join(
        '<div class="pk-cut"><button class="pk-cut-th" data-drive="{id}" data-label="{label}" aria-label="Play {label}" '
        'style="background-image:url(https://drive.google.com/thumbnail?id={id}&amp;sz=w480)">▶</button>'
        '<div><b>{label}</b><span>{mb} MB</span></div><div class="pk-cut-a">'
        '<button data-drive="{id}" data-label="{label}">▶ Play here</button>'
        '<a href="https://drive.google.com/uc?export=download&amp;id={id}">Download</a>{srt}</div></div>'.format(
            id=e(f["id"], quote=True), label=e(_video_label(f["name"]), quote=True), mb=round((f.get("bytes") or 0) / 1e6),
            srt='<a href="https://drive.google.com/uc?export=download&amp;id={0}">Captions</a>'.format(e(captions[f["name"]]["id"], quote=True))
            if captions.get(f["name"]) else "") for f in vids)
    if cuts:
        cuts_html = ('<div class="pk-gal">' + cuts + '</div><p class="pk-note">Clips play and download for anyone with access to the Automated Briefs '
                     'shared drive (Parliamentary Monitor folder). ' + ('<a href="{0}" target="_blank" rel="noopener">Open the folder</a> to download them all at once.'.format(
                         e(drive_url, quote=True)) if drive_url else "") + '</p>')
    elif any(p == "Videos" for p in row["parts"]):
        cuts_html = '<p class="pk-empty">The cuts for this debate were made before packs went to Drive, so they are on the laptop only. Ask for them to be uploaded.</p>'
    else:
        cuts_html = '<p class="pk-empty">No cuts yet. The social cut and speech clips are made from the speakers scored onside.</p>'
    tr = transcript(folder, shots)
    tr_html = ('<div class="pk-panel"><h3>Transcript</h3><input class="pk-trq" id="pk-trq" type="search" placeholder="Find words in the debate" '
               'aria-label="Find words in the transcript"><div class="pk-tr" id="pk-tr">' + "".join(
                   '<button data-at="{0}" data-label="{1}"><small>{2}</small><b>{3}</b> {4}</button>'.format(
                       at, e("{0}, {1}".format(nm, ck), quote=True), e(ck), e(nm), e(body)) for at, ck, nm, body in tr) +
               '</div><p class="pk-note">Hansard\'s words; click any line to play from it.</p></div>') if tr else ""
    video_tab = ('<section data-pane="video"><div class="pk-panel">' + video + '</div>' + tr_html +
                 '<div class="pk-panel"><h3>Cuts and speech clips</h3>' + cuts_html +
                 '<p class="pk-note">Footage is Parliament\'s, licensed by the Parliamentary Recording Unit. Its terms restrict use in '
                 'political campaigning and advertising: check them before a clip goes into anything public.</p></div></section>')

    # ---- Summary: the round-up's opening, without its title and speaker table
    summary_md = re.split(r"\n## ", roundup, maxsplit=1)[0]
    summary_md = re.sub(r"^\*[^\n]*Generated[^\n]*\*\s*$", "", summary_md, flags=re.M)
    summary_tab = '<section data-pane="summary"><div class="pk-panel pk-md">' + (markdown(summary_md, drop_title=True) or '<p class="pk-empty">No round-up yet.</p>') + '</div></section>'

    doc_bar = ('<p class="pk-doc"><a href="{0}" target="_blank" rel="noopener">Open as a Google Doc ↗</a> · in this debate\'s Drive folder, '
               'for comments and sign-off. Edits there stay until the report itself is redrafted.</p>'.format(e(doc_url, quote=True)) if doc_url and report else "")
    report_tab = '<section data-pane="report"><div class="pk-panel pk-md">' + doc_bar + (
        markdown(report) if report else '<p class="pk-empty">No report yet.</p>') + '</div></section>'

    qcards = ""
    for name, party, seat, items in qs:
        for text, link in items:
            at, clock = cue(text, link)
            qcards += ('<div class="pk-quote"><q>{text}</q><div class="who">{tag}{name}{seat}</div><div class="acts">'
                       '<button data-copy="{copy}">Copy</button>{play}'
                       '<a href="{link}" target="_blank" rel="noopener">' + e(record) + ' ↗</a></div></div>').format(
                qattr=e(text, quote=True), key=e(key_by_name.get(name, ""), quote=True),
                text=e(text), tag=_ptag(party), name=profile_link(e(name), key_by_name.get(name), row["house"]), seat=e(" · " + seat) if seat else "",
                copy=e('"{0}" ({1}, {2})'.format(text, name, party), quote=True),
                play='<button data-at="{0}" data-label="{1}">▶ Play {2}</button>'.format(at, e("{0}, {1}".format(name, clock), quote=True), e(clock))
                if at is not None else "", link=e(link, quote=True))
    quotes_tab = '<section data-pane="quotes"><div class="pk-panel">' + (
        '<div class="pk-quotes">' + qcards + '</div><p class="pk-note">Whole sentences from speakers scored onside, each linked to its paragraph in Hansard.</p>'
        if qcards else '<p class="pk-empty">No quotes yet: they are taken from speakers scored onside.</p>') + '</div></section>'

    speakers = {}
    for s in shots:
        p = speakers.setdefault(s["speaker"], {"rows": [], **s})
        p["rows"].append(s)
    # ---- Who spoke: record, surprises, groups, votes (4C and 5C)
    area_full = primary_area(meta, names or {})
    recs = records(site_dir, row["house"], area_full) if site_dir and area_full else {}
    grp = groups(site_dir) if site_dir else {}
    votes = fetch_votes(folder) if row["house"] == "Commons" else []
    good = good_sides(site_dir) if site_dir else {}
    vote_of = []                                   # per division: {member id: 'aye' | 'no'}
    for v in votes:
        vote_of.append({**{m[0]: "aye" for m in v["ayes"]}, **{m[0]: "no" for m in v["noes"]}})

    def cell_vote(i, mid):
        side = vote_of[i].get(mid) if mid else None
        g = good.get(str(votes[i]["id"]))
        if not side:
            return '<span class="v-none">Didn\'t vote</span>', None
        label = "Aye" if side == "aye" else "No"
        if not g:
            return label, None
        bad = side != g
        return '<span class="{0}">{1} · {2}</span>'.format("v-bad" if bad else "v-good", label, "against us" if bad else "with us"), bad

    sp_rows, sur_cards, counts = "", "", {"surprise": 0, **{k: 0 for k, _ in GROUP_LABELS}}
    for name, p in speakers.items():
        secs = sum(r["seconds"] for r in p["rows"])
        key = key_by_name.get(name, "")
        state, by = scores.get(key, (p["onside"], ""))
        verdict = ({"yes": '<span class="v-yes">Yes</span>', "no": '<span class="v-no">No</span>'}.get(state, '<span class="v-un">Not scored yet</span>') +
                   ('<small>by {0}</small>'.format(e(by)) if by else ""))
        minister = not p["party"]
        if minister:
            verdict = '<span class="v-un">Minister or chair</span>'
        rec = recs.get(key) if key.isdigit() else None
        vcells, voted_bad = [], None
        for i in range(len(votes)):
            html_, bad = cell_vote(i, key)
            vcells.append("<td>" + html_ + "</td>")
            if bad and good.get(str(votes[i]["id"])):
                voted_bad = True
        why = None if minister or not key.isdigit() or not area_full else surprise(said_side(p["direction"], state), (None if rec is None else (1 if rec > 0 else -1 if rec < 0 else 0)), area_full, voted_bad)
        gs = [k for k, _ in GROUP_LABELS if key in grp.get(k, set())]
        for g_ in gs:
            counts[g_] += 1
        if why:
            counts["surprise"] += 1
            sur_cards += '<div><b>{tag}{name}</b><span>{why}</span>{play}</div>'.format(
                tag=_ptag(p["party"]), name=profile_link(e(name), key, row["house"]), why=e(why),
                play='<button data-at="{0}" data-label="{1}">▶ {2}</button>'.format(p["at"], e("{0}, {1}".format(name, p["rose"]), quote=True), e(p["rose"]))
                if p["at"] is not None else "")
        play = ('<button data-at="{0}" data-label="{1}">▶ {2}</button>'.format(p["at"], e("{0}, {1}".format(name, p["rose"]), quote=True), e(p["rose"]))
                if p["at"] is not None else "")
        sp_rows += ('<tr class="{hot}" data-g="{g}"><td>{tag}<b>{name}</b><small>{seat}</small>{flag}</td><td>{rose}</td><td>{n}</td><td>{mins}</td>'
                    '<td>{dir}</td><td>{rec}</td>{votes}<td>{verdict}</td><td>{play}</td></tr>').format(
            hot="pk-hot" if why else "", g=" ".join(gs + (["surprise"] if why else [])), tag=_ptag(p["party"]),
            name=profile_link(e(name), key, row["house"]), seat=e(p["seat"]),
            flag='<span class="pk-flag">⚑ {0}</span>'.format(e(why)) if why else "", rose=e(p["rose"]), n=len(p["rows"]),
            mins=e("{0} min".format(max(1, round(secs / 60)))), dir=e(p["direction"]),
            rec="" if minister or not area_full else _rec_chip(rec), votes="".join(vcells), verdict=verdict, play=play)

    def filters(scope, total):
        chips = ['<button class="on" data-f="all">Everyone<em>{0}</em></button>'.format(total)]
        if scope == "who" and counts["surprise"]:
            chips.append('<button data-f="surprise">Surprises<em>{0}</em></button>'.format(counts["surprise"]))
        if scope != "who":
            chips.append('<button data-f="speaker">Spoke in this debate</button>')
        for k, label in GROUP_LABELS:
            if scope != "who" or counts[k]:
                chips.append('<button data-f="{0}">{1}{2}</button>'.format(k, label, "<em>{0}</em>".format(counts[k]) if scope == "who" else ""))
        return '<div class="pk-filt" data-scope="{0}"><span class="lbl">Who</span>{1}</div>'.format(scope, "".join(chips))

    vote_heads = "".join("<th>{0}</th>".format(e(_short_div(v["title"]))) for v in votes)
    surprises = ('<div class="pk-sur"><h3>{0} surprise{1} worth following up</h3><div class="pk-sur-l">{2}</div></div>'.format(
        counts["surprise"], "" if counts["surprise"] == 1 else "s", sur_cards) if sur_cards else "")
    issue_label = short_area(area_full) if area_full else "the issue"
    table = ('<table class="pk-sp" id="pk-who"><thead><tr><th>Speaker</th><th>Rose</th><th>Contributions</th><th>On their feet</th><th>Said (stance pass)</th>'
             '<th>{0}</th>{1}<th>Onside (scored)</th><th>Footage</th></tr></thead><tbody>'.format(
                 e("5CA on " + issue_label.lower()) if area_full else "5CA (several issues)", vote_heads) + sp_rows + '</tbody></table>')

    speaker_ids = {key_by_name.get(n, "") for n in speakers}
    div_html = ""
    for i, v in enumerate(votes):
        g = good.get(str(v["id"]))
        sides = (("ayes", "Ayes", "aye"), ("noes", "Noes", "no"))
        cols = ""
        for k, label, side in sides:
            items = ""
            for mid, mname, party, seat in sorted(v[k], key=lambda m: m[1].split()[-1]):
                gs = [x for x, _ in GROUP_LABELS if mid in grp.get(x, set())] + (["speaker"] if mid in speaker_ids else [])
                flag = ""
                if mid in speaker_ids and g:
                    sp = next((pp for nn, pp in speakers.items() if key_by_name.get(nn) == mid), None)
                    if sp and said_side(sp["direction"], scores.get(mid, (sp["onside"], ""))[0]) > 0 and side != g:
                        flag = '<span class="pk-flag">⚑ spoke with us</span>'
                items += '<li class="{0}" data-g="{1}">{2}{3}{4}</li>'.format("sp" if mid in speaker_ids else "", " ".join(gs), _ptag(party),
                                                                     profile_link(e(mname), mid, row["house"]), flag)
            cols += '<div class="{0}"><h5>{1} · {2}{3}</h5><ul>{4}</ul></div>'.format(
                "neutral" if not g else ("good" if side == g else "bad"), label, v["aye_count" if side == "aye" else "no_count"] or len(v[k]),
                "" if not g else (" (with us)" if side == g else " (against us)"), items)
        won = None if not g else ((v["aye_count"] or 0) > (v["no_count"] or 0)) == (g == "aye")
        div_html += ('<details class="pk-div"{open}><summary>Division {num} · {time} · {title} <span class="mu">Ayes {a} · Noes {n}</span>{res}</summary>'
                     '{filt}<div class="pk-lob">{cols}</div></details>').format(
            open=" open" if i == len(votes) - 1 else "", num=e(str(v.get("number") or "")), time=e(v.get("time") or ""), title=e(_short_div(v["title"])),
            a=v["aye_count"], n=v["no_count"], res="" if won is None else (' <span class="pill ok">A win</span>' if won else ' <span class="pill bad">A loss</span>'),
            filt=filters("div", len(v["ayes"]) + len(v["noes"])), cols=cols)
    votes_html = ('<div class="pk-panel"><h3>How every MP voted</h3><p class="pk-note" style="margin:0">Speakers in this debate in bold. Filter to the '
                  'Cabinet, Shadow Cabinet, ministers or marginal seats.</p>' + div_html + '</div>') if votes else ""
    who_tab = ('<section data-pane="who">' + surprises + '<div class="pk-panel">' + (filters("who", len(speakers)) +
        '<div style="overflow-x:auto">' + table + '</div>' if sp_rows else '<p class="pk-empty">No speakers recorded.</p>') +
        '<p class="pk-note">Onside is scored by the monitor: by the vote where the debate ended in one, otherwise by the stance pass\'s '
        'reading of the member\'s own words. Only onside speakers are quoted or clipped. Highlighted rows are surprises: what they said, '
        'or how they voted, differs from their 5CA record.</p></div></section>')

    # 5C: the result under the title when the debate ended in a vote
    result_bar, wins = "", []
    if votes:
        bars = ""
        for v in votes:
            g = good.get(str(v["id"]))
            won = None if not g else ((v["aye_count"] or 0) > (v["no_count"] or 0)) == (g == "aye")
            wins.append(won)
            passed = (v["aye_count"] or 0) > (v["no_count"] or 0)
            bars += ('<div class="{cls}"><b class="t">{tag}</b><span><b>{title}</b>: Ayes {a}, Noes {n} ({res}, division {num}, {time})</span>'
                     '</div>').format(
                cls="" if won is None else ("win" if won else "loss"), tag="Vote" if won is None else ("A win" if won else "A loss"),
                title=e(_short_div(v["title"])), a=v["aye_count"], n=v["no_count"], res="agreed" if passed else "defeated",
                num=e(str(v.get("number") or "")), time=e(v.get("time") or ""))
        result_bar = '<div class="pk-res">' + bars + '</div>'
    result_bar_inner = result_bar

    # ---- round 3 (24 October 2026): sides, quote studio, social drafts, follow-up, votes, info card
    from src import parties as _parties
    side_of = {}
    for name_, p_ in speakers.items():
        if not p_["party"]:
            continue
        st_ = scores.get(key_by_name.get(name_, ""), (p_["onside"], ""))[0]
        sd_ = said_side(p_["direction"], st_)
        side_of[name_] = "for" if sd_ > 0 else "against" if sd_ < 0 else "neutral"

    def side_list(which):
        names_ = sorted((n_ for n_, v_ in side_of.items() if v_ == which), key=lambda n_: -len(speakers[n_]["rows"]))
        return "".join('<li>{0}{1}<small>{2} · {3}</small></li>'.format(
            _ptag(speakers[n_]["party"]), profile_link(e(n_), key_by_name.get(n_), row["house"]), e(speakers[n_]["seat"]),
            "{0} contribution{1}".format(len(speakers[n_]["rows"]), "" if len(speakers[n_]["rows"]) == 1 else "s")) for n_ in names_) or '<li class="mu">None</li>'
    n_for, n_against = sum(1 for v_ in side_of.values() if v_ == "for"), sum(1 for v_ in side_of.values() if v_ == "against")
    sides_html = ('<div class="pk-sides"><div class="f"><h3>For us · {0}</h3><ul>{1}</ul></div><div class="a"><h3>Against us · {2}</h3><ul>{3}</ul></div></div>').format(
        n_for, side_list("for"), n_against, side_list("against"))

    clip_base = next((s_["clock"] - s_["at"] for s_ in shots if s_["clock"] is not None and s_["at"] is not None), 0)
    clips_ = []
    for f_ in vids:
        m_ = re.match(r"speech-\d+-(.+?)-(\d{2})(\d{2})(\d{2})(-4x5)?(-trim)?\.mp4$", f_.get("name", ""))
        if m_:
            clips_.append((m_.group(1), int(m_.group(2)) * 3600 + int(m_.group(3)) * 60 + int(m_.group(4)), bool(m_.group(5)), bool(m_.group(6)), f_))

    def clip_for(name_, at_):
        """The speaker's speech clip nearest the quote (starting at or before it
        where one does), the 4:5 cut first: (video id, captions id, label)."""
        slug_ = re.sub(r"[^a-z0-9]+", "-", (name_ or "").lower()).strip("-")
        mine_ = [c_ for c_ in clips_ if c_[0] == slug_ or slug_.endswith(c_[0]) or c_[0].endswith(slug_)]
        if not mine_:
            return None
        when_ = None if at_ is None else at_ + clip_base
        mine_.sort(key=lambda c_: (when_ is not None and c_[1] > when_ + 60, abs((when_ or c_[1]) - c_[1]), not c_[2], c_[3]))
        f_ = mine_[0][4]
        cap_ = captions.get(f_["name"])
        return {"v": f_["id"], "vs": cap_["id"] if cap_ else "", "vl": _video_label(f_["name"])}

    try:
        long_date = datetime.date.fromisoformat(row["date"]).strftime("%-d %B %Y")
    except ValueError:
        long_date = row["date"]
    studio = []
    for name_, party_, seat_, items_ in qs:
        k_ = key_by_name.get(name_, "")
        for text_, link_ in items_:
            at_, _c = cue(text_, link_)
            studio.append(dict({"q": text_, "n": name_, "k": k_, "r": PARTY_NAMES.get(party_, party_) + (", " + seat_ if seat_ else ""), "d": long_date,
                                "s": "for", "a": at_, "h": link_, "c": _parties.info(PARTY_NAMES.get(party_, party_))[0] if party_ else "#5B6770",
                                "ph": "https://members-api.parliament.uk/api/Members/{0}/Thumbnail".format(k_) if k_.isdigit() else ""},
                               **(clip_for(name_, at_) or {})))
    for name_, party_, seat_, text_, at_ in against_quotes(folder, speakers):
        k_ = key_by_name.get(name_, "")
        studio.append(dict({"q": text_, "n": name_, "r": PARTY_NAMES.get(party_, party_) + (", " + seat_ if seat_ else ""), "d": long_date,
                            "s": "against", "a": at_, "h": "", "c": _parties.info(PARTY_NAMES.get(party_, party_))[0] if party_ else "#5B6770",
                            "ph": "https://members-api.parliament.uk/api/Members/{0}/Thumbnail".format(k_) if k_.isdigit() else ""},
                           **(clip_for(name_, at_) or {})))
    quotes_tab = ('<section data-pane="quotes"><div class="pk-panel"><div class="qs-bar">'
                  '<div class="seg" id="qs-side"><button data-v="all" class="on">All</button><button data-v="for">For us</button><button data-v="against">Against</button></div>'
                  '</div>'
                  '<div class="qs-grid" id="qs-grid"></div><p class="pk-note">For us: whole sentences from speakers scored onside, each linked to Hansard. '
                  'Against: one sentence from each speaker read as against us, picked by length, not judgement. Each card has its own template and size '
                  '(swipe or use the arrows to try templates); Download makes a 1080-pixel PNG. Clip downloads the speaker\'s clip and its subtitles from Drive. '
                  'Portraits are Parliament\'s (CC BY 3.0).</p></div>'
                  '<script>window.PK_TPL = ' + json.dumps(CARD_TEMPLATES) + ';window.PK_QS = ' + json.dumps(studio, ensure_ascii=False).replace("</", "<\\/") + ';</script></section>') if studio else \
        '<section data-pane="quotes"><div class="pk-panel"><p class="pk-empty">No quotes yet: they are taken from speakers scored onside.</p></div></section>'
    nq = sum(1 for x_ in studio if x_["s"] == "for")

    drafts = social_drafts(social)
    so_html = '<div class="so-grid">' + "".join(
        '<div class="so"><header><b>{0}</b><span class="n{1}">{2}{3}</span></header><p>{4}</p><button data-copy="{5}">Copy</button></div>'.format(
            e(pl), " over" if SOCIAL_LIMITS.get(pl.lower()) and len(body) > SOCIAL_LIMITS[pl.lower()] else "", len(body),
            "/{0}".format(SOCIAL_LIMITS[pl.lower()]) if SOCIAL_LIMITS.get(pl.lower()) and SOCIAL_LIMITS[pl.lower()] < 10000 else " characters",
            e(body), e(body, quote=True)) for pl, body in drafts) + '</div>' if drafts else ""

    mail = contacts()
    thank = [n_ for n_, v_ in side_of.items() if v_ == "for"]
    lobby = [n_ for n_, v_ in side_of.items() if v_ == "neutral"]

    def fu_list(ns):
        return "".join('<li><span>{0}{1}</span>{2}</li>'.format(
            _ptag(speakers[n_]["party"]), profile_link(e(n_), key_by_name.get(n_), row["house"]),
            '<a class="m" href="mailto:{0}">✉ {0}</a>'.format(e(mail[key_by_name[n_]], quote=True)) if mail.get(key_by_name.get(n_, "")) else '<span class="mu">no email held</span>')
            for n_ in sorted(ns, key=lambda n_: n_.split()[-1])) or '<li class="mu">None</li>'
    nxt_ = next_step(site_dir, row["title"], row["date"])
    followup_tab = ('<section data-pane="followup"><div class="fu"><div class="pk-panel"><h3>Thank · {0}</h3><p class="pk-note" style="margin-top:0">Spoke for us.</p><ul>{1}</ul></div>'
                    '<div class="pk-panel"><h3>Lobby · {2}</h3><p class="pk-note" style="margin-top:0">Spoke, but neither for nor against us.</p><ul>{3}</ul></div>'
                    '<div class="pk-panel"><h3>What happens next</h3><p>{4}</p></div></div>'
                    '<p class="pk-note">A list for staff to work through by hand: the monitor never sends anything. Emails are Parliament\'s published addresses.</p></section>').format(
        len(thank), fu_list(thank), len(lobby), fu_list(lobby), e(nxt_ or "Nothing scheduled yet for this business."))

    mis = []
    for i_, v_ in enumerate(votes):
        g_ = good.get(str(v_["id"]))
        if not g_:
            continue
        for n_, sd_ in side_of.items():
            mid_ = key_by_name.get(n_, "")
            vote_ = vote_of[i_].get(mid_)
            if not vote_ or sd_ == "neutral":
                continue
            if (sd_ == "for") != (vote_ == g_):
                mis.append('<li>{0}{1} spoke {2} us but voted {3} on {4}</li>'.format(
                    _ptag(speakers[n_]["party"]), profile_link(e(n_), mid_, row["house"]), "with" if sd_ == "for" else "against",
                    "against us" if sd_ == "for" else "with us", e(_short_div(v_["title"]))))
    votes_tab = ('<section data-pane="votes">' + ('<div class="pk-panel">' + result_bar_inner + '<input class="vt-find" id="vt-find" type="search" '
                 'placeholder="Find a member in the lists" aria-label="Find a member">' + '</div>' if votes else "") +
                 ('<div class="pk-panel"><h3>Said one thing, voted another · {0}</h3><ul class="vt-mis">{1}</ul></div>'.format(len(mis), "".join(mis)) if mis else "") +
                 (votes_html or '<div class="pk-panel"><p class="pk-empty">This debate did not end in a recorded vote.</p></div>') + '</section>')

    sum_kind = "" if not votes else next(("win" if w_ else "loss" for w_ in reversed(wins) if w_ is not None), "")
    last = votes[-1] if votes else None
    if last:
        passed_ = (last["aye_count"] or 0) > (last["no_count"] or 0)
        head_ = "{0}: {1} {2}, Ayes {3} to Noes {4}".format({"win": "A win", "loss": "A loss"}.get(sum_kind, "The vote"),
                                                          _short_div(last["title"]), "agreed" if passed_ else "defeated", last["aye_count"], last["no_count"])
    else:
        head_ = "{0} spoke; {1} for us, {2} against".format(len(side_of), n_for, n_against)
    bullets = ["{0} of {1} speakers argued for us; {2} against".format(n_for, len(side_of), n_against)]
    bullets += ["{0}: Ayes {1}, Noes {2}{3}".format(_short_div(v_["title"]), v_["aye_count"], v_["no_count"],
                                                     "" if w_ is None else " (with us)" if w_ else " (against us)") for v_, w_ in zip(votes[:-1], wins[:-1])]
    bullets.append("{0} key quote{1} · {2} of footage · {3} contributions".format(
        nq, "" if nq == 1 else "s", "{0}h {1:02d}m".format(total // 3600, total % 3600 // 60) if total >= 3600 else "{0}m".format(total // 60),
        row["contributions"] or len(shots)))
    if nxt_:
        bullets.append("Next: " + nxt_)
    info_card = '<div class="pk-info {0}"><h2>{1}</h2><ul>{2}</ul></div>'.format(sum_kind, e(head_), "".join("<li>{0}</li>".format(e(b_)) for b_ in bullets))
    who_tab = who_tab.replace('<section data-pane="who">', '<section data-pane="who">' + sides_html, 1)

    asks = [r for r in site_inputs(folder).get("requests") or []]
    # No requests to the content engine from here (Christopher, 25 October 2026:
    # the packs "should act as a standalone self-sufficient app"); the drafts it
    # already made are shown below as text to copy.
    ask_box = ""
    social_tab = '<section data-pane="social">' + ask_box + '<div class="pk-panel">' + (
        so_html or (markdown(social, drop_title=True) if social else '<p class="pk-empty">No social posts yet: ask for them above.</p>')) + (
        '<p class="pk-note">Drafts to copy and edit; the count is against each platform\'s limit. Nothing is posted from here.</p>' if so_html else "") + '</div></section>'

    files = [("Hansard: the full debate", hansard, "hansard.parliament.uk") if record == "Hansard" else
             ("The committee's transcript of the session", hansard, "committees.parliament.uk")]
    if footage:
        files.append(("Parliament TV: the whole sitting", footage, "parliamentlive.tv"))
    if drive_url:
        files.append(("Drive folder: every cut, clip and caption file", drive_url, "Parliamentary Monitor"))
    if doc_url:
        files.append(("The report as a Google Doc", doc_url, "Google Docs"))
    # No link to the pack's folder on GitHub: the repo is private since 22
    # October 2026, so staff without access would land on a 404.
    files_tab = '<section data-pane="files"><div class="pk-panel"><div class="pk-files">' + "".join(
        '<a href="{0}" target="_blank" rel="noopener">{1}<span>{2}</span></a>'.format(e(u, quote=True), e(t), e(s)) for t, u, s in files) + '</div></div></section>'

    tabs = (("video", "Video", ""), ("summary", "Summary", ""), ("report", "Report", ""), ("quotes", "Quote cards", len(studio) or ""),
            ("who", "Who spoke", len(speakers) or ""), ("votes", "Votes", len(votes) or ""), ("social", "Social", ""),
            ("followup", "Follow-up", ""), ("files", "Files", ""))
    tab_bar = '<nav class="pk-tabs" role="tablist" id="pk-tabs" data-pack="' + e(row["slug"], quote=True) + '">' + "".join(
        '<button data-tab="{0}" role="tab">{1}{2}</button>'.format(k, label, "<em>{0}</em>".format(n) if n != "" else "") for k, label, n in tabs) + '</nav>'

    try:
        when = datetime.date.fromisoformat(row["date"]).strftime("%A %-d %B %Y")
    except ValueError:
        when = row["date"]
    head = brand.header("Debate pack · {0} · {1}".format(e(row["place"]), e(when)), e(row["title"]))
    pills = ""                                     # no issue or check pills (Christopher, 20 October 2026)
    links = '<a class="b" href="/debate-packs.html">← All packs</a><a class="b" href="{0}" target="_blank" rel="noopener">{1} ↗</a>'.format(e(hansard, quote=True), e(record)) + (
        '<a class="b" href="{0}" target="_blank" rel="noopener">Parliament TV ↗</a>'.format(e(footage, quote=True)) if footage else "") + (
        '<a class="b" href="{0}" target="_blank" rel="noopener">Drive folder ↗</a>'.format(e(drive_url, quote=True)) if drive_url else "")
    onside_n = sum(1 for n_, p in speakers.items() if scores.get(key_by_name.get(n_, ""), (p["onside"], ""))[0] == "yes" and p["party"])
    stats = [(row["speakers"], "speakers"), (row["contributions"] or len(shots), "contributions"), (onside_n, "onside"),
             (nq, "key quotes"), ("{0}h {1:02d}m".format(total // 3600, total % 3600 // 60) if total >= 3600 else "{0}m".format(total // 60), "footage")]
    stat_html = '<div class="pk-stats">' + "".join('<div><b>{0}</b><span>{1}</span></div>'.format(e(str(v)), e(k)) for v, k in stats) + '</div>'

    return ("<!doctype html><html lang=\"en-GB\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
            "<title>" + e(row["title"]) + " · Debate pack</title>"
            "<link href=\"https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&family=Roboto+Mono:wght@500&display=swap\" rel=\"stylesheet\">"
            "<style>body{font-family:Roboto,-apple-system,'Segoe UI',sans-serif;color:#20242a;margin:0}/*__BRAND_CSS__*/"
            "/*__PARTY_CSS__*/" + CSS + PAGE_CSS + VOTE_CSS + R3_CSS + "</style></head><body>" + head +
            '<div class="pk-meta">' + links + pills + '</div>' + info_card + tab_bar +
            video_tab + summary_tab + report_tab + quotes_tab + who_tab + votes_tab + social_tab + followup_tab + files_tab +
            ('<p class="pk-note">Pack generated ' + e(m.group(1)) + '.</p>' if m else "") +
            "<script>" + PAGE_SCRIPT + R3_JS + "</script></body></html>")


def _trim(text, n=220):
    return text if len(text) <= n else text[:n].rsplit(" ", 1)[0] + "…"


def write_pages(site_dir, root=PACKS):
    """Every UK pack's page at site_dir/debate-packs/<slug>.html; returns the slugs written."""
    from src import home_page, parties
    out_dir = os.path.join(site_dir, "debate-packs")
    os.makedirs(out_dir, exist_ok=True)
    names = _area_names()
    done = []
    for folder in sorted(glob.glob(os.path.join(root, "*", ""))):
        slug = os.path.basename(folder.rstrip(os.sep))
        if not UK_DIR.match(slug):
            continue
        html_page = page(folder, names, site_dir)
        if html_page is None:
            continue
        rel = "debate-packs/{0}.html".format(slug)
        with open(os.path.join(site_dir, rel), "w", encoding="utf-8") as handle:
            handle.write(home_page.wrap(parties.inject(brand.inject(html_page)), rel))
        thumb = os.path.join(folder, "thumb.jpg")              # tools/pack_thumbs.py
        if os.path.exists(thumb):
            shutil.copyfile(thumb, os.path.join(out_dir, slug + ".jpg"))
        done.append(slug)
    return done


PREP_CSS = """
.pr-checks { display:flex; flex-wrap:wrap; gap:.35rem; margin-bottom:1rem; }
.pr-checks span { font:700 .74rem Roboto, sans-serif; padding:.35rem .6rem; border-radius:999px; background:#DFF3E5; color:#1E6B34; }
.pr-checks span.no { background:#EEF1F6; color:#8A9097; }
.pr-grid { display:grid; grid-template-columns:repeat(auto-fit, minmax(18rem, 1fr)); gap:1rem; }
.pr-grid ul { margin:0; padding-left:1rem; display:grid; gap:.4rem; font-size:.88rem; }
"""


def write_prep_pages(site_dir, root=PACKS, today=None):
    """P8A (Christopher, 24 October 2026): a pack exists before its debate.
    Each announced debate on Coming up gets debate-packs/prep/<date>-<title>.html:
    what's at stake, who is likely to speak (our strongest allies and opponents
    on its issue in that House, from the 5CA), our lines (what was said before on
    the issue, from earlier packs) and the video, which comes after."""
    from src import home_page, parties
    e = html.escape
    out_dir = os.path.join(site_dir, "debate-packs", "prep")
    os.makedirs(out_dir, exist_ok=True)
    for old in glob.glob(os.path.join(out_dir, "*.html")):
        os.remove(old)
    names = _area_names()
    n = 0
    for g in upcoming(site_dir, today):
        area = g["areas"][0]
        house = g["house"] or "Commons"
        allies, opp = _members_on(site_dir, house, area)
        past = _past_quotes(root, area, names, limit=5)
        when = ", ".join(_day(d) for d in g["dates"])
        checks = [("What's at stake", bool(g.get("why"))), ("Who's likely to speak", bool(allies or opp)), ("Our lines", bool(past)),
                  ("Video and quotes (after the debate)", False)]
        body = (brand.header("Prep sheet · {0} · {1}".format(e(g["where"]), e(when)), e(g["title"])) +
                '<div class="pk-meta"><a class="b" href="/debate-packs.html#coming">← Coming up</a>' +
                ('<a class="b" href="{0}" target="_blank" rel="noopener">What\'s On ↗</a>'.format(e(g["url"], quote=True)) if g.get("url") else "") +
                '<a class="b" href="/tracker/#item/{0}">In the tracker</a></div>'.format(e(g.get("id") or "", quote=True)) +
                '<div class="pr-checks">' + "".join('<span class="{0}">{1}{2}</span>'.format("" if ok else "no", "✓ " if ok else "", e(t)) for t, ok in checks) + '</div>'
                '<div class="pr-grid"><div class="pk-panel"><h3>What\'s at stake</h3><p>{0}</p><p class="pk-note">{1}{2}</p></div>'.format(
                    e(g.get("why") or "The monitor has no note on this debate yet."), e(", ".join(short_area(a) for a in g["areas"])),
                    e(" · led by " + g["lead"]) if g.get("lead") else "") +
                '<div class="pk-panel"><h3>Who\'s likely to speak</h3><h4 class="pk-note">Strongest with us on {0} ({1})</h4><div class="cu-ms">{2}</div>'
                '<h4 class="pk-note">Strongest against</h4><div class="cu-ms">{3}</div></div>'.format(
                    e(short_area(area).lower()), e(house), _who_list(allies, 10, house), _who_list(opp, 6, house)) +
                '<div class="pk-panel"><h3>Our lines</h3><ul>{0}</ul></div></div>'.format(
                    "".join('<li>“{0}” <span class="mu">{1}, {2} · <a href="/debate-packs/{3}.html#quotes">{4}</a></span></li>'.format(
                        e(_trim(q, 220)), e(nm), e(pt), e(slug, quote=True), e(t)) for q, nm, pt, t, slug in past)
                    or '<li class="mu">No earlier pack on this issue.</li>') +
                '<p class="pk-note">After the debate this becomes its pack: the evening check adds the video, the round-up, the quotes and who spoke.</p>')
        page_html = ("<!doctype html><html lang=\"en-GB\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
                     "<title>" + e(g["title"]) + " · Prep sheet</title><link href=\"https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&family=Roboto+Mono:wght@500&display=swap\" rel=\"stylesheet\">"
                     "<style>body{font-family:Roboto,-apple-system,'Segoe UI',sans-serif;color:#20242a;margin:0}/*__BRAND_CSS__*//*__PARTY_CSS__*/" + CSS + CU_CSS + PAGE_CSS + PREP_CSS +
                     "</style></head><body>" + body + "</body></html>")
        rel = "debate-packs/prep/{0}.html".format(prep_slug(g))
        with open(os.path.join(site_dir, rel), "w", encoding="utf-8") as handle:
            handle.write(home_page.wrap(parties.inject(brand.inject(page_html)), rel))
        n += 1
    return n


# ---------------------------------------------------------------- coming up
#
# Debate packs item 7 (Christopher, 20 October 2026): key debates on our
# ground that are announced but haven't happened, each with a prep sheet --
# who leads it, our strongest allies and opponents on its issue in that
# House (the 5CA placements), and what's already been said on it in earlier
# packs. Read from what the deploy has already built: the tracker's dated
# events (partner_site/tracker/) and the 5CA matrices.

HIDDEN = {"Migration"}                       # collated, never campaigned
_DAYN = re.compile(r"\s*[-–(]+\s*(committee stage\s*)?\(?day \d+\)?\s*$", re.I)
# "11.30am, Commons Debate. " and, for a committee (17 December 2026), "4.00pm, Joint Oral evidence. ": the
# What's On label's time and kind, which the card shows in its own place.
_TIMED = re.compile(r"^(?:\d{1,2}(?:\.\d{2})?(?:am|pm)|after other business), (?:Commons|Lords|Joint) [^.]{2,40}\.\s*", re.I)
_PRIVATE = re.compile(r"\bPrivate Meeting\b", re.I)      # a committee meeting in private: nothing to watch or pack


def _page_data(path):
    text = _read(path)
    m = re.search(r"const DATA = (\{.*?\});\n", text, re.S)
    try:
        return json.loads(m.group(1)) if m else {}
    except ValueError:
        return {}


def upcoming(site_dir, today=None, days=42):
    """Announced debates on our issues, soonest first, repeat sittings of
    one Bill folded into one entry with all its dates."""
    today = (today or datetime.date.today()).isoformat()
    until = (datetime.date.fromisoformat(today) + datetime.timedelta(days=days)).isoformat()
    items = _page_data(os.path.join(site_dir, "tracker", "index.html")).get("items") or []
    grouped = {}
    for i in items:
        areas = [a for a in (i.get("areas") or []) if isinstance(a, str) and a not in HIDDEN]
        if i.get("type") != "event" or not areas or not (today <= (i.get("date") or "") <= until):
            continue
        if _PRIVATE.search((i.get("title") or "")[:80]):
            continue
        facts = dict(f for f in (i.get("facts") or []) if isinstance(f, list) and len(f) == 2)
        title = _DAYN.sub("", _TIMED.sub("", i.get("title") or "")).strip()
        g = grouped.setdefault((title, i.get("where")), {
            "title": title, "where": i.get("where") or "", "house": facts.get("House") or (i.get("where") or "").split(",")[0],
            "areas": areas, "lead": facts.get("Members"), "category": facts.get("Category"), "dates": [],
            "url": i.get("url"), "id": i.get("id"), "why": i.get("why")})
        g["dates"].append(i["date"])
    out = list(grouped.values())
    for g in out:
        g["dates"].sort()
    return sorted(out, key=lambda g: g["dates"][0])


def _members_on(site_dir, house, area):
    """(allies, opponents) on one issue in one House: strongest first, by the
    weight of evidence behind the placement."""
    page = "5ca-peers-matrix.html" if (house or "").startswith("Lords") else "5ca-matrix.html"
    data = _page_data(os.path.join(site_dir, page))
    try:
        idx = data.get("areas", []).index(area)
    except ValueError:
        return [], []
    ms = data.get("members") or []
    allies = sorted((m for m in ms if m["c"][idx] == 0), key=lambda m: -(m.get("e") or 0))
    opp = sorted((m for m in ms if m["c"][idx] == 4), key=lambda m: -(m.get("e") or 0))
    return allies, opp


def _past_quotes(root, area, names, limit=3):
    out = []
    for folder in sorted(glob.glob(os.path.join(root, "*", "")), reverse=True):
        slug = os.path.basename(folder.rstrip(os.sep))
        if not UK_DIR.match(slug):
            continue
        meta = json.loads(_read(os.path.join(folder, "pack.json")) or "{}")
        if area not in [names.get(a) for a in meta.get("areas") or []]:
            continue
        for name, party, _seat, items in quotes(folder):
            if items:
                out.append((items[0][0], name, party, meta.get("title", ""), slug))
                break
        if len(out) >= limit:
            break
    return out


def profile_link(name_html, key, house):
    """A member's name linked to their Politician Profile (src/politicians.py,
    23 October 2026), for a Westminster member with a numeric id; else the name."""
    slug = {"Commons": "mps", "Lords": "peers"}.get((house or "").split(" ")[0])
    if slug and str(key or "").isdigit():
        return '<a class="plink" href="/politicians/{0}/{1}.html">{2}</a>'.format(slug, key, name_html)
    return name_html


def _who_list(ms, n=6, house=None):
    from src import parties
    if not ms:
        return '<span class="mu">None on record yet</span>'
    return "".join('<span class="cu-m">{0}{1}</span>'.format(parties.tag(m.get("p")), profile_link(html.escape(m.get("n", "")), m.get("i"), house))
                   for m in ms[:n]) + (
        ' <span class="mu">+{0} more</span>'.format(len(ms) - n) if len(ms) > n else "")


def coming_up_html(site_dir, root=PACKS, today=None):
    e = html.escape
    names = _area_names()
    cards = []
    for g in upcoming(site_dir, today):
        area = g["areas"][0]
        allies, opp = _members_on(site_dir, g["house"], area)
        past = _past_quotes(root, area, names)
        when = ", ".join(_day(d) for d in g["dates"][:4]) + (" +{0} more".format(len(g["dates"]) - 4) if len(g["dates"]) > 4 else "")
        past_html = "".join('<li>“{0}” <span class="mu">{1}, {2} · <a href="/debate-packs/{3}.html">{4}</a></span></li>'.format(
            e(_trim(q, 160)), e(n), e(p), e(slug, quote=True), e(t)) for q, n, p, t, slug in past) or '<li class="mu">No earlier pack on this issue.</li>'
        cards.append((
            '<details class="cu"><summary><span class="cu-d">{when}</span><span class="cu-t"><b>{title}</b>'
            '<span>{where}{lead}</span></span><span class="cu-a">{areas}</span></summary>'
            '<div class="cu-body">'
            '<div><h4>Our strongest allies on {area} ({house})</h4><div class="cu-ms">{allies}</div></div>'
            '<div><h4>Strongest against</h4><div class="cu-ms">{opp}</div></div>'
            '<div><h4>Said before on {area}</h4><ul>{past}</ul></div>'
            '<div class="cu-links">{why}<a href="{url}" target="_blank" rel="noopener">What\'s On ↗</a>'
            '<a href="/tracker/#item/{id}">In the tracker</a></div></div></details>').format(
            when=e(when), title=e(g["title"]), where=e(g["where"]), lead=e(" · led by " + g["lead"]) if g["lead"] else "",
            areas=e(", ".join(short_area(a) for a in g["areas"])), area=e(short_area(area).lower() if area != "Assisted dying" else "assisted dying"),
            house=e(g["house"] or "Commons"), allies=_who_list(allies, house=g["house"] or "Commons"), opp=_who_list(opp, 4, house=g["house"] or "Commons"), past=past_html,
            why='<p class="mu">{0}</p>'.format(e(g["why"])) if g.get("why") else "", url=e(g["url"] or "#", quote=True), id=e(g["id"] or "", quote=True)))
    if not cards:
        return ""
    return ('<h2 class="dp-h2" id="coming">Coming up</h2><p class="dp-sub">Announced debates on our issues in the next six weeks. '
            'Open one for its prep sheet.</p><div class="cu-list">' + "".join(cards) + '</div><h2 class="dp-h2">Packs</h2>')


CU_CSS = """
.dp-h2 { font:900 1.15rem/1.2 Roboto, sans-serif; color:#20242a; margin:1.4rem 0 .2rem; }
.dp-sub { color:#5F6670; font-size:.86rem; margin:0 0 .6rem; }
.cu-list { display:grid; gap:.5rem; }
.cu { background:#fff; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; }
.cu summary { list-style:none; display:grid; grid-template-columns:8.5rem minmax(0,1fr) auto; gap:.8rem; align-items:center; padding:.75rem 1rem; cursor:pointer; }
.cu summary::-webkit-details-marker { display:none; }
.cu summary::after { content:"Prep sheet ▾"; grid-column:3; font:700 .72rem Roboto, sans-serif; color:#2F6FE0; }
.cu[open] summary::after { content:"Close ▴"; }
.cu-d { font:700 .78rem "Roboto Mono", ui-monospace, monospace; color:#5F6670; }
.cu-t b { display:block; color:#20242a; } .cu-t span { color:#8A9097; font-size:.78rem; }
.cu-a { display:none; }
.cu-body { display:grid; grid-template-columns:repeat(auto-fit, minmax(16rem, 1fr)); gap:1rem; padding:.2rem 1rem 1rem; border-top:1px solid #EEF1F6; }
.cu-body h4 { font:700 .68rem Roboto, sans-serif; letter-spacing:.08em; text-transform:uppercase; color:#8A9097; margin:.7rem 0 .4rem; }
.cu-ms { display:flex; flex-wrap:wrap; gap:.3rem .7rem; font-size:.84rem; }
.cu-m { white-space:nowrap; }
.cu-body ul { margin:0; padding-left:1rem; font-size:.84rem; display:grid; gap:.35rem; }
.cu-links { grid-column:1/-1; display:flex; flex-wrap:wrap; gap:.4rem .9rem; align-items:baseline; font-size:.82rem; }
.cu-links p { flex-basis:100%; margin:0; }
.cu-links a { font-weight:700; color:#2F6FE0; text-decoration:none; }
@media (max-width: 640px) { .cu summary { grid-template-columns:1fr; gap:.2rem; } .cu summary::after { grid-column:1; } }
"""


# ---------------------------------------------------------------- choices made on the site
#
# Items 1 and 2 (20 October 2026): the onside check and the post/card
# requests are made on the pack page and saved by partner_site/api/packs.js.
# The deploy copies them to data/packs/<pack>/site-inputs.json
# (tools/pull_pack_inputs.mjs); apply_site_inputs() writes the onside ones
# into checklist.md, which the pack tools and the content engine read.

_SPEAKER = re.compile(r"^### speaker: (\S+)\s*$")


def site_inputs(folder):
    try:
        with open(os.path.join(folder, "site-inputs.json"), encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return {}


def apply_site_inputs(folder):
    """Copy the site's onside choices into checklist.md. Returns how many
    lines changed. The site wins: it's where the check is now done."""
    choices = {k: (v or {}).get("v", "") for k, v in (site_inputs(folder).get("onside") or {}).items()}
    path = os.path.join(folder, "checklist.md")
    text = _read(path)
    if not choices or not text:
        return 0
    out, key, changed = [], None, 0
    for line in text.split("\n"):
        m = _SPEAKER.match(line)
        if m:
            key = m.group(1)
        elif line.startswith("ONSIDE:") and key in choices:
            new = "ONSIDE: " + choices[key]
            if line.strip() != new.strip():
                line, changed = new, changed + 1
        out.append(line)
    if changed:
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("\n".join(out))
    return changed


def apply_all(root=PACKS):
    return sum(apply_site_inputs(f) for f in glob.glob(os.path.join(root, "*", "")) if UK_DIR.match(os.path.basename(f.rstrip(os.sep))))


# ---------------------------------------------------------------- quotes on MP profiles
#
# Idea 6 as Christopher chose it (20 October 2026): "Record quotes but don't
# create a page for them, we place them on an updated MP profile page." Every
# onside quote from every UK pack, by member id, for the "What they've said"
# row on How did your MP vote? (tools/make_vote_tracker.py, DATA.said). That
# page was removed on 23 October 2026 (Chris, "Remove the partner vote
# trackers"); the quotes stay readable here for whatever shows them next.

def quotes_by_member(root=PACKS):
    """{member id: [[quote, date, debate title, pack slug, hansard link], ...]}, newest first."""
    out = {}
    for folder in sorted(glob.glob(os.path.join(root, "*", ""))):
        slug = os.path.basename(folder.rstrip(os.sep))
        if not UK_DIR.match(slug):
            continue
        meta = json.loads(_read(os.path.join(folder, "pack.json")) or "{}")
        keys = {sp.get("name"): str(sp.get("key")) for sp in meta.get("speakers") or [] if sp.get("key")}
        for name, _party, _seat, items in quotes(folder):
            key = keys.get(name)
            if not key or not key.isdigit():
                continue
            for text, link in items:
                out.setdefault(key, []).append([text, meta.get("date", ""), meta.get("title", ""), slug, link])
    for rows in out.values():
        rows.sort(key=lambda r: r[1], reverse=True)
    return out


# ---------------------------------------------------------------- record, surprises, groups, votes
#
# Christopher, 20 October 2026: option 4C ("a Surprises box above the
# table") with the surprises highlighted in the table too, the 5CA's Who
# filters (Cabinet, Shadow Cabinet, All ministers, Marginal seats), and
# option 5C when there's a vote: the result under the title, each speaker's
# vote in Who spoke, and every division as a collapsible list, filterable the
# same way.

GROUP_LABELS = (("cabinet", "Cabinet"), ("shadow", "Shadow Cabinet"), ("ministers", "All ministers"), ("marginal", "Marginal seats"))
VOTES_API = "https://commonsvotes-api.parliament.uk/data"


def groups(site_dir):
    """{group: set of member ids} from the 5CA's Who filter (partner_site/5ca.html)."""
    data = _page_data(os.path.join(site_dir, "5ca.html"))
    return {k: set(v) for k, v in (data.get("groups") or {}).items()}


def records(site_dir, house, area_name):
    """{member id: -1 | 0 | 1} on one issue from the 5CA matrix: 1 with us
    (++ or +), -1 against (- or --), 0 mixed; members with no record absent."""
    page = "5ca-peers-matrix.html" if (house or "").startswith("Lords") else "5ca-matrix.html"
    data = _page_data(os.path.join(site_dir, page))
    try:
        idx = data.get("areas", []).index(area_name)
    except ValueError:
        return {}
    out = {}
    for m in data.get("members") or []:
        c = m["c"][idx]
        if c is not None:
            out[str(m["i"])] = {0: 2, 1: 1, 2: 0, 3: -1, 4: -2}[c]
    return out


def good_sides(site_dir):
    """{Commons division id: 'aye' | 'no'}: the side that is with us, from
    Westminster's vote page (uk-votes.html, src/uk_vote_pages.py; 23 October
    2026, when mp-votes.html was removed: Chris, "Remove the partner vote
    trackers"). SIGNED verdicts only, as before: a pack's vote cells print
    "with us" with no label, so an automatic verdict is not used here."""
    data = _page_data(os.path.join(site_dir, "uk-votes.html"))
    out = {}
    for d in data.get("divisions") or []:
        k, v = str(d.get("k") or ""), d.get("v")
        if k.startswith("c") and v and not v.get("auto") and v.get("s") in ("yes", "no"):
            out[k[1:]] = "aye" if v["s"] == "yes" else "no"
    return out


def fetch_votes(folder, opener=None, log=print):
    """votes.json for a Commons pack with divisions: who voted which way in
    each, from the Commons Votes API. Fetched once; returns the list."""
    path = os.path.join(folder, "votes.json")
    if os.path.exists(path):
        return json.loads(_read(path) or "[]")
    meta = json.loads(_read(os.path.join(folder, "pack.json")) or "{}")
    divs = meta.get("divisions") or []
    if not divs or meta.get("house") != "Commons":
        return []
    import urllib.request
    opener = opener or (lambda url: urllib.request.urlopen(url, timeout=30))
    try:
        day = meta.get("date")
        with opener("{0}/divisions.json/search?queryParameters.startDate={1}&queryParameters.endDate={1}".format(VOTES_API, day)) as r:
            found = {str(x["Number"]): x["DivisionId"] for x in json.load(r)}
        out = []
        for d in divs:
            did = found.get(str(d.get("number")))
            if not did:
                continue
            with opener("{0}/division/{1}.json".format(VOTES_API, did)) as r:
                v = json.load(r)
            side = lambda rows: [[str(x["MemberId"]), x["Name"], x.get("PartyAbbreviation") or x.get("Party") or "", x.get("MemberFrom") or ""] for x in rows or []]
            out.append({"id": did, "number": d.get("number"), "time": d.get("time"), "title": v.get("Title") or d.get("question"),
                        "ayes": side(v.get("Ayes")) + side(v.get("AyeTellers")), "noes": side(v.get("Noes")) + side(v.get("NoTellers")),
                        "aye_count": v.get("AyeCount"), "no_count": v.get("NoCount")})
    except Exception as exc:                        # noqa: BLE001
        log("votes: {0}: {1}".format(os.path.basename(folder.rstrip(os.sep)), exc))
        return []
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(out, handle, indent=1)
    return out


def said_side(direction, onside):
    if onside == "yes":
        return 1
    d = (direction or "").lower()
    return 1 if d.startswith("with us") else -1 if d.startswith("against") else 0


def primary_area(meta, names):
    """The one issue a debate is about, for the 5CA comparison: the issue its
    title names (the surrogacy debate was tagged sex-based rights first), else
    its first issue -- or none when it touches more than four (Rejoining the
    EU is tagged with all thirteen, so no single record fits)."""
    ids = [a for a in meta.get("areas") or [] if a != 11 and a in names]
    title = (meta.get("title") or "").lower()
    for a in ids:
        word = short_area(names[a]).lower().split()[0].rstrip(",")
        if len(word) > 4 and word[:-1] in title:
            return names[a]
    return names[ids[0]] if ids and len(ids) <= 4 else None


def _short_div(title):
    """'Terminally Ill Adults (End of Life) Bill: Second Reading' -> 'Second Reading'."""
    t = (title or "").strip()
    return t.split(": ")[-1] if ": " in t else (t[:60] + "…" if len(t) > 60 else t)


def surprise(said, record, area, voted_bad=None):
    """Why a speaker is worth a second look, or None."""
    issue = short_area(area).lower() if area else "this issue"
    if said > 0 and voted_bad:
        return "Spoke with us but voted against"
    if said > 0 and record is not None and record < 0:
        return "Spoke with us; the 5CA has them against us on " + issue
    if said < 0 and record is not None and record > 0:
        return "Spoke against us; the 5CA has them with us on " + issue
    if said > 0 and record is None:
        return "New voice: no 5CA record on " + issue
    return None


REC = {2: ("s2", "++"), 1: ("s1", "+"), 0: ("s0", "0"), -1: ("sm1", "\u2212"), -2: ("sm2", "\u2212\u2212")}


def _rec_chip(r):
    if r is None:
        return '<span class="pk-sq sn" title="No 5CA record on this issue">?</span>'
    cls, sym = REC[r]
    return '<span class="pk-sq {0}">{1}</span>'.format(cls, sym)


VOTE_CSS = """
.pk-res { display:grid; gap:.35rem; margin:-.2rem 0 1rem; }
.pk-res div { display:flex; flex-wrap:wrap; gap:.6rem; align-items:center; border-radius:12px; padding:.6rem .9rem; font-size:.88rem; background:#fff; box-shadow:0 1px 3px #2B2F3314; }
.pk-res .win { background:#DFF3E5; } .pk-res .loss { background:#FBE1DF; }
.pk-res b.t { font:900 .72rem Roboto, sans-serif; letter-spacing:.08em; text-transform:uppercase; padding:.3rem .55rem; border-radius:999px; background:#20242a; color:#fff; }
.pk-res .win b.t { background:#1B7F3B; } .pk-res .loss b.t { background:#B80000; }
.pk-res a { font-weight:700; color:#2F6FE0; text-decoration:none; margin-left:auto; }
.pk-sur { border:2px solid #C79A00; background:#FFF8DC; border-radius:14px; padding:.8rem 1rem; margin-bottom:1rem; }
.pk-sur h3 { color:#6B5200; }
.pk-sur-l { display:grid; grid-template-columns:repeat(auto-fill, minmax(15rem, 1fr)); gap:.5rem; }
.pk-sur-l div { background:#fff; border-radius:10px; padding:.55rem .7rem; font-size:.84rem; display:grid; gap:.2rem; }
.pk-sur-l span { color:#5F6670; font-size:.78rem; }
.pk-sur-l button { justify-self:start; font:700 .72rem Roboto, sans-serif; color:#2F6FE0; background:#E8F0FE; border:0; border-radius:999px; padding:.25rem .55rem; cursor:pointer; }
.pk-filt { display:flex; flex-wrap:wrap; gap:.35rem; margin-bottom:.7rem; align-items:center; }
.pk-filt .lbl { font:700 .66rem Roboto, sans-serif; letter-spacing:.1em; text-transform:uppercase; color:#8A9097; margin-right:.2rem; }
.pk-filt button { font:700 .76rem Roboto, sans-serif; border:1.5px solid #D6E4FD; background:#fff; color:#4285f4; border-radius:999px; padding:.3rem .7rem; cursor:pointer; }
.pk-filt button.on { background:#4285f4; color:#fff; border-color:#4285f4; }
.pk-filt button em { font-style:normal; opacity:.75; margin-left:.25rem; }
tr.pk-hot td { background:#FFF8DC; } tr.pk-hot td:first-child { box-shadow:inset 4px 0 0 #C79A00; }
.pk-flag { display:block; margin-top:.2rem; font:700 .7rem Roboto, sans-serif; color:#6B5200; }
.pk-sq { display:inline-grid; place-items:center; min-width:2rem; height:1.35rem; border-radius:6px; font:900 .7rem Roboto, sans-serif; }
.pk-sq.s2 { background:#1B7F3B; color:#fff; } .pk-sq.s1 { background:#DDF1DE; color:#1B7F3B; box-shadow:inset 0 0 0 2px #1B7F3B; } .pk-sq.s0 { background:#FBD85D; color:#2B2F33; }
.pk-sq.sm1 { background:#FBE1DF; color:#B80000; box-shadow:inset 0 0 0 2px #B80000; } .pk-sq.sm2 { background:#B80000; color:#fff; } .pk-sq.sn { background:#C9CED6; color:#fff; }
.v-good { color:#1B7F3B; font-weight:700; }
a.plink { color:inherit; text-decoration:none; border-bottom:1px dotted #8A9097; } a.plink:hover { color:#2F6FE0; border-color:#2F6FE0; } .v-bad { color:#B80000; font-weight:700; } .v-none { color:#8A9097; }
.pk-div { border-top:1px solid #EEF1F6; padding-top:.6rem; margin-top:.6rem; }
.pk-div summary { cursor:pointer; font-weight:700; font-size:.92rem; list-style:none; display:flex; gap:.6rem; align-items:center; flex-wrap:wrap; }
.pk-div summary::-webkit-details-marker { display:none; }
.pk-div summary::before { content:"\\25B8"; color:#8A9097; } .pk-div[open] summary::before { content:"\\25BE"; }
.pk-lob { display:grid; grid-template-columns:1fr 1fr; gap:.8rem; margin-top:.6rem; }
.pk-lob > div { border-radius:12px; padding:.6rem .7rem; }
.pk-lob .good { background:#EEF8F0; } .pk-lob .bad { background:#FDF0EF; } .pk-lob .neutral { background:#F4F6F9; }
.pk-lob h5 { margin:0 0 .4rem; font:900 .86rem Roboto, sans-serif; }
.pk-lob ul { list-style:none; margin:0; padding:0; columns:2 12rem; font-size:.8rem; }
.pk-lob li { break-inside:avoid; padding:.12rem 0; }
.pk-lob li.sp { font-weight:700; }
.pk-lob li .pk-flag { display:inline; margin-left:.3rem; }
@media (max-width: 760px) { .pk-lob { grid-template-columns:1fr; } }
"""


# ---------------------------------------------------------------- key debate today (8A, 8B, 8C)
#
# Christopher, 20 October 2026: "Build 8A, 8B and 8C". The site is built a
# few times a week, so "today" is worked out in the reader's browser from
# debate-today.json: the announced debates of the next eight days and the
# packs of the last two. 8A is a box on the Debate packs page, 8C the same
# box on This week plus a "today" badge on the sidebar link on every page
# (TODAY_SCRIPT, carried by the sidebar), and 8B the debate-day screen
# (debate-packs/today.html): Parliament TV and the speakers so far, read
# live from Hansard through partner_site/api/today.js, each with the onside
# buttons -- saved under the pack name the evening check will give the pack,
# so the choices are already there when it's built.

def today_data(site_dir, root=PACKS, today=None):
    today = today or datetime.date.today()
    events = [{"dates": g["dates"], "title": g["title"], "where": g["where"], "house": g["house"] or "Commons",
               "lead": g["lead"], "areas": [short_area(a) for a in g["areas"]], "url": g["url"]}
              for g in upcoming(site_dir, today, days=8)]
    since = (today - datetime.timedelta(days=2)).isoformat()
    recent = [{"date": p["date"], "slug": p["slug"], "title": p["title"], "place": p["place"], "speakers": p["speakers"],
               "blank": p["blank"], "yes": p["yes"], "parts": p["parts"]} for p in packs(root) if p["date"] >= since]
    return {"built": today.isoformat(), "events": events, "packs": recent}


def write_today(site_dir, root=PACKS, today=None):
    path = os.path.join(site_dir, "debate-today.json")
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(today_data(site_dir, root, today), handle, ensure_ascii=False, separators=(",", ":"))
    return path


# The box (8A on Debate packs, 8C on This week) and the sidebar badge, from
# /debate-today.json in the reader's browser. `where` is the element the box
# goes after (null: badge only).
TODAY_JS = r"""
(function(){
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function today(){ try { return new Date().toLocaleDateString('en-CA', {timeZone: 'Europe/London'}); } catch (e) { return new Date().toISOString().slice(0, 10); } }
  window.pkToday = function(where, data){
    function run(d){
      if (!d) return;
      var t = today(), ev = (d.events || []).filter(function(e){ return e.dates.indexOf(t) >= 0; }),
          pk = (d.packs || []).filter(function(p){ return p.date === t; });
      var n = pk.length || ev.length;
      if (!n) return;
      var link = document.querySelector('#side a[href="/debate-packs.html"]');
      if (link && !link.querySelector('.tdy')) link.insertAdjacentHTML('beforeend', '<span class="tdy" style="margin-left:auto;font:700 .62rem/1 Roboto,sans-serif;background:#B80000;color:#fff;border-radius:999px;padding:.2rem .45rem">' + n + ' today</span>');
      if (!where || document.getElementById('pk-today')) return;
      var html;
      if (pk.length) {
        var p = pk[0];
        html = '<div class="k">Key debate today &middot; ' + esc(p.place) + '</div><b>' + esc(p.title) + '</b><small>' + p.speakers + ' speakers &middot; pack ready</small>' +
          '<div class="pr"><span class="ok">&#10003; Round-up</span><span class="ok">' + p.yes + ' onside</span>' +
          (p.parts.indexOf('Quotes') >= 0 ? '<span class="ok">&#10003; Quotes</span>' : '<span>Quotes to come</span>') +
          (p.parts.indexOf('Videos') >= 0 ? '<span class="ok">&#10003; Clips</span>' : '<span>Clips to come</span>') + '</div>';
        html = '<div>' + html + '</div><div class="bt"><a class="b1" href="/debate-packs/' + esc(p.slug) + '.html">Open the pack</a><a class="b2" href="/debate-packs/' + esc(p.slug) + '.html#who">Who spoke</a></div>';
      } else {
        var e = ev[0];
        html = '<div><div class="k">Key debate today &middot; ' + esc(e.where) + '</div><b>' + esc(e.title) + '</b><small>' + (e.lead ? 'Led by ' + esc(e.lead) + ' &middot; ' : '') + esc(e.areas.join(', ')) +
          (ev.length > 1 ? ' &middot; +' + (ev.length - 1) + ' more today' : '') + '</small><div class="pr"><span>The pack is made the evening after the debate</span></div></div>' +
          '<div class="bt"><a class="b1" href="/debate-packs/today.html">Follow it live</a><a class="b2" href="/debate-packs.html#coming">Prep sheet</a></div>';
      }
      if (!document.getElementById('pk-today-css')) { var st = document.createElement('style'); st.id = 'pk-today-css'; st.textContent = window.PK_TODAY_CSS || ''; document.head.appendChild(st); }
      var box = document.createElement('div');
      box.id = 'pk-today'; box.className = 'pk-today'; box.innerHTML = html;
      // On This week the cards are pulled up over the blue header (.wrap has a
      // negative top margin), so the box goes first inside .wrap, not after
      // the header, or it lands on top of This week (21 October 2026).
      if (where.classList && where.classList.contains('wrap')) where.insertBefore(box, where.firstChild);
      else where.parentNode.insertBefore(box, where.nextSibling);
    }
    if (data) run(data); else fetch('/debate-today.json', {credentials: 'same-origin'}).then(function(r){ return r.ok ? r.json() : null; }).then(run).catch(function(){});
  };
})();
"""

TODAY_CSS = """
.pk-today { position:relative; z-index:21; display:grid; grid-template-columns:minmax(0,1fr) auto; gap:1rem; align-items:center; background:#fff; border:2px solid #4285f4; border-radius:16px; padding:.9rem 1.1rem; margin:0 0 1rem; font-family:Roboto,-apple-system,sans-serif; box-shadow:0 1px 3px #2B2F3314; }
.pk-today .k { display:flex; align-items:center; gap:.4rem; font:700 .7rem Roboto, sans-serif; letter-spacing:.1em; text-transform:uppercase; color:#B80000; }
.pk-today .k::before { content:""; width:.5rem; height:.5rem; border-radius:50%; background:#B80000; }
.pk-today b { display:block; font:900 1.15rem/1.25 Roboto, sans-serif; color:#20242a; margin:.2rem 0; }
.pk-today small { color:#5F6670; font-size:.8rem; }
.pk-today .pr { display:flex; flex-wrap:wrap; gap:.3rem; margin-top:.5rem; }
.pk-today .pr span { font:700 .68rem/1 Roboto, sans-serif; padding:.32rem .5rem; border-radius:999px; background:#EEF1F6; color:#5F6670; }
.pk-today .pr .ok { background:#DFF3E5; color:#1E6B34; } .pk-today .pr .to { background:#FFF3CD; color:#7A5B00; }
.pk-today .bt { display:grid; gap:.4rem; }
.pk-today .bt a { text-align:center; font:700 .82rem Roboto, sans-serif; border-radius:999px; padding:.6rem 1rem; text-decoration:none; white-space:nowrap; }
.pk-today .b1 { background:#4285f4; color:#fff; } .pk-today .b2 { color:#4285f4; border:1.5px solid #4285f4; }
@media (max-width: 640px) { .pk-today { grid-template-columns:1fr; } }
"""


TODAY_PAGE_JS = r"""
(function(){
  var DATA = window.PK_TODAY || {}, root = document.getElementById('dd');
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  var t; try { t = new Date().toLocaleDateString('en-CA', {timeZone: 'Europe/London'}); } catch (e) { t = new Date().toISOString().slice(0, 10); }
  var ev = (DATA.events || []).filter(function(e){ return e.dates.indexOf(t) >= 0; });
  if (!ev.length) {
    var next = (DATA.events || []).filter(function(e){ return e.dates.some(function(d){ return d > t; }); })[0];
    root.innerHTML = '<div class="pk-panel"><h3>No key debate on our issues today</h3><p class="pk-note">' + (next ? 'Next: <b>' + esc(next.title) + '</b>, ' +
      esc(next.dates.filter(function(d){ return d > t; })[0]) + ' (' + esc(next.where) + '). <a href="/debate-packs.html#coming">Its prep sheet</a>.' : 'Nothing announced in the next week.') + '</p></div>';
    return;
  }
  root.innerHTML = ev.map(function(e, i){ return '<section class="dd-ev" id="dd-' + i + '"><header><div class="dd-live">' + esc(e.where) + ' &middot; today</div><h2>' + esc(e.title) + '</h2>' +
    '<div class="pk-note">' + (e.lead ? 'Led by ' + esc(e.lead) + ' &middot; ' : '') + esc(e.areas.join(', ')) + ' &middot; <a href="' + esc(e.url) + '" target="_blank" rel="noopener">What\'s On &#8599;</a></div></header>' +
    '<div class="dd-grid"><div><div class="pk-frame dd-frame"><div class="dd-wait">Looking for the live stream&hellip;</div></div><div class="pk-note dd-tv"></div></div>' +
    '<div class="pk-panel dd-check"><h3>Who has spoken</h3><div class="dd-list"><p class="pk-note">Reading Hansard&hellip;</p></div></div></div></section>'; }).join('');
  function load(e, i){
    var box = document.getElementById('dd-' + i);
    fetch('/api/today?date=' + t + '&house=' + encodeURIComponent(e.house) + '&q=' + encodeURIComponent(e.title), {credentials: 'same-origin'})
      .then(function(r){ return r.ok ? r.json() : null; }).then(function(d){
        if (!d) throw 0;
        var frame = box.querySelector('.dd-frame'), tv = box.querySelector('.dd-tv');
        // Parliament TV's embedded player doesn't play here (Chris, 29 November
        // 2026), so the card links to the sitting; when the Mini follows it, our
        // own copy plays in Live clips above.
        if (d.event) frame.innerHTML = '<a class="dd-wait dd-go" href="https://parliamentlive.tv/Event/Index/' + esc(d.event) + '" target="_blank" rel="noopener">&#9654; Watch this sitting on Parliament TV &#8599;</a>';
        else if (!d.event) frame.innerHTML = '<div class="dd-wait">The stream isn\'t listed yet. It appears when the sitting starts.</div>';
        tv.innerHTML = '<a href="https://parliamentlive.tv/' + (e.house === 'Lords' ? 'Lords' : 'Commons') + '" target="_blank" rel="noopener">Open Parliament TV &#8599;</a>';
        var list = box.querySelector('.dd-list');
        if (!d.speakers || !d.speakers.length) { list.innerHTML = '<p class="pk-note">Hansard hasn\'t published any of this debate yet. Speakers appear here as it does, usually within three hours; this page checks every two minutes.</p>'; return; }
        list.innerHTML = '<p class="pk-note">' + d.speakers.length + ' speakers so far, from Hansard. Each is scored onside when the pack is made this evening.</p>' + d.speakers.map(function(s){
          return '<div class="dd-sp"><span><b>' + esc(s.name) + '</b><small>' + esc([s.party, s.time].filter(Boolean).join(' · ')) + '</small></span>' + (s.chair ? '<span class="v-un">Chair</span>' : '') + '</div>'; }).join('');
      }).catch(function(){ box.querySelector('.dd-list').innerHTML = '<p class="pk-note">Couldn\'t reach Hansard just now. This page tries again every two minutes.</p>'; });
  }
  function all(){ ev.forEach(load); }
  all(); setInterval(all, 120000);
})();
"""

TODAY_PAGE_CSS = """
.dd-ev { margin-bottom:1.6rem; }
.dd-ev h2 { font:900 1.5rem/1.15 Roboto, sans-serif; margin:.2rem 0 .3rem; color:#20242a; }
.dd-live { display:inline-flex; align-items:center; gap:.4rem; font:700 .72rem Roboto, sans-serif; letter-spacing:.1em; text-transform:uppercase; color:#B80000; }
.dd-live::before { content:""; width:.55rem; height:.55rem; border-radius:50%; background:#B80000; }
.dd-grid { display:grid; grid-template-columns:minmax(0,1.5fr) minmax(0,1fr); gap:1rem; margin-top:.8rem; align-items:start; }
.dd-wait { position:absolute; inset:0; display:grid; place-items:center; color:#ffffffb0; font-size:.86rem; padding:1rem; text-align:center; }
.dd-go { color:#fff; font:700 1rem Roboto, sans-serif; text-decoration:none; } .dd-go:hover { background:#ffffff14; }
.dd-check { max-height:34rem; overflow-y:auto; }
.dd-sp { display:flex; justify-content:space-between; gap:.6rem; align-items:center; border-top:1px solid #EEF1F6; padding:.45rem 0; font-size:.86rem; }
.dd-sp small { display:block; color:#8A9097; font-size:.74rem; }
@media (max-width: 900px) { .dd-grid { grid-template-columns:1fr; } }
"""


# Live clips (Chris, 29 November 2026: "a place where I can automatically grab
# or download the video and share from there ... in the debate packs section
# ... transcribe and score live as the debate is happening"). The Mac Mini
# listens to the stream (tools/live_clip.py) and puts each sitting's state and
# clips in the site's Blob store; /api/live reads them. Every 20 seconds this
# shows who has spoken by the live transcript, with the monitor's score on the
# issue and their last vote, and every clip ready to download with its text.
LIVE_PAGE_JS = r"""
(function(){
  var root = document.getElementById('lv'); if (!root) return;
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  var t; try { t = new Date().toLocaleDateString('en-CA', {timeZone: 'Europe/London'}); } catch (e) { t = new Date().toISOString().slice(0, 10); }
  var q = new URLSearchParams(location.search); if (/^\d{4}-\d{2}-\d{2}$/.test(q.get('date') || '')) t = q.get('date');
  function hm(iso){ try { return new Date(iso).toLocaleTimeString('en-GB', {hour: '2-digit', minute: '2-digit', timeZone: 'Europe/London'}); } catch (e) { return ''; } }
  function clock(ms){ try { return new Date(ms).toLocaleTimeString('en-GB', {hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false, timeZone: 'Europe/London'}); } catch (e) { return ''; } }
  function londonOffset(ms){ var d = new Date(ms); return new Date(d.toLocaleString('en-US', {timeZone: 'Europe/London'})) - new Date(d.toLocaleString('en-US', {timeZone: 'UTC'})); }
  function epochOf(hms){ // a London clock time on the page's day -> epoch seconds
    var m = /^(\d{1,2}):(\d{2})(?::(\d{2}))?$/.exec(hms || ''); if (!m) return null;
    var guess = Date.parse(t + 'T' + ('0' + m[1]).slice(-2) + ':' + m[2] + ':' + (m[3] || '00') + 'Z');
    return (guess - londonOffset(guess)) / 1000;
  }
  function badge(p){ if (!p) return ''; var c = p.charAt(0) === '+' ? 'lv-w' : p.charAt(0) === '-' ? 'lv-a' : 'lv-n';
    return '<span class="lv-b ' + c + '" title="The monitor\'s 5CA score on this issue">' + esc(p) + '</span>'; }
  function file(f, dl){ return '/api/live?file=' + encodeURIComponent(f) + (dl ? '&dl=1' : ''); }
  var FORMATS = [];
  var KIND = {short: 'Short cut', full: 'Full speech', custom: 'Your clip'};
  function advice(c, next){
    var g = c.suggest; if (!g) return '';
    var k = {'Post now': 'lv-go', 'Worth posting': 'lv-ok', 'Optional': 'lv-mb', 'Hold': 'lv-no'}[g.verdict] || 'lv-mb';
    return '<div class="lv-sg ' + k + '"><div class="lv-sgh"><span class="lv-v">' + esc(g.verdict) + '</span>' + (next ? '<span class="lv-nx">Post this next</span>' : '') + '</div>' +
      '<div class="lv-why">' + esc(g.why) + '</div>' +
      (c.quote ? '<div class="lv-q"><small>Quote for X</small>&ldquo;' + esc(c.quote) + '&rdquo;</div>' : '') + '</div>';
  }
  function clip(c, next){
    var f = c.files || {};
    var main = f.landscape || f.raw;
    var dls = FORMATS.filter(function(x){ return f[x.key]; }).map(function(x, i){
      return '<a class="' + (i ? 'b2' : 'b1') + '" href="' + file(f[x.key], 1) + '" title="' + esc(x['for']) + '">' + esc(x.label) + '<small>' + esc(x['for']) + '</small></a>'; }).join('');
    return '<div class="lv-clip' + (next ? ' lv-next' : '') + '"><video controls preload="metadata" playsinline src="' + (main ? file(main) : '') + '"></video>' +
      '<div class="lv-cb"><span class="lv-k lv-k-' + esc(c.kind || 'short') + '">' + esc(KIND[c.kind] || KIND.short) + '</span><b>' + esc(c.name) + '</b><small>' + esc([c.party, hm(c.at), c.seconds ? Math.floor(c.seconds / 60) + ':' + ('0' + Math.round(c.seconds % 60)).slice(-2) : ''].filter(Boolean).join(' · ')) + '</small>' +
      (c.seconds && !c.x_video_ok ? '<div class="lv-long">Longer than X allows (2m20s) unless the account has Premium: post the short cut on X.</div>' : '') +
      advice(c, next) +
      (c.passage ? '<p>&ldquo;' + esc(c.passage) + '&rdquo;</p>' : '') +
      '<div class="lv-dl">' + dls + (f.srt ? '<a class="b2" href="' + file(f.srt, 1) + '">Captions<small>.srt for any platform</small></a>' : '') + '</div>' +
      '<div class="lv-bt"><button class="b2" data-copy="' + esc(c.x_text) + '">Copy post for X' + (c.quote ? ' (with the quote)' : '') + '</button>' +
      '<button class="b2" data-copy="' + esc(c.post_text) + '">Copy text for other posts</button>' +
      (c.link ? '<a class="b3" href="' + esc(c.link) + '" target="_blank" rel="noopener">The moment &#8599;</a>' : '') + '</div>' +
      counters(c) + '</div></div>';
  }
  // Sourced answers to an opponent's claim, to post as replies under the clip.
  function counters(c){
    if (!c.counters || !c.counters.length) return '';
    return '<div class="lv-ct"><small>Answer the claim: reply under this post</small>' + c.counters.map(function(r){
      return '<div class="lv-cr"><p>' + esc(r.text.split('\n\n')[0]) + '</p><span>' + esc(r.source) + '</span>' +
        '<button class="b2" data-copy="' + esc(r.text) + '">Copy reply for X</button></div>'; }).join('') + '</div>';
  }
  // The picture. Our own copy of the sitting, made by the Mini as it listens
  // (Parliament TV's embedded player can't be relied on): it plays a minute or
  // so behind live and can be scrubbed back through the whole sitting.
  var players = {}, hlsOf = {}, sits = {};
  function player(st){
    var box = document.getElementById('lvp-' + st.sitting);
    if (!box || players[st.sitting] || !(st.proxy && st.proxy.length)) return;
    players[st.sitting] = true;
    var src = '/api/live?hls=' + t + '/' + encodeURIComponent(st.sitting);
    var v = document.createElement('video'); v.controls = true; v.muted = true; v.autoplay = st.status === 'live'; v.playsInline = true;
    box.innerHTML = ''; box.appendChild(v);
    if (v.canPlayType('application/vnd.apple.mpegurl')) { v.src = src; v.play().catch(function(){}); return; }
    var go = function(){
      if (!window.Hls || !window.Hls.isSupported()) { box.innerHTML = '<div class="dd-wait">This browser can\'t play the sitting here. Try Chrome, Edge, Firefox or Safari.</div>'; return; }
      var h = new window.Hls({ liveSyncDurationCount: 1 }); hlsOf[st.sitting] = h;
      h.loadSource(src); h.attachMedia(v); v.play().catch(function(){});
    };
    if (window.Hls) go(); else { var sc = document.createElement('script'); sc.src = 'https://cdn.jsdelivr.net/npm/hls.js@1.5.17/dist/hls.min.js'; sc.onload = go; sc.onerror = go; document.head.appendChild(sc); }
  }
  function playingAt(s){ // the wall-clock time (ms) of the frame the player shows
    var box = document.getElementById('lvp-' + s), v = box && box.querySelector('video'); if (!v) return null;
    var h = hlsOf[s]; if (h && h.playingDate) return h.playingDate.getTime();
    if (v.getStartDate) { var d = v.getStartDate().getTime(); if (!isNaN(d)) return d + v.currentTime * 1000; }
    var st = sits[s]; return st && st.proxy && st.proxy.length ? Date.parse(st.proxy[0][0]) + v.currentTime * 1000 : null;
  }
  function own(st){
    var s = esc(st.sitting);
    return '<div class="pk-panel lv-own" data-keep id="lvo-' + s + '"><h3>Make your own clip</h3>' +
      '<p class="pk-note">Play or scrub the sitting above, then set where the clip starts and ends (London time), or pick a speech on the right. The Mini cuts it in every format with the house style, usually within a couple of minutes.</p>' +
      '<div class="lv-row"><label>Start<input type="time" step="1" data-f="start"></label><button class="b2" data-set="start" data-s="' + s + '">Set start here</button>' +
      '<label>End<input type="time" step="1" data-f="end"></label><button class="b2" data-set="end" data-s="' + s + '">Set end here</button></div>' +
      '<div class="lv-row"><label class="lv-wide">Speaker (optional)<input type="text" maxlength="80" data-f="name" placeholder="Worked out from the Chair\'s call if left empty"></label>' +
      '<button class="b1" data-own="' + s + '">Make clip</button></div><div class="pk-note lv-said-st" data-f="status"></div></div>';
  }
  function archive(){
    return '<section class="pk-panel lv-own" data-keep id="lvx"><h3>Cut a clip from Parliament TV or Oireachtas TV</h3>' +
      '<p class="pk-note">Any sitting, any day, even after the Mini\'s copy is gone. On parliamentlive.tv, pause where the clip should start and copy the link at that time (Share). Paste it here, with the end as hours:minutes:seconds into the recording.</p>' +
      '<p class="pk-note">Dáil or Seanad: paste the day\'s Oireachtas TV page (oireachtas.ie/en/oireachtas-tv/video-on-demand/dail/2026-11-26/) and give the start and end as Irish clock times, like 12:03:10. The page lists each item by the time it began.</p>' +
      '<div class="lv-row"><label class="lv-wide">Parliament TV or Oireachtas TV link<input type="url" data-f="link" placeholder="https://parliamentlive.tv/Event/Index/...?in=01:02:03"></label></div>' +
      '<div class="lv-row"><label>Start (if not in the link)<input type="text" data-f="start_in" placeholder="01:02:03"></label><label>End<input type="text" data-f="end_in" placeholder="01:04:30"></label>' +
      '<label class="lv-wide">Speaker (optional)<input type="text" maxlength="80" data-f="name"></label><button class="b1" data-arc="1">Make clip</button></div>' +
      '<div class="pk-note lv-said-st" data-f="status"></div></section>';
  }
  function requests(rs){
    if (!rs || !rs.length) return '';
    return '<div class="pk-panel"><h3>Clips you asked for</h3>' + rs.slice().reverse().map(function(r){
      return '<div class="lv-sp"><b>' + esc(r.status) + '</b><small> ' + esc(hm(r.at)) + ' · ' + esc(r.what || '') + '</small></div>'; }).join('') + '</div>';
  }
  function speaker(s, st){
    return '<div class="lv-sp' + (s.speaking ? ' lv-now' : '') + '"><div class="lv-sh"><span><b>' + esc(s.name) + '</b><small>' +
      esc([s.party, hm(s.at)].filter(Boolean).join(' · ')) + (s.speaking ? ' · <em>speaking now</em>' : '') + '</small></span>' + badge(s.placement) + '</div>' +
      (s.record || s.mentions ? '<div class="pk-note">' + esc(s.record || '') + (s.mentions ? ' On our issue: ' + s.mentions + ' mention' + (s.mentions === 1 ? '' : 's') + '.' : '') + '</div>' : '') +
      (s.said ? '<div class="lv-said">&hellip;' + esc(s.said) + '</div>' : '') +
      (s.until ? '<button class="b3 lv-pick" data-speech="' + esc(st.sitting) + '" data-from="' + esc(s.at) + '" data-to="' + esc(s.until) + '" data-name="' + esc(s.name === 'Not yet named' ? '' : s.name) + '">Clip this speech</button>' : '') + '</div>';
  }
  function section(st){
    var live = st.status === 'live', arc = st.status === 'archive';
    var clips = st.clips || [];
    return '<section class="lv-ev"><header><div class="dd-live' + (live ? '' : ' lv-ended') + '">' + esc(st.venue) + ' &middot; ' + (live ? 'live' : arc ? 'cut from the recording' : 'ended') +
      (st.heard_to ? ' &middot; heard to ' + hm(st.heard_to) : '') + '</div><h2>' + esc(st.title || 'Today\'s debate') + '</h2>' +
      (st.opener ? '<div class="lv-bt"><button class="b1" data-copy="' + esc(st.opener) + '">Copy the thread\'s first post for X</button><span class="pk-note">then post each clip as a reply to the one before</span></div>' : '') + '</header>' +
      (arc ? '' : '<div class="lv-tv"><div class="pk-frame lv-frame" id="lvp-' + esc(st.sitting) + '"><div class="dd-wait">' + (st.proxy && st.proxy.length ? 'Loading the sitting&hellip;' : 'The picture starts about a minute after the Mini starts listening.') + '</div></div>' +
        '<div class="pk-note">Our copy of the sitting, about a minute behind live, muted until you turn it up. Scrub back to any point. ' + (st.watch_link ? '<a href="' + esc(st.watch_link) + '" target="_blank" rel="noopener">Open on ' + (st.parliament === 'ie' ? 'Oireachtas TV' : 'Parliament TV') + ' &#8599;</a>' : st.event ? '<a href="https://parliamentlive.tv/Event/Index/' + esc(st.event) + '" target="_blank" rel="noopener">Open on Parliament TV &#8599;</a>' : '') + '</div></div>' + own(st)) +
      '<div class="lv-grid"><div><h3>Clips ready (' + clips.length + ')</h3>' + (clips.length ? clips.slice().sort(function(a, b){ return (b.id === st.next) - (a.id === st.next); }).map(function(c){ return clip(c, c.id === st.next); }).join('') : '<p class="pk-note">The first clip appears a minute or two after a speech on our issue ends: a short cut first, the full speech when the member sits down.</p>') +
      '</div>' +
      (arc ? '' : '<div class="pk-panel lv-list"><h3>Who has spoken (live transcript)</h3>' + ((st.speakers || []).length ? st.speakers.map(function(s){ return speaker(s, st); }).join('') : '<p class="pk-note">Listening&hellip;</p>') +
        '<p class="pk-note">Names come from the Chair\'s calls; scores are the monitor\'s current 5CA placements on this issue.</p></div>') + '</div></section>';
  }
  function draw(d){
    var ss = (d && d.sittings) || [];
    ss.forEach(function(st){ sits[st.sitting] = st; });
    root.innerHTML = (ss.length ? ss.map(section).join('') :
      '<div class="pk-panel"><h3>Live clips</h3><p class="pk-note">Nothing being followed live today. On a flagged debate day the monitor listens to the stream and clips appear here a minute or two after each speech on our issues.</p></div>') +
      requests(d && d.requests) + archive();
  }
  function field(panel, f){ return panel.querySelector('[data-f="' + f + '"]'); }
  function say(panel, text){ var s = field(panel, 'status'); if (s) s.textContent = text; }
  function send(panel, body){
    say(panel, 'Asking the Mini…');
    fetch('/api/live', {method: 'POST', credentials: 'same-origin', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)})
      .then(function(r){ return r.json().then(function(j){ return [r.ok, j]; }); })
      .then(function(x){ say(panel, x[0] ? 'Asked. It appears under Clips ready when it is cut, usually within a couple of minutes.' : (x[1].error || 'That didn\'t work.')); },
            function(){ say(panel, 'Couldn\'t reach the site. Try again in a moment.'); });
  }
  root.addEventListener('click', function(ev){
    var b = ev.target.closest('[data-copy],[data-set],[data-own],[data-speech],[data-arc]'); if (!b) return;
    if (b.hasAttribute('data-copy')) {
      var txt = b.getAttribute('data-copy'), was = b.textContent;
      (navigator.clipboard ? navigator.clipboard.writeText(txt) : Promise.reject()).then(function(){ b.textContent = 'Copied'; }, function(){ window.prompt('Copy the text:', txt); })
        .then(function(){ setTimeout(function(){ b.textContent = was; }, 1500); });
      return;
    }
    if (b.hasAttribute('data-set')) {
      var s = b.getAttribute('data-s'), at = playingAt(s), p = document.getElementById('lvo-' + s);
      if (!p) return;
      if (at === null) { say(p, 'Play the sitting first.'); return; }
      field(p, b.getAttribute('data-set')).value = clock(at); return;
    }
    if (b.hasAttribute('data-speech')) {
      var ps = document.getElementById('lvo-' + b.getAttribute('data-speech')); if (!ps) return;
      field(ps, 'start').value = clock(Date.parse(b.getAttribute('data-from')));
      field(ps, 'end').value = clock(Date.parse(b.getAttribute('data-to')) + 500);
      field(ps, 'name').value = b.getAttribute('data-name') || '';
      say(ps, 'Set to that speech. Adjust the times if you like, then Make clip.');
      ps.scrollIntoView({behavior: 'smooth', block: 'center'}); return;
    }
    if (b.hasAttribute('data-own')) {
      var po = document.getElementById('lvo-' + b.getAttribute('data-own'));
      var a = epochOf(field(po, 'start').value), z = epochOf(field(po, 'end').value);
      if (a === null || z === null) { say(po, 'Set a start and an end.'); return; }
      send(po, {kind: 'live', date: t, sitting: b.getAttribute('data-own'), start: a, end: z, name: field(po, 'name').value}); return;
    }
    var px = document.getElementById('lvx');
    send(px, {kind: 'archive', link: field(px, 'link').value.trim(), start_in: field(px, 'start_in').value.trim(), end_in: field(px, 'end_in').value.trim(), name: field(px, 'name').value});
  });
  var last = '';
  // A redraw must never restart a player or lose what someone is typing: lift
  // those parts out and put them back.
  function keep(paint){
    var kept = {};
    Object.keys(players).forEach(function(k){ var b = document.getElementById('lvp-' + k); if (b) kept['lvp-' + k] = b; });
    [].forEach.call(root.querySelectorAll('[data-keep]'), function(el){ kept[el.id] = el; });
    Object.keys(kept).forEach(function(id){ kept[id].parentNode.removeChild(kept[id]); });
    paint();
    Object.keys(kept).forEach(function(id){ var b = document.getElementById(id); if (b) b.parentNode.replaceChild(kept[id], b); else if (id.indexOf('lvp-') === 0) delete players[id.slice(4)]; });
  }
  function load(){
    if ([].some.call(document.querySelectorAll('#lv .lv-clip video'), function(v){ return !v.paused; })) return; // never redraw under a playing clip
    fetch('/api/live?date=' + t, {credentials: 'same-origin'}).then(function(r){ return r.ok ? r.json() : null; })
      .then(function(d){
        if (!d) return;
        (d.sittings || []).forEach(function(st){ if (st.formats && st.formats.length) FORMATS = st.formats; });
        var k = JSON.stringify(d); if (k !== last) { last = k; keep(function(){ draw(d); }); }
        (d.sittings || []).forEach(player);
      })
      .catch(function(){});
  }
  load(); setInterval(load, 20000);
})();
"""

LIVE_PAGE_CSS = """
.lv-ev { margin:0 0 1.8rem; }
.lv-ev h2 { font:900 1.5rem/1.15 Roboto, sans-serif; margin:.2rem 0 .3rem; color:#20242a; }
.lv-ev h3, #lv .pk-panel h3 { font:700 1rem Roboto, sans-serif; margin:.2rem 0 .6rem; }
.lv-ended { color:#5F6670; } .lv-ended::before { background:#8A9097; }
.lv-grid { display:grid; grid-template-columns:minmax(0,1.5fr) minmax(0,1fr); gap:1rem; margin-top:.8rem; align-items:start; }
.lv-clip { display:grid; grid-template-columns:minmax(0,1fr) minmax(0,1.1fr); gap:.8rem; border:1px solid #E4E6E9; border-radius:8px; padding:.7rem; margin-bottom:.8rem; background:#fff; }
.lv-clip video { width:100%; border-radius:6px; background:#000; aspect-ratio:16/9; }
.lv-cb b { display:block; font-size:.95rem; } .lv-cb small { color:#8A9097; font-size:.76rem; }
.lv-cb p { font-size:.86rem; margin:.4rem 0; max-height:7.5em; overflow:auto; }
.lv-tv { margin:.8rem 0 1rem; max-width:62rem; }
.lv-frame { position:relative; aspect-ratio:16/9; background:#000; border-radius:8px; overflow:hidden; }
.lv-frame video, .lv-frame iframe { position:absolute; inset:0; width:100%; height:100%; border:0; background:#000; }
.lv-dl { display:grid; grid-template-columns:repeat(auto-fill, minmax(8.5rem, 1fr)); gap:.35rem; margin:.5rem 0; }
.lv-dl a { display:block; font:700 .8rem Roboto, sans-serif; border-radius:8px; padding:.42rem .6rem; text-decoration:none; border:1.5px solid #4285f4; background:#fff; color:#4285f4; }
.lv-dl a small { display:block; font-weight:400; font-size:.68rem; color:#5F6670; margin-top:.1rem; }
.lv-dl a.b1 { background:#4285f4; color:#fff; } .lv-dl a.b1 small { color:#ffffffcc; }
.lv-bt { display:flex; flex-wrap:wrap; gap:.35rem; }
.lv-bt a, .lv-bt button { font:700 .76rem Roboto, sans-serif; border-radius:999px; padding:.42rem .75rem; text-decoration:none; cursor:pointer; border:1.5px solid #4285f4; background:#fff; color:#4285f4; }
.lv-bt .b1 { background:#4285f4; color:#fff; } .lv-bt .b3 { border-color:transparent; }
.lv-list { max-height:44rem; overflow-y:auto; }
.lv-sp { border-top:1px solid #EEF1F6; padding:.5rem 0; font-size:.86rem; }
.lv-now { background:#FFF8E1; margin:0 -.6rem; padding:.5rem .6rem; }
.lv-sh { display:flex; justify-content:space-between; gap:.6rem; align-items:center; }
.lv-sh small { display:block; color:#8A9097; font-size:.74rem; } .lv-sh em { color:#B80000; font-style:normal; font-weight:700; }
.lv-b { font:700 .78rem Roboto Mono, monospace; padding:.2rem .5rem; border-radius:999px; }
.lv-w { background:#DFF3E5; color:#1E6B34; } .lv-a { background:#FBE3E2; color:#9B2A26; } .lv-n { background:#EEF1F6; color:#5F6670; }
.lv-said { color:#5F6670; font-size:.8rem; margin-top:.25rem; }
.lv-k { display:inline-block; font:700 .66rem Roboto, sans-serif; text-transform:uppercase; letter-spacing:.04em; color:#5F6670; background:#EEF1F6; border-radius:999px; padding:.1rem .45rem; margin-bottom:.2rem; }
.lv-k-full { background:#E8F0FE; color:#1A56C4; } .lv-k-custom { background:#FFF3D6; color:#8A5A00; }
.lv-long { font-size:.76rem; color:#8A5A00; background:#FFF8E1; border-radius:6px; padding:.25rem .45rem; margin:.3rem 0; }
.lv-own { margin:.2rem 0 1rem; max-width:62rem; }
.lv-row { display:flex; flex-wrap:wrap; gap:.5rem; align-items:flex-end; margin:.4rem 0; }
.lv-row label { display:flex; flex-direction:column; font:700 .74rem Roboto, sans-serif; color:#3C4047; gap:.2rem; }
.lv-row label.lv-wide { flex:1 1 16rem; }
.lv-row input { font:400 .9rem Roboto, sans-serif; padding:.4rem .5rem; border:1px solid #CBD2DA; border-radius:6px; min-width:7.5rem; }
.lv-row button, .lv-pick { font:700 .78rem Roboto, sans-serif; border-radius:999px; padding:.45rem .8rem; cursor:pointer; border:1.5px solid #4285f4; background:#fff; color:#4285f4; }
.lv-row button.b1 { background:#4285f4; color:#fff; }
.lv-pick { margin-top:.3rem; padding:.25rem .6rem; font-size:.72rem; }
.lv-said-st { min-height:1.2em; }
.lv-ct { margin-top:.6rem; border-top:1px dashed #CBD2DA; padding-top:.5rem; }
.lv-ct > small { display:block; font:700 .7rem Roboto, sans-serif; text-transform:uppercase; letter-spacing:.03em; color:#9B2A26; margin-bottom:.3rem; }
.lv-cr { background:#FDF1F0; border-radius:8px; padding:.45rem .6rem; margin-bottom:.4rem; font-size:.82rem; }
.lv-cr p { margin:0 0 .25rem; } .lv-cr span { display:block; color:#5F6670; font-size:.72rem; margin-bottom:.3rem; }
.lv-cr button { font:700 .74rem Roboto, sans-serif; border-radius:999px; padding:.3rem .7rem; cursor:pointer; border:1.5px solid #4285f4; background:#fff; color:#4285f4; }
.lv-next { border:2px solid #4285f4; }
.lv-sg { border-radius:8px; padding:.5rem .6rem; margin:.45rem 0; font-size:.82rem; background:#F6F8FB; border-left:4px solid #8A9097; }
.lv-go { border-left-color:#1E6B34; background:#EEF8F1; } .lv-ok { border-left-color:#4285f4; } .lv-no { border-left-color:#9B2A26; background:#FDF1F0; }
.lv-sgh { display:flex; gap:.4rem; align-items:center; margin-bottom:.2rem; }
.lv-v { font:700 .8rem Roboto, sans-serif; } .lv-go .lv-v { color:#1E6B34; } .lv-no .lv-v { color:#9B2A26; }
.lv-nx { font:700 .7rem Roboto, sans-serif; background:#4285f4; color:#fff; border-radius:999px; padding:.12rem .5rem; }
.lv-why { color:#3C4047; }
.lv-q { margin-top:.35rem; font-weight:500; } .lv-q small { display:block; color:#5F6670; font-size:.7rem; font-weight:700; text-transform:uppercase; letter-spacing:.03em; }
@media (max-width: 900px) { .lv-grid, .lv-clip { grid-template-columns:1fr; } }
"""


def today_page(site_dir, root=PACKS, today=None):
    data = today_data(site_dir, root, today)
    head = brand.header("Debate packs · debate day", "Key debate today")
    return ("<!doctype html><html lang=\"en-GB\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
            "<title>Key debate today · Debate packs</title>"
            "<link href=\"https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&family=Roboto+Mono:wght@500&display=swap\" rel=\"stylesheet\">"
            "<style>body{font-family:Roboto,-apple-system,'Segoe UI',sans-serif;color:#20242a;margin:0}/*__BRAND_CSS__*/" + PAGE_CSS + TODAY_PAGE_CSS + LIVE_PAGE_CSS + "</style></head><body>" + head +
            '<div class="pk-meta"><a class="b" href="/debate-packs.html">← All packs</a><a class="b" href="/debate-packs/clips.html">Every clip →</a></div>'
            '<div id="lv"></div>'
            '<div id="dd"><p class="pk-note">Loading today\'s debate…</p></div>'
            '<p class="pk-note">Watch the debate as it happens and see who has spoken so far. The evening check makes the pack and scores every '
            'speaker onside. Footage is Parliament\'s; check its terms before using clips.</p>'
            "<script>window.PK_TODAY = " + json.dumps(data, ensure_ascii=False) + ";" + TODAY_PAGE_JS + LIVE_PAGE_JS + "</script></body></html>")


def write_today_page(site_dir, root=PACKS, today=None):
    from src import home_page
    rel = "debate-packs/today.html"
    os.makedirs(os.path.join(site_dir, "debate-packs"), exist_ok=True)
    with open(os.path.join(site_dir, rel), "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(brand.inject(today_page(site_dir, root, today)), rel))
    return rel


# ---------------------------------------------------------------- every clip (17 December 2026)
#
# Chris's Asana task, 17 December 2026: "Every clip James Bot cuts gets a permanent link (a dated pack or a clips
# page), never debate-packs/today.html, and is listed on the Monitor so staff can find it later." The Mini keeps
# the catalogue (live/clips.json, src/livewatch.py) and the Blob purge keeps each clip's 4:5, 16:9 and captions;
# this page lists them all, newest first, by day. James Bot links a clip as clips.html?date=<day>#<clip>.

CLIPS_PAGE_JS = r"""
(function(){
  var root = document.getElementById('cl'), q = document.getElementById('cl-q');
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function file(f, dl){ return '/api/live?file=' + encodeURIComponent(f) + (dl ? '&dl=1' : ''); }
  function day(d){ try { return new Date(d + 'T12:00:00Z').toLocaleDateString('en-GB', {weekday: 'long', day: 'numeric', month: 'long', year: 'numeric'}); } catch (e) { return d; } }
  function len(s){ s = Math.round(s || 0); return s >= 60 ? Math.floor(s / 60) + ':' + ('0' + s % 60).slice(-2) : s + 's'; }
  var want = new URLSearchParams(location.search).get('date') || '', all = [];
  function card(c){
    var f = c.files || {}, play = f.portrait || f.landscape;
    return '<div class="cl-c" id="' + esc(c.id) + '">' +
      (play ? '<video controls preload="none" src="' + file(play) + '"></video>' : '<div class="cl-nv">No video kept</div>') +
      '<div class="cl-b"><b>' + esc(c.name || 'Not named') + (c.party ? ' <small>' + esc(c.party) + '</small>' : '') + '</b>' +
      '<span class="cl-t">' + esc(c.title || '') + (c.house ? ' &middot; ' + esc(c.house) : '') + ' &middot; ' + len(c.seconds) + '</span>' +
      (c.quote ? '<q>' + esc(c.quote) + '</q>' : (c.passage ? '<p>' + esc(c.passage) + '&hellip;</p>' : '')) +
      '<div class="cl-a">' + (f.portrait ? '<a class="b1" href="' + file(f.portrait, 1) + '">4:5</a>' : '') +
      (f.landscape ? '<a href="' + file(f.landscape, 1) + '">16:9</a>' : '') + (f.srt ? '<a href="' + file(f.srt, 1) + '">Captions</a>' : '') +
      (c.link ? '<a href="' + esc(c.link) + '" target="_blank" rel="noopener">Source &#8599;</a>' : '') +
      '<a href="/debate-packs/today.html?date=' + esc(c.date) + '">The day\'s page</a>' +
      '<a href="#' + esc(c.id) + '" data-copy="' + esc(location.origin + c.page) + '">Copy link</a></div></div></div>';
  }
  function draw(){
    var t = (q.value || '').toLowerCase(), by = {}, order = [];
    all.forEach(function(c){
      if (t && [c.name, c.title, c.quote, c.passage, c.party].join(' ').toLowerCase().indexOf(t) < 0) return;
      if (!by[c.date]) { by[c.date] = []; order.push(c.date); } by[c.date].push(c);
    });
    root.innerHTML = order.length ? order.map(function(d){
      return '<h2 class="dp-h2' + (d === want ? ' cl-want' : '') + '" id="d-' + esc(d) + '">' + esc(day(d)) + ' <small class="cl-n">' + by[d].length + (by[d].length === 1 ? ' clip' : ' clips') + '</small></h2><div class="cl-g">' + by[d].map(card).join('') + '</div>';
    }).join('') : '<p class="pk-empty">' + (all.length ? 'No clip matches.' : 'No clips yet: tag James Bot with a Parliament TV link, or cut one on the debate-day page.') + '</p>';
    var target = location.hash ? document.getElementById(location.hash.slice(1)) : (want ? document.getElementById('d-' + want) : null);
    if (target) { target.classList.add('cl-hit'); target.scrollIntoView({block: 'center'}); }
  }
  root.addEventListener('click', function(ev){
    var a = ev.target.closest('[data-copy]'); if (!a) return;
    ev.preventDefault(); try { navigator.clipboard.writeText(a.getAttribute('data-copy')); a.textContent = 'Copied'; } catch (e) {}
  });
  q.addEventListener('input', draw);
  fetch('/api/live?clips=1', {credentials: 'same-origin'}).then(function(r){ return r.ok ? r.json() : {clips: []}; })
    .then(function(d){ all = d.clips || []; draw(); }).catch(function(){ root.innerHTML = '<p class="pk-empty">Couldn\'t load the clips just now.</p>'; });
})();
"""

CLIPS_PAGE_CSS = """
.cl-top { display:flex; gap:.6rem; align-items:center; margin:.6rem 0 1rem; flex-wrap:wrap; }
.cl-top input { flex:1; min-width:14rem; font:inherit; padding:.55rem .8rem; border:1.5px solid #D5DAE1; border-radius:999px; }
.cl-g { display:grid; grid-template-columns:repeat(auto-fill, minmax(19rem, 1fr)); gap:.8rem; }
.cl-c { background:#fff; border-radius:12px; box-shadow:0 1px 3px #2B2F3314; overflow:hidden; display:flex; flex-direction:column; }
.cl-c video, .cl-nv { width:100%; aspect-ratio:4/5; max-height:22rem; background:#000; object-fit:contain; }
.cl-nv { display:grid; place-items:center; color:#fff; font-size:.8rem; }
.cl-b { padding:.7rem .8rem .8rem; display:grid; gap:.35rem; font-size:.86rem; }
.cl-b small { color:#5F6670; font-weight:400; } .cl-t { color:#5F6670; font-size:.78rem; }
.cl-b q, .cl-b p { margin:0; max-height:6.5em; overflow:auto; }
.cl-a { display:flex; flex-wrap:wrap; gap:.35rem; }
.cl-a a { font:700 .74rem Roboto, sans-serif; border-radius:999px; padding:.35rem .65rem; text-decoration:none; border:1.5px solid #4285f4; color:#4285f4; background:#fff; }
.cl-a a.b1 { background:#4285f4; color:#fff; }
.cl-n { font:500 .8rem Roboto, sans-serif; color:#8A9097; margin-left:.3rem; }
.cl-hit { outline:3px solid #F2B705; outline-offset:2px; } .cl-want { color:#B80000; }
"""


def clips_page():
    head = brand.header("Debate packs · clips", "Every clip we have cut")
    return ("<!doctype html><html lang=\"en-GB\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
            "<title>Clips · Debate packs</title>"
            "<link href=\"https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&family=Roboto+Mono:wght@500&display=swap\" rel=\"stylesheet\">"
            "<style>body{font-family:Roboto,-apple-system,'Segoe UI',sans-serif;color:#20242a;margin:0}/*__BRAND_CSS__*/" + PAGE_CSS + CU_CSS + CLIPS_PAGE_CSS + "</style></head><body>" + head +
            '<div class="pk-meta"><a class="b" href="/debate-packs.html">← All packs</a><a class="b" href="/debate-packs/today.html">Today\'s debate</a></div>'
            '<div class="cl-top"><input id="cl-q" type="search" placeholder="Search by member, debate or words" aria-label="Search the clips"></div>'
            '<div id="cl"><p class="pk-note">Loading the clips…</p></div>'
            '<p class="pk-note">Every clip cut from Parliament TV or Oireachtas TV, by James Bot or on the debate-day page, newest first. '
            'Each keeps its 4:5, 16:9 and captions for good; the other shapes are on its day\'s page for three days. '
            'Footage is Parliament\'s: check its terms before a clip goes into anything public.</p>'
            "<script>" + CLIPS_PAGE_JS + "</script></body></html>")


def write_clips_page(site_dir):
    from src import home_page
    rel = "debate-packs/clips.html"
    os.makedirs(os.path.join(site_dir, "debate-packs"), exist_ok=True)
    with open(os.path.join(site_dir, rel), "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(brand.inject(clips_page()), rel))
    return rel


def sidebar_script():
    """The badge on the sidebar's Debate packs link on every UK page, and the
    8C box on This week: carried inside the sidebar, which every deploy
    refreshes in place (src/home_page.py)."""
    return ("<script>window.PK_TODAY_CSS = " + json.dumps(TODAY_CSS) + ";" + TODAY_JS +
            "(function(){ function go(){ pkToday(/^\\/(index\\.html|home\\.html)?$/.test(location.pathname) ? document.querySelector('.hero ~ .wrap') : null); }"
            " if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', go); else go(); })();</script>")


# The country editions' copy (22 October 2026; the UK-parity check of the
# Canadian staff site: "CA home has no Key debate today card like the UK
# home"). The same script and box over the edition's own feed,
# /<code>/debate-today.json (src/country_pages.py: the countries whose chamber
# publishes the day's business the same day, src/country_live.QUALIFYING),
# with the edition's paths. A country has no live page and no prep sheet, so
# the box's buttons open the day's published agenda and the edition's packs.
# Each swap is checked: a change to TODAY_JS that moves one fails loudly.
COUNTRY_TODAY_SWAPS = (
    ("fetch('/debate-today.json'", "fetch('{base}debate-today.json'"),
    ("'#side a[href=\"/debate-packs.html\"]'", "'#side a[href=\"{base}debate-packs.html\"]'"),
    ("href=\"/debate-packs/' + esc(p.slug)", "href=\"{base}debate-packs/' + esc(p.slug)"),
    # A country's pack can be made before the debate (src/country_packs_auto.py):
    # with no speakers yet it is a prep pack, not "0 speakers".
    ("' + p.speakers + ' speakers &middot; pack ready</small>'",
     "' + (p.speakers ? p.speakers + ' speakers &middot; pack ready' : 'Prep pack ready before the debate') + '</small>'"),
    ("<a class=\"b1\" href=\"/debate-packs/today.html\">Follow it live</a><a class=\"b2\" href=\"/debate-packs.html#coming\">Prep sheet</a>",
     "' + (e.url ? '<a class=\"b1\" href=\"' + esc(e.url) + '\" target=\"_blank\" rel=\"noopener\">The agenda</a>' : '') + '"
     "<a class=\"b2\" href=\"{base}debate-packs.html\">Debate packs</a>"),
)


def country_today_js(code):
    """TODAY_JS for a country edition: its feed and its packs' paths."""
    base = "/{0}/".format(code)
    js = TODAY_JS
    for old, new in COUNTRY_TODAY_SWAPS:
        if old not in js:
            raise ValueError("TODAY_JS changed: {0!r} not found".format(old))
        js = js.replace(old, new.format(base=base))
    return js


def country_sidebar_script(code):
    """sidebar_script for a country edition: its feed, its packs, its home."""
    js = country_today_js(code)
    home = "^\\/{0}\\/(index\\.html)?$".format(re.escape(code))
    return ("<script>window.PK_TODAY_CSS = " + json.dumps(TODAY_CSS) + ";" + js +
            "(function(){ function go(){ pkToday(/" + home + "/.test(location.pathname) ? document.querySelector('.hero ~ .wrap') : null); }"
            " if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', go); else go(); })();</script>")


def checklist_scores(folder):
    """{speaker key: ('yes'|'no', what scored it)} from checklist.md: the
    ONSIDE: lines and the SCORED BY: line under each (src/debatepack.py
    score_checklist). A line with no SCORED BY: was answered before scoring."""
    out, cur = {}, None
    for line in _read(os.path.join(folder, "checklist.md")).split("\n"):
        if line.startswith("### speaker:"):
            cur = line.split("speaker:", 1)[1].strip()
        elif cur and line.upper().startswith("ONSIDE:"):
            v = line.split(":", 1)[1].strip().lower()[:3]
            if v in ("yes", "no"):
                out[cur] = (v, "")
        elif cur and line.startswith("SCORED BY:") and cur in out:
            out[cur] = (out[cur][0], line.split(":", 1)[1].strip())
    return out
