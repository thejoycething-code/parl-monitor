"""Austria: draft Verordnungen in Begutachtung (19 October 2026) and, since 27
October 2026, the made federal Verordnungen of the Bundesgesetzblatt Teil II
read from RIS itself (Chris, 27 October 2026: "Austria build").

DRAFTS (source 'gd', mirrored from gov_docs, src/secondary_leg.from_gov_docs:
nothing is fetched for them here, and the gov docs step runs first in the
weekly job). Draft Verordnungen in Begutachtung are 'proposed', the
Begutachtungsfrist a 'comment_closes' DEADLINE: from the Parliament's Filter
list (gov_docs 'me') and, since 23 October 2026, from RIS's
Begutachtungsentwürfe (gov_docs 'begut', every ministry's draft, not only
those sent to Parliament). The mirror also re-files the made Verordnungen
gov_docs 'bgbl' holds (the history backfill's years, 2010 on), 'registered'
on their Ausgabedatum; a made Verordnung whose title equals a draft's
(src/secondary_leg.norm_title, exact) closes that draft ('final').

MADE VERORDNUNGEN (source 'bgbl', read here; 27 October 2026). gov_docs
'bgbl' keeps only what its precision gate passes on the TITLE (a made
regulation needs a tier-1 term there) and never reads a Verordnung's text,
so in its first week it kept 1 of 162 BGBl documents (a Bundesgesetz) and
the mirror stored nothing (sec_leg_runs 'gd' of 21 and 24 October: 0 made).
The archived year of BgblAuth replies (23 October 2025 to 24 October 2026,
the at:secondary backfill's period) holds 404 Verordnungen in BGBl II; their
titles alone put none on our ground (two matched: area 11 only, and a
tier-2 term). This source reads BGBl II itself from the RIS OGD API and,
for each Verordnung, its text through the ContentUrl the reply returned
(the HTML rendering), so that:

  * ON OUR GROUND is the gov docs rule, applied to the text as well as the
    title: a tier-1 term in the title (src/gov_docs.classify, on_ground) or
    a tier-1 term in one passage of the text (src/gov_docs.classify_text,
    as gov docs reads other countries' pages); area 11 alone is never ours.
    Each text is read once (gov_doc_text_reads, under the doc_id gov_docs
    gives the same document, 'bgbl:<RIS ID>', so neither reader asks twice).
  * THE STAGES are what an Austrian Verordnung has: 'registered' on its
    Ausgabedatum (the BGBl's date of publication, when it is made law) and
    'in_force' on the date its own Inkrafttreten clause gives (in_force_of:
    "tritt mit 1. Jänner 2027 in Kraft"; "mit dem der Kundmachung folgenden
    Tag" and "mit Ablauf des Tages der Kundmachung" are the day after the
    Ausgabedatum). A clause we cannot read to a date records nothing; no
    date is guessed.
  * SCRUTINY. A federal Verordnung goes before no parliamentary procedure
    in general: the minister or the government makes it under its Act
    (Art. 18 Abs. 2 B-VG) and it is published; its review is the
    Verfassungsgerichtshof's (Art. 139 B-VG), judicial and after the fact.
    So PROCEDURE is None, and the edition's block says "none recorded". The
    exception the text itself states: a Verordnung made "im Einvernehmen
    mit dem Hauptausschuss des Nationalrates" (Art. 55 Abs. 2 B-VG, where
    its Act requires the Nationalrat's main committee to consent) gets
    HAUPTAUSSCHUSS as its procedure; the date of that consent is not in the
    BGBl, so no step is recorded for it.

Its instruments are keyed exactly as the mirror keys the same document
('gd:bgbl:<RIS ID>'), so a Verordnung both readers hold is ONE row, and a
made Verordnung whose title equals a draft's is recorded on the draft's row
('gd:me:...' or 'gd:begut:...': 'registered' and 'final'), as the mirror does.

RIS (23 October 2026: RIS-IT Support's written conditions; src/ris_ogd.py,
src/robots_guard.PERMISSIONS, docs/austria-scope.md). Every request goes
through src/ris_ogd.RisClient: Vienna 20:00 to 05:00, weekends and Austrian
public holidays only; at least 2 s between requests and one at a time; the
Mac Mini only (never GitHub's runners); at most ris_ogd.MAX_REQUESTS a
process (no bulk); documents only through ContentUrls a reply of this run
returned. The listing is the History query for BgblAuth since the last ok
run (a day's overlap), as RIS-IT Support asked; only a first run (no ok run
of this source on record) searches by Kundmachung date, and only
FIRST_RUN_DAYS back (the edition block's live window,
src/secondary_leg.LIVE_DAYS), not the year. OUTSIDE THE WINDOW nothing is
asked: the source returns a skip (no run row, no gap: src/secondary_leg.collect
logs it), and the next run in the window picks up from the last ok run, so a
skipped week costs nothing. In the history backfill (PM_BACKFILL=1) it skips
too: the backfill's own reader (gov docs 'bgbl' by year) holds those years
and the mirror files them.

THE TEXT BACKLOG. At most TEXT_READS texts a run (and never past the
source's time budget, src/secondary_leg.SOURCE_SECONDS), title matches
first, then newest first; a run that leaves texts unread records a gap
naming how many, so the run is not ok and the next one lists the same days
again and reads on (texts already read are skipped). A weekly History holds
some ten Verordnungen.

LANDESGESETZBLÄTTER (the Länder's Verordnungen, LgblAuth) are not read: nine
gazettes in an application of their own, and the Landtage's documents are
already a section of the edition (tools/at_landtage.py). Teil II first, as
Chris asked.
"""

from __future__ import annotations

import datetime
import os
import re
import time

from src import gov_docs as G
from src import ris_ogd as R
from src import secondary_leg as SL

CC = "at"
PROCEDURE = None
HAUPTAUSSCHUSS = ("Einvernehmen mit dem Hauptausschuss des Nationalrates (Art. 55 Abs. 2 B-VG), "
                  "date not published")

FEED = "at-ris"
SOURCE = "bgbl"
FIRST_RUN_DAYS = SL.LIVE_DAYS
LIST_PAGES = 5               # 500 documents: a History week has tens
TEXT_READS = 40              # with LIST_PAGES, under ris_ogd.MAX_REQUESTS (60) a process


# --- the BgblAuth reply ------------------------------------------------------------

def _html_url(data):
    """The HTML ContentUrl of a reference's main document (the rendering we
    read), or None."""
    for url in R.content_urls(data.get("Dokumentliste") or {}):
        if url.lower().endswith(".html"):
            return url
    return None


def parse_teil2(doc):
    """(hits, [Verordnung]) from a BgblAuth search or History reply: the
    references of BGBl Teil II whose Typ is a Verordnung (Teil I's Gesetze and
    every Kundmachung are left out), each a dict with id, nummer, title,
    long_title, body, date (the Ausgabedatum), url (the ELI, a link for
    people, never fetched) and text_url (the HTML ContentUrl). Raises
    ValueError on the API's error object."""
    total, refs = R.results(doc)
    out = []
    for ref in refs:
        data = (ref or {}).get("Data") or {}
        meta = data.get("Metadaten") or {}
        tech, br = meta.get("Technisch") or {}, meta.get("Bundesrecht") or {}
        auth = br.get("BgblAuth") or {}
        if auth.get("Teil") != "Teil2" or "verordnung" not in (auth.get("Typ") or "").lower():
            continue
        doc_id = tech.get("ID")
        long_title = (br.get("Titel") or "").strip()
        title = (br.get("Kurztitel") or "").strip() or long_title
        if not doc_id or not title:
            continue
        out.append({"id": doc_id, "nummer": (auth.get("Bgblnummer") or "").strip(), "title": title,
                    "long_title": long_title if long_title != title else "",
                    "body": tech.get("Einbringer") or tech.get("Organ"),
                    "date": SL.iso(auth.get("Ausgabedatum") or br.get("Kundmachungsdatum")),
                    "url": br.get("Eli") or (meta.get("Allgemein") or {}).get("DokumentUrl"),
                    "text_url": _html_url(data)})
    return total, out


# --- the text: Inkrafttreten and the Hauptausschuss ---------------------------------

MONTHS = {"jänner": 1, "januar": 1, "jaenner": 1, "februar": 2, "feber": 2, "märz": 3, "maerz": 3,
          "april": 4, "mai": 5, "juni": 6, "juli": 7, "august": 8, "september": 9, "oktober": 10,
          "november": 11, "dezember": 12}
# A clause: 'tritt' or 'treten', then 'in Kraft', with no other 'tritt' or
# 'treten' between (so 'tritt ... außer Kraft und ... tritt ... in Kraft'
# yields the second), within one line of the text (a paragraph).
_CLAUSE = re.compile(r"\b(?:tritt|treten)\b(?:(?!\b(?:tritt|treten)\b).){0,300}?\bin\s+Kraft\b", re.I)
_LONG = re.compile(r"\b(\d{1,2})\.\s*(" + "|".join(MONTHS) + r")\s+(\d{4})\b", re.I)
_NUM = re.compile(r"\b(\d{1,2})\.(\d{1,2})\.(\d{4})\b")
_NEXT_DAY = re.compile(r"(?:der|die)\s+Kundmachung\s+folgenden\s+Tag|Ablauf\s+des\s+Tag(?:es)?\s+der\s+"
                       r"Kundmachung", re.I)


def _dates(sentence):
    out = []
    for d, m, y in _LONG.findall(sentence):
        try:
            out.append(datetime.date(int(y), MONTHS[m.lower()], int(d)))
        except ValueError:
            pass
    for d, m, y in _NUM.findall(sentence):
        try:
            out.append(datetime.date(int(y), int(m), int(d)))
        except ValueError:
            pass
    return out


def in_force_of(text, published):
    """(date, sentence) from a Verordnung's Inkrafttreten clause, or (None,
    None). The earliest date any 'tritt/treten ... in Kraft' sentence gives
    (an 'außer Kraft' sentence is not one); 'mit dem der Kundmachung
    folgenden Tag' and 'mit Ablauf des Tages der Kundmachung' are the day
    after the Ausgabedatum (`published`). Nothing is guessed: a clause with
    no date we can read gives (None, None)."""
    best = None
    for line in (text or "").splitlines():
        for m in _CLAUSE.finditer(line):
            clause = m.group(0)
            if re.search(r"au(?:ß|ss)er\s+Kraft", clause, re.I):
                continue
            found = _dates(clause)
            if _NEXT_DAY.search(clause) and published:
                found.append(datetime.date.fromisoformat(published) + datetime.timedelta(days=1))
            words = " ".join(line[max(0, m.start() - 160):m.end()].split())
            for d in found:
                if best is None or d < best[0]:
                    best = (d, words)
    return (best[0].isoformat(), best[1]) if best else (None, None)


def with_hauptausschuss(text):
    return bool(re.search(r"Einvernehmen\s+mit\s+dem\s+Hauptausschu(?:ss|ß)\s+des\s+Nationalrat",
                          text or "", re.I))


def text_of(page):
    """A RIS document's HTML as text, one line a block (src/gov_docs.page_text,
    which keeps lines of 40 characters or more: the clauses are)."""
    return G.page_text(page)


# --- the reader ---------------------------------------------------------------------

def last_ok_run(conn):
    try:
        row = conn.execute("SELECT MAX(run_date) FROM sec_leg_runs WHERE cc = ? AND source = ? AND ok = 1",
                           (CC, SOURCE)).fetchone()
    except Exception:                                   # noqa: BLE001
        return None
    return row[0] if row and row[0] else None


def text_read(conn, doc_id, published):
    try:
        row = conn.execute("SELECT published FROM gov_doc_text_reads WHERE cc = ? AND doc_id = ?",
                           (CC, doc_id)).fetchone()
    except Exception:                                   # noqa: BLE001
        return False
    return bool(row) and (row[0] or "") == (published or "")


def drafts_by_title(conn, today):
    """{norm_title: draft instrument} for the drafts the mirror files
    (gov_docs 'me' and 'begut'), so a made Verordnung closes its draft."""
    got = SL.from_gov_docs(conn, CC, today, sources=("me", "begut"), procedure=PROCEDURE)
    out = {}
    for inst in got.instruments:
        key = SL.norm_title(inst["title"])
        if key and inst["kind"] == "draft regulation":
            out.setdefault(key, inst)
    return out


def made_steps(v, in_force, sentence):
    steps = [SL.step("registered", v["date"], detail="{0} (Verordnung); RIS, CC BY 4.0".format(
        v["nummer"] or v["id"]), url=v["url"])]
    if in_force:
        steps.append(SL.step("in_force", in_force, detail=sentence, url=v["url"]))
    return steps


def _listing(rc, mode, since, today, gaps):
    """The BGBl II Verordnungen History (or the first run's search) lists, page
    by page. Returns (verordnungen, pages read)."""
    from src.gov_doc_sources import at as gat
    listed, seen, pages = [], set(), 0
    for page in range(1, LIST_PAGES + 1):
        url = (R.history_url("BgblAuth", since, today, page) if mode == "history"
               else R.search_url("Bundesrecht", gat.bgbl_params(since, today), page))
        try:
            doc = rc.get_json(url, FEED, "secleg-bgbl2-{0}-{1}-{2}-p{3}".format(mode, since, today, page))
            total, got = parse_teil2(doc)
        except R.RisClosed as exc:
            gaps.append(str(exc))
            break
        except ValueError as exc:
            gaps.append(str(exc)[:200])
            break
        except Exception as exc:                        # noqa: BLE001
            gaps.append("RIS BgblAuth page {0} unreadable: {1}".format(page, str(exc)[:160]))
            break
        pages = page
        for v in got:
            if v["id"] not in seen:
                seen.add(v["id"])
                listed.append(v)
        if page * 100 >= total:
            break
    else:
        gaps.append("RIS BgblAuth: more than {0} pages since {1}; the rest wait for the next run".format(
            LIST_PAGES, since))
    return listed, pages


def _texts(rc, conn, classified, gaps):
    """{RIS ID: text} for the Verordnungen whose text is not yet read: title
    matches first (for their in-force date), then newest first, at most
    TEXT_READS and within SOURCE_SECONDS."""
    todo = [(v, e) for v, e in classified if v["text_url"] and not text_read(conn, e["doc_id"], v["date"])]
    todo.sort(key=lambda ve: ve[0]["date"] or "", reverse=True)
    todo.sort(key=lambda ve: not G.on_ground(ve[1]))
    started, texts = time.monotonic(), {}
    for i, (v, _e) in enumerate(todo):
        if i >= TEXT_READS or time.monotonic() - started > SL.SOURCE_SECONDS:
            gaps.append("{0} Verordnung text(s) not read this run (at most {1} a run); the next run "
                        "lists these days again and reads on".format(len(todo) - i, TEXT_READS))
            break
        try:
            page = rc.get_text(v["text_url"], FEED, "secleg-text-" + v["id"])
        except R.RisClosed as exc:
            gaps.append("{0}; {1} text(s) not read".format(exc, len(todo) - i))
            break
        except Exception as exc:                        # noqa: BLE001
            gaps.append("text of {0} unreadable: {1}".format(v["id"], str(exc)[:120]))
            continue
        texts[v["id"]] = text_of(page)
    return texts


def read_bgbl(conn, client, today, log=print):
    """BGBl Teil II's Verordnungen from RIS: the listing, the texts, the
    instruments on our ground. Returns SL.got(...); a skip (outside RIS's
    hours, a GitHub runner, the history backfill, no client) is
    SL.got([], note=why, skipped=True): nothing asked, nothing recorded."""
    if client is None:
        return SL.got([], note="no client (an offline run): RIS not asked", skipped=True)
    if os.environ.get("PM_BACKFILL") == "1":
        return SL.got([], note="history backfill: the BGBl's years are read by gov docs 'bgbl' and "
                               "filed by the mirror", skipped=True)
    rc = R.wrap(client)
    why = rc.refusal()
    if why:
        return SL.got([], note=why, skipped=True)
    last = last_ok_run(conn)
    if last and last < today:
        mode, since = "history", (datetime.date.fromisoformat(last) - datetime.timedelta(days=1)).isoformat()
    else:
        mode, since = "search", (datetime.date.fromisoformat(today)
                                 - datetime.timedelta(days=FIRST_RUN_DAYS)).isoformat()
    gaps = []
    listed, pages = _listing(rc, mode, since, today, gaps)
    taxes, wl = G.taxonomies(CC), G.watchlist(CC)
    classified = [(v, G.classify(G.entry("bgbl", v["id"], v["title"], "regulation", body=v["body"],
                                         published=v["date"], url=v["url"], summary=v["long_title"] or None,
                                         refs=[v["nummer"]]), taxes, wl))
                  for v in listed]
    texts = _texts(rc, conn, classified, gaps)
    drafts = drafts_by_title(conn, today) if listed else {}
    out, by_text = [], 0
    for v, e in classified:
        text = texts.get(v["id"])
        if text is not None:
            hit = None if G.on_ground(e) else G.classify_text(e, text, taxes)
            conn.execute("INSERT OR REPLACE INTO gov_doc_text_reads (cc, doc_id, published, read_on, matched) "
                         "VALUES (?,?,?,?,?)", (CC, e["doc_id"], v["date"], today, 1 if hit else 0))
            if hit:
                e, by_text = hit, by_text + 1
        draft = drafts.get(SL.norm_title(v["title"]))
        if not G.on_ground(e) and not (draft and SL.on_ground(draft)):
            continue
        in_force, sentence = in_force_of(text, v["date"]) if text else (None, None)
        procedure = HAUPTAUSSCHUSS if with_hauptausschuss(text) else PROCEDURE
        if draft:
            out.append(dict(draft, steps=list(draft["steps"]) + made_steps(v, in_force, sentence)
                            + [SL.step("final", v["date"], detail=e["doc_id"], url=v["url"])],
                            refs=list(draft["refs"]) + [e["doc_id"], v["nummer"]],
                            areas=sorted(set(draft["areas"]) | set(e.get("areas") or ())),
                            procedure=procedure))
            continue
        out.append(SL.instrument("gd", e["doc_id"], v["title"], "Verordnung", made_steps(v, in_force, sentence),
                                 body=v["body"], url=v["url"], areas=e.get("areas") or (),
                                 terms=e.get("matched_terms") or (), tier=e.get("tier"),
                                 watch_keys=e.get("watch_keys") or (), refs=[e["doc_id"], v["nummer"]],
                                 procedure=procedure))
    conn.commit()
    note = ("BgblAuth {0} since {1}: {2} Verordnungen in BGBl II in {3} page(s), {4} texts read, {5} on "
            "our ground ({6} by their text). {7}").format(
        "History" if mode == "history" else "search", since, len(listed), pages, len(texts), len(out),
        by_text, R.ATTRIBUTION)
    return SL.got(out, note=note, gaps=gaps, listed=len(listed))


SOURCES = (
    SL.gov_docs_source(CC, "Verordnungen: drafts in Begutachtung and the BGBl (mirrored from gov docs)",
                       procedure=PROCEDURE),
    SL.Source(code=SOURCE, name="Bundesgesetzblatt Teil II Verordnungen (RIS OGD, BgblAuth, with their texts)",
              read=read_bgbl, url=R.API + "Bundesrecht?Applikation=BgblAuth", procedure=PROCEDURE),
)
