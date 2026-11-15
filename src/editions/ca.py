"""Canada (federal): a READER adapter over the ca_* tables, for the shared
country frameworks only (16 October 2026).

WHY A READER AND NOT AN EDITION. The Canada federal edition has rendered
its own document since 9 October 2026 (tools/ca_monitor.py, its own send
path and DM); nothing here changes it, and this module is NOT in
src/edition_review.OWN. The shared frameworks reach a country through its
adapter (src/country_edition.adapter): member profiles
(src/member_profiles.py), the public vote pages, tracker and bill timelines
(src/country_votes.py), the same-day vote briefs
(src/country_vote_brief.py) and the week-ahead table (src/agenda.py). This
adapter gives them Canada's items, from the store the Canada weekly
collects; ca_monitor.py reads the same rows its own way.

ITEMS: every recorded division on our ground, House of Commons
(tools/ca_rollcalls.py) and Senate (tools/ca_senate.py), with its tally,
the chamber's own word for the result, the split by caucus AT THE VOTE (the
House prints each member's caucus on the division itself; the Senate's vote
page each senator's affiliation), and the members who voted against their
caucus's majority; and the bills on our ground that were introduced, moved
a stage or had Royal Assent in the window. On our ground is the store's own
classification (the English taxonomy plus config/watchlist-ca.yaml, keyed
'<parl>-<sess>/<number>') or a watched bill key, never a keyword here.
Since 22 October 2026 (branch ca-debates-link) the items also carry the
DEBATES on our ground, kind "speech": one per floor debate and day, House
and Senate, and one per committee meeting, with who spoke and the link to
the official record (DEBATES below), so the staff site's issue pages, the
tracker and the debate packs see Canada's speeches as they see every other
edition's speeches.

A division's areas can be its bill's (a watched key, src/ca_store.
add_bill_key_areas): `own` says whether the division's subject alone
matched, re-read as tools/ca_monitor.own_areas does. Paired members place
nobody and are counted apart; independents and non-affiliated senators have
no caucus line to break and are never named against one.

THE WEEK AHEAD is src/agenda.py's shared table under cc='ca', filled by
tools/country_agenda.py ca from src/agendas/ca.py (House committee
meetings, the House's Projected Order of Business, the Senate's committee
schedule and Order Paper). tools/ca_monitor.py renders it in the countdown
layout (This week, Further afield); `week_ahead` here serves the frameworks.

READINGS (the vote pages): Canada's 5CA predates src/country5ca.py, so its
readings are config/ca_stance.yaml's own format, read with
src/readings5ca.py (the reader tools/ca_5ca.py and the US, Irish and
Australian briefs share). `READINGS` hands src/country_votes.py what
country5ca's Spec would: the store's divisions with tallies, the entries,
the position words, the labels. A reading is shown as confirmed only when
readings5ca.status says so; the file signs readings in its header (2, 8 and
10 October 2026, Christopher or on his delegation), not per entry, so the
page says that and gives no per-entry date.

Read-only on the store.
"""

from __future__ import annotations

import json
import os
import re

from src import agenda
from src import ca_store
from src.amendtext_ca import senate_journal_url
from src import country_edition as ce

CHAMBER = {"commons": "House of Commons", "senate": "Senate"}
POS_YES, POS_NO, POS_ABST = ("yea",), ("nay",), ("abstention",)
# Members with no caucus line to break, as the House and the Senate print them.
NO_LINE = ("Independent", "Non-affiliated", "Conservative Independent",
           "Independent Conservative")
FINAL = re.compile(r"\b(3rd|third) reading\b|concurrence in (the )?senate amendments|"
                   r"\bmessage from the (house of commons|senate)\b", re.I)
STANCE = os.path.join(ce.CONFIG, "ca_stance.yaml")


def bill_key(parliament, session, number):
    return "{0}-{1}/{2}".format(parliament, session, number) if number else None


def bill_url(parliament, session, number):
    return "https://www.parl.ca/legisinfo/en/bill/{0}-{1}/{2}".format(
        parliament, session, (number or "").lower())


def division_url(r):
    journal = senate_journal_url(dict(r)) if r["chamber"] == "senate" else None
    if journal:
        return journal
    if r["chamber"] == "senate":
        return "https://sencanada.ca/en/in-the-chamber/votes/details/{0}/{1}-{2}".format(
            r["number"], r["parliament"], r["session"])
    return "https://www.ourcommons.ca/Members/en/votes/{0}/{1}/{2}".format(
        r["parliament"], r["session"], r["number"])


def ordinal(n):
    n = int(n)
    suffix = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return "{0}{1}".format(n, suffix)


_OWN = {}


def own_areas(text):
    """The visible areas a division's own subject matches, with no bill key
    (tools/ca_monitor.own_areas, the same taxonomy and watchlist)."""
    if "tax" not in _OWN:
        from src import filter as filt
        _OWN["tax"] = filt.load_taxonomy(os.path.join(ce.CONFIG, "taxonomy.yaml"))
        _OWN["wl"] = filt.load_watchlist(os.path.join(ce.CONFIG, "watchlist-ca.yaml"))
    if text not in _OWN:
        from src import filter as filt
        res = filt.filter_item(_OWN["tax"], _OWN["wl"], text or "")
        _OWN[text] = [a for a in (res.issue_areas or []) if a not in ce.HIDDEN_AREAS]
    return _OWN[text]


POSITIONS_SQL = ("SELECT v.person_id, COALESCE(m.name, s.name, v.person_id) AS name, v.party, "
                 "v.position FROM ca_votes v LEFT JOIN ca_members m ON m.person_id = v.person_id "
                 "LEFT JOIN ca_senators s ON s.person_id = v.person_id WHERE v.division_key = ?")


def positions(conn, key):
    """[(name, caucus at the vote, position)] for one division, as stored; a
    senator's name as the Senate shows it ('Paula Simons', not the stored
    'Simons, Paula': src/member_profiles.senator_display, display only)."""
    from src.member_profiles import senator_display
    return [(senator_display(r[1]) if str(r[0]).startswith("senator-") else r[1], r[2], r[3])
            for r in ce.rows(conn, POSITIONS_SQL, (key,))]


def _votes(conn, since, until, wl):
    out = []
    for r in ce.rows(conn, "SELECT d.*, b.long_title, b.short_title FROM ca_divisions d "
                           "LEFT JOIN ca_bills b ON b.parliament = d.parliament AND "
                           "b.session = d.session AND b.number = d.bill_number WHERE "
                           + ce.window_sql("d.date"), (since, until)):
        bkey = bill_key(r["parliament"], r["session"], r["bill_number"])
        watched = bkey in wl if bkey else False
        if not ce.on_ground(r["areas"], watched):
            continue
        chamber = CHAMBER.get(r["chamber"], r["chamber"])
        abst = r["abstentions"] if "abstentions" in r.keys() else None
        lines = [ce.tally_line(r["yeas"], r["nays"], abst, r["result"],
                               "recorded division, {0}".format(chamber))]
        if r["paired"]:
            lines.append("Paired: {0} member(s), who place nobody.".format(r["paired"]))
        pairs = positions(conn, r["division_key"]) if r["positions_fetched"] else []
        reb = None
        if pairs:
            reb = ce.rebels(pairs, POS_YES, POS_NO, skip=NO_LINE)
            lines.append(ce.split_line(ce.group_counts([(g, p) for _, g, p in pairs],
                                                       POS_YES, POS_NO, POS_ABST),
                                       "By caucus at the vote"))
            lines.append(ce.members_line(len(pairs), reb,
                                         "Caucus or affiliation as the record names it at "
                                         "the vote."))
        else:
            lines.append("Member positions not read yet; the next Canada weekly run fetches "
                         "them.")
        if ca_store.from_openparliament(r):
            lines.append("Source: {0}.".format(ca_store.OPENPARLIAMENT_CREDIT))
        if r["chamber"] == "senate":
            take = "Senate standing vote, {0} Parliament, {1} session".format(
                ordinal(r["parliament"]), ordinal(r["session"]))
        else:
            take = "House of Commons recorded division No. {0}, {1} Parliament, {2} session".format(
                r["number"], ordinal(r["parliament"]), ordinal(r["session"]))
        if r["bill_number"]:
            take += ", on Bill {0}".format(r["bill_number"])
        own = bool(own_areas(r["subject"]))
        out.append(ce.vote("ca", r["division_key"], r["date"], r["subject"],
                           ce.areas_of(r["areas"]), r["tier"], watched, lines,
                           url=division_url(r), terms=r["matched_terms"], takeaway=take,
                           own=own, group=bkey, group_title=r["long_title"],
                           final=bool(FINAL.search(r["subject"] or "")),
                           watch_key=bkey if watched else None,
                           refs=[r["long_title"]] if r["long_title"] else None,
                           positions=pairs or None, rebels=reb))
    return out


def _bill_takeaway(r, kind):
    bits = ["{0} {1}".format(r["bill_type"] or "Bill", r["number"])]
    if r["sponsor"]:
        bits.append("sponsor {0}".format(ce.clean(r["sponsor"])))
    if kind == "law":
        bits.append("Royal Assent {0}".format(ce.long_date(ce.day(r["royal_assent_at"]))))
    elif kind == "moved" and r["last_stage"]:
        bits.append("{0} completed {1}".format(ce.clean(r["last_stage"]),
                                              ce.long_date(ce.day(r["last_stage_at"]))))
    return "; ".join(bits)


def _bills(conn, since, until, wl):
    out = []
    for r in ce.rows(conn, "SELECT * FROM ca_bills WHERE ({0}) OR ({1}) OR ({2})".format(
            ce.window_sql("introduced_at"), ce.window_sql("last_stage_at"),
            ce.window_sql("royal_assent_at")), (since, until) * 3):
        watched = r["bill_key"] in wl
        if not ce.on_ground(r["areas"], watched):
            continue
        if r["royal_assent_at"] and since < ce.day(r["royal_assent_at"]) <= until:
            kind, date = "law", r["royal_assent_at"]
        elif r["introduced_at"] and since < ce.day(r["introduced_at"]) <= until:
            kind, date = "new", r["introduced_at"]
        else:
            kind, date = "moved", r["last_stage_at"]
        out.append(ce.item("ca", kind, r["bill_key"], date,
                           r["short_title"] or r["long_title"], ce.areas_of(r["areas"]),
                           r["tier"], watched,
                           status="Royal Assent" if kind == "law" else r["status"],
                           url=bill_url(r["parliament"], r["session"], r["number"]),
                           terms=r["matched_terms"], takeaway=_bill_takeaway(r, kind),
                           lines=["Source: {0}.".format(ca_store.OPENPARLIAMENT_CREDIT)]
                           if ca_store.from_openparliament(r) else None))
    return out


def items(conn, since, until, wl):
    """Bills and divisions, and (22 October 2026, branch ca-debates-link) the
    debates on our ground: one item per floor debate and day, House and
    Senate, and one per committee meeting (DEBATES below)."""
    return (_bills(conn, since, until, wl) + _votes(conn, since, until, wl)
            + _debates(conn, since, until, wl) + _committee_debates(conn, since, until, wl))


# --- what the free session judge reads (22 October 2026, branch ca-judge-stance) ------
#
# The Canada federal edition (tools/ca_monitor.py) had its petitions and
# Supreme Court judgments judged (tools/ca_triage.py) and everything else
# unscored. judge_items() hands tools/edition_judge.py the rest of what the
# edition shows: the divisions and bills above, one item per DEBATE AND DAY
# (the edition's own line, debate_key), and each written question on our
# ground. They are scored in edition_scores on the Sunday judge's shared cap
# (jobs/editions-session-judge.sh), and ca_monitor shows the score and the
# why-line beside each. Gazette items, testimony and committee reports stay
# unscored: the edition shows them as matched.

def debate_key(r):
    """The edition's debate line, '<chamber>/<date>/<bill or subject>':
    tools/ca_monitor.debate_section groups on exactly this."""
    subject = " ".join((r["subject"] or "").split())[:80]
    return "{0}/{1}/{2}".format(r["chamber"] or "commons", r["date"], r["bill_number"] or subject)


# --- DEBATES: what the staff site's issue pages show (22 October 2026, branch ca-debates-link)
#
# Christopher, 22 October 2026, "build the Canadian debates link": the
# Canadian issue pages said "Debates 0" over a store holding some 25,000
# speeches on our ground, because this adapter gave the shared frameworks
# bills and divisions only. Every other edition with a speech collector
# reaches its issue pages through its items (src/chamber_store.
# edition_items: one item per debate, kind "speech"); Canada's now do too:
#
#   * FLOOR: one item per debate and day, House of Commons (tools/
#     ca_hansard.py) and Senate (tools/ca_senate_debates.py), keyed on
#     debate_key, so the session judge's scores apply and a debate it
#     scored 0 is held back on the site as in the edition.
#   * COMMITTEES: one item per meeting, House (and joint) and Senate
#     committees (tools/ca_committees.py, tools/ca_senate_committees.py):
#     the members' interventions on our ground (ca_speeches, forum
#     'committee') and the witnesses who testified on our ground
#     (ca_testimony, named with the organisation as printed; a witness is
#     never a member and never in a member's record). Not judged: the
#     edition shows committee evidence as matched.
#
# On our ground is the store's own classification (each speech's areas),
# never a keyword here. Each item carries, besides the shared shape, its
# `chamber` in words and `speakers`: one dict per member who spoke, in
# order, with the name the roster holds (the House's member list, the
# Senate's), the party the record printed with the speech (nothing for a
# senator, whose label prints none) and the store key (person_id), so a
# page can link the member's profile; a speaker the collector could not
# resolve is named as printed, with no key. The link is the official
# record: the House's Hansard for the sitting (www.ourcommons.ca, which
# refuses our address since 21 October 2026 but serves everyone else), the
# Senate's Debates page for the sitting as its index gave it, a committee
# meeting's evidence page.

DEBATE_SPEAKERS = True          # the items name who spoke: src/member_cards.spoke reads them
HANSARD = "https://www.ourcommons.ca/DocumentViewer/en/{0}-{1}/house/sitting-{2}/hansard"
SENATE_DEBATES = "https://sencanada.ca/en/in-the-chamber/debates/"
MAX_WITNESSES = 12


def hansard_url(sitting_key):
    """The House sitting's Hansard ('45-1-126'), as tools/ca_monitor.hansard_url."""
    try:
        parl, sess, number = str(sitting_key).split("-")
    except ValueError:
        return None
    return HANSARD.format(parl, sess, number)


def roster_names(conn):
    """{person_id: (name to show, the roster's own name)}: the House's member
    list and the Senate's ('Martin, Yonah' shown 'Yonah Martin'; the roster's
    form is what a profile's file name is made from)."""
    out = {}
    for r in ce.rows(conn, "SELECT person_id, name FROM ca_members"):
        if r["name"]:
            out[str(r["person_id"])] = (ce.clean(r["name"]), r["name"])
    for r in ce.rows(conn, "SELECT person_id, name FROM ca_senators"):
        if r["name"]:
            last, _, first = r["name"].partition(",")
            shown = "{0} {1}".format(first.strip(), last.strip()) if first.strip() else last.strip()
            out[str(r["person_id"])] = (ce.clean(shown), r["name"])
    return out


def speakers_of(group, names):
    """[{name, party, key, roster, speeches, areas}] for a debate's speeches,
    each member once, with how many of the debate's speeches on our ground
    were theirs and the areas those speeches matched."""
    out, seen = [], {}
    for s in group:
        pid = str(s["person_id"]) if s["person_id"] else None
        printed = ce.clean((s["speaker"] or "").split(" (")[0]) or "an unnamed speaker"
        ident = pid or "label:" + printed.lower()
        if ident not in seen:
            shown, roster = names.get(pid, (None, None)) if pid else (None, None)
            seen[ident] = {"name": shown or printed, "party": ce.clean(s["party"]) or None,
                           "key": pid if shown else None, "roster": roster, "speeches": 0, "areas": []}
            out.append(seen[ident])
        sp = seen[ident]
        sp["speeches"] += 1
        sp["areas"] = sorted(set(sp["areas"]) | set(ce.areas_of(s["areas"])))
    return out


def _speech_line(chamber, group, speakers):
    names = [sp["name"] for sp in speakers]
    return "{0}: {1} speech(es) by {2}.".format(
        chamber, len(group), ", ".join(names[:6]) +
        (" and {0} more".format(len(names) - 6) if len(names) > 6 else ""))


def _debates(conn, since, until, wl):
    """The floor: one item per debate and day, House and Senate."""
    groups, order = {}, []
    for r in ce.rows(conn, "SELECT * FROM ca_speeches WHERE COALESCE(forum, 'floor') = 'floor' "
                           "AND " + ce.window_sql("date") + " ORDER BY date, time", (since, until)):
        if not ce.areas_of(r["areas"]):
            continue
        k = debate_key(r)
        if k not in groups:
            groups[k] = []
            order.append(k)
        groups[k].append(r)
    if not order:
        return []
    names = roster_names(conn)
    senate = {r["sitting_key"]: r["url"] for r in ce.rows(conn, "SELECT sitting_key, url FROM "
                                                                "ca_senate_sittings")}
    out = []
    for k in order:
        g = groups[k]
        r = g[0]
        in_senate = (r["chamber"] or "commons") == "senate"
        chamber = "Senate" if in_senate else "House of Commons"
        title = " ".join((r["subject"] or "").split()) or "(untitled debate)"
        if r["bill_number"]:
            title = "{0} (Bill {1})".format(title, r["bill_number"])
        terms = []
        for s in g:
            for t in ce.terms_of(s["matched_terms"]):
                if t not in terms:
                    terms.append(t)
        excerpts = [ce.clip(ce.clean(s["excerpt"]), 240) for s in g if s["excerpt"]][:3]
        speakers = speakers_of(g, names)
        url = (senate.get(r["sitting_key"]) or SENATE_DEBATES) if in_senate else hansard_url(r["sitting_key"])
        lines = [_speech_line(chamber, g, speakers)]
        if any(ca_store.from_openparliament(s) for s in g):
            lines.append("Source: {0}.".format(ca_store.OPENPARLIAMENT_CREDIT))
        it = ce.item("ca", "speech", k, r["date"], title,
                     # A speech row carries no tier: 2, so the judge reads it in the
                     # general band, after watched and tier-1 items.
                     sorted({a for s in g for a in ce.areas_of(s["areas"])}), 2, False,
                     url=url, lines=lines,
                     terms=terms, body=" / ".join(excerpts),
                     takeaway="Debate in the {0} on {1}".format(chamber, r["date"]))
        it.update(chamber=chamber, speakers=speakers, record="Senate Debates" if in_senate else "Hansard")
        out.append(it)
    return out


def _committee_debates(conn, since, until, wl):
    """Committees: one item per meeting with a member's intervention or a
    witness's testimony on our ground (never judged; see DEBATES)."""
    speeches, testimony, order = {}, {}, []
    for r in ce.rows(conn, "SELECT * FROM ca_speeches WHERE forum = 'committee' AND "
                           + ce.window_sql("date") + " ORDER BY date, time", (since, until)):
        if ce.areas_of(r["areas"]):
            if r["sitting_key"] not in speeches and r["sitting_key"] not in testimony:
                order.append(r["sitting_key"])
            speeches.setdefault(r["sitting_key"], []).append(r)
    for r in ce.rows(conn, "SELECT * FROM ca_testimony WHERE " + ce.window_sql("date")
                     + " ORDER BY date, time", (since, until)):
        if ce.areas_of(r["areas"]):
            if r["meeting_key"] not in speeches and r["meeting_key"] not in testimony:
                order.append(r["meeting_key"])
            testimony.setdefault(r["meeting_key"], []).append(r)
    if not order:
        return []
    names = roster_names(conn)
    meetings = {}
    for r in ce.rows(conn, "SELECT meeting_key, committee, chamber, number, date, studies, evidence_url "
                           "FROM ca_committee_meetings"):
        meetings[r["meeting_key"]] = r
    out = []
    for key in order:
        g, t = speeches.get(key, []), testimony.get(key, [])
        first = (g or t)[0]
        m = meetings.get(key)
        acr = (m["committee"] if m else None) or first["committee"] or key.split("-")[-2]
        in_senate = ((m["chamber"] if m else None) or first["chamber"]) == "senate"
        chamber = "{0} committee {1}".format("Senate" if in_senate else "House of Commons", acr)
        try:
            studies = [ce.clean(x) for x in json.loads(m["studies"] or "[]")] if m else []
        except (TypeError, ValueError):
            studies = []
        title = "; ".join(x for x in studies if x) or ce.clean(first["subject"]) or "(study not named)"
        number = (m["number"] if m else None) or key.split("-")[-1]
        date = first["date"]
        speakers = speakers_of(g, names)
        lines = [_speech_line(chamber, g, speakers)] if g else []
        witnesses = []
        for w in t:
            who = ce.clean(w["witness"]) or "a witness"
            org = ce.clean(w["organisation"])
            label = "{0} ({1})".format(who, org) if org else who
            if label not in witnesses:
                witnesses.append(label)
        if witnesses:
            lines.append("Witnesses on our ground: {0}{1}.".format(
                "; ".join(witnesses[:MAX_WITNESSES]),
                " and {0} more".format(len(witnesses) - MAX_WITNESSES) if len(witnesses) > MAX_WITNESSES else ""))
        terms = []
        for s in g + t:
            for term in ce.terms_of(s["matched_terms"]):
                if term not in terms:
                    terms.append(term)
        excerpts = [ce.clip(ce.clean(s["excerpt"]), 240) for s in g + t if s["excerpt"]][:3]
        it = ce.item("ca", "speech", "committee/" + key, date, ce.clip(title, 300),
                     sorted({a for s in g + t for a in ce.areas_of(s["areas"])}), 2, False,
                     url=(m["evidence_url"] if m else None) or None, lines=lines, terms=terms,
                     body=" / ".join(excerpts),
                     takeaway="Meeting {0} of the {1} on {2}".format(number, chamber, date))
        it.update(chamber=chamber, speakers=speakers, witnesses=witnesses, record="Evidence")
        out.append(it)
    return out


def _questions(conn, since, until, wl):
    out = []
    for r in ce.rows(conn, "SELECT * FROM ca_questions WHERE " + ce.window_sql("date"),
                     (since, until)):
        if not ce.areas_of(r["areas"]):
            continue
        out.append(ce.item("ca", "question", r["question_id"], r["date"], r["title"],
                           ce.areas_of(r["areas"]), r["tier"], False, url=r["url"],
                           terms=r["matched_terms"], body=ce.clip(ce.clean(r["text"]), 600),
                           takeaway="Written question asked by {0}".format(
                               ce.clean(r["asker"]) or "a member"),
                           lines=["Source: {0}.".format(ca_store.OPENPARLIAMENT_CREDIT)]
                           if ca_store.from_openparliament(r) else None))
    return out


def judge_items(conn, since, until, wl):
    """Everything the federal edition shows that the session judge scores in
    edition_scores (above): divisions, bills, floor debates and written
    questions. Committee meetings, in items() since 22 October 2026, are not
    judged (DEBATES)."""
    return _bills(conn, since, until, wl) + _votes(conn, since, until, wl) + \
        _debates(conn, since, until, wl) + _questions(conn, since, until, wl)


# --- the vote pages' readings (src/country_votes.py) -------------------------------

DIVISIONS_SQL = (
    "SELECT d.division_key AS key, d.chamber, d.date, d.subject AS question, "
    "b.long_title AS subject, d.areas, d.tier, d.yeas AS yes, d.nays AS no, "
    "d.abstentions AS abstain, d.paired, d.result, d.bill_number, "
    "CASE WHEN d.bill_number IS NOT NULL THEN d.parliament || '-' || d.session || '/' || "
    "d.bill_number END AS bill_key FROM ca_divisions d LEFT JOIN ca_bills b ON "
    "b.parliament = d.parliament AND b.session = d.session AND b.number = d.bill_number")


def store_divisions(conn):
    """Every division of the store as dicts, oldest first (country5ca.divisions' shape)."""
    rows_ = [dict(r) for r in ce.rows(conn, DIVISIONS_SQL)]
    rows_.sort(key=lambda r: (str(r.get("date") or ""), str(r["key"])))
    for r in rows_:
        r["date"] = str(r.get("date") or "")[:10]
    return rows_


def stance_entries(config_dir=None):
    """{division key: entry} from config/ca_stance.yaml, drafts included."""
    from src import readings5ca as r5
    path = os.path.join(config_dir, "ca_stance.yaml") if config_dir else STANCE
    return r5.load_stance(path, "divisions") if os.path.exists(path) else {}


def stance_status(entry):
    from src import readings5ca as r5
    return r5.status(entry)


SIGNED_BY = ("Christopher Joyce, in person or on his delegation, as config/ca_stance.yaml "
             "records (2, 8 and 10 October 2026)")


def signed(entry):
    """(by, on) for a confirmed reading: the entry's own stamp where it has
    one, else the file's header (it signs in batches, not per entry)."""
    return (ce.clean(entry.get("confirmed_by")) or SIGNED_BY,
            str(entry["confirmed_on"]) if entry.get("confirmed_on") else None)


def side(word):
    w = (word or "").strip().lower()
    return {"yea": "yea", "nay": "nay", "abstention": "abstain"}.get(w)


READINGS = {
    "divisions": store_divisions,
    "entries": stance_entries,
    "status": stance_status,
    "signed": signed,
    "side": side,
    "labels": ("Yea", "Nay"),
    "chambers": dict(CHAMBER),
    "note": ("House of Commons recorded divisions record every member's position with the "
             "caucus printed on the recorded division; Senate standing votes every senator's, "
             "with the affiliation the Senate's vote page names. Paired members place nobody. "
             "Positions are fetched for recorded divisions on our ground."),
    "signing": ("config/ca_stance.yaml, applied by tools/ca_5ca.py; a reading is signed by "
                "deleting its draft line, as the file's header records"),
}


def comment_rows(conn, today, until, wl):
    """The countdown's GOVT rows (src/country_countdown.forward_items'
    timeline_extra hook, 19 October 2026): proposed regulations and notices
    in the Canada Gazette, Part I, on our ground whose comment period closes
    today to `until` (ca_gazette_items.comment_until, tools/ca_gazette.py)."""
    from src import country_countdown as ccd
    out = []
    for r in ce.rows(conn, "SELECT * FROM ca_gazette_items WHERE comment_until >= ? AND "
                           "comment_until <= ? ORDER BY comment_until", (today, until)):
        areas = ce.areas_of(r["areas"])
        if not areas:
            continue
        it = ce.item("ca", "agenda", "gazette:" + str(r["item_key"]), r["comment_until"][:10],
                     r["title"], areas, r["tier"], False, url=r["url"] or None,
                     terms=r["matched_terms"], body=r["excerpt"] or "")
        it.update(where=ccd.govt_tag(r["department"]), detail="comment period closes (Canada Gazette)",
                  deadline=True, keys=[], extra=ce.clean(r["department"]) or None)
        out.append(it)
    return out


COUNTRY = ce.Country(
    cc="ca", name="Canada", chamber="House of Commons and Senate", language="English",
    taxonomies=(("taxonomy.yaml", None),),
    items=items, flag=":flag-ca:", judge_items=judge_items,
    week_ahead=agenda.week_ahead_fn("ca"), ahead_note=agenda.ahead_note_fn("ca"),
    members_note=("The House records every member's position with the caucus at the vote; "
                  "the Senate every senator's, with the affiliation at the vote"),
    coverage=("A reader for the shared frameworks (profiles, vote pages, vote briefs, the week "
              "ahead): the Canada federal edition itself is tools/ca_monitor.py.",),
    timeline_extra=comment_rows,
)
