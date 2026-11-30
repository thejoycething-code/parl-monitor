"""Hand Monday's edition to James Bot (30 November 2026, Christopher: "Make the
Monitor hand Monday's edition to James Bot").

The edition used to go to #campaigns-en-gb from the parl-monitor bot as a
summary message linking a Slack canvas (publish.slack_publish_edition). It now
goes out from James Bot as a summary message with the full edition in its
thread, one reply per section, and no canvas.

The Monitor still holds no James Bot token. It builds the messages here and
hands them to the CoS's own sender, slack_bot.py (token in the macOS Keychain),
by subprocess; the sender decides whether it can post. If it cannot, this
returns {"error": ...} so the Monday run's failure alert fires and the
publish_log row is not written.

    JAMES_BOT_SENDER   path to slack_bot.py (default: the CoS copy under ~/Claude/os)
"""
import json
import os
import re
import subprocess

SENDER = os.environ.get("JAMES_BOT_SENDER") or os.path.expanduser(
    "~/Claude/os/automation/cos-agent/slack-app/slack_bot.py")
DEFAULT_CHANNEL = "C9RH217PZ"
MAX_CHARS = 3000
# Sections the parent message already carries in full.
SKIP_SECTIONS = {"big dates"}
# The Reference section is the Monitor's working data (speakers, pipeline notes, stance
# readings); only its bills table belongs in the channel.
REFERENCE_KEEP = "Bills we track"
FOOTER_LINE = "The full edition is in this thread."


def _links(text):
    return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: "<{0}|{1}>".format(m.group(2), m.group(1)), text)


def to_mrkdwn(text):
    """Standard Markdown inline to Slack mrkdwn: links, bold, italics."""
    text = _links(text)
    text = text.replace("⁠", "")
    text = re.sub(r"\*\*(.+?)\*\*", "\x00\\1\x00", text)       # bold, held aside
    text = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"_\1_", text)  # italics
    return text.replace("\x00", "*")


def _is_rule(line):
    return bool(re.match(r"^\|?\s*:?-{3,}", line.strip())) and set(line.strip()) <= set("|-: ")


def _table_row(line):
    cells = [c.strip() for c in line.strip().strip("|").split("|")]
    cells = [to_mrkdwn(c) for c in cells if c]
    return "• " + " · ".join(cells) if cells else ""


def _section_lines(body):
    out, header_seen = [], False
    for raw in body.splitlines():
        line = raw.rstrip()
        if line.lstrip().startswith("|"):
            if _is_rule(line):
                continue
            if not header_seen:          # the column headings
                header_seen = True
                continue
            row = _table_row(line)
            if row:
                out.append(row)
            continue
        header_seen = False
        if line.startswith(">"):
            line = line.lstrip("> ").rstrip()
        if line.startswith("### "):
            out.append("*{0}*".format(to_mrkdwn(line[4:])))
            continue
        if re.match(r"^\s*[-*] ", line):
            line = "• " + re.sub(r"^\s*[-*] ", "", line)
        out.append(to_mrkdwn(line))
    # collapse runs of blank lines
    text = re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip()
    return text


def _split(text, limit=MAX_CHARS):
    """Break at line boundaries so no message is cut mid-bullet."""
    parts, cur = [], ""
    for line in text.split("\n"):
        if cur and len(cur) + len(line) + 1 > limit:
            parts.append(cur)
            cur = ""
        cur = cur + ("\n" if cur else "") + line
    if cur:
        parts.append(cur)
    return parts


def thread_parts(markdown):
    """The full edition as a list of Slack messages, one or more per H2
    section, in the edition's order. The H1/H3 title block and the sections in
    SKIP_SECTIONS (already in the parent) are left out."""
    chunks = re.split(r"^## ", markdown, flags=re.M)[1:]
    parts = []
    for chunk in chunks:
        title, _, body = chunk.partition("\n")
        title = title.strip()
        if title.lower() in SKIP_SECTIONS:
            continue
        if title.lower() == "reference":
            subs = re.split(r"^### ", body, flags=re.M)[1:]
            keep = [x for x in subs if x.startswith(REFERENCE_KEEP)]
            if not keep:
                continue
            title, _, body = keep[0].partition("\n")
            title = title.strip()
        text = _section_lines(body)
        if not text:
            continue
        pieces = _split(text)
        for i, piece in enumerate(pieces):
            head = "*{0}*".format(title) if i == 0 else "*{0}* (continued)".format(title)
            parts.append(head + "\n" + piece)
    return parts


def parent_text(summary):
    """The countdown summary without the canvas link, plus the thread pointer."""
    lines = [l for l in summary.split("\n") if "{canvas_url}" not in l and "Open the edition" not in l]
    text = "\n".join(lines).rstrip()
    tracker = [l for l in summary.split("\n") if "Vote tracker" in l]
    tracker_link = ""
    for l in tracker:
        m = re.search(r"<[^>|]+\|Vote tracker>", l)
        if m:
            tracker_link = m.group(0)
    text = re.sub(r"\n+$", "", text)
    if tracker_link and tracker_link not in text:
        text += "\n\n" + FOOTER_LINE + " " + tracker_link
    else:
        text += "\n\n" + FOOTER_LINE
    return text


def _run(args, text, runner):
    proc = runner([os.environ.get("PYTHON", "python3"), SENDER] + args, input=text,
                  capture_output=True, text=True, timeout=120)
    try:
        out = json.loads((proc.stdout or "").strip().splitlines()[-1])
    except Exception:
        out = {"ok": False, "error": (proc.stderr or proc.stdout or "no output")[:200]}
    return proc.returncode, out


def publish_edition(summary, markdown, channel=None, sender=None, runner=subprocess.run):
    """Post the parent, then the thread. Returns {"message_ts", "permalink",
    "replies"} or {"error": ...} / {"skipped": ...}. Never raises."""
    global SENDER
    if sender:
        SENDER = sender
    channel = channel or DEFAULT_CHANNEL
    if not os.path.exists(SENDER):
        return {"skipped": "James Bot sender not found at {0}".format(SENDER)}
    try:
        rc, _ = _run(["configured"], "", runner)
    except Exception as exc:
        return {"error": "James Bot sender failed to start: {0}".format(exc)}
    if rc != 0:
        return {"skipped": "James Bot token not available on this machine (Keychain)"}
    rc, first = _run(["post", channel, "--no-joke"], parent_text(summary), runner)
    if rc != 0 or not first.get("ts"):
        return {"error": "James Bot parent post failed: {0}".format(first.get("error"))}
    ts, replies, failed = first["ts"], 0, []
    for part in thread_parts(markdown):
        rc, out = _run(["post", channel, "--thread", ts, "--no-joke"], part, runner)
        if rc == 0 and out.get("ts"):
            replies += 1
        else:
            failed.append(out.get("error"))
    result = {"message_ts": ts, "permalink": first.get("permalink"), "replies": replies}
    if failed:
        result["error"] = "{0} thread repl{1} failed: {2}".format(
            len(failed), "y" if len(failed) == 1 else "ies", failed[0])
    return result
