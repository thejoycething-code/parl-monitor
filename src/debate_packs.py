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

from src import brand

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACKS = os.path.join(ROOT, "data", "packs")
UK_DIR = re.compile(r"^\d{4}-\d{2}-\d{2}-")          # country packs carry a code first (de-2026-…)

# What a pack can hold, in the order the library shows it: (label, files that mean it's there).
PARTS = (
    ("Round-up", ("roundup.md",)),
    ("Report", ("article.md", "report.md")),
    ("Videos", ("social-cut.md", "final-cuts.md")),
    ("Quotes", ("quotes.md",)),
    ("Social", ("social.md",)),
)
_WHO = re.compile(r"\*\*Who spoke:\*\*\s*(\d+) members?, (\d+) contributions?")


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
    if p["blank"]:
        return '<span class="pill todo">{0} to check</span>'.format(p["blank"])
    if p["yes"] or p["no"]:
        return '<span class="pill ok">{0} onside</span>'.format(p["yes"])
    return '<span class="pill">No speakers</span>'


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
    where = p["house"] + (" · {0} contributions".format(p["contributions"]) if p["contributions"] else "")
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


def render(rows, built=None):
    e = html.escape
    areas = sorted({a for p in rows for a in p["areas"]})
    latest = rows[0] if rows else None
    head = brand.header("Debate packs", "Every key debate, ready to use")
    banner = ""
    if latest:
        banner = ('<div class="dp-latest"><div><div class="k">Latest pack</div><a href="/debate-packs/{5}.html"><b>{0}</b></a><small>{1}, {2} · {3} speakers</small></div>'
                  '{4}</div>').format(e(latest["title"]), e(latest["house"]), e(_day(latest["date"])), latest["speakers"], _check(latest), e(latest["slug"], quote=True))
    body = ('<table class="dp"><thead><tr><th>Date</th><th>Debate</th><th>Issues</th><th>Speakers</th><th>Onside check</th>'
            '<th>What\'s in it</th></tr></thead><tbody>' + "".join(_row(p) for p in rows) + '</tbody></table>'
            if rows else '<p class="dp-empty">No debate packs yet. The evening check makes one when a key debate happens.</p>')
    return ("<!doctype html><html lang=\"en-GB\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
            "<title>Debate packs · CitizenGO staff</title>"
            "<link href=\"https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&family=Roboto+Mono:wght@500&display=swap\" rel=\"stylesheet\">"
            "<style>body{font-family:Roboto,-apple-system,'Segoe UI',sans-serif;color:#20242a;margin:0}/*__BRAND_CSS__*/" + CSS + "</style></head>"
            "<body>" + head +
            '<p class="dp-lede">One pack per key debate in Parliament: the round-up, the onside check, the report, the videos, '
            'the key quotes and the social posts. A blue tag means that part is ready.</p>' + banner +
            '<div class="dp-filters"><button class="on" data-m="all">All</button><button data-m="todo">Needs onside check</button>'
            '<button data-m="done">Checked</button><select id="dp-area" aria-label="Issue"><option value="">All issues</option>' +
            "".join('<option>{0}</option>'.format(e(a)) for a in areas) + '</select><span class="pill" id="dp-n">{0} packs</span></div>'.format(len(rows)) +
            '<div class="dp-wrap">' + body + '</div>'
            '<p class="dp-foot">UK packs only for now. Footage is Parliament\'s, licensed by the Parliamentary Recording Unit: '
            'check its terms before a clip goes into anything public.' + (" Built " + e(built) + "." if built else "") + '</p>'
            "<script>" + SCRIPT + "</script></body></html>")


def write(site_dir, root=PACKS, built=None):
    from src import home_page
    page = brand.inject(render(packs(root), built))
    path = os.path.join(site_dir, "debate-packs.html")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(page, "debate-packs.html"))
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
    drive = meta.get("drive") or {}
    vids = [f for f in drive.get("files") or [] if f.get("name", "").endswith(".mp4") and f.get("id")]
    return drive.get("url"), vids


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
.pk-cuts { display:grid; grid-template-columns:repeat(auto-fill, minmax(14rem, 1fr)); gap:.5rem; }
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
    var c = e.target.closest('[data-copy]');
    if (c) { var t = c.dataset.copy, done = function(){ c.textContent = 'Copied'; setTimeout(function(){ c.textContent = 'Copy'; }, 1500); };
      if (navigator.clipboard) navigator.clipboard.writeText(t).then(done, function(){}); }
  });
})();
"""


def page(folder, names=None):
    """One pack folder -> its page (unwrapped), or None when it has no pack.json."""
    row = pack(folder, names)
    if row is None:
        return None
    e = html.escape
    meta = json.loads(_read(os.path.join(folder, "pack.json")) or "{}")
    shots = shotlist(folder)
    qs = quotes(folder)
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
    drive_url, vids = _drive_files(meta)
    event = meta.get("event")
    hansard = "https://hansard.parliament.uk/{0}/{1}/debates/{2}/".format(meta.get("house", "Commons"), meta.get("date", ""), meta.get("ext_id", ""))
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
            rail=rail or '<p class="pk-empty">No quotes yet: they come once the onside check is done.</p>')
    else:
        video = '<p class="pk-empty">No Parliament footage was found for this debate.</p>'
    cuts = "".join('<a href="https://drive.google.com/file/d/{0}/view" target="_blank" rel="noopener">{1}<span>{2} MB · opens on Drive</span></a>'.format(
        e(f["id"], quote=True), e(_video_label(f["name"])), round((f.get("bytes") or 0) / 1e6)) for f in vids)
    if cuts:
        cuts_html = '<div class="pk-cuts">' + cuts + '</div>'
    elif any(p == "Videos" for p in row["parts"]):
        cuts_html = '<p class="pk-empty">The cuts for this debate were made before packs went to Drive, so they are on the laptop only. Ask for them to be uploaded.</p>'
    else:
        cuts_html = '<p class="pk-empty">No cuts yet. The social cut and speech clips are made from the onside speakers once the check is done.</p>'
    video_tab = ('<section data-pane="video"><div class="pk-panel">' + video + '</div>'
                 '<div class="pk-panel"><h3>Cuts and speech clips</h3>' + cuts_html +
                 '<p class="pk-note">Footage is Parliament\'s, licensed by the Parliamentary Recording Unit. Its terms restrict use in '
                 'political campaigning and advertising: check them before a clip goes into anything public.</p></div></section>')

    # ---- Summary: the round-up's opening, without its title and speaker table
    summary_md = re.split(r"\n## ", roundup, maxsplit=1)[0]
    summary_md = re.sub(r"^\*[^\n]*Generated[^\n]*\*\s*$", "", summary_md, flags=re.M)
    summary_tab = '<section data-pane="summary"><div class="pk-panel pk-md">' + (markdown(summary_md, drop_title=True) or '<p class="pk-empty">No round-up yet.</p>') + '</div></section>'

    report_tab = '<section data-pane="report"><div class="pk-panel pk-md">' + (
        markdown(report) if report else '<p class="pk-empty">No report yet. The debate report is written once the onside check is done (src/debatereport.py).</p>') + '</div></section>'

    qcards = ""
    for name, party, seat, items in qs:
        for text, link in items:
            at, clock = cue(text, link)
            qcards += ('<div class="pk-quote"><q>{text}</q><div class="who">{tag}{name}{seat}</div><div class="acts">'
                       '<button data-copy="{copy}">Copy</button>{play}<a href="{link}" target="_blank" rel="noopener">Hansard ↗</a></div></div>').format(
                text=e(text), tag=_ptag(party), name=e(name), seat=e(" · " + seat) if seat else "",
                copy=e('"{0}" ({1}, {2})'.format(text, name, party), quote=True),
                play='<button data-at="{0}" data-label="{1}">▶ Play {2}</button>'.format(at, e("{0}, {1}".format(name, clock), quote=True), e(clock))
                if at is not None else "", link=e(link, quote=True))
    quotes_tab = '<section data-pane="quotes"><div class="pk-panel">' + (
        '<div class="pk-quotes">' + qcards + '</div><p class="pk-note">Whole sentences from speakers confirmed onside, each linked to its paragraph in Hansard.</p>'
        if qcards else '<p class="pk-empty">No quotes yet: they are taken from speakers confirmed onside.</p>') + '</div></section>'

    speakers = {}
    for s in shots:
        p = speakers.setdefault(s["speaker"], {"rows": [], **s})
        p["rows"].append(s)
    sp_rows = ""
    for name, p in speakers.items():
        secs = sum(r["seconds"] for r in p["rows"])
        verdict = {"yes": '<span class="v-yes">Yes</span>', "no": '<span class="v-no">No</span>'}.get(p["onside"], '<span class="v-un">Not checked</span>')
        if not p["party"]:
            verdict = '<span class="v-un">Minister or chair</span>'
        sp_rows += ('<tr><td>{tag}<b>{name}</b><small>{seat}</small></td><td>{rose}</td><td>{n}</td><td>{mins}</td><td>{dir}</td><td>{verdict}</td>'
                    '<td>{play}</td></tr>').format(tag=_ptag(p["party"]), name=e(name), seat=e(p["seat"]), rose=e(p["rose"]), n=len(p["rows"]),
                                                   mins=e("{0} min".format(max(1, round(secs / 60)))), dir=e(p["direction"]), verdict=verdict,
                                                   play='<button data-at="{0}" data-label="{1}">▶ {2}</button>'.format(
                                                       p["at"], e("{0}, {1}".format(name, p["rose"]), quote=True), e(p["rose"])) if p["at"] is not None else "")
    who_tab = ('<section data-pane="who"><div class="pk-panel"><div style="overflow-x:auto">' + (
        '<table class="pk-sp"><thead><tr><th>Speaker</th><th>Rose</th><th>Contributions</th><th>On their feet</th><th>Stance pass read</th>'
        '<th>Onside (your check)</th><th>Footage</th></tr></thead><tbody>' + sp_rows + '</tbody></table>' if sp_rows else
        '<p class="pk-empty">No speakers recorded.</p>') + '</div><p class="pk-note">The stance pass gives a first reading of each member\'s own words; '
        'only the onside check, made by a person, decides who is quoted or clipped.</p></div></section>')

    social_tab = '<section data-pane="social"><div class="pk-panel pk-md">' + (
        markdown(social, drop_title=True) if social else '<p class="pk-empty">No social posts yet. They are drafted with the report once the onside check is done.</p>') + '</div></section>'

    files = [("Hansard: the full debate", hansard, "hansard.parliament.uk")]
    if footage:
        files.append(("Parliament TV: the whole sitting", footage, "parliamentlive.tv"))
    if drive_url:
        files.append(("Drive folder: every cut, clip and caption file", drive_url, "Debate footage"))
    gh = "https://github.com/thejoycething-code/parl-monitor/tree/main/data/packs/" + row["slug"]
    files.append(("The pack's working files (checklist, shot list, cut notes)", gh, "GitHub"))
    files_tab = '<section data-pane="files"><div class="pk-panel"><div class="pk-files">' + "".join(
        '<a href="{0}" target="_blank" rel="noopener">{1}<span>{2}</span></a>'.format(e(u, quote=True), e(t), e(s)) for t, u, s in files) + '</div></div></section>'

    tabs = (("video", "Video", ""), ("summary", "Summary", ""), ("report", "Report", ""), ("quotes", "Key quotes", nq or ""),
            ("who", "Who spoke", len(speakers) or ""), ("social", "Social", ""), ("files", "Files", ""))
    tab_bar = '<nav class="pk-tabs" role="tablist">' + "".join(
        '<button data-tab="{0}" role="tab">{1}{2}</button>'.format(k, label, "<em>{0}</em>".format(n) if n != "" else "") for k, label, n in tabs) + '</nav>'

    try:
        when = datetime.date.fromisoformat(row["date"]).strftime("%A %-d %B %Y")
    except ValueError:
        when = row["date"]
    head = brand.header("Debate pack · {0} · {1}".format(e(row["house"]), e(when)), e(row["title"]))
    pills = "".join('<span class="pill">{0}</span>'.format(e(a)) for a in row["areas"]) + _check(row)
    links = '<a class="b" href="/debate-packs.html">← All packs</a><a class="b" href="{0}" target="_blank" rel="noopener">Hansard ↗</a>'.format(e(hansard, quote=True)) + (
        '<a class="b" href="{0}" target="_blank" rel="noopener">Parliament TV ↗</a>'.format(e(footage, quote=True)) if footage else "") + (
        '<a class="b" href="{0}" target="_blank" rel="noopener">Drive folder ↗</a>'.format(e(drive_url, quote=True)) if drive_url else "")
    onside_n = sum(1 for p in speakers.values() if p["onside"] == "yes" and p["party"])
    stats = [(row["speakers"], "speakers"), (row["contributions"] or len(shots), "contributions"), (onside_n, "onside (your check)"),
             (nq, "key quotes"), ("{0}h {1:02d}m".format(total // 3600, total % 3600 // 60) if total >= 3600 else "{0}m".format(total // 60), "footage")]
    stat_html = '<div class="pk-stats">' + "".join('<div><b>{0}</b><span>{1}</span></div>'.format(e(str(v)), e(k)) for v, k in stats) + '</div>'

    return ("<!doctype html><html lang=\"en-GB\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
            "<title>" + e(row["title"]) + " · Debate pack</title>"
            "<link href=\"https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&family=Roboto+Mono:wght@500&display=swap\" rel=\"stylesheet\">"
            "<style>body{font-family:Roboto,-apple-system,'Segoe UI',sans-serif;color:#20242a;margin:0}/*__BRAND_CSS__*/"
            "/*__PARTY_CSS__*/" + CSS + PAGE_CSS + "</style></head><body>" + head +
            '<div class="pk-meta">' + links + pills + '</div>' + stat_html + tab_bar +
            video_tab + summary_tab + report_tab + quotes_tab + who_tab + social_tab + files_tab +
            ('<p class="pk-note">Pack generated ' + e(m.group(1)) + '.</p>' if m else "") +
            "<script>" + PAGE_SCRIPT + "</script></body></html>")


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
        html_page = page(folder, names)
        if html_page is None:
            continue
        rel = "debate-packs/{0}.html".format(slug)
        with open(os.path.join(site_dir, rel), "w", encoding="utf-8") as handle:
            handle.write(home_page.wrap(parties.inject(brand.inject(html_page)), rel))
        done.append(slug)
    return done
