#!/usr/bin/env python3
"""Austria: what was said in the Nationalrat and the Bundesrat.

    python3 tools/at_chamber.py                      # the last three weeks
    python3 tools/at_chamber.py --since 2026-09-01 --budget-seconds 600
    python3 tools/at_chamber.py --dry-run
    python3 tools/at_chamber.py --reclassify

Parity layer 5 (docs/country-parity-handover.md), 10 October 2026. From the
Parliament's own site (www.parlament.gv.at, keyless, the host
tools/at_rollcalls.py reads); the rest is src/chamber_store.py.

QUESTIONS are not collected here: the Austrian edition already carries the
written questions (J) and answers (AB) from at_items (src/editions/at.py).

THE SOURCE, measured 10 October 2026. The full Stenographisches Protokoll of
a sitting is published months later (none since July 2025 had one), but each
sitting's history page (/gegenstand/<GP>/NRSITZ/<n>?json=TRUE, 75 KB) lists
every debate contribution ("Wortmeldungen in der Debatte": name, club,
Pro/Contra/tatsächliche Berichtigung/Regierungsbank) with a link to that
speech alone in the provisional protocol (/dokument/.../A_-_12_05_21_....html,
about 26 KB, "noch nicht autorisiert"). The sittings come from the protocol
list (/Filter/api/filter/data/211), Nationalrat and Bundesrat together. So a
sitting costs one page plus one request per speech: 100 to 200 for a full
Nationalrat day. The chair is not in the list.

BUDGET. Speeches are read newest sitting first and the run stops at its time
budget; a sitting left part-read is marked 'partial' and its remaining
speeches are read next run (each speech file read is remembered in
at_record_reads, feed 'speech-file', so nothing is fetched twice). The
first run, from 1 September 2026, takes two or three runs to drain.

THE TEXT. The file holds the speech with its opening label ("Abgeordneter
Herbert Kickl (FPÖ):"), the minutes it began and ended, the chair's
interventions and the House's interjections in brackets ("(Beifall bei der
FPÖ. - Ruf bei der ÖVP: Ja, ja!)"). The label and the times are cut; the
interjections are cut too, before matching, because they are other members'
words: a "Ruf: Abtreibung!" from the benches is not the speaker's ground.
"""

from __future__ import annotations

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import chamber_store as cs  # noqa: E402
from src.http import FetchError  # noqa: E402

CC = "at"
FEED = "at-chamber"
BASE = "https://www.parlament.gv.at"
PROTOCOLS = BASE + "/Filter/api/filter/data/211?js=eval&showAll=true"
CHAMBERS = {"NRSITZ": "Nationalrat", "BRSITZ": "Bundesrat"}
GP = "XXVIII"


def sittings(run):
    """[(chamber, path, date, title)] of plenary sittings after --since, newest first.
    --term (the history backfill, 23 October 2026: Chris, "backfill everyone
    back to 2010") names an earlier GP in roman numerals (XXIV ...)."""
    gp = (getattr(run, "term", None) or GP).upper()
    body = json.dumps({"GP_CODE": [gp]})
    reply = run.client.post_json(PROTOCOLS, body, FEED, "protokolle-" + gp)
    out = []
    for r in reply.get("rows") or []:
        kind, path, date = r[3], r[1], (r[9] or "")[:10]
        if kind in CHAMBERS and date > run.since and date <= (getattr(run, "until", None)
                                                               or "9999"):
            out.append((CHAMBERS[kind], path, date, r[5]))
    return sorted(out, key=lambda s: (s[2], s[1]), reverse=True)


TITLE = re.compile(r"^\d{1,2}:\d{2}:\d{2} - (?P<who>.+?) \((?P<party>[^)]*)\) - (?P<what>.+?)"
                   r"(?: \((?P<rn>RN/\d+)\))?$")
LINKED = re.compile(r">([^<]+)<")


# Before the provisional pages a speaker is listed as 'Rudolf Silvan (S)', a federal
# councillor as 'Marco Schreuder (G/W)' (the club's letter, then the Land's). Read as a
# name with no party, 3,200 speeches of ordinary members were stored as the
# government's (16 December 2026).
CODE = re.compile(r"\s*\((?P<club>[VSFGNBTPJA])(?:/(?P<land>St|[BKNOSTVW]))?\)\s*$")
CLUBS = {"V": "ÖVP", "S": "SPÖ", "F": "FPÖ", "G": "Grüne", "N": "NEOS", "B": "BZÖ", "T": "Team Stronach",
         "P": "Liste Pilz", "J": "JETZT", "A": None}                       # A: of no club
LANDS = {"B": "Bgld.", "K": "Ktn.", "N": "NÖ", "O": "OÖ", "S": "Sbg.", "St": "Stmk.", "T": "T", "V": "Vbg.",
         "W": "W"}
NO_CLUB = "ohne Klub"
# The office before the name, of those who are not members of the house.
OFFICES = (("Federal Government", re.compile(r"^(?:BK|VK|BM|StS)\s")),
           ("Governor", re.compile(r"^LH\s")),
           ("Ombudsman Board", re.compile(r"^VA\s")),
           ("Court of Audit", re.compile(r"^PRRH\s")),
           ("MEP", re.compile(r"^(?:MEP\s|Roberta Metsola\b)")))


def coded(who):
    """(name, party, role) of a speaker listed with a club's letter; None without one."""
    m = CODE.search(who or "")
    if not m:
        return None
    name, party = who[:m.start()], CLUBS[m.group("club")]
    role = next((role for role, office in OFFICES if office.match(name)), "member")
    if role == "Federal Government":
        return name, None, role                    # as a minister on the newer pages
    if party and m.group("land"):
        party += "/" + LANDS[m.group("land")]
    return name, party or (NO_CLUB if role == "member" else None), role


def relabel(conn):
    """Stored speeches whose speaker still carries the letter: name, party, role."""
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='at_speeches'").fetchone():
        return 0
    n = 0
    for sid, who, party, role in conn.execute(
            "SELECT speech_id, speaker, party, role FROM at_speeches WHERE speaker LIKE '%)'").fetchall():
        got = coded(who)
        if got and not party:
            n += conn.execute("UPDATE at_speeches SET speaker=?, party=?, role=? WHERE speech_id=?",
                              got + (sid,)).rowcount
    return n


def contributions(page):
    """[(debate_id, debate, speaker, party, kind, url)] from a history page."""
    content = (page.get("content") or [{}])[0]
    out = []
    for stage in content.get("stages") or []:
        table = (stage.get("reden") or {}).get("data") or {}
        for row in table.get("rows") or []:
            links = row[2] if len(row) > 2 and isinstance(row[2], list) else []
            if not links:
                continue
            link = links[0]
            m = TITLE.match(link.get("title") or "")
            name = LINKED.search(row[0] or "")
            who = m.group("who") if m else (name.group(1) if name else None)
            party = m.group("party") if m else None
            what = m.group("what") if m else stage.get("date")
            top = re.match(r"(TOP [\d\-, ]+\d)", what or "")
            out.append((top.group(1) if top else (what or stage.get("date")), what, who, party,
                        row[1], BASE + _keep_ru((link.get("url") or ""))))
    return out


# WHOLE PROTOCOLS (14 December 2026). Before the provisional per-speech pages (about
# 2019), a sitting's speech list links each speech into ONE protocol file by its anchor
# ('fnameorig_398620.html#RU_131132'). The anchor was cut, so the first speech of a
# sitting read the whole protocol as one "speech" and the rest were skipped as read:
# about 25 rows a year for 2008-2017. Each speech is now its own stretch of the
# protocol, from its RU_ anchor to the next.
RU_ANCHOR = re.compile(r'<a\s+name="(RU_\d+)"|<p\s+class="randnummer"\s+id="(\d+)"', re.I)
HIDDEN = re.compile(r"(?is)<span[^>]*display:\s*none[^>]*>.*?</span>")
# ru-2 (16 December 2026): the XXVIII protocols (from October 2024) link each
# speech by its margin number ('fnameorig_1721503.html#6', <p class="randnummer"
# id="6">); the anchor was cut, so 2025 kept one "speech" a sitting.
READER = "ru-2"


def _keep_ru(url):
    base, _, frag = url.partition("#")
    # A margin number names a speech only inside a whole protocol (fnameorig_);
    # a single speech's page ('A_-_15_18_26_01017672.html#90') is read whole.
    keep = frag.startswith("RU_") or (frag.isdigit() and "/fnameorig_" in base)
    return base + ("#" + frag if keep else "")


def protocol_parts(html):
    """{anchor: the protocol's html from that RU_ anchor to the next}."""
    marks = [(m.start(), m.group(1) or m.group(2)) for m in RU_ANCHOR.finditer(html or "")]
    return {name: html[pos:(marks[i + 1][0] if i + 1 < len(marks) else len(html))]
            for i, (pos, name) in enumerate(marks)}


# The page opens "Name (Club), 96. Sitzung, XXVIII. GP des NR, 19:13 RN/149
# 19.13 Abgeordnete Mag. Name (Club): ..."; the speech starts after that label.
LABEL = re.compile(r"RN/\d+\s+\d{1,2}\.\d{2}\s+[A-ZÄÖÜ][^:]{2,160}?:\s")
LABEL_LOOSE = re.compile(r"^.{0,200}?\d{1,2}\.\d{2}\s+(?:[A-ZÄÖÜ][^:]{2,160}?):\s", re.S)
# The page closes with the minute the speech ended, the chair calling the next
# speaker ("Präsidentin Doris Bures: Zu Wort gelangt ...") and the note that
# the text is not yet authorised. None of it is the speech.
UNAUTHORISED = re.compile(r"\s*Die angezeigte Rede ist noch nicht.*$", re.S)
END = re.compile(r"\s\d{1,2}\.\d{2}(?:\s+(?:(?:Vize)?[Pp]räsident(?:in)?|Präsident)\b.*)?\s*$", re.S)
INTERJECTION = re.compile(r"\(\s*(?:Beifall|Ruf|Rufe|Zwischenruf|Heiterkeit|Abg\.|Abgeordnete|"
                          r"Präsident|Bundesrät|Anhaltende|Lebhafte|Allgemeine|Weitere|Neuerliche)"
                          r"[^()]*(?:\([^()]*\)[^()]*)*\)")
MAIN = re.compile(r"(?is)<main\b.*?</main>")


def speech_text(html):
    """The speech alone, from one speech's page of the provisional protocol."""
    m = MAIN.search(html or "")
    text = cs.html_text(m.group(0) if m else html)
    # The old protocols hyphenate softly ('Abtrei&shy;bung'): joined, so a term is seen.
    one = " ".join(text.replace("\xad ", "").replace("\xad", "").split())
    lab = LABEL.search(one[:400]) or LABEL_LOOSE.search(one)
    if lab:
        one = one[lab.end():]
    one = END.sub("", UNAUTHORISED.sub("", one))
    return INTERJECTION.sub(" ", one).strip()


def labels(who, kind, party):
    """(name, party, role) to store for a listed speaker."""
    got = None if party else coded(who)
    if got and "regierungsbank" not in (kind or "").lower():
        return got
    return got[0] if got else who, party, role_of(kind, party)


def role_of(kind, party):
    """'Stellungnahme Regierungsbank' is a minister or state secretary speaking
    from the government bench; everyone else on the list is a member."""
    if "regierungsbank" in (kind or "").lower() or not party:
        return "Federal Government"
    return "member"


def speeches(run):
    try:
        listed = sittings(run)
    except FetchError as exc:
        run.gap("protocol list unreadable: {0}".format(str(exc)[:100]))
        return
    run.log("  [protokolle] {0} sitting(s) since {1}".format(len(listed), run.since))
    fetched = 0
    for chamber, path, date, title in listed:
        doc_id = path.strip("/").replace("gegenstand/", "")
        old, status = cs.read_state(run.conn, CC, doc_id)
        if status == "read" and (old == READER or not getattr(run, "until", None)):
            if not run.dry_run:
                cs.seen(run.conn, CC, doc_id, run.today)
                run.conn.commit()      # no write is held across the next request
            continue
        if run.out_of_time("speeches", fetched):
            return
        try:
            page = run.client.get_json(BASE + path + "?json=TRUE", FEED,
                                       "sitzung-" + doc_id.replace("/", "-"))
        except (FetchError, ValueError) as exc:
            run.gap("sitting {0} unreadable: {1}".format(doc_id, str(exc)[:100]))
            continue
        items = contributions(page)
        protocols = {}
        titles, matched, done, chars, pending = {}, 0, 0, 0, 0
        for i, (debate_id, debate, who, party, kind, url) in enumerate(items):
            file_id = url[len(BASE):]
            if cs.read_state(run.conn, CC, file_id)[1] == "read":
                done += 1
                continue
            if run.out_of_time("speeches", fetched):
                break
            whole, _, anchor = url.partition("#")
            try:
                if anchor:
                    if whole not in protocols:
                        protocols[whole] = protocol_parts(run.client.get_text(
                            whole, FEED, "protokoll-" + os.path.basename(whole)[:60]))
                    html = HIDDEN.sub(" ", protocols[whole].get(anchor, ""))
                else:
                    html = run.client.get_text(url, FEED, "rede-" + os.path.basename(file_id)[:60])
            except FetchError as exc:
                if cs.not_found(exc):
                    # Listed before it is published (the newest sitting, measured
                    # 10 October 2026): read when it appears, not a gap.
                    pending += 1
                    continue
                run.gap("speech {0} unreadable: {1}".format(file_id, str(exc)[:80]))
                continue
            fetched += 1
            done += 1
            text = speech_text(html)
            chars += len(text)
            if debate not in titles:
                titles[debate] = cs.classify_title(run.taxes, debate)
            m = cs.classify_speech(run.taxes, text, titles[debate])
            hit = 0
            if m:
                hit = matched = matched + 1
                name, club, role = labels(who, kind, party)
                run.speech({"speech_id": "{0}#{1}".format(doc_id, os.path.basename(file_id)),
                            "doc_id": doc_id, "date": date, "chamber": chamber,
                            "debate_id": cs.short_id(debate or debate_id), "debate": debate,
                            "speaker": name, "party": club, "role": role, "person_id": None,
                            "text": text, "url": url, "title_areas": titles[debate].areas}, m)
            if not run.dry_run:
                cs.mark_read(run.conn, CC, file_id, "speech-file", date, None, 1,
                             1 if hit else 0, len(text), run.today)
                run.conn.commit()      # a speech and its mark together, before the next request
        complete = done >= len(items)
        prior = run.conn.execute("SELECT matched FROM at_record_reads WHERE doc_id=?",
                                 (doc_id,)).fetchone()
        run.read(doc_id, "speeches", date, READER, len(items),
                 matched + (prior[0] or 0 if prior else 0), chars,
                 "read" if complete else "partial")
        run.log("  [sitzung] {0} {1} ({2}): {3} speech(es) listed, {4} on our ground{5}{6}".format(
            chamber, date, title, len(items), matched, "" if complete else
            "; part-read, the rest next run", "; {0} not yet published".format(pending)
            if pending else ""))
        if not complete and run.stopped:
            return


if __name__ == "__main__":
    sys.exit(cs.main(CC, {"speeches": speeches}, doc=__doc__))
