# Live clips: clip a speech while the debate is still going

Chris, 28 November 2026: "Can we make it so it's possible to live post
parliamentary debates; for that we'll need the ability to clip and post
speeches as soon as they happen."

The evening tools (docs/debate-pack-social.md) wait for Hansard, about three
hours behind the chamber. `tools/live_clip.py` reads the live stream instead,
so a clip can be in Slack for a tick a few minutes after the member sits down.

## How it works

1. **Listen.** Every minute the last minute of the live stream (parliamentlive.tv;
   the live manifest honours `start`/`end`) is fetched at the lowest rendition and
   transcribed with Whisper (`small.en`) on the Mini's CPU. No paid AI.
2. **Who.** The Chair names every speaker ("I call Jim Shannon", "the hon. Member
   for Strangford"). The call is matched to the members table by name or seat,
   strictly: a near tie or a first name alone gives no name, never a guess. A turn
   runs from one call to the next.
3. **What.** A turn on the watch's issue area gets a 30 to 60 second passage of
   whole sentences, by the reel's rule (`socialcut.reel_passage`, with the guard
   against passages that misrepresent the member).
4. **Cut.** Once the passage is over (the next call, or 25 seconds of transcript
   past it), its window is fetched again at 1080p with 8 seconds either side (45 on
   a second try), transcribed, and cut on its first and last spoken words.
5. **Review.** A Slack message (channel: `config/live-clip.yaml`, else
   `live_clip_channel_id`, else `slack_channel_id` in secrets) with the member's last
   scored vote on the area and the draft post; the vertical and landscape clips and
   the .srt in its thread. An approver's :white_check_mark: marks it **ready to
   post** (the post text is repeated in the thread); an :x: drops it. An unnamed
   speaker is named with a thread reply `name: Jim Shannon`.

## Speed (29 November 2026)

Chris: "We need to tweet almost immediately after it happens." The listener takes
30 seconds of stream at a time, 15 seconds behind live; a passage is cut 10 seconds
after its last word, or at once when the Chair calls the next speaker. Cutting runs
beside the listener, never in its way; the Whisper model loads once per run; a
trim-only clip is cut from one transcription (its .srt rebased from the window).
The ticks are read every 10 seconds. From the member's last word to the clip in
Slack: about a minute and a half. From the tick to the post on X: the upload, about
half a minute.

## Posting to X

With `x.enabled: true` in `config/live-clip.yaml` and the posting account's four
keys in `config/secrets.yaml`, the review message's draft IS the X post (280
characters, links counted as 23, the moment's parliamentlive.tv link and "Footage:
UK Parliament"), and an approver's :white_check_mark: posts it with the 16:9 clip
straight away (`src/xpost.py`, X API v2, OAuth 1.0a user context). The post's link
comes back into the Slack thread. If X refuses, the thread says why and the files
are there to post by hand. A draft that asks for money is never posted.

The keys (Chris): in the X developer portal, an app on the CitizenGO account with
**Read and write** permission; its API key and secret, and an access token and
secret generated for that account. They go in Proton Pass and from there into
`config/secrets.yaml` as `x_api_key`, `x_api_secret`, `x_access_token`,
`x_access_secret`.

## The footage terms

Chris chose "Post within the terms now" on 28 November 2026. Parliament's terms
(downloading and sharing terms and conditions) allow the footage only to make "a
fair and accurate report of parliamentary proceedings":

* **No money asks.** No donation or fundraising appeal with the clip (cl. 1.2).
  `livewatch.post_problems` refuses a draft that asks; an approval of such a draft
  is not marked ready.
* **Trim only.** No editing "except to select and reproduce excerpts" (cl. 2.1).
  UK live clips are one continuous span, the whole picture (the 9:16 is
  letterboxed, not cropped), with nothing burned in. Captions go as an .srt for the
  platform's own player; the member's name goes in the post text.
  `edits: full` in `config/live-clip.yaml` switches on the evening reels' house
  style (crop, burned captions, name plate, logo), by Chris's decision only.
* **Source and context.** Every post links to the moment in the parliamentlive.tv
  recording and credits UK Parliament. No satire, nothing out of context.
* **Platforms.** Clause 3.2 asks for written confirmation that a platform we do not
  control will take the clip down on request. Chris accepted that risk on
  28 November 2026; if Parliament asks for a clip to come down, take it down at once.

## Running it

On the Mini, `jobs/live-clip.sh` runs weekdays at 09:15 London in its own lane. It
exits at once unless `config/debate_watch.yaml` flags today
(`tools/debate_watch.py add <date> "<title phrase>" --area N`); then it waits for
the sitting to appear, listens until 23:00 or until the stream has been silent for
12 minutes, and reads the last ticks. Fetched footage is deleted after 30 days;
finished clips in `data/live/<date>-<event>/final/` are kept.

By hand, on the Mini:

    python3 tools/live_clip.py watch --term "Assisted Dying" --area 2 --minutes 30
    python3 tools/live_clip.py watch --event <guid> --venue "Westminster Hall" --area 2
    python3 tools/live_clip.py approvals

## Not yet

* **Other platforms.** X is wired; Facebook, Instagram and the rest still go by
  hand from the files in the Slack thread.
* **Other parliaments.** The listener needs a live stream that takes a time
  window and a Chair who names speakers aloud. `config/clip-sources.yaml` holds
  each parliament's reuse terms; a parliament joins with its own section in
  `config/live-clip.yaml` and its own stream reader.
* **Not yet measured live.** Built on 28 November 2026 (a Saturday) from the
  archive's measured behaviour. The first flagged sitting is the first live test.
