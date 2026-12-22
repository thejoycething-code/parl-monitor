"""Top three moments after each sitting, from James Bot (22 December 2026).

Chris, 22 December 2026, after Connecticut Public's Public Meeting Monitor (it watches council meetings and posts up
to three newsworthy items per meeting to an internal Slack channel): "Can you build this into James Bot":

  * a capped Slack alert after each sitting or committee: the top three moments on our issues, each with speaker,
    quote and link, plus a clip where we can cut one;
  * prompts written by the people who use the tips, so campaigners in each country define what counts as
    newsworthy;
  * committees first, because that's where things get said that nobody else covers.

MOMENTS FROM MORE THAN ONE SOURCE. A source reads the store and returns moments, one per member's words on our
ground, each with its sitting (the meeting it belongs to). The sources today:

    uk-evidence     Westminster select committee evidence sessions (mp_events 'oe:' rows, tools/uk_oral_evidence.py)
    ie-committees   Oireachtas committees (ie_speeches, chamber 'committee', tools/ie_debates.py)
    uk-councils     UK city and county council meetings (uk_council_moments, the council thread's reader)

A source whose table this store lacks gives nothing, so a source another thread adds starts alerting on its own.

WHAT COUNTS AS NEWSWORTHY is each country's campaigners' own text, in config/newsworthy/<country>.md: plain words
for the judge, and three short lists (always worth a tip, people to watch, never send). The lists rank with no AI
at all; the words go to the free session judge (tools/session_judge.sh, the Mini's plan allowance, never the paid
API) when it runs, and its 0-3 score and one-line reason then decide. Without a judge score a moment is ranked on
the lists, on how firmly its speaker is placed on the issue in our 5CA sheet (both sides), and on its tier.

THE ALERT. One Slack message per sitting, at most three moments, one per speaker, posted by James Bot through the
CoS's own sender (as the Monday edition is, src/edition_thread.py). A moment the clip lane can cut (Westminster and
Oireachtas committees) is handed to James Bot's clip inbox with the alert as its thread, so the clip lands under it
a few minutes later. Every alert says it is an unchecked tip: check the official record before using it.

Nothing is posted while config/sitting-alerts.yaml has no channel: a run then writes the alerts it would have sent
to data/alerts/sitting-preview/. data/alerts/sittings-sent.json is the ledger (a sitting is alerted once);
data/alerts/sitting-judge.json keeps the judge's scores. Nothing here writes the store.
"""

from __future__ import annotations

import datetime
import json
import os
import re
import time

import yaml

from src import clip_suggest as cs

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(ROOT, "config", "sitting-alerts.yaml")
PROMPTS = os.path.join(ROOT, "config", "newsworthy")
ALERTS = os.path.join(ROOT, "data", "alerts")
SENT = os.path.join(ALERTS, "sittings-sent.json")
JUDGED = os.path.join(ALERTS, "sitting-judge.json")
PREVIEW = os.path.join(ALERTS, "sitting-preview")
QUEUE_MARKER = "<!-- sitting-alerts judge queue v1 -->"
KEEP_DAYS = 120
QUOTE_CHARS = 300

DEFAULTS = {"channel": None, "countries": ["uk", "ie"], "sources": ["uk-evidence", "ie-committees", "uk-councils"],
            "days": 21, "per_sitting": 3, "max_per_sitting": 6, "max_sittings_per_run": 6, "min_score": 4, "min_judge": 2,
            "clips": True, "max_clips_per_run": 6, "clip_inbox": "~/.james-bot-clips"}


def settings(path=None):
    try:
        with open(path or CONFIG, encoding="utf-8") as fh:
            got = yaml.safe_load(fh) or {}
    except OSError:
        got = {}
    return dict(DEFAULTS, **{k: v for k, v in got.items() if v is not None or k == "channel"})


# -- what counts as newsworthy: the campaigners' own words -------------------------------------------------------

LISTS = {"always": re.compile(r"always", re.I), "people": re.compile(r"people|watch", re.I),
         "never": re.compile(r"never", re.I)}


def prompt(country, folder=None):
    """{"text": the plain words for the judge, "always": [...], "people": [...], "never": [...], "by": ...} from
    config/newsworthy/<country>.md. Missing file: empty lists and no text."""
    out = {"text": "", "always": [], "people": [], "never": [], "by": ""}
    try:
        with open(os.path.join(folder or PROMPTS, "%s.md" % country), encoding="utf-8") as fh:
            body = fh.read()
    except OSError:
        return out
    section, words = None, []
    for line in body.splitlines():
        if line.startswith("## "):
            head = line[3:]
            section = next((k for k, rx in LISTS.items() if rx.search(head)), "text")
            continue
        if line.startswith("# "):
            continue
        m = re.match(r"\s*written by:\s*(.+)", line, re.I)
        if m:
            out["by"] = m.group(1).strip()
            continue
        if section in LISTS:
            item = re.sub(r"^\s*[-*]\s*", "", line).strip()
            if item and not item.startswith("<!--"):
                out[section].append(item)
        elif section == "text" and not line.strip().startswith("<!--"):
            words.append(line)
    out["text"] = "\n".join(words).strip()
    return out


def _has(text, phrase):
    return re.search(r"(?<![a-z])%s(?![a-z])" % re.escape(cs.fold(phrase)), cs.fold(text)) is not None


# -- the sources -------------------------------------------------------------------------------------------------

def _table(conn, name):
    return {r[1] for r in conn.execute("PRAGMA table_info(%s)" % name)}


def _areas(value):
    if isinstance(value, (list, tuple)):
        raw = value
    else:
        try:
            raw = json.loads(value or "[]")
        except (ValueError, TypeError):
            raw = re.findall(r"\d+", str(value or ""))
    out = []
    for a in raw if isinstance(raw, (list, tuple)) else []:
        try:
            out.append(int(a))
        except (TypeError, ValueError):
            continue
    return out


def _quote(text):
    q = re.sub(r"^(\.\.\.|…)\s*|\s*(\.\.\.|…)$", "", " ".join((text or "").split())).strip()
    if len(q) > QUOTE_CHARS:
        q = q[:QUOTE_CHARS].rsplit(" ", 1)[0] + "..."
    return q


_OE_LINE = re.compile(r"^Committee:\s*(.+?)\s+--\s+(.+?)(?:\s+\[.*\])?$")


def uk_evidence(conn, since):
    """Westminster select committee evidence: each member's turn on our ground (mp_events 'oe:<transcript>-<turn>')."""
    if not _table(conn, "mp_events"):
        return []
    out = []
    rows = conn.execute(
        "SELECT e.ref, e.date, e.line, e.areas, e.excerpt, m.name, m.party FROM mp_events e "
        "LEFT JOIN members m ON m.id = e.member_id WHERE e.kind = 'debate' AND e.ref LIKE 'oe:%' AND e.date >= ? "
        "ORDER BY e.date DESC", (since,)).fetchall()
    for ref, day, line, areas, excerpt, name, party in rows:
        oid = ref[3:].split("-")[0]
        m = _OE_LINE.match(line or "")
        committee, business = (m.group(1), m.group(2)) if m else ((line or "").replace("Committee: ", ""), "")
        out.append({"id": "uk-evidence:" + ref[3:], "source": "uk-evidence", "country": "uk", "kind": "committee",
                    "sitting": "uk-evidence:%s" % oid, "body": committee, "business": business, "date": day,
                    "speaker": name or "", "party": party or "", "role": "", "quote": _quote(excerpt),
                    "areas": _areas(areas), "tier": None, "sheet": "5ca",
                    "url": "https://committees.parliament.uk/oralevidence/%s/html/" % oid,
                    "clip_where": "at the %s" % committee})
    return out


def ie_committees(conn, since):
    """Oireachtas committees: all one member said in one section, on our ground (ie_speeches, chamber 'committee')."""
    if not _table(conn, "ie_speeches"):
        return []
    out = []
    rows = conn.execute(
        "SELECT speech_key, date, committee, section_title, speaker, party, role, excerpt, areas, tier, url, "
        "debate_uri FROM ie_speeches WHERE chamber = 'committee' AND date >= ? AND areas IS NOT NULL "
        "AND areas <> '[]' ORDER BY date DESC", (since,)).fetchall()
    for key, day, committee, title, speaker, party, role, excerpt, areas, tier, url, record in rows:
        record = record or key.split("/dbsect_")[0]
        out.append({"id": "ie-committees:" + key, "source": "ie-committees", "country": "ie", "kind": "committee",
                    "sitting": "ie-committees:%s" % record, "body": committee or "Oireachtas committee",
                    "business": title or "", "date": day, "speaker": speaker or "", "party": party or "",
                    "role": role or "", "quote": _quote(excerpt), "areas": _areas(areas), "tier": tier,
                    "sheet": "ie-5ca-dail", "url": url or "", "clip_where": "at the %s" % (committee or "committee")})
    return out


COUNCIL_ROLES = {"committee member", "member", "councillor", "co-opted member"}


def council_body(council, body):
    """"Horsham District Council" + "Council" -> "Horsham District Council, Full Council"; never the name twice."""
    if not body:
        return council
    if body.lower() in ("council", "full council", "council meeting", "meeting of the council"):
        return "%s, Full Council" % council
    if body.lower().startswith(council.lower()):
        return body
    return "%s, %s" % (council, body)


def uk_councils(conn, since):
    """UK city and county council meetings (uk_council_moments, the council thread's reader). No clip: the lane has no
    reader for council webcasts, so the link carries the time instead."""
    have = _table(conn, "uk_council_moments")
    if not have:
        return []

    def col(name):
        return name if name in have else "NULL"
    rows = conn.execute(
        "SELECT %s FROM uk_council_moments WHERE meeting_date >= ? ORDER BY meeting_date DESC" % ", ".join(
            col(c) for c in ("moment_id", "council", "council_name", "body", "meeting_id", "meeting_date",
                             "source_url", "speaker", "party", "role", "quote", "areas", "issues", "video_url",
                             "start_seconds")), (since,)).fetchall()
    out = []
    for (mid, council, cname, body, meeting, day, url, speaker, party, role, quote, areas, issues, video,
         start) in rows:
        link = video or url or ""
        if video and start not in (None, ""):
            try:
                link = "%s%st=%d" % (video, "&" if "?" in video else "#", int(float(start)))
            except (TypeError, ValueError):
                pass
        out.append({"id": "uk-councils:%s" % (mid or "%s-%s-%s" % (council, meeting, abs(hash(quote)))),
                    "source": "uk-councils", "country": "uk", "kind": "council",
                    "sitting": "uk-councils:%s:%s" % (council, meeting),
                    "body": council_body(cname or council or "", body or ""), "business": "", "date": day,
                    # most minutes say "Members": an unnamed moment is the minutes' own (Chris, 22 Dec 2026)
                    "speaker": speaker or "From the minutes", "party": party or "",
                    "role": "" if (role or "").lower() in COUNCIL_ROLES else (role or ""), "quote": _quote(quote),
                    "areas": _areas(areas) or _areas(issues), "tier": None, "sheet": None, "url": link,
                    "clip_where": None})
    return out


SOURCES = {"uk-evidence": uk_evidence, "ie-committees": ie_committees, "uk-councils": uk_councils}
# Committees first: when more sittings are due than one run sends, committees go before councils.
KIND_ORDER = {"committee": 0, "council": 1}


def moments(conn, since, sources=None, countries=None, log=print):
    out = []
    for name in sources or DEFAULTS["sources"]:
        reader = SOURCES.get(name)
        if not reader:
            log("  sitting alerts: no source %r" % name)
            continue
        try:
            got = reader(conn, since)
        except Exception as exc:                        # noqa: BLE001 - one source's table, not the run
            log("  [gap] sitting alerts: %s: %s" % (name, exc))
            continue
        out.extend(m for m in got if not countries or m["country"] in countries)
    return [m for m in out if m["quote"] and m["speaker"]]


# -- ranking -----------------------------------------------------------------------------------------------------

def rank(m, rules, placed, area_names):
    """(score, why) with no AI: the campaigners' lists, the speaker's 5CA placement on the issue (either side), tier.
    None when the campaigners' 'never' list rules it out."""
    text = " ".join((m["quote"], m.get("body") or "", m.get("business") or ""))
    if any(_has(text, w) or _has(m["speaker"], w) for w in rules.get("never") or []):
        return None, ""
    score, why = 0, []
    hit = [w for w in rules.get("always") or [] if _has(text, w)]
    if hit:
        score += 4
        why.append("on your list: %s" % hit[0])
    if any(_has(m["speaker"], p) for p in rules.get("people") or []):
        score += 4
        why.append("%s is on your watch list" % cs.display_name(m["speaker"]))
    value, issue = cs.placement(placed, m["speaker"], m["areas"], area_names) if placed else (None, "")
    if value:
        score += 2 * abs(value)
        why.append("%s on %s in our 5CA" % ({2: "++", 1: "+", -1: "-", -2: "--"}[value], issue))
    score += {1: 2, 2: 1}.get(m.get("tier"), 1)
    if m["areas"]:
        score += 1
    return score, "; ".join(why)


def pick(found, judged, rules_of, placements_of, area_names, conf):
    """{sitting: [moment, ...]} the top `per_sitting` moments of each sitting, one per speaker, best first."""
    groups = {}
    for m in found:
        rules = rules_of(m["country"])
        score, why = rank(m, rules, placements_of(m.get("sheet")), area_names)
        if score is None:
            continue
        j = judged.get(m["id"])
        if j:
            if j["score"] < conf["min_judge"]:
                continue
            m = dict(m, score=10 * j["score"] + score, why=j["why"], judged=True)
        else:
            if score < conf["min_score"]:
                continue
            m = dict(m, score=score, why=why, judged=False)
        groups.setdefault(m["sitting"], []).append(m)
    out = {}
    for sitting, ms in groups.items():
        seen, top = set(), []
        for m in sorted(ms, key=lambda x: (-x["score"], x["id"])):
            k = cs.name_key(m["speaker"])
            if k in seen:
                continue
            seen.add(k)
            top.append(m)
        # Past the usual three, only moments the judge gave its top mark (Chris, 22 December 2026: "You can do more
        # than three if it makes sense to do so"), up to max_per_sitting.
        keep = top[:conf["per_sitting"]]
        keep += [m for m in top[conf["per_sitting"]:] if m.get("judged") and m["score"] >= 30][
            :max(0, conf.get("max_per_sitting", conf["per_sitting"]) - len(keep))]
        out[sitting] = keep
    return out


# -- the ledgers -------------------------------------------------------------------------------------------------

def _load(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def _save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1, sort_keys=True, ensure_ascii=False)
        fh.write("\n")
    os.replace(tmp, path)


def prune(sent, today, keep=KEEP_DAYS):
    edge = (today - datetime.timedelta(days=keep)).isoformat()
    return {k: v for k, v in sent.items() if (v.get("date") or "") >= edge}


# -- the message -------------------------------------------------------------------------------------------------

COUNTRY = {"uk": "UK", "ie": "Ireland"}
KIND = {"committee": "committee", "council": "council meeting"}


def _day(iso):
    d = datetime.date.fromisoformat(str(iso)[:10])
    return "%s %d %s" % (d.strftime("%a"), d.day, d.strftime("%B %Y"))


def _who(m):
    who = cs.display_name(m["speaker"])
    extra = ", ".join(p for p in (m.get("party"), m.get("role") if m.get("role") and
                                  m["role"].lower() not in ("member", "") else "") if p)
    return "%s (%s)" % (who, extra) if extra else who


def message(sitting, top, clipping=()):
    """The Slack text (mrkdwn) for one sitting's alert. No em dashes; British spelling."""
    first = top[0]
    head = "*Top %d from the %s*, %s, %s" % (len(top), first["body"], COUNTRY.get(first["country"],
                                                                                first["country"].upper()),
                                             _day(first["date"]))
    if len(top) == 1:
        head = head.replace("*Top 1 from", "*One to watch from")
    lines = [head]
    if first.get("business"):
        lines.append("_%s_" % first["business"])
    lines.append("")
    for n, m in enumerate(top, 1):
        link = " <%s|record>" % m["url"] if m.get("url") else ""
        lines.append("%d. *%s*: \u201c%s\u201d%s" % (n, _who(m), m["quote"], link))
        if m.get("why"):
            lines.append("    " + m["why"][:1].upper() + m["why"][1:])
    lines.append("")
    note = "Unchecked tip: check the official record before using it."
    if clipping:
        nums = [str(top.index(m) + 1) for m in clipping]
        note += (" A clip of %s follows in this thread." % nums[0] if len(nums) == 1 else
                 " Clips of all %d follow in this thread." % len(nums) if len(nums) == len(top) else
                 " Clips of %s follow in this thread." % (", ".join(nums[:-1]) + " and " + nums[-1]))
    lines.append("_%s_" % note)
    return "\n".join(lines).replace("\u2014", ",")


def clip_text(m):
    d = datetime.date.fromisoformat(str(m["date"])[:10])
    return "clip %s %s on %d %s %d" % (cs.display_name(m["speaker"]), m["clip_where"], d.day, d.strftime("%B"),
                                       d.year)


def drop_clip(folder, channel, thread_ts, n, m):
    """Hand one moment to James Bot's clip inbox (src/slack_clips.inbox) as a new request in the alert's thread.
    The tag's own ts is the alert's with a digit added: unique, and never sent to Slack (answers go to the
    thread); `fresh` keeps the lane from reading it as a change to the thread's earlier clip."""
    folder = os.path.expanduser(folder)
    os.makedirs(folder, exist_ok=True)
    ts = "%s%d" % (thread_ts, n)
    tag = {"channel": channel, "ts": ts, "thread_ts": thread_ts, "text": clip_text(m), "user": None, "fresh": True}
    path = os.path.join(folder, "sitting-%s.json" % ts.replace(".", ""))
    with open(path + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(tag, fh)
    os.replace(path + ".tmp", path)
    return path


# -- the judge's queue (tools/session_judge.sh) ------------------------------------------------------------------

JUDGE_PROMPT = """You pick tips for CitizenGO campaigners from what was said at parliamentary committees and council
meetings. Each item is one person's words at one meeting. Score each one on how newsworthy it is FOR THE CAMPAIGNERS
OF ITS COUNTRY, using their own definition below. 3 = a tip they would act on today (a story, a clip, a reply).
2 = worth their attention. 1 = background. 0 = not for them. Score allies and opponents alike: a strong claim
against us is as newsworthy as one for us. The why-line says in one sentence what makes it a tip (the claim, the
admission, the commitment), British spelling, no em dashes.

What each country's campaigners count as newsworthy, in their words:
{rules}"""


class _Item:
    def __init__(self, m):
        self.id = m["id"]
        self.title = "%s, %s, %s (%s)" % (m["body"], m.get("business") or "", m["date"], m["country"])
        self.text = "%s: %s" % (_who(m), m["quote"])
        self.tier = m.get("tier") or "-"
        self.issue_areas = m["areas"]


def queue_out(found, judged, path, limit, countries, folder=None):
    from src import session_queue
    rules = "\n\n".join("%s:\n%s" % (COUNTRY.get(c, c), prompt(c, folder)["text"] or "(no definition yet)")
                        for c in countries)
    todo = [m for m in found if m["id"] not in judged][:max(0, limit)]
    return session_queue.write_queue(path, [_Item(m) for m in todo], "Sitting alerts judge queue", QUEUE_MARKER,
                                     JUDGE_PROMPT.format(rules=rules))


def queue_in(path, judged, today):
    from src import session_queue
    results, refused, blank = session_queue.read_queue(path, QUEUE_MARKER)
    for r in results:
        judged[r.id] = {"score": r.score, "why": r.why, "date": today.isoformat()}
    return len(results), refused, blank


# -- the run -----------------------------------------------------------------------------------------------------

def run(conn, today=None, conf=None, post=None, log=print, prompts=None, five_ca=None, sent_path=SENT,
        judged_path=JUDGED, preview_dir=PREVIEW):
    """Send (or preview) the alerts due. `post(channel, text, thread_ts=None)` -> ts or None. Returns a summary."""
    from src.digest import AREA_NAMES as area_names
    conf = conf or settings()
    today = today or datetime.date.today()
    since = (today - datetime.timedelta(days=conf["days"])).isoformat()
    sent = prune(_load(sent_path), today)
    judged = _load(judged_path)
    found = [m for m in moments(conn, since, conf["sources"], conf["countries"], log=log)
             if m["sitting"] not in sent]
    rules_cache, sheet_cache = {}, {}

    def rules_of(c):
        if c not in rules_cache:
            rules_cache[c] = prompt(c, prompts)
        return rules_cache[c]

    def placements_of(sheet):
        if not sheet:
            return {}
        if sheet not in sheet_cache:
            sheet_cache[sheet] = cs.placements(sheet, five_ca)
        return sheet_cache[sheet]

    picked = pick(found, judged, rules_of, placements_of, area_names, conf)
    # committees first, then newest first within each kind
    due = sorted((s for s in picked if picked[s]), key=lambda s: (KIND_ORDER.get(picked[s][0]["kind"], 9),
                                     -datetime.date.fromisoformat(picked[s][0]["date"][:10]).toordinal()))
    due = due[:conf["max_sittings_per_run"]]
    channel, clips_left, done, previews = conf.get("channel"), conf["max_clips_per_run"], [], []
    for sitting in due:
        top = picked[sitting]
        clipping = [m for m in top if conf["clips"] and m.get("clip_where")][:max(0, clips_left)]
        text = message(sitting, top, clipping if channel else ())
        if not channel:
            previews.append(text)
            continue
        got = post(channel, text)
        ts, where = (got if isinstance(got, tuple) else (got, channel))
        if not ts:
            log("  [gap] sitting alert %s not posted" % sitting)
            continue
        for n, m in enumerate(clipping, 1):
            drop_clip(conf["clip_inbox"], where or channel, ts, n, m)
        clips_left -= len(clipping)
        sent[sitting] = {"date": top[0]["date"], "sent": today.isoformat(), "ts": ts,
                         "moments": [m["id"] for m in top], "body": top[0]["body"],
                         "country": top[0]["country"], "business": top[0].get("business") or "",
                         "top": [{"who": _who(m), "quote": m["quote"], "url": m.get("url") or "",
                                  "why": m.get("why") or "", "clip": m in clipping} for m in top]}
        done.append(sitting)
    if channel:
        _save(sent_path, sent)
    elif previews:
        os.makedirs(preview_dir, exist_ok=True)
        path = os.path.join(preview_dir, "%s.md" % today.isoformat())
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("# Sitting alerts that would have been sent, %s\n\n" % today.isoformat())
            fh.write("No channel is set in config/sitting-alerts.yaml, so nothing was posted.\n\n")
            fh.write("\n\n---\n\n".join(previews) + "\n")
        log("sitting alerts: no channel set; %d alert(s) previewed in %s" % (len(previews), path))
    log("sitting alerts: %d moment(s) from %d unsent sitting(s); %d sent" % (
        len(found), len({m["sitting"] for m in found}), len(done)))
    return {"sent": done, "previewed": len(previews), "moments": len(found)}


def resolve_channel(channel, secrets=None):
    """'dm' -> Chris's Slack user id (slack_dm_user_id in config/secrets.yaml, as the same-day alerts use), so
    James Bot posts in his DM with Chris; anything else as it is. None when 'dm' has no id."""
    if str(channel or "").strip().lower() != "dm":
        return channel
    if secrets is None:
        from src import publish
        secrets = publish.load_secrets()
    return (secrets or {}).get("slack_dm_user_id") or None


def james_bot_post(sender=None, runner=None):
    """post(channel, text) through the CoS's sender (src/edition_thread), or None when it isn't on this machine."""
    import subprocess
    from src import edition_thread as et
    if sender:
        et.SENDER = sender
    if not os.path.exists(et.SENDER):
        return None
    run_ = runner or subprocess.run
    rc, _ = et._run(["configured"], "", run_)
    if rc != 0:
        return None

    def post(channel, text, thread_ts=None):
        args = ["post", channel, "--no-joke"] + (["--thread", thread_ts] if thread_ts else [])
        rc, out = et._run(args, text, run_)
        time.sleep(1)
        # a DM posted to a user id comes back with the DM's own channel id, which the clip lane's replies need
        return (out.get("ts"), out.get("channel") or channel) if rc == 0 else (None, None)
    return post


# -- the weekly review task in Asana (Chris, 22 December 2026) ---------------------------------------------------
#
# "Maybe create a weekly task for me to review them also. Place in weekly meetings - the UK project", then, once it
# repeated weekly: "Can you have James Bot add the consultations and details into that document." The task
# "Review James Bot's top-three committee alerts from the week" in the 🇬🇧 EN GB Weekly Meeting agenda project
# repeats, so each week's copy is a new task: the open one with that name is found and its description rewritten
# with the alerts sent in the last seven days (every moment in full) and the consultations and calls for evidence
# open on our issues. The task is only edited, never created or completed.

ASANA_PROJECT = "1211423235936092"
ASANA_TASK = "Review James Bot's top-three committee alerts from the week"
ASANA_API = "https://app.asana.com/api/1.0"
CONSULTATIONS_SHOWN = 15

INTRO = ("<strong>What to review</strong>: were the three picks per committee the right ones, anything missed or "
         "sent that shouldn't have been; did the clips arrive and look right; changes to the UK or Irish "
         "\u201cwhat counts as newsworthy\u201d wording (config/newsworthy/uk.md, ie.md), ideally written by the "
         "campaigners; after the trial, which staff channel and which countries next.")


def _esc(text):
    import html
    return html.escape(str(text or ""), quote=True)


def _link(url, text):
    return '<a href="%s">%s</a>' % (_esc(url), _esc(text)) if url and url.startswith("https://") else _esc(text)


def week_sent(sent, today, days=7):
    edge = (today - datetime.timedelta(days=days)).isoformat()
    return sorted(((k, v) for k, v in sent.items() if (v.get("sent") or "") >= edge),
                  key=lambda kv: (kv[1].get("sent") or "", kv[1].get("date") or ""), reverse=True)


def open_consultations(conn, today, limit=CONSULTATIONS_SHOWN):
    """Open tier-1 consultations and calls for evidence, soonest closing first (src/consultations_page)."""
    from src import consultations_page
    out = []
    for row in consultations_page.entries(conn):
        if row.get("x") or row.get("tr") != 1:
            continue
        closes = (row.get("cl") or "")[:10]
        if closes and closes < today.isoformat():
            continue
        out.append(row)
    out.sort(key=lambda r: ((r.get("cl") or "9999")[:10], r.get("t") or ""))
    return out[:limit]


def week_notes(sent, consultations, today):
    """The review task's description (Asana html_notes)."""
    parts = ["<body>", INTRO, "\n\n<h2>Alerts sent in the last seven days (updated %s)</h2>" % _day(today.isoformat())]
    week = week_sent(sent, today)
    if not week:
        parts.append("\nNone yet this week.")
    for _key, v in week:
        title = "%s, %s, %s" % (v.get("body") or "Committee", COUNTRY.get(v.get("country"), v.get("country") or ""),
                                _day(v["date"]) if v.get("date") else "")
        parts.append("\n<strong>%s</strong>" % _esc(title))
        if v.get("business"):
            parts.append("\n<em>%s</em>" % _esc(v["business"]))
        items = []
        for m in v.get("top") or []:
            line = "<strong>%s</strong>: \u201c%s\u201d %s" % (_esc(m.get("who")), _esc(m.get("quote")),
                                                              _link(m.get("url"), "record"))
            if m.get("why"):
                line += "\n%s" % _esc(m["why"])
            if m.get("clip"):
                line += "\nClip asked for in James Bot's thread."
            items.append("<li>%s</li>" % line)
        if items:
            parts.append("<ol>%s</ol>" % "".join(items))
        else:
            parts.append("\n(sent before details were kept: see James Bot's DM)\n")
    parts.append("\n<h2>Consultations and calls for evidence open on our issues</h2>")
    if not consultations:
        parts.append("\nNone open.")
    else:
        items = []
        for r in consultations:
            closes = (r.get("cl") or "")[:10]
            when = "closes %s" % _day(closes) if closes else "no closing date given"
            items.append("<li>%s, %s (%s)%s</li>" % (
                _link(r.get("u"), r.get("t")), _esc(r.get("w") or ""), when,
                ": " + _esc(", ".join(r.get("a") or [])) if r.get("a") else ""))
        parts.append("<ul>%s</ul>" % "".join(items))
    parts.append("\nWritten by the Parliamentary Monitor (src/sitting_alerts.py, docs/sitting-alerts.md).</body>")
    return "".join(parts).replace("\u2014", ",")


def _asana(method, path, pat, payload=None, opener=None):  # pragma: no cover - network unless opener given
    if opener:
        return opener(method, path, payload)
    import urllib.request
    req = urllib.request.Request(ASANA_API + path, method=method,
                                 data=json.dumps(payload).encode("utf-8") if payload is not None else None,
                                 headers={"Authorization": "Bearer " + pat,
                                          "Content-Type": "application/json; charset=utf-8"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def update_review_task(conn, secrets, today=None, sent_path=SENT, opener=None, log=print):
    """Rewrite the open weekly review task's description. Returns {"task": gid} or {"skipped"/"error": why}."""
    today = today or datetime.date.today()
    pat = (secrets or {}).get("asana_pat")
    if not pat:
        return {"skipped": "asana_pat missing from config/secrets.yaml"}
    try:
        got = _asana("GET", "/projects/%s/tasks?completed_since=now&opt_fields=name&limit=100" % ASANA_PROJECT,
                     pat, opener=opener)
        task = next((t for t in got.get("data") or [] if (t.get("name") or "").strip() == ASANA_TASK), None)
        if not task:
            return {"skipped": "no open task named %r in the weekly meeting project" % ASANA_TASK}
        try:
            cons = open_consultations(conn, today)
        except Exception as exc:                    # noqa: BLE001 - the alerts still go in
            log("  [gap] sitting alerts: consultations: %s" % exc)
            cons = []
        notes = week_notes(prune(_load(sent_path), today), cons, today)
        _asana("PUT", "/tasks/%s" % task["gid"], pat, {"data": {"html_notes": notes}}, opener=opener)
        return {"task": task["gid"], "consultations": len(cons)}
    except Exception as exc:                        # noqa: BLE001
        return {"error": "Asana: %s" % exc}
