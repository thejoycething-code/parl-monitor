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
About 35 requests a week (12 + 12 + 10 pages).

CANADA'S SENATORS (source 'ca-senate-disclosure', 20 October 2026). Senators
file with the Senate Ethics Officer (Ethics and Conflict of Interest Code for
Senators), whose public registry, seo-cse.sencanada.ca (robots.txt a 404:
no rules; asked at run time), lists every public document by fiscal year
through the call its own page makes, a plain keyless GET
(/umbraco/surface/PublicRegistryContentAjax/GetDisclosureFiles?Lang=en&
type=1: the Public Disclosure Summaries, 484 PDFs from 2012-13 on, 75
senators' latest). Each link is /reports/<fiscal year>/<Surname, Given>_1_
Public Disclosure Summary - Résumé public.pdf, so the senator and the year
are read from the link; the name is the Senate's own "Surname, Given" form,
matched to ca_senators.name (unique matches only). The latest summary of
each senator is read with pypdf:
  * the form is bilingual, the entries in the senator's chosen language,
    each a "- " bullet under its heading: Part A outside activities (1
    employment, 2 corporate positions, 3 not-for-profit and honorary
    positions), Part B income over $2,000, Part C contracts with the
    Government (1 the senator's own, 2 through a partnership or private
    corporation), Part D assets and liabilities over $10,000, Part E trusts,
    Part F other; "- None" / "- Aucun" are nothing;
  * Part C 3, "Contracts or other business arrangements that family members
    ... have with the Government", is a FAMILY section: skipped whole, with
    everything under it (the family rule below); Parts G to J are
    checkboxes and appendices (declarations, gifts "by the Senator or any
    member of his or her family", travel, material changes): not read;
  * about half the summaries are scanned images (an office printer's scan:
    no text layer). They are NOT read (no OCR of a form whose family section
    could not then be told apart reliably): the run counts them and the
    profiles say a senator's summary is a scan.
Each PDF read is stamped in mi_downloads, so a summary already read (rows
kept by its URL) or found to be a scan is not downloaded again until the
registry lists a newer one. Sponsored travel statements (fillable forms
whose "guest" field can name a third person) are not read.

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
    r"family members?|relatives?|"
    # French (20 October 2026: senators file in their chosen language).
    r"conjointe?s?|conjoints? de fait|époux|épouses?|"
    r"(?:mon|ma|mes|son|sa|ses|notre|nos|leurs?|feue?)\s+(?:fils|filles?|enfants?|père|mère|parents|"
    r"frères?|s(?:œ|oe)urs?|petits?-enfants?|grand-(?:père|mère)|famille)|"
    r"membres? de (?:ma|la|sa) famille)\b", re.I)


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


CA_SEO = "https://seo-cse.sencanada.ca"
CA_SEO_LIST = CA_SEO + "/umbraco/surface/PublicRegistryContentAjax/GetDisclosureFiles?Lang=en&type=1"
CA_SEO_SOURCE = "ca-senate-disclosure"
CA_SEO_LINK = re.compile(r'href="(/reports/(\d{4}-\d{4})/([^"/]+?)_1_[^"]*\.pdf)"')
CA_SEO_MIN_CHARS = 2500        # a text summary carries ~18,000 characters; a scan's text is its stamp
# The English headings of the summary's sections, in order: (pattern, label,
# family?). A heading's French twin follows it in the text and is not a
# heading here; Part C 3 is the family members' section.
CA_SEO_SECTIONS = (
    (r"^1\.\s+Any employment", "Outside activities: employment, profession or business", False),
    (r"^2\.\s+Positions that the Senator holds as\s*$", "Outside activities: director or officer of a "
     "corporation, income trust or trade union, or partner", False),
    (r"^3\.\s+Positions that the Senator holds as\s*$", "Outside activities: director, officer, patron "
     "or honorary positions in associations and not-for-profit organizations", False),
    (r"^PART B\b", "Income over $2,000 (source and nature)", False),
    (r"^1\.\s*\(a\)\s+The source and nature", "Contracts with the Government of Canada", False),
    (r"^\(b\)\s+The source and nature", "Other business arrangements with the Government of Canada", False),
    (r"^2\.\s*\(a\)\s+The source and nature", "Contracts with the Government of Canada through a "
     "partnership or private corporation", False),
    (r"^3\.\s+Contracts or other business", None, True),
    (r"^1\.\s+ASSETS\b", "Assets over $10,000 (nature)", False),
    (r"^2\.\s+LIABILITIES\b", "Liabilities over $10,000 (nature)", False),
    (r"^PART E\b", "Trusts", False),
    (r"^PART F\b", "Other information", False),
    (r"^PART G\b", None, False),
)
CA_SEO_NIL = re.compile(r"^(none|nil|aucune?s?|n/a|néant|sans objet)\b[.;\s]*$", re.I)
CA_SEO_STOP = re.compile(r"^(I declare that|Je déclare|_{5,}|Signature of Senator|COPIE CONFORME|"
                         r"Original (?:document|certified)|\d{1,2}\s*$)", re.I)


def parse_seo_list(markup):
    """The registry's summaries list -> {name: (fiscal year, url)}, each
    senator's latest summary."""
    from urllib.parse import quote
    out = {}
    for path, fy, name in CA_SEO_LINK.findall(markup or ""):
        name = " ".join(_html.unescape(name).split())
        path = _html.unescape(path)
        if name not in out or fy > out[name][0]:
            out[name] = (fy, CA_SEO + quote(path))
    return out


def parse_seo_summary(text):
    """A text summary -> [(category, item)]: the senator's own bullets, the
    family section (Part C 3) skipped whole, nil entries dropped."""
    out, label, family, cur = [], None, False, None
    b_seen = 0

    def close():
        if cur and label and not family:
            item = mi.clean(" ".join(cur).strip(" ;"))
            if item and not CA_SEO_NIL.match(item):
                out.append((label, item))

    for raw in (text or "").splitlines():
        ln = raw.strip()
        if not ln:
            continue
        hit = None
        for pat, lab, fam in CA_SEO_SECTIONS:
            if re.match(pat, ln):
                hit = (pat, lab, fam)
                break
        if hit:
            close()
            cur = None
            pat, lab, fam = hit
            if lab and lab.startswith("Other business arrangements"):
                b_seen += 1
                if b_seen > 1:
                    lab = "Other business arrangements with the Government of Canada through a " \
                          "partnership or private corporation"
            if pat == r"^PART G\b":
                break
            label, family = lab, fam
            continue
        if re.match(r"^PARTI?E?\s+[A-J]\b", ln):
            # Any other Part's heading (Part C's, the French twins) ends the
            # item before it and opens no section of its own.
            close()
            cur, label = None, None
            continue
        if ln.startswith("-"):
            close()
            cur = [ln.lstrip("- ").strip()]
            continue
        if cur is not None:
            if CA_SEO_STOP.match(ln):
                close()
                cur = None
            else:
                cur.append(ln)
    close()
    return out


_MONTHS = {m: i for i, m in enumerate(
    ("january february march april may june july august september october november december").split(), 1)}
_MONTHS.update({m: i for i, m in enumerate(
    ("janvier février mars avril mai juin juillet août septembre octobre novembre décembre").split(), 1)})


def seo_as_of(text):
    """The summary's 'As of - En date du: October 3, 2024' (or '15 septembre
    2024') as ISO, or None."""
    m = re.search(r"As of\s*[-–]\s*En date du\s*:\s*([^\n]+)", text or "")
    if not m:
        return None
    words = re.findall(r"[A-Za-zÀ-ÿ]+|\d+", m.group(1).lower())
    month = next((_MONTHS[w] for w in words if w in _MONTHS), None)
    nums = [int(w) for w in words if w.isdigit()]
    year = next((n for n in nums if n > 1900), None)
    day = next((n for n in nums if 1 <= n <= 31), None)
    try:
        return datetime.date(year, month, day).isoformat() if month and year and day else None
    except ValueError:
        return None


def seo_rows(name, fy, url, items, as_of=None):
    """mi_interests rows for one senator's summary (the family rule applied)."""
    return keep([mi.interest(member_ref=name, name=name, category=cat, text=item,
                             declared=as_of, url=url) for cat, item in items])


def senator_keys(conn):
    """{folded 'Surname, Given': person_id} for senators whose name is unique."""
    got = {}
    try:
        rows = conn.execute("SELECT person_id, name FROM ca_senators").fetchall()
    except sqlite3.Error:
        return {}
    for pid, name in rows:
        got.setdefault(_fold(name), set()).add(str(pid))
    return {k: next(iter(v)) for k, v in got.items() if len(v) == 1}


def fetch_ca_senators(conn, client, today, log=print, budget_s=600):
    """Every senator's latest Public Disclosure Summary (module docstring)."""
    import time
    from src.robots_guard import guard
    g = guard(client, FEED)
    latest = parse_seo_list(g.get_text(CA_SEO_LIST, FEED, "seo-summaries", archive=False))
    if not latest:
        raise ValueError("the Senate Ethics Officer's registry listed no summaries")
    keys = senator_keys(conn)
    rows, read, kept, scans, waiting = [], 0, 0, [], 0
    started = time.monotonic()
    for name, (fy, url) in sorted(latest.items()):
        old = [dict(r) for r in conn.execute(
            "SELECT name, member_ref, category, text, role, paid, start, end, declared, url "
            "FROM mi_interests WHERE cc='ca' AND source=? AND url=?", (CA_SEO_SOURCE, url))] \
            if _has_table(conn, "mi_interests") else []
        seen = mi.download_row(conn, url) if _has_table(conn, "mi_downloads") else None
        if old:
            rows += old
            kept += 1
            continue
        if seen and seen[4]:
            scans.append(name)           # read before and gave nothing: a scan (or all nil)
            continue
        if time.monotonic() - started > budget_s:
            waiting += 1
            continue
        try:
            raw = g.get_bytes(url, FEED, "seo-summary", archive=False)
        except Exception as exc:                          # noqa: BLE001 - one PDF is a gap, not the run
            log("  [gap] ca: senator summary {0}: {1}".format(name, str(exc)[:100]))
            continue
        read += 1
        text = pdf_text(raw)
        mi.record_download(conn, url, today, fetched=True)
        if len(text) < CA_SEO_MIN_CHARS:
            scans.append(name)
            continue
        rows += seo_rows(name, fy, url, parse_seo_summary(text), seo_as_of(text))
    for r in rows:
        r["member_key"] = keys.get(_fold(r["name"]))
    log("  ca: senators: {0} latest summaries listed; {1} read now, {2} kept from earlier reads, "
        "{3} scanned (no text, not read), {4} left for the next run; {5} item(s), {6} senator(s), "
        "{7} matched".format(len(latest), read, kept, len(scans), waiting, len(rows),
                             len({r["name"] for r in rows}),
                             len({r["member_key"] for r in rows if r["member_key"]})))
    note = "{0} summaries listed, {1} scanned and not read{2}".format(
        len(latest), len(scans), ", {0} waiting".format(waiting) if waiting else "")
    return {CA_SEO_SOURCE: ([], rows, not waiting, note)}


def _has_table(conn, name):
    return bool(conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                             (name,)).fetchone())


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
    try:
        out.update(fetch_ca_senators(conn, client, today, log=log))
    except Exception as exc:                              # noqa: BLE001 - the House's rows still stand
        log("  [gap] ca: the Senate Ethics Officer's registry: {0}".format(str(exc)[:160]))
    return out
