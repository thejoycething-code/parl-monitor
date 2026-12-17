"""Debate packs for committee evidence sessions (17 December 2026).

Chris's Asana task, 17 December 2026 ("Extend debate packs and clips to committee sessions, Westminster Hall and
other non-chamber business"): Bridget Phillipson's evidence to the Joint Committee on the draft Conversion Practices
Bill on 14 December got no pack, because packs were built from Hansard and an evidence session is not in Hansard.

A select, joint or Lords committee's evidence session has a transcript a few days to three weeks after it sits
(committees-api.parliament.uk, read by src/committee_clips.py for James Bot). This builds the same pack folder a
Hansard debate gets (data/packs/<date>-<slug>/), so the library, the pack page and the evening sweep treat it like
any other:

  pack.json     kind "evidence", the committee, the transcript, the Parliament TV recording, every speaker
                (members of the committee and witnesses; a witness who sits in Parliament, like a minister, carries
                their member id so the page shows their record)
  roundup.md    who gave evidence, who asked, the minister's opening line where a minister gave evidence
  quotes.md     whole sentences on our issues from everyone who spoke, both sides, each linked to the transcript
  checklist.md  one ONSIDE: line per parliamentarian, blank for the session judge or a person
  speeches.md   every turn in full, with the transcript link
  shotlist.csv  each speaker's turns placed on the recording by the words spoken since the session opened
                (committee_clips.place: approximate, a transcript has no times)

No paid AI: nothing here reads direction. Quotes are picked by the same rules as a debate's (src/quotes.py).
"""

from __future__ import annotations

import csv
import datetime
import json
import os
import re

from src import committee_clips as comm
from src import debatepack as dp

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRANSCRIPT = "https://committees.parliament.uk/oralevidence/{0}/html/"
MEMBER_SEARCH = "https://members-api.parliament.uk/api/Members/Search?Name={0}&take=3"
CHAIR = re.compile(r"^(the )?chair(man|woman)?$", re.I)
TITLES = re.compile(r"^(?:the )?(?:rt\.? hon\.? |sir |dame |dr |mr |mrs |ms |miss |professor |prof\.? )+", re.I)


def house_of(committee):
    """'Draft Conversion Practices Bill (Joint Committee)' -> 'Joint'; a Lords committee -> 'Lords'; else 'Commons'."""
    name = committee.get("name") if isinstance(committee, dict) else committee
    house = (committee.get("house") if isinstance(committee, dict) else "") or ""
    if "joint" in (name or "").lower() or house.lower() == "joint":
        return "Joint"
    if house.lower() == "lords" or re.search(r"\bLords\b", name or ""):
        return "Lords"
    return "Commons"


def sessions(first, last, get_json):
    """[{id, start, day, committees: [{name, house}]}] of evidence sessions held between first and last whose
    transcript is out. Same reading as committee_clips.uk_sessions, keeping each committee's House."""
    out, skip, until = [], 0, last + datetime.timedelta(days=comm.PUBLISHED_WITHIN)
    while skip < 600:
        got = get_json("%s?StartDate=%s&EndDate=%s&Skip=%d&Take=30" % (comm.UK_API, first.isoformat(), until.isoformat(), skip)) or {}
        items = got.get("items") or []
        for x in items:
            at = x.get("activityStartDate") or x.get("meetingDate") or ""
            if x.get("document") and first.isoformat() <= at[:10] <= last.isoformat():
                out.append({"id": x["id"], "start": at, "day": at[:10],
                            "committees": [{"name": c.get("name") or "", "house": c.get("house") or ""}
                                           for c in x.get("committees") or []],
                            "businesses": [b.get("title") or "" for b in x.get("committeeBusinesses") or []],
                            "witnesses": [w.get("name") for w in x.get("witnesses") or [] if w.get("name")]})
        skip += 30
        if len(items) < 30:
            break
    return out


def matching(found, term, threshold=0.6):
    """The sessions whose committee a watch's phrase names ("Draft Conversion Practices Bill (Joint Committee)")."""
    words = {w for w in re.findall(r"[a-z]{3,}", comm.cd.fold(term or ""))} - comm.PLAIN
    return [s for s in found if any(comm.same(words, c["name"]) >= threshold for c in s["committees"])]


def _plain_name(label):
    return " ".join(TITLES.sub("", re.sub(r"^Q\d+\s+", "", label or "")).split())


def speakers(got):
    """The transcript's turns grouped by speaker, in order of first turn ->
    [{"label", "name", "member" (sits on the committee), "turns": [(text, words before)], "words"}]."""
    present = comm.cd.fold(got.get("present") or "")
    chair = got.get("chair") or ""
    out, by = [], {}
    for label, text, before in got.get("said") or []:
        name = chair if CHAIR.match(label) and chair else label
        key = comm.cd.fold(_plain_name(name))
        if not key:
            continue
        sp = by.get(key)
        if sp is None:
            sp = by[key] = {"label": name, "name": _plain_name(name), "member": bool(CHAIR.match(label)) or key in present,
                            "turns": [], "words": 0, "chair": bool(CHAIR.match(label))}
            out.append(sp)
        sp["turns"].append((text, before))
        sp["words"] += len(text.split())
    return _merged(out)


def _merged(out):
    """One speaker under two labels ("Stephenson" and "Mary-Ann Stephenson", "Lord Hope" and "Lord Hope of
    Craighead"): the shorter label's turns go to the longer name whose words hold it, when only one does."""
    words = lambda s: comm.cd.fold(s["name"]).split()
    keep = []
    for sp in sorted(out, key=lambda s: -len(words(s))):
        w = words(sp)
        homes = [k for k in keep if len(words(k)) > len(w) and k["member"] == sp["member"]
                 and (words(k)[-len(w):] == w or words(k)[:len(w)] == w)]
        if len(homes) == 1:
            homes[0]["turns"] = sorted(homes[0]["turns"] + sp["turns"], key=lambda t: t[1])
            homes[0]["words"] += sp["words"]
        else:
            keep.append(sp)
    first = lambda s: min(n for _t, n in s["turns"])
    return sorted(keep, key=first)


def lookup_member(name, conn=None, get_json=None):
    """(member id, party, seat) for a name, from the store's members table, else the Members API (one exact match),
    else (None, "", "")."""
    plain = _plain_name(name)
    if conn is not None and plain:
        rows = conn.execute("SELECT id, party, seat FROM members WHERE lower(name) = lower(?)", (plain,)).fetchall()
        if len(rows) == 1:
            return str(rows[0][0]), rows[0][1] or "", rows[0][2] or ""
    if get_json is not None and plain and len(plain.split()) > 1:
        import urllib.parse
        try:
            got = get_json(MEMBER_SEARCH.format(urllib.parse.quote(plain))) or {}
        except Exception:                                   # noqa: BLE001
            got = {}
        hits = [i.get("value") or {} for i in got.get("items") or []]
        hits = [h for h in hits if comm.cd.fold(_plain_name(h.get("nameDisplayAs") or "")) == comm.cd.fold(plain)]
        if len(hits) == 1:
            h = hits[0]
            party = (h.get("latestParty") or {}).get("abbreviation") or (h.get("latestParty") or {}).get("name") or ""
            seat = (h.get("latestHouseMembership") or {}).get("membershipFrom") or ""
            return str(h.get("id")), party, seat
    return None, "", ""


def title_of(committee, witnesses):
    """'<Committee>: oral evidence from A, B and C': the witnesses who said most, up to three."""
    base = "{0}: oral evidence".format(committee)
    if witnesses:
        names = [w["name"] for w in sorted(witnesses, key=lambda w: -w["words"])[:3]]
        if len(witnesses) > 3:
            base += " from " + ", ".join(names) + " and others"
        else:
            base += " from " + (", ".join(names[:-1]) + " and " + names[-1] if len(names) > 1 else names[0])
    return base


def _clock(epoch):
    return datetime.datetime.fromtimestamp(epoch, dp.LONDON).strftime("%H:%M:%S") if epoch else ""


def _hms(secs):
    secs = max(0, int(secs))
    return "%02d:%02d:%02d" % (secs // 3600, secs % 3600 // 60, secs % 60)


def write(folder, session, got, people, areas, patterns, guid=None, log=None, title=None):
    """Write the pack's files. `people` maps a speaker's fold()ed name to (member id, party, seat). `log` is the
    recording's Parliament TV log (committee_clips.log_times), for placing turns. Returns pack.json's contents."""
    os.makedirs(folder, exist_ok=True)
    committee = (session["committees"] or [{"name": "Committee"}])[0]
    house = house_of(committee)
    date = session["day"]
    url = TRANSCRIPT.format(session["id"])
    footage = "https://parliamentlive.tv/Event/Index/{0}".format(guid) if guid else ""
    sps = speakers(got)
    title = title or title_of(committee["name"], [s for s in sps if not s["member"]])
    opened = log[0][0] if log else None

    def who(s):
        mid, party, seat = people.get(comm.cd.fold(s["name"]), (None, "", ""))
        return mid, party, seat, s["name"] + (" ({0})".format(", ".join(x for x in (party, seat) if x)) if (party or seat) else "")

    def placed(text, before):
        if not log:
            return None, None
        a, b = comm.place({"text": text, "before": before}, log, opened, got.get("said"))
        return a, b

    members = [s for s in sps if s["member"]]
    witnesses = [s for s in sps if not s["member"]]
    minister = next((s for s in witnesses if re.search(r"\b(minister|secretary of state)\b", s["turns"][0][0][:400], re.I)
                     or who(s)[1]), None)

    # roundup
    out = ["# {0}".format(title), "",
           "*{0}, {1}. {2}, {3}. [Transcript]({4}){5}. Generated {6}.*".format(
               house, date, committee["name"], "oral evidence", url,
               " · [Footage]({0})".format(footage) if footage else "",
               datetime.datetime.now().strftime("%Y-%m-%d %H:%M")), "",
           "**Who spoke:** {0} speakers, {1} contributions; {2} witness(es), {3} committee member(s).".format(
               len(sps), sum(len(s["turns"]) for s in sps), len(witnesses), len(members)), ""]
    if witnesses:
        out += ["**Witnesses:** " + "; ".join(who(s)[3] for s in witnesses), ""]
    if minister:
        first = next((t for t, _n in minister["turns"] if len(t.split()) > 40), minister["turns"][0][0])
        out += ["**The minister's line** ({0}): {1}".format(minister["name"], first[:700] + ("..." if len(first) > 700 else "")), ""]
    out += ["## Speakers", "", "*Times are placed on the recording by the words spoken since the session opened: "
            "a transcript has none of its own, so they are approximate.*", "",
            "| Speaker | Role | First heard | Turns | Words |", "|---|---|---|---|---|"]
    for s in sps:
        a, _b = placed(*s["turns"][0])
        out.append("| [{0}]({1}) | {2} | {3} | {4} | {5} |".format(
            who(s)[3], url, "Chair" if s["chair"] else "Committee member" if s["member"] else "Witness",
            _clock(a) or "?", len(s["turns"]), s["words"]))
    out += [""]
    with open(os.path.join(folder, "roundup.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(out))

    # checklist: parliamentarians only, never overwriting an answer
    cpath = os.path.join(folder, "checklist.md")
    existing = open(cpath, encoding="utf-8").read() if os.path.exists(cpath) else None
    have = set(re.findall(r"^### speaker: (.+)$", existing or "", re.M))
    entries = []
    for s in sps:
        mid, _p, _s, label = who(s)
        if not mid or mid in have:
            continue
        entries += ["### speaker: {0}".format(mid), "- {0}, {1}, {2} turn(s), {3} words".format(
            label, "witness" if not s["member"] else "committee member", len(s["turns"]), s["words"]),
            "- opening words: {0}".format(s["turns"][0][0][:220]), "ONSIDE: ", ""]
    if existing is None:
        head = ["# Onside check: {0} ({1})".format(title, date), "",
                "For each parliamentarian, write ONSIDE: yes or ONSIDE: no, or leave it for the session judge.",
                "Witnesses who do not sit in Parliament are not scored.", "", "Do not edit the `### speaker:` lines.", "", "---", ""]
        with open(cpath, "w", encoding="utf-8") as fh:
            fh.write("\n".join(head + entries))
    elif entries:
        with open(cpath, "a", encoding="utf-8") as fh:
            fh.write("\n" + "\n".join(entries))

    # quotes: both sides, on topic
    q = ["# Quotes: {0} ({1})".format(title, date), "",
         "*Whole sentences on our issues from everyone who spoke, both sides, each linked to the transcript. "
         "Not yet scored onside: check the speaker before using one.*", ""]
    for s in sps:
        found = dp.quotes_for(" ".join(t for t, _n in s["turns"]), patterns)
        if not found:
            continue
        q += ["## {0}".format(who(s)[3]), ""]
        for text in found:
            q += ["> {0}".format(text), "", "— [Transcript]({0})".format(url), ""]
    with open(os.path.join(folder, "quotes.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(q))

    # speeches in full
    sp = ["# Evidence in full: {0} ({1})".format(title, date), "", "*Each turn as the transcript records it.*", ""]
    for s in sps:
        sp += ["## {0}".format(who(s)[3]), ""]
        for text, before in s["turns"]:
            a, _b = placed(text, before)
            sp += ["*{0}, {1} words · [Transcript]({2})*".format(_clock(a) or "time not placed", len(text.split()), url), "", text, ""]
    with open(os.path.join(folder, "speeches.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(sp))

    # shot list: one row per turn of 15 words or more
    with open(os.path.join(folder, "shotlist.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["speaker", "party", "seat", "direction", "onside_confirmed", "rose_at_london", "start_utc", "end_utc",
                    "seconds", "footage_link", "hansard_link"])
        for s in sps:
            mid, party, seat, _l = who(s)
            for text, before in s["turns"]:
                if len(text.split()) < 15:
                    continue
                a, b = placed(text, before)
                secs = int(len(text.split()) / comm.PACE)
                start = a + (b - a - secs) / 2.0 if a is not None else None
                utc = lambda t: datetime.datetime.fromtimestamp(t, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if t else ""
                w.writerow([s["name"], party if mid else "", seat if mid else "", "Not read", "", _clock(start),
                            utc(start), utc(start + secs if start else None), secs,
                            "{0}?in={1}".format(footage, _hms(start - opened)) if footage and start is not None and opened else "",
                            url])

    readme = os.path.join(folder, "README.md")
    if not os.path.exists(readme):
        with open(readme, "w", encoding="utf-8") as fh:
            fh.write("# Evidence pack\n\nA committee's oral evidence session (src/evidencepack.py): roundup.md, quotes.md, "
                     "checklist.md, speeches.md, shotlist.csv. The words are the committee's published transcript; times are "
                     "placed by words and approximate. Footage is Parliament's: check its terms before a clip goes into "
                     "anything public.\n")

    path = os.path.join(folder, "pack.json")
    state = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    state.update({
        "kind": "evidence", "title": title, "house": house, "date": date, "location": committee["name"],
        "committee": committee["name"], "session": session["id"], "record_url": url, "record_label": "Transcript",
        "event": guid, "event_start": datetime.datetime.fromtimestamp(opened, datetime.timezone.utc).isoformat() if opened else None,
        "areas": areas,
        "speakers": [{"key": who(s)[0] or s["name"], "name": s["name"], "party": who(s)[1] if who(s)[0] else "",
                      "seat": who(s)[2] if who(s)[0] else "", "role": "chair" if s["chair"] else "member" if s["member"] else "witness"}
                     for s in sps]})
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(state, fh, indent=1, ensure_ascii=False)
    return state


def by_document(found, get_json):
    """{document hash: (session, transcript)}: sessions held in one sitting share one transcript (14 December 2026:
    the EHRC's and the minister's panels were sessions 18497 and 18498, one document), so they make one pack."""
    import hashlib
    out = {}
    for s in sorted(found, key=lambda x: x["start"]):
        doc = comm.document(get_json("%s/%s/Document/Html" % (comm.UK_API, s["id"])))
        if not doc.strip():
            continue
        key = hashlib.sha1(doc.encode("utf-8")).hexdigest()
        if key not in out:
            out[key] = (s, comm.transcript(doc))
    return list(out.values())


def recording(session, get_text):
    """(guid, log) of the session's Parliament TV recording, or (None, [])."""
    try:
        start = datetime.datetime.fromisoformat(session["start"])
        at = start.hour * 60 + start.minute
    except ValueError:
        at = None
    try:
        return comm.find_recording(session["committees"][0]["name"], session["day"], at, get_text, dp.search_events_html)
    except Exception:                                       # noqa: BLE001
        return None, []


def build(day, term, client, conn=None, root=None, taxonomy=None, watchlist=None, area=None, log=print):
    """Every evidence pack for the committee `term` names on `day` whose transcript is out -> [folder]."""
    from src import filter as filt
    root = root or dp.PACKS
    get_json = lambda u: client.get_json(u, "committees", "oral-evidence")
    get_text = lambda u: client.get_text(u, "committees", "parliamentlive")
    day = datetime.date.fromisoformat(str(day))
    found = matching(sessions(day, day, get_json), term)
    if not found:
        log("  evidence: no published transcript yet for %s on %s" % (term, day))
        return []
    taxonomy = taxonomy or filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    watchlist = watchlist or filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    folders = []
    for session, got in by_document(found, get_json):
        sps = speakers(got)
        if not sps:
            continue
        committee = session["committees"][0]["name"]
        words = " ".join(t for s in sps for t, _n in s["turns"])
        # The committee's name names the issue (a whole session's words touch half the taxonomy): the watch's
        # area first, then what the name earns, and only then what the words earn.
        named = [a for a in (filt.filter_item(taxonomy, watchlist, committee, "").issue_areas or []) if a != 11]
        areas = ([int(area)] if area else []) + [a for a in named if a != (int(area) if area else None)]
        if not areas:
            areas = [a for a in (filt.filter_item(taxonomy, watchlist, committee, words[:20000]).issue_areas or []) if a != 11]
        areas = areas or list(taxonomy.terms)
        patterns = [it[1] for a in areas for _t, items in sorted((taxonomy.terms.get(a) or {}).items()) for it in items]
        people = {}
        for s in sps:
            people[comm.cd.fold(s["name"])] = lookup_member(s["name"], conn, get_json)
        guid, rec_log = recording(session, get_text)
        title = title_of(committee, [s for s in sps if not s["member"]])
        folder = os.path.join(root, "{0}-{1}".format(session["day"], dp.slug(title)))
        write(folder, session, got, people, areas, patterns, guid=guid, log=rec_log, title=title)
        log("  evidence pack: %s (%d speakers, footage %s)" % (os.path.relpath(folder, ROOT), len(sps), guid or "not found"))
        folders.append(folder)
    return folders
