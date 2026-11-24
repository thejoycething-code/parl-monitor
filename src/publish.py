"""Unattended publishing: Slack (message + canvas) and Asana (reading task).

Credentials come from config/secrets.yaml (gitignored):

    anthropic_api_key: sk-ant-...        # live triage (used by triage.py)
    slack_bot_token: xoxb-...            # chat:write + canvases:write + canvases:read
    slack_channel_id: C9RH217PZ          # #campaigns-en-gb
    asana_pat: 2/...                     # personal access token
    asana_workspace: "826488630492934"

Every function takes an injectable `transport` so tests never touch the
network. A missing credential makes the step report itself skipped rather
than raise: the Monday run must always produce the edition, and disclose
what it could not publish.
"""

from __future__ import annotations

import json
import os
import urllib.request

SECRETS_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                            "config", "secrets.yaml")


# config/secrets.yaml is not in the repo. On Actions the Slack credentials
# arrive as environment variables instead, and a tool that only reads the
# file reports its DM "skipped" and nobody is told anything. Three tools
# each grew a private copy of this fallback; the fourth (the EU day sweep)
# did not, and its first live DM was silently dropped. The fallback lives
# here now so no caller can miss it. The file always wins over the env.
ENV_SECRETS = (("slack_bot_token", "SLACK_BOT_TOKEN"),
               ("slack_dm_user_id", "SLACK_DM_USER_ID"),
               # US monitor (9 October 2026): one api.data.gov key serves
               # Congress.gov, GovInfo and Regulations.gov; Open States
               # covers the fifty state legislatures.
               ("congress_api_key", "CONGRESS_API_KEY"),
               ("openstates_api_key", "OPENSTATES_API_KEY"),
               # LegiScan's free public key (13 October 2026, optional:
               # tools/us_states_legiscan.py skips cleanly without it).
               ("legiscan_api_key", "LEGISCAN_API_KEY"),
               # The country editions' combined reading task (11 October
               # 2026, tools/edition_review.py): the GitHub secret's name.
               ("asana_pat", "ASANA_PAT"))


def load_secrets(path=None):
    import yaml
    path = path or SECRETS_PATH
    got = {}
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as handle:
            got = yaml.safe_load(handle) or {}
    for key, var in ENV_SECRETS:
        if not got.get(key) and os.environ.get(var):
            got[key] = os.environ[var]
    return got


def _post_json(url, payload, headers, timeout=30):  # pragma: no cover - network
    # An "X-Method" header (PUT, for an Asana task update) sets the verb and
    # is not sent; every other caller POSTs as before.
    headers = dict(headers)
    method = headers.pop("X-Method", None) or "POST"
    request = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"), method=method,
        headers={"Content-Type": "application/json; charset=utf-8", **headers})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


# -- Slack --------------------------------------------------------------------

CANVAS_URL_SLOT = "{canvas_url}"


def slack_publish_edition(secrets, week, edition_number, canvas_markdown, summary_mrkdwn,
                          transport=None):
    """Create a canvas holding the full edition, grant the channel access,
    and post the summary message linking it. Returns a status dict.

    A summary carrying CANVAS_URL_SLOT (the countdown post's "Open the
    edition" link, 2026-10-15) has the canvas URL put there; any other
    summary gets the old "Full edition:" line appended."""
    token = secrets.get("slack_bot_token")
    channel = secrets.get("slack_channel_id")
    if not token or not channel:
        return {"skipped": "slack_bot_token/slack_channel_id missing from config/secrets.yaml"}
    transport = transport or _post_json
    auth = {"Authorization": "Bearer {0}".format(token)}

    canvas = transport("https://slack.com/api/canvases.create", {
        "title": "Parliamentary Monitor, Edition {1} (week commencing {0})".format(week, edition_number),
        "document_content": {"type": "markdown", "markdown": canvas_markdown},
    }, auth)
    if not canvas.get("ok"):
        return {"error": "canvases.create failed: {0}".format(canvas.get("error"))}
    canvas_id = canvas["canvas_id"]

    access = transport("https://slack.com/api/canvases.access.set", {
        "canvas_id": canvas_id, "access_level": "read", "channel_ids": [channel],
    }, auth)
    if not access.get("ok"):
        return {"error": "canvases.access.set failed: {0}".format(access.get("error"))}

    team = secrets.get("slack_team_id", "T066M0LAJ")
    canvas_url = "https://citizengo.slack.com/docs/{0}/{1}".format(team, canvas_id)
    message = transport("https://slack.com/api/chat.postMessage", {
        "channel": channel,
        "text": with_canvas_url(summary_mrkdwn, canvas_url),
        "unfurl_links": False,
    }, auth)
    if not message.get("ok"):
        return {"error": "chat.postMessage failed: {0}".format(message.get("error"))}
    return {"canvas_id": canvas_id, "canvas_url": canvas_url, "message_ts": message.get("ts")}


def with_canvas_url(summary_mrkdwn, canvas_url):
    if CANVAS_URL_SLOT in summary_mrkdwn:
        return summary_mrkdwn.replace(CANVAS_URL_SLOT, canvas_url)
    return summary_mrkdwn + "\n\nFull edition: " + canvas_url


def slack_publish_canvas(secrets, title, canvas_markdown, summary_mrkdwn,
                         transport=None):
    """Post any canvas to the channel: 5CA sheets, briefings, one-offs.

    Same three-step dance as the weekly edition (create, grant channel read,
    post the linking message), without the edition-specific titling.
    """
    token = secrets.get("slack_bot_token")
    channel = secrets.get("slack_channel_id")
    if not token or not channel:
        return {"skipped": "slack_bot_token/slack_channel_id missing from config/secrets.yaml"}
    transport = transport or _post_json
    auth = {"Authorization": "Bearer {0}".format(token)}

    canvas = transport("https://slack.com/api/canvases.create", {
        "title": title,
        "document_content": {"type": "markdown", "markdown": canvas_markdown},
    }, auth)
    if not canvas.get("ok"):
        return {"error": "canvases.create failed: {0}".format(canvas.get("error"))}
    canvas_id = canvas["canvas_id"]

    access = transport("https://slack.com/api/canvases.access.set", {
        "canvas_id": canvas_id, "access_level": "read", "channel_ids": [channel],
    }, auth)
    if not access.get("ok"):
        return {"error": "canvases.access.set failed: {0}".format(access.get("error"))}

    team = secrets.get("slack_team_id", "T066M0LAJ")
    canvas_url = "https://citizengo.slack.com/docs/{0}/{1}".format(team, canvas_id)
    message = transport("https://slack.com/api/chat.postMessage", {
        "channel": channel,
        "text": summary_mrkdwn + "\n\n" + canvas_url,
        "unfurl_links": False,
    }, auth)
    if not message.get("ok"):
        return {"error": "chat.postMessage failed: {0}".format(message.get("error"))}
    return {"canvas_id": canvas_id, "canvas_url": canvas_url, "message_ts": message.get("ts")}


def slack_update_canvas(secrets, canvas_id, canvas_markdown, transport=None):
    """Rewrite an existing canvas in place. The link people hold keeps working.

    canvases.create ALWAYS makes a new document, so anything that re-sends --
    a corrected render, a second look at the same week -- leaves the previous
    one standing. Three German canvases were created on 23 September 2026
    before this existed, and the weekly would have added one every Sunday.

    Lives here rather than inline in a tool because tools/republish_canvas.py
    had the only copy of this call, which meant the second caller either
    duplicated it or went without.
    """
    token = secrets.get("slack_bot_token")
    if not token:
        return {"skipped": "slack_bot_token missing from config/secrets.yaml"}
    transport = transport or _post_json
    auth = {"Authorization": "Bearer {0}".format(token)}
    result = transport("https://slack.com/api/canvases.edit", {
        "canvas_id": canvas_id,
        "changes": [{"operation": "replace",
                     "document_content": {"type": "markdown",
                                          "markdown": canvas_markdown}}],
    }, auth)
    if not result.get("ok"):
        return {"error": "canvases.edit failed: {0}".format(result.get("error"))}
    team = secrets.get("slack_team_id", "T066M0LAJ")
    return {"canvas_id": canvas_id,
            "canvas_url": "https://citizengo.slack.com/docs/{0}/{1}".format(
                team, canvas_id), "updated": True}


def slack_preview_canvas(secrets, title, canvas_markdown, summary_mrkdwn, transport=None,
                         announce=True):
    """The same canvas, shared with the DM recipient ALONE, linked from the DM.

    announce=False (11 October 2026, additive; the new countries' 5CA canvases,
    src/country5ca_post.py) creates and shares the canvas but sends no linking
    message, so a run that makes several sends ONE DM listing them all.

    The rehearsal before slack_publish_canvas: the campaigner sees exactly how the
    report renders as a canvas before anything reaches the channel (Christopher,
    2026-09-10). Same create step; access is granted to the one user id instead of
    the channel; the linking message goes to the existing DM, the way slack_dm does.
    Nobody else can open it.
    """
    token = secrets.get("slack_bot_token")
    user = secrets.get("slack_dm_user_id")
    if not token or not user:
        return {"skipped": "slack_bot_token/slack_dm_user_id missing from config/secrets.yaml"}
    transport = transport or _post_json
    auth = {"Authorization": "Bearer {0}".format(token)}

    canvas = transport("https://slack.com/api/canvases.create", {
        "title": title,
        "document_content": {"type": "markdown", "markdown": canvas_markdown},
    }, auth)
    if not canvas.get("ok"):
        return {"error": "canvases.create failed: {0}".format(canvas.get("error"))}
    canvas_id = canvas["canvas_id"]

    access = transport("https://slack.com/api/canvases.access.set", {
        "canvas_id": canvas_id, "access_level": "read", "user_ids": [user],
    }, auth)
    if not access.get("ok"):
        return {"error": "canvases.access.set failed: {0}".format(access.get("error"))}

    team = secrets.get("slack_team_id", "T066M0LAJ")
    canvas_url = "https://citizengo.slack.com/docs/{0}/{1}".format(team, canvas_id)
    if not announce:
        return {"canvas_id": canvas_id, "canvas_url": canvas_url}
    text = (summary_mrkdwn.replace(CANVAS_URL_SLOT, canvas_url) if CANVAS_URL_SLOT in summary_mrkdwn
            else summary_mrkdwn + "\n\n" + canvas_url)
    message = transport("https://slack.com/api/chat.postMessage", {
        "channel": user, "text": text, "unfurl_links": False,
    }, auth)
    if not message.get("ok"):
        return {"error": "chat.postMessage failed: {0}".format(message.get("error"))}
    return {"canvas_id": canvas_id, "canvas_url": canvas_url, "message_ts": message.get("ts")}


def _post_bytes(url, data, timeout=600):  # pragma: no cover - network
    request = urllib.request.Request(url, data=data, method="POST",
                                     headers={"Content-Type": "application/octet-stream"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def slack_upload_file(secrets, path, title, channel=None, thread_ts=None, comment=None,
                      transport=None, poster=None):
    """Put one file into a channel (or a thread in it): the three-step external upload.

    getUploadURLExternal -> POST the bytes -> completeUploadExternal, which is what
    attaches the file to the channel and, with thread_ts, to the message. Used for the
    reel and the full-speech clips beside the report canvas (Christopher, 2026-09-11:
    "post the report into Slack in the EN GB channel with the best speeches"). Needs
    files:write; a missing scope comes back as an error dict, not an exception.
    """
    import os
    token = secrets.get("slack_bot_token")
    channel = channel or secrets.get("slack_channel_id")
    if not token or not channel:
        return {"skipped": "slack_bot_token/slack_channel_id missing from config/secrets.yaml"}
    transport = transport or _post_json
    poster = poster or _post_bytes
    auth = {"Authorization": "Bearer {0}".format(token)}
    size = os.path.getsize(path)
    ticket = transport("https://slack.com/api/files.getUploadURLExternal",
                       {"filename": os.path.basename(path), "length": size}, auth)
    if not ticket.get("ok"):
        return {"error": "files.getUploadURLExternal failed: {0}".format(ticket.get("error"))}
    with open(path, "rb") as handle:
        poster(ticket["upload_url"], handle.read())
    done_payload = {"files": [{"id": ticket["file_id"], "title": title}], "channel_id": channel}
    if thread_ts:
        done_payload["thread_ts"] = thread_ts
    if comment:
        done_payload["initial_comment"] = comment
    done = transport("https://slack.com/api/files.completeUploadExternal", done_payload, auth)
    if not done.get("ok"):
        return {"error": "files.completeUploadExternal failed: {0}".format(done.get("error"))}
    return {"file_id": ticket["file_id"], "bytes": size}


CHRIS_SLACK_ID = "U05LJP0BT61"


def _to_chris(secrets):
    """The Today page is Chris's: a DM addressed to someone else (a country
    lead) is always sent."""
    user = (secrets or {}).get("slack_dm_user_id")
    return not user or user == CHRIS_SLACK_ID


# ONE PLACE FOR ALERTS (Chris, 24 November 2026: "Create just one place for alerts").
# On his Mac, a DM to Chris goes through his own assistant's Slack app, "Bot, James Bot",
# so every alert lands in the one DM where his briefs and the CoS's alerts already are,
# instead of a separate DM with this app. slack_bot.py reads its token from the macOS
# Keychain; nothing here holds it. Off his Mac (GitHub's runs, tests) the sender is not
# there and the message goes through this app as before; a failed send falls back too.
JAMES_BOT_SENDER = os.environ.get(
    "COS_ALERT_SENDER",
    os.path.expanduser("~/Claude/os/automation/cos-agent/slack-app/slack_bot.py"))


def _via_james_bot(text, source=None):
    """Send an alert to Chris as James Bot. Returns the delivery dict, or None to fall back."""
    import json as _json
    import subprocess
    import sys as _sys
    # Never from a test run unless the test points COS_ALERT_SENDER at a fake sender.
    if ("pytest" in _sys.modules or "unittest" in _sys.modules) and "COS_ALERT_SENDER" not in os.environ:
        return None
    sender = os.environ.get("COS_ALERT_SENDER", JAMES_BOT_SENDER)
    if not sender or not os.path.isfile(sender):
        return None
    src = source or os.path.splitext(os.path.basename(_sys.argv[0] or "monitor"))[0]
    body = "\U0001F3DB\ufe0f *Parliamentary Monitor* \u00b7 {0}\n{1}".format(src, text)
    try:
        r = subprocess.run([_sys.executable, sender, "alert", "monitor:" + src],
                           input=body, capture_output=True, text=True, timeout=30)
        got = _json.loads((r.stdout or "").strip().splitlines()[-1]) if r.stdout.strip() else {}
    except Exception:  # noqa: BLE001  any failure falls back to this app's own DM
        return None
    if r.returncode == 0 and got.get("ok"):
        return {"channel": "james-bot", "message_ts": got.get("ts")}
    return None


def slack_dm(secrets, text, transport=None, urgent=None, source=None):
    """Direct message the configured recipient.

    THE TODAY PAGE (A1, Chris, 22 November 2026): on the Mac Mini
    (TODAY_PAGE=1, set by tools/mini_run.sh) a DM that is not urgent is
    written to data/today/ for the staff site's Today page instead of being
    sent (src/today_feed.py). `urgent=True` sends it anyway; `source` names
    the sender (default: the running script's name). Off the Mini nothing
    changes. A routed message returns {"channel": "today-page", "today": path},
    so callers that check for "error" or "skipped" treat it as delivered.

    Posts straight to the user id. chat.postMessage accepts one as `channel`
    where a DM conversation already exists, and ours does. The tidier
    conversations.open route is NOT used because this app lacks the im:write
    scope for it (missing_scope, measured 2026-08-17); if the DM is ever
    deleted and this starts failing with channel_not_found, adding im:write
    to the Slack app is the fix, not a code change.

    Recipient is slack_dm_user_id in secrets.yaml. A missing one reports
    itself skipped rather than raising, as everything else here does: a
    scheduled job must still do its work and disclose what it could not send.
    """
    from src import today_feed
    if today_feed.routed(source, urgent) and _to_chris(secrets):
        return {"channel": "today-page", "today": today_feed.add(text, source=source)}
    if transport is None and _to_chris(secrets):
        sent = _via_james_bot(text, source)
        if sent:
            return sent
    token = secrets.get("slack_bot_token")
    user = secrets.get("slack_dm_user_id")
    if not token or not user:
        return {"skipped": "slack_bot_token/slack_dm_user_id missing from config/secrets.yaml"}
    transport = transport or _post_json
    auth = {"Authorization": "Bearer {0}".format(token)}

    message = transport("https://slack.com/api/chat.postMessage", {
        "channel": user, "text": text, "unfurl_links": False,
    }, auth)
    if not message.get("ok"):
        return {"error": "chat.postMessage failed: {0} (channel_not_found here "
                         "means the DM needs the im:write scope)".format(message.get("error"))}
    return {"channel": user, "message_ts": message.get("ts")}


# -- Asana --------------------------------------------------------------------

BRIEF_APPROVAL_PROJECT = "1211423235936092"  # EN GB Weekly Meeting agenda


def asana_create_brief_approval(secrets, subject, slug, deadline=None,
                                transport=None):
    """Approval task for a generated Campaigns Brief draft.

    Convention stated in the task itself: complete WITH A COMMENT saying
    "approved" to take it forward or "rejected" to archive it; the Monday
    run reads the outcome (tools/check_brief_approvals.py) and a rejected
    brief is archived and never touched again.
    """
    transport = transport or _post_json
    notes = ("An automated Campaigns Brief draft is ready for review.\n\n"
             "Subject: {0}\n"
             "Files: briefs/{1}.md (readable), briefs/{1}.csv (Brief tab "
             "paste-in), briefs/{1}-5ca.csv (Five Columns Analysis tab)\n\n"
             "Use the approval buttons: Approve raises a follow-up task to "
             "refine the brief and submit it into the PPAE flow; Reject "
             "archives the draft and it is never regenerated. 'Request "
             "changes' pauses it for a human conversation - nothing "
             "automatic happens."
             ).format(subject, slug)
    payload = {"data": {
        "name": "Review Campaigns Brief draft: {0}".format(subject[:120]),
        "notes": notes,
        "resource_subtype": "approval",
        "projects": [BRIEF_APPROVAL_PROJECT],
        "assignee": "cjoyce@citizengo.net",
    }}
    if deadline:
        payload["data"]["due_on"] = deadline
    reply = transport("https://app.asana.com/api/1.0/tasks", payload,
                      {"Authorization": "Bearer " + secrets["asana_pat"],
                       "Content-Type": "application/json"})
    data = reply.get("data") or {}
    if not data.get("gid"):
        return {"error": "task create failed: {0}".format(reply.get("errors"))}
    return {"task_gid": data["gid"],
            "permalink": data.get("permalink_url", "")}


def asana_comment(secrets, task_gid, text, transport=None):
    """Add a comment (a story) to an Asana task: how a brief's review task
    hears that its subject moved on (tools/brief_stage_updates.py)."""
    if not secrets.get("asana_pat"):
        return {"skipped": "asana_pat missing from config/secrets.yaml"}
    transport = transport or _post_json
    reply = transport("https://app.asana.com/api/1.0/tasks/{0}/stories".format(task_gid),
                      {"data": {"text": text}},
                      {"Authorization": "Bearer " + secrets["asana_pat"],
                       "Content-Type": "application/json"})
    data = reply.get("data") or {}
    if not data.get("gid"):
        return {"error": "comment failed: {0}".format(reply.get("errors"))}
    return {"story_gid": data["gid"]}


def asana_create_ppae_followup(secrets, subject, slug, deadline=None,
                               drive_url=None, transport=None):
    """The task raised when a brief's approval comes back APPROVED.

    Approval is a verdict on the draft, not the finished campaign: the
    follow-up puts the next two steps in front of the approver -- refine
    the draft, then submit it into CitizenGO's PPAE flow -- so an approved
    brief cannot silently stop at 'approved'. Raised once per brief by
    tools/check_brief_approvals.py (brief_log.followup_gid guards repeats).
    """
    transport = transport or _post_json
    lines = ["This Campaigns Brief draft has been APPROVED. Approval is not "
             "the finish line - take it forward now.",
             "",
             "Subject: {0}".format(subject)]
    if drive_url:
        lines.append("Drive sheet: {0}".format(drive_url))
    lines += ["Files: briefs/{0}.md (readable), briefs/{0}.csv (Brief tab "
              "paste-in)".format(slug),
              "",
              "1. REFINE the draft. It is a generated starting point, not "
              "finished copy: check the ask, the figures and the framing "
              "against the source material, and make it yours.",
              "2. SUBMIT the refined brief into the PPAE flow so the "
              "campaign is commissioned.",
              "",
              "Raised automatically when the approval was recorded."]
    payload = {"data": {
        "name": "Refine and submit to PPAE: {0}".format(subject[:120]),
        "notes": "\n".join(lines),
        "projects": [BRIEF_APPROVAL_PROJECT],
        "assignee": "cjoyce@citizengo.net",
    }}
    if deadline:
        payload["data"]["due_on"] = deadline
    reply = transport("https://app.asana.com/api/1.0/tasks", payload,
                      {"Authorization": "Bearer " + secrets["asana_pat"],
                       "Content-Type": "application/json"})
    data = reply.get("data") or {}
    if not data.get("gid"):
        return {"error": "task create failed: {0}".format(reply.get("errors"))}
    return {"task_gid": data["gid"],
            "permalink": data.get("permalink_url", "")}


def asana_create_reading_task(secrets, week, canvas_url, act_lines, deadline_lines,
                              transport=None):
    """Create the week's reading task in My Tasks. Returns a status dict."""
    pat = secrets.get("asana_pat")
    workspace = secrets.get("asana_workspace")
    if not pat or not workspace:
        return {"skipped": "asana_pat/asana_workspace missing from config/secrets.yaml"}
    transport = transport or _post_json

    acts = "".join("<li>{0}</li>".format(a) for a in act_lines) or "<li>None this week.</li>"
    deadlines = "".join("<li>{0}</li>".format(d) for d in deadline_lines) or "<li>None within three weeks.</li>"
    notes = ("<body>Weekly parliamentary briefing for the UK campaigns.\n\n"
             "<strong>This week's edition:</strong> <a href=\"{url}\">Parliamentary Monitor, w/c {week}</a> "
             "(also posted in #campaigns-en-gb).\n\n"
             "<strong>ACT items:</strong>\n<ul>{acts}</ul>\n"
             "<strong>Deadlines within 3 weeks:</strong>\n<ul>{deadlines}</ul>\n"
             "<strong>Reading checklist:</strong>\n<ul>"
             "<li>Scan the Movement column on the bills board for anything marked ▲ moved or NEW</li>"
             "<li>Check every [ACT] item has an owner and is progressing</li>"
             "<li>Review consultation deadlines within the next 3 weeks</li>"
             "<li>Decide any held-at-NOTE items</li></ul>\n"
             "<em>Created automatically by the Monday publish run.</em></body>").format(
                 url=canvas_url, week=week, acts=acts, deadlines=deadlines)

    reply = transport("https://app.asana.com/api/1.0/tasks", {"data": {
        "name": "Read the Parliamentary Monitor - w/c {0}".format(week),
        "assignee": "me",
        "workspace": workspace,
        "due_on": week,
        "html_notes": notes,
    }}, {"Authorization": "Bearer {0}".format(pat)})
    data = reply.get("data") or {}
    if not data.get("gid"):
        return {"error": "asana task creation failed: {0}".format(reply.get("errors"))}
    return {"task_gid": data["gid"], "permalink": data.get("permalink_url")}


# The UK reading task's workspace (config/secrets.yaml.example, the workflows).
ASANA_WORKSPACE = "826488630492934"


def _country_reading_notes(week, editions):
    rows = "".join("<li>{0}</li>".format(e) for e in editions) or "<li>None sent yet.</li>"
    return ("<body>The new country editions for the week commencing {week}, each sent to "
            "Chris by DM after its review window (reviews/, config/edition-review.yaml).\n\n"
            "<strong>Editions sent so far this week:</strong>\n<ul>{rows}</ul>\n"
            "<strong>Reading checklist:</strong>\n<ul>"
            "<li>Read what leads each edition and every watched item</li>"
            "<li>Decide whether anything needs a campaign brief, a target or a stance "
            "reading (docs/5ca-&lt;cc&gt;-readings.md)</li>"
            "<li>Mute what was noise (config/edition-mute-&lt;cc&gt;.yaml)</li></ul>\n"
            "<em>Created by tools/edition_review.py --publish and rewritten as each "
            "edition of the week goes out: one task for every new-country edition.</em>"
            "</body>").format(week=week, rows=rows)


def asana_country_reading_task(secrets, week, editions, due_on, task_gid=None, transport=None):
    """The ONE combined reading task for the week's new-country editions
    (tools/edition_review.py): created the first time (assigned as the UK
    reading task is: "me" in the workspace), its notes rewritten on every
    later call with the task's gid. `editions` are HTML <li> bodies, already
    escaped. Returns a status dict, as everything here does."""
    pat = secrets.get("asana_pat")
    workspace = secrets.get("asana_workspace") or ASANA_WORKSPACE
    if not pat:
        return {"skipped": "asana_pat missing from config/secrets.yaml (or ASANA_PAT)"}
    transport = transport or _post_json
    auth = {"Authorization": "Bearer {0}".format(pat)}
    notes = _country_reading_notes(week, editions)
    if task_gid:
        reply = transport("https://app.asana.com/api/1.0/tasks/{0}".format(task_gid),
                          {"data": {"html_notes": notes}}, dict(auth, **{"X-Method": "PUT"}))
        data = reply.get("data") or {}
        if not data.get("gid"):
            return {"error": "asana task update failed: {0}".format(reply.get("errors"))}
        return {"task_gid": data["gid"], "permalink": data.get("permalink_url"),
                "updated": True}
    reply = transport("https://app.asana.com/api/1.0/tasks", {"data": {
        "name": "Read the country editions - w/c {0}".format(week),
        "assignee": "me",
        "workspace": workspace,
        "due_on": due_on,
        "html_notes": notes,
    }}, auth)
    data = reply.get("data") or {}
    if not data.get("gid"):
        return {"error": "asana task creation failed: {0}".format(reply.get("errors"))}
    return {"task_gid": data["gid"], "permalink": data.get("permalink_url")}

