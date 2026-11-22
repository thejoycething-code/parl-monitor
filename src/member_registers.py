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
    r"membres? de (?:ma|la|sa) famille|"
    # Portuguese, Spanish, Italian, German, Dutch and Croatian (21 October
    # 2026, branch registers-groups: the registers of Brazil, Portugal,
    # Argentina, Belgium and the European Parliament). A bare word for
    # father or mother is not here ('Padre Cícero' is a town), only with a
    # possessive; a spouse or a partner in the family sense is named outright.
    r"c[ôo]njuges?|c[óo]nyuges?|coniuge|esposas?|esposos?|marido|moglie|marito|"
    r"companheir[oa]s?|conviviente|convivente|uni[ãa]o est[áa]vel|uni[óo]n convivencial|"
    r"grupo familiar|"
    r"(?:meu|minha|meus|minhas|seu|sua|seus|suas|mi|mis|su|sus|mio|mia|miei|mie)\s+"
    r"(?:filh[oa]s?|hij[oa]s?|figli[oa]?|figlie|pai|m[ãa]e|padre|madre|pap[aá]|mam[aá]|"
    r"irm[ãa]os?|irm[ãa]s?|herman[oa]s?|fratell[oi]|sorell[ae]|net[oa]s?|niet[oa]s?|"
    r"famil(?:ia|ía)|genitori|padres|pais)|"
    r"filh[oa]s? menor(?:es)?|hij[oa]s? menor(?:es)?|"
    # Spanish relatives named outright (21 October 2026, Chile's declarations:
    # "hijo mayor del diputado"). A bare word for father or mother stays out
    # (Padre Hurtado, Madre de Dios are places); "e Hijos Ltda." is dropped
    # with them, the cautious side.
    r"hij[oa]s?|herman[oa]s?|sobrin[oa]s?|niet[oa]s?|suegr[oa]s?|yerno|nuera|cuñad[oa]s?|"
    r"parientes?|parentesco|consanguinidad|"
    r"ehefrau|ehemann|ehegatt(?:e|in)|ehepartner(?:in)?|lebenspartner(?:in)?|"
    r"(?:meine[rsmn]?|seine[rsmn]?|ihre[rsmn]?)\s+(?:frau|mann|kinder|sohn|tochter|eltern|"
    r"mutter|vater|bruder|schwester|familie)|"
    r"echtgeno(?:ot|te)|"
    r"supruga|suprug|bračn(?:i|og|om) drug\w*|izvanbračn\w*|"
    # Hungarian (21 October 2026, the members' declarations): spouse, partner,
    # my/his child; 'gyermek' alone is not here ('Gyermekvédelmi Alapítvány').
    r"házastárs\w*|élettárs\w*|feleség\w*|férje\w*|gyermek(?:e|em|eim|ei|ünk|eink)|"
    r"(?:fiam|lányom|apám|anyám|szüleim|testvérem))\b", re.I)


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
        old = _dict_rows(conn.execute(
            "SELECT name, member_ref, category, text, role, paid, start, end, declared, url "
            "FROM mi_interests WHERE cc='ca' AND source=? AND url=?", (CA_SEO_SOURCE, url))) \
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


def _dict_rows(cursor):
    """A cursor's rows as {column: value} dicts, whatever the connection's
    row_factory. 22 October 2026: tools/member_intel.py opens the store with
    plain sqlite3.connect (rows are tuples), so dict(row) on a senator
    summary already held read the tuple's first value, the senator's name,
    as a sequence of pairs ("dictionary update sequence element #0 has
    length 23; 2 is required") and the whole Senate registry was a gap on
    every run after the first. The column names come from the cursor."""
    cols = [d[0] for d in cursor.description or ()]
    return [dict(zip(cols, r)) for r in cursor.fetchall()]


def _has_table(conn, name):
    return bool(conn.execute("SELECT 1 FROM sqlite_master WHERE type IN ('table', 'view') AND name=?",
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


# --- UK-parity package 6 (21 October 2026, branch registers-groups) -----------------
#
# Registers of interests for five more editions, each the parliament's (or the
# state body's) own open publication, the member's own entries only, the
# family rule applied before a row exists (family_entry above, extended the
# same day to Portuguese, Spanish, Italian, German, Dutch and Croatian words).
#
# EUROPEAN PARLIAMENT (source 'eu-dci'). The Members' Declarations of private
# interests (the DPI, Rule 11 and Annex I of the Rules of Procedure) are only on
# www.europarl.europa.eu, which answers every program, robots.txt included,
# with an AWS WAF challenge: never fetched, never worked around (the same
# wall as docs/robots-runtime.md records for the committee agendas). What the
# Parliament publishes as open data is the other declaration of the Code of
# Conduct (Article 3): a Member's declaration of awareness of a conflict of
# interest, made as rapporteur, shadow rapporteur, chair or delegation
# officer, with the conflict described in the Member's own words. The EP Open
# Data API (data.europarl.europa.eu/api/v2/, a documented API, exempt in
# robots_guard.DOCUMENTED_APIS) serves them as /meps-declarations with
# filter-output=awareness-of-conflict: 39 declared conflicts in the 10th term
# on 21 October 2026 (of about 9,000 declarations, nearly all "no conflict").
# One row per declared conflict: the description verbatim as `text`, the
# capacity (role, body, file) as `role`, the date, and the PDF's address on
# data.europarl.europa.eu as `url`. Keyed by the EP's own person id, which is
# eu_meps.person_id. The EU edition has no member profiles yet: the rows are
# collected and counted, shown when profiles come.
#
# PORTUGAL (source 'pt-ofertas'). The Assembleia's Registo de Interesses page
# for each deputy says "Registo de interesses disponível em breve" for the
# XVII legislature (21 October 2026: the declarations moved to the Entidade
# para a Transparência under Lei 52/2019, which has no open register yet): a
# gap until it is published. What the Assembleia does publish is the Registo
# de Ofertas, Deslocações e Hospitalidades (Código de Conduta dos Deputados,
# 2019): gifts over 150 euros, travel and hospitality offered to a deputy,
# each with its description, value, offerer, date and what became of it. The
# list page (ROfertasDHList.aspx) links each deputy with an entry this
# legislature (10 on 21 October 2026), one page each (RDH.aspx?BID=<cad_id>),
# 11 requests; parlamento.pt has no robots.txt (a 404: no rules), asked at
# run time through the guard. Keyed by BID, which is pt_members.cad_id.
#
# BELGIUM (source 'be-mandaten'). Belgian members file a list of mandates,
# offices and professions with the Court of Audit each year (laws of 2 May
# 1995 and 26 June 2004; the asset declaration is sealed and never published).
# Since the 2023 publication the Court publishes the lists on its own site,
# not in the Moniteur (whose listing paths robots.txt disallows): one PDF of
# every declarant, alphabetical (www.ccrek.be/nl/mandaten/publicaties links
# it; 20260213_Mandatory2024.pdf, 91 MB, 4,389 pages, the mandates of 2024).
# Each mandate is a line of five columns (institution, function, from, to,
# remuneration as an amount or a band), read with pypdf's layout mode, which
# keeps the columns where the header puts them. Only the Chamber's current
# members are kept (be_members, by the printed "Surname Firstname"): about 150
# of some 11,000 declarants. A list names no relative (it is the declarant's
# own offices). The file is read once per publication: a run that finds the
# same PDF linked keeps the rows it read (by URL), so a week costs one
# request; a new year's PDF is read in about four and a half minutes. (So a
# change to the parser reaches the store with the next publication, or when
# the source's rows are deleted; Argentina's files are kept the same way.)
#
# BRAZIL (source 'br-tse-bens'). The Câmara does not publish its members'
# asset declarations; the Tribunal Superior Eleitoral publishes every
# candidate's declared assets (bem_candidato_<year>.zip, Lei 9.504/97 art.
# 11 §1 IV) and the candidates (consulta_cand_<year>.zip) as open data on
# cdn.tse.jus.br (no robots.txt: a 404, no rules; dadosabertos.tse.jus.br's
# own API is disallowed and not used). The 2022 general election's files
# (5 MB and 4 MB) are read; candidates for federal deputy and senator are
# matched to br_members in office by their ballot name and state (unique
# matches only), and each declared asset is a row: the TSE's type as
# `category`, the description verbatim as `text`, the value as `paid`. The
# candidate file's personal fields (CPF, voter number, e-mail) are never read
# into a row. An asset described as held with a spouse is dropped whole (the
# family rule). Senators elected in 2018 have 2018 declarations, not read.
#
# ARGENTINA (source 'ar-ddjj'). National legislators' Declaraciones Juradas
# Patrimoniales Integrales are public (Ley 25.188 as amended by Ley 26.857);
# the Senate's own page lists who filed and points to the Oficina
# Anticorrupción, which publishes the public part as open data on
# datos.jus.gob.ar (robots.txt: Crawl-delay 10, /api/ disallowed, the dataset
# pages and downloads allowed). Two consolidated files of the latest year are
# read (21 October 2026: 2024, consolidated 22 December 2025): the
# declarations (totals of assets, debts and income) and their assets
# (bienes). The dataset's third file, the declarant's family group
# (grupo-familiar), is NEVER downloaded: a link naming "familiar" is refused
# by fam_link(). Rows are kept for national senators and deputies (cargo and
# organismo); senators are matched to ar_members (Senate roster) by name.
# Deputies keep their printed name: the Chamber's roster is read only on the
# Mini (hcdn.gob.ar), so they resolve when it is in the store. CUITs are never
# stored. www.hcdn.gob.ar and datos.hcdn.gob.ar are never fetched here.
#
# NOT BUILT, and why (21 October 2026):
#   * Italy: the Camera publishes each deputy's patrimonial and income
#     documents on the deputy's page as scanned tax returns and declarations,
#     with the spouse's and relatives' where they consented (Legge 441/1982):
#     no text layer, family parts not separable; not read. The Senate's site
#     refuses us (403).
#   * Poland: the oświadczenia majątkowe and the Rejestr Korzyści are on
#     www.sejm.gov.pl, whose robots.txt disallows everything for every agent
#     but Googlebot; the Sejm API carries neither.
#   * Croatia: the asset cards (imovinske kartice) are on
#     www.sukobinteresa.hr/hr/crm-core/contact/..., which robots.txt
#     disallows; the reusable export (registar_duznosnika.csv, open licence)
#     lists offices only, no declared interest.
#     (Revised 21 October 2026, package 8: the register of connected
#     companies, registar_povezana_drustva.csv, is read for the members' own
#     stakes; see below.)
#   * Mexico: the declaraciones patrimoniales are on senado.gob.mx and
#     diputados.gob.mx, which refuse UK connections (403, timeouts).
#   * The EP's Declarations of private interests: www.europarl.europa.eu's
#     WAF challenge (above).

def _stored(conn, cc, source, url=None):
    """Rows a source stored earlier (all, or one URL's), as interest dicts."""
    if not _has_table(conn, "mi_interests"):
        return []
    sql = ("SELECT member_key, member_ref, name, category, text, role, paid, start, end, declared, "
           "url FROM mi_interests WHERE cc=? AND source=?")
    args = [cc, source]
    if url:
        sql += " AND url=?"
        args.append(url)
    cols = ("member_key", "member_ref", "name", "category", "text", "role", "paid", "start", "end",
            "declared", "url")
    return [dict(zip(cols, r)) for r in conn.execute(sql, args)]


def _keys_by_name(conn, sql, fold_name=None):
    """{folded name: key} for names that are unique in the query's (key, name) rows."""
    got = {}
    try:
        rows = conn.execute(sql).fetchall()
    except sqlite3.Error:
        return {}
    for key, name in rows:
        n = (fold_name or _fold)(name)
        if n:
            got.setdefault(n, set()).add(str(key))
    return {k: next(iter(v)) for k, v in got.items() if len(v) == 1}


# The European Parliament ----------------------------------------------------------

EU_API = "https://data.europarl.europa.eu/api/v2/"
EU_DCI = (EU_API + "meps-declarations?filter-output=awareness-of-conflict&parliamentary-term={0}"
          "&format=application%2Fld%2Bjson&offset={1}&limit={2}")
EU_SITE = "https://data.europarl.europa.eu/"
EU_TERM = 10
EU_PAGE = 500
EU_SOURCE = "eu-dci"
EU_CATEGORY = "Declaration of awareness of a conflict of interest"


def _eu_role(capacity):
    """'def/ep-roles/RAPPORTEUR_SHADOW' -> 'Rapporteur shadow'."""
    word = (capacity or "").rsplit("/", 1)[-1].replace("_", " ").strip().lower()
    return word[:1].upper() + word[1:] if word else None


def parse_eu_dci(reply):
    """mi_interests rows for the declared conflicts in one page of
    /meps-declarations: the Member's own description, verbatim."""
    out = []
    for d in (reply or {}).get("data") or []:
        if d.get("awarenessOfConflict") is not True:
            continue
        text = d.get("conflictDescription")
        if isinstance(text, dict):
            text = text.get("en") or next(iter(text.values()), None)
        parts = [p for p in d.get("workHadParticipation") or []
                 if str(p.get("participation_role", "")).endswith("AUTHOR")] or \
            (d.get("workHadParticipation") or [])
        if not text or not parts:
            continue
        p = parts[0]
        person = ((p.get("had_participant_person") or [""])[0]).rsplit("/", 1)[-1] or None
        cap = p.get("inCapacityOf") or {}
        body = (cap.get("capacityOrganization") or "").rsplit("/", 1)[-1]
        role = ", ".join(x for x in (_eu_role(cap.get("capacityRole")), body,
                                      mi.clean(cap.get("capacityActivityLabel"))) if x)
        title = (d.get("title_dcterms") or {}).get("en") or ""
        bits = [b.strip() for b in title.split(" - ")]
        name = bits[1] if len(bits) > 2 else None
        url = None
        for e in d.get("is_realized_by") or []:
            for m in e.get("is_embodied_by") or []:
                if m.get("is_exemplified_by"):
                    url = EU_SITE + m["is_exemplified_by"].lstrip("/")
                    break
            if url:
                break
        out.append(mi.interest(member_key=person, member_ref=person, name=name,
                               category=EU_CATEGORY, text=text, role=role or None,
                               declared=d.get("document_date"), url=url))
    return keep(out)


# 25 October 2026 (Chris: "fix the 13 readers that stored nothing"). The EU
# weekly of 24 October stored no row: /meps-declarations answered HTTP 500 to
# the one page of 500 (twice), the FetchError ended fetch_eu, and with it the
# intergroups that src/member_intel.fetch_eu asks next. Probed through the
# guard on 25 October: the endpoint now fails a request at random, and the
# more records a page holds the likelier it fails (limit=1 mostly answers,
# limit=10 sometimes, limit=50 and up every time; the same offset answers on
# one try and 500s on the next). The filter returns only the declared
# conflicts (under 40 in term 10; offset 40 is an empty body, the API's "no
# more"). So pages are EU_PAGE (10) long; a page that still fails after the
# client's own retries is asked one record at a time, and a record that fails
# even then is skipped: the read is partial (full=False), last run's rows are
# kept beside this run's (by their PDF's address), and the log line counts
# the records not read. Only a run that reads nothing at all is a FetchError.
EU_PAGE = 10
EU_MAX_OFFSET = 2000       # a stop if the API ever ignores the filter (about 9,000 rows)
# A failing request costs up to half a minute with the client's retries, so
# the read has a budget: past it the rest is not asked, the read is partial
# and last run's rows are kept, as for a record that failed.
EU_DCI_BUDGET_S = 300


def _eu_dci_page(g, offset, limit):
    """One page of declared conflicts ([] past the end: an empty body)."""
    import json
    body = g.get_text(EU_DCI.format(EU_TERM, offset, limit), FEED,
                      "eu-dci-{0}-{1}".format(offset, limit), archive=False)
    if not (body or "").strip():
        return []
    return (json.loads(body) or {}).get("data") or []


def fetch_eu(conn, client, today, log=print, budget_s=None, **_):
    """The European Parliament's declared conflicts of interest (EP Open Data)."""
    import time
    from src.http import FetchError, RobotsRefused
    from src.robots_guard import guard
    g = guard(client, FEED)
    budget_s = EU_DCI_BUDGET_S if budget_s is None else budget_s
    started = time.monotonic()
    records, unread, offset, answered, last_exc = [], [], 0, 0, None
    while offset < EU_MAX_OFFSET:
        if answered and time.monotonic() - started > budget_s:
            unread.append(offset)          # the rest not asked: a partial read
            break
        # archive=False: a Member's own description could name a relative
        # (the family rule drops the row; the raw archive is published).
        try:
            page = _eu_dci_page(g, offset, EU_PAGE)
            answered += 1
        except RobotsRefused:
            raise
        except FetchError as exc:
            last_exc, page, end = exc, [], False
            for k in range(EU_PAGE):
                if time.monotonic() - started > budget_s:
                    unread.append(offset + k)
                    end = True             # out of time: the rest not asked
                    break
                try:
                    one = _eu_dci_page(g, offset + k, 1)
                    answered += 1
                except RobotsRefused:
                    raise
                except FetchError as exc1:
                    last_exc = exc1
                    unread.append(offset + k)
                    continue
                if not one:
                    end = True
                    break
                page += one
            records += page
            if end or unread[-EU_PAGE:] == list(range(offset, offset + EU_PAGE)):
                # the end, or not one record of ten answered: stop asking
                break
            offset += EU_PAGE
            continue
        records += page
        offset += EU_PAGE
        if len(page) < EU_PAGE:
            break
    if not answered:
        raise last_exc
    rows = parse_eu_dci({"data": records})
    kept = []
    if unread:
        seen = {r["url"] for r in rows}
        kept = [r for r in _stored(conn, "eu", EU_SOURCE) if r["url"] not in seen]
        rows += kept
    keys = mi.member_keys(conn, "SELECT person_id FROM eu_meps") or set()
    matched = len({r["member_key"] for r in rows if r["member_key"] in keys})
    log("  eu: {0} declared conflict(s) of interest in term {1}, {2} Member(s), {3} in eu_meps{4}; "
        "the Declarations of private interests are behind www.europarl.europa.eu's bot "
        "check: [gap]".format(len(rows), EU_TERM, len({r["member_key"] for r in rows}), matched,
                              "" if not unread else
                              "; {0} record(s) not read (the API answered HTTP 500), {1} row(s) "
                              "kept from the last run".format(len(unread), len(kept))))
    note = "term {0}: declared conflicts of interest; the DPI register is not reachable (WAF)".format(
        EU_TERM)
    if unread:
        note += "; {0} record(s) not read this run (HTTP 500)".format(len(unread))
    return {EU_SOURCE: ([], rows, not unread, note)}


# Portugal ---------------------------------------------------------------------------

PT_SITE = "https://www.parlamento.pt"
PT_RDH_LIST = PT_SITE + "/RegistoDeslocacoesHospitalidades/Paginas/ROfertasDHList.aspx"
PT_RDH = PT_SITE + "/RegistoDeslocacoesHospitalidades/Paginas/RDH.aspx?BID={0}&lg={1}"
PT_RDH_LINK = re.compile(r"RDH\.aspx\?BID=(\d+)&(?:amp;)?lg=([A-Z]+)")
PT_RDH_FIELD = re.compile(r'_rpt([A-Za-z]+)_ctl(\d+)_lbl([A-Za-z]+)"[^>]*>([^<]*)<')
PT_RDH_NAME = re.compile(r'_onome"[^>]*>\s*-?\s*([^<]+?)\s*<')
PT_RDH_KINDS = {"ofertas": "Ofertas", "hdeslocacoes": "Deslocações", "deslocacoes": "Deslocações",
                "hospitalidades": "Hospitalidades"}
PT_RDH_LABELS = (("Local", "Local"), ("Origem", "Origem"), ("Destino", "Destino"),
                 ("Ofertante", "Ofertante"), ("Entidade", "Entidade"), ("Duracao", "Duração"),
                 ("Representacao", "Representação"), ("Decisao", "Destino final"))
PT_SOURCE = "pt-ofertas"
PT_LEG = "XVII"


def pt_rdh_links(markup, leg=PT_LEG):
    """[BID] of the deputies the list page links for one legislature."""
    return list(dict.fromkeys(b for b, lg in PT_RDH_LINK.findall(markup or "") if lg == leg))


def parse_pt_rdh(markup, bid, url=None):
    """One deputy's gifts, travel and hospitality: a row per entry, the
    description as `text` with the register's other fields after it."""
    name = PT_RDH_NAME.search(markup or "")
    name = mi.clean(_html.unescape(name.group(1))) if name else None
    entries = {}
    for rpt, idx, label, value in PT_RDH_FIELD.findall(markup or ""):
        kind = PT_RDH_KINDS.get(rpt.lower())
        if not kind:
            continue
        entries.setdefault((kind, int(idx)), {})[label] = mi.clean(_html.unescape(value))
    out = []
    for (kind, _), f in sorted(entries.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        desc = f.get("Descricao") or f.get("Descrição") or f.get("Motivo")
        extra = ["{0}: {1}".format(word, f[lab]) for lab, word in PT_RDH_LABELS if f.get(lab)]
        text = "; ".join(x for x in [desc] + extra if x)
        if not text:
            continue
        out.append(mi.interest(member_key=str(bid), member_ref=str(bid), name=name, category=kind,
                               text=text, paid=f.get("Valor"), declared=f.get("Data"), url=url))
    return keep(out)


def fetch_pt(conn, client, today, log=print, **_):
    """Portugal's Registo de Ofertas, Deslocações e Hospitalidades."""
    from src.robots_guard import guard
    g = guard(client, FEED)
    bids = pt_rdh_links(g.get_text(PT_RDH_LIST, FEED, "pt-rdh-list", archive=False))
    keep_keys = mi.member_keys(conn, "SELECT cad_id FROM pt_members")
    rows = []
    for bid in bids:
        url = PT_RDH.format(bid, PT_LEG)
        rows += parse_pt_rdh(g.get_text(url, FEED, "pt-rdh-" + bid, archive=False), bid, url)
    for r in rows:
        if keep_keys is not None and r["member_key"] not in keep_keys:
            r["member_key"] = None
    log("  pt: {0} gift, travel or hospitality entr(ies) for {1} deputy(ies); the Registo de "
        "Interesses itself says 'disponível em breve': [gap]".format(len(rows), len(bids)))
    return {PT_SOURCE: ([], rows, True, "{0} deputies with entries in the {1} legislature; register "
                                        "of interests not yet published".format(len(bids), PT_LEG))}


# Belgium ----------------------------------------------------------------------------

BE_CCREK = "https://www.ccrek.be"
BE_MANDATES_PAGE = BE_CCREK + "/nl/mandaten/publicaties"
BE_MANDATES_LINK = re.compile(r'href="((?:https://www\.ccrek\.be)?/sites/default/files/PDF/'
                              r'(\d{8})_Mandatory(\d{4})\.pdf)"')
BE_SOURCE = "be-mandaten"
BE_COLUMNS = (("inst", "Instelling"), ("func", "Functie"), ("van", "Van - Du"),
              ("tot", "Tot - Au"), ("bez", "Bezoldiging"))
BE_FOOTER = re.compile(r"^\s*\d+/\d+\s*$")


def be_mandates_link(markup):
    """(pdf url, publication date, mandate year) of the newest full list, or None."""
    got = sorted(BE_MANDATES_LINK.findall(markup or ""), key=lambda x: (x[2], x[1]))
    if not got:
        return None
    path, pub, year = got[-1]
    return (path if path.startswith("http") else BE_CCREK + path,
            "{0}-{1}-{2}".format(pub[:4], pub[4:6], pub[6:]), year)


def _be_columns(header):
    cols = [(key, header.find(word)) for key, word in BE_COLUMNS]
    return cols if all(pos > 0 for _, pos in cols) else None


def parse_be_mandates(pages):
    """{printed name: [{'inst', 'func', 'van', 'tot', 'bez'}]} from the
    Court of Audit's list, one layout-mode text per page."""
    out, name, cur, cols = {}, None, None, None
    for page in pages:
        lines = (page or "").splitlines()
        for ln in lines:
            if "Naam - Nom" in ln and "Instelling" in ln:
                cols = _be_columns(ln) or cols
                continue
            if not cols or not ln.strip() or BE_FOOTER.match(ln) or ln.strip() == "Rémunération":
                if not ln.strip():
                    cur = None if cur is None or cur.get("bez") else cur
                continue
            chunks = [(m.start(), m.group(0).strip()) for m in re.finditer(r"\S+(?: \S+)*", ln)]
            if chunks and chunks[0][0] < cols[0][1] - 3:
                if len(chunks) == 1:          # a declarant's name line
                    name = chunks[0][1]
                    out.setdefault(name, [])
                    cur = None
                continue
            if name is None:
                continue
            got = {}
            for start, text in chunks:
                key = None
                for k, pos in cols:
                    if start >= pos - 3:
                        key = k
                got.setdefault(key or "inst", []).append(text)
            got = {k: " ".join(v) for k, v in got.items()}
            if got.get("bez") or cur is None:
                cur = {"inst": got.get("inst", ""), "func": got.get("func", ""),
                       "van": got.get("van"), "tot": got.get("tot"), "bez": got.get("bez")}
                out[name].append(cur)
            else:
                for k in ("inst", "func"):
                    if got.get(k):
                        cur[k] = (cur[k] + " " + got[k]).strip()
    return out


def be_rows(mandates, keys, url=None, published=None, year=None):
    """mi_interests rows for the current Chamber members among the declarants."""
    out = []
    for printed, items in mandates.items():
        key = keys.get(_fold(printed))
        if not key:
            continue
        for it in items:
            text = ", ".join(x for x in (it["func"], it["inst"]) if x)
            if not text:
                continue
            # The dates go in `role`, as the list prints them: a mandate with a
            # start and no end in a past year's list is not known to run "now".
            when = " ".join(x for x in ("van {0}".format(it["van"]) if it.get("van") else None,
                                        "tot {0}".format(it["tot"]) if it.get("tot") else None) if x)
            out.append(mi.interest(member_key=key, member_ref=key, name=printed,
                                   category="Mandaten, ambten en beroepen {0}".format(year or ""),
                                   text=text, role=when or None, paid=it.get("bez"),
                                   declared=published, url=url))
    return keep(out)


def pdf_layout_pages(raw, budget_s=None):
    """Every page's layout-mode text (pypdf), or None past the budget."""
    import time
    import pypdf
    started = time.monotonic()
    reader = pypdf.PdfReader(io.BytesIO(raw))
    out = []
    for p in reader.pages:
        if budget_s and time.monotonic() - started > budget_s:
            return None
        out.append(p.extract_text(extraction_mode="layout") or "")
    return out


def fetch_be(conn, client, today, log=print, budget_s=900, **_):
    """Belgium: the Court of Audit's lists of mandates, for current Chamber members."""
    from src.robots_guard import guard
    g = guard(client, FEED)
    link = be_mandates_link(g.get_text(BE_MANDATES_PAGE, FEED, "be-mandaten-page", archive=False))
    if not link:
        raise ValueError("the Court of Audit's publications page links no list of mandates")
    url, published, year = link
    keys = _keys_by_name(conn, "SELECT member_key, name FROM be_members WHERE current = 1")
    old = _stored(conn, "be", BE_SOURCE, url)
    if old:
        log("  be: the {0} list of mandates (published {1}) read before: {2} row(s) kept".format(
            year, published, len(old)))
        return {BE_SOURCE: ([], old, True, "mandates {0}, published {1}".format(year, published))}
    # archive=False: 91 MB, and the raw archive is published.
    pages = pdf_layout_pages(g.get_bytes(url, FEED, "be-mandaten-pdf", archive=False, timeout=600),
                             budget_s=budget_s)
    if pages is None:
        raise ValueError("the list of mandates was not read within {0} s".format(budget_s))
    rows = be_rows(parse_be_mandates(pages), keys, url, published, year)
    log("  be: {0} mandate(s) of {1} current Chamber member(s) from the {2} list ({3} pages, "
        "published {4})".format(len(rows), len({r["member_key"] for r in rows}), year, len(pages),
                                published))
    if not rows:
        raise ValueError("no current Chamber member found in the list of mandates")
    return {BE_SOURCE: ([], rows, True, "mandates {0}, published {1}".format(year, published))}


# Brazil -------------------------------------------------------------------------------

BR_TSE = "https://cdn.tse.jus.br/estatistica/sead/odsele/{0}/{0}_{1}.zip"
BR_TSE_YEAR = 2022
BR_SOURCE = "br-tse-bens"
BR_CARGOS = {"6": "camara", "5": "senado"}       # DEPUTADO FEDERAL, SENADOR


def _tse_rows(raw, stem):
    """The national file's rows (dicts) from a TSE zip: <stem>_BRASIL.csv."""
    import csv
    import zipfile
    z = zipfile.ZipFile(io.BytesIO(raw))
    name = next((n for n in z.namelist() if n.endswith("_BRASIL.csv")), None)
    if not name:
        raise ValueError("no national file in " + stem)
    text = z.read(name).decode("latin-1")
    return list(csv.DictReader(io.StringIO(text), delimiter=";"))


def br_candidates(rows, members):
    """{SQ_CANDIDATO: (member_key, printed name)} for candidates to the Câmara
    or the Senate matched to one member in office by ballot name and state.
    `members` is {(chamber, folded name, uf): member_key}. Only the name,
    state and office are read; the file's personal fields never leave it."""
    seen = {}
    for r in rows:
        chamber = BR_CARGOS.get(str(r.get("CD_CARGO")))
        if not chamber:
            continue
        for field in ("NM_URNA_CANDIDATO", "NM_CANDIDATO"):
            k = (chamber, _fold(r.get(field)), (r.get("SG_UF") or "").upper())
            if k in members:
                seen.setdefault(k, set()).add((r.get("SQ_CANDIDATO"), r.get("NM_URNA_CANDIDATO")))
                break
    return {next(iter(v))[0]: (members[k], next(iter(v))[1]) for k, v in seen.items() if len(v) == 1}


def br_bens_rows(rows, cands, url=None, year=BR_TSE_YEAR):
    out = []
    for r in rows:
        got = cands.get(r.get("SQ_CANDIDATO"))
        if not got:
            continue
        value = (r.get("VR_BEM_CANDIDATO") or "").strip()
        out.append(mi.interest(member_key=got[0], member_ref=r.get("SQ_CANDIDATO"), name=got[1],
                               category=(r.get("DS_TIPO_BEM_CANDIDATO") or "").strip().capitalize(),
                               text=r.get("DS_BEM_CANDIDATO"), paid=_money(value, "R$"),
                               declared=str(year), url=url))
    return keep(out)


def br_members(conn):
    got = {}
    try:
        rows = conn.execute("SELECT member_key, chamber, name, uf FROM br_members "
                            "WHERE in_office = 1").fetchall()
    except sqlite3.Error:
        return {}
    for key, chamber, name, uf in rows:
        got.setdefault((chamber, _fold(name), (uf or "").upper()), set()).add(key)
    return {k: next(iter(v)) for k, v in got.items() if len(v) == 1}


def fetch_br(conn, client, today, log=print, **_):
    """Brazil: the TSE's 2022 candidates' declared assets, for members in office."""
    from src.robots_guard import guard
    g = guard(client, FEED)
    members = br_members(conn)
    if not members:
        raise ValueError("no Brazilian member in office in the store")
    cands = br_candidates(_tse_rows(g.get_bytes(BR_TSE.format("consulta_cand", BR_TSE_YEAR), FEED,
                                                "br-tse-cand", archive=False, timeout=300),
                                    "consulta_cand"), members)
    url = BR_TSE.format("bem_candidato", BR_TSE_YEAR)
    rows = br_bens_rows(_tse_rows(g.get_bytes(url, FEED, "br-tse-bens", archive=False, timeout=300),
                                  "bem_candidato"), cands, url)
    log("  br: {0} declared asset(s) of {1} member(s) in office from the TSE's {2} candidate "
        "files ({3} of {4} members matched)".format(len(rows), len({r["member_key"] for r in rows}),
                                                    BR_TSE_YEAR, len(cands), len(members)))
    return {BR_SOURCE: ([], rows, True, "TSE {0} candidates' declared assets".format(BR_TSE_YEAR))}


# Argentina -----------------------------------------------------------------------------

AR_DATASET = "https://datos.jus.gob.ar/dataset/declaraciones-juradas-patrimoniales-integrales"
AR_LINK = re.compile(r'href="(https://datos\.jus\.gob\.ar/dataset/[^"]+/download/'
                     r'declaraciones-juradas-(?:(bienes)-)?(\d{4})-consolidado[^"]*\.csv)"')
AR_SOURCE = "ar-ddjj"
AR_BODIES = {"HONORABLE SENADO DE LA NACION": "senado",
             "HONORABLE CAMARA DE DIPUTADOS DE LA NACION": "diputados"}
AR_CARGO = re.compile(r"^(senador|senadora|diputad[oa])\b", re.I)


def fam_link(url):
    """True for a link to the family group's file: never downloaded."""
    return "familiar" in (url or "").lower()


def ar_links(markup):
    """(year, declarations csv, assets csv) of the newest consolidated year."""
    got = {}
    for url, kind, year in AR_LINK.findall(markup or ""):
        if fam_link(url):
            continue
        got.setdefault(year, {})[kind or "ddjj"] = _html.unescape(url)
    years = sorted(y for y, v in got.items() if "ddjj" in v and "bienes" in v)
    if not years:
        return None
    y = years[-1]
    return y, got[y]["ddjj"], got[y]["bienes"]


def _money(value, unit):
    """'50850000.00' or '852500,00' -> '<unit> 50.850.000,00'; empty -> None."""
    v = (value or "").strip()
    m = re.match(r"^(-?\d+)(?:[.,](\d{1,2}))?$", v)
    if not m:
        return "{0} {1}".format(unit, v) if v else None
    return "{0} {1},{2}".format(unit, "{0:,}".format(int(m.group(1))).replace(",", "."),
                                (m.group(2) or "00").ljust(2, "0"))


def _ars(value):
    """'207344565-45' (the OA's decimal mark) -> 'ARS 207.344.565,45'; '-00' -> None."""
    v = (value or "").strip()
    m = re.match(r"^(-?\d*)-(\d{2})$", v)
    if not m or not m.group(1).strip("-0"):
        return None
    whole = int(m.group(1))
    return "ARS {0},{1}".format("{0:,}".format(whole).replace(",", "."), m.group(2))


def ar_declarants(rows):
    """{dj_id: (printed name, chamber, type, year)} for national legislators."""
    out = {}
    for r in rows:
        body = AR_BODIES.get((r.get("organismo") or "").strip())
        if not body or not AR_CARGO.match((r.get("cargo") or "").strip()):
            continue
        out[r.get("dj_id")] = (mi.clean(r.get("funcionario_apellido_nombre")), body,
                               mi.clean(r.get("tipo_declaracion_jurada_descripcion")),
                               r.get("anio"))
    return out


def ar_rows(decl_rows, asset_rows, keys, url=None, assets_url=None):
    """One summary row per legislator's declaration and one row per asset at
    its closing date (periodo 'C'; the opening 'I' for an initial
    declaration), the member's own only (the family file is never read)."""
    who = ar_declarants(decl_rows)
    out = []
    for r in decl_rows:
        got = who.get(r.get("dj_id"))
        if not got:
            continue
        name, body, kind, year = got
        key = keys.get(_fold(name)) if body == "senado" else None
        if kind.lower() == "inicial":     # an initial declaration states the opening position
            bits = [("Bienes al inicio", _ars(r.get("total_bienes_inicio"))),
                    ("deudas al inicio", _ars(r.get("deudas_inicio")))]
        else:
            bits = [("Bienes al cierre", _ars(r.get("total_bienes_final"))),
                    ("deudas al cierre", _ars(r.get("total_deudas_final"))),
                    ("ingresos netos", _ars(r.get("total_ingreso_neto_c1234")))]
        text = "; ".join("{0}: {1}".format(a, b) for a, b in bits if b) or "Sin importes declarados"
        out.append(mi.interest(member_key=key, member_ref=r.get("dj_id"), name=name,
                               category="Declaración jurada patrimonial integral {0} ({1})".format(
                                   year, kind), text=text, role=mi.clean(r.get("cargo")),
                               declared=year, url=url))
    for r in asset_rows:
        got = who.get(r.get("dj_id"))
        if not got:
            continue
        name, body, kind, year = got
        # The closing position ('C'); an initial declaration has only the opening ('I').
        want = "I" if kind.lower() == "inicial" else "C"
        if (r.get("periodo_inicio_cierre") or "").strip().upper() != want:
            continue
        key = keys.get(_fold(name)) if body == "senado" else None
        r = {k.strip(): v for k, v in r.items() if k}
        share = (r.get("bien_titularidad") or "").strip()
        role = "; ".join(x for x in (
            "origen: {0}".format(mi.clean(r.get("bien_origen_fondos"))) if r.get("bien_origen_fondos") else None,
            "titularidad: {0}%".format(share) if share else None) if x)
        amount = (r.get("bien_importe") or "").strip()
        out.append(mi.interest(member_key=key, member_ref=r.get("dj_id"), name=name,
                               category=mi.clean(r.get("bien_tipo")).capitalize() or "Bien",
                               text=r.get("bien_descripcion"), role=role or None,
                               paid=_money(amount, "ARS"),
                               declared=year, url=assets_url))
    return keep(out)


def ar_keys(conn):
    """{folded 'SURNAME NAME': member_key} for the Senate roster (ar_members)."""
    return _keys_by_name(conn, "SELECT member_key, replace(name, ',', '') FROM ar_members "
                               "WHERE chamber = 'senado'")


def fetch_ar(conn, client, today, log=print, **_):
    """Argentina: the Oficina Anticorrupción's consolidated declarations,
    national legislators only; the family group's file is never read."""
    import csv
    from src.robots_guard import guard
    g = guard(client, FEED)
    links = ar_links(g.get_text(AR_DATASET, FEED, "ar-ddjj-dataset", archive=False))
    if not links:
        raise ValueError("the OA dataset page links no consolidated declarations")
    year, url, assets_url = links
    if fam_link(url) or fam_link(assets_url):          # belt and braces: never the family file
        raise ValueError("refusing a family-group file")
    old = _stored(conn, "ar", AR_SOURCE, url)
    if old:
        old += _stored(conn, "ar", AR_SOURCE, assets_url)
        log("  ar: the OA's {0} declarations read before: {1} row(s) kept".format(year, len(old)))
        return {AR_SOURCE: ([], old, True, "OA consolidated {0}".format(year))}

    def table(u, slug, wanted=None):
        # Streamed: the assets file is about 180 MB, a million rows, of which
        # only the legislators' are kept.
        raw = g.get_bytes(u, FEED, slug, archive=False, timeout=1800)
        reader = csv.DictReader(io.TextIOWrapper(io.BytesIO(raw), encoding="utf-8-sig",
                                                 errors="replace", newline=""))
        return [r for r in reader if wanted is None or r.get("dj_id") in wanted]

    decl = table(url, "ar-ddjj")
    assets = table(assets_url, "ar-ddjj-bienes", wanted=set(ar_declarants(decl)))
    rows = ar_rows(decl, assets, ar_keys(conn), url, assets_url)
    who = ar_declarants(decl)
    log("  ar: {0} row(s) from {1} declaration(s) of national legislators ({2} senators, {3} "
        "deputies) in the OA's {4} file; {5} senator(s) matched".format(
            len(rows), len(who), sum(1 for v in who.values() if v[1] == "senado"),
            sum(1 for v in who.values() if v[1] == "diputados"), year,
            len({r["member_key"] for r in rows if r["member_key"]})))
    return {AR_SOURCE: ([], rows, True, "OA consolidated {0}".format(year))}


# --- UK-parity package 8 (21 October 2026, branch groups-registers-more) ------------
#
# CROATIA (source 'hr-povezana-drustva'). The Commission for the Resolution of
# Conflicts of Interest (Povjerenstvo za odlučivanje o sukobu interesa)
# publishes its registers as open data (Croatian open licence) on
# www.sukobinteresa.hr/export/ (robots.txt allows /export/, Crawl-delay 10
# honoured by the guard): registar_duznosnika.csv (officials and their
# offices only, no declared interest; not read) and
# registar_povezana_drustva.csv, the register of companies connected with an
# official (Article 17 of the Act on the Prevention of Conflicts of Interest:
# a company in which the official, or a family member, holds a stake, and
# which may not then contract with the official's body), 62 rows on 21
# October 2026. Its column Vlasništvo says whose the stake is: 'Osobno' (the
# official's own) or 'Član obitelji' (a family member's). Only 'Osobno' rows
# are ever stored (the family rule, applied before a row exists), and only
# for officials whose office is in the Hrvatski sabor; the company's OIB is
# not stored. One request. Members are matched to hr_members by "Surname,
# Given" (unique matches only). The asset cards (imovinske kartice) stay a
# gap: /hr/crm-core/contact/ is disallowed by robots.txt.

HR_CONNECTED = "https://www.sukobinteresa.hr/export/registar_povezana_drustva.csv"
HR_SOURCE = "hr-povezana-drustva"
HR_CATEGORY = "Povezana društva (registar Povjerenstva za odlučivanje o sukobu interesa)"


def parse_hr_connected(raw, keys=None):
    """mi_interests rows from registar_povezana_drustva.csv: Sabor members'
    OWN stakes only ('Osobno'); a family member's ('Član obitelji') never."""
    import csv
    text = raw.decode("utf-8-sig", errors="replace") if isinstance(raw, bytes) else raw
    out = []
    for row in csv.reader(io.StringIO(text), delimiter=";"):
        if len(row) < 6 or row[0] == "Ime":
            continue
        given, surname, company, _oib, whose = (mi.clean(x) for x in row[:5])
        bodies = [mi.clean(x) for x in row[5:] if mi.clean(x)]
        if whose.lower() != "osobno" or "Hrvatski sabor" not in bodies:
            continue
        printed = "{0}, {1}".format(surname, given)
        key = (keys or {}).get(_fold(printed))
        out.append(mi.interest(member_key=key, member_ref=key, name=printed,
                               category=HR_CATEGORY, text=company, role="Osobno",
                               url=HR_CONNECTED))
    return keep(out)


def fetch_hr(conn, client, today, log=print, **_):
    """Croatia: companies connected with Sabor members (their own stakes)."""
    from src.robots_guard import guard
    raw = guard(client, FEED).get_bytes(HR_CONNECTED, FEED, "hr-povezana-drustva", archive=False)
    keys = _keys_by_name(conn, "SELECT slug, name FROM hr_members")
    rows = parse_hr_connected(raw, keys)
    log("  hr: {0} connected compan(y/ies) of Sabor members (own stakes), {1} matched; the "
        "asset cards are disallowed by robots.txt: [gap]".format(
            len(rows), sum(1 for r in rows if r["member_key"])))
    return {HR_SOURCE: ([], rows, True, "own stakes only; asset cards not readable (robots.txt)")}


# HUNGARY (source 'hu-vagyonnyilatkozat'). Members of the Országgyűlés file a
# declaration of assets, income and economic interests (Act XXXVI of 2012,
# Annex 1) on taking their seat and every year; the declarations of a
# spouse, partner or child living with the member are lodged with the
# immunity committee and NOT published (the form says, for the published
# one, "Csak a saját személyére vonatkozó adatokat töltse ki!": only the
# declarant's own data). The House publishes the members' own declarations
# as searchable PDFs, one per period, on www.parlament.hu
# (/keresheto-vagyonnyilatkozatok-kepv links them; robots.txt allows
# everything; asked through the guard): on 21 October 2026 the newest is
# /documents/d/guest/kepviselok_20260919, the declarations made for the new
# term between 9 May and 25 August 2026 (22 MB, 3,933 pages, 371
# declarations). Only Part C is read, the GAZDASÁGI ÉRDEKELTSÉGI NYILATKOZAT
# (the register-of-interests part):
#   I.  memberships, offices and activities in companies and statutory bodies
#       (and trusteeships), with the income band (díjazás nélküli, or
#       jövedelmi kategória 1 to 5);
#   II. interests in companies that may bear on public policy, or a
#       controlling ownership share (the share as printed).
# Parts A (property, vehicles, savings, debts) and B (income) are not read.
# One row per item: the company or body and the member's position in it as
# `text`, the section as `category`, the income band as `paid`, the share as
# `role`, the declaration's "Vagyoni állapot" date as `declared`, the PDF as
# `url`. Each member keeps their latest declaration in the files read (an
# amended one, "Módosított dokumentum", replaces the original of the same
# date). Any item naming a relative is dropped (family_entry, with Hungarian
# words since this day). Members are matched to hu_members by name (a
# leading "Dr." aside; unique matches only). A PDF is read once (stamped in
# mi_downloads): later weeks keep its rows by URL, so a week costs one
# request until a new period's PDF is linked. Obligations arising from 26
# August 2026 are filed in the new eVNYR system (vagyonnyilatkozat-pub.
# parlament.hu, a daily CSV); no member had filed there on 21 October 2026,
# so it is not read yet (a [gap] line names it).

HU_SITE = "https://www.parlament.hu"
HU_LIST = HU_SITE + "/keresheto-vagyonnyilatkozatok-kepv"
HU_SOURCE = "hu-vagyonnyilatkozat"
HU_TERM_START = "2026-05-09"
HU_LINK = re.compile(r'href="(/documents/d/guest/kepviselok_[^"]+)"[^>]*>([^<]+)<')
HU_MONTHS = {m: i for i, m in enumerate(
    ("január", "február", "március", "április", "május", "június", "július", "augusztus",
     "szeptember", "október", "november", "december"), 1)}
HU_FROM = re.compile(r"(\d{4})\.\s*(" + "|".join(HU_MONTHS) + r")\s+(\d{1,2})")
HU_NAME = re.compile(r"2\.\s*A nyilatkozatot adó neve:\s*(.+)")
HU_STATE = re.compile(r"Vagyoni állapot:\s*\((\d{4})\.(\d{2})\.(\d{2})\.?\)\s*,?\s*(Módosított)?")
HU_PART_C = "GAZDASÁGI ÉRDEKELTSÉGI NYILATKOZAT"
HU_SECTION_II = re.compile(r"^II\.\s*A nyilatkozatot adónak")
HU_END = re.compile(r"^(Kelt:|Jelen nyilatkozat)")
HU_SKIP = re.compile(r"^(\d{2} (Gazdálkodó|Az alábbiak)|[ab]\) A gazdálkodó|[ab]\) A gazdasági|"
                     r"[ab]\) Tagság|[ab]\) Az érdekeltség|szervezet, ideértve|- \d+ -|"
                     r"Vagyoni állapot|<<<PAGE>>>|C\) rész|GAZDASÁGI ÉRDEKELTSÉGI|"
                     r"I\. A nyilatkozatot adónak|jogszabály által létrehozott|tiszteletbeli tagságot|"
                     r"fennálló vagyonrendelői|Jövedelmi kategóriák|vagyonrendelői, vagyonkezelői|"
                     r"illetve kedvezményezetti|Díjazás$|nélküli 1 2 3 4 5|gazdasági társaságban, amely|"
                     r"kérdésekre, illetve|biztosít\(anak\)|kapcsolatos$|kérdésekre esetleg|"
                     r"befolyást gyakorló|érdekeltség vagy|gazdasági társaság17|Meghatározó$|"
                     r"befolyást biztosító|tulajdoni$|érdekeltség aránya)")
HU_ITEM = re.compile(r"^(\d{1,2})\.\s+(.*)$")
HU_EMPTY = ("-----", "-", "")


def hu_links(markup, since=HU_TERM_START):
    """[(url, label)] of the members' searchable declaration PDFs whose period
    starts on or after `since` (the current term)."""
    out = []
    for path, label in HU_LINK.findall(markup or ""):
        m = HU_FROM.search(label)
        if not m:
            continue
        start = "{0}-{1:02d}-{2:02d}".format(m.group(1), HU_MONTHS[m.group(2)], int(m.group(3)))
        if start >= since:
            out.append((HU_SITE + path, mi.clean(_html.unescape(label))))
    return out


def _hu_columns(text, share=False):
    """'ERD CONDITOR SRL. TULAJDONOS 100 % X ----- ----- ----- ----- -----' ->
    (text, share, band): the six income columns (no pay, bands 1-5) read off
    the end, and in section II the share before them."""
    toks = text.split()
    if len(toks) < 6:
        return text, None, None
    cols, rest = toks[-6:], toks[:-6]
    if sum(1 for c in cols if c in HU_EMPTY) < 4:
        return text, None, None
    band = None
    for i, c in enumerate(cols):
        if c not in HU_EMPTY:
            band = "díjazás nélkül" if i == 0 else "jövedelmi kategória {0}".format(i)
    stake = None
    if share and rest:
        m = re.search(r"(\d+(?:[.,]\d+)?\s*%|-----)$", " ".join(rest))
        if m:
            stake = None if m.group(1) == "-----" else m.group(1).replace(" ", "")
            rest = " ".join(rest)[:m.start()].split()
    return " ".join(rest), stake, band


def parse_hu_part_c(lines):
    """[(section, text, share, band)] from the lines of one Part C."""
    out, section, item = [], "I", None

    def flush():
        if item is not None:
            text, stake, band = _hu_columns(mi.clean(" ".join(item)), share=(section == "II"))
            if text.strip("- ") and text not in HU_EMPTY:
                out.append((section, text, stake, band))
    for l in lines:
        l = l.strip()
        if HU_END.match(l):
            break
        if HU_SECTION_II.match(l):
            flush()
            section, item = "II", None
            continue
        if not l or HU_SKIP.match(l):
            continue
        m = HU_ITEM.match(l)
        if m:
            flush()
            item = [m.group(2)]
        elif item is not None:
            item.append(l)
    flush()
    return out


HU_CATEGORIES = {"I": "C) I. Tagság, tisztség, tevékenység (gazdálkodó szervezet, testület)",
                 "II": "C) II. Gazdasági érdekeltség, meghatározó befolyást biztosító "
                       "tulajdoni érdekeltség"}


def parse_hu_declarations(text, url=None):
    """{folded name: (printed name, declared, amended, rows)}: each declarant's
    latest declaration in one PDF's text, Part C only."""
    out = {}
    lines = (text or "").splitlines()
    starts = [(i, mi.clean(m.group(1))) for i, l in enumerate(lines)
              for m in [HU_NAME.search(l)] if m]
    for n, (at, name) in enumerate(starts):
        end = starts[n + 1][0] if n + 1 < len(starts) else len(lines)
        block = lines[at:end]
        state = next((m for l in block for m in [HU_STATE.search(l)] if m), None)
        declared = "{0}-{1}-{2}".format(*state.groups()[:3]) if state else None
        amended = bool(state and state.group(4))
        c = next((i for i, l in enumerate(block) if HU_PART_C in l), None)
        items = parse_hu_part_c(block[c + 1:]) if c is not None else []
        rows = keep([mi.interest(name=name, category=HU_CATEGORIES[s], text=t, role=stake,
                                 paid=band, declared=declared, url=url)
                     for s, t, stake, band in items])
        key = hu_fold(name)
        old = out.get(key)
        if old is None or (declared or "", amended) >= (old[1] or "", old[2]):
            out[key] = (name, declared, amended, rows)
    return out


def hu_fold(name):
    return _fold(re.sub(r"^\s*dr\b\.?\s*", "", name or "", flags=re.I))


def hu_member_keys(conn):
    """[(member_id, frozenset of folded name words)] for sitting members."""
    try:
        rows = conn.execute("SELECT member_id, name FROM hu_members WHERE current=1").fetchall()
    except sqlite3.Error:
        return []
    return [(str(k), frozenset(hu_fold(n).split())) for k, n in rows if n]


def hu_match(members, printed):
    """The sitting member a declarant is: the same words, or (a declarant's
    full name with a second given name, 'Melléthei-Barna Márton Ádám') every
    word of exactly one member's name; else None."""
    words = frozenset(hu_fold(printed).split())
    same = [k for k, w in members if w == words]
    if len(same) == 1:
        return same[0]
    within = [k for k, w in members if len(w) >= 2 and w <= words]
    return within[0] if len(within) == 1 else None


def fetch_hu(conn, client, today, log=print, budget_s=1200, **_):
    """Hungary: Part C of the members' own declarations (the searchable PDFs)."""
    from src.robots_guard import guard
    g = guard(client, FEED)
    links = hu_links(g.get_text(HU_LIST, FEED, "hu-vagyonnyilatkozat-lista"))
    if not links:
        raise ValueError("the searchable declarations page links no PDF for this term")
    members = hu_member_keys(conn)
    best, read, kept = {}, 0, 0
    for url, _label in links:
        done = mi.download_row(conn, url) if _has_table(conn, "mi_downloads") else None
        if done and done[4]:
            got = {}
            for r in keep(_stored(conn, "hu", HU_SOURCE, url)):
                k = hu_fold(r["name"])
                got.setdefault(k, (r["name"], r["declared"], False, []))[3].append(r)
            kept += 1
        else:
            raw = g.get_bytes(url, FEED, "hu-" + url.rsplit("/", 1)[-1], archive=False,
                              timeout=900)
            got = parse_hu_declarations(pdf_text(raw), url)
            mi.record_download(conn, url, today, fetched=True)
            read += 1
        for k, v in got.items():
            if k not in best or (v[1] or "") >= (best[k][1] or ""):
                best[k] = v
    rows = []
    for k, (name, _declared, _amended, items) in best.items():
        key = hu_match(members, name)
        if members and not key:
            continue                          # not a sitting member (a closing declaration)
        for r in items:
            r = dict(r, member_key=key, member_ref=key)
            rows.append(r)
    log("  hu: {0} Part C item(s) of {1} member(s) ({2} matched) from {3} PDF(s) ({4} read now, "
        "{5} kept); eVNYR filings from 26 August 2026 not read yet: [gap]".format(
            len(rows), len({r['name'] for r in rows}), len({r['member_key'] for r in rows
                                                             if r['member_key']}),
            len(links), read, kept))
    return {HU_SOURCE: ([], rows, True, "Part C (economic interests) of the members' own "
                                        "declarations, term from 9 May 2026")}


# CHILE (source 'cl-infoprobidad'). Members of Congress file a Declaración de
# Intereses y Patrimonio (Ley 20.880) on taking office, every March and on
# leaving; InfoProbidad (www.infoprobidad.cl, the Consejo para la
# Transparencia and the Contraloría; CC BY 4.0; robots.txt a 404, no rules;
# asked through the guard) publishes each one. Its list page
# (/Home/Listado, about 40 MB) embeds the index of every declaration of
# every official (`var datos = [...]`, 120,188 on 21 October 2026); the
# legislators' are those of the CAMARA DE DIPUTADOS (cargo DIPUTADO/DA) and
# the SENADO (SENADOR(A)). Each member's latest declaration since the new
# Congress took office (11 March 2026) is read from its page
# (/Declaracion/Declaracion?ID=<id>), the "Declaración completa" only, and
# only these sections, each a table of label/value pairs per item:
#   Actividades en que haya participado en los últimos 12 meses;
#   Actividades que realiza o en que participa a la fecha de la declaración;
#   Comunidades, sociedades, empresas (en Chile and en el extranjero);
#   Otras Fuentes de conflicto de intereses.
# NEVER read: the spouse's or civil partner's sections ("Datos del / la
# Cónyuge o Conviviente Civil", "Actividades que realiza o participa el/la
# cónyuge ...", every div-declaracion-dependiente), the "Red Familiar
# Declarada", the summary's "declaraciones dependientes" panel, the
# declarant's civil status and marital property regime, and the assets
# (property, vehicles, savings, debts). A RUT (a tax id) is never stored, nor
# a value the declarant marked RESERVADO; an item naming a relative is
# dropped (family_entry). The bulk catalogues on datos.cplt.cl answer 403 to
# us: not used. A declaration already read is not asked again (its rows are
# kept by URL; mi_downloads stamps it): after the first run, a week costs the
# list page and the new declarations.

CL_SITE = "https://www.infoprobidad.cl"
CL_LIST = CL_SITE + "/Home/Listado"
CL_DECL = CL_SITE + "/Declaracion/Declaracion?ID={0}"
CL_SOURCE = "cl-infoprobidad"
CL_SINCE = "2026-03-11"
CL_BODIES = {"CAMARA DE DIPUTADOS": "DIPUTADO/DA", "SENADO": "SENADOR(A)"}
CL_SECTIONS = ("Actividades en que haya participado en los últimos 12 meses",
               "Actividades que realiza o en que participa a la fecha de la declaración",
               "Comunidades, sociedades, empresas",
               "Comunidades, sociedades, empresas en el extranjero",
               "Otras Fuentes de conflicto de intereses")
CL_NOT = re.compile(r"(?i)c[óo]nyuge|conviviente|dependiente|familiar|pariente")
CL_DROP_FIELD = re.compile(r"(?i)^r\.?\s*u\.?\s*t\b|estado civil|r[ée]gimen patrimonial")
CL_PARENT = re.compile(r"(?i)\b(madre|padre|pap[áa]|mam[áa]|familia\w*|afinidad)\b")
CL_EMPTY = re.compile(r"(?i)^(no tiene informaci[óo]n declarada.*|reservado|-+|)$")


def cl_index(markup, since=CL_SINCE):
    """{(nombres, paterno, materno): latest legislator declaration (dict)} from
    the list page's embedded index, declarations since `since` only."""
    import json
    i = (markup or "").find("var datos")
    i = markup.find("[", i) if i >= 0 else -1
    if i < 0:
        return {}
    data, _ = json.JSONDecoder().raw_decode(markup[i:])
    out = {}
    for d in data:
        if CL_BODIES.get(d.get("ServicioEntidad")) != d.get("Cargo"):
            continue
        if (d.get("FechaDeclaracion") or "") < since:
            continue
        who = tuple(mi.clean(d.get(k)) for k in ("Nombres", "ApellidoPaterno", "ApellidoMaterno"))
        if who not in out or d["FechaDeclaracion"] > out[who]["FechaDeclaracion"]:
            out[who] = d
    return out


def _cl_cells(row):
    return [_html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", c))).strip()
            for c in re.findall(r"(?s)<td[^>]*>(.*?)</td>", row)]


def _drop_divs(markup, opener):
    """`markup` without each <div> `opener` matches, its nested divs included."""
    tag = re.compile(r"<div\b|</div>")
    while True:
        m = opener.search(markup)
        if not m:
            return markup
        depth, pos, end = 1, m.end(), len(markup)
        for t in tag.finditer(markup, m.end()):
            depth += 1 if t.group(0) == "<div" else -1
            if depth == 0:
                end = t.end()
                break
        markup = markup[:m.start()] + markup[end:]


def parse_cl_declaration(markup, name=None, declared=None, url=None):
    """mi_interests rows from one declaration page: the declarant's own
    activities, companies and other sources of conflict."""
    st = (markup or "").find("Declaración completa de")
    if st < 0:
        return []
    en = markup.find("<script", st)
    full = markup[st:en if en > 0 else None]
    # Every dependant's block goes first, whatever its headings say.
    full = _drop_divs(full, re.compile(r'<div[^>]*class="[^"]*(?:dependiente|red-familiar)[^"]*"[^>]*>'))
    parts = re.split(r"<h3>([^<]+)</h3>", full)
    out = []
    for head, body in zip(parts[1::2], parts[2::2]):
        head = mi.clean(_html.unescape(head))
        if head not in CL_SECTIONS or CL_NOT.search(head):
            continue
        for table in re.findall(r"(?s)<table.*?</table>", body):
            bits = []
            for row in re.findall(r"(?s)<tr>(.*?)</tr>", table):
                cells = _cl_cells(row)
                if len(cells) != 2 or CL_DROP_FIELD.search(cells[0]) or CL_EMPTY.match(cells[1]):
                    continue
                bits.append("{0}: {1}".format(cells[0], cells[1]))
            # "Otras fuentes" is where a declarant names a relative's office
            # ("MADRE; ... presta servicios a la municipalidad"): a bare word
            # for a parent there drops the item too.
            if bits and head.startswith("Otras Fuentes") and CL_PARENT.search(" ".join(bits)):
                continue
            if bits:
                out.append(mi.interest(name=name, category=head, text="; ".join(bits),
                                       declared=declared, url=url))
    return keep(out)


def cl_members(conn):
    try:
        return [(str(k), frozenset(_fold(n).split())) for k, n in
                conn.execute("SELECT member_key, name FROM cl_members WHERE name IS NOT NULL")]
    except sqlite3.Error:
        return []


def cl_match(members, words):
    """The member whose every name word is among the declarant's (unique)."""
    hits = [k for k, w in members if len(w) >= 2 and w <= words]
    return hits[0] if len(hits) == 1 else None


def fetch_cl(conn, client, today, log=print, budget_s=900, **_):
    """Chile: the legislators' own declared activities and companies (InfoProbidad)."""
    import time
    from src.robots_guard import guard
    started = time.monotonic()
    g = guard(client, FEED)
    index = cl_index(g.get_text(CL_LIST, FEED, "cl-infoprobidad-listado", archive=False,
                                timeout=600))
    if not index:
        raise ValueError("InfoProbidad's list embeds no legislator's declaration since " + CL_SINCE)
    members = cl_members(conn)
    rows, read, kept, late = [], 0, 0, 0
    for (nombres, paterno, materno), d in sorted(index.items()):
        printed = " ".join(x for x in (nombres, paterno, materno) if x).title()
        url = CL_DECL.format(d["IdDeclaracion"])
        key = cl_match(members, frozenset(_fold(printed).split()))
        done = mi.download_row(conn, url) if _has_table(conn, "mi_downloads") else None
        if done and done[4]:
            # Kept rows pass the family rule again (it may have grown since).
            got = [r for r in keep(_stored(conn, "cl", CL_SOURCE, url))
                   if not (str(r.get("category")).startswith("Otras Fuentes") and
                           CL_PARENT.search(r.get("text") or ""))]
            kept += 1
        elif time.monotonic() - started > budget_s:
            late += 1
            continue
        else:
            # archive=False: the page carries the spouse's and dependants' sections.
            got = parse_cl_declaration(g.get_text(url, FEED, "cl-infoprobidad-{0}".format(
                d["IdDeclaracion"]), archive=False), printed, (d.get("FechaDeclaracion") or "")[:10],
                url)
            mi.record_download(conn, url, today, fetched=True)
            read += 1
        rows += [dict(r, member_key=key, member_ref=key, name=printed) for r in got]
    log("  cl: {0} declared activit(y/ies) and compan(y/ies) of {1} legislator(s) from InfoProbidad "
        "({2} declaration(s) read now, {3} kept{4}); spouses' and dependants' sections never "
        "read".format(len(rows), len(index), read, kept,
                      ", {0} left for next run: [gap]".format(late) if late else ""))
    return {CL_SOURCE: ([], rows, not late, "declarations since {0}: {1} legislators".format(
        CL_SINCE, len(index)))}


# NOT BUILT in UK-parity package 8, and why (21 October 2026):
#   * Italy (Camera): each deputy's "Dichiarazioni di cariche e professioni"
#     (documenti.camera.it, allowed) is a scanned image with no text layer
#     (no OCR of declarations); the "Documentazione patrimoniale" is served by
#     gdppdf01.camera.it, whose robots.txt disallows everything. The Senate
#     refuses us (403).
#   * Poland: the oświadczenia majątkowe are only on www.sejm.gov.pl
#     (robots.txt: Disallow: / for every agent but Googlebot); the Sejm API
#     has no declarations.
#   * Croatia: the asset cards (imovinske kartice) on
#     www.sukobinteresa.hr/hr/crm-core/contact/ are disallowed; only the
#     connected companies are read (above).
#   * Mexico: the declaraciones patrimoniales y de intereses are on the
#     Chamber's and the Senate's hosts (timeouts and 403 from the UK); the
#     Plataforma Digital Nacional's declarations system (S1) has no provider
#     for either chamber; datos.gob.mx answers 403.
#   * Colombia: the Ley 2013 declarations' open data (datos.gov.co 83qu-fqy5)
#     is yes/no flags (with the declarant's cédula and a spouse flag, never
#     to be stored), not declared items; the declarations themselves are
#     downloads behind a reCAPTCHA (funcionpublica.gov.co): not read.
#   * Peru: the Contraloría's declarations are behind a CAPTCHA; the DJI
#     open dataset's page now redirects to a path robots.txt disallows.
#   * Ecuador: the Contraloría's declarations are behind a CAPTCHA.
#   * Uruguay (JUTEP: www.gub.uy's robots.txt answers 503), Dominican
#     Republic (Cámara de Cuentas: a WAF, HTTP 470), Panama, El Salvador,
#     Guatemala, Honduras, Bolivia: no public register located that we may
#     read.
#   * Spain: the Cortes were dissolved on 5 October 2026; revisit when the new
#     Cortes sit (not before 23 December 2026). Australia: aph.gov.au 403.


# AUSTRIA (source 'at-unvtrans'; 23 October 2026: Chris, 'source the data
# where we are short'). The audit's "licence forbids reuse" was
# meineabgeordneten.at's (AT5); the Parliament publishes the register
# itself. Members of the Nationalrat and the Bundesrat report, under § 6 of
# the Unvereinbarkeits- und Transparenz-Gesetz with § 9 BezBegrBVG:
#   Z 1  leading positions in AGs, GmbHs, foundations and savings banks (an
#        asterisk marks one that brings no pecuniary advantage);
#   Z 2  other activities that bring pecuniary advantage (lit. a employment,
#        b self-employment, c local office, ...);
#   Z 3  leading honorary positions (unpaid);
#   the yearly income category (1 to 5, the bands as printed).
# The Parliament prints the whole list of each chamber on one page,
# /person/unvtrans/BezBegrBVGPar9-NR.html and -BR.html, and serves each page
# as JSON with ?json=TRUE (the switch every parlament.gv.at page takes, as
# src/member_service.py reads the biographies): two requests a week. Each
# member's block names the member ("Abgeordnete X", "Bundesrat Y"), links
# the biography (/person/<PAD>: at_members.pad) and gives the "Stand" date.
# The register is the member's own: the Act asks nothing of a spouse or
# relative, and the family rule (keep) runs over every row all the same.
# robots.txt allows /person/ (asked through the guard). Measured 23 October
# 2026: 183 Nationalrat and 60 Bundesrat members.

AT_SITE = "https://www.parlament.gv.at"
AT_UNVTRANS = AT_SITE + "/person/unvtrans/BezBegrBVGPar9-{0}.html?json=TRUE"
AT_SOURCE = "at-unvtrans"
AT_PAD = re.compile(r'/person/(\d+)')
AT_STAND = re.compile(r"(\d{1,2})\.(\d{1,2})\.(\d{4})")
AT_TITLES = re.compile(r"^(?:Abgeordnete[r]?|Bundesrat|Bundesrätin|Mitglied des Bundesrates)\s+")
AT_LIT = re.compile(r"^lit\.\s*([a-z])\s*:\s*")
AT_NOTHING = re.compile(r"(?i)^(-|keine( meldepflicht)?|meldefrist.*)?$")


def _at_text(value):
    """A cell as plain text: tags and &nbsp; gone."""
    text = re.sub(r"<[^>]+>", "", str(value if value is not None else ""))
    return mi.clean(_html.unescape(text).replace("\xa0", " "))


def _at_date(text):
    m = AT_STAND.search(text or "")
    return "{0}-{1:02d}-{2:02d}".format(m.group(3), int(m.group(2)), int(m.group(1))) if m else None


def _at_rows(table):
    return ((table or {}).get("data") or {}).get("rows") or []


def parse_at_unvtrans(reply, chamber, keys=None):
    """mi_interests rows from one chamber's § 9 BezBegrBVG list (the page's
    JSON). keys: the store's PADs (a set) or None to keep every member."""
    url = AT_UNVTRANS.format(chamber).replace("?json=TRUE", "")
    out = []
    for block in (reply or {}).get("content") or []:
        if block.get("rendertype") != "unvtrans":
            continue
        data = block.get("data") or {}
        m = AT_PAD.search(data.get("headerText") or "")
        if not m:
            continue
        pad = m.group(1)
        if keys is not None and pad not in keys:
            continue
        name = AT_TITLES.sub("", _at_text(data.get("header")))
        declared = _at_date(data.get("headerLabel"))
        u = data.get("unvtransData") or {}

        def add(category, text, role=None, paid=None, start=None):
            out.append(mi.interest(member_key=pad, member_ref=pad, name=name,
                                   category=category, text=text, role=role, paid=paid,
                                   start=start, declared=declared, url=url))
        for body, post in _at_rows(u.get("z1Table")):
            post_raw = str(post or "")
            unpaid = "*" in re.sub(r"<[^>]+>", "", post_raw)
            add(_at_text(u.get("z1Header")), _at_text(body), _at_text(post_raw).replace("*", "").strip(),
                "keine Vermögensvorteile" if unpaid else "Vermögensvorteile")
        for body, post in _at_rows(u.get("z2Table")):
            body = _at_text(body)
            lit = AT_LIT.match(body)
            body = AT_LIT.sub("", body)
            add(_at_text(u.get("z2Header")), body or _at_text(post), _at_text(post),
                "Vermögensvorteile (lit. {0})".format(lit.group(1)) if lit else "Vermögensvorteile")
        for body, post in _at_rows(u.get("z3Table")):
            add(_at_text(u.get("z3Header")), _at_text(body), _at_text(post),
                "keine Vermögensvorteile")
        for year, band in _at_rows(u.get("einkTable")):
            band = _at_text(band)
            if AT_NOTHING.match(band):
                continue
            add(_at_text(u.get("einkHeader")), "Einkommenskategorie {0} für {1}".format(band, year),
                paid=band, start="{0}-01-01".format(year) if str(year).isdigit() else None)
    return keep([r for r in out if r["text"]])


def fetch_at(conn, client, today, log=print, **_):
    """Austria: the § 9 BezBegrBVG lists of both chambers (two requests)."""
    from src.robots_guard import guard
    g = guard(client, FEED)
    keys = mi.member_keys(conn, "SELECT pad FROM at_members")
    rows = []
    for chamber in ("NR", "BR"):
        rows += parse_at_unvtrans(g.get_json(AT_UNVTRANS.format(chamber), FEED,
                                             "at-unvtrans-{0}".format(chamber.lower())),
                                  chamber, keys)
    log("  at: {0} declared item(s) of {1} member(s) (Unv-Transparenz-G § 6, both chambers)"
        .format(len(rows), len({r["member_key"] for r in rows})))
    return {AT_SOURCE: ([], rows, True, None)}
