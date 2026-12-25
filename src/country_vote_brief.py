"""Same-day vote briefs for the new country editions: the shared half.

Handover item 1 (docs/country-parity-handover.md, 10 October 2026): parity
with the UK division watch and the US, Irish and Australian briefs
(src/vote_brief.py) for every new country whose collector stores votes:

  * own editions: Italy, Switzerland, France, the Netherlands, Belgium,
    Poland, Croatia, Slovakia, Spain, Brazil, Argentina (Senate), Mexico,
    and Austria and Portugal, whose member positions are DERIVED from the
    group and labelled so (X5);
  * the Latam monitor's countries with member votes: Chile, Peru, Ecuador,
    the Dominican Republic, El Salvador and Guatemala.

WHAT IS BRIEFED: a recorded vote that is WATCHED (its bill is on the
country's watchlist), or TIER 1 with the minimum evidence the country's
noise rules ask for an alert (config/edition-noise-<cc>.yaml, or
config/latam-noise.yaml; src/noise.py). Where the free session judge has
read a tier-1 vote it must have scored 2 or 3, as for the Latam alerts.
A vote the edition's noise filters leave out (procedural votes, muted
items) is never briefed. The evidence is read on the vote's own title AND
the title of the bill it is on: 'Votazione finale' says nothing, its bill
does, and some stores keep no tier on a vote whose areas are its bill's
(Italy, Belgium), so a vote on a bill whose title carries a tier-1 term
counts as tier 1.

THE SAME ITEMS AS THE EDITION. Votes come from the edition's own reader
(src/country_edition.gather with the country's adapter, src/editions/<cc>.py)
or the Latam reader (src/latam.country_items), so the brief, the weekly
edition and the Latam monitor never disagree about what a vote is. The
adapters hand over every member position they read and the FULL list of
members who voted against their group's majority (country_edition.item's
`positions`, `rebels`, `rebels_note`); for the Latam countries this module
reads the positions itself (LATAM_POSITIONS). Croatia, Chile and Guatemala
name nobody against their party until party history is sourced (X6);
Austria and Portugal derive member positions from the group (X5), and
Portugal names only the deputies its record names as voting apart.

TWO WAYS IN, ONE LEDGER:

  * after each country's weekly (or fortnightly) collection, from the store
    (tools/country_vote_briefs.py --country <cc>, a step in jobs/<cc>-weekly.sh);
  * once a day for the countries whose source publishes votes the same day
    cheaply and openly (tools/country_vote_briefs.py --daily, ONE Mini job,
    jobs/vote-briefs-daily.sh): the collector's own parsing and
    classification run into a throwaway store holding only the last few
    days (src/vote_brief_sources.py), and the same reader runs over it.

Both record what they briefed in data/vote-briefs/<cc>.json (a vote is keyed
on country, item key, date and its title), so a vote briefed by the daily
job is never briefed again by the weekly one, nor by a GitHub backup. The
first pass for a country seeds the ledger silently, as tools/latam_alerts.py
does, so switching a country on never floods Chris with its backlog.

A VOTE WAITS FOR ITS POSITIONS. Where the source publishes positions after
the result (the Tweede Kamer, up to a day later; Openpolis for the Camera),
a vote whose positions are not read yet is held until it is HOLD_DAYS old
and then briefed without them, saying so ("held" in the ledger lists them).

THE RULES (src/vote_brief.py's, unchanged): facts of the record only, never
a verdict; the result is the record's own word; which side was CitizenGO's
is a signed human reading in config/<cc>_stance.yaml, and the brief gives
only that reading's STATUS; one DM per run, to Chris alone, whatever the
environment says; British spelling, no em dashes.

GERMANY (additive, 16 October 2026, branch de-ca-gaps): the Bundestag's
recorded votes, through the reader adapter src/editions/de.py (the German
edition itself is still tools/de_monitor.py's). Every member's position and
Fraktion come with the vote from abgeordnetenwatch, so nothing is held for
positions. Briefed after the Sunday weekly (jobs/de-weekly.sh) and daily
(src/vote_brief_sources.DE).

VOTE MEANINGS (additive, 11 October 2026; src/vote_meanings.py): each
watched or tier-1 vote shows what a Yes and a No meant, and whether the line
is a rule's, the free session judge's or a person's
(config/vote-meanings-<cc>.yaml). A meaning is not a verdict.

CANADA (additive, 16 October 2026): House of Commons and Senate divisions,
through the reader adapter src/editions/ca.py (the Canada federal edition
itself stays tools/ca_monitor.py). After the Canada weekly's collectors
(jobs/ca-weekly.sh) and daily from the House's own division XML
(src/vote_brief_sources.CA, the collector tools/ca_rollcalls.py's parsing).
Canada is in POSITIONS_LATER because positions are a second request per
division: the daily reader fetches them only for the votes it would brief,
and a vote whose positions did not arrive is held, not briefed bare. The
5CA line reads config/ca_stance.yaml with src/readings5ca.py, as the US,
Irish and Australian briefs do; the closing line names tools/ca_5ca.py, not
the new countries' signing guide (SIGNING).

THE EUROPEAN PARLIAMENT (additive, 22 October 2026, UK-parity package 11,
branch eu-vote-briefs): plenary roll calls, through the reader adapter
src/editions/eu.py (the EU edition itself stays tools/eu_monitor.py's).
Daily from the Parliament's Open Data API (src/vote_brief_sources.EU, the
collector tools/eu_rollcalls.py's parsing) and after the Saturday EU weekly
(jobs/eu-weekly.sh). A report's split and amendment votes are ONE brief a
day (grouped on the voted item's subject), the vote on the text as a whole
first. Every MEP's position comes with the decision, so nothing is held.
The 5CA line reads config/eu_divisions.yaml, the EU's own verdict file
(signed_off per division by Christopher; tools/make_eu_5ca.py applies it),
not a stance file.

AFTER THE WEEKLY REVIEW (additive, 22 October 2026, branch eu-briefs-judged).
Chris, 22 October 2026: "Yes, brief them after the weekly judge." EU roll
calls are rarely tier 1 on their label (47 ever), so the shared rule above
left out votes the EU judge (tools/eu_triage.py, Mondays in
jobs/europe-session-judge.sh) scores 3 on a tier-2 label: the Muslim
Brotherhood strategy of 8 October 2026 was one. run_judged() briefs them
once the judge has read them: every voted item (a report's votes on one day,
grouped as above) whose best EU judge score is 3, i.e. what the editions
call "the judge says key" (src/edition_judge.leads: a judged item leads when
it scores 3), in the last JUDGED_DAYS, at most JUDGED_MAX a run, newest
first. Never twice: the same ledger (data/vote-briefs/<cc>.json) and the
same keys, and an item already briefed that day by the same-day rule (any of
its votes in the ledger) is never briefed again. The brief is the same brief,
marked "Briefed after the weekly review; vote held <date>", with the judge's
why-line. It reads the store only (tools/country_vote_briefs.py --country eu
--after-review, a step in jobs/europe-session-judge.sh after the scores land;
the job stays the store's only writer) and sends one DM to Chris alone. It
never seeds a ledger: the cap keeps a first run small.

Briefs are written to data/briefs/<cc>-votes-<date>-<key>.md: one per bill
(or vote group) per day, its decisive vote first.

SENT MEANS A BRIEF WAS WRITTEN (additive, 22 October 2026, branch
briefs-commit-fix). The staff site's Vote briefs page (PR #347) showed fewer
committed briefs than the ledgers' "sent" (Belgium 2/0, Canada 1/0, Hungary
3/0, Poland 8/2, Netherlands 21/20). None was lost: a ledger counts VOTES and
a brief holds every vote of its bill that day (Poland's 8 are two briefs of 6
and 2), and the rest were the silent first pass, which put the votes it
skipped under "sent" with no brief behind them (Belgium 10 Oct, Canada 16
Oct, Hungary 21 Oct, one Dutch vote of 8 Oct). A first pass now records them
under "seed"; "sent" holds only votes a written brief carries, and done()
(sent or seed) is what every reader asks. Ledgers written before keep their
old seed entries under "sent". The Mini's commit of a run whose store upload
lost the race now takes data/briefs/ and data/vote-briefs/ together
(tools/mini_run.sh): on 11 October the Dutch weekly sent its DM, lost the
store race, kept both uncommitted, the next job's reset dropped the ledger
and swept the briefs in, and the rerun briefed the same nine bills again
(the -2 files).
"""

from __future__ import annotations

import datetime
import hashlib
import json
import os
import re

from src import country_edition as ce
from src import latam, vote_brief, vote_meanings
from src import readings5ca as r5

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEDGER_DIR = os.path.join(ROOT, "data", "vote-briefs")
BRIEFS = vote_brief.BRIEFS
CHRIS = vote_brief.CHRISTOPHER
REPO = vote_brief.REPO

EDITIONS = ("it", "ch", "fr", "nl", "be", "pl", "hr", "sk", "es", "br", "ar", "mx", "at", "pt",
            "de", "ca", "hu",    # Hungary from 21 October 2026 (the W-API, branch day-sweep-more)
            "eu")                # the European Parliament from 22 October 2026 (eu-vote-briefs)
LATAM = ("cl", "pe", "ec", "do", "sv", "gt")
COUNTRIES = EDITIONS + LATAM
# Countries whose positions can arrive after the result: a vote without them
# is held (HOLD_DAYS) rather than briefed bare.
# Slovakia left on 26 November 2026: no source has published who voted how
# since 20 October 2026 (the Kancelária refused access on 17 November), so a
# hold would only delay the brief. Put it back when a positions route opens.
POSITIONS_LATER = ("it", "ch", "fr", "nl", "be", "pl", "es", "br", "ar", "mx", "ca")
# Where a country's readings are signed when it is not tools/country_5ca.py's
# guide (Canada's own 5CA, 16 October 2026).
HOLD_DAYS = 2
KEEP_DAYS = 400
MAX_DM_BRIEFS = 8
MAX_DM_VOTES = 3
MAX_DM_REBELS = 12
# After the weekly review (run_judged): the countries whose own judge scores
# their votes in the store, the score that briefs, the window, the cap.
JUDGED = ("eu",)
JUDGED_FIELD = {"eu": ("eu_judge", "eu_judge_why")}     # src/editions/eu.items
JUDGED_SCORE = 3
JUDGED_DAYS = 28
JUDGED_MAX = 6
REVIEWED = "Briefed after the weekly review"

LATAM_CHAMBER = {"cl": "Congreso Nacional", "pe": "Congreso", "ec": "Asamblea Nacional",
                 "do": "Cámara de Diputados", "sv": "Asamblea Legislativa", "gt": "Congreso"}
# How a reading is signed, where the country's 5CA is older than
# tools/country_5ca.py (additive, 16 October 2026).
SIGNING = {"de": "config/de_stance.yaml is signed by a person (tools/de_stance.py drafts; "
                 "tools/de_5ca.py builds the sheets from signed readings only)",
           # Canada's own 5CA (16 October 2026).
           "ca": "config/ca_stance.yaml is signed in that file (its header records how) "
                 "and applied by tools/ca_5ca.py",
           # The EP's own verdict file (22 October 2026).
           "eu": "config/eu_divisions.yaml is signed off per division by Christopher "
                 "(docs/5ca-eu-readings.md; tools/make_eu_5ca.py applies it)"}
# A country whose readings live somewhere other than config/<cc>_stance.yaml.
STANCE_FILE = {"eu": "config/eu_divisions.yaml"}
# A country whose adapter's name reads badly at the head of a brief.
BRIEF_NAMES = {"eu": "European Parliament"}
X6 = "No member is named against their party until party history is sourced (X6)."

# Latam: (name, group, position) per vote, read from the store. `None` for
# the group means the source records none at the vote.
LATAM_POSITIONS = {
    "cl": ("SELECT COALESCE(m.name, v.member_key), v.party, v.position FROM cl_votes v "
           "LEFT JOIN cl_members m USING (member_key) WHERE v.division_key=?", X6),
    "pe": ("SELECT name_raw, bancada, position FROM pe_votes WHERE division_key=?", None),
    "ec": ("SELECT v.name, COALESCE(ro.party, ro.party_slug), v.position FROM ec_votes v "
           "LEFT JOIN ec_roster ro ON ro.name_key = v.name_key WHERE v.division_key=?", None),
    "do": ("SELECT COALESCE(name, member_key), party, position FROM do_votes WHERE division_key=?",
           None),
    "sv": ("SELECT name, party, position FROM sv_votes WHERE division_key=? AND division_key IN (SELECT division_key FROM sv_divisions WHERE positions > 0)", None),
    "gt": ("SELECT v.name, m.bloque, v.position FROM gt_votes v LEFT JOIN gt_members m "
           "ON m.name_key = v.name_key WHERE v.division_key=?", X6),
}
LATAM_CAVEAT = {"ec": "Party as the Asamblea's roster stands, not at the vote.",
                "gt": "Bloc as the Congreso's roster stands (GT4: current bloc only)."}
# Members with no group line to break: independents and mixed groups, as
# each source labels them (the adapters skip some already; the rest here).
INDEPENDENT = ce.INDEPENDENT | {"ni", "sp"}
YES = tuple(sorted(latam.YES))
NO = tuple(sorted(latam.NO))


# --- names -------------------------------------------------------------------------

def country_name(cc):
    if cc in LATAM:
        return latam.NAMES.get(cc, cc)
    if cc in BRIEF_NAMES:
        return BRIEF_NAMES[cc]
    return ce.adapter(cc).name


def chamber(cc, votes=None):
    """The chamber the brief's votes were held in, where each vote names its
    own (Canada: a Commons-only brief said "House of Commons and Senate",
    Chris's "Known problems" list, 17 December 2026); else the country's."""
    named = {ce.clean(v.get("chamber")) for v in votes or ()} - {None, ""}
    if len(named) == 1 and all(v.get("chamber") for v in votes):
        return named.pop()
    if named:
        return " and ".join(sorted(named))
    if cc in LATAM:
        return LATAM_CHAMBER.get(cc, "")
    return ce.adapter(cc).chamber


def flag(cc):
    if cc in LATAM:
        return ":flag-{0}:".format(cc)
    return ce.adapter(cc).flag or ":flag-{0}:".format(cc)


# --- what qualifies ----------------------------------------------------------------

def probe(it, nz):
    """The vote as the evidence rules read it: its own title AND the title of
    the bill it is on (`group_title`, the bill titles in `refs`), with the
    tier-1 reading of either. A vote's own words are often only 'Votazione
    finale' or 'Articolo 1': the bill says what it is about, and several
    stores keep no tier on a vote whose areas are its bill's (Italy, Belgium)."""
    bill = " ".join(x for x in [it.get("group_title")]
                    + [r for r in (it.get("refs") or []) if isinstance(r, str)] if x)
    p = dict(it, title=" ".join(x for x in (it.get("title"), bill) if x))
    if p.get("tier") != 1 and (nz.title_tier1(dict(it, title=bill)) or
                               (p.get("tier") is None and nz.title_tier1(p))):
        p["tier"] = 1              # the collector's own tier 2 on its own words stands
    return p


def qualifies(it, nz, config_dir=None):
    """Watched, or tier 1 with the minimum evidence (both read on the vote and
    its bill, probe()); a tier-1 vote the session judge has read, only at 2
    or 3 (tools/latam_alerts.qualifies)."""
    if it["kind"] != "vote" or nz.muted(it, config_dir):
        return False
    if it.get("watched"):
        return True
    p = probe(it, nz)
    if p["tier"] != 1:
        return False
    if it.get("judge") is not None:
        return it["judge"] >= 2
    return nz.alert_reason(p, config_dir) is not None


def why(it, nz, config_dir=None):
    """'watched' or the evidence that made a tier-1 vote count."""
    if it.get("watched"):
        return "watched"
    if it.get("judge") is not None:
        return "tier 1, judge {0}/3".format(it["judge"])
    return nz.alert_reason(probe(it, nz), config_dir) or "tier 1"


def latam_positions(conn, cc, it):
    sql, note = LATAM_POSITIONS[cc]
    pos = [(r[0], r[1], r[2]) for r in ce.rows(conn, sql, (it["key"],))]
    if not pos:
        return it
    it = dict(it, positions=pos)
    if note:
        it["rebels_note"] = note
    else:
        it["rebels"] = ce.rebels([(n, g, (p or "").lower()) for n, g, p in pos], YES, NO)
        if LATAM_CAVEAT.get(cc):
            it["rebels_note"] = LATAM_CAVEAT[cc]
    return it


def group_of(rebel):
    """'Name (Group)' or 'Name (Group, against)' -> 'Group'."""
    hit = re.search(r"\(([^()]*)\)\s*$", rebel or "")
    return hit.group(1).split(",")[0].strip() if hit else ""


def drop_independents(it):
    """An independent cannot break from a group: leave them out of `rebels`."""
    if it.get("rebels"):
        it = dict(it, rebels=[r for r in it["rebels"]
                              if ce.noise_mod.fold(group_of(r)).strip() not in INDEPENDENT])
    return it


def candidates(conn, cc, since, until, config_dir=None):
    """[(item, why)] for the country's votes in the window that qualify."""
    if cc in LATAM:
        from src import latam_noise
        nz = latam_noise.NOISE
        got = latam.country_items(conn, cc, since, until, None, config_dir)
        got = [latam_positions(conn, cc, it) for it in got if it["kind"] == "vote"]
    else:
        country = ce.adapter(cc)
        nz = ce.noise_for(country)
        got = ce.gather(conn, country, since, until, config_dir)
    return [(drop_independents(it), why(it, nz, config_dir)) for it in got
            if qualifies(it, nz, config_dir)]


# --- the ledger --------------------------------------------------------------------

def vote_id(it):
    """Country, key, date and title: several adapters key a vote on its bill
    (Spain, Slovakia, Croatia), so the key alone is not one vote."""
    h = hashlib.sha1((it.get("title") or "").encode("utf-8")).hexdigest()[:10]
    return "{0}|{1}|{2}|{3}".format(it["cc"], stance_key(it), it["date"], h)


def stance_key(it):
    """The store's division key, which config/<cc>_stance.yaml uses
    (src/country5ca.py): the item's own key unless the adapter keyed the
    vote on its zaak or bill and said so (`division`)."""
    return it.get("division") or it["key"]


def ledger_path(cc, directory=None):
    return os.path.join(directory or LEDGER_DIR, "{0}.json".format(cc))


def load(cc, directory=None):
    path = ledger_path(cc, directory)
    got = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            got = json.load(fh) or {}
    got.setdefault("cc", cc)
    got.setdefault("seeded", None)
    got.setdefault("sent", {})
    got.setdefault("held", {})
    got.setdefault("seed", {})
    return got


def done(ledger):
    """Every vote id the ledger has dealt with: briefed ("sent") or passed
    over silently on the country's first pass ("seed")."""
    return {**ledger.get("seed", {}), **ledger["sent"]}


def save(ledger, today, directory=None):
    cut = (datetime.date.fromisoformat(today) - datetime.timedelta(days=KEEP_DAYS)).isoformat()
    ledger["sent"] = {k: v for k, v in ledger["sent"].items() if v >= cut}
    ledger["held"] = {k: v for k, v in ledger["held"].items() if v >= cut}
    if ledger.get("seed"):
        ledger["seed"] = {k: v for k, v in ledger["seed"].items() if v >= cut}
    else:
        ledger.pop("seed", None)          # no empty key in the ledgers written before
    path = ledger_path(ledger["cc"], directory)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(ledger, fh, ensure_ascii=False, indent=1, sort_keys=True)
        fh.write("\n")


def awaiting_positions(it):
    """True for a vote whose member positions the source has not published yet."""
    return it["cc"] in POSITIONS_LATER and not it.get("positions") and \
        it.get("rebels") is None and not it.get("rebels_note")


# --- the 5CA reading's status -------------------------------------------------------

_STANCES = {}


def stance_path(cc):
    return os.path.join(ROOT, STANCE_FILE.get(cc) or os.path.join("config", "{0}_stance.yaml".format(cc)))


def eu_divisions(path):
    """{decision id: entry} from the EP verdict file (config/eu_divisions.yaml
    keys its divisions by decision id; make_eu_5ca counts only signed_off)."""
    import yaml
    with open(path, encoding="utf-8") as fh:
        return {str(k): v or {} for k, v in ((yaml.safe_load(fh) or {}).get("divisions") or {}).items()}


def eu_status(entry):
    """'confirmed' when signed off, 'draft' for anything else, 'none' when absent."""
    if not entry:
        return "none"
    return "confirmed" if entry.get("signed_off") else "draft"


def stance_status(cc, key):
    """vote_brief.stance_status, with each stance file read once per change
    (the new countries' files hold hundreds of drafted readings, and a
    brief asks once per vote)."""
    path = stance_path(cc)
    stamp = os.path.getmtime(path) if os.path.exists(path) else None
    if path not in _STANCES or _STANCES[path][0] != stamp:
        _STANCES[path] = (stamp, ({} if not stamp else eu_divisions(path) if cc in STANCE_FILE
                                  else r5.load_stance(path, "divisions")))
    rel = os.path.relpath(path, ROOT)
    if cc in STANCE_FILE:
        status = eu_status(_STANCES[path][1].get(str(key)))
    else:
        status = r5.status(_STANCES[path][1].get(str(key)))
    return {
        "none": "no 5CA reading for this vote yet ({0} has no entry).".format(rel),
        "draft": "reading awaiting sign-off (a draft in {0}).".format(rel),
        "unread": "listed in {0} to read first; no reading proposed.".format(rel),
        "unplaceable": "signed as evidence only in {0}: it places no member.".format(rel),
        "confirmed": "reading signed in {0}.".format(rel),
    }[status]


# --- grouping and rendering --------------------------------------------------------

def group_key(it):
    g = it.get("group")
    if g is None:
        return "key:" + it["key"]
    return "group:" + (json.dumps(g, ensure_ascii=False) if not isinstance(g, str) else g)


def brief_path(out_dir, cc, date, label):
    base = "{0}-votes-{1}-{2}".format(cc, date, vote_brief.safe_key(label)[:60] or "vote")
    path = os.path.join(out_dir, base + ".md")
    n = 2
    while os.path.exists(path):
        path = os.path.join(out_dir, "{0}-{1}.md".format(base, n))
        n += 1
    return path


def area_line(it):
    return ce.area_text(it["areas"]) or ("watched" if it.get("watched") else "none")


def position_table(positions):
    """Markdown rows: group | each position word as recorded, by frequency."""
    words, groups = {}, {}
    for _, g, p in positions:
        p = ce.clean(p) or "not recorded"
        words[p] = words.get(p, 0) + 1
        groups.setdefault(g or "no group recorded", {})
        groups[g or "no group recorded"][p] = groups[g or "no group recorded"].get(p, 0) + 1
    order = sorted(words, key=lambda w: (-words[w], w))
    out = ["| Group | " + " | ".join(order) + " |", "|---|" + "---|" * len(order)]
    for g in sorted(groups, key=lambda x: (-sum(groups[x].values()), x)):
        out.append("| {0} | {1} |".format(g, " | ".join(str(groups[g].get(w, 0)) for w in order)))
    return out


def rebels_text(it, limit=None):
    """The members who broke from their group, or why none are named."""
    reb = it.get("rebels")
    note = it.get("rebels_note")
    if reb:
        shown = reb if limit is None else reb[:limit]
        more = len(reb) - len(shown)
        text = "{0}{1}.".format("; ".join(shown), "; and {0} more (in the brief)".format(more)
                                if more > 0 else "")
        return "{0} ({1}): {2}".format("Broke from their group", len(reb), text) + (
            " " + note if note else "")
    if reb is not None:
        if note:
            return "Broke from their group: none named. " + note
        return "Broke from their group: none; every member voted with their group's " \
               "majority (abstentions aside)."
    if note:
        return note
    if awaiting_positions(it):
        return "Member positions not published yet; nobody can be named."
    return "No member positions in the record."


def order(votes):
    """The decisive vote first, then the rest in the record's order."""
    return sorted(votes, key=lambda it: (not it.get("final"), it["date"], it["key"],
                                         it.get("title") or ""))


def review_line(head, why=None):
    """'Briefed after the weekly review; vote held 8 October 2026.' and the
    judge's why-line, for a brief run_judged writes."""
    line = "{0}; vote held {1}.".format(REVIEWED, ce.long_date(head["date"]))
    return line + (" The EU judge's reading: {0}".format(ce.sentence(why)) if why else "")


def brief_markdown(cc, votes, reasons, generated=None, sample=False, review=None):
    """`review` (run_judged): the judge's why-line, or "" for none; None for a
    brief under the same-day rule."""
    votes = order(votes)
    head = votes[0]
    topic = head.get("group_title") or head["title"] or head["key"]
    out = ["# {0}{1} vote brief: {2}".format("SAMPLE (never sent). " if sample else "",
                                             country_name(cc), ce.clip(topic, 160)), ""]
    if review is not None:
        out.append("**{0}**".format(review_line(head, review)))
        out.append("")
    out.append("*{0}, {1}. {2} recorded vote{3} on our ground. Generated {4}. Facts of the "
               "record only: which side is CitizenGO's is a signed human reading "
               "({5}), never this brief's; the meaning lines say only what "
               "each lobby voted for.*".format(
                   chamber(cc, votes), ce.long_date(head["date"]), len(votes),
                   "" if len(votes) == 1 else "s",
                   generated or datetime.datetime.now().isoformat(timespec="minutes"),
                   STANCE_FILE.get(cc) or "config/{0}_stance.yaml".format(cc)))
    out.append("")
    reasons = sorted(set(reasons))
    out.append("**Why it is here:** {0}. Areas: {1}.{2}".format(
        ", ".join(reasons), area_line(head),
        " Terms: {0}.".format(", ".join(ce.terms_of(head.get("terms"))[:8]))
        if ce.terms_of(head.get("terms")) else ""))
    out.append("")
    out.append("**5CA:** {0}".format(stance_status(cc, stance_key(head))))
    out.append("")
    for i, it in enumerate(votes, 1):
        label = "Decisive vote" if it.get("final") else (
            "Vote" if len(votes) == 1 else "Vote {0}".format(i))
        out.append("## {0}: {1}".format(label, ce.clip(it["title"], 300) or "(no title published)"))
        out.append("")
        if it.get("takeaway"):
            out.append(ce.sentence(it["takeaway"]))
            out.append("")
        if it.get("own") is False:
            out.append("*Areas from the bill it names, not the vote's own words.*")
            out.append("")
        if it is not head:
            out.append("5CA: {0}".format(stance_status(cc, stance_key(it))))
            out.append("")
        if it.get("meaning"):          # src/vote_meanings.py
            out.append(vote_meanings.line(it))
            out.append("")
        for line in it["lines"]:
            out.append("- " + line)
        out.append("")
        out.append("**{0}**".format(rebels_text(it)))
        out.append("")
        if it.get("positions"):
            out.extend(position_table(it["positions"]))
            out.append("")
        if it.get("url"):
            out.append("Record: [{0}]({0})".format(it["url"]))
            out.append("")
    out.append("---")
    out.append("")
    out.append("No verdict is attached here. Positions are the record's own words; the meaning "
               "lines say what a Yes and a No did (by rule, the free session judge, or a person "
               "in config/vote-meanings-{0}.yaml, which takes precedence); a reading of "
               "{1}.".format(cc, SIGNING.get(cc) or "config/{0}_stance.yaml is signed through "
                                 "its guide, docs/5ca-{0}-readings.md (tools/country_5ca.py)"
                                 .format(cc)))
    return vote_brief.house_style("\n".join(out) + "\n")


def dm_entry(cc, votes, reasons, brief_url, review=False):
    votes = order(votes)
    head = votes[0]
    topic = head.get("group_title") or head["title"] or head["key"]
    lines = ["{0} *{1}, {2}: {3}*".format(flag(cc), country_name(cc), ce.short_date(head["date"]),
                                          ce.clip(topic, 200))]
    if review:
        lines.append("_{0}; vote held {1}._".format(REVIEWED, ce.long_date(head["date"])))
    lines.append("{0} · {1}".format(", ".join(sorted(set(reasons))), area_line(head)))
    for it in votes[:MAX_DM_VOTES]:
        tally = next((ln for ln in it["lines"] if ln.startswith("Tally:") or
                      ln.startswith("Result as recorded")), "")
        if it["title"] == topic:               # a lone vote: its title is the heading
            lines.append("• {0}".format(tally or "(no tally recorded)"))
        else:
            lines.append("• _{0}_{1}".format(ce.clip(it["title"], 160) or "(no title)",
                                             ": " + tally if tally else ""))
        if it.get("meaning"):
            lines.append("  " + vote_meanings.line(it).replace("**", "*"))
        if it.get("rebels") or not it.get("rebels_note"):
            lines.append("  " + rebels_text(dict(it, rebels_note=None), MAX_DM_REBELS))
    if len(votes) > MAX_DM_VOTES:
        lines.append("• and {0} more vote(s) on it, in the brief.".format(len(votes) - MAX_DM_VOTES))
    lines.append("5CA: {0}".format(stance_status(cc, stance_key(head))))
    lines.append("Brief: {0}".format(brief_url))
    if head.get("url"):
        lines.append("Record: {0}".format(head["url"]))
    return vote_brief.house_style("\n".join(lines))


# --- the run -----------------------------------------------------------------------

def send(text, secrets=None, sender=None):
    from src import publish
    got = dict(secrets if secrets is not None else publish.load_secrets())
    got["slack_dm_user_id"] = CHRIS            # Chris alone, whatever the env says
    return (sender or publish.slack_dm)(got, text)


def _age(it, today):
    try:
        return (datetime.date.fromisoformat(today) - datetime.date.fromisoformat(it["date"])).days
    except (TypeError, ValueError):
        return HOLD_DAYS


def plan(conn, cc, since, until, today, ledger, config_dir=None, log=print):
    """The new votes to brief now, grouped: [(group key, [items], [reasons])].
    Updates the ledger's held votes in place."""
    fresh, groups = [], {}
    seen = done(ledger)
    for it, reason in candidates(conn, cc, since, until, config_dir):
        vid = vote_id(it)
        if vid in seen:
            continue
        if awaiting_positions(it) and _age(it, today) < HOLD_DAYS:
            ledger["held"].setdefault(vid, today)
            log("  {0}: held for its member positions (voted {1})".format(it["key"], it["date"]))
            continue
        fresh.append((it, reason))
    for it, reason in fresh:
        k = (group_key(it), it["date"])
        groups.setdefault(k, ([], []))
        groups[k][0].append(it)
        groups[k][1].append(reason)
    return [(k, v[0], v[1]) for k, v in sorted(groups.items())]


def run(conn, countries, since, until, today=None, out_dir=BRIEFS, dm=True, secrets=None,
        sender=None, directory=None, config_dir=None, generated=None, log=print, label=None,
        sample=False, entries_out=None):
    """Brief every new qualifying vote of `countries` in (since, until]. One DM
    for the whole run. Returns the number of briefs written.

    Additive, 11 October 2026 (the daily sweep, src/country_day_sweep.py):
    with `entries_out` (a list) the DM entries are appended to it and NOTHING
    is sent here, so the daily job sends one DM for its vote briefs and its
    new items together."""
    today = today or until
    os.makedirs(out_dir, exist_ok=True)
    entries, written = [], 0
    for cc in countries:
        ledger = load(cc, directory)
        try:
            planned = plan(conn, cc, since, until, today, ledger, config_dir, log)
        except Exception as exc:          # one country's reader must not cost the others
            log("  [gap] {0}: the vote reader failed: {1}".format(cc, str(exc)[:160]))
            continue
        if not ledger["seeded"]:
            for _k, votes, _r in planned:
                for it in votes:
                    ledger["seed"][vote_id(it)] = today      # no brief: never "sent"
                    ledger["held"].pop(vote_id(it), None)
            ledger["seeded"] = today
            log("{0}: seeded with {1} vote(s); nothing briefed on a first pass".format(
                cc, sum(len(v) for _k, v, _r in planned)))
            if dm:
                save(ledger, today, directory)
            continue
        for (gkey, date), votes, reasons in planned:
            head = order(votes)[0]
            path = brief_path(out_dir, cc, date, head.get("watch_key") or
                              (head["group"] if isinstance(head.get("group"), str) else None)
                              or head["key"])
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(brief_markdown(cc, votes, reasons, generated, sample))
            written += 1
            rel = "data/briefs/" + os.path.basename(path)
            log("  {0}: {1} vote(s) -> {2}".format(cc, len(votes), rel))
            entries.append(dm_entry(cc, votes, reasons,
                                    "https://github.com/{0}/blob/main/{1}".format(REPO, rel)))
            for it in votes:
                ledger["sent"][vote_id(it)] = today
                ledger["held"].pop(vote_id(it), None)
        log("{0}: {1} brief(s) from {2} new vote(s)".format(
            cc, len(planned), sum(len(v) for _k, v, _r in planned)))
        if dm:
            save(ledger, today, directory)
    if entries and entries_out is not None:
        entries_out.extend(entries)
    elif entries:
        shown = entries[:MAX_DM_BRIEFS]
        text = "\n\n".join(shown)
        head = ":ballot_box_with_ballot: *{0}: {1} vote brief{2}*".format(
            label or "Same-day vote briefs", len(entries), "" if len(entries) == 1 else "s")
        text = head + "\n\n" + text
        if len(entries) > MAX_DM_BRIEFS:
            text += "\n\n_and {0} more brief(s) in data/briefs/._".format(len(entries) - MAX_DM_BRIEFS)
        text = vote_brief.house_style(text)
        if not dm:
            log("DM not sent (--no-dm). It would read:\n" + text)
        else:
            res = send(text, secrets, sender)
            log("DM: {0} ({1} brief(s))".format(
                "sent" if res.get("message_ts") or res.get("ok") else
                res.get("skipped") or res.get("error") or "sent", len(entries)))
    return written


# --- after the weekly review (22 October 2026) -------------------------------------

def judged_plan(conn, cc, since, until, ledger, config_dir=None):
    """[((group key, date), [items], score, why)] for the voted items the
    country's own judge scored JUDGED_SCORE or more and nothing has briefed,
    newest first. Every vote of the item on our ground that day goes in the
    brief (the edition's reader and noise filters, as the same-day brief);
    its score is the best of its votes' (an amendment vote unscored, the vote
    on the text 3: the item is 3)."""
    score_of, why_of = JUDGED_FIELD[cc]
    country = ce.adapter(cc)
    nz = ce.noise_for(country)
    groups, seen = {}, done(ledger)
    for it in ce.gather(conn, country, since, until, config_dir):
        if it["kind"] != "vote" or nz.muted(it, config_dir):
            continue
        groups.setdefault((group_key(it), it["date"]), []).append(drop_independents(it))
    out = []
    for k, votes in groups.items():
        if any(vote_id(it) in seen for it in votes):
            continue                       # briefed already, whole or in part
        scored = [it for it in votes if it.get(score_of) is not None]
        if not scored:
            continue
        best = max(scored, key=lambda it: (it[score_of], bool(it.get(why_of)), it.get("final")))
        if best[score_of] >= JUDGED_SCORE:
            out.append((k, votes, best[score_of], best.get(why_of) or ""))
    return sorted(out, key=lambda x: (x[0][1], x[0][0]), reverse=True)


def run_judged(conn, cc, since, until, today=None, out_dir=BRIEFS, dm=True, secrets=None,
               sender=None, directory=None, config_dir=None, generated=None, log=print,
               sample=False, cap=JUDGED_MAX):
    """Brief the voted items of `cc` in (since, until] its own judge scored 3
    and nothing has briefed (see AFTER THE WEEKLY REVIEW), at most `cap`,
    newest first. One DM. Returns the number of briefs written. With dm=False
    nothing is sent and the ledger is not saved."""
    if cc not in JUDGED:
        raise ValueError("no judge-scored vote briefs for {0}".format(cc))
    today = today or until
    os.makedirs(out_dir, exist_ok=True)
    ledger = load(cc, directory)
    planned = judged_plan(conn, cc, since, until, ledger, config_dir)
    entries = []
    for (_g, date), votes, score, why_text in planned[:cap]:
        head = order(votes)[0]
        reasons = ["judge {0}/3 after the weekly review".format(score)]
        path = brief_path(out_dir, cc, date, head.get("watch_key") or
                          (head["group"] if isinstance(head.get("group"), str) else None)
                          or head["key"])
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(brief_markdown(cc, votes, reasons, generated, sample, review=why_text))
        rel = "data/briefs/" + os.path.basename(path)
        log("  {0}: {1} vote(s), held {2}, judge {3}/3 -> {4}".format(cc, len(votes), date, score, rel))
        entries.append(dm_entry(cc, votes, reasons,
                                "https://github.com/{0}/blob/main/{1}".format(REPO, rel), review=True))
        for it in votes:
            ledger["sent"][vote_id(it)] = today
            ledger["held"].pop(vote_id(it), None)
    log("{0}: {1} voted item(s) the judge scored {2} not briefed yet; {3} briefed{4}".format(
        cc, len(planned), JUDGED_SCORE, len(entries),
        ", {0} wait for the next run (cap {1})".format(len(planned) - cap, cap)
        if len(planned) > cap else ""))
    if not entries:
        return 0
    if dm:
        save(ledger, today, directory)
    text = ":ballot_box_with_ballot: *{0} vote brief{1} after the weekly review: {2}*\n\n".format(
        country_name(cc), "" if len(entries) == 1 else "s", len(entries)) + "\n\n".join(entries)
    text = vote_brief.house_style(text)
    if not dm:
        log("DM not sent (no --send). It would read:\n" + text)
    else:
        res = send(text, secrets, sender)
        log("DM: {0} ({1} brief(s))".format(
            "sent" if res.get("message_ts") or res.get("ok") else
            res.get("skipped") or res.get("error") or "sent", len(entries)))
    return len(entries)


def window_start(today, days):
    return (datetime.date.fromisoformat(today) - datetime.timedelta(days=days)).isoformat()
