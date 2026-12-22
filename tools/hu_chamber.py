#!/usr/bin/env python3
"""Hungary: what was said in the Országgyűlés, from its W-API (felszólalások).

    python3 tools/hu_chamber.py                      # the last three weeks
    python3 tools/hu_chamber.py --since 2026-09-01 --budget-seconds 600
    python3 tools/hu_chamber.py --dry-run
    python3 tools/hu_chamber.py --reclassify

Parity package 11 (21 October 2026, branch speeches-questions), on the shared
chamber layer (src/chamber_store.py). The source is the Office of the National
Assembly's W-API (src/hu_wapi.py, keyed: HU_WAPI_TOKEN, never printed; the
grant is in src/robots_guard.DOCUMENTED_APIS), the same client
tools/hu_rollcalls.py reads the votes with. Hungary's questions stay in the
edition's own items (src/editions/hu.py); only speeches are read here.

THE SERVICES (the parameter names are the manual's, as the MIT-licensed
karzat project transcribes them in its client, github.com/abognar-git/karzat
karzat/api.py; the manual itself is handed to each registrant and not
redistributed):

    ulesnap      p_ckl=43                 the term's sitting days, each with its
                                          number (ulnap) and date
    felszolalasok p_ckl=43, p_nap=<ulnap> one sitting day's speech list: per
                                          agenda item (<esemeny>, its title as
                                          text) each speech's sequence number
                                          (sorszam), the speaker as printed
                                          ("Dr. X Y (Fidesz)"), its kind
                                          (felsztip: "felszólalás", "kétperces
                                          felszólalás", "napirend előtti
                                          felszólalás", ...) and the speaker's
                                          government or committee role (kormbiz)
    felszolalas  p_ckl, p_uln, p_felsz    one speech with its text
                                          (<felsz_szovege>, HTML paragraphs as
                                          elements) and the speaker's member id
                                          in the link (href ...{"id":"a011"})

WHICH SPEECHES. Only the substantive kinds (SUBSTANTIVE_KINDS, karzat's list
of the kinds the record itself counts as a member's speech: speeches,
two-minute speeches, lead speakers', before and after the agenda,
questions and their answers, rapporteurs'); the chair's procedural lines
("ülésvezetés"), announcements and a speech printed again under a later item
of the same day are not read. A speech is classified on its own words,
passage by passage (the long-transcript guard), with the agenda item's title
as context for the tier-2 rule.

BUDGET. A sitting day has dozens to a few hundred speeches and each text is
one request at one a second, so the day drains as Poland's does
(tools/pl_chamber.py): days newest first, speeches in order, each one read
remembered in hu_record_reads (feed 'speech-file') so nothing is asked twice;
a day left part-read is 'partial' and finished next run.

NO TOKEN, OR THE CAPTCHA: one gap and nothing more is asked this run (the
token lives on the Mac Mini only; GitHub's runners are not covered by the
Office's IP exception, and the step is skipped on GitHub anyway).
"""

from __future__ import annotations

import json
import os
import re
import sys
from urllib.parse import unquote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import chamber_store as cs, hu_wapi  # noqa: E402

CC = "hu"
SUBSTANTIVE_KINDS = {
    "felszólalás", "kétperces felszólalás", "vezérszónoki felszólalás",
    "napirend előtti felszólalás", "napirend előttihez hozzászólás",
    "napirend utáni felszólalás", "napirend utánihoz hozzászólás",
    "elhangzik az interpelláció/kérdés/azonnali kérdés", "kérdés megválaszolva",
    "interpelláció szóban megválaszolva", "azonnali kérdésre adott képviselői viszonválasz",
    "azonnali kérdésre adott miniszteri viszonválasz", "képviselő elfogadta a választ",
    "képviselő elutasította a választ", "előadói válasz", "előterjesztő nyitóbeszéde",
    "ismerteti a bizottság véleményét", "bizottság kisebbségi véleményének ismertetése",
    "expozé",
}
PUBLIC = "https://www.parlament.hu/web/guest/orszaggyulesi-naplo"


def _t(text):
    return " ".join((text or "").replace("\xa0", " ").split())


SETTLED_DAYS = 90      # a speech still without text this long after its day never gets one


def _settled(date, today):
    import datetime
    try:
        return (datetime.date.fromisoformat(today[:10]) -
                datetime.date.fromisoformat((date or "")[:10])).days > SETTLED_DAYS
    except ValueError:
        return False


def split_label(label):
    """'Dr. Árvay Nikolett (TISZA)' -> ('Dr. Árvay Nikolett', 'TISZA')."""
    m = re.match(r"^(.*?)\s*\(([^()]+)\)\s*$", _t(label))
    return (m.group(1), m.group(2)) if m else (_t(label) or None, None)


def parse_day(root):
    """felszolalasok -> (date, [{seq, item, label, kind, role}]), in order; a
    speech printed again under a later item of the same day is dropped."""
    date = hu_wapi.iso(root.get("datum") or "")
    out, seen = [], set()
    for ev in root.iter("esemeny"):
        item = _t(ev.text) or None
        for f in ev.findall("felszolalas"):
            seq = _t(f.findtext("sorszam"))
            label = _t(f.findtext("felszolalo"))
            if not seq.isdigit() or (seq, label) in seen:
                continue
            seen.add((seq, label))
            out.append({"seq": int(seq), "item": item, "label": label,
                        "kind": _t(f.findtext("felsztip")) or None,
                        "role": _t(f.findtext("kormbiz")) or None,
                        "start": hu_wapi.iso(f.findtext("felszkezdete") or "")})
    return date, out


def parse_speech(root):
    """felszolalas -> {'text', 'member_id', 'name', 'position'}."""
    if root.tag != "felszolalas":
        found = root.find(".//felszolalas")
        root = found if found is not None else root
    sp = root.find("felszolalo")
    member = None
    if sp is not None and sp.get("href"):
        m = re.search(r'"id"\s*:\s*"([^"]+)"', unquote(sp.get("href")))
        member = m.group(1) if m else None
    body = root.find("felsz_szovege")
    paras = []
    if body is not None:
        for p in body.iter():
            if p.tag.lower() == "p":
                t = _t("".join(p.itertext()))
                if t:
                    paras.append(t)
        if not paras:
            t = _t("".join(body.itertext()))
            if t:
                paras.append(t)
    return {"text": "\n".join(paras), "member_id": member,
            "name": _t(sp.text) if sp is not None else None,
            "position": _t(root.findtext("beosztas")) or None}


def substantive(kind):
    return (kind or "").casefold() in SUBSTANTIVE_KINDS


def speeches(run):
    api = hu_wapi.Wapi(run.client, log=run.log)
    if not api.token:
        run.gap("no W-API token ({0} is not set): the public pages are read instead".format(
            hu_wapi.TOKEN_ENV))
        return felicitas_speeches(run)

    def ask(service, **params):
        try:
            return api.get(service, **params)
        except hu_wapi.Blocked as exc:
            run.gap("W-API blocked: {0}; nothing more asked this run".format(exc))
            raise
        except hu_wapi.WapiError as exc:
            run.gap("W-API {0} failed: {1}".format(service, exc))
            return None

    # An earlier term (--term, the history backfill, 23 October 2026: Chris,
    # "backfill everyone back to 2010"); the current otherwise.
    term = str(getattr(run, "term", None) or hu_wapi.TERM)
    try:
        root = ask("ulesnap", p_ckl=term)
    except hu_wapi.Blocked as exc:
        if "CAPTCHA" in str(exc):
            # The public pages are on the same host: they are not asked after
            # a CAPTCHA (13 December 2026).
            run.log("  " + cs.SOURCE_DOWN + " www.parlament.hu shows a CAPTCHA")
            return None
        return felicitas_speeches(run)
    if root is None:
        # The W-API refused (HTTP 401 since 4 November 2026): the same
        # speeches from the site's public pages.
        return felicitas_speeches(run)
    days = sorted(((s["date"], s["day_no"]) for s in hu_wapi.parse_sittings(root)
                   if s["day_no"] and run.since <= s["date"] <= (getattr(run, "until", None) or run.today)), reverse=True)
    run.log("  [ülésnapok] {0} sitting day(s) since {1}".format(len(days), run.since))
    fetched = 0
    for date, day_no in days:
        doc_id = "{0}/{1}".format(term, day_no)
        if cs.read_state(run.conn, CC, doc_id)[1] == "read":
            if not run.dry_run:
                cs.seen(run.conn, CC, doc_id, run.today)
            continue
        if run.out_of_time("felszólalások", fetched):
            return
        try:
            listed = ask("felszolalasok", p_ckl=term, p_nap=day_no)
        except hu_wapi.Blocked:
            return
        if listed is None:
            continue
        day_date, rows = parse_day(listed)
        date = day_date or date
        wanted = [r for r in rows if substantive(r["kind"])]
        if not wanted:
            run.log("  [ülésnap] {0} ({1}): no speech listed yet".format(doc_id, date))
            continue
        titles, matched, done, chars, no_text = {}, 0, 0, 0, 0
        for r in wanted:
            file_id = "{0}#{1}".format(doc_id, r["seq"])
            if cs.read_state(run.conn, CC, file_id)[1] == "read":
                done += 1
                continue
            if run.out_of_time("felszólalások", fetched):
                break
            try:
                one = ask("felszolalas", p_ckl=term, p_uln=day_no, p_felsz=r["seq"])
            except hu_wapi.Blocked:
                return
            if one is None:
                continue
            fetched += 1
            done += 1
            got = parse_speech(one)
            if not got["text"]:
                if _settled(date, run.today):
                    # Months old and still no text (term 39's days 109-118, Sep-Oct
                    # 2011: neither the W-API nor felicitas holds one; 22 December
                    # 2026): read as empty, so later runs stop asking 1,300 times.
                    no_text += 1
                    if not run.dry_run:
                        cs.mark_read(run.conn, CC, file_id, "speech-file", date, None, 1, 0, 0,
                                     run.today)
                    continue
                # Listed, not transcribed yet: asked again next run.
                done -= 1
                continue
            chars += len(got["text"])
            debate = r["item"] or "(agenda item not printed)"
            if debate not in titles:
                titles[debate] = cs.classify_title(run.taxes, debate)
            m = cs.classify_speech(run.taxes, got["text"], titles[debate])
            hit = 0
            if m:
                hit = 1
                matched += 1
                name, group = split_label(r["label"])
                run.speech({"speech_id": file_id, "doc_id": doc_id, "date": date,
                            "chamber": None, "debate_id": cs.short_id(doc_id, debate),
                            "debate": debate, "speaker": got["name"] or name, "party": group,
                            "role": r["role"] or got["position"] or "member",
                            "person_id": got["member_id"], "text": got["text"],
                            "url": hu_wapi.public_url("felszolalas", p_ckl=term,
                                                      p_uln=day_no, p_felsz=r["seq"]),
                            "title_areas": titles[debate].areas}, m)
            if not run.dry_run:
                cs.mark_read(run.conn, CC, file_id, "speech-file", date, None, 1, hit,
                             len(got["text"]), run.today)
        complete = done >= len(wanted)
        prior = run.conn.execute("SELECT matched FROM hu_record_reads WHERE doc_id=?",
                                 (doc_id,)).fetchone()
        run.read(doc_id, "speeches", date, None, len(wanted),
                 matched + ((prior[0] or 0) if prior else 0), chars,
                 "read" if complete else "partial")
        if no_text:
            run.gap("{0} ({1}): {2} speech(es) listed with no text in the W-API (felicitas has none "
                    "either); read as empty".format(doc_id, date, no_text))
        run.log("  [ülésnap] {0} ({1}): {2} speech(es), {3} read this run, {4} on our ground{5}"
                .format(doc_id, date, len(wanted), done, matched,
                        "" if complete else "; part-read, the rest next run"))
        if not complete and run.stopped:
            return


def store_sittings(run, rows):
    """The sitting days the speech list names, into hu_sittings: a day the
    W-API stored is left as it is."""
    from src import hu_store
    hu_store.ensure_schema(run.conn)
    days = {}
    for r in rows:
        if r["date"] and r["day_no"]:
            days[r["date"]] = r["day_no"]
    for date, day_no in days.items():
        run.conn.execute(
            "INSERT INTO hu_sittings (date, day_no, source, first_seen, last_seen) VALUES "
            "(?,?,?,?,?) ON CONFLICT(date) DO UPDATE SET last_seen=excluded.last_seen "
            "WHERE hu_sittings.source = excluded.source",
            (date, day_no, FELICITAS, run.today, run.today))
    return len(days)


FELICITAS = "felicitas"


def felicitas_speeches(run):
    """What was said, from the JSON service behind the site's pages
    (src/hu_felicitas.py; 15 November 2026), while the W-API refuses us.

    One list of every speech in the window (a few requests a week), then each
    substantive speech's text (one request each, 2 s apart), drained a sitting
    day at a time under the same ids as the W-API's ('43/39' a day, '43/39#37'
    a speech), so nothing is read twice when the W-API answers again. The
    days the list names go into hu_sittings."""
    from src import hu_felicitas
    from src.http import FetchError
    term = int(getattr(run, "term", None) or hu_felicitas.TERM)
    site = hu_felicitas.FelicitasRecord(run.client)
    until = getattr(run, "until", None) or run.today
    try:
        listed = site.speeches(run.since, until, term=term)
    except (FetchError, ValueError, OSError) as exc:
        run.gap("felicitas speech list {0} to {1} failed: {2}".format(run.since, until, exc))
        if site.challenged:
            run.log("  " + cs.SOURCE_DOWN + " www.parlament.hu shows a CAPTCHA")
        return
    rows = [r for r in (hu_felicitas.parse_speech_row(d) for d in listed) if r]
    if not run.dry_run:
        n = store_sittings(run, rows)
        run.conn.commit()
        run.log("  [felicitas] {0} speech(es) listed on {1} sitting day(s) since {2}".format(
            len(rows), n, run.since))
    by_day = {}
    for r in rows:
        by_day.setdefault((r["date"], r["day_no"]), []).append(r)
    fetched = 0
    for (date, day_no), day in sorted(by_day.items(), reverse=True):
        doc_id = "{0}/{1}".format(term, day_no)
        if cs.read_state(run.conn, CC, doc_id)[1] == "read":
            if not run.dry_run:
                cs.seen(run.conn, CC, doc_id, run.today)
            continue
        if run.out_of_time("felszólalások", fetched):
            return
        seen, wanted = set(), []
        for r in sorted(day, key=lambda r: r["seq"]):
            if r["seq"] in seen or not any(substantive(k) for k in r["kinds"]):
                continue
            seen.add(r["seq"])
            wanted.append(r)
        if not wanted:
            run.log("  [ülésnap] {0} ({1}): no speech listed yet".format(doc_id, date))
            continue
        matched, done, chars = 0, 0, 0
        titles = {}
        for r in wanted:
            file_id = "{0}#{1}".format(doc_id, r["seq"])
            if cs.read_state(run.conn, CC, file_id)[1] == "read":
                done += 1
                continue
            if not r["has_text"] or not r["felicitas_id"]:
                continue
            if run.out_of_time("felszólalások", fetched):
                break
            try:
                got = site.speech(r["felicitas_id"])
            except (FetchError, ValueError, OSError) as exc:
                run.gap("felicitas speech {0} failed: {1}".format(file_id, exc))
                if site.challenged:
                    return
                continue
            fetched += 1
            if not got or not got["text"]:
                continue        # listed, not transcribed yet: asked again next run
            done += 1
            chars += len(got["text"])
            debate = "; ".join(r["items"]) or "(agenda item not printed)"
            if debate not in titles:
                titles[debate] = cs.classify_title(run.taxes, debate)
            m = cs.classify_speech(run.taxes, got["text"], titles[debate])
            hit = 0
            if m:
                hit = 1
                matched += 1
                run.speech({"speech_id": file_id, "doc_id": doc_id, "date": date,
                            "chamber": None, "debate_id": cs.short_id(doc_id, debate),
                            "debate": debate, "speaker": got["name"] or r["name"],
                            "party": got["party"],
                            "role": got["position"] or "member",
                            "person_id": got["member_id"] or r["member_id"], "text": got["text"],
                            "url": hu_wapi.public_url("felszolalas", p_ckl=term, p_uln=day_no,
                                                      p_felsz=r["seq"]),
                            "title_areas": titles[debate].areas}, m)
            if not run.dry_run:
                cs.mark_read(run.conn, CC, file_id, "speech-file", date, None, 1, hit,
                             len(got["text"]), run.today)
        complete = done >= len(wanted)
        prior = run.conn.execute("SELECT matched FROM hu_record_reads WHERE doc_id=?",
                                 (doc_id,)).fetchone()
        run.read(doc_id, "speeches", date, None, len(wanted),
                 matched + ((prior[0] or 0) if prior else 0), chars,
                 "read" if complete else "partial")
        run.log("  [ülésnap] {0} ({1}): {2} speech(es), {3} read, {4} on our ground (public "
                "pages){5}".format(doc_id, date, len(wanted), done, matched,
                                   "" if complete else "; part-read, the rest next run"))
        if not complete and run.stopped:
            return


if __name__ == "__main__":
    sys.exit(cs.main(CC, {"speeches": speeches}, doc=__doc__))
