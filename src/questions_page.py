"""The staff site's questions and answers page, full width (Christopher, 24
October 2026, from the Q&A mock-ups):

  * one feed, newest first, across the last WINDOW_DAYS days, with a tab per
    parliament: Westminster, Holyrood, the Senedd and Stormont;
  * a ticker of what answers revealed (the judge's "why it matters" line of
    the top-tier answers), in place of an asker count;
  * each answer tagged by what it does, by rules on its text (4A: "No
    assessment made", "Information not held", "Holding answer", "Refers to an
    earlier answer", "No plans"), with the judge's line beside it (4B);
  * repeat questions folded together: one asker, one day, one answer;
  * every asker linked to their Politician Profile;
  * questions still awaiting an answer are selectable from the filter but
    hidden by default.

    build(site_dir, conn, area_labels) -> path of site_dir/questions.html

Sources, all already collected: Westminster's answered questions (items,
source_feed pq, with the full answer from the detail archive) and those still
waiting (pq_awaiting, tools/pull_pq_awaiting.py); Holyrood's, the Senedd's and
the Assembly's (sp_items, sd_items, ni_items). Migration-only questions are
left out, as everywhere; so is a question the judge scored 0 (not ours).
"""

from __future__ import annotations

import datetime
import html
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WINDOW_DAYS = 183
HIDDEN = (11,)
PARLIAMENTS = (("westminster", "Westminster"), ("holyrood", "Holyrood"), ("senedd", "Senedd"), ("stormont", "Stormont"))
# What an answer does, by rules on its text (no AI). First match per tag.
TAGS = (
    ("none", "No assessment made", re.compile(
        r"\bno (such |specific |formal )?assessments? (has|have) been (made|carried out|undertaken)|"
        r"\b(has|have) not (made|carried out|undertaken|conducted) (an?|any) (specific |formal )?assessment|"
        r"\bnot (made|carried out) (an?|any) assessment", re.I)),
    ("notheld", "Information not held", re.compile(
        r"\b(information|data)( requested)? (is|are) not (held|collected|available|recorded)|"
        r"\bdo(es)? not (hold|collect) (this|the|that|such|centrally)|\bnot (held|collected) centrally", re.I)),
    ("plans", "No plans", re.compile(r"\b(has|have) no (current )?plans\b|\bdo(es)? not (intend|plan)\b", re.I)),
    ("refer", "Refers to an earlier answer", re.compile(
        r"\b(I|we) refer(red)? (the|my) (hon\.?|honourable|noble|right)\b.{0,160}\b(answer|reply|response)", re.I | re.S)),
)


def e(text):
    return html.escape(str(text if text is not None else ""), quote=True)


def _areas(raw):
    try:
        got = json.loads(raw or "[]")
    except (TypeError, ValueError):
        got = [int(x) for x in re.findall(r"\d+", str(raw or ""))]
    return [a for a in (got if isinstance(got, list) else [got]) if a not in HIDDEN]


def tags(answer, holding=False):
    """[tag slug] for what an answer does."""
    if holding or not (answer or "").strip() or re.search(r"\bholding answer\b", answer or "", re.I):
        return ["holding"] if holding or answer else []
    return [slug for slug, _label, rx in TAGS if rx.search(answer)]


def _first_sentence(text, cap=240):
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text or "")).strip()
    m = re.match(r"(.{40,}?[.!?])(\s|$)", text)
    out = m.group(1) if m else text
    return out if len(out) <= cap else out[:cap].rsplit(" ", 1)[0] + "…"


def _plain(text):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(text or ""))).strip()


def _title_of(heading, question):
    """A Lords question has no heading: its own opening words stand in."""
    if heading:
        return heading
    q = re.sub(r"^To ask (His Majesty's Government|the Secretary of State for [^,]+|the Scottish Government|the Minister [^,]+?)[, ]+", "",
               _plain(question), flags=re.I)
    q = q[:1].upper() + q[1:]
    return (q[:90].rsplit(" ", 1)[0] + "…") if len(q) > 90 else q


def westminster(conn, since, today):
    from src.ingest import pqs as _pqs
    asker = {}
    for ref, mid in conn.execute("SELECT ref, member_id FROM mp_events WHERE kind = 'pq' AND date >= ?", (since,)):
        asker.setdefault(ref, mid)
    house_of = {str(i): h for i, h in conn.execute("SELECT id, house FROM members")}
    rows = conn.execute(
        "SELECT id, title, url, event_date, date_tabled, issue_areas, triage_score, why_it_matters, extra, mp_refs FROM items "
        "WHERE source_feed = 'pq' AND event_date >= ? AND (triage_score IS NULL OR triage_score >= 1) ORDER BY event_date DESC", (since,)).fetchall()
    ids = [str(r[0]).split(":")[-1] for r in rows]
    try:
        archive = _pqs.archive_map(os.path.join(ROOT, "data", "raw"), ids)
    except Exception:                                       # noqa: BLE001
        archive = {}
    out = []
    for (iid, title, url, answered, tabled, areas, score, why, extra, refs), qid in zip(rows, ids):
        areas = _areas(areas)
        if not areas:
            continue
        x = json.loads(extra) if extra else {}
        got = archive.get(qid) or {}
        answer = got.get("answer") or x.get("answer_text") or ""
        question = got.get("question") if len(got.get("question") or "") > len(x.get("question_text") or "") else x.get("question_text")
        mid = str(refs or asker.get("pq:" + qid) or "").split(",")[0].strip()
        house = x.get("house") or ("Lords" if "(Lords)" in (title or "") else "Commons")
        slug = "peers" if (house_of.get(mid) == "Lords" or house == "Lords") else "mps"
        out.append(_row("westminster", qid, house, x.get("heading"), question, answer, answered, tabled,
                        x.get("department"), x.get("member"), x.get("party"), slug, mid, url, areas, score, why,
                        bool(got.get("holding"))))
    try:
        waiting = conn.execute("SELECT id, uin, house, heading, question_text, member_id, member, party, department, tabled, due, "
                               "areas, url FROM pq_awaiting WHERE tabled >= ?", (since,)).fetchall()
    except Exception:                                       # noqa: BLE001
        waiting = []
    for qid, _uin, house, heading, question, mid, member, party, dept, tabled, due, areas, url in waiting:
        areas = _areas(areas)
        if areas:
            r = _row("westminster", qid, house, heading, question, "", None, tabled, dept, member, party,
                     "peers" if house == "Lords" else "mps", str(mid or ""), url, areas, None, "", False)
            r["due"] = due or ""
            out.append(r)
    return out


def devolved(conn, since):
    out = []
    try:
        for ref, title, dated, mid, party, areas, answered, answer, by, score, why in conn.execute(
                "SELECT reference, title, dated, msp_id, party, areas, answered, answer, answered_by, triage_score, why_it_matters "
                "FROM sp_items WHERE kind = 'question' AND dated >= ? AND (triage_score IS NULL OR triage_score >= 1)", (since,)):
            areas = _areas(areas)
            if areas:
                name = conn.execute("SELECT CASE WHEN instr(name, ', ') > 0 THEN COALESCE(preferred_name, substr(name, instr(name, ', ') + 2)) "
                                    "|| ' ' || substr(name, 1, instr(name, ', ') - 1) ELSE name END FROM sp_members WHERE person_id = ?",
                                    (mid,)).fetchone()
                out.append(_row("holyrood", ref, "Holyrood", None, title, answer, answered, dated, by and "Answered by " + by,
                                name[0] if name else None, party, "msps", str(mid or ""), _sp_url(ref), areas, score, why, False))
    except Exception:                                       # noqa: BLE001
        pass
    try:
        names = {n: str(p) for p, n in conn.execute("SELECT person_id, name FROM sd_members WHERE end_date IS NULL")}
        for ref, member, dated, body, answered, by, answer, areas, score, why in conn.execute(
                "SELECT reference, member_name, dated, body, answered, answered_by, answer, areas, triage_score, why_it_matters "
                "FROM sd_items WHERE dated >= ? AND (triage_score IS NULL OR triage_score >= 1)", (since,)):
            areas = _areas(areas)
            if areas:
                out.append(_row("senedd", ref, "Senedd", None, body, answer, answered, dated, by, member, None, "ms",
                                names.get(member, ""), None, areas, score, why, False))
    except Exception:                                       # noqa: BLE001
        pass
    try:
        for ref, title, dated, tabler, pid, minister, dept, areas, answered, answer, body, score, why, url in conn.execute(
                "SELECT reference, title, dated, tabler, tabler_person_id, minister, department, areas, answered, answer, body, "
                "triage_score, why_it_matters, url FROM ni_items WHERE kind = 'question' AND dated >= ? "
                "AND (triage_score IS NULL OR triage_score >= 1)", (since,)):
            areas = _areas(areas)
            if areas:
                out.append(_row("stormont", ref, "Assembly", None, body or title, answer, answered, dated, dept or minister,
                                tabler, None, "mlas", str(pid or ""), url, areas, score, why, False))
    except Exception:                                       # noqa: BLE001
        pass
    return out


def _sp_url(ref):
    return "https://www.parliament.scot/chamber-and-committees/questions-and-answers/question?ref={0}".format(ref) if ref else None


def _row(parl, qid, house, heading, question, answer, answered, tabled, dept, member, party, slug, mid, url, areas, score, why, holding):
    answer = _plain(answer)
    waiting = not answer and not holding
    return {"p": parl, "i": str(qid), "h": house or "", "t": _title_of(heading, question), "q": _plain(question),
            "a": answer, "s": "" if waiting else _first_sentence(answer), "d": (answered or tabled or "")[:10],
            "tb": (tabled or "")[:10], "dp": dept or "", "m": member or "", "pt": party or "",
            "pf": "/politicians/{0}/{1}.html".format(slug, mid) if mid else "", "u": url or "",
            "ar": areas, "sc": score, "w": why or "", "tg": [] if waiting else tags(answer, holding), "wt": waiting}


def fold(rows):
    """Repeat questions together: one asker, one day, one answer -> one entry
    with every heading ("3 questions, one answer")."""
    out, seen = [], {}
    for r in rows:
        key = (r["p"], r["m"], r["d"], r["a"].lower()[:400]) if r["a"] else None
        if key and key in seen:
            first = seen[key]
            first.setdefault("more", []).append({"t": r["t"], "u": r["u"], "q": r["q"]})
            first["ar"] = sorted(set(first["ar"]) | set(r["ar"]))
            continue
        if key:
            seen[key] = r
        out.append(r)
    return out


CSS = """
.qa-kpis { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:.6rem; margin-bottom:.8rem; }
.qa-kpis button { text-align:left; background:#fff; border:2px solid transparent; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; padding:.7rem .9rem; cursor:pointer; font-family:inherit; }
.qa-kpis button.on { border-color:#4285f4; }
.qa-kpis b { display:block; font:900 1.6rem/1.1 Roboto, sans-serif; color:#20242a; }
.qa-kpis span { font-size:.8rem; color:#5F6670; }
.qa-tick { display:flex; align-items:center; gap:.7rem; background:#20242a; color:#fff; border-radius:12px; padding:.55rem .8rem; margin-bottom:1rem; overflow:hidden; }
.qa-tick .lab { font:900 .7rem Roboto, sans-serif; letter-spacing:.12em; background:#E8B400; color:#20242a; padding:.3rem .5rem; border-radius:6px; white-space:nowrap; }
.qa-tick .rail { overflow:hidden; flex:1; mask-image:linear-gradient(90deg,transparent,#000 3%,#000 97%,transparent); }
.qa-tick .run { display:inline-flex; gap:2.5rem; white-space:nowrap; animation:qa-run var(--dur,120s) linear infinite; font-size:.86rem; }
.qa-tick .run:hover { animation-play-state:paused; }
.qa-tick a { color:#fff; text-decoration:none; } .qa-tick a b { color:#FBD85D; }
@keyframes qa-run { from { transform:translateX(0); } to { transform:translateX(-50%); } }
@media (prefers-reduced-motion: reduce) { .qa-tick .run { animation:none; } }
.qa-bar { display:flex; flex-wrap:wrap; gap:.5rem; align-items:center; background:#fff; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; padding:.55rem .7rem; margin-bottom:1rem; }
.qa-seg { display:inline-flex; background:#EEF1F6; border-radius:999px; padding:3px; gap:2px; }
.qa-seg button { border:0; background:none; font:700 .8rem Roboto, sans-serif; color:#5F6670; padding:.45rem .75rem; border-radius:999px; cursor:pointer; }
.qa-seg button.on { background:#fff; color:#4285f4; box-shadow:0 1px 2px #0002; }
.qa-seg button em { font-style:normal; font-weight:500; color:#8A9097; margin-left:.25rem; }
.qa-bar select, .qa-bar input { font:500 .84rem Roboto, sans-serif; border:1.5px solid #D6E4FD; border-radius:999px; padding:.42rem .85rem; background:#fff; }
.qa-bar input { flex:1; min-width:14rem; }
.qa-list { display:grid; gap:.7rem; }
.qa-c { background:#fff; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; padding:.85rem 1rem; display:grid; gap:.45rem; border-left:5px solid transparent; }
.qa-c.top { border-left-color:#E8B400; } .qa-c.wait { border-left-color:#C9CED6; background:#FAFBFD; }
.qa-meta { font-size:.78rem; color:#5F6670; } .qa-meta b { color:#20242a; }
.qa-meta a, .qa-c a.pf { color:#2F6FE0; font-weight:700; text-decoration:none; }
.qa-t { font:700 1rem/1.35 Roboto, sans-serif; color:#20242a; }
.qa-more { font-size:.84rem; color:#5F6670; } .qa-more b { color:#20242a; }
.qa-why { font-size:.86rem; color:#20242a; background:#FFF8E1; border-radius:9px; padding:.45rem .65rem; }
.qa-why b { color:#7A5B00; }
.qa-key { font-size:.88rem; background:#F4F7FC; border-radius:9px; padding:.45rem .65rem; } .qa-key b { color:#20242a; }
.qa-tags { display:flex; flex-wrap:wrap; gap:.3rem; }
.qa-tag { font:700 .68rem/1 Roboto, sans-serif; padding:.32rem .5rem; border-radius:999px; background:#EEF1F6; color:#5F6670; }
.qa-tag.none, .qa-tag.notheld { background:#FBE1DF; color:#B80000; } .qa-tag.holding, .qa-tag.wait { background:#FFF3CD; color:#7A5B00; }
.qa-tag.plans { background:#EDE7F6; color:#5E35B1; } .qa-tag.top { background:#FFF3CD; color:#7A5B00; }
.qa-full { display:none; gap:.6rem; grid-template-columns:1fr 1fr; border-top:1px solid #EEF1F6; padding-top:.6rem; font-size:.86rem; line-height:1.5; }
.qa-c.open .qa-full { display:grid; }
.qa-full h4 { margin:0 0 .25rem; font:700 .7rem Roboto, sans-serif; letter-spacing:.08em; text-transform:uppercase; color:#8A9097; }
.qa-tog { background:none; border:0; padding:0; font:700 .8rem Roboto, sans-serif; color:#2F6FE0; cursor:pointer; justify-self:start; }
.qa-empty { color:#5F6670; } .qa-foot { color:#8A9097; font-size:.78rem; margin-top:1rem; }
.qa-pager { text-align:center; margin-top:1rem; }
.qa-pager button { font:700 .85rem Roboto, sans-serif; border:1.5px solid #D6E4FD; background:#fff; color:#2F6FE0; border-radius:999px; padding:.5rem 1.1rem; cursor:pointer; }
@media (max-width: 900px) { .qa-full { grid-template-columns:1fr; } .qa-kpis { grid-template-columns:1fr 1fr; } }
"""

JS = r"""
(function(){
  var D = window.QA, P = 'westminster', st = 'answered', area = '', tag = '', top = false, q = '', shown = 40;
  var LAB = D.tags, AREA = D.areas;
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function day(d){ if (!d) return ''; var x = new Date(d + 'T12:00:00'); return x.toLocaleDateString('en-GB', {day:'numeric', month:'short', year:'numeric'}); }
  function card(r){
    var who = r.m ? (r.pf ? '<a href="' + esc(r.pf) + '">' + esc(r.m) + '</a>' : esc(r.m)) + (r.pt ? ' (' + esc(r.pt) + ')' : '') : '';
    var meta = '<b>' + day(r.d) + '</b> · ' + esc(r.h) + (r.dp ? ' · ' + esc(r.dp) : '') + (who ? ' · ' + who : '') +
      (r.wt ? ' · tabled ' + day(r.tb) + (r.due ? ', <b>answer due ' + day(r.due) + '</b>' : '') : '');
    var more = r.more ? '<div class="qa-more"><b>' + (r.more.length + 1) + ' questions, one answer:</b> ' +
      [r].concat(r.more).map(function(x){ return esc(x.t); }).join(' · ') + '</div>' : '';
    var tg = (r.wt ? '<span class="qa-tag wait">Awaiting an answer</span>' : '') + (r.sc === 3 ? '<span class="qa-tag top">Top tier</span>' : '') +
      r.tg.map(function(t){ return '<span class="qa-tag ' + t + '">' + esc(LAB[t]) + '</span>'; }).join('') +
      r.ar.map(function(a){ return '<span class="qa-tag">' + esc(AREA[a] || a) + '</span>'; }).join('');
    var qs = [r].concat(r.more || []).map(function(x){ return '<p>' + esc(x.q) + (x.u ? ' <a href="' + esc(x.u) + '" target="_blank" rel="noopener">↗</a>' : '') + '</p>'; }).join('');
    return '<div class="qa-c' + (r.sc === 3 ? ' top' : '') + (r.wt ? ' wait' : '') + '"><div class="qa-meta">' + meta + '</div>' +
      '<div class="qa-t">' + esc(r.t) + '</div>' + more +
      (r.w && !r.wt ? '<div class="qa-why"><b>Why it matters:</b> ' + esc(r.w) + '</div>' : '') +
      (r.s ? '<div class="qa-key"><b>In short:</b> ' + esc(r.s) + '</div>' : '') +
      '<div class="qa-tags">' + tg + '</div>' +
      '<button class="qa-tog">' + (r.wt ? 'The question ▾' : 'Full question and answer ▾') + '</button>' +
      '<div class="qa-full"><div><h4>The question</h4>' + qs + '</div>' +
      (r.wt ? '<div><h4>The answer</h4><p class="qa-empty">Not answered yet.</p></div>' : '<div><h4>The answer</h4><p>' + esc(r.a || 'Holding answer: no substantive reply yet.') + '</p></div>') + '</div></div>';
  }
  function rows(){
    return D.rows.filter(function(r){
      return r.p === P && (st === 'all' || (st === 'awaiting') === r.wt) && (!area || r.ar.indexOf(+area) >= 0) &&
        (!tag || r.tg.indexOf(tag) >= 0) && (!top || r.sc === 3) &&
        (!q || (r.t + ' ' + r.q + ' ' + r.a + ' ' + r.m + ' ' + r.dp).toLowerCase().indexOf(q) >= 0); });
  }
  function draw(){
    var all = rows(), list = all.slice(0, shown);
    document.getElementById('qa-list').innerHTML = D.notes[P] && !D.rows.some(function(r){ return r.p === P; }) ?
      '<p class="qa-empty">' + esc(D.notes[P]) + '</p>' : (list.map(card).join('') || '<p class="qa-empty">No question matches.</p>');
    document.getElementById('qa-count').textContent = all.length + ' shown';
    document.getElementById('qa-pager').innerHTML = all.length > shown ? '<button>Show ' + Math.min(40, all.length - shown) + ' more of ' + (all.length - shown) + '</button>' : '';
    [].forEach.call(document.querySelectorAll('#qa-st button'), function(b){
      var n = D.rows.filter(function(r){ return r.p === P && (b.dataset.v === 'all' || (b.dataset.v === 'awaiting') === r.wt); }).length;
      b.querySelector('em').textContent = n; });
  }
  function seg(id, set){ var el = document.getElementById(id); el.addEventListener('click', function(ev){ var b = ev.target.closest('button'); if (!b) return;
    [].forEach.call(el.querySelectorAll('button'), function(x){ x.classList.toggle('on', x === b); }); set(b.dataset.v); shown = 40; draw(); }); }
  seg('qa-parl', function(v){ P = v; });
  seg('qa-st', function(v){ st = v; });
  document.getElementById('qa-area').addEventListener('change', function(){ area = this.value; shown = 40; draw(); });
  document.getElementById('qa-tag').addEventListener('change', function(){ tag = this.value; shown = 40; draw(); });
  document.getElementById('qa-q').addEventListener('input', function(){ q = this.value.toLowerCase(); shown = 40; draw(); });
  document.getElementById('qa-kpis').addEventListener('click', function(ev){ var b = ev.target.closest('button'); if (!b) return;
    var on = !b.classList.contains('on'); [].forEach.call(this.querySelectorAll('button'), function(x){ x.classList.remove('on'); });
    top = false; tag = ''; document.getElementById('qa-tag').value = '';
    if (on) { b.classList.add('on'); if (b.dataset.k === 'top') top = true; else if (b.dataset.k) { tag = b.dataset.k; document.getElementById('qa-tag').value = tag; } }
    shown = 40; draw(); });
  document.getElementById('qa-list').addEventListener('click', function(ev){ var b = ev.target.closest('.qa-tog'); if (!b) return;
    var c = b.closest('.qa-c'); c.classList.toggle('open'); b.textContent = b.textContent.replace(/[▾▴]/, c.classList.contains('open') ? '▴' : '▾'); });
  document.getElementById('qa-pager').addEventListener('click', function(ev){ if (ev.target.closest('button')) { shown += 40; draw(); } });
  draw();
})();
"""

NOTES = {"senedd": "", "stormont": "", "holyrood": ""}


def build(site_dir, conn, area_labels=None, today=None):
    from src import brand, home_page
    today = today or datetime.date.today()
    labels = area_labels or {}
    since = (today - datetime.timedelta(days=WINDOW_DAYS)).isoformat()
    rows = fold(sorted(westminster(conn, since, today) + devolved(conn, since), key=lambda r: (r["d"], r["i"]), reverse=True))
    answered = [r for r in rows if not r["wt"]]
    w = [r for r in answered if r["p"] == "westminster"]
    latest = max((r["d"] for r in w), default=today.isoformat())
    week = (datetime.date.fromisoformat(latest) - datetime.timedelta(days=6)).isoformat()
    kpis = (("", sum(1 for r in w if r["d"] >= week), "Westminster answers in the week to " + _day(latest)),
            ("top", sum(1 for r in w if r["sc"] == 3), "top-tier answers since " + _day(since)),
            ("none", sum(1 for r in w if "none" in r["tg"]), "said no assessment had been made"))
    tick = [r for r in answered if r["sc"] == 3 and r["w"]][:14]
    run = "".join('<span><a href="{0}" target="_blank" rel="noopener"><b>{1} · {2}</b> {3}</a></span>'.format(
        e(r["u"] or "#"), e(_day(r["d"])), e(r["h"]), e(r["w"])) for r in tick)
    ticker = ('<div class="qa-tick" aria-label="What answers revealed"><span class="lab">REVEALED</span><div class="rail">'
              '<div class="run" style="--dur:{0}s">{1}{1}</div></div></div>').format(max(60, 9 * len(tick)), run) if tick else ""
    used = sorted({a for r in rows for a in r["ar"]})
    data = {"rows": rows, "tags": dict([(s, l) for s, l, _rx in TAGS] + [("holding", "Holding answer")]),
            "areas": {a: labels.get(a, str(a)) for a in used},
            "notes": {"holyrood": "No Holyrood question on our issues in the window.",
                      "senedd": "No Senedd question on our issues in the window.",
                      "stormont": "No Assembly question on our issues in the window.", "westminster": ""}}
    page = ("<!doctype html><html lang=\"en-GB\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>Questions and answers · CitizenGO staff</title>"
            "<link href=\"https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&display=swap\" rel=\"stylesheet\">"
            "<style>body{font-family:Roboto,-apple-system,'Segoe UI',sans-serif;color:#20242a;margin:0}/*__BRAND_CSS__*/" + CSS + "</style></head><body>" +
            brand.header("Questions and answers · since " + e(_day(since)), "Written questions on our issues") +
            '<div class="qa-kpis" id="qa-kpis">' + "".join('<button data-k="{0}"><b>{1}</b><span>{2}</span></button>'.format(k, n, e(t)) for k, n, t in kpis) +
            '</div>' + ticker +
            '<div class="qa-bar"><div class="qa-seg" id="qa-parl">' + "".join(
                '<button data-v="{0}" class="{1}">{2}</button>'.format(s, "on" if s == "westminster" else "", e(l)) for s, l in PARLIAMENTS) + '</div>'
            '<div class="qa-seg" id="qa-st"><button data-v="answered" class="on">Answered<em></em></button>'
            '<button data-v="awaiting">Awaiting an answer<em></em></button><button data-v="all">All<em></em></button></div>'
            '<select id="qa-area" aria-label="Issue"><option value="">All issues</option>' +
            "".join('<option value="{0}">{1}</option>'.format(a, e(labels.get(a, a))) for a in used) + '</select>'
            '<select id="qa-tag" aria-label="What the answer does"><option value="">Any answer</option>' +
            "".join('<option value="{0}">{1}</option>'.format(s, e(l)) for s, l in data["tags"].items()) + '</select>'
            '<input id="qa-q" type="search" placeholder="Search questions, answers, members" aria-label="Search">'
            '<span class="qa-meta" id="qa-count"></span></div>'
            '<div class="qa-list" id="qa-list"></div><div class="qa-pager" id="qa-pager"></div>'
            '<p class="qa-foot">Every written question on our issues in the last six months, from each parliament\'s own record. '
            '"Why it matters" is the monitor\'s judge; the tags read the answer\'s own words by rule (no AI). Repeat questions with one '
            'answer are folded together. Questions still waiting for an answer are under "Awaiting an answer". Migration-only questions '
            'are left out.</p>'
            "<script>window.QA = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + ";" + JS + "</script></body></html>")
    path = os.path.join(site_dir, "questions.html")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(brand.inject(page), "questions.html"))
    return path


def _day(iso):
    try:
        return datetime.date.fromisoformat(str(iso)[:10]).strftime("%-d %b %Y")
    except (TypeError, ValueError):
        return ""
