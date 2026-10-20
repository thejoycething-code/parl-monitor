"""Registers of members' interests for Ireland and Canada, and the family
rule every register reader shares.

    from src import member_registers as mr
    rows = mr.parse_ie_register(text, "dail", url, "2026-02-25")
    rows = mr.ca_rows(mr.parse_ca_cards(markup))
    mr.family_entry("Mortgage with RBC, with spouse")      # True: never stored

    python3 tools/member_intel.py ie ca                     # the weekly step

The UK's register of members' financial interests (tools/pull_interests.py,
the member_interest table) for two more parliaments, into the shared
mi_interests table of src/member_intel.py (one row per declared interest,
keyed by country and source), which the member profiles already show as
"Declared interests". Added 19 October 2026 (branch country-member-records).

IRELAND (source 'ie-register'). The Oireachtas publishes the Register of
Members' Interests of each House once a year (Ethics in Public Office Acts
1995 and 2001, section 6; the Clerks collate the statements each January) as
a typeset PDF on data.oireachtas.ie (a documented open-data host;
oireachtas.ie's robots.txt disallows only query strings and search). The
register page https://www.oireachtas.ie/en/members/register-of-members-interests/
links each edition and its supplements; the reader takes the newest full
register of each House (not a supplement: those amend an earlier year) and
reads it with pypdf, about 1 MB a House:
  * one block per member, 'SURNAME, Forename  (Constituency)', then the nine
    statutory categories (1 Occupations ... 9 Contracts), 'Nil' or the
    member's own text, items numbered '(1) ... (2) ...';
  * 'Other Information Provided:' notes are numbered to match and are kept
    with their item (they are the member's own explanation);
  * one row per item: the category as `category`, the item verbatim as
    `text`, the registration period as start/end, the publication date as
    `declared`, the PDF as `url`.
Members are matched to ie_members (memberCode) by name and House, unique
matches only; the rest keep the printed name for the profiles' Roster.
Measured 19 October 2026: Dáil register for 2025 (published 25 February
2026), 172 TDs; Seanad register for 2025 (10 March 2026), 60 senators.

CANADA (sources 'ca-disclosure', 'ca-travel', 'ca-gifts'). The Conflict of
Interest and Ethics Commissioner's public registry (Conflict of Interest Code
for Members of the House of Commons), now served by www.ethicscanada.ca
(prciec-rpccie.parl.gc.ca redirects there; no robots.txt, a 404). Its search
lists cards whose body carries the whole public text, filtered to Members of
Parliament and active declarations, 30 a page:
  * Disclosure Summaries (Code): the member's sources of income, assets,
    liabilities, activities and private corporations, by heading; the
    member's latest summary is kept;
  * Sponsored Travel: destination, sponsor, purpose, dates;
  * Gifts (Code): nature, source, circumstance, date.
About 35 requests a week (12 + 12 + 10 pages). Senators file with the Senate
Ethics Officer (seo-cse.sencanada.ca), one PDF per senator in their chosen
language: not read (a gap, see docs/country-parity-handover.md).

THE FAMILY RULE (Chris's standing constraint): a spouse's, partner's or
family member's entry is never stored. Applied at parse time, before a row
exists:
  * a whole SECTION that is a family member's (Canada's "Spouse's/Common-Law
    Partner's ..." and "Dependent's/Dependents' disclosure" headings) is
    skipped with everything under it;
  * any ITEM whose text names a spouse, partner, child or other relative
    (family_entry: "with spouse", "common-law partner", "my late father", "my
    children") is dropped whole, even when it is the member's own joint
    holding: dropping a joint item loses a little of the member's record,
    keeping it would store a family member's.
The source documents carry family data, so neither the PDFs nor the
registry's pages are written to data/raw (the raw archive is published):
both are fetched with archive=False, as France's HATVP file is. Their
provenance is the URL, the publication date and mi_runs.

WHAT A ROW SAYS. The register's own words, verbatim; never a judgement of
the interest. Flagging on our ground is config/member-intel-groups.yaml's
reading of the text, as for every other register.
"""

from __future__ import annotations

import datetime
import html as _html
import io
import re
import sqlite3

from src import member_intel as mi

FEED = mi.FEED

# --- the family rule --------------------------------------------------------------

# A relative named in an item. 'partner' alone is not here: business
# partnerships ('Brookfield Infrastructure Partners', 'The Galway Partnership')
# are the member's own; a partner in the family sense is always qualified.
FAMILY = re.compile(
    r"\b(spouse'?s?|spousal|wife'?s?|husband'?s?|civil partner'?s?|common[- ]law|"
    r"dependent'?s?|dependants?'?|fianc[ée]e?|"
    r"(?:my|his|her|our|their|late)\s+(?:partner|son|sons|daughter|daughters|child|"
    r"children|mother|father|parents?|brother|brothers|sister|sisters|siblings?|"
    r"grandchild|grandchildren|grandmother|grandfather|aunt|uncle|cousin|nephew|niece|"
    r"family members?|relatives?)|"
    r"family members?|relatives?)\b", re.I)


def family_entry(text):
    """True when an entry names a spouse, partner or relative: never stored."""
    return bool(FAMILY.search(text or ""))


def keep(rows):
    """Rows whose text, role and category name no family member."""
    return [r for r in rows if not any(family_entry(r.get(f)) for f in
                                       ("text", "role", "category"))]


def _fold(text):
    return mi.fold(text)


# --- Ireland ---------------------------------------------------------------------------

IE_PAGE = "https://www.oireachtas.ie/en/members/register-of-members-interests/"
IE_SOURCE = "ie-register"
IE_LINK = re.compile(r'href="(https://data\.oireachtas\.ie/ie/oireachtas/members/'
                     r'registerOfMembersInterests/(dail|seanad)/\d{4}/'
                     r'(\d{4}-\d{2}-\d{2})_register-of-member-s-interests-[^"]+\.pdf)"')
IE_CATEGORIES = {
    "1": "Occupations", "2": "Shares", "3": "Directorships", "4": "Land (including property)",
    "5": "Gifts", "6": "Property supplied or lent or a service supplied",
    "7": "Travel facilities", "8": "Remunerated position", "9": "Contracts"}
# A category's printed label and its leader dots: '1. Occupations Etc………….',
# '6. Property supplied or lent…', '4. Land (including property)..'.
IE_LABEL = re.compile(r"^(Occupations|Shares|Directorships|Land \(including property\)|Gifts|"
                      r"Property supplied or lent(?: or a)?|Travel Facilities|"
                      r"Remunerated Position|Contracts)\s*(?:etc\.?)?[\s.…]*", re.I)
IE_FURNITURE = re.compile(r"^(IRIS OIFIGI|SUPPLEMENT$|Published by Authority|\d{1,3}$|"
                          r"(Monday|Tuesday|Wednesday|Thursday|Friday),)", re.I)
# 'Nil', and the other ways a member says there is nothing to declare (in Irish too).
IE_NIL = re.compile(r"^(nil|níl|none|n/a|not applicable|neamh-?infheidhme|ceann ar bith|"
                    r"i have not held any)\b[^()]{0,60}$", re.I)
IE_OTHER = re.compile(r"other information provided\s*:", re.I)
IE_PERIOD = re.compile(r"1 JANUARY,? (\d{4}) TO 31 DECEMBER,? (\d{4})", re.I)


def ie_register_links(markup):
    """{'dail': (url, published), 'seanad': (url, published)}: each House's newest
    full register (never a supplement) on the Oireachtas register page."""
    out = {}
    for url, house, published in IE_LINK.findall(markup or ""):
        if "supplement" in url.lower():
            continue
        if house not in out or published > out[house][1]:
            out[house] = (url, published)
    return out


def pdf_text(raw):
    import pypdf
    reader = pypdf.PdfReader(io.BytesIO(raw))
    return "\n".join((p.extract_text() or "") for p in reader.pages)


def _ie_name(header):
    """'AHERN, Ciarán  (Dublin South-West)' -> ('Ciarán Ahern', 'Dublin South-West')."""
    m = re.match(r"^(.+?),\s*(.+?)\s*(?:\(([^()]*)\))?\s*$", header.strip())
    if not m:
        return mi.clean(header), None
    last = " ".join(_title(w) for w in m.group(1).split())
    return mi.clean("{0} {1}".format(m.group(2), last)), (mi.clean(m.group(3)) or None)


def _title(word):
    """'MCDONALD' -> 'McDonald', 'Ó CUÍV' words -> 'Ó', 'Cuív', "O'DEA" -> "O'Dea"."""
    w = word.capitalize()
    w = re.sub(r"^(Mc|Mac)([a-zà-ÿ])", lambda m: m.group(1) + m.group(2).upper(), w) \
        if len(w) > 4 and w.lower() not in ("mack", "macken") else w
    w = re.sub(r"^O'([a-z])", lambda m: "O'" + m.group(1).upper(), w)
    return "-".join(p[:1].upper() + p[1:] for p in w.split("-"))


ROMAN = {"i": 1, "ii": 2, "iii": 3, "iv": 4, "v": 5, "vi": 6, "vii": 7, "viii": 8, "ix": 9,
         "x": 10, "xi": 11, "xii": 12, "xiii": 13, "xiv": 14, "xv": 15}


def _numbered(text):
    """'(1) a; (2) b' or '(i) a; (ii) b' -> {1: 'a', 2: 'b'}; unnumbered -> {0: text}."""
    parts = re.split(r"\((\d{1,2}|[ivx]{1,4})\)\s*", text)
    if len(parts) < 3:
        return {0: text.strip(" ;.")} if text.strip(" ;.") else {}
    out = {}
    for n, chunk in zip(parts[1::2], parts[2::2]):
        chunk = chunk.strip().rstrip(";").strip()
        k = int(n) if n.isdigit() else ROMAN.get(n, 0)
        if chunk and k not in out:
            out[k] = chunk
    if parts[0].strip(" ;."):
        out[0] = parts[0].strip(" ;.")
    return out


def _ie_category_text(cat, body):
    body = mi.clean(body).lstrip(".… ")
    if cat == "6":
        # The label's second line, wherever the PDF's text order put it.
        body = mi.clean(re.sub(r"^(?:or a\s+)?service supplied[\s.…]*|\s*\bor a\s+service supplied[\s.…]*$",
                                " ", body, flags=re.I))
    return body.strip()


def parse_ie_register(text, house, url=None, published=None):
    """mi_interests rows for one House's register: one per item, the
    member's own, family items dropped (family_entry)."""
    lines = [ln.rstrip() for ln in (text or "").split("\n")]
    lines = [ln for ln in lines if not IE_FURNITURE.match(ln.strip())]
    period = IE_PERIOD.search(" ".join(lines[:80]))
    start, end = ((period.group(1) + "-01-01", period.group(2) + "-12-31") if period
                  else (None, None))
    starts = [i for i, ln in enumerate(lines) if re.match(r"\s*1\.\s*Occupation", ln, re.I)]
    heads = []
    for i in starts:
        j = i - 1
        while j >= 0 and not lines[j].strip():
            j -= 1
        heads.append(j)
    out = []
    for n, i in enumerate(starts):
        name, where = _ie_name(lines[heads[n]])
        block = lines[i:heads[n + 1] if n + 1 < len(starts) else len(lines)]
        cats, cur = {}, None
        for ln in block:
            m = re.match(r"^\s*([1-9])\.\s+(\S.*)$", ln)
            if m and (cur is None or int(m.group(1)) == int(cur) + 1):
                cur = m.group(1)
                cats[cur] = [IE_LABEL.sub("", m.group(2), count=1)]
            elif cur:
                cats[cur].append(ln)
        for cat, chunks in cats.items():
            body = _ie_category_text(cat, " ".join(chunks))
            parts = IE_OTHER.split(body, maxsplit=1)
            own, other = parts[0].strip(), (parts[1].strip() if len(parts) > 1 else "")
            if not own or IE_NIL.match(own):
                continue
            items, notes = _numbered(own), (_numbered(other) if other else {})
            for k, item in sorted(items.items()):
                note = notes.get(k) if k else (notes.get(0) or notes.get(1))
                row = mi.interest(member_ref="{0}:{1}".format(house, name), name=name,
                                  category=IE_CATEGORIES[cat], text=item, role=note,
                                  start=start, end=end, declared=published, url=url)
                row.update({"region": where, "house": house})
                out.append(row)
    return keep(out)


def ie_keys(conn):
    """{(house, folded name): member_code} for unique names among members of
    the current Dáil and Seanad (ie_members)."""
    got = {}
    try:
        rows = conn.execute("SELECT member_code, name, house, end_date FROM ie_members").fetchall()
    except sqlite3.Error:
        return {}
    for code, name, house, end in rows:
        h = "dail" if "dail" in _fold(house) else "seanad" if "seanad" in _fold(house) else None
        if h:
            got.setdefault((h, _fold(name)), []).append((end is None or end == "", code))
    out = {}
    for k, v in got.items():
        sitting = [c for s, c in v if s]
        pick = sitting if sitting else [c for _, c in v]
        if len(set(pick)) == 1:
            out[k] = pick[0]
    return out


def ie_match(rows, keys):
    """Set member_key where the name and House match exactly one member."""
    for r in rows:
        r["member_key"] = keys.get((r.get("house"), _fold(r["name"])))
    return rows


def fetch_ie(conn, client, today, log=print, **_):
    from src.robots_guard import guard
    g = guard(client, FEED)
    links = ie_register_links(g.get_text(IE_PAGE, FEED, "ie-register-page"))
    if not links:
        raise ValueError("no register PDF linked from the Oireachtas register page")
    keys = ie_keys(conn)
    rows = []
    for house in ("dail", "seanad"):
        if house not in links:
            log("  [gap] ie register: no {0} register linked".format(house))
            continue
        url, published = links[house]
        # archive=False: the PDF can name relatives (the family rule above).
        got = parse_ie_register(pdf_text(g.get_bytes(url, FEED, "ie-register-" + house,
                                                     archive=False, timeout=120)),
                                house, url, published)
        rows += ie_match(got, keys)
        log("  ie: {0} register of {1}: {2} item(s), {3} member(s), {4} matched".format(
            house, published, len(got), len({r["name"] for r in got}),
            len({r["member_key"] for r in got if r["member_key"]})))
    return {IE_SOURCE: ([], rows, True, "; ".join(
        "{0} register published {1}".format(h, links[h][1]) for h in sorted(links)))}


# --- Canada ---------------------------------------------------------------------------

CA_SITE = "https://www.ethicscanada.ca"
CA_CARDS = (CA_SITE + "/en/public-registry/Cards?role=cac94a19-d04e-e111-b8ea-00265535a320"
            "&t={0}&s=ecfdb65d-592d-4649-ad7c-a647f9862634&sort=date&dir=desc&p={1}")
CA_TYPES = {  # the registry's declaration types read, and the source each fills
    "ca-disclosure": "5924f660-7f25-4702-a727-bc15b1b85dba",   # Disclosure Summaries (Code)
    "ca-travel": "5eda55e6-2726-4ee0-ae4c-ad3d79541281",       # Sponsored Travel
    "ca-gifts": "665b3de7-7a3d-4227-b077-a390f1d14d88",        # Gifts (Code)
}
CA_MAX_PAGES = 30
CA_CARD = re.compile(r'(?s)<div class="card h-100.*?(?=<div class="card h-100|\Z)')
# Section headings of a disclosure summary. A family member's section
# (CA_FAMILY_SECTION) is skipped with everything under it.
CA_SECTION = re.compile(
    r"^(liabilities|assets|other sources of income|sources? of income|source\(s\) of income|"
    r"investments? in private corporations|activities|trusts|affiliated corporations.*|"
    r"contracts.*government of canada.*|outside activities|declarable assets|"
    r"spouse.*|dependent.*|.*\(spouse.*)$", re.I)
CA_FAMILY_SECTION = re.compile(r"spouse|common[- ]law|dependent|dependant", re.I)
CA_SUBHEAD = re.compile(r"^[^:]{2,40}:$")


def _text(fragment):
    return mi.clean(_html.unescape(re.sub(r"<[^>]+>", " ", fragment or ""))).replace("​", "")


def _ca_date(text):
    try:
        return datetime.datetime.strptime(mi.clean(text), "%B %d, %Y").date().isoformat()
    except ValueError:
        return None


def parse_ca_cards(markup):
    """[{'declaration', 'client', 'name', 'kind', 'lines', 'fields', 'disclosed'}]
    from one page of the registry's cards."""
    out = []
    for block in CA_CARD.findall(markup or ""):
        client = re.search(r'href="/en/client\?clientId=([0-9a-f-]+)"><strong>([^<]*)</strong>',
                           block)
        if not client:
            continue
        decl = re.search(r'Details\?declarationId=([0-9a-f-]+)"[^>]*>([^<]*)<', block)
        desc = re.search(r'(?s)declaration-card-description[^>]*>(.*?)</p>', block)
        lines = [mi.clean(_html.unescape(x)) for x in desc.group(1).split("<br>")] if desc else []
        fields = [(_text(a), _text(b)) for a, b in
                  re.findall(r'(?s)<dt[^>]*>(.*?)</dt>\s*<dd[^>]*>(.*?)</dd>', block)]
        disclosed = re.search(r"Disclosed on ([A-Za-z]+ \d{1,2}, \d{4})", block)
        out.append({"declaration": decl.group(1) if decl else None,
                    "kind": _text(decl.group(2)) if decl else None,
                    "client": client.group(1), "name": _text(client.group(2)),
                    "lines": [ln for ln in lines if ln],
                    "fields": [(a, b) for a, b in fields if a != "Description"],
                    "disclosed": _ca_date(disclosed.group(1)) if disclosed else None})
    return out


def ca_page_total(markup):
    m = re.search(r"page \d+ of (\d+)", markup or "")
    return int(m.group(1)) if m else 1


def ca_url(card):
    return "{0}/en/public-registry/Details?declarationId={1}".format(CA_SITE, card["declaration"]) \
        if card.get("declaration") else "{0}/en/client?clientId={1}".format(CA_SITE, card["client"])


def ca_summary_rows(card):
    """A disclosure summary's own items, one row each under its heading;
    a family member's section is skipped whole, a family item dropped."""
    out, section, sub, skipping = [], None, None, False
    for ln in card["lines"]:
        item = ln.lstrip("-–• \t").strip()
        if not item:
            continue
        if CA_SECTION.match(item):
            section, sub = item, None
            skipping = bool(CA_FAMILY_SECTION.search(item))
            continue
        if skipping:
            continue
        if CA_SUBHEAD.match(item):
            sub = item.rstrip(":").strip()
            continue
        if re.fullmatch(r"(none|nil|n/a)\.?", item, re.I):
            continue
        category = section or "Disclosure summary"
        if sub:
            category = "{0} ({1})".format(category, sub)
        out.append(mi.interest(member_ref=card["client"], name=card["name"], category=category,
                               text=item, declared=card["disclosed"], url=ca_url(card)))
    return keep(out)


def _dates(text):
    """'August 22, 2026 – August 26, 2026 (5 days)' -> ('2026-08-22', '2026-08-26')."""
    got = re.findall(r"[A-Z][a-z]+ \d{1,2}, \d{4}", text or "")
    return (_ca_date(got[0]) if got else None), (_ca_date(got[-1]) if len(got) > 1 else None)


def ca_travel_rows(card):
    f = {_fold(a).split(" of the")[0]: b for a, b in card["fields"]}
    dest, sponsor = f.get("destination(s)"), f.get("sponsor")
    if not (dest or sponsor):
        return []
    start, end = _dates(f.get("dates"))
    return keep([mi.interest(
        member_ref=card["client"], name=card["name"], category="Sponsored travel",
        text="{0}: {1}".format(dest or "destination not given", sponsor or "sponsor not given"),
        role=f.get("purpose"), start=start, end=end or start, declared=card["disclosed"],
        url=ca_url(card))])


def ca_gift_rows(card):
    f = {_fold(a): b for a, b in card["fields"]}
    nature, source = f.get("nature"), f.get("source")
    if not (nature or source):
        return []
    received = _ca_date(f.get("gift received date") or "")
    return keep([mi.interest(
        member_ref=card["client"], name=card["name"], category="Gift or other benefit",
        text="{0}: {1}".format(nature or "nature not given", source or "source not given"),
        role=f.get("circumstance"), start=received, declared=card["disclosed"],
        url=ca_url(card))])


def ca_rows(cards, source="ca-disclosure"):
    """Rows for one source's cards. Disclosure summaries: each member's latest
    only (a newer summary restates the whole picture)."""
    if source == "ca-disclosure":
        latest = {}
        for c in cards:
            k = c["client"]
            if k not in latest or (c["disclosed"] or "") > (latest[k]["disclosed"] or ""):
                latest[k] = c
        return [r for c in latest.values() for r in ca_summary_rows(c)]
    fn = ca_travel_rows if source == "ca-travel" else ca_gift_rows
    return [r for c in cards for r in fn(c)]


def ca_keys(conn):
    """{folded name: person_id} for House members whose name is unique."""
    got = {}
    try:
        rows = conn.execute("SELECT person_id, name FROM ca_members").fetchall()
    except sqlite3.Error:
        return {}
    for pid, name in rows:
        got.setdefault(_fold(name), set()).add(str(pid))
    return {k: next(iter(v)) for k, v in got.items() if len(v) == 1}


def fetch_ca(conn, client, today, log=print, **_):
    from src.robots_guard import guard
    g = guard(client, FEED)
    keys = ca_keys(conn)
    out = {}
    for source, type_id in CA_TYPES.items():
        cards, page, pages = [], 1, 1
        while page <= min(pages, CA_MAX_PAGES):
            # archive=False: a summary's page carries spouses' sections (the family rule).
            markup = g.get_text(CA_CARDS.format(type_id, page), FEED,
                                "{0}-{1}".format(source, page), archive=False)
            pages = ca_page_total(markup)
            got = parse_ca_cards(markup)
            if not got:
                break
            cards += got
            page += 1
        rows = ca_rows(cards, source)
        for r in rows:
            r["member_key"] = keys.get(_fold(r["name"]))
        log("  ca: {0}: {1} card(s), {2} row(s), {3} member(s), {4} matched".format(
            source, len(cards), len(rows), len({r["member_ref"] for r in rows}),
            len({r["member_key"] for r in rows if r["member_key"]})))
        if not cards:
            raise ValueError("the Ethics Commissioner's registry gave no {0} cards".format(source))
        out[source] = ([], rows, True, "{0} card(s), {1} page(s)".format(len(cards), page - 1))
    return out
