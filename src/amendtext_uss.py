"""The fifty state legislatures: what a held roll call was on (20 December 2026).

src/amendtext.py is the design; src/us_states_texts.py chooses the texts and
pulls the plain-English part out of each. The links come from Open States'
bulk files (uss_documents, kept by tools/us_states.py and filled back by
tools/us_states_texts.py --docs); the texts from the states' own sites.

WHICH VOTES. Roll calls on our ground (the bill's judge score 2 or 3) whose
names are trusted (positions_ok 1, 2 or 3) and which the vote judge has not
given a side: never judged, or judged UNCLEAR. A vote the judge has read
keeps its reading; when its text arrives later the judge is offered it
again on its own (src/vote_verdicts.inputs_hash).

WHAT IS STORED per vote (amendment_text, cc 'uss', keyed by the vote id):
the amendment the motion names, when the state prints it as a document of
its own and the motion's identifier finds exactly one (its first 800
characters as the purpose); and the bill's digest, analysis or summary, or
failing one its printed text current on the vote's date (its plain-English
part as the purpose, 700 characters beside an amendment, 1,400 alone). The
judge reads 1,500 characters of it (src/vote_verdicts.TEXT_CHARS).

NO AREAS ARE APPLIED: a state roll call takes its areas from its bill's
judge score (src/vote_verdicts.UsStatesSource), so `apply` does nothing and
the match is kept for review only. A text that cannot be read (a Word file,
a refused host) is a gap, asked again next run.
"""

from __future__ import annotations

import os
import re
from urllib.parse import urlsplit

from src import amendtext, ca_pubinfo, filter as filt, us_states_texts as ust

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAXONOMY = os.path.join(ROOT, "config", "taxonomy.yaml")
FEED = "uss-amendment-text"
AMEND_CHARS, BESIDE_CHARS, ALONE_CHARS = 800, 700, 1400
# Hawaii's capitol.hawaii.gov answers us with Cloudflare's block page (20 December 2026, the Mini and the
# cloud alike); the Legislature serves the same files, same paths, from data.capitol.hawaii.gov, no challenge.
HAWAII = re.compile(r"^https://(?:www\.)?capitol\.hawaii\.gov/", re.I)
HOST_FAILS_TO_SKIP = 3   # a host failing this many reads in a row is not asked again this run
TN_MAX_READ = 40         # printed amendments read per Tennessee bill for their headers
BODY_CHARS = 3000        # each text's body as stored (amendtext caps at 20,000; thousands of votes)


class UsStatesReader(amendtext.Reader):
    cc, table, key_col = "uss", "uss_votes", "vote_id"
    version = "1"         # bump when the link or summary rule changes: cached reads are redone

    def __init__(self, client, conn=None):
        self.client = client
        self._tax = None
        self._docs = {}
        self._texts = {}
        self._conn = conn
        self._host_fails = {}       # host -> failed reads in a row
        self._ca = ca_pubinfo.CaPubinfo(client)
        self._journals = {}         # South Carolina Journal pages, as markup

    def taxonomy(self):
        if self._tax is None:
            # The states' own taxonomy view (tools/us_states.py load_taxonomy).
            self._tax = (filt.load_taxonomy(TAXONOMY, country="us-states"),
                         filt.Watchlist(entities=[], bill_titles=[], act_shorts=[]), None)
        return self._tax

    def candidates(self, conn):
        self._conn = conn
        self._docs = {}
        for r in conn.execute(
                "SELECT d.bill_id, d.doc_id, d.kind, d.ord, d.note, d.date, d.url, d.media_type "
                "FROM uss_documents d WHERE d.bill_id IN (SELECT bill_id FROM uss_bills WHERE triage_score >= 2)"):
            self._docs.setdefault(r[0], []).append(
                {"doc_id": r[1], "kind": r[2], "ord": r[3], "note": r[4], "date": r[5], "url": r[6],
                 "media_type": r[7]})
        rows = conn.execute(
            "SELECT v.vote_id, v.bill_id, v.state, v.date, v.motion, v.chamber, b.identifier, b.title, b.areas "
            "FROM uss_votes v JOIN uss_bills b ON b.bill_id = v.bill_id "
            "LEFT JOIN vote_verdicts vv ON vv.cc = 'uss' AND vv.division_key = v.vote_id "
            "WHERE b.triage_score >= 2 AND v.positions_ok IN (1, 2, 3) "
            "AND (vv.division_key IS NULL OR vv.with_us_side IS NULL) "
            "ORDER BY v.date DESC, v.vote_id").fetchall()
        return [{"key": r[0], "bill_id": r[1], "state": r[2], "date": r[3], "motion": r[4], "chamber": r[5],
                 "identifier": r[6], "title": "{0} {1} ({2})".format(r[6] or "", r[7] or "", r[4] or ""),
                 "areas": r[8] or "[]"} for r in rows]

    def refs(self, row):
        docs = self._docs.get(row["bill_id"]) or []
        if not docs:
            return []
        linked, _ = ust.link_amendments(row["state"], row["motion"], row["chamber"], row["date"], docs)
        out = [d["doc_id"] for _, d in linked]
        if row["state"] == "tn" and ust.tn_motion_keys(row["motion"]):
            out += [d["doc_id"] for d in ust.tn_candidates(docs, row["chamber"])[:TN_MAX_READ]]
        if row["state"] == "sc" and row["chamber"] == "lower" and ust.sc_motion_amendment(row["motion"]) is not None:
            out.append("sc-hj-{0}-{1}".format((row["date"] or "")[:10], ust.sc_motion_amendment(row["motion"])))
        bill = ust.choose_digest(docs, row["date"]) or ust.choose_version(docs, row["date"])
        if bill is not None:
            out.append(bill["doc_id"])
        return out

    def _text(self, doc):
        url = doc["url"]
        if url not in self._texts:
            # A state site that times out on the Mini (20 December 2026: Ohio,
            # New Jersey, Rhode Island, Illinois) cost minutes a document for
            # thousands of documents: after HOST_FAILS_TO_SKIP failures in a
            # row its documents are gaps for the rest of the run.
            vid = ca_pubinfo.version_id(url)
            if vid:
                # California's leginfo refuses us; the same version from the
                # Legislature's bulk download (src/ca_pubinfo.py).
                try:
                    self._texts[url] = (self._ca.text(vid), None)
                except Exception as exc:                # noqa: BLE001 - a gap, never fatal
                    self._texts[url] = (None, "{0}: {1}".format(type(exc).__name__, str(exc)[:160]))
                return self._texts[url]
            host = urlsplit(url).netloc.lower()
            if self._host_fails.get(host, 0) >= HOST_FAILS_TO_SKIP:
                return None, "{0} skipped this run after {1} failed reads in a row".format(host, HOST_FAILS_TO_SKIP)
            try:
                # The bulk files' older links are plain http; Tennessee answers
                # those 403 and the same path over https 200 (20 December 2026).
                ask = "https://" + url[len("http://"):] if url.startswith("http://") else url
                ask = HAWAII.sub("https://data.capitol.hawaii.gov/", ask)
                raw = self.client.get_bytes(ask, FEED, "uss-doc-{0}".format(doc["doc_id"]), archive=False)
                self._texts[url] = (ust.document_text(raw, url, doc.get("media_type")), None)
                if str(doc.get("doc_id", "")).startswith("sc-hj-"):
                    self._journals[url] = raw.decode("utf-8", "replace") if isinstance(raw, bytes) else raw
                self._host_fails[host] = 0
            except Exception as exc:                    # noqa: BLE001 - a gap, never fatal
                self._texts[url] = (None, "{0}: {1}".format(type(exc).__name__, str(exc)[:120]))
                self._host_fails[host] = self._host_fails.get(host, 0) + 1
        return self._texts[url]

    def _tn_link(self, row, docs):
        """Tennessee floor amendments, linked by reading the printed headers."""
        keys = ust.tn_motion_keys(row["motion"])
        if not keys:
            return [], []
        headers = []
        for d in ust.tn_candidates(docs, row["chamber"])[:TN_MAX_READ]:
            body, _ = self._text(d)
            headers.append((d, ust.tn_header(body)))
        linked, missing = [], []
        for k in keys:
            label = "No. {0} by {1}".format(k[0], k[1].title())
            hit = ust.tn_match(k, headers)
            if hit is None:
                missing.append(label)
            else:
                linked.append((label, hit))
        return linked, missing

    def _sc_amendment(self, row):
        """(entry, None) for the South Carolina House amendment the motion
        names, read from that day's House Journal; (None, why) when not."""
        num = ust.sc_motion_amendment(row["motion"])
        if num is None or not row.get("date"):
            return None, None
        url = ust.sc_journal_url("lower", row["date"])
        body, why = self._text({"url": url, "doc_id": "sc-hj-" + row["date"][:10], "media_type": "text/html"})
        words = ust.sc_amendment_text(self._journals.get(url) or "", row.get("identifier"), num)
        if not words:
            return None, "No. {0} ({1})".format(num, why or "not printed once in the House Journal of the day")
        return amendtext.entry("Amendment No. {0}".format(num), "amendment", "sc-hj-{0}-{1}".format(
            row["date"][:10], num), url, words, words[:BODY_CHARS], purpose_chars=AMEND_CHARS), None

    def fetch(self, row, refs):
        docs = {d["doc_id"]: d for d in self._docs.get(row["bill_id"]) or []}
        linked, missing = ust.link_amendments(row["state"], row["motion"], row["chamber"], row["date"],
                                              list(docs.values()))
        if row["state"] == "tn":
            linked, missing = self._tn_link(row, list(docs.values()))
        texts, gaps = [], []
        if row["state"] == "sc" and row["chamber"] == "lower":
            got, why = self._sc_amendment(row)
            if got:
                texts.append(got)
            elif why:
                missing.append(why)
        for key, d in linked:
            body, why = self._text(d)
            if body and body.strip():
                if row["state"] == "tn":
                    body = ust.tn_body(body)
                purpose = ust.summary_of(body, AMEND_CHARS) if row["state"] == "la" else " ".join(body.split())
                texts.append(amendtext.entry("Amendment {0}".format(key), "amendment", d["doc_id"], d["url"],
                                             purpose, body[:BODY_CHARS], purpose_chars=AMEND_CHARS))
            else:
                gaps.append("amendment {0}: {1}".format(key, why or "empty"))
        bill = ust.choose_digest(list(docs.values()), row["date"])
        kind = "digest"
        if bill is None:
            bill, kind = ust.choose_version(list(docs.values()), row["date"]), "bill text"
        if bill is not None:
            body, why = self._text(bill)
            if (not body or not body.strip()) and kind == "digest":
                bill, kind = ust.choose_version(list(docs.values()), row["date"]), "bill text"
                body, why = self._text(bill) if bill is not None else (None, "no version")
            if body and body.strip():
                chars = BESIDE_CHARS if texts else ALONE_CHARS
                purpose, found = ust.find_summary(body, chars)
                if not found and kind == "bill text":
                    # The version on the day prints no summary: the first
                    # printing usually does (Colorado's Bill Summary, Iowa's
                    # Explanation before a reprint drops it).
                    for other in ust.other_versions(list(docs.values()), bill):
                        obody, _ = self._text(other)
                        got, ok = ust.find_summary(obody or "", chars)
                        if ok:
                            bill, body, purpose = other, obody, got
                            break
                label = "{0} {1} ({2})".format(row.get("identifier") or "the bill",
                                              "digest" if kind == "digest" else "text",
                                              " ".join((bill.get("note") or kind).split())[:60])
                texts.append(amendtext.entry(label, kind, bill["doc_id"], bill["url"],
                                             purpose, body[:BODY_CHARS], purpose_chars=chars))
            else:
                gaps.append("the bill's {0}: {1}".format(kind, why or "empty"))
        if not texts:
            return amendtext.unreadable(refs, "; ".join(gaps) or "nothing linked")
        lk = amendtext.Lookup("ok", refs=list(refs), texts=texts)
        if gaps or missing:
            lk.reason = "; ".join(gaps + ["amendment {0} not printed as one document".format(k) for k in missing])
        return lk

    def apply(self, conn, row, result):
        return False            # a state vote's areas are its bill's (see the docstring)


def make_reader(client):
    return UsStatesReader(client)
