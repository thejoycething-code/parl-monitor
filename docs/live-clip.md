# Live clips: clip a speech while the debate is still going

Chris, 28 November 2026: "Can we make it so it's possible to live post
parliamentary debates; for that we'll need the ability to clip and post
speeches as soon as they happen." Then on 29 November: "I'm not sure I want
this to live in Slack nor do I want to setup API keys. I want a place where I
can automatically grab or download the video and share from there. Maybe in
the existing monitor dashboard. We could place it in the debate packs section
and have it somehow transcribe and score live as the debate is happening."

The evening tools (docs/debate-pack-social.md) wait for Hansard, which runs about
three hours behind the chamber. `tools/live_clip.py` reads the live stream
instead and puts everything on the staff site's **Key debate today** page
(`/debate-packs/today.html`): a clip appears there a minute or two after the
member finishes speaking, ready to download and post.

## How it works

1. **Listen and record.** The Mini takes 30 seconds of the live stream at a
   time (parliamentlive.tv; the live manifest honours `start`/`end`), 15
   seconds behind live, at 1080p (`record_height`). The segments are copied
   byte for byte, with no re-encoding, so the Mini holds the whole sitting as
   broadcast, at about 2.3 GB a sitting hour. Whisper (`small.en`) transcribes
   each half minute on the Mini's CPU, and the model loads once per run. No
   paid AI.
2. **Who.** The Chair names every speaker ("I call Jim Shannon", "the hon.
   Member for Strangford"). The call is matched to the members table by name or
   seat. The match is strict: a near tie or a first name alone gives no name
   ("Not yet named"), never a guess. A turn runs from one call to the next.
3. **Score.** Each speaker on the page carries:
   * the monitor's current 5CA placement on the watch's issue
     (`cgo_member_state`);
   * their last scored vote on the issue;
   * how many times their speech so far hits the issue's terms;
   * the last words they said.

   There is no live AI reading of the speech. That would need the paid API.
4. **Clip.** Chris, 29 November 2026: "options for full speech vs a shorter
   segment as shorter segments allow us to catch up with the debate posting".
   Every turn on the issue gets two clips:
   * a **short cut**: a 30 to 60 second passage of whole sentences, by the
     reel's rule (`socialcut.reel_passage`, with the guard against passages
     that misrepresent the member), cut 10 seconds after its last word or at
     once when the Chair calls the next speaker;
   * the **full speech** (`livewatch.full_speech`), when the member sits down,
     without the Chair's words before the next call.

   **How.** Each clip is cut from the Mini's own recording, on the live
   transcript's word times, so nothing is downloaded or transcribed again.
   One ffmpeg pass makes every format, on the Mac's hardware encoder
   (VideoToolbox, `livewatch.encoder`), with libx264 as the fallback. Short
   cuts and full speeches have a worker each, so a long speech never holds up
   the next short cut. Only a span the recording missed is fetched again from
   Parliament.
5. **On the site.** Each clip goes into the site's own private Blob store
   (`tools/live_publish.mjs`, beside the onside choices) as:
   * **Raw 1080p**: the cut exactly as broadcast, to edit or archive;
   * **16:9** 1080p, for X, YouTube, LinkedIn and Facebook;
   * **9:16** 1080x1920, for Reels, TikTok, Shorts and Stories;
   * **1:1** 1080x1080, for the Instagram and Facebook feed;
   * **4:5** 1080x1350, for the Instagram feed;
   * an **.srt** of captions;
   * the text for X (one post, within 280 characters, so clips thread one
     after another) and for other posts.

   Chris chose the **full house style** for the social shapes on 29 November
   2026 (card): burned-in captions, the name plate and the logo, each frame a
   centre crop of the picture (`livewatch.HOUSE`). The raw file stays as
   broadcast. A clip longer than 2m20s is marked on the page as too long for
   X without Premium.

   The page state is refreshed every 30 seconds, and at once when a new clip is
   ready. `partner_site/api/live.js` serves both behind the site's password.
   Clip files are too big for a function to answer with, so it sends the
   browser straight to the Blob store on a signed link good for one hour and
   for that one file.

   The page checks every 20 seconds and never redraws under a playing clip.
   It shows:
   * **The picture.** Parliament TV's embedded player can't be relied on
     (Chris, 29 November 2026: "The current embed isn't working"), so the page
     plays our own copy: each half minute the Mini records is also made into
     a 360p HLS segment (`livewatch.proxy_command`), and
     `/api/live?hls=<date>/<sitting>` serves the playlist with each segment's
     wall-clock time. It plays about a minute behind live and can be scrubbed
     back through the whole sitting.
   * **Make your own clip.** Set start / Set end from the player (London
     time), or "Clip this speech" beside any speaker, then Make clip.
   * **Clips ready**, each with a player and buttons: one download per format
     (named by platform), Captions, Copy text for X, Copy text for other posts,
     and The moment (in Parliament's recording).
   * **Who has spoken**, with each speaker's scores and last words.

6. **What to post.** Chris, 29 November 2026: "In a live debate use context
   to suggest what should be posted along with a quote for X." Each clip
   carries a suggestion, worked out without AI (`livewatch.suggest`):
   * **Post now**: one of ours (5CA ++ or +) speaking on the issue.
   * **Worth posting**: a hard speech on the issue (two or more term hits)
     from an opponent or an unplaced member. For an opponent it says to post
     only a plain report of what they said.
   * **Optional**: lighter on the issue.
   * **Hold**: the speaker isn't named yet, or no line stands on its own.

   The reason given names the member's placement and last vote. The best
   suggestion on the page is marked **Post this next** and shown first.

   The **quote for X** is one or two whole sentences of the passage, word for
   word, that fit X (`livewatch.best_quote`). It is picked for how well it
   stands alone (`quotes.quotability`, and the `quotes.usable` guard against
   lines that misrepresent the member), never by which side the words are on.
   The X text is built on it. No hashtags (Chris, 29 November 2026: "they're
   actively punished now"). Members are named by party and role with their X
   handle where the Members API has one, and no constituency: "Labour MP Dr
   Simon Opher", "DUP MP Jim Shannon (@jimshannonmp)" (`livewatch.who_of`).
   The suggestion stays on the staff page; the public text is our framing
   line, their words and the link, with no footage credit
   (Chris, 29 November 2026: "It doesn't need the footage parliament tv
   disclaimer").

   **Framing.** Chris, 29 November 2026: "amend what they say to not give
   their views validity or credence, for example claims rather than states",
   and later "interpret what they say more and spin it for our side". Each
   post opens with our line (`livewatch.frame`), picked without AI from
   `config/rebuttals.yaml`: an opponent's answer carries a `frame` that casts
   doubt on the claim ("Labour MP Dr Simon Opher claims the Bill's limits will
   hold. Canada's did not."), and `allies` holds frames for our side ("calls
   for proper palliative care, not assisted suicide:"). The topic of the quoted
   line wins, and a thread does not repeat a frame while another fits
   (state `frames_used`). With no fit, opponents get "claims:" and others just
   their name. The quote itself is never changed.

   **Replies to opponents.** Under each opponent clip the page offers up to two
   replies for the X thread (`livewatch.counters`), from the hand-edited
   library `config/rebuttals.yaml`: regex triggers (`when`), a reply, and the
   official source and link. Replies that match the quoted line come first.
   Every figure was read from its official report on the date given in the
   file, and each reply fits one post with its link. No AI writes them.

   **Thread opener.** The page offers the thread's first post
   (`livewatch.thread_opener`): "LIVE: MPs are debating ... We'll post the key
   moments here as they happen." and the recording link.
   An example thread from 11 September 2026:
   https://claude.ai/artifact/CudzrvFR9PBPoMoNLyTzyp

Nothing is posted by the monitor. The person who downloads a clip and posts it
is the approval.

## Clips staff ask for

Chris, 29 November 2026: "add the ability to play the full video ... to
download custom clips and offer social media cuts for each", and "Make it so
people can cut speeches and video from parliament tv after we've deleted
local copies."

* **From the page.** "Make your own clip" (a sitting the Mini followed) or
  "Cut a clip from Parliament TV" (any recording: paste the parliamentlive.tv
  link copied at the start, `?in=01:02:03`, and give the end). The page posts
  to `/api/live`, which puts the request in `live/requests/` and stamps
  `live/requests/latest.json`.
* **On the Mini.** `jobs/clip-requests.sh` (`tools/live_clip.py serve`) runs
  every day from 07:30 to 23:30 in its own lane. Every half minute it makes
  one cheap read of the stamp, and lists the queue only when it changes.
  * A clip of a sitting it recorded is cut from that recording.
  * Anything else is fetched from Parliament TV's archive (that span only,
    byte for byte) and heard by Whisper for the captions.
  * Either way it is cut in every format with the house style.
* **Where it appears.** Under Clips ready for its sitting, or in a section of
  its own for an archive cut. "Clips you asked for" shows how each request
  is getting on.
* **Limits.** 5 seconds to 20 minutes. The speaker's name is optional: it is
  worked out from the Chair's call when the Mini heard it.

## The footage terms

Chris chose "Post within the terms now" on 28 November 2026. Parliament's terms
(downloading and sharing terms and conditions) allow the footage only to make "a
fair and accurate report of parliamentary proceedings". So:

* **No money asks.** No donation or fundraising appeal with the clip (cl. 1.2).
  The texts the page offers never ask; `livewatch.post_problems` checks them.
* **Edits.** Clause 2.1 allows no editing "except to select and reproduce
  excerpts". UK live clips started trim-only. On 29 November 2026 Chris chose
  the full house style for the social shapes (card): captions, name plate and
  logo burned in, each frame a crop. He accepted that this goes beyond cl. 2.1.
  `edits: full` in `config/live-clip.yaml` records it, and `edits: trim-only`
  goes back to the whole picture letterboxed with nothing burned in. The raw
  file is always as broadcast. Each clip is still one continuous span.
* **Source and context.** Every text links to the moment in the
  parliamentlive.tv recording. The UK Parliament credit was dropped on
  29 November 2026 (Chris). No satire, and nothing out of context. "Claims"
  for opponents sits close to the no-denigration line in cl. 1.2; the quote
  stays exact so the report stays fair and accurate.
* **Platforms.** Clause 3.2 asks for written confirmation that a platform we do not
  control will take the clip down on request. Chris accepted that risk on
  28 November 2026. If Parliament asks for a clip to come down, take it down at once.


## Running it

On the Mini, `jobs/live-clip.sh` runs on weekdays at 09:15 London, in its own lane.
* It exits at once unless `config/debate_watch.yaml` flags today
  (`tools/debate_watch.py add <date> "<title phrase>" --area N`).
* It takes the site's Blob key from the site's settings, with the Vercel token the
  deploy already uses (`~/runner/env`). No new key.
* It waits for the sitting to appear, then listens until 23:00 or until the stream
  has been silent for 12 minutes.

What it keeps:
* The player copy and each clip's raw, 9:16 and 1:1 shapes on the site are deleted after 3 days (`site_days`).
  Each clip's 4:5, 16:9 and captions, and the day's page files, are kept for good (17 December 2026, Chris's
  Asana task: every clip gets a permanent link), and every clip is listed in `live/clips.json`, the catalogue the
  Clips page (`/debate-packs/clips.html`) reads. James Bot links a clip as `clips.html?date=<day>#<clip>`, never
  `debate-packs/today.html`. `tools/live_clip.py catalogue [--root <backup>] [--republish]` seeds or repairs the
  catalogue from the sittings kept on the Mini (and puts kept shapes back on the site);
  `node tools/live_publish.mjs list <date>` shows what the site holds for a day.
* The recording, the fetched spans and the finished clips on the Mini are
  deleted after 30 days (`keep_days`). There is no permanent copy (Chris,
  29 November 2026): after that, cut from Parliament TV's archive.

By hand, on the Mini:

    python3 tools/live_clip.py watch --term "Assisted Dying" --area 2 --minutes 30
    python3 tools/live_clip.py watch --event <guid> --venue "Westminster Hall" --area 2
    python3 tools/live_clip.py serve --once        # cut whatever staff have asked for

`jobs/clip-requests.sh` runs `serve` every day from 07:30 London (its plist in
ops/launchd/), in its own lane beside the listener.

## Ireland: the Dáil and Seanad on Oireachtas TV

Chris, 1 December 2026: "Can the parliamentary monitor source and cut video
from the Dail in the same way it can for Westminster? Can you build it in if
not?" It could not: Ireland had the same-day debate record but no video. Now
`src/oireachtas_tv.py` is Ireland's video source and the same three tools cut
from it.

**What Oireachtas TV serves** (measured 1 December 2026):

* **Live, with a time window.** `https://dail.oireachtas.ie/hls.m3u8` (and
  `seanad.`) honours `?start=...&end=...` exactly as parliamentlive.tv's live
  stream does, back about a week. 720p at best, audio muxed in.
* **The archive, item by item**, from September 2025: the video-on-demand day
  page (`/en/oireachtas-tv/video-on-demand/dail/<date>/`) lists each item
  (Leaders' Questions, a Bill's Second Stage ...) with its HLS on
  video.oireachtas.ie, and every segment carries its clock time.
* **The debate record** gives each speech a recorded time to the minute (often
  repeated through a section), which finds the speech's window; its words
  then find the passage.

**The three ways in:**

* **Live.** `tools/live_clip.py watch --parliament ie --house dail --area 1`
  by hand, or a day in `config/live-clip.yaml` `ie.watches`
  (`{date, house: dail|seanad, area, note}`), which `jobs/live-clip.sh` follows
  beside Westminster's. It waits for the House's "now on" feed to say it is
  sitting and stops when it has been off air for `idle_minutes`. Speakers are
  named from the Ceann Comhairle's call ("I call Deputy McDonald"): by full
  name, or by surname when no other sitting member shares it, never a guess.
  Irish members have no 5CA placements yet, so suggestions rest on the
  issue's terms alone.
* **Cut a clip from Oireachtas TV.** On the page's archive form, paste the
  day's Oireachtas TV page and give the start and end as Irish clock times
  (12:03:10). The Mini takes the item that holds that time, copies just its
  segments by their clock and cuts every format.
* **A speech from the record.**
  `python3 tools/country_clips.py pick ie --date 2026-11-26 --live`, then
  `cut --pack data/clips/ie-...`, as for the other countries
  (docs/debate-pack-social.md).

**The terms: different from Westminster's.** The Oireachtas (Broadcast
Proceedings) PSI Licence allows commercial and non-commercial re-use, but asks
for the source, the Houses' copyright and "reproduced under Licence", a
watermark on the video where practical, accurate and never misleading use,
**political balance**, and no advertising or publicity, satire, party political
use or anything that brings the proceedings into disrepute. So for Ireland,
until Chris decides otherwise (`config/live-clip.yaml` `ie`):

* the credit "Oireachtas TV. © Houses of the Oireachtas, reproduced under
  licence" is burned into every social shape and ends every longer post;
* posts are **plain reports** (`posts: plain`): no "claims", no framing line,
  no counter-replies;
* captions, name plate and logo stay (the licence does not bar them).

The licence text has no application step, but the Oireachtas's copyright page
says re-users of broadcast proceedings "must apply to us for permission"
(communications@oireachtas.ie). Chris decided on 1 December 2026 to rely on the
published licence and not to write.

**robots.txt.** www.oireachtas.ie refuses any URL with a query string, so only
the day pages are read (never the paginated listing or `?video=` downloads).
video.oireachtas.ie answers 403 (no rules), and the live hosts answer the
stream itself (no rules). Every request asks `src/robots_guard` first.

## Asking in Slack: tag James Bot

**Queue** (11 December 2026, Chris: "rework his logic if needed so he can queue
requests"). `serve` reads Slack tags in a lane of its own (`SlackLane`): every
`slack.intake_seconds` (10) it takes new tags, and a tag that has to wait is
answered at once ("Got it. I'm cutting one clip ahead of yours..."). Tags are
cut one at a time, oldest first, in a worker with its own read-only store
connection, so a long cut no longer holds up the page's queue or the content
engine's requests. At `serve_until` it stops reading and finishes what is queued.

Chris, 1 December 2026: "Can you make videos by request if someone tags James
Bot with the necessary speech", then "build it". In #campaigns-en-gb, write a
new message (not a thread reply) that tags James Bot with the speech:

    @James Bot https://parliamentlive.tv/Event/Index/<guid> 1:02:10 to 1:04:30 Danny Kruger
    @James Bot https://parliamentlive.tv/Event/Index/<guid>?in=1:02:10 until 1:04:30
    @James Bot https://www.oireachtas.ie/en/oireachtas-tv/video-on-demand/dail/2026-11-26/ 12:03 to 12:05:30

Parliament TV times are times into the recording, as the page's form takes
them (`2:10` is two minutes ten); Oireachtas TV times are Irish clock times,
as its day page lists them. A name is optional, and is used only when it is a
member's in the store or a speaker's in the committee's transcript (16 December
2026: "Live demo here" had made "Live" the speaker). Without one, the words
heard are matched to the committee's published transcript (src/clip_speaker.py):
whoever speaks most of the clip is named in the answer and quoted for X, by
their yes or no where they give one; the name plate is added only when they
speak all of it. On the floor, the Chair's "I call ..." just before the clip
names the speaker. Otherwise no name is given.
James Bot answers in the thread that it is cutting, then with the clip's
length, the page to download every shape from, the source link and the text
for X. A message it can't read gets an answer saying what to send.

How (since 3 December 2026, Chris: "ensure James Bot can do it whereever
tagged"): James Bot's own listener on the Mini (the CoS agent's agent.py,
Socket Mode, launchd net.citizengo.cos-slack-agent) sees every tag of him in
any channel he is in, thread replies included, and every DM to him. Each one
carrying a Parliament TV or Oireachtas TV link is written, as one JSON file
{channel, ts, thread_ts, text, user}, to the inbox folder in
config/live-clip.yaml `slack.inbox` (~/.james-bot-clips), and the agent does
not answer it itself. `serve` (the clip-requests lane, 07:30 to 23:30) reads
and removes those files once a minute and cuts each one exactly as a request
from the page (src/slack_clips.py `inbox`), answering in the tag's thread as
James Bot through the CoS's sender (slack_bot.py). Tags made overnight wait in
the folder and are cut at 07:30. Slack sends a tag again when its message is
edited, so each tag is taken once (data/live/slack-seen.json, kept across
restarts): to change a clip, reply in its thread or tag him again. To use James Bot in a new channel, invite him
to it (`/invite @James Bot`).

The older way, polling channels with the Monitor's own Slack app, stays in the
code but is off (`slack.channels` is empty): that app has only chat:write and
canvases:write, and polling needs channels:history and a seat in each channel.

Nothing is posted beyond the thread answers: clips stay on the staff site,
under the same footage terms.

### In words, and in the shape you want (3 December 2026)

Chris: "Can you make it so you don't need exact time stamps but can be
descriptive ... offer a variety of cuts, 16x9, 4:5, square, 9x16 with subs and
logo in our usual style. If a size isn't requested default to 4:5."

    @James Bot Danny Kruger's speech on assisted dying yesterday
    @James Bot Mary Lou McDonald at Leaders' Questions on Tuesday, 9:16
    @James Bot the whole of Jas Athwal's speech on 2 December, all shapes
    @James Bot <Parliament TV link> Jas Athwal, the bit about libraries, square and 16:9

James Bot's listener hands over any tag with a TV link, and any tag that asks
for a clip (clip, cut, video, footage, reel) of a sitting thing (speech,
question, debate, Commons, Dáil, Leaders' Questions...). The clip lane
(`describe` in tools/live_clip.py, src/clip_describe.py):

* **Who**: a member's name as the store holds it (a surname alone when no one
  else has it); Commons and Lords, then the Dáil and Seanad.
* **When**: today, yesterday, a weekday, "this week", "last week", a date; else
  the last 14 days, latest first.
* **What**: the words left over (the subject) pick the debate and the speech.
* **Where it is**: Hansard's member search and the debate's contribution clocks
  (a speech is joined across short interventions), then the sitting's
  Parliament TV recording by venue; for Ireland, the day's debate record, placed
  from the item's start on the Oireachtas TV day page plus the words spoken
  before it (the record's recordedTime is only ten-minute marks).
* **The cut**: that stretch is heard (with 40 seconds either side) and cut at the
  speech's own first and last words (src/speechcut.trim_bounds). A speech up to
  2:30 is cut whole; a longer one gives about 75 seconds around the subject,
  else around the best quote, else the opening, ending on a sentence. "The whole
  speech" cuts all of it (up to 20 minutes).
* **Shapes**: every shape is cut with captions and our logo as always; the ones
  asked for (4:5 by default; "all shapes" for every one) are attached in the
  thread by James Bot (slack_bot.py `clip-file`, which needs the app's
  files:write scope), with the page for the rest. If the upload fails the
  answer links the page instead.

**No one named: James Bot's judgment (16 December 2026).** Chris, after "@James
Bot please clip the strongest exchange from Monday's Joint Committee session on
the Draft Conversion Practices Bill ... <link>" got "I couldn't tell whose speech
you mean": "so he can use judgment on requests like the one I have in the
future". A tag that names no one but carries a UK committee's Parliament TV link
(or names the committee) reads that session's published transcript, takes every
question with the answers it drew (src/committee_clips.all_exchanges) and picks
the sharpest (`judge`): the most of the topic's words, then a question that
presses ("Do you accept ..."), then an answer that says yes or no, then the
fuller answer. The reply names the questioner and the witness and says a name
changes it. Before the transcript is published (a few days) he says so and asks
for a name or times. A second panel in the same recording is now counted from
its own "Witness(es)" line in Parliament TV's log, at the pace of the words
before it (`place(..., said=)`): counted from the opening, the minister's answer
that day was placed about six minutes early, outside the stretch heard.

Two fixes the first tests found (3 December 2026): an archive recording
ignores the manifest's start/end and returns the whole sitting, so
`fetch_span` cuts it by offset (yt-dlp --download-sections) when the window is
not honoured; and the runner's venv has no imageio-ffmpeg, so
src/ffmpegpick.py also looks for the bundled build under the framework Python
(Homebrew's ffmpeg has no libass and cannot burn captions). A failure is
answered in one plain line; the detail stays in the clip log.

### How a James Bot clip request works now (3 December 2026)

1. **Ask in a plain sentence**, tagging James Bot in any channel he is in, or
   in a DM with him: whose speech, and if you like the day, the subject and
   the shapes. "Can you clip Jas Athwal's speech on digital exclusion on 2
   December?" A Parliament TV or Oireachtas TV link with start and end times
   still works for an exact stretch.
2. **Shapes**: 4:5 unless you ask for 16:9, square, 9:16 or "all shapes".
   House style: captions, the member's name plate and our logo (and, for
   Oireachtas TV, the licence's small credit, top right).
3. **Clean, by request only**: "clean", "no logo", "no captions",
   "unbranded" or "raw" cuts the same shapes with no logo, name plate or
   captions. Oireachtas TV clips keep the licence's credit (the PSI licence
   asks for a watermark where practical); the captions file still comes, and
   the reply carries the source link and the licence credit line.
4. **The clips arrive in the thread**: James Bot attaches the asked-for shapes
   as files (the app's files:write scope, approved and reinstalled 3 December
   2026), so anyone in the channel can download them without a Monitor login.
   The reply gives the length, the shapes, what was found, the source link
   and a suggested X post, and links the page for the other shapes.
5. **Change it in the thread**: reply in the same thread, tagging James Bot
   in a channel ("try again", "now as 16:9", "square and 9:16", "make it
   longer" or "the whole speech", "shorter", "clean", "with our logo",
   "start at 1:12:40", "from 12:03 to 12:04:30"). His listener hands a reply
   in a clip thread to the clip lane when it reads as a change
   (agent.py `_CLIP_FOLLOW`); the lane cuts the thread's last request again
   with the change (src/slack_clips.py `follow_up`; each thread's request is
   kept in data/live/slack-threads.json). Times are Irish clock times for
   Oireachtas TV and times into the recording (as on the page's link) for
   Parliament TV; one time with "start" or "from" cuts 75 seconds from it.
   A new request ("clip Danny Kruger's speech yesterday") in the thread is
   read as a new one. Anything else gets a one-line list of what can be
   changed. All rules, no model.

   *One case uses a model* (Chris, 16 December 2026: "adapt so he can use
   judgment on requests like the one I have in the future"): a **Parliament
   TV link with no speaker, when no transcript is out yet** (above), or a
   speaker the record doesn't show yet. (An exchange picked from a transcript
   is found by its words in the heard sitting too, because the transcript has
   no times.) The sitting is heard whole on the Mini (src/heard.py, about
   10 to 25 minutes the first time, kept 30 days), then Claude Code on the
   Mini's plan allowance (no API key, no tools) chooses from its numbered
   sentences (src/clip_judge.py). The code refuses any stretch that isn't in
   the recording or isn't 20 to 150 seconds. The reply says it was his choice,
   why, and who he thinks is speaking, and gives up to two others with
   their times: reply with those times to cut one. No name plate and no X
   text, because the record hasn't said who is speaking. A sitting still live
   is refused until the full recording is up. Westminster only for now.
   A committee and a day ("the Joint Committee on Monday") do instead of the
   link. A named speaker with a link is looked for in Hansard, then in the
   committee's transcript, then in the heard sitting.

   *The face check* (Chris, 16 December 2026: "Ensure faces are centred too",
   "Work that face check into all video editing across all projects";
   src/speakercrop.py). Every cropped shape from every cutter is checked after
   the cut: the speaker's face near the centre at the start, middle and end of
   each shot. A shot that fails is looked at closer and cut again; one that
   still fails, or a shot of the room with no clear speaker, shows the whole
   picture over a blur. The reply, page data, pack report or engine request
   then says "Framing unchecked" with the times. `python3 tools/face_check.py
   CUT.mp4` checks any other finished video on the Mac. No AI.

6. **Supercuts of a debate on our issues** (Chris, 3 December 2026: "Also
   make it so it can do supercuts of debates on our issues"): "a supercut of
   the Complications from Abortions bill debate on 20 November", "highlights
   of the assisted dying debate yesterday, our side only, 2 minutes", or
   "supercut" with the debate's Parliament TV or Oireachtas TV link. The
   debate is found by its title and day (Hansard's section trees for
   Westminster, the store's ie_speeches for the Dáil and Seanad). src/supercut.py
   picks one passage per speaker, the best on our issues by the taxonomy's
   terms, each a run of whole sentences of about 15 to 30 seconds (never
   spliced inside a sentence), in debate order, about 90 seconds in all (30
   seconds to 3 minutes as asked). Chairs, short interventions and anyone who
   said nothing on our issues are left out. Both sides by default, round-robin
   by the 5CA placement where the monitor has one, else by party, because
   Parliament's terms ask for fair excerpts in context and the Oireachtas
   licence for balance; one side only when asked ("our side", "opponents"),
   and the reply says it is not a balanced picture. Each passage is cut as its
   own clip (name plate, captions and logo, or clean) and the shapes are
   joined (tools/live_clip.py `supercut_request`); the reply lists every
   speaker with their side, where they come in the supercut and when they
   said it, with the source link. A speaker whose part fails is left out and
   the reply says how many.

7. **Oireachtas TV's burned-in graphics** (Chris, 3 December 2026: "Can we do
   something about the Dail's burned on graphics? Ideally by not having
   them?"). No clean feed exists: the live stream, the on-demand copies (byte
   for byte the live stream), the MP4 download and the hourly files all carry
   their logo bug (top left, with the date), an always-on business strap and,
   for about ten seconds a speech, the member's strap, all in the lower third.
   The PSI licence asks for source, copyright, "reproduced under Licence" and
   the date, by watermark where practical (4.1(1)-(4)), and bars State crests
   such as the harp unless integral (4.1(7)); nothing in it requires keeping
   their straps. So `ie.layout: panel` (src/livewatch.py PANEL_ROWS,
   panel_filter): 4:5, square and 9:16 show only the picture above every strap
   (source rows 0-448 of 720) at the house crop width, with a house-grey panel
   below carrying our name plate and captions; 16:9 and raw stay as broadcast
   (their watermark kept), with our captions moved above their strap and no
   name plate of ours (theirs names the speaker), and our logo top right under
   the credit, clear of their bug. The burned-in credit now
   names the House and the sitting's date ("Oireachtas TV, Dáil Éireann, 2
   December 2026. © Houses of the Oireachtas, reproduced under licence"),
   since the narrow shapes crop out their dated logo; it takes two lines in
   the narrow shapes. A clean Irish clip uses
   the same crop, so it is clean of their graphics too, credit kept.

   **Replaced the same day by a blur** (Chris, on the 4:5: "The top third zoom
   isn't working so may need a rethink? Maybe add a blur to the burned on Dail
   menu?"): `ie.layout: blur`. Every social shape now takes the full frame,
   cropped as for Westminster, and their graphics are blurred first on the
   1920x1080 frame behind a feathered mask (src/livewatch.py IE_GRAPHICS,
   graphics_blur): the logo bug with its date, the business strap, the
   member's strap and the office-holder strap's block. The blur scales the
   picture down to 40x24 and back, so no lettering survives; the mask is
   stretched to full range so none shows through. Our name plate and captions
   sit over the blurred band, logo top left, dated credit top right. Clean
   Irish clips get the same blur and the credit only. The raw file stays as
   broadcast. The licence prefers keeping existing watermarks but requires
   only acknowledgement, which the burned-in dated credit gives.

8. **Sound on picture** (Chris, 3 December 2026: "lips and voice aren't synced
   too well. Fix this across all video editing tools"). Parliament TV archive
   cuts were made with yt-dlp's `--download-sections`, which cut the video at
   the second but the separate audio at the start of its 5.76 s segment, so
   the sound ran up to a segment late (2.28 s on the first speaker of the demo
   supercut). They now come from the archive's own segments, muxed on their
   timestamps and trimmed once (src/hlsfetch.cut_window; also debate packs'
   archive clips). Joins (supercuts, social-cut reels, country reels) use the
   concat filter with each part's sound ended on its picture, via
   src/socialcut.join_command, instead of the concat demuxer, whose picture
   fell 20 to 30 ms further behind at each join (85 ms by a fourth speaker).
   tests/test_av_sync.py checks both on flash-and-beep footage to within a
   frame; docs/api-notes.md has the measurements.

   Two more, found measuring every cutter on flash-and-beep footage the same
   day. A cut starting between two frames put the sound up to 60 ms early
   (an input `-ss`) or 40 ms late (a trim filter): every cut now starts on its
   source's frame grid first (src/avsync.py `on_frame`; hlsfetch, socialcut,
   speechcut, alignclip, country_clips). And the live listener's half-minute
   chunks, joined by the concat demuxer, put the sound 10 ms later at every
   join (0.4 s by the end of a 20-minute clip): they are joined by the concat
   filter, each to its own length (socialcut.join_command `ends`).
   tests/test_av_sync.py holds all of it.

Fixed on the day: the Oireachtas archive item for a window is the one holding
most of it (a window opened 40 seconds before Leaders' Questions had taken the
motion before it, a minute of footage); and a ratio is never read inside a
time ("1:12:40" holds no 1:1).

### Clips from a file you send (3 December 2026)

Chris: "Let's work on clipping for Canada, Australia and all others now. Lead
with Canada and Australia". Most parliaments' video can't be fetched by the
tool: Canada's ParlVU and SenVU, the European Parliament's Multimedia Centre
and Australia's aph.gov.au all bar robots or Claude agents. Where the terms
allow clips anyway (`status: manual` in config/clip-sources.yaml), a person
downloads the speech with the official player's own download and attaches it
to the message tagging James Bot:

    @James Bot clip Garnett Genuis on 2 December, 9:16   (the MP4 attached)

- James Bot's listener saves the video beside the tag (CLIP_INBOX/files/) and
  the clip server (src/file_clips.py, tools/live_clip.cut_file) tells the
  parliament from the message or from whose name it is, finds the speech in
  the store for its exact words and record link (Canada, the Netherlands),
  and cuts the house shapes. The clips come back in the thread, never onto
  the site.
- Each parliament's own rule applies: `edits: trim-only` (France, Spain's
  Congreso, Quebec, Alberta, Newfoundland and Labrador, Manitoba) keeps the
  whole picture with only captions and the credit; `crop: false` (Brazil's
  Câmara, whose watermark may not be removed) keeps the whole picture in
  every shape and our logo off the landscape picture; `source_url` (the
  European Parliament) refuses a clip until the message carries the link to
  the full item, which the post then cites.
- Refused, with the reason: `needs-agreement` (Australia and its states,
  British Columbia, Nova Scotia, Prince Edward Island, Belgium, Italy,
  Slovakia, Brazil's Senado) and anything whose terms we haven't read.
- Times into the file ("from 3:10 to 4:25") cut exactly there; a named day
  ("on 2 December") dates the credit where the terms ask for a date.
- Downloading needs James Bot's `files:read` scope (manifest.yaml): until the
  app is reinstalled with it, the bot answers that it couldn't download the
  video.

### Australia as broadcast, and the US House in words (3 December 2026)

- Australia (Chris: "We're not going to manipulate clips from Australia, only
  play them back to back or solo"): `edits: playback`. Attach the speech from
  ParlView; the clip is one continuous span with nothing added (no captions,
  logo, plate or crop; the narrow shapes letterboxed), and the credit goes in
  the answer for the post. Attach several videos to get them back to back.
  The tool never fetches from aph.gov.au; the states stay refused.
- The US House, in words: "@James Bot clip Steny Hoyer on 2 December". The
  speech is found in HouseLive's captions and only its segments are fetched
  (src/us_houselive.py), then cut in house style (public domain). No day
  named: the last week is searched. The Senate's video refuses us, so a
  senator's speech is attached as a file, saying "Senate".

## The content engine: key-debate video, cut on request

Chris, 1 December 2026: "Is it possible to have it automatically suggest video
from key debates in the content engine but rather than spend tokens generating
the videos work in a way of requesting it?"

* **Suggested.** Every short clip the live watcher cut from a key debate (today
  and yesterday) is offered to the engine once, through the engine's
  `collector/clip-queue.js suggest` (citizengo-meta-reports). The morning run
  reads them as `key_clips` in engine_sources and puts them on the post about
  that speech as footage; it never cuts or renders video itself.
* **Requested.** On the desk, Cut it (or Tools > Clip a video with a Parliament
  TV or Oireachtas TV link) files a video request. `serve` reads the queue
  every 90 seconds (`clip-queue.js list`), cuts the span exactly as a page
  request, and either attaches the 9:16 cut to the post (`attach`: the post's
  video and publishVideo, the request "Cut and attached") or stores the Reel,
  Facebook (4:5) and X (16:9) versions for a Tools clip (`clip-upload.js`). A
  clip that can't be cut is marked failed with the reason the desk shows.

On when the engine's checkout (`~/runner/meta-reports`, or `META_REPORTS`) has
`collector/clip-queue.js`, with its `.env` (SUPABASE_SERVICE_KEY). Settings:
config/live-clip.yaml `engine`. No Claude run, no paid AI: the cut is ffmpeg
and Whisper on the Mini, the same as every other clip.

## Not yet

* **Other parliaments.** The listener needs two things: a live stream that takes
  a time window, and a Chair who names speakers aloud. Ireland has both (above).
  `config/clip-sources.yaml` holds each parliament's reuse terms. A parliament
  joins with its own section in `config/live-clip.yaml` and its own stream reader.
* **Not yet measured live.** This was built on 28 and 29 November 2026 (a weekend)
  from the archive's measured behaviour. The first flagged sitting is the first
  live test. Things to check then:
  * that each half minute's segments line up with its nominal window, which
    the cut times and the player's clock assume;
  * how long the home broadband takes to upload each clip's formats;
  * the Blob store's operation counts.

## Clips to approve in the content engine (6 December 2026)

Chris: "Can we suggest videos for the content engine and have them be requested if approved?", then "BUILD IT".
`src/clip_suggest.py` reads the store each hour (from `serve`) for recent speeches on our issues in every chamber
the lane cuts by name, keeps members placed for or against us on that issue in the chamber's 5CA sheet, ranks
them (placement strength, tier, title on the issue) and interleaves allies and opponents, six a chamber. Each goes
to the engine (`clip-queue.js suggest`) with the request in words James Bot would take ("clip Jerzy Meysztowicz
in the Sejm, Poland on 2 December 2026, all shapes"). The desk's Approve sets it to "requested"; `engine_requests`
finds and cuts it exactly as a James Bot tag (the chamber's reader, house style, speaker centred, every shape),
stores the reel, Facebook and X shapes beside the request (`clip-upload.js`), and `clip-queue.js deliver` puts
the clip on a new draft in Review with its text (`clip_suggest.draft_text`: no hashtags, no donation asks,
opponents "claimed"). A chamber is offered only while its reader is in `file_clips.FETCHERS` (or `describe` for
Westminster and the Oireachtas), so new readers light up on their own. By hand: `tools/clip_suggest.py list`,
and `tools/clip_suggest.py demo <n>` to cut one with the engine stood in.
