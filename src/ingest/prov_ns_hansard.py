"""Nova Scotia Hansard speeches (tools/prov_speeches.py --prov ns).

Built 9 November 2026 from a full sitting page the Mac Mini fetched (18
September 2026, 65-1). THE SOURCE is the page the vote collector already
reads for each sitting: the session's Hansard listing
(/legislative-business/hansard-debates/assembly-65-session-1, through
prov_ns.fetch_listing, every page of it) -> each sitting's HTML
(".../house_26sep18", about 600 KB). robots.txt asks for ten seconds
between requests and gets them (prov_fetch raises the host's interval).

  <p> <b>STATEMENTS BY MEMBERS</b></p>                    a rubric (all capitals)
  <p> <b>FEENER, CLAIRE: DEATH OF - TRIBUTE</b></p>       a subject (a colon, a
                                                          resolution or a bill)
  <p> <a name="kent-smith0005"></a><a href="/members/profiles/kent-smith"
      class="hsd_mla">HON. KENT SMITH</a> <a ...>&laquo;</a> ... : Speaker, ...</p>
  <p> ...</p>                                              the same turn
  <p> <a href="/members/speaker/">THE SPEAKER</a> ... : Order, please.</p>
  <p> THE SPEAKER (Danielle Barkhouse): ...</p>            an unlinked label

WHO SPOKE: EVERY MEMBER'S LABEL LINKS THEIR PROFILE, /members/profiles/<slug>,
and the slug is the vote collector's member_key (prov_ns: "the profile slug
... the House's own id"). So a linked label resolves to its slug directly,
when that slug is in prov_members; otherwise, and for an unlinked label,
the usual resolver (unique-or-nothing) is asked. The Speaker's link
(/members/speaker/) is the chair: counted, not stored. Division lists are
tables, never speech.
"""

from __future__ import annotations

import html as _html
import re

from src import prov_names as pn, prov_speeches as sp
from src.ingest import prov_ns as base

PROV = "ns"
LANGUAGE = "en"
CURRENT_SESSION = base.CURRENT_SESSION

_BODY = re.compile(r'<div class="hsd_body">', re.I)
# Before 2012 the sitting is a WordPerfect page inside the node's text field,
# labels in plain text ("MR. SPEAKER: Order.", "HON. DARRELL DEXTER (The
# Premier): ..."), headings in <STRONG> (12 November 2026).
_OLD_BODY = re.compile(r'field-name-field-order-text[^>]*>', re.I)
_BLOCK = re.compile(r"<table\b.*?</table>|<p\b([^>]*)>(.*?)</p>", re.S | re.I)
_LINKED = re.compile(
    r'^\s*(?:<a\s+name="?[^">]*"?\s*>\s*(?:</a>\s*)?)*<a href="(?:https://nslegislature\.ca)?'
    r'/members/(profiles/([^"/]+)|speaker/?|[^"]*)"[^>]*>(.*?)</a>(.*)$', re.S | re.I)
_NAV = re.compile(r'^(?:\s*<a href="#[^"]*"[^>]*>[^<]*</a>)*\s*:\s*', re.S | re.I)
_PLAIN = re.compile(r"^\s*((?:THE |HON\. |MR\. |MS\. |MRS\. |DR\. )?[A-Z][A-Z.'\- ]{2,60}"
                    r"(?:\s*\([^()]{1,80}\))?)\s*:\s*(.+)$", re.S)
_MEMO_WORDS = {"DATE", "TO", "FROM", "RE", "SUBJECT", "ATTENTION", "CC", "TIME", "PLACE"}
_PAGE = re.compile(r"^\s*\[?\s*Page \d+\s*\]?\s*$", re.I)
_TIME = re.compile(r"^\s*\[?\s*\d{1,2}:\d{2}\s*[ap]\.?\s*m\.?\s*\]?\s*$", re.I)
# A subject: a colon, " - ", a resolution or a bill. Members' statements and
# oral questions print theirs as "FEENER, CLAIRE: DEATH OF - TRIBUTE", at
# times over two bold paragraphs ("SACKVILLE-COBEQUID STAFF AND FAMILY:" /
# "EFFORTS AND SUPPORT - THANKS"), which are joined.
_SUBJECT = re.compile(r":| - |^RESOLUTION NO\.|^RES\. NO\.|^BILL NO\.", re.I)


def _is_rubric(text):
    letters = [c for c in text if c.isalpha()]
    return bool(letters) and all(c.isupper() for c in letters) and not _SUBJECT.search(text)


def parse_day(html):
    """(turns, {clean label: slug}) from one sitting's page."""
    m = _BODY.search(html or "") or _OLD_BODY.search(html or "")
    body = (html or "")[m.end():] if m else ""
    body = re.sub(r"(?i)<(/?)strong\b[^>]*>", r"<\1b>", body)
    if len(re.findall(r"(?i)</p>", body)) * 2 < len(re.findall(r"(?i)<p\b", body)):
        # The pages of 2011 (61-3, e.g. house_11nov01) never close a <p>:
        # each paragraph ends where the next one, or the body, begins.
        body = re.sub(r"(?i)(?=<p\b)|(?=</div>)", "</p>", body)
    blocks, slugs = [], {}
    started = False                                # past the masthead (centred, before any turn)
    for blk in _BLOCK.finditer(body):
        if blk.group(0)[:6].lower() == "<table":
            blocks.append(("break",))
            continue
        attrs, inner = blk.group(1) or "", blk.group(2) or ""
        if "hsd_center" in attrs and not started:
            continue                               # the masthead: date, Assembly, Speaker
        link = _LINKED.match(inner)
        if link:
            started = True
            label = sp.text_of(link.group(3))
            rest = _NAV.sub("", link.group(4), count=1)
            if link.group(2):
                slugs[sp.clean_label(label)] = link.group(2)
            elif link.group(1).lower().startswith("speaker"):
                label = "THE SPEAKER" if not label else label
            blocks.append(("label", label, sp.text_of(rest)))
            continue
        text = sp.text_of(inner)
        if not text or _PAGE.match(text) or _TIME.match(text) or text.startswith("["):
            continue
        if re.match(r"^\s*<b>", inner) and sp.text_of(re.sub(r"(?is)</?b>", "", inner)) == text \
                and re.search(r"(?is)^\s*<b>.*</b>\s*$", inner):
            if _is_rubric(text):
                blocks.append(("rubric", text.title() if text.isupper() else text))
            elif blocks and blocks[-1][0] == "subject" and blocks[-1][1].endswith(":"):
                joined = blocks[-1][1] + " " + text
                blocks[-1] = ("subject", joined, sp.bill_number(joined))
            else:
                blocks.append(("subject", text, sp.bill_number(text)))
            continue
        plain = _PLAIN.match(text)
        if plain and plain.group(1).strip() in _MEMO_WORDS:
            plain = None               # a tabled letter's "DATE: ..." (written answers, 2010)
        if plain:
            started = True
            blocks.append(("label", plain.group(1).strip(), plain.group(2).strip()))
            continue
        blocks.append(("para", text))
    return sp.turns_from_blocks(blocks), slugs


def list_days(ctx, session):
    leg, sess = base.parse_session(session)
    listed = base.fetch_listing(ctx, leg, sess)
    if listed is None:
        return []
    if not listed:
        ctx.gap("ns Hansard {0}: no sittings parsed from the listing".format(session))
    out = []
    for r in listed:
        part = r.get("part")
        out.append({"key": "ns-{0}-{1}-{2}".format(leg, sess, r["date"]) + ("-" + part if part else ""),
                    "date": r["date"], "legislature": leg, "session": sess, "url": r["url"],
                    "document": r["url"]})
    return out


def read_day(ctx, day):
    html = ctx.text(day["url"], "hansard-ns-{0}".format(day["key"]), archive=True)
    if html is None:
        return None, ["the sitting's Hansard page was not fetched"]
    if "</html>" not in html[-4000:].lower() and not pn.reviewed_complete(PROV, day["url"], html, day["date"]):
        # A page cut off in transfer still parses into the turns before the
        # cut: stored as read, the rest of the sitting would never be asked
        # for again. Unreadable is read again next run (as prov_nl_hansard).
        return None, ["truncated Hansard (no closing </html>)"]
    turns, slugs = parse_day(html)
    ctx.ns_slugs = slugs
    return turns, []


class SlugResolver:
    """A linked label resolves to its profile slug, when the store knows
    that member; anything else goes to the province's resolver."""

    def __init__(self, conn, slugs, fallback):
        self.slugs = slugs or {}
        self.fallback = fallback
        self.known = {r[0] for r in conn.execute(
            "SELECT member_key FROM prov_members WHERE prov=?", (PROV,))}

    def resolve(self, label, date, legislature, document=None):
        slug = self.slugs.get(sp.clean_label(label))
        if slug and slug in self.known:
            return slug, "profile link"
        try:
            return self.fallback.resolve(label, date, legislature, document=document)
        except TypeError:
            return self.fallback.resolve(label, date, legislature)

    def party_at(self, key, date, legislature):
        return self.fallback.party_at(key, date, legislature)


def resolver(ctx):
    return SlugResolver(ctx.conn, getattr(ctx, "ns_slugs", None), pn.Resolver.from_conn(ctx.conn, PROV))
