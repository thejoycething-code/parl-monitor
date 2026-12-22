"""Clip requests from Slack: tag James Bot with the speech, get the clip back.

Chris, 1 December 2026: "Can you make videos by request if someone tags James
Bot with the necessary speech", then "build it".

Someone writes, in a channel the Monitor's Slack app reads:

    @James Bot https://parliamentlive.tv/Event/Index/<guid>?in=14:05:10 to 14:07:40 Danny Kruger
    @James Bot https://www.oireachtas.ie/en/oireachtas-tv/video-on-demand/dail/2026-11-26/ 12:03:10-12:05:00

`tools/live_clip.py serve` (the Mini's clip-requests lane, 07:30-23:30) looks
for new mentions every minute, answers in the thread that it is cutting,
turns the message into the same request the Key debate today page sends
(partner_site/api/live.js), cuts it with cut_request, and answers in the
thread with the clip and the page. A message it cannot read gets a short
answer saying what to send.

Reading, wherever James Bot is tagged (Chris, 3 December 2026: "ensure James
Bot can do it whereever tagged"): James Bot's own listener (the CoS agent's
agent.py on the Mini, Socket Mode, app_mention and DMs) drops each tag that
carries a Parliament TV or Oireachtas TV link into the inbox folder
(config/live-clip.yaml `slack.inbox`) as one JSON file, {channel, ts,
thread_ts, text, user}; `inbox` reads and removes them. Any channel James Bot
is in, thread replies and DMs included; nothing is polled.

Reading by polling (the older way, off while `slack.channels` is empty): the Monitor's own Slack app (slack_bot_token, which needs the
channels:history scope, and groups:history for a private channel) reads the
channels in config/live-clip.yaml `slack.channels`, and keeps only messages
that mention one of `slack.mention_ids` (James Bot's Slack user id). A tag
inside a thread reply is not seen: tag James Bot in a new message.

Answering: as James Bot, through the CoS's own sender (slack_bot.py clip-reply, which
posts only in a thread his listener handed over, else post; the
Monitor holds no James Bot token, src/edition_thread.py), falling back to the
Monitor's app when the sender is not on this machine.

Nothing is posted anywhere else: the clips stay on the staff site.
"""

import json
import os
import re
import subprocess
import urllib.parse
import urllib.request

from src import clip_describe as cd
from src import livewatch as lw
from src import oireachtas_tv as otv

SENDER = os.environ.get("JAMES_BOT_SENDER") or os.path.expanduser(
    "~/Claude/os/automation/cos-agent/slack-app/slack_bot.py")

HELP = ("Say whose speech, and if you like the day, the subject and the shapes: "
        "`Danny Kruger's speech on assisted dying yesterday`, `Mary Lou McDonald at Leaders' Questions on "
        "Tuesday, 9:16`, `the whole of Jas Athwal's speech on 2 December, all shapes`. I cut about a minute "
        "of the best part unless you ask for the whole speech; 4:5 unless you ask for 16:9, square or 9:16. "
        "With a Parliament TV link and no name I listen to the sitting and choose: `the strongest exchange on "
        "parents' rights` and the link. "
        "For an exact stretch, send the Parliament TV or Oireachtas TV link and the start and end times.")

_URL = re.compile(r"<(https?://[^>|\s]+)(?:\|[^>]*)?>|(https?://\S+)")
_TIME = re.compile(r"(?<![\d:])(\d{1,2}:\d{2}(?::\d{2})?)(?![\d:])")
_MENTION = re.compile(r"<[@#!][^>]*>")
_FILLER = {"from", "to", "until", "till", "and", "clip", "please", "pls", "speech", "by", "of", "the",
           "a", "cut", "can", "you", "me", "this", "that", "for", "at", "between", "in", "on"}


def _hms(t):
    """An Irish clock time: '14:05' -> '14:05:00'; '14:05:10' stays. (A UK time
    is an offset into the recording and keeps its own shape: '2:10' is two
    minutes ten, as the page's form reads it.)"""
    return t if t.count(":") == 2 else t + ":00"


def parse(text):
    """A Slack message -> (request dict, None) or (None, the reason)."""
    text = text or ""
    link = None
    for m in _URL.finditer(text):
        u = (m.group(1) or m.group(2) or "").rstrip(".,;)")
        if lw.parse_link(u)[0] or otv.is_link(u):
            link = u
            break
    if not link:
        return None, "I couldn't find a Parliament TV or Oireachtas TV link."
    rest = _URL.sub(" ", _MENTION.sub(" ", text))
    for pattern, _key in cd.SHAPE_WORDS:                      # "9:16" is a shape, not a time
        rest = re.sub(pattern, " ", rest, flags=re.I)
    times = _TIME.findall(rest)
    words = [w for w in re.split(r"[\s,;:\-\u2013]+", _TIME.sub(" ", rest)) if w]
    name = " ".join(w for w in words if w.lower() not in _FILLER and re.match(r"[A-Z\u00c0-\u00de]", w))[:80]
    if otv.is_link(link):
        if len(times) < 2:
            return None, "For Oireachtas TV I need a start and an end, as Irish clock times."
        start_in, end_in = _hms(times[0]), _hms(times[1])
    else:
        _guid, in_link = lw.parse_link(link)
        if len(times) >= 2:
            start_in, end_in = times[0], times[1]
        elif len(times) == 1 and in_link is not None:
            start_in, end_in = "", times[0]
        else:
            return None, "I need a start and an end time."
    return {"kind": "archive", "link": link, "start_in": start_in, "end_in": end_in, "name": name,
            "shapes": cd.shapes(text), "clean": cd.clean(text)}, None


def speaker_named(words, people):
    """The member `parse`'s capitalised words name, or "". A name is never a guess: "Live demo here: <link> 1:55:02 to
    1:56:07" made "Live" the speaker, on the clip's answer and its text for X (16 December 2026)."""
    member = cd.find_member(words, people) if words else None
    return member["name"] if member else ""


# -- Slack ---------------------------------------------------------------------

def _get(method, params, token, opener=None):  # pragma: no cover - network
    url = "https://slack.com/api/%s?%s" % (method, urllib.parse.urlencode(params))
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + token})
    with (opener or urllib.request.urlopen)(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _post(method, payload, token):  # pragma: no cover - network
    req = urllib.request.Request("https://slack.com/api/" + method, data=json.dumps(payload).encode("utf-8"),
                                 headers={"Authorization": "Bearer " + token,
                                          "Content-Type": "application/json; charset=utf-8"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def mentions(token, channels, mention_ids, state, get=_get, log=print):
    """New messages tagging James Bot, oldest first: [{channel, ts, text, user}].

    `state` {channel: last ts seen} is updated in place. The first look at a
    channel only marks where it starts, so old tags are never cut."""
    tags = ["<@%s>" % i for i in mention_ids or []]
    out = []
    for ch in channels or []:
        since = state.get(ch)
        got = get("conversations.history", {"channel": ch, "limit": 50, **({"oldest": since} if since else {})},
                  token)
        if not got.get("ok"):
            log("  slack: %s: %s" % (ch, got.get("error")))
            continue
        msgs = got.get("messages") or []
        if msgs:
            state[ch] = max(m.get("ts", "0") for m in msgs + [{"ts": since or "0"}])
        if since is None:
            continue
        for m in sorted(msgs, key=lambda m: float(m.get("ts", 0))):
            if m.get("bot_id") or m.get("subtype"):
                continue
            if any(t in (m.get("text") or "") for t in tags):
                out.append({"channel": ch, "ts": m["ts"], "text": m.get("text") or "", "user": m.get("user")})
    return out


def inbox(folder, log=print):
    """The tags James Bot's listener dropped in `folder`, oldest first; each file
    is removed once read. `back`: handed back by the hearer (src/heard.py), so a
    tag seen before that is still owed its clip."""
    out = []
    try:
        names = sorted(n for n in os.listdir(folder) if n.endswith(".json"))
    except OSError:
        return out
    for name in names:
        path = os.path.join(folder, name)
        try:
            with open(path, encoding="utf-8") as fh:
                tag = json.load(fh)
        except (OSError, ValueError) as exc:
            log("  slack inbox: %s: %s" % (name, exc))
            tag = None
        try:
            os.remove(path)
        except OSError:
            continue
        if isinstance(tag, dict) and tag.get("channel") and tag.get("ts"):
            item = {"channel": tag["channel"], "ts": str(tag["ts"]),
                    "thread_ts": str(tag.get("thread_ts") or tag["ts"]),
                    "text": tag.get("text") or "", "user": tag.get("user")}
            if name.startswith("heard-"):
                item["back"] = True
            if tag.get("fresh"):                    # a new request in its thread (src/sitting_alerts.drop_clip)
                item["fresh"] = True
            if tag.get("files") or tag.get("file_error"):  # a video attached (src/file_clips.py)
                item["files"] = list(tag.get("files") or [])
                item["file_error"] = tag.get("file_error") or ""
            out.append(item)
    return sorted(out, key=lambda t: float(t["ts"]))


_BROADCAST = re.compile(r"<!(?:channel|here|everyone)(?:\|[^>]*)?>")


def not_announcements(tags, log=print):
    """The tags that aren't a post to the whole channel. An announcement (@channel, @here, @everyone) that names
    James Bot in its examples isn't a clip request: he answered two of them "Whose speech?" (#cluster-3,
    11 December 2026; 16 December). A tag of him alone, in its thread or anywhere, is still taken."""
    out = []
    for tag in tags:
        if _BROADCAST.search(tag.get("text") or ""):
            log("  slack: %s/%s is an announcement to the whole channel: not a clip request"
                % (tag.get("channel"), tag.get("ts")))
            continue
        out.append(tag)
    return out


def once(tags, seen, keep=1000, log=print):
    """The tags not taken before. `seen` (["channel/ts"], the newest `keep`) is updated in place.

    Slack sends a mention again each time its message is edited, with the same ts, so an edited tag was cut and
    answered twice (16 December 2026). A tag the hearer hands back is let through: it has had no clip yet."""
    out = []
    for tag in tags:
        key = "%s/%s" % (tag["channel"], tag["ts"])
        if key in seen and not tag.get("back"):
            log("  slack: %s was taken already (its message was edited): not answered again" % key)
            continue
        if key not in seen:
            seen.append(key)
        out.append(tag)
    del seen[:-keep]
    return out


def reply(channel, thread_ts, text, token=None, runner=subprocess.run, sender=None):
    """Answer in the thread as James Bot; else as the Monitor's app. -> True when sent."""
    sender = sender or SENDER
    if sender and os.path.isfile(sender):
        # clip-reply: any channel or DM where James Bot's listener handed a clip tag
        # over; post: his approved channels (an older sender has only this)
        for how in (["clip-reply", channel, thread_ts], ["post", channel, "--thread", thread_ts, "--no-joke"]):
            try:
                proc = runner([os.environ.get("PYTHON", "python3"), sender] + how, input=text,
                              capture_output=True, text=True, timeout=120)
                last = (proc.stdout or "").strip().splitlines()[-1:] or ["{}"]
                if proc.returncode == 0 and json.loads(last[0]).get("ok"):
                    return True
            except Exception:  # noqa: BLE001  try the next way, then the Monitor's own app
                pass
    if token:
        try:
            return bool(_post("chat.postMessage", {"channel": channel, "thread_ts": thread_ts, "text": text,
                                                   "unfurl_links": False}, token).get("ok"))
        except Exception:  # noqa: BLE001
            return False
    return False


def _brand_label(brand):
    from src import socialcut as sc
    return (sc.BRANDS.get(brand or "citizengo") or sc.BRANDS["citizengo"])["label"]


def answer(clip, page_url, shapes=None, found="", attached=False):
    """The thread's answer once the clip is cut: what was found, the shapes
    attached (4:5 unless others were asked for), and where the rest are."""
    shapes = shapes or [cd.DEFAULT_SHAPE]
    who = lw.who_of(clip.get("member")) or lw.who_of(clip.get("speaker"))
    secs = clip.get("seconds") or (clip.get("end", 0) - clip.get("start", 0))
    names = ", ".join(cd.SHAPE_NAMES[k] for k in shapes)
    style = ("clean: no logo, name or captions" if clip.get("clean")
             else "played as broadcast, nothing added, as its terms require: put the credit below in the post"
             if clip.get("playback") else "trimmed only, with captions and the source's credit, as its terms require"
             + ("; HazteOir's name goes in the post text, not on the picture" if clip.get("brand") == "hazteoir" else "")
             if clip.get("trim_only") else "with captions and %s" % _brand_label(clip.get("brand")))
    head = "Your clip is ready%s (%s, %s, %s)." % (": " + who if who else "", cd.length(secs), names, style)
    lines = [head]
    if found:
        lines.append("Found: " + found + ".")
    whole = clip.get("speech_seconds")
    if whole and whole > secs + 5:
        lines.append("That's the best %s of a %s speech: ask for \"the whole speech\" to get all of it."
                     % (cd.length(secs), cd.length(whole)))
    if clip.get("note"):
        lines.append("(%s%s.)" % (clip["note"][0].upper(), clip["note"][1:]))
    if clip.get("framing"):                                 # the face check (src/speakercrop.py): never silently
        lines.append(clip["framing"] + ".")
    others = [cd.SHAPE_NAMES[k] for k in cd.ALL_SHAPES if k not in shapes]
    if clip.get("local_only"):
        # cut from a file someone sent (src/file_clips.py): nothing goes on the page
        if others:
            lines.append("For %s, say so in this thread (\"now 16:9\")." % ", ".join(others))
    elif attached:
        lines.append("Every shape (%s too, and the captions file) is on the page: %s"
                     % (", ".join(others), page_url) if others else "Captions file and raw cut on the page: "
                     + page_url)
    else:
        lines.append("Download %s, and every other shape, from the page: %s" % (names, page_url))
    if clip.get("link"):
        lines.append("Source: " + clip["link"])
    if clip.get("post_credit"):
        lines.append(clip["post_credit"])
    if clip.get("x_text"):
        lines.append("Text for X:\n> " + clip["x_text"].replace("\n", "\n> "))
    return "\n".join(lines)


# -- a reply in a clip thread: the same request again, changed ------------------
#
# Chris, 3 December 2026 (through the project's assistant): replies inside a
# thread James Bot handed to the clip tool ("try again", "now as 16:9", "make
# it longer", "start at 1:12:40") go to the clip tool, reusing the thread's
# request with the change. Rules only, no model.

FOLLOW_HELP = ("In this thread I can: try again; change the shape (\"now 16:9\", \"square and 9:16\", \"all "
               "shapes\"); make it longer (\"the whole speech\") or shorter (\"just the best minute\"); make it clean (\"no "
               "logo or captions\"); or cut "
               "an exact stretch (\"from 1:12:40 to 1:14:00\", as on the page's link).")
_AGAIN = re.compile(r"\b(again|retry|redo|re-?run|re-?cut|another go|one more time|try)\b", re.I)
_LONGER = re.compile(r"\b(longer|whole|full|entire|complete|all of it|everything (he|she|they) said)\b", re.I)
_SHORTER = re.compile(r"\b(shorter|best (bit|part|minute)|just (a|the|one) (minute|bit)|trim it)\b", re.I)
_START = re.compile(r"\b(start|starting|begin|beginning|from)\b", re.I)
PART_S = 75                                                  # "start at X" alone: this much from X


def _shift(t, seconds):
    """'1:12:40' + 75 -> '1:13:55' (the same shape as the time given)."""
    parts = [int(p) for p in t.split(":")]
    total = sum(p * 60 ** i for i, p in enumerate(reversed(parts))) + seconds
    h, rest = divmod(total, 3600)
    m, s = divmod(rest, 60)
    return "%d:%02d:%02d" % (h, m, s)


def follow_up(text, prev):
    """A reply in a clip thread, against the thread's last request `prev`.

    -> (request, what changed) to cut again; (None, FOLLOW_HELP) for a reply it
    cannot read as a change; (None, None) when the reply is a new request of
    its own (a link, or a clip asked of someone), to be read as one."""
    text = _MENTION.sub(" ", text or "")
    if any(lw.parse_link(u)[0] or otv.is_link(u) for u in
           ((m.group(1) or m.group(2) or "").rstrip(".,;)") for m in _URL.finditer(text))):
        return None, None
    rest = text
    for pattern, _key in cd.SHAPE_WORDS:
        rest = re.sub(pattern, " ", rest, flags=re.I)
    times = _TIME.findall(rest)
    shaped = any(re.search(p, text, re.I) for p, _k in cd.SHAPE_WORDS) or bool(cd._ALL.search(text))
    longer, shorter = bool(_LONGER.search(text)), bool(_SHORTER.search(text))
    again = bool(_AGAIN.search(text))
    clean, branded = cd.clean(text), cd.branded(text)
    if cd.is_request(text) and not (again or longer or shorter or times or clean or branded):   # "clip Danny Kruger's speech": new
        return None, None
    if not (shaped or longer or shorter or times or again or clean or branded):
        # "Bridget Phillipson at the Joint Committee on Monday" in a clip thread asks for another clip
        return None, (None if cd.SPOKEN.search(text) else FOLLOW_HELP)
    req = {k: v for k, v in prev.items() if k not in ("id", "from")}
    said = []
    if clean:
        req["clean"] = True
        said.append("no logo, name or captions")
    elif branded:
        req["clean"] = False
        said.append("our logo, name and captions")
    if shaped:
        req["shapes"] = cd.shapes(text)
        said.append(", ".join(cd.SHAPE_NAMES[k] for k in req["shapes"]))
    if longer and not shorter:
        req["whole"] = True
        said.append("the whole speech")
    elif shorter:
        req["whole"] = False
        said.append("the best part")
    if len(times) >= 2 or (times and _START.search(text)):
        irish = otv.is_link(req.get("link") or "")          # Irish clock times; UK: into the recording
        start = _hms(times[0]) if irish else times[0]
        end = (_hms(times[1]) if irish else times[1]) if len(times) >= 2 else _shift(start, PART_S)
        req.update(start_in=start, end_in=end)
        if req.pop("judged", None):                         # the person's choice now, not James Bot's
            req.pop("note", None)
            req.pop("found", None)
        for k in ("speech_text", "whole"):                  # exact times: cut just that stretch
            req.pop(k, None)
        said.append("%s to %s" % (start, end))
    elif times:
        return None, FOLLOW_HELP
    return req, ("again" if not said else "; ".join(said))


def files_for(clip, shapes):
    """The cut files to attach, in the shapes asked for."""
    files = clip.get("files") or {}
    return [files[k] for k in (shapes or [cd.DEFAULT_SHAPE]) if files.get(k) and os.path.isfile(files[k])]


def reply_files(channel, thread_ts, text, paths, runner=subprocess.run, sender=None, log=print):
    """Post the answer with the clips attached, as James Bot (slack_bot.py clip-file). -> True when sent.
    Why it was not sent (a missing files:write scope, say) goes to the log."""
    sender = sender or SENDER
    if not paths or not sender or not os.path.isfile(sender):
        return False
    try:
        proc = runner([os.environ.get("PYTHON", "python3"), sender, "clip-file", channel, thread_ts] + list(paths),
                      input=text, capture_output=True, text=True, timeout=900)
        last = (proc.stdout or "").strip().splitlines()[-1:] or ["{}"]
        answer = json.loads(last[0])
        if proc.returncode == 0 and answer.get("ok"):
            return True
        log("  slack clip-file: %s" % (answer.get("error") or (proc.stderr or "").strip()[-200:]))
        return False
    except Exception as exc:  # noqa: BLE001
        log("  slack clip-file: %s" % exc)
        return False
