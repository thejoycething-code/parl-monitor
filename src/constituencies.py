"""Constituencies (Christopher, 25 October 2026, options C1 and P1): an index of
every seat, marginal first, with a tab per parliament, and a page per
Westminster seat with its MP, the electoral picture and anyone else who
represents the same area.

    write(site_dir, conn) -> (index path, seat pages written)

Westminster seats come from the Members API tables (members, member_seat: the
2024 result, majority, electorate and turnout). Results before 2024 are not
collected yet; the seat page says so rather than guess. The Holyrood, Senedd
and Assembly tabs list their seats and members from sp_members, sd_members and
ni_members. An Assembly constituency has the same name and area as the
Westminster seat, so its MLAs are shown on that seat's page.
"""

from __future__ import annotations

import html
import json
import os
import re

e = lambda t: html.escape(str(t if t is not None else ""), quote=True)       # noqa: E731


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", (name or "").lower()).strip("-")


def westminster(conn):
    rows = []
    for mid, name, party, seat, majority, electorate, turnout, result, date in conn.execute(
            "SELECT m.id, m.name, m.party, m.seat, s.majority, s.electorate, s.turnout, s.result, s.election_date "
            "FROM members m LEFT JOIN member_seat s ON s.member_id = m.id WHERE m.current_mp = 1 AND m.seat IS NOT NULL ORDER BY m.seat"):
        rows.append({"seat": seat, "slug": slug(seat), "mid": str(mid), "mp": name, "party": party, "maj": majority,
                     "el": electorate, "to": turnout, "res": result or "", "date": (date or "")[:10]})
    return rows


def devolved(conn):
    out = {"holyrood": [], "senedd": [], "stormont": []}
    try:
        for pid, name, pref, party, seat in conn.execute(
                "SELECT person_id, name, preferred_name, party, constituency FROM sp_members WHERE is_current = 1"):
            full = (pref or name.split(", ", 1)[-1]) + " " + name.split(", ", 1)[0] if ", " in (name or "") else name
            out["holyrood"].append({"seat": seat or "", "name": full, "party": party, "href": "/politicians/msps/{0}.html".format(pid)})
    except Exception:                                       # noqa: BLE001
        pass
    try:
        for pid, name, party, post in conn.execute("SELECT person_id, name, party, post FROM sd_members WHERE end_date IS NULL"):
            out["senedd"].append({"seat": post or "", "name": name, "party": party, "href": "/politicians/ms/{0}.html".format(pid)})
    except Exception:                                       # noqa: BLE001
        pass
    try:
        for pid, name, party, seat in conn.execute("SELECT person_id, COALESCE(display_name, name), party, constituency FROM ni_members"):
            out["stormont"].append({"seat": seat or "", "name": name, "party": party, "href": "/politicians/mlas/{0}.html".format(pid)})
    except Exception:                                       # noqa: BLE001
        pass
    for k in out:
        out[k].sort(key=lambda r: (r["seat"], r["name"]))
    return out


def chips(site_dir):
    from src import politicians
    return politicians.fiveca_chips(site_dir)


CSS = """
.cs-bar { display:flex; flex-wrap:wrap; gap:.5rem; align-items:center; background:#fff; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; padding:.55rem .7rem; margin-bottom:1rem; }
.cs-bar input, .cs-bar select { font:500 .86rem Roboto, sans-serif; border:1.5px solid #D6E4FD; border-radius:999px; padding:.45rem .9rem; background:#fff; }
.cs-bar input { flex:1; min-width:16rem; }
.cs-seg { display:inline-flex; background:#EEF1F6; border-radius:999px; padding:3px; gap:2px; }
.cs-seg button { border:0; background:none; font:700 .8rem Roboto, sans-serif; color:#5F6670; padding:.42rem .75rem; border-radius:999px; cursor:pointer; }
.cs-seg button.on { background:#fff; color:#4285f4; box-shadow:0 1px 2px #0002; }
.cs-wrap { background:#fff; border-radius:16px; box-shadow:0 1px 3px #2B2F3314; overflow-x:auto; }
table.cs { border-collapse:collapse; width:100%; font-size:.88rem; min-width:42rem; }
.cs th { font:700 .66rem Roboto, sans-serif; letter-spacing:.08em; text-transform:uppercase; color:#8A9097; text-align:left; padding:.65rem .8rem; border-bottom:1px solid #E3E8F0; cursor:pointer; white-space:nowrap; }
.cs td { padding:.6rem .8rem; border-bottom:1px solid #EEF1F6; }
.cs td a { color:#20242a; font-weight:700; text-decoration:none; } .cs td a:hover { color:#2F6FE0; }
.cs td.n { font-variant-numeric:tabular-nums; } .cs .mg { color:#B80000; font-weight:700; }
.cs-chip { font:700 .72rem Roboto, sans-serif; padding:.2rem .45rem; border-radius:5px; background:#EEF1F6; color:#5F6670; }
.cs-chip.s2, .cs-chip.s1 { background:#E9F6EA; color:#2E7D32; } .cs-chip.sm1, .cs-chip.sm2 { background:#FCEBEA; color:#B23A35; }
.cs-note, .cs-foot { color:#8A9097; font-size:.8rem; }
.sp-two { display:grid; grid-template-columns:minmax(0,1.3fr) minmax(0,1fr); gap:1rem; align-items:start; }
.sp-panel { background:#fff; border-radius:16px; box-shadow:0 1px 3px #2B2F3314; padding:1rem 1.15rem; display:grid; gap:.5rem; }
.sp-panel h3 { margin:0; font:900 1.05rem Roboto, sans-serif; }
.sp-facts { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:.5rem; }
.sp-facts div { background:#F4F7FC; border-radius:10px; padding:.55rem .6rem; min-width:0; } .sp-facts b { display:block; font:900 1rem Roboto, sans-serif; overflow-wrap:anywhere; } .sp-facts span { font-size:.76rem; color:#5F6670; }
.sp-rep { display:grid; grid-template-columns:auto minmax(0,1fr); gap:.6rem; align-items:center; padding:.4rem 0; border-bottom:1px solid #EEF1F6; }
.sp-rep a { font-weight:700; color:#2F6FE0; text-decoration:none; } .sp-rep small { display:block; color:#8A9097; }
@media (max-width: 900px) { .sp-two { grid-template-columns:1fr; } .sp-facts { grid-template-columns:1fr 1fr; } }
"""

JS = r"""
(function(){
  var D = window.CS, cur = 'westminster', sort = 'maj', dir = 1, area = '';
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function norm(s){ return String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, ''); }
  var q = document.getElementById('cs-q'), body = document.getElementById('cs-body'), n = document.getElementById('cs-n');
  var PC = /^[A-Z]{1,2}\d[A-Z\d]?\s*\d[A-Z]{2}$/i, pcSeat = '';
  function chip(c){ if (!c) return ''; var k = {'++':'s2','+':'s1','0':'s0','-':'sm1','--':'sm2'}[c] || ''; return '<span class="cs-chip ' + k + '">' + esc(c) + '</span>'; }
  function draw(){
    var qq = norm(q.value);
    if (cur === 'westminster') {
      var rows = D.westminster.filter(function(r){ return pcSeat ? norm(r.seat) === norm(pcSeat) : (!qq || norm(r.seat + ' ' + r.mp + ' ' + r.party).indexOf(qq) >= 0); });
      rows.sort(function(a, b){ var x = a[sort], y = b[sort]; if (sort === 'to') { x = a.el ? a.to / a.el : 0; y = b.el ? b.to / b.el : 0; }
        return (x == null) - (y == null) || (x > y ? 1 : x < y ? -1 : 0) * dir; });
      body.innerHTML = '<table class="cs"><thead><tr><th data-s="seat">Seat</th><th data-s="mp">MP</th><th data-s="party">Party</th><th data-s="maj">Majority</th><th data-s="to">Turnout</th><th>' +
        (area ? esc(area) : 'Issue') + ' (5CA)</th></tr></thead><tbody>' + rows.map(function(r){
          return '<tr><td><a href="/constituencies/' + r.slug + '.html">' + esc(r.seat) + '</a></td><td><a href="/politicians/mps/' + r.mid + '.html">' + esc(r.mp) + '</a></td><td>' + esc(r.party) +
            '</td><td class="n' + (r.maj != null && r.maj < 1000 ? ' mg' : '') + '">' + (r.maj == null ? '' : r.maj.toLocaleString('en-GB')) + '</td><td class="n">' +
            (r.el ? Math.round(100 * r.to / r.el) + '%' : '') + '</td><td>' + chip(area ? (D.chips[r.mid] || {})[area] : '') + '</td></tr>'; }).join('') + '</tbody></table>';
      n.textContent = rows.length + ' seats';
      [].forEach.call(body.querySelectorAll('th[data-s]'), function(th){ th.onclick = function(){ dir = sort === th.dataset.s ? -dir : 1; sort = th.dataset.s; draw(); }; });
    } else {
      var list = D.devolved[cur].filter(function(r){ return !qq || norm(r.seat + ' ' + r.name + ' ' + r.party).indexOf(qq) >= 0; });
      body.innerHTML = '<table class="cs"><thead><tr><th>Seat or region</th><th>Member</th><th>Party</th></tr></thead><tbody>' + list.map(function(r){
        return '<tr><td>' + esc(r.seat) + '</td><td><a href="' + r.href + '">' + esc(r.name) + '</a></td><td>' + esc(r.party) + '</td></tr>'; }).join('') + '</tbody></table>';
      n.textContent = list.length + ' members';
    }
  }
  document.getElementById('cs-tabs').addEventListener('click', function(ev){ var b = ev.target.closest('button'); if (!b) return;
    [].forEach.call(this.querySelectorAll('button'), function(x){ x.classList.toggle('on', x === b); }); cur = b.dataset.v; pcSeat = ''; draw(); });
  document.getElementById('cs-area').onchange = function(){ area = this.value; draw(); };
  q.addEventListener('input', function(){ var v = q.value.trim(); pcSeat = '';
    if (PC.test(v)) { fetch('https://api.postcodes.io/postcodes/' + encodeURIComponent(v)).then(function(r){ return r.json(); }).then(function(j){
      var res = j && j.result; if (res) { pcSeat = res.parliamentary_constituency_2024 || res.parliamentary_constituency || ''; cur = 'westminster';
        [].forEach.call(document.querySelectorAll('#cs-tabs button'), function(x){ x.classList.toggle('on', x.dataset.v === 'westminster'); }); }
      draw(); }).catch(draw); return; }
    draw(); });
  draw();
})();
"""


def index_page(rows, dv, ch, areas):
    from src import brand
    data = {"westminster": rows, "devolved": dv, "chips": {mid: dict(c) for mid, c in ch.items()}}
    return ("<!doctype html><html lang=\"en-GB\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
            "<title>Constituencies · CitizenGO staff</title><link href=\"https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&display=swap\" rel=\"stylesheet\">"
            "<style>body{font-family:Roboto,-apple-system,'Segoe UI',sans-serif;color:#20242a;margin:0}/*__BRAND_CSS__*/" + CSS + "</style></head><body>" +
            brand.header("Constituencies", "Every seat, marginal first") +
            '<div class="cs-bar"><div class="cs-seg" id="cs-tabs"><button data-v="westminster" class="on">Westminster</button><button data-v="holyrood">Holyrood</button>'
            '<button data-v="senedd">Senedd</button><button data-v="stormont">Stormont</button></div>'
            '<input id="cs-q" type="search" placeholder="Seat, member or postcode" aria-label="Seat, member or postcode">'
            '<select id="cs-area" aria-label="Issue"><option value="">Issue column…</option>' + "".join('<option>{0}</option>'.format(e(a)) for a in areas) + '</select>'
            '<span class="cs-note" id="cs-n"></span></div><div class="cs-wrap" id="cs-body"></div>'
            '<p class="cs-foot">Westminster: the 2024 general election (and any by-election since), from the UK Parliament Members API; majorities under '
            '1,000 in red. Click a heading to sort. A postcode is looked up with postcodes.io (ONS data). Earlier results are not collected yet.</p>'
            "<script>window.CS = " + json.dumps(data, ensure_ascii=False).replace("</", "<\\/") + ";" + JS + "</script></body></html>")


def seat_page(r, mlas, ch):
    from src import brand
    turnout = "{0:.0%}".format(r["to"] / r["el"]) if r.get("el") else "—"
    facts = [("{0:,}".format(r["maj"]) if r.get("maj") is not None else "—", "majority"), ("{0:,}".format(r["el"]) if r.get("el") else "—", "electorate"),
             (turnout, "turnout"), (r["res"] or "—", "result, " + (r["date"][:4] or "2024"))]
    mp_chips = " ".join('<span class="cs-chip {0}">{1} {2}</span>'.format(
        {"++": "s2", "+": "s1", "-": "sm1", "--": "sm2"}.get(c, ""), e(c), e(a)) for a, c in (ch.get(r["mid"]) or [])[:5])
    others = "".join('<div class="sp-rep"><span></span><span><a href="{0}">{1}</a><small>MLA · {2}</small></span></div>'.format(
        e(m["href"]), e(m["name"]), e(m["party"])) for m in mlas)
    body = (brand.header("Constituency", e(r["seat"])) +
            '<div class="sp-two"><div class="sp-panel"><h3>Who represents it</h3>'
            '<div class="sp-rep"><span></span><span><a href="/politicians/mps/{0}.html">{1}</a><small>MP · {2}</small></span></div>{3}'
            '<div>{4}</div></div>'
            '<div class="sp-panel"><h3>The seat</h3><div class="sp-facts">{5}</div><p class="cs-note">Results before 2024 are not collected yet.</p></div></div>'
            '<p class="cs-foot"><a href="/constituencies.html">← All constituencies</a></p>').format(
        e(r["mid"]), e(r["mp"]), e(r["party"]), others and '<h4 class="cs-note" style="margin:.6rem 0 0">Also represented in the NI Assembly by</h4>' + others,
        mp_chips, "".join('<div><b>{0}</b><span>{1}</span></div>'.format(e(v), e(k)) for v, k in facts))
    return ("<!doctype html><html lang=\"en-GB\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
            "<title>" + e(r["seat"]) + " · Constituencies</title><link href=\"https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&display=swap\" rel=\"stylesheet\">"
            "<style>body{font-family:Roboto,-apple-system,'Segoe UI',sans-serif;color:#20242a;margin:0}/*__BRAND_CSS__*/" + CSS + "</style></head><body>" + body + "</body></html>")


def write(site_dir, conn):
    from src import brand, home_page, intel
    rows, dv = westminster(conn), devolved(conn)
    ch = chips(site_dir)
    areas = [a for a in intel.area_names(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config", "taxonomy.yaml")).values()
             if a != "Migration"]
    path = os.path.join(site_dir, "constituencies.html")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(brand.inject(index_page(rows, dv, ch, areas)), "constituencies.html"))
    out_dir = os.path.join(site_dir, "constituencies")
    os.makedirs(out_dir, exist_ok=True)
    mlas_by = {}
    for m in dv["stormont"]:
        mlas_by.setdefault(slug(m["seat"]), []).append(m)
    for r in rows:
        rel = "constituencies/{0}.html".format(r["slug"])
        with open(os.path.join(site_dir, rel), "w", encoding="utf-8") as handle:
            handle.write(home_page.wrap(brand.inject(seat_page(r, mlas_by.get(r["slug"], []), ch)), rel))
    return path, len(rows)
