"""The staff site's petitions page, in the site's own design (Christopher, 23
October 2026, picks from the petitions mock-ups): four counts at the top that
filter the list (1A); a toolbar like the 5CA's with a tab per parliament,
Stormont included (2A); a card per petition (3B) with a coloured edge when it
is with us or against us (6B); a bar to the next threshold (4A); the week's
fastest movers as bars (5A); a card opens in place with its history, stages,
response and debate (7A); and petition debates as the only dates (8).

    build(site_dir, conn) -> path of site_dir/petitions.html

Every figure is the parliament's own (petition.parliament.uk, the Senedd's
and Holyrood's petitions sites) as the weekly sweep stored it. Migration-only
petitions are left out, as everywhere (partner.petition_rows). With us or
against us comes only from config/petition_stances.yaml ({petition id: us |
them}); a petition with no entry has no edge, never a guessed one.

Stormont: the Northern Ireland Assembly has no e-petitions site that the
monitor could confirm (its 2014 review recommended one); petitions are
presented in the chamber by an MLA. Nothing is collected for it yet, and its
tab says so.
"""

from __future__ import annotations

import datetime
import glob
import html
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STANCES = os.path.join(ROOT, "config", "petition_stances.yaml")
PACKS = os.path.join(ROOT, "data", "packs")
# (tab slug, label, first threshold and what it earns, second and what it earns)
PARLIAMENTS = (
    ("westminster", "Westminster", (10000, "a Government response"), (100000, "a debate")),
    ("senedd", "Senedd", (250, "referral to the Petitions Committee"), (10000, "a Plenary debate")),
    ("holyrood", "Holyrood", None, None),
    ("stormont", "Stormont", None, None),
)


def e(text):
    return html.escape(str(text if text is not None else ""), quote=True)


def _day(iso):
    try:
        return datetime.date.fromisoformat(str(iso)[:10]).strftime("%-d %b %Y")
    except (TypeError, ValueError):
        return ""


def stances():
    try:
        import yaml
        with open(STANCES, encoding="utf-8") as handle:
            got = yaml.safe_load(handle) or {}
    except (OSError, ImportError):
        return {}
    return {str(k): v for k, v in got.items() if v in ("us", "them")}


def pack_for_petition():
    """{petition id: debate pack slug} where a pack's report or speeches cite the
    e-petition (by its number or its petition.parliament.uk link)."""
    out = {}
    for folder in sorted(glob.glob(os.path.join(PACKS, "*", ""))):
        slug = os.path.basename(folder.rstrip(os.sep))
        for name in ("report.md", "speeches.md", "roundup.md"):
            try:
                with open(os.path.join(folder, name), encoding="utf-8") as handle:
                    text = handle.read()
            except OSError:
                continue
            for m in re.finditer(r"(?:petitions?/|[Pp]etition (?:number |no\.? )?|e-petition )(\d{6})\b", text):
                out.setdefault(m.group(1), slug)
    return out


def stage_of(r, today):
    """open | response (past the first threshold, no response yet) | debate (past
    the second, not yet debated) | debated."""
    t = today.isoformat()
    if r.get("debate_outcome_at") or (r.get("scheduled_debate_date") and str(r["scheduled_debate_date"])[:10] <= t):
        return "debated"
    if r.get("debate_reached"):
        return "debate"
    if r.get("response_reached") and not r.get("government_response_at"):
        return "response"
    return "open"


def westminster(conn, today):
    from src import partner
    latest, rows = partner.petition_rows(conn)
    out = []
    for p in rows:
        r = conn.execute("SELECT closing_date, response_reached, government_response_at, debate_reached, "
                         "scheduled_debate_date, debate_outcome_at, opened_at FROM petitions WHERE id = ?", (p["id"],)).fetchone()
        extra = dict(zip(("closing_date", "response_reached", "government_response_at", "debate_reached",
                          "scheduled_debate_date", "debate_outcome_at", "opened_at"), r)) if r else {}
        hist = [n for (n,) in conn.execute("SELECT signatures FROM petition_snapshots WHERE petition_id = ? ORDER BY captured_at", (p["id"],))]
        out.append(dict(p, **extra, history=hist[-12:], url=(p["url"] or "").replace(".json", ""), stage=stage_of(extra, today)))
    return latest, out


def devolved(conn, nation, today):
    from src import partner
    latest, rows = partner.dv_petition_rows(conn, nation)
    out = []
    for p in rows:
        hist = [n for (n,) in conn.execute(
            "SELECT s.signatures FROM dv_petition_snapshots s JOIN dv_petitions d ON d.key = s.key WHERE d.nation = ? AND d.id = ? "
            "ORDER BY s.captured_at", (nation, p["id"]))]
        out.append(dict(p, history=hist[-12:], stage="open"))
    return latest, out


def debate_rows(conn, hidden=(11,)):
    """[(date, {"id", "action"})] for every Westminster petition with a debate
    date, open or closed, newest first: the only petition dates the site shows."""
    out = []
    for pid, action, areas, when in conn.execute(
            "SELECT id, action, areas, COALESCE(scheduled_debate_date, debate_outcome_at) FROM petitions "
            "WHERE COALESCE(scheduled_debate_date, debate_outcome_at) IS NOT NULL"):
        if [a for a in json.loads(areas or "[]") if a not in hidden]:
            out.append((when, {"id": pid, "action": action}))
    return sorted(out, key=lambda x: str(x[0]), reverse=True)


CSS = """
.pt-kpis { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:.6rem; margin-bottom:1rem; }
.pt-kpis button { text-align:left; background:#fff; border:2px solid transparent; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; padding:.7rem .9rem; cursor:pointer; font-family:inherit; }
.pt-kpis button.on { border-color:#4285f4; }
.pt-kpis b { display:block; font:900 1.6rem/1.1 Roboto, sans-serif; color:#20242a; }
.pt-kpis span { font-size:.8rem; color:#5F6670; }
.pt-bar { display:flex; flex-wrap:wrap; gap:.5rem; align-items:center; background:#fff; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; padding:.55rem .7rem; margin-bottom:1rem; }
.pt-seg { display:inline-flex; background:#EEF1F6; border-radius:999px; padding:3px; gap:2px; }
.pt-seg button { border:0; background:none; font:700 .8rem Roboto, sans-serif; color:#5F6670; padding:.45rem .75rem; border-radius:999px; cursor:pointer; }
.pt-seg button.on { background:#fff; color:#4285f4; box-shadow:0 1px 2px #0002; }
.pt-bar select, .pt-bar input { font:500 .84rem Roboto, sans-serif; border:1.5px solid #D6E4FD; border-radius:999px; padding:.42rem .85rem; background:#fff; }
.pt-bar input { flex:1; min-width:12rem; }
.pt-grid { display:grid; grid-template-columns:minmax(0,1.7fr) minmax(0,1fr); gap:1rem; align-items:start; }
.pt-list { display:grid; grid-template-columns:repeat(auto-fill,minmax(19rem,1fr)); gap:.7rem; }
.pt-c { background:#fff; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; padding:.85rem .95rem; display:grid; gap:.5rem; cursor:pointer; border-left:5px solid transparent; }
.pt-c.us { border-left-color:#1B7F3B; } .pt-c.them { border-left-color:#B80000; }
.pt-c.open-detail { grid-column:1/-1; cursor:default; }
.pt-c b.t { font:700 .95rem/1.3 Roboto, sans-serif; color:#20242a; }
.pt-row { display:flex; justify-content:space-between; align-items:baseline; gap:.5rem; }
.pt-n { font:900 1.35rem/1 Roboto, sans-serif; color:#20242a; font-variant-numeric:tabular-nums; }
.pt-g { font:700 .78rem Roboto, sans-serif; color:#1B7F3B; }
.pt-p { height:9px; background:#EEF1F6; border-radius:5px; overflow:hidden; }
.pt-p i { display:block; height:100%; background:#4285f4; border-radius:5px; }
.pt-s { font-size:.76rem; color:#5F6670; }
.pt-tag { font:700 .66rem/1 Roboto, sans-serif; letter-spacing:.04em; padding:.3rem .45rem; border-radius:999px; background:#EEF1F6; color:#5F6670; white-space:nowrap; }
.pt-tag.debated { background:#E8F0FE; color:#2F6FE0; } .pt-tag.debate, .pt-tag.response { background:#FFF3CD; color:#7A5B00; }
.pt-det { display:none; grid-template-columns:minmax(0,1.3fr) minmax(0,1fr); gap:1rem; border-top:1px solid #EEF1F6; padding-top:.7rem; }
.pt-c.open-detail .pt-det { display:grid; }
.pt-steps { display:grid; grid-template-columns:repeat(4,1fr); font-size:.72rem; text-align:center; margin-top:.5rem; }
.pt-steps div { border-top:4px solid #E3E8F0; padding-top:.35rem; color:#8A9097; }
.pt-steps div.done { border-color:#1B7F3B; color:#1B7F3B; font-weight:700; }
.pt-box { background:#F4F7FC; border-radius:10px; padding:.6rem .7rem; font-size:.84rem; }
.pt-box + .pt-box { margin-top:.5rem; }
.pt-box a { font-weight:700; color:#2F6FE0; text-decoration:none; }
.pt-side { display:grid; gap:1rem; }
.pt-panel { background:#fff; border-radius:16px; box-shadow:0 1px 3px #2B2F3314; padding:.9rem 1rem; }
.pt-panel h3 { font:900 1rem/1.2 Roboto, sans-serif; margin:0 0 .6rem; color:#20242a; }
.pt-lb { display:grid; gap:.45rem; }
.pt-lb div { display:grid; grid-template-columns:minmax(0,1fr) 3.6rem; gap:.15rem .5rem; align-items:center; font-size:.8rem; }
.pt-lb div > span:first-child { grid-column:1/-1; }
.pt-lb i { display:block; height:11px; border-radius:4px; background:#1B7F3B; }
.pt-lb b { text-align:right; font-size:.78rem; }
.pt-cal { display:grid; gap:.4rem; }
.pt-cal div { display:grid; grid-template-columns:4.2rem minmax(0,1fr); gap:.6rem; align-items:center; background:#F4F7FC; border-radius:9px; padding:.5rem .6rem; font-size:.82rem; }
.pt-cal .d { font:900 .74rem/1.15 Roboto, sans-serif; color:#2F6FE0; text-align:center; text-transform:uppercase; }
.pt-empty { color:#5F6670; font-size:.9rem; }
.pt-foot { color:#8A9097; font-size:.78rem; margin-top:1rem; max-width:52rem; }
@media (max-width: 980px) { .pt-grid, .pt-det { grid-template-columns:1fr; } .pt-kpis { grid-template-columns:repeat(2,minmax(0,1fr)); } }
"""

JS = r"""
(function(){
  var D = window.PT, cur = 'westminster', stage = '', kpi = '', q = '', area = '';
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function f(n){ return Number(n || 0).toLocaleString('en-GB'); }
  function spark(s, w, h){ if (!s || s.length < 2) return ''; var mn = Math.min.apply(0, s), mx = Math.max.apply(0, s), r = mx - mn || 1;
    var pts = s.map(function(v, i){ return (i * (w - 2) / (s.length - 1) + 1).toFixed(1) + ',' + (h - 3 - (v - mn) / r * (h - 6)).toFixed(1); }).join(' ');
    return '<svg width="100%" height="' + h + '" viewBox="0 0 ' + w + ' ' + h + '" preserveAspectRatio="none"><polyline fill="none" stroke="#4285f4" stroke-width="2" vector-effect="non-scaling-stroke" points="' + pts + '"/></svg>'; }
  var STAGE = {open: 'Open', response: 'Response due', debate: 'Debate due', debated: 'Debated'};
  function card(p, th){
    var t1 = th && th[0], t2 = th && th[1], nxt = !th ? null : (p.n < t1[0] ? t1 : t2);
    var bar = nxt ? '<div class="pt-p"><i style="width:' + Math.min(100, p.n / nxt[0] * 100).toFixed(1) + '%"></i></div><span class="pt-s">' +
      (p.n >= nxt[0] ? 'Passed ' + f(nxt[0]) + ': ' + esc(nxt[1]) : f(nxt[0] - p.n) + ' to ' + f(nxt[0]) + ' for ' + esc(nxt[1])) + '</span>' : '<span class="pt-s">' + esc(p.ms || '') + '</span>';
    var steps = th ? '<div class="pt-steps"><div class="done">Opened<br>' + esc(p.op || '') + '</div><div class="' + (p.n >= t1[0] ? 'done' : '') + '">' + f(t1[0]) + '</div><div class="' + (p.n >= t2[0] ? 'done' : '') + '">' + f(t2[0]) + '</div><div class="' + (p.st === 'debated' ? 'done' : '') + '">Debated</div></div>' : '';
    var det = '<div class="pt-det"><div>' + (p.h && p.h.length > 1 ? spark(p.h, 400, 90) + '<span class="pt-s">Signatures across our weekly snapshots</span>' : '<span class="pt-s">History builds week by week.</span>') + steps + '</div><div>' +
      (p.gr ? '<div class="pt-box"><b>Government response</b> · ' + esc(p.gr) + '<br><a href="' + esc(p.u) + '" target="_blank" rel="noopener">Read it on the petition page ↗</a></div>' : '') +
      (p.db ? '<div class="pt-box"><b>Debate</b> · ' + esc(p.db) + (p.pk ? '<br><a href="/debate-packs/' + esc(p.pk) + '.html">Open the debate pack →</a>' : '') + '</div>' : '') +
      (p.cl ? '<div class="pt-box">Closes ' + esc(p.cl) + '</div>' : '') +
      '<div class="pt-box"><a href="' + esc(p.u) + '" target="_blank" rel="noopener">The petition ↗</a></div></div></div>';
    return '<div class="pt-c ' + (p.sd || '') + '" data-i="' + esc(p.i) + '"><b class="t">' + esc(p.t) + '</b><div class="pt-row"><span class="pt-n">' + f(p.n) + '</span>' +
      (p.g ? '<span class="pt-g">+' + f(p.g) + ' this week</span>' : (p.nw ? '<span class="pt-s">new this week</span>' : '')) + '</div>' + bar +
      '<div class="pt-row"><span class="pt-s">' + esc(p.ar) + '</span><span class="pt-tag ' + p.st + '">' + STAGE[p.st] + '</span></div>' + det + '</div>';
  }
  function draw(){
    var P = D.parliaments[cur], rows = P.rows.filter(function(p){
      return (!stage || p.st === stage) && (!kpi || p.k.indexOf(kpi) >= 0) && (!area || p.ar.indexOf(area) >= 0) &&
        (!q || (p.t + ' ' + p.ar).toLowerCase().indexOf(q) >= 0); });
    document.getElementById('pt-list').innerHTML = P.note ? '<p class="pt-empty">' + esc(P.note) + '</p>' :
      (rows.map(function(p){ return card(p, P.th); }).join('') || '<p class="pt-empty">No petition matches.</p>');
    document.getElementById('pt-count').textContent = P.note ? '' : rows.length + ' of ' + P.rows.length;
    var mv = P.rows.filter(function(p){ return p.g > 0; }).sort(function(a, b){ return b.g - a.g; }).slice(0, 8), mx = mv.length ? mv[0].g : 1;
    document.getElementById('pt-lb').innerHTML = mv.map(function(p){ return '<div><span>' + esc(p.t.length > 52 ? p.t.slice(0, 51) + '…' : p.t) + '</span><span><i style="width:' + (p.g / mx * 100).toFixed(0) + '%"></i></span><b>+' + f(p.g) + '</b></div>'; }).join('') ||
      '<p class="pt-empty">Nothing gained signatures since the last sweep.</p>';
  }
  function seg(id, set){ var el = document.getElementById(id); el.addEventListener('click', function(ev){ var b = ev.target.closest('button'); if (!b) return;
    [].forEach.call(el.querySelectorAll('button'), function(x){ x.classList.toggle('on', x === b); }); set(b.dataset.v); draw(); }); }
  seg('pt-parl', function(v){ cur = v; });
  seg('pt-stage', function(v){ stage = v; });
  document.getElementById('pt-kpis').addEventListener('click', function(ev){ var b = ev.target.closest('button'); if (!b) return;
    var on = !b.classList.contains('on'); [].forEach.call(this.querySelectorAll('button'), function(x){ x.classList.remove('on'); });
    if (on) b.classList.add('on'); kpi = on ? b.dataset.k : ''; draw(); });
  document.getElementById('pt-q').addEventListener('input', function(){ q = this.value.toLowerCase(); draw(); });
  document.getElementById('pt-area').addEventListener('change', function(){ area = this.value; draw(); });
  document.getElementById('pt-list').addEventListener('click', function(ev){ if (ev.target.closest('a')) return; var c = ev.target.closest('.pt-c'); if (c) c.classList.toggle('open-detail'); });
  draw();
})();
"""


def build(site_dir, conn, area_labels=None, today=None):
    from src import brand, home_page
    today = today or datetime.date.today()
    labels = area_labels or {}
    sd, packs = stances(), pack_for_petition()
    latest, west = westminster(conn, today)
    parls = {}
    for slug, label, t1, t2 in PARLIAMENTS:
        if slug == "westminster":
            seen, rows = latest, west
        elif slug in ("senedd", "holyrood"):
            seen, rows = devolved(conn, "wales" if slug == "senedd" else "scotland", today)
        else:
            seen, rows = None, []
        data = []
        for p in rows:
            n = p.get("signatures") or 0
            keys = []
            if p["stage"] == "response":
                keys.append("response")
            if p["stage"] == "debate":
                keys.append("debate")
            if p["stage"] == "debated" or p.get("scheduled_debate_date"):
                keys.append("debated")
            data.append({
                "i": str(p["id"]), "t": p.get("action") or "", "n": n, "g": p.get("delta") or 0, "nw": bool(p.get("new")),
                "u": p.get("url"), "h": p.get("history") or [], "st": p["stage"], "k": keys,
                "ar": ", ".join(str(labels.get(a, a)) for a in p.get("areas") or []), "ms": p.get("milestone") or "",
                "sd": sd.get(str(p["id"]), ""), "op": _day(p.get("opened_at"))[:-5] if p.get("opened_at") else "",
                "gr": _day(p.get("government_response_at")), "cl": _day(p.get("closing_date")) if p.get("closing_date") else "",
                "db": ("debated " + _day(p.get("debate_outcome_at") or p.get("scheduled_debate_date"))) if p["stage"] == "debated" else (
                    "scheduled for " + _day(p["scheduled_debate_date"]) if p.get("scheduled_debate_date") else (
                        "passed 100,000: the Petitions Committee schedules the debate" if p["stage"] == "debate" else "")),
                "pk": packs.get(str(p["id"]))})
        parls[slug] = {"label": label, "th": [list(t1), list(t2)] if t1 else None, "rows": data, "seen": seen,
                       "note": ("Not collected yet. Stormont has no e-petitions site the monitor could confirm: petitions are "
                                "presented in the chamber by an MLA, and collecting those is the next step.") if slug == "stormont" else (
                           "" if data else "No open petition on our issues in the latest sweep.")}
    w = parls["westminster"]["rows"]
    kpis = [("", len(w), "open on our issues")] + [(k, sum(1 for p in w if k in p["k"]), t) for k, t in (
        ("response", "past 10,000 · response due"), ("debate", "past 100,000 · debate due"), ("debated", "debated or scheduled"))]
    debates = debate_rows(conn)
    cal = "".join('<div><span class="d">{0}</span><span><b>{1}</b><br><span class="pt-s">{2}{3}</span></span></div>'.format(
        e(_day(d)[:-5]), e(p["action"]), "Debated" if str(d)[:10] <= today.isoformat() else "Scheduled",
        ' · <a href="/debate-packs/{0}.html">debate pack</a>'.format(e(packs[str(p["id"])])) if packs.get(str(p["id"])) else "")
        for d, p in debates[:6]) or '<p class="pt-empty">No petition debate scheduled.</p>'
    issues = sorted({str(labels.get(a, a)) for p in west for a in p.get("areas") or []})
    page = ("<!doctype html><html lang=\"en-GB\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>E-petitions on our issues · CitizenGO staff</title>"
            "<link href=\"https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&display=swap\" rel=\"stylesheet\">"
            "<style>body{font-family:Roboto,-apple-system,'Segoe UI',sans-serif;color:#20242a;margin:0}/*__BRAND_CSS__*/" + CSS + "</style></head><body>" +
            brand.header("Petitions · as of " + e(_day(latest)), "E-petitions on our issues") +
            '<div class="pt-kpis" id="pt-kpis">' + "".join('<button data-k="{0}"><b>{1}</b><span>{2}</span></button>'.format(k, n, e(t)) for k, n, t in kpis) + '</div>'
            '<div class="pt-bar"><div class="pt-seg" id="pt-parl">' + "".join(
                '<button data-v="{0}" class="{1}">{2}</button>'.format(s, "on" if s == "westminster" else "", e(l)) for s, l, _a, _b in PARLIAMENTS) + '</div>'
            '<div class="pt-seg" id="pt-stage"><button data-v="" class="on">All</button><button data-v="open">Open</button><button data-v="response">Response due</button>'
            '<button data-v="debate">Debate due</button><button data-v="debated">Debated</button></div>'
            '<select id="pt-area" aria-label="Issue"><option value="">All issues</option>' + "".join('<option>{0}</option>'.format(e(a)) for a in issues) + '</select>'
            '<input id="pt-q" type="search" placeholder="Find a petition" aria-label="Find a petition"><span class="pt-s" id="pt-count"></span></div>'
            '<div class="pt-grid"><div class="pt-list" id="pt-list"></div><div class="pt-side">'
            '<div class="pt-panel"><h3>Moving fastest this week</h3><div class="pt-lb" id="pt-lb"></div></div>'
            '<div class="pt-panel"><h3>Petition debates</h3><div class="pt-cal">' + cal + '</div><p class="pt-s" style="margin:.6rem 0 0">'
            'The only petition dates on the site calendar.</p></div></div></div>'
            '<p class="pt-foot">Westminster: 10,000 signatures earn a Government response and 100,000 a debate. Senedd: 250 earn referral to the '
            'Petitions Committee and 10,000 a Plenary debate. Holyrood has no thresholds, so its cards show the petition\'s status. A coloured edge marks a '
            'petition with us (green) or against us (red), where one is set. Click a card for its history, response and debate.</p>'
            "<script>window.PT = " + json.dumps({"parliaments": parls}, ensure_ascii=False, separators=(",", ":")) + ";" + JS + "</script></body></html>")
    path = os.path.join(site_dir, "petitions.html")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(brand.inject(page), "petitions.html"))
    return path
