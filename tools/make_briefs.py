"""Generate Campaigns Brief drafts for newly surfaced bills and activity.

    python3 tools/make_briefs.py              # all new subjects since last run
    python3 tools/make_briefs.py --list       # show subjects without writing
    python3 tools/make_briefs.py --force SLUG # regenerate one brief


Subjects: live bills on the board and score-3 items (consultations,
committee inquiries). Migration (area 11) is excluded: collated, never
campaigned. One brief per subject EVER (brief_log) -- a campaigner's edits
must not be overwritten by a Monday run, so re-generation is --force only.

The output mirrors the Campaigns Brief template (Cheat Sheet + Christopher's
own briefs as house style): General Information, the Plan/Prepare AI prompt
fields, Red Fox Four, Timeline, and the Five Column Analysis tally with a
pointer at the full sheets. What the store knows is filled deterministically.
Narrative fields (key injustice, arguments, outcomes) are drafted by the
model in CitizenGO voice when an API key is present, and left as marked
[CAMPAIGNER] placeholders otherwise -- the same stub-not-silence pattern as
triage. Every RF4 question carries a SUGGESTED score, labelled
"(unapproved)" (campaign-brief-filler 0.1.2, 19 October 2026): RF#1's is
arithmetic (the topic cohort's medians against its own bands), the others
come from the drafted comment's "Score:" line. A human decides the final
scores. The TOTAL rows stay the template's formulas.

Written to briefs/<slug>.md (readable) and briefs/<slug>.csv (paste-in,
matching the Brief spreadsheet's row layout). Internal: since 18 November
2026 (Chris) the password-gated staff site shows the UK's briefs at
/campaign-briefs.html (src/campaign_brief_pages.py); never docs/.
"""

from __future__ import annotations

import csv
import datetime
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import actionable, db, fca_cells, intel, stance

BRIEFS_DIR = os.path.join(ROOT, "briefs")
# The brief rules this generator follows: the same version number as the
# campaign-brief-filler skill (Christopher's Claude skill and Atlas), so a
# brief says which rules made it. Bump all three together.
RULES_VERSION = "campaign-brief-filler 0.1.2"
EXCLUDED_AREAS = {11}  # migration: collated, never campaigned

# CitizenGO Brief "Topic" per taxonomy area -- the template's own validation
# values (Life / Family & Education / Freedom / Patriotism).
AREA_TOPIC = {1: "Life", 2: "Life", 3: "Family & Education", 4: "Freedom",
              5: "Family & Education", 6: "Family & Education", 7: "Freedom",
              8: "Freedom", 9: "Family & Education", 10: "Life"}

RF4 = [
    ("RF#1", "Win or lose, just by fighting this fight, will it bring people "
             "or money to our cause?"),
    ("RF#2", "Win or lose, just by fighting this fight, will it help our "
             "friends or allies?"),
    ("RF#3", "Win or lose, just by fighting this fight, will it hurt our "
             "enemies and their allies?"),
    ("RF#4/1", "What's the gain for freedom and our values if we win?"),
    ("RF#4/2", "What's the cost to freedom and our values if we lose?"),
]

# How each RF4 question is scored, agreed with the UK team (October 2026) so
# Plan and Evaluate use one rule and two campaigners land on the same number.
# Summaries only: the full procedure, sources and links live in the private
# citizengo-brief-evaluation skill, never in this public repo. The scores
# themselves stay blank (the campaigner's judgement).
RF4_RULES = {
    "RF#1": ("Scoring rule: whole number 0-10, never negative. Audience "
             "additions before unsubscribes (new + reactivated, all sources) "
             "and EUR raised (one-time + first monthly, email attributed) "
             "each get a 0-10 band against the list's own benchmark for the "
             "same topic (the sub-topic when it has five or more campaigns): "
             "audience and money alike 2 from p25, 3 from the median, 4 "
             "from p75, 5 from p90; doubling steps above. Weighted 85/15 for acquisition (30/70 "
             "fundraising, 50/50 other) and rounded. Plan and Evaluate use "
             "matching definitions; source coverage still limits the "
             "comparison."),
    "RF#2": ("Scoring rule: how widely the fight helps our cause and allies, "
             "not CitizenGO's own visibility. 1 minimal good; 2 the cause kept "
             "visible beyond our list; 3 one ally helped directly (joint "
             "action, partnership, single-ally win); 4 several allies; 5-6 the "
             "wider movement gained. Staff, spokespeople and paid creators are "
             "not allies; unpaid outsiders who sign our emails or join are. "
             "Delivering signatures never lifts RF#2."),
    "RF#3": ("Scoring rule: what actually happens to opponents. 1 opposition "
             "expressed, no response; 2 they had to take notice; 3 a "
             "documented cost to one opponent; 4 costs across the opposing "
             "camp; 5-6 a lasting setback; 0 if there is no real opponent. Name "
             "the opponent. Our own activity counts 1 at most; an outcome "
             "counts only where the campaign was part of the documented "
             "pressure; an attack on CitizenGO scores only if it cost the "
             "attacker."),
    "RF#4/1": ("Comment: the concrete gain, never a pointer to Good "
               "outcome. Scoring rule: score the outcome, not our contribution: the "
               "gain if won (partial wins get partial credit); 0 if lost or "
               "not yet decided. About 3 for a single decision on one case, "
               "4 for a narrow new law, 5-6 for a broad law or precedent."),
    "RF#4/2": ("Comment: the concrete cost and a backlash check, never a "
               "pointer to Bad outcome. Scoring rule: +10 to -10. A loss that would have happened "
               "regardless of our input is the status quo (0); negative only "
               "if our campaign made things worse; positive if something was "
               "still gained."),
}


RF4_GAIN_NEEDED = ("[CAMPAIGNER: the concrete gain if we win: the ask met, "
                   "who benefits, and what it is worth beyond this campaign "
                   "(durability, precedent, position). Then the score line.]")
RF4_COST_NEEDED = ("[CAMPAIGNER: the concrete cost if we lose: who is harmed "
                   "and what precedent is set. Then the backlash check: could "
                   "our campaign make things worse? Then the score line.]")


def rf3_hint(subject, against_names):
    """RF#3, who this campaign costs: the named public actors the store
    knows (rulebook section 33 bans "not tracked" non-answers; Chris, 22
    November 2026, "Build 1"). The sponsor of a bill, then the members
    least aligned on the topic (a topic stance, so they are candidates to
    check, not confirmed backers). How each pays stays the campaigner's:
    the store cannot say what a campaign costs a person."""
    names = []
    if subject.get("sponsor"):
        names.append("{0} (sponsor): their bill, their capital on the public record".format(subject["sponsor"]))
    for who in against_names[:4]:
        names.append("{0} (least aligned on this topic: check they back it)".format(who))
    head = ("Named public actors from the monitor: " + "; ".join(names) + ". ") if names else ""
    return head + ("[CAMPAIGNER: 3 to 5 items, `Who: how this campaign costs them`, sourced. "
                   "Check the opponents register first; add the lobby groups and organisations "
                   "giving evidence in favour. Public actors only, never personal.]")


def with_rules(hints):
    """Each RF4 evidence hint followed by its scoring rule, in RF4 order.

    Hints beyond the five questions are kept as they are.
    """
    out = list(hints)
    for i, (code, _) in enumerate(RF4):
        if i < len(out):
            # A comment laid out in lines (RF#1, 12 October 2026) keeps the
            # rule on a line of its own.
            sep = "\n" if "\n" in out[i] else " "
            out[i] = (out[i] + sep + RF4_RULES[code]).strip()
    return out

NARRATIVE_FIELDS = [
    ("campaign_name", "A campaign headline in the house pattern: 'Tell "
     "<decision-maker>: <the stake in one line>'. Never the official title "
     "of the consultation or bill."),
    ("addressee", "The single named decision-maker, formal style and office "
     "(e.g. 'Mr Paul Givan MLA, Minister of Education for Northern "
     "Ireland'). ONLY if the facts or source material name one; otherwise "
     "omit this field entirely."),
    ("background", "Background / Context, in the BACKGROUND format of the "
     "system prompt: a one-sentence hard-news lead, one or two short "
     "paragraphs with a quote, then the bold labelled lines."),
    ("ask", "What are we asking for in the petition?"),
    ("injustice", "What is the key point of injustice that is at stake here?"),
    ("arguments", "What are some arguments supporting our point of view?"),
    ("urgency", "Why is it urgent that we take action now?"),
    ("listen", "Why would they listen to us?"),
    ("bad_outcome", "Describe a bad outcome if we do not win this campaign:"),
    ("good_outcome", "Describe a good outcome if we do win this campaign:"),
    ("offline", "Ideas for eventual Offline Actions (for a court or "
     "tribunal case, ONLY support outside court on the hearing day and/or "
     "online delivery to the person via their legal supporters)"),
    ("tim", "From facts.tim_candidates ONLY: the three most issue-relevant "
     "past petitions for Targeting Inactive Members, each as 'id - title - "
     "one-line reason it matches (issue, geography, audience)'. Copy ids "
     "verbatim from the candidate list; if the list is empty or nothing "
     "fits, omit this field."),
    ("image", "What should the image for this campaign look like?"),
    ("rf2", "RF#2 comment, in the RF4 COMMENTS format of the system "
     "prompt: who outside CitizenGO the fight helps, then the score line."),
    ("rf3", "RF#3 comment, in the RF4 COMMENTS format of the system "
     "prompt: the named opponent and what the fight costs them, then the "
     "score line."),
    ("rf4_gain", "RF#4/1 comment, in the RF4 COMMENTS format of the system "
     "prompt: the concrete gain if we win, then the score line."),
    ("rf4_cost", "RF#4/2 comment, in the RF4 COMMENTS format of the system "
     "prompt: the concrete cost if we lose, the backlash check, then the "
     "score line."),
]

# The Evaluate dashboard rows, verbatim from the template. Always empty at
# generation: this is the after-the-campaign half.
EVALUATE_ROWS = [
    "Emails Bluebook link related to this campaign",
    "Number of total emails sent for this campaign",
    "Total Signatures", "New List Members", "Reactivated Members",
    "Acquired %", "Total \u20ac raised", "Total \u20ac spent",
    "Cost of the offline actions",
    "Asana link related to this campaign", "Asana link to the Evaluate task",
    "Google Doc link to the wording copy package",
    "Political impact evaluation", "Did you win the political fight?",
    "Did the media talk about the campaign?",
    "Did any politician talk about the campaign?",
    "Did you deliver the signatures?", "How did you deliver the signatures?",
    "Was it a good decision to run this campaign?",
    "Which good practices, if any, can we drawn from this campaign and repeat "
    "in future campaigns?",
    "Which improvement areas can you identify in this campaign, so that we can "
    "do better in future campaigns?",
    "Which specific conclusions can you draw analyzing data of this campaign?",
    "Top 3 Sources of New Members (by channel & % of total)",
    "Social Media Strategy in One Line",
    "Top 5 signature sources (% each) and Top 5 new list member sources (% each)",
    "Paid vs. Organic: spend, signups, cost per paid signup, and most efficient "
    "channel",
    "Best-performing post: link + why it worked + one transferable learning",
    "Political impact: how social media was used to increase pressure or "
    "influence decision-makers?",
    "Other comments", "Moving forward",
]

# The Campaign Narrative tab. The Cheat Sheet is explicit that "a standardized
# format for it hasn't been established yet" and that it is used when a
# campaign goes to an Evaluation Meeting, so this is a scaffold carrying the
# guidance, never auto-filled prose.
NARRATIVE_SCAFFOLD = [
    ["CAMPAIGN NARRATIVE"],
    ["Used when a campaign is selected for an Evaluation Meeting, or whenever "
     "the campaigner wants the fuller story on record. Compile in "
     "chronological order and in low-context communication: the reader will "
     "know far less than you, possibly years later."],
    [],
    ["Date", "What happened / what we decided", "Why, and what it changed"],
    ["", "", ""], ["", "", ""], ["", "", ""], ["", "", ""], ["", "", ""],
    [],
    ["Prompts (delete what does not apply): campaign actions online and "
     "offline; decisions made and their rationale; data analysis; reports on "
     "offline activities; breaking news that changed the scenario; reactions "
     "by stakeholders; the campaign's outcome."],
]

DRAFT_SYSTEM = """You draft Campaigns Brief narrative fields for CitizenGO UK,
a conservative advocacy organisation defending life, family and freedom.
Voice: urgent, direct, conviction-led, emotionally resonant, never corporate.
British spelling. No em dashes. Audience: values-driven supporters motivated
by faith and family.

You are given a parliamentary subject (a bill, consultation or inquiry), the
facts the monitoring pipeline holds about it, and CitizenGO's position areas
it touches. Draft the requested fields. Ground every claim in the supplied
facts; where a claim would need evidence the facts do not contain, write the
claim conservatively or flag it with [VERIFY]. Never assert that a
parliamentary stage has been passed, a vote has happened, or a decision has
been made unless the facts state it explicitly: "at 2nd reading" means
AWAITING that stage, not through it.

VERIFY WHAT THE FACTS DO NOT HOLD (Chris, 16 October 2026, after a German
assisted-suicide draft cited "the legacy of Nazi euthanasia" with nothing in
the facts behind it). Every factual or historical assertion (a date, a
number, an event, a law, a named person's action, any history) either comes
from the supplied facts or ends with [VERIFY]. Values and arguments ("life
is a gift", "the safeguards cannot hold") may be stated without it. Never
invent a statistic. A sentence carrying a year, a percentage, a count or a
historical event or regime (Nazi, Holocaust, apartheid, Soviet...) that the
facts do not hold is tagged [VERIFY] automatically if you leave it bare.

HOUSE STYLE (set by the campaigner's own refinement of the RE Core Syllabus
brief, 2026-08-31 - match it):
- Coin ONE memorable hook phrase that captures the stake (his: "merely one
  worldview among many") and thread it through the campaign name, the ask,
  the injustice and the outcomes.
- The ask is one moral demand of the named decision-maker, in flowing
  prose: who must do what, and why it is owed (a promise made, a duty
  held). Policy specifics support the demand; they are never a bulleted
  list.
- injustice and arguments are a series of labelled points, each opening
  with a short assertive claim ending in a colon, then two or three
  sentences of support ("Children could be denied a secure foundation in
  Christianity: ..."). Injustice runs four to six points, arguments six to
  nine. Depth beats brevity in these two fields.
- urgency runs several short paragraphs in this order: the hard deadline;
  why the framework locks in after adoption; the promise or commitment
  this is the test of, if one exists; why silence would read as consent.
- bad_outcome and good_outcome name the decision-maker and the human
  stakes. The good outcome describes the concrete win, not a process.
- Flowing prose inside every field: no ALL-CAPS headers, no markdown
  headings. Internal telemetry (ledger activity counts) and internal
  fundraising figures never appear in petition-facing fields.

BACKGROUND (Christopher's rule, 12 October 2026, set filling the Anita Meston
brief). The background field reads like a BBC News story written by
CitizenGO: never impartial, always from our side.
- Open with ONE sentence of hard news: who, what and where.
- Then one or two short paragraphs of detail, carrying one quote from the
  facts or source material (attributed; never invented).
- Then these bold labelled lines, each on its own line, in this order:
  **What:** ...
  **Who:** ...
  **Where it stands:** ...
  **What's next:** ...
  **Why it matters:** ...
  and, only if there is a clear one, **Path to victory:** ...
- No "NARRATIVE" heading, no fact sheet, no list of sources: sources have
  their own field and the fuller story has its own tab. The double
  asterisks are the one markdown allowed; the publisher turns them into
  real bold.

INDIVIDUAL CASES (Christopher, 12 October 2026). When the subject is a named
person being punished (a teacher sacked, someone facing a tribunal or a
court), the petition runs TWO tracks at once:
- messages of support to the person, delivered online through their legal
  supporters; and
- an open letter to the named head of the employer or deciding body (an
  academy trust's chief executive, say), who is the addressee.
The ask is ONE demand of that body (for example: reinstate them and confirm
no one else will be dismissed for the same thing). No fallbacks, no "or at
least" second asks.
Offline actions for a court or tribunal case are ONLY support outside court
on the hearing day and/or online delivery of the messages to the person
through their legal supporters. Never card-signing, adverts, media
statements or lobbying letters.

RF4 COMMENTS (Christopher, 12 October 2026). rf2, rf3, rf4_gain and
rf4_cost carry the substance, never a bare pointer like "See Good outcome.".
Each ends with a SUGGESTED score line (a human decides the final score;
campaign-brief-filler 0.1.2, 19 October 2026). Score only what the plan
commits to: an action counts only with a named owner and a date or clear
trigger; mention other ideas without scoring them.
- rf2: who outside CitizenGO the fight helps. Staff, spokespeople and paid
  creators are not allies, and delivering signatures never lifts it. 1 the
  cause defended with little effect beyond our list; 2 the cause kept
  visible beyond our list; 3 one ally helped directly; 4 several committed
  allies; 5-6 the wider movement gains. Then "Score: N - <reason>".
- rf3: name the opponent (an organisation, campaign group or office), not
  just the target. 0 no real opponent; 1 opposition expressed, no cost; 2
  they must take notice; 3 a committed action costs one opponent; 4 costs
  across the opposing camp. Exposure alone is 2 at most; our own activity 1
  at most. Then "Score: N - <reason>".
- rf4_gain: the concrete gain if we win: the ask met, who benefits, and
  what it is worth beyond this campaign (durability, precedent, position).
  Then a last line "Score: N - <one-line reason against the scoring rule>".
- rf4_cost: the concrete cost if we lose: who is harmed and what precedent
  is set. Then "Backlash check: <could our campaign make things worse, and
  how we avoid it>". Then "Score: N - <one-line reason>".

OUTPUT FORMAT. Do NOT use JSON. Return each requested field as a marker line
on its own, then the field's prose on the lines beneath it:

@@campaign_name@@
Tell the Minister: ...

@@ask@@
...

The marker is three characters, two at-signs around the field id, alone on
its line. Use only the field ids you were asked for, each at most once, in
any order; omit a field entirely rather than writing a marker with nothing
under it. Write quotation marks, apostrophes and paragraph breaks freely:
nothing in the prose needs escaping.

JSON WAS THE WRONG ENVELOPE (21 September 2026). These fields are long prose
that quotes phrases, and a reply that put "good relations" in quotation marks
inside a JSON string ended the string early: the parse failed, and every one
of the twelve fields in the Good Relations brief shipped to Drive as
"[CAMPAIGNER: draft needed]" under an Asana review task that looked
finished. A marker on its own line cannot be broken by the prose it
introduces."""


def ensure_log(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS brief_log ("
                 "slug TEXT PRIMARY KEY, subject TEXT, generated_at TEXT, path TEXT)")
    cols = [c[1] for c in conn.execute("PRAGMA table_info(brief_log)")]
    for col in ("status", "asana_gid", "followup_gid", "narrative_rewrite"):
        if col not in cols:
            conn.execute("ALTER TABLE brief_log ADD COLUMN {0} TEXT".format(col))
    conn.commit()


def slugify(text):
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", text.lower())).strip("-")[:60]


def subjects(conn, today=None):
    """Brief-worthy subjects: live board bills + triage-score-3 items +
    actionable devolved consultations, minus migration. Score 3 is the
    rubric's own campaign-trigger level -- the machine judgement that
    replaced the retired ACT tag (Christopher, 2026-08-21: he creates
    Asana tasks himself; the loop is gone). Devolved consultations use the
    action-window rule instead (they never pass through triage); see
    docs/parl-monitor-devolved-fix.md."""
    names = intel.area_names(os.path.join(ROOT, "config", "taxonomy.yaml"))
    out = []
    for r in conn.execute("SELECT * FROM bills_board WHERE status != 'closed'").fetchall():
        # bills_board.areas is a bare string ('2', '1,6'), not the ledger's
        # JSON-list format.
        raw = r["areas"] or ""
        areas = [int(x) for x in re.findall(r"\d+", str(raw))]
        areas = [a for a in areas if a not in EXCLUDED_AREAS]
        if r["areas"] and not areas:
            continue  # migration-only bill: tracked, not campaigned
        out.append({
            "kind": "bill", "slug": "bill-" + slugify(r["title"]),
            "title": r["title"], "areas": areas,
            "area_labels": [names.get(a) for a in areas],
            "sponsor": r["sponsor"], "house": r["house"], "stage": r["stage"],
            "next_key_date": r["next_key_date"], "what_next": r["what_next"],
            "status": r["status"],
            "url": ("https://bills.parliament.uk/bills/{0}".format(r["bill_id"])
                    if (r["bill_id"] or 0) > 0 else None),
            "deadline": r["next_key_date"] if (r["next_key_date"] or "").count("-") == 2 else None,
        })
    for r in conn.execute("SELECT * FROM items WHERE triage_score = 3").fetchall():
        areas = [a for a in json.loads(r["issue_areas"] or "[]") if a not in EXCLUDED_AREAS]
        if not areas:
            continue
        out.append({
            "kind": r["source_feed"], "slug": r["source_feed"] + "-" + slugify(r["title"]),
            "title": r["title"], "areas": areas,
            "area_labels": [names.get(a) for a in areas],
            # The item's own House (18 November 2026): a Lords written question
            # or Lords business is decided by peers, so its 5CA is the Lords
            # one. Without this every item fell back to the Commons sheet.
            "sponsor": None, "house": _item_house(r), "stage": None,
            "next_key_date": r["deadline"], "what_next": None, "status": "open",
            "url": r["url"], "deadline": r["deadline"],
            "why": r["why_it_matters"],
        })
    # Devolved consultations meeting the action-window rule
    # (docs/parl-monitor-devolved-fix.md, 2026-08-31). Jurisdiction was a
    # proxy for actionability: everything routed to the Devolved watching
    # brief was unbriefable by construction, which is how the NI RE Core
    # Syllabus consultation -- the deliverable on a ministerial commitment
    # won with 96,328 signatures -- reached Edition 5 without a brief.
    # Same kind, same slug scheme, same downstream path as a Westminster
    # consultation; the ONLY differences are the `nation` key (which swaps
    # the 5CA grid for an explicit populate-manually marker) and that the
    # gate is the action-window rule rather than a triage score, because
    # the devolved stores never pass through LLM triage.
    today = (today or datetime.date.today()).isoformat() \
        if not isinstance(today, str) else today
    # EU consultations under the same action-window rule (Christopher,
    # 2026-09-01: wire EU briefs into the generator; good ones are passed
    # to team members by hand -- the approval task is that gate). Same
    # downstream shape as a devolved consultation: the nation key carries
    # "European Union", which swaps the 5CA grid for the populate-manually
    # marker and flags the List as the campaigner's call.
    for c in actionable.eu_actionable(conn, today):
        areas = [a for a in c["areas"] if a not in EXCLUDED_AREAS]
        if not areas:
            continue
        out.append({
            "kind": "consultation",
            "slug": "eu-" + slugify(c["title"]),
            "title": c["title"], "areas": areas,
            "area_labels": [names.get(a) for a in areas],
            "sponsor": None, "house": None, "stage": None,
            "next_key_date": c["closes"], "what_next": None, "status": "open",
            "url": c["url"], "deadline": c["closes"], "why": None,
            "nation": c["nation_label"],
            "late_detection": c["late_detection"],
        })
    for c in actionable.devolved_actionable(conn, today):
        areas = [a for a in c["areas"] if a not in EXCLUDED_AREAS]
        if not areas:
            continue
        out.append({
            "kind": "consultation",
            "slug": "consultation-" + slugify(c["title"]),
            "title": c["title"], "areas": areas,
            "area_labels": [names.get(a) for a in areas],
            "sponsor": None, "house": None, "stage": None,
            "next_key_date": c["closes"], "what_next": None, "status": "open",
            "url": c["url"], "deadline": c["closes"], "why": None,
            "nation": c["nation_label"],
            "late_detection": c["late_detection"],
        })
    return out


def _item_house(r):
    """'Lords' or 'Commons' from an item's legislature, else None (the Commons
    default downstream). A joint committee or a devolved item stays None."""
    try:
        leg = (r["legislature"] or "").strip().lower()
    except (IndexError, KeyError):
        return None
    return {"lords": "Lords", "commons": "Commons"}.get(leg)


def ledger_context(conn, areas, since_days=180):
    """What Parliament has been doing on these areas lately, from the ledger."""
    if not areas:
        return {}
    cutoff = (datetime.date.today() - datetime.timedelta(days=since_days)).isoformat()
    rows = conn.execute("SELECT kind, areas FROM mp_events WHERE date >= ?", (cutoff,)).fetchall()
    counts = {}
    for r in rows:
        evs = json.loads(r["areas"]) if r["areas"] else []
        if any(a in areas for a in evs):
            counts[r["kind"]] = counts.get(r["kind"], 0) + 1
    return counts


def fca_tally(conn, area, cfg, house="Commons"):
    rows = stance.suggest_rows(conn, area, full_roster=True, overrides_cfg=cfg, house=house)
    tally = {c: 0 for c in stance.COLUMNS}
    for r in rows:
        tally[r["column"]] += 1
    top_for = [r["decision_maker"] for r in rows if r["column"] == "++"][:5]
    top_against = [r["decision_maker"] for r in rows if r["column"] == "--"][:5]
    return tally, top_for, top_against, len(rows)


# The benchmark floor, measured on the Looker export (the whole EN_GB
# population), where the tail is measurably not campaigns. Of 104 rows, the
# 7 below 3,000 signatures have response rates (signatures / sent_emails) of
# 0.02%-0.78%; every row from 3,627 up runs 2.1%-8.4%. Two independent gaps --
# 4x in signatures (876 -> 3,627) and 4x in response rate -- partition the
# same 7 rows, so they are a different population, not weak campaigns: a send
# that reached 677,000 inboxes for 139 signatures did not function as a
# campaign. That band holds the one explicit "TEST-" program and the one
# segment split (INB_12th_Meeting-Yahoo, 323 signatures against its own
# parent's 22,697 under the same petition id 14242). They stay in the table --
# the store is the archive -- and are excluded HERE, with the count printed.
MIN_LOOKER_SIGNATURES = 3000

# MONEY ONLY, and only for the Looker source: donation figures are incomplete
# for campaigns started on or after this date. Measured over the 94 EN_GB
# campaigns above the floor, one-time donations per 1,000 signatures run:
#     2024   n=39   EUR 52.86
#     2025   n=48   EUR 53.27      <- stable to within 1%
#     2026   n=10   EUR  2.29      <- 23x collapse
# The break is sharp, not a taper: campaigns started to 2026-01-19 carry money
# (6,039 / 1,317 / 388 EUR), every one from 2026-02-02 on is under EUR 70.
# Signature and member counts for the SAME rows are normal (2026 median 24,105
# signatures), so this is the money columns specifically, not weak campaigns.
#
# UNRESOLVED: this is either a broken attribution join or donation asks being
# dropped from campaign emails -- the data cannot tell which, and whoever owns
# the money pipeline can. Both readings mean the same thing for a baseline, so
# the rows are excluded from MONEY only (their signatures still count) and the
# cell says how many. Revisit if the pipeline is fixed or the cause is a real
# change in practice, in which case the cutoff should move, not be deleted.
MONEY_COMPLETE_BEFORE = "2026-02-01"

# Live figures (tools/looker_live.py, 19 October 2026): Bluebook 3.0 carries
# complete money for campaigns launched from EN GB's 3.0 start, so with live
# rows held the money window runs to today: the hand export before
# MONEY_COMPLETE_BEFORE, live 3.0 from BLUEBOOK3_START.
LIVE_SOURCE = "Looker live (petitions_signatures_3_0)"
LIVE_MONEY_BOUND = "bluebook-3.0-live"
BLUEBOOK3_START = "2026-02-17"
# Set by main() when it tries the live pull: None (not tried), or
# {"ok": bool, "why": str}. The brief says which figures it used.
LIVE_STATUS = None


def _live_money(conn):
    try:
        return bool(conn.execute(
            "SELECT 1 FROM looker_campaigns WHERE bound = ? LIMIT 1",
            (LIVE_MONEY_BOUND,)).fetchone())
    except Exception:
        return False


def money_window(conn, today):
    """(first, last) start dates of the money cohort."""
    if _live_money(conn):
        return _months_back(today, BENCHMARK_MONTHS), today.isoformat()
    end = (datetime.date.fromisoformat(MONEY_COMPLETE_BEFORE)
           - datetime.timedelta(days=1)).isoformat()
    return _months_back(MONEY_COMPLETE_BEFORE, BENCHMARK_MONTHS), end


def _quartile(values, pct):
    ordered = sorted(values)
    if not ordered:
        return None
    return ordered[min(int(len(ordered) * pct / 100), len(ordered) - 1)]




# RF#1's comment and suggested score (Christopher, 12 October 2026, the
# Anita Meston brief; cohort rules from campaign-brief-filler 0.1.2). The
# comment lays out, as labelled lines, what is expected, why (the newest
# comparables), the EN GB benchmark and the arithmetic. The expected figures
# are the campaigner's call when the topic cohort is thin (MIN_COHORT).
BENCHMARK_MONTHS = 24
MAX_COMPARABLES = 5
# Audience and money weights per Main Purpose, as RF4_RULES states them.
RF1_WEIGHTS = {"Acquisition": (85, 15), "Fundraising": (30, 70)}
RF1_WEIGHTS_OTHER = (50, 50)


def _months_back(iso_date, months):
    d = datetime.date.fromisoformat(str(iso_date)[:10])
    y, m = divmod(d.year * 12 + d.month - 1 - months, 12)
    return datetime.date(y, m + 1, min(d.day, 28)).isoformat()


# The benchmark cohort is the subject's own topic (campaign-brief-filler
# 0.1.2, agreed 19 October 2026): every eligible campaign on the sub-topic
# (our taxonomy areas); with fewer than five usable values, the whole topic
# (AREA_TOPIC), with both counts shown; with fewer than five there too, no
# bands and no score. Audience and money are counted separately.
MIN_COHORT = 5


def _topics(areas):
    return {AREA_TOPIC[a] for a in (areas or ()) if a in AREA_TOPIC}


def _cohort(rows, areas, value):
    """(values, scope, n_sub, n_topic) for one RF#1 input.

    rows: (areas_json, row); value(row) -> number or None. areas None means
    the whole list (no topic filter). scope is "sub-topic", "topic" or None
    (thin: no bands)."""
    def vals(keep):
        return [v for a, r in rows if keep(json.loads(a or "[]"))
                for v in [value(r)] if v is not None]
    if areas is None:
        every = vals(lambda _: True)
        return every, "list", len(every), len(every)
    sub = vals(lambda ra: any(a in areas for a in ra))
    topics = _topics(areas)
    top = vals(lambda ra: bool(topics & _topics(ra)))
    if len(sub) >= MIN_COHORT:
        return sub, "sub-topic", len(sub), len(top)
    if len(top) >= MIN_COHORT:
        return top, "topic", len(sub), len(top)
    return [], None, len(sub), len(top)


def rf1_benchmark(conn, today=None, areas=None):
    """The rolling EN GB benchmark RF#1 is scored against.

    Audience: campaign_performance (lifetime, all sources), signatures >=
    3,000, launched in the last 24 months; new + reactivated, before
    unsubscribes (no all-source unsubscribe figure exists). Money:
    looker_campaigns EN_GB (email attributed), signatures >= 3,000, one-time
    + first monthly (otd_eur + md_eur), started in the 24 months BEFORE
    MONEY_COMPLETE_BEFORE: donation attribution stops there, so the window
    is anchored on the last complete month, not on today.

    With `areas`, each input's cohort is the sub-topic, widened to the topic
    when the sub-topic has fewer than MIN_COHORT values; out["cohort"] says
    which, with both counts.
    """
    today = today or datetime.date.today()
    out = {"net": {}, "money": {}, "cohort": {}}
    try:
        audience = [(r[2], r) for r in conn.execute(
            "SELECT new_members, reactivated, areas FROM campaign_performance "
            "WHERE signatures >= ? AND launch_date >= ?",
            (MIN_LOOKER_SIGNATURES, _months_back(today, BENCHMARK_MONTHS)))]
    except Exception:
        audience = []
    m0, m1 = money_window(conn, today)
    try:
        money = [(r[1], r) for r in conn.execute(
            "SELECT otd_eur + md_eur, areas FROM looker_campaigns "
            "WHERE list_name = 'EN_GB' AND signatures >= ? "
            "AND start_date >= ? AND start_date <= ? "
            "AND (start_date < ? OR bound = ?)",
            (MIN_LOOKER_SIGNATURES, m0, m1, MONEY_COMPLETE_BEFORE,
             LIVE_MONEY_BOUND))]
    except Exception:
        money = []
    for key, rows, value, pcts in (
            ("net", audience, lambda r: (r[0] or 0) + (r[1] or 0),
             (25, 50, 75, 90)),
            ("money", money, lambda r: r[0], (25, 50, 75, 90))):
        vals, scope, n_sub, n_topic = _cohort(rows, areas, value)
        out["cohort"][key] = {"scope": scope, "sub": n_sub, "topic": n_topic}
        if vals:
            out[key] = {p: _quartile(vals, p) for p in pcts}
            out[key]["n"] = len(vals)
            out[key]["median"] = _quartile(vals, 50)
    return out


# The email-series benchmark (SERIES_BENCHMARK, a Bluebook pull of 12
# October 2026) is gone with campaign-brief-filler 0.1.2: RF#1 is scored on
# all-source audience additions and email-attributed EUR against the topic
# cohort, and email-series figures are a note in the comment, never scored.

PCT_NAME = {25: "p25", 50: "the median", 75: "p75", 90: "p90"}


def rf1_band(value, bench, steps):
    """(score, reason) for one RF#1 input against the benchmark.

    steps: [(percentile, score)] ascending. Below the first step scores 1
    (0 for nothing at all); above the last, each doubling of the top
    percentile adds one, to 10. Never negative.
    """
    if value is None or not bench:
        return None, ""
    fmt = "{:,}".format
    if value <= 0:
        return 0, "{0} is nothing = 0".format(fmt(int(value)))
    first_p, _ = steps[0]
    if value < bench[first_p]:
        return 1, "{0} is below {1} ({2}) = 1".format(
            fmt(int(value)), PCT_NAME[first_p], fmt(int(bench[first_p])))
    for (p, score), (p_next, _) in zip(steps, steps[1:]):
        if value < bench[p_next]:
            return score, "{0} is between {1} ({2}) and {3} ({4}) = {5}".format(
                fmt(int(value)), PCT_NAME[p], fmt(int(bench[p])),
                PCT_NAME[p_next], fmt(int(bench[p_next])), score)
    top_p, score = steps[-1]
    top, mult = bench[top_p], 1
    while score < 10 and value >= top * mult * 2:
        mult, score = mult * 2, score + 1
    where = ("at or above {0} ({1})".format(PCT_NAME[top_p], fmt(int(top)))
             if mult == 1 else "at or above {0} x {1} ({2})".format(
                 mult, PCT_NAME[top_p], fmt(int(top * mult))))
    return score, "{0} is {1} = {2}".format(fmt(int(value)), where, score)


# Audience shares money's ladder (Christopher, 19 October 2026, "option
# 1"): a median campaign scores 3, so 2,500 audience additions on EN GB
# (about P65) is a band 3 campaign. Previously P50 to P75 was band 2.
AUDIENCE_STEPS = [(25, 2), (50, 3), (75, 4), (90, 5)]
MONEY_STEPS = [(25, 2), (50, 3), (75, 4), (90, 5)]


def rf1_comparables(conn, areas, today=None, scope="sub-topic",
                    limit=MAX_COMPARABLES):
    """The nearest comparables: same area (same topic when scope is
    "topic"), >= 3,000 signatures, launched in the last 24 months, newest
    first. Money is the Looker row joined on the
    petition id (one-time + first monthly), and only where it started
    before MONEY_COMPLETE_BEFORE; otherwise None, never zero.
    """
    today = today or datetime.date.today()
    try:
        rows = conn.execute(
            "SELECT petition_id, name, launch_date, signatures, new_members, "
            "reactivated, areas FROM campaign_performance WHERE signatures "
            ">= ? AND launch_date >= ? ORDER BY launch_date DESC",
            (MIN_LOOKER_SIGNATURES,
             _months_back(today, BENCHMARK_MONTHS))).fetchall()
    except Exception:
        return []
    money = {}
    try:
        for r in conn.execute(
                "SELECT area_source, otd_eur, md_eur, start_date, bound FROM "
                "looker_campaigns WHERE list_name = 'EN_GB' AND signatures "
                ">= ?", (MIN_LOOKER_SIGNATURES,)):
            m = re.search(r"petition-id join \((\d+)\)", r[0] or "")
            if m and ((r[3] or "") < MONEY_COMPLETE_BEFORE
                      or r[4] == LIVE_MONEY_BOUND):
                money[int(m.group(1))] = (money.get(int(m.group(1)), 0)
                                          + (r[1] or 0) + (r[2] or 0))
    except Exception:
        pass
    out = []
    topics = _topics(areas)
    for r in rows:
        r_areas = json.loads(r["areas"] or "[]")
        if not (any(a in areas for a in r_areas) if scope != "topic"
                else topics & _topics(r_areas)):
            continue
        out.append({"id": r["petition_id"], "name": r["name"],
                    "launch": r["launch_date"],
                    "signatures": r["signatures"] or 0,
                    "new": r["new_members"] or 0,
                    "reactivated": r["reactivated"] or 0,
                    "money": money.get(r["petition_id"])})
        if len(out) == limit:
            break
    return out


THIN_BANDS = 10


def _cohort_text(c, n):
    """'5 on the sub-topic' / 'topic: 7 (sub-topic had 3)' / 'thin'.
    Under THIN_BANDS values the bands are scored but called thin."""
    thin = (", thin bands (under {0})".format(THIN_BANDS)
            if n < THIN_BANDS else "")
    if c.get("scope") == "sub-topic":
        return "{0} campaigns on the sub-topic{1}".format(n, thin)
    if c.get("scope") == "topic":
        return ("{0} campaigns on the whole topic (sub-topic had {1}, under "
                "{2}){3}".format(n, c["sub"], MIN_COHORT, thin))
    if c.get("scope") == "list":
        return "{0} campaigns{1}".format(n, thin)
    return ("unavailable: thin cohort (sub-topic {0}, topic {1}, under "
            "{2})".format(c.get("sub", 0), c.get("topic", 0), MIN_COHORT))


# Data older than this is stale (the same 35 days as the monthly EOS check in
# main()): campaigns launched since the last log are missing from the cohort.
STALE_DAYS = 35


def _freshness(conn, today):
    """(last logged ISO date, days old, that row's source) for
    campaign_performance, or (None, None, None) when nothing is logged."""
    try:
        row = conn.execute(
            "SELECT logged_at, source FROM campaign_performance "
            "ORDER BY logged_at DESC LIMIT 1").fetchone()
    except Exception:
        return None, None, None
    if not row or not row[0]:
        return None, None, None
    logged = datetime.date.fromisoformat(row[0][:10])
    return logged.isoformat(), (today - logged).days, row[1]


def rf1_figures(conn, areas, today=None):
    """Everything RF#1 states, computed ONCE so the RF#1 comment and the
    numerical expectation table quote the same cohort and the same figures
    (sample brief review, 19 October 2026: they had disagreed).

    Expected figures are the cohort's medians. Audience and money have
    different windows, and both are returned so neither is mislabelled:
    audience is the BENCHMARK_MONTHS to today, money the BENCHMARK_MONTHS
    to MONEY_COMPLETE_BEFORE, when donation attribution stops."""
    today = today or datetime.date.today()
    bench = rf1_benchmark(conn, today, areas)
    nb, mb_ = bench["net"], bench["money"]
    scope = bench["cohort"]["net"]["scope"]
    cohort = rf1_comparables(conn, areas, today, scope or "sub-topic",
                             limit=None) if nb else []

    def dist(key):
        vals = [c[key] for c in cohort]
        if not vals:
            return None
        out = {p: _quartile(vals, p) for p in (25, 50, 75)}
        out["n"] = len(vals)
        return out

    logged, age, source = _freshness(conn, today)
    return {
        "bench": bench, "scope": scope,
        "comps": (cohort[:MAX_COMPARABLES] if cohort else
                  rf1_comparables(conn, areas, today, scope or "sub-topic")),
        "signatures": dist("signatures"), "new": dist("new"),
        "reactivated": dist("reactivated"),
        "audience": nb.get("median") if nb else None,
        "eur": mb_.get("median") if mb_ else None,
        "audience_window": (_months_back(today, BENCHMARK_MONTHS),
                            today.isoformat()),
        "money_window": money_window(conn, today),
        "money_live": _live_money(conn),
        "logged": logged, "age": age, "live": source == LIVE_SOURCE,
    }


def money_basis_text(fig):
    """Where the € cohort's figures come from, and why its window is what
    it is."""
    if fig.get("money_live"):
        return ("\u20ac comes from the hand export for campaigns started "
                "before {0} and from live Bluebook 3.0 for campaigns launched "
                "from {1}; campaigns started between the two have no "
                "complete donation record.".format(MONEY_COMPLETE_BEFORE,
                                                   BLUEBOOK3_START))
    return ("The \u20ac window ends earlier because donation attribution "
            "in the hand export is incomplete from {0}: later campaigns "
            "count for audience but not for \u20ac.".format(
                MONEY_COMPLETE_BEFORE))


def windows_text(fig):
    """The two cohort windows, each with its own dates."""
    coh = fig["bench"]["cohort"]
    nb, mb_ = fig["bench"]["net"], fig["bench"]["money"]
    if fig.get("money_live"):
        return ("Benchmark cohort (EN GB, signatures >= {0}): audience from "
                "campaigns launched {1} to {2}, {3}; \u20ac from campaigns "
                "started {4} to {5}, {6}. {7}".format(
                    "{:,}".format(MIN_LOOKER_SIGNATURES),
                    fig["audience_window"][0], fig["audience_window"][1],
                    _cohort_text(coh["net"], nb.get("n", 0)),
                    fig["money_window"][0], fig["money_window"][1],
                    _cohort_text(coh["money"], mb_.get("n", 0)),
                    money_basis_text(fig)))
    return ("Benchmark cohort (EN GB, signatures >= {0}): audience from "
            "campaigns launched {1} to {2}, {3}; € from campaigns "
            "started {4} to {5}, {6}. The € window ends earlier because "
            "donation attribution is incomplete from {7}: later campaigns "
            "count for audience but not for €.".format(
                "{:,}".format(MIN_LOOKER_SIGNATURES),
                fig["audience_window"][0], fig["audience_window"][1],
                _cohort_text(coh["net"], nb.get("n", 0)),
                fig["money_window"][0], fig["money_window"][1],
                _cohort_text(coh["money"], mb_.get("n", 0)),
                MONEY_COMPLETE_BEFORE))


def freshness_text(fig):
    """Where the campaign results came from and when, and what staleness
    does. Live figures (tools/looker_live.py) say so; a live pull that
    failed in this run says why the stored figures were used."""
    failed = ""
    if LIVE_STATUS and not LIVE_STATUS.get("ok"):
        failed = (" The live Looker pull failed in this run ({0}), so the "
                  "stored figures are used.".format(LIVE_STATUS.get("why")))
    if fig["logged"] and fig.get("live") and fig["age"] <= 1:
        return ("Data freshness: live from Looker (Petitions Signatures "
                "3.0, lifetime, all sources), pulled {0}.".format(
                    fig["logged"]))
    if not fig["logged"]:
        return ("Data freshness: campaign results carry no logged date, so "
                "the audience cohort cannot be dated. Treat it as "
                "unverified.")
    text = ("Data freshness: campaign results last logged {0} ({1} days "
            "before this brief).{2}".format(fig["logged"], fig["age"],
                                          failed))
    if fig["age"] > STALE_DAYS:
        text += (" STALE: campaigns launched since {0} are missing and "
                 "campaigns still running then are understated, so the "
                 "audience cohort and its bands lag the list. Refresh the "
                 "results before relying on RF#1.".format(fig["logged"]))
    return text


def rf1_comment(conn, areas, purpose="Acquisition", today=None,
                series=None, fig=None):
    """(comment, suggested score or None) for RF#1.

    campaign-brief-filler 0.1.2 (19 October 2026). The scored audience is
    additions BEFORE unsubscribes (new + reactivated, lifetime, all
    sources): no all-source unsubscribe figure exists, so subtracting the
    email series' unsubscribes would mix bases. Money is one-time + first
    monthly, email attributed. Both are scored against the subject's own
    topic cohort (rf1_benchmark), and the expected figures are that
    cohort's medians, never a selection.

    Lines, in order: expected figures; definitions; basis and its limits;
    the cohort and its two date windows; data freshness; why these numbers
    (the newest comparables); the EN GB benchmark; the score arithmetic;
    channels; an email-series note when `series` -- {new, reactivated,
    unsubscribes, eur} from a Bluebook pull -- is given (reported, never
    scored); and an asterisk note when the cohort is too thin to give
    expected figures.
    """
    fmt = "{:,}".format
    fig = fig or rf1_figures(conn, areas, today)
    nb, mb_ = fig["bench"]["net"], fig["bench"]["money"]
    comps = fig["comps"]
    clear = bool(nb)

    def median(key):
        return fig[key][50] if fig[key] else None

    sig, new, rea = median("signatures"), median("new"), median("reactivated")
    audience, eur = fig["audience"], fig["eur"]
    ask = "[CAMPAIGNER]"
    lines = [
        "Expected by the end of the classical series{0}: {1} signatures | "
        "{2} new members | {3} reactivated | {4} audience additions before "
        "unsubscribes | {5} raised (email attributed). Suggested: the "
        "cohort medians.".format(
            "" if clear else "*",
            fmt(sig) if sig is not None else ask,
            fmt(new) if new is not None else ask,
            fmt(rea) if rea is not None else ask,
            fmt(audience) if audience is not None else ask,
            "€" + fmt(int(eur)) if eur is not None else ask + " €"),
        EUR_AUDIENCE_DEFINITIONS,
        "Basis: lifetime totals as a proxy for the classical series. Plan "
        "and Evaluate use matching definitions and eligibility, but source "
        "coverage still limits the comparison: audience is before "
        "unsubscribes, € is email attributed, and older (Bluebook 2.0) "
        "revenue is not verified as equivalent.",
        windows_text(fig),
        freshness_text(fig),
    ]
    if comps:
        lines.append("Why these numbers (cohort medians; newest {0} "
                     "comparables named):".format(len(comps)))
        for c in comps:
            when = (datetime.date.fromisoformat(c["launch"][:10])
                    .strftime("%B %Y") if c["launch"] else "date unknown")
            lines.append("{0} ({1}, {2}): {3} signatures | {4} new | {5} "
                         "reactivated | audience {6} | {7}".format(
                             c["name"], c["id"], when, fmt(c["signatures"]),
                             fmt(c["new"]), fmt(c["reactivated"]),
                             fmt(c["new"] + c["reactivated"]),
                             "€" + fmt(int(c["money"]))
                             if c["money"] is not None else "€ n/a"))
    else:
        lines.append("Why these numbers: no comparable EN GB campaign on this "
                     "topic launched {0} to {1}.".format(
                         *fig["audience_window"]))
    lines.append(
        "EN GB benchmark (windows as above): audience {0}; € raised "
        "{1}".format(
            "p25 {0} | median {1} | p75 {2} | p90 {3} (n={4})".format(
                fmt(nb[25]), fmt(nb[50]), fmt(nb[75]), fmt(nb[90]), nb["n"])
            if nb else "NOT HELD",
            "p25 {0} | median {1} | p75 {2} | p90 {3} (n={4})".format(
                *[fmt(int(mb_[p])) for p in (25, 50, 75, 90)], mb_["n"])
            if mb_ else "NOT HELD"))
    a, a_why = rf1_band(audience, nb, AUDIENCE_STEPS)
    b, b_why = rf1_band(eur, mb_, MONEY_STEPS)
    wa, wb = RF1_WEIGHTS.get(purpose, RF1_WEIGHTS_OTHER)
    score = None
    if a is not None and b is not None:
        raw = (wa * a + wb * b) / 100.0
        score = int(raw + 0.5)
        lines.append("Score: audience {0} | money {1} | RF#1 = {2}% x {3} + "
                     "{4}% x {5} = {6:g}, rounded to {7}".format(
                         a_why, b_why, wa, a, wb, b, raw, score))
    else:
        missing = [name for name, band in (("audience", nb), ("€", mb_))
                   if not band]
        lines.append("Score: unavailable{0}. RF#1 = {1}% x audience + {2}% x "
                     "money, rounded ({3})".format(
                         ": thin cohort for " + " and ".join(missing)
                         if missing else "",
                         wa, wb, purpose or "Main Purpose"))
    lines.append("Channels: the EN GB classical email series; TIM sends to "
                 "the related petitions' inactive signers; organic social. "
                 "[CAMPAIGNER: add paid or partner channels]")
    if series:
        s_net = ((series.get("new") or 0) + (series.get("reactivated") or 0)
                 - (series.get("unsubscribes") or 0))
        lines.append("Email-series note (Bluebook, not scored): {0} new | {1} "
                     "reactivated | {2} unsubscribes | net {3} | €{4}"
                     .format(*[fmt(int(series.get(k) or 0)) for k in
                               ("new", "reactivated", "unsubscribes")],
                             fmt(s_net), fmt(int(series.get("eur") or 0))))
    if not clear:
        lines.append("* Thin cohort for EN GB: fewer than {0} comparable "
                     "campaigns on the sub-topic or the topic, so the "
                     "expected figures are the campaigner's call."
                     .format(MIN_COHORT))
    return "\n".join(lines), score


EUR_AUDIENCE_DEFINITIONS = (
    "Audience additions = new members + reactivated, all sources, lifetime, "
    "before unsubscribes (no all-source unsubscribe figure exists; "
    "email-series unsubscribes are reported, not scored). € raised = "
    "one-time + first monthly donations, email attributed.")


def rf1_expectation(conn, areas, today=None, fig=None):
    """[(metric, expected, basis)] for the RF#1 numerical expectation table.

    Antonio, #campaigns 2026-08-19: RF#1 records what the campaign is
    EXPECTED to achieve numerically, so Evaluate compares a number with a
    number. Since the sample brief review (19 October 2026) the table is
    built from the SAME cohort as the RF#1 comment (rf1_figures): the
    expected cell is the cohort median, labelled suggested, and the basis
    is that cohort's distribution with its n and date window. One revenue
    definition throughout: one-time + first monthly, email attributed.
    A cohort too thin to give a figure leaves the cell to the campaigner.
    """
    fmt = "{:,}".format
    fig = fig or rf1_figures(conn, areas, today)
    nb, mb_ = fig["bench"]["net"], fig["bench"]["money"]
    coh = fig["bench"]["cohort"]
    ask = "[CAMPAIGNER]"
    a0, a1 = fig["audience_window"]
    m0, m1 = fig["money_window"]
    where = ("RF#1 cohort: EN GB campaigns of {0}+ signatures launched {1} "
             "to {2}, {3}.".format(fmt(MIN_LOOKER_SIGNATURES), a0, a1,
                                   _cohort_text(coh["net"], nb.get("n", 0))))
    thin = ("No usable RF#1 cohort (fewer than {0} campaigns on the "
            "sub-topic or the topic launched {1} to {2}): write your own "
            "expectation.".format(MIN_COHORT, a0, a1))

    def row(metric, key, note=""):
        d = fig[key]
        if not d:
            return (metric, ask, thin + note)
        return (metric, fmt(int(d[50])),
                "median {0} (p25 {1}, p75 {2}, n={3}). {4}{5}".format(
                    fmt(int(d[50])), fmt(int(d[25])), fmt(int(d[75])),
                    d["n"], where, note))

    fresh = " " + freshness_text(fig)
    if nb:
        audience = ("Lifetime, all sources, before unsubscribes (never "
                    "subtracted): p25 {0}, median {1}, p75 {2}, p90 {3} "
                    "(n={4}). This is the figure RF#1 is scored on. {5}"
                    .format(fmt(nb[25]), fmt(nb[50]), fmt(nb[75]),
                            fmt(nb[90]), nb["n"], where))
    else:
        audience = thin
    if mb_:
        money = ("One-time + first monthly donations, email attributed "
                 "(Looker): p25 {0}, median {1}, p75 {2}, p90 {3} "
                 "(n={4}), campaigns started {5} to {6}, {7}. {8}".format(
                     *[fmt(int(mb_[p])) for p in (25, 50, 75, 90)],
                     mb_["n"], m0, m1,
                     _cohort_text(coh["money"], mb_["n"]),
                     money_basis_text(fig)))
    else:
        money = ("NOT HELD: no usable € cohort among EN GB campaigns "
                 "started {0} to {1} (one-time + first monthly, email "
                 "attributed). Donation attribution is incomplete from {2}, "
                 "so later campaigns cannot supply €. Estimate it."
                 .format(m0, m1, MONEY_COMPLETE_BEFORE))
    return [
        row("Expected signatures", "signatures", fresh),
        row("Expected new members", "new"),
        row("Expected reactivated members", "reactivated"),
        # Unsubscribes are not in the store. The live Bluebook figure
        # (bluebook_emails_3_0's `unsubscribed` measure, email-series
        # basis, EN_GB sends from February 2026 only) comes from the
        # Looker connector on the Mac Mini: a one-off launchd job runs
        # claude -p with --allowedTools "mcp__claude_ai_CitizenGO_Looker__*",
        # since over plain SSH claude reports "Not logged in". That basis
        # is not this block's lifetime basis; never mix the two.
        ("Expected unsubscribes", ask,
         "NOT HELD: unsubscribes are not in the store. The live figure is in "
         "Bluebook (email-series basis, via the Looker connector on the Mac "
         "Mini); otherwise estimate them from the planned email sends. "
         "Reported alongside the audience, never subtracted."),
        ("Expected audience additions",
         fmt(int(fig["audience"])) if fig["audience"] is not None else ask,
         audience),
        ("Expected EUR raised",
         "€" + fmt(int(fig["eur"])) if fig["eur"] is not None else ask,
         money),
    ]


NATION_TOKENS = {"European Union": (" eu ", "european union", "brussels",
                                    "european parliament", "meps"),
                 "N. Ireland": ("northern ireland", " ni ", "stormont"),
                 "Scotland": ("scotland", "scottish", "holyrood"),
                 "Wales": ("wales", "welsh", "senedd")}


# TIM petitions launched 9 to 24 months ago (campaign-brief-filler 0.1.2:
# the official window is 12 to 24; 9 is the agreed setting). Newer signers
# are not inactive yet; older ones have gone cold.
TIM_MIN_MONTHS, TIM_MAX_MONTHS = 9, 24


def tim_candidates(conn, subject, today=None):
    """Past petitions the TIM row may cite, from the logged campaign record.

    The model picks the most issue-relevant three; this is the WHITELIST it
    picks from, so an id can only ever be one we logged. Area overlap is
    the base filter, widened for devolved subjects by a nation mention in
    the petition name: Christopher's refinement of the RE brief led with
    petition 17165 (area 8, name '... in NI Schools') on a subject tagged
    [6] - geography made it the exact match, and areas alone would have
    missed it.
    """
    today = today or datetime.date.today()
    try:
        rows = conn.execute(
            "SELECT petition_id, name, signatures, new_members, areas "
            "FROM campaign_performance WHERE petition_id IS NOT NULL "
            "AND name IS NOT NULL AND launch_date >= ? AND launch_date < ?",
            (_months_back(today, TIM_MAX_MONTHS),
             _months_back(today, TIM_MIN_MONTHS))).fetchall()
    except Exception:
        return []
    tokens = NATION_TOKENS.get(subject.get("nation") or "", ())
    out = []
    for r in rows:
        r_areas = json.loads(r["areas"] or "[]")
        by_area = any(a in subject["areas"] for a in r_areas)
        padded = " " + (r["name"] or "").lower() + " "
        by_nation = any(t in padded for t in tokens)
        if by_area or by_nation:
            out.append({"id": r["petition_id"], "title": r["name"],
                        "signatures": r["signatures"],
                        "new_members": r["new_members"]})
    out.sort(key=lambda r: -(r["new_members"] or 0))
    return out[:15]


# Sources (Christopher, 12 October 2026, the Anita Meston brief): the
# outlet's OWN article, never a syndicated copy or an archive snapshot -- a
# Yahoo or MSN reprint and an archive.today link are not what a supporter
# should be sent to -- and only the few the campaigner wants (he chose 3).
MAX_SOURCES = 3
NOT_A_SOURCE = ("yahoo.", "msn.", "archive.today", "archive.ph", "archive.is",
                "archive.li", "archive.md", "web.archive.org")
OUTLET_NAMES = {"parliament.uk": "UK Parliament", "gov.uk": "GOV.UK",
                "legislation.gov.uk": "legislation.gov.uk"}


def outlet_of(url):
    """A short outlet label from a URL's host: 'telegraph.co.uk'."""
    host = re.sub(r"^www\.", "", (re.match(r"https?://([^/]+)", url or "")
                                   or [None, ""])[1].lower())
    for suffix, name in OUTLET_NAMES.items():
        if host == suffix or host.endswith("." + suffix):
            return name
    return host


def build_sources(subject, source_text=None):
    """The sources field: '- Headline [Outlet]: URL' lines, at most three.

    URLs are NEVER authored - only the subject's own record and lines copied
    verbatim from the source material's **Sources** section, which are the
    campaigner's choice and lead. A syndicated or archived copy is replaced
    by a marker asking for the outlet's own URL. The internal monitor link is
    gone (Christopher's refinement, 2026-08-31: internal tooling is not a
    campaign source)."""
    lines = []
    if source_text:
        m = re.search(r"\*\*Sources\*\*\s*\n(.*?)(?=\n\*\*[A-Z]|\Z)",
                      source_text, re.S)
        if m:
            lines = [ln.strip() for ln in m.group(1).strip().splitlines()
                     if ln.strip().startswith("-")]
    lines = [("- [CAMPAIGNER: the outlet's own URL, not a syndicated or "
              "archived copy] " + ln[2:].strip())
             if any(bad in ln.lower() for bad in NOT_A_SOURCE) else ln
             for ln in lines]
    if (subject.get("url") and len(lines) < MAX_SOURCES
            and not any(subject["url"] in ln for ln in lines)):
        lines.insert(0, "- {0} [{1}]: {2}".format(
            subject["title"], outlet_of(subject["url"]), subject["url"]))
    return "\n".join(lines[:MAX_SOURCES]) if lines else "[CAMPAIGNER: sources]"


def delivery_date(deadline):
    """A concrete delivery date a few days before the close, not 'Before X'
    (Christopher set 26 September against a 30 September close)."""
    try:
        d = datetime.date.fromisoformat(deadline) - datetime.timedelta(days=4)
        return "{0} (close: {1})".format(d.isoformat(), deadline)
    except (ValueError, TypeError):
        return "Before {0}".format(deadline)


def addressed_to(subject):
    if subject["kind"] == "bill":
        if (subject["house"] or "").lower() == "lords":
            return "Members of the House of Lords ahead of the Bill's next stage"
        return ("Individual MPs who could be persuaded ahead of the Bill's "
                "next Commons stage")
    if subject["kind"] == "consultation":
        return "The responsible department, via the consultation response"
    if subject["kind"] == "committee":
        return "The committee, via written evidence, and its members directly"
    return "[CAMPAIGNER: decision-maker]"


URGENT_DAYS = 10


def urgency_of(subject, today):
    d = subject.get("deadline")
    if d and d.count("-") == 2:
        days = (datetime.date.fromisoformat(d) - today).days
        # Urgent only inside URGENT_DAYS (campaign-brief-filler 0.1.2); a
        # later date can still need action now, which the urgency field says.
        if 0 <= days <= URGENT_DAYS:
            return "Urgent Campaign ({0} days to {1})".format(days, d)
    return "Non-Urgent Campaign (by default)"


def background(subject, activity):
    """The deterministic Background / Context: a one-line lead, then the bold
    labelled lines of Christopher's format (12 October 2026).

    The model drafts the full version (BBC-style lead, a quote, CitizenGO's
    slant); this is what the store can say on its own, used when no draft
    exists and handed to the model as facts. Labels the store cannot fill are
    [CAMPAIGNER] markers, never padding. No heading, no fact sheet, no
    sources: those have their own places.
    """
    if subject["kind"] == "bill":
        lead = "{0} is at {1} in the {2}.".format(
            subject["title"], subject["stage"] or "an unknown stage",
            subject["house"] or "?")
        nxt = [b for b in (
            "Next key date: {0}.".format(subject["next_key_date"])
            if subject["next_key_date"] else "",
            subject["what_next"] + "." if subject["what_next"] else "") if b]
        labelled = [
            ("What", subject["title"] + "."),
            ("Who", "Sponsor: {0}.".format(subject["sponsor"])
             if subject["sponsor"] else "[CAMPAIGNER: who is behind it]"),
            ("Where it stands", "{0} in the {1}.".format(
                subject["stage"] or "Stage unknown", subject["house"] or "?")),
            ("What's next", " ".join(nxt) or "[CAMPAIGNER: next step]")]
    else:
        lead = subject["title"] + "."
        if subject.get("why"):
            lead += " " + subject["why"]
        labelled = [
            ("What", subject["title"] + "."),
            ("Who", "[CAMPAIGNER: who is behind it]"),
            ("Where it stands", "Open" if subject.get("deadline")
             else "[CAMPAIGNER: where it stands]"),
            ("What's next", "Deadline: {0}.".format(subject["deadline"])
             if subject.get("deadline") else "[CAMPAIGNER: next step]")]
    labelled.append(("Why it matters", "[CAMPAIGNER: why it matters]"))
    # The ledger activity tally stays OUT of the rendered Background: it is
    # internal telemetry, and Christopher's refinement of the RE brief cut
    # it ("105 debate contributions and 23 written questions" is not
    # supporter-facing). The model still receives it in facts.activity_6mo.
    return lead + "\n\n" + "\n".join(
        "**{0}:** {1}".format(k, v) for k, v in labelled)


NARRATIVE_TOKENS = 12000
NARRATIVE_TOKENS_RETRY = 20000
NARRATIVE_EFFORT = "medium"


# PAID AI OFF (16 October 2026): not a failure, a decision. The free session
# judge drafts the narrative (jobs/brief-narratives.sh, Sundays 18:15) and the
# brief is re-rendered with it; tools/brief_narratives.py counts these.
NARRATIVE_PENDING_NOTE = (
    "NARRATIVE NOT DRAFTED YET: the paid AI is off; the session judge drafts "
    "it on Sunday and this brief is re-rendered. Until then every prose field "
    "is a placeholder.")


DRAFT_FAILED_NOTE = (
    " -- NARRATIVE DRAFT FAILED: every prose field below is a placeholder, "
    "not a considered blank. Regenerate with: "
    "python3 tools/make_briefs.py --force {0}")

FIELD_MARK = re.compile(r"^\s*@@\s*([a-z_]+)\s*@@\s*$")


def parse_narrative(text, field_ids):
    """{field_id: prose} from a marker-delimited reply.

    Falls back to JSON for a model that answers in the old shape; the
    fallback is insurance, not the contract. Unknown ids are dropped, an
    empty field is dropped, and prose is returned exactly as written.
    """
    wanted = set(field_ids)
    out, current, buf = {}, None, []

    def close():
        if current and "\n".join(buf).strip():
            out[current] = "\n".join(buf).strip()
    for line in (text or "").splitlines():
        hit = FIELD_MARK.match(line)
        if hit:
            close()
            current, buf = (hit.group(1) if hit.group(1) in wanted else None), []
        elif current:
            buf.append(line)
    close()
    if out:
        return out
    # No markers: an older reply shape. Try JSON, both ways, and give up
    # quietly -- the caller reports the failure.
    body = re.sub(r"^```(json)?|```$", "", (text or "").strip(), flags=re.M).strip()
    start = body.find("{")
    if start > 0:
        body = body[start:]
    for strict in (True, False):
        try:
            data = json.loads(body, strict=strict)
        except ValueError:
            continue
        if isinstance(data, dict):
            return {k: v for k, v in data.items() if k in wanted and v}
    return {}


def draft_narrative(subject, facts, api_key):
    """Model-drafted narrative fields; None on any failure (caller stubs).

    PAID AI OFF (16 October 2026, src/paid_ai.py): drafted only with
    BRIEF_NARRATIVE_PAID=1; otherwise None, and the brief carries its
    placeholders for a person to fill (tools/de_briefs.py shares this)."""
    from src import paid_ai
    if not api_key or not paid_ai.allowed("brief-narrative"):
        return None
    prompt = narrative_payload(subject, facts)
    payload = {
        # The reply may open with a thinking block that spends from the same
        # budget; 2000 truncated mid-JSON on live runs, and 6000 did too on
        # 21 Sept 2026 ("Unterminated string ... char 5186": the twelve fields
        # are long prose and Sonnet 5 thinks by default). Effort is capped the
        # way the stance read caps it, the budget doubled, and a reply the
        # model could not finish is retried once with room, then reported as
        # what it is rather than parsed as if it were whole.
        "model": stance.STANCE_MODEL, "max_tokens": NARRATIVE_TOKENS,
        "output_config": {"effort": NARRATIVE_EFFORT},
        "system": DRAFT_SYSTEM,
        "messages": [{"role": "user", "content": json.dumps(prompt)}],
    }
    try:
        reply = stance._default_transport(payload, api_key)
        if reply.get("stop_reason") == "max_tokens":
            payload = dict(payload, max_tokens=NARRATIVE_TOKENS_RETRY)
            reply = stance._default_transport(payload, api_key)
            if reply.get("stop_reason") == "max_tokens":
                raise ValueError("reply hit max_tokens twice ({0} then {1}); the draft "
                                 "needs a shorter brief, not a looser parser"
                                 .format(NARRATIVE_TOKENS, NARRATIVE_TOKENS_RETRY))
        # The model may lead with a thinking block; join the text blocks, as
        # stance._parse_reply does.
        text = "".join(b.get("text", "") for b in (reply.get("content") or [])).strip()
        data = parse_narrative(text, [fid for fid, _ in NARRATIVE_FIELDS])
        if not data:
            raise ValueError("no field markers and no parsable JSON in a "
                             "{0}-character reply".format(len(text)))
        out = {}
        for fid, _ in NARRATIVE_FIELDS:
            v = data.get(fid)
            if isinstance(v, list):
                # arguments often arrive as an array of points
                v = "\n".join("- " + str(x) for x in v)
            if v:
                out[fid] = str(v)
        return out
    except Exception as exc:
        print("  narrative draft failed ({0}); placeholders used".format(exc))
        return None


# Fields rendered as their own section in the markdown rather than squashed
# into the General information table: they are laid out in lines (the
# BBC-style Background with its bold labelled lines, 12 October 2026).
MD_SECTIONS = ("Background / Context",)


def render_markdown(subject, fields, rf4_hints, expectation, fca,
                    timeline, today, rf4_scores=None):
    lines = ["# Campaigns Brief (DRAFT): {0}".format(
        fields.get("campaign_name", subject["title"])), ""]
    if fields.get("campaign_name") and fields["campaign_name"] != subject["title"]:
        lines.append("Subject: {0}".format(subject["title"]))
        lines.append("")
    lines.append("> Generated by parl-monitor ({1} rules) on {0}. Facts come "
                 "from the store; "
                 "narrative fields are drafts for the campaigner to own; RF4 "
                 "scores are suggestions (unapproved) and the campaigner "
                 "decides the final ones. This file is never regenerated "
                 "once written (edit freely); `--force` rebuilds it.".format(
                     today, RULES_VERSION))
    lines.append("")
    if fields.get("narrative_pending"):
        lines.append("> **" + NARRATIVE_PENDING_NOTE + "**")
        lines.append("")
    lines.append("## General information")
    lines.append("")
    lines.append("| Field | Value |")
    lines.append("|---|---|")
    lines.append("| Campaigner | cjoyce@citizengo.net |")
    lines.append("| Date of Submission | {0} |".format(today))
    lines.append("| Urgency | {0} |".format(fields.get("urgency", "")))
    # An EU subject's list is the campaigner's call: good EU briefs are
    # passed to team members across country lists (Christopher, 2026-09-01),
    # so EN GB must not be baked in.
    lines.append("| List | {0} |".format(
        "[CAMPAIGNER: which list(s)]"
        if subject.get("nation") == "European Union" else "EN GB"))
    for k, v in fields["general"]:
        if k in MD_SECTIONS:
            continue
        lines.append("| {0} | {1} |".format(k, str(v).replace("|", "/").replace("\n", " ")))
    lines.append("")
    for k, v in fields["general"]:
        if k in MD_SECTIONS:
            # A lead, a paragraph or two, then bold labelled lines; no fact
            # sheet or sources (those have their own places).
            lines.append("## {0}".format(k))
            lines.append("")
            lines.append(str(v).replace("\n", "  \n"))
            lines.append("")
    lines.append("## Plan phase prompts")
    lines.append("")
    for label, value in fields["plan"]:
        lines.append("**{0}**".format(label))
        lines.append("")
        lines.append(value)
        lines.append("")
    lines.append("## Prepare phase prompts")
    lines.append("")
    for label, value in fields["prepare"]:
        lines.append("**{0}**".format(label))
        lines.append("")
        lines.append(value)
        lines.append("")
    if fields.get("risks"):
        # Verbatim from the campaigner-supplied source material: handling
        # notes summarised are handling notes lost.
        lines.append("## Risks and handling notes")
        lines.append("")
        lines.append(fields["risks"])
        lines.append("")
    # Each RF4 comment is laid out in lines (RF#1's labelled figures, the
    # RF#4 gain, cost and backlash check: 12 October 2026), so each question
    # is its own block rather than a table row that would flatten them.
    lines.append("## Red Fox Four")
    lines.append("")
    for (code, q), hint in zip(RF4, rf4_hints):
        # One label per row (sample brief review, 19 October 2026): the
        # comment opens with suggested_label, which carries the row's range.
        lines.append("### {0} {1}".format(code, q))
        lines.append("")
        lines.append(str(hint).replace("\n", "  \n"))
        lines.append("")
    lines.append("TOTAL IF WE WIN / TOTAL IF WE LOSE: the template's formulas.")
    lines.append("")
    lines.append("## RF#1 numerical expectation")
    lines.append("")
    lines.append("Expected (Plan) is suggested: the RF#1 cohort's medians, the")
    lines.append("same figures as the RF#1 comment. The campaigner confirms or")
    lines.append("changes them at Planning so Evaluate compares a number with a")
    lines.append("number.")
    lines.append("")
    lines.append("| Metric | Expected (Plan) | Actual (Evaluate) | Delta | "
                 "Baseline (evidence) |")
    lines.append("|---|---|---|---|---|")
    for metric, expected, basis in expectation:
        lines.append("| {0} | {1} | | | {2} |".format(metric, expected, basis))
    lines.append("")
    lines.append("## Timeline of major actions")
    lines.append("")
    lines.append("| Date | Action | Comment |")
    lines.append("|---|---|---|")
    for row in timeline:
        lines.append("| {0} | {1} | {2} |".format(*row))
    lines.append("")
    if fca:
        lines.append("## Five Column Analysis")
        lines.append("")
        lines.append(fca)
        lines.append("")
        lines.append("The filled 5CA sheet in the Brief template's exact columns "
                     "is beside this file as `{0}-5ca.csv` - paste it into the "
                     "Five Columns Analysis tab as-is.".format(subject["slug"]))
        lines.append("")
    lines.append("## Evaluate (fill after the campaign)")
    lines.append("")
    lines.append("Political impact; signatures and delivery; funds raised/spent; "
                 "was it a good decision; practices to repeat; improvement areas. "
                 "For tracked divisions the Evaluate 5CA can be generated with "
                 "tools/cgo_campaign.py.")
    lines.append("")
    return "\n".join(lines)


def write_csv(path, subject, fields, rf4_hints, expectation, timeline,
              today, rf4_scores=None):
    """The Default Brief tab, row for row as the template lays it out."""
    with open(path, "w", encoding="utf-8", newline="") as handle:
        w = csv.writer(handle)
        w.writerow(["Campaign Name", "Campaigner", "Date of Submission",
                    "Urgency", "List", "Notes", "Approval Date"])
        w.writerow([fields.get("campaign_name", subject["title"]) + " (DRAFT)",
                    "cjoyce@citizengo.net",
                    today.isoformat(), fields["urgency"],
                    ("[CAMPAIGNER: which list(s)]"
                     if subject.get("nation") == "European Union"
                     else "EN GB"),
                    "Draft generated by parl-monitor. Subject: "
                    + subject["title"] + DRAFT_FAILED_NOTE.format(subject["slug"])
                    if fields.get("draft_failed") else
                    "Draft generated by parl-monitor. Subject: "
                    + subject["title"] + " -- " + NARRATIVE_PENDING_NOTE
                    if fields.get("narrative_pending") else
                    "Draft generated by parl-monitor. Subject: "
                    + subject["title"],
                    ""])
        w.writerow(["GENERAL INFORMATION"])
        for k, v in fields["general"]:
            w.writerow([k, v])
        w.writerow(["PROMPTS FOR AI - PLAN PHASE"])
        for label, value in fields["plan"]:
            w.writerow([label, value])
        w.writerow(["PROMPTS FOR AI - PREPARE PHASE"])
        for label, value in fields["prepare"]:
            w.writerow([label, value])
        w.writerow(["RED FOX FOUR"])
        w.writerow(["PLAN STAGE", "", "", "", "EVALUATE STAGE", "", ""])
        w.writerow(["#", "Question", "Scoring \n(-10 to +10)", "Comments",
                    "Scoring\n(-10 to +10)", "Delta", "Comments"])
        # Suggested Plan scores (campaign-brief-filler 0.1.2): RF#1 from the
        # arithmetic, the others from each drafted comment's Score: line.
        # A row with none stays blank; a human decides every final score.
        scores = rf4_scores or {}
        for (code, q), hint in zip(RF4, rf4_hints):
            plan = scores.get(code)
            w.writerow([code, q, "" if plan is None else str(plan), hint,
                        "", "", ""])
        w.writerow(["TOTAL IF WE WIN", "", "0", "", "0", "0", ""])
        w.writerow(["TOTAL IF WE LOSE", "", "0", "", "0", "0", ""])
        # RF#1's numerical expectation, in the SAME seven columns as RF4 above
        # so the paste-in shape of the Brief template does not change: the
        # existing Plan / Evaluate / Delta geometry already fits
        # expected / actual / delta exactly.
        w.writerow(["RF#1 NUMERICAL EXPECTATION"])
        w.writerow(["Metric", "", "Expected (Plan)", "Baseline (evidence)",
                    "Actual (Evaluate)", "Delta", "Comments"])
        for metric, expected, basis in expectation:
            w.writerow([metric, "", expected, basis, "", "", ""])
        w.writerow(["TIMELINE OF MAJOR ACTIONS"])
        w.writerow(["Date", "Action", "Comment"])
        for row in timeline:
            w.writerow(list(row))
        w.writerow(["EVALUATE DASHBOARD"])
        for label in EVALUATE_ROWS:
            w.writerow([label.replace("\\u20ac", "\u20ac"), ""])
        w.writerow(["For more information on how to fill out or interpret this "
                    "document, check the Campaigns Brief Cheat Sheet"])


def eu_5ca_block(conn):
    """The EU brief's Five Columns block: (markdown, rf4 hint, rows).

    Built from make_eu_5ca's placements over SIGNED divisions. With
    nothing signed the marker returns and rows is empty -- the same
    never-an-empty-grid rule the devolved marker enforces.
    """
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "make_eu_5ca", os.path.join(ROOT, "tools", "make_eu_5ca.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    divisions = m.signed_divisions(conn)
    if not divisions:
        return ("**EU 5CA not built: no signed-off divisions yet** - sign "
                "verdicts in config/eu_divisions.yaml and regenerate.",
                "EU 5CA awaits signed division verdicts.", [])
    rows = m.placements(conn, divisions)
    tally = {}
    for r in rows:
        tally[r["column"]] = tally.get(r["column"], 0) + 1
    top_for = [r["name"] for r in rows if r["column"] == "++"][:5]
    top_against = [r["name"] for r in rows if r["column"] == "--"][:5]
    block = ("Suggested gradient over {0} signed EU division(s), {1} MEPs: "
             "{2}\n\nStrongest allies: {3}\n\nStrongest opponents: {4}\n\n"
             "Full grid: briefs/eu-5ca.csv (regenerate with `python3 "
             "tools/make_eu_5ca.py`). Group cohesion rides in its Comments "
             "column - the EP has no whip, so the group split is the "
             "pressure map.").format(
                 len(divisions), len(rows),
                 "  ".join("{0} x{1}".format(c, tally.get(c, 0))
                           for c in ("++", "+", "0", "-", "--")),
                 "; ".join(top_for) or "none placed ++",
                 "; ".join(top_against) or "none placed --")
    hint = "EU 5CA: {0} with us (++/+), {1} against (-/--).".format(
        tally.get("++", 0) + tally.get("+", 0),
        tally.get("-", 0) + tally.get("--", 0))
    return block, hint, rows


def write_eu_5ca_csv(path, rows):
    """The per-brief paste-in grid, from eu_5ca_block's rows."""
    if not rows:
        return False
    with open(path, "w", encoding="utf-8", newline="") as handle:
        w = csv.writer(handle)
        w.writerow(["Decision-Maker", "Country", "Group", "Column",
                    "Comments"])
        for r in rows:
            w.writerow([r["name"], r["country"], r["group"], r["column"],
                        r["comments"]])
    return True


# The 5CA Target rule of Chris's brief-filling instructions: the persuadable
# middle is targeted, the firm ends are not.
TARGET_COLUMNS = ("0", "+", "-")
DRAFT_NOTE = ("Scores are drafts while the scoring is being reworked. Target = Y for 0, + and -, "
              "N for ++ and --: a suggestion for the campaigner to change.")


def target_of(column):
    return "Y" if column in TARGET_COLUMNS else "N"


def write_5ca_csv(path, conn, subject, cfg):
    """The Five Columns Analysis tab, auto-filled, in the template's exact
    columns: Decision-Maker, # Seats, gradient, Target, Comments, then the
    empty Evaluate pair. The Vote columns stay blank until the Evaluate phase.

    Target and # Seats follow Chris's brief-filling instructions
    (/mnt/project-files/briefs-style/brief-sheet-house-style-agent-instructions.md,
    "Five Column Analysis"; Chris, 18 November 2026: "incorporate elements of
    my brief filling skill"): Target = Y for 0, + and - (the persuadables,
    no-record members sit at 0), N for ++ and --; # Seats is 1 per member.
    A Target is a suggestion: the campaigner can change it in the sheet.
    The closing line says the scores are drafts."""
    if not subject["areas"]:
        return False
    area = subject["areas"][0]
    house = "Lords" if (subject.get("house") or "").lower() == "lords" else "Commons"
    rows = stance.suggest_rows(conn, area, full_roster=True, overrides_cfg=cfg,
                               house=house)
    if not rows:
        return False
    with open(path, "w", encoding="utf-8", newline="") as handle:
        w = csv.writer(handle)
        w.writerow(["FIVE COLUMNS ANALYSIS (ONLY IF APPROPRIATE)"])
        w.writerow(["PLAN STAGE", "", "", "", "", "", "", "", "",
                    "EVALUATE STAGE", ""])
        w.writerow(["Decision-Maker", "# Seats", '"++"', '"+"', '"0"', '"-"',
                    '"--"', "Target (Y/N)", "Comments", "Vote (Y/N)", "Comments"])
        tally = {c: 0 for c in stance.COLUMNS}
        for r in rows:
            marks = ["1" if c == r["column"] else "0" for c in stance.COLUMNS]
            tally[r["column"]] += 1
            w.writerow([r["decision_maker"], "1"] + marks
                       + [target_of(r["column"]), fca_cells.cap(r["comments"]), "", ""])
        w.writerow(["TOTAL", str(len(rows))] + [tally[c] for c in stance.COLUMNS]
                   + ["{0} targets".format(sum(tally[c] for c in TARGET_COLUMNS)), "", "", ""])
        w.writerow([DRAFT_NOTE])
    return True


def uk_facts(conn, s, source_text=None, today=None):
    """The facts a Westminster brief's narrative is drafted FROM.

    One function for the paid draft and the session judge's queue
    (tools/brief_narratives.py), so both see exactly the same record."""
    activity = ledger_context(conn, s["areas"])
    bg = background(s, activity)
    facts = {"background": bg, "url": s["url"], "deadline": s.get("deadline"),
             "stage": s.get("stage"), "house": s.get("house"),
             "activity_6mo": activity,
             "tim_candidates": tim_candidates(conn, s, today)}
    if source_text:
        # The source's own Background section joins the deterministic
        # line VERBATIM: the standing facts live there -- prior petition
        # results net of duplicates, ministerial commitments -- and the
        # model paraphrasing them is exactly what must not happen.
        m = re.search(r"\*\*Background / Context\*\*\s*\n(.*?)(?=\n\*\*[A-Z])",
                      source_text, re.S)
        if m:
            facts["background"] = bg + "\n\n" + m.group(1).strip()
        facts["source_material"] = source_text
        facts["source_rules"] = (
            "Ground every claim in the source material. Carry its "
            "quotes, dates and figures EXACTLY; signature counts are "
            "always quoted net of duplicates. Follow its risks and "
            "handling notes -- in particular any framing it warns "
            "against. Never invent names of parliamentarians or "
            "officials; use only those the source names.")
    return facts


def narrative_payload(subject, facts):
    """What the drafter is given: the API's user message, and the session
    judge's item (tools/brief_narratives.py), byte for byte the same."""
    return {
        "subject": subject["title"], "kind": subject["kind"],
        "areas": subject["area_labels"], "facts": facts,
        "fields": {fid: q for fid, q in NARRATIVE_FIELDS},
    }


SCORE_LINE = re.compile(r"^Score:\s*(-?\d+)\b", re.M)


def suggested_scores(hints, rf1_score=None):
    """{code: whole-number suggested score} for the RF4 rows.

    RF#1's comes from the arithmetic; the others from the LAST "Score: N"
    line of the drafted comment, clamped to the template's -10..+10 (RF#1
    and RF#2/RF#3 are never negative). A row with no score line has none."""
    out = {"RF#1": rf1_score} if rf1_score is not None else {}
    for (code, _), hint in list(zip(RF4, hints))[1:]:
        found = SCORE_LINE.findall(str(hint))
        if found:
            low = -10 if code == "RF#4/2" else 0
            out[code] = max(low, min(10, int(found[-1])))
    return out


def score_range(code):
    """RF#4/2 runs -10 to +10; every other row is never negative."""
    return "-10 to +10" if code == "RF#4/2" else "0 to 10"


def suggested_label(score, code=None):
    """The comment's opening line (campaign-brief-filler 0.1.2): a human
    decides the final score, so every computed one says it is unapproved,
    and with `code` it states the row's range."""
    span = "; range {0}".format(score_range(code)) if code else ""
    if score is None:
        return "Suggested score: unavailable{0}.\n".format(
            " (range {0})".format(score_range(code)) if code else "")
    return "Suggested score {0} (unapproved{1}).\n".format(score, span)


def rule_scores(subject, allies=None, opponents=None):
    """{code: (score, reason)} for RF#2 to RF#4/2 from the scoring ladders
    and the evidence the monitor holds (sample brief review, 19 October
    2026: with paid AI off, four of the five rows had no suggestion).

    Used only where the drafted comment has no "Score:" line; a drafted
    score always wins. allies / opponents: the 5CA topic tally (++/+ and
    -/--), None where no 5CA exists (devolved items)."""
    out = {}
    if allies:
        out["RF#2"] = (2, "assumes the fight gives wider allies public "
                          "backing: {0} parliamentarians are with us on this "
                          "topic (5CA). That is a topic tally, not a "
                          "committed alliance. Confirm named allies; a "
                          "committed joint action or partner raises it."
                          .format(allies))
    else:
        out["RF#2"] = (1, "the cause is defended, but the monitor holds no "
                          "ally evidence for this subject. Confirm any "
                          "allies.")
    if opponents:
        out["RF#3"] = (1, "assumes opposition is on record: {0} "
                          "parliamentarians are against on this topic (5CA), "
                          "a topic tally, not this subject's opponents. No "
                          "committed action yet forces a response or a cost. "
                          "Name the opponent.".format(opponents))
    else:
        out["RF#3"] = (0, "the monitor holds no opponent evidence for this "
                          "subject, so no expected effect on one.")
    if subject.get("kind") == "bill":
        out["RF#4/1"] = (4, "assumes a win on this bill (passing or "
                            "stopping it) is a narrow change in law, about 4 "
                            "on the ladder. Being a bill does not prove it: "
                            "confirm what winning changes (a broad precedent "
                            "scores more, a minor amendment less).")
    else:
        out["RF#4/1"] = (3, "assumes a win here is a single government or "
                            "committee decision, about 3 on the ladder. "
                            "Confirm what winning changes.")
    out["RF#4/2"] = (0, "assumes a loss leaves the status quo; the monitor "
                        "holds no backlash evidence. Confirm the backlash "
                        "check: negative only if our campaign could make "
                        "things worse.")
    return out


def add_rule_scores(hints, defaults):
    """Append a rule-default "Score:" line to each RF#2 to RF#4/2 hint that
    has none, so suggested_scores picks it up and the reason is shown."""
    out = list(hints)
    for i, (code, _) in enumerate(RF4):
        if i == 0 or i >= len(out) or code not in defaults:
            continue
        if SCORE_LINE.search(str(out[i])):
            continue
        score, why = defaults[code]
        out[i] = "{0}\nScore: {1} (provisional rule default, no drafted " \
                 "narrative yet): {2}".format(out[i], score, why)
    return out


def tim_default(candidates, today):
    """The TIM field when no narrative picked the petitions: the three
    whitelisted candidates with the most new members, or a dated absence
    note. Never an invented id."""
    start = _months_back(today, TIM_MAX_MONTHS)
    end = _months_back(today, TIM_MIN_MONTHS)
    if not candidates:
        return ("None found: no EN GB petition on this topic launched {0} to "
                "{1} (9 to 24 months ago) is logged. [CAMPAIGNER: add any "
                "you know]".format(start, end))
    picks = "; ".join("{0} {1}{2}".format(
        c["id"], c["title"],
        " ({0:,} signatures)".format(c["signatures"])
        if c.get("signatures") else "") for c in candidates[:3])
    return ("Suggested (same topic, launched {0} to {1}, most new members "
            "first): {2}. [CAMPAIGNER: confirm]".format(start, end, picks))


def build_timeline(s):
    """The timeline rows (campaign-brief-filler 0.1.2): the trigger, then the
    actions that make the campaign measurable at Evaluate. Future actions
    are PLANNED, never done; a date the store does not hold is TBA."""
    rows = []
    if s.get("next_key_date"):
        rows.append((s["next_key_date"],
                     "Key parliamentary date" if s["kind"] == "bill"
                     else "Deadline", s.get("stage") or s["kind"]))
    deliver = (delivery_date(s["deadline"]) if s.get("deadline")
               else "TBA")
    rows += [
        ("[CAMPAIGNER]", "Launch (planned)",
         "WhatsApp share ask with tailored share text from launch"),
        ("TBA", "Paid boost (planned, if any)",
         "Links tagged with their own tracked paid source (UTM)"),
        (deliver, "Delivery (planned)",
         "Before the decision, to a named recipient, planned as the media "
         "moment [CAMPAIGNER: recipient]"),
        ("TBA", "Report-back (planned)",
         "When the decision lands, whichever way it goes"),
    ]
    return rows


def write_one(conn, s, cfg, today, api_key, source_text=None, rerender=False):
    """Write one subject's brief files and its brief_log row.

    rerender=True (tools/brief_narratives.py --queue-in) rebuilds a brief that
    is already logged, with the narrative the session judge drafted: no new
    review task, status kept, a published sheet marked for refilling.
    Returns (slug, drafted)."""
    from src import brief_narratives
    ensure_log(conn)
    facts = uk_facts(conn, s, source_text, today)
    # PAID AI OFF (16 October 2026): the narrative the free session judge
    # drafted (tools/brief_narratives.py, jobs/brief-narratives.sh) is used
    # first, so a key never spends on a brief that already has one. A brief
    # built from --source material is drafted from that material or not at
    # all: a stored narrative never saw it.
    drafted = {} if source_text else (brief_narratives.stored(conn, s["slug"]) or {})
    if not drafted:
        drafted = draft_narrative(s, facts, api_key) or {}
    # A brief with NO drafted field is a failure, not a blank template
    # (21 September 2026): the Good Relations brief reached Drive and
    # opened an Asana review task looking finished, and the one log line
    # that mentioned it never named which brief it was. "failed" is a
    # relay trigger word, so this reaches the publish summary.
    draft_failed = bool(api_key) and not drafted
    if draft_failed:
        print("  narrative draft failed for {0}: every field is a "
              "campaigner placeholder".format(s["slug"]))

    def field(fid, question):
        v = drafted.get(fid)
        return (question, v if v else "[CAMPAIGNER: draft needed]")

    general = [
        ("Type of Campaign", "[CAMPAIGNER: Survival / Obligatory / Opportunity]"),
        ("Topic", " / ".join(sorted({AREA_TOPIC.get(a, "Freedom") for a in s["areas"]}))),
        # Acquisition, not Political Impact (Christopher's default,
        # 2026-08-31, set refining the RE brief).
        ("Main Purposes", "Acquisition"),
        # The drafted Background (BBC-style lead, CitizenGO slant, bold
        # labelled lines) wins; the store's own version is the fallback.
        ("Background / Context",
         drafted.get("background") or facts["background"]),
        ("Estimated Launch date", "[CAMPAIGNER]"),
        ("Estimated date for Delivering Signatures",
         (delivery_date(s["deadline"]) if s.get("deadline") else "[CAMPAIGNER]")),
        field("offline", "Ideas for eventual Offline Actions"),
        ("Petitions related TIM project (Targeting Inactive Members)",
         drafted.get("tim") or tim_default(facts["tim_candidates"], today)),
    ]
    plan = [
        ("What is the language for this petition?", "English"),
        ("Who will sign the emails for this petition?", "Christopher Joyce"),
        ("Who is the petition addressed to?",
         drafted.get("addressee") or addressed_to(s)),
        field("ask", "What are we asking for in the petition?"),
        field("listen", "Why would they listen to us?"),
        ("What is happening that we are responding to?",
         facts["background"]),
        field("injustice", "What is the key point of injustice that is at stake here?"),
    ]
    prepare = [
        field("arguments", "What are some arguments supporting our point of view?"),
        field("urgency", "Why is it urgent that we take action now?"),
        field("bad_outcome", "Describe a bad outcome if we do not win this campaign:"),
        field("good_outcome", "Describe a good outcome if we do win this campaign:"),
        ("Which sources do you want to include? Please provide the titles plus URLs:",
         build_sources(s, source_text)),
        field("image", "What should the image for this campaign look like?"),
    ]

    fca_block = ""
    eu_rows = []
    rf4_ally_hint = "See the 5CA sheets for allies on this area."
    allies = opponents = None
    against_names = []
    if s.get("nation") == "European Union":
        # The EU 5CA exists since 2026-09-01 (make_eu_5ca: verdicts x
        # roll calls x groups over SIGNED divisions). An EU brief gets
        # the real grid; with nothing signed the tool refuses and the
        # marker returns -- never an empty grid.
        fca_block, rf4_ally_hint, eu_rows = eu_5ca_block(conn)
    elif s.get("nation"):
        # The 5CA is built from Westminster division lists; there is no
        # devolved equivalent wired in. An explicit marker, never an
        # empty grid that looks like an oversight (the spec's open
        # question, resolved to the marker option, 2026-08-31).
        fca_block = ("**5CA not available for devolved items - populate "
                     "manually.** The Five Column Analysis is built from "
                     "Westminster division lists; no {0} membership "
                     "source is wired in yet.".format(s["nation"]))
        rf4_ally_hint = ("5CA not available for devolved items - "
                         "populate manually.")
    elif s["areas"]:
        area = s["areas"][0]
        house = "Lords" if (s.get("house") or "").lower() == "lords" else "Commons"
        tally, top_for, top_against, n = fca_tally(conn, area, cfg, house)
        against_names = list(top_against or [])
        fca_block = (
            "Suggested gradient for **{0}** ({1}, {2} decision-makers): "
            "{3}\n\nMost aligned on this topic: {4}\n\nLeast aligned on "
            "this topic: {5}\n\nThis is a TOPIC stance, not support for or "
            "opposition to this subject: check who actually backs it (a "
            "bill the Government supports has ministers among its "
            "backers even when they sit low on the topic gradient).\n\n"
            "Full sheet: docs/5ca-sheets.html (Commons) / docs/5ca-peers.html "
            "(Lords); paste-in CSV via `python3 tools/make_5ca.py {6}{7}`."
        ).format(
            intel.area_names(os.path.join(ROOT, "config", "taxonomy.yaml")).get(area),
            house, n,
            "  ".join("{0} x{1}".format(c, tally[c]) for c in stance.COLUMNS),
            "; ".join(top_for) or "none placed ++",
            "; ".join(top_against) or "none placed --",
            area, " --peers" if house == "Lords" else "")
        allies = tally["++"] + tally["+"]
        opponents = tally["-"] + tally["--"]
        rf4_ally_hint = ("5CA {0} topic stance: {1} with us (++/+), {2} "
                         "against (-/--). A topic gradient, not this "
                         "subject's backers: check who supports it."
                         .format(house, tally["++"] + tally["+"],
                                 tally["-"] + tally["--"]))

    fig = rf1_figures(conn, s["areas"], today)
    expectation = rf1_expectation(conn, s["areas"], today, fig)
    rf1_text, rf1_score = rf1_comment(conn, s["areas"], "Acquisition",
                                      today, fig=fig)
    # RF#4/1 and RF#4/2 carry the substance, never "See Good outcome."
    # (Christopher, 12 October 2026): drafted, or a marker saying what
    # the cell needs. RF#2 and RF#3 are drafted too since 0.1.2, with the
    # monitor's own evidence (the 5CA tally) kept beside the draft.
    rf2_text = drafted.get("rf2")
    rf4_hints = [
        rf1_text,
        rf4_ally_hint + ("\n" + rf2_text if rf2_text else ""),
        # RF#3: the drafted comment when there is one; otherwise main's
        # named public actors (rulebook section 33 bans "not tracked").
        drafted.get("rf3") or rf3_hint(s, against_names),
        drafted.get("rf4_gain") or RF4_GAIN_NEEDED,
        drafted.get("rf4_cost") or RF4_COST_NEEDED,
    ]
    rf4_hints = add_rule_scores(rf4_hints,
                                rule_scores(s, allies, opponents))
    rf4_scores = suggested_scores(rf4_hints, rf1_score)
    rf4_hints = [suggested_label(rf4_scores.get(code), code) + hint
                 for (code, _), hint in zip(RF4, rf4_hints)]
    rf4_hints = with_rules(rf4_hints)
    timeline = build_timeline(s)

    fields = {"general": general, "plan": plan, "prepare": prepare,
              "urgency": urgency_of(s, today),
              # The campaign carries a campaign headline, never the
              # subject's official title (Christopher's refinement:
              # "Tell Paul Givan: Don't let Christianity become merely
              # one worldview among many"). The slug, brief_log and the
              # Drive file name keep the official title for traceability.
              "campaign_name": drafted.get("campaign_name") or s["title"],
              "draft_failed": draft_failed,
              # Not a failure: paid AI off and the session judge has not
              # drafted this one yet (it will, and the brief is re-rendered).
              "narrative_pending": not drafted and not api_key}
    if source_text:
        m = re.search(r"^#+\s*RISKS AND HANDLING NOTES\s*$\n(.*?)(?=^#+ |\Z)",
                      source_text, re.M | re.S | re.I)
        if m:
            fields["risks"] = m.group(1).strip()
        rf4_hints.append("Suggested RF4 scores and reasoning are in the "
                         "source material; scores stay the campaigner's "
                         "call.")
    md_path = os.path.join(BRIEFS_DIR, s["slug"] + ".md")
    csv_path = os.path.join(BRIEFS_DIR, s["slug"] + ".csv")
    fca_path = os.path.join(BRIEFS_DIR, s["slug"] + "-5ca.csv")
    with open(md_path, "w", encoding="utf-8") as handle:
        handle.write(render_markdown(s, fields, rf4_hints, expectation,
                                     fca_block, timeline,
                                     today.isoformat(),
                                     rf4_scores=rf4_scores))
    write_csv(csv_path, s, fields, rf4_hints, expectation, timeline, today,
              rf4_scores=rf4_scores)
    has_5ca = (write_eu_5ca_csv(fca_path, eu_rows)
               if s.get("nation") == "European Union"
               else False if s.get("nation")
               else write_5ca_csv(fca_path, conn, s, cfg))
    if has_5ca:
        print("  5ca:   {0}".format(os.path.basename(fca_path)))
    # One spreadsheet per brief, Default Brief section then Five Columns
    # Analysis, mirroring how the team's real Briefs are shaped
    # (Christopher, 2026-08-13: "they should look like sheets"). This is
    # the file that goes to Drive for review; the split CSVs stay for
    # tab-by-tab paste-in.
    narr_path = os.path.join(BRIEFS_DIR, s["slug"] + "-narrative.csv")
    with open(narr_path, "w", encoding="utf-8", newline="") as handle:
        csv.writer(handle).writerows(NARRATIVE_SCAFFOLD)
    sheet_path = os.path.join(BRIEFS_DIR, s["slug"] + "-sheet.csv")
    with open(sheet_path, "w", encoding="utf-8", newline="") as handle:
        w = csv.writer(handle)
        for src in ([csv_path] + ([fca_path] if has_5ca else [])):
            with open(src, encoding="utf-8", newline="") as inp:
                for r in csv.reader(inp):
                    # The evidence column is megabytes of dated trails: it
                    # belongs in the paste-in CSV, not the review sheet.
                    if len(r) >= 11:
                        r = r[:8] + ["(evidence in briefs/{0}-5ca.csv)".format(s["slug"])] + r[9:11]
                    w.writerow(r)
            w.writerow([])
        # Only three tabs are reproduced: Default Brief, Five Column
        # Analysis and Campaign Narrative (Christopher, 2026-08-14). The
        # template's relaunch tabs belong to later relaunches, not to a
        # new brief.
        for row in NARRATIVE_SCAFFOLD:
            w.writerow(row)
    print("  sheet: {0}".format(os.path.basename(sheet_path)))
    # The Asana approval task is BACK (Christopher, 2026-08-31, third
    # asking -- superseding the 2026-08-21 retirement): each generated
    # brief creates a review task in the EN GB Weekly Meeting agenda
    # project. A missing PAT reports itself skipped, as everything in
    # publish.py does; rejection remains a deliberate act and is still
    # load-bearing (regeneration guard + the Drive publisher gate).
    # A REGENERATED brief keeps the review task and the Drive file it
    # already has (21 September 2026). --force used to open a second
    # Asana task for the same subject and write a row with no
    # drive_file_id, orphaning the published sheet: the next Drive run
    # would adopt it back by name, but the team would be looking at two
    # review tasks for one brief.
    prior = conn.execute("SELECT asana_gid, drive_file_id FROM brief_log "
                         "WHERE slug = ?", (s["slug"],)).fetchone()
    prior_gid = prior["asana_gid"] if prior else None
    prior_drive = prior["drive_file_id"] if prior else None
    approval = {}
    if prior_gid:
        print("  asana: keeping the existing review task {0}".format(prior_gid))
    elif rerender:
        # A re-render (the session judge's narrative arriving for a brief
        # already logged) never opens a review task: the brief had its
        # chance at one when it was generated.
        print("  asana: re-render, no review task opened")
    else:
        try:
            from src import publish as _pub
            _secrets = _pub.load_secrets()
            if _secrets.get("asana_pat"):
                approval = _pub.asana_create_brief_approval(
                    _secrets, s["title"], s["slug"],
                    deadline=s.get("deadline")) or {}
                if approval.get("task_gid"):
                    print("  asana: review task {0}".format(
                        approval.get("permalink") or approval["task_gid"]))
                elif approval.get("error"):
                    print("  asana: {0}".format(approval["error"]))
        except Exception as exc:                    # noqa: BLE001
            print("  asana: skipped ({0})".format(exc))
    if rerender:
        # Status, review task and Drive id stay as they are; a published
        # sheet is marked for the Drive publisher to refill from these files
        # (tools/publish_briefs_to_drive.py, only if no person has edited it).
        conn.execute("UPDATE brief_log SET generated_at = ?, path = ?, "
                     "narrative_rewrite = CASE WHEN drive_file_id IS NOT NULL "
                     "THEN 'due' ELSE narrative_rewrite END WHERE slug = ?",
                     (today.isoformat(), md_path, s["slug"]))
    else:
        conn.execute("INSERT OR REPLACE INTO brief_log "
                     "(slug, subject, generated_at, path, status, asana_gid, "
                     "drive_file_id) VALUES (?, ?, ?, ?, ?, ?, ?)",
                     (s["slug"], s["title"], today.isoformat(), md_path,
                      "pending", prior_gid or approval.get("task_gid"),
                      prior_drive))
    conn.commit()
    print("  brief: {0} ({1})".format(
        s["slug"], "narrative drafted" if drafted else
        "placeholders; narrative queued for the session judge" if not api_key
        else "placeholders"))
    return s["slug"], bool(drafted)


def resolve_slug(wanted, subs, logged):
    """The slug --force means, resolved against brief_log and the subjects.

    slugify caps a slug at 60 characters, so a slug rebuilt from a title is
    LONGER than the one the log holds and matches nothing. 21 September 2026:
    a regeneration pass asked for "...gender-dysphoria-health-services-
    answered-2026-09-17" when the row said "...answered-20", and the tool
    printed the whole subject list and exited 0. "Nothing new" and "no such
    brief" must never look the same, so an unmatched slug is now an error
    with a non-zero exit, and a slug that is a prefix of exactly one known
    one (in either direction) resolves to it.

    Returns (slug, None) or (None, complaint).
    """
    known = sorted({s["slug"] for s in subs} | set(logged))
    if wanted in known:
        return wanted, None
    for rule in (lambda k: k.startswith(wanted) or wanted.startswith(k),
                 lambda k: wanted in k or k in wanted):
        hits = [k for k in known if rule(k)]
        if len(hits) == 1:
            return hits[0], None
        if len(hits) > 1:
            return None, ("{0!r} is ambiguous; it matches {1} briefs:\n  {2}"
                          .format(wanted, len(hits), "\n  ".join(hits)))
    return None, ("no brief matches {0!r}. Slugs are capped at 60 characters, "
                  "so read one from brief_log or run --list.".format(wanted))


def refresh_live(timeout=900):
    """Run tools/looker_live.sh and record the outcome in LIVE_STATUS."""
    global LIVE_STATUS
    import subprocess
    try:
        done = subprocess.run(
            [os.path.join(ROOT, "tools", "looker_live.sh")],
            capture_output=True, text=True, timeout=timeout)
        out = (done.stdout + done.stderr).strip()
        rc = done.returncode
    except (OSError, subprocess.TimeoutExpired) as exc:
        out, rc = str(exc), -1
    last = out.splitlines()[-1] if out else "no output"
    for line in out.splitlines():
        print("  " + line)
    if rc == 0:
        LIVE_STATUS = {"ok": True, "why": last}
    else:
        why = {3: "Looker unreachable: Claude Code is not available or not "
                  "signed in here",
               4: "the pull was refused: " + last}.get(rc, last)
        LIVE_STATUS = {"ok": False, "why": why}


def main():
    force = None
    if "--force" in sys.argv:
        force = sys.argv[sys.argv.index("--force") + 1]
    list_only = "--list" in sys.argv
    # --source PATH (with --force): research the monitor cannot derive from
    # the parliamentary feeds -- quotes from consultation documents, prior
    # campaign results, ministerial commitments, handling notes. The whole
    # file is handed to the narrative model as grounding, and its "Risks
    # and handling notes" section (if it has one) is carried into the
    # brief VERBATIM: handling notes summarised are handling notes lost.
    source_text = None
    if "--source" in sys.argv:
        if not force:
            print("--source only makes sense with --force SLUG")
            return 1
        source_path = sys.argv[sys.argv.index("--source") + 1]
        with open(source_path, encoding="utf-8") as handle:
            source_text = handle.read()

    conn = db.connect(os.path.join(ROOT, "data", "parl-monitor.db"))
    ensure_log(conn)
    cfg = stance.load_overrides(os.path.join(ROOT, "config", "stance_overrides.yaml"))
    today = datetime.date.today()

    api_key = None
    secrets_path = os.path.join(ROOT, "config", "secrets.yaml")
    if os.path.exists(secrets_path):
        import yaml
        api_key = (yaml.safe_load(open(secrets_path)) or {}).get("anthropic_api_key")
    api_key = os.environ.get("ANTHROPIC_API_KEY") or api_key
    from src import paid_ai
    if api_key and not paid_ai.allowed("brief-narrative"):
        # PAID AI OFF (16 October 2026): the briefs take the no-key path, with
        # [CAMPAIGNER] placeholders, never a "draft failed" banner.
        print(paid_ai.off_line("brief-narrative") + " Narratives come from the session judge (tools/brief_narratives.py).")
        api_key = None

    subs = subjects(conn)
    done = {r["slug"] for r in conn.execute("SELECT slug FROM brief_log")}
    rejected = {r["slug"] for r in conn.execute(
        "SELECT slug FROM brief_log WHERE status = 'rejected'")}
    if force:
        force, why_not = resolve_slug(force, subs, done)
        if why_not:
            print(why_not)
            conn.close()
            return 1
    if force and force in rejected:
        print("{0} was REJECTED at review and archived; not regenerating. "
              "Clear its brief_log row deliberately if that decision has "
              "changed.".format(force))
        return 1
    todo = [s for s in subs if s["slug"] == force or (not force and s["slug"] not in done)]

    if force and not todo:
        # The slug resolved, so it is real; it is simply not a subject now.
        print("{0} is in the brief_log but is not a current brief subject "
              "(its bill may have closed, or its consultation passed its "
              "action window), so there is nothing to regenerate from."
              .format(force))
        conn.close()
        return 1
    if list_only or (not todo):
        for s in subs:
            print("  {0} {1:12} {2}".format(
                "NEW " if s["slug"] not in done else "done", s["kind"], s["title"][:70]))
        if not todo:
            print("briefs: nothing new")
        return 0

    # Live figures first, whenever Looker is reachable (Christopher, 19
    # October 2026). A failed pull stores nothing; the briefs then use the
    # stored figures and say why. --no-live (or BRIEFS_LIVE=0) skips it.
    if "--no-live" not in sys.argv and os.environ.get("BRIEFS_LIVE") != "0":
        refresh_live()
    os.makedirs(BRIEFS_DIR, exist_ok=True)
    made = []
    for s in todo:
        made.append(write_one(conn, s, cfg, today, api_key, source_text))
    print("briefs: {0} generated -> {1}".format(len(made), BRIEFS_DIR))
    # Monthly check is for NEWLY CLOSED campaigns (Christopher, 2026-08-13):
    # a closed campaign's numbers are final and never re-swept; what goes
    # stale is the record of campaigns that closed since the last pull.
    row = conn.execute("SELECT MAX(logged_at) m FROM campaign_performance").fetchone()
    if row and row["m"]:
        age = (datetime.date.today()
               - datetime.date.fromisoformat(row["m"][:10])).days
        if age > 35:
            n_final = conn.execute("SELECT COUNT(*) FROM campaign_performance "
                                   "WHERE final = 1").fetchone()[0]
            print("  monthly EOS check due - stats stale for campaigns closed "
                  "since {0}: ask Max for lifetime numbers on campaigns "
                  "launched or active since then and re-run "
                  "tools/log_campaign_performance.py ({1} settled campaigns "
                  "are final and need no re-sweep)".format(row["m"][:10], n_final))
    return 0


if __name__ == "__main__":
    sys.exit(main())
