"""Debate packs made by the weekly: one per big debate on our ground in the
next fortnight, for every country edition with a countdown (21 October 2026).

Parity package 3 (scratchpad parity/gaps.md, "Debate packs and briefs for
CA, US, IE, AU, EU; first real packs elsewhere"). The country pack tool
(src/country_debatepack.py, tools/country_debate_pack.py) has existed since
10 October, but as a manual command; only Germany had real packs and
Italy's two were samples. Chris asked for packs to "actually produce" for
the editions with debates on our ground coming up, from each country's
weekly, with the triggers the UK uses.

THE TRIGGER (the UK's). A UK pack is made for a big date or a debate on our
issues coming up. Here that is read off the country's own countdown
(src/country_countdown.timeline, the rows the edition's This week and
Further afield tables show, after the noise rules, the mutes and the free
session judge), so a pack is made for exactly what the edition already
tells staff is coming, and nothing else:

  * a BIG DATE: a row the session judge scored 3 (src/countdown.BIG_SCORE),
    the edition's own "Big dates" bar; or
  * a WATCHED bill on a chamber's agenda that the judge scored 2 or more,
    or has not read yet (a watched bill is never dropped unread); or
  * a PLENARY debate on our issues (the agenda point's own kind, as the
    country_agenda collector stored it) that the judge scored 2 or more, or
    has not read yet while the taxonomy puts it in tier 1;

and in both cases dated today to the edition's WINDOW (below) on, in a national chamber
or its committees (never a government consultation, a deadline, a
regulator or a regional parliament: those are not debates), never a
private or closed sitting (countdown.is_private). At most MAX_PER_RUN per
country per run, big dates first, then watched bills, then plenary debates,
the nearest first within each; the rest wait for the next run.

THE WINDOW (21 October 2026, branch packs-window). The UK's window is a
fortnight (FORTNIGHT), and so is every edition's by default. Some editions
had nothing meeting a trigger in it week after week (France, Spain,
Portugal, Austria, Switzerland, Croatia, Brazil, Mexico, Argentina): their
agendas are set weeks ahead, or their chambers sit rarely. Their window is
longer, eight weeks, the countdown's own horizon, so their packs are made
when the date is announced and refreshed each week until the debate. The
window is per edition in config/country-packs.yaml (window_days, else
default_days), read by window_days(); Germany keeps the fortnight, and the
UK's packs are made elsewhere. tools/country_debate_packs.py --days
overrides it for a run. Within a run the order is unchanged (big dates
first, then watched bills, then plenary debates, the nearest first within
each), so with MAX_PER_RUN a near watched bill can wait a week behind a
far big date; refreshing a pack counts against MAX_PER_RUN as before.

Measured on the store of 20 October 2026 (sha 6bb784d5e0f4), the fortnight's
countdown rows are few (0 to 12 a country) and the judge had not yet read
some of them (an Irish Dáil motion, a Dutch plenary on donor limits), which
is why an unread tier-1 plenary counts: the judge's Sunday pass reads them
after the weekly, and the next run refreshes the pack.

ONE PACK PER DEBATE. The row's bill keys find the pack's subject
(country_debatepack.find_subjects, by ID, never by title); a row with no
bill key is found by its agenda point. A ledger, data/country-packs/<cc>.json
(committed with data/), maps each subject to its pack. While the debate is
still ahead the next run REFRESHES the same pack (a moved date renames the
folder), so a vote recorded or a reading confirmed in the meantime reaches
it; once its date has passed the pack is left as it stands. The checklist
is never overwritten once a person (or the site's onside buttons,
src/debate_packs.apply_all) has answered a line of it.

THE LANGUAGE. pack.md and checklist.md are in the country's language
(src/debatepack_i18n.py), as the manual tool writes them. Beside them,
summary.md is the ENGLISH STAFF SUMMARY: what, when, where, why the pack
was made, the why-line the session judge already wrote for the row
(src/country_whylines.py, else the scoring judge's line, else the
watchlist's reason), and what the pack holds. No new text is written by a
model here: every line is the record's or a why-line the free session
judge wrote through its queue (src/session_queue.py) on the Mini. No paid
AI, no network.

NOTHING IS SENT. No Slack, no DM, no social clips (Chris, 21 October 2026:
"not yet"). The packs reach staff on the country pages' Debate packs
section (src/country_pages.py, PR #297), which reads data/packs/<cc>-*.
"""

from __future__ import annotations

import datetime
import json
import os
import shutil

from src import countdown as cd
from src import country_countdown as ccd
from src import country_debatepack as dp
from src import country_edition as ce

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEDGER_DIR = os.path.join(ROOT, "data", "country-packs")
WINDOW_CONFIG = "country-packs.yaml"
FORTNIGHT = 14
MAX_PER_RUN = 4
WATCHED_MIN_SCORE = 2
NOT_DEBATES = (ccd.GOVT, ccd.DEADLINE, ccd.REGULATOR)
# Every country whose edition has the countdown (country_countdown.WHERE
# names its chambers): the fifteen, Germany and the five older editions.
COUNTRIES = tuple(cc for cc in dp.EDITIONS + dp.OWN if cc + "_default" in ccd.WHERE)

REASONS = {
    "big": "a big date: the session judge scored it 3 of 3, so the edition shows it under Big dates",
    "watched": "a watched bill on the agenda, which the session judge scored {score}",
    "watched_unread": "a watched bill on the agenda, not yet read by the session judge",
    "plenary": "a plenary debate on our issues, which the session judge scored {score}",
    "plenary_unread": "a plenary debate on a tier-1 issue, not yet read by the session judge",
}
RANK = ("big", "watched", "watched_unread", "plenary", "plenary_unread")


def window_days(cc, config_dir=None):
    """How many days ahead the country's packs look: its window_days entry in
    config/country-packs.yaml, else that file's default_days, else FORTNIGHT.
    A missing or unreadable file, or a value that is not a positive whole
    number, is the fortnight: the UK's rule, never a wider one by accident."""
    import yaml
    path = os.path.join(config_dir or os.path.join(ROOT, "config"), WINDOW_CONFIG)
    try:
        with open(path, encoding="utf-8") as h:
            conf = yaml.safe_load(h) or {}
    except (OSError, yaml.YAMLError):
        return FORTNIGHT
    if not isinstance(conf, dict):
        return FORTNIGHT

    def days(v):
        return v if isinstance(v, int) and not isinstance(v, bool) and v > 0 else None
    per = conf.get("window_days") if isinstance(conf.get("window_days"), dict) else {}
    return days(per.get(cc)) or days(conf.get("default_days")) or FORTNIGHT


def national_tags(cc):
    """The countdown's chamber tags for the country (HOUSE, SENATE, ...)."""
    tags = {ccd.WHERE[cc + "_default"]}
    tags.update(tag for _pat, tag in ccd.WHERE.get(cc, ()))
    tags.update(ccd.WHERE.get(cc + "_order", ()))
    return tags


def reason_of(row, kind=None):
    """One of RANK, or None. `kind` is the agenda point's own kind
    ('plenary', 'committee', ...) where the store has it."""
    if row.score == cd.BIG_SCORE:
        return "big"
    if row.watched:
        if row.score is None:
            return "watched_unread"
        if row.score >= WATCHED_MIN_SCORE:
            return "watched"
    if kind == "plenary":
        if row.score is None and (row.item or {}).get("tier") == 1:
            return "plenary_unread"
        if row.score is not None and row.score >= WATCHED_MIN_SCORE:
            return "plenary"
    return None


def agenda_kinds(conn, cc):
    """A reader: agenda point id -> its stored kind, or None."""
    def kind(item_id):
        try:
            got = conn.execute("SELECT kind FROM country_agenda WHERE cc = ? AND item_id = ? "
                               "ORDER BY last_seen DESC LIMIT 1", (cc, str(item_id))).fetchone()
        except Exception:                             # noqa: BLE001 - no agenda table
            return None
        return got[0] if got else None
    return kind


def triggers(rows, cc, today, days=FORTNIGHT, kind_of=None):
    """[(row, reason)] for the countdown rows that call for a pack, in RANK
    order, then by date."""
    end = (datetime.date.fromisoformat(today) + datetime.timedelta(days=days)).isoformat()
    tags = national_tags(cc)
    out = []
    for r in rows:
        if r.running or not r.date or r.kind != "event" or not (today <= r.date <= end):
            continue
        if r.where in NOT_DEBATES or r.where not in tags or (r.item or {}).get("region"):
            continue
        if cd.is_private(r):
            continue
        it = r.item or {}
        kind = kind_of(it["key"]) if kind_of and it.get("kind") == "agenda" and it.get("key") else None
        why = reason_of(r, kind)
        if why:
            out.append((r, why))
    out.sort(key=lambda rw: (RANK.index(rw[1]), rw[0].date, rw[0].title))
    return out


def keys_of(row):
    """The IDs to find the row's subject by: its bill keys, then its point."""
    keys = list(row.board_keys or []) + list(row.keys or [])
    it = row.item or {}
    if it.get("watch_key"):
        keys.insert(0, it["watch_key"])
    if it.get("kind") == "agenda" and it.get("key"):
        keys.append("agenda:{0}".format(it["key"]))
    elif it.get("key"):
        keys.append(str(it["key"]))
    return list(dict.fromkeys(str(k) for k in keys if k))


def subject_for(conn, cc, row, config_dir=None):
    for key in keys_of(row):
        subs = dp.find_subjects(conn, cc, row.date, item=key, config_dir=config_dir)
        if subs:
            return subs[0], key
    return None, None


# --- the ledger --------------------------------------------------------------------

def ledger_path(cc, ledger_dir=None):
    return os.path.join(ledger_dir or LEDGER_DIR, "{0}.json".format(cc))


def load_ledger(cc, ledger_dir=None):
    try:
        with open(ledger_path(cc, ledger_dir), encoding="utf-8") as h:
            got = json.load(h)
        return got if isinstance(got, dict) else {}
    except (OSError, ValueError):
        return {}


def save_ledger(cc, ledger, ledger_dir=None):
    path = ledger_path(cc, ledger_dir)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as h:
        json.dump(ledger, h, ensure_ascii=False, indent=1, sort_keys=True)
        h.write("\n")


def answered(folder):
    """True once any ONSIDE: line of the folder's checklist has an answer."""
    path = os.path.join(folder, "checklist.md")
    if not os.path.exists(path):
        return False
    return bool(dp.parse_checklist(path))


# --- the staff summary -------------------------------------------------------------

LANGUAGE = {"en": "English", "es": "Spanish", "it": "Italian", "fr": "French", "de": "German",
            "nl": "Dutch", "pl": "Polish", "pt": "Portuguese", "hr": "Croatian", "sk": "Slovak",
            "hu": "Hungarian"}


def why_line(row, wl):
    if row.why:
        return ce.clean(row.why), "the session judge's why-line"
    it = row.item or {}
    if it.get("judge") is not None and ce.clean(it.get("judge_why")):
        return ce.clean(it.get("judge_why")), "the session judge's scoring note"
    if row.watched:
        w = ce.why_watched(it, wl) if it else None
        if w:
            return w, "the watchlist"
    return None, None


def render_summary(pack, row, reason, wl, page=None):
    """summary.md: the English staff summary of a pack in another language."""
    lang = LANGUAGE.get(pack["lang"], pack["lang"])
    when = cd.day_label(row.date)
    if row.clock is not None and 0 <= row.clock < 24 * 60:      # an unknown time sorts as 24:01
        when += ", {0:02d}:{1:02d}".format(row.clock // 60, row.clock % 60)
    also = ", ".join(cd.day_label(d) for d in row.also) if row.also else None
    where, detail = row.where.title(), ce.clean(row.detail)
    detail, _sep, also_items = (detail or "").partition("; also on the agenda: ")
    if detail:
        where = detail if dp.fold(detail).startswith(dp.fold(where)) else where + ", " + detail
    out = ["# Staff summary: {0}".format(dp.clip(pack["title"], 120)), "",
           "*In English for staff. The pack and the checklist are in {0}.*".format(lang), "",
           "- **Country:** {0}".format(pack["country"]),
           "- **When:** {0}{1}".format(when, " (then {0})".format(also) if also else ""),
           "- **Where:** {0}".format(where),
           "- **What:** {0}".format(dp.clip(row.title, 300))]
    if also_items:
        out.append("- **Also at that sitting, on our issues:** {0}".format(dp.clip(also_items, 400)))
    out.append("- **Bill or item:** {0}".format(", ".join(pack["bill_keys"])))
    if pack.get("areas"):
        out.append("- **Issues:** {0}".format(", ".join(
            dp.i18n.area_label("en", a) for a in pack["areas"])))
    out.append("- **Why this pack:** {0}.".format(
        REASONS[reason].format(score=row.score if row.score is not None else "-")))
    line, src = why_line(row, wl)
    if line:
        out.append("- **Why it matters** ({0}): {1}".format(src, line))
    if pack.get("url"):
        out.append("- **Source:** {0}".format(pack["url"]))
    out += ["", "## What the pack holds", ""]
    if pack["member_votes"]:
        out.append("- {0} recorded vote(s) on the bill ({1} decisive), {2} recent vote(s) on the "
                   "same issues.".format(len(pack["bill_votes"]), len(pack["decisive"]),
                                         len(pack["topic_votes"])))
        out.append("- {0} member(s) with a record on them; {1} broke with their group "
                   "(arithmetic on the record, never a stance).".format(
                       len(pack["members"]), len(pack["watch"])))
    else:
        out.append("- {0} recorded vote(s) on the bill as the edition states them; each member's "
                   "record is in the 5CA sheets and the profiles.".format(len(pack.get("own_votes") or [])))
    out.append("- Agenda: {0} slot(s) found ({1}).".format(len(pack["agenda"]), pack["agenda_state"]))
    out.append("- Placements: {0}.".format(
        "{0} confirmed reading(s) on these issues".format(pack["confirmed"]) if pack["confirmed"]
        else "awaiting sign-off (no confirmed reading on these issues), so nobody is placed"))
    out += ["", "## Before the debate", "",
            "Work through the checklist (checklist.md): write yes or no on each ONSIDE line. Blank is "
            "not agreement. Add the speakers once the list is published "
            "(tools/country_debate_pack.py --speakers).", "",
            "Built {0} by the {1} weekly (tools/country_debate_packs.py) from the store alone: nothing "
            "fetched, no AI called, nothing sent.".format(pack["today"], pack["country"])]
    if page:
        out += ["", "On the staff site: {0}".format(page)]
    return "\n".join(out).rstrip() + "\n"


# --- the run ----------------------------------------------------------------------

def run(conn, cc, today, config_dir=None, root=None, ledger_dir=None, max_new=MAX_PER_RUN,
        days=None, dry_run=False, log=print):
    """Make or refresh the country's packs. -> {"made": [...], "refreshed":
    [...], "kept": [...], "missed": [...], "triggers": n, "days": window}:
    folders made or refreshed, earlier packs of a bill whose debate has
    passed, and the titles of rows whose subject was not found. `days` is
    the look-ahead; None takes the edition's (window_days)."""
    if days is None:
        days = window_days(cc, config_dir)
    country = ce.adapter(cc)
    wl = ce.watchlist_of(country, config_dir)
    rows = ccd.timeline(conn, country, today, wl, config_dir)
    ledger = load_ledger(cc, ledger_dir)
    got = {"made": [], "refreshed": [], "kept": [], "missed": [], "triggers": 0, "days": days}
    found = triggers(rows, cc, today, days, agenda_kinds(conn, cc))
    got["triggers"] = len(found)
    done = set()
    for row, reason in found:
        if len(got["made"]) + len(got["refreshed"]) >= max_new:
            break
        subject, key = subject_for(conn, cc, row, config_dir)
        if subject is None:
            got["missed"].append(row.title)
            log("  [gap] {0} pack: no subject found for {1} ({2}); keys {3}".format(
                cc, dp.clip(row.title, 80), row.date, ", ".join(keys_of(row)) or "-"))
            continue
        if subject["subject"] in done:
            continue
        done.add(subject["subject"])
        pack = dp.assemble(conn, cc, row.date, subject, config_dir=config_dir, today=today)
        folder = dp.pack_dir(cc, row.date, pack["title"], root)
        prev = ledger.get(subject["subject"])
        if prev and prev.get("date", "") < today:
            # That debate has happened and its pack stands as it was; this
            # is a later one on the same bill, so a pack of its own.
            got["kept"].append(prev["folder"])
            prev = None
        old = os.path.join(root or dp.PACKS, prev["folder"]) if prev else None
        refreshed = bool(old and os.path.isdir(old))
        if dry_run:
            log("  {0} {1} {2}: {3} ({4})".format(cc, row.date, reason, dp.clip(pack["title"], 70),
                                                  "refresh" if refreshed else "new"))
            got["refreshed" if refreshed else "made"].append(folder)
            continue
        if refreshed and old != folder and not os.path.exists(folder):
            shutil.move(old, folder)                 # the debate moved: the pack follows
        keep = None
        if os.path.isdir(folder) and answered(folder):
            with open(os.path.join(folder, "checklist.md"), encoding="utf-8") as h:
                keep = h.read()
        dp.write_pack(pack, folder)
        if keep is not None:
            with open(os.path.join(folder, "checklist.md"), "w", encoding="utf-8") as h:
                h.write(keep)
        slug = os.path.basename(folder.rstrip(os.sep))
        page = "/{0}/debate-packs/{1}.html".format(cc, slug)
        with open(os.path.join(folder, "summary.md"), "w", encoding="utf-8") as h:
            h.write(render_summary(pack, row, reason, wl, page))
        with open(os.path.join(folder, "pack.json"), encoding="utf-8") as h:
            meta = json.load(h)
        meta.update(auto={"reason": reason, "score": row.score, "where": row.where,
                          "matched_by": key})
        with open(os.path.join(folder, "pack.json"), "w", encoding="utf-8") as h:
            json.dump(meta, h, ensure_ascii=False, indent=1)
        ledger[subject["subject"]] = {"folder": slug, "date": row.date, "reason": reason,
                                      "first_built": (prev or {}).get("first_built") or today,
                                      "built": today}
        got["refreshed" if refreshed else "made"].append(folder)
    if not dry_run and (ledger or os.path.exists(ledger_path(cc, ledger_dir))):
        save_ledger(cc, ledger, ledger_dir)
    return got

