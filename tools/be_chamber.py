#!/usr/bin/env python3
"""Belgium: what was said in the Chamber's plenary, and the written questions put.

    python3 tools/be_chamber.py                      # the last three weeks
    python3 tools/be_chamber.py --since 2026-09-01
    python3 tools/be_chamber.py --only questions     # one feed
    python3 tools/be_chamber.py --dry-run
    python3 tools/be_chamber.py --reclassify

Parity layer 5 (docs/country-parity-handover.md), 10 October 2026. From the
Integraal Verslag / Compte rendu intégral, the record tools/be_rollcalls.py
reads for its votes (www.lachambre.be, robots.txt's five-second crawl delay
kept); the rest is src/chamber_store.py.

THE RECORD. One HTML file per sitting (/doc/PCRI/html/56/ip143x.html, a Word
export in windows-1252, 0.5 to 3 MB), listed on the plenary page be_rollcalls
already reads. Each contribution opens a paragraph whose first spans are
class "oraspr": its number and the speaker ("02.03 Axel Ronse (N-VA): ...");
the paragraphs after it are the speech, until the next numbered speaker or
the chair. The presiding officer's interventions carry no number and are
never stored. The agenda items are the numbered headings ("02 Questions
jointes de", then the questions, "- Axel Ronse à Bart De Wever (premier
ministre) sur ..."), in both languages; the first language printed is kept
as the debate's title. Each speech is read with both the Dutch and the
French lists, as the Belgian edition's taxonomies say: a speech can change
language mid-sentence.

WRITTEN QUESTIONS (19 October 2026). data.lachambre.be is no longer a
route: on 19 October 2026 its /qrva search returned total 0 for legislature
56 and its /qrva/archive?leg=56 was a 22-byte empty zip (on 9 October it
paged ten at a time with no date, and the archive stopped at 7 September;
docs/belgium-scope.md). The Chamber's own website answers instead: the
search behind its "Questions et reponses ecrites" pages
(/site/wwwcfm/search/search_new_submit.cfm, db=QRVA, the query the site's
own "Nouvelles questions" page sends: deposited on or after a date,
accepted) lists every question deposited since --since on ONE page (523
since 1 August, 0.8 MB), each with its dossier id
("56-Bxxx-1454-0196-2025202613065": legislature, bulletin, department,
number, serial), the author with his member key ("Anthony Dufrane, MR
(06327)", be_members.member_key), the minister asked, the title, the
deposit date, the due date ("Date de delai") and whether the answer is
published. robots.txt allows it; its five-second crawl delay is kept. The
list is read in French and in Dutch (two requests), so each title is
classified with both lists, as the speeches are. A question is keyed
"<legislature>-<department>-<number>" (the bulletin part of the dossier id
changes when it is printed; the serial is shared by a question put to two
ministers): one row per minister asked. The question's text and the answer
are read by src/pq_answers_be.py from the question's own page. The oral
questions are in this record, as the agenda items above.
"""

from __future__ import annotations

import gzip
import html as htmlmod
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import chamber_store as cs  # noqa: E402
from src.http import FetchError  # noqa: E402
import be_rollcalls as be  # noqa: E402

CC = "be"
FEED = "be-chamber"
LEG = be.CURRENT_LEGISLATURE
MAX_SITTINGS = 12
# An earlier legislature (--term, the history backfill, 23 October 2026:
# Chris, "backfill everyone back to 2010"): its own plenary list
# (be_rollcalls.cri_list) and its questions' search; more sittings a run,
# said when the cap stops it.
MAX_SITTINGS_TERM = 200


def leg_of(run):
    return int(getattr(run, "term", None) or LEG)

BLOCK = re.compile(r"(?is)<(p|h[1-4])\b[^>]*>(.*?)</\1>")
NUMBERED = re.compile(r"^(\d{2})\.(\d{2})\s+(.+?)\s*(?:\(([^()]{1,40})\))?\s*:\s*(.*)$", re.S)
ITEM = re.compile(r"^(\d{2})\s+(.*)$")


def _text(markup):
    return " ".join(htmlmod.unescape(re.sub(r"<[^>]+>", " ", markup)).replace("\xa0", " ").split())


def parse_record(raw):
    """(date, [(item_no, debate, speaker, party, text, office)]) from one sitting."""
    markup = be.decode(raw)
    # The whole record, not its first 200,000 characters: from 2024 the Word
    # export opens with a style sheet longer than that, so the 55th's last
    # sittings (55/284, 55/295) read as "no record" and the legislature's
    # history run stopped at its first sitting (23 October 2026).
    date = be.record_date(be.plain(markup))
    titles, item, out, current = {}, None, [], None
    for tag, body in BLOCK.findall(markup):
        text = _text(body)
        if not text:
            continue
        if tag.lower().startswith("h"):
            im = ITEM.match(text)
            if im:
                item = im.group(1)
                titles.setdefault(item, im.group(2))
            elif text.startswith("- ") and item and len(titles[item]) < 300:
                titles[item] = (titles[item] + " " + text).strip()
            current = None
            continue
        if "oraspr" in body:
            nm = NUMBERED.match(text)
            if nm:
                # "Annelies Verlinden, ministre": the office after a comma.
                who, _, office = nm.group(3).partition(",")
                current = [item, " ".join(who.split()), nm.group(4), [nm.group(5)],
                           " ".join(office.split()) or None]
                out.append(current)
            else:
                current = None                  # the chair, or a procedural line
            continue
        if current is not None:
            current[3].append(text)
    speeches = [(i, titles.get(i), who, party, "\n".join(p for p in paras if p), office)
                for i, who, party, paras, office in out]
    return date, speeches


def record_cache():
    """Where the Mini keeps a copy of the published sitting records
    (~/runner/cache/be-criv, or $BE_CRIV_CACHE); None elsewhere."""
    path = os.environ.get("BE_CRIV_CACHE")
    if path:
        return path
    runner = os.path.join(os.path.expanduser("~"), "runner")
    return os.path.join(runner, "cache", "be-criv") if os.path.isdir(runner) else None


def archived_records(run, leg):
    """{sitting: path} of an earlier legislature's records already archived
    by be_rollcalls (the same pages), here or in the record cache, which is
    filled from the published raw archive first. 13 November 2026: the
    Chamber's firewall refused us after a day of reading, and every sitting
    of the 52nd to 55th was already archived, so their speeches need no
    request at all."""
    roots = [getattr(run.client, "raw_dir", None) or os.path.join(ROOT, "data", "raw")]
    cache = record_cache()
    if cache:
        os.makedirs(cache, exist_ok=True)
        try:
            be.fetch_published_records(cache, log=lambda *_: None)
        except Exception as exc:                 # the release unreachable: read what is here
            run.log("  [CRIV] published records not copied: {0}".format(str(exc)[:100]))
        roots.append(cache)
    return be.archived_sittings(roots, leg)


def speeches(run):
    leg = leg_of(run)
    archived = archived_records(run, leg) if leg != LEG else {}
    if archived:
        listed = sorted(archived)
        run.log("  [CRIV] legislature {0}: {1} archived record(s), read without a request".format(
            leg, len(listed)))
    else:
        try:
            listed = be.parse_sitting_list(be.decode(run.client.get_bytes(
                be.cri_list(leg), FEED, "cri-list" if leg == LEG else "cri-list-{0}".format(leg))), leg)
        except FetchError as exc:
            run.gap("plenary listing unreadable: {0}".format(str(exc)[:100]))
            return
    cap = MAX_SITTINGS if leg == LEG else MAX_SITTINGS_TERM
    until = getattr(run, "until", None)
    if len(listed) > cap and leg != LEG:
        run.log("  [CRIV] {0} sitting(s) listed, {1} a run; the rest next run".format(
            len(listed), cap))
    for number in sorted(listed, reverse=True)[:cap]:
        doc_id = "{0}/{1}".format(leg, number)
        old, status = cs.read_state(run.conn, CC, doc_id)
        if status == "read":
            if not run.dry_run:
                cs.seen(run.conn, CC, doc_id, run.today)
                # Commit per item: never hold the write lock across a request (24 October 2026: Chris, 'fix the Ecuador lock issue now').
                run.conn.commit()
            if old and old <= run.since:
                break
            continue
        if run.out_of_time("sittings", run.docs):
            return
        url = be.CRIV.format(leg, number)
        if number in archived:
            with gzip.open(archived[number]) as fh:
                raw = fh.read()
        else:
            try:
                raw = run.client.get_bytes(url, FEED, "cri-{0}".format(number) if leg == LEG
                                           else "cri-{0}-{1}".format(leg, number))
            except FetchError as exc:
                run.gap("sitting {0} unreadable: {1}".format(doc_id, str(exc)[:100]))
                continue
        date, items = parse_record(raw)
        if not date:
            # "Site under maintenance!" answers 200 (measured 10 October 2026, sittings
            # 138 to 140): not a record, never marked read; the next run tries again.
            run.gap("sitting {0}: no record in the reply ({1} bytes; the site's maintenance "
                    "page?)".format(doc_id, len(raw)))
            break
        if date <= run.since:
            break
        if until and date > until:
            continue
        titles, kept, matched = {}, [], 0
        for i, (item_no, debate, who, party, text, office) in enumerate(items):
            if debate not in titles:
                titles[debate] = cs.classify_title(run.taxes, debate)
            m = cs.classify_speech(run.taxes, text, titles[debate])
            if not m:
                continue
            sid = "{0}#{1}".format(doc_id, i)
            kept.append(sid)
            matched += 1
            run.speech({"speech_id": sid, "doc_id": doc_id, "date": date,
                        "debate_id": "{0}-{1}".format(doc_id, item_no), "debate": debate,
                        "speaker": who, "party": party,
                        "role": office or ("member" if party else "government"),
                        "person_id": None, "text": text, "url": url,
                        "title_areas": titles[debate].areas}, m)
        if not run.dry_run:
            cs.forget_speeches(run.conn, CC, doc_id, kept)
        # The version is the sitting's date, so a later run can stop at --since.
        run.read(doc_id, "speeches", date, date, len(items), matched, len(raw))
        run.log("  [verslag] {0} {1}: {2} speech(es), {3} on our ground".format(
            doc_id, date, len(items), matched))


def configure(client):
    client.set_host_throttle("www.lachambre.be", be.CRAWL_DELAY_S)


# --- written questions --------------------------------------------------------------

SEARCH = be.HOST + "/site/wwwcfm/search/search_new_submit.cfm?start=0&language={0}&legislist={1}&db=QRVA&query={2}"
QRVA_PAGE = (be.HOST + "/kvvcr/showpage.cfm?section=qrva&language={0}&cfm=qrvaXml.cfm?legislat={1}"
             "&dossierID={2}.xml")
DOSSIER_ID = re.compile(r"dossierID=((\d+)-B\w{3}-(\d+)-(\d+)-\d+)\.xml", re.I)
ROW = re.compile(r'(?is)<tr valign="top">(.*?)(?=<tr valign="top">|$)')
CELL = re.compile(r"(?is)<td[^>]*>\s*<i>(.*?)</i>\s*</td>\s*<td[^>]*>(.*?)</td>")
AUTHOR = re.compile(r"^(.*?),\s*([^,()]*?)\s*\((\w{5})\)\s*$")
DMY = re.compile(r"(\d{2})/(\d{2})/(\d{4})")
ANSWERED = re.compile(r"r[ée]ponse publi|antwoord gepubliceerd|r[ée]ponse re[çc]ue|antwoord ontvangen", re.I)


# The search answers at most 2,000 questions (22 October 2026, branch
# pq-answers-fix: deposited since 1 March 2026 it listed exactly 2,000, the
# oldest of 13 May). A window is asked in slices of WINDOW_DAYS with an upper
# bound (DEPOTDAT<=; 1 March to 12 May gave 1,457), newest first; a slice that
# still comes back at the cap is a gap, never silently short.
WINDOW_DAYS = 45
SEARCH_CAP = 2000


def search_url(lang, since, leg=LEG, until=None, accepted=True):
    from urllib.parse import quote
    query = "(DEPOTDAT>={0})".format(since.replace("-", ""))
    if until:
        query += "<and>(DEPOTDAT<={0})".format(until.replace("-", ""))
    if accepted:
        query += "<and>((accepted)<in>STATUS_SL)"
    return SEARCH.format(lang, leg, quote(query))


def _empty_search(raw):
    """The search's own "no result" page ("Pas de résultat", "Geen resultaat")."""
    return bool(re.search(r"Pas de r(?:&eacute;|é)sultat|Geen resulta", be.decode(raw), re.I))


def windows(since, until, days=WINDOW_DAYS):
    """[(start, end)] ISO slices covering since..until, newest first; the
    newest has no upper bound (end None), as the weekly's one request had."""
    import datetime
    lo, hi = datetime.date.fromisoformat(since), datetime.date.fromisoformat(until)
    out, end = [], None
    while hi >= lo:
        start = max(lo, hi - datetime.timedelta(days=days - 1))
        out.append((start.isoformat(), end))
        hi = start - datetime.timedelta(days=1)
        end = hi.isoformat()
    return out


def question_key(dossier_id):
    """'56-Bxxx-1454-0196-2025202613065' -> '56-1454-0196'."""
    m = DOSSIER_ID.search("dossierID={0}.xml".format(dossier_id))
    return "{0}-{1}-{2}".format(m.group(2), m.group(3), m.group(4)) if m else None


def _iso(dmy):
    m = DMY.search(dmy or "")
    return "{0}-{1}-{2}".format(m.group(3), m.group(2), m.group(1)) if m else None


def _plain(markup):
    return " ".join(htmlmod.unescape(re.sub(r"<[^>]+>", " ", markup or "")).replace("\xa0", " ").split())


def parse_question_list(raw):
    """{key: record} from one language's search result page."""
    markup = be.decode(raw)
    out = {}
    for row in ROW.findall(markup):
        m = DOSSIER_ID.search(row)
        if not m:
            continue
        rec = {"dossier_id": m.group(1), "key": question_key(m.group(1)), "status": []}
        for label, value in CELL.findall(row):
            lab = be.fold(_plain(label))
            val = _plain(re.sub(r"(?is)<i>.*?</i>", " ", value))
            rec["status"] += [_plain(x) for x in re.findall(r"(?is)<i>(.*?)</i>", value) if _plain(x)]
            if lab.startswith("auteur"):
                a = AUTHOR.match(val)
                rec["asker"], rec["party"], rec["member_key"] = (
                    (" ".join(a.group(1).split()), a.group(2) or None, a.group(3)) if a else (val, None, None))
            elif lab.startswith("departement"):
                rec["addressee"] = val
            elif lab.startswith("tit"):
                rec["title"] = val
            elif "pot" in lab or "indiening" in lab:
                rec["date"] = _iso(val)
            elif "lai" in lab or "termijn" in lab:
                rec["due"] = _iso(val)
        out[rec["key"]] = rec
    return out


def questions(run):
    leg = leg_of(run)
    until = getattr(run, "until", None)
    lists = {"fr": {}, "nl": {}}
    slices = windows(run.since, until or run.today)
    if until and slices:
        slices[0] = (slices[0][0], until)
    # An earlier legislature's search finds nothing with the "accepted"
    # status the current one is asked with (legislature 55, 23 October 2026:
    # all 82 slices "Pas de résultat"). Probed 13 November 2026: 1 March to
    # 15 April 2024 gave 0 with it and 514 questions without it. So an
    # earlier legislature is asked without it; if the current one's slice is
    # ever empty with it, that slice is asked again without it.
    accepted = leg == LEG
    for start, end in slices:
        for lang in ("fr", "nl"):
            tries = (accepted, False) if accepted else (accepted,)
            for status in tries:
                try:
                    raw = run.client.get_bytes(
                        search_url(lang, start, leg, until=end, accepted=status), FEED,
                        "qrva-{0}{1}-{2}{3}{4}".format(
                            lang, "" if leg == LEG else "-{0}".format(leg), start,
                            "-" + end if end else "", "" if status else "-any"))
                except FetchError as exc:
                    run.gap("written questions since {0} ({1}) unreadable: {2}".format(
                        start, lang, str(exc)[:100]))
                    return
                got = parse_question_list(raw)
                if got or not _empty_search(raw):
                    if not status and got and accepted:
                        accepted = False
                        run.log("  [qrva] legislature {0}: found without the 'accepted' status; "
                                "the rest is asked without it".format(leg))
                    break
            if len(got) >= SEARCH_CAP:
                run.gap("written questions {0} to {1} ({2}): {3} listed, the search's cap; "
                        "some may be missing".format(start, end or run.today, lang, len(got)))
            lists[lang].update(got)
    fr, nl = lists["fr"], lists["nl"]
    if not fr and not nl:
        run.gap("written questions since {0}: the search returned no question".format(run.since))
        return
    matched = 0
    for key in sorted(set(fr) | set(nl)):
        f, n = fr.get(key) or {}, nl.get(key) or {}
        base = n or f
        title_nl, title_fr = n.get("title"), f.get("title")
        m = cs.classify_question(run.taxes, title_nl, title_fr)
        if not m:
            continue
        matched += 1
        answered = "yes" if any(ANSWERED.search(s) for s in f.get("status", []) + n.get("status", [])) else None
        run.question({"question_id": key, "kind": "written", "date": base.get("date"),
                      "title": title_nl or title_fr,
                      "text": title_fr if title_nl and title_fr else None,
                      "asker": base.get("asker"), "party": base.get("party"),
                      "addressee": n.get("addressee") or f.get("addressee"), "answered": answered,
                      "url": QRVA_PAGE.format("nl" if n else "fr", leg, base["dossier_id"])}, m)
    run.read("qrva:{0}:{1}".format(run.since, run.today), "questions", run.today, None,
             len(set(fr) | set(nl)), matched, 0)
    run.log("  [qrva] {0} written question(s) deposited since {1}, {2} on our ground".format(
        len(set(fr) | set(nl)), run.since, matched))


if __name__ == "__main__":
    sys.exit(cs.main(CC, {"speeches": speeches, "questions": questions}, doc=__doc__,
                     configure=configure))
