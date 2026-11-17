"""The member card: one shared component for every country's vote page.

Christopher, 22 October 2026 (after "The profile pictures aren't coming
through for Canadians and the live site doesn't look like it has parity"):
"Build the same member cards for every country." The UK's "How did your MP
vote?" page (templates/vote-tracker.html, renderMP) opens a member on a rich
card: the photo with an initials fallback, the party chip, the seat, "MP
since", the declared-interests count with a link to the register, the
committee chips, the contact box, "Took part in X of Y tracked divisions ·
N good · N bad", and a "Where they stand · 5CA" row of area chips. The
country pages opened a member on a one-line blue box. This module is the
UK card for them, in two halves:

  fields(conn, cc, members, today)   Python, at build time: the card's facts
                     that live in the store or the repo, per member key
                     (see FIELDS). Every one is optional and absent when there
                     is nothing to say: the card never draws an empty box.
  inject(page)       the card's CSS and JavaScript (templates/member-card.html:
                     memberCard(o) returns the card's HTML), put into a page
                     at its <!--__MEMBER_CARD__--> marker.

Each vote page keeps its own data and its own tallies (the shapes differ:
src/country_votes.py for the 21 countries on templates/country-votes.html,
and, since 23 October 2026 (Chris, 'Move them onto the shared template'),
the older editions too through src/older_vote_pages.py), and calls memberCard with what it has; this module never
re-derives a vote.

FIELDS, per member key (all optional):
  ph    the photo, a site-relative path: member_photos.photo_url(cc, key)
        (src/member_photos.py, the photo collection for every country, built
        on a parallel branch), else the committed manifest
        data/member-photos/<cc>.json ({member_key: path}), else nothing. The
        21 countries' pages also carry src/portraits.py's thumbnails
        (DATA.portraits) and use those first. Nothing is ever hotlinked from a
        parliament's own server: a host that refuses our IP (as the Canadian
        Commons did, 21 to 27 October 2026) would break the card for everyone
        on it, Christopher's browser included.
  phc   the photo's own credit line, for a photo under its own free licence
        (Canada's House of Commons from Wikimedia Commons, 22 October 2026:
        "Jane Roe, CC BY-SA 4.0, via Wikimedia Commons"), shown under it.
  int   [count, url]: declared interests in the store's registers
        (mi_interests: the member's own entries only, src/member_registers.py
        never stores a family member's), with the register entry to open.
  com   current committee seats (mi_groups kind committee, not ended).
  grp   current cross-party groups and friendship groups (kind cross_party),
        the UK card's APPG chips. A seat from a source member_intel lists in
        DERIVED_SOURCES (Canada's House committees seen at their latest
        meeting, 22 October 2026) is marked "(derived)" on its chip.
  ct    {email, phone, web}: the member's office contact details as the
        parliament publishes them (mi_contacts; Canada's senators from the
        Senate's own contact list, 22 October 2026), the UK card's contact box.
  fca   [[area label, column]] from the country's published 5CA sheets
        (data/5ca/<cc>-5ca-<chamber>-<area>.csv through
        src/country_pages.fiveca_sheets), matched by the member's name as
        printed on both; a name the sheets print twice is not matched.
  fcau  the edition's 5CA page for the member's chamber.
  pf    the member's profile page (/<edition>/members/<file>.html), when the
        profile exists in profiles/<cc>/.
  sp    [debates, latest date]: the debates on our ground the member spoke
        in, the UK card's "spoke in N debates" (22 October 2026, branch
        ca-debates-link), for an edition whose debate items name who spoke by
        store key (its adapter sets DEBATE_SPEAKERS: Canada). The same
        debates as the profile's "Debates on our ground they spoke in"
        (src/member_profiles.debates_of over the edition's items).

Read-only on the store and the repo. No fetch, no AI call.
"""

from __future__ import annotations

import datetime
import json
import os
import re
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE = os.path.join(ROOT, "templates", "member-card.html")
PHOTO_DIR = os.path.join(ROOT, "data", "member-photos")
PROFILES_DIR = os.path.join(ROOT, "profiles")
MARK = "<!--__MEMBER_CARD__-->"
CHIPS_MAX = 8                    # committee and group chips shown; the rest are counted


def fold(name):
    """A name for matching across sources: accents, case and punctuation folded,
    'Surname, Given' and 'Given Surname' made the same."""
    text = unicodedata.normalize("NFKD", str(name or ""))
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    text = re.sub(r"\[[a-z]+\]|\(.*?\)", " ", text)
    words = re.findall(r"[a-z0-9]+", text)
    return " ".join(sorted(words))


def _table(conn, name):
    return conn is not None and conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type IN ('table', 'view') AND name=?", (name,)).fetchone() is not None


# --- photos -------------------------------------------------------------------------

def _photo_manifest(cc, directory=PHOTO_DIR):
    try:
        with open(os.path.join(directory, "{0}.json".format(cc)), encoding="utf-8") as fh:
            got = json.load(fh)
    except (OSError, ValueError):
        return {}
    got = got.get("members", got) if isinstance(got, dict) else {}
    return {str(k): (v.get("path") if isinstance(v, dict) else v) for k, v in got.items()}


def photo_source():
    """member_photos.photo_url (src/member_photos.py, the parallel branch's
    collection for every country) when that module is there, else None."""
    try:
        from src import member_photos
    except ImportError:
        return None
    return getattr(member_photos, "photo_url", None)


def photos(cc, keys, directory=PHOTO_DIR, photo_fn=None):
    """{key: site-relative path} for the members with a collected photo:
    photo_fn(cc, key) (default photo_source(); False for none), else the
    committed manifest data/member-photos/<cc>.json."""
    fn = photo_source() if photo_fn is None else (photo_fn or None)
    manifest = None if fn else _photo_manifest(cc, directory)
    out = {}
    for key in keys:
        if fn:
            try:
                path = fn(cc, str(key))
            except Exception:                               # noqa: BLE001
                path = None
        else:
            path = manifest.get(str(key))
        if path:
            out[str(key)] = path
    return out


# --- registers and groups -----------------------------------------------------------

def interests(conn, cc):
    """{member key: [count, url]} from mi_interests."""
    if not _table(conn, "mi_interests"):
        return {}
    out = {}
    for key, n, url in conn.execute(
            "SELECT member_key, COUNT(*), MAX(url) FROM mi_interests "
            "WHERE cc=? AND member_key IS NOT NULL AND member_key<>'' GROUP BY member_key", (cc,)):
        out[str(key)] = [int(n), url or None]
    return out


def groups(conn, cc, today):
    """{member key: {"com": [...], "grp": [...]}}: current seats only."""
    if not _table(conn, "mi_groups"):
        return {}
    out = {}
    derived = _derived_sources()
    for key, kind, name, end, source in conn.execute(
            "SELECT member_key, kind, group_name, end, source FROM mi_groups "
            "WHERE cc=? AND member_key IS NOT NULL AND member_key<>'' AND kind IN ('committee', 'cross_party') "
            "ORDER BY group_name", (cc,)):
        if end and str(end)[:10] < today:
            continue
        slot = out.setdefault(str(key), {"com": [], "grp": []})["com" if kind == "committee" else "grp"]
        name = " ".join(str(name or "").split())
        if name and source in derived:
            name += " (derived)"
        if name and name not in slot:
            slot.append(name)
    return out


def _derived_sources():
    try:
        from src import member_intel
    except ImportError:
        return set()
    return set(getattr(member_intel, "DERIVED_SOURCES", ()))


def contacts(conn, cc):
    """{member key: {email, phone, web}} from mi_contacts (first row wins)."""
    if not _table(conn, "mi_contacts"):
        return {}
    out = {}
    for key, email, phone, web in conn.execute(
            "SELECT member_key, email, phone, web FROM mi_contacts WHERE cc=? AND member_key IS NOT "
            "NULL AND member_key<>'' ORDER BY source", (cc,)):
        got = {k: v for k, v in (("email", email), ("phone", phone), ("web", web)) if v}
        if got:
            out.setdefault(str(key), got)
    return out


# --- 5CA ------------------------------------------------------------------------------

def edition_of(cc):
    from src import country_site
    return "latam" if cc in country_site.LATAM else cc


def fiveca(cc, directory=None):
    """{folded name: ([[area label, column], ...], chamber page)} from the
    country's 5CA sheets; a name printed twice in one chamber, or in two
    chambers, is dropped (never guessed)."""
    from src import country_edition as ce
    from src import country_pages as cp
    code = edition_of(cc)
    try:
        chambers = cp.fiveca_sheets(code, dict(ce.AREA_LABELS), directory)
    except Exception:                                       # noqa: BLE001
        return {}
    out, clash = {}, set()
    for ch in chambers:
        if ch.get("cc") != cc:
            continue
        page = "/{0}/5ca-sheets-{1}.html".format(code, ch["key"])
        if code == "ca":            # Canada's By issue page, on the member's chamber (src/ca_5ca_issues.py)
            page = "/ca/5ca.html?chamber={0}".format(ch["key"])
        seen = {}
        for area, label in ch["areas"]:
            for r in ch["rows"][area]:
                if r.get("derived"):
                    continue
                name = fold(r["name"])
                if (name, area) in seen:
                    clash.add(name)
                    continue
                seen[(name, area)] = True
                got = out.setdefault(name, ([], page))
                if got[1] != page:
                    clash.add(name)
                    continue
                got[0].append([label[:1].upper() + label[1:], cp.FCA_COLS[r["col"]]])
    return {k: v for k, v in out.items() if k not in clash}


# --- profiles -------------------------------------------------------------------------

def profile_urls(cc, directory=PROFILES_DIR):
    """{member key: url} for the members with a profile page: the profile
    files are '<name>-<key>.md' (src/member_profiles.filename)."""
    from src import country_pages as cp
    folder = os.path.join(directory, cc)
    if not os.path.isdir(folder) or not cp.profiles_on(cc):
        return {}
    base = cp.members_base(edition_of(cc), cc)
    files = {f[:-3] for f in os.listdir(folder) if f.endswith(".md") and f != "index.md"}
    return {"files": files, "base": base}


def profile_url(index, key, name):
    if not index:
        return None
    from src import member_profiles as mp
    stem = mp.filename(type("M", (), {"name": name, "key": str(key)})())[:-3]
    return index["base"] + stem + ".html" if stem in index["files"] else None


# --- debates spoken in ------------------------------------------------------------------

def spoke(conn, cc, today):
    """{member key: [debates, latest date]} for an edition whose adapter sets
    DEBATE_SPEAKERS; {} for any other, or without a store."""
    if conn is None or not os.path.exists(os.path.join(ROOT, "src", "editions", "{0}.py".format(cc))):
        return {}
    import importlib
    if not getattr(importlib.import_module("src.editions.{0}".format(cc)), "DEBATE_SPEAKERS", False):
        return {}
    from src import member_profiles as mp
    out = {}
    for key, rows in mp.debates_of(mp.edition_items(conn, cc, today)).items():
        out[key] = [len(rows), max((r["date"] or "" for r in rows), default="") or None]
    return out


def photo_credit(cc, key):
    """The photo's own credit (src/member_photos.own_credit: a Wikimedia
    Commons photo's author and licence, 22 October 2026), else None."""
    try:
        from src import member_photos
        return member_photos.own_credit(cc, key)
    except Exception:                                       # noqa: BLE001
        return None


# --- the card's facts -------------------------------------------------------------------

def fields(conn, cc, members, today=None, fca_dir=None, photo_dir=PHOTO_DIR,
           profiles_dir=PROFILES_DIR, photo_fn=None):
    """{member key: card facts} for [(key, name)]. Only facts that exist."""
    today = str(today or datetime.date.today().isoformat())[:10]
    keys = [str(k) for k, _n in members]
    ph = photos(cc, keys, photo_dir, photo_fn)
    regs = interests(conn, cc)
    seats = groups(conn, cc, today)
    reach = contacts(conn, cc)
    fca = fiveca(cc, fca_dir)
    profiles = profile_urls(cc, profiles_dir)
    try:
        debates = spoke(conn, cc, today)
    except Exception:                                       # noqa: BLE001
        debates = {}
    out = {}
    for key, name in members:
        key = str(key)
        card = {}
        if key in ph:
            card["ph"] = ph[key]
            own = photo_credit(cc, key) if photo_fn is None else None
            if own:
                card["phc"] = own
        if key in regs:
            card["int"] = regs[key]
        for slot in ("com", "grp"):
            got = (seats.get(key) or {}).get(slot)
            if got:
                card[slot] = got
        if key in reach:
            card["ct"] = reach[key]
        chips = fca.get(fold(name))
        if chips and chips[0]:
            card["fca"], card["fcau"] = sorted(chips[0]), chips[1]
        url = profile_url(profiles, key, name)
        if url:
            card["pf"] = url
        if key in debates:
            card["sp"] = debates[key]
        if card:
            out[key] = card
    return out


def coverage(cards, total):
    """{field: members with it} for the build log and the PR's table."""
    out = {"members": total}
    for f in ("ph", "int", "com", "grp", "ct", "fca", "pf", "sp"):
        out[f] = sum(1 for c in cards.values() if f in c)
    return out


# --- the component ------------------------------------------------------------------

def component(path=TEMPLATE):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def inject(page, path=TEMPLATE):
    """The page with the card's CSS and JavaScript at its marker. A page
    without the marker is returned unchanged; a page whose marker is gone
    after injection cannot be injected twice."""
    if MARK not in page:
        return page
    return page.replace(MARK, component(path), 1)


def attach(data, conn, cc, members_key="members", today=None):
    """Add "cards" ({member id: card facts}) to an older edition's vote page
    data (Australia, Ireland, the US, Germany, the EU: their own tools), from
    its member list's "id" and "name". A failure leaves the page without
    cards (each card then shows what the page itself holds), never without
    the page."""
    members = data.get(members_key) or []
    try:
        data["cards"] = fields(conn, cc, [(m["id"], m.get("name") or "") for m in members], today)
    except Exception:                                       # noqa: BLE001
        data["cards"] = {}
    return data
