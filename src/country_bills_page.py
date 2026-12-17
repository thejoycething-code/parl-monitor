"""Bills pages for the country editions: /<code>/bills.html and a page per bill.

Christopher, 28 October 2026 ("Start with Bills"): the UK parity tracker's
package A1. The UK's Bills page (src/bills_page.py) is an index with Home's
stage track on every card and a page per bill with its journey and its
amendments. Every country edition already holds the same facts for its
watched bills and its bills on our ground: country_votes.timelines (through
the sidecar data/tracker/country-timelines.json, else the store) gives each
bill its title, link, areas, latest stage and dated events (introduced,
stage, agenda, vote, end) and what is coming up. This module draws them in
the UK's layout, with the UK's CSS and countdowns, and nothing else:

  * the track has four steps every legislature shares (introduced, before
    the chamber, voted, concluded), not the UK's readings, which most
    chambers do not have;
  * "concluded" is the store's own end event or a stage that says the bill
    became law (LAW); a bill is never guessed into law;
  * the amendments table is the recorded votes on amendments the timelines
    already carry (a vote whose text names an amendment in the chamber's own
    words, AMENDMENT), with the chamber's tally and result as stored. A
    country whose amendments are not voted by roll call shows none, and the
    page says so;
  * an SIs tab (29 October 2026, "build the Canada pages"; the parity
    tracker's Canada Bills cell, "no SIs tab"): every instrument of the
    edition's on our ground or watched in sec_leg (src/secondary_leg.py,
    the same rows as the edition's Secondary legislation block), with its
    procedure, latest recorded step and any comment or scrutiny deadline as
    a countdown. Shown only where the store holds instruments for the
    edition; the UK's parent-Act column is left out, as sec_leg does not
    record one.

    write(site_dir, code, per_country, labels, today, conn=conn) -> [paths]

per_country is country_site.bill_items' input: [(cc, name, bills)].
"""

from __future__ import annotations

import glob
import json
import os
import re

from src import bills_page as bp

HIDDEN = (11,)                 # partner.HIDDEN_AREAS: migration, left off every page
STEPS = ("Introduced", "Before the chamber", "Voted", "Concluded")
LAW = re.compile(r"promulgat|royal assent|became public law|signed by (the )?president|podpisa|sancionad|"
                 r"publicad[ao] en el|publicad[ao] no di|verkündet|bundesgesetzblatt|dz\.? ?u\.|staatsblad|"
                 r"gazzetta ufficiale|in vigore|entr[eé]e en vigueur|ley n|lei n|zákon č|narodne novine|"
                 r"assented|enacted|\bassent\b|^act \d+ of \d{4}", re.I)
AMENDMENT = re.compile(r"amend|enmienda|emend|änderungsantrag|abänderung|poprawk|alteraç|amendement|"
                       r"pozměň|pozmeň|amandman|módosító|destaque|emenda|reserva", re.I)
# Words that name a bill, not an amendment to it: "Marriage Equality Amendment
# Bill 2013", "Legislation Amendment (Miscellaneous Amendments) Bill", "An Act
# to amend the Criminal Code", "the Resolution, as Amended".
NOT_AMENDMENT = re.compile(r"\bamendments?\s*(\([^)]*\)\s*)?(bill|act)\b|\([^)]*\bamendments?\b[^)]*\)\s*bill\b|"
                           r"\bact to amend\b|\bas amended\b|\bconsequential amendments?\b", re.I)
PASSED = re.compile(r"\b(adopt|agreed|aprobad|approvat|angenommen|przyjęt|aprovad|aangenomen|carried|passed|"
                    r"elfogad|prihvać|schválen|adopté|prešiel)", re.I)
REJECTED = re.compile(r"\b(reject|negativ|rechazad|respint|abgelehnt|odrzuc|rejeitad|verworpen|lost|defeated|"
                      r"elutasít|odbijen|neschválen|rejeté|neprešiel|failed)", re.I)


def e(text):
    return bp.e(text)


def _areas(raw, labels):
    out = []
    for a in raw or []:
        if a in HIDDEN or str(a) in {str(h) for h in HIDDEN}:
            continue
        try:
            key = int(a)
        except (TypeError, ValueError):
            key = a
        out.append(str(labels.get(key, labels.get(str(key), a))))
    return out


def is_amendment(text):
    """A vote on an amendment, in the chamber's own words, once the words that
    only name the bill are set aside."""
    return bool(AMENDMENT.search(NOT_AMENDMENT.sub(" ", text or "")))


def _law(text):
    return bool(text and LAW.search(text))


def _outcome(text):
    """('ag'|'neg'|'nc', label) from the vote text the store wrote."""
    tail = (text or "").rsplit(";", 1)[-1]
    if REJECTED.search(tail):
        return "neg", "Rejected"
    if PASSED.search(tail):
        return "ag", "Agreed"
    if REJECTED.search(text or ""):
        return "neg", "Rejected"
    if PASSED.search(text or ""):
        return "ag", "Agreed"
    return "nc", "Result as recorded"


def shape(cc, country, b, labels, today):
    """One bill for the pages: the timeline row made into the UK's keys."""
    events = sorted((list(ev) for ev in b.get("events") or []), key=lambda ev: (ev[0] or "", ev[1]))
    kinds = {ev[1] for ev in events if ev[0] and ev[0] <= today}
    ends = [ev for ev in events if ev[1] == "end"]
    stage = b.get("stage") or ""
    law = _law(stage) or any(_law(ev[2]) for ev in ends + [ev for ev in events if ev[1] == "stage"])
    closed = law or bool(ends)
    upcoming = sorted({(u[0], u[1] if len(u) > 1 else "") for u in (b.get("upcoming") or []) if u and u[0] and u[0] >= today})
    upcoming = sorted(set(upcoming) | {(ev[0], ev[2]) for ev in events if ev[1] == "agenda" and ev[0] and ev[0] >= today})
    done = [bool(b.get("introduced")) or "introduced" in kinds,
            bool(kinds & {"stage", "agenda", "vote"}),
            "vote" in kinds,
            closed]
    # A step is done only on its own evidence: a bill withdrawn unvoted keeps
    # an empty "voted" step. The first step still open on a live bill is now.
    track, now_set = [], False
    for ok in done:
        if ok:
            track.append(("c", "done"))
        elif not closed and not now_set:
            track.append(("c", "now"))
            now_set = True
        else:
            track.append(("c", "todo"))
    votes = [ev for ev in events if ev[1] == "vote"]
    # Nothing ahead: say when the bill was last on an agenda, so a bill a
    # committee met on last week does not read as idle (Chris's Canada
    # "Known problems" list, 17 December 2026: C-34 and S-209).
    past = [ev for ev in events if ev[1] == "agenda" and ev[0] and ev[0] < today]
    none_text = "Nothing scheduled" + (" · last listed {0}: {1}".format(
        bp._day(past[-1][0]), (past[-1][2] or "")[:80]) if past else "")
    amends = [ev for ev in votes if is_amendment(ev[2])]
    end_note = ""
    if closed:
        end_note = "Became law" if law else (ends[-1][2] if ends else "Concluded")
    key = str(b.get("key") or b.get("title"))
    return {
        "cc": cc, "country": country, "key": key, "slug": bp.slug("{0}-{1}".format(cc, key))[:80] or bp.slug(b.get("title") or key)[:80],
        "title": b.get("title") or key, "url": b.get("url") or "", "areas": _areas(b.get("areas"), labels),
        "stage": stage, "stage_date": b.get("stage_date") or "", "introduced": b.get("introduced") or "",
        "last": b.get("last") or (events[-1][0] if events else ""), "events": events, "upcoming": upcoming,
        "track": track, "none_text": none_text, "live": not closed, "law": law, "end_note": end_note,
        "votes": votes, "amends": amends,
    }


def gather(per_country, labels, today):
    out = []
    for cc, country, bills in per_country:
        for b in bills or []:
            raw = b.get("areas") or []
            if raw and all(a in HIDDEN or str(a) in ("11",) for a in raw):
                continue                                    # migration only: shown nowhere
            out.append(shape(cc, country, b, labels, today))
    seen, unique = set(), []
    for b in out:
        if b["slug"] in seen:
            b["slug"] = (b["slug"] + "-" + str(len(seen)))[:90]
        seen.add(b["slug"])
        unique.append(b)
    unique.sort(key=lambda b: (not b["live"], b["upcoming"][0][0] if b["upcoming"] else "9999", "~" + (b["last"] or "")), reverse=False)
    return unique


def _track_html(b):
    from src import home_page
    return home_page._track_html(b["track"], ("Introduced", "Voted", "Concluded"))


INDEX_JS = r"""
(function(){
  var D = window.CB, cc = '', mode = 'live', q = '', area = '';
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function card(b){
    return '<div class="bl-c' + (b.live ? '' : ' closed') + '"><h3>' + (D.many ? '<span class="bl-tag">' + esc(b.cc.toUpperCase()) + '</span>' : '') +
      (b.law ? '<span class="bl-tag ACT">LAW</span>' : '') + '<a href="' + esc(D.base) + 'bills/' + esc(b.s) + '.html">' + esc(b.t) + '</a></h3>' +
      (b.ar.length ? '<span class="bl-ar">' + esc(b.ar.join(' · ')) + '</span>' : '') + b.tr +
      '<span class="bl-st">' + esc(b.st || 'Stage not recorded') + (b.sd ? ' · ' + esc(b.sd) : '') + (b.live ? '' : ' · ' + esc(b.cn)) + '</span>' +
      (b.live ? '<div class="bl-nx"><span class="bl-cd" data-d="' + esc(JSON.stringify(b.d)) + '" data-none="' + esc(b.nt || 'Nothing scheduled') + '"></span></div>' : '') +
      (b.am ? '<div class="bl-am">' + esc(b.am) + '</div>' : '') + '</div>';
  }
  function siRow(s){
    return '<tr><td>' + (D.many ? '<span class="bl-tag">' + esc(s.cc.toUpperCase()) + '</span>' : '') +
      (s.u ? '<a href="' + esc(s.u) + '" target="_blank" rel="noopener">' + esc(s.t) + ' ↗</a>' : esc(s.t)) +
      (s.k ? '<br><span class="bl-s">' + esc(s.k) + '</span>' : '') + (s.ar.length ? '<br><span class="bl-ar">' + esc(s.ar.join(' · ')) + '</span>' : '') +
      '</td><td>' + esc(s.pr || 'not recorded') + '</td><td>' + esc(s.st || 'not recorded') + '</td><td>' +
      (s.dl ? '<span class="bl-cd" data-m="end" data-d="' + esc(JSON.stringify([[s.dl, '']])) + '"></span>' + (s.dk ? ' <span class="bl-s">' + esc(s.dk) + '</span>' : '') : 'none recorded') + '</td></tr>';
  }
  function draw(){
    var list = document.getElementById('bl-list'), n = document.getElementById('bl-n');
    if (mode === 'sis') {
      var sall = D.sis.filter(function(s){ return !cc || s.cc === cc; });
      var srows = sall.filter(function(s){ return (!area || s.ar.indexOf(area) >= 0) && (!q || (s.t + ' ' + s.k + ' ' + s.st).toLowerCase().indexOf(q) >= 0); });
      list.className = '';
      list.innerHTML = srows.length ? '<table class="bl-tbl"><thead><tr><th>Instrument</th><th>Procedure</th><th>Latest step</th><th>Deadline</th></tr></thead><tbody>' +
        srows.map(siRow).join('') + '</tbody></table>' : '<p class="bl-empty">No instrument matches.</p>';
      n.textContent = srows.length + ' of ' + sall.length + ' instruments';
      blCountdowns(list);
      return;
    }
    list.className = 'bl-list';
    var all = D.bills.filter(function(b){ return (mode === 'live') === b.live && (!cc || b.cc === cc); });
    var rows = all.filter(function(b){ return (!area || b.ar.indexOf(area) >= 0) && (!q || (b.t + ' ' + b.st + ' ' + b.ar.join(' ')).toLowerCase().indexOf(q) >= 0); });
    list.innerHTML = rows.map(card).join('') || '<p class="bl-empty">' + (mode === 'live' ? 'No live bill matches.' : 'No concluded bill matches.') + '</p>';
    n.textContent = rows.length + ' of ' + all.length + (mode === 'live' ? ' live' : ' concluded');
    blCountdowns(list);
  }
  function seg(id, set){ var el = document.getElementById(id); if (!el) return; el.addEventListener('click', function(ev){ var b = ev.target.closest('button'); if (!b) return;
    [].forEach.call(el.querySelectorAll('button'), function(x){ x.classList.toggle('on', x === b); }); set(b.dataset.v); draw(); }); }
  seg('bl-cc', function(v){ cc = v; });
  seg('bl-mode', function(v){ mode = v; });
  document.getElementById('bl-q').addEventListener('input', function(){ q = this.value.toLowerCase(); draw(); });
  document.getElementById('bl-area').addEventListener('change', function(){ area = this.value; draw(); });
  draw();
})();
"""

BILL_JS = r"""
(function(){ blCountdowns(document); })();
"""

KIND = {"introduced": "Introduced", "stage": "Stage", "agenda": "On the agenda", "vote": "Vote", "end": "Concluded"}


def _amend_line(b):
    if not b["amends"]:
        return ""
    ag = sum(1 for ev in b["amends"] if _outcome(ev[2])[0] == "ag")
    neg = sum(1 for ev in b["amends"] if _outcome(ev[2])[0] == "neg")
    return "{0} amendment vote{1} recorded: {2} agreed, {3} rejected".format(
        len(b["amends"]), "" if len(b["amends"]) == 1 else "s", ag, neg)


def _link(href, text, ext=None):
    if not href:
        return e(text)
    ext = href.startswith("http") if ext is None else ext
    return '<a href="{0}"{1}>{2}{3}</a>'.format(e(href), ' target="_blank" rel="noopener"' if ext else "", e(text), " ↗" if ext else "")


def si_rows(conn, code, labels):
    """The SIs tab: the edition's instruments on our ground or watched, the
    latest recorded step first. [] where the store holds none."""
    from src import country_site, latam
    if conn is None:
        return []
    ccs = country_site.members(code)
    try:
        rows = conn.execute("SELECT cc, inst_id, title, kind, body, url, procedure, status, stage_date, deadline, deadline_kind, "
                            "areas, watch_keys FROM sec_leg WHERE cc IN ({0})".format(",".join("?" * len(ccs))), ccs).fetchall()
    except Exception:                                       # noqa: BLE001 - a store from before the table existed
        return []
    out = []
    for cc, inst, title, kind, body, url, procedure, status, stage_date, deadline, deadline_kind, areas, watch in rows:
        shown = latam.areas_of(areas)
        try:
            watched = bool(json.loads(watch or "[]"))
        except (TypeError, ValueError):
            watched = False
        if not (shown or watched):
            continue
        out.append({"cc": cc, "t": title or inst, "u": url or "", "k": " · ".join(x for x in (kind, body) if x),
                    "pr": procedure or "", "st": status or "", "sd": stage_date or "",
                    "dl": deadline or "", "dk": (deadline_kind or "").replace("_", " "), "ar": _areas(shown, labels)})
    out.sort(key=lambda r: (r["sd"], r["t"]), reverse=True)
    return out


def index_html(code, name, bills, built=None, sis=()):
    many = len({b["cc"] for b in bills} | {s["cc"] for s in sis}) > 1
    data = [{"cc": b["cc"], "s": b["slug"], "t": b["title"], "ar": b["areas"], "tr": _track_html(b), "st": b["stage"],
             "sd": bp._day(b["stage_date"]) if b["stage_date"] else "", "live": b["live"], "law": b["law"], "cn": b["end_note"],
             "d": [[d, t[:90]] for d, t in b["upcoming"]], "nt": b.get("none_text") or "", "am": _amend_line(b)} for b in bills]
    issues = sorted({a for b in bills for a in b["areas"]} | {a for r in sis for a in r["ar"]})
    from src import country_site
    ccs = sorted({(b["cc"], b["country"]) for b in bills} | {(r["cc"], country_site._cc_name(r["cc"])) for r in sis})
    live = sum(1 for b in bills if b["live"])
    body = (bp._header("Bills · {0}{1}".format(e(name), " · built " + e(built) if built else ""), "Bills we track") +
            '<div class="bl-bar">' +
            ('<div class="bl-seg" id="bl-cc"><button data-v="" class="on">All</button>' +
             "".join('<button data-v="{0}">{1}</button>'.format(e(c), e(n)) for c, n in ccs) + '</div>' if many else "") +
            '<div class="bl-seg" id="bl-mode"><button data-v="live" class="on">Live ({0})</button><button data-v="closed">Concluded ({1})</button>{2}</div>'.format(
                live, len(bills) - live, '<button data-v="sis">SIs ({0})</button>'.format(len(sis)) if sis else "") +
            '<select id="bl-area" aria-label="Issue"><option value="">All issues</option>' +
            "".join("<option>{0}</option>".format(e(a)) for a in issues) + '</select>'
            '<input id="bl-q" type="search" placeholder="Find a bill" aria-label="Find a bill">'
            '<span class="bl-s" id="bl-n"></span></div>'
            '<div id="bl-list" class="bl-list">' + ("" if bills else '<p class="bl-empty">No watched bill or bill on our ground in the store yet.</p>') + '</div>'
            '<p class="bl-foot">The watched bills and the bills on our ground in this edition\'s store, as the bill timelines hold them: '
            'the latest stage and every dated event the monitor collected (introduction, stages, agenda listings, recorded votes, the end). '
            'The track\'s four steps are the ones every chamber shares; "concluded" is the store\'s own end of the bill, and LAW marks one '
            'whose recorded stage says it became law. The countdown is the next agenda listing still to come. Amendment counts are the '
            'recorded votes on amendments; a chamber that does not vote amendments by roll call shows none. Titles and stages are in '
            'the legislature\'s own language.' + (
                ' SIs are the secondary legislation on our issues the monitor follows, with the procedure as the source '
                'describes it, the latest recorded step and any comment or scrutiny deadline.' if sis else '') + '</p>')
    return bp._page("Bills · " + name, body, "window.CB = " + json.dumps(
        {"bills": data, "sis": list(sis), "many": many, "base": "/{0}/".format(code)}, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + ";", INDEX_JS)


def _journey(b, today):
    items = []
    for d, kind, text, link in b["events"]:
        if kind == "vote" and is_amendment(text):
            continue                                        # in the amendments table below
        state = "future" if d and d > today else "done"
        head = KIND.get(kind, kind.title())
        line = e(text) if text and text != head else ""
        if link:
            line += (" · " if line else "") + _link(link, "vote" if kind == "vote" else "source")
        items.append('<li class="{0}"><h3>{1}<span>{2}</span></h3>{3}</li>'.format(
            state, e(head), e(bp._day(d)) if d else "date not recorded", '<div class="ln">{0}</div>'.format(line) if line else ""))
    for d, text in b["upcoming"]:
        if any(ev[0] == d and ev[1] == "agenda" for ev in b["events"]):
            continue
        items.append('<li class="future"><h3>Coming up<span>{0}</span></h3><div class="ln">{1}</div></li>'.format(e(bp._day(d)), e(text)))
    if not items:
        return '<p class="bl-empty">No dated event recorded for this bill yet: the stage above is the store\'s.</p>'
    return '<ol class="bl-jr">' + "".join(items) + "</ol>"


def _amendments(b):
    if not b["amends"]:
        return ('<section class="bl-amt" id="amendments"><h2>Amendments</h2><p class="bl-empty">No recorded vote on an amendment '
                'to this bill in the store.</p></section>')
    rows = []
    for d, _kind, text, link in b["amends"]:
        ok, label = _outcome(text)
        rows.append('<tr><td>{0}</td><td>{1}</td><td><span class="dec {2}">{3}</span></td><td>{4}</td></tr>'.format(
            e(bp._day(d)), e(text), ok, e(label), _link(link, "vote") if link else ""))
    return ('<section class="bl-amt" id="amendments"><h2>Amendments</h2><p class="bl-s">{0}. The text, tally and result are '
            'the chamber\'s as stored.</p><table class="bl-tbl"><thead><tr><th>Date</th><th>Amendment and tally</th><th>Result</th>'
            '<th></th></tr></thead><tbody>{1}</tbody></table></section>').format(e(_amend_line(b)), "".join(rows))


def bill_html(code, name, b, today):
    hero = ('<div class="bl-hero"><div class="bl-st">{0}{1}</div>{2}<div class="bl-segs" style="grid-template-columns:repeat(4,1fr)">{3}</div>'
            '<p class="bl-st" style="margin:.6rem 0 0">{4}</p></div>').format(
                e(b["country"]) + " · " if b["country"] else "", e(" · ".join(b["areas"])),
                _track_html(b).replace('class="trk-l"', 'class="trk-l" style="display:none"'), "".join("<span>{0}</span>".format(e(s)) for s in STEPS),
                e(b["stage"] or "Stage not recorded") + (" · " + e(bp._day(b["stage_date"])) if b["stage_date"] else "") +
                (" · " + e(b["end_note"]) if b["end_note"] else ""))
    glance = ('<div class="bl-panel"><h2>At a glance</h2><dl><dt>Status</dt><dd>{0}</dd><dt>Introduced</dt><dd>{1}</dd>'
              '<dt>Latest</dt><dd>{2}</dd><dt>Votes</dt><dd>{3}</dd><dt>Next</dt><dd>{4}</dd><dt>Source</dt><dd>{5}</dd></dl></div>').format(
        "Became law" if b["law"] else ("Concluded" if not b["live"] else "Live"),
        e(bp._day(b["introduced"])) if b["introduced"] else "not recorded",
        e(bp._day(b["last"])) if b["last"] else "not recorded",
        "{0} recorded ({1} on amendments)".format(len(b["votes"]), len(b["amends"])) if b["votes"] else "none recorded",
        '<span class="bl-cd" data-d="{0}" data-none="{1}"></span>'.format(e(json.dumps([[d, t[:60]] for d, t in b["upcoming"]])), e(b.get("none_text") or "Nothing scheduled")) if b["live"] else "concluded",
        _link(b["url"], "The legislature's page") if b["url"] else "not recorded")
    body = (bp._header("Bills · {0}".format(e(name)), b["title"]) +
            '<p class="bl-s" style="margin:-.4rem 0 .8rem"><a href="/{0}/bills.html">← All bills</a></p>'.format(e(code)) + hero +
            '<div class="bl-grid"><div><h2 style="font:900 1.15rem Roboto,sans-serif;margin:.2rem 0 .7rem">Its journey</h2>' +
            _journey(b, today) + '</div><div class="bl-side">' + glance + '</div></div>' + _amendments(b))
    return bp._page(b["title"], body, "", BILL_JS)


def clear(site_dir, code):
    base = os.path.join(site_dir, code)
    for p in glob.glob(os.path.join(base, "bills", "*.html")) + glob.glob(os.path.join(base, "bills.html")):
        os.remove(p)


def write(site_dir, code, name, per_country, labels, today, built=None, conn=None):
    """Write /<code>/bills.html and /<code>/bills/<slug>.html; returns the paths.
    Nothing is written when the edition has neither a bill in its timelines
    nor an instrument for the SIs tab."""
    from src import brand, home_page
    today = today if isinstance(today, str) else today.isoformat()
    clear(site_dir, code)
    bills = gather(per_country, labels, today)
    sis = si_rows(conn, code, labels)
    if not bills and not sis:
        return []
    base = os.path.join(site_dir, code)
    os.makedirs(os.path.join(base, "bills"), exist_ok=True)
    paths = []

    def put(rel, text):
        path = os.path.join(base, rel)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(home_page.wrap(brand.inject(text), "{0}/{1}".format(code, rel.replace(os.sep, "/"))))
        paths.append(path)
    for b in bills:
        put(os.path.join("bills", b["slug"] + ".html"), bill_html(code, name, b, today))
    put("bills.html", index_html(code, name, bills, built, sis))
    return paths
