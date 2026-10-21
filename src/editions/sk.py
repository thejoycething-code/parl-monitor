"""Slovakia: the weekly edition's adapter (src/country_edition.py).

Reads the sk_* tables tools/sk_rollcalls.py fills (src/sk_store.py): the
Národná rada's prints (tlače), its recorded votes with every member's
position and the club the vote page grouped them under, and
interpellations.

TOTALS COME FROM THE MEMBER POSITIONS. The open data's absent count
(`countNotPresent`, stored as sk_divisions.absent) is wrong on 568 of the
term's 4,570 open votes, about 12% (docs/slovakia-scope.md). So a vote whose
positions have been read shows a tally counted from them, absences
included; a vote whose positions are not read yet shows the open data's
for, against, abstaining and not voting, which agree with the pages, and
leaves absences out rather than print a wrong number. The absent field is
never read here.

A vote's label is the print's title, its reading, then the question put
("Hlasovanie o návrhu zákona ako o celku."). The question leads the item's
title here, both verbatim, so each line of a group says which vote it was;
the print's own title heads the group. Votes on one print in one week fold
into one entry; the vote on the bill as a whole is the decisive one.

BILL DOCUMENTS (SK6, 10 October 2026). A print whose title only names the
act it amends may be on our ground by its documents (the bill text or the
explanatory memorandum, tools/sk_rollcalls.read_documents). Such a print
says so, with the passage that matched, so a reader knows the title will
not show why it is here.

BILLS' STAGE FROM SLOV-LEX (21 October 2026, parity package 17). Since 20
October 2026 www.nrsr.sk answers with a bot check and a robots.txt that
disallows everything, never worked around, so the Národná rada's own record
of a bill's progress cannot be read. tools/sk_slovlex.py (#324) reads
Slov-Lex instead, the Ministry of Justice's legislative portal, into
sk_slovlex: every government bill at or past the Národná rada and every MP's
bill the government gave its opinion on, with the stage in Slov-Lex's own
words, the date it began, the Národná rada's result as the ministry records
it and the Collection of Laws number. This adapter reads it three ways:

  * a "moved" item (a "law" item once promulgated) for each bill on our
    ground whose Slov-Lex stage began in the window, keyed by its print
    ('9/1252') where its title names one, else by Slov-Lex's own number
    ('LP/2026/326'), and linked to Slov-Lex;
  * a standing notice under the subtitle, every week while the bot check
    stands: the bills on our ground Slov-Lex follows and where they stand,
    so a week with no move still says it;
  * the coverage notes, which name the source.

An MP's bill is different: its Slov-Lex process is the GOVERNMENT'S OPINION
on the bill (§ 70(2)), so its "Proces ukončený" means the opinion round is
over, never that the bill has ended (src/sk_store.py's note). Its lines say
"the government's opinion", and it is never a law here.

On our ground means the Slov-Lex row's own areas (its title, read with the
Slovak taxonomy) or its print's areas in sk_bills (title, documents, the
watchlist), or a watched print. Every line says the stage is Slov-Lex's
record: it knows nothing of readings, committees or votes.
"""

from __future__ import annotations

import re

from src import agenda
from src import courts
from src import country_edition as ce
from src import sk_store

CC = "sk"
VOTE_URL = "https://www.nrsr.sk/web/Default.aspx?sid=schodze/hlasovanie/hlasklub&ID={id}"
PRINT_URL = ("https://www.nrsr.sk/web/Default.aspx?sid=zakony/cpt&ZakZborID=13"
             "&CisObdobia={term}&ID={tlac}")
YES, NO, ABSTAIN = ("z",), ("p",), ("?",)

# The question put, in English, by a folded fragment of the label's last
# sentence; the first match wins.
QUESTIONS = (
    ("ako o celku", "Final vote on the bill as a whole"),
    ("ustavnom zakone ako", "Final vote on the constitutional law as a whole"),
    ("aby bol navrh zakona prerokovany v druhom citani",
     "First reading: whether the bill goes on to a second reading"),
    ("pozmenujuc", "Vote on amendments"),
    ("nepokracovat v rokovani", "Motion to stop debating the bill"),
    ("vratit navrh zakona na dopracovanie", "Motion to send the bill back for redrafting"),
    ("navrhu uznesenia", "Vote on the draft resolution"),
    ("informacie", "Vote on a point of the committee's report"),
    ("namietk", "Vote on an objection"),
    ("skratene legislativne konanie", "Vote on the government's request for fast-track procedure"),
)
READINGS = (("prve citanie", "first reading"), ("druhe citanie", "second reading"),
            ("tretie citanie", "third reading"))
RESULTS = {"navrh presiel": "the motion passed", "navrh nepresiel": "the motion did not pass"}
BILL_TYPES = {"navrh zakona": "Bill", "informacia": "Information to the House",
              "sprava": "Report", "medzinarodna zmluva": "International treaty",
              "iny typ": "Other print"}


def _fold(text):
    from src.noise import fold
    return fold(text)


def sentence(text):
    """A takeaway ends with a full stop: a group's decisive vote prints it as is."""
    text = (text or "").strip()
    return text if not text or text.endswith((".", "…", "?", "!")) else text + "."


def split_label(name):
    """(head, question): the print-and-reading part and the question put,
    both verbatim. A label without a question is all head."""
    parts = [p.strip() for p in (name or "").split("\n") if p.strip()]
    if len(parts) >= 2:
        return " ".join(parts[:-1]), parts[-1]
    m = re.search(r"(Hlasovanie o .*)$", name or "")
    if m:
        return (name[:m.start()].strip(), m.group(1).strip())
    return ce.clean(name), None


def vote_title(name):
    head, question = split_label(name)
    return ce.clean("{0} {1}".format(question, head) if question else head)


def question_english(name):
    _, q = split_label(name)
    q = _fold(q or "")
    return next((en for frag, en in QUESTIONS if frag in q), None)


def reading_english(name):
    head, _ = split_label(name)
    h = _fold(head)
    return next((en for frag, en in READINGS if frag in h), None)


def tally(conn, voting_id):
    """{code: count} from the stored positions; {} when none are stored."""
    out = {}
    for r in ce.rows(conn, "SELECT position, COUNT(*) AS n FROM sk_votes WHERE voting_id = ? "
                     "GROUP BY position", (voting_id,)):
        out[r["position"]] = r["n"]
    return out


def positions(conn, r):
    """(name, club at the vote, position) for every member, [] for a secret
    ballot or before the positions are read."""
    if r["is_secret"]:
        return []
    return [(m["name"] or "member {0}".format(m["mp_id"]), m["club"] or "no club",
             (m["position"] or "").lower())
            for m in ce.rows(conn, "SELECT v.mp_id, v.club, v.position, m.name FROM sk_votes v "
                             "LEFT JOIN sk_members m ON m.mp_id = v.mp_id WHERE v.voting_id = ?",
                             (r["voting_id"],))]


def vote_lines(conn, r):
    result = ce.clean(r["result"]) or None
    if r["is_secret"]:
        return [ce.tally_line(r["agreed"], r["disagreed"], r["abstained"], result=result,
                              how="secret ballot: totals only"),
                "A secret ballot: no member positions exist."]
    t = tally(conn, r["voting_id"])
    if t:
        n = sum(t.values())
        how = "counted from the {0} member positions: {1} not voting, {2} absent".format(
            n, t.get("N", 0), t.get("0", 0))
        lines = [ce.tally_line(t.get("Z", 0), t.get("P", 0), t.get("?", 0), result=result,
                               how=how)]
        pos = positions(conn, r)
        lines.append(ce.split_line(ce.group_counts([(c, p) for _, c, p in pos], YES, NO, ABSTAIN),
                                   label="By club at the vote"))
        lines.append(ce.members_line(len(pos), ce.rebels(pos, YES, NO)))
        return lines
    how = ("open-data totals, {0} not voting; absences left out until the member positions "
           "are read, the open data's absent count being wrong on about 12% of votes".format(
               r["not_voting"] if r["not_voting"] is not None else "?"))
    return [ce.tally_line(r["agreed"], r["disagreed"], r["abstained"], result=result, how=how)]


def bill_title(conn, bill_key):
    if not bill_key:
        return None
    got = ce.rows(conn, "SELECT title FROM sk_bills WHERE bill_key = ?", (bill_key,))
    return got[0]["title"] if got else None


def votes(conn, since, until, wl):
    out = []
    for r in ce.rows(conn, "SELECT * FROM sk_divisions WHERE " + ce.window_sql("date")
                     + " ORDER BY date, number", (since, until)):
        key = r["bill_key"] or "vote:{0}".format(r["voting_id"])
        watched = bool(r["bill_key"]) and r["bill_key"] in wl
        if not ce.on_ground(r["areas"], watched):
            continue
        bits = [x for x in (question_english(r["name"]), reading_english(r["name"])) if x]
        takeaway = ", ".join(bits)
        res = RESULTS.get(_fold(r["result"]).strip(" ."))
        if res:
            takeaway = (takeaway + ". " if takeaway else "") + "The record says {0}".format(res)
        own = bool(ce.areas_of(r["own_areas"])) if r["own_areas"] is not None else None
        head, _ = split_label(r["name"])
        pos = positions(conn, r)
        out.append(ce.vote(
            CC, key, r["date"], vote_title(r["name"]), ce.areas_of(r["areas"]), r["tier"],
            watched, vote_lines(conn, r), terms=r["matched_terms"], body=ce.clean(r["name"]),
            url=VOTE_URL.format(id=r["voting_id"]), takeaway=sentence(takeaway) or None,
            group=("sk", key), group_title=bill_title(conn, r["bill_key"]) or head,
            final="ako o celku" in _fold(r["name"]),
            own=False if own is False else None,
            positions=pos or None, rebels=ce.rebels(pos, YES, NO) if pos else None,
            division=r["voting_id"]))
    return out


def new_prints(conn, since, until, wl):
    out = []
    for r in ce.rows(conn, "SELECT * FROM sk_bills WHERE " + ce.window_sql("delivered")
                     + " ORDER BY delivered, CAST(tlac AS INTEGER)", (since, until)):
        watched = r["bill_key"] in wl
        if not ce.on_ground(r["areas"], watched):
            continue
        kind = BILL_TYPES.get(_fold(r["type_name"]).strip(), ce.clean(r["type_name"]))
        take = "{0}, print (tlač) {1}, delivered to the House".format(kind, r["tlac"])
        lines = []
        doc_only = document_only_areas(r)
        if doc_only:
            take += "; on our ground ({0}) by its documents, not its title".format(
                ce.area_text(doc_only))
            if r["doc_excerpt"]:
                lines.append("From the documents: “{0}”".format(ce.clip(r["doc_excerpt"], 240)))
        out.append(ce.item(
            CC, "new", r["bill_key"], r["delivered"], r["title"], ce.areas_of(r["areas"]),
            r["tier"], watched, url=PRINT_URL.format(term=r["term"], tlac=r["tlac"]),
            terms=r["matched_terms"], lines=lines or None, takeaway=take))
    return out


def document_only_areas(r):
    """SK6: the shown areas only the print's documents found (not its title
    or the watchlist); [] on a store without the columns."""
    if "doc_areas" not in r.keys() or not r["doc_areas"]:
        return []
    from src import filter as filt
    from src import sk_store
    title = set(filt.filter_item(_title_taxonomy(), filt.Watchlist(
        entities=[], bill_titles=[], act_shorts=[]), r["title"] or "").issue_areas)
    title |= set(sk_store.watchlist().get(r["bill_key"], ([], None))[0])
    return sorted(a for a in set(ce.areas_of(r["doc_areas"])) - title
                  if a not in ce.HIDDEN_AREAS)


_TAX = []


def _title_taxonomy():
    if not _TAX:
        import os
        from src import filter as filt
        path = os.path.join(ce.CONFIG, "taxonomy-sk.yaml")
        _TAX.append(filt.load_taxonomy(path, country=CC) if os.path.exists(path)
                    else filt.Taxonomy(version="none", terms={}, exclusions=set()))
    return _TAX[0]


def interpellations(conn, since, until, wl):
    out = []
    for kind, col in (("question", "submitted"), ("answer", "answered")):
        for r in ce.rows(conn, "SELECT * FROM sk_interpellations WHERE " + ce.window_sql(col)
                         + " ORDER BY " + col, (since, until)):
            if not ce.on_ground(r["areas"], False):
                continue
            who = ce.clean(r["questioner"])
            to = ce.clean(r["addressee"])
            when = ce.long_date(ce.day(r["submitted"])) if r["submitted"] else None
            if kind == "question":
                take = "Interpellation by {0}, addressed to: {1}".format(
                    who or "a member", to or "the government")
            else:
                take = "Answered: the interpellation by {0}{1}, addressed to: {2}".format(
                    who or "a member", " of " + when if when else "", to or "the government")
            out.append(ce.item(
                CC, kind, "int:{0}".format(r["int_id"]), r[col], r["subject"],
                ce.areas_of(r["areas"]), r["tier"], False, status=r["state"],
                terms=r["matched_terms"], takeaway=sentence(take)))
    # The answer's line (src/pq_answers.py) under an "answer" item too: the
    # shared annotate() adds it to "question" items only (19 October 2026).
    from src import pq_answers
    answers = [it for it in out if it["kind"] == "answer"]
    for it in answers:
        it["kind"] = "question"
    pq_answers.annotate(conn, CC, answers)
    for it in answers:
        it["kind"] = "answer"
    return out


def slovlex_on_ground(row, wl):
    """(shown areas, watched) for a Slov-Lex row; areas [] and not watched
    when it is not on our ground."""
    watched = bool(row["bill_key"]) and row["bill_key"] in wl
    return [a for a in row["areas"] if a not in ce.HIDDEN_AREAS], watched


def slovlex_items(conn, since, until, wl):
    """The window's stage moves on our ground, from Slov-Lex (sk_slovlex):
    "moved", or "law" once a government bill is promulgated in the
    Collection of Laws. An MP's bill moves only through the government's
    opinion on it (sk_store's note), and says so."""
    out = []
    for r in sk_store.slovlex_rows(conn):
        when = (r["stage_since"] or "")[:10]
        if not when or not (since < when <= until):
            continue
        areas, watched = slovlex_on_ground(r, wl)
        if not areas and not watched:
            continue
        law = sk_store.slovlex_end(r) == "law"
        en = sk_store.slovlex_english(r)
        if sk_store.slovlex_is_mp_bill(r):
            take = ("The government's opinion on {0} (§ 70(2) of the Rules of Procedure): "
                    "this step began on {1}{2}, as {3} records it; the bill's own stage at the "
                    "Národná rada is not read").format(
                "print (tlač) {0}".format(r["tlac"]) if r["tlac"] else "this MP's bill",
                ce.long_date(when), " ({0})".format(en) if en else "", sk_store.SLOVLEX_SHORT)
        else:
            take = "{0} {1} entered this stage on {2}{3}, as {4} records it".format(
                ce.clean(r["type_name"]) or "Material", r["lp"], ce.long_date(when),
                " ({0})".format(en) if en else "", sk_store.SLOVLEX_SHORT)
        lines = []
        if r["nrsr_result"]:
            lines.append("The Národná rada's result, as Slov-Lex records it: “{0}”".format(
                ce.clean(r["nrsr_result"])))
        if r["promulgated"]:
            lines.append("Collection of Laws: {0}".format(", ".join(r["promulgated"])))
        if r["ministry"]:
            lines.append("Responsible: {0}".format(ce.clean(r["ministry"])))
        lines.append("Stage from {0} ({1}); www.nrsr.sk has refused automated reading since "
                     "20 October 2026".format(sk_store.SLOVLEX_SOURCE, r["lp"]))
        status = ce.clean(r["stage_name"]) or None
        if status and sk_store.slovlex_is_mp_bill(r):
            status = "Government's opinion: " + status
        out.append(ce.item(
            CC, "law" if law else "moved", r["bill_key"] or r["lp"], when,
            r["print_title"] or r["title"], areas, r["tier"], watched,
            status=status, url=r["url"], terms=r["matched_terms"],
            refs=[r["lp"]] if r["bill_key"] else None, lines=lines, takeaway=sentence(take)))
    return out


# The standing notice (see the module docstring): at most this many bills,
# and an MP's bill whose government opinion moved in the last NOTICE_DAYS.
NOTICE_MAX = 8
NOTICE_DAYS = 120


def followed_on_ground(conn, wl, today):
    """Slov-Lex rows on our ground that are live, newest stage first: a
    government bill at the Národná rada, and an MP's bill (a print before
    the House) whose government opinion moved in the last NOTICE_DAYS."""
    import datetime
    floor = (datetime.date.fromisoformat(str(today)[:10])
             - datetime.timedelta(days=NOTICE_DAYS)).isoformat()
    out = []
    for r in sk_store.slovlex_rows(conn):
        if not any(slovlex_on_ground(r, wl)):
            continue
        if sk_store.slovlex_is_mp_bill(r):
            if (r["stage_since"] or "")[:10] >= floor:
                out.append(r)
        elif r["stage"] in sk_store.SLOVLEX_AT_NRSR:
            out.append(r)
    return out


def notice(conn, today, dm=False):
    """While nrsr.sk is closed to us: where the bills on our ground stand, as
    Slov-Lex records them. '' on a store without sk_slovlex."""
    if not sk_store.slovlex_rows(conn):
        return ""
    wl = ce.watchlist_file(CC)
    rows = followed_on_ground(conn, wl, today)
    if dm:
        return ("_nrsr.sk closed to automated reading since 20 Oct; {0} bill(s) on our ground "
                "followed on Slov-Lex instead._".format(len(rows)))
    out = ["*www.nrsr.sk has refused automated reading since 20 October 2026 (a bot check, "
           "never worked around), so nothing newer from the Národná rada itself (votes, readings, "
           "the agenda) can be read. Bills on our "
           "ground as {0} records them (a government bill's stage; for an MP's bill, the "
           "government's opinion on it): {1}.*".format(
               "Slov-Lex (the Ministry of Justice's legislative portal)", len(rows) if rows else "none")]
    for r in rows[:NOTICE_MAX]:
        what = ("Tlač {0}".format(r["tlac"]) if r["tlac"] else r["lp"])
        when = (r["stage_since"] or "")[:10]
        areas = slovlex_on_ground(r, wl)[0]
        title = ce.clip(r["print_title"] or r["title"], 160).rstrip(".")
        out.append("- {0}: {1}{2} {3}{4}{5}".format(
            what, title, "" if title.endswith("…") else ".",
            sk_store.slovlex_stage_text(r), ", since " + ce.long_date(when) if when else "",
            " ({0})".format(ce.area_text(areas)) if areas else ""))
    if len(rows) > NOTICE_MAX:
        out.append("- and {0} more on the tracker.".format(len(rows) - NOTICE_MAX))
    return "\n".join(out)


def items(conn, since, until, wl):
    return (votes(conn, since, until, wl) + new_prints(conn, since, until, wl)
            + interpellations(conn, since, until, wl) + slovlex_items(conn, since, until, wl))


COUNTRY = ce.Country(
    cc=CC, name="Slovakia", chamber="Národná rada Slovenskej republiky", language="Slovak",
    taxonomies=(("taxonomy-sk.yaml", "sk"),),
    items=courts.with_rulings("sk", items),
    week_ahead=agenda.week_ahead_fn(CC), ahead_note=agenda.ahead_note_fn(CC),
    notice=notice,
    members_note=("Tallies are counted from the member positions where they have been read "
                  "(the open data's absent count is wrong on about 12% of votes and is never "
                  "used); clubs are as the vote page grouped members on the day, so a member "
                  "against their club's majority is named"),
    coverage=(
        "Member positions are read only for votes on our ground, newest first, within the "
        "weekly job's budget; a vote without them shows the open data's totals with "
        "absences left out.",
        "Print titles name the act they amend, so the bill text and explanatory memorandum "
        "of amending bills are read too (SK6), passage by passage, tier-1 terms only; a "
        "print on our ground by its documents alone says so. The term's backlog of "
        "documents is read by hand on the Mini (jobs/sk-docs-backfill.sh); tlač 733 stays "
        "watched by key.",
        "Since 20 October 2026 www.nrsr.sk refuses automated reading (a bot check and a "
        "robots.txt disallowing everything; never worked around), so votes, readings, "
        "interpellations and the agenda stop at that date. Bills' stages come from "
        "Slov-Lex, the Ministry of Justice's legislative portal (tools/sk_slovlex.py): "
        "each government bill at or past the Národná rada and each MP's bill the "
        "government gave its opinion on, with the stage in Slov-Lex's words, the "
        "Národná rada's result as the ministry records it and the Collection of Laws "
        "number. A stage move is Slov-Lex's record, not the Národná rada's.",
        "The week ahead is the programme of a convened sitting (program schôdze); a "
        "sitting is convened about a week before it opens, and a point is dated to its "
        "sitting's first day.",
    ),
)
