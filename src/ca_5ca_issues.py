"""Canada's 5CA "By issue" page: the UK's /5ca.html, for every Canadian chamber.

Christopher, 22 October 2026: "The Canadian 5CA issue tables on the staff
site must look and work exactly like the UK's 5CA pages", with the people
"sortable/filterable by chamber: House of Commons, Senate, and the
provincial and territorial legislatures (each province selectable)", and by
name, party, province or riding, and placement; federal and provincial
sheets "on one page with that filter if the UK pattern allows; keep each
chamber's sheets intact".

Until then Canada's "By issue" view was the older working-sheets page
(tools/make_5ca_web.PAGE, drawn per chamber by src/country_pages.py: a
results board, a hemicycle and a sheet table), while the UK's By issue view
for MPs is templates/fca_page.html (tools/make_5ca_tracker.py): the issue
pills, the five columns of people with their photos and party chips, the
target list, the every-issue-at-once grid. The UK pattern allows one page
for every chamber, because its "Who" row already re-scopes every count on
the page; here the Who row is the CHAMBER (House of Commons, Senate,
Everyone, and a selector with each legislature the provincial sheets cover).

WHAT THIS WRITES: partner_site/ca/5ca.html, drawn from the UK template
itself. The few UK strings that do not travel are swapped (SWAPS), each
checked against the template, so a change to the UK page fails loudly
rather than drawing a Canadian page with UK words (tests/test_ca_5ca_issues.py).
The per-chamber sheets, matrix and Chamber pages (/ca/5ca-sheets-commons.html
and the rest) stay as they were; this page links them ("Working sheets",
"Export CSV") and the 5CA toolbar's By issue tab now opens this page.

WHERE THE PLACEMENTS COME FROM: the published sheets, nothing re-scored.
  House of Commons, Senate   data/5ca/ca-5ca-<commons|senate>-<area>.csv (tools/ca_5ca.py)
  provincial legislatures    data/5ca/prov-5ca-<prov>-<area>.csv (tools/prov_5ca.py)
Sitting members only (a [FORMER] row, the totals and the voice-vote footer
are left out), as the UK counts sitting MPs only. A member is one person
whatever row tags a sheet adds ([AUTOMATIC], [SPEECH READING]: _identity),
so the chamber selector's count is the header's "of N sitting" (22 October
2026: Quebec's selector had said 140 against 125). A sheet's Confidence
column is read as the UK's three grades: strong (a recorded vote on a
signed reading), moderate (a reviewer's own judgment) and thin (an
automatic verdict from our settled positions, not signed off).

NOT COLLECTED (and so not in the selector), from docs/canada-provinces-scope.md:
Prince Edward Island (the Legislative Assembly's site answers with a CAPTCHA;
we never get round one), and the Northwest Territories and Nunavut
(consensus legislatures with no parties: skipped by Christopher's decision).
The page says so. Yukon is collected from 9 November 2026 (its Assembly
allowlisted the Mac Mini).

OFFICIAL WORDING (22 October 2026). Each legislature by its own name and
its members by their own title (MP, senator, MLA, MPP in Ontario, MNA in
Quebec, MHA in Newfoundland and Labrador); each party by its registered
name, the Senate's groups by theirs (PARTY_NAMES); the seat by the word the
legislature uses on its own member listings (the last field of FEDERAL and
LEGISLATURES: the House of Commons says constituency, Ontario riding, Quebec
electoral division, New Brunswick and Nova Scotia electoral district, and so on). The sheets keep the short labels the sources
print; only the page translates them.

PHOTOS AND LINKS. A senator's photo is the portrait src/portraits.py
collected from sencanada.ca (data/portraits/ca.json), and only when the
thumbnail is on the site; any other member's comes from the photos src/member_photos.py packs at
/member-photos/ca.json (fetched by the page, by member key), once the Mini has
collected them. Until then an MP shows initials, as the UK row does when its
image fails (src/member_photos.py reads the MPs' portraits from the House's site). A federal member's name opens their card on /ca-votes.html
(by name: "#m=<name>", which templates/country-votes.html resolves); a
provincial member's opens their profile on the staff site
(/ca/members/<prov>/, tools/prov_profiles.py) where one is written, else
their page on the legislature's own site where the store holds it
(prov_members.page_url). Nothing is hotlinked.

Read-only on the store and the repo; fetches nothing, posts nothing.
"""

from __future__ import annotations

import csv
import glob
import html
import json
import os
import re
import sqlite3

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIVECA_DIR = os.path.join(ROOT, "data", "5ca")
TEMPLATE = os.path.join(ROOT, "templates", "fca_page.html")
PORTRAITS = os.path.join(ROOT, "data", "portraits", "ca.json")
PAGE = "5ca.html"
COLS = ("++", "+", "0", "-", "--")
HIDDEN = (11,)

# The chambers, in the order the page lists them: (key, name, who, title, seat word).
# key "commons"/"senate" are the federal sheets' own; a province is its code.
FEDERAL = (
    ("commons", "House of Commons", "MPs", "Member of Parliament (MP)", "constituency"),
    ("senate", "Senate of Canada", "senators", "Senator", "province"),
)
# The provincial legislatures, by their own English names and their members' titles.
LEGISLATURES = {
    "ab": ("Legislative Assembly of Alberta", "MLAs", "Member of the Legislative Assembly (MLA)", "constituency"),
    "bc": ("Legislative Assembly of British Columbia", "MLAs", "Member of the Legislative Assembly (MLA)",
           "constituency"),
    "mb": ("Legislative Assembly of Manitoba", "MLAs", "Member of the Legislative Assembly (MLA)", "constituency"),
    "nb": ("Legislative Assembly of New Brunswick", "MLAs", "Member of the Legislative Assembly (MLA)",
           "electoral district"),
    "nl": ("House of Assembly of Newfoundland and Labrador", "MHAs", "Member of the House of Assembly (MHA)",
           "district"),
    "ns": ("Nova Scotia House of Assembly", "MLAs", "Member of the Legislative Assembly (MLA)",
           "electoral district"),
    "on": ("Legislative Assembly of Ontario", "MPPs", "Member of Provincial Parliament (MPP)", "riding"),
    "qc": ("Assemblée nationale du Québec", "MNAs", "Member of the National Assembly (MNA)", "electoral division"),
    "sk": ("Legislative Assembly of Saskatchewan", "MLAs", "Member of the Legislative Assembly (MLA)",
           "constituency"),
    "yt": ("Yukon Legislative Assembly", "MLAs", "Member of the Legislative Assembly (MLA)",
           "electoral district"),
    "nt": ("Legislative Assembly of the Northwest Territories", "MLAs", "Member of the Legislative Assembly (MLA)",
           "electoral district"),
    "nu": ("Legislative Assembly of Nunavut", "MLAs", "Member of the Legislative Assembly (MLA)", "constituency"),
    "pe": ("Legislative Assembly of Prince Edward Island", "MLAs", "Member of the Legislative Assembly (MLA)",
           "electoral district"),
}
PROVINCE = {"ab": "Alberta", "bc": "British Columbia", "mb": "Manitoba", "nb": "New Brunswick",
            "nl": "Newfoundland and Labrador", "ns": "Nova Scotia", "on": "Ontario", "qc": "Quebec",
            "sk": "Saskatchewan", "yt": "Yukon", "nt": "Northwest Territories",
            "nu": "Nunavut", "pe": "Prince Edward Island"}
NOT_COLLECTED = (
    ("most recorded divisions of the Legislative Assembly of Prince Edward Island",
     "its document lists answer a CAPTCHA, which we never get round; we read the Hansard days we can find"),
)

# The party labels the sheets print -> (registered name, short tag, colour).
# Federal parties as registered with Elections Canada; the Senate's
# recognised groups as the Senate names them; provincial parties as each
# province's elections agency registers them.
PARTY_NAMES = {
    "commons": {
        "Conservative": ("Conservative Party of Canada", "CPC", "#1A4782"),
        "Liberal": ("Liberal Party of Canada", "LPC", "#D71920"),
        "NDP": ("New Democratic Party", "NDP", "#F37021"),
        "Bloc Québécois": ("Bloc Québécois", "BQ", "#33B2CC"),
        "Green Party": ("Green Party of Canada", "GPC", "#3D9B35"),
        "Independent": ("Independent", "Ind", "#DCDCDC"),
    },
    "senate": {
        "ISG": ("Independent Senators Group", "ISG", "#6C5B9E"),
        "CSG": ("Canadian Senators Group", "CSG", "#B5651D"),
        "PSG": ("Progressive Senate Group", "PSG", "#C2185B"),
        "C": ("Conservative Party of Canada", "CPC", "#1A4782"),
        "GRO": ("Government Representative Office", "GRO", "#5B6770"),
        "Non-affiliated": ("Non-affiliated", "Non-aff", "#B9BEC4"),
    },
    "ab": {
        "UC": ("United Conservative Party", "UCP", "#1A3E7D"),
        "NDP": ("Alberta New Democratic Party", "NDP", "#F37021"),
        # The Assembly lists Pete Guthrie's caucus as "PTP". Elections Alberta's
        # register (political-participants/parties, read 22 October 2026): the
        # Alberta Party renamed itself "Progressive Tory Party of Alberta",
        # effective 18 December 2025, abbreviation TORY, leader Peter Guthrie.
        "PTP": ("Progressive Tory Party of Alberta", "TORY", "#2B5BA8"),
        "Ind": ("Independent", "Ind", "#DCDCDC"),
    },
    "bc": {
        "British Columbia New Democratic Party": ("BC NDP", "NDP", "#F37021"),
        "Conservative Party of British Columbia": ("Conservative Party of British Columbia", "BC Con", "#1A4782"),
        "British Columbia United": ("BC United", "BCU", "#E4002B"),
        "British Columbia Liberal Party": ("BC United", "BCU", "#E4002B"),
        "British Columbia Green Party": ("Green Party of British Columbia", "Green", "#3D9B35"),
        "Independent": ("Independent", "Ind", "#DCDCDC"),
    },
    "mb": {
        "NDP": ("New Democratic Party of Manitoba", "NDP", "#F37021"),
        "PC": ("Progressive Conservative Party of Manitoba", "PC", "#1A4782"),
        "Lib.": ("Manitoba Liberal Party", "Lib", "#D71920"),
        "Ind.": ("Independent", "Ind", "#DCDCDC"),
    },
    "nb": {
        "Liberal Party": ("New Brunswick Liberal Association", "Lib", "#D71920"),
        "Progressive Conservative Party": ("Progressive Conservative Party of New Brunswick", "PC", "#1A4782"),
        "Green Party": ("Green Party of New Brunswick", "Green", "#3D9B35"),
    },
    "nl": {
        "Liberal": ("Liberal Party of Newfoundland and Labrador", "Lib", "#D71920"),
        "Progressive Conservative": ("Progressive Conservative Party of Newfoundland and Labrador", "PC", "#1A4782"),
        "New Democrat": ("New Democratic Party of Newfoundland and Labrador", "NDP", "#F37021"),
        "Independent/Non-Affiliated": ("Independent", "Ind", "#DCDCDC"),
    },
    "ns": {
        "Progressive Conservative": ("Progressive Conservative Association of Nova Scotia", "PC", "#1A4782"),
        "Liberal": ("Nova Scotia Liberal Party", "Lib", "#D71920"),
        "New Democratic": ("Nova Scotia New Democratic Party", "NDP", "#F37021"),
        "Independent": ("Independent", "Ind", "#DCDCDC"),
    },
    "on": {
        "PC": ("Progressive Conservative Party of Ontario", "PC", "#1A4782"),
        "NDP": ("Ontario New Democratic Party", "NDP", "#F37021"),
        "LIB": ("Ontario Liberal Party", "Lib", "#D71920"),
        "GRN": ("Green Party of Ontario", "Green", "#3D9B35"),
        "IND": ("Independent", "Ind", "#DCDCDC"),
    },
    "qc": {
        "CAQ": ("Coalition avenir Québec", "CAQ", "#00B4E6"),
        "PLQ": ("Parti libéral du Québec", "PLQ", "#D71920"),
        "PQ": ("Parti Québécois", "PQ", "#004C9D"),
        "QS": ("Québec solidaire", "QS", "#FF5505"),
        "PCQ": ("Parti conservateur du Québec", "PCQ", "#1A4782"),
    },
    "sk": {
        "SP": ("Saskatchewan Party", "SP", "#2E7D32"),
        "NDP": ("Saskatchewan New Democratic Party", "NDP", "#F37021"),
        "Ind": ("Independent", "Ind", "#DCDCDC"),
    },
    "yt": {
        "Yukon Party": ("Yukon Party", "YP", "#1A4782"),
        "New Democratic Party": ("Yukon New Democratic Party", "NDP", "#F37021"),
        "Yukon Liberal Party": ("Yukon Liberal Party", "Lib", "#D71920"),
        "Independent": ("Independent", "Ind", "#DCDCDC"),
    },
    # A consensus legislature: every member sits without a party.
    "nt": {
        None: ("No party (consensus government)", "NP", "#5B6770"),
    },
    "nu": {
        None: ("No party (consensus government)", "NP", "#5B6770"),
    },
}

FOOT = (
    "Generated {stamp} from the published 5CA sheets: the House of Commons and the Senate of Canada "
    "(<code>data/5ca/ca-5ca-*.csv</code>, tools/ca_5ca.py) and the provincial legislatures "
    "(<code>data/5ca/prov-5ca-*.csv</code>, tools/prov_5ca.py). A member is placed only by a recorded "
    "division whose reading a named person has signed off, or, marked thin, by an automatic verdict; "
    "a speech never places anyone. Sitting members only. Not collected: {gaps}.")

# The UK template's strings that do not travel, and what Canada's page says.
# Every old string must be in the UK template (_swap raises otherwise).
SWAPS = (
    ("<title>5CA · Parliamentary Monitor</title>", "<title>5CA · Canada · Parliamentary Monitor</title>"),
    ("Five Column Analysis · House of Commons · By issue · week of __WEEK__",
     "Five Column Analysis · <span id=\"chName\"></span> · By issue · sheets of __WEEK__"),
    ('placeholder="Find a member in the five columns: name, constituency or party"',
     'placeholder="Find a member in the five columns: name, riding, province or party"'),
    ('<p class="fnote" style="padding:0 20px 16px">Click an issue to open it. <a href="/5ca-sheets.html">Working sheets ↗</a>'
     ' · <a href="/5ca-matrix.html">Cross-issue matrix ↗</a> · <a href="/5ca-peers.html">Peers ↗</a></p>',
     '<p class="fnote" style="padding:0 20px 16px" id="mxlinks">Click an issue to open it.</p>'),
    ('const MAIN = ["Labour","Conservative","Liberal Democrat","Reform UK"];', "let MAIN = [];\n/*__CA_JS__*/"),
    ('open = {}, group = "cabinet";', 'open = {}, group = "all";'),
    ("const POST = DATA.posts || {}, SORT = DATA.sort || {};",
     "const POST = DATA.posts || {}, SORT = DATA.sort || {};\nuseChamber(chamber);"),
    ('(m[1] + " " + m[2] + " " + m[3]).toLowerCase()', '(m[1] + " " + m[2] + " " + m[3] + " " + m[5]).toLowerCase()'),
    ("const order = (a, b) => (group === \"cabinet\" || group === \"shadow\")",
     "const order = (a, b) => SORTBY !== \"name\" ? caOrder(a, b) : (group === \"cabinet\" || group === \"shadow\")"),
    ("function mrow(m){", "function mrowUK(m){"),
    ('group === "all" ? pn + " MPs"', 'group === "all" ? pn + " " + GROUPS[0][2]'),
    ("document.getElementById(\"groups\").innerHTML = '<span class=\"lbl\">Who</span>' + GROUPS.map(",
     "document.getElementById(\"groups\").innerHTML = caGroups() || '<span class=\"lbl\">Who</span>' + GROUPS.map("),
    ("of ${a.total} sitting MPs carry evidence", "of ${a.total} sitting ${esc(GROUPS[0][2])} carry evidence"),
    (' <a class="chip" href="/5ca-sheets.html">Export CSV</a>', '${caExport()}${caSort()}'),
    ("${a.set_aside} of them set aside as not persuadable (abstentionist, non-voting or devolved-seat members). "
     "The rest are the target list below.",
     "${a.set_aside ? a.set_aside + \" of them set aside as not persuadable. The rest are the target list below.\""
     " : \"Nobody is set aside: every one of them is on the target list below.\"}"),
    ("MPs in all</small>", "${esc(GROUPS[0][2])} in all</small>"),
    ("placements are strong (a free vote or a vote corroborated by the record), ${cf.moderate || 0} moderate "
     "and ${cf.thin || 0} thin. A thin placement rests on one or two items: check it first.",
     "placements are strong (a recorded division on a reading a named person has signed off), "
     "${cf.moderate || 0} moderate (a reviewer's own judgment) and ${cf.thin || 0} thin (an automatic "
     "verdict from our settled positions, not signed off): check a thin one first."),
)

# What the page adds to the UK script (at /*__CA_JS__*/, before anything renders).
CA_JS = r"""
// Canada (src/ca_5ca_issues.py): the chamber is the Who row.
const CH = DATA.chambers, CHI = {}; CH.forEach((c, i) => CHI[c.key] = i);
// Each member is sent once (DATA.people) and each placement as [id, evidence,
// confidence]: rebuilt here into the UK page's row [id, name, party, seat,
// confidence, province, photo, link, evidence, column, post].
CH.forEach(c => c.areas.forEach(a => {
  Object.keys(a.columns).forEach(k => a.columns[k] = a.columns[k].map(([id, ev, conf]) => {
    const p = DATA.people[id]; return [id, p[0], p[1], p[2], conf, p[3], p[4], p[5], ev, k, p[6]]; }));
  a.targets = a.columns["0"].slice();
}));
// Photos collected by src/member_photos.py, packed at /member-photos/ca.json by
// the deploy, fill any member with no portrait (by member key), then redraw.
fetch("/member-photos/ca.json").then(r => r.ok ? r.json() : null).then(pack => {
  const ph = (pack && pack.photos) || {};
  let n = 0;
  CH.forEach(c => c.areas.forEach(a => Object.values(a.columns).forEach(list => list.forEach(m => {
    const key = DATA.people[m[0]][7];
    if (!m[6] && key && ph[key]) { m[6] = ph[key]; n++; }
  }))));
  if (n) render();
}).catch(() => {});
Object.assign(PARTY, DATA.party || {});
let chamber = (new URLSearchParams(location.search)).get("chamber");
if (!(chamber in CHI)) chamber = CH[0].key;
let SORTBY = "name";
const SORTS = [["name", "Name"], ["party", "Party"], ["seat", "Province / riding"], ["place", "Placement"]];
const RANKC = {"++": 0, "+": 1, "0": 2, "-": 3, "--": 4};
function useChamber(key){
  const c = CH[CHI[key]]; chamber = key;
  const slug = DATA.areas && DATA.areas[cur] ? DATA.areas[cur].slug : null;
  DATA.areas = c.areas; MAIN = c.main; GROUPS[0][2] = c.who;
  const at = slug ? c.areas.findIndex(a => a.slug === slug) : -1;
  cur = at >= 0 ? at : 0;
}
const caOrder = (a, b) => {
  const s = k => String(k || "");
  if (SORTBY === "party") return s(a[2]).localeCompare(s(b[2])) || s(SORT[a[0]]).localeCompare(s(SORT[b[0]]));
  if (SORTBY === "seat") return s(a[5]).localeCompare(s(b[5])) || s(a[3]).localeCompare(s(b[3])) || s(SORT[a[0]]).localeCompare(s(SORT[b[0]]));
  return (RANKC[a[9]] - RANKC[b[9]]) || (b[8] - a[8]) || s(SORT[a[0]]).localeCompare(s(SORT[b[0]]));
};
const initials = n => String(n || "").split(/[\s,]+/).filter(Boolean).slice(0, 2).map(w => w[0].toUpperCase()).join("");
function mrow(m){
  const [id, name, p, seat, conf, prov, photo, link] = m;
  const pic = photo ? `<img loading="lazy" src="${esc(photo)}" alt="">`
    : `<span class="ini" aria-hidden="true">${esc(initials(name))}</span>`;
  const nm = link ? `<a href="${esc(link)}"${/^https?:/.test(link) ? ' target="_blank" rel="noopener"' : ""}>${esc(name)}</a>` : esc(name);
  const where = [seat, prov && prov !== seat ? prov : ""].filter(Boolean).join(", ");
  return `<div class="mrow">${pic}<span><b>${nm}</b><small>${ptag(p)}${esc(where)}${conf === "thin" ? ' <span class="thin">thin</span>' : ""}</small>${m[10] ? `<span class="post">${esc(m[10])}</span>` : ""}</span></div>`;
}
function caGroups(){
  const c = CH[CHI[chamber]];
  document.getElementById("chName").textContent = c.name;
  document.getElementById("q").placeholder = "Find a member in the five columns: name, " + (c.seat_word === "province" ? "" : c.seat_word + ", ") + "province or party";
  const links = [c.sheets ? `<a href="${esc(c.sheets)}">Working sheets ↗</a>` : "", c.matrix ? `<a href="${esc(c.matrix)}">Cross-issue matrix ↗</a>` : "",
                 c.chamber_page ? `<a href="${esc(c.chamber_page)}">Chamber ↗</a>` : ""].filter(Boolean);
  document.getElementById("mxlinks").innerHTML = "Click an issue to open it." + (links.length ? " " + links.join(" · ") : "");
  const btn = x => `<button class="gbtn ${x.key === chamber ? "on" : ""}" data-ch="${esc(x.key)}">${esc(x.label)}<em>${x.members}</em></button>`;
  const prov = CH.filter(x => x.prov);
  return '<span class="lbl">Chamber</span>' + CH.filter(x => !x.prov).map(btn).join("") +
    (prov.length ? `<select class="gbtn${prov.some(x => x.key === chamber) ? " on" : ""}" id="provsel" aria-label="Provincial legislature">` +
      `<option value="">Provincial legislatures (${prov.length})</option>` +
      prov.map(x => `<option value="${esc(x.key)}"${x.key === chamber ? " selected" : ""}>${esc(x.name)} · ${x.members}</option>`).join("") + "</select>" : "");
}
function caExport(){
  const c = CH[CHI[chamber]];
  return c.sheets ? ` <a class="chip" href="${esc(c.sheets)}">Export CSV</a>` : "";
}
function caSort(){
  return ' <span class="lbl" style="margin-left:10px">Sort</span>' + SORTS.map(([k, label]) =>
    `<button class="chip ${k === SORTBY ? "on" : ""}" data-sort="${k}">${label}</button>`).join("");
}
document.addEventListener("click", e => {
  const b = e.target.closest("[data-ch]");
  if (b) { useChamber(b.dataset.ch); party = ""; open = {}; caState(); render(); return; }
  const s = e.target.closest("[data-sort]");
  if (s) { SORTBY = s.dataset.sort; render(); }
});
document.addEventListener("change", e => {
  if (e.target.id === "provsel" && e.target.value) { useChamber(e.target.value); party = ""; open = {}; caState(); render(); }
});
function caState(){
  const u = new URL(location.href); u.searchParams.set("chamber", chamber);
  if (DATA.areas[cur]) u.hash = DATA.areas[cur].slug;
  history.replaceState(null, "", u.pathname + u.search + u.hash);
}
"""
CA_CSS = (".mrow .ini{width:32px;height:32px;border-radius:50%;flex:none;display:inline-flex;align-items:center;"
          "justify-content:center;font-weight:700;font-size:12px;color:#4285f4;background:#EAF1FE}"
          "select.gbtn{appearance:auto;max-width:100%}")


def _swap(page):
    for old, new in SWAPS:
        if old not in page:
            raise ValueError("5CA template changed: {0!r} not in templates/fca_page.html".format(old))
        page = page.replace(old, new)
    return page


def fold(name):
    from src import member_cards
    return member_cards.fold(name)


def _grade(confidence):
    c = (confidence or "").strip().lower()
    if c.startswith("strong"):
        return "strong"
    if c.startswith(("weak", "thin")):
        return "thin"
    if c.startswith(("human", "moderate")):
        return "moderate"
    return ""


def _display(who, chamber):
    """(display name, sort name, party label, seat) from a sheet's Decision-Maker."""
    who = re.sub(r"\s*\[[A-Z]+\]$", "", " ".join(who.split()))
    m = re.match(r"^(.*?)\s*\(([^()]*)\)\s*(?:-\s*(.+))?$", who)
    name, party, seat = (m.group(1), m.group(2), m.group(3) or "") if m else (who, "", "")
    name = re.sub(r"\s*\([^)]*\)$", "", name).strip()   # 'Derek Fildebrandt (Derek)' -> the name
    if "," in name:                                     # the Senate prints 'Simons, Paula'
        sur, given = [x.strip() for x in name.split(",", 1)]
        return "{0} {1}".format(given, sur).strip(), "{0} {1}".format(sur, given).lower(), party, seat
    words = name.split()
    return name, (" ".join(words[-1:] + words[:-1])).lower(), party, seat


def _identity(who):
    """The member a Decision-Maker cell names, whatever row tags it carries.

    A sheet tags a row, not a person: tools/prov_5ca.py and tools/ca_5ca.py add
    " [AUTOMATIC]" (or " [SPEECH READING]") on the issues where the placement
    is an automatic verdict, so the same MNA reads "Ruba Ghazal (QS) - Mercier"
    on nine Quebec sheets and "Ruba Ghazal (QS) - Mercier [AUTOMATIC]" on two.
    Counting the raw cell made 15 Quebec MNAs two people each: the chamber
    selector said 140 while every Quebec sheet's header said 125 sitting
    (22 October 2026). The trailing tags are dropped here, so one member is
    one person on the page and in every count."""
    return re.sub(r"(?:\s*\[[A-Z][A-Z ]*\])+$", "", who).strip()


def read_sheet(path, chamber):
    """The sitting members a sheet places: [{name, sort, party, seat, province, col, evidence, conf}]."""
    csv.field_size_limit(1 << 24)
    rows = []
    with open(path, encoding="utf-8", newline="") as handle:
        for r in csv.DictReader(handle):
            who = " ".join((r.get("Decision-Maker") or "").split())
            if (not who or who.startswith(("Totals", "Readings for", "Passed on voice", "Automatic"))
                    or "[FORMER]" in who):
                continue
            col = next((c for c in COLS if (r.get(c) or "").strip() == "1"), None)
            if col is None:
                continue
            name, sort, party, seat = _display(who, chamber)
            try:
                evidence = int(r.get("Evidence items") or 0)
            except ValueError:
                evidence = 0
            label = (r.get("Party") or party or "").strip()
            province = (r.get("Province") or "").strip() or PROVINCE.get(chamber, "")
            riding = (r.get("Riding") or "").strip() or seat
            if chamber == "senate":
                riding = ""                          # a senator sits for a province, not a riding
            rows.append({"who": who, "id": _identity(who), "name": name, "sort": sort, "party": label, "seat": riding,
                         "province": province, "col": col, "evidence": evidence,
                         "conf": _grade(r.get("Confidence")), "derived": "[DERIVED]" in who})
    return rows


def sheets(labels, directory=None):
    """{chamber key: {area: [rows]}} from every Canadian sheet on disk."""
    from src import country_pages
    directory = directory or FIVECA_DIR
    by_slug = country_pages.area_by_slug(labels)
    out = {}
    patterns = [("ca-5ca-{0}-".format(k), k) for k, *_rest in FEDERAL]
    patterns += [("prov-5ca-{0}-".format(k), k) for k in LEGISLATURES]
    for prefix, key in patterns:
        for path in sorted(glob.glob(os.path.join(directory, prefix + "*.csv"))):
            slug = os.path.basename(path)[len(prefix):-4]
            if re.search(r"\d{4}-\d{2}-\d{2}$", slug):
                continue
            area = by_slug.get(slug)
            if area is None or area in HIDDEN:
                continue
            rows = read_sheet(path, key)
            if rows:
                out.setdefault(key, {})[area] = rows
    return out


def _photos(conn, site_dir, portraits_path=None):
    """{folded senator name: site path} for the senators whose thumbnail is on the site."""
    if conn is None:
        return {}
    try:
        with open(portraits_path or PORTRAITS, encoding="utf-8") as handle:
            manifest = json.load(handle).get("members") or {}
        names = conn.execute("SELECT person_id, name FROM ca_senators").fetchall()
    except (OSError, ValueError, sqlite3.Error):
        return {}
    out = {}
    for pid, name in names:
        row = manifest.get(str(pid)) or {}
        rel = "portraits/ca/{0}".format(row.get("file")) if row.get("file") else None
        if rel and os.path.exists(os.path.join(site_dir, rel)):
            out[fold(name)] = "/" + rel
    return out


def _keys(conn):
    """{(chamber, folded name): member key} for the federal members: the House's
    PersonId, 'senator-<id>' (the keys src/member_photos.py packs photos by)."""
    if conn is None:
        return {}
    out = {}
    for chamber, sql in (("commons", "SELECT person_id, name FROM ca_members"),
                         ("senate", "SELECT person_id, name FROM ca_senators")):
        try:
            for pid, name in conn.execute(sql):
                out.setdefault((chamber, fold(name)), str(pid))
        except sqlite3.Error:
            pass
    return out


def _prov_pages(conn, profiles_dir=None):
    """{(prov, folded name): where the name links}: the member's profile on
    the staff site (tools/prov_profiles.py, /ca/members/<prov>/, since 10
    November 2026) where one is written, else their page on the
    legislature's site, for sitting members."""
    out = {}
    if conn is not None:
        try:
            rows = conn.execute("SELECT prov, name, page_url FROM prov_members WHERE sitting = 1 "
                                "AND page_url LIKE 'http%'").fetchall()
        except sqlite3.Error:
            rows = []
        out = {(p, fold(n)): u for p, n, u in rows}
    root = os.path.join(profiles_dir or os.path.join(ROOT, "profiles"), "ca-prov")
    for path in glob.glob(os.path.join(root, "*", "*.md")):
        prov, base = os.path.basename(os.path.dirname(path)), os.path.basename(path)
        if base == "index.md":
            continue
        with open(path, encoding="utf-8") as handle:
            first = handle.readline()
        if first.startswith("# "):
            name = first[2:].strip().replace("\\_", "_")
            out[(prov, fold(name))] = "/ca/members/{0}/{1}.html".format(prov, base[:-3])
    return out


def _counted(rows):
    counts = {c: 0 for c in COLS}
    for r in rows:
        counts[r["col"]] += 1
    return counts


def build_data(labels, conn=None, site_dir=None, directory=None, week=None, portraits_path=None):
    """The page's DATA: {"chambers": [...], "areas": the first chamber's, "party", "sort", "week"},
    or None when no Canadian sheet places anyone."""
    from src import country_pages
    found = sheets(labels, directory)
    if not found:
        return None
    site_dir = site_dir or os.path.join(ROOT, "partner_site")
    photos = _photos(conn, site_dir, portraits_path)
    prov_pages = _prov_pages(conn)
    keys = _keys(conn)
    ids, sort, party_js, people = {}, {}, {}, {}

    def member(key, r):
        mid = ids.setdefault((key, r["id"]), "m{0}".format(len(ids) + 1))
        sort[mid] = r["sort"]
        full, short, colour = PARTY_NAMES.get(key, {}).get(r["party"], (r["party"] or "Unknown", r["party"] or "?", None))
        if colour:
            from src import parties
            party_js[full] = [colour, short, short[:2], parties.ink(colour)]
        photo = link = None
        if key in ("commons", "senate"):
            photo = photos.get(fold(r["name"])) if key == "senate" else None
            link = "/ca-votes.html#m=" + r["name"]
        else:
            link = prov_pages.get((key, fold(r["name"])))
        post = ""
        people[mid] = [r["name"] + (" [DERIVED]" if r["derived"] else ""), full, r["seat"], r["province"],
                       photo, link, post, keys.get((key, fold(r["name"])))]
        return [mid, r["evidence"], r["conf"]]

    def area_block(key, area, rows):
        name = labels.get(area, str(area))
        by_col = {c: [] for c in COLS}
        conf = {}
        for r in rows:
            by_col[r["col"]].append(member(key, r))
            if r["col"] != "0" and r["conf"]:
                conf[r["conf"]] = conf.get(r["conf"], 0) + 1
        return {"key": area, "name": name, "slug": country_pages.slug(name), "total": len(rows),
                "with_evidence": sum(1 for r in rows if r["evidence"]), "conflicts": 0,
                "counts": _counted(rows),
                "delta": "Change since last week is not yet kept for Canada's sheets: this page shows the latest sheet.",
                "confidence": conf, "columns": by_col, "set_aside": 0}

    chambers = []
    order = [(k, n, w, t, s, False) for k, n, w, t, s in FEDERAL]
    order += [(k,) + LEGISLATURES[k] + (True,) for k in sorted(
        LEGISLATURES, key=lambda k: LEGISLATURES[k][0].replace("Legislative Assembly of ", "")
        .replace("House of Assembly of ", "").replace("Assemblée nationale du ", "").replace(" House of Assembly", ""))]
    for key, cname, who, title, seat_word, prov in order:
        areas = found.get(key)
        if not areas:
            continue
        blocks = [area_block(key, a, areas[a]) for a in sorted(areas, key=lambda a: labels.get(a, ""))]
        # The selector's count: the sitting members the chamber's sheets place,
        # one per person (_identity), the same number each sheet's header gives
        # as "of N sitting" (a.total) when the sheets agree on who sits.
        members = len({r["id"] for rows in areas.values() for r in rows})
        party_count = {}
        for b in blocks[:1] or []:
            for col in b["columns"].values():
                for m in col:
                    party_count[people[m[0]][1]] = party_count.get(people[m[0]][1], 0) + 1
        main = [p for p, _n in sorted(party_count.items(), key=lambda x: -x[1])
                if p not in ("Independent", "Non-affiliated", "Unknown")][:5]
        page = "/ca/5ca-{0}-{1}.html"
        fed = key in ("commons", "senate")
        chambers.append({
            "key": key, "name": cname, "label": "House of Commons" if key == "commons" else (
                "Senate" if key == "senate" else cname),
            "who": who, "title": title, "seat_word": seat_word, "prov": prov, "members": members,
            "main": main, "areas": blocks,
            "sheets": page.format("sheets", key) if fed else None,
            "matrix": page.format("matrix", key) if fed else None,
            "chamber_page": page.format("chamber", key) if fed else None})
    if not chambers:
        return None
    return {"week": week, "chambers": chambers, "areas": [], "groups": {}, "posts": {},
            "sort": sort, "party": party_js, "people": people}


def render(data, stamp, week):
    """The page, from the UK template (unwrapped: home_page.wrap gives it the
    Canadian sidebar and the 5CA toolbar)."""
    from src import brand, parties
    with open(TEMPLATE, encoding="utf-8") as handle:
        page = _swap(handle.read())
    stats = "".join("<span><b>{0}</b> {1}</span>".format(html.escape(str(v)), html.escape(k)) for v, k in (
        [(c["members"], "{0} · {1}".format(c["who"], c["label"])) for c in data["chambers"]]
        + [(max(len(c["areas"]) for c in data["chambers"]), "campaign areas")]))
    gaps = "; ".join("{0} ({1})".format(html.escape(n), html.escape(w)) for n, w in NOT_COLLECTED)
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return (brand.inject(parties.inject(page)).replace("/*__CA_JS__*/", CA_JS)
            .replace("/*__SHELL_CSS__*/", CA_CSS).replace("<!--__SHELL_OPEN__-->", "")
            .replace("<!--__SHELL_CLOSE__-->", "").replace("__WEEK__", html.escape(week))
            .replace("__STATS__", stats)
            .replace("__FOOT__", FOOT.format(stamp=html.escape(stamp), gaps=gaps))
            .replace("__DATA__", payload))


def page(labels, conn, site_dir, today, directory=None):
    """{PAGE: html} for Canada, or {} when no sheet places anyone."""
    week = today.isoformat()
    data = build_data(labels, conn, site_dir, directory, week)
    if not data:
        return {}
    return {PAGE: render(data, today.isoformat(), week)}
