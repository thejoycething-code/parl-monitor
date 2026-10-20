"""United States: the amendment a House or Senate roll call is on (19 October 2026).

src/amendtext.py is the design; this is Congress's sources and identifiers.

WHAT IS ALREADY READ. tools/us_rollcalls.py (phase 1b) stores each amendment
vote's amendment (`amendment_key`, '119/samdt/2307') and its one-line
description and purpose (`amendment_text`), and matches the vote's own areas
on them: a purpose is a vote's subject, so the US reads its amendments
better than any country did before this module. Two things it cannot see:

  * the TEXT. "In the nature of a substitute." and the Senate's
    tree-filling "To improve the bill." name no subject (us_store.
    NOT_A_PURPOSE), so those votes inherit their bill; the words that were
    voted on are printed only in the Congressional Record.
  * an EN BLOC amendment: "An amendment comprised of the following
    amendments printed in House Report 119-167 as en bloc No. 2: Nos. 1, 14,
    15, 19, 25, 28, and 32." Its purpose is a list of numbers; what each
    numbered amendment does is in the Rules Committee's report.

Store sha 6875186d5594, 19 October 2026: 810 roll calls name an amendment
(637 House, 173 Senate); 25 of them carry a purpose that names nothing (22
Senate placeholders and substitutes, 3 House en bloc).

THE SOURCES:
  * the Congress.gov API (api.congress.gov/v3, documented, in
    robots_guard.DOCUMENTED_APIS; keyed: the repo's own congress_api_key,
    config/secrets.yaml or CONGRESS_API_KEY, sent as an X-Api-Key header and
    never in a URL, exactly as tools/us_rollcalls.fill_amendments sends it).
    /amendment/<congress>/<type>/<number> gives the purpose and description;
    /amendment/.../text the Congressional Record printings; /committee-report/
    <congress>/hrpt/<number>/text the Rules Committee report.
  * the Congressional Record and report text those name, on www.congress.gov
    (web pages: robots.txt asked for every URL; it allows /<congress>/crec/
    and /<congress>/crpt/ with a Crawl-delay of 2 s, which the guard keeps).

THE LINK, by Congress's own identifiers: the roll call's amendment
(us_divisions.amendment_key, set by the collector from the Clerk's and the
Senate's own vote records) -> its API record -> its text versions. An en bloc
amendment: the report number and amendment numbers its own description names
-> that report's "SUMMARY OF THE AMENDMENTS ... MADE IN ORDER" -> the item
numbered N ("1. Arrington (TX): Transfers $4.1 million ..."), in the Part the
description names when it names one. A number not printed exactly once is a
gap.

THE PURPOSE for the ledger gate: what Congress says the amendment is for,
from the API: its description (the House's "An amendment numbered 2 printed
in House Report 119-445 to prohibit funding for ...") and its purpose (the
Senate's "To prohibit the use of funds ...", the CRS's "Amendment sought to
eliminate funding for ..."), as the collector reads them; for each amendment
of an en bloc, its summary in the report. A purpose
that names nothing (us_store.NOT_A_PURPOSE) is no purpose: the text is read
and listed for review, and never places a member.

Applied to us_divisions: areas, matched_terms, tier AND own_areas (union):
src/us_profiles.py places a member through a division's own_areas.
"""

from __future__ import annotations

import html as htmlmod
import json
import os
import re

from src import amendtext, filter as filt, us_store

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAXONOMY = os.path.join(ROOT, "config", "taxonomy.yaml")
FEED = "us-amendment-text"
API = "https://api.congress.gov/v3/"
AMENDMENT = API + "amendment/{0}/{1}/{2}?format=json"
AMENDMENT_TEXT = API + "amendment/{0}/{1}/{2}/text?format=json"
REPORT_TEXT = API + "committee-report/{0}/hrpt/{1}/text?format=json"

_EN_BLOC = re.compile(r"House Report (\d+)-(\d+)\b.*?:\s*Nos?\.\s*([\d,\sand]+)", re.I | re.S)
_PART = re.compile(r"\bpart ([A-Z])\b(?= of House Report)", re.I)
_ITEM = re.compile(r"^\s{0,8}(\d{1,3})\.\s+(.+?)(?=^\s{0,8}\d{1,3}\.\s|^\s*PART [A-Z]\b|^\s*[A-Z][A-Z ,.'()-]{12,}$|\Z)",
                   re.M | re.S)


def page_text(markup):
    s = re.sub(r"<(script|style)\b.*?</\1>", "", markup or "", flags=re.S | re.I)
    return htmlmod.unescape(re.sub(r"<[^>]+>", "", s))


def record_text(markup):
    """The amendment's words from a Congressional Record page: the <pre> body,
    page furniture removed."""
    m = re.search(r"<pre[^>]*>(.*?)</pre>", markup or "", re.S | re.I)
    text = page_text(m.group(1) if m else markup)
    text = re.sub(r"\[\[Page [^\]]*\]\]|From the Congressional Record Online.*?\n|\[Congressional Record.*?\]",
                  " ", text)
    return " ".join(text.split())


_SUMMARY = re.compile(r"^\s*SUMMARY OF THE AMENDMENTS? (?:TO [^\n]*? )?(?:IN PART ([A-Z]) )?MADE IN ORDER\s*$", re.M)
_SECTION_END = re.compile(r"^\s*(?:PART [A-Z]--TEXT|TEXT OF AMENDMENTS?|SUMMARY OF |MINORITY VIEWS|COMMITTEE VOTES)",
                          re.M)


def report_items(text, part=None):
    """{number: summary} of the amendments made in order in a Rules report:
    the "SUMMARY OF THE AMENDMENTS ... [IN PART X] MADE IN ORDER" section of
    `part` when it is given (else the section with no part). A number seen
    twice maps to None."""
    s = text or ""
    out = {}
    for head in _SUMMARY.finditer(s):
        if (head.group(1) or None) != (part.upper() if part else None):
            continue
        end = _SECTION_END.search(s, head.end())
        body = s[head.end():end.start() if end else len(s)]
        for m in _ITEM.finditer(body):
            n, item = m.group(1), " ".join(m.group(2).split())
            out[n] = None if n in out else re.sub(r"\s*\(\d+ minutes?\)\s*$", "", item)
    return out


def stated_purpose(record):
    """What the amendment is for, in Congress's own words: its description
    (the House's "An amendment numbered 42 printed in Part A of House Report
    118-125 to ...") and its purpose (the Senate's "To prohibit ...", the
    CRS's "Amendment sought to ..."), each kept only when it names something.
    '' when neither does."""
    out = []
    for field in ("description", "purpose"):
        v = " ".join((record.get(field) or "").split())
        if v and v not in out and not us_store.NOT_A_PURPOSE.search(v) and not us_store.EN_BLOC.search(v):
            out.append(v)
    return " | ".join(out)


class UnitedStatesReader(amendtext.Reader):
    cc, table, key_col = "us", "us_divisions", "division_key"
    version = "2"         # 2: the description joins the purpose (19 October 2026)

    def __init__(self, client, key=None):
        self.client = client
        self._tax = None
        self._key = key
        self._cache = {}

    def key(self):
        if self._key is None:
            from src import publish
            self._key = us_store.clean_key(publish.load_secrets().get("congress_api_key")) or ""
        return self._key

    def taxonomy(self):
        if self._tax is None:
            self._tax = (filt.load_taxonomy(TAXONOMY),
                         filt.Watchlist(entities=[], bill_titles=[], act_shorts=[]), None)
        return self._tax

    def candidates(self, conn):
        rows = conn.execute(
            "SELECT division_key, chamber, date, question, amendment_key, amendment_text, areas "
            "FROM us_divisions WHERE amendment_key IS NOT NULL ORDER BY date DESC, division_key").fetchall()
        return [{"key": r[0], "chamber": r[1], "date": r[2], "question": r[3], "amendment_key": r[4],
                 "amendment_text": r[5], "areas": r[6], "title": "{0} ({1})".format(r[3] or "", r[4])}
                for r in rows]

    def refs(self, row):
        parts = (row.get("amendment_key") or "").split("/")
        return [row["amendment_key"]] if len(parts) == 3 and parts[1] in ("hamdt", "samdt") else []

    def _api(self, url, slug):
        if url not in self._cache:
            raw = self.client.get_bytes(url, FEED, slug, archive=False, headers={"X-Api-Key": self.key()})
            self._cache[url] = json.loads(raw.decode("utf-8"))
        return self._cache[url]

    def _page(self, url, slug):
        if url not in self._cache:
            self._cache[url] = self.client.get_text(url, FEED, slug, archive=False)
        return self._cache[url]

    def fetch(self, row, refs):
        if not self.key():
            return amendtext.unreadable(refs, "no congress_api_key (config/secrets.yaml or CONGRESS_API_KEY)")
        congress, atype, number = row["amendment_key"].split("/")
        try:
            record = self._api(AMENDMENT.format(congress, atype, number),
                               "amendment-{0}-{1}-{2}".format(congress, atype, number)).get("amendment") or {}
            versions = self._api(AMENDMENT_TEXT.format(congress, atype, number),
                                 "amendment-text-{0}-{1}-{2}".format(congress, atype, number)).get("textVersions") or []
        except Exception as exc:                        # noqa: BLE001 - fail loud
            return amendtext.unreadable(refs, "Congress.gov {0}: {1}".format(row["amendment_key"], str(exc)[:120]))
        description = " ".join((record.get("description") or "").split())
        label = "{0}. {1}".format({"hamdt": "H.Amdt", "samdt": "S.Amdt"}[atype], number)
        public = "https://www.congress.gov/amendment/{0}th-congress/{1}-amendment/{2}".format(
            congress, "house" if atype == "hamdt" else "senate", number)
        if us_store.EN_BLOC.search(description) and atype == "hamdt":
            return self._en_bloc(row, refs, description, label, public)
        purpose = stated_purpose(record)
        body, url, gap = "", public, None
        html_url = next((f.get("url") for v in versions for f in (v.get("formats") or [])
                         if (f.get("type") or "").upper() in ("HTML", "FORMATTED TEXT") and f.get("url")), None)
        if html_url:
            try:
                body = record_text(self._page(html_url, "crec-{0}-{1}".format(atype, number)))
                url = html_url
            except Exception as exc:                    # noqa: BLE001
                gap = "text of {0} ({1}): {2}".format(label, html_url, str(exc)[:100])
        stated = " | ".join(x for x in (description, " ".join((record.get("purpose") or "").split())) if x)
        text = " ".join(x for x in (stated, body) if x)
        if not text:
            return amendtext.unreadable(refs, "{0}: no purpose, description or text".format(label))
        if gap:
            # Not cached: the printing is asked for again next run.
            return amendtext.unreadable(refs, gap)
        return amendtext.Lookup("ok", refs=refs, texts=[amendtext.entry(label, "amendment", row["amendment_key"],
                                                                       url, purpose, text)])

    def _en_bloc(self, row, refs, description, label, public):
        m = _EN_BLOC.search(description)
        if not m:
            return amendtext.unreadable(refs, "{0}: an en bloc amendment that names no report and numbers".format(label))
        rcongress, report = m.group(1), m.group(2)
        nums = re.findall(r"\d+", m.group(3))
        part = _PART.search(description)
        try:
            listing = self._api(REPORT_TEXT.format(rcongress, report), "report-{0}-{1}".format(rcongress, report))
            url = next((f.get("url") for t in listing.get("text") or [] for f in (t.get("formats") or [])
                        if (f.get("type") or "").lower().startswith("formatted text")), None)
            if not url:
                return amendtext.unreadable(refs, "H. Rept. {0}-{1}: no text version".format(rcongress, report))
            items = report_items(page_text(self._page(url, "report-{0}-{1}".format(rcongress, report))),
                                 part.group(1) if part else None)
        except Exception as exc:                        # noqa: BLE001
            return amendtext.unreadable(refs, "H. Rept. {0}-{1}: {2}".format(rcongress, report, str(exc)[:120]))
        texts, missing = [], []
        for n in nums:
            summary = items.get(n)
            if not summary:
                missing.append(n)
                continue
            texts.append(amendtext.entry("{0}, H. Rept. {1}-{2}{3} No. {4}".format(
                label, rcongress, report, " Part " + part.group(1).upper() if part else "", n),
                "amendment", "{0}-{1}/{2}".format(rcongress, report, n), url, summary, summary))
        if missing:
            return amendtext.unreadable(refs, "{0}: amendment(s) No. {1} not printed once in H. Rept. {2}-{3}".format(
                label, ", ".join(missing), rcongress, report))
        return amendtext.Lookup("ok", refs=refs, texts=texts)

    def apply(self, conn, row, result):
        changed = amendtext.apply_columns(conn, "us_divisions", "division_key", row["key"], result)
        return amendtext.apply_columns(conn, "us_divisions", "division_key", row["key"], result,
                                       areas_col="own_areas", terms_col=None, tier_col=None) or changed


def make_reader(client):
    return UnitedStatesReader(client)
