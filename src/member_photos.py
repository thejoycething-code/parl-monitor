"""Official member photos for every edition's member card, packed one file
per country (22 October 2026; Chris: "Build the same member cards for every
country").

    from src import member_photos as mph
    mph.photo_url("de", "39821")      # '/member-photos/de/<sha16>.jpg' or None
    mph.photo("de", "39821")          # {src, page_url, credit, terms_url, licence} or None
    mph.credit("de")                  # the country's credit line(s), for the card
    mph.PACK_SUBDIR + "/de.json"      # the site file the card can fetch instead

    python3 tools/member_photos.py fetch [--country de] [--budget-seconds 2100]
    python3 tools/member_photos.py pack partner_site     # the deploy step
    python3 tools/member_photos.py list                  # routes, licences, holds

WHY THIS AND NOT src/portraits.py. The UK card shows each MP's official
photo, hotlinked from members-api.parliament.uk. The country vote pages got
96 px portraits on 12 October 2026 (src/portraits.py), but only for the
members on a vote page, only in seven countries, and one site FILE per
member under partner_site/portraits/ (918 files committed by 22 October).
The member profile pages of 21 October already brought the staff site to
some 8,800 files against Vercel's 15,000-file limit for a CLI deployment
(tools/wrap_site.py prints the count), so another file per sitting member
(about 9,000 across the editions) would break the deploy. And hotlinking at
view time is out: several parliaments refuse our shared IP or sit behind
bot checks, and every view would tell a third party which member a staff
member looked at.

So: download once, shrink once, store once, pack at build time.
  * THE THUMBNAILS live in the raw archive, not in git: data/raw/member-photos/
    <cc>/<sha256[:16]>.jpg, a 120 px JPEG (sips on the Mini, PIL elsewhere;
    src/portraits.shrink: never a full-size copy), about 4-6 KB. tools/
    raw_state.py publishes data/raw/<folder>/ as one release asset per
    folder, so the whole set is ONE tar (raw-member-photos.tar) beside the
    day folders. A file is named by its content, so the archive's union
    merge (never overwrite) is always right and a changed photo is a new
    file.
  * THE MANIFEST is committed: data/member-photos/<cc>.json, per member the
    thumbnail's file, the image and page URLs it came from (the
    provenance), the date fetched, whether the member is sitting, and per
    route the licence, terms URL and credit line; members with no photo are
    listed with the reason and the date checked.
  * THE PACK is built at deploy time (jobs/deploy-tracker.sh,
    after the raw archive is pulled): every sitting member's thumbnail
    copied once to partner_site/member-photos/<cc>/<sha16>.jpg, plus
    partner_site/member-photos/<cc>.json, one file per country mapping
    member keys to those paths, plus partner_site/photo-credits.html, the
    page the sidebar's foot links on every page ("Photo credits").
    Gitignored, rebuilt by every deploy.
  * ONE COPY OF EACH PHOTO (12 November 2026). Until then photo() gave a
    data URI, so every page that showed a member carried the photo inside
    it: each country's vote page held all its members' (51 MB across the
    committed vote pages, rewritten every week), each Politician Profile
    its own, and the packs a third copy, some 190 MB of the 961 MB deploy.
    Now every page names the one file, and the browser caches it. The
    15,000-file limit that once argued for packing is gone: the deploy has
    gone up as one archive since 25 October 2026 (--archive=tgz).

THE CARD (another branch builds the shared member card on the country
votes pages; this module is what it reads). photo_url(cc, key) gives the
photo's site path for a member key as the store keys it (the member_profiles SPECS'
first column: Bundestag person_id, Sejm '<term>/<id>', Oireachtas
member_code, bioguide, 'senator-<id>' ...), or None, and the card shows
the initials, as the UK tracker does when its image fails. A page that
shows many cards can fetch member-photos/<cc>.json once instead
({"photos": {key: site path}, "pages": {key: page URL}, "credits": [...]}).
Every page showing a photo carries the credit (photo()["credit"]) and the
sidebar's "Photo credits" link names every country's terms.

THE ROUTES (one per chamber, ROUTES below). Each says where its sitting
members come from (an SQL over the store, or the source's own list where
the store keeps fewer members than sit), how a member key leads to the
official photo (a URL from the key; a URL named on the member's page; or
an index the source publishes, read once a run), and the licence, from
docs/portraits-logos-licences.md, which is the gate: classes as in
src/portraits.py (attribution, internal, unclear_used are fetched;
not_allowed never is). A route that cannot be fetched says why in `hold`
(a host that refuses us, a bot check, no route from the stored key) and is
never requested; each run prints it as a [gap] line with its member count.

CANADA'S HOUSE OF COMMONS (22 October 2026: Chris, 'Build all 4') is the one
route whose photos are not the parliament's own: Wikimedia Commons files
named by each MP's Wikidata item, free licences only, each with its own
credit (the manifest row's credit/licence/licence_url/author, the card's
'phc', the pack's photo_credits, the credits page's own table). See the
Commons route's comment below.

WIKIMEDIA COMMONS FOR EVERY CHAMBER (22 October 2026: Chris, Commons for
every chamber). The same route, data-driven (COMMONS_CHAMBERS: per chamber
the store's members, the Wikidata position and term items and the matching
key; src/wikidata_members.py does the query and the matching), as a
FALLBACK route after each country's official routes: for the chambers whose
official photos are refused, reserved or unreachable (Australia, France,
Hungary, Slovakia, Mexico and the Latin American chambers held below) it is
the only route; behind a fetched official route (the European Parliament,
the US, the Bundestag, the Camera, the Senato, the Sejm) it serves only the
members the official route left without a photo, the official route being
tried again for them every RECHECK_MISSING_DAYS. `tools/member_photos.py
commons-dry-run` counts what it would add without fetching an image.

THE UK'S DEVOLVED CHAMBERS (23 October 2026: Chris, 'Find me profile
images for MLAs, MSs and MSPs') are three more codes, as the UK edition's
vote pages key them: 'sp' (MSPs: the Scottish Parliament's own portraits,
named by its open data member list), 'ni' (MLAs: the Assembly's own, built
from the PersonId) and 'sd' (MSs: the Senedd's host refuses us, so Wikimedia
Commons, where the Senedd Commission's CC BY 4.0 official photos are filed),
each with a Commons fallback.

THE ITALIAN SENATE (22 October 2026) is asked again: its webmaster wrote
that our IP was never blocked and dati.senato.it answers again (PR #373).
The photo is built from the store's key (dati.senato.it names it
www.senato.it/leg/19/Immagini/Senatori/<8-digit id>.jpg), paced 2.5 s
(HOST_PACE), and the host is left for the run at its first refusal
(HOST_STRIKE_LIMIT), Commons then covering the senators.

HOSTS NEVER ASKED (HELD_HOSTS), whatever a route says: aph.gov.au (403),
www.nrsr.sk outside /opendata/ (the owner's scope, src/robots_guard), and
the hcdn.gob.ar hosts except on the Mini (AR4: the Mini's scheduled
monitor only; GITHUB_ACTIONS and a laptop run never ask them).

POLITENESS. src/http.py (the honest CitizenGO UA, the per-host throttle,
retries with backoff); robots.txt through src/portraits.Robots (the per-run
guard of src/robots_guard: a 5xx or unanswered robots.txt means no fetch,
and for photos a 401/403 one too; Crawl-delay honoured; documented APIs as
the collectors fetch them), for every image, page and index; no bot check
ever bypassed. A host that answers five requests in a row with something
other than an image (a WAF challenge, an error page) is not asked again
this run: a [gap] line, and those members are rechecked next week.

THE WEEKLY STEP (jobs/member-photos.sh, Tuesdays 14:10 London on the Mini;
.github/workflows/member-photos.yml is the backup, one script two
callers). Only what is due: a sitting member with no photo yet, a photo
older than REFRESH_DAYS (180), a member checked without a photo more than
RECHECK_MISSING_DAYS (30) ago, a manifest row whose thumbnail is missing
locally, and a member whose source index now names a different image (a
changed portrait). Countries are fetched side by side, one thread each
(tools/member_photos.py --workers), so no country starves under the time
budget, each host on its own throttle; at most --max a country a run, and
the manifest is saved every CHUNK members so a killed run keeps its work.
Read-only on the store. No paid service, no AI call, nothing posted.
"""

from __future__ import annotations

import base64
import dataclasses
import datetime
import gzip
import hashlib
import html
import json
import os
import re
import threading
import time
import unicodedata
from typing import Callable, Optional
from urllib.parse import quote, urljoin, urlsplit

from src import portraits as pt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST_DIR = os.path.join(ROOT, "data", "member-photos")
PHOTOS_DIR = os.path.join(ROOT, "data", "raw", "member-photos")
PACK_SUBDIR = "member-photos"
CREDITS_PAGE = "photo-credits.html"
FEED = "member-photos"

THUMB = 120                 # px, the longer side
REFRESH_DAYS = 180
RECHECK_MISSING_DAYS = 30
CHUNK = 25                  # members fetched between manifest saves
HOST_STRIKES = 5            # non-image answers in a row before a host is left for this run

# Never requested, by any route, on any machine (22 October 2026). The
# value is the reason a [gap] line gives.
HELD_HOSTS = {
    "www.aph.gov.au": "aph.gov.au answers 403",
    "aph.gov.au": "aph.gov.au answers 403",
    "parlinfo.aph.gov.au": "aph.gov.au answers 403",
    "handbookapi.aph.gov.au": "aph.gov.au answers 403",
    # 23 October 2026 (Chris, 'Find me profile images for MLAs, MSs and MSPs'):
    # the Senedd's ModernGov host, which alone serves the Members' photos.
    "business.senedd.wales": "business.senedd.wales answers our User-Agent with 403",
}
# The Italian Senate is asked again (22 October 2026: Chris, Commons for every
# chamber). Its webmaster wrote that our IP was never blocked (their bot
# control briefly blocked Google subnets) and dati.senato.it answers again
# (PR #373), so www.senato.it and dati.senato.it left HELD_HOSTS. The photos
# host is paced at 2.5 s or slower (HOST_PACE) and left for the run at its
# FIRST refusal or non-image answer (HOST_STRIKE_LIMIT), its senators then
# taking the Wikimedia Commons fallback.
# www.ourcommons.ca (8 November 2026), after its refusal of 21 October to
# early November: paced at 2 s and left for the run at its first refusal or
# non-image answer, the House's Commons fallback then covering the MPs.
# www.noscommunes.ca and www.parl.ca (17 November 2026) left HELD_HOSTS the
# same way: they answer again (no 403 since 27 October).
HOST_PACE = {"www.senato.it": 2.5, "www.ourcommons.ca": 2.0, "www.noscommunes.ca": 2.0,
             "www.parl.ca": 2.0}
HOST_STRIKE_LIMIT = {"www.senato.it": 1, "www.ourcommons.ca": 1, "www.noscommunes.ca": 1,
                     "www.parl.ca": 1}
# Asked from the Mac Mini's scheduled run only (AR4), never from GitHub or a laptop.
MINI_ONLY_HOSTS = ("www.hcdn.gob.ar", "datos.hcdn.gob.ar", "parlamentaria.hcdn.gob.ar",
                   "hcdn.gob.ar")


def on_mini(environ=None):
    """True on the Mac Mini's runner (tools/mini_run.sh exports JOB_TIMEOUT
    and runs from ~/runner), never under GitHub Actions."""
    env = os.environ if environ is None else environ
    if env.get("GITHUB_ACTIONS") == "true":
        return False
    return bool(env.get("JOB_TIMEOUT")) and "/runner/" in ROOT + "/"


def held(url, environ=None):
    """The reason a URL is never requested, or None."""
    host = (urlsplit(url).hostname or "").lower()
    if host in HELD_HOSTS:
        return HELD_HOSTS[host]
    if host in MINI_ONLY_HOSTS and not on_mini(environ):
        return host + " is read from the Mac Mini's scheduled run only (AR4)"
    if host in ("www.nrsr.sk", "nrsr.sk") and not urlsplit(url).path.startswith("/opendata/"):
        return "www.nrsr.sk: programs may read /opendata/ only (the owner's scope, 21 October 2026)"
    return None


class Held(Exception):
    def __init__(self, url, reason):
        super().__init__(reason)
        self.url = url
        self.reason = reason


# --- names -----------------------------------------------------------------------------

_TRANSLIT = {"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss", "æ": "ae", "ø": "oe", "å": "aa"}


def _plain(text):
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))


def name_tokens(name, translit=False):
    """Folded name words: lower case, accents off (German umlauts spelt out
    when translit), titles and initials dropped."""
    t = (name or "").lower()
    if translit:
        t = "".join(_TRANSLIT.get(c, c) for c in t)
    t = _plain(t)
    words = re.findall(r"[a-z0-9]+", t)
    return {w for w in words if len(w) > 1 and w not in ("dr", "prof", "von", "der", "van",
                                                         "de", "la", "del", "h", "c")}


def match_unique(members, candidates):
    """members: {key: name}; candidates: {cand_id: set of name tokens}.
    {key: cand_id} where exactly one candidate's tokens are all in the
    member's name (either spelling) and that candidate fits no other member.
    A name that fits two candidates, or a candidate that fits two members,
    matches nothing: a wrong face is worse than initials."""
    fits = {}
    for key, name in members.items():
        words = name_tokens(name) | name_tokens(name, translit=True)
        hits = [cid for cid, toks in candidates.items() if toks and toks <= words]
        if len(hits) == 1:
            fits[key] = hits[0]
    taken = {}
    for key, cid in fits.items():
        taken.setdefault(cid, []).append(key)
    return {key: cid for key, cid in fits.items() if len(taken[cid]) == 1}


# --- routes ----------------------------------------------------------------------------

@dataclasses.dataclass
class Route:
    cc: str
    chamber: str
    legislature: str
    licence_class: str                 # src/portraits.CLASSES
    licence: str
    terms_url: str
    credit: str
    # SQL over the store returning key, name[, hint], sitting members only;
    # or fn(conn) -> [(key, name, hint)].
    members: object = None
    # fn(key, name, hint, index) -> (image_url, page_url)
    photo: Optional[Callable] = None
    # fn(client, key, name, hint, index) -> (image_url, page_url): reads the member's page
    photo_from_page: Optional[Callable] = None
    # fn(client, members {key: (name, hint)}, log) -> {key: index value}: one read a run
    index: Optional[Callable] = None
    # fn(client, conn, log) -> [(key, name, hint)]: the source's own list of
    # sitting members, used instead of `members` when the store keeps fewer
    # (Spain's Congreso); `members` stays the fallback.
    source_members: Optional[Callable] = None
    hold: str = ""                     # why this route is never fetched ('' = fetched)
    # True: each photo carries its own credit and licence (the index value's
    # 'credit', 'short', 'url', 'author'), and a member the index no longer
    # lists loses the photo this route gave (22 October 2026, Wikimedia
    # Commons for Canada's House of Commons: a file can lose its free licence).
    per_photo: bool = False
    # True: a Wikimedia Commons route asked only for the members the
    # country's other routes left without a photo (22 October 2026: Chris,
    # Commons for every chamber): after them in the same run, and the
    # official route is tried again for those members every
    # RECHECK_MISSING_DAYS (the official photo replaces the Commons one).
    fallback: bool = False

    @property
    def drop_unlisted(self):
        return self.per_photo

    @property
    def rid(self):
        return re.sub(r"[^a-z0-9]+", "-", _plain(self.chamber.lower())).strip("-")

    @property
    def usable(self):
        return (not self.hold and self.licence_class in pt.USABLE
                and bool(self.photo or self.photo_from_page))

    def meta(self):
        return {"route": self.rid, "chamber": self.chamber, "legislature": self.legislature,
                "licence_class": self.licence_class, "licence": self.licence,
                "terms_url": self.terms_url, "credit": self.credit,
                "fetched": self.usable, "hold": self.hold or None,
                **({"per_photo": True} if self.per_photo else {}),
                **({"fallback": True} if self.fallback else {})}


def _id_photo(fmt_img, fmt_page, pattern=r"\d+", strip=""):
    """A photo URL built from the member key (after removing `strip`)."""
    rx = re.compile(pattern)

    def fn(key, name, hint, index):
        k = str(key)
        if strip and k.startswith(strip):
            k = k[len(strip):]
        if not rx.fullmatch(k):
            return None, None
        return fmt_img.format(k=k, q=quote(k, safe="")), fmt_page.format(k=k, q=quote(k, safe=""))
    return fn


def _portraits_route(fn):
    """A src/portraits.py photo route (key, member) in this module's shape."""
    def wrapped(key, name, hint, index):
        return fn(key, None)
    return wrapped


def _portraits_page_route(fn):
    def wrapped(client, key, name, hint, index):
        return fn(client, key, None)
    return wrapped


def _page_photo(pattern, base="", page_fmt=None, flags=re.I):
    """Read the member's page (the hint, or page_fmt.format(k=key)) and take
    the first match of `pattern` (group 1) as the photo."""
    rx = re.compile(pattern, flags)

    def fn(client, key, name, hint, index):
        page = page_fmt.format(k=str(key).split("/")[-1]) if page_fmt else hint
        if not page:
            return None, None
        text = client.get_text(page, FEED, "page-" + hashlib.sha1(page.encode()).hexdigest()[:12],
                               archive=False)
        m = rx.search(text or "")
        if not m:
            return None, page
        src = _one_url(html.unescape(m.group(1)))
        if src.startswith("//"):
            src = "https:" + src
        elif src.startswith("/"):
            src = (base or "{0.scheme}://{0.netloc}".format(urlsplit(page))) + src
        elif not re.match(r"https?://", src, re.I):
            src = urljoin(page, src)   # relative to the page (SITL's ./fotos_.../)
        return _ascii_url(src), page
    return fn


def _ascii_url(url):
    """A page's image URL as it can be requested: non-ASCII characters
    percent-encoded as UTF-8, what is already encoded kept (8 November 2026:
    the House names BlanchetYves-François_BQ.jpg, which failed the request
    and, as the host's first strike, left www.ourcommons.ca for the run)."""
    return quote(url, safe=":/?#[]@!$&'()*+,;=%~")


OG_IMAGE = r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"'


def _one_url(src):
    """A page that glues its host to an absolute URL ('https://www.bundestag.de'
    'https://www.bundestag.de/resource/...', seen on one Bundestag page, 22
    October 2026) means the last absolute URL in it."""
    i = src.rfind("https://")
    return src[i:] if i > 0 else src
CA_SENATE_PHOTO = _page_photo(r'src="(/media/[^"]+?_official[^"/]*?\.(?:jpe?g|png)[^"]*)"',
                              base="https://sencanada.ca")
PA_PHOTO = _page_photo(r'src="(/Uploads/diputado/imagenes/\d+/[^"]+?\.(?:jpe?g|png))"')


# Panama: the deputy's page, from the slug the store keeps (pa_members.slug).
def _pa_page(client, key, name, hint, index):
    if not hint or not re.fullmatch(r"[A-Za-z0-9_\-]+", str(hint)):
        return None, None
    return PA_PHOTO(client, key, name, "https://www.asamblea.gob.pa/diputados/{0}".format(hint),
                    index)


# Canada, Senate: the senator's votes page (the ca_senate collector's own
# source) names the official portrait ("sen_pho_<name>_official.jpg").
def _ca_senate(client, key, name, hint, index):
    k = str(key)
    if not re.fullmatch(r"senator-\d+", k):
        return None, None
    page = "https://sencanada.ca/en/in-the-chamber/votes/senator/{0}/".format(k[8:])
    return CA_SENATE_PHOTO(client, key, name, page, index)


# Canada, House of Commons: the House's own official portraits FIRST (8
# November 2026: Chris, "Find and add house portraits for all. Use Wikimedia
# and others as the fallback"), the day www.ourcommons.ca answered the Mini
# again. Each sitting MP's page, www.ourcommons.ca/Members/en/<PersonId> (the
# store's person_id; /Members/ with a capital M, the paths are case-sensitive
# since November), names the portrait under
# /Content/Parliamentarians/Images/OfficialMPPhotos/<parliament>/. Licence
# class unclear_used (docs/portraits-logos-licences.md: no photo licence, the
# important notices bar commercial use; used on Chris's instruction, 12
# October 2026). No copy is taken from openparliament.ca.
CA_HOUSE_PAGE = "https://www.ourcommons.ca/Members/en/{0}"
CA_HOUSE_PHOTO = _page_photo(
    r'src="([^"]*/OfficialMPPhotos/[^"]+?\.(?:jpe?g|png)[^"]*)"')


def _ca_house(client, key, name, hint, index):
    k = str(key)
    if not re.fullmatch(r"\d{1,7}", k):
        return None, None
    return CA_HOUSE_PHOTO(client, key, name, CA_HOUSE_PAGE.format(k), index)


# The House's Wikimedia Commons fallback, for the MPs whose page names no
# portrait (22 October 2026: Chris, 'Build all 4'; the only route while
# www.ourcommons.ca refused us, 21 October to 8 November 2026). Each sitting MP's
# Wikidata item (src/ca_wikidata.py: P39 member of the House of Commons of
# Canada in the 45th Parliament, matched by riding and name, never guessed)
# names its P18 image on Wikimedia Commons; the Commons API's imageinfo
# (extmetadata) gives each file's licence, author and a 240 px thumbnail, read
# in batches of 50 with maxlag=5 (Wikimedia's API etiquette). ONLY a freely
# licensed file is used (COMMONS_FREE: CC0, public domain, CC BY, CC BY-SA, any
# version or port, read from extmetadata's machine-readable License code, never
# from the description's words), and none with a restriction other than
# personality rights (which bar endorsement, not reuse). Each photo carries its
# OWN credit (author, licence, link to the licence and to the file's Commons
# page): the manifest row keeps it, the card shows it and photo-credits.html
# lists every one. A member whose file is no longer free, or whose item no
# longer names one, loses the photo at the next run (Route.drop_unlisted).
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
COMMONS_BATCH = 50
COMMONS_FREE = re.compile(r"^(?:cc0|pd(?:-[a-z0-9.-]+)?|cc-by(?:-sa)?-\d(?:\.\d)?(?:-[a-z0-9.-]+)?)$")
COMMONS_OK_RESTRICTIONS = ("", "personality")
# The European Parliament's own licence template (23 October 2026: Chris,
# "Yes do accept those"): Commons gives these MEP portraits no machine code,
# only LicenseShortName "European Parliament". They are the EP's own photos,
# reused on the same attribution terms the official EP route already follows.
COMMONS_EP_SHORT = "European Parliament"
COMMONS_EP_TERMS = "https://www.europarl.europa.eu/legal-notice/en/"
COMMONS_TERMS = "https://commons.wikimedia.org/wiki/Commons:Reusing_content_outside_Wikimedia"
WIKIMEDIA_HOSTS = ("query.wikidata.org", "commons.wikimedia.org", "upload.wikimedia.org",
                   "thumb.wikimedia.org")


def _strip_tags(markup):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", markup or "")).split())


def commons_licence(meta):
    """{code, short, url, author, credit} from one file's extmetadata, or None
    when the file is not freely licensed, carries another restriction or
    names no author where attribution is required."""
    def v(k):
        return ((meta or {}).get(k) or {}).get("value")
    code = (v("License") or "").strip().lower()
    ep = not code and _strip_tags(v("LicenseShortName")) == COMMONS_EP_SHORT
    if not (COMMONS_FREE.match(code) or ep):
        return None
    restrictions = [r.strip() for r in (v("Restrictions") or "").split("|")]
    if any(r not in COMMONS_OK_RESTRICTIONS for r in restrictions):
        return None
    if ep:
        code = "european-parliament"
    short = _strip_tags(v("LicenseShortName")) or code.upper()
    author = _strip_tags(v("Artist"))
    needs = str(v("AttributionRequired") or "").lower() == "true"
    if needs and not author:
        return None
    url = (v("LicenseUrl") or "").strip() or (COMMONS_EP_TERMS if ep else None)
    credit = "{0}, {1}, via Wikimedia Commons".format(author, short) if author and author != short \
        else "{0}, via Wikimedia Commons".format(short)
    return {"code": code, "short": short, "url": url, "author": author or None, "credit": credit}


def _no_utm(url):
    return re.sub(r"\?utm_[^#]*$", "", url or "") or None


def parse_commons(reply):
    """{file name (spaces): {thumb, page, licence...}} from one imageinfo
    reply (formatversion 2); files not freely licensed are left out."""
    q = (reply or {}).get("query") or {}
    back = {}
    for n in q.get("normalized") or []:
        back[n.get("to")] = n.get("from")
    out = {}
    for p in q.get("pages") or []:
        title = p.get("title") or ""
        ii = (p.get("imageinfo") or [{}])[0]
        lic = commons_licence(ii.get("extmetadata"))
        thumb = _no_utm(ii.get("thumburl") or ii.get("url"))
        if not lic or not thumb or not str(ii.get("mime") or "").startswith("image/"):
            continue
        for t in {title, back.get(title)} - {None}:
            name = t.split(":", 1)[1] if t.startswith("File:") else t
            out[name.replace("_", " ")] = dict(lic, thumb=thumb,
                                               page=ii.get("descriptionurl"), file=name)
    return out


def commons_url(files):
    from urllib.parse import urlencode
    return COMMONS_API + "?" + urlencode([
        ("action", "query"), ("format", "json"), ("formatversion", "2"), ("maxlag", "5"),
        ("prop", "imageinfo"), ("iiprop", "url|extmetadata|mime"), ("iiurlwidth", "240"),
        ("iiextmetadatafilter", "License|LicenseShortName|LicenseUrl|Artist|"
                                "AttributionRequired|Restrictions"),
        ("titles", "|".join("File:" + f for f in files))])


def commons_files(client, files, slug):
    """{file name: parse_commons info} for Commons file names, one API request
    per COMMONS_BATCH (50) titles with maxlag=5, in series on the client's
    per-host throttle (1 s for the Wikimedia hosts)."""
    info = {}
    for i in range(0, len(files), COMMONS_BATCH):
        reply = client.get_json(commons_url(files[i:i + COMMONS_BATCH]), FEED,
                                "{0}-{1}".format(slug, i // COMMONS_BATCH), archive=False)
        if (reply or {}).get("error"):
            # maxlag (the servers are lagging) or any other refusal: this run
            # reads no Commons licence, and nothing is fetched without one.
            raise ValueError("Commons API: {0}".format(reply["error"].get("code")))
        info.update(parse_commons(reply))
    return info


def _wikimedia_pace(client):
    for host in WIKIMEDIA_HOSTS:
        client.set_host_throttle(host, 1.0)


def _ca_commons_index(client, members, log):
    """{person_id: {thumb, page, credit, short, url, author, file}} for the
    sitting MPs whose Wikidata item names a freely licensed Commons file. One
    SPARQL request and one Commons request per 50 files, a second apart."""
    from src import ca_wikidata as cw
    _wikimedia_pace(client)
    rows = cw.house_members(client)
    fits = cw.match([(k, n, h or "") for k, (n, h) in members.items()], rows)
    files = sorted({r["image"] for r in fits.values() if r.get("image")})
    info = commons_files(client, files, "ca-commons")
    out = {pid: dict(info[r["image"]], qid=r["qid"]) for pid, r in fits.items()
           if r.get("image") in info}
    log("  member-photos ca House of Commons: {0} Wikidata item(s) for the 45th Parliament, "
        "{1} matched to a sitting MP, {2} with an image, {3} freely licensed".format(
            len(rows), len(fits), sum(1 for r in fits.values() if r.get("image")), len(out)))
    return out


def _ca_commons_photo(key, name, hint, index):
    if not isinstance(index, dict) or not index.get("thumb"):
        return None, None
    return index["thumb"], index.get("page")


_commons_photo = _ca_commons_photo

# The last index read per Commons route in this process ({(cc, route id):
# counts}), for the dry run's table and the run's log.
COMMONS_STATS = {}


def _commons_index(cc, chamber, cfg):
    """The index of one COMMONS_CHAMBERS row: {member key: {thumb, page,
    credit, short, url, author, file, qid, how}} for the members given (the
    ones the official route left without a photo) whose Wikidata item
    (src/wikidata_members: one SPARQL request) names a freely licensed
    Commons file (one Commons request per 50 files)."""
    from src import wikidata_members as wm

    def index(client, members, log):
        _wikimedia_pace(client)
        slug = "{0}-{1}".format(cc, re.sub(r"[^a-z0-9]+", "-", _plain(chamber.lower())).strip("-"))
        rows = wm.items(client, cfg, slug="wikidata-" + slug)
        given = []
        for k, (n, h) in members.items():
            ext, area = (tuple(h) + (None, None))[:2] if isinstance(h, (tuple, list)) else (None, None)
            given.append((k, n, ext, area))
        fits = wm.match(given, rows, cfg)
        files = sorted({r["image"] for r, _how in fits.values() if r.get("image")})
        info = commons_files(client, files, "commons-" + slug)
        out = {k: dict(info[r["image"]], qid=r["qid"], how=how) for k, (r, how) in fits.items()
               if r.get("image") in info}
        hows = {}
        for _k, (_r, how) in fits.items():
            hows[how] = hows.get(how, 0) + 1
        stats = {"members": len(members), "items": len(rows), "matched": len(fits),
                 "with_image": sum(1 for r, _h in fits.values() if r.get("image")),
                 "free": len(out), "how": hows, "commons_requests":
                 (len(files) + COMMONS_BATCH - 1) // COMMONS_BATCH}
        COMMONS_STATS[(cc, chamber)] = stats
        log("  member-photos {0} {1} (Wikimedia Commons): {2} member(s) without an official "
            "photo, {3} Wikidata item(s), {4} matched ({5}), {6} with an image, {7} freely "
            "licensed".format(cc, chamber, len(members), len(rows), len(fits),
                              ", ".join("{0} by {1}".format(v, k) for k, v in sorted(hows.items()))
                              or "none", stats["with_image"], len(out)))
        return out
    return index


# Belgium, Senate (28 October 2026: Chris, "Store senators, cards and
# portraits"). The Senate's own portraits ("Copyright : Guy Goossens - Sénat de
# Belgique", internal use signed by Chris on 28 October 2026) sit on
# www.senate.be, which answers every program with a Cloudflare challenge (our
# user agent and a browser one alike), and a challenge is never passed. So
# each sitting senator's Wikidata item (be_senators.senator_key, from
# tools/be_senators.py) names its P18 image on Wikimedia Commons, read with
# the same free-licence rule and per-photo credit as the other Commons routes.
# The key is the item itself, so nothing is matched by name: one SPARQL
# request for the items' images, one Commons request per 50 files.
BE_SENATE_IMAGES = ("SELECT ?item ?image WHERE {{\n  VALUES ?item {{ {0} }}\n"
                    "  ?item wdt:P18 ?image .\n}}")


def be_senate_images_url(qids):
    q = BE_SENATE_IMAGES.format(" ".join("wd:" + k for k in sorted(qids)))
    return "https://query.wikidata.org/sparql?format=json&query=" + quote(q, safe="")


def parse_item_images(reply):
    """{QID: Commons file name} from a SPARQL reply; the first image per item."""
    from src import wikidata_members as wm
    out = {}
    for b in ((reply or {}).get("results") or {}).get("bindings") or []:
        qid = ((b.get("item") or {}).get("value") or "").rsplit("/", 1)[-1]
        f = wm.file_name((b.get("image") or {}).get("value"))
        if re.fullmatch(r"Q\d+", qid) and f:
            out.setdefault(qid, f)
    return out


def _be_senate_index(client, members, log):
    _wikimedia_pace(client)
    qids = [k for k in members if re.fullmatch(r"Q\d+", str(k))]
    if not qids:
        return {}
    images = parse_item_images(client.get_json(be_senate_images_url(qids), FEED,
                                               "wikidata-be-senate", archive=False))
    info = commons_files(client, sorted(set(images.values())), "commons-be-senate")
    out = {k: dict(info[f], qid=k) for k, f in images.items() if f in info}
    log("  member-photos be Senate: {0} sitting senator(s), {1} with an image on Wikidata, "
        "{2} freely licensed".format(len(qids), len(images), len(out)))
    return out


# Italy, Senate: dati.senato.it names each senator's portrait (foaf:depiction,
# read 22 October 2026: senatore/28543 -> www.senato.it/leg/19/Immagini/
# Senatori/00028543.jpg), so the URL is built from the store's key 'S:<id>'.
def _it_senate_photo(key, name, hint, index):
    m = re.fullmatch(r"S:(\d{1,8})", str(key))
    if not m:
        return None, None
    return ("https://www.senato.it/leg/{0}/Immagini/Senatori/{1:08d}.jpg".format(IT_LEG,
                                                                              int(m.group(1))),
            "https://dati.senato.it/senatore/{0}".format(m.group(1)))


# Germany: the Bundestag's sitemap lists every member's biography page
# (/xml/ is closed to robots, so not the MdB XML); a page's JSON-LD names
# the portrait sizes. Matched to the store by the name in the page's URL.
DE_SITEMAP = "https://www.bundestag.de/service-sitemap-de-sitemap_index.xml"
DE_BIO = re.compile(r"<loc>(https://www\.bundestag\.de/abgeordnete/biografien/[A-Z]/([a-z0-9_\-]+?)"
                    r"-(\d+))</loc>")


def _gunzip(raw):
    return gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw


def _de_index(client, members, log):
    idx = client.get_text(DE_SITEMAP, FEED, "de-sitemap", archive=False)
    pages = {}
    for loc in re.findall(r"<loc>([^<]+)</loc>", idx or ""):
        raw = _gunzip(client.get_bytes(loc, FEED, "de-sitemap-part", archive=False))
        for url, slug, _n in DE_BIO.findall(raw.decode("utf-8", "replace")):
            pages[url] = {w for w in re.split(r"[_\-]+", slug) if len(w) > 1}
    got = match_unique({k: v[0] for k, v in members.items()}, pages)
    log("  member-photos de: {0} biography page(s) in the sitemap, {1} of {2} member(s) "
        "matched by name".format(len(pages), len(got), len(members)))
    return got


DE_IMG = re.compile(r'"(https://www\.bundestag\.de/resource/image/\d+/3x4/\d+/\d+/[0-9a-f]+/'
                    r'[0-9A-F]+/[^"]+\.jpe?g)"')


def _de_photo(client, key, name, hint, index):
    page = index
    if not page:
        return None, None
    text = client.get_text(page, FEED, "de-bio-" + page.rsplit("-", 1)[-1], archive=False)
    sizes = DE_IMG.findall(text or "")
    if not sizes:
        m = re.search(OG_IMAGE, text or "", re.I)
        return (_one_url(html.unescape(m.group(1))) if m else None), page
    # the smallest 3x4 rendition at least THUMB px wide
    def width(u):
        return int(u.split("/3x4/")[1].split("/")[0])
    fit = sorted((u for u in sizes if width(u) >= THUMB), key=width) or sizes
    return fit[0], page


# Spain, Congreso: the deputy search behind congreso.es (robots.txt allows
# it) lists every deputy of the legislature with codParlamentario, keyed
# by "Surnames, Name" exactly as es_members.name; the photo is filed by it.
ES_SEARCH = ("https://www.congreso.es/es/busqueda-de-diputados?p_p_id=diputadomodule&"
             "p_p_lifecycle=2&p_p_state=normal&p_p_mode=view&p_p_resource_id=searchDiputados&"
             "p_p_cacheability=cacheLevelPage&_diputadomodule_idLegislatura={leg}&"
             "_diputadomodule_genero=0&_diputadomodule_grupo=all&_diputadomodule_tipo=0&"
             "_diputadomodule_nombre=&_diputadomodule_apellidos=&_diputadomodule_formacion=all&"
             "_diputadomodule_filtroProvincias=%5B%5D&_diputadomodule_nombreCircunscripcion=")
ES_LEG = "15"
_es_cache = {}


def _es_list(client):
    if "rows" not in _es_cache:
        got = client.get_json(ES_SEARCH.format(leg=ES_LEG), FEED, "es-diputados", archive=False)
        _es_cache["rows"] = [r for r in (got or {}).get("data") or []
                             if not (r.get("fchBaja") or "").strip()]
    return _es_cache["rows"]


def _es_members(client, conn, log):
    return [(r["apellidosNombre"], r["apellidosNombre"], str(r["codParlamentario"]))
            for r in _es_list(client) if r.get("apellidosNombre") and r.get("codParlamentario")]


def _es_photo(key, name, hint, index):
    cod = index or hint
    if not cod or not str(cod).isdigit():
        return None, None
    return ("https://www.congreso.es/docu/imgweb/diputados/{0}_{1}.jpg".format(cod, ES_LEG),
            "https://www.congreso.es/es/busqueda-de-diputados?p_p_id=diputadomodule&"
            "_diputadomodule_mostrarFicha=true&codParlamentario={0}&idLegislatura={1}".format(
                cod, ES_LEG))


def _es_index(client, members, log):
    by_name = {r["apellidosNombre"]: str(r["codParlamentario"]) for r in _es_list(client)
               if r.get("apellidosNombre")}
    return {k: by_name[k] for k in members if k in by_name}


# Bolivia, Senate: the Senate's own API lists the senators (titulares and
# suplentes) with foto_perfil; matched to the store by the full name.
BO_API = "https://apisi.senado.gob.bo/page/senadores"


def _bo_index(client, members, log):
    """{member key: foto_perfil}: the store keys a senator 'senado/<id>' by
    the API's own record id (bo_members.source_id)."""
    got = client.get_json(BO_API, FEED, "bo-senadores", archive=False) or {}
    by_id = {str(r.get("id")): r["foto_perfil"] for r in got.get("data") or []
             if r.get("foto_perfil")}
    return {key: by_id[key.split("/")[-1]] for key in members if key.split("/")[-1] in by_id}


def _bo_photo(key, name, hint, index):
    if not index:
        return None, None
    return "https://apisi.senado.gob.bo/" + quote(index.lstrip("/"), safe="/"), \
        "https://senado.gob.bo/"


# Switzerland: parlament.ch files the portrait under the member's
# PersonIdCode, which equals the PersonNumber the store keys by only for
# members first elected since about 2019 (Pierre-Yves Maillard: number 491,
# code 2513); so src/portraits._ch found 22 of 150. The documented OData
# service (ws.parlament.ch, src/robots_guard.DOCUMENTED_APIS) gives the code
# for every sitting member in one paged read.
CH_ODATA = ("https://ws.parlament.ch/odata.svc/MemberCouncil?$filter=Active%20eq%20true%20and%20"
            "Language%20eq%20'DE'&$select=PersonNumber,PersonIdCode&$format=json")


def _ch_index(client, members, log):
    out, url, pages = {}, CH_ODATA, 0
    while url and pages < 20:
        got = client.get_json(url, FEED, "ch-membercouncil-{0}".format(pages), archive=False) or {}
        d = got.get("d") or {}
        for r in d.get("results") or []:
            if r.get("PersonNumber") is not None and r.get("PersonIdCode") is not None:
                out[str(r["PersonNumber"])] = str(r["PersonIdCode"])
        url = d.get("__next")
        pages += 1
    return {k: out[k] for k in members if k in out}


def _ch_photo(key, name, hint, index):
    code = index or (str(key) if str(key).isdigit() else None)
    if not code or not str(code).isdigit():
        return None, None
    return ("https://www.parlament.ch/SiteCollectionImages/profil/portrait-260/{0}.jpg".format(code),
            "https://www.parlament.ch/de/biografie?CouncillorId={0}".format(key))


# --- the devolved chambers (23 October 2026: Chris, 'Find me profile images for MLAs, MSs
# and MSPs') -------------------------------------------------------------------------------
#
# The UK edition's devolved vote pages (sp-votes.html, sd-votes.html,
# ni-votes.html, src/uk_vote_pages.py) and the Politician Profiles
# (src/politicians.py) key each member by the store's person_id, so each
# chamber is its own "country" here under the vote page's code: 'sp'
# (sp_members.person_id, the Scottish Parliament's PersonID), 'sd'
# (sd_members.person_id, the parlparse id 'uk.org.publicwhip/person/<n>')
# and 'ni' (ni_members.person_id, the Assembly's PersonId). Licences read on
# 23 October 2026 (docs/portraits-logos-licences.md).

# Scotland: the Parliament's open data member list (data.parliament.scot/api/
# members, the holyrood collector's own source; one read a run) names each
# MSP's official portrait (PhotoURL, on the Parliament's Third Light picture
# library: every one of the 129 sitting MSPs had one on 11 September 2026).
SP_MEMBERS = "https://data.parliament.scot/api/members"
SP_TERMS = "https://www.parliament.scot/about/copyright"


def _sp_index(client, members, log):
    got = client.get_json(SP_MEMBERS, FEED, "sp-members", archive=False) or []
    out = {}
    for r in got if isinstance(got, list) else []:
        url = (r.get("PhotoURL") or "").strip()
        if r.get("PersonID") is not None and url.startswith("https://"):
            out[str(r["PersonID"])] = url
    return {k: out[k] for k in members if k in out}


def _sp_photo(key, name, hint, index):
    if not index or not str(key).isdigit():
        return None, None
    return index, "{0}/{1}".format(SP_MEMBERS, key)


# Northern Ireland: the Assembly's open data (data.niassembly.gov.uk, the NI
# collector's source) gives each MLA's MemberImgUrl as
# aims.niassembly.gov.uk/images/mla/<PersonId>_s.jpg (a 112 x 149 portrait;
# read 23 October 2026), so the URL is built from the store's key; the page
# is the member's AIMS record (the URL Wikidata's P5870 formatter gives).
NI_TERMS = "https://www.niassembly.gov.uk/about-the-assembly/corporate-information/copyright"
NI_PHOTO = _id_photo("https://aims.niassembly.gov.uk/images/mla/{k}_s.jpg",
                     "https://aims.niassembly.gov.uk/mlas/details.aspx?&aff=&per={k}&sel=&ind=0"
                     "&prv=0")

# Wales: the Senedd releases its Members' photos under CC BY 4.0 (with its own
# conditions: never to ridicule, shock or offend), but serves them only from
# business.senedd.wales (senedd.wales/people/<id> names
# business.senedd.wales/UserData/.../Info0000<id>/bigpic.jpg), and that host
# answers our User-Agent with 403, robots.txt included (tools/sd_members.py
# found the same WAF). So the official route is held and every MS takes the
# Wikimedia Commons fallback below, where the Senedd Commission's own 2026
# official photos are filed under the same CC BY 4.0.
SD_TERMS = ("https://senedd.cymru/commission/access-to-information/"
            "copyright-and-conditions-of-use-information-photos-of-members-of-the-senedd/")

IT_LEG = "19"
BE_LEG = "56"


def _r(cc, chamber, legislature, cls, licence, terms, credit, members=None, **kw):
    return Route(cc, chamber, legislature, cls, licence, terms, credit, members, **kw)


_P = pt.SOURCES
UNCLEAR = pt.UNCLEAR_CREDIT

ROUTES = {
    "ca": [
        # The House's official portraits first (8 November 2026, Chris), its
        # Wikimedia Commons route the fallback (MIGRATE_RIDS moves the photos
        # it gave while it was the only route).
        _r("ca", "House of Commons", "45th Parliament", "unclear_used",
           "no photo licence published; the House's notices bar commercial use "
           "(used on Chris's instruction, 12 October 2026)",
           "https://www.ourcommons.ca/en/important-notices",
           "House of Commons of Canada (official portrait; non-commercial use)",
           "SELECT person_id, name, constituency FROM ca_members WHERE sitting = 1 "
           "AND person_id NOT LIKE 'openparliament:%'", photo_from_page=_ca_house),
        _r("ca", "House of Commons (Wikimedia Commons)", "45th Parliament", "attribution",
           "free licences only (CC0, public domain, CC BY, CC BY-SA), each photo's own, "
           "from Wikimedia Commons via Wikidata",
           COMMONS_TERMS,
           "Wikimedia Commons (each photo's author and licence on its card and the photo "
           "credits page)",
           "SELECT person_id, name, constituency FROM ca_members WHERE sitting = 1 "
           "AND person_id NOT LIKE 'openparliament:%'",
           photo=_ca_commons_photo, index=_ca_commons_index, per_photo=True, fallback=True),
        _r("ca", "Senate", "45th Parliament", "internal",
           "educational, research, review or news reporting use (Senate IP notice)",
           "https://sencanada.ca/en/intellectual-property/",
           "Senate of Canada (official portrait; non-commercial use)",
           "SELECT person_id, name, NULL FROM ca_senators WHERE last_seen = "
           "(SELECT MAX(last_seen) FROM ca_senators)", photo_from_page=_ca_senate),
    ],
    "us": [
        _r("us", "Congress", "119th Congress", "attribution",
           "public domain (GPO), via the unitedstates/images project",
           "https://github.com/unitedstates/images",
           "U.S. Government Publishing Office (public domain), via unitedstates/images",
           "SELECT bioguide, name, chamber FROM us_members WHERE last_seen = "
           "(SELECT MAX(last_seen) FROM us_members)",
           photo=_id_photo("https://unitedstates.github.io/images/congress/225x275/{k}.jpg",
                           "https://bioguide.congress.gov/search/bio/{k}", r"[A-Z]\d{6}")),
    ],
    "ie": [
        _r("ie", "Houses of the Oireachtas", "34th Dáil, 27th Seanad", "attribution",
           "Oireachtas (Open Data) PSI Licence (CC BY 4.0), Houses-owned images",
           "https://www.oireachtas.ie/en/open-data/license/",
           "Houses of the Oireachtas (Oireachtas Open Data PSI Licence)",
           "SELECT member_code, name, house FROM ie_members WHERE end_date IS NULL OR end_date = ''",
           photo=_id_photo("https://data.oireachtas.ie/ie/oireachtas/member/id/{q}/image/large",
                           "https://www.oireachtas.ie/en/members/member/{q}/", r"[^/\s]+")),
    ],
    "au": [
        _r("au", "Parliament of Australia", "48th Parliament", "unclear_used",
           "licence unclear (12 Oct 2026 decision)", "https://www.aph.gov.au/",
           UNCLEAR.format("Parliament of Australia"),
           "SELECT person_id, name, house FROM au_members WHERE current = 1",
           hold="aph.gov.au answers 403 to every request; no other official source"),
    ],
    "eu": [
        _r("eu", "European Parliament", "10th term", "attribution",
           "reuse with the source acknowledged (EP legal notice)",
           "https://www.europarl.europa.eu/legal-notice/en/",
           "© European Union, Source: European Parliament",
           lambda conn: _eu_sitting(conn),
           photo=_id_photo("https://www.europarl.europa.eu/mepphoto/{k}.jpg",
                           "https://www.europarl.europa.eu/meps/en/{k}")),
    ],
    "de": [
        _r("de", "Bundestag", "21. Wahlperiode", "attribution",
           "private and commercial non-advertising use with credit (Bundestag Bildnutzung)",
           "https://www.bundestag.de/bildnutz", "Deutscher Bundestag (official portrait)",
           "SELECT person_id, name, NULL FROM de_members WHERE parliament = '5' AND sitting = 1 "
           "AND legislature = (SELECT MAX(CAST(legislature AS INTEGER)) FROM de_members WHERE "
           "parliament = '5')", photo_from_page=_de_photo, index=_de_index),
    ],
    "fr": [
        _r("fr", "Assemblée nationale and Sénat", "17e législature", "not_allowed",
           _P["fr"].licence, _P["fr"].terms_url, "",
           "SELECT acteur_ref, name, chamber FROM fr_members WHERE current = 1",
           hold="photographs need prior agreement (not allowed; Chris, 12 October 2026)"),
    ],
    "es": [
        _r("es", "Congreso de los Diputados", "XV Legislatura", "attribution",
           _P["es"].licence, _P["es"].terms_url, _P["es"].credit,
           "SELECT name, name, NULL FROM es_members WHERE baja IS NULL AND legislature = "
           "(SELECT MAX(legislature) FROM es_members)",
           photo=_es_photo, index=_es_index, source_members=_es_members),
    ],
    "it": [
        _r("it", "Camera dei deputati", "XIX Legislatura", "internal", _P["it"].licence,
           _P["it"].terms_url, "Fonte: Camera dei deputati",
           "SELECT member_key, name, camera_id FROM it_members WHERE chamber = 'camera' AND "
           "last_seen = (SELECT MAX(last_seen) FROM it_members WHERE chamber = 'camera')",
           photo=lambda key, name, hint, index: (
               ("https://documenti.camera.it/_dati/leg{0}/schededeputatinuovosito/fotoDefinitivo/"
                "big/d{1}.jpg".format(IT_LEG, hint),
                "https://www.camera.it/leg{0}/29?shadow_deputato={1}".format(IT_LEG, hint))
               if hint and str(hint).isdigit() else (None, None))),
        _r("it", "Senato della Repubblica", "XIX Legislatura", "internal", _P["it"].licence,
           "https://www.senato.it/guida-al-sito/avviso-legale", "Fonte: Senato della Repubblica",
           "SELECT member_key, name, NULL FROM it_members WHERE chamber = 'senato' AND "
           "last_seen = (SELECT MAX(last_seen) FROM it_members WHERE chamber = 'senato')",
           # Asked again since 22 October 2026 (Chris, Commons for every
           # chamber): internal use, as decided on 12 October 2026 for the
           # Camera and the Senato (docs/portraits-logos-licences.md); paced
           # 2.5 s, left for the run at the first refusal (HOST_PACE,
           # HOST_STRIKE_LIMIT), Wikimedia Commons the fallback.
           photo=_it_senate_photo),
    ],
    "pt": [
        _r("pt", "Assembleia da República", "XVII Legislatura", "unclear_used", _P["pt"].licence,
           _P["pt"].terms_url, _P["pt"].credit,
           "SELECT cad_id, name, NULL FROM pt_members WHERE situation LIKE 'Efetiv%' AND "
           "legislature = (SELECT MAX(legislature) FROM pt_members)",
           photo=_portraits_route(pt._pt)),
    ],
    "nl": [
        _r("nl", "Tweede Kamer", "2025-", "internal", _P["nl"].licence, _P["nl"].terms_url,
           _P["nl"].credit,
           "SELECT persoon_id, name, NULL FROM nl_members WHERE last_seen = "
           "(SELECT MAX(last_seen) FROM nl_members)", photo=_portraits_route(pt._nl)),
    ],
    "be": [
        _r("be", "Chambre des représentants / Kamer", "56e législature", "unclear_used",
           "no portrait terms found", "https://www.lachambre.be/",
           UNCLEAR.format("Chambre des représentants / Kamer"),
           "SELECT member_key, name, NULL FROM be_members WHERE current = 1",
           photo=_id_photo("https://www.lachambre.be/site/wwwroot/images/cv/PERSON_ID_"
                           + BE_LEG + "/{k}.jpg",
                           "https://www.lachambre.be/kvvcr/showpage.cfm?section=/depute&"
                           "language=fr&cfm=cvview54.cfm?key={k}&lactivity=" + BE_LEG,
                           r"[0-9A-Za-z]{3,8}")),
        _r("be", "Sénat / Senaat", "8e législature (2024-2029)", "attribution",
           "free licences only (CC0, public domain, CC BY, CC BY-SA), each photo's own, "
           "from Wikimedia Commons via Wikidata",
           COMMONS_TERMS,
           "Wikimedia Commons (each photo's author and licence on its card and the photo "
           "credits page)",
           "SELECT senator_key, name, NULL FROM be_senators WHERE current = 1",
           photo=_commons_photo, index=_be_senate_index, per_photo=True),
    ],
    "at": [
        _r("at", "Nationalrat and Bundesrat", "XXVIII. GP", "internal", _P["at"].licence,
           _P["at"].terms_url, _P["at"].credit,
           "SELECT pad, name, chamber FROM at_members WHERE last_seen = "
           "(SELECT MAX(last_seen) FROM at_members)",
           photo_from_page=_portraits_page_route(pt._at_from_page)),
    ],
    "ch": [
        _r("ch", "Bundesversammlung", "52. Legislatur", "internal", _P["ch"].licence,
           _P["ch"].terms_url, _P["ch"].credit,
           "SELECT person_number, first_name || ' ' || last_name, council FROM ch_members "
           "WHERE active = 1", photo=_ch_photo, index=_ch_index),
    ],
    "pl": [
        _r("pl", "Sejm", "X kadencja", "unclear_used", _P["pl"].licence, _P["pl"].terms_url,
           _P["pl"].credit, "SELECT mp_key, name, NULL FROM pl_members WHERE active = 1",
           photo=_portraits_route(pt._pl)),
    ],
    "sk": [
        _r("sk", "Národná rada SR", "9. volebné obdobie", "not_allowed", _P["sk"].licence,
           _P["sk"].terms_url, "", "SELECT mp_id, name, NULL FROM sk_members",
           hold="all rights reserved (not allowed); www.nrsr.sk admits programs to /opendata/ "
                "only, which has no photos"),
    ],
    "hr": [
        _r("hr", "Hrvatski sabor", "11. saziv", "attribution", _P["hr"].licence,
           _P["hr"].terms_url, _P["hr"].credit,
           "SELECT slug, name, NULL FROM hr_members WHERE mandate = 'Aktivan'",
           photo_from_page=_portraits_page_route(pt._hr_from_page)),
    ],
    "hu": [
        _r("hu", "Országgyűlés", "2026-2030", "unclear_used", _P["hu"].licence,
           _P["hu"].terms_url, _P["hu"].credit,
           "SELECT member_id, name, NULL FROM hu_members WHERE current = 1",
           hold="parlament.hu answers programs with a CAPTCHA (the Mini's W-API token reads "
                "data, and its member services carry no photo we have seen)"),
    ],
    "br": [
        _r("br", "Câmara dos Deputados and Senado Federal", "57ª Legislatura", "attribution",
           _P["br"].licence, _P["br"].terms_url, _P["br"].credit,
           "SELECT member_key, name, chamber FROM br_members WHERE in_office = 1",
           photo=_portraits_route(pt._br)),
    ],
    "ar": [
        _r("ar", "Senado de la Nación", "2025-2027", "unclear_used", "no terms found",
           "https://www.senado.gob.ar/", UNCLEAR.format("Honorable Senado de la Nación"),
           "SELECT member_key, name, NULL FROM ar_members WHERE chamber = 'senado' AND current = 1",
           photo=_id_photo("https://www.senado.gob.ar/bundles/senadosenadores/images/fsenaG/{k}.gif",
                           "https://www.senado.gob.ar/senadores/senador/{k}", r"\d+", strip="sen/")),
        _r("ar", "Cámara de Diputados", "2025-2027", "attribution", _P["ar"].licence,
           _P["ar"].terms_url, _P["ar"].credit,
           "SELECT member_key, name, NULL FROM ar_members WHERE chamber = 'diputados' AND "
           "current = 1",
           hold="no sitting deputies in the store yet, and the hcdn.gob.ar hosts are the "
                "Mini's scheduled monitor's only (AR4)"),
    ],
    "mx": [
        _r("mx", "Cámara de Diputados", "LXVI Legislatura", "unclear_used", _P["mx"].licence,
           _P["mx"].terms_url, _P["mx"].credit,
           # SITL refuses UK addresses (X9): read through the Mexican
           # in-country route since 10 December 2026 (config/geo_routes.yaml,
           # docs/geo-routes.md). The curricula page names the photo, whose
           # number is not the dipt; deputies known only by name (dipt 0,
           # from the Gaceta's vote lists) have no page.
           "SELECT member_key, name, NULL FROM mx_members WHERE legislature = "
           "(SELECT MAX(legislature) FROM mx_members) AND dipt > 0",
           photo_from_page=_page_photo(
               r"""<img[^>]*src=\s*["']?(\.?/?fotos_[a-z0-9_]+/\d+_foto_[a-z]+\.jpe?g)""",
               page_fmt="https://sitl.diputados.gob.mx/LXVI_leg/curricula.php?dipt={k}")),
    ],
    "cl": [
        _r("cl", "Cámara de Diputadas y Diputados and Senado", "2026-2030", "unclear_used",
           _P["cl"].licence, _P["cl"].terms_url, _P["cl"].credit,
           "SELECT member_key, name, chamber FROM cl_members",
           hold="camara.cl answers 403 to its photo service; senado.cl answers with a "
                "Cloudflare challenge; the open-data services carry no photo"),
    ],
    "co": [
        _r("co", "Cámara and Senado", "2026-2030", "unclear_used", _P["co"].licence,
           _P["co"].terms_url, _P["co"].credit, "SELECT member_key, name, chamber FROM co_members",
           hold="the store keys members by name from datos.gov.co; neither chamber's site "
                "files a photo by anything we hold (no route found)"),
    ],
    "pe": [
        _r("pe", "Congreso de la República", "2026-2031", "unclear_used", _P["pe"].licence,
           _P["pe"].terms_url, _P["pe"].credit,
           "SELECT member_key, name, link FROM pe_members WHERE status = 'en-ejercicio'",
           photo_from_page=_page_photo(OG_IMAGE)),
    ],
    "ec": [
        _r("ec", "Asamblea Nacional", "2025-2029", "unclear_used", _P["ec"].licence,
           _P["ec"].terms_url, _P["ec"].credit, "SELECT name_key, name, NULL FROM ec_roster",
           hold="the store keys members by name; the Asamblea's photos are private files "
                "with tokens"),
    ],
    "gt": [
        _r("gt", "Congreso de la República", "2024-2028", "unclear_used", _P["gt"].licence,
           _P["gt"].terms_url, _P["gt"].credit, "SELECT member_id, name, NULL FROM gt_members",
           hold="congreso.gob.gt answers 403"),
    ],
    "sv": [
        _r("sv", "Asamblea Legislativa", "2024-2027", "unclear_used", _P["sv"].licence,
           _P["sv"].terms_url, _P["sv"].credit, "SELECT member_id, name, NULL FROM sv_members",
           hold="asamblea.gob.sv is unreachable (certificate error)"),
    ],
    "uy": [
        _r("uy", "Parlamento", "XLX Legislatura", "unclear_used", _P["uy"].licence,
           _P["uy"].terms_url, _P["uy"].credit, "SELECT name, name, NULL FROM uy_members",
           hold="parlamento.gub.uy answers 403, and the store keys members by name"),
    ],
    "do": [
        _r("do", "Cámara de Diputados and Senado", "2024-2028", "not_allowed", _P["do"].licence,
           _P["do"].terms_url, "", "SELECT member_key, name, NULL FROM do_members",
           hold="all rights reserved; the Senado's robots.txt bars us (not allowed)"),
    ],
    "hn": [
        _r("hn", "Congreso Nacional", "2026-2030", "not_allowed", "all rights reserved",
           "https://www.congresonacional.hn/", "",
           "SELECT user_id, display_name, NULL FROM hn_members WHERE is_active = 1",
           hold="all rights reserved (not allowed)"),
    ],
    "bo": [
        _r("bo", "Cámara de Senadores", "2025-2030", "unclear_used", "no terms found",
           "https://senado.gob.bo/", UNCLEAR.format("Cámara de Senadores de Bolivia"),
           "SELECT member_key, name, NULL FROM bo_members WHERE chamber = 'senado'",
           photo=_bo_photo, index=_bo_index),
        _r("bo", "Cámara de Diputados", "2025-2030", "not_allowed", "all rights reserved",
           "https://diputados.gob.bo/", "",
           "SELECT member_key, name, NULL FROM bo_members WHERE chamber = 'diputados'",
           hold="all rights reserved (not allowed)"),
    ],
    "pa": [
        _r("pa", "Asamblea Nacional", "2024-2029", "unclear_used", "no terms read",
           "https://www.asamblea.gob.pa/", UNCLEAR.format("Asamblea Nacional de Panamá"),
           "SELECT member_id, name, slug FROM pa_members",
           photo_from_page=_pa_page),
    ],
    # The UK's devolved chambers, one code each as the vote pages key them
    # (23 October 2026: Chris, 'Find me profile images for MLAs, MSs and MSPs').
    "sp": [
        _r("sp", "Scottish Parliament", "Session 7 (2026-)", "attribution",
           "Scottish Parliament Copyright Licence (aligned with OGL v3.0); images not for party "
           "political purposes or advertising endorsement",
           SP_TERMS,
           "Scottish Parliament (official portrait). Contains information licensed under the "
           "Scottish Parliament Copyright Licence",
           "SELECT person_id, name, NULL FROM sp_members WHERE is_current = 1",
           photo=_sp_photo, index=_sp_index),
    ],
    "sd": [
        _r("sd", "Senedd Cymru", "Seventh Senedd (2026-)", "attribution",
           "CC BY 4.0 with the Senedd's conditions (never to ridicule, shock or offend)",
           SD_TERMS, "Senedd Commission / Comisiwn y Senedd (CC BY 4.0)",
           "SELECT person_id, name, NULL FROM sd_members WHERE end_date IS NULL",
           hold="business.senedd.wales, the only host serving the Members' photos, answers our "
                "User-Agent with 403 (robots.txt included); Wikimedia Commons stands in"),
    ],
    "ni": [
        _r("ni", "Northern Ireland Assembly", "Seventh Assembly (2022-)", "internal",
           "non-commercial reuse without permission; not for advertising, endorsement, "
           "commercial gain or party political purposes (Assembly copyright guidelines)",
           NI_TERMS,
           "Parliamentary copyright images are reproduced with the permission of the Northern "
           "Ireland Assembly Commission",
           "SELECT person_id, COALESCE(display_name, name), NULL FROM ni_members WHERE "
           "last_seen = (SELECT MAX(last_seen) FROM ni_members)",
           photo=NI_PHOTO),
    ],
}



def _eu_sitting(conn):
    """MEPs with an open term-10 seat in the EP's service rows; every stored
    MEP last seen on the latest read when the service rows are not there."""
    from src import member_profiles as mp
    rows = mp._eu_members(conn)
    if any(r[5] is not None for r in rows):
        return [(r[0], r[1], None) for r in rows if r[5]]
    last = conn.execute("SELECT MAX(last_seen) FROM eu_meps").fetchone()[0]
    return [(k, n, None) for k, n in conn.execute(
        "SELECT person_id, name FROM eu_meps WHERE last_seen = ?", (last,))]


# --- Wikimedia Commons for every chamber ---------------------------------------------------
#
# 22 October 2026 (Chris, Commons for every chamber): the Canadian House's
# Commons route (above) extended to every chamber whose official photos are
# refused, reserved or unreachable, and as a FALLBACK behind the official
# routes that leave members without a photo (the European Parliament's bot
# check, a few US, German and Camera members, the Italian Senate when it
# refuses). Official photos stay first wherever a route is fetched. France's
# official photos need prior agreement; Commons files are independent free
# works, each under its own licence, so they are fine.
#
# One row per chamber: (country, chamber, legislature, members, Wikidata).
# MEMBERS is an SQL over the store giving (key, name, own id, area) for the
# sitting members, the key as the country's official route keys them (or a
# function of the connection giving the same). WIKIDATA is a
# src/wikidata_members.Chamber: the position item(s) (P39), the current term
# item(s) (P2937) and the current and previous terms' first days, and the
# matching key, best first: the parliament's own member ID when Wikidata has
# a property for it AND the store holds it (id_prop), else the area (P768
# against the store's constituency, department or state) and name, else the
# name alone when no other current item or sitting member fits. Position
# items, term items and ID properties read on Wikidata on 22 October 2026.
# Batched: one SPARQL request per chamber, one Commons API request per 50
# files (maxlag=5), a second apart; nothing at all when no member is
# without a photo.
from src import wikidata_members as _wm  # noqa: E402

_C = _wm.Chamber
_LATEST = "last_seen = (SELECT MAX(last_seen) FROM {t} WHERE chamber = '{c}')"

COMMONS_CHAMBERS = [
    # Australia: the APH Parliamentary Handbook ID (au_members.phid, P10020).
    ("au", "House of Representatives and Senate", "48th Parliament",
     "SELECT person_id, name, phid, electorate FROM au_members WHERE current = 1",
     _C(("Q18912794", "Q6814428"), since="2025-07-22", recent="2022-07-26", id_prop="P10020")),
    ("ar", "Cámara de Diputados", "2025-2027",
     "SELECT member_key, name, NULL, province FROM ar_members WHERE chamber = 'diputados' AND "
     "current = 1",
     _C(("Q18229570",), since="2025-12-10", recent="2023-12-10", langs="es,en")),
    ("bo", "Cámara de Diputados", "2025-2030",
     "SELECT member_key, name, NULL, NULL FROM bo_members WHERE chamber = 'diputados'",
     _C(("Q20081432",), since="2025-11-08", recent="2020-11-08", langs="es,en")),
    ("cl", "Cámara de Diputadas y Diputados", "2026-2030",
     "SELECT member_key, name, NULL, NULL FROM cl_members WHERE chamber = 'camara' AND "
     + _LATEST.format(t="cl_members", c="camara"),
     _C(("Q18067639",), terms=("Q137384458",), since="2026-03-11", recent="2022-03-11",
        langs="es,en")),
    ("cl", "Senado", "2026-2030",
     "SELECT member_key, name, NULL, NULL FROM cl_members WHERE chamber = 'senado' AND "
     + _LATEST.format(t="cl_members", c="senado"),
     # half the Senate was elected in 2021 and sits until 2030
     _C(("Q18882653",), terms=("Q137384458",), since="2022-03-11", recent="2018-03-11",
        langs="es,en")),
    ("co", "Cámara de Representantes", "2026-2030",
     "SELECT member_key, name, NULL, department FROM co_members WHERE chamber = 'camara'",
     _C(("Q18960607",), since="2026-07-20", recent="2022-07-20", langs="es,en")),
    ("co", "Senado", "2026-2030",
     "SELECT member_key, name, NULL, NULL FROM co_members WHERE chamber = 'senado'",
     _C(("Q19254253",), since="2026-07-20", recent="2022-07-20", langs="es,en")),
    ("do", "Cámara de Diputados and Senado", "2024-2028",
     "SELECT member_key, name, NULL, province FROM do_members",
     _C(("Q21328590", "Q21295132"), since="2024-08-16", recent="2020-08-16", langs="es,en")),
    ("ec", "Asamblea Nacional", "2025-2029",
     "SELECT name_key, name, NULL, constituency FROM ec_roster",
     _C(("Q21295982",), since="2025-05-14", recent="2021-05-14", langs="es,en")),
    # France: each chamber's own ID. The Assemblée's (fr_members.acteur_ref
    # 'PA1008', P4123 '1008'); the Sénat's matricule (acteur_ref '21071F'),
    # which ends the senat.fr ID (P1808 'senateur/aeschlimann_marie_do21071f').
    # Read on 22 October 2026, 327 sitting senators had an item with that ID
    # but only 176 a senator (P39) statement, so for the Sénat every item with
    # a matricule-form P1808 is read (id_any, some 620 items) and the ID alone
    # matches it (with a word of the name in common).
    ("fr", "Assemblée nationale", "17e législature",
     "SELECT acteur_ref, name, acteur_ref, department FROM fr_members WHERE current = 1 AND "
     "chamber = 'an'",
     _C(("Q3044918",), terms=("Q126471296",), since="2024-07-18", recent="2022-06-28",
        id_prop="P4123", id_strip="PA", langs="fr,en")),
    ("fr", "Sénat", "2023-2029",
     "SELECT acteur_ref, name, acteur_ref, department FROM fr_members WHERE current = 1 AND "
     "chamber = 'senat'",
     _C(("Q14828018",), since="2023-10-02", recent="2020-10-01", id_prop="P1808",
        id_regex=r"(\d{5}[a-z])$", id_any=r"[0-9]{5}[a-z]$", langs="fr,en")),
    ("gt", "Congreso de la República", "2024-2028",
     "SELECT member_id, name, NULL, distrito FROM gt_members",
     _C(("Q18277108",), since="2024-01-14", recent="2020-01-14", langs="es,en")),
    ("hn", "Congreso Nacional", "2026-2030",
     "SELECT user_id, display_name, NULL, departamento FROM hn_members WHERE is_active = 1",
     _C(("Q19300340",), since="2026-01-25", recent="2022-01-25", langs="es,en")),
    # Hungary: the Országgyűlés's own ID (hu_members.member_id 'a011', P4966).
    ("hu", "Országgyűlés", "2026-2030",
     "SELECT member_id, name, member_id, county FROM hu_members WHERE current = 1",
     _C(("Q17590876",), terms=("Q138412026",), since="2026-05-09", recent="2022-05-02",
        id_prop="P4966", langs="hu,en")),
    ("mx", "Cámara de Diputados", "LXVI Legislatura",
     "SELECT member_key, name, NULL, entidad FROM mx_members WHERE legislature = "
     "(SELECT MAX(legislature) FROM mx_members)",
     _C(("Q18534310",), terms=("Q126283695",), since="2024-08-29", recent="2021-08-29",
        langs="es,en")),
    ("sk", "Národná rada SR", "9. volebné obdobie",
     "SELECT mp_id, name, NULL, NULL FROM sk_members",
     _C(("Q19967563",), since="2023-10-25", recent="2020-03-20", langs="sk,en")),
    ("sv", "Asamblea Legislativa", "2024-2027",
     "SELECT member_id, name, NULL, department FROM sv_members",
     _C(("Q21328618",), since="2024-05-01", recent="2021-05-01", langs="es,en")),
    ("uy", "Cámara de Representantes", "XLX Legislatura",
     "SELECT name, name, NULL, departamento FROM uy_members WHERE chamber = 'representantes'",
     _C(("Q19930720",), terms=("Q131393934",), since="2025-02-15", recent="2020-02-15",
        langs="es,en")),
    # Fallbacks behind official routes that are fetched: the official photo
    # stays first, Commons only for the members it leaves.
    ("eu", "European Parliament", "10th term",
     lambda conn: [(k, n, k, None) for k, n, _h in _eu_sitting(conn)],
     _C(("Q27169",), terms=("Q114425478",), since="2024-07-16", recent="2019-07-02",
        id_prop="P1186")),
    ("us", "Congress", "119th Congress",
     "SELECT bioguide, name, bioguide, NULL FROM us_members WHERE last_seen = "
     "(SELECT MAX(last_seen) FROM us_members)",
     _C(("Q13218630", "Q4416090"), terms=("Q113893555",), since="2025-01-03",
        id_prop="P1157")),
    # Germany: abgeordnetenwatch's politician ID (de_members.politician_id, P5355).
    ("de", "Bundestag", "21. Wahlperiode",
     "SELECT person_id, name, politician_id, NULL FROM de_members WHERE parliament = '5' AND "
     "sitting = 1 AND legislature = (SELECT MAX(CAST(legislature AS INTEGER)) FROM de_members "
     "WHERE parliament = '5')",
     _C(("Q1939555",), terms=("Q124661964",), since="2025-03-25", id_prop="P5355",
        langs="de,en")),
    ("it", "Camera dei deputati", "XIX Legislatura",
     "SELECT member_key, name, camera_id, NULL FROM it_members WHERE chamber = 'camera' AND "
     + _LATEST.format(t="it_members", c="camera"),
     _C(("Q18558478",), terms=("Q114381503",), since="2022-10-13", id_prop="P1341",
        langs="it,en")),
    # Italy, Senate: the Senate's own ID (it_members 'S:32600', P2549).
    ("it", "Senato della Repubblica", "XIX Legislatura",
     "SELECT member_key, name, member_key, NULL FROM it_members WHERE chamber = 'senato' AND "
     + _LATEST.format(t="it_members", c="senato"),
     _C(("Q13653224",), terms=("Q114381503",), since="2022-10-13", id_prop="P2549",
        id_strip="S:", langs="it,en")),
    # Poland's Sejm (full on 22 October 2026; Wikidata keeps no Sejm ID
    # property, and few 10th-term qualifiers, so the name decides).
    ("pl", "Sejm", "X kadencja",
     "SELECT mp_key, name, NULL, NULL FROM pl_members WHERE active = 1",
     _C(("Q19269361",), terms=("Q123110896",), since="2023-11-13", recent="2019-11-12",
        langs="pl,en")),
    # The UK's devolved chambers (23 October 2026: Chris, 'Find me profile
    # images for MLAs, MSs and MSPs'). Position items read on Wikidata that
    # day. Wales: every MS (the official route is held); its items carry the
    # TheyWorkForYou ID (P2171), the parlparse number the store keys by, and
    # the Senedd ID (P4651), which the store does not hold. Scotland: a
    # fallback behind the Parliament's own portraits; Wikidata keeps no
    # Scottish Parliament ID property, so the region or constituency and the
    # name decide. Northern Ireland: a fallback; the Assembly's own PersonId
    # is Wikidata's Northern Ireland Assembly ID (P5870).
    ("sd", "Senedd Cymru", "Seventh Senedd (2026-)",
     "SELECT person_id, name, person_id, post FROM sd_members WHERE end_date IS NULL",
     _C(("Q139980843",), since="2026-05-07", id_prop="P2171",
        id_strip="uk.org.publicwhip/person/", langs="en,cy")),
    ("sp", "Scottish Parliament", "Session 7 (2026-)",
     "SELECT person_id, CASE WHEN instr(name, ', ') > 0 THEN COALESCE(preferred_name, "
     "substr(name, instr(name, ', ') + 2)) || ' ' || substr(name, 1, instr(name, ', ') - 1) "
     "ELSE name END, NULL, constituency FROM sp_members WHERE is_current = 1",
     _C(("Q139718506",), since="2026-05-07", recent="2021-05-13")),
    ("ni", "Northern Ireland Assembly", "Seventh Assembly (2022-)",
     "SELECT person_id, COALESCE(display_name, name), person_id, constituency FROM ni_members "
     "WHERE last_seen = (SELECT MAX(last_seen) FROM ni_members)",
     _C(("Q3272410",), terms=("Q115176481",), since="2022-05-13", recent="2017-03-13",
        id_prop="P5870")),
]


def _commons_members(sql):
    def members(conn):
        rows = sql(conn) if callable(sql) else conn.execute(sql).fetchall()
        return [(r[0], r[1], (r[2], r[3])) for r in rows]
    return members


def commons_route(cc, chamber, legislature, sql, cfg):
    """The Route for one COMMONS_CHAMBERS row: a fallback behind the
    country's other routes, each photo under its own free licence."""
    terms = "free licences only (CC0, public domain, CC BY, CC BY-SA{0}), each photo's own, " \
            "from Wikimedia Commons via Wikidata".format(
                ", or the European Parliament's own" if cc == "eu" else "")
    return Route(cc, chamber + " (Wikimedia Commons)", legislature, "attribution",
                 terms, COMMONS_TERMS,
                 "Wikimedia Commons (each photo's author and licence on its card and the photo "
                 "credits page)", _commons_members(sql), photo=_commons_photo,
                 index=_commons_index(cc, chamber, cfg), per_photo=True, fallback=True)


for _row in COMMONS_CHAMBERS:
    ROUTES[_row[0]].append(commons_route(*_row))

# Australia's last resort (15 November 2026 audit: 63 of 226 sitting members
# had no photo; aph.gov.au answers 403 and Commons has none for them).
# OpenAustralia shows the Parliament's own portraits under the member's
# OpenAustralia person ID, which is au_members.person_id. Same licence class
# as the held official route (Chris's 12 October 2026 decision on APH photos),
# and only for the members Commons left without one.
ROUTES["au"].append(Route(
    "au", "Parliament of Australia (via OpenAustralia)", "48th Parliament", "unclear_used",
    "licence unclear (12 Oct 2026 decision); the Parliament's portraits as OpenAustralia shows them",
    "https://www.openaustralia.org.au/", UNCLEAR.format("Parliament of Australia"),
    "SELECT person_id, name, house FROM au_members WHERE current = 1",
    photo=_id_photo("https://www.openaustralia.org.au/images/mpsL/{k}.jpg",
                    "https://www.openaustralia.org.au/mp/?p={k}"),
    fallback=True))


def countries():
    return sorted(ROUTES)


# --- manifests and files ---------------------------------------------------------------

def manifest_path(cc, manifest_dir=MANIFEST_DIR):
    return os.path.join(manifest_dir, "{0}.json".format(cc))


# A route that became a Commons fallback when an official route took its id
# ({cc: (old rid, new rid)}). Canada's House, 8 November 2026: until then its
# only route was Wikimedia Commons under the id 'house-of-commons'.
MIGRATE_RIDS = {"ca": ("house-of-commons", "house-of-commons-wikimedia-commons")}


def migrate_manifest(cc, got):
    """Move what a former only route recorded to its new fallback id: each
    Commons photo it gave (a row with a source_file) and each member it found
    none for (its 'checked' becomes the fallback's 'checked_by'), so the new
    official route asks every one of them at once."""
    old, new = MIGRATE_RIDS.get(cc, (None, None))
    if not old:
        return got
    done = set(got.get("migrated") or [])
    if new in done and new + "/2" not in done:
        # 8 November 2026: the first run left www.ourcommons.ca after 32 MPs
        # and dropped the flag of the 304 it skipped; flag again every
        # Commons photo the official route has not asked about.
        got["migrated"] = sorted(done | {new + "/2"})
        for key, row in got["members"].items():
            if row.get("route") == new and "checked" not in (got["missing"].get(key) or {}):
                row["official_due"] = True
        return got
    if new in done:
        return got                       # once per manifest
    got["migrated"] = sorted(done | {new, new + "/2"})
    for row in got["members"].values():
        if row.get("route") == old and row.get("source_file"):
            row["route"] = new
            row["official_due"] = True
    for key, miss in list(got["missing"].items()):
        if "checked" in miss and new not in (miss.get("checked_by") or {}) \
                and not got["members"].get(key):
            by = dict(miss.get("checked_by") or {})
            by[new] = miss.pop("checked")
            miss["checked_by"] = dict(sorted(by.items()))
    return got


def load_manifest(cc, manifest_dir=MANIFEST_DIR):
    try:
        with open(manifest_path(cc, manifest_dir), encoding="utf-8") as fh:
            got = json.load(fh)
    except (OSError, ValueError):
        got = {}
    got.setdefault("members", {})
    got.setdefault("missing", {})
    return migrate_manifest(cc, got)


def save_manifest(cc, manifest, manifest_dir=MANIFEST_DIR):
    os.makedirs(manifest_dir, exist_ok=True)
    manifest["country"] = cc
    manifest["routes"] = [r.meta() for r in ROUTES.get(cc, [])]
    manifest["members"] = dict(sorted(manifest["members"].items()))
    manifest["missing"] = dict(sorted(manifest["missing"].items()))
    text = json.dumps(manifest, ensure_ascii=False, indent=1) + "\n"
    path = manifest_path(cc, manifest_dir)
    try:
        with open(path, encoding="utf-8") as fh:
            if fh.read() == text:
                return
    except OSError:
        pass
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def file_for(thumb):
    return hashlib.sha256(thumb).hexdigest()[:16] + ".jpg"


def _days_since(iso, today):
    try:
        return (datetime.date.fromisoformat(today) - datetime.date.fromisoformat(str(iso)[:10])).days
    except (TypeError, ValueError):
        return 10 ** 6


def due(manifest, key, today, photos_dir, cc, index_url=None):
    """True when a member's photo should be (re)fetched."""
    got = manifest["members"].get(key)
    if got:
        if not os.path.exists(os.path.join(photos_dir, cc, got.get("file") or "")):
            return True                      # the thumbnail is not here: fetch it again
        if index_url and got.get("image_url") and index_url != got["image_url"]:
            return True                      # the source names a different portrait now
        return _days_since(got.get("fetched"), today) >= REFRESH_DAYS
    miss = manifest["missing"].get(key)
    if miss:
        return _days_since(miss.get("checked"), today) >= RECHECK_MISSING_DAYS
    return True


# --- fetching --------------------------------------------------------------------------

class _Guarded:
    """The client as routes see it: a held host is never requested, robots.txt
    is asked for every page and index (src/portraits.Robots)."""

    def __init__(self, client, robots, lock):
        self._client, self._robots, self._lock = client, robots, lock

    def allowed(self, url):
        why = held(url)
        if why:
            raise Held(url, why)
        with self._lock:
            ok = self._robots.allowed(url)
        if not ok:
            raise pt.PageRefused(url)

    def get_text(self, url, *a, **kw):
        self.allowed(url)
        return self._client.get_text(url, *a, **kw)

    def get_json(self, url, *a, **kw):
        self.allowed(url)
        return self._client.get_json(url, *a, **kw)

    def get_bytes(self, url, *a, **kw):
        self.allowed(url)
        return self._client.get_bytes(url, *a, **kw)

    def set_host_throttle(self, host, seconds):
        setter = getattr(self._client, "set_host_throttle", None)
        if setter:
            setter(host, seconds)


def route_members(conn, route, client=None, log=print):
    """[(key, name, hint)] sitting on a route; [] when the store lacks the table."""
    if route.source_members is not None and client is not None and not route.hold:
        try:
            got = route.source_members(client, conn, log)
            if got:
                return [(str(k), n, h) for k, n, h in got]
        except Exception as exc:
            log("  [gap] member-photos {0} {1}: the source's member list failed ({2}); the "
                "store's list stands".format(route.cc, route.chamber, str(exc)[:120]))
    try:
        if callable(route.members):
            rows = route.members(conn)
        else:
            rows = conn.execute(route.members).fetchall()
    except Exception as exc:
        log("  [gap] member-photos {0} {1}: no member list ({2})".format(
            route.cc, route.chamber, str(exc)[:120]))
        return []
    out = []
    for r in rows:
        if r[0] is None:
            continue
        out.append((str(r[0]), r[1] or "", r[2] if len(r) > 2 else None))
    return out


class Run:
    """One fetch run over several countries: shared client, robots, deadline
    and host strikes."""

    def __init__(self, client, today, photos_dir=PHOTOS_DIR, manifest_dir=MANIFEST_DIR,
                 shrink_fn=None, robots=None, deadline=None, log=print, max_per_country=400):
        self.client = client
        self.today = today
        self.photos_dir = photos_dir
        self.manifest_dir = manifest_dir
        self.shrink = shrink_fn or (lambda raw: pt.shrink(raw, THUMB))
        self.robots = robots or pt.Robots(client, log=log)
        self.lock = threading.Lock()
        self.guarded = _Guarded(client, self.robots, self.lock)
        self.deadline = deadline
        self.log = log
        self.max_per_country = max_per_country
        self.strikes = {}
        self.stopped_hosts = {}
        self.tried_hosts = {}
        for host, seconds in HOST_PACE.items():
            self.guarded.set_host_throttle(host, seconds)

    def out_of_time(self):
        return self.deadline is not None and time.monotonic() >= self.deadline

    def _strike(self, url, ok):
        host = urlsplit(url).netloc
        with self.lock:
            if ok:
                self.strikes[host] = 0
                return
            self.strikes[host] = self.strikes.get(host, 0) + 1
            limit = HOST_STRIKE_LIMIT.get(host, HOST_STRIKES)
            if self.strikes[host] >= limit and host not in self.stopped_hosts:
                self.stopped_hosts[host] = (
                    "{0} answers in a row were not images (a bot check or an error page; never "
                    "bypassed)".format(limit) if limit > 1 else
                    "its first answer was a refusal or not an image (left at the first refusal; "
                    "never bypassed)")

    def fetch_one(self, cc, route, key, name, hint, index_value, manifest):
        """Fetch one member's photo into the manifest. Returns 'fetched',
        'missing', 'refused', 'held' or 'skipped'. A member left without a
        photo keeps the official route's last try in missing[key]['checked']
        (as before) and each Commons fallback's in ['checked_by'], so the two
        recheck on their own clocks."""
        prev = manifest["missing"].get(key)
        got = self._fetch_one(cc, route, key, name, hint, index_value, manifest)
        if not route.fallback and got != "skipped":
            # Asked (8 November 2026: a host left for the run skips the rest,
            # and a skipped member keeps the flag for the next run).
            (manifest["members"].get(key) or {}).pop("official_due", None)
        if got not in ("fetched", "skipped") and key in manifest["missing"]:
            if route.fallback:
                note = manifest["missing"].pop(key)
                self._fallback_checked(manifest, key, route, note.get("why"), prev)
            elif prev and prev.get("checked_by"):
                manifest["missing"][key]["checked_by"] = prev["checked_by"]
        return got

    def _fallback_checked(self, manifest, key, route, why, prev=None):
        """Record a Commons fallback's try without touching the official
        route's own 'checked' and 'why'."""
        miss = dict(prev) if prev is not None else dict(manifest["missing"].get(key) or {})
        if not miss:
            miss = {"why": why or "no freely licensed Wikimedia Commons photo"}
        by = dict(miss.get("checked_by") or {})
        by[route.rid] = self.today
        miss["checked_by"] = dict(sorted(by.items()))
        manifest["missing"][key] = miss

    def _fetch_one(self, cc, route, key, name, hint, index_value, manifest):
        try:
            if route.photo_from_page:
                image_url, page_url = route.photo_from_page(self.guarded, key, name, hint,
                                                            index_value)
            else:
                image_url, page_url = route.photo(key, name, hint, index_value)
        except Held as exc:
            manifest["missing"][key] = {"checked": self.today, "why": exc.reason}
            return "held"
        except pt.PageRefused as exc:
            manifest["missing"][key] = {"checked": self.today, "why": "robots.txt disallows",
                                        "page_url": exc.url}
            return "refused"
        except Exception as exc:
            manifest["missing"][key] = {"checked": self.today,
                                        "why": "member page failed: {0}".format(str(exc)[:120])}
            return "missing"
        if not image_url:
            manifest["missing"][key] = {"checked": self.today, "why": "no photo for this member",
                                        "page_url": page_url}
            return "missing"
        host = urlsplit(image_url).netloc
        with self.lock:
            self.tried_hosts.setdefault(cc, set()).add(host)
        if host in self.stopped_hosts:
            return "skipped"
        try:
            raw = self.guarded.get_bytes(image_url, FEED, "{0}-{1}".format(
                cc, hashlib.sha1(key.encode()).hexdigest()[:12]), archive=False)
        except Held as exc:
            manifest["missing"][key] = {"checked": self.today, "why": exc.reason}
            return "held"
        except pt.PageRefused:
            manifest["missing"][key] = {"checked": self.today, "why": "robots.txt disallows",
                                        "image_url": image_url}
            return "refused"
        except Exception as exc:
            code = getattr(getattr(exc, "cause", None), "code", None)
            self._strike(image_url, code == 404)
            manifest["missing"][key] = {"checked": self.today, "image_url": image_url,
                                        "why": "fetch failed: {0}".format(str(exc)[-120:])}
            return "missing"
        thumb = self.shrink(raw) if pt.is_image(raw) else None
        self._strike(image_url, bool(thumb))
        if not thumb:
            manifest["missing"][key] = {"checked": self.today, "image_url": image_url,
                                        "why": "not an image" if not pt.is_image(raw)
                                        else "could not make a thumbnail"}
            return "missing"
        name_ = file_for(thumb)
        folder = os.path.join(self.photos_dir, cc)
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, name_)
        if not os.path.exists(path):
            with open(path, "wb") as fh:
                fh.write(thumb)
        manifest["missing"].pop(key, None)
        manifest["members"][key] = {
            "name": name, "route": route.rid, "file": name_, "image_url": image_url,
            "page_url": page_url or image_url, "fetched": self.today, "bytes": len(thumb),
            "sitting": True}
        if route.per_photo and isinstance(index_value, dict):
            # The photo's own credit and licence (Wikimedia Commons), shown on
            # its card and listed on photo-credits.html.
            manifest["members"][key].update({
                "credit": index_value.get("credit"), "licence": index_value.get("short"),
                "licence_url": index_value.get("url"), "author": index_value.get("author"),
                "source_file": index_value.get("file"), "wikidata": index_value.get("qid")})
        return "fetched"

    def route_due(self, manifest, key, route, fallback_rids, index_url=None):
        """True when `route` should (re)fetch this member's photo."""
        row = manifest["members"].get(key)
        miss = manifest["missing"].get(key) or {}
        # The day this route last tried and found none: the official route's
        # in 'checked', a Commons fallback's in 'checked_by'.
        tried = (miss.get("checked_by") or {}).get(route.rid) if route.fallback \
            else miss.get("checked")
        if row and row.get("route") in fallback_rids and row.get("route") != route.rid:
            # An official route over a Commons photo: tried again monthly.
            # A row migrate_manifest moved (official_due) asks now: the
            # official route is new and has never tried it.
            if row.get("official_due"):
                return True
            last = max(d for d in (tried, row.get("fetched"), "0000-00-00") if d)
            return _days_since(last, self.today) >= RECHECK_MISSING_DAYS
        if row:
            return due(manifest, key, self.today, self.photos_dir, route.cc, index_url)
        if tried:
            return _days_since(tried, self.today) >= RECHECK_MISSING_DAYS
        return True

    @staticmethod
    def eligible(manifest, key, route):
        """A fallback route's member: no photo from another route."""
        row = manifest["members"].get(key)
        return not row or row.get("route") == route.rid

    def country(self, conn, cc):
        """Fetch what is due for one country: its official routes first, then
        its Commons fallbacks for the members still without a photo.
        Returns its counts."""
        manifest = load_manifest(cc, self.manifest_dir)
        out = {"cc": cc, "sitting": 0, "held": 0, "fetched": 0, "missing": 0, "refused": 0,
               "not_due": 0, "left": 0, "have": 0, "gaps": []}
        routes = ROUTES.get(cc, [])
        fallback_rids = {r.rid for r in routes if r.fallback}
        sitting = set()
        left = set()
        state = {"done": 0}
        for pass_routes in ([r for r in routes if not r.fallback],
                            [r for r in routes if r.fallback]):
            work = []
            for route in pass_routes:
                members = route_members(conn, route, self.guarded if route.usable else None,
                                        self.log)
                if route.fallback:
                    # Only the members still without a photo from another
                    # route, and of those the ones that hold this route's
                    # photo (its licence is read again every run) or are due:
                    # no Wikidata or Commons request when there are none.
                    members = [m for m in members if (not sitting or m[0] in sitting)
                               and self.eligible(manifest, m[0], route)
                               and (m[0] in manifest["members"]
                                    or self.route_due(manifest, m[0], route, fallback_rids))]
                else:
                    out["sitting"] += len(members)
                    for key, _n, _h in members:
                        sitting.add(key)
                if not route.usable:
                    out["held"] += len(members)
                    why = route.hold or "licence class {0}".format(route.licence_class)
                    if any(r.fallback and r.usable for r in routes):
                        why += " (Wikimedia Commons fallback)"
                    out["gaps"].append("{0} ({1} member(s)): {2}".format(route.chamber,
                                                                       len(members), why))
                    continue
                index = {}
                if route.index and members:
                    if self.out_of_time():
                        out["left"] += len(members)
                        continue
                    try:
                        index = route.index(self.guarded, {k: (n, h) for k, n, h in members},
                                            self.log) or {}
                    except (Held, pt.PageRefused) as exc:
                        out["gaps"].append("{0}: index not read ({1})".format(route.chamber, exc))
                        if not route.fallback:
                            out["held"] += len(members)
                        continue
                    except Exception as exc:
                        out["gaps"].append("{0}: index failed ({1})".format(route.chamber,
                                                                          str(exc)[:120]))
                        continue
                if route.drop_unlisted and route.index:
                    # A photo this route gave whose member the index no longer
                    # lists (the file lost its free licence, or the item names
                    # another or none) is dropped now, never kept for 180 days.
                    for key, _n, _h in members:
                        row = manifest["members"].get(key)
                        if row and row.get("route") == route.rid and key not in index:
                            manifest["members"].pop(key)
                            if route.fallback:
                                self._fallback_checked(manifest, key, route,
                                                       "no freely licensed photo listed now")
                            else:
                                manifest["missing"][key] = {"checked": self.today,
                                                            "why": "no freely licensed photo "
                                                                   "listed now"}
                for key, name, hint in members:
                    ix = index.get(key)
                    if route.fallback and route.index and not ix:
                        # No freely licensed Commons photo: asked again in
                        # RECHECK_MISSING_DAYS, the official route's own
                        # check date and reason kept.
                        if key not in manifest["members"]:
                            self._fallback_checked(manifest, key, route,
                                                   "no freely licensed Wikimedia Commons photo")
                        continue
                    ix_url = None
                    if route.photo and not route.photo_from_page and ix:
                        try:
                            ix_url = route.photo(key, name, hint, ix)[0]
                        except Exception:
                            ix_url = None
                    if not self.route_due(manifest, key, route, fallback_rids, ix_url):
                        if not route.fallback:
                            out["not_due"] += 1
                        continue
                    work.append((route, key, name, hint, ix))
            if not pass_routes or not pass_routes[0].fallback:
                # Sitting flags: a member who left keeps the row, unpacked.
                for key, row in manifest["members"].items():
                    row["sitting"] = key in sitting
            self._fetch_work(cc, work, manifest, out, left, state)
        save_manifest(cc, manifest, self.manifest_dir)
        # A member the official route left this run but Commons covered is not left.
        out["left"] += sum(1 for k in left if not (
            (manifest["members"].get(k) or {}).get("route") in fallback_rids
            and (manifest["members"].get(k) or {}).get("fetched") == self.today))
        out["have"] = sum(1 for k, r in manifest["members"].items()
                          if r.get("sitting") and os.path.exists(
                              os.path.join(self.photos_dir, cc, r.get("file") or "")))
        tried = self.tried_hosts.get(cc, set())
        for host, why in sorted(self.stopped_hosts.items()):
            if host in tried:
                out["gaps"].append("{0}: left for this run, {1}".format(host, why))
        return out

    def _fetch_work(self, cc, work, manifest, out, left, state):
        for route, key, name, hint, ix in work:
            if state["done"] >= self.max_per_country or self.out_of_time():
                left.add(key)
                continue
            got = self.fetch_one(cc, route, key, name, hint, ix, manifest)
            if got == "skipped":
                left.add(key)
                continue
            state["done"] += 1
            if got == "fetched":
                left.discard(key)
            out["held" if got == "held" else got] += 1
            if state["done"] % CHUNK == 0:
                save_manifest(cc, manifest, self.manifest_dir)    # progress survives a kill


def commons_dry_run(conn, client, ccs=None, manifest_dir=MANIFEST_DIR, log=print):
    """What the Commons fallbacks would add, reading Wikidata and the Commons
    API but no image, writing nothing: per fallback route {cc, chamber,
    members, without (no photo from another route in the committed
    manifest), items, matched, how, with_image, free}. The members an
    official route that is fetched (the Senate, Europarl) would still cover
    are counted as without: the dry run asks no official host."""
    robots = pt.Robots(client, log=lambda *a, **k: None)
    guarded = _Guarded(client, robots, threading.Lock())
    out = []
    for cc in ccs or countries():
        manifest = load_manifest(cc, manifest_dir)
        for route in ROUTES.get(cc, []):
            if not route.fallback:
                continue
            members = route_members(conn, route, None, log)
            without = [m for m in members if Run.eligible(manifest, m[0], route)]
            row = {"cc": cc, "chamber": route.chamber.replace(" (Wikimedia Commons)", ""),
                   "members": len(members), "without": len(without), "items": 0, "matched": 0,
                   "how": {}, "with_image": 0, "free": 0, "error": None}
            if without:
                try:
                    route.index(guarded, {k: (n, h) for k, n, h in without}, log)
                    row.update(COMMONS_STATS.get((cc, row["chamber"])) or {})
                    row["members"] = len(members)
                except Exception as exc:
                    row["error"] = str(exc)[:160]
                    log("  [gap] member-photos {0} {1}: {2}".format(cc, route.chamber, row["error"]))
            out.append(row)
    return out


def summary_line(c):
    return ("member-photos {cc}: {sitting} sitting; {have} with a photo; this run {fetched} "
            "fetched, {missing} without a photo, {refused} refused by robots.txt, {held} held, "
            "{not_due} up to date, {left} left for the next run".format(**c))


# --- the pack ----------------------------------------------------------------------------

def data_uri(raw):
    return "data:image/jpeg;base64," + base64.b64encode(raw).decode("ascii")


def site_path(cc, name):
    """The site path pack() copies a thumbnail to: /member-photos/<cc>/<file>."""
    return "/{0}/{1}/{2}".format(PACK_SUBDIR, cc, name)


def credits_for(manifest_or_cc, manifest_dir=MANIFEST_DIR):
    """[{chamber, credit, licence, terms_url, licence_class}] for the routes
    that are fetched."""
    m = manifest_or_cc if isinstance(manifest_or_cc, dict) else load_manifest(
        manifest_or_cc, manifest_dir)
    routes = m.get("routes") or [r.meta() for r in ROUTES.get(m.get("country"), [])]
    return [{k: r.get(k) for k in ("chamber", "credit", "licence", "terms_url", "licence_class")}
            for r in routes if r.get("fetched")]


def pack_country(cc, manifest_dir=MANIFEST_DIR, photos_dir=PHOTOS_DIR):
    """{country, credits, photos {key: site path}, pages {key: page URL},
    routes {key: route id}} for the sitting members whose thumbnail is here,
    and files {file name: source path}, the thumbnails pack() copies."""
    m = load_manifest(cc, manifest_dir)
    photos, pages, routes, own, files = {}, {}, {}, {}, {}
    for key, row in sorted(m["members"].items()):
        if not row.get("sitting", True) or not row.get("file"):
            continue
        name = os.path.basename(row["file"])
        path = os.path.join(photos_dir, cc, row["file"])
        if name != row["file"] or not os.path.isfile(path):
            continue
        files[name] = path
        photos[key] = site_path(cc, name)
        pages[key] = row.get("page_url")
        routes[key] = row.get("route")
        if row.get("credit"):
            own[key] = row["credit"]
    out = {"country": cc, "credits": credits_for(m), "photos": photos, "pages": pages,
           "routes": routes, "files": files}
    if own:
        out["photo_credits"] = own          # each photo's own credit (Wikimedia Commons)
    return out


def pack(site_dir, manifest_dir=MANIFEST_DIR, photos_dir=PHOTOS_DIR, log=print):
    """Copy every sitting member's thumbnail to <site>/member-photos/<cc>/,
    write <site>/member-photos/<cc>.json for every country with a photo,
    and <site>/photo-credits.html. Removes packs and thumbnails no sitting
    member has. Returns {cc: photos packed}."""
    out_dir = os.path.join(site_dir, PACK_SUBDIR)
    os.makedirs(out_dir, exist_ok=True)
    got, size, by_route = {}, 0, {}
    for cc in countries():
        data = pack_country(cc, manifest_dir, photos_dir)
        for rid in data["routes"].values():
            by_route[(cc, rid)] = by_route.get((cc, rid), 0) + 1
        files = data.pop("files")
        size += _copy_thumbs(os.path.join(out_dir, cc), files)
        path = os.path.join(out_dir, cc + ".json")
        if not data["photos"]:
            if os.path.exists(path):
                os.remove(path)
            continue
        text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        got[cc] = len(data["photos"])
        size += len(text.encode("utf-8"))
    with open(os.path.join(site_dir, CREDITS_PAGE), "w", encoding="utf-8") as fh:
        fh.write(credits_page(manifest_dir, got, by_route))
    log("member-photos pack: {0} country file(s), {1:,} photo(s), {2:.1f} MB, plus {3}".format(
        len(got), sum(got.values()), size / 1e6, CREDITS_PAGE))
    return got


def _copy_thumbs(folder, files):
    """Make <folder> hold exactly files {name: source path}: copy what is
    new or changed, remove what no sitting member has. Returns the bytes
    held. A thumbnail is named by its content, so one already there with
    the same size is the same file."""
    import shutil
    held = set(os.listdir(folder)) if os.path.isdir(folder) else set()
    for name in held - set(files):
        os.remove(os.path.join(folder, name))
    if not files:
        if os.path.isdir(folder):
            os.rmdir(folder)
        return 0
    os.makedirs(folder, exist_ok=True)
    total = 0
    for name, src in sorted(files.items()):
        dest = os.path.join(folder, name)
        n = os.path.getsize(src)
        if name not in held or os.path.getsize(dest) != n:
            shutil.copyfile(src, dest)
        total += n
    return total


COUNTRY_NAMES = {
    "ca": "Canada", "us": "United States", "ie": "Ireland", "au": "Australia",
    "eu": "European Parliament", "de": "Germany", "fr": "France", "es": "Spain", "it": "Italy",
    "pt": "Portugal", "nl": "Netherlands", "be": "Belgium", "at": "Austria",
    "ch": "Switzerland", "pl": "Poland", "sk": "Slovakia", "hr": "Croatia", "hu": "Hungary",
    "br": "Brazil", "ar": "Argentina", "mx": "Mexico", "cl": "Chile", "co": "Colombia",
    "pe": "Peru", "ec": "Ecuador", "gt": "Guatemala", "sv": "El Salvador", "uy": "Uruguay",
    "do": "Dominican Republic", "hn": "Honduras", "bo": "Bolivia", "pa": "Panama",
    "sp": "Scotland", "sd": "Wales", "ni": "Northern Ireland"}


def credits_page(manifest_dir=MANIFEST_DIR, packed=None, by_route=None):
    """The staff site's photo credits: every chamber whose official portraits
    the cards show, with its credit line and terms; the UK's line as the
    tracker footer gives it. Plain, self-contained HTML (tools/wrap_site.py
    puts it in the sidebar). by_route {(cc, route id): photos packed} counts
    each route on its own line (a Commons fallback's line shows only once it
    has a photo)."""
    packed = packed or {}
    e = html.escape
    rows = ['<tr><td>United Kingdom</td><td>House of Commons and House of Lords</td>'
            '<td>Photos: UK Parliament (CC BY 3.0)</td><td><a href="https://www.parliament.uk/'
            'site-information/copyright-parliament/use-of-parliamentary-photographic-images/'
            'official-portraits-copyright-information/">terms</a></td><td>loaded from '
            'Parliament</td></tr>']
    own_rows = []
    for cc in countries():
        for r in ROUTES[cc]:
            if not r.usable:
                continue
            n = by_route.get((cc, r.rid), 0) if by_route is not None else packed.get(cc, 0)
            if r.fallback and not n:
                continue
            rows.append('<tr><td>{0}</td><td>{1}</td><td>{2}</td><td><a href="{3}">terms</a>'
                        '</td><td>{4}</td></tr>'.format(
                            e(COUNTRY_NAMES.get(cc, cc.upper())), e(r.chamber),
                            e(r.credit), e(r.terms_url, quote=True),
                            "{0:,} on the site".format(n) if n else "none yet"))
            if r.per_photo:
                own_rows += _own_credit_rows(cc, r, manifest_dir)
    return """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Photo credits</title>
<style>body{{font-family:Roboto,-apple-system,"Segoe UI",sans-serif;color:#2B2F33;max-width:68rem;margin:0 auto;padding:1.5rem}}
table{{border-collapse:collapse;width:100%;font-size:.92rem}}td,th{{text-align:left;padding:.45rem .6rem;border-bottom:1px solid #E3E8F0;vertical-align:top}}
th{{color:#52575C;font-size:.8rem;text-transform:uppercase;letter-spacing:.03em}}a{{color:#4285f4}}</style>
</head><body>
<h1>Photo credits</h1>
<p>Member photos on the cards are each parliament's own official portraits, downloaded once,
shrunk to a small thumbnail and served from this site, so no view is sent to a third party.
Each is shown under the terms below, for CitizenGO staff's non-commercial, informational use;
where a parliament publishes no terms the line says "official portrait" (Chris's decision of
12 October 2026). Parliaments whose terms forbid reuse, or whose sites refuse us, show
initials instead, or a free photo from Wikimedia Commons under its own licence where one is
found (listed below). Details: docs/portraits-logos-licences.md.</p>
<table><tr><th>Edition</th><th>Chamber</th><th>Credit</th><th>Terms</th><th>Photos</th></tr>
{0}
</table>
{1}
</body></html>
""".format("\n".join(rows), _own_credits_block(own_rows))


def _own_credit_rows(cc, route, manifest_dir=MANIFEST_DIR):
    """One row per sitting member's photo with its own credit on a per-photo
    route: [(edition, member, credit, licence, licence url, file page)]."""
    m = load_manifest(cc, manifest_dir)
    out = []
    for key, row in sorted(m["members"].items(), key=lambda kv: (kv[1].get("name") or "")):
        if row.get("route") != route.rid or not row.get("credit") or not row.get("sitting", True):
            continue
        out.append((COUNTRY_NAMES.get(cc, cc.upper()), row.get("name") or key, row["credit"],
                    row.get("licence"), row.get("licence_url"), row.get("page_url")))
    return out


def _own_credits_block(rows):
    """Every photo with its own credit (Wikimedia Commons: Canada's House of
    Commons since 22 October 2026, and every chamber's fallback since the same
    day): the author, the licence with its link,
    and the file's own page, as the free licences ask."""
    if not rows:
        return ""
    e = html.escape
    body = "\n".join(
        '<tr><td>{0}</td><td>{1}</td><td>{2}</td><td>{3}</td><td>{4}</td></tr>'.format(
            e(cc), e(member), e(credit),
            '<a href="{0}">{1}</a>'.format(e(url, quote=True), e(lic or "licence")) if url
            else e(lic or ""),
            '<a href="{0}">file</a>'.format(e(page, quote=True)) if page else "")
        for cc, member, credit, lic, url, page in rows)
    return ("<h2>Photos under free licences</h2>\n<p>These photos are not the parliament's own: "
            "each is a file on Wikimedia Commons, used under its own free licence and credited "
            "to its author, shrunk to a thumbnail (no other change).</p>\n"
            "<table><tr><th>Edition</th><th>Member</th><th>Credit</th><th>Licence</th>"
            "<th>Source</th></tr>\n" + body + "\n</table>")


# --- lookups for the card ------------------------------------------------------------------

_cache = {}
_cache_lock = threading.Lock()


def _manifest_cached(cc, manifest_dir=MANIFEST_DIR):
    k = (cc, manifest_dir)
    with _cache_lock:
        if k not in _cache:
            _cache[k] = load_manifest(cc, manifest_dir)
        return _cache[k]


def clear_cache():
    with _cache_lock:
        _cache.clear()


def photo(cc, member_key, manifest_dir=MANIFEST_DIR, photos_dir=PHOTOS_DIR):
    """{src (site path), page_url, credit, terms_url, licence, chamber} for a
    sitting member with a photo here, else None (the card shows initials).
    src is where pack() copies the thumbnail; it is given only when the
    thumbnail is here to copy."""
    if member_key is None:
        return None
    m = _manifest_cached(cc, manifest_dir)
    row = m["members"].get(str(member_key))
    if not row or not row.get("file") or not row.get("sitting", True):
        return None
    if not os.path.isfile(os.path.join(photos_dir, cc, row["file"])):
        return None
    src = site_path(cc, row["file"])
    meta = next((r for r in m.get("routes") or [] if r.get("route") == row.get("route")), None) \
        or next((r.meta() for r in ROUTES.get(cc, []) if r.rid == row.get("route")), {})
    if row.get("credit"):
        # A photo with its own credit and licence (Wikimedia Commons, 22 October 2026).
        return {"src": src, "page_url": row.get("page_url"), "credit": row["credit"],
                "terms_url": row.get("licence_url") or row.get("page_url"),
                "licence": row.get("licence"), "chamber": meta.get("chamber")}
    return {"src": src, "page_url": row.get("page_url"), "credit": meta.get("credit"),
            "terms_url": meta.get("terms_url"), "licence": meta.get("licence"),
            "chamber": meta.get("chamber")}


def own_credit(cc, member_key, manifest_dir=MANIFEST_DIR):
    """The photo's OWN credit line ('Jane Roe, CC BY-SA 4.0, via Wikimedia
    Commons') for a photo that carries one, else None (the route's credit
    stands). The card shows it beside the photo (src/member_cards.py 'phc')."""
    if member_key is None:
        return None
    row = _manifest_cached(cc, manifest_dir)["members"].get(str(member_key)) or {}
    return row.get("credit") if row.get("sitting", True) else None


def photo_url(cc, member_key, manifest_dir=MANIFEST_DIR, photos_dir=PHOTOS_DIR):
    """The member's thumbnail as a site path (/member-photos/<cc>/<file>), or None."""
    got = photo(cc, member_key, manifest_dir, photos_dir)
    return got["src"] if got else None


def credit(cc):
    """The country's credit line(s) for the routes that are fetched, joined
    with '; ' ('' when none is)."""
    return "; ".join(dict.fromkeys(r.credit for r in ROUTES.get(cc, []) if r.usable and r.credit))


def pack_path(cc):
    """The site-relative path of a country's pack (it exists when any photo does)."""
    return "{0}/{1}.json".format(PACK_SUBDIR, cc)
