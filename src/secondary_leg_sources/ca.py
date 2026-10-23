"""Canada: regulations through the Canada Gazette (19 October 2026).

Nothing is fetched here: tools/ca_gazette.py (jobs/ca-weekly.sh) already
reads every Part I and Part II issue into ca_gazette_items, classifying each
item on its own text, not only its title.

  * a Part I PROPOSED REGULATION is a 'proposed' step on its issue date;
    its comment period ("within N days after the date of publication", read
    by the collector into comment_until) a 'comment_closes' DEADLINE;
  * a Part II item (a regulation registered as SOR/YYYY-N, or a statutory
    instrument SI/YYYY-N) is 'registered' on its issue date, the
    registration number in the detail. Part II prints the registration
    date as its own heading on each regulation's page; the issue date is
    what the collector keeps (an issue follows registration by about two
    weeks), so the step says "published in Part II" in its detail;
  * a proposal and a registered regulation whose titles match EXACTLY after
    folding (src/secondary_leg.norm_title; "Regulations Amending the ...
    Regulations" are printed identically in both Parts) are one instrument,
    keyed on the proposal, with a 'final' step naming the SOR. Two
    proposals with the same title in the window are not linked to either:
    a link is made only when it is unambiguous.

PARLIAMENTARY SCRUTINY. Every regulation stands permanently referred to the
Standing Joint Committee for the Scrutiny of Regulations (Statutory
Instruments Act, s. 19), which may report to both Houses recommending
revocation (s. 19.1, the disallowance procedure of the Standing Orders).
The House committee collector (tools/ca_committees.py) holds no REGS meeting
(it reads ourcommons.ca; joint committees live on parl.ca), but the
committee's MINUTES on www.parl.ca name every file it took, by its SOR or SI
number, with what it decided (20 October 2026; robots.txt disallows only
/diplomacy/.../search and /ErrorPage/):

  * www.parl.ca/Committees/en/REGS/Meetings?parl=45&session=1, the session's
    meetings, each with its date and its minutes link (6 meetings in 45-1,
    20 October 2025 to 25 May 2026; "No upcoming meetings");
  * each meeting's minutes, www.parl.ca/DocumentViewer/en/45-1/REGS/meeting-
    N/minutes: "In the matter of SOR/2023-255, Regulations Amending the
    Firearms Marking Regulations, it was agreed that committee counsel write
    to ...", "... that the file be closed", and "The committee considered
    the following statutory instruments without comment: SI/2022-31, ...".
    75 distinct files in 45-1, 62 of them registered in ca_gazette_items.

Each becomes a 'committee' step on the date of the meeting, its decision
in the committee's own words as the detail, on the instrument the Gazette
mirror built for that registration number (by the number, never a title).
A file the Gazette mirror does not hold is not stored on its own (nothing
here classifies it); the run note counts them. The committee's reports to
Parliament are listed on its Work page; in 45-1 there is one, its standing
first report, which names no instrument, so reports are not read. The
supporting documents are scanned correspondence (no text). Coming-into-force
dates are in each regulation's own text, which the collector does not keep
for Part II; not tracked.

THE MINUTES ARE NEVER ASKED WHILE THE HOUSE BLOCKS US (23 October 2026:
Chris, parity for the leaders). www.parl.ca, like www.ourcommons.ca, has
refused our address since 21 October 2026 (403 on every page; the job's
circuit breaker closed it after three refusals). The REGS meetings list and
minutes are on www.parl.ca and nowhere else (the committee publishes no
feed, and the Canada Gazette prints no committee step), so while REGS_BLOCKED
is set read() does not ask for them at all: the instruments come from the
Gazette alone, with the permanent referral named in their procedure, and the
run records the missing committee steps as a gap in so many words. Clear
REGS_BLOCKED the day the House answers again; read_regs is unchanged.
"""

from __future__ import annotations

import collections
import html as htmlmod
import re

from src import secondary_leg as SL
from src.http import FetchError

CC = "ca"
PROCEDURE = ("Canada Gazette Part I comment period; permanent referral to the Standing Joint "
             "Committee for the Scrutiny of Regulations (Statutory Instruments Act, s. 19)")
# The House's hosts refuse us (see THE MINUTES ARE NEVER ASKED above); None
# the day they answer again.
REGS_BLOCKED = ("www.parl.ca refuses our address (403 since 21 October 2026), so the Scrutiny of "
                "Regulations committee's minutes are not asked for; no committee step is recorded")
SESSION = ("45", "1")
REGS_MEETINGS = "https://www.parl.ca/Committees/en/REGS/Meetings?parl={0}&session={1}"
REGS_MINUTES = "https://www.parl.ca/DocumentViewer/en/{0}-{1}/REGS/meeting-{2}/minutes"
REGS_FEED = "ca-secleg-regs"
_MEETING = re.compile(r'meeting-number">\s*Meeting (\d+)\s*</div>\s*<div class="the-time">\s*'
                      r'<time datetime="(\d{4}-\d{2}-\d{2})')
_FILE = re.compile(r"\b(?:SOR|SI)/\d{4}-\d+")
_MATTER = re.compile(r"In the matter of (.+?)(?=In the matter of |The committee considered |At \d{1,2}:\d{2} |"
                     r"It was agreed that the committee adjourn|\Z)", re.S)
_WITHOUT = re.compile(r"The committee considered the following statutory instruments without comment:\s*(.+?)"
                      r"(?=In the matter of |At \d{1,2}:\d{2} |\Z)", re.S)


def _plain(markup):
    t = re.sub(r"<script.*?</script>|<style.*?</style>", " ", markup or "", flags=re.S)
    return " ".join(htmlmod.unescape(re.sub(r"<[^>]+>", " ", t)).split())


def parse_regs_meetings(markup):
    """The REGS meetings page -> [(number, ISO date)], once each."""
    return sorted({(int(n), d) for n, d in _MEETING.findall(markup or "")})


def parse_regs_minutes(markup):
    """A REGS meeting's minutes -> [(file, decision)]: 'SOR/2023-255', 'it was
    agreed that committee counsel write to ...' (the committee's words); a
    file considered without comment says so."""
    text = _plain(markup)
    out = []
    for m in _MATTER.finditer(text):
        seg = m.group(1).strip()
        said = seg.split("it was agreed that", 1)
        decision = ("agreed that " + said[1].strip()) if len(said) > 1 else seg
        # Every file the matter names, in its heading or in the decision
        # ("... that the file and SOR/2018-139, ... be closed"), takes it.
        for ref in dict.fromkeys(_FILE.findall(seg)):
            out.append((ref, decision[:240]))
    for m in _WITHOUT.finditer(text):
        for ref in dict.fromkeys(_FILE.findall(m.group(1))):
            out.append((ref, "considered without comment"))
    seen, uniq = set(), []
    for ref, d in out:
        if ref not in seen:
            seen.add(ref)
            uniq.append((ref, d))
    return uniq


def build(rows, regs=None):
    """Instruments from the Gazette rows; `regs` ({file: [(date, decision,
    url)]}) adds the Scrutiny of Regulations committee's steps by number."""
    regs = regs or {}
    out = {}
    proposals = [r for r in rows if r["part"] == 1 and "proposed" in (r["section"] or "").lower()]
    registered = [r for r in rows if r["part"] == 2]
    counts = collections.Counter(SL.norm_title(r["title"]) for r in proposals)
    by_title = {}
    for r in sorted(proposals, key=lambda r: r["date"] or ""):
        steps = [SL.step("proposed", r["date"], detail="Canada Gazette Part I, {0}".format(
            r["section"] or "Proposed Regulations"), url=r["url"])]
        if r["comment_until"]:
            steps.append(SL.step("comment_closes", r["comment_until"],
                                 detail="{0} days after publication".format(r["comment_days"])
                                 if r["comment_days"] else None, url=r["url"]))
        inst = SL.instrument("p1", r["item_key"], r["title"], "Proposed regulation", steps,
                             body=r["department"], url=r["url"], areas=r["areas"],
                             terms=r["matched_terms"], tier=r["tier"], refs=[r["item_key"]],
                             procedure=PROCEDURE)
        out[inst["inst_id"]] = inst
        key = SL.norm_title(r["title"])
        if key and counts[key] == 1:
            by_title[key] = inst["inst_id"]
    for r in sorted(registered, key=lambda r: r["date"] or ""):
        reg = r["registration"] or ""
        made = SL.step("registered", r["date"], detail="{0} published in Part II".format(reg).strip(),
                       url=r["url"])
        target = by_title.get(SL.norm_title(r["title"]))
        if target:
            inst = out[target]
            inst["steps"] += [made, SL.step("final", r["date"], detail=reg or r["item_key"], url=r["url"])]
            inst["refs"].append(reg or r["item_key"])
            inst["areas"] = sorted(set(inst["areas"]) | {int(a) for a in SL.loads(r["areas"])})
            continue
        kind = "SOR" if reg.startswith("SOR") else "SI" if reg.startswith("SI") else "Regulation"
        inst = SL.instrument("p2", reg or r["item_key"], r["title"], kind, [made], body=r["department"],
                             url=r["url"], areas=r["areas"], terms=r["matched_terms"], tier=r["tier"],
                             refs=[r["item_key"]], procedure=PROCEDURE)
        out[inst["inst_id"]] = inst
    by_reg = {}
    for inst in out.values():
        for ref in inst["refs"] + [inst["inst_id"].split(":", 1)[1]]:
            if _FILE.fullmatch(ref or ""):
                by_reg.setdefault(ref, inst)
    for ref, steps in regs.items():
        inst = by_reg.get(ref)
        if inst is None:
            continue
        inst["steps"] += [SL.step("committee", d, detail="Standing Joint Committee for the Scrutiny of "
                                  "Regulations: {0}".format(decision), url=url) for d, decision, url in steps]
    return out


def read_regs(client, log=print, session=SESSION):
    """{file: [(date, decision, minutes url)]} for the session, and gap lines."""
    if client is None:
        return {}, ["no client to read the REGS minutes"]
    try:
        meetings = parse_regs_meetings(client.get_text(REGS_MEETINGS.format(*session), REGS_FEED,
                                                       "regs-meetings-{0}-{1}".format(*session)))
    except FetchError as exc:
        return {}, ["REGS meetings: {0}".format(str(exc)[:160])]
    if not meetings:
        return {}, ["REGS meetings page lists no meeting (has it changed?)"]
    out, gaps = {}, []
    for n, date in meetings:
        url = REGS_MINUTES.format(session[0], session[1], n)
        try:
            found = parse_regs_minutes(client.get_text(url, REGS_FEED, "regs-minutes-{0}".format(n)))
        except FetchError as exc:
            gaps.append("REGS meeting {0} minutes: {1}".format(n, str(exc)[:120]))
            continue
        for ref, decision in found:
            out.setdefault(ref, []).append((date, decision, url))
    log("  ca: REGS: {0} meeting(s), {1} file(s) named in the minutes".format(len(meetings), len(out)))
    return out, gaps


def read(conn, client, today, log):
    try:
        cur = conn.execute(
            "SELECT item_key, part, date, section, department, title, url, registration, comment_days, "
            "comment_until, areas, matched_terms, tier FROM ca_gazette_items WHERE part = 2 OR "
            "(part = 1 AND lower(section) LIKE '%proposed%')")
        cols = [c[0] for c in cur.description]
        rows = [dict(zip(cols, r)) for r in cur.fetchall()]
        last = conn.execute("SELECT MAX(date) FROM ca_gazette_issues").fetchone()[0]
    except Exception as exc:                                # noqa: BLE001
        return SL.got([], gaps=["ca_gazette_items unreadable: {0}".format(str(exc)[:160])])
    if not rows:
        return SL.got([], gaps=["ca_gazette_items holds no proposed or registered regulations "
                                "(has tools/ca_gazette.py run?)"])
    if REGS_BLOCKED:
        regs, gaps = {}, [REGS_BLOCKED]
        log("  ca: REGS: not asked ({0})".format(REGS_BLOCKED))
    else:
        regs, gaps = read_regs(client, log)
    insts = build(rows, regs)
    linked = sum(1 for i in insts.values() if any(s["step"] == "final" for s in i["steps"]))
    held = {ref for i in insts.values() for ref in i["refs"] + [i["inst_id"].split(":", 1)[1]]}
    note = ("mirrored from ca_gazette_items (latest issue {0}): {1} proposal(s) linked to their Part II "
            "registration; the Scrutiny of Regulations committee's minutes name {2} file(s), {3} of them "
            "registered in the Gazette mirror".format(last, linked, len(regs), sum(1 for r in regs if r in held)))
    return SL.got(insts.values(), note=note, gaps=gaps)


SOURCES = (
    SL.Source(code="gazette", name="Canada Gazette Parts I and II (mirrored) and the Scrutiny of "
                                   "Regulations committee's minutes",
              url="https://gazette.gc.ca/", read=read, procedure=PROCEDURE),
)
